locals {
  # Image de démarrage, à la création seulement : les vraies images sont déployées hors
  # Terraform (docker push puis gcloud run deploy, voir README).
  bootstrap_image = "us-docker.pkg.dev/cloudrun/container/hello"
}

# --- Firestore : réclamations et messages du chat ---------------------------------------

resource "google_project_service" "firestore" {
  service            = "firestore.googleapis.com"
  disable_on_destroy = false
}

resource "google_firestore_database" "chat" {
  name        = "(default)"
  location_id = var.region
  type        = "FIRESTORE_NATIVE"

  depends_on = [google_project_service.firestore]
}

# Durée de vie : Firestore supprime un message après sa date `expire_at` (1 an, fixée par le chat).
# Champ jamais interrogé : pas d'index.
resource "google_firestore_field" "messages_ttl" {
  database   = google_firestore_database.chat.name
  collection = "messages"
  field      = "expire_at"

  ttl_config {}
  index_config {}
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

# Lecture et écriture des documents Firestore (rôle au niveau du projet : seule base du projet).
resource "google_project_iam_member" "chat_uses_firestore" {
  project = var.project_id
  role    = "roles/datastore.user"
  member  = google_service_account.chat.member
}

# Lecture seule des médias écrits par le webhook : le chat les affiche sans en garder de copie.
resource "google_storage_bucket_iam_member" "chat_reads_media" {
  bucket = var.media_bucket
  role   = "roles/storage.objectViewer"
  member = google_service_account.chat.member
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

    # Aucun état dans le conteneur (Firestore, GCS) : plusieurs instances possibles.
    scaling {
      min_instance_count = 0
      max_instance_count = var.max_instance_count
    }

    containers {
      image = local.bootstrap_image

      # Port nommé h2c : HTTP/2 jusqu'au conteneur, sans la limite de 32 Mo par requête.
      ports {
        name           = "h2c"
        container_port = 8080
      }

      # Un envoi de 100 Mo est tenu en mémoire le temps de le signer et de le transmettre.
      resources {
        limits = {
          cpu    = "1"
          memory = "1Gi"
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

  depends_on = [
    google_secret_manager_secret_iam_member.chat_reads_secret,
    google_project_iam_member.chat_uses_firestore,
    google_storage_bucket_iam_member.chat_reads_media,
    google_firestore_database.chat,
  ]
}

# Page publique : c'est celle des clients.
resource "google_cloud_run_v2_service_iam_member" "chat_public" {
  location = google_cloud_run_v2_service.chat.location
  name     = google_cloud_run_v2_service.chat.name
  role     = "roles/run.invoker"
  member   = "allUsers"
}
