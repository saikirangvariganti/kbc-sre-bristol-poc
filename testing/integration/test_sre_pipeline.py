"""Integration tests for the SRE pipeline — cost + toil + error budgets."""
import sys
import os
import importlib.util

_root = os.path.join(os.path.dirname(__file__), '..', '..')

_spec1 = importlib.util.spec_from_file_location(
    "cost_optimizer",
    os.path.join(_root, "sre", "cost-management", "cost_optimizer.py"),
)
_mod1 = importlib.util.module_from_spec(_spec1)
_spec1.loader.exec_module(_mod1)
CloudResource = _mod1.CloudResource
analyze_resource = _mod1.analyze_resource
generate_cost_report = _mod1.generate_cost_report
check_reserved_instance_opportunity = _mod1.check_reserved_instance_opportunity

_spec2 = importlib.util.spec_from_file_location(
    "toil_reduction",
    os.path.join(_root, "scripts", "toil_reduction.py"),
)
_mod2 = importlib.util.module_from_spec(_spec2)
_spec2.loader.exec_module(_mod2)
Incident = _mod2.Incident
Severity = _mod2.Severity
Action = _mod2.Action
classify_incident = _mod2.classify_incident
execute_runbook = _mod2.execute_runbook


class TestCostToIncidentPipeline:
    """Test that cost analysis findings trigger appropriate SRE responses."""

    def test_overutilized_resource_triggers_scale_concern(self):
        """An overutilized resource should be flagged as reliability risk."""
        resource = CloudResource("GCP", "GKE", "prod-hot", "eu-west2", 500.0, 95.0, 90.0)
        analyzed = analyze_resource(resource)
        assert "UPSIZE" in analyzed.recommendation
        # This should correlate with a HighCPU alert in practice
        incident = Incident(
            alert_name="HighCPUUtilization",
            service="prod-hot",
            namespace="production",
            severity=Severity.WARNING,
            description="Resource over-utilized",
            labels={},
        )
        actions = classify_incident(incident)
        assert any(a.action == Action.SCALE_UP for a in actions)

    def test_idle_resource_no_incident_needed(self):
        """Idle resources should be cost-optimized, not incident-managed."""
        resource = CloudResource("AWS", "EC2", "idle-vm", "eu-west-2", 300.0, 2.0, 3.0)
        analyzed = analyze_resource(resource)
        assert "TERMINATE" in analyzed.recommendation
        assert analyzed.potential_savings == 300.0

    def test_full_pipeline_report_with_actions(self):
        """End-to-end: resources -> cost report -> incident -> runbook."""
        resources = [
            CloudResource("GCP", "GKE", "prod-1", "eu-west2", 500.0, 92.0, 88.0),
            CloudResource("AWS", "EC2", "batch-worker-1", "eu-west-2", 200.0, 30.0, 25.0),
            CloudResource("Azure", "AKS", "idle-dev-1", "uksouth", 400.0, 3.0, 2.0),
        ]
        report = generate_cost_report(resources)
        assert report.total_monthly_cost == 1100.0
        assert report.total_potential_savings > 0

        # Simulate incident from the overutilized resource
        incident = Incident(
            alert_name="HighCPUUtilization",
            service="prod-1",
            namespace="production",
            severity=Severity.WARNING,
            description="GKE node overloaded",
            labels={},
        )
        actions = classify_incident(incident)
        results = execute_runbook(actions, dry_run=True)
        assert len(results) > 0
        assert all(r["status"] == "dry_run" for r in results)


class TestMultiCloudCostIntegration:
    """Test cost optimizer across all three cloud providers."""

    def test_cross_provider_report(self):
        resources = [
            CloudResource("GCP", "GKE", "gke-1", "eu-west2", 500.0, 60.0, 55.0),
            CloudResource("Azure", "AKS", "aks-1", "uksouth", 400.0, 50.0, 45.0),
            CloudResource("AWS", "EKS", "eks-1", "eu-west-2", 450.0, 55.0, 50.0),
        ]
        report = generate_cost_report(resources)
        providers = set(r["provider"] for r in report.resources)
        assert providers == {"GCP", "Azure", "AWS"}

    def test_ri_recommendations_across_providers(self):
        resources = [
            CloudResource("GCP", "GKE", "gke-prod", "eu-west2", 600.0, 70.0, 65.0),
            CloudResource("Azure", "AKS", "aks-prod", "uksouth", 500.0, 60.0, 55.0),
            CloudResource("AWS", "EKS", "eks-prod", "eu-west-2", 550.0, 65.0, 60.0),
        ]
        report = generate_cost_report(resources)
        ri_recs = [r for r in report.recommendations if r["type"] == "reserved_instance"]
        assert len(ri_recs) == 3  # One per provider
