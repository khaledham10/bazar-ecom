variable "project_id" {
  description = "Projet GCP."
  type        = string
  default     = "metal-calculus-508111-p8"
}

variable "region" {
  description = "Région du service."
  type        = string
  default     = "europe-west1"
}

variable "chat_service_name" {
  description = "Nom du service Cloud Run du chat (et préfixe de son compte)."
  type        = string
  default     = "chat-reclamation"
}

variable "webhook_url" {
  description = "URL du webhook chat-webhook (output webhook_url du dépôt whatsapp-webhook)."
  type        = string
  default     = "https://chat-webhook-418465047217.europe-west1.run.app"
}

variable "shared_secret_id" {
  description = "Secret partagé avec le webhook, créé par le Terraform du dépôt whatsapp-webhook."
  type        = string
  default     = "chat-shared-secret"
}

variable "media_bucket" {
  description = "Bucket des médias, créé par le Terraform du dépôt whatsapp-webhook (lecture seule ici)."
  type        = string
  default     = "metal-calculus-508111-p8-chat-media"
}

variable "max_instance_count" {
  description = "Plafond d'instances du chat : borne le coût si l'URL publique est attaquée."
  type        = number
  default     = 3
}
