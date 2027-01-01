# GM Replica Key Management and Recovery Design

**Status: Design baseline with draft implementation foundations. Production replicas remain disabled.**

Draft PRs #11–#15 contain credential-store adapters, bootstrap/per-installation locks, a non-secret installation record, encrypted-database installation identity binding and a dependency-injected first-run state machine. Draft PR #16 adds an initial verified SQLCipher backup primitive. These PRs remain unmerged and do not enable production replicas. The first-run state machine and backup primitive still need to be composed with the concrete platform adapters in the desktop application. Recovery-key custody, restore, backup scheduling/retention and key rotation remain design/release gates.

## 1. Purpose and non-negotiable boundary

The GM local replica is an encrypted SQLCipher database. Its 32-byte database key must be generated and managed by the client application through the operating system's credential service.

This design covers key creation, retrieval, failure handling, device identity, backup, restore and eventual rotation. It does not authorize enabling production replicas, accepting inbound business writes, or distributing replica data to Android.

Security invariants:

- SQLCipher is the only production database open path. No plaintext SQLite fallback.
- The database key is 32 cryptographically random bytes, generated with the operating system's cryptographically secure random source (Python `secrets.token_bytes(32)` is acceptable).
- The database key is never derived from a user password, PIN, employee number, device name, company name or other predictable input.
- The database key is never stored beside the database, in application configuration, source control, logs, crash reports, environment variables, command-line arguments or ordinary backup folders.
- Credential-store unavailability, locked vaults, missing keys, malformed keys and permission errors fail closed. The application must not silently generate a replacement key for an existing database.
- A new key is created only for a demonstrably new replica installation. Existing encrypted data without its original key is an incident/recovery case, not a first-run case.
- Device authentication credentials and the database encryption key are separate secrets with separate lifecycles.
- No key or recovery secret is transmitted to the backend.

## 2. Key scope and identifiers

Use one independent random database key per local replica installation. Do not share a database key between Nick's and Kyle's devices.

Each installation has a random, non-secret installation UUID. The backend-issued device UUID is recorded separately once device registration exists. Neither UUID is a cryptographic secret.

Credential-store lookup attributes should identify the application, installation UUID, purpose (`gm-replica-database`) and key version. Avoid putting employee names, company names or other personal/business details in credential labels.

A key record contains only the raw 32-byte key as its secret value. Non-secret metadata may include key version, creation time and format version. Do not persist a second copy of the raw key in a metadata file.

## 3. Platform credential-store adapters

Expose a narrow application interface, independent of SQLCipher:

- `get_key(installation_id, key_version) -> bytes | None`
- `create_key_if_absent(installation_id, key_version) -> bytes`
- `replace_key(installation_id, old_version, new_version, new_key)`
- `delete_key(installation_id, key_version)`

The application layer validates every returned value is exactly 32 bytes. Adapter errors must be typed and must never include secret material in exception text.

### Linux

Target the Freedesktop Secret Service D-Bus API, using a maintained Secret Service client library. This is the preferred integration point for GNOME Keyring and any KDE Wallet configuration that exposes a compatible Secret Service implementation.

Before supporting a Linux desktop environment, verify that:
- a Secret Service provider is actually present on the user's session bus;
- the provider stores secrets persistently, not merely in a session collection;
- the collection is unlocked when required and reports locked/unavailable states distinctly;
- lookup attributes are exact and unique for this application's installation/key version;
- create-if-absent behavior is protected against two application processes racing during first-run initialization.

Do not silently fall back to plaintext files, shell commands that expose secrets in process arguments, desktop settings files, or a password prompt that derives the key.

If the Secret Service API is unavailable, show a clear setup/recovery error and keep the replica closed. KDE Wallet's native API may be evaluated as a separate adapter only after its security and persistence behavior is tested.

### macOS

Use the native macOS Keychain through the Security framework. Store the secret as a generic password item with application-controlled service and account attributes.

The current adapter prototype targets the user's default login Keychain and leaves the synchronizable attribute unset. It deliberately avoids the newer data-protection Keychain until the final signed application identity and required access-group entitlements are established. A migration to the data-protection Keychain must be separately reviewed and tested against the signed application build.

Require an explicit duplicate-item outcome for create-if-absent. Respect Keychain access controls and user approval. Do not use shell invocations that pass the key in command-line arguments. Do not use iCloud Keychain synchronization for the database key unless a separate threat assessment explicitly approves it.

### Unsupported platforms

Windows is not a production target for the first GM desktop release. The SQLCipher wheel can be tested on Windows, but that does not imply a supported Windows credential-store adapter or a supported production replica.

## 4. First-run and normal-open state machine

The installation record is non-secret and separate from the encrypted database. It contains the canonical installation UUID, key version, format version, lifecycle state (`initializing` or `ready`) and timestamps. It must never contain the database key.

### Bootstrap serialization

A brand-new installation has no UUID yet, so two processes cannot safely take a UUID-scoped lock. Use a fixed directory-wide bootstrap lock first:

1. Acquire the bootstrap lock in the private application-data directory.
2. Read or create the non-secret installation record.
3. If a record exists, validate its format, UUID, key version and state.
4. Acquire the UUID-scoped installation lock.
5. A read-only normal open may release the bootstrap lock after the installation lock is held. The initial bootstrapper implementation conservatively retains both locks until the encrypted connection is established. For first-run, key rotation, restore or any operation that changes the installation record, retain both locks until the record update and database operation are complete.

Always acquire locks in this order: bootstrap first, installation second. Never release the bootstrap lock and later reacquire it while holding the installation lock; that reverses the lock order and can deadlock.

### New installation

1. Under the bootstrap lock, confirm that neither an installation record nor a database file exists.
2. Create and durably persist an installation record in `initializing` state. This must happen **before** generating the key, so a crash cannot leave an undiscoverable credential item.
3. Acquire the UUID-scoped installation lock.
4. Confirm the database file is still absent.
5. Query the exact credential-store item for the record's installation UUID and key version.
6. If the item is absent, generate 32 random bytes and persist them with create-if-absent semantics. If the item already exists, reuse it only because the record is still `initializing` and the database is confirmed absent.
7. Read the stored key back and compare it in constant time with the generated value when a new key was created.
8. Open/create the database using SQLCipher and the retrieved key, passing the installation UUID and key version.
9. Verify SQLCipher is active, the database opens with the key, and its encrypted `replica_installation` metadata matches the installation record.
10. Mark the installation record `ready` only after the database identity has been verified.
11. Release the installation lock and bootstrap lock.

If the process stops after the `initializing` record is written but before the database is created, the next attempt may safely reuse an existing credential item or create one if the exact item is confirmed absent. A second crash window exists after the database file is exclusively created but before its installation identity row is committed. To resume that case without adopting an arbitrary empty database, the opener writes a private `replica.db.initializing` sidecar before creating the database file. The marker is written to a unique temporary file, fsynced, and atomically published before the database file is created. A crash during marker writing may leave an ignored temporary file but cannot leave a partially written authority marker. The final marker contains only the format version, installation UUID and key version. Its HMAC-SHA256 uses a dedicated 32-byte authentication subkey derived from the already-retrieved SQLCipher key with HKDF-SHA256 (RFC 5869), using fixed protocol-specific salt and info values; the raw SQLCipher key is never used directly as the marker HMAC key. The marker never contains either key. An existing empty database is eligible for resumption only when this marker is a private regular file and authenticates for the exact installation and key version. The marker is removed and the parent directory synchronized only after the database identity/schema initialization succeeds. A pre-existing empty database without this authenticated marker remains a recovery condition. If the database file exists and the credential key is missing, recovery is required; no replacement key may be generated. The same rule applies when an `initializing` record and authenticated-marker sidecar remain but the database file is still absent: marker publication proves the original credential was already persisted and read back, so a missing key must not be silently replaced.

### Normal open

1. Acquire the bootstrap lock and read/validate the installation record.
2. Require the record state to be `ready`; an `initializing` record must resume the controlled bootstrap/recovery path.
3. Acquire the matching UUID-scoped installation lock, then release the bootstrap lock.
4. Confirm that the database file exists.
5. Retrieve the exact key version from the OS credential store. Distinguish a confirmed missing item from a locked or unavailable credential service.
6. Validate the key type and 32-byte length.
7. Open using SQLCipher only, passing the installation UUID and key version.
8. Force an authenticated read before any schema changes or writes.
9. Confirm that the encrypted database's installation UUID and key version match the non-secret installation record.
10. Keep the installation lock until the connection lifecycle is safely established, then release it according to the application's connection-ownership rules.

### Required fail-closed decision table

| Installation record | Database file | Matching credential | Required action |
|---|---|---|---|
| Absent | Absent | Not discoverable | New installation may begin under bootstrap lock. |
| Absent | Present | Any | Stop. Treat as unidentified database/recovery, not first run. |
| `initializing` | Absent | Present | Resume first run with the existing key. |
| `initializing` | Absent | Confirmed absent | A new key may be created because no database exists yet. |
| `initializing` | Present | Present | Resume only if SQLCipher opens and either the identity is already valid or an authenticated first-run marker authorizes the narrow empty-file state. |
| `initializing` | Present | Missing | Stop and enter recovery. Never generate a replacement key. |
| `ready` | Present | Present | Normal open after key and database identity verification. |
| `ready` | Present | Missing | Stop and enter recovery. |
| `ready` | Absent | Any | Stop and restore/recover. Do not silently create a new empty database. |
| Any | Any | Locked/unavailable service | Stop and report the specific unlock/setup requirement. Do not interpret service failure as a missing key. |

A database with an installation UUID or key version that differs from the installation record is an integrity/recovery condition. An existing encrypted database without the required identity table is not silently adopted; migration must be an explicit, audited operation with a verified backup and key. The only zero-table/identity-less first-run state that may be resumed automatically is an empty database file accompanied by the authenticated `replica.db.initializing` marker described above. An empty database without that marker is rejected. A database containing an empty `replica_installation` table and no other application tables may also resume under the existing identity-table-only rule. If any other table exists before a valid installation identity row is present, stop and require explicit recovery or migration, even when those other tables are empty.

Wrong-key, corrupt-database, missing-key and unavailable-vault errors must be distinguishable to the UI without exposing sensitive internals.

## 5. Locking, concurrency and process lifecycle

Only one application process may perform first-run initialization, normal-open hand-off, key rotation, restore or destructive recovery for a given replica at a time.

Use two OS-level exclusive locks in the private application-data directory:
- a fixed bootstrap lock to serialize creation/read of the installation UUID record before an installation ID is available;
- a UUID-scoped lock to serialize operations for one established replica installation.

The lock files contain no key material, are opened without following symlinks where supported, and are restricted to the current user's private application-data directory. They must not be unlinked merely because they appear old. Kernel lock semantics release them after process exit/crash.

Acquire locks in a single order: bootstrap, then installation. For read-only normal opens, the bootstrap lock may be released after the installation lock is acquired; the initial bootstrapper conservatively retains both until the connection is established. For first-run, key rotation, restore or other operations that update the installation record, retain both locks until the record update is complete. Never reacquire the bootstrap lock while already holding the installation lock. Keep the installation lock until the database connection or lifecycle operation has been safely established. Normal database concurrency remains governed by SQLCipher/SQLite WAL and application-level connection ownership.

The encrypted database itself must also bind the installation UUID and key version in a local-only metadata table. This prevents a credential item or installation record from being accidentally paired with a database belonging to a different local installation.

## 6. Backup format and handling

A database backup is useful only if the corresponding key can also be recovered. The database file and key must not be placed together in an ordinary folder or copied to the same backup destination as an unprotected pair.

The backup design has two separately protected artifacts:

1. **Encrypted database backup:** a consistent SQLCipher backup produced through the database backup API or a verified checkpoint/close procedure. Never copy only the main database while WAL data is outstanding. Verify the backup by opening it with the expected key and checking its metadata and integrity.
2. **Recovery package:** a separately encrypted, access-controlled recovery record containing the database key and minimum metadata needed to identify the installation and key version. The recovery package must use a strong, independently managed recovery credential or an approved organization-controlled escrow mechanism. It must not be encrypted using the database key itself.

Recovery material must not be stored on the same physical device or in the same ordinary backup location as the database. Access should be restricted to the two authorized GMs under an agreed recovery procedure. The exact recovery credential custody, offline copy location, and loss procedure must be agreed before implementation.

Every backup should carry a non-secret manifest with format version, installation UUID, key version, creation time, database size and SHA-256 digest of the encrypted backup. The manifest must not contain the key or recovery credential.

### Initial implementation boundary

A first encrypted-backup primitive is being developed on the first-run orchestration branch. It uses SQLCipher's online backup API while the matching installation lock is held, authenticates the supplied key against the source database, reopens and verifies the persisted backup, and publishes a non-secret manifest with the encrypted-file digest and replica cursors. POSIX destination files/directories are private. The primitive refuses to write inside the live application-data directory.

This is only the encrypted database artifact and its manifest. It does not prove that the destination is physically separate hardware, create the separately protected recovery package, establish key custody, implement restore, or enable scheduled/production backups. The application/operator must select an independently protected destination. The recovery package and restore remain blocked until the two authorized GMs approve the recovery credential, custody, offline-copy location and loss procedure.

## 7. Restore and recovery

Restore must run as an explicit, audited administrative operation while the replica is closed.

1. Verify the backup manifest and encrypted backup digest.
2. Obtain the matching key from the OS credential store or decrypt the separately protected recovery package.
3. Validate the key length and key version.
4. Restore into a new temporary file, never directly over the only existing database.
5. Open the temporary database using SQLCipher and the recovered key.
6. Verify SQLCipher version, database integrity, expected installation/company/device metadata and applied/acknowledged cursors.
7. Reconcile the restored replica with the backend before it is allowed to resume normal synchronization.
8. Atomically replace the active database only after every check passes; retain the prior file until the replacement is verified and a rollback path is confirmed.
9. Record an audit event without recording any secret.

If the key is lost and no valid recovery package exists, the encrypted database is unrecoverable by design. The safe path is a newly provisioned replica and a fresh authorized snapshot, not an attempt to bypass encryption.

## 8. Key rotation

Key rotation is a controlled maintenance operation, not a routine background action.

- Generate a new independent 32-byte key.
- Keep the old key available until the re-encrypted database has been verified and a fresh encrypted backup has been validated.
- Use SQLCipher's supported rekey operation with tested transaction, WAL checkpoint and crash-recovery behavior.
- Write the new key under a new versioned credential-store item. Do not overwrite the old item before the database has been successfully rekeyed and reopened with the new key.
- Verify the new key opens the database and the old key no longer does.
- Update the separately protected recovery package and create a new verified backup.
- Retire the old credential-store item only after all verification and recovery checks pass.
- On any interruption, detect which key version opens the database and follow a deterministic recovery path. Never guess or generate another key.

The exact SQLCipher rekey sequence and atomicity guarantees must be proven with process-kill tests on each supported OS before this feature is released.

## 9. Logging, diagnostics and memory handling

- Never log raw keys, encoded keys, recovery credentials, SQLCipher key pragmas, or complete credential-store records.
- Redact database paths where they reveal personal usernames or sensitive directory structures in exported diagnostics.
- Avoid unnecessary key copies. Python cannot guarantee reliable zeroization of immutable byte strings; keep key lifetime short and avoid retaining references after opening the database.
- Error messages should tell the user what action is needed (unlock the desktop key store, restore a recovery package, or contact an authorized GM) without exposing key material.
- Audit events record actor, device, operation, key version and outcome only.

## 10. Required tests and release gates

### Adapter contract tests

- Missing item, existing item, duplicate creation, locked vault, unavailable service, permission denial and malformed secret.
- Two concurrent first-run attempts produce one stable key and one database.
- No adapter writes secrets to files, logs, command arguments or environment variables.
- Linux tests cover a real Secret Service provider, including the actual supported KDE configuration.
- macOS tests cover Keychain access controls, duplicate items, locked/login-session behavior and restart persistence.

### Database lifecycle tests

- New install, normal reopen, wrong key, missing key, corrupt database and SQLCipher unavailable.
- Process termination at every first-run, backup, restore and rotation boundary.
- WAL checkpoint and backup consistency with outstanding writes.
- Disk full, permission loss, interrupted writes and power-loss simulation.
- Restore to a replacement machine and a fresh OS user session.
- Rotation interrupted before, during and after rekey; verify the old or new key opens exactly when expected.
- Confirm no plaintext database or WAL is created in any failure path.

### Release gates

Production GM replica use remains blocked until all of the following are complete:
- PR #8 inventory ordering correction is integrated into the mainline, and PR #9 SQLCipher plus PR #14 encrypted installation-identity binding are reviewed and integrated with combined backend/replica checks green.
- PRs #11–#13 credential-store adapters, locks and installation-record storage, plus PR #15 first-run orchestration, are reviewed and composed into the production desktop entry point.
- Linux and macOS credential-store adapters are implemented and tested on real supported environments.
- The recovery custody procedure is agreed by the authorized GMs.
- Encrypted backup, restore and key rotation are implemented and crash-tested.
- Typed relational projections, aggregate-reference validation and authenticated transport are complete.
- End-to-end offline operation, restart and recovery tests pass.
- A documented operational runbook exists for lost devices, compromised devices, employee departure, GM departure and company handover.

## 11. Implementation sequence

1. Agree and freeze this threat model and recovery custody policy.
2. Review/integrate the SQLCipher runtime, encrypted database installation-identity binding, credential-store adapters, bootstrap lock, per-installation lock, non-secret installation record and first-run orchestration.
3. Compose the concrete Linux/macOS adapters into the desktop entry point and test Linux Secret Service on the actual EndeavourOS/KDE desktop plus macOS Keychain on supported signed application builds.
4. Implement verified encrypted backup and restore with the separately protected recovery package.
5. Implement key rotation and process-kill/crash-recovery tests.
6. Complete relational projections, aggregate validation and authenticated transport.
7. Run the full release-gate suite before enabling any production replica.
