"""
Google Workspace Administration Module
Simulates organisational-level Google Workspace management for Octopus Legacy.
Covers: user lifecycle, OU management, security policies, audit logs, groups.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional, Dict


@dataclass
class WorkspaceUser:
    email: str
    first_name: str
    last_name: str
    org_unit: str
    is_active: bool = True
    two_fa_enabled: bool = False
    role: str = "user"
    groups: List[str] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    suspended_at: Optional[str] = None


@dataclass
class AuditLogEntry:
    timestamp: str
    admin: str
    action: str
    target: str
    details: str


class GoogleWorkspaceAdmin:
    """Manages Google Workspace users, OUs, policies and audit logs."""

    VALID_ORG_UNITS = [
        "/Engineering", "/Operations", "/Marketing", "/Finance",
        "/Legal", "/Support", "/Leadership"
    ]

    PASSWORD_POLICY = {
        "min_length": 12,
        "require_uppercase": True,
        "require_number": True,
        "require_special": True,
        "max_age_days": 90,
    }

    def __init__(self):
        self.users: Dict[str, WorkspaceUser] = {}
        self.audit_log: List[AuditLogEntry] = []
        self.groups: Dict[str, List[str]] = {}

    def _log(self, admin: str, action: str, target: str, details: str) -> None:
        entry = AuditLogEntry(
            timestamp=datetime.now().isoformat(),
            admin=admin,
            action=action,
            target=target,
            details=details,
        )
        self.audit_log.append(entry)

    def create_user(self, email: str, first_name: str, last_name: str,
                    org_unit: str, role: str = "user", admin: str = "it-admin") -> dict:
        if email in self.users:
            return {"success": False, "error": f"User {email} already exists"}
        if org_unit not in self.VALID_ORG_UNITS:
            return {"success": False, "error": f"Invalid org unit: {org_unit}"}

        user = WorkspaceUser(
            email=email,
            first_name=first_name,
            last_name=last_name,
            org_unit=org_unit,
            role=role,
        )
        self.users[email] = user
        self._log(admin, "CREATE_USER", email, f"OU={org_unit}, role={role}")
        return {"success": True, "user": email, "org_unit": org_unit}

    def suspend_user(self, email: str, admin: str = "it-admin") -> dict:
        if email not in self.users:
            return {"success": False, "error": f"User {email} not found"}
        user = self.users[email]
        if not user.is_active:
            return {"success": False, "error": f"User {email} already suspended"}
        user.is_active = False
        user.suspended_at = datetime.now().isoformat()
        self._log(admin, "SUSPEND_USER", email, "Account suspended — leaver process")
        return {"success": True, "user": email, "status": "suspended"}

    def delete_user(self, email: str, admin: str = "it-admin") -> dict:
        if email not in self.users:
            return {"success": False, "error": f"User {email} not found"}
        user = self.users[email]
        if user.is_active:
            return {"success": False, "error": "Cannot delete active user — suspend first"}
        del self.users[email]
        self._log(admin, "DELETE_USER", email, "User permanently deleted")
        return {"success": True, "user": email, "status": "deleted"}

    def move_user_ou(self, email: str, new_ou: str, admin: str = "it-admin") -> dict:
        if email not in self.users:
            return {"success": False, "error": f"User {email} not found"}
        if new_ou not in self.VALID_ORG_UNITS:
            return {"success": False, "error": f"Invalid org unit: {new_ou}"}
        old_ou = self.users[email].org_unit
        self.users[email].org_unit = new_ou
        self._log(admin, "MOVE_USER_OU", email, f"{old_ou} -> {new_ou}")
        return {"success": True, "user": email, "old_ou": old_ou, "new_ou": new_ou}

    def enforce_2fa(self, email: str, admin: str = "it-admin") -> dict:
        if email not in self.users:
            return {"success": False, "error": f"User {email} not found"}
        self.users[email].two_fa_enabled = True
        self._log(admin, "ENFORCE_2FA", email, "2-Step Verification enforced")
        return {"success": True, "user": email, "two_fa_enabled": True}

    def create_group(self, group_name: str, admin: str = "it-admin") -> dict:
        if group_name in self.groups:
            return {"success": False, "error": f"Group {group_name} already exists"}
        self.groups[group_name] = []
        self._log(admin, "CREATE_GROUP", group_name, "Group created")
        return {"success": True, "group": group_name}

    def add_to_group(self, email: str, group_name: str, admin: str = "it-admin") -> dict:
        if email not in self.users:
            return {"success": False, "error": f"User {email} not found"}
        if group_name not in self.groups:
            return {"success": False, "error": f"Group {group_name} not found"}
        if email in self.groups[group_name]:
            return {"success": False, "error": f"{email} already in {group_name}"}
        self.groups[group_name].append(email)
        self.users[email].groups.append(group_name)
        self._log(admin, "ADD_TO_GROUP", email, f"Added to group: {group_name}")
        return {"success": True, "user": email, "group": group_name}

    def remove_from_group(self, email: str, group_name: str, admin: str = "it-admin") -> dict:
        if group_name not in self.groups:
            return {"success": False, "error": f"Group {group_name} not found"}
        if email not in self.groups[group_name]:
            return {"success": False, "error": f"{email} not in {group_name}"}
        self.groups[group_name].remove(email)
        if email in self.users and group_name in self.users[email].groups:
            self.users[email].groups.remove(group_name)
        self._log(admin, "REMOVE_FROM_GROUP", email, f"Removed from group: {group_name}")
        return {"success": True, "user": email, "group": group_name}

    def audit_2fa_compliance(self) -> dict:
        active_users = [u for u in self.users.values() if u.is_active]
        compliant = [u for u in active_users if u.two_fa_enabled]
        non_compliant = [u for u in active_users if not u.two_fa_enabled]
        return {
            "total_active": len(active_users),
            "2fa_compliant": len(compliant),
            "2fa_non_compliant": len(non_compliant),
            "compliance_pct": round(len(compliant) / len(active_users) * 100, 1) if active_users else 0,
            "non_compliant_emails": [u.email for u in non_compliant],
        }

    def get_audit_log(self) -> List[AuditLogEntry]:
        return self.audit_log

    def list_active_users(self) -> List[WorkspaceUser]:
        return [u for u in self.users.values() if u.is_active]
