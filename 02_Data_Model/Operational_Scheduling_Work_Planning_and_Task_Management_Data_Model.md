# DM-020 — Operational Scheduling, Work Planning and Task Management Data Model

**Document ID:** DM-020  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Document category:** Data Model  
**Project:** Camp Operations Manager

# Part 1 — Purpose, Operational Plans and Work Structure

## 1. Purpose

This document defines the data model for operational scheduling, work planning and task management within Camp Operations Manager.

Its purpose is to connect management objectives and project plans to actual operational work.

The system must allow management to define what needs to be accomplished, establish priorities, organise the work, allocate resources and monitor progress.

It must also provide a reliable history of instructions, decisions, changes, interruptions and completed work.

The system should answer practical questions:

- What work needs to be done?
- Why is it required?
- Where must it take place?
- Who is responsible?
- What resources are required?
- When should it start and finish?
- What has actually been completed?
- What remains outstanding?
- What is preventing progress?
- Has management approved any changes?

The system must remain practical for field operations and must not impose unnecessary administrative procedures.

## 2. Core principles

Operational scheduling and task management must follow these principles:

1. Management establishes company and project priorities.
2. Projects provide the organisational framework for planned work.
3. Team Leaders coordinate technical execution within their responsibilities.
4. Team Clerks provide administrative coordination and reporting.
5. Employees and contractors perform assigned work within their competence and authorisations.
6. Machinery and material requirements must be considered during planning.
7. Original plans and approved changes must remain traceable.
8. Actual progress must be distinguishable from estimates and forecasts.
9. Operational delays must be recorded without automatically assigning blame.
10. Safety-related work stoppages must be respected and recorded.
11. The system assists management but does not independently make company decisions.
12. Work must remain manageable when connectivity is unavailable.

## 3. Relationship between projects, plans and tasks

The system must distinguish three related concepts.

### 3.1 Project

A project represents an authorised body of work with an objective, location, responsible management structure and overall status.

Project records are defined in DM-003.

A project may contain several stages, activities, milestones and individual tasks.

### 3.2 Operational work plan

An operational work plan describes how a project or operational activity is expected to proceed.

It may include:

- Work stages.
- Activities.
- Sequence and dependencies.
- Expected dates.
- Workforce requirements.
- Machinery requirements.
- Material requirements.
- Responsible personnel.
- Milestones.
- Estimated duration.
- Completion criteria.

The plan provides an organised view of intended work.

It is not itself proof that the work has been performed.

### 3.3 Task

A task represents a defined piece of work that must be carried out.

A task should have a clear objective, location, responsible person or team, and an understandable completion condition.

Tasks may be created from an approved project plan, a management instruction, an operational requirement or an identified problem.

A task may be small and routine or form part of a larger project activity.

## 4. Operational work hierarchy

The system should support a flexible hierarchy:

- Project or operational activity.
- Work stage.
- Activity.
- Task.
- Individual work assignment or action.

Not every task requires every level.

The system must avoid forcing small jobs into an unnecessarily complicated structure.

For example, a project may have several construction stages, each containing activities and individual tasks.

A simple maintenance job may require only one task linked to the relevant machine and work location.

### 4.1 Work stages

A stage represents a significant phase of a project or operation.

Examples include:

- Site preparation.
- Access construction.
- Land preparation.
- Infrastructure installation.
- Construction.
- Inspection.
- Completion.

Each stage should support:
- Stage reference, name and description.
- Sequence within the plan.
- Responsible person or team.
- Planned start and completion dates.
- Current status.
- Dependencies on other stages or activities.
- Completion conditions and supporting evidence.
- Actual completion date where recorded.

A stage may contain milestones, activities and tasks. Completion of a stage must not be inferred solely from the completion of one task.

Stage dates, location and responsible employee must be consistent with the parent plan revision. A stage may use the plan's default location or identify a more specific project location assigned for the planned period.

### 4.2 Activities

An activity represents a defined operational operation or group of related tasks.

It may involve several employees, machines and materials.

Activities should be linked to the relevant project and work stage where applicable. An activity may remain directly under the plan revision when a formal stage structure would add unnecessary complexity.

An activity should retain its expected outcome, sequence, planned dates, estimated duration, responsible person where applicable, work location and completion criteria.

### 4.3 Milestones

A milestone represents a significant planned or achieved point in the operational plan.

A milestone should support:
- Milestone reference and description.
- Sequence or position in the plan.
- Responsible person or team where applicable.
- Planned date.
- Dependencies where applicable.
- Current status.
- Completion evidence.
- Actual completion date where recorded.

A milestone may mark a decision, delivery, inspection, stage boundary or other significant event. It does not replace the underlying task records. Where a milestone is linked to an activity within a stage, its stage relationship must match the activity's stage.

### 4.4 Tasks

Tasks should be sufficiently specific to establish what must be done and how completion will be recognised.

The system should avoid vague descriptions such as "continue work" where a more useful description is possible.

However, it must not require excessive detail for familiar routine activities.

## 5. Operational plan records

An operational plan should contain:

- Plan identification.
- Project or operational activity.
- Plan title and description.
- Objective.
- Location.
- Responsible management authority.
- Responsible Team Leader where applicable.
- Planned start and completion dates.
- Work stages and activities.
- Expected workforce requirements.
- Machinery and equipment requirements.
- Material requirements.
- Dependencies.
- Milestones.
- Priority.
- Estimated duration.
- Current plan status.
- Creation and revision history.

The plan must identify whether it is a proposal, draft, approved plan, active plan, suspended plan or completed plan.

Only authorised management personnel may approve changes to company priorities and approved operational plans.

### 5.1 Plan identity and revision history

A plan has a permanent identity within its project. Its code must be unique within that project.

The plan content is stored as numbered revisions. Each revision must preserve its title, description, objective, location, responsible Team Leader appointment where applicable, planned start and completion dates, estimated duration, priority, author and reason for the revision.

The initial revision workflow uses these states:

- Draft.
- Proposed.
- Approved.
- Rejected.

A draft may be edited by an authorised proposer. Submission makes that revision read-only. Management must approve or reject the submitted revision with a recorded reason. Rejected revisions remain in history. A new revision may be created only after the latest revision has received a decision.

Where several revisions have been approved, the latest approved revision number is the current approved plan. An unapproved later draft or proposal does not replace the current approved plan.

The responsible Team Leader reference, when supplied, must be a valid Team Leader appointment for the project and must cover the planned start date. A selected project location must be active and assigned to the project for the planned period.

The initial technical implementation provides plan identity, numbered draft/proposal/approval/rejection history and project-scoped permissions. Work stages, activities and milestones are stored within a draft revision and become read-only when that revision is submitted. Activation, suspension, completion, task execution and resource coordination are implemented in later DM-020 stages.

Planned stage/activity/milestone structure must remain distinguishable from actual execution. Actual progress, actual completion dates, delay events and verification decisions will be recorded in the later execution workflow rather than mutating an approved plan revision.

## 6. Work planning and operational flexibility

The system must support practical planning without assuming that field conditions always follow the original schedule.

Management and Team Leaders must be able to adapt operational arrangements when circumstances change.

Examples include:

- Weather conditions.
- Machinery breakdown.
- Material shortages.
- Unexpected site conditions.
- Workforce availability.
- Safety concerns.
- Changes in project priorities.
- Additional work identified during execution.

Changes must be recorded in a way that preserves the original plan and explains the revised arrangement.

The system must not silently replace planned dates, quantities or objectives with revised values.

## 7. Plan approval and revision

An operational plan may be prepared by management or proposed by a Team Leader.

Team Leaders may submit technical recommendations concerning:

- Work sequence.
- Methods.
- Workforce requirements.
- Machinery requirements.
- Materials and quantities.
- Estimated duration.
- Expected completion dates.

Management reviews and approves changes affecting project scope, priorities, resources or commitments.

The system should preserve:

- Original plan.
- Proposed revision.
- Reason for revision.
- Person submitting the proposal.
- Management decision.
- Approval date.
- Approved revised plan.

Rejected proposals should also remain traceable where they represent a significant planning decision.

## 8. Work priorities

The system must support configurable work priorities.

The initial proposed classifications are:

- High.
- Normal.
- Low.

Management establishes priorities according to operational importance and company requirements.

A priority change must record who made the change and when.

The system must distinguish the priority of a task from its current status.

For example, a high-priority task may be blocked because required machinery is unavailable.

The system must not automatically change project priorities merely because a task has become overdue.

**End of Part 1 of 4**
# Part 2 — Task Records, Responsibilities, Instructions and Execution

## 9. Task records

Every task should have a record containing sufficient information to identify and manage the required work.

The task record should include:

- Unique task identification.
- Task title.
- Description and expected outcome.
- Related project, stage or activity.
- Work location.
- Priority.
- Responsible person or team.
- Issuing or approving authority.
- Planned start date.
- Target completion date.
- Expected duration where known.
- Required workforce.
- Required competencies and authorisations.
- Required machinery and equipment.
- Required materials.
- Dependencies.
- Completion criteria.
- Current status.
- Supporting documents and photographs.
- Creation and revision history.

Not every field must be mandatory for every type of task.

Routine work should remain quick to record, while complex or high-risk activities may require more detailed information.

## 10. Task categories

The system should support configurable task categories.

Initial examples include:

- Project construction.
- Site preparation.
- Machinery operation.
- Machinery maintenance.
- Vehicle maintenance.
- Material handling.
- Transport.
- Inspection.
- Safety-related action.
- Camp and facility maintenance.
- Purchasing or delivery follow-up.
- Administrative work.
- Specialist work.
- General operational work.

Categories should help users organise and report work.

They must not create unnecessary restrictions on legitimate operational activities.

## 11. Responsibility and accountability

Every active task must have one clearly identified accountable owner.

A task is a project work record and may be standalone or linked to an approved operational plan revision, stage and activity. A task linked to a plan revision must reference the same project and may not be created against a draft, proposed or rejected revision.

A task should retain its project-local code, title, description, expected outcome, configurable category, priority, work location, planned dates, expected duration, completion criteria, issuing authority and creation history. Not every field is mandatory for every task type.

Other employees or contractors may contribute to the task.

The system must distinguish the accountable person from supporting personnel.

Depending on the task, responsibility may belong to:

- A Team Leader.
- A Team Clerk for administrative coordination.
- A mechanic for a technical maintenance task.
- A designated specialist.
- A management-appointed responsible person.

The responsible person must understand what is expected and how completion should be reported.

Responsibility must not be inferred solely from an employee's job title.

### 11.1 Assignment of responsibility

The system should record:

- Person responsible.
- Assigning authority.
- Date and time assigned.
- Expected completion.
- Supporting personnel.
- Relevant instructions.
- Acknowledgement where required.

Reassignment must be performed by an authorised person and preserve the previous assignment history. The accountable owner is one person at a time; supporting employees are recorded separately as contributors.

A task may require management approval before it becomes approved. An authorised manager may create a routine task directly in Approved status when approval is not required. Assignment records the previous and new accountable employee, assigning authority, timestamp and reason.

### 11.2 Contributors

Several people may work together on one task.

The system should allow supporting personnel to be recorded without creating several competing accountable owners.

Where different people have separate responsibilities, the work should be divided into distinct tasks or clearly defined actions.

Each contributor record identifies the employee, contribution role, adding authority, start of participation and, when finished, the ending authority, timestamp and reason. An employee cannot simultaneously be the accountable owner and an active contributor on the same task. Ending a contributor record preserves its history.

## 12. Management instructions and tasks

The system must distinguish a management instruction from an ordinary task record.

An instruction communicates what management requires.

A task record organises and tracks the actual work.

An instruction may create one or several tasks.

Some instructions may require acknowledgement without creating a separate task.

Instruction delivery, acknowledgement and follow-up must follow DM-010 and DM-015.

### 12.1 Instruction content

Where applicable, an instruction should identify:

- Issuing authority.
- Intended recipient.
- Related project or activity.
- Required action.
- Priority.
- Deadline or expected period.
- Supporting documents or photographs.
- Required acknowledgement.
- Reporting or completion requirements.

### 12.2 Acknowledgement

Where an employee account is not yet linked to the employee master record, acknowledgement recorded by management must identify the management user who recorded it and must not be represented as a direct employee login action. Direct employee acknowledgement can be introduced when employee identity and authentication are linked.

The system must distinguish:

- Instruction issued.
- Instruction delivered to device.
- Instruction read.
- Instruction acknowledged.
- Work started.
- Work completed.

Acknowledgement means that the recipient has received and understood that an instruction has been communicated.

It does not automatically mean agreement, approval or completion.

An offline device must not be shown as having received an instruction that has not actually reached it.

## 13. Task status and progression

The system should provide clear task statuses.

The initial proposed statuses are:

- Proposed.
- Awaiting approval.
- Approved.
- Assigned.
- Acknowledged.
- In progress.
- Blocked.
- Suspended.
- Completed.
- Verified.
- Cancelled.

The precise workflow may vary according to task category.

Not every task needs every status. Where approval is required, a task begins as a proposal and must receive a management decision before assignment. An authorised manager may create a routine task directly in Approved status when an additional approval round is unnecessary. Acknowledgement is required only where the task or instruction specifies it.

The initial implementation supports Proposed, Approved, Assigned, Acknowledged, In progress, Blocked, Suspended, Completed, Verified and Cancelled. Completion and Verified are separate outcomes when independent verification is required. Category codes are stored now; controlled category validation will use DM-017 configuration.

The system must prevent inappropriate transitions.

For example, a task should not be marked completed merely because its deadline has passed.

### 13.1 Starting work

Where acknowledgement is required, the responsible person should confirm receipt before work begins.

Starting work should record the actual start date and time.

For routine tasks, the system should avoid excessive confirmation steps.

### 13.2 Work in progress

The responsible person or authorised coordinator should be able to report progress.

Updates may include:

- Work completed.
- Remaining work.
- Workforce changes.
- Machinery used.
- Materials consumed.
- Difficulties encountered.
- Photographs.
- Revised completion estimate.

Progress updates should remain linked to the original task. Each update is append-only and may record work completed, remaining work, workforce changes, machinery used, materials consumed, difficulties, a revised completion estimate and comments. A revised estimate does not silently change the task's approved target date.

### 13.3 Blocked tasks

A task may become blocked when it cannot proceed.

Examples include:

- Missing materials.
- Machinery unavailable.
- Insufficient workforce.
- Unavailable specialist.
- Access problems.
- Weather conditions.
- Safety concerns.
- Awaiting management decision.

The blocked record should identify the reason, date, responsible person and operational consequence.

Where possible, the responsible person should suggest what is required to resume work.

A blocked task must remain visible until resolved, cancelled or otherwise formally dealt with.

### 13.4 Suspended tasks

A task may be suspended by an authorised management decision or as part of an approved project suspension.

Safety-related work stoppages must be handled immediately in accordance with the safety rules.

Suspension must preserve:

- Work already completed.
- Outstanding work.
- Current resources and commitments.
- Reason for suspension.
- Responsible authority.
- Date and time.
- Conditions for resumption.

### 13.5 Completed tasks

Completion must be based on the defined completion criteria.

The system should record:

- Actual completion date and time.
- Person reporting completion.
- Work performed.
- Outstanding minor items, if any.
- Relevant photographs or documents.
- Completion comments.
- Verification requirement, where applicable.

Completion and management verification must remain separate where the nature of the work requires independent confirmation.

A completion submission is a numbered report and must preserve its actual completion time, reporting authority, work performed, outstanding items, comments and evidence summary. Where verification is required, the task remains Completed pending a management decision. If the report is returned for correction, the task returns to In progress and the returned report remains in history. A corrected submission receives a new report number.

Where verification is not required, the task may remain Completed without entering Verified status. Where verification is required and accepted, the task enters Verified status and records the verifying authority, time and reason. Supporting photographs and documents will link through DM-014.

## 14. Task dependencies

Some tasks cannot begin until other work has been completed.

The system should support dependencies between tasks and activities.

Examples include:

- Site preparation before construction.
- Material delivery before installation.
- Machinery repair before operation.
- Inspection before acceptance.
- Completion of one stage before the next stage begins.

A dependency should identify the prerequisite task and the task affected. It may record the relationship type and a planned lag period. The initial relationship types are finish-to-start, start-to-start, finish-to-finish and start-to-finish.

Dependencies must remain within the same project and must not create circular task sequences. Adding or ending a dependency is restricted to the planning stage before either task is assigned. The history and reason for ending a dependency must be retained.

The system should identify when a delayed prerequisite may affect subsequent work.

Dependency relationships must be respected at the relevant transition. Finish-to-start prerequisites must be completed or verified before dependent work starts; start-to-start prerequisites must have started before dependent work starts. Finish-to-finish prerequisites must be completed or verified before the dependent task is completed; start-to-finish prerequisites must have started before dependent work is completed.

It must not automatically change project dates or cancel dependent work.

Management and the responsible Team Leader determine the appropriate response.

## 15. Recurring and routine tasks

The system should support recurring operational tasks.

Examples include:

- Routine machinery inspections.
- Scheduled maintenance.
- Regular site inspections.
- Camp maintenance.
- Stock checks.
- Routine reporting.
- Periodic safety checks.

Recurring tasks should be generated according to configurable schedules.

Each occurrence must have its own execution record.

Completing one occurrence must not automatically mark future occurrences as completed.

Where a recurring task is overdue or missed, the system should identify it for appropriate follow-up.

**End of Part 2 of 4**
# Part 3 — Scheduling, Resource Coordination, Progress and Delays

## 16. Operational scheduling

The system must support the scheduling of tasks and activities within approved operational plans.

Schedules should identify:

- Planned start date.
- Target completion date.
- Expected duration.
- Responsible person or team.
- Required workforce.
- Required machinery.
- Required materials.
- Dependencies.
- Relevant project milestones.
- Current schedule status.

The system should support daily, weekly, fortnightly and longer-term views.

Users should be able to see both individual tasks and the wider project schedule.

### 16.1 Planned and actual dates

The system must retain planned dates separately from actual dates.

It should record:

- Original planned start.
- Original target completion.
- Approved revised dates.
- Actual start.
- Actual completion.
- Reason for significant changes.

Revising a target date must not erase the original commitment.

### 16.2 Schedule changes

Team Leaders may propose technical or operational schedule changes.

Management approves changes that affect project commitments, priorities, resources or completion targets.

The system must preserve the proposal, decision and resulting schedule.

It must not automatically move other project tasks simply because one task is delayed.

### 16.3 Overdue work

The system should identify tasks that have passed their target completion date without being completed.

An overdue task must remain visible until resolved.

The system should distinguish:

- Overdue and progressing.
- Overdue and blocked.
- Overdue and suspended.
- Overdue but awaiting verification.
- Overdue with an approved revised target.

A revised target must not hide the original delay history.

## 17. Workforce coordination

Task scheduling must connect with workforce planning in DM-019.

The system should identify personnel required for each activity and compare these requirements with actual availability.

It should consider:

- Employee availability.
- Existing assignments.
- Competencies.
- Authorisations.
- Supervision requirements.
- Leave and absence.
- Temporary transfers.
- Contractor availability.

Where a task requires several people, the system should allow the required workforce composition to be recorded.

The system may highlight shortages or scheduling conflicts.

It must not independently reassign employees or change project priorities.

### 17.1 Workforce changes

Where an employee becomes unavailable or is transferred, the system should identify affected tasks.

The responsible Team Leader and management should be able to review the consequences.

A replacement must meet the relevant competency and authorisation requirements.

### 17.2 Actual workforce participation

Planned workforce allocation must be distinguishable from actual participation.

Where useful, the system should record which personnel actually performed the work and the relevant time period.

Attendance and payroll records remain governed by their respective data models.

Task participation must not become an alternative attendance or payroll system.

### 17.3 Task-specific workforce requirements

Each task may define one or more versioned workforce requirements. A requirement may specify:

- Requirement code and version.
- Required headcount.
- Required position or occupation.
- Required competency and level.
- Required operational authorisation and level.
- Minimum relevant experience.
- Whether supervision is required.
- Required start and end dates.
- Estimated hours per person.
- Operational notes.

The requirement belongs to the task and remains authoritative in DM-020. DM-019 consumes and consolidates these requirements for workforce demand planning, availability analysis, matching and allocation. DM-019 must not create a second task-level requirement record.

A requirement revision must preserve the previous version, the person making the change, the time and the reason. Ending a requirement must preserve its history. Only one current version of a requirement code may exist for a task.

Competency and authorisation references must use definitions maintained by DM-018. Employee competency evidence, qualifications and current authorisation status remain authoritative in DM-018. A requirement is not evidence that any employee meets it.

Task requirements must not directly assign employees. Confirmed allocations and temporary transfers remain owned by DM-019.

The initial implementation records headcount, position, competency, authorisation, experience, supervision, required period and estimated hours per person. Machinery and material requirement records remain separate follow-on work linked to DM-004, DM-005 and DM-006.

## 18. Machinery and equipment coordination

Operational tasks may require specific machinery or equipment.

The task record should link to machinery and equipment records in DM-004.

Relevant information includes:

- Required machine or equipment type.
- Specific machine where known.
- Planned allocation.
- Actual machine used.
- Operator.
- Required operator authorisation.
- Machine availability.
- Maintenance restrictions.
- Operating location.
- Relevant machine hours, where recorded.

### 18.1 Machinery availability conflicts

The system should identify when a machine is already committed to another task or is unavailable.

It should also identify where a suitable operator is unavailable.

Alternative machinery may be proposed, but suitability must be assessed rather than assumed from machine category alone.

### 18.2 Machine breakdown during work

Where a breakdown interrupts a task, the system should link the relevant maintenance record to the affected work.

The task should record the operational consequence, including:

- Work interruption time.
- Machinery involved.
- Remaining work.
- Expected repair or replacement.
- Affected project schedule.
- Alternative arrangements.

Mechanics retain responsibility for technical diagnosis and repair records.

The system should avoid requiring the same breakdown details to be entered independently in several modules.

## 19. Materials and resource requirements

Tasks may require materials, consumables, tools or external services.

The system should allow expected requirements to be linked to inventory and purchasing records in DM-005 and DM-006.

The task should identify:

- Required item or material.
- Expected quantity.
- Required delivery date.
- Delivery location.
- Project or activity.
- Requesting person.
- Approval status where required.
- Actual quantity received or used, where recorded.

A material request is not proof that the material has been purchased or delivered.

The system must distinguish:

- Requested.
- Approved.
- Ordered.
- Dispatched.
- Received.
- Issued.
- Used.
- Returned or remaining.

Where materials are delivered directly to a work site, the relevant delivery and receipt records must remain linked to the task or project.

## 20. Progress reporting

The system must provide practical ways to report operational progress.

Updates should be short and easy to submit from field devices.

Supported methods should include:

- Text.
- Voice recording.
- Photographs.
- Structured progress selections.
- Relevant measurements or quantities.

The system must preserve the original submitted information.

Where voice recordings are transcribed or translated, the original audio must remain available.

Uncertain transcription or translation must be identified rather than silently guessed.

### 20.1 Progress update information

A progress update may contain:

- Task or activity reference.
- Reporting person.
- Date and time recorded.
- Actual work performed.
- Quantities or measurements, where relevant.
- Remaining work.
- Difficulties.
- Workforce or machinery changes.
- Photographs.
- Expected next action.

The system should distinguish the time an update was recorded from the time it was uploaded or synchronised.

### 20.2 Progress history

Progress updates must form a chronological history.

Previous updates must not be silently overwritten.

Management should be able to review the sequence of events and compare progress with the approved plan.

### 20.3 Photographic evidence

Photographs should be linked to the relevant task or project.

Where practical, the system should support:

- Before-work photographs.
- Progress photographs.
- Completion photographs.
- Defect or problem photographs.
- Delivery and material photographs.

Original image quality and relevant metadata should be preserved.

Photographic evidence must not automatically be treated as proof that all completion criteria have been met.

## 21. Delays and operational interruptions

The system must support recording delays and interruptions.

Examples include:

- Weather.
- Flooding.
- Access problems.
- Machinery breakdown.
- Material shortages.
- Workforce shortages.
- Contractor unavailability.
- Safety concerns.
- Unexpected site conditions.
- Management decisions.
- Other external circumstances.

A delay record should contain:

- Affected project, stage or task.
- Date and time.
- Reported reason.
- Reporting person.
- Work affected.
- Estimated duration or impact, where known.
- Photographs or supporting evidence.
- Proposed recovery action, where appropriate.
- Management response.
- Resolution or resumption information.

### 21.1 Weather-related interruptions

The system must distinguish partial interruption from complete suspension.

A Team Leader may stop unsafe work where weather, flooding, unstable ground or access conditions create a safety risk.

The site and machinery should be made safe, personnel moved to safety and management informed.

Formal project suspension and restart decisions remain with management.

A good-faith safety stoppage must not automatically be treated as poor performance.

### 21.2 Delay assessment

The system may help identify the consequences of a delay for:

- Project completion.
- Dependent activities.
- Workforce allocation.
- Machinery scheduling.
- Material deliveries.
- Contractor engagements.

Management decides whether the schedule, resources or work sequence should change.

A delay record must not automatically assign fault or disciplinary responsibility.

### 21.3 Resumption of work

When interrupted work resumes, the system should record:

- Resumption date and time.
- Authorising person where required.
- Conditions for resumption.
- Remaining work.
- Revised schedule where approved.
- Relevant safety or technical checks.

The original interruption and its history must remain available.

## 22. Work completion and verification

The system must distinguish reported completion from verified completion.

Routine tasks may be closed by the responsible Team Clerk or other authorised person according to delegated authority.

Significant project work may require management or designated technical verification.

The completion workflow should support:

1. Work reported complete.
2. Supporting information submitted.
3. Verification required, where applicable.
4. Verification performed.
5. Accepted or returned for further work.
6. Final closure.

Where work is unsatisfactory, it should be possible to return the task for correction without deleting the original completion report.

The system must preserve who reported completion, who verified it and what decision was made. The authenticated user who submitted a completion report must not independently verify or return that same report; the verification decision must be made by a different authenticated user.

**End of Part 3 of 4**
# Part 4 — Reporting, Governance, Data Relationships and Implementation Requirements

## 23. Operational dashboards and reports

The system must provide management with a clear overview of planned and actual operational work.

The objective is to identify progress, outstanding work, resource constraints and matters requiring management attention.

### 23.1 General Management overview

The management dashboard should provide access to:

- Active projects and operational activities.
- Current work plans.
- High-priority tasks.
- Tasks due or overdue.
- Work in progress.
- Blocked and suspended tasks.
- Recently completed work.
- Significant delays and interruptions.
- Workforce shortages.
- Machinery availability issues.
- Outstanding material requirements.
- Tasks awaiting management decisions.
- Important safety-related work stoppages.

The dashboard should distinguish confirmed information from estimates, forecasts and unverified reports.

Critical issues must remain visible until appropriately resolved.

### 23.2 Project operational overview

Each project should provide a consolidated operational view containing:

- Approved work plan.
- Current stages and activities.
- Task list.
- Planned and actual dates.
- Responsible personnel.
- Workforce allocation.
- Machinery allocation.
- Material requirements.
- Progress updates.
- Delays and interruptions.
- Outstanding work.
- Completion and verification records.

Users should be able to open the underlying records without repeatedly entering the same information.

### 23.3 Daily operational overview

The system should support a daily view of:

- Work planned for the day.
- Responsible Team Leaders and Team Clerks.
- Assigned personnel.
- Required machinery.
- Material deliveries.
- Outstanding instructions.
- Work carried forward.
- Unexpected interruptions.
- Work completed during the day.

The daily overview should assist management before the working day begins and support review at the end of the day.

It must not assume that planned work was actually performed.

### 23.4 Operational reporting

Reports should be available by:

- Project.
- Camp or site.
- Department.
- Team.
- Task category.
- Responsible person.
- Planning period.
- Status.
- Priority.

Reports should support summaries and drill-down into the underlying task and progress history.

Issued reports should follow the common document and PDF presentation requirements defined elsewhere in the project.

## 24. Management decisions and operational governance

The system must preserve the distinction between operational coordination and management authority.

General Managers retain company-wide authority over decisions within the relevant model responsibilities:

- Project priorities, project scope and formal project lifecycle decisions under DM-003.
- Approval of operational plans and significant plan or schedule revisions under DM-020.
- Significant workforce demand and allocation decisions under DM-019.
- Significant additional expenditure and project-level financial governance under the applicable project and financial models.
- Exceptional operational arrangements.

The system must preserve the distinction between the authority to make a decision and the model that records the affected operational or project record. A formal project suspension or resumption decision remains under DM-003; DM-020 records the resulting operational interruption, affected plans and tasks, and conditions for work to resume.

Team Leaders manage technical execution within their assigned responsibilities and provide recommendations.

Team Clerks coordinate administrative information and delegated temporary arrangements.

The system must not infer additional authority merely because a user can create or update a task.

### 24.1 Delegated authority

Management may delegate specific task approvals or operational decisions.

Delegations must identify:

- Person receiving authority.
- Scope of authority.
- Relevant project or department.
- Effective period.
- Applicable limits.
- Person granting the delegation.

Delegated authority must be configurable and auditable under DM-016 and DM-017.

### 24.2 Emergency action

The system must not prevent immediate action necessary to protect personnel, machinery or property.

Users must be able to record emergency work stoppages, urgent actions and safety interventions.

Management must be notified as soon as practical.

Emergency actions must subsequently be documented and reviewed where appropriate.

## 25. Data relationships with other models

DM-020 integrates with the wider Camp Operations Manager architecture.

### 25.1 Core data model — DM-001

Provides common identities, organisational structures, locations and relationships.

### 25.2 Employee and employment — DM-002

Provides employee identity, employment status and relevant employment information.

### 25.3 Projects and work assignments — DM-003

Provides project identity, project lifecycle and status, priorities, project locations, project-team structure, dated Team Leader and Team Clerk appointments, project-level management decisions and project history.

DM-020 references these project records. DM-020 itself owns operational plans, plan revisions, stages, activities, tasks, task accountability, schedules, progress and execution.

### 25.4 Machinery and maintenance — DM-004

Provides machinery identity, availability, maintenance records and equipment assignments.

### 25.5 Inventory and warehouse — DM-005

Provides material, consumable, tool and stock information.

### 25.6 Purchasing and suppliers — DM-006

Provides purchase requests, supplier records, orders and delivery information.

### 25.7 Health, safety and incidents — DM-008

Provides safety requirements, incident records and relevant operational restrictions.

### 25.8 Communications and instructions — DM-010

Provides management instructions, requests, acknowledgements and operational communications.

### 25.9 Financial management — DM-011

Provides the future financial relationship for approved project costs and operational expenditure.

Task estimates must not be treated as verified financial expenditure.

### 25.10 Productive operations — DM-012 and DM-013

Provides industry-specific production activities, output, traceability and quality information.

Where productive operations require tasks and schedules, they should use the common operational planning framework rather than creating an unrelated task system.

### 25.11 Documents and attachments — DM-014

Provides photographs, supporting documents, voice recordings and other attachments.

### 25.12 Notifications and events — DM-015

Provides task reminders, overdue notifications, interruption alerts and other operational events.

### 25.13 User accounts and permissions — DM-016

Controls access, delegated authority and approval permissions.

### 25.14 Configuration and business rules — DM-017

Provides configurable task categories, statuses, priorities, scheduling rules and other reference data.

### 25.15 Training and competency — DM-018

Provides competency, qualification, training and authorisation information relevant to task assignment.

### 25.16 Workforce planning — DM-019

Provides consolidated workforce demand planning, workforce availability, competency matching, proposed and approved allocations, temporary transfers, split-day allocation periods, workforce shortages and allocation history.

DM-020 defines the task-, stage- and activity-specific workforce requirements within its operational plans and tasks. These requirements are linked to DM-019, which uses them to assess consolidated demand, availability and allocation feasibility across projects. DM-020 may record actual task contributors, but it must not maintain a duplicate workforce allocation or transfer system.

Task accountability and task-specific workforce requirements under DM-020 remain distinct from consolidated workforce planning and workforce allocation under DM-019.

## 26. Data integrity and audit history

Operational plans and tasks provide an important record of company activity.

The system must preserve:

- Original work plans.
- Approved revisions.
- Task creation and assignment.
- Instructions and acknowledgements.
- Progress reports.
- Delays and interruptions.
- Completion reports.
- Verification decisions.
- Cancellation and suspension reasons.
- Changes to responsibility.
- Management approvals.

Every significant action must identify the responsible user and relevant date and time.

Corrections must preserve the original information and record the reason for correction.

The system must distinguish planned work, reported work and verified work.

It must not silently rewrite operational history.

## 27. Offline operation and synchronisation

Operational scheduling and task management must work across authorised devices when internet connectivity is unavailable.

Users must be able to access relevant previously synchronised plans and record permitted updates offline.

The system should support:

- Offline task creation where authorised.
- Progress reporting.
- Voice and photographic updates.
- Task acknowledgement.
- Delay reporting.
- Completion submissions.
- Temporary operational changes.

Each record must retain its originating user, device and event time.

Synchronisation must preserve changes and prevent silent overwriting of approved plans or management decisions.

Conflicting updates must be identified for review.

Large attachments should synchronise reliably, with resumable transfers and clear pending or completed status.

## 28. Implementation requirements

The initial implementation must support:

1. Operational plans linked to projects.
2. Work stages and activities.
3. Individual task records.
4. Task categories and priorities.
5. Assignment of accountable personnel.
6. Management instructions and acknowledgement.
7. Task status and progression.
8. Task dependencies.
9. Recurring tasks.
10. Daily, weekly and longer-term scheduling.
11. Workforce coordination through DM-019.
12. Machinery and equipment coordination through DM-004.
13. Material and purchasing requirements.
14. Progress updates using text, voice and photographs.
15. Delay and interruption records.
16. Completion and verification workflows.
17. Management dashboards and reports.
18. Approval and audit history.
19. Offline operation and synchronisation.
20. Role-based access and delegated authority.

The final database schema, task interfaces, scheduling tools and workflow details will be established during technical design.

## 29. Open design matters

The following matters require further review:

- Final task categories and status transitions.
- Scheduling interface and calendar presentation.
- Rules for recurring tasks.
- Detailed task dependency behaviour.
- Completion and verification requirements by task category.
- Notification thresholds and escalation rules.
- Treatment of urgent and emergency tasks.
- Reporting formats for different management roles.
- Detailed offline conflict-resolution procedures.
- Integration with future productive-operation workflows.

These matters should be resolved before the relevant implementation stages.

## 30. Completion criteria

The model will be considered sufficiently defined for technical design when:

- Projects can contain structured operational plans.
- Plans can be divided into stages, activities and tasks.
- Tasks have clear responsibilities and completion criteria.
- Instructions and task execution remain distinguishable.
- Scheduling supports planned and actual dates.
- Workforce, machinery and material requirements can be linked.
- Progress and interruptions can be recorded.
- Delays do not automatically assign blame.
- Completion and verification are distinguishable.
- Original plans and revisions remain traceable.
- Management authority and delegated permissions are enforced.
- Reports provide a useful operational overview.
- Offline operation and synchronisation are supported.
- Historical records remain protected and auditable.

---

**End of Part 4 of 4**

**Document:** DM-020 — Operational Scheduling, Work Planning and Task Management Data Model  
**Document ID:** DM-020  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Completion:** All four parts drafted; subject to future technical review and formal approval.


## Implementation Addendum — Safety restriction interlock for operational task assignment (31 December 2026)

Assigning an accountable employee to an operational task now checks active and review-pending formal safety restrictions at the time of assignment. An effective employee-targeted `employee_task_restricted` restriction blocks assignment to the employee; an effective project-targeted `activity_suspended` restriction blocks task assignment within that project. The check is company-scoped. Existing task assignment history is preserved, and the interlock does not remove or rewrite earlier assignments.

## Safety restriction enforcement for task contributors

Task contributor creation is subject to the same effective safety restrictions that govern accountable task assignment. Before a contributor record is created, the API checks company-scoped operational restrictions in active or review-pending status at the contributor-addition timestamp. An employee-targeted `employee_task_restricted` restriction prevents that employee from being added as a contributor. A project-targeted `activity_suspended` restriction prevents new contributor records for tasks in that project. Ending an existing contributor record remains available so that participation can be withdrawn and history preserved. Rejected additions create no contributor record or sync event.

## Safety restriction enforcement when operational task work starts

A transition into the `in_progress` state must re-evaluate effective operational safety restrictions at the time work is about to start, rather than relying only on the restrictions checked when the employee was assigned. An active or review-pending employee-targeted `employee_task_restricted` restriction prevents the assigned employee from starting the task. A project-targeted `activity_suspended` restriction prevents task work from starting anywhere within the affected project. The API rejects the transition with HTTP 409 before recording a start timestamp, status history entry, audit event or sync event. This check applies to initial starts and resumptions into `in_progress`.


### Safety restriction interlock for operational task completion reporting

Completion-report submission evaluates effective safety restrictions at the report's recorded `actual_completion_at`, not merely at the later submission time. An active or review-pending project-targeted `activity_suspended` restriction or accountable-employee-targeted `employee_task_restricted` restriction blocks certification of work completed during the restriction window. Historical completion that genuinely predates the restriction remains recordable, preserving the distinction between when work was completed and when the report was entered. The check is company-scoped and occurs before a completion report, task status history, audit event or sync event is created. The same employee restriction check also applies to the employee identified as the completion report's reporter, preventing a restricted employee from certifying another employee's work. When the reporter and accountable employee are the same person, the check is performed once.

## Safety restriction interlock for operational task progress reporting

When a progress update identifies an employee as its reporting person, the API checks company-scoped employee-targeted `employee_task_restricted` restrictions at the server-recorded reporting time. An active or review-pending restriction that is effective at that time prevents the employee from being named as the progress reporter. The check occurs before the progress update number is allocated and before the progress record, audit event or sync event is written. Management may still record a progress update without attributing it to a restricted employee. This preserves administrative reporting while preventing a restricted employee from being represented as the person reporting progress during the restriction period.

## Project suspension interlock for operational task progress updates

A task progress update cannot be recorded while an effective project-targeted `activity_suspended` safety restriction applies to the task's project. The API evaluates active and review-pending restrictions at the server-recorded progress reporting time, using company-scoped project targets and restriction effective/expiry timestamps. This check is performed before allocating the update number or writing the progress record, audit event, or sync event. The restriction prevents progress reporting for the suspended project regardless of which employee is named as reporter; administrative access to historical progress records remains available.



## Safety restriction interlock for task progress and accountable employees

Recording a progress update must revalidate the task's accountable employee against effective safety restrictions at the server-recorded reporting time. An active or review-pending, company-scoped `employee_task_restricted` restriction targeting the task's accountable employee prevents the progress update, even when a different unrestricted employee is named as the reporter. The check is performed before allocating the update number or writing the progress record, audit event or sync event. Historical progress records remain readable. This is separate from the reporter-attribution restriction and the project-suspension interlock.


## Planned task safety-restriction interval validation — 2 January 2027

Task assignment evaluates employee and project safety restrictions over the task's planned start-to-completion interval, rather than checking only whether a restriction is active at the moment the assignment is entered. Cleared and expired restrictions still prevent an assignment when their effective interval overlapped the planned task period; restrictions cleared or expired before the task begins do not. Starting work continues to perform a point-in-time safety check at the actual start of work.


## Operational-plan Team Leader reference validity — 2 January 2027

A plan's responsible Team Leader appointment must cover the entire planned interval, not only the planned start date. The appointed employee's employment period must also cover that interval. These references are revalidated when a draft is created or edited, when it is submitted, and when management decides it, so an appointment that ends or changes while a draft is open cannot silently leave a stale reference in a submitted or approved plan. Plan workflows acquire the project lock before employee and appointment locks, matching project-team appointment mutation order.
