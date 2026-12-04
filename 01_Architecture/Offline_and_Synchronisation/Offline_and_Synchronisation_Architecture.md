# Offline and Synchronisation Architecture

**Document ID:** SYNC-001  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Created:** 22 November 2026  
**Parent document:** ARC-001 — Architecture Overview  
**Related documents:** INF-001 — Deployment and Infrastructure Architecture; SEC-001 — Security and Access Architecture

---

## 1. Purpose

This document defines how the Camp Operations Manager operates when disconnected from the central server or internet, how local changes are stored, and how those changes are synchronised safely when connectivity returns.

The company operates across two geographically separate camps with independent Starlink and Wi-Fi networks.

Connectivity cannot be assumed to be continuous.

The system must therefore be designed for offline operation from the beginning.

Offline operation is not an optional convenience or a limited emergency mode. It is a fundamental operating requirement.

## 2. Synchronisation objectives

The system must:

1. Allow authorised users to continue working when disconnected.
2. Save changes locally without requiring an internet connection.
3. Preserve all locally accepted changes until synchronisation is confirmed.
4. Synchronise changes securely when connectivity returns.
5. Prevent duplicate records and duplicate submissions.
6. Detect conflicting changes.
7. Avoid silent overwriting of important information.
8. Preserve the history and origin of changes.
9. Prioritise important operational records over large media uploads.
10. Show users what is saved locally and what has reached the central system.
11. Support interrupted transfers and automatic recovery.
12. Maintain complete company database replicas on both General Manager computers.

The synchronisation design must preserve data integrity even when several devices have been disconnected for extended periods.

## 3. Operating environments

The system must support several different operating conditions.

### 3.1 Normal connected operation

When a device has a connection to the central server:

- Users access permitted records.
- Changes are validated.
- Changes are saved locally.
- Changes are transmitted to the central service.
- The central service processes and accepts them.
- Relevant devices receive updates.
- Synchronisation status is updated.

The user must receive confirmation when the central system has accepted a change.

### 3.2 Internet unavailable, local server available

A local network or server may remain available even when Starlink or the wider internet is unavailable.

Devices connected to the same reachable local infrastructure should continue communicating with the server where possible.

The system must distinguish local network availability from internet availability.

### 3.3 Central server unavailable

When the central server cannot be reached:

- Both General Managers continue using their complete local database replicas.
- Android devices continue using their permitted local operational data.
- Local changes are saved.
- Changes enter a pending synchronisation queue.
- Users receive clear offline status information.

No local change should be discarded simply because the central server is unavailable.

### 3.4 Camp network unavailable

If one camp loses its network connection, devices at that camp must continue permitted offline work.

The other camp must remain operational if its own network and server connection are available.

The failure of one camp's Starlink or Wi-Fi must not unnecessarily interrupt the other camp.

### 3.5 Device disconnected for an extended period

A device may remain disconnected for several hours or longer.

The application must retain its pending changes and attempt synchronisation when a suitable connection becomes available.

The system must also detect when local data has become too old to safely support a particular action.

For example, an offline user must not be allowed to assume that an approval or machine status is still current if a newer central change may exist.

## 4. Local data storage

Each application must have a local storage mechanism appropriate to its platform and responsibilities.

Local storage allows users to continue working without a continuous connection to the central server.

### 4.1 General Manager computers

Both General Manager computers must maintain complete local database replicas.

These replicas must contain the company's complete operational database, not merely selected management summaries.

Both computers must be capable of storing authorised changes while disconnected.

### 4.2 Operational devices

Android devices should maintain a local data store containing the information required for their assigned roles and responsibilities.

The local store may include:

- Assigned projects and teams.
- Relevant employee and workforce information.
- Management instructions.
- Attendance information.
- Machinery and equipment information.
- Stock requests and relevant stock information.
- Operational reports.
- Required reference data.

Operational devices must not receive the complete company database by default.

### 4.3 Local change preservation

A locally accepted change must remain stored until the system has confirmed that it has been processed centrally or otherwise resolved.

The application must not delete a pending change merely because:

- The application closes.
- The device restarts.
- The network disconnects.
- An upload fails.
- A user logs out.
- A synchronisation attempt times out.

### 4.4 Local storage protection

Local databases and pending changes must be protected against unauthorised access.

The security level must reflect the sensitivity of the data stored on each device.

The local storage design must also support recovery from application crashes and interrupted writes.

## 5. Synchronisation queue

Every device that can make offline changes must maintain a synchronisation queue.

The queue records changes that have not yet been confirmed by the central system.

### 5.1 Queue contents

Each queued change should contain:

- A unique change identifier.
- The affected record identifier.
- The type of operation.
- The originating user.
- The originating device.
- The original event time.
- The local save time.
- The relevant record version or revision information.
- The change payload.
- The current synchronisation status.

The queue must preserve enough information to process and audit the change correctly.

### 5.2 Queue statuses

The application should distinguish between:

- **Saved locally:** The change has been stored on the device.
- **Pending:** The change is waiting for synchronisation.
- **Transmitting:** The change is being sent.
- **Received:** The central service has received the change.
- **Accepted:** The central system has validated and committed it.
- **Conflict:** The change requires resolution.
- **Rejected:** The change could not be accepted and requires attention.

A device must not show a change as centrally synchronised simply because it was transmitted.

### 5.3 Retry behaviour

Failed transfers must be retried automatically when appropriate.

Retries must not create duplicate records or repeat financial or operational actions.

The system should use controlled retry intervals rather than continuously attempting failed connections.

### 5.4 Queue protection

Pending changes must be protected from accidental deletion.

The application must not silently discard a queue because of storage pressure, application updates or a device reset.

If storage becomes critically low, the user must receive a clear warning and the system must protect unsynchronised changes.

## 6. Synchronisation process

The synchronisation process should follow a consistent sequence.

1. Detect an available authorised connection.
2. Authenticate the device and user or service.
3. Exchange synchronisation status and relevant revision information.
4. Identify pending local changes.
5. Send changes in the appropriate order.
6. Validate incoming changes centrally.
7. Accept, reject or flag changes for conflict resolution.
8. Return acknowledgements and updated record information.
9. Apply relevant central changes to the local device.
10. Update the queue and user-visible status.

The process must be safe to repeat after interruption.

### 6.1 Central validation

The central service must validate incoming changes against:

- User permissions.
- Current role and assignment.
- Business rules.
- Record state.
- Approval authority.
- Required supporting information.
- Relevant record versions.

An action that was permitted when entered offline may require review if the user's authority or the record's state has since changed.

### 6.2 Central acceptance

The central database is the authoritative company record.

A change becomes centrally accepted only after successful validation and commitment to the central database.

The device must receive confirmation of that acceptance.

### 6.3 Returning updated information

After processing local changes, the device must receive relevant updates from the central system.

This includes changes made by other authorised users while the device was disconnected.

The system must not overwrite pending local changes without first accounting for them.

## 7. Synchronisation safety

Synchronisation must be designed to tolerate repeated requests and interrupted communication.

### 7.1 Duplicate prevention

Each change must have a unique identifier.

If the same change is transmitted more than once because of a timeout or interrupted connection, the central system must recognise that it has already processed the change.

The same logical action must not be applied twice.

This is particularly important for:

- Stock issues and returns.
- Attendance entries.
- Payroll adjustments.
- Approvals.
- Payments and financial records.
- Equipment movements.
- Management instructions.

### 7.2 Acknowledgements

The central system must provide a reliable acknowledgement of accepted changes.

The device should retain the acknowledgement status so that a restart does not cause the same operation to be processed again.

### 7.3 Transaction integrity

Related changes that must succeed together should be handled as one logical transaction where appropriate.

The system must avoid leaving records in an inconsistent half-completed state.

### 7.4 Event ordering

The system must preserve the meaningful order of related actions.

For example, an instruction cannot be completed before it has been issued, and a stock return must refer to a valid earlier issue or other legitimate stock movement.

Original event times must be retained.

Device clock differences must not be treated as unquestionable proof of event ordering.

## 8. Conflict detection and resolution

Conflicts occur when two or more users or devices change the same record while disconnected or before receiving each other's updates.

The system must detect these situations and apply an appropriate resolution policy.

A simple last-write-wins approach is not acceptable for important operational records.

### 8.1 Conflict classification

Conflicts should be classified according to their nature and importance.

Examples include:

- Two users editing the same descriptive information.
- Two managers changing a project plan.
- Two users changing an employee's status or assignment.
- Two devices recording overlapping workforce allocations.
- Two users approving or rejecting the same request.
- Two devices recording stock movements involving the same inventory.
- A machine being marked available by one user while another records a restriction.
- A payroll record being changed after approval.

### 8.2 Automatic resolution

Automatic merging may be permitted for changes that are demonstrably independent and do not contradict one another.

For example, two users adding separate photographs to the same project history should not normally create a conflict.

Where safe merging is possible, the system must retain the individual changes and their origins.

### 8.3 Manual resolution

Changes requiring judgement or management authority must be presented for review.

The system must show:

- The affected record.
- The competing changes.
- Who made each change.
- Which device submitted each change.
- When each event occurred.
- When each change reached the central system.
- The relevant previous record state.
- The potential consequences of accepting each option.

The authorised person must decide how the conflict is resolved.

The original submissions must remain available in the audit history.

### 8.4 No silent overwriting

The system must never silently discard a valid offline submission simply because another device submitted a different version first.

Rejected or superseded changes must retain their history and an explanation of the resolution.

### 8.5 Record-specific rules

Conflict handling must be defined according to the type of information.

Different records have different authority and safety requirements.

For example, adding a project photograph is fundamentally different from changing an employee's employment status or approving payroll.

## 9. Management authority during offline operation

Both General Managers must retain their full management access and complete local database replicas.

However, two disconnected computers cannot automatically know what the other has changed.

The system must therefore distinguish between a locally recorded management action and a centrally confirmed company decision.

### 9.1 General Manager actions

A General Manager may continue recording authorised decisions while disconnected.

The action must be saved locally with its origin, event time and relevant record version.

When synchronisation resumes, the central system must check whether another management action has affected the same record.

### 9.2 Conflicting management decisions

If both General Managers independently make incompatible decisions about the same matter while disconnected, the system must flag the conflict.

Neither decision should be silently deleted.

The conflict must be presented to the General Managers for resolution.

The system should preserve both submissions and record the final agreed outcome.

### 9.3 Authority and accountability

Both General Managers retain equivalent company-wide management authority.

The synchronisation mechanism must not create an artificial hierarchy in which one General Manager's computer always overrides the other.

The final resolution must be based on management judgement and the applicable business rules.

### 9.4 Important distinction

A locally recorded decision is not automatically proof that all other users have received or acted on it.

The system must distinguish:

- Decision recorded locally.
- Decision accepted centrally.
- Decision distributed to relevant devices.
- Decision acknowledged by the responsible person.

## 10. Special handling of important operational records

Certain record types require additional protection because conflicting changes can have serious operational or financial consequences.

### 10.1 Employees and employment records

Changes to employee identity, employment status, main occupation, personal rates, sensitive information or employment history must be protected against conflicting updates.

The system must preserve the employee's permanent identity and historical records.

Changes to access rights, employment status or sensitive information must be checked against current authority when synchronised.

### 10.2 Attendance and payroll

Attendance records entered offline must retain their original dates and originating users.

Duplicate attendance submissions must be prevented.

Conflicting attendance changes must be identified before payroll calculation or approval.

Payroll corrections and approvals must preserve the original calculation and the reason for any change.

A locally prepared payroll result must not be presented as centrally approved until the appropriate central validation and approval have occurred.

### 10.3 Stock and warehouse records

Stock movements must be recorded as individual events.

The system must not resolve competing stock movements by simply replacing one quantity with another.

Issues, returns, receipts, transfers, adjustments and physical counts must retain their own history.

If offline transactions create a negative or otherwise inconsistent stock balance, the system must flag the discrepancy for review.

It must not silently change historical quantities to make the balance appear correct.

### 10.4 Machinery and maintenance

Machine availability, restrictions, breakdowns, repairs and return-to-service records require particular care.

A newer safety restriction must not be overridden by an older offline availability update.

The central system must identify conflicting machine-status changes and apply the relevant safety and authorisation rules.

### 10.5 Projects and workforce allocation

Project plans, priorities, team assignments, work transfers, suspensions and schedule changes must retain their history.

Conflicting workforce allocations must be checked for overlapping assignments.

The system must not silently assign the same person to incompatible duties at the same time.

Management-approved project changes must be distinguishable from local proposals or reports.

### 10.6 Management instructions

Instructions must retain their original issuer, content, priority and history.

Offline acknowledgement or completion must preserve the identity of the person recording it and the time of the event.

The system must not mistake a device receiving an instruction for the responsible person acknowledging it.

## 11. Conflict resolution authority

The system must use the established company authority structure when deciding who can resolve a conflict.

- General Managers resolve matters requiring management authority.
- Mechanics retain responsibility for technical repair assessments and machinery readiness within their authority.
- Team Leaders provide technical input within assigned projects.
- Team Clerks retain their assigned administrative responsibilities.
- Storekeepers remain responsible for recording physical stock movements and discrepancies.

Technical or operational authority must not be bypassed simply because a device synchronised first.

Where the correct authority is unclear, the system must hold the disputed change for review rather than inventing a decision.

## 12. Android device synchronisation

Android devices are expected to operate in the field, often without reliable internet connectivity.

The system must be designed around the company's actual working routine.

### 12.1 Normal daily routine

At the end of each working day:

1. Operational devices return to the office.
2. Devices connect to the dedicated office Wi-Fi network.
3. The application automatically detects the available local server.
4. Pending operational records begin synchronising.
5. Photographs, recordings and other attachments are transferred.
6. The application confirms synchronisation status.
7. Devices are charged and secured overnight.

This process should require minimal user intervention.

### 12.2 Local office synchronisation

Office synchronisation must work through the local network without requiring Starlink or an internet connection.

The office Wi-Fi must provide access to the local server and synchronisation services.

If Starlink is unavailable but the local server and office network are functioning, devices must still be able to synchronise.

### 12.3 Synchronisation priorities

Synchronisation should prioritise operational information in the following general order:

1. Critical safety incidents and urgent operational warnings.
2. Attendance and workforce records.
3. Management instructions and acknowledgements.
4. Project updates and workforce movements.
5. Machinery breakdowns, restrictions and repair updates.
6. Stock movements and requests.
7. Other operational records and messages.
8. Photographs, audio recordings and other large attachments.
9. Less urgent background information.

The exact priority may vary according to operational importance.

Large media uploads must not unnecessarily delay important operational records.

### 12.4 Interrupted synchronisation

If a device loses connection during synchronisation:

- Completed transactions must remain confirmed.
- Incomplete transactions must remain pending.
- Interrupted media transfers must resume from the last verified position where technically possible.
- The system must not create duplicate records when the process restarts.
- The user must be able to see what remains unsynchronised.

The application must not report full synchronisation while required records or attachments remain outstanding.

## 13. Photographs, audio and documents

Operational records frequently depend on photographs, recordings and supporting documents.

These attachments must be treated as important company records rather than temporary application files.

### 13.1 Original attachment preservation

The system must preserve original photographs and audio recordings.

Original files must not be silently replaced by compressed, edited, translated or converted versions.

Where smaller versions are generated for display or transmission, the original must remain available according to the company's retention policy.

### 13.2 Attachment metadata

Each attachment should retain:

- A unique identifier.
- The originating device.
- The originating user.
- The original capture or creation time, when available.
- The upload time.
- The associated project, employee, machine, incident or other record.
- The original filename and file type.
- File size and integrity information.
- Any subsequent processing or conversion history.

Capture time and upload time must remain distinct.

A photograph taken yesterday but uploaded today must not appear to be a photograph taken today.

### 13.3 Audio and translation

Pijin and other local-language recordings must preserve the original audio.

English transcription or translation may be stored alongside the recording.

Uncertain words, names, technical terms or translations must be flagged for human review.

The system must never silently replace unclear original speech with an invented interpretation.

Chinese and English support must also be available for the purchasing workflow involving Brian.

### 13.4 Media integrity

Attachments must be checked for successful transfer and file integrity.

A transfer interrupted by poor connectivity must be recoverable.

The system should use file checksums or equivalent integrity verification to detect incomplete or corrupted transfers.

### 13.5 Attachment storage policy

The two General Manager computers must maintain complete local database replicas.

The final policy for photographs, audio recordings, videos and other large attachments remains open.

Options include:

- Keeping all attachments locally on both General Manager computers.
- Keeping essential and recent attachments locally while retrieving older material when needed.
- Maintaining a controlled local cache with the ability to retrieve any authorised attachment from company storage.

The chosen approach must consider storage capacity, offline access, backup requirements and long-term availability.

No attachment may be treated as permanently available if it exists only in an unprotected temporary cache.

## 14. Offline authentication and permissions

Offline operation must remain secure.

A disconnected device must not become an unrestricted access point simply because it cannot contact the central server.

### 14.1 Offline authentication

Devices may use securely stored authentication information to allow previously authorised users to continue working offline.

The design must protect against unauthorised access if a device is lost or stolen.

### 14.2 Offline permissions

Offline applications must enforce the user's last securely received permissions.

Users must not gain additional authority simply because the central server is unavailable.

Sensitive operations may require a current central confirmation and therefore may be unavailable offline.

### 14.3 Changes to permissions

Changes to roles, assignments and permissions must synchronise to relevant devices.

If a user is disabled or loses an assigned responsibility while a device is offline, the system must recognise that the device may still contain older permissions.

On reconnection, the system must refresh access rights before accepting further actions that depend on them.

### 14.4 Lost or stolen devices

A lost or stolen device must be reported promptly.

The company must be able to revoke its access when connectivity permits.

Local data must be encrypted and protected against unauthorised use.

Pending changes from a lost device must not be accepted automatically without appropriate identity, integrity and authority checks.

### 14.5 Offline expiry

The system should define how long an offline session or cached permission set remains valid.

This period may differ according to device type, user role and data sensitivity.

The exact expiry rules remain subject to the detailed security design.

## 15. Camp network architecture and synchronisation

The company operates two camps with independent Starlink and Wi-Fi networks.

The camps are too far apart to rely on a direct wireless mesh connection.

The synchronisation architecture must accommodate this physical separation.

### 15.1 Independent camp networks

Camp 1 and Camp 2 must be capable of operating independently.

Each camp must continue permitted local operations if the other camp loses connectivity.

The system must not require a permanent direct connection between the two camp Wi-Fi networks for local operations.

### 15.2 Central server connection

The central server is expected to connect to the available camp network through Wi-Fi.

A direct Ethernet connection from the server to the camp router is not currently possible.

The network design must account for this limitation without making server connectivity dependent on an unreliable or unsuitable arrangement.

### 15.3 Camp synchronisation

Devices should synchronise with the central server through the network available at their camp.

When a camp temporarily loses its connection to the server, its devices must retain their local changes.

The other camp must remain operational wherever its own connection to the central server is available.

### 15.4 Office synchronisation

The dedicated office Wi-Fi network provides an important local synchronisation point.

Returning Android devices must be able to connect to the local server through this network, even when Starlink is unavailable.

This local office process must not depend on remote internet services.

### 15.5 Remote access

Both General Managers must be able to access company information remotely through the approved secure access arrangement.

Remote synchronisation must use encrypted communications and authenticated connections.

The central server must not be exposed directly to the public internet merely to make synchronisation easier.

## 16. General Manager database replicas

Both General Managers must have complete local copies of the company database.

This is a fundamental architectural requirement.

### 16.1 Full company data

The local replicas must include the complete operational database, including:

- Employee records.
- Attendance and payroll records.
- Projects and workforce allocations.
- Machinery and maintenance history.
- Inventory and warehouse records.
- Purchasing and delivery records.
- Communications and management instructions.
- Reports and operational history.
- Relevant configuration and reference information.
- Audit history.

These replicas must not be reduced to selected management dashboards or summaries.

### 16.2 Independent operation

Either General Manager must be able to use their local replica when disconnected from the central server.

Both computers must support offline access and locally recorded changes within their authorised permissions.

### 16.3 Synchronisation between replicas

The two replicas must remain consistent with the central authoritative database.

When either computer reconnects, pending changes must be processed through the central synchronisation rules.

The system must also distribute accepted changes to the other General Manager's computer.

Neither computer should be treated as permanently subordinate to the other.

### 16.4 Complete database versus attachments

A complete database replica does not automatically settle the question of storing every photograph, video, recording and document locally.

The attachment policy remains a separate design decision.

Whichever approach is selected must ensure that both General Managers can retrieve authorised historical information and continue essential work offline.

## 17. Server outages and recovery

The synchronisation architecture must handle failures without losing pending operational changes.

### 17.1 Temporary server outage

During a temporary server outage:

- General Manager computers continue using their local replicas.
- Android devices continue using their permitted local data.
- New changes remain pending.
- Users receive a clear indication that central synchronisation is unavailable.
- Automatic retries begin when the server becomes reachable again.

### 17.2 Server laptop failure

The initial server may run on a laptop.

If that laptop fails, the company must have a controlled recovery procedure.

The user's laptop is a possible temporary replacement server.

However, the system must prevent two servers from independently accepting changes as authoritative at the same time.

A controlled failover procedure must establish which server is active before the replacement accepts central changes.

### 17.3 Avoiding split-brain operation

Split-brain occurs when two separate servers both believe they are the authoritative central server.

This can produce incompatible databases and difficult recovery problems.

The architecture must use a controlled mechanism to prevent this situation.

A replacement server must not become active until the previous server has been safely stopped, isolated or otherwise prevented from accepting authoritative changes.

### 17.4 Recovery and reconciliation

After a server outage or failover:

1. Establish the authoritative server.
2. Verify database integrity.
3. Restore the required services.
4. Allow devices to reconnect.
5. Process pending changes through normal validation.
6. Identify conflicts and unresolved transactions.
7. Verify that important records are consistent.
8. Confirm that synchronisation queues are progressing normally.

No manual copying and merging of database files by ordinary users should be required.

### 17.5 Backup distinction

Synchronisation and backup are separate functions.

Synchronisation distributes current changes between systems.

Backups provide recoverable historical copies if data is corrupted, deleted or lost.

The local NAS and encrypted remote Singapore NAS remain part of the separate backup and disaster-recovery architecture.

A synchronised deletion or corrupted record must not automatically destroy all recoverable backup versions.

## 18. Synchronisation monitoring

The system must provide clear visibility of synchronisation health.

Users and administrators must be able to distinguish normal pending activity from a genuine failure.

### 18.1 User-visible status

Users should be able to see:

- Whether the device is online or offline.
- Whether the central server is reachable.
- When the last successful synchronisation occurred.
- Whether local changes remain pending.
- Whether attachments remain outstanding.
- Whether a conflict requires attention.
- Whether an operation has been accepted centrally.

The information must be understandable without technical knowledge.

### 18.2 Administrative monitoring

The system administrator must be able to monitor:

- Device synchronisation activity.
- Pending queue sizes.
- Failed or repeatedly retried transactions.
- Devices that have not synchronised for an unusual period.
- Conflicts awaiting resolution.
- Failed or incomplete attachment transfers.
- Database replica health.
- Server connectivity.
- Synchronisation service errors.

### 18.3 Alerts

Important synchronisation failures must be visible to management or the system administrator.

Examples include:

- A General Manager replica falling significantly behind.
- Persistent failure to synchronise operational records.
- A device retaining critical unsynchronised changes.
- Repeated transaction rejection.
- Database replication failure.
- Corrupted or incomplete attachments.
- A synchronisation queue that stops progressing.

Routine delays should not create unnecessary alarm.

### 18.4 Error recovery

The system should explain failures in practical language.

Where possible, it should offer a safe retry.

Technical details should be available to the administrator without overwhelming ordinary users.

No error-handling process may silently discard unsynchronised information.

## 19. Data retention and deletion

Synchronisation must preserve record history and handle deletion safely.

### 19.1 Record deletion

Important company records should generally be archived or marked inactive rather than physically deleted.

Where deletion is permitted, the system must use a controlled deletion process.

### 19.2 Deletion markers

A deletion or archival action must be synchronised as an identifiable event.

This prevents another device from accidentally recreating an obsolete record simply because it has not yet received the deletion.

### 19.3 Retention of pending changes

Pending changes must remain available until they are accepted, rejected with a recorded reason, or otherwise resolved through an authorised process.

### 19.4 Historical preservation

Synchronisation must not remove the historical information required for:

- Auditing.
- Payroll review.
- Employee history.
- Project history.
- Stock reconciliation.
- Machinery maintenance.
- Management accountability.
- Legal and statutory recordkeeping.

The final retention periods will be defined in the relevant data and records policies.

## 20. Testing requirements

Synchronisation must be tested under realistic operating conditions before the system is accepted for production use.

Testing must include ordinary operation, prolonged disconnection and failure recovery.

### 20.1 Connectivity tests

Test:

- Normal internet and server connectivity.
- Starlink unavailable while the local server remains available.
- Camp 1 disconnected while Camp 2 remains connected.
- Camp 2 disconnected while Camp 1 remains connected.
- Office Wi-Fi available without internet.
- Server unavailable.
- General Manager computers disconnected from the central server.
- Android devices disconnected for an extended period.

### 20.2 Conflict tests

Test situations where:

- Both General Managers change the same project while offline.
- Two users change an employee record.
- Attendance is entered or corrected on different devices.
- Conflicting stock movements are recorded.
- A machine is marked available while another user records a safety restriction.
- A project assignment changes while a device is disconnected.
- An instruction is changed while its acknowledgement is pending.

Verify that conflicts are identified and resolved according to the correct authority.

### 20.3 Failure and recovery tests

Test:

- Application closure during synchronisation.
- Device restart during synchronisation.
- Power interruption.
- Network interruption during a transaction.
- Network interruption during a large attachment upload.
- Duplicate transmission of the same change.
- Server failure and controlled failover.
- Recovery from a failed or corrupted local database replica.

Verify that no accepted transaction is duplicated and no pending change is silently lost.

### 20.4 Security tests

Test:

- Lost or stolen device procedures.
- Disabled user accounts.
- Changed user permissions.
- Expired offline authentication.
- Attempts to perform unauthorised actions while disconnected.
- Reconnection after a user's role or assignment has changed.
- Protection of locally stored sensitive information.

### 20.5 Field testing

Testing must include actual working conditions at both camps.

The system must be tested with the people who will use it, not only by technical staff.

The objective is to confirm that synchronisation works reliably without forcing workers to understand networking or database concepts.

## 21. Acceptance criteria

The synchronisation architecture will be considered ready for production implementation when:

1. Both General Managers have complete local database replicas.
2. Both General Managers can continue authorised work while disconnected.
3. Android devices can operate offline using their permitted local information.
4. Devices can synchronise through the office Wi-Fi without internet access.
5. Both camps can operate independently during network interruptions.
6. Locally accepted changes remain protected until properly processed.
7. Duplicate submissions do not create duplicate business transactions.
8. Conflicting changes are detected and handled according to their importance and authority.
9. No important record is silently overwritten.
10. Users can distinguish local saving from central acceptance.
11. Large media transfers do not unnecessarily block operational synchronisation.
12. Interrupted transfers can recover safely.
13. Original photographs and audio recordings remain preserved.
14. Offline authentication and permissions remain secure.
15. Device revocation and changed permissions are handled when connectivity returns.
16. Server failure and controlled failover do not create competing authoritative databases.
17. Backup and synchronisation remain separate functions.
18. Synchronisation failures are visible and can be investigated.
19. Recovery testing demonstrates that pending changes and historical records remain protected.

## 22. Outstanding design decisions

The following matters require detailed design and testing before implementation:

| Item | Decision required |
|---|---|
| Local database technology | Select the appropriate local storage and replication approach for each platform. |
| Complete attachments | Decide whether both General Manager computers store all attachments locally or use controlled retrieval and caching. |
| Offline authentication | Define permitted offline duration and reauthentication rules. |
| Permission expiry | Define how long cached permissions remain valid. |
| Conflict resolution | Define record-specific policies and escalation procedures. |
| Management conflicts | Define the practical process for resolving incompatible offline decisions by the two General Managers. |
| Synchronisation protocol | Select the technical mechanism for reliable change exchange and acknowledgements. |
| Data retention | Define retention periods and archival policies. |
| Failover authority | Specify the mechanism that prevents two simultaneous authoritative servers. |
| Device limits | Define practical storage limits and media synchronisation policies. |
| Web application | Determine which functions must remain available offline through the web platform. |

These decisions must remain consistent with the overall architecture and security design.

## 23. Implementation sequence

Synchronisation should be implemented in stages.

1. Establish the central database and authoritative business services.
2. Establish reliable local storage and change tracking.
3. Implement synchronisation queues and acknowledgements.
4. Implement conflict detection and record-specific resolution.
5. Implement complete General Manager database replicas.
6. Implement Android offline operation and office synchronisation.
7. Implement attachment transfer and recovery.
8. Implement offline authentication and permission updates.
9. Implement monitoring, alerts and controlled failover.
10. Conduct field testing at both camps.
11. Test recovery, conflict handling and backup restoration.
12. Approve production deployment only after acceptance criteria are met.

## 24. Review and approval

This document defines the initial working architecture for offline operation and synchronisation.

It establishes the required behaviour and safeguards but does not yet represent a final technical implementation specification.

The detailed protocols, database replication mechanisms, conflict-resolution rules and offline security limits will be developed during the technical design phase.

**Document status:** Initial working draft  
**Version:** 0.1  
**Formal approval:** Pending  
**Review requirement:** Must be reviewed alongside ARC-001, INF-001 and SEC-001 before implementation.

---

**End of document — SYNC-001**



---

# Implementation Addendum — Durable Outbox and GM Device Cursors (30 November 2026)

**Status:** Initial server-side database/service foundation implemented. This addendum does not approve the complete offline/synchronisation architecture and does not claim production-ready replication.

## Implemented foundation

- `sync_company_sequences`: transactional monotonic company-wide revision counter.
- `sync_entity_revisions`: per-company/per-entity revision tracking.
- `sync_outbox_events`: durable ordered event journal with company revision, entity revision, operation type, tombstone flag, schema version, compact JSON payload, actor, originating device/change, event time and server-recorded time.
- `sync_conflicts`: preserved incoming conflict records with base/server revision, conflict type, status, details and resolution provenance fields.
- `sync_devices.last_delivered_revision` and `last_acknowledged_revision`: monotonic delivery/acknowledgement cursors, constrained so acknowledgement cannot exceed delivery.
- `sync_changes.base_revision` expanded to 64-bit integer.
- Service functions `record_sync_outbox_event` and `record_sync_conflict`. The outbox service allocates company and entity revisions under row locks and deliberately does not commit; callers must write the business change and outbox event in the same transaction.
- Inbound changes can be accepted into the outbox idempotently using their source change identity. A successful acceptance changes the inbound record to accepted and records its processing time.
- GM desktop pull endpoint supports bounded pages and explicit continuation cursors. Acknowledgement is monotonic and cannot advance beyond a revision delivered to that device.
- Android devices are explicitly denied company-wide outbox delivery until scoped filtering and permitted-data subscriptions exist.

## Integrity and security boundaries

1. The outbox payload is limited to 256 KB of valid JSON. Photographs, audio and other large binary media must use a separate transfer path.
2. A delete operation must be represented as a tombstone event.
3. Company and entity revisions are allocated in the same database transaction as the event, so rollback does not publish a revision.
4. A source change can produce only one accepted outbox event. Retried identical acceptance returns the existing event; mismatched content is rejected.
5. Source change, originating device, actor and company must agree.
6. Device acknowledgements cannot move backwards or exceed the highest revision delivered to that device.
7. The current GM desktop endpoint returns the complete company outbox. It must not be used for Android or other restricted clients.
8. Outbox producers must whitelist synchronisable fields and must never include passwords, authentication tokens, restricted clinical data, or binary content. Payload redaction is a producer responsibility and remains a required security review item.

## Not yet implemented

- Existing operational write endpoints are not yet all wired to `record_sync_outbox_event`. Until every in-scope mutation records its event in the same transaction, the outbox is not a complete change feed.
- The inbound change processor is not yet connected to record-specific business validation and authoritative mutation workflows.
- Conflict resolution API, role/authority rules, two-General-Manager decision handling and merge policies remain outstanding.
- Android scope/subscription filtering, delta payload permissions and device-specific data boundaries remain outstanding.
- Client-side local databases, local change journals, reconciliation, replay, retry and crash recovery are not implemented.
- Complete General Manager replicas, initial snapshot/bootstrap, snapshot watermarks and resynchronisation are not implemented.
- Tombstone retention, safe pruning after all required devices acknowledge, schema-version migration and long-term event retention are not implemented.
- Offline authentication/permission expiry, device revocation while disconnected, authority failover and split-brain prevention remain open.
- Attachment transfer, resumable/chunked file transfer and storage integrity recovery remain open.
- Monitoring, sync health dashboards, alerting, field testing and restore/failover acceptance remain open.

## Implementation references

- Models: `app/models/sync.py`
- Outbox/conflict service: `app/services/sync_outbox.py`
- API: `app/api/sync.py`
- Schemas: `app/schemas/sync.py`
- Migrations: `c713de4478a8_add_durable_sync_outbox_revisions_and_.py`, `5fc228ac1ff8_expand_inbound_sync_base_revision_to_.py`

The current result is a durable server-side outbox and cursor foundation only. It is not a working offline replica or complete synchronisation protocol.


---

# Implementation Addendum — Entity Delivery Policy Gate (1 December 2026)

**Status:** Technical implementation gate, not approval to enable Android synchronisation.

The backend now has a GM desktop full-replica permission, but Android remains blocked. Before any operational outbox event producer is connected or Android pull is enabled, each entity type must have a versioned delivery policy declaring its device eligibility, domain read permission, record-scope resolver, explicit field serializer, parent/child relationship rules, tombstone handling, offline-write policy and regression tests.

Delivery must be authorised per record using current server-side relationships. Mixed-scope records are withheld as a whole. Unknown entity types and missing policy components fail closed. The sync transport must never treat sync.connect as permission to read or mutate all company data.

The current company-wide revision cursor is appropriate for the GM full-replica stream, but must not be reused naively for a filtered Android feed. A device-specific delivery ledger or an equivalently rigorous cursor/watermark protocol is required to prevent skipped authorised events, invalid acknowledgements, repeated scans and stale data after permission changes. Scope/permission changes must trigger cache invalidation and, where necessary, a fresh authorised snapshot.

Inbound change acceptance is a separate authority decision. Every change must be revalidated against the authenticated user, current permission/scope, entity offline-write policy, lifecycle, base revision, approvals and domain business rules. Client-supplied origin identity is attribution only and must not grant impersonation.

The outbox now has transactional business API producers for Site, Department, Position, controlled reference-data categories/items/versions, EmploymentAssignment, Project, Employee and approved Task event types. This remains a narrow slice of the operational schema, so company-sequence lock contention is not yet representative. Benchmark only after broader event coverage and realistic concurrent writes exist, preserving commit ordering and atomic business/outbox transactions.

See 07_Implementation/Sync_Entity_Delivery_Policy_Design_20261201.md for the detailed registry contract, data classifications, cursor design, invalidation requirements, tests and implementation gates.

The fail-closed registry now includes Site, Department, Position, controlled reference categories/items/versions, EmploymentAssignment, Employee, Project and the approved Task-related entities. Site, Department, Position and the controlled reference-data category/item/version types are company reference-data event types with explicit create/update allowlists, separate delivery/read permissions and both Android delivery and inbound writes disabled. Their create/update mutations append outbox events in the same transaction as the business mutation. EmploymentAssignment emits its own allowlisted create/update events; free-text assignment notes are excluded. The Position event payload includes the rain-day eligibility flag needed by the GM operational replica, but no employee pay rates or payroll records. Project and Employee producers are also integrated, alongside Task and its approved child-event producers. This is still not a complete company change feed: many other operational entities and mutation paths have no producers, and full local replica bootstrap, inbound business processing, conflict resolution and two-GM authority/failover remain outstanding.
