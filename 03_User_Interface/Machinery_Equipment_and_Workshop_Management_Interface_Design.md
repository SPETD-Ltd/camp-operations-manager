# UI-007 — Machinery, Equipment and Workshop Management Interface Design

**Document ID:** UI-007  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Document:** Machinery, Equipment and Workshop Management Interface Design  
**Part:** 1 of 4

# Part 1 — Machinery Overview, Fleet Status and Operator Assignments

## 1. Purpose

This document defines the user interface requirements for machinery, equipment and workshop management within Camp Operations Manager.

The objective is to provide a practical and reliable interface for monitoring machinery, assigning equipment to operational work, managing operators, recording movements and understanding machine availability.

The system must support both management oversight and practical workshop operations.

It must not impose unnecessary administrative work on mechanics or machine operators.

## 2. Design principles

Machinery management interfaces must follow these principles:

- Clear visibility of machinery location and availability.
- Reliable identification of every machine and vehicle.
- Separation of machine availability, condition and assignment.
- Recognition of operator experience and demonstrated competence.
- Practical reporting of breakdowns and defects.
- Simple maintenance and inspection records.
- Clear communication between operators, mechanics, Team Leaders and management.
- Complete history of movements, assignments and repairs.
- Offline operation in the field.
- Consistent presentation across desktop, web and Android.

The system should assist management decisions without attempting to replace practical experience and judgement.

## 3. Machinery overview dashboard

The machinery dashboard should provide a company-wide overview of equipment.

It should be accessible to the General Managers and authorised workshop personnel.

The dashboard should display:

- Total registered machinery and vehicles.
- Machines currently available.
- Machines currently in use.
- Machines restricted from normal operation.
- Machines under repair.
- Machines out of service.
- Machines with uncertain availability.
- Outstanding defects and maintenance work.
- Machinery movements requiring attention.

The dashboard should allow filtering by:

- Camp.
- Project.
- Machine category.
- Individual machine.
- Availability status.
- Workshop status.

The overall view should remain simple enough to understand quickly.

## 4. Individual machine identification

Every machine or vehicle must have a permanent system identity.

The machine record should display:

- Machine ID.
- Registration number, where applicable.
- Manufacturer.
- Model.
- Machine category.
- Serial number.
- Year of manufacture, if known.
- Ownership status.
- Current location.
- Current project assignment.
- Current operator, where applicable.
- Operational status.
- Main photograph.

The system must distinguish machines with similar descriptions or models.

A photograph should help users identify the correct physical machine.

Machine identity must remain unchanged throughout its operational history, including when it moves between camps or projects.

## 5. Machine categories

The interface should support configurable machinery categories.

Examples include:

- Excavators.
- Graders.
- Bulldozers.
- Loaders.
- Rollers.
- Compactors.
- Dump trucks.
- Other trucks.
- Cars and light vehicles.
- Generators.
- Workshop equipment.
- Other specialised machinery.

New categories should be manageable through authorised system configuration rather than requiring software changes.

The system should not assume that machines belonging to the same category are interchangeable.

## 6. Machine status

The interface must distinguish operational availability from repair and maintenance information.

The primary availability statuses should include:

- Available.
- In use.
- Restricted.
- Under repair.
- Out of service.

An additional uncertain status should be available when the workshop cannot confidently confirm readiness.

The interface should explain why a machine is restricted or unavailable.

For example:

- Awaiting spare parts.
- Mechanical defect.
- Hydraulic problem.
- Safety concern.
- Scheduled maintenance.
- Awaiting inspection.
- Repair not completed.

The system must not display a machine as available merely because no breakdown has been entered.

## 7. Availability for the next working day

The workshop should provide a practical overview of expected machinery availability for the following working day.

The normal workshop reporting point is approximately 5:00 pm.

The interface should show:

- Available tomorrow.
- Unavailable tomorrow.
- Restricted tomorrow.
- Uncertain tomorrow.

Mechanics should be able to update the expected status during the day.

Where a machine is unlikely to be ready by the end of the working day, the system should normally indicate that it is not expected to be ready the following morning.

An exception may be recorded when a repair is expected to be completed outside normal working hours.

The system must distinguish confirmed readiness from an estimate.

## 8. Management machinery overview

The General Managers should have access to a concise machinery overview.

It should identify:

- Equipment available for allocation.
- Equipment already assigned.
- Equipment unavailable.
- Machinery affecting important projects.
- Significant outstanding repairs.
- Expected availability changes.

The overview should help management identify operational consequences.

For example, an unavailable grader may affect road preparation, while an unavailable excavator at a gravel operation may prevent truck loading.

The system should allow management to open the relevant project, machine and repair records directly.

## 9. Machine assignment

The interface should support assignment of machinery to:

- Projects.
- Camps.
- Operational activities.
- Operators.
- Temporary work locations.

An assignment should identify:

- Machine.
- Project or activity.
- Location.
- Assigned operator, where applicable.
- Responsible Team Leader.
- Assignment start date.
- Expected duration, if known.
- Assignment status.

The system should distinguish a planned assignment from an actual operational assignment.

An assignment must not automatically establish that the machine is physically present at the destination.

Physical movements should be recorded separately.

## 10. Operator assignment

The machine interface should display the currently assigned operator.

It should also provide access to the operator's relevant competency information.

This should include:

- Authorised machine types.
- Demonstrated experience.
- Known machine preferences.
- Previous assignments.
- Relevant training.
- Current restrictions.
- Authorisation status.

The system must distinguish experience from formal authorisation.

An operator's experience with one machine type must not automatically grant permission to operate another.

## 11. Operator competence and practical experience

The system should support a practical competency profile.

Management may consider:

- Direct observation.
- Feedback from colleagues.
- Team Leader assessments.
- Work quality.
- Productivity.
- Reliability.
- Experience in difficult working conditions.
- Familiarity with particular machine types.

Speed alone must not be treated as proof of productivity or competence.

The system should support ongoing informal assessment rather than forcing unnecessary formal testing.

Practical tests may be recorded when an operator is new, receives training, changes machine type or requires reassessment.

Competency improvements must not automatically grant independent operating authorisation.

## 12. Machine preferences and continuity

The interface should record an operator's normal or preferred machine where appropriate.

It should distinguish:

- Normal machine assignment.
- Preferred machine.
- Other demonstrated competencies.
- Temporary assignments.
- Reasons for changes.
- Assignment history.

The system should recognise that operators often work more effectively when familiar with their normal machines.

Management may rotate operators when operational circumstances require it.

The interface should support continuity without preventing authorised management from changing assignments.

## 13. Assignment recommendations

The system may help management identify suitable operator and machine combinations.

Recommendations may consider:

- Operator competence.
- Formal authorisation.
- Machine availability.
- Project requirements.
- Previous experience.
- Known preferences.
- Operational continuity.

However, the system must not automatically make final assignments.

The General Managers retain management authority over workforce and machinery allocation.

Technical recommendations from Team Leaders and workshop personnel should remain available to support decisions.

## 14. Assignment conflicts

The interface should identify possible assignment conflicts.

Examples include:

- One machine assigned to two projects at the same time.
- One operator assigned to overlapping activities.
- An operator not authorised for the machine.
- A machine unavailable for the proposed period.
- A machine physically located elsewhere.
- A project requiring machinery that is not available.

The system should distinguish genuine conflicts from legitimate temporary arrangements.

Warnings should explain the problem and provide access to the relevant records.

The system must not silently change existing assignments to resolve conflicts.

## 15. Acceptance criteria

The machinery overview and assignment interfaces should be tested to confirm that:

- Every machine has a unique and persistent identity.
- Similar machines can be distinguished.
- Availability and repair status are separate.
- Management can see the operational fleet situation.
- Expected next-day readiness is visible.
- Planned and actual assignments are distinguishable.
- Operator competence and authorisation remain separate.
- Machine preferences and assignment history are preserved.
- Assignment conflicts are identified.
- Final allocation decisions remain under authorised management control.

**End of Part 1 of 4.**
# Part 2 — Workshop Operations, Breakdowns, Repairs and Maintenance

## 16. Purpose

This section defines the interfaces used by mechanics to manage workshop activities, diagnose defects, record repairs and communicate machinery readiness.

The design must support mechanics in doing their actual work rather than turning the workshop into an administrative office.

Mechanics should be able to record essential information quickly, using simple forms and minimal unnecessary typing.

## 17. Workshop dashboard

The workshop dashboard should provide a practical overview of machinery requiring attention.

It should display:

- Machines currently under repair.
- Machines awaiting inspection.
- Machines awaiting spare parts.
- Machines restricted from operation.
- Machines out of service.
- Repairs completed but awaiting confirmation.
- Expected machinery availability for the following day.
- Important maintenance work due.

The dashboard should allow mechanics to open the relevant machine record or repair job directly.

It should also provide management with an overview of significant workshop issues without interfering with the mechanics' technical responsibilities.

## 18. Workshop team organisation

The mechanics operate as a self-managing technical team.

The system must not assume the existence of a workshop supervisor.

Mechanics should be able to organise their routine repair work and determine the appropriate technical repair priorities.

Where the operational importance of a repair is obvious, mechanics should be able to address it immediately.

Management intervention should normally be required when a repair involves:

- Significant expenditure.
- Unusual or expensive spare parts.
- External specialist assistance.
- A substantial operational impact.
- Competing company-wide priorities.
- A decision outside normal workshop authority.

The system should record decisions and approvals without imposing unnecessary management approval on ordinary technical work.

## 19. Breakdown reporting

Machine operators should be able to report breakdowns directly to the mechanics.

The breakdown interface should support quick reporting through:

- Machine identification.
- Short text description.
- Voice recording.
- Photograph.
- Current location.
- Time of occurrence.
- Operational impact.

The operator should not be expected to diagnose the technical cause.

The mechanics should receive the report and assess the problem.

The system should record who reported the breakdown and when.

## 20. Breakdown assessment

Mechanics should be able to assess a reported breakdown and create or update the corresponding repair record.

The assessment should capture:

- Reported symptoms.
- Technical findings.
- Suspected cause.
- Confirmed cause, when established.
- Safety implications.
- Repair priority.
- Required parts.
- Expected repair duration, where known.

The system should distinguish an operator's description from the mechanic's technical diagnosis.

Unconfirmed causes must not be presented as established facts.

## 21. Repair job records

Each significant repair should have a repair job record linked to the machine.

The record should include:

- Machine ID.
- Date reported.
- Reporting person.
- Assigned mechanic or mechanics.
- Description of the problem.
- Diagnosis.
- Work undertaken.
- Parts used.
- Consumables used, where known.
- External assistance, if applicable.
- Repair status.
- Completion date.
- Final operational assessment.

The interface should allow mechanics to update an existing repair record rather than creating unnecessary duplicate records.

Routine minor work should remain quick to record.

## 22. Repair status

The workshop interface should provide clear repair statuses.

Suggested statuses include:

- Reported.
- Awaiting assessment.
- Diagnosed.
- Awaiting parts.
- Repair in progress.
- Awaiting testing.
- Completed.
- Unable to repair.
- Cancelled.

The status should reflect the actual repair situation.

A repair marked completed must not automatically mean that the machine has been confirmed ready for unrestricted operation.

## 23. Repair priorities

Mechanics should be able to organise repair priorities according to technical urgency and operational importance.

The interface should provide relevant project context.

For example:

- An excavator working in a gravel operation may be essential to truck loading.
- A grader may be critical to road preparation.
- A roller may be required to complete a road section.
- A vehicle may be essential to transporting personnel or materials.

The system should help mechanics understand these consequences.

It should not automatically decide technical priorities or override professional judgement.

Where competing priorities require management intervention, mechanics should be able to flag the issue for the General Managers.

## 24. Repair completion and readiness

When a repair is completed, mechanics should record the work undertaken and assess the machine's operational condition.

The interface should allow the mechanic to indicate:

- Ready for normal operation.
- Ready with restrictions.
- Requires further testing.
- Not ready.
- Further work required.

The machine availability status should be updated consistently with the repair assessment.

Where restrictions remain, they should be clearly visible to management and the assigned operator.

A machine with a serious unresolved safety defect must not be presented as normally available.

## 25. End-of-day workshop readiness

The workshop should provide a simple end-of-day readiness overview, normally around 5:00 pm.

Mechanics should be able to confirm the expected status of machinery for the following working day.

The interface should show:

- Available tomorrow.
- Unavailable tomorrow.
- Restricted tomorrow.
- Uncertain.

For unavailable machinery, mechanics should identify the principal reason.

This may include:

- Repair still in progress.
- Awaiting parts.
- Further diagnosis required.
- Safety defect.
- External repair required.

This overview should help management plan the next working day.

It should not require mechanics to prepare lengthy reports.

## 26. Maintenance scheduling

The system should support preventive and scheduled maintenance.

Maintenance requirements may be based on:

- Operating hours.
- Calendar intervals.
- Manufacturer recommendations.
- Recorded service history.
- Known machine condition.
- Specific operational requirements.

The interface should show upcoming maintenance and overdue items.

Maintenance schedules should be configurable and linked to individual machines.

The system should distinguish scheduled maintenance from unplanned breakdown repairs.

## 27. Operating-hour records

Where hour meters are available, the system should record machine operating hours.

The interface should support:

- Recorded hour-meter reading.
- Date and time.
- Person reporting the reading.
- Previous reading.
- Calculated usage, where valid.

The system should identify implausible or inconsistent readings for review.

Where a machine has no reliable hour meter, the system should not invent operating-hour information.

## 28. Routine servicing

Routine servicing should be straightforward to record.

Examples include:

- Engine oil changes.
- Oil filter replacement.
- Fuel filter replacement.
- Air filter servicing.
- Hydraulic oil servicing.
- Coolant checks.
- Greasing.
- General inspections.

The record should identify what was done, when and by whom.

Relevant quantities and parts should be recorded when known.

The system must not make ordinary servicing unnecessarily complicated.

## 29. Spare parts and consumables

Mechanics should be able to record spare parts and consumables used during repairs and maintenance.

Examples include:

- Filters.
- Bearings.
- Belts.
- Hoses.
- Hydraulic components.
- Engine oil.
- Hydraulic oil.
- Coolant.
- Grease.
- Other workshop consumables.

Where stock is managed by the warehouse, the repair record should link to the corresponding stock issue.

The mechanic should identify the required parts and technical specifications.

The system should not treat a requested part as physically issued or consumed until the relevant transaction has been recorded.

## 30. External repairs and servicing

The system should support work carried out by external specialists.

This is particularly relevant to ordinary cars and light vehicles.

Routine oil and filter servicing and basic inspections may be performed internally.

Specialist repairs to ordinary cars and light vehicles should normally be handled by the appropriate dealership or specialist provider.

The record should capture:

- Vehicle or machine.
- External provider.
- Date.
- Work performed.
- Parts supplied.
- Cost, where available.
- Invoice or supporting document.
- Next service requirement.

Internal and external work must appear in the same machine service history.

## 31. Mechanics' tools and workshop equipment

Mechanics may use their own personal tool sets.

These personal tool sets should remain under the responsibility of the individual mechanics and should not routinely be treated as shared warehouse inventory.

Company workshop tools and equipment should be recorded separately.

Where company tools are assigned to the workshop or an individual mechanic, the system should preserve that responsibility.

The interface should avoid unnecessary tool issue and return procedures for personal mechanic-owned equipment.

## 32. Workshop communications

The workshop interface should support communication between mechanics, machine operators, Team Leaders and management.

Mechanics should be able to communicate:

- Repair progress.
- Parts requirements.
- Expected completion.
- Operational restrictions.
- Safety concerns.
- Significant changes in machine readiness.

Mechanics should inform management when a repair has operational consequences.

Where a project is affected, the relevant Team Leader or Team Clerk should receive the necessary information.

The system should not require mechanics to communicate every routine technical detail through management.

## 33. Acceptance criteria

Workshop interfaces should be tested to confirm that:

- Operators can report breakdowns quickly.
- Mechanics can assess and record defects.
- Repair records remain linked to individual machines.
- Routine repairs can be recorded without excessive paperwork.
- Technical priorities remain under mechanic control.
- Significant expenditure and external assistance can be escalated.
- Repair completion and machine readiness are distinguishable.
- End-of-day readiness is visible.
- Preventive maintenance can be scheduled.
- Operating-hour information is not invented.
- Internal and external servicing appear in the same history.
- Personal mechanic tools are distinguished from company equipment.

**End of Part 2 of 4.**
# Part 3 — Machine Movements, Inspections, Training and Specialist Contractors

## 34. Purpose

This section defines the interfaces used to record machinery movements, operational inspections, operator training and specialist contractor engagements.

The system must maintain a reliable history of where machinery has been, who has operated it and what condition it was in when responsibilities or locations changed.

The interface must remain practical for field personnel.

## 35. Machine movement records

The system should provide a dedicated workflow for recording machinery movements.

A movement record should identify:

- Machine ID.
- Origin.
- Destination.
- Project or operational purpose.
- Date and time.
- Person responsible for the movement.
- Transport method, where applicable.
- Receiving person or team.
- Relevant condition or inspection information.

The interface should distinguish physical location from project assignment.

A machine may be assigned to a project without having physically arrived there.

Likewise, a machine may be physically present at a location while awaiting formal assignment.

## 36. Movement between projects

When machinery moves between projects or operational locations, the movement should be recorded.

The record should preserve:

- Previous location.
- New location.
- Previous project assignment.
- New project assignment, where applicable.
- Responsible persons.
- Movement date.
- Reason for movement.

The system should retain the complete movement history.

It must not overwrite the previous location when a machine moves.

## 37. Transport of machinery

The interface should support different machinery transport arrangements.

Examples include:

- Self-propelled movement.
- Transport on a low-loader.
- Truck transport.
- External transport provider.
- Other authorised arrangements.

Where a machine is transported, the record should identify the transport method and responsible party.

Relevant transport documents or photographs should be attachable.

## 38. Inspection after movement

Machinery should be inspected when it moves between projects or work locations.

The inspection should be simple and practical.

It should record:

- Machine identity.
- Inspection date.
- Inspection person.
- General condition.
- Visible damage.
- New defects.
- Important observations.
- Photographs, where useful.
- Whether the machine can continue operating normally.

The purpose is to establish the machine's condition at the point of transfer.

The system should not automatically attribute damage or defects to the previous or receiving team.

Any discrepancy should be recorded for review.

## 39. Inspection after breakdown or repair

The interface should support inspections following breakdowns and repairs.

The mechanic should be able to record the machine's condition and operational readiness.

Where a repair has affected safety or operational reliability, appropriate testing should be recorded before the machine returns to normal service.

The system should retain the inspection result alongside the relevant repair history.

## 40. Inspection findings and defects

Inspection findings should be classified according to their operational significance.

Examples include:

- Normal condition.
- Minor defect.
- Defect requiring monitoring.
- Restricted operation.
- Serious defect requiring removal from service.

The system should make serious defects prominent.

A defect should remain visible until it has been addressed or formally reviewed.

The system should not automatically close a defect simply because another inspection has been completed.

## 41. Inspection interface design

Inspection forms should be suitable for Android handheld devices and tablets.

They should use:

- Clear machine identification.
- Simple selectable answers.
- Photographs.
- Short voice or text descriptions.
- Minimal required typing.

The interface should avoid requiring lengthy technical reports for ordinary inspections.

Detailed diagnosis and repair information should remain in the workshop workflow.

## 42. Operator training

The system should support operator training and supervised practical experience.

Training records should identify:

- Employee.
- Machine type.
- Specific machine, where relevant.
- Training date.
- Trainer or supervising operator.
- Training activity.
- Skills practised.
- Progress.
- Remaining limitations.
- Assessment or recommendation.

Training records should be linked to the employee's competency profile.

## 43. Supervised operation

A trainee may operate machinery only under direct supervision.

The experienced authorised operator must remain physically present throughout the supervised operation.

The interface should record:

- Trainee.
- Supervising operator.
- Machine.
- Date.
- Duration or operating period, where available.
- Training activity.
- Observations.
- Any safety or performance concerns.

The supervising operator remains responsible for the supervision.

The system must not treat supervised experience as independent operating authorisation.

## 44. Independent operating authorisation

Only the authorised General Managers may approve independent operating authorisation under the established management rules.

The system should distinguish:

- Training started.
- Supervised experience recorded.
- Competence assessment completed.
- Authorisation recommended.
- Authorisation approved.
- Authorisation suspended.
- Authorisation restored.

A positive training record or recommendation must not automatically grant independent permission.

The system should preserve the authorisation decision, responsible person and date.

## 45. Suspended authorisations

Where an operator's authorisation is suspended, the restriction should be immediately visible.

The interface should identify:

- Employee.
- Affected machine type.
- Date of suspension.
- Responsible decision-maker.
- Reason or reference to the relevant review.
- Conditions for reassessment.

Only authorised management should restore the independent authorisation.

The system should retain the complete history.

## 46. Specialist contractor operators

The system should support specialist contractors who supply their own operators to operate company machinery.

Contractor engagement must be separate from ordinary employee attendance and payroll.

The contractor record should include:

- Contractor identity.
- Operator identity.
- Experience.
- Qualifications, where verified.
- Relevant references.
- Machine type.
- Assigned company machine.
- Project.
- Engagement dates.
- Agreed weekly rate.
- Number of weeks worked.
- Adjustments or additional payments.
- Approval and payment records.
- Performance history.

The system should distinguish a contractor's stated experience from independently verified qualifications.

## 47. Specialist grader contractors

The interface should support arrangements where the company provides the grader and the contractor provides the operator.

The engagement should link:

- Contractor.
- Operator.
- Company-owned grader.
- Project.
- Engagement period.
- Agreed weekly rate.
- Weeks worked.
- Relevant adjustments.
- Approval.
- Payment status.

The company machine must retain its own maintenance, operating and assignment history.

The contractor's engagement must not be treated as a transfer of machine ownership.

## 48. Contractor performance and reputation

The system should allow management to maintain a history of specialist contractor engagements.

Relevant information may include:

- Previous projects.
- Work performed.
- Reliability.
- Quality.
- Technical experience.
- Safety performance.
- References.
- Management observations.

The interface should distinguish factual records from subjective assessments.

Contractor reputation should support future decisions without automatically determining eligibility for future work.

## 49. Operational technical leadership

The system should support experienced personnel who provide technical advice and informal leadership without necessarily holding a formal management position.

The interface should not automatically assign purchasing, disciplinary, personnel or general management authority merely because someone is experienced or respected.

Technical recommendations should be recorded separately from formal management decisions.

Where a person provides technical advice, the system should identify the advisory role without inventing a new organisational title.

## 50. Movement and assignment history

Each machine should provide a chronological history combining:

- Physical movements.
- Project assignments.
- Operator assignments.
- Inspections.
- Breakdowns.
- Repairs.
- Maintenance.
- Restrictions.
- Training activities involving the machine.

The interface should allow authorised users to filter this history by date, project, operator or event type. The company-wide operator assignment history view supports filtering by operator, machinery asset, assignment type and effective date range, while retaining links to the relevant machinery asset and the original assignment record. Assignment history is not evidence of attendance or physical presence.

The history should provide a reliable account of the machine's operational life.

## 51. Acceptance criteria

Movement, inspection, training and contractor interfaces should be tested to confirm that:

- Physical location and project assignment remain distinct.
- Every movement preserves the previous location.
- Movement responsibility is identifiable.
- Inspections can be completed quickly in the field.
- New defects are recorded without automatic attribution of blame.
- Post-repair inspections remain linked to repair records.
- Supervised operation is distinguishable from independent operation.
- Supervising operators remain identifiable.
- Training does not automatically grant authorisation.
- Only authorised management can approve or restore independent authorisation.
- Contractor engagements remain separate from employee payroll.
- Company machinery retains its own history when operated by contractors.
- Technical advice does not automatically create management authority.

**End of Part 3 of 4.**
# Part 4 — Operating Costs, Records, Reporting and Final Acceptance

## 52. Purpose

This section defines the remaining machinery and workshop interface requirements, including operating records, machinery-related costs, reporting, notifications, offline operation and final acceptance.

The objective is to connect machinery operations with the wider company management system while preserving practical workshop workflows.

## 53. Machine operating records

The machine interface should provide a chronological record of operational activity.

Where information is available, records should include:

- Machine.
- Date.
- Operator.
- Project.
- Operating location.
- Hour-meter reading.
- Fuel consumption.
- Significant operational events.
- Relevant maintenance or defect information.

The system should distinguish recorded facts from estimates.

Missing information must remain identifiable rather than being replaced with invented values.

## 54. Fuel and lubricant records

The system should support recording fuel and lubricant consumption against individual machines.

Relevant records may include:

- Machine ID.
- Date and time.
- Fuel or lubricant type.
- Quantity.
- Operator.
- Person dispensing or recording the quantity.
- Camp or storage location.
- Project or cost centre.
- Hour-meter reading, where available.

The system should support litres as the standard measurement for liquids.

Fuel records should eventually integrate with the warehouse and fuel-storage workflows.

A planned fuel transaction must not be treated as actual consumption until it has been recorded.

## 55. Machinery operating costs

The system should support the collection of machinery-related cost information.

Examples include:

- Diesel.
- Engine oil.
- Hydraulic oil.
- Grease and lubricants.
- Filters.
- Spare parts.
- Routine servicing.
- Repairs.
- External workshop services.
- Transport associated with machinery.

Costs should be linked to the individual machine whenever reliable identification is possible.

The system should also allow costs to be associated with projects and operational cost centres.

Depreciation calculations are outside the initial machinery interface scope.

## 56. Machinery cost reporting

Authorised management users should be able to review machinery-related expenditure.

Reports may include:

- Fuel consumption by machine.
- Lubricant consumption.
- Maintenance expenditure.
- Repair expenditure.
- Spare parts expenditure.
- External repair costs.
- Total recorded operating costs.
- Cost allocation by project.

The interface should distinguish actual recorded expenditure from estimates.

Cost-per-hour calculations should only be presented when the underlying operating-hour and cost information is sufficiently reliable.

The system must not automatically attribute poor productivity or high operating costs to an operator without considering machine condition, working conditions, workload and project circumstances.

## 57. Machinery history

Each machine should provide a complete chronological history.

The history should combine:

- Identification and ownership.
- Location changes.
- Project assignments.
- Operator assignments.
- Operating-hour records.
- Fuel and lubricant records.
- Inspections.
- Defects.
- Breakdowns.
- Repairs.
- Preventive maintenance.
- External servicing.
- Restrictions.
- Relevant photographs and documents.

The interface should allow authorised users to filter the history by date and event category.

Previous records must remain available after a machine changes location, operator or project.

## 58. Workshop reporting

The workshop interface should support practical reporting to management.

Reports should identify significant operational matters such as:

- Machinery unavailable.
- Repairs affecting project progress.
- Parts shortages.
- Serious defects.
- Unexpected repair expenditure.
- External assistance required.
- Major maintenance completed.
- Machinery expected to remain unavailable.

Routine workshop activity should not generate unnecessary management notifications.

The objective is to make important information available without interrupting mechanics during normal work.

## 59. Notifications and alerts

The system should generate notifications for significant machinery events.

Examples include:

- Machine reported broken down.
- Serious defect identified.
- Machine removed from service.
- Repair awaiting important parts.
- Major repair completed.
- Machine readiness changed.
- Scheduled maintenance overdue.
- Important inspection finding.
- Machinery assignment conflict.
- Machine movement affecting an active project.

Notifications should be directed to the people responsible for the affected work.

Critical safety and operational matters should remain visible to both General Managers.

Routine maintenance reminders should not be confused with urgent breakdown alerts.

## 60. Project impact

The machinery interface should identify the operational impact of unavailable equipment.

Where possible, the system should link an unavailable machine to:

- Its assigned project.
- Affected activities.
- Assigned workforce.
- Expected work delay.
- Alternative machinery requirements.
- Outstanding management decisions.

The interface should assist management in understanding consequences.

It must not automatically change project plans or reallocate machinery without authorised decisions.

## 61. Photographs and technical documents

Machine and workshop records should support photographs and attachments.

Examples include:

- Machine identification photographs.
- Defect photographs.
- Damage photographs.
- Repair progress.
- Completed repair work.
- Inspection findings.
- Spare part references.
- Technical manuals.
- Supplier documents.
- External repair invoices.

Original photographs should be preserved.

Attachments should remain linked to the relevant machine, repair, inspection or movement record.

The system should support offline capture and later synchronisation.

## 62. Offline workshop operation

The workshop interface must remain usable when the central server or internet connection is unavailable.

Mechanics should be able to:

- View locally available machine records.
- Record breakdowns.
- Update repair progress.
- Record maintenance.
- Complete inspections.
- Capture photographs.
- Record expected machinery readiness.

Changes should be stored safely on the device and synchronised when connectivity returns.

The interface should clearly distinguish:

- Saved locally.
- Awaiting synchronisation.
- Synchronised successfully.
- Synchronisation failed.
- Requires conflict review.

The system must not lose repair or inspection information because of temporary connectivity problems.

## 63. Security and permissions

Machinery records should follow the central role-based security architecture.

Access should reflect operational responsibilities.

Examples:

- General Managers: company-wide machinery oversight and authorised management decisions.
- Mechanics: technical repair, maintenance, inspection and workshop records.
- Team Leaders: relevant project machinery information and operational reporting.
- Team Clerks: relevant administrative and assignment information.
- Operators: their assigned machinery information and authorised defect reporting.
- Other personnel: only information required for their responsibilities.

Technical support access must not automatically grant business management authority.

Sensitive records and management decisions must remain protected and auditable.

## 64. Audit history

Important machinery actions should be recorded in the audit history.

Examples include:

- Changes to machine identification.
- Ownership changes.
- Availability changes.
- Machine movements.
- Operator assignments.
- Authorisation decisions.
- Repair status changes.
- Maintenance records.
- Inspection results.
- Cost corrections.
- Management approvals.

The system should identify who performed an action and when.

Corrections should preserve the original record and explain the reason for the change.

## 65. Cross-module integration

The machinery interface must use shared company records rather than maintaining competing versions of the same information.

It should integrate with:

- Employee and workforce management.
- Training and competency management.
- Projects and work assignments.
- Inventory and warehouse management.
- Purchasing and suppliers.
- Transport and fleet management.
- Financial management.
- Documents and attachments.
- Notifications and communications.
- Reporting and audit services.

Machine identity should be shared across these modules.

A repair record, stock issue, fuel transaction and project assignment should all refer to the same machine identity where applicable.

## 66. Implementation sequence

Suggested implementation order:

1. Machine register and identification.
2. Machinery dashboard and availability.
3. Machine and operator assignments.
4. Operator competency and authorisation display.
5. Breakdown reporting.
6. Workshop repair records.
7. Maintenance scheduling.
8. Movement and inspection records.
9. Training and supervised operation.
10. Specialist contractor engagements.
11. Fuel and lubricant records.
12. Machinery cost reporting.
13. Offline operation and synchronisation.
14. Permissions, audit and cross-module integration.
15. Testing and refinement.

The implementation should reuse shared services wherever possible.

## 67. Testing and acceptance

Testing should cover realistic machinery and workshop situations.

Examples include:

- Registering a new machine.
- Identifying two similar machines.
- Assigning machinery to a project.
- Changing an operator.
- Recording a breakdown.
- Diagnosing a defect.
- Creating a repair job.
- Recording spare parts.
- Completing a repair.
- Updating expected next-day readiness.
- Recording scheduled maintenance.
- Moving machinery between projects.
- Inspecting machinery after movement.
- Recording supervised operator training.
- Suspending an operating authorisation.
- Engaging a specialist contractor.
- Recording fuel consumption.
- Reviewing machinery operating costs.
- Recording repairs while offline.
- Synchronising workshop records after reconnection.

Acceptance must confirm that:

- Machinery identity remains consistent.
- Location and assignment are distinguishable.
- Availability reflects actual reported conditions.
- Mechanics can perform routine work without excessive administration.
- Operator competence and authorisation are properly controlled.
- Movement and inspection history is preserved.
- Repairs and maintenance remain traceable.
- Costs are based on recorded information.
- Offline records synchronise safely.
- Permissions and audit history are enforced.
- Management can understand the operational impact of machinery problems.

## 68. Relationship with other project documents

This document must be implemented consistently with:

- UI-001 — User Interface, Dashboards and Navigation Design.
- UI-002 — Dashboard Layout Specifications.
- UI-003 — Forms and Data Entry Design.
- UI-004 — Reports, Documents and PDF Presentation Design.
- UI-005 — Employee, Workforce, Attendance and Payroll Interface Design.
- UI-006 — Projects, Work Planning and Team Coordination Interface Design.
- ARC-001 — Architecture Overview.
- SEC-001 — Security and Access Architecture.
- SYNC-001 — Offline and Synchronisation Architecture.
- INT-001 — Integrations Architecture.
- DM-004 — Machinery, Equipment and Maintenance Data Model.
- DM-018 — Training, Competency, Qualifications and Authorisations Data Model.
- DM-019 — Workforce Planning, Skills Allocation and Resource Availability Data Model.
- DM-020 — Operational Scheduling, Work Planning and Task Management Data Model.
- DM-021 — Transport, Fleet Operations and Journey Management Data Model.

Any unresolved requirement or conflict must be recorded for review.

## 69. Final design principles

Machinery management must connect equipment condition, operator competence, project requirements and workshop readiness.

Mechanics must be able to manage technical work without unnecessary administrative interference.

Operators must be able to report problems quickly.

Management must have reliable information about machinery availability and operational consequences.

The system must preserve the complete history of every machine while remaining practical in the field and workshop.

**End of UI-007 — Machinery, Equipment and Workshop Management Interface Design.**


## Machinery location as-of lookup

The machine record should expose its current recorded location and allow authorised users to inspect the recorded location at a past date and time. The lookup must use the effective-dated movement history, not the time a record was entered. Before the first recorded arrival it should clearly return no recorded location. External destinations, including transit and outside repair facilities, must remain distinguishable from registered company locations. This is a read-only view and must not alter the movement history.


## Machinery operational-status history

Machine records should show the current recorded operational status and provide access to the full chronological status history. Authorised users should be able to inspect the recorded status at a past date and time. The history must remain read-only and must not be confused with project assignment or operator assignment.


## Machinery operator assignment supervisor roster

The company-wide machinery assignment roster should allow authorised users to filter supervised and trainee assignments by the nominated supervisor employee. The filter is an administrative view of the recorded assignment relationship only. It must not be presented as proof of physical presence or actual direct supervision.

## Machinery operator roster machinery-type filter

The company-wide operator assignment roster should allow filtering by machinery type as well as individual machine, operator, nominated supervisor, assignment category and effective period. Type filtering groups assignments across assets of the selected type. The display must continue to distinguish recorded assignment from actual attendance, competence assessment or physical presence.


## Machinery operator roster employment-status filter

The company-wide operator assignment roster should allow authorised users to include only operators whose employee record is currently active, or only those whose employee record is currently inactive. When viewing historical assignments, the interface must make clear that this filter reflects the employee's current status, not their employment status at the historical assignment date.


## Machinery operator roster supervisor employment-status filter

The company-wide operator assignment roster should allow authorised users to filter assignments by whether the nominated supervisor's employee record is currently active or inactive. When historical assignments are shown, the interface must identify this as the supervisor's current status, not their employment status at the historical assignment date. It must not present the assignment as proof of physical presence or actual direct supervision.


The company-wide machinery operator assignment roster should allow authorised users to filter by the exact operator authorisation record or nominated supervisor authorisation record linked to an assignment. The interface should label these as recorded authorisation evidence, not as a live validity determination. Filters must remain company-scoped and must not imply attendance or actual supervision.


## Machinery operator roster authorisation-status filters

The company-wide assignment roster should also allow filtering by the linked asset's lifecycle classification: Active, Retired, Disposed, Sold or Lost. The interface must distinguish this legal/administrative lifecycle field from operational readiness, availability, repair state and safety restriction. A retired or disposed asset's historical operator assignments should remain discoverable.

The company-wide assignment roster should allow filtering by the current stored status of the authorisation linked to the operator and, separately, the nominated supervisor. Present the supported values as Active, Suspended and Withdrawn. When historical assignments are displayed, clearly label this as the grant's current status, not its status at the historical assignment date. Do not imply that this filter alone determines historical assignment validity or expiry.


### Operator roster authorisation expiry filters

The company-wide operator assignment roster should allow filtering by the recorded operator's or nominated supervisor's authorisation expiry date. A date threshold should identify linked grants with a recorded non-null expiry date on or before that date, supporting renewal follow-up. The display must distinguish expiry date from grant status: an active grant may be approaching expiry, while suspended or withdrawn remain separate statuses. Historical assignment views use the current stored grant expiry and must not present it as a reconstruction of the grant's historical state.


### Machinery operator roster authorisation definition filters

The company-wide operator assignment roster should allow filtering by the authorisation definition associated with the recorded operator grant and, separately, the nominated supervisor grant. The interface should distinguish the definition from the individual grant record and its current status or expiry. The filter must remain company-scoped and must not imply an authorisation-level hierarchy, attendance or actual supervision.


### Machinery operator roster authorisation-level filters

Provide separate exact-match filters for the recorded operator-grant level and nominated supervisor-grant level. Display level labels as stored. Do not sort, rank or imply that one level is superior to another unless a separately governed hierarchy is defined. Keep level distinct from authorisation definition, grant status and expiry.


### Machinery operator roster authorisation expiry-presence filters

Provide separate yes/no filters for whether the recorded operator grant and nominated supervisor grant have an expiry date. Distinguish a linked grant with no expiry date from an assignment with no grant linked for that role. In historical views, identify the values as current stored grant metadata, not a reconstruction of historical validity. Keep expiry presence distinct from grant status and from an expiry-date threshold.


The company-wide machinery operator roster supports inclusive effective-start-date filters for the exact operator and nominated-supervisor authorisation grants. These filters describe the grant's currently stored effective start date and do not imply that the grant was valid at a historical assignment time.
