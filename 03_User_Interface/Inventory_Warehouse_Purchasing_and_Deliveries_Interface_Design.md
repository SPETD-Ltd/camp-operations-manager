# UI-008 — Inventory, Warehouse, Purchasing and Deliveries Interface Design

**Document ID:** UI-008  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Document:** Inventory, Warehouse, Purchasing and Deliveries Interface Design  
**Part:** 1 of 4

# Part 1 — Inventory Overview, Warehouse Structure and Stock Management

## 1. Purpose

This document defines the user interface requirements for inventory, warehouse, purchasing and delivery management within Camp Operations Manager.

The objective is to provide reliable visibility of company stock, simplify the storekeeper's daily work and connect material requirements with purchasing and operational activities.

The interface must support practical stock control without introducing unnecessary administrative procedures.

## 2. Design principles

Inventory and warehouse interfaces must follow these principles:

- Clear identification of stock items.
- Reliable physical stock balances.
- Simple receiving and issuing workflows.
- Traceability of stock movements.
- Separation of purchasing, receiving and issuing responsibilities.
- Practical support for consumables and reusable equipment.
- Clear identification of shortages and discrepancies.
- Integration with projects, machinery and financial records.
- Offline operation where necessary.
- Consistent presentation across desktop, web and Android.

The system must distinguish recorded stock from physical stock and must never assume that an item has been received merely because it has been ordered.

## 3. Inventory dashboard

The inventory dashboard should provide a company-wide overview of stock.

It should display:

- Total registered stock items.
- Items currently available.
- Items below minimum stock levels.
- Items awaiting delivery.
- Items recently received.
- Items recently issued.
- Items with discrepancies.
- Items requiring management attention.

The dashboard should allow filtering by:

- Warehouse or storage location.
- Item category.
- Stock status.
- Project.
- Supplier.
- Date range.

The dashboard should prioritise important shortages rather than displaying a large amount of unnecessary information.

## 4. Warehouse structure

The system should support one or more warehouses and storage locations.

A warehouse may contain different storage areas or stock categories.

Examples include:

- General consumables.
- Machinery spare parts.
- Workshop supplies.
- Tools and equipment.
- Fuel and lubricants.
- Construction materials.
- Food and camp supplies.

The system should distinguish the physical storage location from the project or cost centre to which stock is allocated.

Materials delivered directly to a project site should also be supported without requiring them to pass through a central warehouse.

## 5. Stock item register

Every managed stock item should have a unique system identity.

The item record should include:

- Item ID.
- Item name.
- Category.
- Description.
- Unit of measurement.
- Technical specification, where applicable.
- Preferred or known supplier, if recorded.
- Storage location.
- Minimum stock level, where applicable.
- Current recorded balance.
- Main photograph, where useful.

The interface should allow authorised users to create new items and update descriptions or specifications.

The system must avoid creating duplicate items with slightly different names.

## 6. Item categories

The system should support configurable stock categories.

Examples include:

- Machinery spare parts.
- Vehicle spare parts.
- Oils and lubricants.
- Fuel.
- Tools.
- Construction materials.
- Workshop consumables.
- Electrical supplies.
- Plumbing supplies.
- Food and kitchen supplies.
- General consumables.

Categories should help users find items quickly.

The system should not require every item to belong to an excessively detailed classification structure.

## 7. Units of measurement

Each stock item must have a defined unit of measurement.

Examples include:

- Pieces.
- Units.
- Kilograms.
- Litres.
- Metres.
- Rolls.
- Boxes.
- Bags.
- Sets.
- Drums.

Liquids should use litres as the standard quantity unit, regardless of the container size.

The interface should prevent inconsistent units from being used for the same stock item without an authorised conversion rule.

Where a supplier sells an item in a different packaging unit, the received quantity should be converted into the stock unit accurately.

## 8. Stock balances

The inventory interface should display the current recorded stock balance for each item.

The balance should be calculated from recorded stock transactions.

These transactions may include:

- Initial stock entry.
- Goods received.
- Stock issued.
- Stock returned.
- Stock transferred.
- Stock adjustments.
- Damaged or written-off stock.

The system should preserve the transaction history supporting the displayed balance.

Users must not be able to change a stock balance silently without creating an identifiable adjustment record.

## 9. Physical stock verification

The interface should support physical stock checks.

The storekeeper should be able to compare the physical quantity with the recorded balance.

The stock-check record should include:

- Item.
- Storage location.
- Recorded balance.
- Physically counted quantity.
- Difference.
- Date.
- Person performing the count.
- Explanation, where known.

Discrepancies should be recorded for review.

The system must not automatically assume theft, negligence or responsibility from a difference.

Management should be able to review the discrepancy and approve any required correction.

## 10. Minimum stock levels

Authorised users should be able to establish minimum stock levels for relevant items.

The system should warn when the recorded balance reaches or falls below the defined threshold.

Minimum levels should be configurable by item and, where necessary, by storage location.

The interface should distinguish:

- Normal stock.
- Low stock.
- Stock exhausted.
- Replenishment requested.
- Replenishment ordered.
- Delivery pending.
- Delivery received.

An order must not automatically clear a shortage warning.

The warning should clear only when the relevant physical stock has been received, recorded and acknowledged.

## 11. Diesel drum management

The system should support the company's practical diesel drum counting method.

Standard diesel drums should be recorded as 200-litre drums.

For ordinary stock control, drums should be classified as:

- Full.
- Empty.

A partially used drum should be counted as empty for replenishment purposes.

The system should not require exact remaining litres for every partially used drum.

The low-stock warning threshold should be two full drums.

This represents 400 litres of full-drum stock.

The replenishment workflow should support the usual delivery batch of eight drums.

The warning should remain active until newly delivered drums have physically arrived, been recorded and acknowledged.

The system should not clear the warning simply because a purchase has been requested or an order placed.

## 12. Stock movement history

Every stock movement should create a transaction record.

The history should identify:

- Item.
- Quantity.
- Unit.
- Transaction type.
- Source location.
- Destination location, where applicable.
- Responsible person.
- Date and time.
- Related project or activity.
- Supporting document or photograph, where relevant.

The system should allow authorised users to review the complete movement history of an item.

Previous transactions must not be overwritten by later stock movements.

## 13. Stock transfers

The system should support transfers between warehouses or storage locations.

A transfer should identify:

- Item.
- Quantity.
- Origin.
- Destination.
- Person responsible.
- Dispatch date.
- Receipt date.
- Receiving person.
- Any discrepancy.

The interface should distinguish dispatched stock from stock physically received at the destination.

A transfer must not be treated as complete merely because it has been recorded as sent.

## 14. Stock availability

The inventory interface should distinguish physical stock from stock already committed to operational requirements.

Where relevant, it should display:

- Physical recorded balance.
- Reserved quantity.
- Issued quantity.
- Pending receipts.
- Available quantity.

The system should not treat goods on order as physically available.

The interface should help users understand whether a requested quantity can actually be supplied.

## 15. Acceptance criteria

Inventory overview and stock-management interfaces should be tested to confirm that:

- Stock items have unique identities.
- Units of measurement remain consistent.
- Stock balances derive from recorded transactions.
- Physical counts can be compared with recorded quantities.
- Discrepancies are visible and traceable.
- Minimum stock levels can be configured.
- Shortage warnings remain active until physical receipt is confirmed.
- Diesel drum counting follows the established full/empty method.
- Partial diesel drums are counted as empty for replenishment purposes.
- Stock transfers distinguish dispatch from receipt.
- Physical stock is distinguishable from stock on order.
- Users cannot silently overwrite stock history.

**End of Part 1 of 4.**
# Part 2 — Stock Issues, Returns, Tools and Storekeeper Operations

## 16. Purpose

This section defines the interfaces used for everyday warehouse operations, including stock issues, returns, reusable tools and consumable supplies.

The objective is to make the storekeeper's work straightforward while maintaining reliable records of what enters and leaves company stock.

The interface should support practical field workflows without unnecessary paperwork.

## 17. Storekeeper dashboard

The storekeeper should have a dedicated dashboard focused on daily stock operations.

It should display:

- Current stock balances.
- Low-stock warnings.
- Items awaiting receipt.
- Recent deliveries.
- Outstanding stock requests.
- Items awaiting collection.
- Tools currently issued.
- Tools overdue for return, where applicable.
- Stock discrepancies requiring attention.

The dashboard should prioritise immediate warehouse work.

It should not display management information unrelated to the storekeeper's responsibilities.

## 18. Storekeeper responsibilities

The storekeeper is responsible for recording physical stock received, issued, returned and counted.

The interface should support these responsibilities without transferring purchasing authority to the storekeeper.

The storekeeper should be able to:

- Receive physical deliveries.
- Record quantities received.
- Record stock issued.
- Record returned items.
- Maintain physical stock balances.
- Record reusable tool movements.
- Perform stock counts.
- Report shortages and discrepancies.

The system should distinguish these warehouse activities from purchasing approval and supplier management.

## 19. Stock issue requests

Personnel requiring stock should be able to submit a request through the appropriate workflow.

A request should identify:

- Requesting person.
- Team or department.
- Project or operational activity.
- Required item.
- Quantity.
- Required date.
- Reason, where appropriate.

The interface should allow authorised personnel to review the request.

The storekeeper should be able to see approved or otherwise authorised requests requiring fulfilment.

A request must not automatically reduce stock.

Stock should only be deducted when the physical issue has taken place and has been recorded.

## 20. Stock issue records

When stock is issued, the storekeeper should record:

- Item.
- Quantity.
- Unit.
- Recipient.
- Receiving team.
- Project or cost centre.
- Date and time.
- Person issuing the stock.

The receiving person should acknowledge receipt where appropriate.

The transaction should immediately update the recorded stock balance.

The system should preserve the issue history.

## 21. Team Clerk acknowledgement

Where materials are delivered to a project or team, the receiving Team Clerk should acknowledge the delivery.

The interface should distinguish:

- Stock issued by the storekeeper.
- Stock physically delivered.
- Stock received by the team.
- Quantity acknowledged.
- Any discrepancy.

An issue must not be treated as fully acknowledged merely because the storekeeper marked it as dispatched.

This distinction is particularly important when materials are transported separately from the storekeeper.

## 22. Direct-to-project deliveries

Some materials may be delivered directly to a project site rather than through the warehouse.

The system should support this arrangement.

The delivery record should identify:

- Supplier or source.
- Item.
- Expected quantity.
- Actual quantity received.
- Delivery location.
- Receiving person.
- Related project.
- Date.
- Supporting photographs or documents.
- Any discrepancy.

The physical receiving process should remain separate from purchasing approval.

The relevant authorised person should confirm the delivery.

## 23. Consumable stock

The interface should support consumables that are issued and consumed during normal work.

Examples include:

- Nails.
- Bolts and nuts.
- Filters.
- Oils.
- Grease.
- Fuel.
- Workshop supplies.
- General construction consumables.

The system should record quantities received, issued and remaining.

The interface should not require individual item tracking after ordinary consumables have been issued for use.

Where an item is issued in bulk, the quantity and receiving responsibility should be recorded.

## 24. Reusable tools and equipment

Reusable tools should be managed separately from consumable stock.

The system should record:

- Tool identity.
- Description.
- Photograph, where useful.
- Current condition.
- Storage location.
- Person or team responsible.
- Issue date.
- Return date.
- Condition on return.

The interface should make it easy to establish who currently holds a company tool.

A missing or damaged tool should be recorded for review rather than automatically resulting in blame or deduction.

## 25. Tool issue and return

The storekeeper should have a simple tool issue and return workflow.

When a tool is issued, the record should identify:

- Tool.
- Recipient.
- Team or project.
- Issue date.
- Initial condition.
- Issuing person.

When returned, the record should identify:

- Return date.
- Receiving person.
- Condition.
- Missing components, if any.
- Damage, if any.

The interface should support partial returns where several tools were issued together.

The system should identify outstanding tools without requiring the storekeeper to search through individual historical records.

## 26. Missing or damaged tools

The interface should provide a workflow for reporting missing or damaged company tools.

The record should capture:

- Tool identity.
- Previous issue record.
- Responsible team or recipient.
- Date discovered.
- Description.
- Photographs, where appropriate.
- Initial findings.
- Follow-up action.
- Final resolution.

The system must not automatically assign financial liability or deduct money from an employee.

Any investigation or management decision should be recorded separately.

## 27. Mechanics' toolbox records

The system should support the specific mechanics' toolbox workflow.

Mechanics may have personal tool sets that remain under their individual responsibility.

These personal tools should not routinely pass through the storekeeper's issue and return process.

Company-owned workshop tools should remain distinguishable from personal mechanic-owned tools.

The interface should support recording one complete mechanics' toolbox for the initial practical workflow test without requiring a full inventory of every workshop tool.

## 28. Returns to stock

The system should support the return of unused materials and reusable items.

The return record should identify:

- Item.
- Quantity.
- Returning person.
- Original issue, where available.
- Condition.
- Date.
- Receiving storekeeper.

Reusable items should be inspected before being returned to available stock.

Damaged or unusable materials should be recorded separately.

The system should not automatically restore damaged goods to usable stock.

## 29. Stock adjustments

Authorised users should be able to record stock adjustments when physical verification identifies a discrepancy.

An adjustment should include:

- Item.
- Previous recorded balance.
- Physical quantity.
- Difference.
- Reason, if known.
- Person reporting the discrepancy.
- Authorising person.
- Date.

The original transaction history must remain intact.

Adjustments should create additional records rather than silently changing historical transactions.

## 30. Warehouse photographs

The warehouse interface should support photographs of:

- Received goods.
- Damaged materials.
- Tools issued or returned.
- Stock storage areas.
- Discrepancies.
- Unusual or unidentified items.

Photographs should be linked to the relevant transaction or item.

The original image should be preserved.

Photographs should support identification and verification rather than replace required quantity records.

## 31. Acceptance criteria

Warehouse issue and return interfaces should be tested to confirm that:

- The storekeeper can record receipts and issues easily.
- Stock requests do not automatically reduce stock.
- Actual issues update stock balances.
- Team Clerks can acknowledge project deliveries.
- Direct-to-project deliveries are supported.
- Consumables and reusable tools are treated differently.
- Tool issue and return records identify responsibility.
- Missing and damaged tools can be investigated without automatic blame.
- Personal mechanic tools are not treated as ordinary warehouse stock.
- Returned items are checked before becoming available again.
- Stock adjustments preserve transaction history.
- Photographs remain linked to the correct records.

**End of Part 2 of 4.**
# Part 3 — Purchasing, Suppliers, Deliveries and Receiving

## 32. Purpose

This section defines the interface for purchasing activities, supplier information, purchase approvals and delivery coordination.

The system should support the company's actual purchasing practices without introducing unnecessary administrative procedures.

Purchasing, financial recording and physical stock receipt are related activities, but they must remain distinct.

The system should provide visibility over what has been requested, approved, purchased, delivered and received.

## 33. Purchasing overview

The purchasing interface should provide an overview of:

- Requests awaiting review.
- Purchases awaiting approval.
- Approved purchases not yet completed.
- Purchases currently in progress.
- Expected deliveries.
- Deliveries received.
- Delivery discrepancies.
- Supplier information.
- Historical purchase records.

The interface should allow management to identify outstanding purchases quickly.

It should not require every ordinary purchase to follow a lengthy approval process.

## 34. Purchasing responsibilities

Purchasing responsibilities should reflect the company's existing delegation of authority.

The system should distinguish between:

- Operational requests for goods.
- Technical specifications and recommendations.
- Purchasing approval.
- Actual purchasing and collection.
- Physical delivery and receipt.
- Financial recording and reconciliation.

The General Managers retain management authority over purchases requiring their approval.

Routine purchases may be handled by Brian within the authority and discretion assigned to him.

The system should not assume that the storekeeper is responsible for purchasing.

## 35. Brian's purchasing interface

Brian requires an interface available in both Chinese and English.

He should be able to understand purchasing requests, item descriptions, quantities, delivery information and instructions in Chinese.

The interface should support straightforward purchasing activities, including:

- Viewing authorised purchasing requests.
- Identifying the exact required item.
- Checking quantities.
- Recording the shop or supplier.
- Recording the actual purchase price.
- Recording the purchase date.
- Attaching photographs of goods or receipts.
- Recording collection or delivery arrangements.
- Reporting unavailable items.
- Requesting clarification.

The system should not assume that Brian can communicate effectively in English.

Translations must preserve the actual meaning of the purchasing instructions.

## 36. Exact-item purchasing

Where a purchase concerns a technical item or spare part, the purchasing record should preserve the exact specification provided by the person requesting it.

This may include:

- Manufacturer.
- Model.
- Part number.
- Dimensions.
- Technical description.
- Required quantity.
- Reference photograph.
- Supplier reference.

Brian should not be expected to select an alternative technical item without clarification.

If the exact item is unavailable, the interface should allow him to report this and request instructions.

Substitutions must not be silently accepted.

## 37. Routine consumables

Brian may purchase ordinary consumables from available shops and suppliers.

The system should support flexible supplier selection rather than forcing every routine purchase through a fixed preferred-supplier catalogue.

Examples include ordinary household, kitchen, camp and workshop supplies.

The purchasing record should capture the actual supplier and price.

Historical prices should accumulate naturally through completed purchase records.

This information can later help management compare prices and suppliers.

## 38. Unusual or exceptional purchases

Unusual purchases should be escalated to management.

Examples include:

- New kitchen equipment.
- Unusual quantities.
- Significant purchases outside normal requirements.
- Items requiring technical evaluation.
- Purchases involving substantial expenditure.
- Items for which the specification is unclear.

The interface should allow Brian to submit a photograph, description and price information for review.

The General Managers should be able to approve, reject or request clarification.

The system should not automatically treat every ordinary consumable purchase as an exceptional purchase.

## 39. Purchasing requests and approvals

A purchase request should identify:

- Requesting person.
- Requesting team or department.
- Related project or activity.
- Item or service required.
- Quantity.
- Specification.
- Reason for purchase.
- Required date.
- Estimated cost, where known.
- Supporting photographs or documents.

The approval record should identify:

- Approving person.
- Decision.
- Date.
- Approved quantity or amount, where applicable.
- Conditions or instructions.
- Any changes to the original request.

Approval should not erase the original request.

The system should preserve the original requirement and the final approved decision.

## 40. Mechanics' spare-parts requests

Mechanics should be able to prepare detailed spare-parts requirements.

The request should support:

- Exact part description.
- Part number or reference.
- Machine identification.
- Quantity.
- Supplier reference, if known.
- Photograph or technical document.
- Explanation of the repair requirement.

The General Managers should be able to review and approve the request without having to reconstruct the technical specification.

The system should preserve the mechanic's original technical information.

## 41. Small assets and power tools

Small assets and power tools should have a separate purchasing consideration from ordinary consumables.

The system should support management review of:

- Description.
- Intended use.
- Brand and model.
- Price.
- Supplier.
- Warranty information.
- Photograph.
- Purchasing decision.

Power-tool purchases should respect the company's established preference for Black & Decker equipment.

The system should not automatically treat these items as ordinary expendable supplies.

Once purchased, relevant assets should be registered in the appropriate equipment or asset records.

## 42. Bulk materials

Bulk construction materials may require a separate purchasing and delivery workflow.

Examples include:

- Timber.
- Cement.
- Bricks.
- Other materials requiring larger transport arrangements.

The General Manager may deal directly with the supplier and arrange transport.

An informal proforma or quotation may be received through existing communication channels.

The system should allow the relevant quotation or correspondence to be attached to the purchase record.

The workflow should not require a formal electronic purchase order where the actual arrangement is informal.

## 43. Bulk-material collection

Where a driver collects bulk materials, the interface should record the collection process.

The record should identify:

- Driver.
- Vehicle.
- Supplier.
- Purchase reference.
- Expected quantity.
- Actual quantity loaded.
- Collection date.
- Relevant photographs or documents.

The driver should check the quantity during loading.

This loading check should be recorded separately from the final technical verification at the destination.

## 44. Bulk-material delivery verification

When bulk materials arrive at the project, the authorised technical Team Leader should verify the delivery.

The verification should include:

- Material description.
- Expected quantity.
- Actual quantity received.
- Quality or condition.
- Visible damage.
- Shortages or excess quantities.
- Photographs.
- Date and receiving location.
- Person performing the verification.

The Team Clerk may assist with administrative recording but should not replace the technical Team Leader in assessing material quality or quantity.

## 45. Delivery discrepancies

Where a discrepancy is identified, the system should create a discrepancy record.

Examples include:

- Short delivery.
- Excess delivery.
- Damaged materials.
- Incorrect specifications.
- Incorrect products.
- Poor material quality.

The record should preserve:

- Original purchase requirement.
- Supplier's stated quantity.
- Quantity loaded.
- Quantity received.
- Verification results.
- Supporting photographs.
- Person reporting the discrepancy.
- Follow-up action.
- Final resolution.

The General Manager responsible for the purchase should handle supplier discussions and determine the appropriate resolution.

The system should not automatically assign blame to the driver, Team Leader or receiving team.

## 46. Delivery scheduling and tracking

The purchasing interface should support expected delivery dates and delivery status.

Suggested statuses include:

- Requested.
- Awaiting approval.
- Approved.
- Purchasing in progress.
- Collected.
- In transit.
- Partially received.
- Received.
- Discrepancy reported.
- Completed.
- Cancelled.

The system should distinguish an expected delivery date from an actual delivery date.

Late or incomplete deliveries should remain visible until resolved.

## 47. Supplier records

The system should maintain supplier information based on actual purchasing activity.

Supplier records may include:

- Supplier name.
- Contact information.
- Location.
- Goods or services supplied.
- Purchase history.
- Historical prices.
- Delivery history.
- Relevant documents.
- Notes and management observations.

Supplier records should develop naturally as purchases are completed.

The system should not require the company to establish a large supplier catalogue before ordinary purchasing can begin.

## 48. Purchase prices and history

The system should preserve the actual purchase price for each completed transaction.

The record should distinguish:

- Quoted price.
- Approved estimated amount.
- Actual purchase price.
- Transport or collection costs, where recorded.
- Additional charges.
- Final recorded amount.

Historical purchase records should allow management to compare prices over time.

The system should not assume that a previous price remains valid.

## 49. Receipts and financial records

Purchase receipts and supporting financial documents should be linked to the relevant purchase record.

The interface should support photographs or scans of receipts and invoices.

The company's existing financial application already provides important financial and administrative workflows, including receipt handling and expense records.

The operational system should avoid unnecessary duplicate entry.

The precise integration or exchange of information with the existing financial application will be defined after its actual structure and capabilities have been examined.

The operational system should preserve references to the relevant financial records where appropriate.

## 50. Separation of purchasing and stock receipt

Purchasing and warehouse receipt must remain separate transactions.

An approved purchase does not mean that goods have been received.

A purchase marked as collected does not automatically mean that the correct quantity has arrived at the destination.

The system should distinguish:

1. Request submitted.
2. Purchase approved.
3. Goods purchased or collected.
4. Goods physically delivered.
5. Quantity and condition verified.
6. Warehouse or project receipt acknowledged.
7. Financial documentation recorded.

The exact steps will depend on the type of purchase and delivery arrangement.

## 51. Acceptance criteria

The purchasing and delivery interfaces should be tested to confirm that:

- Brian can use the purchasing interface in Chinese and English.
- Routine purchasing does not require unnecessary management approval.
- Unusual purchases can be escalated.
- Exact technical specifications are preserved.
- Substitutions require clarification or approval.
- Mechanics can submit detailed spare-parts requests.
- Small assets and power tools are handled appropriately.
- Bulk-material purchasing and collection are supported.
- Driver loading checks and Team Leader receiving checks remain distinct.
- Delivery discrepancies can be recorded and followed through to resolution.
- Supplier and historical price information accumulates through actual transactions.
- Receipts and financial records can be linked without unnecessary duplicate entry.
- Purchasing approval never automatically confirms physical receipt.
- The original request, approval and delivery history remain available.

**End of Part 3 of 4.**
# Part 4 — Food, Rations, Reporting, Offline Operation, Security and Acceptance

## 52. Purpose

This section defines the remaining interface requirements for inventory, warehouse, purchasing and deliveries.

It covers food and camp rations, management reporting, offline operation, permissions, audit history and final acceptance criteria.

The objective is to ensure that the complete inventory and purchasing workflow remains practical for daily operations and provides management with reliable information.

## 53. Food and camp rations

Food purchasing and camp ration management should be supported by the operational system.

The interface must recognise that food purchasing is different from ordinary warehouse stock management.

The cooks prepare lists of required food items and quantities.

Brian handles the purchasing.

The cooks confirm that the delivered food is suitable and that the expected items have arrived.

The interface should support this simple workflow without forcing food purchasing through a complicated warehouse process.

## 54. Cook interface

The cook interface should be picture-led and require as little reading and writing as possible.

The interface should support:

- Selecting food items using pictures.
- Indicating required quantities.
- Preparing a shopping list.
- Reviewing previously requested items.
- Reporting unavailable items.
- Confirming received food.
- Reporting missing or unsuitable items.
- Taking photographs where useful.

Voice input should be available where practical.

The interface should not assume that all cooks can read or write.

The design should use familiar pictures, consistent symbols and simple actions.

## 55. Food delivery confirmation

When food is delivered, the cook should be able to confirm receipt.

The confirmation should identify:

- Delivery date.
- Food items.
- Expected quantities.
- Quantities received.
- Missing items.
- Unsuitable or damaged items.
- Photographs, where appropriate.
- Person confirming receipt.

The system should preserve discrepancies for follow-up.

A delivery should not be considered fully confirmed merely because Brian has recorded the purchase.

## 56. Food expenditure and camp allocation

Food expenditure should be recorded through the appropriate purchasing and financial records.

The operational system should support later allocation of food costs between camps.

The current working approach is to allocate shared food expenditure using average camp headcount over the relevant period.

The system should keep the underlying information distinguishable:

- Attendance.
- Camp population.
- Actual number of people catered for.
- Purchasing expenditure.
- Allocation period.
- Allocation method.

The allocation method should remain configurable and subject to review with the accountant.

Food should not be forced into ordinary warehouse inventory accounting simply because it is purchased and delivered.

## 57. Inventory reporting

The system should provide useful inventory reports for the storekeeper and management.

Reports should include:

- Current stock balances.
- Stock received during a period.
- Stock issued during a period.
- Stock returned.
- Stock adjustments.
- Low-stock warnings.
- Outstanding tool issues.
- Missing or damaged tools.
- Stock discrepancies.
- Items received directly at project sites.

Reports should support filtering by:

- Date range.
- Camp.
- Warehouse or storage location.
- Item.
- Category.
- Project.
- Department.
- Transaction type.

Reports should allow users to open the underlying transactions where permissions allow.

## 58. Purchasing reports

Purchasing reports should provide management with visibility over purchasing activity.

They should include:

- Requests submitted.
- Requests approved or rejected.
- Purchases completed.
- Outstanding purchases.
- Expected deliveries.
- Late deliveries.
- Delivery discrepancies.
- Supplier purchase history.
- Historical prices.
- Total recorded expenditure.

The reports should distinguish estimated amounts from actual recorded purchase prices.

A purchase request must not be treated as a completed expenditure.

## 59. Management dashboard

The General Managers should have access to a company-wide inventory and purchasing overview.

The dashboard should highlight:

- Critical stock shortages.
- Diesel replenishment warnings.
- Important consumables running low.
- Outstanding purchase approvals.
- Expected deliveries.
- Late or incomplete deliveries.
- Significant delivery discrepancies.
- Unresolved missing or damaged tools.
- Important purchasing exceptions.

The dashboard should distinguish urgent operational problems from routine administrative information.

Both General Managers should see the same underlying company information while retaining their independent display preferences.

## 60. Diesel stock warning

Diesel requires a specific warning workflow.

The operational rule is based on full 200-litre drums.

The low-stock warning threshold is two full drums.

The system should treat partially used drums as empty for this particular count.

The warning should remain active until new diesel has physically arrived, been recorded and acknowledged.

The normal replenishment arrangement is a batch of eight drums.

The warning should clear only when the verified full-drum balance exceeds the configured threshold.

The interface should clearly distinguish:

- Full drums.
- Empty or partially used drums.
- New drums expected.
- New drums received.
- Verified available balance.

The warning should not clear merely because a purchase has been approved or a delivery is expected.

## 61. Offline operation

Inventory and purchasing interfaces must support offline operation.

Warehouse and field personnel may work where internet connectivity is unavailable or unreliable.

The application should allow authorised users to continue recording permitted transactions while offline.

Offline records should be stored locally and synchronised when connectivity becomes available.

The interface should clearly distinguish:

- Saved locally.
- Waiting to synchronise.
- Synchronisation in progress.
- Successfully synchronised.
- Synchronisation failed.
- Conflict requiring review.

A user must not be told that a transaction has synchronised successfully when it remains only on the device.

## 62. Synchronisation and transaction integrity

The system should preserve transaction integrity during synchronisation.

Repeated synchronisation must not create duplicate stock issues, receipts or returns.

Transactions should have unique identifiers.

Where two devices modify related records while offline, the system should apply defined conflict-handling rules.

Stock balances must not be silently overwritten.

Where reconciliation is required, the system should identify the affected records and provide an authorised resolution workflow.

The original transactions must remain available for audit.

## 63. Photographs and attachments

The system should support photographs and documents linked to:

- Stock items.
- Purchase requests.
- Purchase records.
- Receipts.
- Deliveries.
- Tool issues and returns.
- Damage reports.
- Stock discrepancies.

Photographs should retain their original quality.

The system should support queued uploads and resumable transfers.

Large attachments should not prevent essential operational records from synchronising.

The interface should show whether an attachment is stored locally, uploaded or awaiting upload.

## 64. Access permissions

Inventory and purchasing permissions should reflect each user's operational responsibilities.

Examples include:

**Storekeeper**
- Record stock receipts.
- Issue and return stock.
- Manage tool movements.
- Perform authorised stock counts.
- Report discrepancies.

**Team Clerk**
- Submit or administer requests within assigned responsibilities.
- Acknowledge project deliveries.
- Record relevant operational information.
- View permitted project stock information.

**Team Leader**
- Identify technical material requirements.
- Verify technical deliveries.
- Report quality or quantity discrepancies.
- Review relevant project material information.

**Brian**
- Access purchasing information in Chinese and English.
- Record purchases and suppliers.
- Report unavailable items.
- Attach receipts and photographs.
- Record delivery and collection information.

**General Managers**
- Company-wide visibility.
- Purchasing approvals.
- Authority over exceptional purchases.
- Review of discrepancies.
- Configuration and management oversight.

Permissions should be configurable and must not rely solely on the user's job title.

## 65. Audit history

Important inventory and purchasing actions must be auditable.

The system should record:

- User performing the action.
- Date and time.
- Device, where available.
- Original transaction.
- Change made.
- Reason for correction, where required.
- Authorisation, where applicable.

Historical stock transactions must not be silently deleted or rewritten.

Corrections should create traceable records.

The audit history should make it possible to reconstruct what happened to an item, purchase or delivery.

## 66. Notifications and warnings

The system should provide appropriate notifications for:

- Low stock.
- Diesel replenishment.
- Purchase approval requests.
- Expected deliveries.
- Late deliveries.
- Delivery discrepancies.
- Outstanding tool returns.
- Missing or damaged tools.
- Failed synchronisation.

Notifications should be directed to the relevant people.

Routine notifications should not overwhelm users.

Important unresolved problems should remain visible until addressed.

## 67. Usability and visual consistency

All inventory, purchasing and warehouse interfaces should follow the common application design.

The established visual direction is:

- Dark green.
- Black.
- White.
- Muted reddish accent.

The exact colour values will be defined in the shared design system.

Forms, tables, buttons, status indicators, navigation and reports should remain visually consistent across desktop, Android and web interfaces.

The storekeeper interface should favour clear tables, large readable controls and simple transaction steps.

Brian's interface should provide clear Chinese and English presentation.

The cook interface should remain picture-led and accessible with minimal text.

The system should avoid unnecessary screens and repeated data entry.

## 68. Training and practical acceptance

The inventory and purchasing interfaces should be tested using realistic operational scenarios.

Testing should include:

- Receiving ordinary consumables.
- Issuing stock to a team.
- Recording returned materials.
- Issuing and returning reusable tools.
- Reporting missing or damaged tools.
- Performing a physical stock count.
- Recording a stock discrepancy.
- Receiving diesel drums.
- Triggering and clearing the diesel warning.
- Preparing a purchasing request.
- Recording a routine purchase.
- Requesting clarification for an unavailable technical item.
- Recording a bulk-material collection.
- Verifying a bulk-material delivery.
- Reporting a delivery discrepancy.
- Preparing a food request.
- Confirming food delivery.
- Working offline and synchronising later.

Testing should involve the actual intended users wherever possible.

The purpose is to identify confusing steps, unnecessary administration and practical problems before wider deployment.

## 69. Final acceptance criteria

The inventory, warehouse, purchasing and delivery module should be accepted only when the following requirements are demonstrated:

- Stock balances reflect recorded physical transactions.
- Stock requests do not automatically deduct inventory.
- Issues, returns and receipts remain distinguishable.
- Reusable tools are tracked separately from consumables.
- Missing or damaged tools can be investigated without automatic financial penalties.
- Direct-to-project deliveries are supported.
- Purchasing approval is separate from physical receipt.
- Brian can use the purchasing interface in Chinese and English.
- Technical purchasing specifications are preserved accurately.
- Bulk-material loading and receiving checks are separately recorded.
- Supplier and historical price information is retained.
- Food purchasing supports the cooks' practical workflow.
- Diesel warnings follow the defined full-drum counting rule.
- Reports provide useful operational and management information.
- Offline transactions synchronise safely without duplication.
- Photographs and documents remain linked to their relevant records.
- Access permissions reflect operational responsibilities.
- Important actions and corrections are auditable.
- The module follows the shared visual design and usability standards.
- The complete workflow can be demonstrated using realistic field scenarios.

## 70. Document status

This document defines the initial working interface requirements for inventory, warehouse management, purchasing and deliveries.

It is not a final screen-by-screen specification.

Detailed wireframes, field definitions, validation rules and interaction behaviour will be developed during the subsequent design and implementation stages.

Requirements may be refined following practical testing and review by the intended users.

**End of Part 4 of 4.**
