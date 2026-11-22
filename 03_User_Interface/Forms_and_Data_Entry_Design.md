# UI-003 — Forms and Data Entry Design

**Document ID:** UI-003  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Document:** Forms and Data Entry Design  
**Project:** Camp Operations Manager  
**Part:** 1 of 4

# Part 1 — Common Form Design and Data Entry Principles

## 1. Purpose

This document defines the common design principles and functional requirements for forms and data entry throughout Camp Operations Manager.

Forms are the primary means by which users create and update operational records.

The design must make data entry:

- Clear.
- Accurate.
- Consistent.
- Efficient.
- Easy to understand.
- Suitable for the user's role and experience.
- Reliable in offline conditions.

The system must collect the information needed to operate the company without imposing unnecessary administrative work on field personnel.

## 2. General design philosophy

Forms should be designed around the actual task being performed.

Users should not be expected to understand the underlying database structure or technical terminology.

Each form should make clear:

- What information is required.
- Why it is required, where clarification is useful.
- Which fields are optional.
- What action will follow submission.
- Whether the information has been saved.
- Whether approval is required.

Forms should avoid unnecessary questions and duplicated information.

Where information already exists in the system, it should normally be selected or retrieved rather than entered again.

## 3. Consistent visual design

All forms must follow the common visual identity defined in UI-001.

The following elements must remain consistent:

- Typography.
- Colours.
- Field labels.
- Input heights.
- Field spacing.
- Margins.
- Section headings.
- Buttons.
- Dropdowns.
- Checkboxes.
- Radio selections.
- Date and time controls.
- Error messages.
- Confirmation messages.
- Status indicators.

The established palette is dark green, black, white and a muted reddish accent.

Exact colour codes remain subject to final design approval.

The same form should have a recognisably consistent appearance on Linux desktop, macOS, Android and web platforms.

## 4. Form structure

Forms should be organised into logical sections.

A typical form may contain:

1. Form title and purpose.
2. Record identification.
3. Relevant project, camp or department.
4. Main information fields.
5. Supporting details.
6. Photographs or attachments, where applicable.
7. Review and confirmation.
8. Submission or save actions.

Not every form requires every section.

Simple tasks should use simple forms.

Complex forms should divide information into understandable sections rather than presenting a long, intimidating list of fields.

## 5. Field labels and instructions

Every input field must have a clear label.

Labels should use ordinary language familiar to the intended user.

Technical terms should be avoided unless they are necessary for the task.

Where clarification is useful, provide a short explanation or example.

For example:

- Quantity — enter the amount received.
- Date received — the date the goods physically arrived.
- Machine identification — select the machine concerned.
- Reason for delay — briefly explain what prevented the planned work.

Instructions should appear close to the relevant field.

Users should not have to consult a separate manual to understand ordinary data entry.

## 6. Required and optional fields

Required fields must be clearly distinguished from optional fields.

The system should require only information necessary to create a valid and useful record.

A form must not be rejected because an optional field is empty.

Where information is not yet known, the system should provide an appropriate way to record that fact.

For example:

- Not yet known.
- Awaiting confirmation.
- Not applicable.
- To be verified.

An unknown value must not be replaced with an invented or assumed value.

## 7. Default values

Default values may be used where they are safe and predictable.

Examples include:

- Current date.
- Current user's identity.
- Assigned camp.
- Assigned project.
- Common unit of measurement.
- Previously selected operational context.

Defaults must be visible and editable where appropriate.

The system must not silently insert a default that could materially change the meaning of a record.

For example, the current date may be suggested, but the user must be able to record the actual date of an earlier delivery or event.

## 8. Selection fields and reference data

Where a field refers to an existing company record, users should select from the relevant records rather than retype names.

Examples include:

- Employees.
- Projects.
- Camps.
- Machinery.
- Vehicles.
- Inventory items.
- Suppliers.
- Departments.
- Cost centres.
- User accounts.

Selection lists should provide enough identifying information to avoid confusion between similar records.

Where appropriate, search should be available.

Inactive or historical records should not appear as ordinary active choices unless the task requires them.

The system must preserve the identity of the selected record even if its displayed name or description changes later.

## 9. Date, time and quantity entry

Date, time and quantity fields must use consistent formats throughout the application.

The display format should be understandable to the intended user and configurable where appropriate.

The system should distinguish between:

- Event date.
- Record creation date.
- Submission date.
- Approval date.
- Actual receipt or completion date.

These dates are not necessarily identical.

Quantities must use the correct unit of measurement.

Examples include:

- Litres.
- Kilograms.
- Tonnes.
- Pieces.
- Hours.
- Days.
- Metres.
- Cubic metres.

The system should prevent accidental mixing of incompatible units.

Where conversion is supported, the conversion must be explicit and traceable.

## 10. Save, submit and cancel actions

Forms must distinguish clearly between saving a draft and submitting a completed record.

Where approval is required, submission must not be confused with approval.

The interface should use clear action labels, such as:

- Save draft.
- Submit.
- Request approval.
- Approve.
- Reject.
- Return for clarification.
- Cancel.

Destructive or irreversible actions must require appropriate confirmation.

Users should be warned before leaving a form containing unsaved changes.

The system should avoid losing entered information because of an accidental navigation action or temporary connection failure.

## 11. Confirmation and feedback

After an action, the system must provide clear feedback.

Examples include:

- Record saved.
- Report submitted.
- Request sent for approval.
- Changes saved locally.
- Waiting to synchronise.
- Synchronisation completed.
- Submission failed.

A confirmation must accurately describe what happened.

For example, saving a record locally while offline must not be described as successful submission to management.

Where an action fails, the system should explain the problem and provide a practical next step.

## 12. Avoiding unnecessary duplication

The application should reuse existing information wherever possible.

Examples:

- Selecting an employee should retrieve their existing identity and Company ID.
- Selecting a machine should retrieve its registered description and history.
- Selecting a project should identify its assigned camp and relevant management context.
- Selecting an inventory item should retrieve its standard description and unit.

Users should not be required to repeatedly enter information already held in authoritative company records.

However, the system must allow authorised corrections and updates through the proper record-management workflow.

## 13. Data entry responsibility

Every record must identify the person or system responsible for creating it.

The system should automatically capture:

- User identity.
- Date and time created.
- Date and time modified.
- Relevant device or source information.
- Submission and approval history, where applicable.

Users should not have to type their own identity into ordinary forms when the authenticated account already provides it.

The application must preserve the distinction between the person reporting an event, the person entering the information and the person approving it.

## 14. Form design for different devices

Forms must adapt to the device being used.

Desktop forms may use available screen width to organise related fields efficiently.

Mobile forms should normally use a vertical layout with sufficiently large controls.

The mobile interface must avoid:

- Tiny buttons.
- Closely spaced selection controls.
- Excessive scrolling between related fields.
- Unreadable labels.
- Input fields obscured by the keyboard.
- Actions placed outside practical reach.

Important actions must remain accessible on smaller screens.

## 15. Final principle

A good form should collect the correct information with the least reasonable effort.

The application should adapt to the user's task, not force the user to adapt to unnecessary administrative complexity.

Accuracy, traceability and operational practicality must take precedence over collecting excessive data.

**End of Part 1 of 4**
# Part 2 — Validation, Error Handling and Record Integrity

## 16. Purpose of validation

Data validation must protect the accuracy and consistency of company records.

The system should identify incomplete, inconsistent or implausible entries before they create operational problems.

Validation should assist users rather than unnecessarily prevent legitimate work.

The system must distinguish between:

- Information that is invalid.
- Information that is incomplete.
- Information that is unusual but possible.
- Information requiring approval.
- Information awaiting confirmation.

These situations should not all produce the same error message.

## 17. Validation at entry

Where practical, validation should occur while the user is completing the form.

Examples include:

- Checking that a required field is completed.
- Ensuring a quantity is numeric.
- Preventing negative quantities where they are not meaningful.
- Checking that a selected employee exists.
- Ensuring a date is valid.
- Checking that a required attachment has been included.
- Identifying conflicting selections.

The user should receive feedback close to the relevant field.

The application should not wait until the entire form is submitted to reveal a simple input error.

## 18. Validation at submission

Before submission, the system should check that the record meets its requirements.

Examples include:

- Required information is present.
- The selected project is valid.
- The user has permission to submit the record.
- Quantities and units are compatible.
- Required approvals or acknowledgements are present.
- The record does not violate an established business rule.

If submission is blocked, the application should identify the reason and explain what needs to be corrected.

The system should preserve the user's existing entries while corrections are made.

## 19. Warnings versus blocking errors

Not every unusual entry should be rejected.

The application should distinguish between blocking errors and warnings.

### 19.1 Blocking errors

A blocking error prevents an action because the information would create an invalid or unsafe record.

Examples:

- A mandatory identity is missing.
- A required quantity is not provided.
- A user attempts an unauthorised action.
- An impossible date or invalid reference is entered.
- A transaction would violate a strict business rule.

### 19.2 Warnings

A warning identifies something that deserves attention but may still be legitimate.

Examples:

- An unusually large quantity.
- A delivery arriving later than expected.
- An attendance entry outside the normal schedule.
- A machine being reported available despite an unresolved defect.
- A project completion estimate changing significantly.

Where permitted, the user should be able to continue after acknowledging the warning.

The system should record relevant explanations and preserve the original information.

## 20. Duplicate detection

The application should identify likely duplicate records.

Examples include:

- Two reports describing the same incident.
- A delivery entered twice.
- Duplicate employee records.
- Repeated stock receipts.
- Duplicate expense references.
- Repeated submissions caused by poor connectivity.

Duplicate detection should use appropriate identifiers and contextual information.

The system should not automatically delete or merge records simply because they appear similar.

Where a possible duplicate is identified, the user should be able to review the existing record and decide what action is appropriate within their permissions.

The system must also prevent technical duplicate creation when an offline submission is retried.

## 21. Conflicting information

Different users may report conflicting information.

For example:

- A Team Leader reports that a machine is ready.
- A mechanic reports that the same machine remains under repair.
- A delivery quantity differs from the original purchase request.
- Two users report different project completion dates.

The application should preserve both reports and identify the conflict.

It must not silently replace one person's information with another's.

An authorised person should review the matter and record the accepted outcome where necessary.

The original information must remain available for audit and reference.

## 22. Plausibility checks

The system may identify entries that appear unusual.

Examples include:

- A machine recording an implausible number of operating hours.
- An employee appearing in two incompatible assignments.
- A delivery quantity substantially different from the expected quantity.
- A reported event with an unusual date or time.
- A stock balance changing unexpectedly.

These checks should be based on configurable business rules where appropriate.

A plausibility warning is not proof of misconduct or incorrect reporting.

Users must be able to explain unusual but genuine circumstances.

## 23. Error messages

Error messages should be clear and practical.

They should explain:

1. What went wrong.
2. Which information is affected.
3. Whether the record was saved.
4. What the user can do next.

Messages should avoid technical database terminology.

For example:

Instead of:

"Foreign key constraint violation."

Use:

"The selected project is no longer available. Please select an active project or contact management."

Instead of:

"Network request failed."

Use:

"The server could not be reached. Your saved information remains on this device and will be submitted when the connection is available."

The system should retain technical diagnostic information separately for authorised support personnel.

## 24. Saving drafts and incomplete records

Users should be able to save incomplete records when the workflow permits it.

Examples include:

- A purchase request awaiting supplier details.
- A machinery report awaiting diagnosis.
- A project update awaiting photographs.
- A delivery record awaiting quantity verification.
- An incident report awaiting further information.

Draft records should be clearly identified as incomplete.

The system should distinguish between:

- Draft.
- Submitted.
- Awaiting review.
- Awaiting approval.
- Returned for clarification.
- Approved.
- Completed.
- Cancelled.

A draft must not be treated as an approved operational decision.

## 25. Corrections to submitted records

Submitted records may require correction.

The application should provide a controlled correction process.

Corrections should record:

- Original information.
- Corrected information.
- Person making the correction.
- Date and time.
- Reason for correction.
- Approval, where required.

The system should preserve the original submitted record.

It must not silently overwrite historical information.

Corrections affecting payroll, stock balances, financial records, safety incidents or approved management decisions should receive appropriate additional controls.

## 26. Deletion and cancellation

Ordinary users should not be able to permanently delete important operational records.

Where a record was created incorrectly, the preferred approach should normally be cancellation, correction or marking it as entered in error.

The system should preserve the original record and its history.

Permanent deletion, where legally and operationally permissible, should be restricted to authorised administration and subject to retention requirements.

The interface should clearly distinguish cancellation from deletion.

## 27. Concurrent editing

Two authorised users may attempt to edit the same record.

The system should detect conflicting updates.

It should identify:

- The record concerned.
- The version currently available.
- The changes already made by another user.
- The user's own pending changes.

Where changes conflict, the system should require appropriate review rather than silently overwriting either user's work.

Non-conflicting changes may be combined where technically safe.

The final result must remain traceable.

## 28. Validation and offline operation

Validation must work as far as possible when a device is offline.

Basic checks should be performed locally using the information available on the device.

When synchronisation occurs, the central system must perform authoritative validation again.

If a record fails central validation, it should be retained locally and clearly marked as requiring attention.

The system should explain which information needs correction.

Offline records must not disappear merely because they cannot immediately be accepted by the central system.

## 29. Business rules and configuration

Validation rules should use the central business-rule and configuration framework defined in DM-017.

Rules should not be scattered throughout individual forms as fixed assumptions.

Where a rule changes, the system should apply the appropriate effective date and preserve historical records.

Examples include:

- Attendance schedules.
- Minimum stock thresholds.
- Approval limits.
- Required qualifications.
- Project procedures.
- Quantity and unit rules.
- Employment and payroll rules.

Changes to important rules must be authorised and audited.

## 30. User experience during correction

The correction process should be as straightforward as possible.

The application should:

- Return the user to the relevant field.
- Preserve valid entries.
- Clearly highlight the problem.
- Avoid unnecessary repetition.
- Explain the correction required.
- Confirm when the corrected record has been saved.

The system should not force users to restart an entire form because of one incorrect field.

## 31. Final principle

Validation must protect the integrity of company information without making ordinary operations unnecessarily difficult.

The application should identify genuine errors, warn about unusual situations and preserve information when further review is required.

No important record should be silently discarded, overwritten or treated as confirmed when its status is uncertain.

**End of Part 2 of 4**
# Part 3 — Operational Forms, Attachments and Approvals

## 32. Purpose

This section defines how forms should support everyday operational activities.

The system must accommodate different types of users, working environments and information.

A mechanic, Team Clerk, cook and General Manager do not perform the same tasks or need the same form design.

Forms should therefore be adapted to the actual work while maintaining common design and data standards.

## 33. Role-specific forms

Forms should be designed around the responsibilities of the intended user.

Examples include:

- General Manager: approvals, decisions, project changes and company configuration.
- Team Leader: progress reports, technical requests, workforce recommendations and safety reports.
- Team Clerk: attendance administration, instructions, daily reports, requests and handovers.
- Mechanic: breakdown reports, diagnosis, repair records and machinery readiness.
- Storekeeper: stock receipts, issues, returns and physical counts.
- Cook: food requests and delivery confirmation.
- Purchasing personnel: purchase details, collection and delivery updates.
- Security personnel: authorised security events and access records.

The application should not present users with fields unrelated to their responsibilities.

## 34. Quick-entry forms

Common operational tasks should have short forms designed for rapid entry.

Examples include:

- Report a machinery defect.
- Report a safety concern.
- Record a delivery.
- Report missing stock.
- Submit a project delay.
- Record a temporary workforce change.
- Confirm completion of an instruction.

A quick-entry form should collect the minimum useful information.

Additional details may be added later through the full record.

The system should make it clear when a quick report is preliminary and requires further information.

## 35. Photographs and attachments

Forms should support attaching photographs and relevant documents.

Attachments may include:

- Machinery defects.
- Damaged goods.
- Delivery quantities.
- Project progress.
- Completed work.
- Safety incidents.
- Receipts and invoices.
- Supporting certificates.
- Other relevant documents.

Users should be able to capture a photograph directly from a supported device or select an existing file.

The system should preserve the original attachment.

Where practical, it should also record:

- Original filename.
- File type.
- File size.
- Date and time captured, if available.
- Date and time uploaded.
- Person submitting it.
- Associated record.

The application must distinguish the time a photograph was captured from the time it was uploaded.

Photographs must not be silently compressed or altered in a way that removes important evidence.

## 36. Voice recording and transcription

Voice recording should be available where it makes reporting easier.

This is particularly important for personnel who are more comfortable speaking than typing.

Voice input may be used for:

- Daily reports.
- Project progress.
- Machinery defects.
- Safety concerns.
- Delivery discrepancies.
- Requests and explanations.
- Other operational updates.

The original audio recording must be preserved.

Where transcription or translation is available, the resulting text should remain linked to the original recording.

The application should identify whether text is:

- Original written text.
- Automatic transcription.
- Translated text.
- Human-reviewed transcription or translation.

Uncertain words or passages must be flagged.

The system must not silently invent or guess unclear information.

## 37. Language support

The application must support the languages required by its users.

Pijin and English are essential.

Chinese and English are required for purchasing communication and the relevant users.

Language selection should be available without changing the underlying meaning of records.

Where a user submits information in one language, the original content should remain preserved.

Translations should be linked to the original rather than replacing it.

Important safety, medical, legal and operational instructions require particular care.

Machine translation should not be treated as a verified translation when the meaning is uncertain.

Human review should be available where necessary.

## 38. Picture-led forms

Some users should not be expected to complete conventional text-heavy forms.

The kitchen interface and other appropriate workflows should use photographs, illustrations and large selection controls.

For example, a food request may allow the cook to:

1. Select a pictured food item.
2. Select the required quantity.
3. Review the selection.
4. Submit the request.

Delivery confirmation should similarly use clear visual choices.

The interface should provide voice input where written explanations are difficult.

Picture-led forms must still create properly structured records in the central system.

## 39. Forms involving approval

Some forms create requests or proposals that require management approval.

The form should clearly identify:

- Person submitting the request.
- Requesting team or department.
- Relevant project or camp.
- Description of the request.
- Reason.
- Priority or urgency.
- Supporting information.
- Requested decision.

The system should then present the request to the authorised decision-maker.

The interface must distinguish submission from approval.

A submitted request must not be treated as authorised work or expenditure.

## 40. Approval interface

Approval screens should provide enough information for a decision without overwhelming the reviewer.

The reviewer should be able to:

- Review the original request.
- Inspect supporting photographs and documents.
- Review relevant history.
- Request clarification.
- Approve.
- Reject.
- Return for correction.
- Record a decision or explanation.

The system should identify the approving person and record the decision date and time.

Approval authority must follow the permissions and business rules defined elsewhere in the project documentation.

## 41. Review before submission

Where a form contains important information, the user should be able to review the completed record before submission.

The review screen should show the information in a readable format.

It should highlight:

- Missing required information.
- Validation warnings.
- Selected references.
- Attached photographs or documents.
- Important quantities and dates.
- The action that will follow submission.

Users should be able to return to the relevant fields without losing their entries.

## 42. Confirmation for important actions

Some actions require an additional confirmation step.

Examples include:

- Approving a purchase.
- Confirming a significant delivery.
- Closing an important instruction.
- Cancelling a project request.
- Changing an employee's status.
- Authorising a machinery operator.
- Recording a final management decision.

The confirmation should explain the consequence of the action.

The system should avoid excessive confirmation prompts for ordinary low-risk tasks.

## 43. Forms for repeated activities

Some tasks are performed repeatedly.

Examples include:

- Daily attendance.
- Daily machinery inspections.
- Stock issues.
- Routine delivery receipts.
- Daily project reports.
- Regular servicing records.

The system should make repeated entry efficient.

It may reuse safe information from previous records, provide templates or allow batch entry where appropriate.

However, previous values must not be assumed to remain correct.

Users must be able to review and change reused information.

## 44. Batch entry

Where appropriate, authorised users should be able to enter several related records in one operation.

Examples include:

- Attendance for a team.
- Several stock items received in one delivery.
- Multiple items issued to one project.
- Several employees temporarily transferred between assignments.

Batch entry should reduce repetitive work without sacrificing individual record accuracy.

Each resulting record must retain its own identity, details and audit history.

The system should clearly identify incomplete or rejected entries within a batch.

## 45. Forms for corrections and exceptional events

Exceptional situations should have appropriate forms or workflows.

Examples include:

- Incorrect attendance.
- Missing delivery quantities.
- Damaged inventory.
- Unexpected machinery breakdown.
- Unplanned project suspension.
- Emergency workforce movement.
- Incorrectly recorded information.

The system should allow the user to explain the circumstances.

Exceptional workflows must not encourage users to bypass ordinary controls unnecessarily.

Emergency actions must remain possible where immediate intervention is required to protect people or equipment.

## 46. Attachments and offline submission

Users must be able to create records and attach supporting files while offline, subject to local device capacity.

The application should clearly identify whether each attachment is:

- Saved locally.
- Waiting for synchronisation.
- Successfully uploaded.
- Failed.
- Missing or unavailable.

Where a report is synchronised before its attachments, the record should show that supporting evidence remains pending.

The application should resume interrupted uploads without creating duplicate attachments.

## 47. Form history and traceability

Important forms should provide access to their history.

The history should identify:

- Original submission.
- Subsequent edits.
- Corrections.
- Approval decisions.
- Rejections.
- Clarifications.
- Attachments added later.
- Status changes.
- Responsible users.

The original submitted information must remain available.

The system should preserve the distinction between a user's original report and later administrative interpretation or approval.

## 48. Final principle

Forms must support the way people actually work.

The system should make ordinary reporting quick, complex decisions clear, supporting evidence easy to attach and approvals traceable.

Text, photographs, voice, translation and structured data should work together without losing the original information or its meaning.

**End of Part 3 of 4**
# Part 4 — Security, Offline Operation and Implementation

## 49. Form security

Forms must respect the user's assigned permissions and responsibilities.

The application must verify permissions before allowing a user to create, view, modify, approve or cancel a record.

Hiding an action in the interface is not sufficient security.

The underlying service and database access must enforce the same restrictions.

Sensitive information must not be exposed through:

- Form fields.
- Search results.
- Dropdown selections.
- Validation messages.
- Exported records.
- Attachments.
- Cached information.

The application should display only the information necessary for the user's authorised task.

## 50. Sensitive information

Some forms contain particularly sensitive information.

Examples include:

- Employee personal details.
- Medical information.
- Payroll information.
- Financial records.
- Security incidents.
- Confidential management decisions.
- Identity and qualification documents.

Access must follow the security architecture defined in SEC-001 and the permissions model in DM-016.

Medical information requires especially strict separation.

A user who can report a work-related fitness restriction must not automatically receive access to the underlying medical record.

The application must preserve the distinction between operational information and confidential personal information.

## 51. Audit history

Important form actions must be recorded in the audit history.

The audit record should identify:

- User.
- Action.
- Record concerned.
- Date and time.
- Original value where applicable.
- New value where applicable.
- Reason, where required.
- Relevant approval or rejection.

The system should preserve an auditable history of important changes.

Users must not be able to modify audit records through ordinary forms.

Administrative access to audit information must itself be controlled.

## 52. Offline form operation

Forms must support offline work wherever practical.

Users should be able to create and save authorised operational records without a continuous connection to the central server.

Examples include:

- Attendance entries.
- Project reports.
- Machinery defect reports.
- Stock movements.
- Delivery confirmations.
- Photographs.
- Voice recordings.
- Safety reports.

The interface must clearly identify that the record is stored locally and has not yet reached the central system.

Users must not be required to repeat an entire form merely because connectivity was lost during submission.

## 53. Synchronisation of form data

When connectivity returns, locally saved records should synchronise automatically according to the established synchronisation rules.

The application must preserve:

- Original record identity.
- User identity.
- Creation time.
- Modification history.
- Attachments.
- Submission status.
- Relevant relationships with other records.

Repeated synchronisation attempts must not create duplicate records.

Conflicts must be detected and presented for appropriate resolution.

The system must never silently discard a valid offline record because another user changed related information while the device was disconnected.

## 54. Interrupted form submission

The application should protect users against interruptions.

Examples include:

- Device battery failure.
- Application closure.
- Temporary network loss.
- Server unavailability.
- Operating system restart.
- Upload interruption.

Where practical, entered information should be saved automatically as a local draft.

The system should restore an unfinished form when the user returns.

It should clearly distinguish information successfully saved from information that was not saved.

## 55. Device and user accountability

Forms must operate within the device and account management framework.

Each record should be associated with the authenticated user.

Where relevant, the system should also identify the device used to create or submit the record.

Shared devices must not cause records to be attributed to the wrong person.

Users must be able to sign out or change accounts appropriately.

Lost or withdrawn devices must be capable of having their access revoked.

Locally stored information must be protected according to the security architecture.

## 56. Accessibility and ease of use

Forms should be usable by people with different levels of literacy, technical experience and familiarity with computers.

The application should provide:

- Readable text.
- Clear labels.
- Sufficient contrast.
- Large touch controls.
- Consistent navigation.
- Understandable error messages.
- Appropriate visual indicators.
- Keyboard navigation where applicable.
- Voice and picture-based alternatives where useful.

The design should avoid relying on colour alone to communicate important information.

For example, a warning should include a text label or recognisable symbol as well as its colour.

## 57. Performance

Forms should load quickly and remain responsive.

The application should avoid retrieving unnecessary historical data or large attachments while a user is completing a simple task.

Long forms should preserve progress.

Photographs and audio should be handled efficiently, with interrupted uploads capable of resuming.

The system should be tested on the actual range of devices expected to be used in the company.

## 58. Form templates and reusable components

Common form elements should be implemented as reusable components.

Examples include:

- Employee selectors.
- Project selectors.
- Camp selectors.
- Machinery selectors.
- Date and time controls.
- Quantity and unit inputs.
- Photograph capture.
- Voice recording.
- Attachment selection.
- Approval controls.
- Confirmation dialogs.
- Validation messages.
- Audit history.

Reusable components should behave consistently throughout the application.

A correction to a shared component should not require independent redesign of every form using it.

## 59. Configuration and future changes

Form definitions and validation rules should be adaptable as company procedures evolve.

Where practical, authorised configuration should allow changes to:

- Field requirements.
- Dropdown options.
- Reference lists.
- Validation limits.
- Approval requirements.
- Available languages.
- Form templates.
- Business rules.

Configuration changes must be controlled and audited.

Changes must not silently alter the meaning of historical records.

The application should preserve the form and rule versions applicable when an important record was created or approved.

## 60. Testing and acceptance

Forms must be tested using realistic operational scenarios.

Testing should include:

- Correct data entry.
- Missing required fields.
- Invalid values.
- Unusual but legitimate entries.
- Duplicate submissions.
- Corrections.
- Concurrent editing.
- Offline entry.
- Interrupted synchronisation.
- Attachment uploads.
- Voice recording and transcription.
- Translation.
- Permission restrictions.
- Approval workflows.
- Mobile and desktop layouts.

Testing must use fictitious or appropriately protected test information.

No real employee or confidential company records should be exposed in development demonstrations or public test environments.

## 61. User acceptance testing

The actual intended users should participate in testing.

The General Managers should test approval and management forms.

Team Leaders and Team Clerks should test operational reporting and administrative forms.

Mechanics should test machinery and repair forms.

Storekeepers should test stock movement forms.

Cooks should test picture-led food requests and delivery confirmation.

Purchasing personnel should test bilingual purchasing workflows.

The development team should observe whether users can complete tasks accurately without unnecessary assistance.

Feedback should be used to simplify forms and remove unnecessary steps.

## 62. Implementation sequence

Form implementation should follow the development of the relevant modules and their underlying data models.

Suggested sequence:

1. Shared form framework and common input components.
2. User identity, permissions and audit integration.
3. Employee and attendance forms.
4. Project and workforce forms.
5. Instructions, communications and reporting forms.
6. Machinery and maintenance forms.
7. Inventory and delivery forms.
8. Purchasing forms.
9. Kitchen and food request forms.
10. Safety and incident forms.
11. Financial and management forms.
12. Cross-platform refinement and testing.

Shared components should be established early so that later modules use the same standards.

## 63. Relationship with project documentation

Form behaviour must remain consistent with the other project documents.

Relevant references include:

- UI-001 — User Interface, Dashboards and Navigation Design.
- UI-002 — Dashboard Layout Specifications.
- ARC-001 — Architecture Overview.
- SEC-001 — Security and Access Architecture.
- SYNC-001 — Offline and Synchronisation Architecture.
- DM-002 — Employee and Employment Data Model.
- DM-003 — Projects and Work Assignments Data Model.
- DM-004 — Machinery, Equipment and Maintenance Data Model.
- DM-005 — Inventory, Warehouse and Stock Management Data Model.
- DM-010 — Communications, Instructions and Reporting Data Model.
- DM-014 — Documents, Attachments and Records Management Data Model.
- DM-015 — Notifications, Alerts and Event Management Data Model.
- DM-016 — User Accounts, Roles and Permissions Data Model.
- DM-017 — System Configuration, Reference Data and Business Rules Data Model.

Where a conflict or ambiguity is identified, it should be recorded for review rather than resolved through an undocumented assumption.

## 64. Final design principles

Forms are the operational entry points to the company's information system.

They must make accurate reporting straightforward while preserving accountability, security and traceability.

The application should accommodate users who type, speak, select photographs or work with minimal written language.

It must work reliably in disconnected environments and protect information against accidental loss.

Common components and consistent design standards should make the application easier to learn, maintain and extend.

**End of UI-003 — Forms and Data Entry Design.**
