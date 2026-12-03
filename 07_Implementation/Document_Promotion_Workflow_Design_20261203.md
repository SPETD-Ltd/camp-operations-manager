# Document Promotion Workflow and Deployment Gates

**Date:** 3 December 2026
**Status:** Architecture proposal only. No promotion code, migration, production configuration or deployment action is authorised by this document.

## 1. Purpose and non-negotiable boundary

The D4 scanner queue is durable and tested. A clean scan job means that the scanner accepted one exact byte stream at one point in time. It does not mean the object has been copied into trusted storage, that the primary copy is intact, or that a user may download it.

The next lifecycle transition must be a separate, retry-safe promotion workflow. Promotion is the only operation allowed to transition a document version and its upload session from quarantined to verified.

Until this workflow is implemented and its operational gates are approved:
- quarantined documents remain unavailable to download and attachment;
- a clean scan job remains only a scanner result;
- the scan timer and upload-cleanup timer remain disabled;
- no storage root, primary location or ClamAV daemon is configured by this design.

## 2. Existing implementation contracts

Reuse the existing DocumentVersion, DocumentUploadSession, DocumentScanJob, DocumentScanAttempt, DocumentStorageLocation and DocumentStorageCopy models.

The attachment endpoint already requires a verified version and a verified primary copy in an active, available primary location. The private filesystem provider supplies atomic no-overwrite writes, streaming reads and checksum verification. The cleanup worker deliberately preserves registered quarantine objects.

Important limitation: DocumentStorageLocation encryption, health and last-health-check fields are database assertions. They do not by themselves prove that the expected encrypted mount is present or that an independent backup is healthy. Provisioning and runtime mount checks must supply that evidence.

## 3. Recommended architecture: separate durable promotion queue

Add a new DocumentPromotionJob table and worker. Do not change a clean scan job into a promotion job.

Scanning and promotion have different failure modes and operational prerequisites. Filesystem writes cannot participate in a PostgreSQL transaction. A process can crash after writing the primary object but before committing database state. A separate leased queue provides independent auditability, bounded retries and crash recovery.

A promotion job is uniquely bound to:
- company, document, version and upload session;
- exact quarantine SHA-256 and byte size;
- clean scan job and qualifying clean attempt;
- selected primary storage location.

Generate the destination key server-side and deterministically, for example:

    primary/<company-uuid>/<document-version-uuid>/<sha256>.blob

The key is not an access credential. Never accept it from a client or return it as a public URL.

The job should have queued, leased, promoted and failed states; bounded attempt count; retry time; lease token and expiry; last sanitised error code; timestamps; and a uniqueness rule preventing duplicate active jobs for the same version/digest/location. Claim with FOR UPDATE SKIP LOCKED, commit the lease before filesystem I/O, and reject stale lease tokens. Expired final leases must become visible failures.

Do not add the migration until the final state/column design and acceptance tests are reviewed.

## 4. Promotion preconditions

Every precondition is checked before copying and checked again in the final database transaction.

### 4.1 Document and upload identity

- All rows must match the same company, document, version and upload session.
- Document must remain active, not archived or withdrawn.
- Version and upload session must both remain quarantined.
- The quarantine key must be the registered server-generated key.
- Version checksum/size, upload session, scan job and scan attempt must agree exactly.
- Re-open and hash the quarantine object immediately before copying.
- Never trust client-supplied location, object key, checksum or scanner result.

### 4.2 Scanner result and signature freshness

- Require a completed clean attempt for the exact digest, size, upload session and company.
- Require the scan job to be terminal clean, with no later conflicting result.
- Revalidate scanner identity and engine version against server policy.
- Require signature database freshness under an explicitly approved policy. Unknown, unparsable or stale signature dates fail closed.
- If a clean result ages beyond policy before promotion, require a fresh scan.
- Record which scan attempt and scanner policy version authorised promotion.

The adapter retains ClamAV's raw signature-version string. Tests show a database number/date form, but a real installed build must be integration-tested before treating that date as a trustworthy freshness clock. The ClamD VERSION command reports program/database version; SELFCHECK can check whether databases are current when enabled in daemon configuration; FreshClam is the supported update utility. Official references are listed below.

Do not invent a freshness threshold in code. The threshold, timezone interpretation, allowed offline grace and rescan rule are operational security decisions. Loss of internet connectivity must never silently extend the freshness window.

### 4.3 Primary storage location

Require all of the following:
- exactly one active primary location for the company;
- provider code maps to an approved server-side provider;
- location is active and marked primary;
- health is available and the last successful health check is within a configured maximum age;
- encryption is positively attested as encrypted, not unknown;
- mount identity matches the provisioned filesystem/device, with mount-required enforcement;
- root ownership, permissions, filesystem and encryption/key custody match the deployment record;
- independent backup target and backup policy have been provisioned and verified against the approved recovery objective.

A database row marked encrypted is not sufficient evidence by itself. The deployment checklist must identify how the mount is encrypted and how the host verifies it at startup and during health checks.

## 5. Worker algorithm and crash recovery

1. Claim one promotion job under a short transaction with SKIP LOCKED; assign a random lease token and expiry; commit.
2. Load the exact company/document/version/session/scan/attempt/location identities. Reject any mismatch.
3. Run all preconditions. Temporarily unavailable prerequisites receive bounded retries. Identity, digest or policy violations fail closed and require operator review.
4. Re-open and hash the quarantine object. Do not rely only on the scan worker's earlier verification.
5. Generate the deterministic destination key server-side.
6. Write the object atomically using a bounded stream and expected maximum size.
   - If destination does not exist, write atomically.
   - If it already exists, never overwrite. Independently verify size and SHA-256. If it matches, treat it as a prior successful write. If it differs, stop, preserve evidence and raise a high-severity integrity alert.
7. Independently read back the completed primary object and verify full size and SHA-256. Do not rely only on the write method's returned digest.
8. Begin the final database transaction and lock the job, document, version, upload session, scan job/attempt and storage location in a consistent order.
9. Revalidate lease token, identity/digest, clean scan and signature freshness, document state, primary-location state and recent health check. If any precondition changed, do not mark verified.
10. Insert or reconcile exactly one DocumentStorageCopy with role primary, status verified, and both checksum/last-verified timestamps set from independent read-back verification.
11. Transition both DocumentVersion.upload_status and DocumentUploadSession.status to verified; complete the promotion job; write a minimal audit event. Commit all database changes together.
12. If the process crashes after writing but before database commit, retry finds the deterministic destination, verifies it again and safely completes. Keep the quarantine source intact.

### 5.1 Never do these things

- Never overwrite an existing destination object.
- Never mark a version verified before independent read-back verification.
- Never accept a clean scan for a different digest, size, session or tenant.
- Never hold a database transaction open while copying or hashing a large file.
- Never delete the quarantine source as part of promotion.
- Never automatically delete an unexpected destination object or infected quarantine object.
- Never expose a download URL or attach a version before the database promotion transaction commits.

### 5.2 Temporary-object crash cleanup

The current filesystem provider uses a random temporary name before atomically linking the final destination. It removes that temporary object on ordinary exceptions, but a hard process or machine crash can leave a temporary file behind.

Before production promotion, choose and test one of these approaches:
- use promotion-job-owned temporary keys with a durable owner/lease record, then safely reconcile or remove only expired job-owned temporary objects; or
- add a bounded stale-temporary sweeper that recognises only the provider's exact temporary-name pattern and removes objects only after an age threshold greater than the maximum worker runtime, lease and recovery grace.

Never sweep a temporary object that may belong to a live worker. Add tests for crash leftovers, active-worker protection, bounded deletion and idempotent retry. This cleanup mechanism is not implemented today.

## 6. Error classification and recovery

| Condition | Job handling | File handling |
|---|---|---|
| Primary mount unavailable or health stale | Bounded retry, then visible failure | Keep quarantine; do not write |
| Encryption unknown/unencrypted | Policy failure pending operator correction | Keep quarantine |
| ClamAV unavailable or signature stale | Do not promote; wait for fresh scan/policy | Keep quarantine |
| Quarantine missing or digest mismatch | Integrity failure and alert | Preserve remaining evidence |
| Destination write interrupted | Retry | Clean only the worker's own incomplete temp file |
| Destination exists and matches | Continue idempotently | Preserve matching destination |
| Destination exists but differs | High-severity integrity failure | Never overwrite or delete either object |
| Read-back checksum mismatch | Fail and alert | Preserve destination for investigation |
| Database transaction fails after verified copy | Retry and reconcile | Reverify deterministic destination |
| Lease expires during copy | Stale worker cannot commit | New worker reconciles deterministic destination |

A failed promotion must not make the upload session eligible for cleanup if the registered quarantine source is still needed for recovery or review.

## 7. Download and attachment boundary

Preserve and strengthen the current attachment guard. A future download endpoint must:
- authenticate and resolve company membership;
- re-evaluate current document read permission, target scope and confidentiality on every request;
- require active document and verified version;
- require active primary location and verified primary copy;
- use server-side storage access only; never expose physical paths or permanent public URLs;
- stream with strict size limits and safe response headers;
- avoid inline rendering for risky active formats unless a separately reviewed safe-preview pipeline exists;
- audit sensitive/restricted access without logging contents or unnecessary filenames;
- return no bytes if storage health, mount identity or copy verification is stale/unknown.

Do not add binary content to Android sync payloads. Android delivery remains a separate authenticated, device-bound, encrypted cache workflow with revocation and purge semantics.

## 8. Required acceptance tests

### Queue and concurrency
- duplicate enqueue is idempotent;
- concurrent workers cannot own the same live lease;
- expired lease recovery works, including exhaustion;
- stale lease token cannot complete a newer lease;
- worker crash at every boundary is safely recoverable.

### Identity and policy
- cross-company references are rejected;
- mismatched version/session/digest/size is rejected;
- archived/withdrawn document is not promoted;
- scan not clean, stale, unknown or from disallowed engine is rejected;
- scanner policy change between copy and final commit prevents promotion.

### Storage integrity
- mount absent, wrong mount, wrong root identity, unhealthy location, stale health, unknown encryption and unavailable backup fail closed;
- interrupted destination write can be retried;
- existing matching destination is reconciled;
- existing mismatched destination is never overwritten;
- independent read-back mismatch prevents verification;
- crash after verified copy but before DB commit safely retries;
- duplicate promotion cannot create a second primary copy.

### State and exposure
- version/session remain quarantined until final transaction;
- no attachment/download eligibility before promotion commit;
- no download when primary copy/location is revoked or unavailable;
- infected quarantine is preserved and never promoted;
- audit events contain no bytes, raw scanner output or unnecessary filename data.

## 9. Operational decisions required before enabling promotion

These decisions are intentionally not guessed:

1. Signature freshness: maximum age, how age is derived and timezone-handled, offline grace, and whether promotion triggers a rescan.
2. Primary storage: actual server/NAS mount path, filesystem, encryption method, key custody, expected mount identity, permissions and health-check interval.
3. Backup: independent target, encryption, schedule, retention, recovery point objective and restore-test frequency.
4. Infected evidence: authorised reviewers, retention period, legal-hold process and eventual secure deletion approval.
5. Promotion operations: retry ceiling, alert channel/owner, manual retry authority and incident response for digest mismatch.

Until all five are recorded in an approved deployment decision record, promotion remains design-only.

## 10. References

- ClamD protocol, including VERSION, SELFCHECK, INSTREAM and response framing: https://docs.clamav.net/manual/Usage/ClamdProtocol.html
- ClamAV signature database management and FreshClam: https://docs.clamav.net/manual/Usage/SignatureManagement.html
- ClamAV troubleshooting guidance for FreshClam update frequency: https://docs.clamav.net/faq/faq-troubleshoot.html

These references describe ClamAV behaviour; they do not establish this project's freshness threshold or operational policy.
