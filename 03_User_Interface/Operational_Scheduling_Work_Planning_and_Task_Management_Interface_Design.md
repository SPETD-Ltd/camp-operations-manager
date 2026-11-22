# UI-020 — Operational Scheduling, Work Planning and Task Management Interface Design

**Document ID:** UI-020  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Document type:** User Interface Design Specification  
**Scope:** Operational schedules, work plans, task creation, task assignment, work sequences, milestones, progress tracking, delays and task coordination.

# Part 1 — Operational Planning, Schedules and Task Structure

## 1. Purpose

This document defines the user interface requirements for planning, scheduling and monitoring operational work.

The system should provide a clear connection between company objectives, project plans, daily work instructions and actual progress.

It should help management and operational teams understand:

- What work needs to be done.
- Where it must be performed.
- Who is responsible.
- What resources are required.
- When work is planned.
- What must happen first.
- What has been completed.
- What remains outstanding.
- What is delayed or blocked.

The interface should support practical field operations without imposing unnecessary administrative procedures.

## 2. Design principles

The interface should follow these principles:

- Work planning must remain connected to the relevant project or operational activity.
- Every task must have a clear purpose and accountable owner.
- Planned work must be distinguishable from actual progress.
- Tasks should be understandable to the people performing them.
- Work sequences and dependencies should be visible.
- Changes to approved plans must be traceable.
- Progress reporting should be simple and practical.
- Voice notes and photographs should be supported.
- Offline operation must be reliable.
- Management retains authority over project priorities and significant plan changes.

The system should assist coordination rather than attempt to replace practical judgement in the field.

## 3. Main interface structure

The Operational Planning section should provide the following areas:

1. Operational Planning Dashboard.
2. Project Work Plans.
3. Daily Work Schedules.
4. Task Register.
5. Task Assignment.
6. Work Sequences and Dependencies.
7. Milestones and Deadlines.
8. Progress and Completion.
9. Delays and Blocked Work.
10. Schedule Changes and Approvals.
11. Operational Calendar.
12. Reports and Historical Records.

Access to each area should follow the user's role and permissions.

## 4. Operational planning dashboard

The dashboard should provide an overview of planned and active work.

It should display:

- Projects currently in progress.
- Work scheduled for today.
- Upcoming tasks.
- Tasks in progress.
- Completed tasks.
- Overdue tasks.
- Blocked tasks.
- Tasks awaiting confirmation.
- Important deadlines.
- Work affected by resource shortages.
- Work affected by machinery unavailability.
- Outstanding management decisions.

The dashboard should allow filtering by:

- Company.
- Camp.
- Project.
- Department.
- Team.
- Team Leader.
- Responsible person.
- Priority.
- Task status.
- Date or planning period.

Important unresolved work should remain visible until properly addressed.

## 5. Project work plans

Each project should have a structured work plan.

The work plan should identify:

- Project objective.
- Main stages.
- Planned activities.
- Required tasks.
- Expected sequence.
- Milestones.
- Target dates.
- Workforce requirements.
- Machinery and equipment requirements.
- Material requirements.
- Responsible Team Leader.
- Current progress.
- Known constraints.

The work plan should connect to the project record defined in DM-003 and UI-006.

It should not create a separate competing project record.

## 6. Work plan structure

A project work plan should support several levels of organisation.

Suggested structure:

- Project.
  - Work stage.
    - Activity.
      - Task.
        - Subtask, where necessary.

The system should allow simple projects to use only a few levels.

It should not force every small activity into a complicated hierarchy.

Each level should have a clear purpose and relationship to the work above it.

## 7. Daily work schedules

The system should support daily work schedules for active projects and teams.

A daily schedule may include:

- Date.
- Project or mission.
- Work location.
- Team Leader.
- Team Clerk, where assigned.
- Planned activities.
- Task priorities.
- Assigned personnel.
- Required machinery.
- Required materials.
- Expected results.
- Relevant instructions.
- Known constraints.

Schedules should be prepared from the approved project plan and current operational conditions.

The interface should allow practical adjustments without silently changing the approved project baseline.

## 8. Task creation

Authorised users should be able to create tasks within a project or operational activity.

A task record should include:

- Task title.
- Description.
- Project or activity.
- Work location.
- Task category.
- Priority.
- Responsible person or team.
- Planned start date.
- Target completion date.
- Required resources.
- Dependencies.
- Expected result.
- Supporting instructions.
- Attachments.
- Current status.

Tasks should be described in practical language that the responsible team can understand.

The interface should support photographs, drawings and short voice explanations where useful.

## 9. Task ownership and responsibility

Every active task should have one clearly identified accountable owner.

Depending on the task, this may be:

- A Team Leader.
- A designated employee.
- A responsible specialist.
- Another authorised person.

Other employees may contribute to the task without becoming its accountable owner.

The system should distinguish responsibility for delivering the task from the people assisting with it.

Changing task ownership should preserve the previous owner's responsibility history and record the handover.

## 10. Task priority

The interface should support the project's established priority classifications:

- Critical.
- High.
- Normal.
- Low.

Priority should be assigned by authorised management or according to approved delegated authority.

The interface should distinguish task priority from task status.

For example, a high-priority task may be in progress, blocked or completed.

Changing a task's status must not automatically change its priority.

## 11. Task status

Suggested task statuses include:

- Planned.
- Ready.
- In progress.
- Blocked.
- Awaiting review.
- Completed.
- Cancelled.
- Deferred.

The system should clearly distinguish:

- Work that has not started.
- Work currently being performed.
- Work that cannot proceed.
- Work reported as complete but awaiting verification.
- Work formally accepted as complete.

A task should not be marked completed merely because its target date has passed.

## 12. Work locations

Tasks should be linked to relevant work locations.

Location information may include:

- Camp.
- Project site.
- Specific work area.
- GPS coordinates, where available.
- Access information.
- Relevant site photographs.
- Location description.

The interface should use the project's existing location records rather than duplicating geographical information.

Where connectivity permits, authorised users should be able to open the location in the configured mapping provider.

## 13. Acceptance criteria

Part 1 will be considered ready for formal review when:

- Operational work can be planned through a central interface.
- Work plans are connected to existing project records.
- Daily schedules can be created and reviewed.
- Tasks have clear ownership and descriptions.
- Task priorities and statuses remain distinct.
- Work plans support practical stages and activities.
- Task dependencies and resource requirements can be recorded.
- Work locations can be referenced.
- Important unresolved work remains visible.
- The interface supports simple projects without unnecessary complexity.
- Planned work remains distinguishable from actual progress.

**End of Part 1 of 4.**
# Part 2 — Task Assignment, Work Sequences and Scheduling Control

## 14. Task assignment interface

The task assignment screen should allow authorised users to assign work to individuals or teams.

It should display:

- Task description.
- Project and work location.
- Priority.
- Planned dates.
- Accountable owner.
- Assigned personnel.
- Required skills or authorisations.
- Required machinery.
- Required materials.
- Dependencies.
- Relevant instructions.

The screen should make it easy to see whether the proposed assignment is practical before it is confirmed.

## 15. Assignment authority

The system must preserve the established management structure.

**General Managers**

- Establish project priorities.
- Approve significant changes to project plans and schedules.
- Resolve competing project requirements.
- Approve major workforce or resource reallocations.
- Retain final authority over company-wide operational priorities.

**Team Leaders**

- Prepare technical work plans.
- Organise and coordinate daily activities within their authority.
- Recommend task assignments.
- Identify required skills, machinery and materials.
- Monitor execution and report problems.
- Propose changes when actual conditions differ from the plan.

**Team Clerks**

- Maintain administrative task and schedule records for their assigned mission.
- Record instructions and acknowledgements.
- Enter progress information received from the team.
- Record delays, transfers and completion reports.
- Keep task records and supporting evidence organised.

Team Clerks do not acquire technical project-management authority merely by maintaining the records.

## 16. Workforce assignment

Task assignments should use the workforce information maintained by the employee and workforce modules.

The interface should help authorised users identify:

- Available personnel.
- Current project commitments.
- Relevant experience.
- Required skills.
- Machinery authorisations.
- Training or supervision requirements.
- Planned leave or other known unavailability.

The system may identify possible assignment conflicts or unsuitable matches.

It should not automatically assign employees or override management decisions.

## 17. Machinery and equipment assignment

Where a task requires machinery, the schedule should identify the relevant machine or equipment requirement.

The interface should display available information such as:

- Machine identity.
- Current location.
- Operational status.
- Current assignment.
- Expected availability.
- Operator requirements.
- Relevant maintenance restrictions.

A machine should not be treated as available merely because it appears in a general equipment list.

The latest recorded operational status must be considered.

If machinery becomes unavailable, affected tasks should be flagged for review.

## 18. Material and supply requirements

Tasks should be able to reference required materials and consumables.

Information may include:

- Material description.
- Required quantity.
- Unit of measurement.
- Required delivery date.
- Delivery location.
- Related request or purchase record.
- Availability status.

A material requirement is not the same as a confirmed stock balance or approved purchase.

The interface must distinguish estimated requirements, requests, approved purchases, deliveries and physically verified stock.

Shortages should be visible to the responsible Team Leader and management.

## 19. Work sequences and dependencies

The system should allow tasks to be linked where one activity depends on another.

Examples include:

- Site preparation before construction.
- Excavation before drainage installation.
- Foundation work before structural work.
- Delivery of materials before installation.
- Machinery preparation before scheduled operation.

A dependency should identify the task that must be completed or satisfied before another task can proceed.

The interface should make important dependencies visible in the project plan and schedule.

It should warn users when a proposed schedule conflicts with a recorded dependency.

Not every activity requires a formal dependency. Simple work should remain simple to schedule.

## 20. Dependency changes

Authorised users should be able to propose changes to task sequences.

The system should record:

- Original dependency.
- Proposed change.
- Reason.
- Person proposing the change.
- Date and time.
- Approval or rejection, where required.
- Resulting schedule impact.

Changes affecting the approved project sequence or significant milestones must follow the established management approval process.

The original plan must remain available for comparison.

## 21. Milestones

Projects should support milestones representing significant stages or achievements.

A milestone may include:

- Name.
- Description.
- Project stage.
- Target date.
- Responsible person.
- Related tasks.
- Completion requirements.
- Current status.
- Evidence or supporting documents.

Milestones should help management understand progress without requiring inspection of every individual task.

The system should distinguish milestone completion reported by the team from completion formally verified or accepted by management where verification is required.

## 22. Scheduling calendar

The operational calendar should support:

- Daily schedules.
- Weekly schedules.
- Fortnightly schedules.
- Monthly planning.
- Longer-term project timelines.

Users should be able to view work by project, team, employee, machinery or location, subject to permissions.

The calendar should display overlapping assignments and relevant resource conflicts.

Users should be able to open a scheduled activity and inspect its associated task, responsible person, resources and status.

## 23. Schedule preparation and confirmation

Schedules should be prepared using current project priorities, workforce availability, machinery status and material requirements.

The interface should distinguish:

- Draft schedule.
- Proposed schedule.
- Confirmed schedule.
- Revised schedule.
- Actual work performed.

A Team Leader may prepare or recommend a schedule within the assigned project.

Significant changes to approved project schedules require General Manager approval.

The system should record who prepared, reviewed and approved each relevant schedule.

## 24. Daily schedule changes

Field conditions may require changes during the working day.

Examples include:

- Weather conditions.
- Machinery breakdown.
- Material shortages.
- Workforce absence.
- Access problems.
- Safety concerns.
- Unexpected site conditions.

Team Leaders should be able to report the situation and recommend an alternative activity.

Team Leaders may make immediate technical or safety adjustments within their authority.

Changes affecting major project priorities, approved milestones or substantial resource commitments must be escalated to management.

The system should preserve the original schedule and record actual changes.

## 25. Schedule conflict detection

The system should identify potential conflicts such as:

- One employee assigned to overlapping tasks.
- One machine assigned to two locations at the same time.
- An operator without the required authorisation.
- A task scheduled before a required dependency.
- A task requiring unavailable materials.
- A project schedule relying on a suspended activity.
- Overlapping commitments between projects.

Warnings should explain the actual conflict and identify the affected records.

The system should not assume every apparent overlap is impossible. Some assignments may be legitimate when work is divided between locations or time periods.

Users should be able to review and resolve valid exceptions.

## 26. Schedule history

The system must retain the history of significant schedule changes.

Records should include:

- Original planned dates.
- Revised dates.
- Actual start and completion dates.
- Reason for change.
- Person proposing the change.
- Person approving it.
- Affected tasks and milestones.
- Supporting reports or photographs.

Previous versions must remain accessible.

The system must not silently replace the original target date with a revised date.

## 27. Acceptance criteria

Part 2 will be considered ready for formal review when:

- Tasks can be assigned to individuals and teams.
- Assignment authority follows established roles.
- Workforce skills and availability inform planning.
- Machinery requirements can be linked to tasks.
- Material requirements can be recorded and monitored.
- Task dependencies and work sequences are supported.
- Milestones can be created and monitored.
- Daily, weekly and longer-term schedules are available.
- Draft, proposed, confirmed and actual schedules are distinguishable.
- Schedule conflicts can be identified and reviewed.
- Field changes can be recorded without losing the original plan.
- Significant schedule changes follow management approval.
- Complete schedule history is retained.

**End of Part 2 of 4.**
# Part 3 — Progress Monitoring, Delays and Operational Coordination

## 28. Purpose

This section defines how the interface should record actual work, monitor progress, identify problems and coordinate operational responses.

The system must provide management with a reliable picture of what is happening in the field without creating excessive reporting work for operational teams.

## 29. Recording task progress

Authorised users should be able to record progress against an existing task.

A progress update may include:

- Task reference.
- Date and time.
- Person reporting.
- Current status.
- Work performed.
- Quantity completed, where measurable.
- Remaining work.
- Problems encountered.
- Supporting photographs.
- Voice recording or written notes.

The system should preserve individual progress updates as a chronological history.

A later update must not erase earlier reports.

## 30. Progress measurement

Tasks should support different methods of measuring progress.

Depending on the work, progress may be recorded as:

- Not started.
- In progress.
- Completed.
- Quantity completed against a target.
- Percentage estimate.
- Milestone achieved.
- Stage completed.

The system should not force percentage estimates onto activities where they have little practical meaning.

Where quantities are recorded, the unit of measurement must be clear.

For example, metres of drainage completed, cubic metres excavated, or structures installed.

Reported quantities should remain identifiable as reported information until verified where verification is required.

## 31. Daily progress reporting

The interface should support a practical daily progress workflow.

Team Leaders provide technical progress information for their projects.

Team Clerks record and consolidate the administrative information for their assigned mission.

A daily report may include:

- Work completed.
- Work still in progress.
- Tasks not started.
- Problems and delays.
- Machinery used or unavailable.
- Materials required.
- Workforce changes.
- Important instructions received.
- Photographs or voice notes.
- Planned activities for the next working day.

The system should allow short updates during the day and a consolidated end-of-day report.

It should avoid requiring several people to enter the same information independently.

## 32. Progress photographs and evidence

The interface should support photographs as evidence of work progress and completion.

Photographs should be linked to the relevant:

- Project.
- Task.
- Work location.
- Reporting person.
- Date and time.

The system should preserve original photographs.

Where available, it should distinguish the time a photograph was captured from the time it was uploaded or synchronised.

For significant tasks, completion photographs may be required.

Before-and-after photographs should be encouraged where they provide useful evidence.

The requirement for evidence should be defined when the task is created, not imposed retrospectively without explanation.

## 33. Voice reporting

Field users should be able to submit short voice reports.

This is particularly important where typing is inconvenient or literacy and language limitations make written reporting difficult.

The system should:

- Preserve the original recording.
- Link it to the relevant task or project.
- Record the reporting person and capture time.
- Support later transcription or translation.
- Identify uncertain transcription or translation.
- Preserve the original language.

A transcription must not silently replace the original recording.

Where the meaning is uncertain, the system should flag it for human review.

## 34. Delays and blocked tasks

Users should be able to report a task as delayed or blocked.

A delay record should include:

- Affected task.
- Date and time identified.
- Reason.
- Description.
- Person reporting.
- Expected impact.
- Required assistance.
- Proposed response, where known.
- Supporting photographs or voice notes.

Possible causes include:

- Weather.
- Machinery breakdown.
- Missing materials.
- Workforce shortage.
- Access restrictions.
- Safety concerns.
- Technical difficulties.
- External supplier or contractor delays.
- Changes in project priorities.

The system should not automatically assign blame.

## 35. Delay assessment

The responsible Team Leader should assess the technical and operational impact of a delay.

The assessment may identify:

- Whether the task can continue.
- Whether an alternative activity is available.
- Whether another resource is needed.
- Which dependent tasks are affected.
- Whether a milestone may be delayed.
- Whether management intervention is required.

The General Managers should be notified when the delay affects important project commitments, resource allocation or company priorities.

The system should distinguish an identified delay from a formally approved schedule revision.

## 36. Revised completion dates

Where a task cannot meet its original target, an authorised user may propose a revised date.

The system should retain:

- Original target date.
- Proposed revised date.
- Reason for revision.
- Expected consequences.
- Person proposing the change.
- Management decision.
- Approved revised date, if accepted.

The original target must remain visible in historical records and reports.

A revised date must never make the original delay disappear from the project's history.

## 37. Blocked work and management intervention

A blocked task should remain visible on the operational dashboard.

The interface should identify what is preventing progress and who is responsible for addressing the issue.

Possible management actions include:

- Approving additional resources.
- Reallocating personnel.
- Authorising a purchase.
- Arranging machinery or repairs.
- Clarifying an instruction.
- Changing priorities.
- Approving a revised schedule.
- Suspending the affected work.

The system should record the decision and communicate it to the responsible team.

A task should not be closed simply because it has remained blocked for a long period.

## 38. Emergency and safety-related changes

Safety takes precedence over the normal scheduling process.

Any person identifying an immediate safety concern should be able to raise it through the established safety procedures.

Team Leaders may stop unsafe work and arrange immediate protective action within their authority.

The interface should allow users to record:

- Work stopped.
- Reason.
- Location.
- People or equipment affected.
- Immediate protective action.
- Person reporting.
- Management notification.
- Restart authorisation, where required.

Emergency actions must not be delayed by approval screens or network availability.

Formal project suspension, major resource changes and restart decisions remain subject to the established management authority.

## 39. Coordination between projects

The interface should help management identify when work in one project affects another.

Examples include:

- Shared machinery.
- Shared specialist operators.
- Common material deliveries.
- Shared transport.
- Temporary workforce transfers.
- Access roads or shared facilities.
- Competing project deadlines.

The system should show the affected projects and relevant resource commitments.

It should support management decisions without automatically moving resources between projects.

## 40. Task completion and verification

Task completion should follow a clear process.

The responsible person reports that the task is complete.

The report may include:

- Completion date and time.
- Work performed.
- Actual quantities.
- Photographs.
- Supporting documents.
- Outstanding issues.
- Confirmation by the Team Leader.

Where the task requires management verification, it should enter an awaiting-review status.

Routine tasks may be closed by the authorised Team Clerk or responsible person according to permissions.

Significant work should be presented to management for review or acceptance where required.

If the work is unsatisfactory or incomplete, it may be returned for further action.

The system must preserve the original completion report and the reason for reopening or returning the task.

## 41. Deferred and cancelled tasks

Work may need to be postponed or cancelled.

The system should distinguish:

- Deferred work that remains planned.
- Work postponed pending resources.
- Work suspended by management.
- Work no longer required.
- Work cancelled following a change in project scope.

A deferred task should retain its history and reason for postponement.

A cancelled task should not disappear from project records.

Where a task is replaced by another activity, the relationship should be recorded.

## 42. Acceptance criteria

Part 3 will be considered ready for formal review when:

- Actual progress can be recorded against planned tasks.
- Progress updates are preserved chronologically.
- Quantities and progress estimates are clearly identified.
- Daily reporting is practical and avoids duplicate entry.
- Photographs and voice reports can be linked to tasks.
- Original recordings and photographs are preserved.
- Delays and blocked tasks can be reported.
- Delay impacts can be assessed.
- Original and revised target dates remain visible.
- Management intervention is traceable.
- Emergency safety actions are not delayed by normal approvals.
- Cross-project dependencies can be identified.
- Task completion and verification follow defined permissions.
- Deferred and cancelled work remains in the historical record.

**End of Part 3 of 4.**
# Part 4 — User Experience, Reporting, Security and Final Acceptance

## 43. Purpose

This section defines the presentation, reporting, offline operation, security and testing requirements for the Operational Scheduling, Work Planning and Task Management interface.

The interface should make operational plans easy to understand, update and monitor across the company.

## 44. User experience and navigation

The interface should provide a consistent experience across desktop, web and Android devices.

Users should be able to move easily between:

- Operational dashboard.
- Project work plans.
- Daily schedules.
- Task register.
- Individual task details.
- Team assignments.
- Machinery and material requirements.
- Progress reports.
- Delay records.
- Completion reviews.

The interface should provide direct links between related records.

For example, opening a task should allow the user to access its project, assigned team, machinery requirements, instructions and progress history.

Users should not have to enter the same information repeatedly in different screens.

## 45. Clear status presentation

The interface should use consistent terminology and visual indicators.

It must distinguish:

- Planned work.
- Proposed work.
- Confirmed work.
- Work in progress.
- Reported completion.
- Verified completion.
- Blocked work.
- Deferred work.
- Cancelled work.

Priority must remain separate from status.

The interface should also distinguish confirmed information from estimates, unverified reports, missing information and changes awaiting synchronisation.

Colours should support the meaning of information rather than replace written labels or other clear indicators.

## 46. Desktop and mobile usability

The desktop interface should provide detailed planning and management views.

The Android interface should prioritise practical field use.

Field users should be able to:

- View their assigned work.
- Read task instructions.
- Record progress.
- Report problems.
- Submit photographs.
- Record voice updates.
- Confirm task completion.
- Review relevant changes.

Important actions should be accessible without navigating through excessive screens.

Forms should remain short and should request only information relevant to the task and user's role.

## 47. Team Clerk daily workflow

The interface should support a practical daily administrative workflow for Team Clerks.

Typical activities include:

- Reviewing management instructions.
- Confirming the relevant project schedule.
- Recording workforce or task changes.
- Updating task progress from information received.
- Recording temporary transfers.
- Collecting photographs and reports.
- Identifying blocked or overdue tasks.
- Preparing the consolidated daily report.
- Maintaining outstanding task records.

The Team Clerk should be able to identify missing information and request clarification.

The interface must not imply that the Team Clerk has technical authority to approve work methods, project changes or resource commitments.

## 48. Team Leader workflow

The interface should support the Team Leader's operational responsibilities.

Typical activities include:

- Reviewing the approved project plan.
- Preparing technical work schedules.
- Coordinating daily activities.
- Identifying required personnel and machinery.
- Confirming task priorities within delegated authority.
- Monitoring progress.
- Reporting delays and constraints.
- Recommending changes.
- Reviewing reported completion.
- Providing technical information to management.

The system should allow practical field judgement while preserving management approval requirements.

## 49. Notifications and alerts

The system should notify relevant users about important operational events.

Examples include:

- New task assignments.
- Changes to confirmed schedules.
- Upcoming milestones.
- Overdue tasks.
- Blocked work.
- Machinery unavailability.
- Material shortages.
- Dependency problems.
- Completion awaiting review.
- Management decisions affecting scheduled work.

Notifications should be relevant to the recipient's responsibilities.

Critical unresolved problems should remain visible until addressed.

Ordinary notifications should not create excessive interruptions.

## 50. Offline operation and synchronisation

Operational scheduling must work in environments with unreliable connectivity.

Where permitted and where local data is available, users should be able to:

- View downloaded schedules.
- Consult assigned tasks.
- Record progress.
- Submit photographs and voice reports.
- Record delays.
- Enter proposed schedule changes.
- Queue completion reports.

The interface must clearly indicate:

- Last successful synchronisation.
- Information stored locally.
- Changes awaiting upload.
- Failed synchronisation.
- Information that may be outdated.

Offline entries must preserve their original timestamps and reporting identity.

Changes requiring management approval must remain proposals until properly approved.

The system should reconcile concurrent changes without silently overwriting information.

## 51. Data protection and audit history

All operational records must follow the project's security and access-control architecture.

Users should only access tasks, schedules, projects and reports permitted by their assigned roles.

Significant actions must be auditable, including:

- Task creation.
- Task assignment.
- Ownership changes.
- Priority changes.
- Schedule approval.
- Date revisions.
- Dependency changes.
- Progress updates.
- Completion and verification.
- Cancellation or deferral.
- Management decisions.

Audit records should identify the user, action, date and time, affected record and relevant reason or approval.

Historical records must remain available according to the company's retention policy.

## 52. Operational reports

Authorised users should be able to produce reports such as:

- Daily work schedule.
- Weekly operational schedule.
- Project work plan.
- Task register.
- Task completion report.
- Outstanding work report.
- Overdue task report.
- Blocked work report.
- Milestone progress report.
- Workforce and machinery requirements.
- Material requirements.
- Schedule change history.
- Project progress summary.
- Deferred and cancelled work register.

Reports should identify the reporting period, project and relevant responsible persons.

Planned dates, revised dates and actual dates must remain distinguishable.

Reports should support PDF presentation and the shared document standards defined by UI-004.

## 53. Integration requirements

The interface must use the common platform architecture and shared operational records.

Important dependencies include:

- ARC-001 — Architecture Overview.
- SYNC-001 — Offline and Synchronisation Architecture.
- SEC-001 — Security and Access Architecture.
- DM-003 — Projects and Work Assignments.
- DM-004 — Machinery, Equipment and Maintenance.
- DM-005 — Inventory, Warehouse and Stock.
- DM-010 — Communications, Instructions and Reporting.
- DM-015 — Notifications, Alerts and Events.
- DM-016 — User Accounts, Roles and Permissions.
- DM-017 — System Configuration, Reference Data and Business Rules.
- DM-018 — Training, Competency, Qualifications and Authorisations.
- DM-019 — Workforce Planning, Skills Allocation and Resource Availability.
- DM-020 — Operational Scheduling, Work Planning and Task Management.
- UI-004 — Reports, Documents and PDF Presentation.
- UI-006 — Projects, Work Planning and Team Coordination.
- UI-007 — Machinery, Equipment and Workshop Management.
- UI-008 — Inventory, Warehouse, Purchasing and Deliveries.
- UI-015 — Communications, Management Instructions and Operational Reporting.
- UI-016 — User Accounts, Roles, Permissions and System Administration.
- UI-019 — Workforce Planning, Skills Allocation and Resource Availability.

The interface should reference shared records instead of creating competing copies of projects, employees, machinery, stock or instructions.

## 54. Testing requirements

Testing should cover:

**Planning and scheduling**
- Project work plans.
- Daily and weekly schedules.
- Task creation.
- Task ownership.
- Priorities and statuses.
- Milestones and deadlines.

**Assignment and dependencies**
- Workforce assignment.
- Machinery allocation.
- Material requirements.
- Skills and authorisations.
- Work sequences.
- Dependency conflicts.

**Progress and reporting**
- Progress updates.
- Quantity reporting.
- Photographs.
- Voice recordings.
- Daily reports.
- Task completion and verification.

**Changes and exceptions**
- Delayed tasks.
- Blocked work.
- Revised target dates.
- Deferred and cancelled tasks.
- Emergency safety changes.
- Cross-project resource conflicts.

**Permissions and audit**
- Team Clerk access.
- Team Leader permissions.
- General Manager approvals.
- Historical records.
- Audit traceability.

**Offline operation**
- Local schedules.
- Offline progress entries.
- Queued photographs and voice reports.
- Synchronisation recovery.
- Concurrent changes.
- Conflict resolution.

**Usability**
- Desktop interface.
- Android field interface.
- Navigation.
- Clear status presentation.
- Practical forms.
- Report generation.

Testing should use realistic operational scenarios and fictitious data before deployment.

## 55. Final acceptance criteria

UI-020 will be considered ready for formal review when:

- Operational work plans can be created and maintained.
- Daily, weekly and longer-term schedules are supported.
- Tasks have clear descriptions, ownership and priorities.
- Workforce, machinery and material requirements can be linked.
- Dependencies and work sequences are supported.
- Milestones and deadlines can be monitored.
- Planned, proposed, confirmed and actual work are distinguishable.
- Progress can be recorded using practical field methods.
- Photographs and voice reports are supported.
- Delays and blocked work remain visible.
- Original and revised dates are preserved.
- Management approvals are enforced where required.
- Task completion and verification are traceable.
- Offline work and synchronisation preserve record integrity.
- Reports provide a reliable picture of operational progress.
- Desktop, web and Android interfaces provide a consistent experience.

## 56. Document status

This document defines the initial working requirements for the Operational Scheduling, Work Planning and Task Management interface.

It is not a final technical implementation specification.

Detailed screen layouts, task workflows, scheduling rules, validation requirements and reporting behaviour will be refined during detailed design and development.

All functionality remains subject to the project's central architecture, data model, security model and approved business decisions.

**End of Part 4 of 4.**
