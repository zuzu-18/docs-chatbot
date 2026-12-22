# Lets GitHub Actions deploy without a stored key.
# Only the main branch of this repository can use it.
resource "google_iam_workload_identity_pool" "github" {
  workload_identity_pool_id = "chatbot-github"
  depends_on                = [google_project_service.api]
}

resource "google_iam_workload_identity_pool_provider" "github" {
  workload_identity_pool_id          = google_iam_workload_identity_pool.github.workload_identity_pool_id
  workload_identity_pool_provider_id = "actions"
  attribute_mapping = {
    "google.subject"       = "assertion.sub"
    "attribute.repository" = "assertion.repository"
  }
  attribute_condition = "assertion.repository == '${var.github_repository}' && assertion.ref == 'refs/heads/main'"
  oidc {
    issuer_uri = "https://token.actions.githubusercontent.com"
  }
}

resource "google_service_account" "deploy" {
  account_id   = "chatbot-deploy"
  display_name = "Deploys the chatbot from GitHub Actions"
}

resource "google_service_account_iam_member" "deploy_github" {
  service_account_id = google_service_account.deploy.name
  role               = "roles/iam.workloadIdentityUser"
  member             = "principalSet://iam.googleapis.com/${google_iam_workload_identity_pool.github.name}/attribute.repository/${var.github_repository}"
}

resource "google_project_iam_member" "deploy" {
  for_each = toset(["roles/artifactregistry.writer", "roles/run.developer"])
  project  = var.project_id
  role     = each.key
  member   = google_service_account.deploy.member
}

# Needed to deploy a service that runs as the app's identity
resource "google_service_account_iam_member" "deploy_as_app" {
  service_account_id = google_service_account.app.name
  role               = "roles/iam.serviceAccountUser"
  member             = google_service_account.deploy.member
}
