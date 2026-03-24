terraform {
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "4.51.0"
    }
  }
}

provider "google" {
  project = var.gcp_project_id
  region  = var.gcp_region
}

resource "google_project" "project" {
  project_id = var.gcp_project_id
  name       = var.gcp_project_id
  org_id     = var.gcp_org_id
}

# Add Cloud SQL PostgreSQL Instance for enterprise database backend
resource "google_sql_database_instance" "postgres_instance" {
  name             = "bank-postgres-db"
  database_version = "POSTGRES_14"
  region           = var.gcp_region

  settings {
    tier = "db-f1-micro"
    
    backup_configuration {
      enabled = true
      start_time = "02:00"
    }
    
    ip_configuration {
      ipv4_enabled = false
      private_network = var.vpc_network_id
    }
  }

  deletion_protection  = true
}

resource "google_sql_database" "database" {
  name     = "customer_db"
  instance = google_sql_database_instance.postgres_instance.name
}

resource "google_sql_user" "users" {
  name     = "db_user"
  instance = google_sql_database_instance.postgres_instance.name
  password = var.db_password
}

# Add Cloud Run deployment for Python Backend
resource "google_cloud_run_service" "backend_service" {
  name     = "bank-customer-api"
  location = var.gcp_region

  template {
    spec {
      containers {
        image = "gcr.io/${var.gcp_project_id}/bank-api:latest"
        
        env {
          name  = "DATABASE_URL"
          value = "postgresql://db_user:${var.db_password}@/customer_db?host=/cloudsql/${var.gcp_project_id}:${var.gcp_region}:${google_sql_database_instance.postgres_instance.name}"
        }
      }
    }
  }

  traffic {
    percent         = 100
    latest_revision = true
  }
}
