# UI-004 — Reports, Documents and PDF Presentation Design

**Document ID:** UI-004  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Document:** Reports, Documents and PDF Presentation Design  
**Project:** Camp Operations Manager  
**Part:** 1 of 4

# Part 1 — Common Document Standards and Visual Identity

## 1. Purpose

This document defines the presentation and formatting standards for reports, documents, generated PDFs and printable records produced by Camp Operations Manager.

The objective is to establish one consistent document identity throughout the application.

Documents generated on Linux desktop, macOS, Android and web must follow the same design principles.

The system should produce professional, readable and practical documents suitable for:

- General Management.
- Operational personnel.
- Administrative personnel.
- Suppliers and contractors, where authorised.
- Company records and archives.
- Printing and distribution.
- Future management and accounting requirements.

## 2. General document philosophy

Documents should communicate information clearly and efficiently.

They must prioritise accuracy, readability and traceability over decorative presentation.

A document should make it easy to identify:

- What it is.
- Who or what it concerns.
- The period covered.
- Its current status.
- Who prepared it.
- Who approved it, where applicable.
- When it was generated.
- Whether it is a draft or an issued document.

The same information should be presented consistently wherever possible.

## 3. Common visual identity

All generated documents must follow the visual identity established in UI-001.

The preferred palette is:

- Dark green.
- Black.
- White.
- Muted reddish accent.

Exact colour codes remain subject to final approval.

The palette should be used consistently for:

- Titles.
- Section headings.
- Table headings.
- Important status indicators.
- Warnings.
- Document identification.
- Navigation and reference elements.

Colour should remain restrained.

Documents must remain readable when printed in black and white.

Critical warnings must never rely on colour alone.

## 4. Typography

The document system should use a consistent typography standard.

The chosen fonts must:

- Be readable at ordinary print sizes.
- Support English, Pijin and Chinese.
- Render consistently across supported platforms.
- Be suitable for PDF embedding.
- Support special characters and symbols where required.

Font availability must not depend on the recipient having the same fonts installed.

Where necessary, fonts should be embedded in generated PDFs.

The system should use a consistent hierarchy for:

- Document titles.
- Main headings.
- Subheadings.
- Body text.
- Table content.
- Captions.
- Footnotes.
- Page references.

Decorative fonts should be avoided.

## 5. Page format

A4 should be the default paper format.

Documents should support both portrait and landscape orientation.

Portrait should normally be used for:

- Letters.
- General reports.
- Employee forms.
- Management summaries.
- Ordinary operational records.

Landscape may be appropriate for:

- Wide tables.
- Machinery registers.
- Detailed project schedules.
- Comparative reports.
- Large operational summaries.

The system should select an appropriate layout based on the document's content.

It should not force wide information into an unreadable portrait page.

## 6. Page margins and layout

Documents should use consistent page margins.

Margins must allow:

- Comfortable reading.
- Clear separation between content and page edges.
- Printing on ordinary office printers.
- Binding or filing where appropriate.
- Headers and footers.

Content should be aligned consistently.

Tables, headings, photographs and text blocks should follow a common grid and spacing system.

Documents should avoid unnecessary empty space while remaining visually balanced.

## 7. Document header

Generated documents should use a consistent header.

Depending on document type, it may include:

- Company name.
- Company logo, when available.
- Document title.
- Document reference.
- Relevant camp or project.
- Reporting period.
- Document status.

The header should be compact enough not to consume excessive page space.

The company logo should not be invented or replaced with an unrelated graphic.

A temporary text-based company identity may be used until an approved logo is available.

## 8. Document footer

Footers should provide useful identification and navigation information.

Where appropriate, they should include:

- Document reference.
- Page number.
- Total page count.
- Generation date.
- Version or issue reference.
- Confidentiality marking, where required.

Page numbering should use a consistent format.

For example:

`Page 2 of 8`

The footer should remain readable without competing with the main content.

## 9. Document identification

Every generated document should have a clear identity.

Depending on the document type, this may include:

- Unique document reference.
- Document title.
- Related project or camp.
- Reporting period.
- Creation date.
- Current status.
- Version number.

Document references should remain stable and unique.

A revised document should not be confused with an earlier issued version.

## 10. Document status

The system should clearly distinguish document status.

Possible statuses include:

- Draft.
- Submitted.
- Under review.
- Approved.
- Issued.
- Superseded.
- Cancelled.
- Archived.

Not every document requires every status.

The status should appear where users can easily identify it.

A draft must not look identical to an approved and issued document.

Where appropriate, draft documents should carry a visible draft marking.

## 11. Headers and section hierarchy

Documents should use a consistent heading hierarchy.

A typical structure is:

- Document title.
- Main section.
- Subsection.
- Supporting detail.

Headings should describe the content that follows.

Sections should be logically ordered.

The system should avoid inconsistent heading sizes, arbitrary colours or excessive decoration.

A reader should be able to understand the structure by scanning the headings alone.

## 12. Tables

Tables should be designed for readability.

They should use:

- Clear column headings.
- Consistent alignment.
- Appropriate column widths.
- Legible text.
- Restrained borders.
- Consistent row spacing.
- Clear units of measurement.

Numeric information should normally be aligned consistently.

Dates, quantities and monetary values should use standard formats.

Long descriptions should wrap naturally rather than being cut off.

Tables must not become unreadable simply because they contain many columns.

Where necessary, the report should use landscape orientation or split information into multiple related tables.

## 13. Photographs and illustrations

Photographs should be used where they provide useful evidence or explanation.

Examples include:

- Project progress.
- Machinery defects.
- Completed work.
- Delivery discrepancies.
- Safety incidents.
- Equipment condition.
- Site locations.

Images should retain sufficient resolution and aspect ratio.

They should not be stretched or distorted.

Where appropriate, each image should include:

- Caption.
- Related record or project.
- Date.
- Photographer or submitting user.
- Relevant location.

Photographs should be placed close to the information they support.

## 14. Captions and references

Captions should explain what a photograph, table or illustration represents.

References should identify the related record where useful.

Examples include:

- Project reference.
- Machinery identification.
- Employee Company ID.
- Delivery reference.
- Incident reference.
- Related instruction.

References should allow the reader to locate the underlying record, subject to permissions.

## 15. Consistency across platforms

The document generation system should produce the same essential layout and visual identity regardless of the platform used to create the document.

A report generated on Linux should not have a materially different appearance when generated on macOS or web.

Android-generated reports should follow the same standards.

The PDF should be the stable presentation format for issued documents.

The underlying document data should remain structured and independent of the platform used to display it.

## 16. Final principle

Documents are permanent company records and management communication tools.

Their presentation must be consistent, professional and practical.

Every document should communicate its purpose, status, origin and contents clearly.

The document system must provide one coherent visual identity across the entire application.

**End of Part 1 of 4**
# Part 2 — Report Types and Content Standards

## 17. Purpose

This section defines the main categories of reports produced by Camp Operations Manager.

Reports should present information appropriate to their intended audience and purpose.

The system should support both standardised reports and authorised customised reports.

A report must distinguish verified information from estimates, incomplete submissions and information awaiting confirmation.

## 18. General Manager reports

General Managers require reports that provide a reliable overview of company operations.

Examples include:

- Company operational overview.
- Camp operational summaries.
- Project progress.
- Workforce and attendance.
- Machinery availability.
- Inventory and purchasing.
- Deliveries and outstanding requirements.
- Safety and incident summaries.
- Management decisions and outstanding actions.
- System health and backup status.

Management reports should highlight exceptions and matters requiring attention.

They should not force management to read every individual operational entry to understand the overall situation.

Detailed records should remain accessible through references and links.

## 19. Company operational overview

The company overview report should present the current operational situation across the company.

It may include:

- Active projects.
- Suspended projects.
- Project progress.
- Important delays.
- Workforce availability.
- Machinery readiness.
- Critical stock shortages.
- Outstanding deliveries.
- Important safety matters.
- Significant management decisions.

Information should be grouped logically by camp, project or department.

Company-wide issues affecting several locations should be identified separately.

The report should show its reporting date and the freshness of its underlying information.

## 20. Camp reports

Each camp should have a clear operational summary.

The report may include:

- Camp identity.
- Reporting period.
- Active projects.
- Workforce summary.
- Attendance exceptions.
- Machinery status.
- Stock situation.
- Incoming deliveries.
- Safety and infrastructure matters.
- Outstanding management actions.

Camp reports should use the same structure so that General Managers can compare information easily.

The system should also support a combined report covering both camps.

## 21. Project reports

Project reports should provide a clear record of planned and actual progress.

They may include:

- Project identity and location.
- Project status.
- Responsible Team Leader.
- Assigned Team Clerk.
- Original plan.
- Current approved plan.
- Completed milestones.
- Work in progress.
- Outstanding work.
- Workforce and machinery.
- Material requirements.
- Delays and reasons.
- Risks and safety concerns.
- Photographs.
- Management decisions.
- Expected completion date.

Original target dates and approved revised dates must remain distinguishable.

The report should not silently replace the original plan with a later estimate.

## 22. Daily operational reports

Daily reports should provide a concise account of the work performed.

They may include:

- Date.
- Camp.
- Project or mission.
- Responsible Team Clerk.
- Work completed.
- Work in progress.
- Work not completed.
- Machinery problems.
- Workforce changes.
- Material requirements.
- Delays.
- Safety matters.
- Photographs.
- Voice reports.
- Outstanding instructions.

The system should support one consolidated daily report per mission where this is the established reporting arrangement.

Individual source reports and supporting evidence must remain available.

## 23. Workforce and attendance reports

Workforce reports should provide information appropriate to the reader.

Examples include:

- Active employee register.
- Employee allocation by camp.
- Employee allocation by project.
- Daily attendance.
- Attendance exceptions.
- Absence summaries.
- Leave records.
- Overtime summaries.
- Employment status changes.
- Qualifications and authorisations.

Payroll-related reports should distinguish approved calculations from preliminary or corrected results.

Medical information must not appear in ordinary workforce reports.

## 24. Machinery and maintenance reports

Machinery reports should provide an operational and technical overview.

They may include:

- Machinery register.
- Current machine location.
- Project assignment.
- Availability status.
- Defects.
- Repairs in progress.
- Parts required.
- Maintenance history.
- Servicing requirements.
- Operating hours, where recorded.
- Expected readiness.

Reports should identify the individual machine rather than relying only on its general type.

This is necessary because machines of the same type may have different conditions, capabilities and histories.

## 25. Inventory and warehouse reports

Inventory reports should present physical stock information.

They may include:

- Item description.
- Quantity available.
- Unit of measurement.
- Storage location.
- Minimum stock level.
- Recent receipts.
- Recent issues.
- Returns.
- Damaged goods.
- Stock discrepancies.
- Replenishment requirements.

The report must distinguish physical stock information from purchase requests and expected deliveries.

An approved purchase does not mean that goods have been received.

## 26. Purchasing and delivery reports

Purchasing reports should provide a traceable record of purchasing activity.

They may include:

- Requesting department or project.
- Requested item.
- Quantity.
- Approval status.
- Purchasing responsibility.
- Supplier.
- Purchase date.
- Expected delivery.
- Actual receipt.
- Quantity received.
- Discrepancies.
- Supporting documents.
- Final resolution.

The report should distinguish purchasing approval, purchase completion and physical receipt.

## 27. Safety and incident reports

Safety reports should present information carefully and accurately.

They may include:

- Incident or concern reference.
- Date and location.
- People involved, subject to permissions.
- Description.
- Immediate action.
- Supporting photographs.
- Voice reports.
- Investigation status.
- Corrective actions.
- Responsible persons.
- Closure status.

Reports must distinguish confirmed facts from initial reports and unverified statements.

Confidential medical details must remain restricted.

## 28. Management decisions and instructions

The system should provide reports showing important management decisions and instructions.

These may include:

- Decision reference.
- Date.
- Issuing or approving manager.
- Related project or department.
- Description.
- Reason.
- Assigned responsibility.
- Required acknowledgement.
- Current status.
- Completion or closure.

The report should preserve the history of decisions and any subsequent changes.

## 29. Financial and cost reports

The application should support operational financial and cost reports as the relevant modules become available.

Initial reports may include:

- Payroll summaries.
- Project cost estimates.
- Recorded operational expenditure.
- Machinery operating costs.
- Purchase costs.
- Camp operating costs.
- Budget estimates.
- Estimate-versus-actual comparisons where reliable data exists.

The system must distinguish estimates, commitments and verified actual costs.

Full accounting reports should only be produced when the accounting functionality and authoritative financial data are established.

The application must not present incomplete operational cost information as audited financial statements.

## 30. System administration reports

Authorised administrators should have access to technical reports.

Examples include:

- Server status.
- Database health.
- Backup status.
- Synchronisation activity.
- Device status.
- Failed synchronisation.
- Storage capacity.
- Security events.
- Application errors.
- Software version information.

These reports should be separate from ordinary operational reports.

Technical warnings should not be confused with project or machinery problems.

## 31. Standard and customised reports

The application should provide predefined reports for common company requirements.

Authorised users should also be able to create customised reports using available data.

Custom reports should allow selection of:

- Report purpose.
- Audience.
- Reporting period.
- Camp.
- Project.
- Department.
- Relevant data categories.
- Level of detail.
- Presentation format.

Customisation must remain within the user's permissions.

The system should prevent reports from combining information the user is not authorised to access.

## 32. Reporting periods

Reports should clearly identify the period covered.

Possible periods include:

- Current day.
- Previous working day.
- Fortnight.
- Month.
- Quarter.
- Year.
- Custom date range.
- Project duration.

The system should distinguish the reporting period from the date the report was generated.

Where records are entered late, the report should retain their actual event dates and identify when they were recorded.

## 33. Information quality and uncertainty

Reports must communicate the reliability of their information.

Where relevant, information should be identified as:

- Confirmed.
- Reported but unverified.
- Estimated.
- Awaiting confirmation.
- Incomplete.
- Not received.
- Offline and not yet synchronised.

Missing information must not be represented as a zero value or a positive operational status without justification.

The report should make clear when a conclusion is based on incomplete data.

## 34. Drill-down and record references

Reports should provide references to the underlying records where practical.

A General Manager reviewing a project delay should be able to locate the original report, photographs, instructions and decisions.

A machinery summary should link to the relevant machine history.

An inventory discrepancy should link to the related receipt, issue or stock count.

The PDF should include readable references even when interactive links are unavailable.

Where the report is viewed electronically, links may open the authorised record directly.

## 35. Final principle

Reports must provide useful information without distorting its meaning.

Management summaries should be concise and highlight important matters.

Detailed reports should preserve the information needed for review, investigation and historical reference.

Every report must identify its reporting period, information status and relevant source records.

**End of Part 2 of 4**
# Part 3 — PDF Generation, Pagination and Document Integrity

## 36. Purpose

This section defines the technical and presentation requirements for generating reliable PDF documents.

PDF output must be consistent, readable and suitable for both electronic distribution and printing.

The system should use a common document generation framework rather than implementing separate PDF formatting logic in each module.

## 37. Common PDF generation framework

All modules should use the same underlying PDF generation service and shared presentation components.

This should provide consistent:

- Page dimensions.
- Margins.
- Headers and footers.
- Typography.
- Colours.
- Tables.
- Captions.
- Page numbering.
- Document references.
- Status markings.
- Image handling.

Individual reports may use different layouts where appropriate, but they must retain the same document identity.

Changes to shared PDF components should be reflected consistently across all report types.

## 38. Pagination

Pagination must be handled intelligently.

The system must avoid:

- Text extending beyond page boundaries.
- Overlapping elements.
- Cut-off table rows.
- Photographs split incorrectly.
- Headings separated from their content.
- Empty or nearly empty pages without justification.
- Unnecessary large blank areas.
- Footers covering document content.

A heading should normally remain with at least some of the content that follows it.

Tables should continue onto subsequent pages in a readable manner.

Where a table spans several pages, its column headings should normally repeat.

## 39. Page breaks

The document engine should manage page breaks according to the content.

Important sections may begin on a new page where this improves readability.

The system should avoid forcing every small section onto a separate page.

Long reports should flow naturally.

Page breaks should not split a short explanatory paragraph or leave an isolated heading at the bottom of a page.

Where a page break is necessary to preserve a photograph, table or signature area, the engine should handle it deliberately.

## 40. Tables across pages

Large tables require special handling.

The system should:

- Repeat column headings on new pages.
- Keep related rows together where practical.
- Maintain consistent column widths.
- Preserve row readability.
- Avoid splitting a row across pages where this would make it difficult to understand.
- Repeat important identification information where needed.

Wide tables should use landscape orientation when appropriate.

If a table remains too wide, the report should use a more suitable layout rather than shrinking text to an unreadable size.

## 41. Photographs in PDF documents

Photographs should be presented at an appropriate size and resolution.

The system should preserve aspect ratios.

Images must not be stretched, distorted or cropped in ways that remove important evidence.

Photographs should be placed near their descriptions and relevant records.

The document engine should support:

- Single large photographs.
- Multiple photographs in a structured layout.
- Before-and-after comparisons.
- Captions.
- Image references.
- Date and location information where available.

Photographs should not unexpectedly separate from their captions.

Where several photographs are attached to a record, the report should preserve their original order or another clearly identified ordering.

## 42. Multilingual PDF output

PDF generation must support English, Pijin and Chinese text.

The selected fonts must contain the required characters or provide suitable fallback support.

Chinese characters must render correctly.

Text must not appear as empty boxes, missing symbols or substituted characters.

The system should handle mixed-language documents without breaking alignment or pagination.

Translations should remain identifiable as translations and should not replace the original source text.

## 43. Long text and voice-derived content

Operational reports may contain long explanations, transcriptions and translated text.

The PDF engine must handle long text without clipping or overlap.

Paragraphs should wrap naturally.

Where a transcription is uncertain, the report should preserve that uncertainty.

Original audio may be referenced through its record identifier or an authorised attachment link.

A PDF should not imply that a transcription has been verified when it has not.

## 44. Document metadata

Generated PDFs should contain appropriate document metadata.

Where applicable, this should include:

- Document title.
- Company identity.
- Document reference.
- Creation date.
- Author or generating user.
- Reporting period.
- Version.
- Status.

The metadata should correspond to the visible document information.

Confidential information should not be unnecessarily exposed through metadata.

## 45. PDF accessibility

Documents should remain usable by people with different needs and devices.

Where supported by the PDF generation technology, the system should provide:

- Searchable text.
- Proper text encoding.
- Logical reading order.
- Document titles.
- Meaningful headings.
- Table structures.
- Alternative descriptions for important images.
- Sufficient contrast.

Scanned or image-only documents should not be the default for reports generated by the application.

Text should remain selectable and searchable.

## 46. Digital links and references

Where a PDF is intended for electronic use, it may contain links to:

- Related project records.
- Machinery records.
- Employee records, where authorised.
- Supporting documents.
- Photographs.
- Other reports.

Links must not bypass the application's authentication or permissions.

A user opening a link must still have permission to access the underlying record.

Printed documents should retain meaningful reference numbers even when links are unavailable.

## 47. Document versioning

Documents that are revised must retain a clear version history.

The system should identify:

- Original version.
- Revised versions.
- Revision date.
- Person responsible.
- Reason for revision.
- Approval status.

An issued PDF must remain identifiable as the version originally distributed.

Generating a revised report must not silently alter an earlier issued document.

Where a new version supersedes an earlier one, this should be clearly stated.

## 48. Issued document integrity

Once a document has been formally issued, its content should remain fixed.

A later change to the underlying operational data must not silently modify the issued PDF.

A revised document should be generated as a new version with its own reference or revision identification.

The system should retain:

- The issued PDF.
- Its generation date.
- Its version.
- Its approval information.
- Its distribution history, where available.

This is particularly important for management decisions, approved reports and financial records.

## 49. Printing

Generated documents should print correctly on ordinary office printers.

The system should consider:

- A4 paper.
- Portrait and landscape layouts.
- Printer-safe margins.
- Black-and-white printing.
- Readable font sizes.
- Image resolution.
- Page numbering.

Documents must not depend on full-colour printing to communicate important information.

The system should provide a print preview where supported.

## 50. Electronic distribution

PDF documents may be distributed electronically through authorised channels.

The application should preserve the issued document as the authoritative version.

Where documents are shared externally, the user must be able to review the content and recipient before distribution.

Sensitive information must be excluded or redacted where the recipient is not authorised to receive it.

Distribution actions should be recorded where appropriate.

## 51. PDF storage and retrieval

Generated PDFs should be stored in the document and records management system defined in DM-014.

They should be linked to their relevant records.

Examples include:

- Project reports linked to projects.
- Machinery reports linked to machine records.
- Purchase documents linked to purchasing records.
- Employee documents linked to authorised employee records.
- Management reports linked to their reporting periods.

The system should support searching and retrieval using document references, titles, dates and relevant record identifiers.

## 52. PDF testing

PDF output must be tested on supported platforms and with realistic data.

Testing should include:

- Short reports.
- Long reports.
- Wide tables.
- Large photographs.
- Multiple attachments.
- Chinese and mixed-language text.
- Long voice transcriptions.
- Multiple-page documents.
- Black-and-white printing.
- Electronic viewing on desktop and mobile.

The test process must identify:

- Overlapping text.
- Missing characters.
- Distorted images.
- Incorrect page breaks.
- Empty pages.
- Clipped content.
- Broken links.
- Missing metadata.
- Unreadable tables.

Actual generated PDFs must be inspected visually.

A document should not be accepted merely because the PDF file was successfully created.

## 53. Final principle

A generated PDF is a company document, not simply a screen capture of an application page.

It must remain accurate, readable and consistent regardless of its length, language, content or originating device.

The PDF generation framework must protect document integrity while providing reliable pagination, printing and electronic distribution.

**End of Part 3 of 4**

# Part 4 — Document Workflows, Security and Implementation

## 54. Purpose

This section defines how documents are created, reviewed, approved, issued, distributed and retained.

Document generation must be integrated with the operational workflows of Camp Operations Manager.

The system should ensure that important documents have a clear origin, status and history.

## 55. Document creation workflow

The document creation process should normally follow these stages where applicable:

1. Select the report or document type.
2. Select the relevant project, camp, department or reporting period.
3. Select the information to include.
4. Apply the appropriate access and presentation rules.
5. Generate a preview.
6. Review the content.
7. Correct or adjust the report where authorised.
8. Submit for approval where required.
9. Issue the final document.
10. Store the issued version.

Not every document requires every stage.

Simple operational reports should not be burdened with unnecessary approval procedures.

## 56. Preview and review

Users should be able to preview important documents before issuing them.

The preview should represent the final PDF as accurately as possible.

Users should be able to check:

- Correct information.
- Reporting period.
- Document references.
- Page layout.
- Tables.
- Photographs.
- Translations.
- Status markings.
- Confidentiality.
- Recipients, where applicable.

If an error is identified, the document should be corrected and regenerated before issue.

The system should not treat an unreviewed draft as an approved document.

## 57. Approval requirements

Approval requirements must depend on the type and importance of the document.

Examples include:

- Ordinary daily reports may require submission but not formal approval.
- Significant project reports may require General Manager review.
- Financial reports may require authorised management or accountant review.
- Formal management decisions require the appropriate approval.
- External documents may require approval before distribution.

Approval authority must follow the permissions and business rules defined elsewhere in the project.

The system must not assume that the person generating a document is authorised to approve it.

## 58. Document issue

Once approved and issued, a document should receive a clear issue identity.

The issued record should preserve:

- Document reference.
- Version.
- Issue date.
- Issuing user.
- Approving user, where applicable.
- Document status.
- Final PDF.
- Relevant reporting period.

The system should distinguish between a generated draft and a formally issued document.

An issued document must not be silently replaced by a later draft.

## 59. Document distribution

The application should support authorised document distribution.

Depending on the document and available integrations, distribution may include:

- Internal application access.
- Downloaded PDF.
- Email.
- Approved messaging channels.
- Printed copies.
- Other authorised delivery methods.

The system should record distribution information where appropriate.

For important documents, the record may include:

- Recipient.
- Distribution method.
- Date and time.
- Version distributed.
- Person responsible.
- Acknowledgement, where required.

Distribution must respect confidentiality and access permissions.

## 60. External documents

Some documents are intended for suppliers, contractors, service providers or other external parties.

Examples include:

- Purchase requests.
- Delivery confirmations.
- Supplier correspondence.
- Contractor reports.
- Formal company letters.
- Approved project documentation.

External documents should use an appropriate presentation format.

Internal comments, confidential employee information and management-only notes must not be included accidentally.

The user should be able to review the final content and intended recipient before release.

## 61. Document access and confidentiality

Access to documents must follow the permissions framework.

The system should consider permissions at several levels:

- Document type.
- Related operational record.
- Confidentiality level.
- User role.
- Project or department assignment.
- Specific authorisation.

A user who can view a project record must not automatically receive access to every confidential document linked to it.

Medical, payroll, personal and sensitive financial documents require additional restrictions.

Document links must not bypass authentication.

## 62. Redaction and restricted information

Where a document is intended for a wider audience, restricted information may need to be excluded or redacted.

The application should support authorised preparation of a redacted version.

Redaction must permanently remove the restricted content from the distributed PDF.

Simply placing a coloured rectangle over sensitive text is not sufficient.

The original document should remain protected and available to authorised personnel.

The system should identify the redacted version and preserve its relationship to the original.

## 63. Document storage and archiving

Documents must be stored within the company's controlled document and records management system.

The storage structure should support:

- Document classification.
- Search and retrieval.
- Related record references.
- Version history.
- Access permissions.
- Retention rules.
- Archiving.
- Backup and recovery.

Documents should not depend on an individual user's computer or personal cloud account for long-term availability.

The company must retain control of its documents and associated storage.

## 64. Retention and disposal

Document retention requirements should depend on document type and applicable legal or company requirements.

Examples include:

- Employee records.
- Payroll records.
- Safety incidents.
- Purchase records.
- Financial documents.
- Project history.
- Machinery maintenance history.
- Management decisions.
- General operational reports.

The system should support configurable retention policies.

Documents subject to legal, contractual or management holds must not be automatically deleted.

Any authorised disposal should be traceable.

Specific retention periods remain subject to legal and professional review where necessary.

## 65. Backup and recovery

Generated documents and their underlying records must be included in the company's backup strategy.

This includes:

- Issued PDFs.
- Supporting photographs.
- Scanned documents.
- Voice recordings.
- Attachments.
- Document metadata.
- Version history.

Backup procedures must protect document integrity.

Recovery testing should confirm that documents can be retrieved and opened after restoration.

The system should identify backup failures and other problems that threaten company records.

## 66. Document search

Authorised users should be able to search for documents using relevant criteria.

Examples include:

- Document reference.
- Title.
- Document type.
- Date.
- Reporting period.
- Camp.
- Project.
- Employee or machine reference, where authorised.
- Status.
- Creator.
- Approver.

Search results must respect access permissions.

The system should distinguish between current issued documents, drafts, superseded versions and archived records.

## 67. Cross-platform consistency

The document generation service should operate consistently across supported platforms.

The same report should have the same essential presentation regardless of whether it was generated from:

- Linux desktop.
- macOS desktop.
- Android.
- Web.

The application should avoid separate document-generation implementations for each platform.

Shared templates and rendering components should be maintained centrally.

The PDF should remain stable when opened on different operating systems and devices.

## 68. Implementation sequence

Document and reporting functionality should be developed progressively.

Suggested sequence:

1. Common document templates and visual identity.
2. PDF generation framework.
3. Headers, footers and page numbering.
4. Tables, photographs and attachments.
5. Standard operational reports.
6. Management and project reports.
7. Review and approval workflows.
8. Document versioning and issue controls.
9. Document storage and search.
10. Access control and redaction.
11. Electronic distribution.
12. Archiving, backup and recovery.
13. Cross-platform testing and refinement.

The PDF framework should be established early and reused by every module.

## 69. Testing and acceptance

Document functionality must be tested using realistic company information and fictitious development records where appropriate.

Testing should include:

- All common report types.
- Long and short documents.
- Multiple languages.
- Large tables.
- Photographs.
- Voice-derived content.
- Confidential documents.
- Redacted documents.
- Approval workflows.
- Document revisions.
- External distribution.
- Search and retrieval.
- Printing.
- Backup and restoration.

The actual output must be inspected visually.

Acceptance should confirm that:

- Layout is consistent.
- Text is readable.
- Tables remain usable.
- Photographs retain their proportions.
- Pagination is correct.
- No content overlaps or disappears.
- Chinese and other supported characters render correctly.
- Issued documents remain unchanged.
- Permissions and confidentiality are respected.

## 70. Relationship with other project documents

This document must be implemented consistently with:

- UI-001 — User Interface, Dashboards and Navigation Design.
- UI-002 — Dashboard Layout Specifications.
- UI-003 — Forms and Data Entry Design.
- ARC-001 — Architecture Overview.
- SEC-001 — Security and Access Architecture.
- SYNC-001 — Offline and Synchronisation Architecture.
- DM-010 — Communications, Instructions and Reporting Data Model.
- DM-014 — Documents, Attachments and Records Management Data Model.
- DM-015 — Notifications, Alerts and Event Management Data Model.
- DM-016 — User Accounts, Roles and Permissions Data Model.
- DM-017 — System Configuration, Reference Data and Business Rules Data Model.
- DM-025 — Legal, Regulatory, Permits and Contractual Obligations Data Model.

Any unresolved conflict or additional requirement should be recorded for review.

## 71. Final design principles

Reports and documents are part of the company's permanent operational and management records.

They must be accurate, traceable, secure and professionally presented.

The document system must provide consistent output across platforms, preserve issued versions and support reliable long-term storage.

PDF generation must be treated as a shared company-wide service rather than an isolated feature of individual modules.

**End of UI-004 — Reports, Documents and PDF Presentation Design.**
