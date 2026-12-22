variable "project_id" {
  type        = string
  description = "Google Cloud project to use"
}

variable "region" {
  type    = string
  default = "us-central1"
}

variable "daily_questions" {
  type        = number
  default     = 200
  description = "Questions answered per day before the chatbot stops until tomorrow"
}

variable "monthly_budget" {
  type        = number
  default     = 15
  description = "Budget for alerts, in the currency of the billing account"
}

variable "github_repository" {
  type        = string
  default     = "zuzu-18/docs-chatbot"
  description = "Repository allowed to deploy"
}

output "github_variables" {
  description = "Add these as repository variables in GitHub"
  value = {
    GCP_PROJECT_ID  = var.project_id
    GCP_REGION      = var.region
    GCP_WIF         = google_iam_workload_identity_pool_provider.github.name
    GCP_DEPLOY_USER = google_service_account.deploy.email
  }
}

output "site" {
  value = google_cloud_run_v2_service.app.uri
}
