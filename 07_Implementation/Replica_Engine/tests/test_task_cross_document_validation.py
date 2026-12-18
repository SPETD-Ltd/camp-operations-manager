import json
import sqlite3
import uuid

import pytest

from camp_replica.cross_document_validation import (
    CrossDocumentValidationError,
    validate_task_relationship_documents,
)


def uid():
    return str(uuid.uuid4())


def make_db():
    db = sqlite3.connect(":memory:")
    db.execute("""
        CREATE TABLE replica_entities (
            entity_type TEXT, entity_id TEXT, schema_version INTEGER,
            entity_revision INTEGER, payload_json TEXT, is_tombstone INTEGER,
            PRIMARY KEY(entity_type, entity_id)
        )
    """)
    return db


def add(db, entity_type, payload):
    db.execute(
        "INSERT INTO replica_entities VALUES (?, ?, 1, 1, ?, 0)",
        (entity_type, payload["id"], json.dumps(payload)),
    )


def task(project_id, task_id=None):
    return {
        "id": task_id or uid(),
        "company_id": uid(),
        "project_id": project_id,
    }


def test_task_children_and_dependency_endpoints_share_their_task_project():
    db = make_db()
    project_id = uid()
    first = task(project_id)
    second = task(project_id)
    second["company_id"] = first["company_id"]
    add(db, "task", first)
    add(db, "task", second)

    for entity_type in (
        "task_status_history", "task_assignment_history",
        "task_contributor", "task_workforce_requirement",
    ):
        add(db, entity_type, {
            "id": uid(), "company_id": first["company_id"],
            "project_id": project_id, "task_id": first["id"],
        })

    add(db, "task_dependency", {
        "id": uid(), "company_id": first["company_id"],
        "project_id": project_id,
        "dependent_task_id": first["id"],
        "prerequisite_task_id": second["id"],
    })

    validate_task_relationship_documents(db)


@pytest.mark.parametrize(
    "entity_type",
    [
        "task_status_history", "task_assignment_history",
        "task_contributor", "task_workforce_requirement",
    ],
)
def test_task_child_rejects_project_mismatch(entity_type):
    db = make_db()
    task_project = uid()
    task_payload = task(task_project)
    add(db, "task", task_payload)
    add(db, entity_type, {
        "id": uid(), "company_id": task_payload["company_id"],
        "project_id": uid(), "task_id": task_payload["id"],
    })

    with pytest.raises(CrossDocumentValidationError, match="belong to different projects"):
        validate_task_relationship_documents(db)


@pytest.mark.parametrize("wrong_endpoint", ["dependent_task_id", "prerequisite_task_id"])
def test_task_dependency_rejects_endpoint_from_another_project(wrong_endpoint):
    db = make_db()
    project_id = uid()
    first = task(project_id)
    second = task(project_id)
    add(db, "task", first)
    add(db, "task", second)
    dependency = {
        "id": uid(), "company_id": first["company_id"],
        "project_id": project_id,
        "dependent_task_id": first["id"],
        "prerequisite_task_id": second["id"],
    }
    wrong_task = task(uid())
    add(db, "task", wrong_task)
    dependency[wrong_endpoint] = wrong_task["id"]
    add(db, "task_dependency", dependency)

    with pytest.raises(CrossDocumentValidationError, match="references a task from another project"):
        validate_task_relationship_documents(db)


def test_task_update_revalidates_existing_children():
    db = make_db()
    original_project = uid()
    payload = task(original_project)
    add(db, "task", payload)
    add(db, "task_contributor", {
        "id": uid(), "company_id": payload["company_id"],
        "project_id": original_project, "task_id": payload["id"],
    })
    payload["project_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='task' AND entity_id=?",
        (json.dumps(payload), payload["id"]),
    )

    with pytest.raises(CrossDocumentValidationError, match="belong to different projects"):
        validate_task_relationship_documents(db, changed_entity_type="task")


def test_unrelated_entity_changes_skip_task_relationship_scan():
    db = make_db()
    validate_task_relationship_documents(db, changed_entity_type="employee")


def test_unavailable_task_target_is_left_to_reference_index_lifecycle():
    db = make_db()
    add(db, "task_contributor", {
        "id": uid(), "company_id": uid(),
        "project_id": uid(), "task_id": uid(),
    })
    validate_task_relationship_documents(db)


def test_active_task_contributor_cannot_also_be_accountable_owner():
    db = make_db()
    project_id = uid()
    employee_id = uid()
    task_payload = task(project_id)
    task_payload.update({
        "responsible_employee_id": employee_id,
        "responsible_employee_visibility": "visible",
    })
    add(db, "task", task_payload)
    add(db, "task_contributor", {
        "id": uid(), "company_id": task_payload["company_id"],
        "project_id": project_id, "task_id": task_payload["id"],
        "employee_id": employee_id, "employee_visibility": "visible",
        "ended_at": None,
    })

    with pytest.raises(
        CrossDocumentValidationError,
        match="also the accountable owner",
    ):
        validate_task_relationship_documents(db)


def test_active_task_contributor_may_differ_from_accountable_owner():
    db = make_db()
    project_id = uid()
    task_payload = task(project_id)
    task_payload.update({
        "responsible_employee_id": uid(),
        "responsible_employee_visibility": "visible",
    })
    add(db, "task", task_payload)
    add(db, "task_contributor", {
        "id": uid(), "company_id": task_payload["company_id"],
        "project_id": project_id, "task_id": task_payload["id"],
        "employee_id": uid(), "employee_visibility": "visible",
        "ended_at": None,
    })

    validate_task_relationship_documents(db)


def test_restricted_task_employee_references_are_not_compared():
    db = make_db()
    project_id = uid()
    task_payload = task(project_id)
    task_payload.update({
        "responsible_employee_id": None,
        "responsible_employee_visibility": "restricted",
    })
    add(db, "task", task_payload)
    add(db, "task_contributor", {
        "id": uid(), "company_id": task_payload["company_id"],
        "project_id": project_id, "task_id": task_payload["id"],
        "employee_id": None, "employee_visibility": "restricted",
        "ended_at": None,
    })

    validate_task_relationship_documents(db)


def test_ended_task_contributor_may_become_accountable_owner():
    db = make_db()
    project_id = uid()
    employee_id = uid()
    task_payload = task(project_id)
    task_payload.update({
        "responsible_employee_id": employee_id,
        "responsible_employee_visibility": "visible",
    })
    add(db, "task", task_payload)
    add(db, "task_contributor", {
        "id": uid(), "company_id": task_payload["company_id"],
        "project_id": project_id, "task_id": task_payload["id"],
        "employee_id": employee_id, "employee_visibility": "visible",
        "ended_at": "2026-12-18T00:00:00+00:00",
    })

    validate_task_relationship_documents(db)
