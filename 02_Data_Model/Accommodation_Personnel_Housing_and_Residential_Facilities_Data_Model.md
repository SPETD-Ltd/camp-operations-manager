# DM-022 — Accommodation, Personnel Housing and Residential Facilities Data Model

**Document ID:** DM-022  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Document category:** Data Model  
**Project:** Camp Operations Manager

# Part 1 — Purpose, Accommodation Resources and Residential Records

## 1. Purpose

This document defines the data model for personnel accommodation, residential occupancy and accommodation administration within Camp Operations Manager.

Its purpose is to provide a reliable overview of company accommodation, who occupies it, where accommodation is available, and what operational attention is required.

The system must support practical management of accommodation without creating unnecessary administrative work.

It should help management answer:

- How many accommodation places are available?
- Who is currently staying in company accommodation?
- Which rooms or units are occupied, vacant or unavailable?
- Which employees or contractors are expected to arrive?
- Who is due to depart or transfer?
- Are accommodation arrangements suitable for the people assigned?
- Are there unresolved maintenance or cleaning issues?
- Does accommodation capacity meet current and expected workforce requirements?

This model concerns the allocation and administration of accommodation.

The physical buildings, utilities, infrastructure and facilities remain governed by DM-009.

## 2. Core principles

Accommodation management must follow these principles:

1. Every accommodation unit must have a clear identity.
2. Occupancy must be recorded accurately and historically.
3. Accommodation capacity must reflect actual usable availability.
4. Employee identity must link to the central employee register in DM-002.
5. Accommodation assignments must be traceable.
6. Temporary and permanent arrangements must be distinguishable.
7. Accommodation restrictions and maintenance issues must be visible.
8. Personal privacy must be respected.
9. Management must retain authority over accommodation policy and exceptional arrangements.
10. The system must remain practical for field operation and offline use.

The system must not assume that every employee requires company accommodation or that every available bed should automatically be allocated.

## 3. Accommodation resource structure

The system should support a flexible accommodation hierarchy.

Possible levels include:

- Camp or residential location.
- Accommodation building.
- Floor or section, where applicable.
- Room or accommodation unit.
- Individual bed or sleeping place.

Not every site requires every level.

For example, a small camp may have individual buildings and rooms without floors or sections.

The hierarchy must be configurable to reflect actual site layouts.

### 3.1 Accommodation categories

Possible accommodation categories include:

- Employee dormitories.
- Individual employee rooms.
- Shared rooms.
- Management accommodation.
- Specialist or contractor accommodation.
- Visitor accommodation.
- Temporary accommodation.
- Family accommodation, where provided.
- Other company residential arrangements.

Categories must be configurable.

The system should not impose a single accommodation arrangement across all company locations.

## 4. Accommodation unit records

Each accommodation unit should have a permanent system identity.

A unit may represent a building, room, apartment, dormitory or other separately managed accommodation space.

Relevant information should include:

- Accommodation unit ID.
- Camp or site.
- Building or location.
- Room number or description.
- Accommodation category.
- Maximum authorised occupancy.
- Number of sleeping places.
- Current occupancy.
- Operational availability.
- General condition.
- Relevant restrictions.
- Responsible department or person.
- Supporting photographs or documents.
- Notes and history.

The system must distinguish the physical capacity of a room from the number of people management has authorised to occupy it.

A room designed for four people may have a lower authorised capacity for operational, safety or welfare reasons.

## 5. Sleeping places and bed records

Where accommodation is allocated by individual bed, each sleeping place should have its own identity.

The record may include:

- Bed or sleeping-place ID.
- Accommodation unit.
- Bed number or position.
- Availability.
- Current occupant.
- Condition.
- Restrictions.
- Relevant assignment history.

Not every accommodation type requires individual bed tracking.

For a private room or apartment allocated to one person, a room-level assignment may be sufficient.

The system should allow the appropriate level of detail without forcing unnecessary records.

## 6. Accommodation availability

Accommodation availability must reflect actual usable capacity.

The initial proposed unit statuses are:

- Available.
- Occupied.
- Partially occupied.
- Reserved.
- Temporarily unavailable.
- Under maintenance.
- Restricted.
- Out of service.
- Not confirmed.

Availability should be calculated from the authorised occupancy limit, current assignments and applicable restrictions.

A unit must not be presented as available merely because no occupant is currently recorded.

For example, a room awaiting cleaning or repair may be physically empty but unavailable for allocation.

### 6.1 Availability changes

Changes in accommodation availability may result from:

- New assignments.
- Departures.
- Transfers.
- Cleaning.
- Repairs.
- Safety restrictions.
- Changes in authorised capacity.
- Temporary closure.
- Management decisions.

The system must retain the reason and history of significant availability changes.

## 7. Occupant identity

Company employees must be linked to their permanent employee identity in DM-002.

The accommodation module must not create duplicate employee identities.

For contractors, visitors and other non-employees, the system should use the relevant external person or contractor record where available.

Occupant information may include:

- Person identity.
- Employee or external person reference.
- Accommodation assignment.
- Arrival date.
- Expected departure date.
- Actual departure date.
- Responsible department or project.
- Accommodation category.
- Relevant administrative notes.

Sensitive personal information must remain subject to the access rules established in DM-016.

## 8. Accommodation assignment records

Every allocation must have a traceable assignment record.

An assignment should include:

- Assignment ID.
- Occupant.
- Accommodation unit.
- Bed or sleeping place, where applicable.
- Assignment type.
- Start date.
- Expected end date.
- Actual end date.
- Assigning authority.
- Related camp, project or department.
- Reason for allocation.
- Relevant restrictions or conditions.
- Assignment status.
- History of changes.

Possible assignment types include:

- Permanent.
- Temporary.
- Short-term.
- Visitor.
- Contractor.
- Emergency.
- Other authorised arrangement.

An assignment must not silently replace an earlier occupant record.

Changes of room, bed or camp must preserve the previous assignment history.

## 9. Accommodation overview

Management should have access to a consolidated accommodation overview.

It should show:

- Total accommodation capacity.
- Authorised usable capacity.
- Current occupancy.
- Available sleeping places.
- Reserved accommodation.
- Units unavailable or restricted.
- Expected arrivals.
- Expected departures.
- Occupancy by camp or location.
- Outstanding accommodation issues.

The overview must distinguish confirmed occupancy from expected or unconfirmed movements.

It should help management identify capacity shortages before they affect workforce planning.

**End of Part 1 of 4**
# Part 2 — Occupancy, Arrivals, Departures and Accommodation Administration

## 10. Occupancy management

The system must maintain an accurate record of who occupies each accommodation unit.

Occupancy records must distinguish:

- Confirmed current occupants.
- Expected arrivals.
- Expected departures.
- Temporary occupants.
- Reserved accommodation.
- Unconfirmed occupancy information.

The system should calculate current occupancy from active assignments rather than relying on manually maintained totals.

Where individual beds are managed, the system should identify which beds are occupied and which remain available.

### 10.1 Occupancy limits

Each accommodation unit must have an authorised occupancy limit.

The system should prevent an assignment from exceeding that limit unless an explicitly authorised exception is recorded.

An exception must identify:

- The accommodation unit.
- Approved occupancy.
- Reason for the exception.
- Authorising manager.
- Effective period.
- Relevant safety or welfare considerations.

The system must not automatically increase capacity merely because additional people need accommodation.

## 11. Arrival management

The system should support advance preparation for incoming personnel.

Expected arrivals may originate from:

- New employee appointments.
- Transfers between camps.
- Project assignments.
- Contractor engagements.
- Specialist visits.
- Management visits.
- Other authorised company activities.

An arrival record should include:

- Person.
- Expected arrival date.
- Expected camp or location.
- Planned accommodation.
- Related project or department.
- Responsible person.
- Transport information where relevant.
- Arrival status.
- Special accommodation requirements, where authorised and necessary.

An expected arrival must not automatically become a confirmed occupancy record.

Actual arrival should be confirmed by an authorised person.

### 11.1 Arrival confirmation

When a person arrives, the system should record:

- Actual arrival date and time.
- Accommodation unit assigned.
- Bed or sleeping place, where applicable.
- Person confirming arrival.
- Key or access item handover, where relevant.
- Outstanding issues.

Where accommodation is not yet ready, the system should identify the problem and allow management to arrange an alternative.

## 12. Departure management

The system must support planned and unplanned departures.

Departure reasons may include:

- End of employment.
- Resignation or dismissal.
- Completion of contractor engagement.
- Project transfer.
- Transfer to another camp.
- Leave or temporary absence.
- Personal departure.
- Emergency evacuation.
- Other authorised reasons.

A departure record should include:

- Occupant.
- Accommodation unit.
- Planned departure date.
- Actual departure date.
- Reason or category.
- Person confirming departure.
- Return of keys or access items, where applicable.
- Room or unit condition.
- Cleaning requirement.
- Outstanding issues.
- New accommodation arrangement, if transferred.

Departure from accommodation must not automatically change an employee's employment status.

Employment and accommodation records remain separate.

### 12.1 Vacating and releasing accommodation

A room or bed must not automatically become available simply because the expected departure date has passed.

Where appropriate, the system should require confirmation that:

- The occupant has left.
- Personal belongings have been removed.
- Keys or access items have been returned.
- The room has been inspected.
- Cleaning has been completed.
- Maintenance issues have been recorded.
- The accommodation is ready for another occupant.

The level of checking should be proportionate to the accommodation type.

## 13. Transfers between accommodation units

The system must support transfers between:

- Rooms.
- Buildings.
- Camps.
- Company residential locations.
- Temporary and permanent accommodation arrangements.

A transfer should record:

- Occupant.
- Previous accommodation.
- New accommodation.
- Transfer date.
- Reason.
- Authorising person.
- Condition or handover information where relevant.
- Completion status.

The previous assignment must be closed without deleting its history.

The new assignment must have its own record.

Where an employee moves between camps, the system should link the transfer to relevant workforce and transport records where appropriate.

## 14. Temporary absence

An occupant may temporarily leave company accommodation without ending the accommodation assignment.

Examples include:

- Approved leave.
- Temporary project work elsewhere.
- Business travel.
- Hospital attendance.
- Short-term transfer.
- Other authorised absence.

The system should distinguish temporary absence from departure.

Where operationally useful, the record may include:

- Person.
- Accommodation unit.
- Expected absence period.
- Actual return date.
- Reason category.
- Person recording the absence.

Temporary absence must not automatically release the bed or room for another occupant.

If management reallocates the accommodation during the absence, the original assignment must be closed or amended through a recorded decision.

## 15. Accommodation reservations

The system should support reservations for expected occupants.

Reservations may be used for:

- Incoming employees.
- Returning employees.
- Contractors.
- Visitors.
- Specialists.
- Management visits.
- Emergency accommodation.

A reservation should include:

- Person or expected occupant category.
- Accommodation requirement.
- Expected arrival.
- Expected departure.
- Reserved unit or capacity.
- Responsible person.
- Reservation status.
- Approval where required.

The initial proposed reservation statuses are:

- Requested.
- Awaiting approval.
- Approved.
- Reserved.
- Confirmed.
- Occupied.
- Cancelled.
- Expired.

A reservation must not be counted as confirmed occupancy.

The system should identify reservations that overlap or exceed available capacity.

Expired reservations should be reviewed and released rather than remaining indefinitely.

## 16. Allocation authority and priorities

The General Managers retain authority over accommodation policy and exceptional allocation decisions.

Allocation decisions should consider:

- Operational requirements.
- Project assignments.
- Availability.
- Accommodation capacity.
- Duration of stay.
- Relevant safety and welfare requirements.
- Practical camp arrangements.

Authorised personnel may administer routine allocations within delegated responsibilities.

The system should record who approved or changed an allocation.

It must not automatically decide that one employee has priority over another based solely on job title or department.

### 16.1 Accommodation changes requested by occupants

Employees and other occupants should have a practical way to report accommodation problems or request a change.

Examples include:

- Room defects.
- Uncomfortable or unsuitable arrangements.
- Noise or disturbance.
- Cleaning concerns.
- Plumbing or electrical problems.
- Conflict with another occupant.
- Privacy concerns.
- Other welfare or operational issues.

Requests should be recorded and referred to the appropriate responsible person.

The system must distinguish a request from an approved accommodation change.

## 17. Accommodation handover

Where responsibility for a room, building or accommodation area changes, the system should support an administrative handover.

A handover may record:

- Accommodation unit.
- Outgoing responsible person.
- Incoming responsible person.
- Date and time.
- Occupancy information.
- Keys and access items.
- Known defects.
- Cleaning status.
- Outstanding work.
- Supporting photographs.
- Acknowledgement by the receiving person.

Handover records should preserve accountability without creating unnecessary paperwork for routine changes.

**End of Part 2 of 4**
# Part 3 — Accommodation Condition, Housekeeping, Services and Maintenance

## 18. Accommodation condition

The system should maintain an operational record of the condition of accommodation units.

The record should help management identify rooms or buildings that are:

- Suitable for occupation.
- In need of cleaning.
- In need of routine maintenance.
- Restricted for specific reasons.
- Temporarily unsuitable.
- Out of service.

The accommodation record should not duplicate the technical building and infrastructure records in DM-009.

Instead, it should reference the relevant facility and maintenance information.

### 18.1 Condition assessments

An accommodation condition assessment may include:

- Accommodation unit.
- Assessment date.
- Person conducting the assessment.
- General condition.
- Cleanliness.
- Furniture and fittings.
- Bedding condition.
- Ventilation.
- Lighting.
- Water and sanitation.
- Electrical safety concerns.
- Visible damage.
- Photographs.
- Required action.
- Follow-up status.

The level of inspection should reflect the type of accommodation and actual operational needs.

## 19. Room inspections

The system should support inspections when necessary, including:

- Before a new occupant arrives.
- After an occupant leaves.
- Following a reported problem.
- During routine accommodation reviews.
- After maintenance or repairs.
- When a safety or welfare concern is raised.

An inspection record should identify the person conducting it, the date, the accommodation unit and the findings.

Where an issue is found, the inspection should generate or link to the appropriate maintenance, cleaning or incident record.

The system must not require intrusive inspections without an appropriate company policy and legitimate operational reason.

Access to occupied private rooms must respect applicable privacy requirements and company rules.

## 20. Cleaning and housekeeping

The system should support practical coordination of accommodation cleaning.

Cleaning activities may include:

- Room cleaning.
- Shared bathroom cleaning.
- Kitchen and dining-area cleaning.
- Common-area cleaning.
- Waste removal.
- Bedding changes.
- Laundry.
- Preparation of vacant rooms.
- Cleaning after maintenance work.

A cleaning task may be linked to:

- Accommodation unit.
- Cleaning team or responsible person.
- Planned date.
- Completion date.
- Required standard.
- Status.
- Reported problem.
- Supporting photograph where useful.

The system should distinguish cleaning completed from cleaning merely scheduled.

Routine housekeeping should not require excessive reporting.

### 20.1 Room readiness

Before assigning an accommodation unit to a new occupant, the system should be able to show whether the unit is ready.

Readiness may depend on:

- Occupant departure.
- Cleaning.
- Linen and bedding.
- Maintenance completion.
- Safety clearance where necessary.
- Availability of required furniture or equipment.

A room awaiting one of these activities should not be represented as fully ready.

## 21. Bedding, linen and room equipment

The system should support basic records for items supplied as part of accommodation.

Examples include:

- Beds and mattresses.
- Pillows.
- Blankets.
- Sheets.
- Mosquito nets.
- Wardrobes.
- Chairs.
- Desks.
- Fans.
- Lighting.
- Other standard room equipment.

The system should link to inventory records in DM-005 where items are managed as stock or reusable assets.

Not every low-value item requires an individual asset record.

The company should be able to manage standard room equipment through simple accommodation checklists where appropriate.

### 21.1 Linen management

Where linen is centrally managed, the system may record:

- Linen type.
- Quantity issued.
- Quantity returned.
- Replacement requirement.
- Cleaning or laundry status.
- Responsible person.
- Relevant accommodation unit.

The system should avoid creating a detailed laundry tracking system unless operational requirements justify it.

## 22. Water, sanitation and essential services

Accommodation suitability depends on access to essential services.

The system should support reporting and monitoring of relevant problems, including:

- Water supply interruptions.
- Drinking-water availability.
- Toilets and sanitation.
- Showers and washing facilities.
- Drainage problems.
- Electrical supply.
- Lighting.
- Ventilation.
- Waste collection.
- Other essential residential services.

The physical infrastructure and technical maintenance records remain in DM-009.

Accommodation records should identify which units or occupants are affected.

Where a service interruption makes accommodation unsuitable, the unit should be marked restricted or unavailable as appropriate.

### 22.1 Service interruptions

A service interruption record should include:

- Affected accommodation.
- Service affected.
- Start time or discovery time.
- Reported by.
- Description.
- Number of occupants affected, where known.
- Immediate measures.
- Expected restoration.
- Actual restoration.
- Responsible maintenance or facilities team.

The system should support management decisions about temporary relocation where necessary.

## 23. Maintenance and repair coordination

Accommodation defects must link to the maintenance and facilities processes in DM-009.

Examples include:

- Leaking roofs.
- Damaged doors or windows.
- Plumbing defects.
- Electrical faults.
- Damaged furniture.
- Broken fittings.
- Ventilation problems.
- Structural damage.
- Sanitation problems.

An accommodation issue should include:

- Accommodation unit.
- Description.
- Reported date.
- Person reporting.
- Priority.
- Photographs where useful.
- Safety or occupancy implications.
- Related maintenance record.
- Current status.

The accommodation module should show whether a reported defect affects occupancy.

It must not create a separate technical repair history.

### 23.1 Maintenance priority

Maintenance priority should reflect operational and safety consequences.

Examples:

- Critical: immediate danger or serious loss of essential services.
- High: accommodation cannot safely or reasonably be occupied.
- Normal: defect requiring planned attention.
- Low: minor improvement or cosmetic issue.

Priority categories should be configurable.

A critical issue should be escalated to the appropriate management or safety personnel.

The system must not automatically downgrade an unresolved issue simply because it has been open for a long time.

## 24. Safety and welfare

Accommodation management must support safe and reasonable residential conditions.

Relevant concerns may include:

- Fire safety.
- Electrical hazards.
- Unsafe structures.
- Water contamination.
- Sanitation failures.
- Pest problems.
- Security concerns.
- Overcrowding.
- Severe weather damage.
- Other health or welfare concerns.

Safety incidents must link to DM-008.

Medical and personal health information must remain within the restricted medical and health-management permissions established elsewhere.

The accommodation module should record only the operational information necessary to manage the accommodation issue.

### 24.1 Immediate restrictions

Where an accommodation unit is unsafe, authorised personnel must be able to mark it restricted or unavailable immediately.

The system should record:

- Person imposing the restriction.
- Date and time.
- Reason.
- Affected unit.
- Immediate action.
- Management notification.
- Conditions for restoring availability.

The system must not require a lengthy administrative approval process before an immediate safety restriction can be applied.

Restoring the unit to normal availability should require appropriate confirmation.

## 25. Visitors and contractor accommodation

The system should support temporary accommodation for visitors, contractors and external specialists.

Relevant records may include:

- Person or organisation.
- Purpose of visit.
- Responsible company contact.
- Expected arrival.
- Expected departure.
- Accommodation assignment.
- Access arrangements.
- Relevant restrictions.
- Actual arrival and departure.

Visitor and contractor accommodation must remain distinguishable from permanent employee accommodation.

The system should not create unnecessary employee records for short-term visitors.

Where an external person is engaged for a longer period, their identity and engagement should link to the appropriate contractor records.

### 25.1 Visitor privacy and access

Visitor information should be available only to personnel who require it for operational or administrative purposes.

Personal details must not be exposed through general accommodation dashboards.

Visitor accommodation records should be retained according to the company's records-retention rules.

## 26. Accommodation costs

Where accommodation costs are relevant, the system should support links to financial records in DM-011.

Possible costs include:

- Accommodation construction or improvement.
- Repairs and maintenance.
- Furniture and equipment.
- Cleaning supplies.
- Linen and bedding.
- Water and electricity.
- Waste management.
- External accommodation.
- Other residential operating expenses.

The system should distinguish costs relating to physical facilities from costs associated with individual occupants.

Where costs are shared between camps, projects or departments, allocation should follow approved financial rules.

The accommodation module must not independently create duplicate financial transactions.

**End of Part 3 of 4**
# Part 4 — Governance, Data Relationships, Reporting and Implementation

## 27. Management authority and responsibilities

The General Managers retain overall authority for company accommodation policy and significant accommodation decisions.

Their responsibilities include:

- Establishing accommodation policies.
- Approving exceptional accommodation arrangements.
- Resolving allocation conflicts.
- Authorising occupancy exceptions.
- Deciding significant accommodation changes.
- Approving major improvements or expenditure.
- Reviewing serious accommodation and welfare concerns.
- Establishing delegated authority.
- Deciding whether accommodation must be restricted or closed.

Both General Managers must have full company-wide access to accommodation records.

### 27.1 Camp and site responsibilities

Authorised personnel at each camp may administer routine accommodation activities within their delegated responsibilities.

These activities may include:

- Recording arrivals and departures.
- Maintaining occupancy information.
- Coordinating cleaning.
- Reporting defects.
- Arranging routine inspections.
- Recording room condition.
- Reporting service interruptions.
- Preparing accommodation for incoming personnel.

The system must allow responsibilities to be assigned to actual personnel rather than assuming every camp has the same administrative structure.

### 27.2 Team Leaders and Team Clerks

Team Leaders may identify accommodation requirements arising from project or workforce operations.

They may recommend arrangements and report problems affecting their teams.

Team Clerks may coordinate administrative information for assigned projects or missions, including expected arrivals, transfers and departures.

Neither role automatically receives authority to make exceptional accommodation decisions.

### 27.3 Maintenance and housekeeping personnel

Maintenance personnel work through the facilities and maintenance processes defined in DM-009.

Cleaning and housekeeping personnel should receive only the information necessary to perform their assigned tasks.

They should not automatically have access to employee personal records or unrelated accommodation information.

## 28. Accommodation policies and configuration

Accommodation rules should be configurable rather than permanently hardcoded.

Possible configuration items include:

- Accommodation categories.
- Maximum authorised occupancy.
- Allocation priorities.
- Reservation rules.
- Arrival and departure procedures.
- Inspection requirements.
- Cleaning standards.
- Room readiness requirements.
- Visitor arrangements.
- Temporary accommodation rules.
- Access and privacy restrictions.

Policy changes must be recorded with:

- Previous value or rule.
- New value or rule.
- Effective date.
- Person authorising the change.
- Reason.
- Relevant approval.

Changes to accommodation policy must not silently rewrite historical assignments or occupancy records.

## 29. Data relationships with other models

DM-022 must integrate with existing data models and reuse authoritative records.

| Related model | Relationship |
|---|---|
| DM-001 — Core Data Model | Company, camps, sites, buildings and locations |
| DM-002 — Employee and Employment | Employee identity and employment status |
| DM-003 — Projects and Work Assignments | Accommodation requirements arising from projects |
| DM-005 — Inventory and Stock Management | Furniture, bedding, linen and accommodation supplies |
| DM-006 — Purchasing, Suppliers and Deliveries | Procurement of accommodation supplies and services |
| DM-008 — Health, Safety and Incident Management | Residential safety incidents and welfare concerns |
| DM-009 — Facilities and Camp Infrastructure | Buildings, utilities, infrastructure and maintenance |
| DM-010 — Communications, Instructions and Reporting | Accommodation instructions and operational reports |
| DM-011 — Financial Management and Accounting | Accommodation expenditure and cost allocation |
| DM-014 — Documents, Attachments and Records | Inspections, photographs and supporting documents |
| DM-015 — Notifications, Alerts and Events | Arrivals, departures, availability and maintenance alerts |
| DM-016 — User Accounts, Roles and Permissions | Access control and accountability |
| DM-017 — System Configuration and Business Rules | Accommodation categories, policies and configurable rules |
| DM-019 — Workforce Planning and Resource Availability | Workforce accommodation requirements |
| DM-020 — Operational Scheduling and Task Management | Cleaning, inspections and accommodation-related tasks |
| DM-021 — Transport, Fleet Operations and Journey Management | Personnel arrivals, departures and transfers |

Additional relationships may be introduced as the platform develops.

## 30. Reporting and management dashboards

Management should have access to accommodation information through a clear operational dashboard.

Useful information includes:

- Total accommodation capacity.
- Authorised usable capacity.
- Current occupancy.
- Available places.
- Reserved places.
- Expected arrivals.
- Expected departures.
- Occupancy by camp and building.
- Rooms unavailable or restricted.
- Cleaning and room-readiness status.
- Outstanding maintenance issues.
- Essential service interruptions.
- Accommodation requests awaiting decisions.
- Occupancy exceptions.

Reports should support filtering by:

- Camp.
- Site or building.
- Accommodation category.
- Occupant category.
- Occupancy status.
- Project or department.
- Date range.
- Maintenance or readiness status.

### 30.1 Capacity planning

The system should help management compare accommodation capacity with expected workforce requirements.

This may use information from:

- Current employee records.
- Planned recruitment.
- Project workforce plans.
- Contractor engagements.
- Expected personnel transfers.
- Temporary specialist requirements.

The system should identify potential shortages early enough for management to consider alternatives.

It must not assume that every employee requires accommodation or that every planned position represents a confirmed arrival.

### 30.2 Privacy in reports

General accommodation reports should avoid unnecessary personal details.

Reports intended for operational planning may show occupancy totals and availability without exposing private information.

Detailed occupant information must remain subject to role-based access.

## 31. Audit history and record retention

Accommodation records must preserve their history.

The system should retain:

- Accommodation unit creation and changes.
- Authorised capacity changes.
- Occupancy assignments.
- Reservations.
- Arrivals and departures.
- Transfers.
- Temporary absences.
- Room inspections.
- Cleaning records where required.
- Maintenance references.
- Restrictions and restoration.
- Allocation decisions.
- Policy changes.
- User actions and timestamps.

Corrections must preserve the original information and record who made the correction, when and why.

Historical occupancy reports must remain possible even after employees leave the company or accommodation units are decommissioned.

Accommodation records must not be deleted merely because a person has departed.

Retention periods and any lawful deletion requirements should be configurable and reviewed against applicable company policy and law.

## 32. Offline operation and synchronisation

Accommodation administration must remain usable when the central server or internet connection is unavailable.

Authorised devices should be able to:

- View relevant accommodation information.
- Record arrivals and departures.
- Record transfers.
- Update occupancy information.
- Report cleaning or maintenance issues.
- Capture photographs.
- Record inspections.
- Queue changes for later synchronisation.

Each record must preserve:

- Originating device.
- User identity.
- Actual event date and time where known.
- Recording date and time.
- Synchronisation status.

When connectivity returns, records must synchronise without duplication or silent overwriting.

Conflicts involving occupancy, room allocation or authorised capacity must be identified for resolution.

For example, two offline devices must not silently confirm the same bed for two different occupants.

The system must distinguish an event that occurred offline from the later time it reached the central database.

## 33. Notifications and alerts

The system should generate appropriate alerts for:

- Expected arrivals.
- Expected departures.
- Unconfirmed arrivals.
- Reservations approaching their start date.
- Reservations that have expired.
- Accommodation approaching capacity.
- Occupancy exceeding authorised limits.
- Rooms not ready for incoming occupants.
- Cleaning or inspection requirements.
- Serious maintenance problems.
- Essential service interruptions.
- Accommodation units placed out of service.
- Restrictions awaiting review.

Critical safety and welfare alerts must remain visible until appropriately addressed.

Routine notifications should be proportionate and should not overwhelm personnel.

A notification must not be treated as proof that the recipient has read or acknowledged the underlying information.

## 34. Privacy and access control

Accommodation information may reveal personal living arrangements and must be protected appropriately.

The system should apply role-based access.

Examples:

- General Managers have full company-wide access.
- Authorised camp administrators access relevant occupancy and accommodation records.
- Team Leaders access information necessary for their project workforce arrangements.
- Team Clerks access assigned administrative responsibilities.
- Maintenance personnel access relevant facility and defect information.
- Cleaning personnel access assigned cleaning tasks and room-readiness information.
- Accountants access relevant accommodation expenditure records.

Personal details, sensitive complaints and welfare information must not be visible to all users merely because they can access operational accommodation records.

Access to sensitive information must be auditable.

## 35. Implementation requirements

The initial implementation should provide:

1. Accommodation locations, buildings, rooms and sleeping places.
2. Configurable accommodation categories.
3. Authorised occupancy capacity.
4. Employee and external occupant references.
5. Accommodation assignments.
6. Arrivals, departures and transfers.
7. Temporary absence records.
8. Accommodation reservations.
9. Current occupancy and availability.
10. Room readiness and basic condition records.
11. Cleaning and inspection coordination.
12. Maintenance and safety issue references.
13. Basic visitor and contractor accommodation.
14. Accommodation dashboards and capacity reports.
15. Role-based access and audit history.
16. Offline data entry and synchronisation.
17. Notifications for important operational events.
18. Integration with facilities, workforce, transport and financial records.

The initial implementation should focus on accurate occupancy, practical allocation and visibility of accommodation availability.

Advanced accommodation analytics, automated room assignment and complex residential management features should remain optional until actual requirements justify them.

## 36. Open design questions

The following details should be confirmed during detailed design:

- Which camps require individual bed tracking?
- Which accommodation units should be managed at room level only?
- Who will administer routine accommodation assignments at each camp?
- What arrival and departure confirmation is practical?
- Which rooms require formal inspection before reuse?
- What cleaning and linen records are genuinely necessary?
- How should visitor and contractor accommodation be administered?
- Which occupancy restrictions require management approval?
- How should temporary absence affect reservations?
- What information should appear on camp accommodation dashboards?
- Which accommodation policies require formal approval?
- What local privacy and accommodation rules must be reflected in the system?

These decisions should be based on actual company arrangements and tested during pilot use.

## 37. Completion criteria

The DM-022 data model will be ready for detailed technical design when:

- Accommodation units and their hierarchy are clearly represented.
- Authorised capacity is distinguishable from physical capacity.
- Occupants link to authoritative identity records.
- Assignments and occupancy history are traceable.
- Arrivals, departures and transfers are supported.
- Temporary absence is distinguishable from departure.
- Reservations do not create false occupancy.
- Room readiness and availability are accurately represented.
- Cleaning, inspection and maintenance responsibilities are clear.
- Safety and privacy requirements are defined.
- Management authority and delegated responsibilities are documented.
- Reports provide a reliable view of capacity and occupancy.
- Offline operation and synchronisation are supported.
- Initial implementation priorities are agreed.

**End of Part 4 of 4**

**End of DM-022 — Accommodation, Personnel Housing and Residential Facilities Data Model.**
