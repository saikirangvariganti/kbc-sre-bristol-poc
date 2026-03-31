"""Unit tests for SRE toil reduction / incident runbooks."""
import sys
import os
import importlib.util

_root = os.path.join(os.path.dirname(__file__), '..', '..')
_spec = importlib.util.spec_from_file_location(
    "toil_reduction",
    os.path.join(_root, "scripts", "toil_reduction.py"),
)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)

Incident = _mod.Incident
Severity = _mod.Severity
Action = _mod.Action
RunbookAction = _mod.RunbookAction
classify_incident = _mod.classify_incident
execute_runbook = _mod.execute_runbook


class TestClassifyIncident:
    def test_crashloop_generates_restart(self):
        incident = Incident(
            alert_name="PodCrashLoopBackOff",
            service="api-svc",
            namespace="production",
            severity=Severity.WARNING,
            description="Pod restarting",
            labels={},
        )
        actions = classify_incident(incident)
        assert any(a.action == Action.RESTART_POD for a in actions)

    def test_critical_crashloop_includes_rollback(self):
        incident = Incident(
            alert_name="PodCrashLoopBackOff",
            service="api-svc",
            namespace="production",
            severity=Severity.CRITICAL,
            description="Pod restarting",
            labels={},
        )
        actions = classify_incident(incident)
        assert any(a.action == Action.ROLLBACK for a in actions)

    def test_rollback_requires_approval(self):
        incident = Incident(
            alert_name="PodCrashLoopBackOff",
            service="api-svc",
            namespace="production",
            severity=Severity.CRITICAL,
            description="Pod restarting",
            labels={},
        )
        actions = classify_incident(incident)
        rollback = [a for a in actions if a.action == Action.ROLLBACK][0]
        assert rollback.requires_approval is True

    def test_high_cpu_triggers_scale_up(self):
        incident = Incident(
            alert_name="HighCPUUtilization",
            service="data-svc",
            namespace="production",
            severity=Severity.WARNING,
            description="CPU > 90%",
            labels={},
        )
        actions = classify_incident(incident)
        assert any(a.action == Action.SCALE_UP for a in actions)

    def test_scale_up_has_max_replicas(self):
        incident = Incident(
            alert_name="HighCPUUtilization",
            service="data-svc",
            namespace="production",
            severity=Severity.WARNING,
            description="CPU > 90%",
            labels={},
        )
        actions = classify_incident(incident)
        scale = [a for a in actions if a.action == Action.SCALE_UP][0]
        assert "max_replicas" in scale.params

    def test_node_not_ready_triggers_drain(self):
        incident = Incident(
            alert_name="NodeNotReady",
            service="",
            namespace="kube-system",
            severity=Severity.CRITICAL,
            description="Node unresponsive",
            labels={"node": "gke-prod-3"},
        )
        actions = classify_incident(incident)
        assert any(a.action == Action.DRAIN_NODE for a in actions)

    def test_error_budget_burn_triggers_page(self):
        incident = Incident(
            alert_name="ErrorBudgetFastBurn",
            service="api-gateway",
            namespace="production",
            severity=Severity.CRITICAL,
            description="Fast burn",
            labels={},
        )
        actions = classify_incident(incident)
        assert any(a.action == Action.PAGE for a in actions)

    def test_unknown_alert_notifies_team(self):
        incident = Incident(
            alert_name="UnknownAlert123",
            service="mystery",
            namespace="default",
            severity=Severity.INFO,
            description="Unknown",
            labels={},
        )
        actions = classify_incident(incident)
        assert any(a.action == Action.NOTIFY for a in actions)


class TestExecuteRunbook:
    def test_dry_run_returns_dry_run_status(self):
        actions = [
            RunbookAction(Action.RESTART_POD, "ns/svc", {"grace_period": 30}),
        ]
        results = execute_runbook(actions, dry_run=True)
        assert results[0]["status"] == "dry_run"

    def test_execute_mode_marks_executed(self):
        actions = [
            RunbookAction(Action.RESTART_POD, "ns/svc", {"grace_period": 30}),
        ]
        results = execute_runbook(actions, dry_run=False)
        assert results[0]["status"] == "executed"

    def test_approval_required_blocks_execution(self):
        actions = [
            RunbookAction(Action.ROLLBACK, "ns/svc", {"revision": "prev"}, requires_approval=True),
        ]
        results = execute_runbook(actions, dry_run=False)
        assert results[0]["status"] == "pending_approval"

    def test_multiple_actions_all_processed(self):
        actions = [
            RunbookAction(Action.PAGE, "sre", {"urgency": "high"}),
            RunbookAction(Action.NOTIFY, "leads", {"message": "test"}),
        ]
        results = execute_runbook(actions, dry_run=True)
        assert len(results) == 2
