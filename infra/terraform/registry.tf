resource "google_artifact_registry_repository" "images" {
  repository_id = "bazar-atlas"
  location      = var.region
  format        = "DOCKER"
  description   = "Images des services Bazar Atlas"

  # On garde les 10 dernières images de chaque service, pour limiter le coût du stockage.
  cleanup_policies {
    id     = "garder-les-10-dernieres"
    action = "KEEP"
    most_recent_versions {
      keep_count = 10
    }
  }

  depends_on = [google_project_service.apis]
}
