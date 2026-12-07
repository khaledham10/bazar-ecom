output "backoffice_url" {
  value = google_cloud_run_v2_service.backoffice.uri
}

output "registre_images" {
  value = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.images.repository_id}"
}

output "cloudsql_connexion" {
  value = google_sql_database_instance.principale.connection_name
}
