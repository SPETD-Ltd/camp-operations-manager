# Integrations Architecture

**Document ID:** INT-001  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Created:** 22 November 2026  
**Parent document:** ARC-001 — Architecture Overview  
**Related documents:** INF-001 — Deployment and Infrastructure Architecture; SEC-001 — Security and Access Architecture; SYNC-001 — Offline and Synchronisation Architecture

---

## 1. Purpose

This document defines how Camp Operations Manager may exchange information with external systems, services, devices and software.

The objective is to establish a controlled integration architecture that allows the company to use existing specialist systems where appropriate, avoid unnecessary duplicate data entry and support future expansion.

Integrations must not compromise the integrity, security or independence of the central company database.

## 2. Integration principles

All integrations must follow these principles.

### 2.1 One authoritative source

Every category of information must have a clearly identified authoritative source.

Where another system already owns a particular record or process, Camp Operations Manager must not create a competing version without a clear reason.

### 2.2 Avoid duplicate entry

Information should be transferred between systems wherever practical and authorised.

Employees should not have to enter the same information repeatedly into separate applications.

### 2.3 Controlled exchange

External systems must exchange information through documented and controlled interfaces.

Direct uncontrolled access to the central database must not be permitted.

### 2.4 Preserve original records

Imported information must retain its origin and relevant references.

Integration must not silently change or remove the original source information.

### 2.5 Human oversight

Important financial, employment, operational and management decisions must remain subject to the company's established approval authority.

An integration must not automatically approve a purchase, payroll payment or management decision merely because another system transmitted information.

### 2.6 Offline compatibility

Integrations must respect the offline-first architecture.

If an external service is unavailable, core company operations must continue wherever possible.

Pending exchanges must be retained and processed safely when connectivity returns.

### 2.7 Replaceable integrations

The architecture should allow an external provider or software package to be replaced without redesigning the entire Camp Operations Manager platform.

Integration interfaces should therefore remain separate from core business logic.

## 3. Integration categories

The system may eventually integrate with several categories of external systems.

These include:

- Financial and accounting software.
- Existing administrative and expense-management applications.
- Payroll and payment services.
- Machinery and equipment systems.
- Mapping and navigation services.
- Document scanning and text recognition.
- Communication and notification services.
- Backup and storage infrastructure.
- Government or statutory services where legally and technically appropriate.

Not all integrations are required for the initial operational release.

Each integration must have a defined business purpose, an identified source of truth and an agreed implementation priority.

## 4. Integration ownership and authority

The company must retain control over which external systems can access its information.

### 4.1 Company authority

The General Managers retain authority over:

- Approval of new integrations.
- Authorisation of external data access.
- Approval of information exchanged with third parties.
- Decisions about replacing existing services.
- Approval of changes affecting company records or workflows.

### 4.2 Technical administration

Technical administrators may configure and maintain approved integrations.

Technical access does not automatically grant authority to approve purchases, payments, payroll or other business decisions.

### 4.3 External service providers

External providers must receive only the access necessary to perform their agreed function.

Their access must be documented, controlled and revocable.

## 5. Existing financial and administrative application

The company currently uses an existing web application for certain financial and administrative processes.

The application is useful for expense administration, receipt records and employee advances, although its workflow can be cumbersome.

It must be treated as an existing company system, not assumed to be replaced by Camp Operations Manager.

### 5.1 Existing responsibilities

The existing application currently supports processes including:

- Recording business expenses.
- Storing and processing receipt information.
- Managing employee advances.
- Supporting financial administration and accounting workflows.

The accountant remains involved in the existing financial processes.

The exact technical capabilities and available integration interfaces must be investigated before any connection is designed.

### 5.2 Integration objective

The objective is to reduce duplicate entry while preserving the existing application's useful functions.

Camp Operations Manager should eventually be able to exchange relevant operational and financial information with the existing application where technically possible.

Examples include:

- Approved payroll information.
- Authorised employee advance deductions.
- Expense references.
- Purchase and delivery information.
- Supporting documents and receipt references.
- Reconciliation information.

The integration must not assume that every record needs to be copied in both directions.

### 5.3 Receipt handling

Receipt images and supporting documents are important financial evidence.

Where receipts are captured through an existing workflow, the system should avoid requiring the same receipt to be scanned and entered again.

If receipt information is transferred into Camp Operations Manager, it should retain:

- Original receipt reference.
- Original image or document where authorised.
- Supplier.
- Date.
- Amount and currency.
- Related purchase or expense.
- Source application.
- Processing and verification status.

### 5.4 Optical character recognition

Receipt scanning and optical character recognition may assist with extracting information.

However, extracted information must be treated as a proposed interpretation until verified.

The system must preserve the original receipt image.

A person must be able to visually verify important details, particularly supplier, amount, date and tax information where applicable.

OCR must not silently create an approved financial transaction.

### 5.5 Existing advance workflow

Employee advances are currently managed through the existing application and related accounting process.

The initial Camp Operations Manager release should support authorised payroll deduction information and reconciliation without attempting to replace the entire advance-management process.

The operational system should be able to receive or record the necessary approved deduction information.

The existing application remains the authoritative source for advance balances and the established advance process until a formally approved future change.

### 5.6 Integration limitations

The availability of an API, export facility, import facility or other supported exchange mechanism has not yet been established.

No integration method should be assumed before the existing application has been technically examined.

If direct integration is unavailable, controlled file exchange may be considered as an interim solution.

## 6. Payroll and financial integration

Payroll calculations and full financial accounting have different responsibilities.

Camp Operations Manager will initially support operational payroll calculation and payment preparation.

Full company accounting remains a separate future capability.

### 6.1 Operational payroll

The operational system will manage relevant information such as:

- Employee identity and employment status.
- Attendance.
- Approved overtime.
- Applicable pay rates.
- Payroll calculations.
- Payroll exceptions and corrections.
- Payslip preparation.
- Cash payment preparation and distribution records.
- Authorised deductions.

The system must preserve the calculation history and approval records.

### 6.2 Financial accounting

Future financial management and accounting may include:

- General ledger.
- Double-entry bookkeeping.
- Accounts payable.
- Accounts receivable.
- Bank reconciliation.
- Profit and loss reporting.
- Balance sheet.
- Cash flow.
- Tax and statutory reporting.
- Financial period closing.
- Audit and financial controls.

These functions are not part of the initial operational release.

### 6.3 Future payroll exchange

When an accounting system is selected, Camp Operations Manager should provide the necessary approved payroll information through a controlled interface.

The exchange should distinguish:

- Calculated payroll.
- Reviewed payroll.
- Approved payroll.
- Payment preparation.
- Actual payment and reconciliation.

The receiving accounting system must not interpret an unapproved calculation as an authorised payment.

### 6.4 Payroll reconciliation

The integration should support comparison between operational payroll records and accounting or payment records.

Differences must be visible and traceable.

A payment recorded as completed in one system must not automatically be assumed to have been received by the employee without the appropriate evidence or confirmation.

### 6.5 Financial ownership

The accountant retains responsibility for the company's formal accounting records and financial controls.

Camp Operations Manager provides operational information and approved transactions to support that work.

The final allocation of responsibilities between the operational system and future accounting software will be established during financial system design.

## 7. Future financial system integration

The company may later select a dedicated accounting or financial management platform.

The integration architecture must allow this without requiring a fundamental redesign of Camp Operations Manager.

### 7.1 System boundary

Camp Operations Manager should remain responsible for its operational records and workflows.

The future accounting platform should remain responsible for formal financial accounting unless the company formally adopts a different arrangement.

### 7.2 Exchange requirements

The integration should support controlled exchange of relevant information, including:

- Approved payroll totals and supporting details.
- Employee-related financial references.
- Approved purchase and expense records.
- Supplier and invoice references.
- Project and cost-centre allocations.
- Machinery operating costs.
- Contractor payments.
- Inventory valuation information where appropriate.
- Supporting documents.
- Reconciliation results.

### 7.3 Cost allocation

Operational records should retain their relevant camp, project, department and cost-centre references.

The accounting integration must preserve these distinctions.

Camp 1 and Camp 2 are operational locations within one company, not separate legal or financial entities.

### 7.4 No premature accounting automation

The system must not automatically create financial postings or tax treatments based on assumptions that have not been approved by the accountant.

Accounting rules, chart of accounts, tax treatment and reporting requirements must be confirmed before implementation.

## 8. Machinery and equipment integrations

The company uses specialist machinery and equipment systems, including manufacturer-specific systems such as John Deere and other equipment platforms.

Camp Operations Manager must complement these systems rather than attempt to replace their specialist functions.

### 8.1 Specialist machinery systems

Specialist production and machine-control information will remain in the relevant manufacturer or dedicated external systems.

The initial operational platform will not duplicate detailed production records held in specialist external systems.

### 8.2 Future machinery data exchange

Where supported and commercially practical, the system may eventually receive selected information from machinery platforms.

Potential information includes:

- Machine operating hours.
- Engine hours.
- Fuel consumption.
- Fault codes.
- Machine alerts.
- Service reminders.
- Maintenance information.
- Equipment identification.
- Relevant telematics information.

The availability of these functions will depend on the machinery, manufacturer, subscription arrangements and supported interfaces.

### 8.3 Machinery records remain authoritative

Camp Operations Manager will remain the company's central operational record for:

- Machine identity and ownership.
- Machine location.
- Project assignment.
- Operator assignment.
- Internal maintenance history.
- Repair records.
- Availability and restrictions.
- Parts and workshop records.

External machine information may supplement these records.

Imported information must not automatically override a mechanic's assessment or an authorised safety restriction.

### 8.4 Future fuel integration

The company expects to introduce a larger diesel storage tank with a digital dispensing pump.

A future integration may receive metered fuel information.

Potential records include:

- Machine identity.
- Date and time.
- Litres dispensed.
- Operator.
- Person receiving or recording the fuel.
- Machine hour reading where available.
- Camp and project allocation.

The fuel system should retain its own dispensing evidence.

Camp Operations Manager should link that evidence to the relevant machinery and operational records.

### 8.5 Integration priorities

Machinery integration should be introduced progressively.

Reliable machine identification and maintenance records are more important initially than attempting to collect every available telematics measurement.

## 9. Mapping and navigation integration

Camp Operations Manager must support geographical information for company projects and operational sites.

### 9.1 Project coordinates

Project records should store verified geographic coordinates.

The location information should remain part of the company's own database.

It must not exist only inside an external mapping service.

### 9.2 Initial mapping provider

Google Maps is the initial preferred navigation provider.

Authorised users should be able to open a project or site location directly in Google Maps for navigation and field access.

### 9.3 Integration behaviour

The system should be able to pass the relevant coordinates to the mapping provider.

The integration should support:

- Opening the location on a map.
- Starting navigation where supported.
- Displaying the coordinates.
- Providing a useful location description.
- Identifying access roads and landmarks where recorded.

### 9.4 Provider independence

The integration must not make Google Maps an essential dependency of the operational system.

The mapping interface should be separated from the underlying location records.

This allows another provider or an eventual in-app mapping solution to be introduced later.

### 9.5 Offline limitations

Coordinates and recorded location information must remain available offline.

However, external map tiles, routing and live navigation may require internet connectivity or previously downloaded map data.

The system must not promise offline navigation unless it has been specifically implemented and tested.

## 10. Document scanning and processing

The company handles receipts, invoices, delivery documents, employee records, licences, certificates and other supporting documents.

Camp Operations Manager should support controlled document capture and processing.

### 10.1 Document capture

Documents may enter the system through:

- Camera photographs.
- Scanners.
- Uploaded PDF files.
- Existing external applications.
- Approved document exchange processes.

### 10.2 Document recognition

OCR and document recognition may be used to extract useful information.

Examples include:

- Employee names and identification references.
- Invoice numbers.
- Supplier details.
- Dates and amounts.
- Equipment part numbers.
- Licence and certificate information.

Extracted data must remain subject to verification.

### 10.3 Original document preservation

The original document must remain available.

An extracted text record or converted document must not replace the original evidence.

### 10.4 Document security

Access to documents must follow their sensitivity and the user's permissions.

Medical documents, employee identity documents, payroll information and financial records require appropriate restrictions.

External document-processing services must not receive confidential documents without explicit company approval and suitable security arrangements.

## 11. Communication and notification integrations

Camp Operations Manager will provide its own internal communication and management-instruction functions.

External messaging services may be useful for specific purposes but must not become the authoritative record of company instructions.

### 11.1 Internal communications

Operational messages, instructions, acknowledgements and decisions must remain recorded in Camp Operations Manager.

The system must preserve the relevant sender, recipient, date, status and history.

### 11.2 External notifications

Future integrations may support selected notifications through approved external services.

Examples could include alerts to General Managers about serious incidents or critical system failures.

### 11.3 No dependence on external messaging

The core instruction and acknowledgement workflow must function without WhatsApp or another external messaging service.

An external notification does not replace a formal acknowledgement within Camp Operations Manager.

### 11.4 Notification security

Only appropriate information should be included in external notifications.

Sensitive employee, medical, payroll or company information must not be exposed through an insecure notification channel.

## 12. Integration security

All external integrations must follow the company's security and access architecture.

### 12.1 Authentication

External systems must authenticate before exchanging company information.

The integration must use approved credentials or other secure authentication mechanisms.

Credentials must not be stored in application source code or exposed to ordinary users.

### 12.2 Least privilege

Each integration must receive only the permissions required for its function.

For example, a mapping service may need project coordinates but must not receive employee payroll information.

### 12.3 Encrypted communication

Information exchanged with external services must use appropriately encrypted communication channels.

### 12.4 Access logging

Integration activity must be logged.

The system should record:

- Which external system was involved.
- What information was exchanged.
- When the exchange occurred.
- Whether it succeeded or failed.
- The relevant transaction or record references.
- Any subsequent correction or rejection.

### 12.5 Revocation

The company must be able to disable an integration and revoke its credentials without compromising the central system.

### 12.6 External service failure

If an external provider becomes unavailable, the failure must not unnecessarily interrupt core operational functions.

The system should retain pending exchanges and retry them safely when the service becomes available again.

## 13. Integration architecture and technical interfaces

Integrations should use clearly defined interfaces rather than allowing external applications to interact directly with internal database structures.

### 13.1 Integration layer

The architecture should provide a controlled integration layer between Camp Operations Manager and external systems.

This layer will be responsible for:

- Authentication.
- Permission checks.
- Data validation.
- Data transformation.
- Transaction identification.
- Duplicate prevention.
- Error handling.
- Exchange logging.
- Retry management.

### 13.2 Supported exchange methods

The appropriate exchange method will depend on the external provider.

Possible methods include:

- Documented application programming interfaces (APIs).
- Secure file exchange.
- Structured CSV or spreadsheet exchange.
- Approved webhooks.
- Controlled import and export processes.
- Other documented provider-supported interfaces.

The choice must be based on reliability, security, maintainability and the actual capabilities of the external system.

### 13.3 Data mapping

Information from an external system may use different field names, formats or identification numbers.

The integration must map external information to the company's internal data model.

External identifiers must be retained where useful.

The system must not assume that two records represent the same employee, machine, supplier or transaction simply because their names are similar.

### 13.4 Validation and rejection

Incoming information must be checked before it becomes part of an authoritative company record.

Invalid, incomplete or contradictory information must be rejected or held for review.

The original source information and rejection reason should remain traceable.

### 13.5 Versioning

Integration interfaces must support controlled changes over time.

An external provider changing its interface must not silently break the company's operational system.

Compatibility, testing and deployment procedures must be established for integration changes.

## 14. Offline operation and integration queues

External integrations must respect the offline-first architecture described in SYNC-001.

### 14.1 Pending exchanges

If an external service is unavailable, the system must retain the relevant exchange request.

The request should include:

- A unique transaction identifier.
- Source and destination systems.
- Record references.
- Original event time.
- Submission time.
- Current processing status.
- Any error or retry information.

### 14.2 Safe retries

Repeated attempts must not create duplicate financial transactions, payments, purchases or other business actions.

The integration must use unique transaction identifiers or an equivalent mechanism to recognise previously processed requests.

### 14.3 Delayed information

The system must distinguish between the time an event occurred and the time information was successfully transferred.

A delayed exchange must not falsely appear to be a new event.

### 14.4 Integration status

Users and administrators should be able to identify:

- Exchanges awaiting transmission.
- Exchanges being processed.
- Successfully completed exchanges.
- Failed exchanges.
- Exchanges requiring human review.

The system must not report successful integration merely because information has been placed in an outgoing queue.

## 15. Integration testing

Each integration must be tested independently before production use.

Testing should include:

- Successful exchange of valid information.
- Invalid or incomplete incoming information.
- Duplicate submissions.
- Interrupted connections.
- External service outages.
- Authentication failures.
- Permission restrictions.
- Incorrect data mapping.
- Changed external interfaces.
- Recovery and retry behaviour.
- Reconciliation of exchanged information.
- Protection of sensitive information.

Financial integrations require additional testing to ensure that transactions are neither duplicated nor incorrectly approved.

Machinery integrations must be checked to ensure imported information cannot override authorised safety restrictions.

Mapping integrations must be tested using verified company coordinates.

## 16. Acceptance criteria

The integration architecture will be considered ready for implementation when:

1. Every integration has a defined purpose and owner.
2. The authoritative source for each exchanged information category is identified.
3. Existing company systems can continue operating without unnecessary disruption.
4. Duplicate data entry is reduced wherever technically practical.
5. External applications cannot access the central database without controlled interfaces.
6. Integration permissions follow least-privilege principles.
7. External exchanges are logged and traceable.
8. Invalid or contradictory information is not silently accepted.
9. Interrupted exchanges can be safely retried.
10. Duplicate transactions are prevented.
11. External service failures do not unnecessarily stop core operations.
12. Sensitive information is protected during exchange.
13. The company can revoke external access.
14. Integration changes can be tested and deployed without redesigning the core platform.

## 17. Outstanding design decisions

The following matters remain open:

| Item | Decision required |
|---|---|
| Existing financial application | Identify the software, provider, technical capabilities and available exchange interfaces. |
| Receipt exchange | Determine whether receipt images and verified information can be transferred. |
| Advance exchange | Define the exact information required for authorised payroll deductions and reconciliation. |
| Future accounting platform | Select the accounting system and define the division of responsibilities. |
| Payroll exchange | Define the approved payroll data format and reconciliation workflow. |
| Machinery integrations | Identify available manufacturer interfaces and commercially available data. |
| Fuel dispensing | Determine the digital pump's export or integration capabilities. |
| Mapping | Confirm the initial Google Maps integration method and future provider abstraction. |
| OCR | Select an appropriate processing approach with suitable privacy and verification controls. |
| External notifications | Decide which critical notifications, if any, should use external services. |
| Integration hosting | Determine how integration services will operate securely during internet outages. |
| Data retention | Define retention requirements for imported and exported documents and transaction records. |

No external integration should be implemented merely because a provider offers a technical interface.

Each integration must provide a genuine operational benefit and fit the company's security, authority and maintenance requirements.

## 18. Implementation sequence

Integrations should be introduced progressively.

1. Establish the internal integration layer and standards.
2. Investigate the existing financial and administrative application.
3. Define controlled payroll and advance information exchange.
4. Investigate future accounting platform requirements.
5. Implement the initial mapping and navigation connection.
6. Implement document capture and verified OCR where appropriate.
7. Investigate machinery and fuel-system interfaces.
8. Introduce approved external notifications if justified.
9. Test all integrations under normal and disconnected conditions.
10. Document, monitor and maintain each production integration.

## 19. Review and approval

This document establishes the initial working architecture for external integrations.

It identifies the integration principles, company authority, likely exchange requirements and technical safeguards.

It does not approve the purchase of external software, commit the company to a particular provider or authorise access to company information.

Specific integrations require investigation, business justification, technical assessment and approval before implementation.

**Document status:** Initial working draft  
**Version:** 0.1  
**Formal approval:** Pending  
**Review requirement:** Must be reviewed alongside ARC-001, INF-001, SEC-001 and SYNC-001 before implementation.

---

**End of document — INT-001**

