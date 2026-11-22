# UI-014 — Visitor Management, Site Access and Security Administration Interface Design

**Document ID:** UI-014  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Document type:** User Interface Design Specification  
**Scope:** Visitor registration, site access, external personnel, access authorisation, security administration and visitor history.

# Part 1 — Visitor Registration, Site Access and Access Control

## 1. Purpose

This document defines the user interface requirements for managing visitors, external personnel and access to company sites and facilities.

The interface should provide a practical way to record who enters company premises, why they are visiting, who is responsible for them and when they leave.

It should help authorised personnel maintain an accurate record of site access without creating unnecessary administrative work or obstructing legitimate operations.

## 2. Design principles

The visitor and site access interface should follow these principles:

- Simple and quick visitor registration.
- Clear identification of the person and organisation.
- Traceable access authorisation.
- Accurate arrival and departure records.
- Clear distinction between employees, contractors and visitors.
- Appropriate restrictions for sensitive areas.
- Protection of personal information.
- Integration with existing employee, contractor and project records.
- Practical operation on desktop and mobile devices.
- Offline operation with later synchronisation.

The system should support security administration without assuming that every site has electronic gates, access cards or automated surveillance.

## 3. Intended users

The interface may be used by:

- General Managers.
- Authorised security personnel.
- Reception or administrative personnel, where applicable.
- Camp administrators.
- Authorised project and site personnel.
- Contractor coordinators.
- Other personnel specifically authorised to manage site access.

Access should be assigned according to actual responsibilities.

A person who can register a visitor should not automatically receive permission to approve access to restricted areas.

## 4. Site access dashboard

The site access dashboard should provide an overview of current and recent site access activity.

It should display:

- Visitors currently recorded on site.
- Expected arrivals.
- Recent departures.
- Visitors awaiting approval.
- Contractors and external personnel on site.
- Outstanding visitor check-outs.
- Active access restrictions.
- Reported security incidents.
- Access records requiring attention.

The dashboard should allow filtering by:

- Camp or site.
- Date and time.
- Visitor category.
- Organisation.
- Access status.
- Host or responsible person.
- Restricted area, where applicable.

Both General Managers should have company-wide visibility.

Critical security alerts should remain visible regardless of ordinary dashboard filters.

## 5. Site register

The system should maintain a register of company sites and controlled access locations.

Each site should have a unique identifier.

The record should include:

- Site name.
- Site reference.
- Physical location.
- GPS coordinates, where verified.
- Site description.
- Responsible management contact.
- General operational status.
- Access arrangements.
- Relevant photographs and documents.

Where a company operates several camps or work locations, each should be represented separately.

The system should not assume that all sites have the same access arrangements.

## 6. Access points

The system should support recording known access points where useful.

Examples may include:

- Main entrance.
- Vehicle entrance.
- Pedestrian entrance.
- Warehouse access.
- Workshop access.
- Residential area access.
- Other controlled entry points.

Each access point may have:

- Name or reference.
- Site.
- Physical location.
- Description.
- Operating arrangements.
- Responsible personnel.
- Relevant access restrictions.

An access point may be recorded even where access is managed manually.

The system must not imply that electronic access-control equipment exists unless such equipment has actually been installed and integrated.

## 7. Visitor categories

The system should support configurable visitor categories.

Possible categories include:

- Business visitor.
- Supplier representative.
- Contractor.
- Consultant.
- Government or regulatory representative.
- Customer or client.
- Personal visitor.
- Other authorised external person.

Employees should remain registered through the central employee system.

Contractors with existing company engagement records should link to those records rather than be registered as unrelated new identities for every visit.

## 8. Visitor identity record

A visitor record should capture the information needed to identify the person and manage their visit.

Depending on the visitor category and company requirements, this may include:

- Full name.
- Organisation.
- Visitor category.
- Contact information, where required.
- Identification document type and reference, where authorised and necessary.
- Person or department being visited.
- Visit purpose.
- Expected arrival.
- Expected departure.
- Relevant notes.

The system should collect only the information necessary for the visit.

Sensitive identification information should be protected by appropriate permissions.

The system should not require unnecessary copies of identity documents for ordinary visits.

## 9. Existing visitor records

Where a person visits repeatedly, authorised personnel should be able to find and reuse their existing visitor record.

The system should avoid creating duplicate identities.

Previous visit history may be displayed to authorised personnel where operationally relevant.

Old visitor records should not automatically grant permission for a new visit.

Each visit should have its own authorisation and arrival/departure record.

## 10. Host and responsible person

Every visitor should have an identified host or responsible company contact.

The record should include:

- Host identity.
- Department or project.
- Contact method, where available.
- Visit purpose.
- Responsibility for receiving or accompanying the visitor.

The host should be identifiable through the central employee register.

Where the host changes, the system should preserve the change history.

A visitor should not remain assigned to an unavailable or departed host without an authorised alternative arrangement.

## 11. Visit requests and approval

The system should support advance visit requests.

A request may include:

- Visitor identity.
- Organisation.
- Purpose.
- Site.
- Expected arrival and departure.
- Host.
- Areas to be visited.
- Vehicle details, where relevant.
- Special requirements.

Suggested statuses include:

- Draft.
- Submitted.
- Awaiting approval.
- Approved.
- Rejected.
- Cancelled.
- Expired.

Approval authority should be configurable according to site and visit type.

The system should not automatically approve a visit merely because the host has submitted a request.

## 12. Visitor arrival and check-in

The arrival interface should be simple enough for authorised personnel to use quickly.

At arrival, the system should allow the user to:

1. Find an existing visit request or visitor record.
2. Confirm the visitor's identity.
3. Confirm the host or responsible person.
4. Verify that required approval exists.
5. Record actual arrival date and time.
6. Record any required access briefing or acknowledgement.
7. Confirm the visitor's current status as on site.

Where no advance request exists, an authorised user should be able to create a visit record and obtain the required approval.

The system should preserve the difference between an expected arrival and an actual recorded arrival.

## 13. Visitor departure and check-out

The system should allow authorised personnel to record visitor departure.

The departure record should include:

- Visitor.
- Site.
- Visit reference.
- Actual departure date and time.
- Person recording the departure.
- Relevant notes, where necessary.

The visitor status should then change from on site to departed.

The system should identify visits where a departure has not been recorded by the expected time.

It should not automatically assume that a visitor has left merely because the planned departure time has passed.

## 14. Current site occupancy

The dashboard should provide a reliable list of visitors and external personnel currently recorded on site.

The list should distinguish:

- Employees.
- Contractors.
- Visitors.
- Other authorised external personnel.

It should display the person's name, organisation where relevant, host, arrival time and current access status.

This information may assist management during an emergency or evacuation.

The system must clearly indicate when records are incomplete or have not synchronised from an offline device.

A visitor list must not be presented as a guaranteed real-time physical headcount unless the underlying access process can support that claim.

## 15. Acceptance criteria

The first part of the visitor and site access interface should be tested to confirm that:

- Sites and access points can be registered.
- Visitor categories are configurable.
- Visitor identities can be recorded and reused.
- Existing employee and contractor records can be linked.
- Every visit has an identified host.
- Advance visit requests can be submitted.
- Approval status is clear.
- Actual arrival and departure can be recorded.
- Current recorded site occupancy can be viewed.
- Missing departures generate appropriate warnings.
- Personal information is protected.
- The interface does not imply unsupported electronic access or surveillance capabilities.

**End of Part 1 of 4.**

# Part 2 — Access Permissions, Contractors, Vehicles and Restricted Areas

## 16. Purpose

This section defines the interface requirements for managing visitor access permissions, contractor access, vehicle entry and restricted areas.

The system should allow authorised personnel to establish what access has been approved, where it applies and for how long.

It should support practical security administration without introducing unnecessary restrictions on legitimate operational activity.

## 17. Access permissions

A visit may require permission to enter a particular site, building or area.

The system should support access permissions based on:

- Site.
- Building or facility.
- Restricted area.
- Visit purpose.
- Visitor category.
- Approved date and time.
- Responsible host.
- Additional conditions.

Access should be limited to what has been authorised.

Approval to enter a site should not automatically grant access to every building or restricted area within it.

## 18. Restricted areas

The system should allow authorised management to define restricted areas.

Examples may include:

- Warehouses.
- Workshops.
- Fuel storage areas.
- Administrative offices.
- Residential areas.
- Medical facilities.
- Other sensitive operational locations.

Each restricted area should have:

- Name or reference.
- Site.
- Physical location.
- Description.
- Access requirements.
- Authorised approving roles.
- Relevant safety or security instructions.

The system should not assume that all restricted areas require electronic access-control equipment.

Where access is managed manually, the record should still identify the approval and the person responsible for supervising the visit.

## 19. Access authorisation record

An access authorisation should identify:

- Visitor or external person.
- Site and permitted areas.
- Purpose.
- Validity period.
- Authorising person.
- Host or escort.
- Conditions of access.
- Relevant acknowledgements.
- Current status.

Suggested statuses include:

- Pending.
- Approved.
- Active.
- Suspended.
- Expired.
- Revoked.
- Completed.

The system should preserve the history of changes to an authorisation.

An expired or revoked authorisation must not be treated as valid.

## 20. Temporary access

The system should support temporary access permissions for specific activities.

Examples include:

- A supplier delivering materials.
- A contractor performing a repair.
- A consultant visiting a project.
- An inspection by an external authority.
- A short-term technical assignment.

Temporary access should have a defined validity period or event-based end point.

The system should make expired permissions visible.

Renewal should require an authorised decision rather than happen automatically.

## 21. Contractor registration

Contractors should be linked to the central contractor and external-person records where available.

A contractor organisation record may include:

- Organisation name.
- Main contact.
- Contact details.
- Relevant engagement reference.
- Responsible company representative.
- Supporting documents.
- General status.

Individual contractor personnel should have their own identity records linked to the organisation.

The system should avoid creating duplicate contractor identities for repeated site visits.

## 22. Contractor access requirements

Contractor access may require additional checks according to the nature of the work.

Examples may include:

- Approved engagement.
- Relevant qualifications.
- Site induction.
- Safety briefing.
- Work authorisation.
- Required permits.
- Equipment or vehicle information.
- Responsible company supervisor.

The interface should display the relevant requirements and their status.

The system should not invent qualification or permit requirements. These should be defined by authorised management and applicable company procedures.

## 23. Contractor work and project links

Where a contractor visits to perform work, the visit should link to the relevant project, maintenance task or service engagement.

The record may include:

- Project or work reference.
- Work description.
- Responsible Team Leader or contact.
- Approved work location.
- Expected duration.
- Relevant access limitations.
- Completion or departure information.

This should help management understand why the contractor is on site without duplicating the authoritative project or maintenance record.

## 24. Vehicle entry

The system should support recording vehicles entering or leaving a site where this is part of the company's access procedure.

Vehicle information may include:

- Registration number.
- Vehicle type.
- Organisation or owner.
- Driver.
- Visit reference.
- Purpose.
- Arrival time.
- Departure time.
- Cargo or delivery reference, where relevant.

The vehicle should link to an existing company fleet record when it is a company vehicle.

External vehicles should be associated with the visitor, supplier or contractor record where possible.

The system should not assume automatic number-plate recognition.

## 25. Vehicle and cargo access

Where vehicles transport materials, tools or equipment, the system may record relevant entry and exit information.

This may include:

- Description of goods.
- Delivery or collection reference.
- Quantity, where relevant.
- Responsible supplier or contractor.
- Receiving person.
- Relevant photographs.
- Discrepancy or damage report.

Detailed stock receipt and delivery confirmation should remain in the purchasing and inventory modules.

The access interface should link to those records rather than create a second stock transaction.

## 26. Visitor identification and badges

Where company procedures require visitor identification badges, the interface should support recording their issue and return.

A record may include:

- Badge identifier.
- Visitor.
- Visit reference.
- Issue date and time.
- Issuing person.
- Return date and time.
- Missing or damaged status.

The system should support manual badge allocation.

It must not assume that badges are electronic or connected to automated access-control equipment.

## 27. Escorts and supervision

Some visits may require a company representative to accompany the visitor.

The visit record should identify:

- Responsible escort.
- Visitor or group covered.
- Permitted areas.
- Start and end of supervision, where recorded.
- Any change of responsible person.

Where an escort changes, the history should be preserved.

The system should not assume that all visitors require an escort. This should depend on the approved access conditions.

## 28. Site induction and acknowledgements

The interface should support recording completion of relevant site induction or safety briefings.

An acknowledgement record may include:

- Visitor.
- Briefing or instruction reference.
- Date and time.
- Person providing the briefing.
- Language used.
- Acknowledgement status.
- Supporting document, where relevant.

Where visitors do not understand the language used, an appropriate explanation or translation should be provided.

The system should not treat a simple electronic acknowledgement as proof that a person fully understood a safety instruction.

Important safety instructions should be communicated in a language and format the visitor can understand.

## 29. Access suspension and revocation

Authorised personnel should be able to suspend or revoke access permissions when necessary.

Possible reasons include:

- Expired engagement.
- Safety concern.
- Security concern.
- Breach of access conditions.
- Incorrect or incomplete authorisation.
- Management decision.

The record should identify:

- Affected person.
- Site or area.
- Reason.
- Effective date and time.
- Authorising person.
- Review or reinstatement conditions, where applicable.

The system should preserve the original authorisation and its history.

## 30. Acceptance criteria

The access permission and contractor interface should be tested to confirm that:

- Access can be limited to specific sites and areas.
- Restricted areas can be defined.
- Authorisations have clear validity periods.
- Temporary permissions can be managed.
- Contractors link to existing records.
- Contractor qualifications and induction status can be reviewed where required.
- Contractor visits link to relevant projects or work.
- Vehicle entry and departure can be recorded.
- Cargo access links to delivery records.
- Visitor badges can be tracked where used.
- Escort arrangements can be recorded.
- Site induction and acknowledgements can be documented.
- Access can be suspended or revoked by authorised personnel.
- Access changes remain auditable.
- Unsupported electronic access-control capabilities are not implied.

**End of Part 2 of 4.**
# Part 3 — Security Incidents, Emergency Response and Security Administration

## 31. Purpose

This section defines the interface requirements for recording security incidents, responding to access-related problems and supporting site security administration.

The system should provide a reliable record of reported events and management actions.

It should support security personnel and management without pretending to replace physical security measures or emergency services.

## 32. Security overview

The security dashboard should provide a practical overview of current security-related matters.

It may display:

- Visitors currently recorded on site.
- Outstanding visitor check-outs.
- Active access restrictions.
- Visitors awaiting approval.
- Contractors currently recorded on site.
- Reported security incidents.
- Unresolved access issues.
- Security instructions requiring acknowledgement.
- Relevant emergency notices.

The dashboard should distinguish confirmed records from reports awaiting verification.

Critical incidents should remain visible to authorised management until appropriately addressed.

## 33. Security incident reporting

Authorised personnel should be able to report security incidents quickly.

Examples may include:

- Unauthorised access.
- Attempted entry into a restricted area.
- Missing visitor or contractor.
- Lost access badge or key.
- Suspicious activity.
- Damage to security-related property.
- Theft or suspected theft.
- Threatening behaviour.
- Other security concerns.

The report should support:

- Date and time.
- Site and location.
- Persons involved, where known.
- Description.
- Reporter.
- Photographs.
- Voice report.
- Immediate action taken.
- Witnesses, where applicable.

Reports should link to the central Health, Safety and Incident Management module where appropriate.

## 34. Incident status and follow-up

Security incidents should have clear statuses.

Suggested statuses include:

- Reported.
- Acknowledged.
- Under review.
- Investigation in progress.
- Action required.
- Resolved.
- Closed.

The record should identify the person responsible for follow-up.

Important incidents should remain visible until management has addressed them.

Closing an incident should not delete its original report or investigation history.

## 35. Unauthorised access

The system should provide a way to record suspected or confirmed unauthorised access.

The report should identify:

- Location.
- Date and time.
- Nature of the access.
- Person involved, if known.
- Access permission status.
- Immediate response.
- Management notification.
- Follow-up action.

The system should distinguish between a suspected event and a verified incident.

It should not automatically accuse a person or classify an event as misconduct without appropriate review.

## 36. Missing visitors and overdue departures

The dashboard should identify visitors whose departure has not been recorded.

Authorised personnel should be able to:

- Contact the host.
- Verify whether the visitor has left.
- Record the confirmed departure.
- Record a correction where the original departure was missed.
- Escalate unresolved concerns.

The system should preserve the difference between an administrative omission and a genuine missing-person concern.

It must not automatically classify every overdue check-out as an emergency.

## 37. Emergency site occupancy information

The system should provide authorised management with an accessible list of people recorded on site.

This may assist during:

- Fire.
- Evacuation.
- Serious accident.
- Severe weather.
- Other emergency situations.

The list should include the available employee, contractor and visitor records.

The interface must clearly display the time of the latest successful synchronisation and any known gaps.

A recorded occupancy list is an administrative aid, not a guaranteed live headcount.

Emergency personnel should verify physical conditions and actual occupancy as part of the response.

## 38. Emergency contacts and instructions

The interface should provide access to relevant emergency contact information and approved instructions.

This may include:

- General emergency contacts.
- Company management contacts.
- Site-specific responsible personnel.
- Medical response arrangements.
- Fire response instructions.
- Evacuation information.
- Other approved emergency procedures.

Emergency information should be available on authorised devices even when internet connectivity is unavailable, subject to secure local storage.

Outdated or unverified emergency arrangements should be clearly identified.

## 39. Security instructions and notices

Authorised management should be able to publish security-related instructions.

Examples may include:

- Temporary access restrictions.
- Changes to visitor procedures.
- Restricted-area notices.
- Emergency arrangements.
- Specific site security warnings.

Instructions should identify:

- Issuing person.
- Date and time.
- Affected site or area.
- Intended recipients.
- Effective period, where applicable.
- Required acknowledgement.

Important instructions should remain visible until acknowledged or withdrawn.

The system should preserve the original instruction and its distribution history.

## 40. Lost keys, badges and access items

The interface should support reporting lost, stolen or damaged access items.

A report should include:

- Item identifier.
- Person responsible.
- Date and time reported.
- Last known use, where available.
- Circumstances.
- Immediate action.
- Replacement or cancellation status.

Where an item provides access to a restricted area, authorised personnel should be able to record the necessary protective action.

The system should preserve the history of issued, returned, lost and replaced items.

## 41. Security personnel records

Where security personnel are employees or contractors, their identities should link to the appropriate central records.

The interface may provide access to relevant information such as:

- Assigned site.
- Current duty assignment.
- Authorised responsibilities.
- Relevant training or qualifications.
- Contact details.
- Assignment history.

It should not create duplicate employee or contractor identities.

Personnel records and employment matters should remain in their respective authoritative modules.

## 42. Security patrols and checks

Where management decides to record patrols or routine security checks, the system should support simple activity records.

A record may include:

- Person performing the check.
- Site or area.
- Date and time.
- Activity performed.
- Observations.
- Defects or incidents identified.
- Photograph or voice report.

The system should not assume that electronic checkpoints, GPS patrol tracking or automated monitoring equipment exists.

A manually recorded check must be identified as such.

## 43. Privacy and incident confidentiality

Security records may contain sensitive personal information.

Access should be limited to authorised personnel.

The system should distinguish ordinary visitor administration from confidential security investigations.

Reports should not expose witness statements, sensitive incident details or personal information to users who do not require access.

All access to particularly sensitive records should follow the common permissions and audit architecture.

## 44. Acceptance criteria

The security and emergency interface should be tested to confirm that:

- Security incidents can be reported quickly.
- Reports support photographs and voice descriptions.
- Suspected and verified events remain distinguishable.
- Incident ownership and follow-up are visible.
- Missing check-outs can be investigated.
- Current recorded site occupancy is accessible to authorised personnel.
- Occupancy information shows its synchronisation status.
- Emergency contacts and instructions can be accessed offline.
- Security notices can be issued and acknowledged.
- Lost keys and badges can be recorded.
- Security personnel link to existing employee or contractor records.
- Optional patrol and check records are supported.
- Confidential incident information is protected.
- No unsupported surveillance or tracking capability is implied.

**End of Part 3 of 4.**
# Part 4 — Permissions, Reporting, Offline Operation and Acceptance

## 45. Purpose

This section defines access permissions, reporting, offline operation, audit history and final acceptance requirements for visitor management and site access.

The interface must provide reliable access records while protecting personal information and preserving management control over security decisions.

## 46. General Manager access

Both General Managers should have company-wide access to visitor and site access information.

They should be able to:

- View visitors and external personnel recorded on site.
- Review visit requests and approvals.
- Review current and historical access records.
- Manage restricted-area permissions.
- Review contractor access.
- Review vehicle entry and departure records.
- Review security incidents.
- Issue or withdraw access permissions.
- Review security instructions.
- Generate reports.
- Review changes and decisions.

Both General Managers should have access to the same underlying company records.

Their individual dashboard preferences must not change their access rights.

## 47. Security personnel permissions

Authorised security personnel should have access to the functions required for their assigned site responsibilities.

These may include:

- Registering visitors.
- Confirming arrivals and departures.
- Checking visit approval.
- Recording vehicle entry and departure.
- Recording access badges and keys.
- Reporting security incidents.
- Reviewing relevant access restrictions.
- Accessing approved emergency instructions.

Security personnel should not automatically receive unrestricted access to employee, payroll, medical or confidential management records.

## 48. Administrative and host permissions

Authorised administrative personnel should be able to manage visitor information and visit requests within their assigned responsibilities.

Hosts should be able to:

- Submit visit requests.
- Review visits assigned to them.
- Confirm visitor arrangements.
- Receive arrival notifications.
- Record relevant changes.
- Confirm that a visitor has been received.

A host should not automatically have authority to approve access to restricted areas.

The system should distinguish requesting access from authorising access.

## 49. Contractor and project permissions

Authorised contractor coordinators and project personnel may receive access to relevant contractor and visit information.

They should be able to:

- Review contractor visit arrangements.
- Confirm work locations.
- Check relevant authorisations.
- View approved work periods.
- Record operational changes.
- Report access or safety concerns.

These permissions should not grant access to unrelated security investigations or confidential visitor information.

## 50. Audit history

Important access and security changes must be auditable.

The audit history should identify:

- Person making the change.
- Date and time.
- Record affected.
- Previous value, where applicable.
- New value.
- Reason, where required.
- Relevant approval.

This applies particularly to:

- Visitor registration.
- Visit approval or rejection.
- Arrival and departure corrections.
- Restricted-area permissions.
- Access suspension and revocation.
- Contractor authorisations.
- Vehicle entry records.
- Badge and key issue or return.
- Security incident status.
- Emergency instructions.

Corrections should preserve the original record and identify the person making the correction.

## 51. Visitor and access reports

The system should provide practical reports for management.

Possible reports include:

**Current site occupancy**
- Employees recorded on site.
- Contractors recorded on site.
- Visitors recorded on site.
- Outstanding check-outs.
- Last successful synchronisation.

**Visitor activity**
- Visitors by period.
- Visitors by site.
- Visitors by organisation.
- Visit purposes.
- Hosts and responsible departments.
- Arrival and departure history.

**Access permissions**
- Active authorisations.
- Expired permissions.
- Suspended or revoked permissions.
- Restricted-area access.
- Outstanding approvals.

**Contractors**
- Contractor visits.
- Work locations.
- Engagement references.
- Relevant induction and authorisation status.

**Security**
- Reported incidents.
- Outstanding investigations.
- Lost keys and badges.
- Access violations.
- Security instructions and acknowledgements.

Reports should distinguish recorded facts from unverified reports and incomplete records.

## 52. Report presentation

Visitor and security reports should follow the common reporting and PDF presentation standards defined in UI-004.

Reports should use consistent:

- Typography.
- Page layout.
- Headings.
- Tables.
- Status indicators.
- Date formats.
- Reference numbers.
- Page numbering.

A report should identify its reporting period and generation date.

Where relevant, it should identify who prepared or approved it.

Sensitive reports must respect access permissions and appropriate redaction requirements.

## 53. Notifications and alerts

The interface should provide relevant notifications.

Examples include:

- Expected visitor arrival.
- Visitor awaiting approval.
- Visitor arrival recorded.
- Visitor departure not recorded.
- Access permission approaching expiry.
- Access permission revoked.
- Contractor authorisation incomplete.
- Lost key or badge.
- Security incident reported.
- Important security instruction requiring acknowledgement.

Critical security alerts should remain visible until appropriately addressed.

Routine notifications should not overwhelm users.

The system should distinguish operational alerts from ordinary messages.

## 54. Offline operation

The visitor and site access interface must support operation when internet connectivity is unavailable.

Authorised users should be able to access relevant locally available records and create new records offline.

Supported activities should include, where the device has the necessary data:

- Viewing expected visitors.
- Registering visitors.
- Recording arrivals and departures.
- Recording vehicle entry.
- Recording access issues.
- Reporting security incidents.
- Recording keys and badges.
- Accessing locally stored emergency information.

Changes should be queued for synchronisation when connectivity becomes available.

The interface must distinguish:

- Saved locally.
- Waiting to synchronise.
- Synchronising.
- Successfully synchronised.
- Synchronisation failed.
- Requires attention.

An offline arrival record must not be presented as centrally synchronised until the server has received it.

## 55. Synchronisation and conflict handling

Visitor and access records may be updated from different devices.

The system should preserve:

- Original event date and time.
- Person responsible for the action.
- Time received by the central server.
- Synchronisation status.

Conflicting updates should not silently overwrite one another.

Particular care is required where two devices record conflicting arrival or departure information or changes to access authorisation.

Where management review is required, the conflict should be clearly identified.

Revoked access permissions and critical security restrictions should receive particular protection during synchronisation.

## 56. Data security and retention

Visitor and security records should be protected by the common security architecture.

The system should support:

- Role-based access.
- Appropriate protection of personal information.
- Restricted access to sensitive incident records.
- Secure storage of supporting documents.
- Auditable administrative access.
- Backup and recovery.
- Configurable retention requirements.

The company should establish appropriate retention periods according to its operational and legal requirements.

The system should not permanently retain unnecessary personal identification documents merely because a visitor record exists.

## 57. Integration with other modules

The visitor and site access interface should integrate with:

- Employee and Employment Data Model.
- Projects and Work Assignments Data Model.
- Documents, Attachments and Records Management Data Model.
- Notifications, Alerts and Event Management Data Model.
- User Accounts, Roles and Permissions Data Model.
- Health, Safety and Incident Management Data Model.
- Facilities and Camp Infrastructure Data Model.
- Accommodation, Personnel Housing and Residential Facilities Data Model.
- Visitor Management, Site Access and Security Administration Data Model.
- Transport and Fleet Operations Data Model.

These integrations should reuse common identities and references.

The visitor interface should not create duplicate employee, contractor, vehicle, project or incident records.

## 58. Testing requirements

Testing should cover ordinary site access and difficult operating conditions.

Scenarios should include:

- Registering a new visitor.
- Reusing an existing visitor identity.
- Submitting and approving a visit request.
- Recording arrival and departure.
- Identifying an overdue check-out.
- Managing a contractor visit.
- Restricting access to a specific area.
- Suspending or revoking authorisation.
- Recording vehicle entry and departure.
- Recording cargo or delivery references.
- Issuing and returning a visitor badge.
- Recording an induction acknowledgement.
- Reporting unauthorised access.
- Recording a missing key or badge.
- Accessing emergency information offline.
- Reviewing current site occupancy.
- Checking privacy and role permissions.
- Synchronising offline records.
- Resolving conflicting updates.
- Generating visitor and security reports.
- Restoring records from backup.

Testing should use realistic but fictitious data.

## 59. Final acceptance criteria

The Visitor Management, Site Access and Security Administration interface will be considered ready for acceptance when:

- Visitors can be registered and identified.
- Existing employee and contractor identities can be reused.
- Visits have an identified host.
- Visit requests and approvals are traceable.
- Arrivals and departures can be recorded.
- Current recorded site occupancy is accessible.
- Access can be limited to authorised sites and areas.
- Restricted-area permissions can be managed.
- Contractor access requirements can be checked.
- Vehicle entry and departure can be recorded.
- Visitor badges and keys can be tracked where used.
- Security incidents can be reported and followed up.
- Emergency information is accessible when offline.
- Personal and confidential information is protected.
- Reports provide useful management information.
- Important changes have an auditable history.
- Offline operation and later synchronisation are reliable.
- The interface works consistently across supported platforms.
- Unsupported surveillance or electronic access capabilities are not implied.

## 60. Relationship to other project documents

This interface specification should be implemented consistently with:

- DM-002 — Employee and Employment Data Model.
- DM-003 — Projects and Work Assignments Data Model.
- DM-008 — Health, Safety and Incident Management Data Model.
- DM-009 — Facilities and Camp Infrastructure Data Model.
- DM-014 — Documents, Attachments and Records Management Data Model.
- DM-015 — Notifications, Alerts and Event Management Data Model.
- DM-016 — User Accounts, Roles and Permissions Data Model.
- DM-018 — Training, Competency, Qualifications and Authorisations Data Model.
- DM-021 — Transport, Fleet Operations and Journey Management Data Model.
- DM-022 — Accommodation, Personnel Housing and Residential Facilities Data Model.
- DM-023 — Visitor Management, Site Access and Security Administration Data Model.
- UI-004 — Reports, Documents and PDF Presentation Design.
- UI-010 — Health, Safety and Incident Management Interface Design.
- UI-013 — Accommodation, Personnel Housing and Residential Facilities Interface Design.

Where a conflict is identified, it should be recorded for review rather than resolved through an undocumented implementation assumption.

**End of Part 4 of 4.**

**End of UI-014 — Visitor Management, Site Access and Security Administration Interface Design.**
