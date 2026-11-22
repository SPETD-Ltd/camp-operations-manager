# Camp Operations Manager
# System Architecture Overview

**Document ID:** ARC-001  
**Version:** 0.1  
**Status:** Initial working architecture  
**Created:** 22 November 2026  
**Approval status:** Not yet formally approved

---

## 1. Purpose

This document establishes the overall technical and structural direction for Camp Operations Manager.

It describes how the major parts of the system will work together and establishes the foundation for more detailed architecture documents.

It will guide the design of:

- Deployment and infrastructure.
- Database architecture.
- Security and access control.
- Offline operation and synchronisation.
- Shared company data.
- Application platforms.
- Integrations.
- Backup and disaster recovery.

This is an architectural working document. It does not mean that every technical component has been selected, implemented or tested.

## 2. System vision

Camp Operations Manager will be one integrated company-wide operational management platform.

It will support the company's activities across multiple camps, projects, departments and operational areas.

It must operate as one coherent system rather than a collection of independent applications.

The system will provide shared:

- Company records and operational data.
- Employee and contractor identities.
- Business rules and calculations.
- Permissions and access control.
- Project and workforce information.
- Machinery and maintenance records.
- Inventory and warehouse records.
- Communications and management instructions.
- Reporting and management dashboards.
- Synchronisation and audit history.

The system must remain useful in locations with intermittent internet access and unreliable power.

Its architecture must accommodate company growth without requiring a fundamental redesign.

## 3. Architectural principles

The following principles guide all subsequent design decisions.

### 3.1 One company-wide system

The company is one organisation operating across multiple camps and areas.

Camps are physical and operational locations, not separate companies or independent databases.

The system must support both camp-specific and company-wide information.

### 3.2 One authoritative company database

The system will have a central authoritative company database.

All company-wide records will belong to one coherent data environment.

The central database is the authoritative source for synchronisation and reconciliation.

Local replicas must not become unrelated or independently managed databases.

### 3.3 Complete management replicas

Both General Managers must have complete local database replicas on their own computers:

- The user's Linux computer.
- Kyle's macOS computer.

Both must be able to access the full company database within their authorised management role, including when disconnected from the server.

A dashboard or selective management summary is not a substitute for a complete database replica.

The exact treatment of large attachments remains a separate design question.

### 3.4 Offline-first operation

The system must remain useful when:

- Starlink is unavailable.
- A camp network is disconnected.
- The central server is temporarily unavailable.
- A handheld device is outside network coverage.
- A user is working in a remote operational area.

Changes must be saved locally and synchronised when connectivity returns.

No user should be led to believe that a change has reached the central database when it has only been saved locally.

### 3.5 Shared business logic

Business rules must be implemented consistently.

Payroll calculations, permissions, approval rules, stock controls and other important business logic must not be independently recreated in each application.

All platforms must follow the same rules.

### 3.6 Controlled authority

The software must reflect the company's actual management and operational responsibilities.

It must not give a user additional authority simply because their device or application can technically perform an action.

Permissions, delegations and approvals must be enforced consistently.

### 3.7 Auditability

Important actions must have an identifiable history.

The system must preserve relevant information about:

- Who performed an action.
- What was changed.
- When it happened.
- Which device or application submitted it.
- Whether it was synchronised.
- Who approved or reviewed it, where applicable.

Original approved records must not be silently overwritten.

### 3.8 Maintainability and transferability

The system must be maintainable by competent future technical staff.

Documentation, source code, database migrations, configuration, backups and recovery procedures must not depend exclusively on the original developer or project owner.

## 4. Overall logical architecture

The intended architecture consists of several cooperating layers.

| Layer | Responsibility |
|---|---|
| User applications | Interfaces for management and operational staff |
| Local data layer | Local databases, caches and queued changes |
| Synchronisation layer | Transfers changes and handles conflicts |
| Backend services | Shared business rules, permissions and application services |
| Central database | Authoritative company records |
| Document and media storage | Photographs, recordings and attachments |
| Integration layer | Controlled connections to external systems |
| Administration and monitoring | System health, backups, access and recovery |

These are logical responsibilities. They do not necessarily require separate physical computers or independent software products.

The detailed deployment arrangement will be defined in the infrastructure documentation.

## 5. Application platforms

The system must support four application environments.

### 5.1 Linux desktop

The Linux desktop application is a first-class platform.

It must support:

- Management dashboards.
- Employee and payroll administration.
- Project and workforce management.
- Machinery and workshop management.
- Inventory and purchasing workflows.
- Reports and administration.
- Offline access to the local management database.

The architecture must avoid unnecessary dependence on one Linux distribution.

Target compatibility includes Arch-based systems, Rocky Linux, Fedora, Debian and Ubuntu, subject to testing and packaging validation.

### 5.2 macOS desktop

macOS is also a first-class management platform.

Kyle must have the same company-wide management capabilities and complete local database replica as the other General Manager.

The macOS application must not be treated as a reduced companion application.

Packaging, updates, permissions, encryption and application signing or notarisation must be addressed.

### 5.3 Android

Android applications will support operational work in camps and remote areas.

Expected users include:

- Team Clerks.
- Team Leaders.
- Mechanics.
- Storekeepers.
- Cooks.
- Other authorised operational staff.

The interface must be designed around practical field conditions:

- Touch operation.
- Large controls.
- Short labels.
- Pictures and visual guidance.
- Voice reporting.
- Pijin and English.
- Chinese and English for relevant purchasing workflows.
- Local storage when disconnected.
- Reliable synchronisation when connectivity returns.

Android devices will not automatically receive unrestricted copies of the entire company database.

They will receive the information and local working data required for their authorised responsibilities.

### 5.4 Web application

The web application will provide access through supported browsers.

It must use the same backend services, business rules and permission model as the desktop and Android applications.

Its precise offline capabilities remain to be designed and tested.

The web application must not become a separate system with different business rules.

## 6. Central server and services

The central server will host the authoritative backend services and company database.

Its responsibilities are expected to include:

- Database access and management.
- Business logic and validation.
- User authentication and authorisation.
- Synchronisation coordination.
- Company-wide reporting services.
- Document and media management.
- Integration services.
- Audit records.
- Backup coordination.
- System health monitoring.

The initial server may run on the user's laptop.

A dedicated company server laptop is a possible later arrangement.

The architecture must allow migration to dedicated hardware without redesigning the application or losing company data.

### 6.1 Server operating system

Rocky Linux is the current preferred candidate for the production server operating system.

This is a working preference, not a final installation decision.

The choice must be validated against hardware support, maintenance, security updates, database support and long-term administration.

### 6.2 Database technology

PostgreSQL is the current preferred database candidate.

It must be evaluated for:

- Transaction reliability.
- Data integrity.
- Concurrent users.
- Growth and performance.
- Backup and recovery.
- Replication and synchronisation support.
- Long-term maintenance.

The final database choice remains open.

### 6.3 Backend technology

Python is the current backend development candidate.

The final framework, service structure and API design remain open.

The backend must provide a controlled interface to company data rather than allowing each client application to implement its own independent database rules.

## 7. Local data and synchronisation

### 7.1 Management computers

Each General Manager's computer must maintain a complete local database replica.

The local database must support authorised offline access and local work.

Changes made while disconnected must be recorded locally and queued for synchronisation.

The system must clearly distinguish:

- Saved locally.
- Waiting to synchronise.
- Synchronisation in progress.
- Successfully synchronised.
- Synchronisation failed.
- Conflict requiring review.

### 7.2 Operational devices

Operational devices will maintain local working data appropriate to their role.

Examples include:

- Assigned team and project information.
- Current management instructions.
- Attendance and workforce records relevant to the assigned work.
- Machinery information required for the task.
- Stock requests and issue records.
- Reports, photographs and voice recordings awaiting synchronisation.

Access must remain restricted to the user's authorised responsibilities.

### 7.3 Synchronisation sequence

The intended synchronisation process is:

1. A user performs an action.
2. The application validates the action against available rules and permissions.
3. The change is saved locally.
4. The change is placed in a synchronisation queue.
5. The device detects an available connection.
6. Changes are transmitted securely.
7. The central service validates and processes them.
8. The central database records accepted changes.
9. The device receives confirmation.
10. Relevant updates are distributed to other authorised devices.

Large media uploads should not prevent essential operational records from synchronising.

The system must support interrupted transfers and resume them without creating duplicate records.

### 7.4 Conflict handling

The system must detect conflicting changes.

It must not silently overwrite important information.

Different record types may require different conflict rules.

For example:

- Independent additions may be accepted together.
- Duplicate submissions may be recognised and prevented.
- Certain non-critical fields may support controlled automatic merging.
- Conflicting approvals, payroll records, stock adjustments or management decisions may require human review.

The original information and relevant change history must be retained.

Detailed conflict rules will be documented in the Offline and Synchronisation architecture.

### 7.5 Synchronisation priorities

The system should prioritise information according to operational importance.

The general order should be:

1. Essential operational records and management instructions.
2. Attendance, workforce and approval changes.
3. Machinery, safety and stock information.
4. Ordinary reports and messages.
5. Photographs, recordings and other large attachments.

This order may be adjusted according to the record type and operational circumstances.

A user must be able to see whether important information is still waiting to synchronise.

## 8. Shared data architecture

The company will have one coherent data model.

Core business records must be stored once and referenced by the relevant modules.

For example, an employee's identity must not be separately recreated in attendance, payroll, projects and machinery modules.

The shared data model will include, among other things:

- Company and organisational structure.
- Camps and operational locations.
- Employees and employment history.
- Contractors.
- Departments and responsibilities.
- Projects and work assignments.
- Machinery and vehicles.
- Maintenance and repair history.
- Inventory and stock movements.
- Purchasing and deliveries.
- Communications and instructions.
- Reports and attachments.
- Permissions and audit history.

Modules may maintain their own specialised records, but they must reference shared identities and common records.

### 8.1 Employee identity

Each employee must have one permanent internal identity.

Company ID remains an important business identifier but must not be the only technical identifier used by the database.

Employment periods, occupations, assignments and camp movements must be recorded separately from the permanent identity.

This prevents duplicate employee records when someone changes occupation, moves between camps or returns after an eligible period away.

### 8.2 Physical location and organisational structure

The data model must distinguish:

- Physical camp or site.
- Department or company function.
- Project or work area.
- Financial cost centre.
- Employee's main occupation.
- Temporary operational assignment.

These concepts must not be collapsed into one field.

### 8.3 Shared records and references

Other modules should refer to existing company records rather than creating duplicates.

For example:

- Payroll references the employee identity.
- Attendance references the employee and employment period.
- Projects reference employees, teams and locations.
- Machinery records reference machines and authorised operators.
- Maintenance records reference the machine, repair and responsible mechanic.
- Stock movements reference items, locations and recipients.
- Reports reference the relevant project, person or operational event.

The detailed entity relationships will be defined in the Data Model documentation.

## 9. Module architecture

The application will be organised into connected functional modules.

Initial operational modules include:

1. Employees and payroll.
2. Projects and workforce.
3. Machinery and workshop.
4. Inventory and warehouse.
5. Purchasing.
6. Kitchen and food.
7. Safety and incidents.
8. Facilities.
9. Communications and reports.
10. Management dashboards.

These modules are not independent applications.

They share the same identity model, database, permissions, business services and audit framework.

### 9.1 Shared services

Common services should be designed once and reused across modules.

Expected shared services include:

- User authentication.
- Role and permission management.
- Employee and contractor identity.
- Organisation and location management.
- File and attachment management.
- Notifications and acknowledgements.
- Audit history.
- Synchronisation.
- Search.
- Reporting and document generation.
- Configuration and reference data.

This avoids implementing slightly different versions of the same function in separate modules.

### 9.2 Module boundaries

Each module is responsible for its own business processes and specialised records.

However, modules must not independently redefine shared business rules.

For example, the machinery module may record an operator's assignment, but it must use the common employee identity and authorisation records.

The payroll module may calculate wages, but it must use the common employee, employment, attendance and pay-rate records.

### 9.3 Future financial management

Full financial management and accounting will be developed as a later extension.

The initial architecture must preserve the ability to introduce:

- General ledger.
- Double-entry accounting.
- Accounts payable and receivable.
- Bank reconciliation.
- Financial statements.
- Tax and statutory reporting.
- Financial period closing.
- Audit and financial controls.

Operational estimates must be distinguishable from verified financial transactions.

## 10. Security architecture

Security must be designed into the system from the beginning.

The intended approach includes:

- Private server access.
- No direct public exposure of the production database.
- Encrypted network connections.
- Individual user accounts.
- Role-based permissions.
- Additional restrictions for sensitive records.
- Secure local storage.
- Encrypted management computers.
- Device assignment and revocation.
- Audited administrative actions.
- Secure backup encryption and recovery.

### 10.1 Business authority and technical administration

General Manager business authority must remain distinct from Linux root or technical administrator privileges.

Only authorised management users may control sensitive company functions such as:

- Creating and disabling user accounts.
- Assigning roles and responsibilities.
- Granting access to sensitive information.
- Changing company-wide operational settings.
- Authorising sensitive administrative actions.
- Controlling security and recovery arrangements.

Technical support access must not automatically grant unrestricted access to confidential business or employee information.

### 10.2 Sensitive employee information

Medical information requires additional restrictions and audit controls.

Access must be limited according to the person's legitimate responsibilities.

Clinical records must not be exposed to ordinary management, payroll, accounting or technical support users.

General Managers may receive relevant work-related fitness information and restrictions without unrestricted access to clinical details.

### 10.3 Device security

Devices must have identifiable assignments and authorised users.

Lost or compromised devices must be capable of having access revoked.

Management computers must use full-disk encryption and appropriate account protection.

Detailed security rules will be documented separately.

## 11. Infrastructure and network environment

The company currently operates two camps with independent Starlink and Wi-Fi networks.

The camps are too far apart to rely on a single local wireless network.

The architecture must therefore support:

- Independent camp networks.
- Local operation during internet outages.
- Secure communication with the central server when available.
- Offline operation when the server cannot be reached.
- Reconnection and synchronisation without manual database copying.

### 11.1 Server connectivity

The server cannot rely on an Ethernet connection to a camp router.

The initial server connection is expected to use Wi-Fi.

A NAS may connect directly to the server through a separate Ethernet link for local backups.

This backup connection should remain isolated from ordinary camp network traffic.

### 11.2 Camp office network

A dedicated office Wi-Fi network is intended to allow operational devices to synchronise when returned to the office at the end of a shift.

Devices should be able to upload essential operational records first, followed by larger media files.

Synchronisation should be automatic where possible, with clear confirmation of pending and completed transfers.

### 11.3 Remote access

The server must not be exposed directly to the public internet.

Secure private remote access is the working direction.

The precise VPN or equivalent solution remains to be selected and validated.

### 11.4 Server migration

The architecture must allow migration from the initial laptop-based server to dedicated company hardware.

Application code, configuration, database storage and attachments should be organised so they can be transferred without rewriting the application.

The detailed network and server design belongs in the Deployment and Infrastructure document.

## 12. Backup and recovery architecture

Company data must be protected against:

- Hardware failure.
- Accidental deletion.
- Data corruption.
- Power interruption.
- Theft or loss of equipment.
- Failed synchronisation.
- Unauthorised access.
- Physical damage to the primary server.

### 12.1 Local backups

The working design includes a company-controlled NAS connected directly to the server.

The NAS should provide:

- Automatic backups.
- Versioned storage.
- Protection against accidental deletion and corruption.
- Database and attachment backups.
- Monitoring of backup success and failure.
- Recovery of earlier versions.

The NAS should use protected power so that short power interruptions do not immediately interrupt backup operations.

### 12.2 Off-site backups

Encrypted backups are intended to be transferred to a company-controlled NAS in Singapore using the available Starlink connection.

The transfer system must:

- Resume interrupted transfers.
- Avoid transferring unchanged data unnecessarily.
- Verify completed transfers.
- Preserve backup versions.
- Report failures and stale backups.
- Protect encryption keys separately from backup data.

Off-site storage must remain under company control and must not depend on the user's continued employment or ownership of personal equipment.

### 12.3 Recovery procedures

Recovery procedures must cover:

- Complete server failure.
- Database corruption.
- Accidental record deletion.
- NAS failure.
- Loss of a management computer.
- Loss of an operational device.
- Failed or incomplete synchronisation.

Restoration must be tested periodically.

A backup that has never been successfully restored must not be considered a proven recovery solution.

### 12.4 Backup monitoring

Important system warnings must remain visible until resolved.

Examples include:

- Backup failure.
- NAS unavailable.
- Remote backup becoming stale.
- Disk failure warnings.
- Database errors.
- Unexpected shutdown.
- Critical storage or temperature problems.

Routine warnings may be included in a daily system-health report.

Serious problems require immediate notification to authorised management.

## 13. Server availability and controlled failover

The intended architecture includes the possibility of temporarily operating from the user's laptop if the primary server becomes unavailable.

This is a controlled recovery arrangement, not permission for two independent writable servers to operate simultaneously.

### 13.1 Failover requirements

The system must:

- Detect or establish primary-server unavailability.
- Confirm that the original server is no longer accepting writes.
- Prevent simultaneous independent primary databases.
- Require an authorised promotion procedure.
- Preserve a record of the failover event.
- Restore the primary server safely.
- Reconcile changes made during the recovery period.

### 13.2 Split-brain prevention

Preventing split-brain operation is critical.

If two servers accept independent changes as though each were authoritative, company records could become inconsistent or contradictory.

The failover design must therefore include a reliable method of establishing which server is authorised to accept changes.

The exact mechanism remains a technical design decision.

## 14. Integrations

The system should support controlled integration with external services where practical.

Potential future integrations include:

- Existing financial and administrative web application.
- Machinery telematics.
- Digital fuel dispensing.
- External supplier or service systems.
- Future financial management and accounting.

### 14.1 Integration principles

Each integration must define:

- The source of authoritative information.
- Which data may be exchanged.
- Which system may modify each record.
- How errors are reported.
- How duplicate submissions are prevented.
- How interrupted transfers are resumed.
- How changes are audited.

Integration must avoid unnecessary duplicate data entry.

No external integration is assumed to be available until its interface, permissions and reliability have been verified.

### 14.2 Existing administrative application

The existing financial and administrative web application remains in use.

It currently supports administrative functions such as expense receipts and advance records.

The new system should investigate controlled integration or data exchange rather than automatically replacing or duplicating its functions.

The authoritative source for each type of record must be established before integration.

## 15. Reporting and management interfaces

Management dashboards and reports will use the same underlying company data.

The system should present:

- Company-wide operational status.
- Camp-specific status.
- Project progress.
- Workforce exceptions.
- Machinery availability.
- Safety concerns.
- Critical stock shortages.
- Outstanding management decisions.
- Significant deliveries and purchases.
- System health and backup warnings.

### 15.1 General Manager dashboards

Both General Managers must have access to the same company-wide management information and authority.

Dashboard personalisation may change presentation and preferences, but it must not silently change access to company information.

The dashboard should combine:

1. A compact company overview.
2. An attention and exception list.
3. Camp-specific operational summaries.
4. Detailed information accessible through links to the underlying records.

Critical warnings must not be hidden by personal dashboard preferences.

### 15.2 Operational dashboards

Other roles should receive interfaces appropriate to their actual responsibilities.

Examples include:

- Team Clerk work and instructions.
- Team Leader project and workforce information.
- Mechanics' machinery and repair overview.
- Storekeeper stock and issue information.
- Cooks' food stock and requests.

The interface should avoid presenting unnecessary information to operational users.

### 15.3 Reports and document generation

Reports should use a shared document-generation system across the supported platforms.

PDF reports should have a consistent visual design, normally using A4 paper.

They must support:

- Appropriate page numbering.
- Clear headings and references.
- Photographs and captions.
- Readable tables.
- Consistent margins and spacing.
- Sensible page breaks.
- Appropriate warnings and status indicators.

Issued reports must retain their original approved version and distribution history.

## 16. Monitoring and administration

The system must provide a central view of technical health.

Monitoring should include:

- Server availability.
- Database health.
- Disk and storage status.
- NAS connectivity.
- Local backup status.
- Remote backup status.
- Synchronisation failures.
- Device connectivity.
- Application errors.
- Security-related warnings.

Operational problems and technical system problems must be displayed separately.

### 16.1 Administrative responsibilities

Initially, the user will handle technical administration.

Kyle may gradually take on additional administrative responsibilities as appropriate.

The system must support a documented handover to future technical personnel.

### 16.2 Configuration management

Company configuration must be kept separate from application code.

Examples include:

- Company settings.
- Payroll rates and rules.
- Attendance schedules.
- Approval limits.
- Camp and location settings.
- Notification preferences.
- Integration credentials.

Changes to important settings must be controlled and audited.

The system should not require editing source code whenever an ordinary business setting changes.

## 17. Deployment and software maintenance

The application must have a controlled installation and update process.

The design should support:

- Reproducible application builds.
- Controlled dependencies.
- Versioned database migrations.
- Separate development and production environments.
- Documented configuration.
- Tested upgrades.
- Safe rollback or recovery procedures.
- Version compatibility between clients and server.

### 17.1 Development and test environment

Development and testing must use fictitious or sanitised data.

Real employee records, payroll information, credentials, encryption keys and confidential company documents must not be used in public repositories or ordinary test environments.

### 17.2 Supported platform maintenance

The maintenance plan must account for:

- Linux packaging and distribution differences.
- macOS packaging, signing and notarisation.
- Android application updates.
- Web application compatibility.
- Server operating system and database updates.

The company must be able to maintain the system without relying on a single individual's personal computer or online account.

## 18. Technology candidates and validation

The following are current candidates, not final approved selections.

| Component | Current candidate or direction | Status |
|---|---|---|
| Production server OS | Rocky Linux | Preferred candidate |
| Database | PostgreSQL | Preferred candidate |
| Backend | Python | Candidate |
| Cross-platform application | Flutter | Candidate |
| Desktop platforms | Linux and macOS | Required |
| Mobile platform | Android | Required |
| Browser access | Web application | Required |
| Local backups | Company-controlled NAS | Working direction |
| Off-site backups | Encrypted Singapore NAS | Working direction |
| Remote access | Private VPN-style access | Working direction |

Before final selection, each component must be evaluated for:

- Reliability.
- Security.
- Offline capability.
- Compatibility.
- Performance.
- Ease of maintenance.
- Long-term support.
- Licensing and operating costs.
- Availability of competent future technical support.

Technology selection must follow the operational and architectural requirements rather than dictate them.

## 19. Architecture decisions still requiring resolution

The following matters require additional design or validation.

1. Final database and backend technology selection.
2. Exact local database replication mechanism.
3. Attachment synchronisation and retention policy.
4. Conflict resolution rules by record type.
5. Server failover and split-brain prevention.
6. Final server hardware and deployment arrangement.
7. Private remote-access technology.
8. Backup retention and recovery objectives.
9. Detailed permission and encryption architecture.
10. Web application offline capabilities.
11. Application packaging and update mechanisms.
12. External integration interfaces.

These questions must be tracked in the Open Questions Register and transferred into the relevant detailed architecture documents.

## 20. Architecture development sequence

The detailed architecture work will proceed in the following order:

1. System Overview.
2. Deployment and Infrastructure.
3. Security and Access.
4. Offline and Synchronisation.
5. Shared Data Model.
6. Application and Module Boundaries.
7. Integrations.
8. Reporting and Document Generation.
9. Testing and Field Validation.
10. Implementation and Deployment Planning.

The order may be adjusted where dependencies require it.

## 21. Architecture acceptance criteria

The architecture will be ready for formal review when:

- All required application platforms are covered.
- The central database and management replicas are clearly defined.
- Offline operation and synchronisation are designed.
- Conflict handling and data integrity are addressed.
- Security and permissions are documented.
- Server and network arrangements are sufficiently detailed.
- Backup and disaster recovery are documented.
- Shared data and module boundaries are established.
- Major dependencies and risks are identified.
- Unresolved decisions are recorded.
- The design can support the company's expected growth.
- The architecture can be maintained and handed over to future personnel.

Formal approval must be recorded separately.

---

**End of System Architecture Overview — Version 0.1 Working Draft**

**Document ID:** ARC-001

**Save location:**

`01_Architecture/System_Overview/Architecture_Overview.md`

**Review note:** This document establishes the initial system-wide architecture. It consolidates established project requirements and working technical preferences, but does not constitute final approval of the technical stack or detailed implementation design. The next step is to review it against the Requirements Register, Decision Register and Open Questions Register before treating it as an approved architecture baseline.
