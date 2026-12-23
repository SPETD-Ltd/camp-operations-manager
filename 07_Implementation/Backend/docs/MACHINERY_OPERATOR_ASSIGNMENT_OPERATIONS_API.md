# Machinery Operator Assignment Operations API

## Purpose

Provides company-scoped operator assignment and history for machinery assets, reusing existing operator assignment and employee authorisation records.

## Endpoints

- GET /api/v1/companies/{company_id}/machinery/assets/{asset_id}/operator-assignments: current assignments by default; include_history=true returns history. Bounded limit and offset are supported.
- POST /api/v1/companies/{company_id}/machinery/assets/{asset_id}/operator-assignments: assigns an independent, supervised, trainee or relief operator.
- POST /api/v1/companies/{company_id}/machinery/assets/{asset_id}/operator-assignments/{assignment_id}/end: ends an open assignment.

## Safety and validation

- Only active assets, machinery types and employees can be assigned.
- Independent and relief assignments require a selected current authorisation when the machinery type requires authorisation.
- Every configured required machinery-type authorisation must be held at the exact required level. Level matching is case-insensitive; no hierarchy is inferred.
- Supervised and trainee assignments require a different active supervisor with current authorisation covering the same machinery type and period.
- Authorisations must be active, effective at assignment start, unexpired through a finite assignment end, and linked to an active equipment-type definition.
- Employee assignment periods cannot overlap across machinery assets.
- Writes require machinery.manage, capture the assigning user and create audit events. Reads require machinery.read.

## Boundaries

No new tables or migrations. No payroll time capture, utilisation calculation, automatic roster generation, inventory movements or sync-policy changes. Production sync remains disabled.

## Focused validation

./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q

## Company-wide operator assignment roster

`GET /api/v1/companies/{company_id}/machinery/operator-assignments` supports optional `machinery_type_id` filtering. The machinery type must belong to the company or the request returns HTTP 404. The filter matches assignments through their machinery asset and can be combined with employee, nominated supervisor, asset, assignment type and effective-time filters. Inactive historical machinery types remain valid filter targets for historical records. Existing bounded `limit` and `offset` pagination is retained.


The company-wide roster also supports `operator_is_active=true|false` to filter by the operator employee's current active/inactive employment record. This is a current employee-status filter, even when `include_history=true` is used; it does not rewrite or reinterpret the historical assignment lifecycle.


The company-wide roster also supports `supervisor_is_active=true|false` to filter assignments by the nominated supervisor employee's current active/inactive employment record. This is a current-status filter, including when `include_history=true`; it does not imply historical employment status or prove that the nominated supervisor was physically present.


The company-wide roster also accepts `authorisation_id` and `supervisor_authorisation_id` filters. Each identifier must reference an authorisation record belonging to the requested company or the request returns HTTP 404. The first matches the operator's recorded authorisation; the second matches the nominated supervisor's recorded authorisation. These filters identify the evidence linked to an assignment and do not independently recalculate authorisation validity or imply attendance or supervision.


The company-wide roster also accepts `asset_lifecycle_status`, restricted to `active`, `retired`, `disposed`, `sold` or `lost`. It filters assignments through the linked asset's current stored `lifecycle_status`, including with `include_history=true`. This is the asset's legal/administrative lifecycle classification, not its operational status, readiness, serviceability or safety state.

The company-wide roster also accepts `operator_authorisation_status` and `supervisor_authorisation_status`, each restricted to `active`, `suspended` or `withdrawn`. These filters match the current status stored on the exact authorisation record linked to the assignment. They remain current grant-status filters when `include_history=true`; they do not reconstruct grant status at the historical assignment date, treat expiry as a status, or independently determine whether an assignment was valid when made.


The company-wide roster also accepts `operator_authorisation_expires_on_or_before` and `supervisor_authorisation_expires_on_or_before` as ISO dates. Each filter matches assignments whose exact recorded operator or supervisor authorisation has a non-null `expiry_date` on or before the supplied date. These filters expose the current stored expiry date, including when assignment history is requested; they do not reconstruct expiry information as it stood on a historical assignment date. Grants without an expiry date are not matched. Invalid date values return HTTP 422.

## Authorisation definition filters

The company-wide roster accepts optional `operator_authorisation_definition_id` and `supervisor_authorisation_definition_id` UUID filters. Each identifier must refer to an authorisation definition in the requested company; unknown or foreign definitions return HTTP 404. The filter resolves the exact authorisation grant recorded on the assignment and matches its `authorisation_definition_id`. It reports the grant's definition, not a fresh validity assessment, and composes with the existing grant-ID, status and expiry filters.

## Authorisation level filters

The company-wide roster accepts optional `operator_authorisation_level` and `supervisor_authorisation_level` string filters (1–50 characters). Each is an exact, case-sensitive match against the `authorisation_level` stored on the grant linked to the corresponding assignment role. These filters do not rank levels, infer equivalence, or establish an authorisation hierarchy. They compose with grant identity, definition, status and expiry filters.


## Authorisation expiry-presence filters

The company-wide roster accepts optional boolean filters `operator_authorisation_has_expiry` and `supervisor_authorisation_has_expiry`. `true` matches assignments whose exact linked operator or supervisor grant has a non-null current `expiry_date`; `false` matches only linked grants whose current `expiry_date` is null. Assignments without a grant linked for that role are not treated as grants without expiry. These filters expose current stored grant metadata, including for historical assignment results, and do not reconstruct historical expiry state or change grant validity/status.


## Authorisation effective-date filters

The company-wide roster accepts `operator_authorisation_effective_on_or_after`, `supervisor_authorisation_effective_on_or_after`, `operator_authorisation_effective_on_or_before` and `supervisor_authorisation_effective_on_or_before` as ISO dates. Each matches the exact linked grant's recorded `effective_start_date` inclusively against the supplied lower or upper bound. These remain current stored grant-date filters when assignment history is requested; they do not reconstruct historical grant metadata or independently recalculate validity. Invalid dates return HTTP 422.


## Authorisation grant-reason filters

The company-wide roster accepts optional `operator_authorisation_reason_contains` and `supervisor_authorisation_reason_contains` text filters (1–200 characters). Each performs a case-insensitive substring match against `grant_reason` on the exact authorisation grant linked to the corresponding assignment role. Leading and trailing whitespace is ignored; whitespace-only values return HTTP 422. SQL wildcard characters in the supplied text are treated literally. These filters expose current stored grant rationale, including for historical assignment results, and do not reconstruct historical grant text or independently determine grant validity.


## Authorisation scope-type filters

The company-wide roster accepts `operator_authorisation_scope_type` and `supervisor_authorisation_scope_type` with the exact values `activity`, `equipment_type`, `site` or `project`. Each matches the `scope_type` recorded on the exact linked authorisation grant for that assignment role. These filters expose current stored grant scope, including for historical assignment results; they do not infer scope from scope codes, sites, projects, machinery types or assignment context, and do not independently determine grant validity. Invalid values return HTTP 422.


## Authorisation scope-code filters

The company-wide roster accepts optional `operator_authorisation_scope_code` and `supervisor_authorisation_scope_code` text filters (1–100 characters). Each performs an exact, case-sensitive match against `scope_code` on the exact linked authorisation grant for that assignment role. These filters expose current stored grant scope codes, including for historical assignment results; they do not interpret, normalize or infer the meaning of a code, and do not independently determine grant validity. A missing linked grant is not matched. Invalid or whitespace-only values return HTTP 422.


## Authorisation scope-code filters

The company-wide roster accepts `operator_authorisation_scope_code` and `supervisor_authorisation_scope_code` text filters (1–200 characters). Each performs an exact match against `scope_code` on the exact linked authorisation grant for that assignment role. Leading and trailing whitespace is ignored; whitespace-only values return HTTP 422. These filters expose current stored grant scope codes, including for historical assignment results, and do not infer scope or independently determine grant validity.


## Authorisation site-scope filters

The company-wide roster accepts optional `operator_authorisation_site_id` and `supervisor_authorisation_site_id` UUID filters. Each site must belong to the requested company or the request returns HTTP 404. The filter matches the `site_id` stored on the exact linked authorisation grant for that assignment role. These filters expose current grant scope metadata, including for historical assignment results; they do not infer site scope from assignment location, project location or scope codes, and do not independently determine grant validity.


## Authorisation project-scope filters

The company-wide roster accepts optional `operator_authorisation_project_id` and `supervisor_authorisation_project_id` UUID filters. Each project must belong to the requested company or the request returns HTTP 404. The filter matches the `project_id` stored on the exact linked authorisation grant for that assignment role. These filters expose current grant scope metadata, including for historical assignment results; they do not infer project scope from assignment records, site locations or scope codes, and do not independently determine grant validity.


## Authorisation condition and restriction filters

The company-wide roster accepts four optional case-insensitive substring filters against the current text stored on the exact linked grant: `operator_authorisation_conditions_contains`, `supervisor_authorisation_conditions_contains`, `operator_authorisation_restrictions_contains` and `supervisor_authorisation_restrictions_contains`. Whitespace-only values return HTTP 422. SQL wildcard characters are treated literally. These filters expose current grant text, including for historical assignment results; they do not reconstruct historical grant text, interpret the content, or independently determine authorisation validity.


## Authorisation supporting-assessment filters

The company-wide roster accepts optional `operator_authorisation_assessment_id` and `supervisor_authorisation_assessment_id` UUID filters. Each identifier must reference a competency assessment belonging to the requested company or the request returns HTTP 404. The filter matches only when that exact assessment is recorded as `supporting_assessment_id` on the authorisation grant linked to the corresponding assignment role. It does not infer evidence from other assessments or treat an assessment as an authorisation decision. Historical assignment views expose the current supporting-assessment link stored on the grant.


## Authorisation supporting-assessment outcome filters

The company-wide roster accepts optional `operator_authorisation_assessment_outcome` and `supervisor_authorisation_assessment_outcome` filters. Supported exact outcomes are `demonstrated`, `developing`, `not_demonstrated` and `inconclusive`. Each filter evaluates only the competency assessment referenced by `supporting_assessment_id` on the corresponding linked operator or supervisor authorisation grant. A grant without a supporting assessment does not match. The assessment outcome is evidence only and does not independently establish, change or revoke an authorisation decision.

## Authorisation supporting-assessment method filters

The company-wide roster accepts optional `operator_authorisation_assessment_method` and `supervisor_authorisation_assessment_method` filters. Supported exact values are `direct_observation`, `practical_demonstration`, `supervised_operation`, `completed_work_review`, `technical_evaluation`, `formal_examination`, `external_qualification`, `team_leader_feedback` and `management_assessment`. Each filter evaluates only the `assessment_method` on the competency assessment referenced by `supporting_assessment_id` on the corresponding linked grant. A grant without a linked supporting assessment does not match. The method describes the recorded evidence-gathering approach and does not independently establish, change or revoke an authorisation decision.

## Authorisation supporting-assessment date filters

The company-wide roster accepts optional `operator_authorisation_assessment_assessed_on_or_after`, `operator_authorisation_assessment_assessed_on_or_before`, `supervisor_authorisation_assessment_assessed_on_or_after` and `supervisor_authorisation_assessment_assessed_on_or_before` ISO-date filters. Each filter evaluates the `assessed_at` timestamp on the competency assessment referenced by `supporting_assessment_id` on the exact grant linked to the corresponding assignment role. Date bounds are inclusive calendar dates interpreted in UTC; the upper bound includes the entire stated date. A grant without a linked supporting assessment does not match. If both bounds are supplied for one role, the lower date must not be later than the upper date or the request returns HTTP 422. These filters expose current linked assessment evidence, including for historical assignment results, and do not change or reconstruct authorisation effective dates or decisions.


## Authorisation supporting-assessment level filters

The company-wide roster accepts optional `operator_authorisation_assessment_level` and `supervisor_authorisation_assessment_level` text filters (1–50 characters). Each performs an case-insensitive exact match against `assessed_level` on the competency assessment referenced by `supporting_assessment_id` on the exact grant linked to the corresponding assignment role. Leading and trailing whitespace is ignored; whitespace-only values return HTTP 422. A grant without a linked supporting assessment, or an assessment without an assessed level, does not match. Assessed levels are evidence labels only: the filters do not establish a level hierarchy or translate assessment evidence into an authorisation decision.


## Authorisation supporting-assessment review-date filters

The company-wide roster accepts optional `operator_authorisation_assessment_review_on_or_after`, `operator_authorisation_assessment_review_on_or_before`, `supervisor_authorisation_assessment_review_on_or_after` and `supervisor_authorisation_assessment_review_on_or_before` ISO-date filters. Each filter evaluates the `next_review_date` recorded on the competency assessment referenced by `supporting_assessment_id` on the exact grant linked to the corresponding assignment role. Bounds are inclusive. If both bounds are supplied for one role, the lower date must not be later than the upper date or the request returns HTTP 422. Assessments with no next review date, and grants without a linked supporting assessment, do not match. These filters expose the recorded review date only; they do not schedule a review, create a reminder, or determine authorisation validity.


## Authorisation supporting-assessment assessor filters

The company-wide roster accepts optional `operator_authorisation_assessment_assessor_user_id` and `supervisor_authorisation_assessment_assessor_user_id` UUID filters. Each filter matches the `assessed_by_user_id` recorded on the competency assessment referenced by `supporting_assessment_id` on the exact grant linked to the corresponding assignment role. The assessor must have a company membership record; historical inactive memberships remain valid for attribution. A user without a membership in the requested company returns HTTP 404. These filters identify the recorded assessor only and do not imply an assessment authority hierarchy or independently establish an authorisation decision.

## Authorisation supporting-assessment assessor username filters

The company-wide roster accepts optional `operator_authorisation_assessment_assessor_username_contains` and `supervisor_authorisation_assessment_assessor_username_contains` filters (1–80 characters). Each performs a case-insensitive substring search against the username of the assessor recorded on the competency assessment linked through the exact corresponding operator or supervisor grant. The query is constrained to company memberships for the requested company, so usernames from unrelated companies cannot identify matching assignments. Leading and trailing whitespace is ignored; whitespace-only values return HTTP 422. These filters expose the assessor account username only and do not infer assessment authority or change authorisation decisions.


## Authorisation supporting-assessment assessor account-status filters

The company-wide roster accepts optional boolean `operator_authorisation_assessment_assessor_is_active` and `supervisor_authorisation_assessment_assessor_is_active` filters. Each evaluates the current `is_active` value of the user recorded as assessor on the competency assessment linked through the exact corresponding authorisation grant. The lookup is constrained to the requested company's membership records. These filters describe current account status, including when viewing historical assignments; they do not reconstruct the assessor's account status at the time of assessment or invalidate historical assessment attribution.


## Authorisation supporting-assessment assessor membership-status filters

The company-wide roster accepts optional boolean `operator_authorisation_assessment_assessor_membership_is_active` and `supervisor_authorisation_assessment_assessor_membership_is_active` filters. Each evaluates the current `is_active` value of the company-membership record for the assessor recorded on the competency assessment linked through the exact corresponding authorisation grant. These filters are distinct from the assessor user's account status. They report current membership status, including for historical assignment results, and do not reconstruct membership status at the time of assessment or remove historical attribution.


## Authorisation supporting-assessment competency-definition filters

The company-wide roster accepts optional UUID filters `operator_authorisation_assessment_competency_definition_id` and `supervisor_authorisation_assessment_competency_definition_id`. Each identifier must refer to a competency definition belonging to the requested company or the request returns HTTP 404. Each filter matches the competency definition recorded on the supporting assessment referenced by `supporting_assessment_id` on the exact grant linked to the corresponding assignment role. A grant without a linked supporting assessment does not match. These filters identify the competency evidence category and do not infer competency equivalence, assessment hierarchy or an authorisation decision.


## Authorisation supporting-assessment competency-definition code filters

The company-wide roster accepts optional exact-match filters `operator_authorisation_assessment_competency_definition_code` and `supervisor_authorisation_assessment_competency_definition_code` (1–50 characters). Each compares the supplied code with the company-scoped competency definition recorded on the supporting assessment referenced by `supporting_assessment_id` on the exact grant linked to the corresponding assignment role. Leading and trailing whitespace is ignored; whitespace-only values return HTTP 422. Matching is exact and case-sensitive. A grant without a linked supporting assessment does not match. Codes are company-defined identifiers and do not imply competency equivalence or an authorisation decision.


## Authorisation supporting-assessment findings filters

The company-wide roster accepts optional case-insensitive substring filters `operator_authorisation_assessment_findings_contains` and `supervisor_authorisation_assessment_findings_contains` (1–200 characters). Each filter searches the `findings` text on the competency assessment referenced by `supporting_assessment_id` on the exact corresponding operator or supervisor authorisation grant. Leading and trailing whitespace is ignored; whitespace-only values return HTTP 422. SQL wildcard characters in the supplied text are treated literally. Grants without a linked supporting assessment do not match. These filters identify assessments by their recorded findings; they do not interpret findings as an authorisation decision or alter the underlying evidence.


## Authorisation supporting-assessment observed-conditions filters

The company-wide roster accepts optional case-insensitive substring filters `operator_authorisation_assessment_observed_conditions_contains` and `supervisor_authorisation_assessment_observed_conditions_contains` (1–200 characters). Each filter searches the `observed_conditions` text on the competency assessment referenced by `supporting_assessment_id` on the exact corresponding operator or supervisor authorisation grant. Leading and trailing whitespace is ignored; whitespace-only values return HTTP 422. SQL wildcard characters in the supplied text are treated literally. Grants without a linked supporting assessment do not match. These filters locate recorded assessment context; they do not infer site conditions, competence, or an authorisation decision.


## Authorisation supporting-assessment competency-category filters

The company-wide roster accepts optional exact-match filters `operator_authorisation_assessment_competency_category_code` and `supervisor_authorisation_assessment_competency_category_code` (1–60 characters). Each filter matches the `category_code` on the competency definition referenced by the exact supporting assessment linked through the corresponding operator or supervisor authorisation grant. Matching is case-insensitive; surrounding whitespace is trimmed and whitespace-only values return HTTP 422. Grants without linked supporting assessments do not match. These filters classify the recorded competency definition only; they do not infer competence or alter authorisation validity.


### Competency definition name search filters

The company machinery operator-assignment roster accepts optional `operator_authorisation_assessment_competency_definition_name_contains` and `supervisor_authorisation_assessment_competency_definition_name_contains` filters. Each searches the `name` of the competency definition attached to the exact supporting assessment linked to the corresponding authorisation grant. Matching is case-insensitive substring search, company-scoped, trims surrounding whitespace, rejects whitespace-only values with HTTP 422, and treats SQL wildcard characters literally. A grant without a linked supporting assessment does not match. These filters do not infer competency equivalence or authorisation validity.


### Competency definition current-status filters

The company-wide machinery operator-assignment roster accepts optional boolean filters `operator_authorisation_assessment_competency_definition_is_active` and `supervisor_authorisation_assessment_competency_definition_is_active`. Each matches the current `is_active` value on the competency definition referenced by the exact supporting assessment linked through the corresponding authorisation grant. These filters report current definition-catalogue status, including for historical assignment rows; they do not reconstruct historical catalogue status, alter assessment evidence, or establish competency equivalence or authorisation validity. Grants without linked supporting assessments do not match. No migration is required.


## Authorisation supporting-assessment limitations filters

The company-wide roster accepts optional case-insensitive substring filters `operator_authorisation_assessment_limitations_contains` and `supervisor_authorisation_assessment_limitations_contains` (1–200 characters). Each filter searches the `limitations` text on the competency assessment referenced by `supporting_assessment_id` on the exact corresponding operator or supervisor authorisation grant. Leading and trailing whitespace is ignored; whitespace-only values return HTTP 422. SQL wildcard characters in the supplied text are treated literally. Grants without a linked supporting assessment do not match. These filters locate recorded assessment limitations; they do not independently determine operational restrictions or authorisation validity.


## Authorisation supporting-assessment recommended-development filters

The company-wide roster accepts optional case-insensitive substring filters `operator_authorisation_assessment_recommended_development_contains` and `supervisor_authorisation_assessment_recommended_development_contains` (1–200 characters). Each filter searches the `recommended_development` text on the competency assessment referenced by `supporting_assessment_id` on the exact corresponding operator or supervisor authorisation grant. Leading and trailing whitespace is ignored; whitespace-only values return HTTP 422. SQL wildcard characters in the supplied text are treated literally. Grants without a linked supporting assessment do not match. These filters locate recorded development recommendations only; they do not establish competence or authorisation validity.


## Authorisation supporting-assessment follow-up-action filters

The company-wide roster accepts optional case-insensitive substring filters `operator_authorisation_assessment_follow_up_action_contains` and `supervisor_authorisation_assessment_follow_up_action_contains` (1–200 characters). Each filter searches the `follow_up_action` text on the competency assessment referenced by `supporting_assessment_id` on the exact corresponding operator or supervisor authorisation grant. Leading and trailing whitespace is ignored; whitespace-only values return HTTP 422. SQL wildcard characters in the supplied text are treated literally. Grants without a linked supporting assessment do not match. These filters locate recorded follow-up actions only; they do not establish that an action was completed or alter authorisation validity.


## Authorisation supporting-assessment evidence-summary filters

The company-wide roster accepts optional case-insensitive substring filters `operator_authorisation_assessment_evidence_summary_contains` and `supervisor_authorisation_assessment_evidence_summary_contains` (1–200 characters). Each filter searches the `evidence_summary` text on the competency assessment referenced by `supporting_assessment_id` on the exact corresponding operator or supervisor authorisation grant. Leading and trailing whitespace is ignored; whitespace-only values return HTTP 422. SQL wildcard characters in the supplied text are treated literally. Grants without a linked supporting assessment do not match. These filters locate recorded evidence summaries only; they do not independently assess evidence sufficiency, competence or authorisation validity.


## Authorisation supporting-assessment predecessor filters

The company-wide roster accepts optional exact UUID filters `operator_authorisation_assessment_previous_assessment_id` and `supervisor_authorisation_assessment_previous_assessment_id`. Each filter matches assignments whose exact role-specific authorisation grant links to a current supporting competency assessment whose `previous_assessment_id` equals the supplied assessment UUID. The referenced predecessor must exist within the requested company or the request returns HTTP 404. A predecessor is a recorded assessment-history link only; it does not imply that the current assessment supersedes, invalidates or confirms the predecessor beyond the stored relationship.


## Authorisation supporting-assessment predecessor-presence filters

The company-wide roster accepts optional boolean filters `operator_authorisation_assessment_has_previous_assessment` and `supervisor_authorisation_assessment_has_previous_assessment`. Each filter selects assignments whose exact role-specific supporting competency assessment either has (`true`) or does not have (`false`) a recorded `previous_assessment_id`. Grants without a linked supporting assessment do not match either value. This reports the stored history-link presence only; it does not infer assessment equivalence, supersession, competence or authorisation validity.


## Supporting competency-definition description filters

The company-wide roster accepts `operator_authorisation_assessment_competency_definition_description_contains` and `supervisor_authorisation_assessment_competency_definition_description_contains`. Each performs a case-insensitive literal substring search against the description of the competency definition attached to the exact supporting assessment linked through the corresponding role-specific authorisation grant. Surrounding whitespace is trimmed; blank values return HTTP 422; SQL wildcard characters are treated literally. Matching remains company-scoped. A missing supporting assessment or a definition without a matching description does not match.


## Authorisation supporting-assessment review-date presence filters

The company-wide roster accepts optional boolean filters `operator_authorisation_assessment_has_next_review_date` and `supervisor_authorisation_assessment_has_next_review_date`. Each evaluates whether the exact role-specific supporting competency assessment linked through the corresponding authorisation grant has a recorded `next_review_date`. A value of `true` selects assessments with a date; `false` selects assessments where the date is null. Grants without a linked supporting assessment do not match either value. These filters report recorded review-date presence only; they do not schedule reviews, create reminders or determine authorisation validity.


## Authorisation supporting-assessment follow-up-action presence filters

The company-wide roster accepts optional boolean filters `operator_authorisation_assessment_has_follow_up_action` and `supervisor_authorisation_assessment_has_follow_up_action`. Each evaluates whether the exact role-specific supporting competency assessment linked through the corresponding authorisation grant has a non-null `follow_up_action`. A value of `true` selects assessments with a recorded value; `false` selects assessments where the field is null. Grants without a linked supporting assessment do not match either value. These filters report recorded field presence only and do not create, schedule or complete follow-up work.


## Authorisation supporting-assessment limitations presence filters

The company-wide roster accepts optional boolean filters `operator_authorisation_assessment_has_limitations` and `supervisor_authorisation_assessment_has_limitations`. Each evaluates whether the exact role-specific supporting competency assessment linked through the corresponding authorisation grant has a non-null `limitations` value. A value of `true` selects assessments with recorded limitations; `false` selects assessments where the field is null. Grants without a linked supporting assessment do not match either value. These filters report recorded field presence only; they do not independently impose operational restrictions or determine competence or authorisation validity.

## Authorisation supporting-assessment evidence-summary presence filters

The company-wide roster accepts optional boolean filters `operator_authorisation_assessment_has_evidence_summary` and `supervisor_authorisation_assessment_has_evidence_summary`. Each evaluates whether the exact role-specific supporting competency assessment linked through the corresponding authorisation grant has a non-null `evidence_summary`. A value of `true` selects assessments with a recorded summary; `false` selects assessments where the field is null. Grants without a linked supporting assessment do not match either value. These filters report recorded evidence-summary presence only and do not assess evidence quality or determine competence or authorisation validity.


## Authorisation supporting-assessment recommended-development presence filters

The company-wide roster accepts optional boolean filters `operator_authorisation_assessment_has_recommended_development` and `supervisor_authorisation_assessment_has_recommended_development`. Each evaluates whether the exact role-specific supporting competency assessment linked through the corresponding authorisation grant has a non-null `recommended_development`. A value of `true` selects assessments with a recorded value; `false` selects assessments where the field is null. Grants without a linked supporting assessment do not match either value. These filters report recorded development guidance only; they do not create training, establish competence or determine authorisation validity.


## Authorisation supporting-assessment observed-conditions presence filters

The company-wide roster accepts optional boolean filters `operator_authorisation_assessment_has_observed_conditions` and `supervisor_authorisation_assessment_has_observed_conditions`. Each evaluates whether the exact role-specific supporting competency assessment linked through the corresponding authorisation grant has a non-null `observed_conditions` value. A value of `true` selects assessments with recorded observed conditions; `false` selects assessments where the field is null. Grants without a linked supporting assessment do not match either value. These filters report recorded assessment context only; they do not establish competence or determine authorisation validity.

## Authorisation supporting-assessment findings presence filters

The company-wide roster accepts optional boolean filters `operator_authorisation_assessment_has_findings` and `supervisor_authorisation_assessment_has_findings`. Each evaluates whether the exact role-specific supporting competency assessment linked through the corresponding authorisation grant has non-blank `findings` text. A value of `true` selects grants whose linked supporting assessment has recorded findings; `false` selects grants without a linked supporting assessment. Findings are mandatory non-blank text on every valid assessment, so an assessment cannot represent absent findings. These filters locate recorded assessment findings only; they do not establish competence, evidence sufficiency or authorisation validity.

The company-wide operator assignment roster also accepts separate `operator_authorisation_is_expired` and `supervisor_authorisation_is_expired` boolean filters. Expiry is evaluated against the server's current calendar date: a grant is expired only when its recorded expiry date is earlier than today. A date equal to today is not expired. The false filter also includes grants with no expiry date. These filters report recorded expiry-date state only and do not replace or override the grant's status.
