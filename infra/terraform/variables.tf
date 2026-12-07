variable "project_id" {
  description = "Identifiant du projet Google Cloud."
  type        = string
}

variable "region" {
  description = "Région de tous les services (ADR-0001)."
  type        = string
  default     = "europe-west1"
}

variable "billing_account" {
  description = "Identifiant du compte de facturation, pour l'alerte de budget (XXXXXX-XXXXXX-XXXXXX)."
  type        = string
}

variable "budget_eur" {
  description = "Budget mensuel en euros ; alertes à 50 %, 90 % et 100 %."
  type        = number
  default     = 50
}

variable "image_backoffice" {
  description = "Image du back-office. Au premier apply, une image d'exemple ; ensuite la CI la remplace."
  type        = string
  default     = "us-docker.pkg.dev/cloudrun/container/hello"
}

variable "github_owner" {
  description = "Propriétaire du dépôt GitHub. Vide : pas de déclencheurs Cloud Build."
  type        = string
  default     = ""
}

variable "github_repo" {
  description = "Nom du dépôt GitHub."
  type        = string
  default     = "bazar-atlas"
}

variable "suppression_protegee" {
  description = "Empêche la suppression de l'instance Cloud SQL par terraform destroy."
  type        = bool
  default     = true
}
