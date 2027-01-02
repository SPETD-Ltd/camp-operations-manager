from types import SimpleNamespace
import uuid

from sqlalchemy.dialects import postgresql

from app.api.machinery_workshop import _lock_repair_for_mutation


class _ScalarRows:
    def __init__(self, values):
        self.values = values

    def all(self):
        return self.values


class _Result:
    def __init__(self, value):
        self.value = value

    def first(self):
        return self.value


class _LockOrderSession:
    def __init__(self, repair_id, breakdown_id, defect_id):
        self.repair_id = repair_id
        self.breakdown_id = breakdown_id
        self.defect_id = defect_id
        self.repair = SimpleNamespace(id=repair_id)
        self.breakdown = SimpleNamespace(id=breakdown_id)
        self.defect = SimpleNamespace(id=defect_id, status="open")
        self.statements = []

    def execute(self, statement):
        self.statements.append(statement)
        return _Result((self.repair_id, self.breakdown_id))

    def scalars(self, statement):
        self.statements.append(statement)
        sql = str(statement.compile(dialect=postgresql.dialect()))
        if "FROM machinery_breakdown_repairs" in sql:
            return _ScalarRows([self.breakdown_id])
        if "FROM machinery_repair_defects" in sql:
            return _ScalarRows([self.defect_id])
        if "FROM machinery_breakdowns" in sql:
            return _ScalarRows([self.breakdown])
        if "FROM machinery_defects" in sql:
            return _ScalarRows([self.defect])
        raise AssertionError(f"Unexpected scalar query: {sql}")

    def scalar(self, statement):
        self.statements.append(statement)
        return self.repair


def test_repair_mutation_locks_breakdowns_defects_then_repair():
    repair_id = uuid.uuid4()
    breakdown_id = uuid.uuid4()
    defect_id = uuid.uuid4()
    company_id = uuid.uuid4()
    db = _LockOrderSession(repair_id, breakdown_id, defect_id)

    repair = _lock_repair_for_mutation(db, company_id, repair_id)

    assert repair is db.repair
    locked_tables = []
    for statement in db.statements:
        sql = str(statement.compile(dialect=postgresql.dialect()))
        if "FOR UPDATE" not in sql:
            continue
        if "FROM machinery_breakdowns" in sql:
            locked_tables.append("machinery_breakdowns")
        elif "FROM machinery_defects" in sql:
            locked_tables.append("machinery_defects")
        elif "FROM machinery_repairs" in sql:
            locked_tables.append("machinery_repairs")

    assert locked_tables == [
        "machinery_breakdowns",
        "machinery_defects",
        "machinery_repairs",
    ]
