# DM-009 — Facilities and Camp Infrastructure Data Model

**Project:** Camp Operations Manager  
**Document ID:** DM-009  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Document type:** Logical data model  
**Related documents:** DM-001, DM-003, DM-004, DM-005, DM-008, DM-019, DM-020, ARC-001, SEC-001 and SYNC-001

---

## 1. Purpose

This document defines the logical data model for company facilities, camp infrastructure, buildings, utilities and supporting physical assets.

The purpose is to provide a central record of the facilities and infrastructure required to operate Camp 1 and Camp 2.

The system must help management understand:

- What facilities and infrastructure exist.
- Where they are located.
- Which camp or operational area they serve.
- Their current condition and operational status.
- Who is responsible for their maintenance.
- What problems have been reported.
- What maintenance or improvement work is outstanding.
- Which facilities are unavailable or creating operational risks.

The model must support the current operation while allowing infrastructure to expand and change over time.

---

## 2. Scope

### 2.1 Included facilities

The initial facilities model covers:

- Buildings and accommodation.
- Offices and administrative buildings.
- Workshops and maintenance buildings.
- Warehouses and storage buildings.
- Kitchens and dining facilities.
- Water supply and distribution.
- Electrical generation and distribution.
- Sanitation and wastewater arrangements.
- Communications infrastructure.
- Security infrastructure.
- Fire-safety infrastructure.
- General camp grounds and supporting facilities.
- Facility inspections, defects and maintenance.

### 2.2 Excluded or separately managed activities

The facilities module must not duplicate other operational modules.

The following remain primarily within their respective modules:

| Activity | Main module |
|---|---|
| New construction projects | DM-003 |
| Roads, culverts and operational site works | DM-003 |
| Machinery and heavy equipment maintenance | DM-004 |
| Warehouse stock and materials | DM-005 |
| Purchasing and supplier transactions | DM-006 |
| Kitchen operations and food management | DM-007 |
| Safety incidents and hazards | DM-008 |

Facilities may link to these records where necessary.

For example, a building defect may generate a maintenance requirement, a safety hazard or a construction project.

### 2.3 One company, multiple camps

Camp 1 and Camp 2 are physical and operational locations within one company.

They are not separate companies or independent financial entities.

The facilities model must support:

- Facilities belonging to Camp 1.
- Facilities belonging to Camp 2.
- Shared facilities serving both camps.
- Company-wide infrastructure.
- Future additional camps or operational locations.

The camp field must remain a flexible reporting and location reference rather than a database boundary.

---

## 3. Core Design Principles

### 3.1 One authoritative facility record

Each building, utility installation or significant infrastructure asset must have one authoritative record.

Other modules should reference that record instead of creating duplicate facility identities.

### 3.2 Practical maintenance

The system must help people identify and resolve problems without creating unnecessary administrative work.

A simple defect report should be sufficient to start a maintenance record.

Formal inspections and detailed maintenance schedules should be introduced where they provide practical value.

### 3.3 Actual condition, not assumed condition

The system must distinguish:

- Confirmed operational status.
- Reported defects.
- Work in progress.
- Unverified information.
- Planned infrastructure.
- Infrastructure not yet commissioned.

A planned installation must never be presented as an operational facility.

### 3.4 Physical and operational location

Facilities must be recorded by their actual physical location.

The system should support GPS coordinates, descriptions, photographs and practical directions where useful.

### 3.5 Expandability

The model must accommodate new buildings, water systems, power installations, communication equipment and additional camps without requiring major redesign.

### 3.6 Integration

Facilities must integrate with the existing company-wide employee, project, machinery, inventory, safety and reporting architecture.

---

## 4. Facility Register

### 4.1 Facility identity

Every significant facility must have a permanent internal ID.

The facility register should contain:

- Facility ID.
- Facility name.
- Facility category.
- Camp or service area.
- Physical location.
- GPS coordinates, where available.
- Description.
- Current operational status.
- Construction or installation date, where known.
- Commissioning date, where applicable.
- Responsible department or person.
- Supporting photographs and documents.
- Related projects, assets and maintenance records.

Facility names must be understandable to the people who use them.

### 4.2 Facility categories

Initial categories should include:

- Accommodation.
- Office and administration.
- Workshop.
- Warehouse and storage.
- Kitchen and dining.
- Medical facilities.
- Sanitation and washing.
- Water supply and treatment.
- Electrical generation and distribution.
- Communications.
- Security.
- Fire-safety infrastructure.
- Other supporting infrastructure.

Categories must remain configurable.

### 4.3 Facility status

Suggested facility statuses:

- Planned.
- Under construction.
- Awaiting commissioning.
- Operational.
- Operational with restrictions.
- Under maintenance.
- Temporarily unavailable.
- Decommissioned.

A facility's status must reflect its actual condition.

### 4.4 Facility ownership and responsibility

The register must distinguish:

- Company-owned facilities.
- Leased or rented facilities.
- Third-party facilities used by the company.
- Shared facilities.
- Facilities maintained by external service providers.

Responsibility for operation and maintenance must be recorded separately from legal ownership.

### 4.5 Facility relationships

A facility may contain or depend on other facilities and assets.

Examples:

- An office building connected to the camp power system.
- A workshop containing company tools and equipment.
- A kitchen supplied by a water installation.
- Accommodation served by a sanitation system.
- A communications installation serving multiple buildings.

The model should support these relationships without requiring every small component to become a separate facility record.

---

## 5. Buildings and Physical Structures

### 5.1 Building register

Buildings must have individual records where their condition, use or maintenance needs to be tracked.

Information should include:

- Building identity.
- Name and purpose.
- Camp and location.
- Building type.
- Approximate size or capacity, where useful.
- Construction materials, where known.
- Construction or acquisition date.
- Current use.
- Occupancy or intended capacity, where relevant.
- Condition.
- Photographs.
- Maintenance history.

### 5.2 Building use

The system should identify the main purpose of each building.

Examples include:

- Accommodation.
- Office.
- Workshop.
- Warehouse.
- Kitchen.
- Dining room.
- Medical room.
- Recreation or common area.
- Utility building.

A building may have multiple uses, but its primary purpose should be identifiable.

### 5.3 Building condition

Suggested condition classifications:

- Good.
- Serviceable.
- Requires attention.
- Poor.
- Unsafe or restricted.
- Not assessed.

Condition assessments must include the assessment date and responsible person.

A building must not be marked safe merely because no defect has been reported.

### 5.4 Building defects

Defects may include:

- Roof leaks.
- Structural deterioration.
- Damaged floors.
- Doors and windows.
- Plumbing.
- Electrical faults.
- Drainage problems.
- Ventilation.
- Water damage.
- Other physical deterioration.

A defect may generate a maintenance work record and, where appropriate, a safety hazard under DM-008.

### 5.5 Accommodation and occupancy

Where useful, accommodation records may include:

- Room or accommodation unit.
- Intended capacity.
- Current occupancy estimate.
- Facilities available.
- Condition.
- Outstanding defects.

Occupancy information should be treated as operational information, not a substitute for employee attendance.

The system must distinguish confirmed occupants from estimates.

Detailed personal or sensitive information about occupants should not be collected unnecessarily.

### 5.6 Workshop and warehouse buildings

Workshop and warehouse buildings are recorded as facilities.

Their internal machinery, tools, equipment and stock remain managed by DM-004 and DM-005.

This avoids creating duplicate machinery or inventory records inside the facilities module.

---

## 6. Water Supply and Distribution

### 6.1 Water infrastructure register

Water supply is a critical camp service and must have its own infrastructure records.

The system should support:

- Water sources.
- Boreholes or wells, where applicable.
- Water storage tanks.
- Pumps.
- Treatment equipment.
- Distribution pipes.
- Valves and control points.
- Delivery connections.
- Other water installations.

Each significant installation should have a unique identity and physical location.

### 6.2 Water source information

Each water source should record, where known:

- Source type.
- Location.
- Owner or service provider.
- Intended use.
- Operational status.
- Capacity or estimated output.
- Availability.
- Known limitations.
- Inspection and maintenance history.

The system must distinguish confirmed information from estimates.

### 6.3 Storage and distribution

Water storage records should include:

- Tank identity.
- Location.
- Capacity.
- Current operational condition.
- Connected facilities.
- Supply and distribution arrangements.
- Inspection history.

Where reliable measurements are available, water levels or quantities may be recorded.

The system must not require precise continuous water-level monitoring where no suitable equipment exists.

### 6.4 Water treatment and quality

Where treatment equipment or water-quality controls exist, the system should record:

- Treatment installation.
- Treatment method.
- Equipment condition.
- Inspection and service dates.
- Testing records.
- Test results.
- Responsible person or external provider.
- Follow-up requirements.

Water-quality results must identify the test date, source or sampling location and responsible testing organisation where known.

The system must not claim water is safe for drinking merely because a treatment installation is present.

### 6.5 Water interruptions and defects

The system must support reports of:

- Water shortages.
- Pump failures.
- Leaks.
- Damaged pipes.
- Contamination concerns.
- Treatment failures.
- Storage problems.
- Distribution interruptions.

A water interruption may affect several facilities or an entire camp.

The system should record affected locations, operational impact, immediate response and estimated restoration time where known.

Water contamination concerns must be linked to DM-008 where they create a health or safety risk.

### 6.6 Water system maintenance

Maintenance records may include:

- Pump servicing.
- Tank cleaning.
- Pipe repairs.
- Valve replacement.
- Treatment equipment maintenance.
- Testing and inspection.
- Contractor work.

Required materials and spare parts should reference the inventory and purchasing modules.

### 6.7 Water infrastructure under construction

Water infrastructure currently under construction must be recorded with an appropriate status.

The system must distinguish construction progress from operational availability.

Once installation and commissioning are complete, the facility record may be updated to reflect its verified operational status.

The construction project identity, scope and formal lifecycle decisions remain under DM-003. Detailed construction plans, stages, tasks, schedules, progress and completion verification use DM-020; workforce requirements and allocations use DM-019.

---

## 7. Electrical Generation and Distribution

### 7.1 Electrical infrastructure register

The electrical infrastructure register should identify the installations supporting camp power.

It may include:

- Generators.
- Generator buildings or enclosures.
- Distribution boards.
- Electrical panels.
- Wiring and distribution circuits.
- Batteries and backup systems.
- Solar installations.
- Power inverters.
- Electrical connections.
- Other supporting installations.

Significant machinery and generator assets must link to DM-004 rather than be duplicated.

### 7.2 Power system relationships

The model must allow management to understand which facilities depend on which power sources or distribution systems.

Examples include:

- Camp accommodation supplied by a generator.
- Office and communications equipment supplied by a particular circuit.
- Workshop equipment supplied through a separate distribution board.
- Backup power supporting critical communications.

These relationships will help assess the impact of power failures.

### 7.3 Generator information

Generator identity, technical specifications, operating hours, maintenance and repair history remain primarily under DM-004.

The facilities module should reference the generator and record its role within the camp power system.

### 7.4 Electrical distribution and safety

Electrical installations should have records for:

- Location.
- Connected facilities.
- Known capacity, where available.
- Operational condition.
- Inspection history.
- Known defects.
- Isolation or restriction status.
- Responsible maintenance personnel.

Electrical defects that present immediate danger must generate or link to a safety record under DM-008.

Only appropriately qualified or authorised personnel should perform electrical work.

### 7.5 Power interruptions

Power interruption records should include:

- Date and time.
- Affected camp or facilities.
- Suspected or confirmed cause.
- Duration, where known.
- Operational impact.
- Immediate response.
- Restoration time.
- Follow-up maintenance.

The system should distinguish planned shutdowns from unexpected failures.

### 7.6 Planned power expansion

Future power installations, including planned power farms or additional generation capacity, must be recorded as planned infrastructure until completed and commissioned.

The system should support project links, capacity estimates, commissioning records and operational handover.

### 7.7 Power-system maintenance

Electrical infrastructure maintenance may include:

- Inspections.
- Generator connections.
- Distribution-board repairs.
- Cable replacement.
- Battery maintenance.
- Backup-system testing.
- External electrical contractor work.

The system should retain maintenance history and link relevant machinery, inventory and purchasing records.

---

## 8. Sanitation, Wastewater and Drainage

### 8.1 Sanitation infrastructure

The system must record the sanitation facilities supporting each camp.

Depending on actual installations, these may include:

- Toilets.
- Shower facilities.
- Washing areas.
- Septic systems.
- Wastewater treatment or disposal installations.
- Drainage systems.
- Other sanitation infrastructure.

Each significant installation should have a location, condition and operational status.

### 8.2 Sanitation records

Records should include:

- Facility identity.
- Camp and location.
- Type of installation.
- Intended capacity, where known.
- Current condition.
- Availability.
- Maintenance responsibility.
- Inspection history.
- Known defects.
- Photographs and supporting documents.

### 8.3 Defects and service interruptions

The system should support reports of:

- Blocked toilets.
- Plumbing failures.
- Leaking pipes.
- Septic problems.
- Overflowing wastewater.
- Drainage failures.
- Unavailable washing facilities.
- Other sanitation problems.

Problems that create a health hazard must also be linked to DM-008.

### 8.4 Cleaning and servicing

Where appropriate, maintenance records should identify:

- Cleaning or servicing activity.
- Date.
- Responsible person or contractor.
- Work completed.
- Materials used, where relevant.
- Next service requirement.
- Outstanding defects.

The system should avoid excessive administrative requirements for routine cleaning.

### 8.5 Drainage infrastructure

Camp drainage and water runoff systems may be recorded where they support buildings and camp facilities.

The model should identify:

- Drains and channels.
- Known drainage routes.
- Culverts serving camp facilities.
- Areas prone to standing water or flooding.
- Inspection and maintenance history.

Roads and project-related culverts remain under DM-003 where they form part of operational road or construction works.

### 8.6 Waste management

Where useful, the facilities register may include:

- General waste collection points.
- Waste storage areas.
- Wastewater disposal arrangements.
- Special waste handling areas.
- External waste collection services.

The system should record operational problems and service arrangements without attempting to become a full environmental compliance system at this stage.

---

## 9. Communications Infrastructure

### 9.1 Communications asset register

Communications infrastructure is essential to management, emergency response and normal camp operations.

The system should record significant installations, including:

- Starlink terminals.
- Routers.
- Wi-Fi access points.
- Network switches.
- Network cabling.
- Radio base equipment.
- Antennas.
- Other communications installations.

Individual computers, tablets and handheld devices remain managed through the appropriate IT asset and device-management architecture.

### 9.2 Camp network structure

Camp 1 and Camp 2 have separate Starlink and Wi-Fi installations.

They are geographically too far apart to operate as one directly connected camp network.

The facilities model must therefore allow independent communications infrastructure at each camp.

The system must not assume that the two camps have a continuous direct local network connection.

### 9.3 Communications service information

Each significant communications installation should record:

- Asset or installation ID.
- Physical location.
- Camp served.
- Service provider.
- Account or service reference where appropriate.
- Installation date.
- Current status.
- Known service limitations.
- Responsible person.
- Maintenance and fault history.

Account credentials, passwords and encryption keys must never be stored in ordinary facility descriptions or maintenance notes.

They belong in the appropriate secure credential-management arrangements.

### 9.4 Network dependency records

The system should identify which important facilities depend on particular communications installations.

Examples include:

- Camp office.
- Management workstations.
- Operational server access.
- Device synchronisation.
- Security systems.
- Emergency communications.

This allows management to understand the operational impact of a network outage.

### 9.5 Communications outages

Outage records should include:

- Affected camp.
- Installation or service affected.
- Start time.
- Detection time.
- Known or suspected cause.
- Affected users or facilities.
- Workaround.
- Service restoration time.
- External provider reference, where available.

A Starlink or Wi-Fi failure must be distinguished from a company server or database failure.

System-health monitoring belongs to the wider architecture but should be linked to the relevant communications infrastructure record.

### 9.6 Communications maintenance

Maintenance may include:

- Antenna inspection.
- Router replacement.
- Cable repairs.
- Power supply checks.
- Access-point replacement.
- Network installation changes.
- External service-provider work.

The system should preserve installation and configuration history without exposing sensitive network configuration to unauthorised users.

---

## 10. Security Infrastructure

### 10.1 Security facility register

The facilities module should record physical security infrastructure supporting the camps.

This may include:

- Gates and access barriers.
- Fences.
- Security posts.
- Lighting.
- CCTV installations, if present.
- Alarm systems.
- Other physical security installations.

The system must distinguish infrastructure that exists from infrastructure that is merely planned or proposed.

### 10.2 Access points

Significant access points should have records identifying:

- Location.
- Camp or facility served.
- Type of access point.
- Physical condition.
- Current operational status.
- Access restrictions, where applicable.
- Maintenance history.

Security staffing, guard assignments, attendance and shift arrangements belong to the relevant employee and operational modules.

### 10.3 CCTV and surveillance systems

If CCTV is installed in the future or already exists, the system may maintain an equipment and installation register.

Records should include:

- Camera or system identity.
- Physical location.
- Installation date.
- Operational status.
- Maintenance history.
- Responsible administrator.
- Retention and access policy reference.

Recorded footage must not be stored as ordinary unrestricted facility documentation.

Access to surveillance footage must be controlled, justified and audited under an appropriate company policy.

The facilities module should not become a general surveillance viewer.

### 10.4 Security lighting and alarms

Security lighting, alarm installations and associated power supplies should be recorded where they are significant to camp security.

Faults affecting security must be reported and brought to the attention of the responsible management personnel.

### 10.5 Security infrastructure maintenance

Maintenance records should include:

- Reported defect.
- Location.
- Equipment affected.
- Immediate protective measures.
- Responsible person.
- Work performed.
- Completion and verification.

Where a defect creates an immediate security or safety risk, it must also be linked to the appropriate operational or safety process.

---

## 11. Fire-Safety Infrastructure

### 11.1 Current capability

The company currently has limited fire-response capability.

The system must accurately record existing arrangements and must not imply that the camps have comprehensive firefighting equipment or trained response teams unless these are actually established.

### 11.2 Fire-safety register

The system should support records for:

- Fire extinguishers, where available.
- Fire alarms, where installed.
- Emergency exits.
- Assembly locations.
- Fire-response equipment.
- Fuel storage precautions.
- Other fire-safety installations.

Each record should identify its location, condition, inspection status and responsible person.

### 11.3 Assembly arrangements

The currently identified fire assembly arrangement is the beach assembly point.

Its location, access and suitability should be documented and verified.

The system must distinguish an identified assembly location from a formally approved and validated emergency procedure.

### 11.4 Fire equipment inspection

Where fire equipment is installed, the system should record:

- Equipment identity.
- Equipment type.
- Physical location.
- Installation or service date.
- Inspection date.
- Condition.
- Expiry or replacement date, where applicable.
- Inspection or servicing provider.
- Outstanding defects.

### 11.5 Fire incidents and emergency response

Fire incidents must be recorded through DM-008.

The facilities module should provide the relevant equipment, building, access and infrastructure references.

Emergency instructions, notifications and incident investigation must remain within the appropriate safety and communications workflows.

---

## 12. Facility Maintenance and Defect Management

### 12.1 Maintenance record

Every significant facility defect or maintenance requirement should be capable of generating a maintenance record.

The record should contain:

- Maintenance ID.
- Related facility or infrastructure asset.
- Camp and physical location.
- Reported date and time.
- Reporting person.
- Description of the problem.
- Photographs or other evidence.
- Priority.
- Operational impact.
- Assigned person or contractor.
- Work required.
- Current status.
- Completion details.
- Verification, where required.

### 12.2 Maintenance priorities

Suggested priorities:

- **Urgent:** Immediate attention required because of serious safety or operational consequences.
- **High:** Prompt attention required to prevent significant disruption or deterioration.
- **Normal:** Routine maintenance or repair.
- **Planned:** Work scheduled for a future date.

Urgent safety hazards must also be recorded through DM-008.

### 12.3 Maintenance status

Suggested statuses:

- Reported.
- Acknowledged.
- Assessed.
- Assigned.
- In progress.
- Awaiting materials.
- Awaiting contractor.
- Blocked.
- Awaiting verification.
- Completed.
- Reopened.
- Cancelled by authorised decision.

The system must distinguish a maintenance job waiting for materials from one that has actually been completed.

### 12.4 Responsibility

Maintenance responsibility should be assigned according to the nature of the work.

Possible responsible parties include:

- Company maintenance personnel.
- Mechanics.
- Qualified internal specialists.
- External contractors.
- Utility or communications service providers.
- Other authorised personnel.

The facilities module must not create a workshop supervisor role or override the established responsibilities of the mechanics under DM-004.

### 12.5 External contractors

Where maintenance is outsourced, the system should record:

- Contractor identity.
- Work requested.
- Facility affected.
- Date arranged.
- Work performed.
- Parts or materials supplied.
- Cost information where available.
- Completion confirmation.
- Supporting invoice or service report.

External contractor work must remain part of the facility's maintenance history.

### 12.6 Maintenance completion

Completion records should identify:

- Work actually performed.
- Person or contractor completing the work.
- Date completed.
- Materials used, where relevant.
- Photographs or evidence.
- Remaining defects.
- Operational status after repair.

Significant maintenance must be verified before the affected facility is returned to unrestricted operational use.

### 12.7 Recurring maintenance

The system should support recurring maintenance schedules where they are useful.

Examples include:

- Water tank cleaning.
- Water treatment servicing.
- Electrical inspections.
- Building inspections.
- Sanitation servicing.
- Fire equipment checks.
- Generator-related facility inspections.

Schedules must be configurable according to actual equipment, service-provider recommendations and applicable requirements.

The system must not invent inspection frequencies or statutory intervals.

### 12.8 Maintenance history

Each facility must retain a chronological history of:

- Defects.
- Inspections.
- Maintenance work.
- Repairs.
- External servicing.
- Restrictions.
- Changes in operational status.
- Decommissioning.

Old maintenance records must remain available even when a facility is replaced or decommissioned.

---

## 13. Inspections and Condition Assessments

### 13.1 Inspection records

The system should support practical inspections of buildings and infrastructure.

An inspection record should include:

- Inspection ID.
- Facility or asset.
- Inspection date.
- Inspector.
- Inspection type.
- Observations.
- Defects identified.
- Photographs.
- Required follow-up.
- Next review date, where appropriate.

### 13.2 Inspection types

Possible inspection types include:

- Routine condition inspection.
- Defect follow-up.
- Water-system inspection.
- Electrical inspection.
- Building inspection.
- Sanitation inspection.
- Fire-equipment inspection.
- Contractor inspection.
- Post-repair verification.

### 13.3 Inspection responsibility

Inspection responsibility must reflect actual competence and authority.

Technical electrical, water-treatment or other specialist inspections must be performed by appropriately qualified or authorised people.

The system must not allow an ordinary administrative user to certify technical safety merely by completing a form.

### 13.4 Findings and follow-up

An inspection finding may generate:

- A maintenance job.
- A safety hazard.
- An operational restriction.
- A purchasing requirement.
- A project proposal.

The original inspection must remain linked to the resulting actions.

### 13.5 No false assurance

The system must distinguish:

- Inspected and satisfactory.
- Inspected with defects.
- Not inspected.
- Inspection overdue.
- Inspection incomplete.
- Result unverified.

An absence of recorded defects must never be presented as proof that a facility has been inspected or confirmed safe.

---

## 14. Facility Locations, Maps and Documentation

### 14.1 Physical location records

Every significant facility should have a usable physical location description.

Where available, records should include:

- Camp.
- Area or zone.
- GPS latitude and longitude.
- Building or installation name.
- Nearby landmarks.
- Access route.
- Photographs.
- Additional directions.

GPS coordinates must not be treated as verified merely because they have been entered.

The system should identify whether a location has been confirmed and by whom.

### 14.2 Mapping integration

The initial mapping provider should be Google Maps.

Authorised users should be able to open a facility's location directly in Google Maps for navigation or field access.

The mapping integration must remain provider-independent enough to permit another mapping service or an in-app map in the future.

The facilities module must not build a separate mapping system.

It should reuse the project-location and mapping approach established in DM-003.

### 14.3 Facility plans and diagrams

The system should support attachments such as:

- Building plans.
- Site layouts.
- Water distribution diagrams.
- Electrical diagrams.
- Network layouts.
- Equipment manuals.
- Service-provider documentation.
- Inspection reports.
- Photographs.

Documents must be linked to the relevant facility or installation.

The system must retain document versions where updated plans or diagrams replace older ones.

### 14.4 Photographic history

Photographs should help management understand facility condition and maintenance progress.

The system should support:

- General facility photographs.
- Defect photographs.
- Before-and-after repair photographs.
- Construction progress photographs.
- Inspection photographs.
- Equipment identification photographs.

Original photographs must be preserved.

The system should distinguish the photograph's capture date from its upload date where that information is available.

### 14.5 Offline access

Relevant facility locations, contact information and essential reference documents should remain available on authorised devices when offline.

Large technical documents and media may be downloaded when needed rather than requiring every device to retain every attachment.

This must remain compatible with the wider offline and synchronisation architecture.

---

## 15. Dashboards and Management Reporting

### 15.1 General Manager overview

Both General Managers must have a company-wide facilities overview.

The dashboard should highlight:

- Operational facilities.
- Facilities under construction.
- Unavailable facilities.
- Critical infrastructure defects.
- Water supply problems.
- Power interruptions.
- Communications outages.
- Outstanding urgent maintenance.
- Overdue inspections.
- Significant contractor work.
- Planned infrastructure improvements.

### 15.2 Camp comparison

Management should be able to view Camp 1 and Camp 2 separately while retaining a consolidated company-wide view.

Shared infrastructure must be identified as shared rather than arbitrarily assigned to one camp.

### 15.3 Infrastructure dependencies

The dashboard should help identify operational dependencies.

For example:

- A power failure affecting communications.
- A water interruption affecting accommodation and kitchens.
- A sanitation failure affecting an entire camp.
- A workshop building problem affecting machinery maintenance.

Where dependencies are known, the system should show the facilities and activities affected.

### 15.4 Historical reporting

Reports should support:

- Facility condition over time.
- Maintenance costs where recorded.
- Repeated defects.
- Maintenance response times.
- Facility availability.
- Inspection history.
- Contractor performance history.
- Infrastructure interruptions.
- Planned versus completed improvements.

Reports must distinguish verified information from estimates and missing data.

### 15.5 Management alerts

Critical facility failures must be brought to both General Managers' attention.

Examples include:

- Major water supply failure.
- Serious electrical fault.
- Significant building safety concern.
- Major communications outage.
- Sanitation failure creating a health risk.
- Facility damage affecting essential operations.

Routine maintenance notifications should not overwhelm the General Managers.

Critical alerts must remain visible until acknowledged and appropriately addressed.

---

## 16. Data Relationships and Integration

### 16.1 Core relationships

The facilities data model must integrate with the existing company-wide architecture.

Principal relationships include:

| Record | Relationship |
|---|---|
| Facility | Camp, physical location, responsible department |
| Building | Facility, camp, occupancy and maintenance records |
| Water installation | Facility, water source, connected buildings and maintenance |
| Power installation | Facility, generator, distribution system and connected assets |
| Sanitation installation | Facility, location, servicing and maintenance |
| Communications installation | Facility, camp, network dependencies and service provider |
| Security installation | Facility, access point, security and maintenance records |
| Fire-safety installation | Facility, equipment, inspection and maintenance |
| Maintenance record | Facility, defect, assigned person or contractor |
| Inspection record | Facility, asset, inspector and findings |
| Infrastructure dependency | Source installation, affected facility or service |
| Facility document | Facility, installation, version and evidence |

### 16.2 Employee integration

Facilities must reference the central employee identity in DM-002.

Maintenance responsibility, reporting persons and inspection personnel must not require duplicate employee records.

### 16.3 Project integration

New buildings and major infrastructure improvements must link to DM-003.

Project responsibilities are divided across the specialist models:
- DM-003 owns project identity, lifecycle/status, project-team appointments, handovers and project-level governance.
- DM-020 owns operational plans, stages, tasks, schedules, progress and work completion.
- DM-019 owns workforce requirements, availability and workforce allocations.

The facilities module must reference the relevant project and operational records without duplicating their planning or allocation structures.

The facilities module receives the completed infrastructure record through an appropriate handover or commissioning process.

### 16.4 Machinery integration

Generators, pumps and other significant machinery must reference DM-004 where they are managed as machinery or equipment assets.

The facilities module records their role in the infrastructure system.

It must not duplicate their technical maintenance history.

### 16.5 Inventory integration

Maintenance materials, spare parts and consumables must reference DM-005.

Where materials are purchased specifically for facility maintenance, the purchase should link to DM-006.

### 16.6 Kitchen integration

Kitchen and dining facilities must link to DM-007.

The kitchen module manages food operations and kitchen workflows.

The facilities module manages the physical building, utilities and infrastructure.

### 16.7 Safety integration

Hazards, incidents, restrictions and emergency events must link to DM-008.

Examples include:

- Unsafe building conditions.
- Electrical hazards.
- Water contamination concerns.
- Sanitation failures.
- Fire hazards.
- Unsafe access to facilities.

### 16.8 Communications integration

Facility defects and outages may generate management notifications or instructions through the communications module.

The facilities record remains the authoritative record of the defect and its resolution.

---

## 17. Data Integrity, Security and Offline Operation

### 17.1 Permanent facility identity

Each significant facility and infrastructure installation must have a permanent internal ID.

Changing its name, responsible person or operational status must not create a new identity.

Replaced installations should retain their historical records and be linked to the replacement where appropriate.

### 17.2 Change history

Important changes must be auditable.

The system should retain:

- Previous value.
- New value.
- User responsible.
- Date and time.
- Reason where appropriate.

This includes changes to ownership, status, location, condition and maintenance responsibility.

### 17.3 Access control

Access must be role-based.

Examples include:

- General Managers: company-wide visibility and management authority.
- Facilities or maintenance personnel: assigned facilities and maintenance records.
- Team Leaders: relevant facilities affecting their work.
- Team Clerks: relevant operational defects and assigned tasks.
- Mechanics: relevant machinery and technical maintenance information.
- Storekeeper: relevant materials and stock transactions.
- Technical administrators: system maintenance without automatic authority to access unrelated confidential company records.

Confidential credentials, network secrets and restricted surveillance material must have separate access controls.

### 17.4 Offline operation

Authorised devices must be able to view relevant facility information and record defects while offline.

Changes must queue for synchronisation when connectivity becomes available.

### 17.5 Synchronisation

The system must prevent duplicate facilities and silent overwriting of records.

Conflicting updates must be preserved and reconciled.

Critical facility status changes and urgent defects should receive priority over large attachments.

### 17.6 Backup and recovery

Facility records, technical documents, diagrams and photographs must be included in the company's backup and recovery arrangements.

The wider architecture must preserve the relationship between facility records and their supporting attachments.

---

## 18. Development Sequence

The facilities module should be developed progressively.

### Phase 1 — Facility register

- Camp and facility records.
- Building register.
- Physical locations and GPS coordinates.
- Photographs.
- Basic operational status.
- Responsible persons.

### Phase 2 — Defects and maintenance

- Facility defect reporting.
- Maintenance records.
- Assignment and follow-up.
- Maintenance history.
- Basic management dashboard.

### Phase 3 — Infrastructure systems

- Water infrastructure.
- Power installations.
- Sanitation.
- Communications infrastructure.
- Security and fire-safety infrastructure.

### Phase 4 — Inspections and dependencies

- Facility condition assessments.
- Inspection schedules.
- Infrastructure dependencies.
- Overdue maintenance alerts.
- Historical reporting.

### Phase 5 — Advanced integration

- Project handover and commissioning.
- External contractor servicing.
- Inventory and purchasing integration.
- Advanced facility reporting.
- Future infrastructure expansion.

The implementation sequence may be adjusted to reflect actual infrastructure priorities.

---

## 19. Acceptance Criteria

The facilities module will be considered ready for initial operational use when:

1. Significant facilities at Camp 1 and Camp 2 can be registered.
2. Shared facilities can be identified correctly.
3. Buildings have individual records where necessary.
4. Facility locations and GPS coordinates can be recorded.
5. Planned infrastructure is distinguishable from operational infrastructure.
6. Facility defects can be reported with photographs and descriptions.
7. Maintenance responsibility and status can be tracked.
8. Completed maintenance remains in historical records.
9. Water infrastructure can be recorded and its operational status monitored.
10. Power infrastructure can be linked to the facilities it supports.
11. Sanitation and drainage defects can be reported.
12. Communications infrastructure and outages can be recorded.
13. Security and fire-safety installations can be documented.
14. Inspection results and outstanding defects can be tracked.
15. Safety hazards link to DM-008.
16. Machinery and equipment records link to DM-004 without duplication.
17. Facility records integrate with projects, inventory and purchasing.
18. Both General Managers can see significant company-wide facility problems.
19. Offline facility reports synchronise without data loss.
20. Supporting documents and photographs remain linked to the correct facility.

---

## 20. Outstanding Decisions and Validation

The following matters remain open:

- Detailed inventory of existing buildings and facilities at both camps.
- Actual water sources, storage capacities and distribution arrangements.
- Current water treatment and testing arrangements.
- Existing power generation and distribution details.
- Planned power farm configuration and implementation.
- Sanitation and wastewater arrangements.
- Current communications equipment inventory.
- Existing security infrastructure and CCTV arrangements, if any.
- Current fire-response equipment and capabilities.
- Facility inspection responsibilities and practical schedules.
- Applicable technical and statutory inspection requirements.
- Whether additional facility maintenance personnel or external service arrangements will be required.

These matters should be established from actual site conditions rather than assumed during software development.

---

## 21. Document Status

**Document ID:** DM-009  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Scope:** Facilities, buildings, water, power, sanitation, communications, security, fire-safety infrastructure, inspections and maintenance.

This document establishes the initial logical data model for the Camp Operations Manager facilities module.

Future revisions must preserve the separation between facilities management, project construction, machinery maintenance, inventory, purchasing and safety management.

