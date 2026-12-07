# Un compte de service par service, avec le minimum de droits.
resource "google_service_account" "backoffice" {
  account_id   = "backoffice-run"
  display_name = "Back-office (Cloud Run)"
}

resource "google_project_iam_member" "backoffice_sql" {
  project = var.project_id
  role    = "roles/cloudsql.client"
  member  = "serviceAccount:${google_service_account.backoffice.email}"
}

resource "google_secret_manager_secret_iam_member" "backoffice_db_url" {
  secret_id = google_secret_manager_secret.backoffice_db_url.id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.backoffice.email}"
}

# Compte de service de la CI : construire, pousser, migrer, déployer.
resource "google_service_account" "ci" {
  account_id   = "cloudbuild-ci"
  display_name = "CI Cloud Build"
}

resource "google_project_iam_member" "ci" {
  for_each = toset([
    "roles/run.developer",
    "roles/artifactregistry.writer",
    "roles/logging.logWriter",
  ])
  project = var.project_id
  role    = each.value
  member  = "serviceAccount:${google_service_account.ci.email}"
}

# La CI déploie des services qui tournent sous le compte du back-office : elle doit pouvoir l'utiliser.
resource "google_service_account_iam_member" "ci_utilise_backoffice" {
  service_account_id = google_service_account.backoffice.name
  role               = "roles/iam.serviceAccountUser"
  member             = "serviceAccount:${google_service_account.ci.email}"
}
