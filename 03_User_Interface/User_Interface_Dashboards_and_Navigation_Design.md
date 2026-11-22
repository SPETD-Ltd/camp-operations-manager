# UI-001 — User Interface, Dashboards and Navigation Design

**Document ID:** UI-001  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Document category:** User Interface and User Experience  
**Project:** Camp Operations Manager

# Part 1 — Design Philosophy, Visual Identity and Common Interface Standards

## 1. Purpose

This document defines the user interface and user experience principles for Camp Operations Manager.

It establishes a consistent visual and functional design across:

- Linux desktop applications.
- macOS desktop applications.
- Android phones and tablets.
- Web interfaces.

The objective is to create one coherent application experience rather than several unrelated interfaces developed independently for different devices.

The interface must support real operational work, management decisions, communication and administration in environments where connectivity, equipment and user experience may vary considerably.

The system must be practical, clear, dependable and easy to learn.

## 2. General design philosophy

The interface should prioritise usefulness over decoration.

Users should be able to understand what is happening, identify what requires attention and perform their assigned tasks without navigating through unnecessary screens.

The design should follow these principles:

1. Clarity before decoration.
2. Consistency across all modules.
3. Minimal unnecessary steps.
4. Clear distinction between information, actions and alerts.
5. Appropriate interfaces for different roles and responsibilities.
6. Visual communication wherever it improves understanding.
7. Reliable operation on small and large screens.
8. Clear feedback after every important action.
9. No misleading indications of success or completion.
10. Accessibility and usability for people with different levels of computer experience.

The application should not require users to understand its internal technical structure.

Users should see the information and actions relevant to their responsibilities.

## 3. Common visual identity

The application should use a consistent visual identity throughout all modules.

The preferred colour palette is:

- Dark green as the principal identity colour.
- Black or near-black for strong contrast and selected structural elements.
- White and appropriate neutral shades for backgrounds and readable content.
- A muted reddish accent for selected warnings, exceptions and important distinctions.

Exact colour codes will be established during visual design and prototyping.

Colours must have consistent meanings throughout the application.

The system must not use colour as the only means of communicating a status. Icons, labels and text should provide additional identification.

## 4. Typography and readability

Typography must remain consistent throughout the application.

The design should use:

- A clear primary typeface.
- Consistent heading hierarchy.
- Readable body text.
- Distinct labels and field descriptions.
- Consistent numerical formatting.
- Appropriate spacing between sections.
- Readable status indicators and notifications.

Text must remain legible on both small handheld devices and large desktop displays.

The application should avoid unnecessarily small text, excessive capitalisation and crowded layouts.

Numbers representing quantities, dates, money, hours and measurements must be presented consistently.

## 5. Layout and alignment standards

All modules should follow common layout rules.

These include:

- Consistent page margins.
- Consistent alignment of headings and content.
- Standard spacing between sections.
- Predictable placement of navigation.
- Consistent form layouts.
- Standard table and list behaviour.
- Consistent button sizes and placement.
- Clear separation between primary and secondary actions.

Related information should be grouped logically.

Important information should appear before secondary details.

The interface must avoid arbitrary changes in spacing, alignment, typography or component behaviour between modules.

A shared design system should define reusable components and layout standards.

## 6. Shared interface components

The application should use common components wherever possible.

These include:

- Navigation menus.
- Page headers.
- Dashboard panels.
- Information cards.
- Data tables.
- Search fields.
- Filters.
- Forms.
- Date and time selectors.
- Status indicators.
- Action buttons.
- Confirmation dialogs.
- Notifications.
- Warning messages.
- File and photo attachments.
- Progress indicators.
- Empty-state messages.
- Loading and synchronisation indicators.

A component should behave consistently wherever it appears.

For example, the same status indicator should have the same visual meaning in a project list, machinery dashboard and management report.

Components should be reusable and centrally maintained rather than independently recreated in each module.

## 7. Buttons and actions

Buttons must clearly communicate their purpose.

The interface should distinguish between:

- Primary actions.
- Secondary actions.
- Destructive actions.
- Approval actions.
- Navigation actions.
- Informational actions.

Destructive or irreversible actions should require appropriate confirmation.

Important actions should provide immediate feedback.

The system must distinguish between:

- An action being requested.
- An action being processed.
- An action being saved locally.
- An action being synchronised.
- An action being approved.
- An action being completed.

A successful button press must not be presented as proof that an operation has been completed if the underlying operation has failed or remains pending.

## 8. Forms and data entry

Forms should be simple and appropriate to the task.

They should:

- Ask only for information necessary at that stage.
- Use clear labels.
- Provide sensible defaults where appropriate.
- Distinguish mandatory from optional fields.
- Validate entries and explain errors.
- Preserve entered information when an operation fails.
- Avoid unnecessary repetition of information already stored.
- Support photos, voice and other suitable input methods.

Where possible, the system should automatically associate an entry with the current user, date, time, project, site or relevant record.

Users should not have to enter information the system already knows reliably.

Complex forms should be divided into understandable sections.

## 9. Icons, photographs and visual communication

Icons and photographs should help users recognise information and actions quickly.

The application should use a consistent icon style and avoid assigning different meanings to the same icon in different modules.

Photographs should be used where they provide genuine operational value.

Examples include:

- Machinery identification.
- Equipment condition.
- Material identification.
- Delivery verification.
- Project progress.
- Site conditions.
- Safety observations.
- Employee identification where authorised.

Images should be displayed without unnecessary distortion.

Where visual input is more effective than text, the interface should favour pictures and clear visual choices.

## 10. Language and localisation

The application must support multilingual operation.

The initial language requirements include:

- English.
- Pijin.
- Chinese.

The system should support adding further languages later.

Users should be able to select their preferred interface language where authorised.

Language selection must not alter the underlying meaning of records or create separate versions of the same information.

Translations should be human-reviewed, particularly for:

- Safety instructions.
- Medical and emergency information.
- Operational procedures.
- Legal and contractual information.
- Approval requests.
- Financial information.

Where voice transcription or translation is uncertain, the original recording must remain available and uncertainty must be clearly indicated.

The system must not silently substitute a guessed translation for an original statement.

## 11. Different users require different interfaces

The application must not assume that every user has the same computer skills or performs the same type of work.

The interface should be adapted to the responsibilities and practical needs of each role.

Examples include:

- General Managers requiring broad operational visibility and management controls.
- Team Leaders requiring project and workforce information.
- Team Clerks requiring instructions, reporting and administrative workflows.
- Mechanics requiring machinery, maintenance and technical information.
- Storekeepers requiring stock, issue and receipt workflows.
- Cooks requiring simple, predominantly picture-based workflows.
- Purchasing personnel requiring clear item identification and purchasing requests.

The underlying records and business rules remain shared.

Different interfaces must not create separate or inconsistent versions of company information.

## 12. Responsive design and platform consistency

The application must adapt to different screen sizes and interaction methods.

Desktop interfaces may use wider layouts, side navigation, multiple information panels and detailed tables.

Android interfaces should prioritise:

- Touch-friendly controls.
- Clear actions.
- Readable information.
- Reduced screen clutter.
- Practical operation in the field.
- Efficient photo and voice capture.

Web interfaces should follow the same design standards as desktop applications.

The layout may adapt to the device, but terminology, colours, component behaviour, navigation principles and information hierarchy must remain consistent.

The application must not become a different product simply because it is opened on another platform.

## 13. Feedback, errors and system status

The interface must provide clear feedback when users interact with the system.

Users should be able to understand:

- Whether information has been saved.
- Whether synchronisation is pending.
- Whether a submission has been received.
- Whether approval is outstanding.
- Whether an operation has failed.
- What action is required to resolve a problem.

Errors should be described in understandable language.

Technical details may be available to authorised administrators, but ordinary users should receive practical explanations and recovery instructions.

The interface must never conceal failed operations or give false reassurance.

**End of Part 1 of 4**
# Part 2 — Application Navigation, Screen Structure and Common Workflows

## 14. Overall application structure

Camp Operations Manager should use one common application structure across all platforms.

The application should be organised into functional modules, with navigation reflecting the company's operational structure.

The principal navigation areas should include:

1. Home and Dashboard.
2. Projects and Operations.
3. Workforce and Attendance.
4. Machinery and Workshop.
5. Inventory and Warehouse.
6. Purchasing and Suppliers.
7. Transport and Fleet.
8. Camp and Facilities.
9. Kitchen and Food Operations.
10. Health and Safety.
11. Environmental Management.
12. Visitors and Site Access.
13. Legal and Contracts.
14. Communications and Instructions.
15. Reports and Documents.
16. Administration and Configuration.

Financial management and accounting functions will be introduced progressively in accordance with the separate financial-management design.

The navigation structure should remain configurable and extensible as additional modules are introduced.

A module should appear only when the user has the relevant access rights.

## 15. Primary navigation

The application should provide a persistent and predictable method of moving between major sections.

On desktop, this may use a vertical navigation panel or another suitable persistent navigation arrangement.

On Android, navigation should be adapted to the available screen space, using a compact menu or suitable touch-oriented navigation.

The primary navigation should identify:

- Current section.
- Available modules.
- Important outstanding notifications.
- User identity.
- Current site or operational context where relevant.
- Synchronisation or connection status.

Users should be able to return to their dashboard without repeatedly navigating backwards through several screens.

Navigation should not obscure important operational information.

## 16. Secondary navigation and module structure

Each module should have a consistent internal structure.

Where appropriate, it should provide:

- Overview.
- Active records.
- Pending actions.
- Search and filters.
- Historical records.
- Reports.
- Configuration, where authorised.

For example, the machinery module may contain:

- Machinery overview.
- Availability.
- Current assignments.
- Maintenance and repairs.
- Inspections.
- Movement history.
- Machinery records.

The project module may contain:

- Project overview.
- Active projects.
- Suspended projects.
- Completed projects.
- Workforce.
- Machinery.
- Materials.
- Instructions and reports.
- Progress history.

The precise structure should reflect the actual workflow of each module rather than imposing identical subsections where they do not make sense.

## 17. Page and screen hierarchy

Screens should follow a common hierarchy.

A typical screen should contain:

1. Page title.
2. Short contextual description where useful.
3. Primary actions.
4. Important status or alert information.
5. Main working content.
6. Secondary information and history.

Users should be able to identify the purpose of a screen immediately.

Important actions should not be hidden at the bottom of long pages or behind unnecessary menus.

Detailed information should remain accessible without overwhelming the initial view.

## 18. Search, filtering and record navigation

The application should provide consistent search and filtering throughout its modules.

Users should be able to search relevant records by appropriate identifiers and descriptive fields.

Examples include:

- Employee name or Company ID.
- Project name or project reference.
- Machinery ID or description.
- Supplier name.
- Stock item.
- Contract or permit reference.
- Document title.
- Date or reporting period.

Filters should allow users to narrow results according to relevant criteria.

Common filters may include:

- Site or camp.
- Project.
- Department.
- Status.
- Responsible person.
- Date range.
- Category.
- Priority.

Search results must respect user permissions.

The application should provide direct links between related records where access is authorised.

For example, a project record may link to its assigned employees, machinery, materials, instructions, reports and relevant documents.

## 19. Record detail screens

Important records should have a consistent detail-screen structure.

A typical record detail screen may include:

- Main identity and description.
- Current status.
- Responsible person.
- Related project, site or department.
- Important dates.
- Relevant operational information.
- Supporting photographs and documents.
- Activity and change history.
- Related records.
- Available actions.

The most important information should appear first.

Users should not have to open several unrelated screens to understand the current state of an important record.

Sensitive information must remain hidden unless the user has the necessary permission.

## 20. History and activity timelines

Important records should provide a chronological history of relevant events.

Examples include:

- Project progress and decisions.
- Employee employment changes.
- Machinery movements and repairs.
- Stock receipts and issues.
- Instructions and acknowledgements.
- Contract amendments.
- Permit applications and renewals.
- Incident investigations.
- Document revisions.

A history entry should identify the event, responsible user, date and time, and relevant supporting information.

Where an event was recorded offline, the system should distinguish the event time from the later synchronisation time.

Original information must remain preserved where auditability requires it.

## 21. Notifications and outstanding actions

The application should provide a common notification and action-centre experience.

Users should be able to identify:

- New notifications.
- Outstanding instructions.
- Approval requests.
- Assigned tasks.
- Blocked work.
- Overdue actions.
- Important operational warnings.
- Synchronisation problems.
- Relevant reminders.

Notifications should link directly to the underlying record or action wherever possible.

The system should distinguish between informational messages, requests for acknowledgement, approval requests and urgent warnings.

Reading a notification must not automatically mean that an instruction has been acknowledged or completed.

Critical alerts must remain visible according to their severity and resolution status.

## 22. Contextual actions

The interface should provide actions in the context where they are needed.

For example:

- A project screen may provide access to a new progress report.
- A machinery record may provide access to a breakdown report.
- A stock item may provide access to a stock issue or receipt.
- An instruction may provide an acknowledgement or clarification action.
- A contract may provide access to a renewal or amendment request.

The same action should not be unnecessarily duplicated in several different places.

Where an action can be performed from multiple locations, it must follow the same validation, permissions and business rules.

## 23. Confirmation and approval workflows

The interface should distinguish between ordinary user actions and decisions requiring approval.

Examples include:

- Submitting a purchase request.
- Approving a purchase.
- Changing a project plan.
- Approving overtime.
- Suspending or restarting a project.
- Changing an employee's status.
- Approving a contractual amendment.

The interface should make clear:

- Who is requesting the action.
- What is being requested.
- Why it is necessary.
- What information supports the request.
- Who is authorised to decide.
- Whether a decision is pending or complete.

Approval workflows must follow the authority defined in the relevant modules and DM-016.

A user must never be presented with an approval button for an action they are not authorised to approve.

## 24. Working with attachments

The application should provide a common method of viewing and adding supporting material.

Supported material may include:

- Photographs.
- Documents.
- PDF files.
- Audio recordings.
- Voice reports.
- Relevant video.
- Scanned forms and receipts.

Attachments should be associated with the relevant record rather than stored as unrelated files.

Users should be able to see:

- File type.
- Description.
- Original capture date, where available.
- Upload or synchronisation status.
- Person who added the attachment.
- Relevant record association.

Original files should be preserved where required.

The interface should make it clear when an attachment is stored locally but has not yet synchronised.

## 25. Navigation during offline operation

The application must remain useful when network connectivity is unavailable.

Users should be able to access authorised locally available records and continue permitted work.

The interface should clearly indicate offline status without repeatedly interrupting the user.

Where a requested record or attachment is not available locally, the application should explain that limitation.

Actions entered offline should be visibly marked as pending synchronisation.

The application must not falsely display an offline action as received, approved or completed by another person.

## 26. Consistency between modules

All modules must follow the same common interface standards.

Examples include:

- Identical meaning for common status colours.
- Consistent placement of primary actions.
- Consistent search behaviour.
- Consistent confirmation dialogs.
- Consistent notification presentation.
- Consistent record-history layouts.
- Consistent attachment handling.
- Consistent date, time and numerical formatting.

Module-specific differences are acceptable where they improve usability, but they should not create arbitrary visual or behavioural differences.

## 27. Navigation and interface testing

The navigation structure must be tested with actual users and realistic operational tasks.

Testing should include:

- Finding a specific employee.
- Opening a project and reviewing its current status.
- Finding a machine and checking its availability.
- Recording a machinery defect.
- Finding a stock item.
- Acknowledging an instruction.
- Submitting a report.
- Finding an outstanding approval.
- Opening a document from a related record.
- Returning to the dashboard.

Testing should cover desktop, Android and web interfaces.

The objective is to identify unnecessary navigation steps, confusing labels, hidden actions and workflows that are difficult to understand.

**End of Part 2 of 4**
# Part 3 — Management Dashboards and Role-Specific Interfaces

## 28. Dashboard philosophy

Dashboards are the main working entry point for users.

They should provide an immediate understanding of the information relevant to the user's responsibilities and highlight matters requiring attention.

A dashboard must not simply display large quantities of information.

It should help users answer three questions:

1. What is happening?
2. What requires attention?
3. What should I do next?

The amount of information and available actions must depend on the user's role and permissions.

Dashboards should provide direct access to underlying records, rather than attempting to reproduce every detail on the dashboard itself.

## 29. General Manager dashboard

The General Manager dashboard is the principal company-wide management overview.

Both General Managers must have access to the same complete company-wide operational information and management authority, subject to the defined security and administration arrangements.

The dashboard should use a hybrid layout.

### 29.1 Company overview

The upper section should provide a compact overview of the company's current operational situation.

It should include:

- Overall operational status.
- Camp 1 status.
- Camp 2 status.
- Active projects.
- Suspended projects.
- Workforce overview.
- Machinery availability.
- Significant safety matters.
- Important deliveries and stock shortages.
- Outstanding management decisions.
- Critical system warnings.

The overview should be readable within approximately 20–30 seconds.

It should present the most important information without requiring the General Manager to open several modules.

### 29.2 Attention and exception list

Immediately below the company overview should be a prominent attention and exception list.

This is one of the most important dashboard elements.

It should highlight matters such as:

- Serious safety incidents.
- Projects at risk or overdue.
- Important unresolved operational problems.
- Machinery preventing progress.
- Critical stock shortages.
- Delayed deliveries.
- Unacknowledged management instructions.
- Blocked work.
- Significant workforce shortages.
- Important pending approvals.
- Legal or regulatory deadlines.
- Serious backup or system failures.

Each item should identify:

- What happened or requires attention.
- Relevant camp, project or department.
- Responsible person, where known.
- Priority or severity.
- Date and time.
- Current status.
- Available next action.

Items must remain visible until properly resolved or otherwise closed through an authorised process.

An old unresolved problem must not disappear merely because newer notifications have arrived.

### 29.3 Operational details

Below the attention list, the dashboard should provide access to more detailed operational information.

This may include:

- Project progress.
- Workforce and attendance.
- Machinery and workshop status.
- Stock and purchasing.
- Transport and deliveries.
- Camp facilities.
- Kitchen operations.
- Safety and environmental matters.
- Reports and communications.

Each section should provide a useful summary and direct access to the relevant module.

### 29.4 Camp comparison

Camp 1 and Camp 2 should be displayed as distinct operational areas.

The General Manager should be able to compare their current situations without treating them as separate companies.

Both camps remain part of the same company-wide operational and management structure.

### 29.5 Management decisions

The dashboard should provide a clear view of decisions requiring management attention.

Examples include:

- Purchase approvals.
- Workforce allocation decisions.
- Project plan changes.
- Schedule revisions.
- Significant machinery expenditure.
- Contractual decisions.
- Outstanding requests.
- Issues escalated by Team Leaders or Team Clerks.

The dashboard should distinguish a request awaiting a decision from a decision already made but not yet communicated or implemented.

## 30. General Manager dashboard customisation

Both General Managers may be allowed to customise selected dashboard elements.

Possible customisations include:

- Panel arrangement.
- Preferred information summaries.
- Display density.
- Selected non-critical indicators.
- Personal shortcuts.

Customisation must not change the user's underlying access rights or remove mandatory critical information.

Critical safety, operational and system alerts must remain visible.

One General Manager's dashboard preferences must not unexpectedly alter the other General Manager's layout.

The underlying company records and operational status remain identical.

## 31. Team Leader dashboard

The Team Leader dashboard should focus on the technical and operational responsibilities of the assigned project or team.

It should provide:

- Assigned project or mission.
- Current project status.
- Work plan and milestones.
- Workforce currently allocated.
- Machinery assigned or required.
- Materials and equipment requirements.
- Work completed and outstanding.
- Project delays and risks.
- Relevant management instructions.
- Team reports and communications.
- Safety concerns.
- Pending technical decisions or clarifications.

The Team Leader should be able to:

- Review the work plan.
- Report progress.
- Submit proposed changes.
- Identify resource requirements.
- Report delays.
- Raise technical concerns.
- Stop unsafe work.
- Communicate operational difficulties.

The dashboard must make clear that management retains authority over company priorities, project approval, purchasing and workforce allocation.

## 32. Team Clerk dashboard

The Team Clerk dashboard should focus on administrative coordination, communication and reporting.

It should provide:

- Assigned project or mission.
- Management instructions awaiting acknowledgement.
- Instructions in progress.
- Outstanding administrative actions.
- Daily reporting requirements.
- Workforce attendance and administrative information.
- Requests awaiting management response.
- Delivery and material acknowledgements.
- Relevant communications.
- Unresolved issues.
- Handover responsibilities.

The Team Clerk should be able to:

- Acknowledge instructions.
- Record progress.
- Report blocked work.
- Collect and submit information.
- Prepare consolidated daily reports.
- Record requests.
- Coordinate authorised temporary workforce transfers.
- Confirm receipt of materials.
- Maintain the administrative history of the assigned mission.

The interface must not imply that the Team Clerk is the project manager or has purchasing and management authority.

## 33. Mechanics dashboard

The mechanics dashboard should be designed primarily for technical work.

Unlike most other operational roles, mechanics may use a more text-oriented interface with detailed technical information.

It should provide:

- Machinery requiring attention.
- Current workshop workload.
- Breakdown reports.
- Repair progress.
- Parts requirements.
- Machinery availability.
- Inspections and defects.
- Machines expected to be unavailable the following morning.
- Outstanding technical work.

The interface should support efficient recording of:

- Diagnosis.
- Repair work.
- Parts used.
- Work remaining.
- Machinery status.
- Technical observations.
- Readiness for operation.

The end-of-day machinery readiness overview should make it easy to identify:

- Available tomorrow.
- Unavailable tomorrow.
- Restricted.
- Uncertain.

Mechanics should not be forced through unnecessary administrative procedures for routine technical work.

## 34. Storekeeper dashboard

The storekeeper dashboard should focus on physical stock control.

It should provide:

- Current stock overview.
- Low-stock warnings.
- Goods expected.
- Deliveries received.
- Stock issues awaiting processing.
- Returns.
- Discrepancies.
- Damaged goods.
- Stocktaking requirements.
- Important replenishment needs.

The interface should support quick and accurate recording of quantities, units and physical stock movements.

It should distinguish physical receipt of goods from purchasing approval and supplier payment.

## 35. Kitchen and cook interface

The kitchen interface should be predominantly picture-based.

The design must account for users with limited reading and writing ability.

It should use:

- Clear photographs.
- Recognisable food-item images.
- Large touch-friendly controls.
- Simple visual choices.
- Minimal text.
- Voice input where practical.
- Clear confirmation of selected items and quantities.

The interface should support:

- Daily food requirements.
- Meal planning.
- Food requests.
- Delivery confirmation.
- Missing or incorrect items.
- Relevant kitchen instructions.

The system should avoid complicated forms and long written procedures.

The interface should be usable with minimal training.

## 36. Purchasing interface

Purchasing workflows should provide clear identification of requested goods and avoid unnecessary ambiguity.

The interface should support:

- Exact item descriptions.
- Photographs where useful.
- Quantities and units.
- Required delivery location.
- Requesting department or project.
- Approval status.
- Purchase progress.
- Delivery confirmation.
- Discrepancies.

For personnel using Chinese and English, the purchasing interface must support both languages.

The system should not assume that a user can interpret English descriptions accurately.

Where a product is uncertain or a proposed substitution is different from the requested item, clarification should be requested rather than silently accepting the substitution.

## 37. Other role-specific dashboards

Additional role-specific interfaces should be developed where useful.

Examples include:

- Transport and vehicle personnel.
- Security personnel.
- Health and safety personnel.
- Medical personnel.
- Environmental specialists.
- Project administrators.
- Senior technical personnel.

Each dashboard should present the information and actions relevant to the user's responsibilities.

It should not expose unrelated confidential information.

The system should avoid creating unnecessary dashboards simply to accommodate organisational titles.

## 38. Dashboard information hierarchy

All dashboards should follow common information priorities.

The suggested order is:

1. Critical safety and emergency matters.
2. Serious operational exceptions.
3. Outstanding instructions and decisions.
4. Work requiring immediate action.
5. Current operational status.
6. Planned activities and upcoming deadlines.
7. Historical information and secondary indicators.

The exact arrangement may vary by role, but the priority principles must remain consistent.

## 39. Dashboard accuracy and status integrity

Dashboards must display reliable information and distinguish confirmed facts from estimates or unknown values.

Examples:

- A machine with no current inspection record must not automatically appear confirmed available.
- A project with no recent report must not automatically appear on track.
- Missing attendance information must not be interpreted as confirmed absence or presence.
- A delivery request must not be presented as a completed delivery.
- An unacknowledged instruction must not be treated as received and accepted.
- An offline update must not be presented as synchronised.
- A missing report must not be interpreted as proof that no problem exists.

The dashboard should indicate when information is incomplete, outdated, estimated or awaiting verification.

**End of Part 3 of 4**
# Part 4 — Responsive Design, Interaction, Testing and Implementation

## 40. Responsive interface behaviour

The application must adapt to different screen sizes without losing its common visual identity or essential functionality.

The design should support:

- Large desktop monitors.
- Standard laptop displays.
- Small laptop displays.
- Android tablets.
- Android phones.
- Web browsers on different screen sizes.

The interface should reorganise content intelligently rather than simply shrinking a desktop layout.

On smaller screens:

- Secondary panels may move below primary content.
- Tables may use a simplified or card-based presentation.
- Navigation may become more compact.
- Forms may become vertically arranged.
- Important actions should remain easy to reach.
- Critical alerts must remain visible.
- Text must remain readable.

The application should avoid horizontal scrolling wherever a more usable presentation is possible.

## 41. Desktop interface

Desktop applications should take advantage of available screen space.

Where useful, they may display:

- Persistent navigation.
- Multiple information panels.
- Detailed tables.
- Side-by-side record comparisons.
- Expanded histories.
- Detailed reporting tools.

The interface should remain usable on older or smaller laptop displays.

It must not assume that every user has a large high-resolution monitor.

Important information should not depend on hovering over controls, as this is not equally convenient across devices.

## 42. Android interface

Android is an important operational platform.

The interface should be designed for practical use in the field.

It should support:

- Touch-friendly buttons.
- Clear and simple navigation.
- Camera access for photographs.
- Voice recording.
- Suitable audio playback.
- Quick reporting.
- Offline operation.
- Clear synchronisation status.
- Practical forms for field conditions.

Users should be able to complete common tasks with minimal navigation.

The interface should avoid tiny controls, crowded screens and unnecessarily complicated data entry.

Where appropriate, the application should make use of device capabilities without creating unnecessary dependence on external online services.

## 43. Web interface

The web interface should follow the same visual and functional standards as the desktop application.

It should provide the same authorised operational functions where practical.

Differences should arise from screen size, input method and platform capabilities rather than from unrelated design decisions.

The system must avoid creating separate business rules for web and desktop versions.

All platforms should use the same underlying permissions, validation and operational logic.

## 44. Loading and performance feedback

The interface should communicate when an operation takes time.

Examples include:

- Opening a large report.
- Loading historical records.
- Uploading photographs.
- Downloading attachments.
- Synchronising changes.
- Generating PDFs.
- Processing large data sets.

Progress indicators should be meaningful.

Where an operation can continue in the background, users should be able to continue working when safe to do so.

The interface should not freeze unnecessarily during ordinary operations.

Failed operations must provide a clear explanation and, where possible, a practical retry option.

## 45. Offline and synchronisation presentation

Offline operation is a core requirement of Camp Operations Manager.

The interface should clearly distinguish:

- Online and connected.
- Offline.
- Synchronisation in progress.
- Changes waiting to synchronise.
- Synchronisation completed.
- Synchronisation failed.
- Conflicting changes requiring attention.

The user should be able to identify whether information exists only on the local device or has reached the central system.

Where appropriate, the application should display the last successful synchronisation time.

Large media uploads should not prevent important operational records from synchronising.

The interface must never imply that a record has been received by another user when it remains only on the originating device.

## 46. Accessibility and practical usability

The interface should support users with different levels of computer experience.

Design considerations include:

- Readable text.
- Clear contrast.
- Large enough touch controls.
- Simple language.
- Consistent icons.
- Predictable navigation.
- Clear error messages.
- Minimal unnecessary steps.
- Alternatives to colour-only status identification.
- Voice and photographic input where useful.

The system should not assume that every employee is comfortable with keyboards, written forms or complex menus.

The interface should be tested in realistic operational conditions, including bright outdoor light, small displays and intermittent connectivity.

## 47. Reports and printable documents

Reports and printable documents must use the same visual identity as the application.

The PDF and document presentation should remain consistent across modules and platforms.

The shared reporting design should include:

- Standard page margins.
- Consistent typography.
- Clear document titles.
- Document references and dates.
- Page numbers.
- Appropriate headers and footers.
- Consistent tables.
- Clear section headings.
- Readable photographs and captions.
- Restrained use of warning colours.

A4 should be the default page size unless a specific document type requires another format.

The reporting engine must handle pagination properly.

It should avoid:

- Headings separated from their content.
- Tables split in confusing ways.
- Overlapping text or images.
- Distorted photographs.
- Unnecessary blank pages.
- Orphaned headings.
- Excessively dense pages.

Reports must respect the same permissions and confidentiality rules as the underlying records.

Issued and approved reports should retain their original version and distribution history.

## 48. Dashboard configuration and personal preferences

Where useful, users may be permitted to adjust selected interface preferences.

Examples include:

- Preferred dashboard arrangement.
- Display density.
- Language.
- Date and time presentation.
- Selected shortcuts.
- Non-critical information panels.

Such preferences must not alter the underlying company data or business rules.

They must not override mandatory security, access, safety or management requirements.

The application should provide sensible defaults so that users are not required to configure their dashboards before using the system.

## 49. Design system and component maintenance

The application should maintain a shared design system.

It should define:

- Colour palette.
- Typography.
- Spacing.
- Layout standards.
- Icons.
- Buttons.
- Forms.
- Tables.
- Cards.
- Navigation.
- Status indicators.
- Notifications.
- Dialogues.
- Responsive behaviour.

Reusable components should be maintained centrally.

A change to a shared component should be reviewed for its effect across all modules and platforms.

The application should avoid uncontrolled differences introduced by individual module developers.

New modules must follow the established design standards unless an explicitly approved exception is justified by a genuine operational need.

## 50. User testing and feedback

The interface must be tested with real users performing realistic tasks.

Testing should include representatives of different operational roles.

Particular attention should be given to users with limited computer literacy and users working primarily through photographs, icons or voice.

Testing should observe:

- Whether users understand the screen.
- Whether they can find the correct action.
- Whether labels and icons are understood.
- Whether forms are unnecessarily complicated.
- Whether important information is overlooked.
- Whether errors can be corrected.
- Whether users understand offline and synchronisation status.
- Whether the interface works on the actual devices used by the company.

The development team should observe users rather than simply asking whether they like the interface.

Repeated hesitation, confusion and incorrect selections should be treated as evidence that the design may need improvement.

The objective is to make the system fit the company's real workflows.

## 51. Cross-platform quality assurance

The common interface should be tested on all supported platforms.

Testing should cover:

- Linux desktop.
- macOS desktop.
- Android phones and tablets.
- Supported web browsers.

Tests should verify:

- Consistent terminology.
- Consistent status meanings.
- Correct permissions.
- Correct navigation.
- Responsive layout.
- Readability.
- Form behaviour.
- Attachment handling.
- Offline behaviour.
- Synchronisation feedback.
- Report generation.
- Error handling.

A feature should not be considered complete merely because it works on the developer's computer.

## 52. Implementation approach

The interface should be developed progressively.

A recommended sequence is:

1. Establish the shared visual design system.
2. Build common navigation and application structure.
3. Implement the General Manager dashboard.
4. Implement the Team Leader and Team Clerk dashboards.
5. Implement the mechanics and storekeeper interfaces.
6. Implement the kitchen and purchasing interfaces.
7. Extend the design to other operational roles.
8. Implement responsive Android and web layouts.
9. Integrate common notifications and synchronisation feedback.
10. Test, refine and document the interfaces across platforms.

The General Manager dashboard should be developed early because it provides a useful test of the common navigation, information hierarchy and shared visual components.

Role-specific interfaces should then reuse the same design system.

## 53. Interface documentation and training material

The final application should have consistent user documentation.

Training materials should reflect the actual interface rather than describe theoretical or unfinished screens.

They should include:

- Clear screenshots.
- Numbered steps.
- Short explanations.
- Relevant photographs.
- Visual examples.
- Role-specific procedures.

Training materials should be adapted to the language and practical abilities of the intended users.

Pijin and Chinese materials should be reviewed by competent human speakers.

The documentation should be updated when significant interface changes are introduced.

## 54. Future expansion

The interface architecture must support future modules and additional industries without requiring a complete redesign.

New functionality should reuse the common design system, navigation principles and shared components.

The initial productive application will be rice farming.

Its screens should integrate with the common foundation while presenting the specific workflows required for agricultural operations.

Future applications should be able to introduce their own specialist screens without breaking the consistency of the overall platform.

## 55. Final design principles

The user interface is the part of Camp Operations Manager through which the entire company experiences the system.

It must therefore be treated as a core architectural concern rather than a final cosmetic exercise.

The application should be visually coherent, operationally useful, accessible to different users and consistent across all supported platforms.

Dashboards must provide meaningful situational awareness rather than decorative collections of statistics.

The design must help users understand their responsibilities, identify important matters and act correctly.

The system should remain practical in the field, dependable offline and maintainable as the company and its requirements evolve.

**End of UI-001 — User Interface, Dashboards and Navigation Design.**
