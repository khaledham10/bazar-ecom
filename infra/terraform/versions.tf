terraform {
  required_version = ">= 1.6"

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = ">= 6.0"
    }
    random = {
      source  = "hashicorp/random"
      version = ">= 3.6"
    }
  }

  # L'état est stocké dans un bucket GCS créé une fois à la main (voir README) :
  # terraform init -backend-config="bucket=<PROJET>-tfstate"
  backend "gcs" {
    prefix = "bazar-atlas"
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}
