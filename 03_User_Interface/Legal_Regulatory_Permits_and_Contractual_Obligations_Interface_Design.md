# UI-022 — Legal, Regulatory, Permits and Contractual Obligations Interface Design

**Document ID:** UI-022  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Document type:** User Interface Design Specification  
**Scope:** Legal and regulatory obligations, permits, licences, approvals, contracts, deadlines, compliance monitoring and supporting records.

# Part 1 — Legal and Regulatory Dashboard, Registers and Obligation Records

## 1. Purpose

This document defines the user interface requirements for managing the company's legal, regulatory, permit and contractual obligations.

The interface should help authorised management personnel identify obligations, monitor their status, maintain supporting documentation and ensure that important deadlines are not overlooked.

It should provide a practical overview of the company's obligations without attempting to replace professional legal advice, regulatory authorities or specialist compliance services.

## 2. Design principles

The interface should follow these principles:

- Every obligation should have a clearly identifiable record.
- Obligations should be linked to the relevant company activity, project, site or asset.
- Responsible persons and deadlines should be visible.
- Supporting documents should remain accessible.
- Changes and decisions must be traceable.
- Expired, suspended or uncertain permissions must not appear valid.
- The system should distinguish verified information from assumptions.
- Compliance information should be accessible only to authorised users.
- Historical records must be preserved.
- The interface should minimise duplicated data and administrative effort.

The system should help management understand what requires attention and why.

## 3. Main interface structure

The Legal and Regulatory section should provide the following areas:

1. Legal and Regulatory Dashboard.
2. Obligation Register.
3. Permits and Licences.
4. Regulatory Approvals.
5. Contracts and Agreements.
6. Renewal and Expiry Monitoring.
7. Compliance Assessments.
8. Supporting Documents.
9. Regulatory Correspondence.
10. Assigned Actions and Responsibilities.
11. Historical Records.
12. Management Reports.

These areas should use the shared records defined in DM-025 and related data model documents.

## 4. Legal and regulatory dashboard

The dashboard should provide a company-wide overview of important obligations.

It should display:

- Active permits and licences.
- Upcoming expiry dates.
- Renewal applications in progress.
- Obligations requiring management attention.
- Overdue compliance actions.
- Outstanding regulatory submissions.
- Contracts approaching expiry.
- Missing or incomplete supporting documentation.
- Suspended, restricted or disputed permissions.
- Recent changes to important obligations.

The dashboard should allow authorised users to filter by:

- Company.
- Camp or site.
- Project.
- Department.
- Obligation category.
- Responsible person.
- Status.
- Priority.
- Expiry or deadline period.

Critical or overdue matters should remain visible until properly addressed.

## 5. Obligation status and priority

The interface should distinguish the legal or administrative status of an obligation from its management priority.

Suggested statuses include:

- Identified.
- Under review.
- Active.
- Application in progress.
- Renewal pending.
- Suspended.
- Expired.
- Replaced.
- Closed.
- Disputed.

Suggested management priorities:

- Critical.
- High.
- Normal.
- Low.

An expired permit must not be displayed as active merely because a renewal application has been submitted.

The interface should show both the existing permission's status and the separate status of any renewal process.

## 6. Obligation register

The system should provide a central searchable register of company obligations.

Records may include:

- Legal obligations.
- Regulatory requirements.
- Environmental obligations.
- Operating permits.
- Licences and certifications.
- Government approvals.
- Contractual commitments.
- Reporting requirements.
- Insurance obligations.
- Other formal obligations identified by management or professional advisers.

Each record should have a unique reference and a clear description.

The register should distinguish obligations applying to the company as a whole from those applying to a particular project, site, activity, asset or person.

## 7. Obligation record details

An obligation record should include, where applicable:

- Record reference.
- Obligation title.
- Category.
- Description.
- Source or issuing authority.
- Relevant legislation, regulation or contract reference.
- Applicable company activity.
- Relevant camp, site or project.
- Effective date.
- Review date.
- Expiry date, where applicable.
- Responsible person.
- Supporting documents.
- Current status.
- Related obligations.
- Management notes.

Not every obligation will have an expiry date.

The interface should not require irrelevant fields simply to complete a record.

## 8. Source and verification

The system should identify the source of important legal and regulatory information.

Sources may include:

- Official government documents.
- Regulatory authority correspondence.
- Issued permits and licences.
- Signed contracts.
- Professional legal advice.
- Formal company decisions.
- Other verified documents.

Each record should indicate whether its information is:

- Verified against an official source.
- Supported by an issued document.
- Based on professional advice.
- Reported but not yet verified.
- Under review.

The system should preserve the supporting evidence and identify who reviewed or verified the information.

It must not automatically interpret uncertain information as a confirmed legal requirement.

## 9. Permits and licences register

The interface should provide a dedicated view of permits and licences.

Examples may include:

- Operating permits.
- Environmental permits.
- Land-use approvals.
- Vehicle and machinery-related licences.
- Business licences.
- Professional or technical licences.
- Other permissions required for company activities.

Each permit or licence should be linked to its underlying obligation record.

The record should display:

- Permit or licence reference.
- Type.
- Issuing authority.
- Holder.
- Relevant activity or asset.
- Applicable location.
- Issue date.
- Effective date.
- Expiry date.
- Conditions and restrictions.
- Current status.
- Supporting document.
- Responsible person.

The interface should make restrictions and special conditions easy to identify.

## 10. Permit conditions and restrictions

The system should allow authorised users to record conditions attached to a permit or approval.

Each condition may include:

- Condition reference.
- Description.
- Relevant permit.
- Responsible person.
- Required activity.
- Monitoring or reporting requirement.
- Deadline or frequency.
- Supporting evidence.
- Current status.

Conditions should be linked to the relevant obligation rather than copied into unrelated records.

Where a condition requires an operational action, the system should allow an appropriate task or corrective action to be linked to it.

## 11. Regulatory authorities and issuing organisations

The system should maintain reusable records of relevant authorities and issuing organisations.

Information may include:

- Organisation name.
- Authority or organisation type.
- Official contact details.
- Address.
- Website.
- Relevant department.
- Contact person, where known.
- Correspondence history.
- Related permits and obligations.

These records should be maintained centrally and reused across the system.

The interface should not create duplicate organisation records for the same authority.

## 12. Acceptance criteria

Part 1 will be considered ready for formal review when:

- The dashboard provides a clear overview of company obligations.
- Users can search and filter the obligation register.
- Obligations can be linked to the appropriate company activity, site or project.
- Each record has a unique reference and responsible person.
- Sources and verification status are visible.
- Permits and licences can be recorded and monitored.
- Permit conditions and restrictions are accessible.
- Expired and suspended permissions are clearly distinguished.
- Regulatory authorities can be maintained as reusable records.
- Supporting documents can be accessed from the relevant records.
- Historical information remains preserved.
- Access follows the central security and permission architecture.

**End of Part 1 of 4.**
# Part 2 — Contracts, Renewals, Deadlines and Compliance Monitoring

## 13. Purpose

This section defines the interface requirements for managing contracts, agreements, renewals, deadlines and ongoing compliance activities.

The interface should help management track commitments and identify matters requiring action before they become operational or legal problems.

## 14. Contracts and agreements register

The system should provide a searchable register of company contracts and formal agreements.

Examples include:

- Supplier agreements.
- Service contracts.
- Equipment hire agreements.
- Maintenance agreements.
- Transport and logistics contracts.
- Insurance policies.
- Land or property agreements.
- Employment-related agreements.
- Specialist contractor agreements.
- Communications and infrastructure services.
- Other formal commercial arrangements.

The interface should distinguish signed agreements from quotations, proposals, draft contracts and informal correspondence.

## 15. Contract record details

A contract record should include, where applicable:

- Contract reference.
- Contract title.
- Contract category.
- Parties involved.
- Responsible company representative.
- Effective date.
- Commencement date.
- Expiry date.
- Renewal or termination provisions.
- Financial terms or reference to the relevant financial record.
- Scope of work or services.
- Relevant projects, sites or departments.
- Supporting documents.
- Current status.
- Important conditions.
- Related correspondence.

The system should allow one contract to relate to multiple projects or locations where appropriate.

Contract information should reuse existing supplier, employee, contractor, project and financial records rather than create competing identities.

## 16. Contract status

Suggested contract statuses include:

- Draft.
- Under review.
- Awaiting approval.
- Approved.
- Signed.
- Active.
- Suspended.
- Expired.
- Terminated.
- Completed.
- Disputed.

The interface should distinguish internal approval from signature by the relevant parties.

A contract must not be shown as signed simply because management approved its draft.

The system should preserve the date and identity of relevant approvals and signatures where recorded.

## 17. Contract obligations and milestones

The interface should allow authorised users to identify important commitments within a contract.

Examples include:

- Delivery obligations.
- Service dates.
- Inspection requirements.
- Payment milestones.
- Reporting obligations.
- Performance requirements.
- Insurance requirements.
- Renewal notices.
- Termination notice periods.
- Other contractual deadlines.

Each commitment should be linked to its source contract.

Where a commitment requires operational work, it should be possible to link it to an existing task, project, delivery, maintenance or financial record.

The system should not create duplicate operational transactions merely to monitor contractual commitments.

## 18. Renewal and expiry monitoring

The system should monitor dates associated with permits, licences, contracts and other obligations.

The interface should provide configurable warning periods.

Examples may include:

- Upcoming expiry.
- Renewal preparation required.
- Application submitted.
- Awaiting authority response.
- Renewal approved.
- Renewal refused.
- Expired without renewal.

The warning period should be configurable according to the type of obligation and the time required to prepare an application.

A renewal reminder should identify:

- Relevant record.
- Expiry or renewal date.
- Responsible person.
- Required preparation.
- Current application status.
- Supporting documents.
- Next action.

The system should not assume that every permit or contract can be renewed automatically.

## 19. Deadline management

The interface should provide a central view of upcoming and overdue obligations.

Deadlines may relate to:

- Regulatory submissions.
- Permit conditions.
- Licence renewals.
- Contractual notices.
- Insurance renewals.
- Required inspections.
- Periodic reports.
- Other formal commitments.

Each deadline should identify its source obligation and responsible person.

The system should distinguish:

- Fixed statutory or contractual dates.
- Internally planned target dates.
- Proposed revised dates.
- Dates awaiting confirmation.

Changing an internal target date must not alter a legal or contractual deadline.

## 20. Recurring obligations

Some obligations require repeated action.

Examples include:

- Monthly or quarterly reports.
- Periodic inspections.
- Licence renewals.
- Scheduled testing.
- Insurance reviews.
- Contractual performance reporting.

The interface should support recurring schedules.

Each occurrence should generate its own record or action history.

Completing one occurrence must not automatically mark future occurrences as complete.

The system should preserve missed, completed and outstanding occurrences.

## 21. Compliance assessment

Authorised personnel should be able to assess whether an obligation is being met.

An assessment may include:

- Obligation reference.
- Assessment date.
- Assessor.
- Requirement being assessed.
- Evidence reviewed.
- Assessment result.
- Identified gap.
- Required action.
- Review date.

Suggested assessment results include:

- Compliant.
- Partially compliant.
- Non-compliant.
- Not assessed.
- Not applicable.
- Unable to determine.

The system should allow the assessor to explain the result.

An obligation must not be marked compliant simply because no problem has been reported.

## 22. Compliance evidence

The interface should allow supporting evidence to be attached to an assessment.

Examples include:

- Official correspondence.
- Inspection reports.
- Certificates.
- Photographs.
- Test results.
- Signed documents.
- Submission receipts.
- Other supporting records.

Each evidence item should retain its original document, date, source and relevant record reference.

Where evidence is incomplete or awaiting verification, the interface should show that status clearly.

## 23. Compliance gaps and corrective actions

When an assessment identifies a gap, the system should allow a corrective action to be created or linked.

The action should identify:

- Related obligation.
- Identified gap.
- Required response.
- Responsible person.
- Priority.
- Target date.
- Supporting evidence.
- Current status.
- Verification requirements.

The interface should reuse the shared corrective action workflow rather than create a separate action-management system.

A completed corrective action does not automatically establish legal compliance. An authorised person must review the evidence and update the assessment.

## 24. Contract performance monitoring

Where appropriate, the system should support recording contract performance issues.

Examples include:

- Missed delivery commitments.
- Incomplete work.
- Service interruptions.
- Quality problems.
- Failure to provide required documentation.
- Disputed quantities.
- Outstanding contractual obligations.

Records should link to the relevant contract, supplier, contractor, delivery, project or service activity.

The system should distinguish documented facts from opinions or unresolved disputes.

## 25. Contract variations and amendments

The interface should support recording changes to signed contracts.

A variation record should include:

- Original contract reference.
- Variation reference.
- Description of change.
- Reason.
- Date proposed.
- Parties involved.
- Approval status.
- Effective date.
- Supporting documents.
- Impact on scope, deadlines or financial terms.

The original contract must remain preserved.

An approved variation should be linked to the original contract and should not silently overwrite its terms.

## 26. Acceptance criteria

Part 2 will be considered ready for formal review when:

- Contracts and agreements can be registered and searched.
- Draft, approved and signed agreements are distinguishable.
- Contract parties and responsibilities are identifiable.
- Important contractual commitments can be monitored.
- Permit and contract expiry warnings are configurable.
- Fixed legal deadlines remain separate from internal target dates.
- Recurring obligations generate separate occurrences.
- Compliance assessments can be recorded.
- Evidence can be attached and reviewed.
- Compliance gaps can generate corrective actions.
- Contract performance issues can be documented.
- Contract variations preserve the original agreement and history.
- Related records are linked rather than duplicated.

**End of Part 2 of 4.**
# Part 3 — Regulatory Correspondence, Approvals and Management Responsibilities

## 27. Purpose

This section defines the interface requirements for managing communications with regulatory authorities, formal approvals, legal reviews and management responsibilities.

The system should ensure that important communications and decisions are preserved and linked to the relevant obligations.

## 28. Regulatory correspondence register

The system should provide a searchable register of formal correspondence relating to legal, regulatory and contractual matters.

Correspondence may include:

- Letters from government authorities.
- Permit applications.
- Approval notifications.
- Renewal applications.
- Inspection notices.
- Compliance requests.
- Regulatory instructions.
- Formal warnings.
- Requests for additional information.
- Company submissions.
- Legal advice.
- Contractual notices.
- Other important formal communications.

Each correspondence record should include:

- Correspondence reference.
- Date received or sent.
- Sender or recipient.
- Organisation.
- Subject.
- Related obligation, permit or contract.
- Responsible company representative.
- Summary.
- Response deadline, where applicable.
- Supporting documents.
- Current status.

The original correspondence should be retained.

## 29. Incoming correspondence

Authorised users should be able to register incoming correspondence.

The interface should allow:

- Scanning or photographing paper documents.
- Attaching electronic documents.
- Recording the date received.
- Identifying the issuing authority.
- Linking the document to an existing obligation.
- Recording required responses.
- Assigning responsibility.
- Flagging urgent deadlines.

A document that appears to impose a new requirement should be flagged for review.

The system must not automatically treat every incoming letter as a confirmed legal obligation without appropriate assessment.

## 30. Outgoing correspondence and submissions

The interface should support preparing and tracking outgoing formal correspondence.

A record may include:

- Recipient.
- Issuing authority or organisation.
- Related obligation.
- Subject.
- Draft document.
- Prepared by.
- Reviewed by.
- Approved by.
- Date approved.
- Date sent.
- Delivery or submission evidence.
- Authority reference.
- Response expected.

The system should distinguish a draft from an approved document and an approved document from one actually submitted.

Only authorised personnel should be able to approve formal submissions.

## 31. Regulatory application tracking

The system should provide a clear workflow for permit and licence applications.

Suggested stages include:

1. Requirement identified.
2. Application preparation.
3. Internal review.
4. Management approval.
5. Application submitted.
6. Authority review.
7. Additional information requested.
8. Decision received.
9. Approved, refused or withdrawn.

Each stage should retain its date and relevant supporting records.

The interface should allow the responsible person to record delays and requests for additional information.

An application must not be treated as an issued permit until formal approval has been received and recorded.

## 32. Legal and specialist review

Some matters require advice from a qualified lawyer, accountant, engineer, environmental specialist or other professional.

The system should allow authorised management to record:

- Reason for referral.
- Specialist or firm engaged.
- Date referred.
- Documents provided.
- Advice received.
- Recommendations.
- Follow-up actions.
- Review status.

Access to privileged or confidential legal advice should be restricted.

The interface should clearly distinguish internal management notes from confidential professional advice.

The system must not automatically distribute confidential legal documents to ordinary project or operational users.

## 33. Management review and decisions

The interface should support recording management decisions concerning important obligations.

Examples include:

- Whether to apply for a permit.
- Whether to renew an agreement.
- Whether to suspend an activity.
- Whether to accept contractual changes.
- Whether to seek professional advice.
- Whether to respond to an authority.
- Whether further investigation is required.

A decision record should include:

- Decision reference.
- Subject.
- Related obligation or contract.
- Background information.
- Options considered, where recorded.
- Decision.
- Decision-maker.
- Date.
- Conditions.
- Assigned follow-up actions.

The decision history should remain accessible.

A management decision must not be presented as proof that a regulatory authority has approved an activity.

## 34. Responsibilities and delegation

The interface should identify the person responsible for each obligation and associated action.

Responsibilities may include:

- Monitoring an expiry date.
- Preparing an application.
- Gathering evidence.
- Arranging an inspection.
- Reviewing a contract.
- Preparing a submission.
- Obtaining specialist advice.
- Following up with an authority.

Each obligation should have a clearly identifiable accountable owner.

Contributors may assist, but responsibility should not become ambiguous.

Only authorised management should change accountability for significant company-wide obligations.

Delegation should be recorded with the date, assigning person and new responsible person.

## 35. Escalation and overdue obligations

The system should escalate important matters when deadlines are approaching or have passed.

Escalation may be required when:

- A critical permit is approaching expiry.
- A mandatory submission is overdue.
- A renewal application has not been prepared.
- An authority has requested additional information.
- A contract notice deadline is approaching.
- A compliance gap remains unresolved.
- A responsible person has not acknowledged an assigned action.

Both General Managers should have visibility of critical company-wide matters.

The interface should show the reason for escalation and the history of previous notifications.

An alert should remain active until the underlying issue is appropriately addressed.

## 36. Restricted and confidential records

Some legal, regulatory and contractual records may contain confidential or commercially sensitive information.

The system should support access restrictions for:

- Confidential legal advice.
- Employment-related legal matters.
- Contract negotiations.
- Commercially sensitive terms.
- Disputes and claims.
- Personal or financial information.
- Other records restricted by management.

The interface should not reveal restricted document contents through dashboard previews, search snippets or notifications to unauthorised users.

Users without access may be shown that a restricted matter exists only where their role requires that awareness.

Access and significant changes should be audited.

## 37. Notifications and acknowledgement

The system should support notifications for:

- New obligations assigned to a user.
- Upcoming permit expiries.
- Contract renewal deadlines.
- Regulatory correspondence requiring a response.
- Applications requiring review.
- Management decisions requiring action.
- Overdue compliance tasks.
- Critical changes in obligation status.

Where acknowledgement is required, the system should distinguish:

- Notification sent.
- Device received.
- User viewed.
- User acknowledged.
- Action started.
- Action completed.

Delivery alone must not be treated as acknowledgement.

## 38. Acceptance criteria

Part 3 will be considered ready for formal review when:

- Incoming and outgoing regulatory correspondence can be registered.
- Original correspondence is preserved.
- Permit applications can be tracked through their stages.
- Applications are distinguished from issued approvals.
- Professional advice can be recorded with appropriate access restrictions.
- Management decisions are linked to the relevant obligations.
- Every important obligation has clear accountability.
- Delegation and reassignment are traceable.
- Overdue and approaching deadlines can be escalated.
- Confidential records are protected from unauthorised access.
- Notifications and acknowledgements have distinct statuses.
- Regulatory and management histories remain complete and auditable.

**End of Part 3 of 4.**
# Part 4 — Reporting, Security, Offline Operation and Acceptance

## 39. User experience and interface consistency

The Legal and Regulatory interface should follow the common visual and interaction standards established for Camp Operations Manager.

It should provide:

- Clear navigation.
- Consistent page layouts.
- Readable obligation and contract records.
- Prominent expiry and deadline indicators.
- Simple forms with sensible defaults.
- Consistent date and status presentation.
- Practical search and filtering.
- Clear confirmation before important changes.
- Responsive layouts for desktop, tablet and mobile devices.

The interface should avoid unnecessary legal terminology where a plain-language explanation is sufficient.

However, official titles, legal references and contractual wording must be preserved accurately.

## 40. Search and document retrieval

Authorised users should be able to search for records by:

- Obligation reference.
- Permit or licence number.
- Contract reference.
- Authority or organisation.
- Project or site.
- Responsible person.
- Document title.
- Date range.
- Expiry date.
- Status.
- Category.

Search results must respect access permissions.

Restricted documents must not expose confidential contents through search previews.

The interface should provide direct links between related obligations, permits, contracts, correspondence, decisions, actions and supporting documents.

## 41. Reporting and management summaries

The system should provide reports suitable for management review.

Possible reports include:

- Company obligation register.
- Active permits and licences.
- Upcoming expiry dates.
- Renewal applications.
- Overdue regulatory submissions.
- Contract expiry and renewal schedule.
- Compliance assessment results.
- Outstanding compliance gaps.
- Corrective actions.
- Regulatory correspondence history.
- Obligations by camp, project or department.
- Confidential management reports where authorised.

Reports should allow filtering by reporting period, location, category, responsible person and status.

The system should distinguish verified information from information awaiting review.

## 42. PDF presentation and document output

Reports and exported documents should follow the shared PDF presentation standards established for Camp Operations Manager.

Where appropriate, outputs should include:

- Company and report title.
- Report reference.
- Reporting period.
- Generation date.
- Prepared by.
- Approval details.
- Relevant obligation references.
- Status and deadline information.
- Supporting documents or references.
- Page numbers.

Official documents should retain their original appearance and content when stored.

An exported report must not be confused with an original permit, licence, contract or official authority document.

Issued management reports should preserve their version and distribution history.

## 43. Offline operation and synchronisation

The interface should support access to relevant records when internet connectivity is unavailable.

Authorised users should be able to:

- View locally available obligation records.
- Review permits and contracts stored on the device.
- Prepare draft correspondence.
- Record follow-up actions.
- Update assigned tasks.
- Attach photographs or supporting documents.
- Queue changes for later synchronisation.

The interface should clearly identify whether a record is:

- Available locally.
- Awaiting synchronisation.
- Successfully synchronised.
- Affected by a synchronisation problem.
- Awaiting management review.

The system must not imply that an offline application or submission has been delivered to an authority.

Original records and audit history must be preserved during synchronisation.

## 44. Security and permissions

Access should follow the central security architecture and role-based permission model.

Permissions should control who can:

- View obligations.
- Create or modify obligation records.
- Register permits and contracts.
- Review confidential agreements.
- Prepare correspondence.
- Approve submissions.
- Record management decisions.
- Assign responsibilities.
- Close compliance actions.
- Export restricted reports.

Only authorised management should be able to approve significant company-wide legal or contractual decisions.

Technical administration must not automatically provide unrestricted access to confidential business records.

Significant actions and changes must be auditable.

## 45. Audit history and record preservation

The system should preserve the history of important legal and regulatory records.

The history should identify:

- Original record creation.
- Changes to obligation details.
- Status changes.
- Permit and contract amendments.
- Deadline changes.
- Assignment and delegation.
- Approvals and decisions.
- Correspondence.
- Evidence attachments.
- Closure or termination.

Original documents must not be silently replaced.

Where a document is superseded, the new version should be linked to the earlier version.

Records must be retained according to the company's approved retention and legal requirements.

## 46. Shared data and avoidance of duplication

The interface should reuse the shared data structures defined by the project.

In particular:

- Legal, regulatory and contractual obligations should use DM-025.
- Environmental permits and related monitoring should use DM-024.
- Projects and locations should use DM-003 and shared geographical records.
- Suppliers and contractors should use their existing shared identities.
- Documents and attachments should use DM-014.
- Notifications should use DM-015.
- User accounts and permissions should use DM-016.
- Management instructions and operational tasks should use their existing shared workflows.
- Financial commitments should reference the appropriate financial records.

The Legal and Regulatory interface should provide convenient views of shared information rather than creating competing registers or duplicate identities.

## 47. Performance and usability

The interface should remain practical on company devices and under limited connectivity.

It should:

- Load essential obligation information quickly.
- Retrieve large supporting documents when needed.
- Support resumable uploads.
- Preserve unfinished forms.
- Provide clear error messages.
- Avoid unnecessary background transfers.
- Display important deadlines without requiring users to search through multiple screens.

The interface should remain usable by management personnel with varying levels of computer experience.

## 48. Testing and acceptance

Testing should include:

- Creating and reviewing an obligation.
- Registering a permit and recording its conditions.
- Recording an issuing authority.
- Registering a draft and signed contract.
- Tracking a contract variation.
- Recording an upcoming expiry.
- Testing renewal reminders.
- Creating recurring compliance actions.
- Recording a compliance assessment.
- Attaching supporting evidence.
- Tracking a regulatory application.
- Registering incoming correspondence.
- Preparing and approving outgoing correspondence.
- Recording a management decision.
- Assigning and delegating responsibilities.
- Testing overdue escalation.
- Testing confidential document permissions.
- Working offline and synchronising changes.
- Generating management reports.
- Verifying audit history and document preservation.

Testing should include realistic examples and situations where information is incomplete or deadlines have changed.

## 49. Implementation principles

The Legal and Regulatory interface should be implemented progressively.

Initial implementation should prioritise:

1. Obligation register.
2. Permits and licences.
3. Expiry and deadline monitoring.
4. Contract register.
5. Supporting document access.
6. Compliance assessments and corrective actions.
7. Regulatory correspondence.
8. Management approvals and reporting.

More advanced features should be introduced as actual company requirements and professional advice become available.

The system should not attempt to automate legal interpretation or replace qualified professional review.

## 50. Final acceptance criteria

UI-022 will be ready for formal approval when:

- Company obligations can be registered and monitored.
- Permits and licences have clear status and expiry information.
- Contracts and amendments retain their history.
- Deadlines and renewal requirements are visible.
- Compliance assessments and supporting evidence can be maintained.
- Regulatory correspondence and applications can be tracked.
- Management decisions and responsibilities are traceable.
- Confidential records are protected.
- Offline operation and synchronisation are supported.
- Reports are suitable for management review.
- Shared records are reused without unnecessary duplication.
- Audit history and original documents are preserved.

## 51. Relationship with other project documents

This document defines the user interface requirements for Legal, Regulatory, Permits and Contractual Obligations.

It should be read alongside:

- DM-014 — Documents, Attachments and Records.
- DM-015 — Notifications, Alerts and Events.
- DM-016 — User Accounts, Roles and Permissions.
- DM-024 — Environmental Management, Waste and Resource Monitoring.
- DM-025 — Legal, Regulatory, Permits and Contractual Obligations.
- ARC-001 — Architecture Overview.
- SEC-001 — Security and Access Architecture.
- SYNC-001 — Offline and Synchronisation Architecture.

Where a user interface requirement conflicts with an approved shared architecture or data model, the discrepancy must be reviewed and resolved rather than introducing an undocumented parallel structure.

**End of UI-022 — Legal, Regulatory, Permits and Contractual Obligations Interface Design.**
