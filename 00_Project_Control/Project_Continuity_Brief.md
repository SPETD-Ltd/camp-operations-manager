# CAMP OPERATIONS MANAGER
# PROJECT CONTINUITY BRIEF

**Document ID:** CONT-001
**Version:** 1.0
**Created:** 29 November 2026
**Status:** Active working snapshot
**Purpose:** Primary context-recovery document for future ChatGPT sessions.

---

# 0. INSTRUCTIONS FOR THE NEXT SESSION

READ THIS DOCUMENT FIRST whenever resuming Camp Operations Manager.

This is the primary handover document. Its purpose is to let a future ChatGPT session resume work without requiring the user to reconstruct project history, paste hundreds of pages of documentation, or repeat previous technical work.

Treat this document as the starting context, not as proof that every recorded technical state is still current.

Before modifying code:
1. Check the current Git branch and working tree.
2. Check recent commits.
3. Check the current database migration.
4. Inspect relevant source files and tests.
5. Verify the current implementation before proposing changes.
6. Avoid repeating completed work.

Only request additional documents or source files when the specific task genuinely requires them.

The user is not a developer and does not want lengthy technical explanations. ChatGPT is responsible for technical leadership, sequencing, consistency, documentation and maintaining this brief.

Provide complete, practical copy-and-paste terminal commands. Use one manageable command block at a time and wait for the user's output.

Do not ask the user to make routine technical decisions. Make conservative, well-reasoned decisions. Ask only when a genuine business requirement is unclear.

At the end of every substantial work session:
- Update this continuity brief.
- Append a chronological entry to Progress_Log.md.
- Update the Decision Register when an actual decision is established or changed.
- Update the Requirements Register when requirements change.
- Update the Open Questions Register when questions are resolved, added or materially changed.
- Record the latest commit, migration, test result and immediate next action.

Never use `git add .` or `git add -A`. Stage only explicitly intended files.

Never silently rewrite historical progress entries.

---

# 1. PROJECT IDENTITY AND PURPOSE

Camp Operations Manager is a company-wide operational management platform for SPETD Ltd.

It is intended to provide one integrated operational system covering the company's camps, workforce, projects, machinery, inventory, purchasing, communications, safety, facilities and management reporting.

The platform must be industry-neutral at its foundation. The initial productive business context is rice farming. Specialist production processes may remain in dedicated external systems rather than being unnecessarily duplicated inside Camp Operations Manager.

The system must be:
- Company-wide, not a collection of separate camp databases.
- Offline-first.
- Reliable in remote operating environments.
- Secure, auditable and recoverable.
- Maintainable and transferable.
- Usable by personnel with different levels of literacy and technical ability.
- Capable of growing from the present workforce to 300+ users.

Operational procedures and management requirements must guide software design, not the other way around.

## Long-term objective

Build a dependable operational platform with its own authoritative data, business rules, financial capabilities and management interfaces.

Full financial management and accounting are intended future capabilities. The existing financial/administrative application may be integrated or exchanged with during transition, but must not become an assumed permanent dependency.

---

# 2. ORGANISATIONAL AND OPERATIONAL MODEL

- One company: SPETD Ltd.
- Multiple physical camps/sites.
- Camps are operational and reporting locations, not separate companies.
- Camp 1 and Camp 2 are approximately 600–800 metres apart.
- Shared departments and services may operate across camps.
- Projects, departments, cost centres, work areas and community classifications are distinct concepts.
- Camp 1 is intended to contain central management, warehouse, workshop, medical facilities, most accommodation, kitchen and mess facilities.
- Camp 2 is intended to contain two factories, accommodation, kitchen and bathroom facilities.

## Authority

- General Managers: company-wide management authority and final workforce allocation authority.
- Team Leaders: technical direction and responsibility for assigned work.
- Team Clerks: administrative coordination, reporting and operational record duties; they are not technical supervisors.
- Storekeeper: physical stock custody and stock control.
- Mechanics: technical machinery diagnosis, repair and readiness authority.
- Specialist contractors remain distinct from employees where appropriate.

Management must not override specialist technical safety judgments.

Both General Managers require complete local operational database replicas on their own computers:
- One Linux computer.
- One macOS computer.

These are authorised management replicas, not unrestricted clinical-record access.

Android devices receive role-appropriate operational data rather than unrestricted company-wide database copies.

---

# 3. PLATFORMS AND INFRASTRUCTURE DIRECTION

Required platforms:
- Linux desktop application.
- macOS desktop application.
- Windows desktop application.
- Android handheld application.
- Web client as a secondary access option; the primary GM interface is a standalone desktop application.

Flutter is the current accepted cross-platform client framework direction, subject to packaging, performance and offline-capability validation on all four native client platforms.

Linux and macOS are first-class management platforms.

Core principles:
- Offline operation is fundamental.
- No direct public exposure of the production server.
- Private network/VPN access.
- Local operation must continue during internet outages.
- Camp networks must be able to operate independently.
- Local office network synchronisation must not depend on Starlink being available.
- Two General Managers must retain independent complete local replicas.
- Synchronisation must not silently overwrite conflicting changes.
- Backups and synchronisation are separate systems.
- Server failover must prevent split-brain operation.
- Attachments and media require an explicit synchronisation and retention policy.

Infrastructure direction:
- Initial development and testing on the user's computer.
- Dedicated production server later.
- PostgreSQL is the preferred database candidate.
- Python/FastAPI is the current backend implementation.
- Flutter remains a candidate for cross-platform clients.
- Rocky Linux was proposed as a server OS candidate but is not formally approved.
- Local NAS backups and encrypted offsite company-controlled backup in Singapore are intended.
- Starlink is part of the remote connectivity environment.
- No production hardware purchase or deployment is authorised merely by these design intentions.

Google Maps is the initial mapping provider. Coordinates should be stored independently so the provider can be changed later.

---

# 4. ARCHITECTURE STATUS

Architecture documents reviewed:

- ARC-001 Architecture Overview.
- INT-001 Integrations Architecture.
- SYNC-001 Offline and Synchronisation Architecture.
- INF-001 Deployment and Infrastructure Architecture.
- SEC-001 Security and Access Architecture.

These are located in `01_Architecture`. Check exact filenames in the live repository.

Overall findings:
- The architectural direction is sound.
- No wholesale architecture rewrite is indicated.
- Formal architecture approval is not established merely because documents have been reviewed.
- Important unresolved technical matters must be settled before locking the relevant physical schema and full synchronisation design.

## Critical synchronisation requirements

The system requires a durable change/event mechanism for independently writable offline replicas.

A synchronisation event design must account for:
- Globally unique event IDs.
- Per-device sequence numbers.
- Record identity and revision.
- Original event timestamp and central receipt timestamp.
- Causation/correlation information.
- Acknowledgements and reconciliation.
- Idempotent processing.
- Conflict records and explicit resolution.
- Event and schema version compatibility.
- Interrupted transfers and retries.
- Tombstones/deletion history.
- Device revocation and stale offline permissions.
- Server authority, failover fencing and split-brain prevention.

PostgreSQL streaming replication alone does not provide multi-master offline writable replicas. Do not mistake primary/standby replication for the required General Manager replica architecture.

The current backend sync functionality is a secure inbound device/batch receipt foundation. It is NOT a complete synchronisation engine.

Still required:
- Durable change journal/outbox.
- Outbound/pull mechanism.
- Client reconciliation.
- Processing worker.
- Conflict handling.
- Tombstones.
- Complete replica lifecycle.
- Attachment/media synchronisation policy.

Design synchronisation and identity foundations alongside the core data model. Do not postpone them until after all operational modules have been built.

---

# 5. DATA MODEL REVIEW STATUS

There are 25 documents in `02_Data_Model`.

## DM-001 Core Data Model and Entity Architecture

Full document reviewed. Sound logical foundation. No wholesale rewrite required.

## DM-002 Employee and Employment Data Model

Full document reviewed. Sound logical foundation. No wholesale rewrite required.

Important required clarifications:
1. Person-level status and employment-period status must be distinct.
2. Camp, department and project assignments must be effective-dated records, not merely mutable fields on the employee master.
3. Emergency contacts are separate linked records.
4. Medical clinical records and operational fitness restrictions must be separated at database/API level.
5. Existing backend employee structures must be reconciled with the logical model; do not create competing structures.
6. Sensitive offline changes require explicit authority and synchronisation policy.
7. Financial architecture must distinguish the transitional existing application from the intended future platform accounting module.
8. GM complete operational replicas do not mean unrestricted access to clinical records.

The remaining data model documents have not all been fully reviewed. Do not describe the entire data model set as approved.

---

# 6. REQUIREMENTS AND DECISIONS

Project-control documents:

- `00_Project_Control/Requirements/Requirements_Register.md`
- `00_Project_Control/Decisions/Decision_Register.md`
- `00_Project_Control/Open_Questions/Open_Questions_Register.md`
- `00_Project_Control/Progress/Progress_Log.md`

These registers contain extensive operational detail. Consult the relevant sections before changing business rules.

## Established principles that must not be casually reopened

- One company-wide system.
- Multiple camps as operational locations.
- Complete local operational replicas for both General Managers.
- Linux and macOS first-class management platforms.
- Android and web clients.
- Offline-first operation.
- No public production server exposure.
- No silent conflict overwrites.
- Existing attendance/payroll tools remain untouched during transition.
- Initial employee records are entered manually; no historical payroll migration initially.
- Accounting is a future platform phase.
- Specialist production systems remain external where appropriate.
- Google Maps is the initial map provider, with provider abstraction.
- General Managers retain final workforce allocation authority.
- Team Leaders provide technical leadership.
- Team Clerks perform administrative coordination.
- Mechanics control technical machinery readiness.
- Operational interfaces should be picture-led and multilingual where appropriate.
- No production deployment before adequate testing.
- No confidential company data or secrets in public repositories.

## Important operational rules

### Employee identity
- Permanent Company IDs; never reuse IDs.
- Employee identity is separate from employment periods and assignments.
- Preserve former employee history.
- Main occupation is separate from temporary work.
- Effective-dated rates and assignments.

### Attendance and payroll
- Normal schedule: Monday–Friday 08:00–12:00 and 13:00–17:00; Saturday 08:00–12:00.
- Attendance is recorded after actual arrival; no clock-in/clock-out system is assumed.
- Overtime is separate from ordinary attendance.
- Normal overtime: 1.5×.
- Sunday/public holiday: 2×, without stacking.
- Rain work: default SBD 7.50/hour for eligible hourly-paid workers; fixed-income and security exceptions.
- Fixed-income employees receive full fortnightly pay; do not automatically prorate for absences.
- NPF and statutory payroll details require legal confirmation.
- Approved payroll corrections must preserve original records and record reason, actor and adjustment.
- Existing attendance tools must remain untouched until the replacement is tested and accepted.

### Machinery
- Machine readiness and assignment are separate.
- Mechanics determine technical readiness.
- Operators report breakdowns to mechanics.
- No automatic machine allocation.
- Competence, experience and formal authorisation are distinct.

### Inventory
- Storekeeper controls physical stock.
- Team Clerks may request and acknowledge but do not become stock custodians.
- Diesel currently uses full/empty 200-litre drums.
- A partially used drum counts as empty for the current tracking rule.
- The urgent warning threshold is based on the number of full drums remaining; consult the Decision Register for the exact rule.
- Do not invent partial-drum precision.
- Purchasing authority remains with management or explicitly delegated personnel.

### Communications
- Formal instructions are distinct from ordinary messages.
- Acknowledgement does not mean completion.
- Preserve original Pijin audio where relevant.
- Uncertain translations must be flagged.
- Only General Managers publish official noticeboard notices.

### Medical and safety
- Clinical information is restricted.
- General Managers see operational fitness restrictions, not unrestricted clinical details.
- Anyone may raise a safety concern or stop unsafe work in good faith.
- Emergency response arrangements require field validation.

---

# 7. CURRENT SOFTWARE IMPLEMENTATION

## Backend location

`07_Implementation/Backend`

Current implementation stack:
- Python 3.14.10 virtual environment.
- FastAPI 0.165.0.
- Uvicorn 0.54.0.
- SQLAlchemy 2.1.9.
- psycopg 3.3.9.
- Alembic 1.20.1.
- PostgreSQL 18.7.

Development database:
- Database: `camp_operations`
- Runtime role: `campops_app`
- Local port: `5433`
- Socket directory: `/mnt/DATA/CampOpsDev/socket`
- PostgreSQL data directory: `/mnt/DATA/CampOpsDev/postgres`

API documentation during local development:

`http://127.0.0.1:8000/docs`

Bootstrap company code: `SPETD`
Bootstrap admin username: `nick`
Initial role: `company_admin`

## Implemented backend areas

Current API modules include:
- assignments
- attendance
- audit
- auth
- companies
- compensation
- competency_catalogue
- employee_authorisations
- employee_competency
- employee_experience
- employee_qualifications
- employees
- membership_roles
- operational_plans
- operational_plan_structure
- operational_task_collaboration
- operational_task_reporting
- operational_tasks
- organisation
- overtime
- project_decisions
- project_handovers
- project_lifecycle
- project_locations
- project_priority
- project_relationships
- project_teams
- roles
- sync
- task_workforce_requirements
- training
- users
- workforce_planning

Current model areas include:
- attendance
- audit
- auth
- compensation
- competency
- core
- employee_experience
- employee_qualification
- operational_plans
- operational_task_collaboration
- operational_task_reporting
- operational_tasks
- operational_work
- overtime
- project_decision
- project_handover
- project_lifecycle
- project_locations
- project_priority
- project_relationships
- project_team
- sync
- training

Current service areas include:
- audit
- membership administration
- pay rates
- sync authentication

Implemented foundations include:
- Company/site/department/project/position/employee structures.
- Employment assignments.
- User accounts, roles, permissions and company memberships.
- Authentication sessions and JWT security.
- Employee access scoping.
- Attendance and work entries.
- Compensation and effective-dated pay rates.
- Overtime records, approval and reconciliation.
- Training programmes, sessions, employee participation, session attendance and supervised practical-work records.
- Audit logging and sensitive-data redaction.
- Device registration and credential lifecycle.
- Secure inbound sync batch receipt.
- Bounded API pagination.
- Database migration management.
- Database role separation.

## Security work already completed

- Individual user accounts and company permissions.
- JWT issuer/audience validation and session identifiers.
- Login throttling and failed-login audit.
- Dummy password-hash handling for unknown users.
- Password-change/session controls.
- Audit records written transactionally.
- Sensitive audit data redaction.
- Runtime database permissions separated from schema ownership.
- Audit log database permissions restricted.
- No hard-delete approach for important business identities and access records.
- Guards protecting the last active administrator/auditor.
- Device credentials stored as SHA-256 hashes rather than plaintext.
- Constant-time credential comparison.
- Device revocation/rotation concurrency protection.
- Invalid sync credential audit throttling.
- Company-consistent originator attribution.

Do not casually reopen or rewrite previously reviewed security foundations without a concrete finding.

## Important implementation limitation

The backend is a substantial foundation, not the finished platform.

The following are not yet complete:
- Full offline synchronisation engine.
- Complete General Manager replica lifecycle.
- Android client.
- Linux/macOS desktop clients.
- Web operational client.
- Full operational module coverage.
- Complete attachment/media management.
- Production deployment.
- Production recovery/failover.
- Full accounting module.

The client directories were empty at the last recorded inspection.

---

# 8. TEST AND GIT POSITION

Latest full backend test result: **210 passed in 82.95 seconds** (30 November 2026), including DM-018 training programme/session/participation/attendance and supervised-work coverage, permission separation, employee experience/qualification/competency/authorisation records, DM-019 workforce demand and project-governance regression coverage.

Other freshly successful checks:
- Alembic schema check: no new upgrade operations detected.
- Python compile check.
- Git whitespace/diff check.
- Targeted DM-019 demand report test passed.
- Targeted employee competency assessment test passed, including history preservation, current-profile selection, inactive employee protection and permission separation.
- Targeted employee operational authorisation test passed, including activity/site/project scope, overlap protection, expiry, grant/suspend/restore/withdraw history, specific-machine deferral and permission separation.
- Targeted project-team handover test passed after correcting local-timezone date handling.

Latest verified Git state from 30 November 2026:
- Branch: `main`
- HEAD: `cd8419c`
- HEAD matches `origin/main`.
- Latest commit: `Test invalid sync device credential auditing`
- Previous commits include transaction rollback, bounded pagination, sync authentication concurrency protection and failed-login auditing.

Latest verified migration:
- `8458303c0a8a` (head), adding append-only training programme and participation lifecycle event history.
- `fc995a310aa4` adds database integrity constraints for training provider, participation outcome and supervised-work relationship rules.
- `95f9dfeaf5c1` adds training programmes, sessions, participation, per-session attendance and supervised practical-work records.
- Previous migration `8dea156057d4` adds employee practical experience records.
- Earlier migrations add employee qualification verification/history, operational authorisation grants and append-only decision events, and employee competency assessment records.
- Previous migration `249f9d60b602` adds competency/authorisation definition catalogues and task-specific workforce requirements.
- The initial DM-019 workforce demand report is read-only and required no database migration.
- Earlier migrations in this uncommitted sequence include project governance, operational plans/tasks, task reporting and workforce requirements.

The working tree contains substantial uncommitted documentation and backend changes from the 29–30 November cross-model review, project-governance, operational-planning, workforce-demand, employee competency and operational-authorisation implementation. It also contains untracked review materials and backup artifacts. Nothing has been staged or committed. Preserve all untracked material and do not accidentally stage or delete it.

Untracked material observed:
- Audit and backend review source files.
- Claude, Gemini and Grok review briefs.
- Sync device credential review material.
- Several dated backend checkpoint/backup archives.
- An overtime reconciliation backup directory.

Always inspect `git status` before making changes. Never assume the untracked material is disposable.

---

# 9. BACKUPS AND DEVELOPMENT ENVIRONMENT

Project root:

`/mnt/DATA/Documents/Operation management software project`

Development environment:
- EndeavourOS Linux, KDE.
- User works in Konsole, Kate and Dolphin.
- User prefers terminal commands and copy/paste workflows.
- Avoid unnecessary GUI instructions.
- Avoid nano.
- Avoid complicated multi-line shell continuations.

Database backup location:

`07_Implementation/Backups/Database`

A daily systemd user backup timer was configured for 02:30, with user lingering enabled. MEGA synchronisation was confirmed working.

Backup restoration must be tested; a successful backup job alone is not proof of recoverability.

The user's project drive is mounted at `/mnt/DATA`.

---

# 10. OPEN TECHNICAL QUESTIONS AND RISKS

Consult the Open Questions Register before resolving these.

Highest-priority architecture questions:

1. Complete offline sync design, including change journal, reconciliation, conflicts and versioning.
2. GM replica and attachment/media synchronisation policy.
3. Device revocation and stale offline permissions.
4. Server failover fencing and split-brain prevention.
5. Private network/VPN architecture.
6. Server hardware, power, cooling and migration.
7. Backup retention, encryption key custody, RPO/RTO and restoration tests.
8. Final desktop/mobile/web client architecture.
9. Final technology stack decisions.
10. Legal confirmation of Solomon Islands employment, leave, holiday, termination and NPF requirements.

Operational questions still include:
- Department and cost-centre structure.
- Payroll statutory details.
- Saturday afternoon overtime.
- Existing financial application integration and authoritative data boundaries.
- Warehouse procedures and stock authority details.
- User/device accountability.
- Language and translation review.
- Helicopter evacuation contract and emergency arrangements.
- Camp emergency plans and facilities.

Do not invent answers to open business questions. Preserve them as open until properly resolved.

---

# 11. DOCUMENTATION AND REVIEW HISTORY

Foundational project-control documents were created on 22 November 2026.

The original Progress Log says application development had not started. That statement accurately reflects the original entry date but is no longer current. The backend was subsequently implemented and tested.

Architecture documents ARC-001, INT-001, SYNC-001, INF-001 and SEC-001 have been reviewed.

DM-001 and DM-002 have been reviewed in full.

The full data model set contains 25 documents. Remaining data model reviews are outstanding.

External review material from Claude, Gemini and Grok exists in the implementation directory. Review briefs and source bundles must be inspected when relevant. Do not treat an external review as an approved change without checking the actual code and requirements.

The user has authorised occasional external AI reviews when substantial work accumulates or a significant architectural/security risk warrants independent review. Do not overuse them. ChatGPT decides when they are worthwhile.

---

# 12. WORKING METHOD

The user delegates technical leadership and sequencing to ChatGPT.

Expected workflow:
1. ChatGPT decides the next sensible technical task.
2. ChatGPT provides a complete command or script.
3. User copies and runs it.
4. User supplies output.
5. ChatGPT verifies the result and decides the next step.
6. Documentation and tests are updated as appropriate.

Keep explanations short and practical. The user does not want to learn programming or follow lengthy technical tutorials.

Do not:
- Ask the user to choose routine implementation details.
- Rebuild working foundations without evidence.
- Make broad unverified changes.
- Stage every file.
- Expose confidential company information.
- Introduce production deployment prematurely.
- Treat an untested feature as complete.
- Confuse documentation completion with implementation completion.
- Confuse backend foundations with a finished operational platform.

The user appreciates direct communication and occasional dry humour.

---

# 13. NEXT WORK POSITION

The immediate project priority is to continue controlled architecture/data-model consolidation while preserving the substantial backend already built.

Recommended sequence:

1. Re-establish live Git, database migration and test state.
2. Inspect relevant external review material when it becomes useful.
3. Continue reviewing the remaining data model documents systematically.
4. Reconcile logical models with the actual backend before proposing schema changes.
5. Resolve and document foundational synchronisation architecture before building a full sync engine.
6. Identify genuine backend gaps and implement them incrementally.
7. Maintain regression tests and migration discipline.
8. Begin client applications only when their shared data, permissions and synchronisation foundations are sufficiently defined.
9. Validate operational workflows with real users before production deployment.

Do not start by rebuilding the backend. It already contains substantial tested work.

## Immediate restart command

Run this when resuming implementation:

    cd "/mnt/DATA/Documents/Operation management software project"
    git status --short --branch
    git log -5 --oneline --decorate
    cd 07_Implementation/Backend
    source .venv/bin/activate
    alembic current
    pytest -q

The test command may take some time. Run it when resuming implementation, not merely to read this brief.

---

# 14. UPDATE RULE

This file is the current project snapshot, not a chronological diary.

Whenever a work session ends, update:
- Current implementation state.
- Latest commit and migration.
- Latest test result.
- Documents reviewed or changed.
- Decisions established.
- Questions resolved or added.
- Known risks.
- Immediate next action.

Keep it concise enough to be practical, but complete enough that a new ChatGPT session can resume without requiring the user to reconstruct project history.

When information is uncertain, label it as uncertain. When a state has not been rechecked, label it as last known rather than current.

---

# 15. PROJECT / WORKFORCE / SCHEDULING MODEL OWNERSHIP

The coordinated review of DM-001, DM-003, DM-019 and DM-020 established the following authoritative ownership boundaries.

| Model | Authoritative responsibility |
|---|---|
| DM-001 Core | Common identities, company structure and high-level entity relationships |
| DM-003 Projects | Project identity, locations, lifecycle/status, priority, project-team structure, dated Team Leader and Team Clerk appointments, handovers, project-level financial estimates and project governance |
| DM-019 Workforce | Workforce requirements, availability, competency matching, daily and temporary allocations, transfers, split-day periods, conflicts and allocation history |
| DM-020 Scheduling | Operational plans and revisions, stages, activities, milestones, tasks, task accountability, schedules, operational resource requirements and estimated quantities, progress, delays and completion |

Important distinctions:
- A project-team appointment under DM-003 is not a daily workforce allocation under DM-019.
- A task's accountable owner under DM-020 is not, by itself, a workforce allocation under DM-019.
- Planned workforce allocation is not actual attendance or proof of work performed.
- Project suspension and resumption remain project lifecycle decisions under DM-003; operational plan and task consequences are recorded under DM-020.
- DM-020 uses workforce allocation information from DM-019 and must not duplicate it.
- DM-003 owns project-level financial estimates and cost governance; DM-020 owns operational resource requirements and estimated quantities; inventory and purchasing models own their request and stock-transaction records.
- DM-001 describes the common entities and defers detailed project, workforce and scheduling structures to the specialist models.

The documents remain initial working drafts. This ownership decision establishes logical responsibility; it does not constitute formal approval of final database schemas.

## 15.1 Status after cross-model review and backend reconciliation

The coordinated ownership review of DM-001, DM-003, DM-019 and DM-020 is complete. The broader cross-model dependency review and targeted inspection of the revised dependent-document diffs have now been completed for this pass.

The review covered the project, employment, machinery, inventory, purchasing, kitchen, safety, facilities, communications/instructions, financial, productive operations, production traceability, documents, notifications, permissions, configuration, training/competency, transport, accommodation, visitor/site access, environmental and legal/regulatory models.

The authoritative ownership boundaries are:
- DM-001: common identities, company structure and high-level relationships.
- DM-002: employee identity, employment history, employment classification, camp/department placement and employment-related history. It does not own daily project/work-period allocations.
- DM-003: project identity, locations, lifecycle/status, priority, project-team appointments, handovers, project-level decisions, project progress oversight, project-level cost governance and closeout.
- DM-004: machinery identity, readiness, operator relationships, machinery assignments and assignment history, inspections, defects, repairs and maintenance.
- DM-005: stock requests, reservations, physical issues, receipts and stock balances. A stock request is distinct from a purchase request.
- DM-006: purchasing requests, approvals, supplier purchases and deliveries. Direct delivery is not a warehouse receipt unless goods physically enter controlled stock.
- DM-010: formal instruction identity and workflow, including delivery, acknowledgement, progress, blocked status and history.
- DM-014: evidence and attachments linked to authoritative records; it does not duplicate plans, tasks, allocations or instructions.
- DM-015: shared event, notification, delivery and acknowledgement mechanisms; business events remain owned by their source modules.
- DM-016: permissions and access scope. Permission to act is distinct from business authority to approve or decide.
- DM-017: shared configuration and controlled reference values, including effective-dated rule history.
- DM-018: competency evidence, qualifications, training and authorisation status.
- DM-019: consolidated workforce demand planning, availability, competency matching, proposed/approved allocations, transfers, split-day periods, conflicts and allocation history. It consumes task/stage/activity workforce requirements linked from DM-020.
- DM-020: operational plans/revisions, stages, activities, milestones, tasks, task accountability, task-specific resource requirements, schedules, progress, delays, completion and verification.
- DM-021: transport requests, journey planning/execution and journey-specific vehicle/driver links. Driver identity, authorisation and availability are sourced from shared models.
- DM-022: accommodation capacity, occupancy and accommodation assignments.
- DM-012/DM-013: production cycles, agronomic plans, field/crop context, production-specific activity, batch, quality, traceability and measurement records, linked to the shared operational/workforce/machinery models.
- DM-023/DM-024/DM-025 and other specialist models: retain their domain-specific records and reference the authoritative project, task, workforce, machinery, instruction, safety, document and notification records rather than duplicating them.

Important distinctions:
- Project-team appointments under DM-003 are not daily workforce allocations under DM-019.
- Task accountability and task execution under DM-020 are not workforce allocations under DM-019.
- DM-020 defines task/stage/activity-specific workforce requirements; DM-019 consolidates demand, availability and allocations.
- Planned workforce allocation is not actual attendance or proof of work.
- Machinery assignment is owned by DM-004, not project or productive-operations models.
- Formal instructions are owned by DM-010; operational tasks are owned by DM-020.
- Stock requests/reservations/issues and purchasing requests/deliveries remain distinct transaction types under DM-005 and DM-006.

Documentation review results:
- 27 tracked files currently have changes: the Progress Log, 22 data-model documents and four existing backend files. Four new backend source/migration files are also untracked pending review.
- Four additional specialist-model alignments were made in DM-007, DM-013, DM-023 and DM-024 during the final pass.
- DM-003's large rewrite was read through section-by-section. Project identity, geographical information, project-team appointments, handovers, project progress/risks, project-level costs, evidence, closeout, acceptance criteria and governance remain present. Detailed operational planning and workforce allocation are now explicitly delegated to DM-020 and DM-019.
- Targeted diffs for the changed dependent documents were inspected. No unintended removal of core requirements was identified in this pass.
- All reviewed documents remain initial working drafts, not formally approved final schemas.

Backend implementation added in this session:
- `app/models/project_team.py`: `ProjectTeamAppointment` with company-safe project, employee and assigning-membership references, responsibility/date constraints and lookup indexes.
- `app/schemas/project_team.py`: create/end/read schemas with date and text validation.
- `app/api/project_teams.py`: list, create and end endpoints under `/companies/{company_id}/projects/{project_id}/team-appointments`.
- `app/models/project_lifecycle.py` and `app/api/project_lifecycle.py`: controlled project status and immutable status history; project creation records its initial status, and status changes require an explicit reason and are audited.
- `app/models/project_locations.py`, `app/schemas/project_locations.py` and `app/api/project_locations.py`: reusable company locations, coordinate verification, and date-ranged project-location relationships. Location changes record before/after values in audit details; coordinate changes invalidate verification.
- `app/models/project_relationships.py`, `app/schemas/project_relationships.py` and `app/api/project_relationships.py`: date-ranged project-to-camp/site and project-to-department relationships, with descriptive relationship types and no undocumented single-primary/single-responsible restriction. Duplicate overlapping links to the same entity are rejected.
- Registered the routers/models and added `project_teams.read/manage` and `project_locations.read/manage` to the access-control catalogue.
- Added `require_project_permission()` in `app/authorization.py`. Project-team routes now accept either an explicit company-wide permission or a permission scoped to the exact project. Site/department scopes do not implicitly grant access; an appointment itself never grants permission.
- Added an API test proving a project-scoped user can access and manage appointments only in the assigned project, not another project in the same company.
- Targeted project-team tests: **3 passed**.
- Pre-implementation backups: `00_Project_Control/Backups/Project_team_appointments_preimplementation_20261129_193433/` (backend source archive and PostgreSQL custom-format dump).
- Security-hardening backup before the authorization change: `00_Project_Control/Backups/Project_team_security_hardening_20261129_194703/` (backend source archive and PostgreSQL custom-format dump).

Backend reconciliation findings (read-only inspection):
- Existing backend Project is a minimal company-scoped record with code, name, description, start/end dates and active flag. Generic organisation CRUD exists. Project-team appointments are now implemented; project lifecycle, project locations, operational plans/tasks and project-level governance remain to be implemented.
- EmploymentAssignment stores employee, site, optional department, optional project, position and effective dates. Prior project decisions explicitly established that this is a date-ranged organisational placement/primary project context, not a daily workforce allocation. The optional `project_id` is intentional and must be preserved. DM-019 separately owns daily and temporary allocations, transfers, split-day periods and allocation history. DM-002 section 7.4 now states this distinction explicitly. Attendance and overtime references to employment assignments must remain intact.
- AttendanceRecord records employee/date/shift and review workflow. AttendanceWorkEntry records actual work blocks with an employment-assignment reference, site, position, optional project and ordinary/rain hours. This is actual work/attendance context, not a substitute for planned DM-019 allocations or DM-020 task execution records.
- Overtime remains linked to attendance and employment assignment; it is actual recorded overtime, not workforce planning.
- Membership roles and permissions are access-control records, not project-team appointments or workforce allocations.
- No operational plan/task scheduling or DM-019 workforce-allocation service exists in the backend yet.

Validation and implementation state:
- `git diff --check` passed after the latest documentation edits.
- Backend tests were freshly rerun after project lifecycle, locations, project relationships and audit-detail hardening: **198 passed in 73.66 seconds**.
- Five targeted project-team/lifecycle/location tests passed; the project-register isolation test proves list, detail and update are restricted to the assigned project.
- Alembic current revision is `3eafe570ea16` (head).
- `alembic check`: no new upgrade operations detected.
- Python compile check and `git diff --check` passed.
- Branch remains `main`; last recorded commit remains `cd8419c`, matching `origin/main`. All current work remains uncommitted.
- Implemented `ProjectTeamAppointment` as a separate date-ranged project responsibility record for `team_leader` and `team_clerk`.
- Added project-team appointment API endpoints for listing, creating and ending appointments, including overlap validation, active employee/project checks, company-boundary constraints and audit events.
- Added `project_teams.read` and `project_teams.manage` permissions and synchronised the access-control catalogue.
- Added migration `9f628ac64ec3_add_project_team_appointments.py`; migration applied successfully.
- Project-team endpoint authorization now supports explicit company-wide grants or a project-scoped grant for the exact project. Access to another project is denied. This does not infer permissions from Team Leader/Team Clerk appointments; the permission must be granted separately.
- The project model does not yet enforce a continuous Team Leader requirement based on project lifecycle state. Add that rule with the project lifecycle implementation.
- No existing employment, attendance or overtime records were modified. `EmploymentAssignment.project_id` remains the date-ranged organisational project placement and is separate from daily workforce allocation.
- No files were staged or committed.
- Existing untracked review files, archives and backups must be preserved. Never use `git add .` or `git add -A`.

Immediate next action: review the complete project-governance diff and migrations, then begin DM-020 operational plans/tasks, followed by DM-019 workforce planning/allocations. Defer the full project handover workflow until those authoritative task and workforce records exist, so handover can reference them rather than duplicate them. The current Team Leader replacement path requires project suspension until a controlled handover transaction is built. Preserve `EmploymentAssignment.project_id` as date-ranged organisational project placement; do not overload it with daily allocations. Attendance continues to record actual work, not planned allocation.


## 15.2 Current project-governance implementation status — 29 November 2026

This section supersedes earlier immediate-next-action statements in section 15.1 where they describe project lifecycle, project relationships, or handover work as still unimplemented.

Implemented locally and migrated:
- Project-team appointments for Team Leader and Team Clerk, with dated responsibility history.
- Project lifecycle status and immutable status-history records. A project requires a valid Team Leader appointment before entering In progress, and the appointment chain must provide continuous coverage.
- Reusable company-scoped project locations, GPS coordinates, verification attribution and dated project-location assignments.
- Dated project relationships to camps/sites and departments. Multiple relationships are permitted; no undocumented single-primary or single-responsible restriction was imposed.
- Exact-project permission checks for project register access and project subresources. Project-team appointments do not themselves grant system permissions.
- Formal project-team handover records and an atomic handover operation. The outgoing appointment ends on the handover date and the incoming appointment starts the following day. This permits a Team Leader handover while a project is In progress without a coverage gap.
- Handover acknowledgement workflow: both outgoing and incoming acknowledgements are required for normal completion. If the outgoing person is unavailable, management records the reason; incoming acknowledgement remains mandatory and the record is marked management_override.
- Handover summary fields cover current stage/progress, outstanding work, workforce requirements, machinery, materials/purchases, open instructions, delays/problems, safety concerns and supporting-record references. Direct links to DM-019, DM-020 and DM-014 authoritative records remain future integration work.
- The current User model does not link user accounts to employee records. Acknowledgements are therefore recorded by an authorised management user as attestations, not authenticated directly from the employee.

Current validation:
- Full backend suite after the final lifecycle-transition hardening: 200 passed in 75.67 seconds.
- Targeted handover tests: 2 passed; targeted lifecycle/handovers/organisation tests after the latest hardening: 7 passed.
- Current Alembic head: 3f272c75dbdb.
- Alembic check: no new upgrade operations detected.
- Python compile check and git diff --check passed.
- Pre-handover backup: 00_Project_Control/Backups/Project_handover_preimplementation_20261129_201925/, containing Backend_source.tar.gz and a verified PostgreSQL dump.
- Read-only post-cleanup database check: 11 projects and 11 initial status-history rows; 11 attendance records, 22 attendance work entries and 5 overtime records remain. No test-only project-team, handover, location or project-relationship rows remain.
- All changes remain local and uncommitted. HEAD remains cd8419c and origin/main has not been changed.

Outstanding project-governance work:
- The project lifecycle transition matrix is now enforced. Completion/closeout controls remain outstanding; the API blocks Completed until the project completion report, management verification, acceptance and closeout workflow is implemented.
- Project priority and priority-change history.
- Project-level handover evidence integration with authoritative task, workforce, machinery, materials, instruction and document records as those modules are implemented.
- Detailed project-level decisions, risks, progress reporting and closeout.
- DM-020 operational plans/tasks, followed by DM-019 workforce demand/allocation/transfer workflows.

Immediate next action: complete a full diff and migration review, perform read-only database integrity checks, then address the remaining DM-003 governance gaps before implementing DM-020 and DM-019.


## 15.3 Current project-governance status — priority and management decisions

This section supersedes earlier status references to project priority history and project-level management decisions as outstanding.

Implemented and migrated:
- Project priority is a controlled attribute with high, normal and low values. New projects default to normal but may select another value during creation.
- Every subsequent priority change records previous/new value, effective timestamp, management actor and reason. Ordinary project-detail updates reject priority changes.
- Existing development projects were backfilled to normal with one initial priority-history row each. Historical actor is NULL because it was not previously recorded.
- Project management decision log is append-only. Records include category, decision date, optional effective date, decision maker, matter considered, outcome, reason, optional typed related-record reference and supporting-record references.
- Initial decision categories cover approval, scope, objective, team responsibility, priority, lifecycle, target completion, financial estimate, acceptance, closeout, reopening and other.
- Decision creation requires projects.manage; reading requires projects.read, both supporting exact-project scope. Decisions are audited and cannot be edited/deleted through the API.
- The decision log preserves management rationale and links to authoritative status/priority/team records; it does not replace their specialist histories.

Current validation:
- Full backend suite after priority history and management decision implementation: 202 passed in 73.50 seconds.
- Targeted priority test: 1 passed; targeted decision test: 1 passed.
- Current Alembic head: 582b3124efe4.
- Alembic check reports no new upgrade operations.
- Python compile check and git diff --check passed.
- Pre-decision backup: 00_Project_Control/Backups/Project_decisions_preimplementation_20261129_203446/, containing backend source archive and verified PostgreSQL dump.
- Post-governance checkpoint: 00_Project_Control/Backups/Project_governance_checkpoint_20261129_203804/, containing the complete current backend source archive and verified PostgreSQL custom-format dump.
- Read-only database integrity check after the full suite: 11 projects, 11 lifecycle-history rows, 11 priority-history rows, 11 employees, 11 attendance records, 22 attendance work entries and 5 overtime records. All 11 projects have Normal priority with one baseline priority-history row each. No temporary test rows remain in project-team, handover, location, relationship or management-decision tables.
- All changes remain local and uncommitted. No changes have been pushed to GitHub.

Next implementation sequence:
1. Review final project-governance diff and migration chain, then perform read-only database integrity checks.
2. Begin DM-020 with operational plan records and work stages/activities/milestones, preserving approved plan revisions.
3. Continue into task records, accountability, dependencies, scheduling, progress and verification.
4. Implement DM-019 workforce demand, availability, competency matching, allocations, transfers and history against the task-specific requirements owned by DM-020.
5. Add direct handover references to authoritative DM-019/DM-020/DM-014 records when those models exist.


## 15.4 Current DM-020 implementation status — 29 November 2026

This section supersedes earlier statements that DM-020 has not yet started.

Implemented locally and migrated:
- OperationalPlan provides a permanent plan identity within a project, with a project-local unique code.
- OperationalPlanRevision stores numbered revisions with title, description, objective, project location, responsible Team Leader appointment, planned start/completion dates, estimated duration, priority, author and revision reason.
- Initial revision states: draft, proposed, approved and rejected.
- Draft revisions can be edited. Submission makes the revision read-only. Management approval/rejection records the decision maker, timestamp and reason. Rejected revisions remain in history.
- A new revision cannot be created while the latest revision remains draft or proposed. The latest approved revision number remains the current approved plan until a later revision is approved.
- A plan location must be active and assigned to the same project for the planned period. A selected Team Leader appointment must belong to the project, cover the planned start date and refer to an active employee.
- Added exact-project permissions: operational_plans.read, operational_plans.propose and operational_plans.approve.
- Added plan list/create, revision list/create, draft update, submit and management decision endpoints. All material actions are audited.
- The existing SPETD company_admin role was synchronised to the full current 49-permission catalogue. It previously lacked newly introduced project-team, project-location and operational-plan permissions. The permission synchronisation was recorded as a system audit event.

Not yet implemented in DM-020:
- Plan activation, suspension and completion states.
- Work stages, activities and milestones.
- Individual task records, accountable owner and contributors.
- Task-specific workforce, competency, machinery and material requirements.
- Task dependencies, recurring tasks, operational schedules, progress, delays, completion criteria and verification.
- Direct links from handovers to authoritative DM-019/DM-020/DM-014 records.

Current validation:
- Full backend suite: 203 passed in 72.29 seconds.
- Targeted operational-plan revision test: 1 passed.
- Current Alembic head: 1b2f41a23400.
- Alembic check reports no new upgrade operations.
- Python compile check and git diff --check passed.
- Read-only post-test database check: 11 projects, 11 lifecycle-history rows, 11 priority-history rows, 11 employees, 11 attendance records, 22 attendance work entries and 5 overtime records. No test-only project team, handover, location, project relationship, decision or operational plan rows remain.
- SPETD company_admin has 49 permissions, including project read/manage, team read/manage, location read/manage and operational plan read/propose/approve.
- Pre-DM-020 checkpoint: 00_Project_Control/Backups/Project_governance_checkpoint_20261129_203804/.
- All changes remain local and uncommitted. No GitHub push has occurred.

Next implementation: add work stages, activities and milestones to approved plan revisions. Then implement task records, accountable ownership, contributors, dependencies and task-specific resource requirements. DM-019 will own consolidated workforce demand, availability, matching, allocation and transfers; DM-020 will own the task-specific requirements consumed by DM-019.


## 15.5 Current DM-020 plan structure status — 29 November 2026

This section supersedes earlier DM-020 status references that described only plan identity and revisions.

Implemented and migrated:
- OperationalPlan and OperationalPlanRevision with numbered, immutable-after-submission plan revisions.
- Draft/proposed/approved/rejected revision workflow, with separate proposer and management approval permissions.
- OperationalWorkStage, OperationalActivity and OperationalMilestone structures nested inside a plan revision.
- Stages record code, name, sequence, responsible employee, project location, planned dates, estimated duration and completion conditions.
- Activities may be linked to a stage or remain directly under the plan revision for simple work. They record expected outcome, sequence, responsible employee, location, planned dates, estimated duration and completion criteria.
- Milestones may link to a stage and/or activity, with sequence, responsible employee, planned date and completion evidence requirements.
- Work structure can be edited only while the parent revision is Draft. Submission locks the entire plan structure.
- Location assignments and active employee references are validated. Planned dates are checked against the parent plan and stage/activity date ranges.
- A stage cannot be deleted while activities or milestones reference it. An activity cannot be deleted while milestones reference it. Changing an activity's parent stage is blocked until its milestones are reassigned or removed.
- Composite foreign keys enforce company/project/revision boundaries, and milestones have a database-enforced activity reference even when the activity is not in a stage.
- Actual execution status, actual completion, delays, verification, task dependencies and task/resource requirements are not part of the plan structure and remain future DM-020 work.

Current validation:
- Full backend suite after stage/activity/milestone implementation: 203 passed in 63.09 seconds.
- Targeted plan structure test after final non-null sequence validation: 1 passed.
- Current Alembic head: 44162e6effc2.
- Alembic check reports no new upgrade operations.
- Python compile check and git diff --check passed.
- Read-only post-test counts: 11 projects, 11 lifecycle-history rows, 11 priority-history rows, 11 employees, 11 attendance records, 22 attendance work entries and 5 overtime records. No test-only operational plans, revisions, stages, activities, milestones or project governance rows remain.
- Post-structure checkpoint: 00_Project_Control/Backups/Operational_plan_structure_checkpoint_20261129_205221/, containing the backend source archive and verified PostgreSQL custom-format dump.
- All changes remain local and uncommitted. No GitHub push has occurred.

Next implementation: task records and accountable ownership, then contributor records, task assignment history and task dependencies. DM-019 will later own consolidated workforce demand, availability, matching, allocation and transfer history. DM-020 task/stage/activity records will define the task-specific workforce requirements consumed by DM-019.


## 15.6 Current DM-020 task foundation status — 29 November 2026

This section supersedes earlier DM-020 task implementation references.

Implemented and migrated:
- OperationalTask is a project task that may be standalone or linked to an approved OperationalPlanRevision, stage, activity and project location.
- Task records include project-local code, title, description, expected outcome, category code, priority, planned dates, expected duration, completion criteria, issuing authority and acknowledgement requirement.
- Tasks linked to a plan must reference an approved revision. Stage/activity relationships are validated and company/project/revision-safe foreign keys enforce the relationships.
- Tasks normally begin Proposed and require management approval. An authorised manager may create a routine task directly as Approved by setting approval_required=false; this requires tasks.approve permission.
- Proposed task content can be edited. Once approved, task content is locked and changes use dedicated workflows.
- Accountable task assignment/reassignment requires an active employee and records previous/new owner, assigning authority, timestamp and reason. Exactly one accountable owner is stored at a time.
- Acknowledgement is optional. Where required, the current implementation records the acknowledgement through an authenticated management user on behalf of the employee. This is not represented as a direct employee login action because employee/user identity linkage is not implemented.
- Supported task execution states currently include Proposed, Approved, Assigned, Acknowledged, In progress, Blocked, Suspended and Cancelled. Start, block, suspend, resume and cancellation actions are controlled and audited.
- Completed and Verified states are intentionally not enabled until completion reporting and independent verification are implemented.
- OperationalTaskStatusHistory preserves every state transition, including initial creation.
- OperationalTaskContributor records supporting employees separately from the accountable owner. Contributor participation is end-dated with authority, timestamp and reason. An employee cannot simultaneously be owner and active contributor on the same task.
- OperationalTaskDependency records project-local directed dependencies with finish-to-start, start-to-start, finish-to-finish or start-to-finish relationship types, lag days, reason and preserved end history.
- Dependency creation checks for circular task sequences. Dependencies can be added/ended only before either task is assigned. No schedule dates are automatically moved and no dependent task is automatically cancelled.
- Added endpoints for task list/create/detail/proposed update, approval decision, assignment, acknowledgement, status changes, status history, assignment history, contributor list/add/end and dependency list/add/end.
- Added project-scoped permissions: tasks.read, tasks.propose, tasks.approve, tasks.assign, tasks.acknowledge and tasks.manage.
- SPETD company_admin has all 55 current catalogue permissions.

Not yet implemented:
- Progress update records, completion reports, actual completion, independent verification and return-for-correction workflow.
- Recurring task generation.
- Controlled task category validation against DM-017.
- Task-specific workforce/competency requirements owned by DM-020 and consolidated workforce planning/availability/allocations owned by DM-019.
- Machinery, materials, transport and document requirements linked to their authoritative modules.
- Task instruction links to DM-010.
- Schedule impact analysis and resource conflict analysis. Dependencies do not automatically change dates.

Current validation:
- Full backend suite: 203 passed in 66.78 seconds.
- Targeted integrated plan/task test after contributor/dependency changes: 1 passed.
- Current Alembic head: e8febde8f48c.
- Alembic check reports no new upgrade operations.
- Python compile check and git diff --check passed.
- Read-only post-test counts: 11 projects, 11 project status history rows, 11 priority history rows, 11 employees, 11 attendance records, 22 attendance work entries and 5 overtime records. No test-only project governance, plans, stages, activities, milestones, tasks, task histories, contributors or dependencies remain.
- SPETD company_admin permission count: 55.
- Post-task checkpoint: 00_Project_Control/Backups/Operational_task_foundation_checkpoint_20261129_210437/, containing backend source archive and verified PostgreSQL custom-format dump.
- All changes remain local and uncommitted. No GitHub push has occurred.

Next implementation: task progress updates, completion reporting and verification. Preserve the distinction between reported completion and independent management verification. After that, implement DM-020 task-specific resource requirements and the DM-019 workforce coordination interface.


## 15.7 Current DM-020 progress and completion status — 29 November 2026

This section supersedes earlier DM-020 status references that listed task progress and completion verification as outstanding.

Implemented and migrated:
- OperationalTaskProgressUpdate is append-only and records update number, reporting authority, optional reporting employee, work completed, remaining work, workforce changes, machinery used, materials consumed, difficulties, revised completion estimate and comments.
- Progress updates are allowed while a task is in progress, blocked or suspended. A revised estimate does not silently change the approved target completion date.
- OperationalTaskCompletionReport is versioned per task and records actual completion time, reporting authority, optional reporting employee, work performed, outstanding items, comments and evidence summary.
- A task may require independent verification. A submitted report moves the task to Completed while awaiting a decision.
- Management may Verify or Return a pending report. Verify moves the task to Verified. Return preserves the report and returns the task to In progress so a new numbered report can be submitted.
- A task not requiring verification may finish in Completed status with a not_required report outcome.
- Completion report decision fields are named decision_by_user_id, decision_at and decision_reason so a returned report is not falsely represented as verified. The task itself records verified_by_user_id only after acceptance.
- Task status history preserves completion, return-for-correction and verification transitions.
- Task dependencies are enforced at transition points: finish-to-start and start-to-start prerequisites are checked before starting; finish-to-finish and start-to-finish prerequisites are checked before completion.
- No dependency automatically moves project dates or cancels dependent tasks.

Current validation:
- Full backend suite: 203 passed in 62.21 seconds.
- Targeted integrated plan/task test after completion-report field naming migration: 1 passed.
- Current Alembic head: ded518f427c5.
- Alembic check reports no new upgrade operations.
- Python compile check and git diff --check passed.
- Read-only post-test counts: 11 projects, 11 project status-history rows, 11 priority-history rows, 11 employees, 11 attendance records, 22 attendance work entries and 5 overtime records. All new project governance, plan, stage, activity, milestone, task, task-history, contributor, dependency, progress-update and completion-report tables have zero test-only rows.
- SPETD company_admin has 56 permissions, including tasks.verify.
- Post-reporting checkpoint: 00_Project_Control/Backups/Operational_task_reporting_checkpoint_20261129_211347/, containing backend source archive and verified PostgreSQL custom-format dump.
- All changes remain local and uncommitted. No GitHub push has occurred.

Remaining DM-020 work:
- Task-specific workforce/competency requirements, machinery requirements and material requirements.
- Recurring task generation.
- Controlled category validation through DM-017.
- Links to formal instructions (DM-010) and evidence attachments (DM-014).
- Schedule impact analysis and resource conflict analysis.

Next implementation: task-specific resource requirement records, beginning with workforce/competency requirements owned by DM-020 and consumed by consolidated workforce planning and allocations in DM-019. Machinery and materials will link to DM-004 and DM-005/DM-006 rather than duplicate their records.


## 15.8 Current DM-020 workforce-requirement implementation — 29 November 2026

This section supersedes earlier statements that task-specific workforce/competency requirements were outstanding.

Implemented:
- Company-controlled competency definitions under DM-018: company-unique code, name, category code, description, applicable activity and active/inactive state.
- Company-controlled operational authorisation definitions under DM-018: company-unique code, name, scope type, description and active/inactive state.
- Task-specific workforce requirements under DM-020, linked to the exact company, project and task.
- Requirement fields include requirement code/version, headcount, optional position, competency definition/level, authorisation definition/level, minimum experience, supervision requirement, required date window, estimated hours per person and notes.
- Requirements are versioned. A task can have only one current version per requirement code. Revision preserves the previous version, superseding authority/time and a mandatory revision reason. Ending a requirement preserves the record and reason.
- Requirements cannot be created/revised/ended on completed, verified or cancelled tasks. Required dates are checked against task dates.
- Company-safe composite foreign keys protect task, position, competency, authorisation and membership references.
- Catalogue create/list/retire routes use company permissions. Task requirement routes use exact project-scoped tasks.read/tasks.manage permissions. Project-team appointments do not implicitly grant permission.
- All create/revise/end actions are audited.
- DM-019 documentation now explicitly consumes and aggregates task-level requirements without duplicating their breakdown.
- DM-018 documentation clarifies that catalogues are not employee evidence, training, qualifications, assessment results or authorisation grants.

Not yet implemented:
- Employee competency evidence, training events, assessments, certificate records, authorisation grants/restrictions and expiry workflows in DM-018.
- DM-019 consolidated demand aggregation, availability analysis, competency matching and actual workforce allocations consuming these requirements.
- Controlled competency categories/levels and authorisation levels via DM-017; initial level fields are currently stored as uppercase codes.
- Task-specific machinery and material requirements linked to DM-004, DM-005 and DM-006.
- Recurring tasks, formal instruction links (DM-010), evidence attachments (DM-014), schedule impact analysis and resource conflict analysis.

Current validation:
- Full backend suite: 204 passed in 85.19 seconds.
- New task workforce requirement integration test: 1 passed, covering catalogue creation, task requirement creation, duplicate rejection, versioned revision with reason, history/current listing, invalid task dates and ending.
- Current Alembic head: 249f9d60b602.
- Alembic check: no new upgrade operations detected.
- Python compile check and git diff check passed.
- Access-control catalogue synchronised. SPETD company_admin has 61 permissions.
- Read-only post-test counts: competency definitions 0, authorisation definitions 0, task workforce requirements 0, task progress updates 0, task completion reports 0, operational tasks 0, plan revisions 0. Existing counts unchanged: 11 projects, 11 employees, 11 attendance records, 22 attendance work entries and 5 overtime records.
- Verified checkpoint: 00_Project_Control/Backups/Task_workforce_requirements_checkpoint_20261129_222005/, containing backend source archive and PostgreSQL custom-format dump. Separate verified database backup: 07_Implementation/Backups/Database/camp_operations_2026-11-29_22-20-04.dump.
- Branch remains main at cd8419c, matching origin/main. All implementation/documentation changes remain local and uncommitted. No GitHub push has occurred.

Next implementation: define the DM-019 workforce planning interface that consumes the current DM-020 requirement versions, then build the first consolidated demand and availability workflow. Do not implement employee matching until DM-018 employee competency evidence and authorisation status have authoritative records. Machinery/material requirements follow through their owning models.

## 15.9 Current DM-019 workforce demand report — 30 November 2026

**Status:** First DM-019 backend slice implemented, documented and fully regression-tested.

Implemented:
- Added read-only endpoint: `GET /api/v1/companies/{company_id}/workforce/demand`.
- Accepts a required planning start/end date and optional project filter. Planning windows are bounded to 367 calendar days.
- Reads only current DM-020 task workforce requirement versions. Superseded versions are excluded.
- Excludes requirements belonging to completed, verified or cancelled tasks and completed, abandoned or inactive projects.
- Uses requirement-specific dates where present and falls back independently to task planned dates where absent.
- Requirements with neither effective date are returned in a separate unscheduled collection, not assigned to the requested planning period.
- Preserves source requirement ID/version, project/task identity and status, project location/site where recorded, position, competency and authorisation definitions, required levels, minimum experience, supervision requirement and estimate fields.
- Provides project-level rollups for dated requirement count, summed task headcount and estimated person-hours, plus separate unscheduled counts.
- Headcount totals are sums of task requirement lines. They are not distinct employee counts, peak concurrent staffing or approved allocations. Estimated person-hours include only requirements with an hours-per-person estimate.
- Added dedicated `workforce_demand.read` permission. The endpoint enforces company-wide or exact-project scope through the existing project-scope authorisation helper. Project-team appointment or task responsibility does not itself grant access.
- No persistent DM-019 planning-cycle, availability or allocation records have been created yet. The report is a read-only projection of authoritative DM-020 records.
- SPETD `company_admin` was granted the new permission and an audit event was recorded. It now has 61 permissions.

Additional defect found and corrected:
- Project lifecycle Team Leader coverage previously compared a UTC calendar date with Solomon Islands date-ranged appointments.
- Coverage checks now convert the effective timestamp to the host's configured local timezone (currently Pacific/Guadalcanal) before comparing calendar dates.
- DM-003 documents this current host-timezone assumption and the future DM-017 company-timezone requirement.

Validation:
- Full backend suite: **205 passed in 75.02 seconds**.
- Targeted workforce demand report test: **1 passed**, covering current-version selection, dated and unscheduled demand, date-source precedence, project filtering and exact-project scope.
- Targeted project-team handover test: **1 passed** after the timezone correction.
- Current Alembic head remains `249f9d60b602`; no migration was required.
- `alembic check`: no new upgrade operations detected.
- Python compile check and `git diff --check` passed.
- Read-only database counts after tests: 11 projects, 11 employees, 11 attendance records, 22 attendance work entries and 5 overtime records. New operational task, task requirement, competency, authorisation, plan, project-team, handover, location, relationship and project-decision test tables all returned to zero rows.
- Pre-implementation checkpoint: `00_Project_Control/Backups/Workforce_demand_preimplementation_20261130_074617/`, containing a backend source archive and verified PostgreSQL custom-format dump.
- Post-implementation checkpoint: `00_Project_Control/Backups/Workforce_demand_checkpoint_20261130_075514/`, containing the validated backend source archive and verified PostgreSQL custom-format dump.
- Separate verified database backups: `07_Implementation/Backups/Database/camp_operations_2026-11-30_07-46-18.dump` and `camp_operations_2026-11-30_07-55-14.dump`.

Git:
- Branch `main`, HEAD `cd8419c`, matching `origin/main`.
- Working tree remains uncommitted; no files staged, committed or pushed.
- Preserve all existing untracked review files, archives and backups.

Next implementation:
- Continue DM-018 with employee operational authorisation grants, explicit scope, effective dates, expiry and append-only suspension/withdrawal/restoration history; qualification verification, experience, training and supervised-work records remain separate follow-on work.
- Do not implement suitability matching until those employee records are authoritative.
- Design workforce availability using authoritative employment, attendance, leave, training and safety restriction sources. Do not assume an employee is available merely because no absence has been recorded.
- Continue DM-019 with explicit availability and planning-period foundations before allocations, transfers and split-day work.

## 15.10 Current DM-018 employee competency assessment implementation — 30 November 2026

**Status:** First employee competency evidence slice implemented, migrated and fully regression-tested.

Implemented:
- Added `EmployeeCompetencyAssessment`, linked to an employee and a company competency definition through company-safe composite foreign keys.
- Assessments are append-only. No update or delete endpoint exists.
- Each new assessment links to the previous assessment for the same employee and competency. This preserves a clear assessment chain.
- Recorded fields include assessment timestamp, method, outcome, optional level code, observed conditions, findings, competency limitations, recommended development, follow-up action, evidence summary, next review date and authenticated assessor.
- Supported assessment methods: direct observation, practical demonstration, supervised operation, completed-work review, technical evaluation, formal examination, external qualification, Team Leader feedback and management assessment.
- Supported outcomes: demonstrated, developing, not demonstrated and inconclusive.
- Assessed level codes are normalised to uppercase but remain unconstrained pending controlled DM-017 reference data.
- New assessments require an active employee and active competency definition. Historical assessments remain readable after employee deactivation or definition retirement.
- List endpoint supports full assessment history or the latest recorded assessment per competency. The latest result is a derived view; previous assessment rows remain unchanged.
- Assessment creation is audited. Assessment records identify the authenticated user who performed the assessment.
- Evidence summary is narrative only. Actual files and photographs will be linked through DM-014 when implemented.
- Assessment outcome does not grant an operational authorisation or establish a verified qualification.
- Added separate company-scope permissions `competency_evidence.read` and `competency_evidence.manage`. These are distinct from the catalogue permissions `competencies.read/manage`.
- Initial employee competency evidence access is company-wide only. Project-scoped access is deferred until it can be aligned with DM-019 workforce allocations.
- SPETD `company_admin` now has 63 permissions, including both new evidence permissions.

Not yet implemented under DM-018:
- Employee practical experience records.
- Training programmes, sessions, participation and supervised-work records.
- Qualification/certificate records, verification and expiry.
- Operational authorisation grants, scope, conditions, restrictions, suspension, withdrawal, restoration and expiry/review workflows.
- DM-014 attachment links.
- Controlled competency categories and levels through DM-017.

Validation:
- Targeted employee competency assessment integration test: **1 passed**, covering assessment creation, previous-assessment chain, complete history, latest-result view, definition filtering, future-date rejection, cross-company definition protection, next-review validation, inactive employee protection, permission separation and audit events.
- Full backend suite: **206 passed in 74.92 seconds**.
- Current Alembic head: `2f049dde186f`.
- `alembic check`: no new upgrade operations detected.
- Python compile check and `git diff --check` passed.
- Read-only post-test counts: 11 projects, 11 employees, 11 attendance records, 22 attendance work entries and 5 overtime records. Employee competency assessments, competency definitions, authorisation definitions, task workforce requirements, operational tasks, plans and project governance test tables all returned to zero rows.
- Pre-implementation source/database checkpoint: `00_Project_Control/Backups/Workforce_demand_checkpoint_20261130_075514/`.
- Post-implementation checkpoint: `00_Project_Control/Backups/Employee_competency_assessments_checkpoint_20261130_080242/`.
- Verified database backup: `07_Implementation/Backups/Database/camp_operations_2026-11-30_08-02-42.dump`.

Git:
- Branch `main`, HEAD `cd8419c`, matching `origin/main`.
- Working tree remains uncommitted. Nothing staged, committed or pushed.
- Preserve all existing untracked review materials, source archives and backups.

Next implementation:
- Continue DM-018 with qualification/certificate verification and expiry, employee experience, training, supervised-work records and DM-014 evidence attachments.
- Keep specific-machine authorisations deferred until DM-004 machinery identity is implemented; do not use an unvalidated generic machine reference.
- Implement site/project-scoped permission evaluation before enabling immediate Team Clerk suspension, and continue DM-019 workforce availability from authoritative sources.
- Do not enable employee suitability matching until both competency evidence and relevant operational authorisation status are authoritative.

## 15.11 Current DM-018 employee operational authorisation implementation — 30 November 2026

**Status:** Initial employee operational authorisation grant and decision-history workflow implemented, migrated and fully regression-tested.

Implemented:
- Added `EmployeeOperationalAuthorisation` and `EmployeeAuthorisationEvent`.
- Grants link an employee to a company authorisation definition through company-safe composite foreign keys.
- Supported initial scopes: activity and equipment type using a scope code; site and project using company-safe foreign keys.
- Scope type is taken from the authorisation definition, not supplied independently by the client.
- Specific-machine authorisations are rejected until DM-004 provides authoritative machine identity. No generic machine UUID/text reference is used.
- Grant fields include authorisation level, effective start, optional expiry, conditions, restrictions, optional supporting competency assessment, grant reason, grantor and grant timestamp.
- Overlapping active or suspended grants for the same employee, definition and exact scope are rejected. A later grant may be issued after the previous grant expires or is withdrawn.
- Grant, suspension, restoration and withdrawal each create append-only event history with event type, event timestamp, effective date, reason and actor. Every action also creates an audit event.
- Stored grant status is active, suspended or withdrawn. Effective status is derived as active, not_yet_effective, expired, suspended or withdrawn. Expiry does not silently rewrite the stored status or history.
- A suspended grant may be restored only if it has not expired. A withdrawn grant cannot be restored; a new grant is required.
- New grants require an active employee and active definition. Site/project scope references must be active and belong to the same company.
- An optional supporting competency assessment must belong to the same employee and company. It supports, but does not automatically approve, the grant.
- Added separate permissions: `authorisation_records.read`, `authorisation_records.grant`, `authorisation_records.suspend`, `authorisation_records.restore` and `authorisation_records.withdraw`.
- Initial endpoints require company-wide permission. Delegated Team Clerk suspension is not yet enabled; site/project-scoped suspension permission evaluation must be implemented before granting that capability to Team Clerks. Restoration remains a separate management permission.
- Activity/equipment-type scope codes and authorisation levels remain uppercase text pending controlled DM-017 reference values.
- No automatic task assignment or suitability matching is enabled by these records.
- SPETD `company_admin` now has 68 permissions, including all eight workforce, competency-evidence and authorisation-record permissions.

Remaining DM-018 work:
- Employee experience records.
- Training programmes, sessions, participation and supervised-work records.
- Qualification/certificate records, verification and expiry.
- Controlled competency/authorisation categories and levels through DM-017.
- DM-014 evidence attachments.
- Specific-machine authorisations after DM-004 machine identity.
- Site/project-scoped delegated Team Clerk suspension authority.
- Assignment validation and matching after all authoritative competency, qualification and authorisation records exist.

Validation:
- Targeted authorisation integration test: **1 passed**, covering activity/site/project scope, grant overlap prevention, status transitions, event history, expiry and future-effective status, specific-machine deferral, supporting-assessment company/employee safety, permission separation and audit events.
- Full backend suite: **207 passed in 113.90 seconds**.
- Current Alembic head: `498b565a682a`.
- `alembic check`: no new upgrade operations detected.
- Python compile check and `git diff --check` passed.
- Read-only post-test counts: 11 projects, 11 employees, 11 attendance records, 22 attendance work entries and 5 overtime records. Employee competency assessments, employee authorisations/events, competency and authorisation definitions, task workforce requirements, operational tasks, plans and project governance test tables all returned to zero rows.
- Pre-implementation source/database checkpoint: `00_Project_Control/Backups/Employee_competency_assessments_checkpoint_20261130_080242/`.
- Post-implementation checkpoint: `00_Project_Control/Backups/Employee_authorisations_checkpoint_20261130_081235/`.
- Verified database backup: `07_Implementation/Backups/Database/camp_operations_2026-11-30_08-12-35.dump`.

Git:
- Branch `main`, HEAD `cd8419c`, matching `origin/main`.
- Working tree remains uncommitted. No files staged, committed or pushed.
- Preserve all existing untracked review material, source archives and backups.

Next implementation:
- Continue DM-018 with employee practical experience, training and supervised-work records. Qualification/certificate records and verification are now implemented; DM-014 attachments and DM-017 controlled categories remain outstanding.
- Implement site/project-scoped permission evaluation before enabling delegated Team Clerk suspension of operational authorisations.
- Do not enable employee suitability matching until competency evidence, required qualifications and operational authorisation status are authoritative.
- Continue DM-019 workforce availability from authoritative employment, attendance, leave, training and safety-restriction sources. Do not infer availability from missing records.



## 15.12 Current DM-018 employee qualification implementation — 30 November 2026

**Status:** Initial employee qualification and certificate register implemented, migrated, documented and fully regression-tested.

Implemented:
- Added EmployeeQualification linked to the existing employee identity using company-safe composite foreign keys.
- Qualification records capture qualification name, uppercase category code, issuing organisation, optional certificate/licence number, issue date, expiry date, jurisdiction, applicable activities, narrative evidence summary, recording user and timestamp.
- New records begin unverified. A reported or uploaded credential is not automatically treated as verified.
- Added append-only verification events with outcomes verified, not_verified and requires_follow_up; methods original_document, issuing_organisation, official_registry, external_database and other; original-document inspection and issuer-check flags; verification source; concerns; event time and authenticated verifier.
- Current verification status is derived from the latest recorded verification decision. Previous decisions remain in history.
- Qualification validity is separate from verification status and is derived as current, expired, not_yet_issued or undated. Expiry does not rewrite the record or automatically suspend an operational authorisation.
- Records may be superseded by a replacement qualification for the same employee or withdrawn with a reason. Superseding records retain a link to the replacement. Both actions create append-only history and audit events. There is no hard delete or restoration workflow.
- Added list, create, verification, supersede, withdraw and event-history endpoints.
- New records require an active employee. The initial API uses company-scope permissions only; project-scoped access is deferred until it can align with DM-019 workforce allocations.
- Added separate permissions: qualification_records.read, qualification_records.manage, qualification_records.verify and qualification_records.withdraw.
- SPETD company_admin has been explicitly synchronised with all four new permissions and now has 72 permissions.
- Actual certificate files are not yet attached; the current evidence summary is narrative. DM-014 attachment integration remains outstanding.
- Qualification categories remain uppercase text pending controlled DM-017 reference data.
- Verification does not itself establish competency or grant operational authorisation. No automatic suitability matching is enabled.

Documentation updated:
- DM-018 section 26.15 records qualification fields, verification, expiry, superseding/withdrawal, evidence and remaining boundaries.
- DM-016 records the separate qualification permission capabilities and current company-wide access boundary.
- This continuity brief and the Progress Log record the implementation and validation.

Validation:
- Targeted qualification integration test: **1 passed**, covering record creation, date validation, unverified state, verified and follow-up decisions, verification history, superseding, withdrawal, expired status, future-verification rejection, audit history and permission separation.
- Full backend suite: **208 passed in 91.20 seconds**.
- Current Alembic head: 5697531fdccc.
- alembic check: no new upgrade operations detected.
- Python compile check and git diff --check passed.
- Read-only post-test counts: employee_qualifications 0, employee_qualification_events 0, employee competency assessments 0, employee operational authorisations/events 0, competency and authorisation definitions 0, task workforce requirements 0, operational tasks 0, operational plan revisions 0. Existing data remains: 11 projects, 11 employees, 11 attendance records, 22 attendance work entries and 5 overtime records.
- SPETD company_admin permission count: 72.
- Pre-implementation checkpoint: 00_Project_Control/Backups/Qualifications_preimplementation_20261130_081520/ (backend source archive and verified PostgreSQL dump).
- Post-implementation checkpoint: 00_Project_Control/Backups/Employee_qualifications_checkpoint_20261130_082129/ (backend source archive and verified PostgreSQL dump).

Git:
- Branch main, HEAD cd8419c, matching origin/main.
- All accumulated documentation and implementation changes remain local and uncommitted. Nothing is staged or pushed.
- Preserve all existing review materials, source archives and backups. Do not use git add . or git add -A.

Next implementation:
- Continue DM-018 with training programmes, sessions, participation and supervised-work records.
- Implement site/project-scoped permission evaluation before enabling delegated Team Clerk suspension of operational authorisations.
- Implement DM-014 evidence attachment links and DM-017 controlled qualification/competency/authorisation reference values.
- Do not enable employee suitability matching until the relevant competency, qualification and authorisation records are authoritative.
- Continue DM-019 availability only from authoritative employment, approved attendance/leave, training and safety-restriction sources. Never infer availability merely because no absence is recorded.



## 15.13 Current DM-018 employee practical experience implementation — 30 November 2026

**Status:** Initial employee practical and professional experience register with append-only review and withdrawal history implemented, migrated, documented and fully regression-tested.

Implemented:
- Added EmployeeExperienceRecord and EmployeeExperienceEvent, linked to existing employee identity through company-safe composite foreign keys.
- Experience records capture skill/activity, equipment type or professional area, employer/organisation, approximate start/end dates, current-experience flag, duration in months where known, operating conditions, work performed, evidence summary, recording user and timestamp.
- Each record identifies its evidence basis as self_reported, reference_supported, company_observed or external_documented. The evidence basis is explicit and is not treated as proof of competence.
- New records begin unreviewed. Append-only review events record corroborated, not_corroborated, disputed or requires_follow_up outcomes, review method, source where required, findings, review time and authenticated reviewer.
- Current review status is derived from the latest review event. Earlier reviews remain in history.
- Experience records are immutable after creation. An inaccurate entry may be withdrawn with a reason, actor and timestamp; the original remains available. Withdrawn records cannot receive further reviews.
- Added endpoints for list/create, review, withdrawal and event-history retrieval.
- Added separate company-scope permissions experience_records.read, experience_records.manage, experience_records.review and experience_records.withdraw. Project-scoped access is deferred until it can align with DM-019 workforce allocations.
- SPETD company_admin has been explicitly synchronised with all four permissions and now has 76 permissions.
- Experience claims and review outcomes do not create competency assessments, qualifications, authorisations or workforce allocations. No automatic suitability matching is enabled.

Documentation updated:
- DM-018 section 26.16 documents experience fields, evidence basis, review history, withdrawal and remaining boundaries.
- DM-016 documents the separate experience permission model and company-wide access boundary.
- This continuity brief and Progress Log record implementation, validation, backups and next steps.

Validation:
- Targeted experience integration test: **1 passed**, covering evidence-basis distinctions, date/current-record validation, corroboration and dispute history, source requirements, withdrawal, permission separation and audit events.
- Full backend suite: **209 passed in 83.03 seconds**.
- Current Alembic head: 8dea156057d4.
- alembic check: no new upgrade operations detected.
- Python compile check and git diff --check passed.
- Read-only post-test counts: employee_experience_records 0, employee_experience_events 0, employee_qualifications 0, employee_qualification_events 0, employee competency assessments 0, employee operational authorisations/events 0, competency and authorisation definitions 0, task workforce requirements 0, operational tasks 0, operational plan revisions 0. Existing data remains: 11 projects, 11 employees, 11 attendance records, 22 attendance work entries and 5 overtime records.
- SPETD company_admin permission count: 76.
- Pre-implementation checkpoint: 00_Project_Control/Backups/Employee_experience_preimplementation_20261130_082305/ (backend source archive and verified PostgreSQL dump).
- Post-implementation checkpoint: 00_Project_Control/Backups/Employee_experience_checkpoint_20261130_082650/ (backend source archive and verified PostgreSQL dump).

Git:
- Branch main, HEAD cd8419c, matching origin/main.
- All accumulated documentation and implementation changes remain local and uncommitted. Nothing is staged or pushed.
- Preserve all existing review materials, source archives and backups. Do not use git add . or git add -A.

Next implementation:
- Continue DM-018 with training programmes, sessions, participation and supervised-work records.
- Implement site/project-scoped permission evaluation before delegated Team Clerk authorisation suspension.
- Implement DM-014 evidence attachment links and DM-017 controlled qualification/competency/authorisation reference values.
- Do not enable suitability matching until relevant competency, qualification and authorisation evidence is authoritative.
- Continue DM-019 availability from authoritative employment, approved attendance/leave, training and safety-restriction sources. Never infer availability from missing records.



## 15.14 Current DM-018 training and supervised practical-work implementation — 30 November 2026

**Status:** Initial training programme/session/participation/attendance and supervised practical-work register implemented, migrated, documented and fully regression-tested.

Implemented:
- Added company-scoped TrainingProgram records with company-unique programme code, name, description, category, optional competency definition, provider type/name, location, planned date range, initial status, responsible employee and creator.
- Added TrainingSession records linked to one programme. Sessions record timezone-aware start/end, duration, subject, location, trainer, practical activities and notes. Exactly one trainer source is required: an active company employee or a named external trainer. Session dates must fit the programme's planned date range where specified.
- Added TrainingParticipation records linking one employee to one programme, with unique employee/programme enrolment, enrolment date, participation status, outcome, comments and optional practical competency assessment for the same employee.
- Added TrainingSessionAttendance records separately from programme participation. Attendance is recorded per session and participant as attended, partially attended or absent. Composite foreign keys ensure the session and participation belong to the same programme; duplicate attendance is rejected. Attendance can only be recorded after the session ends.
- Added SupervisedWorkRecord for actual practical work, including trainee, supervisor, activity, optional project/site/task/programme/participation/competency links, time period, duration, work performed, observations, issues, outcome and follow-up.
- The trainee and supervisor must be different active employees. The nominated supervisor must hold an active company authorisation effective for the recorded work period and scoped to the recorded activity, site or project. Equipment-type supervision is deferred until DM-004 supplies authoritative equipment classification. Direct supervision is a mandatory explicit confirmation.
- Task references must belong to the selected project/company. Programme participation references must belong to the trainee and selected programme. Database constraints also enforce programme/participation pairing and task/project pairing.
- Added separate `training_records.read` and `training_records.manage` permissions. Read and manage permissions are independently enforced. SPETD `company_admin` was synchronised with both new permissions and now has 78 permissions. The addition was recorded in a system audit event.
- All create/attendance/supervised-work actions create audit events. No automatic competency assessment or independent authorisation is created by attendance or supervised hours.

Documentation updated:
- DM-018 section 26.17 describes training and supervised-work ownership and the implementation boundary.
- DM-016 documents separate training read/manage permissions.
- DM-019 clarifies that training sessions and supervised periods may inform future time-bound availability, but enrolment is not attendance and supervised hours are not independent competence/authorisation.
- Progress Log updated.

Migration and validation:
- Migration `95f9dfeaf5c1_add_training_and_supervised_work_records.py` applied.
- Migration `fc995a310aa4_harden_training_record_integrity.py` applied with provider, participation-outcome and relationship-pair database checks.
- Current Alembic head: `fc995a310aa4`.
- `alembic check`: no new upgrade operations detected.
- Python compile check and `git diff --check` passed.
- Full backend suite: **210 passed in 77.89 seconds** after final test additions.
- Targeted training integration test passed, covering programme/session creation, employee participation, attendance, duplicate attendance rejection, authorised direct supervision, supervisor identity validation, list endpoints and read/manage permission separation.
- Read-only check: SPETD has 78 company_admin permissions; SPETD itself currently has 0 projects and 0 employee records, consistent with the initial manual-entry/no-historical-migration decision. All five new training tables contain 0 SPETD records after test cleanup.
- Existing global project/employee counts belong to multiple `TST-*` test companies, not SPETD. These older test-company records were left untouched; do not delete them without a separate review.
- Pre-implementation checkpoint: `00_Project_Control/Backups/Training_preimplementation_20261130_084356/`.
- Final post-implementation checkpoint: `00_Project_Control/Backups/Training_final_checkpoint_20261130_085547/`, containing Backend_source.tar.gz and verified PostgreSQL custom-format dump `camp_operations_2026-11-30_08-55-46.dump`.

Git:
- Branch `main`, HEAD `cd8419c`, matching `origin/main`.
- All accumulated implementation/documentation changes remain local and uncommitted. Nothing staged or pushed.
- Preserve all existing review material, source archives and backups.

Known limitations / next implementation:
- Training programme and participation lifecycle transition endpoints with append-only status history are not yet implemented; current status is set at record creation.
- DM-014 evidence attachment links and DM-015 notifications remain outstanding.
- DM-017 controlled training categories, competency levels and authorisation levels remain outstanding; current codes are text.
- Equipment-type supervised authorisation checks await authoritative DM-004 equipment classification.
- Site/project-scoped access for delegated Team Clerk authorisation suspension remains outstanding.
- Continue DM-019 with explicit availability foundations from authoritative employment, attendance/leave, training and safety-restriction sources. Do not infer availability from missing records or enable suitability matching prematurely.

**Next action:** Implement training programme and participation lifecycle transitions with append-only event history, then continue DM-017 controlled reference values and DM-014 evidence integration before using training data in DM-019 availability planning.




## 15.15 Current DM-018 training lifecycle and outcome history — 30 November 2026

**Status:** Controlled training programme and participant lifecycle transitions with append-only event history implemented, migrated and fully regression-tested.

Implemented:
- Added TrainingProgramEvent and TrainingParticipationEvent append-only event records, each linked to the relevant company/programme or participation and authenticated actor.
- Programme transitions are controlled: draft to planned/cancelled; planned to in-progress/cancelled; in-progress to completed/cancelled. Completed and cancelled programmes cannot be reopened through the API.
- Programme completion requires at least one recorded session, all sessions to have ended, and every participant to have a final outcome or withdrawal. A programme cannot be completed while a session is scheduled/in progress or any participant remains enrolled.
- Participant transitions are controlled from enrolled to completed, unsuccessful or withdrawn. Each transition requires a reason. Completed and unsuccessful outcomes require an outcome description. Completed participation requires attendance at an attended/partially attended session; unsuccessful participation requires an attendance record.
- Finalised participation cannot be reopened through the API. Programme and participant histories have dedicated read endpoints.
- Every lifecycle transition is audited. The underlying current status is updated in the same transaction as the append-only event and audit event.
- New participation creation no longer permits withdrawn status; withdrawal is a controlled transition with a reason.

Documentation updated:
- DM-018 section 26.17 now documents lifecycle transitions, completion gates and event history.
- This Continuity Brief and the Progress Log record the new lifecycle foundation.

Migration and validation:
- Migration `8458303c0a8a_add_training_lifecycle_history.py` applied.
- Current Alembic head: `8458303c0a8a`.
- `alembic check`: no new upgrade operations detected.
- Python compile check and `git diff --check` passed.
- Full backend suite: **210 passed in 82.95 seconds**.
- Targeted training integration test passed, including blocked premature programme completion, valid participant completion, programme completion after all participants are finalised, terminal-state reopening rejection, event-history retrieval and permission separation.
- Existing SPETD company_admin permissions remain 78. No employee/project/attendance/payroll records were changed by this lifecycle slice.

Git:
- Branch `main`, HEAD `cd8419c`, matching `origin/main`.
- All implementation/documentation changes remain local and uncommitted. Nothing staged or pushed.

Next implementation:
- DM-017 controlled training categories, competency levels, qualification categories and authorisation levels.
- DM-014 evidence attachment links for certificates, assessments, experience and supervised practical work.
- Equipment-type supervised authorisation after DM-004 provides authoritative equipment classification.
- Site/project-scoped delegated Team Clerk authorisation suspension.
- After the evidence and reference foundations, continue DM-019 availability using explicit employment, attendance/leave, training and safety-restriction sources. Do not infer availability from missing records or enable suitability matching prematurely.

**Next action:** Implement DM-017 controlled competency, qualification, training and authorisation reference values, preserving historical values when definitions are retired or changed. Then integrate DM-014 evidence links.


**END OF CONTINUITY BRIEF**

---

# 16. WEB CLIENT IMPLEMENTATION UPDATE — 30 NOVEMBER 2026

This section supersedes the earlier statement that all client directories remain empty. The first web-client foundation now exists and has been built successfully.

## Location and stack

- Web client: `07_Implementation/Web_Client`
- React 19 + TypeScript + Vite 8.
- `lucide-react` icon library.
- Vite development server binds only to `127.0.0.1:5173`.
- Backend API proxy: `/api` to `http://127.0.0.1:8000`.
- Backend remains FastAPI and binds only to `127.0.0.1:8000`.
- PostgreSQL development database remains on local socket `/mnt/DATA/CampOpsDev/socket`, port `5433`.

## Initial interface delivered

- Branded CampOps sign-in screen using the existing username/email + password authentication endpoint.
- Responsive desktop/mobile navigation shell using the established dark-green, black, white and muted-red design direction.
- Company overview dashboard showing project, employee and site records from the backend after authentication.
- Project register with status filters and project summary counts.
- Initial navigation placeholders for People & Teams, Work Planning, Machinery, Inventory, Transport, Training, Reports and Administration. These placeholders are not complete operational modules.
- Refresh and sign-out controls.
- Session token is held in browser `sessionStorage` and sent as a Bearer token.
- Empty states are data-driven; no operational metrics are fabricated.

## Verified API integration points

The frontend uses these existing backend routes:
- `POST /api/v1/auth/login` with `{identifier, password}`.
- `GET /api/v1/auth/me`.
- `POST /api/v1/auth/logout`.
- `GET /api/v1/companies`.
- `GET /api/v1/companies/{company_id}/projects`.
- `GET /api/v1/companies/{company_id}/sites`.
- `GET /api/v1/employees?company_id={company_id}&limit=200`.

Route definitions and response schemas were checked in backend source. Unauthenticated `/api/v1/auth/me` correctly returns HTTP 401 through the Vite proxy. Do not enable public API documentation merely to support this client; the backend intentionally disables `/docs` and `/openapi.json` by default.

## Startup

Use:

`07_Implementation/Web_Client/start-dev.sh`

Then open:

`http://127.0.0.1:5173/`

The launcher checks PostgreSQL, starts FastAPI if needed, verifies database health, and starts Vite if needed. Logs are written to `/tmp/campops-backend.log` and `/tmp/campops-frontend.log`. Both services bind to loopback only.

## Validation and limitations

- `npm install lucide-react`: successful.
- `npm run build`: successful; TypeScript project build and Vite production build both pass (2,182 modules transformed).
- Frontend HTTP response: 200.
- Backend `/health`: healthy.
- Backend `/health/database`: healthy, database connected.
- Vite `/api` proxy reaches FastAPI and receives the expected unauthenticated 401.
- Firefox headless rendered the sign-in screen to a 1440×1000 screenshot.
- `npm run lint` could not be used: the installed native oxlint executable terminated with a bus error (exit 135). This did not affect TypeScript compilation or production build.
- Login with the user's actual credentials and authenticated dashboard data have not yet been manually verified in a browser. Do not claim that authentication has been user-tested until that happens.
- No backend source, database records, schema or migrations were changed for this frontend slice.
- No files were staged, committed or pushed.

## Immediate next action

Have the user open the local URL and sign in. Fix any real API/response or visual issues revealed by that first authenticated session. Then implement the first fully connected operational module, prioritising the actual operational workflow rather than adding decorative placeholder pages. Keep the initial web client as a practical web-first step; do not silently cancel the longer-term Android and Linux/macOS client requirements or treat Flutter as formally rejected.


# 17. DATABASE COMPLETION AUDIT AND DM-017 REFERENCE DATA FOUNDATION — 30 NOVEMBER 2026

## Current verified database state

- Database completion control document: `07_Implementation/Database_Completion_Audit.md`.
- Current Alembic revision: `76351f709538`.
- Public PostgreSQL tables: 69.
- Full backend regression suite after the DM-017 reference-data slice: **213 passed in 80.49 seconds**.
- Alembic model/schema check: no new upgrade operations detected.
- Python compile check: passed.
- Tracked-file `git diff --check`: passed.
- SPETD company administrator has 80 permissions, including `reference_data.read` and `reference_data.manage`.
- Test-created reference categories, items and versions were cleaned up; the three new tables contain zero test records.

## DM-017 first implementation slice

Implemented and migrated:
- Company-scoped reference categories with owning module, custom-value policy, hierarchy flag and active state.
- Stable reference-item identities and company/category-scoped unique codes.
- Append-only effective-dated versions with display name, description, parent, active state, reason, actor and timestamp.
- As-of-date lookup, preserving current values until future versions become effective.
- Same-company/same-category parent constraints, cycle prevention and protection against retiring a parent with active children.
- Read/manage permissions and audit events.

Migration: `76351f709538_add_versioned_company_reference_data.py`.
Source: `app/models/reference_data.py`, `app/api/reference_data.py`, `app/schemas/reference_data.py`.
Documentation addenda: DM-017 and DM-016.

Deliberate limits: this is a partial DM-017 foundation, not a generic configuration or executable business-rule engine. Global/system categories, scoped overrides, configuration approval, user preferences and offline configuration distribution remain outstanding. Stable module lifecycle states and existing domain entities are not duplicated as generic reference data.

Pre-implementation checkpoint: `00_Project_Control/Backups/DM017_reference_data_preimplementation_20261130_100757/`, containing a backend source archive and verified PostgreSQL custom-format database dump.
Post-implementation checkpoint: `00_Project_Control/Backups/DM017_reference_data_checkpoint_20261130_102433/`, containing the validated backend source archive and verified PostgreSQL custom-format dump. SHA-256 checksums are recorded in `SHA256SUMS.txt`.

## Database completion strategy

The 25 data models are not all implemented. Machinery, inventory, purchasing, kitchen, safety, facilities, documents, communications, notifications, transport, accommodation and other domains still require their authoritative database/backend foundations. The current status and recommended sequence are maintained in `Database_Completion_Audit.md`.

The next shared foundation is DM-014 document identity/version/attachment management and a review of durable outbound synchronisation/change-journal requirements. Do not claim the existing inbound sync batch endpoint is a complete offline multi-master engine.

## Client platform decision update

The user confirmed Windows as an official desktop target. Linux, macOS and Windows desktop applications plus Android are required. Flutter is the current accepted cross-platform framework direction, subject to validation. The existing web client remains a secondary access option; it is not the preferred primary GM interface.

## Git state

- Branch `main`, last committed revision `cd8419c`.
- All current implementation and documentation changes remain local and uncommitted.
- Nothing staged, committed or pushed.
- Preserve all existing backups, review material, archives and untracked files.

**Next action:** Verify the post-implementation checkpoint, then begin DM-014 document/attachment foundations after reviewing the full DM-014 storage, retention, integrity and offline requirements. Continue the database audit in the documented sequence.


# 18. DM-014 DOCUMENT METADATA AND STORAGE-REFERENCE FOUNDATION — 30 NOVEMBER 2026

## Current verified database state

- Current Alembic revision: `a83aecee47f9`.
- Public PostgreSQL tables: 74.
- Full backend regression suite: **215 passed in 99.58 seconds**.
- Alembic model/schema check: no new upgrade operations detected.
- Python compile check: passed.
- Tracked-file `git diff --check`: passed.
- The five new document tables contain zero rows after test cleanup.

## DM-014 first database slice

Added five company-scoped tables:
- `documents`: stable logical document identity, title, description, category link, confidentiality, lifecycle status and capture provenance.
- `document_versions`: original filename, MIME type, large-file byte size, SHA-256, upload state, version number, actor and change reason.
- `document_storage_locations`: logical storage provider/location metadata; physical root paths remain outside the database.
- `document_storage_copies`: primary, replica, backup and device-cache references with replication and integrity status.
- `document_attachments`: version-aware, soft-detachable links to operational records.

Migration: `a83aecee47f9_add_document_and_attachment_metadata_.py`.
Model: `app/models/documents.py`.

Integrity controls include company-safe foreign keys, same-document version links, unique primary storage location/copy rules, required checksum/size/MIME for stored files, relative storage keys with traversal protection, and active attachment deduplication.

Pre-implementation checkpoint: `00_Project_Control/Backups/DM014_document_metadata_preimplementation_20261130_102836/`.
Post-implementation checkpoint: `00_Project_Control/Backups/DM014_document_metadata_checkpoint_20261130_103556/`.
Both contain backend source archives, PostgreSQL custom-format dumps verified with `pg_restore -l`, and SHA-256 manifests.

## DM-014 limitations still open

- No physical storage provider, upload/download service or document metadata API is active yet.
- No storage location is seeded for SPETD because the development storage root and backup/replication policy are not yet configured.
- `DocumentAttachment` uses a polymorphic target type/ID. The future service must validate target type, target existence, company ownership and target permissions; no attachment API is exposed yet.
- Confidentiality levels exist in the schema, but read/download authorization and sensitive-document access auditing are not implemented. Restricted clinical records must not be exposed until the access policy is implemented.
- Retention rules, legal holds, archival/disposal, document collections, document-to-document relationships, derived representations, OCR, transcription, full-text search and offline transfer remain outstanding.
- Pending upload must never be presented as a safely stored document. A storage service must verify file persistence and checksum before marking a version stored/verified.

The DM-014 logical document remains a working draft. The current schema is a foundation only, not a complete document-management service.

**Next action:** Review the existing synchronisation design and current inbound sync implementation, then specify the durable outbound change journal, revision/acknowledgement and conflict foundations before implementing file transfer. This is required to avoid designing document upload independently from offline operation.


# 19. DURABLE SYNCHRONISATION OUTBOX AND DEVICE CURSORS — 30 NOVEMBER 2026

## Current verified database state

- Current Alembic revision: `5fc228ac1ff8`.
- Public PostgreSQL tables: 78.
- Full backend regression suite: **220 passed in 82.50 seconds**.
- Alembic model/schema check: no new upgrade operations detected.
- Python compile check: passed.
- Tracked-file `git diff --check`: passed.
- Test-created sync sequence, entity revision, outbox event and conflict records were cleaned up; all four tables contain zero rows.

## Implemented server-side sync foundation

- `sync_company_sequences`: monotonic company-wide revision counter.
- `sync_entity_revisions`: per-company/per-entity revision counter.
- `sync_outbox_events`: durable ordered change journal with create/update/delete operations and tombstones.
- `sync_conflicts`: preserved incoming conflicts with base/server revisions and resolution provenance.
- `sync_devices`: `last_delivered_revision` and `last_acknowledged_revision` cursors with monotonicity constraint.
- `sync_changes.base_revision` now uses 64-bit integer.
- Service `app/services/sync_outbox.py` allocates company/entity revisions under row locks and appends events inside the caller's transaction. It does not commit.
- Inbound change acceptance can be idempotently linked to one outbox event; accepted changes record their processing timestamp.
- GM desktop devices can pull bounded pages and acknowledge only revisions actually delivered. Repeated pulls return unacknowledged changes; explicit continuation cursors support pagination.
- Android devices are deliberately denied company-wide outbox delivery until scoped data filtering is implemented.

Migrations:
- `c713de4478a8_add_durable_sync_outbox_revisions_and_.py`
- `5fc228ac1ff8_expand_inbound_sync_base_revision_to_.py`

Pre-implementation checkpoint: `00_Project_Control/Backups/Sync_outbox_preimplementation_20261130_103926/`.
Post-implementation checkpoint: `00_Project_Control/Backups/Sync_outbox_checkpoint_20261130_105031/`.
Both contain backend source archives, PostgreSQL custom-format dumps verified with `pg_restore -l`, and SHA-256 manifests.

## Critical limitations

- Existing business write endpoints are not yet all integrated with the outbox. No complete company change feed exists until every in-scope mutation writes its event in the same transaction.
- The inbound processor is not yet connected to record-specific validation and authoritative mutation workflows.
- Conflict resolution and two-General-Manager authority/decision rules are not implemented.
- Android scope/subscription filtering is not implemented; Android pull is blocked by design.
- Client-side local databases, local journals, replay/retry, reconciliation and crash recovery are not implemented.
- Complete GM database replicas, initial snapshot/bootstrap, snapshot watermarks and resynchronisation are not implemented.
- Tombstone retention/pruning, event retention, schema migration and safe replay windows remain open.
- Offline authentication, permission expiry, device revocation while disconnected, authority failover and split-brain prevention remain open.
- File transfer, resumable media transfer, monitoring and field acceptance remain open.
- Outbox producers must whitelist fields and never include credentials, restricted clinical data or binary content. The 256 KB JSON payload limit is not a substitute for field-level redaction.

The implementation is a durable server-side outbox and GM cursor foundation, not a complete offline synchronisation engine.

**Next action:** Integrate outbox events into current business write paths and develop conflict-resolution/authority rules. Keep Android pull blocked until data-scope filtering is implemented. Complete document storage transfer only after this sync design is integrated.


# 20. DM-004 MACHINERY REGISTER AND OPERATIONAL HISTORY FOUNDATION — 30 NOVEMBER 2026

## Current verified database state

- Current Alembic revision: `b93c5698c056`.
- Public PostgreSQL tables: 98.
- Full backend regression suite: **224 passed in 129.66 seconds**.
- Alembic model/schema check: no new upgrade operations detected.
- Python compile check: passed.
- Tracked-file `git diff --check`: passed.
- Focused maintenance/inspection/repair tests: **2 passed**.
- All 20 machinery tables contain zero rows after test cleanup.

## Implemented machinery foundation

- `machinery_categories` and `machinery_types`: company-controlled categories/types, meter type and operator/pre-start requirements.
- `machinery_type_authorisation_requirements`: link from machine type to existing authorisation definitions and minimum level.
- `machinery_assets`: permanent asset code, type, manufacturer/model, serial/registration, key dates and lifecycle status.
- `machinery_lifecycle_events`: append-only lifecycle history.
- `machinery_ownership_periods`: date-ranged ownership/supply history.
- `machinery_location_events`: append-only physical location history using `ProjectLocation`.
- `machinery_operational_status_events`: readiness/availability history.
- `machinery_project_assignments`: date/time-ranged project allocation.
- `machinery_operator_assignments`: employee appointments with employee-specific authorisation and supervisor-authorisation links.
- `machinery_meter_readings`: hour-meter/odometer/other observations with source and unit.
- `machinery_maintenance_plans`: type- or asset-scoped preventive/service interval definitions.
- `machinery_maintenance_events`: scheduled/due/overdue/in-progress/completed/deferred/cancelled maintenance occurrences with date/meter triggers, performer and completion/deferral evidence.
- `machinery_inspections`: dated asset inspection and condition/outcome records.
- `machinery_breakdowns`: original operator/field breakdown reports, preserving the report independently of later diagnosis.
- `machinery_defects`: persistent defects linked optionally to originating inspection and/or breakdown.
- `machinery_repairs`: repair work packages with priority, diagnosis, progress, testing and technical readiness/return-to-service evidence.
- `machinery_repair_defects`: many-to-many relationship between repair work and defects.
- `machinery_repair_assignments`: date-ranged mechanic assignments without an assumed workshop supervisor.
- `machinery_repair_progress_events`: employee-attributed repair progress, diagnosis, work, test and readiness history.

Integrity controls include company-safe foreign keys, unique asset codes and identifiers, one current ownership period/project assignment per asset, one active machinery assignment per employee, supervisor/authorisation identity matching, location/project company checks, meter type/unit/value checks, exclusive maintenance-plan scope and required event evidence. Inspection/breakdown/defect/repair relationships are constrained to the same physical machine. Critical safety-related defects require an operational restriction. Repair return-to-service requires a named mechanic, timestamp and explicit readiness decision; restricted readiness requires written restrictions.

Migrations:
- `c79c923fe0ec_add_machinery_asset_register_and_.py`
- `638bb4a57d4d_add_machinery_lifecycle_history.py`
- `47edcc2309de_add_machinery_maintenance_plans_and_.py`
- `b93c5698c056_add_machinery_inspection_defect_.py`

Machinery register pre-implementation checkpoint: `00_Project_Control/Backups/DM004_machinery_core_preimplementation_20261130_105447/`.
Machinery register post-implementation checkpoint: `00_Project_Control/Backups/DM004_machinery_core_checkpoint_20261130_110532/`.
Maintenance-plan pre-implementation checkpoint: `00_Project_Control/Backups/DM004_maintenance_plan_preimplementation_20261130_110655/`.
Inspection/repair pre-implementation checkpoint: `00_Project_Control/Backups/DM004_maintenance_plan_checkpoint_20261130_150338/`.
Inspection/repair post-implementation checkpoint: `00_Project_Control/Backups/DM004_inspection_repair_checkpoint_20261130_151037/`.
These checkpoints contain backend source archives, PostgreSQL custom-format dumps verified with `pg_restore -l`, and SHA-256 manifests.

## Machinery work still outstanding

- Due-date/meter calculation and automatic generation of maintenance events from plans.
- Maintenance plan versioning/approval and maintenance performer eligibility checks.
- Inspection templates by machine category and inspection workflow/API.
- Breakdown reporting API, notifications and project impact communication.
- Repair state-transition and mechanic allocation services; workshop labour/time capture and repair verification.
- Post-clearance readiness workflow and automatic operational-status event after the required technical checks.
- Parts consumption linked to inventory/warehouse.
- Fuel issue and consumption integration with the diesel inventory model.
- Contractor/provider master and procurement integration.
- Operator eligibility service validating authorisation scope, status, expiry, level and current safety restrictions.
- Meter monotonicity/correction service and telematics ingestion.
- Machinery APIs, UI and outbox event integration.

The core register is a partial DM-004 implementation. It is not yet a usable machinery/workshop application.

**Next action:** Complete post-clearance readiness events and remaining DM-004 due automation/inspection/repair APIs, then connect repair parts/diesel to DM-005 inventory. Keep the safety interlocks in force throughout.


# 21. DM-008 HAZARD, STOP-WORK AND OPERATIONAL RESTRICTION FOUNDATION — 30 NOVEMBER 2026

## Current verified database state

- Current Alembic revision: `cbed6e001115`.
- Public PostgreSQL tables: 103.
- Full backend regression suite: **225 passed in 114.00 seconds**.
- Focused safety restriction/interlock test: **1 passed**.
- Alembic model/schema check: no new upgrade operations detected.
- Python compile check: passed.
- `git diff --check` passed.
- All five safety tables and all machinery tables contain zero rows after test cleanup.

## Implemented safety structures

- `safety_hazards`: permanent hazard report, reporter, optional machine/project/location, category, severity, status, immediate action and resolution evidence.
- `safety_stop_work_actions`: stop-work decision, actor/time/scope/reason/protective measures and controlled restart evidence; management approval can be required.
- `safety_stop_work_targets`: typed target rows for employee, machine, project, location or department.
- `safety_operational_restrictions`: durable restriction, source hazard/stop-work action, type/severity/reason/scope/controls, review/expiry, imposing employee, management approval and clearance evidence.
- `safety_restriction_targets`: typed restriction targets for employee, machine, project, location or department.

Hazard category is a configurable text code rather than a hard-coded database enum. Future APIs must validate it against the company's controlled safety reference values.

## Database-enforced safety controls

- Stop-work resumption requires a named employee, time and written explanation; management approval is required when flagged.
- Restriction clearance requires a company member/GM, timestamp and written clearance; additional management approval is required when flagged.
- Target rows must contain exactly one typed target and cannot duplicate the same target under the same action/restriction.
- Inserting a machine-target restriction automatically creates a linked `restricted` machine operational-status event.
- PostgreSQL triggers block active/review-pending machine restrictions from being bypassed by new operator assignment, project allocation, machine available/assigned status or repair return-to-service.
- Employee restrictions can be scoped to a machinery type code; an unscoped employee restriction blocks machinery operator assignment.
- Clearing a restriction does not automatically mark a machine ready. A separate post-clearance readiness decision remains required.

Migrations:
- `b2769a668879_add_safety_hazards_stop_work_and_.py`
- `cbed6e001115_make_safety_hazard_categories_.py`

Pre-implementation checkpoint: `00_Project_Control/Backups/DM008_safety_restrictions_preimplementation_20261130_151142/`.
Post-implementation checkpoint: `00_Project_Control/Backups/DM008_safety_restrictions_checkpoint_20261130_151949/`.

## Outstanding DM-008 work

- Role-authorised hazard/stop-work/restriction APIs and permission catalogue.
- Incident/injury records, investigation and corrective-action workflows.
- Employee operational authorisation suspension/restoration integration with DM-018.
- Restriction expiry/review workflows, notifications and GM dashboards.
- Emergency response, medical evacuation, contractor/visitor safety and confidential clinical domain.
- Broader target relationships for activity/team/facility and offline sync integration.

No operational hazard, stop-work or restriction data was entered. Test records were cleaned up.

**Next action:** Complete the remaining DM-008 incident, investigation, corrective-action and authorisation-restriction foundations before exposing safety controls in the UI. Then continue DM-005 inventory/warehouse with explicit links from machinery repairs and diesel consumption.


# 22. DM-005 INVENTORY IDENTITY, LOCATIONS, LEDGER AND PHYSICAL COUNTS — 30 NOVEMBER 2026

## Current verified database state

- Current Alembic revision: `7ef238a53297`.
- Public PostgreSQL tables: 117.
- Full backend regression suite: **229 passed in 107.11 seconds**.
- Focused inventory database and API tests: **4 passed**.
- Alembic model/schema check: no new upgrade operations detected.
- Python compile check: passed.
- `git diff --check` passed.
- All 14 inventory tables contain zero rows after test cleanup.

## Implemented inventory structures

- `inventory_items`: one company-wide item identity with configurable category, stock method, base unit, manufacturer/part number/barcode and optional package/container details.
- `inventory_locations`: warehouse/workshop/storage hierarchy with site/project context.
- `inventory_stock_transactions`: draft/posted/voided movement documents.
- `inventory_stock_transaction_lines`: item movements with unit, condition, from/to locations and optional full/empty container states.
- `inventory_stock_counts`: physical count sessions with review and adjustment posting evidence.
- `inventory_stock_count_lines`: system-vs-physical quantity snapshots.
- `inventory_goods_receipts` / `inventory_goods_receipt_lines`: delivery records with accepted/rejected quantities and a linked posted receipt transaction.
- `inventory_stock_requests` / `inventory_stock_request_lines`: submitted/approved/partially-approved internal stock requests, with requested and approved quantities.
- `inventory_reorder_thresholds`: per-item, per-location minimum quantity, including full/empty container states.
- `inventory_stock_reservations`: approved request quantities committed to a specific item/location/project.
- `inventory_stock_balances`: derived PostgreSQL view of posted ledger movements by item/location/condition/container state.
- `inventory_stock_availability`: on-hand, reserved, available and per-location below-minimum quantities.
- `inventory_stock_request_fulfilment`: approved/issued/outstanding request quantities derived from posted issue movements.
- `inventory_stock_reservation_fulfilment`: reserved/issued/outstanding quantities derived from posted issue movements.
- `inventory_reorder_alerts`: persistent open/acknowledged/resolved alert cycles for low-availability thresholds.
- `inventory_reorder_alert_events`: append-only alert lifecycle history for opening, acknowledgement, reconfirmation and resolution.

## Initial authenticated inventory API

Router: `app/api/inventory.py`, schemas: `app/schemas/inventory.py`, registered in `app/main.py`.

- Item catalogue: list/create.
- Physical locations: list/create.
- Stock availability: filter by item/location/below-minimum; returns on-hand, reserved, available and threshold data.
- Reorder thresholds: create.
- Reorder alerts: list, read append-only event history and acknowledge.
- Goods receipts: list/create draft and post accepted quantities into a linked stock transaction. Entirely rejected deliveries are recorded as rejected without posting stock.
- Stock requests: list/create, submit and decide approved/partially-approved/rejected with explicit line quantities.
- Endpoint-specific granular permissions now protect item/location catalogues, stock visibility, thresholds, alerts, goods receiving and stock request read/create/submit/approve actions. Legacy broad inventory permissions remain catalogued but are not accepted by current endpoints.
- API write actions record audit events; database triggers remain the final authority for stock and workflow invariants.
- End-to-end API tests cover authentication, company isolation, item/location creation, availability, threshold alerts/acknowledgement, goods receipt posting and stock request approval.

## Database-enforced stock controls

- Company-safe foreign keys and per-company item/location/transaction identity.
- Posted movements and lines are immutable. Corrections must be new adjustment movements.
- Unit must match the item's base unit; stock method, base unit and container capacity cannot change after posted movements exist.
- Posting is rejected if the resulting balance would become negative.
- Full/empty drum stock requires whole drums, base unit `drum` and a defined capacity. Reclassification records a partly used drum as empty at the same location.
- Stock count lines are editable only while draft; review and posting require named evidence and a posted adjustment transaction.
- Goods receipt lines reconcile received = accepted + rejected; only accepted quantities enter a linked posted receipt transaction.
- Receipt transaction lines must match the goods receipt item/unit/location/condition/container state and accepted quantity.
- Stock requests must be submitted before decision. Full/partial approval requires named company member and timestamp.
- Request-linked issue movements cannot exceed approved quantities; requests cannot be marked fulfilled with outstanding quantities.
- Per-location reorder thresholds must match item unit and full/empty stock method.
- Reservations require approved request lines and cannot exceed either approved quantities or physical uncommitted stock at the selected location.
- Transaction-level advisory locks serialize reservations and stock postings for the same stock bucket/request line.
- Reservation-linked issues must match the reservation and cannot exceed its outstanding quantity.
- Unreserved issues/transfers/adjustments cannot consume stock committed to active reservations.
- A reservation cannot be marked fulfilled until its entire reserved quantity has been issued.
- Threshold changes/deactivation, posted stock movements and reservation changes automatically refresh low-stock alert state. Recovery resolves the alert; a later breach creates a new cycle.
- Alert acknowledgement requires named member/time evidence and writes an append-only event. Resolved alerts and event history cannot be edited/deleted.

Diesel test: receipt of three full 200 L drums followed by reclassification of one partly used drum results in two full drums (400 L full-drum capacity) and one empty drum. No exact remaining volume is invented for the partly used drum.

Migrations:
- `36f05b8e39f4_add_inventory_items_locations_ledger_.py`
- `836590ad8e84_add_inventory_receiving_requests_and_.py`
- `e4fd5702884b_add_stock_reservations_and_available_.py`
- `7ef238a53297_add_persistent_inventory_reorder_alerts.py`

Core pre-implementation checkpoint: `00_Project_Control/Backups/DM005_inventory_core_preimplementation_20261130_152110/`.
Core post-implementation checkpoint: `00_Project_Control/Backups/DM005_inventory_core_checkpoint_20261130_152942/`.
Receiving/request pre-implementation checkpoint: `00_Project_Control/Backups/DM005_receiving_requests_preimplementation_20261130_153018/`.
Receiving/request post-implementation checkpoint: `00_Project_Control/Backups/DM005_receiving_requests_checkpoint_20261130_154110/`.
Reservation pre-implementation checkpoint: `00_Project_Control/Backups/DM005_reservations_preimplementation_20261130_154200/`.
Reservation post-implementation checkpoint: `00_Project_Control/Backups/DM005_reservations_checkpoint_20261130_155007/`.
Persistent alert pre-implementation baseline: `00_Project_Control/Backups/DM005_reservations_checkpoint_20261130_155007/`.
Persistent alert post-implementation checkpoint: `00_Project_Control/Backups/DM005_reorder_alerts_checkpoint_20261130_155846/`.
Inventory API pre-implementation checkpoint: `00_Project_Control/Backups/DM005_inventory_api_preimplementation_20261130_155949/`.
Inventory API post-implementation checkpoint: `00_Project_Control/Backups/DM005_inventory_api_checkpoint_20261130_161235/`.

## Outstanding DM-005 work

- Supplier master, purchase-order matching and procurement integration.
- Team Clerk acknowledgement, storekeeper issue authority, delegated limits and emergency issue regularisation through role-authorised APIs.
- Notification delivery, escalation rules and dashboard presentation for persistent low-stock/diesel alerts.
- Stock issue/return/transfer/adjustment/count/reclassification and reservation APIs; item/location updates; threshold maintenance.
- Reservation lifecycle event history and role-authorised project allocation workflows.
- Reusable tool identity/accountability, returns and missing/damaged-tool workflows.
- Transfers in transit and destination receipt confirmation.
- Machinery repair parts, diesel issue and project consumption integration.
- APIs, role permissions, offline sync, barcode support, attachments and dashboards.
- Financial valuation/accounting remain deferred.

No operational inventory data was entered; all test transactions and count records were rolled back. The stock ledger, locations and items are empty in the development database.

**Next action:** Implement explicit delegated approval limits and project/warehouse-scoped inventory access, then stock issue, reservation and return workflows. Add Team Clerk receipt acknowledgement and storekeeper issue authority before supplier/PO integration and tool accountability. Connect repair parts and diesel issue to machinery and project domains. Keep accounting deferred.

## 23. Git consolidation milestone — 30 November 2026

The accumulated implementation and documentation work from the recent cross-model and domain implementation sequence has been committed locally.

- Commit: `6336745` — `Implement operational management domains and inventory API`.
- Scope: 168 files covering the project control registers, architecture and data models, backend APIs/models/schemas/migrations/tests, review briefs and initial web client.
- Commit size: 40,213 insertions and 629 deletions.
- Validation immediately before commit: full backend suite **229 passed in 116.76 seconds**; Python compile passed; Alembic check reported no new upgrade operations; current database revision `7ef238a53297`; web client production build passed.
- Backup folders, database dumps, source archives and generated review-source bundles were deliberately excluded from Git. `.gitignore` now excludes local recovery checkpoints and backup archives.
- Branch: `main`, one commit ahead of `origin/main`. No push was performed.
- Two local review-source text artifacts remain untracked and were intentionally preserved: `07_Implementation/Audit_System_Source_Review.txt` and `07_Implementation/Backend_Review_Source_20261126.txt`.

**Next action:** implement delegated approval limits and project/warehouse scope, then extend stock issue, reservation, return and Team Clerk acknowledgement workflows.


## 24. DM-005 granular inventory permissions — 30 November 2026

The initial inventory API has been changed from broad module-level access to 14 endpoint-specific permissions:

- Item catalogue: inventory.items.read, inventory.items.manage.
- Locations: inventory.locations.read, inventory.locations.manage.
- Balances: inventory.stock.read.
- Thresholds: inventory.thresholds.manage.
- Alerts: inventory.alerts.read, inventory.alerts.acknowledge.
- Goods receipts: inventory.receipts.read, inventory.receipts.receive.
- Stock requests: inventory.requests.read, inventory.requests.create, inventory.requests.submit, inventory.requests.approve.

The legacy inventory.read and inventory.manage records remain for historical compatibility but do not authorise any current inventory endpoint. A regression test confirms legacy broad grants cannot bypass granular checks. Request approval is separately protected from goods receiving.

The existing development company_admin role received the 14 new grants in a transaction with an audit event (access_control.inventory_permissions_migrated). The global company administrator template includes all catalogue permissions for future initial bootstraps. No other existing role received new permissions.

**Business-rule findings from DM-005 and DM-016:**

- Team Clerks prepare and submit stock requests for their assigned projects.
- Team Leaders supply technical requirements and recommendations; their appointment does not automatically grant approval authority.
- Team Clerks may receive explicitly delegated stock approval authority within a management-defined value limit, but the current request model has no estimated value or monetary delegation enforcement. Therefore, the new approval permission must not be granted to Team Clerks until that control exists.
- Storekeepers control physical stock transactions but do not receive purchasing or project-priority authority.
- Current inventory permissions are company-scoped only. Project/warehouse-scoped access must be implemented before granting project-level access to operational staff.
- No default Storekeeper, Team Clerk or Team Leader inventory role template is assigned yet; the permission catalogue is ready, but role templates await scope and delegation controls.

**Validation:** Focused catalogue/inventory tests 8 passed; full backend suite 230 passed in 129.47 seconds; Python compile passed; Alembic check reported no schema drift; git diff --check passed. Current Alembic head remains 7ef238a53297; no database migration was needed.

**Next action:** Implement delegated authority and project/warehouse scope, then stock issue, reservation, return and Team Clerk acknowledgement workflows. No files staged, committed or pushed for this permission slice.
## 25. DM-005 physical stock issues and receipt acknowledgement — 30 November 2026

The database and initial API now support physical issues against approved stock requests and a separate receiving-party acknowledgement.

- New table: inventory_stock_issues. Migration: 40f632389ee5; current Alembic head is 40f632389ee5.
- Public PostgreSQL base tables: 118; inventory tables: 15.
- New API endpoints: GET /stock-issues, POST /stock-issues, POST /stock-issues/{issue_id}/acknowledge.
- Issue records link the approved request, source inventory location, actual receiving employee, immutable posted stock transaction, issuing user and later acknowledgement evidence.
- Database trigger verifies the linked transaction is posted and of type issue; every movement must come from the issue location and link to the same approved request. Issue records cannot be deleted or have posting identity changed. Only a one-way posted-to-acknowledged transition is permitted.
- Issue lines can consume an active reservation. API and database controls verify request line, item, location, unit, condition, container state and remaining reserved quantity.
- Request create/submit/approve and acknowledgement operations support company-wide or exact-project permission scope where project-linked. Goods receipt and stock issue write actions support company-wide, exact-site or exact-project permission scope based on the physical inventory location.
- New permissions: inventory.stock.issue, inventory.issues.read, inventory.issues.acknowledge. The company administrator template includes them; the existing development company administrator role received them through an audited change.
- No operational Storekeeper, Team Clerk or Team Leader role template has been assigned. Read-list filtering and full scope coverage remain incomplete.
- Monetary delegated approval remains disabled because Q-INV-003 is still open: management must decide the initial SBD limit, categories, escalation and anti-splitting rules.
- Full backend regression suite: 230 passed in 115.31 seconds. Python compile passed. Alembic reports no schema drift. inventory_stock_issues is empty after test cleanup and its database trigger is enabled. No inventory user triggers are disabled.
- Current branch remains main, three commits ahead of origin/main before this uncommitted slice. Nothing has been pushed. The two untracked review-source files remain untouched.

**Next action:** implement reservation create/release/closure, returns and transfers, then adjustment and physical count/reconciliation. Continue complete scope enforcement before enabling operational role templates. Prepare a reproducible cross-model database review package only after the database readiness gate in Database_Completion_Audit.md is satisfied.


## 26. DM-005 reservation lifecycle API — 30 November 2026

Reservation lifecycle endpoints now use the existing inventory_stock_reservations table and database controls. No schema migration was required.

- GET /stock-reservations lists reservations with request-line, location and status filters.
- POST /stock-reservations creates a reservation only against an approved request line. Item, project, unit and container state are derived from the approved request.
- POST /stock-reservations/{reservation_id}/release releases unused stock with a mandatory reason, timestamp and actor.
- Posting a linked issue automatically fulfils a reservation when its full quantity has been issued. Partial issue leaves the outstanding remainder reserved.
- New permissions: inventory.reservations.read, inventory.reservations.create and inventory.reservations.release. Company administrator template and development company administrator role include them. The Storekeeper test role demonstrates issue/reservation authority without approval or acknowledgement permissions.
- Existing PostgreSQL triggers enforce approved request remainder, available uncommitted stock, active-reservation uniqueness, immutable identity/quantity, and release/fulfilment evidence. Reservations remain allocations, not physical stock movements.
- Full backend suite: 230 passed in 123.74 seconds. Alembic check reports no schema drift; current revision remains 40f632389ee5. Python compile passed. Reservation and issue tables are empty after test cleanup; all inventory user triggers remain enabled.
- Branch remains main, three commits ahead of origin/main before this uncommitted slice. Nothing pushed. Two untracked review-source files preserved.

**Next action:** implement returns and transfers, then adjustments and physical count/reconciliation. Complete read-scope filtering before assigning operational role templates. Monetary delegated approval remains disabled pending Q-INV-003.
## 27. Local inventory milestone commit — 30 November 2026

The physical stock issue and reservation lifecycle milestone is committed locally as d5a58d8 (Implement inventory issue and reservation workflows). Eleven explicitly selected files were committed. The review-source artifacts Audit_System_Source_Review.txt and Backend_Review_Source_20261126.txt remain untracked and untouched. No backups or database dumps were added to Git. The branch is main, four commits ahead of origin/main. Nothing has been pushed.

Validation at commit: full backend suite 230 passed in 123.74 seconds; Alembic check no drift; migration 40f632389ee5 successfully downgraded and re-upgraded; 118 public tables, 15 inventory tables, 20 granular inventory permissions; issue/reservation tables empty after tests; no disabled inventory triggers.

**Next:** returns and transfers, then adjustments and physical count/reconciliation. Complete read-scope filtering and delegated-authority decisions before operational role templates. The database remains incomplete and is not ready for the external model review yet.


## 28. DM-005 controlled stock returns — 30 November 2026

Controlled stock returns are implemented with draft and posted workflows.

- New tables: inventory_stock_returns and inventory_stock_return_lines. New migration: 8822144b8552. Current Alembic head: 8822144b8552.
- New API: GET /stock-returns, POST /stock-returns, POST /stock-returns/{return_id}/post.
- Every return line points to the exact original issue transaction line. PostgreSQL trigger validates the original posted issue, company, issue header, movement, item and unit; cumulative returns cannot exceed issued quantity. The original issue line is row-locked during validation to serialize concurrent returns.
- Returns are staged as draft transactions and only affect stock when posted. Return header/line and transaction movement linkage are validated and immutable after posting.
- Condition disposition: usable -> available; incomplete/requires inspection -> quarantined; damaged/unusable -> damaged. Container state is separate, so full drums can return empty.
- New permissions: inventory.returns.read and inventory.returns.receive. Return receiving is scoped to company/site/project access at the receiving location.
- Full backend suite 230 passed in 124.17 seconds; Alembic downgrade/re-upgrade passed; Alembic check no schema drift. Public tables 120, inventory tables 17, granular inventory permissions 22. Return/issue/reservation tables empty after tests; no inventory user triggers disabled.
- The original issue-line UUID uses trigger-enforced referential validation rather than a direct FK to avoid circular FK dependencies with stock transaction lines. This is documented for external review.

**Next:** design and implement transfers with explicit in-transit stock, then adjustments and physical count/reconciliation. Do not treat a dispatched transfer as available at either endpoint until receipt is recorded. Complete read-scope filtering and delegated authority before operational role templates.
## 29. Local controlled-return milestone commit — 30 November 2026

Controlled stock return schema/API and validation are committed locally as adce669 (Implement controlled inventory returns). Eleven explicitly selected files were committed. Audit_System_Source_Review.txt and Backend_Review_Source_20261126.txt remain untracked and untouched. Branch main is five commits ahead of origin/main. Nothing has been pushed.

Validation at commit: full backend suite 230 passed in 124.17 seconds; migration 8822144b8552 downgraded and re-upgraded successfully; Alembic check no drift; 120 public tables, 17 inventory tables, 22 granular inventory permissions; no return/issue/reservation test records or disabled inventory triggers.

**Next:** implement transfers with explicit in-transit accounting, then adjustments and physical count/reconciliation. Complete scope-filtered read APIs and delegated authority before operational role templates.


## 30. DM-005 controlled inter-location stock transfers — 30 November 2026

Controlled stock transfers are implemented with a draft/dispatch/partial-receipt/final-receipt lifecycle.

**Schema**
- Four new tables: inventory_stock_transfers, inventory_stock_transfer_lines, inventory_stock_transfer_receipts and inventory_stock_transfer_receipt_lines.
- Two new transaction-line links: transfer_line_id for dispatch and transfer_receipt_line_id for receipt.
- Migrations: 636eead834b9 and 3faf7fbb8546. Current Alembic head: 3faf7fbb8546.
- inventory_stock_in_transit derives each transfer line's outstanding quantity as dispatched minus posted receipt quantities. In-transit stock is not counted in source or destination on-hand/availability.
- Dispatch is a posted outbound issue movement at the source. Each receipt event is a posted inbound receipt movement at the destination. Partial deliveries can be received in multiple events.
- Receipt condition is captured independently (available/quarantined/damaged). Full/empty container state must be preserved during transit.
- PostgreSQL guards validate company/item linkage, source/destination, dispatch and receipt ledger linkage, exact quantities, units, conditions, container state, receipt totals and immutable lifecycle evidence. Existing reserved-stock availability guard serializes stock buckets and prevents transfers from consuming quantities committed to active reservations.
- A missing/lost-in-transit discrepancy process is not yet implemented; unreceived quantities remain visibly in transit until received or formally resolved by a future authorised discrepancy workflow.

**API and permissions**
- GET /transfers; GET /transfers/{id}/lines; GET /transfers/{id}/receipts; GET /transfers/{id}/receipts/{receipt_id}/lines; GET /transfers/in-transit.
- POST /transfers creates a draft; POST /transfers/{id}/dispatch posts source stock out; POST /transfers/{id}/receive records and posts one arrival event.
- Permissions added: inventory.transfers.read, inventory.transfers.create, inventory.transfers.dispatch, inventory.transfers.receive.
- Create/read actions require permission at both source and destination locations; dispatch requires source-location permission; receive requires destination-location permission. Transfer read results are filtered to users authorised at both locations.

**Validation**
- Full backend suite after final migration re-upgrade: 230 passed in 127.50 seconds.
- Targeted inventory end-to-end test after final migration re-upgrade: 1 passed in 6.57 seconds.
- Alembic downgrade/re-upgrade passed; Alembic check reports no new upgrade operations; Python compile and git diff --check passed.
- Current DB revision: 3faf7fbb8546. Public tables: 124. Inventory tables: 21. Transfer tables: 4. Granular inventory permissions: 26.
- Transfer/receipt tables empty after test cleanup; no inventory user triggers disabled. Existing reserved-stock availability trigger enabled.
- Tests cover over-dispatch rejection, no destination stock before receipt, partial receipts, over-receipt rejection, damaged stock disposition, remaining in-transit quantity and final closure.

**Git**
- Branch main is five commits ahead of origin/main. No transfer files staged, committed or pushed.
- Two external review-source text artifacts remain untracked and untouched. No backup archives or database dumps were created.

**Next implementation:** stock adjustments and physical count/reconciliation, followed by container reclassification and in-transit loss/discrepancy closure. Complete the wider inventory read-scope audit and delegated-authority rules before operational role templates. Supplier/PO integration and reusable-tool accountability remain outstanding. External review remains gated by Database_Completion_Audit.md.


## 31. Local controlled-transfer milestone commit — 30 November 2026

Controlled inter-location transfer schema/API and validation are committed locally as ca9416b (Implement controlled inventory transfers). Twelve explicitly selected files were committed. Audit_System_Source_Review.txt and Backend_Review_Source_20261126.txt remain untracked and untouched. Branch main is six commits ahead of origin/main. Nothing has been pushed.

Validation at commit: full backend suite 230 passed in 127.50 seconds; targeted transfer end-to-end test 1 passed in 6.57 seconds after final migration re-upgrade; Alembic downgrade/re-upgrade passed; Alembic check no drift; current DB revision 3faf7fbb8546; 124 public tables, 21 inventory tables, 26 granular inventory permissions; transfer tables empty after test cleanup and no disabled inventory triggers.

**Next:** stock adjustments and physical count/reconciliation, then container reclassification and in-transit discrepancy/loss closure. Complete inventory read-scope and delegated-authority work before operational role templates. External database review remains gated by the completion audit.


## 32. DM-005 controlled physical stock counts and reconciliation — 30 November 2026

Physical count snapshots and controlled reconciliation are implemented.

- Migration: a00c099a1eb1. Current Alembic head: a00c099a1eb1.
- Added posted_at/posted_by_user_id evidence to inventory_stock_counts and stock_count_line_id to inventory_stock_transaction_lines, with company/item-safe FK and one adjustment movement per count line.
- Count creation snapshots all positive on-hand buckets at one active location. Every positive bucket must be included; unexpected found stock can be added with system quantity zero.
- Count line quantities can be corrected while draft. Review requires a different user from the preparer. Review and posting are rejected if any posted stock movement has occurred at the location since the snapshot.
- Reconciliation posts exactly one adjustment_in/out movement per non-zero variance, linked to the exact count line and matching item/unit/location/condition/container state. Zero-variance counts complete with actor/time evidence and no synthetic zero-quantity transaction.
- Draft/reviewed counts can be cancelled with a mandatory reason. Posted count lines and evidence are immutable.
- Location advisory locks serialize all stock transaction posting against count snapshot/reconciliation. The database assigns authoritative snapshot and posting timestamps after acquiring the location lock, preventing the race where an operation waits behind a count lock but carries an earlier API timestamp.
- APIs: GET /stock-counts, GET /stock-counts/{id}/lines, POST /stock-counts, PUT /stock-counts/{id}/lines/{line_id}, POST /stock-counts/{id}/review, POST /stock-counts/{id}/post, POST /stock-counts/{id}/cancel.
- Permissions: inventory.counts.read/create/review/post, each location-scoped. The preparer cannot review their own count.
- Full backend suite 230 passed in 139.00 seconds; targeted inventory workflow 1 passed in 7.20 seconds after final migration re-upgrade. Alembic downgrade/re-upgrade passed; Alembic check no drift; Python compile and git diff --check passed.
- Current revision a00c099a1eb1; 124 public tables, 21 inventory tables, 30 granular inventory permissions. Count test data cleaned; no inventory user triggers disabled.

**Next:** standalone stock adjustments, container reclassification, in-transit loss/discrepancy closure, full inventory read-scope audit, delegated authority, reusable-tool accountability and supplier/PO integration. The wider database remains far from the external-review readiness gate.


## 33. Local controlled-count milestone commit — 30 November 2026

Controlled physical count and reconciliation schema/API are committed locally as af681f8 (Implement controlled stock count reconciliation). Ten explicitly selected files were committed. Audit_System_Source_Review.txt and Backend_Review_Source_20261126.txt remain untracked and untouched. Branch main is eight commits ahead of origin/main. Nothing was pushed.

Validation at commit: full backend suite 230 passed in 139.00 seconds; targeted inventory workflow 1 passed in 7.20 seconds after final migration re-upgrade; Alembic downgrade/re-upgrade passed; Alembic check no drift; current DB revision a00c099a1eb1; 124 public tables, 21 inventory tables, 30 granular inventory permissions; count test data empty and no disabled inventory triggers.

**Next:** standalone stock adjustments, container reclassification and in-transit loss/discrepancy closure, followed by broader inventory read-scope and delegated-authority work. External review remains gated by the full database completion audit.


## 34. DM-005 reviewed standalone stock adjustments — 30 November 2026

Standalone quantity adjustments are implemented with reason codes, independent review and exact ledger linkage.

- Migration: 5eb5ea995948. Current Alembic head: 5eb5ea995948.
- Added inventory_stock_adjustments and inventory_stock_adjustment_lines, plus stock_adjustment_line_id on inventory_stock_transaction_lines.
- Reasons: found_stock, loss, write_off, correction, opening_balance, other. Found stock/opening balance only increase; loss/write-off only decrease; correction/other either direction.
- Every line captures item, direction, quantity, base unit, stock condition, container state and notes. Full/empty container items require whole quantities and state.
- PostgreSQL guards enforce draft-only editing, separate reviewer, posting by the reviewer, exact location/direction/quantity/unit/condition/container matching, and one-to-one adjustment document/ledger movement linkage. Existing reserved-stock and non-negative-balance guards apply.
- APIs: GET /stock-adjustments; GET /stock-adjustments/{id}/lines; POST /stock-adjustments; POST /stock-adjustments/{id}/review; POST /stock-adjustments/{id}/post; POST /stock-adjustments/{id}/cancel.
- Permissions: inventory.adjustments.read/create/review/post, location-scoped. Storekeepers may prepare adjustment requests; review/post authority is separate.
- Role create/update schemas allow up to 512 permission codes instead of 100; the company-admin template now has 102 entries.
- Full backend suite 230 passed in 137.30 seconds; targeted inventory workflow 1 passed in 6.79 seconds after final migration re-upgrade. Alembic downgrade/re-upgrade passed; Alembic check found no drift; Python compile and git diff --check passed.
- Current revision 5eb5ea995948; 126 public tables, 23 inventory tables, 34 granular inventory permissions. Adjustment test data empty after cleanup; no inventory user triggers disabled.

**Next:** full/empty container reclassification, in-transit discrepancy/loss closure, full inventory read-scope coverage and delegated-authority rules, then supplier/PO and reusable-tool accountability. External review remains gated by the wider database completion audit.


## 35. DM-005 controlled full/empty drum reclassification — 1 December 2026

Controlled whole-drum full-to-opened/part-used reclassification is implemented.

- Migration: f3f8c1da070d. Current Alembic head: f3f8c1da070d.
- Tables: inventory_container_reclassifications and inventory_container_reclassification_lines; stock transaction lines now link to the exact source reclassification line.
- Operational empty means opened/part-used or empty, not necessarily zero litres. Residual fuel is deliberately not estimated. This is a whole-container classification, not a volume measurement.
- Workflow is one-way full -> operational empty. Refilling must be a goods receipt. Only full_empty_containers items with base unit drum and whole quantities are accepted.
- Draft, independent review, reviewer-only posting and reasoned cancellation. Creator cannot review; the reviewer must post.
- APIs: GET /container-reclassifications; GET /container-reclassifications/{id}/lines; POST /container-reclassifications; POST /container-reclassifications/{id}/review; POST /container-reclassifications/{id}/post; POST /container-reclassifications/{id}/cancel.
- Database triggers require the exact source document and matching linked ledger movement, block standalone/unlinked reclassification transactions, enforce full-to-empty direction and immutable posted records. Existing stock and reservation guards prevent overdraw.
- Permissions: inventory.containers.read/reclassify/review/post, location-scoped. Existing development company_admin role was granted the four permissions with audited changes.
- Full backend suite 230 passed in 122.24 seconds. After final trigger-condition hardening and migration re-upgrade, both focused inventory ledger/API tests passed (2 passed in 7.53 seconds). Alembic downgrade/re-upgrade passed; Alembic check no drift; Python compile and git diff --check passed.
- Current revision f3f8c1da070d; 128 public tables, 25 inventory tables, 38 granular inventory permissions. Reclassification test data cleaned; no inventory user triggers disabled.

**Next:** in-transit discrepancy/loss closure, full inventory read-scope coverage, delegated-authority rules, supplier/PO integration and reusable-tool accountability. External review remains gated by the wider database completion audit.


## 36. DM-005 controlled transfer loss/discrepancy closure — 1 December 2026

Controlled in-transit loss/discrepancy closure is implemented.

- Migration: 3027dd2ad149. Current Alembic head: 3027dd2ad149.
- Tables: inventory_stock_transfer_discrepancies and inventory_stock_transfer_discrepancy_lines.
- Reasons: missing, lost_in_transit, stolen, destroyed, other. Every line references an exact transfer line and records positive quantity_lost.
- A report can only be created while the transfer has stock in transit. Reporter cannot review their own report. Independent reviewer must also close/post it. Posted discrepancy records are immutable.
- Partial loss closure subtracts from in-transit quantity but does not add stock at the destination. Remaining quantity stays visible and can still be received. Damaged stock that physically arrives uses normal receipt condition disposition.
- Transfer status: in_transit while nothing has been received and transit remains; partially_received when some quantity has arrived and quantity remains; received when all dispatched quantity is physically received with no loss; closed_with_discrepancy when all dispatched quantity is accounted for and any quantity was lost.
- Receipt and loss totals are calculated independently in the in-transit view/API. PostgreSQL guards serialize receipt/loss posting, block over-receipt/over-loss, enforce transfer-line identity, independent review and reviewer-only closure, and refresh transfer status automatically.
- APIs: GET /transfers/{id}/discrepancies; GET /transfers/{id}/discrepancies/{discrepancy_id}/lines; POST /transfers/{id}/discrepancies; POST /transfers/{id}/discrepancies/{discrepancy_id}/review; POST /transfers/{id}/discrepancies/{discrepancy_id}/close; POST /transfers/{id}/discrepancies/{discrepancy_id}/cancel.
- Permissions: inventory.transfers.discrepancy.report/review/close. Report is destination-scoped; review and close require both source and destination scopes. Existing development company_admin role granted all three with audited changes.
- Full backend suite 230 passed in 119.71 seconds. Migration downgrade/re-upgrade passed; Alembic check no drift; compile and git diff --check passed.
- Current revision 3027dd2ad149; 130 public tables, 27 inventory tables, 41 granular inventory permissions. Test data cleaned; no inventory user triggers disabled.

**Next:** complete inventory read-scope coverage and delegated-authority rules, then supplier/PO integration and reusable-tool accountability. External review remains gated by the wider completion audit.


## 37. DM-005 site/project-scoped inventory read filtering — 1 December 2026

Operational inventory reads and threshold creation now respect location/project grants.

- Locations: inventory.locations.read at company/site/project scope.
- Availability: unfiltered results are filtered by inventory.stock.read at each location; explicit unauthorised location queries return 403.
- Goods receipts, stock issues, reservations, returns and reorder alerts are filtered by location. Alert event history and acknowledgement are also location-scoped.
- Reorder threshold creation checks inventory.thresholds.manage at the target location.
- Transfer, receipt, in-transit and discrepancy reads require both source and destination scope. Count, adjustment and container-reclassification reads/lines use their owning location.
- Stock requests use project scope when project-linked; projectless requests require company scope.
- Item catalogue remains company-wide; stock balances remain location-scoped. Locations with both site and project identity accept either matching scope.
- New site-scope test verifies Site A-only location and balance visibility, explicit Site B 403, threshold creation at Site A and denial at Site B.
- Full backend suite after batch-filter optimisation: 231 passed in 173.51 seconds. No migration required; Alembic check no drift; Python compile and git diff --check passed.
- Current Alembic head remains 3027dd2ad149; 130 public tables, 27 inventory tables, 41 granular inventory permissions.
- Inventory read-scope implementation committed as 5a0236f; batched filtering optimisation and completion records committed as 847e284. Branch main is fifteen commits ahead of origin/main. Nothing has been pushed.

**Next:** delegated monetary approval remains disabled pending Q-INV-003. Supplier/PO integration and reusable-tool accountability are next inventory areas, then notifications, offline sync and operational UI. External review remains gated by the wider database completion audit.


## 38. Reconnected inventory verification — 1 December 2026

The site/project-scoped inventory read-filtering optimisation is committed locally. Latest commits are 847e284 (Complete inventory location-scoped read filtering) and e4e2ab3 (Record inventory read-scope completion). Branch main is fifteen commits ahead of origin/main; nothing has been pushed.

- Full backend suite rerun: 231 passed in 137.98 seconds.
- A prior full-suite attempt encountered transient PostgreSQL deadlocks during inventory test-fixture trigger teardown. The affected goods-receipt and workforce-scope tests passed when run alone, and the subsequent complete suite passed.
- Alembic check: no new upgrade operations detected. Python compileall and git diff --check passed.
- Current database revision 3027dd2ad149; 130 public tables, 27 inventory tables and 41 granular inventory permissions (43 inventory-prefixed permission rows including two legacy broad permissions).
- No schema migration was required for read-scope filtering. Working tree was clean before this documentation refresh.
- Audit_System_Source_Review.txt and Backend_Review_Source_20261126.txt remain untracked and untouched.

**Next:** delegated monetary approval remains blocked on Q-INV-003. Continue with reusable-tool accountability and supplier/PO integration, then notifications, offline sync and operational UI. External review remains gated by the wider database completion audit.


## 39. Individually tracked reusable tool register foundation — 1 December 2026

The first reusable-tool register layer is implemented locally in migration `fd20fcefdc31`.

- `inventory_tool_assets` stores individually identified company-owned tools. Asset tags are unique per company; manufacturer serial numbers are optional and unique when present.
- `inventory_tool_events` stores append-only registration history. The database creates the registration event.
- Registration is limited to the verified unregistered on-hand balance for the exact item, location, unit and condition. It creates no stock movement and no additional quantity.
- Scoped APIs: tool register, list and event history. Permissions: `inventory.tools.read`, `inventory.tools.register`.
- Database blocks anonymous aggregate issue, return, transfer, consumption and adjustment-out movements for `individual_asset` items until exact-tool custody workflows are implemented.
- Verified: 232 backend tests passed in 135.03 seconds; focused registration test passed; migration downgrade/re-upgrade passed; Alembic check clean; Python compile and git diff check passed.
- Current database at the register-foundation milestone: revision `fd20fcefdc31`; 132 public tables, 29 inventory tables, 43 granular inventory permissions (45 inventory-prefixed rows including two legacy broad permissions). No tool test records remain; all tool-register triggers enabled.
- Branch `main` is seventeen commits ahead of `origin/main`. Nothing has been pushed.
- The two external review-source files remain untracked and untouched.

**Next:** exact-asset stock issue and return, independent Team Clerk acknowledgement of returns, then custody handover and missing/damaged-tool investigation. Tool-aware transfers/counts/adjustments must be implemented before those generic workflows can move individually tracked items. Supplier/PO integration follows; delegated monetary approval remains blocked pending Q-INV-003.


## 40. Reusable-tool issue and return custody integration — 1 December 2026

The reusable-tool register now connects to the existing stock issue and return workflows. Migration 80d4917f3adc adds exact stock-line-linked custody events and database-enforced state transitions.

- An individual-asset issue requires exact tool IDs, one per physical tool. The database verifies each is available at the issue location and belongs to the requested item.
- Issue posting creates immutable issued events and updates current custodian/project. The normal stock issue ledger reduces quantity once.
- Return lines must reference the exact original issue line and same tool. Duplicate/excess returns are rejected.
- Return posting creates immutable returned events and updates the physical location/condition. Usable tools return to in-stock; damaged/quarantined tools become under_repair.
- Storekeeper posting and Team Clerk acknowledgement are separate. The user who receives/posts the return cannot acknowledge it.
- Direct tool identity/history edits remain blocked. Tool transfers, physical counts and adjustments remain blocked for individual assets until exact-identity workflows are implemented.
- Integrated tool regression test passed; full backend suite: 232 passed in 173.97 seconds. Migration downgrade/re-upgrade passed, Alembic check clean, Python compile and git diff check passed.
- Current Alembic head 80d4917f3adc; 132 public tables, 29 inventory tables, 44 granular inventory permissions. Test data cleaned; all inventory triggers enabled.
- Committed locally as 742e7de Integrate reusable tools with stock custody workflows. Branch main is nineteen commits ahead of origin/main. Nothing pushed. External review files remain untracked and untouched.

**Next:** Team Clerk custody handover, missing-tool investigation/recovery, repair clearance/retirement, then tool-aware transfers/counts/adjustments. Supplier/PO integration and remaining inventory work follow. Delegated monetary approval remains blocked pending Q-INV-003.


## 41. Reusable-tool Team Clerk custody handover — 1 December 2026

The reusable-tool workflow now supports project-level custody handover between Team Clerks. Migration 86cb1ee06190 is the current Alembic head.

- New tables: inventory_tool_custody_handovers and inventory_tool_custody_handover_lines. inventory_tool_events now links each handed_over event to its exact handover line.
- The outgoing employee must have held a Team Clerk appointment on the project; the incoming employee must have a current or future Team Clerk appointment. Incoming appointment validity is rechecked at acceptance. A preparer names the outgoing and incoming employee custodians. The system snapshots every issued individual tool on the project. Preparation is rejected if any project tool is recorded under a different custodian; mixed custody must be reconciled first.
- The incoming acceptance must be performed by a different authenticated user from the preparer. Acceptance rechecks the exact project tool set and confirms every asset remains issued to the outgoing custodian.
- PostgreSQL triggers enforce pending/acknowledged/cancelled lifecycle evidence, immutable handover identity and line snapshots, complete project tool-set coverage and exact event linkage. Acknowledgement creates immutable handed_over events and updates current custodian without a stock movement or quantity change.
- Pending handovers can be cancelled by the preparer with a reason. Terminal records cannot be edited or deleted.
- Project-level advisory locks serialise issue, return and handover operations.
- APIs: GET /inventory/tool-custody-handovers?project_id=...; GET /{handover_id}/lines; POST /inventory/tool-custody-handovers; POST /{handover_id}/acknowledge; POST /{handover_id}/cancel.
- Permissions added: inventory.tools.handover, inventory.tools.handover.acknowledge. Both were added to the permission catalogue and the SPETD company administrator role with an audit event.
- After Team Clerk appointment validation, focused reusable-tool test passed in 6.86 seconds; adjacent goods-receipt/return tests 2 passed in 13.14 seconds; full backend suite 232 passed in 178.32 seconds.
- Migration 86cb1ee06190 downgraded to 80d4917f3adc and re-upgraded successfully. Alembic check clean; Python compile and git diff check passed.
- Current database: 134 public tables, 31 inventory tables, 46 granular inventory permissions. Zero tool assets, events, handovers or handover lines remain after test cleanup; all inventory user triggers enabled.
- Committed locally as dc01aa7 Implement project tool custody handovers and 4a8569d Require Team Clerk appointments for tool handovers. Branch main is twenty-four commits ahead of origin/main; nothing has been pushed.
- Audit_System_Source_Review.txt and Backend_Review_Source_20261126.txt remain untracked and untouched.

**Next:** missing-tool investigation/recovery, damaged-tool inspection and repair clearance/retirement, then tool-aware inter-location transfers, physical counts and adjustments. Supplier/PO integration and remaining inventory work follow. Delegated monetary approval remains disabled pending Q-INV-003. External database review remains gated by Database_Completion_Audit.md.


### 42. Team Clerk appointment validation hardening — 1 December 2026

The final tool-handover implementation now validates formal project appointments:
- The outgoing custodian must have held a Team Clerk appointment on the project.
- The incoming custodian must have a current or future Team Clerk appointment on that project when the handover is prepared.
- Incoming acceptance rechecks the appointment, preventing acceptance after the incoming assignment is no longer valid.
- The integrated tool regression test creates both appointment records and exercises cancellation followed by a fresh handover.
- Focused integrated test: 1 passed in 7.38 seconds. Full backend suite: **232 passed in 181.15 seconds**.
- No migration was needed; current Alembic head remains 86cb1ee06190.


## 42. Reusable-tool missing investigations and recovery — 1 December 2026

Migration a4e5ad53a3ae is the current Alembic head. Missing-tool reporting, investigation notes and independent resolution are implemented.

- A report is accepted only for an issued tool with a recorded project and current custodian. The investigation snapshots the exact tool, latest verified issue transaction line, project and current custodian. Warehouse/in-stock discrepancies must use physical counts and stock adjustments instead.
- The report inserts an immutable missing_reported event and changes the asset status projection to missing. It does not create a stock transaction or change stock quantity.
- inventory_tool_missing_investigations stores the case and its lifecycle; inventory_tool_missing_investigation_notes stores append-only notes. Notes can be added only while a case is open.
- The reporter cannot resolve their own case. An independent authorized user resolves it as recovered or confirmed_lost, with resolution notes.
- Recovered: append a recovered event and restore asset status to issued, retaining the last recorded project and custodian. A later return uses the ordinary stock-return workflow.
- Confirmed lost: append missing_confirmed_lost and retain asset status missing. No second stock deduction occurs because the original issue already reduced stock.
- Neither outcome triggers payroll deduction, wage adjustment or employee punishment.
- PostgreSQL guards validate the current issued asset, project/custodian snapshot, latest issue line, independent resolver, event linkage and immutable investigation notes.
- Event linkage: inventory_tool_events.missing_investigation_id. Event types: missing_reported, recovered, missing_confirmed_lost.
- APIs: GET /inventory/tool-missing-investigations?project_id=...; POST /tool-assets/{tool_asset_id}/missing-investigations; GET/POST /tool-missing-investigations/{investigation_id}/notes; POST /tool-missing-investigations/{investigation_id}/resolve.
- Permissions: inventory.tools.missing.report, inventory.tools.missing.investigate, inventory.tools.missing.resolve. All three were added to the catalogue and the SPETD company administrator role with an audit event.
- End-to-end regression covers a recovered tool, a confirmed-lost tool, a damaged return, unchanged stock quantities on both missing outcomes, duplicate open case rejection, independent resolution, append-only notes and rejection of warehouse-only missing reports.
- Focused reusable-tool regression 1 passed in 7.61 seconds; full backend suite **232 passed in 188.63 seconds**.
- Migration a4e5ad53a3ae downgraded to 86cb1ee06190 and re-upgraded successfully. Alembic check clean; Python compile and git diff check passed.
- Current database: 136 public tables, 33 inventory tables, 49 granular inventory permissions. Test data is cleaned (zero tool assets/events/handovers/handover lines/missing investigations/notes); all inventory user triggers enabled.
- At checkpoint inspection HEAD and origin/main both pointed to ba70093. The assistant did not issue a git push. This milestone is committed locally as one commit. Main is one commit ahead of origin/main. No push was issued.
- Audit_System_Source_Review.txt, Backend_Review_Source_20261126.txt and Backend_Source_Code_Review_20261201.txt remain untracked and untouched.

**Next:** damaged-tool inspection and repair clearance/retirement, then tool-aware inter-location transfers, physical counts and adjustments. Supplier/PO integration and remaining inventory work follow. Delegated monetary approval remains disabled pending Q-INV-003.


## 43. Independent backend audit verification and hardening — 1 December 2026

The Grok, Gemini and Claude reviews in `07_Implementation/Ai audit.txt` were checked against the exact baseline commit `ba70093e413e907eb6ae93eb943324306c423ab2` and current working source. Consolidated findings are in `07_Implementation/Backend_Audit_Consolidated_20261201.md`.

**Corrections committed locally in `Harden inventory and synchronization audit controls`:**
- Inventory location-scoped collection reads now filter in SQL before materialising rows and use bounded pagination across seven endpoints: locations, reorder alerts, goods receipts, stock issues, stock reservations, stock returns and container reclassifications.
- Draft stock-count line corrections now append an immutable audit event with actor and before/after quantities and variance. Permission is checked before mutation locks; count and line are rechecked under lock.
- New `sync.replica.full` company permission is required for GM desktop change-stream pull and acknowledgement, in addition to `sync.connect` and the GM desktop device-type gate. The global company-admin template includes it; seeding adds it to existing company-admin role copies that already have both administrator permissions and sync.connect. Android pull remains blocked until scoped delivery is designed.
- New migration `d7c3a91e5b42` adds append-only triggers to `sync_outbox_events`, `attendance_review_events` and `overtime_review_events`. Production role grants now revoke UPDATE/DELETE and grant SELECT/INSERT for those tables. Deployment runbook now includes catalogue seeding after migrations.

**Audit conclusions:** Grok's last-admin and assignment concurrency findings are false positives for this source because company-row and assignment-row locks protect the mutation paths. Claude's N4 sync-cursor concern is also a false positive because `authenticate_sync_device` locks the device row before cursor processing. Claude N1, N2, N3, N5 and M9 were confirmed and addressed as above.

**Still open:** M3 record-level scope for attendance/assignments/overtime; M8 broader company-role template reconciliation (without overwriting custom roles); M10 attendance return-for-correction/draft editing; explicit company-setup defaults for currency/rain rate; inventory write-endpoint authorization coverage; per-entity sync delivery rules before domain event emitters or Android pull; measure company sequence lock contention when sync emitters become active.

**Validation:** full backend suite **234 passed in 188.46 seconds**; Python compileall passed; Alembic check clean; `git diff --check` clean. Migration `d7c3a91e5b42` downgraded to `a4e5ad53a3ae` and re-upgraded successfully; append-only regression passed again. Migration head `d7c3a91e5b42`. Development DB: 136 public tables, 33 inventory tables, 130 permissions. The `sync.replica.full` permission exists and is assigned to the existing company-admin role copy.

**Git:** Missing-tool feature commit `5b188a8` and audit hardening commit `Harden inventory and synchronization audit controls` are committed locally. Branch `main` is two commits ahead of `origin/main`. No push issued. Review files and source snapshots remain untracked and must not be included in application commits.

**Next:** design and implement record-level scope for attendance, assignments and overtime before camp/site clerks are granted these operational permissions.


## 44. M3 record-level operational authorization — 1 December 2026

M3 is implemented in the backend working tree. No database migration was required; current Alembic head remains `d7c3a91e5b42`.

- Shared `has_scoped_permission` and `require_scoped_permission` helpers evaluate company/site/department/project grants against a saved or proposed work allocation.
- Employment assignments: create checks proposed scope; list/detail use each assignment's own scope; update requires permission over both old and proposed scopes; end requires permission over the existing scope. A scoped manager cannot transfer an assignment outside their authority.
- Attendance: read, history, submit, approve and correct check all saved work entries. Every entry must be within the user's scope. Mixed-scope records are all-or-nothing, with no partial redaction. Department scope is derived from the linked employment assignment; assignment defining scope is protected once attendance/overtime history exists. Missing assignment references fail closed.
- Present attendance create/correction checks every proposed entry. Absence/leave has no work allocation, so create/correction requires company-wide authority. Empty entries cannot bypass permission checks.
- Overtime: create checks proposed allocation; list/detail/history, actual-hours management, approve/reject and reconciliation check the record's saved site/department/project.
- Regression tests cover mixed-scope attendance exclusion, assignment site-scope filtering and cross-site transfer denial, permitted/denied site-scoped overtime approval and actual-hours updates, and missing permission on absence creation. Existing project-scoped overtime coverage remains passing.
- Full backend suite after final code changes: **237 passed in 190.14 seconds**. Python compileall passed; Alembic check reports no new operations; git diff check clean.
- M3 is no longer outstanding. Before granting operational roles to camp/site clerks, review the actual role bundles.
- M3 was committed locally as d98a3ed Implement record-level operational scope authorization. At that checkpoint main was three commits ahead of origin/main; nothing was pushed. Untracked review files remained untouched.

**Next:** M8 safe company-role template version/diff/reconciliation; M10 attendance draft editing and return-for-correction; M7 explicit company-setup currency/rain-rate defaults; then systematic inventory write authorization coverage. Continue to preserve sync entity-delivery restrictions until each entity's policy is defined.


## 45. M8 safe company-role template reconciliation — 1 December 2026

Migration e3a7b9c21d45 adds template_code, template_version and template_baseline_permissions to company-owned roles. Current Alembic head is e3a7b9c21d45.

- Global system roles remain templates; company-owned roles remain editable independent copies.
- Newly bootstrapped company administrators record the template code, SHA-256 permission-set version and exact permission baseline at creation.
- Existing company roles are not backfilled. The system does not guess whether their current permission set represents template inheritance or deliberate local edits.
- app/services/role_templates.py provides preview, explicit adoption and reconciliation.
- Reconciliation adds newly introduced template grants while preserving local grants and local revocations. It never silently removes permissions that the global template has dropped; those are retained and reported as local grants after the baseline advances.
- Explicit legacy adoption snapshots the current global template as the baseline so existing role deviations are preserved and visible.
- Both adoption and reconciliation write system audit events.
- scripts/reconcile_role_templates.py is dry-run by default. Run from Backend:
  - Preview: PYTHONPATH=. .venv/bin/python scripts/reconcile_role_templates.py
  - Apply tracked changes: PYTHONPATH=. .venv/bin/python scripts/reconcile_role_templates.py --apply
  - Explicitly adopt unlinked matching roles: PYTHONPATH=. .venv/bin/python scripts/reconcile_role_templates.py --apply --adopt-legacy
- --adopt-legacy requires --apply. The existing development company-admin copy was found unlinked and left untouched by dry run.
- Focused template/catalogue suite: 6 passed. Full backend suite: **240 passed in 214.23 seconds**. Python compileall passed; alembic check reports no drift.
- M8 was committed locally as Add safe company role template reconciliation. Branch main is four commits ahead of origin/main. No production role was adopted or reconciled. No Git push issued.

**Next:** M10 attendance draft editing and return-for-correction, followed by M7 explicit company-setup currency/rain-rate defaults, then systematic inventory write authorization coverage. Continue to hold Android/sensitive sync delivery until per-entity policies are defined.


## 46. M10 attendance draft editing and return-for-correction — 1 December 2026

Migration a7b3c9d2e4f6 implemented M10. The subsequent M7 migration b4e1a7c9d203 is the current Alembic head; both are applied to the development database.

Attendance workflow states are now draft, submitted, returned and approved.

- PUT /api/v1/employees/{employee_id}/attendance/{record_id}/draft allows changes only while draft or returned. It requires attendance.manage over the existing record scope and every proposed allocation, plus a mandatory reason.
- Draft updates append a before/after snapshot to immutable attendance review history and the audit log. No-op updates do not increment revision.
- POST /api/v1/employees/{employee_id}/attendance/{record_id}/return-for-correction requires attendance.review over the record scope and a mandatory reason. It moves a submitted record to returned; original submission metadata remains available for traceability.
- Returned records can be edited, but remain returned until explicitly resubmitted. They must pass through the ordinary submission and approval steps again.
- Submitted and approved records cannot be edited through the draft endpoint. The separate approved-record correction path remains reasoned and requires reapproval.
- Draft edits preserve unchanged historical rain-rate snapshots, validate proposed allocation scope and mark linked overtime for reconciliation when attendance revision changes.
- Migration adds returned to the attendance workflow constraint and draft_updated to the review-event action constraint. The existing append-only review-history trigger remains active.
- Full backend suite after final M10 changes: **244 passed in 224.19 seconds**. Attendance-focused tests: 35 passed before final hardening. Python compileall and alembic check passed; no schema drift.
- M10 is implemented locally. No Git push issued.

**Next:** systematic inventory write-endpoint authorization coverage. After that, define per-entity sync delivery policy before adding more operational event emitters or enabling Android pull, and measure company-sequence lock contention.


## 47. M7 explicit company payroll currency and rain-rate configuration — 1 December 2026

Migration b4e1a7c9d203 is the current Alembic head and has been applied to the development database.

- CompanyPayrollSettings no longer has ORM or database defaults for currency_code or rain_day_hourly_rate.
- GET /api/v1/companies/{company_id}/payroll-settings returns 409 when not configured. It no longer returns pretend SBD / 7.50 values.
- The settings PUT requires an administrator to explicitly provide both a three-letter currency code and non-negative rain-day hourly rate. Create/update actions are audited.
- Position and employee pay-rate list/create/end operations require a configured company payroll settings row.
- Currency changes are rejected once position/employee pay-rate history or rain-hour attendance snapshots exist. There is no currency conversion workflow, so historical amounts must not be reinterpreted silently.
- Rain-day rate can change; each attendance work entry retains its saved historical rain-rate snapshot.
- Migration removes database server defaults and preserves any existing saved rows. It does not backfill companies. Development database has zero company payroll settings rows; both columns are NOT NULL with no column_default. No values were silently seeded.
- Focused payroll/settings/pay-rate tests: 14 passed. Full backend suite after M7 and M10 changes: **246 passed in 270.93 seconds**. Python compileall and Alembic check passed; no schema drift.
- M7 is implemented locally. No Git push issued.

**Next:** systematic inventory write-endpoint authorization coverage, then per-entity sync delivery rules before adding operational event emitters or enabling Android pull. Measure company-sequence lock contention once sync event emitters are active.


## 48. Inventory mutation authorization coverage — 1 December 2026

No database migration was required. Inventory write authorization is now protected by both integration tests and a maintained source contract.

- tests/test_inventory_authorization_contract.py enumerates every inventory POST/PUT/PATCH/DELETE endpoint and checks its expected granular permission. The manifest covers **43 mutation routes**, including both state-dependent permissions for draft/review cancellation.
- The contract checks the four inventory permission paths: company-level, project-level, location-level and stock-request-level authorization.
- Integration tests verify location creation and goods receipt denial without their action permissions; tool custody handover denial without its project permission; and separate receipt, transfer, stock-count and adjustment action permissions.
- Site-scope regression coverage verifies Site A authority cannot be used to receive stock, transfer into Site B, count stock or create adjustments at Site B.
- Existing integration tests continue to cover inventory item permission separation from legacy inventory.manage, stock-request approval, physical issue vs approval, issue acknowledgement, tool custody handover, missing-tool investigations and stock-return acknowledgement.
- Full backend suite: **250 passed in 266.78 seconds**. Python compileall passed; alembic check reports no new upgrade operations; git diff check clean.
- No migration, production data change or Git push.

**Next:** define per-entity sync delivery permissions before adding further operational event emitters or enabling Android pull. Then measure company-sequence lock contention under realistic event volume.


## 49. Synchronisation entity-delivery policy design — 1 December 2026

Detailed design: 07_Implementation/Sync_Entity_Delivery_Policy_Design_20261201.md. SYNC-001 now has a matching implementation addendum.

- GM desktop full company replica remains intentionally company-wide under sync.replica.full, authenticated membership and registered gm_desktop device type.
- Android pull remains blocked. sync.connect is transport/device authority, not domain data permission.
- No business API currently calls record_sync_outbox_event. Current sync code is an outbox/cursor foundation, not a complete change feed.
- Before any event producer or Android pull, each entity type must have a versioned, deny-by-default registry entry with device eligibility, exact domain read permission, authoritative scope resolver, explicit field serializer, parent/child rules, tombstone policy, offline-write policy and tests.
- Android delivery is per record, based on current server-side scope. Mixed-scope records are withheld as a whole; filtering occurs before pagination.
- Payroll/compensation, medical/private employee data, credentials and security administration are excluded from Android by default. Media remains a separate transfer path.
- The current company-wide revision cursor is not a safe filtered Android cursor by itself. Android needs a per-device delivery ledger or equivalent protocol covering filtered revisions, acknowledgements, retries, permission changes, cache invalidation and snapshot recovery.
- Inbound writes require current authenticated actor permission/scope and domain validation. Client-supplied origin identity is attribution only.
- The company sequence lock cannot be meaningfully benchmarked until real business event producers exist.
- No sync code, migration or production data changed. Android remains blocked; no event producers enabled.

**Next:** implement executable registry contracts and decide the first entity-by-entity delivery policies before integrating any business outbox producer. Benchmark sequence contention only after representative event traffic exists.


## 50. Initial executable sync policy registry — 1 December 2026

- app/sync_policy.py contains initial fail-closed entries for employee and project only.
- Each declares separate sync delivery/domain read permissions, scope-kind metadata, create/update permissions and explicit payload field allowlists.
- Android delivery is explicitly disabled for both.
- Inbound schema and outbox event service reject unregistered entity types, unsupported operations, empty create/update payloads, non-string keys, null characters, nested payload values and unapproved fields.
- sync.delivery.employee and sync.delivery.project were added to the catalogue and global company_admin template, seeded into the development database and verified.
- This is only an initial entity/payload contract. Executable scope resolvers, serializers, parent/child visibility, tombstones, policy epochs, cache invalidation and per-device delivery cursors remain outstanding.
- Full backend suite: **274 passed in 280.15 seconds**. Python compileall passed; Alembic check clean; git diff check clean. No schema migration and no business event producers. Android pull remains blocked.


# 19. D4 DOCUMENT SCANNING AND QUARANTINE WORKER CHECKPOINT — 3 DECEMBER 2026

Read this section before continuing DM-014. The detailed design is in 07_Implementation/Document_Storage_and_Attachment_Design_20261203.md, sections 19–21. The broader database status is in 07_Implementation/Database_Completion_Audit.md, section 9.

## Current verified repository and database state

- Project: /mnt/DATA/Documents/Operation management software project
- Backend: 07_Implementation/Backend
- Git branch: main
- D4 implementation commit: 1a25013 Add durable quarantined document scan worker. Documentation/continuity follow-up commit: d3ff086 Record pushed D4 scan worker checkpoint. Both are pushed; current local main and origin/main point to d3ff086.
- The D4 implementation, migration, tests and design/checkpoint documentation are committed. Four untracked audit/reviewer files remain intentionally untouched and must not be staged.
- Current Alembic head and local database revision: 48ffe5c922a0.
- The new migration is applied locally.
- Full backend test suite after final stream-integrity hardening: 366 passed in 284.36 seconds.
- Python compileall passed; git diff --check passed; alembic check reports no new upgrade operations; systemd service/timer validation passed.

## Implemented in this checkpoint

- app/models/documents.py: durable DocumentScanJob and immutable DocumentScanAttempt models.
- migrations/versions/48ffe5c922a0_add_durable_document_malware_scan_queue.py: queue and attempt tables, same-company composite foreign keys, status/lease/checksum constraints, queue index and append-only attempt trigger.
- app/services/document_scan_jobs.py: idempotent enqueue, SKIP LOCKED claim, committed lease before scanning, expired-lease recovery, bounded retry/backoff, immutable attempt/audit recording, storage integrity checks and scanner outcome handling.
- The worker verifies the quarantine object before scanning and hashes the exact byte stream consumed by the scanner. Incomplete consumption or any digest/size mismatch fails closed.
- app/api/documents.py: finalisation enqueues the scan job in the same database transaction as the quarantine transition. Repeated finalisation does not duplicate jobs.
- Clean scan result only marks the scan job clean. It does not promote the file, mark the version/session verified, create a primary storage copy or enable downloads. Infected quarantine objects are preserved.
- scripts/scan_document_quarantine.py: bounded batch worker entry point.
- deploy/systemd/campops-document-scan.service and .timer: validated unit templates; not installed or enabled.
- scripts/production_database_roles.sql: document_scan_attempts added to append-only application-role restrictions.
- .env.example: documented optional ClamAV and worker settings.

## Deployment and security gates still closed

- No ClamAV daemon/client or Unix socket is installed/configured on the development host.
- No approved DOCUMENT_STORAGE_ROOT or production NAS/mount/encryption/backup arrangement is configured.
- The scan timer is not installed or enabled. The existing upload-cleanup timer also remains disabled.
- Scanner signature freshness/update policy is not approved.
- Infected-file evidence retention/legal-hold policy is not approved.
- Promotion into primary storage, verified-copy creation and authenticated download are not implemented.
- Android document/binary delivery remains disabled.

Never treat a clean scan job as a verified/downloadable document. Promotion must independently revalidate the exact digest, current scanner signature freshness, primary location health/encryption, copy the object, verify the primary copy, then transactionally create the verified copy and transition the version/session.

## Immediate next actions

1. D4 implementation is committed as 1a25013; the checkpoint correction is committed as d3ff086. Both are pushed and local main equals origin/main.
2. Preserve the four untracked audit/reviewer files. Do not stage or delete them unless the user specifically asks.
3. Next engineering slice: write a promotion workflow design and deployment decision register, keeping production implementation blocked until storage, ClamAV signature freshness and infected-evidence retention gates are explicitly resolved. Do not enable production scanning or downloads merely because the worker code exists.


## 20. D5 VERIFIED PRIMARY PROMOTION DESIGN — 3 DECEMBER 2026

- Added `07_Implementation/Document_Promotion_Workflow_Design_20261203.md`.
- Recommends a separate durable promotion queue because filesystem writes cannot be part of a PostgreSQL transaction and a crash can occur after the primary object is written but before DB state commits.
- Uses deterministic no-overwrite object keys, destination read-back verification, final revalidation under row locks, and one transaction to create the verified primary copy and transition version/session to verified.
- Covers crash recovery, mismatched pre-existing destination objects, stale scan/signature policy, mount identity, encryption, health freshness, backup, infected evidence and download authorization.
- At this design checkpoint no promotion code, migration, route, timer or production configuration had been added. This historical status is superseded by section 23.
- Five operational decisions remain open: scanner signature freshness/offline grace; primary storage mount/encryption/key custody; independent backup/recovery objectives; infected-file evidence retention/legal holds; and promotion retry/alert/manual-retry ownership.
- Next: review the design against the existing security model and decide the operational gates before any D5 implementation. Do not expose downloads or enable the scan worker.



## 21. D5 SCANNER FRESHNESS POLICY DECISION — 3 DECEMBER 2026

- Project owner approved maximum ClamAV signature database age of **48 hours** and maximum clean scan result age of **24 hours at promotion**. A result older than 24 hours requires a fresh scan.
- No offline grace and no administrative bypass. A still-fresh local database may be used while internet is unavailable; once older than 48 hours, new scans cannot approve files.
- Unknown, missing, unparsable, inconsistent or untrustworthy freshness evidence fails closed. Scanner availability/version response alone is not proof of freshness.
- Infected quarantine objects remain isolated for review and are not automatically deleted.
- The current ClamAV adapter does not yet prove the build timestamp of databases actually loaded by clamd. D5 must implement and integration-test that evidence path before promotion can succeed.
- D5 implementation may proceed in development/test. Production storage, worker activation and downloads remain blocked until the remaining deployment gates are resolved and verified.
- Detailed policy and implementation requirements: 07_Implementation/Document_Promotion_Workflow_Design_20261203.md, section 4.2 and section 9.
- The earlier sentence above saying the adapter did not yet prove the loaded database timestamp is superseded by section 22. The implementation is now present; only the real installed-ClamAV integration check remains.



## 22. D5 SIGNATURE FRESHNESS EVIDENCE IMPLEMENTATION — 3 DECEMBER 2026

- Added DocumentScanAttempt.signature_database_built_at (nullable, timezone-aware) and migration ce9a60f047df; applied to the development DB. Alembic model/schema check reported no drift.
- ClamAV adapter parses the loaded engine database version/build timestamp from VERSION output using the ClamAV engine's reported CL_ENGINE_DB_VERSION and CL_ENGINE_DB_TIME. It rejects stale (>48h), missing, malformed or future timestamps before sending a document to INSTREAM.
- VERSION and INSTREAM run on separate connections. A second VERSION check after scanning rejects a result if the engine/database identity changed during the scan.
- Timestamp is stored on the immutable scan attempt and included in the audit event.
- Full backend suite after this implementation: **370 passed in 282.30 seconds**. Targeted ClamAV scanner suite: **13 passed**. Python compileall, git diff --check, Alembic current/check passed.
- ClamAV is not installed on this development machine. Actual installed-ClamAV response/timezone integration test remains mandatory before production.
- At this scanner-freshness checkpoint production remained disabled: no storage root, promotion worker, download route or production timer was enabled. The later D5 promotion worker status is recorded in section 23.
- Detailed policy/architecture: 07_Implementation/Document_Promotion_Workflow_Design_20261203.md, sections 4.2 and 9.


## 23. D5 DURABLE PRIMARY PROMOTION WORKER — 3 DECEMBER 2026

**Status:** Development implementation complete and tested. Production remains disabled.

- Added tenant-scoped DocumentPromotionJob with durable queue state, bounded retries, lease tokens/expiry, deterministic destination key, scanner-policy version and audit events.
- Added scan generations to DocumentScanJob. A clean scan older than 24 hours, a signature database older than 48 hours, or a legacy scanner-policy version cannot promote. The worker creates a new scan generation while preserving the prior immutable attempt.
- Added immutable DocumentScanAttempt.scanner_policy_version. New attempts record the exact policy used; older attempts without it are treated as stale and rescanned.
- Added app/services/document_promotion_jobs.py: discovers only the latest clean generation, claims with SKIP LOCKED, re-verifies quarantine bytes, writes without overwrite, independently verifies the destination, revalidates all identities and freshness, then transactionally creates/updates the verified primary copy and transitions the version/session to verified.
- Crash recovery reconciles an already-existing matching destination after a failure between filesystem write and database commit. A mismatched destination is never overwritten.
- Promotion requires an injected PromotionReadinessAttestor. No production attestor exists yet; this deliberately prevents promotion until actual primary mount/encryption and independent backup readiness can be proven.
- Added migrations for promotion queue, scan generations, destination-key reconciliation across rescan generations and immutable scan-policy metadata. Current Alembic head: 08413b13f276; alembic check reports no drift.
- Regression verification: **379 tests passed** (199 in test_api.py and 180 across the remaining modules), run in two batches in 343.89 seconds combined. All nine promotion-focused tests passed.
- Full backend suite: **379 passed** (199 tests in test_api.py plus 180 tests across the remaining modules), run in two batches in 343.89 seconds combined. Promotion-focused tests: **9 passed**. ClamAV scanner suite plus scan-worker policy persistence test: **14 passed**. Python compileall and git diff --check passed.
- No promotion CLI, systemd service/timer, production storage root, backup attestor or download endpoint was created or enabled.

### Still blocked before production

1. Verify advisory `flock` lock behaviour on the selected production NAS filesystem/protocol. The provider now locks each active temporary write and the existing disabled daily upload-cleanup job removes only exact-pattern, unlocked temporary files older than 24 hours, using bounded descriptor-relative traversal and symlink/inode checks. Do not enable cleanup until NAS lock semantics are proven.
2. Install and integration-test the real ClamAV daemon/socket and verify loaded-database timestamp/timezone behaviour on the deployment host.
3. Configure and physically attest the primary NAS mount, encryption/key custody and independent encrypted backup.
4. Decide infected-evidence retention/legal holds and operational retry/alert/manual-retry ownership.
5. Only after successful promotion, implement authenticated download with current company/target/confidentiality authorization.

Keep all production scanning, promotion and download services disabled until these gates are closed. The development worker is not a production deployment.


## 24. D5 HARD-CRASH TEMPORARY-OBJECT CLEANUP — 4 DECEMBER 2026

**Status:** Development implementation complete. Production cleanup remains disabled pending NAS advisory-lock verification.

- LocalFilesystemDocumentStorage.write_atomic() now holds an exclusive advisory flock on each temporary file descriptor throughout the write and atomic finalisation.
- cleanup_stale_temporary_objects() performs bounded descriptor-relative traversal and only considers exact provider temp names (.upload- plus 32 lowercase hex characters plus .tmp), regular non-symlink files older than 24 hours. It opens candidates with O_NOFOLLOW, obtains the same exclusive lock non-blockingly, rechecks device/inode identity and age, unlinks relative to the directory descriptor and fsyncs the directory.
- The existing daily upload-cleanup script calls the sweeper with a 10,000-entry scan bound and maximum depth 16. Its systemd timer remains disabled. No production storage root or service was configured.
- Tests cover crash leftovers, exact-name filtering, symlink preservation, active locks, a genuinely paused write_atomic() call, bounded cleanup and idempotency.
- Focused storage suite: 16 passed. Full backend regression: test_api.py 199 passed; remaining modules 184 passed; total 383 passed. Compileall, git diff --check and Alembic check passed. Alembic head remains 08413b13f276.
- Seven intended tracked files changed for this slice: provider, cleanup script, storage tests, promotion design, storage design, continuity brief and progress log. Four existing untracked audit/reviewer files remain untouched and must not be staged.

**Production caveat:** verify flock semantics on the actual NAS filesystem/protocol before enabling the existing cleanup timer. If advisory locking is not reliable, use a storage-specific ownership/lease cleanup mechanism instead. No production promotion runner, backup attestor, storage root or download endpoint exists.

**Checkpoint:** committed as `2db9b88` (Add safe stale document temporary cleanup) and pushed to private origin/main. Local main and origin/main match; four pre-existing untracked audit/reviewer files remain untouched.

**Next:** plan and validate advisory-lock behaviour against the selected NAS protocol/filesystem before any cleanup timer activation. Continue backend hardening while production services remain disabled.


## 25. GM REPLICA OUTBOX COVERAGE: SITE AND DEPARTMENT — 4 DECEMBER 2026

**Status:** Site and Department create/update mutations now produce transactional GM replica outbox events. Android delivery and inbound writes remain disabled for both.

- Added fail-closed `site` and `department` entity policies with separate `sync.delivery.site` / `sync.delivery.department` and existing `sites.read` / `departments.read` permission references.
- Site and Department event allowlists contain only `code`, `name`, `description` and `is_active`. Creation emits the safe create fields; updates emit only changed approved fields. Deactivation is an update event, not a hard delete.
- Added `record_organisation_reference_sync_event()` with explicit model/entity matching and field allowlist enforcement. The shared organisation create/update routes call it after flushing the business row and before committing, so mutation and outbox event are atomic.
- Added both delivery permissions to the access-control catalogue and company-admin template. Site and Department inbound writes are explicitly disabled; Android delivery is explicitly disabled. No Android serializer, scope resolver or subscription is implied by this event-registry addition.
- Added API regression tests proving create, description update and deactivation each generate exactly one event, with entity revisions 1–3, expected field payloads and actor attribution. Added policy, disabled-Android gate and permission-catalogue tests.
- Focused validation: 2 API tests, 1 sync-policy test, 5 disabled-Android parameter cases and 1 permission-catalogue test passed. Full backend regression: `tests/test_api.py` 201 passed; remaining modules 186 passed; total **387 passed**. Python compileall, `git diff --check` and Alembic check passed; no schema drift. Alembic head remains `08413b13f276`.
- No schema migration. The existing GM full-replica outbox path remains protected by `sync.replica.full`. The event feed is still incomplete across the remaining operational domains; no local client database, bootstrap, inbound business processor, two-GM conflict authority or failover was implemented in this slice.

**Next:** broaden the transactional producer coverage carefully, prioritising company reference data and core operational entities. Keep Android disabled until each projection has a complete policy and end-to-end recovery tests. Keep webapp/finance integration deferred as agreed.


## 26. GM REPLICA OUTBOX COVERAGE: POSITION — 4 DECEMBER 2026

**Status:** Position create/update/deactivation mutations now produce transactional GM replica outbox events. Android delivery and inbound writes remain disabled.

- Added fail-closed `position` policy with `sync.delivery.position`, `positions.read`, and `positions.manage` references.
- The allowlist includes code, name, description, active state and `rain_day_eligible`. That flag is included because it is a position-level operational/pay-eligibility rule needed by the GM operational replica; no employee pay rates or compensation records are included.
- Extended the company-reference event helper to require an exact Site/Department/Position model match and serialize only policy-approved fields. Shared organisation create/update routes now emit Position events in the same transaction.
- Added the delivery permission to the access-control catalogue and company-admin template. Android delivery and inbound writes remain explicitly disabled; no Android serializer or scope resolver was registered.
- Focused tests: Site, Department and Position API event workflows **3 passed**; policy registry **1 passed**; Android-disabled gate **6 passed**; permission catalogue **1 passed**. Full backend regression: `tests/test_api.py` **202 passed**; remaining modules **187 passed**; total **389 passed**. Compileall, `git diff --check` and Alembic check passed; no schema drift. Alembic head remains `08413b13f276`.
- No migration. This extends GM outbox coverage only. Full local replica bootstrap and inbound/conflict/failover paths remain unimplemented.


## 27. GM REPLICA OUTBOX COVERAGE: CONTROLLED REFERENCE DATA — 4 DECEMBER 2026

**Status:** Reference category, stable item identity and effective-dated item-version mutations now emit transactional GM replica events. Android delivery and inbound writes remain disabled.

- Added fail-closed policies for `reference_category`, `reference_item` and `reference_item_version`, each with its own `sync.delivery.*` permission reference and `reference_data.read` / `reference_data.manage` policy.
- Category creation emits an allowlisted create event; category active-state changes emit an update event. Stable item identity creation emits a separate item event. Item versions emit append-only create events, including category/item IDs, version number, display name, description, parent ID, effective date, active state and change reason.
- Creator identity is recorded in the outbox actor metadata rather than copied into the business payload. No hard-delete or item/version update event exists. Item versions remain immutable.
- `record_reference_data_sync_event()` checks exact model/entity matching and serializes explicit fields only. Reference-data API mutations write their outbox events after flush and before the same transaction commits; item and initial version events are emitted in the same transaction as each other and the item identity.
- Added three entity-specific delivery permissions to the access-control catalogue and company-admin template. All three policies have Android delivery and inbound writes disabled; no Android serializer/scope resolver was registered.
- Focused regression: reference-data API event test **1 passed**; sync policy/model-identity tests **2 passed**; Android-disabled gate **9 passed**; permission catalogue **1 passed**. Full backend regression: `tests/test_api.py` **203 passed**; remaining modules **191 passed**; total **394 passed**. Python compileall, `git diff --check` and Alembic check passed; no schema drift. Alembic head remains `08413b13f276`.
- No schema migration. This adds reference-data events to the GM outbox feed only; local full-replica bootstrap, inbound business processing, conflict resolution and two-GM authority/failover remain outstanding.


## 28. GM REPLICA OUTBOX COVERAGE: EMPLOYMENT ASSIGNMENTS — 4 DECEMBER 2026

**Status:** EmploymentAssignment create/update/end mutations now emit their own transactional GM replica events. Android delivery and inbound writes remain disabled.

- Added `employment_assignment` policy with `sync.delivery.employment_assignment`, `assignments.read`, `assignments.manage` and explicit create/update/delivery field allowlists.
- Assignment event payloads contain stable employee/site/department/project/position IDs and start/end dates. Free-text `notes` are intentionally excluded because they may contain private details. Employee identity/visibility refresh markers remain separate events for assignment creation and site/department/project/start-date changes.
- Position-only changes now emit assignment events even though they do not change employee visibility. Notes-only changes emit no replica event. Assignment end emits an update event with the final end date.
- `record_employment_assignment_sync_event()` enforces exact model identity and the policy allowlist. Assignment create/update/end routes append events after flush and in the same transaction as the business change.
- Added `sync.delivery.employment_assignment` to the access-control catalogue and company-admin template. Android delivery and inbound writes remain explicitly disabled; no Android serializer/scope resolver was registered.
- Focused validation: assignment lifecycle/event test **1 passed**; sync policy/model-identity tests **2 passed**; Android-disabled gate **10 passed**; permission catalogue **1 passed**. Full backend regression: `tests/test_api.py` **203 passed**; remaining modules **192 passed**; total **395 passed**. Python compileall, `git diff --check` and Alembic check passed; no schema drift. Alembic head remains `08413b13f276`.
- No schema migration. This extends GM outbox coverage only; local full-replica bootstrap, inbound business processing, conflict resolution and two-GM authority/failover remain outstanding.


## 20.1 GM replica outbox producer coverage — 4 December 2026

The GM desktop change journal now has transactional producers for Site, Department, Position, controlled reference-data categories/items/versions, EmploymentAssignment, Project, ProjectSiteAssignment, ProjectDepartmentAssignment, ProjectTeamAppointment, Employee and the registered Task aggregate/history event types. Project relationship and team appointment records use explicit field allowlists; notes and assigning-user identity are excluded from payloads.

Latest producer slice validation: focused sync/policy/catalogue/API tests 15 passed; full backend suite 398 passed in 295.26 seconds; Python compileall passed; Alembic check clean; git diff check clean. No schema migration was needed.

This remains a server-side GM outbox producer milestone, not a completed offline replica engine. Remaining major work includes coverage for other operational domains and every supported mutation path, inbound business-rule processing, desktop local replica bootstrap and apply/recovery, two-GM conflict authority/failover, and eventual Android entity-by-entity delivery/client implementation. Android delivery and inbound writes remain disabled by default.


## 20.2 Inventory item catalogue sync — 5 December 2026

The GM replica registry now includes a company-wide `inventory_item` catalogue projection. Item creation appends an explicit allowlisted outbox event in the same transaction as the item and audit record. Delivery requires both `sync.delivery.inventory_item` and `inventory.items.read`; the serializer excludes creator identity and non-catalogue data. Decimal capacity/threshold values use canonical three-decimal formatting in both delta events and snapshots.

Inbound writes and Android delivery remain disabled. Item update/deactivation events are not yet covered. This does not yet synchronise locations, stock balances or movements, warehouse workflows, tool custody or reorder alerts. Full backend regression validation was running at the time this note was written; final results must be confirmed before treating the code as a verified checkpoint.


Final verification for the inventory item catalogue sync slice: **403 backend tests passed in 310.48 seconds**; Python compileall passed; Alembic check reported no new upgrade operations; `git diff --check` passed. No migration required.


## 20.3 Inventory location catalogue sync — 5 December 2026

The GM replica policy registry now includes `inventory_location`, separate from the company-wide `inventory_item` catalogue. The location resolver requires `sync.delivery.inventory_location` and then applies the existing `inventory.locations.read` company/site/project scope rules. Company grants expose all company locations; site/project grants expose only locations linked to the exact authorised site or project; locations with neither association require company scope. If both associations exist, either matching scope is sufficient, consistent with the inventory API's existing OR semantics.

Location creation appends an explicit allowlisted outbox event after flush and before commit. The projection includes stable IDs for parent/site/project relationships, code/name/type, description, active state and timestamps. Creator identity remains outbox actor metadata; stock balances and quantities are excluded. This policy covers create events only. Android delivery and inbound writes remain disabled.

Focused sync, sync-policy and access-control catalogue regression: 110 passed. Full backend regression: 406 passed in 290.06 seconds. Python compileall passed; Alembic check reported no new upgrade operations; `git diff --check` passed. No migration was required. Next work should introduce immutable stock transaction headers and lines as coherent aggregates, not loose row-level events.


## 20.4 Immutable stock movement aggregate sync — 5 December 2026

The GM replica registry now includes `inventory_stock_transaction` as a single posted header-plus-lines aggregate. All eight existing posting workflows append one event after every line is flushed and the transaction is marked posted, before the enclosing database transaction commits: goods receipt, issue, return, transfer dispatch, transfer receipt, stock-count reconciliation, stock adjustment and container reclassification. A zero-variance count with no movement transaction emits no stock event.

The exact header/line projection includes transaction code/type/status and timestamps, plus stable line IDs, item/location IDs, movement type, quantity (three decimals), unit, condition, container-state transitions and optional tool asset ID. It excludes free-text notes, supplier/source references, actor identities, source workflow document IDs and arbitrary ORM fields. A read-only ordered line relationship and shared projection helper keep snapshot/delta representation aligned.

The outbox validator now allows one explicitly registered nested field, `inventory_stock_transaction.lines`, only for trusted outbox serialization. It requires a non-empty array of line objects with the exact approved field set. Other nested values remain prohibited. Inbound writes remain disabled.

Delivery requires the dedicated transaction delivery feature gate, company-level `inventory.items.read`, and `inventory.stock.read` at every non-null source/destination location on every line. A transaction is withheld as a whole if any endpoint is outside the receiver's current company/site/project scope. Only posted transactions with at least one line are selectable.

Validation: focused stock transaction policy tests 3 passed; full backend suite 409 passed in 332.69 seconds; Python compileall passed; Alembic check clean; `git diff --check` passed. No migration required. Android delivery remains disabled. Source workflow documents, reservations, reorder alerts, tool asset records and custody investigations still require separate event contracts.


## 20.5 Reusable tool custody and missing-tool replica coverage — 5 December 2026

The GM replica registry now includes four tool entities: `inventory_tool_asset`, `inventory_tool_event`, `inventory_tool_custody_handover` and `inventory_tool_missing_investigation`. Each has a separate `sync.delivery.*` gate; all remain `android_enabled=False` and `inbound_enabled=False`.

The explicit asset projection contains stable item/asset identity, serial number, current location or project/custodian, condition/status and timestamps. Append-only event projections preserve issue/return/handover/missing/recovery/loss history and stable source IDs. Handover records carry the complete ordered tool-line snapshot. Missing investigations carry lifecycle state and stable custody references. Free-text notes/reasons/resolution text and actor/reporter/resolver identities are excluded from business payloads; the authenticated actor remains in outbox metadata.

Tool assets follow the current API visibility boundary: location scope while physically stored, project scope while issued/missing, and company scope when neither location nor project is set (including retired assets). Historical tool events follow the current asset's visibility. Handovers and missing investigations follow exact project scope. Delivery requires both the entity-specific feature permission and `inventory.tools.read`.

The existing database triggers remain the authority for tool custody state and append-only event creation. The API now captures the resulting DB-generated event and asset snapshot into the outbox in the same transaction for registration, issue, return, handover acknowledgement, missing report and investigation resolution. Handover create/acknowledge/cancel and investigation create/resolve also emit parent lifecycle events. The outbox does not commit independently.

Existing company-owned `company_admin` roles are granted the new sync delivery feature gates only when they still possess `users.manage`, `roles.manage` and `sync.connect`; ordinary/custom roles are not widened. The global admin template contains all entity-specific delivery permissions.

Focused access-control, policy and sync regression: **117 passed**. Full backend regression: **413 passed in 367.66 seconds**. Compileall passed; Alembic check clean; `git diff --check` clean. No migration was required.

This covers only the currently implemented tool lifecycle. No repair/retirement route was added, and separate investigation progress notes are not replicated. Android delivery, inbound writes, local desktop replica installation and two-GM conflict/failover remain disabled/unimplemented. The full database replica remains exclusive to the two GMs.


## 20.6 Internal stock request aggregate and approval lifecycle — 5 December 2026

The GM replica registry now includes `inventory_stock_request`, delivered as an ordered header/line aggregate. The entity has its own `sync.delivery.inventory_stock_request` feature gate and uses `inventory.requests.read` for record scope. Requests with `project_id` follow exact project permission; requests without a project require company-scoped permission, matching the existing stock-request API helper.

The safe projection includes request code, requester employee ID, project/project-location IDs, requested/needed timestamps, status, approval timestamp and ordered lines containing item ID, requested/approved quantity, unit and container state. It deliberately excludes free-text purpose, line technical specification, approval notes, creator user ID and approver user ID. The actor remains in outbox metadata.

The event lifecycle is create, submit, decision (approved/partially approved/rejected), and full fulfilment. Decision events carry the complete approved line set under an exact nested allowlist. The outbox validator now applies exact nested allowlists to create and update events; update events may omit an unchanged nested collection. Stock transaction lines now carry `stock_request_line_id`, allowing the two GM replicas to derive partial fulfilment from the immutable posted stock journal. When all approved quantities are fulfilled, the request's `fulfilled` status event is appended after its stock transaction and any related tool custody events in the same transaction.

No cancellation route, direct request-line edit route, inbound request writes or Android delivery was added. The entity remains GM-only. No migration was required.

Focused access-control, policy, sync and stock/tool API workflow: **119 passed**. Full backend suite: **414 passed in 377.79 seconds**. Compileall, Alembic check and diff check clean.


## 20.7 Document scan queue test isolation — 7 December 2026

The document scan claim and one-job worker functions accept optional `company_id` and `document_version_id` filters. Both candidate selection and stale-lease recovery apply those filters. API tests use both values to keep a bounded run on the exact document version under test, avoiding same-company queue interference. The normal production worker omits both filters and continues to process the shared queue globally. No migration or production worker configuration change was required.

Validation: all 16 document scan/promotion API tests passed; full backend suite **418 passed**; compileall, Alembic check and diff check clean.

## 20.8 Stock reservation lifecycle replica coverage — 7 December 2026

The GM replica registry now includes `inventory_stock_reservation` with a separate feature gate and location-scoped `inventory.reservations.read` resolver, matching the inventory API's reservation visibility boundary. Its safe projection includes reservation/request-line/item/location/project IDs, quantity, unit, condition, container state, status and reservation/release timestamps. It excludes release reason and creator/releaser identities.

Reservation create and release routes now append transactional create/update events. When an issue consumes the full outstanding reserved quantity, the posted stock transaction event is appended first and the reservation `fulfilled` status update follows in the same transaction. Partial fulfilment is derived from the immutable stock journal: stock transaction line projections and their exact nested allowlist now include `reservation_id`, allowing each issue movement to be reconciled to its reservation. No mutable quantity counter was added.

The entity remains `android_enabled=False` and `inbound_enabled=False`. Existing company-admin copies receive its `sync.delivery.*` feature gate through the existing administrator-only seeding rule; ordinary/custom roles are not widened. No schema migration was required.

Validation: focused access-control/sync-policy/sync suites **119 passed**; API suite **203 passed**; remaining backend suite **212 passed**; combined **415 passed**. The final reservation workflow rerun passed **1 test**. Compileall, Alembic check and diff check passed.

Next: add stock issue and return source-document lifecycle projections/events, retaining the immutable posted stock transaction as quantity authority. Keep source-document notes and actor identities out of the replica payload. Android delivery and inbound writes remain disabled; desktop replica bootstrap/apply/recovery and two-GM conflict/failover are still unimplemented.



## 20.9 Stock issue and return source-document replica coverage — 7 December 2026

The GM replica registry now includes inventory_stock_issue and inventory_stock_return, each with a separate delivery feature gate and the existing location-scoped inventory.issues.read / inventory.returns.read permission boundary.

Issue creation publishes the issue identity, request/location/recipient references, issue timestamp, linked posted stock transaction and status in the same transaction as the business workflow. Employee acknowledgement publishes a status/timestamp delta. Return creation publishes the complete ordered header/line aggregate, followed by posted and acknowledged lifecycle deltas. Return lines preserve the original issue transaction-line reference, item, quantity, unit, return condition, resulting stock condition and container state.

The issue and return projections exclude free-text notes, acknowledgement text and actor user IDs. Stable employee references required to identify the issue recipient and return parties remain. Return delivery is location-scoped and loads the complete line aggregate. Exact nested outbox allowlists prevent arbitrary line data from entering the event payload.

Reservation, issue and return update events include updated_at. The immutable posted stock journal remains the physical quantity authority. Stock transaction lines link to reservation IDs; return lines link to the original issue movement lines. Each source-document event is appended before its enclosing transaction commits.

All three entities remain android_enabled=False and inbound_enabled=False. No schema migration was required.

Validation: full backend suite **415 passed in 374.70 seconds**; post-review focused sync-policy and stock/request/reservation/issue/return API regression **92 passed in 60.22 seconds**; compileall, Alembic check and git diff --check passed.

Still outstanding: stock transfer source-document lifecycle coverage, reorder threshold/alert sync, GM desktop replica bootstrap/apply/recovery, and two-GM conflict/failover authority. Android delivery and inbound writes remain disabled.


## 20.10 Stock transfer, receipt and discrepancy replica coverage — 7 December 2026

The replica registry now covers three separate transfer workflow entities: `inventory_stock_transfer`, `inventory_stock_transfer_receipt`, and `inventory_stock_transfer_discrepancy`. All use the `inventory.transfers.read` domain grant and a fail-closed scope query that requires visibility of both source and destination locations. Receipt/discrepancy records are joined through their company-bound parent transfer; no client-supplied transfer relationship can widen scope.

Transfer create events carry the complete ordered draft dispatch plan. Dispatch creates the immutable stock transaction event before the transfer's `in_transit` delta. Each posted arrival creates a complete immutable receipt aggregate and then updates the parent transfer state. Discrepancy create events include coded reason and line-level loss quantities but exclude free-text details and notes. Review, close and cancellation are allowlisted lifecycle deltas. The transfer receipt and discrepancy projections omit user actor IDs; employee references are retained only where they describe the operational person involved.

The stock movement projection now carries source-document line links for reservations, returns, transfers and transfer receipts: `reservation_id`, `return_line_id`, `transfer_line_id`, and `transfer_receipt_line_id`, alongside the existing `stock_request_line_id`. This avoids ambiguous reconciliation when an item occurs on multiple source lines.

Android delivery and inbound writes remain disabled. No schema migration was required. Validation: full backend suite **416 passed** (203 API + 213 other); after the final cross-reference adjustment, sync-policy **90 passed** and the two complete inventory API workflows **2 passed**. Compileall, Alembic check and diff check passed.

Next: design the GM desktop replica bootstrap, durable apply journal, idempotent incremental apply, cache invalidation, snapshot/delta recovery and explicit two-GM offline conflict/failover authority before enabling client sync behavior.


## 20.10 Stock transfer and discrepancy replica coverage — 7 December 2026

The GM replica registry now includes inventory_stock_transfer, inventory_stock_transfer_receipt and inventory_stock_transfer_discrepancy. Each entity has its own delivery feature gate and uses inventory.transfers.read. Transfer, receipt and discrepancy resolvers require current visibility of both the parent transfer's source and destination locations.

Transfer creation publishes the complete ordered line plan and draft status. Dispatch publishes the posted immutable stock transaction and then the transfer dispatch-state delta. Each physical arrival is a separate posted receipt aggregate, followed by the parent transfer's updated status. Partial receipts remain distinct records. Independently reviewed discrepancies publish their line-level quantity-lost evidence and status transitions; closure also publishes the resulting transfer status. No transfer cancellation route exists.

Projections exclude free-text transfer/receipt/discrepancy notes, discrepancy reason details, cancellation reason and actor user IDs. Stable employee references required for dispatch/receipt/reporting remain. Transfer, receipt and discrepancy nested line schemas use exact outbox allowlists.

The immutable stock transaction line projection and nested allowlist now include transfer_line_id and transfer_receipt_line_id. This preserves exact links from dispatch movements to transfer lines and from receipt movements to the physical receipt lines. Posted stock transactions remain the quantity authority.

All source-document outbox events are appended before the corresponding business transaction commits. The transfer and discrepancy resolvers withhold the complete record if either physical endpoint is outside the receiving GM's current location scope. All three policies remain android_enabled=False and inbound_enabled=False. No schema migration was required.

Validation: focused access-control/sync-policy/sync registry and end-to-end transfer regression **122 passed**; full backend suite **417 passed in 434.57 seconds**; compileall, Alembic check and git diff --check passed.

Remaining inventory replica work includes stock counts, adjustments, container reclassification and reorder thresholds/alerts. The GM desktop replica bootstrap/apply/recovery engine and two-GM conflict/failover authority remain unimplemented. Android delivery and inbound writes remain disabled.



## 20.11 Goods receipt and stock control replica coverage — 7 December 2026

The GM replica registry now includes six location-scoped control/source entities: `inventory_goods_receipt`, `inventory_stock_count`, `inventory_stock_adjustment`, `inventory_container_reclassification`, `inventory_reorder_threshold`, and append-only `inventory_reorder_alert_acknowledgement` events. Each has its own delivery feature gate and existing read permission.

Goods receipts publish complete ordered header/line aggregates and posting lifecycle deltas. Stock counts publish captured system and physical quantities; line corrections publish a complete revised line set; review, post and cancel publish status/timestamp deltas. Stock adjustments publish coded reason and directional quantity lines with independent review/post/cancel transitions. Container reclassification publishes whole-drum full-to-empty state changes and review/post/cancel transitions without implying any measured residual fuel volume.

Reorder thresholds are delivered as location-scoped control records. Low-stock alert detection and resolution are derived from the local stock ledger and threshold state; the only separately synchronized alert event is a human acknowledgement. This keeps computed alert state from becoming a second stock authority.

The immutable stock transaction line projection and exact nested allowlist retain goods-receipt, stock-count, stock-adjustment and container-reclassification line links, in addition to the existing stock-request, reservation, return, transfer and transfer-receipt links. Posted stock transactions remain the quantity authority. All source/control events are appended in the same transaction as their underlying operation. Projections exclude free-text notes, discrepancy/reason details and actor user IDs where those are not operationally required. No schema migration was required.

Document scan test/administrative runs can be bounded by company and document version; the normal worker leaves both filters unset and retains shared-queue behavior.

Validation: full backend suite **418 passed in 329.91 seconds**; API suite **203 passed**; focused access-control/sync-policy/sync registry regression **122 passed**; document scan/promotion regression **16 passed**; compileall, Alembic check and diff check clean.

Remaining work is the GM desktop replica bootstrap/apply/recovery engine and explicit two-GM conflict/failover authority. Android delivery and inbound writes remain disabled until the desktop replica and business-rule/conflict contracts are implemented and validated.


## 20.12 GM desktop replica snapshot bootstrap — 7 December 2026

Design and implementation details are in `07_Implementation/GM_Desktop_Replica_Protocol_Design_20261207.md`. The backend now has a GM-only staged snapshot API separate from the Android filtered feed. It requires an active `gm_desktop` registration bound to the current membership and `sync.replica.full`; Android devices cannot call it. The snapshot is built in one PostgreSQL `REPEATABLE READ` transaction, stored as immutable ordered pages, hashes a canonical manifest, includes each entity's projection schema version and current entity revision from the same MVCC view, and only activates the company delta cursor after exact acknowledgement. The snapshot includes inactive historical projects. A post-snapshot mutation remains a later delta, verified by an end-to-end test.

The common sync model registry now covers all 38 registered policy entities. The ten previously missing scope resolvers and privacy-filtered serializers are implemented. GM snapshots use the safe canonical projections and required company-level entity delivery/read grants; missing authority fails closed. Migrations `b9e3d4c6a721` and `c2a4d8e7f901` add `schema_version` and `entity_revision` to snapshot items and invalidate older staged snapshots with previous manifest formats.

Validation: API suite **203 passed**, other backend tests **220 passed**, total **423 passed**; compileall, Alembic check and diff check clean. The migration is applied locally.

This is a server-side bootstrap milestone only. There is still no Linux/macOS local replica database or client apply engine, no complete inbound business processor, and no full two-GM conflict-resolution/failover workflow. Android delivery and inbound writes remain disabled. Next: implement durable local storage, atomic snapshot installation, contiguous/idempotent delta application, and acknowledgement only after local durable commit.


## Latest verified checkpoint — 7 December 2026

- Repository: `main`, latest pushed implementation commit `f20bcfa` (`Include entity revisions in GM snapshot baseline`) before the corrective commit recorded below.
- GM server snapshot bootstrap is implemented for all 38 registered sync entities, including per-item schema and entity revisions captured in the same repeatable-read view as the company revision.
- Latest complete backend validation before the source correction: API 203 + non-API 220 = **423 passed**. Alembic head/current: `c2a4d8e7f901`.
- A follow-up source-only correction removes duplicate `entity_revision` declarations from the outbox ORM model and response schema. It restores the original required no-default ORM mapping and adds a regression test. `tests/test_sync.py`: **27 passed**; Alembic check clean; no migration required.
- Desktop Commander is connected to `Nick-arch` (version 0.3.5). Its account usage indicator reported 93% of this month's allowance during this session; batch future remote work efficiently.
- Four untracked audit/review text files under `07_Implementation/` were present before this correction. They are deliberately untouched and must not be staged or deleted without inspection and an explicit reason.
- Immediate next milestone: Phase B local GM replica engine. Design/implement SQLite staging and atomic install, durable apply journal, contiguous revision enforcement, idempotent event replay, and acknowledgement only after durable local commit. Encryption at rest remains a mandatory release gate; do not call a plaintext prototype production-ready. Android delivery and inbound business writes remain disabled.


## Latest checkpoint — 7 December 2026, Phase B local replica foundation

- Latest pushed backend correction: `ca934c5` (`Fix duplicate sync entity revision declarations`).
- New uncommitted work now committed separately: cross-platform local replica storage foundation under `07_Implementation/Replica_Engine/`.
- Features: fixed-page snapshot staging, canonical SHA-256 manifest verification, atomic install, explicit snapshot-ack state, transactional delta journal/projection/cursor, contiguous company/entity revisions, exact replay idempotency, partial patch merge, tombstones, strict schema allowlist, fail-closed SQLCipher production open.
- Validation: 441 backend+replica tests passed before the final extra page-envelope metadata guard; current replica-engine tests: 18 passed. Compile checks, `git diff --check`, and Alembic check clean (`No new upgrade operations detected`). No migration.
- Not production-ready: no SQLCipher driver currently installed; OS key-store integration, encrypted backups, typed operational projections, aggregate validation, HTTP transport and desktop UI remain outstanding. The test-only standard SQLite adapter must never be used for company data.
- Four pre-existing untracked audit/review text files remain untouched and must not be staged or deleted without inspection.
- Desktop Commander usage: 94% consumed, 6% remaining on current monthly allowance; resets 1 January 2027 00:00 UTC. Batch remote operations.
- Next: populate and test the full approved entity/schema registry from backend policy definitions, add domain-aware payload/reference validators, then select/package SQLCipher and OS key-store adapters before transport/UI integration.


## 7 December 2026 — Schema registry follow-up

- Added `camp_replica.schema_registry.SUPPORTED_ENTITY_SCHEMAS` for all 38 GM delivery entities, currently schema version 1 each. Direct comparison against backend `SYNC_ENTITY_POLICIES` passed exactly (38/38).
- Replica engine suite now **19 passed**. This is a static version compatibility gate; per-entity payload validators and aggregate/relationship validation are still required.
- Latest repository commit before this follow-up: `706fd8f`; registry follow-up is pending its own commit/push.


---

# Latest checkpoint — 13 December 2026

## Inventory issue/return integrity
- PR #8 now locks overlapping selected tool assets in stable primary-key order, then reconstructs the asset list in the storekeeper's submitted order before writing issue movement lines.
- Its regression test deliberately submits tool IDs in reverse primary-key order and verifies the exact movement-line mapping and later return conditions by asset identity.
- Final clean GitHub Actions run #49040930727 passed **426 backend tests, zero failures** on PostgreSQL 18 / Python 3.14, with database safety checks enabled. Temporary diagnostic logging was removed before the clean run.
- PR #8 head: `b75376f5d1fc0859dc88743369e25651d8b1a608`. Ready for review, not merged.

## Diagnostic and verification branch status
- Diagnostic PR #7 was closed as superseded; its branch/history remains preserved.
- `verify/inventory-safety-batch` diverges from `main` in commit history, but the inventory API, stock-return safeguard migration, API tests and inventory authorization tests are identical. Its only material difference is an older CI workflow. Do not merge the branch wholesale.

## GM replica SQLCipher integration
- PR #9 pins `rotki-pysqlcipher3==2026.12.1` with SHA-256 hashes for the five CPython 3.14 standard-ABI platform wheels. The release bundles SQLCipher 4.21.0 and OpenSSL 3.5.10 and imports as `sqlcipher3`.
- Hash-pinned CI run #49039808252 passed on Linux x86_64, Linux ARM64, macOS Apple Silicon, macOS Intel and Windows x86_64. Every platform passed **99 tests** and confirmed SQLCipher 4.21.0.
- **Platform-scope clarification (2 January 2027):** the above result belongs to the earlier dependency integration and does not establish support for the current Replica_Engine, which now pins `sqlcipher3==0.6.5`. The current engine imports POSIX-only `fcntl`, relies on POSIX file-lock/permission behaviour, has no approved Windows key-store backend, and its current CI matrix excludes Windows. DEC-083 remains confirmed: Windows is a first-class desktop target. Windows packaging and release are blocked until a native locking/ACL adapter, approved Windows key-store backend, and Windows import/concurrency/encryption CI coverage are implemented.
- Integration coverage verifies ciphertext-at-rest, correct-key persistence, wrong-key rejection and invalid-key rejection.
- PR #9's backend workflow on its current, uncorrected `main` base reproduced the inventory ordering failure fixed by PR #8. PR #9 itself does not change backend code. Re-run backend validation after PR #8 is integrated.
- No production replica is enabled. OS credential-store adapters, secure device credential handling, encrypted backup/restore, key rotation/recovery, typed relational projections, aggregate validation, authenticated transport and end-to-end offline testing remain outstanding. Android delivery and inbound business writes remain disabled.

## Current review state
- `main`: `d2ec7db0cc874d0785adbc2c3a8bf41434fc2b03`.
- PR #8: `b75376f5d1fc0859dc88743369e25651d8b1a608`, ready for review, final clean backend CI green, unmerged.
- PR #9: `977ca502f42a838b2cba64580150e52fdcc48271`, draft, hash-pinned SQLCipher matrix green, unmerged; backend check awaits PR #8 integration.
- No production database, production data or production configuration was changed.

**Immediate next action:** Wait for the user's explicit merge decision on PR #8. After it is integrated, rebase and revalidate PR #9 against the corrected main branch. Then implement OS credential-store and encrypted backup/recovery design before enabling local GM production replicas.

---

# Latest checkpoint — 15 December 2026, GM Replica cross-document validation

- Active development branch: `fix/gm-sync-event-contracts`. Do not merge to `main` before the planned January 2027 review and verification window.
- The Replica Engine enforces source-backed cross-document relationships for stock returns, transfer dispatch and receipts, tool custody events, stock requests/reservations/issues, transfer discrepancy/confirmed-loss records, container reclassification, goods receipts, stock counts and standalone stock adjustments.
- The durable reference index and cross-document validators run within the local SQLite transaction during snapshot installation, local-store upgrades and relevant delta application. Explicitly pending references remain deferred where delivery order or permission scope can legitimately withhold targets.
- Transfer validation also recomputes cumulative posted receipt plus confirmed-loss quantities per dispatched transfer line, rejects totals above dispatched quantity, permits exact equality, and defers aggregate checking for a transfer while a required transfer-line reference is explicitly pending. Fractional confirmed-loss quantities are rejected for items whose declared stock method is `full_empty_containers`.
- Latest user-pulled code commit at this checkpoint: `8040b66` (corrected pending nested-reference test fixture). Documentation commits follow it on the same development branch.
- After pulling `8040b66`, the user locally verified the six focused modules covering transfer cross-document validation, general cross-document validation, reference registry, reference validation, reference index and store: **101 passed in 0.31s**. This is a focused run, not a claim that the entire Replica Engine suite was run.
- The two SQLCipher-dependent modules, `tests/test_backup.py` and `tests/test_sqlcipher_integration.py`, were not part of this focused run. Earlier separate multi-platform SQLCipher CI evidence remains recorded above.
- History-wide totals requiring complete ledger history, scope-withheld records, and actor/user checks whose identities are not delivered remain explicitly outside the validator's claims. Production delta sync remains disabled.
- No backend migration, PostgreSQL schema, production database, production data or production configuration changed. No merge to `main` was made.
- Project Progress Log and GM Replica Entity and Reference Inventory now record the cumulative transfer invariant and the 101-test focused verification result.

**Next:** Continue a source-backed audit of remaining warehouse document lifecycle invariants. Inspect backend triggers, delivery projections and reference visibility before adding checks; preserve pending-reference semantics and avoid history-wide arithmetic without proven completeness/order guarantees. Keep changes on the active development branch and request local verification in coherent batches.
