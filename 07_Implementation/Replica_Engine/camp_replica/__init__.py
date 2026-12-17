"""Local, durable replica primitives for Camp Operations Manager."""
from .schema_registry import SUPPORTED_ENTITY_SCHEMAS, default_supported_schemas
from .sync_client import GMReplicaSyncClient, ReplicaSyncError
from .transport import GMReplicaHTTPTransport, SyncHTTPError, SyncTransportError, generate_device_credential
from .key_store import OSKeyStore, OSKeyStoreError, load_system_backend
from .device import open_device_replica
from .device_credentials import DeviceCredentialError, DeviceCredentialStore
from .backup import ReplicaBackupError, create_encrypted_backup
from .restore import restore_encrypted_backup_to_staging
from .store import (
    EncryptionUnavailable,
    ReplicaError,
    ReplicaIntegrityError,
    ReplicaStore,
    UnsupportedSchemaError,
    canonical_json,
    manifest_sha256,
)

__all__ = [
    "EncryptionUnavailable",
    "DeviceCredentialError",
    "DeviceCredentialStore",
    "OSKeyStore",
    "OSKeyStoreError",
    "ReplicaError",
    "ReplicaBackupError",
    "create_encrypted_backup",
    "restore_encrypted_backup_to_staging",
    "ReplicaIntegrityError",
    "ReplicaStore",
    "UnsupportedSchemaError",
    "canonical_json",
    "load_system_backend",
    "open_device_replica",
    "SUPPORTED_ENTITY_SCHEMAS",
    "default_supported_schemas",
    "manifest_sha256",
    "GMReplicaHTTPTransport",
    "generate_device_credential",
    "GMReplicaSyncClient",
    "ReplicaSyncError",
    "SyncHTTPError",
    "SyncTransportError",
]
