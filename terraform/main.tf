# Multi-Cloud SRE Infrastructure — Root Module
# Deploys GKE (GCP), AKS (Azure), and EKS (AWS) clusters

terraform {
  required_version = ">= 1.5.0"
  required_providers {
    google = { source = "hashicorp/google", version = "~> 5.0" }
    azurerm = { source = "hashicorp/azurerm", version = "~> 3.0" }
    aws = { source = "hashicorp/aws", version = "~> 5.0" }
  }
  backend "gcs" {
    bucket = "kbc-sre-terraform-state"
    prefix = "multi-cloud"
  }
}

variable "project_id" { default = "kbc-sre-project" }
variable "region_gcp" { default = "europe-west2" }
variable "region_azure" { default = "uksouth" }
variable "region_aws" { default = "eu-west-2" }
variable "environment" { default = "production" }

module "gke" {
  source       = "./modules/gke"
  project_id   = var.project_id
  region       = var.region_gcp
  environment  = var.environment
  cluster_name = "kbc-sre-gke-${var.environment}"
  node_count   = 3
  machine_type = "e2-standard-4"
}

module "aks" {
  source              = "./modules/aks"
  resource_group_name = "kbc-sre-${var.environment}-rg"
  location            = var.region_azure
  environment         = var.environment
  cluster_name        = "kbc-sre-aks-${var.environment}"
  node_count          = 3
  vm_size             = "Standard_D4s_v3"
}

module "eks" {
  source       = "./modules/eks"
  region       = var.region_aws
  environment  = var.environment
  cluster_name = "kbc-sre-eks-${var.environment}"
  node_count   = 3
  instance_type = "t3.xlarge"
}

module "networking" {
  source      = "./modules/networking"
  environment = var.environment
  gcp_region  = var.region_gcp
  aws_region  = var.region_aws
}

output "gke_endpoint" { value = module.gke.cluster_endpoint }
output "aks_endpoint" { value = module.aks.cluster_endpoint }
output "eks_endpoint" { value = module.eks.cluster_endpoint }
