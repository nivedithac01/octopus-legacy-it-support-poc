"""
Onboarding / Offboarding Workflow Module
Simulates the full IT joiner/mover/leaver lifecycle at Octopus Legacy.
Covers: account provisioning, device assignment, access controls, checklists.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional, Dict


@dataclass
class OnboardingChecklist:
    employee_email: str
    start_date: str
    department: str
    manager: str
    steps_completed: List[str] = field(default_factory=list)
    steps_pending: List[str] = field(default_factory=list)
    device_serial: Optional[str] = None
    completed: bool = False
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class OffboardingChecklist:
    employee_email: str
    last_day: str
    steps_completed: List[str] = field(default_factory=list)
    steps_pending: List[str] = field(default_factory=list)
    device_returned: bool = False
    account_suspended: bool = False
    completed: bool = False
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())


class OnboardingManager:
    """Manages IT joiner, mover, and leaver lifecycle workflows."""

    ONBOARDING_STEPS = [
        "create_google_workspace_account",
        "assign_org_unit",
        "enforce_2fa",
        "enrol_device_in_mdm",
        "assign_mdm_profile",
        "enable_disk_encryption",
        "enable_screen_lock",
        "add_to_team_groups",
        "provision_saas_access",
        "send_welcome_email",
        "schedule_it_orientation",
        "share_self_service_kb_link",
    ]

    OFFBOARDING_STEPS = [
        "suspend_google_workspace_account",
        "revoke_saas_access",
        "remove_from_all_groups",
        "retrieve_company_device",
        "remote_wipe_or_reassign_device",
        "unenrol_device_from_mdm",
        "archive_account_data",
        "notify_manager_and_hr",
        "update_asset_register",
        "close_open_tickets",
    ]

    def __init__(self):
        self.onboarding_records: Dict[str, OnboardingChecklist] = {}
        self.offboarding_records: Dict[str, OffboardingChecklist] = {}
        self.access_log: List[dict] = []

    def initiate_onboarding(self, email: str, start_date: str,
                             department: str, manager: str) -> OnboardingChecklist:
        checklist = OnboardingChecklist(
            employee_email=email,
            start_date=start_date,
            department=department,
            manager=manager,
            steps_pending=list(self.ONBOARDING_STEPS),
        )
        self.onboarding_records[email] = checklist
        self.access_log.append({
            "action": "ONBOARDING_INITIATED",
            "employee": email,
            "timestamp": datetime.now().isoformat(),
        })
        return checklist

    def complete_step(self, email: str, step: str) -> dict:
        if email not in self.onboarding_records:
            return {"success": False, "error": f"No onboarding record for {email}"}
        checklist = self.onboarding_records[email]
        if step not in checklist.steps_pending:
            return {"success": False, "error": f"Step '{step}' not pending or already completed"}
        checklist.steps_pending.remove(step)
        checklist.steps_completed.append(step)
        if not checklist.steps_pending:
            checklist.completed = True
        return {
            "success": True,
            "step": step,
            "completed_count": len(checklist.steps_completed),
            "pending_count": len(checklist.steps_pending),
            "fully_complete": checklist.completed,
        }

    def assign_device(self, email: str, device_serial: str) -> dict:
        if email not in self.onboarding_records:
            return {"success": False, "error": f"No onboarding record for {email}"}
        self.onboarding_records[email].device_serial = device_serial
        self.access_log.append({
            "action": "DEVICE_ASSIGNED",
            "employee": email,
            "device": device_serial,
            "timestamp": datetime.now().isoformat(),
        })
        return {"success": True, "employee": email, "device": device_serial}

    def initiate_offboarding(self, email: str, last_day: str) -> OffboardingChecklist:
        checklist = OffboardingChecklist(
            employee_email=email,
            last_day=last_day,
            steps_pending=list(self.OFFBOARDING_STEPS),
        )
        self.offboarding_records[email] = checklist
        self.access_log.append({
            "action": "OFFBOARDING_INITIATED",
            "employee": email,
            "last_day": last_day,
            "timestamp": datetime.now().isoformat(),
        })
        return checklist

    def complete_offboarding_step(self, email: str, step: str) -> dict:
        if email not in self.offboarding_records:
            return {"success": False, "error": f"No offboarding record for {email}"}
        checklist = self.offboarding_records[email]
        if step not in checklist.steps_pending:
            return {"success": False, "error": f"Step '{step}' not pending"}
        checklist.steps_pending.remove(step)
        checklist.steps_completed.append(step)
        if step == "suspend_google_workspace_account":
            checklist.account_suspended = True
        if step == "retrieve_company_device":
            checklist.device_returned = True
        if not checklist.steps_pending:
            checklist.completed = True
        return {
            "success": True,
            "step": step,
            "pending_count": len(checklist.steps_pending),
            "fully_complete": checklist.completed,
        }

    def get_onboarding_status(self, email: str) -> Optional[OnboardingChecklist]:
        return self.onboarding_records.get(email)

    def get_offboarding_status(self, email: str) -> Optional[OffboardingChecklist]:
        return self.offboarding_records.get(email)

    def get_pending_onboardings(self) -> List[OnboardingChecklist]:
        return [c for c in self.onboarding_records.values() if not c.completed]

    def get_pending_offboardings(self) -> List[OffboardingChecklist]:
        return [c for c in self.offboarding_records.values() if not c.completed]
