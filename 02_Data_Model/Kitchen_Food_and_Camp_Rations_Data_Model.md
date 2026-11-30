# DM-007 — Kitchen, Food and Camp Rations Data Model

**Project:** Camp Operations Manager  
**Document ID:** DM-007  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Document type:** Logical data model  
**Related documents:** DM-001, DM-002, DM-005, DM-006, DM-019, DM-020, ARC-001, SEC-001 and SYNC-001

---

## 1. Purpose

This document defines the logical data model for camp kitchens, food supplies, ration management, meal preparation and food-related operational records.

The system must support the practical operation of kitchens serving company employees at multiple camps.

It must make it easy for cooks to communicate requirements, receive supplies, manage food availability and report problems.

The model must integrate with inventory and purchasing without forcing cooks to operate a complicated warehouse or accounting system.

It must also support future reporting of food costs and consumption by camp.

---

## 2. Core Design Principles

### 2.1 Simple kitchen operations

Kitchen workflows must be straightforward and suitable for the people actually using them.

The system must not assume that every cook can read or write English or comfortably use a conventional text-heavy application.

### 2.2 Picture-led interface

The cook interface must primarily use:

- Recognisable photographs.
- Large visual buttons.
- Clear icons.
- Simple actions.
- Minimal written instructions.
- Voice input and playback where useful.

A cook should be able to communicate a shortage or request without having to write a formal report.

### 2.3 Language support

The kitchen interface must support the languages needed by the actual users.

Pijin and English are essential company-wide.

Brian requires Chinese and English support for his purchasing responsibilities.

Translations must be human-reviewed, particularly where an incorrect translation could cause a wrong purchase or misunderstanding.

### 2.4 Separation of responsibilities

Cooks are responsible for kitchen operations and identifying food requirements.

Brian handles ordinary food purchasing within his delegated authority.

General Managers retain oversight and approval of unusual purchases or matters outside delegated authority.

The storekeeper controls warehouse stock where applicable.

These responsibilities must not be confused.

### 2.5 Practical stock control

Food supplies must be connected to the central inventory model where useful.

However, the kitchen must not become dependent on precise warehouse-style stock counting for every ingredient consumed.

The system should record meaningful stock movements and shortages without creating excessive daily paperwork.

### 2.6 Future financial reporting

Food expenditure must eventually be attributable to the relevant camp.

The system should support allocation of shared food costs using average camp headcount, as previously discussed.

Formal accounting and final allocation rules remain part of the future financial design.

---

## 3. Kitchen and Camp Structure

### 3.1 Central kitchen identity

Each operating kitchen must have a permanent internal identity.

A kitchen record should contain:

- Kitchen ID.
- Kitchen name.
- Camp or operational location.
- Physical location.
- Responsible cook or cooks.
- Operational status.
- Relevant facilities and equipment.
- Supporting photographs.
- Notes.

The system must support multiple kitchens without treating them as separate companies.

### 3.2 Camp relationship

Each kitchen must be linked to its physical camp.

Camp 1 and Camp 2 remain part of one company and one overall operational system.

Kitchen records must support separate camp-level reporting and future consolidated company reporting.

### 3.3 Kitchen personnel

The system must link cooks to their central employee records.

It must not create separate employee identities for kitchen users.

The kitchen model should identify:

- Assigned cook.
- Other authorised kitchen personnel.
- Relevant responsibilities.
- Assignment dates.
- Current or inactive assignment.

These kitchen-role assignments describe the person responsible for kitchen duties over the stated period. They do not replace daily or temporary workforce allocations managed by DM-019, or task accountability and operational scheduling managed by DM-020.

Changes to employment status must follow the central employee model.

### 3.4 Kitchen equipment

Kitchen equipment may include:

- Cooking stoves.
- Ovens.
- Refrigerators.
- Freezers.
- Food preparation equipment.
- Cooking utensils.
- Storage containers.
- Other kitchen assets.

Durable company equipment should be linked to the appropriate central machinery or equipment records where applicable.

Ordinary utensils and consumable supplies should not require the same asset-management process as machinery.

---

## 4. Cook Responsibilities

### 4.1 Daily kitchen operations

Cooks are responsible for preparing meals and maintaining ordinary kitchen operations.

The system should support simple records of:

- Meal preparation.
- Food shortages.
- Required supplies.
- Deliveries received.
- Damaged or unsuitable food.
- Kitchen equipment problems.
- Relevant operational incidents.

The system must not require cooks to submit lengthy daily written reports.

### 4.2 Identifying food requirements

Cooks must be able to identify what food and supplies are needed.

They should be able to:

- Select a pictured item.
- Indicate the required quantity.
- Record an unusual request.
- Send a photograph.
- Record a short voice message.
- Report an item that is unavailable.

The system must allow simple requests without requiring knowledge of inventory codes or purchasing terminology.

### 4.3 Communication with Brian

Food requirements must be communicated to Brian through a simple workflow.

Brian purchases ordinary food and kitchen supplies within his delegated authority.

The system should present the request in Chinese and English, with photographs where appropriate.

The original cook request must remain available so that the purchased goods can be checked against what was actually requested.

### 4.4 Unusual purchases

Unusual purchases, significant quantities or new kitchen assets must be referred to a General Manager when outside Brian's delegated authority.

The system must make it clear when a request requires management attention.

### 4.5 No unnecessary administrative responsibility

Cooks must not be expected to:

- Approve company expenditure.
- Manage supplier accounts.
- Perform formal accounting.
- Maintain complex warehouse records.
- Calculate company food costs.
- Resolve purchasing disputes with suppliers.

The application must support their actual kitchen responsibilities.

---

## 5. Food Requirements and Requests

### 5.1 Request purpose

A food request records what the kitchen needs for its normal operation.

It must be simple enough for a cook to submit without understanding purchasing or inventory procedures.

### 5.2 Request information

A food request should support:

- Request ID.
- Kitchen and camp.
- Requesting cook.
- Date and time.
- Food or supply item.
- Photograph or visual reference.
- Requested quantity.
- Unit or package size, where known.
- Required date.
- Urgency.
- Short voice or written explanation.
- Current request status.

The system must not require cooks to know supplier product codes or formal item descriptions.

### 5.3 Request categories

Initial categories should include:

- Rice and staple foods.
- Meat and fish.
- Fresh vegetables.
- Fruit.
- Cooking oil and ingredients.
- Flour and baking supplies.
- Drinks and drinking water.
- Condiments and spices.
- Kitchen consumables.
- Cleaning and hygiene supplies.
- Cooking utensils and small equipment.
- Other kitchen requirements.

Categories and pictures must be configurable.

### 5.4 Request quantities

The interface should offer familiar quantities and packaging where possible.

Examples include:

- Bags.
- Cartons.
- Bottles.
- Tins.
- Packets.
- Kilograms.
- Litres.
- Individual items.

The system must distinguish packaging size from the actual stock measurement unit where relevant.

### 5.5 Recurring requirements

The system should support frequently requested items.

Cooks should be able to select familiar items rather than repeatedly create new descriptions.

Common requests may be presented as picture-based favourites.

However, recurring requests must not automatically become purchases. The purchaser must still review the actual requirement.

### 5.6 Request status

The kitchen interface should use simple understandable statuses, supported by pictures or colours:

- Sent.
- Being checked.
- Purchase arranged.
- On the way.
- Delivered.
- Partly delivered.
- Problem reported.
- Completed.

The underlying data must retain the detailed status history.

### 5.7 Clarification

If Brian cannot identify the requested item or quantity, he must be able to ask for clarification.

The cook should be able to respond with a photograph, voice message or simple selection.

The system must not silently guess what an unclear request means.

---

## 6. Food Purchasing and Delivery

### 6.1 Purchasing responsibility

Brian handles ordinary food purchases within his delegated authority.

The purchasing process must follow DM-006.

The kitchen module should not create a separate purchasing system.

### 6.2 Purchase confirmation

Where practical, the system should allow Brian to record:

- Items purchased.
- Actual quantities.
- Supplier.
- Purchase date.
- Actual prices.
- Receipt photograph.
- Items unavailable.
- Items requiring clarification or substitution.

The original cook request must remain linked to the purchase.

### 6.3 No unauthorised substitutions

If a requested food item is unavailable, Brian should seek clarification before purchasing a materially different substitute.

This is particularly important where the item, quantity or intended use matters.

The system should make it easy to show the cook a proposed alternative using a photograph and short explanation.

### 6.4 Delivery confirmation

Cooks must be able to confirm that food supplies have arrived.

The receiving workflow should support:

- Delivery date.
- Receiving cook.
- Items received.
- Quantity received.
- Missing items.
- Damaged or unsuitable items.
- Photographs.
- Voice comments.
- Confirmation of receipt.

A delivery confirmation must not imply that every item was correct or acceptable.

### 6.5 Partial deliveries

If only part of a request arrives, the system must record what was received and what remains outstanding.

The outstanding request must remain visible.

### 6.6 Food quality and condition

Cooks must be able to report:

- Spoiled food.
- Damaged packaging.
- Incorrect products.
- Insufficient quantity.
- Suspected storage problems.
- Other unsuitable supplies.

Photographs and voice reports should be supported.

Significant food-safety concerns must be escalated to management promptly.

### 6.7 Supplier and purchase history

Food purchases must contribute to the central supplier and purchasing history.

The kitchen module must not maintain separate duplicate supplier or price records.

---

## 7. Food Storage and Inventory Integration

### 7.1 Shared inventory model

Food stock should use the central inventory model defined in DM-005.

The system must not create a second independent stock register for the kitchen.

### 7.2 Kitchen storage locations

The system should support kitchen storage locations such as:

- Dry-food storage.
- Refrigerators.
- Freezers.
- General kitchen storage.
- Other designated locations.

The actual structure should remain practical and reflect the facilities available at each camp.

### 7.3 Stock recording

The system should support meaningful food stock receipts and movements.

However, it must not require cooks to count every ingredient after every meal.

The level of tracking should depend on the type of item and its operational importance.

### 7.4 Food expiry and condition

Where useful, the system should record:

- Expiry or best-before date.
- Delivery date.
- Storage location.
- Condition.
- Damaged or spoiled quantity.

Expiry tracking should be introduced where it provides a practical food-safety benefit.

It must not create an unnecessary administrative burden for every item.

### 7.5 Stock shortages

Cooks must be able to report shortages quickly.

The system should identify important shortages and make them visible to the responsible purchaser and management.

A shortage report must not automatically alter stock quantities.

Physical stock corrections remain subject to DM-005.

### 7.6 Cleaning and kitchen supplies

Cleaning materials and hygiene supplies should be identifiable separately from food.

They may use the same central inventory and purchasing functions.

The system must not confuse food stock with cleaning chemicals or other non-food materials.

---

## 8. Meal Planning and Preparation

### 8.1 Practical meal records

The system should support basic information about meals prepared at each camp.

It should not impose a complicated menu-planning system unless this becomes operationally useful.

A meal record may include:

- Kitchen.
- Camp.
- Date.
- Meal period.
- Meal description.
- Photograph, where useful.
- Number of people catered for.
- Special operational notes.

### 8.2 Meal periods

The system should support configurable meal periods, such as:

- Breakfast.
- Lunch.
- Dinner.
- Other meals or refreshments.

Meal periods may differ between camps or operational arrangements.

### 8.3 Meal preparation

The system may support simple preparation information, including:

- Planned meal.
- Actual meal prepared.
- Important shortages.
- Substitutions.
- Unusual circumstances.
- Relevant photographs or voice notes.

The cooks must not be required to record every cooking step or ingredient.

### 8.4 Meal quantities and headcount

Where practical, the system should record the number of people catered for.

This information may assist future food purchasing, ration planning and cost analysis.

The system must distinguish actual attendance, camp population and people catered for.

These numbers are related but are not necessarily identical.

### 8.5 Menu planning

A future menu-planning facility may allow management and cooks to prepare simple meal schedules.

It should remain optional until there is a demonstrated operational need.

The initial system should prioritise food availability, purchasing and kitchen communication.

---

## 9. Camp Headcount and Food Consumption

### 9.1 Headcount information

Food planning requires a reasonable understanding of how many people are being catered for at each camp.

The system should use available workforce and camp information without treating the employee register as an exact daily meal count. Where available, planned workforce allocations and work periods from DM-019, together with relevant operational schedules from DM-020, may inform expected meal demand. They must not be treated as proof of attendance or as the final count of people actually catered for.

### 9.2 Relevant population categories

Where useful, headcount information may distinguish:

- Employees.
- Contractors.
- Visitors.
- Other authorised people receiving camp meals.

The system must avoid double-counting individuals who appear in multiple operational records.

### 9.3 Estimated versus confirmed numbers

The system must distinguish estimated headcount from confirmed numbers.

If a daily headcount is unavailable, the system must not invent one or present an estimate as a verified fact.

### 9.4 Food consumption

Initial food consumption tracking should be practical.

The system may use:

- Food purchased.
- Food received.
- Recorded stock movements.
- Approximate meal numbers.
- Reported shortages or waste.

It must not pretend to calculate exact ingredient consumption when the underlying information does not support that precision.

### 9.5 Future consumption analysis

Once sufficient reliable information exists, management may review:

- Food expenditure per camp.
- Approximate cost per person.
- Consumption trends.
- Unusual increases.
- Purchasing frequency.
- Food shortages and wastage.

These figures must clearly distinguish measured facts from estimates.

---

## 10. Food Cost Allocation

### 10.1 Separate operational and financial records

The kitchen module records food requirements, purchases, receipts and operational consumption information.

Formal expense accounting remains part of the future financial management system.

### 10.2 Camp allocation

Food costs should be attributable to the relevant camp.

Where purchases serve a single camp, the allocation should normally reflect that camp.

Where food purchases serve shared company operations or multiple camps, an appropriate allocation must be recorded.

### 10.3 Average headcount method

The established working approach for shared food costs is allocation using average camp headcount.

The future financial design must define the calculation period, source of headcount and treatment of unusual circumstances.

The system must preserve the underlying purchase amount and allocation calculation.

### 10.4 No false precision

Food cost per person should be presented as an estimate where the headcount or consumption data is estimated.

The system must not imply that each individual consumed an identical amount or that the calculation represents an exact individual cost.

### 10.5 Future accounting integration

Food purchases must eventually connect to the central financial records and relevant cost centres.

The kitchen module must not independently create financial expense totals that conflict with the accountant's records.

---

## 11. Kitchen Equipment and Facility Problems

### 11.1 Equipment problems

Cooks must be able to report problems with kitchen equipment.

Examples include:

- Refrigerator not cooling.
- Freezer failure.
- Stove or oven problems.
- Damaged cooking equipment.
- Electrical problems.
- Water supply problems.
- Other equipment failures.

### 11.2 Simple reporting

A cook should be able to select a picture or equipment category, describe the problem by voice or simple text, and attach a photograph.

The system should record the kitchen, date, reporting person and problem.

### 11.3 Maintenance relationships

Equipment problems must link to the appropriate facilities or machinery maintenance workflow.

The kitchen module should not create an independent repair-management system.

### 11.4 Food safety implications

Problems that could affect food safety, refrigeration or safe food preparation must be clearly identified as important.

The system should alert the appropriate responsible management personnel.

A serious food-safety concern must not remain hidden in an ordinary maintenance queue.

---

## 12. Kitchen Dashboard and Notifications

### 12.1 Cook dashboard

The cook dashboard should be picture-led and uncluttered.

It should prioritise:

- New management instructions.
- Food requests and their status.
- Expected deliveries.
- Items still outstanding.
- Kitchen equipment problems.
- Important food-safety warnings.
- Simple reporting actions.

### 12.2 Brian's purchasing view

Brian's interface should provide a clear view of:

- New food requests.
- Routine consumable requests.
- Items requiring clarification.
- Approved purchases.
- Purchases in progress.
- Deliveries awaiting confirmation.
- Unresolved shortages.

The interface must support Chinese and English.

### 12.3 Management view

General Managers should be able to review:

- Food purchasing by camp.
- Important shortages.
- Outstanding requests.
- Delivery problems.
- Significant food-safety concerns.
- Kitchen equipment failures.
- Approximate food expenditure and trends when reliable data becomes available.

### 12.4 Notifications

Notifications should be proportionate.

Routine requests should not generate unnecessary repeated alerts.

Important shortages, food-safety concerns and significant equipment failures must be escalated appropriately.

---

## 13. Language, Accessibility and User Experience

### 13.1 Cook interface

The cook interface must be designed around the actual abilities and language requirements of its users.

Two of the current cooks cannot read or write, and another has very limited English.

The system must not assume conventional text-based computer literacy.

### 13.2 Picture-first interaction

The primary interface should use:

- Large photographs of familiar food items.
- Clear pictures representing common actions.
- Large touch targets.
- Simple navigation.
- Consistent screen layouts.
- Short audio instructions where useful.

Text should support the pictures rather than replace them.

### 13.3 Voice communication

Voice messages should be available for:

- Food requests.
- Clarification.
- Delivery problems.
- Shortages.
- Kitchen equipment problems.
- Important operational reports.

Original audio must be retained.

Translations or transcriptions may be provided, but uncertain interpretations must be flagged.

The system must never silently invent a meaning when speech recognition or translation is uncertain.

### 13.4 Language configuration

The system must support the appropriate interface language for each user.

The language setting must not change the underlying identity of an inventory item or purchasing record.

Chinese and English support must be available for Brian.

Pijin and English support must be available for the wider operational environment.

### 13.5 Consistent design

The kitchen interface must follow the company-wide design system defined in the user-experience documentation.

Colours, buttons, spacing, typography, status indicators and navigation must remain consistent across the application.

The picture-led kitchen interface is a specialised presentation of the shared system, not an unrelated design.

---

## 14. Data Relationships

The kitchen model must integrate with the central company data model.

| Entity | Relationship |
|---|---|
| Company | Owns kitchen operations |
| Camp | Identifies the kitchen's operational location |
| Employee | Identifies cooks and authorised personnel |
| Kitchen | Represents a physical kitchen |
| Inventory item | Identifies food and kitchen supplies |
| Inventory location | Identifies physical food storage |
| Stock transaction | Records relevant stock movements |
| Purchase request | Records kitchen requirements |
| Purchase | Records actual purchases |
| Supplier | Identifies the supplier |
| Delivery | Records goods physically received |
| Machinery/equipment | Identifies kitchen equipment |
| Maintenance record | Records equipment problems and repairs |
| Headcount | Supports meal planning and cost allocation |
| Meal record | Records meals prepared where useful |
| Cost centre | Supports future financial allocation |
| Attachments | Stores photographs, receipts and voice recordings |
| Audit history | Preserves important changes and actions |

Central employee, supplier, inventory, equipment and camp identities must be reused.

The kitchen module must not create duplicate records for entities already managed elsewhere.

---

## 15. Data Integrity, Security and Offline Operation

### 15.1 Request integrity

A food request must retain its original description, quantity and requesting person.

Changes must be recorded rather than silently replacing the original request.

### 15.2 Purchase and delivery integrity

Purchases must follow DM-006.

Physical receipts must follow DM-005.

A purchase confirmation must not automatically confirm that food has arrived.

### 15.3 Food-safety records

Important food-safety reports must retain their original information and supporting evidence.

Access to these records must follow the company's role-based security rules.

### 15.4 Employee privacy

Kitchen users should only see employee information necessary for their work.

They must not receive unrestricted access to attendance, payroll, medical or other confidential employee records.

### 15.5 Offline operation

The kitchen must remain usable when the internet or central server is unavailable.

Users should be able to record requests, delivery confirmations and reports offline.

Photographs and audio must be queued for synchronisation.

The system must retain original timestamps and avoid duplicate requests or deliveries when connectivity returns.

Synchronisation must follow SYNC-001.

### 15.6 Audit history

Important actions must retain:

- User.
- Date and time.
- Original information.
- Changed information.
- Reason, where applicable.
- Related transaction.

The system must not silently delete completed requests, delivery records or food-safety reports.

---

## 16. Development Sequence

The detailed kitchen data model and workflows should be developed in the following order:

1. Kitchen and camp identities.
2. Cook and kitchen personnel assignments.
3. Picture-based food and supply catalogue.
4. Food request records.
5. Recurring food requirements.
6. Brian's purchasing interface and delegation links.
7. Purchase and delivery integration.
8. Kitchen receiving confirmation.
9. Food storage locations.
10. Inventory integration.
11. Food condition and expiry information.
12. Meal records and optional meal planning.
13. Camp headcount information.
14. Food consumption estimates.
15. Food cost allocation.
16. Kitchen equipment reporting.
17. Language, picture and voice interfaces.
18. Offline operation and synchronisation.
19. Management reporting and alerts.

---

## 17. Outstanding Decisions

The following matters require further detailed design:

1. Whether both camps require identical kitchen workflows.
2. The final food and ration item catalogue.
3. Whether recurring ration lists should be prepared weekly or at another interval.
4. The appropriate level of food expiry and stock tracking.
5. How kitchen headcounts should be confirmed.
6. Whether meal schedules should be included in the initial implementation.
7. Detailed food-safety reporting and escalation rules.
8. Future food consumption and wastage reporting.
9. Final cost allocation periods and calculations.
10. Exact language and audio requirements for each cook.

These decisions should be resolved through operational review and field testing rather than assumptions.

---

## 18. Initial Acceptance Criteria

The kitchen and food data model will be considered suitable for detailed database design when:

- Each kitchen has a central identity and camp relationship.
- Cooks are linked to central employee records.
- The interface supports picture-led interaction.
- Cooks can submit food requests without writing formal descriptions.
- Voice messages and photographs are supported.
- Brian can receive requests in Chinese and English.
- Original requests remain linked to purchases.
- Unauthorised substitutions are prevented.
- Delivery quantities and problems can be confirmed by cooks.
- Food stock uses the central inventory model.
- Food and cleaning supplies remain distinguishable.
- Food shortages can be reported quickly.
- Basic meal and headcount information can be recorded.
- Estimated consumption is not presented as exact measurement.
- Food costs can eventually be allocated by camp using average headcount.
- Kitchen equipment problems connect to maintenance records.
- Important food-safety concerns receive appropriate attention.
- Employee privacy is protected.
- Kitchen operations can continue offline.
- Voice, photographs and transactions synchronise without duplication.
- The kitchen interface remains consistent with the company-wide design system.

---

## 19. Review and Approval

**Document status:** Initial working draft.

This document defines the logical kitchen, food, ration, meal and food-related operational data model for Camp Operations Manager.

It is not a final database schema or implementation specification.

Detailed entities, fields, permissions, validation rules and workflows will be developed during subsequent design.

The model must remain consistent with DM-001 through DM-006 and the wider system architecture.

Formal approval will follow detailed design and review.

**End of document DM-007.**
