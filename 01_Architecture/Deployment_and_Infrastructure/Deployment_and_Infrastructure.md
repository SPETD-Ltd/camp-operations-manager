# Deployment and Infrastructure Architecture

**Document ID:** INF-001  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Created:** 22 November 2026  
**Parent document:** ARC-001 — Architecture Overview

---

## 1. Purpose

This document defines the proposed physical infrastructure, server deployment, network connectivity, backup arrangements and operational resilience required by the Camp Operations Manager.

It expands the infrastructure principles established in the System Architecture Overview.

Its purpose is to ensure that the system can operate reliably across the company's camps, including periods when internet connectivity, electricity or the central server is unavailable.

The infrastructure must be practical for the company's actual working environment, maintainable by future personnel and capable of growing with the operation.

## 2. Infrastructure objectives

The infrastructure must provide:

1. One authoritative central company database.
2. Complete local database replicas for both General Managers.
3. Reliable local operation at each camp.
4. Secure connectivity between users, devices and the central server.
5. Offline operation during internet or server interruptions.
6. Automatic synchronisation when connections return.
7. Reliable local and off-site backups.
8. Controlled recovery from server or hardware failure.
9. Secure remote management.
10. A migration path from temporary laptop hosting to dedicated server hardware.

The design must avoid unnecessary complexity and single points of failure wherever practical.

## 3. Physical operating environment

### 3.1 Company camps

The company currently operates two camps:

- Camp 1.
- Camp 2.

Each camp has its own Starlink connection and local Wi-Fi network.

The camps are too far apart to operate as one practical local wireless network.

The infrastructure must therefore treat each camp as an independent local network while allowing authorised communication with the central system.

### 3.2 Connectivity limitations

The central server cannot depend on a wired Ethernet connection to a camp router.

The available server connection is expected to use Wi-Fi.

The architecture must not assume continuous internet connectivity.

Starlink outages, local network interruptions, generator failures and other power interruptions must not cause loss of locally saved operational records.

### 3.3 Operational devices

Operational staff will use Android phones or tablets.

These devices are expected to return to the office at the end of the working shift, where they can connect to the dedicated office Wi-Fi network.

The office network will provide an opportunity for automatic synchronisation and charging.

Devices must be collected and secured overnight because equipment left unattended may disappear.

## 4. Proposed infrastructure arrangement

The working arrangement consists of:

- One central company server.
- One local backup NAS connected directly to the server.
- A separate Starlink/Wi-Fi network at each camp.
- A dedicated office Wi-Fi network for operational device synchronisation.
- Two General Manager computers, each maintaining a complete local database replica.
- Android operational devices with local data storage and synchronisation queues.
- Encrypted off-site backup storage in Singapore.

The central server remains the authoritative source of company data.

The General Manager computers maintain complete local database replicas so that both managers retain access to the company's records when disconnected.

Operational devices maintain the local data necessary for their assigned responsibilities.

### 4.1 Initial deployment

The first deployment may use the user's existing laptop as the central server.

This is a temporary hosting arrangement intended to allow development, testing and initial operation without immediately purchasing dedicated server hardware.

The software architecture must nevertheless be designed for the eventual production deployment.

The application must not become dependent on the physical identity, operating system configuration or personal files of the initial laptop.

### 4.2 Future dedicated server

The intended production arrangement is a dedicated company-controlled server laptop or other suitable server hardware.

The final hardware choice will be based on:

- Reliability.
- Storage capacity.
- Power consumption.
- Cooling.
- Battery or UPS support.
- Maintenance requirements.
- Availability of replacement parts.
- Long-term support.

Migration must preserve company records, application configuration, attachments, permissions and audit history.

It must not require redesigning the application.

## 5. Server responsibilities

The central server will host the authoritative company services.

Expected responsibilities include:

- Central database.
- Application backend and business rules.
- User authentication and permissions.
- Synchronisation services.
- File and attachment management.
- Report generation services.
- Integration services.
- Audit history.
- Backup coordination.
- System health monitoring.

The server must not be treated as an ordinary desktop computer that happens to contain the database.

Its configuration, data storage, backups, updates and recovery procedures must be documented and controlled.

### 5.1 Server operating system

Rocky Linux is the preferred working candidate for the production server operating system.

This remains subject to technical validation.

The server installation should be minimal and dedicated to its responsibilities.

Unnecessary desktop software and services should not be installed.

### 5.2 Server storage

Application code, configuration, database files, attachments and backups must have clearly separated storage arrangements.

This separation will make migration, backup, restoration and maintenance safer.

Storage capacity must allow for growth in:

- Employee records.
- Operational records.
- Photographs.
- Voice recordings.
- Documents.
- Reports.
- Future modules.

Storage monitoring must warn management before capacity becomes critical.

### 5.3 Server administration

Initially, the user will be responsible for technical administration.

Kyle may gradually take on additional responsibilities.

Administrative procedures must be documented so that a competent replacement can maintain the system after the user's eventual retirement or transfer of ownership.

## 6. Server power and resilience

Power interruptions are a normal infrastructure consideration in the company's operating environment.

The server arrangement should minimise disruption and reduce the risk of database corruption or hardware damage.

### 6.1 Laptop-based server power

The initial preference is to use a laptop as the server because its internal battery can provide temporary power during generator interruptions.

This is useful protection against short power failures, but it is not a substitute for proper power protection and backups.

The server must be configured to:

- Continue operating safely during short interruptions.
- Monitor battery and power status.
- Shut down cleanly when battery capacity becomes critically low.
- Avoid automatic power-on behaviour that could create unsafe recovery conditions.
- Resume services safely after restart.

### 6.2 Future power protection

The dedicated server arrangement should include suitable power protection.

A UPS or equivalent protected power arrangement may be required for the server and NAS.

The final design must consider:

- Generator interruptions.
- Voltage fluctuations.
- Sudden power loss.
- Battery condition.
- Safe shutdown.
- NAS protection.

The server and NAS should not lose power simultaneously without a controlled shutdown opportunity where practical.

### 6.3 Cooling and physical protection

The server must be installed in a suitable location with:

- Adequate ventilation.
- Protection from rain and water.
- Protection from dust and accidental damage.
- Restricted physical access.
- Reasonable temperature control.
- Safe power and network connections.

The installation must be practical for camp conditions.

## 7. Network architecture

The network design must accommodate independent camp networks while preserving one coherent company system.

### 7.1 Camp 1 network

Camp 1 has its own Starlink connection and Wi-Fi network.

Devices connected to this network must be able to reach the central server when the required connection is available.

If the server or internet connection is unavailable, devices must continue using their permitted local data and synchronisation queues.

### 7.2 Camp 2 network

Camp 2 has its own independent Starlink connection and Wi-Fi network.

It must operate independently of Camp 1's local network.

A failure of one camp's Starlink connection must not prevent users at the other camp from continuing to operate.

### 7.3 Independent network operation

The two camp networks must not be treated as though they share one continuous local network.

Communication between them should use the secure central services or another explicitly designed secure connection.

The system must not depend on a permanent direct wireless link between the camps.

### 7.4 Dedicated office Wi-Fi

A dedicated office Wi-Fi network is intended to provide a predictable connection point for operational devices.

At the end of a shift, devices should be returned to the office, connected to this network and synchronised automatically.

The office network should support:

- Secure device authentication.
- Access to the appropriate company services.
- Reliable local transfer of operational records.
- Upload of photographs and recordings.
- Charging and overnight device storage.

The office network must not provide unrestricted access to server administration or confidential company data.

## 8. Network security and segmentation

The network must separate ordinary user access from sensitive infrastructure services.

The detailed configuration will be designed during implementation, but the intended principles are:

- Server administration is restricted to authorised administrators.
- NAS administration is restricted.
- Operational devices receive only the access required for their roles.
- Guest or personal devices do not receive unrestricted company network access.
- Backup traffic is separated or restricted where practical.
- Database services are not exposed directly to ordinary camp Wi-Fi users.
- Remote access uses secure private connectivity.

Network access should be logged where appropriate.

The system must remain usable without exposing internal services to the public internet.

## 9. NAS and local backup network

The company NAS is intended to provide local versioned backups of the central system.

### 9.1 Direct server connection

The NAS should connect directly to the server through a separate Ethernet connection.

This creates a dedicated backup link rather than relying on ordinary camp Wi-Fi traffic.

The NAS connection should remain isolated from general operational device access.

### 9.2 NAS responsibilities

The NAS will store protected backup copies of:

- Database records.
- Application-related configuration required for recovery.
- Employee and operational documents.
- Photographs.
- Voice recordings.
- Other company attachments.

Backup retention and versioning must protect against accidental deletion and corruption.

The NAS must not be treated as the authoritative live database.

### 9.3 NAS administration

Access to the NAS must be restricted.

Ordinary users and operational devices must not be able to modify or delete backup archives.

Backup credentials and encryption keys must be protected separately.

The NAS should provide monitoring for:

- Disk health.
- Available storage.
- Backup completion.
- Failed backup jobs.
- Unexpected disconnection.
- Temperature or hardware warnings where supported.

## 10. Secure remote connectivity

The company requires secure access to central services from both camps and from authorised management computers when away from the local office network.

### 10.1 Private access

The working recommendation is a VPN-style private access layer.

The exact technology remains open for evaluation.

The design should avoid exposing the database or administrative interfaces directly to the public internet.

### 10.2 Remote access requirements

Remote connectivity must support:

- Authentication of individual authorised users or devices.
- Encrypted communication.
- Revocation of lost or compromised access.
- Restricted administrative access.
- Connection monitoring.
- Reliable reconnection after interruptions.

Remote connectivity must not be required for ordinary offline work.

### 10.3 Internet outages

If Starlink or another internet connection becomes unavailable:

- Locally available records remain accessible.
- Local changes remain saved.
- Synchronisation queues remain intact.
- Users can continue permitted work.
- Pending changes are transmitted when connectivity returns.

No user should be told that a record is centrally synchronised when it has only been saved locally.

## 11. General Manager computers

Both General Managers must have a complete local copy of the company database on their own computers.

This is a fundamental architectural requirement.

The two management computers are:

- The user's Linux computer.
- Kyle's macOS computer.

Both are first-class supported management platforms.

### 11.1 Complete local replicas

Each General Manager computer must maintain a complete local database replica.

The replica must include the company's operational records, including:

- Employee records.
- Attendance and payroll information.
- Projects and workforce assignments.
- Machinery and maintenance records.
- Inventory and stock movements.
- Communications and instructions.
- Reports and documents.
- Management history and audit records.

The precise policy for downloading and retaining all large attachments locally remains open.

The database replica itself must not be a selective management summary.

### 11.2 Offline management

When disconnected from the central server, either General Manager must be able to access the locally available company database.

Permitted changes must be saved locally and queued for synchronisation.

The application must clearly distinguish local changes from centrally accepted changes.

### 11.3 Security

The management computers must use appropriate local security.

The Linux computer should use full-disk encryption.

The macOS computer should use FileVault or an equivalent supported protection.

Both computers require:

- Individual operating-system accounts.
- Application authentication.
- Screen locking.
- Secure recovery arrangements.
- Protection against unauthorised access.
- Controlled handling of company data.

### 11.4 Replica integrity

The system must monitor the health and synchronisation status of both replicas.

A replica that has not synchronised recently must display its last successful synchronisation time.

The system must not silently discard locally saved changes when the central server becomes available again.

## 12. Operational devices

Android phones and tablets will be used by operational personnel.

These devices are not intended to contain complete company database replicas.

They should receive only the information necessary for their assigned responsibilities.

### 12.1 Local operational data

Depending on the user's role and assignment, a device may contain:

- Assigned projects and teams.
- Management instructions.
- Workforce information.
- Attendance records.
- Machinery information.
- Stock requests.
- Operational reports.
- Relevant photographs and documents.

Access must be limited according to the user's responsibilities.

### 12.2 End-of-shift return

Operational devices are expected to return to the office at the end of the shift.

The normal process should be:

1. Device returned and connected to office Wi-Fi.
2. Application checks pending changes.
3. Essential operational records synchronise.
4. Confirmation is received from the central system.
5. Photographs, audio and other attachments upload.
6. Interrupted uploads remain queued for later.
7. Device is charged and secured overnight.

The application should make incomplete synchronisation obvious.

### 12.3 Device assignment and accountability

Each operational device should have a unique identity and an assigned user or department.

The system should support:

- Device registration.
- Assignment and return records.
- Identification of the last known user.
- Revocation of lost devices.
- Protection of locally stored data.
- Secure application access.

Device collection and overnight storage are operational responsibilities, not merely technical settings.

## 13. Off-site backup infrastructure

The company intends to maintain an encrypted off-site backup at a company-controlled NAS in Singapore.

This provides protection if the camp server and local NAS are both lost or damaged.

### 13.1 Transfer arrangement

The off-site backup will use the available Starlink internet connection.

Transfers must be designed for potentially unreliable connectivity.

The system should:

- Resume interrupted transfers.
- Verify completed transfers.
- Preserve backup versions.
- Avoid unnecessary repeated uploads.
- Report failed or incomplete backups.
- Monitor the age of the most recent successful backup.

### 13.2 Backup encryption

Off-site backup data must be encrypted before or during transfer using an appropriate secure method.

Encryption keys must not be stored only alongside the encrypted backup.

Recovery arrangements must be company-controlled and documented.

Losing the encryption keys must not make all company backups permanently inaccessible.

### 13.3 Company ownership

The off-site backup arrangement must belong to the company.

It must not depend on the user's personal account, personal subscription or continued employment.

The company must retain control of:

- Storage access.
- Backup credentials.
- Encryption keys.
- Recovery procedures.
- Administrative ownership.

## 14. Server migration

The initial laptop server must be replaceable by dedicated company hardware without changing the fundamental system architecture.

### 14.1 Migration requirements

Migration must preserve:

- Database records.
- Attachments and documents.
- User accounts and permissions.
- Configuration.
- Audit history.
- Synchronisation state.
- Backup history where applicable.

### 14.2 Migration procedure

The migration procedure must include:

1. Preparing and validating the new server.
2. Creating and verifying a complete backup.
3. Temporarily controlling writes to the old server.
4. Transferring database and attachment data.
5. Validating the transferred data.
6. Starting the new services.
7. Confirming client connectivity.
8. Confirming synchronisation.
9. Monitoring the new deployment.
10. Retaining the old server safely until migration acceptance.

The exact downtime and cutover method will be defined during implementation.

Migration must not create two independent authoritative databases.

## 15. Disaster recovery

The company must have documented procedures for major infrastructure failures.

### 15.1 Primary server failure

If the central server fails:

- The failure must be identified.
- Both General Managers retain their local replicas.
- Operational devices continue permitted offline work.
- The backup and recovery state is assessed.
- A controlled recovery or failover procedure is initiated.

The user's laptop may be used as a temporary recovery server if the primary server is unavailable and the controlled failover requirements are satisfied.

### 15.2 Local NAS failure

If the local NAS fails:

- The system must alert authorised management.
- The central database should continue operating if otherwise healthy.
- Backups must not be silently reported as successful.
- The off-site backup remains an additional recovery source.
- The local backup arrangement must be restored and verified.

### 15.3 Camp network or internet failure

A camp network failure must not erase local work.

Devices and management computers continue using their permitted local records.

Synchronisation resumes when connectivity is restored.

### 15.4 Loss of a management computer

If either management computer is lost, stolen or damaged:

- Access credentials must be reviewed and revoked where necessary.
- The local replica must be considered potentially exposed.
- A replacement computer must be secured.
- The company database replica must be restored or rebuilt from an authorised source.
- Pending changes must be reconciled before the lost computer's data is discarded.

### 15.5 Recovery testing

Recovery procedures must be tested before the system is considered production-ready.

Testing should include:

- Database restoration.
- Attachment restoration.
- Full server replacement.
- Management replica recovery.
- NAS recovery.
- Off-site backup restoration.
- Controlled failover and return to the primary server.

A successful backup job alone does not prove that the company can recover.

## 16. Infrastructure monitoring and alerts

The infrastructure must be monitored continuously where practical.

The purpose is to identify problems before they cause data loss or operational disruption.

### 16.1 Server monitoring

The system should monitor:

- Server availability.
- Processor and memory usage.
- Disk capacity.
- Disk health.
- Temperature.
- Battery and power status where applicable.
- Database health.
- Application service status.
- Unexpected shutdowns.

### 16.2 Network monitoring

Monitoring should include:

- Camp 1 connectivity.
- Camp 2 connectivity.
- Office Wi-Fi availability.
- Server network connectivity.
- NAS connection.
- Remote backup connectivity.
- Synchronisation failures.

A Starlink outage should be distinguished from a failure of the company's internal server or application.

### 16.3 Backup monitoring

The system should report:

- Last successful local backup.
- Last successful off-site backup.
- Failed backup jobs.
- Incomplete transfers.
- Storage capacity warnings.
- NAS disk health warnings.
- Backup verification failures.

A backup that is overdue or has failed must remain visible until the problem is resolved.

### 16.4 Alert priorities

Alerts should distinguish between:

**Critical:** Immediate attention required, such as suspected database corruption, disk failure or a failed recovery arrangement.

**Warning:** A problem requiring attention but not necessarily immediate operational intervention, such as declining storage capacity or a backup becoming overdue.

**Informational:** Routine status, successful backup completion or planned maintenance.

Technical system alerts must remain separate from operational alerts on management dashboards.

## 17. Infrastructure capacity and growth

The infrastructure must support the expected expansion of the company.

The workforce is expected to grow substantially, potentially reaching 300 or more employees as additional logging areas become operational.

The system must also accommodate increasing numbers of:

- Projects.
- Machinery and vehicles.
- Operational devices.
- Photographs and recordings.
- Documents and reports.
- Users and simultaneous connections.

### 17.1 Capacity planning

Hardware must be sized according to measured and expected workloads.

The design must consider:

- Database size.
- Attachment storage.
- Synchronisation traffic.
- Concurrent users.
- Backup processing.
- Report generation.
- Future financial modules.
- Retention requirements.

The final server, NAS and network specifications must be based on testing rather than guesswork.

### 17.2 Expandable storage

Storage must be expandable without requiring a redesign of the application.

Database storage and large media attachments should be managed separately where appropriate.

The system should provide early warnings when storage capacity approaches its defined limits.

### 17.3 Network capacity

Network design must account for photographs, voice recordings and other large attachments.

Large media transfers must not unnecessarily delay essential operational synchronisation.

The system should support resumable uploads and controlled transfer priorities.

## 18. Infrastructure implementation phases

Infrastructure deployment should proceed in stages.

### Phase 1 — Development environment

- Establish the development server environment.
- Create separate test and development data.
- Validate database and backend operation.
- Establish source-code and configuration management.
- Test basic client connectivity.

### Phase 2 — Initial central server

- Configure the initial server laptop.
- Establish the central database.
- Configure secure access.
- Establish basic monitoring.
- Configure initial local backup procedures.

### Phase 3 — Management computers

- Configure the Linux management client.
- Configure the macOS management client.
- Establish complete local database replicas.
- Test offline operation.
- Test synchronisation and conflict handling.

### Phase 4 — Camp and operational devices

- Configure secure camp connectivity.
- Establish the office Wi-Fi synchronisation arrangement.
- Register Android devices.
- Test end-of-shift synchronisation.
- Test interrupted connections and uploads.

### Phase 5 — Backup and recovery

- Configure the company NAS.
- Establish versioned local backups.
- Configure encrypted off-site backups.
- Test database and attachment restoration.
- Test recovery procedures.

### Phase 6 — Dedicated production server

- Select and prepare dedicated hardware.
- Install the production server environment.
- Migrate the system from the initial laptop.
- Validate all services and replicas.
- Test controlled failover and recovery.
- Document the accepted production arrangement.

The sequence may be adjusted as technical dependencies become clear.

No production hardware purchase or installation is authorised merely by this working document.

## 19. Infrastructure ownership and responsibilities

The infrastructure must remain under company control.

Responsibilities should be clearly documented.

### 19.1 General Managers

The General Managers retain business authority over the system.

They control authorised access, company information and operational decisions according to their agreed responsibilities.

### 19.2 Technical administration

Initially, the user is responsible for technical administration.

Kyle may be trained to take over or share these duties.

Technical administration includes:

- Server maintenance.
- Application deployment.
- Backup monitoring.
- Recovery procedures.
- Network and access configuration.
- System updates.
- Technical documentation.

Technical administration does not automatically grant authority to make business decisions or access restricted employee information.

### 19.3 Future technical support

The system must be maintainable by future technical personnel.

Documentation must explain:

- How the infrastructure is installed.
- How services are started and stopped.
- How backups are checked.
- How recovery is performed.
- How updates are applied.
- How users and devices are managed.
- How to diagnose common problems.
- How ownership and credentials are transferred.

The company must not become dependent on an undocumented personal arrangement with an external technician.

## 20. Outstanding infrastructure decisions

The following matters remain open for detailed design and validation:

1. Final server laptop or dedicated hardware specification.
2. Final production server operating system.
3. Server battery and UPS arrangement.
4. Physical server location and environmental protection.
5. Exact camp network topology.
6. Dedicated office Wi-Fi hardware and configuration.
7. Network segmentation and firewall rules.
8. Private remote-access technology.
9. NAS hardware, capacity and disk configuration.
10. Off-site NAS configuration and ownership arrangements.
11. Backup frequency and retention periods.
12. Encryption and recovery-key management.
13. Server failover and split-brain prevention mechanism.
14. Attachment replication policy for General Manager computers.
15. Recovery time and acceptable data-loss objectives.
16. Monitoring and notification arrangements.
17. Final capacity and performance requirements.

These decisions must be recorded in the Open Questions Register and the Decision Register as appropriate.

## 21. Infrastructure acceptance criteria

The infrastructure design will be ready for formal approval when:

- The central server arrangement is defined.
- Both camp networks are accounted for.
- Local offline operation is supported.
- Both General Managers can maintain complete local database replicas.
- Operational device synchronisation is designed.
- Secure remote connectivity is defined.
- NAS and off-site backup arrangements are documented.
- Server migration is practical and tested.
- Disaster recovery and controlled failover are documented.
- Security and administrative responsibilities are clear.
- Infrastructure capacity supports expected growth.
- Recovery procedures have been successfully tested.
- Outstanding decisions and dependencies are recorded.

Formal approval must be recorded separately.

---

**End of Deployment and Infrastructure Architecture — Version 0.1 Working Draft**

**Document ID:** INF-001

**Save location:**

`01_Architecture/Deployment_and_Infrastructure/Deployment_and_Infrastructure.md`

**Review note:** This document establishes the initial infrastructure design and deployment direction. It records the company's operating constraints and working technical recommendations. Hardware specifications, network configuration, backup policy and recovery mechanisms remain subject to detailed design, testing and formal approval.

