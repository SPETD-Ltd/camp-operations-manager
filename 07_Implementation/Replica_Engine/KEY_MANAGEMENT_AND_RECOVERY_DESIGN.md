# GM Replica Key Management and Recovery Design

**Status: Design proposal only. Not implemented. Production replicas remain disabled.**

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

Use the native macOS Keychain through the Security framework. Store the secret as a generic password item with application-controlled service and account attributes. Use the Keychain item APIs directly or a narrowly scoped, audited binding.

Require an explicit duplicate-item outcome for create-if-absent. Respect Keychain access controls and user approval. Do not use shell invocations that pass the key in command-line arguments. Do not use iCloud Keychain synchronization for the database key unless a separate threat assessment explicitly approves it.

### Unsupported platforms

Windows is not a production target for the first GM desktop release. The SQLCipher wheel can be tested on Windows, but that does not imply a supported Windows credential-store adapter or a supported production replica.

## 4. First-run and normal-open state machine

### New installation

1. Acquire an exclusive per-installation initialization lock so two application processes cannot initialize the same replica concurrently.
2. Confirm that neither the replica database nor a prior installation record exists. If either exists without a matching key, stop and enter recovery handling.
3. Generate 32 random bytes in memory.
4. Persist the key in the OS credential store using create-if-absent semantics.
5. Read the stored key back and compare it in constant time with the generated value.
6. Open/create the database using SQLCipher and the retrieved key.
7. Verify SQLCipher is active and the database can be read using the key.
8. Release the initialization lock. Do not write the key to disk at any point.

If the process stops after step 4 but before database creation, the unused credential item can safely be reused on the next first-run attempt. If a database file appears but no matching key exists, do not generate another key.

### Normal open

1. Acquire the replica's process lock.
2. Retrieve the exact key version from the OS credential store.
3. Validate its type and 32-byte length.
4. Open using SQLCipher only.
5. Force an authenticated read before any schema changes or writes.
6. Confirm the expected replica metadata and installation identity.
7. Release the process lock only after the connection lifecycle is safely established.

Wrong-key, corrupt-database, missing-key and unavailable-vault errors must be distinguishable to the UI without exposing sensitive internals.

## 5. Locking, concurrency and process lifecycle

Only one application process may perform first-run initialization, key rotation, restore or destructive recovery for a given replica at a time. Use an OS-appropriate exclusive file lock on a non-secret lock file in the private application-data directory. The lock file contains no key material.

Normal database concurrency remains governed by SQLite/SQLCipher WAL and application-level connection ownership. The application must close all database connections cleanly on shutdown. A stale lock must be recoverable through OS lock semantics, not by deleting a lock file based only on its age.

## 6. Backup format and handling

A database backup is useful only if the corresponding key can also be recovered. The database file and key must not be placed together in an ordinary folder or copied to the same backup destination as an unprotected pair.

The backup design has two separately protected artifacts:

1. **Encrypted database backup:** a consistent SQLCipher backup produced through the database backup API or a verified checkpoint/close procedure. Never copy only the main database while WAL data is outstanding. Verify the backup by opening it with the expected key and checking its metadata and integrity.
2. **Recovery package:** a separately encrypted, access-controlled recovery record containing the database key and minimum metadata needed to identify the installation and key version. The recovery package must use a strong, independently managed recovery credential or an approved organization-controlled escrow mechanism. It must not be encrypted using the database key itself.

Recovery material must not be stored on the same physical device or in the same ordinary backup location as the database. Access should be restricted to the two authorized GMs under an agreed recovery procedure. The exact recovery credential custody, offline copy location, and loss procedure must be agreed before implementation.

Every backup should carry a non-secret manifest with format version, installation UUID, key version, creation time, database size and SHA-256 digest of the encrypted backup. The manifest must not contain the key or recovery credential.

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
- PR #9 SQLCipher integration is merged and its combined backend/replica checks are green.
- Linux and macOS credential-store adapters are implemented and tested on real supported environments.
- The recovery custody procedure is agreed by the authorized GMs.
- Encrypted backup, restore and key rotation are implemented and crash-tested.
- Typed relational projections, aggregate-reference validation and authenticated transport are complete.
- End-to-end offline operation, restart and recovery tests pass.
- A documented operational runbook exists for lost devices, compromised devices, employee departure, GM departure and company handover.

## 11. Implementation sequence

1. Agree and freeze this threat model and recovery custody policy.
2. Implement the credential-store interface and Linux Secret Service adapter first; test on the actual KDE/EndeavourOS desktop.
3. Implement the macOS Keychain adapter and shared adapter contract tests.
4. Add first-run/normal-open orchestration and process locking.
5. Implement verified encrypted backup and restore.
6. Implement key rotation and crash-recovery tests.
7. Complete relational projections, aggregate validation and authenticated transport.
8. Run the full release-gate suite before enabling any production replica.
