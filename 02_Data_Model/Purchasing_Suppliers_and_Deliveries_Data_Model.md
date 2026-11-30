# DM-006 — Purchasing, Suppliers and Deliveries Data Model

**Project:** Camp Operations Manager  
**Document ID:** DM-006  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Document type:** Logical data model  
**Related documents:** DM-001, DM-002, DM-003, DM-004, DM-005, DM-019, DM-020, ARC-001, SEC-001 and SYNC-001

---

## 1. Purpose

This document defines the logical data model for purchasing, suppliers, purchase requests, purchasing approvals, purchases and deliveries within Camp Operations Manager.

The purpose is to provide reliable records of what the company needs, what has been authorised, what has been purchased, what has physically arrived and what remains outstanding.

The system must support the company's existing practical purchasing arrangements without introducing unnecessary administrative work.

Purchasing must integrate with inventory, projects, machinery, employees, suppliers and the future financial management system.

This document defines the logical structure and responsibilities. It does not yet define the final database schema or complete accounting procedures.

---

## 2. Core Design Principles

### 2.1 Practical purchasing

The system must reflect how purchasing actually takes place across the company's camps and operations.

Not every purchase requires a formal tender, purchase order or lengthy approval process.

Routine consumables, specialist machinery parts, bulk construction materials and company assets require different workflows.

### 2.2 Approval and purchasing are separate

The person requesting an item does not automatically have authority to approve its purchase.

The person approving a purchase does not necessarily buy or collect it.

The person collecting goods does not automatically have authority to approve the expenditure.

These responsibilities must remain distinguishable in the records.

### 2.3 Purchasing and inventory are separate

A purchase record represents a commercial transaction.

An inventory receipt represents physical goods actually received and accepted into stock.

They are related but not interchangeable.

A purchase must not automatically increase physical inventory.

### 2.4 Preserve the original request

The original requested item, description, specification and quantity must remain available even if the final purchase differs.

Changes, substitutions, quantity differences and additional purchases must be recorded.

### 2.5 Support different purchasing methods

The system must support:

- Routine purchases from local shops.
- Specialist machinery spare parts.
- Bulk construction materials.
- Purchases collected by company drivers.
- Deliveries directly to project sites.
- Purchases arranged by management.
- Purchases made by authorised delegated staff.

### 2.6 Avoid unnecessary supplier restrictions

The company must be able to purchase routine goods from different suppliers.

A compulsory preferred-supplier catalogue is not required.

Supplier names, prices, purchase history and performance information should accumulate naturally through actual transactions.

### 2.7 Future financial integration

Purchasing records must be structured so they can later connect to accounts payable, expense records, budgets, cost centres and other financial functions.

Full accounting is outside the initial scope of this document.

---

## 3. Supplier Register

### 3.1 Central supplier identity

The system must maintain a central supplier register.

Each supplier must have one permanent internal identity.

A supplier may be a:

- Retail shop.
- Machinery dealer.
- Spare-parts supplier.
- Construction-material supplier.
- Timber supplier.
- Fuel supplier.
- Transport provider.
- Repair contractor.
- Specialist service provider.
- Other commercial supplier.

The same supplier must not be recreated separately for every camp or purchasing department.

### 3.2 Supplier information

The supplier record should support:

- Internal supplier ID.
- Trading name.
- Legal business name, where known.
- Supplier category.
- Contact person.
- Telephone number.
- Email address, where available.
- Physical location.
- Postal or business address, where available.
- Preferred communication method.
- Payment details, with restricted access.
- Tax or registration details, where applicable.
- Notes.
- Supporting documents.
- Active or inactive status.

Not every supplier will have all this information.

The system must permit a simple supplier record when only the trading name and basic contact information are known.

### 3.3 Supplier history

The system should accumulate information from actual transactions, including:

- Items purchased.
- Descriptions and specifications.
- Quantities.
- Purchase dates.
- Actual prices.
- Delivery arrangements.
- Delivery performance.
- Recorded discrepancies.
- Returns or rejected goods.
- Supporting receipts and invoices.
- Relevant management notes.

Historical prices must retain their original dates and currencies.

A previous price must never silently replace the actual price of a later purchase.

### 3.4 No compulsory preferred-supplier catalogue

Management may identify suppliers it prefers for particular goods or services.

However, ordinary purchasing must not be blocked because a supplier is not on a preferred list.

Supplier recommendations and historical performance should assist decisions rather than dictate them.

---

## 4. Purchasing Roles and Responsibilities

### 4.1 General Managers

The General Managers retain company purchasing authority.

They may:

- Approve purchases.
- Approve unusual or substantial expenditure.
- Approve company assets and equipment.
- Arrange bulk construction-material purchases.
- Approve specialist machinery parts.
- Set delegated purchasing limits.
- Change purchasing authority.
- Review purchasing history and expenditure.
- Resolve supplier disputes and delivery discrepancies.

Both General Managers must have access to company-wide purchasing records.

### 4.2 Brian — delegated routine purchasing

Brian has delegated discretion for routine purchases, particularly:

- Ordinary consumables.
- Food and kitchen supplies.
- Routine items required by camp operations.

He may purchase ordinary consumables from available suppliers without a compulsory preferred-supplier selection process.

His authority must remain within the limits and conditions established by management.

Unusual purchases, new assets, significant expenditure and items outside his delegated authority must be referred to a General Manager.

Brian must not independently substitute a requested item when the substitution could materially change its specification or suitability.

### 4.3 Team Leaders

Team Leaders provide technical and operational requirements.

They may identify:

- Required materials.
- Technical specifications.
- Quantities.
- Suitable alternatives, where appropriate.
- Urgency.
- Project or machinery requirements.

They do not automatically have purchasing authority.

### 4.4 Team Clerks

Team Clerks coordinate requests for their assigned teams or projects.

They may:

- Gather requirements.
- Submit purchase requests.
- Provide supporting information.
- Track request progress.
- Confirm that requested goods have reached their team.
- Report shortages or discrepancies.

They do not purchase goods merely because they submitted the request.

### 4.5 Mechanics

Mechanics prepare specialist spare-parts requirements.

A parts request should identify the machine, the repair, the exact required part and any available manufacturer reference or part number.

Management primarily reviews and approves the requirement.

Brian may then purchase the approved parts when delegated to do so.

### 4.6 Drivers and collection personnel

An authorised driver may collect goods or purchase materials using money provided for an approved purpose.

Collection responsibility does not automatically grant authority to change the approved purchase.

The system must record who collected the goods and what was actually obtained.

### 4.7 Storekeeper

The storekeeper is responsible for recording physical goods received into inventory where applicable.

The storekeeper does not automatically become the purchaser or financial approver.

The purchasing record and physical receiving record must remain linked but separate.

### 4.8 Accountant

The accountant may need access to purchasing documents and transaction information for financial recording and reconciliation.

Financial access must be controlled separately from physical inventory permissions.

---

## 5. Purchase Requests

### 5.1 Purpose

A purchase request records an identified operational need before the goods or services are purchased.

It provides a traceable link between the original requirement, management approval, purchasing activity and eventual delivery.

A purchase request does not itself authorise expenditure unless the requester already has delegated purchasing authority.

### 5.2 Request information

A purchase request should support:

- Unique request ID.
- Request date and time.
- Requesting employee.
- Requesting team or department.
- Related project, camp or operational area.
- Request category.
- Required item or service.
- Description and technical specification.
- Manufacturer or part number, where applicable.
- Requested quantity and unit.
- Estimated cost, where known.
- Required date.
- Operational urgency.
- Reason for the request.
- Supporting photographs or documents.
- Related project identity in DM-003, where applicable.
- Related operational plan, task or resource requirement in DM-020, where applicable.
- Related machinery or repair record in DM-004, where applicable.
- Related stock request or shortage record in DM-005, where applicable.
- Current status.

The system must not require an estimated price when the requester cannot reasonably know it.

### 5.3 Request categories

Initial categories should include:

- General consumables.
- Machinery spare parts.
- Workshop tools and supplies.
- Construction materials.
- Kitchen and food supplies.
- Safety equipment.
- Camp and facility supplies.
- Company assets.
- Transport and services.
- Other operational requirements.

Categories must remain configurable.

### 5.4 Request workflow

A normal request follows this sequence:

1. A team identifies a requirement.
2. The Team Clerk records or submits the request.
3. The Team Leader provides technical information where necessary.
4. The request is reviewed by the appropriate authorised person.
5. Approval, rejection or clarification is recorded.
6. An authorised person purchases or arranges the goods.
7. Delivery or collection is recorded.
8. The request is completed when its outcome is confirmed.

Routine purchases within Brian's delegated authority may follow a simplified process.

### 5.5 Request statuses

The system should support:

- Draft.
- Submitted.
- Awaiting review.
- Awaiting approval.
- Approved.
- Partially approved.
- Rejected.
- Clarification required.
- Purchasing in progress.
- Partially received.
- Received.
- Completed.
- Cancelled.

A cancelled or rejected request must remain in the historical record.

### 5.6 Multiple items in one request

One request may contain multiple different items.

Each line must have its own description, specification, quantity, approval status and delivery status.

This allows one request to be fulfilled through several purchases or deliveries.

The system must not assume that every requested item comes from the same supplier.

### 5.7 Request changes

The original request must remain preserved.

Changes to quantities, specifications, urgency or destination must be recorded with the responsible person and reason.

A change requiring additional expenditure or a different technical specification may require renewed approval.

---

## 6. Purchasing Approval and Delegated Authority

### 6.1 Approval records

An approval record must identify:

- Purchase request or purchase.
- Approving person.
- Approval date and time.
- Approved scope.
- Approved quantity or expenditure limit, where applicable.
- Conditions or restrictions.
- Supporting comments.
- Any subsequent amendment or withdrawal.

Approval must be attributable to an authorised user.

### 6.2 Delegated purchasing authority

The system must support management-defined purchasing permissions.

Delegation may be restricted by:

- Employee.
- Purchase category.
- Maximum value.
- Camp or operational responsibility.
- Validity period.
- Specific conditions.

Brian's routine purchasing discretion must be represented as delegated authority rather than unrestricted company-wide purchasing permission.

Management must be able to change or withdraw delegation without altering historical transactions.

### 6.3 Approval changes

If an approved purchase changes materially, the system must determine whether renewed approval is required.

Examples include:

- A higher price.
- A larger quantity.
- A different item.
- A different supplier where the change affects the specification or cost.
- Additional items not included in the original approval.

The system must preserve both the original approval and subsequent decisions.

### 6.4 Emergency purchases

Genuine urgent operational or safety requirements may need to be handled before the normal approval process can be completed.

The system should allow an authorised person to record an emergency purchase, including:

- Reason for urgency.
- Person authorising or undertaking the purchase.
- Goods or services obtained.
- Actual cost, where known.
- Related project, machinery or incident.
- Supporting receipt or evidence.
- Subsequent management review.

Emergency handling must not become a general method of avoiding normal purchasing controls.

### 6.5 No artificial purchase splitting

The system should identify related purchases where practical.

Users must not split one intended purchase into several smaller requests to bypass delegated authority or approval limits.

---

## 7. Purchase Records

### 7.1 Purchase identity

Every actual purchase must have a permanent purchase ID.

A purchase may relate to:

- One purchase request.
- Several approved requests.
- A direct management purchase.
- An authorised routine purchase.
- An emergency purchase.

A purchase record must be created even when the supplier provides only a handwritten receipt or informal sales document.

### 7.2 Purchase information

The purchase record should contain:

- Purchase ID.
- Supplier.
- Purchase date.
- Purchasing employee.
- Collection or delivery method.
- Related request or requests.
- Purchase line items.
- Actual quantities.
- Unit prices.
- Line totals.
- Currency.
- Discounts, where applicable.
- Additional charges, where applicable.
- Total actual cost.
- Payment method or financial reference, where available.
- Related camp, project, machine or cost centre.
- Receipt, invoice or supporting photograph.
- Notes and discrepancies.

### 7.3 Purchase line items

Each line must preserve:

- Item description.
- Requested specification.
- Actual purchased specification.
- Quantity.
- Unit of measurement.
- Unit price.
- Line total.
- Related inventory item, if applicable.
- Substitution or difference explanation.

The original requested description must not be overwritten by the purchased description.

### 7.4 Actual prices

Supplier prices must be recorded from actual transactions.

The system should support historical comparison without treating historical prices as guaranteed current prices.

Prices must retain their currency and purchase date.

### 7.5 Purchases without a formal purchase order

The company must be able to record purchases made directly from shops or suppliers without first generating a formal purchase order.

The absence of a formal purchase order must not prevent the company from maintaining a reliable purchase and receipt history.

---

## 8. Specialist Machinery Parts Purchasing

### 8.1 Mechanics' parts requirements

Mechanics must be able to prepare a parts request based on an identified machine and repair requirement.

The request should include:

- Machine identity.
- Related breakdown or repair record.
- Part description.
- Manufacturer and part number, where available.
- Required quantity.
- Technical specification.
- Urgency.
- Photograph of the existing part or reference material, where useful.
- Additional technical notes.

### 8.2 Identification and accuracy

Part numbers and technical specifications are the primary identification references.

Photographs are supporting visual information and must not replace a known part number or specification.

The system should retain the original photographs and supporting documents.

### 8.3 Approval and purchasing

The normal workflow is:

1. Mechanics identify the required parts.
2. Mechanics submit the exact requirements.
3. Management reviews and approves the purchase.
4. The approved parts list is made available to the authorised purchaser.
5. The purchaser obtains the specified parts.
6. Actual purchased items and prices are recorded.
7. Delivery and physical receipt are confirmed.
8. The parts are linked to the relevant repair record.

Management should not have to recreate the mechanics' parts list when approving it.

### 8.4 Incorrect or unavailable parts

If the specified part is unavailable, the purchaser must not silently select a substitute.

The proposed alternative must be referred for technical clarification or approval.

The system must retain the original requirement and record the final decision.

### 8.5 Repair linkage

Purchased parts should be traceable to the machine and repair for which they were obtained.

This supports future analysis of machine repair history, parts consumption and maintenance costs.

---

## 9. Bulk Construction Materials

### 9.1 General arrangement

Bulk materials such as timber, cement and bricks may require a different purchasing workflow from ordinary consumables.

The General Manager commonly arranges the supplier and purchase.

A supplier may provide an informal proforma or price information through Messenger rather than a formal quotation.

The system must accept photographs, messages, scanned documents and manually entered transaction details as supporting evidence.

### 9.2 Timber purchasing and collection

The established timber workflow must be supported:

1. The General Manager contacts the supplier and arranges the purchase.
2. Supplier pricing or informal proforma information is retained where available.
3. The General Manager provides the necessary money to the authorised three-ton truck driver.
4. The driver travels to the supplier and purchases or collects the timber.
5. The driver checks the quantity during loading.
6. Timber is transported to the destination.
7. A qualified technical Team Leader checks quantity and quality during unloading.
8. Any discrepancy is recorded and reported to management.
9. Management follows up with the supplier where necessary.

### 9.3 Responsibility separation

The driver is responsible for the loading-stage quantity check.

The qualified technical Team Leader is responsible for checking quantity and quality at unloading.

The Team Clerk is not automatically responsible for technical timber inspection.

The driver and Team Leader must be recorded as separate participants in the delivery process.

### 9.4 Delivery discrepancies

The system must record:

- Supplier's expected quantity.
- Quantity checked during loading.
- Quantity received at destination.
- Quality or condition observations.
- Damaged or missing material.
- Photographs.
- Person reporting the discrepancy.
- Management follow-up.
- Supplier response.
- Final resolution.

A discrepancy must not automatically be attributed to the driver, supplier or receiving Team Leader.

The facts must be recorded before responsibility is determined.

### 9.5 Direct-to-project delivery

Bulk materials may be delivered directly to a project rather than passing through the central warehouse.

The delivery record must identify the actual destination and receiving person.

Where appropriate, the received material must still be recorded in inventory against the project location.

This ensures that material physically delivered to a project is not omitted from company stock records.

---

## 10. Routine Consumables and Food Purchases

### 10.1 Ordinary consumables

Routine consumables may be purchased from any suitable available supplier.

The system must not impose a compulsory supplier catalogue or require a formal quotation for every ordinary purchase.

The actual supplier, items, quantities and prices should be recorded.

### 10.2 Brian's purchasing workflow

Brian may purchase routine consumables within his delegated authority.

The system should make the approved or requested item information clear and easy to understand.

Because Brian communicates in Chinese, his purchasing interface must support Chinese and English.

Item descriptions, specifications and photographs should be available where useful.

### 10.3 Exact-item purchasing

When an exact item is requested, the purchaser must obtain that item or seek clarification.

A photograph is useful for visual identification but must not be treated as sufficient technical specification when a model number, size or other detail is available.

Substitutions must be referred to the appropriate person.

### 10.4 Kitchen and food supplies

Food purchasing has a separate practical workflow:

1. Cooks identify required food and kitchen supplies.
2. Their requirements are communicated to Brian.
3. Brian purchases the requested items.
4. The cooks confirm that the delivery has arrived.
5. Any missing, damaged or incorrect items are reported.

The system should make this workflow simple and accessible.

The cooks should not be forced to use a complex purchasing interface.

Food purchasing must be connected to the appropriate stock records where useful, but kitchen operations and consumption management remain a distinct functional area.

### 10.5 Unusual kitchen purchases

Ordinary food and routine kitchen supplies may be handled under Brian's delegated discretion.

Unusual purchases, such as a new cooking pan or other kitchen asset, must be referred to a General Manager when outside his delegated authority.

### 10.6 Small assets and power tools

Small company assets and power tools require additional management control.

The system must distinguish consumable purchases from durable company property.

Management retains control over these purchases.

Power-tool purchasing must respect the company's established brand preference for Black & Decker.

The system should retain model, serial number and ownership details where available so that purchased assets can later be registered in the appropriate equipment or asset records.

---

## 11. Delivery Management

### 11.1 Delivery record

A delivery record represents the physical movement and receipt of purchased goods.

It must remain separate from the purchase record.

One purchase may have multiple deliveries, and one delivery may contain goods from multiple purchase lines where appropriate.

### 11.2 Delivery information

Each delivery should support:

- Delivery ID.
- Related purchase.
- Supplier.
- Delivery date and time.
- Dispatch or collection location.
- Destination.
- Delivery method.
- Driver or transporter.
- Receiving employee.
- Related camp, project or warehouse.
- Expected goods and quantities.
- Actual goods and quantities received.
- Condition.
- Supporting photographs and documents.
- Discrepancies.
- Receiving confirmation.
- Outstanding items.

### 11.3 Delivery stages

The system should distinguish:

1. Purchase approved.
2. Goods purchased.
3. Goods awaiting collection or dispatch.
4. Goods in transit.
5. Goods delivered.
6. Goods physically checked.
7. Goods accepted, partially accepted or rejected.
8. Delivery completed or outstanding.

A purchase confirmation or supplier promise must not be treated as proof of delivery.

### 11.4 Partial deliveries

A supplier may deliver only part of an order.

The system must record the actual quantity received and retain the outstanding quantity.

A partially delivered purchase must remain open until completed, cancelled or otherwise resolved.

### 11.5 Receiving and acceptance

The person receiving goods must confirm what physically arrived.

Where technical inspection is necessary, the appropriate qualified person must confirm suitability and quality.

Physical receipt and technical acceptance must be distinguishable.

### 11.6 Damaged or incorrect goods

Damaged, missing, incorrect or unsuitable goods must be recorded.

The system should support:

- Photographs.
- Quantity affected.
- Description of the problem.
- Person reporting it.
- Supplier notification.
- Replacement or return arrangements.
- Credit or refund information.
- Final resolution.

The original delivery record must remain available.

### 11.7 Direct delivery to projects

Deliveries made directly to project sites must be supported without requiring unnecessary intermediate warehouse transactions.

The delivery must still be linked to the relevant purchase, destination, project in DM-003 where applicable, and receiving person. Where the delivery fulfils a specific operational requirement, it should also reference the relevant plan, task or requirement in DM-020.

Where materials become project stock, DM-005 applies. A direct delivery must not be recorded as a warehouse receipt unless the goods actually enter a controlled stock location.

---

## 12. Receipts, Invoices and Supporting Documents

### 12.1 Document storage

Purchases may be supported by:

- Formal invoices.
- Receipts.
- Supplier quotations.
- Informal proformas.
- Messenger conversations.
- Photographs.
- Delivery notes.
- Payment evidence.
- Other relevant documents.

The system must permit simple photographs and scanned documents.

A formal invoice must not be compulsory for every small local purchase.

### 12.2 Receipt capture

The purchasing workflow should allow the user to photograph or upload a receipt.

Where OCR is available, the system may extract:

- Supplier.
- Date.
- Item descriptions.
- Quantities.
- Prices.
- Total amount.
- Tax information, where applicable.

Extracted information must remain subject to human verification.

The existing financial web application already provides receipt scanning and OCR functionality. Integration should be investigated to avoid unnecessary duplicate entry.

The system must not assume that this existing application will be replaced.

### 12.3 Original document preservation

The original receipt or document must be retained.

Corrected or verified extracted information must not replace the original image.

Each attachment should be linked to the appropriate purchase, delivery or financial record.

### 12.4 Missing receipts

If a receipt is unavailable, the purchase may still be recorded.

The system should identify the missing document and allow an explanation or supporting evidence to be added.

Missing paperwork must not result in an unrecorded purchase.

### 12.5 Restricted financial information

Bank details, payment information and other sensitive financial documents must be subject to appropriate permissions.

Operational users should not automatically receive access to confidential financial records merely because they can view delivery information.

---

## 13. Financial and Accounting Integration

### 13.1 Initial operational scope

The initial purchasing module must record the operational facts of purchasing:

- What was required.
- Who requested it.
- Who approved it.
- Who purchased it.
- What was actually purchased.
- What it cost.
- What was delivered.
- What was received.
- What remains outstanding.

It is not a complete accounting system.

### 13.2 Existing financial web application

The company currently uses an existing web application for financial and administrative work.

Camp Operations Manager must not assume that this application is being replaced.

Possible integration or controlled information exchange should be investigated during the integration design.

The objective is to avoid entering the same purchase, receipt or expense information twice.

The exact integration method remains undecided.

### 13.3 Future accounting integration

Purchasing records should eventually connect to:

- Expense records.
- Accounts payable.
- Supplier balances.
- Payment records.
- Project costs.
- Machinery repair costs.
- Inventory valuation.
- Cost centres.
- Budgets.
- Financial reporting.

The accountant must retain responsibility for the company's formal accounting processes.

### 13.4 Cost allocation

A purchase may relate to:

- A specific project.
- A machine or repair.
- A camp.
- A department.
- A shared company function.
- General company operations.

The system should allow the relevant allocation to be recorded.

The physical location where goods are delivered must not automatically determine their financial cost centre.

Physical location and financial allocation are separate concepts.

### 13.5 Estimated and actual costs

Where a purchase was estimated before approval, both the estimate and actual purchase cost must be retained.

Differences should be visible.

The system must not silently rewrite the approved estimate to match the actual expenditure.

---

## 14. Data Relationships

Purchasing must integrate with the central company data model.

| Entity | Relationship |
|---|---|
| Company | Owns purchasing records |
| Employee | Requests, approves, purchases or receives goods |
| Supplier | Provides goods and services |
| Camp | Identifies operational destination |
| Department | Identifies organisational responsibility |
| Project | Receives project-related goods and services |
| Machinery | Links specialist parts and repairs |
| Repair record | Identifies parts required and purchased |
| Inventory item | Links purchased goods to stock |
| Warehouse | Receives and stores inventory |
| Delivery | Records physical movement and receipt |
| Cost centre | Supports financial allocation |
| Contractor | May provide goods, transport or services |
| Attachments | Stores invoices, receipts and supporting evidence |
| Audit history | Preserves approvals and transaction changes |

The system must use central identities and avoid creating duplicate supplier, employee, project, machinery or inventory records.

---

## 15. Data Integrity, Security and Audit Requirements

### 15.1 Purchasing authority

Only authorised employees may approve purchases or exercise delegated purchasing authority.

Permissions must be configurable and auditable.

### 15.2 Transaction history

Purchases, approvals, amendments, cancellations and delivery confirmations must retain their history.

Important changes must identify the responsible user, date and reason.

### 15.3 Purchase and delivery reconciliation

The system should identify differences between:

- Requested quantities.
- Approved quantities.
- Purchased quantities.
- Dispatched quantities.
- Received quantities.
- Accepted quantities.

Differences must remain visible until resolved or formally acknowledged.

### 15.4 Offline operation

Authorised users must be able to record relevant purchasing and delivery information while offline.

Changes must synchronise safely under SYNC-001.

The system must prevent duplicate purchase and delivery records following reconnection.

### 15.5 Document security

Receipts, invoices and supplier documents must follow the access controls established in SEC-001.

Sensitive payment information must receive additional protection.

### 15.6 No silent deletion

Completed, rejected or cancelled purchasing records must remain available according to the company's retention policy.

Corrections must preserve the original history.

---

## 16. Development Sequence

The detailed purchasing database and workflows should be developed in this order:

1. Supplier register.
2. Purchase request structure.
3. Purchase request line items.
4. Purchasing authority and delegation.
5. Approval records.
6. Purchase records and purchase lines.
7. Specialist machinery parts requests.
8. Routine consumables purchasing.
9. Bulk construction-material purchasing.
10. Collection and transport records.
11. Delivery and receiving records.
12. Partial delivery and discrepancy handling.
13. Receipt and invoice attachments.
14. Inventory integration.
15. Project and machinery cost links.
16. Financial application integration assessment.
17. Future accounting integration.
18. Audit history and offline synchronisation.

---

## 17. Outstanding Decisions

The following matters require further detailed design:

1. Exact delegated purchasing limits and categories.
2. Whether certain purchase categories require additional approval regardless of value.
3. Formal purchase-order requirements, if any.
4. Supplier identification and duplicate detection.
5. Detailed purchase and delivery status definitions.
6. Return, replacement and supplier-credit workflows.
7. Detailed integration with the existing financial web application.
8. Financial document permissions and retention.
9. Future payment and supplier reconciliation workflows.
10. Reporting requirements for management and the accountant.

These decisions should be made in the appropriate detailed design documents.

---

## 18. Initial Acceptance Criteria

The purchasing and supplier data model will be considered suitable for detailed database design when:

- Suppliers have central permanent identities.
- Supplier history and actual prices are retained.
- Routine purchases do not require unnecessary procurement bureaucracy.
- Purchasing authority is distinguishable from requesting and receiving.
- Brian's delegated authority can be configured and controlled.
- Team Clerks can submit requests without receiving purchasing authority.
- Mechanics can submit exact machinery parts requirements.
- Part numbers and specifications are preserved.
- Unauthorised substitutions are prevented.
- Bulk timber collection and delivery checks are supported.
- Drivers and technical receiving personnel have separate recorded responsibilities.
- Direct-to-project deliveries are supported.
- Partial deliveries and discrepancies are traceable.
- Receipts and supporting documents can be attached.
- OCR information can be checked against original documents.
- Purchases and inventory receipts remain separate but linked.
- Financial allocation is distinguishable from physical delivery location.
- Future accounting integration is supported.
- All important approvals and changes are auditable.
- Offline purchasing and delivery records can synchronise safely.

---

## 19. Review and Approval

**Document status:** Initial working draft.

This document defines the logical purchasing, supplier, approval, purchase and delivery data model for Camp Operations Manager.

It is not a final database schema or implementation specification.

Detailed entities, fields, permissions, validation rules and workflows will be developed during subsequent design.

The model must remain consistent with DM-001 through DM-005 and the wider system architecture.

Formal approval will follow detailed design and review.

**End of document DM-006.**
