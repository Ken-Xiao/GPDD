"""Security and audit framework for GPDD.

Provides data classification, operation audit logging, and basic permission modeling.
"""
from __future__ import annotations

import json
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any


# --- Data Classification ---

class DataClassification(str, Enum):
    PUBLIC = "公开"
    INTERNAL = "内部"
    CONFIDENTIAL = "机密"
    RESTRICTED = "绝密"


# Default classification for different data types
DATA_CLASSIFICATION_MAP: dict[str, DataClassification] = {
    "file_inventory": DataClassification.INTERNAL,
    "fund_records": DataClassification.CONFIDENTIAL,
    "project_records": DataClassification.CONFIDENTIAL,
    "finding_records": DataClassification.CONFIDENTIAL,
    "balance_sheets": DataClassification.RESTRICTED,
    "income_statements": DataClassification.RESTRICTED,
    "cash_flows": DataClassification.RESTRICTED,
    "report_sections": DataClassification.CONFIDENTIAL,
    "slide_plans": DataClassification.INTERNAL,
    "review_decisions": DataClassification.CONFIDENTIAL,
    "final_manifest": DataClassification.CONFIDENTIAL,
}


def classify_data(data_type: str) -> DataClassification:
    """Get the classification level for a data type."""
    return DATA_CLASSIFICATION_MAP.get(data_type, DataClassification.INTERNAL)


# --- Audit Log ---

@dataclass
class AuditEntry:
    timestamp: str
    user: str
    action: str
    resource: str
    resource_type: str
    details: dict[str, Any] = field(default_factory=dict)
    classification: str = "内部"
    result: str = "success"
    ip_address: str = ""
    session_id: str = ""


class AuditLogger:
    """Append-only audit logger for tracking all data operations."""

    def __init__(self, log_path: Path):
        self.log_path = log_path
        self.log_path.parent.mkdir(parents=True, exist_ok=True)

    def log(
        self,
        user: str,
        action: str,
        resource: str,
        resource_type: str = "",
        details: dict[str, Any] | None = None,
        result: str = "success",
    ) -> AuditEntry:
        entry = AuditEntry(
            timestamp=datetime.now().isoformat(timespec="seconds"),
            user=user,
            action=action,
            resource=resource,
            resource_type=resource_type,
            details=details or {},
            classification=classify_data(resource_type).value,
            result=result,
        )
        # Append-only write
        with open(self.log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(asdict(entry), ensure_ascii=False) + "\n")
        return entry

    def read_log(self, limit: int = 100) -> list[AuditEntry]:
        """Read the most recent audit entries."""
        if not self.log_path.exists():
            return []
        entries = []
        with open(self.log_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        entries.append(AuditEntry(**json.loads(line)))
                    except (json.JSONDecodeError, TypeError):
                        pass
        return entries[-limit:]

    def query_by_user(self, user: str) -> list[AuditEntry]:
        return [e for e in self.read_log(limit=10000) if e.user == user]

    def query_by_resource(self, resource: str) -> list[AuditEntry]:
        return [e for e in self.read_log(limit=10000) if e.resource == resource]

    def query_by_action(self, action: str) -> list[AuditEntry]:
        return [e for e in self.read_log(limit=10000) if e.action == action]


# --- Permission Model ---

class Role(str, Enum):
    ADMIN = "管理员"
    PARTNER = "合伙人"
    PROJECT_MANAGER = "项目经理"
    ANALYST = "分析师"
    EXTERNAL_ADVISOR = "外部顾问"
    VIEWER = "观察者"


# Permission matrix: role -> set of allowed actions
ROLE_PERMISSIONS: dict[Role, set[str]] = {
    Role.ADMIN: {
        "project.create", "project.delete", "project.read", "project.update",
        "data.read", "data.write", "data.delete", "data.export",
        "report.create", "report.read", "report.review", "report.approve", "report.export",
        "user.manage", "audit.read", "config.update",
    },
    Role.PARTNER: {
        "project.create", "project.read", "project.update",
        "data.read", "data.export",
        "report.create", "report.read", "report.review", "report.approve", "report.export",
        "audit.read",
    },
    Role.PROJECT_MANAGER: {
        "project.create", "project.read", "project.update",
        "data.read", "data.write",
        "report.create", "report.read", "report.review", "report.export",
    },
    Role.ANALYST: {
        "project.read",
        "data.read", "data.write",
        "report.create", "report.read",
    },
    Role.EXTERNAL_ADVISOR: {
        "project.read",
        "data.read",
        "report.read",
    },
    Role.VIEWER: {
        "project.read",
        "report.read",
    },
}


def check_permission(role: Role | str, action: str) -> bool:
    """Check if a role has permission for an action."""
    if isinstance(role, str):
        try:
            role = Role(role)
        except ValueError:
            return False
    return action in ROLE_PERMISSIONS.get(role, set())


def get_allowed_actions(role: Role | str) -> set[str]:
    """Get all actions allowed for a role."""
    if isinstance(role, str):
        try:
            role = Role(role)
        except ValueError:
            return set()
    return ROLE_PERMISSIONS.get(role, set()).copy()


def check_data_access(role: Role | str, data_type: str) -> bool:
    """Check if a role can access a specific data type based on classification.

    Rules:
    - RESTRICTED data: only ADMIN, PARTNER
    - CONFIDENTIAL data: ADMIN, PARTNER, PROJECT_MANAGER, ANALYST
    - INTERNAL data: all authenticated roles
    - PUBLIC data: everyone
    """
    classification = classify_data(data_type)

    if isinstance(role, str):
        try:
            role = Role(role)
        except ValueError:
            return False

    if classification == DataClassification.RESTRICTED:
        return role in {Role.ADMIN, Role.PARTNER}
    elif classification == DataClassification.CONFIDENTIAL:
        return role in {Role.ADMIN, Role.PARTNER, Role.PROJECT_MANAGER, Role.ANALYST}
    elif classification == DataClassification.INTERNAL:
        return True  # All authenticated roles
    else:  # PUBLIC
        return True
