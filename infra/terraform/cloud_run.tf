locals {
  backoffice_env_secret = google_secret_manager_secret.backoffice_db_url.secret_id
  cloudsql_instance     = google_sql_database_instance.principale.connection_name
}

# Le back-office n'est pas public : seuls les services du projet l'appellent (jalon 4 : serveur MCP).
# Pour le consulter depuis le poste : gcloud run services proxy backoffice --region europe-west1
resource "google_cloud_run_v2_service" "backoffice" {
  name                = "backoffice"
  location            = var.region
  ingress             = "INGRESS_TRAFFIC_ALL"
  deletion_protection = false

  template {
    service_account = google_service_account.backoffice.email

    scaling {
      min_instance_count = 0
      max_instance_count = 2
    }

    volumes {
      name = "cloudsql"
      cloud_sql_instance {
        instances = [local.cloudsql_instance]
      }
    }

    containers {
      image = var.image_backoffice

      env {
        name = "BACKOFFICE_DATABASE_URL"
        value_source {
          secret_key_ref {
            secret  = local.backoffice_env_secret
            version = "latest"
          }
        }
      }

      volume_mounts {
        name       = "cloudsql"
        mount_path = "/cloudsql"
      }

      resources {
        limits = {
          cpu    = "1"
          memory = "512Mi"
        }
        cpu_idle = true
      }
    }
  }

  # Après le premier apply, c'est la CI qui choisit l'image déployée.
  lifecycle {
    ignore_changes = [template[0].containers[0].image, client, client_version]
  }

  depends_on = [
    google_project_iam_member.backoffice_sql,
    google_secret_manager_secret_iam_member.backoffice_db_url,
    google_secret_manager_secret_version.backoffice_db_url,
  ]
}

# Job lancé par la CI avant chaque déploiement : migrations Alembic, puis données de départ
# (le chargement ne fait rien si la base contient déjà des données).
resource "google_cloud_run_v2_job" "backoffice_migrate" {
  name                = "backoffice-migrate"
  location            = var.region
  deletion_protection = false

  template {
    task_count = 1
    template {
      service_account = google_service_account.backoffice.email
      max_retries     = 0

      volumes {
        name = "cloudsql"
        cloud_sql_instance {
          instances = [local.cloudsql_instance]
        }
      }

      containers {
        image   = var.image_backoffice
        command = ["sh", "-c", "cd services/backoffice && alembic upgrade head && backoffice-seed"]

        env {
          name = "BACKOFFICE_DATABASE_URL"
          value_source {
            secret_key_ref {
              secret  = local.backoffice_env_secret
              version = "latest"
            }
          }
        }

        volume_mounts {
          name       = "cloudsql"
          mount_path = "/cloudsql"
        }
      }
    }
  }

  lifecycle {
    ignore_changes = [template[0].template[0].containers[0].image, client, client_version]
  }

  depends_on = [
    google_project_iam_member.backoffice_sql,
    google_secret_manager_secret_iam_member.backoffice_db_url,
    google_secret_manager_secret_version.backoffice_db_url,
  ]
}
