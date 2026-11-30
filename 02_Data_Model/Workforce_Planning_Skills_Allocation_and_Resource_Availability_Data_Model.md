# DM-019 — Workforce Planning, Skills Allocation and Resource Availability Data Model

**Document ID:** DM-019  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Document category:** Data Model  
**Project:** Camp Operations Manager

# Part 1 — Purpose, Workforce Resources and Availability

## 1. Purpose

This document defines the data model for workforce planning, skills allocation and resource availability within Camp Operations Manager.

The purpose is to give management a reliable overview of available personnel and their suitability for planned operational work.

The system must help management answer practical questions:

- Who is available to work?
- Where are employees currently assigned?
- Which projects require additional personnel?
- Which employees have the relevant experience and authorisations?
- Who is already committed to another task?
- Which personnel can be temporarily transferred?
- Are suitable contractors or specialists required?
- What workforce shortages or scheduling conflicts need management attention?

The system must support both short-term daily allocation and longer-term project workforce planning.

It must remain a management support tool. It must not independently decide company priorities or make final workforce allocation decisions.

## 2. Core principles

The workforce planning model must follow these principles:

1. Employee identity remains centralised and permanent under DM-002.
2. Competency and authorisation information comes from DM-018.
3. Project requirements and assignments link to DM-003.
4. Machinery and equipment availability link to DM-004.
5. Workforce availability must reflect actual operational circumstances.
6. Management retains authority over company workforce priorities and allocations.
7. Team Leaders provide technical recommendations and workforce requirements.
8. Team Clerks support administrative coordination and temporary transfers within their delegated authority.
9. Historical assignments and changes must remain traceable.
10. The system must distinguish confirmed information from estimates and recommendations.

The system should avoid unnecessary administrative work. Workforce planning must reflect the way operations actually function.

## 3. Workforce resource categories

The system must support different types of operational resources.

### 3.1 Permanent employees

Permanent employees are identified through the employee master records in DM-002.

Their workforce profiles should reference:

- Employee identity.
- Main occupation.
- Employment status.
- Current camp or normal work location.
- Competencies and experience.
- Operational authorisations.
- Current project assignments.
- Availability and absence information.
- Relevant employment restrictions.

An employee remains the same person in the system when their occupation, assignment or camp changes.

### 3.2 Temporary and casual workers

Temporary and casual workers must be identifiable as workforce resources without automatically being treated as permanent employees.

Their records should include, where applicable:

- Identity.
- Engagement category.
- Engagement dates.
- Occupation or task.
- Competencies and relevant experience.
- Required supervision.
- Current assignment.
- Availability.

Their employment and payment treatment must follow the appropriate employment and financial records.

### 3.3 Contractors and specialist personnel

Contractors and specialist personnel must be represented separately from permanent employee records unless they are also formally employed by the company.

The system should record their availability, engagement period, relevant experience, qualifications, competencies and assignment conditions.

Contractor availability must not be interpreted as guaranteed availability. Confirmation may be required before a project relies on their services.

### 3.4 External service providers

Some operational requirements may involve external service providers rather than individual workforce members.

Where relevant, the system may record the service required, provider, expected availability, engagement period and project dependency.

This must not create an unnecessary full human-resources record for every external supplier.

## 4. Workforce availability

Availability is a time-dependent operational condition.

The system must distinguish an employee's general employment status from their actual availability for a particular period or assignment.

An active employee is not necessarily available for a new assignment.

Availability may be affected by:

- Approved leave.
- Sick leave.
- Unexplained absence.
- Existing project allocation.
- Temporary transfer.
- Training.
- Supervised practical work.
- Restricted duties.
- Safety-related suspension.
- Other management-approved commitments.

The system should use the authoritative records from the relevant modules rather than requiring users to enter the same information again.

### 4.1 Availability status

The initial proposed availability classifications are:

- Available.
- Assigned.
- Partially assigned.
- Temporarily unavailable.
- On approved leave.
- Sick.
- Under training or supervision.
- Restricted.
- Awaiting confirmation.
- Not available.

The detailed status definitions and transitions will be established during technical design.

### 4.2 Partial availability

The system must support employees who can work on more than one project or task during a working day.

For example, an employee may spend the morning on one project and the afternoon on another.

The system must record the relevant time or work allocation without treating the employee as fully available for both assignments simultaneously.

### 4.3 Availability uncertainty

Where information is incomplete, the system must show that availability is unconfirmed.

It must not assume that a person is available simply because no absence or assignment has been entered.

Management must be able to distinguish confirmed availability from an unverified assumption.

## 5. Workforce planning periods

The system should support planning at several levels:

- Immediate operational allocation.
- Daily workforce planning.
- Weekly planning.
- Fortnightly planning.
- Project-stage planning.
- Longer-term workforce forecasting.

Daily planning should reflect actual attendance and operational changes.

Longer-term planning should use estimates and expected availability, clearly identified as provisional.

A forecast must not be confused with a confirmed workforce allocation.

## 6. Workforce resource profile

Each workforce resource should have a consolidated planning profile.

For employees, the profile must reference the employee identity and relevant records already maintained elsewhere in the system.

The profile should bring together:

- Person or organisation identity.
- Resource category.
- Main occupation or service.
- Relevant competencies.
- Qualifications and authorisations.
- Current and planned assignments.
- Availability.
- Restrictions.
- Engagement dates where applicable.
- Relevant assignment history.

The profile is a consolidated view of linked information, not a second independent employee or contractor database.

## 7. Workforce planning records

A workforce planning record represents the consolidated assessment of workforce demand and availability for a defined planning period, camp, site or group of projects. It may draw on workforce requirements defined for specific plans, stages, activities and tasks in DM-020. It must reference those operational requirements rather than maintain a competing task-level requirement breakdown.

The system should support a workforce planning record containing:

- Planning period.
- Camp or site.
- Project or operational activity.
- Required occupations or skills.
- Estimated number of personnel.
- Required competency and authorisation levels.
- Expected duration.
- Priority.
- Responsible Team Leader or department.
- Planning status.
- Management comments.
- Date created and last updated.

Planning records must distinguish estimated requirements from approved allocations.

Changes must preserve the original plan and record subsequent revisions.

**End of Part 1 of 4**

# Part 2 — Project Requirements, Skills Matching and Workforce Allocation

## 8. Project workforce demand

DM-019 records and coordinates the consolidated workforce demand for projects and planning periods. The detailed operational requirement for personnel on a particular plan, stage, activity or task is defined in DM-020 and should be referenced rather than recreated here.

Project-level workforce demand must be linked to the project record in DM-003 and, where applicable, to the originating operational plan, stage, activity or task in DM-020.

A consolidated workforce demand record may include:

- Required occupation or trade.
- Number of personnel.
- Required competencies.
- Required qualifications or authorisations.
- Required experience.
- Expected working period.
- Expected hours or allocation.
- Work location.
- References to the relevant operational plan, stage, activity or task in DM-020.
- Required supervision.
- Priority and urgency.

Requirements may be established during initial project planning or added when operational conditions change.

Where the requirement originates from an operational task, DM-019 must reference the current task-specific workforce requirement version maintained by DM-020. Consolidated demand may aggregate several task requirements for a project, camp, site or planning period, but must preserve links to the originating records and must not overwrite their headcount, competency, authorisation, supervision or date requirements.

The initial backend demand report is a read-only projection of current DM-020 requirement versions. It accepts a planning date window and optional project filter, applies requirement dates in preference to task planned dates, and returns source-linked requirement entries with project-level totals. Requirements with neither an effective start nor end date are reported separately as unscheduled rather than being assumed to fall inside the selected period. Historical superseded versions are excluded.

The reported headcount total is the sum of included task-requirement headcounts. It is not a count of distinct employees, a daily peak, or an approved allocation. Estimated person-hours are calculated only where the source requirement contains an hours-per-person estimate. Availability, suitability matching and allocation decisions remain separate DM-019 capabilities and are not inferred by this report.

The system must allow Team Leaders to propose changes to workforce requirements.

Management retains final authority over company-wide priorities and allocation decisions.

## 9. Skills and competency matching

The system should compare project requirements with available workforce competency information maintained under DM-018.

Matching should consider more than job titles.

Relevant factors include:

- Demonstrated practical competence.
- Experience with the specific activity.
- Relevant qualifications.
- Current operational authorisations.
- Restrictions or supervision requirements.
- Previous experience in similar conditions.
- Current availability.
- Existing commitments.

For machinery operators, the system must consider machine-specific competence and authorisation.

Experience with one manufacturer or machine model must not automatically be treated as proof of competence or authorisation on another.

### 9.1 Matching results

The system may classify potential matches as:

- Suitable based on recorded information.
- Suitable subject to supervision.
- Potentially suitable — further assessment required.
- Qualification or authorisation verification required.
- Not currently suitable.
- Availability unconfirmed.

These results are advisory.

A computer-generated match must not automatically approve an employee for an assignment or grant an authorisation.

### 9.2 Practical performance and management judgement

Competency matching must take account of practical experience and demonstrated performance.

Formal qualifications alone are insufficient to establish suitability for every operational task.

Management and Team Leaders must be able to consider relevant practical observations, quality of work, reliability, productivity and experience under difficult conditions.

The system should provide useful information without replacing professional judgement.

## 10. Workforce allocation

A workforce allocation is a recorded decision assigning a person or resource to a project, activity or operational responsibility.

The allocation record should include:

- Person or resource.
- Project or activity.
- Camp or work location.
- Assigned occupation or task.
- Responsible Team Leader.
- Assigned Team Clerk where applicable.
- Work date or applicable planning period.
- Planned start date and expected end date.
- Planned working period or time allocation.
- Actual effective start/end or duration where recorded.
- Relevant competency and authorisation requirements.
- Allocation status.
- Person making or approving the allocation.
- Reason or management instruction where relevant.

The system must distinguish planned, proposed, approved, active, completed and cancelled allocations.

An allocation must not silently replace or erase a previous assignment.

### 10.1 Management authority

The General Managers retain authority over workforce allocation and company priorities.

The system must support their ability to:

- Allocate personnel to projects.
- Change project priorities.
- Approve transfers.
- Resolve competing workforce requirements.
- Reassign personnel when operational circumstances change.
- Approve exceptional or temporary arrangements.

Both General Managers must have the appropriate company-wide visibility and management authority in accordance with DM-016.

### 10.2 Team Leader recommendations

Team Leaders should be able to:

- Identify required personnel.
- Recommend suitable employees.
- Explain technical requirements.
- Report shortages.
- Propose changes to workforce allocation.
- Identify the operational consequences of insufficient staffing.

These recommendations inform management decisions but do not independently establish company-wide workforce priorities.

### 10.3 Team Clerk responsibilities

Team Clerks support administrative coordination within their assigned projects or missions.

Their responsibilities may include:

- Recording daily workforce movements.
- Confirming personnel assigned to their mission.
- Recording temporary transfers.
- Coordinating agreed exchanges with another Team Clerk.
- Reporting unexpected absences or shortages.
- Updating management on actual workforce availability.

A Team Clerk does not acquire general authority to permanently reallocate employees between projects.

## 11. Temporary transfers between projects

The system must support practical temporary workforce transfers without creating unnecessary management bureaucracy.

Where two projects require a temporary exchange of personnel, the relevant Team Clerks may coordinate the transfer with the agreement of the receiving Team Clerk, within the authority delegated to them.

The record should include:

- Employee identity.
- Originating project.
- Receiving project.
- Date and time of transfer.
- Expected duration.
- Originating Team Clerk.
- Receiving Team Clerk.
- Agreement or acknowledgement.
- Actual return or transfer completion.

This allows short-term operational flexibility while maintaining accountability.

### 11.1 Transfer limits

Temporary transfers must not:

- Create simultaneous conflicting allocations.
- Override employee restrictions.
- Circumvent required machinery or activity authorisations.
- Become an undocumented permanent reassignment.
- Override a management instruction.

Longer-term or permanent changes must be referred to management.

### 11.2 Split-day assignments

An employee may legitimately work on different projects during one day.

The system must support separate time periods or work allocations.

It must preserve the actual work performed and avoid counting the same working hours twice.

## 12. Workforce shortages and resource conflicts

The system should identify where workforce requirements cannot be met.

Examples include:

- Insufficient available personnel.
- Missing specialist skills.
- Required operator not authorised for the assigned machine.
- Employees committed to competing projects.
- Unexpected absences.
- Contractor availability not confirmed.
- Required supervision unavailable.

A shortage report should identify:

- Project affected.
- Required resource.
- Available resource.
- Shortfall.
- Operational consequence.
- Required date.
- Suggested alternatives, where known.

The system may suggest possible solutions, such as temporary transfers, revised sequencing, additional training or external specialists.

It must not independently change project priorities or move personnel.

Management decides the appropriate response.

## 13. Allocation changes and history

All meaningful allocation changes must be traceable.

The system should retain:

- Original allocation.
- Revised allocation.
- Effective date and time.
- Person making the change.
- Approval where required.
- Reason for the change.
- Projects affected.
- Relevant notifications or acknowledgements.

Previous allocations must remain available for operational review and reporting.

A correction to an erroneous allocation must preserve the original record and identify the correction.

**End of Part 2 of 4**
# Part 3 — Machinery, Contractors, Scheduling and Operational Coordination

## 14. Workforce and machinery coordination

Workforce planning must consider machinery availability and operator suitability together.

A project may have sufficient personnel but still be unable to proceed because the required machinery is unavailable or no suitably authorised operator is available.

The system must link workforce planning to machinery and equipment records in DM-004.

Relevant information includes:

- Required machinery.
- Machine availability.
- Current machine location.
- Planned project assignment.
- Operator availability.
- Operator competence and authorisation.
- Maintenance or repair status.
- Expected return to service.
- Transport or movement requirements.

### 14.1 Machine and operator matching

The system should help identify suitable combinations of machine and operator.

It must distinguish:

- Machine technical capability.
- Operator experience.
- Demonstrated operator competence.
- Formal company authorisation.
- Current operational assignment.

A suitable machine does not automatically mean that every available operator can use it.

Likewise, an experienced operator may not be available or authorised for a particular machine.

### 14.2 Machine continuity and operator preference

Where practical, the system should preserve the normal working relationship between operators and their preferred or regularly assigned machines.

The user may decide to rotate operators or change machine assignments when operationally necessary.

The system should retain the normal machine relationship and record temporary changes, including their reasons.

This supports continuity without preventing management from making operational changes.

### 14.3 Machinery shortages

Where machinery becomes unavailable, the system should identify affected workforce allocations and project requirements.

It should help management understand:

- Which operators are affected.
- Which projects may be delayed.
- Whether alternative machinery is available.
- Whether another suitably authorised operator is available.
- Whether work can be resequenced.

It must not automatically transfer machinery or personnel to another project.

## 15. Training and supervised workforce development

Workforce planning must recognise that employees may be developing new skills.

Training and competency information must link to DM-018.

The system should allow management to identify:

- Employees requiring training.
- Available experienced supervisors.
- Suitable supervised assignments.
- Skills required for future projects.
- Training progression.
- Outstanding assessments.
- Restrictions on independent work.

A trainee may be included in workforce planning, but must not be counted as an independently qualified resource for an activity they are not yet authorised to perform.

### 15.1 Supervised assignments

Where direct supervision is required, the experienced authorised person must remain physically present throughout the supervised operation.

The allocation must identify:

- Trainee.
- Supervisor.
- Activity or machine.
- Project.
- Supervision period.
- Applicable restrictions.
- Training objective.

The supervisor remains accountable for the supervised operation.

Completion of training hours or repeated supervised assignments must not automatically grant independent authorisation.

Only the appropriate authorised management personnel may approve independent operation.

## 16. Contractor and specialist workforce planning

The system must support planning involving external contractors and specialist personnel.

Examples include:

- Specialist machinery operators.
- Grader operators.
- External mechanics.
- Construction specialists.
- Technical consultants.
- Temporary specialist crews.

Contractor records must remain separate from permanent employee identity and payroll records unless a formal employment relationship exists.

### 16.1 Contractor requirements

A contractor requirement may contain:

- Required specialist activity.
- Expected experience.
- Required qualifications.
- Required machinery or equipment.
- Project location.
- Expected engagement period.
- Availability confirmation.
- Agreed rate or payment arrangement, where relevant.
- Responsible management contact.

### 16.2 Contractor availability

The system should distinguish:

- Potential contractor identified.
- Contacted.
- Availability requested.
- Availability confirmed.
- Engagement proposed.
- Engagement approved.
- Active engagement.
- Completed engagement.
- Cancelled engagement.

An informal discussion must not be treated as a confirmed booking or approved engagement.

### 16.3 Contractor performance history

Where appropriate, management may retain relevant records of:

- Work performed.
- Project assignments.
- Technical competence.
- Reliability.
- Quality of work.
- Compliance with safety requirements.
- Management feedback.
- Previous engagement history.

Reputation, personal recommendations and verified qualifications must remain distinguishable.

## 17. Daily workforce coordination

The system should provide a practical daily view of workforce allocation.

Management should be able to see:

- Employees expected to be available.
- Actual attendance once recorded.
- Current project assignments.
- Unallocated personnel.
- Partial-day allocations.
- Temporary transfers.
- Training and supervised assignments.
- Unexpected absences.
- Outstanding workforce requirements.

The daily view must distinguish expected availability from confirmed attendance.

It must not display unconfirmed attendance as fact.

### 17.1 Changes during the working day

Operational circumstances can change after the morning allocation.

The system must support recording:

- Emergency reassignment.
- Temporary project transfer.
- Machinery breakdown affecting personnel.
- Weather-related work stoppage.
- Safety-related work stoppage.
- Unexpected absence.
- Additional workforce requirements.

The record should identify who initiated or authorised the change and when it took effect.

### 17.2 Communication of changes

Where a change affects a Team Leader or Team Clerk, the system should provide an appropriate notification or management instruction.

Important changes must be acknowledged where required.

Delivery of a message to a device must not be treated as acknowledgement by the intended recipient.

The communication and instruction rules defined in DM-010 and DM-015 apply.

## 18. Workforce scheduling and project sequencing

The system should help management compare workforce availability with planned project stages.

A project may require different combinations of personnel at different times.

For example:

- Site preparation may require operators and general labour.
- Construction may require carpenters and builders.
- Machinery maintenance may require mechanics.
- Specialist work may require external contractors.
- Completion work may require inspection and finishing skills.

The system should support planned start and end dates for workforce requirements.

It should identify conflicts where the same personnel are required by multiple projects during overlapping periods.

### 18.1 Scheduling recommendations

The system may suggest alternative workforce arrangements based on:

- Available personnel.
- Competencies.
- Authorisations.
- Existing allocations.
- Project priority.
- Expected duration.
- Machinery availability.
- Supervision requirements.

Recommendations must be transparent enough for management to understand their basis.

They must remain suggestions until management approves the allocation.

### 18.2 Changes to project schedules

A revised project schedule may affect workforce requirements and allocations.

The system should identify the affected records and allow management to review the consequences before approving changes.

Original and revised operational plan dates and their approval history remain traceable under DM-020. Workforce allocation changes and their effective periods remain traceable under DM-019. Project lifecycle dates and project-level management decisions remain under DM-003.

**End of Part 3 of 4**
# Part 4 — Reporting, Governance, Data Relationships and Implementation Requirements

## 19. Workforce planning reports and dashboards

The system must provide management with a clear overview of workforce availability, allocations and resource requirements.

The objective is to support practical decisions without creating unnecessary reporting work.

### 19.1 Management workforce overview

The management dashboard should provide access to:

- Total active workforce.
- Workforce by camp or site.
- Workforce by occupation.
- Personnel currently assigned to projects.
- Available and unallocated personnel.
- Temporary transfers.
- Employees unavailable or absent.
- Personnel under training or supervision.
- Contractors and specialist personnel.
- Outstanding workforce requirements.
- Significant workforce shortages.
- Conflicting project requirements.

Figures must distinguish confirmed records from estimates and unverified information.

### 19.2 Project workforce overview

Each project should provide an overview of:

- Planned workforce requirements.
- Actual assigned personnel.
- Required occupations and skills.
- Outstanding personnel requirements.
- Operator and machinery coordination.
- Supervision requirements.
- Temporary transfers.
- Workforce-related delays or constraints.

The project view should allow authorised users to open the underlying employee, competency, assignment and machinery records.

### 19.3 Workforce planning reports

The system should support reports covering:

- Workforce distribution.
- Occupation and skill availability.
- Project workforce requirements.
- Employee allocation history.
- Temporary transfers.
- Workforce shortages.
- Contractor engagement.
- Training and supervised assignments.
- Unavailable or restricted personnel.
- Planned versus actual workforce allocation.

Reports must respect the access permissions defined in DM-016.

## 20. Data relationships with other models

DM-019 depends on and integrates with the following data models.

### 20.1 Core data model — DM-001

Provides common identities, organisational structures, sites, camps and relationships.

### 20.2 Employee and employment — DM-002

Provides permanent employee identity, employment status, occupation and employment history.

Workforce planning must reference these records rather than duplicate them.

### 20.3 Projects and work assignments — DM-003

Provides project identity, lifecycle and status, priorities, project locations, project-team structure, dated Team Leader and Team Clerk appointments, project-level management decisions and project history.

DM-019 references these project records but owns consolidated workforce demand planning, workforce availability, skills matching, workforce allocations, temporary transfers, split-day allocation periods and allocation history.

Task-, stage- and activity-specific workforce requirements within operational plans are defined by DM-020 and linked into DM-019 for consolidated demand assessment and allocation planning. Operational plans, stages, activities, tasks and schedules remain owned by DM-020, not DM-003 or DM-019.

### 20.4 Machinery and maintenance — DM-004

Provides machine identity, availability, location, maintenance status and assignment information.

### 20.5 Health, safety and incident management — DM-008

Provides relevant safety restrictions and operational limitations.

Restricted medical information must not be exposed through ordinary workforce planning screens.

### 20.6 Communications and instructions — DM-010

Provides management instructions, requests, acknowledgements and operational communications.

### 20.7 Documents and attachments — DM-014

Provides supporting documents, photographs and other evidence.

### 20.8 Notifications and events — DM-015

Provides alerts and notifications relating to workforce shortages, changes and planning events.

### 20.9 User accounts and permissions — DM-016

Controls who may view, propose, approve or modify workforce planning records.

### 20.10 Configuration and business rules — DM-017

Provides configurable reference data, scheduling rules, working periods, allocation rules and other applicable settings.

### 20.11 Training and competency — DM-018

Provides competency, experience, qualifications, training and operational authorisations.

Training programme sessions and recorded supervised-work periods may inform time-bound workforce commitments once the planning integration is implemented. Enrolment alone is not proof of attendance, and training participation or supervised hours must not be treated as independent competence or authorisation. Workforce planning must use the authoritative DM-018 evidence when assessing potential suitability and availability, without duplicating those records.

## 21. Data integrity and audit requirements

Workforce planning decisions can affect project delivery, employee responsibilities and company resources.

The system must maintain an accurate history.

It must:

- Preserve original allocations.
- Record subsequent changes.
- Identify the person making each change.
- Record approvals where required.
- Retain transfer and acknowledgement history.
- Distinguish planned from actual work.
- Avoid duplicate or conflicting allocations.
- Preserve historical project assignments.
- Record the reason for significant changes.
- Restrict sensitive information appropriately.

A correction must not silently erase the original record.

The system must not automatically treat an absence, restriction or missing record as evidence of misconduct or poor performance.

## 22. Offline operation and synchronisation

Workforce planning must support offline operation across authorised desktop and mobile devices.

Users may need to record:

- Daily allocation changes.
- Temporary transfers.
- Workforce shortages.
- Attendance-related updates.
- Project requirements.
- Contractor availability.
- Supervised assignments.
- Management recommendations.

The system must record the originating user, device and relevant event time.

Where two offline devices make conflicting changes, the system must preserve both records and apply the appropriate approval and conflict-resolution workflow.

It must not silently overwrite an approved management allocation.

Critical allocation changes must be clearly identified as pending synchronisation until they reach the authoritative system.

## 23. Security and access control

Workforce information must be available according to operational responsibility.

General Managers have company-wide management visibility and authority.

Team Leaders should see the workforce information necessary to manage their assigned projects and make technical recommendations.

Team Clerks should see and update the information necessary for their assigned administrative responsibilities.

Other roles should receive only the access necessary for their duties.

Sensitive employee, medical, payroll and disciplinary information must remain subject to the separate restrictions defined in the relevant data models.

Technical administration must not automatically grant unrestricted business-data access.

All significant workforce allocation and approval actions must be auditable.

## 24. Implementation requirements

The initial implementation must support:

1. Consolidated workforce resource profiles.
2. Employee, temporary worker and contractor categories.
3. Availability information.
4. Project workforce requirements.
5. Competency and authorisation matching.
6. Proposed and approved workforce allocations.
7. Temporary transfers between projects.
8. Split-day assignments.
9. Workforce shortage identification.
10. Machinery and operator coordination.
11. Training and supervised assignments.
12. Contractor and specialist availability.
13. Daily workforce coordination.
14. Project scheduling and workforce forecasting.
15. Management approval and allocation history.
16. Workforce reports and dashboards.
17. Offline recording and synchronisation.
18. Role-based access and audit history.

The detailed database schema, scheduling interface and allocation workflows will be defined during technical design.

### 24.1 Initial backend implementation

The first DM-019 backend slice provides a read-only consolidated demand report at:

`GET /api/v1/companies/{company_id}/workforce/demand`

The report requires a planning start and end date and may be filtered to one project. It consumes only current, non-superseded DM-020 task workforce requirement versions and excludes requirements belonging to completed, verified or cancelled tasks and completed or abandoned projects.

For each requirement, the report retains its source requirement ID and version, project and task identity/status, location and site where recorded, position, competency and authorisation definitions, supervision requirement, experience threshold, effective dates and estimate fields. Each effective date identifies whether it came from the requirement or the task plan.

Requirements with no effective dates are kept in a separate unscheduled collection. Project-scoped access is enforced through the dedicated `workforce_demand.read` permission and exact project scope. The initial report does not create a stored planning cycle, employee availability record, suitability match or workforce allocation.

This is a read-only projection, not a substitute for the authoritative DM-020 requirement records. Future workforce planning and allocation workflows must preserve that ownership boundary.

## 25. Open design matters

The following matters require further review:

- Final workforce availability classifications.
- Detailed scheduling and time-allocation rules.
- Treatment of temporary and casual workers.
- Contractor availability confirmation.
- Rules for recurring assignments.
- Workforce forecasting periods.
- Detailed conflict-resolution workflows.
- Notifications for allocation changes.
- Reporting requirements for different management roles.
- Any applicable employment or industry-specific requirements.

These matters should be resolved before the relevant implementation stages.

## 26. Completion criteria

The model will be considered sufficiently defined for technical design when:

- Workforce resources can be identified without duplicating employee records.
- Availability can be distinguished from employment status.
- Project workforce requirements can be recorded.
- Skills and authorisations can be considered during planning.
- Management can approve and change workforce allocations.
- Temporary transfers can be recorded and tracked.
- Split-day work can be represented accurately.
- Machinery and operator availability can be considered together.
- Contractor and specialist resources can be included.
- Training and supervised work can be planned.
- Conflicts and shortages can be identified.
- Historical decisions remain traceable.
- Offline operation and synchronisation are supported.
- Access and approval rules are consistently enforced.

---

**End of Part 4 of 4**

**Document:** DM-019 — Workforce Planning, Skills Allocation and Resource Availability Data Model  
**Document ID:** DM-019  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Completion:** All four parts drafted; subject to future technical review and formal approval.
