# UI-018 — Training, Competency, Qualifications and Authorisations Interface Design

**Document ID:** UI-018  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Document type:** User Interface Design Specification  
**Scope:** Employee training, practical competency, qualifications, skills assessment and operational authorisations.

# Part 1 — Overview, Employee Profiles and Competency Records

## 1. Purpose

This document defines the user interface requirements for managing employee training, skills, experience, qualifications, competency assessments and operational authorisations.

The interface should help management understand what employees can do, what they are qualified to do, what they are authorised to do and where further training or supervision is required.

The system must distinguish between experience, demonstrated competence, formal qualifications and company authorisation.

These are related but different concepts. One must not automatically imply another.

## 2. Design principles

The interface should follow these principles:

- Practical and easy to use in operational environments.
- Consistent with the employee interface defined in UI-005.
- Reuse the central employee identity and records.
- Avoid duplicate employee information.
- Make skills and authorisations easy to understand.
- Preserve assessment and training history.
- Support informal observation as well as formal assessment.
- Allow voice notes, photographs and supporting documents.
- Work offline with reliable later synchronisation.
- Restrict sensitive information according to role permissions.
- Avoid unnecessary administrative work for supervisors and employees.

The system should support management decisions, not automatically make personnel decisions.

## 3. Main interface structure

The Training and Competency section should provide the following main areas:

1. Competency Dashboard.
2. Employee Skills Profiles.
3. Training Records.
4. Qualifications and Certificates.
5. Practical Assessments.
6. Machinery and Equipment Competency.
7. Operational Authorisations.
8. Training Plans and Requirements.
9. Expiring Qualifications and Renewals.
10. History and Reports.

Access to each area should depend on the user's permissions.

## 4. Competency dashboard

The dashboard should provide a practical overview of the company's workforce capabilities.

It should show:

- Employees with recorded skills.
- Employees with relevant experience.
- Employees with verified qualifications.
- Employees with current operational authorisations.
- Employees undergoing supervised training.
- Authorisations suspended or awaiting review.
- Qualifications approaching expiry.
- Training requirements awaiting action.
- Recent competency assessments.

The dashboard should allow filtering by:

- Camp or site.
- Project.
- Department or team.
- Employee.
- Skill or competency.
- Machinery or equipment category.
- Qualification type.
- Authorisation status.

The dashboard should distinguish missing information from confirmed lack of competency.

An employee with no recorded qualification must not automatically be classified as unqualified if the relevant information has simply not been entered.

## 5. Employee competency profile

Each employee should have a dedicated competency section within their existing employee profile.

The interface should show:

- Employee name and photograph.
- Company ID.
- Main occupation.
- Current employment status.
- Camp or normal work location.
- Recorded skills.
- Practical experience.
- Demonstrated competencies.
- Formal qualifications.
- Current authorisations.
- Training history.
- Assessment history.
- Restrictions or supervision requirements relevant to work allocation.

The competency profile must reference the existing employee record.

It must not create a second employee identity or separate personnel database.

## 6. Skills and experience

The system should allow authorised users to record practical skills and experience.

Examples include:

- Carpentry.
- Masonry.
- Welding.
- Electrical work.
- Plumbing.
- Vehicle maintenance.
- Heavy machinery operation.
- Excavation.
- Grading.
- Road construction.
- Equipment maintenance.
- General construction activities.

Each skill record should allow the following information where available:

- Skill name.
- Skill category.
- Employee.
- Experience description.
- Approximate experience period.
- Relevant projects or assignments.
- Observed performance.
- Assessment notes.
- Recording person.
- Date recorded.
- Supporting photographs or documents.

The system should not require a formal certificate for every practical skill.

Practical experience and demonstrated ability should be recorded independently of formal qualifications.

## 7. Competency levels

The interface should support a clear and configurable way to describe demonstrated competency.

An initial suggested classification is:

- **Not assessed:** No reliable assessment has been recorded.
- **Learning:** Developing the skill under instruction.
- **Supervised:** Can perform the activity under appropriate supervision.
- **Competent:** Demonstrated ability to perform the activity independently within the defined scope.
- **Advanced:** Demonstrates strong practical ability and experience.
- **Restricted:** Competency or permission is limited by a specific condition.
- **Under review:** Competency or authorisation requires reassessment.

These classifications describe different operational situations and must not be treated as a simple automatic promotion ladder.

For example, an experienced employee may be highly competent in one activity while still requiring supervision for another.

The interface should allow management to define the meaning and permitted use of each classification.

## 8. Practical competency assessment

The system should support practical assessments without making every assessment unnecessarily formal.

Assessment methods may include:

- Direct observation during normal work.
- Review of completed work.
- Feedback from a Team Leader.
- Feedback from experienced colleagues.
- Practical demonstration.
- Formal assessment where necessary.
- Review following an incident or performance concern.
- Assessment after additional training.

An assessment record should include:

- Employee.
- Skill or activity assessed.
- Assessment date.
- Assessor.
- Assessment method.
- Observations.
- Result or competency classification.
- Limitations or supervision requirements.
- Recommended training.
- Supporting photographs or documents.

The interface should allow short, practical observations rather than requiring lengthy written reports.

Voice recording should be available where appropriate.

## 9. Assessment history

Competency assessments should be retained as a chronological history.

The interface should show:

- Previous assessments.
- Changes in competency classification.
- Improvements demonstrated.
- Additional training.
- Identified limitations.
- Reassessment outcomes.
- Person responsible for each assessment.

A new assessment should not erase an earlier assessment.

The employee profile should show the current competency position while retaining the history behind it.

## 10. Formal qualifications and certificates

The system should provide a dedicated section for formal qualifications.

Examples include:

- Trade certificates.
- Technical qualifications.
- Driving licences.
- Machinery operation certificates.
- Electrical qualifications.
- Safety training certificates.
- First-aid qualifications.
- Other recognised professional or vocational qualifications.

Each qualification record should include, where applicable:

- Employee.
- Qualification name.
- Qualification category.
- Issuing organisation.
- Certificate or licence number.
- Issue date.
- Expiry date.
- Scope or limitations.
- Verification status.
- Supporting document or photograph.
- Person recording the qualification.
- Date recorded.

The interface should distinguish verified qualifications from information supplied but not yet verified.

A qualification should not automatically create company authorisation to perform an activity.

## 11. Qualification verification

The system should support a verification process.

Possible statuses include:

- Not verified.
- Submitted for verification.
- Verified.
- Rejected.
- Expired.
- Superseded.

The verifier should be able to record:

- Verification result.
- Verification date.
- Verifying person.
- Issuing authority or source checked.
- Explanation or supporting evidence.

The system should preserve the original submitted information and the verification history.

## 12. Acceptance criteria

Part 1 will be considered ready for formal review when:

- The competency interface is accessible from the employee profile.
- The dashboard provides a useful overview of workforce capabilities.
- Skills and experience can be recorded independently of certificates.
- Competency classifications are understandable.
- Practical assessments can be recorded efficiently.
- Assessment history is preserved.
- Qualifications and certificates have dedicated records.
- Verification status is visible.
- Missing information is not automatically treated as lack of competence.
- The interface distinguishes competency from formal authorisation.
- Records remain linked to the central employee identity.
- Supporting photographs, documents and voice notes can be attached where appropriate.

**End of Part 1 of 4.**
# Part 2 — Training Management, Practical Development and Machinery Competency

## 13. Purpose

This section defines the interface requirements for recording, planning and monitoring employee training and practical competency development.

Training records should reflect what employees actually learn and demonstrate, not merely attendance at a course.

The system should support practical workplace learning as well as formal training programmes.

## 14. Training records

Each training activity should have a record containing, where applicable:

- Training title.
- Training category.
- Employee or participating employees.
- Skill or competency addressed.
- Training provider or instructor.
- Training location.
- Start and completion dates.
- Training method.
- Duration.
- Outcome.
- Assessment result, where applicable.
- Supporting documents or photographs.
- Person recording the training.

Training activities may include:

- On-the-job instruction.
- Supervised practical work.
- Machinery familiarisation.
- Safety instruction.
- Technical courses.
- External certification programmes.
- Refresher training.
- Internal demonstrations.

The interface should make it easy to record short practical training activities without imposing excessive paperwork.

## 15. Training status

The system should support clear training statuses.

Suggested statuses:

- Planned.
- Scheduled.
- In progress.
- Completed.
- Incomplete.
- Cancelled.
- Awaiting assessment.

A completed training record does not automatically mean that the employee is competent or authorised to work independently.

The interface should keep training completion, competency assessment and authorisation separate.

## 16. Training plans

Authorised personnel should be able to create training plans for individual employees or groups.

A training plan may contain:

- Employee or group.
- Required skill or competency.
- Current competency position.
- Desired competency outcome.
- Training activities.
- Assigned instructor or supervisor.
- Target completion date.
- Assessment requirements.
- Progress notes.
- Final outcome.

Training plans should be practical and flexible.

The system should allow management to prioritise training according to operational requirements.

It should not automatically create a training obligation merely because a skill is absent from an employee profile.

## 17. Training progress

The employee's profile should display current training activities.

The interface should show:

- Training completed.
- Training still in progress.
- Outstanding activities.
- Upcoming assessments.
- Delays or interruptions.
- Supervisor observations.
- Changes in demonstrated competency.

A training activity may be interrupted by operational priorities, weather, equipment availability or other circumstances.

The system should allow the reason to be recorded without incorrectly marking the employee as having failed.

## 18. Supervised practical training

The interface must support practical training under direct supervision.

This is particularly important for machinery operation and other activities where an inexperienced employee could create a safety risk.

For supervised machinery operation:

- The trainee must be identified.
- The machine must be identified.
- The supervising experienced operator must be recorded.
- The training date and duration should be recorded.
- The activity or task should be described.
- Relevant observations should be recorded.
- Any limitations or safety concerns should be noted.

For machinery operation, the experienced operator must remain physically present throughout the supervised training activity.

The interface should not permit a supervised training record to be interpreted as independent operating authorisation.

## 19. Training supervision and accountability

The interface should identify who is responsible for supervising each training activity.

Where relevant, this should include:

- Instructor.
- Experienced operator.
- Team Leader.
- Technical specialist.
- Other authorised supervisor.

The person supervising practical work should be identifiable in the record.

Supervisors should be able to provide short observations and recommendations.

The system should not automatically transfer responsibility from the supervisor to the trainee.

## 20. Machinery competency profiles

The system should provide a dedicated machinery competency view within each employee profile.

It should distinguish between:

- Machinery types the employee has operated.
- Machinery types for which experience has been recorded.
- Machinery types where practical competence has been demonstrated.
- Machinery types for which the employee holds a formal qualification.
- Machinery types for which company authorisation has been granted.
- Machinery types requiring supervision.
- Machinery types subject to restrictions.

The interface should not assume that experience with one machine automatically establishes competence with another.

Different machines may have different controls, characteristics and operating requirements, even when they belong to the same general category.

## 21. Machinery and equipment categories

Machinery competency records should support configurable categories.

Examples include:

- Excavators.
- Graders.
- Bulldozers.
- Loaders.
- Rollers.
- Compactors.
- Dump trucks.
- Forklifts.
- Cranes.
- Other specialised equipment.

The system should allow more specific machine types or models to be recorded where useful.

It should not require a separate competency record for every individual machine unless a specific operational requirement justifies it.

## 22. Machinery experience

The interface should allow management to record practical machinery experience.

Relevant information may include:

- Machine category and model.
- Approximate operating experience.
- Projects or locations.
- Types of work performed.
- Ground or operating conditions.
- Work quality.
- Productivity observations.
- Reliability.
- Feedback from Team Leaders.
- Relevant incidents or limitations.

Experience should be treated as useful evidence, not proof of current competence.

The interface should allow management to record preferences for particular machine brands or models where these affect practical assignments.

A preference must not be confused with competence or authorisation.

## 23. Practical machinery assessment

Machinery competency should be assessed primarily through practical evidence.

Possible assessment methods include:

- Direct observation.
- Review of completed work.
- Feedback from experienced operators.
- Team Leader observations.
- Practical demonstration.
- Assessment under difficult working conditions.
- Review following additional training.

Assessment should consider more than operating speed.

Relevant factors may include:

- Safe operation.
- Quality of completed work.
- Machine handling.
- Judgement.
- Efficiency.
- Ability to work under different conditions.
- Reliability.
- Care of equipment.

The interface should support informal ongoing assessment.

Formal practical testing should be used when justified, such as for new operators, unfamiliar machinery, training completion or specific competency concerns.

## 24. Machinery competency comparison

Authorised management should be able to compare employees' recorded machinery capabilities.

A comparison should show:

- Machinery category.
- Employee experience.
- Demonstrated competency.
- Formal qualifications.
- Current authorisation.
- Restrictions.
- Training requirements.
- Last assessment.

The interface should avoid presenting a simple numerical score as the sole measure of operator capability.

The system should provide supporting information so management can make informed allocation decisions.

## 25. Machinery assignment information

The competency interface should provide relevant information to workforce and machinery allocation screens.

For an employee being considered for a machine assignment, the system should make visible:

- Relevant experience.
- Demonstrated competency.
- Current authorisation.
- Restrictions.
- Required supervision.
- Training status.

The system should warn when an assignment appears inconsistent with recorded authorisation.

The final allocation decision remains with authorised management.

The system should not automatically assign machinery solely on the basis of competency records.

## 26. Acceptance criteria

Part 2 will be considered ready for formal review when:

- Training activities can be recorded efficiently.
- Individual and group training plans are supported.
- Training status is clearly displayed.
- Training completion is separate from competency and authorisation.
- Supervised practical training is recorded.
- Supervisors and trainees are identifiable.
- Machinery competency profiles distinguish experience, competence, qualifications and authorisation.
- Machinery categories can be configured.
- Practical assessment supports real operational evidence.
- Operator speed is not treated as the sole measure of ability.
- Management can compare relevant employee capabilities.
- Allocation screens can use competency information without making automatic personnel decisions.

**End of Part 2 of 4.**
# Part 3 — Operational Authorisations, Restrictions and Review

## 27. Purpose

This section defines how the system records, grants, suspends, reviews and withdraws company authorisations.

The central principle is that demonstrated ability, formal qualifications and company permission are separate.

An employee may have considerable experience and still require formal company authorisation before independently performing a particular activity.

## 28. Operational authorisation records

Each authorisation should have a dedicated record.

Where applicable, it should include:

- Employee.
- Authorised activity.
- Machinery or equipment category.
- Scope of permitted work.
- Conditions or limitations.
- Authorisation date.
- Effective date.
- Expiry date, if applicable.
- Authorising person.
- Supporting competency assessment.
- Relevant qualification.
- Current status.
- Review date.
- Reason for issue or change.

The interface should make the current authorisation easy to identify.

It should also provide access to the history of previous authorisations.

## 29. Authorisation status

Suggested authorisation statuses include:

- Not authorised.
- Awaiting approval.
- Authorised.
- Authorised with restrictions.
- Suspended.
- Expired.
- Withdrawn.
- Under review.

The status should be visible in employee profiles and relevant operational screens.

An expired or suspended authorisation must not be presented as current.

The system should distinguish between an authorisation that has never been granted and one that has been suspended or withdrawn.

## 30. Authorisation approval

Only authorised management personnel should grant independent operational authorisation.

For the initial company arrangement, the General Managers retain this authority.

The interface should provide a clear approval workflow:

1. Identify the employee and activity.
2. Review relevant experience.
3. Review practical competency assessments.
4. Review formal qualifications where required.
5. Review training history.
6. Identify any restrictions.
7. Record the management decision.
8. Set the effective date.
9. Confirm the authorisation.

The system should record who made the decision and when.

A supervisor's recommendation or an employee's successful training completion must not automatically grant independent authorisation.

## 31. Authorisation scope

An authorisation should define precisely what the employee is permitted to do.

For example:

- Operate a particular category of machinery.
- Operate only specified equipment.
- Perform a defined technical activity.
- Work independently within a specified scope.
- Work only under supervision.
- Perform work subject to stated restrictions.

The system should avoid vague authorisation descriptions.

Where appropriate, the authorisation should refer to a competency record, qualification or assessment.

## 32. Temporary restrictions

The system should allow temporary restrictions to be recorded.

Examples include:

- Temporary restriction to particular machinery.
- Requirement for supervision.
- Restriction to specific operating conditions.
- Restriction pending reassessment.
- Restriction following an incident or safety concern.

A restriction should include:

- Reason.
- Scope.
- Start date.
- Review date or end date.
- Person imposing the restriction.
- Required follow-up action.

Restrictions should be visible to relevant supervisors and management.

Sensitive personal or medical details must not be exposed unnecessarily.

## 33. Immediate suspension of authorisation

The interface should support immediate suspension where a safety or operational concern requires it.

A Team Clerk or other specifically authorised person may suspend or remove an operational authorisation immediately where permitted by the company's authority rules.

The system should:

- Record the suspension immediately.
- Identify the person taking the action.
- Record the reason.
- Notify the appropriate management personnel.
- Make the suspension visible in relevant operational screens.
- Prevent the authorisation from being treated as active.
- Preserve the previous authorisation and history.

The system must not require a lengthy approval process before an authorised person can take an immediate protective action.

## 34. Restoration of authorisation

Restoring a suspended authorisation requires management review.

For the initial arrangement, only the General Managers may approve restoration.

The interface should allow management to review:

- Original authorisation.
- Reason for suspension.
- Relevant incident or concern.
- Additional training.
- New competency assessment.
- Supervisor recommendations.
- Any remaining restrictions.

The restoration decision should be recorded as a new event.

The original suspension must remain visible in the history.

## 35. Expiry and renewal

The system should support expiry dates where an authorisation or qualification has a genuine renewal requirement.

The interface should distinguish:

- Qualifications with formal expiry dates.
- Company authorisations requiring periodic review.
- Authorisations without a fixed expiry date.
- Temporary restrictions with review dates.

The system should provide advance warnings for approaching expiry or review dates.

A review reminder must not automatically extend an authorisation.

If a required qualification expires, the system should identify the affected authorisation and apply the relevant approved business rule.

## 36. Authorisation review

Authorisations should be reviewable when circumstances change.

Possible triggers include:

- New machinery or equipment.
- New operating conditions.
- A relevant safety incident.
- A significant competency concern.
- Long periods without relevant practice.
- Expiry of a required qualification.
- Changes in applicable regulations.
- Management decision.

The interface should allow a review to be initiated without deleting the existing authorisation.

The review outcome may be:

- Confirmed.
- Modified.
- Restricted.
- Suspended.
- Withdrawn.
- Referred for additional training or assessment.

## 37. Contractors and external personnel

The system should support relevant qualifications and competency information for contractors where required.

Contractor records should remain distinct from employee records.

The interface may record:

- Contractor identity.
- Organisation.
- Relevant qualifications.
- Experience.
- Verified documents.
- Site-specific authorisations.
- Permitted activities.
- Engagement period.
- Restrictions.
- Responsible company contact.

A contractor's own professional qualification must not automatically replace company or site-specific authorisation requirements.

Access to contractor records should follow the relevant permissions.

## 38. Authorisation register

Authorised management should have access to a central register of operational authorisations.

The register should allow filtering by:

- Employee.
- Activity.
- Machinery category.
- Camp or site.
- Project.
- Status.
- Expiry date.
- Review date.
- Authorising person.

The register should make it easy to identify:

- Who is currently authorised.
- Who requires supervision.
- Which authorisations are suspended.
- Which qualifications are expiring.
- Which reviews are outstanding.

## 39. Acceptance criteria

Part 3 will be considered ready for formal review when:

- Operational authorisations have dedicated records.
- Authorisation scope is clear.
- Experience, qualifications and authorisation remain separate.
- Approval authority is enforced.
- Current authorisation status is visible.
- Temporary restrictions can be recorded.
- Immediate suspension is supported for authorised personnel.
- Restoration requires appropriate management approval.
- Expiry and renewal are handled correctly.
- Reviews preserve the previous authorisation history.
- Contractor qualifications and authorisations are recorded separately from employees.
- Relevant operational screens can identify missing, suspended or expired authorisations.

**End of Part 3 of 4.**
# Part 4 — User Experience, Reporting, Security and Final Acceptance

## 40. Purpose

This section defines the presentation, reporting, security, offline behaviour and testing requirements for the Training, Competency, Qualifications and Authorisations interface.

The interface should provide reliable workforce capability information while remaining practical for daily use in the field.

## 41. Employee profile presentation

The competency section of the employee profile should present information in a clear and structured manner.

Suggested subsections:

- Skills and experience.
- Competency assessments.
- Training history.
- Current training plans.
- Qualifications and certificates.
- Machinery competency.
- Operational authorisations.
- Restrictions and supervision requirements.
- Historical records.

The most important current information should be visible without opening numerous separate screens.

Historical details should remain accessible without overwhelming the normal employee profile.

## 42. Visual status indicators

The interface should use consistent status indicators.

Suggested visual distinctions:

- Current and valid.
- In progress.
- Awaiting assessment.
- Awaiting approval.
- Supervised work only.
- Restricted.
- Suspended.
- Expired.
- Not verified.
- Missing information.

Colour should be supported by text labels or icons.

A user must not have to interpret colour alone to understand whether an employee is authorised.

Critical restrictions and suspensions should remain prominent.

## 43. Mobile and field interface

The interface must work effectively on Android handhelds and tablets as well as desktop and web platforms.

Field users should be able to:

- Find an employee.
- Review relevant competency information.
- Record a practical observation.
- Add a photograph.
- Record a short voice note.
- Enter training activity.
- Submit an assessment.
- Review assigned training requirements.

Forms should be short and practical.

The interface should minimise typing where possible.

Photographs and voice recordings should be captured at original quality and retained with their relevant records.

## 44. Voice and photographic evidence

The system should support voice notes and photographs as evidence of practical training and competency.

Examples include:

- An operator demonstrating a task.
- A completed piece of work.
- A practical training session.
- An equipment inspection.
- A supervisor's observation.

Each attachment should retain its relationship to the employee, training activity or assessment.

The system should preserve the original recording.

Where voice transcription or translation is available, the original recording must remain accessible.

Uncertain transcription or translation must be identified rather than silently treated as accurate.

## 45. Offline behaviour

Training and competency interfaces must support offline operation.

Where records are available locally, authorised users should be able to consult them without an internet connection.

Permitted field activities may include:

- Recording training.
- Adding observations.
- Capturing photographs.
- Recording assessment information.
- Preparing recommendations.

New records should be queued for synchronisation.

The interface should distinguish locally saved information from centrally synchronised information.

High-impact actions, particularly granting, restoring or withdrawing company-wide authorisations, must follow the approved central authority and synchronisation rules.

An offline device must not falsely report that an authorisation has been centrally approved.

## 46. Synchronisation and conflict handling

The system should preserve training and competency records when devices reconnect.

It should prevent:

- Duplicate training records.
- Lost assessment observations.
- Overwritten competency history.
- Conflicting authorisation changes.
- Incorrect replacement of newer information by older offline records.

Where two users have entered conflicting information, the system should preserve the relevant submissions and require appropriate resolution.

The original recording or observation should not be silently discarded.

## 47. Reporting

Authorised users should be able to generate reports including:

- Employee competency profiles.
- Skills register.
- Machinery operator competency register.
- Qualification register.
- Expiring qualifications.
- Current operational authorisations.
- Suspended or restricted authorisations.
- Training completed.
- Training in progress.
- Outstanding training requirements.
- Competency assessment history.
- Contractor qualification and authorisation register.

Reports should support filtering by camp, project, department, employee, skill and date.

Reports must distinguish verified information from unverified information.

A report should identify its generation date and the user who generated it.

## 48. Workforce planning integration

Competency information should be available to relevant workforce planning and operational scheduling screens.

This should help management identify:

- Employees suitable for particular tasks.
- Employees requiring supervision.
- Skills available within each team.
- Training opportunities.
- Gaps in required competency.
- Potential operational constraints.

Competency information should support management judgement rather than replace it.

The system must not automatically promote, dismiss, reassign or independently authorise an employee based on a competency classification.

## 49. Security and privacy

Training and competency information should be protected according to UI-016 and SEC-001.

Access should be role-based.

Employees should not automatically have access to other employees' complete competency records.

Supervisors should have access to information relevant to their responsibilities.

General Managers should retain appropriate company-wide oversight.

Sensitive personal information and medical information must remain separately protected.

A competency restriction may communicate a necessary operational limitation without exposing confidential medical details.

All changes to qualifications, assessments, restrictions and authorisations must be auditable.

## 50. Integration requirements

The interface must integrate with the relevant data models and application modules.

Important dependencies include:

- DM-001 — Core Data Model.
- DM-002 — Employee and Employment Data.
- DM-003 — Projects and Work Assignments.
- DM-004 — Machinery, Equipment and Maintenance.
- DM-016 — User Accounts, Roles and Permissions.
- DM-018 — Training, Competency, Qualifications and Authorisations.
- DM-019 — Workforce Planning, Skills Allocation and Resource Availability.
- DM-020 — Operational Scheduling, Work Planning and Task Management.
- DM-023 — Visitor Management, Site Access and Security Administration.
- DM-025 — Legal, Regulatory, Permits and Contractual Obligations.
- UI-005 — Employee, Workforce, Attendance and Payroll.
- UI-007 — Machinery, Equipment and Workshop Management.
- UI-016 — User Accounts, Roles, Permissions and System Administration.
- SYNC-001 — Offline and Synchronisation Architecture.

The interface should use the central employee identity and shared records rather than maintaining duplicate information.

## 51. Testing requirements

Testing should cover:

**Employee records**
- Competency profile creation.
- Skills and experience entry.
- Qualification attachment.
- Historical record preservation.

**Training**
- Training plans.
- Supervised practical training.
- Instructor and supervisor identification.
- Training completion and assessment.

**Competency**
- Practical assessment.
- Different competency classifications.
- Changes over time.
- Comparison between employees.

**Authorisations**
- Granting and approval.
- Scope and limitations.
- Immediate suspension.
- Restoration.
- Expiry and renewal.
- Contractor authorisations.

**Offline operation**
- Local record creation.
- Photograph and voice attachment.
- Synchronisation.
- Conflict resolution.
- Protection of authorisation history.

**Security**
- Role restrictions.
- Sensitive information.
- Management approval.
- Audit history.

**Usability**
- Desktop and mobile presentation.
- Field usability.
- Short forms.
- Clear status indicators.
- Practical search and filtering.

## 52. Final acceptance criteria

UI-018 will be considered ready for formal review when:

- Employee competency information is integrated with the central employee profile.
- Skills, experience, qualifications and authorisations are distinct.
- Practical training and assessments can be recorded efficiently.
- Supervised machinery training is supported.
- Independent operation requires explicit authorisation.
- Management can review and compare employee capabilities.
- Authorisation restrictions and suspensions are enforced.
- Restoration requires the appropriate management authority.
- Qualification verification and expiry are supported.
- Contractor competency information is handled separately.
- Evidence can include photographs, documents and original voice recordings.
- Offline operation and synchronisation preserve record integrity.
- Permissions and audit requirements are enforced.
- Workforce planning can use competency information without automatic personnel decisions.
- Desktop, web and Android interfaces provide a consistent experience.

## 53. Document status

This document defines the initial working requirements for the Training, Competency, Qualifications and Authorisations interface.

It is not a final technical implementation specification.

Detailed screen layouts, field definitions, assessment workflows, authorisation rules and validation requirements will be refined during detailed design and development.

All functionality remains subject to the project's central architecture, data model, security model and approved business decisions.

**End of Part 4 of 4.**
