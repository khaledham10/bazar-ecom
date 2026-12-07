# Une seule instance Postgres, la plus petite : back-office aujourd'hui,
# checkpoints LangGraph et mémoire longue à partir du jalon 2.
resource "google_sql_database_instance" "principale" {
  name                = "bazar-atlas-pg"
  database_version    = "POSTGRES_16"
  region              = var.region
  deletion_protection = var.suppression_protegee

  settings {
    edition           = "ENTERPRISE"
    tier              = "db-f1-micro"
    availability_type = "ZONAL"
    disk_size         = 10
    disk_autoresize   = true

    backup_configuration {
      enabled                        = true
      point_in_time_recovery_enabled = false
    }

    # Pas de réseau autorisé : les services passent par le connecteur Cloud SQL (IAM).
    ip_configuration {
      ipv4_enabled = true
    }
  }

  depends_on = [google_project_service.apis]
}

resource "google_sql_database" "backoffice" {
  name     = "backoffice"
  instance = google_sql_database_instance.principale.name
}

resource "random_password" "backoffice" {
  length  = 32
  special = false
}

resource "google_sql_user" "backoffice" {
  name     = "backoffice"
  instance = google_sql_database_instance.principale.name
  password = random_password.backoffice.result
}
