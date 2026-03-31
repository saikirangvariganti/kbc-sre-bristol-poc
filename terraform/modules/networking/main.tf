# Cross-Cloud Networking Module
# VPC peering, firewall rules, and network policies

variable "environment" { type = string }
variable "gcp_region" { type = string }
variable "aws_region" { type = string }

# GCP VPC for GKE
resource "google_compute_network" "sre_vpc" {
  name                    = "kbc-sre-vpc-${var.environment}"
  auto_create_subnetworks = false
}

resource "google_compute_subnetwork" "gke_subnet" {
  name          = "gke-subnet-${var.environment}"
  ip_cidr_range = "10.10.0.0/20"
  region        = var.gcp_region
  network       = google_compute_network.sre_vpc.id

  secondary_ip_range {
    range_name    = "pods"
    ip_cidr_range = "10.20.0.0/14"
  }

  secondary_ip_range {
    range_name    = "services"
    ip_cidr_range = "10.24.0.0/20"
  }
}

# Firewall rules — allow internal mesh traffic
resource "google_compute_firewall" "allow_mesh" {
  name    = "allow-istio-mesh-${var.environment}"
  network = google_compute_network.sre_vpc.name

  allow {
    protocol = "tcp"
    ports    = ["15000-15099", "443", "8080", "9090"]
  }

  source_ranges = ["10.0.0.0/8"]
  target_tags   = ["sre-mesh"]
}

resource "google_compute_firewall" "deny_all_ingress" {
  name     = "deny-all-ingress-${var.environment}"
  network  = google_compute_network.sre_vpc.name
  priority = 65534

  deny { protocol = "all" }

  source_ranges = ["0.0.0.0/0"]
}

output "gcp_vpc_id" { value = google_compute_network.sre_vpc.id }
output "gke_subnet_id" { value = google_compute_subnetwork.gke_subnet.id }
