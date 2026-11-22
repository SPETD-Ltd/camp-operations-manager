
# Camp Operations Manager
## Project README

**Project status:** Architecture consolidation  
**Document status:** Initial working document  
**Version:** 0.1  
**Date:** 22 November 2026

---

## 1. Project purpose

Camp Operations Manager is a company-wide operational management system designed to help management coordinate, monitor and control the company's activities across multiple camps, projects, departments and operational areas.

The system will provide a shared platform for operational information, workforce management, machinery, maintenance, inventory, communications, reporting and management decisions.

Its primary purpose is to give management a clear and reliable picture of what is happening throughout the company, identify problems early and make informed decisions.

## 2. Core principles

The system will be designed around the following principles:

- One company-wide operational platform.
- One central authoritative company database.
- Complete synchronised local database replicas for both General Managers.
- Offline-first operation.
- Reliable synchronisation and conflict handling.
- Shared business rules across all supported platforms.
- Centralised employee, project, machinery and other core records.
- Role-based access and delegated authority.
- Complete history and accountability for important actions.
- Simple, practical interfaces suited to actual working conditions.
- Consistent design across all modules and platforms.
- Expandability without unnecessary duplication or complexity.

## 3. Supported platforms

The intended system will support:

- Linux desktop.
- macOS desktop.
- Android phones and tablets.
- Web browsers.

The architecture must accommodate the different capabilities and requirements of these platforms while maintaining one coherent application and shared business logic.

## 4. Operational modules

The initial operational system is planned to include:

1. Employees, attendance and payroll.
2. Camps, departments and workforce management.
3. Projects and operational planning.
4. Machinery, operators and equipment allocation.
5. Workshop, maintenance and vehicle servicing.
6. Inventory, warehouse and consumables.
7. Purchasing and deliveries.
8. Kitchen and food inventory.
9. Safety, incidents and emergency management.
10. Facilities and infrastructure.
11. Contractors and specialist operators.
12. Communications and management instructions.
13. Operational reports and documentation.
14. General Management dashboards.
15. Specialist role dashboards.

Full accounting and financial management will be developed as a later module.

## 5. User experience

The application must be practical for people with different levels of literacy, language ability and technical experience.

Design requirements include:

- Consistent visual design and colour scheme.
- Dark green, black, white and muted reddish accents.
- Large, clear controls.
- Picture-led interfaces for operational staff.
- Solomon Islands Pijin and English language support.
- Chinese and English support where required.
- Voice input and reporting where useful.
- Simple navigation and minimal unnecessary typing.
- Detailed information accessible directly from dashboard summaries.

The mechanics' interface may be more text-oriented because the workshop team is comfortable working with written information.

## 6. Infrastructure and security

The working architecture will include:

- A company-controlled central server.
- PostgreSQL as the current database candidate, subject to technical validation.
- Secure private network access.
- Complete local management replicas.
- Offline operation and synchronisation.
- Encrypted storage and communications.
- Local and remote versioned backups.
- Tested recovery procedures.
- Audited access and administrative actions.

The system must not depend on public exposure of the central server.

## 7. Development philosophy

Development will proceed progressively.

The architecture and shared foundations must be established before application implementation begins.

The existing attendance and payroll tools must remain operational until the new system has been completed, tested, validated and accepted.

Field testing will be used to validate actual workflows. Operational practices must not be distorted simply to accommodate poorly designed software.

## 8. Scope boundaries

The initial system will concentrate on operational management.

The following remain outside the initial operational scope:

- Full accounting and financial management.
- General ledger and double-entry accounting.
- Accounts payable and receivable.
- Bank reconciliation.
- Profit and loss and balance sheet reporting.
- Logging production and forestry production records.
- Full integration with specialist machinery telematics.
- Advanced employee self-service.

The architecture should allow appropriate future integration without requiring fundamental redesign.

## 9. Project documentation

The project documentation is organised into the following areas:

| Directory | Purpose |
|---|---|
| 00_Project_Control | Requirements, decisions, progress and open questions |
| 01_Architecture | Overall system and infrastructure design |
| 02_Data_Model | Shared database and information structure |
| 03_Modules | Individual operational module specifications |
| 04_User_Experience | Interface, dashboards, forms and languages |
| 05_Reports_and_Manuals | Reports and user documentation |
| 06_Testing_and_Field_Validation | Testing and operational feedback |
| 07_Implementation | Future application development |
| 08_References | Technical and supporting references |
| 99_Archive | Superseded documents and historical material |

## 10. Project governance

This is a working architecture document, not a declaration that all technical decisions have been finalised.

Requirements, confirmed decisions, proposals and outstanding questions must be recorded separately.

The architecture will be reviewed for consistency and completeness before implementation.

Changes discovered through field testing must be documented and incorporated where appropriate.

The final system must be maintainable, properly documented and transferable to future company management and technical administrators.

---

**End of README — Version 0.1**
