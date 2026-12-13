# Installation identity record

This document describes the non-secret installation identity record and its boundary with first-run orchestration.

## Bootstrap and installation identity

`InstallationRecordStore` manages a small non-secret JSON record in the absolute, private application-data directory. It stores only:

- a random installation UUID;
- the current database key version;
- a format version;
- an `initializing` or `ready` state;
- creation/update timestamps.

It never stores the database key, recovery material, company name, employee name or device secret. The record is limited to a small fixed size, rejects duplicate/unknown JSON fields, invalid UUIDs, invalid versions, unsafe file types and symlinks, and is restricted to mode `0600`. Updates use a temporary file, file `fsync`, atomic replacement and directory `fsync`.

All record operations require the matching `ReplicaBootstrapLock`. The bootstrap lock serializes the first creation of an installation UUID, before a UUID-scoped lock can exist. The record starts in `initializing`; the application may mark it `ready` only after it has safely created/opened the SQLCipher database and verified the installation identity.

Example:

```python
from camp_replica import (
    InstallationRecordStore,
    ReplicaBootstrapLock,
    ReplicaInitializationLock,
)

records = InstallationRecordStore(app_data_directory)
with ReplicaBootstrapLock(app_data_directory, timeout=30.0) as bootstrap:
    record = records.create_initializing_if_absent(bootstrap)
    with ReplicaInitializationLock(
        app_data_directory,
        record.installation_id,
        timeout=30.0,
    ):
        # Orchestration must inspect DB/key state before doing anything.
        ...
```

The record store is deliberately not the first-run state machine. The caller must check whether a database already exists and whether the matching credential exists before deciding whether key creation is safe. A record or database without its matching key is a recovery condition, not permission to generate a replacement key. A record in `initializing` state may represent an interrupted first run and can be resumed only after the orchestrator has proved that no existing encrypted data would be orphaned.

## Integration boundary

The record is metadata, not a credential store and not a first-run state machine. It must always be used under the bootstrap lock. The orchestrator must establish whether an encrypted database and its matching credential already exist before creating or replacing any key. Missing or inconsistent key material is a recovery condition, never permission to generate a replacement key.

The implementation and contract tests live in `camp_replica/installation_record.py` and `tests/test_installation_record.py`.
