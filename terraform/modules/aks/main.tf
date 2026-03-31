# Azure AKS Cluster Module

variable "resource_group_name" { type = string }
variable "location" { type = string }
variable "environment" { type = string }
variable "cluster_name" { type = string }
variable "node_count" { type = number, default = 3 }
variable "vm_size" { type = string, default = "Standard_D4s_v3" }

resource "azurerm_resource_group" "sre" {
  name     = var.resource_group_name
  location = var.location
  tags     = { environment = var.environment, managed_by = "terraform" }
}

resource "azurerm_kubernetes_cluster" "primary" {
  name                = var.cluster_name
  location            = azurerm_resource_group.sre.location
  resource_group_name = azurerm_resource_group.sre.name
  dns_prefix          = var.cluster_name

  default_node_pool {
    name       = "default"
    node_count = var.node_count
    vm_size    = var.vm_size
    enable_auto_scaling = true
    min_count  = var.node_count
    max_count  = var.node_count * 2
  }

  identity { type = "SystemAssigned" }

  network_profile {
    network_plugin = "azure"
    network_policy = "calico"
  }

  oms_agent {
    log_analytics_workspace_id = azurerm_log_analytics_workspace.sre.id
  }

  tags = {
    environment = var.environment
    managed_by  = "terraform"
    team        = "sre"
  }
}

resource "azurerm_log_analytics_workspace" "sre" {
  name                = "${var.cluster_name}-logs"
  location            = azurerm_resource_group.sre.location
  resource_group_name = azurerm_resource_group.sre.name
  sku                 = "PerGB2018"
  retention_in_days   = 30
}

output "cluster_endpoint" { value = azurerm_kubernetes_cluster.primary.fqdn }
output "cluster_name" { value = azurerm_kubernetes_cluster.primary.name }
