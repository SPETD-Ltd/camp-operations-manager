# DM-021 — Transport, Fleet Operations and Journey Management Data Model

**Document ID:** DM-021  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Document category:** Data Model  
**Project:** Camp Operations Manager

# Part 1 — Purpose, Transport Resources and Fleet Operations

## 1. Purpose

This document defines the data model for company transport, fleet operations and journey management within Camp Operations Manager.

Its purpose is to provide management with reliable information about transport resources, vehicle use, journeys, passengers, cargo movements and transport-related operational requirements.

The system must support the practical coordination of company transport without introducing unnecessary administrative work.

It should help management answer:

- Which vehicles are available?
- Where are they currently located?
- Who is responsible for each vehicle?
- Which journeys are planned or underway?
- What personnel or materials are being transported?
- Which vehicle is required for an upcoming delivery?
- Are there transport delays or vehicle restrictions?
- What transport resources are needed by each project or camp?

This model covers operational transport. Vehicle identity, technical specifications, maintenance and repair history remain governed by DM-004.

## 2. Core principles

Transport management must follow these principles:

1. Each vehicle must have a permanent identity in the company equipment register.
2. Vehicle availability must reflect actual operational conditions.
3. Drivers must hold the appropriate licence and company authorisation.
4. Vehicle assignments and journeys must be traceable.
5. Passenger and cargo movements must be recorded where operationally relevant.
6. Transport requests must be linked to projects, departments or operational requirements.
7. Planned journeys must be distinguishable from completed journeys.
8. Vehicle maintenance and safety restrictions must be respected.
9. Transport records must support offline operation.
10. The system must assist management without independently making company transport decisions.

## 3. Transport resource categories

The system should support different categories of transport resources.

Examples include:

- Company cars.
- Pickup trucks.
- Light utility vehicles.
- Heavy trucks.
- Delivery trucks.
- Personnel transport vehicles.
- Trailers.
- Specialist transport equipment.
- Hired or contracted transport.

The categories must be configurable.

Not every transport resource must be owned by the company.

Hired vehicles and external transport providers may be recorded for the period during which their services are engaged.

## 4. Vehicle identity and ownership

Each company vehicle must link to its permanent equipment record in DM-004.

The transport module must not create a separate vehicle identity.

Relevant information should include:

- Vehicle identification.
- Registration number.
- Make and model.
- Vehicle category.
- Ownership or engagement status.
- Normal operating location.
- Current physical location where known.
- Operational status.
- Assigned department or project.
- Responsible person.
- Relevant transport restrictions.

Changes in vehicle ownership, registration or assignment must preserve historical information.

### 4.1 External vehicles

Hired vehicles and external transport resources should be identifiable separately from company-owned vehicles.

Where appropriate, records should include:

- Owner or service provider.
- Vehicle description.
- Registration or identification.
- Engagement period.
- Agreed transport service.
- Responsible company contact.
- Relevant restrictions.
- Supporting documents.

External vehicle information must not be confused with company asset ownership.

## 5. Vehicle availability

The system must distinguish vehicle ownership from operational availability.

A company vehicle may be owned and registered but unavailable for use.

The initial proposed operational statuses are:

- Available.
- Assigned.
- In use.
- Restricted.
- Under maintenance.
- Out of service.
- Awaiting inspection.
- Not confirmed.

The authoritative technical condition and maintenance status remain in DM-004.

Transport planning should use that information rather than maintaining a separate maintenance record.

### 5.1 Vehicle restrictions

Restrictions may include:

- Mechanical defects.
- Safety concerns.
- Expired registration or required documentation.
- Licence or operating limitations.
- Unavailability of a suitable driver.
- Management restrictions.
- Other operational limitations.

A restricted vehicle must not be treated as fully available.

### 5.2 Vehicle location

The system should maintain the last confirmed vehicle location where practical.

Location information may be obtained from:

- A recorded journey.
- A vehicle movement record.
- A driver update.
- A management confirmation.
- An authorised GPS source, if introduced later.

The system must distinguish a confirmed location from an estimated or outdated location.

Continuous GPS tracking is not an assumed requirement for the initial implementation.

## 6. Driver identity and authorisation

Drivers must be linked to their permanent employee identity in DM-002 where they are company employees.

Contractor drivers must be represented through the appropriate external person or contractor records.

The system should reference the relevant driver information, including:

- Identity.
- Driving licence category.
- Licence number where required.
- Issuing jurisdiction.
- Issue and expiry dates.
- Verification status.
- Company driving authorisation.
- Vehicle categories permitted.
- Relevant restrictions.

A valid driving licence does not automatically establish company authorisation to operate every vehicle.

Company authorisation must follow the principles in DM-018.

### 6.1 Driver suitability

Before a driver is assigned, the system should be able to check:

- Relevant licence category.
- Licence validity.
- Company authorisation.
- Vehicle suitability.
- Restrictions or suspensions.
- Availability.
- Existing commitments.

Driver availability, planned work periods and general workforce allocations must be obtained from DM-019. DM-021 owns the journey-specific selection and recorded assignment of a suitable driver to a particular journey, linked to the relevant employee or contractor identity and, where applicable, the related DM-019 allocation.

The system should identify problems before a journey is approved.

It must not automatically assign a driver merely because their name appears in the employee register.

## 7. Vehicle assignment and responsibility

The system must support both permanent and temporary vehicle assignments.

A vehicle may have a normal responsible driver or department while also being used by other authorised personnel.

The assignment record should contain:

- Vehicle.
- Assigned person or department.
- Assignment type.
- Effective start date.
- Expected end date where applicable.
- Assigning authority.
- Vehicle condition at handover where relevant.
- Return or reassignment information.

Temporary vehicle use must be recorded where necessary for accountability.

A change of driver must not erase previous assignment history.

## 8. Fleet operational overview

Management should have access to a consolidated fleet overview.

It should show:

- Company vehicles.
- Current operational status.
- Last confirmed location.
- Assigned driver or department.
- Planned journeys.
- Vehicles currently in use.
- Vehicles unavailable or restricted.
- Upcoming transport requirements.
- Outstanding return or handover records.

The overview should identify missing or outdated information rather than presenting assumptions as confirmed facts.

**End of Part 1 of 4**
# Part 2 — Transport Requests, Journey Planning and Execution

## 9. Transport requests

The system must support requests for transport arising from company operations.

Requests may include:

- Personnel transport.
- Collection or delivery of materials.
- Equipment movement.
- Supplier collections.
- Movement between camps.
- Project-related transport.
- Administrative journeys.
- Emergency transport.
- Other authorised company journeys.

A transport request should normally identify:

- Requesting person or department.
- Related project, camp or operational activity.
- Purpose of transport.
- Requested date and time.
- Origin.
- Destination.
- Required vehicle category or capability.
- Number of passengers, where applicable.
- Cargo description and estimated quantity, where applicable.
- Priority.
- Special requirements.
- Requested completion time, if relevant.

The request must distinguish essential requirements from preferences.

### 9.1 Request authority

A transport request does not automatically authorise vehicle use or expenditure.

The applicable management authority and delegated responsibilities determine approval.

Routine transport may be handled under established company arrangements.

Unusual, expensive, exceptional or conflicting requirements must be referred to management.

The system must preserve the request, decision, responsible person and any changes.

## 10. Transport scheduling

Transport scheduling must allow management and authorised personnel to coordinate vehicles, drivers and journeys.

A planned journey should include:

- Journey reference.
- Related transport request.
- Vehicle.
- Driver, linked to the relevant employee or contractor identity.
- Related DM-019 workforce allocation, where applicable.
- Origin.
- Destination.
- Planned departure.
- Expected arrival.
- Passenger information where relevant.
- Cargo information where relevant.
- Project or department.
- Purpose.
- Priority.
- Approval status.
- Scheduling notes.

The system should identify obvious scheduling conflicts, including:

- A vehicle already assigned to another journey.
- A driver already committed elsewhere.
- An unavailable or restricted vehicle.
- An invalid or unsuitable driver authorisation.
- Insufficient vehicle capacity.
- Conflicting journey times.

Warnings should help management resolve conflicts.

They must not automatically cancel or reassign existing commitments.

### 10.1 Scheduling changes

Journey plans may change because of:

- Operational priorities.
- Weather.
- Road or access conditions.
- Vehicle availability.
- Driver availability.
- Passenger changes.
- Cargo changes.
- Delays at suppliers or delivery locations.
- Emergency requirements.

The original plan must remain available in the history.

Changes should record who made them, when, why and whether management approval was required.

## 11. Journey records

Each actual journey must have its own record.

A journey may originate from an approved transport request or an authorised operational requirement.

The journey record should include:

- Unique journey ID.
- Vehicle.
- Driver.
- Related request.
- Project or department.
- Origin.
- Destination.
- Actual departure date and time.
- Actual arrival date and time.
- Planned departure and arrival.
- Passengers.
- Cargo.
- Journey purpose.
- Distance, if available.
- Starting and ending odometer readings, where practical.
- Journey status.
- Relevant delays or incidents.
- Supporting photographs or documents.
- Person recording or confirming the journey.

The system must distinguish planned information from actual recorded events.

It must not invent departure times, arrival times or distances when these have not been recorded.

### 11.1 Journey status

The initial proposed journey statuses are:

- Requested.
- Awaiting approval.
- Approved.
- Scheduled.
- Assigned.
- Ready to depart.
- In progress.
- Delayed.
- Arrived.
- Completed.
- Cancelled.
- Aborted.

Status changes must preserve the event history.

For example, a journey that was delayed and subsequently completed must retain the delay information.

A cancelled journey must not disappear from the operational history.

### 11.2 Departure and arrival confirmation

Where practical, the driver or authorised responsible person should confirm departure and arrival.

The system should record:

- Who confirmed the event.
- When it was recorded.
- The actual event time, if different from the recording time.
- Any relevant comments.

If a journey is recorded after returning to connectivity, the system must preserve both the actual event time and the later upload or recording time.

## 12. Passenger transport

The system must support recording personnel transported for operational purposes.

Passenger records should reference existing employee identities in DM-002.

Where non-employees are transported, an appropriate visitor, contractor or external person reference should be used where available.

Passenger information may include:

- Passenger identity.
- Journey.
- Boarding location.
- Destination or drop-off location.
- Passenger category.
- Relevant operational purpose.
- Confirmation of boarding or arrival where required.

The system should support journeys with multiple boarding and drop-off points.

It must not require unnecessary passenger administration for every routine movement.

### 12.1 Passenger safety and accountability

The system should support passenger accountability where appropriate, particularly for:

- Remote work locations.
- Transfers between camps.
- Contractor movements.
- Emergency transport.
- Journeys involving visitors.

Passenger lists must be accessible only to authorised personnel.

The system should not expose personal travel information more widely than operationally necessary.

## 13. Cargo and material transport

The transport module must support the movement of goods, equipment and materials.

Cargo records should link to the relevant inventory, purchasing, delivery or project records where applicable.

Cargo information may include:

- Description.
- Item or material reference.
- Quantity.
- Unit of measurement.
- Weight or volume, if known.
- Loading location.
- Destination.
- Responsible sender.
- Responsible receiver.
- Loading confirmation.
- Delivery confirmation.
- Condition on receipt.
- Discrepancies or damage.
- Supporting photographs or documents.

The system must distinguish between:

1. Goods requested for transport.
2. Goods approved for collection or delivery.
3. Goods loaded.
4. Goods in transit.
5. Goods received.
6. Goods accepted or reported as discrepant.

A journey marked as arrived does not automatically prove that all cargo was received in the correct quantity or condition.

### 13.1 Loading and unloading checks

Where a delivery requires verification, the system should identify the responsible people.

For example:

- The driver may check quantities during loading.
- A technically qualified Team Leader may verify materials on unloading.
- The storekeeper may record goods received into warehouse stock.
- The receiving Team Clerk may acknowledge administrative handover.

The responsibilities depend on the type of delivery.

A Team Clerk must not be treated as a substitute for a technically qualified person when material quality or quantity requires technical verification.

Discrepancies must be recorded and referred to the appropriate responsible person.

The system must not automatically assign blame to the driver, supplier or receiving team.

## 14. Multiple stops and return journeys

A journey may include several stops before reaching its final destination.

The system should support:

- Ordered stops.
- Stop location.
- Planned arrival.
- Actual arrival.
- Departure from each stop.
- Purpose of the stop.
- Passenger boarding or drop-off.
- Cargo collection or delivery.
- Relevant delay or event.

A return journey may be recorded as part of the same transport assignment or as a separate journey, depending on operational requirements.

The system should preserve a clear chronological record either way.

Where a vehicle is used for unrelated work after completing a journey, the subsequent movement should be recorded separately.

## 15. Emergency and exceptional transport

Emergency transport must not be delayed by routine administrative approval requirements.

Examples include:

- Medical evacuation.
- Urgent personnel movement.
- Immediate safety requirements.
- Emergency equipment or material delivery.
- Unexpected operational incidents.

The person authorising or initiating the emergency movement should record the essential information as soon as practical.

The record should include:

- Reason for emergency transport.
- Vehicle and driver.
- Origin and destination.
- Persons or materials transported.
- Time of departure and arrival where known.
- Authorising or initiating person.
- Relevant incident reference.
- Exceptional expenditure where applicable.

Emergency journeys must remain visible in the normal operational and management history.

**End of Part 2 of 4**
# Part 3 — Transport Operations, Fuel, Costs and Operational Control

## 16. Daily transport operations

The system should provide an operational view of transport activities for the current day.

It should help management and authorised personnel identify:

- Vehicles required today.
- Drivers assigned to journeys.
- Journeys awaiting approval.
- Journeys ready to depart.
- Journeys currently underway.
- Expected arrivals.
- Delayed or incomplete journeys.
- Vehicles not returned as expected.
- Unfulfilled transport requests.
- Emergency or exceptional movements.

The operational view should distinguish confirmed information from estimates and missing updates.

It should not assume that a vehicle has returned simply because its scheduled journey time has passed.

## 17. Vehicle handover and return

Where vehicles are shared between drivers or departments, the system should support an appropriate handover record.

A handover may include:

- Vehicle identity.
- Outgoing driver.
- Incoming driver.
- Date and time.
- Odometer reading.
- Fuel level, where recorded.
- General condition.
- Existing damage or defects.
- New defects identified.
- Keys or accessories transferred.
- Acknowledgement by the receiving person.

The amount of detail should be proportionate to the vehicle and circumstances.

Routine use of a vehicle by its normally assigned driver should not require excessive paperwork.

Where damage or a defect is discovered, the information should link to the relevant vehicle record and maintenance or incident process.

## 18. Fuel and consumption records

Transport fuel information must integrate with the company's wider fuel and inventory management.

Relevant records may include:

- Vehicle identity.
- Date and time.
- Fuel type.
- Quantity issued.
- Fuel source or storage location.
- Person receiving fuel.
- Person recording the transaction.
- Odometer reading, where available.
- Project or department.
- Related journey or operational activity.
- Supporting evidence where necessary.

Fuel transactions must link to the appropriate stock and financial records under DM-005 and DM-011.

A fuel issue must not automatically be treated as proof that the fuel was consumed on a particular journey.

### 18.1 Fuel consumption analysis

Where reliable information exists, the system should support analysis of:

- Litres consumed.
- Distance travelled.
- Fuel consumption per kilometre.
- Fuel consumption by vehicle.
- Fuel consumption by project or department.
- Changes in consumption over time.

Consumption calculations must account for missing or unreliable odometer readings and incomplete fuel records.

The system must clearly identify estimates and avoid presenting unreliable calculations as verified facts.

Differences in terrain, road conditions, vehicle load, operating conditions and vehicle condition may affect fuel consumption.

Unusual consumption should trigger review rather than automatic accusations or conclusions about driver behaviour.

## 19. Transport costs

Transport costs should be linked to the appropriate financial and operational records.

Relevant cost categories may include:

- Fuel.
- Vehicle maintenance.
- Repairs.
- Tyres.
- Lubricants and consumables.
- Registration and insurance.
- External transport services.
- Driver or contractor charges.
- Tolls or access charges, where applicable.
- Loading and unloading expenses.
- Other approved transport expenses.

The system should distinguish:

- Estimated costs.
- Approved expenditure.
- Actual recorded expenditure.
- Outstanding commitments.
- External invoices or receipts.

Actual costs should come from the authoritative financial, purchasing, inventory or maintenance records wherever possible.

The transport module must not create duplicate financial transactions simply because a journey has been recorded.

### 19.1 Cost allocation

Transport costs may relate to:

- A specific project.
- A camp.
- A department.
- General company operations.
- Several projects or departments.

The applicable cost allocation must be recorded or derived through approved rules in DM-011.

Where a journey serves several purposes, the allocation method should be transparent and auditable.

The system must distinguish direct costs from shared costs and must not invent allocations where the necessary information is unavailable.

## 20. External transport providers

The company may use external transport services when internal vehicles are unavailable or unsuitable.

External transport records should identify:

- Service provider.
- Contact person.
- Vehicle or transport resource where known.
- Driver where relevant.
- Service description.
- Origin and destination.
- Cargo or passengers.
- Agreed service date.
- Quoted or agreed price.
- Approval.
- Actual service completion.
- Invoice or receipt.
- Payment reference where available.
- Performance or delivery issues.

External services must link to the appropriate supplier and purchasing records under DM-006.

A transport service provider must not automatically be treated as a supplier of physical goods.

Where the same organisation provides both goods and transport, the relevant records should distinguish the different services.

## 21. Delays, interruptions and operational problems

The system must allow transport delays and interruptions to be recorded without creating unnecessary reporting burdens.

Possible causes include:

- Weather.
- Flooding.
- Road damage.
- Poor access.
- Vehicle breakdown.
- Traffic or congestion.
- Driver unavailability.
- Supplier delays.
- Loading or unloading problems.
- Cargo discrepancies.
- Safety concerns.
- External restrictions.
- Other operational circumstances.

A delay record should include, where practical:

- Journey reference.
- Time the problem occurred.
- Reported cause.
- Person reporting it.
- Current situation.
- Expected impact.
- Revised estimated arrival, if known.
- Action taken.
- Supporting photographs or documents.

The original planned arrival must remain visible when an estimated arrival changes.

A delay report must not automatically assign fault.

### 21.1 Escalation

Significant transport problems should be brought to management attention.

Examples include:

- A vehicle stranded in a remote location.
- A serious breakdown.
- An accident or injury.
- A vehicle carrying personnel that cannot be contacted.
- A major delivery delay affecting project operations.
- Loss or damage of significant cargo.
- A safety restriction affecting planned work.

Routine minor delays should remain within normal operational reporting.

The system should support escalation according to severity and delegated authority.

## 22. Accidents, damage and incidents

Transport-related accidents and incidents must link to the relevant safety and incident management records in DM-008.

The transport record should retain the operational context, including:

- Vehicle.
- Driver.
- Journey.
- Date, time and location.
- Passengers.
- Cargo.
- Description of the event.
- Immediate actions.
- Relevant photographs.
- Incident reference.
- Follow-up status.

The incident management record remains authoritative for investigation and safety follow-up.

The transport module must not create a competing investigation record.

Damage identified without an accident may be recorded against the vehicle and linked to the maintenance process in DM-004.

## 23. Vehicle operating documentation

The system should support tracking documents required for lawful and authorised vehicle operation.

Examples may include:

- Registration.
- Insurance.
- Roadworthiness or inspection certificates where applicable.
- Other required permits.
- Relevant operating approvals.

Records should include issue and expiry dates, document references, verification status and supporting attachments.

The system should provide advance warnings for approaching expiry dates.

Expired or invalid documentation should trigger the appropriate operational warning or restriction according to company policy and applicable law.

The system must not assume that a document remains valid merely because it was valid when first entered.

## 24. Transport reporting

Management should be able to review transport activity over selected periods.

Useful reports may include:

- Vehicle availability.
- Vehicle utilisation.
- Journeys completed.
- Journeys delayed or cancelled.
- Outstanding transport requests.
- Passenger movements where authorised.
- Cargo movements and delivery confirmation.
- Fuel usage.
- Transport expenditure.
- External transport services.
- Vehicle downtime affecting transport.
- Unresolved incidents or discrepancies.

Reports should support filtering by:

- Date range.
- Camp.
- Project.
- Vehicle.
- Driver.
- Department.
- Journey status.
- Transport category.

Reports must distinguish recorded facts, calculated values, estimates and missing information.

Access to passenger and sensitive incident information must follow the relevant permissions.

**End of Part 3 of 4**
# Part 4 — Governance, Data Relationships, Offline Operation and Implementation

## 25. Management authority and responsibilities

Transport operations must follow the company's established management structure.

The two General Managers retain overall authority for company transport policy, vehicle allocation priorities, exceptional journeys, significant expenditure and decisions affecting company-wide operations.

Their responsibilities include:

- Establishing transport priorities.
- Approving exceptional or significant transport requirements.
- Resolving conflicts between projects and departments.
- Approving external transport arrangements where required.
- Authorising exceptional expenditure.
- Deciding vehicle allocation changes.
- Establishing delegated transport authority.
- Reviewing significant transport incidents and unresolved problems.

The system must allow both General Managers to access the complete company transport information.

### 25.1 Team Leaders

Team Leaders may:

- Identify transport requirements for their projects.
- Recommend vehicles and drivers.
- Coordinate operational loading and unloading.
- Confirm delivery or collection requirements.
- Report delays and transport problems.
- Confirm completion of project-related transport activities.
- Identify changes in transport requirements.

Team Leaders must not automatically receive authority to allocate company vehicles outside their delegated responsibilities.

### 25.2 Team Clerks

Team Clerks may provide administrative coordination for assigned projects or missions.

Their responsibilities may include:

- Preparing transport requests.
- Recording passenger or cargo information.
- Coordinating approved transport arrangements.
- Recording departure and arrival confirmations.
- Following up on outstanding deliveries.
- Reporting delays and discrepancies.
- Maintaining administrative records.

A Team Clerk must not be treated as a driver, vehicle inspector or technical verifier unless separately qualified and authorised.

### 25.3 Drivers

Drivers are responsible for the operational use of vehicles assigned to them.

Their responsibilities include:

- Operating vehicles within their licence and authorisation.
- Reporting defects and safety concerns.
- Confirming journey events where practical.
- Reporting delays, incidents and delivery problems.
- Recording relevant vehicle readings.
- Following authorised transport instructions.
- Ensuring passengers and cargo are handled appropriately.

The system must make reporting practical on Android devices, including voice input and photographs where useful.

## 26. Delegated authority and emergency decisions

Transport authority may be delegated by the General Managers.

Delegation must identify:

- Person or role receiving authority.
- Scope of authority.
- Relevant vehicle or transport category.
- Financial or operational limits, where applicable.
- Effective period.
- Conditions or restrictions.
- Authorising manager.

Delegated authority must be configurable and auditable.

Emergency transport must remain possible without waiting for routine approval.

Where an emergency decision is made outside normal procedures, the person responsible must record the decision and essential details as soon as practical.

The system must preserve the distinction between an emergency action and a normal approved transport arrangement.

## 27. Relationships with other data models

DM-021 must integrate with existing data models rather than create duplicate records.

| Related model | Relationship |
|---|---|
| DM-001 — Core Data Model | Company, locations, identity and common records |
| DM-002 — Employee and Employment | Employee and driver identity |
| DM-003 — Projects and Work Assignments | Project-related transport requirements |
| DM-004 — Machinery, Equipment and Maintenance | Vehicle identity, condition, maintenance and availability |
| DM-005 — Inventory and Stock Management | Fuel and material stock movements |
| DM-006 — Purchasing, Suppliers and Deliveries | Supplier collections, deliveries and external services |
| DM-008 — Health, Safety and Incident Management | Accidents, injuries and safety incidents |
| DM-010 — Communications, Instructions and Reporting | Transport instructions, updates and reports |
| DM-011 — Financial Management and Accounting | Transport expenditure and cost allocation |
| DM-014 — Documents, Attachments and Records | Supporting documents and photographs |
| DM-015 — Notifications, Alerts and Events | Journey alerts, delays and expiry warnings |
| DM-016 — User Accounts, Roles and Permissions | Access control and accountability |
| DM-017 — System Configuration and Business Rules | Transport categories, statuses and configurable rules |
| DM-018 — Training, Competency and Authorisations | Driver licences, qualifications and authorisations |
| DM-019 — Workforce Planning and Resource Availability | Driver availability and workforce assignments |
| DM-020 — Operational Scheduling and Task Management | Transport tasks, dependencies and operational scheduling |

DM-021 owns transport requests, journey planning, journey-specific vehicle and driver links, journey execution and transport history. It must reuse the employee and contractor identities, driver availability and workforce allocation information supplied by the related models. A journey-specific driver field must not create a duplicate employee identity or general workforce-allocation record.

Additional models may be linked as the platform develops.

## 28. Data integrity and audit history

Transport records must preserve their history.

The system must retain:

- Original transport requests.
- Approval or rejection decisions.
- Vehicle and driver assignments.
- Planned journey details.
- Actual departure and arrival events.
- Passenger and cargo records.
- Changes to journey plans.
- Delay and incident reports.
- Delivery confirmations.
- Cancellations and reasons.
- Relevant cost references.
- User actions and timestamps.

Changes must identify who made them and when.

Important original information must not be silently overwritten.

Corrections must preserve the original entry and record the reason for correction.

Cancelled journeys and completed transport requests must remain available for historical reporting.

## 29. Offline operation and synchronisation

Transport operations must remain usable when internet access or the central server is unavailable.

Authorised devices should be able to:

- View relevant cached vehicle and driver information.
- View assigned journeys.
- Record transport requests.
- Record departure and arrival.
- Record passenger and cargo information.
- Report delays and incidents.
- Capture photographs and supporting information.
- Queue changes for later synchronisation.

Each offline record must retain:

- Originating device.
- User identity.
- Actual event date and time where known.
- Recording date and time.
- Synchronisation status.

When connectivity returns, records must synchronise without duplication or silent overwriting.

Conflicts involving vehicle assignments, driver availability, approvals or journey changes must be identified for resolution.

The system must distinguish an event that actually occurred offline from the later time at which the server received the record.

## 30. Notifications and alerts

The system should generate relevant alerts for:

- Transport requests awaiting approval.
- Journeys approaching departure.
- Delayed journeys.
- Expected arrivals not confirmed.
- Vehicles not returned as expected.
- Driver authorisation or licence problems.
- Vehicle restrictions.
- Expiring vehicle documentation.
- Significant delivery discrepancies.
- Transport incidents requiring management attention.

Alerts must be proportionate to their importance.

Critical safety or operational alerts must not be hidden by ordinary notification settings.

A notification must not be treated as proof that the recipient has read or acknowledged the underlying information.

## 31. Privacy and access control

Transport information must be accessible according to operational responsibility.

General Managers have full company-wide access.

Other roles should have access appropriate to their duties.

Examples:

- Team Leaders access transport information relevant to their projects.
- Team Clerks access assigned missions and administrative records.
- Drivers access their assigned journeys and relevant instructions.
- Mechanics access vehicle defect and maintenance information relevant to their work.
- Accountants access relevant transport expenditure and supporting financial records.

Passenger information, personal details and incident information must receive appropriate protection.

All sensitive access and administrative changes must be auditable.

## 32. Implementation requirements

The initial implementation should provide:

1. Integration with the existing vehicle register in DM-004.
2. Driver identity linked to DM-002.
3. Licence and authorisation checks linked to DM-018.
4. Basic vehicle availability and assignment.
5. Transport requests.
6. Journey scheduling and assignment.
7. Planned and actual departure and arrival records.
8. Passenger and cargo information where relevant.
9. Multiple stops and delivery confirmation.
10. Fuel transaction references.
11. Transport delay and incident reporting.
12. External transport provider records.
13. Basic fleet and journey dashboards.
14. Notifications for important operational events.
15. Links to purchasing, inventory and financial records.
16. Role-based access and audit history.
17. Offline data entry and synchronisation.
18. Reporting by vehicle, driver, project, camp and period.
19. Configurable categories, statuses and operational rules.
20. A practical Android interface for drivers and field personnel.

The implementation should begin with essential operational workflows.

Advanced GPS tracking, route optimisation, automated fuel analytics and sophisticated fleet telematics should remain optional future capabilities.

The company should not be required to purchase expensive tracking hardware or maintain continuous internet connectivity merely to use basic transport management.

## 33. Open design questions

The following details should be confirmed during detailed design:

- Which vehicles require formal assignment records?
- Which routine journeys can be recorded without advance scheduling?
- What information should drivers enter at departure and return?
- Whether odometer readings should be mandatory for particular vehicle categories.
- Whether GPS location services will be introduced.
- How vehicle handovers should work in practice.
- Which journeys require passenger lists.
- Which deliveries require loading and unloading verification.
- How external transport services should be approved and reconciled.
- Which fuel records can be obtained from existing operational processes.
- Which vehicle documents require expiry alerts.
- How journey conflicts should be presented to management.
- Which transport reports are required initially.

These decisions should be based on actual company workflows and tested during pilot use.

## 34. Completion criteria

The DM-021 data model will be ready for detailed technical design when:

- Vehicle records are linked to the authoritative equipment register.
- Driver identities and authorisations are properly referenced.
- Transport requests and approvals are clearly represented.
- Vehicle and driver assignments are traceable.
- Planned journeys can be distinguished from actual journeys.
- Passenger and cargo movements can be recorded appropriately.
- Deliveries and discrepancies can be followed through to resolution.
- Fuel and transport costs link to authoritative records.
- Delays, incidents and cancellations preserve their history.
- Management authority and delegated responsibilities are defined.
- Offline operation and synchronisation are supported.
- Access control and audit requirements are clear.
- Initial implementation priorities are agreed.

**End of Part 4 of 4**

**End of DM-021 — Transport, Fleet Operations and Journey Management Data Model.**
