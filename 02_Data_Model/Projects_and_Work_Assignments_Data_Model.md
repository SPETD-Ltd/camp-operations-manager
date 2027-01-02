# DM-003 — Projects, Work Assignments and Organisational Structure

**Document ID:** DM-003  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Document category:** Data Model  
**Project:** Camp Operations Manager

---

## 1. Purpose

This document defines the logical data model for company projects, project-team appointments, organisational relationships and project-level governance. It also defines the project model's relationships with operational planning under DM-020 and workforce planning under DM-019.

The model must allow management to organise work across multiple camps, departments, projects and operating locations while maintaining one coherent company structure.

It must support the actual way the company operates:

- General Managers establish priorities and allocate resources.
- Team Leaders organise and direct technical work.
- Team Clerks coordinate administrative work and report operational requirements.
- Employees may move between projects or temporarily perform different work.
- Machinery and materials may be shared between projects.
- Projects may be suspended, resumed, expanded or completed.
- Management must retain the complete history of project decisions and execution.

This document defines the logical entities and their relationships. Detailed database structures and implementation rules will be developed later.

---

## 2. Core Design Principles

### 2.1 One company, multiple operating locations

The system represents one company operating across multiple camps and work areas.

Camps must not be treated as separate companies or independent database boundaries.

Projects, employees, machinery, departments and support functions may operate across camp boundaries.

### 2.2 Separate project identity from location

A project is an organised body of work, not simply a physical location.

A project may move, expand or operate across several locations without losing its identity.

Physical locations must therefore be represented separately from project records.

### 2.3 Separate organisational structure from project structure

Departments represent company functions.

Projects represent defined work.

Teams represent people organised to perform work.

These concepts must remain separate, even when the same people work together regularly.

### 2.4 Management retains project and workforce decision authority

The data model must support recommendations from Team Leaders and Team Clerks while preserving the General Managers' final authority over project priorities, project-team appointments and company-wide workforce allocation.

Workforce allocation records and workflows are defined in DM-019. This model provides the project context and records project-team appointments.

The system must not automatically make management decisions simply because data is available.

### 2.5 Preserve project and assignment history

Changes to project identity, project-team responsibilities, project lifecycle and project status must remain traceable. Operational plan revisions are governed by DM-020; workforce allocation changes and history are governed by DM-019. This model must preserve project-level history and links to those records.

The system must preserve the original information and record approved changes rather than silently replacing historical records.

---

## 3. Organisational Structure

### 3.1 Company entity

The company is the highest-level organisational entity.

It owns or operates the camps, departments, projects, machinery, stock locations and other business resources represented in the system.

All operating locations belong to the same company unless a future formally approved structural change is made.

### 3.2 Camp entity

A camp represents a physical operating location.

The initial company structure includes Camp 1 and Camp 2.

The camp entity must support:

- Permanent internal identifier.
- Camp reference and name.
- Physical location.
- Description.
- Operational status.
- Facilities and infrastructure references.
- Relevant management and reporting information.

A camp is a physical and operational classification, not a financial entity or independent company.

### 3.3 Department entity

A department represents an ongoing organisational function.

Examples include:

- Administration.
- Security.
- Workshop.
- Transport.
- Construction.
- Operations.
- Warehouse.
- Finance.
- Medical.

Departments may serve one or more camps.

A department may have employees based at one camp while providing services to another.

### 3.4 Department assignments

Employee membership of a department must be represented through dated assignment records.

The model must support:

- Employee.
- Department.
- Assignment start date.
- Assignment end date.
- Position or responsibility where applicable.
- Responsible management person.
- Assignment history.

An employee's department assignment must not determine their daily project allocation automatically.

### 3.5 Operational units and facilities

An operational unit may represent a recognisable part of company operations that is not necessarily a formal department.

Examples include factories or other facilities at Camp 2.

The model must allow such units to be recorded without forcing every operational unit into the departmental hierarchy.

Physical facilities must have their own identities and may be linked to camps, departments and projects.

### 3.6 Flexible organisational growth

The structure must support additional camps, departments, operating units and facilities without changing the permanent identity of existing records.

New organisational structures must be introduced through authorised configuration.

---

## 4. Project Entity

### 4.1 Permanent project identity

Each project must receive a unique internal database identifier and a human-readable project reference.

The identity must remain unchanged throughout the project's life.

A project must not receive a new identity merely because:

- Its Team Leader changes.
- Its Team Clerk changes.
- Its workforce changes.
- Its location expands.
- Its schedule changes.
- Its budget changes.
- It is suspended and later resumed.

### 4.2 Project information

A project record should support:

- Project identifier.
- Project reference.
- Project name.
- Description.
- Objectives.
- Project category.
- Responsible camp or camps.
- Physical location references.
- Responsible department where applicable.
- Management priority.
- Current project status.
- Original planned start date.
- Current approved target completion date.
- Actual completion date.
- Project creation date.
- Creating management user.

### 4.3 Project categories

The system should support configurable project categories.

Examples may include:

- Construction.
- Road and access works.
- Drainage and culverts.
- Infrastructure.
- Facilities.
- Workshop or site improvements.
- Other company projects.

Categories must help reporting and organisation without unnecessarily restricting project activities.

### 4.4 Project status

The initial controlled project statuses are:

- Planned.
- In progress.
- Suspended.
- Completed.
- Abandoned.

The initial lifecycle transition rules are:

- Planned may move to In progress or Abandoned.
- In progress may move to Suspended or Abandoned.
- Suspended may move to In progress or Abandoned.
- Completed may be reopened to In progress only through an authorised management decision with a recorded reason.
- Abandoned is terminal and cannot be reopened through the ordinary status-change workflow.

A project must not be marked Completed until the project completion report, management verification, acceptance and closeout controls have been completed. Completion of an individual task, stage or activity is not sufficient. Until the full project completion workflow exists, the application must block the Completed transition rather than imply that unimplemented checks have been satisfied.

Status changes must record:

- Previous status.
- New status.
- Effective date and time.
- Responsible management person.
- Reason.
- Supporting records where relevant.

Where lifecycle decisions depend on a date-ranged project-team appointment, the effective timestamp must first be interpreted in the operating company's local timezone before comparing its calendar date with the appointment dates. The current development host is configured for Pacific/Guadalcanal. A future company timezone setting in DM-017 must replace reliance on the host timezone when multi-timezone operation is introduced.

Every status change must be retained as an append-only history record. The current status is a summary of the latest effective status event and must not replace or erase earlier events.

A suspended project remains an existing project and must retain its team, history, outstanding work and restart conditions.

### 4.5 Project priority

Project priority must be a management-controlled attribute.

The initial priorities are:

- High.
- Normal.
- Low.

Priority changes must retain history and identify the responsible management person.

Priority is not a substitute for project status or urgency of an individual task.

A new project defaults to Normal priority unless management selects High or Low during creation. Subsequent priority changes must use a controlled management action and retain the previous value, new value, effective date and time, responsible management person and reason. Priority must not be changed through an ordinary project-detail update that bypasses its history.

### 4.6 Project relationships

A project may be associated with:

- One or more camps.
- One or more physical locations.
- One or more departments.
- One or more teams.
- Multiple employees.
- Machinery and vehicles.
- Stock items and materials.
- Contractors.
- Project plans and budgets.
- Instructions and reports.
- Safety records.
- Photographs and documents.
- Management decisions.

All these relationships must reference their central entities rather than duplicating their identities.

Camp/site and department relationships must retain their relationship type and effective dates. A project may involve multiple camps and departments concurrently, including multiple relationships of the same type where operationally required. The model must not assume a single primary camp or a single responsible department unless a later management rule explicitly establishes that restriction. Duplicate overlapping relationships to the same camp/site or department must be prevented.

---

## 5. Project Locations and Geographical Information

### 5.1 Separate location entity

Physical locations must be represented independently from projects and camps.

This allows multiple projects to share a location and a single project to involve multiple work sites.

### 5.2 Location information

A location record should support:

- Internal identifier.
- Location name or reference.
- GPS latitude.
- GPS longitude.
- Physical description.
- Camp association where applicable.
- Access roads.
- Landmarks.
- Site photographs.
- Location status.
- Historical changes.

### 5.3 Project-location relationships

A project may have one or more associated locations.

The relationship must identify the role of each location where useful, such as:

- Main work site.
- Material storage location.
- Access route.
- Supporting facility.
- Secondary work area.

### 5.4 Location verification

Coordinates must be captured or verified by authorised personnel.

The model should retain who recorded or verified the location and when.

### 5.5 Navigation provider

Google Maps will be the initial external navigation provider.

The data model must retain provider-independent geographical coordinates so that a different map provider or future in-app map can be introduced without changing project identities or location records.

---

## 6. Project Teams and Responsibilities

### 6.1 Team entity

A project team represents the employees and assigned responsibilities organised to carry out a particular project or mission.

A team must be linked to its project or mission rather than treated as a permanent independent company structure.

Team composition may change during the project's life.

### 6.2 Team Leader assignment

A Team Leader is an employee assigned technical leadership responsibility for a project or work team.

The assignment must support:

- Employee reference.
- Project or mission.
- Assignment start date.
- Assignment end date.
- Scope of responsibility.
- Assigning General Manager.
- Handover and change history.

A project must have at least one designated Team Leader responsible for technical leadership.

A project may move to **In progress** only when a valid Team Leader appointment covers the effective start date. Team Leader appointment coverage must remain continuous throughout every In progress period; the system must not knowingly permit a gap in technical leadership.

The system must allow the General Managers to change that assignment while preserving history. A change must be completed through a controlled handover or a formal project suspension/resumption process, with the outgoing and incoming responsibility periods retained separately.

### 6.3 Team Clerk assignment

A Team Clerk is an employee assigned administrative and coordination responsibilities for a project or mission where required.

A Team Clerk is not automatically the technical Team Leader or overall project manager.

The model must support:

- Employee reference.
- Assigned project or mission.
- Assignment start date.
- Assignment end date.
- Scope of responsibility.
- Assigning General Manager.
- Handover history.
- Current assignment status.

Not every project must have a Team Clerk.

### 6.4 Team membership

Team membership must be represented through assignment records.

The model must support:

- Employee.
- Project or mission.
- Team or work group.
- Role or responsibility.
- Start and end dates.
- Assigning person.
- Assignment status.
- Relevant notes.

An employee may belong to different project teams at different times.

### 6.5 Multiple responsibilities

An employee may hold more than one operational responsibility where authorised.

For example, a skilled employee may provide technical guidance while also carrying out normal work.

The system must not assume that every responsibility requires a separate permanent job title.

### 6.6 Team changes

Changes to team composition must retain:

- Previous membership.
- New membership.
- Effective dates.
- Responsible management person.
- Reason where appropriate.

Changing a team must not erase its earlier work history.

---

## 7. Operational Plans, Work Breakdown and Scheduling Boundary

DM-003 owns the project identity, project lifecycle and project-level management context. It does not own the detailed operational plan, stage, activity, task or schedule records.

Those records are defined and maintained by **DM-020 — Operational Scheduling, Work Planning and Task Management**.

DM-003 provides DM-020 with the relevant project context, including:

- Permanent project identity.
- Project description and objectives.
- Project lifecycle and status.
- Project priority and management decisions.
- Project locations and camp relationships.
- Project Team Leader and Team Clerk appointments.
- Project-level suspension, resumption and closeout decisions.

DM-020 owns:

- Operational plan records and revisions.
- Work stages, activities and milestones.
- Task records and task dependencies.
- Task accountability and supporting personnel.
- Operational schedules and planned dates.
- Task progress, delays, completion and verification.

Project suspension or resumption remains a project lifecycle decision under DM-003. The operational consequences for plans, schedules and individual tasks must be recorded in DM-020.

DM-003 owns project-level financial estimates and cost governance. DM-020 owns operational plans and the task-, stage- or activity-specific resource requirements, estimated quantities and work-duration estimates needed to execute them. DM-019 owns consolidated workforce demand planning, workforce availability, competency matching and workforce allocations. It uses linked workforce requirements from DM-020 to assess and coordinate supply across projects. The models may reference one another, but must not independently maintain the same operational requirement, plan, task, schedule, allocation or estimate record.

## 8. Workforce Requirements and Allocation Boundary

DM-003 owns project identity, project-level governance and project-team responsibility appointments. It does not own daily or temporary workforce allocation records.

**DM-019 — Workforce Planning, Skills Allocation and Resource Availability** is the authoritative model for:

- Consolidated project workforce demand planning, using task-, stage- and activity-specific requirements linked from DM-020.
- Workforce availability and planning periods.
- Skills and competency matching.
- Proposed, approved and active workforce allocations.
- Daily and temporary allocations.
- Transfers between projects.
- Split-day allocation periods and allocation-conflict checks.
- Allocation changes, corrections and history.
- Workforce shortages and resource conflicts.

DM-003 provides the project context required by DM-019, including project identity, lifecycle and status, priority, locations, and the appointed project Team Leader and Team Clerk.

Project-team appointments under section 6 must remain distinct from workforce allocations under DM-019. Appointment as a Team Leader or Team Clerk does not itself allocate that employee to every work period or task.

Actual attendance and hours worked remain separate from planned workforce allocations. Attendance records must not be treated as a substitute for the allocation and transfer history maintained by DM-019.

## 9. Machinery and Resource Relationships with Projects

### 9.1 Project machinery relationship

A project may require or use one or more machines. The project model must provide the project relationship and reporting context, referencing the central machinery identity and the authoritative machine-assignment record maintained by DM-004.

DM-003 must not create a competing machine-assignment record. The assignment period, physical work location, responsible authority, operator relationship, assignment status and assignment history are governed by DM-004.

### 9.2 Readiness and project relationship

Machinery readiness and technical restrictions remain governed by DM-004.

A machine may be associated with a project but be under repair, restricted or unavailable. The project relationship must not imply that the machine is ready for use.

No project assignment or management instruction may override a mechanic's technical restriction or an applicable safety restriction.

### 9.3 Shared machinery

A machine may support several projects over time. DM-004 must preserve the authoritative assignment periods and any temporary movements between locations.

DM-003 may display or report the machine's relationship to a project using those linked records, without duplicating the assignment history.

### 9.4 Materials and equipment

The project record must link to the operational material and equipment requirements defined in DM-020 and to the relevant request, purchasing and inventory records.

The models must distinguish:

- Planned material and equipment requirements, including estimated quantities, under DM-020.
- Material requests and their approval workflow under the relevant purchasing or inventory model.
- Actual stock issues and direct deliveries recorded by the relevant inventory or receiving workflow.
- Quantities received, consumed, remaining or returned where recorded.

DM-003 provides the project relationship and reporting context. It must not create a competing copy of operational requirement, purchasing-request or stock-transaction records.

This allows project estimates to be compared with verified actual use without treating an estimate as a stock transaction.

### 9.5 Contractors and external resources

Contractors engaged for a project must reference their central contractor identity and engagement record.

Contractor engagement dates, agreed terms, work performed and payment records must remain linked to the relevant project.

---

## 10. Project Handover and Responsibility History

### 10.1 Handover entity

A formal project handover must be recorded when responsibility changes.

This is particularly important when a Team Clerk or Team Leader leaves an assignment.

### 10.2 Handover information

A handover should support:

- Project or mission.
- Outgoing responsible person.
- Incoming responsible person.
- Handover date.
- Current stage and progress.
- Outstanding work.
- Current workforce allocations and outstanding workforce requirements, referenced from DM-019.
- Machinery status.
- Materials requested, received and outstanding.
- Open instructions.
- Delays and problems.
- Safety concerns.
- Latest photographs and reports.
- Supporting documents.
- Acknowledgement by the incoming person.

Where detailed operational records are owned by another model, the handover should reference those authoritative records rather than create competing copies. A point-in-time narrative summary may be retained to explain the position at the moment of transfer.

### 10.3 Handover acknowledgement

The outgoing person should confirm the information being handed over.

The incoming person should review and acknowledge receipt.

The system must retain the acknowledgement time and the management user who recorded each acknowledgement. Where the application cannot yet authenticate the employee directly, this is a management-recorded confirmation and must not be represented as direct employee authentication.

Where the outgoing person is unavailable, management must record the reason and arrange the handover. The incoming person's acknowledgement remains required. The record must distinguish this management override from a handover acknowledged by both parties.

### 10.4 Historical responsibility

The system must preserve who was responsible for a project at each point in time.

A new Team Clerk or Team Leader must not appear as responsible for work that occurred before their assignment.

For a dated handover, the outgoing appointment remains effective through the handover date and the incoming appointment begins on the following day. Both changes and the handover record must be committed as one transaction so that no responsibility gap is introduced.

### 10.5 Management authority

General Managers retain authority to assign, change or terminate project responsibilities.

The handover record documents the transition; it does not independently grant authority.

---

## 11. Project Progress, Delays and Completion

### 11.1 Project-level progress oversight

DM-003 owns the overall project progress position and management oversight.

Detailed operational progress updates must be recorded against the relevant plans, stages, activities or tasks under DM-020. DM-003 may present or retain project-level summaries derived from those records, but must not create a competing copy of the operational progress history.

A project-level progress summary should identify:

- Project.
- Reporting person.
- Reporting date and time.
- Overall project position.
- Significant work completed.
- Significant work remaining.
- Major difficulties or risks.
- Management attention or decisions required.
- References to relevant operational updates and supporting evidence in DM-020.

The underlying operational reports, photographs, voice recordings and task evidence remain governed by DM-020 and their relevant evidence models.

### 11.2 Project progress estimates

Project-level progress estimates must be distinguishable from verified completion.

The system may support percentage estimates or milestone-based summaries, but must not present an unverified estimate as a confirmed measurement.

The reporting person and date must remain identifiable. Verified task and milestone completion must be supported by the records and verification workflow defined in DM-020.

### 11.3 Project-level delays and schedule governance

Detailed delay and interruption events affecting tasks, activities or stages must be recorded under DM-020.

DM-003 must retain the project-level impact and management decision where a delay affects the overall project, its commitments or its approved target completion date.

The project-level record should support:

- Affected project.
- References to the relevant delay records in DM-020.
- Overall impact on project objectives or completion.
- Proposed recovery action.
- Proposed revised project completion date.
- Management decision and approval.
- Effective date of an approved change.

The original project target and its approval history must remain available. A reported delay or proposed revised date must not silently change the approved project target.

### 11.4 Weather-related interruption, suspension and resumption

Operational interruptions affecting particular tasks, activities or work areas must be recorded under DM-020.

DM-003 owns the formal project lifecycle decision where the interruption requires the whole project to be suspended or formally resumed.

The system must distinguish:

- A temporary stop to unsafe work.
- A partial interruption affecting a work area or activity.
- A full project suspension.
- Formal project resumption.

A Team Leader may stop unsafe work and take immediate protective action. This does not itself change the formal project status.

Where a formal project suspension or resumption is required, the General Managers retain decision authority. The project record must preserve:

- Suspension or resumption decision.
- Effective date and time.
- Responsible General Manager.
- Reason and supporting information.
- Conditions required for resumption.
- References to affected operational interruptions and records under DM-020.

The last approved project plan, project team history, completed work and outstanding work must remain reviewable throughout suspension and after resumption.

### 11.5 Project completion

Project completion is a controlled project-level event and is distinct from completion of an individual task, activity or stage under DM-020.

The project completion record should support:

- Completion date.
- Responsible Team Leader at the relevant time.
- Project completion report.
- References to completed and verified operational work.
- Management verification.
- Outstanding defects or incomplete work.
- Follow-up requirements.
- Supporting photographs and documents.
- Approval or acceptance.
- Final project status.

The project must not be marked completed merely because an individual task or stage has been marked complete. Required project-level checks and management acceptance must be completed.

### 11.6 Project closeout

Project closeout must preserve a complete historical record, including:

- Original project identity, objectives and scope.
- Original project-level financial estimate and approved revisions.
- Original operational plan and approved revisions under DM-020.
- Project-level cost information and links to verified source transactions.
- Stages, milestones and task history under DM-020.
- Project progress summaries and references to the underlying operational progress history.
- Photographs, documents and supporting evidence.
- Management instructions and decisions.
- Project-level delays, suspension and resumption decisions.
- Completion report and management acceptance.
- Outstanding defects, follow-up requirements and final responsibility.

Closing a project must not delete its underlying records or the historical records maintained by related models.

### 11.7 Reopening a completed project

A completed project may require additional work or correction.

The model must support reopening through an authorised management decision.

The system must preserve the original completion event and record the reason for reopening.

A reopened project must retain its previous completion, closeout and subsequent work history.

## 12. Project Instructions and Management Decisions

### 12.1 Formal instruction relationships

Formal management instructions are governed by **DM-010 — Communications, Instructions and Reporting**.

DM-010 owns the instruction identity and workflow, including:
- Instruction content and issuing authority.
- Accountable recipient and any assigned team.
- Delivery and acknowledgement.
- Instruction status, progress and blocked reporting.
- Reassignment and changes.
- Completion, verification and instruction history.

DM-003 links formal instructions to the relevant project and preserves the project context. It must not create a duplicate instruction record or instruction-status workflow.

An instruction may reference a project, operational plan, stage, activity, task, workforce allocation or other relevant record.

### 12.2 Project-level management decisions

DM-003 must preserve identifiable management decisions that govern the project itself.

These may include decisions concerning:
- Project approval, priority and scope.
- Project-level objectives and commitments.
- Appointment or replacement of project Team Leaders and Team Clerks.
- Formal project suspension and resumption.
- Project-level target completion commitments.
- Project completion, acceptance, closeout or reopening.
- Project-level financial estimates and cost governance.

A project decision record should identify the affected project, decision maker, decision date, matter considered, decision or outcome, reason, effective date where applicable, and links to relevant proposals, instructions, reports or supporting evidence.

The decision record must preserve the management context and rationale. Where a decision results in a change governed by a dedicated history model, the decision record should reference that authoritative record rather than duplicate its state or workflow. For example, project priority changes remain authoritative in the priority history, and lifecycle changes remain authoritative in the lifecycle history.

The initial decision categories should cover project approval, scope, objectives, team responsibility, priority, lifecycle, target completion, financial estimates, acceptance, closeout, reopening and other project-level matters. Each record must retain the matter considered, decision outcome, reason, decision maker, decision date, optional effective date and any linked-record or supporting-evidence references.

### 12.3 Decisions governed by specialist models

Where a management decision changes a specialist record, the decision and resulting change must be recorded in the authoritative model:
- Operational plan approval, plan revision, task or schedule changes: DM-020.
- Workforce demand planning, allocation, transfer or allocation changes: DM-019.
- Formal instruction content, assignment, acknowledgement and progress: DM-010.

DM-003 may retain the project-level decision context and links to those records, but must not duplicate their detailed workflows.

Original proposals and earlier decisions must remain available for historical review.
---

## 13. Project Risks and Operational Status

### 13.1 Risk status

The system should support a management overview of project condition.

Initial statuses are:

- On Track.
- At Risk.
- Overdue.
- Suspended.
- Completed.

These statuses must be distinguishable from the formal project lifecycle status.

### 13.2 Risk information

A risk record may identify:

- Potential problem.
- Affected stage or objective.
- Likelihood where assessed.
- Potential impact.
- Responsible person.
- Proposed mitigation.
- Review date.
- Current status.

Risk assessments must not be treated as confirmed incidents or failures.

### 13.3 Management alerts

The system should identify significant project exceptions, including:

- Critical delays.
- Unresolved safety concerns.
- Missing machinery.
- Critical material shortages.
- Unacknowledged important instructions.
- Projects with overdue milestones.
- Long-running suspensions.
- Outstanding management decisions.

Alerts must link to the underlying project information.

The system must not automatically change project plans or assign blame merely because an alert is generated.

### 13.4 Historical unresolved issues

Unresolved issues must remain visible until addressed.

The model must preserve their original reporting date and history so that old problems do not disappear simply because newer updates arrive.

---

## 14. Project Costs and Financial Classification

### 14.1 Project financial identity

Each project must have a stable financial reporting identity.

This allows relevant operational costs to be associated with the project even when employees, machinery or materials are shared across several projects.

### 14.2 Estimated costs

The model should support project estimates for:

- Labour.
- Materials.
- Machinery operating costs.
- Transport.
- Contractors.
- Equipment.
- Other relevant expenditure.

Estimates must retain their revision history and approval status.

### 14.3 Actual costs

Where reliable information exists, actual costs should be linked to their source transactions.

Examples include:

- Payroll cost allocations.
- Stock issues.
- Machinery fuel consumption.
- Repairs and spare parts.
- Contractor engagements.
- Recorded purchases and deliveries.

The system must distinguish verified actual amounts from provisional allocations or estimates.

### 14.4 Cost centres

Cost centres must be represented separately from camps and projects.

A project may have one or more cost allocations.

A shared service may incur costs that are later allocated across projects or camps.

The model must support this without creating artificial duplicate projects or camps.

### 14.5 Future financial integration

The project cost model must be extensible for future accounting integration.

The initial operational system must not pretend that estimated or incomplete cost information represents audited financial results.

Full accounting structures will be designed separately.

---

## 15. Project Photographs, Documents and Evidence

### 15.1 Project media

Projects must support photographs, videos, voice recordings and documents through the shared attachment service.

Attachments must retain their original identity and metadata.

### 15.2 Progress photographs

The model should support chronological progress photographs, including:

- Before work.
- During work.
- Completed work.
- Defects or problems.
- Supporting evidence for delays or decisions.

### 15.3 Photograph metadata

Where available, the system should preserve:

- Original capture date and time.
- Upload date and time.
- Photographer or originating device.
- Project and location.
- Description.
- Media type.
- Original file reference.

An old photograph uploaded later from an offline device must not be presented as a newly captured photograph.

### 15.4 Historical evidence

Project photographs and documents must remain linked to their original project and relevant events after completion or archival.

Important evidence must not disappear when a Team Clerk or Team Leader changes.

---

## 16. Relationships with Other Data Entities

The project and work assignment model must integrate with the other central company entities.

| Entity | Relationship with projects |
|---|---|
| Company | Owns and operates all company projects |
| Camp | Identifies physical and operational association |
| Department | Provides organisational responsibility or support |
| Employee | Participates in project-team appointments and operational work; detailed workforce allocations are defined in DM-019 |
| Team | Groups assigned employees |
| Machinery | Provides operational resources |
| Stock item | Represents required and issued materials |
| Storage location | Identifies where project materials are held |
| Supplier | Provides purchased goods or services |
| Contractor | Provides external labour or specialist services |
| Attendance | Records employee attendance on work dates |
| Payroll | Provides relevant labour cost information |
| Instructions | Records management-directed actions |
| Requests | Records resource and operational requirements |
| Reports | Records progress and operational events |
| Safety records | Records hazards, incidents and restrictions |
| Attachments | Stores project photographs, recordings and documents |
| Decisions | Records management approvals and changes |
| Cost centre | Supports financial classification and allocation |

All relationships must reference the appropriate central entity.

The project model must not maintain independent copies of employee, machinery, supplier or stock identities.

---

## 17. Data Integrity and Validation

### 17.1 Project identity

Project references and internal identifiers must be unique.

A project must not receive a new identity simply because its name or status changes.

### 17.2 Project responsibility validity

Project-team appointments must reference valid employees and projects and retain their effective dates and historical changes.

Project-to-camp/site and project-to-department relationships must reference active records belonging to the same company, preserve their effective dates and retain ended relationships as history. A camp/site or department must not be deactivated while it remains linked to a current or future project relationship or active project location.

Before a project enters In progress, the system must verify that a date-valid Team Leader appointment exists and that the recorded appointment sequence does not contain a known future coverage gap. Changes to Team Leader appointments during In progress must preserve continuous coverage through a controlled handover or formal suspension/resumption.

Daily workforce allocation periods, temporary transfers, split-day periods and allocation conflicts are validated under DM-019.

Task responsibility and task assignment history are validated under DM-020.

### 17.3 Responsibility history

The system must be able to identify who was responsible for a project or assignment at any particular historical date.

Ending an assignment must not delete its history.

### 17.4 Project and operational schedule integrity

Project lifecycle dates and management decisions must remain traceable under DM-003.

Operational plan revisions, task dates, schedule changes and actual task dates are governed by DM-020. Original, proposed, approved and actual dates must remain distinguishable.

A proposed operational schedule change must never silently become an approved change.

### 17.5 Resource consistency

Machinery and stock allocation must reference the central machinery and inventory entities.

A project assignment must not automatically imply that a machine is operationally ready or that requested stock has actually been issued.

### 17.6 Transaction integrity

Important operations such as workforce transfers, assignment changes, project closure and handover must be recorded as complete, traceable transactions.

Interrupted operations must not leave partially applied changes.

### 17.7 Offline changes

Project changes made offline must retain their originating device, user and timestamps.

Conflicting changes must follow SYNC-001 rather than being silently overwritten.

---

## 18. Project Data Model Development Sequence

The project-specific design and implementation sequence is:

1. Project identity and core information.
2. Project locations and geographical records.
3. Project relationships with camps, departments and operational units.
4. Project teams and dated responsibilities.
5. Project lifecycle, status, priority and management decisions.
6. Project handover and responsibility history.
7. Project-level suspension, resumption, completion and closeout.
8. Project relationships with operational plans and tasks defined in DM-020.
9. Project relationships with workforce requirements and allocations defined in DM-019.
10. Machinery, material, contractor and other resource relationships.
11. Project progress context, risks, instructions and management reporting.
12. Cost classifications and operational cost relationships.
13. Photographs, documents and evidence.
14. Validation, audit history and synchronisation.

Detailed operational plans, stages, activities, tasks and schedules must be designed under DM-020.

Detailed workforce requirements, allocations, transfers and split-day rules must be designed under DM-019.

The project model must be reviewed together with DM-001, DM-002, DM-019 and DM-020 before final database implementation.

## 19. Outstanding Project Data Model Decisions

The following matters require further detailed design:

1. Exact project, task, stage and milestone database structures.
2. Detailed project and location relationship rules.
3. Formal team membership and responsibility structure.
4. Detailed workforce allocation and transfer validation.
5. Project plan revision and approval workflow.
6. Detailed cost allocation and shared-resource treatment.
7. Project risk assessment fields and escalation rules.
8. Project closure and reopening procedures.
9. Project record and media retention requirements.
10. Detailed reporting and progress measurement methods.
11. Future integration with accounting and financial systems.

These decisions will be developed in the appropriate design documents.

---

## 20. Initial Acceptance Criteria

The project data model will be considered suitable for detailed database design when:

- Every project has one permanent identity.
- Camps, departments, facilities and projects remain distinct entities.
- Projects can operate across multiple camps and locations.
- Team Leaders and Team Clerks have separate, traceable project-team appointments.
- Project teams can change without losing historical responsibility.
- Project lifecycle, suspension, resumption and closeout preserve project history.
- Project-level management decisions and handovers remain traceable.
- Workforce requirements, daily allocations, transfers and split-day periods are defined and validated under DM-019.
- Operational plans, tasks, task accountability and approved schedule revisions are defined and validated under DM-020.
- Planned workforce allocation is distinguishable from actual attendance and task execution.
- Machinery and stock allocations reference central company records.
- Project costs distinguish estimates from verified actuals.
- Photographs and reports retain their original metadata.
- Management retains final authority over project priorities and resource allocation.

The detailed acceptance criteria for workforce planning and operational scheduling are maintained in DM-019 and DM-020 respectively.

## 21. Review and Approval

**Document status:** Initial working draft.

This document defines the logical project, project-team and organisational relationship data model for Camp Operations Manager, including its boundaries with operational planning and workforce allocation.

It is not a final database schema or implementation specification.

Detailed entities, fields, relationships, validation rules and transaction workflows will be developed during subsequent design.

The model must remain consistent with DM-001, DM-002, ARC-001, SEC-001 and SYNC-001.

Formal approval will follow detailed design and review.

**End of document DM-003.**


## Project-location site identity protection — 2 January 2027

A reusable project location's `site_id` is part of its historical identity. Once the location has any project-location assignment history, its site association cannot be changed in place; a new location record must be created for a different site. This prevents existing and historical project assignments from being silently reclassified when a location is edited. Coordinate corrections remain possible and invalidate the previous coordinate verification as before.
