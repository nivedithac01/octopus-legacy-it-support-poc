"""
Apple MDM Device Provisioning Module
Simulates Apple device fleet management (Jamf/Kandji-style) for Octopus Legacy.
Covers: device enrolment, compliance checks, profile assignment, remote wipe.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional, Dict


@dataclass
class AppleDevice:
    serial_number: str
    device_type: str          # "MacBook Pro", "MacBook Air", "iPhone", "iPad"
    model: str
    os_version: str
    assigned_to: Optional[str] = None
    enrolled: bool = False
    encrypted: bool = False
    screen_lock_enabled: bool = False
    profile: Optional[str] = None
    last_seen: str = field(default_factory=lambda: datetime.now().isoformat())
    wiped: bool = False


@dataclass
class ComplianceResult:
    serial_number: str
    is_compliant: bool
    issues: List[str]
    checked_at: str = field(default_factory=lambda: datetime.now().isoformat())


class AppleMDMManager:
    """Manages Apple device fleet using MDM policies (Jamf/Kandji simulation)."""

    MIN_OS_VERSION = "13.0"   # Ventura minimum
    AVAILABLE_PROFILES = [
        "standard-user", "developer", "executive", "kiosk"
    ]

    def __init__(self):
        self.devices: Dict[str, AppleDevice] = {}
        self.compliance_reports: List[ComplianceResult] = []

    def _version_ok(self, version: str) -> bool:
        """Check if OS version meets minimum requirement."""
        try:
            current = tuple(int(x) for x in version.split("."))
            minimum = tuple(int(x) for x in self.MIN_OS_VERSION.split("."))
            return current >= minimum
        except (ValueError, AttributeError):
            return False

    def enrol_device(self, serial: str, device_type: str, model: str,
                     os_version: str, assigned_to: str = None) -> dict:
        if serial in self.devices:
            return {"success": False, "error": f"Device {serial} already enrolled"}
        device = AppleDevice(
            serial_number=serial,
            device_type=device_type,
            model=model,
            os_version=os_version,
            assigned_to=assigned_to,
            enrolled=True,
        )
        self.devices[serial] = device
        return {"success": True, "serial": serial, "enrolled": True, "assigned_to": assigned_to}

    def assign_profile(self, serial: str, profile: str) -> dict:
        if serial not in self.devices:
            return {"success": False, "error": f"Device {serial} not found"}
        if profile not in self.AVAILABLE_PROFILES:
            return {"success": False, "error": f"Unknown profile: {profile}. Valid: {self.AVAILABLE_PROFILES}"}
        self.devices[serial].profile = profile
        return {"success": True, "serial": serial, "profile": profile}

    def set_encryption(self, serial: str, enabled: bool = True) -> dict:
        if serial not in self.devices:
            return {"success": False, "error": f"Device {serial} not found"}
        self.devices[serial].encrypted = enabled
        return {"success": True, "serial": serial, "encrypted": enabled}

    def set_screen_lock(self, serial: str, enabled: bool = True) -> dict:
        if serial not in self.devices:
            return {"success": False, "error": f"Device {serial} not found"}
        self.devices[serial].screen_lock_enabled = enabled
        return {"success": True, "serial": serial, "screen_lock_enabled": enabled}

    def check_compliance(self, serial: str) -> ComplianceResult:
        if serial not in self.devices:
            return ComplianceResult(serial_number=serial, is_compliant=False, issues=["Device not found in MDM"])

        device = self.devices[serial]
        issues = []

        if not device.enrolled:
            issues.append("Device not enrolled in MDM")
        if not device.encrypted:
            issues.append("FileVault/disk encryption not enabled")
        if not device.screen_lock_enabled:
            issues.append("Screen lock policy not applied")
        if not self._version_ok(device.os_version):
            issues.append(f"OS version {device.os_version} below minimum {self.MIN_OS_VERSION}")
        if device.profile is None:
            issues.append("No MDM profile assigned")

        result = ComplianceResult(
            serial_number=serial,
            is_compliant=len(issues) == 0,
            issues=issues,
        )
        self.compliance_reports.append(result)
        return result

    def remote_wipe(self, serial: str, reason: str = "leaver-offboarding") -> dict:
        if serial not in self.devices:
            return {"success": False, "error": f"Device {serial} not found"}
        device = self.devices[serial]
        if device.wiped:
            return {"success": False, "error": f"Device {serial} already wiped"}
        device.wiped = True
        device.assigned_to = None
        device.enrolled = False
        device.profile = None
        return {"success": True, "serial": serial, "wiped": True, "reason": reason}

    def unenrol_device(self, serial: str) -> dict:
        if serial not in self.devices:
            return {"success": False, "error": f"Device {serial} not found"}
        device = self.devices[serial]
        device.enrolled = False
        device.profile = None
        return {"success": True, "serial": serial, "enrolled": False}

    def fleet_compliance_report(self) -> dict:
        enrolled = [d for d in self.devices.values() if d.enrolled]
        compliant = []
        non_compliant = []
        for device in enrolled:
            result = self.check_compliance(device.serial_number)
            if result.is_compliant:
                compliant.append(device.serial_number)
            else:
                non_compliant.append({"serial": device.serial_number, "issues": result.issues})
        return {
            "total_enrolled": len(enrolled),
            "compliant": len(compliant),
            "non_compliant": len(non_compliant),
            "non_compliant_devices": non_compliant,
            "compliance_pct": round(len(compliant) / len(enrolled) * 100, 1) if enrolled else 0,
        }

    def get_device_inventory(self) -> List[AppleDevice]:
        return list(self.devices.values())

    def get_unassigned_devices(self) -> List[AppleDevice]:
        return [d for d in self.devices.values() if d.assigned_to is None and not d.wiped]
