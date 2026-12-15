"""Durable index of known, pending and external replica references.

The index is updated inside the same SQLite transaction as entity projection,
event journal and cursor changes. Scope-withheld targets remain pending and
are resolved automatically if a later snapshot/delta makes them available.
"""
from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from .reference_validation import (
    ReferenceLink,
    ReferenceTarget,
    ReferenceValidationError,
    extract_entity_reference_links,
    extract_entity_reference_targets,
    validate_reference_identity,
)


class ReferenceIndexError(ValueError):
    """The durable replica reference index cannot be kept consistent."""


def clear_reference_index(db: Any) -> None:
    db.execute("DELETE FROM replica_reference_links")
    db.execute("DELETE FROM replica_reference_targets")


def _target_from_row(row: tuple[Any, ...]) -> ReferenceTarget:
    return ReferenceTarget(
        entity_type=row[0],
        target_id=row[1],
        target_path=row[2],
        root_id=row[3],
        company_id=row[4],
        item_id=row[5],
    )


def _lookup_target(
    db: Any, entity_type: str, target_id: str, target_path: str
) -> ReferenceTarget | None:
    row = db.execute(
        "SELECT target_entity_type, target_id, target_path, root_entity_id, company_id, item_id "
        "FROM replica_reference_targets "
        "WHERE target_entity_type=? AND target_id=? AND target_path=?",
        (entity_type, target_id, target_path),
    ).fetchone()
    return _target_from_row(row) if row else None


def _verify_link(db: Any, link: ReferenceLink, target: ReferenceTarget) -> None:
    try:
        validate_reference_identity(link, target)
    except ReferenceValidationError as exc:
        raise ReferenceIndexError(str(exc)) from exc


def _insert_link(db: Any, link: ReferenceLink, status: str) -> None:
    db.execute(
        "INSERT INTO replica_reference_links "
        "(source_entity_type, source_entity_id, source_path, source_occurrence_id, "
        "target_entity_type, target_id, target_path, company_id, expected_item_id, "
        "scope_key, target_visibility, status) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            link.source_entity, link.source_id, link.source_path,
            link.source_occurrence_id, link.target_entity, link.target_id,
            link.target_path, link.company_id, link.expected_item_id,
            link.scope_key, link.target_visibility, status,
        ),
    )


def _link_from_row(row: tuple[Any, ...]) -> ReferenceLink:
    return ReferenceLink(
        source_entity=row[0],
        source_id=row[1],
        source_path=row[2],
        source_occurrence_id=row[3],
        target_entity=row[4],
        target_id=row[5],
        target_path=row[6],
        company_id=row[7],
        expected_item_id=row[8],
        scope_key=row[9],
        target_visibility=row[10],
    )


def _resolve_pending_for_target(
    db: Any, target: ReferenceTarget
) -> None:
    rows = db.execute(
        "SELECT source_entity_type, source_entity_id, source_path, source_occurrence_id, "
        "target_entity_type, target_id, target_path, company_id, expected_item_id, "
        "scope_key, target_visibility "
        "FROM replica_reference_links "
        "WHERE target_entity_type=? AND target_id=? AND target_path=? AND status='pending'",
        (target.entity_type, target.target_id, target.target_path),
    ).fetchall()
    for row in rows:
        link = _link_from_row(row)
        _verify_link(db, link, target)
        db.execute(
            "UPDATE replica_reference_links SET status='resolved' "
            "WHERE source_entity_type=? AND source_entity_id=? AND source_path=? "
            "AND source_occurrence_id=?",
            (link.source_entity, link.source_id, link.source_path, link.source_occurrence_id),
        )


def _replace_targets(
    db: Any, entity_type: str, entity_id: str, payload: dict[str, Any] | None
) -> None:
    new_targets = (
        extract_entity_reference_targets(entity_type, payload)
        if payload is not None else []
    )
    new_keys = {
        (target.target_id, target.target_path): target
        for target in new_targets
    }
    old_rows = db.execute(
        "SELECT target_id, target_path FROM replica_reference_targets "
        "WHERE target_entity_type=? AND root_entity_id=?",
        (entity_type, entity_id),
    ).fetchall()
    old_keys = {(row[0], row[1]) for row in old_rows}
    removed = old_keys - set(new_keys)

    for target_id, target_path in removed:
        inbound = db.execute(
            "SELECT 1 FROM replica_reference_links "
            "WHERE target_entity_type=? AND target_id=? AND target_path=? AND status='resolved' LIMIT 1",
            (entity_type, target_id, target_path),
        ).fetchone()
        if inbound:
            raise ReferenceIndexError(
                f"Cannot remove referenced {entity_type} target {target_id} ({target_path})."
            )
        db.execute(
            "DELETE FROM replica_reference_targets "
            "WHERE target_entity_type=? AND target_id=? AND target_path=?",
            (entity_type, target_id, target_path),
        )

    for target in new_targets:
        prior = db.execute(
            "SELECT root_entity_id FROM replica_reference_targets "
            "WHERE target_entity_type=? AND target_id=? AND target_path=?",
            (target.entity_type, target.target_id, target.target_path),
        ).fetchone()
        if prior and prior[0] != target.root_id:
            raise ReferenceIndexError(
                f"Reference target {target.entity_type}:{target.target_id} is owned by another aggregate."
            )
        db.execute(
            "INSERT INTO replica_reference_targets "
            "(target_entity_type, target_id, target_path, root_entity_id, company_id, item_id) "
            "VALUES (?, ?, ?, ?, ?, ?) "
            "ON CONFLICT(target_entity_type, target_id, target_path) DO UPDATE SET "
            "root_entity_id=excluded.root_entity_id, company_id=excluded.company_id, item_id=excluded.item_id",
            (
                target.entity_type, target.target_id, target.target_path,
                target.root_id, target.company_id, target.item_id,
            ),
        )
        inbound_rows = db.execute(
            "SELECT source_entity_type, source_entity_id, source_path, source_occurrence_id, "
            "target_entity_type, target_id, target_path, company_id, expected_item_id, "
            "scope_key, target_visibility "
            "FROM replica_reference_links "
            "WHERE target_entity_type=? AND target_id=? AND target_path=? AND status IN ('resolved','pending')",
            (target.entity_type, target.target_id, target.target_path),
        ).fetchall()
        for row in inbound_rows:
            link = _link_from_row(row)
            _verify_link(db, link, target)
            if row[10] == "may_be_withheld":
                db.execute(
                    "UPDATE replica_reference_links SET status='resolved' "
                    "WHERE source_entity_type=? AND source_entity_id=? AND source_path=? "
                    "AND source_occurrence_id=?",
                    (link.source_entity, link.source_id, link.source_path, link.source_occurrence_id),
                )


def _replace_source_links(
    db: Any, entity_type: str, entity_id: str, payload: dict[str, Any] | None
) -> None:
    db.execute(
        "DELETE FROM replica_reference_links WHERE source_entity_type=? AND source_entity_id=?",
        (entity_type, entity_id),
    )
    if payload is None:
        return
    try:
        links = extract_entity_reference_links(entity_type, payload)
    except ReferenceValidationError as exc:
        raise ReferenceIndexError(str(exc)) from exc

    for link in links:
        if link.target_visibility == "external":
            _insert_link(db, link, "external")
            continue
        target = _lookup_target(
            db, link.target_entity, link.target_id, link.target_path
        )
        if target is not None:
            _verify_link(db, link, target)
            _insert_link(db, link, "resolved")
        elif link.target_visibility == "required":
            raise ReferenceIndexError(
                f"Required target {link.target_entity}:{link.target_id} is missing."
            )
        else:
            _insert_link(db, link, "pending")


def rebuild_reference_index(
    db: Any,
    entities: Iterable[tuple[str, str, dict[str, Any]]],
) -> None:
    """Build a snapshot index in two passes so manifest ordering is irrelevant."""
    values = list(entities)
    clear_reference_index(db)
    try:
        for entity_type, entity_id, payload in values:
            for target in extract_entity_reference_targets(entity_type, payload):
                prior = db.execute(
                    "SELECT root_entity_id FROM replica_reference_targets "
                    "WHERE target_entity_type=? AND target_id=? AND target_path=?",
                    (target.entity_type, target.target_id, target.target_path),
                ).fetchone()
                if prior is not None:
                    raise ReferenceIndexError(
                        f"Duplicate reference target identity {target.entity_type}:{target.target_id}."
                    )
                db.execute(
                    "INSERT INTO replica_reference_targets "
                    "(target_entity_type, target_id, target_path, root_entity_id, company_id, item_id) "
                    "VALUES (?, ?, ?, ?, ?, ?)",
                    (
                        target.entity_type, target.target_id, target.target_path,
                        target.root_id, target.company_id, target.item_id,
                    ),
                )
        for entity_type, entity_id, payload in values:
            _replace_source_links(db, entity_type, entity_id, payload)
    except ReferenceValidationError as exc:
        raise ReferenceIndexError(str(exc)) from exc


def update_reference_index(
    db: Any,
    *,
    entity_type: str,
    entity_id: str,
    payload: dict[str, Any] | None,
) -> None:
    """Replace one entity's reference rows after its projection mutation."""
    try:
        _replace_source_links(db, entity_type, entity_id, None)
        _replace_targets(db, entity_type, entity_id, payload)
        _replace_source_links(db, entity_type, entity_id, payload)
    except ReferenceValidationError as exc:
        raise ReferenceIndexError(str(exc)) from exc


def reference_status_counts(db: Any) -> dict[str, int]:
    rows = db.execute(
        "SELECT status, count(*) FROM replica_reference_links GROUP BY status"
    ).fetchall()
    counts = {"resolved": 0, "pending": 0, "external": 0}
    counts.update({row[0]: row[1] for row in rows})
    return counts
