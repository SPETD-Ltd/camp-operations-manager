# DM-014 — Documents, Attachments and Records Management Data Model

**Document ID:** DM-014  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Category:** Data Model  
**Dependencies:** DM-001 — Core Data Model

---

## 1. Purpose and Scope

### 1.1 Purpose

This document defines the common document, attachment and records management model for Camp Operations Manager.

The platform will handle a wide variety of digital information, including:
- Photographs.
- Scanned documents.
- PDF files.
- Office documents and spreadsheets.
- Audio recordings.
- Video recordings.
- Voice reports and their transcriptions.
- Forms and completed forms.
- Receipts and invoices.
- Contracts and certificates.
- Inspection reports.
- Technical manuals and instructions.
- Maps, drawings and plans.
- Supporting evidence attached to operational records.

These files will originate from different devices, users, departments and operational activities.

The system must provide one consistent way to store, identify, protect, retrieve, reference, synchronise and preserve these records.

### 1.2 Central Management Principle

Documents and attachments must be managed through a common platform service.

Operational modules should reference centrally managed documents rather than each maintaining its own independent file-storage system.

For example:
- An employee record may reference a photograph, licence or employment document.
- A machinery record may reference inspection photographs, manuals and repair reports.
- A purchasing record may reference quotations, receipts and invoices.
- A project record may reference plans, photographs, instructions and completion evidence.
- A safety record may reference incident photographs and supporting documents.
- A production batch may reference inspection results, certificates and quality evidence.

The underlying document remains one managed object, even when referenced by several authorised records.

This avoids unnecessary duplication and provides consistent access control, history and retention.

### 1.3 Scope

This document covers:
- Document and attachment identity.
- File metadata and classification.
- Storage and retrieval.
- Links between files and operational records.
- Upload and synchronisation.
- Versioning and document history.
- Access control and confidentiality.
- Document lifecycle and retention.
- Evidence integrity.
- Search and indexing.
- Offline access.
- Backup and recovery.
- Reporting and audit.

### 1.4 Relationship with Other Modules

Document management is a shared platform capability.

It must integrate with the common identity, permissions, project, employee, machinery, inventory, purchasing, financial, safety, production and reporting models.

It must not become a separate business application that duplicates their operational responsibilities.

Each operational module remains responsible for its own business records and rules.

The document management service is responsible for managing the files and their relationships to those records.

---

## 2. Fundamental Principles

### 2.1 One Managed Document, Multiple References

A document should normally be stored once and referenced wherever it is required.

The system should avoid creating unnecessary physical copies of the same file simply because several operational records use it.

Different documents containing similar information must remain separate when they represent different original records or events.

### 2.2 Preserve Original Evidence

Original photographs, audio recordings, scans and uploaded documents must be preserved.

The system may generate:
- Thumbnails.
- Previews.
- Compressed display copies.
- Extracted text.
- Transcriptions.
- Translations.
- Search indexes.
- Other derived representations.

These must remain distinguishable from the original uploaded file.

A processed or compressed copy must never silently replace the original evidence.

### 2.3 Documents Are Not Automatically Verified

Uploading a document does not establish that its contents are correct, genuine, approved or complete.

The system must distinguish between:
- Uploaded.
- Received.
- Reviewed.
- Verified.
- Approved.
- Rejected.
- Superseded.
- Archived.

Not every document requires all these statuses.

Verification and approval must follow the rules of the relevant operational module.

### 2.4 Preserve Context

A document must retain its connection to the event, person, project, transaction or activity that produced it.

A photograph without context may have little operational value.

Where available, the system should retain:
- Who captured or uploaded it.
- What it relates to.
- Where it was captured.
- When it was captured.
- When it was uploaded.
- Why it was recorded.
- Whether its contents have been reviewed or verified.

### 2.5 Company Ownership and Control

Company documents and records must remain under company control.

Storage, access, backup, export, retention and recovery must not depend on an individual employee's personal account or an uncontrolled third-party service.

The company must be able to retrieve and preserve its records independently of the original device or user.

### 2.6 Practical Field Use

Document management must work in remote operating environments.

Users must be able to capture photographs, scan documents, record audio and attach evidence while offline.

The system must handle unreliable connections, limited storage and interrupted transfers without losing original information.

### 2.7 Appropriate Simplicity

The system should not force unnecessary document administration on field personnel.

Where possible, documents should be attached directly to the relevant operational activity using simple, familiar actions.

The platform should automatically provide identifiers, timestamps, metadata and relationships where reliable information is available.

---

## 3. Document Identity and Core Data Structures

### 3.1 Document Identity

Every managed document must have a unique internal identifier.

The identifier must remain stable throughout the document's lifecycle, including:
- Movement between storage locations.
- Synchronisation between devices.
- Changes in filename.
- Changes in classification.
- Creation of previews or extracted text.
- Addition of new versions.
- Changes in operational references.

A filename must not be used as the document's unique identity.

Two different documents may legitimately have the same filename.

### 3.2 Document Record

A central document record should contain, where applicable:

- Internal document ID.
- Original filename.
- Display name.
- Document category.
- File format and MIME type.
- File size.
- Original creation or capture date, when known.
- Upload or registration date.
- Uploader or originating device.
- Storage reference.
- Integrity checksum.
- Current document status.
- Confidentiality classification.
- Relevant organisation or operational scope.
- Current version reference.
- Document description.
- Retention classification.
- Related records.
- Audit information.

Not every field must be entered manually.

The application should derive reliable metadata automatically and identify information that is unknown.

### 3.3 Document and File Separation

The logical document record must be distinct from its physical file storage.

The document record identifies and describes the managed information.

The storage layer holds the original file and any derived representations.

This separation allows the company to:
- Change storage infrastructure without changing document identity.
- Move files between storage systems.
- Maintain multiple replicas.
- Generate previews without modifying originals.
- Apply different storage policies to different file types.
- Preserve document references across application upgrades.

### 3.4 Document Versions

A logical document may have several versions.

Each version must have its own identifiable record and file integrity information.

The system must retain the relationship between versions and identify which version is currently effective or approved where applicable.

A new version must not silently destroy the previous version.

### 3.5 Attachments

An attachment is a relationship between a managed document and another operational record.

The attachment relationship should contain:
- Attachment ID.
- Document ID.
- Related record type.
- Related record ID.
- Attachment purpose.
- Date and time attached.
- User or process responsible.
- Optional description.
- Relevant permissions or visibility rules.

One document may have several attachment relationships.

Removing an attachment from one operational record must not automatically delete the underlying document if other references or retention obligations remain.

### 3.6 Document Collections

The system should support logical collections of related documents.

Examples include:
- Employee personnel files.
- Machinery maintenance histories.
- Project documentation.
- Supplier records.
- Purchasing documentation.
- Safety incident evidence.
- Production batch records.
- Company policies and procedures.

Collections should organise documents without requiring unnecessary physical duplication.

### 3.7 Document Relationships

Documents may also be related to other documents.

Examples include:
- An invoice and its corresponding purchase order.
- A quotation and an approved purchase.
- A photograph and an inspection report.
- An original document and its translated version.
- A contract and its amendments.
- An original audio recording and its transcription.

These relationships should be explicitly recorded where relevant.

The system must distinguish between a document attachment to an operational record and a relationship between two documents.

## 4. Document Classification and Metadata

### 4.1 Purpose

The platform must support consistent classification of documents across all operational modules.

Classification should make documents easier to find, manage, protect and retain.

The classification model must be flexible enough to accommodate new document types without requiring changes to the underlying storage architecture.

### 4.2 Document Categories

Initial document categories may include:

- Employee and personnel documents.
- Identity and registration documents.
- Employment contracts and agreements.
- Licences, certificates and qualifications.
- Attendance and payroll supporting documents.
- Project plans and technical drawings.
- Machinery manuals and technical documentation.
- Maintenance and inspection records.
- Inventory and warehouse records.
- Purchasing and supplier documents.
- Receipts, invoices and payment evidence.
- Safety and incident records.
- Medical and occupational health documents.
- Production and quality records.
- Photographs and videos.
- Audio recordings and voice reports.
- Company policies and procedures.
- Management reports.
- Legal and contractual documents.
- General correspondence.
- Other supporting evidence.

Categories should be configurable and may be extended as the platform develops.

### 4.3 Metadata

Metadata describes a document and its context.

The system should capture available metadata automatically and allow authorised users to add relevant descriptive information.

Possible metadata includes:

- Document title.
- Description.
- Category and subcategory.
- Subject or purpose.
- Author or issuing organisation.
- Date of issue.
- Date received.
- Effective date.
- Expiry date.
- Document reference number.
- Related employee, project, supplier or asset.
- Physical or operational location.
- Language.
- Confidentiality classification.
- Review or approval status.
- Retention classification.
- Keywords and tags.

The system should avoid asking field personnel to complete lengthy metadata forms when the relevant information can be obtained from the operational record or device.

### 4.4 Metadata Provenance

Where metadata is automatically extracted, the system should distinguish it from information entered or verified by a person.

For example:
- A photograph's device timestamp is not necessarily the time it was uploaded.
- GPS coordinates may be unavailable or inaccurate.
- OCR-extracted invoice information may contain errors.
- An automatically detected document date may not be the actual issue date.

The system should preserve the source of important metadata and allow authorised correction.

### 4.5 Language and Transcription Metadata

Documents may contain English, Pijin, Chinese, French or other languages.

The system should support language identification and manually assigned language metadata.

For audio and voice recordings, it should distinguish:
- Original audio.
- Automatic transcription.
- Human-corrected transcription.
- Translation.
- Human-reviewed translation.

The original recording must remain available.

Uncertain words or sections must be identifiable rather than silently replaced with guesses.

## 5. File Types and Derived Representations

### 5.1 Supported File Types

The platform should support common operational file formats, including:

- JPEG and PNG photographs.
- Other common image formats where appropriate.
- PDF documents.
- Common office document formats.
- CSV and spreadsheet data.
- Audio recordings.
- Video recordings.
- Plain text.
- Compressed archives where authorised.
- Other approved file formats as requirements develop.

Support for a file type should depend on security, compatibility and practical requirements.

The system must not assume that every uploaded format can be previewed directly.

### 5.2 Original File Preservation

The original uploaded file must be preserved in its received form.

The system should record an integrity checksum to help detect accidental corruption or unexpected modification.

Where a file is converted, compressed, transcribed or otherwise processed, the resulting file must be stored as a derived representation linked to the original.

### 5.3 Image Processing

Photographs may require:
- Thumbnail generation.
- Display-size previews.
- Orientation correction for viewing.
- Compression for low-bandwidth access.
- Metadata extraction.
- Optional image classification in future.

Original image quality must remain available.

The system should not permanently reduce the resolution of evidence photographs merely to save storage.

### 5.4 Audio and Video Processing

Audio and video may require:
- Playback-compatible copies.
- Compression.
- Waveform or preview generation.
- Transcription.
- Translation.
- Searchable text extraction.

The original recording must remain preserved.

A transcription must never be treated as a replacement for the original audio.

### 5.5 Document Preview and Conversion

The platform should provide previews where practical.

Examples include:
- Image previews.
- PDF page previews.
- Office document previews.
- Audio playback.
- Video playback.
- Extracted text.

Preview generation should not alter the original document.

If a preview cannot be generated, the system should still retain the document and provide an appropriate download or opening option for authorised users.

### 5.6 Derived File Relationships

Each derived representation should identify:
- Its original document or version.
- Its own file identifier.
- Its format.
- Processing type.
- Creation date and time.
- Processing application or service.
- Processing version where relevant.
- Whether the operation succeeded.
- Any limitations or errors.

This allows the company to identify which files are originals and which were generated by the platform.

## 6. Storage Architecture and File Organisation

### 6.1 Separation of Database and File Storage

The database should store document metadata, relationships, permissions, version references and storage locations.

The actual file contents should be managed by a dedicated storage service.

Large files should not unnecessarily inflate the transactional database.

This separation supports efficient database operation, file backup and independent storage management.

### 6.2 Storage Abstraction

Operational modules must not depend on a specific physical storage path or storage provider.

They should access documents through their stable document identifiers and the common document service.

The storage architecture should allow future movement between:
- Local server storage.
- Network-attached storage.
- Dedicated file servers.
- Approved remote storage.
- Other company-controlled storage systems.

A change of storage provider must not require operational records to be rewritten.

### 6.3 Local and Remote Storage

The platform must support the company's planned storage environment.

This includes:
- Primary company server storage.
- Local network-attached backup storage.
- Encrypted off-site backup storage.
- Complete management database replicas.
- Local device storage for authorised offline use.

The document model must support multiple physical copies of a single logical document.

Each copy must be identifiable by its storage location and integrity status.

### 6.4 Storage Location Records

A storage location record should identify:
- Storage location ID.
- Storage type.
- Provider or system.
- Physical or logical location.
- Availability status.
- Encryption status.
- Capacity information where available.
- Last successful integrity check.
- Last successful synchronisation or replication.
- Relevant administrative details.

Operational users should not need to know physical storage paths.

### 6.5 Storage Organisation

The storage service may organise files internally by identifiers, dates, categories or other technical methods.

Human-readable filenames should remain available as metadata.

The physical folder structure must not become the primary mechanism for finding or referencing documents.

This avoids broken links when files are moved or reorganised.

### 6.6 Storage Capacity Management

Storage capacity must be monitored across the primary server, NAS devices and other company storage systems.

The system should provide warnings for:
- Low available storage.
- Unexpected storage growth.
- Failed uploads.
- Failed backup operations.
- Failed replication.
- Unusually large files.
- Repeated duplicate uploads.

Storage warnings should be visible to technical administrators and should not be confused with ordinary operational alerts.

### 6.7 Duplicate Detection

The platform should detect likely duplicate files using integrity checksums and other reliable characteristics.

Duplicate detection should help avoid unnecessary storage consumption.

However, identical file contents do not necessarily mean identical business records.

For example, the same photograph may legitimately be attached to two separate inspection records.

The system must preserve the separate operational relationships even when physical file storage can safely be shared.

## 7. Document Upload and Registration

### 7.1 Upload Methods

Documents may enter the system through:
- Direct capture using an Android device.
- File selection from a desktop computer.
- Scanning.
- Camera photographs.
- Audio or video recording.
- Import from an approved external application.
- Automated document generation.
- Data exchange with another company system.

The platform should use a common registration process regardless of the originating method.

### 7.2 Upload Workflow

A typical upload workflow should:

1. Capture or select the file.
2. Check that the file type is permitted.
3. Assign a unique document identifier.
4. Calculate an integrity checksum.
5. Extract available technical metadata.
6. Associate the file with the relevant operational record.
7. Apply the appropriate classification and permissions.
8. Store the original file.
9. Confirm successful registration.
10. Queue synchronisation if the device is offline.

The workflow should be adapted to the user's role and operational task.

### 7.3 Upload Status

The system should distinguish between:
- Selected or captured.
- Awaiting upload.
- Uploading.
- Upload interrupted.
- Upload failed.
- Successfully uploaded.
- Verified.
- Available on central storage.
- Replicated to backup storage.

The interface must not report a file as safely stored on the central server merely because it exists on the user's device.

### 7.4 Interrupted Uploads

Large uploads may be interrupted by unreliable connectivity or power loss.

The system should support resumable transfers where technically practical.

A failed transfer must not create an apparently complete document.

Incomplete files should remain identifiable and must not be presented as valid evidence.

### 7.5 Upload Confirmation

Users should receive a clear confirmation when a document has been successfully registered.

Where the original remains only on a device awaiting synchronisation, this must be clearly indicated.

The system should avoid requiring users to repeat uploads simply because a confirmation message was delayed.

### 7.6 Registration Errors

If a document cannot be registered, the system should:
- Preserve the original file locally where possible.
- Explain the failure in understandable terms.
- Retain the pending upload record.
- Allow retry.
- Avoid creating duplicate records on retry.
- Escalate persistent technical failures appropriately.

### 7.7 File Size and Upload Limits

The system should support configurable file-size limits according to file type and operational purpose.

Large video files and high-resolution photographs may require different handling from ordinary documents.

Limits should protect storage and network resources without unnecessarily preventing legitimate operational evidence from being captured.

## 8. Document Versioning and Lifecycle Management

### 8.1 Purpose

The platform must preserve document history and distinguish current information from historical or superseded information.

This is particularly important for:
- Contracts and agreements.
- Company policies and procedures.
- Technical drawings and plans.
- Machinery manuals.
- Employee certificates and licences.
- Specifications.
- Financial and purchasing documents.
- Approved reports.
- Operational instructions.

### 8.2 Version Creation

A new version should be created when an existing logical document is formally revised.

A version record should contain:
- Version identifier.
- Related document ID.
- Original filename.
- File storage reference.
- Integrity checksum.
- Date and time created.
- Person or process responsible.
- Description of changes.
- Reason for revision, where applicable.
- Approval status.
- Effective date, where applicable.
- Superseded version reference.

The system should distinguish a new version of the same document from an entirely separate document.

### 8.3 Version History

All previous versions must remain identifiable and accessible to authorised users.

Version history should show:
- The sequence of versions.
- Dates of creation.
- Changes or revision notes.
- Approval and effective status.
- The person responsible.
- Relationships to other documents or operational records.

Historical operational records must retain their references to the document version applicable at the time.

### 8.4 Current and Superseded Versions

The system should identify:
- Current version.
- Draft version.
- Approved version.
- Superseded version.
- Withdrawn version.
- Archived version.

These statuses should be configurable according to document category.

A superseded document may remain historically important and must not be automatically deleted.

Where a document is formally withdrawn, the reason and authority for withdrawal should be recorded.

### 8.5 Approval and Effective Dates

Some documents require formal review and approval before they become effective.

The system should support:
- Draft preparation.
- Submission for review.
- Reviewer comments.
- Approval or rejection.
- Effective date.
- Withdrawal or replacement.

An uploaded draft must not automatically become an approved company document.

Approval authority should be defined by document category and company policy.

### 8.6 Document Comparison

Where practical, the system should support comparison between document versions.

This may include:
- Visual comparison of drawings.
- Text differences in policies and procedures.
- Spreadsheet changes.
- Comparison of document metadata.

Comparison is an aid to review and must not replace formal approval.

## 9. Document Access and Confidentiality

### 9.1 General Principle

Document access must follow the common company security and permissions architecture.

Access to an operational record does not automatically grant access to every document attached to it.

Documents may contain information requiring stricter protection than the surrounding operational record.

### 9.2 Confidentiality Classification

The system should support configurable confidentiality levels.

An initial classification model may include:

- **General:** Ordinary operational information suitable for broad authorised company access.
- **Internal:** Company information restricted to personnel with an operational or business need.
- **Confidential:** Sensitive commercial, contractual, financial or personnel information.
- **Restricted:** Highly sensitive information requiring specifically authorised access.

These categories should be reviewed and approved as part of the security architecture.

### 9.3 Record-Level and Document-Level Permissions

The platform must support permissions at different levels.

These may include:
- Company-wide access.
- Department access.
- Project access.
- Camp or location access.
- Individual document access.
- Specific document category access.
- Temporary access.
- Approval-only access.

Document permissions should be capable of overriding broader access where confidentiality requires it.

### 9.4 Sensitive Documents

Certain document categories require special restrictions.

Examples include:
- Medical and clinical records.
- Personal identity documents.
- Employee disciplinary records.
- Confidential employment matters.
- Financial records.
- Legal documents.
- Security-sensitive information.

Medical and clinical documents must follow the specific restrictions established in the security and employee data models.

Access must not be granted merely because a user is a supervisor, manager, accountant or technical administrator.

### 9.5 Viewing and Downloading

The system should distinguish between permissions to:
- View a document.
- Preview a document.
- Download a document.
- Print a document.
- Upload a replacement version.
- Delete or archive a document.
- Share a document externally.

Some document categories may permit viewing while restricting downloading or printing.

These controls should be applied consistently across supported platforms.

### 9.6 Temporary Access

The system should support temporary document access where operationally necessary.

Temporary access should specify:
- Authorised user.
- Document or collection.
- Purpose.
- Granting authority.
- Start date.
- Expiry date.
- Permitted actions.

Expired access should cease automatically.

### 9.7 External Sharing

External sharing must be controlled.

The system should not expose company documents through public links by default.

Where external sharing is authorised, the platform should record:
- Document shared.
- Recipient or organisation.
- Person authorising the sharing.
- Purpose.
- Date and time.
- Expiry or withdrawal conditions.
- Any restrictions applied.

External sharing should be limited to the minimum information necessary.

### 9.8 Access Audit

Access to sensitive documents should be auditable.

The system should record significant events such as:
- Viewing.
- Downloading.
- Printing where detectable.
- Permission changes.
- External sharing.
- Replacement or deletion requests.
- Administrative access.

Audit records should identify the user, document, action and time.

## 10. Document Retention, Archiving and Disposal

### 10.1 Retention Policy

The company must define retention requirements according to document type, legal obligations, operational needs and business policy.

Retention periods should not be hardcoded into application logic.

The system should support configurable retention rules.

### 10.2 Retention Classification

Documents may be classified according to:
- Permanent business record.
- Statutory or regulatory retention.
- Contractual retention.
- Operational retention.
- Temporary working document.
- Supporting evidence.
- Historical reference.

Specific retention periods and disposal rules require confirmation by company management and appropriate professional advice.

### 10.3 Retention Start Events

Retention may begin from different events depending on document type.

Examples include:
- Document creation.
- Contract expiry.
- Employee departure.
- Project completion.
- Transaction closure.
- Incident resolution.
- Replacement by a new approved version.

The system should allow the appropriate retention trigger to be configured.

### 10.4 Archiving

Archived documents must remain identifiable and retrievable by authorised users.

Archiving may involve:
- Moving files to lower-cost storage.
- Reducing routine access.
- Retaining metadata and relationships in the active database.
- Preserving integrity information.
- Maintaining backup and recovery capability.

Archiving must not break references from operational records.

### 10.5 Legal and Management Holds

A document subject to an investigation, legal matter, audit or management hold must not be automatically deleted when its normal retention period expires.

The system should support:
- Hold reference.
- Reason.
- Authorising person.
- Date applied.
- Related case or record.
- Review date.
- Release authority.
- Date released.

A retention hold must override ordinary disposal rules.

### 10.6 Disposal and Deletion

Deletion must be controlled and auditable.

The system should distinguish between:
- Removing an attachment relationship.
- Marking a document as withdrawn.
- Archiving a document.
- Deleting an unnecessary duplicate.
- Authorised disposal of a document and its retained copies.

Deleting a document must not be allowed where it remains referenced by operational records or subject to retention obligations.

Where disposal is authorised, the system should record:
- Document identity.
- Reason.
- Authorising person.
- Date and time.
- Applicable retention rule.
- Disposal method.
- Relevant backup and replication implications.

Physical removal from backup media may occur according to the company's approved backup retention and disposal procedures.

### 10.7 Preservation of Historical Records

Documents supporting completed projects, employment periods, transactions, incidents and production batches may remain important long after the associated activity has ended.

The system must preserve these relationships and allow authorised historical retrieval.

## 11. Search, Retrieval and Document Navigation

### 11.1 Search Requirements

The platform must provide a common document search capability.

Authorised users should be able to find documents using:
- Document title or filename.
- Document identifier.
- Document category.
- Description.
- Keywords and tags.
- Related employee.
- Related project.
- Related machinery or vehicle.
- Supplier or transaction reference.
- Production batch.
- Document date.
- Upload date.
- Document status.
- Other relevant metadata.

Search results must respect document permissions.

A user must not discover restricted document contents or metadata through search results when they are not authorised to access them.

### 11.2 Search by Operational Context

Documents should also be accessible through the operational records to which they are attached.

For example, opening a machinery record should provide access to its authorised manuals, inspections, service documents and repair photographs.

Opening a project should provide access to its plans, reports, instructions and supporting evidence.

Users should not need to know the physical storage location or internal document identifier.

### 11.3 Full-Text Search

Where technically practical, the platform should support full-text indexing of suitable documents.

This may include:
- PDF text.
- Office documents.
- Scanned documents processed through OCR.
- Transcriptions of audio recordings.
- Other supported text-bearing formats.

Extracted text must remain a derived representation.

Search results should identify when text was extracted automatically and may contain recognition errors.

Full-text indexing must respect confidentiality and access restrictions.

### 11.4 Filters and Sorting

Search results should support useful filters, including:
- Category.
- Date range.
- Related operational module.
- Project or location.
- Document status.
- Confidentiality level, within the user's permissions.
- File type.
- Uploader.
- Verification or approval status.

Users should be able to sort results by relevant dates, title or other available metadata.

### 11.5 Document Navigation

The system should provide navigation between:
- A document and its operational record.
- A document and related documents.
- Different versions of the same document.
- Original files and derived representations.
- Supporting evidence and the event it documents.

This should make document history understandable without requiring users to search repeatedly.

## 12. Offline Access and Synchronisation

### 12.1 Offline Document Access

The platform must support controlled local availability of documents on authorised devices.

Documents may be downloaded or cached according to:
- User permissions.
- Operational role.
- Project assignment.
- Document category.
- Available device storage.
- Offline requirements.
- Confidentiality restrictions.

Not every document needs to be available on every device.

### 12.2 Local Document Capture

Users must be able to capture and attach photographs, scans, audio recordings and other permitted files while offline.

Each locally captured document must receive a stable identity before synchronisation.

The device must retain enough information to associate the file with the correct operational record when connectivity returns.

### 12.3 Synchronisation Priority

The synchronisation process should distinguish operational records from large supporting files.

A possible priority is:

1. Essential document metadata and attachment relationships.
2. Small documents required for immediate operational work.
3. Photographs and supporting evidence.
4. Large audio and video files.
5. Non-urgent derived representations and search indexes.

The exact priority should be configurable according to operational requirements.

### 12.4 Synchronisation Status

Users and administrators should be able to distinguish:
- Available locally.
- Awaiting upload.
- Uploading.
- Uploaded to central storage.
- Replicated to backup.
- Download pending.
- Download interrupted.
- Synchronisation failed.
- Verification pending.
- Synchronisation complete.

The system must not confuse successful central upload with successful backup replication.

### 12.5 Conflict Handling

Conflicts may arise when documents or their metadata are changed on different devices while offline.

The system must preserve original files and identify conflicting metadata or version changes.

It must not silently replace a newer or previously approved document.

Where a conflict requires a decision, the system should present the competing versions and relevant history to an authorised user.

### 12.6 Device Loss

If an authorised device is lost or stolen, management should be able to revoke its access.

The architecture should support:
- Device identity.
- Assigned user or department.
- Local encryption.
- Access revocation.
- Removal of future synchronisation permissions.
- Appropriate protection of locally cached documents.

Revocation cannot guarantee that a document already copied or photographed outside the application will be erased.

The platform must therefore combine technical controls with appropriate user responsibilities and device security procedures.

## 13. Security, Integrity and Backup

### 13.1 File Integrity

The system should calculate and retain cryptographic checksums for original files.

Integrity checks should be performed:
- During upload.
- During synchronisation.
- During replication.
- During backup verification.
- During restoration.
- When files are retrieved where appropriate.

Unexpected checksum differences must be identified and investigated.

### 13.2 Encryption

Sensitive documents must be protected according to the common security architecture.

This includes:
- Encryption in transit.
- Encryption at rest.
- Encrypted local device storage.
- Encrypted backups.
- Controlled management of encryption keys.

The document service must use company-controlled security and recovery arrangements.

### 13.3 Backup Integration

Document files and their metadata must be included in the company's backup architecture.

The backup system must preserve:
- Original files.
- Document identifiers.
- Version history.
- Attachment relationships.
- Metadata.
- Integrity checksums.
- Retention and archive information.

A database backup without the corresponding document files is incomplete.

Likewise, file backups without the database relationships may make documents difficult to identify and retrieve.

### 13.4 Backup and Replication Status

The system should monitor document storage backup and replication.

Warnings should identify:
- Failed backup operations.
- Missing files.
- Integrity verification failures.
- NAS unavailability.
- Stale off-site copies.
- Incomplete replication.
- Storage capacity problems.

Critical document storage failures should be visible to technical administrators.

### 13.5 Recovery

The company must be able to restore document records and their associated files following:
- Server failure.
- Storage device failure.
- Accidental deletion.
- File corruption.
- Database corruption.
- Security incidents.
- Loss of a local device.

Restoration must preserve document identity, version history, relationships and access controls.

Recovery procedures should be tested periodically.

### 13.6 Administrative Access

Technical administrators may need to manage storage, backups and recovery.

Technical access must not automatically grant unrestricted business access to confidential document contents.

Administrative actions affecting sensitive records should be logged and subject to the common security architecture.

## 14. Integration with Document-Producing Modules

### 14.1 Employee and Employment Management

The employee module should reference relevant documents, including:
- Employee photographs.
- Identity and registration documents.
- Employment agreements.
- Licences and qualifications.
- Certificates.
- Approved employment-related correspondence.

Sensitive personnel and medical documents must follow their specific access restrictions.

### 14.2 Machinery and Maintenance

The machinery module should reference:
- Equipment manuals.
- Technical specifications.
- Inspection photographs.
- Service reports.
- Repair documentation.
- External workshop invoices.
- Maintenance certificates.

These documents should be accessible through the relevant machinery history.

### 14.3 Projects, Workforce and Operational Management

Project records under DM-003 should reference:
- Project proposals and approvals.
- Project-level decisions.
- Project-team appointment and handover evidence.
- Site photographs.
- Relevant correspondence.

Operational plans, stages, activities and tasks under DM-020 should reference:
- Approved operational plans and revisions.
- Technical drawings and work instructions.
- Task and stage completion evidence.
- Progress reports and delay evidence.
- Operational handover documents and technical verification.

Workforce planning records under DM-019 should reference:
- Workforce demand assessments.
- Proposed and approved allocations.
- Temporary transfer and split-day records.
- Allocation change approvals and handover evidence.

The document service must attach evidence to the authoritative source record and preserve the chronological relationship between the evidence and the project, workforce or operational event. It must not create a duplicate plan, task, allocation or instruction record.

### 14.4 Purchasing, Inventory and Financial Management

Relevant documents may include:
- Supplier quotations.
- Purchase orders.
- Delivery records.
- Receipts.
- Invoices.
- Payment evidence.
- Stock discrepancy reports.
- Supplier correspondence.

Financial and purchasing records must remain linked to their authoritative transactions.

The document service must not create a separate financial transaction merely because an invoice or receipt is uploaded.

### 14.5 Safety and Medical Records

Safety records may reference:
- Incident photographs.
- Witness statements.
- Investigation documents.
- Inspection records.
- Corrective action evidence.

Medical and clinical documents must remain subject to the strict access restrictions defined in the security architecture.

### 14.6 Production and Quality Management

Production records may reference:
- Batch photographs.
- Inspection reports.
- Laboratory results.
- Quality certificates.
- Non-conformity evidence.
- Corrective action records.
- Dispatch and delivery documentation.

Documents must remain linked to the relevant batch and production history.

### 14.7 Reports and Generated Documents

The reporting service should use the common document service to manage generated reports.

Generated reports should retain:
- Report identifier.
- Report type.
- Reporting period.
- Generation date.
- Generating user.
- Approval status where applicable.
- Issued version.
- Distribution history.

An officially issued report should be preserved as an identifiable historical document.

Generating a revised report must not silently replace an earlier issued report.

## 15. Document Management Responsibilities and Audit

### 15.1 User Responsibilities

Users should be able to capture and attach documents within their authorised operational responsibilities.

The application should make the correct document category and operational relationship clear.

Users should not be required to manage physical storage paths or technical identifiers.

### 15.2 Document Administration

Authorised administrators should be able to:
- Manage document categories.
- Configure metadata fields.
- Define retention rules.
- Review storage health.
- Manage document collections.
- Resolve document registration problems.
- Manage archival procedures.
- Review document audit history.

Administrative permissions should be separated from ordinary operational document access.

### 15.3 Audit Events

The system should retain significant document events, including:
- Creation and registration.
- Upload and synchronisation.
- Attachment and detachment.
- Version creation.
- Approval and rejection.
- Metadata changes.
- Access permission changes.
- Viewing or downloading sensitive documents.
- External sharing.
- Archiving.
- Retention holds.
- Disposal.
- Integrity failures.
- Restoration.

Audit records must identify the user or system process, action, affected document and date and time.

## 16. Implementation Sequence

Document management should be implemented as a shared platform service.

A proposed sequence is:

1. Establish document identity, metadata and storage references.
2. Implement original file storage and integrity checks.
3. Implement attachment relationships with operational records.
4. Support common photographs, PDFs and office documents.
5. Implement upload, local capture and synchronisation.
6. Implement versioning and document history.
7. Implement role-based access and confidentiality.
8. Integrate document access with employee, project, machinery, purchasing and safety modules.
9. Implement backup, recovery and storage monitoring.
10. Introduce OCR, full-text search, audio transcription and other derived services.
11. Implement configurable retention, archival and disposal.
12. Extend external integrations and advanced document workflows.

The sequence may be adjusted according to operational priorities and available infrastructure.

## 17. Acceptance Criteria

The document management architecture should be considered ready for implementation when:

- Every managed document has a stable unique identifier.
- Document metadata is separate from physical file storage.
- Operational modules can reference centrally managed documents.
- A document can be linked to multiple authorised operational records.
- Original files are preserved.
- Derived files remain distinguishable from originals.
- Document versions and historical records are retained.
- Confidentiality and access permissions are enforced.
- Sensitive documents receive appropriate additional protection.
- Documents can be captured and attached while offline.
- Interrupted uploads can be resumed without creating duplicates.
- Document storage and database records are backed up together.
- File integrity can be checked.
- Documents can be searched and retrieved according to permissions.
- Retention, archiving and disposal are controlled and auditable.
- Historical reports and issued documents remain identifiable.
- Storage health and backup failures are visible to technical administrators.
- The company can recover documents and their relationships following a failure.
- The architecture can support future storage providers without changing operational document references.

## 18. Open Decisions and Future Refinement

The following matters require further investigation and confirmation:

- Final document categories and metadata requirements.
- Exact confidentiality classifications and access rules.
- Retention periods for each document category.
- Legal and statutory document retention requirements.
- Whether certain document types require formal approval workflows.
- File-size limits and supported formats.
- Local caching policies for different device roles.
- Which documents must be included in the complete local replicas held by both General Managers.
- Whether large media files should be synchronised in full or retrieved on demand.
- Storage capacity and expansion planning.
- OCR and document extraction technology.
- Audio transcription and translation services.
- External document exchange requirements.
- Document disposal procedures and backup retention implications.
- The extent of document access auditing required for different classifications.

These decisions should be finalised during detailed security, infrastructure and operational workflow design.

## 19. Document Status

**Document ID:** DM-014

**Document title:** Documents, Attachments and Records Management Data Model

**Version:** 0.1

**Status:** Initial working draft — not formally approved

**Scope:** Document identity, metadata, file storage, attachments, versioning, access control, retention, search, offline operation, synchronisation, backup, recovery and integration with operational modules.

**Dependencies:** DM-001 — Core Data Model, together with the relevant employee, project, workforce, operational scheduling, machinery, inventory, purchasing, financial, safety and production data models.

This document defines the proposed data model and business requirements. It does not constitute a final database schema, storage implementation or approved records-retention policy.

Further refinement and approval will follow architectural review, security assessment, practical workflow validation and confirmation of company records-management requirements.


---

# Implementation Addendum — Document Metadata and Storage Reference Foundation (30 November 2026)

**Status:** Initial database foundation implemented and migrated. DM-014 remains a partial implementation and the logical model remains an unapproved working draft.

## Implemented database structures

- `documents`: stable company-scoped logical document identity, title, description, DM-017 category reference, confidentiality classification, lifecycle status, retention classification label and capture provenance.
- `document_versions`: immutable version metadata, original filename, MIME type, 64-character SHA-256 checksum, large-file byte size, upload state, capture/upload timestamps, actor and change reason.
- `document_storage_locations`: company-owned logical storage locations, provider/type, encryption state, health state and primary-location designation.
- `document_storage_copies`: physical-copy references for primary, replica, backup and device-cache copies, including relative storage key, replication state and integrity-check timestamps.
- `document_attachments`: auditable, soft-detachable relationships between a managed document or specific version and an operational record.

## Database integrity controls

- Company-safe foreign keys bind documents, versions, storage locations, storage copies and actors to the same company.
- A document's category item must belong to the same company and category.
- An attachment's optional version must belong to the same document and company.
- One active primary storage location is permitted per company.
- One non-failed/non-revoked primary physical copy is permitted per document version.
- Stored or verified file versions require file size, MIME type and SHA-256 metadata.
- SHA-256 values must be lowercase hexadecimal strings of the correct length.
- Storage keys are relative identifiers; absolute paths and parent-directory traversal are rejected.
- Active duplicate attachment relationships are prevented by a partial unique index.
- Detachment preserves the relationship history and requires both detachment actor and timestamp.

## Deliberate implementation boundaries

1. PostgreSQL stores metadata and relationships only. Binary file content is not stored in the transactional database.
2. Physical storage root paths and credentials must remain in protected server configuration, not in database rows. Database storage keys are relative to a configured storage location.
3. The schema can represent local, NAS, object, remote and device storage, but no physical storage provider or upload/download service is active yet.
4. No storage location has been seeded for SPETD because the development document-storage root and operational backup/replication policy have not yet been configured.
5. `DocumentAttachment.target_record_type` and `target_record_id` form a polymorphic relationship and cannot have a conventional foreign key to every operational module. The future document service must validate supported target types, confirm target existence and company ownership, enforce target-record permissions, and provide orphan reconciliation. No attachment API is exposed yet.
6. Document confidentiality is represented in the schema, but document read/download authorization and sensitive-document access auditing are not yet implemented. Restricted clinical documents must not be exposed until the specific access policy is implemented and tested.
7. Retention classification is currently metadata only. Retention rules, legal holds, archival and disposal workflows are not implemented.
8. Document collections, document-to-document relationships, derived representations, OCR, transcription, full-text indexing, external sharing and access-event history remain future slices.
9. No document metadata API or binary upload endpoint is exposed yet. The database foundation must not be mistaken for a usable document-management workflow.
10. A pending upload is not a safely stored document. Only the storage service may transition a version to stored/verified after successful file persistence and checksum validation.

## Implementation references

- Backend model: `app/models/documents.py`
- Migration: `a83aecee47f9_add_document_and_attachment_metadata_.py`
- Tables: `documents`, `document_versions`, `document_storage_locations`, `document_storage_copies`, `document_attachments`

The first DM-014 database slice establishes identity, version, storage-reference and attachment relationships only. It does not complete the storage service, document permissions or records-management lifecycle.
