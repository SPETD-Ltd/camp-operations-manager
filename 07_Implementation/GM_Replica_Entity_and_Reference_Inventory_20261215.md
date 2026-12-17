# GM Replica Entity and Reference Inventory

**Document ID:** GM-REP-REF-001  
**Version:** 0.1  
**Status:** Initial inspection inventory; not an approved enforcement specification  
**Inspection branch:** `fix/gm-sync-event-contracts`  
**Inspection baseline:** `f5665a00914d4b5c054eab6303755da39a9dd7a0`  
**Date:** 15 December 2026

## 1. Purpose

This document records the first structured inspection of the 38 entity types admitted by the GM replica schema and delivery-contract registries. Its purpose is to provide a reliable starting point for a later, explicit reference-integrity specification.

It is deliberately an **inventory, not an instruction to enforce every apparent reference**. A field ending in `_id` may refer to an entity that is not part of the replica, may be nullable, may be redacted or may have visibility semantics. Some entities are delivered as aggregates with nested child rows rather than as separately registered replica entities.

No new local foreign keys or cross-entity rejection rules are authorised by this document.

## 2. Confirmed architecture at inspection

The Replica Engine currently stores approved entities in its generic local entity projection. It already provides:

- Fixed-page snapshot staging and manifest verification.
- Atomic snapshot installation.
- Transactional delta application and journal/cursor updates.
- Company and entity revision continuity checks.
- Exact replay idempotency and tombstones.
- Per-entity schema allowlisting and payload validation.
- SQLCipher-only production opening, with a test-only unencrypted adapter.

The README explicitly identifies domain-specific relational projections and full aggregate-reference validation as outstanding. The local SQLite connection enables foreign-key enforcement, but that does not mean the current generic projection has domain foreign-key constraints.

The backend is the authoritative source for domain relationships. Its PostgreSQL models use company-scoped composite foreign keys in many inventory relationships. Those constraints must inform the local design, but cannot be copied mechanically because replica delivery is aggregate-oriented and the local replica may encounter visibility, tombstone and event-ordering conditions.

## 3. Classification vocabulary

The following labels are used in this inspection:

- **Root candidate:** an independently registered entity that appears to represent a domain record or aggregate header.
- **Nested aggregate child:** a row carried inside a root payload's named array. It is not independently registered in the current replica schema.
- **Reference candidate:** a field whose name or backend model indicates a relationship to another record.
- **Visibility-sensitive:** a reference whose target may be withheld or represented using an explicit visibility marker.
- **External-to-replica:** a reference that may point to a backend entity not currently included in the 40-entity GM projection.
- **Unclassified:** relationship semantics require further inspection of backend models, constraints, serializers, event builders and lifecycle rules.

These labels are provisional and do not define whether a reference is mandatory.

## 4. Registered entity inventory

The current delivery contract contains 40 registered entity types:

| Domain | Registered entities |
|---|---|
| Organisation and workforce | `department`, `employee`, `employment_assignment`, `employment_period`, `employment_status_event`, `position`, `site` |
| Projects and relationships | `project`, `project_department_assignment`, `project_site_assignment`, `project_team_appointment` |
| Reference catalogues | `reference_category`, `reference_item`, `reference_item_version` |
| Inventory and warehouse | `inventory_item`, `inventory_location`, `inventory_reorder_threshold`, `inventory_reorder_alert_acknowledgement`, `inventory_goods_receipt`, `inventory_stock_count`, `inventory_stock_adjustment`, `inventory_container_reclassification`, `inventory_stock_request`, `inventory_stock_reservation`, `inventory_stock_issue`, `inventory_stock_return`, `inventory_stock_transfer`, `inventory_stock_transfer_receipt`, `inventory_stock_transfer_discrepancy`, `inventory_stock_transaction`, `inventory_tool_asset`, `inventory_tool_event`, `inventory_tool_custody_handover`, `inventory_tool_missing_investigation` |
| Task operations | `task`, `task_status_history`, `task_assignment_history`, `task_contributor`, `task_dependency`, `task_workforce_requirement` |

The count is now 40. The schema registry and backend policy registry match at 40/40 entity types after adding `employment_period` and `employment_status_event`.

## 5. Root and nested aggregate structure

The delivery contracts identify these aggregate roots with nested `lines` arrays:

| Aggregate root | Nested child shape |
|---|---|
| `inventory_goods_receipt` | goods receipt lines |
| `inventory_stock_count` | stock count lines |
| `inventory_stock_adjustment` | stock adjustment lines |
| `inventory_container_reclassification` | container reclassification lines |
| `inventory_stock_request` | stock request lines |
| `inventory_stock_return` | stock return lines |
| `inventory_stock_transaction` | stock transaction lines |
| `inventory_stock_transfer` | stock transfer lines |
| `inventory_stock_transfer_receipt` | transfer receipt lines |
| `inventory_stock_transfer_discrepancy` | discrepancy lines |
| `inventory_tool_custody_handover` | custody handover lines |

The child row IDs and line numbers are validated for uniqueness within each nested aggregate by the current payload validator. The latest Replica Engine change added explicit rejection of duplicate nested `id` and `line_number` values.

**Important:** nested children must be treated as first-class domain records for relationship mapping, even though they are transported inside a parent aggregate. Their IDs are used by other records, notably stock transaction lines and tool events.

## 6. First-pass relationship map

This section records reference fields visible in the delivery contracts. It is not yet a complete relational map.

### 6.1 Organisation, workforce and project records

| Entity | Reference fields visible in delivery contract | Initial observations |
|---|---|---|
| `employment_assignment` | `employee_id`, `department_id`, `position_id`, `project_id`, `site_id` | Multiple organisational/project dimensions. Need effective-date and assignment lifecycle rules. |
| `employment_period` | `employee_id` | Permanent employee identity link; separated periods include dates/status facts only in the GM projection. |
| `employment_status_event` | `employee_id`, `employment_period_id` | Immutable lifecycle event linked to its employee and employment period; actor and reason fields are excluded. |
| `project_department_assignment` | `department_id`, `project_id` | Relationship aggregate between project and department. |
| `project_site_assignment` | `project_id`, `site_id` | Relationship aggregate between project and site. |
| `project_team_appointment` | `employee_id`, `project_id` | Project appointment with effective dates and responsibility fields. |
| `task` | `project_id`, `responsible_employee_id`, `plan_revision_id`, `stage_id`, `activity_id`, `project_location_id` | Several references have corresponding visibility marker fields. They must not be treated as ordinary nullable references. |
| `task_status_history` | `project_id`, `task_id` | Child history associated with a task. |
| `task_assignment_history` | `project_id`, `task_id`, `previous_employee_id`, `new_employee_id` | Employee references each have visibility markers. |
| `task_contributor` | `project_id`, `task_id`, `employee_id` | Employee reference has a visibility marker. |
| `task_dependency` | `project_id`, `dependent_task_id`, `prerequisite_task_id` | Both task endpoints must be understood together; endpoint visibility and project boundaries matter. |
| `task_workforce_requirement` | `project_id`, `task_id`, `required_position_id`, `competency_definition_id`, `authorisation_definition_id` | Catalogue references each have visibility markers and independent read permissions. |

The Task visibility design explicitly distinguishes absent optional references from references that exist but are restricted. That distinction must survive local validation and typed projection design.

### 6.2 Reference catalogues

| Entity | Reference fields |
|---|---|
| `reference_item` | `category_id` |
| `reference_item_version` | `category_id`, `item_id`, `parent_item_id` |

The reference catalogue is a shared foundation for controlled values. Version history and parent/child item semantics need inspection before deciding whether local projections should use immediate foreign keys or deferred validation.

### 6.3 Inventory and warehouse

The contract-level inventory references are summarised below. Nested line fields are shown in brackets.

| Entity | Reference fields visible in contract |
|---|---|
| `inventory_location` | `parent_location_id`, `site_id`, `project_id` |
| `inventory_reorder_threshold` | `item_id`, `location_id` |
| `inventory_reorder_alert_acknowledgement` | `alert_id`, `item_id`, `location_id`, `threshold_id` |
| `inventory_goods_receipt` | `location_id`, `received_by_employee_id`, `stock_transaction_id`; lines: `item_id` |
| `inventory_stock_count` | `location_id`, `counted_by_employee_id`, `posted_transaction_id`; lines: `item_id` |
| `inventory_stock_adjustment` | `location_id`, `requested_by_employee_id`, `posted_transaction_id`; lines: `item_id` |
| `inventory_container_reclassification` | `location_id`, `posted_transaction_id`; lines: `item_id` |
| `inventory_stock_request` | `requested_by_employee_id`, `project_id`, `project_location_id`; lines: `item_id` |
| `inventory_stock_reservation` | `item_id`, `location_id`, `project_id`, `request_line_id` |
| `inventory_stock_issue` | `issued_to_employee_id`, `location_id`, `request_id`, `stock_transaction_id` |
| `inventory_stock_return` | `location_id`, `original_issue_id`, `received_by_employee_id`, `returned_by_employee_id`, `stock_transaction_id`; lines: `item_id`, `original_issue_transaction_line_id` |
| `inventory_stock_transfer` | `source_location_id`, `destination_location_id`, `dispatch_transaction_id`, `dispatched_by_employee_id`; lines: `item_id` |
| `inventory_stock_transfer_receipt` | `transfer_id`, `received_by_employee_id`, `stock_transaction_id`; lines: `item_id`, `transfer_line_id` |
| `inventory_stock_transfer_discrepancy` | `transfer_id`, `reported_by_employee_id`; lines: `item_id`, `transfer_line_id` |
| `inventory_stock_transaction` | lines: `item_id`, `from_location_id`, `to_location_id`, `tool_asset_id`, `goods_receipt_line_id`, `stock_request_line_id`, `reservation_id`, `return_line_id`, `transfer_line_id`, `transfer_receipt_line_id`, `stock_count_line_id`, `stock_adjustment_line_id`, `container_reclassification_line_id` |
| `inventory_tool_asset` | `item_id`, `current_custodian_employee_id`, `current_location_id`, `current_project_id` |
| `inventory_tool_event` | `tool_asset_id`, `from_employee_id`, `to_employee_id`, `from_location_id`, `to_location_id`, `project_id`, `stock_transaction_line_id`, `custody_handover_line_id`, `missing_investigation_id` |
| `inventory_tool_custody_handover` | `incoming_employee_id`, `outgoing_employee_id`, `project_id`; lines: `tool_asset_id`, `from_employee_id`, `to_employee_id` |
| `inventory_tool_missing_investigation` | `tool_asset_id`, `project_id`, `last_issue_transaction_line_id`, `last_known_custodian_employee_id`, `found_by_employee_id` |

### 6.4 Inventory relationship observations confirmed from backend models

Inspection of `Backend/app/models/inventory.py` confirms that the PostgreSQL model uses company-scoped composite foreign keys for many important relationships. Examples include:

- Inventory locations to parent locations, sites and projects.
- Stock transaction lines to their parent transaction, item, source/destination locations and optional source-document lines.
- Goods receipt headers to locations, receiving employees and their posted stock transaction; receipt lines to their header and item.
- Stock request headers to requesting employees, projects and project locations; request lines to their header and item.
- Stock count and adjustment records to their location, employee actors, posted transaction and line items.
- Tool assets to their item, current location, current custodian and current project.
- Tool events to their asset, employees, locations, project and relevant stock/custody/investigation records.
- Custody handover lines to their handover, tool asset and employee identities.
- Missing-tool investigations to the asset, project, last issue transaction line, custodian and finder.

The stock transaction line model is especially important. It has composite company-and-item-aware references to source-document lines for goods receipts, stock requests, reservations, returns, transfers, transfer receipts, stock counts, adjustments and container reclassifications. This is stronger than merely checking that a UUID exists: the linked row must belong to the same company and item.

This is a key invariant for the future replica reference registry.

## 7. Why naive local foreign keys are unsafe

A relational local store will eventually be useful, but applying ordinary immediate foreign keys to the current delivery stream could reject valid states.

Potential causes include:

1. **Aggregate transport:** a root and its child lines arrive together, while another aggregate may reference one of those child IDs.
2. **Event ordering:** source and referencing aggregates may be created or updated in different transactions and delivered at different company revisions.
3. **Visibility:** Task and employee/catalogue references may be deliberately redacted or marked restricted.
4. **Tombstones:** a referenced record may be deleted or tombstoned while historical transactions must remain intelligible.
5. **Optional links:** a field may be absent by design, not an integrity defect.
6. **Historical records:** a transaction may refer to a source document that is no longer active but must remain traceable.
7. **Cross-domain ownership:** inventory records can refer to employees, projects, sites and project locations, which are not all inventory-owned entities.
8. **Snapshot completeness:** a valid snapshot must include the approved projection, not every database row in the company. Completeness must be defined against the GM delivery contract, not the whole PostgreSQL schema.

The local engine must not weaken its atomic snapshot install, transactional delta apply, revision continuity, replay idempotency or tombstone guarantees to accommodate relationship checks.

## 8. Required relationship classifications before enforcement

Every candidate reference must eventually receive a declarative entry containing at least:

- Source entity and field (including nested path where applicable).
- Target entity or explicitly named external domain record.
- Whether the source field is required, optional, conditional or visibility-aware.
- Whether the target is expected in the GM replica registry.
- Whether target identity must match company, item, project, site or parent aggregate.
- Whether the reference is historical, current-state or lifecycle-dependent.
- Whether a tombstoned target remains acceptable.
- Whether validation is immediate, aggregate-local, snapshot-wide or deferred until a dependency becomes available.
- Behaviour for missing, null, redacted, restricted and tombstoned targets.
- Relevant backend constraint/model and event producer.
- Positive and negative test cases.

Do not infer mandatory status from a non-nullable field in a payload contract alone. The backend schema, actual serializer and aggregate lifecycle must all agree.

## 9. Proposed implementation sequence

1. Finish extracting all 38 entity policies and serializer behaviour.
2. Inspect all relevant SQLAlchemy model declarations and PostgreSQL constraints, not only the inventory module.
3. Inspect event producers to establish which records are emitted as complete aggregates and which are status/update events.
4. Build a machine-readable reference registry from verified relationships.
5. Add pure validation tests for registry correctness and relationship classification.
6. Add snapshot-level validation only for relationships whose delivery completeness is proven.
7. Add delta-time validation with transaction-aware handling of dependency creation, updates and tombstones.
8. Design typed local projections and foreign keys around the proven registry, preserving generic journal/recovery guarantees.
9. Run focused Replica Engine tests, then full local suites when requested.

## 10. Explicit non-goals for this phase

This document does not:

- Enable Android sync.
- Enable inbound replica writes.
- Change backend database constraints.
- Change delivery permissions or entity visibility.
- Add typed SQLite tables.
- Add local foreign keys.
- Change event producers or delivery serializers.
- Introduce financial or production entities into the GM replica.
- Declare the warehouse model complete.

## 11. Acceptance criteria for the next design revision

The next revision is ready for implementation only when:

- All 38 entity types have been classified.
- Every reference candidate has a verified target or documented external target.
- Nested aggregate child identity and ownership are mapped.
- Company/item/project composite invariants are recorded.
- Visibility and redaction semantics are explicit.
- Event ordering and tombstone behaviour are documented.
- No rule depends on an assumption that every backend record is present in the GM projection.
- The proposed validation strategy has positive, negative, out-of-order, replay and tombstone tests.

Until those criteria are met, the correct action is continued inspection and documentation, not premature enforcement.


## 12. Delivery policy and scope registry cross-check

A second inspection compared the 38 delivery-contract entity names with the backend `SYNC_ENTITY_POLICIES` entries. The policy registry defines a separate read permission and scope resolver kind for each entity. The values below are copied from the current backend policy declarations.

| Entity | Read permission | Scope kind |
|---|---|---|
| `inventory_location` | `inventory.locations.read` | `inventory_location` |
| `inventory_reorder_threshold` | `inventory.alerts.read` | `inventory_reorder_threshold` |
| `inventory_reorder_alert_acknowledgement` | `inventory.alerts.read` | `inventory_reorder_alert_acknowledgement` |
| `inventory_goods_receipt` | `inventory.receipts.read` | `inventory_goods_receipt` |
| `inventory_stock_count` | `inventory.counts.read` | `inventory_stock_count` |
| `inventory_stock_adjustment` | `inventory.adjustments.read` | `inventory_stock_adjustment` |
| `inventory_container_reclassification` | `inventory.containers.read` | `inventory_container_reclassification` |
| `inventory_stock_request` | `inventory.requests.read` | `inventory_stock_request` |
| `inventory_stock_issue` | `inventory.issues.read` | `inventory_stock_issue` |
| `inventory_stock_return` | `inventory.returns.read` | `inventory_stock_return` |
| `inventory_stock_transfer` | `inventory.transfers.read` | `inventory_stock_transfer` |
| `inventory_stock_transfer_receipt` | `inventory.transfers.read` | `inventory_stock_transfer_receipt` |
| `inventory_stock_transfer_discrepancy` | `inventory.transfers.read` | `inventory_stock_transfer_discrepancy` |
| `inventory_stock_reservation` | `inventory.reservations.read` | `inventory_stock_reservation` |
| `inventory_stock_transaction` | `inventory.stock.read` | `inventory_stock_transaction` |
| `inventory_tool_asset` | `inventory.tools.read` | `inventory_tool_asset` |
| `inventory_tool_event` | `inventory.tools.read` | `inventory_tool_event` |
| `inventory_tool_custody_handover` | `inventory.tools.read` | `inventory_tool_custody_handover` |
| `inventory_tool_missing_investigation` | `inventory.tools.read` | `inventory_tool_missing_investigation` |
| `inventory_item` | `inventory.items.read` | `inventory_item` |
| `site` | `sites.read` | `site` |
| `department` | `departments.read` | `department` |
| `position` | `positions.read` | `position` |
| `reference_category` | `reference_data.read` | `reference_category` |
| `reference_item` | `reference_data.read` | `reference_item` |
| `reference_item_version` | `reference_data.read` | `reference_item_version` |
| `project_site_assignment` | `projects.read` | `project_site_assignment` |
| `project_department_assignment` | `projects.read` | `project_department_assignment` |
| `project_team_appointment` | `project_teams.read` | `project_team_appointment` |
| `employment_assignment` | `assignments.read` | `employment_assignment` |
| `employee` | `employees.read` | `employee` |
| `project` | `projects.read` | `project` |
| `task` | `tasks.read` | `task` |
| `task_status_history` | `tasks.read` | `task_status_history` |
| `task_workforce_requirement` | `tasks.read` | `task_workforce_requirement` |
| `task_assignment_history` | `tasks.read` | `task_assignment_history` |
| `task_contributor` | `tasks.read` | `task_contributor` |
| `task_dependency` | `tasks.read` | `task_dependency` |

The registry explicitly sets `android_enabled=False` and `inbound_enabled=False` for the inventory entities, Task entities, and most organisation/reference entities. The `employee` and `project` entries currently inherit dataclass defaults rather than spelling out those flags: `android_enabled=False` and `inbound_enabled=True`. This is recorded as a policy-review item, not interpreted here as evidence that an Android client or GM desktop business-write workflow is enabled. The inbound acceptance route, caller/device restrictions and producer paths must be traced before changing or relying on those defaults.

## 13. Event producer observations

Inspection of `Backend/app/services/sync_events.py` confirms several distinct event shapes:

- Inventory goods receipt, stock count, stock adjustment and container reclassification use a shared control-event helper. Their create payloads are selected from explicit policy create fields; updates are restricted to each policy's update allowlist. The aggregate projection includes nested line arrays where the contract defines them.
- Stock requests, reservations, issues, returns, transfers, transfer receipts and transfer discrepancies have dedicated event producer functions.
- A posted stock transaction is emitted as one complete create aggregate. The producer requires `status == "posted"`, a non-null `posted_at`, and at least one movement line. Lines are loaded in ascending `line_number` order.
- Tool custody changes emit the resulting tool-asset state and a separate append-only tool-event record. The producer verifies the asset exists in the same company before emitting either record.
- Task roots and Task child records have separate event producers. Their reference visibility is handled by the sync delivery serializer rather than inferred from the raw online API DTOs.

These distinctions matter for local validation. A stock transaction aggregate has its lines in one payload, but its source-document references may point to lines nested inside other independently delivered aggregates. The reference validator therefore needs explicit transaction-aware handling for dependencies that may arrive in different events.

## 14. Additional visibility and scope findings

The delivery serializer has explicit visibility-resolution helpers for Task references:

- Task responsible employee IDs are checked through the authorised `employees.read` resolver.
- Plan revision, stage and activity references depend on project-scoped `operational_plans.read`.
- Project-location references depend on project-scoped `project_locations.read` and an assignment check tying the location to the Task's project.
- Assignment-history and contributor employee references are resolved in batches through `employees.read`.
- Workforce-requirement references independently use `positions.read`, `competencies.read` and `authorisations.read`.

The serializer returns explicit visibility states for references that may be absent or restricted. A future replica registry must preserve these semantics exactly. A hidden target must not be misreported as a dangling or corrupt reference.

Tool asset visibility is separately scope-sensitive: current location scope takes precedence when a current location exists; project scope is used when no current location exists but a current project does; company permission scope is used when neither is set. This is another reason not to assume that a GM delivery payload always contains every backend row that exists.

## 15. Open inspection items

1. Trace inbound acceptance for `employee` and `project` because their policies inherit `inbound_enabled=True`.
2. Inspect each `scope_kind` resolver and document its exact record-level filter, especially inventory source-document relationships and tool-event visibility.
3. Verify whether aggregate update payloads replace complete nested arrays or merge/patch them, and record the exact semantics for each inventory aggregate.
4. Trace the company revision ordering of multi-event tool custody changes and the relationship between asset state and append-only tool events.
5. Map every stock transaction source-line reference to its precise target nested aggregate, including company and item equality rules.
6. Confirm how the delivered-entity cache and snapshot scope guarantee complete GM projections across every relationship needed for reference validation.


## 16. Inbound-change policy clarification

The policy inspection found that `employee` and `project` are the only two entries that currently inherit `SyncEntityPolicy.inbound_enabled=True`. Their policies also define explicit domain write permissions:

- `employee`: create requires `employees.create`; update requires `employees.update`; delete is not supported.
- `project`: create, update and delete require `projects.manage`.

All other 36 policies explicitly disable inbound changes. All 38 policies have Android delivery disabled (the two entries that omit the flag inherit the dataclass default `android_enabled=False`).

The distinction between **receiving**, **accepting** and **applying** an inbound change is important:

1. The `POST /sync/devices/{device_id}/changes` route authenticates the registered device and submitting user, validates the payload against the entity policy, and stores a `SyncChange` with status `received`. It does not directly mutate the employee or project row in that route.
2. `record_sync_outbox_event` contains an atomic acceptance mechanism for a source change. It requires the source change to match the company, device, entity, entity ID, operation, actor, timestamp and submitted payload. It also requires the source change still to be `received`.
3. When the acceptance helper appends the matching outbox event, it marks the source change `accepted` in the same transaction. `record_sync_conflict` can instead preserve a received change as an open conflict.
4. Repository search during this inspection found the acceptance/conflict helper definitions but no business API call sites passing `source_change_id` or invoking `record_sync_conflict`. Therefore, a complete active client-side business-write/acceptance workflow has not been established by this inspection.

This is not a reason to change the policy defaults immediately. It is a requirement to keep the future GM replica contract precise: inbound transport receipt is not authority to apply arbitrary changes, and any eventual acceptance path must use the same domain services, permission checks, business invariants and transaction as an ordinary online write.

Before GM desktop client implementation, explicitly decide whether employee/project inbound capability is still intended, identify its intended caller and workflow, and either implement and test that full vertical path or disable the capability until it exists. Do not generalise inbound writes to the other 36 entities as part of typed local projection work.


## 17. Cross-domain targets and external-to-replica references

The backend model inspection confirms that not every target of a delivered reference is itself one of the 38 registered replica entity types. This is expected in the current projection design and must be represented explicitly in the eventual reference registry.

| Source reference | Backend target | In current 40-entity registry? | Handling observation |
|---|---|---:|---|
| Task `plan_revision_id` | `OperationalPlanRevision` | No | Task projection carries `plan_revision_visibility`; target requires operational-plan scope. |
| Task `stage_id` | `OperationalWorkStage` | No | Carries `stage_visibility`; target is project/revision-bound. |
| Task `activity_id` | `OperationalActivity` | No | Carries `activity_visibility`; backend FK also binds project and plan revision, and may bind stage. |
| Task `project_location_id` | `ProjectLocation` | No | Carries `project_location_visibility`; visibility also checks the location's assignment to the Task's project. |
| Workforce requirement `competency_definition_id` | `CompetencyDefinition` | No | Carries `competency_visibility`; separately permissioned catalogue target. |
| Workforce requirement `authorisation_definition_id` | `AuthorisationDefinition` | No | Carries `authorisation_visibility`; separately permissioned catalogue target. |
| Reorder alert acknowledgement `alert_id` | `InventoryReorderAlert` | No | Alert acknowledgement is registered, but the alert root itself is not in the 40-entity registry. Needs lifecycle/identity inspection. |

By contrast, `required_position_id` points to the registered `position` entity. Task `project_id` and employee references point to registered `project` and `employee` entities, subject to their visibility and delivery rules.

The absence of an external target from the replica must not automatically be treated as corruption. For visibility-sensitive references, the delivery contract's explicit state is authoritative. For non-visibility external references, the reference registry must define whether the target is intentionally not replicated, represented by a stable opaque identifier, or must be added to the approved projection in a future schema version.

## 18. Verified composite invariants from operational models

The following constraints were confirmed in the inspected SQLAlchemy model declarations:

### Task aggregate

- Task root is company-bound to its project.
- Optional plan revision is bound to the same company and project.
- Optional stage is bound to the same company, project and plan revision.
- Optional activity is bound to the same company, project and plan revision; an additional constraint binds activity to the same stage when a stage is supplied.
- Optional project location and responsible employee are company-bound.
- Task status history, assignment history, contributors, dependencies and workforce requirements bind back to the Task using the same company and project.
- Task dependency endpoints are independently constrained to Tasks in the same company and project.
- Assignment-history employee references and contributor employee references are company-bound.
- Workforce requirement position, competency and authorisation references are company-bound.

### Reference catalogue

- A reference item belongs to a category in the same company.
- A reference item version belongs to an item in the same company and category.
- An optional parent item for a version must belong to that same company and category.
- This is stronger than checking that the category and item UUIDs independently exist.

### Project relationships and locations

- Project/site and project/department relationship rows bind both endpoints to the same company.
- Project team appointments bind the project and employee to the same company.
- Project locations bind their site to the same company.
- Project-location assignments bind project and location to the same company.

These composite constraints should be represented in the eventual declarative registry as multi-part invariants, not reduced to independent UUID existence checks.

## 19. Consequences for the typed replica design

The current 40-entity projection is not a complete mirror of every relational table in PostgreSQL. It is an intentionally approved operational projection.

Therefore the future local schema should distinguish at least three kinds of relationship:

1. **Replicated target:** the target is a registered entity and its delivery lifecycle is represented locally.
2. **Nested aggregate target:** the target is a child row inside another registered aggregate, such as a stock transaction line or receipt line.
3. **External/visibility-aware target:** the backend target exists outside the current replica projection, and the delivered contract either carries an explicit visibility state or deliberately retains only its identifier.

The local implementation may use relational constraints for the first two categories where ordering and lifecycle semantics are proven. The third category needs an explicit projection/reference strategy and must not be given a misleading ordinary foreign key to a table that does not exist locally.


## 20. Inventory model constraint coverage and projection boundary

A structured extraction of `Backend/app/models/inventory.py` identified **151 SQLAlchemy `ForeignKeyConstraint` declarations** across the inventory model module. This includes both business references and actor/audit references. The local replica must not attempt to reproduce all 151 as business foreign keys because many actor references target `company_memberships`, and those actor identities are intentionally excluded from the approved delivery payloads.

The inventory source module also contains backend tables that are not among the 38 registered replica entity types, including:

- `InventoryReorderAlert`
- `InventoryReorderAlertEvent`
- `InventoryToolMissingInvestigationNote`

Their existence must not be confused with an approved replica entity. The reorder alert acknowledgement's `alert_id` target is therefore a known external-to-replica relationship at the current contract version.

### 20.1 Nested child relationships that need composite local identity

The following child aggregates are delivered nested inside their parent. Their backend rows have independent IDs and company-scoped parent/item constraints:

| Nested child | Parent reference | Item reference | Other important reference |
|---|---|---|---|
| Goods receipt line | `goods_receipt_id` | `item_id` | Parent receipt and item must be in the same company. |
| Stock count line | `count_id` | `item_id` | Parent count and item must be in the same company. |
| Stock request line | `request_id` | `item_id` | Parent request and item must be in the same company. |
| Stock return line | `return_id` | `item_id` | Parent return and item must be in the same company. |
| Stock transfer line | `transfer_id` | `item_id` | Parent transfer and item must be in the same company. |
| Transfer receipt line | `receipt_id` | Included in composite source link | `transfer_line_id + company_id + item_id` must match the exact dispatched transfer line. |
| Stock adjustment line | `adjustment_id` | `item_id` | Parent adjustment and item must be in the same company. |
| Container reclassification line | `reclassification_id` | `item_id` | Parent reclassification and item must be in the same company. |
| Transfer discrepancy line | `discrepancy_id` | Included in composite source link | `transfer_line_id + company_id + item_id` must match the exact transfer line. |
| Custody handover line | `handover_id` | N/A | Also references the exact tool asset and from/to employees. |
| Stock transaction line | `transaction_id` | `item_id` | Also carries optional source-document links listed below. |

### 20.2 Stock transaction line source-document integrity

The PostgreSQL stock transaction line model enforces these company-and-item composite relationships:

| Transaction line field | Referenced record | Additional equality requirement |
|---|---|---|
| `goods_receipt_line_id` | Goods receipt line | Same company and item |
| `stock_request_line_id` | Stock request line | Same company and item |
| `reservation_id` | Stock reservation | Same company and item |
| `return_line_id` | Stock return line | Same company and item |
| `transfer_line_id` | Stock transfer line | Same company and item |
| `transfer_receipt_line_id` | Transfer receipt line | Same company and item |
| `stock_count_line_id` | Stock count line | Same company and item |
| `stock_adjustment_line_id` | Stock adjustment line | Same company and item |
| `container_reclassification_line_id` | Container reclassification line | Same company and item |

In addition, each stock transaction line is constrained to its parent transaction, item, optional tool asset and optional source/destination locations in the same company.

These links are not interchangeable. For example, a transaction line for a particular item cannot point to a receipt line for another item merely because both records exist in the same company. The local reference validator must preserve this exact matching rule.

### 20.3 Historical references and actor identity

The backend inventory schema has many additional actor links to company memberships (created by, reviewed by, posted by, acknowledged by, cancelled by, resolved by and similar). The GM delivery contracts deliberately omit these membership/user actor fields.

Therefore:

- Do not add actor UUIDs to local operational payloads to make foreign-key enforcement easier.
- Do not require a local company-membership table merely to mirror backend audit constraints.
- Preserve the operational employee references that are explicitly included in delivery contracts.
- Keep server-side audit attribution authoritative for actions performed on the server.
- If future desktop-created actions need actor attribution, design that as a separate authenticated identity/command contract, not by copying hidden backend membership fields into the replica projection.

## 21. Warehouse integrity design implications

The warehouse domain should eventually use three connected but distinct identity layers:

1. **Stable item identity:** one item record per real stock identity, shared across camps and projects.
2. **Physical location identity:** hierarchical location IDs, with company-safe parent/site/project relationships.
3. **Movement/source identity:** immutable transaction and source-document line IDs, retaining exact item and company linkage.

The local relational model should support human-readable warehouse references for the interface, but those display codes must not replace UUID identity or exact line-level relationships.

A stock balance is a derived result of accepted movements and applicable state rules. It is not an independent editable quantity that can be silently overwritten. A correction must retain its count/adjustment source and resulting movement history.

These are architectural requirements for the future warehouse client and replica projection. This document does not yet specify the final human-readable code format, barcode strategy, bin-label scheme or storekeeper screen workflow.


## 22. Aggregate create and update semantics

Inspection of the inventory projection modules, event producers and the local delta applier establishes the following current contract pattern:

### 22.1 Create events

A create event is captured as the full safe delivery projection from the stored backend record inside the caller's transaction. For inventory aggregate roots, that includes the complete approved nested child array, ordered deterministically by the relevant domain key.

Examples:
- Goods receipt, stock count, adjustment and container reclassification lines are sorted by `line_number`.
- Stock request lines are sorted by `line_number`.
- Stock return lines are sorted by `original_issue_transaction_line_id` and then stable line ID.
- Transfer lines are sorted by `line_number`.
- Transfer receipt lines are sorted by `transfer_line_id`.
- Transfer discrepancy lines are sorted by `line_number`.
- Custody handover lines are sorted by `asset_tag`.
- Posted stock transaction lines are sorted by `line_number`.

### 22.2 Update events

Inventory updates are allowlisted field patches, not full replacement entity payloads. The local Replica Engine merges update fields into the existing entity projection. When an update includes a nested `lines` field, the server projection builders produce the complete current array for that aggregate; the array is therefore a whole-field replacement, not a per-line patch.

Current API call-site inspection found examples such as:
- Goods receipt posting updates status, linked stock transaction ID and posting timestamps.
- Stock request submission updates status.
- Stock count and adjustment cancellation update status and timestamps.
- Transfer dispatch updates status, dispatch time/actor and linked dispatch transaction.
- Tool custody events publish the resulting asset-state patch plus a separate append-only tool event.

The policy allows line-array updates for stock counts and stock requests, but the exact set of current call sites that can change those lines still requires a complete mutation-coverage pass. Do not infer that a field is actively mutated merely because it appears in `update_fields`.

### 22.3 Implications for local apply

The future typed projection layer must preserve these semantics:

- Root create installs the complete validated aggregate and all its nested rows atomically.
- A scalar update changes only the allowlisted root fields.
- A nested array update replaces that aggregate's complete child set atomically, after validating child identity uniqueness and all parent/item/source links.
- A child removed from a replacement array must not silently disappear from historical movement records. The backend mutation rules and append-only/audit constraints must be checked before allowing child deletion or replacement.
- Delta application, journal insertion and cursor advancement remain one SQLite transaction.
- Replaying the same event must remain idempotent; a changed replay must remain a hard integrity failure.

The current local JSON merge behaviour is compatible with whole-field nested-array replacement, but it does not yet enforce child-row relational integrity. That is a later implementation stage.


## 23. Record-scope resolver behaviour

The policy's `scope_kind` is not merely a label. The backend implements a concrete SQL query for each kind in `build_sync_entity_scope_statement`. The following behaviours were confirmed from that resolver.

### 23.1 Inventory scope

- **Items:** company-wide catalogue records, gated by the relevant item-read permission.
- **Locations:** company, exact-site or exact-project grants. A site/project grant applies only when the location carries the matching site/project reference.
- **Stock transactions:** only posted transactions are delivered. The caller must also have item-read permission. A transaction is delivered only if it has movement lines and every non-null source and destination location endpoint is within the caller's stock-read scope. A transaction with any hidden endpoint is withheld as a whole; individual lines are not filtered out.
- **Goods receipts, counts, adjustments and container reclassifications:** filtered by the visibility of their location; nested lines are loaded with the parent aggregate.
- **Stock issues and returns:** filtered by their location; return lines are loaded with the parent.
- **Stock requests:** project-scoped when a project is assigned; company-scope grant when no project is assigned.
- **Reservations and reorder thresholds:** filtered by their location.
- **Reorder alert acknowledgements:** resolved through the underlying alert and filtered by the alert's location. The alert itself remains outside the 40-entity replica registry.
- **Transfers:** both source and destination locations must be visible. The entire transfer aggregate is withheld if either endpoint is outside scope.
- **Transfer receipts and discrepancies:** resolved through the parent transfer; both original transfer endpoints must be visible.
- **Tool assets:** current physical location scope takes precedence; when no location exists, current project scope is used; when neither exists, company permission scope is required.
- **Tool events:** visible only when the associated current tool asset is visible under the same asset-scope rule.
- **Custody handovers and missing-tool investigations:** project-scoped.

These all-or-nothing rules are critical. A local replica cannot infer that a missing source or destination record is corrupt if the backend's current scope resolver intentionally withheld the entire parent aggregate.

### 23.2 Organisation, employee and project scope

- **Sites, departments, positions and reference catalogue records:** company-level domain permission, then same-company filtering.
- **Employment assignments:** require a company-level `assignments.read` grant and then apply the saved assignment's site/department/project scope. The employee's assignment history must not be flattened into a single current project.
- **Project/site assignments, project/department assignments and project team appointments:** project-scoped through the relevant project permission.
- **Employees:** a company-level `employees.read` grant is sufficient. Otherwise, the employee must have at least one active effective-dated assignment and every active assignment must be covered by one of the caller's applicable site, department or project grants. An uncovered active assignment prevents employee delivery. This is intentionally conservative.
- **Projects:** only active projects are included in the project-register scope, subject to project grants.
- **Tasks:** task roots use project-scoped `tasks.read` and may remain visible on inactive projects. Task child entities are joined to their parent Task using matching Task ID, company ID and project ID, then constrained to the same authorised project scope. Dependency records join both endpoint Tasks.

### 23.3 Implications for completeness and references

A GM full-replica entitlement is not a licence to bypass the entity's domain resolver. The full snapshot must satisfy the explicit GM entitlement checks while still using the registered entity projection and serializer rules.

The relationship validator must distinguish:
- a genuinely missing required target inside a complete approved GM projection;
- a target intentionally outside the 40-entity projection;
- a reference redacted by explicit visibility state;
- a parent aggregate withheld because one or more of its physical endpoints are outside the current resolver scope.

For warehouse transactions and transfers, the backend currently uses all-or-nothing parent delivery specifically to avoid leaking partial movements. The local store must preserve that property rather than accepting a subset of a movement aggregate.


## 24. Delivery-payload nullability is not the same as database optionality

The Replica Engine's `payload_validation.py` maintains entity-specific nullability rules derived from the backend delivery serializers. For a complete payload, fields not listed as nullable must be present and non-null. This is useful evidence about the delivered contract, but it is not by itself proof of the backend column's nullability or the relationship's lifecycle semantics.

The following reference fields are nullable in the current complete delivery payload contract:

| Entity | Nullable reference fields |
|---|---|
| `employment_assignment` | `department_id`, `project_id` |
| `inventory_location` | `parent_location_id`, `site_id`, `project_id` |
| `inventory_goods_receipt` | `stock_transaction_id` |
| `inventory_stock_count` | `posted_transaction_id` |
| `inventory_stock_adjustment` | `posted_transaction_id` |
| `inventory_container_reclassification` | `posted_transaction_id` |
| `inventory_stock_request` | `project_id`, `project_location_id` |
| `inventory_stock_reservation` | `project_id` |
| `inventory_stock_transfer` | `dispatch_transaction_id`, `dispatched_by_employee_id` |
| `inventory_tool_asset` | `current_custodian_employee_id`, `current_location_id`, `current_project_id` |
| `inventory_tool_event` | `custody_handover_line_id`, `from_employee_id`, `from_location_id`, `missing_investigation_id`, `project_id`, `stock_transaction_line_id`, `to_employee_id`, `to_location_id` |
| `inventory_tool_missing_investigation` | `found_by_employee_id` |
| `reference_item_version` | `parent_item_id` |
| `task` | `activity_id`, `plan_revision_id`, `project_location_id`, `responsible_employee_id`, `stage_id` |
| `task_assignment_history` | `new_employee_id`, `previous_employee_id` |
| `task_contributor` | `employee_id` |
| `task_workforce_requirement` | `authorisation_definition_id`, `competency_definition_id`, `required_position_id` |

Nested stock transaction line references are also nullable by contract: source/destination locations, tool asset, and each optional source-document line/reservation link. Goods receipt `quantity_expected` and stock request `quantity_approved` are nullable nested scalar values.

For Task references, nullability must always be interpreted together with the paired visibility marker. `none` means the optional reference is absent; `restricted` means the reference exists but its identity is not delivered; `visible` carries a UUID. Task contributor references use the current contract's `visible` / `restricted` marker states.

For inventory, a nullable field may represent a legitimate lifecycle state, such as an unposted source document without a linked stock transaction, an unassigned stock request, or a tool asset not currently assigned to a location, project or custodian. These cases must be checked against the backend model and service lifecycle before the reference registry labels them optional or conditional.

The reference registry must therefore record two separate properties:
1. **Payload nullability:** whether the delivered field may be null under the current schema version.
2. **Domain relationship rule:** whether null is valid at every lifecycle stage, only at particular stages, or only for particular movement/event types.

Do not use a single `required: true/false` flag to collapse those distinct questions.


## 25. Reorder alert acknowledgement is a deliberate projection exception

The reorder-alert projection builder documents that automatic alert detection is derived locally. The replica receives the threshold configuration and a separate acknowledgement event projection, not the backend `InventoryReorderAlert` root or its full event history.

The acknowledgement projection contains:
- Its own event ID and company ID.
- The backend alert ID.
- Threshold, item and location IDs.
- Event type and occurrence time.
- Available quantity and minimum quantity at acknowledgement.

The scope resolver joins the acknowledgement event to the backend alert and checks the alert's current location visibility before delivery.

This confirms that `alert_id` is intentionally an external-to-replica reference under the current 40-entity contract, not a missing entity that should automatically be added to the local database. The local design should treat the alert as a derived operational view from item/location balances and thresholds, while preserving the acknowledgement event and its opaque backend alert-cycle identity. Whether a local acknowledgement should suppress an alert until a new threshold cycle begins must be specified against the warehouse alert lifecycle before implementation.


## 26. First domain-validator implementation slice

A first implementation slice has now been added to the Replica Engine for the posted stock transaction aggregate. It mirrors the backend model's declared transaction and line checks:

- Only posted transaction projections are accepted; the scope resolver and event producer both deliver posted transactions only.
- Transaction type and movement type are restricted to the backend's enumerated values.
- At least one movement line is required.
- Line number and quantity must be positive; units must be non-empty.
- Stock condition and container-state values are restricted to the backend's allowed values.
- Each movement type must have the correct source/destination location shape.
- Container reclassification must use the same location and different non-null container states.
- Return movements must link to a return line; transfer source-line links must match the correct issue/receipt movement types.
- Count, adjustment and container-reclassification source links are restricted to their allowed movement types; count and adjustment source links cannot both be set.
- Individually tracked tool movements must have quantity one.
- Tool asset and selected source-line references cannot be duplicated within one transaction aggregate.

The same model-to-validator comparison found nullable `container_state` fields that were not represented in the Replica Engine's nullable policy. The policy has been corrected for reorder thresholds, stock reservations, and the relevant nested inventory line aggregates, including stock transaction from/to container states. This matters because the backend serializers intentionally emit null for those optional states.

These checks mirror declared backend constraints; they do not yet resolve referenced item/location/source-line IDs across aggregates. Cross-aggregate identity validation remains a separate stage.

**Validation status:** Code and regression tests have been committed, but this new validator slice has not yet been run locally. Do not treat it as verified until the focused Replica Engine test file and then the full suite pass.

## 13. Verified stock-transaction movement reference registry

**Inspection status:** First declarative registry slice created. Enforcement is deliberately deferred.

The Replica Engine now contains `camp_replica/reference_registry.py` with a typed, immutable declaration for each of the 13 reference fields carried by `inventory_stock_transaction.lines[]`. The registry is tested for duplicate declarations, supported scope-key vocabulary, and complete coverage of the movement-line reference fields.

| Movement-line field | Target in replica | Backend identity constraint |
|---|---|---|
| `item_id` | `inventory_item.id` | Same company |
| `from_location_id` | `inventory_location.id` | Same company |
| `to_location_id` | `inventory_location.id` | Same company |
| `tool_asset_id` | `inventory_tool_asset.id` | Same company and item (trigger-enforced for exact-tool issue/return) |
| `goods_receipt_line_id` | `inventory_goods_receipt.lines[].id` | Same company and item |
| `stock_request_line_id` | `inventory_stock_request.lines[].id` | Same company and item |
| `reservation_id` | `inventory_stock_reservation.id` | Same company and item |
| `return_line_id` | `inventory_stock_return.lines[].id` | Same company and item |
| `transfer_line_id` | `inventory_stock_transfer.lines[].id` | Same company and item |
| `transfer_receipt_line_id` | `inventory_stock_transfer_receipt.lines[].id` | Same company and item |
| `stock_count_line_id` | `inventory_stock_count.lines[].id` | Same company and item |
| `stock_adjustment_line_id` | `inventory_stock_adjustment.lines[].id` | Same company and item |
| `container_reclassification_line_id` | `inventory_container_reclassification.lines[].id` | Same company and item |

The backend model declares company-scoped foreign keys for item, locations and tool asset. It declares composite company-and-item foreign keys for the nine source-document/reservation links. A deeper migration-trigger inspection established that exact-tool issue/return movements additionally require the tool asset's item to match the movement line's item. The registry therefore records the tool-asset relationship as company-and-item at the domain-invariant level, while retaining the distinction that the composite item check comes from a database trigger rather than the declared FK.

### Reverse aggregate links confirmed in this pass

The backend model and posting paths also establish reverse links from source-document roots to stock transaction roots:

- Goods receipt: `stock_transaction_id`.
- Stock count: `posted_transaction_id`.
- Stock adjustment: `posted_transaction_id`.
- Container reclassification: `posted_transaction_id`.
- Stock issue: `stock_transaction_id`.
- Stock return: `stock_transaction_id`.
- Stock transfer: `dispatch_transaction_id`.
- Stock transfer receipt: `stock_transaction_id`.

These are company-scoped links to `inventory_stock_transaction.id`. Their lifecycle meaning differs: some are optional before posting, while posted/dispatch states require the corresponding transaction evidence. They must be represented as conditional lifecycle references, not universally required fields.

### Event-ordering consequence

A source document and its posted stock transaction are distinct aggregate events. Posting code links the records as part of the same database operation, but the replica receives an ordered outbox stream and applies one event at a time. A reference validator must therefore distinguish:

1. A reference that is malformed or points to an incompatible known target.
2. A reference whose target event has not yet been applied in the current delta batch.
3. A reference whose target is legitimately outside the delivered projection.
4. A reference to a target already represented by a tombstone.

The current registry describes relationship identity only. It does not yet reject missing targets during individual event application. Snapshot-wide validation and transaction-aware delta validation remain separate design tasks.

**Implementation files:** `07_Implementation/Replica_Engine/camp_replica/reference_registry.py`; `07_Implementation/Replica_Engine/tests/test_reference_registry.py`.

**Explicit limitation:** The new tests validate registry declaration integrity, not live cross-aggregate existence. No local foreign keys, snapshot rejection rules, delta rejection rules, backend constraints, permissions or production settings were changed.

### Verified posting-event order and deferred-reference case

A targeted inspection of `Backend/app/services/sync_events.py` and the eight stock-posting paths in `Backend/app/api/inventory.py` confirms that the posted stock transaction is emitted as one complete aggregate. The source-document aggregate is separately emitted or updated in the same database transaction.

One important ordering exception is now proven:

- Transfer receipt posting creates the receipt lines and stock transaction lines in one database transaction.
- The API records the `inventory_stock_transaction` event first.
- It then records the `inventory_stock_transfer_receipt` aggregate event.
- Each stock transaction receipt movement can therefore reference a `transfer_receipt_line_id` whose parent aggregate has not yet appeared in the replica event stream.

This is not corrupt backend data. It is a valid forward reference caused by event ordering. A validator that rejects every missing target immediately during each event application would reject this legitimate posting.

The safe design must preserve the current atomic event/journal/cursor transaction while supporting deferred resolution. Candidate approaches are:
- Keep unresolved reference obligations in a durable local pending-reference table and resolve them when the target aggregate arrives.
- Validate all references against the complete installed snapshot before declaring the baseline ready.
- Treat a still-unresolved reference at a defined recovery/consistency boundary as an integrity fault only when the target is expected and not intentionally withheld.

Do not simply skip the reference, silently null it, reorder server events, or weaken revision continuity. The durable pending-reference approach needs careful tombstone, visibility, restart and batch-splitting semantics before implementation.

### Broader inventory-root and tool relationship map

The declarative registry has now been expanded beyond stock transaction lines to cover the current inventory root families and their nested children. The combined registry contains **94 distinct source-field declarations** across the 19 inventory entity families (including the stock-transaction and reverse-posting references).

Coverage includes:
- Location parent, site and project links.
- Reorder threshold item/location links and acknowledgement references.
- Goods receipt, stock count, adjustment and container reclassification header/location/actor/item links.
- Stock request employee/project/project-location/item links.
- Reservation request-line/item/location/project links.
- Issue and return links to request, issue, employee, location and transaction aggregates.
- Transfer, transfer receipt and discrepancy parent, location, employee and nested line links.
- Tool asset item/location/custodian/project links.
- Tool event links to assets, employees, locations, projects, stock movement lines, custody-handover lines and missing investigations.
- Custody handover project/employee/asset relationships.
- Missing-tool investigation asset/project/employee/stock movement relationships.
- Stock-return child links to the exact original posted issue movement, with same-company/item and lifecycle/quantity checks supplied by a database trigger.

Two targets are explicitly marked external to the current 40-entity replica registry:
- `project_location`, referenced by `inventory_stock_request.project_location_id`.
- `inventory_reorder_alert`, referenced by append-only alert acknowledgement events. The alert root/event tables are locally derived/backend-owned and are not independently delivered; acknowledgement records retain the external alert-cycle identity.

All 94 registry entries now carry explicit `nullable=True` or `nullable=False` metadata reconciled against the Replica Engine's entity-level and nested-line delivery nullability declarations. A regression test compares every registry source path against `_NULLABLE_FIELDS` and `_NULLABLE_NESTED_FIELDS`, so future serializer-nullability changes cannot silently leave the relationship map stale.

This expanded map remains declarative. It does not prove every business-level invariant, and it does not yet validate live target existence, parent ownership, item equality beyond confirmed composite constraints, lifecycle status, or tombstone compatibility. Several tool workflow links still require trigger/service-level inspection because their semantics are not all represented by simple ORM foreign keys. The original issue transaction-line link on a return line has now been inspected and is recorded with its trigger-enforced company/item and posted-issue constraints.

### Trigger-level relationship verification correction

A deeper inspection of the PostgreSQL trigger `campops_block_anonymous_individual_tool_movement` corrected the initial FK-only interpretation of `tool_asset_id`: for exact-tool issue and return movements, the trigger loads the asset by ID/company and rejects it unless its `item_id` equals the movement line's `item_id`. The registry now records this as a company-and-item domain invariant, while documenting that it is trigger-enforced rather than a composite FK.

The same trigger review confirmed that a return line's `original_issue_transaction_line_id` is not protected by a simple declared FK, but its database trigger verifies the target movement belongs to the same company and item, is an issue movement under the linked original issue, is posted, has a matching unit, and has sufficient outstanding quantity. This nested reference is now included in the registry as a trigger-verified company-and-item relationship.

### Tool workflow trigger relationships inspected

Additional trigger review covered the source identity of tool events and missing-tool investigations:

- Issued/returned tool events must point to a stock transaction movement line that identifies the same tool asset and matches the posted issue/return lifecycle.
- Handed-over events must point to a custody-handover child line for the same asset and an acknowledged handover.
- Missing-reported/recovered/confirmed-lost events must point to the matching investigation for the same tool asset and case lifecycle.
- Custody-handover child lines are checked against their parent header's outgoing/incoming employees and the asset's current project/custodian state.
- A missing-tool investigation must snapshot the asset's current issued project/custodian and the latest verified issue event's stock transaction line.

These invariants are recorded as notes on the corresponding registry entries. They are more specific than the declared company-scoped foreign keys and must not be mistaken for simple target-existence checks. The combined registry now contains **94** unique declarations after adding the trigger-verified return-line original-issue reference.

### Target availability classification for future validation

Each of the 94 registry entries now has a target-availability classification:

- `required` (51 entries): the GM snapshot contract should contain the target because the required company-wide entitlement or the same delivery scope guarantees it. A missing target is a candidate integrity fault, subject to event ordering.
- `may_be_withheld` (41 entries): the target has an independent permission or scope resolver. A source record can be visible while its target projection is legitimately absent. Examples include location records under `inventory.locations.read` when a stock movement is visible under `inventory.stock.read`, and source documents governed by separate receipts/counts/returns/transfers permissions.
- `external` (2 entries): the target is intentionally outside the 40-entity projection (`project_location` and `inventory_reorder_alert`).

This classification is intentionally separate from field nullability and company/item identity. A non-null reference may still be withheld by policy. The two external references must not be treated as missing replica rows. Required-target validation must also account for the known transfer-receipt forward event reference before it can run during delta application.

The classifications are conservative and are derived from the current GM snapshot builder, per-entity delivery gates, required company-wide GM reference grants, and the inventory scope resolvers. They must be rechecked whenever a policy's read permission, scope resolver, or GM entitlement contract changes.

## 14. Durable local cross-aggregate reference index

**Status:** Implemented in the Replica Engine; focused and full local regression suites passed (151 tests each).

The reference registry is now consumed by two database-independent extraction/validation helpers and a durable SQLite reference index.

### Stored structures

- `replica_reference_targets` indexes each referenced aggregate root ID and each referenced nested `lines[].id`, retaining target entity type, target path, owning aggregate root, company ID and item ID where present.
- `replica_reference_links` records source aggregate/child identity, source field, target entity/ID/path, company/item identity expectation, scope key, target-availability classification and resolution status.
- Statuses are `resolved`, `pending` and `external`. Pending means the target is not currently available in the replica because it may be scope-withheld or may arrive in a later event. External is deliberately not looked up.

### Snapshot behaviour

Snapshot installation builds the target index in a first pass and validates source links in a second pass. Manifest ordering therefore does not affect relationship resolution.

- Missing `required` targets fail snapshot installation.
- Available targets are checked for company identity and, where declared, item identity.
- Missing `may_be_withheld` targets are durably recorded as pending.
- External targets are recorded without requiring a local target row.
- Duplicate nested target IDs across aggregates are rejected.

### Delta behaviour

Reference-index changes occur inside the same local transaction as the entity projection mutation, event journal insertion and company cursor advancement.

- Source updates replace their outbound reference rows.
- Target creates/updates populate root and nested target IDs, validate any pending inbound links, and resolve them when the target becomes available.
- A company/item mismatch rejects the event and rolls back the entity mutation, journal and cursor together.
- A target with resolved inbound references cannot be removed or tombstoned. A tombstone cannot leave a pending reference silently unresolved.
- Pending/resolved/external counts are available through `ReplicaStore.reference_status_counts()`.

The store also now checks that every complete snapshot payload and every resulting delta entity payload belongs to the active replica company. This closes a local cross-company payload-integrity gap at both ingestion boundaries.

### Explicit validation boundary

The current durable index verifies target entity/path, company identity and same-item identity where the registry declares it. It does **not** yet encode every cross-field database-trigger invariant, such as same-tool-asset linkage across tool events, parent aggregate identity for every posting line, return lifecycle/unit/quantity rules, or full custody-state consistency. Those remain separately documented business-integrity checks and must not be assumed merely because a reference row is marked resolved.

The pending state is intentionally conservative: a target that remains unavailable may be withheld by its independent permission/scope policy. It is not automatically treated as corrupt, and it is not silently nulled.

**Implementation files:**
- `camp_replica/reference_registry.py`
- `camp_replica/reference_validation.py`
- `camp_replica/reference_index.py`
- `camp_replica/store.py`
- `tests/test_reference_registry.py`
- `tests/test_reference_validation.py`
- `tests/test_reference_index.py`
- `tests/test_store.py`

The new local SQLite tables are created idempotently during store initialisation; no backend migration or production database change is involved. Tests have been added for manifest-order independence, required-target rejection, pending resolution across a later delta, company/item mismatch, external references, duplicate nested IDs, target removal/tombstones, and atomic rollback. These tests passed in the user's local environment on 15 December 2026: 151 focused tests and 151 total Replica Engine tests.

### Local-store upgrade and recovery behaviour

**Implemented; local verification pending.** The store now uses SQLite PRAGMA user_version as its local schema-version marker (current version: 1). On opening a version-0 store, it transactionally rebuilds both reference tables from all active, non-tombstoned entity projections before the store can be used.

- Rebuild is deterministic and independent of projection row order.
- Existing tombstones are excluded because they are not active targets or sources.
- The target/link rebuild and schema-version update occur in one BEGIN IMMEDIATE transaction. A failure rolls back both the derived indexes and the version marker.
- Invalid stored JSON, malformed reference projections, or a missing required target fail the open operation closed. The error directs the client to obtain a fresh complete snapshot before delta sync resumes.
- A database whose local schema version is newer than the client supports is rejected rather than downgraded.
- New empty stores are initialised through the same versioned path.

Regression tests cover successful rebuild from a pre-index database and rollback/fail-closed behaviour when a legacy projection cannot satisfy a required reference. These tests still require local execution.

This replaces the previous unimplemented release gate. Production delta sync must nevertheless remain disabled until the new migration tests pass locally and the remaining cross-field invariants are implemented and verified.

## 15. Source-backed cross-field trigger invariant matrix

**Status:** Deterministic stock-request/reservation/issue, stock-return, transfer dispatch/receipt/discrepancy/confirmed-loss, and tool-custody source-link enforcement implemented in the local Replica Engine. Aggregate history totals and backend-only actor/state checks remain out of scope. This section distinguishes invariants that can be reconstructed from the 40-entity replica from checks that depend on backend-only identities, global ledger history or transaction-time state.

### 15.1 Stock issue and reservation workflows

Backend trigger inspection confirms:

- A physical issue must reference a posted `issue` stock transaction and a stock request in an approved, partially approved or fulfilled state.
- Every movement in that issue transaction must be an `issue`, draw from the issue header's location, and reference a line belonging to the header's stock request with matching company and item.
- The issue header's employee recipient and the request approver/physical issuer separation are additional workflow facts. User membership/actor identities are not part of the current 40-entity projection, so the replica must not claim to validate those actor-separation rules unless the delivery contract is deliberately extended.
- A reservation must refer to an approved request line; match its item, unit, container state and (when specified) project; and use the item's base unit. A reservation-backed movement must be an issue against the same request line, item, location, stock condition, container state and unit.
- Reservation closure as fulfilled requires posted issue quantities to cover the reserved quantity. Request approval limits and aggregate reserved-stock availability are ledger-wide calculations, not simple foreign-key checks. They require a complete and correctly ordered transaction history and should not be approximated from partial or scope-filtered projections.

### 15.2 Transfers and transfer receipts

Backend trigger inspection confirms:

- A transfer starts as draft. Its lines must use the item's base unit; full/empty-container items require a container state and whole quantities, while other items must not carry container state.
- A transfer dispatch movement must match the transfer line's item, quantity, unit, condition and container state; it must be an issue from the transfer source location, with no unrelated movement links.
- Dispatch is only complete when the linked transaction is posted, has the expected issue type, and contains exactly the movements corresponding to the transfer's lines.
- A receipt line must belong to a draft receipt for a dispatched transfer, and its transfer-line target must belong to that same transfer and match item/container state. Cumulative received quantity must not exceed dispatched quantity.
- A receipt movement must match its receipt line's item, quantity, unit, condition, container state and destination location, and the posted receipt transaction must contain exactly the movements for that receipt.
- Transfer lifecycle state (`in_transit`, `partially_received`, `received`) is tied to cumulative posted receipt quantities. It cannot be safely validated from an isolated transfer or receipt event without the relevant complete receipt history.

The existing reference index already permits a transfer-receipt movement's forward reference to arrive before the receipt aggregate. Cross-field checks must preserve this event-ordering behaviour and must not convert a legitimate pending reference into a false rejection.

### 15.3 Returns

Backend trigger inspection confirms:

- A return line belongs to a draft return whose `original_issue_id` must identify the same issue aggregate that owns the referenced original issue transaction line.
- The original movement must belong to a posted `issue` transaction and a posted/acknowledged issue; it must be an `issue` movement with matching company, item and unit.
- Total quantities across already-posted returns for the original issue line must not exceed the original issued quantity. This is a history-wide sum and is not reducible to checking the current return aggregate alone.
- A return transaction movement must point to a line in the same return aggregate, match item, quantity, unit, stock condition and container state, and receive stock at the return header's location with no source location.
- Posting a return transaction requires a linked draft return and a one-to-one complete match between return lines and return movements. The linked return and transaction then move through their controlled posting lifecycle.

### 15.4 Individually tracked tools and custody

Backend trigger inspection confirms:

- An exact-tool stock movement must identify an asset for the same company and inventory item. An issued event must point to an issue movement line that identifies that same asset, have quantity one, and match the posted issue transaction, issue header, recipient, project, location, actor and issue timestamp.
- A returned event must point to a return movement line for the same asset, have quantity one, and match the posted return transaction, return header, current custodian/project and receiving location.
- A handover line must belong to a pending handover and match its outgoing/incoming employees. Its asset tag, issued status, project and current custodian must match the asset at handover creation.
- A handed-over event must reference that same asset's handover line, require the header to be independently acknowledged, and match the header/line employees, project, acknowledgement actor and timestamp.
- A missing investigation must snapshot an issued asset's current project and custodian and the latest verified issued event's movement-line ID. Missing/recovery/loss events must reference the same asset's investigation and match its status, project, custodian and resolution evidence.
- Tool events are append-only. The current asset row represents the state after applying the event, so historical event validation must not naively compare every old event against today's asset state. The replica needs to distinguish immutable event-to-source linkage from event-time state transitions.

### 15.5 Enforcement boundaries and implementation order

**Implemented first slice (stock returns):** `cross_document_validation.py` now checks the original issue aggregate owns each available original issue movement line; the original issue transaction is posted and typed `issue`; the issue header is posted/acknowledged; the return is linked to a `return` transaction; posted returns link to posted transactions; and every available posted return movement matches its return line's parent return, item, quantity, unit, stock condition, container state and receiving location. Posted return movements must have return-line links, and available return lines must match movements one-to-one. A target explicitly pending in the durable reference index is not treated as a contradiction.

The validator runs after reference-index updates for every delta event and after complete snapshot/reference-index rebuilds, within the existing SQLite transaction. Therefore changes to either side trigger revalidation, and a failure rolls back projection, journal and cursor together. The initial implementation deliberately does not calculate history-wide returned quantities or infer facts from withheld targets.

**Implemented second slice (transfers):** Dispatch movements are checked against their owning transfer lines, including transaction type, item, dispatched quantity, unit, stock condition, container state and source location. The dispatch transaction must be the one linked by the transfer header, and dispatched lifecycle states require it to be posted. Receipt lines must reference a line owned by the same transfer and match item/container state/condition. Posted receipt movements must belong to the same receipt and match item, received quantity, inherited unit, condition, container state and destination location. A posted receipt cannot belong to an undispatched transfer. Pending forward references to transfer receipt lines remain pending until their target arrives.

Both return and transfer validators run on complete snapshot installation and legacy-store index rebuild. Delta validation is invoked only for relevant document/transaction entity families, and remains inside the atomic SQLite transaction.

**Implemented third slice (tool custody):** Immutable tool events are checked against their delivered source records. Issued events must resolve to a movement for the same asset/item with quantity one, a posted issue transaction/header and matching employee, project, location and timestamp. Returned events must resolve to a quantity-one return movement for the same asset, a posted return document/transaction, and matching receiving location/time. Handover events must resolve to a line for the same asset under an acknowledged handover and match both employees, project and acknowledgement time. Missing/recovery/loss events must resolve to the same asset's investigation and match its status, project, custodian, event time and employee transition; the investigation's last verified issue line is also checked against a posted quantity-one issue movement for the same asset/item when available. Handover lines also match the asset's immutable tag. Registration events are checked against the immutable registration timestamp and source shape.

The validator deliberately does not compare historical events to the asset's current state, and does not validate actor-user identity because those IDs are not delivered to the GM replica. It also does not infer historical custody transitions from incomplete event history. Where a generated tool event can precede its corresponding posted/acknowledged header delta, validation defers while the header is still in its legitimate prior state and rechecks when that header family changes.

**Implemented fourth slice (stock requests, reservations and issues):** `validate_stock_request_issue_documents` checks each delivered reservation against its owning request line, including item, unit, container state, project, positive quantity, available condition and approved-quantity ceiling. Posted issue documents must link to a posted `issue` transaction and an approved/partially approved/fulfilled request; each transaction movement must be an issue from the issue header's location and reference a line owned by that same request, with matching item, unit, quantity bounds, stock condition and container state. Reservation-backed movements must match the reservation's request line, item, location, unit, condition and container state, and cannot exceed the reserved quantity. Explicitly pending request-line/reservation references remain deferred and are rechecked when the target arrives.

The stock request/reservation/issue validator runs during complete snapshot installation, local-store index upgrade and relevant delta events, within the same SQLite transaction as projection, journal and cursor updates. Five tests cover valid relationships, wrong request ownership, reservation location mismatch, pending-reference ordering and missing request-line linkage. The user locally verified **186 focused tests and 186 tests in the full available Replica Engine suite** after commit `1482a94`; `tests/test_backup.py` and `tests/test_sqlcipher_integration.py` remain excluded because the local environment lacks `sqlcipher3`.
**Implemented fifth slice (transfer discrepancies and confirmed loss):** Transfer discrepancy and confirmed-loss records are validated against their owning transfer and the exact dispatched transfer line. Cross-transfer line references are rejected, confirmed-loss quantities cannot exceed the dispatched quantity, and explicitly pending forward references remain deferred until their targets arrive. Four regression tests cover valid relationships, wrong-transfer ownership, loss quantity ceilings and pending-reference resolution. The user locally verified **190 focused tests and 190 tests in the full available Replica Engine suite** after commit `2a743be`; `tests/test_backup.py` and `tests/test_sqlcipher_integration.py` remain excluded because `sqlcipher3` is not installed in the current local environment.

The following must remain explicitly out of scope until completeness and ordering guarantees are proven: aggregate quantities across all historical returns/receipts/issues; reservation/availability totals; “latest event” selection if the full ordered event history is not guaranteed; actor separation requiring user/membership records; and comparisons against current asset state for historical events. Scope-withheld targets remain pending rather than being treated as contradictory evidence.

No PostgreSQL trigger, backend migration, production database or production configuration was changed during this implementation. History-wide reservation fulfilment/availability totals and actor-separation checks remain outside the replica's enforcement boundary.


**Transfer cumulative receipt/loss refinement (15 December 2026):** The validator now recomputes, per dispatched transfer line, the sum of quantities on all delivered posted receipts and all delivered posted confirmed-loss discrepancy records. The combined quantity may equal but may not exceed the dispatched quantity. This mirrors the backend's serialized receipt/loss posting invariant and is applied to the complete GM-visible projection. If a relevant transfer-line target is explicitly pending, the aggregate check for that transfer is deferred until the target arrives; unknown references remain errors. For items whose delivered `stock_method` is `full_empty_containers`, confirmed-loss quantities must be whole numbers. This rule is based on the item's declared stock method, not a name/unit heuristic.

**Verification checkpoint:** After commit `8040b66`, the user locally ran the six focused modules for transfer cross-document validation, general cross-document validation, reference registry, reference validation, reference index and store: **101 passed in 0.31s**. This records the focused run only; it does not claim the entire Replica Engine suite or the SQLCipher-dependent modules were run in this checkpoint.


### 15.6 Task aggregate project ownership

**Implemented:** The local Replica Engine now checks the composite project relationship between each delivered Task child and its parent Task. Status-history, assignment-history, contributor and workforce-requirement records must carry the same `project_id` as their referenced Task. Both endpoints of a task dependency must also belong to the dependency's declared project.

These checks complement, rather than duplicate, the durable reference index: the index establishes target existence and company identity, while this validator enforces the additional same-project invariant confirmed in the backend model constraints. A target that is not currently available is left to the reference index's required/pending lifecycle rules.

The validator runs during legacy reference-index rebuild, complete snapshot installation and relevant delta application. A Task project change therefore revalidates existing child records; a mismatch rejects the operation atomically. Regression coverage includes valid relationships, each child family, both dependency endpoints, Task updates, unrelated-event filtering and unavailable targets.


### 15.7 Warehouse source-document safe projection and lifecycle validation

**Implemented:** Transfer, transfer-receipt and transfer-discrepancy validators now consume only fields present in the approved GM projections. User actor IDs and private narrative fields remain excluded and are not required for local validation. Delivered employee attribution and lifecycle timestamps remain checked, together with source-line ownership, transaction links, item/company relationships and quantity invariants.

Discrepancy lifecycle validation distinguishes draft, reviewed, posted and cancelled timestamp shapes. Cancellation is valid from draft or reviewed state; posting requires review; reviewed and posted records require at least one loss line, matching the backend review workflow. Container reclassification lifecycle validation now also enforces the delivered timestamp and transaction-link matrix: draft, reviewed, posted and cancelled evidence cannot be mixed; cancellation requires its timestamp, may retain prior review evidence, and cannot retain a posting transaction.

**Verification:** Regression fixtures now use safe projected transfer, receipt and discrepancy shapes. Tests cover safe-field evidence and lifecycle consistency; local execution is pending.
