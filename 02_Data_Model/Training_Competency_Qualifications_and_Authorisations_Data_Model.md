# DM-018 — Training, Competency, Qualifications and Authorisations Data Model

**Document ID:** DM-018  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Document category:** Data Model  
**Parent project:** Camp Operations Manager

---

# Part 1 — Purpose, Competency Framework and Individual Profiles

## 1. Purpose

This document defines the data model for employee and contractor training, practical competence, qualifications, skills and operational authorisations within Camp Operations Manager.

The objective is to provide a reliable record of what a person:

- Has learned.
- Has formally qualified to do.
- Has practically demonstrated.
- Has experience doing.
- Is currently authorised to do.
- May perform only under supervision.
- Is restricted or prohibited from doing.

The system must distinguish these concepts rather than treating a qualification, job title or length of service as automatic proof of competence or authorisation.

The model must support practical field operations, machinery operation, workshop activities, construction, maintenance, safety-related tasks and future productive activities.

## 2. Fundamental principles

### 2.1 Experience, competence and authorisation are separate

The system must maintain separate records for:

**Experience:** A person's history of performing a task, operating equipment or working in a particular environment.

**Competence:** A person's demonstrated ability to perform a task to the required standard.

**Qualification:** A formal certificate, licence, training credential or other recognised evidence of achievement.

**Authorisation:** Explicit permission from an authorised company representative to perform a particular activity independently or within defined restrictions.

Possessing one does not automatically establish the others.

For example, an employee may have many years of excavator experience but still require a practical assessment before receiving company authorisation to operate a particular machine independently.

### 2.2 Practical competence matters

The system must support assessment based on real operational evidence.

Evidence may include:

- Direct observation.
- Work quality.
- Productivity.
- Reliability.
- Safe operating practices.
- Feedback from Team Leaders.
- Feedback from experienced colleagues.
- Performance in difficult working conditions.
- Practical demonstrations.
- Previous training and supervision.

The system must not treat speed or output alone as proof of competence.

Quality, safety, judgement and suitability for the assigned task must also be considered.

### 2.3 Authorisation is a company decision

The company must retain control over who is authorised to perform particular activities.

A qualification or external certificate may support an authorisation decision but must not automatically grant unrestricted company permission.

Only designated authorised personnel may grant, restrict, suspend or restore company operational authorisations.

For machinery operation, the General Managers retain final authority over independent operating authorisation.

### 2.4 Training must be recorded without unnecessary bureaucracy

The system must support informal and practical training as well as formal courses.

A short supervised demonstration should not require the same administrative process as a formal external qualification.

Records should capture meaningful training activity without creating unnecessary paperwork for mechanics, operators or Team Leaders.

## 3. Person identity and relationship to other records

Training and competency records must be associated with the correct person.

Employees must reference their permanent employee identity in DM-002.

Contractors and external specialists must have an appropriate person or contractor identity that does not incorrectly classify them as employees.

A person may have multiple skills, qualifications, competencies and authorisations.

These records must remain attached to the person's identity throughout employment, reassignment, rehire or contractor engagement where legally and operationally appropriate.

Historical records must not be lost when a person changes occupation, department, camp or project.

## 4. Individual competency profile

Each person should have a consolidated competency profile.

The profile must provide an overview without replacing the detailed underlying records.

Suggested fields:

- Competency profile ID.
- Person ID.
- Employee or contractor classification.
- Current occupation or professional role.
- Skills and competency categories.
- Demonstrated competencies.
- Formal qualifications.
- Relevant experience.
- Current authorisations.
- Restrictions.
- Training in progress.
- Assessment history.
- Last review date.
- Profile status.

The profile should be accessible to authorised management and relevant operational personnel.

Sensitive personal or medical information must not be included merely because it may influence work allocation.

Any medical fitness restrictions must remain governed by the separate health and safety access controls in DM-008.

## 5. Skill and competency categories

The system must support different skill categories without assuming that every person follows the same assessment process.

Examples include:

- Heavy machinery operation.
- Vehicle operation.
- Mechanical maintenance.
- Electrical work.
- Welding and fabrication.
- Construction.
- Carpentry.
- Equipment inspection.
- Warehouse and stock handling.
- Food preparation.
- First aid.
- Safety-related activities.
- Productive operations.
- Supervisory and specialist skills.

New categories must be introduced through the common reference data framework in DM-017.

The structure must remain extensible for future operations.

## 6. Competency record

A competency record represents an assessed or otherwise evidenced ability to perform a defined task.

Suggested fields:

- Competency ID.
- Person ID.
- Competency category.
- Competency name.
- Description.
- Applicable equipment or activity.
- Assessed level.
- Assessment method.
- Evidence references.
- Assessed by.
- Assessment date.
- Assessment outcome.
- Restrictions or limitations.
- Review date, where applicable.
- Record status.

The system must distinguish demonstrated competence from unverified self-reported experience.

A competency may be recorded as developing, demonstrated, restricted, under review or no longer current.

The exact competency levels and terminology should be configurable.

## 7. Competency assessment

Competency assessment should reflect the practical nature of the work.

Assessment methods may include:

- Direct observation during normal work.
- Practical demonstration.
- Supervised operation.
- Review of completed work.
- Technical evaluation.
- Formal examination.
- External qualification evidence.
- Team Leader feedback.
- Management assessment.

Formal practical tests should be used where they provide genuine value, particularly for:

- New machinery or equipment.
- New employees without established experience.
- New or unfamiliar tasks.
- Training progression.
- Safety concerns.
- Doubts about demonstrated ability.
- Restoration of previously suspended competence or authorisation where reassessment is required.

The system must not force unnecessary formal testing where reliable practical evidence already exists.

## 8. Competency assessment history

Competency assessments must be retained historically.

Suggested fields:

- Assessment record ID.
- Person ID.
- Competency ID.
- Previous assessment reference.
- Assessment date and time.
- Assessor.
- Assessment method.
- Observed conditions.
- Findings.
- Evidence attachments.
- Outcome.
- Recommended development.
- Restrictions introduced.
- Follow-up action.
- Next review date, if required.

A new assessment must not overwrite a previous result.

The history should allow authorised management to understand how a person's skills and demonstrated competence have developed over time.

## 9. Evidence and supporting records

Competency profiles should support linked evidence.

Examples include:

- Photographs.
- Videos.
- Assessment forms.
- Training records.
- External certificates.
- Licence documents.
- Work samples.
- Technical reports.
- Supervisor observations.

Evidence must reference DM-014 for document and attachment storage.

The system should preserve the original evidence and relevant metadata.

Access to sensitive supporting documents must follow the appropriate permission restrictions.

---

**End of Part 1 of 4**

**Document:** DM-018 — Training, Competency, Qualifications and Authorisations Data Model  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved
# Part 2 — Training Records, Qualifications, Licences and Supervised Work

## 10. Training framework

The system must support formal and informal training activities.

Training may take place:

- Within the company.
- At a camp or project site.
- In the workshop.
- Through an external training provider.
- Through supervised practical work.
- Through specialist instruction.
- Through refresher or remedial training.

Training records must identify what was taught, who provided the instruction, who participated and what outcome was achieved.

Training attendance alone must not be treated as proof of competence.

### 10.1 Training programme entity

Suggested fields:

- Training programme ID.
- Programme name.
- Description.
- Training category.
- Relevant skill or competency.
- Training provider.
- Internal or external classification.
- Location.
- Planned start and end dates.
- Programme status.
- Responsible person.
- Supporting documents.

A programme may involve multiple participants and multiple training sessions.

### 10.2 Training participation record

Suggested fields:

- Participation ID.
- Training programme ID.
- Person ID.
- Enrolment date.
- Attendance status.
- Completion status.
- Practical assessment reference.
- Training outcome.
- Trainer or supervisor.
- Comments.
- Supporting evidence.

The system must distinguish between enrolled, attended, partially completed, completed and unsuccessful participation.

### 10.3 Training session

A programme may consist of multiple sessions.

Suggested fields:

- Training session ID.
- Training programme ID.
- Session date and time.
- Location.
- Trainer.
- Subject covered.
- Duration.
- Participants.
- Practical activities.
- Session notes.
- Evidence attachments.

Short informal training may be recorded as a single session without requiring a complete formal programme structure.

## 11. Supervised practical work

Supervised practical work is particularly important for machinery operators, mechanics, workshop trainees and other technical roles.

The system must distinguish between learning under supervision and permission to work independently.

### 11.1 Supervised activity record

Suggested fields:

- Supervised activity ID.
- Trainee person ID.
- Supervisor person ID.
- Activity or task.
- Machine or equipment ID, where applicable.
- Project or work location.
- Date and time.
- Duration.
- Work performed.
- Observations.
- Issues encountered.
- Training outcome.
- Follow-up requirements.

### 11.2 Direct supervision requirement

Where direct supervision is required, the designated experienced person must remain physically present throughout the relevant activity.

For example, a trainee operating heavy machinery must not be left operating independently merely because the experienced operator is temporarily elsewhere.

The record must identify the responsible supervisor.

The supervisor remains responsible for the supervision arrangement and must be competent and authorised for the activity.

### 11.3 Training progression

The system should allow management to review progression over multiple supervised activities.

Progression may include:

- Introduction and familiarisation.
- Basic supervised operation.
- Repeated practical exercises.
- Increasing task complexity.
- Assessment of work quality.
- Assessment of safety and judgement.
- Recommendation for independent assessment.

The system must not automatically grant independent operating authority after a specified number of training hours or sessions.

Final authorisation remains a separate management decision.

## 12. Qualifications and certificates

The system must record formal qualifications, training certificates and other relevant credentials.

Examples include:

- Trade qualifications.
- Mechanical certificates.
- Welding qualifications.
- Driving licences.
- Machinery operator licences.
- Safety training certificates.
- First-aid certificates.
- Specialist professional credentials.
- External training certificates.

### 12.1 Qualification record

Suggested fields:

- Qualification ID.
- Person ID.
- Qualification name.
- Qualification category.
- Issuing organisation.
- Certificate or licence number.
- Issue date.
- Expiry date, where applicable.
- Geographic or legal jurisdiction.
- Applicable activities.
- Verification status.
- Verification method.
- Verified by.
- Verification date.
- Supporting document reference.
- Record status.

The system must distinguish verified qualifications from documents that have merely been uploaded or reported by the individual.

### 12.2 Qualification verification

Where verification is required, the system should record:

- Original document inspected.
- Issuing organisation checked.
- Verification source.
- Verification date.
- Person responsible for verification.
- Verification outcome.
- Any unresolved concerns.

An unverified certificate must not automatically be treated as valid evidence.

### 12.3 Expiring qualifications

The system should support configurable reminders for qualifications and licences approaching expiry.

Notifications may be sent to:

- The individual.
- The relevant supervisor.
- The responsible Team Clerk.
- Management.

The notification process must follow DM-015.

An expired qualification must be clearly identified.

Whether expiry automatically suspends a particular company authorisation depends on the applicable legal and company requirements. The system must support this relationship without assuming every qualification has identical consequences.

### 12.4 Historical qualifications

Expired, superseded or withdrawn qualifications must remain in the person's historical record.

They must not be deleted simply because they are no longer current.

## 13. Professional and specialist experience

The system must distinguish formal qualifications from practical professional experience.

A person may have valuable specialist experience without holding a formal certificate.

Suggested experience record fields:

- Experience record ID.
- Person ID.
- Skill or activity.
- Equipment type or professional area.
- Employer or organisation, where appropriate.
- Approximate start and end dates.
- Experience duration, if known.
- Operating conditions or work environment.
- Nature of work performed.
- Reference or supporting evidence.
- Verification status.
- Recorded by.

Experience may be self-reported, supported by references or demonstrated through company work.

The system must identify the evidence basis rather than presenting all experience claims as equally verified.

## 14. Contractor and specialist operator records

Contractors and external specialists must be supported by the same competency framework where relevant.

Their professional history must not be confused with employee employment records.

For example, an external grader operator may have:

- Significant experience operating graders.
- A verified external qualification.
- Demonstrated ability on the company's equipment.
- A specific project engagement.
- A company authorisation with defined conditions.

The system should link contractor competency records to the contractor identity and relevant engagement records.

Where an external specialist works on multiple projects, their competency history should remain consolidated under the same identity.

## 15. Training requirements and development plans

The system may identify training needs arising from:

- New equipment.
- New operational methods.
- Changes in responsibilities.
- Competency gaps.
- Safety requirements.
- Expiring qualifications.
- Management development decisions.
- Employee requests.
- Performance observations.

### 15.1 Training requirement record

Suggested fields:

- Training requirement ID.
- Person ID or applicable role.
- Required competency.
- Reason for requirement.
- Priority.
- Requested by.
- Responsible person.
- Target date.
- Related project or department.
- Requirement status.
- Training programme reference.
- Outcome.

A training requirement is not itself evidence that training has occurred.

### 15.2 Development plan

A development plan may group several training requirements for an individual.

It should support:

- Current skill level.
- Target competency.
- Planned activities.
- Training responsibilities.
- Progress.
- Assessment outcomes.
- Completion status.

Development plans should remain practical and proportionate to the person's actual duties.

---

**End of Part 2 of 4**

**Document:** DM-018 — Training, Competency, Qualifications and Authorisations Data Model  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved
# Part 3 — Operational Authorisations, Restrictions, Suspension and Restoration

## 16. Operational authorisation framework

Operational authorisation represents explicit company permission for a person to perform a defined activity.

It is separate from experience, competency assessment and formal qualifications.

The system must support authorisations for:

- Heavy machinery operation.
- Vehicle operation.
- Workshop machinery and specialist tools.
- Electrical and mechanical activities.
- Welding and fabrication.
- Safety-related tasks.
- Specialist technical activities.
- Supervisory responsibilities.
- Other controlled operational duties.

Authorisations must identify exactly what the person is permitted to do and any applicable restrictions.

A general job title must not automatically grant permission to perform every activity associated with that occupation.

## 17. Authorisation record

Suggested fields:

- Authorisation ID.
- Person ID.
- Authorisation category.
- Authorised activity.
- Specific machine or equipment, where applicable.
- Applicable equipment type or class.
- Applicable site or operational scope.
- Authorisation level.
- Conditions and restrictions.
- Supporting competency references.
- Supporting qualification references.
- Granted by.
- Approval date.
- Effective start date.
- Expiry or review date, where applicable.
- Current status.
- Suspension or withdrawal reference, if applicable.

An authorisation may apply to a specific machine, a machine type or a defined activity.

The scope must be explicit enough to prevent users interpreting a limited permission as unrestricted authority.

## 18. Authorisation levels

The system should support different levels of permission.

Examples include:

- Familiarisation only.
- Training under direct supervision.
- Restricted operation.
- Independent operation.
- Specialist activity under defined conditions.
- Supervisory or instructional authority.

The exact levels may differ by activity.

For example, a trainee may be allowed to operate an excavator under direct supervision without being authorised to operate independently.

A mechanic may be competent to maintain a machine without being authorised to operate it.

The system must not assume that competence in one activity implies competence in another.

## 19. Machinery-specific authorisations

Machinery authorisations must link to the machinery records in DM-004.

The system must distinguish between:

- General experience with a machinery category.
- Demonstrated ability on a particular type or model.
- Company authorisation to operate a specific machine.
- Current machine assignment.
- Temporary operational restrictions.

For example, an operator may be experienced with Caterpillar excavators but have limited experience with an XCMG model.

The system should preserve brand and model experience where useful.

It must not assume that machines of the same general category are automatically interchangeable.

### 19.1 Operator competency and machine suitability

Machinery allocation must consider:

- The operator's demonstrated ability.
- Current authorisation.
- Machine characteristics.
- Project requirements.
- Working conditions.
- Relevant experience.
- Current operational restrictions.

The system should assist management but must not automatically assign an operator solely because a database record indicates a matching machine category.

Final allocation remains a management decision.

### 19.2 Temporary machine changes

Where an operator is moved temporarily to another machine, the system should record:

- Previous machine.
- New machine.
- Reason for change.
- Date and duration.
- Whether additional familiarisation is required.
- Applicable supervision.
- Person authorising the change.

A temporary assignment must not automatically create permanent authorisation.

## 20. Authorisation restrictions

An authorisation may have conditions or limitations.

Examples include:

- Restricted to a specific machine.
- Restricted to particular work conditions.
- Supervision required.
- Prohibited from certain operations.
- Limited to a particular project or location.
- Subject to a valid external licence.
- Restricted pending further assessment.

Restrictions must be clearly visible to authorised personnel responsible for work allocation.

The system must prevent restricted or suspended permissions from being presented as unrestricted authorisations.

## 21. Suspension and withdrawal

Authorisations may be suspended or withdrawn where operational, safety or qualification concerns arise.

Possible reasons include:

- Safety incident.
- Demonstrated unsafe operation.
- Loss of required qualification.
- Serious competency concern.
- Equipment misuse.
- Failure to comply with operational restrictions.
- Management review.
- Legal or regulatory requirement.

### 21.1 Suspension record

Suggested fields:

- Suspension ID.
- Authorisation ID.
- Person ID.
- Reason.
- Date and time.
- Suspended by.
- Scope of suspension.
- Immediate restrictions.
- Supporting evidence.
- Review requirements.
- Review date.
- Current status.

A suspension may apply to one activity or machine without automatically affecting unrelated authorisations.

### 21.2 Immediate suspension authority

The company must support immediate protective action where a person may present a safety or operational risk.

A Team Clerk may suspend or remove an operational authorisation immediately where required to protect people or equipment.

The suspension must be recorded and brought to management attention.

The General Managers retain authority over the subsequent review and restoration of company operating permissions.

### 21.3 Suspension visibility

Relevant supervisors and operational staff must be able to see that an authorisation is suspended or restricted.

They should see the operational restriction necessary to prevent an unauthorised assignment.

Sensitive investigation details must remain restricted to authorised management.

## 22. Restoration and reauthorisation

A suspended authorisation must not automatically become active after a fixed period.

Restoration requires an authorised decision.

Depending on the circumstances, management may require:

- Review of the incident or concern.
- Discussion with the individual.
- Additional training.
- Practical reassessment.
- Verification of qualifications.
- Confirmation that restrictions have been addressed.
- Updated operating conditions.

### 22.1 Restoration record

Suggested fields:

- Restoration ID.
- Previous suspension reference.
- Authorisation ID.
- Person ID.
- Review findings.
- Required corrective actions.
- Training or reassessment references.
- Restoration decision.
- Decision maker.
- Approval date.
- Effective date.
- New conditions or restrictions.

The system must retain the complete suspension and restoration history.

### 22.2 No automatic restoration

The system must not restore an authorisation simply because:

- A suspension has existed for a specified number of days.
- A person has completed a training session.
- A certificate has been uploaded.
- A supervisor has recommended restoration.

The required approval must be explicitly recorded.

## 23. Expiry and periodic review

Some authorisations may require expiry dates or periodic review.

Examples include permissions dependent on:

- External licences.
- Mandatory certification.
- Legal requirements.
- Periodic safety assessment.
- Specific operational conditions.

Other company authorisations may remain active until changed, suspended or withdrawn.

The system must support both arrangements.

A review reminder must not automatically suspend an authorisation unless the governing rule explicitly requires that outcome.

## 24. Assignment validation

Before assigning a person to controlled work, the application should check relevant competency and authorisation records.

It should identify:

- Missing authorisation.
- Suspended authorisation.
- Expired required qualification.
- Applicable restrictions.
- Required supervision.
- Conflicts with the proposed assignment.

The system should explain why an assignment is restricted.

It must not silently approve an assignment based only on a person's occupation or previous assignment.

Emergency arrangements must follow the company's safety procedures and applicable legal requirements.

---

**End of Part 3 of 4**

**Document:** DM-018 — Training, Competency, Qualifications and Authorisations Data Model  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved
# Part 4 — Reporting, Data Relationships, Governance and Implementation Requirements

## 25. Reporting and competency overview

The system must provide authorised management with a clear overview of employee and contractor skills, qualifications, training progress and operational authorisations.

The objective is to help management make informed workforce and operational decisions.

The system should support searches and reports by:

- Person.
- Employee or contractor category.
- Occupation.
- Skill or competency.
- Machinery type or individual machine.
- Qualification.
- Training programme.
- Authorisation.
- Camp or site.
- Department.
- Project.
- Authorisation status.

### 25.1 Individual competency overview

An individual profile should present:

- Main occupation or professional role.
- Relevant experience.
- Demonstrated competencies.
- Qualifications and verification status.
- Current authorisations.
- Restrictions and suspensions.
- Training completed.
- Training in progress.
- Outstanding competency requirements.
- Recent assessments.

The interface should distinguish clearly between verified and unverified information.

### 25.2 Management overview

Management reports should help identify:

- Available authorised operators.
- People requiring additional training.
- Expiring qualifications.
- Suspended or restricted authorisations.
- Training progression.
- Competency gaps.
- Specialist skills available within the company.
- External specialist capability.
- Competency coverage for planned projects.

The system must not automatically conclude that a person is suitable for a particular assignment merely because a skill or qualification appears in their profile.

### 25.3 Operational assignment checks

When a controlled activity is planned, the system should be able to identify whether the assigned person has the required authorisation.

The result should distinguish:

- Fully authorised.
- Authorised with restrictions.
- Supervision required.
- Qualification verification required.
- Assessment required.
- Not authorised.
- Authorisation suspended.

The system should provide a clear explanation rather than displaying only a generic warning.

## 26. Data relationships with other models

DM-018 must integrate with the wider Camp Operations Manager data architecture.

### 26.1 Core data model — DM-001

People, organisational structures, sites, camps and projects must use the common identity and relationship framework.

Competency records must not create duplicate person identities.

### 26.2 Employee and employment — DM-002

Employee competency profiles must link to permanent employee identity and employment history.

A change of occupation, camp or employment status must not erase previously acquired skills, qualifications or historical authorisations.

### 26.3 Project, workforce and scheduling integration — DM-003, DM-019 and DM-020

Project-team appointments under DM-003 and workforce matching and allocation under DM-019 may use competency and authorisation information to help management select suitable personnel.

DM-020 may define the competency and authorisation requirements for an operational task. DM-018 remains authoritative for the employee's competency evidence, qualifications, training and authorisation status.

The system must distinguish a competency match or proposed assignment from a confirmed workforce allocation under DM-019. A project-team appointment under DM-003 is a separate responsibility and does not itself confirm a daily workforce allocation.

### 26.4 Machinery and maintenance — DM-004

Machinery operation authorisations must link to relevant machinery records.

Mechanic competencies, maintenance skills and technical experience must also be represented.

The system must distinguish permission to operate machinery from competence to maintain or repair it.

### 26.5 Health, safety and incidents — DM-008

Safety incidents and relevant investigations may result in a competency review or authorisation restriction.

Only authorised users may access restricted investigation and health information.

The competency model must not become a duplicate medical-record system.

### 26.6 Documents and records — DM-014

Certificates, licences, training documents, assessment forms, photographs and other supporting evidence must use the central document and attachment model.

### 26.7 Notifications and events — DM-015

Training reminders, qualification expiry warnings, review reminders and authorisation-related alerts must use the central notification and event framework.

### 26.8 User accounts and permissions — DM-016

Access to competency information, assessment records and authorisation administration must follow the central role and permission model.

### 26.9 Configuration and reference data — DM-017

Skill categories, competency classifications, training types, assessment methods, authorisation levels and status values must use the common configuration and reference data framework.

### 26.10 Workforce planning — DM-019

DM-019 uses competency, qualification and authorisation information to assess workforce suitability and availability. It must reference the authoritative evidence and status maintained by DM-018 rather than create duplicate competency or authorisation records.

### 26.11 Operational scheduling — DM-020

DM-020 may specify the competency, qualification or authorisation required for an operational plan, activity or task. It must reference the relevant requirements and employee evidence maintained by DM-018. Task assignment and workforce allocation remain governed by DM-020 and DM-019 respectively.

### 26.12 Company competency and authorisation definitions

DM-018 owns the company-controlled definitions used to describe competencies and operational authorisations. Each definition has a company-unique code, name, classification or scope, description where needed, and active/inactive status.

Task requirements in DM-020 reference these definitions. Retiring a definition prevents it from being selected for new requirements but does not erase historical references. The definition itself is not an employee assessment, certificate, qualification, training event or authorisation grant.

The initial backend implementation provides the company competency and authorisation definition catalogues, task-specific workforce requirements, append-only employee competency assessments, operational authorisation grants and decision history, qualification records with verification and lifecycle history, practical experience records with review history, and the initial training programme/session/participation and supervised-work register described in sections 26.13–26.17.

Competency categories, competency levels and authorisation levels must ultimately use controlled reference values maintained through DM-017 rather than unconstrained free text.

### 26.13 Initial employee competency assessment records

The initial employee competency evidence implementation adds append-only assessment records linked to an employee and a company competency definition. Each assessment records its assessment date/time, method, outcome, optional assessed level, observed conditions, findings, competency limitations, recommended development, follow-up action, evidence summary, next review date and authenticated assessor.

A new assessment links to the previous assessment for the same employee and competency. The history is never overwritten or deleted. The latest recorded assessment may be presented as the current profile result, while the complete history remains available to authorised management.

Only active employees and active competency definitions may receive a new assessment. Historical assessments remain readable after an employee is deactivated or a definition is retired. Assessment outcomes and competency levels do not grant operational authorisation and do not themselves establish a qualification or licence.

The initial evidence summary is narrative only. Actual photographs, documents and other attachments must be linked through DM-014 when that integration is implemented. Assessed level values remain uppercase codes pending controlled DM-017 reference data.

The initial backend uses separate `competency_evidence.read` and `competency_evidence.manage` permissions, granted at company scope only. The existing `competencies.read/manage` permissions continue to govern the company definition catalogue and do not grant access to individual employee assessment histories.

Not yet implemented under DM-018: controlled competency, qualification and authorisation categories/levels through DM-017; DM-014 evidence attachments; training requirement/development-plan workflow; specific-machine grants after DM-004 machine identity; and delegated Team Clerk suspension through site/project-scoped permissions. Automatic assignment validation is also subsequent work. Suitability matching must not be enabled until the relevant evidence and authorisation records are authoritative.

### 26.14 Initial employee operational authorisation records

The initial employee authorisation implementation adds a grant record linked to one employee and one company authorisation definition. The definition determines the scope type. Initial supported scopes are activity and equipment type using a scope code, or a specific company site or project using company-safe foreign keys. Activity and equipment-type scope codes remain controlled by future DM-017 reference data.

Specific-machine grants are deliberately not supported until DM-004 provides authoritative machine identity. The system must not store a machine identifier as an unvalidated generic text or UUID reference.

A grant records its authorisation level, effective start date, optional expiry date, conditions, restrictions, optional supporting competency assessment, grant reason, grantor and grant timestamp. A supporting competency assessment is evidence for the management decision; it does not automatically create or approve the grant.

Grant, suspension, restoration and withdrawal actions each create an append-only event containing the event type, timestamp, effective date, reason and responsible user. The grant record retains the current stored status. Its effective status is derived from the stored status and effective/expiry dates, distinguishing active, not-yet-effective, expired, suspended and withdrawn. Expiry does not silently rewrite the grant or its history.

Overlapping active or suspended grants for the same employee, definition and exact scope are rejected. A suspended grant may be restored only while it has not expired. A withdrawn grant cannot be restored; a new grant and decision are required. Every decision requires a reason and is audited.

The initial backend uses separate company-scope permissions for reading, granting, suspending, restoring and withdrawing authorisations. Delegated Team Clerk suspension is not yet enabled because the current endpoints require company-wide permission. Site/project-scoped suspension authority must be implemented before granting Team Clerks this capability. The General Managers retain restoration authority.

The initial implementation does not yet provide qualification verification, training evidence, automatic assignment validation or specific-machine authorisations. DM-019 must not treat an authorisation as a workforce allocation or automatically assign a person to work.

### 26.15 Initial employee qualification and certificate records

The initial qualification implementation adds an employee qualification register linked to the existing employee identity. A record captures qualification name, company category code, issuing organisation, certificate or licence number where available, issue and expiry dates, jurisdiction, applicable activities, narrative evidence summary, recording authority and timestamp.

A newly recorded qualification begins as unverified. Uploading or reporting a certificate is not verification. Verification decisions are append-only events and record the outcome (verified, not verified or requires follow-up), verification method, whether the original document was inspected, whether the issuing organisation was checked, the verification source, unresolved concerns, event time and authenticated verifier. The current verification status is derived from the latest recorded verification decision; earlier decisions remain in history.

Qualification validity is distinct from verification. The API reports current, expired, not-yet-issued or undated validity separately from verification status. Expiry is derived from the recorded dates and does not silently rewrite the record or automatically suspend a related company operational authorisation. Any consequence for an authorisation must follow the applicable legal and company rule.

Qualification records may be superseded by a replacement record for the same employee, or withdrawn with a recorded reason. Both actions preserve append-only event history. A superseded record links to its replacement. Superseded and withdrawn records remain visible as historical records; there is no hard-delete or restoration workflow. Corrections and renewals are represented by a new record and an explicit supersede decision rather than overwriting the original credential details.

The initial API supports record creation, listing, verification history, superseding, withdrawal and event-history retrieval. New records require an active employee. The initial endpoints use company-scope permissions qualification_records.read, qualification_records.manage, qualification_records.verify and qualification_records.withdraw. Project-scoped access is deferred until it can be aligned with DM-019 workforce allocations.

The initial evidence summary is narrative only. Actual certificates, licence scans and other supporting files must be linked through DM-014 when that integration is implemented. Qualification category codes remain uppercase text pending controlled DM-017 reference data. Qualification verification does not itself establish competency or grant operational authorisation, and no automatic suitability matching is enabled.

### 26.16 Initial employee practical experience records

The initial experience implementation adds practical and professional experience records linked to the existing employee identity. Records capture skill or activity, equipment type or professional area, employer or organisation where known, approximate start and end dates, whether the experience is current, duration in months where known, operating conditions, work performed, evidence summary, recording authority and timestamp.

Each record identifies its evidence basis as self_reported, reference_supported, company_observed or external_documented. These classifications are not interchangeable and do not automatically establish competence or qualification. A newly recorded experience entry begins as unreviewed.

Experience reviews are append-only events. They record an outcome of corroborated, not_corroborated, disputed or requires_follow_up, the review method, source where applicable, findings, review time and authenticated reviewer. The current review status is derived from the latest recorded review; previous review decisions remain in history.

Experience records are immutable after creation. An inaccurate or inappropriate entry may be withdrawn with a reason, actor and timestamp. Withdrawal is preserved as an event and does not delete the original record. Withdrawn entries cannot receive further reviews. A new record must be created for corrected information.

The initial API supports record creation and listing, review decisions, withdrawal and event-history retrieval. New records require an active employee. Separate company-scope permissions are used: experience_records.read, experience_records.manage, experience_records.review and experience_records.withdraw. Project-scoped access is deferred until it can align with DM-019 workforce allocations.

Experience records and review outcomes are evidence inputs only. They do not create competency assessments, formal qualifications, operational authorisations or workforce allocations. Automatic suitability matching remains disabled. The initial evidence summary is narrative; actual supporting documents and references must be linked through DM-014 when implemented.


### 26.17 Initial training and supervised practical-work records

The initial training register adds company-scoped training programmes, dated sessions, employee participation and per-session attendance. Programmes identify their code, name, category, provider type, optional provider and location, planned date range, optional competency definition, responsible employee and initial status. Programme codes are unique within a company. New programmes begin as draft, planned or in-progress; completed and cancelled states cannot be assigned at creation. Programme status transitions are controlled and append-only: draft to planned/cancelled, planned to in-progress/cancelled, and in-progress to completed/cancelled. Completion is blocked until at least one session has been recorded, all sessions have ended, and every participant has a final outcome or withdrawal. Terminal programme states cannot be reopened.

Sessions belong to one programme and record their start/end timestamps with timezone, duration, subject, location, practical activities and notes. Exactly one trainer source is required: an active company employee or a named external trainer. Session dates must fall within the programme's planned date range where one is specified. Sessions cannot be added to completed or cancelled programmes.

Participation links one employee to one programme and is unique for that employee/programme pair. The record captures enrolment date, current participation status, outcome, comments and an optional practical competency assessment belonging to the same employee and company. A completed or unsuccessful participation requires an outcome. A participant may be finalised only from enrolled to completed, unsuccessful or withdrawn, with a mandatory reason and append-only event history. Completion requires attendance at at least one session; an unsuccessful outcome requires an attendance record. Finalised participation cannot be reopened through the API. Session attendance is separately recorded for each participant and session as attended, partially attended or absent. The database enforces that the session and participation belong to the same programme. Duplicate attendance entries are rejected. Attendance can only be recorded after the session has ended.

The first supervised practical-work register records the trainee, supervisor, supervisor's authorisation, activity code and description, optional project/site/task/programme/participation/competency references, actual time period, duration, work performed, observations, issues, outcome and follow-up requirements. The trainee and supervisor must be different active employees. The nominated supervisor must hold an active company authorisation that was effective for the full recorded work period and whose scope matches the activity, site or project recorded. Equipment-type supervision is deferred until DM-004 provides authoritative equipment classification. Direct supervision is an explicit mandatory confirmation. The task reference, when supplied, must belong to the selected project and company; programme participation must belong to the trainee and selected programme.

Training and supervised-work records are audited and use separate `training_records.read` and `training_records.manage` company-scope permissions. The initial implementation does not create competency assessments or independent authorisations automatically. Training attendance, programme completion and supervised hours are evidence inputs only. Programme and participation lifecycle transition endpoints, append-only transition history, attachments through DM-014, notifications through DM-015 and controlled categories through DM-017 remain follow-on work. These records are not yet used to infer workforce availability or suitability.

## 27. Data protection and historical integrity

Competency and authorisation records may influence employment, safety and operational decisions.

They must therefore be accurate, traceable and appropriately protected.

The system must:

- Preserve historical assessment results.
- Retain previous authorisation decisions.
- Record changes and their reasons.
- Identify the person responsible for each decision.
- Restrict sensitive information to authorised users.
- Prevent ordinary users from modifying approved assessments.
- Preserve supporting evidence.
- Distinguish fact, observation, opinion and unverified claims.

Where an assessment or decision is disputed, the system should permit a documented review or correction without silently rewriting the original record.

Corrections must preserve the original entry and identify the person making the correction.

## 28. Offline operation and synchronisation

Training and competency records must support offline operation.

Authorised devices may record:

- Training sessions.
- Practical observations.
- Assessment results.
- Supporting photographs.
- Supervisor recommendations.
- Proposed restrictions.
- Training completion.

The application must preserve the originating user, device and event time.

Where an offline record requires approval, it must remain pending until the appropriate authorised person confirms it.

An offline recommendation must not automatically grant, restore or extend an operational authorisation.

Synchronisation must preserve record history and prevent duplicate assessments or conflicting authorisation decisions.

## 29. Implementation requirements

The implementation must provide:

1. A consolidated competency profile for each employee and relevant contractor.
2. Separate records for experience, competence, qualifications and authorisations.
3. Support for formal and informal training.
4. Practical supervised-work records.
5. Training progression and development plans.
6. Qualification and licence records, verification history and expiry status (initial employee register implemented; attachment and notification integration remains).
7. Expiry tracking and reminders through DM-015 (notification workflow remains).
8. Machine-specific and activity-specific authorisations.
9. Defined restrictions and supervision requirements.
10. Suspension and restoration workflows.
11. Historical assessment and decision records.
12. Evidence attachments through DM-014.
13. Integration with project and machinery assignment workflows.
14. Role-based access and management approval.
15. Offline recording and safe synchronisation.
16. Reporting for workforce planning and competency coverage.

The final database schema, assessment interface and authorisation workflow will be determined during technical design.

## 30. Open design matters

The following matters require further review:

- Final competency categories and levels.
- Which activities require formal assessment.
- Which external qualifications must be verified.
- Which authorisations require expiry dates.
- Which activities require periodic reassessment.
- Detailed approval workflows for different authorisation types.
- Exact assignment-blocking rules.
- Contractor competency verification requirements.
- Standard reporting formats.
- Any applicable statutory or industry-specific requirements.

These matters should be resolved with appropriate management and technical input before implementation.

## 31. Completion criteria

The model will be considered sufficiently defined for technical design when:

- Experience, competence, qualification and authorisation are clearly separated.
- Training and supervised work can be recorded.
- Practical assessments and supporting evidence can be retained.
- Authorisations have defined scope and conditions.
- Restrictions, suspensions and restoration are controlled.
- Qualification expiry and verification are supported.
- Employee and contractor identities are correctly linked.
- Historical records remain intact.
- Management can review competency and authorisation coverage.
- All access and approval requirements are enforced consistently.

---

**End of Part 4 of 4**

**Document:** DM-018 — Training, Competency, Qualifications and Authorisations Data Model  
**Document ID:** DM-018  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Completion:** All four parts drafted; subject to future technical review and formal approval.


The recorded `next_review_date` is an optional assessment follow-up field. Machinery assignment roster filters may expose its inclusive date range for the exact assessment linked to an operator or nominated-supervisor authorisation grant. A missing review date is not inferred or calculated, and the filter does not itself create a review schedule or notification.


## Supervised-work temporal eligibility and safety controls — 2 January 2027

Supervised practical work is validated against the actual UTC work interval, not merely the supervisor's current authorisation status. The supervisor's append-only `EmployeeAuthorisationEvent` stream is evaluated at the work interval: a later suspension or withdrawal does not invalidate work completed before that event, while a suspension or withdrawal during the interval prevents the record. The authorisation row is locked while its event history is evaluated so concurrent suspension/restoration cannot race the work record.

The trainee and supervisor employee rows are locked together in ascending employee-ID order. This prevents reciprocal supervised-work submissions from acquiring the same employee rows in opposite orders. Employee-target safety restriction creation uses the same deterministic employee-row order.

Both trainee and supervisor are checked for `employee_task_restricted` and `activity_suspended` restrictions whose effective intervals overlap the supervised-work period. Cleared and expired restrictions remain relevant to historical work if their effective period overlapped the recorded work; restrictions cleared or expired before the work began do not block it. Restriction lookup locks matching restriction rows during the work-record decision.
