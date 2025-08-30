# Configure Terraform and required providers
terraform {
  required_version = ">= 1.0"
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 5.0"
    }
  }
  
  # Remote state storage
  backend "gcs" {
    bucket = "insight-agent-terraform-state"
    prefix = "terraform/state"
  }
}

# Configure the Google Cloud Provider
provider "google" {
  project = var.project_id
  region  = var.region
}

# Enable required APIs
resource "google_project_service" "required_apis" {
  for_each = toset([
    "cloudbuild.googleapis.com",
    "run.googleapis.com",
    "artifactregistry.googleapis.com",
    "secretmanager.googleapis.com",
    "sql-component.googleapis.com",
    "sqladmin.googleapis.com",
    "vpcaccess.googleapis.com"
  ])
  
  service = each.value
  disable_on_destroy = false
}

# Create Artifact Registry repository
resource "google_artifact_registry_repository" "insight_agent_repo" {
  location      = var.region
  repository_id = "insight-agent"
  description   = "Docker repository for Insight-Agent application"
  format        = "DOCKER"
  
  depends_on = [google_project_service.required_apis]
}

# Create VPC for secure networking
resource "google_compute_network" "vpc_network" {
  name                    = "insight-agent-vpc"
  auto_create_subnetworks = false
}

resource "google_compute_subnetwork" "vpc_subnet" {
  name          = "insight-agent-subnet"
  ip_cidr_range = "10.0.0.0/24"
  region        = var.region
  network       = google_compute_network.vpc_network.id
}

# VPC Connector for Cloud Run
resource "google_vpc_access_connector" "connector" {
  name          = "insight-agent-connector"
  region        = var.region
  ip_cidr_range = "10.8.0.0/28"
  network       = google_compute_network.vpc_network.name
  
  depends_on = [google_project_service.required_apis]
}

# Cloud SQL Database (PostgreSQL)
resource "google_sql_database_instance" "postgres" {
  name             = "insight-agent-db"
  database_version = "POSTGRES_15"
  region           = var.region
  
  settings {
    tier                        = "db-f1-micro"
    availability_type          = "ZONAL"
    disk_size                  = 10
    disk_type                  = "PD_SSD"
    disk_autoresize            = true
    disk_autoresize_limit      = 100
    
    backup_configuration {
      enabled    = true
      start_time = "03:00"
    }
    
    ip_configuration {
      ipv4_enabled    = false
      private_network = google_compute_network.vpc_network.id
      require_ssl     = true
    }
  }
  
  deletion_protection = false
  depends_on = [google_project_service.required_apis]
}

# Database
resource "google_sql_database" "database" {
  name     = "insightagent"
  instance = google_sql_database_instance.postgres.name
}

# Database user
resource "google_sql_user" "db_user" {
  name     = "app_user"
  instance = google_sql_database_instance.postgres.name
  password = var.db_password
}

# Secret Manager for sensitive data
resource "google_secret_manager_secret" "db_password" {
  secret_id = "db-password"
  
  replication {
    auto {}
  }
  
  depends_on = [google_project_service.required_apis]
}

resource "google_secret_manager_secret_version" "db_password" {
  secret      = google_secret_manager_secret.db_password.id
  secret_data = var.db_password
}

# IAM for Cloud Run service
resource "google_service_account" "cloud_run_sa" {
  account_id   = "insight-agent-runner"
  display_name = "Insight Agent Cloud Run Service Account"
}

resource "google_project_iam_member" "cloud_run_permissions" {
  for_each = toset([
    "roles/cloudsql.client",
    "roles/secretmanager.secretAccessor",
    "roles/logging.logWriter",
    "roles/monitoring.metricWriter"
  ])
  
  project = var.project_id
  role    = each.value
  member  = "serviceAccount:${google_service_account.cloud_run_sa.email}"
}

# Cloud Run service
resource "google_cloud_run_v2_service" "insight_agent" {
  name     = "insight-agent"
  location = var.region
  
  template {
    service_account = google_service_account.cloud_run_sa.email
    
    vpc_access {
      connector = google_vpc_access_connector.connector.id
      egress    = "PRIVATE_RANGES_ONLY"
    }
    
    containers {
      image = "${var.region}-docker.pkg.dev/${var.project_id}/insight-agent/insight-agent:latest"
      
      ports {
        container_port = 8080
      }
      
      env {
        name  = "DATABASE_URL"
        value_source {
          secret_key_ref {
            secret  = google_secret_manager_secret.db_password.secret_id
            version = "latest"
          }
        }
      }
      
      env {
        name  = "ENVIRONMENT"
        value = var.environment
      }
      
      resources {
        limits = {
          cpu    = "1000m"
          memory = "512Mi"
        }
        
        cpu_idle = true
      }
      
      startup_probe {
        http_get {
          path = "/health"
          port = 8080
        }
        initial_delay_seconds = 5
        period_seconds        = 10
        timeout_seconds       = 5
        failure_threshold     = 3
      }
      
      liveness_probe {
        http_get {
          path = "/health"
          port = 8080
        }
        period_seconds    = 10
        timeout_seconds   = 5
        failure_threshold = 3
      }
    }
    
    scaling {
      min_instance_count = 0
      max_instance_count = 10
    }
  }
  
  traffic {
    type    = "TRAFFIC_TARGET_ALLOCATION_TYPE_LATEST"
    percent = 100
  }
  
  depends_on = [google_project_service.required_apis]
}

# Cloud Run IAM for private access (no public access)
# Remove this block to make the service private
# resource "google_cloud_run_service_iam_member" "public_access" {
#   location = google_cloud_run_v2_service.insight_agent.location
#   project  = google_cloud_run_v2_service.insight_agent.project
#   service  = google_cloud_run_v2_service.insight_agent.name
#   role     = "roles/run.invoker"
#   member   = "allUsers"
# }