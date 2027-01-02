import re

from sqlalchemy import CheckConstraint, inspect

from app.database import engine
from app.models import SafetyIncidentEvent
from app.models.safety_incident import (
    SAFETY_INCIDENT_EVENT_TYPES,
    SAFETY_INCIDENT_EVENT_TYPE_CHECK,
)


def test_safety_incident_event_check_matches_model_and_database():
    model_constraint = next(
        constraint
        for constraint in SafetyIncidentEvent.__table__.constraints
        if isinstance(constraint, CheckConstraint)
        and constraint.name == "ck_safety_incident_event_type"
    )
    expected_types = set(SAFETY_INCIDENT_EVENT_TYPES)
    model_types = set(re.findall(r"'([^']+)'", str(model_constraint.sqltext)))

    assert len(expected_types) == 25
    assert model_types == expected_types
    assert SAFETY_INCIDENT_EVENT_TYPE_CHECK == str(model_constraint.sqltext)

    database_constraint = next(
        constraint
        for constraint in inspect(engine).get_check_constraints("safety_incident_events")
        if constraint["name"] == "ck_safety_incident_event_type"
    )
    database_types = set(re.findall(r"'([^']+)'", database_constraint["sqltext"]))
    assert database_types == expected_types
