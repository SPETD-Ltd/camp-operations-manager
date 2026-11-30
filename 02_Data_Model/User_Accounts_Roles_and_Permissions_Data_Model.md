# DM-016 — User Accounts, Roles and Permissions Data Model

**Document ID:** DM-016  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Document category:** Data Model  
**Parent project:** Camp Operations Manager

---

# Part 1 — Identity, User Accounts and Access Control Principles

## 1. Purpose

This document defines the data model for user identities, application accounts, roles, permissions, organisational assignments and access history within Camp Operations Manager.

The objective is to ensure that every person accessing the application has an identifiable account and receives only the access appropriate to their responsibilities.

The system must support a company-wide management structure while allowing practical, role-specific access for employees working in camps, projects, workshops, warehouses and administrative functions.

The model must accommodate:

- Individual user accounts.
- Links between application users and employee records.
- Role-based permissions.
- Additional permission restrictions.
- Company-wide and site-specific access.
- Project and departmental assignments.
- Temporary responsibility assignments.
- Administrative privileges.
- Account activation and suspension.
- Password and authentication management.
- Access history and auditing.
- Future changes in personnel and organisational structure.

## 2. Fundamental identity principles

### 2.1 Employee identity and application identity are separate

An employee record and an application user account represent different things.

The employee record represents a person within the company's workforce.

The user account represents an identity authorised to access Camp Operations Manager.

Not every employee needs an application account.

For example:

- A machine operator may have an employee record and use a shared operational device through an assigned workflow without receiving a full personal account.
- A Team Clerk may have an individual account with project-specific permissions.
- A mechanic may have an individual account with workshop-related access.
- A General Manager requires an individual account with company-wide management access.

The system must not create duplicate employee records simply because a person receives an application account.

### 2.2 One person, one individual account

Every person requiring individual application access must have a unique account.

Shared personal accounts must not be used.

This ensures that the system can identify who:

- Created a record.
- Modified information.
- Approved a request.
- Issued an instruction.
- Acknowledged a notification.
- Changed an assignment.
- Accessed restricted information.
- Performed an administrative action.

Where devices are shared between employees, each user must still be identifiable through an appropriate individual authentication process.

### 2.3 Stable internal identity

Each application user must have a permanent internal user ID.

The user ID must not depend on:

- Employee name.
- Job title.
- Department.
- Camp assignment.
- Current role.
- External messaging account.
- Email address.

Names, employment details, roles and assignments may change. The internal user identity must remain stable.

Where a person leaves the company and is later rehired, their historical identity and records must remain traceable.

Account reactivation must follow an authorised process and must not automatically restore old permissions without review.

## 3. User account model

The User Account entity represents an individual identity authorised to access the application.

Suggested fields:

- User ID — permanent unique identifier.
- Employee ID — link to the employee record, where applicable.
- Username or account identifier.
- Display name.
- Account status.
- Authentication method reference.
- Account creation timestamp.
- Account creation authority.
- Last successful authentication timestamp.
- Last failed authentication timestamp, where appropriate.
- Account activation timestamp.
- Account suspension timestamp, where applicable.
- Account expiry date, where applicable.
- Last permission review timestamp.
- Preferred language.
- Assigned device references, where applicable.

The account must retain its historical identity even when disabled.

The system must not permanently delete user accounts that have generated operational records or audit history.

## 4. Account status

The initial account statuses should include:

| Status | Meaning |
|---|---|
| Pending | Account created but not yet activated |
| Active | Account authorised for normal use |
| Suspended | Access temporarily disabled |
| Disabled | Account no longer authorised for access |
| Expired | Account validity period has ended |

Status changes must be recorded with the person responsible, timestamp and reason.

Suspension or disabling must immediately prevent new authenticated access, subject to safe handling of existing sessions and offline devices.

Historical records must remain intact.

## 5. Link to employee records

Where an application user is an employee, the account must link to the existing employee identity in DM-002.

Employee information must not be duplicated unnecessarily in the user account.

For example:

- Employee name and employment status remain maintained in the employee module.
- Employment history remains in the employee module.
- Application roles and permissions remain in this model.
- Authentication credentials remain in the security and authentication infrastructure.
- Application activity remains linked to the permanent user ID.

External contractors or authorised non-employee users may require accounts without an employee record.

Such accounts must have an appropriate person or organisation reference and a defined access purpose.

## 6. Role-based access control

The application should use role-based access control as its primary permission framework.

A role represents a defined set of responsibilities and corresponding permissions.

Examples include:

- General Manager.
- Technical Administrator.
- Team Leader.
- Team Clerk.
- Mechanic.
- Storekeeper.
- Cook.
- Accountant.
- Specialist contractor.
- Other authorised operational roles.

Roles should be centrally defined and reusable.

Individual permissions should not be manually recreated separately for every user.

The role model must remain flexible enough to accommodate future departments, projects and business activities.

## 7. Role and responsibility separation

A job title, operational responsibility and application role are related but not necessarily identical.

For example:

- A Team Leader may be assigned to a particular project.
- A Team Clerk may support a specific project or mission.
- A mechanic may have workshop responsibilities without receiving workshop management authority.
- An employee may temporarily assist another department without permanently changing their main occupation.
- A specialist contractor may receive limited access for a defined engagement.

The application must distinguish between a person's employment position, their operational assignments and their system permissions.

A temporary operational assignment must not automatically grant unrestricted access to an entire module.

## 8. Company-wide management authority

Both General Managers must have appropriate company-wide operational visibility and management authority.

Their access must cover the complete company operation, including:

- All camps and sites.
- All projects.
- All employees.
- Machinery and equipment.
- Inventory and purchasing.
- Operational communications.
- Safety and incident management.
- Reports and management dashboards.
- Company-wide decisions and approvals.
- Relevant financial and administrative information according to the agreed management access model.

Both General Managers must be able to access the complete company database from their respective authorised computers.

Personal dashboard preferences or customised views must not restrict their underlying company-wide access.

The system must not create hidden business restrictions that prevent either General Manager from accessing information within their authorised management responsibilities.

## 9. Separation of business authority and technical administration

Business authority and technical administration must be represented separately.

A person may have extensive operational authority without requiring operating-system administrator or database superuser privileges.

Similarly, technical support personnel must not automatically receive unrestricted access to company business information.

Initially, the user will act as the principal technical administrator.

Kyle may be trained and granted additional technical responsibilities progressively.

Technical administration may include:

- User account administration.
- Role and permission configuration.
- Device registration.
- System configuration.
- Backup and recovery administration.
- Application deployment and updates.
- Security monitoring.
- Technical diagnostics.

Business decisions, purchasing approvals, employment authority and operational management remain governed by the company's business authority structure.

## 10. Authentication principles

The application must use secure individual authentication.

Authentication must be consistent across supported platforms while respecting their different technical environments.

The model must support:

- Secure password authentication where applicable.
- Secure password storage using appropriate password hashing.
- Session management.
- Session expiry.
- Account recovery.
- Authentication failure monitoring.
- Device recognition and registration.
- Secure local authentication where permitted.
- Future additional authentication methods.

Credentials must never be stored as readable passwords.

Authentication secrets, recovery material and encryption keys must be protected separately from ordinary user profile data.

Offline access must rely on previously authorised devices and locally secured authentication mechanisms. Offline access must not permit a newly registered or unauthorised user to bypass central account controls.

## 11. Language and user interface preferences

Each user account should support individual interface preferences.

Initial language requirements include:

- English.
- Pijin.
- Chinese.

The interface should use the appropriate language for the individual user.

Language preference must not alter permissions or business rules.

Translations must be managed consistently across platforms and reviewed by competent human speakers, particularly for safety-related and operational instructions.

---

**End of Part 1 of 4**

**Document:** DM-016 — User Accounts, Roles and Permissions Data Model  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved

# Part 2 — Roles, Permissions and Organisational Access Scope

## 12. Role definition

A Role represents a reusable collection of permissions associated with a particular set of responsibilities.

Each role should contain:

- Role ID.
- Role name.
- Role description.
- Role category.
- Permission set.
- Default access scope.
- Active or inactive status.
- Creation timestamp.
- Last modification timestamp.
- Person responsible for configuration.

Roles must be centrally managed.

A change to a role must not silently rewrite historical activity or remove the ability to establish which permissions applied when an action occurred.

## 13. Initial application roles

The initial role catalogue should include the following roles.

These are functional starting points. Final permission details will be established through the permission matrix and tested workflows.

### 13.1 General Manager

Both General Managers require company-wide management access.

The role should support:

- Company-wide operational visibility.
- Employee and workforce management.
- Project creation, assignment and oversight.
- Machinery and equipment oversight.
- Purchasing and approval authority.
- Inventory and warehouse oversight.
- Operational instructions and decisions.
- Safety and incident oversight.
- Company-wide reports.
- Access to relevant financial and administrative information.
- Management of operational priorities.
- Approval and escalation of important matters.

Both General Managers must have equivalent business management authority unless a specific legal, financial or technical restriction is formally established.

### 13.2 Technical Administrator

The Technical Administrator role covers technical operation and maintenance of the software platform.

Depending on assigned privileges, it may include:

- Account administration.
- Role and permission configuration.
- Device registration and revocation.
- System configuration.
- Backup monitoring and recovery.
- Application deployment.
- Technical diagnostics.
- Database maintenance.
- Security administration.

Technical privileges must be explicitly assigned.

Technical administration must not automatically grant unrestricted access to sensitive business records.

### 13.3 Team Leader

The Team Leader role provides access appropriate to technical and operational leadership of assigned projects or teams.

Potential responsibilities include:

- Viewing assigned projects.
- Reviewing technical work plans.
- Reporting progress and delays.
- Recommending workforce and machinery requirements.
- Submitting material requests.
- Providing technical input.
- Reporting machinery defects.
- Recording safety concerns.
- Stopping unsafe work.
- Reviewing relevant work reports.
- Providing technical completion confirmation.

Team Leaders must not automatically receive company-wide management authority. Project scope is derived from authorised project-team responsibilities under DM-003; workforce allocation permissions are evaluated against DM-019 records, and task-level responsibilities are evaluated against DM-020 records.

### 13.4 Team Clerk

The Team Clerk role supports administrative coordination and reporting for assigned projects or missions.

Potential responsibilities include:

- Receiving and managing assigned instructions.
- Acknowledging management instructions.
- Preparing requests.
- Recording workforce movements.
- Collecting daily reports.
- Reporting progress and difficulties.
- Recording delivery acknowledgements.
- Maintaining assigned project information.
- Coordinating routine administrative communication.
- Reporting unresolved matters to management.

Team Clerks must not automatically receive authority to approve purchases, change project priorities or make management decisions. Their project scope is derived from authorised appointments under DM-003, and any workforce-movement or temporary-transfer actions must remain within the delegated permissions and approval rules applied to DM-019.

### 13.5 Mechanic

The Mechanic role provides access to machinery and workshop information relevant to maintenance responsibilities.

Potential permissions include:

- Viewing machinery records.
- Recording inspections.
- Reporting defects.
- Creating and updating maintenance records.
- Recording repairs and parts used.
- Recording machine readiness.
- Reviewing relevant maintenance history.
- Reporting technical requirements.

Mechanics must retain appropriate independence in technical diagnosis and repair decisions.

Their access must not automatically include general purchasing approval, employee management or unrelated confidential information.

### 13.6 Storekeeper

The Storekeeper role covers physical stock and warehouse responsibilities.

Potential permissions include:

- Viewing stock balances.
- Recording physical receipts.
- Recording issues and returns.
- Recording stock counts.
- Reporting discrepancies.
- Recording damaged or missing items.
- Managing assigned warehouse locations.
- Confirming physical receipt of goods.

The Storekeeper must not automatically receive purchasing approval authority.

### 13.7 Cook

The Cook role should support a simple operational interface appropriate to kitchen responsibilities.

Potential permissions include:

- Viewing relevant kitchen information.
- Recording food requirements.
- Preparing supply requests.
- Confirming receipt of food and supplies.
- Reporting shortages or delivery problems.

The interface should remain picture-led and simple, with minimal text and appropriate language support.

### 13.8 Accountant

The Accountant role must provide access to relevant financial and administrative information.

Potential responsibilities include:

- Reviewing financial transactions.
- Managing authorised accounting records.
- Reviewing purchasing receipts and supporting documents.
- Managing approved advance records.
- Reconciling financial information.
- Preparing financial reports.
- Reviewing payroll information according to assigned authority.

Access to medical records and unrelated confidential operational information must not be granted automatically.

### 13.9 Specialist contractor

A specialist contractor may require temporary, limited access to specific information.

For example, a contractor engaged for a defined project may need:

- Assigned project information.
- Relevant technical instructions.
- Relevant machinery information.
- Limited reporting capabilities.
- Access to documents necessary for the engagement.

Contractor access must have a defined purpose and validity period.

It must not provide access to unrelated company information.

## 14. Permission model

Permissions should be defined as individual capabilities rather than relying only on broad module access.

Examples include:

- View.
- Create.
- Edit.
- Submit.
- Acknowledge.
- Recommend.
- Approve.
- Reject.
- Assign.
- Reassign.
- Close.
- Archive.
- Export.
- Configure.
- Administer.

Not every module needs every permission.

For example, the ability to submit a purchasing request is different from the ability to approve it.

The ability to record physical receipt of goods is different from the ability to authorise payment.

These distinctions must be enforced by the application.

Project Team Leader and Team Clerk appointments require distinct permission capabilities for viewing and managing appointment records. Those permissions must be evaluated within the user's authorised project scope, and the ability to administer an appointment must not be inferred merely from technical access or an employee's project-team position.

Reusable project-location master records require explicit read/manage permissions. Project-location relationships must additionally be evaluated within the user's authorised project scope. Access to a location record must not automatically grant access to every project that references that location.

The project register itself must follow the same rule: a company-wide project permission may expose the company register, while a project-scoped permission may expose only the exact authorised projects. Project list, detail and update operations must not fall back to company-wide access for a project-scoped user.

Consolidated workforce demand reporting uses the dedicated `workforce_demand.read` permission. It may be granted company-wide or for exact projects. A project-scoped user must receive demand entries only for the projects explicitly covered by that permission. Project-team appointment status or task responsibility does not independently grant workforce demand access.

Individual employee competency assessments use separate `competency_evidence.read` and `competency_evidence.manage` permissions. These are distinct from `competencies.read/manage`, which govern the company definition catalogue. The initial employee evidence endpoints require company-wide scope because the appropriate project/operational visibility rules must be aligned with DM-019 allocations before scoped access is granted. Recording an assessment does not grant an operational authorisation.

Employee operational authorisations use separate `authorisation_records.read`, `authorisation_records.grant`, `authorisation_records.suspend`, `authorisation_records.restore` and `authorisation_records.withdraw` capabilities. The initial endpoints require company-wide scope. In particular, the immediate Team Clerk suspension authority described in DM-018 is not yet exposed to project-scoped Team Clerks; the application must implement site/project-targeted permission evaluation before granting that capability to them. Restoration remains a separate management permission.

Employee qualification and certificate records use separate qualification_records.read, qualification_records.manage, qualification_records.verify and qualification_records.withdraw permissions. These capabilities are distinct from employee competency assessment and operational authorisation permissions. The initial qualification endpoints require company-wide scope; project-scoped access is deferred until visibility can be aligned with DM-019 workforce allocations. Verification and withdrawal decisions must not be inferred from the ability to record or view a qualification.

Employee practical experience records use separate experience_records.read, experience_records.manage, experience_records.review and experience_records.withdraw permissions. These are distinct from competency assessment, qualification verification and operational authorisation capabilities. The initial endpoints require company-wide scope; project-scoped access is deferred until visibility can be aligned with DM-019 workforce allocations. Recording an experience claim does not establish competence or authorise an activity.

Training programmes, sessions, employee participation, session attendance and supervised practical-work records use separate `training_records.read` and `training_records.manage` permissions. The initial training endpoints require company-wide scope. Recording attendance or supervised work does not grant competency, qualification or independent operational authorisation. The supervised-work endpoint also verifies that the nominated supervisor holds a current, effective authorisation for the recorded activity or applicable site/project scope.

## 15. Permission assignment and access scope

Permissions must operate within an explicitly defined scope.

Possible scopes include:

- Entire company.
- Specific camp.
- Specific site.
- Specific project.
- Specific department.
- Specific warehouse.
- Specific operational team.
- Specific record or assignment.

A user may hold different roles or permissions in different scopes.

For example, a Team Clerk may have access to two assigned projects without receiving access to every company project.

The system must evaluate both the permission and its scope before allowing an action.

A permission without an appropriate scope must not be interpreted as unrestricted company-wide access.

## 16. Temporary assignments and additional responsibilities

The system must support temporary assignments without permanently changing a person's underlying role or employment position.

Examples include:

- A Team Clerk temporarily supporting another project.
- A Team Leader covering another team.
- A mechanic temporarily assigned to a particular camp.
- A specialist contractor engaged for a defined period.
- An employee temporarily delegated a specific administrative responsibility.

Each temporary assignment should record:

- Assignment ID.
- User ID.
- Role or responsibility.
- Scope.
- Start date and time.
- Expected end date, where applicable.
- Actual end date.
- Assigning authority.
- Reason.
- Status.

Temporary permissions must expire or be reviewed when the assignment ends.

The system must not leave temporary access active indefinitely because an end date was overlooked.

## 17. Delegated authority

The application must distinguish between a user having permission to perform an action and having authority to make the underlying business decision.

Delegated authority may permit another person to perform specific tasks on behalf of a General Manager.

For example:

- A Team Clerk may be authorised to acknowledge or process a defined administrative action.
- A designated employee may be authorised to approve a limited category of routine expenditure.
- A manager may be delegated responsibility for a particular operational decision.

Delegations must be explicit and recorded.

Suggested fields:

- Delegation ID.
- Delegating authority.
- Receiving user.
- Delegated action or permission.
- Applicable scope.
- Limits or conditions.
- Start date.
- Expiry date.
- Revocation date.
- Reason.
- Approval reference.

Delegation must never be inferred merely from job title or seniority.

The system must retain the identity of the person who actually performed the action and identify the authority under which it was performed.

## 18. Approval authority and separation of duties

The permission model must support separation between requesting, reviewing, approving, receiving and recording transactions.

Examples:

- A Team Leader may request materials.
- A Team Clerk may prepare and submit the request.
- A General Manager may approve the purchase.
- Brian or an equivalent purchasing contact may carry out the purchase.
- The Storekeeper may record physical receipt.
- The receiving Team Clerk or responsible Team Leader may confirm delivery according to the type of goods.

These are distinct responsibilities.

The system must not automatically grant approval authority to someone simply because they can create or edit the relevant record.

Approval rules must be configurable and must reflect the company's actual authority structure.

Where an exception is authorised, the system must preserve the reason and approving person.

## 19. Sensitive permissions

Some permissions require additional protection.

Examples include:

- Viewing medical records.
- Viewing confidential employee information.
- Viewing payroll and salary details.
- Accessing company financial records.
- Managing security settings.
- Changing user roles.
- Granting technical administrator privileges.
- Managing encryption and recovery configuration.
- Exporting large amounts of company data.

These permissions should be explicitly granted and separately audited.

Sensitive permissions must not be inherited accidentally through a broad operational role.

---

**End of Part 2 of 4**

**Document:** DM-016 — User Accounts, Roles and Permissions Data Model  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved

# Part 3 — Authentication, Devices and Account Lifecycle

## 20. Authentication and identity verification

Every individual user must authenticate using an approved method before accessing protected application functions.

Authentication must establish the identity of the person using the account.

The system should support:

- Secure password authentication.
- Password recovery and reset.
- Session management.
- Optional additional authentication factors where appropriate.
- Device registration.
- Authentication failure monitoring.
- Secure offline authentication on authorised devices.

Authentication mechanisms must be consistent with the security architecture while accommodating Linux, macOS, Android and web environments.

The application must not rely on an employee name, Company ID or other publicly visible identifier as sufficient proof of identity.

## 21. Password management

Where passwords are used, they must be protected using an appropriate modern password-hashing algorithm with individual salts and suitable parameters.

The system must never store readable passwords.

Password management should include:

- Secure initial password setup.
- Password change.
- Forgotten password recovery.
- Administrator-assisted account recovery.
- Protection against repeated guessing attempts.
- Session invalidation after relevant security changes.
- Audit history of password-related administrative actions.

Password recovery must not expose the original password to administrators.

The system should avoid unnecessary password expiry policies that encourage weak or predictable passwords. Password changes should be required when compromise is suspected or when security policy requires them.

## 22. Session management

An authenticated user session represents an active period of access to the application.

Suggested session fields:

- Session ID.
- User ID.
- Device ID, where applicable.
- Session creation timestamp.
- Last activity timestamp.
- Session expiry timestamp.
- Authentication method.
- Session status.
- Revocation timestamp.
- Revocation reason.

The application must support:

- Secure session creation.
- Configurable inactivity timeout.
- Session expiry.
- Manual logout.
- Administrative session revocation.
- Revocation following account suspension.
- Revocation following relevant credential or permission changes.

A user must not retain access indefinitely simply because a device was previously authenticated.

## 23. Device registration

Devices used to access Camp Operations Manager should be identifiable and registered.

This is particularly important for field devices and computers holding locally synchronised company data.

Suggested device fields:

- Device ID.
- Device name.
- Device type.
- Operating system.
- Assigned user or department.
- Registration timestamp.
- Registration authority.
- Device status.
- Last successful synchronisation.
- Last authentication timestamp.
- Revocation timestamp.
- Device security status, where available.

Device types should include:

- Linux desktop or laptop.
- macOS desktop or laptop.
- Android phone.
- Android tablet.
- Web browser session.
- Future supported devices.

The system must distinguish between a registered device and a currently authorised device.

Registration alone must not grant unrestricted access.

## 24. Device assignment and accountability

Devices may be assigned to an individual, department or operational function.

Where a device is shared, the system must still identify the individual performing each authenticated action.

Device assignments should record:

- Device.
- Assigned person or department.
- Assignment start date.
- Assignment end date.
- Person responsible for the assignment.
- Physical issue and return status, where relevant.
- Device condition, where recorded.

The system should support the company's practice of returning field devices to the office at the end of the working day for synchronisation, charging and secure storage.

Device accountability must remain distinct from user account permissions.

## 25. Offline authentication and local access

The application must support previously authorised users working when the central server or internet connection is unavailable.

Offline access must be limited to authorised devices and users.

The system should:

- Verify locally stored authentication information securely.
- Preserve the user's applicable permission set for offline operation.
- Restrict access to locally available records.
- Queue permitted changes for later synchronisation.
- Record offline actions with their original timestamps.
- Distinguish local authentication from successful central authentication.
- Apply updated permissions when connectivity is restored.

Offline access must not allow a newly registered user to bypass central authorisation.

The system must define how long an offline device may continue operating without central verification.

Critical permission revocations may not reach a disconnected device immediately. This limitation must be considered when assigning access to sensitive information.

Local data must be protected through appropriate device security and encryption.

## 26. Account activation

New accounts must follow an authorised activation process.

The process should include:

1. An authorised person creates the account.
2. The account is linked to the appropriate employee or external identity.
3. Required roles and scopes are assigned.
4. The user receives secure initial access instructions.
5. The user establishes their authentication credentials.
6. The account becomes active.
7. The activation event is recorded.

Account creation and permission assignment must be attributable to an authorised person.

An account must not become active merely because an employee record has been created.

## 27. Account suspension and disabling

Accounts must be capable of being suspended or disabled promptly.

Possible reasons include:

- Employee departure.
- End of contractor engagement.
- Temporary removal from duties.
- Security concern.
- Lost or stolen device.
- Suspected account compromise.
- Administrative correction.
- Expired temporary assignment.

Suspension should prevent new authenticated access while retaining the account and its history.

Disabling should permanently end the account's normal access unless an authorised reactivation occurs.

The system must support immediate revocation of active sessions and registered device authorisations where required.

For disconnected devices, central revocation must be applied at the next successful connection. Sensitive offline access must therefore be restricted according to the device's security status and the risk of delayed revocation.

## 28. Employee departure and contractor completion

When an employee leaves the company, their application access must be reviewed and normally disabled according to the authorised departure process.

The system must preserve:

- Employee identity.
- User account identity.
- Historical assignments.
- Instructions and acknowledgements.
- Approvals and decisions.
- Created and modified records.
- Audit history.
- Relevant communication history.

A replacement employee must receive a separate account.

The previous employee's account must never be transferred to the replacement.

For contractors, account expiry should normally correspond to the end of the authorised engagement unless an extension is approved.

## 29. Account reactivation

A previously disabled account may be reactivated only through an authorised process.

Reactivation must include:

- Confirmation of the person's identity and current status.
- Review of the reason for the original disabling.
- Review of previous roles and assignments.
- Revalidation of permissions.
- New or renewed authentication where necessary.
- Reactivation authority.
- Reactivation timestamp.

Old permissions must not automatically be restored without review.

Where an employee has been rehired, the account must be linked to the correct continuing employee identity while preserving the separate employment history.

## 30. Lost or stolen devices

The system must support rapid response when an authorised device is lost, stolen or suspected compromised.

Actions may include:

- Marking the device as lost or compromised.
- Revoking device authorisation.
- Revoking active sessions.
- Requiring reauthentication.
- Preventing further synchronisation.
- Recording the incident.
- Assessing possible exposure of locally stored data.
- Restoring access on a replacement device.

Where technically supported, remote revocation or remote data protection measures should be available.

The system must not assume that a disconnected device can receive a remote command immediately.

The incident and response history must remain auditable.

---

**End of Part 3 of 4**

**Document:** DM-016 — User Accounts, Roles and Permissions Data Model  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved

# Part 4 — Auditing, Security Administration and Implementation Requirements

## 31. Permission history and auditing

All important account and permission changes must be recorded.

The system must retain a history of:

- Account creation.
- Account activation.
- Account suspension.
- Account disabling.
- Account reactivation.
- Role assignment.
- Role removal.
- Permission changes.
- Scope changes.
- Temporary assignments.
- Delegated authority.
- Device registration.
- Device revocation.
- Authentication security changes.
- Session revocation.
- Administrative access.
- Sensitive record access where required by policy.

Each audit entry should include:

- Audit record ID.
- Affected user or account.
- Action performed.
- Previous value, where applicable.
- New value, where applicable.
- Person or system process responsible.
- Timestamp.
- Reason or justification, where required.
- Related approval or request reference.
- Originating device or session, where available.

Audit records must be protected against unauthorised modification or deletion.

## 32. Access review

The system should support periodic review of user accounts and permissions.

The purpose is to identify:

- Accounts no longer required.
- Users with outdated roles.
- Temporary assignments that have expired.
- Excessive permissions.
- Unused accounts.
- Contractor accounts that should be disabled.
- Devices that are no longer authorised.
- Permissions that were granted for a completed project or mission.

The review process should allow an authorised administrator to confirm, modify or revoke access.

Important access reviews should be recorded with the reviewer, date and outcome.

## 33. Least privilege

Users should receive only the permissions necessary for their actual responsibilities.

The system must avoid granting broad access simply because it is easier to configure.

For example:

- A mechanic should not automatically access employee payroll records.
- A Team Clerk should not automatically approve purchases.
- A Storekeeper should not automatically authorise supplier payments.
- A contractor should not access unrelated company projects.
- A technical support person should not automatically receive unrestricted business data access.

Where additional access is genuinely required, it should be granted explicitly and reviewed.

## 34. Separation of sensitive information

Sensitive business information must have specific permission controls.

Examples include:

- Medical records.
- Personal employee information.
- Salary and payroll records.
- Financial and banking information.
- Security configuration.
- Encryption and recovery information.
- Confidential management documents.

Access must be based on actual responsibility rather than general organisational seniority.

Medical records must follow the restrictions defined in DM-002 and the security architecture.

For example, clinical staff may access appropriate medical records, while General Managers receive only the work-related fitness or restriction information necessary for management decisions.

Emergency access to sensitive information, where required, must be explicitly controlled and audited.

## 35. Technical administration and privileged access

Technical administration must use a controlled privilege model.

The system should distinguish:

- Ordinary application users.
- Business administrators.
- Technical administrators.
- Database administrators.
- Infrastructure administrators.
- Security administrators.

These categories may overlap for authorised individuals, but the privileges must remain explicitly defined.

High-risk technical actions should require appropriate authentication and auditing.

Examples include:

- Changing security configuration.
- Granting administrator privileges.
- Exporting sensitive data.
- Changing database access.
- Modifying backup configuration.
- Restoring company data.
- Changing encryption or recovery settings.

Where practical, highly privileged actions should require additional confirmation.

The system should support temporary elevation of privileges for specific administrative tasks rather than permanently granting excessive access.

## 36. Emergency and exceptional access

The system should support controlled exceptional access when an urgent operational or security situation requires it.

Exceptional access must:

- Be limited to the necessary information or action.
- Identify the person requesting access.
- Record the reason.
- Record the time.
- Record the approving authority where required.
- Generate an audit event.
- Be reviewed afterwards where appropriate.

Emergency access must not become a routine method of bypassing normal permissions.

It must not silently grant permanent privileges.

## 37. Permission evaluation

Permission checks must be enforced by the application services, not merely by hiding buttons or screens in the user interface.

Before performing a protected action, the system must evaluate:

1. The authenticated user.
2. The user's active account status.
3. The applicable role or explicit permission.
4. The requested action.
5. The relevant record or module.
6. The user's permitted organisational scope.
7. Any additional restrictions.
8. Any required approval or delegation.

The same rules must apply across Linux, macOS, Android and web interfaces.

A user must not gain additional authority by accessing the application through a different platform or interface.

## 38. Data integrity and historical identity

Account, role and permission records must preserve their historical meaning.

The system must not:

- Reuse user IDs.
- Transfer one person's account to another person.
- Delete historical account activity.
- Rewrite previous approval identities.
- Remove historical role assignments.
- Change the recorded actor of an action.
- Silently alter the scope of an earlier permission grant.

Changes must be recorded as new events or historical assignment changes.

Where a user changes department, position or responsibility, the application should preserve the previous assignment period and create a new one.

## 39. Administrative configuration

Authorised administrators should be able to manage:

- User accounts.
- Role definitions.
- Permission sets.
- Organisational scopes.
- Temporary assignments.
- Delegations.
- Device registrations.
- Account status.
- Authentication policies.
- Access review schedules.

Administrative interfaces should make it clear which permissions are being granted and to whom.

The system should warn administrators when a proposed change grants unusually broad access or conflicts with separation-of-duties rules.

Changes to role definitions must be versioned or otherwise historically traceable.

## 40. Integration with other data models

DM-016 provides the identity and permission framework used throughout Camp Operations Manager.

It must integrate with:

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
- DM-012 — Productive Operations and Production Management Data Model.
- DM-013 — Production Data Traceability and Quality Management Data Model.
- DM-014 — Documents, Attachments and Records Management Data Model.
- DM-015 — Notifications, Alerts and Event Management Data Model.
- DM-017 — System Configuration, Reference Data and Business Rules Data Model.
- DM-018 — Training, Competency, Qualifications and Authorisations Data Model.
- DM-019 — Workforce Planning, Skills Allocation and Resource Availability Data Model.
- DM-020 — Operational Scheduling, Work Planning and Task Management Data Model.
- DM-021 — Transport, Fleet Operations and Journey Management Data Model.
- DM-022 — Accommodation, Personnel Housing and Residential Facilities Data Model.

All modules must use the same central user identity and permission framework.

This ensures that actions and approvals are attributable to one consistent user identity throughout the company.

## 41. Implementation considerations and open decisions

The following matters require technical evaluation before implementation:

1. Final role catalogue and detailed permission matrix.
2. Authentication technology and password policy.
3. Additional authentication requirements for privileged accounts.
4. Session expiry and device trust policy.
5. Offline authentication duration and restrictions.
6. Device registration and revocation mechanisms.
7. Secure account recovery procedures.
8. Technical administrator privilege separation.
9. Temporary privilege elevation.
10. Periodic access review requirements.
11. Audit record protection and retention.
12. Integration with operating-system security facilities.
13. Handling of account revocation on disconnected devices.
14. Exact permission requirements for each operational module.
15. Appropriate access rules for external contractors and future personnel.

These decisions must remain consistent with SEC-001 and the overall offline-first architecture.

## 42. Acceptance principles

The eventual implementation should satisfy the following principles:

- Every individual user has a unique account.
- Employee identity and application identity remain separate.
- Historical user identity is permanent.
- Shared personal accounts are not used.
- Roles are centrally defined and reusable.
- Permissions are explicit and scope-aware.
- Business authority and technical administration remain separate.
- Both General Managers retain appropriate company-wide management access.
- Temporary assignments and delegated authority are traceable.
- Sensitive information receives additional protection.
- Account and device revocation are supported.
- Offline access is controlled and secure.
- Permission checks are enforced consistently across all platforms.
- Administrative actions are auditable.
- Historical records remain attributable to the original user.
- Future roles, departments and modules can be added without redesigning the identity foundation.

---

## 43. Document completion

DM-016 defines the common data model for user identities, application accounts, roles, permissions, organisational scope, authentication, devices and access administration.

It establishes a consistent identity and access-control foundation for all current and future Camp Operations Manager modules.

**Document ID:** DM-016  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Completion:** Four parts drafted; review and approval pending.

**End of DM-016 — User Accounts, Roles and Permissions Data Model**


---

# Implementation Addendum — Reference Data Permissions (30 November 2026)

The initial DM-017 reference-data API uses two company-scoped permissions:

- `reference_data.read`: view company reference categories, current effective values and version history.
- `reference_data.manage`: create categories and values, add effective-dated versions, and activate/deactivate categories.

These permissions do not grant access to technical configuration, user preferences, arbitrary business-rule administration or unrelated operational modules. Reference-value changes are audited. The SPETD company administrator currently holds both permissions; delegated role templates and finer category-level authority remain subject to the wider role/scope review.
