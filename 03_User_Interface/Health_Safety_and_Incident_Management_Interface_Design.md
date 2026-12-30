# UI-010 — Health, Safety and Incident Management Interface Design

**Document ID:** UI-010  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Document type:** User Interface Design  
**Scope:** Health and safety, hazard reporting, incidents, emergency response and safety management

# Part 1 — Safety Interface, Hazard Reporting and Safe Working

## 1. Purpose

This document defines the user interface requirements for health, safety and incident management within Camp Operations Manager.

The system should help personnel identify hazards, report unsafe conditions, communicate incidents and take appropriate action.

The interface must support rapid reporting in practical field conditions, including situations where users have limited literacy, unreliable connectivity or limited time to complete a report.

Safety reporting must never become so complicated that personnel hesitate to report a problem.

## 2. Safety design philosophy

The system should encourage people to report problems early.

Its primary objectives are:

- Prevent injuries and accidents.
- Identify unsafe conditions.
- Make hazards visible to responsible personnel.
- Support immediate protective action.
- Preserve incident information.
- Help management follow up unresolved problems.
- Support learning and prevention.

The system must not become a mechanism for automatically assigning blame.

A person reporting a hazard or stopping unsafe work in good faith must not be penalised simply for raising the concern.

## 3. Intended users

The safety interface should support:

- General Managers.
- Team Leaders.
- Team Clerks.
- Mechanics.
- Machine operators.
- Drivers.
- Construction personnel.
- Kitchen personnel.
- Security personnel.
- Other employees and authorised contractors.

Every person should have a straightforward way to raise a safety concern.

Access to confidential medical information must remain separate from ordinary operational safety reporting.

## 4. Common visual design

The safety interface must follow the common application design:

- Dark green.
- Black.
- White.
- Muted reddish accent.

The exact colour values will be defined in the shared design system.

Safety-related colours and symbols must be consistent throughout the application.

The interface should use:

- Large, clearly identifiable controls.
- Recognisable safety symbols.
- Short instructions.
- Simple reporting steps.
- Clear confirmation messages.
- Photographs and voice recording where useful.

Safety warnings must be visually distinguishable from ordinary notifications.

Critical warnings must never be hidden by dashboard customisation or ordinary filters.

## 5. Safety dashboard

The safety dashboard should provide a clear overview of current safety matters.

It should display:

- Critical active hazards.
- Reported incidents.
- Unresolved safety concerns.
- Work stoppages.
- Restricted equipment or work areas.
- Suspended authorisations.

The dashboard should show the current total of suspended machinery operator authorisations, grouped by authorisation type. It must use the central employee authorisation records, avoid exposing employee details in the summary, and provide access to the authorised underlying records. Dashboard visibility does not itself permit suspension or restoration.
- Outstanding corrective actions.
- High-risk unresolved matters, separated into incidents, hazards and active operational restrictions.
- Important safety instructions.
- Emergency information.

The dashboard should distinguish between new reports, acknowledged issues, actions in progress and resolved matters.

Old unresolved hazards must remain visible.

A report should not disappear merely because it is no longer new.

## 6. Simple safety reporting

Every authorised user should be able to report a safety concern through a simple interface.

The reporting process should require only essential information.

A report should support:

- Selecting a hazard category.
- Taking a photograph.
- Recording a voice message.
- Adding a short description.
- Identifying the location.
- Identifying the affected equipment or activity, where applicable.
- Submitting the report.

The system should automatically record the reporting user's identity and the submission time.

Users should not be required to complete a long form before reporting an immediate danger.

## 7. Hazard categories

The system should support configurable hazard categories.

Examples include:

- Machinery and equipment.
- Vehicles and transport.
- Working at height.
- Excavation and ground conditions.
- Electrical hazards.
- Fire.
- Fuel and chemicals.
- Slips, trips and falls.
- Water and flooding.
- Road and access conditions.
- Manual handling.
- Food safety.
- General workplace conditions.

The categories should help organise reports without restricting what users can report.

A user should always be able to describe a hazard that does not fit an existing category.

## 8. Hazard location

A safety report should identify where the hazard exists.

Location information may include:

- Camp.
- Project.
- Work area.
- Workshop.
- Warehouse.
- Road or access route.
- Building or facility.
- GPS coordinates, where available.
- Photograph showing the location.

The system should use existing project and site location records where appropriate.

Location information should remain available even when a report is created offline.

## 9. Photographs and voice reporting

Photographs and voice recordings should be normal reporting methods.

A user should be able to photograph an unsafe condition and submit it without writing a detailed explanation.

Voice recording should allow a person to explain what happened in their own language.

Where transcription or translation is available, the original recording must be preserved.

Uncertain transcription or translation must be identified rather than silently guessed.

The system should support the languages used by the workforce, including Pijin and English, with Chinese and English support where relevant.

Important safety translations must be reviewed by competent human speakers.

## 10. Immediate danger

The interface must distinguish ordinary hazard reporting from situations requiring immediate action.

Examples include:

- A person injured.
- A machine operating dangerously.
- A serious structural hazard.
- An electrical danger.
- Fire.
- Flooding or dangerous ground conditions.
- An unsafe vehicle or transport situation.
- A condition presenting an immediate threat to life.

The user should be able to identify an immediate danger with one prominent action.

The interface should display clear instructions to stop, move away or seek immediate assistance where appropriate.

The system must not give the impression that submitting an electronic report is a substitute for immediate verbal, radio or telephone communication.

## 11. Stop-work authority

Any person should be able to raise a safety concern and request that unsafe work stop.

Team Leaders and Team Clerks must be able to stop work when they identify an unsafe condition.

The interface should allow the person stopping work to record:

- Activity affected.
- Location.
- Reason.
- Immediate protective action.
- People notified.
- Photographs or voice explanation.

The system should clearly record that the work was stopped for safety reasons.

A good-faith safety intervention must not automatically be treated as misconduct or poor performance.

## 12. Work stoppage management

The system should support recording and following up work stoppages.

Suggested statuses include:

- Reported.
- Work stopped.
- Under assessment.
- Corrective action required.
- Awaiting verification.
- Authorised to resume.
- Closed.

The person responsible for the work should not be able to bypass a valid safety restriction simply by changing an ordinary task status.

The appropriate authorised person must review the issue before work resumes.

Management decisions and reasons should remain traceable.

## 13. Safety restrictions

Where an identified hazard requires a temporary restriction, the system should make that restriction visible to affected personnel.

Examples include:

- Equipment must not be operated.
- A work area must not be entered.
- A machine must remain under repair.
- A particular activity must not continue.
- An employee must not perform a restricted task.

Restrictions should identify:

- What is restricted.
- Why it is restricted.
- Who imposed the restriction.
- Date and time.
- Who may review it.
- Conditions for removal.

The interface should make active restrictions difficult to overlook.

## 14. Authorisation suspension

The system should support immediate suspension of a relevant work or equipment authorisation when a serious safety concern requires it.

A Team Clerk may suspend or remove an authorisation immediately where necessary to protect people.

The suspension should be recorded with its reason and time.

Restoration of the authorisation must remain under the authority of the General Managers.

The system should distinguish between:

- Qualification.
- Demonstrated competence.
- Formal authorisation.
- Temporary suspension.
- Restored authorisation.

A training record or previous qualification must not automatically override an active restriction.

## 15. Safety instructions

Management should be able to issue safety instructions through the common Management Instructions workflow.

Instructions may concern:

- Machinery operation.
- Restricted work areas.
- Weather conditions.
- Flooding.
- Road or access hazards.
- Fire precautions.
- Personal protective equipment.
- Temporary changes to working procedures.

Important safety instructions should require acknowledgement where appropriate.

Delivery of a notification must not be treated as proof that the recipient has read or acknowledged the instruction.

The system should retain the instruction, its recipients, acknowledgement history and any subsequent changes.

## 16. Acceptance criteria

The first safety interface prototype should demonstrate that:

- Any authorised user can report a hazard easily.
- Reports can include photographs and voice recordings.
- Reports identify the location and reporting person.
- Immediate dangers can be identified clearly.
- The interface does not delay emergency action.
- Team Leaders and Team Clerks can record work stoppages.
- Good-faith safety interventions are not automatically treated as misconduct.
- Active restrictions remain visible.
- Authorisation suspensions are recorded.
- Only authorised management can restore suspended authorisations.
- Safety instructions can be issued and acknowledged.
- Critical hazards remain visible until appropriately resolved.
- The interface is practical on mobile devices and usable offline.

**End of Part 1 of 4.**
# Part 2 — Incident Reporting, Investigation and Corrective Actions

## 17. Purpose

This section defines the interface requirements for recording, reviewing and following up workplace incidents.

The system should make it easy to record what happened, identify immediate consequences and ensure that appropriate follow-up takes place.

Incident reporting should focus on facts, safety and prevention rather than automatic blame.

## 18. Incident reporting

The system should provide a simple incident reporting workflow.

An incident may involve:

- Injury to a person.
- Machinery damage.
- Vehicle accidents.
- Property damage.
- Fire.
- Environmental damage.
- Dangerous occurrences.
- Near misses.
- Other significant operational events.

The reporting interface should allow a user to submit an initial report quickly.

Detailed information can be added later by an authorised person.

## 19. Initial incident report

The initial report should capture essential information:

- Date and time of the incident, if known.
- Date and time the report was submitted.
- Location.
- Camp or project.
- People involved.
- Type of incident.
- Short description.
- Immediate consequences.
- Immediate action taken.
- Photographs or voice recording.

The system should distinguish the time an incident occurred from the time it was reported.

Where the exact time is unknown, the user should be able to indicate an estimate.

The system must not invent missing information.

## 20. Injuries and affected persons

Where an incident involves an injured person, the initial report should record only the information needed for operational follow-up.

This may include:

- Person involved.
- Location.
- Nature of the reported injury, at a basic operational level.
- Immediate assistance provided.
- Whether medical attention was required.
- Whether the person was evacuated or transported.
- Current operational status, where appropriate.

Detailed clinical information must remain in the restricted medical records system.

The ordinary incident record should not expose private medical details to users who do not have permission to access them.

## 21. Immediate response

The interface should support recording immediate actions taken after an incident.

Examples include:

- Stopping work.
- Securing machinery.
- Moving people away from danger.
- Providing first aid.
- Contacting medical personnel.
- Arranging transport.
- Notifying management.
- Securing the affected area.

The reporting user should not be expected to complete a detailed investigation before taking immediate protective action.

The system should clearly distinguish immediate response from later investigation.

## 22. Incident severity

The system should support a configurable incident severity classification.

Suggested categories include:

- Critical.
- Serious.
- Moderate.
- Minor.

The classification should help management prioritise attention.

Severity and investigation status should remain separate.

A minor incident may still require follow-up, and a serious incident may remain unresolved for an extended period.

The system should not automatically assign severity solely from a short description or an unverified report.

## 23. Incident acknowledgement

Significant incident reports should be brought to management attention.

Either General Manager should be able to acknowledge an incident and take responsibility for coordinating its follow-up.

The record should identify:

- Acknowledging manager.
- Date and time.
- Initial assessment.
- Immediate priorities.
- Responsible follow-up personnel.

The system should preserve the original report.

Acknowledgement must not mean that the incident has been investigated or resolved.

## 24. Incident investigation

Authorised personnel should be able to add investigation information to an incident record.

The investigation interface should support:

- Description of events.
- Timeline.
- People involved or interviewed.
- Witness information.
- Photographs.
- Relevant equipment or vehicle records.
- Relevant project or work activity.
- Supporting documents.
- Findings.
- Outstanding questions.

The interface should allow information to be added progressively.

It should not require all investigation details to be available at the time of the initial report.

## 25. Facts, statements and conclusions

The system should distinguish between:

- Directly observed facts.
- Statements from involved persons.
- Witness accounts.
- Preliminary assumptions.
- Verified findings.
- Final conclusions.

These categories should not be mixed together.

The system should preserve original statements and reports.

Corrections or clarifications should be recorded as additional information rather than silently changing the original account.

This is important for maintaining a reliable incident history.

## 26. Incident photographs and evidence

The incident record should support photographs, audio recordings and documents.

Examples include:

- Photographs of the scene.
- Damaged equipment.
- Vehicle damage.
- Unsafe conditions.
- Relevant work areas.
- Supporting inspection records.
- Relevant documents.

Original files should be preserved.

The system should record the uploader and upload time.

Where the photograph was captured at a different time from its upload, both times should be distinguishable where available.

Evidence should remain linked to the incident and protected against unauthorised alteration or deletion.

## 27. Witness information

The system should allow authorised personnel to record witness information.

This may include:

- Name.
- Role.
- Contact details where appropriate.
- Relationship to the incident.
- Date of statement.
- Original statement.
- Supporting audio or written record.

Access to witness information should be restricted where confidentiality is necessary.

The system should not automatically expose all witness details to every employee involved in the incident.

## 28. Corrective actions

An investigation may identify actions required to prevent recurrence.

The system should allow corrective actions to be created and assigned.

Each action should identify:

- Required action.
- Responsible person.
- Related incident.
- Priority.
- Target date, where appropriate.
- Current status.
- Supporting information.
- Completion evidence.

Corrective actions should remain visible until properly completed or formally cancelled.

## 29. Corrective action status

Suggested statuses include:

- Proposed.
- Approved.
- Assigned.
- In progress.
- Blocked.
- Awaiting verification.
- Completed.
- Cancelled.

The system should distinguish completion from verification.

Where an action requires confirmation that a hazard has actually been removed, an authorised person should be able to verify the result.

## 30. Incident closure

An incident should not be closed merely because an initial report has been acknowledged.

Closure should require the appropriate review of:

- Investigation findings, where applicable.
- Immediate consequences.
- Corrective actions.
- Outstanding risks.
- Relevant management decisions.

The system should preserve the closure date and responsible person.

If new information emerges later, authorised users should be able to reopen the record while retaining the previous history.

## 31. Near-miss reporting

The system should support near-miss reporting without imposing excessive administrative requirements.

A near miss is an event where harm or damage could have occurred but did not.

The reporting interface should allow a person to describe the event briefly.

A photograph or voice recording should be optional.

The purpose is to identify patterns and prevent future incidents.

Near-miss reporting should be encouraged, not turned into a burdensome paperwork exercise.

## 32. Management review

The General Managers should be able to review significant incidents and their follow-up.

The management view should show:

- Incident summary.
- Severity.
- Location.
- People involved, subject to permissions.
- Acknowledgement status.
- Investigation status.
- Corrective actions.
- Outstanding issues.
- Closure status.

Significant unresolved incidents should remain visible on the management dashboard.

Old incidents with incomplete corrective actions must not disappear from attention merely because they are no longer recent.

## 33. Incident history and reporting

The system should maintain a searchable incident history.

Reports should support filtering by:

- Date range.
- Camp.
- Project.
- Incident category.
- Severity.
- Status.
- Equipment or vehicle.
- Responsible person.

Management should be able to identify recurring incident types and repeated hazards.

Historical reports should distinguish confirmed incidents from preliminary or unverified information.

## 34. Acceptance criteria

The incident reporting and investigation interface should be tested to confirm that:

- Initial reports can be submitted quickly.
- Occurrence time and report time remain distinct.
- Injury-related operational information is recorded without exposing private clinical records.
- Immediate actions can be recorded separately from investigation.
- Incident severity and investigation status remain distinct.
- Management can acknowledge and take responsibility for significant incidents.
- Facts, statements and conclusions remain distinguishable.
- Photographs and supporting evidence remain linked to the incident.
- Witness information can be appropriately restricted.
- Corrective actions can be assigned and tracked.
- Completion and verification remain distinct.
- Incidents cannot be silently erased or rewritten.
- Near misses can be reported without excessive paperwork.
- Significant unresolved incidents remain visible to management.

**End of Part 2 of 4.**
# Part 3 — Emergency Response, Medical Coordination and Safety Communication

## 35. Purpose

This section defines the interface requirements for emergency response, medical coordination and safety communication.

The system should help personnel communicate emergencies, locate relevant information and coordinate assistance.

It must remain clear that the software supports emergency response but does not replace radio communication, telephone calls, trained responders or established emergency procedures.

## 36. Emergency access

The application should provide a prominent emergency access area.

It should be available from the main navigation without requiring users to search through menus.

The emergency area should provide access to:

- Emergency contact information.
- Camp and project locations.
- Emergency procedures.
- Incident reporting.
- Medical assistance information.
- Evacuation information.
- Relevant site maps and access details.

Emergency information should be available offline wherever possible.

The interface must not depend on an internet connection to display previously downloaded emergency procedures and contact information.

## 37. Emergency reporting

A user should be able to report an emergency through a simple action.

The report should identify:

- Nature of the emergency.
- Location.
- Person reporting.
- People affected, where known.
- Immediate danger.
- Assistance required.
- Available photographs or voice recording.

The system should display a clear reminder that immediate radio or telephone contact must be used when necessary.

Submitting an electronic report must not delay contacting emergency services or responsible personnel.

## 38. Emergency notification

Critical emergency reports should be brought to management attention immediately.

Where the system is online, it should notify the designated responsible users.

Where the system is offline, it should preserve the report locally and clearly show that it has not yet been transmitted.

The interface should not display a false delivery or acknowledgement status.

Emergency notification should distinguish:

- Report created.
- Notification sent.
- Notification delivered.
- Notification acknowledged.
- Assistance coordinated.

These are separate events.

## 39. Emergency contact information

The system should maintain authorised emergency contact information.

This may include:

- General Managers.
- Camp management.
- Medical personnel.
- Emergency transport contacts.
- Helicopter evacuation operator.
- Relevant external emergency services.
- Other designated contacts.

Contact details should be configurable and periodically reviewed.

The system should display when contact information was last verified.

It should not assume that an old telephone number or contact arrangement remains valid.

## 40. Medical assistance and evacuation

The company has a 24-hour helicopter evacuation arrangement.

The system should provide access to the relevant contractual and operational information.

This may include:

- Operator contact details.
- Emergency activation procedure.
- Contract reference.
- Relevant limitations and conditions.
- Required information when requesting evacuation.
- Approved landing locations.
- Access and coordination instructions.

Landing locations must be verified with the helicopter operator before being treated as approved emergency landing zones.

A beach or other open area must not automatically be considered suitable for helicopter operations.

The system should preserve the distinction between an emergency company evacuation and a personal or non-emergency trip.

## 41. Emergency landing locations

The system should support recording and displaying approved emergency landing locations.

Each location should include, where available:

- Name or reference.
- GPS coordinates.
- Camp or project.
- Access information.
- Photographs.
- Known restrictions.
- Verification status.
- Date last checked.
- Responsible verifying person.

The system should distinguish:

- Verified and approved.
- Proposed.
- Unverified.
- Temporarily unavailable.
- Withdrawn.

Only locations confirmed by the appropriate operator or competent authority should be presented as approved landing locations.

The register should provide a read-only verification-currency view that makes unverified, review-required, review-due, retired and missing-review-date states prominent. Coordinates must not be presented as proof of suitability. Even where operator confirmation is recorded, the interface must not imply current availability, dispatch acceptance, weather suitability or safe operating conditions.

## 42. Emergency evacuation records

Where an evacuation takes place, the system should support recording the operational details.

The record may include:

- Incident reference.
- Person evacuated.
- Location.
- Date and time.
- Requesting person.
- Operator contacted.
- Activation time.
- Transport arrangements.
- Destination, where appropriate.
- Relevant operational documents.
- Completion status.

Detailed medical information should remain in restricted medical records.

The ordinary operational record should contain only the information necessary to document the emergency response.

## 43. Fire response

The interface should provide access to the company's current fire response instructions.

The present operational arrangement includes a designated beach fire assembly area.

The system should display the location and relevant instructions clearly.

It should not invent a more extensive fire-response capability than the company actually has.

Fire procedures should be reviewed and updated when equipment, trained personnel or response arrangements change.

## 44. Tsunami and natural hazards

The system should support access to approved natural-hazard information and emergency instructions.

A formal tsunami response plan remains a future item requiring development and verification.

The system should not present an unapproved procedure as an established company emergency plan.

Where management establishes an approved evacuation procedure, the interface should display:

- Warning signs or triggers.
- Immediate actions.
- Designated safe areas.
- Evacuation routes.
- Responsible personnel.
- Communication arrangements.

The current general principle is to move to higher ground inland or uphill when a tsunami threat requires evacuation, subject to official warnings and locally verified instructions.

## 45. Weather and environmental hazards

The safety interface should support reporting hazards caused by weather and site conditions.

Examples include:

- Heavy rainfall.
- Flooding.
- Unstable ground.
- Landslides.
- Dangerous river crossings.
- Blocked access roads.
- Falling trees or branches.
- Reduced visibility.
- Unsafe working conditions.

Team Leaders and Team Clerks should be able to report conditions that require work to stop.

Photographs and voice reports should be supported.

The interface should distinguish a reported weather hazard from a formal management decision to suspend a project.

## 46. Safety communication

Safety communication should use the common company messaging and instruction system.

The interface should support:

- Emergency notices.
- Safety instructions.
- Hazard alerts.
- Work restrictions.
- Evacuation instructions.
- Corrective-action updates.
- Confirmation of acknowledgement.

Critical safety instructions should be clearly distinguishable from ordinary messages.

The system should identify who received and acknowledged an instruction.

Delivery of a message must not be treated as proof that the recipient understood it.

## 47. Safety briefings

The system should support recording formal or informal safety briefings where appropriate.

A briefing record may include:

- Date.
- Location.
- Subject.
- Person conducting the briefing.
- Participants.
- Main points discussed.
- Supporting photographs or documents.
- Acknowledgement, where required.

The system should avoid imposing a formal briefing record for every ordinary conversation.

The level of documentation should reflect the importance and nature of the activity.

## 48. Language and interpretation

Safety information must be understandable to the people expected to follow it.

The system should support the relevant workforce languages, particularly Pijin and English.

Chinese and English should also be supported where needed.

Important safety instructions must be reviewed by competent human speakers.

Automatic translation may assist with communication, but it must not be treated as authoritative where an inaccurate translation could create danger.

Original audio should be retained when voice reporting or interpretation is used.

Uncertain translations must be flagged.

## 49. Offline emergency information

Emergency information should be available locally on authorised devices.

The system should retain essential information such as:

- Emergency procedures.
- Contact information.
- Camp maps.
- Project locations.
- Relevant access routes.
- Emergency instructions.

Users should be able to consult this information even when Starlink or the central server is unavailable.

Changes to emergency information should synchronise when connectivity returns.

The application should indicate when locally stored emergency information was last synchronised.

## 50. Acceptance criteria

The emergency and safety communication interface should be tested to confirm that:

- Emergency access is prominent and easy to find.
- Emergency reports can be submitted quickly.
- The system does not delay radio or telephone communication.
- Critical reports are brought to management attention.
- Offline reports are clearly identified as unsent.
- Emergency contacts can be maintained and verified.
- Helicopter evacuation information is accessible.
- Proposed and approved landing locations are distinguishable.
- Evacuation records protect private medical information.
- Fire and natural-hazard procedures reflect approved company arrangements.
- Weather hazards can be reported easily.
- Safety instructions and acknowledgements are traceable.
- Safety briefings can be recorded without excessive paperwork.
- Important translations are subject to human review.
- Essential emergency information remains available offline.

**End of Part 3 of 4.**
# Part 4 — Privacy, Oversight, Records and Final Acceptance Criteria

## 51. Purpose

This section defines the privacy, access control, management oversight and record-retention requirements for the health and safety interface.

Safety records may contain sensitive personal information. The interface must make relevant operational information accessible without exposing confidential medical details unnecessarily.

## 52. Separation of safety and medical records

The system must distinguish between ordinary safety records and confidential medical records.

Ordinary safety records may contain:

- Incident references.
- Basic injury-related operational information.
- Work restrictions.
- Fitness-for-work status where authorised.
- Evacuation records.
- Corrective actions.
- Relevant safety decisions.

Detailed medical information must remain in the restricted medical records area.

This separation should apply throughout the application, including dashboards, reports, notifications, search results and exported documents.

## 53. Access permissions

Access should depend on the user's role and legitimate operational responsibilities.

The intended access model is:

**General Managers**

- Access company-wide safety reports and operational incident records.
- Review serious incidents and corrective actions.
- Review work-related fitness restrictions where appropriate.
- Access confidential medical information only under the separately defined medical access rules.

**Team Leaders**

- Report and review safety matters relevant to their responsibilities.
- Review restrictions affecting their teams and activities.
- Coordinate corrective actions assigned to them.
- Access only the personal information necessary for their duties.

**Team Clerks**

- Report hazards and incidents.
- Record immediate safety actions.
- Suspend or remove an authorisation when necessary to protect people.
- Review relevant restrictions and instructions.
- Submit and follow up safety reports.

**Mechanics**

- Review machinery-related safety defects and restrictions.
- Record technical findings and corrective actions.
- Confirm relevant equipment repair and readiness information.

**Other employees**

- Report hazards and incidents.
- Receive relevant safety instructions.
- View information necessary to work safely.

**Accountants and technical support**

- No automatic access to confidential medical information.
- Access to ordinary safety information only where specifically authorised and necessary.

## 54. Medical confidentiality

Medical information must be protected by strict access controls.

Clinical records should be accessible only to authorised medical personnel and other specifically authorised persons under the medical access rules.

General Managers should receive relevant work-related fitness information and restrictions without automatically receiving detailed clinical records.

For example, management may need to know that an employee is temporarily restricted from operating machinery without needing access to the employee's diagnosis or treatment details.

Medical information should not appear in ordinary notifications, general reports or management dashboards.

## 55. Emergency access to confidential information

The system should support controlled emergency access where disclosure of otherwise restricted medical information is genuinely necessary to protect life or provide urgent care.

Emergency access must:

- Require an authorised user.
- Record the reason.
- Record the person accessing the information.
- Record the date and time.
- Identify the information accessed.
- Generate an auditable event.
- Be subject to subsequent review.

Emergency access must not become a routine alternative to normal permissions.

## 56. Audit history

Important safety actions must be recorded in the audit history.

Examples include:

- Hazard submission.
- Incident submission.
- Incident acknowledgement.
- Severity changes.
- Investigation updates.
- Work stoppages.
- Safety restrictions.
- Authorisation suspensions.
- Authorisation restoration.
- Corrective-action assignment.
- Corrective-action verification.
- Incident closure or reopening.
- Emergency access to restricted information.

The audit history should identify the person responsible and the date and time of the action.

Original reports and significant historical decisions must not be silently overwritten.

## 57. Notifications and alerts

The safety system should support configurable notifications.

Critical notifications should include:

- Serious incidents.
- Immediate danger.
- Emergency evacuation.
- Critical unresolved hazards.
- Serious machinery safety restrictions.
- Significant safety instructions requiring acknowledgement.

Routine notifications may include:

- New hazard reports.
- Assigned corrective actions.
- Approaching action deadlines.
- Investigation updates.
- Routine inspection findings.

The system should avoid unnecessary notification overload.

Critical warnings must remain visible until appropriately acknowledged and addressed.

Acknowledgement alone must not clear an unresolved hazard.

## 58. Management dashboard and oversight

The General Managers should have a company-wide safety overview.

The dashboard should support:

- Company-wide safety status.
- Camp-level safety status.
- Project-level safety status.
- Active hazards.
- Significant incidents.
- Open investigations.
- Work stoppages.
- Active restrictions.
- Outstanding corrective actions.
- Emergency events.
- Repeated hazard categories.

Management should be able to open the underlying records directly.

The dashboard should distinguish confirmed information from preliminary reports, estimates and unverified statements.

Missing information must not be interpreted as evidence that no safety problem exists.

## 59. Safety trends and reporting

The system should support historical reporting to help management identify recurring problems.

Possible reporting subjects include:

- Incidents by category.
- Incidents by location.
- Machinery-related incidents.
- Vehicle incidents.
- Repeated hazards.
- Corrective-action completion.
- Work stoppages.
- Near-miss reports.
- Outstanding safety restrictions.

Reports should distinguish the number of reported events from verified conclusions.

The system should not use incident counts alone to judge individual employee performance.

An increase in reporting may indicate better reporting behaviour rather than worsening safety.

## 60. Record retention

Safety and incident records should be retained according to company policy and applicable legal requirements.

The system should support:

- Permanent incident references.
- Searchable historical records.
- Supporting photographs and documents.
- Investigation history.
- Corrective-action history.
- Audit records.
- Controlled archival.

Records must not be deleted merely because an employee leaves, a project finishes or a machine is retired.

Any authorised correction or archival action must preserve the appropriate history.

Retention periods and legal requirements should be confirmed before final implementation.

## 61. Reports and document presentation

Safety reports should use the shared company document and PDF presentation design.

A report may include:

- Incident reference.
- Date and location.
- Incident category and severity.
- Initial description.
- Investigation findings.
- Photographs.
- Corrective actions.
- Management decisions.
- Closure information.

Reports must respect access permissions.

Confidential medical details and restricted personal information must not be included in ordinary safety reports.

The system should support controlled distribution to authorised recipients.

Issued reports should retain their version, creation date and audit history.

## 62. Mobile interface

The safety interface must be practical on Android handheld devices and tablets.

Important actions should remain accessible without navigating through multiple screens.

The mobile interface should support:

- Quick hazard reporting.
- Incident reporting.
- Photographs.
- Voice recordings.
- Location capture.
- Safety instructions.
- Acknowledgements.
- Emergency information.
- Offline access.

Buttons and controls should be large enough for practical field use.

The interface should remain usable in difficult lighting and ordinary outdoor working conditions.

## 63. Offline operation and synchronisation

Safety reporting must work when connectivity is unavailable.

Users should be able to create reports and store supporting photographs or recordings locally.

The application should display whether a record is:

- Saved locally.
- Waiting to synchronise.
- Synchronising.
- Successfully synchronised.
- Affected by a synchronisation problem.

The system must preserve the original report and prevent duplicate records during synchronisation.

Conflicting updates must be handled through the common synchronisation rules.

A safety report must never disappear because a device loses connectivity or an upload fails.

## 64. Configuration and future development

Safety categories, notification rules, severity classifications and report formats should be configurable through authorised system administration.

The design should not hardcode assumptions that prevent future changes to company procedures.

Future development may include:

- Digital inspection checklists.
- Scheduled safety inspections.
- Equipment-specific safety procedures.
- Training and competency links.
- Safety induction records.
- More advanced trend analysis.
- Integration with approved external emergency services.

These additions should build on the common safety and incident records rather than create disconnected systems.

## 65. Prototype and testing requirements

The first working prototype should be tested with realistic operational scenarios.

Testing should include:

1. A worker reports an unsafe condition using a photograph.
2. A Team Clerk records an immediate work stoppage.
3. A machine operator reports a serious equipment defect.
4. A minor injury is reported and referred for appropriate assistance.
5. A serious incident is acknowledged by a General Manager.
6. An investigation is updated with witness information and photographs.
7. Corrective actions are assigned and verified.
8. An authorisation is suspended and later restored by management.
9. An emergency report is created while the device is offline.
10. A critical safety instruction is issued and acknowledgement is tracked.
11. A user attempts to access confidential medical information without permission.
12. A safety report is synchronised after a device reconnects.
13. An unresolved hazard remains visible after several days.
14. An issued safety report is retrieved from the historical records.

Testing should involve people who will actually use the system.

The objective is to identify confusing controls, unnecessary paperwork, missed warnings and practical difficulties before deployment.

## 66. Final acceptance criteria

UI-010 should be considered ready for formal design review when the following requirements have been addressed:

- Simple hazard and incident reporting.
- Photograph and voice-based reporting.
- Clear immediate-danger handling.
- Work stoppage recording and follow-up.
- Safety restrictions and authorisation suspension.
- Incident investigation and corrective-action tracking.
- Emergency contact and evacuation information.
- Access to approved emergency procedures.
- Safety communication and acknowledgement.
- Pijin and English support, with Chinese and English where relevant.
- Offline reporting and synchronisation.
- Strict separation of ordinary safety records and confidential medical information.
- Role-based access permissions.
- Auditable access to sensitive information.
- Company-wide management oversight.
- Searchable historical safety records.
- Consistent reporting and PDF presentation.
- Practical mobile operation.
- Successful testing under realistic field conditions.

## 67. Relationship with other project documents

UI-010 must be implemented consistently with the following documents:

- DM-008 — Health, Safety and Incident Management Data Model.
- DM-016 — User Accounts, Roles and Permissions Data Model.
- DM-018 — Training, Competency, Qualifications and Authorisations Data Model.
- DM-020 — Operational Scheduling, Work Planning and Task Management Data Model.
- DM-021 — Transport, Fleet Operations and Journey Management Data Model.
- DM-024 — Environmental Management, Waste and Resource Monitoring Data Model.
- DM-025 — Legal, Regulatory, Permits and Contractual Obligations Data Model.
- SEC-001 — Security and Access Architecture.
- SYNC-001 — Offline and Synchronisation Architecture.
- UI-001 — User Interface, Dashboards and Navigation Design.
- UI-004 — Reports, Documents and PDF Presentation Design.

Any inconsistency should be referred to the relevant requirements, architecture or decision registers before implementation.

---

**End of UI-010 — Health, Safety and Incident Management Interface Design.**

**Document status:** Version 0.1 — Initial working draft — not formally approved.

**Completion:** Four parts supplied. Awaiting review and confirmation.


### Incident register date filtering

The incident register supports separate inclusive date-time ranges for when an incident occurred and when it was reported. Users should be able to set either range independently. Date-time values must retain their timezone, and reversed ranges should be rejected with a clear validation message. Filtering is read-only and does not change incident records or their timeline.


### Incident register text search

Users should be able to search the incident register by a case-insensitive text fragment appearing in either the incident reference/code or the incident description. Leading and trailing whitespace should be ignored. Search terms must contain at least two non-whitespace characters and be limited to 100 characters. Text search should compose with category, responsibility, status, severity, machinery asset and date-time filters while preserving company scope and read-only behaviour.

### Incident register category and responsibility filters

The incident register should allow users to narrow results by incident category, reporting employee and assigned employee. These filters can be combined with status, severity, machinery asset and date-time ranges. The register remains company-scoped and read-only.

### Incident register sorting

Users should be able to sort incident register results by occurrence date, report date, severity, status, category or incident reference, in ascending or descending order. The default view should show the newest occurrence first. Equal sort values must have a consistent order when users move between result pages. Sorting must compose with search and filters without changing incident records.


### Incident register pagination information

The incident register should expose the total number of records matching the current filters separately from the current page of results. The interface can use this value with the page limit and offset to show the number of matching incidents and navigate through pages, including when the final page is partially filled. The existing incident-list response format should remain compatible with clients that do not use pagination metadata.

### Safety dashboard incident overview

The safety dashboard obtains a company-scoped summary of total and unresolved incidents, critical unresolved incidents, new reports, acknowledged matters, investigation/action work, monitoring matters and resolved/closed incidents. Workflow-state counts remain separately available so users can distinguish new reports from acknowledged, active, monitoring and resolved matters. Critical unresolved matters must remain prominent and cannot be hidden by ordinary dashboard filters. The summary contains operational counts only and must not expose confidential medical information.


### Safety dashboard unresolved incident aging

The safety dashboard should make unresolved reports harder to overlook by showing aging groups based on the time the report was received: less than one day, one to less than seven days, seven to less than thirty days, and thirty days or more. It should also show the age of the oldest unresolved report. Resolved and closed matters are excluded from these indicators. The values are operational summaries only and do not change incident status or hide older unresolved hazards.


### Safety dashboard corrective-action oversight

The safety dashboard should make outstanding corrective work visible by showing the total open workload, separating open from in-progress actions, highlighting overdue actions and actions due within seven days, and identifying unassigned actions. Only outstanding work attached to unresolved incidents contributes to these indicators. Completed or cancelled actions and actions belonging to resolved or closed incidents must not inflate the outstanding workload. The dashboard indicators are summaries; users open the underlying corrective-action records to review details and take action. The dashboard also separately surfaces overdue open or in-progress corrective actions attached to unresolved high- or critical-severity incidents. This is a parent-incident risk indicator, not an independently assigned action priority.


### Safety dashboard operational hazard controls

The safety dashboard summary includes active hazards, critical active hazards, active stop-work actions and active operational restrictions. These figures must remain visible until the corresponding records reach their documented terminal states. Dashboard counts are oversight indicators; they do not themselves clear restrictions or authorise work to resume.

### Safety dashboard incident category trends

Management can view a rolling 30-day breakdown of recorded incident reports by category to help identify recurring problem areas. The display must state the reporting window and distinguish report counts from verified investigation findings or conclusions. It must not present incident counts as a measure of individual employee performance. Selecting a category should lead to the underlying company-scoped incident records.

### Safety dashboard incident location trends

Management can view a rolling 30-day breakdown of reported incidents by recorded project location. Each location is labelled using its registered name, with incidents lacking a linked location shown separately as "Location not recorded". The reporting window must be visible, and selecting a location should open the matching company-scoped incident records. Location trends are operational indicators, not verified findings or measures of individual employee performance.


### Emergency instruction issue, delivery and acknowledgement

The emergency instruction view must make the issuing authority, emergency type, issue time, affected camp/project/location scope, immediate instruction text and intended recipients immediately visible. Active and cancelled instructions must be visually distinct, and a replacement instruction must appear as a separate record rather than overwriting the earlier instruction.

Each instruction displays its chronological event history, including complete revised instruction text, delivery outcomes, acknowledgements and actions recorded. Delivery outcomes must distinguish delivered, not delivered and unable to confirm. Acknowledgements must distinguish acknowledged, declined and unable to acknowledge. An attempted transmission, queued offline message or synchronisation operation must never be displayed as confirmed delivery or receipt.

The interface must show the recorded issue and event timestamps with their time-zone context. It must not imply that every intended recipient received or acknowledged an instruction. If connectivity is unavailable, the interface must preserve the last known delivery state and make the need for established radio/telephone communication clear.

### Emergency response procedure currency

The emergency procedure register must provide a read-only status view showing each procedure name, type, version, explicit approval state, effective date, review date and the date on which currency was evaluated. Distinguish draft, unverified, retired, review-required, not-yet-effective, review-due, review-overdue, missing-date and within-recorded-date states. Missing dates must remain visibly unknown rather than suggesting unlimited validity.

The view must not label a procedure operationally ready merely because it is approved or within its recorded dates. It must not imply field validation, current site suitability, worker communication or external-authority acceptance. Approval and revision actions remain separate from the status view.


### Emergency procedure review-required action

Provide a deliberate management action to mark a currently approved procedure as requiring review. Require the reason, supporting evidence, durable reference and timestamp, and display the resulting review-required status prominently. Preserve the prior approved content and approval evidence. The action must not imply that a replacement procedure is available or approved; reapproval is a separate workflow.


### Emergency procedure retirement action

Provide a deliberate management action to retire an approved or review-required procedure version. Require the retirement reason, supporting evidence, durable reference and timezone-aware timestamp. Show the resulting retired status while preserving the prior procedure content and approval evidence. Draft versions cannot be retired through this action; retirement must not imply that a replacement procedure exists or is approved.


### Emergency procedure approval history

The emergency procedure detail view provides a chronological approval-history panel showing each approval cycle, its authenticated approver, approval timestamp, evidence, reference and recorded effective/review dates. Reapproval after a review-required status must show the preceding approval snapshot alongside the new approval, so users can compare the evidence without losing the earlier record. The panel is read-only; approval and reapproval remain controlled management actions.

### Emergency procedure lifecycle history

The procedure detail view provides a read-only chronological lifecycle timeline covering creation, approvals and reapprovals, review-required transitions and retirement. Each entry displays its event type, recorded time, authenticated actor and supporting evidence/reference. Keep this distinct from the approval-history panel while allowing users to understand the full sequence of controlled status changes. The timeline must not imply that a recorded action proves field suitability or operational readiness.



### Approved emergency procedure version protection

The procedure detail view treats the procedure type, name, version, scope/location and content of an approved version as a fixed historical record. A correction or substantive change is made as a new draft version and follows its own approval process; it must not overwrite the approved version. The existing version remains visible when review is required or it is retired. Reapproval updates approval-cycle evidence and dates without silently changing the underlying instruction text.


### Emergency response procedure version supersession

The procedure register exposes a controlled supersession action only when a separately approved, effective higher version exists in the same company and procedure series. The action requires a timezone-aware supersession timestamp, reason, supporting evidence and durable reference. It retires the prior approved/review-required version atomically and records the replacement link and authenticated actor. Supersession history is accessible from either version. The replacement's approval and review currency remain separately visible; supersession does not imply instruction delivery, acknowledgement or field implementation.


### Emergency landing-zone verification history

The landing-zone detail view provides a read-only chronological verification-history panel. Each entry shows the recorded verification time, authenticated staff member, operator representative, operator confirmation reference, review due date and supporting evidence. Reverification creates a new history entry while the current summary displays the latest recorded verification. Earlier entries must remain visible and uneditable. Keep coordinate presence, recorded operator suitability confirmation and present operational availability distinct; the interface must never infer safe landing, access, weather suitability, aircraft availability or dispatch readiness from a historical verification.


### Emergency landing-zone review-required action

The landing-zone detail view provides an authorised management action to mark a currently verified record as requiring review. The action requires the timestamp, reason, supporting evidence and durable reference, and the resulting status must be prominent. Preserve the previous verification details and read-only verification timeline. Display the record as requiring reassessment, not as currently verified or available; this status change does not itself determine present site safety, access, weather suitability or aircraft availability.


### Emergency landing-zone retirement terminal state

A retired landing-zone record remains visibly retired and cannot be reverified or returned to an active verification state. The interface must not offer a reverification action for retired records and must show their prior verification history as historical evidence only. A location requiring reassessment remains eligible for the normal evidence-backed reverification action while its status is `review_required`. If a retired location is reconsidered in the future, it must be recorded as a separate new landing-zone record; the retired history must remain intact.


### Database-enforced landing-zone retirement

The retired state is enforced by the database as well as the API. Retired records remain historical-only and cannot be reactivated through alternate write paths. If a location is reconsidered, create a separate record while retaining the retired record and its history.


### Retired landing-zone record protection

A retired landing-zone detail view is historical and read-only. Do not present edit, verification, review or reactivation actions for the retired record. Preserve its recorded location details and prior verification/lifecycle history for reference. Reconsideration must use a separate new record, leaving the retired record unchanged.


### Permanent retention of retired landing-zone records

The retired landing-zone detail view is historical and read-only. Do not offer deletion or editing actions. Retired records and their verification/lifecycle evidence are retained as permanent historical references; reconsideration requires a separate new record.


### Emergency evacuation arrangement verification history

The evacuation-arrangement detail view provides a read-only chronological verification-history panel. Each entry shows the recorded verification time, provider name, service or contract reference, provider representative, provider confirmation reference, supporting evidence, activation instructions, validity and review dates, and the authenticated staff member who recorded it. Reverification adds a new history entry; earlier provider-confirmation cycles remain visible and uneditable. Clearly distinguish historical confirmation from present provider availability, dispatch capacity or live service readiness.


### Evacuation arrangement review-required workflow

For a currently verified evacuation arrangement, provide a review-required action that captures the event time, reason, evidence and reference. Show the arrangement as requiring review while retaining its previous provider confirmation and verification history for context. Do not offer the action for unverified or retired arrangements. Once provider details have been checked again, an authorised user may record a fresh verification, which creates a new history entry. Display the status as a currency warning, not as a statement that the provider is unavailable.

### Emergency evacuation arrangement review-required workflow

For a currently verified emergency evacuation arrangement, authorised safety managers can record a review-required transition with event time, reason, evidence and a durable reference. The interface must show the current status as review-required while retaining access to the prior provider confirmation and immutable verification history. Reverification requires fresh provider confirmation and creates a new history entry. Do not present a review-required record as verified currency or infer live provider availability, capacity or response readiness. Repeated review-required actions are unavailable until a new verification has occurred.

### Emergency evacuation arrangement retirement workflow

Authorised safety managers may retire a verified or review-required evacuation arrangement by recording the retirement time, reason, evidence and durable reference. The detail view must retain the previous provider confirmation and verification history, display the retired state prominently and present the record as historical/read-only. Do not offer reverification, editing or deletion actions for retired arrangements. If an arrangement is reconsidered, create a separate record and verify it afresh. Retirement does not itself establish replacement capacity or live availability.


### Retired evacuation arrangement database protection

A retired emergency evacuation arrangement is displayed as a permanent historical record. Its recorded details and provider-verification history remain available for reference, but no edit, reverification, reactivation or deletion action is offered. The database also rejects updates and deletion of retired records, so alternate write paths cannot change the historical record. Reconsideration requires a separate new arrangement.


### Emergency evacuation arrangement lifecycle history

The arrangement detail view provides a read-only chronological history of creation, each provider verification, review-required transitions and retirement. Show the recording actor, recorded time and the relevant provider confirmation, evidence and durable references. Retain each verification as a separate event, including reverification after review. Clearly distinguish the recorded event time from the provider-supplied verification time. The timeline is historical evidence only and must not imply current provider availability, capacity or response readiness.


### Emergency evacuation arrangement replacement and supersession

For an arrangement that is no longer the selected record, provide an evidence-backed supersession action linking it to a separately verified replacement of the same arrangement type. Capture the supersession time, reason, evidence and durable reference. Show the prior record as retired and display the replacement link on both arrangement detail views. Preserve both records and their full verification/lifecycle timelines. The replacement's recorded verification is historical evidence only and must not be presented as live availability, capacity, dispatch readiness or operational suitability.


### Emergency evacuation arrangement supersession lineage

From any arrangement in a replacement chain, authorised readers can open a read-only lineage view showing every recorded predecessor/replacement link in chronological order. The view must include the evidence-backed relationship and preserve the distinct lifecycle and verification history of each arrangement. It must not imply that the latest recorded replacement is currently available, suitable or ready for dispatch.


### Emergency evacuation arrangement supersession history protection

Present the supersession chain as read-only historical evidence. Do not provide edit, detach or delete controls for an established link. The database protects the link history from updates, deletion and table truncation, and validates each new relationship against the retired prior record, currently verified same-type replacement and verification chronology. A replacement can later be superseded through a new authorised action, extending the chain without changing earlier links. Keep each arrangement's current verification currency and provider availability separate from its historical place in the chain.


### Emergency evacuation arrangement supersession terminal status

From any arrangement in a supersession chain, provide a read-only status view identifying the current terminal arrangement and the complete historical replacement lineage. Clearly distinguish the requested record from the terminal record, and display the terminal record's current verification status, last verification timestamp, validity date and review due date. Never present this result as live provider availability, capacity or dispatch readiness. If the chain cannot be resolved to exactly one terminal record, surface an integrity conflict rather than guessing.


### Emergency evacuation arrangement supersession chain overview

Provide a read-only company-wide overview of established supersession chains. Each row identifies the original arrangement, current terminal replacement, arrangement/link counts, and terminal verification currency as of the selected evaluation date. Opening a chain shows its complete chronological immutable lineage. Display integrity conflicts explicitly rather than choosing a root or terminal when the structure is ambiguous. Label the currency as administrative verification status only; never imply live provider availability, capacity or dispatch readiness.


### Emergency evacuation arrangement supersession reconciliation

Provide a read-only reconciliation report alongside the chain overview. Group findings by connected component and show arrangement/link counts, root/terminal counts, and stable issue codes. Clearly distinguish consistent components from components requiring investigation. Preserve all source records and links; do not offer automated repair, deletion or link reassignment controls. The report is an administrative integrity check only and must not imply provider availability, capacity or dispatch readiness.


### Emergency evacuation arrangement supersession record detail

From an arrangement record, provide a read-only reconciliation detail showing its connected component, root/terminal counts, integrity findings, and its direct incoming and outgoing supersession links. Clearly distinguish a record with no supersession history from a component with integrity issues. Preserve immutable history and provide no repair, deletion or reassignment controls. Do not imply provider availability, capacity or dispatch readiness.



### Emergency evacuation arrangement supersession register

Provide a company-wide register with one row per evacuation arrangement, including unlinked records. Show arrangement identity/type and current recorded verification status alongside the connected component's root/terminal counts, integrity status and stable findings. Where a unique terminal record can be resolved, show its identity, recorded verification status and administrative currency evaluated on the selected date. Malformed components must remain visible with explicit integrity issues rather than causing the whole register to fail or silently selecting a terminal. Support stable pagination and retain company scoping. Label the currency as administrative verification recordkeeping only; never imply live provider availability, capacity, dispatch readiness or operational suitability.


### Supersession register filtering
The read-only company-wide supersession register can be narrowed by verification/lifecycle status, supersession integrity (`not_linked`, `consistent`, `issues_found`), and root/terminal administrative currency (`unverified`, `review_required`, `retired`, `expired`, `review_due`, `current`, `undated`). Currency filtering uses the optional deterministic `as_of` date and the uniquely resolved root or terminal arrangement respectively; all rows in a matching component are returned, while components without the corresponding unique endpoint do not match. Filters combine with AND semantics and are applied before pagination, so the count header and page results describe the filtered set. Invalid filter values are rejected. Also support an exact `arrangement_type` filter using the stored arrangement type on both the register and its summary; apply it before pagination and calculate summary totals over the complete matching set. Also support a case-insensitive partial `arrangement_name` search on both endpoints, with filtered pagination/counts and complete-population summary totals. Also support a case-insensitive partial `terminal_arrangement_name` search against the resolved terminal arrangement, returning every matching arrangement row in that supersession component; components without a unique terminal name do not match. Also support a case-insensitive partial `root_arrangement_name` search against the uniquely resolved root arrangement, returning every row in that component; components without a unique root name do not match. Also support an exact `root_arrangement_type` filter using the uniquely resolved root arrangement type, returning every row in a matching component; components without a unique root do not match. Also support an exact `terminal_arrangement_type` filter using the uniquely resolved terminal arrangement type, returning every row in a matching component; components without a unique terminal do not match. Also support a `root_verification_status` filter (`unverified`, `verified`, `review_required`, `retired`) using the uniquely resolved root's verification state, returning every row in a matching component; components without a unique root do not match. Also support a `terminal_verification_status` filter (`unverified`, `verified`, `review_required`, `retired`) using the uniquely resolved terminal's verification state, returning every row in a matching component; components without a unique terminal do not match. The view remains administrative only and must not imply live provider availability or dispatch readiness.


### Supersession register summary
The company-wide register summary provides counts by integrity, arrangement verification status, and uniquely resolved root/terminal verification status and root/terminal administrative currency, plus distinct supersession-component and linked-arrangement totals. It accepts the same optional `as_of` date and optional verification, integrity, root/terminal verification and root/terminal currency filters as the register. When filters are supplied, every total and distribution describes the complete filtered population, not a page. Include distributions by uniquely resolved root and terminal arrangement type; do not invent a type for a missing or ambiguous endpoint. Also report distinct-component distributions by arrangement count and supersession-link count, counting each component once, including unlinked single-arrangement components. Include a component-level integrity-status distribution that counts each component once, including unlinked components, rather than weighting longer components by their arrangement rows. Also include a distribution of distinct components by the number of unique integrity finding codes they contain, including zero-finding components, and counts by finding code where each component contributes at most once to each code. Also report distinct-component distributions by root count and terminal count so components with ambiguous branching structure remain measurable without counting each arrangement row as a separate component. Include distinct-component distributions for root and terminal currency status and root and terminal verification status so longer chains do not receive extra weight; omit unresolved endpoint statuses. Also include distinct-component distributions for root and terminal arrangement type, omitting unresolved endpoints. The summary is not a live availability or dispatch-readiness indicator.

### Emergency evacuation arrangement-level integrity finding summaries

In the supersession register summary, display the distribution of arrangement rows by unique integrity finding count and counts by finding code. Keep these arrangement-level values distinct from component-level counts, since a finding associated with a linked component can appear on more than one arrangement row. Also display a distribution of each arrangement’s own administrative currency status, independently of the linked component’s root and terminal currency statuses.


### Arrangement-weighted supersession component size summaries

Alongside distinct-component size distributions, show arrangement-weighted distributions for the number of arrangements and supersession links in each arrangement's connected component. Make the weighting explicit: every arrangement row contributes once, so larger components contribute proportionally more than smaller components. Keep these values visually distinct from the component-weighted distributions, where each component contributes once. Include unlinked arrangements in the one-arrangement and zero-link buckets. Also display arrangement-weighted root-count and terminal-count distributions, with every selected arrangement row contributing once according to its component's root and terminal counts. Keep these separate from the distinct-component distributions. Also display arrangement-weighted root and terminal administrative currency-status distributions, with every selected arrangement row contributing once according to the corresponding component endpoint status; omit unresolved endpoints and keep these separate from the distinct-component distributions. Also display arrangement-weighted root and terminal verification-status distributions, with every selected arrangement row contributing once according to the corresponding component endpoint verification status; omit unresolved endpoints and keep these separate from the distinct-component distributions. Also display arrangement-weighted root and terminal arrangement-type distributions, with every selected arrangement row contributing once according to the corresponding component endpoint arrangement type; omit unresolved endpoints and keep these separate from the distinct-component distributions. Also display an arrangement-weighted component integrity-status distribution, where every selected arrangement row contributes once according to its connected component integrity status, including unlinked single-arrangement components. Keep it separate from the distinct-component integrity-status distribution. Also display arrangement-weighted component integrity-finding-count and finding-code distributions: every selected arrangement row contributes once according to the unique finding count and unique finding codes of its connected component, including zero-finding components. Keep these separate from distinct-component finding distributions and arrangement-level finding distributions.


### Supersession component endpoint verification-status pair summaries

Show the joint verification-status combination for each component's root and terminal arrangements, separately from the individual root and terminal status distributions. Present both a distinct-component view, where each component contributes once, and an arrangement-weighted view, where each selected arrangement contributes once according to its component. Label unresolved endpoints explicitly and retain the stable root/terminal pair distinction so that marginal totals do not conceal which endpoint states occur together.


### Supersession component endpoint currency-status pair summaries

Show the joint administrative currency-status combination for each component's root and terminal arrangements, separately from the individual root and terminal currency-status distributions. Present both a distinct-component view, where each component contributes once, and an arrangement-weighted view, where each selected arrangement contributes once according to its component. Label unresolved endpoints explicitly and retain the stable root/terminal pair distinction so that marginal totals do not conceal which endpoint currency states occur together.


### Supersession component endpoint arrangement-type pair summaries

Show the joint arrangement-type combination for each component's root and terminal arrangements, separately from individual root and terminal arrangement-type distributions. Present both a distinct-component view, where each component contributes once, and an arrangement-weighted view, where each selected arrangement contributes once according to its component. Label unresolved endpoints explicitly and retain the stable root/terminal pair distinction so marginal totals do not conceal which endpoint arrangement types occur together.


### Supersession component endpoint operational-state pair summaries

Show the combined operational state of each component's root and terminal arrangements, with each endpoint state displaying arrangement type, verification status and administrative currency status together. Present both a distinct-component view and an arrangement-weighted view. Label missing endpoint attributes explicitly as unresolved and preserve the full root/terminal pairing so users can identify combinations that separate single-dimension summaries cannot reveal.


### Supersession component endpoint count-pair summaries

Display the joint root-count and terminal-count combination for each supersession component, separately from the individual root-count and terminal-count distributions. Provide both a distinct-component view, where each component contributes once, and an arrangement-weighted view, where each selected arrangement contributes once according to its component. Use stable root/terminal pair labels so users can identify components with unusual endpoint topology, including multiple roots or terminals.


### Arrangement operational-state distribution

Display a distribution of each evacuation arrangement's combined operational state, joining its arrangement type, verification status and administrative currency status. Each selected arrangement contributes once. Label a missing arrangement type as unresolved, and retain the arrangement-level view separately from component endpoint operational-state pair summaries.


### Arrangement endpoint operational-state pair distribution

### Arrangement endpoint count-pair distribution

Display the joint root and terminal endpoint counts for each selected arrangement. Each arrangement contributes once. Keep this arrangement-level topology distribution distinct from the distinct-component and arrangement-weighted component endpoint count-pair summaries.

Present the joint root/terminal operational states for selected arrangements. Each arrangement contributes once. Each endpoint state combines arrangement type, verification status and administrative currency status, with missing endpoint types shown as unresolved. Keep this arrangement-level distribution distinct from component-weighted and arrangement-weighted component endpoint summaries.


### Arrangement endpoint verification-status pair distribution

Display the joint verification status of each selected arrangement's root and terminal endpoints. Each arrangement contributes once. Label unresolved endpoint statuses explicitly. Keep this arrangement-level distribution distinct from distinct-component and arrangement-weighted component endpoint verification-status pair summaries.


### Arrangement endpoint currency-status pair distribution

Display the joint administrative currency status of each selected arrangement's root and terminal endpoints. Each arrangement contributes once. Label unresolved endpoint currency statuses explicitly. Keep this arrangement-level distribution distinct from distinct-component and arrangement-weighted component endpoint currency-status pair summaries.


### Arrangement endpoint arrangement-type pair distribution

Display the joint arrangement type of each selected arrangement's root and terminal endpoints. Each arrangement contributes once. Label unresolved endpoint arrangement types explicitly. Keep this arrangement-level distribution distinct from distinct-component and arrangement-weighted component endpoint arrangement-type pair summaries.


### Arrangement endpoint assurance-state pair distribution

Display the joint administrative assurance state of each selected arrangement's root and terminal endpoints. Each endpoint state combines recorded verification status and administrative currency status. Each selected arrangement contributes once. Label unresolved endpoint values explicitly, and keep this focused assurance view distinct from the separate verification-status and currency-status pair distributions and the broader operational-state pair summary. This is administrative recordkeeping, not live provider availability or dispatch readiness.


### Arrangement-weighted component size pair summary

Display the joint number of arrangements and supersession links in the connected component associated with each selected arrangement. Each selected arrangement contributes once. Use stable arrangement-count and supersession-count pair labels so component size and link density remain visible together, separately from the two marginal size distributions.

### Arrangement-weighted component topology signature summary

Display a joint structural signature for the connected component associated with each selected arrangement. Each selected arrangement contributes once. Use stable arrangement-count, supersession-count, root-count and terminal-count labels so component size, link count and endpoint shape remain visible together rather than as disconnected marginal distributions.


### Component arrangement-type assurance profiles

Display each represented component's internal assurance composition broken down by arrangement type. Each profile state combines the stored arrangement type, verification status and administrative currency status, with unresolved values explicit. Show a distinct-component distribution and an arrangement-weighted distribution. Filtered summaries must describe only the selected arrangements within each component.

### Component assurance gap count-pair distributions

Show the joint assured and unassured arrangement counts for each represented component. Count an arrangement as assured only when it is verified and administratively current. Provide a distinct-component distribution and an arrangement-weighted distribution, using stable `assured=<count>|unassured=<count>` labels. Filtered summaries must calculate both values from the arrangements remaining in scope, so managers can see the absolute number of assurance gaps as well as the percentage bands.

### Component arrangement assurance coverage bands

Alongside the complete/partial/none classification, expose the exact percentage of arrangements within each component that are both verified and administratively current. Provide ordered coverage bands (100%, 75-99%, 50-74%, 1-49%, 0%) for distinct components and arrangement-weighted summaries. Retain the exact assured count and percentage in component details. Filtered summaries must calculate the percentage from only the arrangements remaining in scope.

### Component arrangement assurance coverage

Provide a concise management summary of assurance coverage across each represented supersession component. An arrangement counts as assured only when its verification status is verified and its administrative currency status is current. Classify a component as complete when all selected arrangements are assured, partial when at least one but not all are assured, and none when no selected arrangement is assured. Show both distinct-component and arrangement-weighted distributions. Filtered views must clearly reflect only the arrangements selected by the active filters. Keep the detailed arrangement assurance profile available for investigation of the underlying states.

### Component arrangement assurance profiles

Display each represented supersession component's internal assurance composition, not only its root and terminal states. Combine each selected arrangement's verification status and administrative currency status into an assurance state, then show the count of arrangements in each state and the total selected arrangement count. Provide a distinct-component distribution and an arrangement-weighted distribution. When register filters are active, label the profile as describing the selected arrangements in each component; the unfiltered summary represents the complete component. Show unresolved values explicitly.

### Component endpoint assurance-state pair summaries

Display the joint administrative assurance state of connected components' root and terminal endpoints in two separate distributions: count each distinct component once, and count each selected arrangement once using its component's endpoint states. Each endpoint state combines recorded verification status and administrative currency status. Label missing or ambiguous values explicitly as unresolved so assurance combinations remain visible without conflating component frequency with arrangement-weighted exposure.


---

# Implementation Addendum — Hazard Reporting API (30 December 2026)

The first hazard-reporting API slice provides a company-scoped register with filters for status, severity, category, machinery asset, reporter, assignee, report-date range and text search. A new report records the reporter, time, category, severity, factual description and any immediate protective action. Optional operational links are validated within the same company. The report begins in the reported state and creation is auditable.

Immediate-action text does not replace a formal stop-work record. Attachment upload, offline capture, assignment history, lifecycle transitions, notifications and role-specific field reporting remain future interface/API work. The register should present unresolved critical and high hazards prominently and retain the distinction between a reported concern and a verified resolution.


## 8. Hazard status lifecycle

The hazard detail view must present the current status and chronological status history. Authorised users may advance a hazard only through permitted transitions and must provide factual notes for each change. Resolution requires separate resolution notes, and closure is available only after resolution. The interface must make the distinction between acknowledgement, immediate protective action, assessment, corrective action, monitoring, resolution and final closure unmistakable. Closed records remain readable and cannot be silently reopened or edited through ordinary status controls.


## Hazard lifecycle controls

The hazard detail view must provide explicit lifecycle actions appropriate to the current status. Show the current status, chronological audit history, actor, event time and transition notes. Do not offer arbitrary status editing. Require an active assignee before marking corrective action as assigned. Require meaningful resolution notes before resolving a hazard, and allow a resolved hazard to return to assessment when follow-up evidence identifies a continuing risk. A closed hazard is terminal and remains visible in history. Acknowledgement must be visually distinct from resolution.


### Hazard status history

On the hazard detail view, show a chronological, paginated status history with the prior and new status, operational event time, recorded time, acting user, factual notes and assignment context. When a resolved hazard is returned to assessment, retain the earlier resolution evidence visibly in that historical entry while the current record reflects that it is no longer resolved. History is read-only and follows the user's company-scoped safety read permission.


### Hazard assignment history

The hazard detail view must show the current responsible employee and a chronological, read-only assignment history. Authorised managers can assign, transfer or remove responsibility on an active hazard, recording the event time and a factual reason. Show both the previous and new assignee for each event, including an initial assignment made when the hazard is reported. Do not permit reassignment after resolution or closure, and do not allow an action-assigned hazard to be left without an active owner. Provide bounded pagination for long histories.


### Hazard assignment history

The hazard detail view must show the current responsible employee and a chronological, read-only assignment history. Authorised managers can assign, transfer or remove responsibility on an active hazard, recording the event time and a factual reason. Show both the previous and new assignee for each event, including an initial assignment made when the hazard is reported. Do not permit reassignment after resolution or closure, and do not allow an action-assigned hazard to be left without an active owner. Provide bounded pagination for long histories.



### Hazard risk assessment history

The hazard detail view should show a chronological risk assessment history with the assessor, assessment time, inherent likelihood and consequence, controls considered, residual likelihood and consequence, factual notes and review due date. Display likelihood and consequence separately and do not invent a company risk-matrix classification where thresholds have not been configured. Assessments are append-only; a reassessment creates a new snapshot rather than overwriting the previous one. Closed hazards cannot receive new assessments.
