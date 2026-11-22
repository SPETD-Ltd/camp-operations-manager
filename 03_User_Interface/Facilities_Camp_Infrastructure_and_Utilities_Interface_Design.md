# UI-011 — Facilities, Camp Infrastructure and Utilities Interface Design

**Document ID:** UI-011  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Document type:** User Interface Design  
**Scope:** Camp facilities, buildings, infrastructure, utilities, condition monitoring and maintenance coordination

# Part 1 — Facilities Overview, Infrastructure Records and Condition Monitoring

## 1. Purpose

This document defines the user interface requirements for managing company facilities, camp infrastructure and utility services within Camp Operations Manager.

The interface should give management a reliable overview of company facilities, their condition, operational importance and outstanding maintenance requirements.

It should make it easy to find information about buildings, installations, utility systems and infrastructure assets without creating unnecessary administrative work.

## 2. Design principles

The facilities interface should follow these principles:

- Maintain one reliable record for each facility or infrastructure asset.
- Make important operational problems visible.
- Distinguish current condition from maintenance history.
- Allow photographs and simple field reports.
- Support mobile and desktop use.
- Work offline where connectivity is unavailable.
- Avoid duplicate records for the same physical asset.
- Keep responsibilities and decisions traceable.
- Allow facilities and infrastructure to grow without redesigning the system.

The interface should provide useful information without requiring personnel to become administrators or technical specialists.

## 3. Intended users

The facilities interface should support:

- General Managers.
- Team Leaders.
- Team Clerks.
- Mechanics, where equipment or technical maintenance is relevant.
- Storekeepers, where materials and supplies are involved.
- Authorised maintenance personnel.
- Other employees who need to report facility problems.

Access should reflect actual responsibilities.

Not every employee needs access to facility administration or management functions.

## 4. Main facilities dashboard

The main facilities dashboard should provide a company-wide overview.

It should display:

- Registered camps and facilities.
- Buildings and important installations.
- Current facility condition.
- Reported defects.
- Outstanding maintenance.
- Facilities temporarily unavailable.
- Important utility problems.
- Recent inspections or condition updates.
- Significant infrastructure work in progress.

The dashboard should provide direct links to the underlying facility records.

Both General Managers should have a company-wide view, with the ability to filter by camp, location, facility type and status.

## 5. Camp and facility navigation

Facilities should be organised in a clear hierarchy.

A suggested structure is:

1. Company.
2. Camp or operational site.
3. Facility or infrastructure group.
4. Individual building, installation or asset.
5. Maintenance and inspection history.

Examples include:

- Accommodation.
- Offices.
- Kitchen and dining facilities.
- Workshop.
- Warehouse.
- Water installations.
- Power installations.
- Communications infrastructure.
- Roads and access infrastructure.
- Other registered facilities.

The hierarchy should remain configurable.

A facility may belong to a camp while serving several departments or projects.

## 6. Facility register

The system should maintain a central facility register.

Each facility record should include, where applicable:

- Unique facility reference.
- Facility name.
- Facility category.
- Camp or site.
- Physical location.
- Description.
- Operational purpose.
- Current condition.
- Availability status.
- Responsible person or department.
- Photographs.
- Relevant documents.
- Date created.
- Last updated.

The register should allow authorised users to create, update and review facility records.

Facilities should not be deleted merely because they are no longer in use.

Their records should be retained with an appropriate inactive, retired or demolished status.

## 7. Facility categories

The system should support configurable categories.

Examples include:

- Accommodation.
- Administration.
- Kitchen and dining.
- Workshop.
- Warehouse.
- Medical facilities.
- Security facilities.
- Sanitation.
- Water supply.
- Electrical installations.
- Communications.
- Roads and access.
- Drainage.
- Other infrastructure.

The categories should help organise records without preventing management from registering unusual or specialised facilities.

## 8. Individual facility records

Opening a facility should display its principal information clearly.

The main view should include:

- Facility name and reference.
- Location.
- Purpose.
- Current condition.
- Availability.
- Recent photographs.
- Open maintenance issues.
- Latest inspection or condition update.
- Relevant documents.
- Maintenance history.

Important warnings should appear near the top of the record.

Users should not need to search through historical entries to discover that a facility is currently unsafe or unavailable.

## 9. Facility condition

The system should distinguish physical condition from operational availability.

Suggested condition classifications:

- Good.
- Satisfactory.
- Requires attention.
- Poor.
- Critical.
- Not assessed.

Suggested availability classifications:

- Available.
- Partially available.
- Temporarily unavailable.
- Restricted.
- Retired.

These classifications should remain separate.

For example, a building may be in satisfactory physical condition but temporarily unavailable because water or electricity is not available.

The system must not assume that an uninspected facility is in good condition.

## 10. Condition reporting

Authorised personnel should be able to report a change in facility condition.

A report should support:

- Facility identification.
- Date and time.
- Description of the problem.
- Current condition.
- Operational impact.
- Photograph.
- Voice recording.
- Reporting person.

A short field report should be sufficient to raise an issue.

Detailed technical assessment can be added later by an appropriate person.

## 11. Photographs and visual records

Photographs should be an important part of facility records.

They can show:

- Overall facility appearance.
- Existing condition.
- Damage.
- Deterioration.
- Maintenance work.
- Completed improvements.
- Changes over time.

The system should preserve original photographs and their history.

Where useful, users should be able to compare earlier and later photographs.

The system should distinguish the photograph capture date from the upload date when that information is available.

Photographs must remain linked to the correct facility record.

## 12. Facility location and maps

Facilities should be associated with their physical locations.

Location information may include:

- Camp.
- Site.
- GPS coordinates.
- Location description.
- Access route.
- Nearby landmarks.
- Photographs.
- Relevant site map.

Where coordinates are available, authorised users should be able to open the location in Google Maps for navigation.

The mapping integration should remain sufficiently abstract to allow another provider or an in-app map in the future.

Coordinates and location information should remain available offline.

## 13. Facility documents

The system should allow relevant documents to be attached to facility records.

Examples include:

- Building plans.
- Equipment manuals.
- Installation information.
- Inspection reports.
- Service records.
- Supplier documents.
- Warranty information.
- Relevant permits and certificates.

Documents should have clear names, dates and categories.

Access should follow the document and facility permissions.

The system should avoid storing multiple uncontrolled copies of the same document.

## 14. Maintenance overview

The facilities dashboard should show outstanding maintenance requirements.

It should distinguish:

- Newly reported problems.
- Acknowledged maintenance requests.
- Work assigned.
- Work in progress.
- Blocked work.
- Work awaiting verification.
- Completed work.

The system should identify the facility affected and the operational consequences.

A facility problem affecting essential camp operations should receive appropriate management attention.

## 15. Facility maintenance responsibility

The interface should allow maintenance responsibility to be assigned according to the nature of the work.

Examples include:

- Routine internal maintenance.
- Workshop assistance.
- Specialist external contractors.
- Supplier or installation support.
- Management-coordinated infrastructure work.

The system should not automatically assign every facility repair to the mechanics.

Responsibility should reflect the technical nature of the work and the company's actual capabilities.

## 16. Acceptance criteria

The first facilities interface prototype should demonstrate that:

- Management can see a company-wide facilities overview.
- Facilities can be organised by camp and category.
- Each facility has a unique record.
- Physical condition and availability are separate.
- Users can report condition changes easily.
- Photographs remain linked to the correct facility.
- Location information is accessible.
- Important facility documents can be attached.
- Outstanding maintenance is visible.
- Maintenance responsibility can be assigned appropriately.
- Inactive facilities retain their history.
- The interface works on desktop and mobile devices.
- Essential facility information remains available offline.

**End of Part 1 of 4.**
# Part 2 — Buildings, Accommodation, Water and Sanitation

## 17. Purpose

This section defines the interface requirements for managing buildings, accommodation, water installations and sanitation facilities.

The interface should provide practical information about the condition, availability, use and maintenance of these facilities.

It should help management identify problems affecting personnel, camp operations and living conditions.

## 18. Building register

The system should maintain records for individual buildings and important structures.

Examples include:

- Offices.
- Accommodation buildings.
- Kitchen and dining buildings.
- Workshop buildings.
- Warehouse buildings.
- Medical facilities.
- Security buildings.
- Storage structures.
- Other operational buildings.

Each building should have its own record linked to the relevant camp or site.

The record should support:

- Building name or reference.
- Building type.
- Location.
- Main purpose.
- Approximate size, where known.
- Construction or installation date, where known.
- Current condition.
- Availability.
- Photographs.
- Relevant plans and documents.
- Maintenance history.

The system should not require exact technical measurements when they are unavailable.

## 19. Building condition and maintenance

The interface should allow users to report building defects.

Examples include:

- Roof leaks.
- Damaged walls.
- Floor deterioration.
- Broken doors or windows.
- Structural concerns.
- Drainage problems.
- Electrical defects.
- Plumbing problems.
- Damaged fixtures.
- Pest-related concerns.

A report should identify the affected building and, where possible, the precise area.

Photographs should be encouraged for visible defects.

Serious structural or electrical concerns should be clearly identified and escalated.

## 20. Building availability

The system should distinguish a building's physical condition from whether it can be used.

Examples:

- Fully available.
- Available with restrictions.
- Partially unavailable.
- Temporarily closed.
- Unsafe for occupation.
- Under construction.
- Retired.

The interface should show the reason for restrictions and the date they were imposed.

Where a building is unsafe, the restriction should remain visible until an authorised person confirms that it can be used again.

## 21. Accommodation facilities

The accommodation interface should provide an overview of residential facilities.

It should support records for:

- Accommodation buildings.
- Rooms.
- Beds or sleeping spaces.
- Shared facilities.
- Bathrooms.
- Laundry areas.
- Common areas.

Accommodation records should link to the existing personnel housing and residential facilities data model.

The interface should provide a practical view of available and occupied accommodation without unnecessarily duplicating employee records.

## 22. Accommodation availability

The system should distinguish:

- Available.
- Occupied.
- Reserved.
- Temporarily unavailable.
- Under maintenance.
- Restricted.

Management should be able to see accommodation availability by camp and building.

Where room or bed allocation is managed elsewhere in the application, the facilities interface should reference that information rather than maintain a competing allocation record.

## 23. Accommodation condition

The interface should support reporting problems affecting living conditions.

Examples include:

- Water unavailable.
- Plumbing defects.
- Damaged beds or furniture.
- Roof leaks.
- Electrical problems.
- Ventilation problems.
- Sanitation problems.
- Damaged doors or windows.

Reports should identify the affected building and room where appropriate.

The interface should allow photographs and short voice reports.

Problems affecting several occupants should be clearly identified.

## 24. Water infrastructure

The system should provide a dedicated overview of camp water installations.

The register should support relevant infrastructure such as:

- Water sources.
- Storage tanks.
- Pumps.
- Distribution systems.
- Pipes.
- Valves.
- Treatment equipment.
- Other water installations.

Each installation should have a record where practical.

The system should distinguish the physical installation from the water service it provides.

## 25. Water infrastructure records

A water installation record should support:

- Name or reference.
- Location.
- Type of installation.
- Operational purpose.
- Connected facilities or areas.
- Current condition.
- Availability.
- Known capacity, where available.
- Installation details.
- Photographs.
- Maintenance history.
- Supporting documents.

The system should allow additional technical information to be added as the installation develops.

The current water infrastructure is still under construction, and its final configuration and operating details are not yet established.

The interface must therefore support incomplete and evolving infrastructure records without inventing technical specifications.

## 26. Water availability and problems

The interface should allow authorised personnel to report:

- Water supply interruption.
- Low water availability.
- Pump failure.
- Leakage.
- Damaged pipes.
- Tank problems.
- Contamination concerns.
- Treatment system problems.
- Other water-related defects.

Reports should identify the affected camp, installation and service area.

The system should show the operational impact, especially where accommodation, kitchen or sanitation facilities are affected.

Water quality concerns should be treated as safety-related matters and linked to the relevant safety reporting workflow.

## 27. Water storage and monitoring

Where storage tanks are registered, the system should support recording available information such as:

- Tank identity.
- Location.
- Known capacity.
- Current condition.
- Inspection date.
- Reported water level, where monitored.
- Maintenance history.

The interface should not require artificial precision when water levels are estimated visually.

Where automated sensors are introduced in the future, their readings may be integrated through a suitable interface.

Manual reports and measured readings should remain distinguishable.

## 28. Water maintenance

Water maintenance records should identify:

- Affected installation.
- Reported defect.
- Assessment.
- Work required.
- Responsible person or contractor.
- Materials required.
- Work status.
- Completion date.
- Verification.

Where a water installation is not yet operational, the interface should support construction and commissioning status separately from normal maintenance.

## 29. Sanitation facilities

The system should support records for sanitation infrastructure, including:

- Toilets.
- Bathrooms.
- Septic systems.
- Wastewater installations.
- Drainage systems.
- Washing facilities.
- Other sanitation-related infrastructure.

Each record should identify its location, condition, availability and relevant maintenance history.

The interface should make problems affecting hygiene and safe use visible.

## 30. Sanitation problems

Users should be able to report:

- Blocked drains.
- Failed toilets.
- Water leakage.
- Damaged plumbing.
- Overflow.
- Odours or hygiene concerns.
- Septic system problems.
- Other sanitation defects.

Reports affecting health or creating an immediate hazard should also be linked to the safety reporting workflow.

The interface should identify facilities that have been restricted or taken out of service.

## 31. Cleaning and routine checks

The facilities interface may support simple routine cleaning and condition checks where useful.

It should not automatically impose complex inspection forms for ordinary daily cleaning.

Where a formal check is necessary, the system should allow a simple checklist and record:

- Facility.
- Check date.
- Responsible person.
- Condition.
- Defects found.
- Follow-up required.

Routine housekeeping records should remain separate from technical maintenance records.

## 32. Acceptance criteria

The buildings, accommodation, water and sanitation interface should be tested to confirm that:

- Individual buildings can be registered and located.
- Building condition and availability are distinguishable.
- Defects can be reported with photographs or voice.
- Accommodation availability can be viewed without duplicating personnel allocation data.
- Problems affecting occupants are visible.
- Water installations can be registered while still under construction.
- Incomplete technical information is clearly identified.
- Water interruptions and quality concerns can be reported.
- Storage information can be recorded at an appropriate level of precision.
- Sanitation facilities and defects can be tracked.
- Safety-related problems link to the safety workflow.
- Maintenance and commissioning activities remain distinguishable.
- Historical facility records remain accessible.

**End of Part 2 of 4.**
# Part 3 — Power, Communications, Roads, Drainage and Infrastructure Projects

## 33. Purpose

This section defines the interface requirements for managing camp power systems, communications infrastructure and other essential infrastructure.

The interface should help management understand what infrastructure exists, where it is located, whether it is operational and what problems require attention.

## 34. Power infrastructure overview

The system should provide a dedicated view of camp power infrastructure.

The register should support installations such as:

- Generators.
- Solar power installations.
- Battery storage.
- Inverters.
- Distribution boards.
- Electrical wiring and distribution.
- Backup power systems.
- Other electrical installations.

Each installation should have its own record where appropriate.

The system should distinguish individual equipment records from the larger electrical installation or network to which they belong.

Machinery and equipment records should be linked to DM-004 rather than duplicated.

## 35. Power installation records

A power installation record should support:

- Installation name or reference.
- Camp and location.
- Installation type.
- Operational purpose.
- Main components.
- Connected facilities.
- Installation date, where known.
- Current condition.
- Availability.
- Photographs.
- Technical documents.
- Maintenance history.

Technical specifications should be recorded only when verified.

The interface should allow installations to be registered progressively as infrastructure is built or upgraded.

## 36. Power availability

The dashboard should show whether essential power services are available.

Suggested statuses include:

- Available.
- Available with restrictions.
- Reduced capacity.
- Temporarily unavailable.
- Under maintenance.
- Not commissioned.
- Retired.

The interface should identify affected facilities and operational areas.

A power interruption affecting accommodation, kitchen, workshop or communications should be clearly visible.

The system should distinguish a local equipment fault from a wider camp power failure.

## 37. Power interruptions and failures

Users should be able to report power problems quickly.

A report may include:

- Camp.
- Affected installation.
- Affected buildings or areas.
- Date and time.
- Description.
- Known cause, if established.
- Operational impact.
- Immediate action.
- Photograph or voice recording.

The system should not assume that the first reported explanation is the confirmed technical cause.

Where the cause is unknown, it should remain recorded as unknown or under investigation.

## 38. Planned power infrastructure

The company intends to develop power infrastructure further, including planned power farms.

The interface should support planned installations before they become operational.

Suggested lifecycle statuses include:

- Proposed.
- Approved.
- Planned.
- Under construction.
- Commissioning.
- Operational.
- Suspended.
- Retired.

The system should preserve the transition history.

A planned installation must not be displayed as an operational source of power.

## 39. Electrical safety

Electrical defects should be connected to the safety reporting system.

Examples include:

- Exposed wiring.
- Damaged cables.
- Unsafe connections.
- Overheating.
- Electrical faults.
- Damaged distribution equipment.
- Water exposure.
- Other electrical hazards.

The interface should allow immediate reporting and restriction of affected equipment or areas.

Only appropriately competent and authorised personnel should be assigned electrical work.

The system must not treat an ordinary maintenance assignment as proof of electrical competence.

## 40. Communications infrastructure

The system should maintain records of important communications installations.

Examples include:

- Starlink equipment.
- Wi-Fi routers.
- Network switches.
- Access points.
- Cabling.
- Antennas.
- Other network equipment.

The record should identify the physical installation and its operational purpose.

Communications equipment should also link to the appropriate technical equipment records where applicable.

## 41. Camp connectivity

The interface should provide a simple view of communications availability at each camp.

It should distinguish:

- Starlink or internet connection.
- Local Wi-Fi availability.
- Internal network availability.
- Application server availability.
- Synchronisation status.

A loss of internet connection must not automatically be interpreted as a complete loss of local application services.

The system should distinguish external connectivity problems from local network or server problems.

This distinction is particularly important because the camps operate with independent Starlink and Wi-Fi arrangements.

## 42. Communications failures

Authorised users should be able to report communications problems.

Examples include:

- Starlink unavailable.
- Wi-Fi coverage problems.
- Router failure.
- Damaged network equipment.
- Power failure affecting communications.
- Unstable connection.
- Local network unavailable.

Reports should identify the affected camp and equipment.

Technical system-health warnings should remain separate from ordinary facilities maintenance reports, while still allowing relevant records to be linked.

## 43. Roads and access infrastructure

The facilities interface should provide access to records for important camp and site access infrastructure where relevant.

Examples include:

- Internal access roads.
- Culverts.
- Bridges.
- Drainage crossings.
- Access tracks.
- Roadside structures.
- Other permanent access installations.

Road and culvert construction or repair work should remain managed through the Projects and Site Works workflows.

The facilities interface should provide links to those projects rather than create a competing project-management system.

## 44. Road and access condition

The interface should allow users to view reported access conditions.

Examples include:

- Road damage.
- Flooding.
- Erosion.
- Blocked culverts.
- Damaged crossings.
- Slippery surfaces.
- Restricted access.
- Other hazards.

The record should identify:

- Location.
- Affected route.
- Condition.
- Date reported.
- Operational impact.
- Photographs.
- Related project or maintenance record.

Where access becomes dangerous, the issue should also be linked to the safety workflow.

## 45. Drainage infrastructure

The system should support records for permanent drainage infrastructure.

Examples include:

- Surface drains.
- Culverts.
- Stormwater channels.
- Drainage outlets.
- Other water-control installations.

Records should include location, condition, photographs and maintenance history.

The interface should support reports of:

- Blockages.
- Erosion.
- Damaged structures.
- Overflow.
- Sedimentation.
- Flooding.
- Other drainage problems.

Drainage construction and major improvements should be managed through the project workflow.

## 46. Infrastructure condition monitoring

The system should support periodic condition reviews where appropriate.

The purpose is to help management identify deterioration before it becomes a serious operational problem.

A condition review may include:

- Facility or installation.
- Date.
- Person conducting the review.
- Condition assessment.
- Photographs.
- Observed defects.
- Recommended action.

Inspection frequency should depend on the type and importance of the installation.

The system should not impose identical inspection schedules on every facility.

## 47. Maintenance and project coordination

Facilities maintenance should integrate with existing maintenance and project workflows.

The interface should distinguish:

- Routine maintenance.
- Corrective maintenance.
- Emergency repairs.
- Planned upgrades.
- Construction projects.
- Specialist contractor work.

Where a problem requires a larger project, management should be able to create or link a project without losing the original facility report.

The original report should remain available as part of the facility history.

## 48. Acceptance criteria

The power, communications and infrastructure interface should be tested to confirm that:

- Power installations can be registered and linked to equipment records.
- Planned and operational installations are distinguishable.
- Power interruptions can be reported.
- Affected facilities are identifiable.
- Electrical hazards link to safety reporting.
- Communications equipment and camp connectivity are recorded.
- Internet, Wi-Fi, local network and server availability are distinguishable.
- Communications failures can be reported.
- Road and access conditions can be recorded.
- Road construction and repair projects remain in the project workflow.
- Drainage installations and defects can be tracked.
- Infrastructure condition reviews support photographs.
- Major improvements can be linked to projects.
- Historical facility and maintenance records remain accessible.

**End of Part 3 of 4.**
# Part 4 — Maintenance Management, Utilities Oversight, Privacy and Final Acceptance

## 49. Purpose

This section defines the remaining interface requirements for facilities maintenance, utility oversight, records, permissions and management reporting.

The objective is to provide a practical system for keeping facilities operational, identifying problems and preserving reliable infrastructure history.

## 50. Maintenance request workflow

The system should provide a common maintenance request workflow.

A request may originate from:

- A Team Leader.
- A Team Clerk.
- A facility user.
- A maintenance person.
- A General Manager.
- An authorised contractor.

The request should identify:

- Affected facility or installation.
- Location.
- Problem description.
- Date and time reported.
- Reporting person.
- Operational impact.
- Priority.
- Photographs or voice recording.

A short report should be sufficient to initiate action.

Further technical details can be added during assessment.

## 51. Maintenance priority

The system should support configurable maintenance priorities.

Suggested levels:

- Critical.
- High.
- Normal.
- Low.

Priority should reflect operational consequences and safety implications.

Examples:

- A failed water supply affecting an entire camp may be critical.
- A power problem affecting essential communications may be critical.
- A leaking roof may be high or normal depending on its consequences.
- Cosmetic improvements may be low.

Priority and work status must remain separate.

The system should not automatically assign priority based only on the age of a request.

## 52. Maintenance assessment

An authorised person should be able to assess a maintenance request.

The assessment may include:

- Confirmed problem.
- Technical observations.
- Likely cause, where known.
- Work required.
- Materials required.
- Specialist assistance required.
- Estimated effort, where useful.
- Operational restrictions.
- Recommended priority.

Unconfirmed causes should remain identified as preliminary assessments.

The system should allow the assessment to be updated as new information becomes available.

## 53. Maintenance assignment

Management or authorised personnel should be able to assign maintenance work.

An assignment should identify:

- Responsible person or team.
- Related facility.
- Work description.
- Priority.
- Target date, where appropriate.
- Required materials.
- Relevant safety restrictions.
- Related project or work order.

The system should not assign work automatically based on assumptions about a person's job title.

Competence, availability and the nature of the work must be considered.

## 54. Maintenance progress

The interface should allow maintenance personnel to report progress simply.

Suggested statuses:

- Reported.
- Acknowledged.
- Assessed.
- Assigned.
- In progress.
- Blocked.
- Awaiting parts.
- Awaiting specialist.
- Awaiting verification.
- Completed.
- Cancelled.

A blocked task should allow a short explanation and supporting photograph or voice recording.

The system should preserve the original request and subsequent progress updates.

## 55. Maintenance completion

When maintenance is completed, the responsible person should be able to record:

- Work performed.
- Date completed.
- Person responsible.
- Materials used, where known.
- Parts replaced, where applicable.
- Photographs.
- Remaining limitations.
- Follow-up required.

Where the work affects safety or essential services, appropriate verification should take place before the facility or installation is returned to unrestricted use.

Completion should not automatically remove an existing safety restriction.

## 56. Maintenance history

Each facility should maintain a chronological maintenance history.

The history should include:

- Reported defects.
- Assessments.
- Assignments.
- Work performed.
- Materials and parts.
- External contractors.
- Completion records.
- Verification.
- Photographs.
- Relevant costs, where available.

The system should preserve previous entries when new information is added.

This history should help management understand recurring problems and the condition of important infrastructure.

## 57. Utility service overview

The facilities dashboard should provide an overview of essential utility services.

Examples include:

- Water.
- Electricity.
- Communications.
- Sanitation.
- Drainage.

The system should show whether each service is:

- Available.
- Partially available.
- Restricted.
- Unavailable.
- Not yet operational.
- Not assessed.

Where a service is unavailable, the dashboard should identify affected facilities and outstanding actions.

## 58. Utility monitoring and future integration

The initial system should support manual reporting and condition updates.

It should not require automated sensors or complex monitoring equipment.

Future development may support:

- Water-level sensors.
- Power generation readings.
- Battery status.
- Electricity consumption.
- Pump operating hours.
- Other utility measurements.

If automated monitoring is introduced, readings should identify their source and measurement time.

Measured values, manual observations and estimates must remain distinguishable.

Missing sensor data must not be interpreted as proof that a utility is operating normally.

## 59. Utility interruptions and operational impact

The system should allow management to review the operational consequences of utility failures.

For example:

- Water failure affecting accommodation and kitchen operations.
- Power failure affecting communications.
- Drainage failure affecting access.
- Sanitation failure affecting living conditions.

The interface should identify affected facilities and related incidents or maintenance requests.

Where several facilities are affected by one underlying problem, the system should support one central incident or maintenance record linked to all affected locations.

This avoids unnecessary duplicate reporting.

## 60. External contractors and suppliers

The system should support records of external contractors involved in facility work.

A contractor record may include:

- Contractor name.
- Contact details.
- Work performed.
- Relevant qualifications or approvals.
- Engagement dates.
- Facility or installation.
- Supporting documents.
- Completion and verification records.

Contractor work should remain linked to the relevant maintenance or project record.

Financial commitments and payments should follow the purchasing and financial workflows.

The facilities interface should not create a separate accounting process.

## 61. Notifications and management alerts

The system should generate notifications for important facilities and utility matters.

Examples include:

- Critical facility defect.
- Essential water supply unavailable.
- Major power interruption.
- Communications infrastructure failure.
- Unsafe building or installation.
- Maintenance overdue.
- Important corrective action blocked.
- Facility awaiting verification before reuse.

Critical warnings should remain visible until appropriately addressed.

Routine maintenance updates should not overwhelm the General Managers with unnecessary notifications.

## 62. Access control and privacy

Facility information should be accessible according to the user's role.

General Managers should have company-wide access.

Other users should access information relevant to their responsibilities.

Sensitive security arrangements, access details and technical infrastructure information may require additional restrictions.

The system should not expose sensitive information merely because a user can view the general facility record.

All important changes to facility records, restrictions and permissions should be auditable.

## 63. Historical records and archival

Facilities and infrastructure records should remain available throughout their lifecycle.

The system should support:

- Active facilities.
- Temporarily inactive facilities.
- Facilities under construction.
- Suspended installations.
- Retired facilities.
- Demolished buildings or structures.

Retired or demolished assets should remain in historical records.

The system should preserve associated photographs, maintenance records, documents and relevant project history.

## 64. Reports and document presentation

Facilities reports should use the shared company PDF and document presentation standards.

Possible reports include:

- Camp facilities register.
- Facility condition report.
- Outstanding maintenance report.
- Water infrastructure report.
- Power infrastructure report.
- Communications infrastructure report.
- Facility maintenance history.
- Utility availability report.

Reports should include clear dates, references, locations and relevant photographs.

The system should distinguish verified information from estimates and unconfirmed reports.

Access permissions must be respected when generating and distributing reports.

## 65. Mobile and offline operation

The facilities interface should work on Android devices and tablets as well as desktop systems.

Field users should be able to:

- Open facility records.
- View photographs and documents stored locally.
- Report defects.
- Record condition changes.
- Take photographs.
- Record voice updates.
- Review assigned maintenance work.

Offline reports should be stored locally and synchronised when connectivity returns.

The system should show whether changes have been synchronised successfully.

No facility record or report should disappear because of a failed connection or interrupted upload.

## 66. Prototype and testing requirements

The first working prototype should be tested with realistic scenarios.

Testing should include:

1. Registering a new camp building.
2. Recording its location and condition.
3. Reporting a roof leak with photographs.
4. Recording a building as temporarily unavailable.
5. Registering a water installation still under construction.
6. Reporting a water supply interruption.
7. Registering a planned power installation.
8. Reporting a communications failure.
9. Recording a damaged culvert and linking it to a project.
10. Assigning and completing a maintenance request.
11. Recording contractor work.
12. Reviewing historical facility maintenance.
13. Creating a camp facilities report.
14. Submitting a facility report offline and synchronising it later.

Testing should confirm that the interface is understandable and practical for the personnel who will use it.

## 67. Final acceptance criteria

UI-011 should be considered ready for formal design review when the following requirements have been addressed:

- Company-wide facilities dashboard.
- Camp and facility navigation.
- Central facility register.
- Building and accommodation records.
- Water and sanitation infrastructure records.
- Power infrastructure records.
- Communications infrastructure records.
- Roads, access and drainage references.
- Facility condition and availability monitoring.
- Photographic and voice-based reporting.
- Maintenance requests and assignments.
- Maintenance progress and completion.
- Utility availability overview.
- Contractor work records.
- Location and map integration.
- Historical records and archival.
- Role-based access and audit history.
- Consistent reporting and PDF presentation.
- Mobile and offline operation.
- Successful field testing.

## 68. Relationship with other project documents

UI-011 must be implemented consistently with the following documents:

- DM-009 — Facilities and Camp Infrastructure Data Model.
- DM-004 — Machinery, Equipment and Maintenance Data Model.
- DM-014 — Documents, Attachments and Records Management Data Model.
- DM-020 — Operational Scheduling, Work Planning and Task Management Data Model.
- DM-021 — Transport, Fleet Operations and Journey Management Data Model.
- DM-024 — Environmental Management, Waste and Resource Monitoring Data Model.
- DM-025 — Legal, Regulatory, Permits and Contractual Obligations Data Model.
- ARC-001 — Architecture Overview.
- SEC-001 — Security and Access Architecture.
- SYNC-001 — Offline and Synchronisation Architecture.
- UI-001 — User Interface, Dashboards and Navigation Design.
- UI-004 — Reports, Documents and PDF Presentation Design.

Any inconsistency should be referred to the relevant requirements, architecture or decision registers before implementation.

---

**End of UI-011 — Facilities, Camp Infrastructure and Utilities Interface Design.**

**Document status:** Version 0.1 — Initial working draft — not formally approved.

**Completion:** Four parts supplied. Awaiting review and confirmation.
