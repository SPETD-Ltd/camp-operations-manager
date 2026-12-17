"""Conformance checks for payload-validator metadata against delivery contracts.

The JSON delivery contract is the field allowlist source of truth. These
checks prevent nullability, nested aggregate, visibility, and primitive-type
rules from silently referring to fields that are no longer delivered.
"""
import json
from pathlib import Path

import pytest

from camp_replica.schema_registry import SUPPORTED_ENTITY_SCHEMAS
from camp_replica.payload_validation import (
    _BOOL_FIELDS,
    _DATE_FIELDS,
    _DECIMAL_FIELDS,
    _FIXED_3_FIELDS,
    _INT_FIELDS,
    _NONEMPTY_NESTED_FIELDS,
    _NULLABLE_FIELDS,
    _NULLABLE_NESTED_FIELDS,
    _VISIBILITY_PAIRS,
)


CONTRACTS = json.loads(
    (Path(__file__).resolve().parents[1] / "camp_replica" / "delivery_contracts.json")
    .read_text(encoding="utf-8")
)


def test_client_schema_registry_matches_delivery_contract_versions():
    assert set(SUPPORTED_ENTITY_SCHEMAS) == set(CONTRACTS)
    for entity, contract in CONTRACTS.items():
        assert SUPPORTED_ENTITY_SCHEMAS[entity] == frozenset({contract["schema_version"]})


def test_employment_history_contracts_exclude_private_hr_fields():
    forbidden = {
        "reason", "status_reason", "actor_user_id",
        "status_changed_by_user_id",
    }
    for entity in ("employment_period", "employment_status_event"):
        assert forbidden.isdisjoint(CONTRACTS[entity]["delivery_fields"])


def test_nullability_registry_covers_exactly_the_delivery_entities():
    assert set(_NULLABLE_FIELDS) == set(CONTRACTS)


@pytest.mark.parametrize("entity", sorted(CONTRACTS))
def test_top_level_nullable_fields_are_delivered_fields(entity):
    contract = CONTRACTS[entity]
    top_level_fields = set(contract["delivery_fields"]) - set(contract["nested_fields"])
    assert _NULLABLE_FIELDS[entity] <= top_level_fields


def test_nested_nullability_registry_references_only_declared_aggregates():
    assert set(_NULLABLE_NESTED_FIELDS) <= set(CONTRACTS)
    for entity, aggregates in _NULLABLE_NESTED_FIELDS.items():
        declared = CONTRACTS[entity]["nested_fields"]
        assert set(aggregates) <= set(declared)
        for aggregate, nullable_fields in aggregates.items():
            assert set(nullable_fields) <= set(declared[aggregate])


def test_nonempty_nested_registry_references_only_declared_aggregates():
    assert set(_NONEMPTY_NESTED_FIELDS) <= set(CONTRACTS)
    for entity, aggregates in _NONEMPTY_NESTED_FIELDS.items():
        assert set(aggregates) <= set(CONTRACTS[entity]["nested_fields"])


def test_visibility_rules_reference_complete_delivered_field_pairs():
    assert set(_VISIBILITY_PAIRS) <= set(CONTRACTS)
    for entity, pairs in _VISIBILITY_PAIRS.items():
        fields = set(CONTRACTS[entity]["delivery_fields"])
        for identifier, marker in pairs:
            assert identifier in fields, (entity, identifier)
            assert marker in fields, (entity, marker)


@pytest.mark.parametrize(
    "field_registry",
    [_BOOL_FIELDS, _INT_FIELDS, _DATE_FIELDS, _DECIMAL_FIELDS, _FIXED_3_FIELDS],
    ids=["boolean", "integer", "date", "decimal", "fixed-three-decimal"],
)
def test_primitive_type_rules_reference_fields_in_delivery_contracts(field_registry):
    delivered_fields = set()
    for contract in CONTRACTS.values():
        delivered_fields.update(contract["delivery_fields"])
        for nested_fields in contract["nested_fields"].values():
            delivered_fields.update(nested_fields)
    assert field_registry <= delivered_fields
