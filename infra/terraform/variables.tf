variable "project_name" {
  description = "Proje adı"
  type        = string
  default     = "documind"
}

variable "environment" {
  description = "Ortam adı (staging, prod)"
  type        = string
  default     = "staging"
}

variable "monthly_budget_usd" {
  description = "Aylık bütçe uyarı eşiği (USD)"
  type        = number
  default     = 20
}

variable "app_image" {
  description = "DocuMind konteyner imajı"
  type        = string
  default     = "ghcr.io/adevlearner/documind:latest"
}
