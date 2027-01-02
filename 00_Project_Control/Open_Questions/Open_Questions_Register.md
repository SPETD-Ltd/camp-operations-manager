# Camp Operations Manager
# Open Questions Register

**Document ID:** OQR-001  
**Version:** 0.1  
**Status:** Working document  
**Created:** 22 November 2026

---

## 1. Purpose

This register records questions and decisions that remain unresolved in the design of Camp Operations Manager.

Its purpose is to prevent important matters from being forgotten, guessed at, or accidentally treated as approved.

It covers:

- Business rules requiring confirmation.
- Technical and architectural choices requiring validation.
- Legal and statutory matters requiring authoritative review.
- Operational procedures requiring further observation.
- Decisions dependent on future equipment, staffing or infrastructure.
- Matters deliberately deferred to later development phases.

This register complements the Requirements Register and Decision Register.

A question should be closed only when its answer has been confirmed and, where appropriate, transferred into the relevant requirements, decision or module documentation.

## 2. Status definitions

| Status | Meaning |
|---|---|
| Open | Requires investigation or a decision |
| Under review | Currently being examined |
| Awaiting external confirmation | Requires an outside authority, supplier or specialist |
| Deferred | Deliberately postponed to a later phase |
| Resolved | Answer confirmed and documented elsewhere |
| Cancelled | No longer relevant |

Priority:

- **Critical:** Could materially affect safety, legal compliance, architecture or core business operation.
- **High:** Important for a reliable design or implementation.
- **Normal:** Requires an answer but does not currently block progress.
- **Low:** Useful refinement or future improvement.

## 3. Architecture and infrastructure

### Q-ARC-001 — Final database technology

**Priority:** High
**Status:** Under review

PostgreSQL is the current preferred candidate for the central database.

Questions:

- Confirm the database technology after architecture review.
- Validate its suitability for offline-first synchronisation.
- Validate replication and recovery requirements.
- Confirm backup and restore procedures.
- Test performance with projected company growth.

No production technology should be frozen without appropriate validation.

### Q-ARC-002 — Backend and application architecture

**Priority:** High
**Status:** Open

Python/FastAPI is the current implemented backend direction. Flutter is the accepted working direction for standalone Linux, macOS, Windows and Android clients. Windows is a first-class desktop target. The browser-based web client is secondary to the standalone GM desktop applications.

Questions remaining:

- Validate the backend framework and API architecture for production use.
- Validate Flutter desktop packaging and updates on Linux, macOS and Windows.
- Validate Android packaging, device integration and offline behaviour.
- Confirm the secondary web application architecture and its long-term role.
- Establish how shared business logic and validation rules remain consistent.
- Confirm long-term maintenance and release procedures.

### Q-ARC-003 — Complete local management replicas

**Priority:** High
**Status:** Under review

Both General Managers must have a complete local copy of the company database.

Questions:

- Confirm the exact definition of a complete database replica.
- Decide whether all attachments, photographs, documents and recordings are synchronised automatically.
- Consider database records with on-demand attachment retrieval as an alternative for large media.
- Define offline access to historical records and attachments.
- Establish encryption and recovery procedures for both management computers.

The requirement for complete management database replicas is established. The attachment synchronisation policy remains open.

### Q-ARC-004 — Synchronisation and conflict resolution

**Priority:** Critical  
**Status:** Open

The system must support disconnected operation without silent data loss.

Questions:

- Define how simultaneous edits are detected.
- Establish which records can be merged automatically.
- Establish which conflicts require human review.
- Define conflict resolution authority.
- Preserve original values and change history.
- Prevent duplicate records after repeated synchronisation.
- Define recovery from interrupted or partially completed transfers.

### Q-ARC-005 — Server hardware and deployment

**Priority:** High
**Status:** Under review

The initial server may run on a laptop, with a dedicated server laptop considered later.

Questions:

- Validate suitable hardware specifications.
- Confirm storage and backup capacity.
- Assess battery resilience during generator interruptions.
- Confirm cooling and physical security.
- Define the eventual dedicated-server migration process.
- Establish how server health is monitored.

No server purchase or production installation is authorised by this planning document.

### Q-ARC-006 — Controlled server failover

**Priority:** Critical  
**Status:** Open

A controlled temporary failover to the user's laptop is desired if the primary server fails.

Questions:

- Define how the system determines that the primary server is unavailable.
- Prevent two independent writable servers from operating simultaneously.
- Define authority to promote the backup server.
- Establish how the primary server is safely restored.
- Test data reconciliation after failover.

Split-brain operation must be prevented.

### Q-ARC-007 — Remote access and private networking

**Priority:** High
**Status:** Under review

The server must not be exposed directly to the public internet.

Questions:

- Select and validate the private remote-access solution.
- Confirm access from both camps and management locations.
- Confirm access controls for remote support.
- Define device revocation and credential recovery.
- Test operation over unreliable Starlink connections.

### Q-ARC-008 — Backup and disaster recovery

**Priority:** Critical  
**Status:** Under review

The intended design includes local NAS backups and encrypted off-site backups to a company-controlled NAS in Singapore.

Questions:

- Confirm backup frequency and retention periods.
- Define the local backup architecture.
- Confirm remote transfer and resumption after interruptions.
- Establish encryption-key custody and recovery.
- Define restoration priorities and recovery time objectives.
- Define acceptable data-loss windows.
- Schedule and document restoration tests.
- Establish company ownership and handover of off-site infrastructure.

### Q-ARC-009 — Source code and documentation repository

**Priority:** Normal
**Status:** Open

A private GitHub repository is a possible option.

Questions:

- Decide whether GitHub or another private repository is appropriate.
- Define what documentation and source material may be stored there.
- Establish review before uploading any material.
- Exclude employee records, payroll, credentials, encryption keys and confidential company information.
- Maintain independent local backups.

A repository is not a substitute for company-data backups.

## 4. Company structure and data model

### Q-DATA-001 — Final organisational structure

**Priority:** High
**Status:** Under review

The proposed structure is one company with multiple camps and company-wide functions.

Questions:

- Confirm the final department and function list.
- Confirm how departments relate to physical camps.
- Confirm how shared services are represented.
- Define how factories and other operational units are classified.
- Confirm how future operational areas are added without restructuring the database.

### Q-DATA-002 — Cost centres and financial allocation

**Priority:** High
**Status:** Open

Camps, departments, projects and financial cost centres must remain distinct concepts.

Questions:

- Define the initial cost-centre structure.
- Decide how shared machinery, management and support costs are allocated.
- Define how projects spanning multiple camps are represented.
- Establish how estimates are distinguished from verified expenditure.

Detailed accounting rules will be developed with the accountant.

### Q-DATA-003 — Attachment storage and retention

**Priority:** High
**Status:** Open

The system will store photographs, documents, recordings and other attachments.

Questions:

- Define storage organisation and naming conventions.
- Establish retention and archival policies.
- Define deletion and correction procedures.
- Establish how original audio and photographs are preserved.
- Define attachment access and confidentiality classifications.
- Determine how large attachments are replicated and backed up.

### Q-DATA-004 — Employee data migration

**Priority:** Normal
**Status:** Resolved

The initial employee records will be entered into the new system.

Historical attendance, payroll and operational records will not be migrated as part of the initial transition.

The existing attendance and payroll tools will remain untouched.

The new system will begin its own operational history after implementation.

## 5. Employees, attendance and payroll

### Q-PAY-001 — Statutory employment and leave compliance

**Priority:** Critical  
**Status:** Awaiting external confirmation

The existing employment arrangements include annual leave and sick leave provisions.

Questions:

- Confirm applicable Solomon Islands employment legislation.
- Verify statutory annual leave entitlements.
- Verify statutory sick leave entitlements.
- Confirm treatment of unused leave.
- Confirm public holiday obligations.
- Confirm termination and final-pay requirements.
- Confirm applicable record-retention obligations.

The existing company contract provisions must not automatically be treated as legally sufficient.

### Q-PAY-002 — Attendance schedules and overtime rules

**Priority:** High
**Status:** Under review

The current ordinary schedule is Monday to Friday, 08:00–12:00 and 13:00–17:00, with Saturday 08:00–12:00.

Questions:

- Confirm the treatment of Saturday afternoon work.
- Confirm any occupation-specific schedules.
- Confirm shift variations and public holiday calendars.
- Confirm whether any additional exceptions apply to security or other roles.

### Q-PAY-003 — Payroll calculation and NPF

**Priority:** High
**Status:** Open

Questions:

- Confirm the exact gross-pay basis for NPF calculations.
- Confirm treatment of overtime, rain payments and other special categories.
- Confirm current statutory contribution requirements.
- Define effective-date handling for rate changes.
- Validate calculations against representative real-world payroll examples before implementation.

### Q-PAY-004 — Rain stoppage procedures

**Priority:** Normal
**Status:** Under review

The current working rule is SBD 7.50 per hour for eligible hourly-paid employees, excluding fixed-income staff.

Questions:

- Confirm the final approval and recording procedure.
- Confirm how partial stoppages are recorded.
- Confirm whether any occupation-specific exceptions exist.
- Confirm how the rate is maintained as a changeable company setting.

The system must distinguish rain stoppage from ordinary absence and other weather-related delays.

### Q-PAY-005 — Salary advances and existing web application

**Priority:** Normal
**Status:** Under review

The existing web application remains useful for financial administration, expense receipts and advance records.

Questions:

- Determine whether integration or controlled data exchange is practical.
- Define which system remains authoritative for each type of record.
- Avoid duplicate entry.
- Define reconciliation and correction procedures.

Full replacement or duplication of the existing advance-management process is not part of the initial scope.

## 6. Projects and workforce

### Q-PRJ-001 — Project planning and approval workflow

**Priority:** High
**Status:** Under review

Questions:

- Define the minimum information required to create a project.
- Define the approval workflow for initial plans.
- Define which changes require General Manager approval.
- Establish how estimated completion dates and budgets are revised.
- Define how projects involving multiple camps are managed.

### Q-PRJ-002 — Team Clerk and Team Leader responsibilities

**Priority:** Normal
**Status:** Under review

The distinction between technical leadership and administrative coordination is established in principle.

Questions:

- Finalise the authority matrix.
- Define handover requirements.
- Define delegation and temporary reassignment rules.
- Confirm how responsibility is represented when a project has no dedicated Team Clerk.
- Define the escalation procedure when responsibilities overlap.

### Q-PRJ-003 — Workforce planning and allocation

**Priority:** Normal
**Status:** Under review

Questions:

- Define the minimum information needed for daily allocation.
- Determine how temporary transfers are recorded.
- Confirm how split-day assignments are represented.
- Define how workforce shortages and surplus recommendations are presented to management.

General Managers retain final workforce allocation authority.

## 7. Machinery and workshop

### Q-MAC-001 — Machinery readiness and daily reporting

**Priority:** High
**Status:** Under review

The established practice is for mechanics to provide a machinery readiness overview around 17:00.

Questions:

- Define the standard readiness report.
- Establish how uncertain status is displayed.
- Define the procedure for a machine becoming unavailable after the report.
- Confirm which users receive urgent breakdown notifications.

### Q-MAC-002 — Machinery operating cost records

**Priority:** Normal
**Status:** Deferred

The intended future system will record machine-level fuel, maintenance, lubricant and operating costs.

Questions:

- Define the minimum data needed before digital fuel dispensing becomes available.
- Confirm which machine readings are practical to collect.
- Establish how costs are linked to projects and operators.
- Define how estimates are distinguished from measured consumption.

Detailed cost analysis can develop alongside the future fuel infrastructure.

### Q-MAC-003 — Operator competence and authorisation

**Priority:** High
**Status:** Under review

Questions:

- Define the competency profile.
- Define how experience and demonstrated competence are recorded.
- Establish the authorisation register and its approval history.
- Define the review procedure after suspension or a safety concern.
- Confirm the minimum training record for supervised operation.

Experience, competence and authorisation must remain separate concepts.

### Q-MAC-004 — Specialist contractor operators

**Priority:** Normal
**Status:** Open

Questions:

- Define contractor engagement records.
- Establish how weekly rates and adjustments are recorded.
- Define performance and qualification records.
- Confirm payment approval and supporting documentation.
- Define how contractor operators are distinguished from employees.

## 8. Inventory, purchasing and deliveries

### Q-INV-001 — Permanent warehouse arrangements

**Priority:** Normal
**Status:** Deferred

A future central warehouse and storekeeper function are anticipated.

Questions:

- Confirm the physical warehouse arrangement.
- Define stock categories and locations.
- Establish the permanent receiving and issuing workflow.
- Define stocktaking frequency and discrepancy handling.
- Confirm how direct-to-project deliveries are recorded.

### Q-INV-002 — Stock units and measurement rules

**Priority:** Normal
**Status:** Under review

Established working rules include:

- Ordinary liquids are measured in litres.
- Partial ordinary-liquid containers do not require compulsory precise tracking.
- Diesel drums are treated as full or empty for stock counting.

Questions:

- Confirm units for other consumables.
- Define handling of packaged and bulk materials.
- Establish stock adjustment and conversion rules.

### Q-INV-003 — Team Clerk issue authority

**Priority:** High
**Status:** Open

Team Clerks may be allowed to approve or allocate some stock within a management-defined monetary limit.

Questions:

- Determine the initial SBD limit.
- Define which categories are included.
- Define the approval process above the limit.
- Prevent requests being divided to bypass the limit.
- Confirm how the limit is changed and audited.

### Q-INV-004 — Purchasing and supplier records

**Priority:** Normal
**Status:** Under review

Questions:

- Define the minimum purchase record.
- Confirm how routine purchases by Brian are recorded.
- Define approval requirements for unusual purchases and assets.
- Define the delivery verification workflow.
- Determine which supplier information should be retained.

The initial system must avoid creating unnecessary purchasing bureaucracy.

### Q-INV-005 — Existing financial web application integration

**Priority:** Normal
**Status:** Open

Questions:

- Identify available interfaces or export formats.
- Determine which records can be exchanged safely.
- Define reconciliation and error handling.
- Confirm the accountant's requirements.

No integration method has yet been approved.

## 9. Communications, language and user experience

### Q-UX-001 — Final visual design system

**Priority:** Normal
**Status:** Open

The established palette is dark green, black, white and a muted reddish accent.

Questions:

- Finalise colour codes.
- Select typography and sizing rules.
- Define spacing, alignment and component standards.
- Define consistent status colours and terminology.
- Validate readability across desktop, tablet and mobile.

### Q-UX-002 — Language and translation strategy

**Priority:** High
**Status:** Under review

Pijin and English are essential. Chinese and English are required for Brian's purchasing workflow.

Questions:

- Confirm translation and review procedures.
- Define language switching and user preferences.
- Confirm the method for preserving original voice recordings.
- Define how uncertain transcription and translation are displayed.
- Establish human review for safety-critical translations.

### Q-UX-003 — Device management and physical security

**Priority:** High
**Status:** Open

Operational handhelds and tablets are expected to return to the office at the end of each shift.

Questions:

- Define device assignment and accountability.
- Confirm charging and overnight storage arrangements.
- Define lost-device reporting and access revocation.
- Establish local encryption and recovery procedures.
- Define replacement and reassignment workflows.

### Q-UX-004 — Voice messaging and report handling

**Priority:** Normal
**Status:** Under review

Questions:

- Define supported audio formats.
- Confirm recording duration limits.
- Define compression and upload behaviour.
- Establish how original audio is retained.
- Define how management briefings summarise voice reports without losing important information.

## 10. Safety, facilities and emergency procedures

### Q-SAF-001 — Emergency evacuation arrangements

**Priority:** Critical  
**Status:** Awaiting external confirmation

The company has a 24-hour helicopter evacuation arrangement.

Questions:

- Confirm the current contractual terms.
- Verify emergency contact details.
- Confirm activation authority and procedure.
- Confirm approved landing zones with the helicopter operator.
- Document practical access and assembly arrangements.
- Establish how emergency costs are recorded.

Beach landing zones must not be treated as confirmed until verified by the operator.

### Q-SAF-002 — Camp emergency plans

**Priority:** High
**Status:** Open

Questions:

- Confirm fire response arrangements.
- Document assembly points.
- Validate evacuation routes.
- Establish procedures for severe weather and flooding.
- Develop a practical tsunami response plan, including movement to higher ground.

### Q-SAF-003 — Facilities information

**Priority:** Normal
**Status:** Under review

Questions:

- Establish the initial register of buildings and facilities.
- Document water and power infrastructure as it becomes available.
- Record sanitation and communications arrangements.
- Determine whether CCTV or other security systems will be integrated.

## 11. Financial management and future expansion

### Q-FIN-001 — Full accounting scope

**Priority:** Normal
**Status:** Deferred

Full accounting is not part of the initial operational implementation.

Questions for the future phase:

- Confirm the accountant's requirements.
- Define general ledger and double-entry architecture.
- Establish accounts payable and receivable.
- Define bank reconciliation.
- Define financial statements and reporting.
- Confirm statutory and tax requirements.
- Establish audit and period-close procedures.

The operational system must preserve a sound foundation for future financial integration.

### Q-FUT-001 — Future specialist-system integrations

**Priority:** Low  
**Status:** Deferred

Potential future integrations include:

- John Deere and other machinery telematics.
- Digital fuel dispensing.
- Existing financial and administrative systems.
- Additional company operational systems.

No integration should be assumed available until its technical interface has been verified.

### Q-FUT-002 — Future company growth

**Priority:** High
**Status:** Under review

The system must accommodate growth from the current workforce to 300 or more employees and additional operational areas.

Questions:

- Validate projected database and attachment storage requirements.
- Confirm network and synchronisation performance.
- Test reporting at the expected scale.
- Confirm account, role and device management at larger scale.
- Ensure new camps and areas do not require fundamental database restructuring.

## 11A. Cross-module policy and operating rules

### Q-ARC-010 — Authoritative operating time zone

**Priority:** Normal
**Status:** Open

The backend currently derives some operational dates from the server or database local date. This can affect overdue reviews, verification currency, employment defaults, authorisation expiry and assignment scope around midnight.

Questions:

- Confirm the authoritative operating time zone for the company.
- Confirm whether one company-wide time zone is sufficient for all camps and projects, or whether a site-specific time zone is required.
- Confirm how historical records and date-only business rules should behave if the operating time zone is changed.
- Ensure application and database calculations use the same explicit rule rather than server-local defaults.

No implementation default should be selected until this operating rule is confirmed.

### Q-SEC-001 — Separation of duties for approvals and verification

**Priority:** High
**Status:** Open

Several workflows already require an independent actor, but there is no complete company-wide policy defining which actions require a different person from the creator, assignee, completer or original approver.

Questions:

- Identify the operations that require independent approval or verification.
- Define the prohibited actor combinations for each operation.
- Confirm any operational exceptions and who may authorise them.
- Ensure the rule is reflected consistently in API validation, audit history and user permissions.

Do not impose a blanket independence rule without an approved operation-by-operation policy.

### Q-TRN-001 — Cancellation of training programmes with enrolled participants

**Priority:** Normal
**Status:** Open

A programme can currently be cancelled while participants remain enrolled, after which participant transitions are blocked. This can leave enrolled participants without a final outcome.

Questions:

- Should cancellation be blocked until every participant has an explicit outcome or withdrawal?
- Alternatively, should cancellation atomically withdraw all enrolled participants with a recorded cancellation reason and attributable actor?
- What should happen to attendance already recorded and any supervised-work records?

No automatic withdrawal or synthetic participant outcome should be introduced without this decision.

### Q-PAY-006 — Pay-rate continuity across rehire periods

**Priority:** Normal
**Status:** Open

Employee-position pay rates are effective-dated, while employment periods represent distinct periods of service. The intended treatment of a prior rate after a gap in employment is not yet explicit.

Questions:

- Does a previous employee-position rate carry forward automatically into a later rehire period?
- Or must a new effective-dated rate be recorded for every new employment period?
- If rates carry forward, should the system require explicit confirmation when the rehire period begins?

Do not silently apply either interpretation.

### Q-SAF-004 — Correction and supersession of erroneous historical safety events

**Priority:** High  
**Status:** Open

Append-only safety records preserve evidence, but an operator can still make a genuine data-entry mistake. The API now rejects future-dated safety events, including hazard risk assessments, but there is no controlled way to correct an already-recorded erroneous assessment without altering or deleting its original evidence.

Questions:

- Which safety event types may be corrected or superseded after recording (for example hazard risk assessments, incident conclusions, verification records and emergency checks)?
- Should a correction create a new linked event that supersedes the earlier record, while keeping the original visible and immutable?
- Who may initiate and approve a correction, and must the correction reason and both actors be recorded?
- How should supersession affect current registers, overdue-review calculations and downstream reports?
- Can a correction change the operational status of a resolved/closed hazard, or must reopening follow the existing lifecycle separately?

Do not add direct UPDATE/DELETE paths or invent a blanket correction mechanism until the permitted event types, approval boundary and register semantics are confirmed.

## 12. Questions deliberately not reopened

The following matters are established working decisions and should not be treated as unanswered merely because implementation details remain to be completed.

- One company-wide system, not separate camp databases.
- Both General Managers receive complete local database replicas.
- Linux and macOS are first-class desktop platforms.
- Android and web clients are required.
- Offline-first operation is fundamental.
- The production server must not be publicly exposed.
- Existing attendance and payroll tools remain untouched.
- Initial employee records will be entered manually.
- Full accounting is a later development phase.
- Specialist production processes remain in their relevant external systems.
- Google Maps is the initial project-navigation provider.
- Team Leaders provide technical leadership; Team Clerks provide administrative coordination.
- General Managers retain final management and workforce allocation authority.
- Mechanics retain technical responsibility for machinery diagnosis, repair and readiness.
- The interface must support picture-led use and practical multilingual operation.

Implementation details can still be refined without reopening these underlying principles.

## 13. Register maintenance

Every new question must have:

- A unique question ID.
- A clear description.
- A priority.
- A status.
- A responsible person or function, where known.
- A recorded answer or resolution.
- A reference to the document where the final decision is recorded.

When a question is resolved:

1. Record the answer.
2. Update the relevant requirement or decision.
3. Update affected module or architecture documentation.
4. Record the resolution date.
5. Mark the question Resolved.

Do not silently remove resolved questions. Their history is useful.

---

**End of Open Questions Register — Version 0.1 Working Draft**

**Save location:**

`00_Project_Control/Open_Questions/Open_Questions_Register.md`

**Review note:** This is an initial consolidated list, not a claim that every possible question has been identified. Some questions will be answered during architecture review, others through operational testing, legal confirmation or discussions with relevant staff and specialists. Established decisions are deliberately separated from genuinely unresolved matters.
