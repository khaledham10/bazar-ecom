output "chat_url" {
  description = "URL de la page de chat."
  value       = google_cloud_run_v2_service.chat.uri
}

output "chat_service_account" {
  description = "Compte d'exécution du chat."
  value       = google_service_account.chat.email
}
