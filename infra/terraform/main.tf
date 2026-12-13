locals {
  # Image de démarrage, à la création seulement : les vraies images sont déployées hors
  # Terraform (docker push puis gcloud run deploy, voir README).
  bootstrap_image = "us-docker.pkg.dev/cloudrun/container/hello"
}

# Le secret appartient au Terraform du webhook : ici on le lit seulement.
data "google_secret_manager_secret" "shared" {
  secret_id = var.shared_secret_id
}

# --- Compte d'exécution du chat : lecteur du seul secret partagé ------------------

resource "google_service_account" "chat" {
  account_id   = "${var.chat_service_name}-run"
  display_name = "Chat de réclamation (exécution)"
}

resource "google_secret_manager_secret_iam_member" "chat_reads_secret" {
  secret_id = data.google_secret_manager_secret.shared.id
  role      = "roles/secretmanager.secretAccessor"
  member    = google_service_account.chat.member
}

# --- Service Cloud Run du chat -------------------------------------------------------

resource "google_cloud_run_v2_service" "chat" {
  name                = var.chat_service_name
  location            = var.region
  ingress             = "INGRESS_TRAFFIC_ALL"
  deletion_protection = false

  template {
    service_account = google_service_account.chat.email
    timeout         = "300s"

    # SQLite et médias dans le conteneur : une seule instance, sinon conversations éclatées.
    scaling {
      min_instance_count = 0
      max_instance_count = 1
    }

    containers {
      image = local.bootstrap_image

      # Port nommé h2c : HTTP/2 jusqu'au conteneur, sans la limite de 32 Mo par requête.
      ports {
        name           = "h2c"
        container_port = 8080
      }

      # Les médias gardés dans le conteneur occupent la mémoire de l'instance.
      resources {
        limits = {
          cpu    = "1"
          memory = "2Gi"
        }
      }

      env {
        name  = "CHAT_WEBHOOK_URL"
        value = var.webhook_url
      }

      env {
        name = "CHAT_SHARED_SECRET"
        value_source {
          secret_key_ref {
            secret  = data.google_secret_manager_secret.shared.secret_id
            version = "latest"
          }
        }
      }
    }
  }

  # Image et marqueurs posés par gcloud run deploy : Terraform ne les remet pas en arrière.
  lifecycle {
    ignore_changes = [
      template[0].containers[0].image,
      client,
      client_version,
    ]
  }

  depends_on = [google_secret_manager_secret_iam_member.chat_reads_secret]
}

# Page publique : c'est celle des clients.
resource "google_cloud_run_v2_service_iam_member" "chat_public" {
  location = google_cloud_run_v2_service.chat.location
  name     = google_cloud_run_v2_service.chat.name
  role     = "roles/run.invoker"
  member   = "allUsers"
}
