# Octopus Legacy IT Support POC

**Candidate:** Niveditha Cherukuri
**Role:** IT Support Engineer — Octopus Legacy
**GitHub:** https://github.com/nivedithac01

---

## What This Demonstrates

This proof-of-concept project demonstrates the core IT support competencies required for the IT Support Engineer role at **Octopus Legacy** — a digital wills and estate planning platform.

Octopus Legacy runs a lean, cloud-first, SaaS-driven tech stack. As the sole IT engineer, you own everything from Google Workspace administration and Apple MDM device management, to user onboarding/offboarding, ticket triaging, SLA monitoring, and building a self-service IT environment for the team.

This POC replicates those workflows in a structured, testable Python codebase.

---

## Project Structure

```
octopus-legacy-it-support-poc/
├── README.md
├── requirements.txt
├── google_workspace/
│   └── workspace_admin.py       # Google Workspace user lifecycle management
├── apple_mdm/
│   └── mdm_provisioning.py      # Apple MDM device enrolment and compliance
├── onboarding/
│   └── onboarding_workflow.py   # New joiner onboarding / leaver offboarding
├── ticketing/
│   └── ticket_triage.py         # IT ticket triaging and SLA monitoring
├── knowledge_base/
│   └── kb_search.py             # Self-service knowledge base / FAQ search
├── monitoring/
│   └── platform_health.py       # Platform health checks and alerting
└── tests/
    └── test_all.py              # 30+ pytest tests covering all modules
```

---

## Modules

### 1. Google Workspace Admin (`google_workspace/workspace_admin.py`)
Simulates organisational-level Google Workspace administration:
- User account creation, suspension, and deletion
- Organisational unit (OU) assignment
- Security policy enforcement (2FA, password policies)
- Audit log generation for compliance reviews
- Group membership management

### 2. Apple MDM Device Provisioning (`apple_mdm/mdm_provisioning.py`)
Simulates Apple MDM fleet management (Jamf/Kandji-style):
- Device enrolment and profile assignment
- Compliance policy checks (encryption, OS version, screen lock)
- Remote wipe and unenrolment workflows
- Device inventory reporting

### 3. Onboarding / Offboarding Workflow (`onboarding/onboarding_workflow.py`)
Simulates the full joiner/mover/leaver lifecycle:
- New joiner account provisioning (Google Workspace + MDM)
- Hardware assignment and orientation checklist
- Role-based access assignment
- Leaver offboarding: account suspension, device retrieval, access revocation

### 4. Ticket Triaging & SLA Monitoring (`ticketing/ticket_triage.py`)
Simulates an IT helpdesk ticket management system:
- Priority classification (P1 Critical / P2 High / P3 Medium / P4 Low)
- SLA deadline assignment and breach detection
- Ticket escalation logic
- Queue management and resolution tracking

### 5. Knowledge Base / Self-Service (`knowledge_base/kb_search.py`)
Simulates a self-service IT knowledge base:
- Article search by keyword
- Category filtering (hardware, software, accounts, networking)
- Article rating and usefulness tracking
- Deflection rate calculation (tickets resolved via self-service)

### 6. Platform Health Monitoring (`monitoring/platform_health.py`)
Simulates IT platform health checks:
- Service uptime monitoring (Google Workspace, Slack, GitHub, etc.)
- Alert threshold detection
- Incident auto-creation on health failures
- Health report generation

---

## Running the Tests

```bash
pip install -r requirements.txt
pytest tests/test_all.py -v
```

**Expected output:** 30+ tests passing across all modules.

---

## Tech Stack

- **Python 3.9+**
- **pytest** — test framework
- **dataclasses** — structured data models
- **datetime** — SLA deadline calculation
- **typing** — type annotations throughout

---

## Relevance to Octopus Legacy

| JD Requirement | POC Module |
|---|---|
| Google Workspace admin (org level) | `google_workspace/workspace_admin.py` |
| Apple MDM device management (Jamf/Kandji) | `apple_mdm/mdm_provisioning.py` |
| User onboarding/offboarding lifecycle | `onboarding/onboarding_workflow.py` |
| IT ticket triaging and SLA management | `ticketing/ticket_triage.py` |
| Self-service IT environment | `knowledge_base/kb_search.py` |
| Platform monitoring and compliance | `monitoring/platform_health.py` |
| Python scripting for automation | All modules |
