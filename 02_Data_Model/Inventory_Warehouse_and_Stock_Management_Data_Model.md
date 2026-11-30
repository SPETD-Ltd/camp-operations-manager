# DM-005 — Inventory, Warehouse and Stock Management Data Model

**Document ID:** DM-005  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Document type:** Data Model  
**Project:** Camp Operations Manager

---

## 1. Purpose

This document defines the logical data model for company inventory, warehouse operations, stock control, goods receiving, stock issues, returns, transfers and physical stock accountability.

The objective is to provide one reliable record of what the company has available, where it is stored, what has been issued and what remains.

The model must support current operations across Camp 1 and Camp 2 and allow future expansion as the company grows.

It must connect inventory with:

- Project identity and project context under DM-003.
- Operational plans, tasks and material requirements under DM-020.
- Machinery and workshop maintenance.
- Workforce allocations and work periods where relevant under DM-019.
- Employees and responsible personnel.
- Suppliers and purchasing.
- Goods deliveries.
- Company departments and camps.
- Future financial management and accounting.

The system must reflect actual physical stock movements rather than treating a purchase request or supplier invoice as proof that goods have been received.

## 2. Core Design Principles

### 2.1 One central inventory identity

Each stock item must have one central identity.

The same item must not be registered separately merely because it is used by different camps, projects, departments or machines.

### 2.2 Physical stock is authoritative

Recorded quantities must represent actual stock movements and verified physical quantities.

The system must distinguish:

- Ordered quantities.
- Expected delivery quantities.
- Received quantities.
- Accepted quantities.
- Issued quantities.
- Returned quantities.
- Damaged quantities.
- Recorded balances.
- Physically verified balances.

A purchase order or request must not automatically increase available stock.

### 2.3 Different stock types require different handling

Not every item should be managed in the same way.

The system must support different measurement and control methods for:

- Ordinary consumables.
- Liquids.
- Diesel.
- Spare parts.
- Reusable tools.
- Company equipment.
- Food and kitchen supplies.
- Bulk construction materials.

### 2.4 Simple daily operations

The warehouse workflow must be practical.

The storekeeper is responsible for controlling physical stock, recording actual quantities received and issued, handling returns and reporting discrepancies.

Team Clerks request materials and tools for their assigned work.

The system must not require the storekeeper to manage project priorities or make purchasing decisions.

### 2.5 Historical accountability

Stock movements must be traceable.

The system must preserve who requested, authorised, issued, received, returned or adjusted stock, and when the action occurred.

Records must not be silently overwritten or deleted.

---

## 3. Central Inventory Register

### 3.1 Stock item identity

Each stock item must have a permanent internal inventory ID.

The item record should support:

- Unique internal ID.
- Item name.
- Item category.
- Description.
- Manufacturer or brand, where relevant.
- Part number or reference, where applicable.
- Unit of measurement.
- Stock management method.
- Minimum stock threshold, where applicable.
- Active or discontinued status.
- Photographs.
- Technical specifications.
- Relevant notes.

### 3.2 Item descriptions

Item descriptions must be sufficiently precise to prevent confusion between similar products.

For machinery parts, manufacturer references and part numbers should be used wherever available.

Photographs may assist identification but must not replace technical specifications or part references.

### 3.3 Item categories

Initial categories should include:

- Diesel and fuels.
- Engine oils and lubricants.
- Hydraulic oils.
- Coolant and maintenance liquids.
- Machinery spare parts.
- Vehicle spare parts.
- Workshop consumables.
- Hand tools.
- Power tools.
- Construction materials.
- Kitchen and food supplies.
- Cleaning and hygiene supplies.
- Safety equipment.
- General camp supplies.
- Other company materials.

Categories must be configurable as the company grows.

### 3.4 Units of measurement

Each item must have an appropriate stock unit.

Examples include:

- Litres.
- Pieces.
- Units.
- Kilograms.
- Metres.
- Rolls.
- Bags.
- Boxes.
- Packs.
- Drums.

The system must not confuse packaging size with the actual stock measurement.

For example, engine oil remains measured in litres whether supplied in small bottles, larger containers or drums.

### 3.5 Packaging information

The item record may include packaging details such as:

- Container size.
- Number of units per box.
- Number of pieces per pack.
- Supplier packaging description.

Packaging information must not change the underlying stock unit.

### 3.6 Duplicate prevention

The system should identify possible duplicate stock items using descriptions, manufacturer references, part numbers and other identifying information.

A duplicate must not be created simply because the same product is purchased from another supplier.

---

## 4. Inventory Storage Locations

### 4.1 Storage location identity

Physical storage locations must be represented separately from stock items.

The model should support:

- Camp 1 warehouse.
- Camp 2 storage areas.
- Workshop storage.
- Kitchen storage.
- Fuel storage.
- Temporary storage.
- Project-site storage.
- Other authorised locations.

### 4.2 Location hierarchy

A warehouse may contain smaller identifiable storage areas.

The model should support a hierarchy such as:

Company → Camp → Warehouse → Storage Area → Shelf or Container.

The level of detail can be introduced gradually.

The company does not need a complicated warehouse location system before a permanent warehouse and storekeeper are established.

### 4.3 Multiple storage locations

The same stock item may be held at several locations.

The system must maintain separate balances by location while preserving one central item identity.

### 4.4 Location transfers

Transfers between warehouses, camps, workshops or project locations must be recorded as stock movements.

A transfer must not create or destroy stock merely because its location changes.

### 4.5 Temporary storage and direct deliveries

Some materials may be delivered directly to a project site rather than entering a central warehouse.

The model must support direct-to-site deliveries while recording the actual receiving location and responsible person.
---

## 5. Stock Measurement and Management Methods

### 5.1 Different control methods

Each inventory item must have a defined stock management method.

The method determines how quantities are recorded and how physical stock is controlled.

The system must support:

- Quantity-based stock.
- Liquid stock measured by volume.
- Full-container or empty-container stock.
- Individually tracked reusable tools.
- Individually tracked equipment.
- Bulk materials measured by weight, length or volume.
- Items managed through simpler periodic counts.

The method must be configurable for each item.

### 5.2 Ordinary liquids

Ordinary liquids must be measured in litres regardless of the size of the container.

Examples include:

- Engine oil.
- Hydraulic oil.
- Coolant.
- Other workshop liquids.

A partially used drum does not need compulsory exact remaining-quantity tracking under current operations.

When a permanent storekeeper is introduced, dedicated dispensing containers can be used to record litres issued.

The system must support this future workflow without requiring it immediately.

### 5.3 Diesel special rule

Diesel is different from ordinary liquids.

Current diesel stock is supplied and managed in 200-litre drums.

The company uses a full-drum or empty-drum counting method.

A partially used diesel drum must be counted as empty for stock-control purposes.

The system must therefore support:

- Full 200-litre drums.
- Empty drums.
- Receipt of full drums.
- Issue or consumption of drums.
- Drum replenishment.
- Physical verification.

A partially used drum must never be counted as a full drum.

### 5.4 Future bulk diesel storage

The company expects to introduce a large fuel storage tank, potentially around 25,000 litres, with a digital pump.

The inventory model must support future litre-based bulk fuel management and metered dispensing.

The introduction of this arrangement must not require redesigning the central inventory identity.

### 5.5 Reusable tools

Reusable tools must be distinguished from consumables.

The system should support individual tool identity where accountability is important.

For example:

- Hand tools.
- Power tools.
- Specialised workshop equipment.
- Shared company tools.

Not every inexpensive item needs an individual serialised record.

### 5.6 Bulk construction materials

Bulk materials such as timber, cement, bricks and similar supplies must support suitable units of measurement.

The system must allow expected and received quantities to be compared.

Where delivery quality or dimensions matter, technical specifications must also be recorded.

---

## 6. Stock Balances and Availability

### 6.1 Stock balances

The system must maintain stock balances by item and physical location.

A balance must be derived from recorded stock transactions and verified adjustments.

The system must not rely on manually overwriting a quantity without recording why it changed.

### 6.2 Stock availability

The system should distinguish:

- Physical stock on hand.
- Stock reserved for approved work.
- Stock available for new requests.
- Stock awaiting inspection or acceptance.
- Damaged or unusable stock.
- Stock in transit.
- Stock awaiting reconciliation.

### 6.3 Available quantity

The available quantity must not include stock that is damaged, quarantined, already issued or otherwise unavailable.

Reservations must not be confused with actual physical issues.

### 6.4 Historical balances

The system must be able to reconstruct stock balances at historical dates.

This is important for investigating shortages, discrepancies and past project consumption.

### 6.5 Physical stock verification

The storekeeper must be able to record physical counts.

A count record should include:

- Item.
- Storage location.
- Recorded quantity.
- Physically counted quantity.
- Date and time.
- Person performing the count.
- Difference.
- Explanation, where known.
- Follow-up action.

### 6.6 Stock adjustments

A stock discrepancy must not be corrected by silently changing the balance.

An adjustment record must include:

- Item.
- Location.
- Quantity difference.
- Reason.
- Supporting information.
- Person reporting the discrepancy.
- Authorising person, where required.
- Date and time.

The original transactions and count results must remain available.

### 6.7 No automatic blame

Missing or damaged stock must not automatically result in an accusation against an employee.

The system must support investigation and reconciliation.

Any disciplinary or financial decision remains a separate management process.

---

## 7. Goods Receiving and Delivery Records

### 7.1 Expected delivery

Expected goods must be recorded separately from physically received stock.

An expected delivery may originate from:

- A purchase.
- A supplier commitment.
- A direct project delivery.
- A transfer from another company location.
- Another authorised source.

### 7.2 Goods received record

Every stock receipt must identify:

- Stock item.
- Expected quantity, if known.
- Actual quantity received.
- Unit of measurement.
- Receiving location.
- Delivery date and time.
- Supplier or originating location.
- Delivery reference.
- Person receiving the goods.
- Condition.
- Supporting photographs or documents.
- Related purchase or request.

### 7.3 Quantity verification

The storekeeper is responsible for recording actual physical quantities received into stock.

The system must distinguish the quantity expected from the quantity physically received.

Where goods arrive directly at a project site, the designated receiving person must record the delivery and actual quantity.

### 7.4 Condition verification

The receiving record should support:

- Accepted.
- Partially accepted.
- Damaged.
- Incorrect item.
- Incorrect quantity.
- Awaiting inspection.
- Rejected.

The system must not automatically treat damaged or incorrect goods as usable stock.

### 7.5 Delivery discrepancies

Where a discrepancy occurs, the system must record:

- Expected quantity.
- Actual quantity.
- Difference.
- Condition.
- Photographs.
- Person responsible for checking.
- Supplier follow-up.
- Resolution.

The original delivery information must remain preserved.

### 7.6 Delivery documentation

Supporting documents may include:

- Supplier invoices.
- Receipts.
- Delivery notes.
- Photographs.
- Purchase approvals.
- Transport records.
- Other relevant documents.

The system must link documents to the correct delivery and purchase records.

---

## 8. Stock Issues and Requests

### 8.1 Stock request

Team Clerks may request tools, materials and consumables for their assigned projects or missions.

A stock request is an internal request for items already held in company inventory. It is distinct from a purchase request under DM-006. If stock is unavailable or insufficient, the shortage may be linked to a separate purchasing request; submitting a stock request does not itself authorise a purchase.

Requests must identify:

- Requesting Team Clerk.
- Project or mission, linked to DM-003 where applicable.
- Related operational plan, task or material requirement in DM-020 where applicable.
- Required item.
- Quantity.
- Purpose.
- Required date.
- Urgency.
- Relevant machinery or task, where applicable.
- Supporting information.

### 8.2 Technical requirements

Team Leaders may provide technical information about required materials, quantities, specifications and intended use.

The Team Clerk remains responsible for administrative submission of the request.

### 8.3 Request authority

Team Clerks may approve or allocate stock within the management-defined delegated authority limit based on estimated value.

Requests above that limit must be referred to the General Managers for approval.

Team Clerks may always submit requests above their delegated limit.

Requests must not be artificially divided to avoid approval thresholds.

### 8.4 Purchasing authority

Team Clerks do not have purchasing authority.

The General Managers retain purchasing authority, subject to Brian's established discretion for routine consumables and food purchases.

Stock requests and purchasing decisions must remain separate from physical warehouse transactions.

### 8.5 Stock issue

A stock issue must record the actual quantity physically issued.

The issue record should include:

- Stock item.
- Quantity.
- Unit.
- Storage location.
- Receiving person.
- Request reference.
- Project or department.
- Date and time.
- Storekeeper or issuing person.
- Condition, where relevant.

### 8.6 Receipt acknowledgement

The Team Clerk receiving project materials or tools must acknowledge receipt.

Acknowledgement confirms receipt of the recorded items; it does not replace the storekeeper's responsibility to record actual quantities issued.

### 8.7 Issue history

The system must preserve stock issue history.

Management should be able to identify where materials went and which project, team or responsible person received them.

---

## 9. Returns, Transfers and Damaged Stock

### 9.1 Returns

Reusable tools and unused materials may be returned to storage.

A return record should include:

- Item.
- Quantity.
- Returning person.
- Receiving person.
- Original issue reference.
- Return date.
- Condition.
- Storage location.
- Relevant notes.

### 9.2 Return condition

Returned items may be:

- Usable.
- Damaged.
- Incomplete.
- Requiring inspection.
- Unusable.

The system must not automatically return damaged or incomplete items to available stock.

### 9.3 Stock transfers

Stock may be transferred between:

- Warehouses.
- Camps.
- Workshops.
- Departments.
- Projects.
- Other authorised storage locations.

A transfer must identify the originating and receiving locations, quantities, responsible persons and date.

### 9.4 Transfers in transit

For transfers requiring transport, the system should support a status indicating that goods have left the originating location but have not yet been confirmed at the destination.

Stock must not appear simultaneously as fully available at both locations.

### 9.5 Damaged or missing tools

Where tools are damaged, lost or missing, the system must record the event and support investigation.

The model must preserve:

- Original issue.
- Responsible project or team.
- Last known custody.
- Reported condition.
- Return or missing status.
- Investigation.
- Resolution.

No automatic employee deduction or disciplinary action must result from a missing-tool record.
---

## 10. Storekeeper Responsibilities and Authority

### 10.1 Physical stock control

The storekeeper is responsible for the physical control of warehouse stock.

Responsibilities include:

- Receiving goods.
- Checking actual quantities.
- Recording stock receipts.
- Recording stock issues.
- Recording returns.
- Managing storage locations.
- Recording stock transfers.
- Conducting physical counts.
- Reporting shortages and discrepancies.
- Recording damaged or unusable goods.

### 10.2 Storekeeper authority

The storekeeper controls physical stock transactions but does not automatically have purchasing or project management authority.

The storekeeper must not independently approve purchases or change project priorities.

### 10.3 Issue control

The storekeeper records the actual quantities issued and identifies the receiving person.

The storekeeper should not issue stock without an identifiable request, authorisation or other recognised operational reason.

Emergency issues may be recorded immediately and regularised afterwards.

### 10.4 Physical discrepancies

The storekeeper must report discrepancies between recorded and actual stock.

The system must preserve the discrepancy and its investigation history.

The storekeeper must not be expected to invent an explanation for missing stock.

### 10.5 Storekeeper handover

When the storekeeper changes, the system should support a controlled handover covering:

- Current stock balances.
- Pending deliveries.
- Outstanding requests.
- Unreturned tools.
- Stock discrepancies.
- Damaged items.
- Outstanding transfers.
- Important supplier or storage issues.

The outgoing and incoming storekeepers should be identifiable.

The handover must preserve responsibility history.

---

## 11. Team Clerk Tool and Material Accountability

### 11.1 Team Clerk responsibility

Team Clerks are administratively responsible for tools and materials requested and issued to their assigned projects or missions.

The storekeeper remains responsible for recording physical stock transactions.

These responsibilities must remain distinct.

### 11.2 Tool issue acknowledgement

When tools are issued to a project, the receiving Team Clerk acknowledges the issue.

The record should identify:

- Tool or item.
- Quantity.
- Condition.
- Project.
- Receiving Team Clerk.
- Issuing storekeeper.
- Date.
- Related request.

### 11.3 Tool returns

When tools are returned, the storekeeper records the actual returned quantity and condition.

The Team Clerk should be able to review and acknowledge the return.

### 11.4 Team Clerk changes

When responsibility for a project transfers to another Team Clerk, outstanding tools and materials must be included in the handover.

The system must preserve the previous Team Clerk's responsibility period and identify the new responsible person.

### 11.5 Missing tools

If a tool is missing, the system should identify its last recorded issue and responsible project.

The matter must be investigated.

A missing tool must not automatically result in an employee deduction or accusation.

### 11.6 Mechanics' personal tools

Mechanics' personal tool sets remain their own responsibility and are not routinely managed through the storekeeper.

Company workshop tools remain distinguishable from personal tools.

The system must respect this established arrangement.

---

## 12. Stock Thresholds and Shortage Alerts

### 12.1 Minimum stock levels

The inventory model must support configurable minimum stock thresholds.

Thresholds may differ by:

- Item.
- Camp.
- Storage location.
- Operational importance.
- Expected consumption.
- Replenishment time.

### 12.2 Low stock status

The system should identify:

- Normal stock.
- Low stock.
- Critical shortage.
- Out of stock.
- Replenishment expected.
- Replenishment received.

### 12.3 Diesel warning rule

The current diesel warning threshold is two full 200-litre drums.

This represents 400 litres of available full-drum stock.

When the number of full drums falls to two or fewer, the system must raise a low-stock warning.

A partially used drum counts as empty.

### 12.4 Diesel warning persistence

The diesel warning must remain active until replenishment is physically received and recorded.

A purchase request, supplier promise or expected delivery must not clear the warning.

The warning may be acknowledged by management, but acknowledgement must not remove the underlying shortage condition.

### 12.5 Diesel replenishment

The usual replenishment batch is eight full drums.

The model must record expected replenishment separately from actual receipt.

The warning clears only when the verified full-drum balance rises above the threshold.

### 12.6 Other critical shortages

Shortages of important consumables or spare parts should be linked to affected machinery and projects where known.

The system should help management identify whether a shortage may stop machinery, delay work or affect company operations.

### 12.7 Historical alerts

Shortage alerts must remain historically traceable.

Management should be able to identify when a shortage began, when it was acknowledged, what action was taken and when the stock position was restored.

---

## 13. Stock Reservations and Project Allocation

### 13.1 Reservations

The system may reserve available stock for an approved operational material requirement under DM-020, linked to the relevant project in DM-003 where applicable.

A reservation must reference the originating requirement and approval. It must not be treated as a physical issue or as a purchase request under DM-006.

Reserved quantities must be distinguishable from quantities physically issued.

### 13.2 Project allocation

Stock issues should be associated with the relevant project or operational activity where known.

This provides a basis for future project cost reporting.

### 13.3 Machinery-related stock

Spare parts and consumables used for a particular machine repair should be linked to:

- Machine.
- Repair record.
- Stock issue.
- Quantity.
- Project or operational location, where applicable.

### 13.4 Shared stock

Some stock supports several projects or company-wide operations.

The model must allow shared stock without forcing an artificial project allocation.

### 13.5 Unused allocations

When a project no longer requires reserved stock, unused reservations should be released.

Any physically issued items must still be accounted for through return, transfer or consumption records.

---

## 14. Practical Stock Management Workflows

### 14.1 Routine consumables

Routine consumables should be managed with minimal administrative overhead.

The storekeeper records actual quantities received and issued.

The system maintains balances and highlights shortages.

### 14.2 Mechanics' spare parts

Mechanics prepare precise technical parts requests.

Requests should identify the machine, repair and required part references.

Management handles purchasing approval.

The storekeeper records actual receipt and issue of parts.

### 14.3 Food and kitchen supplies

Food supplies must be represented in the central inventory model where stock control is required.

The kitchen workflow remains distinct from workshop and machinery stock.

Cooks request food supplies.

Brian purchases them within his established authority.

Cooks confirm actual delivery.

Food quantities and consumption may be managed at a practical level rather than imposing complex warehouse procedures.

Food expenditure and accounting allocation will be handled through the appropriate financial design.

### 14.4 Bulk timber and construction materials

Bulk timber and other construction materials may be delivered directly to project sites.

The record should support:

- Original request.
- Expected quantity and specifications.
- Supplier.
- Purchase or proforma reference.
- Transport arrangement.
- Driver's loading check.
- Actual quantity received.
- Technical delivery check.
- Discrepancies.
- Photographs.
- Follow-up and resolution.

The driver checks quantities during loading.

A qualified technical Team Leader checks quantity and quality when the materials are unloaded.

The Team Clerk is not expected to perform technical timber quality inspection.

### 14.5 Routine purchases

Routine consumables may be purchased from different suppliers.

The inventory model must not require a compulsory preferred-supplier catalogue for every ordinary item.

Supplier history and actual purchase prices should accumulate through linked purchasing records.

### 14.6 Pilot stock workflows

The initial practical stock workflow should remain simple.

The pilot includes:

- Reusable tools issued and returned.
- Tool condition.
- Missing or damaged tools.
- Consumables received and issued.
- Quantities remaining.
- A complete test of one mechanics' toolbox.

Examples include nails and diesel.

QR codes and barcode scanning are not required for the initial pilot.

A more detailed warehouse system can be introduced when a permanent storekeeper and warehouse are established.

---

## 15. Stock Reporting and Management Overview

The system should provide useful stock information without overwhelming management.

The management overview should include:

- Critical shortages.
- Low stock.
- Diesel full-drum balance.
- Important machinery spare-part shortages.
- Outstanding requests.
- Expected deliveries.
- Delayed deliveries.
- Stock discrepancies.
- Damaged or unusable items.
- Unreturned tools.
- Important inventory warnings.

Reports should link directly to the underlying item, request, delivery or stock transaction.

The system should distinguish confirmed physical quantities from expected deliveries and estimates.

Historical unresolved discrepancies must remain visible until resolved.

---

## 16. Relationships with Other Data Entities

The inventory model must integrate with the central company data model.

| Entity | Relationship with inventory |
|---|---|
| Company | Owns and controls company stock |
| Camp | Identifies operational stock location |
| Warehouse | Holds and controls physical stock |
| Storage location | Identifies where items are physically stored |
| Employee | Requests, receives, issues or controls stock |
| Team | Uses stock for assigned work |
| Project | Receives allocated materials and tools |
| Machinery | Uses spare parts, fuel and consumables |
| Repair record | Identifies parts and materials used |
| Supplier | Provides stock and materials |
| Purchasing | Records purchase requests and approved purchases |
| Delivery | Records expected and actual goods received |
| Contractor | May receive or supply project materials |
| Cost centre | Supports future financial classification |
| Attachments | Stores receipts, delivery notes and photographs |
| Audit history | Preserves important transactions and changes |

All relationships must reference the appropriate central entity.

Inventory must not maintain duplicate employee, project, machinery, supplier or contractor identities.

---

## 17. Data Integrity and Validation

### 17.1 Item identity

Every stock item must have a unique permanent internal identity.

Possible duplicates should be identified before new items are created.

### 17.2 Quantity validation

Stock quantities must use the item's defined unit of measurement.

The system must not silently mix litres, drums, pieces, kilograms or other units.

### 17.3 Physical stock integrity

Available stock must be calculated from recorded transactions and verified adjustments.

Expected deliveries must not be treated as physically received stock.

### 17.4 Transaction history

Every important receipt, issue, return, transfer and adjustment must retain:

- Transaction identity.
- Item.
- Quantity.
- Location.
- Date and time.
- Responsible person.
- Related request or transaction.
- Reason where applicable.

### 17.5 Transfer integrity

Transfers must reduce stock at the originating location and increase stock at the receiving location only when the relevant stages are confirmed.

In-transit stock must not be counted as available at both locations.

### 17.6 Approval integrity

Stock requests and purchasing approvals must remain separate from physical stock transactions.

The storekeeper must not be treated as a purchasing authority merely because they receive or issue goods.

### 17.7 Historical corrections

Incorrect transactions must be corrected through traceable reversal or adjustment records.

Original records must remain available.

### 17.8 Offline integrity

Offline stock transactions must retain their originating device, user and timestamps.

Conflicting transactions must follow SYNC-001.

The system must prevent duplicate issues or receipts when devices reconnect.

### 17.9 Stock security

Inventory permissions must reflect operational responsibilities.

A person who can request stock must not automatically be able to alter physical balances.

A person who can issue stock must not automatically have authority to approve purchases or alter financial records.

---

## 18. Inventory Data Model Development Sequence

The detailed database design should be developed in the following order:

1. Central stock item identity.
2. Stock categories and measurement units.
3. Packaging and item specifications.
4. Warehouse and storage locations.
5. Stock management methods.
6. Stock balances and availability.
7. Goods receiving and delivery records.
8. Stock issues and requests.
9. Returns and transfers.
10. Damaged, missing and unusable stock.
11. Physical counts and adjustments.
12. Diesel full-drum management.
13. Liquid stock measurement.
14. Reusable tool accountability.
15. Project and machinery stock allocations.
16. Storekeeper and Team Clerk responsibility.
17. Stock thresholds and alerts.
18. Purchasing and supplier relationships.
19. Cost allocation and future accounting integration.
20. Validation, audit history and synchronisation.

The detailed model must be reviewed alongside DM-001 through DM-004 before database implementation.

---

## 19. Outstanding Inventory Data Model Decisions

The following matters require further detailed design:

1. Exact inventory categories and subcategories.
2. Final list of stock measurement units.
3. Detailed warehouse and storage location structure.
4. Stock reservation and approval rules.
5. Physical counting frequency.
6. Stock adjustment approval thresholds.
7. Detailed tool identification and accountability rules.
8. Future barcode or QR code requirements.
9. Bulk fuel tank and metered dispensing integration.
10. Detailed food stock and consumption management.
11. Inventory valuation and accounting integration.
12. Detailed stock retention and archival rules.
13. Reporting requirements for management and accountants.

These matters will be addressed in the appropriate design documents.

---

## 20. Initial Acceptance Criteria

The inventory and warehouse data model will be considered suitable for detailed database design when:

- Every stock item has one permanent central identity.
- Stock categories and measurement methods are configurable.
- Packaging size is distinguishable from the stock unit.
- Ordinary liquids are measured in litres.
- Diesel supports full-drum and empty-drum counting.
- A partially used diesel drum is counted as empty.
- Stock balances are maintained by physical location.
- Expected deliveries are separate from physically received stock.
- Actual quantities received and issued are recorded.
- Stock requests are separate from purchasing decisions.
- Team Clerks have defined request and receipt responsibilities.
- The storekeeper controls physical stock transactions.
- Reusable tools can be issued, returned and tracked.
- Damaged or missing stock can be investigated without automatic blame.
- Transfers preserve stock location and quantity history.
- Stock discrepancies are traceable.
- Critical shortages generate appropriate management alerts.
- Project and machinery consumption can be linked to operational records.
- Future fuel tank and financial integration are supported.
- Offline stock transactions can be synchronised safely.

---

## 21. Review and Approval

**Document status:** Initial working draft.

This document defines the logical inventory, warehouse, stock movement, receiving, issuing and stock accountability data model for Camp Operations Manager.

It is not a final database schema or implementation specification.

Detailed entities, fields, relationships, validation rules and transaction workflows will be developed during subsequent design.

The model must remain consistent with DM-001, DM-002, DM-003, DM-004, ARC-001, SEC-001 and SYNC-001.

Formal approval will follow detailed design and review.

**End of document DM-005.**


---

# Implementation Addendum — Inventory Identity, Locations, Stock Ledger and Physical Counts (30 November 2026)

**Status:** Initial DM-005 inventory foundation implemented and migrated. The warehouse workflow, request/issue approvals and integrations are not yet complete.

## Implemented structures

- `inventory_items`: one company-wide item identity, unique item code, description, configurable category value, manufacturer/part number/barcode, stock method, base unit, packaging description, optional container capacity and minimum stock threshold.
- `inventory_locations`: physical storage hierarchy with warehouse, storage area, shelf, workshop, project-site, vehicle and other location types; optional parent, site and project links.
- `inventory_stock_transactions`: draft/posted/voided stock movement document, unique transaction code, type, occurrence time, source reference, creator, poster and void evidence.
- `inventory_stock_transaction_lines`: positive quantity movement with item, unit, stock condition, from/to locations and optional full/empty container states.
- `inventory_stock_counts`: physical count session tied to one location, counted employee, review evidence and posted adjustment transaction.
- `inventory_stock_count_lines`: immutable-after-review snapshot of system quantity and physically counted quantity by item, condition and container state.
- `inventory_goods_receipts` and `inventory_goods_receipt_lines`: physical delivery evidence, expected/received/accepted/rejected quantities, supplier/delivery references and linked posted receipt transaction. Rejected goods never enter stock.
- `inventory_stock_requests` and `inventory_stock_request_lines`: internal requests with submit/approve/partial/reject/fulfil lifecycle, requested and approved quantities, technical specification and project context.
- `inventory_reorder_thresholds`: minimum stock threshold by item, physical location, condition and optional full/empty container state.
- `inventory_stock_reservations`: approved request quantity committed to a specific item/location/project, with active/fulfilled/released/cancelled lifecycle.
- `inventory_stock_balances`: PostgreSQL view derived only from posted movement lines. It calculates on-hand quantity by company/item/location/condition/container state and calculates full-container litre equivalents.
- `inventory_stock_availability`: balance plus active reservations and per-location threshold, including on-hand, reserved, available and below-minimum quantities.
- `inventory_stock_reservation_fulfilment`: reserved, issued and outstanding quantity per reservation, derived only from posted issue movements.
- `inventory_stock_request_fulfilment`: approved, issued and outstanding quantities per request line, calculated only from posted issue movements.

## Integrity and ledger controls

- Company-safe composite foreign keys for items, locations, projects, sites, employees, transactions and company memberships.
- Item code, location code and transaction code are unique per company. Manufacturer part numbers and barcodes have duplicate-prevention indexes.
- Stock movement quantity must be positive; unit must match the item's permanent base unit.
- A transaction document type must match its line movement types and location direction.
- Full/empty container items use whole drums only, base unit `drum` and a defined litre capacity. Other stock methods cannot carry drum-state values.
- Container reclassification moves a whole container between full and empty states at the same location. This records the camp rule that a partly used diesel drum is counted as empty; it does not pretend to measure the remaining litres in that drum.
- Posting is rejected if any resulting item/location/condition/container balance would become negative.
- A posted transaction and its lines cannot be edited or deleted. Corrections use new adjustment movements.
- Item stock method, base unit and container capacity cannot change after posted movements exist.
- Physical count lines can only be edited while the count is a draft. Review requires a named reviewer/time; posting requires a posted adjustment transaction.
- Goods receipt lines require received quantity to equal accepted plus rejected quantity. Receipt posting requires a linked posted receipt transaction that accounts for every accepted unit exactly; receipt lines are immutable after posting.
- Receipt movements must reference a goods receipt line, match its item/unit/location/condition/container state and cannot exceed accepted quantity.
- Stock requests must be submitted before approval/rejection. Approval requires a named company member and time; partial approval is distinguished from full approval.
- Request-linked issues must match the approved item/unit/container state and cumulative posted issues cannot exceed approved quantity. A request cannot be marked fulfilled while any approved quantity remains outstanding.
- Reorder thresholds must match the item's base unit and full/empty stock method.
- Reservations require an approved request line and cannot exceed either its remaining approved quantity or the physical uncommitted stock at the selected location.
- Reservation creation and stock posting take transaction-level advisory locks for the affected stock bucket/request line to prevent concurrent over-reservation.
- An issue linked to a reservation must match the reservation item/location/condition/container state and cannot exceed its outstanding quantity.
- Unreserved issues, transfers and adjustments cannot consume stock committed to active reservations. Reserved and available quantities are distinct in the availability view.
- A reservation cannot be marked fulfilled until its full reserved quantity has been issued.

## Diesel control

The 200-litre drum implementation records whole full and operationally empty drums. Reclassifying one opened/part-used drum from a group of three full drums produces two full drums (400 litres of full-drum capacity) and one operationally empty drum. The remaining fuel in an opened/part-used drum is deliberately not represented as a precise volume under the current operating rule.

## Deliberate boundaries

1. The initial authenticated inventory API and granular company-scoped permissions are implemented. Project/warehouse-scoped permission evaluation, Team Clerk issue acknowledgement, storekeeper issue authority, delegated approval limits and emergency issue regularisation remain outstanding.
2. Supplier master, purchase-order integration, expected-delivery matching and procurement discrepancy workflows remain outstanding.
3. Reusable tool serialisation, individual tool accountability, returns and missing/damaged-tool workflows remain outstanding.
4. Multi-stage transfer dispatch/in-transit/partial-receipt/final-receipt workflow and independently reviewed missing/lost-in-transit discrepancy closure are implemented.
5. Thresholds and persistent low-stock/diesel alert cycles are implemented. Notification delivery, escalation and dashboard presentation remain outstanding.
6. Machinery repair parts, fuel issue and project consumption must integrate through this ledger in later slices. No stock is automatically created by a purchase request or supplier invoice.
7. Offline synchronisation, attachments, barcodes and management dashboards are not implemented.
8. Financial valuation and accounting remain deferred.

## Implementation references

- Models: `InventoryItem`, `InventoryLocation`, `InventoryStockTransaction`, `InventoryStockTransactionLine`, `InventoryStockCount`, `InventoryStockCountLine`, `InventoryStockIssue`, `InventoryStockReturn`, `InventoryStockTransfer`, `InventoryStockAdjustment` and their line/document models in `app/models/inventory.py`.
- Migrations: `36f05b8e39f4_add_inventory_items_locations_ledger_.py`, `836590ad8e84_add_inventory_receiving_requests_and_.py`, `e4fd5702884b_add_stock_reservations_and_available_.py`, `8822144b8552` (returns), `636eead834b9` and `3faf7fbb8546` (transfers), `a00c099a1eb1` (count reconciliation), `5eb5ea995948` (standalone adjustments).
- View: `inventory_stock_balances`.
- Tests: `test_inventory_ledger_locations_counts_and_diesel_drum_rules`, `test_inventory_receipts_stock_requests_and_location_reorder_thresholds` (includes reservation and unreserved-issue protection).


## Implementation Addendum — Persistent Reorder Alerts (30 November 2026)

**Status:** Persistent low-stock alert lifecycle and immutable event history implemented in PostgreSQL. Notification delivery and escalation are not implemented.

- `inventory_reorder_alerts`: one current alert cycle per active threshold, with open/acknowledged/resolved status, first/last detection, available quantity snapshot, acknowledgement evidence and resolution reason/time.
- `inventory_reorder_alert_events`: append-only event history for opened, acknowledged, reconfirmed and resolved events.
- A company-scoped composite unique key on `(inventory_reorder_thresholds.id, company_id)` supports tenant-safe alert references.
- Threshold changes/deactivation automatically refresh or resolve the corresponding alert.
- Posting stock movements refreshes affected location thresholds.
- Creating, changing, fulfilling or releasing reservations refreshes affected availability alerts.
- Falling below a threshold opens a persistent alert. Continuing shortage refreshes its last-detected quantity/time. Recovery or threshold deactivation resolves the alert. A later shortage creates a new alert cycle rather than reopening historical records.
- Management acknowledgement requires a named company member and timestamp and automatically writes an immutable event.
- Alert identity cannot be changed; resolved alerts cannot be edited; alert records cannot be deleted; event records cannot be updated or deleted.
- Alert state is driven by `inventory_stock_availability`, so active reservations reduce available stock before threshold evaluation.

Migration: `7ef238a53297_add_persistent_inventory_reorder_alerts.py`.

**Remaining:** notification delivery, escalation rules, acknowledgement permissions/API/UI, dashboard presentation and offline event delivery.


## Implementation Addendum — Initial Authenticated Inventory API (30 November 2026)

**Status:** Initial FastAPI endpoints implemented and covered by end-to-end tests. These endpoints are a first API surface, not a complete warehouse application.

### Implemented endpoints

All endpoints are company-scoped under /api/v1/companies/{company_id}/inventory and require an authenticated session plus the endpoint-specific granular permission listed in the access-control addendum below.

- `GET /items` and `POST /items`: list and create central stock items.
- `GET /locations` and `POST /locations`: list and create physical stock locations.
- `GET /availability`: filter by item, location and below-minimum status; returns on-hand, reserved, available, threshold and full-container capacity.
- `POST /reorder-thresholds`: create a per-location minimum threshold.
- `GET /reorder-alerts`: list persistent alert cycles, optionally filtered by status.
- `GET /reorder-alerts/{alert_id}/events`: read the append-only alert history.
- `POST /reorder-alerts/{alert_id}/acknowledge`: record management acknowledgement; database trigger creates the immutable event.
- `GET /goods-receipts` and `POST /goods-receipts`: list and create draft delivery records with expected/received/accepted/rejected quantities.
- `POST /goods-receipts/{receipt_id}/post`: creates and posts the linked stock receipt transaction using accepted quantities only. If every delivered quantity is rejected, the receipt is recorded as rejected and no stock is posted.
- `GET /stock-requests` and `POST /stock-requests`: list and create internal requests for stock already held by the company.
- `POST /stock-requests/{request_id}/submit`: submit a complete draft request.
- `POST /stock-requests/{request_id}/decision`: approve, partially approve or reject a submitted request. Approval requires one explicit quantity per request line; partial approval status is checked against the line quantities.

### API controls

- Company permission checks run before access; unknown or out-of-scope company identifiers return not found.
- All create, post, submit, decision and acknowledgement actions write audit events with actor and request context.
- Business lifecycle and stock integrity remain enforced by PostgreSQL triggers and constraints, not trusted solely to API validation.
- Goods receipt posting links the draft receipt to its draft stock transaction before posting, as required by the database posting guard.
- Request-line approval quantities are flushed before the request header decision, allowing the database to verify all line decisions before the header changes.

### Remaining API work

- Complete project/warehouse-scoped inventory permissions and read filtering, explicit delegated approval limits and emergency issue regularisation.
- Item/location update and deactivation endpoints; threshold list/update/deactivation endpoints.
- In-transit discrepancy/loss handling. Physical count/reconciliation, standalone stock adjustments, controlled full-to-opened/part-used drum reclassification, stock issue, return, transfer, reservation and acknowledgement workflows are implemented.
- Stock-request detail/line fulfilment views. Reservation list/create/release and automatic fulfilment APIs are implemented.
- Supplier/purchase-order integration, reusable tool accountability, notification delivery/escalation, attachments, offline sync and operational UI.

API implementation files: `app/api/inventory.py` and `app/schemas/inventory.py`; router registered in `app/main.py`.


## Implementation Addendum — Granular Inventory Permissions (30 November 2026)

**Status:** The initial inventory API no longer accepts the legacy broad inventory.read or inventory.manage grants. Each endpoint requires an explicit capability.

| Permission | Capability |
|---|---|
| inventory.items.read | View item catalogue |
| inventory.items.manage | Create item definitions |
| inventory.locations.read | View storage locations |
| inventory.locations.manage | Create storage locations |
| inventory.stock.read | View stock balances and availability |
| inventory.thresholds.manage | Configure reorder thresholds |
| inventory.alerts.read | View alerts and event history |
| inventory.alerts.acknowledge | Acknowledge open alerts |
| inventory.receipts.read | View goods receipts |
| inventory.receipts.receive | Create and post physical goods receipts |
| inventory.requests.read | View internal stock requests |
| inventory.requests.create | Prepare stock requests |
| inventory.requests.submit | Submit prepared requests |
| inventory.requests.approve | Approve, partially approve or reject requests |
| inventory.stock.issue | Record actual physical issues against approved requests |
| inventory.issues.read | View physical stock issues and acknowledgement status |
| inventory.issues.acknowledge | Acknowledge receipt of issued materials and tools |
| inventory.reservations.read | View stock reservations and fulfilment status |
| inventory.reservations.create | Reserve available stock for approved project requests |
| inventory.reservations.release | Release unused stock reservations with a recorded reason |
| inventory.returns.read | View stock returns and their condition/disposition |
| inventory.returns.receive | Receive and post returned stock into an authorised location |
| inventory.returns.acknowledge | Independently acknowledge a posted return, excluding its receiver and poster |
| inventory.transfers.read | View transfers and outstanding in-transit quantities |
| inventory.transfers.create | Prepare transfers between authorised locations |
| inventory.transfers.dispatch | Dispatch stock from an authorised source location |
| inventory.transfers.receive | Record physical arrivals at an authorised destination |
| inventory.transfers.discrepancy.report | Report quantities confirmed missing from a dispatched transfer |
| inventory.transfers.discrepancy.review | Independently review transfer loss and discrepancy evidence |
| inventory.transfers.discrepancy.close | Post approved transfer discrepancy closures and remove lost quantities from in-transit stock |
| inventory.counts.read | View physical stock counts and reconciliation variances |
| inventory.counts.create | Create physical stock count snapshots at authorised locations |
| inventory.counts.review | Review count variances independently of the counter |
| inventory.counts.post | Post approved count reconciliations to the stock ledger |
| inventory.adjustments.read | View stock adjustment requests and posted corrections |
| inventory.adjustments.create | Prepare stock adjustment requests with documented reasons |
| inventory.adjustments.review | Review adjustments independently of the requester |
| inventory.adjustments.post | Post approved stock adjustments to the immutable ledger |
| inventory.containers.read | View full/empty container reclassification records |
| inventory.containers.reclassify | Prepare full-to-opened/part-used drum reclassification requests |
| inventory.containers.review | Review container reclassification requests independently |
| inventory.containers.post | Post approved container reclassifications to the immutable stock ledger |

The legacy inventory.read and inventory.manage permission records remain catalogued for historical role records, but current inventory endpoints do not accept them as substitutes for granular grants. The company administrator template receives all granular capabilities. The existing development company_admin role was explicitly granted the 41 current inventory capabilities in audited role-permission changes.

**Important authority boundaries:**

- Team Clerks may be assigned request read/create/submit capabilities for their authorised projects. Their documented delegated approval authority is not enabled by the approval permission alone.
- Team Leaders provide technical requirements and recommendations; their appointment does not automatically grant request approval or warehouse transaction authority.
- Storekeepers require separate receiving, stock-issue, count-creation, adjustment-request and container-reclassification capabilities. Receiving stock does not grant request approval, adjustment approval or purchasing authority. Return receiving, controlled transfer dispatch/receipt and independently reviewed drum reclassification are implemented. Count review and reconciliation posting are separate permissions.
- inventory.requests.approve must only be granted where the company has explicitly authorised that decision-maker. The current request model does not yet calculate estimated request value or enforce a delegated monetary limit.
- Selected write endpoints now support company-wide, exact-site or exact-project scope. Read-list filtering and complete scope coverage remain outstanding before operational role templates can be enabled.
- No prebuilt Storekeeper, Team Clerk or Team Leader inventory role template is assigned yet. The permission catalogue is ready for explicit role construction, but role templates must wait for the delegated-authority and scope rules.

**Validation:** Full backend suite 230 passed; focused catalogue/inventory tests 8 passed; Python compile passed; git diff --check passed; Alembic reported no new upgrade operations. No database schema migration was required.


## Implementation Addendum — Physical Stock Issues and Receipt Acknowledgement (30 November 2026)

**Status:** Physical issue posting and separate receiving-party acknowledgement are implemented in the database and initial authenticated API.

### Database

- inventory_stock_issues records the issue code, approved stock request, source location, issue timestamp, receiving employee, posted stock transaction, issuing user and optional later acknowledgement evidence.
- The issue header is company-safe and linked to the immutable stock transaction.
- A PostgreSQL trigger requires the linked transaction to be posted and of type issue; every movement must draw from the recorded issue location and link to a line belonging to the same approved request.
- Issue records cannot be deleted. Posting identity and movement details cannot be altered. The only permitted later transition is posted to acknowledged, with a named member and timestamp. The request approver cannot be the physical issuer, and the issuer cannot acknowledge their own issue.
- Issue movement lines may reference an active reservation. The reservation must match the request line, item, source location, unit, condition and container state. Database reservation controls prevent issue quantities exceeding the reserved remainder.
- The existing stock-request fulfilment view derives issued and outstanding quantities from posted ledger movements. Reservation fulfilment derives consumption from the same movements.

### API

- GET /stock-issues: list issue records, optionally filtered by request and status.
- POST /stock-issues: post actual quantities from an approved request at an active source location, recording the receiving employee and issuing user.
- POST /stock-issues/{issue_id}/acknowledge: separately record acknowledgement by the project receiving party. Acknowledgement does not create another stock movement.
- Stock request creation, submission, approval and receipt acknowledgement now evaluate company-wide or exact-project permission scope where the request has a project.
- Physical goods receipt and stock issue actions evaluate company-wide, exact-site or exact-project permission scope derived from the inventory location.
- The issue capabilities are inventory.stock.issue, inventory.issues.read and inventory.issues.acknowledge. Reservation capabilities are inventory.reservations.read, inventory.reservations.create and inventory.reservations.release. The company administrator template includes them; the existing development company administrator role received them in audited permission changes.

### Validation

- End-to-end tests cover reservation create/release/automatic fulfilment, reserved and unreserved issues, approved-quantity limits, approval/issue/acknowledgement separation of duties, duplicate acknowledgement, database immutability and stock balance changes.
- Full backend regression suite: 230 passed in 123.74 seconds.
- Python compile check passed.
- Alembic check: no model/schema drift.
- Current Alembic revision: 40f632389ee5.
- Public PostgreSQL base tables: 118; inventory tables: 15.
- Issue table contains zero rows after test cleanup; its immutability trigger is enabled; no inventory user triggers are disabled.

### Remaining boundaries

- Project/site-scoped access is now supported for selected write operations. Read-list filtering and complete scope coverage across every inventory endpoint remain outstanding; no operational Storekeeper or Team Clerk role template has been assigned.
- Monetary delegated approval limits remain blocked on the open business question Q-INV-003: initial SBD limit, included categories, escalation and anti-splitting rules. No amount has been invented.
- At the time of this earlier milestone, container reclassification, in-transit discrepancy/loss closure, reusable-tool accountability and supplier/PO integration remained outstanding. Later addenda record the subsequent reclassification implementation.
- Notification delivery, offline sync integration, attachment handling and operational interfaces remain outstanding.

Migration: 40f632389ee5_add_physical_stock_issue_and_.py.


## Implementation Addendum — Reservation Lifecycle API (30 November 2026)

**Status:** Reservation creation, listing, release and automatic fulfilment are implemented using the existing reservation table and database guards. No additional schema migration was required.

### API

- GET /stock-reservations: list reservations with request-line, location and status filters.
- POST /stock-reservations: reserve available stock for a request line only after approval. Item, project, unit and container state are derived from the approved request rather than trusted from the caller.
- POST /stock-reservations/{reservation_id}/release: release unused reserved stock with a mandatory reason and named actor.
- Posting a stock issue linked to a reservation automatically changes the reservation to fulfilled when its full reserved quantity has been issued. Partial issues leave the remaining quantity reserved.
- Added inventory.reservations.read, inventory.reservations.create and inventory.reservations.release. The company administrator template and existing development company administrator role receive these permissions. Storekeeper test role demonstrates separate stock-issue/reservation capabilities without request-approval or acknowledgement permissions.

### Database controls retained

- Reservations remain allocations, not stock movements. On-hand quantity changes only when a posted ledger transaction is recorded.
- Database triggers reject reservations beyond approved request remainder or available uncommitted stock, and prevent duplicate active reservations for the same request line/location/container state.
- Reservation identity and quantity remain immutable after closure. Fulfilment requires the full reserved quantity to have been issued; release requires timestamp, actor and reason evidence.
- Stock availability and reorder alerts derive reserved quantities from the reservation fulfilment view, not from a manually maintained counter.

### Validation

- End-to-end API tests cover reservation creation, reserved issue, automatic fulfilment, release with reason, unreserved issue and approval/issue/acknowledgement separation of duties.
- Full backend suite: 230 passed in 123.74 seconds.
- Alembic check: no new upgrade operations detected. Current revision remains 40f632389ee5.
- Python compile passed; git diff --check passed.
- Reservation and issue tables are empty after test cleanup; all inventory user triggers remain enabled.

**Remaining at the time of this earlier milestone:** Complete inventory read-scope coverage, tool accountability and supplier/PO integration. The read-scope work is implemented in the later addendum below. Monetary delegated approval remains disabled pending Q-INV-003.


## Implementation Addendum — Controlled Stock Returns (30 November 2026)

**Status:** Draft and posted stock returns are implemented, linked to the exact original issue movement.

### Database

- Added inventory_stock_returns and inventory_stock_return_lines, plus return_line_id on the immutable stock transaction line.
- Each return line identifies the exact original issue transaction line. A database trigger verifies the original issue is posted, the item and unit match, and cumulative posted returns never exceed the quantity issued. The original issue line is locked while validating returns to serialize competing return attempts.
- Return transactions must be linked to a draft return header; every ledger movement must map one-to-one to a return line and the receiving location. Header and line details become immutable after posting.
- Return condition maps to stock disposition: usable to available; incomplete/requires inspection to quarantined; damaged/unusable to damaged. Container state is captured independently so an issued full drum can be returned empty.
- The original issue-line UUID is validated by a database trigger rather than a direct FK because a direct FK would create a circular dependency between transaction lines and return lines. The trigger enforces company, issue-header, transaction, movement, item and unit identity.

### API

- GET /stock-returns lists return headers, optionally filtered by original issue and status.
- POST /stock-returns creates a draft return and its linked draft ledger transaction.
- POST /stock-returns/{return_id}/post posts the ledger movement and return header atomically.
- Added inventory.returns.read and inventory.returns.receive. The company administrator template and development company administrator role include both. Receiving requires the location's company/site/project scope.
- Added inventory.returns.acknowledge for an independent reviewer. The database requires a different user from both the return receiver and poster; project/location scope is checked before acknowledgement.

### Validation

- End-to-end tests cover usable and damaged returns, exact original issue-line linkage, cumulative over-return rejection, and stock-condition balances.
- Full backend suite: 230 passed in 124.17 seconds.
- Alembic downgrade/re-upgrade passed; Alembic check found no schema drift.
- Current revision: 8822144b8552. Public tables: 120; inventory tables: 17; granular inventory permissions: 22.
- Return, return-line, issue and reservation tables are empty after test cleanup; no inventory user triggers are disabled.

**Remaining:** Tool custody handover, missing/damaged-tool investigation and repair clearance, tool-aware transfers/counts/adjustments, supplier/PO integration and the other inventory completion items below. Monetary delegated approval remains disabled pending Q-INV-003.


## Controlled inter-location stock transfers

A stock transfer is a controlled movement between two active locations in the same company. It is not a single immediate source-to-destination movement.

### Lifecycle and ledger treatment

1. **Draft:** records source, destination, item buckets, planned quantities and notes. Draft quantities do not affect stock.
2. **Dispatch:** creates a posted outbound stock issue movement from the source location, linked to each exact transfer line. Source on-hand falls immediately. The transfer becomes `in_transit`.
3. **Receipt:** each physical arrival is recorded as a separate receipt event and posted inbound movement at the destination. This permits partial deliveries over multiple trips/dates.
4. **Partially received:** the transfer remains open while any dispatched quantity has not been received.
5. **Received:** the transfer closes only when all dispatched line quantities have been received.

`inventory_stock_in_transit` derives the remaining quantity per transfer line as dispatched less all posted receipt quantities. In-transit quantities are deliberately not included in either source or destination stock-on-hand/availability. No synthetic warehouse or virtual stock location is created.

### Condition and container handling

- The dispatch line preserves item, base unit, stock condition and full/empty container state.
- Each receipt event records the inspected condition at arrival (`available`, `quarantined` or `damaged`). A damaged arrival enters damaged stock; quarantined stock remains unavailable for issue.
- Full/empty container state must be preserved during transit. A drum cannot silently change from full to empty during a location transfer; any real contents/state change needs a separate controlled reclassification or discrepancy process.
- A transfer line can be received in several events. One transfer line may appear once per receipt event; separate receipt events can record different conditions.

### Database controls

- Four tables: `inventory_stock_transfers`, `inventory_stock_transfer_lines`, `inventory_stock_transfer_receipts`, `inventory_stock_transfer_receipt_lines`.
- Ledger lines link to the exact transfer line for dispatch and exact receipt line for inbound posting. Composite company/item foreign keys prevent cross-company or cross-item links.
- PostgreSQL triggers enforce draft-only editing, source/destination identity, transaction type, movement location, quantity, unit, condition and container-state matching, and immutable posted receipt events.
- The dispatch header cannot be posted without a matching posted issue transaction and one dispatch movement per transfer line. Receipt headers cannot post without a matching posted receipt transaction and one movement per receipt line.
- Receipt line row locks and cumulative database checks prevent receiving more than the dispatched quantity. Transfer status is checked against posted receipt totals.
- The existing reserved-stock availability guard serializes stock buckets and prevents transfers from dispatching quantities already committed to active reservations.
- Unique indexes prevent duplicate item/condition/container/unit buckets on one transfer and duplicate transfer-line entries in one receipt event.

### API and permissions

- `GET /transfers` and `GET /transfers/{id}/lines` list authorised transfer records.
- `GET /transfers/{id}/receipts` and `GET /transfers/{id}/receipts/{receipt_id}/lines` expose each physical arrival event and its received quantities/conditions.
- `GET /transfers/in-transit` reports outstanding dispatched quantities and source/destination context.
- `POST /transfers` creates a draft; `POST /transfers/{id}/dispatch` posts the source movement; `POST /transfers/{id}/receive` records and posts one physical arrival event atomically.
- Permissions: `inventory.transfers.read`, `inventory.transfers.create`, `inventory.transfers.dispatch`, `inventory.transfers.receive`, `inventory.transfers.discrepancy.report`, `inventory.transfers.discrepancy.review` and `inventory.transfers.discrepancy.close`. Create/read checks both location scopes; dispatch checks the source scope; receive and discrepancy reporting check the destination scope; discrepancy review and closure require both source and destination scopes.

### Known follow-up

A dispatched quantity that is lost or formally written off in transit must not be silently treated as received. A separate discrepancy/loss workflow is still required to close that residual quantity with investigation, evidence and delegated approval. Until then, it remains visibly in transit. Transfer read endpoints are location-scoped; the wider inventory read API scope audit remains outstanding.


## Implementation Addendum — Controlled Physical Stock Counts and Reconciliation (30 November 2026)

**Status:** Physical count snapshot, independent review, reconciliation posting and zero-variance completion are implemented.

### Snapshot and workflow
- POST /stock-counts creates a draft at one active location. The server snapshots the current on-hand quantity for each item/condition/container/unit bucket. The request must include every positive stock bucket; extra discovered stock can be entered with a system quantity of zero.
- PUT /stock-counts/{count_id}/lines/{line_id} corrects a counted quantity while the count remains draft.
- GET /stock-counts and GET /stock-counts/{count_id}/lines expose count status, system quantity, observed quantity and variance.
- POST /stock-counts/{count_id}/review requires a reviewer different from the user who prepared the count. A count cannot be reviewed if stock moved after its snapshot; it must be repeated.
- POST /stock-counts/{count_id}/post posts exactly one adjustment movement for every non-zero variance. Positive variance uses adjustment_in; negative variance uses adjustment_out. Every movement references its exact count line.
- A zero-variance count is completed with posted actor/time evidence and no artificial zero-quantity transaction.
- POST /stock-counts/{count_id}/cancel cancels a draft or reviewed count with a mandatory reason.

### Concurrency and database controls
- Count creation acquires a PostgreSQL advisory lock for the physical location before snapshotting.
- Every stock transaction posting acquires the same location lock, ordered across locations for multi-location transactions. The database assigns the authoritative posting timestamp after acquiring the lock; count snapshot time is likewise assigned after acquiring the location lock.
- Review and posting reacquire the location lock and reject any intervening posted movement since the snapshot. This prevents a count variance from overwriting receipts, issues, returns, transfers or other stock changes that happened during counting.
- PostgreSQL guards require a separate reviewer, reviewed status before adjustment, exact count-line/item/unit/location/condition/container matching, and a one-to-one relationship between non-zero variance lines and posted adjustment movements.
- Count lines and posted reconciliation evidence are immutable. Full/empty drum counts require whole-container quantities and a container state.

### Permissions
- inventory.counts.read, inventory.counts.create, inventory.counts.review and inventory.counts.post.
- Count creation and line correction require location-scoped create authority. Review and post require separate location-scoped capabilities. The counter/preparer cannot review their own count.

### Remaining
- At the time of this earlier milestone, in-transit discrepancy/loss closure remained outstanding. It is now implemented as a separate reviewed transfer-discrepancy workflow. A stock adjustment is not a substitute for closing a dispatched transfer as lost.


## Implementation Addendum — Reviewed Standalone Stock Adjustments (30 November 2026)

**Status:** Draft, independent review and posting are implemented for controlled quantity corrections outside physical-count reconciliation.

### Reasons and direction
- Supported reasons: found_stock, loss, write_off, correction, opening_balance and other.
- found_stock and opening_balance permit increases only. loss and write_off permit decreases only. correction and other permit either direction.
- Every adjustment line identifies the item, direction, positive quantity, base unit, stock condition and (for full/empty container items) container state.
- Reason details are mandatory and retained with the posted transaction source reference.

### Workflow and ledger
- POST /stock-adjustments creates a draft adjustment document and its item lines.
- A reviewer different from the creator must approve the draft.
- The reviewer posts the adjustment. Posting creates an immutable adjustment transaction with one ledger movement linked to each exact adjustment line.
- Positive changes use adjustment_in; decreases use adjustment_out. The existing reserved-stock and non-negative-balance guards prevent adjustments from consuming stock already reserved or driving a bucket negative.
- Posted adjustment headers/lines and ledger movements are immutable. Draft/reviewed documents can be cancelled with a mandatory reason.
- GET /stock-adjustments and GET /stock-adjustments/{adjustment_id}/lines provide the read trail.

### Database controls and permissions
- Added inventory_stock_adjustments and inventory_stock_adjustment_lines, plus stock_adjustment_line_id on inventory_stock_transaction_lines.
- PostgreSQL guards enforce reason/direction compatibility, base unit, container state, separate reviewer, exact movement direction/location/quantity/condition and one-to-one document/ledger linkage.
- Permissions: inventory.adjustments.read/create/review/post, each scoped to the adjustment location.

### Remaining
- At the time of this earlier addendum, in-transit discrepancy/loss closure remained a separate workflow. It is now implemented. A stock adjustment is not a substitute for changing a full/empty drum state or closing a dispatched transfer as lost.


## Implementation Addendum — Controlled Full/Empty Drum Reclassification (1 December 2026)

**Status:** Implemented — draft request, independent review, immutable ledger posting and location-scoped granular permissions.

### Operational meaning
- The workflow is deliberately one-way: full to operational empty.
- Operational empty means the drum has been opened or part-used and is no longer counted as a full 200-litre drum. It does not assert that the drum contains zero litres.
- Remaining fuel in a part-used drum is not estimated or fabricated. The stock system records whole drums only under this operating rule.
- Reclassification does not create or destroy a drum. It moves the same whole-container quantity between the full and operationally-empty balance buckets at one location.
- Refilling an empty drum must be recorded as a physical goods receipt, not by reversing this reclassification.

### Workflow and ledger
- POST /container-reclassifications creates a draft document with a code, location, timestamp, mandatory reason details and one or more whole-drum item lines.
- Only items configured as full_empty_containers with base unit drum are accepted. Every line is fixed to full -> empty; partial drum quantities are rejected.
- A reviewer different from the creator must review the document. The same reviewer posts it.
- Posting creates a container_reclassification stock transaction with container_reclassify movements. Each movement is linked to the exact source line and matches its item, whole quantity, unit, location and full/empty states.
- Existing ledger balance guards prevent converting more full drums than are physically on hand or reducing stock below reserved quantities.
- Draft/reviewed documents can be cancelled with a mandatory reason. Posted records and ledger movements are immutable.

### Database controls and permissions
- Migration f3f8c1da070d adds inventory_container_reclassifications and inventory_container_reclassification_lines, plus exact source-line linkage on stock transaction lines.
- PostgreSQL guards enforce draft-only line edits, full-to-empty direction, full/empty item type, exact ledger linkage, independent reviewer, reviewer posting, and that no standalone container-reclassification transaction can be posted without its reviewed source document.
- Permissions: inventory.containers.read/reclassify/review/post, each scoped to the affected location.

### Remaining
- At the time of this reclassification addendum, in-transit discrepancy/loss closure remained separate. It is now implemented. Reclassification cannot be used to hide a missing drum or transfer discrepancy.


## Implementation Addendum — Controlled In-Transit Loss and Discrepancy Closure (1 December 2026)

**Status:** Implemented — report, independent review, final closure and loss-adjusted in-transit balances.

### Workflow
- A discrepancy report is allowed only for a dispatched transfer that still has quantity in transit.
- The report identifies the transfer, reporting employee, timestamp, reason code (missing, lost_in_transit, stolen, destroyed or other), mandatory details and the affected transfer-line quantities.
- Draft report lines are editable only while the report remains draft. A reviewer different from the reporter must approve it, and that reviewer must post/close it.
- A posted discrepancy is immutable and permanently records the quantity formally closed as lost from the transfer. It does not create destination stock and does not use a fabricated source/destination stock movement.
- If some quantity remains in transit after loss closure, that balance remains visible and can still be received or investigated. When all dispatched quantity is accounted for, the transfer becomes received if there was no loss, or closed_with_discrepancy if any quantity was formally lost.
- A later physical receipt cannot exceed the remaining quantity after posted receipts and closed losses. Loss closure cannot exceed dispatched quantity less posted receipts and prior losses.
- Damaged stock that physically arrives is recorded through the normal receipt workflow with damaged/quarantined condition. This loss workflow is for quantity confirmed missing, stolen, destroyed or otherwise unrecoverable before receipt.

### Database and permissions
- Migration 3027dd2ad149 adds inventory_stock_transfer_discrepancies and inventory_stock_transfer_discrepancy_lines.
- The in-transit view and API now derive remaining quantity as dispatched minus posted receipts minus posted loss closures. Receipt and loss aggregates are calculated independently to prevent join fan-out double counting.
- PostgreSQL guards serialize receipt/loss posting against the transfer header, prevent over-closure and over-receipt, require exact transfer-line identity, enforce independent review and reviewer-only closure, and automatically refresh transfer status after posted receipts or discrepancies.
- Permissions: inventory.transfers.discrepancy.report, inventory.transfers.discrepancy.review and inventory.transfers.discrepancy.close. Reporting is scoped to the destination; review and closure require both source and destination location scopes.

### Remaining
- At the time of this transfer-discrepancy milestone, full inventory read-scope coverage, delegated monetary approval rules, supplier/PO integration, reusable-tool accountability, notification delivery/escalation, offline sync and operational UI remained outstanding. The read-scope work is implemented in the later addendum below.


## Implementation Addendum — Site/Project-Scoped Inventory Read Filtering (1 December 2026)

**Status:** Implemented — all physical-location inventory reads and threshold writes respect company/site/project grants; shared item identity remains company-wide.

### Location-scoped records
- Inventory location listing returns only locations for which the user has inventory.locations.read at company, site or project scope.
- Unfiltered stock availability returns only balances at locations visible under inventory.stock.read. An explicit request for an unauthorised location returns 403 rather than exposing whether stock exists there.
- Goods receipt, stock issue, reservation, return and reorder-alert lists filter by their physical location and the corresponding granular read permission.
- Reorder-alert event history and acknowledgement require permission at the alert's location.
- Reorder-threshold creation requires inventory.thresholds.manage at the target location.
- Transfer, transfer receipt, in-transit, and transfer-discrepancy reads require scope at both source and destination locations. Count, adjustment and container-reclassification records and their line reads are scoped to their owning location.

### Project-scoped records and global catalogue
- Stock requests use inventory.requests.read at their linked project scope. Projectless requests require company scope.
- The item catalogue remains company-wide because item identity and base-unit definitions are shared across locations; visibility of stock balances remains location-scoped.
- Where a location has both site and project identity, either matching site scope or matching project scope can authorise the location.

### Validation
- Added site-scope API test: the same authenticated user sees only Site A locations and stock balances, receives 403 for explicit Site B availability, can create a reorder threshold at Site A, and receives 403 when attempting the same action at Site B.
- Full backend suite after batch-filter optimisation: 231 passed in 173.51 seconds.
- No schema migration was required. Alembic check reports no schema drift; Python compile and git diff --check passed.

### Remaining
- Delegated monetary approval rules, supplier/PO integration, reusable-tool accountability, notification delivery/escalation, offline sync and operational UI remain outstanding.


## Implementation Design Addendum — Reusable Tool Accountability (1 December 2026)

### 1. Use the existing individual-asset stock method

The existing `inventory_items.stock_method = 'individual_asset'` value is the intended path for reusable tools. The register foundation is implemented in migration `fd20fcefdc31`; exact-asset issue/return custody integration is implemented in migration `80d4917f3adc`. Continue this as an inventory subledger, not as a separate unconnected asset register.

- Only selected company-owned reusable tools receive individual records. Low-value consumables and inexpensive items remain quantity-tracked.
- Each physical tool receives one stable, company-unique asset tag. Manufacturer serial numbers are optional and unique within the company when supplied.
- QR/barcode scanning is not required for the initial pilot. A human-readable asset tag is sufficient.
- A toolbox or tool chest is a storage location/grouping, not a reason to treat every tool inside as one opaque asset. Individual tools can be issued together under one stock issue.
- Mechanics' personal tool sets are excluded. Only company-owned tools are managed.

### 2. Identity and stock-ledger relationship

- Add an individual tool identity record linked to the central inventory item, with asset tag, optional serial number, current location/condition/status and current custodian/project where applicable.
- Preserve an append-only tool event history for registration, issue, return, custody handover, missing/recovered, condition change, repair and retirement.
- Every stock movement of an individually tracked tool must identify the exact tool and represent exactly one physical asset (quantity 1 in the item's base unit).
- The existing stock movement ledger remains authoritative for quantity and location balances. The tool register is its identity/custody subledger and must reconcile to it.
- Registering tools already physically on hand creates identity records only. It must never create an additional stock movement or increase quantity. Registration is limited by the verified unregistered on-hand balance for that item, location and condition.
- Goods receipts may establish aggregate on-hand quantity before individual identities are registered. Unregistered individual-asset stock cannot be issued until the physical tools have been registered.

### 3. Issue and return responsibility

- The storekeeper remains responsible for recording and posting physical stock issues and returns.
- An issue of an individual-asset item must identify the exact tool asset IDs. Each tool is linked to its own issue movement line, while the issue header can still group the tools under one request, project and receiving Team Clerk.
- The receiving Team Clerk acknowledges the issue separately from the storekeeper's posting. The acknowledgement is scoped to the project/request and remains an auditable user action.
- On return, the storekeeper records each exact tool received, actual condition and receiving location. Damaged, incomplete or inspection-required tools do not become available for issue.
- The Team Clerk can review and acknowledge the posted return. The storekeeper/receiver cannot acknowledge their own return transaction.
- Existing quantity-based issue and return workflows remain unchanged for ordinary consumables and non-individual stock.

### 4. Custody handover and incidents

- A change of Team Clerk must explicitly hand over every outstanding company tool assigned to the project. The handover changes custody, not warehouse quantity, and records outgoing and incoming custodians with acknowledgement.
- A missing tool creates an investigation record linked to its last issue, project and recorded custodian. It does not automatically accuse an employee or create a payroll deduction.
- If a tool goes missing while already issued, its warehouse stock was already reduced at issue. Confirming the loss must not post a second quantity decrease.
- Damaged tools retain their identity and history. They cannot be issued again until a documented inspection/repair clearance returns them to an issuable condition.
- Personal mechanic tool sets remain outside this workflow.

### 5. Integrity gates and implementation order

No generic aggregate endpoint may bypass individual identities. Exact-asset issue and return are now supported and database-guarded. Transfer, stock count and adjustment paths still reject individual-asset movements until their tool-aware workflows are implemented. A partial implementation must not silently permit anonymous movements.

Implementation order:
1. Tool identity register and reconciliation against existing on-hand balances.
2. Exact-asset issue/return integration and independent Team Clerk acknowledgements — implemented.
3. Custody handover between Team Clerks — implemented in migration 86cb1ee06190.
4. Missing/damaged incident investigation and repair clearance.
5. Tool-aware inter-location transfers, physical counts and adjustments.

This is the approved engineering direction for the tool-accountability implementation. It does not enable operational role templates or delegated monetary approval. Q-INV-003 remains open.


### 6. Implementation status — 1 December 2026

The reusable-tool register and exact issue/return custody workflow are implemented and verified:

- Migration fd20fcefdc31 adds inventory_tool_assets and inventory_tool_events; migration 80d4917f3adc links custody events to exact stock transaction lines and adds the controlled issue/return lifecycle; migration 86cb1ee06190 adds project-level custody handovers and exact handover-line event linkage.
- Company-unique asset tags and optional company-unique manufacturer serial numbers identify each registered tool.
- Registration is limited to verified unregistered on-hand stock for the exact item, location, unit and condition. It creates no stock movement or quantity. A location advisory lock serialises registration against stock movements.
- The database generates immutable registration, issue, return and handover events. Tool identity cannot be directly edited or deleted; custody state changes only through the guarded event workflow.
- Each individual tool issue/return is quantity one and links to the exact asset and original issue line. Anonymous aggregate outflows and unsupported transfer/count/adjustment movements are blocked.
- Issue records the receiving employee and project as current custodian context. Return records the exact receiving location and condition; damaged/quarantined tools return as `under_repair`, not available stock.
- Storekeeper posting and Team Clerk acknowledgement remain separate. A user who posted/received a return cannot acknowledge that same return.
- Scoped APIs provide tool registration, listing, event history and project-level custody handover preparation, listing, line review, acknowledgement and cancellation. Permissions inventory.tools.read, inventory.tools.register, inventory.tools.handover and inventory.tools.handover.acknowledge are catalogued.
- The integrated regression test verifies registration, anonymous-issue rejection, exact two-tool issue, custody state, issue acknowledgement, usable and damaged returns, independent return acknowledgement, duplicate-return rejection, two-tool project handover, independent incoming acceptance, self-acknowledgement rejection, pending handover cancellation, immutable event history and unchanged stock availability.
- Project-level advisory locks serialize tool issue, return and handover. The database rechecks the full outstanding project tool set and outgoing custody when the incoming custodian accepts; changed tool lists require cancellation and a fresh handover.
- Focused tool test passed; full backend suite: 232 passed in 178.32 seconds. Migration downgrade/re-upgrade passed; Alembic reports no schema drift.

Current revision 86cb1ee06190; database contains 134 public tables, 31 inventory tables and 46 granular inventory permissions. Tool test data is cleaned (zero tool assets, events, handovers or handover lines); all inventory user triggers are enabled. Implementation is committed locally as dc01aa7 and 4a8569d; nothing has been pushed.

Still outstanding: missing-tool investigation and recovery, repair clearance/retirement workflow, and tool-aware inter-location transfers, physical counts and adjustments. The implemented register/issue/return/handover workflow is not yet the complete reusable-tool lifecycle.


### 7. Implementation status — project-level Team Clerk custody handover (1 December 2026)

The approved project-level handover workflow is implemented in migration 86cb1ee06190.

- inventory_tool_custody_handovers records the project, handover code, outgoing/incoming employee custodians, preparer, lifecycle state, incoming acknowledgement actor/time/notes and cancellation evidence.
- inventory_tool_custody_handover_lines stores an immutable snapshot of every outstanding individually tracked tool included in the handover. The snapshot records the exact asset tag and from/to employee identities.
- The outgoing employee must have held a Team Clerk appointment on the project. The incoming employee must have a current or future Team Clerk appointment, rechecked when acceptance is acknowledged.
- Preparation is rejected unless every issued individual tool assigned to the project is currently recorded under the nominated outgoing custodian. Mixed custody must be reconciled first; tools are never silently omitted.
- The incoming acceptance must be performed by a different authenticated user from the preparer. Acceptance rechecks the complete project tool set and confirms every asset remains issued to the outgoing custodian. If the set or custody changed, acknowledgement fails and a fresh handover is required.
- PostgreSQL guards enforce pending/acknowledged/cancelled lifecycle evidence, immutable header identity and line snapshots, complete project tool-set coverage and exact event linkage. Each accepted line creates one append-only handed_over event; current custodian changes while project assignment and warehouse quantity remain unchanged.
- Pending handovers can be cancelled only by their preparer, with a recorded reason. Acknowledged/cancelled records cannot be edited or deleted.
- Project-level advisory locks serialize issue, return and handover operations to prevent the outstanding tool list changing concurrently with acceptance.
- APIs: list handovers by project; list exact handover lines; create a handover; independently acknowledge acceptance; cancel a pending handover.
- Permissions: inventory.tools.handover and inventory.tools.handover.acknowledge. The system company-admin template includes both. The development SPETD company administrator role was granted both with an audit event.
- End-to-end regression verifies two tools are handed over, the preparer cannot acknowledge, incoming acceptance records two immutable events, a second pending handover can be cancelled, and stock availability remains identical before and after the custody change.
- Full backend suite: 232 passed in 178.32 seconds. Migration downgrade/re-upgrade passed; Alembic check reports no schema drift; Python compile and git diff check passed.
- Current revision 86cb1ee06190; 134 public tables, 31 inventory tables and 46 granular inventory permissions. Test data cleaned; all inventory user triggers enabled. Local implementation commits dc01aa7 and 4a8569d; nothing pushed.

Remaining: missing-tool investigation/recovery, documented inspection and repair clearance/retirement, and exact-identity tool-aware transfers, physical counts and adjustments. Supplier/PO integration and Q-INV-003 delegated monetary approval remain separate outstanding work.


### 7.1 Team Clerk appointment validation

The project-level handover API validates project responsibility as well as employee identity. The outgoing custodian must have held a Team Clerk appointment on the project; the incoming custodian must have a current or future Team Clerk appointment at preparation time. The incoming appointment is rechecked when acceptance is acknowledged. This authorization hardening is covered by the integrated reusable-tool regression; the focused test passed and the full backend suite passed (**232 passed in 181.15 seconds**). No migration was required.


### 8. Implementation status — project-issued missing-tool investigation and recovery (1 December 2026)

Migration a4e5ad53a3ae implements the missing-tool investigation workflow for individually tracked tools issued to a project.

- inventory_tool_missing_investigations snapshots the exact asset, latest verified issue transaction line, project, last-known custodian, report actor/time/reason and resolution evidence.
- inventory_tool_missing_investigation_notes is append-only. Notes may be added only while the investigation remains open.
- A missing report is accepted only while the tool is issued to a project and has a recorded custodian. Warehouse/in-stock discrepancies are deliberately excluded and must be handled through physical counts and stock adjustments.
- The database creates an immutable missing_reported event and changes the tool asset status to missing. It does not create a stock movement or quantity change.
- The reporter cannot resolve their own case. An independent authorized user resolves the case with notes as recovered or confirmed_lost.
- Recovered appends a recovered event and restores status to issued, retaining the project and custodian. The existing stock-return workflow handles any later physical return.
- Confirmed lost appends missing_confirmed_lost and leaves the asset status missing. It does not post a second stock decrease because the original issue already reduced stock.
- Neither missing outcome creates a payroll deduction, wage adjustment or employee punishment.
- inventory_tool_events now includes missing_investigation_id. PostgreSQL guards enforce latest issue-line linkage, current project custody, independent resolution, immutable notes and event-to-investigation linkage.
- APIs: project-scoped investigation list; report a missing project tool; list/add investigation notes; independently resolve a case.
- Permissions: inventory.tools.missing.report, inventory.tools.missing.investigate and inventory.tools.missing.resolve. The system company-admin template includes all three; the development SPETD company administrator role was granted them with an audit event.
- End-to-end regression covers missing report, notes, duplicate open case rejection, self-resolution rejection, recovery, confirmed loss, unchanged stock quantities, and the warehouse-only report rejection.
- Full backend suite: 232 passed in 188.63 seconds. Migration downgrade/re-upgrade passed; Alembic check reports no schema drift; Python compile and git diff check passed.
- Current revision a4e5ad53a3ae; 136 public tables, 33 inventory tables and 49 granular inventory permissions. Test data cleaned; all inventory user triggers enabled.

Remaining: damaged-tool inspection, repair clearance and retirement; exact-identity tool-aware transfers, physical counts and adjustments; supplier/PO integration and remaining inventory requirements. Q-INV-003 delegated monetary approval remains disabled.
