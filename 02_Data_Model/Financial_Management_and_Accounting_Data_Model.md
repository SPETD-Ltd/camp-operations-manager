# DM-011 — Financial Management and Accounting Data Model

**Document ID:** DM-011  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Module:** Financial Management and Accounting  
**System:** Camp Operations Manager

---

## 1. Purpose and Scope

This document defines the data model and future architecture for the company's financial management and accounting capabilities.

The financial module must eventually provide a coherent company-wide financial picture, connecting operational activities with their financial consequences.

It must support:

- Operational cost tracking.
- Project cost estimates and actual costs.
- Machinery operating costs.
- Purchasing and supplier expenditure.
- Payroll calculations and payment preparation.
- Employee advances and deductions integration.
- Cash transactions and payment records.
- Supplier invoices and outstanding liabilities.
- Financial reporting.
- Budgeting and financial planning.
- Full accounting and financial statements in a later development phase.

The system must recognise the company's existing financial processes and applications rather than assuming that everything should immediately be replaced.

### 1.1 Initial implementation boundary

The initial development priority is operational management.

The system should establish the financial data structures needed for future integration, but it must not delay essential operational modules by attempting to implement complete accounting prematurely.

Initial financial functionality should concentrate on:

- Recording useful operational costs.
- Linking expenditure to projects, machinery, camps and other cost centres.
- Supporting payroll calculations and payment preparation.
- Capturing purchasing and delivery information from the operational modules.
- Providing reliable management cost reports.
- Supporting integration with the existing financial application.

Full accounting will be introduced after the operational system is established and the financial requirements have been properly validated.

### 1.2 Existing financial application

The company already uses a financial web application.

It supports existing financial and administrative processes, including expense receipt handling and employee advance records.

The current application is useful, although its workflow can be cumbersome.

Kyle wants to retain its use.

The new system must therefore investigate practical integration rather than assuming that the existing application will be discarded.

Possible future integration methods include:

- Direct API integration.
- Structured data import and export.
- Shared transaction references.
- Controlled document exchange.
- Other supported interfaces identified during technical investigation.

The actual integration method remains undecided.

The system should avoid requiring employees or accountants to enter the same financial transaction independently into two applications.

### 1.3 Financial authority

Both General Managers retain company-wide financial visibility and management authority.

The accountant is responsible for maintaining financial records and providing financial information to management.

Operational personnel may submit requests, receipts, delivery confirmations and supporting evidence, but they do not automatically acquire financial approval authority.

The system must distinguish operational responsibility, purchasing authority, financial recording and management approval.

---

## 2. Core Financial Design Principles

### 2.1 One company, multiple camps

Camp 1 and Camp 2 belong to the same company.

They are operational locations, not separate legal or financial entities.

The financial architecture must support:

- Company-wide financial records.
- Camp-level cost reporting.
- Project-level cost reporting.
- Departmental costs.
- Shared company expenses.
- Consolidated financial reporting.

A cost incurred at Camp 1 may benefit Camp 2 or the company as a whole.

The system must not automatically assign every expense to the physical location where it was purchased or received.

### 2.2 Separate physical location and financial allocation

The system must distinguish between:

- Where an item was purchased.
- Where it was delivered.
- Where it is physically stored.
- Which project or activity uses it.
- Which financial cost centre bears the expense.

These may be different.

For example, materials purchased in one location may be delivered directly to a project at another camp.

The financial allocation must reflect the intended cost responsibility rather than simply copying the delivery location.

### 2.3 Estimates and actual costs

Estimated expenditure must always remain distinguishable from verified actual expenditure.

The system must not present estimates as confirmed financial results.

Where actual costs are unavailable, reports must clearly indicate that information is incomplete or provisional.

### 2.4 Traceability

Financial records must link to their supporting operational records wherever possible.

Examples include:

- Purchase transactions.
- Supplier invoices.
- Delivery confirmations.
- Inventory receipts.
- Machinery operating records.
- Employee payroll.
- Project activities.
- Contractor engagements.
- Expense receipts.

The objective is to allow management and the accountant to trace a financial figure back to its origin.

### 2.5 Configurable financial rules

Financial rules, rates, thresholds and accounting settings must be configurable and effective-dated where appropriate.

They must not be scattered throughout application code as fixed assumptions.

Changes must be auditable and must not silently rewrite historical financial records.

### 2.6 Future extensibility

The financial model must support a later full accounting implementation without requiring a complete redesign of the operational database.

The architecture should establish appropriate relationships and identifiers now, while introducing formal accounting structures when justified.

---

## 3. Financial Organisation and Cost Centres

### 3.1 Company financial identity

The financial system must maintain one company-wide financial identity.

Camp 1 and Camp 2 must not have independent company ledgers or separate balance sheets simply because they operate at different physical locations.

The company may have multiple departments, projects, operating locations and cost centres.

These must remain distinguishable without fragmenting the company's financial records.

### 3.2 Cost centre structure

The system should support configurable cost centres.

Possible cost centre categories include:

- Administration.
- Camp 1 operations.
- Camp 2 operations.
- Workshop.
- Transport.
- Warehouse.
- Construction.
- Security.
- Medical.
- Kitchen and camp services.
- Individual projects.
- Other management-defined activities.

These are examples, not a permanently fixed organisational structure.

Management must be able to introduce, rename, deactivate or reorganise cost centres without rewriting historical transactions.

### 3.3 Camp allocation

Financial transactions should support:

- Camp 1.
- Camp 2.
- Both camps.
- Company-wide.
- Not applicable.
- Other authorised operating locations.

Shared company services must be identifiable.

For example, mechanics based at Camp 1 may perform maintenance on machinery operating at Camp 2.

The physical workshop location and financial allocation of the work must remain separate.

### 3.4 Project allocation

Project expenditure must be linkable to the relevant project defined in DM-003.

A project may have:

- Direct expenditure.
- Shared expenditure.
- Labour costs.
- Machinery operating costs.
- Materials.
- Transport.
- Contractors.
- Other attributable expenses.

The system should support both project-specific and shared company expenditure.

### 3.5 Cost allocation rules

Some expenses cannot be assigned directly to one project.

The system should support management- or accountant-approved allocation methods.

Possible methods include:

- Direct assignment.
- Percentage allocation.
- Equal allocation.
- Usage-based allocation.
- Headcount-based allocation.
- Other documented allocation rules.

Allocation methods must be configurable and auditable.

The system must preserve the original transaction and the allocation calculation.

### 3.6 Shared food expenditure

Food expenditure serving both camps should support a shared cost allocation.

The current working approach is to use average camp headcount for the relevant period.

The precise calculation period, data source and treatment of changing headcounts must be validated with the accountant.

Attendance, camp population and actual people catered for must remain distinguishable.

The system must not treat attendance figures as automatically equivalent to meal consumption.

### 3.7 Financial reporting dimensions

A financial transaction should be capable of carrying several independent classifications:

- Company.
- Camp.
- Department.
- Project.
- Cost centre.
- Expense category.
- Supplier or employee.
- Transaction date.
- Financial period.
- Currency.
- Supporting document.

Not every transaction requires every classification.

The system must avoid forcing meaningless values into fields simply to complete a form.

---

## 4. Financial Transaction Model

### 4.1 General transaction identity

Every financial transaction must have a unique permanent internal ID.

A transaction record should include:

- Transaction ID.
- Transaction type.
- Transaction date.
- Recording date.
- Financial period.
- Description.
- Amount.
- Currency.
- Transaction status.
- Supplier, employee or other counterparty, where applicable.
- Camp and cost allocation.
- Related project or operational record.
- Supporting documents.
- Recording user.
- Approval information where required.

### 4.2 Transaction types

The system should eventually distinguish between:

- Supplier purchases.
- Supplier invoices.
- Supplier payments.
- Employee payroll.
- Employee advances.
- Cash payments.
- Contractor payments.
- Machinery operating expenses.
- Fuel and consumables.
- Maintenance and repairs.
- Transport costs.
- General operating expenses.
- Asset acquisitions.
- Other financial adjustments.

These categories must be expandable.

### 4.3 Transaction lifecycle

A financial transaction may pass through several stages:

1. Created or received.
2. Recorded.
3. Classified.
4. Reviewed.
5. Approved where required.
6. Posted to the appropriate financial records.
7. Paid or settled, where applicable.
8. Reconciled.
9. Closed.

Not every transaction follows exactly the same sequence.

The system must distinguish a purchase commitment from an invoice, a payment and the receipt of physical goods.

### 4.4 Financial status

The system should support appropriate statuses such as:

- Draft.
- Awaiting review.
- Awaiting approval.
- Approved.
- Recorded.
- Partially paid.
- Paid.
- Reconciled.
- Disputed.
- Cancelled.
- Reversed.

The exact lifecycle will depend on the transaction type.

A cancelled or corrected transaction must retain its historical record.

### 4.5 Corrections and adjustments

Financial records must not be silently overwritten.

Corrections must preserve:

- Original transaction.
- Corrected information.
- Reason for correction.
- Person responsible.
- Date and time.
- Financial impact.
- Approval where required.

Once formal accounting is introduced, posted transactions must be corrected through controlled adjustments or reversals rather than arbitrary editing.

### 4.6 Currency

Solomon Islands dollars (SBD) are the primary working currency.

The model should nevertheless support other currencies if the company later incurs foreign-currency expenses or operates with foreign suppliers.

Where foreign currency is used, retain:

- Original amount.
- Original currency.
- Exchange rate.
- Exchange-rate date or source.
- Converted reporting amount.
- Conversion method.

Foreign-currency handling and exchange-rate policy require accountant validation.

---

## 5. Operational Cost Management

### 5.1 Purpose

The initial financial functionality should provide management with useful information about the cost of operating the company, camps, projects and machinery.

It should not attempt to replace formal accounting before the necessary financial structures and procedures are ready.

### 5.2 Cost categories

The system should support the following broad operational cost categories:

- Labour.
- Materials and consumables.
- Machinery fuel.
- Machinery lubricants.
- Machinery servicing and maintenance.
- Vehicle operating costs.
- Transport and delivery.
- Contractor services.
- Camp food and supplies.
- Facilities maintenance.
- Communications and utilities.
- Other operating expenses.

Categories must be configurable and expandable.

### 5.3 Direct and indirect costs

The system must distinguish between direct project costs and indirect company operating costs.

Examples of direct costs include:

- Labour assigned to a project.
- Materials consumed by a project.
- Machinery operating expenditure attributable to project work.
- Project-specific transport.
- Contractors engaged for a particular project.

Examples of indirect costs include:

- General administration.
- Shared workshop expenditure.
- General camp operations.
- Company-wide communications.
- Shared management and support services.

Where indirect costs are allocated to projects, the allocation method must be recorded.

### 5.4 Cost estimates

Project cost estimates must link to the project identity and project-level cost governance in DM-003 and, where applicable, to the relevant operational plan or revision in DM-020. Operational resource requirements and estimated quantities remain defined by DM-020; the financial model applies financial valuation, budget controls and cost reporting. A financial estimate must not create a duplicate operational plan or workforce allocation.

They may include:

- Estimated labour.
- Estimated materials.
- Machinery operating costs.
- Transport.
- Contractor expenditure.
- Other anticipated expenses.

Estimates should be revisable through controlled versions.

The original estimate must remain available for comparison with later revisions and actual expenditure.

### 5.5 Actual cost recording

Actual costs should be obtained from authoritative operational or financial transactions.

Examples:

- Materials from recorded inventory issues or purchases.
- Fuel from machine-specific fuel records.
- Repairs from workshop and supplier records.
- Labour from approved payroll calculations.
- Contractor expenditure from verified engagement and payment records.

The system must not automatically treat a budget estimate or material request as an actual expense.

### 5.6 Cost reporting

Management should be able to compare:

- Original estimate.
- Approved revised estimate.
- Recorded actual expenditure.
- Outstanding commitments, where known.
- Remaining estimate.
- Variance.

Reports must clearly distinguish confirmed actuals from incomplete or estimated figures.

### 5.7 Historical cost preservation

Changes to project plans, rates, cost allocation rules or financial classifications must not silently rewrite previously issued reports.

Where historical figures need correction, the system must retain the original and corrected versions with an explanation.

---

## 6. Machinery Operating Costs

### 6.1 Purpose

Machinery operating expenditure is an important component of company costs.

The system should eventually provide useful cost information for individual machines, rather than relying only on average costs for a particular machine model.

### 6.2 Cost categories

Machinery operating costs may include:

- Diesel.
- Engine oil.
- Hydraulic oil.
- Lubricants and grease.
- Filters.
- Routine servicing.
- Repairs.
- Replacement parts.
- Other operating consumables.

Depreciation is not required in the initial operational cost model.

It may be introduced later as part of formal accounting.

### 6.3 Individual machine cost identity

Each significant machine must have a permanent asset or machinery ID from DM-004.

Financial costs must link to that individual machine where possible.

The system should be capable of calculating:

- Total recorded operating expenditure.
- Fuel expenditure.
- Lubricant expenditure.
- Maintenance expenditure.
- Repair expenditure.
- Cost per operating hour where reliable operating-hour data exists.

### 6.4 Fuel records

The planned fuel-management workflow should support machine-specific fuel recording.

The intended future process includes:

- Fuel tank or storage source.
- Machine receiving fuel.
- Date and time.
- Litres issued.
- Machine operator.
- Person dispensing or recording fuel.
- Camp.
- Project, where applicable.
- Hour-meter reading, where available.

A future tank and digital pump arrangement may provide more accurate records.

The system must not assume that this equipment is already installed.

### 6.5 Lubricants and consumables

Engine oil, hydraulic oil, coolant, grease and other consumables should link to inventory records where applicable.

Liquid quantities should use litres regardless of container size.

The system should use actual recorded issue quantities rather than attempting to calculate consumption from container size alone.

### 6.6 Maintenance and repair costs

Internal workshop work should link to DM-004.

External repair work should also be recorded in the same machine service history.

Where available, retain:

- Work performed.
- Parts used.
- Supplier or contractor.
- Labour or service charges.
- Invoice or receipt.
- Date.
- Related breakdown or service event.

### 6.7 Cost per operating hour

The system may calculate cost per operating hour when sufficiently reliable hour-meter and expenditure records exist.

The calculation must identify its reporting period and included cost categories.

It must not present incomplete records as a definitive machine-efficiency measurement.

### 6.8 Operational context

Machinery costs must be interpreted in operational context.

Relevant factors may include:

- Type of work.
- Ground conditions.
- Work intensity.
- Idle time.
- Machine condition.
- Operator assignment.
- Project requirements.

Higher fuel consumption or repair costs must not automatically be interpreted as poor operator performance.

The financial module provides evidence and comparisons, not automatic disciplinary conclusions.

### 6.9 Machinery cost reporting

Management should be able to compare individual machines over time.

Reports may show:

- Fuel expenditure.
- Lubricant expenditure.
- Maintenance and repair expenditure.
- Operating hours.
- Cost per hour where reliable.
- Project and camp allocation.

These reports should support management decisions about maintenance, utilisation and future equipment purchases.

---

## 7. Purchasing, Suppliers and Expenditure

### 7.1 Integration with purchasing

Purchasing and supplier records are defined in DM-006.

The financial module must use those records rather than create a separate purchasing workflow.

It should receive relevant information about:

- Purchase requests.
- Management approvals.
- Supplier selection.
- Purchase records.
- Expected deliveries.
- Actual deliveries.
- Supplier invoices.
- Receipts and supporting documents.
- Payments and outstanding balances.

### 7.2 Purchase commitments and actual expenditure

The system must distinguish between a planned or approved purchase and a financial transaction.

For example:

- A request for materials is not expenditure.
- Approval to purchase is not proof of payment.
- A purchase record is not proof of delivery.
- Delivery confirmation is not proof that a supplier invoice has been paid.

Each stage must remain independently identifiable.

### 7.3 Supplier identity

Suppliers must have permanent records from DM-006.

Financial transactions should reference the supplier's existing identity.

Supplier records may include:

- Supplier name.
- Contact information.
- Business details where available.
- Payment terms.
- Currency.
- Purchase history.
- Invoice history.
- Payment history.
- Outstanding balances when formal accounting is implemented.

The system must not create duplicate supplier identities simply because a supplier uses different trading names.

### 7.4 Supplier invoices

The financial module should eventually support:

- Invoice number.
- Supplier.
- Invoice date.
- Due date.
- Invoice amount.
- Currency.
- Tax information where applicable.
- Related purchase.
- Related delivery.
- Supporting document.
- Payment status.

An invoice must be distinguishable from the physical receipt of goods.

### 7.5 Receipts and document capture

The existing financial application already supports receipt scanning and OCR.

The current process includes visual verification of scanned receipts.

The new system should investigate how to reuse or exchange this information.

OCR output must not be treated as verified financial information until checked.

The original receipt image or document must remain available.

### 7.6 Physical delivery and financial recording

Physical goods receipt is managed through DM-005 and DM-006.

The storekeeper records actual goods received and discrepancies.

The financial module must use this information when reconciling supplier invoices and expenditure.

Where goods are delivered directly to a project, the appropriate authorised person confirms receipt.

The person recording the financial transaction must not automatically be assumed to have physically checked the delivery.

### 7.7 Supplier payments

The future accounting module should support supplier payment records, including:

- Supplier.
- Invoice or liability being paid.
- Payment date.
- Amount.
- Currency.
- Payment method.
- Payment reference.
- Person recording the payment.
- Supporting evidence.
- Remaining balance.

Partial payments must be supported.

### 7.8 Discrepancies and disputes

The system should record discrepancies between:

- Purchase order or agreed purchase.
- Actual delivery.
- Supplier invoice.
- Payment.
- Credit or adjustment.

Disputes must remain visible until resolved.

The original transaction and supporting evidence must be preserved.

---

## 8. Payroll and Employee Financial Records

### 8.1 Payroll integration

Payroll calculations are initially part of the operational management system.

The payroll model must integrate with DM-002 and the attendance and payroll requirements already established.

The financial module must receive approved payroll results without duplicating employee identity or payroll calculation rules.

### 8.2 Payroll information

The financial records should support:

- Employee identity.
- Payroll period.
- Camp and project allocation where applicable.
- Ordinary wages.
- Overtime.
- Sunday and public holiday payments where applicable.
- Rain-day payments.
- Fixed remuneration.
- Approved adjustments.
- Gross pay.
- Employee deductions.
- Employer contributions.
- Net pay.
- Payment status.

The exact payroll calculation remains governed by the payroll module.

### 8.3 Payroll approval and payment preparation

The system should support the workflow from payroll calculation through management review and payment preparation.

The original calculation must remain available.

Corrections must preserve the previous approved result, corrected result, reason and financial difference.

### 8.4 Cash payroll

Cash payroll distribution must be supported.

The existing operational requirements include:

- Employee payslip.
- Detachable payslip format.
- Cash payment register.
- Employee paid directly or by collection.
- Payment distributor.
- Payment date.
- Held or outstanding payments.
- Partial and supplementary payments.

An employee must not be required to sign the payslip merely to confirm receipt.

Payment acknowledgement and payroll calculation are separate records.

### 8.5 Employee advances

The existing financial application handles employee advances.

The new system must initially integrate with or exchange information with that application rather than assume that advance management is being replaced immediately.

Advance records should eventually be linkable to:

- Employee.
- Advance date.
- Amount.
- Authorised person.
- Supporting receipt.
- Repayment or deduction.
- Outstanding balance.

The company accountant remains responsible for the authoritative financial advance records until an agreed migration or integration arrangement is implemented.

### 8.6 Advance restrictions and privacy

The operational system may need to know whether an employee is:

- Allowed to request an advance.
- Temporarily blocked.
- Required to obtain additional approval.

Supervisors should see the applicable restriction without automatically seeing the employee's full debt balance or confidential financial history.

### 8.7 Statutory deductions and contributions

The payroll and financial architecture must support configurable employee deductions and employer contributions.

NPF calculations, tax treatment and other statutory obligations must be validated against applicable Solomon Islands requirements before formal implementation.

Historical payroll must not be silently recalculated when rates or statutory settings change.

---

## 9. Cash Management and Payment Records

### 9.1 Purpose

The future financial module must support the company's cash-based operating environment.

It must provide visibility over cash expenditure and payments without imposing unnecessary administrative procedures on ordinary field operations.

### 9.2 Cash transaction record

A cash transaction should support:

- Unique transaction ID.
- Transaction date.
- Amount.
- Currency.
- Purpose.
- Person receiving or disbursing cash.
- Related supplier, employee or contractor.
- Camp and cost centre.
- Project allocation, where applicable.
- Supporting receipt or evidence.
- Recording person.
- Approval information where required.

### 9.3 Cash advances and floats

The system should eventually support controlled company cash floats.

A float record may include:

- Responsible person.
- Allocated amount.
- Date issued.
- Intended purpose.
- Replenishments.
- Expenditure.
- Supporting receipts.
- Remaining balance.
- Reconciliation status.

The accountant must retain responsibility for financial reconciliation.

### 9.4 Brian's purchasing float

The existing arrangement for Brian's routine purchasing should be supported without creating unnecessary procurement bureaucracy.

The system should eventually allow the accountant to:

- Record cash allocated to Brian.
- Record replenishments.
- Receive expenditure records and receipts.
- Reconcile expenditure against cash provided.
- Identify outstanding documentation or discrepancies.

Brian's delegated purchasing authority remains governed by DM-006.

The financial system must not interpret possession of a cash float as unlimited purchasing authority.

### 9.5 Cash payment records

Cash payments must be recorded against their appropriate financial transaction.

Examples include:

- Employee payroll.
- Supplier payments.
- Contractor payments.
- Approved operational expenses.

The system must distinguish between a payment being authorised, cash being disbursed and the recipient actually receiving it.

### 9.6 Reconciliation

The future accounting module should support cash reconciliation.

Differences between recorded cash, receipts and actual balances must be identifiable and investigated.

Corrections must preserve the original records and reconciliation history.

### 9.7 Emergency expenditure

The system must accommodate genuine operational emergencies.

An urgent purchase or payment must not be prevented merely because the normal digital approval workflow is unavailable.

The transaction should be recorded and regularised afterwards with appropriate supporting information and management review.

---

## 10. Budgeting and Financial Planning

### 10.1 Purpose

The financial system should eventually support company-wide financial planning.

Budgeting must be introduced progressively and should not obstruct practical operational decisions.

### 10.2 Budget structure

Budgets should support:

- Company-wide planning.
- Camp operations.
- Departments.
- Individual projects.
- Machinery and equipment.
- Facilities.
- Other management-defined cost centres.

### 10.3 Budget periods

The system should support configurable financial periods.

Possible periods include:

- Monthly.
- Quarterly.
- Annual.
- Project duration.
- Other management-defined periods.

The company's formal financial year and reporting conventions must be confirmed with the accountant.

### 10.4 Budget versions

The system should preserve:

- Original proposed budget.
- Approved budget.
- Revised budget.
- Actual expenditure.
- Forecast expenditure.
- Variance.

A revised budget must not silently replace the original approved budget.

### 10.5 Budget approval

Both General Managers retain company-wide management authority.

The system should record:

- Person preparing the budget.
- Management reviewer.
- Approval decision.
- Approval date.
- Approved amount.
- Conditions or limitations.
- Subsequent revisions.

### 10.6 Budget alerts

Management may configure warnings for:

- Approaching budget limits.
- Expenditure exceeding approved budgets.
- Significant cost variations.
- Unplanned expenditure.
- Unusually high operating costs.

A warning must not automatically block a legitimate operational purchase.

Any financial approval restrictions must be explicitly configured by management.

### 10.7 Forecasting

Future forecasting may use:

- Current commitments.
- Historical expenditure.
- Planned project activities.
- Expected machinery usage.
- Workforce plans.
- Supplier obligations.

Forecasts must be clearly identified as projections rather than confirmed financial results.

---

## 11. Assets and Capital Expenditure

### 11.1 Purpose

The financial architecture must eventually distinguish ordinary operating expenditure from the acquisition of significant company assets.

### 11.2 Asset records

Significant company assets should link to the appropriate machinery, equipment or facilities records.

Examples include:

- Heavy machinery.
- Trucks and vehicles.
- Major workshop equipment.
- Buildings.
- Major infrastructure installations.
- Other capital assets.

The financial record should not duplicate the technical or operational asset identity.

### 11.3 Asset acquisition

Asset acquisition records should support:

- Asset identity.
- Supplier.
- Purchase date.
- Acquisition cost.
- Currency.
- Supporting invoice.
- Delivery and commissioning information.
- Camp or operating location.
- Financial allocation.
- Approval details.

### 11.4 Asset lifecycle

The future financial module may support:

- Acquisition.
- Capitalisation.
- Transfers.
- Impairment.
- Disposal.
- Sale proceeds.
- Gain or loss on disposal.

These are formal accounting functions and should not be included in the initial operational release.

### 11.5 Depreciation

Depreciation is deferred until full accounting is introduced.

The accountant must determine:

- Applicable asset classes.
- Useful lives.
- Depreciation methods.
- Residual values.
- Accounting and tax treatment.

The operational machinery cost model must not confuse maintenance expenditure with depreciation.

---

## 12. Full Accounting Architecture — Future Phase

### 12.1 Purpose

The long-term financial system should support proper company accounting rather than remaining limited to operational cost tracking.

This functionality will be developed after the core operational system is established and the accountant's requirements have been validated.

### 12.2 General ledger

The future accounting module should include a formal general ledger.

It must support:

- Chart of accounts.
- Account codes.
- Account categories.
- Journal entries.
- Debit and credit entries.
- Posting dates.
- Financial periods.
- Journal references.
- Supporting documentation.
- Audit history.

The chart of accounts must be configurable and approved by the accountant.

### 12.3 Double-entry accounting

Formal accounting transactions must follow double-entry principles.

Each posted journal entry must balance.

The system must prevent incomplete or unbalanced entries from being posted.

Operational cost records must not be mistaken for posted accounting entries.

### 12.4 Accounts payable

The future module should support:

- Supplier invoices.
- Invoice approval.
- Payment scheduling.
- Partial payments.
- Outstanding liabilities.
- Supplier statements.
- Credit notes.
- Payment history.

### 12.5 Accounts receivable

Where applicable, the system should support:

- Customer or debtor records.
- Sales invoices.
- Receipts.
- Outstanding balances.
- Credit notes.
- Payment allocation.
- Customer statements.

The precise requirements depend on the company's commercial and financial activities.

### 12.6 Bank and cash reconciliation

The accounting module should support:

- Bank account records.
- Bank transactions.
- Cash records.
- Statement imports.
- Reconciliation.
- Unmatched transactions.
- Reconciliation history.

The system must not assume direct bank integration is available.

Manual statement import should remain possible.

### 12.7 Financial statements

The future system should be capable of producing:

- Profit and loss statement.
- Balance sheet.
- Cash flow statement.
- Trial balance.
- General ledger reports.
- Accounts payable reports.
- Accounts receivable reports.
- Other accountant-defined financial reports.

### 12.8 Tax and statutory reporting

The system must support applicable Solomon Islands tax and statutory requirements.

These must be researched and validated with the accountant and appropriate professional or government sources before implementation.

The system must not invent tax rates, filing obligations or statutory deadlines.

### 12.9 Financial period closing

The future accounting system should support controlled period closing.

It must preserve:

- Period-end balances.
- Adjustments.
- Closing entries.
- Approval history.
- Reopening authorisation.
- Audit records.

Closed periods must not be silently modified.

### 12.10 Audit and accountant access

The accounting module must provide appropriate access for the accountant.

The accountant should be able to perform authorised financial recording, reconciliation and reporting.

Both General Managers retain company-wide financial oversight and management authority.

The system must retain an audit history of significant financial actions.

---

## 13. Financial Reporting and Management Dashboards

### 13.1 General Manager financial overview

The financial dashboard should eventually provide both General Managers with a company-wide financial overview.

It should include:

- Recorded expenditure.
- Project cost summaries.
- Camp cost summaries.
- Machinery operating costs.
- Payroll totals.
- Purchasing commitments.
- Supplier liabilities.
- Cash position where available.
- Budget performance.
- Significant financial exceptions.

The dashboard must clearly distinguish operational estimates from formal accounting results.

### 13.2 Project financial reporting

Project financial reports should show:

- Original estimated cost.
- Approved revised estimate.
- Recorded actual costs.
- Labour expenditure.
- Materials.
- Machinery operating costs.
- Transport.
- Contractors.
- Other attributable costs.
- Outstanding commitments where known.
- Variances.

Reports must link to the relevant project records.

### 13.3 Camp financial reporting

Management should be able to compare Camp 1 and Camp 2 expenditure.

Reports must also identify shared company expenditure rather than forcing it into one camp.

### 13.4 Machinery financial reporting

Machinery reports should support comparison of individual machine costs over time.

They may include:

- Fuel.
- Lubricants.
- Maintenance.
- Repairs.
- Operating hours.
- Cost per hour where reliable.

### 13.5 Payroll reporting

Payroll reporting should support:

- Payroll period totals.
- Camp allocation.
- Department or project allocation where available.
- Gross wages.
- Deductions.
- Employer contributions.
- Net payment totals.
- Payment status.

Access to individual employee financial information must remain restricted.

### 13.6 Supplier and purchasing reports

Management should eventually be able to review:

- Supplier expenditure.
- Purchase history.
- Outstanding invoices.
- Payment history.
- Price changes.
- Unresolved discrepancies.

Supplier performance information must be based on recorded evidence rather than unsupported assumptions.

### 13.7 Financial exceptions

The system should highlight significant exceptions, including:

- Unreconciled cash.
- Missing receipts.
- Duplicate invoice references.
- Unusual expenditure.
- Unapproved transactions.
- Outstanding supplier balances.
- Significant budget variances.
- Unresolved payment discrepancies.

Alerts must be useful and proportionate rather than overwhelming.

### 13.8 Historical reporting

Financial reports must be reproducible for previous periods.

Issued reports should retain their original version and source references.

If underlying records are subsequently corrected, the system must identify the difference between the original issued report and any revised report.

---

## 14. Permissions, Financial Controls and Audit

### 14.1 General principles

Financial access must be based on assigned responsibilities.

The system must distinguish between:

- Viewing financial information.
- Entering financial information.
- Preparing transactions.
- Approving transactions.
- Posting formal accounting entries.
- Reconciling accounts.
- Administering financial settings.

Having access to one function must not automatically grant access to every financial function.

### 14.2 General Managers

Both General Managers have company-wide financial visibility and management authority.

They must be able to:

- Review financial information.
- Review operational costs.
- Review project and camp expenditure.
- Approve transactions within their authority.
- Review payroll and payment preparation.
- Review financial exceptions.
- Access management financial reports.

Both must have equivalent company-wide management visibility.

### 14.3 Accountant

The accountant is responsible for maintaining financial records and performing assigned accounting duties.

The accountant's permissions should support:

- Recording financial transactions.
- Managing supplier invoices.
- Recording payments.
- Reconciling cash and bank accounts.
- Maintaining accounting records.
- Preparing financial reports.
- Identifying discrepancies.
- Supporting financial period closing.

The accountant does not automatically receive operational management authority.

### 14.4 Operational staff

Operational personnel should only see financial information required for their responsibilities.

For example:

- Team Leaders may see relevant project cost information when authorised.
- Storekeepers may record physical stock transactions without seeing confidential company financial information.
- Team Clerks may submit purchase and delivery information without receiving unrestricted financial access.
- Mechanics may record machine parts, repairs and operating information without needing access to company accounts.
- Cooks may confirm food deliveries without seeing payroll or supplier account balances.

### 14.5 Separation of duties

Where practical, the system should distinguish between transaction preparation, approval, receipt and payment.

However, the architecture must accommodate the company's actual staffing and operating conditions.

It should not introduce unnecessary approval layers that prevent normal operations.

### 14.6 Audit history

Financially significant actions must be recorded.

The audit history should identify:

- User.
- Action.
- Date and time.
- Original value.
- New value where applicable.
- Reason for correction.
- Related transaction.
- Approval or authorisation.

Audit records must not be silently deleted or overwritten.

### 14.7 Corrections and reversals

Financial records must be corrected through controlled adjustments.

The original transaction must remain available.

Corrections should record:

- Reason.
- Person making the correction.
- Date and time.
- Original amount.
- Corrected amount.
- Financial difference.
- Approval where required.

Formal accounting reversals and adjustments will be implemented with the accounting module.

### 14.8 Sensitive information

Financial data must be protected through role-based permissions, encryption and audited access.

Payroll, employee advances and other individual financial information must not be unnecessarily exposed to operational personnel.

Technical administration must not automatically grant unrestricted business or financial data access.

---

## 15. Offline Operation and Synchronisation

### 15.1 General requirement

Financial and operational records must remain consistent with the wider Camp Operations Manager offline architecture.

The financial module must not depend on continuous internet access.

### 15.2 Offline transaction entry

Where appropriate, authorised users should be able to prepare records while offline.

Examples include:

- Purchase information.
- Delivery confirmation.
- Expense information.
- Supporting receipt photographs.
- Operational cost records.

The system must identify records that have not yet synchronised.

### 15.3 Approval and posting

The system must distinguish between an offline transaction being prepared and its approval or formal posting.

A transaction must not appear as fully approved or reconciled merely because it was entered on a device.

Formal accounting posting should follow the appropriate central controls.

### 15.4 Duplicate prevention

Synchronisation must prevent duplicate financial transactions.

Each transaction must have a permanent unique identifier.

Repeated uploads must not create additional payments, invoices or expenditure entries.

### 15.5 Conflict handling

Financial conflicts must not be silently resolved by overwriting one version with another.

Where conflicting changes affect amounts, approvals, payment status or accounting records, the system must retain the information and require appropriate reconciliation.

### 15.6 Management replicas

Both General Managers' computers must receive complete synchronised company database replicas, consistent with the overall architecture.

Financial permissions still apply when viewing and using the application.

A local database copy does not itself grant additional business authority.

---

## 16. Existing Financial Application Integration

### 16.1 Existing application

The company currently uses a separate financial web application for functions including:

- Expense records.
- Receipt scanning.
- OCR processing.
- Employee advances.

Kyle wants to retain this application.

The new system must therefore treat integration as an architectural requirement to investigate, not assume immediate replacement.

### 16.2 Integration investigation

The development team should determine whether the existing application supports:

- API access.
- Structured data export.
- Structured data import.
- Receipt and document export.
- Transaction references.
- Employee references.
- Supplier references.
- Payment and advance information exchange.

The actual integration method must be selected after examining the application's capabilities.

### 16.3 Avoiding duplicate entry

The long-term objective is to avoid entering the same financial transaction independently into two systems.

Where integration is possible, records should be exchanged using stable identifiers and clear ownership of each data field.

### 16.4 Interim operation

Until integration is established:

- The existing application remains in use.
- The accountant continues the established financial recording process.
- The new system records its own operational information.
- Any necessary exchange is controlled and documented.
- No automatic assumption is made that the two systems are synchronised.

### 16.5 Migration

Any future migration must be planned, tested and reconciled.

Historical financial records must not be discarded simply because the new system becomes operational.

The accountant and both General Managers must approve the migration approach.

---

## 17. Implementation Sequence

Financial functionality will be introduced progressively.

### Phase 1 — Operational cost foundations

- Financial transaction data structures.
- Cost categories.
- Cost centres.
- Camp and project allocation.
- Machinery cost links.
- Operational expenditure reporting.
- Estimate versus actual distinction.

### Phase 2 — Payroll financial integration

- Approved payroll results.
- Payroll cost allocation.
- Payment preparation.
- Cash payment records.
- Employee financial references.
- Advance information exchange where practical.

### Phase 3 — Purchasing and supplier finance

- Supplier invoice records.
- Purchase commitments.
- Delivery and invoice reconciliation.
- Supplier payment records.
- Cash floats.
- Receipt and document integration.

### Phase 4 — Management financial reporting

- Project cost reports.
- Camp expenditure reports.
- Machinery cost reports.
- Payroll summaries.
- Supplier expenditure.
- Budget monitoring.
- Financial exceptions.

### Phase 5 — Formal accounting

- General ledger.
- Double-entry accounting.
- Accounts payable.
- Accounts receivable.
- Bank reconciliation.
- Financial statements.
- Tax and statutory reporting.
- Period closing.

Formal accounting must not be introduced until the accountant's requirements and applicable obligations have been validated.

---

## 18. Acceptance Criteria

The financial architecture will be considered ready for implementation planning when:

1. Financial records use the shared employee, supplier, project, machinery and inventory identities.
2. Camps remain operating locations within one company-wide financial structure.
3. Project, camp and cost-centre allocations are distinct.
4. Estimates, commitments, actual expenditure and payments are distinguishable.
5. Machinery operating costs can be linked to individual machines.
6. Payroll results can be transferred into financial reporting without duplicate employee records.
7. Cash expenditure and purchasing floats can be recorded and reconciled.
8. Supplier invoices and physical delivery records remain distinguishable.
9. Existing financial application integration has been investigated.
10. Both General Managers have company-wide financial visibility.
11. Accountant permissions are appropriate to assigned financial duties.
12. Sensitive employee financial information is protected.
13. Financial corrections preserve original records and audit history.
14. Offline operation does not create duplicate financial transactions.
15. Formal accounting can be added without redesigning the operational cost model.
16. Financial reports distinguish verified figures from estimates and incomplete information.

---

## 19. Open Decisions and Items Requiring Validation

The following matters must be confirmed before the relevant functionality is implemented.

| Item | Required validation |
|---|---|
| Existing financial application | API, import/export and document integration capabilities |
| Financial year | Accountant to confirm |
| Chart of accounts | Accountant to design or approve |
| Currency handling | Accountant to confirm exchange-rate and conversion policy |
| Tax and statutory obligations | Validate applicable Solomon Islands requirements |
| Payroll accounting | Confirm accounting treatment and statutory reporting |
| Shared expenditure | Confirm allocation and reporting conventions |
| Food expenditure allocation | Validate average camp headcount approach and reporting period |
| Asset accounting | Accountant to define capitalisation and depreciation rules |
| Cash floats | Confirm reconciliation and documentation procedure |
| Financial approvals | Confirm any formal monetary approval limits |
| Bank integration | Determine whether statement import or direct integration is practical |
| Historical financial data | Determine migration and reconciliation requirements |

These are implementation decisions, not reasons to delay the operational system.

---

## 20. Document Status

**Document ID:** DM-011

**Title:** Financial Management and Accounting Data Model

**Version:** 0.1

**Status:** Initial working draft — not formally approved.

This document establishes the intended financial architecture for Camp Operations Manager.

It separates immediate operational cost management and payroll integration from the later implementation of formal accounting.

It preserves the existing financial application as an integration candidate and avoids assuming that it will be replaced.

Changes to this document must be reflected in the relevant architecture, requirements and decision registers where appropriate.

