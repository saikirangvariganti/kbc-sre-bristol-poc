# KBC SRE Bristol POC — Multi-Cloud Site Reliability Engineering Platform

Multi-cloud SRE platform demonstrating reliability engineering across GCP, Azure, and AWS with service mesh, API gateway, container security, error budget tracking, cost management, and automated testing.

## Architecture

```
                    ┌─────────────────────────────────────┐
                    │         Apigee API Gateway           │
                    │    (Rate Limiting, Auth, Routing)     │
                    └──────────────┬──────────────────────┘
                                   │
                    ┌──────────────▼──────────────────────┐
                    │       Istio Service Mesh              │
                    │   (mTLS, Traffic Shaping, Canary)     │
                    └──┬───────────┬───────────┬──────────┘
                       │           │           │
              ┌────────▼──┐ ┌─────▼─────┐ ┌───▼────────┐
              │  GCP GKE  │ │ Azure AKS │ │  AWS EKS   │
              │  Cluster  │ │  Cluster  │ │  Cluster   │
              └───────────┘ └───────────┘ └────────────┘
                       │           │           │
              ┌────────▼───────────▼───────────▼────────┐
              │     Prometheus + Grafana + Loki          │
              │  (SLIs/SLOs, Error Budgets, Alerting)   │
              └─────────────────────────────────────────┘
```

## Components

| Component | Path | Description |
|-----------|------|-------------|
| **Terraform IaC** | `terraform/` | Multi-cloud infrastructure (GKE, AKS, EKS) |
| **Istio Service Mesh** | `service-mesh/` | mTLS, traffic policies, canary routing |
| **Apigee API Gateway** | `api-gateway/` | Rate limiting, authentication, API routing |
| **Container Security** | `container-security/` | Trivy scanning, Falco runtime protection |
| **SRE Error Budgets** | `sre/error-budgets/` | Prometheus rules, SLI/SLO definitions |
| **Cost Management** | `sre/cost-management/` | Multi-cloud cost optimization scripts |
| **Grafana Dashboards** | `sre/dashboards/` | SRE overview, error budget burn-rate |
| **Automated Testing** | `testing/` | Unit, integration, load tests |
| **CI/CD** | `.github/workflows/` | GitHub Actions pipeline |

## Quick Start

```bash
# 1. Deploy infrastructure
cd terraform && terraform init && terraform plan

# 2. Install Istio service mesh
kubectl apply -f service-mesh/istio/

# 3. Deploy container security
kubectl apply -f container-security/runtime/falco-daemonset.yaml

# 4. Apply SRE monitoring
kubectl apply -f sre/error-budgets/
kubectl apply -f sre/dashboards/

# 5. Run tests
python -m pytest testing/ -v
```

## SRE Strategy

- **Error Budgets**: 99.95% availability target, burn-rate alerting at 1h/6h/3d windows
- **SLIs**: Request latency (p99 < 500ms), error rate (< 0.1%), availability
- **Toil Reduction**: Automated incident runbooks, self-healing pod restarts
- **Cost Management**: Cross-cloud spend tracking, right-sizing recommendations

## Tech Stack

GCP (GKE) · Azure (AKS) · AWS (EKS) · Terraform · Kubernetes · Docker · Istio · Apigee · Trivy · Falco · Prometheus · Grafana · Loki · Python · Bash · Go · k6
