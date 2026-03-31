"""Unit tests for multi-cloud cost optimizer."""
import sys
import os
import importlib.util

_root = os.path.join(os.path.dirname(__file__), '..', '..')
_spec = importlib.util.spec_from_file_location(
    "cost_optimizer",
    os.path.join(_root, "sre", "cost-management", "cost_optimizer.py"),
)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)

CloudResource = _mod.CloudResource
analyze_resource = _mod.analyze_resource
check_reserved_instance_opportunity = _mod.check_reserved_instance_opportunity
check_spot_preemptible_opportunity = _mod.check_spot_preemptible_opportunity
generate_cost_report = _mod.generate_cost_report


class TestAnalyzeResource:
    def test_idle_resource_recommended_terminate(self):
        r = CloudResource("GCP", "VM", "idle-vm", "eu-west2", 100.0, 5.0, 3.0)
        result = analyze_resource(r)
        assert "TERMINATE" in result.recommendation
        assert result.potential_savings == 100.0

    def test_underutilized_resource_recommended_downsize(self):
        r = CloudResource("AWS", "EC2", "under-ec2", "eu-west-2", 200.0, 20.0, 25.0)
        result = analyze_resource(r)
        assert "DOWNSIZE" in result.recommendation
        assert result.potential_savings == 100.0

    def test_overutilized_resource_recommended_upsize(self):
        r = CloudResource("Azure", "VM", "hot-vm", "uksouth", 300.0, 90.0, 85.0)
        result = analyze_resource(r)
        assert "UPSIZE" in result.recommendation
        assert result.potential_savings == 0.0

    def test_rightsized_resource_ok(self):
        r = CloudResource("GCP", "GKE", "ok-node", "eu-west2", 400.0, 55.0, 60.0)
        result = analyze_resource(r)
        assert "OK" in result.recommendation
        assert result.potential_savings == 0.0

    def test_boundary_idle_cpu_10_mem_10(self):
        r = CloudResource("AWS", "EC2", "edge-1", "eu-west-2", 150.0, 10.0, 10.0)
        result = analyze_resource(r)
        # Exactly at boundary — should be DOWNSIZE not TERMINATE
        assert "DOWNSIZE" in result.recommendation

    def test_boundary_underutilized_cpu_30(self):
        r = CloudResource("AWS", "EC2", "edge-2", "eu-west-2", 150.0, 30.0, 30.0)
        result = analyze_resource(r)
        assert "OK" in result.recommendation


class TestReservedInstanceOpportunity:
    def test_utilized_resource_has_ri_opportunity(self):
        r = CloudResource("AWS", "EC2", "prod-1", "eu-west-2", 400.0, 60.0, 55.0)
        result = check_reserved_instance_opportunity(r, commitment_months=12)
        assert result is not None
        assert result["monthly_savings"] == 120.0

    def test_underutilized_resource_no_ri(self):
        r = CloudResource("AWS", "EC2", "dev-1", "eu-west-2", 400.0, 15.0, 20.0)
        result = check_reserved_instance_opportunity(r)
        assert result is None

    def test_3_year_commitment_higher_savings(self):
        r = CloudResource("GCP", "GKE", "prod-1", "eu-west2", 400.0, 70.0, 65.0)
        result = check_reserved_instance_opportunity(r, commitment_months=36)
        assert result is not None
        assert result["monthly_savings"] == 200.0

    def test_annual_savings_calculation(self):
        r = CloudResource("Azure", "AKS", "prod-1", "uksouth", 600.0, 50.0, 55.0)
        result = check_reserved_instance_opportunity(r, commitment_months=12)
        assert result["annual_savings"] == result["monthly_savings"] * 12


class TestSpotPreemptibleOpportunity:
    def test_batch_worker_is_spot_candidate(self):
        r = CloudResource("AWS", "EC2", "eks-batch-worker-1", "eu-west-2", 400.0, 50.0, 45.0)
        result = check_spot_preemptible_opportunity(r)
        assert result is not None
        assert result["monthly_savings"] == 240.0

    def test_prod_resource_not_spot_candidate(self):
        r = CloudResource("AWS", "EC2", "eks-prod-node-1", "eu-west-2", 400.0, 50.0, 45.0)
        result = check_spot_preemptible_opportunity(r)
        assert result is None

    def test_test_runner_is_spot_candidate(self):
        r = CloudResource("GCP", "VM", "eks-test-runner-1", "eu-west2", 200.0, 40.0, 30.0)
        result = check_spot_preemptible_opportunity(r)
        assert result is not None

    def test_dev_resource_is_spot_candidate(self):
        r = CloudResource("Azure", "VM", "aks-dev-node-1", "uksouth", 300.0, 30.0, 25.0)
        result = check_spot_preemptible_opportunity(r)
        assert result is not None


class TestGenerateCostReport:
    def test_report_total_cost(self):
        resources = [
            CloudResource("GCP", "VM", "a", "r", 100.0, 50.0, 50.0),
            CloudResource("AWS", "EC2", "b", "r", 200.0, 50.0, 50.0),
        ]
        report = generate_cost_report(resources)
        assert report.total_monthly_cost == 300.0

    def test_report_includes_all_resources(self):
        resources = [
            CloudResource("GCP", "VM", "a", "r", 100.0, 5.0, 5.0),
            CloudResource("AWS", "EC2", "b", "r", 200.0, 80.0, 70.0),
        ]
        report = generate_cost_report(resources)
        assert len(report.resources) == 2

    def test_report_savings_include_idle_resources(self):
        resources = [
            CloudResource("GCP", "VM", "idle-1", "r", 100.0, 5.0, 5.0),
        ]
        report = generate_cost_report(resources)
        assert report.total_potential_savings == 100.0

    def test_empty_resources_list(self):
        report = generate_cost_report([])
        assert report.total_monthly_cost == 0.0
        assert len(report.resources) == 0
