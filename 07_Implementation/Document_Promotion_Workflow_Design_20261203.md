# Document Promotion Workflow and Deployment Gates

**Date:** 3 December 2026
**Status:** Architecture and policy decisions recorded. D5 implementation may proceed in isolated development/test environments. Production configuration, worker activation and download exposure remain prohibited until the deployment gates in this document are satisfied.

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
- **Maximum signature database age: 48 hours**, measured from the verified build timestamp of the signature databases actually loaded by the scanner.
- **Maximum clean-result age at promotion: 24 hours**, measured from the completed scan timestamp. A clean result older than this must be rescanned before promotion.
- No offline grace and no administrative bypass. If internet access is unavailable but the local signature database remains within the 48-hour limit, scanning may continue. Once it exceeds the limit, new scans cannot approve files.
- Missing, unparsable, inconsistent or untrustworthy signature timestamps fail closed. A scanner process being reachable or reporting a version number is not proof of database freshness.
- Record the exact signature database build timestamp(s), engine version, raw signature version, scan completion time, and scanner-policy version used to authorise promotion.

The development adapter now obtains freshness evidence directly from the connected clamd VERSION response. Current ClamAV source constructs this response from CL_ENGINE_DB_VERSION and CL_ENGINE_DB_TIME, formatting the loaded engine's database timestamp with ctime(). The adapter parses that database version/build timestamp, converts the daemon host's local time to UTC (the worker must run on the same host and inherit the same timezone), rejects missing/unrecognised/future timestamps, and refuses to scan when the loaded database is older than 48 hours. The scan attempt stores the exact loaded-database build timestamp. VERSION and INSTREAM use separate connections because ordinary non-session commands are handled one command per connection; the adapter checks VERSION both before and after the scan and rejects the result if the engine/database identity changed. The ClamAV daemon and worker must share the same host timezone, and the host clock must have a documented synchronisation/holdover source; unknown clock health is a deployment blocker because age checks depend on the host clock. This is stronger than inspecting files on disk because it describes the database loaded by the running engine. Unit tests cover valid parsing, stale data, unknown/future timestamps, timestamp persistence and database reload during a scan. This has not yet been integration-tested against the installed ClamAV build. Before production, verify the exact response format and timezone handling on the deployed version, and reject any mismatch. Do not treat host file modification time, a successful socket connection, or a version number without its build timestamp as freshness proof. The ClamD VERSION command reports program/database version; SELFCHECK can check whether databases are current when enabled in daemon configuration; FreshClam is the supported update utility. Official references are listed below.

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

The filesystem provider uses a random temporary name before atomically linking the final destination. It removes that temporary object on ordinary exceptions, but a hard process or machine crash can leave a temporary file behind.

**Implemented development approach:** the writer holds an exclusive advisory `flock` on its temporary file descriptor for the entire write/finalisation lifetime. The bounded sweeper recognises only the exact `.upload-<32 lowercase hex characters>.tmp` name, requires a regular non-symlink file older than 24 hours, opens it with `O_NOFOLLOW`, and must acquire the same exclusive lock non-blockingly before unlinking it. It then rechecks device/inode identity and age before deletion. An active writer is therefore protected by its lock regardless of how long the write takes; the age threshold is an additional recovery grace, not the active-worker safety mechanism. Traversal is descriptor-relative, refuses symlinked directories, is bounded by entry count/depth, fsyncs the containing directory after deletion and is idempotent.

The existing daily upload-cleanup script invokes this sweeper with a 24-hour age threshold, 10,000-entry scan bound and depth 16. Its existing systemd timer remains disabled until production storage is deliberately configured. The filesystem used in production must support the advisory-lock semantics required by `flock`; this must be verified on the selected NAS protocol/filesystem before enabling the timer. If lock semantics cannot be guaranteed, production cleanup must remain disabled until a storage-specific ownership/lease mechanism is implemented.

Tests cover simulated hard-crash leftovers, active-lock protection, exact-name and regular-file filtering, symlink preservation, bounded deletion and idempotency. This is a development implementation, not permission to enable production cleanup.


### 5.3 Implemented development queue and worker

The development implementation now includes:

- Durable, tenant-scoped DocumentPromotionJob records with bounded attempts, lease tokens, expiry, deterministic destination keys and audit events.
- Discovery of only the latest clean scan generation for an exact document version/digest and active primary location.
- Separate scan generations for rescans. Prior immutable scan attempts remain intact; a stale 24-hour clean result, 48-hour signature timestamp or legacy scanner-policy version creates a new scan generation instead of weakening the policy.
- Each immutable scan attempt records the scanner-policy version used when it was created. Promotion requires an exact match with the current policy version.
- A worker that claims with SKIP LOCKED, verifies quarantine again, writes without overwrite, independently verifies the destination, then performs the final locked database transition.
- Reconciliation of an already-existing matching destination after a failure between filesystem write and database commit.
- A required PromotionReadinessAttestor interface. There is deliberately no production default: the caller must provide a trusted attestor that verifies the actual primary mount/encryption and independent backup readiness. A database status field alone is insufficient.
- Development tests for successful promotion, duplicate enqueue, exclusive leases/expired-lease recovery/stale-lease rejection, stale signature evidence, stale clean-scan age, legacy policy rescan, rescan generation/idempotency, mismatched destination preservation, backup-not-ready retry, and recovery after destination write but before database commit.
- Development retry default: 10 attempts with exponential delay from 60 seconds up to 6 hours. This is a provisional implementation default; production retry/alert ownership remains an operational decision.

The promotion implementation remains a service layer only. No promotion CLI, systemd service/timer, production storage root, backup attestor or download endpoint has been enabled. Temporary-object cleanup is now implemented in the private filesystem provider and called by the existing disabled upload-cleanup maintenance job. Production use remains gated on verifying `flock` behaviour on the actual NAS filesystem/protocol, as well as the other deployment prerequisites.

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

1. ~~Signature freshness threshold and offline grace.~~ Decided: database build timestamp no older than 48 hours; clean scan no older than 24 hours at promotion; no offline grace or bypass; unknown freshness fails closed. The real installed-ClamAV integration test remains a deployment requirement.
2. Primary storage: actual server/NAS mount path, filesystem, encryption method, key custody, expected mount identity, permissions and health-check interval.
3. Backup: independent target, encryption, schedule, retention, recovery point objective and restore-test frequency.
4. Infected evidence: authorised reviewers, retention period, legal-hold process and eventual secure deletion approval.
5. Promotion operations: retry ceiling, alert channel/owner, manual retry authority and incident response for digest mismatch.

The signature freshness policy is approved. The remaining four operational decisions are still open. D5 implementation may proceed against test/fake storage, but production promotion remains disabled until all deployment prerequisites and operational decisions are verified.

## 10. References

- ClamD protocol, including VERSION, SELFCHECK, INSTREAM and response framing: https://docs.clamav.net/manual/Usage/ClamdProtocol.html
- ClamAV signature database management and FreshClam: https://docs.clamav.net/manual/Usage/SignatureManagement.html
- ClamAV CVD/CLD signature database formats: https://docs.clamav.net/manual/Signatures.html
- ClamAV source showing VERSION derives the loaded engine's database version/time from CL_ENGINE_DB_VERSION and CL_ENGINE_DB_TIME: https://github.com/Cisco-Talos/clamav/blob/main/clamd/session.c#L484-L499
- ClamAV troubleshooting guidance for FreshClam update frequency: https://docs.clamav.net/faq/faq-troubleshoot.html

These references describe ClamAV behaviour; they do not establish this project's freshness threshold or operational policy.
