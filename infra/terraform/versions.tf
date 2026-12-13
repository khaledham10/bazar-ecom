terraform {
  required_version = ">= 1.9"

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 6.0"
    }
  }

  # Même bucket d'état que chat-webhook, préfixe propre à ce dépôt.
  backend "gcs" {
    bucket = "metal-calculus-508111-p8-tfstate"
    prefix = "bazar-atlas"
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}
