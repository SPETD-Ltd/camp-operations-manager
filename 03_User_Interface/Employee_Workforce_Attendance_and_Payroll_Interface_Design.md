# UI-005 — Employee, Workforce, Attendance and Payroll Interface Design

**Document ID:** UI-005  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Document type:** User Interface Design Specification  
**Related folder:** `03_User_Interface`  
**Planned structure:** Four parts

---

# Part 1 — General Structure, Employee Records and Workforce Navigation

## 1. Purpose

This document defines the user interface requirements for employee administration, workforce management, attendance recording and payroll operations within Camp Operations Manager.

The objective is to provide practical screens and workflows that allow authorised personnel to manage employees and workforce information accurately without unnecessary administrative complexity.

The interface must support:

- General Managers.
- Team Leaders.
- Team Clerks.
- Authorised administrative personnel.
- Payroll and accounting personnel, where applicable.
- Other authorised users who require limited workforce information.

The design must remain consistent with the common visual identity and navigation principles defined in UI-001, UI-002 and UI-003.

## 2. General design principles

The employee and workforce interface must prioritise clarity, speed and reliable identification.

The system should make it easy to find the correct employee, understand their current status and access the appropriate operational information.

The interface must distinguish between:

- Employee identity.
- Employment status.
- Main occupation.
- Current work assignment.
- Project allocation.
- Attendance status.
- Payroll information.
- Skills and authorisations.

These are related but separate concepts.

Changing an employee's daily assignment must not accidentally change their permanent occupation or employment identity.

## 3. Employee identity

Every employee must have a permanent internal identity within the system.

The existing Company ID should remain the principal human-readable employee reference.

Examples include:

- LAB01.
- BUI01.
- SEC01.

The Company ID must remain associated with the same person throughout their employment history, including re-employment where permitted.

The system must not create a new employee identity merely because someone changes occupation, camp or assignment.

Internal database identifiers should remain separate from the visible Company ID.

## 4. Employee directory

The application should provide a central employee directory.

The directory should allow authorised users to:

- View employees.
- Search by Company ID.
- Search by name.
- Filter by occupation.
- Filter by camp.
- Filter by employment status.
- Open an employee profile.
- Review relevant employment information.

The directory should support both desktop and mobile layouts.

Desktop users may have a structured table with multiple columns.

Mobile users should see compact employee cards or a simplified list.

Employee identification must remain clear even when names are similar.

## 5. Employee search

Search should be quick and forgiving.

The user should be able to search using:

- Company ID.
- Employee name.
- Part of a name.
- Occupation.
- Other authorised identifying references.

Results should be easy to distinguish.

Where two employees have similar names, their Company IDs and relevant employment details should be visible.

Search results must respect access permissions.

## 6. Employee profile

Each employee should have a central profile.

The profile should present information in clearly separated sections.

Suggested sections:

1. Personal identification.
2. Employment information.
3. Occupation and work history.
4. Camp and project assignments.
5. Skills and authorisations.
6. Attendance history.
7. Leave and absence information.
8. Payroll information, subject to permission.
9. Documents and attachments.
10. Administrative history.

The profile should avoid displaying every available field simultaneously.

Users should see the information relevant to their role.

## 7. Employee identification panel

The top of the employee profile should provide a compact identification panel.

It should include, where authorised:

- Employee photograph.
- Company ID.
- Full name.
- Main occupation.
- Employment status.
- Current camp.
- Current assignment.

The employment status should be clearly visible.

Suggested statuses:

- Active.
- Inactive.
- Resigned.
- Dismissed.
- Deceased.

The interface must not rely on colour alone to communicate status.

Text labels and consistent visual indicators should be used together.

## 8. Employment information

The employment section should contain the principal employment details.

Examples include:

- Employment start date.
- Employment end date, where applicable.
- Employment status.
- Main occupation.
- Camp.
- Employment category.
- Relevant administrative notes.

The system must distinguish a confirmed employment date from a date that has merely been entered as a placeholder.

A missing historical start date must not be presented as a verified date.

The interface should allow authorised users to correct or update employment information while preserving the previous value and its history.

## 9. Occupation and work assignment

The employee's main occupation must be stored separately from temporary work assignments.

For example, an employee whose main occupation is Labour may temporarily perform work as an excavator operator.

The interface should display:

- Main occupation.
- Current temporary task, if any.
- Effective date of the temporary assignment.
- Relevant project or work location.
- Authorised person responsible for the assignment.

Temporary assignments must not automatically change the employee's permanent occupation.

Where an assignment affects remuneration, the relevant payroll rules must be applied separately.

## 10. Employee photographs and documents

The employee profile should support photographs and authorised attachments.

Examples include:

- Employee identification photographs.
- Licences.
- Qualifications.
- Training certificates.
- Employment documents.
- Other relevant administrative records.

Photographs should be displayed consistently and retain their original stored versions.

Documents should be classified and access-controlled.

Medical information must remain subject to the separate restrictions defined in the security and data-model documents.

The ordinary employee profile must not expose confidential medical records.

## 11. Employee history

The system must preserve an employee's history.

This includes:

- Changes to personal and employment information.
- Occupation changes.
- Camp transfers.
- Project assignments.
- Employment status changes.
- Re-employment periods.
- Relevant administrative decisions.

Historical records must not be silently overwritten.

The interface should allow authorised users to distinguish current information from historical information.

An employee who has resigned may be re-employed using the existing identity, subject to the established company rules.

A dismissed employee must not be reactivated through an ordinary re-employment workflow.

## 12. Workforce overview

The system should provide a workforce overview for authorised management users.

It should help management understand:

- Total active workforce.
- Workforce by camp.
- Workforce by occupation.
- Current project allocations.
- Available workforce.
- Employees absent or on approved leave.
- Workforce allocation problems.
- Important staffing exceptions.

The overview should support filtering by camp, project, occupation and date.

The figures should distinguish confirmed records from missing or outdated information.

The system must not present an incomplete attendance record as a complete workforce picture.

## 13. Role-based presentation

Different users require different levels of information.

**General Managers**

Both General Managers must have company-wide access to workforce information, subject to the established security rules.

They should be able to review employees, assignments, attendance, payroll and workforce exceptions.

**Team Leaders**

Team Leaders should see the employees and work assignments relevant to their responsibilities.

They may provide workforce recommendations and operational feedback.

**Team Clerks**

Team Clerks should see the employees and administrative information required for their assigned teams, projects or missions.

They should be able to perform authorised workforce administration and reporting tasks.

**Payroll and accounting personnel**

Their access should be limited to the employee and remuneration information necessary for their responsibilities.

Access to confidential medical information must not be implied by payroll access.

## 14. Desktop and mobile presentation

The employee interface must adapt to different screen sizes.

Desktop layouts should support efficient review of multiple employee records.

Mobile layouts should prioritise:

- Employee identification.
- Search.
- Current assignment.
- Attendance status.
- Essential administrative actions.

The mobile interface should avoid unnecessarily wide tables.

Frequently used actions should remain accessible without excessive navigation.

The same visual language and terminology must be maintained across platforms.

## 15. Relationship with other modules

The employee interface must use the shared employee records defined in the data model.

It must not create independent employee identities inside attendance, payroll, projects, machinery or other modules.

Relevant connections include:

- DM-002 — Employee and Employment Data Model.
- DM-010 — Communications, Instructions and Reporting Data Model.
- DM-016 — User Accounts, Roles and Permissions Data Model.
- DM-018 — Training, Competency, Qualifications and Authorisations Data Model.
- DM-019 — Workforce Planning, Skills Allocation and Resource Availability Data Model.
- DM-020 — Operational Scheduling, Work Planning and Task Management Data Model.

Employee information should be entered once and reused wherever required.

**End of Part 1 of 4.**
# Part 2 — Attendance, Absence and Leave Interfaces

## 16. Purpose

This section defines the interface for recording, reviewing and managing employee attendance.

Attendance entry must be simple enough to complete reliably during normal camp operations.

The system should avoid unnecessary clock-in and clock-out procedures where the established company process uses daily attendance recording.

The interface must support the existing attendance rules while allowing future configuration of working schedules.

## 17. Daily attendance screen

The daily attendance screen should provide a clear list of employees expected to work on the selected date.

The screen should display:

- Company ID.
- Employee name.
- Main occupation.
- Camp.
- Current project or assignment, where relevant.
- Attendance status.
- Relevant exception indicators.

The user should be able to select the camp, team, project or other authorised workforce group.

The default date should be the current operational date.

The screen should make it easy to identify employees whose attendance has not yet been recorded.

## 18. Attendance entry

Attendance entry should use clear, consistent status controls.

The established attendance categories are:

- Present.
- Absent.
- Sick.

The interface should make the selected status immediately visible.

Users should be able to enter attendance for several employees efficiently.

The system should reduce repetitive navigation and unnecessary confirmation screens.

However, it must prevent accidental changes to previously submitted or approved attendance records.

## 19. Working schedules

The interface should display the applicable working schedule for the selected camp, date and employee category.

The current general working schedule is:

- Monday to Friday: 08:00–12:00 and 13:00–17:00.
- Saturday: 08:00–12:00.
- Sunday: Rest day.

This represents 44 scheduled hours per week.

The system must support different schedules where required, including security shifts and future camp-specific arrangements.

Public holidays and other authorised non-working days must be handled according to the applicable calendar.

Schedules should be configurable and effective-dated rather than hardcoded into the interface.

## 20. Attendance completeness

The daily screen should clearly indicate whether attendance has been:

- Not started.
- Partially entered.
- Submitted.
- Reviewed or approved, where required.

Missing entries must remain visible.

The system must not interpret an unrecorded attendance status as Present.

The screen should identify employees expected to work but not yet accounted for.

A completed attendance submission should retain its submission date, time and responsible user.

## 21. Attendance corrections

Attendance corrections must be controlled and traceable.

An authorised user should be able to request or make a correction according to their permissions.

The correction interface should capture:

- Employee.
- Original attendance status.
- Corrected attendance status.
- Date affected.
- Reason for correction.
- Person making the change.
- Approval information where required.

The original record must remain recoverable.

A correction must not silently alter a previously approved payroll calculation.

Where an attendance correction affects an already processed payroll period, the system should flag the resulting difference for review.

## 22. Absence management

The absence interface should distinguish ordinary absence from approved leave and other recognised absence categories.

An employee marked Absent should not automatically be classified as having committed misconduct.

The system should provide authorised management users with a view of repeated or unexplained absences.

The established warning rule must be reflected in the interface:

- Three consecutive scheduled working days of unexplained absence trigger a first-warning alert.
- A second separate occurrence triggers a dismissal alert for management review.

The calculation must follow the established working calendar.

Sundays, public holidays and Saturday afternoons must not be counted as scheduled working time.

Approved leave and authorised sickness must be excluded.

The system should display the dates and records supporting the warning.

An alert must not automatically issue a disciplinary warning or dismiss an employee.

The decision remains with management.

## 23. Sick leave

The sick-leave interface should allow authorised personnel to record sickness and its supporting documentation.

The established company process requires supervisor approval supported by doctor or hospital documentation.

The interface should support:

- Employee identification.
- First day of sickness.
- Last day, where known.
- Supporting medical certificate.
- Approval status.
- Responsible supervisor.
- Relevant administrative notes.

Where a medical certificate covers several consecutive days, the user should be able to record the illness episode without entering unnecessary duplicate information.

Medical documents must be stored with restricted access.

Users who only require attendance information should see the appropriate absence status, not the confidential medical details.

## 24. Annual leave

The annual-leave interface should support the existing approval process.

Employees may request leave.

Supervisors may review and recommend requests.

Management retains the appropriate approval authority.

The interface should show:

- Requested dates.
- Employee.
- Leave category.
- Request status.
- Supervisor recommendation.
- Management decision.
- Relevant entitlement information, where authorised.

Leave entitlement rules must be configurable and effective-dated.

The current company policy regarding annual leave expiry and unused balances should be implemented only after the necessary legal review.

The interface must not silently change historical leave balances when rules are updated.

## 25. Public holidays and non-working days

The attendance calendar should clearly identify public holidays and other authorised non-working days.

Public holidays must be configurable by the relevant province or operating location.

The actual work location should determine which holiday calendar applies.

Past public-holiday changes must not silently recalculate historical payroll.

Where a historical correction is required, the system should identify the affected records and request authorised review.

## 26. Security attendance

Security attendance requires a dedicated presentation suitable for day and night shifts.

The established shifts are:

- Day shift: 08:00–17:00, nine hours.
- Night shift: 17:00–08:00, fifteen hours.

The interface should make the shift type and starting date clear.

An overnight shift must remain linked to its starting date even when it finishes the following morning.

The interface should avoid confusing the date on which a shift starts with the date on which it ends.

Security attendance must follow its separate payroll rules.

## 27. Overtime entry

Overtime must be recorded separately from ordinary attendance.

The overtime interface should capture:

- Employee.
- Date.
- Project or assignment.
- Overtime hours.
- Reason or description.
- Requesting or reporting person.
- Approval status.
- Relevant comments.

The interface should distinguish requested, approved and actually worked overtime.

Actual overtime must not disappear merely because prior approval was missing.

Unapproved overtime should remain visible as an exception for management review.

The default overtime approval authority remains with the General Managers, subject to any explicitly delegated authority.

## 28. Rain-hour entry

Rain stoppages must have a separate attendance entry area.

The interface should allow the user to record the number of ordinary hours worked and the number of rain hours for each affected employee.

For example:

- Four ordinary working hours.
- Four rain hours.

The system should preserve both values separately.

The rain-hour rate must be obtained from the configurable company setting, currently SBD 7.50 per hour for eligible hourly-paid employees.

Fixed-income employees are excluded.

Security personnel are excluded from rain-hour entries under the established company rule.

The interface should identify the rain event and the affected date.

Rain hours must not be entered as ordinary attendance hours.

## 29. Attendance exceptions

The attendance interface should provide an exception view for authorised users.

Examples include:

- Missing attendance entries.
- Unusual attendance patterns.
- Unapproved overtime.
- Sick leave awaiting documentation.
- Attendance corrections.
- Repeated unexplained absence.
- Inconsistent working schedules.
- Records awaiting approval.

Exceptions should show their current status and responsible person.

The system should distinguish between a genuine problem and incomplete information awaiting normal processing.

## 30. Attendance review and approval

Attendance review should allow authorised personnel to inspect submitted records before payroll processing.

The review should include:

- Daily attendance.
- Total ordinary hours.
- Overtime.
- Rain hours.
- Absence and sickness.
- Approved leave.
- Outstanding exceptions.

Reviewers should be able to open the underlying records when an item requires clarification.

Approval must be recorded with the responsible user and date.

Changes after approval must follow the correction and audit procedures.

## 31. Offline attendance entry

Attendance must remain usable when the server or internet connection is unavailable.

Authorised users should be able to enter attendance on an offline device.

The interface should clearly distinguish:

- Saved locally.
- Waiting to synchronise.
- Synchronisation in progress.
- Successfully synchronised.
- Synchronisation requiring attention.

Offline records must not be presented as centrally received when they have not yet synchronised.

The system must prevent duplicate attendance entries during later synchronisation.

Conflicting edits must be identified for resolution rather than silently overwriting one another.

## 32. Attendance interface acceptance criteria

The attendance interface should be tested to confirm that:

- Employees are correctly identified.
- Attendance can be entered efficiently.
- Missing records remain visible.
- Working schedules are correctly applied.
- Overnight security shifts are handled correctly.
- Absence and sickness remain distinct.
- Leave approvals are traceable.
- Overtime is recorded separately.
- Rain hours remain separate from ordinary hours.
- Corrections preserve history.
- Confidential medical information remains restricted.
- Offline entry and synchronisation work reliably.

**End of Part 2 of 4.**
# Part 3 — Payroll Calculation, Review and Payment Interfaces

## 33. Purpose

This section defines the user interface for payroll preparation, calculation, review, approval and payment administration.

The payroll interface must make calculations understandable and verifiable.

Users should be able to identify how an employee's gross pay was calculated and investigate any unusual result.

The interface must use the shared employee, attendance, overtime and remuneration records.

It must not create a separate employee or attendance database.

## 34. Payroll period selection

The payroll screen should allow authorised users to select a payroll period.

The interface should display:

- Period start date.
- Period end date.
- Scheduled payment date.
- Camp or company scope.
- Payroll status.
- Date of last calculation.
- Responsible user.

The system should support the company's established fortnightly payroll cycle while allowing future configuration.

A payroll period must be clearly identified before calculations begin.

## 35. Payroll overview

The payroll overview should provide a concise summary of the selected period.

Suggested information:

- Number of employees included.
- Total ordinary hours.
- Total overtime hours.
- Total rain hours.
- Fixed-income employee count.
- Gross payroll estimate.
- Employee deductions.
- Net payment estimate.
- Outstanding exceptions.
- Approval status.

The screen should distinguish estimated, calculated and approved figures.

Incomplete attendance or unresolved exceptions must be visible.

The system must not present provisional figures as final payroll.

## 36. Employee payroll detail

Each employee should have an individual payroll calculation view.

It should display:

- Company ID.
- Employee name.
- Main occupation.
- Applicable remuneration rate.
- Ordinary hours.
- Overtime hours.
- Sunday and public-holiday hours, where applicable.
- Rain hours.
- Fixed-income amount, where applicable.
- Gross pay.
- Deductions.
- Net pay.

The user should be able to open the underlying attendance and remuneration records.

The calculation should be understandable without requiring the user to inspect database records or formulas.

## 37. Remuneration rates

The payroll interface must use the central remuneration configuration.

Rates should not be hardcoded into individual screens.

The interface should support:

- Occupation-based hourly rates.
- Fixed fortnightly remuneration.
- Individual employee rates.
- Effective dates.
- Historical rate records.
- Authorised changes.

When a rate changes, the system should preserve the earlier rate and its effective period.

A new occupation or rate should be introduced through the appropriate configuration workflow rather than requiring changes to application code.

## 38. Temporary work and remuneration

The payroll calculation must distinguish an employee's normal occupation from temporary work performed during the payroll period.

Where temporary work qualifies for a different rate, the calculation should use the applicable rule.

The interface should display:

- Main occupation.
- Temporary job performed.
- Relevant date or hours.
- Applicable rate.
- Resulting pay treatment.

A temporary lower-paid task must not automatically reduce an employee's normal personal rate.

Where an employee has an individual rate above the standard occupation rate, that personal entitlement must be preserved according to the established remuneration rules.

## 39. Ordinary hours and overtime

Ordinary hours and overtime must be presented separately.

The current established overtime rules are:

- Normal scheduled hours: 1×.
- Approved overtime: 1.5×.
- Sunday and public-holiday work: 2×.
- Sunday and public-holiday rates do not stack with the ordinary overtime premium.
- Security follows its separate remuneration rules.

The payroll interface should show the hours and rates used for each category.

Where overtime is unapproved, the system should flag it for review without deleting the actual recorded hours.

## 40. Rain-hour calculation

Rain hours must be shown separately from ordinary hours and overtime.

The current default rain rate is SBD 7.50 per hour for eligible hourly-paid employees.

The rate must come from the configurable company setting.

The payroll detail should show:

- Rain hours.
- Applicable rain rate.
- Calculated rain payment.
- Any eligibility exception.

Fixed-income employees and Security personnel must be excluded according to the established rules.

A change to the configured rain rate must not silently alter an already approved payroll period.

## 41. Fixed-income employees

Fixed-income employees must be handled separately from hourly-paid employees.

The payroll interface should display the applicable fixed fortnightly amount.

The established company rule is that fixed-income employees receive their full fortnightly amount without automatic proration for ordinary absences or a short fortnight.

The system should not apply hourly deductions or rain-hour calculations to fixed-income employees.

Any exceptional adjustment must require an authorised management decision and a recorded reason.

## 42. Security payroll

Security payroll must use its separate shift and remuneration rules.

The payroll detail should show:

- Day shifts.
- Night shifts.
- Shift starting dates.
- Hours calculated.
- Applicable rate.
- Total payment.

The system must not automatically apply the ordinary Sunday or public-holiday premium to Security.

Any exceptional overtime situation should be identified for manual management review under the established procedure.

## 43. Deductions and statutory information

The payroll interface should display authorised employee deductions separately from gross pay.

The current NPF rule is:

- Employee contribution: 5% of the applicable gross base.
- Employer contribution: 7.5%, handled through the future financial management functionality.

The applicable contribution base and statutory treatment must remain configurable and subject to validation.

The interface should not imply that employer contributions are deductions from employee net pay.

Missing employee registration information should be clearly identified without unnecessarily blocking employee administration.

## 44. Payroll advances

The existing financial web application remains relevant to employee advances.

The initial Camp Operations Manager payroll interface should support authorised advance deduction information received from the authoritative process.

It should not assume that the new application replaces the existing advance management workflow.

The payroll screen should allow authorised personnel to review:

- Employee reference.
- Advance amount.
- Authorised deduction amount.
- Relevant period.
- Source or reference.
- Reconciliation status.

The system should avoid duplicate advance records and duplicate deductions.

The integration and exchange method with the existing financial application must be determined after its actual structure and workflows have been inspected.

## 45. Payroll exceptions

The payroll interface should provide a dedicated exception review area.

Examples include:

- Missing attendance.
- Unapproved overtime.
- Unusual hours.
- Missing or invalid remuneration rates.
- Temporary job discrepancies.
- Missing statutory information.
- Unexpected zero payment.
- Significant changes from the previous period.
- Conflicting or corrected attendance.
- Unreconciled advance information.

Each exception should show:

- Employee.
- Affected period.
- Issue description.
- Relevant source record.
- Responsible person.
- Current status.
- Required action.

The system should distinguish warnings from blocking errors.

A warning may permit authorised processing with an explanation.

A blocking error should prevent approval until resolved or formally overridden by an authorised person.

## 46. Payroll comparison

The system should support comparison with previous payroll periods.

Useful comparisons include:

- Employee gross pay.
- Employee net pay.
- Ordinary hours.
- Overtime.
- Rain payments.
- Deductions.
- Total payroll cost.

Significant differences should be highlighted for investigation.

A difference is not automatically an error.

The interface should help management understand changes caused by employment status, hours worked, rate changes, temporary assignments or corrections.

## 47. Payroll corrections

Corrections to payroll must preserve the original calculation.

The interface should show:

- Original approved calculation.
- Corrected calculation.
- Reason for correction.
- Person requesting the correction.
- Person authorising it.
- Difference in amount.
- Payment or recovery action, where applicable.

A correction must not silently rewrite an approved historical payroll record.

Supplemental payments should be recorded separately where necessary.

Overpayments must be handled case by case.

The system must not automatically deduct an overpayment from a later payroll without the required management decision.

## 48. Payroll review and approval

The payroll review screen should provide a complete view of the selected period.

Reviewers should be able to inspect:

- Overall payroll totals.
- Employee-level calculations.
- Exceptions.
- Deductions.
- Rate changes.
- Corrections.
- Supporting attendance records.

The interface should distinguish:

- Draft.
- Calculated.
- Under review.
- Awaiting approval.
- Approved.
- Issued.
- Paid or partially paid.

Only authorised personnel may approve payroll.

Approval must be recorded with the responsible user and timestamp.

Changes after approval must follow the correction procedure.

## 49. Payslips

The system should generate individual payslips for employees.

Each payslip should clearly show:

- Company identity.
- Employee name.
- Company ID.
- Payroll period.
- Ordinary earnings.
- Overtime earnings.
- Rain payments, where applicable.
- Fixed remuneration, where applicable.
- Deductions.
- Net payment.

The payslip should be concise and easy to understand.

A detachable printed format should be supported.

The employee should not be required to sign the payslip itself.

Payslip access must be restricted to the employee and authorised personnel.

## 50. Cash payment register

The system should provide a payroll cash distribution register.

It should allow authorised users to track:

- Employee.
- Amount due.
- Amount paid.
- Payment date.
- Person distributing payment.
- Payment status.
- Outstanding balance.
- Relevant notes.

Payment statuses should distinguish:

- Not yet paid.
- Paid.
- Partially paid.
- Held.
- Outstanding.

The register must preserve a history of payments and adjustments.

Where an employee cannot collect payment, the outstanding amount should remain visible until resolved.

## 51. Payroll reports

The payroll interface should support authorised generation of reports.

Examples include:

- Payroll summary.
- Employee payslips.
- Camp payroll.
- Occupation-based payroll.
- Overtime summary.
- Rain payment summary.
- Deduction summary.
- Cash distribution register.
- Payroll exceptions.
- Payroll correction history.

Reports should use the common PDF presentation standards defined in UI-004.

Confidential payroll information must be protected when reports are generated or distributed.

## 52. Payroll interface acceptance criteria

Testing should confirm that:

- Payroll periods are correctly selected.
- Employee identities are consistent.
- Remuneration rates use effective dates.
- Individual rates are preserved.
- Temporary work is treated correctly.
- Ordinary and overtime hours remain separate.
- Rain hours use the configured rate.
- Fixed-income employees receive the established treatment.
- Security payroll follows its separate rules.
- Deductions are correctly presented.
- Advance information is not duplicated.
- Exceptions remain visible.
- Approved payroll cannot be silently changed.
- Payslips are accurate.
- Cash distribution can be reconciled.
- Access permissions protect confidential information.

**End of Part 3 of 4.**
# Part 4 — Administration, Security and Final Acceptance

## 53. Purpose

This section defines the administrative controls, access restrictions and operational safeguards required for employee, workforce, attendance and payroll interfaces.

These interfaces contain important company records and, in some cases, confidential personal and financial information.

The design must ensure that users can perform their responsibilities without receiving unnecessary access to unrelated information.

## 54. Employee administration

Authorised management users should have access to an employee administration area.

It should support:

- Creating employee records.
- Updating employment information.
- Changing employment status.
- Recording occupation changes.
- Recording camp transfers.
- Reviewing employment history.
- Attaching authorised documents.
- Managing re-employment where permitted.

Employee records must not be deleted merely because employment ends.

The interface should distinguish ordinary administrative updates from changes requiring management approval.

Important changes should retain the previous value, new value, responsible user and date.

## 55. Account and employee separation

An employee record and a user account are separate entities.

Not every employee requires a system login.

Creating an employee must not automatically create an application account.

Likewise, disabling an application account must not delete or terminate the employee's employment record.

Account creation, disabling, reactivation and role assignment must follow the security architecture.

## 56. Permissions

Access must be based on assigned roles and explicit permissions.

The interface should not expose actions that the current user is not authorised to perform.

Examples include:

- Viewing confidential payroll information.
- Changing remuneration rates.
- Approving payroll.
- Correcting historical attendance.
- Changing employment status.
- Viewing restricted documents.
- Accessing sensitive personal information.

The system should validate permissions at the service and data levels, not merely hide buttons in the interface.

Both General Managers retain company-wide management access under the established architecture.

## 57. Medical information protection

Medical information requires particularly strict access control.

The ordinary employee profile should not display detailed medical records.

Access should be limited to authorised clinical personnel and other explicitly authorised users for legitimate purposes.

General Managers may receive relevant work-related fitness information or restrictions without automatically receiving complete clinical records.

Supervisors should receive only the safety-related information necessary for their responsibilities.

Payroll and accounting users must not receive medical-record access merely because they can access employee or attendance information.

Access to sensitive medical records must be audited.

## 58. Audit history

Important employee, attendance and payroll actions must be traceable.

The system should record:

- User responsible.
- Action performed.
- Date and time.
- Affected record.
- Previous value, where applicable.
- New value, where applicable.
- Reason or explanation.
- Approval information, where relevant.

The interface should allow authorised management users to review relevant history.

Audit records must not be editable through ordinary administrative screens.

## 59. Notifications and alerts

The employee and payroll interfaces should provide appropriate notifications.

Examples include:

- Missing attendance.
- Pending attendance review.
- Repeated unexplained absence.
- Sick leave awaiting documentation.
- Unapproved overtime.
- Payroll exceptions.
- Payroll awaiting approval.
- Rate changes.
- Outstanding cash payments.
- Failed synchronisation of important records.

Notifications should be prioritised according to operational importance.

Routine notifications should not overwhelm users.

Critical unresolved items should remain visible until addressed.

## 60. Mobile usability

Mobile devices will be used in operational environments.

The interface should therefore prioritise:

- Large, clear controls.
- Simple navigation.
- Readable employee identification.
- Minimal unnecessary text.
- Clear status indicators.
- Reliable offline entry.
- Easy access to photographs and supporting documents.
- Confirmation before important changes.

Forms should avoid unnecessary scrolling and repeated data entry.

Where a task requires several steps, the interface should make progress and outstanding actions clear.

## 61. Language support

The employee and payroll interface must support the company's required languages.

English and Pijin are essential.

Chinese and English support is also required for relevant users.

Translations must use consistent terminology.

Important payroll, employment and safety-related wording should receive human review.

The interface must not rely on automatic translation for legally or financially significant decisions.

Language selection should not change the underlying meaning or calculation of a record.

## 62. Offline operation

Employee, attendance and payroll interfaces must respect the offline-first architecture.

Users should be able to access authorised local records and perform permitted work without continuous internet access.

The interface must make the synchronisation status clear.

The system should distinguish local changes from centrally synchronised records.

Sensitive local data must remain protected by device security and application permissions.

Synchronisation conflicts must be identified and resolved according to the established rules.

The system must never silently discard an attendance correction or payroll-related change.

## 63. Data validation

The interface should validate information before submission.

Examples include:

- Valid employee identification.
- Required dates.
- Valid working hours.
- Applicable remuneration rates.
- Correct payroll period.
- Consistent shift dates.
- Appropriate approval authority.
- Required supporting documentation.

Validation messages should explain the problem in practical language.

The system should avoid unnecessarily technical error messages.

Where a value is unusual but potentially valid, the system should request confirmation or flag it for review rather than automatically rejecting it.

## 64. Error prevention

Important actions should be protected against accidental execution.

Examples include:

- Terminating employment.
- Changing remuneration rates.
- Approving payroll.
- Correcting historical attendance.
- Reopening an approved payroll period.
- Changing statutory settings.

The confirmation screen should identify the affected employee, period or records.

Where appropriate, the user should be required to provide a reason.

An accidental action should not be treated as irreversible where a controlled correction process is available.

## 65. Performance and usability

Employee directories, attendance screens and payroll summaries should remain responsive with a growing workforce.

The interface should support efficient filtering and searching without loading unnecessary records.

Long employee histories should be displayed in manageable sections.

The system should avoid requiring users to open individual profiles when a useful summary can be displayed safely in a list.

Performance should be tested using realistic workforce sizes and operational conditions.

## 66. Implementation sequence

Suggested implementation order:

1. Employee directory and employee profiles.
2. Employment status and history management.
3. Occupation and assignment presentation.
4. Workforce overview.
5. Daily attendance entry.
6. Attendance completeness and review.
7. Absence, sickness and leave interfaces.
8. Security shift attendance.
9. Overtime and rain-hour entry.
10. Payroll calculation and employee detail.
11. Payroll exceptions and approval.
12. Payslips and cash distribution.
13. Audit history and administrative controls.
14. Offline operation and synchronisation.
15. Cross-platform testing and refinement.

The implementation should reuse the existing data models and established business rules.

The system should not duplicate or independently redefine payroll calculations in multiple interfaces.

## 67. Testing and acceptance

The complete interface must be tested with realistic scenarios.

Testing should include:

- New employee creation.
- Occupation changes.
- Camp and project transfers.
- Resigned employee re-employment.
- Dismissed employee restrictions.
- Daily attendance entry.
- Missing attendance.
- Sick leave and annual leave.
- Overnight Security shifts.
- Overtime.
- Rain-hour calculations.
- Individual remuneration rates.
- Fixed-income employees.
- Payroll exceptions.
- Payroll corrections.
- Payslip generation.
- Cash payment reconciliation.
- Restricted medical information.
- Offline entry and synchronisation.
- Cross-platform presentation.

Testing must verify both the visual interface and the underlying business rules.

A screen that looks correct but produces an incorrect attendance or payroll result must not be accepted.

## 68. Relationship with other project documents

This document should be implemented consistently with:

- UI-001 — User Interface, Dashboards and Navigation Design.
- UI-002 — Dashboard Layout Specifications.
- UI-003 — Forms and Data Entry Design.
- UI-004 — Reports, Documents and PDF Presentation Design.
- ARC-001 — Architecture Overview.
- SEC-001 — Security and Access Architecture.
- SYNC-001 — Offline and Synchronisation Architecture.
- DM-002 — Employee and Employment Data Model.
- DM-016 — User Accounts, Roles and Permissions Data Model.
- DM-018 — Training, Competency, Qualifications and Authorisations Data Model.
- DM-019 — Workforce Planning, Skills Allocation and Resource Availability Data Model.
- DM-020 — Operational Scheduling, Work Planning and Task Management Data Model.

Any new requirement or unresolved conflict should be recorded for review rather than silently changing an established rule.

## 69. Final design principles

The employee, workforce, attendance and payroll interfaces must provide a reliable operational foundation.

Employee identity must remain consistent across the entire application.

Attendance must be straightforward to enter and easy to review.

Payroll calculations must be transparent and traceable.

Confidential information must remain protected.

The interface must support real operational conditions, including limited connectivity, mobile use and users with different levels of digital experience.

The system should reduce administrative work while improving the accuracy, visibility and accountability of company records.

**End of UI-005 — Employee, Workforce, Attendance and Payroll Interface Design.**
