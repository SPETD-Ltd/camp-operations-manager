# UI-006 — Projects, Work Planning and Team Coordination Interface Design

**Document ID:** UI-006  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Document type:** User Interface Design Specification  
**Related folder:** `03_User_Interface`  
**Planned structure:** Four parts

---

# Part 1 — Project Management, Navigation and Overview

## 1. Purpose

This document defines the user interface requirements for project management, operational work planning and team coordination within Camp Operations Manager.

The objective is to provide a clear connection between management priorities, project plans, workforce allocation and field execution.

The interface must allow General Managers to understand the status of company projects without requiring them to inspect numerous individual records.

It must also give Team Leaders and Team Clerks practical tools to coordinate and report their assigned work.

The interface must support operational decision-making without replacing the authority or judgement of the people responsible for the work.

## 2. General design principles

The project interface must prioritise clarity, accountability and practical field use.

It should distinguish clearly between:

- Project objectives.
- Approved project plans.
- Technical work planning.
- Workforce allocation.
- Machinery allocation.
- Material requirements.
- Actual progress.
- Delays and problems.
- Management decisions.
- Project completion.

The interface must not confuse a proposed change with an approved change.

A project plan must remain identifiable as the current approved plan, with previous versions preserved.

## 3. Project directory

The application should provide a central project directory.

The directory should allow authorised users to:

- View all projects.
- Search by project name or reference.
- Filter by camp.
- Filter by project status.
- Filter by responsible Team Leader.
- Filter by project priority.
- Filter by date.
- Open individual project records.

The default General Manager view should include projects across the entire company.

Other users should see projects relevant to their responsibilities and permissions.

The directory should support both desktop tables and mobile-friendly project cards.

## 4. Project identification

Each project should have a unique reference.

The project identification panel should display:

- Project reference.
- Project name.
- Camp or operating location.
- Project status.
- Priority.
- Responsible Team Leader.
- Assigned Team Clerk, where applicable.
- Planned start date.
- Target completion date.

The project reference must remain permanent even if the project name or description changes.

The system should preserve previous names and important administrative changes in the project history.

## 5. Project status

The interface must use the established project statuses:

- Planned.
- In progress.
- Suspended.
- Completed.
- Abandoned.

The current status should be prominently displayed.

Status must not be confused with priority.

For example, a project may be High priority while Suspended.

The system must not automatically mark a project Completed merely because its target date has passed or all scheduled activities appear finished.

Completion requires the appropriate confirmation and management process.

## 6. Project priority

Project priority should be assigned by management.

The established levels are:

- High.
- Normal.
- Low.

Priority should be visible in project lists and summaries.

It should influence management attention and resource planning.

A Team Leader may recommend a priority change, but must not independently change management-assigned priority.

The system should preserve priority history and the person responsible for each change.

## 7. General Manager project overview

The General Manager project overview should provide a company-wide view of project activity.

It should display:

- Active projects.
- Planned projects.
- Suspended projects.
- Completed projects.
- Projects at risk.
- Overdue projects.
- Major delays.
- Important resource requirements.
- Outstanding management decisions.

The overview should help management identify which projects require attention.

It should not merely display a large number of project cards without useful information.

Each item should provide a direct link to the underlying project record.

## 8. Project status indicators

The project interface should distinguish operational status from progress risk.

Suggested progress indicators:

- On Track.
- At Risk.
- Overdue.
- Suspended.
- Completed.

These indicators must be based on available information and applicable rules.

An incomplete report must not automatically produce an On Track status.

Where information is missing, the interface should identify the uncertainty.

The system should display the date of the latest relevant progress update.

## 9. Project overview page

Each project should have a dedicated overview page.

The page should present a concise operational summary before showing detailed records.

Suggested sections:

1. Project identification and status.
2. Objectives and scope.
3. Approved plan and milestones.
4. Team and responsibilities.
5. Workforce allocation.
6. Machinery and equipment.
7. Material requirements.
8. Current progress.
9. Delays and outstanding issues.
10. Management instructions and decisions.
11. Recent photographs and reports.
12. Project history.

The user should be able to navigate to each section without losing the project context.

## 10. Project objectives and scope

The project overview should clearly state what the project is intended to achieve.

It should include:

- Project purpose.
- Main objectives.
- Location.
- Expected result.
- Scope of work.
- Important constraints.
- Relevant technical information.

The interface should distinguish the original project objective from later approved changes.

Minor operational adjustments should not erase the original scope.

Significant changes must be recorded as controlled revisions.

## 11. Project location

The project interface should support geographical information.

It should display:

- Project coordinates.
- Location description.
- Nearby landmarks.
- Access roads.
- Relevant site photographs.
- Location verification status.

An authorised user should be able to open the project location in Google Maps for navigation.

Google Maps is the initial mapping provider, but the application should maintain provider-independent location records so another mapping provider or an in-app map can be introduced later.

Coordinates should be captured or verified by authorised personnel.

The project location must remain available in project records and reports.

## 12. Project maps and photographs

Where useful, the project page should provide access to geographical and photographic information.

Examples include:

- Project location.
- Access routes.
- Work areas.
- Important landmarks.
- Before-and-after photographs.
- Progress photographs.
- Site conditions.

The interface should distinguish a verified location from an approximate or unverified position.

Photographs should retain their original quality and relevant capture information.

The system must not imply that an uploaded photograph was captured at the project location unless that information is supported by the record.

## 13. Project history

Each project should maintain a chronological history.

This should include:

- Creation.
- Plan revisions.
- Status changes.
- Priority changes.
- Team assignments.
- Workforce transfers.
- Machinery changes.
- Material requests.
- Progress reports.
- Delays.
- Suspensions.
- Management instructions.
- Decisions.
- Completion.

Users should be able to understand what happened, when it happened and who was responsible for recording or approving the action.

Historical information must not disappear when the current project plan changes.

## 14. Project navigation

The project interface should use a consistent navigation structure.

Users should be able to move between:

- Overview.
- Plan.
- Team.
- Workforce.
- Machinery.
- Materials.
- Progress.
- Reports.
- Instructions.
- Decisions.
- Documents.
- History.

The navigation should adapt to screen size.

Desktop users may have a persistent project navigation panel.

Mobile users should have a compact navigation menu that preserves access to important actions.

## 15. Role-based project presentation

**General Managers**

Both General Managers should have company-wide project visibility and the appropriate management authority.

They should be able to review project status, approve plans and changes, set priorities, allocate resources and make management decisions.

**Team Leaders**

Team Leaders should have access to the technical planning and operational information required for their assigned projects.

They should be able to report progress, identify problems, recommend changes and coordinate technical execution.

**Team Clerks**

Team Clerks should have access to the administrative information required for their assigned projects or missions.

They should coordinate reporting, workforce administration, instructions, acknowledgements and other assigned administrative responsibilities.

The interface must not automatically grant a Team Clerk project management authority.

## 16. Desktop and mobile presentation

Project management must work on desktop computers, tablets and Android handheld devices.

Desktop layouts should support detailed planning, review and comparison.

Mobile layouts should prioritise:

- Project identification.
- Current status.
- Assigned team.
- Today's work.
- Outstanding instructions.
- Progress reporting.
- Important photographs.
- Urgent problems.

Field users should not be required to navigate complex desktop-style tables on a small screen.

The same terminology, colours, controls and visual identity must be used across platforms.

## 17. Relationship with other project documents

This document must be implemented consistently with:

- UI-001 — User Interface, Dashboards and Navigation Design.
- UI-002 — Dashboard Layout Specifications.
- UI-003 — Forms and Data Entry Design.
- UI-004 — Reports, Documents and PDF Presentation Design.
- UI-005 — Employee, Workforce, Attendance and Payroll Interface Design.
- ARC-001 — Architecture Overview.
- SEC-001 — Security and Access Architecture.
- SYNC-001 — Offline and Synchronisation Architecture.
- DM-003 — Projects and Work Assignments Data Model.
- DM-010 — Communications, Instructions and Reporting Data Model.
- DM-019 — Workforce Planning, Skills Allocation and Resource Availability Data Model.
- DM-020 — Operational Scheduling, Work Planning and Task Management Data Model.

**End of Part 1 of 4.**
# Part 2 — Project Teams, Responsibilities and Workforce Allocation

## 18. Purpose

This section defines the interfaces for assigning project teams, managing responsibilities and coordinating workforce allocation.

The system must make responsibilities clear without creating unnecessary administrative hierarchy.

It must support practical cooperation between General Managers, Team Leaders, Team Clerks and operational personnel.

## 19. Project team overview

Each project should have a dedicated team section.

It should display:

- Assigned Team Leader.
- Assigned Team Clerk, where applicable.
- Team members.
- Current workforce allocation.
- Relevant specialists.
- Assigned responsibilities.
- Assignment dates.
- Current assignment status.

The team section should distinguish permanent employee information from temporary project assignments.

An employee's main occupation must not be changed merely because they are assigned to a project.

## 20. Team Leader assignment

Each active project must have at least one designated Team Leader.

The Team Leader is responsible for the technical and operational leadership of the assigned work.

The interface should display:

- Team Leader identity.
- Company ID.
- Assigned project.
- Assignment start date.
- Assignment status.
- Relevant history.

Changing a Team Leader must preserve the previous assignment and the effective date of the change.

A Team Leader may provide technical recommendations and propose changes to the project plan.

Final management decisions remain with the General Managers.

## 21. Team Clerk assignment

A Team Clerk may be assigned to a project or specific mission where administrative support is required.

The system should not force every project to have a Team Clerk.

The interface should distinguish the Team Clerk's administrative responsibilities from the Team Leader's technical responsibilities.

The Team Clerk may coordinate:

- Daily reporting.
- Workforce attendance administration.
- Workforce transfer records.
- Material and equipment requests.
- Management instructions.
- Acknowledgements.
- Delivery confirmations.
- Administrative handovers.
- Project documentation.

The Team Clerk is not automatically the project coordinator or technical manager.

## 22. Team Clerk mission assignment

A Team Clerk may be assigned to a particular mission or project for a defined period.

The interface should display:

- Assigned mission.
- Project or work location.
- Responsible Team Leader.
- Assignment start date.
- Current responsibilities.
- Assignment status.
- Expected handover, where applicable.

The General Managers retain authority to change or terminate the assignment.

The system should preserve the reason for reassignment where appropriate.

## 23. Team handover

The system should support a structured handover when a Team Clerk changes assignments.

The outgoing Team Clerk should be able to prepare a handover containing:

- Current workforce information.
- Attendance status.
- Outstanding requests.
- Material and equipment matters.
- Open instructions.
- Unresolved issues.
- Recent reports.
- Important documents.
- Other relevant administrative information.

The outgoing Team Clerk should confirm the handover.

The incoming Team Clerk should acknowledge receipt.

The interface should identify incomplete handover items.

The General Managers should retain control over assignment changes and responsibility transfer.

## 24. Workforce allocation overview

The project workforce section should show employees currently assigned to the project.

It should display:

- Employee Company ID.
- Employee name.
- Main occupation.
- Current task.
- Assignment date.
- Assigned team.
- Relevant work location.
- Assignment status.

The interface should make it easy to identify available, assigned and temporarily transferred employees.

It should also identify possible double allocation or conflicting work assignments.

The system should permit legitimate split-day work where the allocation is recorded correctly.

## 25. Workforce allocation authority

The General Managers retain management authority over workforce allocation and project priorities.

Team Leaders may recommend workforce requirements and provide technical advice.

Team Clerks may suggest administrative or practical adjustments based on the situation in the field.

The system should distinguish:

- Management allocation.
- Team Leader recommendation.
- Team Clerk suggestion.
- Temporary operational transfer.
- Approved permanent reassignment.

A recommendation must not silently become an approved allocation.

## 26. Daily workforce transfers

The interface should support temporary transfers of employees between projects during a working day.

Where the established procedure permits, the receiving Team Clerk should agree to the transfer.

The transfer record should include:

- Employee.
- Originating project.
- Receiving project.
- Date.
- Start time.
- Expected or actual duration.
- Originating Team Clerk.
- Receiving Team Clerk.
- Relevant reason.

The interface should make the transfer visible to both affected projects.

It should preserve the employee's original allocation and record the temporary transfer separately.

The system must prevent the same employee from being counted as fully allocated to two projects for the same working period.

## 27. Longer-term reassignment

A longer-term or permanent workforce reassignment requires management authority.

The interface should support a reassignment proposal and approval process.

It should display:

- Current assignment.
- Proposed assignment.
- Effective date.
- Reason.
- Operational impact, where available.
- Management decision.

The system must preserve the previous allocation history.

A reassignment should not erase attendance or work records associated with the original project.

## 28. Workforce availability

The project interface should help management understand workforce availability.

It should consider:

- Existing project assignments.
- Scheduled work.
- Approved leave.
- Absence.
- Relevant skills.
- Required authorisations.
- Temporary transfers.
- Other operational commitments.

The system may provide suggestions or identify conflicts.

It must not automatically make final workforce allocation decisions.

The General Managers retain authority to decide how available personnel are deployed.

## 29. Skills and suitability

Where a project requires specific skills or authorisations, the interface should display relevant employee information.

Examples include:

- Equipment operating authorisations.
- Technical qualifications.
- Relevant experience.
- Demonstrated competencies.
- Training status.
- Restrictions.

Experience, competence and formal authorisation must remain separate concepts.

The system must not assume that an employee is authorised to perform a task merely because they have previously performed similar work.

## 30. Team Leader technical planning

The Team Leader should have a practical interface for preparing and updating technical work plans.

The interface should support:

- Work stages.
- Required activities.
- Expected sequence.
- Estimated workforce.
- Required machinery.
- Material requirements.
- Technical constraints.
- Expected completion dates.
- Relevant notes and photographs.

The Team Leader should be able to revise technical estimates and submit proposed changes.

Where approval is required, the proposed revision must remain separate from the approved plan.

## 31. Project plan revisions

The system should preserve each approved project plan and its revisions.

The interface should show:

- Current approved plan.
- Proposed changes.
- Original values.
- Revised values.
- Reason for change.
- Person proposing the change.
- Management decision.
- Approval date.

Changes may involve:

- Work sequence.
- Materials.
- Workforce.
- Machinery.
- Methods.
- Milestones.
- Completion dates.

The General Managers retain final approval authority for significant plan changes.

The system should make the operational consequences visible where reliable information is available.

## 32. Team coordination

The project interface should provide a common operational view for the assigned team.

Team Leaders and Team Clerks should be able to see the information necessary for their responsibilities.

The interface should support:

- Current work plan.
- Team allocation.
- Outstanding instructions.
- Daily reporting.
- Important requests.
- Delays and problems.
- Relevant management decisions.

It should reduce unnecessary duplicate reporting.

The same information should be reused across the project, attendance, workforce and reporting modules.

## 33. Emergency and safety intervention

The system must not delay necessary safety action.

Team Leaders and other authorised personnel must be able to stop unsafe work where necessary.

A Team Clerk must also be able to exercise the established immediate safety authority.

The interface should support recording:

- What happened.
- Work affected.
- Date and time.
- Immediate action.
- People informed.
- Photographs or voice reports.
- Follow-up required.

Safety intervention should not require prior management approval.

Formal project suspension, workforce reallocation and restart decisions remain subject to the established management responsibilities, except where immediate action is necessary to protect people or property.

## 34. Team and allocation history

The project should preserve the history of team assignments and workforce allocation.

The history should identify:

- Who was assigned.
- Which project they worked on.
- Assignment start and end dates.
- Temporary transfers.
- Reassignments.
- Responsible users.
- Relevant management decisions.

Historical records must remain available after an employee or Team Clerk leaves the project.

## 35. Acceptance criteria

The team and workforce interface should be tested to confirm that:

- Each active project has a designated Team Leader.
- Team Clerk assignments remain optional where appropriate.
- Responsibilities are clearly distinguished.
- Handover procedures preserve outstanding matters.
- Workforce transfers are recorded accurately.
- Double allocation is identified.
- Split-day work is supported.
- Management authority is preserved.
- Team Leader recommendations remain distinguishable from approvals.
- Skills and authorisations are correctly displayed.
- Project plan revisions preserve previous versions.
- Safety interventions can be recorded without unnecessary delay.

**End of Part 2 of 4.**
# Part 3 — Work Planning, Progress, Delays and Resource Requests

## 36. Purpose

This section defines the interfaces used to plan, monitor and report project work.

The objective is to give management a reliable view of actual progress while allowing field teams to communicate operational requirements without unnecessary paperwork.

The interface must distinguish planned work from work actually completed.

It must preserve original targets and approved plans when delays or changes occur.

## 37. Project work plan

Each project should provide a structured work-planning area.

The plan should identify:

- Main work stages.
- Activities.
- Expected sequence.
- Responsible Team Leader.
- Assigned workforce.
- Required machinery.
- Material requirements.
- Target dates.
- Expected results.
- Relevant constraints.

The plan should remain understandable without requiring users to navigate through many separate records.

The system should support simple projects without forcing an unnecessarily complex planning structure.

## 38. Work stages and milestones

The interface should allow projects to be divided into stages and milestones.

Each milestone should contain:

- Description.
- Expected result.
- Target date.
- Responsible person or team.
- Current status.
- Completion evidence, where appropriate.

Milestones should help management understand progress.

They should not become a substitute for practical field reporting.

The system should allow stages to be revised through the appropriate approval process while preserving their previous versions.

## 39. Daily work plan

The project page should provide a view of planned work for the current operational day.

It should show:

- Activities planned.
- Responsible Team Leader.
- Assigned workforce.
- Machinery required.
- Material requirements.
- Important instructions.
- Known constraints.
- Outstanding work from the previous day.

The daily plan should be accessible on mobile devices.

It should help field teams understand the intended work without requiring a lengthy management document.

Changes during the day should be recorded where they materially affect project execution.

## 40. Actual progress reporting

The project interface should allow Team Leaders and authorised Team Clerks to report actual progress.

Reports should support:

- Short text.
- Voice recordings.
- Photographs.
- Completed activities.
- Work still outstanding.
- Problems encountered.
- Important changes.
- Relevant quantities or measurements, where available.

Reporting should remain practical.

The system should not force field personnel to complete long forms for ordinary progress updates.

## 41. Progress comparison

The project overview should compare actual progress with the approved plan.

It should show:

- Planned activity.
- Reported activity.
- Completed milestones.
- Outstanding work.
- Delays.
- Revised targets, where approved.

Where reliable quantities are available, progress may be expressed numerically.

Where only qualitative information is available, the interface should not invent percentages.

The system must distinguish an estimated progress assessment from a measured result.

## 42. Progress photographs

The project interface should support chronological progress photographs.

Photographs should be linked to the relevant project, activity or milestone where possible.

The interface should support:

- Initial condition.
- Work in progress.
- Intermediate stages.
- Completed work.
- Before-and-after comparison.

Captions should explain what the photograph shows.

The original image should be preserved.

The system should distinguish capture time from upload or synchronisation time.

Photographs must not be treated as proof of completion unless the relevant authorised review has occurred.

## 43. Daily reporting

The system should support one consolidated end-of-day report per mission, prepared through the Team Clerk workflow.

The report should summarise:

- Work completed.
- Work not completed.
- Workforce information.
- Machinery issues.
- Material requirements.
- Delays.
- Important incidents.
- Outstanding instructions.
- Plans for the next working day.

Short interim updates should remain possible when something important happens.

Urgent safety or operational problems must be reported immediately rather than waiting for the daily report.

## 44. Voice reporting and translation

The project reporting interface should support voice input.

Original Pijin recordings must be preserved.

Where transcription or translation is provided, the system should retain the original audio and identify the translated or transcribed content separately.

Uncertain wording must be flagged.

The system must not silently guess at unclear technical or operational instructions.

Chinese and English support should be available where relevant.

Translations of important instructions must be reviewed by a competent person when accuracy is essential.

## 45. Delays and problems

The project interface should allow field teams to report delays and obstacles.

A delay report should be short and practical.

It should capture:

- Project.
- Affected activity or milestone.
- Date and time.
- Reason for delay.
- Work affected.
- Estimated impact, where known.
- Photographs or voice explanation.
- Proposed recovery action, where appropriate.

The system should not require a detailed formal report for every minor interruption.

Significant delays should remain visible to management.

## 46. Original and revised completion dates

The interface must preserve the original project target dates.

When a delay occurs, the Team Leader may propose a revised completion date.

The system should display:

- Original target date.
- Proposed revised date.
- Reason.
- Estimated impact.
- Management decision.
- Approved revised date, if accepted.

The original target must never be overwritten by a proposed revision.

The system should make overdue status clear even when a revised date has been requested but not approved.

## 47. Weather-related interruptions

The project interface must support weather-related work interruptions.

It should distinguish:

- Normal progress despite weather.
- Partial work interruption.
- Complete work stoppage.
- Formal project suspension.

Team Leaders should be able to stop unsafe work when conditions require it.

They should be able to record the conditions, affected activities, immediate safety measures and relevant photographs or voice reports.

The General Managers decide whether a formal project suspension or wider workforce reallocation is required.

A good-faith safety decision must not be treated as misconduct merely because it affects the schedule.

## 48. Project suspension

The interface should provide a dedicated suspension workflow.

A suspended project should retain:

- Original objectives.
- Approved plan.
- Current progress.
- Assigned Team Leader.
- Assigned Team Clerk, where applicable.
- Outstanding work.
- Outstanding materials and machinery matters.
- Reasons for suspension.
- Management decision.
- Conditions for resumption.

The project must remain visible in management dashboards.

Suspension must not erase the project or its history.

The interface should distinguish a suspended project from an abandoned or completed project.

## 49. Resumption of work

The system should support controlled project resumption.

Before resumption, authorised management users should be able to review:

- Previous progress.
- Outstanding work.
- Current workforce availability.
- Machinery readiness.
- Material availability.
- Updated technical requirements.
- Relevant risks.
- Proposed restart date.

The General Managers retain authority to approve resumption and make the necessary workforce allocations.

The project should retain its original history and clearly identify the new operational period.

## 50. Material requests

Team Leaders should be able to prepare material requests based on technical requirements.

The interface should capture:

- Project.
- Requesting Team Leader.
- Description.
- Material or item.
- Required quantity.
- Unit.
- Required date.
- Reason.
- Relevant photographs or technical references.

Team Leaders should be able to identify unusual or urgent requirements.

The request must remain separate from a purchase order or confirmed purchase.

The General Managers retain the established purchasing approval authority.

The system should show the request status and any management decision.

## 51. Machinery requests

The project interface should allow Team Leaders to request machinery or equipment.

The request should identify:

- Project.
- Required machine or equipment type.
- Expected use.
- Required period.
- Location.
- Operational reason.
- Priority recommendation.

The interface should distinguish a request from an approved allocation.

Machine suitability, operator competence and actual availability must be considered separately.

The system should not automatically allocate a machine merely because a request has been submitted.

## 52. Resource requirements and planning

The project plan should provide a combined view of expected resources.

This may include:

- Workforce.
- Machinery.
- Materials.
- Tools.
- Transport.
- Specialist contractors.
- Other operational requirements.

The interface should identify missing or conflicting resources where possible.

Estimates must remain identifiable as estimates.

The system should not treat a planned quantity as proof that the material has been purchased, delivered or issued.

## 53. Management decision interface

The project interface should provide a clear area for management decisions.

Examples include:

- Approving or rejecting a material request.
- Approving machinery allocation.
- Changing project priority.
- Approving plan revisions.
- Approving a revised completion date.
- Suspending or resuming a project.
- Reallocating workforce.

Each decision should identify:

- Request or proposal.
- Responsible project.
- Decision-maker.
- Decision date.
- Outcome.
- Reason or comments.
- Follow-up action.

The original request and supporting information must remain accessible.

## 54. Outstanding work and unresolved issues

The project overview should maintain visibility of outstanding work and unresolved issues.

Items should not disappear merely because a new daily report has been submitted.

Each significant item should have:

- Description.
- Responsible person.
- Date raised.
- Priority.
- Current status.
- Latest update.
- Required next action.

Old unresolved problems should remain visible according to their operational importance.

The system should not automatically close an issue because it has not received a recent update.

## 55. Acceptance criteria

Work-planning and progress interfaces should be tested to confirm that:

- Approved plans remain distinguishable from proposals.
- Work stages and milestones are understandable.
- Daily work plans are accessible.
- Actual progress is not confused with planned progress.
- Photographs retain their original quality and context.
- Voice recordings and translations remain traceable.
- Delays preserve original target dates.
- Weather interruptions can be reported quickly.
- Suspended projects retain their history and outstanding work.
- Resumption requires the appropriate management decision.
- Material and machinery requests remain separate from approvals and purchases.
- Management decisions are recorded and traceable.

**End of Part 3 of 4.**
# Part 4 — Instructions, Communications and Final Acceptance

## 56. Purpose

This section defines the project interfaces for management instructions, operational communications, acknowledgements and accountability.

The system must ensure that important instructions reach the responsible people and that management can establish whether they have been received and acted upon.

It must distinguish ordinary communication from formal instructions requiring acknowledgement or completion.

## 57. Management instructions

The project interface should provide a dedicated management instructions area.

Instructions should be issued by authorised management users.

Each instruction should identify:

- Instruction reference.
- Description.
- Issuing person.
- Issue date and time.
- Responsible person.
- Relevant project or mission.
- Priority.
- Required action.
- Deadline, where applicable.
- Supporting photographs or documents.

Instructions should be written clearly and remain accessible to the responsible team.

The system should preserve the original instruction.

## 58. Instruction acknowledgement

Team Clerks must acknowledge management instructions assigned to their responsibilities.

The interface should distinguish:

- Issued.
- Delivered to device.
- Read.
- Acknowledged.
- In progress.
- Blocked.
- Completed.
- Cancelled.

Device delivery must not be treated as proof that a person has read or acknowledged an instruction.

Likewise, acknowledgement means that the instruction has been seen, not necessarily that the recipient agrees with it or has completed it.

Unacknowledged instructions should remain visible to management.

## 59. Instruction progress

The responsible Team Clerk should be able to update the instruction status.

Possible responses include:

- Acknowledged.
- In progress.
- Blocked.
- Clarification required.
- Completed.

Where an instruction is blocked, the user should be able to explain why using text, voice or photographs.

A blocked instruction should remain open until management decides what to do.

Management may clarify, modify, reassign, suspend or cancel the instruction.

The original instruction and its history must remain available.

## 60. Instruction responsibility

Each instruction should have one clearly identified accountable owner.

Other people may contribute to completing it.

The system should distinguish the accountable person from supporting personnel.

Reassignment should require the appropriate management authority and preserve the previous responsibility history.

The interface should make outstanding ownership visible.

## 61. Completion and verification

The completion workflow should depend on the nature of the instruction.

Routine administrative tasks may be closed by the responsible Team Clerk.

Significant tasks may require a completion report and General Manager verification.

Where appropriate, completion evidence should include:

- Photographs.
- Description of work completed.
- Relevant measurements or quantities.
- Supporting documents.
- Outstanding matters.

The system should distinguish reported completion from verified completion.

If the result is unsatisfactory, management should be able to return the instruction for further action.

## 62. Project communications

The project interface should provide access to relevant operational communications.

Users should be able to review messages associated with their authorised projects and responsibilities.

Communications may include:

- General project messages.
- Operational updates.
- Requests for clarification.
- Technical discussions.
- Important notifications.
- Management decisions.

The interface should remain practical and familiar.

It should support the established messaging principles without turning ordinary messages into formal approval workflows.

## 63. Communication history

Important project communications should remain traceable.

The system should preserve:

- Sender.
- Recipients.
- Date and time.
- Message content.
- Attachments.
- Delivery status.
- Read status, where available.
- Relevant edits or corrections.

Messages must not be silently erased or rewritten.

Both General Managers should have access to operational communications across the company under the established architecture.

Private personal conversations outside the company system are not part of this project communication model.

## 64. Project notices

The project interface should display relevant company and operational notices.

Only authorised management users should publish official notices.

Notices may be classified as:

- General.
- Operations.
- Staffing.
- Machinery.
- Safety.
- Important.

The interface should identify whether a notice has been read or requires acknowledgement.

Expired or superseded notices should be archived rather than silently disappearing.

## 65. Notifications and escalation

The system should notify responsible users about important project events.

Examples include:

- New management instructions.
- Unacknowledged instructions.
- Blocked tasks.
- Overdue actions.
- Significant project delays.
- Outstanding decisions.
- Safety concerns.
- Material shortages.
- Machinery unavailability.
- Project suspension or resumption.

Escalation should depend on urgency, priority and time outstanding.

Critical unresolved issues should remain visible to both General Managers.

The system should avoid excessive reminders for ordinary messages.

## 66. Offline communications and instructions

Project communications and instructions must support the offline-first architecture.

Where a device is offline, the interface should clearly show whether a message or instruction has been saved locally or delivered centrally.

An instruction must not be marked as delivered or acknowledged merely because it exists on the sender's device.

Offline responses should be queued safely for synchronisation.

The system must preserve the original sender, recipient, timestamps and sequence of actions.

Conflicting changes must be identified for resolution rather than silently overwritten.

## 67. Project documents and attachments

The project interface should provide access to relevant documents and attachments.

Examples include:

- Approved project plans.
- Technical drawings.
- Site photographs.
- Material specifications.
- Supplier documents.
- Delivery records.
- Progress reports.
- Management decisions.
- Safety records.

Documents must remain linked to their relevant project records.

Access must follow the permissions framework.

The interface should distinguish draft documents from approved or issued versions.

## 68. Project completion

The system should provide a controlled project completion workflow.

Before completion, the interface should support review of:

- Original objectives.
- Completed work.
- Outstanding work.
- Final milestones.
- Workforce and machinery matters.
- Material and delivery matters.
- Unresolved issues.
- Supporting photographs and documents.
- Relevant management decisions.

The Team Leader may report that the work is complete.

The General Managers retain the appropriate authority to confirm project completion.

The system should preserve the final status and completion date.

A completed project should remain available for historical reference and reporting.

## 69. Project abandonment

Abandonment must be distinct from suspension.

The interface should require an authorised management decision.

It should record:

- Reason for abandonment.
- Date.
- Decision-maker.
- Work completed.
- Outstanding commitments.
- Remaining resources.
- Relevant financial or contractual matters, where available.

The system must preserve the original project history.

Abandoned projects must remain distinguishable from completed projects.

## 70. Security and audit

All important project actions must be subject to role-based permissions and audit history.

This includes:

- Project creation.
- Priority changes.
- Team assignments.
- Workforce allocations.
- Plan revisions.
- Material and machinery requests.
- Management approvals.
- Instructions.
- Suspensions.
- Resumptions.
- Completion.
- Abandonment.

The system should record who performed the action, when it occurred and the relevant reason or decision.

The interface must not allow users to bypass approval authority through alternative screens or direct record editing.

## 71. Implementation sequence

Suggested implementation order:

1. Project directory and identification.
2. Project overview and status.
3. Team Leader and Team Clerk assignments.
4. Workforce allocation.
5. Project work plans and milestones.
6. Daily work planning.
7. Progress reporting and photographs.
8. Delay and suspension workflows.
9. Material and machinery requests.
10. Management decisions and instructions.
11. Project communications.
12. Completion and abandonment workflows.
13. Offline support and synchronisation.
14. Audit history and permissions.
15. Cross-platform testing and refinement.

The project interface should reuse shared services for employees, machinery, inventory, documents, notifications and communications.

## 72. Testing and acceptance

Testing should cover realistic project situations.

Examples include:

- Creating a new project.
- Assigning a Team Leader.
- Assigning and changing a Team Clerk.
- Transferring employees between projects.
- Preparing a work plan.
- Revising an approved plan.
- Recording daily progress.
- Reporting delays.
- Uploading photographs offline.
- Requesting materials.
- Requesting machinery.
- Issuing and acknowledging instructions.
- Recording blocked tasks.
- Suspending a project.
- Resuming a project.
- Completing or abandoning a project.

Acceptance must confirm that:

- Responsibilities are clear.
- Management authority is preserved.
- Project history remains intact.
- Approved plans are protected.
- Field reporting is practical.
- Instructions remain traceable.
- Offline operation is reliable.
- Outstanding problems remain visible.
- Sensitive records respect permissions.

## 73. Relationship with other project documents

This document must be implemented consistently with:

- UI-001 — User Interface, Dashboards and Navigation Design.
- UI-002 — Dashboard Layout Specifications.
- UI-003 — Forms and Data Entry Design.
- UI-004 — Reports, Documents and PDF Presentation Design.
- UI-005 — Employee, Workforce, Attendance and Payroll Interface Design.
- ARC-001 — Architecture Overview.
- SEC-001 — Security and Access Architecture.
- SYNC-001 — Offline and Synchronisation Architecture.
- INT-001 — Integrations Architecture.
- DM-003 — Projects and Work Assignments Data Model.
- DM-010 — Communications, Instructions and Reporting Data Model.
- DM-014 — Documents, Attachments and Records Management Data Model.
- DM-015 — Notifications, Alerts and Event Management Data Model.
- DM-016 — User Accounts, Roles and Permissions Data Model.
- DM-019 — Workforce Planning, Skills Allocation and Resource Availability Data Model.
- DM-020 — Operational Scheduling, Work Planning and Task Management Data Model.

Any unresolved requirement or conflict must be recorded for review.

## 74. Final design principles

Project management interfaces must connect management decisions with practical field execution.

General Managers retain management authority.

Team Leaders provide technical and operational leadership.

Team Clerks provide administrative coordination and reporting.

Employees must be allocated and tracked without unnecessary bureaucracy.

Plans, instructions, progress and decisions must remain traceable.

The interface must be practical in the field, reliable offline and consistent across all supported platforms.

The ultimate objective is to give management a dependable picture of what is planned, what is happening, what is delayed and what requires a decision.

**End of UI-006 — Projects, Work Planning and Team Coordination Interface Design.**
