# L'URL complète (avec le mot de passe) vit dans Secret Manager, jamais dans le code ni la CI.
# Attention : le mot de passe est aussi dans l'état Terraform, d'où un bucket d'état à accès restreint.
resource "google_secret_manager_secret" "backoffice_db_url" {
  secret_id = "backoffice-database-url"
  replication {
    auto {}
  }
  depends_on = [google_project_service.apis]
}

resource "google_secret_manager_secret_version" "backoffice_db_url" {
  secret = google_secret_manager_secret.backoffice_db_url.id
  secret_data = format(
    "postgresql+psycopg://%s:%s@/%s?host=/cloudsql/%s",
    google_sql_user.backoffice.name,
    random_password.backoffice.result,
    google_sql_database.backoffice.name,
    google_sql_database_instance.principale.connection_name,
  )
}
