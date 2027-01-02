# DM-008 — Health, Safety and Incident Management Data Model

**Project:** Camp Operations Manager  
**Document ID:** DM-008  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Document type:** Logical data model  
**Related documents:** DM-001, DM-002, DM-003, DM-004, DM-019, DM-020, ARC-001, SEC-001 and SYNC-001

---

## 1. Purpose

This document defines the logical data model for workplace health, safety, hazard reporting, incidents, injuries, corrective actions and emergency response within Camp Operations Manager.

The purpose is to provide a practical system that helps the company identify hazards, prevent injuries, respond to incidents and retain reliable operational safety records.

The system must support diverse operational environments, including camps, machinery operations, projects, transport and facilities.

It must make reporting straightforward for employees and supervisors while giving both General Managers visibility of important safety matters.

This document also defines the boundary between operational safety information and confidential clinical medical records.

---

## 2. Core Design Principles

### 2.1 Safety before administration

The system must never delay an immediate safety action because a form has not been completed.

Anyone identifying an immediate danger must be able to raise the concern and take appropriate action to protect people.

Reporting can be completed afterwards.

### 2.2 Stop-work authority

Employees must be able to stop or avoid unsafe work in good faith.

A Team Clerk has authority to stop unsafe work immediately and report the situation.

A Team Leader must also be able to intervene when work presents an immediate danger.

Machinery operators must stop operating equipment when they identify a serious safety concern.

The system must record these actions without treating a legitimate safety intervention as misconduct.

### 2.3 Simple reporting

Safety reports must support:

- Short written descriptions.
- Voice recordings.
- Photographs.
- Video where useful.
- Simple hazard categories.
- Relevant project, machine or location references.

A worker must not need to write a lengthy formal report to raise an important concern.

### 2.4 Management visibility

Both General Managers must have visibility of serious hazards, injuries, incidents, unresolved risks and corrective actions across the company.

Important safety concerns must not disappear into ordinary daily reports.

### 2.5 Separation of operational and medical information

Operational safety records must contain only the information needed to manage workplace risks and incidents.

Confidential clinical information must be stored separately with much stricter access controls.

A safety report must not become an unrestricted medical record.

### 2.6 No automatic blame

The purpose of incident reporting is to establish facts, identify risks and prevent recurrence.

The system must not automatically assign fault or disciplinary responsibility because someone reported an incident.

### 2.7 Practical field operation

Safety reporting must work on handheld devices and computers, including when connectivity is unavailable.

Important reports must synchronise reliably and remain traceable.

---

## 3. Safety Organisation and Responsibilities

### 3.1 General Managers

The General Managers retain overall company responsibility for safety management.

They must be able to:

- Review safety reports.
- Assess significant hazards.
- Assign corrective actions.
- Suspend unsafe activities.
- Review serious incidents.
- Authorise operational restrictions.
- Review unresolved risks.
- Approve the resumption of restricted activities where appropriate.

Both General Managers must have company-wide safety visibility.

### 3.2 Team Leaders

Team Leaders are responsible for technical and operational safety within their work activities.

They may:

- Identify hazards.
- Report unsafe conditions.
- Stop unsafe work.
- Recommend corrective measures.
- Review site conditions.
- Support incident investigations.
- Verify that assigned corrective actions have been completed.

They must not be required to make clinical medical decisions.

### 3.3 Team Clerks

Team Clerks have immediate authority to stop unsafe work.

They must be able to:

- Report hazards.
- Stop work where necessary.
- Remove workers from an immediate danger.
- Notify management.
- Record the affected project or team.
- Submit photographs and voice reports.
- Track management instructions relating to safety.

They must not need prior permission to take immediate protective action.

### 3.4 Machinery operators

Operators must be able to report:

- Machinery defects.
- Unsafe operating conditions.
- Ground or access hazards.
- Unsafe working practices.
- Near collisions or dangerous situations.
- Other concerns affecting safe operation.

An operator must stop operating machinery when continuing would create a serious or immediate danger.

Machinery defects must also connect to DM-004.

### 3.5 All employees

Every employee must be able to raise a safety concern.

The system must not require employees to hold a supervisory position before reporting a hazard.

Reporting must be available through the appropriate supervisor, Team Clerk or other authorised channel.

### 3.6 Medical personnel

Medical personnel must manage clinical information within their authorised medical responsibilities.

They may provide appropriate work-related fitness or restriction information to management without exposing confidential clinical details unnecessarily.

Medical personnel must not be treated as ordinary administrative users with unrestricted access to company records.

---

## 4. Hazard Identification and Reporting

### 4.1 Hazard record

A hazard record identifies a condition, activity or situation that could cause injury, illness, equipment damage or other harm.

Each hazard should have a permanent internal ID.

The record should support:

- Hazard ID.
- Date and time identified.
- Reporting person.
- Camp and physical location.
- Project, team or department.
- Related machinery or equipment.
- Hazard category.
- Description.
- Photographs, video or voice recording.
- Immediate action taken.
- People or activities affected.
- Current status.
- Person responsible for follow-up.

### 4.2 Hazard categories

Initial categories should include:

- Machinery and equipment.
- Vehicle and transport.
- Roads, tracks and access.
- Unstable ground and slopes.
- Falling trees and timber.
- Construction and structures.
- Electrical systems.
- Fire and fuel.
- Water and flooding.
- Weather conditions.
- Workplace and camp facilities.
- Food and hygiene.
- Personal protective equipment.
- Unsafe work practices.
- Other hazards.

Categories must remain configurable.

### 4.3 Hazard severity

The system should support a practical severity assessment.

Suggested levels:

- **Critical:** Immediate danger requiring urgent protective action.
- **High:** Serious potential harm requiring prompt management attention.
- **Moderate:** Significant hazard requiring corrective action.
- **Low:** Minor hazard requiring appropriate follow-up.

The system may suggest a classification, but must not pretend that an automated assessment replaces human judgement.

### 4.4 Immediate protective action

The reporting workflow must allow the person raising a hazard to record immediate action.

Examples include:

- Stopping work.
- Removing people from the affected area.
- Stopping machinery.
- Isolating equipment.
- Restricting access.
- Moving people to a safer location.
- Notifying management.

Immediate action must be recorded even if the full investigation is completed later.

### 4.5 Hazard status

The hazard lifecycle is controlled through explicit transitions rather than direct status editing. Each accepted transition records an attributable audit event with the prior and new status, event timestamp and explanatory notes. The lifecycle is: reported, acknowledged, immediate action, under assessment, corrective action assigned, monitoring, resolved and closed.

A hazard cannot be closed directly from an active state. Corrective action assignment requires an active in-company assignee. Resolution requires explanatory evidence and a recorded resolution timestamp. A resolved hazard may be reopened for further assessment when later evidence shows that the risk remains; reopening clears the current resolution fields but does not erase the earlier transition audit record. Closed hazards are terminal. Acknowledgement alone is never resolution.



The system should support:

- Reported.
- Acknowledged.
- Immediate action taken.
- Under assessment.
- Corrective action assigned.
- Monitoring.
- Resolved.
- Closed.

A hazard must not be marked resolved merely because a report was acknowledged.

### 4.6 Unresolved hazards

Unresolved serious hazards must remain visible to management.

If a hazard affects a project or machinery operation, the relevant project or equipment records should display the associated restriction or warning.

Historical hazard records must remain available after closure.

---

## 5. Stop-Work and Operational Restrictions

### 5.1 Immediate stop-work action

The system must support immediate stop-work reporting.

A person authorised to stop unsafe work must be able to record:

- Who stopped the work.
- Date and time.
- Location.
- Affected activity.
- Reason.
- Immediate protective measures.
- People or machinery affected.
- Management notification.

The system must not require advance approval before recording a legitimate stop-work action.

### 5.2 Scope of a stop-work action

A stop-work action may affect:

- One worker.
- One machine.
- A work team.
- A particular work area.
- An entire project.
- A camp facility.
- A wider operational activity.

The system must record the actual scope rather than automatically suspending an entire project for every local hazard.

### 5.3 Operational restriction

A temporary restriction may remain in force after the immediate danger has been addressed.

Examples include:

- Machinery prohibited from operating.
- Access to a location restricted.
- Certain work methods prohibited.
- A worker temporarily removed from a particular task.
- A project activity suspended pending inspection.

Restrictions must identify their scope, reason, responsible authority and review requirements.

### 5.4 Restart and resumption

Work must not automatically resume merely because time has passed or a report has been closed.

The responsible person must verify that the relevant danger has been addressed.

Management approval is required where the restriction was imposed at management level or where the risk requires management authorisation.

The system must preserve:

- Original stop-work decision.
- Corrective actions.
- Verification.
- Restart decision.
- Authorising person.
- Date and time.

### 5.5 Good-faith protection

A worker or supervisor who stops unsafe work in good faith must not automatically receive a disciplinary warning or negative performance record.

The system must distinguish legitimate safety intervention from unrelated conduct or performance matters.

---

## 6. Safety Incidents and Injury Records

### 6.1 Incident record

An incident record documents an event that caused, or could have caused, harm or operational disruption.

Each incident must have a permanent internal ID.

The record should include:

- Incident ID.
- Date and time of occurrence.
- Date and time reported.
- Reporting person.
- Camp and location.
- Related project or work activity.
- People involved or affected.
- Machinery, vehicles or equipment involved.
- Incident category.
- Factual description.
- Immediate response.
- Witnesses, where known.
- Photographs, voice recordings and other evidence.
- Initial severity.
- Investigation status.
- Corrective actions.
- Closure information.

The system must distinguish the time an event occurred from the time it was reported or entered.

### 6.2 Incident categories

Initial categories should include:

- Workplace injury.
- Machinery-related incident.
- Vehicle or transport incident.
- Falling timber or tree incident.
- Construction incident.
- Fire.
- Electrical incident.
- Environmental or ground-related incident.
- Dangerous occurrence.
- Property or equipment damage.
- Other operational safety event.

Categories must be configurable.

### 6.3 Injury information

An operational injury record may contain the minimum information necessary to manage the workplace incident.

This may include:

- Employee identity.
- Incident date and location.
- General injury type.
- Body area affected, where necessary.
- Whether first aid was provided.
- Whether medical assistance was requested.
- Whether evacuation was required.
- Whether work was interrupted.
- Whether temporary work restrictions were issued.
- Follow-up status.

Detailed diagnosis, clinical notes, prescriptions and medical history must not be entered into ordinary incident records.

Those belong in the restricted clinical medical system.

### 6.4 Incident severity

Suggested incident severity levels:

- **Critical:** Fatality, life-threatening event or major emergency.
- **Serious:** Significant injury or event requiring urgent medical or management intervention.
- **Moderate:** Injury or incident requiring treatment, investigation or meaningful corrective action.
- **Minor:** Minor injury or event requiring limited intervention.
- **No injury / damage only:** Event involving risk or damage without a reported injury.

Severity may be revised as reliable information becomes available.

The system must retain the original assessment and subsequent changes.

### 6.5 First aid and medical escalation

The operational record should capture whether first aid was provided and whether further assistance was requested.

It should record:

- First-aid response date and time.
- Responsible responder, where known.
- Whether medical personnel were contacted.
- Whether transport or evacuation was arranged.
- Whether the person was transferred to another medical facility.
- Operational follow-up requirements.

Clinical treatment details remain restricted to authorised medical personnel.

### 6.6 Ordinary sickness

Ordinary employee sickness must not be treated as a workplace incident unless there is a genuine connection to a workplace event or hazard.

Attendance and approved sick leave remain part of the employee and attendance processes.

The safety system must not become a general record of employees' illnesses.

### 6.7 Near misses and dangerous occurrences

The system may record near misses and dangerous occurrences where reporting provides useful safety information.

However, reporting must remain practical.

The company must not be forced into a burdensome compulsory near-miss reporting process for every minor event.

Serious near misses and dangerous occurrences should be reported and retained.

### 6.8 Incident investigation

The system should support an investigation record linked to the original incident.

It should allow authorised personnel to document:

- What happened.
- Where and when it happened.
- People and equipment involved.
- Known contributing conditions.
- Witness accounts.
- Photographic or other evidence.
- Immediate response.
- Findings.
- Unresolved questions.
- Recommended corrective measures.

Investigations must distinguish confirmed facts, witness statements, preliminary observations and unverified assumptions.

Each investigation statement is retained as an immutable, individually classified record. The initial classifications are confirmed fact, witness statement, preliminary observation, unverified assumption and unresolved question. A statement's classification describes its evidential standing; it must not be interpreted as a finding of negligence or disciplinary responsibility. Statements retain their recorder, optional source-person label, observation time and incident timeline entry.

A review is a separately recorded assessment of an individual finding. Review outcomes may indicate corroboration, dispute, lack of substantiation, a need for follow-up or irrelevance. Reviews retain the reviewer, timestamp and explanatory notes as append-only history; a later review does not overwrite an earlier assessment. Review outcomes must not automatically determine negligence or disciplinary responsibility.

### 6.9 Incident closure

An incident may be closed when the required investigation and immediate follow-up have been completed or when management has formally accepted the remaining outstanding matters.

Closure must record:

- Responsible reviewer.
- Closure date.
- Findings summary.
- Corrective actions completed.
- Outstanding actions, if any.
- Management decision where required.

Closing an incident must not delete or close unrelated corrective actions that remain outstanding.

---

## 7. Corrective Actions and Follow-up

### 7.1 Corrective action record

Corrective actions must be recorded separately from the original hazard or incident.

This allows one incident to generate several actions and allows an action to address more than one related hazard where appropriate.

Each action should contain:

- Action ID.
- Linked hazard or incident.
- Description of required action.
- Responsible person.
- Responsible department or team.
- Priority.
- Target completion date, where applicable.
- Current status.
- Evidence of completion.
- Verification requirements.
- Completion and verification dates.

### 7.2 Action priorities

Suggested priorities:

- Urgent.
- High.
- Normal.

Urgent actions must be brought to management attention immediately.

The system must not allow a serious unresolved safety matter to become invisible simply because an action has been assigned.

### 7.3 Action status

Suggested statuses:

- Assigned.
- Acknowledged.
- In progress.
- Blocked.
- Awaiting verification.
- Completed.
- Reopened.
- Cancelled by authorised management decision.

A blocked action must include an explanation.

### 7.4 Verification

Where an action addresses a significant hazard, completion must be verified by an appropriately authorised person.

The person completing the physical work should not automatically be treated as the independent verifier.

Verification requirements depend on the nature and severity of the hazard.

### 7.5 Overdue actions

The safety dashboard separately counts overdue open or in-progress corrective actions attached to unresolved high- or critical-severity incidents. This is a risk-based dashboard indicator derived from the parent incident severity; it does not create or imply a separate action-priority classification.


Overdue high-priority and urgent safety actions must appear on management dashboards.

The system should retain the original target date when an authorised person changes a deadline.

Deadline changes must record the reason and the person making the change.

### 7.6 Reopening

A previously completed or closed safety matter may be reopened if:

- The hazard returns.
- The corrective measure proves ineffective.
- New evidence changes the assessment.
- A related incident occurs.
- Verification identifies remaining problems.

The system must preserve the original history.

---

## 8. Emergency Response and Evacuation

### 8.1 Emergency record

The system must support recording and managing emergencies affecting employees, contractors, visitors, camps, projects or company facilities.

An emergency record should include:

- Emergency ID.
- Date and time.
- Location.
- Emergency type.
- People affected.
- Immediate danger.
- Actions taken.
- Emergency contacts notified.
- Responsible management contact.
- Evacuation or assistance arrangements.
- Current status.
- Supporting evidence.
- Resolution and follow-up.

Emergency categories should include:

- Serious workplace injury.
- Medical emergency.
- Machinery or vehicle emergency.
- Fire.
- Flooding or severe weather.
- Dangerous ground or access conditions.
- Communications failure affecting emergency response.
- Other serious threats to people or operations.

### 8.2 Medical evacuation arrangements

The company has a 24-hour, seven-day helicopter evacuation contract.

The system must maintain a controlled emergency reference containing:

- Service provider identity.
- Contract and service details.
- Emergency contact numbers.
- Activation procedure.
- Information required when requesting evacuation.
- Contract coverage and limitations.
- Relevant operational contacts.
- Confirmed evacuation arrangements.
- Review and expiry dates.

The information must be accessible to authorised management and personnel responsible for emergency response.

The system should make emergency contact information available quickly, including when normal internet connectivity is unavailable.

### 8.3 Landing zones

Potential helicopter landing zones must be recorded with their location and operational details.

Each landing zone should contain:

- Location name.
- GPS coordinates, where available, with latitude and longitude recorded together and validated.
- Access information.
- Physical description.
- Known hazards or obstructions.
- Verification status and review due date.
- Verification date and the authenticated company member recording the verification.
- Suitability confirmation from the evacuation operator, including the confirming representative and a durable confirmation reference/evidence.

Potential landing zones are stored separately from emergency contacts. New records remain `unverified`, including when coordinates are present. A record can become `verified` only when an authenticated company member records verification evidence and the evacuation operator's suitability confirmation and reference. Coordinates alone never establish operational suitability.

The beach must not be represented as an approved helicopter landing zone until its suitability has been confirmed by the evacuation operator. No actual landing location or operator approval is pre-seeded.

A read-only verification-currency view distinguishes unverified, retired, review-required, review-due, missing-review-date and verified-within-recorded-review-date states. A missing review date is explicitly unspecified, not unlimited. The view records whether coordinates and operator suitability confirmation are present, but always reports live availability as unconfirmed. Even a verified record is not a live dispatch, weather, access or operational-readiness assessment.

### 8.4 Evacuation activation and cost classification

The system must record each evacuation request and actual activation.

Records should distinguish:

- Company-related emergency evacuation.
- Personal or non-company travel.
- Other authorised arrangements.

Where costs arise, they must be classified appropriately.

A personal trip must not automatically be charged to company emergency operations.

The financial treatment can later connect to the accounting system.

### 8.5 Fire response

The current camp fire-response capability is limited.

The system must document actual available arrangements rather than presenting the camps as having a complete firefighting capability.

The current identified fire assembly arrangement is the beach assembly point.

Its location, access and practical suitability should be recorded and verified.

The system must allow management to maintain emergency contact information, fire-response instructions and assembly arrangements.

### 8.6 Tsunami and evacuation planning

A complete tsunami response plan has not yet been established.

The system must not present an unapproved or incomplete plan as an operationally validated emergency procedure.

The known general direction is to move people towards higher ground inland or uphill when instructed or when circumstances require evacuation.

A formal tsunami plan, evacuation routes, assembly points and responsibilities must be developed and validated separately before being marked as approved.

### 8.7 Emergency instructions

Emergency instructions must be distinguishable from ordinary management instructions and routine messages.

They should support:

- Emergency type.
- Issuing authority.
- Affected camp or location.
- Immediate instructions.
- Intended recipients.
- Issue time.
- Delivery status.
- Acknowledgement where possible.
- Updates and cancellation.
- Record of actions taken.

An offline device must not be shown as having received an emergency instruction when it has not synchronised.

Each issued instruction records its emergency type, issuing authority, affected scope and location description, immediate instruction text, intended recipients, timezone-aware issue time and authenticated issuer. Scope descriptions identify the area affected without assuming that an unverified camp, route or assembly point is safe.

Updates, delivery outcomes, acknowledgements, actions taken and cancellation are recorded as separate chronological events. An update carries the complete revised instruction text so the prior wording remains recoverable; consuming applications treat the latest recorded revision as the current wording while retaining the original issue text and every prior revision. Delivery events identify the intended recipient or recipient group and record only an evidenced outcome: delivered, not delivered or unable to confirm. Acknowledgement events distinguish acknowledged, declined and unable to acknowledge. An attempted transmission or queued offline message is not recorded as delivered. Acknowledgement is recorded only when actually received or otherwise evidenced.

Cancellation is a terminal instruction state. A replacement instruction is issued as a new record, preserving the earlier instruction and its history. Event timestamps must include a timezone and cannot precede issue time or the latest recorded event. Event history is append-only, company-scoped, permission-controlled and audited.

The register records and tracks instructions; it does not itself transmit messages, guarantee connectivity, establish that every intended recipient received an instruction, or infer delivery from synchronisation. Where communication is unavailable, established radio and telephone arrangements remain essential.

---

## 9. Safety Restrictions and Authorisations

### 9.1 Central authorisation records

Machinery and operator competencies and authorisations are maintained centrally under DM-004.

DM-008 must reference those records rather than create a second independent operator-authorisation database.

This ensures that a restriction recorded through a safety incident is reflected in the relevant machinery and operator records.

### 9.2 Immediate suspension by Team Clerk

A Team Clerk may immediately suspend or remove an employee's operational authorisation when necessary to protect people.

The system must allow this action without waiting for prior management approval.

The record must identify:

- Employee.
- Affected authorisation or activity.
- Reason.
- Immediate risk.
- Person imposing the suspension.
- Date and time.
- Related incident or hazard.
- Management notification.

The suspension must take effect immediately in the operational system.

### 9.3 Management restoration authority

Only the General Managers may restore an authorisation suspended through this safety process.

Restoration must follow an appropriate review.

The record must preserve:

- Original suspension.
- Review findings.
- Any required corrective measures or training.
- Restoration decision.
- Authorising General Manager.
- Date and time.
- Any continuing limitations.

The system must never silently restore a suspended authorisation because a related incident has been closed.

### 9.4 Temporary work restrictions

Temporary restrictions may also apply to:

- Particular machinery.
- Certain work environments.
- Specific tasks.
- A project or work area.
- Particular operating conditions.

The system must distinguish a safety restriction from a permanent change to an employee's occupation, employment status or competency profile.

### 9.5 Work-related fitness information

Where medical personnel provide a work-related fitness assessment, management may receive only the information necessary to make safe operational decisions.

Examples include:

- Fit for normal duties.
- Fit with temporary restrictions.
- Not fit for specified duties.
- Review required before returning to a particular activity.

The system must not expose confidential diagnoses or clinical notes to Team Leaders, Team Clerks or other ordinary operational users.

---

## 10. Contractors and Visitors

### 10.1 Contractor safety records

Contractors performing work for the company must be included in relevant safety reporting.

The system should record:

- Contractor or organisation.
- Individual identity where known.
- Work activity.
- Project or camp.
- Relevant machinery or equipment.
- Safety induction or briefing status, where applicable.
- Hazards and incidents involving the contractor.
- Corrective actions and restrictions.

Contractors must not automatically be treated as company employees for attendance or payroll purposes.

### 10.2 Visitors

Where relevant, safety incidents involving visitors must be recorded.

The system should identify the visitor and their relationship to the company only to the extent necessary for safety management.

Sensitive personal information must not be collected without a legitimate operational reason.

### 10.3 Responsibility boundaries

Recording a contractor or visitor incident does not automatically establish legal liability or contractual responsibility.

The system must preserve the facts and allow management to review responsibility separately.

---

## 11. Confidential Clinical Medical Records and Privacy

### 11.1 Separate medical information domain

Clinical medical records must be maintained separately from ordinary operational safety records.

The medical information domain must have its own access controls, storage protections and audit requirements.

A safety incident may reference a medical record or treatment event where necessary, but must not expose the underlying clinical information.

### 11.2 Authorised medical personnel

Access to confidential clinical records is restricted to authorised medical personnel.

This includes the company's medical staff, whose services cover the company-wide operation and who are currently based at Camp 1.

The system must not assume that all management, administrative or supervisory users are entitled to read medical records.

A future resident doctor may be accommodated without changing the basic privacy architecture.

### 11.3 General Managers

The General Managers may access work-related fitness information and operational restrictions necessary to manage the workforce safely.

They must not receive unrestricted access to clinical notes, diagnoses, medical history or treatment records merely because they are company owners or administrators.

### 11.4 Supervisors and Team Clerks

Supervisors and Team Clerks may see operational restrictions relevant to their responsibilities.

Examples include:

- Employee temporarily restricted from operating machinery.
- Employee not authorised for a particular task.
- Temporary restriction requiring alternative work.
- Requirement to obtain management clearance before returning to an activity.

They must not see private clinical explanations behind those restrictions.

### 11.5 Accountants and technical support

Accountants must not have access to confidential clinical records.

Technical support personnel must not automatically gain medical access through their technical administration privileges.

System maintenance and database administration must be designed to avoid unnecessary exposure of clinical information.

### 11.6 Encryption and audit

Clinical records must be protected by encryption at rest and during transmission.

Access must be individually authenticated and recorded.

The audit record should include:

- User identity.
- Date and time.
- Record accessed.
- Type of access.
- Action performed.
- Reason where required by policy.

Access attempts, unauthorised access and changes to clinical records must be auditable.

### 11.7 Emergency access

A controlled emergency-access mechanism may be provided where necessary to protect life or prevent serious harm.

Emergency access must:

- Require a valid individual account.
- Record the reason.
- Record the person granting or exercising access.
- Be limited to the necessary information.
- Generate a prominent audit event.
- Be reviewed afterwards by authorised management.

Emergency access must not become a routine method of bypassing privacy restrictions.

### 11.8 Medical dashboard

Medical personnel require a private medical dashboard for their authorised clinical work.

It must be separate from ordinary management dashboards.

The General Managers may receive appropriate operational alerts, such as an employee being unavailable for a particular safety-critical duty, without receiving private clinical details.

### 11.9 Data minimisation and retention

Clinical information must only be collected and retained where there is a legitimate medical or legal reason.

Retention periods, employee access rights, disclosure rules and statutory obligations must be validated against applicable Solomon Islands law and professional requirements before implementation.

The system must support authorised retention, correction and archival procedures without allowing unauthorised deletion or alteration.

---

## 12. Safety Dashboards and Management Alerts

### 12.1 General Manager dashboard

Both General Managers must have a company-wide safety overview.

The dashboard should highlight:

- Critical active hazards.
- Serious incidents and injuries.
- Emergency events.
- Active stop-work restrictions.
- Suspended machinery or operator authorisations.

The dashboard derives this indicator from the central DM-018 employee operational authorisation records. It counts only currently effective suspended authorisations for required operator authorisations on active machinery types, grouped by authorisation definition. It must not create a duplicate authorisation register, expose individual employee details in the aggregate, or grant, suspend or restore an authorisation itself.
- Overdue urgent corrective actions.
- Unresolved high-risk matters.
  The summary separates unresolved high-severity incidents, active high-severity hazards and active high-severity operational restrictions. These are source-record counts, not a deduplicated count of unique underlying events.
- Emergency arrangements requiring review.
- Significant incidents awaiting investigation.

The dashboard must provide direct links to the underlying records.

### 12.2 Camp-level overview

Safety information must be filterable by:

- Camp.
- Project.
- Department.
- Work area.
- Machinery or equipment.
- Date range.
- Incident or hazard category.

Camp 1 and Camp 2 must remain part of one company-wide safety system.

A hazard affecting both camps must not be hidden simply because it was reported at one location.

### 12.3 Critical alerts

Critical incidents and immediate threats must generate prominent alerts for both General Managers.

Examples include:

- Fatality or life-threatening injury.
- Serious medical emergency.
- Major fire.
- Serious machinery incident.
- Emergency evacuation activation.
- Immediate danger affecting multiple people.
- Other critical threats to company personnel.

Alerts must remain visible until acknowledged and appropriately addressed.

Acknowledgement means that the alert has been seen; it does not mean the incident has been resolved.

### 12.4 Operational alerts

Relevant supervisors and Team Clerks may receive alerts concerning their assigned teams, projects or activities.

Examples include:

- Work-area restrictions.
- Machinery restrictions.
- Corrective actions assigned to their team.
- Safety inspections required.
- Changes to authorised work activities.

Users must not receive confidential medical details through ordinary operational notifications.

### 12.5 Historical reporting

The system should support safety reporting over time, including:

- Incidents by category.
- Hazards by location.
- Injury frequency and severity.
- Repeated hazard types.
- Corrective action completion.
- Repeated machinery-related incidents.
- Outstanding safety matters.
- Emergency response history.

Reports must distinguish actual recorded events from estimates or incomplete information.

The absence of a report must not be interpreted as proof that no incident occurred.

---

## 13. Data Relationships and Integration

### 13.1 Core relationships

The safety data model must connect to the existing company-wide data model.

Principal relationships include:

| Record | Relationship |
|---|---|
| Hazard | Camp, location, project, department, machinery, reporter |
| Incident | Hazard, employee, contractor, visitor, project, machinery |
| Injury record | Incident and affected employee |
| Investigation | Incident and supporting evidence |
| Corrective action | One or more hazards or incidents |
| Stop-work record | Hazard, incident, project, activity or machinery |
| Operational restriction | Employee, machinery, activity, project or location |
| Emergency record | Camp, location, incident, affected people and response |
| Evacuation record | Emergency, affected person, service provider and cost classification |
| Landing zone | Physical location and verification record |
| Safety inspection | Location, facility, machinery or activity |
| Contractor safety record | Contractor, project, camp and relevant incident |
| Clinical medical record | Separate restricted medical domain, with limited operational references |

### 13.2 Employee integration

Safety records must reference the central employee identity defined in DM-002.

Employee identity must not be duplicated in the safety module.

Where an employee leaves the company, historical safety records must remain intact.

### 13.3 Project integration

Safety hazards and incidents must reference the relevant project identity under DM-003 and, where applicable, the operational plan, stage, activity or task under DM-020. Where a hazard or incident affects workforce availability or an allocation, the relevant workforce planning records must be linked under DM-019.

A serious hazard may affect project status or require a work restriction.

The safety module must not independently change a project's management status without the appropriate authorised decision.

### 13.4 Machinery integration

Machinery-related hazards, incidents, inspections and restrictions must link to DM-004.

A safety restriction affecting a machine must be visible in its operational status.

The safety module must not create a conflicting machinery readiness record.

### 13.5 Facilities integration

Hazards involving buildings, water, electricity, sanitation, camp infrastructure and communications must link to the relevant facilities records when that module is implemented.

### 13.6 Inventory and purchasing integration

Safety-related equipment, protective equipment, emergency supplies and replacement parts may reference DM-005 and DM-006.

The safety module may identify required materials or equipment but must not independently authorise purchases outside established purchasing authority.

### 13.7 Communications integration

Serious safety matters may generate management instructions and operational notifications through the communications and reporting modules.

The original safety record remains the authoritative record of the event.

Messages must not replace formal hazard, incident or corrective-action records.

### 13.8 Financial integration

Where safety incidents create company costs, the system may reference relevant financial records in the future.

Examples include:

- Emergency evacuation.
- External medical transport.
- Equipment damage.
- Repairs.
- Replacement equipment.
- Contractor services.

Safety records must not become an accounting ledger.

Financial amounts and cost allocation remain part of the financial management architecture.

---

## 14. Data Integrity, Audit and Security

### 14.1 Permanent records

Hazards, incidents, investigations, stop-work decisions, restrictions and corrective actions must have permanent identifiers.

Closed records must remain available for historical review.

Ordinary users must not be able to delete safety records.

### 14.2 Change history

Important safety records must preserve a history of changes.

The audit history should include:

- Original value.
- Changed value.
- User responsible.
- Date and time.
- Reason for change where appropriate.

Changes to incident severity, investigation findings, restrictions, closure decisions and corrective-action deadlines must be traceable.

### 14.3 Evidence preservation

Original photographs, audio recordings, video and supporting documents should be retained as evidence.

The system should preserve:

- Original file.
- Uploader.
- Upload date and time.
- Capture date and time where available.
- Related record.
- Any subsequent annotation or translation.

Annotations must not overwrite original evidence.

### 14.4 Offline operation

Safety reporting must remain usable when internet connectivity or the central server is unavailable.

A field device must be able to create a local safety report and retain it for synchronisation.

The system must distinguish:

- Created locally.
- Awaiting synchronisation.
- Synchronised successfully.
- Synchronisation failed.
- Requires review.

A report must never appear centrally as received if it remains only on a disconnected device.

### 14.5 Conflict handling

Safety records must not be silently overwritten during synchronisation.

If two users update the same record while offline, the system must preserve both versions and provide a controlled reconciliation process.

Critical safety information, including stop-work actions and restrictions, must receive priority in synchronisation.

### 14.6 Access control

Access must be role-based and limited to legitimate operational responsibilities.

The system must distinguish:

- General Manager authority.
- Team Leader operational access.
- Team Clerk assigned-team access.
- Employee reporting access.
- Medical personnel clinical access.
- Administrative support access.
- Technical support access.

Medical confidentiality rules take precedence over ordinary management access.

### 14.7 Legal and regulatory compliance

The system must support recording external notifications, inspections, reports and other regulatory interactions where required.

Applicable Solomon Islands workplace safety, employment, medical privacy, reporting and record-retention obligations must be researched and validated before production implementation.

No unverified legal deadline or reporting obligation should be hardcoded into the system.

---

## 15. Development Sequence

The safety module should be introduced progressively.

### Phase 1 — Basic safety reporting

- Hazard reporting.
- Photographs and voice reports.
- Immediate protective actions.
- Stop-work records.
- Management alerts.
- Basic incident and injury reporting.

### Phase 2 — Investigation and corrective actions

- Incident investigation.
- Witness and evidence records.
- Corrective actions.
- Verification.
- Overdue action alerts.
- Safety dashboards.

### Phase 3 — Operational restrictions

- Employee and machinery restrictions.
- Team Clerk suspension authority.
- General Manager restoration controls.
- Integration with DM-002 and DM-004.
- Project and work-area restrictions.

### Phase 4 — Emergency management

- Emergency records.
- Helicopter evacuation contract reference.
- Emergency contact procedures.
- Landing-zone records and verification.
- Fire assembly arrangements.
- Emergency notifications.

### Phase 5 — Medical integration

- Separate restricted clinical records.
- Medical personnel dashboard.
- Work-related fitness and restriction information.
- Controlled emergency access.
- Encryption and access auditing.

This phase requires particular attention to privacy, professional obligations and legal validation.

---

## 16. Acceptance Criteria

The safety module will be considered ready for initial operational use when the following conditions are satisfied:

1. Any employee can raise a safety concern.
2. A Team Clerk can immediately stop unsafe work and record the action without waiting for approval.
3. Team Leaders can stop unsafe work.
4. Operators can report machinery hazards and stop unsafe operation.
5. Serious hazards and incidents reach both General Managers.
6. Incident records preserve facts, evidence and investigation history.
7. Corrective actions have clear ownership and follow-up.
8. Unresolved serious hazards remain visible.
9. Machinery and operator restrictions integrate with DM-004.
10. A Team Clerk can immediately suspend an operational authorisation.
11. Only a General Manager can restore an authorisation suspended through this process.
12. Emergency arrangements and evacuation contacts are available to authorised personnel.
13. Unverified helicopter landing zones are clearly identified.
14. Company emergency evacuations can be distinguished from personal trips.
15. Ordinary operational users cannot access confidential clinical records.
16. Medical personnel have appropriately restricted clinical access.
17. Offline safety reports synchronise without loss or silent overwriting.
18. Original photographs, recordings and evidence remain traceable.
19. Safety dashboards distinguish confirmed information from incomplete or unverified information.
20. Historical safety records remain available for authorised review.

---

## 17. Outstanding Decisions and Validation

The following matters remain open and must not be treated as approved operational policy:

- Confirm applicable Solomon Islands legal reporting and record-retention obligations.
- Verify helicopter evacuation contract details and activation procedure.
- Confirm approved helicopter landing zones with the service provider.
- Develop and validate a formal tsunami response plan.
- Review fire-response capability and assembly arrangements.
- Confirm the detailed clinical recordkeeping and professional access requirements.
- Establish appropriate safety inspection schedules and responsibilities.
- Confirm whether additional emergency equipment or training is required.

These items should be reviewed with the appropriate management, medical and external specialists before production deployment.

---

## 18. Document Status

**Document ID:** DM-008  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Scope:** Health, safety, hazards, incidents, injuries, corrective actions, operational restrictions and emergency response.

This document establishes the initial logical data model for the Camp Operations Manager safety module.

Future revisions must preserve the separation between operational safety information and confidential clinical medical records.



---

# Implementation Addendum — Hazard, Stop-Work and Operational Restriction Foundation (30 November 2026)

**Status:** Initial DM-008 operational safety foundation implemented and migrated. This is not a complete health-and-safety application.

## Implemented database structures

- `safety_hazards`: permanent company hazard record with unique hazard code, report time/person, optional machine/project/location links, configurable category value, severity, lifecycle status, description, immediate action, follow-up owner and resolution evidence.
- `safety_stop_work_actions`: immediate stop-work decision, actor, time, scope, reason, protective measures, optional originating hazard, status and controlled resumption evidence. Management approval can be required for restart.
- `safety_stop_work_targets`: typed target links for employee, machine, project, location or department. Each row must contain exactly one target of the declared type.
- `safety_operational_restrictions`: durable operational restriction with optional hazard/stop-work source, restriction type, severity, reason, scope code, controls, imposed/review/expiry times, imposing employee, optional management approval and formal clearance evidence.
- `safety_restriction_targets`: typed target links for employee, machine, project, location or department, with one target identity per row.

## Integrity and machinery interlocks

- All entity relationships use company-safe composite foreign keys.
- Hazard categories are not hard-coded to a fixed database enum. The future API must validate company-configured values and maintain their reference-data lifecycle.
- Stop-work resumption requires a named employee, timestamp and written explanation. Where management approval is required, a company membership actor and approval timestamp are mandatory.
- Restriction clearance requires a named General Manager/company member, timestamp and written clearance. Where management approval is required, approval evidence is also mandatory.
- Target association rows require exactly one typed target; partial unique indexes prevent duplicate targets of the same type.
- A machine-target restriction automatically writes a `restricted` event to `machinery_operational_status_events`, linked to the safety restriction.
- Database triggers prevent a machine with an active/review-pending restriction from being assigned to a project, assigned to an operator, marked available/assigned, or returned to service by a repair record.
- Employee-target restrictions can optionally be scoped to a machinery type code. An unrestricted employee target blocks machinery operator assignment.
- Clearing a restriction does not automatically declare the machine ready. A later, separately authorised readiness event must be recorded after the appropriate checks.

## Deliberate boundaries

1. No safety API, UI or permission catalogue has been exposed yet. Team Clerk/Team Leader/General Manager authority must be enforced by the future service, not inferred from a user-supplied employee ID.
2. No automatic hazard ID/code allocator, notification delivery, escalation or GM dashboard feed is implemented.
3. The target tables support employee, machine, project, location and department scopes. Team, activity and facility-specific target relationships need further design as those modules are implemented.
4. Incident/injury records, investigations, corrective actions, emergency response/evacuation, contractor/visitor safety and the separate clinical medical domain remain outstanding.
5. The database does not automatically expire restrictions or resume work. Expiry review, clearance and readiness decisions require explicit workflows.
6. Employee authorisation suspension/restoration must integrate with the existing DM-018 authorisation history; this slice does not create a duplicate authorisation catalogue.
7. The restriction interlocks cover machine project/operator assignment, operational status and repair return-to-service. Other operational pathways must be reviewed before the system is treated as a complete safety control system.

## Implementation references

- Models: `SafetyHazard`, `SafetyStopWorkAction`, `SafetyStopWorkTarget`, `SafetyOperationalRestriction`, `SafetyRestrictionTarget` in `app/models/safety.py`.
- Migrations: `b2769a668879_add_safety_hazards_stop_work_and_.py`, `cbed6e001115_make_safety_hazard_categories_.py`.
- Test: `test_safety_hazard_stop_work_restriction_and_machine_status_integrity`.


## 12. Initial backend implementation — incident register foundation

The first backend persistence slice is implemented on feature branch `feat/safety-incident-record-foundation`.

- `safety_incidents` stores company-scoped factual incident records, occurrence and reporting timestamps, reporter and optional assignee, optional machinery/project/location links, category, severity, workflow status, factual description, immediate response and resolution evidence.
- `safety_incident_events` stores the incident handling timeline with company-scoped incident and recorder references.
- Database constraints enforce company ownership of linked employees, machinery, projects, locations and memberships; valid severity/status values; non-empty factual fields; and resolution evidence before resolved/closed states.
- Incident events are protected by a database trigger against update and deletion.
- Clinical diagnoses, treatment notes and other confidential medical records are explicitly outside this operational register.

Migration: `7c2e9a4b6d10`.

Focused local validation: `APP_ENV=development ./scripts/run_tests.sh tests/test_safety_incidents.py -q` — **1 passed in 9.05s**. Database safety check passed for `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.

This is the persistence foundation only. API endpoints, permission enforcement and operational workflow transitions remain subsequent feature work.


## 13. Initial safety incident API

The initial incident register API is company-scoped beneath `/api/v1/companies/{company_id}/safety/incidents`.

- `GET /` lists incidents with optional status, severity and machinery-asset filters, plus bounded pagination.
- `POST /` creates a factual incident report and its initial `reported` timeline event in one database transaction.
- `GET /{incident_id}` retrieves one incident within the requested company.
- `GET /{incident_id}/events` retrieves the ordered incident timeline.
- Access is controlled by separate `safety.incidents.read` and `safety.incidents.manage` company permissions.
- Employee, machinery, project and project-location references are checked against the same company before creation. Cross-company references are not accepted.
- Initial reporting creates status `reported`; later acknowledgement, investigation, assignment, resolution and closure transitions are separate workflow features.
- All timestamps supplied on creation must include a timezone, and the report timestamp cannot precede the occurrence timestamp.
- API creation and its initial timeline event are committed atomically and an audit event is recorded.

The API exposes operational facts only. It does not accept or return clinical diagnosis or treatment information.


## 14. Safety incident lifecycle transitions

The incident lifecycle API adds `POST /{incident_id}/transitions`, requiring `safety.incidents.manage`.

Allowed progression is explicitly constrained:

- `reported → acknowledged → under_investigation`
- `under_investigation → action_assigned` or `monitoring`
- `action_assigned → under_investigation` or `monitoring`
- `monitoring → under_investigation` or `resolved`
- `resolved → closed`
- `closed` is terminal.

Each accepted transition locks the incident row, changes status, appends an immutable timeline event and records an audit event in the same transaction. Invalid or out-of-order transitions return conflict without changing the record. Event timestamps must be timezone-aware and cannot precede the original report. Resolution requires explicit resolution notes and records the resolution timestamp; closure is only possible after resolution.


## 25 December 2026 — Safety incident assignment history

- Added a company-scoped assignment endpoint for assigning, transferring or clearing the responsible employee on an open safety incident.
- Every change records previous and new employee identifiers in the append-only timeline, with company-matched employee foreign keys, event timestamp, details and recording user.
- Assignment changes are serialized with a row lock, audited, and rejected for resolved/closed incidents, duplicate assignments, foreign-company employees or timestamps before the report.
- Assignment does not silently alter incident lifecycle status; lifecycle transitions remain a separate explicit operation.



## 26. Safety incident corrective action register

Corrective actions are company-scoped work items linked to an incident. Each item records a factual description, responsible employee, due timestamp and controlled status (open, in progress, completed or cancelled). The API supports creation, ordered listing and guarded status transitions. Completion requires timestamped completion notes; completed and cancelled actions are terminal. Cross-company assignees are rejected, and new actions cannot be added after incident resolution or closure.

Every action creation and status transition appends an immutable incident timeline event and an audit record in the same transaction. Action events cannot predate the latest incident timeline event. This operational register records corrective work and verification facts only, not clinical diagnosis or treatment.


### Investigation finding supersession history

A recorded finding is never edited or deleted to correct a mistake. A later finding may explicitly supersede one earlier finding, with a required reason, timestamp and responsible company member. Both original and replacement findings remain immutable and visible. A finding may be superseded only once, and a replacement finding can be linked as the replacement only once. Supersession is permitted only while the incident investigation remains active, is checked against incident chronology, and is recorded in the incident event timeline and audit log. Supersession does not itself determine fault, negligence or disciplinary responsibility.


### Formal investigation conclusions

A formal conclusion is a single immutable record per incident, captured separately from lifecycle resolution or closure. Its classification is substantiated, partially substantiated, not substantiated or inconclusive. The record requires a factual summary, the basis for the conclusion and explicit limitations or evidence gaps. It is company-scoped, attributed to the recording member, timestamped against the incident timeline and protected against update/delete. Recording a conclusion does not itself close or resolve the incident and does not determine negligence, misconduct or disciplinary responsibility.


### Corrective action effectiveness verification

A completed corrective action may receive one or more separate, append-only effectiveness assessments. Each verification records an outcome (effective, ineffective or requires follow-up), explanatory notes, timestamp, verifying employee and recording company member. Verification is permitted only after the action has been completed, must be later than the completion timestamp and later than the latest incident timeline event, and must be performed by an active employee other than the action's assigned employee. Verification does not rewrite the completion record or automatically resolve the incident. Every verification is recorded in the incident timeline and audit log. Company, incident and action linkage is enforced by composite foreign keys; database triggers prevent verification history from being updated or deleted.


### Corrective action assignment history

Open and in-progress corrective actions may be reassigned or have their assignment cleared. Each change records the previous and new employee, timestamp, reason/details and recording company member in an append-only history. New assignees must be active employees in the same company. Completed and cancelled actions cannot be reassigned. The current assignee on the action record is updated atomically with the history row, incident timeline event and audit event. Company, incident, action, employee and recording-member scope is enforced by composite foreign keys; history rows cannot be updated or deleted.


### Corrective action due-date revision history

Open and in-progress corrective actions may receive a controlled due-date revision. Each revision preserves the previous and replacement due timestamps, the effective revision timestamp, a mandatory reason and the recording company member. The current action due date changes atomically with the append-only revision record, incident timeline event and audit event. Revisions are rejected when the due date is unchanged, the action is completed or cancelled, the incident is resolved or closed, or the revision timestamp precedes action creation or the latest incident timeline event. Composite foreign keys enforce company, incident, action and recording-member scope; database triggers prevent history updates and deletion.


### Overdue corrective action register

The company-wide overdue corrective action register is a read-only operational view across unresolved safety incidents. It includes only open or in-progress actions whose current due timestamp is earlier than the assessment timestamp. Resolved and closed incidents, completed actions and cancelled actions are excluded. The assessment timestamp may be supplied explicitly for reproducible reporting and must include a timezone; otherwise the server's current UTC time is used. Results are ordered by due timestamp and support bounded pagination. This endpoint calculates overdue status dynamically and does not create notifications, change action status or alter the incident record.


### Corrective action cancellation evidence

Cancelling an open or in-progress corrective action requires a specific, non-empty cancellation reason. The reason is stored on the terminal action record, returned by the API and included in the immutable incident timeline and audit record. Database constraints prevent a cancelled action from existing without a reason. Historical actions cancelled before this evidence requirement receive an explicit legacy marker during migration; the marker is not represented as a contemporaneously recorded explanation.


### Corrective action completion attribution

Completing a corrective action requires the identity of an active employee in the same company who performed the work. The completing employee is recorded separately from the assigned employee and from the company member who records the API event. The employee identity is returned with the action and included in the immutable incident timeline and audit record. Historical completed actions retain a null completing-employee value where the original actor was not captured; the new requirement applies to completion transitions recorded after this change. Composite foreign-key scope prevents attribution to an employee from another company.


### Corrective action progress updates

Open and in-progress corrective actions support a chronological progress log. Each update records a concise work summary, optional blockers and next steps, the reporting employee, timestamp and recording company member. Reporting employees must be active and belong to the incident's company. Updates are rejected for completed or cancelled actions and for resolved or closed incidents, and timestamps cannot precede action creation or the latest incident timeline event. Progress history is append-only at the database level and each entry is also recorded in the incident timeline and audit log. Progress reporting does not itself change the action status, due date or completion evidence.


### Corrective action resolution gate

An incident with one or more corrective actions can be resolved only after every action is completed and its latest independent effectiveness verification has the outcome `effective`. Missing verification, an `ineffective` result or `requires_follow_up` blocks resolution until a later effective assessment is recorded. Incidents without corrective actions retain the existing resolution workflow. Resolution timestamps must not precede the latest incident timeline event. This gate does not automatically close the incident.


### Formal investigation conclusion resolution gate

An incident cannot transition from monitoring to resolved until its immutable formal investigation conclusion has been recorded. The conclusion must be captured while the investigation remains active, preserving its classification, factual summary, evidential basis and limitations before resolution is declared. The gate complements corrective-action completion and effectiveness requirements; it does not infer fault or disciplinary responsibility. Incidents with no recorded conclusion remain open for investigation rather than becoming resolved without a documented outcome.


### Formal incident closure review

A resolved incident requires a separate formal closure review before it can be closed. The review records the responsible reviewer, review timestamp, findings summary, completed corrective-action summary, outstanding matters and, whenever any matter remains outstanding, an explicit management decision accepting and assigning that residual work. The reviewer must be an active employee of the incident's company. The review is retained in the append-only incident timeline and audit history; it does not complete, cancel or otherwise alter outstanding corrective actions. Closure must occur after the review in the incident chronology. The review endpoint is available only while the incident is resolved, and only one formal closure review may be recorded.


### Controlled reopening of closed incidents

A closed safety incident may be reopened only through an explicit transition back to investigation. Reopening requires a specific reason and a timestamp no earlier than the latest incident timeline event. The reopening is retained in the append-only timeline and audit log, including the reason and the company member who records it. A reopened incident must record a new formal investigation conclusion before it can be resolved again, and must pass the corrective-action completion and effectiveness gates again. Previous conclusions and closure reviews remain immutable history, but cannot authorize a later resolution or closure cycle: a new conclusion and a new formal closure review must be recorded after the latest reopening. Multiple conclusions and closure reviews are retained as history, and their read endpoints return the latest records. This preserves each investigation and closure decision rather than overwriting it.


### Safety incident register date filters

The company-scoped incident register supports inclusive lower and upper timestamp bounds for both occurrence time and report time. Each supplied bound must include a timezone, and each lower bound must not exceed its corresponding upper bound. Filters are applied to the stored occurrence and report timestamps without changing incident chronology, reconstructing local dates or modifying records. Existing company scope, status/severity/asset filters and bounded pagination remain in force.


### Safety incident register category and attribution filters

The company-scoped incident register supports exact category filtering and separate reporter and assigned-investigator employee filters. These filters may be combined with the existing severity, status, machinery asset and occurrence/report timestamp filters. All results remain restricted to the requested company and retain bounded pagination.

### Safety incident register text search

The company-scoped incident register supports an optional case-insensitive substring search across the incident code and factual description. Search input is trimmed and must contain at least two non-whitespace characters, with a maximum length of 100 characters. Search composes with all existing register filters and bounded pagination; it is read-only and cannot expose incidents belonging to another company.


### Safety incident register sorting

The company-scoped incident register supports allow-listed sorting by occurrence timestamp, report timestamp, severity, status, category or incident code, in ascending or descending order. The default remains newest occurrence first. Every sort uses the incident identifier as a stable ascending tie-breaker so pagination does not arbitrarily reorder records with equal primary sort values. Sorting composes with all register filters and bounded pagination; unsupported sort fields or directions are rejected.


### Safety incident register pagination metadata

The company-scoped incident register returns the total number of records matching the active filters in the `X-Total-Count` response header. The count is calculated before applying the requested page limit and offset, so clients can determine the total number of matching records even when a page is partially filled or empty. `X-Page-Limit` and `X-Page-Offset` echo the effective bounded page values. The existing JSON array response remains unchanged, and counts retain the same company scope, filters and search criteria as the returned page.

### Safety incident dashboard summary

The company-scoped safety dashboard summary reports total incidents, unresolved incidents, critical unresolved incidents and counts for each recognised workflow status. It also exposes concise operational groupings for new reports, acknowledged incidents, active investigation/action work, monitoring and resolved/closed matters. Counts are derived from current incident records, remain restricted to the requested company and exclude confidential medical information. The summary is read-only; it does not alter incident status or timeline history.


### Safety dashboard unresolved incident aging

The company-scoped safety dashboard groups unresolved incidents by elapsed time since they were reported: less than one day, one to less than seven days, seven to less than thirty days, and thirty days or more. Resolved and closed incidents are excluded. The dashboard also reports the age in whole days of the oldest unresolved report, or null when no unresolved incidents exist. Aging is calculated at request time in UTC from the report timestamp, is read-only, and remains company-scoped. This keeps older unresolved hazards visible without changing incident status or chronology.


### Safety dashboard corrective-action oversight

The company-scoped safety dashboard summarises corrective actions attached to incidents that remain unresolved. It reports the outstanding total, open and in-progress counts, overdue actions, actions due within the next seven days, and outstanding actions without an assignee. Only open and in-progress actions linked to unresolved incidents are included; completed and cancelled actions, and actions attached to resolved or closed incidents, are excluded. Due-date indicators are assessed against the UTC request time. The summary is read-only and does not change action status, assignment, due dates or incident history.


### Safety dashboard operational hazard controls

The company-scoped safety dashboard summary exposes active hazard totals, critical active hazard totals, active stop-work actions and active operational restrictions. Active hazards include reported, acknowledged, immediate-action, assessment, assigned-action and monitoring states. Stop-work actions and restrictions in active or review-pending states remain visible; resumed, cleared, expired and cancelled records are excluded. These are read-only company-scoped counts and do not replace the underlying registers or authorise operational resumption.

### Safety dashboard incident category trends

The company-scoped safety dashboard reports the number of recorded incident events by category over a rolling 30-day window, based on when the event occurred. The summary includes the window boundaries, total reported events and category counts ordered from highest to lowest frequency. Events outside the window, including future-dated occurrences, are excluded. These are counts of reports, not verified findings or conclusions, and must not be used alone to assess individual employee performance. The trend is read-only and excludes confidential medical information.

### Safety dashboard incident location trends

The company-scoped safety dashboard reports recorded incident events by linked project location over the same rolling 30-day occurrence window used for category trends. Counts are grouped by the company-scoped project location record and ordered by frequency. Incidents without a linked project location are retained in a clearly labelled "Location not recorded" group rather than silently omitted. The summary is read-only, includes the reporting window and does not expose confidential medical information.


### Emergency contact reference register

Company-scoped emergency contact records store contact type, person/service name, organisation, role, primary and alternate telephone numbers, email, activation instructions, coverage/limitations, notes and a review due date. Supported contact types include camp management, medical, emergency services, evacuation operators and transport.

Every record defaults to **unverified**. Verification is a separate controlled action and must capture a timezone-aware verification timestamp, the authenticated company member who performed the check, and non-empty verification evidence. A verified record cannot exist without this evidence. Records may remain unverified while external details are being confirmed; the register must not imply that a provider, telephone number, contract, coverage or activation arrangement is current merely because a placeholder record exists. Review dates support periodic reconfirmation. No operational contact records are pre-seeded.

The register is company-scoped and must be available to authorised users for emergency reference. Personal/non-company travel arrangements must not be represented as company emergency coverage. Helicopter landing-zone suitability remains a separate operator-verification matter and is not established by an emergency contact record.



### Emergency evacuation arrangement register

Company-scoped evacuation arrangement records distinguish medical evacuation, helicopter, ground transport, marine transport and other emergency transport services. Records capture provider identity, service/contract reference, primary and alternate emergency numbers, operational contact, activation instructions, coverage and limitations, company coverage details, validity date, review date and notes. A record is not evidence that a contract or service exists or is available.

New arrangements default to **unverified**. Verification requires a timezone-aware timestamp, authenticated company-member verifier, non-empty evidence, provider identity, service/contract reference, named provider representative, durable provider confirmation reference and explicit activation instructions. Database constraints enforce the required verification evidence. Validity and review dates are kept separate: a verified historical record is not automatically proof of current availability after its validity date or review date has passed. Consumers must visibly treat expired or review-due records as requiring reconfirmation. Company emergency coverage must be recorded explicitly and must not be inferred from a provider's existence or a personal travel arrangement.

No actual helicopter provider, 24-hour contract, emergency number, coverage commitment or activation procedure is pre-seeded or asserted. The outstanding claimed 24-hour helicopter evacuation contract remains unconfirmed until documentary and provider confirmation is recorded.


### Emergency response procedure register

Company-scoped emergency response procedures are versioned records with procedure type, name, version number, scope/location, full procedure content, effective date and review due date. Supported types include fire, tsunami, medical emergency, evacuation, communications failure, severe weather, security and other. New records are explicitly **draft** and are not operational instructions merely because they have been recorded.

Approval is a separate controlled action and requires an authenticated company member, timezone-aware approval timestamp, non-empty approval evidence and a durable approval reference. The database prevents an approved record without the complete approval evidence set. Each version is a separate record; a revised procedure must be created as a new version so the prior wording and approval history remain available. Review dates do not automatically renew approval, and review-due procedures require reconfirmation before being treated as current.

This register does not invent or approve any fire, tsunami, evacuation route, assembly point, response capability or emergency responsibility. In particular, incomplete fire and tsunami arrangements remain draft until the actual procedure, routes, resources, responsibilities and validation evidence have been established and formally approved. Draft content must be visibly distinguished from approved instructions by consuming applications.


### Emergency evacuation activation and cost classification

Each evacuation request, activation, cancellation, refusal, non-activation or completion may be recorded as an append-only incident timeline event. Every entry explicitly distinguishes company emergency evacuation, personal/non-company travel and other authorised arrangements. It records the event status and timezone-aware event timestamp, provider or arrangement where known, service reference, activation confirmation reference, cost treatment, optional cost reference and factual details.

A request is not an activation. A record marked activated or completed requires the actual provider/arrangement and a durable confirmation reference. Cost treatment must agree with the travel classification; personal/non-company travel cannot be classified as a company emergency cost. Company emergency costs may remain pending classification until supported by evidence. This log does not assert that a contract, provider, aircraft, landing zone, route or service is available or suitable. It records only the arrangement and confirmation actually evidenced. The API is company-scoped, permission-controlled, audited and append-only; event timestamps cannot precede the incident or latest timeline event.

### Incident emergency action and response history

An incident may record each factual emergency action taken as a separate append-only timeline event. Records capture the action category and description, timezone-aware action timestamp, concise people-affected summary, explicit people-accountability state, responsible management contact where recorded, evacuation/assistance/transport arrangements actually undertaken, evidence reference and follow-up. People-accountability states distinguish not assessed, all accounted for, people unaccounted for and not applicable. A summary is required when people remain unaccounted for.

The action log is company-scoped and requires incident-management permission to record; readers with incident-read permission can retrieve it. Action timestamps cannot precede incident occurrence or the latest recorded incident timeline event. Records are factual evidence of what was reported as done, not approval of a procedure or proof that an external service accepted activation. Company emergency transport and assistance must be distinguished from personal/non-company travel. Do not infer provider availability, helicopter capability, landing-zone suitability, route safety, approvals or unrecorded responsibilities. Avoid clinical details and unnecessary personal data; record operational headcount/accountability summaries rather than medical information.

### Incident emergency-contact notification history

An incident may record each emergency contact notification as a separate append-only timeline event. Each notification records the contact name, organisation where known, a non-sensitive contact reference where available, communication method, outcome, timezone-aware notification timestamp and factual details. Outcomes distinguish successful contact from no answer, a message left, refusal or an unconfirmed result.

Notifications are company-scoped and require the incident-management permission to record; readers with incident-read permission can retrieve the notification history. The notification timestamp cannot precede the incident occurrence or the latest recorded incident timeline event. The record documents that an attempt or contact occurred; it does not imply that a provider accepted responsibility, that a service was activated, or that evacuation/medical assistance is available. Telephone numbers and confidential clinical details are not duplicated into this incident timeline.


### Emergency evacuation arrangement verification currency

The read-only arrangement status view evaluates each company's recorded verification status against the current date. It distinguishes unverified, retired and explicitly review-required records from verified records whose validity has expired or whose review date is due. A verified record that has not passed its recorded dates is labelled only as **verified against recorded dates**. The response includes the evaluation date and the original validity/review dates so offline consumers can show when the status was assessed.

This is a record-currency indicator, not a live availability check. It does not establish that a provider answers, accepts an activation, has capacity, has an aircraft or vehicle available, or can reach a location. Missing validity or review dates remain missing and must not be interpreted as unlimited coverage. The endpoint is company-scoped and read-only.


### Emergency response procedure approval and review currency

The read-only company-scoped procedure status view reports each version's explicit approval state and evaluates its recorded effective and review dates against the current date. Draft, unverified, retired and review-required records remain distinct. Approved versions are separately identified as not yet effective, review due, review overdue, missing a review date, missing an effective date, or approved within both recorded dates. A missing date is unknown and must not imply indefinite validity or operational readiness.

The status is a record-currency indicator only. It does not establish that a procedure has been field-tested, is suitable for current site conditions, has been communicated to workers, or is authorised by an external authority. Approval evidence and recorded dates remain visible so management can assess the underlying record. Revised procedures remain separately versioned; a status view does not automatically approve, renew or retire a version.


### Emergency response procedure review-required action

A currently approved emergency response procedure can be explicitly moved to `review_required` when changed site conditions, new information, an incident, or another documented concern makes reassessment necessary. The action requires a timezone-aware timestamp, reason, supporting evidence and durable reference, and records the authenticated actor in the audit trail. Only an approved version can enter this state; repeated requests and attempts against draft, retired or already review-required versions are rejected.

Marking a procedure review-required does not edit its content, silently approve a replacement, or establish that an alternative procedure exists. The existing approval remains part of the historical record, while the current status clearly warns that reassessment is required. Reapproval remains a separate evidence-backed approval action.


### Emergency response procedure retirement action

An approved or review-required procedure version can be explicitly retired through a controlled management action. Retirement requires a timezone-aware timestamp, reason, supporting evidence and durable reference, and records the authenticated actor and retirement evidence in the audit trail. Draft and other non-current states cannot be retired through this action, and repeated retirement is rejected.

Retirement changes the current status to `retired` while preserving the complete procedure content and prior approval evidence as historical records. It does not delete a version, create or approve a replacement, or imply that another procedure is available. A replacement must be separately versioned and approved before it can be treated as an authorised instruction.


### Emergency response procedure approval and reapproval history

Every approval action for an emergency response procedure version is retained in the company audit history, including the approval timestamp, authenticated approver, full approval evidence, durable approval reference, version number and effective/review dates. The approval-history read endpoint returns these approval events in recorded order and is company-scoped.

When a version marked `review_required` is reapproved, the new approval event also snapshots the complete preceding approval evidence before the current procedure record is updated. This prevents reapproval from silently replacing the only accessible copy of the earlier approval. The current procedure record continues to expose the latest approval, while the history preserves prior approval cycles. Initial approval and subsequent reapproval are explicitly distinguished.

The history records approval evidence only. It does not establish that a procedure is operationally suitable, field-tested, communicated, or supported by confirmed emergency services.

### Emergency response procedure lifecycle history

The procedure detail record exposes a read-only, company-scoped chronological lifecycle history assembled from its audit events. The history includes creation, initial approval and reapproval, transitions to review-required, and retirement, with event type, recorded timestamp, authenticated actor and event-specific evidence/details. It supplements the approval-only history and does not permit event editing or deletion. The timeline documents recorded management actions; it does not independently establish field suitability, worker communication, external approval or operational readiness.



### Approved emergency procedure content immutability

Once an emergency response procedure version has been approved, its company ownership, procedure type, name, version number, scope/location and procedure content are immutable at the database level. The same protection remains in force while the version is marked review-required or retired. Corrections and substantive changes require a separately created version rather than rewriting an approved historical instruction. Draft content can be corrected before approval. Controlled approval and reapproval may update approval evidence and effective/review dates without changing the approved procedure content. The database guard applies even to direct SQL updates, not only API requests.


### Emergency response procedure version supersession

A procedure version may be formally superseded only by a separately approved higher version in the same company, procedure type and named series. The supersession record captures the prior and replacement version IDs, timestamp, reason, evidence, durable reference and authenticated actor. The prior approved/review-required version is retired in the same transaction; the replacement remains separately approved and retains its own effective/review dates. A draft, unapproved, not-yet-effective, lower or unrelated version cannot supersede an existing procedure. Supersession history is visible from either linked version and is append-only at the database level. This records a controlled version replacement, not proof that the replacement has been communicated to or implemented by workers.


### Emergency landing-zone verification history

Each successful landing-zone verification appends an immutable company-scoped snapshot containing the verification timestamp, evidence, operator representative, operator confirmation reference, review due date and authenticated recording member. Renewing verification updates the landing zone's current-state fields and appends a new snapshot in the same transaction; earlier evidence and actor attribution are retained. The history endpoint returns snapshots chronologically and is read-only. Database constraints bind each event to a landing zone and actor in the same company, while a database trigger prevents event updates and deletion. The history documents what was recorded at each verification; it does not establish present landing suitability, access, weather conditions, dispatch readiness or live availability.


### Emergency landing-zone review-required action

A currently verified landing zone can be moved to `review_required` through an authenticated management action requiring a timezone-aware timestamp, reason, supporting evidence and durable reference. The action preserves the existing verification fields and immutable verification-history snapshots, and records the transition in the company audit log. Unverified, already review-required and retired records cannot use this transition. The status change withdraws the current verification claim; it does not establish whether the location is presently safe, accessible or available.


### Emergency landing-zone retirement action

A verified or review-required landing zone can be explicitly retired through an authenticated, company-scoped management action. Retirement requires a timezone-aware timestamp, reason, supporting evidence and durable reference, and records the authenticated actor and supplied evidence in the audit log. Unverified and already retired records cannot be retired through this action, and repeated retirement is rejected.

Retirement changes the current status to `retired` while preserving prior verification fields and immutable verification-history snapshots. The status projection no longer presents operator suitability confirmation as current and continues to report live availability as unconfirmed. Retirement does not delete historical evidence or establish that another landing zone is available.


### Emergency landing-zone lifecycle history

The read-only, company-scoped lifecycle-history endpoint combines immutable verification snapshots with audited creation, review-required and retirement events into one chronological timeline. Each entry identifies its event type, recorded timestamp, authenticated actor where available and event-specific details. Verification evidence and operator confirmation references remain available alongside the management-action reasons, evidence and durable references. The timeline is historical recordkeeping only; it does not establish present landing suitability, access, weather conditions, dispatch readiness or live availability.


## 27 December 2026 — Emergency landing-zone retirement terminal state

A retired landing-zone record cannot be returned to a verified state through the reverification workflow. Attempts to verify a retired record must be rejected without changing its status, current verification evidence or immutable verification history. A record marked `review_required` remains eligible for a new evidence-backed verification, which appends a new verification-history event. Retirement is terminal; reassessment of a location that has been retired requires a separate new landing-zone record rather than resurrection of the retired record.


### Database-enforced terminal landing-zone retirement

The database enforces retirement as a terminal verification state. Once a landing-zone record has status `retired`, no update may change that status back to `unverified`, `verified` or `review_required`, including direct SQL or alternate application paths. The guard protects the historical record independently of API checks; reconsideration requires a separate new landing-zone record. Existing retirement metadata, verification fields and immutable verification snapshots remain preserved.


### Database-enforced retired landing-zone record immutability

Once an emergency landing-zone record is retired, the complete parent record is immutable at the database level. No later update may change its name, coordinates, access information, physical description, hazards, notes, verification fields or timestamps. This applies to direct SQL and alternate application paths, not only the API. The prior verification snapshots and retirement audit evidence remain available as historical records. If a location is reconsidered, create a separate new landing-zone record; do not rewrite the retired record.


### Database-enforced retired landing-zone deletion protection

A retired emergency landing-zone record cannot be deleted at the database level. A BEFORE DELETE guard rejects deletion through direct SQL or alternate application paths, preserving the retired parent record alongside its immutable verification snapshots and lifecycle evidence. The record remains a permanent historical reference; any reconsideration requires a separate new landing-zone record.


### Emergency evacuation arrangement verification history

Each successful provider-backed verification appends an immutable, company-scoped snapshot containing the verification timestamp, verification evidence, provider name, service or contract reference, provider representative, provider confirmation reference, activation instructions, validity date, review due date and authenticated recorder. Reverification appends a new snapshot in the same transaction as the current arrangement update; it does not replace earlier provider-confirmation evidence. The read-only history endpoint returns snapshots in recorded verification order and is company-scoped. Database constraints bind each snapshot to its arrangement and recorder within the same company, while database triggers reject snapshot updates and deletion. Historical confirmation does not establish present provider availability, dispatch capacity or live service readiness.


### Emergency evacuation arrangement review-required transition

A currently verified evacuation arrangement may be moved to `review_required` through an authenticated, company-scoped action that requires a timezone-aware event timestamp, reason, supporting evidence and durable reference. The transition preserves the previous verification timestamp, provider confirmation and immutable verification snapshots. Only a verified arrangement may enter this state; repeated review-required requests and transitions from unverified or retired states are rejected. An arrangement in `review_required` remains eligible for a new evidence-backed provider verification, which appends a new immutable snapshot. The review-required state records a loss of confidence in the currency of the information; it does not assert that the provider has ceased operating or that evacuation capacity is unavailable.

### Emergency evacuation arrangement review-required transition

A currently verified emergency evacuation arrangement may be moved to `review_required` only through an authenticated, company-scoped management action. The transition records a timezone-aware event timestamp, reason, supporting evidence and durable reference in the audit trail, including the authenticated actor and prior verification context. It does not erase or rewrite the current verification fields or immutable provider-verification snapshots. A review-required arrangement may be verified again only through a fresh provider-backed verification, which appends a new immutable verification snapshot. Review-required status is a record-currency warning, not a statement about actual provider availability or capacity.

### Emergency evacuation arrangement retirement

An emergency evacuation arrangement may be retired through an authenticated, company-scoped action only when its current status is `verified` or `review_required`. Retirement requires a timezone-aware event timestamp, reason, supporting evidence and durable reference. The audit record captures the authenticated actor and exact prior verification status and provider-confirmation context. Retirement preserves all existing verification fields and immutable provider-verification snapshots as historical evidence. Retired arrangements are terminal: they cannot be reverified, edited or deleted through ordinary application workflows. Reconsideration requires creation of a separate arrangement record. A retired record is historical and must not be treated as available provider capacity or an operational evacuation option.


### Database-enforced retired evacuation arrangement retention

A retired emergency evacuation arrangement is a permanent historical record. A PostgreSQL BEFORE UPDATE OR DELETE trigger rejects every attempt to alter or remove a row whose existing status is `retired`, including direct SQL and alternate application write paths. The guard protects arrangement details, timestamps, provider-confirmation fields and terminal status. Existing immutable verification snapshots remain retained. If an arrangement is reconsidered, create and verify a separate new record; do not modify or delete the retired record.


### Emergency evacuation arrangement lifecycle history

Provide a read-only, company-scoped chronological lifecycle timeline combining immutable provider-verification snapshots with audit events for arrangement creation, review-required transitions and retirement. Each event exposes its event type, recorded timestamp, authenticated actor where available and event-specific evidence/reference details. Verification timeline timestamps use the snapshot recording time for chronology while retaining the provider-supplied verification time in event details. This is a historical record, not a statement of current provider operation, capacity, availability or dispatch readiness.


### Emergency evacuation arrangement supersession

A retired arrangement may be linked to a separately verified replacement through an authenticated, company-scoped supersession action. The action requires a timezone-aware supersession timestamp, reason, supporting evidence and durable reference. The replacement must be a different arrangement in the same company and arrangement type, and must already have a recorded provider verification no later than the supersession timestamp. The prior arrangement is retired in the same transaction as the immutable supersession link and audit event. A replacement link never establishes live provider availability, capacity, dispatch readiness or operational suitability; those remain separate current confirmations. Each prior arrangement may be superseded only once. Both arrangement records and their verification/lifecycle histories remain available.


### Emergency evacuation arrangement supersession lineage

The data model's immutable supersession links form a company-scoped replacement chain. A read-only lineage query starts from any arrangement in that chain and returns every connected supersession link in chronological order. This preserves the full sequence when a replacement is later superseded, without changing either arrangement or treating historical verification as live provider availability.


### Emergency evacuation arrangement supersession database integrity

Supersession links are permanent historical relationships. PostgreSQL rejects UPDATE, DELETE and TRUNCATE operations against the link table. A database insert guard independently verifies that the prior arrangement is already retired, the replacement is currently verified, both records have the same arrangement type, and the replacement's verification timestamp is no later than the supersession timestamp. Company-scoped foreign keys, the one-supersession-per-prior uniqueness rule and append-only history remain in force. A replacement may later become the prior arrangement in a subsequent valid link; the chain is retained rather than rewritten. These controls preserve historical linkage and do not establish current provider availability, capacity or dispatch readiness.


### Emergency evacuation arrangement supersession terminal status

A read-only, company-scoped supersession-status view resolves the terminal arrangement for any record in a replacement chain. It returns the requested arrangement identifier, whether that record is terminal, the terminal arrangement's identity and current verification status/currency dates, and the immutable lineage used to resolve it. The terminal status is an administrative recordkeeping view only. A verified status and currency dates do not establish live provider availability, capacity, operational readiness or dispatch confirmation.


### Emergency evacuation arrangement supersession chain overview

A read-only, company-scoped chain overview lists each connected supersession component once, identifying its unique root arrangement, unique terminal replacement, arrangement and link counts, full chronological immutable lineage, and the terminal arrangement's administrative verification currency evaluated on an optional explicit date. Components that do not resolve to exactly one root and one terminal arrangement are reported as integrity conflicts rather than presented as valid chains. This overview is historical and administrative only; it does not establish provider availability, capacity, dispatch readiness or operational suitability.


### Emergency evacuation arrangement supersession reconciliation

A read-only, company-scoped reconciliation view evaluates each connected supersession component without modifying or concealing its historical links. It reports arrangement and link identifiers/counts, root and terminal counts, and stable finding codes for structural or record-level inconsistencies, including missing arrangement references, invalid prior/replacement statuses, type mismatches and verification chronology violations. Components with more than one root or terminal are reported as issues rather than being presented as a valid linear chain. A clean result means the recorded relationship structure is internally consistent; it does not establish provider availability, capacity or dispatch readiness.


### Emergency evacuation arrangement supersession record reconciliation

A read-only, company-scoped per-arrangement reconciliation endpoint provides the selected arrangement's identity and verification status, its connected component identifiers and integrity counts, stable findings, and the immutable incoming/outgoing supersession links directly attached to that record. An arrangement with no supersession links is explicitly reported as `not_linked`, not as an integrity failure. Missing or cross-company arrangements return not found. This is an administrative record-integrity view only and does not establish provider availability, capacity or dispatch readiness.



### Emergency evacuation arrangement supersession register

The company-wide supersession register returns each evacuation arrangement exactly once, including arrangements with no supersession links. Each row identifies the arrangement's connected component, root and terminal records, immutable supersession identifiers, structural integrity status and stable findings. Where exactly one terminal record exists, its administrative verification currency is evaluated on an explicit optional date (defaulting to today). Components with ambiguous roots or terminals remain visible with their integrity findings; the register does not select a replacement by guesswork. Results are deterministically ordered and paginated. This register is an administrative recordkeeping view only and does not establish live provider availability, capacity, dispatch readiness or operational suitability.


### Supersession register filtering
The company-wide emergency evacuation arrangement supersession register supports optional filters for `verification_status` (`unverified`, `verified`, `review_required`, `retired`) and `integrity_status` (`not_linked`, `consistent`, `issues_found`). Filters are applied before pagination; `X-Total-Count` reports the filtered result count. These are administrative record classifications and do not establish live provider availability or dispatch readiness. Both the register and its summary also accept an exact `arrangement_type` filter using the stored arrangement type. The register applies it before pagination and the summary calculates all totals over the complete matching set. Both endpoints also accept a case-insensitive partial `arrangement_name` search; register pagination/counting and summary aggregation operate on the matching population. Both endpoints also accept a case-insensitive partial `terminal_arrangement_name` search against the resolved terminal record name; all arrangements whose component resolves to that terminal are included, and ambiguous terminal names are excluded from this filter. They also accept a case-insensitive partial `root_arrangement_name` search against the uniquely resolved root record; all arrangements in a matching component are included, while components with ambiguous or missing root identity do not match. Both endpoints accept an exact `root_arrangement_type` filter using the stored type of the uniquely resolved root; every row in a matching component is included and components without a unique root do not match. They also accept an exact `terminal_arrangement_type` filter using the stored type of the uniquely resolved terminal; every row in a matching component is included and components without a unique terminal do not match. Both endpoints accept `root_verification_status` (`unverified`, `verified`, `review_required`, `retired`) to filter by the uniquely resolved root's verification state; every row in a matching component is included, and components without a unique root do not match. They also accept `terminal_verification_status` (`unverified`, `verified`, `review_required`, `retired`) to filter by the uniquely resolved terminal's verification state; every row in a matching component is included, and components without a unique terminal do not match. Both endpoints also support `root_currency_status` and `terminal_currency_status` filters for `unverified`, `review_required`, `retired`, `expired`, `review_due`, `current`, and `undated`, evaluated using the optional `as_of` date and the uniquely resolved root or terminal arrangement respectively. Every row in a matching component is included; components without a unique root or terminal do not match the corresponding filter. All filters combine with AND semantics and are applied before pagination.


### Supersession register summary
A read-only company-scoped summary endpoint, `GET /supersession-register-summary`, aggregates the arrangement register for a single evaluation date. It reports arrangement totals, distinct supersession components, linked arrangements, and counts by integrity status, arrangement verification status, uniquely resolved root and terminal verification status, and root/terminal administrative currency. Optional verification, integrity, root/terminal verification and root/terminal currency filters use the same classifications and AND semantics as the register; when supplied, all summary totals and distributions describe that filtered population. Without filters, counts cover the full company register. The summary also reports distributions by uniquely resolved root and terminal arrangement type; rows with missing or ambiguous endpoints are omitted from the corresponding type distribution. It reports component-size distributions by arrangement count and supersession-link count, counting each distinct component once, including unlinked single-arrangement components. It also reports component-level root-count and terminal-count distributions, counting each distinct component once so malformed branching or disconnected lineage structure remains visible without multiplying components by arrangement rows. Component-level root and terminal currency-status distributions likewise count each distinct component once, using resolved endpoint status rather than repeating a status for every arrangement in a chain. Component-level integrity-status distributions count each distinct component once, including unlinked single-arrangement components, rather than repeating component integrity for every arrangement row. Component-level integrity-finding-count distributions report how many distinct stable finding codes each component contains, including zero-finding components. Component-level integrity-finding-code distributions count each distinct component once per finding code, so repeated arrangement rows or duplicate codes cannot inflate the totals. Component-level root and terminal verification-status distributions follow the same distinct-component rule and omit unresolved endpoints. Component-level root and terminal arrangement-type distributions likewise count each distinct component once and omit unresolved endpoints. A component-level integrity-status distribution counts each distinct component once, including unlinked single-arrangement components. Pagination is not exposed because the summary always evaluates the complete selected population. This summary is administrative and does not establish live provider availability or dispatch readiness.

## Emergency evacuation arrangement-level integrity finding summaries

The supersession register summary reports arrangement-level distributions by the number of unique integrity finding codes and by finding code. Each arrangement contributes once to its finding-count bucket and at most once to each finding-code count. These arrangement-level metrics remain distinct from component-level distributions because a finding on one linked component may be surfaced on multiple arrangement rows. It also reports each arrangement’s own administrative currency status distribution, evaluated independently of the component’s root and terminal currency statuses.


### Arrangement-weighted supersession component size summaries

The supersession register summary also reports arrangement-weighted distributions for connected-component arrangement count and supersession-link count. Each selected arrangement row contributes once, weighted by the size of the component to which it belongs. These distributions intentionally differ from the distinct-component size distributions: a component with several arrangements contributes once per arrangement to the arrangement-weighted view, while it contributes once to the component-weighted view. Unlinked arrangements are included in the zero-link and one-arrangement buckets. All values describe the complete filtered register population. Arrangement-weighted root-count and terminal-count distributions are also reported: each selected arrangement row contributes once according to the root and terminal counts of its connected component. Arrangement-weighted root and terminal administrative currency-status distributions are also reported, with each selected arrangement row contributing once according to its component endpoint's currency status; unresolved endpoints are omitted. These preserve the arrangement-row weighting and are distinct from the corresponding distinct-component distributions. Arrangement-weighted root and terminal verification-status distributions are also reported, with each selected arrangement row contributing once according to its component endpoint's verification status; unresolved endpoints are omitted and the distributions remain distinct from the distinct-component distributions. Arrangement-weighted root and terminal arrangement-type distributions are also reported, with each selected arrangement row contributing once according to its component endpoint's arrangement type; unresolved endpoints are omitted and the distributions remain distinct from the distinct-component distributions. An arrangement-weighted component integrity-status distribution is also reported: each selected arrangement row contributes once according to its connected component integrity status, including unlinked single-arrangement components. This remains distinct from the component-weighted integrity-status distribution, where each component contributes once. Arrangement-weighted component integrity-finding-count distributions also report the number of unique stable finding codes in each arrangement's component, including zero-finding components; each selected arrangement row contributes once. Arrangement-weighted component integrity-finding-code distributions count each selected arrangement row once per unique finding code in its component. These are distinct from both distinct-component finding distributions and arrangement-level finding distributions.


### Supersession component endpoint verification-status pair distributions

The supersession register summary reports the joint verification-status pair for each component's uniquely resolved root and terminal endpoints. Each distinct component contributes once to `component_endpoint_verification_status_pair_counts`; each selected arrangement row contributes once to `arrangement_component_endpoint_verification_status_pair_counts`. Unresolved endpoints are represented explicitly as `unresolved`. Pair keys use the stable form `root=<status>|terminal=<status>`. These joint distributions preserve the relationship between endpoint states and remain distinct from the separate marginal root and terminal distributions.


### Supersession component endpoint currency-status pair distributions

The supersession register summary reports the joint administrative currency-status pair for each component's uniquely resolved root and terminal endpoints. Each distinct component contributes once to `component_endpoint_currency_status_pair_counts`; each selected arrangement row contributes once to `arrangement_component_endpoint_currency_status_pair_counts`. Unresolved endpoints are represented explicitly as `unresolved`. Pair keys use the stable form `root=<status>|terminal=<status>`. These joint distributions preserve the relationship between endpoint currency states and remain distinct from the separate marginal root and terminal currency-status distributions.


### Supersession component endpoint arrangement-type pair distributions

The supersession register summary reports the joint arrangement-type pair for each component's uniquely resolved root and terminal endpoints. Each distinct component contributes once to `component_endpoint_arrangement_type_pair_counts`; each selected arrangement row contributes once to `arrangement_component_endpoint_arrangement_type_pair_counts`. Unresolved endpoints are represented explicitly as `unresolved`. Pair keys use the stable form `root=<type>|terminal=<type>`. These joint distributions preserve endpoint relationships and remain distinct from separate marginal root and terminal arrangement-type distributions.


### Supersession component endpoint operational-state pair distributions

The supersession register summary reports the joint operational state of each component's root and terminal endpoints. Each endpoint state combines arrangement type, verification status and administrative currency status; each distinct component contributes once to `component_endpoint_operational_state_pair_counts`, while each selected arrangement row contributes once to `arrangement_component_endpoint_operational_state_pair_counts`. Missing endpoint attributes are represented explicitly as `unresolved`. Stable pair keys preserve the full root/terminal relationship and complement, rather than replace, the individual marginal and single-dimension pair distributions.


### Supersession component endpoint count-pair distributions

The supersession register summary reports the joint root-count and terminal-count pair for each connected component. Each distinct component contributes once to `component_endpoint_count_pair_counts`; each selected arrangement row contributes once to `arrangement_component_endpoint_count_pair_counts` according to its component. Stable keys use `root=<count>|terminal=<count>`. These joint distributions expose component topology, including components with multiple roots or terminals, without losing the relationship between the two endpoint counts. They complement the separate marginal root-count and terminal-count distributions.


### Arrangement operational-state distribution

The supersession register summary reports each arrangement's combined operational state, joining its own arrangement type, verification status and administrative currency status. Each selected arrangement contributes once to `arrangement_operational_state_counts`. Missing arrangement types are represented explicitly as `unresolved`; verification and currency statuses retain their calculated values. This arrangement-level distribution complements the separate marginal type, verification and currency distributions and the component endpoint operational-state pair summaries.


### Arrangement endpoint operational-state pair distribution

### Arrangement endpoint count-pair distribution

The supersession register summary reports the joint root and terminal endpoint counts for each selected arrangement. Each arrangement contributes once, preserving the paired topology at arrangement level. This is distinct from distinct-component and arrangement-weighted component endpoint count-pair distributions.

The supersession register summary reports the joint root/terminal operational states for each selected arrangement. Each arrangement contributes once. Each endpoint state combines its arrangement type, verification status and administrative currency status; missing endpoint arrangement types are represented as `unresolved`. The joint pair preserves endpoint relationships at the arrangement level and remains distinct from distinct-component and arrangement-weighted component endpoint distributions.


### Arrangement endpoint verification-status pair distribution

The supersession register summary reports the joint verification status of each selected arrangement's root and terminal endpoints. Each arrangement contributes once. Missing or ambiguous endpoint statuses are labelled `unresolved`. This arrangement-level pair distribution preserves the relationship between endpoint verification states and remains distinct from component-weighted and arrangement-weighted component endpoint verification-status pairs.


### Arrangement endpoint currency-status pair distribution

The supersession register summary reports the joint administrative currency status of each selected arrangement's root and terminal endpoints. Each arrangement contributes once. Missing or ambiguous endpoint currency statuses are labelled `unresolved`. This arrangement-level pair distribution preserves the relationship between endpoint currency states and remains distinct from distinct-component and arrangement-weighted component endpoint currency-status pairs.


### Arrangement endpoint arrangement-type pair distribution

The supersession register summary reports the joint arrangement type of each selected arrangement's root and terminal endpoints. Each arrangement contributes once. Missing or ambiguous endpoint arrangement types are labelled `unresolved`. This arrangement-level pair distribution preserves the relationship between endpoint arrangement types and remains distinct from distinct-component and arrangement-weighted component endpoint arrangement-type pairs.


### Arrangement endpoint assurance-state pair distribution

The supersession register summary reports the joint administrative assurance state of each selected arrangement's root and terminal endpoints. Each endpoint state combines its recorded verification status and administrative currency status; each selected arrangement contributes once to the root/terminal pair. Missing or ambiguous endpoint values are represented explicitly as `unresolved`. This view makes combinations such as verified-but-expired or review-required-and-current visible without conflating verification status with currency status, and remains distinct from the separate single-dimension pair distributions and the broader operational-state pair distribution.


### Arrangement-weighted component size pair distribution

The supersession register summary reports the joint number of arrangements and supersession links in the connected component associated with each selected arrangement. Each selected arrangement contributes once to `arrangement_component_size_pair_counts`, using stable keys `arrangements=<count>|supersessions=<count>`. This preserves the relationship between component arrangement count and link count, rather than requiring users to infer component shape from two separate marginal distributions.

### Arrangement-weighted component topology signature distribution

The supersession register summary reports a joint structural signature for the connected component associated with each selected arrangement. Each selected arrangement contributes once to `arrangement_component_topology_signature_counts`, using stable keys `arrangements=<count>|supersessions=<count>|roots=<count>|terminals=<count>`. The signature combines component size and link count with the number of root and terminal endpoints, preserving their joint topology rather than presenting independent marginal counts.


### Component arrangement-type assurance profiles

The supersession register summary reports the internal assurance composition of each represented component while preserving arrangement type. Each selected arrangement contributes a combined state containing its stored arrangement type, verification status and administrative currency status; missing values are represented as `unresolved`. The stable profile signature records the selected arrangement count and the count for each type/assurance state. `component_arrangement_type_assurance_profile_counts` counts each represented component once, while `arrangement_component_type_assurance_profile_counts` counts each selected arrangement once according to its component profile. Filtered summaries derive profiles only from selected arrangements, so type-specific assurance gaps remain accurate under active filters.

### Component assurance gap count-pair distributions

The supersession register summary reports the joint number of assured and unassured arrangements in each represented component. An arrangement is assured only when verification status is `verified` and administrative currency is `current`; all other selected arrangements count as unassured. `component_assurance_gap_count_pair_counts` counts each distinct component once, while `arrangement_component_assurance_gap_count_pair_counts` counts each selected arrangement once according to its component's pair. Pair keys use `assured=<count>|unassured=<count>`. Filtered summaries calculate both counts from only the arrangements in scope, retaining the exact gap size alongside percentage-based coverage bands.

### Component arrangement assurance coverage bands

Each represented supersession component exposes the percentage of its selected arrangements that are both verified and administratively current. The summary groups these percentages into ordered bands: 100%, 75-99%, 50-74%, 1-49%, and 0%. It reports both a distinct-component distribution and an arrangement-weighted distribution, with filtered summaries calculated from only the arrangements in scope. The exact assured-arrangement count and percentage remain available in each component's metrics so a band does not conceal the underlying numerator or denominator.

### Component arrangement assurance coverage classes

The supersession register summary classifies each represented component by the proportion of its selected arrangements that are both verified and administratively current. A component is `complete` when every selected arrangement meets both conditions, `partial` when at least one but not all do, and `none` when no selected arrangement does. The component distribution counts each component once; the arrangement-weighted distribution counts each selected arrangement according to its component's class. Filtered summaries classify only the arrangements remaining in the filtered register. This is a concise management-level coverage indicator; the detailed assurance profile remains available to explain the underlying states.

### Component arrangement assurance profiles

The supersession register summary reports the internal assurance composition of the selected arrangements in each connected component. Every arrangement contributes its own verification status and administrative currency status to a combined assurance state. The profile signature records the number of selected arrangements and the count for each distinct assurance state. `component_arrangement_assurance_profile_counts` counts each represented component once; `arrangement_component_assurance_profile_counts` counts each selected arrangement once according to its component profile. Under register filters, profiles describe only the selected arrangements in each represented component; an unfiltered summary describes the complete component. Missing status values are represented as `unresolved`. This complements endpoint-only summaries by exposing assurance gaps among intermediate arrangements.

### Distinct-component and arrangement-weighted endpoint assurance-state pair distributions

The supersession register summary reports the joint administrative assurance state of each connected component's root and terminal endpoints in two views. `component_endpoint_assurance_state_pair_counts` counts each distinct component once; `arrangement_component_endpoint_assurance_state_pair_counts` counts each selected arrangement once using its component's endpoint states. Each endpoint state combines verification status and administrative currency status, with missing or ambiguous values represented as `unresolved`. This preserves assurance combinations at component level while distinguishing component frequency from arrangement-weighted exposure.


---

# Implementation Addendum — Hazard Reporting API (30 December 2026)

**Status:** Initial company-scoped hazard reporting endpoints implemented; lifecycle management, stop-work and restriction APIs remain separate follow-on work.

- The hazard register supports company-scoped listing, filtering by status, severity, category, machinery asset, reporter and assignee, timezone-aware report-date bounds, text search and bounded pagination.
- Hazard creation requires a unique company hazard code, an active in-company reporting employee, a configurable category value, severity, factual description and timezone-aware report timestamp. Optional assignee and operational references are validated against the same company.
- New reports begin in `reported` status. The API preserves immediate-action text without treating it as a substitute for a formal stop-work record.
- Creation is audited with the authenticated user and request context. Read and manage permissions are checked independently. No schema migration is required.
- Automatic hazard-code allocation, report attachments, lifecycle transitions, assignment history, notifications and offline capture are not included in this slice.


### 4.7 Hazard lifecycle controls

Hazard status changes must follow a controlled sequence rather than allowing arbitrary status edits. The supported progression is reported, acknowledged, immediate action, assessment, assigned corrective action, monitoring, resolved and closed, with only documented forward or return-to-assessment transitions permitted. Every transition records its actor, timestamp, prior and new status, and factual notes in the audit history. Resolution requires explicit resolution notes; closure is permitted only after resolution. Closed hazards are terminal in this lifecycle slice. Acknowledgement alone never resolves a hazard.


### Hazard status history retrieval

The hazard status history is exposed from the append-only audit log records associated with the company-scoped hazard entity. Each history entry preserves the authenticated actor, prior and new status, operational event timestamp, server recording timestamp, factual transition notes and any assignment context. Reopening from resolved to assessment retains the previous resolution evidence in the history entry even though the current hazard record clears its active resolution fields. The read endpoint is company-scoped, requires the safety incident read permission and supports bounded offset pagination. Audit request metadata such as IP address and user-agent is not exposed through this operational history view.


### Hazard assignment history

Hazard responsibility is maintained on the current hazard record and every assignment change is also preserved as an append-only, company-scoped assignment event. The history records the previous and new employee, operational event time, factual reason and authenticated recording user. An initial assignee supplied with the report is recorded at the report timestamp. Reassignment and unassignment require an active hazard; resolved and closed hazards cannot be reassigned, and a hazard in the action-assigned state must retain an active owner. The read API is paginated and chronologically ordered. Database constraints enforce company scope and reject mutation or truncation of assignment history.


### Hazard assignment history

Hazard responsibility is maintained on the current hazard record and every assignment change is also preserved as an append-only, company-scoped assignment event. The history records the previous and new employee, operational event time, factual reason and authenticated recording user. An initial assignee supplied with the report is recorded at the report timestamp. Reassignment and unassignment require an active hazard; resolved and closed hazards cannot be reassigned, and a hazard in the action-assigned state must retain an active owner. The read API is paginated and chronologically ordered. Database constraints enforce company scope and reject mutation or truncation of assignment history.



### Hazard risk assessment history

Risk assessments are stored as immutable, company-scoped snapshots linked to a hazard. Each assessment records the assessor, operational assessment time, inherent likelihood and consequence, controls considered, residual likelihood and consequence, factual assessment notes, optional review due time and authenticated recording user. Likelihood and consequence use separate integer scales from 1 to 5; the system stores the component values rather than imposing an unapproved risk-matrix band or severity threshold. A new assessment must follow the hazard report and the preceding assessment chronologically. Closed hazards cannot receive new assessments. Assessment history is read-only, paginated and protected against update, delete and truncate at database level.



## Implementation Addendum — Operational stop-work action API (31 December 2026)

The existing stop-work persistence model is now exposed through a company-scoped operational API.

- Creation records the action code, linked unresolved hazard when supplied, active employee who stopped the work, timezone-aware stop time, scope, factual reason, protective measures, optional typed company-owned targets and whether management approval is required before resumption.
- The register supports status filtering and bounded pagination; individual actions can be retrieved with their typed target links.
- Resumption requires an active company employee, a timestamp strictly after the stop time and non-empty recorded resumption evidence. Where management approval is required, a separate authenticated approval must be recorded first.
- Creation, approval and resumption are audited. Read and manage permissions are enforced independently. Existing database constraints remain authoritative; no migration is required for this API slice.
- This API records and governs the stop-work decision. It does not itself clear linked operational restrictions or establish that machinery or an activity is safe; those controls remain separate release gates.



---

# Implementation Addendum — Operational Restriction Lifecycle API (31 December 2026)

**Status:** Company-scoped operational restriction API implemented; focused local validation pending.

- Added create, list and detail endpoints for formal operational restrictions using the existing `safety_operational_restrictions` and `safety_restriction_targets` tables.
- Restriction creation validates an active same-company imposing employee, optional same-company open hazard and non-cancelled stop-work source, and every typed employee/machine/project/location/department target.
- Restriction type, severity, code, reason, scope, controls, imposition time, review due time and expiry are recorded. All supplied timestamps must be timezone-aware; review and expiry cannot predate imposition.
- Added explicit management approval when required, followed by evidence-backed clearance. Clearance is blocked until required approval exists and requires a timestamp and non-empty notes.
- Create, approval and clearance actions generate audit events. Company-scoped listing supports status/severity filters and bounded pagination.
- No schema migration was required. Existing database machinery interlocks remain authoritative: clearing a restriction does not itself declare machinery ready or bypass subsequent readiness checks.

**Boundary:** The endpoints use the existing `safety.incidents.manage` permission for restriction creation and management approval/clearance, and `safety.incidents.read` for retrieval. Fine-grained Team Clerk, Team Leader and General Manager permission allocation remains governed by the role catalogue and must be configured consistently before production use.


## Implementation Addendum — Project-target restriction interlock for machinery deployment (31 December 2026)

Machinery project assignment now checks current formal safety restrictions targeting the selected project. An active or review-pending `activity_suspended` restriction blocks a new machinery assignment when its imposition time is at or before the assignment start and its expiry is absent or not earlier than that start. The check is company-scoped and uses the typed project target, so restrictions on another project do not block deployment. Ending an existing assignment remains permitted so equipment can be withdrawn from a suspended project. This interlock does not replace separate machine-, employee- or location-target controls.


## Implementation Addendum — Location-target restriction interlock for machinery movements (31 December 2026)

Machinery arrival and transfer events now check formal location-target restrictions before recording entry into a registered destination. An active or review-pending `location_access_restricted` restriction blocks entry when it is effective at the movement timestamp; restriction and location matching are company-scoped. Movement out of a restricted location remains available so machinery can be withdrawn. This control does not replace the separate machine-, employee- or project-target interlocks.


## Implementation Addendum — Location-target restriction interlock for machinery operator assignment (31 December 2026)

Creating a machinery operator assignment now checks the asset's latest recorded location at the assignment start time. If that location is covered by an effective active or review-pending `location_access_restricted` restriction, the assignment is rejected. The check uses company-scoped location events and typed restriction targets. Assets without a recorded location, or whose latest event records departure to an external location, are not treated as being inside a registered restricted location. Existing employee-, machine-, project- and movement-level restriction controls remain separate.


## Implementation Addendum — Operational task assignment interlock (31 December 2026)

The operational task API now enforces formal employee-targeted task restrictions and project-targeted activity suspensions when assigning an accountable task owner. Active and review-pending restrictions are evaluated at the assignment timestamp, with company-scoped typed targets. The control prevents new assignment; it does not rewrite existing task history or independently resume suspended work.


## Historical restriction overlap semantics — 2 January 2027

Restriction validation for a recorded work interval must consider the restriction's effective interval, not only its current status. Active and review-pending restrictions block overlapping work; cleared restrictions continue to block historical work that occurred before clearance; expired restrictions continue to block historical work that occurred before expiry. A restriction cleared or expired before the work interval began does not block later work. Cancelled restrictions are not treated as effective.

Creating an employee-target restriction locks the imposing employee and all employee targets together in ascending employee-ID order. Work-recording workflows that lock the same employee rows use the same order, serialising restriction imposition against supervised work and preventing reciprocal employee-lock deadlocks.
