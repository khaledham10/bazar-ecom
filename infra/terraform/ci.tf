# Déclencheurs Cloud Build. Prérequis manuel : connecter le dépôt GitHub à Cloud Build
# (console > Cloud Build > Dépôts). Sans github_owner, aucun déclencheur n'est créé.
resource "google_cloudbuild_trigger" "pr" {
  count           = var.github_owner == "" ? 0 : 1
  name            = "bazar-atlas-pr"
  location        = "global" # les déclencheurs liés à l'application GitHub sont globaux
  filename        = "cloudbuild-pr.yaml"
  service_account = google_service_account.ci.id

  github {
    owner = var.github_owner
    name  = var.github_repo
    pull_request {
      branch = "^main$"
    }
  }
}

resource "google_cloudbuild_trigger" "main" {
  count           = var.github_owner == "" ? 0 : 1
  name            = "bazar-atlas-main"
  location        = "global" # les déclencheurs liés à l'application GitHub sont globaux
  filename        = "cloudbuild.yaml"
  service_account = google_service_account.ci.id

  github {
    owner = var.github_owner
    name  = var.github_repo
    push {
      branch = "^main$"
    }
  }
}
