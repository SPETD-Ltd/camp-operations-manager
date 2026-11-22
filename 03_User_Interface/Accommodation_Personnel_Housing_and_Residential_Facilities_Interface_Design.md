# UI-013 — Accommodation, Personnel Housing and Residential Facilities Interface Design

**Document ID:** UI-013  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Document type:** User Interface Design Specification  
**Scope:** Accommodation registers, residential facilities, personnel housing, room allocation, occupancy and accommodation availability.

# Part 1 — Accommodation Overview, Residential Facilities and Occupancy

## 1. Purpose

This document defines the user interface requirements for managing company accommodation and residential facilities.

The interface should provide a clear overview of available accommodation, occupied rooms, residents, facility condition and outstanding accommodation issues.

It should support practical administration without introducing unnecessary paperwork or complicated procedures.

The design must integrate with the common employee, facilities, maintenance, security and reporting functions.

## 2. Design principles

The accommodation interface should follow these principles:

- Simple and practical operation.
- Clear identification of buildings, units and rooms.
- Reliable occupancy information.
- Easy recording of arrivals, departures and transfers.
- Clear distinction between available, occupied and unavailable accommodation.
- Photographs and supporting documents where useful.
- Appropriate privacy for personal information.
- Consistent operation across desktop and mobile devices.
- Offline operation with later synchronisation.
- No duplication of employee identity records.

The system should be usable by authorised administrative personnel without requiring specialist technical knowledge.

## 3. Intended users

The interface may be used by:

- General Managers.
- Authorised accommodation administrators.
- Camp administrative personnel.
- Team Clerks where accommodation arrangements concern their assigned personnel.
- Facilities maintenance personnel.
- Security personnel with appropriately limited access.

Access should be determined by responsibilities rather than job title alone.

## 4. Accommodation dashboard

The accommodation dashboard should provide an overview of residential accommodation across the company.

It should display:

- Registered accommodation buildings.
- Total registered rooms or units.
- Occupied accommodation.
- Available accommodation.
- Temporarily unavailable accommodation.
- Rooms awaiting inspection or preparation.
- Outstanding maintenance issues.
- Upcoming planned arrivals and departures, where recorded.
- Accommodation allocation issues requiring attention.

The dashboard should allow filtering by:

- Camp or site.
- Building.
- Accommodation type.
- Occupancy status.
- Resident category.
- Date or reporting period.

Both General Managers should be able to see company-wide accommodation information.

Critical maintenance or safety restrictions should remain visible even when ordinary dashboard filters are applied.

## 5. Accommodation register

The system should maintain a central register of company accommodation facilities.

Each registered facility should have a unique identifier.

The register should support:

- Building name or reference.
- Camp or site.
- Physical location.
- Accommodation type.
- Number of units or rooms.
- General condition.
- Operational status.
- Responsible administrative contact, where applicable.
- Photographs.
- Relevant documents.
- Maintenance history.

Accommodation records should remain available when a building or unit is temporarily closed or permanently retired.

Historical occupancy and maintenance information must not be deleted when accommodation is removed from active use.

## 6. Accommodation types

The system should support different accommodation arrangements without requiring every facility to follow an identical structure.

Possible categories include:

- Individual rooms.
- Shared rooms.
- Residential houses.
- Staff accommodation blocks.
- Temporary accommodation.
- Other company-managed residential facilities.

The categories should be configurable.

The system should not assume that every camp or site has the same accommodation arrangements.

## 7. Building and unit details

Each accommodation building should have a dedicated record.

The record should contain relevant information such as:

- Building identifier.
- Building name.
- Site or camp.
- Location description.
- GPS coordinates, where verified.
- Building type.
- Number of floors, where applicable.
- Number of accommodation units.
- General condition.
- Operational status.
- Photographs.
- Construction or commissioning information, where available.
- Relevant maintenance and inspection records.

Where accommodation is divided into separate houses or units, these should be linked to the parent building or facility record.

## 8. Room register

Where a building contains individual rooms, the system should maintain a room register.

Each room should have its own reference within its building.

The room record may include:

- Room number or identifier.
- Building.
- Accommodation type.
- Intended occupancy capacity, where established.
- Current occupancy.
- Room condition.
- Available facilities.
- Maintenance restrictions.
- Photographs.
- Relevant notes.

The system should distinguish a room's physical capacity from the number of people currently assigned to it.

Occupancy limits should be configurable and based on company requirements and applicable safety requirements.

## 9. Accommodation availability

The interface should clearly distinguish accommodation availability from occupancy.

Suggested statuses include:

- Available.
- Occupied.
- Partially occupied.
- Reserved.
- Awaiting preparation.
- Under maintenance.
- Restricted.
- Out of service.

The system should not show a room as available when it has an active safety or maintenance restriction.

Where the availability of a room has not been confirmed, the system should display an appropriate uncertainty status rather than assume it is ready.

Changes to availability should be recorded in the room's history.

## 10. Occupancy management

The system should maintain an accurate record of who is assigned to each accommodation unit or room.

Occupancy records should include:

- Resident identity.
- Accommodation building.
- Room or unit.
- Allocation date.
- Expected departure date, where known.
- Actual departure date.
- Allocation status.
- Responsible person recording the allocation.
- Relevant notes.

Resident identity should link to the central employee or authorised external-person record.

The system must not create duplicate employee records simply because an employee receives accommodation.

## 11. Accommodation allocation

Authorised personnel should be able to allocate accommodation to an individual.

The allocation process should allow the administrator to:

1. Find the person.
2. View suitable available accommodation.
3. Select the building and room.
4. Record the allocation date.
5. Record an expected end date where known.
6. Confirm the allocation.
7. Preserve the allocation history.

The system should warn about:

- Existing accommodation assignments.
- Room capacity conflicts.
- Active restrictions.
- Maintenance-related unavailability.
- Conflicting reservations.

The system should not automatically decide accommodation assignments without authorised human review.

## 12. Shared accommodation

The system should support rooms occupied by more than one person where this arrangement is permitted.

Each resident should have an individual occupancy record linked to the same room.

The interface should display:

- Room capacity.
- Current occupants.
- Remaining capacity.
- Allocation history.
- Relevant restrictions.

Removing one resident should not close the occupancy record of other residents.

The system should prevent accidental allocation beyond the established room capacity unless an authorised exception process is explicitly configured.

## 13. Resident information

The accommodation interface should display only the personal information necessary for accommodation administration.

Relevant information may include:

- Name.
- Company ID or other authorised identifier.
- Employment or external-person status.
- Camp or site assignment.
- Accommodation allocation.
- Emergency contact reference, where access is authorised.

The full employee record should remain in the central employee module.

Sensitive personal and medical information should not be exposed through ordinary accommodation screens.

Where a medical or safety-related accommodation requirement is necessary, the interface should display only the approved practical restriction or arrangement, not confidential clinical details.

## 14. Accommodation allocation history

The system should preserve the history of accommodation assignments.

It should record:

- Previous room or unit.
- New room or unit.
- Allocation date.
- Departure date.
- Person authorising or recording the change.
- Reason, where supplied.

This history should remain available even after an employee leaves the company or an accommodation building is retired.

Corrections should preserve the original record and identify the person making the correction.

## 15. Acceptance criteria

The first part of the accommodation interface should be tested to confirm that:

- Accommodation facilities can be registered.
- Buildings and rooms can be represented separately.
- Accommodation types are configurable.
- Room capacity can be recorded.
- Availability and occupancy are clearly distinguished.
- Occupancy information can be reviewed by building and room.
- Residents link to existing identity records.
- Accommodation can be allocated and reassigned.
- Shared accommodation is supported.
- Capacity conflicts and restrictions generate warnings.
- Historical allocations remain available.
- Personal information is protected by role-based permissions.
- The dashboard provides a useful company-wide overview.

**End of Part 1 of 4.**
# Part 2 — Resident Movements, Check-in, Check-out and Accommodation Administration

## 16. Purpose

This section defines the interface requirements for managing resident arrivals, departures, room changes and day-to-day accommodation administration.

The objective is to maintain accurate occupancy records and make accommodation movements straightforward to administer.

The interface should avoid unnecessary paperwork while preserving a reliable history of who occupied each room and when.

## 17. Arrival planning

The system should support advance recording of expected arrivals.

An arrival record may include:

- Person expected to arrive.
- Expected arrival date.
- Expected departure date, where known.
- Camp or site.
- Accommodation requirement.
- Planned building and room, where available.
- Requesting or responsible person.
- Relevant arrangements or instructions.

Expected arrivals should be distinguishable from confirmed residents.

A planned allocation must not automatically become an occupied room before arrival is confirmed.

## 18. Check-in

The check-in interface should allow an authorised administrator to confirm that a person has arrived and taken up accommodation.

The check-in process should:

1. Identify the resident.
2. Confirm the allocated accommodation.
3. Record the actual arrival date and time.
4. Confirm the room assignment.
5. Record any relevant initial condition or handover information.
6. Confirm the occupancy record.

The system should update the room's occupancy status.

If the person arrives without a prior reservation, an authorised administrator should be able to create the allocation during check-in, subject to availability and capacity checks.

## 19. Check-out

The check-out interface should allow an authorised administrator to record a resident's departure.

The record should include:

- Resident.
- Building and room.
- Actual departure date and time.
- Person recording the departure.
- Room condition, where inspected.
- Keys or company property returned, where applicable.
- Outstanding issues.
- Relevant photographs or notes.

The system should close the occupancy period without deleting its history.

A room should not automatically become available if it still requires inspection, cleaning, repair or other preparation.

## 20. Room preparation

The system should support a room preparation workflow between occupants.

Possible preparation statuses include:

- Awaiting inspection.
- Awaiting cleaning.
- Awaiting maintenance.
- Being prepared.
- Ready for allocation.
- Restricted.

The exact workflow should be configurable according to actual company practice.

The interface should identify the person responsible for each outstanding preparation task.

A room should be marked ready only when the required preparation has been confirmed.

## 21. Room changes and transfers

Authorised personnel should be able to transfer a resident from one room or building to another.

The transfer should record:

- Resident.
- Previous accommodation.
- New accommodation.
- Effective date and time.
- Reason, where known.
- Person authorising the transfer.
- Person recording the change.

The system should close the previous occupancy period and create a new one.

It must preserve both records.

Capacity and availability checks should apply to the new allocation.

## 22. Temporary accommodation

The system should support temporary accommodation arrangements.

Examples may include:

- Short-term personnel visits.
- Temporary work assignments.
- Visitors or contractors.
- Emergency accommodation.
- Temporary relocation during maintenance.

Temporary arrangements should have an expected end date where known.

The system should identify temporary occupancy separately from normal long-term allocation.

Overdue temporary allocations should be visible for administrative review, but should not automatically terminate a person's accommodation.

## 23. Visitors and external personnel

The accommodation interface should support authorised accommodation for visitors and external personnel where applicable.

The resident identity should link to the appropriate visitor, contractor or external-person record.

The system should record:

- Person's identity.
- Organisation, where relevant.
- Purpose of stay.
- Responsible company contact.
- Accommodation allocation.
- Arrival date.
- Expected departure.
- Actual departure.

Visitor and contractor accommodation records should remain distinguishable from employee accommodation.

Access to visitor information should follow the visitor management and security permissions.

## 24. Absence and temporary room vacancy

The system should distinguish a person's temporary absence from the end of an accommodation allocation.

For example, a resident may temporarily leave a camp while retaining their room assignment.

The interface should support an optional absence record where this is operationally useful.

It should not automatically mark accommodation available merely because the resident has not been physically present for a period.

Any decision to release a room should be recorded by an authorised person.

## 25. Keys and access items

Where company accommodation uses physical keys or other access items, the system may support their allocation and return.

A record may include:

- Key or access-item identifier.
- Associated building or room.
- Person receiving it.
- Issue date.
- Return date.
- Condition.
- Missing or damaged status.
- Person recording the transaction.

The system should not assume that all facilities use numbered keys or electronic access systems.

Key records should link to the relevant accommodation and person records.

## 26. Accommodation rules and information

The interface may provide authorised accommodation information to residents.

Examples include:

- Building or room identification.
- Shared facility information.
- Relevant safety instructions.
- Emergency contact information.
- Maintenance reporting instructions.
- Applicable accommodation rules.

Information should be presented in clear language and, where useful, supported by photographs or simple illustrations.

Important safety information should remain visible.

Translated material should be reviewed by competent human translators, particularly where safety is involved.

## 27. Resident requests and complaints

The system should allow residents or authorised representatives to report accommodation issues.

Examples include:

- Water or sanitation problems.
- Electrical faults.
- Damaged furniture.
- Leaking roofs.
- Broken doors or windows.
- Cleaning concerns.
- Room condition problems.
- Other facility issues.

Reports should support:

- Building and room.
- Reporter.
- Date and time.
- Description.
- Photograph or voice message.
- Priority.
- Immediate action, if any.

The report should link to the Facilities and Maintenance workflow.

The accommodation interface should display the current status without duplicating the maintenance record.

## 28. Room inspections

The system should support inspections at appropriate times, such as:

- Before a new allocation.
- At check-out.
- Following a reported problem.
- During scheduled facility inspections.
- After maintenance work.

Inspection records should identify:

- Room.
- Inspector.
- Date and time.
- General condition.
- Relevant defects.
- Photographs.
- Required follow-up.

Inspection checklists should be configurable.

The system should not impose an unnecessarily lengthy inspection for every ordinary room movement.

## 29. Occupancy conflicts and administrative warnings

The system should identify potential problems, including:

- More residents than the established room capacity.
- Two active allocations for the same person.
- Conflicting occupancy periods.
- A resident assigned to a restricted room.
- A room allocated while preparation remains incomplete.
- An overdue temporary allocation.
- A departure not yet confirmed.
- An outstanding room inspection.

Warnings should explain the issue and identify the affected record.

The system should allow authorised personnel to correct mistakes while preserving the audit history.

## 30. Acceptance criteria

The resident movement and administration interface should be tested to confirm that:

- Expected arrivals can be recorded.
- Planned and confirmed occupancy remain distinct.
- Check-in and check-out are straightforward.
- Actual arrival and departure times are retained.
- Rooms can be prepared between occupants.
- Room transfers preserve historical allocations.
- Temporary accommodation is supported.
- Visitors and contractors can be distinguished from employees.
- Temporary absence does not automatically release a room.
- Keys and access items can be recorded where applicable.
- Accommodation information can be provided to residents.
- Issues can be reported and linked to maintenance.
- Room inspections can be recorded.
- Capacity and allocation conflicts generate useful warnings.
- All important occupancy changes remain auditable.

**End of Part 2 of 4.**
# Part 3 — Accommodation Maintenance, Facilities, Utilities and Safety

## 31. Purpose

This section defines the interface requirements for accommodation-related maintenance, facility condition, utilities and residential safety.

The accommodation interface should make it easy to identify problems, report them and follow their resolution.

It should work together with the central Facilities, Maintenance and Health and Safety modules rather than create separate records for the same issue.

## 32. Accommodation condition overview

The accommodation dashboard should provide a summary of the physical condition of registered residential facilities.

Information may include:

- Buildings in normal service.
- Buildings requiring maintenance.
- Rooms under repair.
- Rooms restricted from occupancy.
- Outstanding defects.
- Water and sanitation issues.
- Electrical and power issues.
- Outstanding safety concerns.
- Recently completed maintenance.

The dashboard should distinguish confirmed facility conditions from unverified reports.

A reported defect should not automatically be treated as a confirmed engineering assessment.

## 33. Maintenance reporting

Authorised personnel should be able to report accommodation maintenance problems directly from the relevant building, unit or room record.

A maintenance report should support:

- Building or room identification.
- Reporter.
- Date and time.
- Problem description.
- Photograph.
- Voice report.
- Immediate action taken.
- Operational impact.
- Priority or urgency.

Reports should link to the central maintenance workflow.

The system should preserve the original report even if the maintenance description is later clarified.

## 34. Maintenance status

The accommodation interface should display maintenance progress.

Suggested statuses include:

- Reported.
- Awaiting assessment.
- Approved for work.
- Scheduled.
- In progress.
- Awaiting materials.
- Awaiting external contractor.
- Completed.
- Verified.
- Closed.

The exact workflow should follow the common maintenance model.

A maintenance task should identify its responsible person or team.

Where work affects room availability, the accommodation status should reflect the restriction.

## 35. Building and room restrictions

The system should allow authorised personnel to restrict accommodation when a condition makes it unsuitable for use.

Examples may include:

- Serious structural damage.
- Unsafe electrical installation.
- Unsafe sanitation.
- Significant water damage.
- Fire or other serious safety concern.
- Other conditions requiring temporary closure.

The restriction should identify:

- Affected building or room.
- Reason.
- Date and time.
- Person imposing the restriction.
- Required corrective action.
- Conditions for release.

A restriction must remain visible until an authorised person confirms that the accommodation can safely return to service.

An ordinary occupancy update must not override an active restriction.

## 36. Water and sanitation

Accommodation records should allow authorised users to view relevant water and sanitation information.

This may include:

- Water supply availability.
- Reported interruptions.
- Storage or distribution problems.
- Toilets and bathroom condition.
- Drainage and sanitation defects.
- Maintenance history.

Detailed water infrastructure records should remain in the central Facilities module.

The accommodation interface should display the information relevant to residents and room availability.

The system should not assume that facilities under construction or not yet commissioned are operational.

## 37. Electricity and power

The interface should support recording accommodation-related electricity and power issues.

Examples include:

- Power interruptions.
- Faulty wiring or fittings.
- Lighting problems.
- Damaged electrical outlets.
- Generator or distribution problems affecting residential buildings.

Reports should link to the relevant facility and maintenance records.

Electrical safety warnings should be prominent.

Only authorised and suitably qualified personnel should confirm technical repairs and return unsafe installations to service.

## 38. Shared residential facilities

Where buildings include shared facilities, the system should allow these to be registered separately.

Examples may include:

- Shared bathrooms.
- Kitchens.
- Laundry areas.
- Common rooms.
- Storage areas.
- Outdoor residential areas.

Each shared facility should have a location, condition and operational status.

Problems affecting several rooms should be recorded against the shared facility rather than duplicated as unrelated room defects.

The system should allow the affected rooms and residents to be identified where necessary.

## 39. Furniture and accommodation equipment

The system may support a record of company-provided accommodation furniture and equipment.

Examples include:

- Beds.
- Mattresses.
- Wardrobes.
- Tables.
- Chairs.
- Fans.
- Refrigerators.
- Other supplied equipment.

Where items are individually managed assets, they should link to the central inventory or equipment register.

The accommodation interface should not create duplicate asset records.

It may display the equipment associated with a room and allow authorised personnel to report missing or damaged items.

## 40. Cleaning and general condition

The interface should support recording room or shared-facility cleaning and preparation where this is part of company operations.

Records may include:

- Area inspected.
- Date.
- Person responsible.
- Condition.
- Required action.
- Completion confirmation.

The workflow should remain configurable.

The system should not impose a detailed cleaning schedule or staffing arrangement without an established company procedure.

## 41. Fire and emergency safety

Accommodation records should provide access to relevant emergency and safety information.

This may include:

- Emergency assembly information.
- Fire safety equipment locations.
- Emergency exits.
- Relevant evacuation instructions.
- Emergency contact details.
- Reported fire safety defects.

Safety information should be accessible without requiring users to navigate several administrative screens.

The system should distinguish verified emergency arrangements from proposed or incomplete plans.

Any changes to emergency arrangements should be recorded and communicated to affected personnel.

## 42. Accommodation incidents

Incidents occurring in residential facilities should link to the central Health, Safety and Incident Management module.

Examples include:

- Fire.
- Electrical incident.
- Water or sanitation incident.
- Structural damage.
- Injury in a residential area.
- Security-related incident.
- Other significant facility event.

The accommodation interface should provide a simple way to start a report.

Incident investigation, corrective actions and confidential information should remain managed under the central safety workflow and its permissions.

## 43. Environmental and weather-related damage

The system should support reporting accommodation damage caused by environmental conditions.

Examples include:

- Heavy rain.
- Flooding.
- Strong winds.
- Fallen trees.
- Erosion.
- Water ingress.
- Other weather-related damage.

Reports should include photographs and the affected building or room.

Where a condition makes accommodation unsafe, authorised personnel should be able to restrict occupancy immediately.

The system should link related reports to facilities maintenance and any relevant emergency or site-management records.

## 44. Contractor and external maintenance work

Where external contractors perform accommodation maintenance, the system should record the relevant work.

Information may include:

- Contractor or service provider.
- Building or room.
- Work description.
- Engagement or work reference.
- Date.
- Materials or parts.
- Cost where available.
- Supporting invoice or report.
- Completion status.

External work should remain linked to the same facility maintenance history as internal work.

Financial approval and payment should remain within the appropriate purchasing and financial workflows.

## 45. Acceptance criteria

The maintenance, facilities and safety interface should be tested to confirm that:

- Accommodation defects can be reported from the relevant facility record.
- Reports support photographs and voice descriptions.
- Maintenance status is visible.
- Accommodation restrictions can be imposed and recorded.
- Active restrictions cannot be casually overridden.
- Water and sanitation problems are visible.
- Electricity and power defects can be reported.
- Shared facilities can be registered separately.
- Furniture and equipment link to central asset records.
- Cleaning and room preparation records are supported where required.
- Emergency and fire safety information is accessible.
- Accommodation incidents link to the central safety module.
- Environmental damage can be reported and followed up.
- External contractor work remains part of the facility history.
- Completed work and restrictions are auditable.

**End of Part 3 of 4.**
# Part 4 — Permissions, Reporting, Offline Operation and Acceptance

## 46. Purpose

This section defines access permissions, accommodation reporting, offline operation, audit history and final acceptance requirements.

The accommodation interface must provide management with reliable occupancy and facility information while protecting residents' privacy.

## 47. General Manager access

Both General Managers should have company-wide access to accommodation information.

They should be able to:

- View all registered accommodation facilities.
- Review occupancy and availability.
- Review resident allocations and transfers.
- Review planned arrivals and departures.
- Review room condition and restrictions.
- Review maintenance and safety issues.
- Authorise accommodation arrangements according to their authority.
- Review accommodation costs where permitted.
- Generate reports.
- Review changes and decisions.

Both General Managers should have access to the same underlying company records.

Their individual dashboard preferences must not affect their access rights.

## 48. Accommodation administrator permissions

Authorised accommodation administrators should be able to:

- Maintain accommodation registers.
- Record arrivals and departures.
- Allocate and transfer residents.
- Record room inspections.
- Manage room preparation.
- Record keys and access items where applicable.
- Report maintenance issues.
- Review accommodation availability.

They should not automatically receive access to confidential medical, payroll or unrelated employee information.

Permissions should be configurable according to actual responsibilities.

## 49. Facilities and maintenance permissions

Facilities personnel and authorised mechanics should be able to access relevant building, room and equipment information.

They should be able to:

- Review maintenance reports.
- Assess defects.
- Record inspections.
- Update maintenance progress.
- Record work completed.
- Attach supporting photographs and documents.
- Report conditions requiring accommodation restrictions.

Technical maintenance access should not automatically grant access to residents' unrelated personal information.

## 50. Resident and visitor permissions

Where a resident-facing interface is provided in the future, it should expose only relevant accommodation information.

Residents may be permitted to:

- View their assigned accommodation.
- View relevant facility information.
- Submit maintenance reports.
- View the status of their own reports.
- Access approved safety instructions.

Residents should not be able to view other occupants' personal records or modify room allocations.

Visitor information should be accessible only to authorised personnel.

## 51. Privacy and personal information

Accommodation records contain personal information and should be protected accordingly.

The interface should follow the common security and permissions architecture.

Important principles include:

- Only collect information needed for accommodation administration.
- Avoid exposing full employee records.
- Restrict access to visitor and contractor details.
- Protect emergency contact information.
- Keep confidential medical information outside ordinary accommodation screens.
- Record access to particularly sensitive information where required.
- Apply appropriate permissions to exported reports and documents.

The accommodation module should not become an alternative medical or personnel-record system.

## 52. Audit history

Important accommodation changes must be auditable.

The audit history should identify:

- Person making the change.
- Date and time.
- Record affected.
- Previous value, where applicable.
- New value.
- Reason, where required.
- Relevant approval.

This applies particularly to:

- Resident allocations.
- Check-in and check-out.
- Room transfers.
- Capacity changes.
- Availability changes.
- Restrictions.
- Inspection results.
- Maintenance closure.
- Key and access-item records.
- Building status changes.

Corrections should preserve the original record and identify the person making the correction.

## 53. Accommodation reports

The system should support practical accommodation reports for management.

Possible reports include:

**Accommodation overview**
- Registered buildings and units.
- Total rooms.
- Occupied rooms.
- Available rooms.
- Restricted rooms.
- Rooms under maintenance.

**Occupancy**
- Current residents by building.
- Occupancy by room.
- Occupancy by camp or site.
- Available capacity.
- Temporary accommodation.
- Expected arrivals and departures.

**Room history**
- Previous occupants.
- Allocation periods.
- Transfers.
- Inspection history.
- Room condition.

**Maintenance**
- Outstanding defects.
- Rooms awaiting repair.
- Maintenance history.
- Completed work.
- Contractor work.

**Accommodation administration**
- Recent arrivals.
- Recent departures.
- Room preparation status.
- Outstanding administrative issues.

Reports should respect role-based permissions and avoid unnecessary exposure of personal information.

## 54. Report presentation

Accommodation reports should follow the common reporting and PDF presentation standards defined in UI-004.

Reports should use consistent:

- Typography.
- Page layout.
- Headings.
- Tables.
- Status indicators.
- Date formats.
- Reference numbers.
- Photographic presentation.
- Page numbering.

A report should identify its reporting period and generation date.

Where relevant, it should identify who prepared or approved it.

The interface should support concise management summaries as well as detailed occupancy and facility records.

## 55. Notifications and alerts

The accommodation interface should provide relevant notifications.

Examples include:

- Expected arrival.
- Unconfirmed check-in.
- Planned departure.
- Overdue temporary accommodation.
- Room awaiting preparation.
- Room inspection required.
- New maintenance report.
- Serious facility defect.
- Accommodation restriction.
- Maintenance completion requiring verification.

Critical safety restrictions should remain visible until appropriately resolved.

Routine administrative notifications should not overwhelm users.

## 56. Offline operation

The accommodation interface must support operation without internet connectivity.

Authorised users should be able to access locally available accommodation records and create new records offline.

Supported offline activities should include, where the device has the relevant data:

- Viewing accommodation information.
- Recording arrivals and departures.
- Recording room transfers.
- Updating room condition.
- Reporting maintenance problems.
- Capturing photographs.
- Recording inspections.
- Preparing accommodation reports.

Changes should be queued for synchronisation when connectivity becomes available.

The interface must distinguish:

- Saved locally.
- Waiting to synchronise.
- Synchronising.
- Successfully synchronised.
- Synchronisation failed.
- Requires attention.

A locally saved change must not be presented as confirmed centrally until synchronisation has succeeded.

## 57. Synchronisation and conflict handling

Accommodation information may be updated from different devices.

The system should preserve:

- Original event date and time.
- User responsible for the change.
- Time received by the central server.
- Synchronisation status.

Conflicting room allocations or occupancy changes must not be silently overwritten.

For example, two offline devices must not independently allocate the same room to different residents without conflict detection.

Where a conflict requires management review, the system should clearly identify the affected records.

Safety restrictions and capacity limits must receive particular protection.

## 58. Integration with other modules

The accommodation interface should integrate with the relevant common foundation modules.

Important relationships include:

- Employee and employment records for resident identity.
- Visitor Management for external residents.
- Facilities and Camp Infrastructure for buildings and utilities.
- Machinery, Equipment and Maintenance for shared assets and maintenance work.
- Health, Safety and Incident Management for incidents and restrictions.
- User Accounts, Roles and Permissions for access control.
- Documents and Records Management for photographs, inspections and supporting documents.
- Notifications and Event Management for alerts.
- Financial Management for accommodation-related expenditure.
- Projects and Work Assignments for temporary personnel accommodation requirements.

These integrations should reuse common records and identifiers rather than create competing versions of the same information.

## 59. Testing requirements

Testing should cover normal accommodation administration and difficult field conditions.

Scenarios should include:

- Registering a building and its rooms.
- Recording room capacity.
- Allocating a resident.
- Recording check-in and check-out.
- Transferring a resident.
- Managing shared accommodation.
- Recording a temporary visitor.
- Preventing conflicting allocations.
- Recording a room inspection.
- Preparing a room between occupants.
- Reporting a maintenance defect.
- Restricting an unsafe room.
- Confirming maintenance completion.
- Reviewing occupancy and maintenance reports.
- Checking personal information permissions.
- Operating without internet connectivity.
- Synchronising after an offline period.
- Resolving conflicting occupancy updates.
- Restoring accommodation records from backup.

Testing should use realistic but fictitious data.

## 60. Final acceptance criteria

The Accommodation, Personnel Housing and Residential Facilities interface will be considered ready for acceptance when:

- Accommodation buildings, units and rooms can be registered.
- Occupancy and availability are clearly distinguished.
- Residents link to central identity records.
- Allocations, arrivals, departures and transfers are supported.
- Shared and temporary accommodation can be managed.
- Room preparation and inspection are supported.
- Capacity conflicts are detected.
- Maintenance issues link to the central facilities workflow.
- Unsafe accommodation can be restricted.
- Safety restrictions cannot be casually overridden.
- Resident information is protected by appropriate permissions.
- Management has useful occupancy and condition reports.
- Important changes have an auditable history.
- Offline operation and later synchronisation are reliable.
- The interface works consistently across supported platforms.
- Duplicate employee, visitor, facility and maintenance records are avoided.

## 61. Relationship to other project documents

This interface specification should be implemented consistently with:

- DM-002 — Employee and Employment Data Model.
- DM-009 — Facilities and Camp Infrastructure Data Model.
- DM-014 — Documents, Attachments and Records Management Data Model.
- DM-015 — Notifications, Alerts and Event Management Data Model.
- DM-016 — User Accounts, Roles and Permissions Data Model.
- DM-022 — Accommodation, Personnel Housing and Residential Facilities Data Model.
- DM-023 — Visitor Management, Site Access and Security Administration Data Model.
- UI-004 — Reports, Documents and PDF Presentation Design.
- UI-010 — Health, Safety and Incident Management Interface Design.
- UI-011 — Facilities, Camp Infrastructure and Utilities Interface Design.

Where a conflict is identified, it should be recorded for review rather than resolved through an undocumented implementation assumption.

**End of Part 4 of 4.**

**End of UI-013 — Accommodation, Personnel Housing and Residential Facilities Interface Design.**
