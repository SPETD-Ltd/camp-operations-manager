# UI-016 — User Accounts, Roles, Permissions and System Administration Interface Design

**Document ID:** UI-016  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Document type:** User Interface Design Specification  
**Scope:** User accounts, authentication, role assignment, access permissions, administrative controls, security settings and company-level application administration.

# Part 1 — Administration Principles, User Accounts and Identity Management

## 1. Purpose

This document defines the user interface requirements for administering user accounts, roles, permissions and company-wide application settings within Camp Operations Manager.

The administration interface must allow authorised personnel to control who can access the system, what information they can see and which actions they are permitted to perform.

It must provide strong security without making routine administration unnecessarily complicated.

The system should distinguish business management authority from technical system administration.

## 2. Design principles

The administration interface should follow these principles:

- Clear separation between user identity, role and permissions.
- Least-privilege access by default.
- Centralised administration of company users.
- Consistent permissions across supported platforms.
- Secure account creation and recovery.
- Traceable administrative changes.
- Protection of confidential company information.
- Straightforward administration by authorised company personnel.
- No hidden or undocumented administrative access.
- Support for future company growth and organisational changes.

The interface should make it difficult to grant excessive permissions accidentally.

## 3. Administrative responsibilities

Initially, the user will act as the primary technical administrator.

Kyle may progressively receive additional administrative responsibilities as he becomes familiar with the system.

Both General Managers retain their company-wide business management authority.

The interface must distinguish:

**Business administration**

Managing operational users, roles, responsibilities, approvals and company information access.

**Technical administration**

Managing application configuration, infrastructure-related settings, database administration, backups, recovery and technical security.

Business management authority must not automatically grant Linux root access or unrestricted technical control over the server.

Likewise, technical support must not automatically grant unrestricted access to confidential business records.

## 4. Administration dashboard

The system should provide a dedicated administration dashboard.

It should display:

- Total registered user accounts.
- Active accounts.
- Disabled accounts.
- Pending invitations or account activations.
- Accounts requiring attention.
- Recent account changes.
- Recent permission changes.
- Administrative warnings.
- Security-related alerts.
- System configuration status.
- Relevant backup and synchronisation warnings.

The dashboard should distinguish ordinary administrative information from serious security warnings.

Critical security problems should remain visible until addressed.

## 5. User account register

The administration interface should provide a central register of system users.

Each user record should include:

- Internal user identifier.
- Employee or contractor reference, where applicable.
- Display name.
- Username or account identifier.
- Contact information, where required.
- Assigned role or roles.
- Assigned site, camp, department or project scope.
- Account status.
- Account creation date.
- Last successful access, where available.
- Account administrator.
- Relevant notes.

System users should be linked to existing employee or contractor identities wherever appropriate.

The system must not create duplicate employee identities merely because a person requires a user account.

## 6. User identity and account separation

A user account represents a person's permission to access the application.

It is not the same thing as an employee record.

An employee may exist in the company database without having a system account.

Similarly, an authorised external contractor or specialist may require limited application access without being a company employee.

The system should maintain separate but linked records for:

- Person or organisational identity.
- Employee or contractor relationship.
- Application user account.
- Assigned role.
- Effective permissions.

This separation must be preserved when an employee changes occupation, department or employment status.

## 7. Creating a user account

Authorised administrators should be able to create a new user account.

The account creation process should capture:

- Person's identity.
- Existing employee or contractor reference, where applicable.
- Username or account identifier.
- Contact information required for account administration.
- Initial role.
- Assigned organisational scope.
- Account activation requirements.
- Relevant access restrictions.

The interface should warn administrators when a matching person or existing account may already exist.

Duplicate accounts should be avoided.

Account creation should be recorded in the audit history.

## 8. Account activation

A newly created account should not automatically receive unrestricted access.

The activation process should verify that:

- The correct person has been identified.
- The account is assigned to the correct organisational identity.
- Appropriate roles have been selected.
- Required permissions are configured.
- Initial authentication requirements have been completed.

The interface should show whether an account is:

- Awaiting activation.
- Active.
- Temporarily disabled.
- Suspended.
- Permanently deactivated.

The exact activation procedure should be configurable according to the company's security policy.

## 9. Account suspension and deactivation

Authorised administrators should be able to suspend or deactivate accounts when necessary.

Examples include:

- Employee departure.
- Contractor engagement ending.
- Lost or compromised device.
- Suspected account compromise.
- Temporary removal of access.
- Change in responsibilities.
- Security investigation.

The interface should distinguish temporary suspension from permanent deactivation.

Deactivation must not delete the person's employee identity, historical records or operational contributions.

Historical messages, instructions, reports and decisions must remain linked to the original person.

## 10. Account reactivation

Where an account has been temporarily disabled, authorised administrators should be able to reactivate it after the relevant checks.

The system should record:

- Previous account status.
- Reactivation date.
- Administrator responsible.
- Reason for reactivation.
- Roles and permissions restored.
- Any changes made during reactivation.

The system should not automatically restore permissions that are no longer appropriate.

## 11. Password and authentication administration

The interface should support secure authentication administration.

Users should be able to change their own passwords through an approved process.

Authorised administrators should be able to initiate account recovery or reset procedures without needing to view or retrieve a user's existing password.

Passwords must never be displayed in readable form to administrators.

Authentication settings should be managed centrally and applied consistently across supported platforms.

The system should support stronger authentication requirements for sensitive administrative accounts.

## 12. Device and session administration

The system should maintain a register of devices associated with user accounts.

Where supported, device information should include:

- Device identifier.
- Device type.
- Assigned user.
- Registration date.
- Last successful synchronisation.
- Last known account activity.
- Device status.
- Relevant security warnings.

Authorised administrators should be able to revoke a device's access when it is lost, stolen, replaced or no longer authorised.

Revoking a device should prevent it from continuing to access company services.

Where the device contains locally stored company data, the system should apply the company's approved protection and revocation procedures.

## 13. Account activity history

The administration interface should provide an account activity history.

Relevant events may include:

- Account creation.
- Activation.
- Successful authentication.
- Failed authentication attempts.
- Password changes.
- Account recovery.
- Role changes.
- Permission changes.
- Device registration.
- Device revocation.
- Suspension.
- Reactivation.
- Deactivation.

The history should identify the relevant user or administrator and the date and time of each event.

Sensitive authentication information must not be exposed in ordinary activity logs.

## 14. Administrative warnings

The interface should highlight conditions requiring administrative attention.

Examples include:

- Accounts with no assigned role.
- Accounts with excessive permissions.
- Accounts belonging to departed personnel.
- Unusual failed authentication activity.
- Unrecognised devices.
- Accounts awaiting activation.
- Conflicting or incomplete assignments.
- Administrative accounts requiring review.

Warnings should provide a clear explanation and, where appropriate, a link to the affected record.

The system should avoid presenting every routine account event as a security emergency.

## 15. Acceptance criteria

The user account administration interface should be tested to confirm that:

- User accounts can be created and linked to existing identities.
- Duplicate identities can be identified.
- Account activation is controlled.
- Accounts can be suspended and deactivated.
- Historical records remain intact after deactivation.
- Accounts can be reactivated through an authorised process.
- Passwords are never visible to administrators.
- Device access can be reviewed and revoked.
- Account activity is recorded.
- Administrative warnings are visible.
- Business and technical administration remain distinct.
- Unauthorised users cannot access administration functions.

**End of Part 1 of 4.**
# Part 2 — Roles, Permissions and Organisational Access Control

## 16. Purpose

This section defines how roles and permissions are created, assigned and maintained.

The system must provide enough flexibility to reflect the company's actual organisational structure without creating unnecessary roles or granting excessive access.

## 17. Role-based access control

The application should use a central role-based access control system.

A role represents a defined set of responsibilities and permissions.

Permissions should determine which records and functions a user may access.

The system should distinguish:

- Role: the user's assigned responsibilities.
- Permission: an allowed action or access capability.
- Scope: the organisational area within which the permission applies.
- Assignment: the relationship between a user and a role.

A role should not automatically provide access to every company record.

## 18. Initial role structure

The system should support the following initial role categories:

- General Manager.
- Technical Administrator.
- Team Clerk.
- Team Leader.
- Mechanic.
- Storekeeper.
- Cook.
- Security Personnel.
- Specialist or Professional.
- Other authorised operational personnel.

These are starting categories, not an inflexible organisational chart.

Additional roles may be created as the company develops.

The system should not force a person into an unnecessary formal position merely to make the software work.

## 19. General Manager permissions

Both General Managers should have company-wide business management access.

They should be able to:

- View company-wide operational information.
- Review all relevant camps, projects and departments.
- Manage management instructions.
- Approve or reject requests within their authority.
- Allocate workforce and machinery.
- Review financial and operational information according to the applicable module permissions.
- Access company-wide reports.
- Manage operational responsibilities.
- Review historical decisions.
- Administer business roles and permissions where authorised.

Their access should not depend on which camp they normally supervise.

Both should have access to the same underlying company information.

## 20. Technical Administrator permissions

Technical administration should be separate from ordinary business management.

The Technical Administrator should be responsible for authorised technical functions such as:

- Application configuration.
- Technical service management.
- Database administration.
- Backup and recovery.
- Software installation and upgrades.
- System monitoring.
- Technical security configuration.
- Device and deployment administration.

Technical administration must not automatically grant permission to inspect confidential employee, medical, financial or management records.

Where technical support requires access to protected business data, access should be explicitly authorised, limited and auditable.

## 21. Team Clerk permissions

Team Clerk permissions should be based on assigned teams, projects or missions.

They may include:

- Managing attendance records within assigned responsibilities.
- Consolidating daily reports.
- Submitting requests.
- Receiving and communicating instructions.
- Recording progress and completion.
- Coordinating temporary workforce movements where authorised.
- Recording material and equipment requests.
- Reviewing relevant team information.
- Accessing assigned project records.

A Team Clerk should not automatically receive company-wide access.

The system should not grant purchasing, payroll approval or management authority merely because a person is a Team Clerk.

## 22. Team Leader permissions

Team Leaders should receive access appropriate to their technical and operational responsibilities.

This may include:

- Reviewing assigned project information.
- Providing technical estimates.
- Suggesting workforce and machinery requirements.
- Reporting progress and delays.
- Submitting plan changes.
- Reviewing relevant machinery information.
- Reporting defects and safety concerns.
- Confirming technical work completion where required.

Team Leaders should not automatically receive administrative authority over unrelated teams or financial approval powers.

## 23. Specialist and operational personnel permissions

Mechanics, cooks, storekeepers, security personnel and other specialists should receive role-specific access.

Examples include:

**Mechanics**
- Assigned machinery records.
- Repair and maintenance records.
- Parts requirements.
- Workshop information.
- Relevant technical reports.

**Storekeeper**
- Stock balances.
- Goods received.
- Stock issues and returns.
- Inventory discrepancies.
- Relevant purchase and delivery information.

**Cooks**
- Meal planning.
- Food requirements.
- Kitchen instructions.
- Delivery confirmation.
- Relevant camp information.

**Security personnel**
- Visitor records.
- Access authorisations.
- Relevant site occupancy information.
- Security incidents and instructions within their authority.

Permissions should be designed around actual responsibilities rather than giving every employee the same application interface.

## 24. Role assignment

Authorised administrators should be able to assign one or more roles to a user where justified.

A role assignment should record:

- User.
- Role.
- Organisational scope.
- Assigning administrator.
- Start date.
- Optional end date.
- Reason.
- Assignment status.

The interface should warn when a new role grants access that conflicts with existing responsibilities.

Role assignments should be reviewed when a person's duties change.

## 25. Multiple roles and temporary responsibilities

Some personnel may perform more than one responsibility.

The system should support multiple roles without creating duplicate user accounts.

Temporary assignments should have effective dates and an identifiable reason.

When a temporary responsibility ends, the associated permissions should expire or be reviewed.

The system should not leave temporary elevated permissions active indefinitely.

## 26. Organisational scope

Permissions should support different levels of organisational scope.

Possible scopes include:

- Entire company.
- Specific camp or site.
- Department.
- Project.
- Assigned team.
- Individual operational record.

The same role may have different scopes for different users.

For example, two Team Clerks may have similar responsibilities but access only to their respective assigned projects.

The scope should be visible to administrators when assigning roles.

## 27. Permission categories

The system should support clear permission categories.

Examples include:

- View.
- Create.
- Edit.
- Submit.
- Acknowledge.
- Approve.
- Reject.
- Assign.
- Close.
- Export.
- Administer.

Not every module requires every action.

Sensitive actions should have explicit permissions rather than being inherited automatically from general viewing access.

## 28. Separation of duties

The system should support separation of duties where operational or financial control requires it.

Examples may include:

- A person submits a purchase request, while an authorised manager approves it.
- A Team Clerk records information, while a Team Leader provides technical confirmation.
- A storekeeper records physical receipt, while another authorised person verifies a discrepancy.
- A payroll operator prepares calculations, while an authorised manager approves the result.

The system should make the responsible person and approval history visible.

It should not assume that every action must involve two people. Controls should reflect actual company requirements and the risk involved.

## 29. Sensitive information permissions

Sensitive information should have more restrictive permissions than ordinary operational records.

Examples include:

- Medical and clinical records.
- Employee personal information.
- Payroll information.
- Financial records.
- Confidential investigations.
- Authentication and security records.
- Private management information.

Access should be granted only to people with a legitimate responsibility.

The system should not assume that General Manager, Team Leader or Technical Administrator status automatically provides access to every sensitive category.

Any exceptional access should follow an explicit, auditable process.

## 30. Permission review and acceptance criteria

Authorised administrators should be able to review a user's effective permissions.

The interface should show:

- Assigned roles.
- Organisational scope.
- Direct permissions, if supported.
- Permissions inherited through roles.
- Temporary permissions.
- Effective dates.
- Expiry dates.
- Administrative history.

Testing should confirm that:

- Users see only authorised information.
- Users cannot perform unauthorised actions.
- Organisational scope is enforced.
- Multiple roles work without duplicate accounts.
- Temporary permissions expire correctly.
- Sensitive records remain restricted.
- General Manager access remains company-wide.
- Technical administration remains separate from business data access.
- Permission changes are recorded and traceable.

**End of Part 2 of 4.**
# Part 3 — Administrative Controls, Security Configuration and System Management

## 31. Purpose

This section defines the administrative interface for managing company-wide application settings, security controls, devices and technical administration.

The interface should allow authorised administrators to maintain the system safely while keeping technical controls separate from ordinary operational functions.

## 32. Company configuration dashboard

The system should provide a central interface for company-wide configuration.

It should support authorised management of settings such as:

- Company identity and contact information.
- Company structure.
- Camps and sites.
- Departments.
- Projects and organisational references.
- Working calendars and applicable time zones.
- Language preferences.
- Notification settings.
- Operational reference data.
- Configurable business rules.
- Other approved company settings.

Configuration changes should be controlled and recorded.

The system should distinguish company-wide settings from individual user preferences.

## 33. Configuration permissions

Only authorised administrators should be able to modify company-wide configuration.

The interface should distinguish between:

**Company configuration**

Settings that affect company-wide operations or shared business rules.

**Module configuration**

Settings that affect a particular operational module.

**User preferences**

Individual display, language, notification and dashboard preferences.

**Technical configuration**

Infrastructure, database, deployment, security and system-service settings.

A user should not need technical administrator rights to change an ordinary personal preference.

Likewise, ordinary users should not be able to modify company-wide business rules.

## 34. Configuration change history

Important configuration changes should be recorded.

The history should identify:

- Setting changed.
- Previous value.
- New value.
- Administrator.
- Date and time.
- Reason, where required.
- Effective date, where applicable.

Where a setting affects historical calculations or reports, the system should preserve the previous configuration and its effective period.

Changes must not silently rewrite historical records or previously approved results.

## 35. Security administration

The administration interface should provide access to relevant security controls.

These may include:

- Authentication policies.
- Password requirements.
- Session management.
- Account lockout rules.
- Device registration.
- Device revocation.
- Administrative access restrictions.
- Security event history.
- Access review.
- Relevant security warnings.

Security controls should be centrally managed and consistently applied across supported platforms.

The interface should avoid exposing passwords, authentication secrets or encryption keys in readable form.

## 36. Administrative accounts

Administrative accounts should receive particular protection.

The system should support:

- Explicit identification of administrative users.
- Restricted assignment of elevated permissions.
- Stronger authentication requirements.
- Administrative action logging.
- Periodic permission review.
- Controlled recovery procedures.

Administrative access should be granted only where necessary.

The system must not contain an undocumented master account or hidden administrative access mechanism.

Emergency recovery arrangements should be documented and controlled.

## 37. Session management

Authorised administrators should be able to review active or recently active sessions where supported.

Session information may include:

- User.
- Device.
- Session start.
- Last activity.
- Session status.
- Relevant security information.

Where an account or device is compromised, authorised administrators should be able to revoke the relevant sessions.

The interface should provide sensible session expiry and reauthentication behaviour, particularly for sensitive actions.

## 38. Device administration

The system should support central management of company-authorised devices.

Device administration may include:

- Device registration.
- Device assignment.
- User association.
- Device status.
- Last synchronisation.
- Software version.
- Device revocation.
- Replacement and reassignment history.

Company devices should be identifiable and accountable.

Devices that are lost, stolen or no longer authorised should be capable of being revoked.

The design should support secure local data storage and the company's approved device protection procedures.

## 39. Technical system status

The administration dashboard should provide a clear technical status overview.

It should display relevant information such as:

- Application service status.
- Database availability.
- Server health.
- Storage capacity.
- Backup status.
- NAS availability.
- Remote backup status.
- Synchronisation health.
- Device connectivity.
- Software version.
- Important technical warnings.

Technical status should remain separate from ordinary operational dashboard indicators.

A healthy application service must not be interpreted as proof that all operational records are complete or current.

## 40. Backup and recovery administration

Authorised technical administrators should be able to review backup and recovery status.

The interface should provide information about:

- Last successful local backup.
- Last successful remote backup.
- Backup destination.
- Backup age.
- Backup errors.
- Storage availability.
- Retention status.
- Last successful restore test, where recorded.

The system should clearly identify failed or overdue backups.

Backup records should not be considered reliable merely because a backup job started.

Successful completion and integrity verification should be recorded.

Recovery procedures should be documented and restricted to authorised personnel.

## 41. Software version and upgrade management

The administration interface should display the installed application version and relevant component versions.

It should support controlled software upgrades.

Upgrade information should include:

- Current version.
- Proposed version.
- Release information.
- Required database changes.
- Upgrade status.
- Completion status.
- Relevant errors.
- Recovery or rollback information where supported.

Upgrades should not be performed silently on production systems.

The system should provide a controlled process for testing and approving significant changes before production deployment.

## 42. Administrative warnings and escalation

The administration dashboard should identify important technical and security problems.

Examples include:

- Database unavailable.
- Storage approaching capacity.
- Backup failure.
- Remote backup overdue.
- Device security problem.
- Unusual authentication activity.
- Failed software upgrade.
- Synchronisation errors.
- Unexpected service interruption.
- Potential data integrity problem.

Serious warnings should be immediately visible to the authorised technical administrator.

Persistent problems should remain visible until resolved.

The system should distinguish confirmed failures from warnings that require investigation.

## 43. Administrative actions and confirmation

Sensitive administrative actions should require appropriate confirmation.

Examples include:

- Disabling an account.
- Revoking a device.
- Changing a role.
- Granting elevated permissions.
- Modifying company-wide settings.
- Changing security policies.
- Starting a recovery operation.
- Approving a production upgrade.

The confirmation should clearly explain the effect of the action.

Where appropriate, the administrator should provide a reason.

The system should prevent accidental execution of destructive or high-impact actions.

## 44. Administrative audit and acceptance criteria

Administrative actions must be recorded in the central audit history.

Testing should confirm that:

- Company configuration is restricted to authorised administrators.
- Personal preferences remain separate from company settings.
- Historical configuration changes remain traceable.
- Administrative accounts receive appropriate protection.
- Sessions can be reviewed and revoked where supported.
- Devices can be registered and revoked.
- Technical system health is visible.
- Backup status is accurately represented.
- Software upgrades are controlled.
- Serious warnings remain visible.
- Sensitive administrative actions require appropriate confirmation.
- Administrative actions are auditable.
- No hidden or undocumented administrative access exists.

**End of Part 3 of 4.**
# Part 4 — Offline Administration, Audit, Recovery and Acceptance

## 45. Purpose

This section defines the requirements for administration during connectivity interruptions, synchronisation, audit history, recovery and final acceptance.

Administrative functions must remain dependable even when the central server, internet connection or individual devices are temporarily unavailable.

## 46. Offline administration

The system should support appropriate administrative functions during network interruptions.

However, not every administrative action should be permitted offline.

The interface should distinguish between:

- Locally available administrative information.
- Actions safely permitted offline.
- Actions queued for synchronisation.
- Actions requiring central authorisation.
- Actions unavailable until connectivity is restored.

Routine user preferences may be changed locally.

High-impact actions such as granting elevated permissions, revoking company-wide access or changing central security policies should normally require confirmation by the authoritative server.

The interface must not suggest that an administrative change has taken effect centrally when it has only been saved locally.

## 47. Synchronisation of administrative changes

Administrative changes should synchronise safely across authorised devices.

The system should preserve:

- Administrator identity.
- Original action time.
- Device identity.
- Server receipt time.
- Previous configuration.
- New configuration.
- Synchronisation status.

Conflicting administrative changes should be identified and reviewed.

The system must not silently overwrite security policies or permissions.

Where a central permission has been revoked, an offline device must not be allowed to treat an older local permission as permanently valid.

The technical architecture should define appropriate expiry, revocation and reconnection rules.

## 48. Audit history

The administration interface should provide a searchable audit history.

The audit history should cover:

- Account creation and deactivation.
- Account suspension and reactivation.
- Authentication-related administrative events.
- Role assignments.
- Permission changes.
- Organisational scope changes.
- Device registration and revocation.
- Company configuration changes.
- Security policy changes.
- Administrative session revocation.
- Backup and recovery actions.
- Software upgrades.
- Other sensitive administrative operations.

Each record should identify the person responsible, action, date and time, affected record and relevant result.

Audit records should be protected against ordinary editing or deletion.

Any authorised correction or exceptional retention action should itself be recorded.

## 49. Administrative reporting

The system should support practical administration reports.

Examples include:

**User account report**
- Active accounts.
- Disabled accounts.
- Pending activation.
- Accounts without appropriate role assignments.
- Recently changed accounts.

**Permission report**
- Users by role.
- Organisational scope.
- Elevated permissions.
- Temporary assignments.
- Permissions approaching expiry.

**Device report**
- Registered devices.
- Assigned users.
- Last synchronisation.
- Revoked devices.
- Devices requiring attention.

**Security report**
- Failed authentication activity.
- Account suspension.
- Device revocation.
- Administrative permission changes.
- Significant security warnings.

**System health report**
- Application status.
- Database status.
- Storage capacity.
- Backup status.
- Synchronisation health.
- Software versions.
- Outstanding technical warnings.

Reports should respect permissions and avoid exposing unnecessary sensitive information.

## 50. Backup, recovery and administrative continuity

The company must retain control over its administrative access and recovery arrangements.

The interface and supporting procedures should make it possible for authorised personnel to recover administrative control after:

- Loss of an administrator's device.
- Loss of access credentials.
- Server replacement.
- Database restoration.
- Serious application failure.
- Change of technical administrator.
- Company management handover.

Recovery should use documented and controlled procedures.

The system should not depend permanently on one person's private account, personal device or undocumented knowledge.

Administrative credentials, encryption keys and recovery materials should be managed separately and securely.

## 51. Administrative handover

The system should support an orderly transfer of technical and business administration responsibilities.

A handover should cover:

- Current administrators.
- Active administrative accounts.
- User and role management responsibilities.
- Company configuration.
- Server and database administration.
- Backup and recovery procedures.
- Security policies.
- Device management.
- Software installation and upgrades.
- Outstanding warnings and unresolved technical problems.
- Relevant documentation and recovery arrangements.

The previous administrator's account should not simply be deleted if historical records depend on it.

Access should be transferred or revoked through controlled account and permission changes.

## 52. Separation of development, testing and production

The administration interface and supporting procedures should distinguish development, testing and production environments.

Testing should not modify live company records.

Development and test environments should use fictitious or appropriately sanitised data.

Production changes should follow a controlled deployment process.

Database upgrades and other potentially disruptive changes should be tested before being applied to the live environment.

The system should identify which environment is currently being used to reduce the risk of accidental production changes.

## 53. Integration with common architecture

The administration interface must use the common identity, security and configuration architecture.

It should remain consistent with:

- ARC-001 — Architecture Overview.
- SEC-001 — Security and Access Architecture.
- SYNC-001 — Offline and Synchronisation Architecture.
- INF-001 — Deployment and Infrastructure.
- DM-001 — Core Data Model.
- DM-016 — User Accounts, Roles and Permissions Data Model.
- DM-017 — System Configuration, Reference Data and Business Rules Data Model.
- DM-014 — Documents, Attachments and Records Management Data Model.
- DM-015 — Notifications, Alerts and Event Management Data Model.

The interface should not introduce separate authentication systems, duplicate user identities or independent permission mechanisms for individual modules.

## 54. Testing requirements

Testing should cover:

- Creating user accounts.
- Linking accounts to employee and contractor identities.
- Activating and deactivating accounts.
- Suspending and reactivating accounts.
- Password recovery.
- Role assignment.
- Multiple roles.
- Organisational scope.
- Temporary permissions.
- Sensitive information restrictions.
- Technical administrator separation.
- Device registration and revocation.
- Session management.
- Company configuration.
- Audit history.
- Offline administrative behaviour.
- Synchronisation conflicts.
- Backup status.
- Recovery procedures.
- Software upgrade controls.
- Administrative handover.
- Development and production separation.

Testing should include server interruptions, lost devices, failed synchronisation and recovery from backup.

## 55. Final acceptance criteria

The User Accounts, Roles, Permissions and System Administration interface will be considered ready for acceptance when:

- User identities and application accounts remain distinct.
- Accounts can be created and managed securely.
- Duplicate identities can be identified.
- Roles and permissions are centrally controlled.
- Organisational scope is enforced.
- Both General Managers have appropriate company-wide business authority.
- Technical administration remains separate from business data access.
- Sensitive records receive appropriate protection.
- Temporary permissions are controlled.
- Lost or compromised devices can be revoked.
- Administrative changes are traceable.
- Company configuration is controlled.
- Technical system health is visible.
- Backup and recovery status is reliable.
- Software upgrades follow a controlled process.
- Offline administration does not create false central confirmation.
- Security changes synchronise safely.
- Recovery and handover procedures are documented.
- The interface works consistently across supported platforms.

## 56. Implementation priorities

The first implementation should prioritise:

1. Secure user identity and account management.
2. Authentication and account recovery.
3. Core roles and permission enforcement.
4. Organisational scope.
5. General Manager and Technical Administrator separation.
6. Account suspension and device revocation.
7. Administrative audit history.
8. Company configuration.
9. System health and backup visibility.
10. Advanced administration reports and recovery tools.

The implementation should be progressive.

Security and permission enforcement must be established before operational modules are granted production access.

The system should remain manageable by the company without requiring continuous external technical support.

## 57. Final document relationship

This interface specification defines how users and authorised administrators interact with the account, permission and administration capabilities of Camp Operations Manager.

It complements the common security architecture and data models rather than replacing them.

The actual security rules must be enforced by the application services and database architecture, not merely by hiding buttons or screens in the user interface.

**End of Part 4 of 4.**

**End of UI-016 — User Accounts, Roles, Permissions and System Administration Interface Design.**
