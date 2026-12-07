data "google_project" "courant" {}

# Alerte e-mail aux administrateurs de facturation à 50 %, 90 % et 100 % du budget mensuel.
# La devise doit être celle du compte de facturation.
resource "google_billing_budget" "mensuel" {
  billing_account = var.billing_account
  display_name    = "Bazar Atlas — budget mensuel"

  budget_filter {
    projects = ["projects/${data.google_project.courant.number}"]
  }

  amount {
    specified_amount {
      currency_code = "EUR"
      units         = tostring(var.budget_eur)
    }
  }

  dynamic "threshold_rules" {
    for_each = [0.5, 0.9, 1.0]
    content {
      threshold_percent = threshold_rules.value
    }
  }

  depends_on = [google_project_service.apis]
}
