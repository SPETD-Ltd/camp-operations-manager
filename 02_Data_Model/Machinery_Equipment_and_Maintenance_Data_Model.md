# DM-004 — Machinery, Equipment and Maintenance Data Model

**Document ID:** DM-004  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Document type:** Data Model  
**Project:** Camp Operations Manager

---

## 1. Purpose

This document defines the logical data model for company machinery, vehicles, equipment, operators, operational assignments, inspections, maintenance and repair history.

The objective is to establish one reliable central record for every relevant company machine and item of equipment.

The model must support the operational requirements of Camp 1, Camp 2 and future operating areas.

It must provide management, operators and mechanics with accurate information about:

- What machinery and equipment the company owns or uses.
- Where each machine is located.
- Whether it is operationally ready.
- Who is authorised and competent to operate it.
- Which project or activity it is assigned to.
- Its movement between locations.
- Its inspection, breakdown and repair history.
- Its maintenance requirements.
- Its operating costs and recorded consumption.
- Its external servicing and specialist support history.

The model must also support future growth without requiring a fundamental redesign.

## 2. Core Design Principles

### 2.1 One permanent identity per machine

Every machine must have one permanent internal identity.

Changing its operator, location, project, status or registration must not create a new machine record.

The machine's complete history must remain associated with that identity.

### 2.2 Separate machine identity from operational activity

The following must remain separate records:

- Machine identity.
- Physical location.
- Project assignment.
- Operator assignment.
- Operational readiness.
- Inspection.
- Breakdown.
- Repair.
- Maintenance.
- Movement.
- Cost and consumption records.

For example, assigning an excavator to a project does not automatically mean that it is available or mechanically ready.

### 2.3 Centralised records

Machinery records must be maintained centrally and referenced by other modules.

Projects, employees, inventory, purchasing and financial records must reference the same machine identity.

The system must not create separate machine identities for each module.

### 2.4 Historical information

Important changes must be recorded with dates, responsible persons and reasons where appropriate.

Previous assignments, operators, locations, inspections and repairs must remain available.

### 2.5 Practical operation

The system must reflect actual workshop and field practices.

It must not force mechanics and operators into unnecessary administrative work.

Routine operations should be simple to record, while significant breakdowns, repairs, safety issues and expenditure require appropriate detail.

---

## 3. Machinery and Equipment Categories

The central machinery register must support different types of company assets.

Initial categories include:

### 3.1 Heavy machinery

- Excavators.
- Graders.
- Bulldozers.
- Loaders.
- Rollers.
- Compactors.
- Other specialist machinery used in operational projects and site works.

### 3.2 Heavy vehicles

- Dump trucks.
- Heavy transport trucks.
- Low-bed or machinery transport vehicles.
- Other company heavy vehicles.

### 3.3 Light vehicles

- Cars.
- Four-wheel-drive vehicles.
- Utility vehicles.
- Other company light transport.

### 3.4 Operational equipment

- Generators.
- Pumps.
- Welding equipment.
- Compressors.
- Other powered equipment.

### 3.5 Workshop equipment

- Fixed workshop machinery.
- Company workshop equipment.
- Shared company tools and equipment.
- Specialised diagnostic equipment.

### 3.6 Future categories

The model must allow additional equipment categories without requiring changes to the fundamental machinery identity structure.

Personal tools belonging to individual mechanics must not automatically be treated as company-owned equipment.

The ownership and responsibility arrangements must be recorded correctly.

---

## 4. Central Machinery Register

### 4.1 Machine identity

Each registered machine must have:

- Unique internal machine ID.
- Company asset number, where applicable.
- Machine category.
- Machine type.
- Manufacturer.
- Model.
- Serial number, where available.
- Registration number, where applicable.
- Common operational name or identifier.
- Current record status.

The internal machine ID remains permanent even if the machine receives a different operational name or registration number.

### 4.2 Manufacturer and model information

The model should support:

- Manufacturer.
- Model designation.
- Production year, if known.
- Machine specifications.
- Engine information.
- Rated capacity or operating class, where relevant.
- Technical documentation.
- Manufacturer manuals.
- Relevant photographs.

Not every field will apply to every machine.

### 4.3 Machine photographs

Each machine record should support photographs showing:

- Overall machine appearance.
- Identification plate.
- Serial number plate.
- Important attachments.
- Significant damage or condition.
- Other identifying details.

Photographs must remain linked to the machine record and relevant inspection or repair events.

### 4.4 Machine documentation

The record should support:

- Purchase documentation.
- Ownership documentation.
- Registration and licensing documents.
- Insurance documents, where applicable.
- Technical manuals.
- Service documentation.
- Warranty information.
- External inspection certificates.
- Other relevant records.

Access to confidential financial documents must follow the central security and permissions architecture.

---

## 5. Ownership and Acquisition

### 5.1 Ownership status

The system must distinguish between:

- Company-owned machinery.
- Leased machinery.
- Rented machinery.
- Machinery supplied by a contractor.
- Other temporarily available machinery.

A machine used by the company must not automatically be recorded as company-owned.

### 5.2 Acquisition records

Where applicable, the acquisition record should include:

- Acquisition date.
- Supplier or previous owner.
- Acquisition method.
- Purchase price.
- Currency.
- Purchase documentation.
- Warranty information.
- Initial condition.
- Initial location.
- Responsible person.

### 5.3 Ownership changes

Changes in ownership, leasing or rental arrangements must be recorded historically.

The system must not erase earlier ownership information.

### 5.4 Disposal and retirement

A machine that is sold, scrapped, permanently retired or otherwise removed from service must retain its historical record.

The system must record:

- Date.
- Reason.
- Disposal or transfer method.
- Authorising person.
- Relevant documentation.
- Final status.

A retired machine must no longer appear as available for operational assignment.

---

## 6. Physical Location and Operational Status

### 6.1 Current physical location

Every active machine should have a recorded current location.

Locations may include:

- Camp 1.
- Camp 2.
- Workshop.
- Project site.
- Gravel extraction area.
- Machinery storage area.
- External repair facility.
- Transport or transit.
- Other authorised locations.

The location must reference the central location structure rather than use unrelated free-text descriptions wherever possible.

### 6.2 Location history

Machine movements must create historical records.

The system must be able to identify where a machine was located on a particular date.

A location change must not overwrite previous location history.

### 6.3 Operational status

The initial operational status values are:

- Available.
- In Use.
- Restricted.
- Under Repair.
- Out of Service.

These statuses describe the machine's operational condition or availability, not its project assignment.

### 6.4 Readiness for the next working day

The system must support a practical end-of-day machinery readiness overview.

The mechanics are normally asked to provide their machinery status around 5:00 pm.

The overview should identify:

- Available tomorrow.
- Unavailable tomorrow.
- Restricted.
- Uncertain.

A machine not ready by the end-of-day check should normally be treated as unavailable for the following morning unless the mechanics subsequently confirm otherwise.

A later status update must be recorded with its time and responsible person.

### 6.5 Readiness authority

Mechanics are responsible for technical assessment and repair-related readiness information.

They may return machinery to service after completing ordinary repairs and appropriate checks.

Management must be informed of significant breakdowns, operational consequences and important changes.

Management must not override a technical restriction simply by changing a project assignment.

### 6.6 Assignment and readiness are separate

A machine may be:

- Assigned to a project but unavailable.
- Available but not currently assigned.
- In use on a project.
- Restricted to particular work.
- Under repair while retaining its previous project history.

The data model must preserve these distinctions.

---

## 7. Operators, Competency and Authorisation

### 7.1 Employee identity

Machine operators must reference the central employee records defined in DM-002.

The machinery model must not create a separate employee identity or duplicate personal information.

An employee may have experience with several machine types and may be authorised to operate more than one machine.

### 7.2 Experience and competence

The system must distinguish between:

- Experience.
- Demonstrated competence.
- Formal or company authorisation.

These are related but separate concepts.

Having operated a machine previously does not automatically establish current competence or authorisation.

### 7.3 Competency profile

An employee's machinery competency profile should support:

- Machine types previously operated.
- Relevant experience.
- Demonstrated operating ability.
- Work quality.
- Productivity.
- Reliability.
- Ability to work in difficult conditions.
- Familiarity with particular machine models or manufacturers.
- Training and supervised operating experience.
- Feedback from Team Leaders and experienced operators.

Competency must reflect practical evidence and operational experience, not simply years of employment.

### 7.4 Practical assessment

The company prefers continuous practical assessment rather than unnecessary formal examinations.

Assessment may be based on:

- Direct management observation.
- Feedback from experienced colleagues.
- Team Leader observations.
- Actual work performance.
- Quality of completed work.
- Safe operation.
- Reliability in different conditions.

Formal practical assessment may be appropriate when:

- An employee is learning a new machine type.
- An employee requires additional training.
- There are concerns about operating ability.
- An authorisation needs to be reviewed.

The system must not assume that speed alone represents productivity or competence.

### 7.5 Machine-specific authorisation

Authorisation must identify the machine type or operating category permitted.

The record should support:

- Employee.
- Authorised machine type.
- Authorising person.
- Authorisation date.
- Restrictions.
- Review date, if applicable.
- Current status.
- Supporting assessment or training records.

Authorisation must be distinct from competency.

An employee may have demonstrated competence but still require formal company authorisation before independent operation.

### 7.6 Suspension and restoration

An authorisation may be suspended when safety or competence concerns arise.

An authorised Team Clerk may immediately remove an operator from an unsafe task and suspend or remove an operating authorisation within the established delegated safety authority.

The reason and action must be recorded.

Only the General Managers may authorise restoration of a suspended authorisation following review.

The system must preserve the full suspension and restoration history.

### 7.7 Preferred machinery

Some operators have a strong preference for particular manufacturers or machines.

The system should support:

- Normal or preferred machine.
- Other machines the employee is competent to operate.
- Other machines for which the employee is authorised.
- Temporary changes.
- Reason for the change.
- Assignment history.

Preferences should inform management decisions but must not become automatic assignment rules.

Continuity with an operator's usual machine is generally preferable where practical.

---

## 8. Training and Supervised Operation

### 8.1 Trainee status

An employee learning to operate machinery must have a distinguishable trainee or supervised operating status.

The system must not treat supervised training as independent authorisation.

### 8.2 Direct supervision

A trainee may operate machinery only under direct supervision.

The experienced authorised operator must remain physically present throughout the supervised operation.

The supervisor must be identifiable in the training record.

The responsibility for the supervision must remain clear.

### 8.3 Training records

Training records should include:

- Trainee.
- Machine type.
- Machine identity, where relevant.
- Supervising operator.
- Training date.
- Work performed.
- Skills practised.
- Observations.
- Progress.
- Further training required.

### 8.4 Training progress

Training duration and progress may vary significantly between employees and machine types.

The system must not impose one universal training duration.

The experienced supervising operator's assessment is important evidence.

The General Managers retain authority to approve independent operating authorisation.

### 8.5 Training history

Training records must remain available after an employee becomes fully authorised.

The system must preserve the distinction between supervised operation and independent operation.

---

## 9. Machine Assignments

### 9.1 Assignment identity

A machine assignment must be a separate record linked to:

- Machine.
- Project or operational activity.
- Camp.
- Physical work location.
- Assignment start date.
- Assignment end date.
- Responsible management person.
- Relevant operator assignment.
- Assignment status.

### 9.2 Assignment authority

The General Managers retain final authority over machinery allocation and project priorities.

The system assists management by presenting:

- Available machinery.
- Current assignments.
- Operational restrictions.
- Machine suitability.
- Operator availability and authorisation.
- Project requirements.
- Existing commitments.

The system must not independently decide which machine should be assigned to a project.

### 9.3 Machine suitability

Machine suitability must consider:

- Machine capability.
- Machine condition.
- Project requirements.
- Ground and working conditions.
- Required attachments.
- Operator competence.
- Operator authorisation.
- Transport and access requirements.

Two machines of the same general category must not automatically be considered interchangeable.

### 9.4 Shared machinery

Machinery may support more than one project or team over time.

The system must preserve each assignment and its dates.

Where a machine is genuinely shared during a period, the model must support appropriate allocation records without creating duplicate machine identities.

### 9.5 Assignment changes

When a machine moves from one project to another, the system must close or update the previous assignment and create a new historical assignment.

The previous project relationship must remain available.

### 9.6 Assignment and operator responsibility

The machine assignment and operator assignment must remain separate.

A machine may have different operators during different shifts or work periods.

The system must identify who operated a machine during a particular period where reliable records exist.

---

## 10. Machinery Movement and Transport

### 10.1 Movement records

Every significant movement between operational locations should be recorded.

The movement record should include:

- Machine.
- Origin.
- Destination.
- Movement date and time.
- Responsible person.
- Transport method.
- Transport vehicle, where applicable.
- Project or reason.
- Movement status.
- Relevant notes.
- Photographs, where useful.

### 10.2 Movement methods

Movement methods may include:

- Self-propelled movement.
- Heavy transport truck.
- Low-bed trailer.
- Other specialised transport.
- External transport contractor.

### 10.3 Example

An excavator may be transported approximately three kilometres from a project site to a gravel extraction area using a heavy transport truck.

The system should retain:

- The excavator's identity.
- Previous location.
- New location.
- Transport vehicle.
- Movement date.
- Responsible persons.
- Related project or operational purpose.

### 10.4 Movement responsibility

The movement record should identify the person responsible for arranging or authorising the movement and, where applicable, the person responsible for carrying it out.

The system must not assume that the machine operator is automatically responsible for the transport operation.

### 10.5 Movement history

Movement records must be retained permanently as part of the machine's operational history.

They must support historical investigation of machine location, project allocation and responsibility.
---

## 11. Inspections and Condition Records

### 11.1 Inspection principles

Inspections must reflect actual operational requirements.

The system must support inspections without requiring mechanics to complete excessive paperwork for ordinary activities.

Inspections should be recorded when they provide useful operational, safety or maintenance information.

### 11.2 Inspection events

An inspection record should include:

- Machine.
- Inspection date and time.
- Person conducting the inspection.
- Inspection type.
- Machine condition.
- Identified defects.
- Restrictions or safety concerns.
- Recommended action.
- Supporting photographs.
- Resulting operational status.

### 11.3 Operational inspections

Mechanics inspect machinery when it moves between projects or work locations and after breakdowns or repairs.

These inspections are part of the established operational practice.

The model must support a simple inspection event recording whether the machine is ready, has a defect or requires further attention.

### 11.4 Defects

A defect record should include:

- Description.
- Date reported.
- Reporting person.
- Machine.
- Severity or operational importance.
- Photographs.
- Immediate action.
- Whether operation is restricted.
- Responsible mechanic or team.
- Repair reference.
- Resolution status.

A defect must remain traceable even after repair.

### 11.5 Safety-related defects

Defects that create an immediate safety concern must be distinguishable from ordinary maintenance observations.

The machine may need to be restricted or removed from service.

No project assignment or management instruction may override an active technical or safety restriction.

### 11.6 Inspection history

Inspection records must remain available throughout the machine's life.

The system should allow mechanics and management to review recurring defects and identify patterns.

---

## 12. Breakdown Reporting and Workshop Workflow

### 12.1 Breakdown reporting

Operators must be able to report a breakdown directly to the mechanics.

The system must not force an operator to report through a Team Clerk before mechanics can be informed.

For serious breakdowns or safety concerns, the operator must be able to stop the machine and communicate the problem immediately.

### 12.2 Breakdown record

A breakdown record should include:

- Machine.
- Date and time.
- Reporting operator.
- Current project and location.
- Description of the problem.
- Symptoms observed.
- Photographs or voice recording.
- Whether the machine stopped working.
- Immediate safety concerns.
- Operational impact.
- Initial response.

The original report must remain available even when the mechanic later identifies a different technical cause.

### 12.3 Mechanics' responsibility

Mechanics assess reported breakdowns, determine the technical problem and create or update the relevant repair record.

They are responsible for communicating significant operational implications to management.

Where a breakdown affects a project, the relevant Team Leader or Team Clerk should be informed as appropriate.

### 12.4 Workshop organisation

The mechanics operate as a self-managing technical team.

They organise:

- Who works on each repair.
- Workshop priorities.
- Allocation of workshop work.
- Coordination between mechanics.
- Technical diagnosis.
- Repair progress.
- Parts requirements.
- Completion and readiness.

The model must not assume the existence of a separate workshop supervisor.

### 12.5 Repair priorities

Mechanics normally determine their own repair priorities.

When a repair is obviously important and can be completed immediately, mechanics should be able to proceed without unnecessary approval delays.

Operational importance should be visible where possible.

For example:

- An excavator failure at the gravel pit may stop truck loading and road progress.
- A grader or roller breakdown may prevent completion of critical road work.

Significant expenditure, outside assistance, unusual spare parts or company-wide operational priority must be escalated to management.

### 12.6 Repair progress

A repair record should support:

- Reported.
- Assessed.
- Awaiting parts.
- Awaiting external assistance.
- In progress.
- Testing.
- Completed.
- Returned to service.
- Cancelled or superseded.

The system must distinguish repair completion from confirmation that the machine is ready for operational use.

---

## 13. Repair Records and Workshop History

### 13.1 Repair identity

Each significant repair must have a unique repair record linked to the relevant machine.

Multiple defects may be addressed during one repair event where appropriate.

One defect may also require several repair activities.

### 13.2 Repair information

A repair record should include:

- Machine.
- Related breakdown or defect.
- Repair date.
- Responsible mechanic or mechanics.
- Diagnosis.
- Work performed.
- Parts used.
- Materials consumed.
- External assistance.
- Time spent, where useful.
- Photographs.
- Test results.
- Completion status.
- Operational readiness decision.

### 13.3 Parts and materials

Parts used in repairs must reference the central inventory records where applicable.

The model must support parts acquired specifically for a repair and linked to the relevant machine.

The original mechanics' parts request must remain identifiable.

### 13.4 Spare parts requests

Mechanics should be able to prepare precise parts requests containing:

- Machine identity.
- Repair reference.
- Part description.
- Part number or manufacturer reference.
- Required quantity.
- Relevant specifications.
- Photographs.
- Urgency.
- Technical notes.

Part numbers and specifications are authoritative where available. Photographs provide additional visual assistance.

### 13.5 Repair history

All significant repairs must remain part of the permanent machine history.

Management should be able to review:

- Previous breakdowns.
- Repeated defects.
- Repair frequency.
- Parts replaced.
- Mechanics involved.
- External repair work.
- Repair costs where available.
- Periods of unavailability.

The system should help identify recurring problems without automatically judging individual mechanics or operators.

---

## 14. Maintenance Management

### 14.1 Maintenance records

The system must support both routine maintenance and corrective maintenance.

Maintenance records must be linked to the relevant machine.

### 14.2 Routine maintenance

Examples include:

- Engine oil changes.
- Oil filter replacement.
- Fuel filter replacement.
- Air filter servicing.
- Hydraulic system maintenance.
- Coolant servicing.
- Lubrication.
- Other manufacturer-recommended maintenance.

### 14.3 Practical maintenance recording

Routine maintenance must not become an excessive administrative exercise.

For ordinary work, the system should make it straightforward to record:

- What was done.
- When it was done.
- Which machine was serviced.
- Who performed the work.
- Relevant quantities or parts, where known.
- Next maintenance requirement, where applicable.

Exact quantities must not be compulsory when they are not reasonably available.

### 14.4 Maintenance schedules

The model should support future maintenance schedules based on:

- Calendar dates.
- Operating hours.
- Distance travelled.
- Manufacturer recommendations.
- Company-defined intervals.
- Condition-based maintenance.

Not every machine will use every measurement.

### 14.5 Maintenance reminders

The system should be able to identify:

- Maintenance approaching its due date.
- Maintenance overdue.
- Missing service information.
- Repeated maintenance problems.
- Machines requiring attention before continued operation.

Reminders must be based on available and reliable information.

Missing hour-meter readings must not be silently treated as accurate.

### 14.6 Maintenance history

Maintenance events must remain permanently associated with the machine.

The system should support chronological service history and identify which work was performed internally or externally.

---

## 15. External Servicing and Specialist Repairs

### 15.1 Internal and external work

The company performs most heavy machinery maintenance internally.

Some work, particularly specialist repairs to ordinary cars and light vehicles, may be outsourced to dealerships or other specialists.

The same central maintenance history must cover both internal and external work.

### 15.2 External service records

An external service record should include:

- Machine.
- Service provider or dealership.
- Date.
- Work requested.
- Work performed.
- Parts replaced.
- Cost.
- Invoice or supporting document.
- Next service requirement.
- Responsible company person.

### 15.3 Light vehicle servicing

Routine oil changes, filter changes and ordinary inspections may be performed internally.

Specialist vehicle repairs may be performed by a dealership.

Both types of work must appear in the same vehicle service history.

### 15.4 External repair follow-up

Where external work is incomplete or unsatisfactory, the system should support follow-up records and links to the original service event.

The original invoice and service information must remain preserved.

---

## 16. Return to Service

### 16.1 Technical readiness

After repair or maintenance, the responsible mechanic must be able to record the technical readiness outcome.

Possible outcomes include:

- Ready for service.
- Ready with restrictions.
- Further work required.
- Testing required.
- Not ready.

### 16.2 Restrictions

Where a machine is returned with restrictions, the restrictions must be visible to management and relevant operational users.

A project assignment must not remove or conceal them.

### 16.3 Completion and notification

The system should record:

- Responsible mechanic.
- Date and time.
- Work completed.
- Readiness decision.
- Restrictions.
- Relevant test results.
- Management notification.

The machine's operational status should be updated consistently with the technical outcome.

### 16.4 History preservation

Returning a machine to service must not close or erase its previous breakdown and repair history.

The complete sequence must remain available for future reference.
---

## 17. Fuel, Consumption and Operating Costs

### 17.1 Machine operating costs

The system should support the recording and future calculation of individual machine operating costs.

Relevant cost categories include:

- Diesel or other fuel.
- Engine oil.
- Hydraulic oil.
- Coolant and lubricants.
- Routine servicing.
- Repairs and spare parts.
- Other operating consumables.

Depreciation is outside the initial operational scope.

### 17.2 Fuel issue records

The future fuel management system should support individual machine fuel issue records.

A fuel transaction should identify:

- Machine.
- Date and time.
- Fuel type.
- Quantity issued in litres.
- Operator.
- Person issuing or recording the fuel.
- Camp.
- Project, where applicable.
- Machine hour-meter reading, where available.
- Source tank or storage location.

### 17.3 Future fuel infrastructure

The company expects to introduce a large fuel storage tank, potentially around 25,000 litres, with a digital pump and metered dispensing.

The data model must support integration with such equipment later.

The system must not depend on that infrastructure being available initially.

### 17.4 Fuel consumption analysis

The system should eventually calculate individual machine consumption and operating cost per hour where reliable data exists.

It should distinguish actual measured consumption from estimates.

Fuel consumption must not automatically be treated as a measure of operator efficiency.

Work type, ground conditions, machine condition, idle time and operating circumstances must be considered.


### 17.5 Machinery fuel issue attribution

Fuel is issued through the existing inventory stock-request and stock-issue workflow. The machinery record attributes a posted inventory issue line to a machine and its operator; it does not create a second stock movement or stock balance.

Each attribution records or derives:

- Machinery asset.
- Posted inventory stock issue and exact stock transaction line.
- Fuel inventory item, which must use the `Fuel` category and `litre` base unit.
- Quantity in litres, copied from the immutable posted inventory movement.
- Issue date/time, source stock location and camp/site where the location is camp-linked.
- Operator, which must match the employee receiving the stock issue.
- Issuing user, derived from the posted inventory stock issue.
- Project, derived from the originating stock request where one is specified.
- Optional machine hour-meter or odometer reading.
- Measurement method: metered or manual.
- Recording user and audit evidence.

A stock transaction line may be attributed to only one machinery fuel issue. The original inventory issue remains authoritative for stock quantity and inventory valuation; the machinery record is an operational attribution layer.

Fuel attribution does not automatically calculate operator efficiency. Consumption analysis must account for machine type, operating conditions, idle time, work performed and the quality of meter evidence. Actual measured values and manually recorded values must remain distinguishable.

Future digital pump integration may provide metered issue evidence, but this workflow does not depend on a connected pump.

The asset-level fuel issue summary reports the count of posted fuel issues, total litres issued and the split between metered and manually recorded issues for an optional date range. It explicitly labels this quantity as fuel issued, not fuel consumed. A stock issue or refill quantity must not be presented as measured engine consumption without appropriate evidence and operating-period reconciliation.

### 17.6 External machine data

Future integration with manufacturer systems, including John Deere and Tigercat telematics, may provide:

- Operating hours.
- Engine information.
- Fuel consumption.
- Machine location.
- Fault information.
- Maintenance warnings.

These integrations must reference the existing central machine identity.

They must not create duplicate machine records.


### 17.7 Machinery repair parts and consumables attribution

Parts and consumables issued for a repair must use the existing DM-005 inventory stock-request and stock-issue workflow. The machinery record attributes an exact posted inventory issue line to a repair work order and its machine; it does not create a second stock movement or balance.

Each attribution records or derives:

- Repair work order and its machinery asset.
- Posted inventory stock issue and exact stock transaction line.
- Inventory item, quantity and base unit from the immutable posted movement.
- Source inventory location and issue timestamp.
- Employee receiving the issue and the user who physically issued it.
- Project context from the originating stock request, where specified.
- Recording user, notes and audit evidence.

A stock transaction line may be attributed to only one machinery repair parts issue. Fuel-category items must use the separate machinery fuel issue workflow. The inventory ledger remains authoritative for stock quantity, valuation, returns and adjustments; this attribution is operational repair evidence only.

Parts attribution does not itself establish that a part was fitted, consumed, defective or successful. Repair diagnosis, work performed and testing remain separate repair evidence. Returned or unused stock must follow the existing inventory return workflow.

---

## 18. Workshop Tools and Equipment

### 18.1 Company workshop equipment

Company-owned workshop equipment must be identifiable in the central asset register where appropriate.

Equipment may be assigned to:

- The workshop.
- A particular mechanic.
- A department.
- Another authorised location.

### 18.2 Personal mechanic tools

Individual mechanics may own their personal tool sets.

These personal tools must not automatically be entered into company inventory.

The model must distinguish personal ownership from company ownership.

### 18.3 Shared company tools

Company workshop tools and equipment must have appropriate responsibility and location records.

The system should support assignment, transfer, inspection, damage and loss records where relevant.

### 18.4 Workshop equipment history

Important workshop equipment should support maintenance and repair history where applicable.

The system must avoid applying heavy machinery administration requirements to every ordinary hand tool.

---

## 19. Contractor Operators and Specialist Services

### 19.1 Contractor identity

Contractor operators must be represented through the central contractor model rather than automatically registered as permanent employees.

A contractor may be an individual or work through a company.

### 19.2 Specialist operator engagements

The company may engage specialist operators for particular machines, such as graders.

In some arrangements, the company provides the machine while the contractor supplies the experienced operator.

The model must support this arrangement separately from ordinary employee payroll.

### 19.3 Engagement records

A contractor operator engagement should include:

- Contractor identity.
- Relevant experience.
- Qualifications or supporting evidence, where available.
- Machine type and machine identity.
- Project.
- Engagement start and end dates.
- Agreed weekly or other payment rate.
- Weeks or periods worked.
- Approved adjustments.
- Performance observations.
- Approval and payment references.

### 19.4 Experience and reputation

Verified qualifications and practical reputation must remain distinguishable.

Management may record factual work history and subjective performance observations.

The system must not treat an informal reputation as a formal qualification.

### 19.5 Contractor history

Previous engagements must remain available for future management decisions.

Contractor engagement records must not be merged into employee employment history.

---

## 20. Machinery and Workshop Responsibilities

### 20.1 Operators

Operators are responsible for:

- Safe operation.
- Reporting breakdowns and defects.
- Stopping work when serious safety concerns arise.
- Following machine restrictions.
- Reporting operational problems directly to mechanics.

### 20.2 Mechanics

Mechanics are responsible for:

- Technical assessment.
- Diagnosis.
- Repair and maintenance.
- Workshop organisation.
- Repair priorities within their authority.
- Technical readiness decisions.
- Communicating significant problems and operational consequences.

### 20.3 Team Leaders

Team Leaders coordinate technical project work and provide relevant operational information.

They may identify machinery requirements and report operational difficulties.

They do not replace mechanics in technical diagnosis or readiness decisions.

### 20.4 Team Clerks

Team Clerks provide administrative coordination for their assigned projects or missions.

They may communicate machinery requirements, report shortages and relay operational information.

They cannot override a mechanic's technical restriction.

### 20.5 General Managers

The General Managers retain authority over:

- Company-wide machinery allocation.
- Project priorities.
- Significant repair expenditure.
- Outside assistance.
- Unusual parts purchases.
- Major operational decisions.
- Restoration of suspended operator authorisations.

Business authority and technical responsibility must remain distinct.

---

## 21. Relationships with Other Data Entities

The machinery model must integrate with the central company data model.

| Entity | Relationship with machinery |
|---|---|
| Company | Owns or uses machinery and equipment |
| Employee | Operates, maintains or is responsible for equipment |
| Contractor | May provide specialist operators or repair services |
| Project | Receives machinery assignments and associated costs |
| Camp | Identifies operational location |
| Department | Provides organisational responsibility |
| Location | Identifies physical machine location |
| Team | Organises operational or workshop work |
| Inventory | Supplies parts, materials and consumables |
| Supplier | Provides machinery, parts and services |
| Purchasing | Records acquisition and approved purchases |
| Attendance | Provides relevant employee work information |
| Payroll | Provides employee labour cost information |
| Instructions | Records management-directed work |
| Reports | Records operational and maintenance events |
| Safety records | Records hazards, restrictions and incidents |
| Attachments | Stores photographs, manuals and documents |
| Cost centre | Supports financial classification |
| Audit history | Preserves important changes and actions |

All relationships must reference the appropriate central entity.

The machinery model must not maintain independent copies of employee, contractor, project, inventory or supplier identities.

---

## 22. Data Integrity and Validation

### 22.1 Machine identity

Every machine must have a unique permanent internal identity.

Duplicate machine registrations must be prevented or investigated.

### 22.2 Assignment validation

The system must validate machine assignment dates and identify conflicting allocations.

A machine cannot be treated as operationally available merely because an assignment exists.

### 22.3 Operator validation

Independent operation must require appropriate authorisation.

Supervised training must remain distinguishable from independent operation.

### 22.4 Readiness validation

A machine with an active technical or safety restriction must not be presented as unrestricted and available.

Changes to readiness must identify the responsible person and time.

### 22.5 Repair integrity

Breakdown, defect, repair and return-to-service records must retain their relationships.

Closing a repair must not delete the original breakdown report.

### 22.6 Maintenance integrity

Maintenance events must retain their dates, responsible persons and relevant parts or quantities. Employee labour entries are append-only, identify the employee, work timestamp, duration and work performed, and remain linked to the exact maintenance event. Labour timestamps must fall within the event's execution window.

Missing operating-hour readings must not be fabricated or silently estimated.

### 22.7 Movement integrity

Machine movements must preserve origin, destination and movement history.

### 22.8 Offline integrity

Offline changes must retain their originating device, user and timestamps.

Conflicting changes must follow SYNC-001.

Important repair, restriction and readiness changes must not be silently overwritten.

---

## 23. Machinery Data Model Development Sequence

The detailed database design should be developed in the following order:

1. Machinery and equipment identity.
2. Ownership and acquisition history.
3. Categories, specifications and documentation.
4. Physical locations and movement history.
5. Operational status and readiness.
6. Employee competency and machine authorisation relationships.
7. Training and supervised operation.
8. Machine and operator assignments.
9. Inspections and defects.
10. Breakdown reporting.
11. Workshop repair records.
12. Maintenance schedules and service history.
13. Spare parts and inventory relationships.
14. Return-to-service workflow.
15. Fuel consumption and operating costs.
16. Workshop equipment and tool responsibility.
17. Contractor operators and external servicing.
18. Validation, audit history and synchronisation.

The detailed model must be reviewed alongside DM-001, DM-002 and DM-003 before database implementation.

---

## 24. Outstanding Machinery Data Model Decisions

The following matters require further detailed design:

1. Exact machine and equipment category structures.
2. Detailed machine specifications and identification fields.
3. Formal inspection templates by machine category.
4. Maintenance intervals and reminder rules.
5. Detailed operating-hour and fuel measurement integration.
6. Spare parts and repair transaction structures.
7. Detailed workshop equipment responsibility rules.
8. Contractor engagement and payment integration.
9. Manufacturer telematics integration.
10. Long-term machine cost calculations.
11. Machine document and attachment retention.
12. Detailed repair and maintenance reporting.

These matters will be addressed in the appropriate design documents.

---

## 25. Initial Acceptance Criteria

The machinery and maintenance data model will be considered suitable for detailed database design when:

- Every machine has one permanent identity.
- Ownership and use arrangements are distinguishable.
- Machine location and movement history are retained.
- Operational readiness is separate from project assignment.
- End-of-day readiness reporting is supported.
- Operator identity references the central employee model.
- Experience, competence and authorisation are separate.
- Supervised training is distinguishable from independent operation.
- Machine assignments and operator assignments are independently traceable.
- Breakdown reports can be submitted directly to mechanics.
- Mechanics can organise workshop work without an imposed workshop supervisor.
- Inspections, defects, repairs and maintenance remain historically linked.
- External servicing is recorded in the same machine history.
- Technical readiness and operational restrictions are respected.
- Fuel, parts and operating costs can be linked to individual machines.
- Contractor operators remain distinguishable from employees.
- Personal mechanic tools remain distinguishable from company equipment.
- All relevant records integrate with the central company data model.

---

## 26. Review and Approval

**Document status:** Initial working draft.

This document defines the logical machinery, equipment, operator competency, assignment, inspection, repair and maintenance data model for Camp Operations Manager.

It is not a final database schema or implementation specification.

Detailed entities, fields, relationships, validation rules and transaction workflows will be developed during subsequent design.

The model must remain consistent with DM-001, DM-002, DM-003, ARC-001, SEC-001 and SYNC-001.

Formal approval will follow detailed design and review.

**End of document DM-004.**


---

# Implementation Addendum — Machinery Register and Operational History Foundation (30 November 2026)

**Status:** Initial machinery identity and operational-history schema implemented. DM-004 remains a partial implementation and the logical model remains a working draft.

## Implemented database structures

- `machinery_categories`: company-controlled machinery/equipment classification and default operator/pre-start requirements.
- `machinery_types`: category-linked equipment types, meter type, operator authorisation requirement and pre-start requirement.
- `machinery_type_authorisation_requirements`: links machine types to existing company authorisation definitions and minimum authorisation level.
- `machinery_assets`: permanent company asset identity, asset code, name, type, manufacturer/model, serial/registration identifiers, manufacture/acquisition/commissioning dates and lifecycle status.
- `machinery_lifecycle_events`: append-only asset lifecycle history.
- `machinery_ownership_periods`: date-ranged owned, leased, rented, contractor-supplied, loaned or other ownership/supply arrangements.
- `machinery_location_events`: append-only location history using the existing reusable `ProjectLocation` records, with external-location support.
- `machinery_operational_status_events`: append-only availability/readiness history.
- `machinery_project_assignments`: date/time-ranged project allocation.
- `machinery_operator_assignments`: operator appointment with employee-specific authorisation and supervised/trainee supervisor-authorisation relationships.
- `machinery_meter_readings`: append-only hour-meter, odometer and other meter observations with manual/telematics/service/import source.

## Integrity controls

- All machinery records are company-scoped with composite foreign keys.
- Asset codes, type codes and category codes are unique within a company and uppercase.
- Serial numbers and registration identifiers are unique within a company when supplied.
- Asset type must belong to the same company.
- Only one open ownership period and one current project assignment may exist per asset.
- Only one active machinery assignment may exist per employee at a time.
- Supervised/trainee assignments require a distinct supervisor and an authorisation grant belonging to that supervisor.
- Independent operator authorisation grants must belong to the assigned employee when supplied.
- Project and location links must belong to the same company.
- Meter values cannot be negative and meter type/unit combinations are constrained.
- Lifecycle, location, operational status and meter readings have separate history tables.

## Deliberate implementation boundaries

1. This slice is the machinery register and operational assignment foundation only.
2. Maintenance plans/events, inspection records, defects, breakdown reports and repair work-package database foundations are now implemented. Due automation, inspection templates, operational APIs, repair workflow services, workshop labour, parts consumption and fuel issues remain outstanding.
3. Inventory/warehouse integration is not implemented. Machinery parts and diesel must not be recorded as free-text stock balances in this module.
4. Contractor/provider identity is currently recorded as a name/reference on ownership periods. A shared contractor master and procurement integration remain outstanding.
5. The schema links machine types to existing employee authorisation definitions and grants, but it does not yet implement the eligibility service that checks grant status, expiry, scope code, minimum level and current safety restrictions at assignment time.
6. Meter readings are append-only. New readings and corrections are checked against the effective chronological series, applying recorded corrected values and excluding voided observations. Telematics ingestion remains outstanding.
7. Current location and operational status have company-scoped read APIs for current state, effective-dated lookup and paginated event history. Machinery readiness reporting and its daily operating procedure remain to be defined.
8. Machinery APIs now cover asset registration, assignments, location/status histories, meter readings and corrections, maintenance, inspections, defects, breakdowns and repair workflows. Flutter UI and synchronisation event integration remain outstanding.

## Implementation references

- Model: `app/models/machinery.py`
- Migrations: `c79c923fe0ec_add_machinery_asset_register_and_.py`, `638bb4a57d4d_add_machinery_lifecycle_history.py`

The implemented result establishes permanent machine identity, company ownership history, physical/project/operator assignment and operational meter/status history. It does not complete maintenance, workshop, fuel, inventory or machinery workflows.


## Maintenance plan and scheduled maintenance event implementation addendum — 30 November 2026

**Status:** Initial maintenance-plan and scheduled-event database foundation implemented and migrated. It is not yet a complete maintenance/workshop workflow.

### Implemented structures

- `machinery_maintenance_plans`: company-scoped plan code/name, one explicit scope (machinery type or individual asset), maintenance classification, interval basis (calendar days, operating hours or distance), positive interval, optional warning threshold, effective dates and active flag.
- `machinery_maintenance_events`: individual scheduled/due/overdue/in-progress/completed/deferred/cancelled occurrence linked to one asset and optionally to its originating plan. Records due date and/or due meter, work start/completion time, completion meter, performing employee, next due date/meter, deferral date/reason and maintenance reference/notes.

### Integrity controls

- Composite company-safe foreign keys to machine type/asset, maintenance plan, performing employee and creator membership.
- A plan must target exactly one machinery type or one individual asset.
- Plan code is uppercase and unique per company; plan name is non-empty.
- Interval value must be positive; warning threshold cannot be negative; effective end cannot precede effective start.
- Maintenance event must have a date or meter due trigger; meter values cannot be negative and meter type must be compatible.
- In-progress events require a start timestamp; completed events require completion timestamp and performer; deferred events require a deferral timestamp and non-empty reason.
- Completion cannot precede recorded start.

### Plan-driven event generation

- An authorised manager explicitly requests generation for a company and optional as-of date; only active plans inside their effective dates are considered.
- Type-scoped plans generate one event for each active asset of that type. Asset-scoped plans generate only for their target asset.
- Existing open events prevent duplicates. Completed events seed the next interval from their recorded next-due threshold, or from completion evidence plus the plan interval.
- Meter intervals use the latest non-voided effective meter observation; corrected values are honoured. If no usable meter baseline exists or the meter basis conflicts with the asset type, generation reports a skipped result instead of inventing a reading.
- Every created event records its originating plan and an audit event. Generation is idempotent while an open event exists.

### Deliberate boundaries

1. No workflow/API currently transitions events, validates maintenance performer competence, records task steps/materials, or verifies return-to-service.
2. Inspections, defects, breakdown reports, repair jobs, workshop labour, parts consumption and fuel issue integration remain outstanding.
3. Plan version history and formal approval/revision workflow remain outstanding.
4. Maintenance events are operational records, not accounting or inventory transactions.

### Implementation references

- Models: `MachineryMaintenancePlan` and `MachineryMaintenanceEvent` in `app/models/machinery.py`.
- Migration: `47edcc2309de_add_machinery_maintenance_plans_and_.py`.
- Test: `test_machinery_maintenance_plan_and_event_constraints`.


## Inspection, defect, breakdown and repair implementation addendum — 30 November 2026

**Status:** Initial database foundations implemented and migrated. This provides linked records and integrity constraints, not yet the live workshop application or operator-facing reporting API.

### Implemented structures

- `machinery_inspections`: dated inspection of an asset, inspector, type (pre-start, transfer, post-breakdown, post-repair, periodic, condition or other), machine condition, outcome, project/location context, summary, recommended action and restrictions.
- `machinery_breakdowns`: original operator/field report with asset, reporter, timestamp, project/location context, description, symptoms, stopped/safety flags, operational impact, initial response and lifecycle status. Resolution requires timestamp and notes.
- `machinery_defects`: persistent asset defect with optional originating inspection and/or breakdown, reporter, assigned mechanic, category, severity, safety flag, operational restriction, description, immediate action and resolution evidence. Critical safety-related defects cannot be recorded without an operational restriction.
- `machinery_repairs`: distinct repair work package with company repair code, asset, optional originating breakdown, priority, status, diagnosis, work performed, external assistance/provider, start/completion/time spent, test results and technical readiness/return-to-service evidence.
- `machinery_repair_defects`: many-to-many relationship allowing one repair to address multiple defects and one defect to be addressed across multiple repair activities.
- `machinery_repair_assignments`: date-ranged mechanic assignments. Multiple mechanics may be assigned; the design does not invent a separate workshop supervisor.
- `machinery_repair_progress_events`: dated progress/diagnosis/work/test/readiness entries with employee attribution.

### Integrity controls

- Company-safe composite foreign keys for all asset, employee, project, location, breakdown, inspection, repair, defect and membership relationships.
- Additional composite keys ensure a defect's inspection/breakdown and a repair's breakdown belong to the same physical machine. Repair-defect links enforce same-company and same-machine identity on both sides.
- Critical safety-related defects require the machine to be marked operationally restricted.
- Resolved breakdowns require a resolution timestamp and non-empty resolution notes.
- Repair states enforce start/completion timestamps; return-to-service requires a mechanic, timestamp and a technical outcome of ready or ready-with-restrictions. Restricted readiness requires explicit restrictions.
- Mechanic assignments cannot have an end before their start and duplicate active assignments are prevented.
- Repair progress event types and resulting status values are constrained.

### Deliberate boundaries

1. No inspection templates/forms by machinery category or API workflow is exposed yet.
2. Operator/field breakdown reporting API, notification delivery and project impact notification are not implemented.
3. Repair state transitions, mechanic allocation and labour/time capture are now implemented. Task-step/material records and external provider workflows remain outstanding.
4. Active DM-008 safety restrictions block incompatible repair return-to-service and machine available/assigned status at the database boundary. The implemented return-to-service workflow records the technical readiness outcome in machine operational-status history and requires a linked active machine restriction for restricted readiness.
5. Parts requests and consumption must integrate with DM-005 inventory; no free-text stock ledger or parts balance is created here.
6. Attachments/photographs/voice recordings require DM-014 document storage and are not stored as binary data in these tables.
7. These tables are operational evidence foundations. They do not replace a workshop UI, offline sync integration or management reporting.

### Implementation references

- Models: `MachineryInspection`, `MachineryBreakdown`, `MachineryDefect`, `MachineryRepair`, `MachineryRepairDefect`, `MachineryRepairAssignment`, `MachineryRepairProgressEvent` in `app/models/machinery.py`.
- Migration: `b93c5698c056_add_machinery_inspection_defect_.py`.
- Test: `test_machinery_inspection_defect_breakdown_and_repair_integrity`.


## Repair labour attribution implementation addendum — 19 December 2026

**Status:** Implemented and focused API validation passed. This extends repair work packages with attributable, dated mechanic labour records.

### Implemented structure and API

- Added `machinery_repair_labour_entries`, recording company, repair, mechanic, recording user, work timestamp, minutes worked and a non-empty work description.
- Added company-scoped endpoints to record and list labour entries for a repair. Listing supports mechanic filtering and bounded pagination.
- Recording requires machinery-management permission; listing requires machinery-read permission.
- A mechanic must have a repair assignment covering the recorded work timestamp. Work cannot be recorded outside the repair's start/completion window or against a closed/cancelled/superseded repair.
- Entries are append-only operational evidence. Each record captures who recorded it and when, and emits an audit event.

### Deliberate boundaries

- Labour entries do not update the legacy repair aggregate `time_spent_minutes`; consumers must not add both values together.
- No payroll, wage-rate, overtime, contractor-cost or inventory/parts integration is introduced. Those require their own approved workflows and source records.
- The feature does not assume a workshop supervisor; attribution is to the mechanic and authenticated recorder.

### Implementation references

- Model: `MachineryRepairLabourEntry` in `app/models/machinery.py`.
- API: `app/api/machinery_workshop.py`.
- Schema: `app/schemas/machinery_workshop.py`.
- Migration: `c2f7a9e31b64_add_machinery_repair_labour_entries.py`.
- Test: `test_machinery_repair_labour_entries_are_attributable_and_assignment_scoped`.


## Repair return-to-service operational status implementation addendum — 19 December 2026

**Status:** Implemented and focused API validation passed. Repair close-out now synchronizes the machine's operational-status history.

### Implemented workflow

- Returning a completed repair to service records the return timestamp and responsible employee, then creates an append-only operational-status event for the repaired asset.
- A technical readiness outcome of `ready` transitions the asset to `available`.
- A technical readiness outcome of `ready_with_restrictions` transitions the asset to `restricted` and requires an active or review-pending safety restriction explicitly targeting that same machine.
- The restriction must belong to the same company, be effective at the return timestamp and not have expired. The restriction row is locked during validation.
- The status event records the repair reference and reason, and emits the normal machinery operational-status audit event.
- Return-to-service cannot be backdated before repair completion. Invalid or mismatched restriction references are rejected.

### Deliberate boundaries

- This workflow records technical readiness and operational status; it does not itself close, clear or modify the underlying safety restriction.
- Restricted readiness remains restricted until a separate authorized safety process changes the restriction and a subsequent operational-status decision is recorded.
- No parts inventory, payroll, labour costing or external provider integration is implied.

### Implementation references

- API and schema: `app/api/machinery_workshop.py`, `app/schemas/machinery_workshop.py`.
- Models: existing `MachineryOperationalStatusEvent`, `SafetyOperationalRestriction` and `SafetyRestrictionTarget`.
- Test: `test_machinery_inspection_defect_and_repair_return_to_service`.


## Multi-repair defect resolution — 19 December 2026

**Status:** Implemented; focused lifecycle API test passed.

A single machinery defect may be linked to more than one repair work order. Returning one completed repair to service must not resolve that defect while another linked repair remains active or planned.

- On return-to-service, the workflow checks the other repair work orders linked to the same company-scoped defect, excluding the repair being closed.
- Repairs in terminal states `returned_to_service`, `cancelled` or `superseded` do not keep the defect open.
- If any other linked repair remains in progress or testing, the defect remains `in_repair`.
- If other linked repairs remain but none is in progress/testing, the defect remains `repair_planned`.
- Resolution timestamp and notes are cleared while any linked repair remains open. The defect is marked `resolved` and receives the return-to-service evidence only when the final outstanding linked repair is returned to service.
- The remaining repair rows are locked while the close-out decision is made, keeping the decision coordinated with concurrent repair transitions.

This preserves one defect record across multiple work orders without treating the first completed activity as proof that the whole defect has been rectified. It reuses existing repair/defect links and status records; no migration, inventory integration or sync-policy change is introduced.

**Implementation:** `app/api/machinery_workshop.py`; test `test_machinery_defect_lifecycle_transitions_require_valid_workflow_evidence`.


## Repair cancellation and defect reassessment — 19 December 2026

**Status:** Implemented; machinery API suite passed locally.

Cancelling a linked repair work order is not evidence that the defect has been rectified. The defect therefore returns to assessment when its final outstanding repair is cancelled, rather than remaining incorrectly marked as repair-planned or in-repair.

- When a repair is cancelled, other linked non-terminal repairs are considered before updating the defect.
- If another linked repair remains in progress or testing, the defect remains `in_repair`.
- If other linked repairs remain but none is in progress/testing, the defect remains `repair_planned`.
- If no other non-terminal linked repair remains, the defect returns to `assessed`; resolution timestamp and notes are cleared.
- Existing terminal states remain `returned_to_service`, `cancelled` and `superseded`. Cancellation never creates resolution evidence.

**Implementation:** `app/api/machinery_workshop.py`; test `test_machinery_defect_lifecycle_transitions_require_valid_workflow_evidence`.


## Multi-repair breakdown resolution — 19 December 2026

**Status:** Implemented; focused lifecycle API test passed.

A machinery breakdown may have multiple repair work orders linked to it. Closing one repair must not resolve the breakdown while another linked repair remains non-terminal.

- On repair return-to-service or cancellation, the workflow checks the other repairs linked to the same company-scoped breakdown.
- Terminal repair states are `returned_to_service`, `cancelled` and `superseded`.
- If another non-terminal repair remains, the breakdown stays `repair_created` and any resolution timestamp/notes are cleared.
- If the final outstanding repair is cancelled, the breakdown returns to `assessed`; cancellation is not evidence that the breakdown was rectified.
- If the final outstanding repair is returned to service, the breakdown becomes `resolved` with the return-to-service timestamp and resolution notes.

This keeps breakdown-level resolution aligned with all linked work orders and avoids treating a partial repair close-out as full restoration. Existing relationships and status constraints are reused; no migration or sync-policy change is introduced.

**Implementation:** `app/api/machinery_workshop.py`; test `test_machinery_breakdown_remains_open_until_all_linked_repairs_are_terminal`.


## Structured machinery inspection checklist evidence — 19 December 2026

**Status:** Implemented; focused API validation passed (`test_machinery_inspection_records_structured_checklist_evidence`: 1 passed).

Machinery inspections can now capture a structured checklist alongside the overall condition and outcome. Each submitted item stores a stable item code, a label snapshot, a result and optional notes. The item snapshot remains part of the inspection record, so later wording changes do not rewrite historical evidence.

- Supported results: `pass`, `fail`, `not_applicable` and `not_checked`.
- Up to 100 checklist items may be recorded on one inspection.
- Item codes must be unique within an inspection, case-insensitively.
- A failed item cannot be submitted with an overall outcome of `ready` or `ready_with_restrictions`; the inspection must record an attention or not-ready outcome.
- Checklist details are returned with the inspection and included in the inspection audit event as item/failure counts.
- Existing inspections receive an empty checklist by migration and remain readable.

This captures structured inspection evidence without prematurely introducing a company-managed template editor or assuming every machinery category has the same checklist. Template libraries, versioning and category-specific defaults remain a later workflow.

**Implementation:** `MachineryInspection.checklist_results` JSONB field; `MachineryInspectionChecklistItem` request/read schema; migration `d4a7b91e2c63`; test `test_machinery_inspection_records_structured_checklist_evidence`.


## Versioned machinery inspection checklist templates — 19 December 2026

**Status:** Implemented; focused local API validation pending.

- Added company-owned checklist templates scoped to exactly one machinery category or machinery type and one inspection type.
- Templates use a stable company template code and immutable numbered versions. Creating a new version deactivates the previous active version while preserving its record.
- Template codes cannot change scope or inspection type between versions.
- Inspections may reference an active applicable template. Its item codes and labels are copied into the inspection as an initial `not_checked` snapshot, and the inspection stores the template ID and version.
- Historical inspection evidence remains unchanged when a later template version is created.
- Template item count is limited to 1–100; item codes are unique case-insensitively and company scope is enforced by composite foreign keys.
- No global default checklist is assumed; category/type templates must be explicitly configured by the company.

**Implementation:** `MachineryInspectionChecklistTemplate`; `MachineryInspection.checklist_template_id` and `checklist_template_version`; migration `7b2e9d4a61c8`; API `app/api/machinery_workshop.py`; test `test_machinery_inspection_checklist_templates_are_versioned_and_snapshotted`.


**Implementation references:** `MachineryFuelIssue`; migration `4d8b6a2c91ef`; API `POST/GET /companies/{company_id}/machinery/assets/{asset_id}/fuel-issues`.



## Machinery meter reading correction and voiding — 19 December 2026

**Status:** Implemented; focused local validation pending.

- Added append-only correction records for immutable machinery meter readings.
- Management can correct a reading's effective value or void an erroneous reading, with a mandatory reason and authenticated recorder.
- Corrections are limited to one decision per original reading; the original observation remains unchanged and correction history is separately retrievable.
- Corrections are rejected if they would create a decreasing effective meter sequence or duplicate effective timestamps.
- No original reading is deleted or overwritten; no telematics or automated meter-source assumptions are introduced.

**Implementation:** `MachineryMeterReadingCorrection`; migration `9c3e7a1b5d20`; correction and history APIs in `app/api/machinery.py`.


## Effective machinery meter reading history — 19 December 2026

**Status:** Implemented; focused local validation pending.

The original meter-reading endpoint continues to return the immutable observations as entered. A separate effective-history endpoint provides the operational interpretation after approved correction or void records have been applied.

- Returns each original reading with both its recorded value and effective value.
- Identifies each row as original, corrected or voided.
- Corrected rows expose the correction reference, reason and authenticated correcting user.
- Voided rows remain visible for traceability but have a null effective value and are not treated as valid meter observations.
- Supports meter-type filtering and bounded pagination, while preserving company and asset scoping.
- No stored reading is overwritten, deleted or silently hidden.

**Implementation:** `GET /companies/{company_id}/machinery/assets/{asset_id}/meter-readings/effective`; `MachineryMeterReadingEffectiveRead`; `app/api/machinery.py`; `app/schemas/machinery.py`.


## Machinery meter usage interval reporting — 19 December 2026

**Status:** Implemented; focused local validation pending.

The asset-level meter usage report derives usage intervals from consecutive effective meter observations. It applies approved corrections and excludes voided observations while preserving their original records and correction history.

- Reports the previous and current reading references, timestamps, effective values, usage delta, unit and elapsed seconds.
- Supports hour-meter, odometer or other meter types, optional inclusive date bounds, and bounded pagination.
- A date-filtered interval is included according to the date of its ending observation; the preceding valid observation may fall before the selected start date so the interval remains calculable.
- Voided observations are skipped; intervals therefore span from the preceding valid observation to the next valid observation.
- This is measured meter-register change only. It does not infer fuel consumed, productive hours, operator performance or machine availability.
- No new table or migration; results are derived from meter readings and append-only correction records.

**Implementation:** GET /companies/{company_id}/machinery/assets/{asset_id}/meter-usage/intervals; MachineryMeterUsageIntervalRead; app/api/machinery.py; app/schemas/machinery.py.


## Machinery fuel issue operator summary reporting — 19 December 2026

**Status:** Implemented; focused local API validation pending.

- Added an asset-level report grouped by the employee recorded as receiving each posted fuel issue.
- Reports issue count and litres issued per operator, with metered/manual issue counts and overall totals.
- Supports inclusive date bounds and bounded pagination over operator groups.
- Historical employee identity is displayed from the company-scoped employee record; the report does not infer fuel consumption, operator efficiency or responsibility beyond the recorded issue attribution.
- Reuses existing machinery fuel attribution and inventory issue records. No new table, migration, inventory movement or sync-policy change.


## Machinery fuel issue project summary reporting — 19 December 2026

**Status:** Implemented; focused local API validation pending.

- Added an asset-level report grouping recorded fuel issues by the project attached to the authoritative inventory stock request.
- Reports issue count and litres issued per project, including metered/manual issue counts and overall totals.
- Preserves issues without a project attribution as an explicit unassigned group rather than dropping them.
- Supports inclusive date bounds and bounded pagination over project groups.
- Project names and codes are read from the company-scoped project record; no project status or current activity filter rewrites historical attribution.
- Explicitly reports issued quantity, not measured consumption. No cost valuation, fuel-consumption or project-efficiency inference is introduced.
- Reuses existing machinery fuel issue and inventory issue records. No new table, migration, inventory movement or sync-policy change.


## Machinery fuel issue project summary reporting — 19 December 2026

**Status:** Implemented; focused local API validation pending.

- Added an asset-level report grouping recorded fuel issues by the project carried by the authoritative inventory stock request.
- Reports issue counts, litres issued and metered/manual issue counts by project, alongside overall totals.
- Issues without a project allocation remain visible in an explicit unassigned group and are separately totalled.
- Supports inclusive date bounds and bounded pagination over project groups.
- Retains the explicit distinction between fuel issued and fuel consumed; no project cost allocation, consumption or productivity inference is introduced.
- Reuses existing fuel issue and project records. No new table, migration, inventory movement or sync-policy change.

**Implementation:** GET /companies/{company_id}/machinery/assets/{asset_id}/fuel-issues/projects/summary; MachineryFuelIssueProjectSummaryRead; app/api/machinery_workshop.py; app/schemas/machinery_workshop.py.


## Machinery fuel issue meter-interval reporting — 19 December 2026

**Status:** Implemented; focused local API validation pending.

- Adds an asset-level report between consecutive metered fuel issue observations of the same meter type.
- Includes all fuel quantities issued after the preceding observation through the ending observation, including manual issue records within that interval.
- Reports the start/end meter readings, measured meter delta, total litres issued and litres issued per meter unit.
- Preserves non-increasing meter observations as visible intervals with a status and no calculated rate; it does not silently discard questionable readings.
- Supports meter-type filtering, inclusive date bounds based on the ending observation, and bounded pagination.
- This is a comparison of inventory-issued fuel against recorded meter movement, not measured fuel consumption or proof that all issued fuel was consumed by the machine.
- Reuses existing fuel issue records and inventory movements. No new table, migration, duplicate stock movement, telematics assumption or sync-policy change.

**Implementation:** GET /companies/{company_id}/machinery/assets/{asset_id}/fuel-issues/meter-intervals; MachineryFuelIssueMeterIntervalRead; app/api/machinery_workshop.py; app/schemas/machinery_workshop.py.


## Effective-meter maintenance due-status projection — 19 December 2026

**Status:** Implemented; focused local validation pending.

- Maintenance event due-status projection now uses the latest effective meter observation, applying an approved correction or skipping a voided observation and falling back to the latest earlier valid reading.
- Calendar due dates continue to be evaluated independently from meter thresholds.
- Stored meter observations remain immutable; the projection does not rewrite the maintenance event or the original reading.
- No new table, migration, telematics assumption or inventory effect.

**Implementation:** `GET /companies/{company_id}/machinery/maintenance-events`; `MachineryMeterReadingCorrection`; `app/api/machinery_maintenance.py`.



## Machinery maintenance parts issue linkage — 19 December 2026

**Status:** Implemented; focused local API validation pending.

- Maintenance events can reference exact posted, non-fuel inventory stock issue lines through `MachineryMaintenancePartIssue`.
- The attribution preserves the machinery asset, stock issue, stock transaction line, item, source location, project, receiving employee, issuing user, issue timestamp, issued quantity and unit.
- A posted inventory issue line may be attributed to only one machinery record, whether a repair work order or maintenance event.
- Fuel remains on the separate machinery fuel attribution workflow.
- The quantity is the quantity issued from inventory, not proof of installation or consumption. Stock issue and return transactions remain authoritative; maintenance attribution creates no additional inventory movement.
- API: `POST/GET /companies/{company_id}/machinery/maintenance-events/{event_id}/parts-issues`; migration `c84f1a7d9e20`.



## Maintenance execution summary — 19 December 2026

**Status:** Implementation in progress.

A read-only maintenance-event execution summary combines recorded employee labour and inventory-attributed parts issues without changing either source record.

- Labour is grouped by employee and reports entry count and recorded minutes.
- Parts are grouped by inventory item and unit and report issue count and quantity issued.
- Quantities remain separated by unit; unlike units are never added together.
- The summary explicitly identifies parts quantities as issued, not installed or consumed.
- The endpoint requires both machinery-read and inventory-issue-read permissions because it exposes both source domains.
- No cost valuation, payroll calculation, stock movement or maintenance lifecycle change is introduced.

**Implementation:** `GET /companies/{company_id}/machinery/maintenance-events/{event_id}/execution-summary`; `MaintenanceExecutionSummaryRead`; `app/api/machinery_maintenance_parts.py`; `app/schemas/machinery_maintenance_parts.py`.


## Maintenance completion findings and follow-up records

Maintenance completion records support a separate, append-only history of structured observations and recommendations. Each entry has a type (observation, recommendation or follow-up), title, description, company-scoped maintenance event, recording user and creation timestamp. Entries can only be added to completed maintenance events; history is readable with bounded pagination and each addition emits an audit event. These records are not formal machinery defects and do not create repair work orders, alter asset readiness, reopen completed maintenance or change inventory, labour or maintenance status. Historical evidence is corrected by adding a further entry rather than editing or deleting an existing one.

**Implementation:** `MachineryMaintenanceFinding`; `POST/GET /companies/{company_id}/machinery/maintenance-events/{event_id}/findings`; migration `a91d6f4c2e80`.

## Maintenance completion verification

Completed maintenance occurrences may receive one or more independent supervisor verification decisions. Each decision is an immutable, company-scoped record with an outcome of `accepted` or `rework_required`, the authenticated verifier, timestamp and optional note. A rework-required decision must include an explanatory note. Decisions are retained as chronological history so a later inspection can record a subsequent outcome without rewriting an earlier decision.

Verification is separate from the technician's completion record and from maintenance findings. It does not reopen or alter the completed maintenance event, change machinery operational readiness, clear a safety restriction, create a repair work order, or alter inventory and labour records. Only completed events may be verified; writing requires `machinery.manage` and history access requires `machinery.read`.

**Implementation:** `MachineryMaintenanceVerification`; `POST/GET /companies/{company_id}/machinery/maintenance-events/{event_id}/verifications`; migration `b62e4a1c9d70`.


## Machinery breakdown lifecycle history

Breakdown reports retain an append-only status history from initial reporting through repair planning, assessment, resolution or cancellation. Each event records the previous and new status, effective timestamp, authenticated user, optional responsible employee and explanatory notes. Initial reports are attributed to the reporting employee; repair-work-order creation is attributed to the authenticated user because the repair-creation request does not nominate an employee actor; subsequent repair-driven transitions carry the recording employee. The history is company-scoped, chronologically ordered and protected against database UPDATE and DELETE. Repair cancellation is not treated as proof of rectification: when no other active repair remains, the breakdown returns to assessment rather than being marked resolved.

**Implementation:** `MachineryBreakdownLifecycleEvent`; `GET /companies/{company_id}/machinery/breakdowns/{breakdown_id}/lifecycle-events`; migration `4c9e7a1d6b30`.


## Machinery current and historical location lookup

The append-only machinery location event stream is exposed through a point-in-time lookup. The current lookup returns the latest effective location event; supplying a timezone-aware `at` timestamp returns the latest event effective at or before that instant. A machine with no recorded location by the requested instant returns `null`. This preserves the distinction between a registered location and an external destination (such as transit or an external repair facility), while allowing staff to establish where a machine was recorded on a past date. The lookup is company-scoped and requires `machinery.read`; it does not mutate or rewrite movement history.

**Implementation:** `GET /companies/{company_id}/machinery/assets/{asset_id}/location`, optional timezone-aware `at` query parameter; reuses `MachineryLocationEvent` without a migration.


## Machinery operational-status history lookup

The API exposes the latest recorded operational status and a paginated, newest-first status history for each machine. The current/as-of endpoint accepts an optional timezone-aware `at` timestamp and returns the latest status event effective at or before that instant, or `null` before the first event. The read-only endpoints reuse the append-only operational status event stream and do not change readiness, assignments or technical restrictions. Both endpoints require company-scoped `machinery.read` permission.


### Meter-reading source boundary — 21 December 2026

- Manual meter-reading creation may record `manual`, `service_report` or `import` sources.
- A caller cannot label a reading as `telematics` through the manual API. Telematics observations must enter through a dedicated ingestion process so that source attribution is not asserted without ingestion provenance.
- Telematics ingestion remains outstanding; the source value remains part of the shared meter-reading contract for that future integration.


### Machinery operator assignment safety gate — 21 December 2026

- Operator assignment creation checks current safety restrictions before evaluating authorisation grants.
- Active and review-pending employee-targeted task restrictions and activity suspensions block the affected employee from machinery operator assignment. Active machine-targeted machinery-prohibited restrictions block assignments to the affected asset.
- Restriction scope codes, when present, are matched to the machinery type code; restrictions must overlap the proposed assignment period.
- The restriction is enforced at assignment creation and does not replace ongoing safety review or restriction management.


## Machinery operator assignment safety restriction gate

Operator assignment creation must check current safety operational restrictions before accepting an assignment. Active or review-pending restrictions targeted at the proposed employee block assignment when they are of type `employee_task_restricted` or `activity_suspended`. Restrictions targeted at the machinery asset block assignment when they are of type `machinery_prohibited`. A non-null restriction scope code must match the machinery type code. The restriction must have been imposed by the proposed assignment period and must not have expired before that period begins. A matching restriction produces HTTP 409. This is an assignment-time control and does not replace the underlying safety restriction review or authorisation lifecycle.


## Independent supervision of machinery operators

A supervised or trainee machinery operator assignment must name a supervisor who is a different employee from the assigned operator. The supervisor must also be active and hold the required current authorisation for the machinery type and assignment period. Self-supervision is rejected by request-schema validation with HTTP 422; this prevents an operator from satisfying an independent oversight requirement by nominating themselves.


### Machinery supervisor safety restriction gate — 21 December 2026

- A supervised or trainee operator assignment must not nominate an employee whose active or review-pending employee-targeted task restriction or activity suspension applies to the machinery type and overlaps the assignment period.
- The supervisor is checked using the same employee restriction scope and effective-date rules as the assigned operator. A matching restriction blocks assignment creation with HTTP 409, even when the supervisor otherwise holds a valid current machinery authorisation.
- This supervisor check supplements, and does not replace, the separate-employee, active-employee and current machinery-type authorisation requirements.

## Machinery operator assignment roster filters

The company-wide operator assignment history endpoint supports optional filters for operator employee, machinery asset and assignment type, in addition to point-in-time or effective date-range filters. Asset filters are validated against the same company before query execution; assignment type is limited to the recorded values `independent`, `supervised`, `trainee` and `relief`. Filters may be combined, and results remain assignment records rather than evidence of attendance or physical presence.

## Company-wide machinery operator assignment history filtering

A company-scoped read endpoint exposes operator assignments across machinery assets, with optional filtering by employee and effective time. The default view returns assignments active at the current instant; an optional timezone-aware `as_of` returns assignments active at that instant. A bounded time range returns assignments whose recorded intervals overlap the requested half-open interval. `include_history=true` returns all matching employee history regardless of time filters. The endpoint preserves assignment start/end evidence and does not infer attendance, physical presence, project allocation or work performed.

**Implementation:** `GET /companies/{company_id}/machinery/operator-assignments`; reuses `MachineryOperatorAssignment` without a migration.

## Machinery operator assignment point-in-time lookup

The asset-level operator-assignment read endpoint supports an optional timezone-aware `as_of` timestamp. Without `include_history=true`, it returns only assignments whose start/end interval contains that instant. Omitting `as_of` preserves the current-assignment view. A timestamp without a timezone is rejected. Setting `include_history=true` returns the full assignment history regardless of `as_of`; pagination and company/asset scoping remain in force. This is a read-only view over existing assignment records and does not infer actual attendance or prove that an assigned operator was physically present.


## Machinery operator assignment supervisor roster filter

The company-wide operator assignment history endpoint supports an optional supervisor employee filter. The supplied supervisor must belong to the same company; an unknown or foreign employee identifier returns HTTP 404. The filter selects assignments attributed to that nominated supervisor and can be combined with operator, asset, assignment type and effective-time filters. It does not establish that the supervisor was physically present or that direct supervision actually occurred.

## Machinery operator roster machinery-type filter

The company-wide operator assignment roster accepts an optional `machinery_type_id`. The type must belong to the requested company; an unknown or foreign type returns HTTP 404. Results are selected through the assigned asset's machinery type, so the filter works across multiple assets and combines with operator, supervisor, asset, assignment-type and effective-time filters. Historical assignments remain discoverable even if a machinery type is no longer active. This is a read-only classification filter and does not infer competence, authorisation level, attendance or physical presence.


## Machinery operator roster current employment-status filter

The company-wide operator assignment roster may be filtered by the operator employee's current `is_active` state. This filter reads the current employee record and can be combined with historical assignment retrieval. It does not imply that an employee was active or inactive at the historical assignment date, and it does not modify assignment history.


## Machinery operator roster current supervisor employment-status filter

The company-wide operator assignment roster may be filtered by the nominated supervisor employee's current `is_active` state. The filter uses the current employee record and can be combined with historical assignment retrieval. It does not imply that the supervisor held that employment status at the historical assignment date, nor does it establish physical presence or actual direct supervision.


## Machinery operator assignment authorisation provenance filters

The company-wide operator assignment roster may be filtered by the authorisation record linked to the operator (`authorisation_id`) or the nominated supervisor (`supervisor_authorisation_id`). Each filter is company-scoped and matches the exact authorisation identifier persisted on the assignment. These read filters expose recorded provenance; they do not independently recalculate grant validity at the current date or historical assignment date, and do not establish attendance or actual supervision.


## Machinery operator roster current authorisation-status filters

The company-wide operator assignment roster also supports `asset_lifecycle_status`, restricted to the asset lifecycle values `active`, `retired`, `disposed`, `sold` and `lost`. It filters through the linked asset's current stored lifecycle status, including for historical assignment results. This is a legal/administrative asset lifecycle classification, not an operational readiness or availability status; it does not imply that an asset is safe, serviceable, available or currently operating.

The company-wide operator assignment roster may filter by the current stored status of the operator's linked authorisation record or the nominated supervisor's linked authorisation record. Supported statuses are `active`, `suspended` and `withdrawn`. These filters read the present status on the recorded grant, including when historical assignments are retrieved. They do not reconstruct past grant status, treat an expired date as a status value, or independently recalculate assignment validity at the time of assignment.


### 7.8 Authorisation expiry visibility in operator rosters

The company-wide machinery operator assignment roster may filter by the recorded operator or nominated supervisor authorisation expiry date. The filters use the linked grant's current `expiry_date` and include only grants with a non-null expiry on or before the supplied date. They support forward planning for renewals without changing authorisation status or inferring historical validity. An authorisation with no expiry date is not included by an expiry-date filter.


### Machinery operator roster authorisation definition filters

The company-wide machinery operator assignment roster may filter by the authorisation definition linked through the exact operator grant or nominated supervisor grant recorded on each assignment. Definition identifiers are validated within the requested company. These filters classify recorded grant provenance only; they do not infer authorisation hierarchy, current validity, attendance or actual supervision. They compose with grant identity, status and expiry filters.


### Machinery operator roster authorisation-level filters

The company-wide machinery operator assignment roster may filter by the exact `authorisation_level` value stored on the operator grant or nominated supervisor grant. Level values remain company-defined data; the filter performs exact matching only and does not infer a hierarchy, ordering, equivalence or eligibility beyond the separate assignment validation rules.


### Machinery operator roster authorisation expiry-presence filters

The company-wide machinery operator assignment roster may separately filter whether the exact linked operator grant or nominated supervisor grant has a recorded expiry date. A true value matches a non-null current grant `expiry_date`; a false value matches a linked grant whose current expiry date is null. An assignment with no linked grant for that role is not classified as a grant without expiry. These filters report current stored grant metadata, including in historical assignment views, and do not reconstruct past expiry state or alter grant validity or status.


The machinery operator assignment roster can filter against the recorded `effective_start_date` of the exact linked operator or supervisor authorisation grant using inclusive on-or-after and on-or-before date bounds. These filters expose current stored grant dates, including for historical assignment results, and do not reconstruct historical grant metadata or replace validity checks.


### Machinery operator roster authorisation grant-reason filters

The company-wide machinery operator assignment roster may filter by a case-insensitive substring of the `grant_reason` stored on the exact linked operator or nominated-supervisor authorisation grant. These filters expose current stored grant rationale, including in historical assignment views. They do not reconstruct historical grant text or independently assess authorisation validity. Whitespace-only filter values are rejected, and wildcard characters are treated literally.


### Machinery operator roster authorisation scope-type filters

The company-wide machinery operator assignment roster can filter separately by the current stored `scope_type` on the exact linked operator or nominated-supervisor authorisation grant. Supported values are `activity`, `equipment_type`, `site` and `project`. These filters do not infer scope from other grant fields or assignment context, and do not independently determine grant validity.


### Machinery operator roster authorisation scope-code filters

The company-wide machinery operator assignment roster can separately filter by the exact, case-sensitive `scope_code` stored on the linked operator or nominated-supervisor authorisation grant. Scope codes remain company-defined identifiers. The filters report current stored grant metadata, including in historical assignment views; they do not interpret or infer code meaning and do not independently determine grant validity.


### Machinery operator roster authorisation scope-code filters

The company-wide machinery operator assignment roster can filter separately by an exact match of the current stored `scope_code` on the linked operator or nominated-supervisor authorisation grant. Leading and trailing whitespace is ignored; whitespace-only filter values are rejected. These filters expose stored grant metadata and do not infer scope or independently determine authorisation validity.


### Machinery operator roster authorisation site-scope filters

The company-wide machinery operator assignment roster may filter by the exact `site_id` stored on the operator or nominated-supervisor authorisation grant. Site identifiers are validated within the requested company. The filter reports current grant scope metadata, including for historical assignment results; it does not infer scope from the machine's recorded location, project location or scope code, and does not independently determine grant validity.


### Machinery operator roster authorisation project-scope filters

The company-wide machinery operator assignment roster may filter by the exact `project_id` stored on the operator or nominated-supervisor authorisation grant. Project identifiers are validated within the requested company. The filter reports current grant scope metadata, including for historical assignment results; it does not infer project scope from assignment records, site locations or scope codes, and does not independently determine grant validity.


### Machinery operator roster authorisation conditions and restrictions filters

The company-wide machinery operator assignment roster can separately filter by case-insensitive substrings in the current `conditions` and `restrictions` text on the exact linked operator or nominated-supervisor authorisation grant. Whitespace-only values are rejected and wildcard characters are treated literally. These filters expose current stored grant text, including in historical assignment views. They do not reconstruct historical grant text, interpret the content as an operational rule, or independently determine authorisation validity.


### Machinery operator roster authorisation supporting-assessment filters

The company-wide machinery operator assignment roster may filter by the exact `supporting_assessment_id` recorded on the linked operator or nominated-supervisor authorisation grant. Assessment identifiers are validated within the requested company. The filters report current grant-to-assessment evidence links, including in historical assignment views; they do not infer evidence from other assessments or convert competency outcomes into authorisation decisions.


### Machinery operator authorisation assessment outcome filters

The company-wide machinery operator assignment roster can filter by the exact outcome of the competency assessment linked through the corresponding operator or nominated-supervisor authorisation grant's `supporting_assessment_id`. Supported outcomes are `demonstrated`, `developing`, `not_demonstrated` and `inconclusive`. Grants without a supporting assessment do not match. Assessment outcomes remain evidence and are not interpreted as authorisation decisions.

### Machinery operator authorisation assessment method filters

The company-wide machinery operator assignment roster can filter by the exact `assessment_method` of the competency assessment linked through the corresponding operator or nominated-supervisor authorisation grant's `supporting_assessment_id`. Supported methods are `direct_observation`, `practical_demonstration`, `supervised_operation`, `completed_work_review`, `technical_evaluation`, `formal_examination`, `external_qualification`, `team_leader_feedback` and `management_assessment`. Grants without a linked supporting assessment do not match. The method records how competency evidence was gathered; it is not itself an authorisation decision.

### Machinery operator authorisation assessment date filters

The company-wide machinery operator assignment roster can filter by inclusive lower and upper calendar-date bounds for the `assessed_at` timestamp on the competency assessment linked through the exact operator or nominated-supervisor authorisation grant's `supporting_assessment_id`. Bounds are interpreted in UTC, and the upper date includes the full calendar day. Grants without a linked supporting assessment do not match. These filters expose the currently linked assessment's recorded date, including for historical assignment results; they do not alter or reconstruct authorisation effective dates and do not convert assessment dates or outcomes into authorisation decisions.


### Machinery operator authorisation assessment level filters

The company-wide machinery operator assignment roster can separately filter by the case-insensitive exact `assessed_level` on the competency assessment linked through the exact operator or nominated-supervisor authorisation grant's `supporting_assessment_id`. Leading and trailing whitespace is ignored and whitespace-only values are rejected. Grants without linked assessments and assessments without an assessed level do not match. Assessed levels remain evidence labels; no hierarchy or authorisation decision is inferred.

### Machinery operator authorisation assessment assessor filters

The company-wide machinery operator assignment roster can separately filter by the recorded `assessed_by_user_id` on the competency assessment linked through the exact operator or nominated-supervisor authorisation grant's `supporting_assessment_id`. The assessor must have a company membership record; historical inactive memberships remain valid for attribution. A user without a membership in the requested company is rejected. The filter identifies the recorded assessor and does not imply an assessment authority hierarchy or convert assessment evidence into an authorisation decision.


### Machinery operator authorisation assessment assessor username filters

The company-wide machinery operator assignment roster can separately filter by a case-insensitive substring of the username belonging to the user recorded as the assessor on the competency assessment linked through the exact operator or nominated-supervisor authorisation grant. The search is constrained by company membership and does not expose assessor email addresses or usernames from unrelated company memberships. Leading and trailing whitespace is ignored; whitespace-only values are rejected. This identifies the recorded assessor account without implying an authority hierarchy or converting competency evidence into an authorisation decision.


### Machinery operator assessment assessor account-status filters

The company-wide machinery operator assignment roster can separately filter by the current `is_active` status of the user recorded as assessor on the competency assessment linked through the exact operator or nominated-supervisor authorisation grant. Assessor resolution is constrained to company membership. The filter reports current user-account status even for historical assignment results; it does not reconstruct historical account status, remove assessment attribution or imply an authorisation decision.


### Machinery operator assessment assessor membership-status filters

The company-wide machinery operator assignment roster can separately filter by the current `is_active` status of the company-membership record belonging to the assessor recorded on the competency assessment linked through the exact operator or nominated-supervisor authorisation grant. This is distinct from the assessor user's account-level active status. The filter reports current membership status even for historical assignment results; it does not reconstruct historical membership status or remove assessment attribution.


## Implementation addendum — Machinery operator roster supporting-assessment competency filters (23 December 2026)

**Status:** Implemented; focused guarded local validation pending.

The company-wide machinery operator assignment roster supports separate operator and nominated-supervisor filters by the competency definition recorded on each grant's exact linked supporting assessment. The definition identifier must belong to the requested company. The filter does not infer competency equivalence, assessment hierarchy or authorisation validity. No schema or migration change is required because the assessment already references its company-scoped competency definition.


### Machinery operator roster supporting-assessment competency-definition code filters

The company-wide machinery operator assignment roster can separately filter by the exact, case-sensitive code of the competency definition recorded on the supporting assessment linked through the corresponding operator or nominated-supervisor authorisation grant. Leading and trailing whitespace is ignored and whitespace-only values are rejected. The code is resolved within the requested company. Grants without linked supporting assessments do not match. A competency code is a company-defined identifier; it does not establish equivalence or an authorisation decision.


### Machinery operator roster supporting-assessment findings filters

The company-wide machinery operator assignment roster can separately search case-insensitive substrings in the `findings` field of the competency assessment linked through the exact operator or nominated-supervisor authorisation grant's `supporting_assessment_id`. Leading and trailing whitespace is ignored, whitespace-only values are rejected, and SQL wildcard characters are treated literally. A grant without a linked supporting assessment does not match. The filter locates recorded assessment evidence only; it does not interpret the findings as an authorisation decision or change the underlying assessment.


### Machinery operator roster: supporting-assessment observed-conditions filters

The company-wide machinery operator assignment roster supports separate operator and nominated-supervisor case-insensitive substring filters against the `observed_conditions` field of the competency assessment linked through the exact corresponding authorisation grant. The search is company-scoped, trims surrounding whitespace, rejects whitespace-only input, and treats SQL wildcard characters literally. A grant without a linked supporting assessment does not match. Recorded observed conditions remain evidence context only; the filter does not infer competence, site conditions, or authorisation validity.


### Machinery operator roster: supporting-assessment competency-category filters

The company-wide machinery operator assignment roster supports separate operator and nominated-supervisor exact-match filters against the `category_code` on the competency definition linked through each role's exact supporting assessment. Matching is case-insensitive, surrounding whitespace is trimmed, and whitespace-only input returns HTTP 422. Grants without linked supporting assessments do not match. Category classification is descriptive metadata and does not establish competence or authorisation validity.


### Machinery operator roster competency definition name filters

Operator and supervisor assessment-name search filters match the competency definition name on the exact supporting assessment linked to the corresponding authorisation grant. Matching is company-scoped and case-insensitive, with literal substring semantics. Missing supporting assessments do not match; the filter is descriptive and does not establish competence or authorisation validity.


### Machinery operator roster supporting-assessment competency-definition status filters

The company-wide machinery operator assignment roster can separately filter by the current `is_active` status of the competency definition referenced by the exact supporting assessment linked through the operator or nominated-supervisor authorisation grant. This is current catalogue metadata, including when historical assignments are requested; it does not reconstruct historical definition status or infer competency equivalence, competence or authorisation validity. A grant without a linked supporting assessment does not match.


### Machinery operator roster supporting-assessment limitations filters

The company-wide machinery operator assignment roster supports separate operator and nominated-supervisor case-insensitive substring filters against the `limitations` field of the competency assessment linked through the exact corresponding authorisation grant. The search is company-scoped, trims surrounding whitespace, rejects whitespace-only input, and treats SQL wildcard characters literally. A grant without a linked supporting assessment does not match. The filter locates recorded assessment limitations only; it does not independently determine operational restrictions, competence or authorisation validity. No schema or migration change is required.


### Machinery operator roster supporting-assessment recommended-development filters

The company-wide machinery operator assignment roster supports separate operator and nominated-supervisor case-insensitive substring filters against the `recommended_development` field of the competency assessment linked through the exact corresponding authorisation grant. The search is company-scoped, trims surrounding whitespace, rejects whitespace-only input, and treats SQL wildcard characters literally. A grant without a linked supporting assessment does not match. The filter locates recorded development recommendations only; it does not establish competence or authorisation validity. No schema or migration change is required.


### Machinery operator roster supporting-assessment follow-up-action filters

The company-wide machinery operator assignment roster supports separate operator and nominated-supervisor case-insensitive substring filters against the `follow_up_action` field of the competency assessment linked through the exact corresponding authorisation grant. The search is company-scoped, trims surrounding whitespace, rejects whitespace-only input, and treats SQL wildcard characters literally. A grant without a linked supporting assessment does not match. The filter locates recorded follow-up actions only; it does not establish completion, competence or authorisation validity. No schema or migration change is required.


### Machinery operator roster supporting-assessment evidence-summary filters

The company-wide machinery operator assignment roster supports separate operator and nominated-supervisor case-insensitive substring filters against the `evidence_summary` field of the competency assessment linked through the exact corresponding authorisation grant. The search is company-scoped, trims surrounding whitespace, rejects whitespace-only input, and treats SQL wildcard characters literally. A grant without a linked supporting assessment does not match. The filter locates recorded evidence summaries only; it does not determine evidence sufficiency, competence or authorisation validity. No schema or migration change is required.


### Machinery operator roster supporting-assessment predecessor filters

The company-wide machinery operator assignment roster supports separate exact UUID filters for the `previous_assessment_id` on the current supporting competency assessment linked through the corresponding operator or nominated-supervisor authorisation grant. The referenced predecessor must exist within the same company. The filters follow the stored assessment-history relationship only and do not infer competence, equivalence or authorisation validity. No schema or migration change is required.


### Machinery operator roster supporting-assessment predecessor-presence filters

The company-wide machinery operator assignment roster supports separate operator and nominated-supervisor boolean filters for whether the exact supporting competency assessment linked through the corresponding authorisation grant has a non-null `previous_assessment_id`. Grants without linked supporting assessments do not match either value. These filters expose only the presence or absence of the recorded history link and do not infer supersession, equivalence, competence or authorisation validity. No schema or migration change is required.


### Machinery operator roster competency-definition description search

The roster supports separate operator and nominated-supervisor case-insensitive literal substring filters against `CompetencyDefinition.description`, reached only through the exact supporting competency assessment linked by the corresponding authorisation grant. Company scoping is preserved and missing supporting assessments do not match. This is a read-only search capability and requires no schema migration.


### Machinery operator roster supporting-assessment review-date presence filters

The roster supports separate operator and nominated-supervisor boolean filters for whether the exact supporting competency assessment linked through the corresponding authorisation grant has a non-null `next_review_date`. Grants without linked supporting assessments do not match either value. This exposes only the presence or absence of a recorded review date and does not schedule reviews or affect authorisation validity. No schema or migration change is required.


### Machinery operator roster supporting-assessment follow-up-action presence filters

Separate operator and nominated-supervisor boolean filters expose whether the exact supporting competency assessment linked through the corresponding authorisation grant has a non-null `follow_up_action`. Grants without linked supporting assessments match neither value. These filters report the stored field's presence only; they do not create or schedule follow-up work. No schema or migration change is required.


### Machinery operator roster supporting-assessment limitations presence filters

Separate operator and nominated-supervisor boolean filters expose whether the exact supporting competency assessment linked through the corresponding authorisation grant has a non-null `limitations` value. Grants without linked supporting assessments match neither value. These filters report the presence or absence of recorded assessment text only; they do not create operational restrictions or determine competence or authorisation validity. No schema or migration change is required.

### Machinery operator roster supporting-assessment evidence-summary presence filters

Separate operator and nominated-supervisor boolean filters expose whether the exact supporting competency assessment linked through the corresponding authorisation grant has a non-null `evidence_summary`. Grants without linked supporting assessments match neither value. These filters report recorded summary presence only; they do not assess evidence quality or determine competence or authorisation validity. No schema or migration change is required.


### Machinery operator roster supporting-assessment recommended-development presence filters

Separate operator and nominated-supervisor boolean filters expose whether the exact supporting competency assessment linked through the corresponding authorisation grant has a non-null `recommended_development` value. Grants without linked supporting assessments match neither value. These filters report recorded development guidance only; they do not create training or determine competence or authorisation validity. No schema or migration change is required.


### Machinery operator roster supporting-assessment observed-conditions presence filters

Separate operator and nominated-supervisor boolean filters expose whether the exact supporting competency assessment linked through the corresponding authorisation grant has a non-null `observed_conditions` value. Grants without linked supporting assessments match neither value. These filters report recorded assessment context only; they do not establish competence or authorisation validity. No schema or migration change is required.

### Machinery operator roster supporting-assessment findings presence filters

Separate operator and nominated-supervisor boolean filters expose whether the exact supporting competency assessment linked through the corresponding authorisation grant has non-blank `findings` text. `false` selects grants without a linked supporting assessment. Findings are mandatory non-blank text on every valid assessment, so absence is represented by the absence of a linked supporting assessment. These filters locate recorded assessment findings only; they do not establish competence, evidence sufficiency or authorisation validity. No schema or migration change is required.


### Machinery operator roster supporting-assessment overdue review filters

Separate operator and nominated-supervisor boolean filters identify assignments whose exact supporting competency assessment has an overdue next_review_date. Overdue means the recorded review date is earlier than the current server date. A false value selects linked assessments with no review date or a review date today or later; assignments without a linked supporting assessment do not match either value. These filters identify review timing only and do not change assessment outcomes, competence or authorisation validity. No schema or migration change is required.


### Machinery operator roster assignment audit filters

The company-wide machinery operator assignment roster supports an exact `assigned_by_user_id` filter and inclusive `created_on_or_after` / `created_on_or_before` date filters against the assignment record's `created_at` timestamp. Creator identifiers must belong to the requested company. Date bounds are interpreted as UTC calendar dates, with the upper date inclusive. These filters expose record creation provenance only; they do not change the assignment's operational start/end period or establish who physically carried out the work. No schema or migration change is required.


### Machinery operator assignment creator username filter

The company-wide machinery operator assignment roster supports a case-insensitive substring filter against the username of the recorded assignment creator. Creator resolution is constrained to users with a membership in the requested company. The filter exposes account attribution only and does not infer the identity of the person who physically performed the assignment. No schema or migration change is required.


### Machinery operator assignment end-date filters

The company-wide operator-assignment roster supports an explicit `has_end_at` filter and inclusive UTC calendar-date filters for the recorded `end_at` timestamp (`ended_on_or_after` and `ended_on_or_before`). These filters describe the recorded assignment end timestamp; they do not change effective-period overlap filtering or infer why an assignment ended.

## Machinery operator assignment creator status filters

The company-wide machinery operator assignment roster can independently filter the recorded creator by the current user-account active status and the current company-membership active status. When both filters are supplied, both conditions must match the creator membership in the requested company. These are current account and membership states, not historical snapshots of their state when the assignment was created. No schema or migration change is required.

The company-wide machinery operator assignment roster supports a `has_supervisor` boolean filter. It matches assignments with a recorded `supervisor_employee_id` when true and assignments without a nominated supervisor when false. This reports only whether a supervisor was recorded on the assignment; it does not establish physical presence, actual supervision or the supervisor's performance. No schema or migration change is required.

The company-wide machinery operator assignment roster supports a separate `has_supervisor_authorisation` boolean filter. It matches assignments with a recorded `supervisor_authorisation_id` when true and assignments without a linked supervisor authorisation when false. This is distinct from whether a supervisor employee is nominated on the assignment: the filter reports only the presence of the linked grant identifier and does not infer authorisation validity, competency, attendance or actual supervision. No schema or migration change is required.

The company-wide machinery operator assignment roster supports separate `operator_authorisation_is_expired` and `supervisor_authorisation_is_expired` boolean filters against the expiry date on the exact linked authorisation grant. An authorisation is expired when its recorded expiry date is earlier than the server's current calendar date; an expiry date equal to today is not expired. When false, grants with no expiry date are included. These filters describe the recorded expiry date only and do not independently determine operational eligibility or override the grant's recorded status. No schema or migration change is required.

The company-wide machinery operator assignment roster supports inclusive UTC calendar-date bounds for the creation timestamp of the exact linked operator and supervisor authorisation grants (`operator_authorisation_granted_on_or_after`, `operator_authorisation_granted_on_or_before`, `supervisor_authorisation_granted_on_or_after` and `supervisor_authorisation_granted_on_or_before`). These filters describe when the grant record was created, not its effective start date or the date it was approved operationally. Reversed ranges return HTTP 422. No schema or migration change is required.

The company-wide machinery operator assignment roster also supports inclusive `operator_authorisation_expires_on_or_after` and `supervisor_authorisation_expires_on_or_after` lower-bound filters, complementing the existing `expires_on_or_before` upper bounds. When both bounds for the same linked grant are supplied, the lower bound must not be later than the upper bound; reversed ranges return HTTP 422. Grants without an expiry date do not match either date-bound filter. No schema or migration change is required.


### Machinery operator authorisation grantor filters

The company-wide machinery operator assignment roster supports separate exact `operator_authorisation_granted_by_user_id` and `supervisor_authorisation_granted_by_user_id` filters. Each filter matches the grantor recorded on the exact linked authorisation grant and validates that the selected user has a membership in the requested company. Unknown or foreign-company grantors return HTTP 404. These filters expose grant attribution only; they do not establish who assessed the employee, who physically supervised work, or who performed the assignment. No schema or migration change is required.

### Machinery operator roster authorisation grant-reason presence filters

The company-wide machinery operator assignment roster supports separate `operator_authorisation_has_grant_reason` and `supervisor_authorisation_has_grant_reason` boolean filters. True matches a linked authorisation grant whose current `grant_reason` contains non-whitespace text; false matches a linked grant whose reason is null, empty or whitespace-only. The existing database check constraint requires a non-empty reason on valid grants, so false ordinarily returns no rows; the regression verifies this invariant. Assignments without a linked grant for the corresponding role do not match either value. These filters report current stored grant metadata, including for historical assignment results, and do not assess the quality or sufficiency of the recorded rationale. No schema or migration change is required.


## Repair-linked defect lifecycle and immutable checklist versions — 2 January 2027

A repair work order can move a linked defect from `open` or `assessed` to `repair_planned`. This is a manager/user-initiated state transition, not an employee-performed action. The append-only `MachineryDefectLifecycleEvent` therefore records the authenticated `created_by_user_id`, while `recorded_by_employee_id` is nullable for this system-attributed transition. Employee-performed transitions continue to record the responsible employee. The corresponding migration is `a9d3e7c1f5b2`; downgrade is refused if system-attributed events exist, rather than inventing employee attribution.

Creating an additional repair for a defect already in `in_repair` must preserve that state. A new work order must not downgrade the defect to `repair_planned` while another linked repair remains active. The lifecycle stream records only actual status changes, not the creation of a second work order when the defect state is unchanged.

Repair mutation paths use a consistent lock order: linked breakdown rows in ascending ID order, linked defect rows in ascending ID order, the repair row, and then repair child records such as assignments and labour entries. Defect transitions lock the defect before linked repair rows in ascending ID order. Repair creation locks breakdowns before defects. These parent-first, deterministic orders avoid the previous repair/defect and assignment/repair lock inversions.

Machinery inspection checklist versions are immutable records. Creating a new version does not update the prior version's row; the active version is derived from the highest version number for the company and template code. The API exposes the computed active flag and rejects attempts to use an older version for a new inspection. Inspection records retain the selected template ID and version so their checklist snapshot remains stable.
