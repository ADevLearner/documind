# NOT: Bu dosya taslak asamasindadir; ortamda terraform kurulu olmadigi icin terraform validate henuz calistirilmamistir.
terraform {
  required_version = ">= 1.6.0"
}

locals {
  common_tags = {
    Project     = var.project_name
    Environment = var.environment
    ManagedBy   = "terraform"
  }
}

output "deployment_summary" {
  description = "Doğrulama için özet altyapı parametreleri"
  value = {
    project            = var.project_name
    environment        = var.environment
    monthly_budget_usd = var.monthly_budget_usd
    image              = var.app_image
    tags               = local.common_tags
  }
}
