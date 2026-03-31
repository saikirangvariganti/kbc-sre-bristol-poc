"""Unit tests for SRE error budget calculations."""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))


def calculate_error_budget_remaining(
    total_requests: int,
    failed_requests: int,
    slo_target: float,
    window_days: int = 30,
) -> dict:
    """Calculate error budget status."""
    if total_requests == 0:
        return {"error_rate": 0.0, "budget_remaining_pct": 100.0, "budget_exhausted": False}

    error_rate = failed_requests / total_requests
    allowed_error_rate = 1 - slo_target
    budget_consumed = error_rate / allowed_error_rate if allowed_error_rate > 0 else float('inf')
    budget_remaining = max(0.0, 1 - budget_consumed)

    return {
        "error_rate": error_rate,
        "allowed_error_rate": allowed_error_rate,
        "budget_consumed_pct": budget_consumed * 100,
        "budget_remaining_pct": budget_remaining * 100,
        "budget_exhausted": budget_remaining <= 0,
    }


def calculate_burn_rate(
    error_rate_window: float,
    slo_target: float,
) -> float:
    """Calculate error budget burn rate multiplier."""
    allowed = 1 - slo_target
    if allowed == 0:
        return float('inf')
    return error_rate_window / allowed


class TestErrorBudgetRemaining:
    def test_no_errors_full_budget(self):
        result = calculate_error_budget_remaining(10000, 0, 0.9995)
        assert result["budget_remaining_pct"] == 100.0
        assert result["budget_exhausted"] is False

    def test_within_budget(self):
        # 0.05% SLO allows 5 errors per 10000
        result = calculate_error_budget_remaining(10000, 3, 0.9995)
        assert result["budget_remaining_pct"] > 0
        assert result["budget_exhausted"] is False

    def test_exactly_at_budget(self):
        # 0.05% of 10000 = 5 errors allowed
        result = calculate_error_budget_remaining(10000, 5, 0.9995)
        assert abs(result["budget_remaining_pct"]) < 0.01
        assert result["budget_exhausted"] is True

    def test_budget_exceeded(self):
        result = calculate_error_budget_remaining(10000, 10, 0.9995)
        assert result["budget_remaining_pct"] == 0.0
        assert result["budget_exhausted"] is True

    def test_zero_requests(self):
        result = calculate_error_budget_remaining(0, 0, 0.9995)
        assert result["budget_remaining_pct"] == 100.0

    def test_different_slo_targets(self):
        # 99.9% SLO allows more errors
        r1 = calculate_error_budget_remaining(10000, 8, 0.999)
        # 99.99% SLO allows fewer errors
        r2 = calculate_error_budget_remaining(10000, 8, 0.9999)
        assert r1["budget_remaining_pct"] > r2["budget_remaining_pct"]


class TestBurnRate:
    def test_normal_burn_rate(self):
        # Error rate equals allowed rate — burn rate = 1x
        rate = calculate_burn_rate(0.0005, 0.9995)
        assert abs(rate - 1.0) < 0.01

    def test_fast_burn_rate(self):
        # 14.4x burn rate
        rate = calculate_burn_rate(0.0005 * 14.4, 0.9995)
        assert abs(rate - 14.4) < 0.1

    def test_zero_error_rate(self):
        rate = calculate_burn_rate(0.0, 0.9995)
        assert rate == 0.0

    def test_slow_burn_rate(self):
        rate = calculate_burn_rate(0.0005 * 6.0, 0.9995)
        assert abs(rate - 6.0) < 0.1
