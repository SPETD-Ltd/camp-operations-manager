import pytest
import uuid

from camp_replica.reference_registry import (
    INVENTORY_STOCK_TRANSACTION_REFERENCES,
    ReferenceSpec,
    validate_reference_registry,
)


def test_stock_transaction_reference_registry_covers_every_reference_field():
    validate_reference_registry()
    declared = {
        spec.source_path.removeprefix("lines[].")
        for spec in INVENTORY_STOCK_TRANSACTION_REFERENCES
    }
    assert declared == {
        "item_id",
        "from_location_id",
        "to_location_id",
        "tool_asset_id",
        "goods_receipt_line_id",
        "stock_request_line_id",
        "reservation_id",
        "return_line_id",
        "transfer_line_id",
        "transfer_receipt_line_id",
        "stock_count_line_id",
        "stock_adjustment_line_id",
        "container_reclassification_line_id",
    }


def test_source_document_line_references_require_company_and_item_identity():
    by_field = {
        spec.source_path.removeprefix("lines[]."): spec
        for spec in INVENTORY_STOCK_TRANSACTION_REFERENCES
    }
    for field in (
        "goods_receipt_line_id",
        "stock_request_line_id",
        "reservation_id",
        "return_line_id",
        "transfer_line_id",
        "transfer_receipt_line_id",
        "stock_count_line_id",
        "stock_adjustment_line_id",
        "container_reclassification_line_id",
    ):
        assert by_field[field].scope_key == "company_item"


def test_tool_asset_reference_captures_trigger_enforced_item_identity():
    spec = next(
        item for item in INVENTORY_STOCK_TRANSACTION_REFERENCES
        if item.source_path == "lines[].tool_asset_id"
    )
    assert spec.target_entity == "inventory_tool_asset"
    assert spec.scope_key == "company_item"
    assert "database trigger additionally" in spec.notes


def test_reference_registry_rejects_duplicate_source_paths():
    duplicate = INVENTORY_STOCK_TRANSACTION_REFERENCES[0]
    with pytest.raises(ValueError, match="Duplicate reference"):
        validate_reference_registry((duplicate, duplicate))


def test_reference_registry_rejects_unknown_scope_key():
    invalid = ReferenceSpec(
        "inventory_stock_transaction",
        "lines[].item_id",
        "inventory_item",
        "id",
        "company_and_magic",
        nullable=False,
    )
    with pytest.raises(ValueError, match="Unsupported reference scope"):
        validate_reference_registry((invalid,))

def test_reverse_posting_links_cover_all_warehouse_transaction_headers():
    from camp_replica.reference_registry import (
        INVENTORY_STOCK_DOCUMENT_TRANSACTION_REFERENCES,
    )

    declared = {
        (spec.source_entity, spec.source_path, spec.nullable)
        for spec in INVENTORY_STOCK_DOCUMENT_TRANSACTION_REFERENCES
    }
    assert declared == {
        ("inventory_goods_receipt", "stock_transaction_id", True),
        ("inventory_stock_count", "posted_transaction_id", True),
        ("inventory_stock_adjustment", "posted_transaction_id", True),
        ("inventory_container_reclassification", "posted_transaction_id", True),
        ("inventory_stock_issue", "stock_transaction_id", False),
        ("inventory_stock_return", "stock_transaction_id", False),
        ("inventory_stock_transfer", "dispatch_transaction_id", True),
        ("inventory_stock_transfer_receipt", "stock_transaction_id", False),
    }


def test_every_warehouse_reference_declaration_passes_registry_validation():
    from camp_replica.reference_registry import ALL_INVENTORY_REFERENCE_SPECS

    validate_reference_registry(ALL_INVENTORY_REFERENCE_SPECS)

def test_stock_transaction_item_reference_is_required_but_movement_endpoints_are_optional():
    by_field = {
        spec.source_path.removeprefix("lines[]."): spec
        for spec in INVENTORY_STOCK_TRANSACTION_REFERENCES
    }
    assert by_field["item_id"].nullable is False
    assert by_field["from_location_id"].nullable is True
    assert by_field["to_location_id"].nullable is True

def test_full_inventory_registry_covers_all_inventory_root_families():
    from camp_replica.reference_registry import (
        ALL_INVENTORY_REFERENCE_SPECS,
    )

    validate_reference_registry(ALL_INVENTORY_REFERENCE_SPECS)
    source_entities = {spec.source_entity for spec in ALL_INVENTORY_REFERENCE_SPECS}
    assert {
        "inventory_location",
        "inventory_reorder_threshold",
        "inventory_reorder_alert_acknowledgement",
        "inventory_goods_receipt",
        "inventory_stock_count",
        "inventory_stock_adjustment",
        "inventory_container_reclassification",
        "inventory_stock_request",
        "inventory_stock_reservation",
        "inventory_stock_issue",
        "inventory_stock_return",
        "inventory_stock_transfer",
        "inventory_stock_transfer_receipt",
        "inventory_stock_transfer_discrepancy",
        "inventory_stock_transaction",
        "inventory_tool_asset",
        "inventory_tool_event",
        "inventory_tool_custody_handover",
        "inventory_tool_missing_investigation",
    } <= source_entities


def test_registry_explicitly_marks_external_inventory_targets():
    from camp_replica.reference_registry import ALL_INVENTORY_REFERENCE_SPECS

    external = {
        (spec.source_entity, spec.source_path, spec.target_entity)
        for spec in ALL_INVENTORY_REFERENCE_SPECS
        if spec.target_entity in {"project_location", "inventory_reorder_alert"}
    }
    assert external == {
        ("inventory_stock_request", "project_location_id", "project_location"),
        (
            "inventory_reorder_alert_acknowledgement",
            "alert_id",
            "inventory_reorder_alert",
        ),
    }


def test_reference_nullability_matches_delivery_payload_contracts():
    from camp_replica.payload_validation import (
        _NULLABLE_FIELDS,
        _NULLABLE_NESTED_FIELDS,
    )
    from camp_replica.reference_registry import ALL_INVENTORY_REFERENCE_SPECS

    for spec in ALL_INVENTORY_REFERENCE_SPECS:
        if spec.source_path.startswith("lines[]."):
            field = spec.source_path.removeprefix("lines[].")
            expected = field in _NULLABLE_NESTED_FIELDS.get(
                spec.source_entity, {}
            ).get("lines", set())
        else:
            expected = spec.source_path in _NULLABLE_FIELDS[spec.source_entity]
        assert spec.nullable is expected, (
            spec.source_entity, spec.source_path, expected, spec.nullable
        )

def test_return_line_original_issue_reference_uses_trigger_verified_company_item_scope():
    from camp_replica.reference_registry import INVENTORY_AGGREGATE_REFERENCES

    spec = next(
        item for item in INVENTORY_AGGREGATE_REFERENCES
        if item.source_path == "lines[].original_issue_transaction_line_id"
        and item.source_entity == "inventory_stock_return"
    )
    assert spec.target_entity == "inventory_stock_transaction"
    assert spec.target_path == "lines[].id"
    assert spec.scope_key == "company_item"
    assert "posted issue movement" in spec.notes

def test_tool_event_references_record_trigger_verified_asset_and_lifecycle_links():
    from camp_replica.reference_registry import INVENTORY_AGGREGATE_REFERENCES

    by_key = {
        (spec.source_entity, spec.source_path): spec
        for spec in INVENTORY_AGGREGATE_REFERENCES
    }
    for field, expected_phrase in (
        ("stock_transaction_line_id", "same tool asset"),
        ("custody_handover_line_id", "same tool asset"),
        ("missing_investigation_id", "same tool asset"),
    ):
        spec = by_key[("inventory_tool_event", field)]
        assert spec.target_entity in {
            "inventory_stock_transaction",
            "inventory_tool_custody_handover",
            "inventory_tool_missing_investigation",
        }
        assert expected_phrase in spec.notes

def test_reference_target_visibility_distinguishes_required_withheld_and_external():
    from camp_replica.reference_registry import ALL_INVENTORY_REFERENCE_SPECS

    by_key = {
        (spec.source_entity, spec.source_path): spec
        for spec in ALL_INVENTORY_REFERENCE_SPECS
    }
    assert by_key[("inventory_stock_transaction", "lines[].item_id")].target_visibility == "required"
    assert by_key[("inventory_reorder_threshold", "item_id")].target_visibility == "required"
    assert by_key[("inventory_goods_receipt", "received_by_employee_id")].target_visibility == "required"
    assert by_key[("inventory_stock_transfer_receipt", "transfer_id")].target_visibility == "required"
    assert by_key[("inventory_stock_transaction", "lines[].from_location_id")].target_visibility == "may_be_withheld"
    assert by_key[("inventory_stock_transaction", "lines[].tool_asset_id")].target_visibility == "may_be_withheld"
    assert by_key[("inventory_stock_request", "project_location_id")].target_visibility == "external"
    assert by_key[("inventory_reorder_alert_acknowledgement", "alert_id")].target_visibility == "external"


def test_external_reference_targets_require_an_explanation():
    from camp_replica.reference_registry import ALL_INVENTORY_REFERENCE_SPECS

    for spec in ALL_INVENTORY_REFERENCE_SPECS:
        if spec.target_visibility == "external":
            assert spec.notes.strip()

def test_reference_target_visibility_classification_totals_are_complete():
    from camp_replica.reference_registry import ALL_INVENTORY_REFERENCE_SPECS

    counts = {
        visibility: sum(
            spec.target_visibility == visibility
            for spec in ALL_INVENTORY_REFERENCE_SPECS
        )
        for visibility in ("required", "may_be_withheld", "external")
    }
    assert counts == {
        "required": 51,
        "may_be_withheld": 41,
        "external": 2,
    }


def test_task_reference_registry_covers_project_and_task_parent_links():
    from camp_replica.reference_registry import TASK_REFERENCE_SPECS

    declared = {
        (spec.source_entity, spec.source_path, spec.target_entity, spec.target_visibility)
        for spec in TASK_REFERENCE_SPECS
    }
    expected = {
        ("task", "project_id", "project", "required"),
        ("task", "responsible_employee_id", "employee", "may_be_withheld"),
        ("task", "plan_revision_id", "operational_plan_revision", "external"),
        ("task", "stage_id", "operational_work_stage", "external"),
        ("task", "activity_id", "operational_activity", "external"),
        ("task", "project_location_id", "project_location", "external"),
        ("task_status_history", "project_id", "project", "required"),
        ("task_status_history", "task_id", "task", "required"),
        ("task_assignment_history", "project_id", "project", "required"),
        ("task_assignment_history", "task_id", "task", "required"),
        ("task_assignment_history", "previous_employee_id", "employee", "may_be_withheld"),
        ("task_assignment_history", "new_employee_id", "employee", "may_be_withheld"),
        ("task_contributor", "project_id", "project", "required"),
        ("task_contributor", "task_id", "task", "required"),
        ("task_contributor", "employee_id", "employee", "may_be_withheld"),
        ("task_dependency", "project_id", "project", "required"),
        ("task_dependency", "dependent_task_id", "task", "required"),
        ("task_dependency", "prerequisite_task_id", "task", "required"),
        ("task_workforce_requirement", "project_id", "project", "required"),
        ("task_workforce_requirement", "task_id", "task", "required"),
        ("task_workforce_requirement", "required_position_id", "position", "may_be_withheld"),
        ("task_workforce_requirement", "competency_definition_id", "competency_definition", "external"),
        ("task_workforce_requirement", "authorisation_definition_id", "authorisation_definition", "external"),
    }
    assert declared == expected
    assert len(declared) == len(TASK_REFERENCE_SPECS)
    validate_reference_registry()


def test_reference_extractor_indexes_task_project_and_parent_task_links():
    from camp_replica.reference_validation import extract_entity_reference_links

    company_id, project_id, task_id, child_id = [str(uuid.uuid4()) for _ in range(4)]
    links = extract_entity_reference_links(
        "task_contributor",
        {
            "id": child_id, "company_id": company_id,
            "project_id": project_id, "task_id": task_id,
        },
    )
    assert {(link.target_entity, link.target_id, link.target_path) for link in links} == {
        ("project", project_id, "id"),
        ("task", task_id, "id"),
    }
    assert all(link.target_visibility == "required" for link in links)


def test_task_reference_nullability_matches_delivery_contracts():
    from camp_replica.payload_validation import _NULLABLE_FIELDS
    from camp_replica.reference_registry import TASK_REFERENCE_SPECS

    for spec in TASK_REFERENCE_SPECS:
        assert spec.nullable is (
            spec.source_path in _NULLABLE_FIELDS[spec.source_entity]
        ), (spec.source_entity, spec.source_path)


def test_task_external_reference_targets_are_explained():
    from camp_replica.reference_registry import TASK_REFERENCE_SPECS

    external = [spec for spec in TASK_REFERENCE_SPECS if spec.target_visibility == "external"]
    assert len(external) == 6
    assert all(spec.notes.strip() for spec in external)


def test_employment_history_reference_specs_capture_employee_and_period_links():
    from camp_replica.reference_registry import EMPLOYMENT_REFERENCE_SPECS
    from camp_replica.reference_validation import extract_entity_reference_links

    company_id = str(uuid.uuid4())
    employee_id = str(uuid.uuid4())
    period_id = str(uuid.uuid4())
    period_links = extract_entity_reference_links(
        "employment_period",
        {"id": str(uuid.uuid4()), "company_id": company_id, "employee_id": employee_id},
    )
    event_links = extract_entity_reference_links(
        "employment_status_event",
        {
            "id": str(uuid.uuid4()), "company_id": company_id,
            "employee_id": employee_id, "employment_period_id": period_id,
        },
    )

    assert {(link.target_entity, link.target_id) for link in period_links} == {
        ("employee", employee_id)
    }
    assert {(link.target_entity, link.target_id) for link in event_links} == {
        ("employee", employee_id), ("employment_period", period_id)
    }
    assert all(link.target_visibility == "may_be_withheld" for link in period_links + event_links)
    assert len(EMPLOYMENT_REFERENCE_SPECS) == 3


def test_employment_history_reference_nullability_matches_delivery_contracts():
    from camp_replica.payload_validation import _NULLABLE_FIELDS
    from camp_replica.reference_registry import EMPLOYMENT_REFERENCE_SPECS

    for spec in EMPLOYMENT_REFERENCE_SPECS:
        assert spec.nullable is (
            spec.source_path in _NULLABLE_FIELDS[spec.source_entity]
        ), (spec.source_entity, spec.source_path)

