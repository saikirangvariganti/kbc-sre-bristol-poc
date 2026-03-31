#!/usr/bin/env python3
"""
Multi-Cloud Cost Optimizer
Analyzes spend across GCP, Azure, and AWS; generates right-sizing
and savings recommendations.
"""
import json
from dataclasses import dataclass, field, asdict
from typing import Optional


@dataclass
class CloudResource:
    provider: str
    resource_type: str
    resource_id: str
    region: str
    monthly_cost: float
    cpu_utilization: float  # 0-100
    memory_utilization: float  # 0-100
    recommendation: str = ""
    potential_savings: float = 0.0


@dataclass
class CostReport:
    total_monthly_cost: float = 0.0
    total_potential_savings: float = 0.0
    resources: list = field(default_factory=list)
    recommendations: list = field(default_factory=list)


def analyze_resource(resource: CloudResource) -> CloudResource:
    """Analyze a single resource and generate recommendations."""
    if resource.cpu_utilization < 10 and resource.memory_utilization < 10:
        resource.recommendation = "TERMINATE: Resource is idle"
        resource.potential_savings = resource.monthly_cost
    elif resource.cpu_utilization < 30 and resource.memory_utilization < 40:
        resource.recommendation = "DOWNSIZE: Resource is underutilized"
        resource.potential_savings = resource.monthly_cost * 0.5
    elif resource.cpu_utilization > 80 or resource.memory_utilization > 80:
        resource.recommendation = "UPSIZE: Resource is over-utilized (reliability risk)"
        resource.potential_savings = 0.0
    else:
        resource.recommendation = "OK: Resource is right-sized"
        resource.potential_savings = 0.0
    return resource


def check_reserved_instance_opportunity(
    resource: CloudResource,
    commitment_months: int = 12,
) -> Optional[dict]:
    """Check if a resource would benefit from reserved/committed pricing."""
    if resource.cpu_utilization < 30:
        return None  # Don't commit to underutilized resources

    savings_pct = 0.30 if commitment_months == 12 else 0.50
    monthly_savings = resource.monthly_cost * savings_pct

    return {
        "resource_id": resource.resource_id,
        "provider": resource.provider,
        "commitment_months": commitment_months,
        "current_monthly_cost": resource.monthly_cost,
        "committed_monthly_cost": resource.monthly_cost * (1 - savings_pct),
        "monthly_savings": monthly_savings,
        "annual_savings": monthly_savings * 12,
    }


def check_spot_preemptible_opportunity(resource: CloudResource) -> Optional[dict]:
    """Check if a workload can use spot/preemptible instances."""
    non_critical_types = ["batch", "worker", "test", "dev", "staging"]
    is_candidate = any(t in resource.resource_id.lower() for t in non_critical_types)

    if not is_candidate:
        return None

    savings_pct = 0.60  # Typical spot savings
    return {
        "resource_id": resource.resource_id,
        "provider": resource.provider,
        "current_monthly_cost": resource.monthly_cost,
        "spot_monthly_cost": resource.monthly_cost * (1 - savings_pct),
        "monthly_savings": resource.monthly_cost * savings_pct,
    }


def generate_cost_report(resources: list[CloudResource]) -> CostReport:
    """Generate a full cost optimization report."""
    report = CostReport()

    for resource in resources:
        analyzed = analyze_resource(resource)
        report.resources.append(asdict(analyzed))
        report.total_monthly_cost += analyzed.monthly_cost
        report.total_potential_savings += analyzed.potential_savings

        # Check for reserved instance opportunities
        ri_opportunity = check_reserved_instance_opportunity(analyzed)
        if ri_opportunity:
            report.recommendations.append({
                "type": "reserved_instance",
                **ri_opportunity,
            })

        # Check for spot/preemptible opportunities
        spot_opportunity = check_spot_preemptible_opportunity(analyzed)
        if spot_opportunity:
            report.recommendations.append({
                "type": "spot_preemptible",
                **spot_opportunity,
            })

    return report


# Example usage / demo data
DEMO_RESOURCES = [
    CloudResource("GCP", "GKE Node", "gke-prod-node-1", "europe-west2", 450.0, 65.0, 70.0),
    CloudResource("GCP", "GKE Node", "gke-dev-node-1", "europe-west2", 450.0, 8.0, 5.0),
    CloudResource("Azure", "AKS Node", "aks-prod-node-1", "uksouth", 380.0, 55.0, 60.0),
    CloudResource("Azure", "AKS Node", "aks-staging-worker-1", "uksouth", 380.0, 20.0, 25.0),
    CloudResource("AWS", "EKS Node", "eks-prod-node-1", "eu-west-2", 400.0, 72.0, 68.0),
    CloudResource("AWS", "EKS Node", "eks-batch-worker-1", "eu-west-2", 400.0, 40.0, 35.0),
    CloudResource("AWS", "EC2", "eks-test-runner-1", "eu-west-2", 200.0, 5.0, 3.0),
]


if __name__ == "__main__":
    report = generate_cost_report(DEMO_RESOURCES)
    print(json.dumps(asdict(report), indent=2))
    print(f"\nTotal Monthly Cost: £{report.total_monthly_cost:,.2f}")
    print(f"Potential Savings:  £{report.total_potential_savings:,.2f}")
    print(f"Savings Percentage: {report.total_potential_savings / report.total_monthly_cost * 100:.1f}%")
