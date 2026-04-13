"""
Platform Health Monitoring Module
Simulates IT platform health checks and alerting for Octopus Legacy.
Covers: service uptime checks, alert thresholds, incident auto-creation, health reports.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional, Dict


MONITORED_SERVICES = [
    "google_workspace", "slack", "github", "jira",
    "zoom", "1password", "notion", "aws_console", "saas_vendor_portal"
]

ALERT_THRESHOLDS = {
    "response_time_ms": 2000,    # Alert if response time > 2000ms
    "uptime_pct_min": 99.5,      # Alert if uptime < 99.5%
    "error_rate_pct_max": 1.0,   # Alert if error rate > 1%
}


@dataclass
class ServiceStatus:
    service_name: str
    is_up: bool
    response_time_ms: float
    uptime_pct: float
    error_rate_pct: float
    checked_at: str = field(default_factory=lambda: datetime.now().isoformat())
    notes: str = ""


@dataclass
class HealthIncident:
    incident_id: str
    service_name: str
    severity: str          # "critical", "warning", "info"
    description: str
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    resolved: bool = False
    resolved_at: Optional[str] = None


class PlatformHealthMonitor:
    """Monitors IT platform services and auto-creates incidents on threshold breaches."""

    def __init__(self):
        self.status_history: List[ServiceStatus] = []
        self.incidents: List[HealthIncident] = []
        self._incident_counter = 1

    def _new_incident_id(self) -> str:
        iid = f"INC-{self._incident_counter:04d}"
        self._incident_counter += 1
        return iid

    def _check_thresholds(self, status: ServiceStatus) -> List[str]:
        alerts = []
        if not status.is_up:
            alerts.append(f"{status.service_name} is DOWN")
        if status.response_time_ms > ALERT_THRESHOLDS["response_time_ms"]:
            alerts.append(
                f"{status.service_name} response time {status.response_time_ms}ms "
                f"exceeds threshold {ALERT_THRESHOLDS['response_time_ms']}ms"
            )
        if status.uptime_pct < ALERT_THRESHOLDS["uptime_pct_min"]:
            alerts.append(
                f"{status.service_name} uptime {status.uptime_pct}% "
                f"below threshold {ALERT_THRESHOLDS['uptime_pct_min']}%"
            )
        if status.error_rate_pct > ALERT_THRESHOLDS["error_rate_pct_max"]:
            alerts.append(
                f"{status.service_name} error rate {status.error_rate_pct}% "
                f"exceeds threshold {ALERT_THRESHOLDS['error_rate_pct_max']}%"
            )
        return alerts

    def record_status(self, service_name: str, is_up: bool, response_time_ms: float,
                      uptime_pct: float, error_rate_pct: float, notes: str = "") -> ServiceStatus:
        if service_name not in MONITORED_SERVICES:
            service_name = service_name  # allow custom services
        status = ServiceStatus(
            service_name=service_name,
            is_up=is_up,
            response_time_ms=response_time_ms,
            uptime_pct=uptime_pct,
            error_rate_pct=error_rate_pct,
            notes=notes,
        )
        self.status_history.append(status)

        # Auto-create incidents for threshold breaches
        alerts = self._check_thresholds(status)
        for alert in alerts:
            severity = "critical" if not is_up else "warning"
            self.create_incident(service_name, severity, alert)

        return status

    def create_incident(self, service_name: str, severity: str, description: str) -> HealthIncident:
        incident = HealthIncident(
            incident_id=self._new_incident_id(),
            service_name=service_name,
            severity=severity,
            description=description,
        )
        self.incidents.append(incident)
        return incident

    def resolve_incident(self, incident_id: str) -> dict:
        for incident in self.incidents:
            if incident.incident_id == incident_id:
                if incident.resolved:
                    return {"success": False, "error": f"{incident_id} already resolved"}
                incident.resolved = True
                incident.resolved_at = datetime.now().isoformat()
                return {"success": True, "incident_id": incident_id, "resolved": True}
        return {"success": False, "error": f"Incident {incident_id} not found"}

    def get_active_incidents(self) -> List[HealthIncident]:
        return [i for i in self.incidents if not i.resolved]

    def get_service_status(self, service_name: str) -> Optional[ServiceStatus]:
        """Return the most recent status for a service."""
        history = [s for s in self.status_history if s.service_name == service_name]
        return history[-1] if history else None

    def health_report(self) -> dict:
        all_services = MONITORED_SERVICES
        up_services = []
        down_services = []
        degraded_services = []

        for svc in all_services:
            latest = self.get_service_status(svc)
            if latest is None:
                continue
            if not latest.is_up:
                down_services.append(svc)
            elif latest.response_time_ms > ALERT_THRESHOLDS["response_time_ms"] or \
                 latest.error_rate_pct > ALERT_THRESHOLDS["error_rate_pct_max"]:
                degraded_services.append(svc)
            else:
                up_services.append(svc)

        return {
            "report_generated_at": datetime.now().isoformat(),
            "services_up": len(up_services),
            "services_down": len(down_services),
            "services_degraded": len(degraded_services),
            "active_incidents": len(self.get_active_incidents()),
            "down": down_services,
            "degraded": degraded_services,
            "healthy": up_services,
        }

    def uptime_summary(self) -> Dict[str, float]:
        """Return average uptime % per service across all recorded checks."""
        summary = {}
        for svc in MONITORED_SERVICES:
            history = [s for s in self.status_history if s.service_name == svc]
            if history:
                avg_uptime = sum(s.uptime_pct for s in history) / len(history)
                summary[svc] = round(avg_uptime, 2)
        return summary
