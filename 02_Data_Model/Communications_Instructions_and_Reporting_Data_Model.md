# DM-010 — Communications, Instructions and Reporting Data Model

**Document ID:** DM-010  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Module:** Communications, Instructions and Reporting  
**System:** Camp Operations Manager

---

## 1. Purpose and Scope

This document defines the data model and operational requirements for internal company communications and management reporting.

The module must allow management and field personnel to communicate reliably across both camps, coordinate work, issue instructions, report progress and problems, submit requests, record decisions and maintain a clear history of important operational communications.

The module covers:

- Management instructions and task acknowledgement.
- Internal operational messaging.
- Company noticeboard and announcements.
- Daily field reports.
- Requests and management decisions.
- Reported operational issues and their resolution.
- Management briefings and summaries.
- Photographs, voice recordings and supporting documents.
- Communication delivery, acknowledgement and read status.
- Offline communication and synchronisation.
- Historical records, accountability and audit.

The module must integrate with the employee, project, machinery, inventory, purchasing, safety, facilities and future financial modules.

It must not become a complicated bureaucracy that slows down normal field operations.

## 2. Core Design Principles

### 2.1 Management visibility

Both General Managers must have access to all company operational communications, including relevant messages, instructions, reports, requests and decisions.

There must be no hidden operational groups or private company communication channels inside the system that exclude either General Manager.

Personal conversations outside the company system are outside this module.

### 2.2 Clear distinction between communication types

The system must distinguish between:

- A message intended to communicate information.
- An instruction requiring action.
- A request requiring a decision.
- A report describing completed or ongoing work.
- An issue requiring attention or resolution.
- An announcement intended for general awareness.

These must not all be treated as interchangeable messages.

### 2.3 Practical field operation

Field personnel must be able to communicate using short text, photographs and voice recordings.

The system must not require lengthy written reports from personnel who are more comfortable speaking than writing.

### 2.4 Accountability without unnecessary bureaucracy

Important instructions and decisions must be traceable.

Routine messages must not generate unnecessary acknowledgements, reminders or administrative work.

The system should capture useful operational information without forcing people to complete excessive forms.

### 2.5 Original information must be preserved

Voice recordings, photographs and original submitted text must be retained where they form part of an important operational record.

Translations, transcriptions and summaries must remain distinguishable from the original submission.

Uncertain translations must be flagged rather than silently presented as confirmed information.

### 2.6 One coherent communication history

Communications must link to the relevant company, camp, project, mission, employee, machinery or facility records where applicable.

The same information should not need to be entered repeatedly into different modules.

### 2.7 Offline-first operation

Communications must remain usable when internet connectivity or the central server is temporarily unavailable.

Messages, reports and acknowledgements must queue safely and synchronise when connectivity returns.

The system must distinguish between a message created locally, a message synchronised, a message delivered to a device and a message actually read or acknowledged by its intended recipient.

---

## 3. Communication Structure

### 3.1 Company-wide communication

Company-wide communication is available to authorised personnel across both camps.

Examples include:

- General management announcements.
- Company-wide operational changes.
- Important safety notices.
- Major machinery or infrastructure information.
- Changes affecting both camps.
- Management decisions with company-wide consequences.

Both General Managers have full visibility.

### 3.2 Camp-specific communication

Communications may be associated with Camp 1, Camp 2 or another company-defined operating location.

A camp association is a practical organisational filter, not a separate database or company boundary.

Authorised management personnel retain company-wide access.

### 3.3 Project and mission communication

Communications may be linked to:

- A project.
- A work area.
- A temporary mission.
- A machinery assignment.
- A maintenance activity.
- A specific operational problem.

This allows the relevant history to be found from the underlying operational record.

### 3.4 Department and role communication

The system may support operational groups for departments and roles, including:

- Administration.
- Security.
- Workshop and mechanics.
- Transport.
- Construction.
- Operations.
- Warehouse.
- Medical.
- Other company-defined functions.

Group membership must be managed through authorised accounts and roles.

Group membership must not create a hidden management structure or remove either General Manager's company-wide visibility.

### 3.5 Communication ownership

Each important instruction, request, issue or report requiring follow-up must have a clearly identifiable responsible person or management owner.

A communication may have several contributors, but responsibility for the next action must remain clear.

---

## 4. Management Instructions

### 4.1 Purpose

Management instructions are formal operational directions issued by authorised management personnel.

They are distinct from ordinary messages because they require an identifiable recipient, acknowledgement and, where applicable, progress reporting and completion.

Examples include:

- Carrying out a specific repair.
- Preparing a work area.
- Moving machinery.
- Organising a delivery.
- Completing a project activity.
- Investigating an operational problem.
- Implementing a management decision.

### 4.2 Instruction record

Each instruction must have:

- Unique instruction ID.
- Instruction title or short description.
- Detailed instruction.
- Issuing person.
- Responsible recipient.
- Assigned team or department, where applicable.
- Related project, mission or operational record.
- Issue date and time.
- Priority.
- Optional deadline.
- Supporting photographs, voice recordings or documents.
- Required acknowledgement.
- Current status.
- Completion information.

### 4.3 Authority to issue instructions

Both General Managers may issue instructions across the company.

Other authorised personnel may issue instructions within explicitly delegated responsibilities.

The system must distinguish between:

- Management authority.
- Delegated operational authority.
- Technical recommendations.
- Informal suggestions.

A person must not acquire management authority merely because they can create a report or participate in a communication group.

### 4.4 Priority levels

Use three instruction priority levels:

- **Urgent:** Immediate attention required.
- **High:** Important and should be addressed promptly.
- **Normal:** Ordinary operational instruction.

Do not introduce unnecessary priority categories.

### 4.5 Mandatory acknowledgement

Every formal management instruction requires acknowledgement by its accountable recipient.

Acknowledgement confirms that the recipient has seen the instruction.

It does not automatically mean that the recipient agrees with it, has started the work or has completed it.

The system must record:

- Instruction issued.
- Delivery to recipient's device, where known.
- Instruction opened or read, where known.
- Explicit acknowledgement.
- Acknowledgement date and time.
- Person acknowledging.

Device delivery must never be presented as acknowledgement.

An offline device must not be shown as having received an instruction merely because management issued it.

### 4.6 Instruction status

Recommended statuses:

| Status | Meaning |
|---|---|
| Issued | Instruction created and sent |
| Delivered | Reached the recipient's device |
| Acknowledged | Recipient confirmed seeing it |
| In progress | Work has started |
| Blocked | Work cannot proceed |
| Completed | Recipient reported completion |
| Awaiting verification | Management verification required |
| Returned | Management requires further work |
| Cancelled | Management cancelled the instruction |

The system must retain the complete status history.

### 4.7 Blocked instructions

A recipient must be able to report that an instruction is blocked.

They should be able to provide:

- Short explanation.
- Voice recording.
- Photograph.
- Relevant supporting information.

Examples include:

- Missing materials.
- Machinery breakdown.
- Unsafe conditions.
- Unavailable personnel.
- Unclear technical requirements.
- Weather or access problems.

The instruction remains open until management resolves the blockage, changes the instruction, reallocates responsibility or cancels it.

### 4.8 Completion and verification

Routine instructions may be closed by the responsible Team Clerk after reporting completion.

Significant instructions may require management verification before closure.

The instruction category and verification requirement should be established when the instruction is created.

For significant work, completion photographs should be required where practical.

Before-and-after photographs are encouraged when they provide useful evidence.

Management may return unsatisfactory work for correction.

The original instruction, completion report and any subsequent changes must remain in the historical record.

### 4.9 Reassignment and changes

Only authorised management personnel may change the accountable recipient or materially alter an instruction.

The system must retain:

- Original recipient.
- New recipient.
- Person making the change.
- Date and time.
- Reason for reassignment.
- Previous and revised instruction details.

Changes must not silently erase the original direction.

### 4.10 Unacknowledged instructions and escalation

Unacknowledged instructions must remain prominent.

The system should provide reminders and escalate continued failure to acknowledge important instructions to both General Managers.

Reminders must respect offline conditions and must not falsely imply that a recipient has received an instruction.

Urgent instructions must remain visible until acknowledged or otherwise explicitly dealt with by management.

---

## 5. Internal Messaging

### 5.1 Purpose

Internal messaging provides a practical way for authorised personnel to communicate without turning every conversation into a formal instruction or management request.

It should provide familiar messaging functionality while preserving company records and management visibility.

### 5.2 Message record

Each message must support:

- Unique message ID.
- Sender.
- Recipient or group.
- Message content.
- Date and time created.
- Attachments.
- Related camp, project or operational record, where applicable.
- Synchronisation status.
- Delivery status.
- Read status, where available.

### 5.3 Message types

The system should support:

- Text messages.
- Voice recordings.
- Photographs.
- Short video clips where practical.
- Documents and other permitted attachments.

Voice and image communication must be first-class features rather than secondary additions.

### 5.4 Conversations and groups

The system should support:

- Direct operational conversations.
- Camp-specific groups.
- Department groups.
- Project or mission groups.
- Management groups.
- Company-wide announcements through the noticeboard.

Both General Managers must have access to all company operational messages and groups.

There must be no hidden company communication groups.

### 5.5 Delivery and read status

The system should distinguish:

- Created locally.
- Waiting to synchronise.
- Synchronised with the company server.
- Delivered to recipient device.
- Read by recipient, where supported.

For group conversations, management should be able to see which members have read a message where the system can reliably establish that information.

Read status must not be treated as proof that a person understood or agreed with the message.

### 5.6 Offline messaging

Users must be able to compose messages while offline.

Messages must remain safely stored on the originating device until synchronisation succeeds.

The system must:

- Preserve original message content.
- Prevent duplicate messages during repeated synchronisation.
- Retain original creation time and actual server receipt time.
- Show pending messages clearly.
- Avoid falsely displaying undelivered messages as received.

### 5.7 Editing and deletion

Sent operational messages must not be silently altered or erased.

If an authorised correction is necessary, the system should preserve the original message and record the correction.

Administrative deletion, where legally or operationally necessary, must be controlled and audited.

### 5.8 Notifications

Users should receive practical notifications for relevant new messages.

Ordinary messages must not generate excessive reminders or nagging.

Formal management instructions and important safety notifications follow their separate acknowledgement and escalation rules.

### 5.9 Retention and access

Operational messages form part of the company's historical operational record.

Retention and archival rules must be configurable and subject to company policy and applicable legal requirements.

Access must respect account permissions and the requirement that both General Managers can see company operational communications.

---

## 6. Company Noticeboard and Announcements

### 6.1 Purpose

The noticeboard provides a controlled place for official company announcements.

It is not a substitute for direct instructions or urgent emergency communication.

### 6.2 Publishing authority

Only the user or Kyle may publish official company noticeboard announcements.

Other personnel may submit suggestions or information for management consideration, but cannot publish official notices directly.

### 6.3 Announcement record

Each announcement must contain:

- Unique announcement ID.
- Title.
- Announcement text.
- Publishing General Manager.
- Publication date and time.
- Applicable audience.
- Optional attachments.
- Category.
- Optional acknowledgement requirement.
- Active or archived status.

### 6.4 Categories

Use the following categories:

- General.
- Operations.
- Staffing.
- Machinery.
- Safety.
- Important.

Avoid creating excessive categories.

### 6.5 Audience

Announcements may apply to:

- Entire company.
- Camp 1.
- Camp 2.
- Specific departments.
- Selected operational groups.
- Other authorised audiences.

Both General Managers retain full visibility regardless of the selected audience.

### 6.6 Read and acknowledgement tracking

The system should record who has opened an announcement where this can be reliably established.

Management may require explicit acknowledgement for important notices.

Reading a notice and acknowledging it are separate events.

An announcement must not be considered acknowledged merely because it was delivered to a device.

### 6.7 Archiving

Expired or superseded announcements may be archived.

Archiving must not erase the original announcement or its publication and acknowledgement history.

Archived notices must remain searchable by authorised management personnel.

---

## 7. Field Reports and Daily Operational Reporting

### 7.1 Purpose

Field reports provide management with reliable information about work performed, progress, delays, problems and operational conditions.

Reporting must be practical and concise.

The objective is to give management an accurate picture of operations without forcing Team Clerks or field personnel to spend excessive time preparing paperwork.

### 7.2 Daily reporting responsibility

Each Team Clerk is responsible for preparing one consolidated daily report for their assigned mission or project.

The report should combine relevant information from the team rather than generating unnecessary individual reports from every worker.

Where a mission has no Team Clerk, management must establish an appropriate reporting arrangement.

### 7.3 Daily report content

A daily report may include:

- Project or mission.
- Reporting date.
- Team Clerk responsible.
- Team Leader.
- Work areas covered.
- Work completed.
- Progress against planned activities.
- Work remaining.
- Personnel and machinery involved.
- Materials used or required.
- Delays and difficulties.
- Safety concerns or incidents.
- Machinery problems.
- Photographs.
- Voice recordings.
- Other relevant observations.

Not every field must be completed every day.

The report should contain information relevant to the actual work performed.

### 7.4 Short reports and updates

The system must also allow quick operational updates during the day.

Examples include:

- Machinery breakdown.
- Material shortage.
- Unexpected ground conditions.
- Delivery arrival.
- Weather interruption.
- Significant progress.
- Safety concern.

Urgent problems must be reported immediately rather than waiting for the end-of-day report.

### 7.5 Voice reporting

Voice reporting is essential for personnel who are more comfortable speaking than writing.

A user should be able to record a short report without navigating complicated forms.

The system should preserve:

- Original voice recording.
- Recording date and time.
- Sender.
- Related project or mission.
- Transcription, if available.
- Translation, if applicable.
- Confidence or uncertainty indicators.

Original audio must remain available.

An uncertain transcription or translation must not be presented as confirmed fact.

### 7.6 Language support

English and Pijin are essential operational languages.

Chinese and English support is required for Brian.

The system should support other languages where useful in the future.

Translations must be human-reviewable, particularly when they concern:

- Safety.
- Technical instructions.
- Purchasing requirements.
- Quantities and measurements.
- Management decisions.

Where a translation is uncertain, the original recording must remain accessible.

### 7.7 Photographic reporting

Photographs should be easy to attach to reports.

The system should preserve:

- Original image.
- Photographer or submitting account.
- Capture date and time, where available.
- Upload or synchronisation date and time.
- Related project, mission or facility.
- Description or caption, where provided.

The system must distinguish photograph capture time from upload time.

It must not silently replace original photographs with compressed or edited versions.

### 7.8 Report submission and review

A submitted report should have a clear status.

Recommended statuses:

| Status | Meaning |
|---|---|
| Draft | Being prepared |
| Submitted | Sent for management review |
| Received | Stored by the company system |
| Reviewed | Management has reviewed it |
| Follow-up required | Further action is needed |
| Closed | Required follow-up is complete |

Management comments and follow-up actions should remain linked to the original report.

Submitting a report must not automatically imply that every reported issue has been resolved.

### 7.9 Report history

Daily reports must remain linked to their project or mission.

Management should be able to review:

- Daily progress history.
- Previous photographs.
- Outstanding work.
- Reported delays.
- Machinery and material problems.
- Management comments.
- Decisions and follow-up actions.

Historical reports must remain available after a project is completed or archived.

### 7.10 Avoiding excessive reporting

The system should not force Team Clerks to duplicate information already recorded elsewhere.

For example:

- Machinery breakdown details should link to the machinery record.
- Material requests should link to inventory or purchasing.
- Safety incidents should link to DM-008.
- Detailed operational progress should link to the relevant plan, stage, activity or task in DM-020; project-level status and management summaries should link to DM-003.
- Facility defects should link to DM-009.

The daily report should summarise relevant developments and provide links to the underlying records.

---

## 8. Requests and Management Decisions

### 8.1 Purpose

This section defines how operational requests reach management and how decisions are recorded and communicated.

The objective is to give management useful information while avoiding constant interruptions and unstructured requests from individual workers.

### 8.2 Normal request channel

Under normal circumstances, workers should communicate operational requests through their assigned Team Clerk.

The Team Clerk gathers the relevant information and, where necessary, obtains technical input from the Team Leader.

The request is then submitted to management through the system.

This applies to requests such as:

- Additional workers.
- Materials and consumables.
- Tools and equipment.
- Machinery allocation.
- Changes to project arrangements.
- Additional transport.
- Operational difficulties.
- Other resources or assistance.

### 8.3 Exceptions

Normal reporting channels must not delay urgent action.

Workers may contact management directly when there is:

- An emergency.
- A serious safety concern.
- An immediate threat to personnel or equipment.
- Another situation requiring urgent management intervention.

Safety stop-work authority remains governed by DM-008.

### 8.4 Request record

Each formal request should contain:

- Unique request ID.
- Requesting person.
- Team Clerk responsible for submission, where applicable.
- Related Team Leader.
- Camp.
- Project or mission.
- Request category.
- Description.
- Reason and operational justification.
- Required quantity or specification, where applicable.
- Urgency.
- Supporting photographs, voice recordings or documents.
- Submission date and time.
- Current status.
- Management decision.
- Follow-up information.

### 8.5 Request assessment

The Team Clerk is responsible for presenting the request clearly.

The Team Leader provides technical recommendations where required.

Management retains the decision-making authority unless a specific responsibility has been delegated.

The system must distinguish between:

- Original request.
- Technical recommendation.
- Management decision.
- Subsequent action.

A recommendation must not be presented as an approved decision.

### 8.6 Request status

Recommended statuses:

| Status | Meaning |
|---|---|
| Draft | Being prepared |
| Submitted | Sent to management |
| Under review | Management is assessing it |
| Awaiting clarification | More information is required |
| Approved | Management approved the request |
| Partially approved | Only part of the request was approved |
| Rejected | Management declined the request |
| Deferred | Decision postponed |
| In progress | Approved action is being carried out |
| Completed | Required action completed |
| Cancelled | Request withdrawn or cancelled |

The system must preserve status history.

### 8.7 Management decisions

A decision record must contain:

- Unique decision ID.
- Related request or issue.
- Decision-maker.
- Decision date and time.
- Decision itself.
- Reason or explanation where appropriate.
- Conditions or limitations.
- Responsible person for implementation.
- Related instructions.
- Supporting records.

Both General Managers must be able to review company-wide management decisions.

### 8.8 Communicating decisions

The decision must be communicated to the requesting team through an appropriate channel.

Normally, the Team Clerk informs the relevant workers.

The system should record when the decision was communicated and whether acknowledgement is required.

A decision that requires action may generate a formal management instruction.

### 8.9 Delegated authority

The system must support management-defined delegated authority.

For example, a Team Clerk may have authority to approve certain operational requests within an assigned team and defined limits.

The system must record:

- Person holding delegated authority.
- Scope of delegation.
- Applicable team or project.
- Permitted request categories.
- Financial or quantity limits, where relevant.
- Start and end dates.
- Any conditions or restrictions.

Delegated authority must not be inferred from a person's job title alone.

### 8.10 Request history and accountability

The system must retain the complete history of each request, including:

- Original submission.
- Clarifications.
- Technical recommendations.
- Management decisions.
- Revisions.
- Related instructions.
- Completion or cancellation.

A rejected or deferred request must remain available for future reference.

---

## 9. Reported Issues and Follow-up

### 9.1 Purpose

Not every operational problem is a formal request or a safety incident.

This section provides a simple way to record issues that management needs to acknowledge and resolve.

Examples include:

- A recurring operational difficulty.
- An unresolved delivery problem.
- A facility defect.
- A shortage affecting work.
- A communication failure.
- A coordination problem.
- A matter requiring management attention.

Issues involving machinery, inventory, facilities or safety should link to their respective authoritative records.

### 9.2 Issue record

Each issue should contain:

- Unique issue ID.
- Person reporting it.
- Date and time.
- Description.
- Camp.
- Related project, mission or department.
- Priority.
- Supporting evidence.
- Responsible management owner.
- Current status.
- Actions taken.
- Resolution details.

### 9.3 Issue status

Use three simple primary stages:

1. **Reported** — issue submitted and awaiting management attention.
2. **Acknowledged** — either General Manager has taken ownership.
3. **Resolved** — issue has been dealt with.

Additional notes may explain whether an issue is waiting for materials, clarification, external assistance or another action.

The system must retain the full history even after resolution.

### 9.4 Visibility

Important unresolved issues must remain visible on management dashboards until addressed.

Routine issues must not create unnecessary urgent notifications.

Both General Managers must be able to see important company-wide issues and identify who has taken responsibility.

---

## 10. Management Briefings and Operational Summaries

### 10.1 Purpose

Management must receive a concise and useful picture of operations without having to open every message, listen to every voice recording or inspect every individual report.

The system should consolidate relevant information into practical management briefings.

### 10.2 Daily management briefing

The system should prepare a daily briefing before the working shift.

The briefing should include:

- Previous day's project progress.
- Work completed.
- Outstanding or unfinished activities.
- Significant delays and difficulties.
- Today's planned activities and reminders.
- Machinery availability and important breakdowns.
- Diesel stock warnings.
- Attendance exceptions.
- Significant purchases and incoming deliveries.
- Important facility problems.
- Outstanding management instructions.
- Unresolved operational issues.
- Significant safety matters.

The briefing must distinguish between confirmed information, estimates and information that has not yet been reported.

Today's attendance must not be presented as confirmed before the attendance process has actually established it.

### 10.3 Consolidation of field reports

The briefing should extract useful information from daily reports and quick updates.

It should avoid repeating the same event several times simply because it appears in different records.

For example, one machinery breakdown reported by an operator, mechanic and Team Clerk should be presented as one underlying event with its related updates.

### 10.4 Voice and translation summaries

Management should be able to review concise summaries of submitted voice reports.

The original recording must remain available for listening.

A generated summary or translation must be identified as such.

Important or uncertain information must be flagged for review rather than silently treated as confirmed.

### 10.5 Outstanding matters

The briefing must highlight:

- Unacknowledged urgent instructions.
- Instructions blocked or overdue.
- Requests awaiting management decisions.
- Important unresolved issues.
- Significant project delays.
- Critical machinery problems.
- Safety matters requiring management attention.
- Important deliveries or shortages.

Old unresolved problems must not disappear merely because newer reports arrive.

### 10.6 Company and camp views

The briefing should provide:

- A company-wide overview.
- A Camp 1 summary.
- A Camp 2 summary.
- Relevant company-wide support-function information.

Shared resources such as mechanics, management, medical services and warehouse operations must not be incorrectly treated as belonging exclusively to one camp.

### 10.7 Drill-down

Every important briefing item should link to its underlying record.

Management must be able to open the relevant:

- Project.
- Instruction.
- Report.
- Request.
- Decision.
- Machinery record.
- Safety incident.
- Facility record.
- Inventory transaction.
- Delivery record.

The briefing is a summary, not a replacement for the authoritative operational record.

### 10.8 Briefing history

The system should retain previous management briefings.

This will allow management to review what was known at a particular time and compare it with subsequent developments.

A briefing must not silently change historical content after it has been issued.

---

## 11. General Reporting and Report Builder

### 11.1 Purpose

In addition to routine daily reporting, management needs the ability to prepare reports for specific operational, administrative and company purposes.

The system should provide a shared report-generation facility rather than requiring every module to build its own unrelated reporting system.

### 11.2 Report selection

An authorised user should be able to select:

- Report purpose.
- Intended audience.
- Relevant modules.
- Camp or company-wide scope.
- Project or department.
- Reporting period.
- Required level of detail.
- Relevant photographs and attachments.
- Required tables and summaries.

Predefined report templates should be available for common requirements.

A flexible report option should allow management to assemble less common reports.

### 11.3 Report content

Reports may include:

- Executive summaries.
- Operational progress.
- Workforce information.
- Machinery information.
- Inventory and purchasing.
- Safety information.
- Facilities.
- Delays and problems.
- Decisions and instructions.
- Financial information when that module becomes available.

Information must only be included when the generating user is authorised to access it.

### 11.4 Preview and approval

Before issuing a formal report, the user should be able to:

1. Select the report content.
2. Generate a preview.
3. Review figures and information.
4. Add explanatory comments where appropriate.
5. Correct mistakes in the underlying records.
6. Approve and issue the report.

A report must not silently alter underlying operational records.

### 11.5 PDF generation

PDF must be the standard format for formal reports.

All modules must use one shared PDF generation and presentation system.

The design must remain consistent across Linux desktop, macOS, Android and web interfaces.

The default page format should be A4.

Reports must have:

- Consistent typography and spacing.
- Clear headings and section hierarchy.
- Page numbers.
- Report references and dates.
- Appropriate tables and captions.
- Readable photographs.
- Restrained warning and status indicators.
- Consistent company presentation.

The PDF engine must handle pagination properly.

It must avoid:

- Text or images extending beyond page boundaries.
- Overlapping content.
- Unnecessary blank pages.
- Headings stranded at the bottom of pages.
- Tables split in unreadable places.
- Distorted photographs.
- Missing captions or references.

### 11.6 Issued report integrity

Once a formal PDF report has been issued, the issued copy must remain unchanged.

If corrections are required, the system must generate a new version.

Each issued report must record:

- Unique report ID.
- Version.
- Generation date.
- Reporting period.
- Person generating it.
- Approving person, where required.
- Distribution information, where recorded.
- Relationship to previous versions.

### 11.7 Report distribution

Authorised users should be able to distribute reports through approved company channels.

Distribution records should identify the report version and intended recipients.

Sensitive information must be protected according to the recipient's access rights.

---

## 12. Data Relationships and Integration

### 12.1 Central employee identity

All communications must reference the central employee records defined in DM-002.

The system must not create separate employee identities for messaging, reporting, instructions or requests.

Relevant employee information may include:

- Sender and recipient.
- Team Clerk.
- Team Leader.
- Responsible manager.
- Person acknowledging an instruction.
- Person submitting a report.
- Person making a decision.

Employee access and permissions must follow the central account and role model.

### 12.2 Project and workforce integration

Communications concerning work must link to the relevant authoritative records: project identity and project-team appointments in DM-003, operational plans and tasks in DM-020, and workforce allocations in DM-019.

Examples include:

- Daily progress reports.
- Work instructions.
- Delays.
- Requests for additional resources.
- Team Clerk handovers.
- Management decisions.
- Project completion reports.

The communications module records the exchange and its history. Ownership remains separated:
- DM-003 is authoritative for project identity, lifecycle/status, project-team appointments and project-level governance.
- DM-020 is authoritative for operational plans, plan revisions, stages, milestones, tasks, schedules and progress.
- DM-019 is authoritative for workforce requirements, availability, allocations, transfers and allocation history.

Communications records must reference these authoritative records rather than duplicate them.

### 12.3 Machinery and workshop integration

Machinery-related messages, breakdown reports and repair instructions must link to DM-004.

The machinery module remains authoritative for:

- Machine identity.
- Operator assignments.
- Readiness.
- Defects and breakdowns.
- Repair history.
- Maintenance.
- Technical authorisations.

Communications must not create duplicate machinery records.

### 12.4 Inventory and purchasing integration

Material requests, stock shortages, delivery problems and purchasing decisions must link to DM-005 and DM-006.

The communications module records requests and management decisions.

Inventory remains authoritative for physical stock quantities and transactions.

Purchasing remains authoritative for purchase and supplier records.

### 12.5 Kitchen and food integration

Food requests, delivery problems and relevant management decisions may link to DM-007.

The kitchen module remains authoritative for food operations, meal planning and kitchen-related records.

### 12.6 Safety integration

Safety reports and urgent safety communications must link to DM-008.

The safety module remains authoritative for incidents, hazards, corrective actions, safety restrictions and emergency records.

Urgent safety reporting must never be delayed by the normal Team Clerk reporting process.

### 12.7 Facilities integration

Facility defects, utility interruptions and maintenance instructions must link to DM-009.

The facilities module remains authoritative for facility identity, condition, infrastructure and maintenance history.

### 12.8 Future financial integration

Future financial reports and financial decisions may link to the accounting module when developed.

The communications module must not become a second accounting ledger.

Financial figures presented in reports must come from the appropriate authoritative financial records.

### 12.9 System administration and technical alerts

Technical system health alerts must remain distinguishable from ordinary operational communications.

Examples include:

- Server unavailable.
- Database errors.
- Failed backups.
- NAS unavailable.
- Remote backup overdue.
- Storage or disk failure.
- Critical synchronisation problems.
- Security events requiring attention.

System health monitoring must not be replaced by the ordinary messaging system.

Critical technical alerts must nevertheless be visible to both General Managers through the appropriate management alert interface.

---

## 13. Notifications and Escalation

### 13.1 Notification principles

Notifications must help users identify important new information without overwhelming them.

The system must distinguish between ordinary information and matters requiring action.

### 13.2 Notification categories

Possible notification categories include:

- New message.
- New instruction.
- Instruction awaiting acknowledgement.
- Instruction overdue.
- Instruction blocked.
- New request.
- Request awaiting decision.
- New field report.
- Important unresolved issue.
- Safety alert.
- Management announcement.
- Critical system alert.

### 13.3 Notification delivery

Notifications should be delivered through the user's authorised devices.

Where devices are offline, notifications must remain pending until synchronisation is possible.

The system must retain the difference between:

- Notification created.
- Notification synchronised.
- Notification delivered.
- Notification opened.
- Required action acknowledged.

### 13.4 Escalation

Formal escalation rules must be configurable according to priority and communication type.

Urgent safety and emergency matters follow the safety and emergency procedures.

Unacknowledged formal instructions must be escalated as defined in Section 4.

Routine messages must not automatically become management escalations.

### 13.5 Persistent visibility

Important unresolved matters must remain visible until they are addressed.

A user dismissing a notification must not automatically close the underlying instruction, request, issue or incident.

---

## 14. Search, History and Retrieval

### 14.1 Search requirements

Authorised users must be able to search communications by:

- Date or reporting period.
- Sender.
- Recipient.
- Camp.
- Department.
- Project or mission.
- Communication type.
- Priority.
- Status.
- Related machinery, facility or other operational record.
- Keywords where searchable text is available.

### 14.2 Attachment search

Photographs, voice recordings and documents must remain linked to their original communication records.

Where practical, the system should support searching captions, descriptions, transcriptions and document text.

It must not claim to search the contents of audio or photographs unless those contents have actually been processed.

### 14.3 Historical continuity

Completed projects, departed employees and archived communications must remain traceable according to retention policy.

The system must preserve the identity of the original sender even if the person's account is later disabled.

### 14.4 Record relationships

Opening a project should allow authorised users to find its relevant instructions, reports, decisions and communications.

Likewise, opening an instruction or issue should allow the user to navigate to its related project or operational records.

---

## 15. Data Integrity, Security and Privacy

### 15.1 Permanent record identity

Every instruction, message, announcement, report, request, decision and issue must have a unique permanent internal ID.

Changes to titles, descriptions, recipients or status must not create unrelated duplicate records.

### 15.2 Audit history

Important actions must be auditable.

The system should record:

- Record creation.
- Changes to important fields.
- Status changes.
- Acknowledgements.
- Reassignments.
- Management decisions.
- Approvals and cancellations.
- Report generation and approval.
- Administrative corrections.

Audit records must identify the account responsible and the date and time of the action.

### 15.3 Role-based access

Access must follow the central security architecture defined in SEC-001.

Both General Managers must have company-wide visibility and management authority.

Other personnel must only access information permitted by their assigned roles and responsibilities.

Technical administration must not automatically grant business management authority or unrestricted access to confidential operational records.

### 15.4 Sensitive communications

The system must distinguish ordinary operational information from confidential or restricted information.

Examples requiring additional protection include:

- Employee disciplinary matters.
- Confidential management discussions.
- Restricted medical information.
- Sensitive security information.
- Personal employee information.
- Confidential financial information.

Medical information remains governed by DM-008 and its strict clinical privacy requirements.

The general messaging module must not become an unrestricted channel for distributing clinical records.

### 15.5 Message and report integrity

Original messages, submitted reports, voice recordings and photographs must remain preserved according to retention policy.

Corrections and translations must be identifiable as subsequent additions.

The system must not silently replace original evidence.

### 15.6 Data retention and archival

Retention periods must be configurable and reviewed against applicable Solomon Islands legal requirements.

Archiving must preserve the information necessary for historical accountability.

Deletion of important operational records must be controlled and audited.

---

## 16. Offline Operation and Synchronisation

### 16.1 Offline functionality

The module must remain useful when:

- Camp internet connectivity is unavailable.
- Starlink is temporarily down.
- The central server is unavailable.
- A mobile device is outside network coverage.
- A device has not yet returned to the office network.

Users must be able to prepare reports, record voice messages, capture photographs and compose communications offline.

### 16.2 Local storage

Pending communications must be stored safely on authorised devices.

Local copies must be protected by device security and encryption.

The system must not lose unsynchronised reports when the application is closed or the device is restarted.

### 16.3 Synchronisation priority

Synchronisation should prioritise:

1. Urgent safety communications.
2. Formal management instructions and acknowledgements.
3. Important requests and decisions.
4. Operational messages and reports.
5. Supporting photographs and other large attachments.

Large attachments must not unnecessarily delay important operational records.

### 16.4 Duplicate prevention

Every locally created communication must have a stable unique ID.

Repeated synchronisation attempts must not create duplicate messages, instructions, reports or acknowledgements.

### 16.5 Time records

The system should preserve:

- Original device creation time.
- Device or account identity.
- Server receipt time.
- Synchronisation time.
- Subsequent acknowledgement or read time.

If device time is unreliable, the system must not silently present it as verified server time.

### 16.6 Conflict handling

If two authorised users modify the same record while offline, the system must preserve both changes where possible and apply defined reconciliation rules.

It must not silently overwrite one person's work.

Management decisions, instruction changes and report corrections require particular care.

### 16.7 Pending status visibility

Users must be able to see whether their communications are:

- Saved locally.
- Waiting to synchronise.
- Successfully synchronised.
- Failed and requiring attention.

The interface must not imply that a message has reached another person when it remains only on the originating device.

---

## 17. Reporting and Dashboard Integration

### 17.1 General Manager dashboard

The management dashboard should show a concise overview of important communication activity.

It should include:

- Urgent unacknowledged instructions.
- Important blocked instructions.
- Requests awaiting decisions.
- Significant new field reports.
- Important unresolved issues.
- Major management announcements.
- Safety alerts.
- Relevant operational changes.

Both General Managers must see the same underlying company-wide information.

### 17.2 Camp dashboard

Each camp view should show relevant local communication activity.

Examples include:

- Current project reports.
- Local machinery problems.
- Facility interruptions.
- Outstanding instructions.
- Local resource requests.
- Camp-specific safety matters.

Shared company resources must remain visible where they affect that camp.

### 17.3 Role dashboards

Other roles should see information relevant to their responsibilities.

Examples include:

- Team Clerk: instructions, acknowledgement requirements, reports, requests and handovers.
- Team Leader: project reports, technical matters, work instructions and requests requiring input.
- Mechanics: machinery breakdown reports, repair instructions and workshop-related communications.
- Storekeeper: stock requests, delivery notifications and relevant material instructions.
- Cooks: food requests, delivery information and kitchen announcements.

The interface must not expose unrelated confidential information.

### 17.4 Dashboard accuracy

The system must distinguish between:

- Confirmed information.
- Estimates.
- Unverified reports.
- Information awaiting acknowledgement.
- Information awaiting management review.

A missing report must not be interpreted as proof that work was completed successfully.

### 17.5 Drill-down and follow-up

Every dashboard item requiring attention must link to its underlying record.

Management must be able to take action without searching through unrelated messages.

---

## 18. Development Sequence

The module should be developed progressively.

### Phase 1 — Core communications

- Employee and account integration.
- Direct messaging.
- Group conversations.
- Text, voice and photograph attachments.
- Delivery and read status.
- Basic offline message storage and synchronisation.

### Phase 2 — Management instructions

- Instruction creation.
- Assignment and priority.
- Mandatory acknowledgement.
- Status tracking.
- Blocked instructions.
- Completion and verification.
- Escalation.

### Phase 3 — Field reports

- Daily consolidated reports.
- Quick operational updates.
- Voice and photograph reporting.
- Pijin and English support.
- Chinese and English support.
- Report review and history.

### Phase 4 — Requests and decisions

- Formal request submission.
- Technical recommendations.
- Management decisions.
- Delegated authority.
- Follow-up and accountability.

### Phase 5 — Noticeboard and management briefings

- Official announcements.
- Read and acknowledgement tracking.
- Daily management briefing.
- Consolidated reporting.
- Outstanding matter summaries.

### Phase 6 — Advanced reporting

- Flexible report builder.
- PDF generation.
- Report approval and versioning.
- Advanced search and historical retrieval.
- Cross-module reporting.

### Phase 7 — Advanced integration

- Full dashboard integration.
- Advanced notification and escalation.
- Improved translation and transcription workflows.
- Performance and reliability improvements.
- Expanded mobile, desktop and web functionality.

The module must be useful at each development stage rather than requiring every feature to be completed before field testing begins.

---

## 19. Acceptance Criteria

The communications, instructions and reporting module will be considered ready for initial operational use when:

1. Both General Managers can access all company operational communications.
2. Authorised users can exchange text messages, voice recordings and photographs.
3. Direct conversations and operational groups function correctly.
4. Delivery, read and acknowledgement states are clearly distinguished.
5. Formal management instructions can be issued and assigned.
6. Every formal instruction requires explicit acknowledgement.
7. Blocked instructions can be reported and escalated.
8. Completion and management verification can be recorded.
9. Original instructions and subsequent changes remain traceable.
10. Only authorised management personnel can publish official noticeboard announcements.
11. Announcements support audience selection and optional acknowledgement.
12. Team Clerks can submit consolidated daily reports for their assigned missions.
13. Field personnel can submit short voice and photographic updates.
14. Original voice recordings and photographs remain available.
15. English, Pijin and Chinese language requirements are supported through the appropriate interfaces.
16. Uncertain transcriptions and translations are clearly identified.
17. Formal operational requests can be submitted and tracked.
18. Technical recommendations and management decisions remain distinguishable.
19. Delegated authority can be configured and audited.
20. Important unresolved issues remain visible until addressed.
21. Management can receive a consolidated daily briefing.
22. Reports can be generated, previewed, approved and issued as PDFs.
23. Issued reports remain unchanged, with corrections handled through new versions.
24. Communications link to the relevant underlying operational records.
25. Offline messages, instructions, acknowledgements and reports synchronise without data loss or duplication.
26. Access controls protect confidential and restricted information.
27. Search and historical retrieval work across the authorised communication records.
28. Critical information is not hidden by ordinary notification dismissal or dashboard customisation.

---

## 20. Outstanding Decisions and Validation

The following matters require validation during implementation and field testing:

- Final communication retention periods.
- Exact notification and escalation timing.
- Which instruction categories require management verification before closure.
- Which announcements require mandatory acknowledgement.
- Final account and group membership arrangements.
- Practical voice recording and attachment size limits.
- Translation and transcription service selection.
- Human review arrangements for important translations.
- Final report templates and company presentation.
- PDF approval requirements for different report categories.
- Legal requirements governing retention, privacy and electronic records in Solomon Islands.

These details should be established without delaying the development of the basic operational workflows.

---

## 21. Document Status

**Document ID:** DM-010  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Scope:** Internal messaging, management instructions, noticeboard, field reporting, requests, decisions, issue tracking, management briefings and general reporting.

This document establishes the initial logical data model and operational requirements for the Camp Operations Manager communications and reporting module.

Future revisions must preserve the distinction between ordinary communication, formal instructions, requests, management decisions, operational reports and safety incidents.

The module must support clear management accountability while remaining practical for personnel working in remote camps with limited connectivity and different language and literacy capabilities.

