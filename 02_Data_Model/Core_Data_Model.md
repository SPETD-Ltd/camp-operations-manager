# DM-001 — Core Data Model and Entity Architecture

**Document ID:** DM-001  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Document category:** Data Model  
**Project:** Camp Operations Manager

---

## 1. Purpose

This document defines the foundational data model for Camp Operations Manager.

Its purpose is to establish how the company's information is organised, identified, stored, related and maintained across the system.

The data model must support all current operational modules and allow future expansion without requiring fundamental restructuring.

It must provide one coherent source of company information rather than separate, disconnected databases for employees, projects, machinery, inventory, payroll and other functions.

This document establishes the common entities and relationships. Detailed field definitions, validation rules, database structures and implementation specifications will be developed progressively.

## 2. Core Data Model Principles

### 2.1 One authoritative company record

Each real-world entity must have one authoritative record within the company database.

For example:

- An employee must not have separate identities in attendance, payroll and project management.
- A machine must not have unrelated records in machinery, workshop and project modules.
- A project must retain one identity throughout planning, execution, reporting and closeout.
- A stock item must have one recognised identity across purchasing, warehouse and issue records.

Modules may maintain their own transactions and specialised information, but they must reference the same underlying entities.

### 2.2 Permanent internal identifiers

Every principal entity must receive a unique internal database identifier.

These identifiers must:

- Remain permanent throughout the entity's lifetime.
- Never be reused for another entity.
- Be independent of names, descriptions and other changeable information.
- Be used for relationships between database records.
- Remain consistent across synchronised devices.

Human-readable reference numbers may also be used where useful.

### 2.3 Separate identity from operational status

A record's identity must remain unchanged when its circumstances change.

Examples include:

- An employee changing occupation.
- An employee moving between camps.
- A machine moving between projects.
- A project changing its status.
- A supplier changing its contact details.
- A device being reassigned to another user.

Changes must update the appropriate information or create a historical transaction without unnecessarily creating a new identity.

### 2.4 Preserve history

Important changes must be traceable.

The system must distinguish between:

- Current information.
- Previous information.
- Historical transactions.
- Approved changes.
- Proposed changes.
- Corrected information.

Historical records must not be silently overwritten when doing so would destroy operational, financial, safety or management accountability.

### 2.5 Shared information, controlled access

A shared database does not mean every user can view or modify every record.

Access must follow the security and permission architecture defined in SEC-001.

Sensitive information must remain protected even when it is linked to other operational records.

### 2.6 Support offline operation

The data model must support reliable synchronisation between the central server and authorised local database replicas.

Records and transactions must have stable identifiers so that synchronisation does not create duplicate entities or lose relationships.

Changes made offline must retain their origin, author and relevant timestamps.

---

## 3. Company and Organisational Structure

### 3.1 Company

The system initially represents one operating company.

The company is the highest-level organisational entity.

Camp 1 and Camp 2 are operating locations within the same company. They are not separate companies or independent financial entities.

The model must allow additional camps, operating areas and facilities to be added without redesigning the database.

### 3.2 Camps and operating locations

A camp represents a physical operating location.

Each camp should have:

- A permanent internal identifier.
- A name and reference.
- A description.
- A physical location.
- An operational status.
- Relevant contact and infrastructure information.
- Historical information where applicable.

Camp membership must not determine database ownership or prevent company-wide visibility for authorised management.

### 3.3 Departments and functions

Departments represent organisational functions rather than physical locations.

Examples include:

- Administration.
- Security.
- Workshop.
- Transport.
- Construction.
- Operations.
- Warehouse.
- Finance.
- Medical.

The final departmental structure will be configurable.

A department may operate across multiple camps.

A department must not be confused with a project, work area, camp or cost centre.

### 3.4 Financial and operational classifications

The data model must keep the following concepts separate:

- Company.
- Camp or physical location.
- Department or organisational function.
- Project or work assignment.
- Financial allocation or cost centre.
- Community, tribe or landowner classification where applicable.

These classifications serve different purposes and must not be combined into one field.

A project may involve several camps, departments or financial allocations without becoming several separate projects.

### 3.5 Flexible organisational growth

The structure must support:

- New camps and operating areas.
- New departments.
- New projects.
- New facilities.
- New operational teams.
- Changes in management responsibilities.

Adding an organisational unit must not require changes to the identity of existing employees or operational records.

---

## 4. People and Employee Identity

### 4.1 Central employee record

The employee is a central entity shared by all relevant modules.

Each employee must have one permanent internal identity.

Attendance, payroll, projects, workforce allocation, training, machinery authorisation and employee documentation must reference that identity.

The system must not create separate employee master records for individual modules.

### 4.2 Company identification

Each employee must also have a human-readable Company ID.

The Company ID must:

- Be unique within the company.
- Remain associated with the employee throughout their employment history.
- Be retained when the employee changes occupation or camp.
- Be retained if a resigned employee is rehired.
- Never be reassigned to another person.

The internal database identifier and Company ID serve different purposes and must both be retained.

### 4.3 Employee information

The central employee record should support:

- Full legal or recorded name.
- Photograph.
- Gender, where recorded.
- Date of birth, where known.
- Nationality, where known.
- Village and province.
- Contact information.
- Address information where relevant.
- Emergency contact information.
- Company ID.
- Current employment status.

Optional information must remain optional where it is not available.

The system must not invent or automatically infer personal information.

### 4.4 Employment history

Employment information must be maintained separately from the employee's permanent identity.

The model must support:

- Employment start and end dates.
- Current and previous occupations.
- Camp assignments and transfers.
- Employment status.
- Rehire history.
- Pay arrangements and effective dates.
- Relevant skills and experience.
- Training and authorisations.
- Employment-related documents.

A change of occupation or camp must not create a new employee identity.

### 4.5 Employee status

The system must support the following employee statuses:

- Active.
- Inactive.
- Resigned.
- Dismissed.
- Deceased.

Employee records must not be physically deleted merely because employment ends.

A resigned employee may be rehired using the original identity and Company ID, with a new employment period.

A dismissed employee must not be rehired through the ordinary rehire process.

Changes to employment status must be recorded with the responsible person, date and reason where applicable.

### 4.6 Separation of employment and daily work

An employee's main occupation must be distinct from their temporary daily assignment.

For example, a Labour employee may temporarily operate another machine or perform a different task.

The system must preserve:

- Main occupation.
- Relevant qualifications and competencies.
- Authorised work or machinery.
- Temporary task or occupation.
- Actual project and work allocation.
- Dates and duration of temporary assignments.

Temporary work must not silently change the employee's permanent occupation.

---

## 5. Projects and Work Organisation

The core data model recognises projects as persistent company entities and establishes their relationships with camps, departments, employees, teams and other operational records.

It does not define the detailed project, workforce-allocation or operational-scheduling schemas. Those responsibilities belong to the specialist data models identified below.

### 5.1 Central project identity

Each project must have one permanent identity shared across all relevant modules.

The core model establishes the project as a common reference entity. Its detailed information, lifecycle, status, priority, geographical records, governance and project-team responsibilities are defined in **DM-003 — Projects, Work Assignments and Organisational Structure**.

### 5.2 Project status and history

Project lifecycle and status changes must remain traceable and linked to the permanent project identity.

The authoritative project lifecycle, status values, suspension, resumption, completion and historical responsibility rules are defined in DM-003.

### 5.3 Project location

Project locations must remain distinguishable from camps and other organisational locations.

The core model establishes the need for stable location identities and relationships. Detailed project-location records, geographical information, coordinate verification and navigation-provider handling are defined in DM-003.

### 5.4 Workforce requirements and allocations

Employee identity and employment history remain governed by DM-002.

The core model recognises that employees may be required by projects and may work across different projects or locations. It does not own daily workforce planning, availability, allocation periods, temporary transfers or split-day allocation records.

Those records, including workforce requirements and allocation history, are defined in **DM-019 — Workforce Planning, Skills Allocation and Resource Availability**.

Actual attendance and hours worked remain governed by the attendance and payroll models. A planned workforce allocation is not proof of attendance or work performed.

### 5.5 Project teams and responsibilities

Team Leaders and Team Clerks are employees assigned project responsibilities; they are not separate employee identities or user-account permission roles.

The core model recognises these relationships. Project-specific team structures, dated Team Leader and Team Clerk appointments, responsibility changes and handovers are defined in DM-003.

Task accountability, operational plans, stages, activities, tasks and scheduling are defined separately in **DM-020 — Operational Scheduling, Work Planning and Task Management**.

The same employee may therefore have:
- An employment assignment under DM-002.
- A project-team responsibility under DM-003.
- A workforce allocation for a particular period under DM-019.
- Accountability for a particular task under DM-020.

These are distinct relationships and must not be collapsed into one assignment record.

## 6. Machinery and Equipment

### 6.1 Central machinery identity

Every company-owned machine or vehicle must have one permanent machinery record.

The record must be shared across:

- Machinery allocation.
- Project management.
- Workshop and maintenance.
- Fuel and consumables.
- Machinery movements.
- Operating cost records.
- Inspections and safety.
- Reports.

The same machine must never appear as unrelated assets in different modules.

### 6.2 Machinery information

A machinery record should support:

- Internal asset identifier.
- Company or fleet reference.
- Machine type.
- Manufacturer and model.
- Serial number, where available.
- Registration details, where applicable.
- Ownership information.
- Current physical location.
- Current operational status.
- Relevant specifications.
- Photographs and documents.
- Acquisition information where available.

### 6.3 Operational and maintenance history

The system must preserve separate but connected records for:

- Project and operator assignments.
- Physical movements.
- Daily readiness status.
- Inspections.
- Defects.
- Breakdowns.
- Repairs.
- Parts used.
- Servicing.
- External workshop work.
- Maintenance costs.
- Return-to-service decisions.

A machine's current status must not replace its historical events.

### 6.4 Operators and authorisations

Operator competency and machinery authorisation must reference the central employee identity.

The system must distinguish:

- Experience.
- Demonstrated competency.
- Training.
- Current authorisation.
- Suspended or withdrawn authorisation.
- Temporary supervised operation.

A person's experience with one machine type must not automatically grant authorisation for another.

### 6.5 Company equipment and tools

Company-owned tools and equipment must have records appropriate to their operational importance.

The model must distinguish:

- Major machinery and vehicles.
- Workshop equipment.
- Reusable tools.
- Consumable materials.
- Personal tools belonging to mechanics.

Tool issue, return, transfer, condition and loss records must reference the relevant tool and responsible people where applicable.

Not every inexpensive consumable requires an individual asset record.

---

## 7. Inventory and Warehouse

### 7.1 Central stock item identity

Each recognised stock item must have one central item identity.

Examples include:

- Diesel.
- Engine oil.
- Hydraulic oil.
- Coolant.
- Grease.
- Machinery spare parts.
- Workshop consumables.
- Construction materials.
- Reusable tools.

The same item must be recognised consistently across purchasing, receiving, storage, issuing and reporting.

### 7.2 Stock item information

A stock item should support:

- Internal item identifier.
- Item name and description.
- Category.
- Unit of measurement.
- Relevant specifications.
- Manufacturer or part number where applicable.
- Preferred or known suppliers where relevant.
- Storage requirements.
- Minimum or warning quantity where configured.
- Active or discontinued status.

The unit of measurement must reflect how the item is actually managed.

For example, ordinary oils and liquids are measured in litres, regardless of container size.

Diesel follows a specific operational rule: drums are treated as full or empty, and a partially used drum is counted as empty for stock availability.

### 7.3 Stock transactions

Stock quantities must be derived from recorded transactions rather than relying solely on manually overwritten balances.

The model must support:

- Goods received.
- Stock issued.
- Returns.
- Transfers.
- Physical counts.
- Discrepancies.
- Damage.
- Write-offs.
- Adjustments with recorded reasons.

Transactions must preserve the relevant item, quantity, unit, location, date and responsible personnel.

### 7.4 Physical stock and operational requests

A request for stock is not the same as a stock issue.

The system must distinguish:

1. Requested quantity.
2. Approved quantity.
3. Actual quantity issued.
4. Quantity received by the intended team or project.
5. Quantity returned or transferred, where applicable.

This distinction is necessary for accountability and reliable stock balances.

### 7.5 Stock locations

Stock locations must be represented separately from the item itself.

The model should support:

- Main warehouse.
- Camp storage.
- Workshop storage.
- Temporary project storage.
- Direct delivery to a project site.

A stock item may exist in several locations while retaining one item identity.

### 7.6 Future warehouse expansion

The model must support a permanent central warehouse and additional storage locations in the future.

It must not require the full warehouse operation to exist before basic stock recording and issue management can begin.

---

## 8. Suppliers and Contractors

### 8.1 Supplier identity

Each known supplier must have one central identity.

Supplier records should support:

- Business or individual name.
- Contact information.
- Address and location.
- Supplier category.
- Known products or services.
- Purchase history.
- Relevant documents.
- Active or inactive status.

Supplier information must be reusable across purchases without repeatedly creating new records.

### 8.2 Contractor identity

Contractors must be represented separately from permanent employees.

The model must support both individual contractors and contractor companies.

Where an individual works through a contractor company, the relationship between the individual and the company must be recorded.

### 8.3 Contractor engagement history

Each engagement must preserve:

- Contractor identity.
- Company, if applicable.
- Work or service provided.
- Project or location.
- Engagement dates.
- Agreed payment arrangement.
- Approval and payment records where applicable.
- Performance and safety history.
- Relevant qualifications and documents.

Contractor experience, qualifications, reputation and actual observed performance must remain distinguishable.

### 8.4 Employees and contractors

A contractor must not automatically be treated as an employee.

If a person has both an employee relationship and a separate contractor engagement, the two relationships must be recorded distinctly.

Contractor payments and engagements must not be mixed into ordinary employee payroll without an authorised business rule.

---

## 9. Attendance, Payroll and Financial Records

### 9.1 Attendance records

Attendance must reference the central employee identity.

Each attendance record must preserve:

- Employee.
- Work date.
- Camp or applicable work location.
- Attendance status.
- Recorded working hours where applicable.
- Rain hours where applicable.
- Responsible recording personnel.
- Approval or correction history.

Attendance records must remain distinct from payroll calculations.

### 9.2 Overtime records

Overtime must be recorded separately from ordinary attendance.

The model must support:

- Employee.
- Work date.
- Project or assignment where relevant.
- Actual overtime hours.
- Requesting person.
- Approving person.
- Approval status.
- Reason where required.
- Differences between requested and actual hours.

Unapproved overtime must remain visible for review rather than being discarded.

### 9.3 Leave, sickness and absence

The system must distinguish ordinary absence, sickness, approved leave and other attendance exceptions.

Relevant records must retain their dates, status, approval and supporting documentation where applicable.

Medical certificates and clinical information must use separately protected records and access permissions.

### 9.4 Payroll periods and calculations

Payroll must reference attendance, employee employment information and applicable pay rates.

The model must support:

- Payroll period.
- Employee.
- Applicable occupation and pay arrangement.
- Effective hourly or fixed rate.
- Ordinary hours.
- Overtime hours.
- Rain hours.
- Applicable premiums.
- Gross calculation.
- Authorised deductions.
- Adjustments and corrections.
- Final approved amount.

A payroll calculation must retain the inputs and rules used to produce it.

A later change to a rate or attendance record must not silently rewrite an already approved payroll result.

### 9.5 Pay rates and effective dates

Pay rates must be stored as controlled, effective-dated information.

The model must support:

- Standard occupation rates.
- Individual employee rates.
- Fixed-income arrangements.
- Temporary alternative work rates.
- Rate start and end dates.
- Authorisation and change history.

Historical payroll must remain reproducible using the rates applicable at the time.

### 9.6 Payroll payments and reconciliation

Payroll calculation, approval and physical payment are separate activities.

The model must support:

- Approved payroll results.
- Payment preparation.
- Individual payment records.
- Payment date.
- Payment method.
- Paid, partially paid, held or outstanding status.
- Person responsible for distribution.
- Supplemental payments.
- Payment corrections and reconciliation.

A payment transaction must not silently alter the approved gross payroll calculation.

### 9.7 Advances and external financial systems

Existing advance-management and financial applications remain separate authoritative systems for their current responsibilities.

The initial Camp Operations Manager data model must support authorised payroll deduction information and reconciliation references without duplicating the complete advance-management process.

Future integration must preserve the identity and authority of the originating financial record.

### 9.8 Operational costs and future accounting

The system must support operational cost information linked to relevant entities, including:

- Projects.
- Machinery.
- Employees and labour.
- Materials.
- Contractors.
- Transport.
- Other identifiable operational expenses.

Estimates and verified actual costs must remain distinguishable.

Full accounting entities and double-entry financial structures will be designed as a later stage, with accountant involvement.

---

## 10. Requests, Instructions and Communications

### 10.1 Requests

Requests must be separate records rather than informal changes to stock, employee or project information.

A request should support:

- Request reference.
- Requesting person.
- Responsible team or project.
- Request category.
- Description.
- Required quantity or resource where relevant.
- Urgency.
- Supporting photographs or documents.
- Submission date.
- Decision and responsible management person.
- Response and history.

A request must retain its original content even if it is later modified, approved, rejected or cancelled.

### 10.2 Management instructions

Management instructions must be identifiable records with controlled responsibility.

Each instruction should support:

- Instruction reference.
- Issuing person.
- Responsible person.
- Project, mission, department or team.
- Description and required action.
- Priority.
- Optional deadline.
- Supporting documents or photographs.
- Delivery and acknowledgement history.
- Progress and completion status.

Acknowledgement must remain distinct from delivery, reading and completion.

### 10.3 Messages and conversations

Messages must reference their sender, recipients or group, and relevant conversation.

The model must support:

- Individual and group conversations.
- Message timestamps.
- Delivery status.
- Read status.
- Attachments.
- Offline transmission status.
- Original message preservation.
- Controlled correction or deletion history where applicable.

Ordinary messaging must remain distinguishable from formal management instructions.

### 10.4 Reports and operational updates

Reports must be stored as identifiable records associated with the relevant person, project, team, machinery or event.

The model must support:

- Written reports.
- Voice recordings.
- Photographs.
- Supporting documents.
- Original recording or submission.
- Transcription and translation where applicable.
- Report date and submission date.
- Author.
- Review and acknowledgement.
- Follow-up actions.

Original Pijin audio must be preserved when transcription or translation is produced.

Uncertain translations must be identifiable rather than silently treated as confirmed information.

### 10.5 Decisions and approvals

Important management decisions must be traceable.

A decision record should support:

- Decision reference.
- Responsible decision-maker.
- Date and time.
- Subject and affected records.
- Decision taken.
- Reason or explanation.
- Supporting evidence.
- Related requests, instructions or reports.
- Subsequent review or reversal.

A decision must not erase the earlier proposal or the history leading to it.

---

## 11. Safety, Incidents and Medical Information

### 11.1 Safety records

Safety information must be linked to the relevant people, projects, machinery, locations and activities.

The model must support:

- Safety observations.
- Hazards.
- Stop-work events.
- Incidents and injuries.
- Corrective actions.
- Responsible persons.
- Supporting photographs and documents.
- Review and closure history.

A safety record must preserve the original report and subsequent management actions.

### 11.2 Employee medical information

Clinical medical records must be stored separately from ordinary employee and operational information.

The system must distinguish:

- Restricted clinical records.
- Work-related fitness information.
- Approved work restrictions.
- Relevant emergency information.

Access must follow SEC-001.

Ordinary supervisors and operational users must not receive unrestricted access to clinical records.

### 11.3 Emergency access

Emergency access must be controlled, justified and audited.

The data model must support recording who accessed restricted information, when, why and what information was accessed where technically possible.

### 11.4 Safety authorisations

Safety-related work and machinery authorisations must be represented as controlled records.

The model must preserve:

- Person authorised.
- Work or equipment covered.
- Authorising person.
- Effective date.
- Restrictions.
- Suspension or withdrawal.
- Restoration.
- Supporting assessment or training history.

An authorisation must not be inferred merely from an employee's job title or experience.

---

## 12. Documents, Photographs and Media

### 12.1 Central attachment management

Documents, photographs, audio recordings and other media must be stored through a shared attachment-management service.

Modules must reference stored attachments rather than independently duplicating the same file.

### 12.2 Attachment identity and metadata

Each attachment must have a permanent internal identifier.

The associated metadata should include:

- Original filename.
- Media type.
- File size.
- Uploading person or device.
- Original capture date and time where available.
- Upload date and time.
- Related record or records.
- Description or category.
- Storage and synchronisation status.
- Access classification.

Original files must be preserved where required for evidence or historical reference.

### 12.3 Original and processed material

The model must distinguish original material from processed versions.

Examples include:

- Original photograph and compressed preview.
- Original Pijin recording and English transcription.
- Original document and OCR-extracted text.
- Original report and translated version.

Processing must not silently replace the original.

### 12.4 Attachment relationships

An attachment may relate to more than one record when appropriate.

For example, a photograph may be relevant to both a machinery breakdown and the project affected by that breakdown.

The model must support multiple references without creating unnecessary duplicate files.

### 12.5 Retention and protection

Attachment retention, deletion, access and backup must follow company policy and applicable legal requirements.

Important operational evidence must not disappear merely because its original project, employee or machine becomes inactive or archived.

---

## 13. Audit History and Record Changes

### 13.1 Auditability

Important business records must retain a reliable history of changes.

The audit model should identify:

- Record affected.
- Action performed.
- User or system responsible.
- Device or originating system where available.
- Date and time.
- Previous value where relevant.
- New value.
- Reason or approval reference where required.

### 13.2 Corrections

Corrections must preserve the original information and record the corrected result.

This is particularly important for:

- Attendance.
- Payroll.
- Stock quantities.
- Machinery maintenance.
- Project budgets and plans.
- Safety records.
- Approvals and management decisions.

### 13.3 Deletion and archival

Important operational records must normally be archived or marked inactive rather than physically deleted.

Where deletion is legally required or formally authorised, the action must follow controlled retention and audit procedures.

Deletion and archival must also be handled safely across synchronised devices.

### 13.4 Historical relationships

Historical records must continue to reference the correct original entities even when their names, status, assignments or locations change.

For example, an old machinery repair must remain associated with the same machine even after the machine moves to another camp or project.

---

## 14. Devices, Users and Synchronisation Records

### 14.1 User accounts

User accounts must be separate from employee records.

An employee may have a user account, but not every employee needs one.

The model must support:

- User identity.
- Authentication information references.
- Account status.
- Assigned roles.
- Permission scopes.
- Device associations.
- Account creation and modification history.
- Access revocation.

A user account must not be treated as the employee's permanent identity.

### 14.2 Devices

Each registered device must have a permanent internal identifier.

Device records should support:

- Device identity and type.
- Platform.
- Assigned person or department.
- Registration date.
- Last successful synchronisation.
- Security status.
- Active, suspended or revoked status.
- Relevant application version.
- Device history.

This applies to Linux computers, macOS computers, Android devices and other authorised clients.

### 14.3 Synchronisation events

Synchronisation must use identifiable transactions and events.

The model must support:

- Originating device.
- Originating user.
- Local transaction identifier.
- Central transaction identifier where assigned.
- Creation and transmission timestamps.
- Receipt and acceptance status.
- Validation result.
- Conflict reference.
- Error details where relevant.

The same transaction must not be applied repeatedly merely because a device retries transmission.

### 14.4 Conflict records

Conflicts must be represented as identifiable records linked to the affected business information.

The model must preserve:

- Original record.
- Competing changes.
- Originating users and devices.
- Relevant timestamps.
- Conflict category.
- Resolution decision.
- Responsible person.
- Final accepted result.

Important conflicts must not be silently resolved through last-write-wins behaviour.

### 14.5 Complete General Manager replicas

The database model must support complete local database replicas on both General Managers' computers.

The user and Kyle must have equivalent company-wide management data access, subject to the specific restrictions defined for highly sensitive information.

The replica architecture must preserve the same underlying entity identities and relationships as the central database.

The exact handling of large attachments remains an open architectural decision.

---

## 15. Relationships Between Major Entities

The following describes the intended logical relationships. It is not yet a physical database schema.

| Entity | Relationship | Related entity |
|---|---|---|
| Company | Contains | Camps and organisational units |
| Company | Employs | Employees |
| Employee | Has | Employment history |
| Employee | May have | User account |
| Employee | May be assigned to | Departments and projects |
| Employee | May operate | Machinery |
| Employee | May hold | Skills and authorisations |
| Project | Belongs to or involves | One or more camps |
| Project | Has | Teams and work assignments |
| Project | Uses | Machinery and stock |
| Machinery | Has | Maintenance and movement history |
| Machinery | May be assigned to | Projects and operators |
| Stock item | Has | Stock transactions |
| Stock item | May be held at | Multiple storage locations |
| Supplier | Provides | Goods or services |
| Contractor | Undertakes | Engagements |
| Attendance | References | Employee and work date |
| Payroll | References | Employee, payroll period and pay rules |
| Request | Submitted by | User or employee |
| Instruction | Issued by | Authorised user |
| Report | Created by | User or employee |
| Attachment | Relates to | One or more business records |
| Audit event | Records changes to | Relevant entity |
| Device | Registered to or assigned to | User or department |

These relationships will be refined during detailed entity and database design.

---

## 16. Data Integrity and Validation

The database must enforce appropriate rules to protect the consistency of company information.

### 16.1 Referential integrity

A record that references another entity must reference a valid entity.

For example:

- An attendance record must reference an existing employee.
- A repair record must reference an existing machine.
- A stock issue must reference an existing stock item.
- A project assignment must reference an existing project and employee.

Historical references must remain valid even when the related entity becomes inactive.

### 16.2 Duplicate prevention

The system must prevent accidental creation of duplicate principal entities.

Checks should consider relevant identifiers and attributes without relying on names alone.

For example, two employees may share the same name, while one employee may use different name spellings over time.

### 16.3 Controlled values

Important status fields and classifications must use controlled values rather than unrestricted free text.

Where the company needs to add new occupations, departments, categories or other classifications, authorised configuration must be possible without rewriting application code unnecessarily.

### 16.4 Effective-dated information

Information that changes over time must support effective dates where historical accuracy matters.

Examples include:

- Employee pay rates.
- Employment periods.
- Machinery authorisations.
- Organisational assignments.
- Project plans.
- Permission assignments.
- Company policies.

### 16.5 Transaction consistency

Related changes that must succeed together should be handled as one logical transaction.

For example, issuing stock must not update the stock balance without also recording the corresponding issue transaction.

Interrupted operations must not leave partially applied business transactions.

---

## 17. Data Model Development Strategy

The detailed model will be developed progressively.

The intended sequence is:

1. Company, camps, departments and organisational structure.
2. Employees, employment and user identity.
3. Projects, assignments and workforce relationships.
4. Machinery, operators and maintenance.
5. Inventory, stock locations and transactions.
6. Suppliers and contractor engagements.
7. Attendance, payroll and operational costs.
8. Requests, instructions, reports and communications.
9. Safety, incidents and restricted medical information.
10. Documents, photographs and attachments.
11. Devices, synchronisation and conflict records.
12. Audit history, reporting and future financial integration.

The logical model must be reviewed as a whole before finalising the physical database design.

The implementation must avoid unnecessary duplication and preserve clear ownership of each type of information.

---

## 18. Outstanding Data Model Decisions

The following matters require further design or confirmation:

1. Exact internal identifier format and generation method.
2. Detailed employee and employment entity structure.
3. Exact organisational hierarchy and assignment model.
4. Detailed project and work allocation relationships.
5. Machinery asset and maintenance schema.
6. Stock item, storage location and transaction schema.
7. Payroll period, calculation and payment data structure.
8. Detailed contractor and supplier relationships.
9. Attachment storage, synchronisation and retention design.
10. Complete local replica treatment of large media files.
11. Detailed audit-event structure and retention.
12. Database migration and schema versioning strategy.
13. Detailed data retention and legal compliance requirements.
14. Future financial accounting entity model.

These decisions will be developed in the relevant detailed data model documents.

---

## 19. Initial Acceptance Criteria

The foundational data model will be considered suitable for detailed design when:

- Every major company entity has one clear identity.
- Modules share common employee, project, machinery and stock records.
- Permanent identity is separated from changing operational information.
- Historical records remain traceable.
- Organisational structure supports multiple camps within one company.
- Employees and contractors are represented distinctly.
- Operational records can be linked across modules.
- Sensitive information can be separately protected.
- Offline synchronisation can preserve identity and relationships.
- The design can accommodate company growth without fundamental restructuring.
- Future accounting and integrations can be added without duplicating existing operational records.

---

## 20. Review and Approval

**Document status:** Initial working draft.

This document establishes the foundational logical data model for Camp Operations Manager.

It is not a final physical database schema or an implementation specification.

Detailed entity definitions, attributes, relationships, constraints and database structures will be developed in subsequent documents.

The model must remain consistent with the architecture, security, offline synchronisation and integration principles established in ARC-001, SEC-001, SYNC-001 and INT-001.

Formal approval will follow detailed design and review.

**End of document DM-001.**
