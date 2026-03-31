#!/usr/bin/env python3
"""
SRE Toil Reduction — Automated Incident Runbooks
Self-healing actions for common Kubernetes issues.
"""
import json
from dataclasses import dataclass
from enum import Enum
from typing import Optional


class Severity(Enum):
    CRITICAL = "critical"
    WARNING = "warning"
    INFO = "info"


class Action(Enum):
    RESTART_POD = "restart_pod"
    SCALE_UP = "scale_up"
    DRAIN_NODE = "drain_node"
    ROLLBACK = "rollback"
    NOTIFY = "notify"
    PAGE = "page"


@dataclass
class Incident:
    alert_name: str
    service: str
    namespace: str
    severity: Severity
    description: str
    labels: dict


@dataclass
class RunbookAction:
    action: Action
    target: str
    params: dict
    requires_approval: bool = False


def classify_incident(incident: Incident) -> list[RunbookAction]:
    """Classify incident and return automated actions."""
    actions = []

    if incident.alert_name == "PodCrashLoopBackOff":
        actions.append(RunbookAction(
            action=Action.RESTART_POD,
            target=f"{incident.namespace}/{incident.service}",
            params={"grace_period": 30},
        ))
        if incident.severity == Severity.CRITICAL:
            actions.append(RunbookAction(
                action=Action.ROLLBACK,
                target=f"{incident.namespace}/{incident.service}",
                params={"revision": "previous"},
                requires_approval=True,
            ))

    elif incident.alert_name == "HighCPUUtilization":
        actions.append(RunbookAction(
            action=Action.SCALE_UP,
            target=f"{incident.namespace}/{incident.service}",
            params={"replicas_delta": 2, "max_replicas": 10},
        ))

    elif incident.alert_name == "NodeNotReady":
        actions.append(RunbookAction(
            action=Action.DRAIN_NODE,
            target=incident.labels.get("node", "unknown"),
            params={"force": False, "delete_emptydir_data": True},
            requires_approval=True,
        ))

    elif incident.alert_name == "ErrorBudgetFastBurn":
        actions.append(RunbookAction(
            action=Action.PAGE,
            target="sre-oncall",
            params={"channel": "#sre-incidents", "urgency": "high"},
        ))
        actions.append(RunbookAction(
            action=Action.NOTIFY,
            target="engineering-leads",
            params={"message": f"Error budget fast burn on {incident.service}"},
        ))

    else:
        actions.append(RunbookAction(
            action=Action.NOTIFY,
            target="sre-team",
            params={"message": f"Unclassified alert: {incident.alert_name}"},
        ))

    return actions


def execute_runbook(actions: list[RunbookAction], dry_run: bool = True) -> list[dict]:
    """Execute runbook actions (dry_run mode for POC)."""
    results = []
    for action in actions:
        result = {
            "action": action.action.value,
            "target": action.target,
            "params": action.params,
            "requires_approval": action.requires_approval,
            "status": "dry_run" if dry_run else "executed",
        }
        if action.requires_approval and not dry_run:
            result["status"] = "pending_approval"
        results.append(result)
    return results


if __name__ == "__main__":
    # Demo: simulate an incident
    incident = Incident(
        alert_name="ErrorBudgetFastBurn",
        service="api-gateway",
        namespace="production",
        severity=Severity.CRITICAL,
        description="API gateway burning error budget at 15x rate",
        labels={"service": "api-gateway", "cluster": "gke-prod"},
    )
    actions = classify_incident(incident)
    results = execute_runbook(actions, dry_run=True)
    print(json.dumps(results, indent=2))
