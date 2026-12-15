"""Pure extraction and identity checks for registered replica references.

Store-level code owns persistence, pending-reference lifecycle and transaction
boundaries. This module has no database dependency and never decides that a
scope-withheld target is corrupt.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from .reference_registry import ALL_INVENTORY_REFERENCE_SPECS, ReferenceSpec


_SPECS_BY_SOURCE: dict[str, tuple[ReferenceSpec, ...]] = {}
_TARGET_PATHS_BY_ENTITY: dict[str, frozenset[str]] = {}
for _entity_type in {spec.source_entity for spec in ALL_INVENTORY_REFERENCE_SPECS}:
    _SPECS_BY_SOURCE[_entity_type] = tuple(
        spec for spec in ALL_INVENTORY_REFERENCE_SPECS
        if spec.source_entity == _entity_type
    )
for _entity_type in {spec.target_entity for spec in ALL_INVENTORY_REFERENCE_SPECS}:
    _TARGET_PATHS_BY_ENTITY[_entity_type] = frozenset(
        spec.target_path for spec in ALL_INVENTORY_REFERENCE_SPECS
        if spec.target_entity == _entity_type
    )


class ReferenceValidationError(ValueError):
    """A known reference target violates its declared identity contract."""


@dataclass(frozen=True, slots=True)
class ReferenceLink:
    source_entity: str
    source_id: str
    source_path: str
    source_occurrence_id: str
    target_entity: str
    target_id: str
    target_path: str
    company_id: str
    expected_item_id: str | None
    scope_key: str
    target_visibility: str


@dataclass(frozen=True, slots=True)
class ReferenceTarget:
    entity_type: str
    target_id: str
    target_path: str
    root_id: str
    company_id: str
    item_id: str | None


def _source_occurrences(
    spec: ReferenceSpec, payload: dict[str, Any]
) -> list[tuple[str, Any, str | None]]:
    if spec.source_path.startswith("lines[]."):
        field = spec.source_path.removeprefix("lines[].")
        if "lines" not in payload:
            return []
        lines = payload["lines"]
        if not isinstance(lines, list):
            raise ReferenceValidationError(
                f"{spec.source_entity}.lines must be an array for {spec.source_path}."
            )
        occurrences = []
        for index, line in enumerate(lines):
            if not isinstance(line, dict):
                raise ReferenceValidationError(
                    f"{spec.source_entity}.lines[{index}] must be an object."
                )
            value = line.get(field)
            if value is None:
                continue
            occurrence_id = line.get("id")
            if not isinstance(occurrence_id, str):
                raise ReferenceValidationError(
                    f"{spec.source_entity}.lines[{index}].id is required for reference indexing."
                )
            occurrences.append((occurrence_id, value, line.get("item_id")))
        return occurrences

    value = payload.get(spec.source_path)
    if value is None:
        return []
    return [("root", value, payload.get("item_id"))]


def extract_entity_reference_links(
    entity_type: str, payload: dict[str, Any]
) -> list[ReferenceLink]:
    """Extract all non-null declared references from one complete projection."""
    if not isinstance(payload, dict):
        raise ReferenceValidationError("Reference source payload must be an object.")
    source_id = payload.get("id")
    company_id = payload.get("company_id")
    if not isinstance(source_id, str) or not isinstance(company_id, str):
        raise ReferenceValidationError("Reference source requires canonical id and company_id.")

    links: list[ReferenceLink] = []
    for spec in _SPECS_BY_SOURCE.get(entity_type, ()):
        for occurrence_id, target_id, source_item_id in _source_occurrences(spec, payload):
            if not isinstance(target_id, str):
                raise ReferenceValidationError(
                    f"{entity_type}.{spec.source_path} must contain a UUID string."
                )
            expected_item_id = (
                source_item_id if spec.scope_key == "company_item" else None
            )
            if spec.scope_key == "company_item" and not isinstance(expected_item_id, str):
                raise ReferenceValidationError(
                    f"{entity_type}.{spec.source_path} requires a source item identity."
                )
            links.append(ReferenceLink(
                source_entity=entity_type,
                source_id=source_id,
                source_path=spec.source_path,
                source_occurrence_id=occurrence_id,
                target_entity=spec.target_entity,
                target_id=target_id,
                target_path=spec.target_path,
                company_id=company_id,
                expected_item_id=expected_item_id,
                scope_key=spec.scope_key,
                target_visibility=spec.target_visibility,
            ))
    return links


def extract_entity_reference_targets(
    entity_type: str, payload: dict[str, Any]
) -> list[ReferenceTarget]:
    """Index root IDs and nested line IDs that another entity may reference."""
    if not isinstance(payload, dict):
        raise ReferenceValidationError("Reference target payload must be an object.")
    root_id = payload.get("id")
    company_id = payload.get("company_id")
    if not isinstance(root_id, str) or not isinstance(company_id, str):
        raise ReferenceValidationError("Reference target requires canonical id and company_id.")

    paths = _TARGET_PATHS_BY_ENTITY.get(entity_type, frozenset())
    targets: list[ReferenceTarget] = []
    if "id" in paths:
        item_id = payload.get("item_id")
        targets.append(ReferenceTarget(
            entity_type=entity_type,
            target_id=root_id,
            target_path="id",
            root_id=root_id,
            company_id=company_id,
            item_id=item_id if isinstance(item_id, str) else None,
        ))

    if "lines[].id" in paths:
        if "lines" not in payload:
            return targets
        lines = payload["lines"]
        if not isinstance(lines, list):
            raise ReferenceValidationError(
                f"{entity_type}.lines must be an array for nested target indexing."
            )
        for index, line in enumerate(lines):
            if not isinstance(line, dict):
                raise ReferenceValidationError(
                    f"{entity_type}.lines[{index}] must be an object."
                )
            child_id = line.get("id")
            if not isinstance(child_id, str):
                raise ReferenceValidationError(
                    f"{entity_type}.lines[{index}].id is required for target indexing."
                )
            item_id = line.get("item_id")
            targets.append(ReferenceTarget(
                entity_type=entity_type,
                target_id=child_id,
                target_path="lines[].id",
                root_id=root_id,
                company_id=company_id,
                item_id=item_id if isinstance(item_id, str) else None,
            ))
    return targets


def validate_reference_identity(
    link: ReferenceLink, target: ReferenceTarget
) -> None:
    """Validate company/item identity once a target projection is available."""
    if target.entity_type != link.target_entity or target.target_id != link.target_id:
        raise ReferenceValidationError("Resolved reference target identity does not match its link.")
    if target.target_path != link.target_path:
        raise ReferenceValidationError("Resolved reference target path does not match its link.")
    if target.company_id != link.company_id:
        raise ReferenceValidationError(
            f"{link.source_entity}.{link.source_path} crosses company boundaries."
        )
    if link.scope_key == "company_item":
        if link.expected_item_id is None or target.item_id is None:
            raise ReferenceValidationError(
                f"{link.source_entity}.{link.source_path} cannot verify item identity."
            )
        if target.item_id != link.expected_item_id:
            raise ReferenceValidationError(
                f"{link.source_entity}.{link.source_path} references a different inventory item."
            )


def validate_entity_references(
    entity_type: str,
    payload: dict[str, Any],
    lookup: Callable[[str, str, str], ReferenceTarget | None],
) -> list[ReferenceLink]:
    """Validate available targets and return unresolved scope-withheld links.

    A required target missing from the full GM projection is an integrity
    failure. A target marked may_be_withheld is returned to the caller for
    durable pending tracking. External targets are deliberately not looked up.
    """
    unresolved: list[ReferenceLink] = []
    for link in extract_entity_reference_links(entity_type, payload):
        if link.target_visibility == "external":
            continue
        target = lookup(link.target_entity, link.target_id, link.target_path)
        if target is None:
            if link.target_visibility == "required":
                raise ReferenceValidationError(
                    f"Required target {link.target_entity}:{link.target_id} is missing."
                )
            unresolved.append(link)
            continue
        validate_reference_identity(link, target)
    return unresolved
