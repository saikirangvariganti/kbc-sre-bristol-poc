"""Shared pytest fixtures for SRE testing framework."""
import pytest
import json
from pathlib import Path


@pytest.fixture
def sample_cloud_resources():
    """Sample cloud resources for cost optimizer tests."""
    from sre.cost_management.cost_optimizer import CloudResource
    return [
        CloudResource("GCP", "GKE Node", "gke-prod-node-1", "europe-west2", 450.0, 65.0, 70.0),
        CloudResource("GCP", "GKE Node", "gke-dev-node-1", "europe-west2", 450.0, 8.0, 5.0),
        CloudResource("Azure", "AKS Node", "aks-prod-node-1", "uksouth", 380.0, 55.0, 60.0),
        CloudResource("AWS", "EKS Node", "eks-batch-worker-1", "eu-west-2", 400.0, 40.0, 35.0),
        CloudResource("AWS", "EC2", "eks-test-runner-1", "eu-west-2", 200.0, 5.0, 3.0),
    ]


@pytest.fixture
def slo_config():
    """Sample SLO configuration."""
    return {
        "service": "api-gateway",
        "target": 0.9995,
        "window_days": 30,
        "burn_rate_thresholds": {
            "fast": 14.4,
            "slow": 6.0,
        },
    }


@pytest.fixture
def sample_incident():
    """Sample incident for runbook tests."""
    from scripts.toil_reduction import Incident, Severity
    return Incident(
        alert_name="PodCrashLoopBackOff",
        service="payment-service",
        namespace="production",
        severity=Severity.CRITICAL,
        description="Pod restarting repeatedly",
        labels={"pod": "payment-svc-abc123", "node": "gke-prod-node-2"},
    )
