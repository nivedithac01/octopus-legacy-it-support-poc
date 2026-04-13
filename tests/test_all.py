"""
Octopus Legacy IT Support POC — Comprehensive Test Suite
Tests all modules: Google Workspace, Apple MDM, Onboarding, Ticketing, KB, Monitoring.
Run with: pytest tests/test_all.py -v
"""

import sys
import os
import pytest
from datetime import datetime, timedelta

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from google_workspace.workspace_admin import GoogleWorkspaceAdmin
from apple_mdm.mdm_provisioning import AppleMDMManager
from onboarding.onboarding_workflow import OnboardingManager
from ticketing.ticket_triage import TicketTriageSystem, SLA_HOURS
from knowledge_base.kb_search import KnowledgeBase
from monitoring.platform_health import PlatformHealthMonitor


# =============================================
# GOOGLE WORKSPACE TESTS (8 tests)
# =============================================

class TestGoogleWorkspaceAdmin:

    def setup_method(self):
        self.admin = GoogleWorkspaceAdmin()

    def test_create_user_success(self):
        result = self.admin.create_user(
            "alice@octopuslegacy.com", "Alice", "Smith", "/Engineering"
        )
        assert result["success"] is True
        assert result["user"] == "alice@octopuslegacy.com"

    def test_create_user_invalid_ou(self):
        result = self.admin.create_user(
            "bob@octopuslegacy.com", "Bob", "Jones", "/NonExistentOU"
        )
        assert result["success"] is False
        assert "Invalid org unit" in result["error"]

    def test_create_duplicate_user(self):
        self.admin.create_user("alice@octopuslegacy.com", "Alice", "Smith", "/Engineering")
        result = self.admin.create_user("alice@octopuslegacy.com", "Alice", "Smith", "/Engineering")
        assert result["success"] is False
        assert "already exists" in result["error"]

    def test_suspend_user(self):
        self.admin.create_user("carol@octopuslegacy.com", "Carol", "Lee", "/Operations")
        result = self.admin.suspend_user("carol@octopuslegacy.com")
        assert result["success"] is True
        assert result["status"] == "suspended"
        assert self.admin.users["carol@octopuslegacy.com"].is_active is False

    def test_delete_suspended_user(self):
        self.admin.create_user("dave@octopuslegacy.com", "Dave", "Brown", "/Finance")
        self.admin.suspend_user("dave@octopuslegacy.com")
        result = self.admin.delete_user("dave@octopuslegacy.com")
        assert result["success"] is True
        assert "dave@octopuslegacy.com" not in self.admin.users

    def test_cannot_delete_active_user(self):
        self.admin.create_user("eve@octopuslegacy.com", "Eve", "White", "/Marketing")
        result = self.admin.delete_user("eve@octopuslegacy.com")
        assert result["success"] is False
        assert "suspend first" in result["error"]

    def test_move_user_ou(self):
        self.admin.create_user("frank@octopuslegacy.com", "Frank", "Green", "/Engineering")
        result = self.admin.move_user_ou("frank@octopuslegacy.com", "/Leadership")
        assert result["success"] is True
        assert result["new_ou"] == "/Leadership"
        assert self.admin.users["frank@octopuslegacy.com"].org_unit == "/Leadership"

    def test_enforce_2fa_and_audit_compliance(self):
        self.admin.create_user("grace@octopuslegacy.com", "Grace", "Hall", "/Engineering")
        self.admin.create_user("henry@octopuslegacy.com", "Henry", "King", "/Support")
        self.admin.enforce_2fa("grace@octopuslegacy.com")
        report = self.admin.audit_2fa_compliance()
        assert report["2fa_compliant"] == 1
        assert report["2fa_non_compliant"] == 1
        assert "henry@octopuslegacy.com" in report["non_compliant_emails"]

    def test_group_management(self):
        self.admin.create_user("ivan@octopuslegacy.com", "Ivan", "Lane", "/Engineering")
        self.admin.create_group("engineering-all")
        result = self.admin.add_to_group("ivan@octopuslegacy.com", "engineering-all")
        assert result["success"] is True
        assert "ivan@octopuslegacy.com" in self.admin.groups["engineering-all"]

    def test_audit_log_is_populated(self):
        self.admin.create_user("judy@octopuslegacy.com", "Judy", "Cross", "/Legal")
        self.admin.suspend_user("judy@octopuslegacy.com")
        log = self.admin.get_audit_log()
        actions = [e.action for e in log]
        assert "CREATE_USER" in actions
        assert "SUSPEND_USER" in actions


# =============================================
# APPLE MDM TESTS (7 tests)
# =============================================

class TestAppleMDMManager:

    def setup_method(self):
        self.mdm = AppleMDMManager()

    def test_enrol_device_success(self):
        result = self.mdm.enrol_device("SN001", "MacBook Pro", "MacBook Pro 14 M3",
                                        "14.2", "alice@octopuslegacy.com")
        assert result["success"] is True
        assert result["enrolled"] is True

    def test_enrol_duplicate_device(self):
        self.mdm.enrol_device("SN001", "MacBook Pro", "MacBook Pro 14 M3", "14.2")
        result = self.mdm.enrol_device("SN001", "MacBook Pro", "MacBook Pro 14 M3", "14.2")
        assert result["success"] is False
        assert "already enrolled" in result["error"]

    def test_assign_profile(self):
        self.mdm.enrol_device("SN002", "MacBook Air", "MacBook Air M2", "13.5")
        result = self.mdm.assign_profile("SN002", "standard-user")
        assert result["success"] is True
        assert self.mdm.devices["SN002"].profile == "standard-user"

    def test_assign_invalid_profile(self):
        self.mdm.enrol_device("SN003", "iPhone", "iPhone 15 Pro", "17.1")
        result = self.mdm.assign_profile("SN003", "nonexistent-profile")
        assert result["success"] is False
        assert "Unknown profile" in result["error"]

    def test_compliance_check_non_compliant(self):
        self.mdm.enrol_device("SN004", "MacBook Pro", "MacBook Pro 16 M3", "14.2")
        result = self.mdm.check_compliance("SN004")
        assert result.is_compliant is False
        assert len(result.issues) > 0

    def test_compliance_check_fully_compliant(self):
        self.mdm.enrol_device("SN005", "MacBook Air", "MacBook Air M2", "14.0")
        self.mdm.assign_profile("SN005", "standard-user")
        self.mdm.set_encryption("SN005", True)
        self.mdm.set_screen_lock("SN005", True)
        result = self.mdm.check_compliance("SN005")
        assert result.is_compliant is True
        assert len(result.issues) == 0

    def test_remote_wipe(self):
        self.mdm.enrol_device("SN006", "MacBook Pro", "MacBook Pro 14 M3", "14.2",
                               "leaver@octopuslegacy.com")
        result = self.mdm.remote_wipe("SN006", reason="leaver-offboarding")
        assert result["success"] is True
        assert self.mdm.devices["SN006"].wiped is True
        assert self.mdm.devices["SN006"].assigned_to is None

    def test_fleet_compliance_report(self):
        # Enrol 2 devices — one compliant, one not
        self.mdm.enrol_device("SN007", "MacBook Pro", "MacBook Pro 14 M3", "14.2")
        self.mdm.assign_profile("SN007", "standard-user")
        self.mdm.set_encryption("SN007", True)
        self.mdm.set_screen_lock("SN007", True)

        self.mdm.enrol_device("SN008", "MacBook Air", "MacBook Air M2", "12.0")  # Old OS

        report = self.mdm.fleet_compliance_report()
        assert report["total_enrolled"] == 2
        assert report["compliant"] == 1
        assert report["non_compliant"] == 1


# =============================================
# ONBOARDING / OFFBOARDING TESTS (5 tests)
# =============================================

class TestOnboardingManager:

    def setup_method(self):
        self.om = OnboardingManager()

    def test_initiate_onboarding(self):
        checklist = self.om.initiate_onboarding(
            "newjoiner@octopuslegacy.com", "2026-05-01", "Engineering", "manager@octopuslegacy.com"
        )
        assert checklist.employee_email == "newjoiner@octopuslegacy.com"
        assert len(checklist.steps_pending) == 12
        assert checklist.completed is False

    def test_complete_onboarding_step(self):
        self.om.initiate_onboarding("newjr@octopuslegacy.com", "2026-05-01", "Engineering", "mgr@co.com")
        result = self.om.complete_step("newjr@octopuslegacy.com", "create_google_workspace_account")
        assert result["success"] is True
        assert result["completed_count"] == 1
        assert result["pending_count"] == 11

    def test_complete_all_onboarding_steps(self):
        email = "complete@octopuslegacy.com"
        self.om.initiate_onboarding(email, "2026-05-01", "Operations", "mgr@co.com")
        for step in self.om.ONBOARDING_STEPS:
            self.om.complete_step(email, step)
        checklist = self.om.get_onboarding_status(email)
        assert checklist.completed is True
        assert len(checklist.steps_pending) == 0

    def test_assign_device_during_onboarding(self):
        self.om.initiate_onboarding("dev_user@octopuslegacy.com", "2026-05-01", "Engineering", "mgr@co.com")
        result = self.om.assign_device("dev_user@octopuslegacy.com", "SN-MBA-001")
        assert result["success"] is True
        assert self.om.onboarding_records["dev_user@octopuslegacy.com"].device_serial == "SN-MBA-001"

    def test_offboarding_workflow(self):
        email = "leaver@octopuslegacy.com"
        checklist = self.om.initiate_offboarding(email, "2026-04-30")
        assert len(checklist.steps_pending) == 10
        result = self.om.complete_offboarding_step(email, "suspend_google_workspace_account")
        assert result["success"] is True
        assert self.om.offboarding_records[email].account_suspended is True


# =============================================
# TICKET TRIAGE TESTS (6 tests)
# =============================================

class TestTicketTriageSystem:

    def setup_method(self):
        self.ts = TicketTriageSystem()

    def test_create_ticket_basic(self):
        ticket = self.ts.create_ticket(
            "Cannot access Google Workspace",
            "User cannot log in to Gmail",
            "user@octopuslegacy.com",
            "google_workspace",
            "P2"
        )
        assert ticket.ticket_id == "OL-0001"
        assert ticket.priority == "P2"
        assert ticket.status == "open"

    def test_auto_classify_critical(self):
        ticket = self.ts.create_ticket(
            "Total outage — Google Workspace down",
            "All users affected — email outage across the company",
            "admin@octopuslegacy.com",
            "google_workspace",
        )
        assert ticket.priority == "P1"

    def test_auto_classify_low(self):
        ticket = self.ts.create_ticket(
            "Minor cosmetic issue with portal",
            "Minor UI issue — nice to have fix",
            "user@octopuslegacy.com",
            "software",
        )
        assert ticket.priority == "P4"

    def test_assign_and_resolve_ticket(self):
        ticket = self.ts.create_ticket("MDM profile issue", "Device not receiving profile",
                                        "user@co.com", "mdm", "P3")
        self.ts.assign_ticket(ticket.ticket_id, "niveditha@octopuslegacy.com")
        assert self.ts.tickets[ticket.ticket_id].status == "in_progress"
        result = self.ts.resolve_ticket(ticket.ticket_id, "Profile re-pushed via Kandji")
        assert result["success"] is True
        assert self.ts.tickets[ticket.ticket_id].status == "resolved"

    def test_sla_deadline_set_correctly(self):
        ticket = self.ts.create_ticket("P1 test", "Critical issue", "user@co.com", "security", "P1")
        expected_deadline = ticket.created_at + __import__("datetime").timedelta(hours=SLA_HOURS["P1"])
        assert ticket.sla_deadline == expected_deadline

    def test_sla_compliance_report(self):
        # Create and resolve 2 tickets within SLA
        for i in range(2):
            t = self.ts.create_ticket(f"Issue {i}", f"Description {i}", "user@co.com", "software", "P3")
            self.ts.assign_ticket(t.ticket_id, "engineer@co.com")
            self.ts.resolve_ticket(t.ticket_id, "Fixed")
        report = self.ts.sla_compliance_report()
        assert report["total_resolved"] == 2
        assert report["within_sla"] == 2

    def test_escalate_ticket(self):
        ticket = self.ts.create_ticket("Complex MDM issue", "Cannot resolve remotely",
                                        "user@co.com", "mdm", "P2")
        result = self.ts.escalate_ticket(ticket.ticket_id, "Requires vendor support")
        assert result["success"] is True
        assert self.ts.tickets[ticket.ticket_id].status == "escalated"
        assert self.ts.tickets[ticket.ticket_id].escalated is True


# =============================================
# KNOWLEDGE BASE TESTS (5 tests)
# =============================================

class TestKnowledgeBase:

    def setup_method(self):
        self.kb = KnowledgeBase()
        # Seed some articles
        self.kb.add_article(
            "How to reset your Google Workspace password",
            "Go to accounts.google.com > Security > Change Password. Use 12+ chars with uppercase and special characters.",
            "google_workspace",
            tags=["password", "google", "accounts"]
        )
        self.kb.add_article(
            "MacBook MDM enrolment guide",
            "Open System Preferences > Profiles > Enrol Device. Contact IT if prompted for an enrolment URL.",
            "mdm",
            tags=["macbook", "mdm", "enrolment", "jamf"]
        )
        self.kb.add_article(
            "Connect to VPN",
            "Download Cisco AnyConnect, enter vpn.octopuslegacy.com, authenticate with Google SSO.",
            "networking",
            tags=["vpn", "networking", "remote"]
        )

    def test_search_by_keyword(self):
        results = self.kb.search("password")
        assert len(results) >= 1
        assert any("password" in r.title.lower() or "password" in " ".join(r.tags) for r in results)

    def test_search_with_category_filter(self):
        results = self.kb.search("enrolment", category="mdm")
        assert len(results) >= 1
        assert all(r.category == "mdm" for r in results)

    def test_search_no_results(self):
        results = self.kb.search("quantum_flux_capacitor")
        assert results == []

    def test_article_view_count_increments(self):
        articles = self.kb.search("VPN")
        article_id = articles[0].article_id
        self.kb.get_article(article_id)
        self.kb.get_article(article_id)
        assert self.kb.articles[article_id].views == 2

    def test_helpful_vote(self):
        results = self.kb.search("Google Workspace")
        aid = results[0].article_id
        self.kb.vote_helpful(aid)
        self.kb.vote_helpful(aid)
        assert self.kb.articles[aid].helpful_votes == 2

    def test_deflection_tracking(self):
        results = self.kb.search("MDM")
        aid = results[0].article_id
        self.kb.record_deflection(aid, "user1@co.com", ticket_created=False)
        self.kb.record_deflection(aid, "user2@co.com", ticket_created=False)
        self.kb.record_deflection(aid, "user3@co.com", ticket_created=True)
        report = self.kb.deflection_rate()
        assert report["total_interactions"] == 3
        assert report["deflected"] == 2
        assert report["deflection_rate_pct"] == pytest.approx(66.7, abs=0.1)

    def test_update_article(self):
        results = self.kb.search("VPN")
        aid = results[0].article_id
        result = self.kb.update_article(aid, "Updated VPN instructions with new endpoint.")
        assert result["success"] is True
        assert self.kb.articles[aid].content == "Updated VPN instructions with new endpoint."


# =============================================
# PLATFORM HEALTH MONITORING TESTS (6 tests)
# =============================================

class TestPlatformHealthMonitor:

    def setup_method(self):
        self.monitor = PlatformHealthMonitor()

    def test_record_healthy_service(self):
        status = self.monitor.record_status(
            "google_workspace", is_up=True, response_time_ms=120,
            uptime_pct=99.99, error_rate_pct=0.01
        )
        assert status.is_up is True
        assert len(self.monitor.get_active_incidents()) == 0

    def test_record_down_service_creates_incident(self):
        self.monitor.record_status(
            "slack", is_up=False, response_time_ms=0,
            uptime_pct=98.0, error_rate_pct=100.0
        )
        incidents = self.monitor.get_active_incidents()
        assert len(incidents) > 0
        incident_services = [i.service_name for i in incidents]
        assert "slack" in incident_services

    def test_slow_response_creates_warning(self):
        self.monitor.record_status(
            "jira", is_up=True, response_time_ms=3500,  # > 2000ms threshold
            uptime_pct=99.9, error_rate_pct=0.1
        )
        incidents = self.monitor.get_active_incidents()
        assert any(i.severity == "warning" for i in incidents)

    def test_resolve_incident(self):
        self.monitor.record_status(
            "github", is_up=False, response_time_ms=0,
            uptime_pct=97.0, error_rate_pct=50.0
        )
        incidents = self.monitor.get_active_incidents()
        assert len(incidents) > 0
        iid = incidents[0].incident_id
        result = self.monitor.resolve_incident(iid)
        assert result["success"] is True
        assert result["resolved"] is True

    def test_health_report_structure(self):
        self.monitor.record_status("google_workspace", True, 100, 99.99, 0.01)
        self.monitor.record_status("slack", True, 80, 99.9, 0.05)
        report = self.monitor.health_report()
        assert "services_up" in report
        assert "services_down" in report
        assert "active_incidents" in report
        assert "report_generated_at" in report

    def test_uptime_summary(self):
        self.monitor.record_status("google_workspace", True, 100, 99.9, 0.01)
        self.monitor.record_status("google_workspace", True, 120, 99.8, 0.02)
        summary = self.monitor.uptime_summary()
        assert "google_workspace" in summary
        assert summary["google_workspace"] == pytest.approx(99.85, abs=0.01)

    def test_create_manual_incident(self):
        incident = self.monitor.create_incident(
            "notion", "warning", "Notion API latency spike detected"
        )
        assert incident.incident_id == "INC-0001"
        assert incident.severity == "warning"
        assert incident.resolved is False
