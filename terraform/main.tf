terraform {
  required_version = ">= 1.9"
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 8.0"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
  }
}

provider "google" {
  project               = var.project_id
  region                = var.region
  billing_project       = var.project_id
  user_project_override = true
}

data "google_project" "this" {}

resource "google_project_service" "api" {
  for_each = toset([
    "aiplatform", "artifactregistry", "billingbudgets", "iam", "iamcredentials", "run",
    "secretmanager", "sqladmin", "sts",
  ])
  service            = "${each.key}.googleapis.com"
  disable_on_destroy = false
}

# Database. This is the only part that costs money while nobody uses the chatbot.
resource "google_sql_database_instance" "db" {
  name                = "chatbot"
  database_version    = "POSTGRES_17"
  region              = var.region
  deletion_protection = false # everything in it can be rebuilt from docs/

  settings {
    edition = "ENTERPRISE"
    tier    = "db-f1-micro"
    ip_configuration {
      ssl_mode = "ENCRYPTED_ONLY" # no authorized networks, so only the Cloud SQL connector gets in
    }
  }
  depends_on = [google_project_service.api]
}

resource "google_sql_database" "chatbot" {
  name     = "chatbot"
  instance = google_sql_database_instance.db.name
}

resource "random_password" "db" {
  length  = 32
  special = false
}

resource "google_sql_user" "app" {
  name     = "app"
  instance = google_sql_database_instance.db.name
  password = random_password.db.result
}

resource "google_secret_manager_secret" "db" {
  secret_id = "chatbot-database-url"
  replication {
    auto {}
  }
  depends_on = [google_project_service.api]
}

resource "google_secret_manager_secret_version" "db" {
  secret      = google_secret_manager_secret.db.id
  secret_data = "postgresql://app:${random_password.db.result}@/chatbot?host=/cloudsql/${google_sql_database_instance.db.connection_name}"
}

# The app's own identity, with only what it needs
resource "google_service_account" "app" {
  account_id   = "docs-chatbot"
  display_name = "Docs chatbot"
}

resource "google_project_iam_member" "app" {
  for_each = toset(["roles/aiplatform.user", "roles/cloudsql.client"])
  project  = var.project_id
  role     = each.key
  member   = google_service_account.app.member
}

resource "google_secret_manager_secret_iam_member" "app" {
  secret_id = google_secret_manager_secret.db.id
  role      = "roles/secretmanager.secretAccessor"
  member    = google_service_account.app.member
}

resource "google_artifact_registry_repository" "images" {
  repository_id = "docs-chatbot"
  format        = "DOCKER"
  location      = var.region
  cleanup_policies {
    id     = "keep-recent"
    action = "KEEP"
    most_recent_versions {
      keep_count = 3
    }
  }
  cleanup_policies {
    id     = "delete-old"
    action = "DELETE"
    condition {
      older_than = "604800s"
    }
  }
  depends_on = [google_project_service.api]
}

locals {
  placeholder = "us-docker.pkg.dev/cloudrun/container/hello" # until GitHub deploys the first real image
}

resource "google_cloud_run_v2_service" "app" {
  name                = "docs-chatbot"
  location            = var.region
  deletion_protection = false

  template {
    service_account = google_service_account.app.email
    timeout         = "30s"
    scaling {
      max_instance_count = 1 # a limit on cost, and it keeps the per-visitor limit exact
    }
    containers {
      image = local.placeholder
      resources {
        limits = { cpu = "1", memory = "512Mi" }
      }
      env {
        name  = "GOOGLE_CLOUD_PROJECT"
        value = var.project_id
      }
      env {
        name  = "DAILY_LIMIT"
        value = var.daily_questions
      }
      env {
        name = "DATABASE_URL"
        value_source {
          secret_key_ref {
            secret  = google_secret_manager_secret.db.secret_id
            version = "latest"
          }
        }
      }
      volume_mounts {
        name       = "cloudsql"
        mount_path = "/cloudsql"
      }
    }
    volumes {
      name = "cloudsql"
      cloud_sql_instance {
        instances = [google_sql_database_instance.db.connection_name]
      }
    }
  }

  lifecycle {
    ignore_changes = [template[0].containers[0].image, client, client_version]
  }
  depends_on = [google_secret_manager_secret_version.db, google_secret_manager_secret_iam_member.app]
}

resource "google_cloud_run_v2_service_iam_member" "public" {
  name     = google_cloud_run_v2_service.app.name
  location = var.region
  role     = "roles/run.invoker"
  member   = "allUsers"
}

# Loads docs/ into the database after each deploy
resource "google_cloud_run_v2_job" "ingest" {
  name                = "docs-chatbot-ingest"
  location            = var.region
  deletion_protection = false

  template {
    template {
      service_account = google_service_account.app.email
      max_retries     = 1
      containers {
        image   = local.placeholder
        command = ["python", "-m", "app.ingest"]
        env {
          name  = "GOOGLE_CLOUD_PROJECT"
          value = var.project_id
        }
        env {
          name = "DATABASE_URL"
          value_source {
            secret_key_ref {
              secret  = google_secret_manager_secret.db.secret_id
              version = "latest"
            }
          }
        }
        volume_mounts {
          name       = "cloudsql"
          mount_path = "/cloudsql"
        }
      }
      volumes {
        name = "cloudsql"
        cloud_sql_instance {
          instances = [google_sql_database_instance.db.connection_name]
        }
      }
    }
  }

  lifecycle {
    ignore_changes = [template[0].template[0].containers[0].image, client, client_version]
  }
  depends_on = [google_secret_manager_secret_version.db, google_secret_manager_secret_iam_member.app]
}

# Emails the billing admins. A budget warns, it does not stop spending.
resource "google_billing_budget" "monthly" {
  billing_account = data.google_project.this.billing_account
  display_name    = "Docs chatbot"
  budget_filter {
    projects = ["projects/${data.google_project.this.number}"]
  }
  amount {
    specified_amount {
      units = var.monthly_budget
    }
  }
  dynamic "threshold_rules" {
    for_each = [0.5, 0.9, 1]
    content {
      threshold_percent = threshold_rules.value
    }
  }
  depends_on = [google_project_service.api]
}
