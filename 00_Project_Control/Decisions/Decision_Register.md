# Camp Operations Manager
# Decision Register

**Document ID:** DEC-001  
**Version:** 0.1  
**Status:** Working register — architecture consolidation  
**Created:** 22 November 2026

---

## 1. Purpose

This register records important decisions affecting the architecture, operation, security, development and future maintenance of Camp Operations Manager.

It exists to:

- Preserve the reasoning behind important decisions.
- Prevent previously settled questions from being repeatedly reopened.
- Distinguish agreed decisions from recommendations and unresolved proposals.
- Identify decisions that affect multiple modules.
- Provide a reliable record for future developers, administrators and company management.

Requirements describe what the system must do. Decisions record how the company has agreed to organise, govern or implement those requirements.

Technical recommendations remain provisional until explicitly accepted.

## 2. Decision status

| Status | Meaning |
|---|---|
| Confirmed | Agreed decision. |
| Working decision | Current preferred approach, subject to validation. |
| Proposed | Recommended but not approved. |
| Open | Requires a decision. |
| Superseded | Replaced by a later decision. |
| Deferred | Deliberately postponed until a later development stage. |

---

# 3. Company and system architecture

### DEC-001 — One company-wide system

**Status:** Confirmed

Camp Operations Manager will manage one company with multiple camps, departments, projects and operational areas.

Camp 1 and Camp 2 are not separate companies or independent financial entities.

**Reason:** Both camps operate as part of the same company and share management, resources and financial responsibilities.

### DEC-002 — Central authoritative database

**Status:** Confirmed

The system will have one central authoritative company database.

Other devices and computers will synchronise with it rather than maintaining unrelated competing company databases.

**Reason:** There must be one coherent company record and one consistent set of business rules.

### DEC-003 — Complete local replicas for both General Managers

**Status:** Confirmed

Both General Managers must have complete synchronised local copies of the company database on their own computers.

This applies to the user's Linux computer and Kyle's macOS computer.

These are complete working replicas, not selective management dashboards or reduced copies.

**Reason:** Both General Managers require independent access to the full company information, including during connectivity interruptions.

**Outstanding detail:** Whether all large attachments are fully replicated or retrieved selectively remains open.

### DEC-004 — Offline-first architecture

**Status:** Confirmed

Offline operation is a fundamental architectural requirement, not an optional feature to be added later.

Local users must be able to continue permitted work when internet connectivity or access to the central server is unavailable.

Changes must be queued and synchronised safely when connectivity returns.

### DEC-005 — No silent conflict resolution

**Status:** Confirmed

Conflicting offline changes must never be silently overwritten.

The system must preserve the competing information and provide a controlled resolution process.

**Reason:** Lost operational records, approvals or instructions could have serious consequences.

### DEC-006 — Server access through a private network

**Status:** Working decision

The central server must not be exposed directly to the public internet.

Remote access will use a secure private-access or VPN-style solution.

**Reason:** Company records and management services should remain protected without preventing authorised remote operation.

### DEC-007 — Initial server arrangement

**Status:** Working decision

The initial development and testing arrangement may use the user's computer as the server.

The production architecture must support migration to a dedicated company server later.

A dedicated server purchase or installation is not required before the application is developed.

### DEC-008 — Production server operating system

**Status:** Proposed

Rocky Linux is the current preferred production server operating system.

Compatibility, administration, security updates and long-term support must be assessed before final approval.

### DEC-009 — Local and remote backups

**Status:** Confirmed

The planned backup architecture includes:

1. Automatic local versioned backups to a company NAS.
2. Encrypted off-site backups to company-controlled storage in Singapore.
3. Backup monitoring and failure alerts.
4. Documented recovery procedures.
5. Regular restoration testing.

The NAS will connect directly to the server computer through a separate Ethernet connection where practical.

### DEC-010 — Controlled server failover

**Status:** Confirmed

A future server failure must allow controlled recovery or failover without creating two competing authoritative servers.

Split-brain operation must be prevented.

---

# 4. Database and software architecture

### DEC-011 — Shared business logic

**Status:** Confirmed

All supported application platforms must use the same central business rules and permission model.

Individual platform interfaces may differ in presentation, but must not independently redefine company rules.

### DEC-012 — Shared employee identity

**Status:** Confirmed

Every employee will have one permanent identity in the shared data model.

Attendance, payroll, projects, machinery authorisations, training and other modules will reference that identity.

Modules must not create duplicate employee records.

### DEC-013 — Separate identity and work allocation

**Status:** Confirmed

An employee's permanent identity, employment status, normal organisational assignment and temporary operational assignment will be separate concepts.

Changing projects, camps or daily duties must not create a new employee identity.

### DEC-014 — Central shared records

**Status:** Confirmed

Core information such as employees, projects, machinery, documents, skills and authorisations will be stored centrally and referenced by the relevant modules.

**Reason:** The company should maintain information once and reuse it consistently.

### DEC-015 — Technology selection

**Status:** Open

The current technology candidates are:

- PostgreSQL for the database.
- Python for backend services.
- Flutter for shared Linux, macOS and Android applications.
- An appropriate web application architecture.
- Rocky Linux for the eventual production server.

These are candidates, not final technical commitments.

They must be assessed together, particularly for offline synchronisation, database replication, platform support, packaging and maintainability.

---

# 5. Organisational structure and authority

### DEC-016 — Camps are operational locations

**Status:** Confirmed

Camps represent physical and operational locations, not separate companies or financial entities.

Relevant records may carry a camp reference, while company-wide functions and shared services remain identifiable as such.

### DEC-017 — Separate organisational dimensions

**Status:** Confirmed

The data model must distinguish:

- Physical and operational location.
- Organisational department.
- Project or work area.
- Financial allocation or cost centre.
- Tribal or community classification where operationally relevant.

These dimensions must not be collapsed into one rigid organisational hierarchy.

### DEC-018 — Correct operational titles

**Status:** Confirmed

The system will use these role distinctions:

- **General Manager:** Company-wide management authority.
- **Team Leader:** Technical authority and direction of work.
- **Team Clerk:** Administrative support, reporting and coordination.
- **Storekeeper:** Physical warehouse and stock control.
- **Mechanic:** Technical machinery diagnosis, repair and readiness.

A Team Clerk is not automatically a technical supervisor.

### DEC-019 — Authority follows assignment

**Status:** Confirmed

Delegated authority must be tied to the person's actual responsibility and assigned scope, not simply their job title.

For example, a Team Clerk may have authority over specified administrative tasks for an assigned mission without acquiring general purchasing or company-wide workforce allocation authority.

### DEC-020 — General Management retains overall workforce allocation

**Status:** Confirmed

The General Managers decide overall workforce priorities and allocation between projects and missions.

Team Leaders and Team Clerks provide practical recommendations and operational information.

### DEC-021 — Mechanics self-manage their technical work

**Status:** Confirmed

The workshop team is self-managing.

Mechanics organise their repair work, coordinate among themselves and determine routine repair priorities.

The system must not introduce an unnecessary workshop supervisor position.

### DEC-022 — Management does not replace specialist judgement

**Status:** Confirmed

Management determines objectives, priorities and resource allocation.

Qualified specialists retain responsibility for technical methods and safe execution within their authority.

Examples include:

- Operators deciding the precise safe positioning and working method for their machines.
- Mechanics diagnosing faults and determining appropriate repairs.
- Team Leaders directing technical project work.

### DEC-023 — Safety intervention

**Status:** Confirmed

Any worker may raise a safety concern or stop unsafe work in good faith.

A person must not be penalised simply for making a reasonable safety intervention.

Authorised personnel may immediately remove someone from an unsafe task or suspend an operational authorisation pending management review.

Restoration of suspended operator authorisations remains a General Management decision.

---

# 6. Employee, attendance and payroll decisions

### DEC-024 — Permanent Company ID

**Status:** Confirmed

An employee keeps the same Company ID when changing occupation or returning after resignation.

Dismissed employees are not automatically eligible for rehire.

### DEC-025 — No deletion of employee history

**Status:** Confirmed

Former employees remain in the historical employee register.

Their status changes, but their identity and employment history are preserved.

### DEC-026 — Main occupation versus temporary task

**Status:** Confirmed

The employee's main occupation is separate from the task temporarily performed on a particular day.

Temporary higher-paid work may attract the applicable higher rate, but a temporary lower-paid task must not reduce an employee's established individual rate.

### DEC-027 — Effective-dated pay rates

**Status:** Confirmed

Standard occupation rates and individual employee rates must support effective dates.

Historical payroll must remain reproducible using the rates applicable at the time.

### DEC-028 — Attendance method

**Status:** Confirmed

Attendance will use the established daily attendance process rather than mandatory clock-in and clock-out.

Attendance entry is normally made in the afternoon.

### DEC-029 — Attendance and overtime are separate

**Status:** Confirmed

Attendance confirms whether an employee worked or was absent.

Overtime approval is a separate record.

Actual overtime must remain visible even when it was not properly approved.

### DEC-030 — Fixed-income employees

**Status:** Confirmed

Employees paid a fixed fortnightly amount receive their agreed full pay regardless of ordinary attendance absences.

Their pay is not automatically prorated.

### DEC-031 — Rain stoppage rate

**Status:** Confirmed

The current minimum/default rain-stoppage rate is SBD 7.50 per hour for eligible hourly-paid employees.

Fixed-income employees and Security are excluded.

The rate must be configurable in company settings rather than hardcoded into application code.

Rain hours must be recorded separately from ordinary working hours.

### DEC-032 — Medical information separation

**Status:** Confirmed

Clinical information is restricted to authorised medical personnel.

General Management may access relevant work-related fitness restrictions, but not unrelated private clinical details.

### DEC-033 — Payroll corrections

**Status:** Confirmed

Approved payroll records must not be silently rewritten.

Corrections must preserve the original calculation and record the revised result, reason, person responsible and financial difference.

### DEC-034 — Advances and receipts

**Status:** Working decision

The existing web application remains relevant to advances and expense receipts.

The new system should avoid duplicate receipt entry and should consider integration or controlled data exchange.

The extent of integration remains undecided.

---

# 7. Projects and workforce coordination

### DEC-035 — Team continuity

**Status:** Confirmed

A project team should remain together until the project is completed, formally suspended or management changes the arrangement.

Casual changes that undermine continuity should be avoided.

### DEC-036 — Project responsibility

**Status:** Confirmed

A Team Leader is responsible for technical direction.

A Team Clerk provides administrative support where needed.

A multidisciplinary project may have specialist Team Leaders and one overall project lead appointed by General Management.

### DEC-037 — Temporary labour transfers

**Status:** Confirmed

Team Clerks may agree temporary transfers of workers between projects.

The transfer must be recorded, but does not require General Management to approve every short-term mutually agreed arrangement.

Longer-term or permanent allocation changes remain management decisions.

### DEC-038 — Project plan changes

**Status:** Confirmed

Team Leaders may propose changes to technical plans, work methods, stages, resources and completion dates.

General Management retains approval authority over significant changes.

Original plans and approved revisions must remain available.

### DEC-039 — Weather and unsafe conditions

**Status:** Confirmed

Team Leaders may stop unsafe work immediately due to weather, flooding, unstable ground or unsafe access.

They must secure the site and equipment, move personnel to safety and notify management.

General Management decides formal project suspension and restart.

### DEC-040 — Project closeout

**Status:** Confirmed

Completed projects retain their plans, revisions, progress history, photographs, reports, recorded expenditure, completion evidence and outstanding follow-up matters.

Completed records are archived, not deleted.

### DEC-041 — Project geolocation

**Status:** Confirmed

Project records will store latitude and longitude and provide a convenient Google Maps navigation link.

The mapping integration must remain sufficiently abstract to permit future alternatives.

Coordinates and location information must remain accessible offline.

---

# 8. Machinery and workshop decisions

### DEC-042 — Machinery readiness is separate from assignment

**Status:** Confirmed

A machine may be available but unassigned, assigned but temporarily unavailable, or restricted.

These are separate operational facts.

### DEC-043 — End-of-shift readiness

**Status:** Confirmed

Mechanics provide a machinery readiness overview at approximately the end of the working day.

Management uses this information to plan the following morning.

### DEC-044 — Mechanics control technical readiness

**Status:** Confirmed

Mechanics determine whether a machine is technically ready, restricted or out of service.

Operational managers cannot override a mechanical restriction merely to satisfy a project schedule.

### DEC-045 — Direct breakdown reporting

**Status:** Confirmed

Operators may report machinery breakdowns directly to mechanics.

A mechanical fault does not have to pass through a Team Clerk before the workshop can act.

Mechanics assess the problem and communicate its operational implications to management.

### DEC-046 — Operator competence and authorisation

**Status:** Confirmed

Experience, demonstrated competence and formal authorisation are separate concepts.

Training and supervised operation must not be confused with independent authorisation.

Only General Management may approve independent operation or restore a suspended authorisation.

### DEC-047 — No automatic machinery allocation

**Status:** Confirmed

The system may provide recommendations and operational information, but machine and operator allocation remains a management decision.

Machine capability, operator capability and project requirements must be assessed separately.

### DEC-048 — Machine-specific cost history

**Status:** Confirmed

Operating costs must be recorded against individual machines where possible.

The system must not rely solely on average costs for a machine model.

### DEC-049 — Estimates versus measurements

**Status:** Confirmed

Fuel consumption and other operational figures must clearly distinguish estimates from measured quantities.

Unreliable hour-meter readings must not be presented as verified data.

### DEC-050 — Preventive maintenance activation

**Status:** Confirmed

Preventive maintenance schedules should be designed for future use but remain inactive initially.

The system will initially record actual servicing, repairs and inspections.

### DEC-051 — Specialist grader operators

**Status:** Confirmed

Specialist grader contractors are not ordinary employees.

Their engagements, weekly rates, qualifications, performance and project allocations must be recorded separately from employee payroll.

---

# 9. Inventory and purchasing decisions

### DEC-052 — Storekeeper controls physical stock

**Status:** Confirmed

The Storekeeper records actual goods received, issued, returned, transferred and counted.

A Team Clerk may request materials and acknowledge receipt but does not replace the Storekeeper's physical stock-control responsibility.

### DEC-053 — Mechanics' personal tools

**Status:** Confirmed

Mechanics' personal FACOM tool sets remain their responsibility and are not treated as ordinary shared warehouse inventory.

Company-owned workshop tools are recorded separately.

### DEC-054 — Liquid stock measurement

**Status:** Confirmed

Ordinary liquids are measured in litres, regardless of container size.

Exact quantities remaining in partially used drums are not compulsory.

### DEC-055 — Diesel drum accounting

**Status:** Confirmed

Diesel is currently managed in 200-litre drums using a full-or-empty stock rule.

A partially used drum counts as empty.

### DEC-056 — Diesel warning threshold

**Status:** Confirmed

The low-stock warning activates when two full drums remain.

The warning stays active until replacement stock is physically received, recorded and acknowledged.

### DEC-057 — Brian's purchasing role

**Status:** Confirmed

Brian handles routine purchasing within his assigned responsibilities.

He must receive clear item descriptions and specifications.

Unusual items, substitutions and matters outside his discretion require clarification or management approval.

### DEC-058 — Exact spare-part requests

**Status:** Confirmed

Mechanics provide exact part specifications and references where possible.

Photographs provide visual support but do not replace authoritative part numbers or specifications.

### DEC-059 — Purchasing authority

**Status:** Confirmed

Team Clerks may request or allocate materials within delegated limits but do not acquire purchasing authority.

General Management retains purchasing approval except for specifically delegated routine purchasing responsibilities.

### DEC-060 — Full purchasing system

**Status:** Deferred

A comprehensive purchasing and supplier-accounting module is not part of the initial operational scope.

Basic requests, purchase references and delivery records must still be supported.

---

# 10. Communications and reporting decisions

### DEC-061 — Instructions are separate from ordinary messages

**Status:** Confirmed

Formal Management Instructions must have their own workflow.

Ordinary messages do not automatically become formal instructions.

### DEC-062 — Acknowledgement is not completion

**Status:** Confirmed

Acknowledgement confirms that an instruction has been seen.

It does not mean that the recipient agrees with it or has completed the task.

### DEC-063 — One accountable owner

**Status:** Confirmed

Each formal instruction or assigned action must have one accountable owner, even when several people contribute.

### DEC-064 — Management access to operational communications

**Status:** Confirmed

Both General Managers must have access to all operational messaging and groups.

The application must not create hidden operational groups that exclude either General Manager.

### DEC-065 — Original voice recordings

**Status:** Confirmed

Original voice recordings must be retained alongside transcription or translation.

Uncertain translations must be identified rather than silently interpreted as certain.

### DEC-066 — Consolidated daily reporting

**Status:** Confirmed

Each active mission or work group should normally produce one consolidated end-of-day report.

Urgent matters must be reported immediately rather than waiting for the daily report.

### DEC-067 — Noticeboard publishing

**Status:** Confirmed

Only authorised General Management users publish official company noticeboard items.

### DEC-068 — Consistent PDF reporting

**Status:** Confirmed

Reports must use a shared formatting system and consistent visual identity across platforms.

Issued reports must remain identifiable historical documents with version and distribution information.

---

# 11. Dashboard and interface decisions

### DEC-069 — General Management dashboard layout

**Status:** Confirmed

The dashboard will use a hybrid layout:

1. Compact company-wide overview.
2. Immediate attention and exception list.
3. Operational summaries and detailed sections below.

Separate Camp 1 and Camp 2 panels will appear after the company overview.

### DEC-070 — Dashboard priority

**Status:** Confirmed

The dashboard must prioritise unresolved problems, operational risks and decisions requiring management attention.

It must not simply display large volumes of raw information.

### DEC-071 — Personal dashboard customisation

**Status:** Confirmed

Both General Managers may customise their dashboard layouts independently.

Customisation must not alter their underlying company-wide access or hide critical warnings.

### DEC-072 — Picture-led operational interfaces

**Status:** Confirmed

All operational roles except mechanics should receive picture-led interfaces suitable for varying literacy levels.

Mechanics may use a more text-oriented interface.

### DEC-073 — Consistent visual design

**Status:** Confirmed

All modules and platforms must follow one design system.

The established direction is dark green, black, white and muted reddish accents.

Exact colour values remain to be finalised.

### DEC-074 — Language support

**Status:** Confirmed

English and Solomon Islands Pijin are essential.

Chinese and English are required for relevant purchasing workflows.

Important translations, especially safety-related instructions, require competent human review.

---

# 12. Development and deployment decisions

### DEC-075 — Architecture before implementation

**Status:** Confirmed

The shared architecture and core data model must be consolidated before application coding begins.

### DEC-076 — Progressive module development

**Status:** Confirmed

Modules will be developed progressively on top of shared foundations.

The database and business architecture must be designed coherently from the beginning.

### DEC-077 — Existing attendance tools remain untouched

**Status:** Confirmed

Existing attendance scripts, workbooks and payroll tools must not be altered as part of the new system's development.

They remain operational until the new system is complete, tested, reconciled and accepted.

### DEC-078 — Independent operational history

**Status:** Confirmed

The new system will begin its own operational history.

Historical attendance and payroll data will not be migrated as part of the initial transition.

### DEC-079 — Parallel validation

**Status:** Confirmed

The old and new systems may operate in parallel during validation.

The new system must not become authoritative until the relevant modules have passed testing and acceptance.

### DEC-080 — Source-code repository

**Status:** Working decision

A private source-code repository such as GitHub may be used for application code, documentation, database migrations and version history.

It is not a company-data backup system.

No real employee records, payroll data, credentials, encryption keys or confidential company documents may be uploaded.

External repository creation and uploads require explicit approval and review.

### DEC-081 — Documentation and handover

**Status:** Confirmed

The finished system must include technical administration documentation, operational manuals, recovery instructions and role-specific user guides.

The company must be able to maintain and transfer the system without depending permanently on its original developer or administrator.

---

# 13. Deferred decisions and open matters

The following matters must remain visible until resolved:

| ID | Subject | Current position |
|---|---|---|
| OPEN-001 | Full local attachment replication | Complete database replication is confirmed; large media replication policy remains open. |
| OPEN-002 | Final database and backend technology | PostgreSQL and Python are candidates. |
| OPEN-003 | Final desktop and mobile framework | Flutter is a candidate requiring validation. |
| OPEN-004 | Web application architecture | Requires technical assessment. |
| OPEN-005 | Final production server platform | Rocky Linux is preferred but not approved. |
| OPEN-006 | Existing advances and receipts webapp integration | Avoid duplicate entry; integration method undecided. |
| OPEN-007 | Saturday afternoon overtime rule | Requires confirmation. |
| OPEN-008 | Final statutory leave and payroll compliance | Requires legal and accounting validation. |
| OPEN-009 | Exact design-system colour codes and typography | Visual direction confirmed; detailed specification pending. |
| OPEN-010 | Final secure remote-access implementation | Private access required; technology not selected. |

---

# 14. Register maintenance

1. Every decision receives a unique identifier.
2. Decisions must not be silently changed.
3. A changed decision must record the reason, date and replacement decision.
4. Superseded decisions remain in the historical record.
5. Technical proposals must not be labelled confirmed without approval.
6. Cross-module decisions must be reflected in the affected module specifications.
7. Open decisions must also appear in the Open Questions Register.
8. Decisions discovered through field testing must be recorded before implementation changes are made.
9. A decision is not automatically a completed implementation.
10. Final implementation and acceptance must be tracked separately.

---

**End of Decision Register — Version 0.1 Working Draft**


### DEC-082 — Flutter as the shared client framework

**Status:** Working decision

Flutter is the accepted working direction for the standalone CampOps client applications across Linux, macOS, Windows and Android.

The desktop applications must launch as their own software windows with their own navigation and controls. The browser-based web client remains a secondary access option rather than the preferred primary GM interface.

Before the framework is treated as fully validated, the implementation must demonstrate acceptable packaging, updates, performance, offline storage and device integration on all four native client platforms.

**Reason:** A shared client framework should reduce duplicated interface work while preserving one consistent user experience and one backend/business-rule authority.

### DEC-083 — Windows as a first-class desktop platform

**Status:** Confirmed

Windows is an official CampOps desktop target alongside Linux and macOS. It must be considered during architecture, packaging, testing and release planning rather than added as an afterthought.

Android remains the handheld client platform. The existing web client remains available as a secondary access option.

**Reason:** Company and external users may rely on Windows computers, and the platform must not exclude them.
