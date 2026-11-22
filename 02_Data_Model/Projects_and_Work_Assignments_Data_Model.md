# DM-003 — Projects, Work Assignments and Organisational Structure

**Document ID:** DM-003  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Document category:** Data Model  
**Project:** Camp Operations Manager

---

## 1. Purpose

This document defines the logical data model for company projects, organisational assignments, operational teams and workforce allocation.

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

### 2.4 Management retains allocation authority

The data model must support recommendations from Team Leaders and Team Clerks while preserving final workforce and project allocation authority for the General Managers.

The system must not automatically make management decisions simply because data is available.

### 2.5 Preserve project and assignment history

Changes to project plans, responsibilities, workforce allocation and project status must remain traceable.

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

Status changes must record:

- Previous status.
- New status.
- Effective date and time.
- Responsible management person.
- Reason.
- Supporting records where relevant.

A suspended project remains an existing project and must retain its team, history, outstanding work and restart conditions.

### 4.5 Project priority

Project priority must be a management-controlled attribute.

The initial priorities are:

- High.
- Normal.
- Low.

Priority changes must retain history and identify the responsible management person.

Priority is not a substitute for project status or urgency of an individual task.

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

The system must allow the General Managers to change that assignment while preserving history.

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

## 7. Project Plans and Work Breakdown

### 7.1 Project plan entity

Each project may have one or more plans and approved revisions.

The original plan must be retained.

Subsequent revisions must be recorded separately so management can compare the original intention with later approved changes.

### 7.2 Project stages and milestones

The project plan should support identifiable stages and milestones.

Each stage or milestone may contain:

- Reference.
- Description.
- Sequence.
- Responsible person or team.
- Planned start date.
- Planned completion date.
- Current status.
- Dependencies.
- Completion evidence.
- Actual completion date.

Not every small task requires a complicated work breakdown.

The system must allow simple projects to remain simple while supporting larger projects with multiple stages.

### 7.3 Tasks and work activities

Tasks must be identifiable work activities linked to a project or stage.

A task should support:

- Description.
- Responsible person or team.
- Planned dates.
- Priority.
- Current status.
- Required resources.
- Completion information.
- Relevant instructions and reports.

Task completion must not automatically mean the entire project or stage is complete.

### 7.4 Project estimates

Project planning must support estimates for:

- Workforce.
- Labour duration.
- Materials.
- Machinery.
- Transport.
- Contractors.
- Other relevant resources.

Estimated quantities and costs must remain distinguishable from verified actual consumption and expenditure.

### 7.5 Technical planning responsibility

Team Leaders may prepare or revise technical proposals.

The model must preserve:

- Original technical plan.
- Proposed revision.
- Person submitting the proposal.
- Submission date.
- Supporting explanation.
- Management review.
- Approval or rejection.
- Approved revision history.

General Managers retain final authority over project plan changes.

### 7.6 Schedule revisions

The project must distinguish:

- Original target completion date.
- Current approved target date.
- Proposed revised date.
- Actual completion date.

A delay report or proposed new date must not silently change the approved project schedule.

Schedule revisions must retain their reasons and approval history.

### 7.7 Project suspension and resumption

A suspended project must retain:

- Last approved plan.
- Current stage.
- Work already completed.
- Outstanding work.
- Workforce and machinery status.
- Materials received and outstanding.
- Open instructions.
- Safety restrictions.
- Suspension reason.
- Conditions required for resumption.

Resumption must be recorded as a management decision.

The project must not lose its previous team or historical progress when suspended.

---

## 8. Workforce Allocation

### 8.1 Separate workforce allocation entity

Daily and temporary workforce allocations must be represented as identifiable records linked to the employee and project.

The employee's permanent employment record must not be changed merely because daily work allocation changes.

### 8.2 Allocation information

An allocation should support:

- Employee.
- Project or mission.
- Work team.
- Main or temporary assignment.
- Work date.
- Planned start and end time where relevant.
- Actual allocation duration where recorded.
- Allocating management person.
- Relevant Team Leader.
- Assigned Team Clerk where applicable.
- Allocation status.

### 8.3 Daily allocation authority

General Managers retain authority to allocate employees between projects and missions.

Team Leaders and Team Clerks may provide recommendations based on technical requirements, workforce availability and operational circumstances.

The system should support these recommendations without automatically converting them into approved allocations.

### 8.4 Temporary transfers

Employees may be temporarily transferred between projects during the working day.

The model must support:

- Employee.
- Originating project.
- Receiving project.
- Transfer date.
- Transfer time.
- Expected duration.
- Actual duration where known.
- Originating Team Clerk.
- Receiving Team Clerk.
- Agreement or approval status.
- Transfer history.

The receiving Team Clerk must agree to the administrative transfer where the established workflow requires it.

### 8.5 Split-day allocations

An employee may legitimately work on more than one project during the same day.

The data model must support multiple non-overlapping allocation periods.

It must prevent accidental double allocation while allowing legitimate changes and transfers.

### 8.6 Permanent or longer-term reallocation

A longer-term or permanent change in workforce allocation must be recorded as a management decision.

It must not be confused with a short temporary transfer.

### 8.7 Actual work versus planned allocation

The system must distinguish the planned allocation from what actually occurred.

Attendance, reports and transfer records may provide evidence of actual work.

The system must not assume that an employee completed the planned assignment simply because an allocation was created.

---

## 9. Machinery and Resource Allocation to Projects

### 9.1 Machinery assignment

Machinery allocated to a project must reference the central machinery identity.

An assignment should support:

- Machine.
- Project.
- Physical work location.
- Assigned operator where applicable.
- Assignment start and end.
- Responsible management person.
- Operational status.
- Movement history.

### 9.2 Readiness and assignment

Machinery readiness must remain separate from project assignment.

A machine may be assigned to a project but be under repair or unavailable.

The system must not allow a project assignment to override a mechanic's operational restriction.

### 9.3 Shared machinery

A machine may support several projects over time.

The model must preserve the periods of assignment and any temporary movements between locations.

### 9.4 Materials and equipment

Project resource requirements must be distinct from actual stock transactions.

The model must distinguish:

- Estimated project requirement.
- Material request.
- Approved request.
- Actual stock issue.
- Direct delivery.
- Quantity received.
- Quantity consumed where recorded.
- Remaining or returned quantity where applicable.

This allows project estimates to be compared with actual recorded use without treating an estimate as a stock transaction.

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
- Workforce allocation.
- Machinery status.
- Materials requested, received and outstanding.
- Open instructions.
- Delays and problems.
- Safety concerns.
- Latest photographs and reports.
- Supporting documents.
- Acknowledgement by the incoming person.

### 10.3 Handover acknowledgement

The outgoing person should confirm the information being handed over.

The incoming person should review and acknowledge receipt.

Where the outgoing person is unavailable, management must record the reason and arrange the handover.

### 10.4 Historical responsibility

The system must preserve who was responsible for a project at each point in time.

A new Team Clerk or Team Leader must not appear as responsible for work that occurred before their assignment.

### 10.5 Management authority

General Managers retain authority to assign, change or terminate project responsibilities.

The handover record documents the transition; it does not independently grant authority.

---

## 11. Project Progress, Delays and Completion

### 11.1 Progress records

Project progress must be recorded as a sequence of identifiable updates.

A progress record should support:

- Project and stage.
- Reporting person.
- Reporting date and time.
- Work completed.
- Work remaining.
- Current difficulties.
- Relevant workforce and machinery information.
- Photographs.
- Voice recordings.
- Supporting documents.
- Follow-up actions.

Progress updates must not overwrite earlier reports.

### 11.2 Progress estimates

Progress estimates must be distinguishable from verified completion.

The system may support percentage estimates or milestone-based progress, but must not present an unverified estimate as a confirmed measurement.

The reporting person and date must remain identifiable.

### 11.3 Delay records

A delay must be recorded as an identifiable event linked to the affected project, stage or milestone.

The record should support:

- Delay date.
- Reporting person.
- Reason.
- Affected work.
- Expected impact.
- Supporting photographs or recordings.
- Proposed recovery action.
- Proposed revised completion date.
- Management decision.

The original schedule must remain unchanged until an authorised revision is approved.

### 11.4 Weather-related interruption

Weather events must be distinguishable from ordinary project delays.

The model should support:

- Weather-related work interruption.
- Partial work suspension.
- Full project suspension.
- Affected work area.
- Safety concerns.
- Machinery and site protection measures.
- Notification to management.
- Restart conditions.
- Management decision.

A Team Leader may stop unsafe work and take immediate protective action.

Formal project suspension and restart decisions remain with the General Managers.

### 11.5 Project completion

Project completion must be a controlled event.

The completion record should support:

- Completion date.
- Responsible Team Leader.
- Completion report.
- Management verification.
- Outstanding defects or incomplete work.
- Follow-up requirements.
- Supporting photographs and documents.
- Approval or acceptance.
- Final project status.

### 11.6 Project closeout

Project closeout must preserve a complete historical record, including:

- Original project objectives.
- Original plan.
- Approved revisions.
- Initial and revised estimates.
- Recorded actual expenditure.
- Stages and milestones.
- Progress history.
- Photographs and documents.
- Management instructions.
- Delays and decisions.
- Completion report.
- Outstanding defects or follow-up.
- Final responsibility and approval.

Closing a project must not delete its underlying records.

### 11.7 Reopening a completed project

A completed project may require additional work or correction.

The model must support reopening through an authorised management decision.

The system must preserve the original completion event and record the reason for reopening.

A reopened project must retain its previous completion and subsequent work history.

---

## 12. Project Instructions and Management Decisions

### 12.1 Instruction relationships

Management instructions must reference the relevant project, task, person or team.

An instruction may relate to multiple records where appropriate.

The system must preserve the instruction's original identity and history.

### 12.2 Instruction responsibility

Each instruction must have one accountable responsible person at a time.

Other employees may contribute, but responsibility must remain clear.

Reassignment must be an authorised action with a recorded history.

### 12.3 Instruction progress

The instruction record must support:

- Issued.
- Delivered.
- Acknowledged.
- In progress.
- Blocked.
- Clarification requested.
- Completed.
- Cancelled.

Delivery to a device must not be treated as acknowledgement by the responsible person.

Acknowledgement confirms that the instruction has been seen, not necessarily agreed with or completed.

### 12.4 Blocked instructions

When work is blocked, the responsible person should be able to provide an explanation through text, voice or photographs.

The instruction remains open until management decides what action is appropriate.

Possible management actions include clarification, additional resources, revised instructions, reassignment, suspension or cancellation.

### 12.5 Management decisions

Important decisions affecting project scope, resources, schedule, responsibility or suspension must be retained as identifiable decision records.

The system must link decisions to the affected project and any relevant requests, instructions or reports.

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
| Employee | Participates in project work and responsibilities |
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

### 17.2 Assignment validity

Project assignments must reference valid employees and projects.

The system must validate dates and identify conflicting allocations.

Legitimate split-day work and approved transfers must remain possible.

### 17.3 Responsibility history

The system must be able to identify who was responsible for a project or assignment at any particular historical date.

Ending an assignment must not delete its history.

### 17.4 Schedule integrity

The system must distinguish original dates, proposed dates, approved revisions and actual dates.

A proposed change must never silently become an approved schedule change.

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

The detailed database design should be developed in the following order:

1. Project identity and core information.
2. Project locations and geographical records.
3. Camps, departments and operational units.
4. Project teams and responsibilities.
5. Team Leader and Team Clerk assignments.
6. Project stages, milestones and tasks.
7. Workforce allocations and transfers.
8. Machinery and resource assignments.
9. Project plans, estimates and revisions.
10. Progress reports and delays.
11. Suspension, resumption and closeout.
12. Instructions, requests and decisions.
13. Project risks and alerts.
14. Cost classifications and operational costs.
15. Photographs, documents and evidence.
16. Validation, audit history and synchronisation.

The detailed model must be reviewed together with DM-001 and DM-002 before final database implementation.

---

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

The project and work assignment data model will be considered suitable for detailed database design when:

- Every project has one permanent identity.
- Camps, departments, facilities and projects remain distinct entities.
- Projects can operate across multiple camps and locations.
- Team Leaders and Team Clerks have separate, traceable assignments.
- Project teams can change without losing historical responsibility.
- Workforce allocations support daily work and legitimate transfers.
- Split-day allocations are possible without accidental double allocation.
- Planned work is distinguishable from actual work.
- Project plans and approved revisions remain historically available.
- Machinery and stock allocations reference central company records.
- Suspended projects retain their progress and outstanding responsibilities.
- Handover and completion preserve project history.
- Project costs distinguish estimates from verified actuals.
- Photographs and reports retain their original metadata.
- Management retains final authority over project priorities and resource allocation.

---

## 21. Review and Approval

**Document status:** Initial working draft.

This document defines the logical project, organisational assignment and workforce allocation data model for Camp Operations Manager.

It is not a final database schema or implementation specification.

Detailed entities, fields, relationships, validation rules and transaction workflows will be developed during subsequent design.

The model must remain consistent with DM-001, DM-002, ARC-001, SEC-001 and SYNC-001.

Formal approval will follow detailed design and review.

**End of document DM-003.**
