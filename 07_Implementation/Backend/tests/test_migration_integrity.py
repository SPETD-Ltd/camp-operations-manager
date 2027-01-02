import re
from pathlib import Path

from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import inspect

from app.database import engine
from app.models.safety_incident import SAFETY_INCIDENT_EVENT_TYPES


BACKEND_DIR = Path(__file__).resolve().parents[1]


def test_alembic_revision_history_has_one_head():
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    script = ScriptDirectory.from_config(config)

    assert script.get_heads() == ["f6a9c2d8e4b1"]


def test_safety_incident_event_type_model_and_database_constraints_match():
    assert len(SAFETY_INCIDENT_EVENT_TYPES) == 25
    assert len(set(SAFETY_INCIDENT_EVENT_TYPES)) == len(SAFETY_INCIDENT_EVENT_TYPES)

    constraints = [
        constraint
        for constraint in inspect(engine).get_check_constraints("safety_incident_events")
        if constraint["name"] == "ck_safety_incident_event_type"
    ]
    assert len(constraints) == 1

    database_event_types = set(re.findall(r"'([^']+)'", constraints[0]["sqltext"]))
    assert database_event_types == set(SAFETY_INCIDENT_EVENT_TYPES)
