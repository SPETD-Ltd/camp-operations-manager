# UI-002 — Dashboard Layout Specifications

**Document ID:** UI-002  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Document category:** User Interface and Dashboard Design  
**Project:** Camp Operations Manager

# Part 1 — General Manager Dashboard

## 1. Purpose

This document defines the practical layout and behaviour of the dashboards used by the different roles within Camp Operations Manager.

It translates the general interface principles established in UI-001 into concrete screen specifications.

The General Manager dashboard is the first and most important dashboard to define.

It must provide a reliable company-wide operational overview and allow management to identify important developments, unresolved problems and decisions requiring attention.

The dashboard should reduce the need to open multiple modules simply to understand the current situation.

## 2. General Manager dashboard objectives

The dashboard must allow a General Manager to understand the company's current situation quickly.

It should answer:

- What is happening across the company?
- What is happening at Camp 1?
- What is happening at Camp 2?
- Which projects are progressing normally?
- Which projects are delayed, suspended or at risk?
- Which machines are unavailable or restricting operations?
- Are there important workforce or attendance issues?
- Are materials or deliveries preventing work?
- Are there safety or environmental matters requiring attention?
- Which instructions, requests or decisions remain outstanding?
- Are there critical legal, financial or administrative deadlines?
- Is the application and its infrastructure functioning correctly?

The dashboard must distinguish operational problems from technical system problems.

## 3. Overall layout

The proposed desktop layout should follow this order:

1. Application header and navigation.
2. Compact company-wide overview.
3. Camp 1 and Camp 2 operational summaries.
4. Attention and exception list.
5. Outstanding management decisions.
6. Detailed operational panels.
7. Upcoming activities and deadlines.
8. System health information.

The attention and exception list must remain immediately below the compact overview.

This is intentional: management should see important problems before spending time reviewing routine operational details.

The layout should be responsive and adapt to smaller displays without changing this information hierarchy.

## 4. Application header

The dashboard header should contain:

- Company identity.
- Current page title.
- Main navigation access.
- Search access.
- Notification indicator.
- User identity.
- Current connection and synchronisation status.
- Access to authorised personal preferences.

The header should remain consistent across modules.

Critical system warnings should not be hidden behind an ordinary notification icon.

## 5. Compact company-wide overview

The upper dashboard section should display a small number of high-value indicators.

Suggested indicators include:

### 5.1 Overall operational status

A concise company-wide status based on current operational information.

Possible descriptions:

- Normal operations.
- Operations requiring attention.
- Significant operational disruption.
- Critical situation.

The status must be based on defined conditions and verified information.

It must not be calculated from arbitrary averages that conceal serious individual problems.

### 5.2 Projects

Display:

- Active project count.
- Projects at risk.
- Overdue projects.
- Suspended projects.
- Projects completed during the selected reporting period.

Each figure should link to the relevant project list.

### 5.3 Workforce

Display:

- Active workforce.
- Attendance information for the latest completed reporting period.
- Important attendance exceptions.
- Significant workforce shortages.

Incomplete attendance records must be clearly identified.

### 5.4 Machinery

Display:

- Machines available.
- Machines in use.
- Machines under repair.
- Machines restricted or unavailable.
- Important machinery shortages affecting operations.

Machine counts must reflect actual recorded status, not assumed availability.

### 5.5 Safety and environment

Display:

- Serious unresolved incidents.
- Important safety actions.
- Significant environmental incidents.
- Outstanding corrective actions.

Sensitive medical information must never appear in the general dashboard.

### 5.6 Materials and deliveries

Display:

- Critical stock shortages.
- Important pending deliveries.
- Material shortages affecting active projects.
- Significant receiving discrepancies.

A purchase request must not be counted as stock physically received.

### 5.7 Management decisions

Display:

- Requests awaiting approval.
- Significant issues requiring a decision.
- Project changes awaiting approval.
- Important unresolved escalations.

The dashboard should make it easy to open the underlying request.

## 6. Camp 1 and Camp 2 panels

The company overview should be followed by separate Camp 1 and Camp 2 panels.

Each panel should provide a concise operational summary.

Suggested information:

- Current camp operational status.
- Active projects.
- Workforce overview.
- Machinery availability.
- Significant safety matters.
- Critical stock shortages.
- Important deliveries.
- Unresolved camp-specific issues.

The two panels should use identical layouts and status terminology.

Management should be able to compare the camps without treating them as separate companies.

Selecting a camp panel should open its detailed operational overview.

## 7. Attention and exception list

This section is the primary management working area.

It should display important problems and exceptions requiring attention.

Each entry should show:

- Short description.
- Camp, project or department.
- Severity or priority.
- Date and time reported.
- Responsible person, if known.
- Current status.
- Relevant history or latest update.
- Direct access to the underlying record.

Examples include:

- Machinery breakdown preventing project progress.
- Critical diesel shortage.
- Serious safety incident.
- Delayed material delivery.
- Project milestone overdue.
- Team Clerk unable to complete an instruction.
- Important unresolved workforce issue.
- Contract or permit deadline approaching.
- Critical backup failure.

The list should prioritise severity, operational impact and age of unresolved problems.

Older unresolved problems must not disappear simply because newer notifications arrive.

The system should avoid duplicate entries for the same underlying problem.

## 8. Outstanding management decisions

A separate section should identify matters that require an actual management decision.

Examples include:

- Purchase approval.
- Additional workforce allocation.
- Machinery reallocation.
- Project plan revision.
- Revised completion date.
- Significant expenditure.
- Contractual approval.
- Formal suspension or restart.
- Escalated operational requests.

Each item should identify:

- Decision required.
- Person or team requesting it.
- Reason.
- Relevant project or camp.
- Date submitted.
- Priority.
- Supporting information.
- Current approval status.

The interface should distinguish decisions awaiting management action from actions already approved but awaiting implementation.

## 9. Detailed operational panels

Below the immediate attention areas, the dashboard should provide expandable or directly accessible summaries.

These may include:

### Projects

- Project status.
- Latest progress.
- Outstanding milestones.
- Delays and risks.
- Suspended work.

### Machinery and workshop

- Current availability.
- Repairs in progress.
- Machines expected to be unavailable.
- Important parts shortages.

### Workforce

- Attendance exceptions.
- Workforce allocation.
- Important shortages.
- Pending employment administration.

### Inventory and purchasing

- Low stock.
- Pending purchases.
- Expected deliveries.
- Receiving discrepancies.

### Safety and environment

- Important incidents.
- Outstanding corrective actions.
- Environmental concerns.

### Communications and instructions

- Unacknowledged instructions.
- Important blocked work.
- Outstanding reports.
- Escalated issues.

These panels should provide summaries rather than duplicate the full functionality of their respective modules.

## 10. Upcoming activities and deadlines

The dashboard should provide a forward-looking view.

Examples include:

- Planned project milestones.
- Scheduled machinery servicing.
- Expected deliveries.
- Contract renewals.
- Permit expiries.
- Insurance renewals.
- Important inspections.
- Regulatory reporting deadlines.
- Planned workforce or operational changes.

Users should be able to select an item and open its underlying record.

The system must distinguish confirmed dates from proposed or estimated dates.

## 11. System health panel

System health must be presented separately from operational status.

It should include important information about:

- Main server availability.
- Database health.
- Local NAS backup status.
- Remote backup status.
- Last successful backup.
- Device synchronisation problems.
- Storage capacity.
- Critical software or security errors.

Serious problems should also generate immediate alerts.

Routine system information may be displayed in a compact panel.

Technical details should be accessible to authorised administrators without overwhelming ordinary operational users.

## 12. Dashboard interaction

Every important indicator and summary should link to the relevant underlying records.

The dashboard must not become a collection of decorative numbers.

Users should be able to move from a summary to the underlying detail and return without losing their place.

Where an action can be performed directly from the dashboard, it must follow the same permissions and approval rules as the relevant module.

**End of Part 1 of 4**
# Part 2 — Priorities, Filters, Interaction and Management Controls

## 13. Priority and severity model

The dashboard must distinguish urgency from ordinary operational importance.

A common priority model should be used throughout the application.

Suggested levels:

- **Critical:** Immediate danger, serious operational disruption, major system failure or another matter requiring urgent intervention.
- **High:** Significant problem requiring prompt management attention.
- **Normal:** Important operational matter requiring attention through normal management workflow.
- **Low:** Informational matter or minor issue that can be handled through routine administration.

The system should also identify the operational status of each item.

Priority and status are different concepts.

For example, a high-priority machinery repair may remain in progress for several days. Its priority should not automatically decrease merely because it has been open for some time.

## 14. Ordering of attention items

The attention and exception list should use consistent ordering rules.

The suggested order is:

1. Critical safety and emergency matters.
2. Critical system failures affecting data integrity or availability.
3. Serious operational disruptions.
4. High-priority unresolved issues.
5. Blocked projects or essential resources.
6. Important overdue actions.
7. Other outstanding matters.

Within a priority level, the system should consider:

- Operational impact.
- Age of the unresolved issue.
- Whether the problem is blocking other work.
- Whether a responsible person has been assigned.
- Whether management action is required.

The system must not allow a newly created minor notification to push an older serious problem out of view.

## 15. Persistent unresolved issues

Important problems should remain visible until they are properly addressed.

The dashboard must distinguish:

- Newly reported.
- Acknowledged.
- Under investigation.
- Action in progress.
- Awaiting external response.
- Resolved.
- Closed.

Closing an issue must require an appropriate reason or resolution record where applicable.

A resolved issue should remain available in the historical record.

If the same problem reappears, the system should allow it to be reopened or linked to a new occurrence without destroying the original history.

## 16. Dashboard filters

The General Manager dashboard should provide practical filtering options.

Suggested filters include:

- Entire company.
- Camp 1.
- Camp 2.
- Individual project.
- Department.
- Priority.
- Operational status.
- Responsible person.
- Reporting period.

The default view should always be the entire company.

Filters should narrow the displayed information without changing underlying permissions or data.

The selected filter should be clearly visible.

Users should be able to return to the full company view easily.

Critical alerts must remain visible even when ordinary filters are applied.

## 17. Time periods and information freshness

The dashboard should distinguish current status from information accumulated over a selected reporting period.

Examples include:

- Current machinery availability.
- Latest completed attendance period.
- Project progress over the last seven days.
- Incidents during the current month.
- Purchases during a selected period.
- Outstanding actions as of the current time.

Every time-dependent summary should identify its relevant period or last update.

The application should display when information was last updated where this affects its reliability.

An old report must not be presented as current information.

## 18. Information quality and uncertainty

Management decisions depend on reliable information.

The dashboard must distinguish:

- Confirmed information.
- Reported but unverified information.
- Estimates.
- Missing information.
- Information awaiting approval.
- Information recorded offline and not yet synchronised.

Examples:

A Team Leader may report that a machine is broken, but the mechanic may not yet have inspected it. The dashboard should show the report as awaiting technical assessment rather than presenting a confirmed diagnosis.

A project with no recent report should be identified as lacking a current update rather than automatically marked on track.

The system must not manufacture certainty from missing information.

## 19. Management action controls

The dashboard should provide direct access to authorised management actions.

Possible actions include:

- Approve or reject a request.
- Assign responsibility.
- Request clarification.
- Return a report for additional information.
- Change priority.
- Escalate an issue.
- Reassign an administrative responsibility.
- Approve a proposed project change.
- Record a management decision.
- Open the relevant operational record.

Actions must follow the approval and delegation rules defined elsewhere in the system.

The dashboard must not bypass approval workflows merely because an action is convenient to perform there.

## 20. Management decision history

Important management decisions should be recorded and accessible from the dashboard.

Each decision should retain:

- Decision reference.
- Original request or issue.
- Decision-maker.
- Decision date and time.
- Decision outcome.
- Reason or explanation.
- Conditions, if any.
- Person or team responsible for implementation.
- Implementation status.
- Supporting documents or communications.

The original request must remain preserved.

A decision must not silently replace the request or erase previous discussion.

## 21. Management overview and drill-down

The dashboard should provide several levels of detail.

For example:

**Company overview → Camp overview → Project overview → Individual operational record.**

The user should be able to move between these levels without losing the original context.

A summary indicator should open the filtered list supporting its value.

For example, selecting the number of unavailable machines should display the actual machines contributing to that count.

The application should not present summary figures that cannot be traced to their underlying records.

## 22. Dashboard refresh and live updates

The dashboard should update as new information becomes available.

Important events should appear without requiring the General Manager to repeatedly reload the entire application.

Examples include:

- A serious incident reported.
- A machine becoming unavailable.
- An important instruction remaining unacknowledged.
- A project being suspended.
- A critical stock warning.
- A failed backup.
- An approval request submitted.

Updates must respect synchronisation and data freshness.

Information recorded on an offline device must not appear as centrally received until it has actually synchronised.

The interface should indicate when information is being refreshed or when the displayed data may be outdated.

## 23. Two General Managers

Both General Managers must have access to the same company-wide operational information and management authority.

The dashboard should support independent personal preferences without creating separate versions of company status.

The system must preserve:

- Shared underlying records.
- Shared decisions and approvals.
- Shared issue history.
- Shared operational visibility.
- Independent dashboard layout preferences, where enabled.

If one General Manager records a decision, the other should see that decision once it has synchronised.

The system should clearly identify which General Manager made the decision.

The dashboard must not suggest that the two General Managers operate separate company databases or independent operational structures.

## 24. Company-wide and camp-level context

The General Manager should be able to switch between company-wide and camp-level views.

However, the company-wide view must remain the default.

Camp-level filtering should not hide issues that affect both camps or the company as a whole.

Some problems may have consequences beyond the location where they originated.

For example, a machinery shortage, supplier delay, financial restriction or system failure may affect several projects or both camps.

The system should identify the wider impact where known.

## 25. Dashboard display density

The General Manager dashboard should prioritise information density without becoming visually crowded.

The initial view should show the most important information.

Secondary information may be displayed through expandable panels, linked lists or detailed module screens.

The dashboard should avoid:

- Excessive decorative graphics.
- Large charts that communicate little useful information.
- Repeated figures in several panels.
- Unnecessary animations.
- Long lists of routine notifications.
- Colour used without clear meaning.

Charts should be used only when they help explain trends, comparisons or operational performance.

## 26. Desktop and mobile management views

The General Manager dashboard must work on both desktop and mobile devices.

Desktop should provide the complete management overview with several panels visible together.

On a smaller screen, the same information should be presented in a sensible vertical order.

Critical matters, outstanding decisions and the latest operational status must remain easy to access.

The mobile version must not omit important management functions merely because the display is smaller.

Complex approvals or detailed reviews may be easier on desktop, but the user should still be able to identify and respond to urgent matters from a mobile device.

## 27. Dashboard auditability

Important actions initiated from the dashboard must create the same audit records as actions performed within their respective modules.

The system should record:

- User.
- Date and time.
- Action.
- Record affected.
- Previous and new status, where applicable.
- Reason, where required.
- Approval or rejection outcome.

Dashboard shortcuts must never bypass the system's normal audit and permission controls.

**End of Part 2 of 4**
# Part 3 — Operational and Administrative Role Dashboards

## 28. Team Leader dashboard

The Team Leader dashboard should focus on the practical execution of the assigned project or mission.

It should provide a clear picture of what the team is expected to accomplish, what resources are available and what requires technical attention.

### 28.1 Main dashboard layout

The proposed order is:

1. Assigned project or mission.
2. Current operational status.
3. Today's work plan.
4. Workforce and machinery allocation.
5. Outstanding instructions.
6. Progress and milestones.
7. Material and equipment requirements.
8. Delays, risks and safety matters.
9. Reports and communications.

### 28.2 Project overview

The main project panel should show:

- Project name and reference.
- Project location.
- Current status.
- Team Leader responsibility.
- Assigned Team Clerk, where applicable.
- Current stage of work.
- Target completion date.
- Latest reported progress.
- Important outstanding work.

The Team Leader should be able to open the full project record directly.

### 28.3 Daily work plan

The dashboard should present the work planned for the current day.

It should include:

- Planned activities.
- Work sequence.
- Relevant milestones.
- Assigned workforce.
- Required machinery.
- Expected materials.
- Important instructions.

The plan must distinguish management-approved work from proposed changes.

### 28.4 Workforce and machinery

The Team Leader should see the employees and machines currently assigned to the project.

Information should include:

- Assigned employees.
- Temporary workforce changes.
- Machinery available.
- Machinery unavailable or restricted.
- Important skill or authorisation limitations.
- Resource shortages.

The dashboard should allow the Team Leader to submit recommendations and requests without implying that they have final authority over company-wide allocation.

### 28.5 Progress and delays

The Team Leader should be able to report:

- Work completed.
- Work in progress.
- Work not completed.
- Reasons for delay.
- Problems affecting progress.
- Proposed recovery actions.
- Revised completion estimates.

Voice and photographs should be supported.

Original reports must remain available in the project history.

### 28.6 Safety and technical decisions

Safety concerns must be immediately accessible.

The Team Leader should be able to stop unsafe work and report the circumstances.

Technical questions and proposed changes should be submitted through the relevant workflow.

The dashboard should not delay an urgent safety action behind an ordinary administrative form.

## 29. Team Clerk dashboard

The Team Clerk dashboard should be a practical administrative control centre for the assigned project or mission.

It should help the Team Clerk organise instructions, reports, requests, communications and outstanding administrative work.

### 29.1 Main dashboard layout

The proposed order is:

1. Assigned project or mission.
2. Important management instructions.
3. Instructions awaiting acknowledgement.
4. Instructions in progress or blocked.
5. Daily reporting requirements.
6. Workforce administration.
7. Requests and outstanding responses.
8. Material and delivery acknowledgements.
9. Communications and handover.

### 29.2 Instructions

The instruction panel should clearly distinguish:

- New instructions.
- Instructions awaiting acknowledgement.
- Instructions acknowledged.
- Instructions in progress.
- Blocked instructions.
- Completed instructions.

The Team Clerk must be able to acknowledge each instruction.

Acknowledgement confirms that the instruction has been seen, not necessarily completed or agreed with.

### 29.3 Daily reporting

The dashboard should show whether the daily report has been prepared and submitted.

It should support:

- Short written updates.
- Voice recordings.
- Photographs.
- Consolidated reports.
- Clarifications.
- Submission status.

The Team Clerk should be able to see which information is missing before submitting the consolidated report.

### 29.4 Requests and issues

The Team Clerk should be able to record requests and issues from the assigned team.

Examples include:

- Additional workforce.
- Materials.
- Machinery.
- Tools.
- Project difficulties.
- Delivery problems.
- Administrative assistance.

The dashboard should show whether a request is:

- Being prepared.
- Submitted.
- Awaiting management decision.
- Approved.
- Rejected.
- Returned for clarification.
- Completed.

### 29.5 Handover

The dashboard should provide access to current responsibilities and outstanding work when a Team Clerk changes assignment.

Outgoing and incoming personnel should be able to review relevant records and acknowledge the handover.

## 30. Mechanics dashboard

The mechanics dashboard should prioritise machinery condition, repairs and workshop readiness.

It should not resemble an ordinary administrative dashboard.

### 30.1 Main dashboard layout

The proposed order is:

1. Critical breakdowns.
2. Machinery unavailable or restricted.
3. Repairs in progress.
4. Parts required.
5. Machinery expected to be unavailable tomorrow.
6. Inspection and defect reports.
7. Upcoming servicing.
8. Completed repair history.

### 30.2 Machinery status

Each machine should display:

- Machine identity.
- Type and description.
- Current location.
- Current project.
- Current status.
- Latest inspection.
- Outstanding defects.
- Assigned operator, where relevant.

The mechanics should be able to open the full machinery history.

### 30.3 Workshop work

The dashboard should provide a practical list of work requiring attention.

Each repair entry should show:

- Machine.
- Reported problem.
- Date reported.
- Current diagnosis, if available.
- Repair status.
- Parts required.
- Work remaining.
- Expected readiness, if known.

The system should allow mechanics to organise their technical work without imposing an unnecessary workshop management hierarchy.

### 30.4 End-of-day readiness

The dashboard should provide a clear end-of-day summary.

The four important categories are:

- Available tomorrow.
- Unavailable tomorrow.
- Restricted.
- Uncertain.

Machines expected to be unavailable should include a brief explanation.

This information should be available to management before the next working day.

## 31. Storekeeper dashboard

The storekeeper dashboard should focus on physical stock movements and inventory accuracy.

### 31.1 Main dashboard layout

The proposed order is:

1. Critical low-stock warnings.
2. Goods expected.
3. Deliveries awaiting receipt.
4. Stock issues awaiting processing.
5. Returns.
6. Discrepancies and damaged goods.
7. Current stock overview.
8. Stocktaking and replenishment.

### 31.2 Stock overview

The storekeeper should be able to identify:

- Item description.
- Current physical quantity.
- Unit of measurement.
- Storage location.
- Minimum stock level, where configured.
- Recent stock movements.
- Relevant warnings.

Quantities must use consistent units.

For example, liquids should normally be recorded in litres.

### 31.3 Deliveries and receipts

The dashboard should provide a clear workflow for:

- Goods expected.
- Goods physically received.
- Quantity verification.
- Condition checks.
- Discrepancy reporting.
- Receipt acknowledgement.

Purchasing approval and physical receipt must remain separate processes.

### 31.4 Stock issues and returns

The interface should support quick recording of:

- Item issued.
- Quantity.
- Recipient.
- Project or department.
- Date.
- Return, where applicable.
- Condition on return.

The system should not automatically attribute missing or damaged items to an individual without an appropriate review.

## 32. Kitchen and cook interface

The kitchen interface should prioritise simple visual operation.

### 32.1 Main screen

The main screen should display large visual choices for common tasks.

Examples include:

- View today's food requirements.
- Prepare a food request.
- Confirm a delivery.
- Report missing items.
- Report damaged or incorrect goods.
- View important kitchen instructions.

### 32.2 Food identification

Food items should be represented by recognisable photographs or illustrations.

The user should be able to select an item without needing to type its name.

Where quantities are required, the system should provide simple visual selection and confirmation.

### 32.3 Delivery confirmation

The cook should be able to confirm whether requested food items were received.

The interface should make it easy to identify:

- Correct item received.
- Item missing.
- Wrong item supplied.
- Incorrect quantity.
- Damaged or unsuitable goods.

Photographs and voice reporting should be available.

### 32.4 Language and accessibility

The interface should use minimal written text.

Language selection should be available where needed.

The design should be tested with the actual cooks rather than assuming that a conventional form is suitable.

## 33. Purchasing interface

The purchasing interface should support clear and accurate purchasing requests.

### 33.1 Main screen

It should display:

- New requests.
- Requests awaiting approval.
- Approved requests.
- Purchases in progress.
- Goods awaiting collection or delivery.
- Completed purchases.
- Outstanding discrepancies.

### 33.2 Item identification

Each request should provide:

- Exact item description.
- Photograph or reference where useful.
- Quantity.
- Unit.
- Required location.
- Requesting person or department.
- Relevant project.
- Priority.
- Approval status.

### 33.3 Chinese and English support

The purchasing interface must support Chinese and English.

Descriptions and item references should remain clear in both languages.

The interface should allow a purchaser to request clarification when the requested item cannot be identified accurately.

Substitutions must not be silently accepted.

### 33.4 Purchasing authority

The interface must distinguish routine purchasing activity from purchases requiring management approval.

A purchasing user must not be given implied authority to approve purchases merely because the application provides access to purchasing records.

## 34. Other specialist role dashboards

Additional dashboards may be required for:

- Transport and fleet personnel.
- Security personnel.
- Medical personnel.
- Health and safety personnel.
- Environmental specialists.
- Project administrators.
- Other authorised specialists.

Their layout should be based on actual responsibilities and workflows.

For example, transport personnel may require a view of assigned journeys, vehicles, drivers, deliveries and outstanding vehicle defects.

Medical personnel require a highly restricted interface for authorised medical records.

Security personnel require access to relevant site access and security information without unnecessary access to unrelated employee or commercial records.

The dashboard design should remain role-based and permission-controlled.

**End of Part 3 of 4**
# Part 4 — Shared Dashboard Behaviour, Security and Implementation

## 35. Common dashboard structure

All dashboards should follow a shared structural design.

Although the information differs by role, the following elements should remain consistent:

- Application header.
- Main navigation.
- Dashboard title.
- Connection and synchronisation status.
- Notifications.
- Primary information panels.
- Outstanding actions.
- Relevant history and links.

Users moving between modules should not have to learn a completely different interface each time.

The visual identity and behaviour of common components must follow UI-001.

## 36. Dashboard access and permissions

Dashboard content must be determined by the user's assigned role and permissions.

The dashboard must not provide access to information merely because it is displayed in a shared panel.

Examples:

- A Team Leader sees information relevant to assigned projects and authorised responsibilities.
- A Team Clerk sees assigned administrative information.
- Mechanics see technical machinery and workshop information.
- Storekeepers see authorised inventory information.
- Medical personnel see restricted medical information.
- Both General Managers retain company-wide operational visibility.

Sensitive information must remain protected even when records are linked from other modules.

The application must enforce permissions at the data and service level, not merely hide buttons or panels in the interface.

## 37. Shared notifications

All dashboards should use the same notification framework.

Notifications should be relevant to the user's responsibilities.

Examples include:

- New instructions.
- Requests for acknowledgement.
- Assigned actions.
- Approval decisions.
- Blocked work.
- Machinery defects.
- Delivery updates.
- Safety warnings.
- Relevant deadlines.
- Synchronisation problems.

Notifications should link to their underlying records.

The application should distinguish between:

- Informational notification.
- Required acknowledgement.
- Action required.
- Approval required.
- Critical alert.

Reading a notification must not automatically acknowledge an instruction or complete an action.

## 38. Dashboard refresh and data freshness

Dashboards should display updated information as it becomes available.

The system should identify when information was last updated where this affects its reliability.

Examples include:

- Last machinery status update.
- Latest project progress report.
- Latest completed attendance record.
- Latest stock count.
- Last successful synchronisation.

If information is outdated, the dashboard should make this clear.

The system must not present an old status as confirmed current information.

## 39. Offline dashboard behaviour

Dashboards must remain useful when devices are disconnected.

Users should be able to access authorised locally available information and continue permitted work.

The dashboard should clearly identify:

- Offline operation.
- Pending changes.
- Pending uploads.
- Last successful synchronisation.
- Failed synchronisation.
- Records requiring conflict resolution.

Where data is unavailable locally, the system should explain that limitation.

An offline action must not be presented as received by the central system until synchronisation succeeds.

## 40. Synchronisation and priority

The dashboard should reflect the shared synchronisation strategy.

Important operational records should synchronise before large media files where practical.

The interface should distinguish:

- Saved locally.
- Waiting to synchronise.
- Synchronising.
- Successfully synchronised.
- Failed.
- Requires attention.

Photographs and audio files may remain queued while the underlying operational report is synchronised, provided the record clearly identifies the missing attachment.

Users must not be misled into believing that all supporting evidence has reached the central system when it has not.

## 41. Critical alerts

Critical alerts must remain visible regardless of ordinary dashboard filtering or personal customisation.

Examples include:

- Serious safety incidents.
- Emergency situations.
- Major machinery or operational disruptions.
- Critical database or server failures.
- Backup failures threatening company data.
- Serious security incidents.

Critical alerts should identify:

- Nature of the problem.
- Affected location or system.
- Date and time.
- Known impact.
- Responsible person, where assigned.
- Required response.
- Current status.

A critical alert must remain active until an authorised resolution or closure process has been completed.

The system should not allow users to dismiss a critical problem simply to clear the dashboard.

## 42. Dashboard personalisation

Users may be permitted to personalise non-critical dashboard elements.

Examples include:

- Panel arrangement.
- Display density.
- Preferred language.
- Shortcuts.
- Selected non-critical summaries.

Personalisation must not:

- Change permissions.
- Remove mandatory information.
- Hide critical alerts.
- Alter operational records.
- Change business rules.
- Modify another user's dashboard without authorisation.

The default dashboard should be useful without requiring personal configuration.

## 43. Dashboard performance

Dashboards should load efficiently, especially on older devices and slow connections.

The application should avoid loading every historical record and attachment when only a summary is required.

It should use appropriate data retrieval and caching.

Large photographs, audio and documents should load when needed rather than unnecessarily delaying the initial dashboard display.

The dashboard should remain responsive during normal operations.

Performance must be tested using realistic company data volumes, not only small development examples.

## 44. Dashboard reporting and exports

Where useful, dashboard information should be exportable or included in management reports.

Examples include:

- Company operational overview.
- Camp operational summary.
- Project status report.
- Machinery readiness report.
- Outstanding issues.
- Management decisions.
- Safety and environmental summaries.

Reports must preserve the meaning and status of the underlying information.

A dashboard screenshot or export must not imply that incomplete or unverified information is confirmed.

Exported reports must follow the document standards defined in UI-001 and the permissions of the user generating them.

## 45. Testing and acceptance

Each dashboard must be tested using realistic operational scenarios.

Testing should verify:

- Correct information for the assigned role.
- Correct permissions.
- Accurate status indicators.
- Correct links to underlying records.
- Correct priority ordering.
- Visibility of unresolved issues.
- Correct handling of missing information.
- Offline operation.
- Synchronisation behaviour.
- Responsive layouts.
- Readability and ease of use.

Testing should include both normal situations and exceptional conditions.

Examples include:

- A machine becoming unavailable during active work.
- A project being suspended.
- A critical delivery arriving with a discrepancy.
- An instruction remaining unacknowledged.
- A Team Clerk reporting blocked work.
- A serious incident being reported offline.
- A backup failing.
- Two General Managers making changes while temporarily disconnected.

The system must preserve the correct records and clearly communicate the resulting status.

## 46. User acceptance testing

Dashboard acceptance must involve the people who will actually use the system.

The General Managers should test the company-wide dashboard.

Team Leaders and Team Clerks should test their respective operational interfaces.

Mechanics should test machinery and workshop screens.

Storekeepers should test stock workflows.

Cooks and purchasing personnel should test their picture-led and bilingual interfaces.

Feedback should be based on actual task performance.

The development team should observe where users hesitate, make mistakes or need assistance.

Design changes should be made where they materially improve usability or accuracy.

## 47. Implementation sequence

The dashboard implementation should follow a progressive approach.

Suggested order:

1. Shared dashboard framework and reusable components.
2. General Manager company-wide dashboard.
3. Camp 1 and Camp 2 operational summaries.
4. Team Leader dashboard.
5. Team Clerk dashboard.
6. Mechanics dashboard.
7. Storekeeper dashboard.
8. Kitchen interface.
9. Purchasing interface.
10. Other specialist dashboards.
11. Responsive Android and web layouts.
12. Final cross-platform testing and refinement.

The General Manager dashboard should establish the common visual structure and information hierarchy.

The other dashboards should reuse these components while presenting role-specific information.

## 48. Relationship with the underlying data model

Dashboards must display information from the authoritative records defined in the data-model documents.

They must not create separate dashboard-only versions of operational data.

Examples:

- Project status comes from the project records in DM-003.
- Machinery status comes from DM-004.
- Inventory status comes from DM-005.
- Employee and attendance information comes from DM-002.
- Instructions and communications come from DM-010.
- Notifications come from DM-015.
- User permissions come from DM-016.
- Legal and contractual deadlines come from DM-025.

Dashboard summaries should be derived from these underlying records and remain traceable to them.

## 49. Future expansion

The dashboard architecture should support additional modules and productive applications.

New dashboard panels should be added through reusable components and established information standards.

The initial productive application will be rice farming.

Its future dashboard may include:

- Land preparation.
- Planting progress.
- Irrigation.
- Crop condition.
- Labour and machinery.
- Harvesting.
- Production quantities.
- Storage and losses.

These functions should integrate with the common company foundation rather than create a separate dashboard system.

## 50. Final design principles

Dashboards are operational tools, not decorative displays.

Every panel should serve a clear purpose and help its intended user understand the situation or take an appropriate action.

The General Manager dashboard must provide company-wide visibility and highlight matters requiring management attention.

Operational dashboards must support the actual work performed by their users without unnecessary complexity.

All dashboards must share a consistent visual identity, permissions model, data foundation and synchronisation behaviour.

The system must remain accurate, responsive, practical offline and adaptable as the company evolves.

**End of UI-002 — Dashboard Layout Specifications.**
