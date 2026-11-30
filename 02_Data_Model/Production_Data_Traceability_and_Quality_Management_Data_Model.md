# DM-013 — Production Data, Traceability and Quality Management Data Model

**Document ID:** DM-013  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Document category:** Data Model  
**Parent project:** Camp Operations Manager

---

## 1. Purpose and Scope

### 1.1 Purpose

This document defines the data architecture for production traceability, production history, quality management and measurement integrity.

It complements DM-012, which establishes the productive operations architecture.

DM-012 defines how production is planned, organised and recorded.

DM-013 establishes how production information is identified, connected, verified, measured and retained throughout its lifecycle.

### 1.2 Main objectives

The system must be capable of answering:

- Where did a particular production output originate?
- Which production cycle and fields contributed to it?
- Which inputs and materials were used?
- Which activities were performed?
- Which employees and machinery were involved?
- What inspections and measurements were recorded?
- Were any quality problems identified?
- Was the output processed, combined, divided or transferred?
- Where is the resulting product now?
- Can its history be reconstructed reliably?

### 1.3 Scope

This document covers:

- Production identity and reference structures.
- Production batch identification.
- Input and output traceability.
- Batch relationships and genealogy.
- Production measurements.
- Quality specifications.
- Inspections and test results.
- Non-conformities and corrective actions.
- Product history.
- Traceability and reconciliation.
- Audit and historical integrity.
- Reporting and implementation requirements.

### 1.4 Relationship with other documents

This document builds upon:

- DM-001 — Core Data Model.
- DM-002 — Employee and Employment Data Model.
- DM-004 — Machinery, Equipment and Maintenance Data Model.
- DM-005 — Inventory, Warehouse and Stock Management Data Model.
- DM-006 — Purchasing, Suppliers and Deliveries Data Model.
- DM-008 — Health, Safety and Incident Management Data Model.
- DM-010 — Communications, Instructions and Reporting Data Model.
- DM-011 — Financial Management and Accounting Data Model.
- DM-012 — Productive Operations and Production Management Data Model.

Production records must reference these shared structures rather than introduce duplicate identities.

---

## 2. Fundamental Traceability Principles

### 2.1 Complete production history

Every significant production output should have a traceable history.

The system should connect:

1. Originating production area.
2. Production cycle.
3. Materials and inputs.
4. Activities performed.
5. Personnel involved.
6. Machinery and equipment used.
7. Measurements and inspections.
8. Harvest or production output.
9. Processing operations.
10. Storage and subsequent movements.

The required level of detail will depend on the product and operational risk.

### 2.2 Traceability must work in both directions

The system must support two complementary searches.

**Forward traceability**

Starting from an input, material or production batch, identify all resulting production records and outputs that used it.

Example: Starting from a particular seed batch, identify the fields and production cycles in which it was planted.

**Backward traceability**

Starting from a finished product or stored batch, identify its originating materials, production activities and relevant history.

Example: Starting from a stored rice batch, identify its harvest records, source fields, production cycle and processing history.

Both directions must use the same underlying relationships.

### 2.3 Traceability must not depend on memory

Important production history must be recorded in the system rather than relying on an employee remembering which materials, fields or activities were involved.

Where information is unavailable, the system should explicitly identify the missing information.

It must not invent or infer an exact origin merely because two records appear related.

### 2.4 Identity must remain stable

Production batches, inputs, inspection records and output records must have permanent unique identifiers.

Names, descriptions, storage locations and other attributes may change.

Their underlying identities must remain stable.

### 2.5 Historical records must be preserved

Production traceability must remain available after:

- A production cycle is completed.
- A field is subdivided or reconfigured.
- An employee leaves the company.
- Machinery is replaced or sold.
- A supplier relationship ends.
- A product is transferred or sold.
- A production batch is divided or combined.

Historical relationships must not disappear when current operational information changes.

---

## 3. Production Identity and Reference Structures

### 3.1 Production record identifiers

The system should use unique identifiers for:

- Production enterprises.
- Production cycles.
- Landholdings.
- Fields and growing areas.
- Production plans.
- Activities.
- Input batches.
- Harvest records.
- Processing records.
- Production batches.
- Inspections.
- Quality results.
- Non-conformities.
- Corrective actions.

Identifiers must not depend solely on descriptive names or manually entered field numbers.

### 3.2 Human-readable references

Although internal identifiers should remain stable, users should also see understandable references.

Examples may include:

- Production cycle: RICE-2027-01.
- Field: FIELD-014.
- Harvest record: HARV-2027-0038.
- Production batch: BATCH-2027-0021.

These examples illustrate possible formats only.

The final numbering conventions should be centrally configurable.

### 3.3 Relationship between records

Each production record should reference its relevant parent records.

For example:

A harvest record belongs to a production cycle and identifies the field from which the crop was harvested.

A processing record identifies its input batch or batches and the resulting output batch or batches.

An inspection references the product, batch, field or activity being inspected.

The system must avoid unnecessary duplication of information already held in the referenced record.

### 3.4 Reference integrity

The system must prevent invalid relationships.

Examples include:

- A harvest record referring to a nonexistent field.
- A production batch referring to an invalid production cycle.
- An inspection referring to an unrelated batch.
- A processing output being attributed to an unrelated input.
- A storage transfer moving a quantity that does not exist.

Where historical relationships legitimately change, the system must preserve the original history and record the authorised correction.

---

## 4. Production Batch Identification

### 4.1 Purpose

A production batch represents an identifiable quantity of material or product that shares a defined production history.

Batch identification is central to traceability.

The system must support batch records from initial production through processing, storage, transfer and final disposition.

### 4.2 Batch creation

A batch may be created when:

- Agricultural inputs are received.
- Harvested material is collected.
- Processing produces a new output.
- Existing material is divided into separate identifiable quantities.
- Several compatible quantities are combined under controlled conditions.

The event that creates a batch must be recorded.

### 4.3 Batch information

A production batch should include:

- Unique batch ID.
- Product or material identity.
- Production cycle, where applicable.
- Source field or fields.
- Source harvest records.
- Creation date and time.
- Creation event.
- Quantity and measurement unit.
- Relevant variety or product characteristics.
- Quality status.
- Current location.
- Current operational status.
- Responsible person.
- Supporting documentation.

Not every field will apply to every type of batch.

### 4.4 Batch status

Suggested batch statuses include:

- Created.
- Awaiting inspection.
- Accepted.
- Restricted.
- Under processing.
- In storage.
- Partially allocated.
- Fully allocated.
- Dispatched.
- Consumed.
- Closed.
- Rejected.

Status changes must follow appropriate permissions and preserve their history.

A batch marked as restricted must not be treated as freely available stock.

### 4.5 Batch quantity

The system must maintain the current quantity of a batch through recorded production events and stock movements.

It must distinguish:

- Original quantity.
- Quantity processed.
- Quantity transferred.
- Quantity consumed.
- Quantity lost.
- Quantity remaining.

The system must not allow the same physical quantity to be counted twice.

---

**End of Part 1**

## 5. Batch Genealogy and Transformation History

### 5.1 Purpose

Batch genealogy records the relationships between materials entering a production process and the resulting outputs.

The system must preserve these relationships throughout processing, splitting, combining and other transformations.

### 5.2 Input and output relationships

Every significant transformation should identify:

- Input batch or batches.
- Input quantities.
- Processing activity.
- Output batch or batches.
- Output quantities.
- Recorded losses or differences.
- Date and time.
- Responsible person.
- Processing location.
- Supporting measurements and inspections.

This relationship must allow the complete production history to be reconstructed.

### 5.3 Batch splitting

One batch may be divided into several smaller batches.

For example, a harvested quantity may be separated into different storage or processing groups.

The system should record:

- Original batch.
- Resulting batches.
- Quantity assigned to each.
- Measurement units.
- Reason for division.
- Date.
- Responsible person.
- Relevant quality or storage differences.

The original batch must remain in the historical record.

Its quantity must be reconciled against the resulting batches and any recorded losses.

### 5.4 Batch combination

Several batches may be combined into one resulting batch.

For example, compatible quantities harvested from different fields may be collected or processed together.

The system must retain all contributing batch identities.

A resulting batch must not lose its connection to the original fields, harvest records and production cycles.

Before combination, the system should support checks for:

- Product compatibility.
- Quality status.
- Relevant variety differences.
- Moisture differences.
- Restrictions or unresolved problems.
- Quantity reconciliation.

Combining batches must not automatically erase meaningful differences between their original sources.

### 5.5 Processing transformations

Processing may change the physical characteristics, quantity or product identity of material.

For rice production, examples include:

- Threshing.
- Drying.
- Cleaning.
- Sorting.
- Milling.
- Packaging.

Each transformation should create an identifiable processing event.

Where a new product or materially different output is created, the resulting batch should receive its own identity.

### 5.6 Transformation quantities

For each processing event, the system should record:

- Total input quantity.
- Output quantities by resulting product.
- By-products, where relevant.
- Waste.
- Processing losses.
- Unexplained differences.
- Measurement units.

The system should support reconciliation of input and output quantities.

A difference must not automatically be classified as a loss without investigation.

### 5.7 By-products

Some processes produce secondary materials or by-products.

The system should allow these to be recorded where they have operational or commercial value.

Each by-product may have its own product identity and batch reference.

The relationship with the original processing event must remain traceable.

### 5.8 Rework and repeated processing

Material may sometimes require additional processing.

The system must allow an existing batch to enter another processing operation without losing its previous history.

It should record:

- Original batch.
- Reason for reprocessing.
- Processing activity.
- Additional inputs.
- Resulting output.
- Quantity changes.
- Inspection results.
- Authorisation where required.

### 5.9 Genealogy visualisation

The system should eventually provide a graphical view of batch relationships.

For example:

<escape>```text
Field A Harvest ──┐
                  ├── Combined Batch ── Drying ── Stored Batch
Field B Harvest ──┘

Stored Batch ──┬── Processing Batch 1
               └── Processing Batch 2


Users should be able to navigate from an output batch back to its origins and forward to its resulting products.

The display should remain understandable even when production involves many batches and transformations.

---

## 6. Production Measurements and Data Reliability

### 6.1 Purpose

Production decisions and performance calculations depend on measurements.

The system must record not only a measured value but also enough information to understand where it came from and how reliable it is.

### 6.2 Measurement records

A measurement record should contain:

- Unique measurement ID.
- Measured subject or production record.
- Measurement type.
- Value.
- Measurement unit.
- Date and time.
- Person or device recording it.
- Measurement method.
- Instrument or equipment used, where applicable.
- Original source.
- Accuracy or uncertainty information, where available.
- Verification status.
- Supporting evidence.

### 6.3 Measurement categories

The system should support different measurement types.

Examples include:

- Area.
- Weight.
- Volume.
- Length.
- Duration.
- Temperature.
- Moisture content.
- Water level.
- Flow rate.
- Operating hours.
- Production quantity.
- Quality characteristics.

Measurement types and units must be configurable.

### 6.4 Measurement methods

The system must distinguish how a value was obtained.

Possible methods include:

- Weighed using a scale.
- Measured using an instrument.
- Calculated from other measurements.
- Estimated by an authorised person.
- Counted manually.
- Received from an external system.
- Recorded through a sensor.

The method must remain associated with the result.

### 6.5 Measured, calculated and estimated values

These categories must remain distinct.

**Measured:** Directly obtained from an instrument, physical measurement or reliable counting process.

**Calculated:** Derived from other recorded values using a defined calculation.

**Estimated:** Based on observation, experience or approximation rather than direct measurement.

A calculated result must retain its source measurements and calculation method where practical.

An estimate must never silently become a verified measurement.

### 6.6 Instrument identification and calibration

Where measurements depend on instruments, the system should support recording relevant equipment identity.

Examples include:

- Weighing scales.
- Moisture meters.
- Thermometers.
- Flow meters.
- Area-measuring equipment.
- Fuel meters.

Where calibration or verification is required, records may include:

- Instrument ID.
- Calibration date.
- Calibration provider.
- Calibration result.
- Validity period.
- Next verification date.
- Restrictions or known limitations.

The system should flag measurements taken using instruments whose calibration status is expired, unknown or restricted, where this affects reliability.

### 6.7 Measurement corrections

Incorrect measurements must be corrected through an auditable process.

The system should preserve:

- Original value.
- Corrected value.
- Original unit.
- Corrected unit, if changed.
- Reason for correction.
- Person making the correction.
- Date and time.
- Approval, where required.

The original measurement must remain recoverable.

### 6.8 Measurement uncertainty

Not every measurement has the same level of accuracy.

Where relevant, the system should support recording uncertainty, tolerance or an estimated accuracy range.

For example, a surveyed field area may be more reliable than an area estimated visually.

Reports must not imply greater precision than the underlying information supports.

### 6.9 Measurement reconciliation

The system should identify significant differences between related measurements.

Examples include:

- Harvest quantity versus quantity received into storage.
- Processing input versus resulting output.
- Quantity transferred versus quantity acknowledged.
- Opening stock versus closing stock.
- Recorded production versus verified physical quantity.

Differences should be investigated and resolved through documented adjustments.

---

**End of Part 2**

## 7. Quality Specifications and Product Standards

### 7.1 Purpose

The system must support the definition, application and verification of quality requirements for production inputs, processes and outputs.

Quality requirements may vary according to:
- Product type.
- Production process.
- Customer or intended use.
- Applicable regulations or industry standards.
- Contractual requirements.
- Internal company standards.
- Destination, storage or processing requirements.

Quality specifications must be configurable rather than permanently embedded in application code.

### 7.2 Specification Records

A quality specification should contain, where applicable:
- Specification identifier and name.
- Product or material category.
- Applicable production process.
- Required characteristics and measurements.
- Acceptable minimum and maximum values.
- Measurement units.
- Inspection or testing method.
- Sampling requirements.
- Acceptance and rejection criteria.
- Effective date.
- Expiry or review date, where applicable.
- Responsible authority.
- Revision history and approval status.

Not every characteristic will require a numerical measurement. Some requirements may be visual, descriptive or based on an approved checklist.

### 7.3 Version Control

Specifications must be version-controlled.

When a specification changes:
- The previous version must remain available.
- The new version must have an effective date.
- The reason for the change must be recorded.
- The person approving the change must be identified.
- Existing production records must retain the specification version applicable when the relevant inspection or production activity occurred.

A new specification must not silently alter the historical acceptance criteria of completed production.

### 7.4 Specification Applicability

The system must identify which specification applies to a particular product, batch, production activity or inspection.

Where a specification does not apply, the system must not automatically assume that the product has passed.

Missing specifications, incomplete requirements and unresolved quality criteria should be clearly identified.

## 8. Inspections, Sampling and Test Results

### 8.1 Inspection Records

The system must support inspections at appropriate stages of production, including:
- Incoming materials and production inputs.
- Work in progress.
- Intermediate processing stages.
- Completed production.
- Storage and handling.
- Dispatch or delivery, where applicable.

An inspection record should include:
- Inspection identifier.
- Related project, production activity or batch.
- Inspection date and time.
- Inspection location.
- Inspector or responsible person.
- Applicable specification and version.
- Characteristics inspected.
- Measurements and observations.
- Inspection method.
- Supporting photographs or documents.
- Result and disposition.
- Any required follow-up action.

### 8.2 Sampling

Where quality cannot reasonably be assessed by inspecting every item or unit, the system should support sampling.

Sampling records should identify:
- The production batch or population being sampled.
- The number of units or quantity represented.
- The number of samples selected.
- The selection method, where relevant.
- Sample identification.
- Inspection or testing results.
- The applicable acceptance criteria.

The system must distinguish sample results from verified characteristics of every individual item.

A sample result must not be presented as proof that every unit was individually inspected.

### 8.3 Test Results

Test results may be entered manually or imported from supported measuring equipment or laboratory systems in the future.

Each result should retain:
- The measured characteristic.
- The recorded value.
- Unit of measurement.
- Test method.
- Date and time.
- Person or instrument responsible.
- Applicable specification.
- Result interpretation.
- Supporting evidence.

Where a test is repeated, the original result must remain available. Repeated tests must not overwrite earlier results.

### 8.4 Inspection Outcomes

Inspection outcomes should distinguish between:
- Accepted.
- Accepted with conditions.
- Rejected.
- Pending further inspection.
- Inconclusive.
- Not applicable.

The system should allow an authorised person to determine the appropriate disposition.

An inspection result alone must not automatically release rejected or quarantined production for use or dispatch.

## 9. Non-Conformities and Corrective Actions

### 9.1 Purpose

A non-conformity occurs when a product, material, process or production activity does not meet an applicable requirement.

The system must record non-conformities and support their investigation, resolution and verification.

Examples include:
- Production outside an approved specification.
- Incorrect or damaged inputs.
- Processing errors.
- Failed inspections or tests.
- Incorrect quantities or measurements.
- Contamination or damage.
- Incomplete production records.
- Unauthorised changes to an approved process.

### 9.2 Non-Conformity Records

A non-conformity record should contain:
- Unique reference.
- Date and time identified.
- Person reporting the issue.
- Related project, production activity, batch or product.
- Description of the problem.
- Applicable requirement or specification.
- Photographs, test results or other evidence.
- Quantity or production volume affected, where known.
- Immediate containment action.
- Responsible person.
- Investigation status.
- Proposed resolution.
- Final disposition.
- Closure and verification details.

The system must allow an issue to be recorded even when its full cause or extent is not yet known.

Unknown information should remain identified as unknown rather than being filled with assumptions.

### 9.3 Containment and Disposition

Where necessary, affected materials or products may need to be:
- Placed on hold.
- Quarantined.
- Re-inspected.
- Reworked.
- Reprocessed.
- Accepted under an authorised concession.
- Downgraded to another permitted use.
- Rejected or disposed of.

The system must record who authorised the disposition and why.

A product on hold must remain identifiable in stock, production and dispatch records. Its status must not be lost when it moves between locations or production stages.

### 9.4 Corrective and Preventive Actions

The system should support corrective action records linked to the original non-conformity.

These may include:
- Investigation of the immediate cause.
- Identification of contributing factors.
- Corrective action required.
- Responsible person.
- Target completion date.
- Evidence of completion.
- Verification of effectiveness.
- Further action if the problem recurs.

The system should distinguish between correcting the affected product and addressing the underlying cause.

Repeated problems should be identifiable through reporting and historical analysis.

### 9.5 Closure and Audit

A non-conformity must not be treated as resolved merely because an action has been entered.

Closure should require an appropriate record of:
- Action taken.
- Final disposition of affected production.
- Supporting evidence.
- Verification where required.
- Person authorising closure.
- Closure date.

The original report and investigation history must remain available.

## 10. Product History and Status Management

### 10.1 Product History

The system must maintain a traceable history of production outputs.

Depending on the industry and production process, this may include:
- Original production batch.
- Production date and location.
- Source inputs and their batches.
- Production activities and processing stages.
- Responsible personnel.
- Machinery and equipment used.
- Quantities produced.
- Measurements and quality results.
- Inspections and approvals.
- Rework and transformations.
- Storage movements.
- Dispatch and delivery records.
- Non-conformities and corrective actions.

The history should be assembled from linked operational records rather than requiring the same information to be entered repeatedly.

### 10.2 Product and Batch Status

The system should support configurable production and product statuses.

Possible statuses include:
- Planned.
- In production.
- Completed.
- Awaiting inspection.
- Accepted.
- Accepted with conditions.
- On hold.
- Quarantined.
- Rejected.
- Released.
- Stored.
- Dispatched.
- Delivered.
- Closed.

Not every status applies to every industry or product type.

Status transitions must follow defined permissions and business rules.

For example, a batch awaiting mandatory inspection must not be automatically treated as accepted or released.

### 10.3 Status History

Every significant status change must record:
- Previous status.
- New status.
- Date and time.
- Person or process responsible.
- Reason or supporting explanation.
- Related approval or inspection, where applicable.

Historical status changes must remain visible.

A correction to a status must not erase the original event.

### 10.4 Release and Dispatch Control

Where production requires formal quality approval before use, sale or dispatch, the system should support a controlled release process.

Release records should identify:
- Batch or product released.
- Applicable quality requirements.
- Relevant inspection and test results.
- Outstanding conditions or exceptions.
- Authorised releasing person.
- Release date and time.

A release decision must be distinguishable from production completion.

Completion of production does not necessarily mean that the product is ready for dispatch.

## 11. Traceability and Reconciliation

### 11.1 Forward and Backward Traceability

The system must support both directions of traceability.

**Backward traceability** identifies the origins of a product or production batch, including relevant:
- Input materials.
- Source batches.
- Suppliers or originating locations.
- Production activities.
- Equipment and personnel.
- Processing and inspection records.

**Forward traceability** identifies where a production batch or input material was subsequently used, transformed, stored, transferred or delivered.

Users should be able to navigate from an output batch back to its origins and forward to its resulting products.

### 11.2 Traceability Queries

Authorised users should be able to search by:
- Batch identifier.
- Product identifier.
- Input or material identifier.
- Production date or period.
- Project or production location.
- Supplier or source.
- Customer or destination, where applicable.
- Inspection or non-conformity reference.

Search results should provide access to the relevant production genealogy and supporting records.

### 11.3 Quantity Reconciliation

Where quantities are recorded at different production stages, the system should support reconciliation.

Depending on the process, this may include:
- Opening quantities.
- Input quantities.
- Processing quantities.
- Output quantities.
- Waste and losses.
- By-products.
- Rejected quantities.
- Transfers and stock movements.
- Closing quantities.

The system should identify unexplained differences and display the relevant source records.

A difference must not automatically be classified as theft, negligence or operator error.

Measurement differences, rounding, moisture changes, processing losses and recording errors may all require consideration depending on the industry.

### 11.4 Traceability Completeness

The system should identify incomplete traceability relationships.

Examples include:
- Production output without identified source inputs where inputs are required.
- Input consumption not linked to a production activity.
- A batch split without corresponding output records.
- A transformation without recorded quantities.
- Missing inspection or release records.
- Dispatch of a batch still under hold.

Completeness requirements must be configurable according to the production process.

The system should distinguish a genuinely missing relationship from a relationship that is not applicable.

### 11.5 Traceability Reports

The system should generate reports showing:
- Batch origins and destinations.
- Production genealogy.
- Input consumption and resulting outputs.
- Quantity reconciliation.
- Quality and inspection history.
- Outstanding non-conformities.
- Product status and release history.
- Traceability gaps.

Reports should allow authorised users to open the underlying records and supporting evidence.

## 12. Production Data Corrections and Historical Integrity

### 12.1 General Principle

Production records must provide a reliable historical account of what actually happened.

The system must support corrections without silently erasing or rewriting historical information.

This applies to:
- Production quantities.
- Measurements.
- Batch relationships.
- Input consumption.
- Inspection and test results.
- Quality decisions.
- Product status.
- Production dates and times.
- Personnel and equipment assignments.
- Storage and dispatch records.

### 12.2 Correcting Records

An authorised user may correct an inaccurate or incomplete record.

A correction should retain:
- Original recorded value.
- Corrected value.
- Person making the correction.
- Date and time of correction.
- Reason for correction.
- Supporting explanation or evidence, where appropriate.

The system should distinguish between correcting a data-entry mistake and recording a genuine change in production circumstances.

### 12.3 Approval and Restrictions

The level of approval required should depend on the significance of the record.

Routine corrections may be permitted to authorised operational personnel.

Corrections affecting approved production quantities, quality acceptance, batch genealogy, released products or financial calculations may require management approval.

The system must support configurable approval requirements.

No user should be able to silently alter historical records outside their authorised responsibilities.

### 12.4 Audit History

The system must maintain an audit history of significant production events and changes.

Audit records should identify:
- User or system process responsible.
- Action performed.
- Affected record.
- Date and time.
- Previous and new values where applicable.
- Reason or supporting reference.
- Approval, where required.

Audit history must remain available to authorised management and auditors.

## 13. Reporting and Management Information

### 13.1 Production Overview

The system should provide management with a consolidated view of production activity.

Depending on the industry, this may include:
- Planned production.
- Actual production.
- Production progress.
- Quantities completed.
- Production rates.
- Resource consumption.
- Labour and machinery utilisation.
- Quality results.
- Rejected or held production.
- Waste and losses.
- Outstanding production issues.
- Production costs when available from the financial layer.

Management should be able to distinguish planned values, estimates, reported values and verified actual results.

### 13.2 Production Performance

Performance reporting should support comparisons between:
- Planned and actual production.
- Different projects or locations.
- Different production periods.
- Production methods.
- Machinery and equipment.
- Resource consumption.
- Quality outcomes.

Comparisons must account for relevant operating conditions where information is available.

A production rate alone must not be interpreted as proof of efficiency or individual performance.

### 13.3 Quality Reporting

Quality reports should include:
- Inspection volumes.
- Accepted and rejected production.
- Results against applicable specifications.
- Outstanding non-conformities.
- Rework and reprocessing.
- Repeated quality problems.
- Corrective action status.
- Traceability completeness.

Reports should allow management to identify recurring problems and areas requiring attention.

### 13.4 Production History and Trends

The system should preserve historical production data for analysis over time.

Possible analysis includes:
- Seasonal production patterns.
- Production rates and yields.
- Changes in resource consumption.
- Quality trends.
- Waste and losses.
- Production interruptions.
- Machinery-related production constraints.
- Changes in production methods.

Historical reports must retain the definitions, units and calculation methods applicable to the period being examined.

### 13.5 Report Design

Production reports must follow the common reporting and visual design standards established for the platform.

They should:
- Use consistent terminology and presentation.
- Identify reporting periods and production locations.
- Display units clearly.
- Distinguish verified figures from estimates.
- Show missing or incomplete information.
- Provide access to underlying records.
- Respect role-based permissions.
- Support PDF generation and appropriate export formats.

## 14. Integration with the Common Operational Foundation

Production management must use the shared company data model and services wherever applicable.

It must not create separate, competing records for information already managed by another module.

### 14.1 Employee and Workforce Integration

Production activities should reference the common employee and employment records.

Where relevant, production records may identify:
- Employees involved.
- Roles and responsibilities.
- Work assignments.
- Attendance and labour hours.
- Skills and authorisations.
- Supervisory responsibility.

Production records must not independently redefine employee identity or employment status. Planned workforce demand and allocations remain authoritative in DM-019; operational task accountability and schedules remain in DM-020. Production traceability may record actual participation and production-specific responsibility, but must not duplicate those planning or allocation records.

### 14.2 Machinery and Equipment Integration

Production activities should reference the common machinery and equipment records.

Relevant information may include:
- Machine identity.
- Equipment assignment.
- Operating hours.
- Production contribution.
- Fuel and other resource consumption.
- Maintenance and downtime.
- Operator assignment.

Machinery assignments and assignment history remain authoritative in DM-004. Production traceability may record activity-specific machine use, operating measurements and production contribution, but must not create duplicate machine assignments. Machinery maintenance and service history must remain managed by the machinery and maintenance module.

### 14.3 Inventory and Purchasing Integration

Production inputs should reference inventory and purchasing records where applicable.

The system should support:
- Material reservations.
- Material issues to production.
- Actual consumption.
- Returns.
- Waste and losses.
- Batch and supplier traceability.
- Transfers between storage and production locations.

Production consumption must be reflected in inventory movements rather than maintained as an unrelated quantity.

### 14.4 Project and Site Integration

Production activities should be linked to the relevant project, site, camp, field or other operational location.

The system should use common geographical and project references.

Production records should not create duplicate project or location identities. Project identity and lifecycle remain in DM-003. Links to operational plans, stages, activities and tasks should use DM-020 records; production-specific cycle and batch information remains within DM-012 and DM-013.

### 14.5 Financial Integration

Production activities and outputs should provide the operational information needed by the future financial management layer.

Potential financial inputs include:
- Labour consumption.
- Materials consumed.
- Machinery operating costs.
- Fuel and lubricants.
- Contractors.
- Processing costs.
- Production quantities.
- Waste and losses.
- Storage and transport costs.

The production module should provide reliable source records and quantities.

Financial valuation, accounting treatment, cost allocation and financial reporting belong to the financial management and accounting layer.

The same operational event must not be entered independently into multiple modules merely to produce different reports.

## 15. Permissions, Responsibilities and Approval

### 15.1 Role-Based Access

Production data access must follow the common company security and permissions architecture.

Permissions should distinguish:
- Viewing production information.
- Entering production records.
- Updating operational records.
- Recording measurements.
- Conducting inspections.
- Approving quality results.
- Releasing production.
- Managing specifications.
- Correcting historical records.
- Approving significant changes.
- Viewing management reports.

Permissions may be assigned according to role, project, production location and responsibility.

### 15.2 Separation of Responsibilities

The system should distinguish between operational recording and approval.

For example:
- An operator may record actual production.
- A supervisor may verify operational information.
- An inspector may record quality results.
- An authorised manager may approve a disposition or release.

These are examples of possible responsibilities, not fixed job titles that every business must adopt.

The system must remain configurable to suit the organisation.

### 15.3 Management Authority

Company management retains authority over:
- Production priorities.
- Approved production plans.
- Significant production changes.
- Resource allocation.
- Exceptional quality decisions.
- Release authority where required.
- Production performance review.

Operational personnel must be able to record actual conditions and raise problems without needing to alter approved plans themselves.

### 15.4 Audit and Accountability

Significant production actions, approvals and corrections must be attributable to an identified user.

Shared user accounts must not be used for activities requiring individual accountability.

The permissions model must be consistent across desktop, mobile and web interfaces.

## 16. Offline Operation and Synchronisation

Production activities may take place in locations with limited or unreliable connectivity.

The production module must therefore support the platform's offline-first architecture.

### 16.1 Local Data Capture

Where authorised, users should be able to record production information without an active connection.

This may include:
- Production activities.
- Batch creation.
- Measurements.
- Inspections.
- Photographs.
- Material consumption.
- Equipment usage.
- Non-conformities.
- Operational observations.

Records should be stored locally and clearly identified as pending synchronisation.

### 16.2 Synchronisation

Production records should synchronise with the central company database when connectivity becomes available.

The synchronisation process must:
- Preserve original record identity.
- Prevent duplicate production events.
- Retain original capture times.
- Record synchronisation times separately.
- Preserve user identity and device origin.
- Detect conflicting changes.
- Avoid silent overwrites.
- Support interrupted and resumed transfers.

### 16.3 Conflicts and Dependencies

Production data may depend on records that have not yet synchronised.

For example, a new output batch may refer to an input batch recorded on another offline device.

The system must support temporary unresolved references and reconcile them when the relevant records become available.

Conflicts affecting production quantities, batch genealogy, quality decisions or release status must be flagged for appropriate review.

The system must not silently resolve significant business conflicts by simply accepting the latest timestamp.

### 16.4 Offline Attachments

Photographs, documents and other supporting evidence should be linked to their original production records.

Large attachments may synchronise separately from essential operational records.

The system must clearly show when supporting evidence is still pending upload.

A record must not appear to have complete supporting documentation when its attachments have not yet synchronised successfully.

## 17. Data Integrity and Measurement Standards

### 17.1 Consistent Units

Production measurements must use clearly defined units.

Examples include:
- Kilograms and tonnes.
- Litres.
- Cubic metres.
- Metres and hectares.
- Hours.
- Units, pieces or packages.
- Other industry-specific units.

The system should support unit conversion where appropriate.

Conversions must be explicit and use defined conversion rules.

Original recorded values and units should remain available where conversion is performed.

### 17.2 Precision and Rounding

The system must preserve sufficient precision for the relevant production process.

Rounding should be applied consistently for display and reporting without unnecessarily discarding underlying measurement precision.

The appropriate precision must be configurable by measurement type.

### 17.3 Data Validation

Validation should identify:
- Missing mandatory information.
- Invalid units.
- Impossible or implausible values.
- Duplicate identifiers.
- Inconsistent batch relationships.
- Incorrect status transitions.
- Quantity reconciliation differences.
- Missing approvals.
- Incomplete traceability.

Validation warnings should help users correct problems without preventing legitimate operational recording unnecessarily.

### 17.4 Record Provenance

Where practical, production records should identify whether information was:
- Entered manually.
- Captured by a device or instrument.
- Imported from another system.
- Calculated by the application.
- Estimated by a user.
- Verified by an authorised person.

The source and reliability of information must remain distinguishable.

## 18. Implementation Sequence

Production data, traceability and quality management should be implemented progressively.

A proposed sequence is:

1. Establish production identifiers, reference structures and batch records.
2. Implement production activities and input/output relationships.
3. Implement batch genealogy and quantity reconciliation.
4. Connect production with employees, machinery, inventory and projects.
5. Implement measurements and quality specifications.
6. Implement inspections, sampling and test results.
7. Implement non-conformities and corrective actions.
8. Implement product status, release and dispatch controls.
9. Implement production reporting and historical analysis.
10. Extend offline capture, synchronisation and integration testing.
11. Introduce financial integration when the financial management layer is developed.

The sequence may be adjusted after practical workflows and priorities are confirmed.

The initial rice farming application should provide a practical basis for testing the common production structures, without restricting the architecture to agriculture.

## 19. Acceptance Criteria

The production data, traceability and quality architecture should be considered ready for implementation when:

- Production batches can be uniquely identified.
- Production inputs and outputs can be linked.
- Batch splitting, combining and transformation can be represented.
- Production activities can be recorded with responsible personnel and locations.
- Quantities and measurements retain their units and source information.
- Quality specifications are configurable and version-controlled.
- Inspections and test results are recorded with supporting evidence.
- Non-conformities can be investigated and resolved.
- Product status and release decisions are controlled.
- Forward and backward traceability can be demonstrated.
- Quantity reconciliation identifies unexplained differences.
- Historical records and corrections remain auditable.
- Production data integrates with the common employee, machinery, inventory and project records.
- Production information can support future financial costing.
- Offline production records can synchronise without duplication or silent data loss.
- Management can obtain reliable production and quality reports.
- Permissions and approval responsibilities are enforced consistently.

## 20. Open Decisions and Future Refinement

The following matters require further investigation or practical validation before detailed implementation:

- The precise batch identification rules for each productive industry.
- The level of traceability required for different product categories.
- Which production measurements are mandatory and which are optional.
- Appropriate sampling methods and acceptance criteria.
- Which inspections require formal approval.
- Which product status transitions require management authorisation.
- How production quality requirements will be configured for different industries.
- Which measuring instruments may eventually integrate directly.
- The level of detail required for production waste and by-products.
- Which production reports are essential for each management role.
- How production records will be exchanged with external systems where necessary.
- The appropriate retention periods for production and quality records.

These decisions should be made using real operational requirements, applicable regulations and practical testing.

## 21. Document Status

**Document ID:** DM-013

**Document title:** Production Data, Traceability and Quality Management Data Model

**Version:** 0.1

**Status:** Initial working draft — not formally approved

**Scope:** Production identity, batch genealogy, measurements, quality specifications, inspections, non-conformities, product history, traceability, reconciliation, reporting and integration with the common operational foundation.

**Dependencies:** DM-001 and the relevant employee, project, workforce, scheduling, machinery, inventory, purchasing and financial data model documents, including DM-002, DM-003, DM-004, DM-019 and DM-020.

This document defines the proposed data model and business requirements. It does not constitute a final database schema or an implementation specification.

Further refinement and approval will follow architectural review, practical workflow validation and confirmation of detailed business rules.
