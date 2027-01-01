import sys
import types
import uuid

import pytest

from camp_replica.credential_store import (
    CredentialStoreIntegrityError,
    CredentialStoreLocked,
    CredentialStoreUnavailable,
    LinuxSecretServiceKeyStore,
)


class FakeConnection:
    def __init__(self):
        self.closed = False

    def close(self):
        self.closed = True


class FakeItem:
    def __init__(self, secret):
        self.secret = secret

    def get_secret(self):
        return self.secret


class FakeCollection:
    def __init__(self):
        self.items = []
        self.locked = False
        self.created = []

    def is_locked(self):
        return self.locked

    def search_items(self, attributes):
        return [
            item for item, saved_attributes in self.items
            if saved_attributes == attributes
        ]

    def create_item(self, *, label, attributes, secret, replace, content_type):
        self.created.append({
            "label": label,
            "attributes": attributes,
            "replace": replace,
            "content_type": content_type,
        })
        if replace:
            self.items = [
                (item, saved) for item, saved in self.items if saved != attributes
            ]
        self.items.append((FakeItem(secret), dict(attributes)))
        return self.items[-1][0]


@pytest.fixture
def secret_service(monkeypatch):
    connection = FakeConnection()
    collection = FakeCollection()
    secretstorage = types.ModuleType("secretstorage")
    secretstorage.dbus_init = lambda: connection
    secretstorage.get_default_collection = lambda _connection: collection

    exceptions = types.ModuleType("secretstorage.exceptions")

    class LockedException(Exception):
        pass

    class PromptDismissedException(Exception):
        pass

    class SecretServiceNotAvailableException(Exception):
        pass

    exceptions.LockedException = LockedException
    exceptions.PromptDismissedException = PromptDismissedException
    exceptions.SecretServiceNotAvailableException = SecretServiceNotAvailableException
    monkeypatch.setitem(sys.modules, "secretstorage", secretstorage)
    monkeypatch.setitem(sys.modules, "secretstorage.exceptions", exceptions)
    return connection, collection, exceptions


def test_create_key_if_absent_persists_and_verifies_random_key(secret_service):
    connection, collection, _ = secret_service
    installation_id = str(uuid.uuid4())
    store = LinuxSecretServiceKeyStore()

    created = store.create_key_if_absent(installation_id)
    retrieved = store.get_key(installation_id)

    assert isinstance(created, bytes)
    assert len(created) == 32
    assert retrieved == created
    assert len(collection.items) == 1
    assert collection.created[0]["replace"] is False
    assert collection.created[0]["content_type"] == "application/octet-stream"
    assert collection.created[0]["attributes"] == {
        "application": "com.spetd.camp-operations",
        "purpose": "gm-replica-database",
        "installation_id": installation_id,
        "key_version": "1",
    }
    assert connection.closed is True


def test_create_key_if_absent_reuses_existing_key(secret_service):
    _, collection, _ = secret_service
    installation_id = str(uuid.uuid4())
    existing = b"E" * 32
    collection.items.append((
        FakeItem(existing),
        {
            "application": "com.spetd.camp-operations",
            "purpose": "gm-replica-database",
            "installation_id": installation_id,
            "key_version": "1",
        },
    ))

    result = LinuxSecretServiceKeyStore().create_key_if_absent(installation_id)

    assert result == existing
    assert collection.created == []
    assert len(collection.items) == 1


def test_create_race_reuses_the_single_winning_item(secret_service, monkeypatch):
    _, collection, _ = secret_service
    installation_id = str(uuid.uuid4())

    def create_then_report_race(*, label, attributes, secret, replace, content_type):
        collection.items.append((FakeItem(secret), dict(attributes)))
        raise RuntimeError("simulated concurrent create-if-absent winner")

    monkeypatch.setattr(collection, "create_item", create_then_report_race)

    result = LinuxSecretServiceKeyStore().create_key_if_absent(installation_id)

    assert isinstance(result, bytes)
    assert len(result) == 32
    assert len(collection.items) == 1
    assert LinuxSecretServiceKeyStore().get_key(installation_id) == result


def test_create_race_with_duplicate_records_fails_closed(secret_service, monkeypatch):
    _, collection, _ = secret_service
    installation_id = str(uuid.uuid4())

    def create_duplicate_then_report_race(*, label, attributes, secret, replace, content_type):
        collection.items.extend([
            (FakeItem(b"A" * 32), dict(attributes)),
            (FakeItem(b"B" * 32), dict(attributes)),
        ])
        raise RuntimeError("simulated duplicate records")

    monkeypatch.setattr(collection, "create_item", create_duplicate_then_report_race)

    with pytest.raises(CredentialStoreIntegrityError, match="Multiple"):
        LinuxSecretServiceKeyStore().create_key_if_absent(installation_id)


def test_locked_collection_fails_closed(secret_service):
    _, collection, _ = secret_service
    collection.locked = True

    with pytest.raises(CredentialStoreLocked):
        LinuxSecretServiceKeyStore().get_key(str(uuid.uuid4()))


def test_locked_search_fails_with_distinct_locked_error(secret_service):
    _, collection, exceptions = secret_service

    def locked_search(_attributes):
        def items():
            raise exceptions.LockedException()
            yield None
        return items()

    collection.search_items = locked_search

    with pytest.raises(CredentialStoreLocked):
        LinuxSecretServiceKeyStore().get_key(str(uuid.uuid4()))


def test_prompt_dismissed_during_create_is_reported_as_locked(secret_service, monkeypatch):
    _, collection, exceptions = secret_service

    def dismiss_create(**_kwargs):
        raise exceptions.PromptDismissedException()

    monkeypatch.setattr(collection, "create_item", dismiss_create)

    with pytest.raises(CredentialStoreLocked):
        LinuxSecretServiceKeyStore().create_key_if_absent(str(uuid.uuid4()))


def test_locked_item_fails_with_distinct_locked_error(secret_service):
    _, collection, exceptions = secret_service
    installation_id = str(uuid.uuid4())
    collection.items.append((
        FakeItem(b"K" * 32),
        {
            "application": "com.spetd.camp-operations",
            "purpose": "gm-replica-database",
            "installation_id": installation_id,
            "key_version": "1",
        },
    ))
    collection.items[0][0].get_secret = lambda: (_ for _ in ()).throw(
        exceptions.LockedException()
    )

    with pytest.raises(CredentialStoreLocked):
        LinuxSecretServiceKeyStore().get_key(installation_id)


def test_duplicate_records_are_rejected(secret_service):
    _, collection, _ = secret_service
    installation_id = str(uuid.uuid4())
    attributes = {
        "application": "com.spetd.camp-operations",
        "purpose": "gm-replica-database",
        "installation_id": installation_id,
        "key_version": "1",
    }
    collection.items.extend([
        (FakeItem(b"A" * 32), attributes),
        (FakeItem(b"B" * 32), attributes),
    ])

    with pytest.raises(CredentialStoreIntegrityError, match="Multiple"):
        LinuxSecretServiceKeyStore().get_key(installation_id)


def test_malformed_stored_key_is_rejected(secret_service):
    _, collection, _ = secret_service
    installation_id = str(uuid.uuid4())
    attributes = {
        "application": "com.spetd.camp-operations",
        "purpose": "gm-replica-database",
        "installation_id": installation_id,
        "key_version": "1",
    }
    collection.items.append((FakeItem(b"short"), attributes))

    with pytest.raises(CredentialStoreIntegrityError, match="32-byte"):
        LinuxSecretServiceKeyStore().get_key(installation_id)


@pytest.mark.parametrize("installation_id", ["not-a-uuid", str(uuid.uuid4()).upper()])
def test_noncanonical_installation_id_is_rejected_before_dbus(installation_id):
    with pytest.raises(ValueError, match="canonical UUID"):
        LinuxSecretServiceKeyStore().get_key(installation_id)


@pytest.mark.parametrize("version", [0, -1, True, "1"])
def test_invalid_key_version_is_rejected_before_dbus(version):
    with pytest.raises(ValueError, match="positive integer"):
        LinuxSecretServiceKeyStore().get_key(str(uuid.uuid4()), version)
