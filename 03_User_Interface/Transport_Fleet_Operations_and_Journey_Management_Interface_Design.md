# UI-012 — Transport, Fleet Operations and Journey Management Interface Design

**Document ID:** UI-012  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Document type:** User Interface Design  
**Scope:** Company vehicles, fleet operations, transport requests, drivers, journeys, fuel, inspections and transport safety

# Part 1 — Fleet Overview, Vehicle Records and Availability

## 1. Purpose

This document defines the user interface requirements for transport and fleet operations within Camp Operations Manager.

The system should provide management with a reliable overview of company vehicles, their locations, availability, assignments, condition and operational use.

It should support practical journey planning and recording without creating unnecessary paperwork for drivers or other personnel.

## 2. Design principles

The transport interface should follow these principles:

- Maintain one reliable record for each vehicle.
- Make vehicle availability and restrictions visible.
- Record assignments and movements.
- Support simple journey records.
- Preserve vehicle inspection and maintenance history.
- Connect fuel and operating information to the correct vehicle.
- Support mobile and offline operation.
- Make transport-related safety information accessible.
- Avoid duplicate vehicle and employee records.
- Keep management decisions and changes traceable.

The system should assist management without automatically making operational decisions that require human judgement.

## 3. Intended users

The transport interface should support:

- General Managers.
- Drivers.
- Team Leaders.
- Team Clerks.
- Mechanics.
- Authorised transport personnel.
- Other employees who request or coordinate transport.

Permissions should reflect each user's responsibilities.

Drivers should have a simple operational interface, while General Managers should have company-wide fleet oversight.

## 4. Fleet dashboard

The main fleet dashboard should provide a company-wide overview of transport resources.

It should display:

- Registered vehicles.
- Vehicles available for use.
- Vehicles currently assigned.
- Vehicles currently on a journey.
- Vehicles under maintenance.
- Vehicles restricted or unavailable.
- Vehicle location, where known.
- Outstanding defects.
- Upcoming inspections or maintenance.
- Significant transport problems.

Both General Managers should be able to see the complete fleet.

The dashboard should support filtering by camp, vehicle type, availability, assignment and location.

Important safety restrictions must remain visible regardless of ordinary dashboard filters.

## 5. Vehicle register

The system should maintain a central register of company vehicles.

Each vehicle should have a unique internal record.

The register should support:

- Vehicle ID.
- Registration number.
- Make and model.
- Vehicle type.
- Year, where known.
- Ownership or lease status.
- Current camp or location.
- Assigned driver, where applicable.
- Current condition.
- Availability status.
- Photographs.
- Supporting documents.
- Maintenance history.

Vehicle identity should remain stable even when its driver, camp or project assignment changes.

Vehicles should not be deleted when sold, retired or written off. Their historical records should remain available.

## 6. Vehicle categories

The system should support configurable vehicle categories.

Examples include:

- Passenger vehicles.
- Pickups and utility vehicles.
- Light trucks.
- Heavy trucks.
- Dump trucks.
- Buses and personnel transport.
- Trailers.
- Special-purpose vehicles.
- Other transport equipment.

Machinery records should remain in the machinery and equipment module where appropriate.

The system should allow links between vehicles and machinery when they are used together for transport or operational support.

## 7. Vehicle details

Opening a vehicle record should display its principal information.

The main view should include:

- Vehicle identity.
- Registration.
- Make and model.
- Vehicle photographs.
- Current location.
- Assigned driver.
- Current availability.
- Current journey or assignment.
- Latest inspection.
- Outstanding defects.
- Maintenance status.

Important warnings should appear prominently.

A vehicle with an unresolved safety restriction must not appear as normally available.

## 8. Vehicle availability

The system should distinguish vehicle condition from operational availability.

Suggested availability statuses:

- Available.
- Assigned.
- On journey.
- Temporarily unavailable.
- Under inspection.
- Under maintenance.
- Restricted.
- Out of service.
- Retired.

The interface should show why a vehicle is unavailable and, where known, when it may become available again.

An estimated return time must be identified as an estimate rather than a confirmed fact.

The system should not automatically mark a vehicle available simply because a scheduled journey has ended.

## 9. Vehicle location

The system should record the latest known vehicle location where available.

Location information may come from:

- Manual driver updates.
- Journey departure and arrival records.
- Vehicle handover.
- Camp or project assignment.
- GPS integration in the future.

The interface should distinguish a confirmed current location from the last recorded location.

It must not imply live tracking when no live tracking system exists.

Where coordinates are available, authorised users should be able to open the location in Google Maps.

The mapping provider should remain replaceable in the future.

## 10. Vehicle assignment

The system should support assigning vehicles to:

- A driver.
- A camp.
- A project.
- A department.
- A particular transport task.
- A temporary operational requirement.

An assignment should record:

- Vehicle.
- Assigned person or responsible team.
- Purpose.
- Origin and destination, where relevant.
- Start date and time.
- Expected end.
- Actual return or release.
- Authorising person, where required.

Assignments should remain historical records.

Changing an assignment must not erase the previous assignment.

## 11. Driver information

Drivers should be linked to the central employee register.

The transport interface should not create separate employee identities.

The driver view should provide relevant information such as:

- Employee identity.
- Driving licence details.
- Authorised vehicle categories.
- Licence expiry.
- Relevant restrictions.
- Training or competency information.
- Current vehicle assignment.

Licence and authorisation records should link to the training, competency and authorisation data model.

An employee's general driving experience must not automatically be treated as authorisation to operate every vehicle type.

## 12. Vehicle handover

The system should support recording a vehicle handover between drivers or responsible persons.

A handover may include:

- Vehicle identity.
- Outgoing driver.
- Incoming driver.
- Date and time.
- Odometer reading.
- Fuel level, where known.
- Visible condition.
- Existing damage or defects.
- Photographs.
- Outstanding restrictions.

The interface should make it easy to record important changes in vehicle condition.

A handover should not require a lengthy form for every routine movement.

## 13. Vehicle inspections

The system should support simple vehicle inspection records.

Inspection requirements should depend on vehicle type and operational use.

A record may include:

- Vehicle.
- Inspection date.
- Person conducting the inspection.
- General condition.
- Tyres.
- Lights.
- Brakes.
- Steering.
- Visible leaks.
- Safety equipment.
- Other relevant observations.
- Defects identified.
- Photographs.

The system should allow suitable inspection templates to be configured.

It should not impose identical inspection checklists on every type of vehicle.

## 14. Defect reporting

Drivers and authorised personnel should be able to report vehicle defects quickly.

The interface should support:

- Vehicle identification.
- Description of the defect.
- Photograph.
- Voice recording.
- Date and time.
- Reporting person.
- Operational impact.
- Whether the vehicle has been stopped or restricted.

Serious safety defects should be clearly identified.

The defect should be linked to the vehicle's maintenance history.

## 15. Vehicle condition and restrictions

The system should distinguish between ordinary defects and safety-critical restrictions.

Examples of restrictions include:

- Vehicle must not be driven.
- Vehicle may be moved only for repair.
- Vehicle may be used only under specified conditions.
- Vehicle is awaiting inspection.
- Vehicle is awaiting specialist repair.

The restriction should identify:

- Reason.
- Person imposing it.
- Date and time.
- Required corrective action.
- Person authorised to review it.
- Conditions for returning the vehicle to service.

A driver must not be able to bypass an active safety restriction by changing an ordinary assignment.

## 16. Acceptance criteria

The first fleet interface prototype should demonstrate that:

- Management can view the complete company fleet.
- Vehicles have unique persistent records.
- Vehicle condition and availability are distinct.
- Current and last-known locations are distinguishable.
- Vehicle assignments are recorded historically.
- Driver identities link to the central employee register.
- Licence and authorisation information is accessible.
- Vehicle handovers can be recorded.
- Inspections and defects can be reported easily.
- Photographs and voice reports are supported.
- Safety restrictions remain visible.
- Restricted vehicles cannot be treated as normally available.
- The interface works on mobile and desktop devices.
- Essential vehicle records remain available offline.

**End of Part 1 of 4.**
# Part 2 — Transport Requests, Journey Planning and Driver Operations

## 17. Purpose

This section defines the interface requirements for requesting transport, planning journeys and recording driver activities.

The system should help management coordinate transport efficiently while keeping drivers' responsibilities clear.

It should support simple operational workflows without turning ordinary vehicle movements into excessive administration.

## 18. Transport requests

The system should provide a common transport request interface.

Requests may concern:

- Personnel transport.
- Collection or delivery of materials.
- Supplier visits.
- Equipment movements.
- Project support.
- Camp transfers.
- Other authorised company activities.

A request should capture:

- Requesting person.
- Department, camp or project.
- Purpose.
- Origin.
- Destination.
- Required date and time.
- Number of passengers, where applicable.
- Cargo or equipment details, where relevant.
- Priority.
- Special requirements.

The interface should allow a request to be submitted quickly.

## 19. Request review and approval

Transport requests should be reviewed by authorised management or delegated personnel.

The system should distinguish:

- Submitted.
- Under review.
- Approved.
- Rejected.
- Scheduled.
- Assigned.
- Completed.
- Cancelled.

The record should identify the person who made the decision and any relevant reason.

The system should not automatically approve a request simply because a vehicle appears available.

Management must retain control over operational priorities and resource allocation.

## 20. Transport planning

The planning interface should provide an overview of approved transport requirements.

It should display:

- Requested journeys.
- Required dates and times.
- Origin and destination.
- Vehicle requirements.
- Passenger or cargo requirements.
- Assigned vehicle.
- Assigned driver.
- Scheduling conflicts.
- Outstanding approval.

The interface should help management identify possible conflicts but should not automatically decide which project or activity takes priority.

## 21. Vehicle and driver assignment

An authorised user should be able to assign a suitable vehicle and driver to an approved journey.

The system should check relevant information, including:

- Vehicle availability.
- Vehicle restrictions.
- Driver availability.
- Driving licence validity.
- Vehicle-category authorisation.
- Existing assignments.
- Journey timing.

Warnings should identify conflicts or missing authorisations.

The system should not treat a warning as a substitute for management review.

A person must not be assigned to operate a vehicle category for which they lack the required authorisation.

## 22. Journey record

Each planned journey should have a unique reference.

The journey record should include:

- Journey reference.
- Purpose.
- Requesting person.
- Authorising person, where applicable.
- Vehicle.
- Driver.
- Origin.
- Destination.
- Planned departure.
- Planned arrival.
- Actual departure.
- Actual arrival.
- Passengers, where relevant.
- Cargo, where relevant.
- Related project or department.

The interface should distinguish planned times from actual times.

An estimated arrival time must not be presented as a confirmed arrival.

## 23. Journey status

Suggested journey statuses include:

- Requested.
- Awaiting approval.
- Approved.
- Scheduled.
- Ready to depart.
- In progress.
- Delayed.
- Arrived.
- Completed.
- Cancelled.
- Interrupted.

The system should preserve the history of status changes.

A journey should not be marked completed merely because its planned arrival time has passed.

Actual completion should be confirmed by an authorised user or recorded through the appropriate arrival process.

## 24. Departure recording

The driver interface should provide a simple departure action.

At departure, the system should record:

- Journey.
- Vehicle.
- Driver.
- Date and time.
- Odometer reading, where available.
- Fuel level, where recorded.
- Passenger count, where relevant.
- Cargo details, where relevant.
- Initial vehicle condition.
- Any relevant departure notes.

The system should avoid requiring drivers to enter information already available in the vehicle or journey record.

## 25. Arrival recording

The driver should be able to record arrival through a simple action.

The arrival record should support:

- Arrival date and time.
- Actual destination.
- Odometer reading.
- Vehicle condition.
- New defects.
- Cargo or delivery status.
- Relevant photographs.
- Additional notes.

The system should calculate the difference between planned and actual times where useful.

It should distinguish a recorded arrival from an estimated or inferred arrival.

## 26. Journey changes and delays

The interface should allow drivers to report changes during a journey.

Examples include:

- Delayed departure.
- Road closure.
- Difficult access.
- Vehicle problem.
- Weather conditions.
- Changed destination.
- Additional operational requirement.
- Other unexpected circumstances.

Drivers should be able to submit a short voice message or photograph.

Management should be notified when a change has significant operational consequences.

The original journey plan must remain preserved.

Any authorised change should be recorded with its reason and responsible person.

## 27. Journey safety

The interface should support basic journey safety information.

Before departure, relevant warnings may include:

- Vehicle restriction.
- Driver authorisation issue.
- Known route hazard.
- Weather-related warning.
- Passenger or cargo limitation.
- Outstanding vehicle defect.

The system should make critical warnings visible before departure.

It should not allow an ordinary user to override a safety restriction.

Where a journey becomes unsafe, the driver should be able to stop and report the problem immediately.

## 28. Route and location information

The system should allow authorised users to view journey origin, destination and relevant route information.

Where suitable, Google Maps should initially provide navigation.

The system should preserve the ability to use another map provider or an in-app map in the future.

The journey record should preserve the intended origin and destination even if the route changes.

The system should not claim to provide live vehicle tracking unless an actual tracking integration is implemented.

## 29. Multi-stop journeys

Some journeys may involve several stops.

The interface should support recording:

- Starting point.
- Intermediate stops.
- Final destination.
- Stop purpose.
- Arrival and departure times, where useful.
- Relevant cargo or passenger changes.

The system should preserve the sequence of stops.

It should not require a separate journey record for every ordinary stop within one continuous transport assignment.

Separate journeys may be recorded where operational responsibility or purpose changes substantially.

## 30. Passenger transport

Where a journey transports personnel, the system should support recording the passengers.

The passenger record should link to the central employee register.

The interface should avoid creating duplicate employee identities.

Where passenger lists are required, they should be accessible only to authorised users.

The system should distinguish employees, authorised contractors and other passengers where relevant.

Passenger information should not be exposed unnecessarily in general fleet reports.

## 31. Cargo and delivery transport

Where a vehicle transports materials, equipment or goods, the journey should link to the relevant inventory, purchasing or delivery records.

The transport record may include:

- Cargo description.
- Quantity.
- Unit.
- Origin.
- Destination.
- Related delivery or purchase reference.
- Loading responsibility.
- Receiving person.
- Delivery confirmation.
- Discrepancy or damage report.

The system should avoid entering the same delivery information independently in several modules.

The authoritative delivery record should remain in the relevant purchasing or inventory workflow.

## 32. Driver interface

The driver interface should be simple and practical on mobile devices.

It should prioritise:

- Assigned vehicle.
- Current journey.
- Departure action.
- Arrival action.
- Defect reporting.
- Route and destination.
- Important safety warnings.
- Contact with responsible management.

The interface should avoid unnecessary text entry while driving.

Drivers must not be encouraged to interact with the application while operating a moving vehicle.

Where a report is needed during a journey, it should be made only when safe to do so.

## 33. Acceptance criteria

The transport request and journey interface should be tested to confirm that:

- Transport requests can be submitted easily.
- Requests can be reviewed and approved.
- Scheduling conflicts are visible.
- Vehicle and driver assignments are recorded.
- Licence and authorisation checks are supported.
- Journeys have unique references.
- Planned and actual times remain distinct.
- Departure and arrival can be recorded simply.
- Delays and route changes can be reported.
- Safety restrictions remain visible.
- Multi-stop journeys can be recorded.
- Passenger information links to central employee records.
- Cargo movements link to authoritative delivery records.
- Drivers can use the interface without unnecessary data entry.
- Journey history remains accessible.

**End of Part 2 of 4.**
# Part 3 — Fuel, Maintenance, Vehicle Costs and Incident Management

## 34. Purpose

This section defines the interface requirements for managing vehicle operating costs, fuel records, maintenance coordination and transport-related incidents.

The objective is to maintain reliable vehicle records and give management a clear understanding of fleet condition and operating expenditure.

The interface should remain practical for drivers, mechanics and administrative personnel.

## 35. Fuel management overview

The system should provide a fuel management interface for recording vehicle fuel consumption.

Fuel records should be linked to the relevant vehicle and, where applicable, its project, camp or department.

The interface should support manual entry from the beginning.

Future integration with a digital fuel pump or tank monitoring system may be considered when the planned equipment is installed.

The system must not assume that digital fuel measurement or automatic vehicle monitoring already exists.

## 36. Fuel transaction records

A fuel transaction should support:

- Vehicle identification.
- Date and time.
- Quantity supplied in litres.
- Driver or operator.
- Person dispensing the fuel.
- Fuel source or storage location.
- Camp or operating location.
- Project or cost centre.
- Odometer reading, where available.
- Relevant notes.

The interface should distinguish fuel issued to a vehicle from fuel purchased and received into company storage.

These are separate transactions and should not be confused.

## 37. Fuel history and consumption

The vehicle record should provide access to its fuel history.

Where sufficient reliable information exists, the system may calculate:

- Total fuel issued.
- Fuel issued over a selected period.
- Average consumption.
- Consumption per distance travelled.
- Consumption per operating hour, where appropriate data exists.
- Fuel expenditure.

The system must identify incomplete or unreliable readings.

It should not present consumption calculations as authoritative where odometer readings, operating hours or fuel quantities are missing.

Unexpected consumption should be treated as information requiring review, not automatic evidence of misuse or poor performance.

## 38. Fuel storage and replenishment links

Fuel storage and replenishment records should remain connected to the inventory and purchasing modules.

The fleet interface should allow authorised users to view relevant fuel availability information.

Where a fuel shortage may affect scheduled journeys, the system should provide a warning.

It should not duplicate the warehouse's authoritative stock balance.

## 39. Vehicle maintenance overview

The fleet dashboard should provide a clear view of vehicle maintenance condition.

Suggested maintenance indicators include:

- No known maintenance issue.
- Maintenance approaching.
- Maintenance due.
- Maintenance in progress.
- Vehicle restricted.
- Vehicle out of service.
- External repair pending.

Maintenance information should link to the central machinery, equipment and maintenance records.

The same vehicle should not have separate conflicting maintenance histories in different modules.

## 40. Maintenance scheduling

The interface should support maintenance planning using available information.

This may include:

- Recorded service dates.
- Odometer readings.
- Operating hours, where applicable.
- Recorded defects.
- Previous maintenance.
- Manufacturer recommendations, where available.
- Workshop assessment.

Maintenance intervals should be configurable and based on verified requirements.

The system should not invent fixed service intervals for vehicles.

Authorised personnel should be able to record the next expected service and the reason for its scheduling.

## 41. Workshop coordination

Vehicle maintenance should link to the workshop workflow.

The interface should support:

- Defect report.
- Initial assessment.
- Work required.
- Assigned mechanic or external service provider.
- Parts and materials required.
- Repair progress.
- Completion record.
- Return-to-service confirmation.

Mechanics should be able to record their work without unnecessary administrative steps.

For ordinary cars and light vehicles, routine oil and filter servicing may be recorded internally.

Specialist repairs may be assigned to an external dealership or qualified service provider.

## 42. Internal and external maintenance history

The vehicle record should preserve maintenance history regardless of who performed the work.

For external repairs, the record should support:

- Service provider or dealership.
- Date.
- Work performed.
- Parts replaced.
- Cost.
- Invoice or supporting document.
- Recommendations.
- Next service information.

For internal work, the record should identify the responsible mechanic and relevant work performed.

The system should make it possible to review the complete maintenance history from one vehicle record.

## 43. Vehicle defects and restrictions

Drivers and authorised personnel should be able to report vehicle defects.

A report should support:

- Vehicle.
- Reporter.
- Date and time.
- Defect description.
- Photograph or voice report.
- Severity.
- Immediate action taken.
- Relevant journey or project.

Defects should be reviewed by authorised personnel.

A serious defect must be capable of placing the vehicle under restriction or out of service.

The system must prevent an ordinary availability update from overriding an active safety restriction.

Only authorised personnel should release a vehicle from a safety-related restriction after appropriate assessment.

## 44. Vehicle inspections

The interface should support practical vehicle inspections.

Inspection records may include:

- General condition.
- Tyres.
- Lights.
- Brakes.
- Steering.
- Fluid levels.
- Visible damage.
- Safety equipment.
- Other relevant items.

Inspection requirements should be configurable according to vehicle type and company procedure.

The system should avoid imposing a lengthy inspection form for every minor movement.

The inspection interface should make significant defects easy to report and escalate.

## 45. Operating costs

The vehicle record should provide access to relevant operating costs.

These may include:

- Fuel.
- Routine servicing.
- Repairs.
- Replacement parts.
- Tyres.
- External maintenance.
- Registration and insurance, where recorded.
- Other vehicle-related expenditure.

Each expense should link to its supporting financial or purchasing record where available.

The system should distinguish actual recorded expenditure from estimates and pending commitments.

It should not treat a maintenance request or quotation as a completed expense.

## 46. Project and cost-centre allocation

Vehicle operating costs should be associated with the appropriate project, camp, department or cost centre where reliable information exists.

The system should preserve the distinction between:

- Physical vehicle location.
- Journey destination.
- Project served.
- Department responsible.
- Financial cost allocation.

A vehicle may serve several projects during a reporting period.

The system should support appropriate allocation without automatically assigning all expenditure to the vehicle's usual camp or department.

Financial allocation rules will be developed with the wider financial management module.

## 47. Transport incidents and accidents

Transport incidents should link to the Health, Safety and Incident Management module.

The interface should support recording:

- Vehicle.
- Driver.
- Journey reference.
- Date and time.
- Location.
- Persons involved.
- Description.
- Injuries, where relevant.
- Vehicle or property damage.
- Photographs.
- Immediate action.
- Notifications.
- Follow-up and investigation.

The system should distinguish an incident report from a completed investigation.

Sensitive medical information must remain subject to the permissions defined in the health and safety architecture.

## 48. Breakdown and roadside assistance

The driver should have a simple way to report a breakdown or vehicle problem.

The report should identify:

- Vehicle.
- Journey.
- Current reported location.
- Nature of the problem.
- Whether passengers are affected.
- Whether the vehicle is safe to remain where it is.
- Assistance required.
- Photographs or voice description.

The system should notify the appropriate responsible personnel.

A reported location must be labelled according to its source and time.

The system must not present a manually reported location as live GPS tracking.

## 49. Vehicle replacement and disposal

The vehicle register should support changes in fleet ownership and operational status.

Where a vehicle is sold, transferred, written off or permanently retired, its historical records should remain available.

The system should record:

- Change of status.
- Effective date.
- Reason.
- Authorising person.
- Transfer or disposal details.
- Relevant supporting documents.

Historical journeys, maintenance and expenditure must remain linked to the original vehicle record.

Vehicle records should not be deleted merely because the vehicle is no longer in service.

## 50. Acceptance criteria

The fuel, maintenance and incident interface should be tested to confirm that:

- Fuel transactions can be recorded manually.
- Fuel records distinguish vehicle issues from storage receipts.
- Fuel history is accessible by vehicle.
- Consumption calculations identify missing or unreliable data.
- Fuel availability can be viewed without duplicating inventory balances.
- Maintenance information links to central maintenance records.
- Service scheduling uses configurable, verified requirements.
- Internal and external repairs share one maintenance history.
- Defects can be reported with photographs or voice.
- Serious defects can restrict vehicle use.
- Safety restrictions cannot be casually overridden.
- Vehicle operating costs link to supporting records.
- Project and cost-centre allocation remains traceable.
- Transport incidents link to the safety module.
- Breakdown reports capture the available location information.
- Retired or disposed vehicles retain their historical records.

**End of Part 3 of 4.**
# Part 4 — Permissions, Reporting, Offline Operation and Acceptance

## 51. Purpose

This section defines access permissions, fleet reporting, offline operation, audit history and final acceptance requirements for the transport and fleet interface.

The interface must provide management with reliable operational information while keeping routine tasks straightforward for drivers and workshop personnel.

## 52. General Manager access

Both General Managers should have company-wide access to fleet and transport information.

They should be able to:

- View the complete vehicle register.
- Review vehicle availability and restrictions.
- Review scheduled and completed journeys.
- Approve or reject transport requests according to their authority.
- Assign or change vehicles and drivers.
- Review maintenance and defect records.
- Review fuel and operating costs.
- Access transport incident records subject to applicable privacy permissions.
- Generate fleet and transport reports.
- Review changes and decisions.

Both General Managers should have access to the same underlying company records.

Their individual dashboard preferences must not change their access rights.

## 53. Driver permissions

Drivers should have access to the information needed for their assigned responsibilities.

They should be able to:

- View their assigned vehicle and journeys.
- View relevant journey instructions.
- Record departure and arrival.
- Report delays and route changes.
- Report defects and breakdowns.
- Submit relevant photographs or voice reports.
- Review the status of their own submitted reports.

Drivers should not be able to modify vehicle ownership, authorisation records, maintenance restrictions or management approvals.

## 54. Workshop and mechanic permissions

Authorised mechanics should be able to:

- View vehicle technical information.
- Review reported defects.
- Record inspections.
- Assess repair requirements.
- Record work performed.
- Record parts and materials used.
- Update maintenance progress.
- Record completion and technical readiness.

Technical maintenance permissions should not automatically grant access to unrelated personnel, payroll or confidential financial information.

## 55. Administrative and operational permissions

Other authorised personnel may be granted access to relevant transport functions according to their responsibilities.

For example:

- A Team Clerk may submit transport requests and record relevant delivery or journey information.
- A Team Leader may request transport for project requirements and confirm operational needs.
- A storekeeper may access relevant delivery information.
- Purchasing personnel may review transport information connected to procurement and delivery.

These permissions should be configurable.

The system should not assume that every person holding a particular job title requires unrestricted fleet access.

## 56. Audit history

Important transport and fleet changes must be recorded.

The audit history should identify:

- Person making the change.
- Date and time.
- Record affected.
- Previous value, where applicable.
- New value.
- Reason, where required.
- Relevant approval.

This applies particularly to:

- Vehicle assignments.
- Driver assignments.
- Vehicle restrictions.
- Maintenance status.
- Journey changes.
- Journey cancellations.
- Transport approvals.
- Fuel corrections.
- Vehicle ownership and disposal.
- Financial allocation changes.

Corrections should preserve the original record and its history.

The system must not silently overwrite important operational information.

## 57. Fleet and transport reports

The interface should provide practical reports for management.

Possible reports include:

**Fleet overview**
- Total registered vehicles.
- Vehicles currently available.
- Vehicles in use.
- Vehicles restricted.
- Vehicles under repair.
- Vehicles out of service.

**Journey activity**
- Journeys by period.
- Journeys by vehicle.
- Journeys by driver.
- Journeys by project or camp.
- Completed, delayed and cancelled journeys.

**Fuel**
- Fuel issued by vehicle.
- Fuel issued by period.
- Fuel expenditure.
- Consumption information where reliable data exists.

**Maintenance**
- Maintenance history.
- Outstanding defects.
- Vehicles awaiting repair.
- Maintenance expenditure.
- Upcoming maintenance.

**Operating costs**
- Vehicle expenditure by period.
- Vehicle expenditure by project.
- Fuel and maintenance cost comparisons.
- Recorded costs by cost centre.

Reports should distinguish actual recorded information from estimates, incomplete records and pending transactions.

## 58. Report presentation

Fleet reports should follow the common reporting and PDF presentation standards defined in UI-004.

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

The interface should support both concise management summaries and detailed records.

## 59. Notifications and alerts

The transport interface should provide relevant notifications.

Examples include:

- A transport request awaiting approval.
- A journey assigned to a driver.
- A journey delayed.
- A vehicle defect reported.
- A vehicle placed under restriction.
- A vehicle unavailable for a scheduled journey.
- Maintenance becoming due.
- A breakdown affecting project operations.
- A transport incident requiring management attention.

Critical safety restrictions should remain visible until appropriately resolved.

Routine notifications should not overwhelm users.

The system should distinguish operational alerts from general messages.

## 60. Offline operation

The transport interface must work when internet connectivity is unavailable.

Authorised users should be able to access relevant locally available records and create new records offline.

Offline functions should include, where supported by the device's assigned data:

- Viewing assigned journeys.
- Viewing relevant vehicle information.
- Recording departure and arrival.
- Reporting defects.
- Reporting delays.
- Recording inspections.
- Capturing photographs and voice reports.
- Preparing transport requests.

Changes should be queued for synchronisation when a connection becomes available.

The interface must clearly distinguish:

- Saved locally.
- Waiting to synchronise.
- Synchronising.
- Successfully synchronised.
- Synchronisation failed.
- Requires attention.

A record must not be shown as delivered to management simply because it has been saved on a driver's device.

## 61. Synchronisation and conflict handling

Transport records may be created or updated from different devices.

The system should preserve the original event time and the time the record was received by the central server.

Where two users make conflicting changes, the system should apply the common synchronisation and conflict-resolution architecture.

It must not silently discard one person's update.

Management decisions, vehicle restrictions and important journey changes should receive particular protection.

Where human review is necessary, the conflict should be presented clearly.

## 62. Data security and retention

Fleet records should be protected by the common security architecture.

Access should be based on assigned roles and responsibilities.

Sensitive information, including incident and passenger information, should not be exposed unnecessarily.

Vehicle, journey, maintenance, fuel and incident history should remain available according to the company's record-retention policy.

The system should support appropriate backup and recovery of fleet information and associated documents.

## 63. Mobile and desktop presentation

The interface should adapt to different screen sizes.

On desktop computers, management should have access to detailed registers, schedules, reports and fleet overviews.

On mobile devices, drivers should see a simpler interface focused on their assigned journeys and essential actions.

Mechanics should have a practical technical interface for inspections, defects and maintenance records.

The same underlying records and business rules should apply across platforms.

## 64. Integration with other modules

The transport interface should integrate with the relevant common foundation modules.

Important relationships include:

- Employee and employment records for driver identity.
- Training and authorisation records for driving permissions.
- Machinery and maintenance records for vehicle technical history.
- Project and work-planning records for transport requirements.
- Inventory and purchasing records for transported goods.
- Health, safety and incident records for accidents and hazards.
- Financial records for operating expenditure and cost allocation.
- Facilities and site information for access conditions and locations.
- Documents and records management for licences, invoices and supporting documents.
- Notifications and event management for alerts and operational updates.

These integrations should reuse common records and identifiers rather than create competing versions of the same information.

## 65. Testing requirements

Testing should cover ordinary operations and difficult field conditions.

Scenarios should include:

- Creating and approving a transport request.
- Assigning a vehicle and driver.
- Detecting an unavailable vehicle.
- Detecting an invalid or missing driver authorisation.
- Recording departure and arrival.
- Recording a delayed journey.
- Changing a destination.
- Recording a multi-stop journey.
- Recording passengers and cargo.
- Reporting a vehicle defect.
- Restricting an unsafe vehicle.
- Completing a maintenance record.
- Recording fuel manually.
- Linking a breakdown to a journey.
- Recording a transport incident.
- Operating without internet access.
- Synchronising after an offline period.
- Resolving conflicting updates.
- Generating fleet and cost reports.
- Confirming that permissions prevent unauthorised changes.

Testing should use realistic but fictitious data.

## 66. Final acceptance criteria

The Transport, Fleet Operations and Journey Management interface will be considered ready for acceptance when:

- Vehicle records are accessible through a common fleet register.
- Vehicle availability and restrictions are clear.
- Transport requests can be submitted, reviewed and approved.
- Journey planning and assignment are supported.
- Driver permissions and vehicle authorisations are checked.
- Departure and arrival records are reliable.
- Delays, breakdowns and route changes can be reported.
- Passenger and cargo information can be linked to relevant records.
- Fuel transactions can be recorded and reviewed.
- Maintenance and defect information is integrated with the workshop workflow.
- Operating costs can be traced to supporting records.
- Transport incidents link to the safety module.
- Management has useful fleet dashboards and reports.
- Permissions are appropriate to each role.
- Important changes have an auditable history.
- Offline operation and later synchronisation are reliable.
- The interface works consistently across supported platforms.
- No unsupported GPS tracking or automatic vehicle monitoring is implied.
- No duplicate authoritative vehicle, employee, maintenance or financial records are created.

## 67. Relationship to other project documents

This interface specification should be implemented consistently with:

- DM-003 — Projects and Work Assignments Data Model.
- DM-004 — Machinery, Equipment and Maintenance Data Model.
- DM-014 — Documents, Attachments and Records Management Data Model.
- DM-015 — Notifications, Alerts and Event Management Data Model.
- DM-016 — User Accounts, Roles and Permissions Data Model.
- DM-018 — Training, Competency, Qualifications and Authorisations Data Model.
- DM-020 — Operational Scheduling, Work Planning and Task Management Data Model.
- DM-021 — Transport, Fleet Operations and Journey Management Data Model.
- UI-004 — Reports, Documents and PDF Presentation Design.
- UI-007 — Machinery, Equipment and Workshop Management Interface Design.
- UI-010 — Health, Safety and Incident Management Interface Design.

Where a conflict is identified, it should be recorded for review rather than resolved through an undocumented implementation assumption.

**End of Part 4 of 4.**

**End of UI-012 — Transport, Fleet Operations and Journey Management Interface Design.**
