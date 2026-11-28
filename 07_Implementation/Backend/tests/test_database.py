import pytest

from app import database


class FakeSession:
    def __init__(self):
        self.rollback_called = False
        self.close_called = False

    def rollback(self):
        self.rollback_called = True

    def close(self):
        self.close_called = True


def test_get_db_rolls_back_on_exception_and_closes(monkeypatch):
    session = FakeSession()
    monkeypatch.setattr(database, "SessionLocal", lambda: session)

    dependency = database.get_db()
    assert next(dependency) is session

    with pytest.raises(RuntimeError, match="simulated failure"):
        dependency.throw(RuntimeError("simulated failure"))

    assert session.rollback_called
    assert session.close_called


def test_get_db_closes_normally_without_extra_rollback(monkeypatch):
    session = FakeSession()
    monkeypatch.setattr(database, "SessionLocal", lambda: session)

    dependency = database.get_db()
    assert next(dependency) is session

    with pytest.raises(StopIteration):
        next(dependency)

    assert not session.rollback_called
    assert session.close_called
