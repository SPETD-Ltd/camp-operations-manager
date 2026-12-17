
# Camp Operations Manager
# Project Progress Log

**Document ID:** PROG-001  
**Version:** 0.2  
**Status:** Working document  
**Created:** 22 November 2026  
**Last updated:** 22 November 2026

---

## 1. Purpose

This log records the progress of the Camp Operations Manager project.

It provides a chronological record of:

- Work completed.
- Documents created and reviewed.
- Requirements and decisions consolidated.
- Architecture work still outstanding.
- Field validation and operational feedback.
- Testing and implementation milestones.
- Important changes to project direction.

This document records project progress. It does not replace the Requirements Register, Decision Register or Open Questions Register.

## 2. Project status overview

| Area | Current status |
|---|---|
| Overall project | Architecture consolidation |
| Project directory structure | Created |
| Project README | Initial working draft complete |
| Requirements Register | Initial working draft complete |
| Decision Register | Initial working draft complete |
| Progress Log | Version 0.2 |
| Open Questions Register | Initial working draft complete |
| Architecture review | Beginning |
| Data model consolidation | Pending |
| Module specifications | Existing requirements to be consolidated |
| Technical stack selection | Pending |
| Application development | Not started |
| Field validation | Ongoing operational discovery |
| Production deployment | Not started |

## 3. Completed work

### 22 November 2026 — Project documentation structure

**Status:** Completed

Created the main project directory:

`Operation management software project`

Created the documentation structure covering:

- Project control.
- Architecture.
- Shared data model.
- Operational modules.
- User experience and design.
- Reports and manuals.
- Testing and field validation.
- Future implementation.
- References.
- Archive.

The directory structure was checked using the Linux filesystem.

### 22 November 2026 — README

**Status:** Completed — Working Version 0.1

Created the main project README.

It records:

- Project purpose.
- Core architecture principles.
- Supported platforms.
- Planned operational modules.
- User experience requirements.
- Infrastructure and security direction.
- Development philosophy.
- Initial scope boundaries.
- Documentation organisation.
- Project governance.

The document was saved and checked in the project directory. An initially incomplete copy was replaced with the complete version.

### 22 November 2026 — Requirements Register

**Status:** Initial working draft completed

Created the first consolidated requirements register.

It covers:

- Overall system architecture.
- Infrastructure and security.
- Company and organisational structure.
- Employees and workforce.
- Attendance and payroll.
- Projects and planning.
- Machinery and workshop.
- Inventory and purchasing.
- Communications and reporting.
- Dashboards and user experience.
- Safety and facilities.
- Contractors.
- Implementation and testing.
- Deferred future capabilities.

The register remains subject to detailed consistency and completeness review.

### 22 November 2026 — Decision Register

**Status:** Initial working draft completed

Created the first consolidated decision register.

It records the established architectural and operational direction, including:

- One company-wide system.
- Central authoritative database.
- Complete local management replicas.
- Offline-first operation.
- Secure infrastructure and backups.
- Shared employee identity and data.
- Organisational roles and authority.
- Project and workforce management.
- Machinery and workshop responsibilities.
- Inventory and purchasing boundaries.
- Communications and reporting.
- Dashboard and interface principles.
- Development and transition approach.

Open and provisional technical matters remain explicitly identified.

### 22 November 2026 — Progress Log

**Status:** Version 0.2

Created and updated this chronological progress record.

### 22 November 2026 — Open Questions Register

**Status:** Initial working draft completed

Created the first consolidated open questions register.

It separates genuinely unresolved matters from established working decisions.

It covers:

- Architecture and infrastructure.
- Data model and organisational structure.
- Employees, attendance and payroll.
- Projects and workforce.
- Machinery and workshop.
- Inventory and purchasing.
- Communications and user experience.
- Safety and facilities.
- Future financial management and integrations.

The register identifies matters requiring technical validation, legal confirmation, operational review or future decisions.

## 4. Current work

### Architecture consolidation

**Status:** Beginning

The immediate objective is to consolidate the accumulated operational requirements and architectural discussions into a coherent, internally consistent project specification.

The work must identify:

- Confirmed business requirements.
- Confirmed architectural decisions.
- Technical recommendations requiring validation.
- Unresolved questions.
- Dependencies between modules.
- Risks and possible contradictions.
- Matters requiring field validation.

### Foundational project-control documentation

**Status:** Initial set completed

The five foundational documents are:

1. `README.md`
2. `Requirements_Register.md`
3. `Decision_Register.md`
4. `Progress_Log.md`
5. `Open_Questions_Register.md`

All five have been created and checked by the project owner.

They are initial working documents, not a final approved specification.

## 5. Next planned work

1. Create the Architecture Overview.
2. Consolidate the overall system architecture and component relationships.
3. Review the central server and local management replica design.
4. Define the offline operation and synchronisation architecture.
5. Consolidate security, access control and administration requirements.
6. Review the shared company data model and module boundaries.
7. Review deployment requirements across Linux, macOS, Android and web.
8. Cross-check the architecture against the Requirements and Decision Registers.
9. Update the Open Questions Register as technical questions are answered or discovered.
10. Proceed to detailed module specifications only after the architectural foundations are sufficiently clear.

## 6. Development status

No new application code has been written for Camp Operations Manager.

No production server has been installed or purchased.

No changes have been made to the existing attendance and payroll tools as part of this project.

The current phase is documentation, architecture consolidation and operational validation.

## 7. Important project constraints

The following constraints remain in force:

- Existing attendance and payroll tools must remain untouched.
- No premature application coding before architecture agreement.
- No unnecessary operating-system or laptop configuration changes.
- No production deployment before proper testing.
- No confidential company data in public repositories.
- Both General Managers must retain complete company database replicas.
- Linux and macOS remain first-class desktop platforms.
- Offline operation and safe synchronisation are foundational.
- Operational procedures must guide software design, not the other way around.
- The finished system must be maintainable and transferable.

## 8. Progress update format

Future progress entries should use this structure:

### Date — Work description

**Status:** Completed / In progress / Blocked / Deferred

**Work performed:**

Brief description of the work completed.

**Result:**

What was produced, verified or learned.

**Outstanding matters:**

Remaining work, dependencies or questions.

**Related references:**

Relevant requirement IDs, decision IDs, documents or test references.

## 9. Project history and version control

This log is chronological.

Older entries must not be silently rewritten to make historical progress appear different.

Corrections and changes should be recorded as new entries.

A completed document does not automatically mean the underlying architecture has been approved.

A completed design does not automatically mean the software has been implemented or tested.

---

**End of Progress Log — Version 0.2 Working Draft**

**Save location:**

`00_Project_Control/Progress/Progress_Log.md`

**Review note:** This version records completion of the five initial project-control documents and the start of architecture consolidation. The architecture itself has not yet been formally approved.


## 29 November 2026 — Project continuity and implementation status correction

**Status:** Completed — Continuity brief created; historical status correction recorded.

**Work performed:**

Created `00_Project_Control/Project_Continuity_Brief.md` as the primary context-recovery document for future development sessions.

Reviewed the complete original Progress Log and reconciled its historical status with the subsequently implemented backend.

The original 22 November entry stating that application development had not started has been retained unchanged as a historical record. It is no longer an accurate description of the current project state.

**Result:**

The project now has a single consolidated handover document covering:
- Project purpose and current business context.
- Organisational and operational rules.
- Architecture and infrastructure direction.
- Data model review status.
- Requirements, decisions and open questions.
- Backend implementation and security foundations.
- Test, Git and database migration position.
- Development environment and backup arrangements.
- Outstanding technical risks.
- Working method and immediate restart instructions.

Live Git inspection confirmed:
- Branch `main`.
- HEAD `cd8419c`, matching `origin/main`.
- Database migration `b7c41e9a2d60` at head.
- Untracked review documents and backup artifacts remain present and must be preserved.

The last recorded full backend test result was 192 passing tests. This result is recorded as the last known result and must be reverified when implementation resumes.

**Outstanding matters:**

- Continue reviewing the remaining data model documents.
- Continue architecture consolidation and resolve foundational synchronisation questions.
- Reconcile logical data models against the actual backend.
- Re-run backend tests when resuming implementation.
- Keep the continuity brief updated at the end of each substantial work session.

**Related references:**

- `00_Project_Control/Project_Continuity_Brief.md`
- `00_Project_Control/Requirements/Requirements_Register.md`
- `00_Project_Control/Decisions/Decision_Register.md`
- `00_Project_Control/Open_Questions/Open_Questions_Register.md`
- `00_Project_Control/Progress/Progress_Log.md`

## 29 November 2026 — Coordinated project, workforce and scheduling ownership review

**Status:** Completed — Documentation ownership boundaries corrected; validation pending.

**Work performed:**

Reviewed the overlapping responsibilities in:
- DM-001 — Core Data Model and Entity Architecture.
- DM-003 — Projects, Work Assignments and Organisational Structure.
- DM-019 — Workforce Planning, Skills Allocation and Resource Availability.
- DM-020 — Operational Scheduling, Work Planning and Task Management.

Established a single authoritative home for each concept:

- DM-001 describes common identities and high-level relationships.
- DM-003 owns project identity, locations, lifecycle, project-team appointments and project-level governance.
- DM-019 owns workforce requirements, availability, allocations, transfers, split-day periods and allocation history.
- DM-020 owns operational plans, stages, activities, tasks, task accountability, scheduling, progress and execution.

Clarified the distinction between project-team appointments, workforce allocations and task accountability. Clarified that planned allocations are not actual attendance.

**Result:**

The four documents were revised together to remove competing ownership claims while retaining their distinct responsibilities and cross-model relationships.

DM-003's development sequence, validation rules, outstanding matters and acceptance criteria were aligned with the specialist ownership of DM-019 and DM-020.

The continuity brief now records the ownership map and the previously known backend baseline.

**Implementation impact:**

Documentation-only. No backend source, database schema, migration, API or application behaviour was changed.

**Outstanding matters:**

- Inspect the complete documentation diff.
- Run `git diff --check`.
- Search for obsolete ownership claims across all four documents.
- Review the revised sections for consistency and ensure no requirements were lost.
- Reverify backend tests when implementation resumes.
- Decide whether the four documents are ready for a broader cross-model review.

**Related references:**

- DM-001.
- DM-003.
- DM-019.
- DM-020.
- `00_Project_Control/Project_Continuity_Brief.md`.
- `00_Project_Control/Progress/Progress_Log.md`.

## 29 November 2026 — Ownership review validation checkpoint

**Status:** Targeted validation completed; full diff review remains outstanding.

**Validation performed:**

- Inspected the revised DM-003 project-plan and workforce-allocation boundaries.
- Inspected the replacement DM-003 project progress, delay, suspension, completion and closeout section.
- Confirmed the continuity ownership map is inside the brief and the end marker is the final content.
- Ran the ownership consistency search across DM-001, DM-003, DM-019 and DM-020. No obvious contradictory ownership claims were identified.
- Ran `git diff --check`; no whitespace or patch errors were reported.

**Confirmed ownership distinctions:**

- DM-003 retains project-level governance, project-team appointments, financial estimates, formal project suspension/resumption and project closeout.
- DM-019 remains authoritative for workforce requirements, availability, allocations, transfers, split-day periods and allocation history.
- DM-020 remains authoritative for operational plans, revisions, stages, activities, tasks, task accountability, schedules and detailed execution history.
- Project-level progress summaries do not replace detailed operational progress records.
- Planned workforce allocation remains distinct from actual attendance.

**Implementation impact:** Documentation-only. No backend source, database schema, migration, API or application behaviour was changed. No files were staged or committed.

**Remaining work:**

- Inspect the complete diff of all four data-model documents and the Progress Log.
- Resolve any remaining omissions or inconsistencies found during that review.
- Then decide whether the four models are ready for broader cross-model review.
- Reverify backend state and tests when implementation resumes; the previously recorded 192 passing tests remain a last-known result, not a newly verified result.

**Related references:** DM-001, DM-003, DM-019, DM-020 and the Project Continuity Brief.

## 29 November 2026 — Full documentation diff review completed

**Status:** Completed — Full targeted diff review and requirement-coverage corrections completed; broader cross-model review remains.

**Documents reviewed:**
- DM-001 — Core Data Model.
- DM-003 — Projects, Work Assignments and Organisational Structure.
- DM-019 — Workforce Planning, Skills Allocation and Resource Availability.
- DM-020 — Operational Scheduling, Work Planning and Task Management.
- Progress Log and Project Continuity Brief.

**Review findings and corrections:**
- Confirmed that project identity, project locations, lifecycle, priority, project-team appointments, handovers and project-level governance remain with DM-003.
- Corrected residual DM-003 introductory and principle wording that implied it owned daily workforce allocation or detailed operational plans.
- Confirmed that DM-019 retains workforce requirements, availability, competency matching, proposed and approved allocations, temporary transfers, split-day allocation periods, conflicts and allocation history.
- Restored explicit DM-019 allocation fields for assigned Team Clerk where applicable, work date/planning period, planned start/end, working period and actual effective period/duration where recorded.
- Confirmed that DM-020 retains operational plans and revisions, tasks and task accountability, schedule changes, progress, delays, suspension consequences, completion and verification.
- Added explicit stage sequence, responsibility, planned dates, status, dependencies, completion evidence and actual completion date to DM-020.
- Added explicit milestone information and completion evidence to DM-020.
- Clarified that DM-003 links to operational resource requirements and relevant purchasing/inventory records without duplicating DM-020 requirements or inventory transactions.
- Confirmed project-level financial estimates and cost governance remain in DM-003, distinct from operational resource quantities under DM-020 and verified transactions under relevant financial/inventory models.
- Confirmed the Progress Log changes are historical records and that the continuity brief is the current handover snapshot.

**Validation:**
- Complete targeted diffs inspected.
- Requirement coverage checked against the original DM-003 project-plan and workforce-allocation sections.
- Cross-model ownership search found no obvious contradictory claims.
- `git diff --check` passed with no errors.
- No backend source, database schema, migration, API or application behaviour changed.
- No files staged or committed.

**Remaining work:**
- Conduct a broader cross-model review, including dependencies and shared entities.
- Reconcile the logical models against the implemented backend before making further implementation changes.
- Reverify backend state and tests when implementation resumes; 192 passing tests remains the last-known result, not a fresh verification.

**Related references:** DM-001, DM-003, DM-019, DM-020 and the Project Continuity Brief.

## 29 November 2026 — Broader cross-model dependency review checkpoint

**Status:** In progress — Core ownership diff review completed; dependent-model review and reconciliation continue.

**Additional models and dependencies inspected:**
- DM-002 — Employee and Employment.
- DM-004 — Machinery, Equipment and Maintenance.
- DM-008 — Health, Safety and Incident Management.
- DM-010 — Communications, Instructions and Reporting.
- DM-011 — Financial Management and Accounting.
- DM-012 — Productive Operations and Production Management.
- DM-021 — Transport, Fleet Operations and Journey Management.
- DM-022 — Accommodation, Personnel Housing and Residential Facilities.

**Findings and corrections made:**
- Clarified that temporary occupational/pay classification under DM-002 is distinct from project/work-period allocation under DM-019 and task accountability under DM-020.
- Clarified that DM-004 owns machinery assignments and assignment history; DM-003 retains project links and reporting context rather than duplicating machine assignments.
- Corrected dependent-document statements that incorrectly assigned project progress, operational plans or workforce allocation to DM-003.
- Clarified that DM-010 owns formal instruction identity, acknowledgement, status and instruction history; DM-003 owns project-level management decisions and links to instructions.
- Distinguished task-, stage- and activity-specific workforce requirements under DM-020 from consolidated workforce demand planning, availability and allocations under DM-019.
- Clarified the safety integration: project identity under DM-003, affected operational work under DM-020 and workforce consequences under DM-019.
- Aligned the productive operations model so production-specific plans, cycles, field records and measurements link to common operational tasks, workforce allocations and machinery assignments instead of creating duplicate assignment systems.
- Clarified that DM-021 owns journey-specific vehicle/driver links and journey execution while reusing shared driver identity, authorisation and workforce availability.

**Validation:**
- Latest `git diff --check` passed with no errors.
- Targeted stale-ownership searches were run across the data-model directory.
- No backend source, database schema, migration, API or application behaviour was changed.
- No files were staged or committed.
- Backups were created before each coordinated edit group.

**Remaining work:**
- Continue cross-model review of inventory, purchasing, training/authorisations, accommodation, notifications, permissions and remaining dependent models.
- Inspect the newly revised dependent-document diffs for completeness and unintended omissions.
- Reconcile the final logical boundaries against the implemented backend before resuming implementation.
- Reverify backend state and tests when implementation resumes; 192 passing tests remains the last-known result, not a fresh verification.

**Related references:** DM-001, DM-002, DM-003, DM-004, DM-008, DM-010, DM-011, DM-012, DM-019, DM-020, DM-021, DM-022 and Project Continuity Brief.

## 29 November 2026 — Cross-model dependency review, second checkpoint

**Status:** In progress — Additional shared infrastructure and specialist dependencies reviewed; inventory/purchasing and remaining model checks outstanding.

**Additional models inspected:**
- DM-015 — Notifications, Alerts and Event Management.
- DM-017 — System Configuration, Reference Data and Business Rules.
- DM-018 — Training, Competency, Qualifications and Authorisations.
- DM-022 — Accommodation, Personnel Housing and Residential Facilities.
- Further targeted checks of DM-012 productive operations and DM-021 transport integration.

**Findings and corrections made:**
- Extended the DM-015 integration list to include the later workforce, scheduling, transport, accommodation, configuration and training models. DM-015 remains the shared event/notification mechanism, not the owner of business events.
- Added DM-017 configuration coverage for training, workforce planning, operational scheduling, transport and accommodation, including historical rule-version preservation.
- Clarified DM-018 as the authority for competency evidence, qualifications, training and authorisation status. DM-019 uses this evidence for workforce matching; DM-020 references it when defining task requirements.
- Clarified that DM-022 owns accommodation capacity, occupancy and accommodation assignments, while using project and workforce information from the appropriate models.
- Confirmed that the productive layer's production cycles, field records and output measurements remain domain-specific while operational tasks, workforce allocations and machinery assignments use DM-020, DM-019 and DM-004.
- Confirmed that transport journey records remain in DM-021 while driver identity/authorisation and availability use shared employee, competency and workforce records.

**Validation:**
- Latest `git diff --check` passed with no errors.
- Targeted searches for stale DM-003/DM-019/DM-020 ownership claims found no remaining obvious contradictions; remaining matches describe the corrected boundaries.
- No backend source, database schema, migration, API or application behaviour was changed.
- No files were staged or committed.
- Backups were created before each edit group.

**Remaining work:**
- Inspect inventory and purchasing dependencies in detail, including the relationship between operational requirements, requests, reservations, receipts, issues and actual consumption.
- Inspect permissions and document-management dependencies for project, workforce, task and safety records.
- Inspect the newly revised dependent-document diffs for completeness and unintended omissions.
- Reconcile the final logical boundaries against the implemented backend before resuming implementation.
- Reverify backend state and tests when implementation resumes; 192 passing tests remains the last-known result, not a fresh verification.

**Related references:** DM-001, DM-002, DM-003, DM-004, DM-008, DM-010, DM-011, DM-012, DM-015, DM-017, DM-018, DM-019, DM-020, DM-021, DM-022 and Project Continuity Brief.

## 29 November 2026 — Cross-model dependency review, third checkpoint

**Status:** In progress — Inventory/purchasing, document evidence and permission-scope dependencies inspected and aligned; remaining specialist models still require review.

**Additional models inspected:**
- DM-005 — Inventory, Warehouse and Stock Management.
- DM-006 — Purchasing, Suppliers and Deliveries.
- DM-014 — Documents, Attachments and Records Management.
- DM-016 — User Accounts, Roles and Permissions.
- Further checks of DM-015 notifications, DM-017 configuration, DM-018 competency, DM-019 workforce, DM-020 scheduling and DM-022 accommodation.

**Findings and corrections made:**
- Clarified that an inventory stock request is an internal request for existing stock and is distinct from a purchasing request under DM-006.
- Clarified that stock reservations reference an approved operational material requirement under DM-020 and project context under DM-003, and are not physical issues or purchases.
- Clarified that purchasing requests can reference project identity, operational requirements, machinery/repair records and stock shortages.
- Clarified that direct delivery to a project is not a warehouse receipt unless goods physically enter a controlled stock location.
- Expanded the document-management relationship so project evidence, operational plan/task evidence and workforce allocation/transfer evidence attach to their authoritative records without duplicating them.
- Expanded the permissions integration to include DM-017 through DM-022 and clarified that project scope derives from DM-003, workforce permissions from DM-019 and task responsibility from DM-020.
- Preserved the distinction between permission to perform an action and authority to approve the underlying business decision.

**Validation:**
- Latest `git diff --check` passed with no errors.
- Updated sections were read back from Nick-arch after editing.
- No backend source, database schema, migration, API or application behaviour was changed.
- No files were staged or committed.
- Backups were created before each coordinated edit group.

**Remaining work:**
- Continue reviewing production traceability/quality, legal/regulatory obligations, visitor/site security, kitchen/food, facilities, environmental and other remaining specialist models for duplicated ownership or missing relationships.
- Inspect the newly revised dependent-document diffs for completeness and unintended omissions.
- Reconcile the agreed logical boundaries against the implemented backend before resuming implementation.
- Reverify backend state and tests when implementation resumes; 192 passing tests remains the last-known result, not a fresh verification.

**Related references:** DM-001 through DM-022 as applicable, with particular attention to DM-003, DM-005, DM-006, DM-014, DM-016, DM-019 and DM-020.

## 29 November 2026 — Cross-model dependency review, fourth checkpoint

**Status:** In progress — Remaining specialist-model integration references scanned; one further facilities ownership statement corrected.

**Additional models/references scanned:**
- DM-007 — Kitchen, Food and Camp Rations.
- DM-009 — Facilities and Camp Infrastructure.
- DM-013 — Production Data, Traceability and Quality.
- DM-023 — Visitor Management, Site Access and Security.
- DM-024 — Environmental Management, Waste and Resource Monitoring.
- DM-025 — Legal, Regulatory, Permits and Contractual Obligations.

**Finding and correction:**
- Corrected DM-009's water-infrastructure construction statement so project identity, scope and lifecycle decisions remain under DM-003, detailed plans/tasks/progress under DM-020, and workforce requirements/allocations under DM-019.
- Updated DM-009's related-document references to include DM-019 and DM-020.
- Targeted relationship scans of DM-007, DM-013, DM-023, DM-024 and DM-025 did not reveal an obvious contradictory claim assigning the detailed project/workforce/scheduling records to the wrong model. Their remaining integration detail still requires final review as part of the broader model pass.

**Validation:**
- Latest `git diff --check` passed with no errors.
- No backend source, database schema, migration, API or application behaviour was changed.
- No files were staged or committed.
- Backups were created before the facilities correction and continuity update.

**Remaining work:**
- Finish focused cross-model review of remaining specialist relationships and confirm no missing or contradictory ownership.
- Inspect all newly revised dependent-document diffs for completeness and unintended omissions.
- Reconcile the agreed logical boundaries against the implemented backend before resuming implementation.
- Reverify backend state and tests when implementation resumes; 192 passing tests remains the last-known result, not a fresh verification.

**Related references:** DM-001 through DM-025 as applicable, with particular attention to DM-003, DM-005, DM-006, DM-009, DM-014, DM-016, DM-019 and DM-020.

## 29 November 2026 — Cross-model review completed and backend reconciliation checkpoint

**Status:** Documentation dependency review completed for this pass; backend logical-boundary reconciliation started. No implementation changes made.

**Final specialist-model review and corrections:**
- Inspected the remaining specialist dependencies and the targeted diffs of the revised dependent documents.
- Clarified DM-007 kitchen-role assignments as distinct from daily workforce allocations and task scheduling. Meal-demand estimates may use planned DM-019 workforce periods and DM-020 operational schedules, but not as proof of attendance or final meal headcount.
- Clarified DM-013 production traceability links to DM-019 workforce allocations, DM-020 operational plans/tasks and DM-004 authoritative machinery assignments without duplicating those records.
- Clarified DM-023 visitor/contractor access links to formal instructions in DM-010, operational plans/tasks in DM-020 and workforce allocations in DM-019.
- Clarified DM-024 environmental corrective work links to project context in DM-003 and operational corrective tasks/progress in DM-020, while specialist technical maintenance remains in its owning module.
- Reviewed DM-003's full current structure after the large boundary rewrite. Project identity, locations, team appointments, handovers, project progress oversight, delays, suspension/resumption, completion/closeout, decisions, risks, costs, evidence and acceptance criteria remain present.
- Reviewed the revised DM-002, DM-003, DM-005, DM-006, DM-007, DM-008, DM-009, DM-010, DM-011, DM-012, DM-013, DM-014, DM-015, DM-016, DM-017, DM-018, DM-019, DM-020, DM-021, DM-023 and DM-024 diffs for ownership consistency and unintended omissions.

**Backend reconciliation findings:**
- Existing Project is a minimal company-scoped entity; generic CRUD exists, but project lifecycle, project teams, project locations, operational plans, tasks and workforce allocations are not implemented.
- EmploymentAssignment contains employee, site, optional department, optional project, position and effective dates. The optional project_id requires an explicit design decision because it may overlap the future DM-019 allocation model. It must not be treated as a daily allocation. Any eventual removal or migration must preserve historical and attendance/overtime references.
- AttendanceWorkEntry records actual work blocks, including optional project context. It is not a substitute for planned workforce allocation under DM-019 or task execution under DM-020.
- Attendance and overtime remain actual-recording workflows; membership roles remain access-control records, not project-team appointments.

**Validation:**
- `git diff --check` passed after the latest documentation edits.
- Backend tests freshly rerun: **192 passed in 67.57 seconds**.
- Alembic current revision confirmed: `b7c41e9a2d60` (head).
- No backend code, database schema, migrations or API behaviour changed.
- No files staged or committed. Existing untracked review materials and backups preserved.

**Next action:** Resolve the intended meaning and future treatment of `EmploymentAssignment.project_id`, then prepare the implementation design against the DM-003 / DM-019 / DM-020 boundaries. No field removal or migration until historical and dependent references are understood.

**Related references:** Project Continuity Brief section 15.1; DM-002, DM-003, DM-004, DM-019, DM-020; backend `app/models/core.py`, `app/models/attendance.py`, `app/api/assignments.py`, `app/api/attendance.py`.

## 29 November 2026 — Employment project-placement boundary confirmed

**Status:** Prior design decision recovered and documented; backend field retained without schema changes.

**Decision recovered from the user's earlier project discussion:**
- `EmploymentAssignment` is a date-ranged organisational placement record covering site, department, optional project and position.
- Its optional `project_id` represents the employee's organisational or primary project placement during that effective period.
- It is not a daily/temporary workforce allocation, split-day work period, transfer record or task assignment.
- DM-019 remains authoritative for daily and temporary workforce allocations, transfers, split-day periods, availability and allocation history. DM-020 remains authoritative for task accountability and task execution.
- Preserve the existing `EmploymentAssignment.project_id` field and its historical references. Do not migrate or remove it as part of the workforce-planning work.

**Documentation change:**
- Expanded DM-002 section 7 to explicitly define date-ranged project placement within an employment assignment and distinguish it from DM-003 project-team appointments, DM-019 workforce allocations and DM-020 task accountability.
- Updated Project Continuity Brief section 15.1 to record the recovered decision and remove the previously open question.

**Read-only database observation:**
- Development database contains 11 project records, 11 employment assignments (all with a project reference) and 22 attendance work entries (all with a project reference).
- The records were inspected only through a read-only transaction. No data was changed.
- The populated references reinforce the need to preserve the field and its historical meaning during future changes.

**Validation:**
- Backend tests remain freshly verified at 192 passed in 67.57 seconds.
- `git diff --check` is to be rerun after this documentation clarification.
- No backend source, schema, migration, API or database data changed.
- No files staged or committed.

**Next action:** Continue implementation design with the existing organisational employment assignment preserved and the separate DM-019 allocation model planned explicitly.

**Related references:** DM-002 section 7; DM-003; DM-019; DM-020; backend `app/models/core.py`, `app/models/attendance.py`.

## 29 November 2026 — Project Team Leader and Team Clerk appointment API implemented

**Status:** First project-governance backend slice implemented, migrated and fully tested.

**Implementation:**
- Added `ProjectTeamAppointment` as a separate date-ranged record for `team_leader` and `team_clerk` project responsibilities.
- Added company-safe foreign keys to the project, employee and assigning user's company membership.
- Added date/responsibility constraints and project/employee lookup indexes.
- Added Pydantic create/end/read schemas.
- Added API routes to list appointments, create appointments and end appointments while retaining history.
- Added overlap validation. Project-row locking serialises appointment creation for the same project.
- Added active project/employee validation and audit events for appointment creation and ending.
- Added separate `project_teams.read` and `project_teams.manage` permissions and synchronised the access-control catalogue.
- Registered the model and API router.
- Added API tests for appointment creation, Team Clerk appointment, overlapping appointment rejection, ending and replacing a Team Leader appointment, historical listing, as-of listing and permission separation.

**Migration and validation:**
- Migration created: `9f628ac64ec3_add_project_team_appointments.py`.
- Migration applied successfully; Alembic head is `9f628ac64ec3`.
- Access-control catalogue synchronised successfully.
- Targeted project-team tests: 2 passed.
- Full backend suite: **194 passed in 68.05 seconds**.
- `alembic check`: no new upgrade operations detected.
- `git diff --check` passed after normalising the test file EOF.
- Pre-implementation backup created at `00_Project_Control/Backups/Project_team_appointments_preimplementation_20261129_193433/`, containing a backend source archive and PostgreSQL custom-format dump.

**Boundaries and known follow-up:**
- Project-team appointments are not employment assignments, daily workforce allocations or task accountability.
- `EmploymentAssignment.project_id` remains the date-ranged organisational project placement established by the earlier design decision.
- Current project-team API checks company-wide permissions. Project-scoped permission evaluation must be implemented before granting access to Team Clerks or other project-scoped users.
- Continuous Team Leader coverage must be enforced when project lifecycle states are implemented; this first slice does not yet model project lifecycle status.
- No existing employment, attendance or overtime records were changed.
- No files were staged or committed.

**Next action:** Continue the DM-003 project foundation with project lifecycle/status and project-location records. Then implement DM-020 operational plans/tasks and DM-019 workforce planning/allocations. Preserve the separation between organisational project placement, project-team appointments, daily workforce allocation and actual attendance.

**Related references:** DM-002, DM-003, DM-016, DM-019, DM-020; backend `app/models/project_team.py`, `app/schemas/project_team.py`, `app/api/project_teams.py`, migration `9f628ac64ec3`.

## 29 November 2026 — Project-team authorization scope hardened

**Status:** Project-team appointment API security review completed; project-scoped permission enforcement implemented and fully tested.

**Security finding and correction:**
- The initial appointment endpoints used company-wide permission checks, while DM-016 requires permissions to be evaluated within the authorised project scope.
- Added shared `require_project_permission()` authorization logic. It accepts an explicit company-wide grant or a grant scoped to the exact project.
- Site- and department-scoped grants do not implicitly grant access to project appointment records.
- Appointment as Team Leader or Team Clerk does not itself grant read/manage permissions. The access permission remains an explicit role grant.
- Updated all three project-team endpoints (list, create and end) to use project-scoped authorization.

**Test coverage:**
- Added an API test proving a user with project-scoped `project_teams.read` and `project_teams.manage` can access and create appointments in the assigned project but receives 403 for another project in the same company.
- Existing tests continue to cover separate read/manage permissions, appointment creation, Team Clerk appointment, overlap rejection, ending/replacement, history and as-of listing.
- Targeted project-team tests: **3 passed**.
- Full backend suite: **195 passed in 90.44 seconds**.
- Alembic current revision: `9f628ac64ec3` (head).
- `alembic check`: no new upgrade operations detected.
- Python compile check and `git diff --check` passed.

**Backup:**
- Created `00_Project_Control/Backups/Project_team_security_hardening_20261129_194703/` before editing, containing a backend source archive and PostgreSQL custom-format database dump.

**Remaining work:**
- Project lifecycle/status and project-location records are not yet implemented.
- The current `Project.is_active` flag remains a generic activation flag and must not be mistaken for the DM-003 lifecycle.
- Enforce continuous Team Leader coverage as part of lifecycle rules, with appropriate treatment for suspended, completed and abandoned projects.
- Continue to keep project-team appointments distinct from employment placement, daily workforce allocation and task accountability.
- No files staged or committed; all existing untracked review materials and backups preserved.

**Next action:** Design the project lifecycle/status and project-location structures against DM-003, inspect the generic organisation CRUD and existing project references, then implement them incrementally with migration and regression tests.

**Related references:** DM-003, DM-016, Project Continuity Brief sections 8 and 15.1; backend `app/authorization.py`, `app/api/project_teams.py`, `app/models/project_team.py`, migration `9f628ac64ec3`.

## 29 November 2026 — Project lifecycle and location foundations implemented

**Status:** DM-003 project lifecycle/status and project-location foundation implemented, migrated and fully tested.

**Project lifecycle implementation:**
- Added controlled statuses: `planned`, `in_progress`, `suspended`, `completed` and `abandoned`. The generic `Project.is_active` flag remains separate.
- Added `ProjectStatusHistory` with previous/new status, effective timestamp, responsible user where known and reason.
- New projects receive an initial status-history record in the same transaction as project creation.
- Migration backfilled all 11 existing development projects with initial `planned` history. The historical actor was not known and is recorded as NULL, not guessed.
- Added project status-history read endpoint and status-change endpoint. Status changes require an explicit reason, use project-scoped authorization, and create audit events transactionally.
- A project cannot enter `in_progress` without a Team Leader appointment valid on the effective date.
- The appointment chain must provide continuous Team Leader coverage through an open-ended appointment. While a project is `in_progress`, Team Leader appointments cannot be ended or replaced; the project must first be suspended. A dedicated atomic handover workflow remains future work.

**Project-location implementation:**
- Added reusable company-scoped `ProjectLocation` records with code, name, description, latitude/longitude, optional Site/camp-scope reference, physical description, access roads, landmarks and active state.
- Coordinate pair/range constraints are enforced in both request validation and database constraints.
- Location recording and verification retain user/time attribution. Changing coordinates clears prior verification.
- Added date-ranged `ProjectLocationAssignment` relationships with role types: main work site, material storage, access route, supporting facility and secondary work area.
- Locations may be reused by multiple projects. Assignment history is retained by ending records rather than deleting them.
- Deactivation is blocked while a location has current or future project assignments.
- Added `project_locations.read` and `project_locations.manage` permissions, with company-wide location-record access and project-scoped project-location relationship access.
- The current backend reuses the existing `Site` entity as the camp/operating-site scope via `ProjectLocation.site_id`; no duplicate Camp table was introduced. This mapping is an implementation alignment to revisit only if Camp and Site are later established as separate logical entities.

**Migrations and validation:**
- `8fdf4d912f0b_add_project_lifecycle_status_history.py` applied successfully.
- `1596f4e12ebe_add_project_locations_and_project_.py` applied successfully.
- Current Alembic head: `1596f4e12ebe`.
- `alembic check`: no new upgrade operations detected.
- Targeted project-team/lifecycle/location tests: **5 passed**.
- Full backend suite: **197 passed in 70.82 seconds**.
- Python compile check and `git diff --check` passed.
- Read-only database integrity check: all 11 existing projects have one initial status-history row; no test project-team/location records remained after fixture cleanup.
- Backup before lifecycle implementation: `00_Project_Control/Backups/Project_lifecycle_preimplementation_20261129_195213/`.
- Backup before location implementation: `00_Project_Control/Backups/Project_locations_preimplementation_20261129_195655/`.

**Remaining work:**
- Project handover records and an atomic Team Leader handover operation are not yet implemented.
- Project relationships with camps/departments and the remaining DM-003 governance details remain outstanding.
- Project-location association currently uses the existing Site/camp-scope reference; do not create a parallel Camp table without reviewing the logical ownership model.
- DM-020 operational plans/tasks and DM-019 workforce planning/allocations remain unimplemented.
- No files staged or committed. All review materials and prior backups preserved.

**Next action:** Review the complete project-governance code/migration diff, then implement the project handover and remaining project relationship foundation before moving to DM-020 and DM-019.

**Related references:** DM-001, DM-003, DM-016, Project Continuity Brief sections 7, 8 and 15.1; backend `app/models/project_lifecycle.py`, `app/api/project_lifecycle.py`, `app/models/project_locations.py`, `app/api/project_locations.py`, `app/api/project_teams.py`, migrations `8fdf4d912f0b` and `1596f4e12ebe`.

## 29 November 2026 — Project register scope enforcement completed

**Status:** Project list, detail and update operations now respect company-wide or exact-project permissions.

**Finding and correction:**
- The project-team, lifecycle and project-location subresources already used project-scoped permission checks.
- Review found the generic project register list/detail/update endpoints still required company-wide permission, which would prevent a properly scoped Team Leader from using the project register and would create inconsistent access rules.
- Added `get_authorized_project_ids()` to return only projects for which the user has an active project-scoped grant, or a company-wide sentinel when company scope is explicitly held.
- Project list results are filtered to those authorised project IDs. Project detail and update require company-wide permission or permission scoped to the exact project.
- Site and department scopes do not implicitly grant project-register access.
- Project creation remains company-wide; a project-scoped user cannot create a new company project merely because they can manage an assigned project.
- Added test assertions proving a user scoped to Project A sees only Project A in the register, can read/update Project A, and is denied access to Project B.

**Validation:**
- Targeted project-scope isolation test passed.
- Full backend suite: **197 passed in 62.50 seconds**.
- Python compile check and `git diff --check` passed.
- The database schema was unchanged by this authorization-only change; Alembic head remains `1596f4e12ebe`.
- Backup before the authorization change: `00_Project_Control/Backups/Project_scope_reads_preimplementation_20261129_200712/`.

**Remaining access-control boundary:**
- Do not grant Team Leader/Team Clerk role templates until the complete required permission sets and all module-level scopes are reviewed.
- Employee and employment data scopes remain separately governed by existing employee permission helpers.
- Project-specific subresources now support exact-project authorization; unrelated modules must not be assumed project-scoped merely because these endpoints are.

**Next action:** Continue project-governance review and design the project handover/relationship records. Then proceed to DM-020 operational plans/tasks and DM-019 workforce planning/allocations.

**Related references:** DM-003, DM-016, Project Continuity Brief sections 7, 8 and 15.1; `app/authorization.py`, `app/api/organisation.py`, `tests/test_api.py`.

## 29 November 2026 — Project camp/site and department relationships implemented

**Status:** Project relationships to camps/sites and departments implemented, migrated and tested.

**Implementation:**
- Added `ProjectSiteAssignment` and `ProjectDepartmentAssignment`, each with company-safe composite foreign keys, date ranges, assigning-user attribution, relationship type, notes and indexes.
- Added project-scoped read/create/end API endpoints under the project resource.
- Camp/site relationship types: `primary` and `supporting`.
- Department relationship types: `responsible` and `supporting`.
- Relationship types are descriptive. Multiple camps and departments may coexist, including multiple relationships of the same type; no undocumented one-primary-camp or one-responsible-department rule is imposed.
- Duplicate overlapping relationships to the same camp/site or department are rejected. Project row locks serialize relationship writes.
- Site and department records cannot be deactivated while current/future project relationships remain. A Site also cannot be deactivated while active project locations reference it.
- Generic organisation updates now lock the record row, coordinating deactivation with concurrent relationship creation.
- Project location updates retain before/after values in append-only audit details. Coordinate changes also clear previous verification attribution.

**Migration and validation:**
- Added and applied `3eafe570ea16_add_project_camp_and_department_.py`.
- Current Alembic head: `3eafe570ea16`.
- `alembic check`: no new upgrade operations detected.
- Relationship and organisation lifecycle targeted tests: **6 passed**.
- Full backend suite after the final audit-detail assertion: **198 passed in 73.66 seconds**. The test confirms coordinate changes retain exact before/after values in the append-only audit event.
- Python compile check and `git diff --check` passed.
- Backup before relationship implementation: `00_Project_Control/Backups/Project_camp_department_links_preimplementation_20261129_201031/`.

**Remaining work:**
- Project handover records and controlled Team Leader handover remain outstanding.
- Current Site entity is reused as camp/operating-site scope; no separate Camp table exists.
- Project relationships are now distinct from project locations, project-team appointments, employment placement and daily workforce allocation.
- No files staged or committed.

**Next action:** Review the complete project-governance diff and migrations, then begin DM-020 operational plans/tasks followed by DM-019 workforce planning/allocations. Defer the full handover workflow until those authoritative records exist so handover can reference them rather than duplicate them.

**Related references:** DM-003, DM-016, Project Continuity Brief sections 7, 8 and 15.1; `app/models/project_relationships.py`, `app/api/project_relationships.py`, migration `3eafe570ea16`.


## 29 November 2026 — Formal project-team handover foundation implemented

**Status:** A formal, audited handover workflow now supports Team Leader and Team Clerk responsibility changes. The migration is applied locally; targeted tests pass. Full regression testing is in progress.

**Implementation:**
- Added ProjectTeamHandover with company/project-safe references to the outgoing and incoming appointments and employees.
- Handover records capture the effective date, overall handover summary, current stage/progress, outstanding work, workforce requirements, machinery, materials/purchases, open instructions, delays/problems, safety concerns and supporting-record references.
- Added a controlled handover endpoint that ends the outgoing appointment on the handover date and starts the incoming appointment the following day.
- The outgoing and incoming appointment changes plus the handover record are committed in one database transaction. An In progress project therefore retains continuous Team Leader coverage during a Team Leader handover.
- Added separate acknowledgement recording for outgoing and incoming persons. The handover becomes completed only when both acknowledgements are recorded.
- Where the outgoing person is unavailable, management must record a reason. The incoming acknowledgement remains mandatory; the resulting state is management_override, distinct from a fully acknowledged handover.
- Acknowledgement records identify the management user who recorded the confirmation. The current User model does not yet link a login identity to an Employee record, so this is explicitly a management-recorded confirmation, not direct employee authentication.
- Handover routes use the explicit project_teams.read / project_teams.manage permissions and exact project scope. Team appointments do not themselves grant permissions.
- Added audit events for handover creation, appointment transition and each acknowledgement.
- Added composite database foreign keys ensuring both appointments and employees belong to the same company and project as the handover.

**Migration and backup:**
- Pre-implementation backup: 00_Project_Control/Backups/Project_handover_preimplementation_20261129_201925/.
- Contains Backend_source.tar.gz and verified PostgreSQL custom-format dump camp_operations_pre_handover.dump.
- Migration 3f272c75dbdb_add_formal_project_team_handovers.py applied successfully.
- Current Alembic revision: 3f272c75dbdb.
- The migration creates the appointment composite unique key before creating the handover foreign keys.

**Tests and validation:**
- Targeted handover tests: 2 passed.
- alembic check: no new upgrade operations detected.
- Python compile check passed.
- git diff --check passed before the full regression run.
- Full backend suite is running; final result will be recorded after completion.

**Important limitation and next steps:**
- Handover summaries are point-in-time narrative fields. As DM-019 and DM-020 are implemented, their authoritative workforce/task records and DM-014 evidence references should be linked directly rather than duplicated.
- Direct employee self-acknowledgement requires a future secure User-to-Employee identity link; until then the system records management attestations.
- The handover transaction supports a controlled Team Leader replacement while a project is In progress without a coverage gap.
- Project lifecycle transition validation, completion/closeout workflow, project priority history, and detailed project management decisions remain outstanding.
- No files staged or committed. Preserve existing review files and backups.

**Next action:** Complete full regression testing, inspect the complete project-governance diff and migration chain, then continue DM-003 project priority/history and project handover evidence integration. After the project foundation is stable, proceed to DM-020 operational plans/tasks and DM-019 workforce planning/allocations.

**Related references:** DM-003 sections 6 and 10; DM-016; app/models/project_handover.py; app/schemas/project_handover.py; app/api/project_handovers.py; migration 3f272c75dbdb.


## 29 November 2026 — Project handover regression validation completed

- Full backend suite after formal handover implementation: **200 passed in 61.68 seconds**.
- Targeted handover tests: **2 passed**.
- Current Alembic head: **3f272c75dbdb**.
- Alembic check reports no new upgrade operations.
- Python compile check and git diff check passed.
- No test records remain by fixture cleanup; the handover table is included in cleanup before appointment records.
- The continuity brief now has a current-status section superseding earlier next-action notes that predated the handover implementation.


## 29 November 2026 — Project lifecycle transition safeguards added

- Added an explicit project lifecycle transition matrix: Planned to In progress/Abandoned; In progress to Suspended/Abandoned; Suspended to In progress/Abandoned; Completed may be reopened to In progress by authorised management; Abandoned is terminal.
- The API now blocks Completed until the project completion report, management verification, acceptance and closeout workflow exists. A task-level completion cannot be used to mark the whole project complete.
- Added regression assertions for premature completion, invalid Planned-to-Suspended transition and attempted reversal from In progress to Planned.
- Targeted lifecycle and handover tests: **3 passed**.
- Full backend regression suite will be rerun after this hardening.
- Updated DM-003 section 4.4 to make the lifecycle transition rules explicit.


## 29 November 2026 — Final project-governance regression checkpoint

- Full backend suite after lifecycle transition safeguards and handover implementation: **200 passed in 75.67 seconds**.
- Targeted lifecycle, handover and organisation-register tests: **7 passed**.
- Python compile check passed.
- Alembic check reports no schema drift; current head remains 3f272c75dbdb.
- git diff --check passed.
- The project lifecycle transition matrix is enforced, and premature Completed transitions are rejected until the project completion and closeout workflow exists.


## 29 November 2026 — Project priority and history implemented

**Status:** Project priority is now a controlled project attribute with dated, audited history.

**Implementation:**
- Added project priority values high, normal and low. New projects default to normal; management may choose a priority during creation.
- Added ProjectPriorityHistory with previous/new priority, effective timestamp, responsible management user and reason.
- Existing development projects were backfilled as normal priority. Historical actor is NULL because it was not previously recorded; no actor was guessed.
- New project creation records the initial priority in the same transaction as project creation and initial lifecycle history.
- Added project priority history read and priority change endpoints. Priority changes require projects.manage at company or exact-project scope, a reason, non-future effective time and a timestamp later than the previous history entry.
- Ordinary project-detail update does not expose priority; changes must use the history-preserving endpoint.
- Completed, abandoned and inactive projects cannot have priority changed.
- Added audit events for priority changes and API regression coverage.

**Migration and validation:**
- Pre-implementation backup: 00_Project_Control/Backups/Project_priority_preimplementation_20261129_203057/ with source archive and verified PostgreSQL dump.
- Migration d19ca7833c48_add_project_priority_history.py applied successfully.
- Existing project priorities were backfilled to normal with one initial history row each.
- Targeted priority test: 1 passed.
- Full backend regression suite is running; final result will be recorded after completion.

**Related references:** DM-003 sections 4.2 and 4.5; app/models/project_priority.py; app/schemas/project_priority.py; app/api/project_priority.py; migration d19ca7833c48.


## 29 November 2026 — Project management decision log implemented

**Status:** Append-only project management decision records are now available.

**Implementation:**
- Added ProjectManagementDecision with company/project-safe references, decision category, decision date, optional effective date, decision maker, matter considered, outcome, reason, optional related-record reference and supporting-record references.
- Initial categories cover approval, scope, objectives, team responsibility, priority, lifecycle, target completion, financial estimate, acceptance, closeout, reopening and other.
- Added project-scoped list and create endpoints. Read requires projects.read; creation requires projects.manage.
- No update or delete endpoint exists. Decisions are append-only and audited.
- Related record type and ID must be supplied together. Dedicated status/priority history remains authoritative; the decision log preserves management rationale and links to those records rather than replacing them.
- Added regression test for creation, retrieval, decision-maker attribution and incomplete related-reference rejection.

**Migration and validation:**
- Pre-implementation backup: 00_Project_Control/Backups/Project_decisions_preimplementation_20261129_203446/.
- Migration 582b3124efe4_add_project_management_decision_records.py applied successfully.
- Current Alembic head: 582b3124efe4.
- Targeted decision test: **1 passed**.
- Full backend regression suite is pending; run before accepting this implementation slice.

**Related references:** DM-003 section 12.2; app/models/project_decision.py; app/schemas/project_decision.py; app/api/project_decisions.py; migration 582b3124efe4.


## 29 November 2026 — Project management decision regression checkpoint

- Full backend suite after priority history and management decision implementation: **202 passed in 73.50 seconds**.
- Targeted priority and decision tests passed.
- Current Alembic head: **582b3124efe4**.
- Alembic check, Python compile check and git diff check passed.
- Continuity brief updated to identify DM-020 as the next implementation area.


## 29 November 2026 — Project-governance checkpoint secured

- Read-only database integrity counts after all tests: 11 projects, 11 lifecycle-history rows, 11 priority-history rows, 11 employees, 11 attendance records, 22 attendance work entries and 5 overtime records.
- All 11 existing projects have Normal priority and one baseline priority-history row. Historical actor is intentionally NULL.
- No temporary test records remain in project-team, handover, location, project relationship or project management decision tables.
- Post-governance checkpoint backup: 00_Project_Control/Backups/Project_governance_checkpoint_20261129_203804/.
- Backup contains the full current backend source archive and a verified PostgreSQL custom-format database dump.
- Current Alembic head: 582b3124efe4. Full suite: **202 passed in 73.50 seconds**.
- No files staged, committed or pushed.


## 29 November 2026 — DM-020 operational plan revision foundation implemented

**Status:** The first DM-020 backend slice is implemented and migrated. Full backend regression testing is in progress.

**Implementation:**
- Added OperationalPlan as a permanent plan identity within a project, with a unique project-local plan code.
- Added OperationalPlanRevision with numbered, preserved plan content: title, description, objective, project location, responsible Team Leader appointment, planned dates, estimated duration, priority, author and revision reason.
- Initial revision states are draft, proposed, approved and rejected.
- Draft revisions may be edited; submitted revisions become read-only.
- Only one unresolved draft/proposal is permitted at the latest revision. A new revision can be created after the previous proposal has been approved or rejected.
- Management approval/rejection requires a separate permission and a recorded decision reason. Rejected proposals remain in history. The highest-numbered approved revision remains current until a later revision is approved.
- Location references must be active and assigned to the same project for the planned period. A selected Team Leader appointment must belong to the project, cover the planned start date and refer to an active employee.
- Added project-scoped permissions operational_plans.read, operational_plans.propose and operational_plans.approve.
- Added project plan list/create, revision list/create, draft update, submit and management decision endpoints. All actions are audited.
- Synchronized the existing SPETD company_admin role to the full 49-permission catalogue. The role previously lacked newly introduced project-team, project-location and operational-plan permissions; the synchronisation is recorded as a system audit event.
- Added regression coverage for project-local location/Team Leader links, draft edits, submission, approval, rejection, revision sequencing and blocked parallel proposals.

**Migration and backup:**
- Pre-DM-020 checkpoint: 00_Project_Control/Backups/Project_governance_checkpoint_20261129_203804/.
- Migration 1b2f41a23400_add_operational_plan_revisions.py applied successfully.
- Current Alembic head: 1b2f41a23400.
- Global access-control catalogue seeded. SPETD company_admin now has all 49 current permissions.

**Current limitation and next steps:**
- This slice establishes plan identity and approval/revision control only. Work stages, activities, milestones, tasks, task accountability, dependencies, scheduling, progress, delays, completion and verification remain to be implemented.
- Plan activation/suspension/completion lifecycle will be added with the operational workflow, not simulated by the approval status.
- Direct workforce requirements and allocation remain owned by DM-019; task-specific requirements will be owned by DM-020.
- Full backend regression result will be recorded after the current test run.

**Related references:** DM-020 sections 5–7 and 28; DM-016; app/models/operational_plans.py; app/schemas/operational_plans.py; app/api/operational_plans.py; migration 1b2f41a23400.


## 29 November 2026 — DM-020 operational plan regression checkpoint

- Full backend suite after operational plan revision implementation: **203 passed in 72.29 seconds**.
- Targeted operational plan revision test: **1 passed**.
- Current Alembic head: **1b2f41a23400**.
- Alembic check, Python compile check and git diff check passed.
- Read-only post-test counts confirm 11 projects, 11 lifecycle-history rows, 11 priority-history rows, 11 employees, 11 attendance records, 22 attendance work entries and 5 overtime records. No test-only plan or project governance records remain.
- SPETD company_admin has all 49 current permissions, including all new project and operational-plan permissions.
- Continuity brief updated. Next implementation: work stages, activities and milestones.


## 29 November 2026 — DM-020 plan structure implemented

**Status:** Work stages, activities and milestones are now stored inside numbered operational plan revisions.

**Implementation:**
- Added OperationalWorkStage, OperationalActivity and OperationalMilestone models with company/project/revision-safe foreign keys.
- Stages support code, name, description, sequence, responsible employee, project location, planned dates, estimated duration and completion conditions.
- Activities support code, optional parent stage, title, description, expected outcome, sequence, responsible employee, project location, planned dates, estimated duration and completion criteria.
- Milestones support code, optional stage/activity relationship, title, description, sequence, responsible employee, planned date and completion evidence requirements.
- Activities may exist directly under a plan revision without a formal stage, preserving the lightweight path for routine work.
- Stage/activity/milestone records can be created, updated and deleted only while their parent plan revision is Draft. Submission locks the structure.
- Project locations must be active and assigned to the same project for the planned period. Responsible employees must be active and belong to the company.
- Child dates are checked against plan and parent-stage/activity dates. Milestone stage must match the stage containing its activity.
- A stage cannot be deleted while it contains activities or milestones; an activity cannot be deleted while milestones refer to it.
- Added project-scoped CRUD/list endpoints and audit events.
- Actual execution status, actual completion, task dependencies and resource requirements remain separate future workflows; the approved plan structure is not mutated to report execution.

**Migration and validation:**
- Migration eda6a1b401e9_add_operational_plan_stages_activities_.py applied successfully.
- Current Alembic head: eda6a1b401e9.
- Targeted operational plan revision/structure test: **1 passed**.
- Full backend regression suite is pending.

**Related references:** DM-020 sections 4.1–4.3 and 5; app/models/operational_work.py; app/schemas/operational_work.py; app/api/operational_plan_structure.py; migration eda6a1b401e9.


## 29 November 2026 — DM-020 plan structure integrity hardening

- Added a separate composite foreign key from milestones to activities so an activity reference remains database-enforced even when the activity is not inside a stage.
- Activity parent-stage changes are rejected while milestones still reference the activity; users must reassign or remove those milestones first.
- Migration 44162e6effc2_enforce_milestone_activity_reference_.py applied successfully.
- Alembic check reports no schema drift.
- Targeted operational plan revision/structure test after the integrity hardening: **1 passed**.
- Full backend regression suite is running after the latest migration and API changes.


## 29 November 2026 — DM-020 plan structure checkpoint secured

- Full backend suite: **203 passed in 63.09 seconds**.
- Targeted plan structure test after the final sequence-field validation: **1 passed**.
- Current Alembic head: **44162e6effc2**.
- Alembic check, Python compile check and git diff check passed.
- Read-only database integrity check confirms no test-only plan/stage/activity/milestone records remain. Existing project, employee, attendance, work-entry and overtime counts are unchanged.
- Post-structure checkpoint: 00_Project_Control/Backups/Operational_plan_structure_checkpoint_20261129_205221/.
- Continuity brief updated. Next implementation: task records and accountable ownership.


## 29 November 2026 — DM-020 task records and accountability implemented

**Status:** Initial task records, approval, assignment history and controlled execution status are implemented. Contributors, dependencies and completion verification remain outstanding.

**Implementation:**
- Added OperationalTask linked to a project, with optional approved plan revision, stage, activity and project location.
- Task records include project-local code, title, description, expected outcome, configurable category code, priority, planned dates, expected duration, completion criteria and acknowledgement requirement.
- Tasks linked to a plan revision must use an approved revision. Stage/activity references must belong to that revision; activity-stage relationships are validated. Standalone project tasks remain supported.
- Tasks normally start Proposed and require management approval. An authorised manager with tasks.approve may create a routine task directly as Approved, avoiding an unnecessary approval round trip.
- Added task approval/rejection, accountable-owner assignment/reassignment, optional acknowledgement, start, block, suspension, resume and cancellation workflows.
- One accountable employee is recorded at a time. Assignment history preserves previous/new owner, assigning authority, timestamp and reason.
- Status history records every transition, including initial task creation. Task actions are audited.
- Acknowledgement is currently recorded by an authenticated management user on behalf of the assigned employee. It is not represented as a direct employee login action because employee/user identity linkage is not yet implemented.
- Tasks can be edited only while Proposed. Once approved, task content is locked; owner and execution status changes use their dedicated workflows.
- Completion and verification statuses are deliberately not enabled until the separate completion-report and verification workflow is implemented.

**Permissions:**
- Added tasks.read, tasks.propose, tasks.approve, tasks.assign, tasks.acknowledge and tasks.manage.
- SPETD company_admin synchronised to all 55 current catalogue permissions.

**Migration and validation:**
- Migration 41b360788d36_add_operational_tasks_and_assignment_history.py applied.
- Migration 1c5113ede392_add_task_approval_required_option.py applied.
- Current Alembic head: 1c5113ede392.
- Targeted integrated plan/task test: **1 passed** after fixing acknowledgement handling on task resume.
- Full backend regression suite is pending.

**Related references:** DM-020 sections 9–12; app/models/operational_tasks.py; app/schemas/operational_tasks.py; app/api/operational_tasks.py; migrations 41b360788d36 and 1c5113ede392.


## 29 November 2026 — DM-020 task collaboration and dependency controls implemented

- Added date-ranged OperationalTaskContributor records with active-record uniqueness, adding authority, role/notes and preserved end reason/history.
- An accountable task owner cannot simultaneously be an active contributor on the same task. A contributor must be ended before becoming the accountable owner.
- Added OperationalTaskDependency records with four relationship types, lag days, reason and preserved end history.
- Dependencies are project-local, cannot self-reference, and are checked for circular sequences before creation.
- Dependency endpoint task rows are locked in deterministic ID order to reduce deadlock risk during concurrent reverse-dependency attempts.
- Dependencies may be added or ended only before either task is assigned. No automatic schedule movement or task cancellation occurs.
- Added list/add/end contributor endpoints and list/add/end dependency endpoints, with project-scoped permissions and audit events.
- Integrated regression coverage for contributor uniqueness, owner/contributor separation, dependency direction, circular dependency rejection and preserved dependency end history.
- Targeted integrated plan/task test after these changes: **1 passed**.
- Full backend regression suite is running.


## 29 November 2026 — DM-020 task foundation checkpoint secured

- Full backend suite: **203 passed in 66.78 seconds**.
- Targeted integrated plan/task test after contributor/dependency changes: **1 passed**.
- Current Alembic head: **e8febde8f48c**.
- Alembic check, Python compile check and git diff check passed.
- Read-only database counts confirm no test-only operational plan, stage, activity, milestone, task, history, contributor or dependency rows remain.
- Existing project, employee, attendance, work-entry and overtime counts are unchanged.
- SPETD company_admin permission count: **55**.
- Post-task checkpoint: 00_Project_Control/Backups/Operational_task_foundation_checkpoint_20261129_210437/.
- Continuity brief updated. Next implementation: task progress updates, completion reports and verification.


## 29 November 2026 — DM-020 progress reporting and completion verification implemented

**Status:** Task progress, versioned completion reports and independent verification are implemented.

**Implementation:**
- Added append-only OperationalTaskProgressUpdate records with sequence number, reporting authority, optional reporting employee, work completed, remaining work, workforce changes, machinery used, materials consumed, difficulties, revised completion estimate and comments.
- Progress updates are allowed while work is in progress, blocked or suspended. A revised estimate does not silently change the approved target completion date.
- Added versioned OperationalTaskCompletionReport records. Each report preserves actual completion time, reporting authority, optional reporting employee, work performed, outstanding items, comments and evidence summary.
- Tasks may require independent verification. A submitted report moves the task to Completed while verification is pending.
- Management can Verify or Return a pending completion report. Verification moves the task to Verified. Return preserves the report and returns the task to In progress so a new numbered report can be submitted.
- Tasks not requiring verification may finish in Completed status with a not_required report outcome.
- Task status history preserves completion, return-for-correction and verification transitions.
- Added tasks.verify permission; SPETD company_admin now has all 56 current catalogue permissions.
- Enforced active task dependencies at start/completion: finish-to-start and start-to-start gates are checked before starting; finish-to-finish and start-to-finish gates are checked before submitting completion.
- Added list/create endpoints for progress updates and completion reports, plus the separate verification decision endpoint. All actions are audited.

**Migration and validation:**
- Migration db31fd3f37bb_add_task_progress_and_completion_.py applied successfully, including manual updates to task/status-history check constraints for Completed and Verified.
- Current Alembic head: db31fd3f37bb.
- Targeted integrated plan/task test: **1 passed** after progress, completion, return-for-correction, verification and dependency-gate coverage.
- Full backend regression suite is pending.

**Related references:** DM-020 sections 13–14; app/models/operational_task_reporting.py; app/schemas/operational_task_reporting.py; app/api/operational_task_reporting.py; migration db31fd3f37bb.


## 29 November 2026 — DM-020 progress/completion checkpoint secured

- Full backend suite: **203 passed in 62.21 seconds**.
- Targeted integrated plan/task test after the completion-report decision-field migration: **1 passed**.
- Current Alembic head: **ded518f427c5**.
- Alembic check, Python compile check and git diff check passed.
- Read-only post-test counts confirm no test-only plan, task, progress, completion, contributor or dependency rows remain. Existing project, employee, attendance, work-entry and overtime counts are unchanged.
- SPETD company_admin permission count: **56**.
- Post-reporting checkpoint: 00_Project_Control/Backups/Operational_task_reporting_checkpoint_20261129_211347/.
- Continuity brief updated. Next implementation: task-specific workforce/competency requirements and the DM-019 coordination interface.


## 29 November 2026 — DM-020 task-specific workforce requirements implemented

**Status:** First task-level workforce demand records and the company competency/authorisation definition catalogues are implemented and migrated.

**Implementation:**
- Added company-scoped competency definitions and operational authorisation definitions under DM-018.
- Added versioned task-specific workforce requirement records under DM-020, with required headcount, optional position, competency and authorisation references/levels, minimum experience, supervision, required dates, estimated hours per person and notes.
- Requirements are company/project/task safe through composite foreign keys.
- Requirement codes are unique while current; revisions preserve old versions and require a reason; ended requirements remain in history.
- Task requirements cannot be changed after task completion, verification or cancellation. Required dates are checked against task dates.
- Added company-scoped catalogue create/list/retire endpoints and project-scoped task requirement list/create/revise/end endpoints.
- Added competencies.read/manage and authorisations.read/manage permissions. Task requirement endpoints use tasks.read/manage and do not grant access merely because a user has a Team Leader/Team Clerk appointment.
- All writes are audited.
- Updated DM-018, DM-019 and DM-020 to clarify catalogues, employee evidence and task-requirement ownership boundaries.

**Validation:**
- Full backend suite: 204 passed in 85.19 seconds.
- New workforce requirement integration test: 1 passed.
- Current Alembic head: 249f9d60b602.
- Alembic check, Python compile check and git diff check passed.
- Access-control catalogue synchronised; SPETD company_admin now has 60 permissions.
- Read-only post-test checks confirm all new test data was cleaned up and existing project, employee, attendance, work-entry and overtime counts are unchanged.
- Verified checkpoint: 00_Project_Control/Backups/Task_workforce_requirements_checkpoint_20261129_222005/.
- All changes remain local and uncommitted.

**Remaining:** DM-018 employee evidence/training/assessment/authorisation records; DM-019 consolidated demand, availability and allocation consumer; DM-017 controlled level/category values; machinery/material requirements; recurring tasks; DM-010 instruction links; DM-014 evidence links; schedule/resource conflict analysis.

**Next:** Design and implement the DM-019 consumer interface for the versioned DM-020 workforce requirements. Employee suitability matching must wait until authoritative DM-018 employee evidence exists.


## 30 November 2026 — DM-019 consolidated workforce demand report implemented

**Status:** First read-only DM-019 demand aggregation slice implemented and fully regression-tested.

**Implementation:**
- Added `GET /api/v1/companies/{company_id}/workforce/demand`.
- Required planning start/end dates and optional project filter. The report window is limited to 367 calendar days.
- Reads current, non-superseded DM-020 task workforce requirement versions only.
- Excludes completed, verified and cancelled tasks, plus completed, abandoned and inactive projects.
- Uses each requirement's explicit dates first, falling back independently to the task's planned start and target completion dates.
- Requirements with no effective dates are returned separately as unscheduled. They are not assumed to fall inside the requested planning window.
- Returns source requirement ID/version, project/task identity and status, location/site where recorded, position, competency and authorisation definitions/levels, minimum experience, supervision requirement and estimate fields.
- Provides project-level rollups for dated requirements, summed task headcount, estimated person-hours and unscheduled demand.
- The summed headcount is a sum of task requirement lines, not distinct employees, peak concurrent staffing or approved allocations. Estimated person-hours are included only when the source has an hours-per-person estimate.
- Added `workforce_demand.read` permission with company-wide and exact-project scope enforcement. A Team Leader/Team Clerk appointment or task responsibility does not itself grant access.
- No persistent DM-019 planning-cycle, availability, matching or allocation records have been created. This endpoint is a read-only projection of authoritative DM-020 records.
- Added API/schema registration and an integration test for version selection, dated/unscheduled demand, date-source precedence, project filtering and project-scoped access.
- Granted `workforce_demand.read` to the SPETD company_admin role and recorded a system audit event. The role now has 61 permissions.

**Additional defect discovered and corrected:**
- Full regression testing at 07:00 Solomon Islands time exposed a project lifecycle bug: the API compared the UTC calendar date of an effective timestamp with date-ranged project-team appointments recorded in the Solomon Islands local calendar.
- Project lifecycle coverage now converts the timestamp to the host's configured local timezone before comparing calendar dates. The host is configured as Pacific/Guadalcanal.
- DM-003 now documents this current assumption and the future requirement for company timezone configuration through DM-017.

**Documentation updated:**
- DM-019 section 8 and section 24.1 describe the read-only demand report and its ownership/date/aggregation semantics.
- DM-016 documents the dedicated workforce demand permission and project scope.
- DM-003 documents local-timezone interpretation for lifecycle checks.
- Project Continuity Brief section 15.9 records the implementation and next steps.

**Validation:**
- Targeted workforce demand report test: **1 passed**.
- Targeted project-team handover test after timezone correction: **1 passed**.
- Full backend suite: **205 passed in 75.02 seconds**.
- Current Alembic head: `249f9d60b602`; no migration required.
- `alembic check`: no new upgrade operations detected.
- Python compile check and `git diff --check` passed.
- Read-only database counts after tests: 11 projects, 11 employees, 11 attendance records, 22 attendance work entries and 5 overtime records. New task, task requirement, competency, authorisation, operational plan, project team, handover, location, relationship and decision tables returned to zero test rows.
- Pre-implementation checkpoint: `00_Project_Control/Backups/Workforce_demand_preimplementation_20261130_074617/`.
- Post-implementation checkpoint: `00_Project_Control/Backups/Workforce_demand_checkpoint_20261130_075514/`.
- Verified database backups: `07_Implementation/Backups/Database/camp_operations_2026-11-30_07-46-18.dump` and `camp_operations_2026-11-30_07-55-14.dump`.

**Git state:**
- Branch `main`, HEAD `cd8419c`, matching `origin/main`.
- No files staged, committed or pushed. Existing untracked review files, archives and backups remain untouched.

**Next action:** Review and implement authoritative DM-018 employee competency evidence, practical assessments, qualifications/certificates, authorisation grants/restrictions and expiry records before any suitability matching. Then design DM-019 availability from authoritative employment, attendance, leave, training and safety-restriction sources. Never assume availability merely because no absence has been recorded.


## 30 November 2026 — DM-018 employee competency assessment records implemented

**Status:** First employee competency evidence slice implemented, migrated and fully regression-tested.

**Implementation:**
- Added `EmployeeCompetencyAssessment`, linked to an employee and company competency definition through company-safe composite foreign keys.
- Assessment records are append-only; no update or delete endpoint exists.
- Each new assessment links to the previous assessment for the same employee and competency, preserving the record sequence.
- Fields include assessed timestamp, method, outcome, optional level code, observed conditions, findings, competency limitations, recommended development, follow-up action, evidence summary, next review date and authenticated assessor.
- Supported methods: direct observation, practical demonstration, supervised operation, completed-work review, technical evaluation, formal examination, external qualification, Team Leader feedback and management assessment.
- Supported outcomes: demonstrated, developing, not demonstrated and inconclusive.
- Level codes are normalised to uppercase but remain free-text pending DM-017 controlled reference values.
- New assessments require an active employee and active competency definition. Historical assessments remain readable after employee deactivation or definition retirement.
- Read API supports complete history or latest recorded result per competency. Latest result is derived from the append-only history.
- Assessment creation is audited. Evidence summary is narrative only; file/photo attachments remain a future DM-014 integration.
- Assessment outcome does not grant operational authorisation or establish a verified qualification.
- Added separate company-scope permissions `competency_evidence.read` and `competency_evidence.manage`, distinct from catalogue permissions `competencies.read/manage`.
- Project-scoped employee evidence access is deferred until it can be aligned with DM-019 workforce allocations.
- SPETD `company_admin` now has 63 permissions, including both new evidence permissions.

**Documentation updated:**
- DM-018 section 26.12 corrected to distinguish catalogues from employee assessments; new section 26.13 records the initial assessment implementation and remaining DM-018 work.
- DM-016 distinguishes employee evidence permissions from catalogue permissions and documents the initial company-wide access boundary.
- Project Continuity Brief section 15.10 records the implementation, migration, tests and next steps.

**Validation:**
- Targeted employee competency assessment integration test: **1 passed**, covering append-only history, previous-assessment chain, latest-result view, definition filtering, future-date rejection, cross-company definition protection, next-review validation, inactive employee protection, permission separation and audit events.
- Full backend suite: **206 passed in 74.92 seconds**.
- Current Alembic head: `2f049dde186f`.
- `alembic check`: no new upgrade operations detected.
- Python compile check and `git diff --check` passed.
- Read-only post-test counts: 11 projects, 11 employees, 11 attendance records, 22 attendance work entries and 5 overtime records. Employee competency assessments, competency definitions, authorisation definitions, task workforce requirements, operational tasks, plans and project governance test tables returned to zero rows.
- Pre-implementation checkpoint: `00_Project_Control/Backups/Workforce_demand_checkpoint_20261130_075514/`.
- Post-implementation checkpoint: `00_Project_Control/Backups/Employee_competency_assessments_checkpoint_20261130_080242/`.
- Verified database backup: `07_Implementation/Backups/Database/camp_operations_2026-11-30_08-02-42.dump`.

**Git state:**
- Branch `main`, HEAD `cd8419c`, matching `origin/main`.
- No files staged, committed or pushed. Preserve all existing untracked review material and backups.

**Next action:** Implement employee operational authorisation grants with explicit activity/equipment-type/site/project scope, effective dates, expiry and append-only suspension/withdrawal/restoration history. Keep specific-machine authorisations deferred until DM-004 machine identity exists. Do not enable employee suitability matching until competency evidence and relevant authorisation status are authoritative.


## 30 November 2026 — DM-018 employee operational authorisation grants implemented

**Status:** Initial authorisation grant, suspension, restoration and withdrawal workflow implemented, migrated and fully regression-tested.

**Implementation:**
- Added `EmployeeOperationalAuthorisation` and `EmployeeAuthorisationEvent`.
- Grants link one employee to one company authorisation definition using company-safe composite foreign keys.
- Supported scopes are activity/equipment type via scope code and site/project via company-safe foreign keys. Scope type is derived from the authorisation definition.
- Specific-machine grants are deliberately rejected until DM-004 provides authoritative machine identity. No generic machine reference is used.
- Grant fields include level, effective start, expiry, conditions, restrictions, optional supporting competency assessment, reason, grantor and timestamp.
- Prevents overlapping active/suspended grants for the same employee, definition and exact scope.
- Grant, suspension, restoration and withdrawal create append-only event records with event type, timestamp, effective date, reason and actor. Each action is also audited.
- Stored grant status is active/suspended/withdrawn. Effective status is derived as active, not_yet_effective, expired, suspended or withdrawn. Expiry does not rewrite stored status/history.
- Suspended grants may be restored only before expiry. Withdrawn grants cannot be restored; a new grant is required.
- New grants require active employee and definition. Site/project references must be active and company-owned. Optional supporting assessment must belong to the same employee/company.
- Added separate company-scope permissions: `authorisation_records.read`, `authorisation_records.grant`, `authorisation_records.suspend`, `authorisation_records.restore`, `authorisation_records.withdraw`.
- SPETD `company_admin` now has 68 permissions, including workforce demand, competency evidence and authorisation record capabilities.
- Delegated Team Clerk suspension is not yet enabled: current endpoints require company-wide scope. Site/project-scoped permission evaluation must be implemented before this capability is granted to Team Clerks.
- Activity/equipment-type scope codes and authorisation levels remain uppercase free-text pending DM-017 controlled values.
- No automatic task assignment or suitability matching is enabled.

**Documentation updated:**
- DM-018 section 26.14 documents grant scopes, history, expiry semantics, restrictions and deferred capabilities.
- DM-016 documents separate read/grant/suspend/restore/withdraw permissions and the current company-wide access boundary.
- Project Continuity Brief section 15.11 records implementation and remaining work.

**Validation:**
- Targeted authorisation integration test: **1 passed**, covering activity/site/project scope, overlap prevention, grant/suspend/restore/withdraw history, expiry/future-effective status, specific-machine deferral, supporting-assessment safety, permission separation and audit events.
- Full backend suite: **207 passed in 113.90 seconds**.
- Current Alembic head: `498b565a682a`.
- `alembic check`: no new upgrade operations detected.
- Python compile check and `git diff --check` passed.
- Read-only post-test counts: 11 projects, 11 employees, 11 attendance records, 22 attendance work entries and 5 overtime records. Employee competency assessments, authorisations/events, competency/authorisation definitions, task workforce requirements, operational tasks, plans and project governance test tables returned to zero rows.
- Pre-implementation checkpoint: `00_Project_Control/Backups/Employee_competency_assessments_checkpoint_20261130_080242/`.
- Post-implementation checkpoint: `00_Project_Control/Backups/Employee_authorisations_checkpoint_20261130_081235/`.
- Verified database backup: `07_Implementation/Backups/Database/camp_operations_2026-11-30_08-12-35.dump`.

**Git state:**
- Branch `main`, HEAD `cd8419c`, matching `origin/main`.
- No files staged, committed or pushed. Preserve all existing untracked review material and backups.

**Next action:** Continue DM-018 with employee qualification/certificate verification and expiry, experience, training and supervised-work records, plus DM-014 attachments. Implement site/project-scoped permission evaluation before enabling immediate Team Clerk suspension. Do not enable suitability matching until competency evidence, relevant qualifications and authorisation status are authoritative. Then continue DM-019 workforce availability using authoritative employment, attendance, leave, training and safety-restriction sources.


## 30 November 2026 — DM-018 employee qualification and certificate records implemented

**Status:** Initial employee qualification register, verification history and lifecycle controls implemented, migrated, documented and fully regression-tested.

**Implementation:**
- Added EmployeeQualification and EmployeeQualificationEvent with company-safe employee, actor and replacement-record foreign keys.
- Qualification records capture name, category, issuer, certificate/licence number, issue/expiry dates, jurisdiction, applicable activities, narrative evidence summary and recording authority.
- New records begin unverified. Verification decisions are append-only and record outcome, method, document/issuer checks, source, concerns, timestamp and authenticated verifier.
- Latest verification outcome is derived from the newest recorded verification event; prior decisions remain available in history.
- Validity is derived separately from verification and reports current, expired, not-yet-issued or undated. Expiry does not silently alter the record or automatically suspend a related company authorisation.
- Superseding requires a replacement record for the same employee and preserves the replacement link, reason, actor and event. Withdrawal also preserves reason, actor and event. Superseded/withdrawn records cannot be edited, restored or deleted.
- Added endpoints for list/create, verification decisions, superseding, withdrawal and event-history retrieval.
- Added separate company-scope permissions qualification_records.read, qualification_records.manage, qualification_records.verify and qualification_records.withdraw. Project-scoped access remains deferred until aligned with DM-019 allocations.
- Synchronized the four new permissions into the actual SPETD company_admin role. Its permission count increased from 68 to 72, with a system audit event.
- Certificate files remain a future DM-014 integration; current evidence summary is narrative only. Qualification categories remain uppercase text pending DM-017 controlled values. No suitability matching or automatic authorisation changes are enabled.

**Documentation updated:**
- DM-018 section 26.15 documents the qualification implementation and remaining boundaries.
- DM-016 documents the separate qualification permission model and company-wide access boundary.
- Project Continuity Brief section 15.12 records implementation, validation, backups, Git state and next steps.

**Migration and backups:**
- Migration 5697531fdccc_add_employee_qualification_records.py generated and applied successfully.
- Pre-implementation checkpoint: 00_Project_Control/Backups/Qualifications_preimplementation_20261130_081520/.
- Post-implementation checkpoint: 00_Project_Control/Backups/Employee_qualifications_checkpoint_20261130_082129/.
- Both checkpoints contain a backend source archive and a verified PostgreSQL custom-format database dump.

**Validation:**
- Targeted qualification integration test: **1 passed**.
- Full backend regression suite: **208 passed in 91.20 seconds**.
- Current Alembic head: 5697531fdccc.
- alembic check: no new upgrade operations detected.
- Python compile check and git diff --check passed.
- Read-only database checks confirm no test records remain in qualification, qualification-event, competency, authorisation, workforce requirement, task or plan tables. Existing operational records remain unchanged: 11 projects, 11 employees, 11 attendance records, 22 attendance work entries and 5 overtime records.
- SPETD company_admin now has 72 permissions.

**Git state:**
- Branch main, HEAD cd8419c, matching origin/main.
- No files staged, committed or pushed. Preserve all pre-existing review files, source archives and backups.

**Next action:** Continue DM-018 with employee practical experience records, then training and supervised-work records. Implement scoped permission evaluation before delegated Team Clerk authorisation suspension. Keep qualification attachments under DM-014 and controlled categories/levels under DM-017. Do not enable suitability matching until competency, qualification and authorisation evidence is authoritative. Continue DM-019 availability from explicit employment, approved attendance/leave, training and safety-restriction sources, never from an assumption based on missing absence records.


## 30 November 2026 — DM-018 employee practical experience records implemented

**Status:** Initial employee practical/professional experience register with evidence classification, append-only review history and withdrawal workflow implemented, migrated, documented and fully regression-tested.

**Implementation:**
- Added EmployeeExperienceRecord and EmployeeExperienceEvent with company-safe employee, actor and event references.
- Records capture skill/activity, equipment type/professional area, employer/organisation, approximate start/end dates, current status, duration where known, operating conditions, work performed and evidence summary.
- Each record identifies its evidence basis: self_reported, reference_supported, company_observed or external_documented. These are kept distinct and do not automatically establish competence.
- New records begin unreviewed. Append-only reviews record corroborated, not_corroborated, disputed or requires_follow_up, with review method, source where required, findings, timestamp and authenticated reviewer.
- Latest review status is derived from the newest recorded review; previous review decisions remain in history.
- Experience records are immutable after creation. Withdrawal records the reason, actor and timestamp and preserves the original record. Withdrawn records cannot receive further reviews.
- Added list/create, review, withdrawal and event-history endpoints.
- Added separate company-scope permissions experience_records.read, experience_records.manage, experience_records.review and experience_records.withdraw. Project-scoped access remains deferred until aligned with DM-019 allocations.
- Synchronized the four new permissions into the actual SPETD company_admin role. Its permission count increased from 72 to 76, with a system audit event.
- Experience evidence does not create a qualification, competency assessment, authorisation or workforce allocation. No automatic suitability matching is enabled.

**Documentation updated:**
- DM-018 section 26.16 documents experience fields, evidence basis, review history, withdrawal and remaining boundaries.
- DM-016 documents separate experience permissions and the company-wide access boundary.
- Project Continuity Brief section 15.13 records implementation, validation, backups, Git state and next steps.

**Migration and backups:**
- Migration 8dea156057d4_add_employee_practical_experience_records.py generated and applied successfully.
- Pre-implementation checkpoint: 00_Project_Control/Backups/Employee_experience_preimplementation_20261130_082305/.
- Post-implementation checkpoint: 00_Project_Control/Backups/Employee_experience_checkpoint_20261130_082650/.
- Both checkpoints contain a backend source archive and a verified PostgreSQL custom-format database dump.

**Validation:**
- Targeted experience integration test: **1 passed**.
- Full backend regression suite: **209 passed in 83.03 seconds**.
- Current Alembic head: 8dea156057d4.
- alembic check: no new upgrade operations detected.
- Python compile check and git diff --check passed.
- Read-only database checks confirm no test records remain in experience, qualification, competency, authorisation, workforce requirement, task or plan tables. Existing operational records remain unchanged: 11 projects, 11 employees, 11 attendance records, 22 attendance work entries and 5 overtime records.
- SPETD company_admin now has 76 permissions.

**Git state:**
- Branch main, HEAD cd8419c, matching origin/main.
- No files staged, committed or pushed. Preserve all existing review materials, source archives and backups.

**Next action:** Continue DM-018 with training programmes, sessions, participation and supervised-work records. Implement scoped permission evaluation before delegated Team Clerk authorisation suspension. Keep evidence files under DM-014 and controlled reference values under DM-017. Do not enable suitability matching until competency, qualification and authorisation evidence is authoritative. Continue DM-019 availability from explicit employment, approved attendance/leave, training and safety-restriction sources, never from missing absence records.


## 30 November 2026 — DM-018 training and supervised practical-work foundation implemented

**Status:** Initial training programme/session/participation/attendance and supervised practical-work register implemented, migrated, documented and fully regression-tested.

**Implementation:**
- Added company-scoped TrainingProgram records with company-unique code, name, description, category, optional competency definition, provider classification, provider/location, planned dates, initial status, responsible employee and creator.
- Added TrainingSession records with timezone-aware start/end, duration, subject, location, exactly one internal employee or external trainer, practical activities and notes. Sessions must fit the programme's planned date range and cannot be added to completed/cancelled programmes.
- Added TrainingParticipation records with unique employee/programme enrolment, enrolment date, status, outcome, comments and optional same-employee practical competency assessment.
- Added TrainingSessionAttendance as a distinct per-session/per-participant record. Database composite foreign keys enforce that the session and participant belong to the same programme. Duplicate attendance is rejected and attendance is recorded only after session end.
- Added SupervisedWorkRecord for actual practical activity with trainee, supervisor, supervisor authorisation, activity, optional project/site/task/programme/participation/competency references, actual time period, duration, work performed, observations, issues, outcome and follow-up.
- Trainee and supervisor must be different active employees. The supervisor must hold an active authorisation effective for the full recorded work period and matching the activity, site or project scope. Equipment-type supervision is deferred until DM-004 provides authoritative equipment classification. Direct supervision confirmation is mandatory.
- Added company-safe composite foreign keys and database checks for provider requirements, completed/unsuccessful participation outcome, programme/participation pairing, task/project pairing and distinct trainee/supervisor.
- Added `training_records.read` and `training_records.manage`; verified independent read/manage permission enforcement. Synchronized both permissions into the SPETD company_admin role; final count 78. Recorded the change as a system audit event.
- Create and attendance/supervised-work actions are audited. Attendance and supervised hours do not automatically create competency or independent authorisation.

**Documentation:**
- DM-018 section 26.17 updated.
- DM-016 training permission boundary documented.
- DM-019 training and supervised-work availability boundary clarified.
- Project Continuity Brief section 15.14 added.

**Migrations and validation:**
- Migration `95f9dfeaf5c1_add_training_and_supervised_work_records.py` applied.
- Migration `fc995a310aa4_harden_training_record_integrity.py` applied.
- Current Alembic head: `fc995a310aa4`.
- `alembic check`: no new upgrade operations detected.
- Python compile check and `git diff --check` passed.
- Full backend suite: **210 passed in 77.89 seconds**.
- Targeted training integration test passed, covering programme/session, participation, attendance, duplicate rejection, supervisor authorisation/scope/identity, listing and permission separation.
- Read-only verification: SPETD company_admin has 78 permissions. SPETD currently has 0 project and 0 employee records, consistent with the initial manual-entry/no-historical-migration decision. All five new training tables have 0 SPETD test records after cleanup. Global project/employee rows observed belong to multiple `TST-*` test companies; these older test-company rows were left untouched.

**Backups:**
- Pre-implementation checkpoint: `00_Project_Control/Backups/Training_preimplementation_20261130_084356/`.
- Final post-implementation checkpoint: `00_Project_Control/Backups/Training_final_checkpoint_20261130_085547/` with source archive and verified PostgreSQL custom-format dump `camp_operations_2026-11-30_08-55-46.dump`.

**Git:**
- Branch `main`, HEAD `cd8419c`, matching `origin/main`.
- All changes remain local and uncommitted. Nothing staged or pushed. Preserve all existing review material, archives and backups.

**Remaining work:**
- Training programme and participation lifecycle transitions with append-only status history.
- DM-014 evidence attachment links and DM-015 notifications.
- DM-017 controlled training categories, competency levels and authorisation levels.
- Equipment-type supervised authorisation after DM-004 equipment classification.
- Site/project-scoped delegated Team Clerk authorisation suspension.
- DM-019 explicit availability foundations from authoritative employment, attendance/leave, training and safety-restriction sources. Do not infer availability from missing records or enable suitability matching prematurely.

**Next action:** Implement training programme and participation lifecycle transitions with append-only event history, then continue DM-017 controlled reference values and DM-014 evidence integration before using training data in DM-019 availability planning.


## 30 November 2026 — DM-018 training programme and participation lifecycle implemented

**Status:** Controlled lifecycle transitions and append-only event history added to the training register.

**Implementation:**
- Added TrainingProgramEvent and TrainingParticipationEvent with company-safe references, previous/new status, reason, event time and authenticated actor.
- Programme transitions are controlled: draft -> planned/cancelled; planned -> in_progress/cancelled; in_progress -> completed/cancelled. Completed/cancelled programmes are terminal through the API.
- Programme completion requires at least one session, all sessions ended, and all participants finalised or withdrawn. Completion is blocked while sessions remain scheduled/in progress or a participant remains enrolled.
- Participant transitions are controlled from enrolled to completed, unsuccessful or withdrawn. Every transition requires a reason; completed/unsuccessful outcomes require a result description. Completion requires attended/partially attended session attendance; unsuccessful status requires an attendance record.
- Finalised participants cannot be reopened through the API. Dedicated history endpoints expose programme and participant transitions.
- Status updates, append-only event records and audit events are committed transactionally. New participant creation no longer accepts withdrawn status; withdrawal is a controlled reasoned transition.

**Documentation:**
- DM-018 section 26.17 updated with lifecycle transitions and completion gates.
- Project Continuity Brief section 15.15 added.

**Migration and validation:**
- Migration `8458303c0a8a_add_training_lifecycle_history.py` applied.
- Current Alembic head: `8458303c0a8a`.
- `alembic check`: no new upgrade operations detected.
- Python compile check and `git diff --check` passed.
- Targeted training lifecycle integration test passed, covering blocked premature completion, valid participation completion, programme completion after all participants finalise, terminal-state reopening rejection, history endpoints and permission separation.
- Full backend suite: **210 passed in 82.95 seconds**.
- SPETD company_admin remains at 78 permissions. No SPETD employee/project/attendance/payroll records were changed.

**Git:**
- Branch `main`, HEAD `cd8419c`, matching origin/main.
- All changes remain local and uncommitted. Nothing staged or pushed. Preserve all existing review material, archives and backups.

**Next action:** Implement DM-017 controlled competency, qualification, training and authorisation reference values, preserving historical values when definitions are retired or changed. Then integrate DM-014 evidence links before using training data in DM-019 availability planning.


## 30 November 2026 — Initial CampOps web client brought online

**Status:** First usable web-client shell is running locally. User can inspect the sign-in screen and, after signing in, the initial company overview and project register.

**Delivered:**
- Created `07_Implementation/Web_Client` as a React 19 + TypeScript + Vite 8 application.
- Added the CampOps sign-in screen and responsive dark-green management interface.
- Added the company overview dashboard with API-driven project, employee and site counts/lists, plus honest empty states.
- Added a project register with status filters and summary counts.
- Added navigation placeholders for the remaining operational areas. These are explicitly not yet complete workflows.
- Integrated existing login, current-user, company, project, site, employee and logout API routes.
- Added the Vite `/api` proxy to the local FastAPI backend.
- Added `start-dev.sh` and a README so the local development environment can be brought up with one command.
- Both services bind to loopback (`127.0.0.1`) only.

**Validation:**
- `npm install lucide-react` succeeded.
- `npm run build` passed, including TypeScript compilation and Vite production bundling (2,182 modules transformed).
- Frontend returned HTTP 200.
- Backend `/health` returned healthy.
- Backend `/health/database` confirmed PostgreSQL connectivity.
- Unauthenticated `/api/v1/auth/me` returned the expected HTTP 401 through the Vite proxy.
- Firefox headless rendered the sign-in page at 1440×1000.
- `npm run lint` was attempted but the installed native oxlint executable terminated with a bus error (exit 135); the production build remains successful.

**Boundaries:**
- Authenticated login and live dashboard data have not yet been manually verified with the user's credentials.
- No backend source, database records, schema or migrations were changed for this frontend work.
- No files staged, committed or pushed.
- Longer-term Android and Linux/macOS client requirements remain in force; web-first is an initial implementation sequence, not a decision to abandon those platforms.

**Next action:** User opens `http://127.0.0.1:5173/` and signs in. Resolve any real integration issues, then connect the first complete operational workflow.


## 30 November 2026 — Database completion audit and DM-017 reference data foundation

**Status:** Database-wide implementation audit created. First reusable reference-data foundation implemented, migrated and fully regression-tested.

**Baseline audit:**
- Verified Git branch `main`, last commit `cd8419c`, and extensive uncommitted project work. No files were staged, committed or pushed.
- Verified PostgreSQL database `camp_operations`, Alembic head `8458303c0a8a` before implementation, 66 public tables and 210 passing backend tests.
- Verified Alembic model/schema consistency, Python compilation and tracked-file whitespace checks.
- Confirmed SPETD currently has zero sites, employees and projects. This is consistent with manual initial entry and no historical payroll/attendance migration. Existing test-company records and audit history were preserved.
- Created `07_Implementation/Database_Completion_Audit.md`, mapping all 25 data models to current implementation state, documenting engineering rules, recommended implementation order and reviewer readiness gate.

**DM-017 implementation:**
- Added `ReferenceDataCategory`, `ReferenceDataItem` and `ReferenceDataItemVersion`.
- Categories are company-scoped and identify owning module, custom-value policy and optional hierarchy.
- Reference item codes are stable within their company/category. Display names, descriptions, parent relationships and active state are preserved through append-only effective-dated versions.
- Added as-of-date lookup so future-dated versions do not replace current values early.
- Added company-safe composite foreign keys, unique constraints and indexes for category, item, parent and actor scope.
- Added same-category parent validation, hierarchy cycle prevention and protection against retiring a parent while active children remain.
- New versions must be later than the previous version. Backdated versions and no-op revisions are rejected.
- Added category creation/listing/activation, item creation/listing, version creation and history endpoints.
- Added `reference_data.read` and `reference_data.manage` permissions. SPETD `company_admin` was synchronised to 80 permissions and the change was audited.
- Added regression coverage for effective dates, historical lookup, parent preservation, hierarchy cycles, parent retirement, custom-value policy and company isolation.

**Migration and validation:**
- Pre-implementation checkpoint: `00_Project_Control/Backups/DM017_reference_data_preimplementation_20261130_100757/`, containing backend source archive and verified PostgreSQL custom-format dump.
- Migration `76351f709538_add_versioned_company_reference_data.py` applied successfully.
- Current Alembic head: `76351f709538`.
- Targeted reference-data tests: **3 passed**.
- Full backend suite after final implementation: **213 passed in 80.49 seconds**.
- Alembic check: no new upgrade operations detected.
- Python compile check passed.
- `git diff --check` passed for tracked files.
- Reference-data category/item/version tables contain zero rows after test cleanup.
- Post-implementation checkpoint: `00_Project_Control/Backups/DM017_reference_data_checkpoint_20261130_102433/`; backend source archive and PostgreSQL custom-format dump verified with `pg_restore -l`; SHA-256 checksums recorded.
- SPETD company administrator has both new reference-data permissions.

**Documentation:**
- Added the database-wide status matrix and reviewer gate in `07_Implementation/Database_Completion_Audit.md`.
- Added DM-017 technical implementation boundaries and DM-016 permission addendum.
- Updated Project Continuity Brief section 17.
- Updated the platform requirements direction: Windows is now an official desktop target; Flutter is the accepted working cross-platform framework direction, subject to validation. Linux/macOS/Windows desktop and Android are first-class clients; web remains secondary.

**Important boundaries:**
- This is only the first DM-017 reference-data slice. Generic configuration settings, business-rule versioning, scoped overrides, approval workflows, user preferences and offline configuration distribution remain outstanding.
- Stable module lifecycle states and existing domain entities are not duplicated as generic reference values.
- The database is not complete. Major domain models remain to be implemented as listed in the Database Completion Audit.
- No production data, existing test-company data or historical audit records were deleted.
- No files staged, committed or pushed.

**Next action:** Verify a post-implementation source/database checkpoint, then implement DM-014 document identity, version metadata, attachment relationships and storage abstraction after reviewing its full retention, integrity, security and offline requirements. Keep binary files outside PostgreSQL.


## 30 November 2026 — DM-014 document metadata and storage-reference schema

**Status:** First DM-014 database slice implemented and migrated. Physical storage and API workflows deliberately deferred until offline synchronisation and access controls are reviewed.

**Implementation:**
- Added `Document`, `DocumentVersion`, `DocumentStorageLocation`, `DocumentStorageCopy` and `DocumentAttachment` models.
- Added stable logical document identity, company-scoped version history metadata, capture/uploader provenance, confidentiality and lifecycle classifications.
- Added logical storage locations and physical-copy references. Database rows store relative storage keys only; physical root paths and credentials must remain in protected server configuration.
- Added primary/replica/backup/device-cache copy roles and replication/integrity states.
- Added version-aware attachment links with soft detachment and target record type/ID.
- Added company-safe foreign keys, category-item links to DM-017, document-version ownership checks, storage-copy ownership checks and actor membership checks.
- Added one-active-primary-storage-location-per-company and one-live-primary-copy-per-version partial unique indexes.
- Added SHA-256 format, large-file byte size, stored-file metadata, relative-key/path-traversal and attachment lifecycle constraints.
- Added two database integrity tests covering valid records, primary storage uniqueness, path traversal, stored metadata, duplicate attachments and version/document mismatch.

**Migration and validation:**
- Pre-implementation checkpoint: `00_Project_Control/Backups/DM014_document_metadata_preimplementation_20261130_102836/`.
- Migration `a83aecee47f9_add_document_and_attachment_metadata_.py` applied successfully.
- Current Alembic head: `a83aecee47f9`.
- Targeted document tests: **2 passed**.
- Full backend suite: **215 passed in 99.58 seconds**.
- Alembic check: no new upgrade operations detected.
- Python compile check passed.
- `git diff --check` passed for tracked files.
- All five document tables contain zero rows after test cleanup.
- Post-implementation checkpoint: `00_Project_Control/Backups/DM014_document_metadata_checkpoint_20261130_103556/`; source archive and PostgreSQL dump verified, SHA-256 checksums recorded.

**Important limitations:**
- No binary storage provider, upload/download API, document metadata API or attachment API is implemented yet.
- Polymorphic attachment targets require a future service registry to validate record type, existence, company ownership and permissions.
- Confidentiality is represented in the schema, but document authorization and restricted clinical-document protections are not yet implemented.
- Retention, legal holds, collections, document relationships, derived files, OCR, transcription, search and offline transfer remain outstanding.
- This is not yet a usable document-management workflow.

**Documentation:** DM-014 implementation addendum, Database Completion Audit and Project Continuity Brief section 18 updated.

**Next action:** Review synchronisation architecture and the existing inbound sync implementation. Design durable outbound change journal, revisions, acknowledgements, tombstones and conflict records before implementing file transfer and offline document capture.

No files staged, committed or pushed.


## 30 November 2026 — Durable synchronisation outbox, revisions and GM cursors

**Status:** Initial server-side outbox database/service foundation implemented, migrated and regression-tested. This is not a complete offline replica engine.

**Database and service implementation:**
- Added `SyncCompanySequence` for a transactional monotonic company revision.
- Added `SyncEntityRevision` for per-company/per-entity revisions.
- Added `SyncOutboxEvent` for ordered create/update/delete events, tombstones, schema version, compact JSON payload, actor, origin device/source change and event/recorded timestamps.
- Added `SyncConflict` for unresolved incoming conflicts, base/server revision, conflict classification, details and resolution provenance.
- Added `SyncDevice.last_delivered_revision` and `last_acknowledged_revision` with a database monotonicity constraint.
- Added a composite key to `SyncChange` so outbox/conflict records can enforce company-safe source-change relationships.
- Expanded `SyncChange.base_revision` to BigInteger in a separate forward migration.
- Added `record_sync_outbox_event`: company and entity revision allocation uses row locks; event insertion and the caller's business change must be committed/rolled back together; function never commits.
- Added idempotent inbound acceptance: a source change can produce only one matching outbox event; mismatched source/device/entity/operation/payload/actor/time is rejected.
- Added `record_sync_conflict` to preserve a received change as an open conflict without overwriting business data.
- Outbox and conflict JSON payloads are limited to 256 KB; media must use separate file transfer.

**API implementation:**
- Added GM desktop change-pull endpoint with bounded pages, explicit continuation cursor and `has_more` indicator.
- Added monotonic acknowledgement endpoint. A device cannot acknowledge a revision that was not delivered or move its cursor backwards.
- Repeated pulls return unacknowledged events. Pagination can continue from a delivered page boundary.
- Android devices are explicitly blocked from unscoped company-wide change delivery until subscription and scope filtering exist.

**Migration and validation:**
- Pre-implementation checkpoint: `00_Project_Control/Backups/Sync_outbox_preimplementation_20261130_103926/`.
- Migration `c713de4478a8_add_durable_sync_outbox_revisions_and_.py` applied. Its composite source-change key is created before dependent tables; device and conflict integrity checks are explicit.
- Migration `5fc228ac1ff8_expand_inbound_sync_base_revision_to_.py` applied to widen base revision to BigInteger.
- Current Alembic head: `5fc228ac1ff8`.
- Targeted sync tests: 3 passed; GM paging/ack test: 1 passed; Android scope-block test: 1 passed.
- Full backend suite: **220 passed in 82.50 seconds**.
- Alembic check: no new upgrade operations detected.
- Python compile check passed.
- `git diff --check` passed for tracked files.
- Test-created sync sequence, entity revision, outbox and conflict records were cleaned up; all four tables are empty.
- Post-implementation checkpoint: `00_Project_Control/Backups/Sync_outbox_checkpoint_20261130_105031/`; source archive and PostgreSQL dump verified; SHA-256 checksums recorded.

**Critical boundaries:**
- Existing operational write endpoints are not all integrated with the outbox. Until every in-scope mutation records an event in the same transaction, there is no complete change feed.
- Inbound processor, conflict resolution, two-GM authority rules, Android scope filters, local client databases, local journals, replay/reconciliation, full GM replicas, snapshot/bootstrap, tombstone pruning, offline auth, failover and field acceptance remain outstanding.
- Outbox producers must whitelist fields and must not include credentials, restricted clinical data or binary content.
- No claim of multi-master or production-ready offline operation is permitted.

**Documentation:** Added implementation addendum to SYNC-001; updated Database Completion Audit and Project Continuity Brief section 19.

**Next action:** Integrate outbox writes into existing business mutation services and define record-specific conflict/authority rules. Maintain Android block until scope filtering is implemented. No files staged, committed or pushed.


## 30 November 2026 — DM-004 machinery register and operational history foundation

**Status:** Initial machinery database foundation implemented, migrated and regression-tested. Maintenance/workshop/fuel/parts workflows remain outstanding.

**Implemented models:**
- `MachineryCategory` and `MachineryType` for company-controlled equipment classifications and type-level meter/operator/pre-start requirements.
- `MachineryTypeAuthorisationRequirement` linking equipment types to existing authorisation definitions and minimum levels.
- `MachineryAsset` for permanent asset identity, company asset code, type, manufacturer/model, serial/registration, manufacture/acquisition/commissioning dates and lifecycle state.
- `MachineryLifecycleEvent` for append-only lifecycle history.
- `MachineryOwnershipPeriod` for owned, leased, rented, contractor-supplied, loaned and other ownership/supply periods.
- `MachineryLocationEvent` using existing reusable `ProjectLocation` records and external-location descriptions.
- `MachineryOperationalStatusEvent` for availability/readiness history.
- `MachineryProjectAssignment` for date/time-ranged project allocation.
- `MachineryOperatorAssignment` with employee-specific authorisation and supervised/trainee supervisor-authorisation relationships.
- `MachineryMeterReading` for hour meter, odometer and other readings with source and unit.

**Integrity controls:**
- Company-safe foreign keys across machinery, employee, authorisation, project and location records.
- Unique company asset codes and optional serial/registration identifiers.
- One current ownership period and one current project assignment per asset.
- One active machinery assignment per employee.
- Supervised/trainee assignment requires a distinct supervisor and authorisation grant belonging to that supervisor.
- Meter readings cannot be negative and type/unit combinations are constrained.
- Lifecycle, location, readiness and meter history are separate records.

**Migration and validation:**
- Pre-implementation checkpoint: `00_Project_Control/Backups/DM004_machinery_core_preimplementation_20261130_105447/`.
- Migration `c79c923fe0ec_add_machinery_asset_register_and_.py` applied for the ten core machinery tables.
- Migration `638bb4a57d4d_add_machinery_lifecycle_history.py` applied for lifecycle events.
- Current Alembic head: `638bb4a57d4d`.
- Targeted machinery tests: **2 passed**.
- Full backend suite: **222 passed in 83.14 seconds**.
- Alembic check: no new upgrade operations detected.
- Python compile check passed.
- `git diff --check` passed for tracked files.
- All 11 machinery tables contain zero rows after test cleanup.
- Post-implementation checkpoint: `00_Project_Control/Backups/DM004_machinery_core_checkpoint_20261130_110532/`; source archive and PostgreSQL dump verified; SHA-256 checksums recorded.

**Important boundaries:**
- Maintenance plans/events, pre-start inspections, defects, breakdowns, repairs, workshop labour, parts, fuel, telematics ingestion and machinery APIs are not implemented.
- The operator eligibility service must still verify authorisation status, effective dates, scope code, level and safety restrictions.
- Meter monotonicity/correction workflow remains a service responsibility.
- Contractor identity and procurement integration remain outstanding.
- No machinery records are present in SPETD; test records were cleaned up.

**Documentation:** Added DM-004 implementation addendum; updated Database Completion Audit and Project Continuity Brief section 20.

**Next action:** Complete machinery maintenance, inspections, defects, breakdowns and repairs, then connect parts/diesel to inventory. Implement safety restrictions before operational operator assignment becomes available. No files staged, committed or pushed.


## 30 November 2026 — DM-004 maintenance plans and scheduled events

**Status:** Maintenance plan and event database foundation implemented, migrated, tested and schema-checked.

**Implemented:**
- `MachineryMaintenancePlan`: company-scoped maintenance interval plan, targeting exactly one machine type or one specific asset; maintenance classification; calendar-day, operating-hour or kilometre interval; optional warning threshold; effective dates and active state.
- `MachineryMaintenanceEvent`: scheduled/due/overdue/in-progress/completed/deferred/cancelled occurrence, linked to an asset and optionally to a plan; due date and/or meter trigger; start/completion time; completion meter and performer; next due date/meter; deferral evidence; reference and notes.

**Integrity controls:**
- Composite company-safe foreign keys to machinery type/asset, plan, employee performer and creator membership.
- Plan target is exclusive (type or asset), plan code unique per company and uppercase, name non-empty, interval positive, warning threshold non-negative and effective dates ordered.
- Event requires a due date or meter trigger; meter values are non-negative and type-compatible.
- In-progress requires a start timestamp; completed requires completion timestamp and performer; deferred requires a date and non-empty reason; completion cannot precede start.
- Consolidated a duplicate model-side meter-type check into one constraint matching the applied database migration.

**Migration and validation:**
- Pre-implementation checkpoint: `00_Project_Control/Backups/DM004_maintenance_plan_preimplementation_20261130_110655/`.
- Migration `47edcc2309de_add_machinery_maintenance_plans_and_.py` applied.
- Current Alembic head: `47edcc2309de`.
- Focused maintenance test: **1 passed**.
- Full backend suite: **223 passed in 118.78 seconds**.
- Alembic model/schema check: no new upgrade operations detected.
- Python compile check passed.
- All 13 machinery tables contain zero rows after test cleanup.
- Public PostgreSQL table count: 91.

**Boundaries:**
- Due-date/meter calculation, automatic event generation, plan versioning/approval and maintenance performer eligibility remain outstanding.
- Inspections, defects, breakdowns, repair jobs, workshop labour, parts, fuel, telematics and APIs remain outstanding.
- No machinery operational data was entered; all test records were cleaned up.

**Documentation:** Updated DM-004 logical data-model implementation addendum, Database Completion Audit, Project Continuity Brief section 20 and this progress log.

**Next action:** Implement machinery pre-start/periodic inspections, defect reporting, breakdowns and repair/workshop job foundations. Then add DM-008 safety restrictions and integrate parts/diesel with DM-005 inventory. No files staged, committed or pushed.


## 30 November 2026 — DM-004 inspections, defects, breakdowns and repair foundations

**Status:** Seven machinery inspection/workshop database tables implemented, migrated and regression-tested. This is a database foundation, not yet the field reporting or workshop application.

**Implemented structures:**
- `MachineryInspection`: dated asset inspection, inspector, inspection type, condition/outcome, project/location context, summary, recommended action and restrictions.
- `MachineryBreakdown`: original operator/field report with asset, reporter, date/time, project/location, description, symptoms, stopped/safety flags, operational impact, initial response and status. Resolution requires timestamp and notes.
- `MachineryDefect`: persistent asset defect, optionally linked to an inspection and/or breakdown, reporter, assigned mechanic, category, severity, safety flag, operational restriction, immediate action and resolution evidence.
- `MachineryRepair`: separate repair work package with unique company repair code, asset, optional breakdown, priority/status, diagnosis, work performed, external assistance, start/completion/time spent, tests and readiness/return-to-service evidence.
- `MachineryRepairDefect`: many-to-many link allowing one repair to address multiple defects and one defect to be handled by multiple repair activities.
- `MachineryRepairAssignment`: date-ranged mechanic assignment. Multiple mechanics can be assigned; no workshop supervisor role is assumed.
- `MachineryRepairProgressEvent`: employee-attributed diagnosis, work, test, status and readiness history.

**Integrity controls:**
- Company-safe composite foreign keys throughout.
- Inspection/breakdown/defect/repair links are constrained to the same physical machine, not merely the same company.
- Critical safety-related defects require an operational restriction.
- Resolved breakdowns require resolution time and notes.
- Repair lifecycle requires start/completion timestamps where applicable. Return-to-service requires a mechanic, timestamp and explicit readiness outcome; restricted readiness requires written restrictions.
- Mechanic assignments cannot end before they start and duplicate active assignments are prevented.
- Repair progress event types and status values are constrained.

**Migration and validation:**
- Pre-implementation checkpoint: `00_Project_Control/Backups/DM004_maintenance_plan_checkpoint_20261130_150338/`.
- Post-implementation checkpoint: `00_Project_Control/Backups/DM004_inspection_repair_checkpoint_20261130_151037/`.
- Migration `b93c5698c056_add_machinery_inspection_defect_.py` applied.
- Current Alembic head: `b93c5698c056`.
- Focused maintenance/inspection/repair tests: **2 passed**.
- Full backend suite: **224 passed in 129.66 seconds**.
- Alembic model/schema check: no new upgrade operations detected.
- Python compile check passed.
- `git diff --check` passed.
- All 20 machinery tables contain zero rows after test cleanup.
- Public PostgreSQL table count: 98.

**Boundaries:**
- Inspection templates, operator-facing breakdown reporting API, notifications, mechanic allocation/state-transition services and workshop labour/time capture remain outstanding.
- Repair return-to-service is not yet integrated with machine operational-status history or DM-008 safety restrictions. A repair record must not be treated as permission to operate.
- Parts/fuel inventory integration, document attachments, telematics and sync event producers remain outstanding.
- No operational machinery data was entered; test-created records were cleaned up. Audit history from the one pre-migration failed test attempt remains preserved; its temporary company/user and machinery records were removed.

**Documentation:** Updated DM-004 logical data-model addendum, Database Completion Audit, Project Continuity Brief section 20 and this progress log.

**Next action:** Implement DM-008 operational safety restrictions and authoritative machine return-to-service controls before connecting operator assignment workflows. Then integrate repair parts/diesel with DM-005 inventory and add due automation/API workflows. No files staged, committed or pushed.


## 30 November 2026 — DM-008 hazard, stop-work and operational restriction foundation

**Status:** Five safety database tables and database-level machinery interlocks implemented and migrated. This is not a complete safety application.

**Implemented:**
- `SafetyHazard`: permanent hazard code, reporter/time, optional machine/project/location, company-configurable category code, severity/status, description, immediate action, follow-up owner and resolution evidence.
- `SafetyStopWorkAction`: immediate stop-work decision, actor/time/scope/reason/protective measures, optional hazard link and controlled resumption evidence; supports management approval requirement.
- `SafetyStopWorkTarget`: typed employee/machine/project/location/department target links.
- `SafetyOperationalRestriction`: durable restriction with source, type/severity/reason/scope code/controls, review/expiry, imposing employee, optional management approval and formal clearance evidence.
- `SafetyRestrictionTarget`: typed employee/machine/project/location/department target links.

**Database-enforced safety controls:**
- Company-safe foreign keys and exactly-one-target shape checks.
- Partial unique indexes prevent duplicate target rows.
- Stop-work resumption requires named employee/time/written explanation; management approval required where flagged.
- Restriction clearance requires GM/company member, time and written evidence; management approval required where flagged.
- Machine restriction target insertion automatically creates a linked `restricted` machinery operational-status event.
- PostgreSQL triggers block active/review-pending machine restrictions from new operator assignment, project allocation, available/assigned machine status and repair return-to-service.
- Employee-target restrictions can be scoped to a machinery type code; unscoped employee restrictions block machine operator assignment.
- Clearing a restriction does not itself mark the machine available.

**Migration and validation:**
- Pre-implementation checkpoint: `00_Project_Control/Backups/DM008_safety_restrictions_preimplementation_20261130_151142/`.
- Migrations `b2769a668879_add_safety_hazards_stop_work_and_.py` and `cbed6e001115_make_safety_hazard_categories_.py` applied.
- Current Alembic head: `cbed6e001115`.
- Focused safety interlock test: **1 passed**.
- Full backend suite: **225 passed in 114.00 seconds**.
- Alembic model/schema check: no new upgrade operations detected.
- Python compile check passed.
- Five safety tables contain zero rows after test cleanup; all machinery test tables remain empty.
- Public PostgreSQL table count: 103.
- `git diff --check` passed.

**Boundaries:**
- No safety APIs, UI or safety-specific permission catalogue yet. Role authority (Team Clerk immediate stop-work, Team Leader technical authority, GM approval/restoration) must be enforced by future services.
- Incident/injury, investigation, corrective action, emergency/evacuation, clinical medical privacy and contractor/visitor safety domains remain outstanding.
- Employee authorisation suspension/restoration must integrate with DM-018; no duplicate authorisation catalogue was created.
- Expiry, review and clearance are explicit workflows; no automatic timer or work resumption is implemented.
- No operational safety records were entered; test-created records were cleaned up.

**Documentation:** Added DM-008 implementation addendum; updated DM-004 safety integration note, Database Completion Audit, Project Continuity Brief section 21 and this progress log.

**Next action:** Continue DM-008 incident/investigation/corrective-action and authorisation restriction foundations, then proceed to DM-005 inventory/warehouse and integrate repair parts/diesel. No files staged, committed or pushed.


## 30 November 2026 — DM-005 inventory identity, locations, ledger and counts

**Status:** Six inventory tables, one derived balance view and database transaction guards implemented and migrated. This is the core stock ledger foundation, not yet a complete warehouse workflow.

**Implemented:**
- `InventoryItem`: central company-wide item identity, item code, configurable category, description, manufacturer/part number/barcode, stock method, base unit, package details, container capacity and item-level minimum threshold.
- `InventoryLocation`: warehouse/storage-area/shelf/workshop/project-site/vehicle hierarchy with optional site/project context.
- `InventoryStockTransaction`: draft/posted/voided movement document with unique code, type, timestamp, source reference, creator/poster and void evidence.
- `InventoryStockTransactionLine`: positive item movement with unit, condition, from/to locations and optional container states.
- `InventoryStockCount`: physical count session with employee, review evidence and adjustment transaction reference.
- `InventoryStockCountLine`: system quantity vs physical count snapshot.
- `inventory_stock_balances` PostgreSQL view: derived from posted movement lines only; calculates balances by item/location/condition/container state and full-container litre equivalents.

**Integrity controls:**
- Company-safe foreign keys and per-company item/location/transaction identity.
- Duplicate prevention for item codes, barcodes, manufacturer part numbers and location/transaction codes.
- Unit must match item base unit; transaction type must match movement line type and location direction.
- Full/empty container items use whole drums only, base unit `drum` and positive capacity; other stock methods cannot use drum states.
- Container reclassification records full-to-empty or empty-to-full at the same location.
- Posting is blocked if any item/location/condition/container bucket would become negative.
- Posted transaction headers/lines cannot be edited or deleted. Corrections use new adjustment movements.
- Item stock method/base unit/container capacity cannot change after posted movements exist.
- Count lines can only change while count is draft; review requires named reviewer/time; posting requires a posted adjustment transaction.

**Diesel rule validation:** Three full 200 L drums received, one partly used drum reclassified as empty: derived balance is two full drums (400 L full-drum capacity) and one empty drum. The model does not invent exact residual volume for the partly used drum.

**Migration and validation:**
- Pre-implementation checkpoint: `00_Project_Control/Backups/DM005_inventory_core_preimplementation_20261130_152110/`.
- Migration `36f05b8e39f4_add_inventory_items_locations_ledger_.py` applied.
- Current Alembic head: `36f05b8e39f4`.
- Focused inventory ledger/diesel/count test: **1 passed**.
- Full backend suite: **226 passed in 97.75 seconds**.
- Alembic model/schema check: no new upgrade operations detected.
- Python compile check passed.
- `git diff --check` passed.
- All six inventory tables contain zero rows after test cleanup.
- Public PostgreSQL table count: 109.

**Boundaries:**
- Expected deliveries, suppliers, purchase-order receipt, discrepancies, stock requests, Team Clerk acknowledgements, storekeeper issue authority and emergency issue workflows remain outstanding.
- Per-location reorder thresholds, persistent low-stock/diesel alerts, reservations, project allocations and stock-in-transit workflow remain outstanding.
- Individual tool accountability, returns, missing/damaged tools and machinery repair parts/diesel integration remain outstanding.
- APIs, permissions, offline sync, barcode support, attachments and dashboards remain outstanding.
- Financial valuation/accounting remains deferred.
- All test transactions/counts were rolled back; no operational inventory data was entered.

**Documentation:** Added DM-005 implementation addendum; updated Database Completion Audit, Project Continuity Brief section 22 and this progress log.

**Next action:** Complete receiving and stock request/issue workflows, per-location thresholds and reservations, then connect repair parts/diesel issue to machinery and project domains. No files staged, committed or pushed.


## 30 November 2026 — DM-005 goods receipts, stock requests and per-location reorder thresholds

**Status:** Five additional inventory workflow tables, two read-only views and database-enforced receipt/request controls implemented and migrated.

**Implemented:**
- `InventoryGoodsReceipt` / `InventoryGoodsReceiptLine`: physical delivery record with supplier/delivery references, expected/received/accepted/rejected quantities, stock condition, container state and linked posted receipt transaction.
- `InventoryStockRequest` / `InventoryStockRequestLine`: internal stock request with draft/submitted/approved/partially-approved/rejected/cancelled/fulfilled lifecycle, requested and approved quantities, technical specification and optional project context.
- `InventoryReorderThreshold`: minimum quantity by item, location, stock condition and optional full/empty drum state.
- `inventory_stock_availability`: derived on-hand quantity, threshold and below-minimum indicator.
- `inventory_stock_request_fulfilment`: approved, issued and outstanding quantity per request line, derived from posted issue movements.

**Integrity controls:**
- Goods receipt lines reconcile received = accepted + rejected. Receipt posting requires a linked posted receipt transaction accounting for every accepted unit exactly.
- Receipt movement lines must match the receipt's item, unit, location, condition, container state and accepted quantity. Rejected units never enter stock.
- Stock requests must be submitted before approval/rejection. Full/partial approval requires a named company member and timestamp.
- Request-linked issue movements must match the approved item/unit/container state. Cumulative posted issues cannot exceed approved quantity.
- Requests cannot be marked fulfilled while approved quantity remains outstanding.
- Reorder thresholds must match item unit and full/empty stock method.

**Migration and validation:**
- Pre-implementation checkpoint: `00_Project_Control/Backups/DM005_receiving_requests_preimplementation_20261130_153018/`.
- Migration `836590ad8e84_add_inventory_receiving_requests_and_.py` applied.
- Current Alembic head: `836590ad8e84`.
- Focused inventory tests: **2 passed**.
- Full backend suite: **227 passed in 91.59 seconds**.
- Alembic model/schema check: no new upgrade operations detected.
- Python compile check passed.
- `git diff --check` passed.
- All 11 inventory tables contain zero rows after test rollback.
- Public PostgreSQL table count: 114.

**Boundaries:**
- Supplier master and purchase-order integration remain outstanding.
- Team Clerk acknowledgement, storekeeper issue authority, delegated limits and emergency issue regularisation require role-authorised services/API.
- Reservations/project allocations, low-stock/diesel alerts and escalation remain outstanding.
- Reusable tool accountability, stock-in-transit and repair parts/fuel integration remain outstanding.
- No operational inventory data was entered; tests were rolled back.

**Documentation:** Expanded DM-005 implementation addendum, Database Completion Audit, Project Continuity Brief section 22 and this progress log.

**Next action:** Complete reservations/project allocations, persistent low-stock/diesel alerts, reusable tool accountability and procurement integration. No files staged, committed or pushed.


## 30 November 2026 — DM-005 stock reservations and reserved-vs-available balances

**Status:** Reservation table, fulfilment view, reserved/available balance extension and concurrency-aware database guards implemented and migrated.

**Implemented:**
- `InventoryStockReservation`: approved request line quantity committed to a specific item, location and optional project; status active/fulfilled/released/cancelled.
- `inventory_stock_reservation_fulfilment`: reserved, issued and outstanding quantities derived from posted issue movements.
- `inventory_stock_availability` extended with `quantity_reserved` and `quantity_available`; below-minimum checks now consider available stock after reservations.
- `InventoryStockTransactionLine.reservation_id` links an issue movement to the reservation it fulfils.

**Integrity controls:**
- Reservation requires an approved/partially approved request line and matching item/unit/container state.
- Reservation cannot exceed the remaining approved request quantity or the physical uncommitted stock at the selected location.
- Advisory transaction locks serialize reservations and stock postings for the same physical stock bucket and request line.
- Reservation-linked issue must match reservation item/location/condition/container state and cannot exceed its outstanding quantity.
- Multi-line issue transactions cannot collectively exceed a reservation.
- Unreserved issues/transfers/adjustments cannot consume stock already committed to active reservations.
- Reservation cannot be marked fulfilled until the full reserved quantity has been issued; release/cancellation requires named actor, time and reason.

**Migration and validation:**
- Pre-implementation checkpoint: `00_Project_Control/Backups/DM005_reservations_preimplementation_20261130_154200/`.
- Migration `e4fd5702884b_add_stock_reservations_and_available_.py` applied.
- Current Alembic head: `e4fd5702884b`.
- Focused inventory tests: **2 passed**.
- Full backend suite: **227 passed in 90.69 seconds**.
- Alembic model/schema check: no new upgrade operations detected.
- Python compile check passed.
- `git diff --check` passed.
- All 12 inventory tables contain zero rows after test rollback.
- Public PostgreSQL table count: 115.

**Boundaries:**
- No reservation event-history table or API/UI/role permissions yet.
- Project allocation workflow and reservation expiry/release automation remain outstanding.
- Persistent low-stock/diesel alert records, notifications and escalation remain outstanding.
- Reusable tool accountability, supplier/PO integration and stock-in-transit remain outstanding.
- All test reservations and issue transactions were rolled back; no operational stock was entered.

**Documentation:** Updated DM-005 implementation addendum, Database Completion Audit, Project Continuity Brief section 22 and this progress log.

**Next action:** Implement persistent low-stock/diesel alerts, then reusable tool accountability and procurement integration. No files staged, committed or pushed.


## 30 November 2026 — DM-005 persistent low-stock and diesel reorder alerts

**Status:** Persistent reorder alert records, append-only alert event history and automatic database refresh logic implemented and migrated.

**Implemented:**
- `InventoryReorderAlert`: persistent alert cycle for one active item/location/condition/container threshold, with open/acknowledged/resolved state and detection/acknowledgement/resolution evidence.
- `InventoryReorderAlertEvent`: append-only history for opened, acknowledged, reconfirmed and resolved events.
- `inventory_stock_availability` supplies on-hand less active reservations to the alert calculation.
- Threshold creation/change/deactivation, posted stock movements and reservation changes refresh affected alerts.
- Shortage opens an alert; continued shortage refreshes its quantity/time; stock recovery or threshold deactivation resolves it; a later shortage creates a new alert cycle.
- Management acknowledgement requires named member/time evidence and automatically records an immutable event.

**Integrity and migration checks:**
- Added a composite unique key to `(inventory_reorder_thresholds.id, company_id)` for tenant-safe alert foreign keys.
- Alert identity is immutable; resolved alerts cannot be changed; alert records cannot be deleted.
- Alert event history cannot be updated or deleted.
- Migration `7ef238a53297_add_persistent_inventory_reorder_alerts.py` applied.
- Tested downgrade from `7ef238a53297` to `e4fd5702884b` and re-upgrade to `7ef238a53297`; both directions succeeded.
- Alembic model/schema check: no new upgrade operations detected.
- Full backend suite: **227 passed in 137.49 seconds**.
- Focused receipt/request/reservation/threshold/alert test: **1 passed**.
- Python compile and `git diff --check` passed.
- Public PostgreSQL table count: 117.
- All 14 inventory tables are empty after test cleanup.

**Documentation:** Updated DM-005 implementation addendum, Database Completion Audit, Project Continuity Brief section 22 and this progress log.

**Remaining:** Notification delivery, escalation, acknowledgement permissions/API/UI, dashboards, supplier/PO integration, storekeeper and Team Clerk workflows, tool accountability, stock-in-transit and machinery parts/fuel integration.

**Next action:** Complete role-authorised inventory APIs and operational storekeeper/Team Clerk workflows, then supplier/PO integration and tool accountability. No files staged, committed or pushed.


## 30 November 2026 — DM-005 initial authenticated inventory API

**Status:** Initial company-scoped FastAPI inventory endpoints implemented. The backend API surface is still partial and is not yet a complete storekeeper workflow.

**Implemented endpoints:**
- Item catalogue list/create.
- Physical storage location list/create.
- Stock availability filters by item, location and below-minimum state, returning on-hand/reserved/available/threshold/full-container fields.
- Per-location reorder threshold creation.
- Persistent reorder alert listing, append-only event history and management acknowledgement.
- Goods receipt list/create/post. Posting creates a linked stock receipt transaction from accepted quantities only; an entirely rejected delivery is recorded as rejected without adding stock.
- Internal stock request list/create/submit/decision, with approved/partially-approved/rejected outcomes and explicit per-line quantities.

**Controls:**
- Company-scoped permission checks and authenticated sessions.
- Audit events for create/post/submit/decision/acknowledgement actions.
- PostgreSQL triggers remain authoritative for receipt posting, request decisions, stock balances and reservation/alert invariants.
- Receipt is linked to its draft stock transaction before posting; request line decisions are flushed before the request header decision.
- Cross-company access test confirms an unknown company scope is not disclosed.
- Test cleanup disables database history triggers only within the test transaction, removes temporary test data, and restores all triggers before commit.

**Validation:**
- New inventory API end-to-end tests: **2 passed**.
- Full backend suite: **229 passed in 107.11 seconds**.
- Alembic model/schema check: no new upgrade operations detected.
- Python compile check passed.
- Current Alembic head remains `7ef238a53297`.
- Public database table count remains 117.
- All 14 inventory tables are empty after test cleanup.
- No disabled inventory user triggers remain.
- `git diff --check` passed.

**Boundaries:**
- Current API uses broad `inventory.read` / `inventory.manage` permissions. Granular requester, approver, storekeeper, Team Clerk, adjustment and acknowledgement permissions are not yet defined.
- Stock issue, return, transfer, adjustment, physical count/reconciliation, container reclassification and reservation endpoints remain outstanding.
- Item/location update/deactivation, threshold list/update/deactivation, stock request line fulfilment and reservation lifecycle APIs remain outstanding.
- Supplier/PO integration, tool accountability, stock-in-transit, notifications/escalation, attachments, offline sync and UI remain outstanding.

**Documentation:** Updated inventory data-model implementation addendum, Database Completion Audit, Project Continuity Brief section 22 and this progress log.

**Next action:** Define granular inventory roles/permissions and implement issue/reservation/return workflows. No files staged, committed or pushed.

## 30 November 2026 — Git consolidation milestone

Committed the accumulated cross-model and operational-domain implementation sequence locally as `6336745` (`Implement operational management domains and inventory API`). The commit contains 168 project source/documentation files and excludes local backups, database dumps, source archives and generated review-source bundles. Before commit, the full backend suite passed (229 tests), Python compilation passed, Alembic reported no model/schema drift, database revision was `7ef238a53297`, and the web client production build passed. The branch is one commit ahead of `origin/main`; nothing was pushed. Two local review-source text artifacts remain untracked and preserved. Next: design and test granular inventory permissions before extending stock issue, reservation and return APIs.


## 30 November 2026 — DM-005 granular inventory permissions

**Status:** The initial authenticated inventory API now uses 14 endpoint-specific permissions instead of broad inventory.read / inventory.manage checks.

**Permission boundaries:**
- Item catalogue: inventory.items.read, inventory.items.manage.
- Locations: inventory.locations.read, inventory.locations.manage.
- Stock balances: inventory.stock.read.
- Reorder thresholds: inventory.thresholds.manage.
- Alerts: inventory.alerts.read, inventory.alerts.acknowledge.
- Goods receipts: inventory.receipts.read, inventory.receipts.receive.
- Stock requests: inventory.requests.read, inventory.requests.create, inventory.requests.submit, inventory.requests.approve.

Legacy broad permission records remain catalogued but are not accepted by current inventory endpoints. Regression coverage confirms that an old broad inventory.manage grant cannot bypass the granular item-management guard, and that stock request approval is independent from goods receiving.

The existing development company_admin role was explicitly granted all 14 granular permissions in an audited transaction (access_control.inventory_permissions_migrated). No other role received new grants. Future initial administrator bootstraps copy the expanded company administrator template.

**Business authority findings:**
- Team Clerks prepare and submit stock requests for their assigned projects.
- Team Leaders provide technical requirements and recommendations; their appointment does not itself confer stock approval authority.
- Team Clerks may receive explicit delegated approval authority within management-defined value limits. The current request model does not yet calculate request value or enforce a monetary delegation limit, so this approval grant must remain restricted until implemented.
- Storekeepers control physical stock transactions but do not gain purchasing or project-priority authority.
- Current inventory permissions remain company-scoped. Project/warehouse scope is required before granting operational staff project-level access.
- No Storekeeper, Team Clerk or Team Leader inventory role template is assigned yet; the scope and delegation rules must be completed first.

**Validation:**
- Focused catalogue/inventory tests: 8 passed.
- Full backend suite: 230 passed in 129.47 seconds.
- Python compile check passed.
- Alembic model/schema check: no new upgrade operations detected.
- git diff --check passed.
- Current Alembic head remains 7ef238a53297; no schema migration was required.

**Next action:** Implement delegated approval limits and project/warehouse scope, then stock issue, reservation, return and Team Clerk acknowledgement workflows. No files staged, committed or pushed for this slice.
## 30 November 2026 — DM-005 physical issue and receipt acknowledgement

**Status:** Added the physical stock issue record and first authenticated issue/acknowledgement workflows.

- Added inventory_stock_issues, linked by company-safe foreign keys to the approved request, source location, receiving employee, posted stock transaction and responsible users.
- Added a PostgreSQL guard requiring a posted issue transaction and verifying that every issue movement belongs to the same request and source location. Issue identity and posting details are immutable; a posted issue may transition only once to acknowledged with actor and timestamp evidence. Issue records cannot be deleted.
- Issue transaction lines support reservation references. API and database controls enforce reservation/request/item/location/unit/container matching and prevent issuing beyond reserved or approved quantities.
- Added GET /stock-issues, POST /stock-issues and POST /stock-issues/{issue_id}/acknowledge. Receipt acknowledgement is separate from physical issue and creates no stock movement.
- Request create/submit/approve and acknowledgement checks support company-wide or exact-project permission scope where project-linked. Goods receipt and stock issue write actions support company-wide, exact-site or exact-project scope derived from the inventory location.
- Added inventory.stock.issue, inventory.issues.read and inventory.issues.acknowledge. The company administrator template includes these capabilities; the existing development company administrator role received them in an audited transaction. No operational role template has been assigned.
- Q-INV-003 remains open. Monetary delegated approval remains disabled until management decides the SBD limit, categories, escalation and anti-splitting rules. Read-list filtering and full scope coverage remain outstanding.

**Validation:** Full backend suite 230 passed in 115.31 seconds; Python compile passed; Alembic check found no model/schema drift. Current revision 40f632389ee5. Public PostgreSQL base tables 118; inventory tables 15. Issue table empty after test cleanup; issue immutability trigger enabled; no inventory user triggers disabled. git diff --check passed.

**Next action:** Complete reservation lifecycle APIs, returns and transfers, then stock adjustment and physical count/reconciliation. Continue scope enforcement before assigning operational roles. No files staged, committed or pushed.


## 30 November 2026 — DM-005 reservation lifecycle API

**Status:** Added authenticated reservation create/list/release endpoints and automatic reservation fulfilment during stock issue posting. The existing reservation schema and PostgreSQL controls were reused; no new migration was required.

- GET /stock-reservations supports request-line, location and status filters.
- POST /stock-reservations reserves available stock only for an approved request line. Item, project, unit and container state are derived from the request line/header.
- POST /stock-reservations/{reservation_id}/release requires a reason and records release actor/time.
- When a posted issue fully consumes a reservation, the API closes that reservation as fulfilled in the same transaction. Partial issues leave it active with a derived outstanding quantity.
- Added inventory.reservations.read, inventory.reservations.create and inventory.reservations.release. The company administrator template and development company administrator role receive the permissions; the latter was updated in an audited role-permission transaction. The test Storekeeper role receives only issue/reservation capabilities and cannot approve or acknowledge.
- End-to-end tests cover reservation creation, reserved issue, automatic fulfilment, release, unreserved issue, approval/issue/acknowledgement separation of duties and database immutability.

**Validation:** Full backend suite 230 passed in 123.74 seconds. Alembic check found no schema drift; current revision remains 40f632389ee5. Python compile passed. Reservation and issue tables are empty after test cleanup; no inventory user triggers are disabled. git diff --check passed.

**Next action:** Continue DM-005 with return and transfer workflows, then adjustments and physical count/reconciliation. Complete read-scope filtering before enabling operational role templates. Keep delegated monetary approval disabled until Q-INV-003 is decided. No files staged, committed or pushed.
## 30 November 2026 — Local inventory milestone commit

Committed the physical stock issue, independent receipt acknowledgement, separation-of-duties controls and reservation lifecycle API as d5a58d8 (Implement inventory issue and reservation workflows). The commit contains 11 explicitly staged files. The two untracked review-source files were excluded and preserved. Full backend suite passed (230 tests in 123.74 seconds), Alembic check reported no schema drift, migration downgrade/re-upgrade passed, and the live development database is at revision 40f632389ee5. Branch main is now four commits ahead of origin/main. Nothing was pushed.

**Next action:** Continue DM-005 with returns and transfers, then stock adjustments and physical count/reconciliation. Do not enable operational role templates until read-scope filtering and delegated-authority rules are complete.


## 30 November 2026 — DM-005 controlled stock returns

**Status:** Added draft and posted return workflows tied to exact original issue movements.

- Added inventory_stock_returns and inventory_stock_return_lines, plus a return-line link on stock transaction lines.
- Each return line references the exact original issue transaction line. Database triggers verify the original posted issue, matching item/unit, and cumulative posted returns not exceeding issued quantity. Original issue-line row locking serializes competing returns.
- Return transactions must be linked to a draft return header; every return movement must match one return line and the receiving location. Posted return headers/lines are immutable.
- Return condition maps to stock disposition: usable -> available; incomplete/requires inspection -> quarantined; damaged/unusable -> damaged. Container state is separately recorded, allowing full-to-empty drum returns.
- The original issue-line UUID is trigger-validated rather than FK-linked to avoid a circular FK dependency between stock transaction lines and return lines. Trigger validates company, issue header, transaction, movement, item and unit.
- Added GET /stock-returns, POST /stock-returns and POST /stock-returns/{return_id}/post. Added inventory.returns.read and inventory.returns.receive. Return receiving checks company/site/project scope for the receiving location.
- End-to-end tests cover usable/damaged returns, original issue linkage, over-return rejection and available-vs-damaged balances.

**Validation:** Full backend suite 230 passed in 124.17 seconds. Alembic downgrade/re-upgrade passed; Alembic check found no schema drift. Current revision 8822144b8552. Public tables 120; inventory tables 17; granular inventory permissions 22. Return, issue and reservation tables empty after test cleanup; no inventory user triggers disabled. git diff --check passed.

**Next action:** Implement transfers with a proper in-transit state, then stock adjustments and physical count/reconciliation. Complete read-scope filtering before enabling operational role templates. Keep monetary delegated approval disabled until Q-INV-003 is decided. No files staged, committed or pushed.
## 30 November 2026 — Local controlled-return milestone commit

Committed the controlled stock return schema, PostgreSQL guards, draft/post API, condition-based stock disposition, tests and documentation as adce669 (Implement controlled inventory returns). Eleven explicitly selected files were committed. The two external review-source files remain untracked and untouched. Branch main is now five commits ahead of origin/main. Nothing was pushed.

Validation at commit: full backend suite 230 passed in 124.17 seconds; Alembic downgrade/re-upgrade passed; Alembic check no drift; current DB revision 8822144b8552; 120 public tables and 17 inventory tables. Return/issue/reservation tables empty after test cleanup; no inventory user triggers disabled.


## 30 November 2026 — DM-005 controlled inter-location stock transfers

**Status:** Implemented and validated — draft, dispatch, partial receipt and final receipt workflows.

**Database and ledger**
- Added four company-scoped tables: inventory_stock_transfers, inventory_stock_transfer_lines, inventory_stock_transfer_receipts and inventory_stock_transfer_receipt_lines.
- Added transfer_line_id and transfer_receipt_line_id links to inventory_stock_transaction_lines.
- Migrations: 636eead834b9 (controlled transfers and in-transit view) and 3faf7fbb8546 (unique stock-bucket and receipt-line constraints).
- A draft transfer does not affect stock. Dispatch posts an outbound issue movement at the source and records the exact linked transfer lines. Stock is removed from source availability at dispatch.
- Each physical arrival is a separate posted receipt event. Receipts can be partial and repeated. Destination stock increases only when the actual receipt is posted.
- inventory_stock_in_transit derives dispatched quantity less all posted receipt quantities. It is excluded from both source and destination on-hand balances.
- Receipt condition is recorded at arrival: available, quarantined or damaged. Full/empty container state must remain unchanged during transit.
- Database triggers validate source/destination, transaction type, linked transfer line, quantity, unit, condition, container state, receipt totals and lifecycle evidence. Posted records are immutable.
- Existing reserved-stock availability trigger serializes stock buckets and prevents dispatching quantities already committed to active reservations. Unique constraints prevent duplicate transfer buckets and duplicate line entries within one receipt event.
- A formal missing/lost-in-transit discrepancy workflow is not implemented. Any unreceived quantity remains visible as in transit until received or a separately authorised discrepancy process is added.

**API and permissions**
- GET /transfers and GET /transfers/{id}/lines.
- GET /transfers/{id}/receipts and GET /transfers/{id}/receipts/{receipt_id}/lines expose physical arrival history.
- GET /transfers/in-transit.
- POST /transfers creates a draft.
- POST /transfers/{id}/dispatch posts the source movement.
- POST /transfers/{id}/receive records and posts one physical arrival event.
- Added inventory.transfers.read/create/dispatch/receive. Create/read require both location scopes; dispatch requires source scope; receipt requires destination scope. Read endpoints filter to transfers where the user is authorised at both locations.

**Validation**
- Full backend suite after final migration re-upgrade: 230 passed in 127.50 seconds.
- Targeted end-to-end inventory workflow after final migration re-upgrade: 1 passed in 6.57 seconds.
- Alembic downgrade/re-upgrade passed; Alembic check reports no new upgrade operations.
- Python compile and git diff --check passed.
- Current Alembic revision: 3faf7fbb8546.
- Public tables: 124; inventory tables: 21; transfer tables: 4; granular inventory permissions: 26.
- Transfer and transfer-receipt tables are empty after test cleanup. No inventory user triggers are disabled. Existing reserved-stock availability trigger is enabled.
- Test coverage includes over-dispatch rejection, destination stock remaining zero before receipt, partial receipts, over-receipt rejection, damaged receipt disposition, in-transit quantity and final closure.

**Git and handover**
- Branch main remains five commits ahead of origin/main. Nothing has been staged, committed or pushed for this transfer slice.
- The two external review-source text files remain untracked and untouched. No backup archives or database dumps were created.

**Next action:** implement controlled stock adjustments and physical count/reconciliation, then container reclassification and the missing/lost-in-transit discrepancy workflow. Complete the wider inventory read-scope audit and delegated-authority rules before assigning operational role templates. Supplier/PO integration and reusable-tool accountability remain outstanding. External database review remains gated by the Database Completion Audit readiness criteria.


## 30 November 2026 — Local controlled-transfer milestone commit

Committed the controlled inter-location transfer schema, in-transit view, PostgreSQL lifecycle/quantity guards, partial receipt API, receipt-history endpoints, granular permissions, end-to-end tests and documentation as ca9416b (Implement controlled inventory transfers). Twelve explicitly selected files were committed. The two external review-source text artifacts remain untracked and untouched. Branch main is now six commits ahead of origin/main. Nothing was pushed.

Validation at commit: full backend suite 230 passed in 127.50 seconds; targeted inventory end-to-end test 1 passed in 6.57 seconds after final migration re-upgrade; Alembic downgrade/re-upgrade passed; Alembic check reported no drift; current DB revision 3faf7fbb8546; 124 public tables, 21 inventory tables and 26 granular inventory permissions. Transfer test data was cleaned up; no inventory user triggers are disabled.


## 30 November 2026 — DM-005 controlled physical stock counts and reconciliation

**Status:** Implemented and validated — location snapshot, count correction, independent review, exact variance posting and zero-variance completion.

**Database**
- Migration a00c099a1eb1 adds posted actor/time evidence to inventory_stock_counts and stock_count_line_id on stock transaction lines, with company/item-safe foreign keys and unique reconciliation-line identity.
- Count snapshots capture system on-hand by item, stock condition, container state and unit. Every positive system bucket at the location must be included; unexpected physical stock can be entered with system quantity zero.
- A count can be reviewed only by a different user from the preparer. Review and posting fail if any stock movement has posted at that location since the snapshot.
- Non-zero variances post as adjustment_in or adjustment_out movements linked to the exact count line. The database verifies direction, quantity, item, unit, location, condition and container state. A zero-variance count is posted with actor/time evidence and no fake zero-quantity transaction.
- Draft line quantities can be corrected; draft/reviewed counts can be cancelled with a mandatory reason. Posted count evidence and lines are immutable.
- Location advisory locks serialize stock transaction posting with count snapshots and reconciliation. The database timestamps the snapshot and stock posting only after the relevant location lock is acquired, closing the wait-before-commit race.

**API and permissions**
- GET /stock-counts; GET /stock-counts/{id}/lines.
- POST /stock-counts creates a snapshot; PUT /stock-counts/{id}/lines/{line_id} corrects a draft count.
- POST /stock-counts/{id}/review enforces separate reviewer; POST /stock-counts/{id}/post posts the exact adjustment; POST /stock-counts/{id}/cancel records a reason.
- Added inventory.counts.read/create/review/post. Create/correct, review and post are separately scoped to the count location.

**Validation**
- Full backend suite after final migration re-upgrade: 230 passed in 139.00 seconds.
- Targeted end-to-end inventory workflow after final migration re-upgrade: 1 passed in 7.20 seconds.
- Alembic downgrade/re-upgrade passed; Alembic check found no schema drift; Python compile and git diff --check passed.
- Current Alembic revision: a00c099a1eb1. Public tables: 124; inventory tables: 21; granular inventory permissions: 30.
- Count test data cleaned after tests. No inventory user triggers are disabled.
- Tests cover stale-count rejection after an intervening receipt, cancellation/recount, draft count correction, negative variance adjustment, zero-variance completion and two-person review.

**Git and handover**
- Latest commit remains bbeba6a (Record inventory transfer milestone). Branch main is seven commits ahead of origin/main.
- Count implementation and documentation are currently local/uncommitted. Nothing is staged or pushed.
- The two external review-source files remain untracked and untouched. No backup archives or database dumps were created.

**Next:** standalone stock adjustment documents outside count reconciliation, container reclassification, in-transit loss/discrepancy closure, wider inventory read-scope audit, delegated-authority rules, reusable-tool accountability and supplier/PO integration. External database review remains gated by the completion audit.


## 30 November 2026 — Local controlled-count milestone commit

Committed the count snapshot/review/reconciliation schema guards, location-lock concurrency controls, API, granular permissions, end-to-end tests and documentation as af681f8 (Implement controlled stock count reconciliation). Ten explicitly selected files were committed. The two external review-source text artifacts remain untracked and untouched. Branch main is now eight commits ahead of origin/main. Nothing was pushed.

Validation at commit: full backend suite 230 passed in 139.00 seconds; targeted inventory workflow 1 passed in 7.20 seconds after final migration re-upgrade; Alembic downgrade/re-upgrade passed; Alembic check no drift; current DB revision a00c099a1eb1; 124 public tables, 21 inventory tables and 30 granular inventory permissions. Count test records were cleaned; no inventory user triggers are disabled.


## 30 November 2026 — DM-005 reviewed standalone stock adjustments

**Status:** Implemented — draft adjustment documents, reason/direction validation, independent review and immutable ledger posting.

**Database**
- Migration 5eb5ea995948 adds inventory_stock_adjustments and inventory_stock_adjustment_lines, plus stock_adjustment_line_id on stock transaction lines.
- Supported reasons: found_stock, loss, write_off, correction, opening_balance and other. Found stock/opening balance are inbound only; loss/write-off are outbound only; correction/other may move either direction.
- Every line captures item, direction, positive quantity, base unit, stock condition, container state and notes. Full/empty container items require whole-container quantities and explicit state.
- PostgreSQL guards enforce draft-only line editing, separate review, posting by the reviewer, exact movement direction/location/quantity/unit/condition/container matching, and one-to-one document/ledger linkage.
- Existing reserved-stock and non-negative balance guards prevent adjustments from consuming reserved quantities or driving stock negative.
- Posted adjustment headers, lines and ledger movements are immutable. Draft/reviewed documents can be cancelled with a mandatory reason.

**API and permissions**
- GET /stock-adjustments and GET /stock-adjustments/{id}/lines.
- POST /stock-adjustments creates a draft; POST /stock-adjustments/{id}/review requires an independent reviewer; POST /stock-adjustments/{id}/post creates the linked ledger transaction; POST /stock-adjustments/{id}/cancel records a reason.
- Added inventory.adjustments.read/create/review/post, scoped to the adjustment location. Storekeepers can prepare requests; review/post remain separate capabilities.
- Role create/update schemas now allow up to 512 permission codes instead of 100, accommodating the company-admin template's 102 entries.

**Validation**
- Full backend suite: 230 passed in 137.30 seconds.
- Targeted inventory end-to-end workflow: 1 passed in 6.79 seconds after final migration re-upgrade.
- Alembic downgrade to a00c099a1eb1 and re-upgrade to head passed; Alembic check found no schema drift; Python compile and git diff --check passed.
- Current Alembic revision: 5eb5ea995948. Public tables: 126; inventory tables: 23; granular inventory permissions: 34.
- Adjustment test data cleaned after tests; no inventory user triggers are disabled.

**Git and handover**
- Latest commit remains fdc4c3c (Record stock count reconciliation). Branch main is nine commits ahead of origin/main.
- Adjustment implementation and documentation are local/uncommitted. Nothing is staged or pushed.
- Audit_System_Source_Review.txt and Backend_Review_Source_20261126.txt remain untracked and untouched. No backup archives or database dumps were created.

**Next:** controlled full/empty container reclassification, then in-transit discrepancy/loss closure. After those, complete inventory read-scope coverage and delegated-authority rules, then supplier/PO and reusable-tool accountability. External review remains gated by the full database completion audit.


## 1 December 2026 — DM-005 controlled full/empty drum reclassification

**Status:** Implemented — independently reviewed full-to-opened/part-used reclassification, immutable stock ledger posting and location-scoped permissions.

**Operational meaning**
- The one-way workflow moves whole drums from full to operationally empty at the same location.
- Operationally empty means opened/part-used or empty, not necessarily zero litres. The system does not estimate residual fuel or invent a precise volume.
- The same physical drum remains in stock; only its full/empty balance bucket changes. Refilling must be recorded as a physical goods receipt, not by reversing reclassification.
- Only full_empty_containers items with base unit drum are accepted; fractional drum quantities and reverse transitions are rejected.

**Database and API**
- Migration f3f8c1da070d adds inventory_container_reclassifications and inventory_container_reclassification_lines, plus exact source-line linkage on stock transaction lines.
- APIs: GET /container-reclassifications; GET /container-reclassifications/{id}/lines; POST /container-reclassifications; POST /container-reclassifications/{id}/review; POST /container-reclassifications/{id}/post; POST /container-reclassifications/{id}/cancel.
- Draft creation captures code, location, timestamp, mandatory reason details and whole-drum lines. A different user must review; the same reviewer posts.
- Posting creates a container_reclassification transaction with container_reclassify movements. Each movement links to its exact source line and matches item, quantity, unit, location, condition and full/empty states.
- PostgreSQL guards enforce draft-only line editing, serialized line edits vs review, one-way full-to-empty direction, full/empty item type, exact source-ledger linkage, independent reviewer and reviewer posting. No standalone or unlinked container_reclassification transaction can be posted.
- Existing balance and reservation guards prevent converting more full drums than are physically on hand or consuming reserved drums.
- Added inventory.containers.read/reclassify/review/post. The existing development company_admin role was granted all four in audited role-permission changes.

**Validation**
- Full backend suite: 230 passed in 122.24 seconds.
- After final trigger-condition hardening and migration re-upgrade, both focused inventory ledger/API tests passed (2 passed in 7.53 seconds).
- Alembic downgrade to 5eb5ea995948 and re-upgrade to f3f8c1da070d passed; Alembic check reports no schema drift; Python compile and git diff --check passed.
- Current revision f3f8c1da070d; 128 public tables, 25 inventory tables, 38 granular inventory permissions.
- Container reclassification test data empty after cleanup; no inventory user triggers are disabled.

**Git and handover**
- Latest commit remains 4c4954e (Implement reviewed stock adjustments). Branch main remains ten commits ahead of origin/main.
- Container reclassification implementation and docs remain local/uncommitted. Nothing is staged or pushed.
- Audit_System_Source_Review.txt and Backend_Review_Source_20261126.txt remain untracked and untouched.

**Next:** in-transit discrepancy/loss closure, then full inventory read-scope coverage and delegated-authority rules. Supplier/PO integration and reusable-tool accountability remain outstanding. External database review remains gated by the wider completion audit.


## 1 December 2026 — DM-005 controlled transfer loss/discrepancy closure

**Status:** Implemented — reason-coded missing/lost-in-transit reports, independent review, final closure and loss-adjusted transit balances.

**Workflow**
- A discrepancy can be reported only against a dispatched transfer that still has quantity in transit.
- Report captures code, timestamp, active reporting employee, reason code (missing, lost_in_transit, stolen, destroyed, other), mandatory details and quantities tied to exact transfer lines.
- Draft lines are editable only while draft. Reporter cannot review their own report; reviewer must be a different user and must also post/close it.
- Posted discrepancy documents and lines are immutable. Closure is an audited transfer event, not a fake stock movement at either camp.
- A partial loss closure reduces the in-transit quantity but leaves the remaining balance visible. A later physical receipt can receive only the remaining amount.
- Transfer becomes received when all dispatched quantity is physically received with no loss, or closed_with_discrepancy when all quantity is accounted for and any portion was formally lost.
- Stock physically arriving damaged/quarantined remains handled through the ordinary receipt condition workflow, not as a missing-in-transit loss.

**Database and API**
- Migration 3027dd2ad149 adds inventory_stock_transfer_discrepancies and inventory_stock_transfer_discrepancy_lines.
- APIs: GET /transfers/{id}/discrepancies; GET /transfers/{id}/discrepancies/{discrepancy_id}/lines; POST /transfers/{id}/discrepancies; POST /transfers/{id}/discrepancies/{discrepancy_id}/review; POST /transfers/{id}/discrepancies/{discrepancy_id}/close; POST /transfers/{id}/discrepancies/{discrepancy_id}/cancel.
- In-transit view and API now calculate dispatched - posted receipts - posted loss closures. Receipt/loss aggregates are independently grouped to avoid join fan-out double counting.
- PostgreSQL guards serialize receipt and loss posting against the transfer header, enforce exact transfer-line identity and cumulative quantity limits, require independent review and reviewer-only closure, and automatically refresh transfer status after posted receipts or discrepancies.
- Added inventory.transfers.discrepancy.report/review/close. Reporting is destination-scoped; review and closure require both source and destination scopes. Existing development company_admin role received the permissions in audited role-permission changes.

**Validation**
- Full backend suite: 230 passed in 119.71 seconds.
- Transfer loss end-to-end API workflow passed within the full suite: report, independent review, closure, partial transit remaining, over-closure rejection, subsequent receipt and terminal closed_with_discrepancy state.
- Alembic downgrade to f3f8c1da070d and re-upgrade to 3027dd2ad149 passed; Alembic check reports no schema drift; Python compile and git diff --check passed.
- Current revision 3027dd2ad149; 130 public tables, 27 inventory tables, 41 granular inventory permissions.
- Transfer discrepancy test data empty after cleanup; no inventory user triggers disabled.

**Git and handover**
- Latest commit remains 8474423 (Implement controlled drum reclassification). Branch main remains eleven commits ahead of origin/main.
- Transfer discrepancy implementation and documentation remain local/uncommitted. Nothing is staged or pushed.
- Audit_System_Source_Review.txt and Backend_Review_Source_20261126.txt remain untracked and untouched.

**Next:** full inventory read-scope coverage and delegated-authority rules, then supplier/PO integration and reusable-tool accountability. External review remains gated by the wider database completion audit.


## 1 December 2026 — DM-005 site/project-scoped inventory read filtering

**Status:** Implemented — location and project grants now constrain operational inventory reads and threshold creation.

**Scope rules**
- Location lists require inventory.locations.read at the location's company/site/project scope.
- Unfiltered availability returns only stock balances at locations visible under inventory.stock.read. An explicit request for an unauthorised location returns 403.
- Goods receipts, stock issues, reservations, returns and reorder alerts are filtered by owning location and granular read permission.
- Reorder-alert event history and acknowledgement require permission at the alert location.
- Reorder-threshold creation requires inventory.thresholds.manage at the target location.
- Transfer, transfer receipt, in-transit and transfer-discrepancy reads require access to both source and destination locations. Count, adjustment and container-reclassification records/lines use their owning location.
- Stock requests use inventory.requests.read at the linked project scope; projectless requests require company scope.
- Item catalogue remains company-wide because item identity/base-unit definitions are shared. Stock balances remain location-scoped. A location carrying both site and project identity accepts either matching site or project scope.

**Validation**
- New test test_inventory_location_scoped_reads_and_threshold_writes proves Site A visibility, Site B exclusion, explicit-location 403, and location-scoped threshold create/deny.
- Full backend suite: 231 passed in 137.98 seconds on 1 December 2026 (verification rerun after reconnect).
- No schema migration required. Alembic check reports no schema drift; Python compile and git diff --check passed.
- Database remains at 3027dd2ad149; 130 public tables, 27 inventory tables, 41 granular inventory permissions.
- No inventory test data remained from the transfer discrepancy workflow; no inventory user triggers disabled.

**Git and handover**
- Inventory read-scope implementation committed as 5a0236f; batched filtering optimisation and completion records committed as 847e284. Branch main is fifteen commits ahead of origin/main. Nothing has been pushed.
- Audit_System_Source_Review.txt and Backend_Review_Source_20261126.txt remain untracked and untouched.

**Next:** delegated monetary approval rules remain disabled pending Q-INV-003. Supplier/PO integration and reusable-tool accountability are the next inventory domain areas, followed by notification delivery, offline sync and operational UI. External review remains gated by the wider completion audit.


## 1 December 2026 — Individually tracked reusable tool register foundation

**Implemented:** Added the first controlled register for company-owned reusable tools using the existing `individual_asset` stock method. Each tool has a company-unique asset tag and optional manufacturer serial number. Registration is limited to verified unregistered on-hand stock for the exact item/location/condition and does not create a stock movement or quantity. The database generates an immutable registration event and prevents direct edits/deletes.

**Safety gate:** Anonymous aggregate issue, return, transfer, consumption and adjustment-out movements are blocked for individually tracked items until the exact-asset custody workflows are implemented. This is intentional; a tool must never disappear into an anonymous quantity movement.

**API and permissions:** Added scoped register/list/event-history endpoints and `inventory.tools.read` / `inventory.tools.register` permissions. Added the register and immutable-history regression test.

**Verification:** Migration `fd20fcefdc31`; downgrade/re-upgrade passed; Alembic check reports no schema drift; Python compile and `git diff --check` passed; focused test passed; full backend suite **232 passed in 135.03 seconds**. Database: 132 public tables, 29 inventory tables, 43 granular inventory permissions (45 inventory-prefixed rows including two legacy broad permissions). Test data cleaned; zero tool asset/event rows remain; all three tool-register triggers enabled.

**Remaining:** Exact-asset issue/return linkage, Team Clerk return acknowledgement and custody handover, missing/damaged-tool investigation, tool-aware transfers/counts/adjustments. Supplier/PO integration and delegated monetary approval (Q-INV-003) remain outstanding. Nothing pushed.


## 1 December 2026 — Reusable-tool issue and return custody integration

**Implemented:** Individually tracked company tools now use the existing stock issue and return workflows by exact asset identity. Database-generated custody events link to exact stock transaction lines.

- Issue lines require exactly one registered tool ID per unit. The database verifies the tool is available at the issuing location and belongs to the requested individual-asset item.
- Posting the issue creates immutable issued events and updates current custodian/project state. The normal stock ledger decreases quantity once.
- Return lines must reference the exact original issue movement and exact same tool. Duplicate or excess returns are rejected.
- Posting a return creates immutable returned events and updates current location/condition. Usable tools become in-stock; damaged/quarantined tools become under repair and cannot be reissued.
- Storekeeper receipt/posting and Team Clerk acknowledgement remain separate. The user who received/posted the return cannot acknowledge that same return.
- Direct edits to tool identity/custody history remain blocked. Unsupported transfers, physical-count adjustments and standalone adjustments of individual tools remain blocked until those workflows carry exact asset identity.
- Migration 80d4917f3adc links events to stock transaction lines and adds the controlled issue/return lifecycle guards.
- Focused tool workflow test: 1 passed. Full backend suite: **232 passed in 173.97 seconds**. Migration downgrade/re-upgrade passed; Alembic check reports no schema drift; Python compile and git diff check passed.
- Current database revision 80d4917f3adc; 132 public tables, 29 inventory tables, 44 granular inventory permissions. Tool test data cleaned; all inventory triggers enabled.
- Committed locally as 742e7de Integrate reusable tools with stock custody workflows. Branch main is nineteen commits ahead of origin/main. Nothing pushed; the two external review-source files remain untracked and untouched.

**Remaining:** Team Clerk-to-Team Clerk custody handover, missing-tool investigation/recovery, repair clearance/retirement, tool-aware transfers/counts/adjustments, supplier/PO integration and the wider inventory completion items. Delegated monetary approval remains disabled pending Q-INV-003.


## 1 December 2026 — DM-005 reusable-tool Team Clerk custody handover

**Status:** Implemented and verified. Project-level handover now transfers responsibility for every outstanding individually tracked company tool from an outgoing Team Clerk to an incoming Team Clerk, with independent acceptance.

**Workflow and safeguards**
- A handover can be prepared only when every outstanding individually tracked tool on the project is recorded under the nominated outgoing custodian. If custody is mixed or inconsistent, the operation is rejected for reconciliation rather than silently omitting tools.
- The outgoing employee must have held a Team Clerk appointment on the project; the incoming employee must have a current or future Team Clerk appointment. Incoming appointment validity is rechecked at acceptance.
- The system snapshots every currently issued tool on the project into immutable handover lines. The incoming custodian reviews the exact asset list and acknowledges acceptance through a different authenticated user from the preparer.
- Acceptance rechecks the complete project tool set and every asset's current status, project and outgoing custodian. If a tool was issued, returned or otherwise changed after preparation, acknowledgement is rejected and the handover must be cancelled/recreated.
- A successful acknowledgement appends one immutable handed_over event per tool and changes only the current custodian projection. It does not post a stock movement or change warehouse quantity.
- Pending handovers can be cancelled by their preparer with a recorded reason. Acknowledged/cancelled records and line snapshots are immutable.
- Project advisory locking serialises issue, return and handover operations. PostgreSQL triggers independently enforce the handover lifecycle, line identity, snapshot completeness and event linkage.

**Database and API**
- Migration 86cb1ee06190 adds inventory_tool_custody_handovers and inventory_tool_custody_handover_lines, plus exact handover-line linkage on inventory_tool_events.
- APIs: GET /inventory/tool-custody-handovers?project_id=...; GET /{handover_id}/lines; POST /inventory/tool-custody-handovers; POST /{handover_id}/acknowledge; POST /{handover_id}/cancel.
- Permissions: inventory.tools.handover and inventory.tools.handover.acknowledge. The development SPETD company administrator role received both in an audited permission update; the system company-admin template includes them.
- Handover events are linked to the handover line and preserve project, outgoing employee, incoming employee, acknowledgement actor and timestamp. Existing stock quantity and movement ledger remain unchanged.

**Validation**
- End-to-end reusable-tool regression covers the complete handover of two individually registered tools, independent incoming acceptance, self-acknowledgement rejection, duplicate acknowledgement rejection, cancellation of a subsequent pending handover, event history and unchanged stock availability.
- After Team Clerk appointment validation, focused reusable-tool workflow test passed in 6.86 seconds; focused adjacent consumables/return tests: 2 passed in 13.14 seconds.
- Full backend suite: **232 passed in 178.32 seconds**.
- Migration 86cb1ee06190 successfully downgraded to 80d4917f3adc and re-upgraded. Alembic check reports no schema drift; Python compile and git diff --check passed.
- Current Alembic head 86cb1ee06190; 134 public tables, 31 inventory tables and 46 granular inventory permissions (48 inventory-prefixed permission rows including two legacy broad permissions).
- Test data cleaned: zero tool assets, events, handovers or handover lines remain. All inventory user triggers are enabled.

**Git and handover**
- Implementation committed locally as dc01aa7 (Implement project tool custody handovers) and 4a8569d (Require Team Clerk appointments for tool handovers). Branch main is twenty-four commits ahead of origin/main. Nothing has been pushed.
- Audit_System_Source_Review.txt and Backend_Review_Source_20261126.txt remain untracked and untouched.

**Next:** missing-tool investigation/recovery, damaged-tool inspection and repair clearance/retirement, then exact-identity tool-aware transfers, physical counts and adjustments. Supplier/PO integration and the wider inventory completion items follow. Delegated monetary approval remains disabled pending Q-INV-003; external review remains gated by the database completion audit.


## 1 December 2026 — Team Clerk appointment validation for tool handovers

A final authorization hardening pass was added after the initial handover completion commit:

- Preparing a project tool handover now requires the outgoing employee to have held a Team Clerk appointment on that project and the incoming employee to have a current or future Team Clerk appointment on that same project.
- Incoming acceptance rechecks that the incoming employee still has a current or future Team Clerk appointment. A pending handover cannot be accepted after that appointment is no longer valid.
- The integrated reusable-tool regression fixture now creates the required outgoing and incoming project appointments, and exercises cancellation followed by a fresh handover.
- Focused integrated tool workflow test: **1 passed in 7.38 seconds**.
- Full backend suite after this change: **232 passed in 181.15 seconds**.
- This is a code-only hardening change; no new database migration is required. The previously verified migration head remains 86cb1ee06190.


## 1 December 2026 — DM-005 reusable-tool missing investigations and recovery

**Status:** Implemented and verified. Project-issued reusable tools can now be reported missing, investigated with append-only notes, and independently resolved as recovered or confirmed lost.

**Workflow and safeguards**
- A missing report is accepted only for an issued tool with a recorded project and current custodian. The investigation snapshots the exact asset, latest verified issue transaction line, project and current custodian. Warehouse/in-stock discrepancies remain in the physical count and stock-adjustment workflow.
- Opening an investigation appends a missing_reported tool event and changes the asset projection to missing. It creates no stock transaction and no quantity movement.
- Investigation notes are append-only and may be added only while the case is open.
- The reporting user cannot resolve their own case. An independent authorized user must resolve it as recovered or confirmed_lost, with substantive resolution notes.
- Recovered tools are restored to issued status with the recorded project and custodian unchanged. A subsequent physical return uses the existing stock-return workflow.
- Confirmed-lost tools remain in missing status. Confirmation creates an immutable missing_confirmed_lost event but no second stock deduction, because the original issue already reduced stock.
- No payroll deduction, wage adjustment or employee punishment is triggered or represented by this workflow.

**Database and API**
- Migration a4e5ad53a3ae adds inventory_tool_missing_investigations and inventory_tool_missing_investigation_notes, plus missing_investigation_id linkage on inventory_tool_events.
- Event types: missing_reported, recovered and missing_confirmed_lost. PostgreSQL guards validate the latest issue line, recorded project custody, independent resolution, event linkage and immutable note history.
- APIs: GET /inventory/tool-missing-investigations?project_id=...; POST /tool-assets/{tool_asset_id}/missing-investigations; GET/POST /tool-missing-investigations/{investigation_id}/notes; POST /tool-missing-investigations/{investigation_id}/resolve.
- Permissions: inventory.tools.missing.report, inventory.tools.missing.investigate and inventory.tools.missing.resolve. They are in the permission catalogue and the SPETD company administrator role received them with an audit event.

**Validation**
- End-to-end regression now covers three individually tracked tools: one is reported missing and recovered, another is independently confirmed lost, and a third is returned damaged. It verifies no stock quantity movement on report, recovery or confirmed loss; independent resolution; duplicate-open-case rejection; append-only notes; and rejection of warehouse-only discrepancies through this project workflow.
- Focused reusable-tool regression: 1 passed in 7.61 seconds.
- Full backend suite: **232 passed in 188.63 seconds**.
- Migration a4e5ad53a3ae successfully downgraded to 86cb1ee06190 and re-upgraded. Alembic check reports no schema drift; Python compile and git diff --check passed.
- Current Alembic head a4e5ad53a3ae; 136 public tables, 33 inventory tables and 49 granular inventory permissions.
- Test data cleaned: zero tool assets, tool events, handovers, handover lines, missing investigations or investigation notes remain. All inventory user triggers are enabled.

**Git and review files**
- The prior verified checkpoint was ba70093. At inspection, origin/main also pointed to ba70093. The assistant did not issue a git push. This milestone's code and documentation are committed locally as one commit. Main is one commit ahead of origin/main. No push was issued.
- Audit_System_Source_Review.txt, Backend_Review_Source_20261126.txt and the newly present Backend_Source_Code_Review_20261201.txt remain untracked and untouched.

**Next:** damaged-tool inspection and repair clearance/retirement, then tool-aware inter-location transfers, physical counts and adjustments. Supplier/PO integration and the wider inventory completion items follow. Delegated monetary approval remains disabled pending Q-INV-003.

## 1 December 2026 — Independent backend audit verification and hardening

**Review sources:** Grok, Gemini and Claude reviews in `07_Implementation/Ai audit.txt`, all assessing baseline commit `ba70093e413e907eb6ae93eb943324306c423ab2`. Verification was performed against the current working source, which also contains committed missing-tool investigation work (`5b188a8`).

**Confirmed and corrected**
- Inventory list scope filtering previously loaded all company records before filtering in Python. The helper now applies site/project scope in SQL before loading results. Seven physical inventory list endpoints now support bounded pagination (`limit` default 100, max 200; `offset` default 0): locations, reorder alerts, goods receipts, stock issues, stock reservations, stock returns and container reclassifications.
- Draft stock-count line edits previously had no audit event. Corrections now record actor, count/location/item identity, before/after counted quantity and before/after variance in the immutable audit log. Permission is checked before mutation locks; count and line lifecycle are rechecked under lock.
- Sync full-replica delivery previously relied on `sync.connect` plus the client-declared GM desktop device type. New permission `sync.replica.full` is required for pull and acknowledgement. Catalogue seeding adds it to existing company-owned `company_admin` roles only where `users.manage`, `roles.manage` and `sync.connect` are already present. Ordinary/custom roles are untouched.
- The live development database confirmed UPDATE/DELETE privileges and no immutability triggers on `sync_outbox_events`, `attendance_review_events` and `overtime_review_events`. New migration `d7c3a91e5b42` adds append-only database triggers. The production role script now revokes UPDATE/DELETE and grants SELECT/INSERT only for those three tables.
- Production security runbook now requires access-control catalogue seeding after migrations and before final role-grant application.

**False positives / verified observations**
- Grok's last-active-company-admin finding is not present in this source: membership deactivation, role permission edits and role-assignment changes serialize on the company row and recheck the administrator count.
- Grok's concurrent assignment update/end concern is not reproduced: both mutation endpoints lock the target assignment row before checking history and state.
- Claude N4 (sync pull cursor can move backwards) is not reproduced: device authentication locks the SyncDevice row with `SELECT FOR UPDATE` before pull/ack cursor processing.
- The client-IP helper is centralised; no direct `request.client.host` use remains outside `app/request_context.py`.

**Remaining design/workflow items**
- Claude M3 remains confirmed: attendance, assignments and overtime use company-only permission checks for most read/manage paths, so camp/site/project/department scoped roles cannot use these workflows at their assigned scope. Needs a coherent record-level policy, especially for attendance with multiple work entries, before delegating these permissions to camp clerks.
- M8 remains a general template-reconciliation design issue. Company roles are editable copies, so blind propagation would overwrite intentional customisations. The full-replica permission received a narrow safe propagation rule; broader template version/diff/reconciliation remains open.
- M7: SBD and 7.50 rain-rate fallbacks remain explicit company-setup defaults to be reviewed for a reusable multi-company product.
- M10: attendance return-for-correction and draft-edit workflows remain product gaps.
- Gemini's general recommendations remain an audit checklist, not confirmed defects. Inventory mutation authorization still deserves an endpoint-by-endpoint coverage matrix before live use. Sync entity-level delivery rules are required before real domain emitters or Android pull are enabled. Company sequence locking should be measured once event emitters are active.

**Validation**
- Full backend suite: **234 passed in 188.46 seconds**.
- Targeted inventory, sync and append-only regressions passed; stock-count correction audit asserts the authenticated storekeeper as actor.
- Python compileall passed; `alembic check` reports no new upgrade operations; `git diff --check` clean.
- Migration `d7c3a91e5b42` successfully downgraded to `a4e5ad53a3ae` and re-upgraded. Append-only regression passed again after the round-trip.
- Migration head `d7c3a91e5b42`; database has 136 public tables, 33 inventory tables, 130 permissions, and the new `sync.replica.full` permission. Existing company-admin role copy received the new permission.
- Consolidated report: `07_Implementation/Backend_Audit_Consolidated_20261201.md`.

**Git**
- Missing-tool feature commit `5b188a8` and audit hardening commit `Harden inventory and synchronization audit controls` are committed locally. Branch `main` is two commits ahead of `origin/main`. No push has been issued.
- `Ai audit.txt`, reviewer source snapshots and the consolidated audit report are untracked review artifacts; they are not application source and must not be swept into a backend code commit unintentionally.

**Next:** design and implement record-level scope for attendance, assignments and overtime (M3), then a safe company-role template reconciliation process (M8), attendance correction workflow completion (M10), and an inventory authorization coverage matrix.


## 1 December 2026 — M3 record-level operational authorization

**Status:** Implemented and verified in the working tree. No schema migration required.

**Work performed:**
- Added shared company/site/department/project permission predicates for saved and proposed operational work scopes.
- Employment assignment list/detail/update/end operations now check assignment scope. Create checks proposed scope; update requires authority over both old and new scope.
- Attendance record reads and workflow actions now check every saved work entry. Mixed-scope records are all-or-nothing. Present attendance create/correction checks every proposed entry. Absence/leave with no work entries requires company-wide authority so empty entries cannot bypass the permission check.
- Overtime create/read/list/history/actual-hours update/review/reconciliation now checks the saved or proposed overtime allocation.
- Added integration regressions for mixed-scope attendance, site-scoped assignment filtering and cross-site transfer denial, scoped overtime actual-hours updates, and absent-record permission enforcement.

**Result:**
- Full backend suite: **237 passed in 190.14 seconds** after the final code changes.
- Python compileall passed; `alembic check` reports no new upgrade operations; `git diff --check` clean.
- Migration head remains `d7c3a91e5b42`; no schema change was needed.
- M3 is implemented. Attendance access to mixed-scope records is intentionally all-or-nothing; no per-entry redaction is provided.

**Outstanding matters:**
- Review actual camp/site role bundles before granting these permissions to operational clerks.
- Next priorities: M8 safe company-role template reconciliation, M10 attendance draft editing/return-for-correction, and M7 explicit company-setup currency/rain-rate defaults.
- M3 changes are not yet committed. Branch `main` remains two commits ahead of `origin/main`; no push has been issued. Untracked reviewer/source artifacts remain untouched.

**Related references:** `07_Implementation/Backend_Audit_Consolidated_20261201.md`; Claude finding M3; `app/authorization.py`; attendance, assignments and overtime APIs.

## 1 December 2026 — M8 safe company-role template reconciliation

**Status:** Implemented and verified locally. Migration e3a7b9c21d45 adds template linkage, version and permission-baseline fields to company-owned roles.

- New company administrator roles created by bootstrap record the exact global template permission baseline and SHA-256 version.
- Existing roles are not backfilled or guessed. Unlinked legacy roles remain untouched until an operator explicitly adopts them.
- New app/services/role_templates.py provides preview, explicit adoption and reconciliation. Reconciliation adds new template grants but preserves local grants and local revocations. Permissions removed from the template are retained and reported, never silently revoked.
- New scripts/reconcile_role_templates.py is dry-run by default. --apply applies tracked-role additions; --apply --adopt-legacy explicitly baselines matching unlinked roles after operator review.
- Adoption and reconciliation write system audit events. Role API reads expose the template code/version without exposing the internal baseline snapshot.
- Focused catalogue/template tests: **6 passed**. Full backend suite: **240 passed in 214.23 seconds**. Python compileall passed; Alembic check reports no drift.
- Development dry run found the existing company-admin copy unlinked and left it untouched. No role adoption/reconciliation was applied to the development company.
- Migration head: e3a7b9c21d45. Committed locally as Add safe company role template reconciliation. Main is four commits ahead of origin/main. No push issued.

**Next:** M10 attendance draft editing and return-for-correction; then M7 explicit company-setup currency/rain-rate defaults; then systematic inventory write authorization coverage. Preserve sync entity-delivery restrictions until each entity has a defined policy.

## 1 December 2026 — M10 attendance draft editing and return-for-correction

**Status:** Implemented and verified locally. Migration a7b3c9d2e4f6 is applied; subsequent M7 migration b4e1a7c9d203 is the current Alembic head.

- Attendance workflow now distinguishes draft, submitted, returned and approved.
- PUT /api/v1/employees/{employee_id}/attendance/{record_id}/draft permits edits only while draft or returned. It requires attendance.manage over both the saved record and every proposed work allocation, and a mandatory reason.
- Draft changes append a before/after review event and audit event. A no-op save does not increment revision. Returned records remain returned until explicit resubmission.
- POST /api/v1/employees/{employee_id}/attendance/{record_id}/return-for-correction permits a reviewer with attendance.review over the record scope to return a submitted record with a mandatory reason. The action is recorded in immutable review history and audit log.
- A returned record can be edited, resubmitted and then approved. Submitted and approved records cannot use the draft-edit endpoint. The separate approved-correction workflow remains in place.
- Draft editing validates work allocations, preserves unchanged historical rain-rate snapshots, and flags linked overtime records for reconciliation whenever attendance changes.
- Review-event database constraint now includes draft_updated; workflow constraint includes returned. Existing append-only trigger remains active.
- Attendance-focused API tests: **35 passed** before final hardening. Full backend suite after final M10 changes: **244 passed in 224.19 seconds**. Python compileall passed; Alembic check clean; git diff check clean.
- No push issued.

**Next:** systematic inventory write-endpoint authorization coverage; then per-entity sync delivery policy before further operational event emitters or Android pull; then company-sequence lock contention measurement.

## 1 December 2026 — M7 explicit company payroll currency and rain-rate configuration

**Status:** Implemented and verified locally. Migration b4e1a7c9d203 is applied; current Alembic head is b4e1a7c9d203.

- Removed SBD and 7.50 defaults from the CompanyPayrollSettings ORM model and database column defaults.
- GET payroll settings now returns 409 when a company has not configured its own values. The API no longer reports fabricated defaults.
- The settings PUT creates the row only when an administrator supplies both a three-letter currency code and explicit non-negative rain-day hourly rate. Creation/update remains audited.
- All pay-rate list/create/end endpoints require explicit company payroll settings, so monetary amounts cannot be used without a known currency.
- Currency changes are rejected after any position/employee pay-rate history or rain-hour attendance snapshot exists. No conversion workflow exists; historical monetary amounts must not be silently reinterpreted.
- Rain-rate changes remain allowed; existing attendance work entries retain their historical rain-rate snapshots.
- Migration removes server defaults while preserving saved settings rows. It does not backfill companies.
- Development DB confirms both columns are NOT NULL with no column defaults and zero company settings rows. No values were silently seeded.
- Focused payroll/settings/pay-rate tests: **14 passed**. Full backend suite: **246 passed in 270.93 seconds**. Python compileall and Alembic check passed; git diff check clean.
- No push issued.

**Next:** inventory write-endpoint authorization integration coverage; then define per-entity sync delivery policy before further event emitters or Android pull, and measure company-sequence lock contention.

## 1 December 2026 — Inventory mutation authorization coverage

**Status:** Implemented and verified locally. No schema migration or inventory business-logic change required.

- Added tests/test_inventory_authorization_contract.py with an explicit permission manifest for all **43 inventory mutation endpoints**. The test enumerates POST/PUT/PATCH/DELETE routes and verifies each route calls the expected authorization helper with its exact granular permission. Conditional draft/review cancellation permissions are explicitly mapped.
- Integration tests cover company, project, location and stock-request permission paths.
- New denial tests cover location creation without inventory.locations.manage, goods receipt without inventory.receipts.receive, tool custody handover without inventory.tools.handover, and distinct permissions for receipt, transfer, stock count and adjustment creation.
- Site-scope tests verify Site A authority cannot be used for Site B receipts, transfers, counts or adjustments. Existing tests continue to verify item management vs legacy inventory.manage, request approval, physical issue/acknowledgement separation, custody handover and missing-tool investigation separation.
- Full backend suite: **250 passed in 266.78 seconds**. Python compileall passed; Alembic check reports no drift; git diff check clean.
- No production data changed. No push issued.

**Next:** define per-entity sync delivery permissions before more operational event emitters or Android pull; then measure company-sequence lock contention with realistic event volume.

## 1 December 2026 — Synchronisation entity-delivery policy design

**Status:** Technical policy and implementation gate documented. No sync code or database changes.

- Added 07_Implementation/Sync_Entity_Delivery_Policy_Design_20261201.md and an implementation addendum to SYNC-001.
- Confirmed GM desktop complete replica remains an explicit exception protected by sync.replica.full, authenticated membership and registered GM desktop device type.
- Android remains deny-by-default. sync.connect is not domain data permission.
- Each future entity event producer must have a versioned registry entry: device eligibility, exact domain read permission, authoritative record-scope resolver, explicit field serializer, relationship rules, tombstone policy, offline-write policy and tests.
- Android delivery is per record and current-scope based. Mixed-scope records are withheld as a whole; parent/child relationships are independently authorised; filtering precedes pagination.
- Payroll/compensation, medical/private employee data, credentials and security administration are excluded from Android by default. Media remains a separate transfer path.
- The current global company revision cursor is not a safe filtered-feed cursor by itself. Android requires a per-device delivery ledger or equivalent cursor/watermark design, including idempotent retries, permission-change invalidation, cache purge and snapshot recovery.
- Inbound changes must be revalidated against the authenticated actor's current permissions, scope, lifecycle, revision, approvals and domain rules. Client origin identity is attribution, not authority.
- No business API currently calls record_sync_outbox_event; company-sequence lock contention cannot yet be measured meaningfully. Benchmark after representative event producers are integrated.
- Android pull remains blocked. No operational event producers were enabled. No migration or production data changed.

**Next:** convert the policy registry design into executable code contracts and entity-by-entity decisions before integrating the first business outbox producer. Then measure sequence-lock contention with representative concurrent writes.

## 1 December 2026 — Initial executable sync policy registry

**Status:** Initial fail-closed entity/payload contract implemented; Android delivery remains disabled.

- Added app/sync_policy.py with initial employee and project policies only.
- Each policy declares delivery/read permissions, scope-kind metadata, create/update permissions and explicit field allowlists. Android is explicitly disabled for both.
- Inbound SyncChangeSubmission and record_sync_outbox_event now reject unregistered entity types and unapproved fields. Empty create/update payloads, non-string keys, null characters and nested payload values are also rejected.
- Added sync.delivery.employee and sync.delivery.project to the access-control catalogue and global company_admin template. Ran the development seeder and verified both permissions exist in the database and are granted to the global template.
- Added policy tests for catalogue consistency, Android-disabled state, operation permissions, unknown entity types, field redaction, schema validation and invalid payload shapes.
- This is not a complete Android feed. Executable scope resolvers, serializers, relationship/tombstone rules, policy invalidation, cache purge and per-device delivery cursors remain open.
- Full backend suite: **274 passed in 280.15 seconds**. Python compileall passed; Alembic check clean; git diff check clean. No migration or business event producers. Android pull remains blocked.


## 3 December 2026 — D4 durable document malware-scan queue and worker

**Status:** Implemented and fully regression-tested locally. Production scanning, promotion and download remain disabled.

- Added migration 48ffe5c922a0_add_durable_document_malware_scan_queue.py with document_scan_jobs and document_scan_attempts. Migration applied locally; current Alembic head is 48ffe5c922a0.
- Added idempotent scan-job enqueue to upload finalisation in the same database transaction as the quarantine transition. Repeated finalisation returns the existing job.
- Added lease-based worker service with FOR UPDATE SKIP LOCKED, short claim transactions, random lease tokens, bounded exponential retry, expired-lease recovery and explicit failure of expired final-attempt leases.
- Added immutable scan-attempt records and PostgreSQL UPDATE/DELETE trigger. Production database role script revokes UPDATE/DELETE on document_scan_attempts from campops_app.
- Worker independently verifies quarantine size/SHA-256 before scanning and hashes the exact stream consumed by the scanner. It rejects incomplete stream consumption and any mismatch; a scanner cannot return a usable clean result for bytes that differ from the upload ledger.
- Scanner outcomes distinguish clean, infected, unavailable, timeout and protocol/error. Scanner engine/signature versions and sanitised threat identifiers are recorded.
- Clean scan only marks the scan job clean. It does not change upload/version state, create a primary storage copy, promote bytes or enable downloads. Infected quarantine objects are preserved.
- Added bounded worker script scripts/scan_document_quarantine.py and systemd service/timer templates under 07_Implementation/Backend/deploy/systemd/. systemd-analyze verify passes. Templates are not installed or enabled.
- Updated .env.example, Document_Storage_and_Attachment_Design_20261203.md, Database_Completion_Audit.md, production database security notes and the primary continuity brief.
- Full backend suite after final integrity hardening: 366 passed in 284.36 seconds. Python compileall, git diff --check, alembic check and systemd unit verification passed.
- Base HEAD before this slice was 6d0106d. The implementation was committed as 1a25013 and pushed successfully to the private origin/main; local main and remote main were verified to match. Four untracked audit/reviewer files remain untouched and were not staged.
- No production data changed. No ClamAV daemon, storage root, timer or binary delivery service was configured or enabled.

**Next:** D4 implementation is committed as 1a25013 and pushed; the continuity correction is committed as d3ff086 and pushed. Local main and origin/main both point to d3ff086. Preserve the four untracked audit/reviewer files. Begin with a promotion workflow design and deployment decision register, but keep production implementation blocked until ClamAV signature freshness, primary storage encryption/backup and infected-evidence retention decisions are approved.


## 3 December 2026 — D5 verified primary promotion design

**Status:** Architecture proposal written; no implementation or deployment changes.

- Added `07_Implementation/Document_Promotion_Workflow_Design_20261203.md`.
- Recommends a separate durable promotion queue, not reuse of the terminal clean scan job. Filesystem copy and PostgreSQL state cannot share a transaction, so promotion needs leases and deterministic crash recovery.
- Defines strict preconditions for company/document/version/session/digest identity, clean scan attempt, signature freshness, active healthy encrypted primary location and independent backup.
- Defines a no-overwrite deterministic primary key, idempotent reconciliation of an existing matching object, fail-closed handling of mismatched objects, independent read-back checksum, then a final locked transaction that creates the verified primary copy and transitions version/session to verified.
- Documents crash/error handling, attachment/download boundary and acceptance tests.
- Five operational decisions remain open: signature freshness and offline grace; primary mount/encryption/key custody; backup/recovery objectives; infected evidence retention/legal holds; promotion retry/alert/manual-retry ownership.
- Updated the storage design, continuity brief and progress log with the new design pointer.
- No source code, migration, production configuration, worker timer or download endpoint changed.


## 3 December 2026 — D5 scanner freshness policy decision

**Status:** Approved by project owner. Development implementation may proceed; production remains gated.

- Maximum age of the verified ClamAV signature database build timestamp: **48 hours**.
- Maximum age of a clean scan result at promotion: **24 hours**. Older clean results require a new scan.
- **No offline grace and no administrative bypass.** Loss of internet does not invalidate a still-fresh local database, but once the database exceeds 48 hours, new scans cannot approve documents.
- Missing, unparsable, inconsistent or untrustworthy signature freshness evidence fails closed. A reachable scanner or version string alone is not proof of freshness.
- Infected documents remain isolated for review and are not automatically deleted.
- The current ClamAV adapter does not yet expose a verified build timestamp for the signature databases actually loaded by clamd. This is an explicit D5 implementation requirement; promotion must remain blocked until it is implemented and integration-tested.
- Updated 07_Implementation/Document_Promotion_Workflow_Design_20261203.md.
- No source code, migration, production configuration or worker activation changed in this decision step.

**Next:** implement D5 promotion queue/worker and a trustworthy ClamAV signature freshness evidence path in development/test, with crash recovery, lease safety, checksum verification and fail-closed acceptance tests. Keep production deployment gates closed.


## 3 December 2026 — D5 signature freshness evidence implementation slice

**Status:** Development implementation validated; production remains gated.

- Added DocumentScanAttempt.signature_database_built_at with migration ce9a60f047df_record_clamav_signature_database_build_.py; migration applied to the development database and Alembic reports the model/schema are in sync.
- Scanner now parses the database version and build timestamp from the connected ClamAV daemon's VERSION response. Current ClamAV source derives these from the loaded engine's CL_ENGINE_DB_VERSION and CL_ENGINE_DB_TIME; this is preferable to inspecting file modification times or a separate signature directory.
- Enforces the approved 48-hour maximum before scanning. Missing, malformed, future or stale timestamps fail closed.
- Uses separate connections for VERSION and INSTREAM commands, then queries VERSION again after scanning. If the engine/database identity changes during the scan, the result is rejected.
- Persists the exact loaded database build timestamp on the immutable scan-attempt record and includes it in the audit event details.
- Added tests for ClamAV VERSION parsing, stale/future/malformed timestamps, pre/post database reload detection and timestamp persistence.
- Full backend suite: **370 passed in 282.30 seconds**. Targeted ClamAV scanner suite: **13 passed**. Python compileall, git diff --check, Alembic current/check passed.
- ClamAV is not installed on this development machine. A real installed-ClamAV integration test is still required before production, including exact ctime response and timezone handling on the deployed daemon/worker host.
- No promotion worker, primary storage configuration, download route, production timer or production daemon was enabled in this slice.

**Next at that checkpoint:** review and implement the durable promotion queue/worker. This was completed in the later D5 implementation entry below.


## 3 December 2026 — D5 durable primary promotion worker implementation

**Status:** Development implementation complete; full backend suite passes. Production remains gated.

- Added DocumentPromotionJob durable queue and app/services/document_promotion_jobs.py.
- Added DocumentScanJob.scan_generation, preserving immutable scan-attempt history when a clean result is too old or was produced under an obsolete scanner policy.
- Added immutable DocumentScanAttempt.scanner_policy_version; promotion requires the current policy version.
- Enforces the approved 48-hour signature-database age and 24-hour clean-result age at promotion. No offline bypass.
- Uses tenant-scoped identities, latest-generation discovery, SKIP LOCKED lease claims, bounded retries, deterministic no-overwrite destination keys, quarantine re-verification, independent primary read-back checksum and final locked database transaction.
- A matching destination left by a crash after filesystem write is reconciled idempotently. A mismatched destination is preserved and the promotion fails closed.
- Added required PromotionReadinessAttestor interface. No default implementation is provided; actual primary mount/encryption and independent backup attestation remain deployment gates.
- Added tests for successful promotion, duplicate enqueue/copy prevention, lease exclusivity and recovery, stale-lease rejection, 48-hour signature expiry, 24-hour scan expiry, legacy scanner policy, rescan generation/idempotency, mismatched destination preservation, backup-not-ready retry and post-write/pre-commit recovery.
- Migrations added for promotion queue, scan generations, safe rescan destination reconciliation and immutable scanner-policy metadata. Alembic head 08413b13f276; alembic check clean.
- Full backend suite: **379 passed** (199 tests in test_api.py plus 180 tests across the remaining modules), run in two batches in 343.89 seconds combined. Promotion-focused tests: **9 passed**. ClamAV scanner suite plus scan-worker policy persistence: **14 passed**. Compileall and git diff --check passed.
- No production promotion CLI/service/timer, storage root, backup attestor or download endpoint was enabled.

**Remaining blockers:** hard-crash temporary-file cleanup; real ClamAV daemon integration; primary NAS mount/encryption/key custody; independent backup attestation; infected-evidence retention and retry/alert ownership; authenticated download implementation. Keep production disabled.


## 4 December 2026 — D5 hard-crash temporary-object cleanup

**Status:** Development implementation and regression validation complete. Production cleanup remains disabled pending NAS lock-semantics verification.

- Hardened LocalFilesystemDocumentStorage.write_atomic() to hold an exclusive advisory flock on its temporary file descriptor for the complete write/finalisation lifetime.
- Added cleanup_stale_temporary_objects(): bounded descriptor-relative traversal; exact .upload-<32 lowercase hex>.tmp matching; 24-hour minimum age; O_NOFOLLOW; regular-file checks; non-blocking exclusive lock acquisition; device/inode and age revalidation; directory fsync; idempotent deletion.
- Integrated the sweep into the existing daily scripts/cleanup_document_uploads.py maintenance job, with a 10,000-entry and depth-16 bound. The existing systemd timer remains disabled; no storage root or production configuration was added.
- Added tests for simulated crash leftovers, unrelated-name preservation, symlink preservation, active lock protection, a genuinely paused write_atomic() call, bounded cleanup and idempotency.
- Focused storage suite: 16 passed. Focused storage plus promotion regression selection: 18 passed.
- Full regression suite was rerun in two batches after the active-writer test was added: test_api.py 199 passed; all remaining test modules 184 passed. Total 383 passed. Python compileall and git diff --check passed; Alembic reports no new upgrade operations. Migration head remains 08413b13f276.
- No schema migration, production storage root, service/timer activation, promotion runner, backup attestor or download endpoint was added.
- Updated Document_Promotion_Workflow_Design_20261203.md, Document_Storage_and_Attachment_Design_20261203.md and Project_Continuity_Brief.md.

**Deployment caveat:** flock semantics must be verified on the actual selected NAS filesystem/protocol. If reliable advisory locking cannot be guaranteed, the cleanup timer must remain disabled and a storage-specific ownership/lease mechanism will be required. No production service was enabled.

**Checkpoint:** committed as `2db9b88` (Add safe stale document temporary cleanup) and pushed to private origin/main. Local main and origin/main match; four pre-existing untracked audit/reviewer files remain untouched.

**Next:** plan and validate advisory-lock behaviour against the selected NAS protocol/filesystem before any cleanup timer activation. Continue backend hardening while production services remain disabled.


## 4 December 2026 — GM replica outbox: Site and Department

- Added fail-closed Site and Department sync policies, separate delivery permission references, explicit create/update field allowlists and disabled Android/inbound flags.
- Added `record_organisation_reference_sync_event()` with exact model/entity matching and allowlisted field serialization.
- Integrated Site and Department create/update/deactivation events into the shared organisation API transaction. No hard-delete event is exposed; deactivation is an update.
- Added `sync.delivery.site` and `sync.delivery.department` to the permission catalogue and company-admin template.
- Tests verify transactional event production and exact payloads/revisions, policy registration, inbound rejection, Android fail-closed behaviour and permission catalogue membership.
- Focused validation: 2 API tests, 1 sync policy test, 5 Android-disabled cases and 1 access-control catalogue test passed. Full backend regression: `tests/test_api.py` **201 passed**; all remaining modules **186 passed**; total **387 passed**. Python compileall, `git diff --check` and Alembic check passed; no schema drift. Alembic head remains `08413b13f276`.
- No migration. Android remains disabled; no serializer/scope resolver is registered for these new types. This extends the GM outbox feed only and does not make the company change feed complete.
- Updated SYNC-001, Sync_Entity_Delivery_Policy_Design_20261201.md, Database_Completion_Audit.md and Project_Continuity_Brief.md.

**Next:** continue broadening GM outbox coverage across core reference and operational records, preserving same-transaction event writes and explicit payload allowlists. Defer webapp/finance integration until the agreed later phase.


## 4 December 2026 — GM replica outbox: Position reference data

- Added fail-closed Position sync policy with `sync.delivery.position`, `positions.read`, `positions.manage`, explicit field allowlists and Android/inbound disabled.
- Position create/update/deactivation now emits transactional outbox events through the shared organisation API. The allowlist includes `rain_day_eligible`, required for the GM replica's operational/pay-eligibility rule; no employee pay rates or compensation records are replicated.
- Extended the safe company-reference event helper to Site, Department and Position with exact model/entity matching.
- Added permission catalogue, policy and endpoint regression coverage. Focused tests: 3 reference API cases, 1 policy registry, 6 Android-disabled cases and 1 permission-catalogue test passed. Full backend regression: `tests/test_api.py` **202 passed**; remaining modules **187 passed**; total **389 passed**. Python compileall, `git diff --check` and Alembic check passed; no schema drift. Alembic head remains `08413b13f276`.
- No migration. Android delivery and inbound writes remain disabled.


## 4 December 2026 — GM replica outbox: Controlled reference data

- Added fail-closed policies for reference categories, stable item identities and effective-dated item versions. Each has a separate delivery permission; all Android and inbound paths remain disabled.
- Added safe `record_reference_data_sync_event()` with exact model/entity checks and explicit payload allowlists. Creator identity stays in outbox actor metadata; no generic ORM serialization.
- Integrated category create/active-state update, item create and immutable version-create events into reference-data API transactions. Creating an item and its initial version emits both events in the same transaction.
- Version payloads include stable parent/category/item IDs, version number, display name, description, effective date, active state and change reason. No hard deletes or version updates are exposed.
- Added access-control catalogue, policy, Android-gate and API event tests. Focused results: 1 reference-data API test, 2 sync policy/model-identity tests, 9 Android-disabled cases and 1 permission catalogue test passed. Full backend regression: `tests/test_api.py` **203 passed**; remaining modules **191 passed**; total **394 passed**. Python compileall, `git diff --check` and Alembic check passed; no schema drift. Alembic head remains `08413b13f276`.
- No migration. No Android serializer/scope resolver or inbound business processor was added.


## 4 December 2026 — GM replica outbox: Employment assignments

- Added fail-closed `employment_assignment` policy and entity-specific delivery permission. Android and inbound writes remain disabled.
- Added exact-model, explicit-field `record_employment_assignment_sync_event()`. Create/update/end mutations now append events in the same DB transaction as the assignment change.
- Payload contains employee/site/department/project/position IDs and effective dates. Free-text notes are excluded. Existing employee visibility refresh markers remain separate for assignment create and site/department/project/start-date scope changes; position changes still sync the assignment but do not trigger a visibility refresh.
- Added permission catalogue, policy, Android gate and assignment lifecycle assertions. Focused results: 1 assignment API test, 2 sync policy/model-identity tests, 10 Android-disabled cases and 1 permission catalogue test passed. Full backend regression: `tests/test_api.py` **203 passed**; remaining modules **192 passed**; total **395 passed**. Python compileall, `git diff --check` and Alembic check passed; no schema drift. Alembic head remains `08413b13f276`.
- No schema migration. No Android serializer/scope resolver or inbound business processor was added.


## 4 December 2026 — GM replica outbox: Project relationships and team appointments

**Status:** Development implementation and regression validation complete for this producer slice. Android delivery and inbound writes remain disabled.

- Added explicit fail-closed policies and distinct delivery permissions for `project_site_assignment`, `project_department_assignment` and `project_team_appointment`.
- Project/site and project/department assignment create/end mutations now emit transactional outbox events. Payloads preserve project and related-record IDs, relationship type and effective dates.
- Project team appointment create/end mutations now emit transactional outbox events. Payloads preserve project/employee IDs, responsibility, effective dates and scope of responsibility. Free-text notes and assigning-user identity are excluded from payloads; the authenticated actor remains in outbox metadata.
- Added exact-model/entity checks and explicit payload allowlists in `record_project_relationship_sync_event()`. Event writes occur after the business row is flushed and before the same transaction commits.
- Added access-control catalogue entries, policy registration checks, model/entity mismatch checks, inbound-denial checks and API transaction/event assertions.
- Focused regression selection: **15 passed**. Full backend suite: **398 passed in 295.26 seconds**. Python compileall passed; Alembic check reports no new upgrade operations; `git diff --check` passed.
- No schema migration. No Android serializer/scope resolver, Android enablement, inbound business processor, desktop local replica client, or conflict/failover implementation was added in this slice.
- Four pre-existing untracked audit/reviewer files remain untouched.

**Current boundary:** GM desktop outbox producer coverage now includes Site, Department, Position, controlled reference-data categories/items/versions, EmploymentAssignment, Project, ProjectSiteAssignment, ProjectDepartmentAssignment, ProjectTeamAppointment, Employee and the registered Task aggregate/history event types. This is still not a complete company operational change feed; other operational domains and mutation paths must be added before a full replica can be trusted.

**Next:** continue producer coverage across the remaining core operational modules, then implement and test the inbound business-rule processor and GM local replica bootstrap/apply/recovery client. Define explicit two-GM conflict authority and failover rules before enabling independent offline writes. Android remains closed by default.


## 5 December 2026 — Inventory item catalogue replica event

**Implementation:** Added the first inventory-domain entity to the GM replica registry.

- Registered `inventory_item` with its own delivery permission, `inventory.items.read` domain read gate, company-bound scope resolver, exact model resolver and explicit delivery serializer.
- New inventory item creation now appends an outbox event in the same database transaction as the item and audit record. A failed event append therefore prevents the catalogue record from committing without its corresponding sync event.
- Payload is restricted to the inventory item catalogue fields. Creator membership identity is retained only in outbox actor metadata. No stock balances, supplier/payment information or arbitrary ORM fields are included.
- Numeric litre capacity and minimum-stock threshold values are canonicalised to three decimal places in both outbox and snapshot serialization, so delta and snapshot representations agree.
- Inbound writes remain disabled; Android delivery remains disabled. This policy covers the catalogue create event only. There is no item update/deactivation API event producer in this slice.
- Location records, stock movements, receipts, requests, issues, returns, transfers, counts, adjustments, reorder alerts and tool custody workflows are not yet covered by the replica feed.

**Validation:** Focused inventory event, serializer, scope, policy, access-catalogue and API tests passed after fixing a decimal canonicalisation assertion. Full backend regression suite is running; results to be recorded after completion. No migration is expected because this is a registry/producer/serializer extension over existing tables.

**Next:** inventory location visibility and scope semantics need their own resolver before adding location delivery. Then implement immutable stock transaction document/line event groups and the higher-level request/issue/return/transfer workflows as coherent aggregates; do not emit stock events from a partial parent/child write.


**Final verification for the 5 December inventory item slice:** Full backend suite **403 passed in 310.48 seconds**. Python compileall passed; Alembic reported no new upgrade operations; `git diff --check` passed. The earlier note that the suite was running is superseded by this successful result.


## 5 December 2026 — Inventory location catalogue replica event

**Implementation:** Added `inventory_location` to the GM replica policy registry with a separate delivery gate and scope-aware read resolver.

- Delivery requires `sync.delivery.inventory_location` plus `inventory.locations.read`. The resolver mirrors the inventory API's company/site/project visibility: company grants see all company locations; site and project grants see records attached to the exact authorised site or project; unassigned locations require company scope.
- Added an explicit serializer for location identity, code/name/type, parent/site/project relationships, description, active state and timestamps. Creator identity remains in outbox actor metadata. No stock balances or quantities are included.
- Location creation now appends an allowlisted outbox event after the location row is flushed and before the same transaction commits. Event and location creation are atomic.
- The policy currently covers create events only. No location update/deactivation event producer is added. Android delivery and inbound writes remain disabled.
- Focused validation: sync, sync-policy and access-control catalogue suites **110 passed**; the full backend suite is running. No migration is expected because the existing inventory-location table is reused.

**Next:** once full-suite validation is complete, continue with stock movement documents and lines as coherent immutable aggregates. Do not emit partial parent/child stock events or enable handheld delivery before the complete policy, cache invalidation and recovery contract exists.


**Final verification for the 5 December inventory location slice:** Full backend suite **406 passed in 290.06 seconds**. Python compileall passed; Alembic reported no new upgrade operations; `git diff --check` passed. No migration required.


## 5 December 2026 — Immutable stock transaction aggregate replica events

**Implementation:** Added `inventory_stock_transaction` as a coherent posted header-plus-lines aggregate in the GM replica feed.

- Added a dedicated `sync.delivery.inventory_stock_transaction` permission and `inventory.stock.read` scope resolver. Delivery additionally requires company-level `inventory.items.read`.
- The resolver checks every non-null source and destination location on every line. If any endpoint is outside the receiver's current company/site/project stock-read scope, the complete transaction is withheld rather than leaking a partial movement.
- Added a read-only ordered ORM relationship for movement lines and a shared canonical projection used by both outbox event creation and delivery serialization.
- One aggregate event contains the posted header and all ordered lines. It includes stable item/location/tool IDs, movement type, quantity, unit, condition and container-state transitions. It excludes notes, supplier/source references, actor IDs and source workflow document IDs. Quantities use three-decimal canonical formatting.
- Added an exact nested outbox schema for `lines`. It accepts only a non-empty list of line objects with the registered exact field set. This exception is for trusted outbox serialization only; inbound writes remain disabled.
- Transactional event producers now cover all eight stock posting paths: goods receipts, issues, returns, transfer dispatch, transfer receipts, count reconciliation, adjustments and container reclassification. Each event is appended after the complete movement is posted and before the source transaction commits. Zero-variance counts create no movement and no transaction event.
- The API workflow regression asserts that every posted transaction created by the workflow has exactly one aggregate outbox event and that each event line count matches the persisted transaction line count.

**Validation:** Focused stock-transaction policy tests **3 passed**; full backend suite **409 passed in 332.69 seconds**. Python compileall passed; Alembic check reported no new upgrade operations; `git diff --check` passed. No migration required.

**Boundary:** The posted stock journal now has a complete aggregate producer for the currently implemented posting paths. Source documents, reservations, reorder thresholds/alerts, tool asset records and custody investigations remain separate entities and are not implied to be synchronised. Android delivery and inbound writes remain disabled.

**Next:** add individual tool asset identity and custody handover/missing-investigation events with similarly complete parent/child and actor-privacy rules, then continue the remaining stock source documents and inventory control records.


**Final verification rerun after the outbox nested-payload and unsupported-delete guards:** full backend suite **409 passed in 332.69 seconds**. This is the final result for the stock transaction aggregate slice.


## 5 December 2026 — Reusable tool custody and missing-tool replica events

**Status:** Development implementation and full regression validation complete for the currently supported reusable-tool lifecycle. Android delivery and inbound writes remain disabled.

- Registered four fail-closed GM replica entities: `inventory_tool_asset`, `inventory_tool_event`, `inventory_tool_custody_handover` and `inventory_tool_missing_investigation`. Each has its own `sync.delivery.*` permission and uses the existing `inventory.tools.read` domain permission.
- Added explicit, privacy-filtered serializers. Tool asset payloads include stable item/asset identity, serial number, current location or project/custodian, condition/status and lifecycle timestamps. Append-only tool events include custody/location transitions and source references. Handover payloads include the complete ordered tool snapshot. Missing-investigation payloads include current case state and stable custody references.
- Excluded asset notes, tool-event notes and actor IDs, handover notes/acknowledgement/cancellation text, and missing-investigation report/reason/resolution free text and reporter/resolver identities. The authenticated actor remains in outbox metadata.
- Tool asset and event delivery follows current custody scope: exact authorised physical-location scope when stored, exact project scope while issued/missing, and company scope for unlocated/retired assets. Handover and missing-investigation records follow their project scope. Historical tool events follow the current tool asset visibility rule, matching the existing API's access boundary.
- Registration, issue, return, handover acknowledgement, missing report and missing-investigation resolution now publish both the DB-generated append-only tool event and resulting current asset state. Handover create/acknowledge/cancel and investigation create/resolve also publish their parent lifecycle records. Every outbox write occurs before the same business transaction commits.
- Added explicit aggregate serializers and exact nested line allowlists for custody handovers. Inbound writes remain disabled; Android delivery remains disabled.
- Updated access-control seeding so existing company-owned `company_admin` roles that retain the full administrator boundary and `sync.connect` receive the new `sync.delivery.*` feature grants. Ordinary/custom roles are not widened. The global company-admin template already includes the catalogue permissions.
- Regression coverage verifies exact serializer fields and privacy exclusions, location/project/company scope query construction, policy registration and gates, handover nested-field validation, lifecycle/outbox event correspondence and existing-admin grant propagation.

**Validation:** Focused access-control, sync-policy and sync suites: **117 passed**. Full backend suite: **413 passed in 367.66 seconds**. Python compileall passed; Alembic check reported no new upgrade operations; `git diff --check` passed. No schema migration was required.

**Boundary:** This covers the currently implemented tool lifecycle producers only. No repair/retirement API workflow was added. Tool custody event notes and separate investigation progress notes are intentionally not replicated. No Android entity delivery, inbound writes, local replica client or two-GM conflict/failover implementation was enabled.

**Next:** Continue with inventory source documents and control records (stock requests, issues, returns, transfers, reservations, counts/adjustments and reorder alerts) where they carry operational meaning beyond the immutable posted stock journal. Keep each parent/child workflow atomic and privacy-filtered. Then proceed to the inbound business-rule processor and the two-GM local replica bootstrap/apply/recovery design. Preserve the two-GM-only full-replica boundary.


## 5 December 2026 — Internal stock request aggregate and approval lifecycle

**Status:** Implemented and full backend regression validated. Android delivery and inbound writes remain disabled.

- Added the `inventory_stock_request` GM replica entity with an ordered header/line aggregate. Create events include the complete request line set; lifecycle deltas cover submission, approval/rejection/partial approval and full fulfilment.
- Request visibility follows the existing API boundary: project-scoped requests require `inventory.requests.read` for that exact project; requests without a project require the company-scoped permission. Each record also requires the entity-specific `sync.delivery.inventory_stock_request` feature gate.
- Safe projection includes request code, requester employee reference, project/project-location references, requested/needed dates, status, approval timestamp and line item/quantity/unit/container state. It excludes purpose, technical specification, approval notes and creator/approver user IDs. Actor identity remains only in outbox metadata.
- Decision deltas carry the full approved line quantities using the exact nested line allowlist. The outbox validator now applies exact nested allowlists to both create and update events; update events may omit unchanged nested collections.
- Stock transaction lines now carry `stock_request_line_id` as a stable cross-reference. This lets a GM replica calculate partial fulfilment from the immutable posted stock journal without inventing mutable request-line counters. When a request becomes fully fulfilled, its status delta is appended after the stock transaction and any resulting tool custody events in the same transaction.
- No cancellation endpoint was introduced. No direct stock-request line edits or inbound request writes were enabled. Android delivery remains disabled.

**Validation:** Focused access-control, policy, sync and end-to-end stock/tool workflow suite: **119 passed**. Full backend suite: **414 passed in 377.79 seconds**. Python compileall passed; Alembic check reported no new upgrade operations; `git diff --check` passed. No schema migration was required.

**Next:** Continue with reservation lifecycle and stock issue/return source documents. Preserve immutable stock-journal linkage and keep source-document notes, approval text and private employee/payroll information out of replica payloads. After source-document coverage, design the GM local replica apply/recovery protocol and only then enable any client sync behavior.


## 7 December 2026 — Document scan queue test isolation

**Status:** Implemented and full backend regression validated.

- Added optional `company_id` and `document_version_id` filters to document scan job claiming and the one-job worker entry point. Both stale-lease recovery and normal claim queries apply the supplied filters.
- API tests bound worker runs to the exact company and document version under test. This prevents a bounded run from consuming another queued document from the same company.
- The normal background worker omits both filters and continues draining the shared queue. Production queue behavior is unchanged; no migration or worker configuration change was required.

**Validation:** All 16 document scan/promotion API tests passed; the full backend suite passed **418 tests**. Python compileall, Alembic check and `git diff --check` passed.

## 7 December 2026 — Stock reservation lifecycle replica events

**Status:** Implemented and full backend regression validated. Android delivery and inbound writes remain disabled.

- Added `inventory_stock_reservation` as a location-scoped GM replica entity with its own `sync.delivery.inventory_stock_reservation` feature gate and existing `inventory.reservations.read` domain permission. The resolver applies the same physical-location visibility boundary as the inventory API; inaccessible locations withhold the reservation record.
- Added an explicit safe projection containing reservation code, request-line/item/location/project IDs, reserved quantity (three-decimal canonical format), unit, condition, container state, status and reservation/release timestamps. It excludes release reason, creator identity and releasing-user identity.
- Reservation creation appends a create event in the same transaction as the reservation and audit record. Explicit release appends a status/released-at update. When an issue consumes the full outstanding reserved quantity, the issue transaction aggregate is appended first, followed by the reservation's `fulfilled` status event in the same transaction.
- Added `reservation_id` to the immutable stock transaction line projection and exact nested outbox allowlist. The GM replicas can now link each posted issue movement to the reservation it consumes and derive partial fulfilment from the immutable movement journal rather than relying on mutable counters.
- Added serializer, privacy, allowlist, location-scope, policy-gate and end-to-end create/release/fulfilment tests. Company-admin copies receive the new feature gate through the existing narrowly scoped `sync.delivery.*` seeding rule; ordinary/custom roles are not widened.

**Validation:** Focused access-control, sync-policy and sync suites **119 passed**. Full API suite **203 passed in 286.13 seconds**; remaining backend modules **212 passed in 80.94 seconds**; combined **415 passed**. The reservation API workflow was rerun after the final movement-link assertion: **1 passed**. Python compileall and `git diff --check` passed; Alembic check reported no new upgrade operations. No schema migration required.

**Boundary:** Reservation create/release/fulfilled state is covered. Partial fulfilment is derived from posted stock movement lines carrying `reservation_id`; there is no separate partial-quantity counter event. Inbound writes and Android delivery remain disabled. Stock issue and return source-document lifecycle entities still need their own privacy-filtered replica contracts.

**Next:** Add stock issue and return source-document lifecycle events, preserving the immutable stock transaction as the quantity authority and excluding notes/actor identities. Then cover transfer/reservation-adjacent control records and reorder alerts before designing the GM local replica apply/recovery protocol.



## 7 December 2026 — Stock issue and return source-document replica lifecycle

**Status:** Implemented and full backend regression validated. Android delivery and inbound writes remain disabled.

- Added inventory_stock_issue and inventory_stock_return to the GM replica registry, each with a distinct sync.delivery feature gate and the existing inventory.issues.read / inventory.returns.read location-scope permission. Delivery is withheld when the receiving GM lacks visibility of the document's physical stock location.
- Stock issues publish a create event after the issue and posted stock transaction are persisted in the same transaction. A separate acknowledgement delta is emitted when the receiving employee acknowledges the issue.
- Stock returns publish a complete ordered header/line aggregate at creation, followed by posted and acknowledged lifecycle deltas. The return lines retain the exact original issue transaction-line reference, item, quantity, unit, return condition, resulting stock condition and container state.
- The explicit projections exclude issue/return free-text notes, acknowledgement notes, and creator/issuer/receiver/acknowledger user identities. Employee references needed to identify the issue recipient and return parties remain stable employee IDs; the authenticated actor remains in outbox metadata.
- Return aggregate delivery uses the same location visibility boundary as the API and eagerly loads the complete line set. Exact nested outbox allowlists reject unapproved line fields. Inbound writes and Android delivery remain disabled.
- Reservation, issue and return lifecycle deltas now include updated_at, keeping the replica's entity timestamp current as status transitions are applied. The immutable posted stock transaction remains the authority for physical quantities; issue lines link to reservations, and return lines link to original issue movement lines.

**Validation:** Full backend suite **415 passed in 374.70 seconds**. Post-review focused regression covering sync policies and the stock/request/reservation/issue/return API workflows **92 passed in 60.22 seconds**. Python compileall passed; Alembic check reported no new upgrade operations; git diff --check passed. No schema migration was required.

**Boundary:** This covers the currently implemented issue and return source-document lifecycles, not stock transfers, stock counts/adjustments as source documents, reorder thresholds/alerts, or a local replica client. Android delivery and inbound writes remain disabled. Desktop replica bootstrap/apply/recovery and explicit two-GM conflict/failover authority are still outstanding.

**Next:** Continue with transfer source-document lifecycles and reorder control records, then design and implement the GM local replica bootstrap/apply/recovery protocol before enabling any client sync behavior.


## 7 December 2026 — Stock transfer, receipt and discrepancy replica lifecycle

**Status:** Implemented and regression validated. Android delivery and inbound writes remain disabled.

- Added separate GM replica entities and delivery gates for stock transfers, posted transfer receipts and transfer discrepancies. All three use `inventory.transfers.read` and a fail-closed resolver requiring visibility of both the source and destination locations. Receipt and discrepancy visibility is inherited through the company-bound transfer relationship, not a caller-supplied transfer ID.
- Transfer projection contains both physical endpoints, status, request/dispatch timestamps, dispatched-by employee reference, dispatch transaction ID and the complete ordered dispatch plan. Notes and user actor IDs are excluded.
- Transfer creation appends a complete draft aggregate. Dispatch appends the immutable dispatch movement before the transfer status delta. Each posted arrival is a separate immutable receipt aggregate, followed by the transfer's updated in-transit/partial/received state. Receipt projections retain exact transfer-line links and received condition/quantity.
- Discrepancy reports are delivered as aggregates with coded reason and loss quantities, but no free-text reason details or notes. Review, closure and cancellation are allowlisted status/timestamp deltas. Closure also updates the parent transfer state. User actor identities and cancellation explanations remain excluded.
- Stock transaction line projection now includes the exact source-document cross-references for reservations, returns, transfers, and transfer receipts (`reservation_id`, `return_line_id`, `transfer_line_id`, `transfer_receipt_line_id`, plus the existing stock-request line reference). This lets the GM replica reconcile physical movement lines to their exact source lines even when the same item appears more than once.
- Added tests for the three projections, exact nested allowlists, privacy boundaries, two-location scope resolution, transfer create/dispatch/receipt/discrepancy outbox events and movement-to-source-line links.

**Validation:** Full backend regression suite **416 passed** (API **203**, remaining backend modules **213**). After the final return/transfer source-line cross-reference adjustment, sync-policy tests **90 passed** and the two complete inventory API workflows **2 passed**. Python compileall, `git diff --check` and Alembic check passed; no new upgrade operations detected. No schema migration required.

**Boundary:** Transfer receipts are emitted only after posting and are immutable. Draft transfer and discrepancy records are delivered as controlled source documents; only allowlisted lifecycle fields can subsequently change. Android delivery and inbound writes remain disabled.

**Next:** The server-side inventory source/control feed now covers goods receipts, requests, issues, returns, reservations, transfers, counts, adjustments, container reclassification and reorder controls. Next, design the GM desktop replica bootstrap, durable local apply journal, idempotent incremental apply, cache invalidation, snapshot/delta recovery and explicit two-GM offline conflict/failover authority before enabling client sync behavior.


## 7 December 2026 — Stock transfer, receipt and discrepancy replica lifecycles

**Status:** Implemented and full backend regression validated. Android delivery and inbound writes remain disabled.

- Added three GM replica entities: inventory_stock_transfer, inventory_stock_transfer_receipt and inventory_stock_transfer_discrepancy. Each has its own sync.delivery feature gate and uses inventory.transfers.read.
- Transfer visibility requires the receiving GM to have current read access to both the source and destination locations. Receipt and discrepancy visibility is resolved through the parent transfer and applies the same two-endpoint rule; no partial one-location disclosure is allowed.
- Transfer creation publishes the complete ordered dispatch plan and draft status. Dispatch publishes the immutable stock transaction first, then the transfer's in_transit state and dispatch references. Each physical receipt publishes a separate complete posted receipt aggregate; the parent transfer publishes its updated partially_received/received state.
- Transfer discrepancies publish a complete loss-report aggregate with controlled reason code and quantity-lost lines. Review, posting/closure and cancellation publish status/timestamp deltas. Closing a discrepancy also publishes the parent transfer's resulting status in the same transaction.
- The explicit projections exclude free-text transfer/receipt/discrepancy notes, discrepancy reason details, cancellation reason and actor user IDs. Stable employee references remain where operationally required. Return/receipt/discrepancy line aggregates use exact nested outbox allowlists.
- Added transfer_line_id and transfer_receipt_line_id to immutable stock transaction line projections and their exact nested allowlist. Dispatch and receipt movements can now be traced to the exact transfer source line and receipt line while the posted stock journal remains the physical quantity authority.
- All source-document events are appended in the same database transaction as their underlying business operation. No schema migration was required.

**Validation:** Focused access-control, sync-policy, sync registry and end-to-end transfer regression **122 passed**. Full backend suite **417 passed in 434.57 seconds**. Python compileall passed; Alembic check reported no new upgrade operations; git diff --check passed.

**Boundary:** Transfer create/dispatch, partial and final receipts, discrepancy create/review/close/cancel lifecycle events are covered. No transfer cancellation route exists. Android delivery and inbound writes remain disabled. No desktop replica bootstrap/apply/recovery or two-GM conflict/failover implementation is enabled.

**Next:** Cover stock counts, adjustments, container reclassification and reorder thresholds/alerts as separate operational source/control entities. Then design the GM desktop replica bootstrap, incremental apply, cache invalidation, recovery and two-GM conflict/failover protocol before enabling client sync behavior.



## 7 December 2026 — Goods receipt, count, adjustment, container and reorder control replica lifecycles

**Status:** Implemented and full backend regression validated. Android delivery and inbound writes remain disabled.

- Added six GM replica control/source entities: `inventory_goods_receipt`, `inventory_stock_count`, `inventory_stock_adjustment`, `inventory_container_reclassification`, `inventory_reorder_threshold`, and append-only `inventory_reorder_alert_acknowledgement` events. Each uses its existing location-scoped read permission and a distinct delivery feature gate.
- Goods receipts publish the complete ordered receipt aggregate at creation and status/posted-transaction deltas when posted. Supplier and delivery references needed by management are retained; free-text notes and line discrepancy notes are excluded.
- Stock counts publish captured system quantities and physical counted quantities. Corrections to count lines publish the complete revised line set; review, posting and cancellation publish status/timestamp deltas. Variance remains derivable from the captured system and counted quantities.
- Stock adjustments publish coded correction intent and ordered directional quantity lines, followed by independent review, posting and cancellation lifecycle deltas. Free-text reason details and notes are excluded.
- Container reclassification publishes whole-drum full-to-empty classification and its review/post/cancel lifecycle. It does not imply a measured residual fuel volume; reason details, notes and cancellation text are excluded.
- Reorder thresholds are delivered as location-scoped control records. Low-stock alert creation and resolution remain derived from the stock ledger and threshold state; only the human acknowledgement is an append-only sync event. This avoids treating a computed alert as an independently mutable stock record.
- Immutable stock transaction line projections and exact nested allowlists retain source-line links for goods receipts, stock counts, stock adjustments and container reclassification, alongside the existing stock request, reservation, return and transfer references. The posted stock journal remains the quantity authority.
- All entities use the same location visibility boundary as their APIs, complete ordered line aggregates are loaded for delivery, and outbox events are appended in the same transaction as the underlying business operation. No schema migration was required.
- Document scan test/administrative runs can be bounded by company and document version; the normal background worker leaves both filters unset and retains its shared-queue behavior.

**Validation:** Full backend suite **418 passed in 329.91 seconds**; API suite **203 passed**; focused access-control/sync-policy/sync registry regression **122 passed**; document scan/promotion regression **16 passed**. Python compileall, Alembic check and `git diff --check` passed.

**Boundary:** This completes the current server-side inventory control/source-document replica feed, not the local desktop replica client. Android delivery, inbound writes and client-side apply remain disabled.

**Next:** Design the GM desktop replica bootstrap, durable local apply journal, idempotent incremental apply, cache invalidation, snapshot/delta recovery and explicit two-GM offline conflict/failover authority before enabling client sync behavior.


## 7 December 2026 — GM desktop replica protocol design baseline

**Status:** Architecture design recorded; no delivery or inbound feature enabled.

- Inspected the current GM device registration, company-wide outbox, legacy GM changes pull/acknowledgement, Android snapshot staging, entity policy registry, local client directories, and incoming change ledger.
- Confirmed the GM route is a raw company-wide outbox feed guarded by `sync.replica.full`; it has no complete GM snapshot/bootstrap endpoint. The existing staged snapshot service is Android-only and has a limited eight-model manifest map.
- Confirmed 38 entity policies are registered, but the shared scope resolver and canonical serializer do not yet support ten registered types: department, employment assignment, position, reference category/item/version, project department/site assignments, project team appointment, and site.
- Linux and macOS client directories are currently empty. The server-side incoming ledger preserves received submissions but does not apply them to business tables; no complete two-GM conflict-resolution workflow exists.
- Authored `07_Implementation/GM_Desktop_Replica_Protocol_Design_20261207.md`, defining GM-only snapshot bootstrap, durable local apply journal, atomic installation, contiguous revision handling, acknowledgement-after-commit, local pending intent separation, explicit two-GM conflict handling, recovery, security, and phased release gates.

**Decision:** Do not reuse or enable the Android filtered snapshot path for GM desktops. Build a separate `sync.replica.full` snapshot contract and local durable store. Keep inbound writes and Android delivery disabled. No schema or production configuration changed in this design step.



## 7 December 2026 — GM desktop snapshot bootstrap foundation

**Status:** Server-side GM bootstrap implemented and validated; local desktop replica client not yet implemented.

- Added one shared `SYNC_ENTITY_MODELS` registry for all 38 registered sync entities. Added the ten missing scope resolvers and explicit privacy-filtered serializers for site, department, position, employment assignment, reference category/item/version, project site/department assignments, and project team appointments.
- Added GM-only staged snapshot routes for create, page retrieval, and acknowledgement. They require an active `gm_desktop` registration bound to the current membership and company-level `sync.replica.full`. Android devices are rejected.
- GM snapshot manifest is generated under PostgreSQL `REPEATABLE READ`, includes inactive historical projects, stores immutable ordered pages and canonical SHA-256, and activates the legacy GM delta cursor only after exact acknowledgement.
- Added per-item `schema_version` and `entity_revision` to staged snapshot storage and page responses. The entity revision is read from `SyncEntityRevision` in the same MVCC snapshot as the company revision. Migrations `b9e3d4c6a721` and `c2a4d8e7f901` add the positive/nonnegative constraints and invalidate older in-flight snapshots that used previous manifest shapes.
- Tightened snapshot acknowledgement to require every expected page number in order, rather than relying on page count alone. Entitlement fingerprint, manifest digest, item count, expiry and monotonic cursor are checked before activation.
- Added end-to-end regression for snapshot company revision 2, project entity revision 1, immutable snapshot contents, post-snapshot company revision-3/entity revision-2 delta, Android rejection, and full-replica permission enforcement.

**Validation:** API tests **203 passed**; non-API backend tests **220 passed**; total **423 passed**. `compileall`, Alembic check (no drift), and `git diff --check` clean. Migration applied locally.

**Remaining:** Linux/macOS local replica store, atomic local snapshot installation, durable idempotent delta apply, crash recovery, inbound business processor, and audited two-GM conflict/failover authority. Android delivery and inbound writes remain disabled.


## 7 December 2026 — Correct duplicate outbox entity-revision declarations

**Status:** Corrective source fix implemented and sync regression suite passed.

- The latest snapshot revision work had accidentally re-declared `entity_revision` in the `SyncOutboxEvent` ORM model with an invalid zero default, shadowing the original required, no-default column declaration. The response schema also repeated the same field.
- Removed both duplicate declarations and added a regression asserting that the outbox entity revision has neither a Python nor server-side zero default. The authoritative outbox creation service continues to set the incremented positive entity revision explicitly.
- No database migration was required: the existing database column already has no default, and Alembic reports no drift.

**Validation:** `tests/test_sync.py` **27 passed**; focused regression **2 passed**; `compileall`, Alembic check and `git diff --check` passed. The previous complete checkpoint remains 423 tests passed before this source-only correction.

**Next:** Begin Phase B of the GM desktop replica protocol: implement a durable local SQLite replica store with atomic snapshot staging/installation, strict manifest verification, contiguous/idempotent delta apply and acknowledgement-after-commit. Keep production encryption as a release gate; use only a documented encrypted-storage configuration until an approved cross-platform encrypted SQLite solution is available. No local client or inbound business writes are enabled yet.


## 7 December 2026 — Phase B local GM replica engine foundation

**Status:** Implemented, tested, and committed as a development foundation. Not yet production-enabled or integrated into a desktop UI.

- Added `07_Implementation/Replica_Engine/`, a cross-platform Python package foundation for Linux/macOS local replica storage.
- Snapshot flow: fixed-page staging; exact page-envelope metadata, ordinal, entity identity, schema, and payload validation; idempotent identical page retries; canonical JSON SHA-256 verification matching the backend; and atomic replacement of active entity projections only after complete verification.
- Snapshot acknowledgement is an explicit local state transition. Delta application is blocked until the exact installed snapshot is acknowledged locally. A fresh baseline clears the old event journal atomically and cannot roll back the locally committed cursor.
- Delta flow: transactional event journal, projection mutation and applied cursor; strict contiguous company/entity revision checks; exact replay idempotency; changed/unknown replay rejection; partial update merge; and retained delete tombstones. Actor/device/source UUIDs and timezone-aware event timestamps are validated.
- Production opening is SQLCipher-only and fails closed if the SQLCipher driver/key is unavailable. The ordinary SQLite adapter is explicitly test-only. No plaintext production database was created.
- Explicit schema registry is required at construction; unknown entity/schema versions fail closed. Typed operational tables, per-entity validators, aggregate-reference validation, OS key-store adapters, encrypted backups, HTTP transport and UI integration remain future work.

**Validation:** Backend + replica-engine combined suite passed **441 tests** before the final page-envelope metadata guard; the updated replica-engine suite independently passes **18 tests**. Python compile checks and `git diff --check` passed. Alembic reports `No new upgrade operations detected`. No database migration was needed.

**Security/release gate:** The current Nick-arch environment has no installed Python SQLCipher driver. This package cannot create a production local database until a maintained SQLCipher build is selected and packaged for Linux/macOS, with OS-protected key storage and encrypted backup/recovery.

**Next:** Register the complete approved entity/schema map from backend policy definitions; add domain-aware validators and relational projections; select/package SQLCipher and OS key-store adapters; then build the authenticated snapshot/delta transport adapter. Android delivery and inbound business writes remain disabled.


## 7 December 2026 — Complete GM entity schema registry mirrored into replica client

- Added a client-side explicit schema registry for all **38** backend GM delivery entities. The current delivery schema version is 1 for each registered entity.
- Compared the client registry directly against `app.sync_policy.SYNC_ENTITY_POLICIES`; exact entity-name and version mapping matched (38/38).
- Exported the registry/default factory for ReplicaStore construction and added a coverage regression. Updated replica-engine suite: **19 passed**.
- The registry is a version gate, not a substitute for the remaining per-entity payload and aggregate-reference validators.


## 13 December 2026 — Inventory ordering fix and encrypted replica validation

**Inventory issue/return integrity**
- PostgreSQL does not guarantee result ordering for a query using `IN`. Individually tracked tools could therefore be written to issue movement lines in a different order from the storekeeper's submitted selection, causing later returns to attach condition to the wrong physical tool.
- PR #8 now acquires overlapping tool-asset row locks in stable primary-key order, then reconstructs the selected assets in the exact caller-supplied order before creating movement lines.
- The regression test deliberately submits the asset IDs in reverse primary-key order and verifies both movement-line mapping and the subsequent usable/damaged/missing asset lifecycle by identity, not by assumed tag order.
- Final clean GitHub Actions run #49040930727 passed **426 backend tests, zero failures** on PostgreSQL 18 / Python 3.14. Database safety checks passed. Temporary diagnostic logging was removed before this clean run.
- PR #8 is ready for review and remains unmerged.

**Diagnostic and branch cleanup**
- Temporary diagnostic PR #7 was closed as superseded; its branch and history were preserved.
- Compared `verify/inventory-safety-batch` with `main`. Inventory API, stock-return safeguard migration, API tests and inventory authorization tests are identical. The only material difference is an older PostgreSQL CI workflow on the verification branch. No code needs to be merged from that branch.

**Encrypted GM replica storage**
- PR #9 pins `rotki-pysqlcipher3==2026.12.1` via SHA-256 hashes for the five CPython 3.14 standard-ABI wheels used by the CI matrix. The release bundles SQLCipher 4.21.0 and OpenSSL 3.5.10; the package is imported as `sqlcipher3`.
- Hash-pinned CI run #49039808252 passed all five targets: Linux x86_64, Linux ARM64, macOS Apple Silicon, macOS Intel and Windows x86_64. Each platform passed **99 replica-engine tests** and confirmed SQLCipher 4.21.0.
- Tests cover encrypted-file creation, ciphertext-at-rest, persistence with the correct key, wrong-key rejection and invalid-key rejection.
- The backend workflow on PR #9's still-unfixed `main` base reproduced the original inventory issue/return ordering failure. PR #9 does not modify backend code; rerun backend validation after PR #8 is integrated.
- Production replica remains disabled. OS credential-store integration, secure device credential handling, encrypted backup/restore, key rotation/recovery, typed relational projections, aggregate validation and authenticated transport remain release gates.

**Repository checkpoint**
- `main`: `d2ec7db0cc874d0785adbc2c3a8bf41434fc2b03`.
- PR #8: head `b75376f5d1fc0859dc88743369e25651d8b1a608`, ready for review, clean backend CI green, unmerged.
- PR #9: head `977ca502f42a838b2cba64580150e52fdcc48271`, draft, hash-pinned SQLCipher CI green, unmerged; backend check awaits PR #8 integration.
- No production database, company data or production configuration was changed.

**Next:** Await the user's explicit merge decision for PR #8. Once integrated, rebase/revalidate PR #9 against the corrected main branch. Then design OS credential-store adapters and encrypted backup/recovery before enabling any local GM production replica.

## 14 December 2026 — GM sync entitlement and immutable create-event contract

**Status:** Safety and event-contract implementation advanced on isolated branch `fix/gm-sync-event-contracts`. Not yet locally tested, not opened as a PR, and not merged.

**GM full-company entitlement**
- GM snapshot creation, page reads and acknowledgement explicitly require the complete company-wide task-reference grants: `employees.read`, `operational_plans.read`, `project_locations.read`, `positions.read`, `competencies.read` and `authorisations.read`.
- Snapshot and delta paths compare the effective permission fingerprint against the acknowledged snapshot baseline. GM delta pull and acknowledgement use the revalidated authentication/device context inside a repeatable-read transaction.
- Regression tests remove each reference grant independently and verify snapshot creation fails closed; the existing GM delta test verifies changed permissions reject further pull and acknowledgement.

**Immutable create-event projection**
- `record_sync_outbox_event` now resolves the registered entity model and serializes the complete safe delivery projection inside the caller's still-uncommitted business transaction. The projection is stored in the outbox at event time. It is never reconstructed from mutable live state during pull.
- All 38 registered entity policies were statically cross-checked against the model registry and explicit serializer branches: 38/38 mappings and 38/38 serializers.
- Task, contributor, assignment-history and workforce-requirement references are marked visible only when the referenced records belong to the same company. The serializer continues to exclude non-delivery/private fields.
- Event schema versions default to the current registered delivery schema. Create input remains constrained by each producer's create allowlist; the persisted outbox create payload is the full delivery projection.
- Inbound idempotent retries return the already-committed event before attempting to serialise current entity state. Retry validation checks the original source submission and the stored projection's complete shape and identity.
- GM delta pull validates each event's registered entity, schema version, operation-specific payload shape, and create identity before advancing the delivered cursor. A malformed or legacy partial create returns HTTP 409 without advancing the cursor.
- Regression coverage checks full project/site create projections, schema version, immutability after a later project update, and rejection of a simulated legacy partial create without cursor advancement.

**Validation limitation:** No tests have been executed for this branch. GitHub Actions runs/retries remain intentionally disabled because the user's Actions allowance is exhausted. Do not describe this implementation as tested or production-ready. A full local backend test run and review of aggregate create-event producers are still required.

**Implementation code head at checkpoint:** `d2a326c902a7472dfd2c5a465cd8f43a4dbed96d` (the subsequent progress-log-only commit records this checkpoint).

**Next:** Run the focused backend sync/policy/API tests in the local backend environment when the user can safely provide a test run, then the full backend suite. Inspect any failures before opening a draft PR. Keep Android delivery, inbound business writes, and production GM replica activation disabled.


## 15 December 2026 — Replica integrity checkpoint and reference inventory

**Status:** Documentation-only mapping checkpoint committed on `fix/gm-sync-event-contracts`. No production database or schema was changed.

- The latest local Replica Engine regression run passed **99 tests** after pulling commits `098d6e3` and `f5665a0`. The two new tests verify rejection of duplicate nested aggregate row IDs and line numbers. The Python environment emitted two `sys.prefix` / `sys.exec_prefix` warnings because the Backend virtual environment was used from the sibling Replica Engine directory; the tests still passed.
- The Backend API regression run passed **205 tests**. Combined verified local test count at this checkpoint: **304 passed**.
- Added `07_Implementation/GM_Replica_Entity_and_Reference_Inventory_20261215.md`, recording all 38 registered GM replica entity types, nested inventory aggregate roots, first-pass reference candidates, confirmed examples of company-scoped inventory composite foreign keys, and the reasons immediate local foreign-key enforcement is not yet safe.
- The inventory confirms that stock transaction lines can reference multiple source-document line types and that several of those links are company-and-item-aware. This is a critical invariant for future warehouse/replica validation.
- The mapping is explicitly provisional. It does not authorise new validation rules, SQLite foreign keys, changes to backend constraints, Android delivery, or inbound replica writes.

**Next:** Continue inspecting all 38 backend model/policy/serializer/event-producer paths. Build a verified declarative relationship matrix, including required/optional/conditional/visibility-sensitive semantics, external references, aggregate ownership, revision ordering and tombstone behaviour. Only after that matrix is reviewed should we implement snapshot/delta reference validation or typed relational projections.


**Follow-up inspection — policy and inbound boundary**
- Cross-checked all 38 backend sync policies against the delivery inventory and recorded each entity's read permission and scope kind in the reference inventory document.
- Confirmed Android delivery is disabled for all 38 entities. The inventory, Task and most organisation/reference policies also explicitly disable inbound changes.
- Identified an important exception requiring deliberate review: `employee` and `project` inherit `inbound_enabled=True` and define domain write permissions. The inbound HTTP route stores validated submissions as `received`; the separate outbox helper can atomically accept a matching source change or record a conflict. No business API call site using the source-change acceptance path was found during this inspection. This is a policy/workflow question to resolve before any GM client write capability is implemented; no policy was changed.
- The reference inventory now also records aggregate event-producer behaviour, Task visibility resolution and the distinction between inbound receipt and domain acceptance.


**Warehouse relationship deepening**
- Inspected backend model constraints for Task, Task collaboration/workforce requirements, reference data, project relationships/locations and inventory.
- Confirmed the Task model uses composite company/project/revision/stage relationships; Task dependency endpoints are constrained to the same company and project. Reference item versions are constrained to the same company and category as their item and optional parent.
- Extracted **151 foreign-key constraint declarations** from the inventory model module. Documented the nested child-parent/item relationships and the nine stock-transaction source-document links that additionally enforce same-company and same-item identity.
- Identified backend inventory tables that are intentionally outside the current 38-entity replica projection, including reorder-alert roots/events and missing-investigation notes. The reorder acknowledgement's alert reference therefore needs explicit external-target handling.
- Recorded that many backend membership actor constraints are not delivery fields and must not be recreated by leaking actor UUIDs into the local replica.
- No code, database schema, permissions, sync delivery flags or production settings were changed in this inspection stage.


**Aggregate event semantics**
- Inspected inventory projection builders and mutation event call sites. Create events capture complete safe aggregate projections with deterministic nested-line ordering.
- Inventory update events are allowlisted patches. If a nested `lines` field is included, its projection builder supplies the complete current ordered array, so it is a whole-array replacement rather than a per-line patch. The local JSON delta merge replaces that field while retaining unrelated root fields.
- Recorded the atomic apply requirements and the remaining mutation-coverage question for stock-count and stock-request line updates. Policy allowlists alone are not proof that a mutation path currently exists.
- No implementation changes or new tests were needed for this documentation-only inspection.


**Record-level scope resolver inspection**
- Mapped the concrete SQL scope resolver for all current policy families. Key findings are recorded in the reference inventory document.
- Warehouse stock transactions are posted-only and all-or-nothing: the caller needs item-read access, and every non-null source/destination location on every movement line must be visible. Transfers similarly require visibility of both source and destination locations. Transfer receipts/discrepancies inherit scope through the parent transfer.
- Tool events inherit visibility from the current tool asset; tool assets resolve by current location, then project, then company scope. Requests without a project use company scope; project-linked requests use project scope.
- Employee delivery is conservative: without company-wide employees.read, every active effective-dated assignment must be covered by the caller's applicable site/department/project grant. Task child delivery is parent-joined and project-scoped; dependency records require both endpoint Tasks.
- These rules confirm that reference integrity must account for intentional aggregate withholding and visibility markers, not just missing UUIDs.
- Documentation only; no policy, resolver, schema or code changes.


**Payload nullability and visibility inspection**
- Compared all 38 delivery-contract reference fields with the Replica Engine's entity-specific nullable-field registry.
- Documented nullable reference fields and nested transaction-line links. Explicitly separated delivery-payload nullability from backend database nullability and from lifecycle-dependent domain optionality.
- Confirmed Task references require paired visibility markers: absent, visible and restricted references are distinct states; hidden references must not be treated as dangling UUIDs.
- No implementation changes or tests required; this was a source-contract inspection.


**First warehouse domain-validation slice — committed, awaiting local verification**
- Added Replica Engine checks for the posted stock transaction aggregate, mirroring the backend model's transaction/line CHECK constraints: posted-only state, transaction/movement enumerations, non-empty lines, positive line numbers and quantities, non-empty units, stock condition/container-state values, movement location shape, return/transfer source-line shape, adjustment/reclassification link rules, tool quantity one, and within-aggregate uniqueness of tool/source-line references.
- Added regression cases for invalid states and values, invalid movement/location combinations, source-link conflicts and duplicates, plus all eight valid movement location shapes.
- Compared optional SQLAlchemy inventory model fields with replica nullability declarations and corrected missing nullable container-state fields on reorder thresholds, reservations and nested line aggregates. This prevents valid backend projections containing null container state from being rejected locally.
- Cross-aggregate reference existence, company/item equality against other aggregates, and global uniqueness across separate transactions are not implemented by this slice.
- **Not yet tested locally.** Request a focused test run of `tests/test_payload_validation.py`, then the full Replica Engine suite if focused tests pass. No backend database or migrations were changed.

**Stock transaction validator — local verification completed**

- The focused payload-validation suite passed **88 tests**.
- The complete Replica Engine suite then passed **115 tests**, with zero failures.
- Both runs used the Backend virtual environment from the sibling Replica Engine directory. Python emitted harmless `sys.prefix` and `sys.exec_prefix` RuntimeWarnings about the relative virtual-environment path; they did not affect test execution.
- This completes local verification of the posted stock-transaction aggregate validator and its nullability corrections within the Replica Engine test suite.
- Cross-aggregate reference validation, global uniqueness across separate transactions, and typed relational projections remain outstanding. The successful test run does not imply those capabilities are implemented.
- No production database, migration, or production configuration was touched.

**Next:** Begin the verified warehouse cross-aggregate reference matrix and validation design. Map source-document child rows, item/company identity, locations, tool assets, reservations, and externally scoped references before implementing enforcement. Keep the branch isolated and do not merge to `main`.

## 15 December 2026 — Warehouse reference registry and posting-order inspection

**Status:** First declarative reference slice implemented and documented. Cross-aggregate enforcement remains deferred.

**Work performed:**

- Added `camp_replica/reference_registry.py` with immutable typed declarations for all 13 reference fields on `inventory_stock_transaction.lines[]`.
- Added eight reverse source-document-to-stock-transaction root references, including their payload nullability and lifecycle notes.
- Encoded the backend's confirmed identity distinctions: same-company references versus same-company-and-same-item source-document references.
- Deliberately kept the tool-asset link at the backend-confirmed company scope. The database FK does not itself encode a composite same-item relationship, so the registry does not invent one.
- Added `tests/test_reference_registry.py` for reference-field coverage, company/item scope declarations, tool-asset constraint accuracy, reverse posting-link coverage, duplicate detection and invalid registry metadata.
- Extended `GM_Replica_Entity_and_Reference_Inventory_20261215.md` with the verified movement reference table, reverse posting links and event-ordering findings.

**Important event-ordering finding:**

Inspection of the actual API posting paths confirmed that transfer receipt posting emits the complete stock transaction event before the transfer-receipt aggregate event. The stock transaction can therefore contain a valid `transfer_receipt_line_id` whose target has not yet arrived in the local event stream. Immediate per-event missing-target rejection would incorrectly reject valid data.

The next validation design must account for durable deferred references, complete-snapshot validation, visibility and tombstones, while preserving atomic delta journal/cursor commits and contiguous revision handling. No server event reordering or silent reference nulling is authorised.

**Result and limitations:**

- The new registry is declarative and structurally tested; it does not yet perform live cross-aggregate existence checks.
- No local foreign keys or reference rejection rules were enabled.
- No backend model, API, event producer, migration, permission, production database or production setting was changed.
- The new tests have not yet been run locally; request a focused registry test followed by the full Replica Engine suite after this work is ready for verification.

**Next:** Continue the inventory relationship matrix across source-document headers, nested line ownership, transfer/return/tool event links and scope-sensitive targets. Then design the durable pending-reference lifecycle before adding enforcement.

**Follow-up — inventory relationship registry expanded**

- Expanded the declarative reference registry to **93 distinct source-field declarations** across the 19 inventory entity families, including nested aggregate children and reverse posting links.
- Added coverage for locations, receipts, counts, adjustments, container reclassification, requests, reservations, issues, returns, transfers, discrepancies, tool assets/events/handovers/missing investigations, and reorder alert acknowledgements.
- Explicitly marked `project_location` and `inventory_reorder_alert` as external targets because they are not independently delivered in the current 38-entity replica contract.
- Changed nullability metadata to allow an explicit unclassified state. Required/optional semantics must be reconciled with the delivery serializers; unknown must not silently become optional or required.
- Added tests for inventory-family coverage, external-target declarations and explicit unknown-nullability handling.
- A targeted source scan found no duplicate source-field declarations across the combined registry.
- The expanded registry is still a declarative map only. Business-rule/trigger links, parent/child ownership, lifecycle consistency, deferred resolution, and tombstone behaviour remain to be inspected before enforcement.
- Tests have not yet been run locally. No backend source, schema, migration, production database or production configuration changed.

**Trigger-level relationship verification correction**

- Inspected the PostgreSQL trigger `campops_block_anonymous_individual_tool_movement`. Although the stock movement line's declared tool-asset FK is company-scoped, the trigger additionally requires the exact tool asset's `item_id` to match the movement line's `item_id` for issue/return movements. The registry now records the domain invariant as company-and-item, while identifying its trigger source accurately.
- Inspected `campops_guard_inventory_stock_return_line`. The return line's `original_issue_transaction_line_id` is trigger-validated against the same company and item, original issue aggregate, posted issue transaction, movement type, unit and remaining returnable quantity. Added this nested reference to the registry with company-and-item scope.
- Updated regression tests to preserve both trigger-derived rules.
- This supersedes the earlier FK-only interpretation in this work session. No backend trigger, migration, production database or production configuration was changed.

**Further trigger review — tool custody and investigation relationships**

- Added the trigger-verified return-line link to its original issue transaction movement line. The database trigger checks company/item identity, the linked original issue aggregate, posted issue transaction and movement type, unit, and remaining returnable quantity.
- Corrected the tool-asset movement relationship: the declared FK is company-scoped, but the PostgreSQL trigger additionally enforces same-item identity for exact-tool issue/return movements.
- Inspected tool-event triggers and documented same-asset/lifecycle checks for issue/return movement lines, custody-handover child lines and missing-investigation cases.
- Documented that custody-handover child lines must match the header's outgoing/incoming employees and the asset's current project/custodian state; missing-tool investigations snapshot the latest verified issue event line for the same asset.
- The combined declarative inventory registry now contains **94 unique source-field declarations**, with no duplicate source-field keys found in the source scan.
- Added regression coverage for the trigger-derived relationship metadata. Tests remain pending local execution.

**Reference nullability reconciliation**

- Reconciled all **94** warehouse reference declarations against the Replica Engine payload validator's entity-level and nested-line nullability rules.
- Every registry entry now explicitly declares required (nullable=False) or optional (nullable=True) status. No unclassified nullability remains in this slice.
- Added a regression test that compares every top-level and nested lines[] reference path directly against the payload validator's nullability declarations. Future serializer contract changes will therefore expose a stale relationship registry.
- Current registry composition: 94 unique source-field declarations, 36 optional and 58 required references.
- These are payload-level nullability facts, not a claim that every non-null reference target must be visible to every device. Scope and delivery entitlement still govern target availability.

**Target-availability classification**

- Added a separate target-visibility classification to all 94 warehouse relationship declarations.
- **51 required:** expected in the complete GM projection based on the current entitlement and matching delivery guarantees.
- **41 may be withheld:** target entity has an independent read permission or scope resolver, so its absence is not automatically an integrity fault.
- **2 external:** project locations and reorder-alert roots are outside the current 38-entity projection.
- Added tests for required, scope-withheld and external examples, plus mandatory explanations for external targets.
- This classification is separate from payload nullability and company/item identity. It is the basis for future deferred-reference handling, not yet an enforcement rule.
- Required-target validation must still account for the proven transfer-receipt forward event reference. Policy and scope changes must trigger review of these classifications.

## 15 December 2026 — Durable GM replica reference index implemented

**Status:** Implemented on `fix/gm-sync-event-contracts`; local test execution pending.

**Work performed:**

- Added pure reference extraction and identity-validation helpers in `camp_replica/reference_validation.py`.
- Added durable SQLite reference target/link indexes in `camp_replica/reference_index.py`.
- Integrated the index into snapshot installation and delta application in `camp_replica/store.py`.
- Added root and nested-child target indexing for all declared target paths.
- Added durable `resolved`, `pending` and `external` link states.
- Snapshot installation builds target indexes first, then validates links, so manifest item order does not affect resolution.
- Delta processing updates reference indexes in the same transaction as entity projection, event journal and cursor advancement.
- Required targets fail closed when absent. Scope-withheld references remain pending and resolve automatically if their target later arrives. External references remain explicitly external.
- Company and item identity are checked when a target is available. Duplicate nested target identities, removal of resolved targets and tombstones that strand pending references are rejected.
- Added `ReplicaStore.reference_status_counts()` for local diagnostics.
- Added complete-payload company identity checks at snapshot-page ingestion and delta application.
- Added regression tests for registry metadata, pure extraction, company/item mismatch, pending target resolution, external references, duplicate child IDs, target removal/tombstones, snapshot/delta integration and failed-delta rollback.

**Important boundary:** The reference index currently verifies entity/path, company and same-item identity. It does not yet enforce every cross-field database-trigger invariant (same tool asset, source-document parent linkage, return lifecycle/quantity/unit, or custody-state consistency). Those remain explicit follow-up work; a resolved reference is not a blanket certification of every business invariant.

**Validation status:** No local tests have yet been run for this new index implementation. GitHub Actions remains disabled as previously agreed. The existing 115-test full Replica Engine result predates this new code and must not be presented as verification of it.

**Database and branch safety:**
- Changes are local Replica Engine SQLite schema additions created idempotently at store initialisation.
- No backend migration, PostgreSQL schema, production database or production setting changed.
- All implementation work remains on `fix/gm-sync-event-contracts`; no merge to `main` is intended.

**Next:** Perform a complete source review, then run the focused reference-registry/validation/index tests and the full Replica Engine suite locally. Fix any failures before extending trigger-level cross-field checks.

**Local-store upgrade release gate recorded**

- The new reference tables are created idempotently, but an existing pre-index local database would not have its old projections indexed automatically.
- Before production activation, implement and test either a versioned transactional index rebuild from the active projections or a forced fresh server snapshot before delta sync resumes.
- Production GM replica remains disabled, so this is a documented future release gate rather than a current production incident.

**Repository checkpoint after reference-index implementation**

- Working branch: `fix/gm-sync-event-contracts`.
- Working branch HEAD: `1b72c329f079bc57ac068a9b1f621dbe9f5f27e4`.
- Compared with `main`: **153 commits ahead, 0 behind**.
- `main` remains at `20bf32e90d3cb2b786c04d52433dd1d5780f635d`; no merge or intended main-branch change has been made.
- Local reference-index tests remain unexecuted. The prior full Replica Engine result of 115 passing tests predates this implementation.


## 15 December 2026 — Reference-index local verification passed

**Status:** Focused and complete Replica Engine test suites passed locally after pulling commit `a0f014a` on `fix/gm-sync-event-contracts`.

- Focused tests: **151 passed in 0.33s**.
- Complete Replica Engine suite: **151 passed in 0.32s**.
- Both commands completed with zero failures.
- The test correction confirms that an inventory stock request with no `lines` still contributes its root `id` as a target, while producing no nested line-item targets. Its external `project_location_id` source reference remains present as expected.
- Python emitted `sys.prefix` and `sys.exec_prefix` RuntimeWarnings because the Backend virtual environment is invoked from the sibling Replica Engine directory. These did not affect either test run; cleanup is deferred.

This is the first user-confirmed local full-suite verification of the durable reference-index implementation. It does not remove the pre-index local-store upgrade release gate, and it does not certify the not-yet-implemented cross-field trigger invariants. No production database, backend migration, production setting or `main` branch was changed.

**Next:** Continue the source-backed cross-field invariant review and implementation, then design and test the transactional local-store index rebuild/upgrade path before any production activation.


## 15 December 2026 — Backend trigger invariant review expanded

**Status:** Source-backed invariant matrix documented; no cross-field enforcement code added in this review step.

- Inspected backend PostgreSQL trigger definitions for stock issues, reservations, transfers, transfer receipts, controlled returns, reusable-tool events, custody handovers and missing-tool investigations.
- Added Section 15 to `07_Implementation/GM_Replica_Entity_and_Reference_Inventory_20261215.md`, separating deterministic aggregate/field relationships from history-wide calculations and backend-only actor checks.
- Recorded exact issue/request linkage, reservation identity and fulfilment, transfer dispatch/receipt matching, return-to-original-issue lifecycle and quantity limits, same-tool event linkage, custody handover identity, and missing-investigation snapshot rules.
- Explicitly identified unsafe shortcuts: checking current asset state against historical events, treating scope-withheld targets as contradictions, calculating cumulative quantities from incomplete history, or claiming actor-separation checks without user/membership records in the replica contract.
- The proposed first enforcement slice is deterministic aggregate ownership and cross-record field equality, validated on both source and target changes inside the existing SQLite transaction. Event ordering and pending references must remain intact.

The reference-index implementation remains locally verified at **151/151 tests**. This trigger review changed documentation only. No backend source, PostgreSQL trigger, migration, production database, production setting or `main` branch was changed.

**Next:** Design the incremental validation interface around affected aggregate roots and the current target/link index. Implement only deterministic invariants whose required source payloads are present; keep history-wide and backend-only rules explicitly outside the replica's enforcement boundary until delivery completeness is proven.

## 15 December 2026 — Versioned local reference-index upgrade implemented

**Status:** Code and regression tests committed; local verification pending.

- Added a local SQLite schema version marker using `PRAGMA user_version` (version 1).
- On opening a version-0 local store, the Replica Engine rebuilds the reference target/link indexes from active, non-tombstoned entity projections before the store is usable.
- The rebuild and schema-version update run in one `BEGIN IMMEDIATE` transaction. A failure rolls back both the derived index and the version marker.
- Invalid stored JSON, malformed relationship data, or a missing required target fails the upgrade closed and instructs the client to obtain a fresh complete snapshot before resuming delta sync.
- Newer local schema versions are rejected rather than silently downgraded.
- Added tests for successful migration of an existing local projection and for atomic rollback when a required reference cannot be resolved.

**Safety boundary:** This changes only the local Replica Engine SQLite store. It does not alter the backend PostgreSQL schema, server migrations, production data or production configuration. Production delta sync remains disabled until the new tests pass locally and the deterministic cross-field invariant slice is complete.

**Next:** Run the focused store/reference suites and the full Replica Engine suite locally. If they pass, continue with deterministic parent-ownership and same-asset cross-field checks.

## 15 December 2026 — Local reference-index upgrade verified

**Local verification:** The user pulled commit `5d97b83` and ran both the focused reference/store/payload suite and the full Replica Engine suite. Both completed successfully: **154 passed** in 0.37s and **154 passed** in 0.33s, respectively.

- The version-0 local-store upgrade rebuilds the derived reference indexes from active projections.
- The migration tests cover successful legacy-store rebuild, atomic rollback/fail-closed behaviour for an unresolved required reference, and rejection of a newer unsupported local schema version.
- No production PostgreSQL database, backend migration, or production configuration was changed.

**Next:** Continue source-backed cross-field invariant implementation, prioritising same-asset consistency and source-document line ownership for stock transactions, returns and custody workflows. Keep production delta sync disabled pending completion and verification of the broader invariant set.


## 15 December 2026 — First cross-document invariant slice

- Added `cross_document_validation.py` and wired it into snapshot installation, local-store schema upgrade, and every delta event after reference-index mutation.
- The first enforced workflow is controlled stock returns: original issue movement ownership and lifecycle, return/transaction type linkage, posted-state consistency, return movement parent ownership, and exact movement-to-return-line field matching.
- Pending references explicitly marked pending by the durable index remain pending; they are not misclassified as contradictory records.
- Added focused tests for a valid return, a return line attached to the wrong original issue transaction, movement quantity mismatch, and an incorrectly typed linked transaction.
- Validation remains atomic with the existing SQLite projection, journal and cursor transaction.
- Updated Section 15 of `07_Implementation/GM_Replica_Entity_and_Reference_Inventory_20261215.md` to distinguish implemented return checks from remaining transfer and tool-custody work.

**Safety boundary:** Local Replica Engine code and documentation only. No backend migration, PostgreSQL schema, production data or production configuration changed. Production delta sync remains disabled. These tests have not yet been run on the user's machine.

**Next:** Inspect and implement transfer dispatch/receipt cross-document rules, then tool-asset/custody linkage. Request one coherent local regression run after the next implementation batch.


## 15 December 2026 — Transfer cross-document invariant slice

- Added deterministic validation for transfer dispatch and transfer receipt workflows in `cross_document_validation.py`.
- Dispatch movements must belong to the linked transfer, match its line item/quantity/unit/condition/container state and source location, and be the expected posted issue transaction before the transfer is considered dispatched.
- Receipt lines must belong to the same transfer as their referenced transfer lines. Posted receipt movements must match receipt-line item/quantity/unit/condition/container state and the transfer destination; unrelated movement links are rejected.
- Posted receipts cannot belong to an undispatched transfer. Forward references to transfer-receipt lines remain pending when the durable index marks them pending.
- Delta validation is limited to relevant transfer/receipt/stock-transaction event families; snapshots and local-store upgrades validate the complete available projection.
- Added focused tests for valid dispatch/partial receipt, wrong destination, cross-transfer line ownership and wrong dispatch source location.

**Safety boundary:** Local Replica Engine code, tests and documentation only. No backend migrations, PostgreSQL schema, production data or production configuration changed. Production delta sync remains disabled. The new tests have not yet been run on the user's machine.

**Next:** Implement individually tracked tool-asset and custody-event source linkage, then request one coherent local regression run covering the full Replica Engine suite.


## 15 December 2026 — Tool custody source-link invariant slice

- Added validation for immutable tool event source relationships: issued, returned, handed-over, missing-reported, recovered, confirmed-lost and registered events.
- Issue events must point to a quantity-one movement for the same tool asset/item and match the posted issue header, employee, project, source location and event time.
- Return events must point to a quantity-one movement for the same asset and match the posted return document/transaction, receiving location and return time.
- Handover events must point to a line for the same asset under an acknowledged handover and match its employee pair, project and acknowledgement time.
- Missing/recovery/loss events must match the same asset's investigation lifecycle, project, recorded custodian, event time and employee transition.
- Registration events are checked against immutable registration time and source shape. Historical events are not compared against the asset's current state, and actor-user identity is not inferred because actor IDs are not delivered to the GM replica.
- Wired tool-event validation into snapshot installation, local-store upgrade and relevant delta event families. Added focused tests for valid issue, return and handover events plus incorrect asset and investigation links.

**Safety boundary:** Local Replica Engine code, tests and documentation only. No backend migration, PostgreSQL schema, production data or production configuration changed. Production delta sync remains disabled. New tests have not yet been run on the user's machine.

**Next:** Review the three invariant validators together for edge cases, complete static checks and request one coherent local regression run. Do not enable production delta sync until that run passes and remaining known exclusions are accepted/documented.


**Tool-event review refinement:** The missing-investigation validator also verifies the recorded last-issue line against a posted quantity-one issue movement for the same asset/item when that target is available. Handover lines are checked against the asset's immutable tag. Generated tool events may precede their corresponding posted/acknowledged header delta, so checks defer while the header remains in its legitimate prior state and rerun when that header family changes. This avoids rejecting a valid stream solely because related rows arrived in a different order.

The three new focused test modules currently contain 14 tests in total. They have not yet been executed locally; the next verification request will include them with the complete Replica Engine suite.

## 15 December 2026 — Stock request, reservation and issue cross-document validation

- Added validate_stock_request_issue_documents to the Replica Engine cross-document validator.
- Stock reservations are checked against their owning request line for item, unit, container state, project, positive reserved quantity, available stock condition and approved quantity. A request-line reference that is explicitly pending remains deferred and is rechecked when its target arrives.
- Posted stock issues are checked against their linked posted issue transaction and owning stock request. Each movement must be an issue from the issue header's location and point to a line in that same request, with matching item, unit, quantity bounds, stock condition and container state.
- When an issue movement uses a reservation, the reservation must match the same request line, item, location, unit, stock condition and container state, and the movement quantity cannot exceed the reservation quantity.
- Wired the validator into local-store upgrade, complete snapshot installation and relevant delta events, inside the existing SQLite transaction.
- Added five regression tests covering valid request/reservation/issue relationships, wrong request-line ownership, wrong reservation location, pending references and missing request-line links.
- The backend request and reservation projections were inspected to confirm the delivered fields. History-wide reservation fulfilment, available-stock totals and actor separation remain outside the replica validator because they require complete ledger history or identities not delivered to the GM replica.

**Local verification:** After pulling commit 1482a94, the user ran the focused regression suite (**186 passed in 0.43s**) and the full available Replica Engine suite (**186 passed in 0.39s**). The two SQLCipher-dependent modules remain excluded because sqlcipher3 is not installed in the current local environment.

**Safety boundary:** Replica Engine code, tests and implementation documentation only. No backend migration, PostgreSQL schema, production data or production configuration changed. Production delta sync remains disabled; no merge to main was made.

## 15 December 2026 — Transfer discrepancy and confirmed-loss cross-document validation

- Added deterministic validation for transfer discrepancy and confirmed-loss records against their owning transfer and dispatched transfer lines.
- Discrepancy references must resolve to a line belonging to the same transfer; reported loss quantities cannot exceed the quantity dispatched on that line. Explicitly pending forward references remain deferred and are rechecked when the target arrives.
- Wired the checks into the Replica Engine's existing cross-document validation path so snapshot installation, local-store upgrade and relevant delta changes receive the same protection.
- Added four regression tests covering valid discrepancy/loss relationships, cross-transfer line rejection, loss quantity ceilings and pending-reference resolution.

**Local verification:** After pulling commit 2a743be, the user ran the focused Replica Engine regression suite (**190 passed in 0.43s**) and the full available suite (**190 passed in 0.42s**). The two SQLCipher-dependent modules remain excluded because `sqlcipher3` is not installed in the current local environment.

**Safety boundary:** Replica Engine code, tests and implementation documentation only. No backend migration, PostgreSQL schema, production data or production configuration changed. Production delta sync remains disabled; no merge to `main` was made.


## 15 December 2026 — Transfer receipt/loss cumulative validation and regression checkpoint

- Extended transfer discrepancy validation to recompute cumulative posted receipt plus posted confirmed-loss quantities per dispatched transfer line, matching the backend's serialized posting invariant. A cumulative overrun is rejected; equality with dispatched quantity is allowed.
- When a transfer-line reference is explicitly pending, cumulative validation marks that transfer incomplete and defers the aggregate calculation until the target arrives. The validator continues to reject unknown references and cross-transfer ownership.
- Enforced whole-number loss quantities for inventory items whose stock method is `full_empty_containers`, using the delivered inventory-item stock method rather than guessing from item names or units.
- Added regression coverage for cumulative receipt/loss overrun, exact-dispatch equality, revalidation when a receipt delta arrives, fractional full/empty-container loss and pending transfer-line references.
- Two successive failures in the initial focused run were traced to test-fixture setup: one updated the wrong receipt row, and one keyed a pending nested reference by the target ID instead of the source occurrence's line ID. The fixtures were corrected; no production validator change was needed for those failures.

**Local verification:** After pulling commit `8040b66`, the user ran the focused suite covering transfer cross-document validation, general cross-document validation, reference registry, reference validation, reference index and store tests: **101 passed in 0.31s**. This is a focused six-module run, not a claim that the entire Replica Engine suite or the two SQLCipher-dependent modules were run.

**Safety boundary:** Replica Engine tests, validation and documentation only. No backend migration, PostgreSQL schema, production database, production data or production configuration changed. Production delta sync remains disabled; no merge to `main` was made.

**Next:** Continue source-backed review of remaining warehouse document lifecycle invariants. Inspect backend posting rules, delivery projections and reference visibility before adding checks; preserve pending-reference semantics and avoid history-wide arithmetic without proven completeness/order guarantees.


## 17 December 2026 — Warehouse source-document safe-projection lifecycle audit

- Compared GM delivery allowlists and backend serializers for stock transfers, transfer receipts and transfer discrepancies against their Replica Engine cross-document validators.
- Found that transfer validation required `created_by_user_id` and `dispatched_by_user_id`; receipt validation required creator, receiver and poster user IDs; discrepancy validation required free-text `reason_details` and creator/reviewer/poster/cancellation actor fields. These fields are intentionally absent from the approved GM projections, so correctly filtered records could be rejected locally.
- Removed those unavailable-field dependencies. The validators now rely on delivered employee attribution, coded reason, lifecycle timestamps, transfer/item references, source lines, ledger links and quantity relationships.
- Tightened discrepancy status/timestamp consistency for draft, reviewed, posted and cancelled states. Cancellation remains valid from draft or reviewed; posting requires prior review; review and posting require at least one loss line, matching backend workflow gates.
- Reworked regression fixtures to match the safe transfer, receipt and discrepancy projection shapes and added valid/invalid discrepancy lifecycle matrix coverage.

**Safety boundary:** Replica Engine validators, tests and project documentation only. No backend API, PostgreSQL schema, migration, production data or production configuration changed. Production sync remains disabled. Local tests are pending.


## 17 December 2026 — Transfer validator projection-conformance guard

- Added static AST-based regression checks for the stock-transfer and transfer-discrepancy validators.
- Each validator's literal dictionary fields read through `.get(...)` are checked against the union of approved delivery and nested-line fields for its source-document family.
- This turns the safe-projection lesson from the previous slice into an automated producer/consumer boundary guard: future validator changes cannot silently add a dependency on fields absent from GM deliveries.
- Existing serializer-to-delivery-contract equality checks remain unchanged.

**Local verification (2026-12-17):** Focused projection-contract tests: **22 passed in 0.18s**. Full Replica Engine suite: **704 passed in 2.31s**. `git diff --check origin/fix/replica-discrepancy-safe-projection...HEAD` passed with no output.

**Safety boundary:** Test and implementation documentation only. No production serializer, backend API, database schema, migration, sync policy or production data changed. Production sync remains disabled.


## 17 December 2026 — Cross-document validator projection-conformance coverage

- Expanded the AST-based producer/consumer guard from the two transfer validators to all eight cross-document validators.
- The guard now covers stock returns, stock transfers and discrepancies, tool custody events, stock requests/reservations/issues, goods receipts, stock counts, stock adjustments, container reclassification, and Task project relationships.
- For each validator, literal .get("field") reads are checked against the union of approved header and nested-line fields across the exact entity family it consumes.
- This is a test-only boundary check. It does not alter runtime validation, serializers, delivery policies, backend APIs, schemas or sync behaviour.

**Local verification (2026-12-17):** Focused projection-contract tests: **28 passed in 0.38s**. Full Replica Engine suite: **710 passed in 2.43s**. The requested git diff --check against the PR base completed with no output/errors.

**Safety boundary:** Test and documentation changes only. Production sync remains disabled; no merge to main was made.


## 17 December 2026 — Cross-document validator guard completeness

- Added a static completeness assertion that discovers every top-level function named validate_* in the Replica Engine cross-document validation module.
- The discovered validator set must exactly match the projection-conformance guard mapping. A newly added validator therefore fails the test suite until its approved entity family and allowed projection fields are declared.
- This closes the coverage gap left by checking only the validators already listed in the guard: future validators cannot silently escape the producer/consumer boundary test.

**Local verification (2026-12-17):** Focused projection-contract tests: **29 passed in 0.47s**. Full Replica Engine suite: **711 passed in 2.74s**. The requested git diff --check against the PR #57 base completed with no output/errors.

**Safety boundary:** Test and progress documentation only. No runtime validation, backend serializers, APIs, delivery policies, database schema, migrations, production data or sync behaviour changed. Production sync remains disabled; no merge to main was made.

## 17 December 2026 — Container reclassification lifecycle evidence

- Compared the GM delivery projection with the backend container-reclassification state machine and model constraints.
- Confirmed the replica receives `reviewed_at`, `posted_at`, `cancelled_at` and `posted_transaction_id`, while user actor IDs remain withheld.
- Tightened the local validator to enforce the backend lifecycle evidence matrix: drafts have no review/post/cancel evidence or transaction link; reviewed records require review time and have no later-stage evidence; posted records require review and posting times plus a transaction link; cancelled records require cancellation time, cannot have posting evidence or a transaction link, and may retain review time when cancellation followed review.
- Added focused valid/invalid lifecycle matrix tests, including cancellation from both draft and reviewed states.
- No backend API, PostgreSQL schema, migration, production data or sync policy changed. Production sync remains disabled.

**Local verification (2026-12-17):** Focused container-reclassification lifecycle and existing cross-document validation tests: **175 passed in 0.42s**. Full Replica Engine suite: **731 passed in 2.00s**. `git diff --check origin/test/replica-validator-guard-completeness-v2...HEAD` completed with no output/errors.


## 17 December 2026 — Replica runtime dependency lock platform contract

- Added automated checks that the exact runtime dependency pins in `pyproject.toml` agree with the committed `uv.lock` and its Python compatibility declaration.
- Added explicit hashed-wheel coverage checks for SQLCipher 0.6.5 on CPython 3.11 and 3.14 across Linux x86_64, macOS x86_64 and macOS arm64, matching the six-job CI matrix.
- Added a keyring 25.7.0 universal-wheel and hash check.
- Documented the lock contract and retained the existing CI installation gate (`uv sync --locked`), runtime cipher-version check and encrypted-file integration test for ciphertext-at-rest, wrong-key and reopen/persistence verification.
- No runtime application behaviour, backend API, PostgreSQL schema, migration, production data or sync policy changed. Production sync remains disabled.

**Local verification (2026-12-17):** Focused dependency-lock contract tests: **3 passed in 0.06s**. Full Replica Engine suite: **734 passed in 2.63s**. `git diff --check origin/fix/replica-container-reclassification-lifecycle-evidence...HEAD` completed with no output/errors. Tests were run on the isolated PR branch at commit `6d487e6`. The six-target CI matrix remains the cross-platform installation/runtime verification gate.

## 17 December 2026 — Replica sync process-lock recovery

- Added a subprocess-level regression test for the OS-backed sync lock.
- The test starts one process holding the database sync lock, confirms a second process cannot enter the critical section, terminates the lock owner, and verifies the waiting process acquires the lock and exits cleanly.
- This checks the process-crash boundary that thread-only lock tests cannot establish. No runtime code or sync semantics changed.

**Local verification (2026-12-17):** Focused process-crash recovery test: **1 passed in 0.26s**. Full Replica Engine suite: **736 passed in 3.23s**. The requested `git diff --check` identified only an extra blank line at the end of this progress log; that whitespace issue is corrected in this commit.

**Safety boundary:** Test and documentation changes only. Production sync remains disabled; no merge to main was made.


## 17 December 2026 — Replica store transaction process-crash recovery

- Added a subprocess regression test that opens the local store, begins a real SQLite write transaction, writes an uncommitted row, and signals the parent process while the transaction remains open.
- The parent terminates the child process, reopens the database through the test store adapter, checks SQLite integrity, verifies the uncommitted row was rolled back, and proves a fresh transaction can commit successfully.
- This complements the existing disk-full commit-failure rollback/retry tests and the separate cross-process sync-lock release test. It exercises database transaction recovery rather than only lock ownership.
- Test and documentation changes only. No runtime application behaviour, backend API, PostgreSQL schema, migration, production data or sync policy changed. Production sync remains disabled.

**Local verification:** Pending user-run focused and full Replica Engine tests on this branch.

## 17 December 2026 — Replica store corruption fail-closed regression

- Added a regression test that creates a valid local SQLite store, corrupts the schema page's b-tree header, and confirms SQLite reports the damaged database.
- Verifies store initialisation raises a database error rather than silently accepting the damaged store, and confirms the damaged file bytes remain unchanged after the failed open.
- Test and documentation changes only. No runtime application behaviour, backend API, PostgreSQL schema, migration, production data or sync policy changed. Production sync remains disabled.



**Local verification (2026-12-17):** Focused corruption fail-closed regression: **1 passed in 0.06s**. Full Replica Engine suite: **737 passed in 2.55s**. `git diff --check origin/test/replica-store-process-crash-recovery...HEAD` completed with no output/errors. SQLite's `PRAGMA integrity_check` raised `DatabaseError` directly on this runtime; the regression now accepts either an exception or a corruption diagnostic, then independently verifies that store initialisation fails and the damaged file remains byte-for-byte unchanged.



## 17 December 2026 — SQLCipher encrypted-page corruption fail-closed regression

- Added a real SQLCipher integration regression using an encrypted on-disk replica and its correct 32-byte key.
- Corrupts a byte in the first page's ciphertext, then verifies that opening the database fails with the stable encrypted-database unlock error rather than accepting or reinitialising it.
- Confirms the failed open leaves the damaged encrypted file byte-for-byte unchanged.
- Test and documentation changes only. No runtime application behaviour, backend API, PostgreSQL schema, migration, production data or sync policy changed. Production sync remains disabled.

**Local verification (2026-12-17):** Focused SQLCipher integration tests: **2 passed in 0.15s**. Full Replica Engine suite: **738 passed in 3.08s**. `git diff --check origin/test/replica-store-corruption-fail-closed...HEAD` completed with no output/errors.


## 17 December 2026 — Reject plaintext database downgrade at encrypted open boundary

- Added a SQLCipher integration regression that creates a real ordinary-SQLite database containing a private marker, then attempts to open it through the production encrypted-store entry point with a valid 32-byte key.
- Verifies SQLCipher refuses the plaintext database and the file remains byte-for-byte unchanged.
- This guards against silent plaintext acceptance or automatic in-place conversion. Any legacy migration must be a separate explicit, reviewed recovery workflow.
- Test and documentation changes only. No runtime application behaviour, backend API, PostgreSQL schema, migration, production data or sync policy changed. Production sync remains disabled.

**Local verification:** Pending user-run focused SQLCipher integration and full Replica Engine tests.

**Local verification (2026-12-17):** Focused SQLCipher integration tests: **3 passed in 0.15s**. Full Replica Engine suite: **739 passed in 3.26s**. `git diff --check origin/test/replica-sqlcipher-corruption-fail-closed...HEAD` completed with no output/errors.

## 17 December 2026 — SQLCipher encrypted backup creation primitive

- Added `create_encrypted_backup()` for an already-open encrypted on-disk replica. It uses the SQLCipher connection's online-backup API rather than copying live database/WAL files.
- Builds the backup in a mode-0600 temporary file in the destination directory, checks the resulting database with SQLCipher's integrity check, fsyncs the file, and atomically publishes it without overwriting an existing destination.
- Rejects plaintext/in-memory test stores, invalid key lengths, the live database path, and pre-existing destinations. Failed publication cleans up its temporary/incomplete artifact.
- The caller supplies the backup key; production integration must retrieve it from the approved OS credential store. This slice does not yet implement backup catalog/version metadata, restore tooling, or end-to-end recovery.
- Runtime API addition only within the Replica Engine. No backend API, PostgreSQL schema, migration, production data or sync policy changed. Production sync remains disabled.
**Local verification (2026-12-17):** Focused encrypted-backup integration tests: **4 passed in 0.16s**. Full Replica Engine suite: **743 passed in 3.13s**. `git diff --check origin/test/replica-plaintext-downgrade-fail-closed...HEAD` completed with no output/errors.


## 17 December 2026 — Verified encrypted backup staging restore

- Added `restore_encrypted_backup_to_staging()`, a non-activating recovery primitive that restores an encrypted backup into a new isolated file. It never replaces or opens the live device replica and does not alter OS key storage.
- Opens the source read-only with SQLCipher; checks the supported local schema version, required tables, SQLCipher integrity, foreign-key integrity, and applied/acknowledged cursor ordering.
- Uses SQLCipher's online-backup API to create the staging copy in a mode-0600 temporary file. Reopens the staged copy through the production `ReplicaStore.open_encrypted()` boundary before atomically publishing it without overwriting an existing destination.
- Added integration coverage for successful encrypted restore and payload preservation, wrong-key rejection, plaintext-source rejection, existing-destination preservation, and inconsistent cursor rejection.
- Server-cursor reconciliation remains mandatory before a staged restore can be activated. This slice does not implement live-file replacement, backup catalog/version metadata, or recovery-key policy. Production sync remains disabled.

**Local verification (2026-12-17):** Focused restore integration tests: **6 passed in 0.12s**. Full Replica Engine suite: **749 passed in 2.71s**. The requested `git diff --check origin/feat/replica-encrypted-backup-create...HEAD` completed with no output/errors.


## 17 December 2026 — Encrypted replica backup catalog metadata

- Added a versioned `replica_backup_catalog` table inside each encrypted backup rather than a detached plaintext sidecar.
- Catalog records include a canonical backup UUID, UTC creation timestamp, backup format version, local replica schema version, and the captured company/device/snapshot identity and revision-cursor metadata.
- Backup creation refreshes the catalog in the copied database, including when the source is itself a previously restored/catalogued backup. The live source replica is not modified.
- Restore now requires exactly one catalog record and validates its format version, canonical UUID, timezone-aware timestamp, local schema version, and exact agreement with the embedded replica metadata before staging.
- Added integration assertions for catalog identity, timestamp, schema version and encrypted-at-rest placement. Existing restore tests exercise catalog validation against a populated replica metadata record.
- This is metadata only. It does not implement retention/pruning, live activation, key recovery, or a complete recovery workflow. Production sync remains disabled.

**Local verification (2026-12-17):** Focused backup/restore integration tests: **10 passed in 0.31s**. Full Replica Engine suite: **749 passed in 3.24s**. `git diff --check origin/feat/replica-encrypted-backup-restore-staging...HEAD` completed with no output/errors.


## 17 December 2026 — Enforce canonical backup catalog metadata

- Tightened staged-restore validation so catalog timestamps must be canonical ISO-8601 values with an explicit zero UTC offset, matching the `created_at_utc` contract.
- Added fail-closed integration cases for malformed backup UUIDs, non-UTC timestamps, mismatched local schema versions, and catalog/replica identity disagreement. The catalog table's SQL CHECK constraint independently restricts its format version.
- Each tampering case verifies that restore publishes no destination and leaves no temporary restore artifact.
- No live replica activation, key handling, server cursor, backend API, PostgreSQL schema, migration, or production sync behaviour changed. Production sync remains disabled.

**Local verification:** Pending user-run focused catalog/restore tests, full Replica Engine suite, and `git diff --check`.

**Local verification (2026-12-17):** Focused catalog/restore tests: **10 passed in 0.19s**. Full Replica Engine suite: **753 passed in 2.78s**. The requested `git diff --check origin/feat/replica-encrypted-backup-catalog...HEAD` completed without reported errors.

## 17 December 2026 — Reject foreign-key-invalid encrypted backups

- Added a `PRAGMA foreign_key_check` gate to encrypted backup creation after the copied database and encrypted catalog have been built and the integrity check has passed.
- Backup publication now fails closed when the copied image contains dangling foreign-key references, matching the existing staged-restore validation boundary.
- Added a SQLCipher integration regression that deliberately inserts an orphan snapshot-page row with connection-level foreign-key enforcement disabled, then verifies backup creation rejects it, publishes no destination, removes its temporary artifact, and leaves the source row untouched.
- Updated the Replica Engine README to document foreign-key verification during backup creation.
- No backend API, PostgreSQL schema, migration, production data, sync policy or live replica activation changed. Production sync remains disabled.

**Local verification (2026-12-17):** Focused backup/restore integration tests: **15 passed in 0.31s**. Full Replica Engine suite: **754 passed in 3.18s**. The requested `git diff --check origin/fix/replica-backup-catalog-validation...HEAD` completed without reported errors.

## 17 December 2026 — Verify encrypted backup capture of committed WAL content

- Strengthened the encrypted-backup integration test to assert that committed replica data is still present in a non-empty SQLCipher WAL sidecar immediately before backup creation.
- The existing post-backup reopen and payload checks then verify that the SQLCipher online-backup API captures that committed WAL content in the standalone encrypted backup without requiring a prior source checkpoint.
- Test and documentation changes only. No runtime backup, store, backend API, PostgreSQL schema, migration, production data or sync policy changed. Production sync remains disabled.

**Local verification (2026-12-17):** Focused backup/restore integration tests: **15 passed in 0.31s**. Full Replica Engine suite: **754 passed in 3.31s**. The requested `git diff --check origin/fix/replica-backup-foreign-key-validation...HEAD` completed without reported errors.

## 17 December 2026 — Verify backup source immutability and safe destination handling

- Extended the WAL-backed backup integration test to verify catalog creation remains confined to the copied backup and that the open source replica retains its committed entity payload.
- Added backup- and restore-destination symlink regressions: both operations must reject an existing symlink without following it, modifying its target, or leaving a temporary artifact.
- Test-only coverage. No runtime behaviour, backend API, PostgreSQL schema, migration, production data or sync policy changed. Production sync remains disabled.

**Local verification:** Pending consolidated user-run backup/restore tests, full Replica Engine suite, and `git diff --check`.

## 17 December 2026 — Verify backup and restore failure cleanup

- Added a closed-source-store backup regression to confirm an unusable source connection fails closed without publishing a destination or leaving a temporary backup file.
- Added a ciphertext-corruption restore regression that alters encrypted backup bytes and verifies SQLCipher rejects the damaged source before any staging artifact is published.
- Test-only coverage. No runtime behaviour, backend API, PostgreSQL schema, migration, production data or sync policy changed. Production sync remains disabled.

**Consolidated stacked-branch verification (2026-12-17):** `tests/test_backup.py tests/test_restore.py`: **19 passed in 0.35s**. Full Replica Engine suite: **758 passed in 3.34s**. `git diff --check origin/fix/replica-backup-foreign-key-validation...HEAD` completed without reported errors. These results were run on the descendant branch containing this PR and the subsequent failure-cleanup PR.

## 17 December 2026 — Verify atomic backup and restore publication races

- Added backup and staged-restore race regressions that simulate a competing process creating the destination immediately before the atomic hard-link publication.
- Both operations must preserve the competing file byte-for-byte, fail with the existing-destination error, and remove their own temporary artifacts.
- Test-only coverage. No runtime behaviour, backend API, PostgreSQL schema, migration, production data or sync policy changed. Production sync remains disabled.

**Local verification:** Pending consolidated user-run backup/restore tests, full Replica Engine suite, and `git diff --check`.

## 17 December 2026 — Verify publication rollback after directory fsync failure

- Added backup and staged-restore fault-injection tests that allow the temporary file fsync to succeed, then fail the containing-directory fsync after atomic publication.
- Both operations must remove the newly published destination and leave no temporary artifact when durable publication cannot be confirmed.
- Test-only coverage. No runtime behaviour, backend API, PostgreSQL schema, migration, production data or sync policy changed. Production sync remains disabled.



**Consolidated stacked-branch verification (2026-12-17):** `tests/test_backup.py tests/test_restore.py`: **23 passed in 0.32s**. Full Replica Engine suite: **762 passed in 2.80s**. The requested `git diff --check origin/fix/replica-backup-foreign-key-validation...HEAD` completed without reported errors. These results were run on the descendant test worktree at the PR #75 head, containing the WAL-capture, failure-cleanup, publication-race and directory-fsync-failure test slices.


## 17 December 2026 — Persist backup and restore publication rollback

- Centralised cleanup of a destination that was atomically published but could not be confirmed durable.
- After removing the unconfirmed backup or staged-restore destination, the cleanup path now opens and fsyncs the containing directory again, best-effort, so the rollback itself is persisted when the filesystem accepts the follow-up sync.
- Extended both directory-fsync fault-injection tests to verify the rollback directory sync is attempted after the initial publication sync fails.
- Updated the Replica Engine README to document the rollback durability behaviour and its best-effort boundary.
- Runtime and test changes are limited to backup/restore publication cleanup. No backend API, PostgreSQL schema, migration, production data, live-replica activation, key policy or sync policy changed. Production sync remains disabled.

**Local verification (2026-12-17):** Focused backup/restore integration tests: **23 passed in 0.42s**. Full Replica Engine suite: **762 passed in 3.29s**. The pasted terminal output does not show the completion/result of `git diff --check`, so that check is not recorded as verified.


## 17 December 2026 — Verify best-effort rollback when directory fsync remains unavailable

- Added backup and staged-restore fault-injection tests where the publication directory fsync fails and the follow-up rollback directory fsync also fails.
- Both tests verify the unconfirmed destination is still removed, temporary artifacts are cleaned, and the original publication failure remains the reported error rather than being masked by the best-effort rollback sync failure.
- Updated the Replica Engine README to state this failure boundary explicitly.
- Test and documentation changes only. No backend API, PostgreSQL schema, migration, production data, live-replica activation, key policy or sync policy changed. Production sync remains disabled.

**Local verification:** Focused backup/restore tests: **29 passed in 0.49s**. Full Replica Engine suite: **768 passed in 3.37s**. `git diff --check` was included in the command sequence, but its completion/result was not visible and is not claimed as verified.

**Consolidated stacked-branch verification (2026-12-17):** Focused backup/restore integration tests: **29 passed in 0.49s**. Full Replica Engine suite: **768 passed in 3.37s**. The pasted terminal output does not show the completion/result of `git diff --check`, so that check is not recorded as verified. These results were run on the PR #80 test worktree, containing the preceding rollback durability, rollback fsync/unlink failure, and temporary cleanup failure coverage.



**Consolidated stacked-branch verification (2026-12-17):** Focused backup/restore integration tests: **25 passed in 0.42s**. Full Replica Engine suite: **764 passed in 3.41s**. The pasted terminal output does not show the completion/result of `git diff --check`, so that check is not recorded as verified. These results were run on the PR #77 test worktree, containing the durable rollback implementation and the double-failure backup/restore regressions.


## 17 December 2026 — Exercise backup and restore rollback unlink failures

- Added backup and staged-restore fault-injection tests where publication directory fsync fails and removal of the unconfirmed published destination also fails.
- The regressions verify that the original publication error remains visible and explicitly demonstrate the cleanup boundary: an unlink failure can leave the unconfirmed destination in place.
- Updated the Replica Engine README to distinguish best-effort cleanup from a guaranteed rollback when the filesystem refuses the unlink operation.
- Test and documentation changes only. No runtime application behaviour, backend API, PostgreSQL schema, migration, production data, live-replica activation, key policy or sync policy changed. Production sync remains disabled.

**Local verification (2026-12-17):** Focused backup/restore integration tests: **30 passed in 0.51s**. Full Replica Engine suite: **769 passed in 3.47s**. The requested `git diff --check origin/fix/replica-backup-temp-cleanup-failure...HEAD` completed with no output/errors.


**Consolidated stacked-branch verification (2026-12-17):** Focused backup/restore integration tests: **27 passed in 0.46s**. Full Replica Engine suite: **766 passed in 3.31s**. The pasted terminal output does not show the completion/result of `git diff --check`, so that check is not recorded as verified. These results were run on the PR #78 test worktree, containing the durable rollback implementation, the double-failure fsync regressions, and the rollback-unlink failure regressions.


## 17 December 2026 — Preserve backup and restore errors when temporary cleanup fails

- Hardened backup and staged-restore finalizers so an operating-system error while unlinking a temporary artifact does not mask the primary publication or verification failure.
- Restore still attempts SQLite sidecar cleanup after a temporary database unlink failure.
- Added encrypted-backup and staged-restore fault-injection regressions. They verify the original operation error remains visible, no final destination is published, and any undeletable temporary artifact retains restrictive mode 0600.
- Updated the Replica Engine README to document that temporary cleanup is best-effort and a mode-0600 temporary artifact may require operator cleanup if the filesystem refuses unlink.
- Runtime and test changes are limited to backup/restore failure cleanup. No backend API, PostgreSQL schema, migration, production data, live-replica activation, key policy or sync policy changed. Production sync remains disabled.

**Local verification:** Focused backup/restore tests: **29 passed in 0.49s**. Full Replica Engine suite: **768 passed in 3.37s**. `git diff --check` was included in the command sequence, but its completion/result was not visible and is not claimed as verified.

**Consolidated stacked-branch verification (2026-12-17):** These results were run on the PR #80 test worktree, containing the preceding rollback durability, rollback fsync/unlink failure, and temporary cleanup failure coverage.


## 17 December 2026 — Preserve restore failures when SQLite sidecar cleanup fails

- Made SQLite WAL/SHM/journal sidecar removal best-effort on operating-system unlink errors, so cleanup cannot replace the primary restore or publication failure.
- Added an integration fault-injection regression combining publication failure, temporary database unlink failure, and WAL sidecar unlink failure. It verifies the original restore error remains visible, the final destination is not published, and undeletable temporary database/sidecar artifacts remain observable with restrictive database-file permissions.
- Updated the Replica Engine README to document the sidecar cleanup boundary and possible operator cleanup.
- Restore cleanup/test/documentation only. No backend API, PostgreSQL schema, migration, production data, live-replica activation, key policy or sync policy changed. Production sync remains disabled.

**Local verification (2026-12-17):** Focused backup/restore integration tests: **30 passed in 0.51s**. Full Replica Engine suite: **769 passed in 3.47s**. The requested git diff check completed with no output/errors.


## 17 December 2026 — Preserve credential and replica-open errors during lock cleanup

- Hardened the OS-key coordination and device-opening lock context managers so an OSError raised by the protected credential/database operation is not misclassified as a lock-acquisition failure.
- Made lock release and descriptor close best-effort during finalization, preventing cleanup failures from replacing the primary operation result. The descriptor close remains the operating-system fallback for releasing the advisory lock.
- Added fault-injection regressions for lock-unlock failure during credential and device-open errors, plus direct propagation of protected-operation OSError values.
- Updated the Replica Engine README to document the lock cleanup boundary.
- Runtime, test and documentation changes only. No backend API, PostgreSQL schema, migration, production data, live-replica activation, key policy or sync policy changed. Production sync remains disabled.

**Local verification (2026-12-17):** Focused key-store/device tests: **31 passed in 0.24s**. Full Replica Engine suite: **773 passed in 3.49s**. The requested `git diff --check origin/fix/replica-restore-sidecar-cleanup-failure...HEAD` completed with no output/errors.


## 17 December 2026 — Preserve primary errors when lock descriptor close reports failure

- Added fault-injection regressions for descriptor-close errors in both OS-key coordination and device-opening lock contexts.
- The tests perform the real descriptor close and then simulate an `OSError` report, verifying that cleanup remains best-effort and does not replace the primary credential-store or missing-key error.
- Corrected the device-opening lock cleanup comment.
- Test and comment changes only. No runtime behaviour, backend API, PostgreSQL schema, migration, production data, live-replica activation, key policy or sync policy changed. Production sync remains disabled.

**Local verification (2026-12-17):** Focused key-store/device tests: **33 passed in 0.16s**. Full Replica Engine suite and `git diff --check` remain pending.


## 17 December 2026 — Sanitize replica key lock directory preparation failures

- Hardened OS-key lock setup so an operating-system error while creating the lock file's parent directory is translated into a stable, sanitized `OSKeyStoreError`, rather than leaking a raw filesystem diagnostic.
- Added a regression that injects a parent-directory creation failure, verifies the public error remains sanitized, and confirms no lock directory was created.
- Updated the Replica Engine README to document the lock-directory preparation boundary.
- Runtime, test and documentation changes only. No backend API, PostgreSQL schema, migration, production data, live-replica activation, key policy or sync policy changed. Production sync remains disabled.
- Validation pending user-run focused key-store tests, full Replica Engine suite, and `git diff --check`.


**Consolidated stacked-branch verification (2026-12-17, PR #84 head; includes PR #83):** Focused key-store/device tests: **34 passed in 0.17s**. Full Replica Engine suite: **776 passed in 3.55s**. Both `git diff --check` checks completed with no output/errors: cumulative PR #83 range `origin/fix/replica-lock-release-error-preservation...HEAD`, and incremental PR #84 range `origin/test/replica-lock-close-failure-preservation...HEAD`. These results validate both stacked changes together.


## 17 December 2026 — Reject hard-linked replica coordination lock files

- Hardened both OS-key coordination and device-opening lock setup to inspect the opened descriptor's link count before changing its permissions or acquiring the advisory lock.
- Lock files must be regular files with exactly one hard link. This rejects a pre-planted hard link before `fchmod(0600)` can change the permissions of an unrelated file sharing the same inode.
- Added regressions for both lock paths. Each creates a hard link to a separate target file and verifies the lock is rejected, the target contents and permissions remain unchanged, and device key access/provisioning does not begin.
- Updated the Replica Engine README to document the hard-link boundary.
- Runtime, test and documentation changes only. No backend API, PostgreSQL schema, migration, production data, live-replica activation, key policy or sync policy changed. Production sync remains disabled.
- **Local verification (2026-12-17):** Focused key-store/device tests: **36 passed in 0.45s**. Full Replica Engine suite: **778 passed in 3.96s**. `git diff --check origin/fix/replica-key-lock-directory-errors...HEAD` completed with no output/errors.


## 17 December 2026 — Verify replica lock acquisition failure boundaries

- Added fault-injection regressions for both OS-key coordination and device-opening locks when descriptor inspection (fstat), permission hardening (fchmod), or advisory-lock acquisition (flock) raises an operating-system error.
- Added a device database-parent preparation failure regression. The tests verify stable sanitized errors and prove that credential access, key provisioning, and database creation do not begin.
- Test-only changes. No production runtime, backend API, PostgreSQL schema, migration, production data, live-replica activation, key policy or sync policy changed. Production sync remains disabled.
- Initial validation exposed test-harness interference: monkeypatching the shared `os.fstat` function affected unrelated descriptors used by pytest and filesystem helpers. The fault injection is now scoped to the exact lock descriptor by recording the descriptor returned for the lock path; production lock handling was already translating the intended `fstat` error correctly.
**Local verification (2026-12-17):** Focused key-store/device tests: **43 passed in 0.22s**. Full Replica Engine suite: **785 passed in 2.92s**. Incremental `git diff --check origin/fix/replica-lock-hardlink-rejection...HEAD` completed with no output/errors.


## 17 December 2026 — Verify concurrent first-run replica opening across processes

- Added a spawned-process regression that starts two independent first-run desktop opens together against the same new database.
- Uses process-shared fake credential storage to verify the opening lock serializes first-run detection and key provisioning: exactly one process creates the key, the other loads it, and both successfully open the same encrypted database.
- Test and documentation changes only. No production runtime, backend API, PostgreSQL schema, migration, production data, live-replica activation, key policy or sync policy changed. Production sync remains disabled.
- Validation completed; exact local results are recorded below.

**Local verification (2026-12-17):** Focused key-store/device tests: **44 passed in 0.96s**. Full Replica Engine suite: **786 passed in 3.87s**. Incremental `git diff --check origin/test/replica-lock-acquisition-failure-boundaries...HEAD` completed with no output/errors. The results validate the cross-process first-open regression together with the stacked lock-acquisition coverage.


## 17 December 2026 — Verify replica opening lock recovery after process termination

- Added a spawned-process regression that holds the device-opening advisory lock in a child process, terminates the lock owner, and verifies a subsequent first-run replica open acquires the lock and provisions its key successfully.
- This exercises the operating-system guarantee that process termination closes the lock descriptor and releases its advisory lock, preventing an abandoned opening lock from permanently blocking desktop startup.
- Test and documentation changes only. No production runtime, backend API, PostgreSQL schema, migration, production data, live-replica activation, key policy or sync policy changed. Production sync remains disabled.
**Local verification (2026-12-17):** Focused key-store/device tests: **46 passed in 1.79s**. Full Replica Engine suite: **788 passed in 6.25s**. Incremental `git diff --check origin/test/replica-open-lock-process-crash-recovery...HEAD` completed with no output/errors.


## 17 December 2026 — Verify OS-key lock recovery after process termination

- Added a spawned-process regression that holds the OS-key coordination lock, terminates the lock-owning process, and verifies a waiting process can acquire the same lock.
- After the recovery check, verifies a normal OS-key credential provisioning operation succeeds using that lock path.
- Test and documentation changes only. No production runtime, backend API, PostgreSQL schema, migration, production data, live-replica activation, key policy or sync policy changed. Production sync remains disabled.
**Local verification (2026-12-17):** Focused key-store/device tests: **46 passed in 1.79s**. Full Replica Engine suite: **788 passed in 6.25s**. Incremental `git diff --check origin/test/replica-open-lock-process-crash-recovery...HEAD` completed with no output/errors.


## 17 December 2026 — Verify device-credential vault failure recovery

- Added regressions for credential rotation write failures and uncertain read-back after a successful write. The latter verifies an exact-proposal retry safely completes the rotation.
- Added deletion regressions for backend errors and uncertain read-back after deletion. They verify sanitized errors, preservation when deletion fails, and safe idempotent retry when deletion already reached the keyring.
- Test and documentation changes only. No production runtime, backend API, PostgreSQL schema, migration, production data, live-replica activation, credential policy or sync policy changed. Production sync remains disabled.
**Local verification (2026-12-17):** Focused credential/key-store/device tests: **67 passed in 1.64s**. Full Replica Engine suite: **792 passed in 4.31s**. Incremental `git diff --check origin/test/replica-key-lock-process-crash-recovery...HEAD` completed with no output/errors.


## 17 December 2026 — Verify device-credential lock recovery after process termination

- Added a spawned-process regression that terminates a process while it owns the device-credential vault's advisory lock.
- Verifies a waiting process acquires the released lock and that the credential vault can subsequently store and load a credential using the same lock path.
- Test and documentation changes only. No production runtime, backend API, PostgreSQL schema, migration, production data, live-replica activation, credential policy or sync policy changed. Production sync remains disabled.
**Local verification (2026-12-17):** Focused credential/key-store/device tests: **68 passed in 2.21s**. Full Replica Engine suite: **793 passed in 4.78s**. Incremental `git diff --check origin/test/device-credential-vault-failure-recovery...HEAD` completed with no output/errors.


## 17 December 2026 — Verify device-credential read validation boundaries

- Added a keyring read-failure regression proving that backend diagnostics are sanitised by the public credential-vault error.
- Added a malformed-at-rest credential regression proving that invalid stored values are rejected without exposing the value or deleting/replacing it.
- Added exact minimum- and maximum-length boundary regressions for 32- and 128-character credentials.
- Test and documentation changes only. No production runtime, backend API, PostgreSQL schema, migration, production data, live-replica activation, credential policy or sync policy changed. Production sync remains disabled.
**Local verification (2026-12-17):** Focused transport and credential/key-store/device tests: **120 passed in 2.47s**. Full Replica Engine suite: **809 passed in 4.77s**. Cumulative `git diff --check origin/test/device-credential-lock-process-recovery...HEAD` completed with no output/errors.


## 17 December 2026 — Preserve transport results when HTTP response cleanup fails

- Added one best-effort response-close helper and applied it to both successful HTTP responses and HTTP error streams.
- A close failure can no longer replace a valid parsed response or mask the sanitised HTTP status with a raw cleanup exception.
- Added regressions for close failures on both the success and HTTP-error paths, including checks that response bodies and private cleanup diagnostics are not exposed.
- Runtime, test and documentation changes only. No backend API, PostgreSQL schema, migration, production data, live-replica activation, credential policy or sync policy changed. Production sync remains disabled.
**Local verification (2026-12-17):** Focused transport and credential/key-store/device tests: **120 passed in 2.47s**. Full Replica Engine suite: **809 passed in 4.77s**. Cumulative `git diff --check origin/test/device-credential-lock-process-recovery...HEAD` completed with no output/errors.


## 17 December 2026 — Sanitize HTTP protocol-level transport failures

- Extended the transport's connectivity-error boundary to include standard-library HTTP protocol exceptions such as remote disconnects and incomplete response reads.
- Added regressions proving these failures are translated to the stable sanitised transport error without exposing connection diagnostics or partial response content.
- Runtime, test and documentation changes only. No backend API, PostgreSQL schema, migration, production data, live-replica activation, credential policy or sync policy changed. Production sync remains disabled.
**Local verification (2026-12-17):** Focused transport and credential/key-store/device tests: **120 passed in 2.47s**. Full Replica Engine suite: **809 passed in 4.77s**. Cumulative `git diff --check origin/test/device-credential-lock-process-recovery...HEAD` completed with no output/errors.


## 17 December 2026 — Validate the device revocation response timestamp

- Tightened the revocation response contract: local credential deletion now requires a non-empty, parseable, timezone-aware ISO-8601 `revoked_at` value in addition to matching device and company identities.
- Added regressions for missing, empty, malformed, timezone-naive, and non-string timestamps. Every invalid response must leave the local credential untouched.
- Runtime, test and documentation changes only. No backend API, PostgreSQL schema, migration, production data, live-replica activation, credential policy or sync policy changed. Production sync remains disabled.
**Local verification (2026-12-17):** Focused transport and credential/key-store/device tests: **120 passed in 2.47s**. Full Replica Engine suite: **809 passed in 4.77s**. Cumulative `git diff --check origin/test/device-credential-lock-process-recovery...HEAD` completed with no output/errors.


## 17 December 2026 — Exercise the real credential vault through the transport lifecycle

- Added integration coverage using the actual `DeviceCredentialStore` with a native-backend test double, rather than a transport-only mock.
- Exercised bearer-only registration, persisted credential loading, server-first rotation and local vault replacement, followed by server-confirmed revocation and local deletion.
- Added an end-to-end registration retry where the first keyring write succeeds but read-back fails. The exact registration request is retried, the existing credential is recognised without a second write, and the transport is constructed successfully.
- Test and documentation changes only. No production runtime, backend API, PostgreSQL schema, migration, production data, live-replica activation, credential policy or sync policy changed. Production sync remains disabled.
**Local verification (2026-12-17):** Focused transport and credential/key-store/device tests: **120 passed in 2.47s**. Full Replica Engine suite: **809 passed in 4.77s**. Cumulative `git diff --check origin/test/device-credential-lock-process-recovery...HEAD` completed with no output/errors.


## 17 December 2026 — Consolidated credential and transport regression batch

- Fixed one test collection issue in the HTTP protocol-failure cases: the test module now imports the standard-library `http` package used by its parametrized exceptions.
- **Local verification (2026-12-17):** Focused transport and credential/key-store/device tests: **120 passed in 2.47s**. Full Replica Engine suite: **809 passed in 4.77s**. Cumulative `git diff --check origin/test/device-credential-lock-process-recovery...HEAD` completed with no output/errors.
- This validation covers the stacked read-validation, response-cleanup, protocol-error, revocation-response, credential-vault lifecycle, and test-import changes through PR #96. All PRs remain draft and unmerged.


## 17 December 2026 — Validate HTTP response framing before JSON parsing

- Added defensive validation for HTTP status metadata, rejecting booleans, non-integers, and values outside the standard 100–599 range before reading the response body.
- Added response-body type validation so malformed injected/custom response streams fail with a stable sanitised transport error instead of leaking incidental Python exceptions.
- Added regressions for five invalid status values and three invalid body types, including verification that malformed-status responses are closed without being read.
- Runtime, test and documentation changes only. No backend API, PostgreSQL schema, migration, production data, live-replica activation, credential policy or sync policy changed. Production sync remains disabled.
- **Local verification (2026-12-17):** Focused transport and credential/key-store/device tests: **128 passed in 2.52s**. Full Replica Engine suite: **817 passed in 4.80s**. Cumulative `git diff --check origin/test/device-credential-lock-process-recovery...HEAD` completed with no output/errors.


## 17 December 2026 — Consolidated response-framing verification

- **Local verification (2026-12-17):** Focused transport and credential/key-store/device tests: **128 passed in 2.52s**. Full Replica Engine suite: **817 passed in 4.80s**. Cumulative `git diff --check origin/test/device-credential-lock-process-recovery...HEAD` completed with no output/errors.
- Confirms the stacked credential lifecycle, transport cleanup, revocation validation, and HTTP response-framing changes through PR #97. All stacked pull requests remain draft and unmerged.


## 17 December 2026 — Reject ambiguous and pathological JSON responses

- JSON response parsing now rejects duplicate object keys at every nesting level instead of silently accepting the final duplicate value.
- JSON structural nesting is checked before parsing with a string- and escape-aware scan; documents deeper than the explicit 64-level limit are rejected, including deeply nested arrays that Python's decoder may otherwise parse successfully.
- Duplicate-key, excessive-nesting, and parser-recursion failures are translated into the same sanitised invalid-JSON transport error as other malformed response documents.
- Added regressions for duplicate top-level keys, duplicate nested keys, and pathological nesting, including response-closure assertions.
- Runtime, test and documentation changes only. No backend API, PostgreSQL schema, migration, production data, live-replica activation, credential policy or sync policy changed. Production sync remains disabled.
- **Local verification (2026-12-17):** Focused transport and credential/key-store/device tests: **131 passed in 2.31s**. Full Replica Engine suite: **820 passed in 4.84s**. Cumulative `git diff --check origin/test/device-credential-lock-process-recovery...HEAD` completed with no output/errors.



## 17 December 2026 — Harden replica transport base URL validation

- Tightened base URL validation before constructing any HTTP request: rejects non-string/blank values, whitespace and control characters, backslashes, query/fragment delimiters (including empty ones), malformed authorities, user-info, empty/invalid/out-of-range ports, and non-HTTP(S) schemes.
- Retains HTTP only for explicit loopback development hosts, including IPv6 loopback; HTTPS remains mandatory for all other hosts.
- Added constructor regressions for malformed and ambiguous URL forms, port boundaries, user-info, missing hosts, and IPv4/IPv6 loopback handling.
- Added JSON parser boundary regressions proving 64 total structural levels are accepted, the 65th is rejected, and bracket/brace characters plus escaped quotes inside JSON strings do not affect nesting accounting.
- Runtime, tests and documentation only. No backend API, PostgreSQL schema, migration, production data, live-replica activation, credential policy or sync policy changed. Production sync remains disabled.
- **Local verification:** Pending the next consolidated local test batch.

## 17 December 2026 — Verify strict replica transport validation

- **Local verification (2026-12-17):** Focused transport and credential/key-store/device tests: **148 passed in 2.51s**. Full Replica Engine suite: **837 passed in 4.88s**. Cumulative `git diff --check origin/test/device-credential-lock-process-recovery...HEAD` completed with no output/errors.
- Confirms strict JSON duplicate-key rejection, the 64-level structural nesting boundary and string-escape handling, plus malformed URL authority/port rejection and explicit IPv4/IPv6 loopback HTTP support.
- All stacked changes remain draft and unmerged. Production sync remains disabled.

## 17 December 2026 — Reject invalid OS keyring backend priorities

- Tightened the approved native-backend check so the selected keyring must report a finite numeric priority of at least 1. Boolean, non-numeric, non-finite, zero, and negative priorities fail closed.
- Added parameterized regressions for NaN, positive/negative infinity, booleans, missing/non-numeric values, and below-minimum priorities.
- Updated the Replica Engine README. No backend API, PostgreSQL schema, migration, production data, live-replica activation, key policy or sync policy changed. Production sync remains disabled.
- **Local verification:** Pending focused and full Replica Engine test runs.

**Local verification (2026-12-17):** Focused key-store, credential and device tests: **79 passed in 2.24s**. Full Replica Engine suite: **844 passed in 4.93s**. Cumulative `git diff --check origin/test/device-credential-lock-process-recovery...HEAD` completed with no output/errors. This verifies the finite-priority validation together with all stacked credential and transport changes through PR #99. All stacked pull requests remain draft and unmerged.

## 17 December 2026 — Reject overflowing replica transport timeout values

- Hardened constructor validation so extremely large integer timeout values are rejected as a normal configuration error instead of leaking `OverflowError` during finite-number validation or float conversion.
- Normalizes accepted integer and floating-point timeout values once, then stores the validated finite positive float used by the HTTP opener.
- Added a regression using an integer too large to convert to a finite float. Existing NaN, infinity, boolean and non-positive timeout coverage remains in place.
- Runtime and test changes only. No backend API, PostgreSQL schema, migration, production data, live-replica activation, credential policy or sync policy changed. Production sync remains disabled.
- Validation pending the next consolidated Replica Engine test batch.


## 17 December 2026 — Harden replica sync coordination lock

- Hardened the per-replica sync lock against symlink, non-regular-file and hard-link attacks. The lock file is checked as a single-link regular file before its permissions are changed.
- Added non-blocking lock-file open flags where supported, sanitised acquisition failures, and best-effort unlock/close cleanup so filesystem cleanup errors cannot replace the primary sync result.
- Added regressions for symlink, FIFO/special-file and hard-link rejection, unchanged permissions on a hard-linked target, sanitised failures at descriptor inspection/permission/lock acquisition, and cleanup failures while preserving the original sync exception.
- Tightened sync batch configuration so both delta page size and maximum batches reject booleans, floats, strings and out-of-range values before any network or store operation; added boundary regressions.
- Bounded configurable HTTP response sizes to the platform-safe read-size range, preventing an oversized integer from overflowing the `read(max_bytes + 1)` call. Added regressions for the rejected `sys.maxsize`/huge-integer values and the accepted upper boundary.
- Runtime, test and documentation changes only. No backend API, PostgreSQL schema, migration, production data, credential policy or sync policy changed. Production sync remains disabled.
- Validation pending the next consolidated Replica Engine test batch.


## 17 December 2026 — Harden OS-key coordination lock special-file handling

- Added non-blocking lock-file open flags where supported so a pre-planted FIFO cannot stall key-store startup while the lock is opened.
- Added a FIFO rejection regression and a descriptor-inspection failure regression that verifies filesystem diagnostics remain sanitised.
- Scoped the descriptor-inspection fault injection to the key-store helper rather than replacing the shared `os.fstat` function used by pytest and other filesystem code.
- Runtime, test and documentation changes only. No backend API, PostgreSQL schema, migration, production data, credential policy or sync policy changed. Production sync remains disabled.
- Validation pending the next consolidated Replica Engine test batch.

- Extended the same non-blocking special-file protection to the device-opening lock, with a FIFO rejection regression and isolated descriptor-inspection fault injection.

- Follow-up regression correction: the OS-key descriptor-inspection test now injects failure through the module-local `_fstat` reference, matching the device-opening and sync-lock tests. This avoids patching the shared `os.fstat` after production code intentionally captured its safe reference.


## 17 December 2026 — Preserve encrypted database preparation errors during descriptor cleanup

- Hardened encrypted database-file preparation so descriptor inspection uses an isolated fstat reference and descriptor close failures cannot mask the primary sanitised result. Failed SQLCipher opens also preserve the original unlock/schema/integrity error if connection cleanup fails.
- Added regressions for descriptor-inspection and permission-setting failures combined with close failures, a successful secure-open whose descriptor close reports an error after closing, and a wrong-key SQLCipher open whose connection close also fails.
- Runtime and test changes only. No backend API, PostgreSQL schema, migration, production data, credential policy or sync policy changed. Production sync remains disabled.
- Validation pending the next consolidated Replica Engine test batch.


## 18 December 2026 — Bound replica integers to SQLite storage range

- Incoming snapshot, entity, company and acknowledgement revisions are now rejected when they exceed SQLite's signed 64-bit integer range.
- This prevents oversized server-provided integers from escaping validation as low-level SQLite binding overflow exceptions.
- Added boundary and end-to-end regressions proving the maximum supported value remains valid and oversized snapshot/delta revisions fail before changing staged data or the durable cursor.
- Runtime, tests and documentation only. No backend API, PostgreSQL schema, migration, production data, credential policy or sync policy changed. Production sync remains disabled.
- Validation pending the next consolidated Replica Engine test batch.


## 18 December 2026 — Validate snapshot manifest digest types

- Snapshot creation now verifies that the manifest digest is a string before applying the hexadecimal SHA-256 format check.
- Added regressions for null, integer, bytes and list inputs, verifying malformed values fail with ReplicaIntegrityError before staging a snapshot.
- Runtime, tests and documentation only. No backend API, PostgreSQL schema, migrations, production data, credential policy or sync policy changed. Production sync remains disabled.
- Validation pending the next consolidated Replica Engine test batch.


## 18 December 2026 — Bound HTTP replica protocol integers

- Applied the SQLite/PostgreSQL-compatible signed 64-bit bound to snapshot offsets, delta cursors, acknowledgements, credential versions and integer values received by the sync orchestrator.
- Snapshot acknowledgement counts are additionally limited to the replica's 100,000-item snapshot ceiling.
- Added transport and sync-response boundary regressions, including proof that invalid client arguments are rejected before network activity or credential-store mutation.
- Runtime, tests and documentation only. No backend API, PostgreSQL schema, migrations, production data, credential policy or sync policy changes. Production sync remains disabled.
- Validation pending the next consolidated Replica Engine test batch.


## 18 December 2026 — Tighten encrypted backup metadata validation

- Require backup catalog format and local schema versions to be actual integer values before accepting a restore.
- Require the active snapshot revision to be a positive integer and no newer than the applied company revision.
- Added encrypted-backup tampering regressions for negative/fractional active snapshot revisions and fractional catalog format versions.
- Runtime, tests and documentation only. No backend API, PostgreSQL schema, migrations, production data, credential policy or sync policy changed. Production sync remains disabled.
- Validation pending the next consolidated Replica Engine test batch.


## 18 December 2026 — Reject hard-linked encrypted database paths

- Encrypted replica database preparation now requires the opened database file to be regular and have exactly one hard link before changing permissions or opening SQLCipher.
- Added a regression proving a hard-linked target is rejected without changing its contents or permissions.
- Runtime, tests and documentation only. No backend API, PostgreSQL schema, migrations, production data, credential policy or sync policy changed. Production sync remains disabled.
- Validation pending the next consolidated Replica Engine test batch.


## 18 December 2026 — Revalidate installed snapshots during backup restore

- Encrypted backup restore now verifies the installed snapshot's item envelopes, canonical JSON, byte accounting, page coverage, page digests and complete manifest digest before publishing the staged restore.
- Added restore tampering regressions and strict validation for the stored snapshot metadata.
- Local validation: focused backup/restore tests **35 passed**; full Replica Engine suite **895 passed**; diff check clean. This validates the stack through PR #109.

## 18 December 2026 — Validate staged snapshot projections before installation

- Snapshot installation now checks that every stored JSON envelope agrees with its denormalized SQLite columns before replacing the active replica.
- The shared validator also protects encrypted backup restore, keeping both integrity boundaries consistent.
- Added regressions for altered payload projections, mismatched SQL columns and duplicate-key JSON.
- Local validation: focused store/restore tests **97 passed**; full Replica Engine suite **902 passed**; diff check clean. This validates the stack through PR #112, including canonical restore JSON validation from PR #111.
- PRs remain draft and unmerged. Production sync remains disabled.


## 18 December 2026 — Validate cumulative stock returns against original issues

- Extended the GM replica's stock-return checks to total every posted or acknowledged return against its exact original issue movement, matching the backend's posting-time quantity limit.
- Added regressions proving multiple returns may exactly consume the issued quantity but cannot collectively exceed it, including an acknowledged return.
- Updated the Replica Engine validation boundary documentation. No backend API, PostgreSQL schema, migration, production data or sync-policy changes.
- Local validation: focused cross-document validation tests **157 passed**; full Replica Engine suite **904 passed**; diff check clean.


## 18 December 2026 — Enforce database decimal precision in replica payloads

- Delivered fixed-three-place quantities and decimal-valued fields are now checked against the precision and scale of their PostgreSQL NUMERIC columns before acceptance by the local replica.
- Added regressions for the largest valid inventory quantity, integer overflow, and excess fractional precision/overflow in task duration fields.
- Updated the Replica Engine README.
- Local validation (2026-12-18): focused payload-validation tests **104 passed**; full Replica Engine suite **908 passed**; cumulative diff check against PR #113 completed with no output/errors. The numeric precision map was cross-checked against the backend ORM models and migration declarations, including the workforce estimate field.


## 18 December 2026 — Bound delivered integers to PostgreSQL INTEGER columns

- Replica payload validation now rejects integer fields outside the signed 32-bit range supported by PostgreSQL INTEGER columns.
- Added upper-bound acceptance and overflow regressions across nested inventory line numbers, workforce requirement fields and task dependency lag values.
- Updated the Replica Engine README.
- Local validation (2026-12-18): focused payload-validation tests **114 passed**; full Replica Engine suite **918 passed**. Cumulative `git diff --check` against PR #114 completed with no output/errors.


## 18 December 2026 — Replica integer payloads bounded to PostgreSQL columns

**Status:** Implemented and locally validated on draft PR #115.

- Replica delivery validation now enforces the signed 32-bit range of PostgreSQL INTEGER for all delivered integer fields, including nested inventory line numbers, workforce requirement values and task dependency lag days.
- Added regression coverage for the maximum accepted value and overflow rejection across all five integer fields; updated Replica Engine documentation.
- Focused payload validation: **114 passed**. Full Replica Engine suite: **918 passed**. Cumulative `git diff --check` against PR #114: clean.
- No backend schema, migration, API or production-data changes. Production sync remains disabled.
- Draft PR: https://github.com/SPETD-Ltd/camp-operations-manager/pull/115. It remains open and unmerged.

**Next:** continue evidence-based review of Replica Engine delivery and update contract boundaries, checking each accepted value against the authoritative backend schema and lifecycle rules.


## 18 December 2026 — Enforce PostgreSQL integer domain constraints in replica payloads

- Extended signed 32-bit integer validation to mirror backend minimum-value CHECK constraints: positive line numbers, version numbers and required headcount; non-negative minimum experience months and dependency lag days.
- Added minimum-boundary acceptance and below-minimum rejection tests, including reference-data versions and nullable minimum experience.
- Cross-checked the corresponding SQLAlchemy model and migration constraints. No backend schema, migration, API or production data changes. Production sync remains disabled.
- Local validation (2026-12-18): focused payload-validation tests **127 passed**; full Replica Engine suite **931 passed**; cumulative `git diff --check` against PR #115 completed with no output/errors.
- Draft PR #117 remains open and unmerged.

## 18 December 2026 — Enforce inventory decimal domain constraints in replica payloads

- Extended delivered inventory decimal validation to mirror the backend CHECK constraints: `container_capacity_litres` must be positive and `minimum_stock_threshold` must be non-negative when supplied.
- Preserved nullable values and added regressions for valid minimum boundaries, invalid zero/negative values and nulls.
- Cross-checked the authoritative inventory model and migration constraints. Replica Engine validation, tests and documentation only; no backend schema, migration, API or production-data changes. Production sync remains disabled.
- Local validation (2026-12-18): focused payload-validation tests **132 passed**; full Replica Engine suite **936 passed**; cumulative `git diff --check` against PR #117 completed with no output/errors.
- Draft PR #118 remains open and unmerged.

## 18 December 2026 — Enforce fixed-three-place inventory quantity domain constraints

- Extended replica payload validation to mirror backend CHECK constraints for delivered reorder thresholds and reorder-alert acknowledgement quantities (non-negative), plus transfer-discrepancy loss quantities (strictly positive).
- Applied the rules by entity and field so valid zero availability/minimum thresholds remain accepted while zero or negative confirmed losses are rejected.
- Added boundary and negative-value regression tests for all three delivered entity types, including the nested discrepancy line.
- Cross-checked the authoritative SQLAlchemy inventory models and migration constraints. Replica Engine validation, tests and documentation only; no backend schema, migration, API or production-data changes. Production sync remains disabled.
- Local validation (2026-12-18): focused payload-validation tests **140 passed**; full Replica Engine suite **944 passed**; cumulative `git diff --check` against the base branch completed with no output/errors.
- Draft PR #119 remains open and unmerged.

## 18 December 2026 — Replica inventory quantity domain validation checkpoint

**Status:** Completed — Expanded backend-mirrored fixed-three-place quantity constraints locally validated.

**Work performed:**

Completed entity-specific Replica Engine payload validation for backend inventory constraints:
- Reorder thresholds require `minimum_quantity >= 0`.
- Reorder-alert acknowledgement quantities require `quantity_available >= 0` and `minimum_quantity >= 0`.
- Nested confirmed stock-transfer discrepancy lines require `quantity_lost > 0`.

Added regression tests for negative values and zero boundaries, and updated the Replica Engine validation documentation.

**Validation:**
- Focused `tests/test_payload_validation.py`: 143 passed.
- Full Replica Engine suite: 947 passed.
- Cumulative `git diff --check` against `fix/replica-decimal-domain-bounds`: clean.

**Implementation impact:** Replica Engine payload validation, tests, documentation and project progress record only. No backend schema, migration, API, sync-policy or production-data changes. Production sync remains disabled.

**Outstanding matters:** Continue the evidence-backed audit of delivered replica payload validators against backend model CHECK constraints, avoiding duplication of constraints already enforced by cross-document validation.

**Related references:** PR #119, `fix/replica-fixed-quantity-domain-bounds`, backend inventory model constraints, Replica Engine payload validation and cross-document validation.

## 18 December 2026 — Task decimal domain validation gap identified and addressed

**Status:** Completed — Backend constraints, delivered projections and local validation confirmed.

**Work performed:**

The continued comparison of backend model CHECK constraints against replica validation identified two optional task-related decimal fields whose PostgreSQL precision and scale were already enforced, but whose positive-value domain constraints were not mirrored by payload validation:
- `task.expected_duration_hours` must be greater than zero when supplied.
- `task_workforce_requirement.estimated_hours_per_person` must be greater than zero when supplied.

The corresponding backend constraints are explicit in the operational task and workforce requirement models. Neither field is covered by the existing cross-document validators, so this is a payload-level validation gap rather than a duplicate aggregate check.

Added entity-specific regression coverage for zero and negative values, positive minimum values, and continued acceptance of nullable values. Updated the Replica Engine validation documentation.

**Implementation impact:** Replica Engine payload validation, tests and documentation only. No backend schema, migration, API, sync policy or production data changes.

**Validation:** Local focused `tests/test_payload_validation.py`: **149 passed**; full Replica Engine suite: **953 passed**; cumulative `git diff --check` against `fix/replica-fixed-quantity-domain-bounds` completed with no output/errors.

**Related references:** PR #120, `fix/replica-task-decimal-domain-minimums`, backend `operational_tasks.py` and `competency.py`, Replica Engine `payload_validation.py`.
