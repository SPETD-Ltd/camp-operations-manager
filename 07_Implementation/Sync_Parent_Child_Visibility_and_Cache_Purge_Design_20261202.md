# Sync Parent/Child Visibility and Cache-Purge Design

**Date:** 2 December 2026
**Status:** Architecture analysis and proposed rules. Not approval to enable Android sync.
**Implementation status:** Documentation only. No backend code, database schema, migration, or device policy was changed by this analysis.

## 1. Executive decision

Do not treat every SQLAlchemy table as an independently synchronisable entity. The backend contains several different shapes:

1. **Independent operational roots** with their own identity and lifecycle (for example Project, Employee, InventoryItem, InventoryLocation, MachineryAsset).
2. **Aggregate children** whose meaning and authority are inseparable from a parent (for example task status history, stock receipt lines, project team handover acknowledgements).
3. **Relationship records** that connect independently meaningful records and can change visibility or operational scope (for example project-to-site assignments, tool custody, machinery project assignments).
4. **Append-only events or evidence** that should remain attached to a parent and must not be silently detached or independently exposed (for example attendance review events, tool events, machinery lifecycle events).
5. **Binary/document infrastructure** whose metadata and content need separate transfer and retention rules.

The recommended Android model is **aggregate-root delivery with explicit child projections**, not table-by-table replication. Each delivered aggregate must be complete enough for its authorised workflow, but it must never include a child or referenced record merely because a foreign key exists. A child must satisfy both the aggregate's visibility boundary and any additional child-specific restrictions.

For cache removal, the existing conservative full-snapshot reset remains the safe fallback. Before individual tombstones are introduced, define a server-issued aggregate purge operation that removes the root and every locally cached descendant/reference that is no longer authorised. Do not send a tombstone for a child if doing so reveals the existence of a parent or child outside the recipient's authority.

Android policies remain disabled. This document does not authorise any additional entity or event producer.

## 2. Findings from the current model

The SQLAlchemy metadata and route modules were inspected for project, operational-task, inventory, machinery, attendance, safety, training and document domains. Composite company-bound foreign keys are common and valuable for tenant integrity, but they do not themselves define delivery authority.

### 2.1 Project aggregate

`projects` is the root. The following records are project-owned or project-related:

- `project_status_history`, `project_priority_history`, `project_management_decisions`.
- `project_team_appointments` and `project_team_handovers` (the handover also references two appointments and two employees).
- `project_site_assignments` and `project_department_assignments`.
- `project_location_assignments`; these reference reusable `project_locations` records.
- `operational_plans`, with `operational_plan_revisions`, `operational_work_stages`, `operational_activities` and `operational_milestones` beneath the plan/revision hierarchy.
- `operational_tasks`, which reference a project and may also reference a plan revision, stage, activity, project location and responsible employee.
- Project-linked machinery assignments, inventory requests/reservations/tool custody, safety records and other operational records.

Important distinction: a Project's site/department relationship rows do not independently grant access to the project register. Project visibility remains governed by `projects.read` and the existing project scope resolver. A project child is not automatically authorised merely because its project is visible.

Project child routes currently use `require_project_permission` for project-owned decisions, teams, handovers, project site/department relationships and project location assignments. The reusable `ProjectLocation` catalogue has company-level routes and separate project-level assignment routes. This split must be preserved in any sync resolver.

### 2.2 Operational work aggregate

The operational planning hierarchy is:

`Project -> OperationalPlan -> OperationalPlanRevision -> WorkStage -> Activity -> Milestone`

Tasks are project-scoped and can point into the plan hierarchy. Their dependent records include:

- `operational_task_status_history`
- `operational_task_assignment_history`
- `operational_task_contributors`
- `operational_task_dependencies` (references two tasks)
- `operational_task_progress_updates`
- `operational_task_completion_reports`
- `operational_task_workforce_requirements`

The task API authorises project access and then uses task-specific permissions for read, propose, approve, assign, acknowledge and manage operations. A future task projection must not expose contributor, workforce, or completion-report information to a user solely because that user can read the project. Nor should a dependency reveal another task unless that task is also visible.

### 2.3 Inventory aggregate

Inventory is a workflow/ledger, not a flat list. Core roots and relationships include:

- Catalogue: `inventory_items`.
- Storage hierarchy: `inventory_locations` (including parent location, site and optional project scope).
- Stock movement ledger: `inventory_stock_transactions` with `inventory_stock_transaction_lines`.
- Business documents with line children: goods receipts, stock requests, stock counts, stock issues, stock returns, stock transfers and receipts, stock adjustments, container reclassifications and transfer discrepancies.
- Derived/operational records: reorder thresholds, reservations, reorder alerts and alert events.
- Tool management: `inventory_tool_assets`, tool events, custody handovers and handover lines, missing investigations and investigation notes.

The same stock transaction line can point to a source business-document line, reservation, tool asset and/or locations. A line is therefore not a safe standalone sync object. It must be delivered as part of its parent transaction/document projection, with referenced catalogue/location/tool records included only when separately authorised or represented by a safe embedded reference.

Inventory authorisation is location- and sometimes project-dependent. The inventory API uses helpers such as `_require_inventory_location_permission` and `_require_inventory_request_permission`, and explicitly checks source and destination locations for transfers. A user must not receive a transfer simply because they can see one side. The whole transfer is withheld unless both source and destination scopes are authorised, unless a future deliberately redacted transfer projection is designed and approved.

Tool custody is an operational chain: asset -> custody handover -> handover lines -> tool events; missing investigation records also refer to asset, employee, project and the last stock issue line. These records must be treated as one connected visibility graph for each tool asset. Hiding one inaccessible related employee or project must not be bypassed by delivering the event row.

### 2.4 Machinery aggregate

The machinery domain has reusable categories and types, then `machinery_assets` as identifiable operational roots. Asset-related records include ownership periods, lifecycle/location/status events, project/operator assignments, meter readings, maintenance plans/events, inspections, breakdowns, defects, repairs, repair-defect links, repair assignments and repair progress events.

Some children refer to more than one parent (for example a defect can be linked to an inspection or breakdown and the same machinery asset). The repair/defect and breakdown chains are not safe to deliver as independent rows. A machinery projection must enforce asset visibility plus project/location/employee scope and must not disclose a defect or repair through an otherwise visible asset if its linked record has an independent restriction.

### 2.5 Attendance and overtime

`attendance_records` are employee-scoped roots; `attendance_work_entries` are child allocations referencing employment assignment, site, project and position. `attendance_review_events` are history/evidence children. Overtime records can reference attendance and multiple employment allocation dimensions.

The existing attendance authorisation contract is intentionally all-or-nothing across the saved work entries. Sync must preserve that rule. It must not send the attendance header while omitting a hidden work entry, because the remaining hours/allocations would be misleading. Payroll, pay rates, NPF/TIN and private medical information remain excluded from Android by default.

### 2.6 Safety, training, documents

- Safety hazards, stop-work actions and operational restrictions form linked workflows with target rows for employees, machinery, projects, departments and locations. Restrictions may directly affect safe operation of a machine or work area. Do not permit stale or partial delivery that drops the restriction target or the restriction state.
- Training programmes, sessions, participations, session attendance, supervised work and competency assessments cross-reference employees and competency records. Programme catalogue visibility is not equivalent to authority to view an individual's participation or assessment.
- Documents have metadata (`documents`), versions, storage locations/copies and attachments. Document attachment rows refer to a specific document version. Metadata sync must not imply that binary content is available; binary transfer, local encryption, hash verification, version retention and purge are separate requirements.

## 3. Proposed delivery classification

| Classification | Meaning | Recommended treatment |
|---|---|---|
| Aggregate root | Independently addressable operational record with its own permissions/scope resolver | Candidate for its own registry entry and event producer |
| Aggregate child | Record whose visibility and lifecycle depend on a root | Embed in parent projection or deliver as a separately keyed child only if it inherits parent visibility and has a complete purge contract |
| Relationship | Links two or more independently meaningful records or scopes | Deliver only if all endpoints are visible; changes trigger reevaluation of every affected aggregate |
| Append-only evidence | Audit/history/event record describing a parent workflow | Keep inside parent aggregate; preserve append-only ordering and retention |
| Derived/cache record | Recomputable state such as availability or reorder alert view | Prefer recomputation from synchronised authoritative inputs; otherwise explicitly version and invalidate |
| Binary/document payload | File bytes or media | Separate attachment transfer protocol; never put bytes in outbox JSON |
| Restricted/non-replicated | Payroll, private medical, credentials, security administration and other excluded data | No Android delivery without a separate security decision |

This classification is about sync boundaries, not necessarily database normalisation. A child may remain a separate SQL table while being embedded in a parent aggregate payload.

## 4. Authorisation rules

1. **Root gate:** Resolve the root using the same domain permission and scope semantics as its online API.
2. **Child inheritance:** A child is not more visible than its root. If the root is inaccessible, no child event or child tombstone is sent.
3. **Additional child gate:** Where the child carries an employee, site, department, project, location, machinery, document or other independent scope, apply that gate as well. Both root and child checks must pass.
4. **Multi-parent rule:** For a relationship or record with multiple operational endpoints, require visibility of every endpoint before delivery. Do not leak the hidden endpoint's identifier, name, count or existence through a partial record.
5. **All-or-nothing aggregates:** If the domain's online API treats a record as one indivisible whole (attendance allocations, transfer source/destination, etc.), sync must not silently trim child rows.
6. **Server-derived scope:** Resolve all relationships from current database state, never from client payload fields or stale outbox payload alone.
7. **Re-evaluate on every relevant mutation:** If a parent/child link changes, emit an event that causes the server to rebuild the affected current aggregate projection. Do not assume the event's originating table is the only affected entity.
8. **Date-boundary scope:** Continue the current employee date-boundary identity reconciliation pattern for every entity whose visibility depends on effective dates.

A visible project is not a universal pass for every linked employee, attendance, inventory, machinery, safety, document or training record.

## 5. Recommended aggregate boundaries for the first delivery waves

These are candidate boundaries, not a commitment to implement all of them in this order.

### Wave A: Project reference and project execution

- `project` remains a root entity.
- Project teams, handovers, decisions, status/priority history and site/department/location assignments should initially be included in a versioned Project aggregate projection or withheld. Avoid separate child feeds until parent purge and child-change invalidation are proven.
- Reusable `project_location` is a separate root because it has company identity and can be associated with multiple projects. Its project assignments are relationship children and must be evaluated against both location and project visibility.
- `operational_plan` is a project-owned aggregate. Revisions, stages, activities and milestones should initially be embedded in the plan projection or withheld.
- `operational_task` is a project-owned aggregate. Its histories, contributors, dependencies, progress/completion reports and workforce requirements are child/evidence records. Dependencies require both tasks visible. The task resolver must apply project scope and additional employee-related restrictions.

### Wave B: Inventory master data and controlled stock workflows

- `inventory_item` and `inventory_location` are independent roots with their own company/location/site/project scope rules.
- A stock document (receipt, request, count, issue, return, transfer, adjustment, reclassification, discrepancy) is an aggregate root for its lines and workflow state.
- `inventory_stock_transaction` is the immutable posted-ledger root; its lines are children. The event payload should represent a committed transaction, not expose a half-created draft.
- Reservations, thresholds and alerts are separate workflow/derived records only after their exact visibility and recomputation rules are specified.
- `inventory_tool_asset` is an independent asset root; custody, tool events and missing investigations are related child workflows. Do not enable tool sync until employee/project/location links and history purge are tested end-to-end.

### Wave C: Machinery, safety and attendance

- `machinery_asset` is the asset root; maintenance, inspections, breakdowns, defects, repairs, assignments, readings and history are children/related aggregates with additional scope gates.
- Safety hazard, stop-work action and restriction records are safety aggregates. Their target rows are mandatory children. Delivery must preserve active restrictions and their effective state.
- Attendance record plus all work entries and review history is one aggregate. Overtime is a separate linked aggregate and must not expose restricted pay data.

### Wave D: Training and documents

- Training programme/session catalogue records may be independent; employee participation, attendance and assessment are separately restricted employee aggregates.
- Document metadata/version/attachment relationships form a document aggregate, while storage copies and binary content remain a separate transfer subsystem.

## 6. Cache removal and tombstone contract

The current implementation records delivered identities in `sync_device_delivered_entities`. A previously delivered entity becoming inaccessible or deleted currently forces a policy-epoch reset and cache-replacing snapshot. This is safe but expensive. It remains the required fallback until the following aggregate purge protocol is implemented and tested.

### 6.1 Aggregate purge operation

A future device delivery entry may carry a typed operation such as `purge_aggregate`, with:

- aggregate type and root ID;
- reason class (`deleted`, `no_longer_authorised`, `parent_removed`, `schema_incompatible`), without exposing sensitive details;
- aggregate schema version and delivery epoch;
- a server-defined purge scope that removes the root, every cached child, and any dependent local index/search/derived data.

The client must acknowledge the purge as part of the same contiguous device delivery sequence as normal events. Retrying a purge must be idempotent. A purge must never be interpreted as permission to delete server-side data.

### 6.2 When to use a purge versus a full snapshot reset

Use an individual aggregate purge only when the server can prove the complete local cache dependency closure for that root. Examples include a deleted project with all project-owned child aggregates and local references, or a tool asset whose child history is fully namespaced under that asset.

Force a full snapshot reset when:

- the server cannot enumerate all cached descendants/dependencies;
- a policy or serializer version changes in a way that makes existing cache contents untrustworthy;
- a cross-aggregate relationship changes visibility and the affected set cannot be computed safely;
- a parent is inaccessible but child cache identity/dependencies cannot be enumerated without leaking hidden data;
- the client reports an unknown cache state, missing parent, failed purge or manifest mismatch.

### 6.3 Child deletion and parent deletion

- Deleting a child from an otherwise visible parent may be an individual child purge only if the client knows that child identity and the child has no external references. Otherwise purge the parent aggregate.
- Deleting or hiding a parent requires removal of all its children and relationship rows from the local aggregate cache. Never leave orphaned child records visible offline.
- A child moving from one parent to another is not a simple update. It is an atomic remove-from-old-parent plus add-to-new-parent operation, and both parents must be currently visible. If either side is not visible, force snapshot recovery or use a carefully designed opaque purge/add pair that does not reveal the hidden parent.
- If an entity changes from visible to hidden because of permission/scope loss, the server may not send its full identity or contents in a normal tombstone. The purge operation must be bound to a previously delivered opaque cache identity or trigger a full snapshot reset.

### 6.4 Client obligations

Before Android entity delivery can be enabled, the client must demonstrate:

- atomic snapshot replacement (old cache is not partially overwritten);
- transactional installation of aggregate root and children;
- idempotent apply of create/update/purge entries;
- no orphan child rows after parent purge;
- referential integrity across multi-parent relationships;
- contiguous acknowledgement only after durable local commit;
- recovery after app crash, low storage, interrupted download, lost response and duplicate retry;
- local database encryption and offline access expiry/lost-device controls;
- a manifest/hash check proving the installed cache matches the server snapshot.

## 7. Event producer implications

The existing Project and Employee producers are a useful start, but they are not sufficient to activate either Android policy. In particular:

- Project events must eventually trigger a fresh Project aggregate projection when project team, handover, decision, assignment or project-location data changes if those children are included in the projection.
- Operational task child mutations must trigger a task aggregate event; task dependency changes must cause both affected task aggregates to be reevaluated.
- Inventory movement/document events must be emitted only after the business transaction commits in the same DB transaction as the outbox write. Draft edits and posted-ledger events need distinct lifecycle semantics.
- Tool custody changes must refresh the tool asset and any relevant handover aggregate, with visibility rechecked for old and new custodians/projects/locations.
- Machinery and safety mutations must refresh affected assets/restrictions and dependent aggregates. A stale restriction must never be hidden by a newer unrelated event.
- Child mutation, parent deletion, reassignment and date-effective changes must all be covered by tests. Direct SQL/model writes that bypass the domain service are not acceptable event producers.

Do not add a producer until its registry policy, explicit projection, root/child visibility rules, event transaction boundary, cache invalidation contract and adversarial tests are ready together.

## 8. Required test matrix for each aggregate

For each proposed aggregate, add tests for:

1. authorised root + all authorised children;
2. missing root permission;
3. root visible but one child independently out of scope;
4. hidden parent with otherwise visible child;
5. child referencing two parents where only one is visible;
6. parent reassignment and child reassignment;
7. child add/update/delete and parent delete;
8. permission revocation and site/project/employee scope change;
9. effective-date boundary without a row write;
10. no foreign-key, label, count or timing leak for hidden records;
11. serializer allowlist and schema version;
12. duplicate event/retry and contiguous acknowledgement;
13. crash during aggregate install/purge;
14. full snapshot fallback after any unrecognised state.

## 9. Next implementation sequence

1. Keep Android entity policies disabled.
2. Treat this document as the working aggregate-boundary design; review it against the full domain route set as each domain is approached.
3. Implement Project aggregate child-change event coverage only after deciding which project children are included in the Project projection. The safer first step may be to keep Project projection minimal and withhold all children.
4. Define the OperationalTask aggregate and prove parent/child scope tests before adding its producer.
5. Design aggregate purge in the server ledger and a matching client contract before replacing full-snapshot invalidation.
6. Proceed to inventory, machinery, safety, attendance, training and documents as separate domain slices. Do not batch them into a generic “sync all tables” implementation.
7. Run full backend tests, migration checks, static checks and targeted adversarial sync tests after every slice.

## 10. Explicit non-decisions

This analysis does not decide which Android roles receive each aggregate, does not grant Team Clerks or Team Leaders any new permission, does not enable Android delivery, does not permit offline writes, does not change GM desktop replication, and does not authorise payroll, medical, document binary or security data replication.

## 11. OperationalTask aggregate: detailed model and API analysis (2 December 2026)

The task domain was inspected directly in SQLAlchemy metadata, Pydantic response schemas and its API route modules. This section refines the candidate boundary above. It is a design finding, not a code change.

### 11.1 Root and structural references

`operational_tasks` is the natural aggregate root. It has a composite company/project relationship to `projects` and optional composite references to:

- `operational_plan_revisions`;
- `operational_work_stages`;
- `operational_activities` (including a constraint that the activity's stage matches the task stage);
- `project_locations`;
- `employees` for the responsible employee;
- company memberships for creator, issuing authority, acknowledger, blocker, suspender, canceller and verifier.

A task linked to a plan must reference an approved plan revision. Stage/activity references must belong to that same revision and project. The task API validates plan/stage/activity dates and project-location assignment periods. A project location must be active and assigned to that project across the planned period.

These references are structural dependencies, not permission grants. A task projection should carry IDs only when the client can resolve them safely. A self-contained UI may later need small embedded reference labels (for example task location code/name or plan revision title), but that requires explicit serializers and reference visibility rules. Do not synchronise the entire plan, location catalogue or employee record just to satisfy a task foreign key.

### 11.2 Task-owned child tables

The following tables are directly task-owned through company/project/task composite foreign keys:

| Child table | Meaning | Aggregate treatment |
|---|---|---|
| `operational_task_status_history` | Append-only lifecycle transitions and reasons | Task history child; preserve order and attribution |
| `operational_task_assignment_history` | Previous/new accountable employee and reason | Task history child; employee references require a deliberate identity policy |
| `operational_task_contributors` | Active/ended employee contributions, roles and notes | Task child with employee scope/privacy gate |
| `operational_task_dependencies` | Prerequisite/dependent task edge, relationship type, lag and reason | Multi-root relationship; both task endpoints must be visible |
| `operational_task_progress_updates` | Numbered progress reports, reporter, work completed, remaining work, workforce/machinery/materials/difficulties/comments | Task child; narrative and cross-domain references need explicit field policy |
| `operational_task_completion_reports` | Numbered completion evidence and verification decisions | Task child; status transition and report write must be atomic in the projection/event view |
| `operational_task_workforce_requirements` | Versioned demand for headcount, positions, competency and authorisation levels | Task child; current and historical versions are distinct states |

There is no independent task-history table for every root-field change: the task row and `operational_task_status_history` are changed together by lifecycle operations. Assignment changes also update the root's `responsible_employee_id` and add assignment history in the same transaction.

### 11.3 Existing permission and route behaviour

The task endpoints are rooted under `/companies/{company_id}/projects/{project_id}/tasks/{task_id}`. Current route permissions are:

- `tasks.read`: task, status history, assignment history, contributors, dependencies, progress updates, completion reports and workforce requirements.
- `tasks.propose`: task creation and proposed-task edits.
- `tasks.approve`: approval/rejection.
- `tasks.assign`: accountable owner and contributor changes.
- `tasks.acknowledge`: task acknowledgement.
- `tasks.manage`: status changes, dependency changes, progress/completion reporting and workforce requirement changes.
- `tasks.verify`: independent completion-report verification.

All of these are checked against the parent project through `require_project_permission`. Child endpoints then resolve the child under the same company/project/task IDs. Dependency creation locks both task endpoints in deterministic ID order and requires both tasks to belong to the same company/project. Dependency edges are cycle-checked. They cannot be added or removed after either endpoint is assigned.

This is the current online API contract. Sync should initially preserve the same project-level task visibility boundary, while still enforcing the multi-root rule for dependencies. It must not infer a new employee, machinery or inventory permission from `tasks.read`.

### 11.4 Cross-domain identity concern requiring an explicit decision

The current task API's `_validate_employee` and reporter validation check that a referenced employee belongs to the company and is active. They do not apply the employee resolver's all-current-assignments scope rule. Task response schemas expose employee UUIDs for the responsible employee, contributors, assignment history and reporters to users with `tasks.read`.

Consequences for sync:

1. Do not embed employee names, employee numbers, contact details or the employee master projection in a Task payload by following those UUIDs.
2. Do not assume `employees.read` is implied by `tasks.read` for a complete employee record.
3. Decide whether an opaque employee UUID may be included as a task-local reference under `tasks.read`, or whether the task projection should be withheld/redacted unless the user also has the relevant employee read scope. This is a product/security decision, not something the serializer should guess.
4. Review whether the online API's existing employee-reference exposure is acceptable for cross-site Team Leader/Team Clerk scopes. If the API is tightened, sync must use the same revised rule.
5. For reporter/creator/decision-maker membership IDs, use opaque actor references or safe display labels only under a separately defined membership identity policy. Never include account credentials, email/contact fields or role grants in task projections.

This is a genuine open authorisation boundary. Do not silently solve it by expanding the Employee sync projection.

### 11.5 Multi-task dependency visibility

A dependency edge is not a simple child of one task. It references both `prerequisite_task_id` and `dependent_task_id`. The current schema keeps both in the same project. The API resolves both tasks before creation and when ending the relationship.

For sync:

- Include an edge only if both task roots are currently visible to the device.
- Include only safe task references and dependency attributes; do not include hidden task titles, codes, status or employee data through the edge.
- A dependency create/end event must trigger reevaluation of both endpoint task aggregates.
- If either endpoint becomes inaccessible, remove the edge from the local graph. If the client cannot safely identify and remove the edge without leaking the other endpoint, force aggregate or full-snapshot recovery.
- Preserve the cycle/relationship semantics server-side. Offline clients may display the graph but must not authoritatively enforce or accept dependency mutations until an inbound business-service processor exists.

### 11.6 Progress and completion report content

Progress updates contain user-entered operational narrative and fields such as work completed, remaining work, workforce changes, machinery used, materials consumed, difficulties, revised completion estimate and comments. Completion reports contain work performed, outstanding items, comments and evidence summary. These are not harmless metadata: they may include references to other employees, tools, machinery, inventory or safety issues in structured or free text.

For an initial read-only Task aggregate:

- Do not copy raw request payloads into the outbox.
- Do not synchronise binary evidence or attachment bytes in task events.
- Define exact field-level projections and size limits before including narrative fields.
- Treat machine/material/workforce references as cross-domain relationships and validate them against their own policies before exposing their identity or labels.
- Preserve report number, status, submitted/decision timestamps and decision outcome only if the chosen projection needs them.
- Completion report submission/verification/return changes both report and task lifecycle in one transaction. The future event producer must represent the final committed state atomically, not an intermediate state.

### 11.7 Workforce requirements

Workforce requirements are versioned by `requirement_code` and `version_number`. Revision supersedes the previous version and inserts a replacement; ending marks the current version as no longer current. Fields reference company-level Position, CompetencyDefinition and AuthorisationDefinition catalogues. They do not directly reference an employee, but the requirements are inputs to workforce planning and may reveal operational staffing demand.

Treat workforce requirements as task-owned children initially. If included, deliver the current version and historical versions only according to an explicit history decision. Reference catalogue rows need either safe embedded labels or their own approved reference-data policy. Do not pull employee competency assessments or employee operational authorisations into this aggregate; those are individual employee records with separate restrictions.

### 11.8 Recommended first Task projection boundary

The safest first implementation should be a **read-only Task aggregate v1**, with Android still disabled until client installation/purge is proven.

Proposed root fields:

- identity: `id`, `company_id`, `project_id`, `task_code`;
- work definition: `title`, `description`, `expected_outcome`, `category_code`, `priority`, `completion_criteria`;
- schedule: `planned_start_date`, `target_completion_date`, `expected_duration_hours`;
- structural refs: `plan_revision_id`, `stage_id`, `activity_id`, `project_location_id`;
- ownership: `responsible_employee_id` only after the employee-reference decision in 11.4;
- lifecycle controls: approval/acknowledgement/verification-required flags and current `status`;
- lifecycle timestamps/reasons required by the field workflow, with actor IDs included only after the membership identity decision;
- server timestamps and an explicit task delivery schema version.

Initial embedded child set should be deliberately narrow:

1. status history, because it is the audit trail of the root lifecycle;
2. assignment history, only after employee-reference policy is decided.

Do not include contributors, dependencies, progress updates, completion reports or workforce requirements in v1 until their additional field/reference policies are agreed. These remain server-side and are not silently partially represented. If later included, they become explicit child collections in a new delivery schema version and their mutation routes must trigger a Task aggregate refresh.

The root serializer must be a dedicated projection, not `OperationalTaskRead.model_dump()` and not ORM serialisation. The online API response currently contains more actor and employee identifiers than should automatically be copied into a device cache.

### 11.9 Required event coverage if the first projection is adopted

A Task event producer must be written in the same database transaction as every root or included-child mutation:

- create task;
- edit proposed task;
- approve/reject task;
- assign/reassign accountable owner;
- acknowledge task;
- every permitted status transition;
- status/assignment history rows created by those operations.

If later child sets are added, extend coverage at the same time:

- contributor add/end;
- dependency add/end, reevaluating both endpoint tasks;
- progress update create;
- completion report submit and verification/return;
- workforce requirement create/revise/end.

Changes to an approved plan revision, its stage/activity hierarchy, project location assignment, project closure or responsible employee's effective employment assignment can affect task references, validity or visibility without directly editing the task row. The system must define whether such changes invalidate affected task aggregates, force a fresh snapshot, or block task delivery. Do not assume the root row's `updated_at` captures all of these changes.

### 11.10 Task-specific tests before registry entry

In addition to the general aggregate test matrix:

1. `tasks.read` absent means no task root or child delivery.
2. Project visibility revoked removes every cached task and child in that project.
3. Every task reference belongs to the same company and project/revision hierarchy.
4. A task with a hidden employee reference follows the explicit employee-reference decision; no profile fields leak.
5. Dependencies require both endpoints and are purged/recomputed when either endpoint changes visibility.
6. Contributor, reporter, assignment-history and completion-report employee references cannot expose employee master fields.
7. Status history and task root status always reflect one committed lifecycle transition.
8. Completion report submission and task completion status appear atomically; verification/return cannot produce mismatched states.
9. Progress/report text and cross-domain references obey field allowlists and size limits.
10. Workforce requirement revisions preserve immutable version history and do not expose employee competency/authorisation records.
11. Approved plan revision changes, project location assignment expiry and employee effective-date boundaries are handled.
12. Every producer route is covered, including child mutation routes if the corresponding child set enters the projection.

## 12. Task implementation decision gate

Before adding `operational_task` to `app/sync_policy.py`:

1. Resolve the employee-reference policy for task-local UUIDs and membership actor IDs.
2. Confirm the exact Task v1 projection and whether status history is embedded.
3. Confirm the plan/location reference strategy and the behaviour when referenced reference data is absent from the device.
4. Keep all contributor/dependency/progress/completion/workforce child sets out of v1 unless their visibility and event coverage are implemented at the same time.
5. Add the registry entry with Android disabled, a dedicated DB-side project/task scope resolver, a strict serializer and create/update/delete permissions appropriate to the future inbound policy. Do not enable inbound writes merely because a read projection exists.
6. Add transactional event producers for every included root/child mutation route and tests proving rollback removes both business mutation and outbox event.
7. Keep Android disabled until aggregate snapshot installation, parent/child purge, local encryption, offline expiry and recovery are demonstrated by the actual client.

No Task sync policy, migration, event producer or backend route was added during this analysis.

## 13. Employee-reference decision and Task v1 projection refinement

### 13.1 Employee-reference permission rule

A `tasks.read` grant alone does not authorise disclosure of employee identity. The same rule applies to the responsible employee, contributors, assignment history, progress reporters and completion-report reporters if those child sets are introduced later.

For each employee reference:

- disclose the employee UUID only if the caller also has `employees.read` covering that exact employee under the employee API's current record-scope semantics;
- do not require `sync.delivery.employee` for this limited reference check, because the device is not receiving the employee master record;
- do not include employee number, name, preferred name, contact details, employment data, medical data, NPF/TIN or competency/authorisation records through the task relationship;
- if the reference is not authorised, retain the task but emit a null employee UUID and a small explicit visibility state (`restricted`) so the client does not mistake a redacted assignment for an unassigned task;
- if the database reference is actually null, emit null with visibility state `none`;
- if authorised, emit the UUID and visibility state `visible`.

The permission check must use the current employee scope query, not the scope of the task's project alone. Employee scope may be company, site, department or project, and one employee may have multiple current assignments. Do not copy employee master data into a task projection. If the employee visibility decision changes because role grants or effective assignment dates change, the task projection must be recomputed and the device cache reconciled. The existing daily date-boundary validation must therefore account for the set of task employee references and their visibility states, or conservatively force a replacement snapshot at the date boundary whenever task projections contain employee references. The implementation uses the conservative option: if Task delivery is ever enabled and any currently visible task has a responsible employee reference, the first delta pull after a database-local date change invalidates the feed and requires a replacement snapshot. This is intentionally more expensive than storing a per-device reference-visibility digest, but it prevents stale employee-reference visibility from surviving midnight assignment boundaries.

This deliberately separates three questions: whether the user may read a task, whether the user may know which employee is assigned to it, and whether the user may read the employee's profile. Only the first two are relevant to the Task projection; the third is never granted by task sync.

### 13.2 Actor identities

Do not include `*_by_user_id`, `created_by_user_id`, `issuing_authority_user_id`, `changed_by_user_id` or `assigned_by_user_id` in Task v1. These are company-membership/user identity references, not employee IDs, and `tasks.read` does not currently define a membership-directory permission. Keep event times and lifecycle state, but omit actor identifiers until a separate membership identity disclosure policy exists. Do not substitute employee IDs for user IDs: they are different identity domains.

### 13.3 Plan and location references

Task references to a plan revision/stage/activity and project location are not themselves permission grants. For v1:

- expose `plan_revision_id`, `stage_id` and `activity_id` only when the caller also has `operational_plans.read` for the same project;
- expose `project_location_id` only when the caller also has `project_locations.read` for the same project and the location is actually assigned to that project;
- otherwise return null and a corresponding marker (`plan_revision_visibility`, `stage_visibility`, `activity_visibility` or `project_location_visibility`) set to `restricted` when the database reference exists, or `none` when no reference exists;
- do not include plan titles, stage/activity labels, location names, coordinates or other reference-table data in the Task projection;
- use the same current project permission semantics as the online endpoints (company-wide or exact project scope; site/department scope alone is not sufficient).

This means Task v1 can be cached before the plan and location aggregates are available without leaking their content. The UI must be able to display a neutral “linked reference not available” state. A later reference-data aggregate may improve labels, but does not change the Task root's permission boundary.

### 13.4 Task v1: root-only, read-only projection

The first Task delivery schema should deliberately exclude every child collection, including status history and assignment history. It should also exclude actor IDs and free-text lifecycle notes/reasons. This avoids an initial projection that silently leaks identity or unreviewed narrative content.

Proposed root allowlist:

- identity: `id`, `company_id`, `project_id`, `task_code`;
- task definition: `title`, `description`, `expected_outcome`, `category_code`, `priority`, `completion_criteria`;
- schedule: `planned_start_date`, `target_completion_date`, `expected_duration_hours`;
- workflow: `approval_required`, `acknowledgement_required`, `verification_required`, `status`;
- lifecycle timestamps: `acknowledged_at`, `actual_start_at`, `blocked_at`, `suspended_at`, `cancelled_at`, `completed_at`, `verified_at`;
- employee reference: `responsible_employee_id` plus `responsible_employee_visibility` under 13.1;
- plan references: `plan_revision_id`, `stage_id`, `activity_id` plus `plan_revision_visibility`, `stage_visibility` and `activity_visibility` under 13.3;
- location reference: `project_location_id` plus `project_location_visibility` under 13.3;
- server timestamps: `created_at`, `updated_at`.

Explicit exclusions: `issuing_authority_user_id`, `created_by_user_id`, `acknowledged_by_user_id`, `blocked_by_user_id`, `suspended_by_user_id`, `cancelled_by_user_id`, `verified_by_user_id`, `acknowledgement_note`, `blocked_reason`, `suspension_reason`, `cancellation_reason`, status history, assignment history, contributors, dependencies, progress updates, completion reports, workforce requirements and all attachments.

Although task description/outcome/criteria are operational fields, they are free text. They must not be used to store medical, payroll, disciplinary or other restricted personnel information. This should be stated in the form guidance and enforced through staff training and access review; automated text scanning is not a substitute for field-level permissions.

Task v1 is a read projection, not permission for offline task creation, assignment, approval, acknowledgement, status transition, progress reporting or verification. The inbound change ledger is not a task command processor. Any future offline command must be a separate, explicitly authorised workflow with server-side transition validation and conflict handling. Do not grant a broad `tasks.manage` permission merely to make a device appear editable.

### 13.5 Scope resolver and serializer design

The Task resolver should:

1. require company-level `sync.delivery.task` as the entity feature gate;
2. require `tasks.read` and apply company/exact-project scope using the existing project permission semantics;
3. select Task rows by `company_id` and the authorised project IDs in SQL, without loading all company tasks and filtering in Python;
4. retain tasks for inactive/completed projects if the caller still has `tasks.read`, matching the online task API rather than the Project register's active-only delivery rule;
5. return 404 for a direct task lookup that is missing or outside scope;
6. compute employee/plan/location reference visibility independently using the corresponding domain permission rules;
7. use a dedicated explicit serializer and assert the exact output key set against the policy allowlist.

The reference visibility checks should be batched for snapshots to avoid an N+1 query per task. A snapshot-scoped serialization context can hold the authorised employee IDs and the projects for which plan/location read permissions are present. Delta scanning should use the same resolver/serializer semantics. Do not call `serialize_sync_entity` without the authenticated context once Task is registered.

### 13.6 Task policy and event contract

Register the `task` entity type only after the resolver and serializer tests pass. Keep `android_enabled=False`. `sync.delivery.task` is separate from `tasks.read`; the former is a feature gate and the latter is the actual domain permission. `tasks.propose` may be the future create/update command permission for proposed tasks, but this does not enable offline writes. Task lifecycle commands remain server-side only.

Every Task root mutation that affects a delivered field must emit a safe transactional outbox event. Event payloads contain only changed, allowlisted root fields and never actor IDs, lifecycle free text or embedded child collections. Because employee/plan/location reference visibility is caller-specific, the outbox event must not contain a pre-serialised caller-specific projection. The scanner resolves the current Task and serializes it separately for each device. A Task event may also need to invalidate a cached task when a linked employee or reference becomes inaccessible without a root-row edit; permission changes and date-boundary reconciliation must cover those cases.

The first Task producer slice should cover root create, proposed edit, approval/rejection, assignment/reassignment, acknowledgement and status transitions. It may emit a root refresh marker for assignment changes even if the responsible employee UUID is not itself part of the changed-field payload. Do not add child mutation events until that child collection is admitted to a later delivery schema version.

The Task policy, project-scoped resolver, explicit root serializer, permission-resolved reference context, fail-closed inbound validation and transactional root event producers are implemented in the backend. No migration or new API route was required, and Android delivery remains disabled. The date-boundary validator also has the conservative Task employee-reference cache invalidation guard ready for when Task delivery is eventually enabled.

### 13.7 Backend implementation checkpoint

The first Task sync backend slice is implemented as the `task` registry entry. It adds the company-level `sync.delivery.task` feature permission, a SQL project-scoped resolver using `tasks.read`, direct-lookup 404 behaviour for missing/out-of-scope tasks, and a dedicated root-only serializer whose output keys are checked exactly against the registry. Task selection deliberately retains tasks in inactive projects when the caller still has project-scoped `tasks.read`.

Task reference visibility is resolved through a batched serialization context: employee UUIDs use the current employee API read-scope query, plan revision/stage/activity references use `operational_plans.read`, and project locations use `project_locations.read` plus a batch check that the location is assigned to the Task's project. No employee profile data or membership actor IDs enter the Task projection. The same context is required by staged snapshot generation, the legacy snapshot validator and delta ledger issuance.

The Task policy is explicitly `inbound_enabled=False` and `android_enabled=False`. Outbox validation has a separate purpose flag, so the server can emit safe root events without accidentally accepting offline Task commands. Task root events are now emitted transactionally for creation, proposed edits, approval/rejection, assignment/reassignment, acknowledgement, execution status transitions, completion submission and completion verification/return. Event payloads contain only approved changed root fields; actor IDs and lifecycle free text are rejected by the Task event helper. Progress updates, contributors, dependencies, completion-report contents and other child collections remain separate entities rather than being embedded in Task root events.

The date-boundary validator is prepared to include Task identities and conservatively invalidate the device feed at a date boundary whenever any currently visible Task has a responsible employee reference. This guard is dormant while Android Task delivery remains disabled.

No schema migration or new HTTP route was needed. Android delivery remains disabled. The implementation is covered by serializer/policy tests, project-scope and inactive-project tests, direct 404 tests, read-only inbound rejection tests, safe event-payload tests and the existing full Task workflow integration test.

The delta scanner also watches employee outbox events carrying the safe `is_active` scope-refresh marker. If Task delivery is enabled and the device has any cached Task roots, it invalidates the device feed before skipping or processing that employee event. This covers assignment/scope changes that happen immediately after a write, rather than waiting for the next date-boundary check. The conservative whole-cache replacement is intentional because the current per-device manifest tracks Task identities, not the visibility state of employee references inside each Task projection.

### 13.8 Separate Task status-history aggregate

The first Task child record admitted for a future device feed is status history. It remains excluded from the Task root projection in 13.4 and is registered as a separate `task_status_history` entity. This keeps the Task root schema stable and gives the history collection its own delivery feature gate.

The status-history projection contains only `id`, `company_id`, `project_id`, `task_id`, `previous_status`, `new_status`, `changed_at`, `created_at` and `updated_at`. It deliberately excludes `changed_by_user_id` and the free-text `reason`. The rows are append-only; the registry permits create events only, with no update or delete payload. Inbound commands are disabled.

The resolver joins each history row to its parent `operational_tasks` row and applies the same company/project `tasks.read` scope. A direct lookup outside the visible parent scope returns the same 404 as a missing row. The separate company-level feature gate is `sync.delivery.task_status_history`. Android delivery is disabled, and its mandatory delivery entry point additionally refuses to enable status history until the parent `task` entity is enabled.

Transactional status-history outbox events are now emitted for the initial Task status and every status transition created by the Task and completion workflows. Each event contains only the safe allowlisted status fields. The status-history serializer is independent of the Task serializer and has an exact registry-key assertion. Tests cover its read-only policy, actor/reason exclusion, parent-project scope, hidden-record 404, feature gate, Android parent dependency and end-to-end event production across the existing Task workflow.

The implementation adds no schema migration or HTTP route. Status history is still not delivered to Android. Before any Task-related Android policy is enabled, the client must prove parent-before-child installation, atomic cache replacement, and removal of child rows whenever their parent Task is purged or becomes inaccessible.

The Android entry point for `task_status_history` also requires the parent `sync.delivery.task` feature permission, in addition to its own history feature gate and `tasks.read`. During delta scanning, a status-history row is not issued unless the same device's current policy epoch already contains its parent Task identity. A missing parent forces full cache replacement rather than allowing an orphan child record. Snapshot ordering is stable by entity type, with the `task` root ordered before `task_status_history`; the eventual client must still install the snapshot atomically and enforce parent/child integrity locally.

### 13.9 Existing online Task API exposure: separate hardening item

The existing online Task API is broader than the new sync projection. `OperationalTaskRead` currently includes management actor user IDs and free-text acknowledgement/block/suspension/cancellation reasons; status and assignment history response schemas also include actor IDs and free-text reasons. The Task API also returns `responsible_employee_id` to any caller with `tasks.read`, while its assignment validation checks employee company and active state rather than independently applying `employees.read` to the returned reference.

The sync serializer intentionally does not reproduce those disclosures. This sync work does not silently change the existing online API contract, but it also does not remediate the pre-existing online exposure. Before a handheld or other less-trusted client consumes the broad online response schemas, review whether audit identities/reasons need a separate permission such as `tasks.audit.read`, and apply the same employee-reference disclosure rule used by sync. Treat this as a distinct API security-hardening task with compatibility tests, not as an implicit consequence of enabling Task sync.

### 13.10 Separate Task-dependency aggregate

The next child aggregate is the Task dependency edge, registered separately as `task_dependency`. It is useful operational structure and does not require free-text narrative or employee identity to be meaningful. The projection contains only `id`, `company_id`, `project_id`, `prerequisite_task_id`, `dependent_task_id`, `relationship_type`, `lag_days`, `is_active`, `ended_at`, `created_at` and `updated_at`. It excludes the dependency `reason`, `end_reason`, `created_by_user_id` and `ended_by_user_id`.

The resolver joins both endpoint Task rows, verifies their company/project relationship and applies the same `tasks.read` project scope. Both endpoints are required to resolve inside the authorised project scope. A direct lookup for a missing or inaccessible edge returns 404. The feature gate is `sync.delivery.task_dependency`; Android delivery also requires the parent Task policy to be enabled and the caller to hold `sync.delivery.task` as well as the dependency feature gate and `tasks.read`.

Dependency creation emits an allowlisted transactional create event. Ending a dependency emits an allowlisted update containing only `is_active` and `ended_at`. The relationship is soft-ended, not deleted; the projection preserves ended edges because the online Task API includes dependency history by default. Inbound changes remain disabled and Android delivery remains disabled.

The delta scanner verifies that both prerequisite and dependent Task identities are already present in the device's current policy-epoch manifest before issuing a dependency edge. If either parent is missing, the feed is invalidated and a replacement snapshot is required. Snapshot ordering is stable by entity type, so Task roots precede dependency edges. The client must still install the complete snapshot atomically and enforce local foreign-key/parent integrity.

No schema migration or HTTP route was required. Tests cover safe projection fields, project-scope resolution across both endpoints, hidden-edge 404 behaviour, feature gates, Android parent dependency, transactional create/end events and missing-parent cache invalidation. The new entity remains Android-disabled.


### 13.11 Separate Task-contributor aggregate

Task contributors are admitted as a separate read-only `task_contributor` child entity.
The projection contains `id`, `company_id`, `project_id`, `task_id`, `employee_id`,
`employee_visibility`, `added_at`, `ended_at`, `created_at` and `updated_at`. It
excludes free-text `contribution_role`, `notes`, `end_reason`, `added_by_user_id`
and `ended_by_user_id`. The employee UUID is returned only when the recipient
independently has `employees.read` for that exact employee; otherwise it is `null`
with `employee_visibility="restricted"`. Contributor records cannot exist without
an employee, so there is no `none` visibility state.

The contributor resolver joins its parent Task and applies the same company/project `tasks.read` scope. Direct lookup of a missing or inaccessible contributor returns 404. Its feature gate is `sync.delivery.task_contributor`; the Android entry point additionally requires the Task root policy and `sync.delivery.task`. Inbound changes remain disabled and Android delivery remains disabled.

Contributor add and end operations now emit transactional create/update events.
The company outbox payload contains only project/task identity and the relevant
added/ended timestamp. It deliberately omits the employee UUID because the central
event is only a change marker and the recipient-specific projection resolves
employee visibility from the database. The event contains no notes, role text,
reason or actor identity. Ended contributors remain visible as history, matching
the online API default.

Snapshot and delta serializers use the same employee-read resolver. Delta delivery
requires the parent Task identity to be present in the device's current policy epoch
before issuing a contributor row. Date-boundary reconciliation forces a replacement
snapshot whenever visible contributor records contain employee references, because
assignment date boundaries can change whether the employee UUID is visible without
changing the contributor row. Permission changes are covered by the policy
fingerprint, and employee assignment mutations are covered by employee scope-refresh
events.

No schema migration or new HTTP route was required. The policy is covered by projection/redaction tests, read-only and Android-disabled tests, transactional create/end event assertions, and a parent-cache invalidation regression test.

### 13.12 Separate Task-assignment-history aggregate

Task assignment history is registered separately as `task_assignment_history`.
The projection contains `id`, `company_id`, `project_id`, `task_id`,
`previous_employee_id`, `previous_employee_visibility`, `new_employee_id`,
`new_employee_visibility`, `assigned_at`, `created_at` and `updated_at`. It
excludes `assigned_by_user_id` and the free-text assignment `reason`. Each
employee reference is resolved independently through the recipient's current
`employees.read` scope. A null previous employee is represented as `null` with
visibility `none`; an existing but unauthorised employee reference is `null`
with visibility `restricted`.

The resolver joins the parent Task and applies the same company/project
`tasks.read` scope. The feature gate is
`sync.delivery.task_assignment_history`; Android delivery also requires the
Task root policy and `sync.delivery.task`. Assignment operations now emit a
transactional append-only create event. The central outbox event contains only
project/task identity and `assigned_at`, not either employee UUID, actor ID or
reason. Recipient-specific serialization reads both employee references from
the database and applies their independent visibility checks. Inbound changes
remain disabled and Android delivery remains disabled.

Snapshot and delta delivery use the same batched employee-reference context.
The delta scanner requires the parent Task to be in the current device cache
before issuing assignment history. Date-boundary reconciliation forces a
replacement snapshot whenever visible assignment-history rows contain either
employee reference, because assignment dates can change reference visibility
without changing the history row. Employee scope-refresh events also invalidate
a cached Task aggregate before more child events can be issued.

No schema migration or new HTTP route was required. Tests cover both employee
reference visibility states, the null previous-owner state, omission of actor
and reason fields, read-only/Android-disabled policy, transactional event
production and parent-cache invalidation.

### 13.13 Workforce requirements: field classification before implementation

The next Task child candidate is `operational_task_workforce_requirements`, but it is not yet registered for sync. It is versioned: creating a requirement adds version 1, revising a current version supersedes it and creates the next version, and ending a current version marks it non-current with a reason. The online read route includes history by default. Preserve each version as a separate child record; do not collapse to the current row, because offline operational planning may need to understand when a requirement changed.

The record contains operational demand and three independently permissioned catalogue references. A future projection may include the requirement identity and task parent (`id`, `company_id`, `project_id`, `task_id`), `requirement_code`, `version_number`, `required_headcount`, `required_competency_level`, `required_authorisation_level`, `minimum_experience_months`, `supervision_required`, `required_start_date`, `required_end_date`, `estimated_hours_per_person`, `is_current`, `superseded_at`, `created_at` and `updated_at`. Dates and Decimal values must be serialized as ISO dates and decimal strings. It must not include free-text `notes`, `supersede_reason`, actor membership/user IDs, or any audit details. These text fields are intentionally excluded even though they may look operational: free text has no enforceable classification boundary and can accidentally carry personnel, medical, disciplinary or other restricted information.

The references `required_position_id`, `competency_definition_id` and `authorisation_definition_id` must each be resolved independently. Include an ID only if the recipient has the matching company permission (`positions.read`, `competencies.read`, or `authorisations.read`) and the referenced definition exists in the same company. Otherwise return `null` with a corresponding `*_visibility="restricted"` marker; a genuinely absent optional reference returns `null` with `*_visibility="none"`. Do not copy catalogue names, descriptions, competency applicability text or authorisation descriptions into the requirement projection. Catalogue definitions are separate company data and need their own sync policies and lifecycle/event coverage before clients can resolve IDs to labels. The `tasks.read` project grant alone must not imply permission to inspect any of these catalogues.

The child resolver must join the parent Task and apply the existing company/project `tasks.read` scope. Direct missing and out-of-scope lookup must remain indistinguishable (404). The feature gate should be `sync.delivery.task_workforce_requirement`, and Android delivery must require the Task root feature gate as well as its own gate and `tasks.read`. Keep inbound changes disabled and Android delivery disabled.

Event coverage is a prerequisite, not an afterthought: create emits a safe create marker; revise emits an update for the superseded old version and a create for the replacement version in the same transaction; end emits an update containing only `is_current=false` and `superseded_at`. Event payloads must never include the three reference IDs, notes, reasons or actor IDs. The recipient-specific projection resolves the current reference visibility from the database. If the scanner encounters a child event before its Task root is in the device cache manifest, invalidate the feed and require replacement snapshot. Snapshot ordering must place Task roots before workforce requirement rows.

Implementation is now complete as a read-only server projection. The policy is registered as task_workforce_requirement; its resolver joins the parent Task and applies the same project-scoped tasks.read query. The three optional catalogue references are independently resolved in batch and included only when the recipient has the matching company-level permission and the definition belongs to the same company. Missing optional refs use none; present but unauthorised refs use restricted. No catalogue names, descriptions or definition metadata are copied.

The serializer contains the operational demand fields and every version as a separate row. Notes, supersede reasons, actor identities and catalogue IDs are excluded from outbox payloads. Create emits a safe create marker; revise emits an update for the old version and a create for the replacement in the same transaction; end emits a safe update. Snapshot and delta services resolve the same recipient-specific projection, and the delta scanner requires the parent Task root in the current device manifest. The entity is read-only, Android-disabled and inbound-disabled. The policy fingerprint includes the effective permission grants, so changes to any catalogue permission require a new snapshot epoch. There is no employee-reference date-boundary dependency in this aggregate.

Tests cover exact serializer/registry equality, all three restricted and visible reference states, free-text and actor-field exclusion, policy read-only/Android-disabled behaviour, permission-catalogue registration, and real API create/revise/end event order and payload safety. The full backend suite passed with 325 tests; the additional outbox lifecycle assertion was then run directly and passed. No schema migration was needed.

### 13.14 Progress updates and completion reports: defer narrative delivery

The Task reporting children are deliberately not admitted to sync yet. `OperationalTaskProgressUpdate` is append-only and its operational value is carried primarily by free-text fields: work completed, remaining work, workforce changes, machinery used, materials consumed, difficulties and comments. It also has a reported employee reference and a reporting membership/user identity. Removing all narrative fields would leave a thin timestamp/sequence shell with little operational value; copying the narratives would create an unbounded classification problem because users can enter personnel, medical, safety, disciplinary or other restricted information in ordinary text. Do not replicate the raw progress-update row or its online response schema.

`OperationalTaskCompletionReport` is versioned and contains work performed, outstanding items, completion comments, evidence summary, reporter identity, optional reporter employee reference, verification decision actor, decision timestamp and decision reason. The decision lifecycle (`pending_verification`, `verified`, `returned`, `not_required`) is operationally meaningful, but the report's narrative and evidence fields are not safe for general task readers. A future narrowly defined completion-decision aggregate could be considered, but it must be separate from the report body, must not reveal reporter/decision-maker identities, and must not imply that evidence or completion narrative is available offline. It also needs explicit event coverage for report creation and every verification/return transition; current Task status events are not a substitute for report-decision events.

For both reporting entities, any future employee reference must be independently redacted using `employees.read` for the exact employee, with explicit `none` versus `restricted` states. Parent Task project scope and parent-cache checks remain mandatory. Until a narrow operational purpose and a safe field allowlist are established, keep both entities out of the sync registry. Do not create an event that serializes their raw model fields, and do not enable Android delivery.

### 13.15 Existing online Task read API: separate security-hardening item

The sync projection intentionally redacts information that the current online Task API returns to a caller with only tasks.read. This remains an existing API exposure and is not solved by sync filtering. The current OperationalTaskRead response includes user/actor identifiers (issuing_authority_user_id, created_by_user_id, acknowledgement/block/suspension/cancellation/verification actors), acknowledgement notes, block/suspension/cancellation reasons, and direct responsible_employee_id. The status-history response includes changed_by_user_id and free-text reason; assignment history includes previous/new employee IDs, assigned_by_user_id and reason.

The collaboration read schemas also expose more than the sync projection: contributors return employee IDs, contribution roles, notes, actor IDs and end reasons; dependencies return reason text and creator/ender user IDs. Workforce-requirement reads return catalogue IDs, notes, creator/superseder user IDs and supersede reasons. Progress-update reads expose reporter user/employee IDs and all operational narratives; completion-report reads expose reporter and decision-maker IDs, employee IDs, completion/evidence narratives and decision reasons. These routes currently use project-scoped tasks.read for their read gate.

Do not silently change these response contracts as part of the sync work. Before handheld rollout, complete a separate online API security design and tests. Candidate approach: keep tasks.read for the operational task view, add a narrowly defined tasks.audit.read for actor identities and lifecycle/audit reasons, and independently apply employees.read to employee references. Consider separate audit/detail endpoints or an explicitly versioned response contract rather than conditionally omitting established fields from existing responses. Free-text notes and narratives need their own classification decision; an audit permission alone should not automatically make medical, payroll, disciplinary or other restricted content safe to expose. The review should include task root, status/assignment history, contributors, dependencies, workforce requirements, progress updates and completion reports.

Until that hardening decision is implemented, do not treat the online Task response schemas as safe DTOs for Android. The sync-specific allowlists remain the only approved device projection definitions, and all Android delivery flags remain disabled.

## 14. Online Task API read-authorisation hardening plan

### 14.1 Problem statement

The existing online Task API gates root and child read routes with project-scoped tasks.read, but several response schemas also expose employee identifiers, membership/user actor identifiers, operational reasons and free-text narratives. The sync projection is intentionally narrower, but that does not protect the online API. The current routes are versioned /api/v1 and their response contracts should not be silently changed while client development is pending.

The existing generic audit.read permission is for audit records. It should not implicitly grant access to Task actor identities or lifecycle reasons, and tasks.read should not imply employee-directory access.

### 14.2 Permission separation

Adopt four independent dimensions:

1. tasks.read remains the project-scoped gate for operational Task facts and workflow structure.
2. employees.read remains the gate for employee UUID references. Apply the existing employee scope resolver to each referenced employee, not merely a company-wide permission check. A caller must be allowed to see the specific employee in the relevant company.
3. tasks.audit.read is a new project-scoped permission for actor/membership identifiers and audit-oriented lifecycle metadata. It is distinct from generic audit.read. It must not grant employee profiles.
4. tasks.notes.read is a new project-scoped permission for operational free-text notes, explanations and narratives. It must not grant actor identities or employee profiles.

Both new permissions are included in the global company_admin template. Existing company-owned roles are not silently modified. Administrators should use the existing role-template preview/reconciliation workflow to adopt these new baseline grants while preserving deliberate local permission changes. Legacy roles without a recorded template baseline require explicit review.

The company_admin template may receive all four permissions. Ordinary roles receive only the dimensions they need. Project scope for the two new Task permissions must be evaluated against the saved Task/project, using the same record-level scope rules as tasks.read.

### 14.3 Field classification

Task root:
- Keep under tasks.read: task identifiers, project ID, task code, title, category, priority, schedule, duration, workflow flags, status, lifecycle timestamps, and created/updated timestamps.
- Gate description, expected outcome and completion criteria with tasks.notes.read. These are free-text operational narratives, not controlled task metadata.
- Gate responsible_employee_id with employees.read and the employee record-level scope resolver. If hidden, return null, not the UUID.
- Gate issuing_authority_user_id, created_by_user_id, acknowledged_by_user_id, blocked_by_user_id, suspended_by_user_id, cancelled_by_user_id and verified_by_user_id with tasks.audit.read. Keep lifecycle timestamps visible under tasks.read.
- Gate acknowledgement_note, blocked_reason, suspension_reason and cancellation_reason with tasks.notes.read. These values are user-entered free text and must not be treated as a safe place for medical, payroll, disciplinary or other restricted personnel data.

Status history:
- Keep IDs, task ID, previous/new status and changed_at under tasks.read.
- Gate changed_by_user_id with tasks.audit.read.
- Gate reason with tasks.notes.read.

Assignment history:
- Keep IDs, task ID and assigned_at under tasks.read.
- Gate previous_employee_id and new_employee_id independently with employees.read and record-level employee scope. A hidden previous employee becomes null; a hidden new employee should not be silently represented as an ordinary assignment. Include explicit visibility markers or suppress the record when the current employee cannot be resolved. The implementation must choose and test one unambiguous contract before coding.
- Gate assigned_by_user_id with tasks.audit.read.
- Gate reason with tasks.notes.read.

Contributors:
- Keep contributor/task identity, added_at, ended_at and non-sensitive workflow state under tasks.read.
- Gate employee_id with employees.read and record-level employee scope. If the referenced employee is hidden, retain the operational contributor row but return a null employee_id with an explicit restricted visibility marker. This preserves the child record's lifecycle without disclosing the employee identity, and keeps the API contract consistent with Task assignment history and sync projections.
- Gate added_by_user_id and ended_by_user_id with tasks.audit.read.
- Gate notes and end_reason with tasks.notes.read.
- contribution_role is a controlled operational label only if validated against a bounded vocabulary. Until then, treat it as user-entered text and gate it with tasks.notes.read.

Dependencies:
- Keep dependency IDs, endpoint Task IDs, relationship_type, lag_days, is_active and timestamps under tasks.read, provided both endpoint Tasks are visible in the same project scope.
- Gate created_by_user_id and ended_by_user_id with tasks.audit.read.
- Gate reason and end_reason with tasks.notes.read.

Workforce requirements:
- Keep headcount, levels, dates, hours, supervision flag, version and current-state fields under tasks.read.
- Gate each catalogue UUID independently using positions.read, competencies.read and authorisations.read, plus same-company definition resolution. Follow the sync projection pattern: null + explicit visibility marker when a referenced definition exists but is hidden; null + none marker when the optional reference is absent.
- Gate created_by_user_id and superseded_by_user_id with tasks.audit.read.
- Gate notes and supersede_reason with tasks.notes.read.

Progress updates:
- Keep update number, reported_at, revised completion estimate and timestamps under tasks.read.
- Gate reported_by_user_id with tasks.audit.read.
- Gate reported_by_employee_id with employees.read and record-level employee scope.
- Gate work_completed, remaining_work, workforce_changes, machinery_used, materials_consumed, difficulties and comments with tasks.notes.read. These narratives are not automatically safe merely because they are operational.

Completion reports:
- Keep report number, actual completion time, reported time, verification_required, status and timestamps under tasks.read.
- Gate reported_by_user_id and decision_by_user_id with tasks.audit.read.
- Gate reported_by_employee_id with employees.read and record-level employee scope.
- Gate work_performed, outstanding_items, completion_comments, evidence_summary and decision_reason with tasks.notes.read.

### 14.4 Free-text handling rule

tasks.notes.read is an access-control boundary, not a content-classification substitute. The application must explicitly prohibit storing medical information, payroll details, disciplinary records, private employee matters, passwords, access tokens or other restricted personnel/security information in Task descriptions, notes, reasons, progress narratives or completion evidence. Those data types require their own authorised workflows and storage locations.

Where an operational note is needed for the task record, it should describe work, equipment, materials, schedule, safety controls or project execution facts. The permission does not make inappropriate content appropriate to store. Free-text Task description, expected outcome and completion criteria are subject to the same boundary as progress narratives and reasons.

### 14.5 API contract strategy

Do not mutate the current /api/v1 response shapes silently. The preferred implementation is to introduce permission-aware response construction while preserving field names and types, with hidden optional values returned as null and explicit visibility markers for employee/catalogue references where null could be ambiguous. Existing actor UUID fields are non-null in several schemas, so changing them to optional is a contract change and must be documented and tested.

Repository inspection found no Task API consumers in the current Web Client and no Android/Flutter client implementation consuming these routes. The Task API contract is therefore treated as pre-release within this repository, and the permission-aware response contract is implemented in /api/v1 before the first handheld/client rollout. This does not establish whether an external, separately maintained client exists; any such consumer must be checked before deployment.


### 14.6 Implementation sequence

1. Confirm no deployed client depends on the current response contract; inspect repository/client inventory and deployment documentation.
2. Add tasks.audit.read and tasks.notes.read to the permission catalogue and company_admin template. Add tests that prove neither is implied by tasks.read or generic audit.read.
3. Build shared helpers for project-scoped permission checks, employee-reference resolution and permission-aware Task response construction. Batch employee visibility checks for collection routes to avoid N+1 queries.
4. Implement Task root first, then status/assignment history, contributors/dependencies, workforce requirements, progress updates and completion reports.
5. For every route, test company isolation, project scope, independent permission grants, null/visibility semantics, hidden employee behaviour, and absence of accidental leakage through nested/related objects.
6. Preserve write permissions and write payloads unless a separate issue is found. Read redaction must not alter operational state transitions.
7. Re-run the full suite, review response contract changes, and only then update sync/handheld readiness documentation.

### 14.7 Rollout restriction

Until this work is implemented and tested, the online Task API must not be treated as a safe handheld DTO source. Android delivery for Task and all child aggregates remains disabled. The explicit sync projections remain separate allowlists and are not replaced by online API schemas.

### 14.8 Initial implementation checkpoint — 3 December 2026

Repository inspection found the current web client consumes authentication, company, project, site and employee endpoints, but contains no Task route usage. No Flutter or Android client source tree is present. There is no repository evidence of a deployed Task API consumer. The Task response contract is therefore being hardened in the existing v1 API before a Task client is introduced.

Implemented:
- Added independent project-scoped permissions tasks.audit.read and tasks.notes.read. Generic audit.read does not substitute for tasks.audit.read.
- Added a shared permission-aware Task response serializer used by Task root, status history, assignment history, contributors, dependencies, progress updates, completion reports and workforce requirements, including mutation responses that return those DTOs.
- Actor/membership UUIDs are nulled unless tasks.audit.read is held.
- Free-text reasons, notes, contributor role labels, progress narratives and completion narratives are nulled unless tasks.notes.read is held.
- Employee UUID references are checked in a batch through the existing assignment-scoped employees.read resolver. Hidden references return null with a restricted visibility marker; absent optional references return null with none.
- Plan revision, stage and activity references require project-scoped operational_plans.read. Project-location references require project-scoped project_locations.read.
- Position, competency and authorisation definition references require their independent company-scoped catalogue permissions and same-company definition resolution. Hidden references return null with a restricted marker; absent references return null with none.
- Response schemas now allow null for fields that are intentionally redacted and expose explicit visibility markers for references where null would otherwise be ambiguous.
- Added an integration test proving tasks.read still permits the operational task view while audit actors, notes, employee UUIDs and catalogue UUIDs are independently hidden. It also proves generic audit.read does not grant Task audit visibility.

Validation at this checkpoint: focused Task tests passed (26 passed, 300 deselected); the new permission-redaction integration test passed. Full backend suite was running at the time this checkpoint was written.

Deployment note: the existing SPETD company_admin role is a legacy unlinked role. A dry-run of the safe role-template reconciler reported it as unlinked. Its current grants omit 13 permissions, including the two new Task read permissions and several previous sync/inventory additions. No role grants were changed. Do not automatically adopt or reconcile this legacy role: review its intended local revocations first. New installations and company_admin roles created from the current template receive the new permissions. Existing deployments need a deliberate, reviewed role migration before administrators expect the additional Task details to appear.

Android delivery remains disabled. This online API hardening does not enable any sync policy.

### 14.8 Implementation outcome (2026-12-03)

The permission-aware response policy is implemented in app/services/task_read_access.py and applied to Task root, status history, assignment history, contributors, dependencies, workforce requirements, progress updates and completion reports.

- Added independent project-scoped tasks.audit.read and tasks.notes.read permissions. Neither is implied by tasks.read or generic audit.read.
- Employee UUIDs are checked through the existing assignment-scoped employees.read resolver. Hidden references return null with explicit restricted markers; absent references use none.
- Plan revision, stage, activity and project-location references use their own project-scoped read permissions. Position, competency and authorisation catalogue references use their own company-level permissions and same-company definition checks.
- Actor IDs and audit-oriented user references are nulled unless tasks.audit.read is granted.
- Free-text descriptions, expected outcomes, completion criteria, notes, reasons, progress narratives and completion evidence are nulled unless tasks.notes.read is granted.
- Collection serializers batch employee and catalogue reference checks rather than issuing one query per row.
- Existing company-owned roles are not silently changed. The global company_admin template has both new permissions; existing template-linked roles should use safe template reconciliation. Unlinked legacy roles require explicit review.
- The access-control catalogue was synchronised in the local development database. No Alembic migration or table change was required.
- Integration coverage exercises root, status history, assignment history, contributors, workforce requirements, progress updates and completion reports with the independent permissions removed. Generic audit.read remains granted during the test and does not reveal Task actors.
- Final backend suite: 326 passed. Focused catalogue and redaction tests: 5 passed. compileall, git diff --check and alembic check passed; Alembic reported no new upgrade operations.
- Android delivery policies remain disabled. This work hardens the online API but does not authorise handheld rollout.
