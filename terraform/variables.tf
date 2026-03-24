variable "gcp_project_id" {
  description = "The GCP project ID"
  type        = string
}

variable "gcp_region" {
  description = "The GCP region"
  type        = string
}

variable "gcp_org_id" {
  description = "The GCP organization ID"
  type        = string
}

variable "vpc_network_id" {
  description = "VPC Network ID for Cloud SQL private IP connection"
  type        = string
}

variable "db_password" {
  description = "Database Master Password"
  type        = string
  sensitive   = true
}
