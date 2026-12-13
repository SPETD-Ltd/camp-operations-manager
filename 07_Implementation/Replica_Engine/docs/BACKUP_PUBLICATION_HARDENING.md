# Encrypted Backup Publication: Security and Crash-Consistency Design

Status: design contract for issue #40. This document does not claim that the current backup implementation satisfies these requirements.

## 1. Security objectives

The backup publisher must ensure that:
- The destination used for every artifact operation is the exact directory that was validated at operation start.
- No path replacement can redirect database, manifest, temporary-file, cleanup or fsync operations into another directory.
- The database and manifest form one identifiable publication pair; a manifest never describes different bytes.
- A crash at any point leaves a state that can be discovered and reconciled without destroying a potentially valid backup.
- The installation key remains memory-only and is never copied into temporary files, manifests, logs or recovery metadata.
- The online SQLCipher backup reads the same source database identity whose key and installation identity were authenticated.

## 2. Destination directory capability

Treat the destination directory as a capability, not as a pathname.

1. Require an existing destination directory. Do not create it implicitly because it may be an unmounted external-volume mount point.
2. Open it once using the strongest available no-follow and directory-only flags.
3. Retain the descriptor until all publication, cleanup and durability operations have completed.
4. Record device, inode, owner and permission identity from the descriptor. Verify the descriptor still refers to a directory and remains private.
5. Perform all child operations relative to this descriptor: exclusive temporary creation, metadata inspection, rename/publication, removal and directory fsync.
6. Do not resolve the destination pathname again to decide where to write. The descriptor is the authority.
7. If a platform cannot provide the required descriptor-relative operation, fail closed rather than silently reverting to pathname operations.

On POSIX, the implementation should use Python's dir_fd-capable APIs where available and verify the required names are present in os.supports_dir_fd on each supported runtime. A retained descriptor protects the opened directory even if its name is later renamed or replaced. It does not by itself guarantee that the directory remains mounted on the intended physical device; mount identity and operator-selected storage policy remain separate concerns.

## 3. Source database identity

The source database has a similar identity problem. A descriptor check followed by a SQLCipher connection opened from a pathname is not a fully descriptor-bound open.

Before implementation is accepted:
- Establish whether the pinned SQLCipher driver can open a database through a stable descriptor-backed path on both Linux and macOS without weakening SQLite locking, WAL handling or file permissions.
- If descriptor-backed opening is not portable or reliable, define a narrower supported guarantee and use a fail-closed source-directory and source-file identity protocol that detects replacement before any backup read.
- Keep the source descriptor open for the entire SQLCipher source-authentication and online-backup operation where practical.
- Verify that the live store connection and the authenticated source identity are the same device/inode and installation identity. Do not assume that a second connection to the same pathname is automatically the same database.
- Preserve SQLCipher's online backup API. Never replace it with a raw main-file copy.

Any limitation must be explicit in platform documentation and tests. Do not describe pathname checks as eliminating every possible race.

## 4. Artifact naming and publication state machine

Each backup uses one unpredictable identifier and three distinct artifact classes:

- Temporary encrypted database.
- Final encrypted database.
- Final manifest.

Names are created exclusively relative to the retained destination descriptor. No existing name may be overwritten.

Expected durable state transitions:

1. `START`: no artifacts exist for the identifier.
2. `TEMP_DB_CREATED`: temporary database name reserved exclusively.
3. `TEMP_DB_VERIFIED`: SQLCipher online backup completed; standalone journal mode, integrity, installation identity and metadata verified; file fsynced.
4. `DB_PUBLISHED`: temporary database atomically renamed to final database name; destination directory fsynced.
5. `MANIFEST_TEMP_CREATED`: manifest written exclusively to a temporary name and file-fsynced.
6. `PAIR_PUBLISHED`: manifest atomically renamed to final manifest name; destination directory fsynced.
7. `COMPLETE`: final database and manifest are both present and their filename, size and SHA-256 relationship verifies.

The final database must be durable before its manifest can be published. The manifest is the commit record for a complete backup pair, not proof that the database file can be trusted without re-verification.

## 5. Crash and orphan reconciliation

Process exception handlers are not crash recovery. SIGKILL, kernel failure and power loss can bypass them.

On startup or before a new backup, inventory only names matching the strict application-owned backup naming grammar. For each identifier:
- Temporary database only: classify as incomplete; do not treat as a backup.
- Temporary manifest only: classify as incomplete; do not treat as a backup.
- Final database without final manifest: classify as an orphan candidate. Preserve it for verification or quarantine; never silently delete it.
- Final manifest without final database: classify as incomplete and preserve diagnostic evidence.
- Both final files present: verify strict manifest schema, filename binding, size, SHA-256, SQLCipher encryption, integrity, installation identity and metadata before declaring the pair complete.
- Duplicate, malformed, symlinked, hard-linked or unexpected file types: fail closed and report a typed integrity/recovery condition.

Reconciliation must be idempotent. It must not overwrite names, infer missing metadata, or pair files based on directory ordering or timestamps alone. A valid orphan database may be recoverable by recomputing a manifest after full SQLCipher verification, but that should be a separate explicit reconciliation action with an auditable result, not an automatic assumption.

## 6. Failure-injection and adversarial test matrix

Tests must cover:
- Destination rename and replacement after the directory descriptor is opened.
- Symlink substitution at the destination and parent path components.
- Existing temporary and final names, including collision attempts.
- Source database pathname replacement after authentication and before backup reads.
- Failure at SQLCipher backup, journal-mode finalization, integrity verification and metadata comparison.
- Failure during temporary-file fsync, database rename, directory fsync, manifest write, manifest fsync and manifest rename.
- Subprocess termination after every durable transition, especially after database publication and before manifest publication.
- Repeated reconciliation after each crash state.
- Manifest/database mismatch, truncated files, unexpected links and malformed names.

Every test must assert both the reported outcome and the exact filesystem state. Tests must prove that a substituted destination never receives artifacts and that incomplete states are never reported as complete backups.

## 7. Platform support

Linux and macOS are the intended production desktop platforms. Test the actual pinned Python and SQLCipher builds on both. Windows is not a production backup target unless a separate equivalent handle-relative and locking design is approved.

Platform support is not established by mocked adapter tests alone. Native filesystem behavior and SQLCipher interaction must be exercised on each supported OS.

## 8. Explicitly out of scope

This design does not authorize or implement:
- Restore into an active installation.
- Recovery-key escrow, export or custody changes.
- Scheduled backup execution or retention/deletion policy.
- Claims that a different directory necessarily means physically separate hardware.
- Production replica activation.

Those remain separate engineering and management decisions.