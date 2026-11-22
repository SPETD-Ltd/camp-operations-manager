# Security and Access Architecture

**Document ID:** SEC-001  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Created:** 22 November 2026  
**Parent document:** ARC-001 — Architecture Overview  
**Related document:** INF-001 — Deployment and Infrastructure Architecture

---

## 1. Purpose

This document defines the security principles, user access model, permissions, administrative authority and information protection requirements for the Camp Operations Manager.

The system will contain confidential company information, employee personal records, payroll information, operational reports, commercial information and potentially sensitive medical records.

Access must therefore be controlled according to legitimate responsibilities.

Security must be part of the system architecture from the beginning rather than added after the application has been developed.

## 2. Security objectives

The security architecture must provide:

1. Protection of confidential company information.
2. Individual accountability for users and administrators.
3. Appropriate access according to role and assignment.
4. Protection of sensitive employee and medical information.
5. Clear separation between business authority and technical administration.
6. Secure operation across Linux, macOS, Android and web clients.
7. Protection of local data when devices are offline.
8. Secure communication between clients and server.
9. Reliable audit history of important actions.
10. Controlled access for external technical support.
11. Secure backup, recovery and ownership transfer.
12. Prevention of unauthorised changes and silent removal of important records.

Security controls must be practical enough that employees can use the system without unnecessary difficulty.

## 3. Fundamental security principles

### 3.1 Individual user identity

Every person using the system must have an individual account.

Shared user accounts must not be used for ordinary operational activity.

This ensures that the system can identify who:

- Viewed restricted information.
- Created a record.
- Changed a record.
- Approved a request.
- Issued an instruction.
- Completed a task.
- Changed a permission.
- Performed an administrative action.

Where a device is shared between operational staff, each person must use their own application identity.

### 3.2 Least privilege

Users should receive only the access necessary to perform their assigned responsibilities.

Access must not be granted merely because someone works in a particular department or has a senior-sounding job title.

Permissions must reflect actual responsibilities and delegated authority.

### 3.3 Explicit authority

The system must distinguish between:

- Viewing information.
- Creating records.
- Editing records.
- Submitting requests.
- Recommending actions.
- Approving actions.
- Authorising changes.
- Performing technical administration.

Being able to view or submit something does not automatically grant permission to approve it.

### 3.4 Accountability

Important actions must be attributable to an individual user.

The system must retain relevant information about who performed an action and when.

Records must not be silently deleted or overwritten when their history is important to company operations.

### 3.5 Security without unnecessary obstruction

Security must protect company information without making ordinary work impractical.

The system should use sensible defaults, clear permission boundaries and simple authentication workflows appropriate to each device and role.

## 4. User accounts and identity

### 4.1 Account creation

Only authorised management users may create company user accounts.

Initially, the user and Kyle will control account creation and access administration.

They may delegate limited administrative tasks in the future, but sensitive access and company-wide authority must remain explicitly controlled.

### 4.2 Account information

Each account should be linked to the relevant employee or contractor identity where applicable.

The account should record:

- Unique account identifier.
- User identity.
- Employment or contractor relationship where applicable.
- Assigned role or roles.
- Department or function.
- Camp or operational scope.
- Current assignments where relevant.
- Account status.
- Creation and modification history.

The account identity must remain distinct from the person's permanent employee identity.

### 4.3 Account status

Accounts should support statuses such as:

- Active.
- Temporarily suspended.
- Disabled.
- Pending activation.

A disabled account must not be able to authenticate.

Disabling an account must not delete its historical actions or records.

### 4.4 Employee departure and role changes

When an employee leaves the company, access must be reviewed and disabled as appropriate.

Historical records must remain linked to the employee's permanent identity.

Changing an employee's occupation, camp or assignment must trigger an appropriate review of permissions.

Access should not remain unrestricted merely because the person's old role is still recorded somewhere in the system.

## 5. General Manager authority

The two General Managers must have equivalent company-wide management access, subject to their agreed business responsibilities.

Both must be able to access the complete company database from their respective management computers.

### 5.1 General Manager permissions

General Manager permissions include, according to their agreed authority:

- Company-wide operational information.
- All camps and projects.
- Employee and workforce management.
- Machinery and maintenance information.
- Inventory and purchasing information.
- Management instructions and communications.
- Operational reports and dashboards.
- Company-wide configuration and approval functions.
- Management decisions and their history.

Sensitive information, particularly clinical medical records, remains subject to separate restrictions even for General Managers.

### 5.2 Equal access and personalisation

Dashboard preferences, saved filters and individual interface settings may differ between the two General Managers.

These preferences must not silently change the underlying permissions or access to company information.

Neither General Manager should be treated as having a restricted or incomplete management database replica.

### 5.3 Management authority

The system must preserve the authority of the General Managers over company-wide priorities, resource allocation, appointments, approvals and sensitive management decisions.

Operational personnel may submit proposals and recommendations.

The application must not convert a recommendation into an approved management decision automatically.

## 6. Operational roles and permissions

Permissions must reflect actual responsibilities and current assignments.

The following are initial role definitions. Detailed permission matrices will be developed separately.

### 6.1 Team Leaders

Team Leaders have technical and operational responsibility for their assigned projects or teams.

They may:

- View relevant project information.
- Coordinate technical work.
- Provide technical instructions within their responsibility.
- Recommend workforce and machinery requirements.
- Submit material and equipment requests.
- Report progress, delays and problems.
- Propose project plan changes.
- Raise safety concerns.
- Stop unsafe work.
- Provide practical assessments of operator competence.

They do not automatically have authority to:

- Reallocate company-wide workforce.
- Approve purchases.
- Change company-wide project priorities.
- Override management decisions.
- Approve payroll.
- Restore suspended machinery or operator authorisations.

### 6.2 Team Clerks

Team Clerks have administrative coordination responsibilities for their assigned projects, missions or teams.

They may:

- View relevant workforce and project records.
- Coordinate administrative activities.
- Record attendance within their authorised scope.
- Submit requests.
- Coordinate permitted temporary workforce transfers.
- Acknowledge management instructions.
- Submit consolidated reports.
- Record materials and equipment requirements.
- Approve stock allocation within an explicitly delegated limit.
- Raise and respond to safety concerns.
- Stop unsafe work.
- Suspend an operator's authorisation where immediate action is necessary.

Their permissions must be limited to their current assignments.

They must not automatically receive access to every project or employee record in the company.

They cannot purchase goods or approve spending beyond delegated authority.

### 6.3 Mechanics

Mechanics require access to machinery, maintenance, repair and workshop information.

They may:

- View machine records.
- Record inspections and defects.
- Create and update repair records.
- Record parts requirements.
- Coordinate workshop activities.
- Record maintenance and repair work.
- Assess machinery condition.
- Restrict machinery use when necessary.
- Return machinery to service after ordinary repairs within their responsibility.
- Report significant faults and operational implications.

Mechanics do not automatically receive access to payroll, medical records, confidential personnel information or unrelated company financial information.

### 6.4 Storekeeper

The Storekeeper requires access to warehouse and inventory functions.

They may:

- View stock records.
- Record physical deliveries.
- Record stock issues and returns.
- Record transfers and stock counts.
- Record discrepancies, damage and missing items.
- Confirm actual quantities received or issued.
- Maintain item and storage-location records.
- Report shortages and unusual stock movements.

The Storekeeper records physical stock activity.

This does not automatically grant purchasing authority or permission to approve expenditure.

### 6.5 Cooks and kitchen staff

Kitchen users require a simple interface for their food-related responsibilities.

They may:

- View relevant food stock.
- Record food requirements.
- Submit food requests.
- Confirm deliveries.
- Report shortages or unsuitable deliveries.
- View relevant camp headcount and meal information.

They should not receive access to general warehouse purchasing, payroll or confidential employee information.

The interface must accommodate users with limited reading and writing ability.

### 6.6 Other operational personnel

Other employees and contractors should receive only the functions needed for their work.

Examples include:

- Viewing assigned instructions.
- Submitting operational reports.
- Reporting machinery defects.
- Recording assigned work.
- Viewing relevant safety information.
- Acknowledging tasks or instructions.

Access should be limited to the relevant role, assignment and information.

## 7. Role, assignment and scope controls

A role alone is not always sufficient to determine access.

The system must consider the user's current assignment and operational responsibility.

### 7.1 Assignment-based permissions

For example, a Team Clerk assigned to one project should normally see the information necessary for that project and its assigned workforce.

When the assignment changes, the user's access must change accordingly.

The history of previous assignments must remain available to authorised management.

### 7.2 Temporary permissions

Temporary additional access may be necessary when a person covers another role or assists another team.

Such access should:

- Have a clear business reason.
- Identify who authorised it.
- Specify the permitted scope.
- Have an expiry or review point.
- Be recorded in the audit history.

Temporary access must not become permanent accidentally.

### 7.3 Multiple roles

An individual may hold more than one legitimate responsibility.

The system should support multiple assigned roles without creating duplicate user accounts.

Permissions must be evaluated carefully so that one role does not unintentionally grant unrestricted access to unrelated information.

## 8. Business authority versus technical administration

This distinction is fundamental.

The authority to manage company operations is separate from the technical authority to maintain the server and application.

### 8.1 Business administration

Business administration includes:

- Creating and disabling user accounts.
- Assigning business roles.
- Assigning operational responsibilities.
- Setting approval limits.
- Authorising sensitive information access.
- Managing company-wide settings.
- Approving operational decisions.

These functions are controlled by the authorised General Managers.

### 8.2 Technical administration

Technical administration includes:

- Operating system maintenance.
- Server configuration.
- Database maintenance.
- Application deployment.
- Network configuration.
- Backup and recovery.
- Monitoring and troubleshooting.
- Security updates.

Technical administrators must not automatically receive business authority.

### 8.3 Separation of access

Linux root access, database administration and application business permissions must be treated as separate security boundaries.

Possessing technical credentials must not be treated as ordinary permission to browse employee records, payroll or clinical information.

Where technical maintenance could expose confidential data, access must be restricted, justified and audited.

### 8.4 Administrative recovery

The company must have a documented method to recover administrative access if an authorised administrator becomes unavailable.

Recovery credentials and procedures must remain under company control.

There must be no undocumented personal master account or hidden access mechanism.

## 9. Protection of sensitive employee information

Employee information must be protected according to its sensitivity and legitimate business use.

The system must not treat every employee record as equally accessible.

### 9.1 Ordinary employee information

General employee records may include:

- Name and photograph.
- Company ID.
- Occupation.
- Employment status.
- Camp and department.
- Contact information.
- Skills and experience.
- Relevant licences and authorisations.
- Employment history.

Access must be limited to users with a legitimate operational, administrative or management need.

### 9.2 Payroll and financial employee information

Payroll information requires additional access restrictions.

This includes:

- Pay rates.
- Attendance calculations.
- Overtime.
- Deductions.
- Advances and payment history.
- Payslips.
- NPF and tax information.

Access should be limited to authorised management and designated payroll or accounting personnel.

Operational supervisors should not automatically see individual pay rates or confidential financial details.

### 9.3 Medical information

Medical records require the highest level of employee-data protection.

Clinical information must be stored separately from ordinary employee and operational records, with strict access controls.

The intended access principles are:

- Clinical staff may access the medical records required for their work.
- General Managers may access relevant work-related fitness information and restrictions.
- Supervisors may receive relevant safety restrictions or work limitations.
- Payroll and accounting personnel must not access clinical records.
- Ordinary technical support personnel must not have routine access to clinical information.

Medical records must be encrypted, access-controlled and audited.

### 9.4 Emergency access

An exceptional emergency may require access to information that would normally be restricted.

Any emergency access mechanism must be explicitly designed.

It should require a legitimate reason, record the person accessing the information and create an auditable event.

Emergency access must not become a general permission.

### 9.5 Medical information in operational records

Operational records should contain only the information necessary for safe work.

For example, a supervisor may need to know that an employee must not operate a particular machine.

The supervisor does not need access to the employee's diagnosis or complete clinical history.

## 10. Authentication

Authentication establishes that a person or device is authorised to access the system.

### 10.1 Individual authentication

Each user must authenticate using an individual account.

The application must not rely solely on the physical possession of a shared device to establish user identity.

### 10.2 Password protection

The system should use secure password handling.

Passwords must never be stored in readable form.

Authentication data must be protected in transit and at rest.

The application should support appropriate password recovery and account recovery procedures.

### 10.3 Additional authentication protection

Multi-factor authentication should be considered for:

- General Manager accounts.
- Technical administrators.
- Sensitive employee-data access.
- Remote access.
- Security configuration and recovery functions.

The chosen method must remain practical in locations with unreliable internet connectivity.

Offline authentication must be designed carefully so that disconnected management computers can still be used securely without relying on a live central login service.

### 10.4 Session protection

Applications should protect unattended sessions.

The design should support:

- Automatic locking after an appropriate idle period.
- Manual logout.
- Reauthentication for sensitive actions.
- Revocation of sessions when access is disabled.
- Secure handling of authentication tokens.

The exact timeout periods will be established during implementation.

## 11. Device security

Every device accessing company information must be treated as a potential source of data exposure if lost, stolen or compromised.

### 11.1 General Manager computers

The Linux and macOS management computers contain complete local database replicas.

They must therefore receive stronger protection than ordinary operational devices.

Required controls include:

- Full-disk encryption.
- Individual operating-system accounts.
- Application authentication.
- Automatic screen locking.
- Secure recovery arrangements.
- Controlled software installation.
- Regular security updates.
- Secure disposal or reassignment procedures.

### 11.2 Android operational devices

Android devices should use:

- Device identification.
- Application authentication.
- Secure local storage.
- Appropriate screen locking.
- Encrypted storage where supported.
- Restricted access to company data.
- Remote access revocation.
- Secure logout and reassignment procedures.

### 11.3 Lost or stolen devices

If a device is lost or stolen:

1. The incident must be reported.
2. The device's company access must be revoked where possible.
3. Relevant user sessions and credentials must be reviewed.
4. The potential exposure of locally stored information must be assessed.
5. A replacement device must be registered and secured.
6. Any required incident record must be retained.

Remote revocation must not depend on the lost device reconnecting before management can disable its future access.

### 11.4 Device reassignment

Before a device is assigned to another user:

- The previous user's access must be removed.
- Locally stored company information must be securely cleared or rebuilt.
- The new user must authenticate individually.
- The new assignment must be recorded.

## 12. Encryption and data protection

Encryption must protect company information against unauthorised access.

### 12.1 Data in transit

Communication between applications, servers, management computers, devices and remote services must use secure encrypted connections.

Sensitive services must not transmit credentials or confidential records through unprotected connections.

### 12.2 Data at rest

Sensitive data stored on devices and servers must receive appropriate encryption protection.

The complete local replicas on both General Manager computers require full-disk encryption.

The central server, NAS and operational devices must also use appropriate storage protection.

### 12.3 Backup encryption

Off-site backups must be encrypted.

Encryption keys must be protected separately from the backup copies.

The company must retain a documented recovery process.

### 12.4 Key management

Encryption keys and recovery credentials must remain under company control.

They must not depend exclusively on one person's memory, personal account or personal computer.

Recovery procedures must be documented and periodically tested.

### 12.5 Data disposal

Company data must not remain accessible when equipment is retired, reassigned or disposed of.

Storage media containing confidential company information must be securely erased or physically destroyed using an appropriate method.

## 13. Audit history and accountability

Important company actions must be recorded in an audit history.

The audit system must provide reliable evidence of who performed an action and when.

### 13.1 Actions requiring audit records

The system should record, as appropriate:

- User account creation and disabling.
- Role and permission changes.
- Access to restricted information.
- Changes to employee records.
- Changes to pay rates and payroll settings.
- Attendance and payroll corrections.
- Approval and rejection decisions.
- Management instructions.
- Project plan changes.
- Stock adjustments.
- Machinery authorisation changes.
- Security configuration changes.
- Technical administration.
- Backup and recovery events.
- Emergency access to restricted information.

### 13.2 Audit record contents

An audit record should include:

- User or service identity.
- Date and time.
- Action performed.
- Relevant record identifier.
- Previous and new values where appropriate.
- Reason or explanation where required.
- Device or application source where available.
- Approval or authorisation reference where relevant.

### 13.3 Audit protection

Ordinary users must not be able to alter or delete audit history.

Audit records must be protected against accidental modification and unauthorised access.

Audit history must remain available after an employee leaves the company or an account is disabled.

### 13.4 Offline actions

Actions performed offline must retain their original local event information.

When synchronised, the system must preserve the distinction between:

- When the action occurred.
- When the device synchronised it.
- When the central server accepted it.

A delayed upload must not falsely appear to be a newly performed action.

## 14. External technical support

The company may require external technical support during development, deployment or future maintenance.

External support must be controlled.

### 14.1 Authorised access

External technicians must not automatically receive unrestricted access to company information.

Access must be:

- Approved by authorised management.
- Limited to the work required.
- Time-limited where practical.
- Recorded.
- Revocable.

### 14.2 Production access

Changes to production systems must follow an approved procedure.

Where practical, development and testing should take place in a separate environment using fictitious or sanitised data.

Production changes must be documented and recoverable.

### 14.3 Sensitive information

Technical support should use diagnostic information that does not expose unnecessary employee or company data.

Access to medical, payroll and other sensitive information must require separate explicit authorisation where genuinely necessary.

### 14.4 Future handover

Technical access must be transferable to future company-appointed personnel.

Company credentials, source code, configuration, encryption keys and recovery procedures must not remain under the exclusive control of an external technician.

## 15. Security incident management

The system and company procedures must support reporting and handling security incidents.

Examples include:

- Lost or stolen devices.
- Suspected unauthorised access.
- Compromised user accounts.
- Unusual access to restricted information.
- Malware or suspicious software.
- Database tampering.
- Exposure of confidential records.
- Failed backup or recovery arrangements.
- Unauthorised changes to permissions.

### 15.1 Incident recording

An incident record should capture:

- Date and time reported.
- Person reporting.
- Affected system, account or device.
- Description of the suspected problem.
- Immediate action taken.
- Responsible person.
- Investigation and findings.
- Corrective action.
- Closure and review.

### 15.2 Immediate containment

Where necessary, authorised personnel must be able to:

- Disable an account.
- Revoke a device.
- Terminate sessions.
- Restrict remote access.
- Isolate an affected service.
- Preserve relevant evidence.

Containment must not unnecessarily destroy records needed for investigation or recovery.

### 15.3 Management notification

Serious security incidents must be reported to the General Managers promptly.

The system should distinguish security incidents from ordinary operational problems.

## 16. Security configuration and maintenance

Security settings must be maintained as part of normal system administration.

The system should support:

- Controlled security configuration.
- Documented updates.
- Dependency and vulnerability review.
- Backup and recovery testing.
- Account and permission reviews.
- Device inventory.
- Secure configuration of new installations.
- Review of administrative access.

Security updates must be tested appropriately before production deployment.

Changes must not be made casually on a live production system.

## 17. Security testing

Security must be tested throughout development and before production acceptance.

Testing should include:

### 17.1 Permission testing

Verify that:

- Users cannot access unrelated projects without authority.
- Team Clerks are limited to their assignments.
- Mechanics cannot access unrelated confidential records.
- Storekeepers cannot approve purchases merely because they manage stock.
- Cooks cannot access general payroll or personnel records.
- Restricted medical records remain inaccessible to unauthorised users.
- Disabling an account prevents further authentication.

### 17.2 Device testing

Test:

- Lost-device revocation.
- Local data protection.
- Session expiry and locking.
- Device reassignment.
- Offline authentication.
- Recovery of management computers.

### 17.3 Network and application testing

Test:

- Encrypted connections.
- Unauthorised connection attempts.
- Remote-access restrictions.
- Application permission enforcement.
- Protection against unauthorised changes.
- Secure behaviour during network interruptions.

### 17.4 Audit testing

Verify that important actions are recorded correctly.

Confirm that ordinary users cannot alter or delete protected audit records.

Test delayed offline uploads to ensure original action times are preserved.

### 17.5 Recovery testing

Test recovery of:

- User accounts.
- Permission configuration.
- Encryption keys.
- Database backups.
- Local replicas.
- Lost or damaged devices.

## 18. Outstanding security decisions

The following matters require detailed design and validation:

1. Final authentication method.
2. Multi-factor authentication method for management and administrators.
3. Offline authentication and session rules.
4. Exact role and permission matrix.
5. Detailed project and assignment access rules.
6. Medical-record access and emergency procedure.
7. Encryption methods and key-management arrangement.
8. Device-management and remote-revocation technology.
9. Audit retention and protection.
10. External support access procedure.
11. Security incident response responsibilities.
12. Security update and vulnerability-management process.

These matters must be recorded in the Open Questions Register and relevant detailed design documents.

## 19. Security acceptance criteria

The security architecture will be ready for formal approval when:

- Every user has an identifiable account.
- Role and assignment-based permissions are defined.
- Both General Managers have the required company-wide management access.
- Business authority and technical administration are separated.
- Sensitive employee information is protected.
- Medical information has strict access controls.
- Authentication and offline access are designed.
- Device security and revocation are addressed.
- Encryption and key recovery are documented.
- Audit history is protected.
- External technical support is controlled.
- Security incident procedures are established.
- Permission and recovery testing has been completed.
- Outstanding security decisions are recorded.

Formal approval must be recorded separately.

---

**End of Security and Access Architecture — Version 0.1 Working Draft**

**Document ID:** SEC-001

**Save location:**

`01_Architecture/Security_and_Access/Security_and_Access_Architecture.md`

**Review note:** This document establishes the initial security and access architecture. It defines the intended authority boundaries and information-protection requirements but does not constitute final approval of authentication technology, encryption implementation or the detailed permission matrix. These must be validated before production deployment.
