from types import SimpleNamespace
import uuid

from sqlalchemy.dialects import postgresql

from app.api.training import _lock_training_employees


class _Rows:
    def __init__(self, values):
        self.values = values

    def all(self):
        return self.values


class _Session:
    def __init__(self, employee_ids):
        self.employee_ids = employee_ids
        self.statement = None

    def scalars(self, statement):
        self.statement = statement
        return _Rows([SimpleNamespace(id=employee_id) for employee_id in self.employee_ids])


def test_supervised_work_locks_employee_rows_in_stable_id_order():
    first_id = uuid.uuid4()
    second_id = uuid.uuid4()
    company_id = uuid.uuid4()
    db = _Session([first_id, second_id])

    employees = _lock_training_employees(db, company_id, [second_id, first_id])

    sql = str(db.statement.compile(dialect=postgresql.dialect()))
    assert "ORDER BY employees.id" in sql
    assert "FOR UPDATE" in sql
    assert set(employees) == {first_id, second_id}
