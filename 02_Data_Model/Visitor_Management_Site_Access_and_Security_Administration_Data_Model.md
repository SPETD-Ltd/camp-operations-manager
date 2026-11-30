# DM-023 — Visitor Management, Site Access and Security Administration Data Model

**Document ID:** DM-023  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Document category:** Data Model  
**Project:** Camp Operations Manager

# Part 1 — Purpose, Visitor Records and Access Structure

## 1. Purpose

This document defines the data model for visitor management, site access and security administration within Camp Operations Manager.

Its purpose is to provide a reliable record of people entering and leaving company-controlled locations, the reason for their visit, the person responsible for receiving them and any applicable access restrictions.

The system must help management and authorised security personnel answer:

- Who is currently visiting company premises?
- Who has entered or left a camp or site?
- What is the purpose of each visit?
- Who is responsible for the visitor?
- Which areas may the visitor access?
- Are contractors and suppliers authorised to enter?
- Are there expected visitors who have not arrived?
- Are there visitors whose departure has not been confirmed?
- Have access restrictions or security incidents been reported?

The system must support practical access administration without creating unnecessary bureaucracy for routine company operations.

## 2. Core principles

Visitor and site-access management must follow these principles:

1. Every visitor entry must have an identifiable purpose.
2. Visitors must be linked to a responsible host or authorised company contact.
3. Access permissions must reflect actual operational requirements.
4. Entry and departure must be recorded separately.
5. Temporary access must have a defined scope and validity period.
6. Restricted areas must receive appropriate protection.
7. Access records must preserve a reliable history.
8. Security personnel must have a practical method of recording activity.
9. Emergency access and evacuation must not be obstructed by administrative procedures.
10. Personal information must be protected and accessible only to authorised personnel.

The system must not assume that every person entering company premises is an employee or that every visitor requires the same level of registration.

## 3. Site and access-point structure

The system should support a hierarchy of company-controlled locations and access points.

Possible levels include:

- Company.
- Camp or site.
- Main entrance.
- Secondary entrance.
- Office entrance.
- Workshop entrance.
- Warehouse access.
- Restricted operational area.
- Residential area.
- Other controlled location.

Not every camp requires separate electronic access points.

The structure must be configurable according to actual site arrangements.

### 3.1 Access points

An access-point record may include:

- Access-point ID.
- Site or camp.
- Name or description.
- Physical location.
- Access-point category.
- Operating hours, where applicable.
- Responsible security team or person.
- Access restrictions.
- Operational status.
- Relevant instructions.

An access point may be a physical gate, checkpoint, office entrance or other recognised entry location.

The system must support manual recording where electronic gates or access-control hardware are not installed.

## 4. Person categories

The system must distinguish different categories of people entering company premises.

Possible categories include:

- Employees.
- General Managers.
- Contractors.
- Supplier representatives.
- Delivery drivers.
- Visitors.
- Consultants and specialists.
- Government or regulatory representatives.
- Emergency-service personnel.
- Other authorised external persons.

Employees must link to their permanent identity records in DM-002.

Contractors and suppliers should link to their relevant records in DM-006 or other appropriate company records.

Short-term visitors should not automatically require the creation of a permanent employee or contractor record.

The person category must not, by itself, grant access to company premises.

## 5. Visitor identity records

A visitor record should contain only information necessary to identify and administer the visit.

Possible information includes:

- Visitor ID.
- Full name.
- Organisation or employer.
- Person category.
- Contact information where necessary.
- Identification document type and reference where justified.
- Purpose of visit.
- Host or responsible company contact.
- Expected arrival.
- Expected departure.
- Actual entry and departure.
- Access scope.
- Visitor status.
- Relevant notes.

The system should avoid collecting unnecessary personal information.

Where identity documents are checked, the system should record verification status and relevant reference information rather than automatically retaining copies of identity documents.

Retention of document images must require a legitimate operational or legal reason and appropriate approval.

## 6. Host and responsible-person records

Every ordinary visitor should have an identifiable company host or responsible contact.

The host may be:

- A General Manager.
- A Team Leader.
- An authorised Team Clerk.
- A department representative.
- Another employee with delegated responsibility.

The host record should identify:

- Visitor.
- Responsible employee.
- Department or project.
- Purpose of visit.
- Expected duration.
- Relevant access requirements.
- Host acknowledgement.
- Any change of responsibility.

The host remains responsible for the operational purpose of the visit.

Security personnel are responsible for recording and administering access according to their assigned duties; they do not automatically become the visitor's operational host.

Where an unexpected visitor arrives, the system should allow security personnel to record the arrival while seeking confirmation from an authorised company contact.

## 7. Visitor categories and visit types

The system should support configurable visit categories.

Examples include:

- Business meeting.
- Supplier visit.
- Delivery.
- Collection.
- Technical inspection.
- Maintenance work.
- Contractor work.
- Recruitment or interview.
- Government inspection.
- Personal visit.
- Emergency service.
- Other authorised purpose.

The visit category should help determine which information and approvals are required.

A delivery driver making a routine delivery should not be subjected to the same registration process as a contractor undertaking work inside a restricted operational area.

## 8. Visitor status

The initial proposed visitor statuses are:

- Expected.
- Awaiting confirmation.
- Approved.
- Arrived.
- On site.
- Departed.
- Cancelled.
- Refused entry.
- Overdue departure.
- Unresolved.

The system must distinguish a planned visit from an actual visit.

A visitor marked as departed must have a corresponding departure record or an authorised correction.

An unresolved visit must remain visible until its status has been clarified.

## 9. Current site occupancy overview

Authorised personnel should be able to view a practical overview of visitors currently recorded on site.

The overview should show:

- Visitors currently on site.
- Contractors and supplier representatives.
- Expected visitors.
- Visitors awaiting host confirmation.
- Visitors whose expected departure has passed.
- Visitors with restricted access.
- Unresolved entry or departure records.

The information should be available to relevant security personnel and management.

The system must not present an unconfirmed departure as a confirmed exit.

**End of Part 1 of 4**
# Part 2 — Entry, Departure and Access Authorisation

## 10. Visitor arrival and entry records

Every recorded arrival should create an entry event linked to the relevant visitor or person record.

The entry record should include:

- Entry-event ID.
- Visitor or person ID.
- Site or camp.
- Access point.
- Date and time of arrival.
- Person recording the entry.
- Host or responsible company contact.
- Visit purpose.
- Access authorisation status.
- Relevant vehicle information, where applicable.
- Additional notes.

The system should record both the expected arrival and the actual arrival.

An arrival may be recorded manually by authorised security personnel or another authorised employee.

Where connectivity is unavailable, the entry must be recorded locally and synchronised later.

The original recorded time and the time of synchronisation must remain distinguishable.

## 11. Departure records

Departure must be recorded as a separate event.

The departure record should include:

- Departure-event ID.
- Visitor or person ID.
- Related entry-event ID.
- Site or camp.
- Exit point.
- Date and time of departure.
- Person recording the departure.
- Relevant notes.

The system should identify visits with an entry record but no corresponding departure.

An incorrect or missing departure must be corrected through an authorised process that preserves the original record and correction history.

The system must never silently close an outstanding visit simply because its expected departure time has passed.

## 12. Multiple entries and exits

A visitor may leave and re-enter company premises during the same visit.

The data model must support multiple entry and departure events linked to the same visit.

For example:

- A supplier representative enters the camp.
- The representative leaves to collect additional materials.
- The representative returns.
- The representative finally departs.

These events must remain separately identifiable and chronologically ordered.

The system must not create duplicate visitor identities merely because a person enters more than once.

## 13. Access authorisation

Access permission must be based on the person's actual purpose and the areas required for the visit.

An access authorisation record may include:

- Authorisation ID.
- Person or visitor ID.
- Visit ID.
- Authorising employee.
- Permitted site or camp.
- Permitted areas.
- Access start date and time.
- Access expiry date and time.
- Conditions or restrictions.
- Approval status.
- Date of approval.
- Revocation information, where applicable.

Access permission should be limited to the minimum scope required for the visit.

Permission to enter a camp must not automatically grant access to every building, workshop, warehouse or restricted operational area.

## 14. Temporary access permissions

Temporary permissions should support visitors and contractors who require access for a limited period.

Examples include:

- A contractor undertaking a repair.
- A specialist inspecting equipment.
- A supplier representative visiting the warehouse.
- A consultant working on a defined project.
- A technician attending a scheduled service.

Temporary permissions must have a defined validity period and access scope.

The system should support:

- One-time access.
- Access for a defined visit.
- Access for a specified number of days.
- Repeated access during an approved period.
- Early revocation.
- Extension following renewed authorisation.

Expired or revoked permissions must not remain valid simply because the original visitor record is still active.

## 15. Restricted areas

The company may identify areas requiring additional access controls.

Examples include:

- Fuel storage.
- Workshops.
- Machinery storage areas.
- Warehouses.
- Offices containing confidential records.
- Residential accommodation.
- Medical facilities.
- Other designated restricted areas.

The restricted-area register should contain:

- Area ID.
- Site or camp.
- Area name.
- Description.
- Access classification.
- Responsible department or person.
- Access requirements.
- Applicable safety instructions.
- Operational status.

The exact restrictions must be configurable.

Some areas may require an escort, technical supervision, protective equipment or specific safety authorisation.

The visitor-management system should reference the relevant requirements without attempting to replace the specialist safety and competency records maintained elsewhere in the system.

## 16. Escort requirements

Certain visitors may only enter designated areas while accompanied by an authorised employee.

An escort record should identify:

- Visitor.
- Responsible escort.
- Visit or access authorisation.
- Areas covered.
- Escort start and end times, where required.
- Any change of escort.
- Relevant observations or incidents.

The escort must have appropriate authority for the area concerned.

A visitor must not be considered independently authorised merely because an escort was assigned.

## 17. Contractor and supplier access

Contractors and supplier representatives require access controls appropriate to their activities.

The system should distinguish between:

- A contractor attending to perform work.
- A supplier representative attending a meeting.
- A delivery driver entering to unload or collect goods.
- A specialist providing inspection or technical services.
- A contractor returning for repeated work.

Contractor records should link to relevant engagement, supplier or work records where available.

Access permission does not replace:

- Contractor engagement approval.
- Work instructions.
- Safety induction.
- Competency verification.
- Work permits, where applicable.
- Technical supervision.
- Delivery or goods-receipt procedures.

Formal company instructions and their acknowledgement workflow remain in DM-010. Operational plans, task accountability and task execution remain in DM-020. Workforce allocations and work periods remain in DM-019. These records remain within their respective modules.

## 18. Visitor identification and badges

Where practical, the system may support visitor badges or other temporary identification.

A badge record may contain:

- Badge number or identifier.
- Visitor or visit ID.
- Issue date and time.
- Issuing employee.
- Expiry date and time.
- Return date and time.
- Badge condition.
- Lost or damaged status.

The system should not depend on electronic badge hardware.

Simple printed or reusable identification may be sufficient for the company's actual operating environment.

A missing badge should be recorded and investigated according to company procedures.

## 19. Access refusal, suspension and revocation

The system must support the recording of access refusal or withdrawal of permission.

Possible reasons include:

- No confirmed host.
- Missing authorisation.
- Expired permission.
- Access to an unauthorised area.
- Failure to meet applicable safety requirements.
- Security concerns.
- Management instruction.
- Other documented reasons.

The record should identify:

- Person concerned.
- Date and time.
- Access point or area.
- Decision taken.
- Responsible employee.
- Reason.
- Management notification, where applicable.
- Subsequent action.

Security personnel must be able to refuse entry where the required authorisation is absent.

Urgent safety or security concerns must be escalated promptly to management.

**End of Part 2 of 4**
# Part 3 — Vehicles, Deliveries, Security Events and Incident Records

## 20. Vehicle access records

The system should support the registration of vehicles entering and leaving company premises.

Vehicle access may involve:

- Employee vehicles.
- Contractor vehicles.
- Supplier vehicles.
- Delivery trucks.
- Company vehicles.
- Emergency vehicles.
- Other authorised transport.

A vehicle access record should include:

- Vehicle access-event ID.
- Vehicle registration number.
- Vehicle description or type.
- Vehicle owner or operating organisation, where known.
- Driver identity.
- Related visitor or visit ID.
- Site or camp.
- Entry and departure times.
- Access point.
- Visit or delivery purpose.
- Relevant notes.

Where a vehicle belongs to the company fleet, it should link to the vehicle record in DM-021.

The system must avoid creating duplicate vehicle records when an existing company vehicle can be referenced.

## 21. Deliveries and collections

Vehicle access records may be linked to delivery or collection activities.

Examples include:

- Building materials.
- Fuel.
- Food supplies.
- Machinery parts.
- Workshop supplies.
- Equipment.
- Waste removal.
- Other company goods.

The visitor-management module records the driver's arrival, departure and access information.

The purchasing, transport, inventory and goods-receipt modules remain responsible for recording the commercial and operational details.

For example, a delivery driver's entry record may link to a purchase or delivery reference, while the actual quantities received and condition of goods are recorded in the appropriate operational module.

A delivery entry must not automatically confirm that goods were received correctly.

## 22. Vehicle access restrictions

Certain vehicles may require additional authorisation.

Examples include:

- Heavy delivery trucks.
- Fuel tankers.
- Machinery transporters.
- Contractor vehicles.
- Vehicles entering residential or restricted areas.

Restrictions may relate to:

- Vehicle dimensions or weight.
- Road or ground conditions.
- Designated loading areas.
- Restricted operating hours.
- Escort requirements.
- Safety conditions.
- Specific management instructions.

The system should record relevant restrictions and the person authorising an exception.

## 23. Security event records

The system must support the recording of security-related events involving visitors, employees, contractors, vehicles or company property.

Examples include:

- Attempted unauthorised entry.
- Entry into a restricted area.
- Missing visitor identification.
- Unregistered visitor discovered on site.
- Unexplained vehicle presence.
- Missing or unreturned visitor badge.
- Dispute concerning access permission.
- Property damage.
- Suspicious activity.
- Unconfirmed departure.
- Other security concerns.

A security-event record should include:

- Event ID.
- Event category.
- Date and time of occurrence, if known.
- Date and time reported.
- Site or camp.
- Location or access point.
- People involved.
- Reporting person.
- Description.
- Immediate action taken.
- Responsible management contact.
- Supporting photographs or documents.
- Current status.
- Follow-up and resolution.

The system must distinguish the time an event occurred from the time it was reported or entered.

Uncertain information must be identified as uncertain rather than presented as confirmed fact.

## 24. Security event handling

Security events should follow a controlled workflow.

Proposed statuses include:

- Reported.
- Acknowledged.
- Under review.
- Action required.
- Resolved.
- Closed.

The record should identify who acknowledged the event and who is responsible for follow-up.

Serious incidents must be brought promptly to the attention of management.

Routine administrative issues should not generate unnecessary emergency alerts.

The system should support links to the Health, Safety and Incident Management module (DM-008) when an event also involves injury, unsafe conditions, property damage or another safety incident.

The original event record must remain available even when a related incident is managed elsewhere.

## 25. Evidence and supporting records

Security records may include:

- Photographs.
- Written statements.
- Visitor or vehicle details.
- Relevant access records.
- Management instructions.
- Supporting documents.
- Other evidence.

Files should be stored through the central document and attachment system defined in DM-014.

Each attachment should retain its original identity and relevant metadata.

The system should record who added evidence and when.

Original photographs and documents must not be silently overwritten.

Access to sensitive security evidence must be restricted according to role and legitimate operational need.

## 26. Emergency access and evacuation

Visitor-management procedures must not obstruct emergency response.

The system should support an overview of people recorded as being on site when an emergency occurs.

This information may assist with:

- Evacuation checks.
- Identifying visitors who may need assistance.
- Contacting responsible hosts.
- Confirming known departures.
- Supporting emergency-service personnel.

The system must clearly indicate that its occupancy overview is based on recorded entry and departure information.

It must not claim that every person physically present has been accounted for when records are incomplete or connectivity is unavailable.

Emergency personnel must be allowed to enter when necessary without waiting for ordinary visitor-registration procedures.

Emergency access can be recorded afterwards where immediate circumstances prevent prior registration.

## 27. Notifications and escalation

The system should generate relevant notifications for:

- Expected visitors requiring host confirmation.
- Visitors who have arrived.
- Visitors whose expected departure has passed.
- Unresolved entry or departure records.
- Restricted-area access requiring attention.
- Refused or revoked access.
- Significant security events.
- Emergency situations requiring management awareness.

Notifications should be directed to the responsible host, authorised security personnel or management according to the event and its importance.

Critical security events must not be hidden by ordinary notification settings.

The notification system should reference DM-015 rather than introduce a separate notification mechanism.

## 28. Operational reporting

The system should provide reports and summaries covering:

- Visitor arrivals and departures.
- Current recorded site occupancy.
- Visitors by category.
- Contractor and supplier visits.
- Vehicle movements.
- Deliveries and collections linked to visits.
- Access refusals.
- Temporary permissions.
- Restricted-area access.
- Unresolved visits.
- Security events and their resolution.

Reports should support filtering by:

- Date or period.
- Camp or site.
- Visitor category.
- Organisation.
- Host.
- Access point.
- Visit purpose.
- Event category.
- Status.

Access to reports must follow the user's permissions.

**End of Part 3 of 4**
# Part 4 — Governance, Data Relationships, Security and Implementation

## 29. Data relationships

The visitor-management module must reuse existing company records wherever possible.

Principal relationships include:

| Related data | Reference |
|---|---|
| Employee identity and employment | DM-002 |
| Contractor and supplier records | DM-006 |
| Project identity and project-team appointments | DM-003 |
| Operational plans, work instructions and task records | DM-010 / DM-020 |
| Workforce allocations and work-period context | DM-019 |
| Machinery and equipment | DM-004 |
| Transport and company fleet | DM-021 |
| Accommodation and residential facilities | DM-022 |
| Health, safety and incident records | DM-008 |
| Documents and attachments | DM-014 |
| Notifications and alerts | DM-015 |
| User accounts, roles and permissions | DM-016 |
| System configuration and business rules | DM-017 |
| Training, competency and authorisations | DM-018 |

Visitor-management records should reference these records through stable identifiers.

The same employee, contractor, vehicle or project must not be independently recreated merely to support a visitor record.

Where an external visitor has no existing company identity, the system may create a limited visitor identity record.

## 30. Data ownership and responsibility

The proposed responsibilities are:

**General Managers**
- Establish company access policies.
- Approve access arrangements where management authorisation is required.
- Designate restricted areas.
- Review significant security events.
- Assign and revoke delegated access authority.
- Review security and visitor reports.

**Authorised security personnel**
- Record visitor arrivals and departures.
- Verify applicable access authorisations.
- Record vehicle movements.
- Issue and recover visitor identification where used.
- Report access violations and security events.
- Escalate unresolved or serious matters.

**Visitor hosts**
- Confirm the purpose of visits.
- Accept responsibility for visitors under their supervision.
- Confirm relevant access requirements.
- Notify security personnel of changes or cancellations.

**Team Leaders and authorised operational personnel**
- Identify legitimate operational access requirements.
- Confirm relevant work arrangements.
- Ensure visitors entering operational areas receive appropriate supervision.

The system must allow responsibilities to be delegated without transferring General Manager authority automatically.

## 31. Audit history and record integrity

Visitor and access records form part of the company's operational security history.

The system must retain an audit trail for:

- Visitor registration and identity changes.
- Entry and departure records.
- Host assignments.
- Access authorisations.
- Permission extensions and revocations.
- Restricted-area access.
- Access refusals.
- Security events.
- Corrections and administrative changes.
- Changes to access policies and configuration.

Each significant change should identify:

- User responsible.
- Date and time.
- Record affected.
- Previous value, where applicable.
- New value.
- Reason for change, where required.

Original events must not be silently deleted or rewritten.

Corrections must preserve the original record and identify the authorised person making the correction.

## 32. Privacy and information protection

Visitor records contain personal information and must be protected.

The system should apply role-based access and limit information to legitimate operational requirements.

Examples:

- Security personnel may access the information required to administer entry and departure.
- Hosts may access information concerning their own visitors.
- General Managers may access company-wide visitor and security information.
- Other employees should not automatically have access to visitor identity records or security investigations.

Sensitive identification references, statements and evidence should receive additional access restrictions where appropriate.

Visitor information must not be exposed through general dashboards or reports without a legitimate purpose.

The company should establish appropriate retention periods for visitor records and supporting evidence, subject to applicable legal and operational requirements.

## 33. Offline operation and synchronisation

Visitor management must continue to function when internet connectivity is unavailable.

Authorised devices should be able to record:

- Visitor registration.
- Entry.
- Departure.
- Host confirmation.
- Access authorisation.
- Security events.
- Supporting notes and photographs.

Records created offline must be stored securely and synchronised when connectivity becomes available.

The system must preserve:

- Original event time.
- Device recording time.
- Synchronisation time.
- User identity.
- Record origin.

Synchronisation must prevent duplicate events and preserve audit history.

Conflicting corrections or authorisation changes must be identified for review rather than silently overwriting one another.

Critical emergency procedures must remain usable even when the central server is unavailable.

## 34. Configuration and business rules

The system should allow authorised management to configure:

- Visitor categories.
- Visit purposes.
- Access-point definitions.
- Restricted areas.
- Access requirements.
- Temporary permission durations.
- Host responsibilities.
- Visitor identification procedures.
- Notification rules.
- Security event categories.
- Record retention policies.

Configuration changes must be permission-controlled and audited.

The system must avoid hardcoding assumptions about the number of camps, entrances, restricted areas or security personnel.

New sites and access points should be added through configuration rather than requiring software redevelopment.

## 35. Integration with other modules

Visitor management must operate as part of the common Camp Operations Manager platform.

Relevant integrations include:

- Employee records for identification of hosts and responsible personnel.
- Contractor and supplier records for external organisations.
- Transport records for company vehicles and journeys.
- Purchasing and inventory records for deliveries and collections.
- Project records for work-related visits.
- Accommodation records where visitors are authorised to stay overnight.
- Health and safety records for incidents and safety-related restrictions.
- Document management for supporting evidence.
- Notifications for alerts and reminders.
- User permissions for access control and administration.

Integration should use shared identifiers and common business rules.

The visitor-management module must not duplicate the responsibilities of these other modules.

## 36. Implementation approach

The initial implementation should prioritise practical functionality.

A sensible sequence is:

1. Define sites, camps and access points.
2. Establish visitor registration and identity records.
3. Implement host assignment and confirmation.
4. Implement entry and departure recording.
5. Add temporary access authorisations.
6. Add contractor, supplier and vehicle access.
7. Implement restricted-area permissions.
8. Add security event reporting.
9. Implement occupancy views and operational reports.
10. Add advanced identification or hardware integration only where justified.

The initial system should work with ordinary computers, tablets and Android devices.

Electronic gates, biometric identification, automated number-plate recognition and specialised access-control hardware are not required for the first implementation.

Such integrations may be considered later if operational experience demonstrates a genuine need.

## 37. Open design considerations

The following matters require confirmation before detailed implementation:

- Which entrances at each camp require formal visitor registration?
- Which locations need dedicated security personnel?
- What identification checks are practical and appropriate?
- Which areas require escort or additional authorisation?
- Should visitor badges be introduced?
- Which visitor records require management approval?
- What retention periods apply to different visitor and security records?
- What level of emergency occupancy reporting is practical at each site?
- Are any existing security procedures or registers to be retained during transition?

These decisions should reflect actual site arrangements and applicable legal requirements.

## 38. Final design principles

The visitor-management module must provide accountability without making ordinary operations unnecessarily complicated.

It must distinguish planned visits from actual arrivals, recorded departures from assumptions, and permission to enter a site from permission to access restricted areas.

The system should provide management with a reliable view of visitor activity while protecting personal information and preserving a clear history of decisions and events.

The module must remain adaptable as the company expands, adds locations or changes its security arrangements.

**End of DM-023 — Visitor Management, Site Access and Security Administration Data Model.**
