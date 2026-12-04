# Document Storage and Attachment Design

**Date:** 3 December 2026  
**Status:** Design baseline for DM-014 implementation  
**Scope:** Document metadata, binary storage, version lifecycle, attachment links, access control, audit, retention and future offline transfer.

## 1. Executive decision

The existing database already contains a useful document foundation:

- documents for stable logical document identity and classification.
- document_versions for immutable version metadata and upload state.
- document_storage_locations for logical storage providers.
- document_storage_copies for primary, replica, backup and device-cache copies.
- document_attachments for auditable, soft-detachable links to operational records.

The document metadata and attachment APIs, target resolver, document permission catalogue, private filesystem provider, resumable quarantine-upload API, durable malware-scan queue and bounded worker are now implemented locally. No ClamAV daemon or production storage root is configured. Promotion into primary storage, authenticated download, replication and Android delivery remain disabled or unimplemented.

The implementation must keep file bytes outside PostgreSQL. PostgreSQL owns metadata, relationships, lifecycle state, checksums, audit and replication state. A configured storage provider owns the bytes.

Do not enable document binary delivery to Android until upload recovery, device encryption, permission-revocation purge, offline retention and cache integrity are implemented and tested.

## 2. Existing schema assessment

### 2.1 Existing strengths

- Company-bound composite foreign keys protect document/version/storage relationships.
- Document versions have stable version numbers and SHA-256 metadata.
- Stored/verified versions require file size, checksum and MIME metadata.
- Storage keys must be relative and cannot contain dot or dot-dot path segments.
- Storage roots are deliberately absent from the database. Physical roots belong in server configuration.
- A primary storage copy is unique per version.
- Attachment links are company-bound, version/document-bound and soft-detachable.
- Confidentiality has four fixed states: general, internal, confidential, restricted.
- Document status has explicit active, archived, withdrawn states.

### 2.2 Gaps to close

- Upload sessions, sequential chunk receipts, quarantine assembly and a bounded cleanup/expiry worker are implemented. The development systemd timer is installed but intentionally disabled until document storage is configured.
- The DocumentVersion upload_status check now includes quarantined, with database-enforced session/chunk invariants.
- A private local filesystem provider is implemented. Production storage-root, mount, encryption and backup configuration remain infrastructure decisions.
- Authenticated upload and metadata/attachment APIs are implemented. Malware scanning, promotion/verification, authenticated download and replication remain outstanding.
- Allowlisted Project and Operational Task attachment target resolvers are implemented. Additional target types still require their own privacy/scope reviews.
- Document-specific permissions and confidentiality gates are implemented.
- Sensitive metadata and upload lifecycle actions are audited. A complete access/download audit path remains outstanding until downloads exist.
- No centrally managed attachment-purpose catalogue; the API currently enforces fixed target-specific purpose allowlists.
- No retention hold/legal hold model or lifecycle service.
- A ClamAV Unix-socket adapter, durable scan-job/attempt schema and bounded worker are implemented locally. No scanner daemon, signature freshness policy, verified promotion or safe preview/derivative pipeline is configured or enabled.
- No search/index service.
- No device-cache encryption/purge protocol.
- No complete storage consistency/restore verification procedure.

## 3. Security model

A document is not readable merely because its linked Task, Project or Employee record is readable. Access is the intersection of:

1. Active company membership.
2. Document-level permission.
3. Document confidentiality permission.
4. Target-record permission and current scope, when the document is attached to an operational record.
5. Document status and retention rules.
6. Storage-copy availability and verification state.

The attachment link must never grant access to its target record, and target-record access must never bypass document confidentiality.

### 3.1 Initial permissions

Add the following permission codes to the central catalogue:

- documents.read
- documents.create
- documents.manage
- documents.upload
- documents.download
- documents.attach
- documents.detach
- documents.archive
- documents.storage.manage
- documents.audit.read
- documents.read.confidential
- documents.read.restricted

All document permissions are company-scoped initially. Target-domain access is evaluated independently against the linked record. Avoid inventing a generic document scope that overrides project/site/department scope.

The global company_admin template receives all document permissions. Existing company-owned role copies are not silently overwritten; use safe template reconciliation and explicit review for unlinked legacy roles.

### 3.2 Confidentiality rules

- general: requires documents.read.
- internal: requires documents.read.
- confidential: requires both documents.read and documents.read.confidential.
- restricted: requires both documents.read and documents.read.restricted.

The uploader cannot grant themselves a higher confidentiality class through an ordinary upload. Classification changes require documents.manage, an audit event and a recorded reason.

Initial default is internal, matching the existing schema. Do not infer classification from a filename or MIME type.

### 3.3 Target-record access

Use an explicit allowlist of target resolvers. Each resolver must:

- Confirm the target exists.
- Confirm target company equals document company.
- Apply the target domain's current record-level read/write scope.
- Return the same not-found response for missing and out-of-scope targets.
- Refuse unknown target types.

Initial targets should be limited to records whose access rules are already implemented and tested, beginning with Project and Operational Task. Add Employee, machinery, safety, training and inventory targets only with their own privacy/scope reviews.

For a Task attachment, the caller needs documents.read plus the applicable Task read permission and project scope. Upload/attach requires documents.attach plus the applicable Task mutation/attachment authority. tasks.read does not grant documents.download or override confidentiality. If one document is linked to multiple active targets, direct document detail requires access to every active target; one visible link must not expose content also linked to an inaccessible project.

### 3.4 Restricted data

Do not store clinical medical records, private personnel files, payroll/tax documents, disciplinary evidence or identity documents in ordinary operational Task attachments. These need dedicated data classes, narrower permissions, separate retention and audit rules.

Operational Task evidence should be limited to work execution: inspection photographs, equipment condition, delivery evidence, work completion evidence, permits and other project execution records.

## 4. Storage architecture

### 4.1 Provider boundary

Implement a provider interface independent of the database:

- stage_upload
- finalize_upload
- open_read
- delete_uncommitted
- verify_object
- replicate_object
- health_check

The first provider may be a local filesystem provider configured by an absolute server-side root. A NAS provider can use the same interface when a stable mounted path and operational health checks are available. Object storage can be added later without changing document APIs.

Never accept a physical path or storage key from a client. Generate opaque storage keys server-side. Do not expose mount paths, NAS names, internal hostnames or storage credentials in API responses.

### 4.2 File placement

- PostgreSQL stores metadata only.
- Stage incomplete uploads in a non-public temporary directory.
- Finalise with an atomic rename/move on the same filesystem where possible.
- Store files under opaque generated keys, not original filenames.
- Keep the original filename as metadata only.
- Keep primary files, replicas and backups in separately configured roots/locations.
- Do not use cross-company content-addressed deduplication.

The storage root is configured outside the database. A database row describes the logical location and provider code, not the actual mount path.

### 4.3 Encryption and backup

The primary storage encryption mechanism remains an infrastructure decision. The implementation must support encrypted volumes/filesystems and must not assume that a NAS is encrypted merely because it is local.

The Singapore/main-office backup must be encrypted independently of the primary copy. Backup keys must not be stored beside the backup data. Backup completion is not considered successful until checksum verification is recorded.

A database backup without all referenced primary/replica/backup file objects is incomplete. A restore drill must verify both metadata and binary content.

## 5. Upload lifecycle

Use a durable upload-session record so uploads can be retried and resumed without trusting client state. Add a quarantined value to the DocumentVersion upload_status constraint in the same migration that introduces upload sessions. The intended lifecycle is pending_upload → uploading → quarantined → stored → verified, with failed reachable from any pre-verified state. Do not permit a client or ordinary metadata endpoint to set these lifecycle states directly.

Proposed lifecycle:

1. POST /documents creates the logical Document and initial DocumentVersion in pending_upload.
2. POST /documents/{document_id}/versions/{version_id}/upload-sessions creates a short-lived authenticated upload session with a maximum expected size and optional client checksum.
3. Upload chunks to the session. Each chunk is idempotent and bound to company, document, version, user/device, offset and session expiry.
4. The server assembles the staged file, calculates actual size and SHA-256, sniffs MIME from content and validates filename/extension consistency.
5. Mark the completed staged object quarantined. Quarantined bytes are not downloadable and remain outside the primary readable storage namespace.
6. After validation and any required malware scan pass, atomically finalise the object into primary storage and mark it stored.
7. Verify the final stored object against the server-calculated SHA-256 and recorded size, create the primary DocumentStorageCopy, and mark the version verified.
8. Record uploader, timestamp, size, detected MIME, checksum, provider/location and audit event.
9. Failed or expired sessions leave no readable DocumentVersion and are cleaned by a bounded background job.

A client-provided MIME type or checksum is a hint, not authoritative evidence. The server calculates and stores the final values.

### 5.1 Upload security

- Stream to disk/provider in bounded chunks. Never buffer an unbounded file in application memory.
- Enforce configurable maximum file size and upload-session lifetime.
- Validate file signatures and MIME by content, not extension alone.
- Reject path separators/control characters and normalise the original filename.
- Generate storage keys server-side.
- Prevent archive/path traversal when extracting or previewing content. Do not extract uploaded archives in the initial release.
- Keep staged and quarantined files outside any web-served directory.
- Add malware scanning through a replaceable scanner interface. If no scanner is configured, document the resulting risk and do not claim files are malware-cleared.
- Do not generate previews or OCR text until the source is verified and the processing service is isolated.

## 6. Download lifecycle

Downloads must be authorised at request time, not by possession of a permanent URL.

- Resolve document and version under company scope.
- Re-evaluate document permissions, confidentiality, status and target-record access.
- Require a verified, available storage copy.
- Stream from the provider through the authenticated API or use a very short-lived internal transfer token if direct transfer is later needed.
- Log access to confidential/restricted documents, including actor, document/version, target, timestamp, outcome and device where available.
- Do not log file contents, access tokens or signed download secrets.
- Never return physical storage paths or reusable public URLs.

A withdrawn or archived document is not automatically downloadable. The lifecycle policy must define whether managers with documents.manage may retrieve archived records.

## 7. Attachment lifecycle

An attachment is a relationship, not a copy of the file.

- Attach a Document or a specific DocumentVersion to an allowlisted target record.
- Default to attaching the current verified version at the time of attachment.
- Preserve the version identity so later document versions do not silently rewrite historical evidence.
- Use the existing soft-detach fields. Detach never deletes the document or binary.
- Record attachment purpose from a controlled allowlist, not arbitrary client strings.
- Require a meaningful reason for detaching evidence from a completed/approved operational record.
- Prevent attaching a document to a target in another company.
- Validate target existence and scope in the same transaction as attachment creation.
- Return only metadata the caller is allowed to see. A hidden attachment must not disclose document title, filename, category, checksum or uploader.

For completed Task evidence, attachment changes should be auditable and may require a dedicated post-completion evidence permission rather than ordinary tasks.assign.

## 8. Retention, legal holds and deletion

Do not physically delete a document merely because it is detached, archived or no longer linked.

Add an explicit retention/hold model before implementing destructive lifecycle actions. It should support:

- Retention classification and policy version.
- Retention start date and minimum retention period.
- Legal/management hold with actor, reason, effective time and release history.
- Review/expiry eligibility.
- Approval for irreversible purge.
- Purge audit and verification that no active attachment, hold or required replica remains.

The initial implementation supports archive/withdraw and soft detach only. Physical purge remains disabled until retention rules are approved.

## 9. Offline and synchronisation boundary

Document metadata and binary transfer are separate channels.

- Do not put file bytes in sync outbox JSON.
- Do not enable document or attachment Android delivery in the first implementation.
- A future device cache must use encrypted local storage and per-document cache manifests.
- Device access revocation, target-scope loss, confidentiality change, document withdrawal and attachment detach must invalidate cached access and trigger purge.
- Offline upload requires an idempotent upload session and a server-side receipt/verification state. A local file is not a verified server document.
- Device-originated files remain untrusted until server validation and scanning complete.
- Never let a device-supplied user ID, target ID or confidentiality value act as authority.

## 10. Implementation sequence

### D1. Permission and target policy
**Status: Implemented**
- Document permissions and confidentiality policy helpers.
- Target resolver registry for Project and Operational Task only.
- Company/scope/hidden-target tests.
- No file-byte exposure.

### D2. Metadata API
**Status: Implemented**
- Create/list/detail/update/archive Document metadata.
- Immutable DocumentVersion metadata in pending_upload state.
- Document access/audit events.
- Attachment create/list/detach for Project and Operational Task, requiring verified versions and healthy primary copies.

### D3. Storage provider and upload sessions
**Status: Partially implemented**
- Upload-session/chunk models and migrations; upload_status includes quarantined.
- Database guards enforce sequential chunk receipts, immutable chunk rows, monotonic progress and legal upload-session state transitions.
- Private local filesystem provider uses opaque relative keys, no-follow directory traversal, atomic no-overwrite writes, checksum verification and a fail-closed configured root. It captures the root filesystem identity and rechecks it on every operation; when mount enforcement is enabled, it also rechecks that the mount remains present, preventing fallback writes into an exposed local mount-point directory.
- Authenticated, resumable chunk upload and idempotent retry API.
- Bounded assembly, server-calculated SHA-256, content-signature MIME detection and filename/extension validation.
- Completed uploads are recorded in quarantine only. No primary storage copy is created and no download is possible.
- Still outstanding: malware scanner integration, scanner result workflow, promotion into primary storage, verified-copy creation, final-object verification and authenticated download.

### D4. Attachment API, authenticated download and storage verification
**Status: Partially implemented**
- Attachment/detachment APIs with fixed target-specific purposes and target-specific read/write scope are implemented.
- Still outstanding: streamed authenticated download, full storage health/checksum lifecycle, replica/backup worker and restore verification.

### D5. Retention and search
- Add retention/hold model and approval workflow before purge.
- Add metadata search with the same document and target scope checks.
- Add safe derivatives/OCR only after content security controls exist.

### D6. Offline transfer
- Design and test encrypted device cache, resumable offline upload, cache manifest, revocation purge and conflict recovery.
- Keep Android policies disabled until the full end-to-end client protocol passes.

## 11. Acceptance criteria

- No API accepts client-supplied physical paths or storage keys.
- No document bytes are stored in PostgreSQL or sync outbox JSON.
- Cross-company document/version/storage/attachment references are rejected.
- Unknown attachment target types are rejected.
- Document read/download always applies both document confidentiality and target-record scope.
- Hidden targets return not found without leaking titles or filenames.
- Stored/verified versions always have server-calculated size, MIME and SHA-256.
- Incomplete, failed, quarantined or unverified uploads cannot be downloaded.
- Attachment detach preserves the document and version.
- Confidential/restricted access is auditable.
- Physical purge is impossible while a hold or retention requirement exists.
- Restore testing verifies both metadata and binary files.
- Android document and attachment policies remain disabled until encrypted cache and purge are proven.

## 12. Open infrastructure decisions

The following must be resolved before production storage is enabled:

- Primary storage host and filesystem/NAS mount.
- Primary at-rest encryption mechanism and key custody.
- Singapore/main-office backup target, encryption and restore ownership.
- Storage capacity, growth limits and free-space alarms.
- Maximum upload sizes by file class.
- Malware scanner deployment and fail-closed policy.
- Supported MIME/file classes and preview policy.
- Retention classifications and legal-hold authority.
- Who may view confidential/restricted documents.
- Recovery point and recovery time objectives for binary storage.
- Behaviour when the primary NAS is unavailable or disconnected.

Until these decisions are made, the document subsystem remains metadata-only and no production upload/download service should be enabled.

## 13. D1 implementation checkpoint — 3 December 2026

The first policy slice is implemented:

- Added all twelve document permission codes to the central catalogue and global company_admin template.
- Synchronized the access-control catalogue in the local development database. Existing company-owned roles were not silently modified.
- Added a document confidentiality gate for general/internal, confidential and restricted classes. Confidential and restricted each require their own additional permission; documents.download is independent from documents.read.
- Added an explicit attachment-target resolver for Project and Operational Task only. It checks company ownership and the corresponding projects.read/tasks.read or projects.manage/tasks.manage scope. Missing and out-of-scope targets return the same 404.
- Added a combined document-attach guard requiring documents.attach and target-domain write authority.
- Archived/withdrawn documents cannot be downloaded through the policy helper. Binary verification remains a separate required check for the eventual download service.
- Tests cover confidentiality separation, download separation, archived download denial, project/task target scope, cross-company/unknown targets and the company_admin permission template.

This is policy infrastructure only. No document metadata API, attachment API, upload session, storage provider or binary endpoint has been enabled. No database schema migration was required. Android document/attachment delivery remains disabled.

## 14. D2 implementation checkpoint — 3 December 2026

The metadata and attachment API layer is now implemented locally:

- Document create, standalone list, detail, metadata update, confidentiality change, archive/withdraw, version list and new-version creation.
- Version metadata is append-only through the API. A new version is created instead of mutating an existing version's file identity.
- Document descriptions are returned only to callers with documents.manage. Creator/uploader IDs and version change reasons are withheld unless documents.audit.read is granted.
- Confidential/restricted metadata access is written to the audit log. Document creation, metadata edits, classification changes, version creation, archive/withdraw and attachment changes are audited.
- Attachment create/list/detach endpoints support Project and Operational Task only. Purpose is a fixed, target-specific allowlist; callers cannot supply arbitrary purpose labels.
- A new attachment must name a version belonging to the same document and company. The version must be verified and have a checksum-verified, available primary storage copy in an active healthy location.
- Attach requires documents.attach plus both target-domain read and write scope. Detach requires documents.detach plus target-domain read and write scope and a reason. Missing/out-of-scope targets remain hidden as 404.
- Attachment responses omit actor identity and free-text descriptions. Existing legacy attachment rows may have a null version ID, so the read schema preserves that possibility.
- Duplicate active attachment links return 409. Detach is soft-only and never deletes a document or binary.
- The API still has no binary upload/download endpoint or storage provider. No client can set a version to verified through these routes. D3 must provide the trusted verification transition.
- No database migration was required for the API layer. Android document/attachment delivery remains disabled.

Focused document/access-control/catalogue tests: 9 passed. The full backend suite and Alembic check are being rerun after the attachment API addition.

### D2 verification result

- Full backend suite after attachment endpoints: **331 passed** in 314.49 seconds.
- Focused document/access-control/catalogue tests: **9 passed**.
- python -m compileall -q app tests migrations: passed.
- alembic check: no new upgrade operations detected.
- git diff --check: passed.

## 15. D3 storage-provider foundation — 3 December 2026

A local filesystem/NAS-mounted provider foundation is implemented in app/services/document_storage.py.

- A provider Protocol defines atomic object write, internal object read, inspect, checksum verification, delete and health-check operations. API authentication and document/target authorization remain mandatory before a caller invokes the provider.
- The local provider requires an already-existing absolute root. It never creates a missing root. This prevents a disconnected NAS mount point from silently becoming a directory on the server's local disk.
- Mount enforcement defaults to true when loading from the environment. A local non-mounted development directory requires an explicit DOCUMENT_STORAGE_REQUIRE_MOUNT=false override. The environment example documents the production setting but leaves the storage root unset.
- Object keys must be relative, opaque and traversal-free. Parent directories are opened by directory descriptor with O_NOFOLLOW; object reads and writes are also relative to directory descriptors. Symlinked parents and objects are rejected.
- Writes use a private temporary file, hold an exclusive advisory `flock` for the complete write/finalisation lifetime, fsync and atomic no-overwrite hard-link finalisation. Existing objects are never silently replaced. The daily upload-cleanup maintenance script also performs a bounded stale-temp sweep: only exact provider temp names older than 24 hours, regular files opened without following symlinks, and objects whose exclusive lock can be acquired are eligible. Device/inode identity is rechecked before unlink. The sweep is idempotent and descriptor-relative. Production must verify that the selected NAS filesystem/protocol provides the required advisory-lock semantics before enabling cleanup.
- The provider enforces a maximum object size while streaming, calculates SHA-256, supports checksum/size verification, and includes a write/read/delete health check.
- The provider is not yet connected to an API or configured with a real storage root. No production file operations are possible through the document routes. Upload-session persistence, chunk idempotency, quarantine, scanning and finalisation remain D3 work.
- Provider unit tests: 10 passed. No database schema change or migration.

### D3 verification and policy refinements

- Attachment write scope now requires both target read and target manage permissions, not merely write authority.
- Attachment purpose is checked against the target type: project records cannot receive Task-only evidence labels, and vice versa.
- A primary copy is eligible for attachment only when both checksum and last verification timestamps exist and the primary storage location is active, healthy and has a recorded health-check time.
- Focused document, attachment and provider tests after these refinements: **15 passed**.
- Full backend suite after the provider foundation: **340 passed** in 256.01 seconds.
- compileall, Alembic check and diff checks passed. No migration was introduced.

## 16. D3 resumable-upload ledger schema — 3 December 2026

Migration 61d2ff58feac adds:

- document_upload_sessions, bound by composite foreign keys to one company, Document, DocumentVersion, creator membership and optional originating device.
- document_upload_chunks, an immutable receipt ledger with sequential chunk number, byte offset, size, SHA-256 and opaque relative staging key.
- A partial unique index allows only one open/assembling/quarantined upload session per document version.
- The DocumentVersion upload state constraint now includes quarantined, which is deliberately not equivalent to stored or verified.
- Database guards require chunks to be inserted sequentially and contiguously while the parent session is open, within the configured session limits.
- Chunk receipts cannot be updated or deleted through ordinary application SQL.
- Session identity, uploader, device, expected size/checksum, chunk limit and expiry are immutable. Progress can advance by exactly one inserted chunk at a time.
- Session state transitions are constrained: open to assembling/failed/expired; assembling to quarantined/failed; quarantined to verified/failed. Terminal states cannot be reopened.
- Quarantine storage metadata can be sealed only during assembling to quarantined and cannot later be replaced.

The migration has been applied to the local development database. The database test exercises sequential progress, out-of-order rejection, immutable receipts, immutable session limits, active-session uniqueness and state-transition guards.

This schema is not yet connected to upload routes. The API must still provide bounded chunk streaming, retry-safe storage writes, final assembly, checksum verification and quarantine. No malware scanner or binary download path exists.

### D3 schema/provider focused verification

- Focused document storage, upload-ledger, metadata and attachment suite: **17 passed**.
- The new upload-session migration is applied locally and Alembic reports no schema drift.
- Full backend suite will be rerun after the upload-session service/API is implemented.

### D3 upload-ledger hardening — migration 131e2d142ca6

A second database migration tightens the upload ledger before any chunk API is exposed:

- A session cannot enter assembling, quarantined or verified unless received bytes equal the expected file size.
- Non-final chunks must exactly equal the server-configured chunk size; only the final chunk may be shorter.
- Expired sessions cannot accept chunks, advance progress or begin assembly.
- Assembly requires a complete non-empty chunk sequence.
- Upload session rows are protected from deletion by an explicit database trigger. Test teardown disables user triggers only for its isolated temporary company rows.

Migration 131e2d142ca6 is applied locally. Alembic reports no schema drift, and the upload-ledger state/trigger test passes.


## 17. D3 implementation checkpoint — 3 December 2026

The resumable quarantine-upload slice is now implemented locally:

- Added durable upload-session and chunk-receipt tables. Database constraints bind sessions to the same-company document/version/uploader/device, prevent duplicate active sessions and duplicate chunk positions/storage keys, enforce bounded sizes and SHA-256 formats, and constrain legal state transitions.
- PostgreSQL triggers enforce sequential, contiguous chunk receipts; chunk receipts are immutable; upload progress can advance by one accepted chunk only; upload-session identity and limits cannot be rewritten; quarantine metadata is sealed once.
- Added a private local filesystem storage provider. It requires an explicitly configured absolute root, can require a real mounted filesystem, refuses symlink traversal, creates opaque server-generated keys, uses atomic no-overwrite writes, and supports streaming reads, deletion and checksum verification. It does not create a missing storage root, avoiding accidental writes to a local mount-point directory when a NAS is disconnected. Writes hold an advisory lock on their random temporary file; the existing disabled daily upload-cleanup job now removes only matching, unlocked temporary files older than 24 hours, with bounded descriptor-relative traversal and symlink/inode checks. NAS advisory-lock compatibility must be verified before production activation.
- Added authenticated upload-session creation/status, bounded chunk upload and finalisation endpoints. Default limits are 100 MiB per file, 4 MiB per chunk and a two-hour session lifetime; server configuration can tune these within hard upper bounds.
- Chunk uploads require a matching Content-Range and SHA-256, are sequential and contiguous, and can be retried idempotently only with the original chunk bytes. The server verifies the actual body rather than trusting a client checksum header.
- Finalisation rechecks the entire chunk ledger, independently hashes each staged chunk and the assembled object, detects supported MIME types from content and rejects filename/content mismatches. The supported initial set is PDF, common raster images, MP4, UTF-8 text formats and Office Open XML documents.
- The assembled file is recorded in quarantine. The version remains non-downloadable; no primary DocumentStorageCopy is created and no claim of malware clearance is made. Unsupported or mismatched content fails closed.
- Upload sessions are bound to the creating user, with documents.manage allowing authorised management access. No device-token binding or Android upload route has been enabled yet.
- Tests cover resumable chunk upload, exact retries, chunk order/size rules, chunk and whole-file checksums, unsupported content, filename/content mismatch, quarantine-only behaviour, unavailable storage, cleanup state transitions, preserved quarantine objects, one-way cleanup markers and idempotent retries. The full backend suite passes 350 tests, including the cleanup worker, migrations, storage-root revalidation and retry behaviour.
- A bounded cleanup worker now expires overdue open sessions, marks long-stuck assembly sessions failed after a one-hour grace, removes staged chunk objects in batches, and removes deterministic orphan quarantine objects only for failed/expired sessions whose quarantine object was never registered in PostgreSQL. A registered quarantine object is preserved even if a later review marks its session failed. Immutable upload and chunk receipts remain in PostgreSQL. One-way storage-deletion markers make cleanup retry-safe; storage errors leave markers unset for a later run.
- Added the daily 03:15 user-level systemd service/timer after the existing backup and sync-snapshot cleanup jobs. The timer is installed but disabled because DOCUMENT_STORAGE_ROOT is not configured on this development machine. It must not be enabled until the production storage mount, permissions and backup policy are deliberately configured.
- The upload API is not production-enabled merely because the code exists. A valid DOCUMENT_STORAGE_ROOT and deliberate mount/permission/backup configuration are still required. Malware scanning, promotion, verified download and Android transfer remain blocked.

This completes the first server-side resumable quarantine intake slice, not the complete document lifecycle. Keep D4, malware scanning, download and Android delivery disabled until their independent controls are implemented and tested.


## 18. Bounded upload cleanup checkpoint — 3 December 2026

- Migrations d82a05282a43 and 598d5330a482 add document_upload_chunks.storage_deleted_at, document_upload_sessions.quarantine_cleanup_completed_at and partial indexes for bounded cleanup scans.
- PostgreSQL allows each cleanup marker to be set once only. A chunk's staging object can be marked deleted only after its parent session is quarantined, verified, failed or expired. Chunk receipt fields remain immutable.
- cleanup_document_upload_storage handles at most the configured number of expired/stale sessions, staged chunk objects and failed/expired quarantine objects per run. Default batch size is 500; hard maximum is 5,000. It supports an optional company filter for isolated maintenance and tests; the scheduled job processes all companies.
- Open sessions expire at their configured deadline. Assembly sessions left stuck beyond their expiry plus a one-hour recovery grace are marked failed. Their DocumentVersion is returned to failed upload state when appropriate.
- Staged chunk objects are removed for quarantined/verified sessions after the assembled quarantine object is authoritative, and for failed/expired sessions. Deterministic orphan quarantine objects are removed only for failed/expired sessions with no registered quarantine key. A registered quarantine object is retained even if a later scan/review marks the session failed; quarantined and verified source objects are never removed by this worker.
- Storage deletion is idempotent. Missing objects count as already cleaned; filesystem errors do not set the marker, so the next run retries. Immutable session/chunk metadata remains for audit and recovery history. The storage provider also rechecks mount presence/root identity on every operation, failing closed if the mount disappears or the root is replaced.
- Systemd service/timer files are installed for daily 03:15 execution, after backup and sync snapshot cleanup. The timer remains disabled because DOCUMENT_STORAGE_ROOT is not configured locally. Do not enable until storage root, mount enforcement, permissions and backup arrangements are configured.


## 19. D4 malware scanning and verified promotion gate — planned

**Status: Unix-socket adapter and durable scan worker implemented and tested locally. Promotion and download remain unimplemented and blocked by deployment gates.**

The current upload endpoint stops at a validated quarantine object. It verifies chunk receipts, whole-file SHA-256, supported content signatures and filename/extension consistency, but it does not establish that a file is malware-free. The development host has no ClamAV daemon/client installed or configured. A quarantined version remains unavailable for download and cannot be attached to an operational record.

### 19.1 Scanner contract

- Implemented a scanner protocol that accepts a stream and returns a structured result, never a bare boolean.
- Outcomes must distinguish clean, infected, unavailable, timeout and scanner error. Only an explicit clean verdict from a healthy, sufficiently current scanner can pass the promotion gate.
- Record scanner engine version and signature/database version with every completed attempt. Bind the result to the exact quarantine SHA-256 and byte size.
- The first adapter is implemented in app/services/document_scanning.py. It communicates with a local ClamAV daemon over a Unix domain socket, obtains engine/signature version information, and streams INSTREAM data using the documented NUL-framed commands and four-byte network-order chunk lengths. It has no TCP mode. Upload finalisation enqueues a durable job; the worker invokes this adapter asynchronously. No production daemon is configured.
- Adapter tests use a local fake Unix-socket daemon; eight tests verify framing, bounded chunking, strict clean/infected/error verdicts, missing daemon, invalid endpoint/version and size-limit fail-closed behaviour. They do not replace an integration test against an installed ClamAV daemon.
- Stream the quarantine object to the scanner in bounded chunks. Do not load a complete file into application memory or extract archives.
- Treat scanner unavailability, stale signatures, unsupported scanner responses, timeouts and protocol errors as non-clean. They must never fall through to promotion.
- Scanner signature freshness threshold and update/maintenance procedure are operational decisions still to be approved. Intermittent Starlink connectivity makes this an explicit availability-versus-risk decision.

### 19.2 Durable scan attempts and worker

**Status: Implemented and regression-tested locally; not production-enabled.**

- Store immutable scan-attempt records tied by company/document/version/upload-session identity.
- Record object SHA-256, byte size, scanner provider, engine version, signature version, verdict, a sanitised threat identifier when infected, start/completion timestamps and a correlation identifier. Never store file bytes or sensitive scanner command output in audit logs.
- Use a durable queued/leased worker model. Claim work in short database transactions with row locks and skip-locked semantics; do not hold a database transaction open while scanning a large file.
- Persist lease expiry and reclaim abandoned work after worker crashes. Retry unavailable/error/timeout outcomes with bounded backoff. Do not retry an infected verdict automatically.
- A scan attempt is valid only for the exact immutable quarantine object digest. If the object is missing, replaced or has a different digest, reject the attempt and keep the version unavailable.
- Begin with low scanner concurrency to protect the modest server hardware. Make concurrency and timeouts explicit server configuration, bounded by hard limits.

### 19.3 Promotion gate

A clean scan does not itself make a document downloadable. Promotion must be a separate, transactional workflow:

1. Re-lock and revalidate the upload session, document, version, quarantine key and current object digest.
2. Confirm a clean scan attempt for that exact digest and a scanner signature database within the approved freshness window.
3. Resolve the company's active primary DocumentStorageLocation. It must be healthy, have a recent successful health check, and meet the approved encryption policy.
4. Copy the quarantined object into the primary object namespace using a server-generated key. Never accept a storage key or location from the client.
5. Verify the primary object by independently calculating its byte size and SHA-256.
6. In one database transaction, create the primary DocumentStorageCopy with verified replication status and checksum timestamps, then transition the version/session to verified.
7. If the copy or verification fails, leave the quarantine object and metadata intact. The version remains quarantined and unavailable; a retry must be safe and idempotent.
8. Record a minimal audit event for scan outcome and promotion. Do not put file content, original filename or raw scanner output in audit details.

The quarantine object should remain isolated after an infected verdict. Do not automatically delete registered infected objects until a security-evidence retention and legal-hold policy is approved. The existing cleanup worker deliberately preserves registered quarantine objects.

### 19.4 Required tests and deployment gates

- Clean, infected, unavailable, timeout, malformed response and stale-signature scanner outcomes.
- Scanner protocol framing, bounded streaming, disconnects and maximum-file handling.
- Tampered/missing quarantine object between upload and scan, and between scan and promotion.
- Scanner result bound to digest, size, upload session and company.
- Worker crash, lease expiry, duplicate worker, retry and concurrent promotion.
- Primary-location unavailable/unhealthy/unencrypted, copy failure, checksum mismatch and idempotent recovery.
- No download or attachment eligibility before successful primary-copy verification.
- Audit records contain no file bytes, original filename or raw scanner output.

Do not implement the promotion worker or enable downloads until the production storage root and primary location are configured, mount/encryption/backup arrangements are verified, ClamAV deployment and signature-update policy are approved, and infected-file retention is decided. A scanner library or daemon being installed is not by itself permission to expose files.

Protocol reference: ClamAV official ClamD Protocol documentation, https://docs.clamav.net/manual/Usage/ClamdProtocol.html.


## 20. D4 ClamAV transport adapter checkpoint — 3 December 2026

- Added app/services/document_scanning.py with a small scanner protocol and ClamAV Unix-domain-socket adapter. The adapter requests the daemon's engine/signature version, then streams content using NUL-framed INSTREAM commands and four-byte network-order chunk lengths.
- The adapter supports no TCP transport. It validates the configured endpoint as a Unix socket, enforces a hard byte ceiling and bounded stream chunks, applies a timeout, limits daemon reply size, and accepts only the exact `stream: OK` clean response. Infected and scanner-error verdicts remain distinct; unknown responses are protocol errors.
- Eight isolated tests use a fake local Unix-socket daemon to exercise command framing, chunk streaming, clean/infected/error outcomes, missing daemon, non-socket endpoint, malformed version, strict verdict parsing and size-limit disconnect behaviour.
- Full backend suite: **358 passed** in 260.71 seconds. `compileall`, `git diff --check` and `alembic check` passed; no migration or schema change.
- The development host still has no ClamAV daemon/client installed, and no scanner configuration exists. The adapter has not been connected to an upload worker, durable scan-attempt ledger, promotion process or download route. It is not evidence that any uploaded file has been scanned.

At the time of this historical transport-adapter checkpoint, only the adapter existed. Section 21 supersedes that implementation status with the durable queue and worker. Signature freshness policy, primary-copy promotion, and infected-object retention remain unresolved deployment gates.


## 21. D4 durable malware-scan queue and worker checkpoint — 3 December 2026

The durable scan-queue slice is implemented locally. It extends the transport adapter from section 20 without enabling promotion or downloads.

### 21.1 Database and upload integration

- Migration 48ffe5c922a0_add_durable_document_malware_scan_queue.py creates document_scan_jobs and document_scan_attempts. The migration is applied to the local development database; current Alembic head is 48ffe5c922a0.
- A scan job is unique to the company, document version and exact quarantine SHA-256. Composite foreign keys bind it to the same-company document version and upload session.
- Upload finalisation enqueues the job in the same database transaction as the quarantine state transition. Repeated finalisation returns the existing job and cannot create duplicates.
- document_scan_attempts has a database trigger preventing UPDATE/DELETE. The production role script now grants campops_app SELECT/INSERT only for this table.

### 21.2 Worker behaviour

- app/services/document_scan_jobs.py claims one job with FOR UPDATE SKIP LOCKED, stores a random lease token and commits before any file I/O or scanner work.
- Expired leases are reclaimable. A lease that expires on its final permitted attempt is explicitly marked failed and audited instead of remaining stuck forever.
- Scanner/storage failures use bounded exponential retry. Infected results are terminal and are not automatically retried or deleted.
- The quarantine object is independently verified against the recorded byte size and SHA-256 before scanning. The exact stream consumed by the scanner is also hashed and compared with the immutable upload digest, closing the verify-then-read gap. The scanner must consume the complete stream before its verdict can be accepted.
- Outcomes distinguish clean, infected, unavailable, timeout and scanner/protocol error. Scanner engine and signature versions are stored with each completed attempt.
- The worker only updates the scan job and immutable attempt history. A clean result does not change the DocumentVersion or upload-session state, create a primary DocumentStorageCopy, or permit attachment/download.

### 21.3 Worker execution and deployment boundary

- scripts/scan_document_quarantine.py processes a bounded batch; default batch size is five, with a hard maximum of twenty.
- deploy/systemd/campops-document-scan.service and .timer provide a oneshot worker triggered every minute. systemd-analyze verify passes.
- The unit/timer templates have not been installed or enabled. The development host has no configured ClamAV daemon/socket and no approved DOCUMENT_STORAGE_ROOT. The upload-cleanup timer also remains disabled.
- scripts/production_database_roles.sql includes document_scan_attempts in the append-only privilege restrictions. Re-run that script as the database administrator after applying the migration in production.

### 21.4 Verification

- Added tests for upload/job atomicity and idempotency, clean/infected/unavailable results, integrity mismatch before and during streaming, lease exhaustion recovery, immutable attempt history and quarantine-only behaviour.
- Full backend suite: 366 passed in 284.36 seconds.
- python -m compileall -q app tests migrations scripts: passed.
- git diff --check: passed.
- alembic check: no new upgrade operations detected.
- systemd service/timer verification: passed.

### 21.5 Remaining gates

Still outstanding before production scanning/promotion:
- Install and configure ClamAV as a local Unix-socket service, then integration-test the loaded database timestamp and timezone behaviour on the deployment host.
- Configure an approved primary storage mount, physical encryption/key custody and independently encrypted backup; implement the production readiness attestor.
- Implement safe cleanup/reconciliation for temporary files left by a hard crash inside atomic writes.
- Decide infected-object evidence retention/legal-hold handling and promotion retry/alert/manual-retry ownership.
- Add a production promotion runner only after the above prerequisites are verified.
- Implement authenticated download only after successful promotion and current document/target/confidentiality authorization.

The promotion service is a tested development foundation, not permission to enable production binary upload/download. No ClamAV daemon, production storage configuration, promotion runner or download endpoint was installed or activated.


## 22. Next slice: verified primary-storage promotion design

The proposed D5 promotion architecture is documented separately in `Document_Promotion_Workflow_Design_20261203.md`. It recommends a distinct durable promotion queue, deterministic no-overwrite destination keys, independent read-back verification, final transactional state transition and crash-safe reconciliation.

This section records the design-only checkpoint before implementation. Section 23 supersedes its implementation status: the development queue/worker now exists, while production prerequisites remain closed.


## 23. D5 promotion worker implementation checkpoint — 3 December 2026

The development implementation now exists and is tested. See Document_Promotion_Workflow_Design_20261203.md, section 5.3, and app/services/document_promotion_jobs.py.

The worker uses a separate durable promotion queue, current scan-generation/policy checks, quarantine re-verification, deterministic no-overwrite primary storage keys, destination read-back checksum verification, and a final transaction that creates the verified primary copy and transitions the version/upload session to verified. Stale clean scans and stale policy evidence create a new scan generation; existing matching destinations are reconciled after a pre-commit failure.

**Production boundary remains closed.** There is no production readiness attestor, storage root, promotion CLI/systemd timer or authenticated download route. Temporary-object cleanup after a hard crash is not implemented and remains a production blocker. Real ClamAV daemon integration and physical primary/backup attestation are also outstanding.
