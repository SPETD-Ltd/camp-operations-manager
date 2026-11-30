# DM-017 — System Configuration, Reference Data and Business Rules Data Model

**Document ID:** DM-017  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Document category:** Data Model  
**Parent project:** Camp Operations Manager

---

# Part 1 — Purpose, Configuration Architecture and Reference Data

## 1. Purpose

This document defines the data model for system configuration, company reference data and configurable business rules within Camp Operations Manager.

The objective is to ensure that the application can adapt to changes in company operations, policies, rates, schedules, organisational structures and operational requirements without requiring routine source-code modifications.

The system must distinguish between:

- Permanent system architecture.
- Company-wide configuration.
- Operational configuration.
- Reference data.
- Business rules.
- User preferences.
- Temporary operational exceptions.
- Historical configuration versions.

The configuration framework must support the current company operation while remaining sufficiently flexible for future expansion and additional productive applications.

## 2. Fundamental configuration principles

### 2.1 Configuration must be separated from application code

Business settings that are expected to change must not be unnecessarily hardcoded into application logic.

Examples include:

- Employee pay rates.
- Rain-day rates.
- Working schedules.
- Public holidays.
- Overtime rules.
- Stock warning thresholds.
- Approval limits.
- Project priorities.
- Notification settings.
- Operational categories.
- Company-defined reference lists.

An authorised administrator should be able to change these values through appropriate application interfaces.

A routine configuration change should not require rebuilding or reinstalling the application.

### 2.2 One controlled source of configuration

The company must have a centrally managed configuration model.

The same business rule must be interpreted consistently across desktop, macOS, Android and web applications.

Different interfaces must not independently maintain conflicting copies of company rules.

Authorised devices may hold local configuration copies for offline operation, but these must synchronise with the authoritative company configuration.

### 2.3 Configurable does not mean unrestricted

Not every user should be able to change every setting.

Configuration permissions must be controlled through DM-016.

Examples:

- General Managers may change authorised business policies and operational settings.
- Technical administrators may manage technical system configuration.
- Accountants may manage financial reference data within their authority.
- Operational staff may maintain limited information necessary for their assigned responsibilities.

The system must distinguish between changing a business rule and changing a technical setting.

### 2.4 Historical configuration must be preserved

When a configuration changes, the previous value must remain available for historical reference.

For example, changing an hourly pay rate must not silently change calculations already approved under the previous rate.

The system must preserve:

- Previous value.
- New value.
- Effective date.
- Date and time the change was recorded.
- Person making the change.
- Reason for change, where required.
- Approval reference, where applicable.

### 2.5 Configuration must support future growth

The configuration architecture must not be limited to current camps, departments, projects or productive activities.

New sites, departments, operational categories, business rules and productive modules should be introduced through controlled configuration wherever practical.

## 3. Configuration categories

The system should distinguish the following principal configuration categories.

### 3.1 Company configuration

Company-wide settings applicable across the organisation.

Examples:

- Company identity and legal details.
- Company-wide policies.
- Default currency.
- Default language.
- Standard measurement units.
- Company-wide approval settings.
- Default notification rules.
- Document and report standards.

### 3.2 Site and camp configuration

Settings applicable to a particular camp, site or operational location.

Examples:

- Working schedules.
- Local public holidays.
- Operational contacts.
- Local stock thresholds.
- Site-specific equipment categories.
- Local notification recipients.
- Local facilities and operational settings.

A camp-specific configuration may override a company default only where the rule permits such an override.

### 3.3 Department configuration

Settings applicable to a department or operational function.

Examples:

- Workshop inspection categories.
- Kitchen supply categories.
- Warehouse procedures.
- Department-specific notification rules.
- Department reporting requirements.

### 3.4 Project configuration

Settings applicable to a particular project or assignment.

Examples:

- Project priorities.
- Project-specific operational requirements.
- Reporting intervals.
- Project-specific categories.
- Approved operational exceptions.

Project configuration must not silently override company policy or legal requirements.

### 3.5 User preferences

Individual presentation and interaction settings.

Examples:

- Preferred language.
- Dashboard arrangement.
- Notification preferences.
- Display preferences.
- Accessibility settings.

User preferences must remain separate from company business rules and permissions.

### 3.6 Technical configuration

Settings required to operate the software infrastructure.

Examples:

- Server connection configuration.
- Database connection settings.
- Synchronisation settings.
- Backup schedules.
- Storage locations.
- Integration provider configuration.
- Technical monitoring thresholds.

Technical configuration must be controlled separately from ordinary business configuration.

## 4. Core configuration entities

The data model should include the following principal entities.

### 4.1 Configuration item

Represents an individual configurable setting.

Suggested fields:

- Configuration ID.
- Configuration key.
- Configuration name.
- Description.
- Configuration category.
- Data type.
- Current value.
- Default value, where applicable.
- Unit of measurement, where applicable.
- Scope.
- Validation rules.
- Active status.
- Sensitivity classification.
- Creation timestamp.
- Last modification timestamp.

Configuration keys must be unique within their defined namespace.

Examples:

- `PAYROLL.RAIN_HOURLY_RATE`
- `ATTENDANCE.DEFAULT_WORK_SCHEDULE`
- `INVENTORY.DIESEL.LOW_STOCK_THRESHOLD`
- `PROJECTS.DEFAULT_PRIORITY`
- `SYSTEM.DEFAULT_LANGUAGE`

These examples illustrate naming conventions only; final keys and structures remain subject to implementation design.

### 4.2 Configuration value history

Records each change to a configuration item.

Suggested fields:

- Configuration history ID.
- Configuration ID.
- Previous value.
- New value.
- Effective date and time.
- Recorded date and time.
- Changed by.
- Reason for change.
- Approval reference.
- Version number.
- Change status.

Historical values must remain accessible for audit and calculation purposes.

### 4.3 Configuration scope

Defines where a configuration item applies.

Possible scopes include:

- Company.
- Site.
- Camp.
- Department.
- Project.
- User.
- Technical system component.

The model must identify whether a setting is globally applicable or restricted to a particular scope.

### 4.4 Reference data item

Represents a reusable category, classification, status or list value.

Examples include:

- Employee positions.
- Machinery types.
- Stock categories.
- Project statuses.
- Incident categories.
- Supplier classifications.
- Document categories.
- Measurement units.
- Operational priorities.

Suggested fields:

- Reference item ID.
- Reference category ID.
- Reference code.
- Display name.
- Description.
- Parent reference item, where applicable.
- Active status.
- Display order.
- Effective start date.
- Effective end date.
- Creation timestamp.
- Last modification timestamp.

Reference data should be centrally maintained and reusable by multiple modules.

### 4.5 Reference category

Defines a group of related reference data items.

Suggested fields:

- Reference category ID.
- Category code.
- Category name.
- Description.
- Owning module.
- Allow additional values flag.
- Hierarchical structure flag.
- Active status.
- Management authority.

Examples:

- `EMPLOYEE_POSITION`
- `MACHINERY_TYPE`
- `PROJECT_STATUS`
- `STOCK_CATEGORY`
- `INCIDENT_TYPE`
- `DOCUMENT_CATEGORY`

A module may define its own specialised categories while using the common reference data infrastructure.

## 5. Reference data management

Reference data should be reusable wherever the same classification is required.

The system must avoid maintaining multiple independent lists containing the same business concept.

For example, an employee's occupation should reference the central employee position list rather than storing a different free-text occupation in each module.

Similarly:

- Machinery categories should be shared by machinery records, maintenance and reporting.
- Project statuses should be consistent across project screens and reports.
- Stock categories should be shared by inventory and purchasing.
- Document categories should be consistent across document storage and related operational modules.

Reference data must support controlled additions, changes, deactivation and historical retention.

## 6. Active and inactive reference values

Reference values must not normally be deleted once they have been used in operational records.

A value that is no longer required should be marked inactive or given an effective end date.

For example, if a job position is no longer used:

- Existing employee records retain the original position.
- Historical reports continue to identify the original classification.
- New records cannot select the inactive position unless specifically authorised.
- The position remains available for historical searches.

The system must distinguish between an inactive value and an invalid historical value.

## 7. Hierarchical reference data

Some reference categories require parent-child relationships.

Examples include:

- Company → Site → Camp.
- Department → Team.
- Stock category → Stock subcategory.
- Document category → Document subtype.
- Productive activity → Activity type → Operation.

The data model should support hierarchical relationships where necessary.

The hierarchy must be configurable without requiring a separate hardcoded structure for every module.

The system must prevent invalid circular relationships and preserve historical references when a hierarchy changes.

## 8. Configuration validation

Configuration values must be validated before they become active.

Validation should consider:

- Expected data type.
- Permitted range.
- Required unit.
- Effective date.
- Applicable scope.
- Dependencies on other settings.
- Conflicts with existing configuration.
- Required approval.
- Compatibility with the relevant module.

For example, an hourly rate must be a valid monetary value, while a working schedule must contain valid working periods.

The system should provide clear explanations when a proposed configuration is invalid or conflicts with another rule.

---

**End of Part 1 of 4**

**Document:** DM-017 — System Configuration, Reference Data and Business Rules Data Model  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved
# Part 2 — Configurable Business Rules and Effective-Dated Settings

## 9. Business rule architecture

Business rules define how the company expects operational and administrative processes to behave.

The system must store configurable business rules separately from application code wherever practical.

A business rule may determine:

- How an operational activity is calculated.
- When a warning is generated.
- Which approval is required.
- What conditions permit an action.
- Which users or roles may perform an operation.
- How a record is classified.
- When an exception must be escalated.

Business rules must be identifiable, versioned, validated and auditable.

### 9.1 Business rule entity

Suggested fields:

- Business rule ID.
- Rule code.
- Rule name.
- Description.
- Owning module.
- Rule category.
- Rule definition or structured parameters.
- Applicable scope.
- Effective start date.
- Effective end date.
- Priority.
- Active status.
- Version number.
- Created by.
- Creation timestamp.
- Last modified by.
- Last modification timestamp.

The implementation must use structured, validated rule definitions rather than allowing unrestricted executable code to be entered as configuration.

### 9.2 Business rule evaluation

The application must evaluate applicable rules consistently regardless of the platform used.

Rule evaluation should consider:

1. Company-wide defaults.
2. Applicable site or camp settings.
3. Department or project settings where permitted.
4. Individual exceptions explicitly authorised.
5. Effective dates and historical versions.
6. Mandatory legal or safety requirements.

The system must not allow a lower-level configuration to override a mandatory higher-level restriction.

### 9.3 Rule conflicts

Where two applicable rules conflict, the system must identify the conflict rather than silently selecting an arbitrary value.

The configuration model should support explicit precedence and override policies.

Conflicts involving legal requirements, safety, payroll or financial controls must be referred to an authorised person before activation.

## 10. Effective-dated configuration

Many business settings change over time.

The system must support effective dates so that a new value can be entered in advance without changing the rule currently in force.

Examples:

- A new employee pay rate effective from the beginning of a fortnight.
- A revised rain-day rate effective from a specified date.
- A new working schedule starting next month.
- A changed stock threshold effective from a planned delivery date.
- A revised approval limit taking effect after management approval.

### 10.1 Effective-dated value structure

Suggested fields:

- Effective value ID.
- Configuration ID or business rule ID.
- Value.
- Effective start date.
- Effective end date.
- Recorded timestamp.
- Approved by, where required.
- Approval timestamp.
- Status.
- Version number.

The model must distinguish between:

- When a value was entered into the system.
- When the value becomes operationally effective.
- When the value ceases to apply.

### 10.2 Historical calculations

Operational and financial calculations must retain the rule version used when they were performed or approved.

For example, a payroll calculation must retain the applicable rate and rule version.

Changing a rate must not automatically recalculate previously approved payroll periods.

If a historical correction is authorised, the system must create a traceable correction or recalculation record.

### 10.3 Future-dated changes

The system should permit authorised users to prepare future configuration changes.

A future change must remain pending until its effective date and required approval conditions are satisfied.

Users should be able to review upcoming changes before they become active.

## 11. Payroll and employment configuration

Payroll-related settings must be configurable and effective-dated.

They must integrate with the employee, attendance and financial models rather than creating separate competing employee or payroll records.

Examples include:

- Default occupation rates.
- Individual employee rate overrides.
- Fixed fortnightly salaries.
- Overtime multipliers.
- Sunday and public holiday rates.
- Rain-day hourly rates.
- Security shift rules.
- NPF contribution percentages.
- Payroll period definitions.
- Payment preparation settings.

### 11.1 Rate configuration

Rate records should identify:

- Rate ID.
- Applicable employee, occupation or category.
- Rate type.
- Amount.
- Currency.
- Unit (hourly, daily, weekly or fortnightly).
- Effective dates.
- Approval information.
- Source or reason for the rate.

Individual employee rates must be distinguishable from occupation defaults.

A temporary assignment to another occupation must not automatically reduce an employee's normal applicable rate.

### 11.2 Rain-day rate

The company rain-day hourly rate must be stored as an editable configuration value.

The current working requirement is SBD 7.50 per hour for applicable hourly-paid employees, excluding fixed-income employees.

The value must not be hardcoded.

The system must preserve the rate applicable to each recorded rain period.

### 11.3 Working schedules and overtime

Working schedules must be configurable by applicable camp, employee category, occupation or shift arrangement.

Configuration must support:

- Working days.
- Start and finish times.
- Break periods.
- Scheduled daily hours.
- Weekly hours.
- Shift patterns.
- Overtime eligibility.
- Overtime multipliers.
- Special treatment of Sundays and public holidays.

The actual attendance record and approved overtime record remain separate operational records.

Changing a working schedule must not silently rewrite historical attendance.

### 11.4 Fixed-income arrangements

Fixed-income arrangements must be explicitly classified so that the correct calculation method is applied.

The configuration must distinguish fixed remuneration from hourly remuneration.

A fixed-income employee's pay must not automatically be prorated because of ordinary absence or a shortened fortnight where company policy requires full fixed pay.

## 12. Attendance, leave and public holiday configuration

Attendance-related rules must be configurable without changing the core attendance data model.

Examples:

- Standard work schedules.
- Camp-specific schedules.
- Security shift patterns.
- Public holiday calendars.
- Leave entitlements.
- Absence warning thresholds.
- Attendance approval requirements.
- Attendance reporting periods.

### 12.1 Public holiday calendar

Public holidays must be maintained through controlled reference data.

Suggested fields:

- Holiday ID.
- Holiday name.
- Date.
- Applicable province or location.
- Applicable site or camp.
- Holiday type.
- Source or confirmation reference.
- Active status.

Past holiday changes must be auditable.

A retrospective change must not silently alter previously approved payroll calculations.

### 12.2 Leave configuration

Leave entitlements and rules must be stored as configurable, effective-dated values.

The model must support different leave categories and employee eligibility.

Legal requirements must take precedence over ordinary company defaults.

Any final statutory leave configuration requires appropriate legal or professional verification before implementation.

## 13. Inventory and purchasing configuration

Inventory and purchasing modules must use configurable thresholds, categories and approval rules.

Examples:

- Minimum stock quantities.
- Reorder thresholds.
- Diesel warning levels.
- Standard purchasing categories.
- Supplier classifications.
- Receiving and inspection requirements.
- Approval limits.
- Asset purchase controls.

### 13.1 Stock thresholds

A stock threshold configuration should identify:

- Item or stock category.
- Applicable warehouse or location.
- Threshold quantity.
- Unit of measurement.
- Warning condition.
- Effective dates.
- Responsible notification recipients.

The system must distinguish physical stock from ordered stock and stock in transit.

A stock warning must not be cleared merely because an order has been placed.

For example, the diesel full-drum threshold must reflect physically verified available drums, not an expected delivery.

### 13.2 Purchasing approval limits

Approval limits must be configurable by authority, purchase category and applicable scope.

They must integrate with the purchasing workflow and DM-016 permissions.

Changing an approval limit must not retrospectively authorise a purchase that was unauthorised when it occurred.

## 14. Project and operational configuration

Project-related configuration must support consistent management across sites and productive activities.

Examples:

- Project priority levels.
- Project status classifications.
- Delay categories.
- Reporting intervals.
- Standard milestone categories.
- Project risk classifications.
- Operational approval requirements.

The system must distinguish configurable classifications from actual project decisions.

For example, changing the available priority labels must not automatically change the priority of existing projects.

Project-specific settings may supplement company defaults but must not bypass management authority or mandatory safety restrictions.

## 15. Configuration of notification and escalation rules

Notification and event management settings must integrate with DM-015.

Examples:

- Notification categories.
- Warning thresholds.
- Escalation delays.
- Reminder intervals.
- Responsible recipients.
- Acknowledgement requirements.
- Delivery retry policies.

Configuration must distinguish mandatory operational alerts from optional personal notifications.

A user preference must not disable a critical company safety or system warning.

Changes to escalation rules must be versioned so that historical events retain the rules that applied when they occurred.

---

**End of Part 2 of 4**

**Document:** DM-017 — System Configuration, Reference Data and Business Rules Data Model  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved
# Part 3 — Configuration Administration, Approval, Security and Synchronisation

## 16. Configuration administration

The system must provide a controlled interface for authorised users to manage company configuration and reference data.

Configuration administration should be centralised rather than scattered across unrelated module settings.

The interface should allow authorised users to:

- View current configuration.
- Search and filter configuration items.
- View applicable scope.
- Review effective dates.
- Prepare proposed changes.
- Compare old and new values.
- Submit changes for approval where required.
- Activate approved changes.
- Review historical versions.
- Identify upcoming changes.
- Identify configuration conflicts.

The interface must clearly distinguish active, inactive, pending, expired and future-dated settings.

### 16.1 Configuration administration roles

Configuration authority must follow DM-016.

The system must distinguish:

- Business configuration authority.
- Technical configuration authority.
- Reference data maintenance authority.
- Approval authority.
- Read-only review access.

A technical administrator must not automatically receive unrestricted authority to change business policies.

Likewise, a business administrator must not automatically receive access to server credentials, encryption keys or infrastructure configuration.

### 16.2 General Manager authority

Both General Managers must have the necessary company-wide authority to manage approved business configuration.

This includes:

- Company-wide operational rules.
- Camp and site settings.
- Approval limits.
- Operational categories.
- Business thresholds.
- Employee and payroll policy settings within their authority.
- Project and departmental configuration.

Both General Managers must be able to review changes and their history.

### 16.3 Delegated configuration maintenance

Selected staff may be authorised to maintain limited reference data or operational settings.

For example:

- An accountant may maintain authorised financial reference data.
- A storekeeper may maintain permitted stock classifications.
- A workshop mechanic may suggest additional maintenance categories.
- A Team Clerk may propose corrections to operational reference information.

Where a user lacks approval authority, their proposed change must remain pending until approved.

## 17. Configuration change workflow

Changes to configuration must follow a controlled process appropriate to their importance.

A proposed workflow is:

1. An authorised user creates a change proposal.
2. The system validates the proposed value.
3. The system identifies affected modules and scopes where possible.
4. Required approval is obtained.
5. The change is scheduled or activated.
6. The previous value is retained in history.
7. Relevant users or modules are notified where necessary.
8. The change is available to synchronised devices.
9. The system records the outcome.

Not every change requires a separate approval process.

Routine reference data maintenance may be performed directly by authorised users, while sensitive changes require additional approval.

### 17.1 Change proposal entity

Suggested fields:

- Change proposal ID.
- Configuration item or business rule ID.
- Proposed previous value.
- Proposed new value.
- Proposed scope.
- Requested effective date.
- Reason for change.
- Requested by.
- Request timestamp.
- Approval status.
- Approved or rejected by.
- Approval timestamp.
- Activation status.
- Resulting configuration version.

### 17.2 Approval status

Possible statuses include:

- Draft.
- Submitted.
- Pending approval.
- Approved.
- Rejected.
- Scheduled.
- Active.
- Cancelled.
- Superseded.

The exact workflow may vary according to the configuration category.

### 17.3 Emergency changes

The system must support urgent changes where operational safety or continuity requires immediate action.

An emergency change must still record:

- Who made the change.
- What changed.
- Why it was necessary.
- When it became effective.
- Whether retrospective review is required.

Emergency procedures must not become a routine method of bypassing approval controls.

## 18. Configuration impact assessment

Before activating an important configuration change, the system should identify which modules, records or processes may be affected.

Examples:

- A pay-rate change may affect future payroll calculations.
- A working schedule change may affect future attendance calculations.
- A stock threshold change may alter warning generation.
- A permission-related configuration change may affect access to operational records.
- A notification change may affect escalation behaviour.

The system should identify:

- Affected modules.
- Affected sites or camps.
- Affected users or roles.
- Pending transactions.
- Future scheduled operations.
- Historical records that must remain unchanged.

Where the system cannot reliably determine the impact, it must clearly indicate that the impact is unknown or requires manual review.

## 19. Configuration security and auditability

Configuration records are part of the company's operational control system.

Their integrity must be protected.

The system must record:

- Configuration creation.
- Value changes.
- Scope changes.
- Activation and deactivation.
- Approval and rejection.
- Changes to effective dates.
- Changes to validation rules.
- Changes to configuration permissions.
- Attempts to perform unauthorised changes.

Audit records must identify the responsible account and timestamp.

Where offline changes are permitted, the originating device and synchronisation history must also be retained.

Historical audit records must not be silently overwritten or deleted through ordinary configuration interfaces.

### 19.1 Sensitive configuration

Certain settings require additional protection.

Examples:

- Payroll rates and contribution settings.
- Financial approval limits.
- Medical access restrictions.
- Security and emergency procedures.
- Account and permission policies.
- Encryption and recovery settings.
- Backup and restoration configuration.

Access must be limited to authorised roles.

Sensitive values must not be exposed unnecessarily in ordinary reports, notifications or user interfaces.

### 19.2 Configuration integrity

The system must prevent invalid or unauthorised configuration from becoming active.

Controls should include:

- Data validation.
- Permission checks.
- Approval requirements.
- Version control.
- Effective-date checks.
- Conflict detection.
- Audit logging.
- Protected system defaults.

Where configuration corruption or inconsistency is detected, the system must report it rather than silently applying an arbitrary value.

## 20. Offline configuration and synchronisation

The application must remain operational when devices are disconnected from the central server.

Authorised devices may retain locally available configuration copies.

The synchronisation model must ensure that devices use the correct configuration version.

### 20.1 Local configuration copies

A device may retain:

- Company configuration required for its assigned functions.
- Relevant camp and site settings.
- Applicable reference data.
- Active business rules required for offline work.
- Relevant effective-dated future changes.

Devices must not automatically receive configuration they are not authorised to access.

### 20.2 Configuration version identification

Each published configuration version must have a unique identifier.

Devices should be able to identify:

- Their current configuration version.
- The latest available company version.
- Pending updates.
- Failed synchronisation.
- Conflicting changes.

The system should make it clear when a device is operating with an older configuration version.

### 20.3 Changes made while offline

Ordinary users should not be permitted to change protected company-wide rules simply because they are offline.

Where authorised offline configuration changes are explicitly supported, they must be recorded as pending changes with their originating user, device and timestamp.

They must not automatically overwrite the central configuration when synchronisation resumes.

The central system must validate and approve the change according to its authority requirements.

### 20.4 Configuration conflict handling

If two devices or administrators submit conflicting changes, the system must not silently apply the last received value.

It must preserve both submissions and identify the conflict for authorised resolution.

### 20.5 Effective dates during disconnection

Devices must be able to apply previously synchronised, approved and future-dated configuration when their effective date arrives, even if temporarily offline.

The system must retain the configuration version and effective date used by each offline operation.

If a device has missed a critical configuration update, it must identify the limitation and apply the relevant safety or operational restrictions defined for that situation.

---

**End of Part 3 of 4**

**Document:** DM-017 — System Configuration, Reference Data and Business Rules Data Model  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved
# Part 4 — Data Relationships, Governance and Implementation Requirements

## 21. Relationships with other data models

The configuration and reference data framework must serve as a common foundation for the other Camp Operations Manager data models.

It must not create duplicate operational records or replace the specialised data structures owned by individual modules.

The following relationships are required.

### 21.1 Core data model — DM-001

The configuration framework must use the common company, site, camp, department and project identity structures established in DM-001.

Configuration records must reference the appropriate organisational entities.

Company-wide defaults and lower-level overrides must remain distinguishable.

### 21.2 Employee and employment — DM-002

Employee records must reference centralised employee positions, categories, employment classifications and applicable configuration.

Employment conditions and rates must retain their effective dates and historical versions.

Configuration changes must not erase historical employment information.

### 21.3 Projects and work assignments — DM-003

Project records must reference centrally maintained project statuses, priorities, categories and applicable business rules.

Project-specific configuration must remain within the authority granted by company policy.

### 21.4 Machinery and maintenance — DM-004

Machinery records must reference centrally maintained machinery types, categories, inspection classifications and maintenance reference data.

Maintenance procedures and operational thresholds may use configurable rules.

### 21.5 Inventory and warehouse — DM-005

Stock records must reference central stock categories, units of measurement and applicable inventory thresholds.

Stock warning rules must be configurable without changing the underlying stock transaction history.

### 21.6 Purchasing and suppliers — DM-006

Purchasing must use centrally maintained purchasing categories, approval rules, supplier classifications and delivery reference data.

Approval requirements must remain consistent with the company's delegated authority structure.

### 21.7 Kitchen and food — DM-007

Kitchen configuration may include food categories, standard quantities, meal classifications, dietary reference data and applicable camp settings.

The configuration framework must not replace the operational food request, purchasing or delivery records.

### 21.8 Health, safety and incidents — DM-008

Safety-related reference data and procedures must use controlled categories and classifications.

Mandatory safety restrictions must not be overridden by ordinary local configuration.

Changes to safety rules must be traceable and appropriately authorised.

### 21.9 Facilities and camp infrastructure — DM-009

Facilities configuration may include infrastructure categories, inspection classifications, maintenance thresholds and site-specific reference data.

### 21.10 Communications and reporting — DM-010

Communication categories, report types, templates, priorities and reporting requirements should use shared configuration and reference data where appropriate.

Report configuration must respect the permissions and information restrictions established elsewhere in the system.

### 21.11 Financial management — DM-011

Financial configuration must support currencies, account classifications, cost centres, financial categories, allocation rules and approval limits.

Financial values and accounting rules must be effective-dated and protected from unauthorised modification.

The final accounting structure remains subject to review and approval by the company's accountant.

### 21.12 Productive operations — DM-012

Productive modules must be able to define and maintain their own specialised configuration while using the common configuration infrastructure.

For example, a rice farming application may require configurable:

- Crop types and varieties.
- Land preparation categories.
- Planting methods.
- Irrigation classifications.
- Fertiliser categories.
- Harvesting methods.
- Production units.
- Yield classifications.

These must be introduced as productive-module reference data rather than hardcoded into the common foundation.

### 21.13 Production traceability and quality — DM-013

Production stages, quality classifications, inspection criteria and traceability categories must use controlled reference data.

Historical production records must retain the classifications and rule versions applicable when the activity occurred.

### 21.14 Documents and records — DM-014

Document categories, record classifications, retention settings and applicable document rules must use controlled configuration.

Configuration changes must not silently remove or alter existing records.

### 21.15 Notifications and events — DM-015

Notification thresholds, event categories, escalation rules and reminder settings must be linked to the configuration framework.

Historical events must retain the applicable rule versions.

### 21.16 User accounts and permissions — DM-016

Configuration administration must respect the identity, role and permission structures defined in DM-016.

The configuration framework must not independently create a competing permission system.

### 21.17 Training, competency and authorisations — DM-018

Training and competency configuration may include skill categories, qualification types, training classifications, assessment methods, authorisation categories, validity periods and expiry rules. Historical assessments and authorisation decisions must retain the reference values and rule versions applicable when they were recorded.

### 21.18 Workforce planning — DM-019

Workforce configuration may include resource categories, availability statuses, planning periods, allocation statuses, transfer types, split-day rules, competency-match classifications, shortage categories and delegated allocation limits. These rules must not override management authority or create automatic workforce allocations.

### 21.19 Operational scheduling — DM-020

Scheduling configuration may include operational plan types, stage and activity categories, task categories, task statuses, priorities, dependency types, completion and verification states, delay categories and approved scheduling rules. Historical plans and tasks must retain the rule versions applicable at the time.

### 21.20 Transport and fleet operations — DM-021

Transport configuration may include vehicle categories, journey types, request priorities, journey statuses, delay categories, approval thresholds and configurable scheduling constraints. Transport rules must remain consistent with vehicle restrictions and driver authorisations.

### 21.21 Accommodation and residential facilities — DM-022

Accommodation configuration may include accommodation categories, occupancy statuses, allocation priorities, reservation types, occupancy limits, inspection classifications and service-status values. Configuration must not override authorised occupancy restrictions or erase historical occupancy records.

## 22. Configuration governance

The company must retain clear authority over its configuration and reference data.

The following principles apply:

- Both General Managers retain the necessary company-wide business configuration authority.
- Technical administration remains distinct from business management authority.
- Delegated maintenance must be explicitly defined.
- Sensitive changes must require appropriate approval.
- Configuration changes must be recorded and reviewable.
- No individual module may independently redefine a company-wide rule.
- Mandatory safety, legal and security restrictions must remain protected.
- Configuration must remain under company control and be transferable with the system.

The company must be able to understand and maintain its configuration without depending permanently on the original software developer.

## 23. Configuration export, backup and recovery

Configuration is essential company data and must be included in the normal backup and recovery arrangements.

Backups must preserve:

- Current configuration.
- Historical configuration versions.
- Reference data.
- Business rule definitions.
- Approval history.
- Configuration audit records.
- Scope and relationship information.

The system should support controlled export of configuration for review, migration, disaster recovery and development testing.

Exports must not expose sensitive technical values, credentials or encryption material.

A restored system must preserve configuration integrity and must not accidentally reactivate expired, cancelled or superseded settings.

Development and test environments must use controlled configuration and fictitious operational data.

Production configuration must not be changed merely because a development or test environment has different requirements.

## 24. Reporting and monitoring

The system should provide configuration monitoring and review capabilities.

Authorised administrators should be able to identify:

- Recently changed configuration.
- Changes awaiting approval.
- Upcoming effective-date changes.
- Expired settings.
- Inactive reference values still used by historical records.
- Configuration conflicts.
- Invalid or incomplete settings.
- Devices operating with outdated configuration.
- Failed configuration synchronisation.
- Changes requiring review.

Important configuration changes should be visible to both General Managers.

The system should distinguish ordinary configuration maintenance from changes that may materially affect company operations, financial calculations, safety or access rights.

## 25. Implementation requirements

The implementation must follow these principles:

1. Establish a common configuration service used by all application platforms.
2. Store configuration in the central company database.
3. Support effective-dated and versioned configuration.
4. Maintain historical values and audit records.
5. Support company-wide defaults and authorised lower-level settings.
6. Provide controlled reference data management.
7. Validate configuration before activation.
8. Enforce permissions and approval requirements.
9. Support offline configuration copies and safe synchronisation.
10. Prevent silent overwrites and uncontrolled rule conflicts.
11. Preserve historical calculations and operational records.
12. Support future modules without requiring redesign of the common configuration architecture.
13. Keep technical settings separate from business rules.
14. Provide clear administration, review, backup and recovery procedures.

The final database structure, configuration service, validation mechanisms and user interfaces will be determined during technical design.

## 26. Open design matters

The following matters require further technical design or management confirmation:

- Final configuration database structure and storage format.
- Exact precedence rules for company, site, camp, department and project settings.
- Which configuration categories require one-person approval or additional review.
- Which reference lists may be extended by delegated staff.
- Whether certain configuration changes require a second authorised approver.
- Detailed configuration migration and rollback procedures.
- How configuration versions are distributed to devices with prolonged disconnection.
- Which configuration changes require devices to stop using an outdated rule.
- Final configuration administration interface and reporting design.

These matters should be resolved before implementation of the affected functionality.

## 27. Completion criteria

The configuration and reference data model will be considered sufficiently defined for technical design when:

- Configurable settings are clearly separated from application code.
- Business rules have identifiable owners and scopes.
- Effective dates and historical versions are supported.
- Reference data is reusable across modules.
- Configuration permissions and approval controls are defined.
- Offline configuration and synchronisation are addressed.
- Historical records retain the rules and classifications applicable at the time.
- Backup, recovery and audit requirements are covered.
- Future productive modules can extend the configuration framework without redesigning the common foundation.

---

**End of Part 4 of 4**

**Document:** DM-017 — System Configuration, Reference Data and Business Rules Data Model  
**Document ID:** DM-017  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Completion:** All four parts drafted; subject to future technical review and formal approval.


---

# Implementation Addendum — First Reference Data Foundation (30 November 2026)

**Status:** Initial company-scoped reference category and versioned-value foundation implemented. This addendum records the current technical boundary; it does not constitute formal approval of the full DM-017 model.

## Implemented

- Company-owned reference categories with a stable code, name, description, owning module, custom-value policy, hierarchy flag and active state.
- Stable reference-item identities with company/category-scoped unique codes.
- Append-only reference-item versions containing display name, description, optional parent, effective date, active state, change reason, version number, actor and recorded timestamp.
- As-of-date lookup so future-dated versions do not replace the value currently in force.
- Company-safe composite foreign keys for category, item, parent and actor relationships.
- Same-category hierarchy enforcement, cycle prevention and protection against retiring a parent while active child values remain.
- Separate read/manage permissions and audit events for category, item and version changes.
- Historical versions remain readable. The API provides no update or delete operation for reference items or their versions.

## Deliberate implementation boundaries

1. The first implementation is company-scoped. Global system-owned reference categories and cross-company inheritance are not yet implemented.
2. Reference item codes are stable identifiers and are not edited after creation. A change in wording or status creates a new effective-dated version.
3. New versions must have an effective date later than the previous version. Backdated corrections require a separately designed correction process and are not silently accepted.
4. Hierarchy is optional per category. Parent and child values must belong to the same company and category.
5. A category with custom values disabled cannot receive new values through the ordinary company API. System-seeded values will require a controlled migration/seed path.
6. Stable lifecycle state machines, such as project status and task status, remain owned by their operational modules. They are not converted into editable reference lists merely for uniformity.
7. Existing domain entities such as Position, CompetencyDefinition and AuthorisationDefinition remain authoritative entities. The reference framework must not create duplicate employee positions, competencies or authorisations.
8. The generic configuration-item and business-rule engine, site/department/project overrides, approval workflows, user preferences and offline configuration distribution remain unimplemented. No executable or arbitrary user-supplied business rules are stored or evaluated.

## Implementation references

- Backend model: `app/models/reference_data.py`
- API: `app/api/reference_data.py`
- Schemas: `app/schemas/reference_data.py`
- Migration: `76351f709538_add_versioned_company_reference_data.py`
- API permissions: `reference_data.read`, `reference_data.manage`

The reference-data foundation is therefore a partial implementation of DM-017, not completion of the full configuration model.
