# Multi-cloud infrastructure outputs

output "cluster_endpoints" {
  value = {
    gke = module.gke.cluster_endpoint
    aks = module.aks.cluster_endpoint
    eks = module.eks.cluster_endpoint
  }
  description = "Kubernetes cluster endpoints across all clouds"
}

output "cluster_names" {
  value = {
    gke = module.gke.cluster_name
    aks = module.aks.cluster_name
    eks = module.eks.cluster_name
  }
}
