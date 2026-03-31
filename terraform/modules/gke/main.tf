# GCP GKE Cluster Module

variable "project_id" { type = string }
variable "region" { type = string }
variable "environment" { type = string }
variable "cluster_name" { type = string }
variable "node_count" { type = number, default = 3 }
variable "machine_type" { type = string, default = "e2-standard-4" }

resource "google_container_cluster" "primary" {
  name     = var.cluster_name
  location = var.region
  project  = var.project_id

  remove_default_node_pool = true
  initial_node_count       = 1

  network_policy { enabled = true }

  workload_identity_config {
    workload_pool = "${var.project_id}.svc.id.goog"
  }

  binary_authorization { evaluation_mode = "PROJECT_SINGLETON_POLICY" }

  logging_config {
    enable_components = ["SYSTEM_COMPONENTS", "WORKLOADS"]
  }

  monitoring_config {
    enable_components = ["SYSTEM_COMPONENTS"]
    managed_prometheus { enabled = true }
  }

  resource_labels = {
    environment = var.environment
    managed_by  = "terraform"
    team        = "sre"
  }
}

resource "google_container_node_pool" "primary_nodes" {
  name       = "${var.cluster_name}-node-pool"
  location   = var.region
  cluster    = google_container_cluster.primary.name
  node_count = var.node_count

  node_config {
    machine_type = var.machine_type
    oauth_scopes = ["https://www.googleapis.com/auth/cloud-platform"]

    metadata = {
      disable-legacy-endpoints = "true"
    }

    shielded_instance_config {
      enable_secure_boot          = true
      enable_integrity_monitoring = true
    }

    labels = {
      environment = var.environment
    }
  }

  autoscaling {
    min_node_count = var.node_count
    max_node_count = var.node_count * 2
  }
}

output "cluster_endpoint" { value = google_container_cluster.primary.endpoint }
output "cluster_name" { value = google_container_cluster.primary.name }
