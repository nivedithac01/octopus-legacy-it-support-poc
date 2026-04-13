"""
IT Ticket Triaging and SLA Monitoring Module
Simulates an IT helpdesk system for Octopus Legacy.
Covers: ticket creation, priority classification, SLA monitoring, escalation, resolution.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import List, Optional, Dict


# SLA deadlines by priority (hours to resolve)
SLA_HOURS = {
    "P1": 1,    # Critical — total outage, security incident
    "P2": 4,    # High — major feature broken, affects many users
    "P3": 24,   # Medium — partial issue, workaround exists
    "P4": 72,   # Low — minor issue, cosmetic, enhancement request
}

PRIORITY_LABELS = {
    "P1": "Critical",
    "P2": "High",
    "P3": "Medium",
    "P4": "Low",
}

CATEGORIES = [
    "hardware", "software", "accounts", "networking",
    "mdm", "google_workspace", "saas", "security", "other"
]


@dataclass
class Ticket:
    ticket_id: str
    title: str
    description: str
    reporter: str
    category: str
    priority: str
    created_at: datetime = field(default_factory=datetime.now)
    sla_deadline: Optional[datetime] = None
    status: str = "open"           # open, in_progress, escalated, resolved, closed
    assigned_to: Optional[str] = None
    resolved_at: Optional[datetime] = None
    resolution_notes: str = ""
    escalated: bool = False

    def __post_init__(self):
        if self.sla_deadline is None and self.priority in SLA_HOURS:
            self.sla_deadline = self.created_at + timedelta(hours=SLA_HOURS[self.priority])


class TicketTriageSystem:
    """IT helpdesk ticket management with SLA monitoring and escalation."""

    def __init__(self):
        self.tickets: Dict[str, Ticket] = {}
        self._counter = 1

    def _new_id(self) -> str:
        tid = f"OL-{self._counter:04d}"
        self._counter += 1
        return tid

    def _classify_priority(self, title: str, description: str) -> str:
        """Auto-classify priority based on keywords in title/description."""
        text = (title + " " + description).lower()
        critical_kw = ["outage", "down", "all users", "breach", "security incident", "data loss"]
        high_kw = ["cannot login", "email not working", "vpn broken", "team affected", "urgent"]
        low_kw = ["cosmetic", "nice to have", "minor", "suggestion", "when possible"]

        if any(kw in text for kw in critical_kw):
            return "P1"
        if any(kw in text for kw in high_kw):
            return "P2"
        if any(kw in text for kw in low_kw):
            return "P4"
        return "P3"

    def create_ticket(self, title: str, description: str, reporter: str,
                      category: str, priority: str = None) -> Ticket:
        if category not in CATEGORIES:
            category = "other"
        if priority is None or priority not in SLA_HOURS:
            priority = self._classify_priority(title, description)

        tid = self._new_id()
        ticket = Ticket(
            ticket_id=tid,
            title=title,
            description=description,
            reporter=reporter,
            category=category,
            priority=priority,
        )
        self.tickets[tid] = ticket
        return ticket

    def assign_ticket(self, ticket_id: str, engineer: str) -> dict:
        if ticket_id not in self.tickets:
            return {"success": False, "error": f"Ticket {ticket_id} not found"}
        ticket = self.tickets[ticket_id]
        ticket.assigned_to = engineer
        ticket.status = "in_progress"
        return {"success": True, "ticket_id": ticket_id, "assigned_to": engineer}

    def escalate_ticket(self, ticket_id: str, reason: str = "") -> dict:
        if ticket_id not in self.tickets:
            return {"success": False, "error": f"Ticket {ticket_id} not found"}
        ticket = self.tickets[ticket_id]
        ticket.status = "escalated"
        ticket.escalated = True
        ticket.resolution_notes += f" [ESCALATED: {reason}]"
        return {"success": True, "ticket_id": ticket_id, "escalated": True, "reason": reason}

    def resolve_ticket(self, ticket_id: str, resolution_notes: str) -> dict:
        if ticket_id not in self.tickets:
            return {"success": False, "error": f"Ticket {ticket_id} not found"}
        ticket = self.tickets[ticket_id]
        if ticket.status == "closed":
            return {"success": False, "error": f"Ticket {ticket_id} already closed"}
        ticket.status = "resolved"
        ticket.resolved_at = datetime.now()
        ticket.resolution_notes = resolution_notes
        return {
            "success": True,
            "ticket_id": ticket_id,
            "resolved_at": ticket.resolved_at.isoformat(),
            "within_sla": ticket.resolved_at <= ticket.sla_deadline if ticket.sla_deadline else None,
        }

    def close_ticket(self, ticket_id: str) -> dict:
        if ticket_id not in self.tickets:
            return {"success": False, "error": f"Ticket {ticket_id} not found"}
        ticket = self.tickets[ticket_id]
        if ticket.status != "resolved":
            return {"success": False, "error": "Ticket must be resolved before closing"}
        ticket.status = "closed"
        return {"success": True, "ticket_id": ticket_id, "status": "closed"}

    def check_sla_breach(self, ticket_id: str, as_of: datetime = None) -> dict:
        if ticket_id not in self.tickets:
            return {"success": False, "error": f"Ticket {ticket_id} not found"}
        ticket = self.tickets[ticket_id]
        if as_of is None:
            as_of = datetime.now()
        if ticket.sla_deadline is None:
            return {"success": True, "sla_breach": False, "reason": "No SLA defined"}
        breached = as_of > ticket.sla_deadline and ticket.status not in ("resolved", "closed")
        return {
            "success": True,
            "ticket_id": ticket_id,
            "priority": ticket.priority,
            "sla_deadline": ticket.sla_deadline.isoformat(),
            "sla_breach": breached,
        }

    def get_open_tickets(self) -> List[Ticket]:
        return [t for t in self.tickets.values() if t.status in ("open", "in_progress", "escalated")]

    def sla_compliance_report(self) -> dict:
        resolved = [t for t in self.tickets.values() if t.status in ("resolved", "closed") and t.resolved_at]
        within_sla = [t for t in resolved if t.resolved_at <= t.sla_deadline]
        breached = [t for t in resolved if t.resolved_at > t.sla_deadline]
        by_priority = {}
        for p in SLA_HOURS:
            p_resolved = [t for t in resolved if t.priority == p]
            p_within = [t for t in p_resolved if t.resolved_at <= t.sla_deadline]
            by_priority[p] = {
                "total": len(p_resolved),
                "within_sla": len(p_within),
                "pct": round(len(p_within) / len(p_resolved) * 100, 1) if p_resolved else 0,
            }
        return {
            "total_resolved": len(resolved),
            "within_sla": len(within_sla),
            "breached": len(breached),
            "overall_sla_pct": round(len(within_sla) / len(resolved) * 100, 1) if resolved else 0,
            "by_priority": by_priority,
        }
