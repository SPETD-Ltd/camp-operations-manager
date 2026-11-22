# Camp Operations Manager
# Project Briefing for Kyle and Claude

**Document ID:** BRF-001  
**Version:** 0.1  
**Status:** Initial working draft — for technical and architectural review  
**Prepared:** 22 November 2026  
**Purpose:** Explain the business need, proposed platform, architectural direction and requested review.

---

# Part 1 — The Business Need and Project Mandate

## 1. Executive position

The company needs a purpose-built operational management platform in addition to its existing financial and administrative web application.

This is not a proposal to add a few screens to the existing application, redesign its dashboard or extend its current forms. It is a proposal to develop a coherent operational system designed around the actual requirements of a growing organisation.

The existing web application has an established role in the company's financial and administrative activities. Its continued usefulness should be assessed, and its relevant functions should be retained where appropriate.

However, it must not be assumed that it can serve as the company's comprehensive operational management platform.

The organisation's requirements extend far beyond financial administration. Management needs reliable, accessible and current information about people, projects, machinery, workforce allocation, inventory, purchasing, transport, safety, facilities, communications and eventually productive operations.

These functions need to work together through a shared information architecture rather than remain isolated administrative activities.

**The objective is to give the company proper operational control, reduce unnecessary administration and provide management with a clear picture of what is happening throughout the organisation.**

## 2. Why a separate operational platform is necessary

### 2.1 Operational management is not the same as financial administration

A financial application and an operational management platform serve different purposes.

Financial administration deals with financial records, expenses, receipts, advances and accounting-related processes.

Operational management must answer different questions:

- Which projects are active, delayed, suspended or completed?
- Who is assigned to each project or mission?
- What work has actually been completed?
- Which machinery is available, restricted or under repair?
- Which machines and operators are assigned where?
- What materials are available, where are they located and what has been issued?
- Which deliveries are expected, received or disputed?
- What instructions have been issued, acknowledged or completed?
- What safety issues require attention?
- What decisions are waiting for management?
- What needs immediate intervention?

These questions require connected operational records, workflows, permissions, alerts and reporting.

A system that primarily records financial transactions cannot automatically provide this operational picture.

The company therefore needs a dedicated platform designed to manage its operational activities.

### 2.2 The administrative burden is already excessive

The existing data-entry experience is a significant practical concern.

Entering and maintaining information for approximately 60 employees is already unnecessarily difficult. The company expects to grow substantially, potentially reaching around 300 employees.

The current administrative burden is therefore not a minor inconvenience. It is a warning that the existing approach will become increasingly difficult to sustain as the organisation expands.

The new platform must be designed to avoid this problem from the beginning.

It must provide:

- One shared employee identity and central employee record.
- Information entered once and reused by authorised modules.
- Consistent forms and sensible defaults.
- Validation that prevents avoidable errors.
- Efficient bulk operations where appropriate.
- Simple updates when employment details, positions, skills or authorisations change.
- Clear access to existing information without repeatedly searching or re-entering it.
- Automated generation of relevant records and reports.

The company should not have to maintain the same employee information independently in several places.

The principle is straightforward: **enter information once, maintain it at its authoritative source, and reuse it throughout the system.**

### 2.3 Management needs visibility, not more data-entry screens

A management system must make information understandable and actionable.

The current experience is difficult to use and does not provide the clarity and visibility required. Important information is difficult to locate and the presentation makes it unnecessarily difficult to see the overall situation.

This is not merely a cosmetic criticism.

Poor information presentation affects the ability to identify problems, compare situations, recognise priorities and make timely decisions.

The new platform must be designed so that management can quickly understand:

- The overall company situation.
- The status of each camp and project.
- Workforce availability and allocation.
- Machinery readiness and operational constraints.
- Material shortages and incoming deliveries.
- Outstanding instructions and decisions.
- Safety concerns and unresolved incidents.
- Delays, exceptions and matters requiring intervention.

Important information must be visible without requiring management to navigate through numerous unrelated screens.

Dashboards must be useful management instruments, not collections of decorative charts.

The interface must make the important information easy to find, read, understand and act upon.

### 2.4 The organisation requires connected workflows

Operational activities are interdependent.

For example, a project depends on workforce availability, suitable machinery, materials, transport and management decisions.

A machinery breakdown can affect a project schedule, operator allocation, workshop workload and material requirements.

A delivery can affect stock availability, purchasing records, project progress and expenditure.

These relationships must be represented in the system.

Information should be recorded once and linked to the relevant employees, projects, equipment, locations, requests and transactions.

The system must preserve the history of changes, approvals, assignments and decisions.

This will reduce repeated administrative work and provide a more reliable record of what happened, when it happened and who was responsible for each action.

## 3. The business case

Camp Operations Manager is intended to address five fundamental organisational needs:

1. **Operational control:** A coherent system for managing the company's day-to-day activities.
2. **Management visibility:** Reliable information presented clearly enough to support timely decisions.
3. **Administrative efficiency:** Less repeated data entry, fewer disconnected records and more useful automation.
4. **Scalability:** An architecture and user experience capable of supporting substantial organisational growth.
5. **Accountability and continuity:** Shared records, traceable decisions, controlled permissions and documentation that allows the company to maintain the platform over time.

The project should be evaluated against these outcomes, not simply by the number of modules or screens delivered.

A technically functioning application that remains difficult to use, requires excessive manual administration or fails to provide management with operational visibility will not meet the company's needs.

The platform must work for the people who actually use it, under the company's real working conditions.
# Part 2 — The Platform Vision and System Architecture

## 4. What we are actually proposing to build

Camp Operations Manager is intended to become the company's central operational information and management platform.

It must not be designed as a collection of independent applications, loosely connected modules or separate databases that happen to share a common menu.

The modules must form one coherent system, built around shared company data, consistent business rules, common security, unified navigation and connected workflows.

The distinction is fundamental.

A collection of individual modules can record isolated activities. A properly integrated management platform can show how those activities relate to one another, preserve their history and help management coordinate the organisation as a whole.

The platform must therefore be designed as a complete system from the beginning, even though its development and deployment will take place progressively.

### 4.1 One platform, one coherent information architecture

The system must have:

- One authoritative company-wide data architecture.
- Shared employee, project, location, equipment and other core records.
- Consistent identification of people, assets, projects and transactions.
- Common permissions and security rules.
- Consistent workflows for requests, approvals, instructions and decisions.
- A unified notification and alert mechanism.
- Shared document, photograph, audio and attachment management.
- Common reporting and PDF generation.
- Consistent user-interface components and navigation.
- A controlled synchronisation mechanism across devices and locations.
- A traceable history of important changes and decisions.

For example, an employee must not become a different person in the attendance module, the machinery module and the project module.

There must be one employee identity, maintained centrally and referenced wherever authorised.

The same principle applies to machinery, projects, suppliers, locations, stock items and other shared information.

Modules must use common records rather than create competing versions of the same information.

### 4.2 A common foundation before specialised applications

The project is structured around three broad layers.

**Layer 1 — Common operational foundation**

This is the foundation currently being documented.

It includes the shared capabilities required by the organisation regardless of the productive activity being undertaken:

- Company structure, camps, sites and locations.
- Employee identities and employment records.
- Skills, qualifications, competencies and authorisations.
- Attendance and workforce administration.
- Projects, work assignments and operational planning.
- Machinery, vehicles, workshop and maintenance.
- Inventory, warehouses, purchasing and deliveries.
- Transport and fleet operations.
- Facilities and infrastructure.
- Health, safety and incident management.
- Communications, instructions and reporting.
- Documents, records, photographs and attachments.
- User accounts, roles, permissions and audit history.
- Notifications, alerts and management dashboards.
- Offline operation, synchronisation, backup and recovery.

These capabilities must be designed as shared services and common data structures wherever appropriate.

They should not be independently reinvented for every new productive activity.

**Layer 2 — Productive applications**

On top of the common foundation, the platform will support specialised applications for the company's actual productive activities.

The first concrete productive application planned for the architecture is rice farming.

This will require its own operational concepts and workflows, including:

- Land and field management.
- Land preparation.
- Planting and crop establishment.
- Irrigation and water management.
- Crop maintenance and fertilisation.
- Machinery and labour requirements.
- Harvest planning and execution.
- Harvest quantities and yields.
- Production quality and traceability.
- Storage and post-harvest handling.
- Production progress and performance.

These specialised functions must use the common foundation rather than duplicate it.

For example, a tractor should remain a single identifiable asset in the machinery system, whether it is used for land preparation, transport or another activity.

Likewise, employees, operators, maintenance records, fuel consumption, inventory and purchasing should remain connected to their existing shared records.

The productive application should add the specialised information needed for its activity without creating a second operational system underneath it.

**Layer 3 — Financial and production management**

The longer-term objective includes connecting operational information with production performance and financial management.

This may eventually include:

- Production costs.
- Labour and machinery costs.
- Materials and consumables.
- Cost allocation.
- Budgeting and cost control.
- Production efficiency.
- Yield and quality analysis.
- Financial reporting.
- Management performance indicators.

However, the full financial management and accounting module is deliberately deferred.

We should not build a comprehensive accounting system before the productive workflows, operational data and financial responsibilities are properly understood.

The existing financial application must also be considered when defining the eventual financial architecture.

The three layers are related, but they should not be confused or developed indiscriminately.

## 5. The platform must be designed for the actual operating environment

This project is not being developed for an organisation with unlimited infrastructure, permanent connectivity or an unlimited IT budget.

It must operate reliably under practical field conditions.

### 5.1 Offline-first operation

The platform must not depend on continuous internet access to remain operational.

Field devices must be capable of working offline, recording changes locally and synchronising when a connection becomes available.

The architecture must account for:

- Interrupted internet connections.
- Unreliable or unavailable connectivity.
- Power interruptions.
- Devices moving between locations.
- Delayed synchronisation.
- Repeated or conflicting updates.
- Interrupted file transfers.
- Lost or damaged devices.

Synchronisation must be controlled and traceable.

The system must not silently overwrite records, lose changes or create duplicate transactions simply because two devices were offline at the same time.

Where conflicts cannot be resolved safely through defined rules, they must be presented for review.

### 5.2 Central services and local replicas

The proposed architecture includes a central company-controlled database and application services.

The two General Managers must each be able to maintain a complete local database replica on their own computers, allowing them to access the company's operational information when disconnected from the central server.

Other devices will receive the information appropriate to their roles and operational requirements.

The exact treatment of large photographs, audio recordings, videos and other attachments remains an architectural question. We must balance offline availability, storage capacity, synchronisation time and data protection.

The architecture must also consider controlled recovery or failover if the primary server becomes unavailable, without allowing two independent servers to accept conflicting changes as though both were authoritative.

### 5.3 Company-controlled infrastructure and data

The company must retain control of its operational information and the infrastructure needed to maintain it.

The design must address:

- Database ownership.
- Document and attachment storage.
- Local and remote backups.
- Encryption and recovery keys.
- Backup verification and restoration.
- Server administration.
- Application deployment and upgrades.
- Access control and security.
- Long-term maintenance and transfer of responsibility.

Cloud services may be useful where appropriate, but the system must not assume that essential company operations can only function through an external cloud service.

The company must be able to understand, maintain, back up and recover its own platform.

### 5.4 Cross-platform support

The intended platform must support the company's actual devices and working practices.

The target environments include:

- Linux desktop computers.
- macOS computers.
- Android phones and tablets.
- Web access where appropriate.

Linux compatibility must not be limited to one distribution. Deployment and packaging should be designed with practical compatibility across the intended Linux environments.

macOS must be treated as a first-class platform, not an afterthought.

The web interface must share the same underlying data, business rules, permissions and design principles as the other clients.

The precise technical implementation remains open to review.

## 6. User experience is a core system requirement

The platform will be used by people with very different responsibilities, technical abilities and language requirements.

A single complicated interface presented to everyone would be a design failure.

The system must provide clear, role-appropriate interfaces while retaining one consistent platform underneath.

Examples include:

- General Managers requiring company-wide visibility, priorities, decisions and exceptions.
- Team Leaders requiring project information, workforce coordination and technical reporting.
- Team Clerks requiring straightforward administrative workflows.
- Mechanics requiring technical machinery and maintenance records.
- Storekeepers requiring practical stock, issue and receipt workflows.
- Cooks requiring highly visual, simple food-request and delivery workflows.

Some users have limited literacy or limited English proficiency. The interface must accommodate this through carefully designed picture-led workflows, photographs, voice input and appropriate language support.

Pijin and English are essential. Chinese and English support is required for relevant purchasing workflows.

Translations, especially safety-related instructions, must be reviewed by competent human speakers. Voice transcription and translation must preserve the original recording and identify uncertainty rather than silently inventing meaning.

The interface must be readable, consistent and practical on the devices people actually use.

A technically sophisticated backend does not compensate for an interface that field personnel cannot understand or use reliably.

## 7. Management visibility must be built into the architecture

Management dashboards are not an optional presentation layer to be added at the end.

They are one of the principal reasons for building the platform.

The system must be able to bring together information from its different operational areas and present a useful company-wide picture.

The General Manager dashboard should provide a compact overview of the company and its camps, followed immediately by matters requiring attention.

Relevant information includes:

- Overall operational status.
- Active, delayed and suspended projects.
- Workforce availability and allocation.
- Machinery readiness and restrictions.
- Critical stock shortages.
- Incoming deliveries.
- Outstanding instructions and decisions.
- Significant safety concerns.
- Operational exceptions.
- Important system and synchronisation warnings.

Management must be able to move from an overview to the underlying records, photographs, reports, people, equipment and decision history.

The system must distinguish verified information from unverified reports, estimates, missing information and changes that have not yet synchronised.

A missing report must never be interpreted as proof that everything is fine.

Operational status and system health must also be presented separately. A healthy server does not mean that operations are healthy, and a failed synchronisation must not be hidden among ordinary operational alerts.

The objective is not to produce more dashboards. It is to give management a reliable understanding of the organisation and the ability to act on it.
# Part 3 — Existing Systems, Integration and Technical Responsibilities

## 8. Relationship with the existing financial web application

The company already has an established financial and administrative web application.

It has useful functions and existing records. It should not be dismissed or replaced without proper examination.

However, its existence does not remove the need for Camp Operations Manager.

The two systems have different primary responsibilities.

The existing application has an established financial and administrative role.

Camp Operations Manager is intended to provide the broader operational management capabilities described in this document.

We must avoid confusing the existence of an application that records certain company information with the existence of a complete operational management platform.

### 8.1 Preserve useful existing functionality

The existing financial application should be assessed on its actual capabilities.

Its useful financial and administrative workflows should be preserved where appropriate.

The objective is not to duplicate functions unnecessarily, discard useful existing records or create two competing systems for the same business process.

Equally, the new operational platform must not be restricted to the capabilities or structural limitations of the existing application.

It must be designed around the company's operational requirements.

### 8.2 Integration is desirable, but its method is not yet established

The intention is to exchange relevant information between Camp Operations Manager and the existing financial application wherever technically feasible and operationally justified.

This is important for avoiding repeated data entry and maintaining consistency between operational and financial records.

However, no particular integration method has been established or approved.

We have not yet confirmed which interfaces, APIs, export facilities, authentication mechanisms or other integration capabilities the existing application provides.

These must be examined rather than assumed.

Kyle and Claude should inspect the actual application, its available interfaces, relevant data structures and existing workflows before recommending an integration approach.

Potential approaches should be evaluated against reliability, security, maintainability, data ownership and the practical effort required.

### 8.3 One authoritative source for each category of information

Integration must not create competing records or conflicting sources of truth.

For each category of information, the architecture must establish which system is authoritative.

For example, employee identity and financial transaction records may need to be referenced across both systems, but that does not mean both systems should independently maintain competing versions of the same information.

The integration design must define:

- Which system creates each type of record.
- Which system maintains the authoritative version.
- Which information is exchanged.
- Which changes may be sent in either direction.
- How records are matched between systems.
- How errors and rejected updates are handled.
- How synchronisation is monitored and reconciled.
- How duplicate or conflicting records are prevented.
- How changes and corrections are audited.

The intention is to minimise duplicate entry, not to create a complicated integration project for its own sake.

### 8.4 No dependency on maintaining the existing application's codebase

Camp Operations Manager must be independently designed and maintainable.

Its architecture must not depend on modifying or extending the existing application's internal codebase.

If a reliable supported integration can be established, we should use it.

If the existing application cannot provide a suitable integration mechanism, the limitations and alternatives must be explained clearly.

The company should not be forced into maintaining an unfamiliar or difficult external codebase merely to make its operational platform function.

The new platform must remain a coherent and useful system in its own right.

### 8.5 Financial management remains deliberately deferred

The project does not currently propose replacing the existing financial application with a complete new accounting system.

Full financial management and accounting have deliberately been deferred until the operational and productive workflows are better understood.

The initial platform may need to provide operational information required for payroll preparation, purchasing, project costing and management reporting.

These functions must be designed with clear boundaries so that the operational platform does not prematurely become a second accounting system.

The eventual financial architecture should be based on a proper assessment of company requirements, existing functionality and the accountant's needs.

## 9. Technical architecture and technology selection

The project documentation establishes architectural requirements and working preferences, but not every technology decision has been finalised.

The technical design must be evaluated as a complete system.

Choosing a database, backend framework or user-interface toolkit in isolation is not sufficient.

The selected technologies must work together to satisfy the requirements for offline operation, synchronisation, local replicas, security, cross-platform support, maintainability and company-controlled infrastructure.

### 9.1 Technology decisions requiring technical validation

The following are candidates or working directions, not final approved decisions:

- PostgreSQL as the central relational database.
- Python for backend services and business logic.
- Flutter as a potential cross-platform client framework.
- Rocky Linux as a potential production server platform.

Kyle and Claude should assess these choices against the documented requirements.

Alternative technologies may be proposed where there is a demonstrable technical or operational advantage.

Recommendations must explain the implications for deployment, maintenance, security, licensing, performance, offline functionality and long-term support.

Technology should serve the architecture and the company, rather than dictate what the company can do.

### 9.2 A modular architecture, not disconnected applications

The platform should have clearly separated functional modules, but those modules must operate within one coherent architecture.

Modularity must not mean creating separate databases, inconsistent identities, unrelated permission systems or duplicated business rules.

The design should identify:

- Shared backend services.
- Common data models.
- Module boundaries and responsibilities.
- Interfaces between modules.
- Common authentication and authorisation.
- Shared document and attachment services.
- Event and notification handling.
- Reporting services.
- Synchronisation responsibilities.
- Audit and history mechanisms.

Each module should be independently understandable and maintainable, while remaining integrated with the common platform.

The architecture should also avoid unnecessary complexity. A distributed collection of microservices is not automatically better than a well-structured application with clear internal boundaries.

The appropriate design should be justified by actual requirements.

### 9.3 Security and data protection

Security must be built into the common foundation.

The design must include:

- Role-based permissions.
- Camp and project access restrictions where applicable.
- Protection of sensitive employee information.
- Separate access controls for medical records.
- Encryption of sensitive data and communications.
- Secure device registration and revocation.
- Protected authentication and recovery mechanisms.
- Audit history for sensitive access and important changes.
- Secure backup and restoration.
- Separation of development, testing and production environments.

Business management authority and technical system administration must be distinguished.

A person having management responsibility does not automatically require operating-system administrator privileges.

Likewise, technical support must not automatically grant unrestricted access to private company information.

### 9.4 Maintainability and continuity

The platform must be maintainable by the company after its initial development.

This is particularly important because the system is intended to remain useful through changes in personnel and management responsibilities.

The project must produce:

- Clear source code and architecture documentation.
- Reproducible development and build instructions.
- Controlled dependencies.
- Database migration procedures.
- Installation and upgrade procedures.
- Configuration and secrets-management guidance.
- Backup and restoration instructions.
- Administrative documentation.
- User manuals appropriate to each role.
- A documented process for handing over technical responsibility.

Application code, configuration, databases and company documents must be managed separately.

The company must not become dependent on undocumented procedures or the continued availability of one individual developer.

## 10. What we expect from Kyle and Claude

We are asking for a serious technical review of a defined business and architectural requirement.

The objective is not to begin coding immediately or to argue about technology preferences before the requirements have been understood.

The first task is to assess the proposed platform and identify a sound implementation approach.

### 10.1 Review the project documentation as a whole

Review the project README, requirements register, decision register, open questions register, progress log and the architecture, data-model and interface documents.

The documents are intended to be read as parts of one system.

Please do not evaluate each module in isolation and then recommend a collection of unrelated applications.

The central question is whether the documented requirements can be implemented as one coherent, maintainable operational platform.

### 10.2 Examine the common foundation

Assess whether the proposed common foundation is sufficiently complete and correctly structured to support the planned modules and productive applications.

Pay particular attention to:

- Shared identities and reference data.
- Employee and asset records.
- Data ownership and relationships.
- Common business rules.
- Module boundaries.
- Permissions and security.
- Offline operation and synchronisation.
- Local database replicas.
- Document and attachment management.
- Reporting and management visibility.

Identify genuine omissions, contradictions, duplication or architectural weaknesses.

Do not invent problems merely to justify a preferred technology or redesign.

### 10.3 Review the existing financial application

Inspect the actual existing application and determine what it can reliably provide.

Assess its relevant workflows, data structures and available integration capabilities.

Do not assume the existence of an API, access token, direct database interface or particular export mechanism.

Recommend a practical integration strategy only after examining what is actually available.

The aim is to preserve useful existing functions and avoid unnecessary duplicate entry without making the new operational platform dependent on maintaining the old application's codebase.

### 10.4 Recommend a complete technical architecture

Provide a reasoned recommendation covering:

- Database and data model.
- Backend architecture.
- Desktop, mobile and web clients.
- Offline-first operation.
- Synchronisation and conflict handling.
- Local replicas.
- Authentication and permissions.
- Document and attachment storage.
- Server and deployment architecture.
- Backup, recovery and failover.
- Integration boundaries.
- Testing and upgrade procedures.

Explain important trade-offs and identify decisions that require further validation.

Do not present unresolved assumptions as established facts.

### 10.5 Identify risks and priorities

Identify the most important technical and operational risks before implementation begins.

Distinguish between:

- Requirements that must be satisfied from the beginning.
- Decisions that can safely be postponed.
- Areas requiring practical field testing.
- Areas requiring specialist or legal validation.
- Features that should remain deferred.

The aim is to avoid expensive architectural mistakes while not delaying progress through unnecessary analysis.

### 10.6 Return a practical implementation proposal

The review should conclude with:

1. A recommended system architecture.
2. A proposed technology stack with justification.
3. A review of the common foundation and documented requirements.
4. Identified gaps, contradictions and risks.
5. A proposed implementation sequence.
6. An initial development and testing strategy.
7. A list of decisions requiring management approval.

The recommendation must be practical for the company's resources, operating conditions and long-term maintenance responsibilities.

The objective is a system the company can actually deploy, use and maintain—not an impressive technical demonstration that becomes difficult or expensive to operate.
# Part 4 — Implementation, Deliverables and Requested Outcome

## 11. Development must be progressive, but the architecture must be complete

The platform is substantial. Attempting to develop every module simultaneously would be impractical.

Development should therefore proceed in controlled stages.

However, progressive implementation must not be confused with fragmented system design.

The overall architecture, shared data model, security principles, module boundaries and synchronisation strategy must be considered before individual modules are developed.

Each development stage must extend the same platform rather than introduce another independent application.

### 11.1 Proposed implementation sequence

The following sequence is a working proposal for technical review.

**Stage 1 — Core platform and common foundation**

Establish the technical foundations:

- Database and backend.
- Company structure and reference data.
- User accounts, authentication and permissions.
- Shared employee and asset identities.
- Common document and attachment management.
- Audit history.
- Application configuration.
- Initial server deployment.
- Backup and recovery foundations.

**Stage 2 — Employees, attendance and payroll operations**

Develop the employee and workforce foundation:

- Employee master records.
- Employment history.
- Skills, qualifications and authorisations.
- Attendance.
- Leave and absence management.
- Overtime and special attendance rules.
- Payroll calculations and payment preparation.
- Employee documents and photographs.

The initial system will establish its own operational history. Existing attendance scripts and workbooks are not to be modified or silently merged into the new platform.

**Stage 3 — Projects, workforce coordination and communications**

Develop:

- Project management.
- Work assignments.
- Team Leader and Team Clerk workflows.
- Workforce allocation.
- Work planning.
- Management instructions.
- Requests and approvals.
- Operational reports.
- Internal communications.
- Management dashboards.

**Stage 4 — Machinery, workshop and transport**

Develop:

- Machinery and equipment records.
- Machine availability and readiness.
- Operator assignments.
- Maintenance and repair history.
- Workshop workflows.
- Parts and consumables.
- Vehicles and fleet operations.
- Transport and journey records.

**Stage 5 — Inventory, warehouse and purchasing**

Develop:

- Stock records.
- Goods receipt.
- Stock issues and returns.
- Warehouse operations.
- Purchasing requests.
- Supplier and delivery records.
- Delivery verification.
- Reconciliation and discrepancy handling.

**Stage 6 — Cross-platform deployment and field operation**

Complete and validate:

- Android clients.
- Linux desktop clients.
- macOS clients.
- Web access.
- Offline operation.
- Synchronisation.
- Local replicas.
- Device management.
- Field testing and operational deployment.

These capabilities will be developed progressively as required; they must not be treated as unrelated applications.

**Stage 7 — Productive application development**

Develop the first specialised productive application, beginning with rice farming.

The productive workflows should be based on actual operational requirements and should reuse the common foundation.

**Stage 8 — Financial integration and future financial management**

After the operational and productive workflows are sufficiently understood:

- Complete the assessment of financial integration.
- Define authoritative financial records.
- Implement justified information exchange.
- Evaluate the need for additional financial management capabilities.
- Consider full accounting functionality only after proper requirements and professional validation.

This sequence is intended to control development risk. The exact order and overlap of individual work packages may be adjusted following the technical review.

## 12. Development and quality standards

The platform must be developed as a long-term company system, not as a disposable prototype.

The following principles should guide implementation.

### 12.1 Requirements must remain traceable

Development tasks should be linked to the requirements, architectural decisions and relevant data-model and interface documents.

When requirements change, the relevant documentation and decision records must be updated.

Important changes should record their rationale, approval and consequences.

Unresolved questions must remain visible rather than becoming undocumented assumptions in the code.

### 12.2 Test real operating conditions

Testing must go beyond demonstrating that a screen opens or that a database accepts a record.

The system must be tested under realistic conditions, including:

- Offline operation.
- Interrupted connections.
- Synchronisation conflicts.
- Power interruptions.
- Device loss and recovery.
- Large attachment transfers.
- Incorrect or incomplete data.
- Permission restrictions.
- Concurrent changes.
- Database backup and restoration.
- Application upgrades.
- Payroll and attendance calculations.
- Reporting and PDF generation.

Field personnel must participate in practical testing.

A workflow that looks reasonable to a developer may be unsuitable for the person expected to use it during a busy working day.

The application should be improved to fit legitimate operational needs, rather than forcing good working practices into an unnecessarily complicated interface.

### 12.3 Separate development, testing and production

Development and testing must use separate environments and fictitious test data where appropriate.

Experimental changes must not damage production records.

Database migrations, application upgrades and configuration changes must have controlled procedures.

Production changes must be documented, backed up where appropriate and reversible wherever technically possible.

### 12.4 Documentation is part of the deliverable

The project is not complete when the code works on a developer's computer.

The company needs documentation sufficient to install, operate, maintain, troubleshoot, back up, restore and eventually transfer responsibility for the platform.

User manuals must be prepared for the actual roles using the system.

These should use clear illustrations, screenshots, photographs and numbered instructions wherever practical.

Language and literacy requirements must be respected.

Technical documentation must allow another competent administrator or developer to understand the system without depending on undocumented personal knowledge.

## 13. Ownership, responsibilities and long-term direction

Camp Operations Manager is being developed for the company.

The company must retain control over its source code, database, records, infrastructure, credentials and deployment.

The platform must not become dependent on an individual developer's personal accounts or undocumented services.

Access, ownership and technical responsibilities must be transferable.

The system must be designed so that the company can continue operating and maintaining it as personnel and responsibilities change.

GitHub will initially provide private source-code and documentation collaboration, version history and a controlled place for technical review.

It is not a replacement for operational backups, company-controlled database storage or the platform's own data-recovery arrangements.

Development collaboration should use controlled repository access, meaningful commits, reviewed changes and documented decisions.

No experimental code or unreviewed changes should be introduced into production simply because they are available in the repository.

## 14. What success looks like

The project should ultimately deliver a platform that:

1. Gives management a reliable overview of company operations.
2. Connects operational activities through shared records and workflows.
3. Reduces repeated data entry and unnecessary administrative work.
4. Supports the organisation as it grows.
5. Works under real field connectivity and power conditions.
6. Provides practical interfaces for different roles and abilities.
7. Preserves the history of important operational events and decisions.
8. Protects sensitive company and employee information.
9. Integrates with existing systems where technically justified.
10. Can be maintained, backed up, recovered and transferred by the company.

The result must be a usable management platform, not merely a technically functioning collection of modules.

The quality of the user experience, the reliability of the information and the usefulness of management visibility are as important as the underlying code.

## 15. Final request to Kyle and Claude

We are asking you to review this project on the basis of its actual business requirements and intended long-term role.

Please assess it as a complete operational platform rather than assuming that the existing financial application, a collection of extensions or a collection of loosely connected modules will be sufficient.

We recognise that the project is substantial. We are not asking for everything to be built immediately.

We are asking for a sound architecture, a realistic implementation strategy and a system that will not need to be fundamentally redesigned when the organisation grows or its productive activities expand.

The first priority is to establish whether the documented common foundation is technically sound, identify any important gaps and agree on the architecture before substantial implementation begins.

We also want a clear assessment of the existing financial application and a practical recommendation for preserving useful functionality and exchanging information where feasible, without creating unnecessary duplication or making the new platform dependent on maintaining its codebase.

Please return a written technical assessment, identify any matters requiring clarification or management decisions, and recommend the next practical development steps.

**The central question is not whether the company can continue recording some of its activities in its existing web application. It is whether that application, in its actual condition and capabilities, can provide the integrated operational control, visibility, scalability and field functionality that the company needs.**

If it cannot, the company needs a properly designed operational platform alongside it.

That is the purpose of Camp Operations Manager.
