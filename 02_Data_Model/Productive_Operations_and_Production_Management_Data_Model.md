# DM-012 — Productive Operations and Production Management Data Model

**Document ID:** DM-012  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Document category:** Data Model  
**Parent project:** Camp Operations Manager

---

## 1. Purpose and Scope

### 1.1 Purpose

This document defines the architecture for the productive operations layer of Camp Operations Manager.

The productive layer builds upon the common operational foundation established by the earlier data-model documents.

Its purpose is to manage the activities through which a company transforms land, labour, machinery, materials and other resources into measurable production output.

The initial productive application will use commercial rice farming as its first concrete example.

The architecture must nevertheless remain sufficiently flexible to support other industries without requiring the common operational foundation to be redesigned.

### 1.2 The three architectural layers

The long-term platform is organised into three complementary layers.

**Layer 1 — Common operational foundation**

Provides the reusable infrastructure and management capabilities:

- Company and organisational structure.
- Camps, sites and facilities.
- Employees and workforce management.
- Machinery and equipment.
- Inventory and purchasing.
- Projects and work assignments.
- Communications and reporting.
- Health, safety and incident management.
- Security, offline operation and synchronisation.
- Shared documents, geographical information and reporting.

**Layer 2 — Productive operations**

Manages industry-specific production activities.

For the initial rice-farming application, this includes:

- Agricultural land and growing areas.
- Fields and field preparation.
- Planting and crop cycles.
- Seeds and agricultural inputs.
- Irrigation and water management.
- Crop maintenance.
- Machinery and labour allocation.
- Crop condition and field inspections.
- Harvesting.
- Production quantities and yields.
- Storage and production losses.

**Layer 3 — Financial management and accounting**

Connects operational activity and production output to financial performance.

It will eventually support:

- Production costs.
- Labour costs.
- Machinery operating costs.
- Agricultural inputs.
- Harvesting and transport costs.
- Production cost per hectare.
- Production cost per tonne.
- Revenue and sales.
- Profitability and financial reporting.
- Formal accounting.

The layers must share data and business identities rather than maintain competing records.

### 1.3 Initial implementation scope

The first implementation must establish the data structures and relationships needed for productive operations.

Rice farming will provide the first practical model for validating the architecture.

The initial development should not attempt to implement every agricultural feature simultaneously.

The architecture should establish the complete direction while allowing functionality to be introduced progressively.

### 1.4 Relationship with existing documents

This document builds upon:

- DM-001 — Core Data Model.
- DM-002 — Employee and Employment Data Model.
- DM-003 — Projects and Work Assignments Data Model.
- DM-004 — Machinery, Equipment and Maintenance Data Model.
- DM-005 — Inventory, Warehouse and Stock Management Data Model.
- DM-006 — Purchasing, Suppliers and Deliveries Data Model.
- DM-007 — Kitchen, Food and Camp Rations Data Model.
- DM-008 — Health, Safety and Incident Management Data Model.
- DM-009 — Facilities and Camp Infrastructure Data Model.
- DM-010 — Communications, Instructions and Reporting Data Model.
- DM-011 — Financial Management and Accounting Data Model.
- DM-019 — Workforce Planning, Skills Allocation and Resource Availability Data Model.
- DM-020 — Operational Scheduling, Work Planning and Task Management Data Model.

The productive layer must reuse these shared records wherever appropriate.

For example, an agricultural activity must reference existing employees, machinery, inventory items and projects rather than create separate agricultural versions of those records.

---

## 2. Fundamental Production Management Principles

### 2.1 Production is measurable work

The productive layer must record what the company intends to produce, what work is performed, what resources are consumed and what output is achieved.

It must distinguish:

- Planned production.
- Approved production plans.
- Work actually performed.
- Resources actually used.
- Measured production output.
- Verified production results.
- Losses, delays and variations.

An intention to perform work must never be confused with completed work.

### 2.2 Production must be traceable

Every significant production activity should be traceable to its location, period, responsible personnel and associated resources.

Where applicable, records should identify:

- Production area.
- Production cycle.
- Activity.
- Date and time.
- Employees involved.
- Machinery used.
- Materials and inputs consumed.
- Quantities.
- Work completion status.
- Recorded results.
- Supporting photographs or documents.

### 2.3 Planned versus actual production

The system must preserve the original production plan.

Actual results must be recorded separately.

Management should be able to compare:

- Planned area versus actual area.
- Planned activities versus completed activities.
- Planned resource requirements versus actual consumption.
- Planned production versus measured output.
- Target yield versus actual yield.
- Expected completion versus actual completion.

Revisions must preserve the original plan and identify who authorised the change.

### 2.4 Production and projects are related but distinct

A project represents an organised body of work with defined objectives, responsibilities and management.

A production cycle represents a specific productive process over time.

For example, preparing agricultural land, establishing irrigation and constructing storage facilities may be managed as projects.

Growing and harvesting a rice crop is a production cycle.

The two may be linked, but they must not be treated as interchangeable records.

### 2.5 Production must reflect physical reality

The system must accommodate actual field conditions.

These may include:

- Weather interruptions.
- Flooding.
- Water shortages.
- Poor ground conditions.
- Machinery breakdowns.
- Labour shortages.
- Delayed agricultural inputs.
- Crop disease.
- Pest damage.
- Uneven crop development.
- Harvesting difficulties.

The system must record what happened without automatically assuming that a missed target indicates poor performance.

### 2.6 Production records must support future analysis

Production information should accumulate over time.

Historical records will eventually help management understand:

- Productivity.
- Seasonal variations.
- Resource consumption.
- Machinery utilisation.
- Labour requirements.
- Production costs.
- Crop performance.
- Yield differences between fields.
- Operational bottlenecks.

Historical data must remain available for comparison across production cycles.

---

## 3. Rice Farming as the Initial Productive Application

### 3.1 Purpose of the initial example

Rice farming will be used to validate the productive operations architecture.

It provides a practical example of an industry in which production depends on land, infrastructure, water, machinery, labour, agricultural inputs, timing and measurable output.

The architecture must support the complete production lifecycle rather than simply record harvested quantities.

### 3.2 General rice production lifecycle

The system should eventually support the following stages:

1. Agricultural land identification and assessment.
2. Field planning and preparation.
3. Water supply and irrigation preparation.
4. Soil preparation and levelling.
5. Seed selection and preparation.
6. Planting or transplanting.
7. Water management.
8. Fertilising and crop maintenance.
9. Weed, pest and disease management.
10. Crop inspections and development monitoring.
11. Harvest preparation.
12. Harvesting.
13. Drying and post-harvest handling.
14. Storage.
15. Production measurement and reconciliation.
16. Sale, distribution or further processing.

Not every rice-growing method follows exactly the same sequence.

The system must therefore support configurable production methods and activities rather than enforce one universal procedure.

### 3.3 Production methods

The architecture must not assume that all rice farming uses the same cultivation method.

Possible methods include:

- Direct seeding.
- Transplanting seedlings.
- Wetland or paddy cultivation.
- Rain-fed cultivation.
- Irrigated cultivation.

The actual methods, equipment and management practices will be determined when the agricultural operation is designed.

### 3.4 Production cycles

Each rice-growing cycle must have its own identity.

A production cycle should record:

- Unique cycle ID.
- Production enterprise.
- Growing season or cycle name.
- Planned start date.
- Actual start date.
- Expected harvest period.
- Actual harvest period.
- Production method.
- Responsible manager.
- Status.
- Associated growing areas.
- Relevant production plans.
- Supporting records.

Production cycles must remain historically available after harvesting and closure.

A new cycle must not overwrite the records of a previous crop grown on the same land.

### 3.5 Configurable production stages

Production stages must be configurable.

A manager should be able to adapt the sequence to local conditions, agricultural methods and operational requirements.

The system must support stages that:

- Are mandatory.
- Are optional.
- Depend on previous activities.
- Overlap in time.
- Are repeated when necessary.
- Are suspended or delayed.
- Require inspection or approval before proceeding.

The system must not prevent legitimate field operations simply because an unusual sequence was required.

---

**End of Part 1**

## 4. Agricultural Land and Growing-Area Management

### 4.1 Purpose

The system must maintain a structured record of the land used for agricultural production.

Land is a physical asset and production resource. It must be identifiable independently of individual production cycles.

The same land may be used repeatedly across different seasons and production cycles.

### 4.2 Land records

Each agricultural property or operational landholding should have a permanent record containing:

- Unique landholding ID.
- Name or reference.
- Owner or legal entity, where applicable.
- Location.
- Geographical coordinates.
- Total known area.
- Land description.
- Access information.
- Water availability.
- Relevant infrastructure.
- Supporting maps, photographs and documents.
- Current status.

Ownership, lease arrangements, access rights and operational control must be distinguishable.

The system must not assume that the company owns every area it uses.

### 4.3 Growing areas and fields

A landholding may contain multiple growing areas.

Each growing area should have a permanent identity and may contain one or more operational fields.

A field record should include:

- Unique field ID.
- Parent landholding.
- Field name or number.
- Geographical boundary, where available.
- Measured or estimated area.
- Area measurement unit.
- Terrain and ground characteristics.
- Soil information, where available.
- Water source and irrigation arrangements.
- Access and transport conditions.
- Current operational status.
- Photographs and supporting documents.

Fields must remain identifiable even when their boundaries or subdivisions change.

### 4.4 Field boundaries and mapping

The system should support geographical field boundaries rather than relying exclusively on written descriptions or approximate coordinates.

Where available, field boundaries should be stored using a suitable geographical representation.

The system should support:

- GPS coordinates.
- Boundary points.
- Polygon representations.
- Area calculations.
- Maps and aerial imagery references.
- Field access routes.
- Irrigation and drainage features.

Initial implementation may use simpler location records where accurate surveying information is unavailable.

Measured, surveyed and estimated areas must be clearly distinguished.

### 4.5 Field subdivisions and changes

Fields may be divided, combined or reconfigured.

The system must preserve the history of these changes.

For example, if one field is divided into two smaller fields, the original field record must not simply disappear.

The system should record:

- Previous field identity.
- New field identities.
- Effective date.
- Reason for the change.
- Person responsible.
- Supporting documentation.

Historical production records must continue to refer to the correct field configuration that existed when the work took place.

### 4.6 Land condition and suitability

The system should gradually build a useful history of each growing area.

Relevant information may include:

- Soil type.
- Soil condition.
- Drainage.
- Water availability.
- Flooding history.
- Slope and elevation.
- Previous crops.
- Previous cultivation methods.
- Known limitations.
- Access restrictions.
- Improvement works.

The system should distinguish verified technical information from observations and estimates.

Detailed soil testing and laboratory data may be introduced in a later agricultural phase.

### 4.7 Land improvements and infrastructure

Agricultural land may require permanent or temporary improvements.

Examples include:

- Irrigation channels.
- Drainage systems.
- Water pumps.
- Access roads.
- Culverts.
- Field levelling.
- Embankments.
- Storage structures.
- Fencing.
- Water reservoirs.

These assets and facilities must reference the appropriate shared machinery, infrastructure, maintenance and project records.

The productive layer should identify their agricultural purpose without duplicating the common infrastructure records.

---

## 5. Production Plans and Field Allocation

### 5.1 Production planning

A production plan defines the agronomic and production intent: what management intends to produce, where, during which production cycle and with which production methods and targets.

A production plan may cover an entire production cycle, an individual growing area or a specific production stage.

Production planning is distinct from the detailed operational planning used to execute the work. The productive model owns crop- and production-specific plans, cycles, field selections, agronomic methods and production targets. Operational stages, activities, tasks, dependencies, accountable task owners, work schedules and execution status must use DM-020 and be linked to the relevant production plan or cycle.

### 5.2 Production plan records

A production plan should contain:

- Unique production plan ID.
- Production cycle.
- Relevant landholding and fields.
- Production objectives and targets.
- Planned production method.
- Target area.
- Production-specific phases or target windows.
- Expected output, where reasonably estimable.
- Agricultural input requirements and estimated quantities.
- High-level machinery and workforce demand summaries, linked to the relevant operational requirements in DM-020 and workforce planning in DM-019.
- References to the operational plans, stages or tasks in DM-020 that will execute the production work.
- Responsible manager.
- Approval status.
- Production-plan revision history.

Detailed work stages, task schedules, workforce allocations, machinery assignments and operational material requirements must not be duplicated in the production plan. They remain governed by DM-020, DM-019, DM-004 and the relevant inventory or purchasing models.

Plans must be practical working records, not merely documents stored as attachments.

### 5.3 Field allocation

A production cycle may involve several fields.

The system must record which fields are included in the cycle and their individual roles.

For example:

- Field A — early planting.
- Field B — later planting.
- Field C — experimental cultivation method.

Each field may have different dates, methods, inputs and expected outputs.

A production cycle must not assume that every field starts or finishes simultaneously.

### 5.4 Production targets

Targets may be defined at different levels:

- Entire production operation.
- Production cycle.
- Landholding.
- Growing area.
- Individual field.
- Specific activity or stage.

Targets should use appropriate measurement units.

Examples include:

- Hectares prepared.
- Hectares planted.
- Tonnes of seed required.
- Litres of water used, where measurable.
- Kilograms of fertiliser applied.
- Tonnes harvested.
- Tonnes of saleable rice.

The system must retain the unit used for each measurement.

### 5.5 Plan revisions and approvals

Production plans may need adjustment due to changing conditions.

The system must preserve:

- Original plan.
- Proposed revisions.
- Reason for each revision.
- Person proposing the change.
- Management decision.
- Approval date.
- Effective date.
- Resulting approved plan.

Where possible, the system should identify the operational consequences of significant changes.

Examples include additional machinery requirements, extra labour, delayed planting or changes to expected harvest dates.

The original production plan must remain available for comparison. These revisions govern production intent, agronomic methods and production targets. Any resulting operational plan or schedule revisions must be approved and retained under DM-020; changes to consolidated workforce demand and allocations must be handled under DM-019.

### 5.6 Production status

Production plans and individual activities should have clear statuses.

Suggested plan statuses:

- Draft.
- Submitted for review.
- Approved.
- In progress.
- Suspended.
- Completed.
- Cancelled.

Operational task and activity execution statuses are governed by DM-020. The productive layer may display those linked statuses but must not maintain a competing operational task-status workflow.

Production-specific result and verification states may be recorded where needed, such as awaiting measurement, awaiting quality inspection, verified or requiring corrective production action. These states describe the production result, not whether the underlying operational task is open or closed.

### 5.7 Management responsibility

Production planning must respect the established management structure.

General Managers retain company-level authority over production priorities and approval of production plans. Workforce demand planning and allocation decisions are recorded under DM-019, while detailed operational plan and schedule approvals are recorded under DM-020.

Technical personnel may prepare production recommendations and plans within their responsibilities.

Team Leaders and other authorised operational personnel may report field conditions, propose changes and provide technical input.

The system must not infer approval merely because someone entered or modified a plan.

---

**End of Part 2**

## 6. Agricultural Activities and Fieldwork Management

### 6.1 Purpose

The system must record the actual work performed during each production cycle.

Agricultural activity records capture production-specific work and results linked to production plans, fields and the resources used.

They must provide a reliable history of what happened in the field while linking to DM-020 for operational task identity, accountability, scheduling and execution status.

### 6.2 Activity definitions

The system should maintain configurable agricultural activity types.

Initial rice-farming examples include:

- Land clearing.
- Field preparation.
- Ploughing.
- Harrowing.
- Levelling.
- Drainage preparation.
- Irrigation preparation.
- Seed preparation.
- Planting.
- Transplanting.
- Fertilising.
- Weed control.
- Pest control.
- Crop inspection.
- Water management.
- Field maintenance.
- Harvest preparation.
- Harvesting.
- Drying.
- Post-harvest handling.

Each activity type may have its own requirements for measurements, inputs, inspections and completion evidence.

The system must not assume that every activity requires the same information.

### 6.3 Production activity records

A production activity record captures the agricultural or production-specific facts about work performed. It must link to the relevant production cycle, field and, where applicable, the operational plan, activity or task in DM-020.

A production activity record should include:

- Unique production activity record ID.
- Production cycle.
- Relevant field or growing area.
- Agricultural activity type.
- Reference to the related operational plan, stage, activity or task in DM-020.
- Actual date or period of the production event.
- Production-specific quantity completed.
- Measurement unit.
- Agricultural inputs actually used, linked to the relevant inventory and consumption records.
- Employee identities and actual participation references where relevant, without creating a separate workforce allocation.
- Machinery identities and actual use information where relevant, without creating a separate machine assignment.
- Recorded difficulties, field conditions or production observations.
- Supporting photographs, documents or voice reports.
- Production-specific verification or approval where required.

Operational task ownership, planned dates, task status, workforce allocation and machinery assignment remain governed by their respective common models. The productive layer records the production facts and links to those records.

An activity may cover only part of a field. The system must support partial production results and multiple work sessions.

### 6.4 Daily fieldwork records

The system should support practical daily recording of agricultural work.

A daily record may consolidate several production observations for activities performed by the same team or machinery on the same field. It is a production report, not a replacement for an operational task, workforce allocation or machine assignment.

It should identify:

- Date.
- Field.
- Activity performed.
- Work area or quantity completed.
- Personnel involved.
- Machinery used.
- Inputs consumed.
- Operating hours, where available.
- Conditions affecting the work.
- Work remaining, with a reference to the outstanding operational task or activity in DM-020.
- Responsible reporting person.

Personnel and machinery should be identified through their shared employee and machinery records. Actual workforce allocation and participation should link to DM-019 and attendance records; machinery assignments and use should link to DM-004.

The interface should make routine recording quick and straightforward.

Field personnel should not be required to complete lengthy forms for ordinary work.

### 6.5 Activity completion and verification

Recording an activity as completed must not automatically mean that its result has been technically verified.

Where verification is required, the system should distinguish:

- Reported as completed.
- Awaiting inspection.
- Verified.
- Rejected or requiring corrective work.

The responsible manager should determine which production results require verification.

Examples might include field levelling measurements, irrigation preparation, planting completion and harvesting measurements. Production-result verification is distinct from operational task completion and closure, which remain governed by DM-020.

### 6.6 Production prerequisites and operational dependencies

Agronomic and production prerequisites may be defined in the productive layer. For example, planting may require field preparation, suitable soil conditions and irrigation readiness.

The operational dependency between work stages, activities and tasks must be recorded in DM-020. The productive layer should reference those operational dependencies and may add production-specific prerequisites or warnings without creating a competing task-dependency system.

Authorised personnel must be able to record legitimate deviations from the planned production sequence, with the reason and responsible person. Any resulting operational schedule or task changes must be recorded under DM-020.

### 6.7 Weather and field conditions

Weather can directly affect agricultural operations.

The system should allow recording of:

- Rainfall observations.
- Heavy rain.
- Flooding.
- Drought or insufficient water.
- Excessive heat.
- Wind conditions.
- Ground conditions.
- Water availability.
- Other relevant environmental observations.

Where reliable weather-station or external weather data becomes available, it may be integrated later.

Manually reported field observations must remain distinguishable from automatically obtained measurements.

---

## 7. Workforce and Labour Integration

### 7.1 Shared employee identity

Agricultural workers must use the existing employee records defined in DM-002.

The productive layer must not create a separate employee database.

Each employee participation or workforce-allocation reference must use the permanent employee identity. The productive layer must not create a separate labour-assignment record.

### 7.2 Agricultural workforce participation

Workforce allocation to projects, operational activities and work periods is governed by DM-019. Operational task accountability and planned task execution are governed by DM-020.

The productive layer must reference the relevant employee identities and, where applicable, the approved workforce allocation and operational task or activity. It may record which employees actually participated in a production activity and the production output or work quantity associated with that participation.

A productive participation record may include:

- Employee ID.
- Production cycle and field.
- Agricultural activity.
- Related DM-019 workforce allocation reference, where applicable.
- Related DM-020 operational activity or task reference.
- Actual participation date or period, where recorded.
- Production quantity or contribution, where measurable.
- Team or responsible reporting person.

These records describe participation in productive work. They must not create a competing employee assignment, workforce allocation, transfer or attendance system.

### 7.3 Labour time and attendance

Actual attendance and payroll hours remain governed by the company's attendance and payroll models.

Workforce availability, planned allocations and transfers remain governed by DM-019. Operational task accountability and task execution remain governed by DM-020.

The productive layer may reference relevant attendance, work-entry, workforce-allocation and task-participation records to calculate production measures. It may record production-specific participation and output, but must not create or alter a competing attendance, payroll or workforce-allocation record.

Where an employee works on several production activities during a day, the productive output may be attributed to the relevant activity using linked participation and work records. The source time and attendance records must remain authoritative.

### 7.4 Labour productivity

The system should eventually support analysis of labour productivity.

Examples include:

- Hectares prepared per labour day.
- Hectares planted per labour day.
- Tonnes harvested per labour day.
- Labour hours per hectare.
- Labour hours per tonne produced.

These measurements must be interpreted in context.

Field conditions, production methods, machinery availability, crop condition and work quality can all affect results.

The system must not treat raw output figures as a complete measure of an employee's performance.

### 7.5 Supervision and reporting

Production activities should have clearly identified operational responsibility.

Team Leaders and other authorised operational personnel may:

- Propose or coordinate workforce requirements through DM-019 and operational tasks through DM-020 within their delegated authority.
- Record production progress.
- Report difficulties.
- Verify completed activities where authorised.
- Recommend adjustments.
- Submit production information to management.

General Managers retain the management authority defined in the common architecture.

---

## 8. Machinery and Equipment Integration

### 8.1 Shared machinery records

All agricultural machinery and equipment must reference the common machinery records defined in DM-004.

Examples include:

- Tractors.
- Ploughs.
- Harrows.
- Levelling equipment.
- Seeders.
- Transplanters.
- Irrigation pumps.
- Sprayers.
- Harvesters.
- Trailers.
- Drying equipment.

The productive layer must not create separate machinery identities.

### 8.2 Machinery use in production

Authoritative machinery identity, assignment periods, operator assignment, availability, technical restrictions and assignment history are governed by DM-004. Operational plans and task-specific machinery requirements are governed by DM-020.

The productive layer may record actual machinery use associated with a production activity. A machinery-use record should reference:

- Machine ID from DM-004.
- Production cycle.
- Field or location.
- Agricultural activity.
- Related operational plan, activity or task in DM-020, where applicable.
- Actual operating date or period.
- Operating-hour or meter readings, where reliably available.
- Work performed and production output.
- Fuel or other consumption, where measured and linked to its authoritative source.
- Supporting observations or evidence.

These are production-use and output records, not a second machinery assignment. The productive layer must not independently assign machinery, change its availability or duplicate its movement, operator or maintenance history.

A machine may work on several fields or activities during one production cycle. Each productive use record must retain its own history and links to the authoritative machine and operational records.

### 8.3 Machinery suitability

The system should distinguish between:

- Machine availability.
- Technical suitability.
- Operator competence.
- Operator authorisation.
- The authoritative machine assignment in DM-004.
- Actual productive use recorded by the productive layer.

A machine being available does not automatically mean that it is suitable for a particular field or activity.

Likewise, an operator's competence and authorisation must be considered separately from machine availability.

### 8.4 Operating hours and maintenance

Reliable machine-hour or meter readings must be recorded through the authoritative machinery records in DM-004 or linked to the verified source reading.

The productive layer may attribute those readings to a production cycle, field or agricultural activity for productivity analysis.

Agricultural machinery use must contribute to the shared machine history rather than create a separate meter, assignment or maintenance history.

### 8.5 Machinery productivity

The system should eventually support measurements such as:

- Hectares cultivated per machine hour.
- Hectares planted per machine hour.
- Tonnes harvested per machine hour.
- Fuel consumed per hectare.
- Machinery operating cost per hectare.

These figures must be calculated only when the underlying measurements are sufficiently reliable.

---

**End of Part 3**

## 9. Agricultural Inputs and Resource Consumption

### 9.1 Purpose

Agricultural production consumes materials, supplies, water and other resources.

The system must record planned requirements and actual consumption so that management can understand resource use throughout each production cycle.

### 9.2 Agricultural input categories

The initial rice-farming application should accommodate:

- Seeds.
- Fertilisers.
- Soil amendments.
- Herbicides.
- Pesticides.
- Fungicides.
- Agricultural chemicals.
- Fuel.
- Lubricants.
- Irrigation supplies.
- Packaging materials.
- Other agricultural consumables.

The categories must be configurable.

The architecture must not assume that every agricultural operation uses the same products or inputs.

### 9.3 Shared inventory integration

Agricultural inputs must reference the common inventory records defined in DM-005.

The system must not maintain separate stock balances for agricultural modules.

Where an input is held in a company warehouse, its receipt, storage, issue, return and adjustment must follow the common inventory workflow.

The productive layer should identify the production cycle, field and activity for which the input was used.

### 9.4 Input consumption records

An actual consumption record should identify:

- Input item.
- Quantity.
- Measurement unit.
- Date of use.
- Production cycle.
- Field.
- Agricultural activity.
- Responsible person.
- Source or stock location.
- Supporting information, where necessary.

The system should distinguish stock issued from stock actually consumed.

Unused material returned to the warehouse must be recorded through the common inventory process.

### 9.5 Seeds and planting records

Seed records should support:

- Seed variety.
- Supplier.
- Batch or lot reference, where available.
- Quantity received.
- Quantity issued.
- Quantity planted.
- Planting date.
- Field.
- Planting method.
- Germination information, where available.

Seed batches should remain traceable when the information is available.

The system should support comparing seed varieties and planting methods across production cycles.

### 9.6 Fertiliser and chemical application

Where agricultural inputs require controlled application, the system should record:

- Product.
- Application date.
- Field and treated area.
- Quantity applied.
- Application rate.
- Method of application.
- Responsible person.
- Relevant batch information.
- Applicable safety instructions.
- Supporting records.

Chemical handling must respect the common safety architecture.

Where applicable, the system should support recording restricted access, required protective equipment, application instructions and re-entry restrictions.

The software must not invent application rates or substitute for qualified agricultural advice and product instructions.

### 9.7 Resource reconciliation

The system should eventually compare:

- Planned input requirements.
- Quantities purchased.
- Quantities received.
- Quantities issued.
- Quantities actually consumed.
- Quantities returned.
- Recorded losses or discrepancies.

Differences should be visible and explainable.

The system must not automatically classify unexplained differences as theft or misconduct.

---

## 10. Irrigation and Water Management

### 10.1 Purpose

Water management is an important part of rice production.

The productive layer should support the recording and management of water requirements, irrigation activities and water-related conditions.

### 10.2 Water sources

A water source record may identify:

- Source ID.
- Source type.
- Location.
- Water availability.
- Capacity, where known.
- Associated infrastructure.
- Responsible department or person.
- Relevant operating restrictions.
- Supporting documents and photographs.

Possible sources include rivers, streams, reservoirs, ponds, wells and other water supplies.

The system should distinguish a natural water source from infrastructure used to extract, store or distribute water.

### 10.3 Irrigation infrastructure

Irrigation infrastructure may include:

- Pumps.
- Water intakes.
- Reservoirs.
- Channels.
- Pipes.
- Gates.
- Distribution structures.
- Drainage channels.
- Field-level water controls.

These assets should reference shared facilities, machinery and maintenance records wherever appropriate.

### 10.4 Irrigation activities

An irrigation activity record may contain:

- Production cycle.
- Field or growing area.
- Water source.
- Date and time.
- Activity type.
- Responsible person.
- Equipment used.
- Duration.
- Water quantity, if measurable.
- Relevant observations.
- Completion status.

The system must support activities such as filling, maintaining, draining and adjusting field water levels.

### 10.5 Water measurements

Where appropriate equipment exists, the system should support recording:

- Water levels.
- Water flow.
- Pump operating hours.
- Water volumes.
- Irrigation duration.
- Rainfall.
- Water shortages.

It must be possible to record observations without pretending that an unmeasured quantity is an accurate measurement.

### 10.6 Water restrictions and interruptions

The system should record interruptions or restrictions affecting production.

Examples include:

- Pump failure.
- Insufficient source water.
- Blocked channels.
- Flooding.
- Damaged infrastructure.
- Power interruption.
- Competing water requirements.

These events may affect several fields or production cycles.

The system should allow one event to be linked to all relevant affected areas rather than creating unrelated duplicate incident records.

### 10.7 Future integration

Future phases may integrate water sensors, automated pump controls, flow meters or other monitoring equipment.

Such integrations must use controlled interfaces and retain the origin, timestamp and reliability of incoming measurements.

Manual operation must remain possible if connected equipment or communications fail.

---

## 11. Crop Monitoring and Field Inspections

### 11.1 Purpose

Production management requires more than recording completed activities.

The system must also support observations of crop condition and growing progress.

### 11.2 Crop monitoring records

A crop observation should identify:

- Production cycle.
- Field.
- Observation date and time.
- Growth stage, where known.
- Person making the observation.
- Crop condition.
- Water and ground conditions.
- Visible problems.
- Photographs.
- Recommendations or follow-up actions.

Observations should be quick to record, including through photographs and voice reports.

### 11.3 Inspection types

The system should support configurable inspection types.

Examples include:

- Planting establishment.
- Germination.
- Crop development.
- Water condition.
- Weed presence.
- Pest activity.
- Disease symptoms.
- Fertiliser response.
- Pre-harvest condition.

Different inspections may require different information.

### 11.4 Problems and corrective actions

Where an inspection identifies a problem, the system should support:

- Description of the issue.
- Affected field or area.
- Severity or priority.
- Supporting photographs.
- Responsible person.
- Recommended action.
- Assigned follow-up activity.
- Completion status.
- Verification of corrective work.

A crop problem may create or link to an operational task, instruction or incident.

The same underlying event should not need to be entered repeatedly into unrelated modules.

### 11.5 Historical crop condition

Observations must remain associated with their production cycle and field.

Management should eventually be able to compare crop development between seasons and identify recurring problems.

Historical photographs and observations must remain available even after the crop has been harvested.

---

**End of Part 4**

## 12. Harvesting and Production Output

### 12.1 Purpose

Harvesting is the stage at which agricultural production becomes measurable physical output.

The system must record harvested quantities and preserve their connection to the relevant production cycle, field and crop.

It must distinguish estimated output from actual measured output.

### 12.2 Harvest planning

Harvest planning should identify:

- Production cycle.
- Fields ready for harvesting.
- Expected harvest period.
- Estimated quantities.
- Required workforce.
- Machinery requirements.
- Transport requirements.
- Drying and storage capacity.
- Responsible manager.
- Operational constraints.

Harvest plans may be revised as crop conditions and actual readiness become clearer.

### 12.3 Harvest activity records

A harvesting record should include:

- Unique harvest record ID.
- Production cycle.
- Field or growing area.
- Harvest date.
- Harvesting method.
- Responsible personnel.
- Machinery used.
- Area harvested.
- Quantity harvested.
- Measurement unit.
- Moisture content, where measured.
- Quality observations.
- Supporting photographs or documents.
- Verification status.

The system must support multiple harvesting sessions for one field.

It must also support partial harvesting where the entire field is not ready at the same time.

### 12.4 Harvested quantity

Harvested quantity must be recorded using a clearly defined unit.

For example:

- Kilograms.
- Tonnes.
- Bags or containers, where the actual weight is also known or subsequently measured.

The system must distinguish measured weight from an estimated quantity based on container counts.

Measurements should retain their source and date.

### 12.5 Harvest losses

Where possible, the system should record losses occurring during harvesting.

Examples include:

- Grain left in the field.
- Grain damaged during harvesting.
- Spillage.
- Equipment-related losses.
- Weather-related losses.
- Other recorded losses.

Estimated losses must be distinguished from measured losses.

The system should not require artificial precision where reliable measurement is impractical.

---

## 13. Drying, Processing and Post-Harvest Handling

### 13.1 Purpose

Harvested rice may require several operations before it becomes suitable for storage, sale or further processing.

The system should support these operations as traceable production activities.

### 13.2 Post-harvest stages

Possible activities include:

- Transport from field.
- Temporary collection.
- Threshing.
- Drying.
- Cleaning.
- Sorting.
- Milling.
- Packaging.
- Quality inspection.
- Transfer to storage.

Not every operation will necessarily be performed by the company.

The architecture must support internal processing as well as outsourced services.

### 13.3 Processing records

A processing record should identify:

- Processing activity.
- Source harvest or production batch.
- Date.
- Location.
- Responsible person or service provider.
- Equipment used.
- Input quantity.
- Output quantity.
- Measurement units.
- Processing losses.
- Quality results.
- Supporting records.

The system should support traceability between harvested material and resulting processed products.

### 13.4 Production batches

Production batches should provide a means of tracking physical quantities through harvesting, processing and storage.

A batch record may include:

- Unique batch ID.
- Production cycle.
- Source field or harvest records.
- Crop variety, where known.
- Harvest date.
- Processing history.
- Quantity.
- Quality information.
- Current storage location.
- Current status.

Where several harvest batches are combined, the system must preserve the identities of the contributing batches.

Likewise, where one batch is divided into several smaller batches, the relationship must remain traceable.

### 13.5 Quality and moisture measurements

The system should support recording relevant quality measurements.

Examples include:

- Moisture content.
- Foreign material.
- Damaged grain.
- Contamination.
- Grain condition.
- Milling quality.
- Other relevant inspection results.

Measurements must include their units, date and source.

The system must not assume that every quality characteristic can be measured at every production stage.

### 13.6 Outsourced processing

Where processing is performed by an external provider, the system should record:

- Provider identity.
- Service performed.
- Quantity delivered.
- Quantity returned.
- Processing losses.
- Service charges.
- Delivery dates.
- Relevant documents.
- Reconciliation status.

Supplier and contractor identities must reference the shared company records.

Financial charges must eventually link to the appropriate financial records.

---

## 14. Agricultural Storage and Stock Integration

### 14.1 Purpose

Harvested and processed agricultural products must be traceable while stored, transferred or prepared for distribution.

### 14.2 Storage records

A storage location may include:

- Warehouse.
- Grain store.
- Silo.
- Drying facility.
- Temporary storage area.
- Other approved storage location.

Storage locations should reference the shared facilities and inventory structures wherever possible.

### 14.3 Stored production

A stored-product record should identify:

- Production batch.
- Product type.
- Quantity received.
- Measurement unit.
- Storage location.
- Date received.
- Condition on receipt.
- Moisture or quality measurements, where available.
- Responsible person.
- Current balance.
- Storage status.

### 14.4 Transfers

The system should record movement between storage locations.

Each transfer should identify:

- Source location.
- Destination location.
- Batch or batches.
- Quantity transferred.
- Date.
- Responsible persons.
- Transport method, where relevant.
- Receipt confirmation.
- Discrepancies or damage.

The transfer must not create additional production output.

It is a movement of existing physical stock.

### 14.5 Storage losses and adjustments

The system should support recording:

- Moisture-related weight changes.
- Spoilage.
- Pest damage.
- Contamination.
- Handling losses.
- Physical discrepancies.
- Other adjustments.

Every adjustment must have a reason, quantity, date and responsible person.

Significant adjustments should require appropriate authorisation.

The original quantities and adjustment history must remain available for audit and reconciliation.

### 14.6 Relationship with general inventory

Agricultural production stock must be distinguishable from ordinary operating consumables.

The architecture must support both without creating duplicate stock systems.

Production batches should retain their agricultural traceability while common inventory functions manage physical balances, locations, movements and authorised adjustments.

The precise boundary between production-batch tracking and general inventory stock management will be refined during implementation.

---

**End of Part 5**

## 15. Production Costs and Financial Integration

### 15.1 Purpose

The productive operations layer must generate reliable operational information that can eventually be used to understand the financial performance of production.

It must not attempt to replace the financial management and accounting architecture defined in DM-011.

Its responsibility is to identify production activities, resources consumed, quantities produced and the operational context behind associated costs.

### 15.2 Production cost categories

For rice farming, relevant production costs may include:

- Land preparation.
- Labour.
- Machinery operation.
- Fuel and lubricants.
- Seeds.
- Fertilisers.
- Agricultural chemicals.
- Irrigation.
- Water management.
- Maintenance and repairs.
- Harvesting.
- Drying and processing.
- Storage.
- Packaging.
- Transport.
- Outsourced services.
- Other production expenses.

These categories should be configurable.

The same financial category structure should not need to be recreated separately for every industry.

### 15.3 Cost attribution

Production-related costs should be linked to the most appropriate operational records.

Depending on available information, a cost may be attributed to:

- Company.
- Production enterprise.
- Production cycle.
- Landholding.
- Field.
- Production stage.
- Activity.
- Machinery.
- Production batch.

Not every cost can be attributed precisely to an individual field.

The system must allow costs to be allocated using documented and configurable methods where direct attribution is unavailable.

### 15.4 Labour costs

Labour costs must originate from the shared employee, attendance and payroll records.

The productive layer may associate labour with production activities and calculate the operational allocation of labour costs.

It must not independently calculate competing employee pay or statutory deductions.

### 15.5 Machinery costs

Machinery operating costs should reference the shared machinery and maintenance records.

Relevant information may include:

- Fuel consumption.
- Lubricants.
- Maintenance.
- Repairs.
- Parts.
- Operating hours.
- External services.

Machinery cost allocation should use reliable operating records where possible.

Depreciation and broader asset accounting remain responsibilities of the financial layer.

### 15.6 Agricultural input costs

Agricultural input costs should originate from the common purchasing and inventory records.

The productive layer should identify which production cycle, field or activity consumed the material.

The system must distinguish purchase cost, stock issue and actual consumption.

These are related but different events.

### 15.7 Shared and indirect costs

Some production costs cannot be attributed directly to one field or activity.

Examples include:

- General agricultural supervision.
- Shared irrigation infrastructure.
- General storage facilities.
- Shared transport.
- Administration.
- General equipment costs.

The system should support configurable allocation rules.

Possible methods include:

- Direct allocation.
- Area-based allocation.
- Usage-based allocation.
- Operating-hours allocation.
- Production-volume allocation.
- Percentage allocation.
- Equal allocation where justified.

The allocation method and calculation basis must remain visible and auditable.

### 15.8 Estimated versus actual costs

The system must clearly distinguish:

- Budgeted costs.
- Estimated costs.
- Approved commitments.
- Recorded expenditure.
- Allocated costs.
- Verified actual costs.

A purchase request is not an expense.

An inventory issue is not necessarily a new purchase.

An estimate must never be presented as verified actual expenditure.

### 15.9 Production cost indicators

Once reliable cost and production data are available, the system should support indicators such as:

- Cost per hectare.
- Cost per planted hectare.
- Cost per harvested hectare.
- Cost per tonne harvested.
- Cost per tonne processed.
- Labour cost per hectare.
- Machinery cost per hectare.
- Agricultural input cost per hectare.
- Total production cost per cycle.

The system should identify which costs are included in each calculation.

Different cost definitions must not be presented as directly comparable without explanation.

### 15.10 Existing financial application integration

The company already maintains a separate financial and administrative web application.

That application must be inspected before a technical integration design is approved.

The inspection should establish:

- Its existing functions and workflows.
- Its employee records and identity references.
- Its financial data structures.
- Its database technology.
- Its document and receipt handling.
- Its available interfaces and export capabilities.
- Its security and access controls.
- Its ownership of particular business records.

The productive layer must not assume that the existing application has an API or that direct database access is appropriate.

The long-term objective is to exchange relevant information without unnecessary duplicate data entry or competing employee identities.

The authority for each category of financial and employee information must be agreed after the existing application has been examined.

---

## 16. Production Performance and Management Reporting

### 16.1 Purpose

The productive layer must provide management with a reliable picture of production progress and performance.

Reports should be based on actual operational records, with clear distinctions between estimates, measurements and verified results.

### 16.2 Operational indicators

For rice farming, possible indicators include:

**Land and preparation**
- Total available agricultural area.
- Area prepared.
- Area remaining to prepare.
- Preparation progress.

**Planting**
- Area planted.
- Planting dates.
- Seed quantities.
- Planting progress.
- Fields awaiting planting.

**Crop management**
- Activities completed.
- Inspections performed.
- Outstanding corrective actions.
- Water-related problems.
- Pest and disease observations.

**Harvesting**
- Area harvested.
- Area remaining.
- Quantity harvested.
- Harvesting progress.
- Average yield.

**Post-harvest**
- Quantity dried.
- Quantity processed.
- Quantity stored.
- Processing losses.
- Storage losses.
- Saleable production.

**Resource utilisation**
- Labour hours.
- Machinery hours.
- Fuel consumption.
- Agricultural input consumption.
- Irrigation activity.

### 16.3 Yield calculations

The system should support yield calculations using clearly defined measurements.

Examples include:

\[
\text{Yield per hectare} =
\frac{\text{Measured production quantity}}{\text{Relevant harvested area}}
\]

The system must identify whether the quantity refers to:

- Paddy rice harvested.
- Dried paddy rice.
- Milled rice.
- Saleable finished product.

These quantities are not interchangeable.

Moisture content and processing losses may significantly affect the final result.

### 16.4 Comparison and historical analysis

Management should be able to compare:

- Fields within the same production cycle.
- Different production cycles.
- Different growing seasons.
- Different rice varieties.
- Different cultivation methods.
- Labour and machinery productivity.
- Production costs and yields.

Comparisons must account for differences in measurement methods and available data.

### 16.5 Management dashboards

The productive dashboard should present the most important operational information without overwhelming users.

Possible elements include:

- Current production cycles.
- Overall production progress.
- Field status.
- Planting and harvesting progress.
- Outstanding activities.
- Machinery availability.
- Resource shortages.
- Crop problems.
- Production targets versus actual results.
- Significant delays and decisions required.

The interface should follow the common visual design and dashboard principles established elsewhere in the project.

Critical operational problems must remain visible.

### 16.6 Reports and traceability

Production reports should allow authorised users to move from summary information to the underlying records.

For example, a yield report should allow management to inspect:

- Production cycle.
- Fields included.
- Harvest records.
- Actual quantities.
- Measurement dates.
- Verification records.
- Processing and storage adjustments.

Reports must respect the common permissions and audit architecture.

---

## 17. Industry-Neutral Productive Operations Architecture

### 17.1 General principle

Rice farming is the initial practical application, not a limitation on the platform.

The productive layer must be designed as a reusable architecture capable of supporting other production-based industries.

The common operational foundation must remain independent of any one industry.

### 17.2 Shared productive concepts

The following concepts should be reusable:

- Production enterprise.
- Production plan.
- Production cycle.
- Production area.
- Production stage.
- Activity.
- Resource requirement.
- Resource consumption.
- Workforce assignment.
- Machinery assignment.
- Inspection.
- Production measurement.
- Output.
- Batch.
- Storage.
- Loss.
- Production cost.
- Performance indicator.

Different industries may use different names and additional specialised attributes.

The underlying identity, relationships, permissions and audit principles should remain consistent.

### 17.3 Industry-specific extensions

Each productive application may introduce specialised structures.

For example, rice farming requires fields, crop cycles, planting and irrigation records.

Another industry may require entirely different production units, stages and output measurements.

These specialised records must extend the common productive architecture rather than force industry-specific fields into every common record.

### 17.4 Configuration and extensibility

The system should support configurable:

- Activity types.
- Production stages.
- Measurement units.
- Resource categories.
- Inspection types.
- Production methods.
- Status values.
- Performance indicators.
- Reporting templates.

Configuration must be controlled and auditable.

Changes to definitions must not silently alter historical production records or their original measurement meaning.

### 17.5 Future productive applications

The architecture should eventually be capable of supporting other industries and productive activities.

Potential applications may include:

- Agricultural production.
- Food processing.
- Manufacturing.
- Construction-material production.
- Timber processing.
- Other resource-based operations.

These are examples of possible future applications, not commitments to implement them all.

Each future application must be assessed against the common foundation before introducing specialised functionality.

---

**End of Part 6**

## 18. Permissions, Responsibilities and Audit

### 18.1 Shared security architecture

The productive layer must use the common security and access-control architecture defined in SEC-001.

It must not introduce a separate user-account or permission system.

Access must be based on the user's role, assigned responsibilities and authorised operational scope.

### 18.2 Management authority

General Managers retain company-wide management authority.

They must be able to:

- View production operations across the company.
- Review production plans.
- Approve significant production changes.
- Set priorities.
- Allocate major resources.
- Review production performance.
- Access historical records.
- Authorise exceptional adjustments.
- Review audit history.

Customised dashboards must not restrict their underlying access rights.

### 18.3 Operational responsibilities

Production personnel should receive access appropriate to their responsibilities.

Depending on the operation, this may include:

- Viewing assigned fields and production plans.
- Recording daily activities.
- Reporting crop conditions.
- Recording resource consumption.
- Reporting machinery use.
- Submitting production measurements.
- Reporting delays and problems.
- Completing assigned inspections.

A person must not automatically receive financial, personnel or company-wide management access merely because they participate in production.

### 18.4 Technical and specialist responsibilities

Specialists may require access to particular technical records.

Examples include agricultural advisers, irrigation technicians, soil specialists and external service providers.

Their access should be limited to the information necessary for their work.

External access must be explicitly authorised, time-limited where appropriate and auditable.

### 18.5 Audit history

Significant productive records must preserve:

- Original information.
- Subsequent changes.
- Person responsible.
- Date and time.
- Reason for significant changes.
- Approval or verification history.
- Synchronisation history where relevant.

Corrections must not silently erase the original record.

Historical production results must remain traceable even when plans, field boundaries or production definitions change.

---

## 19. Offline Operation and Synchronisation

### 19.1 Offline-first requirement

The productive layer must function in remote agricultural environments where internet connectivity may be unreliable or unavailable.

Routine fieldwork must not depend on a continuous connection to the central server.

### 19.2 Local recording

Authorised devices should support offline recording of:

- Production activities.
- Field observations.
- Photographs.
- Voice reports.
- Machinery use.
- Resource consumption.
- Inspections.
- Harvest measurements.
- Other authorised production records.

Records must be stored safely on the device until synchronisation is possible.

### 19.3 Synchronisation

The productive layer must use the shared synchronisation architecture defined in SYNC-001.

Synchronisation must preserve:

- Record identity.
- Original creation time.
- Device and user identity.
- Changes and corrections.
- Supporting media.
- Relationships between records.

Repeated synchronisation must not create duplicate production activities or quantities.

### 19.4 Conflicts

Conflicting changes must be handled according to the common conflict-resolution rules.

The system must not silently overwrite important production measurements or approved plans.

Where human review is necessary, the conflict must be presented clearly to an authorised person.

### 19.5 Photographs and media

Field photographs and recordings may be large and network conditions may be poor.

The system should support:

- Local retention until upload.
- Resumable transfers.
- Original media preservation.
- Upload status.
- Appropriate prioritisation.
- Clear identification of pending uploads.

A production record must not appear to have complete supporting evidence when its photographs or recordings have not yet synchronised.

---

## 20. Data Integrity and Measurement Standards

### 20.1 Measurement units

The system must maintain consistent and explicit measurement units.

Possible units include:

- Square metres.
- Hectares.
- Litres.
- Millilitres.
- Kilograms.
- Tonnes.
- Hours.
- Minutes.
- Bags or containers.

Conversions must be controlled and traceable.

A measurement must never lose its original unit or be interpreted using an assumed conversion.

### 20.2 Precision and accuracy

The system must distinguish between:

- Measured values.
- Calculated values.
- Estimates.
- Manually reported observations.
- Imported measurements.

It should record the source and relevant measurement conditions.

Unnecessary decimal precision must not imply accuracy that the underlying measurement does not support.

### 20.3 Date and time

Production records should preserve the actual event date and time where available.

The system must distinguish:

- When work occurred.
- When the information was entered.
- When it was synchronised.
- When it was reviewed or approved.

This is particularly important for offline field reporting.

### 20.4 Data correction

Incorrect production measurements must be corrected through an auditable process.

The system should preserve:

- Original value.
- Corrected value.
- Reason.
- Person making the correction.
- Date and time.
- Approval where required.

Historical reports should be able to distinguish original reported results from subsequently corrected results.

### 20.5 Retention

Production records should be retained as part of the company's operational history.

Completed production cycles should be archived rather than deleted.

Retention policies for supporting documents and media must follow the wider company records and backup policies.

---

## 21. Implementation Sequence

The productive layer should be implemented progressively.

The following sequence is a working recommendation.

### Phase 1 — Productive foundation

Establish:

- Production enterprises.
- Production cycles.
- Production areas and fields.
- Production plans.
- Configurable production-specific activities and crop stages, linked to operational work stages and tasks in DM-020 where applicable.
- Basic production status management.

### Phase 2 — Field operations

Introduce:

- Daily production activity and field-observation records.
- Links to approved workforce allocations under DM-019.
- Links to authoritative machinery assignments under DM-004.
- Operational task and schedule links under DM-020.
- Activity completion and verification.
- Photographic and voice reporting.

### Phase 3 — Agricultural resources

Introduce:

- Seed records.
- Agricultural inputs.
- Inventory integration.
- Resource consumption.
- Irrigation and water management.
- Crop monitoring and inspections.

### Phase 4 — Harvesting and post-harvest operations

Introduce:

- Harvest planning.
- Harvest records.
- Yield measurement.
- Processing records.
- Production batches.
- Storage and transfers.
- Losses and reconciliation.

### Phase 5 — Production reporting

Introduce:

- Production dashboards.
- Planned versus actual comparisons.
- Yield calculations.
- Historical comparisons.
- Resource utilisation reporting.
- Management reports.

### Phase 6 — Financial integration

After operational and production data structures have been validated:

- Connect production costs to financial records.
- Integrate labour and machinery cost allocation.
- Integrate agricultural input expenditure.
- Establish production cost calculations.
- Review the existing financial application.
- Define and implement appropriate data exchange.

Full accounting remains governed by DM-011 and its implementation priorities.

---

## 22. Acceptance Criteria

The productive operations architecture will be considered sufficiently defined when:

1. Production records can reference the common company, employee, machinery, inventory and project records.
2. Production cycles can be maintained independently of individual fields.
3. Landholdings and growing areas have persistent identities.
4. Field subdivisions and changes preserve historical relationships.
5. Production plans support revisions and approval history.
6. Agricultural activities can be recorded against specific fields and production cycles.
7. Actual work can be distinguished from planned work.
8. Labour and machinery assignments use the shared operational records.
9. Resource consumption can be traced to production activities.
10. Irrigation and water-related activities can be recorded.
11. Crop observations and inspections retain their historical context.
12. Harvest quantities can be traced to fields and production cycles.
13. Processing and storage operations preserve batch traceability.
14. Production quantities and losses can be measured and reconciled.
15. Production cost information can eventually connect to DM-011.
16. Reports distinguish estimates, measured results and verified results.
17. Offline fieldwork can be recorded and synchronised safely.
18. Permissions and audit history follow the common security architecture.
19. Rice farming can be implemented without making the common foundation dependent on agricultural terminology.
20. Future productive applications can extend the architecture without requiring a redesign of the common foundation.

---

## 23. Open Decisions and Future Refinement

The following matters require further investigation or operational decisions before detailed implementation:

- Actual agricultural land and ownership arrangements.
- Field mapping and surveying requirements.
- Rice cultivation methods and local agricultural practices.
- Production planning and approval responsibilities.
- Seed varieties and supplier information.
- Fertiliser and chemical management requirements.
- Irrigation infrastructure and water measurement.
- Crop inspection procedures.
- Harvest measurement and weighing arrangements.
- Moisture and quality measurement equipment.
- Drying and processing arrangements.
- Production batch and storage implementation details.
- Agricultural reporting requirements.
- Financial allocation methods.
- Integration with the existing financial application.
- Future industry-specific productive modules.

These are implementation and refinement matters. They do not prevent the common architectural direction from being established.

---

## 24. Document Status

**Document ID:** DM-012  
**Title:** Productive Operations and Production Management Data Model  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Scope:** Productive operations architecture, initially illustrated through rice farming  
**Related documents:** DM-001 to DM-011, ARC-001, SEC-001, SYNC-001 and INT-001

This document establishes the initial architecture for the productive operations layer.

It does not constitute a final agricultural operating procedure, detailed technical database schema or approved production-management implementation.

Further refinement will follow examination of actual production requirements, operational workflows and integration dependencies.

The architecture must preserve the separation between the common operational foundation, industry-specific productive applications and financial management.

**End of Document DM-012.**
