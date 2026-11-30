# Camp Operations Manager
# Requirements Register

**Document ID:** REQ-001  
**Version:** 0.1  
**Status:** Working register — architecture consolidation  
**Created:** 22 November 2026

---

## 1. Purpose and use

This register records the requirements for Camp Operations Manager.

It is the central reference for what the system must do and how it must behave.

Each requirement receives a unique identifier. Requirements are grouped by subject and given one of the following statuses:

- **Confirmed:** Explicitly agreed as a requirement.
- **Proposed:** Recommended design awaiting approval.
- **Open:** Requires clarification or a decision.
- **Deferred:** Accepted as a future requirement, outside the initial implementation.
- **Superseded:** Replaced by a later requirement or decision.

A requirement may be refined during architecture review and field validation. Changes must preserve its history and rationale.

This document describes required behaviour, not necessarily the final technical implementation.

---

# 2. Overall system requirements

| ID | Requirement | Status |
|---|---|---|
| SYS-001 | Provide one company-wide operational management system. | Confirmed |
| SYS-002 | Support multiple camps, projects, departments and operational areas within one company. | Confirmed |
| SYS-003 | Maintain one central authoritative company database. | Confirmed |
| SYS-004 | Provide both General Managers with complete synchronised local database replicas. | Confirmed |
| SYS-005 | Support Linux, macOS, Windows, Android and web platforms. | Confirmed |
| SYS-006 | Share business rules, permissions and core data across all platforms. | Confirmed |
| SYS-007 | Support offline operation as a foundational capability. | Confirmed |
| SYS-008 | Preserve offline changes and synchronise them safely when connectivity returns. | Confirmed |
| SYS-009 | Never silently overwrite conflicting changes. | Confirmed |
| SYS-010 | Preserve a complete history of important records and actions. | Confirmed |
| SYS-011 | Support future growth from approximately 60 employees to 300 or more. | Confirmed |
| SYS-012 | Remain maintainable and transferable to future company management and technical administrators. | Confirmed |
| SYS-013 | Keep the existing attendance and payroll tools operational until the replacement is complete and accepted. | Confirmed |
| SYS-014 | Avoid unnecessary duplication of records, business rules and information between modules. | Confirmed |
| SYS-015 | Provide standalone desktop applications with their own windows and navigation; a browser is not the primary GM interface. | Confirmed |

# 3. Architecture and infrastructure

| ID | Requirement | Status |
|---|---|---|
| ARC-001 | Use a company-controlled central server. | Confirmed |
| ARC-002 | Do not expose the central server directly to the public internet. | Confirmed |
| ARC-003 | Provide secure private access for remote users and devices. | Confirmed |
| ARC-004 | Allow the system to operate within a camp network when internet access is unavailable. | Confirmed |
| ARC-005 | Support two physically separate camp networks and independent Starlink connections. | Confirmed |
| ARC-006 | Accommodate the physical restriction that the server can connect to the camp router only by Wi-Fi. | Confirmed |
| ARC-007 | Allow the two camps to synchronise over the internet without requiring a direct local network connection. | Confirmed |
| ARC-008 | Support complete local management replicas on both General Managers' computers. | Confirmed |
| ARC-009 | Prevent split-brain operation if a server failure requires controlled failover. | Confirmed |
| ARC-010 | Support a future dedicated server without redesigning the application. | Confirmed |
| ARC-011 | Support automatic local versioned backups to a company NAS. | Confirmed |
| ARC-012 | Support encrypted off-site backups to company-controlled storage in Singapore. | Confirmed |
| ARC-013 | Include database records and associated documents, photographs and recordings in backup planning. | Confirmed |
| ARC-014 | Provide resumable backup transfers and retention of previous versions. | Confirmed |
| ARC-015 | Monitor backup health and report failures or stale backups. | Confirmed |
| ARC-016 | Test restoration procedures rather than assuming successful backups are recoverable. | Confirmed |
| ARC-017 | Keep development and test environments separate from production data. | Confirmed |
| ARC-018 | Use fictitious data for development and testing. | Confirmed |
| ARC-019 | Keep application installation, configuration, database storage and document storage appropriately separate. | Confirmed |
| ARC-020 | Support reproducible builds and controlled application updates. | Confirmed |
| ARC-021 | Assess PostgreSQL as the central database technology. | Proposed |
| ARC-022 | Assess Python for backend services. | Proposed |
| ARC-023 | Use Flutter as the shared client framework for Linux, macOS, Windows and Android, subject to platform packaging, performance and offline validation. | Confirmed |
| ARC-024 | Assess the appropriate web application architecture. | Open |
| ARC-025 | Assess Rocky Linux as the eventual production server operating system. | Proposed |
| ARC-026 | Establish a documented, company-owned recovery and administration process. | Confirmed |
| ARC-027 | Decide whether large attachments must be fully replicated on both management computers or retrieved selectively. | Open |

# 4. Security, accounts and permissions

| ID | Requirement | Status |
|---|---|---|
| SEC-001 | Use individual user accounts. | Confirmed |
| SEC-002 | Apply role-based permissions. | Confirmed |
| SEC-003 | Allow both General Managers to access the complete company operational information required for management. | Confirmed |
| SEC-004 | Allow dashboard customisation without changing underlying access rights. | Confirmed |
| SEC-005 | Ensure critical system warnings cannot be hidden through personal dashboard customisation. | Confirmed |
| SEC-006 | Restrict creation, disabling and reactivation of accounts to authorised management. | Confirmed |
| SEC-007 | Restrict assignment of roles and sensitive permissions to authorised management. | Confirmed |
| SEC-008 | Separate business management authority from Linux or server administrator privileges. | Confirmed |
| SEC-009 | Do not grant technical support personnel automatic access to readable business data. | Confirmed |
| SEC-010 | Record important administrative and permission changes in an audit history. | Confirmed |
| SEC-011 | Encrypt sensitive local data and backups. | Confirmed |
| SEC-012 | Protect local management replicas on the General Managers' computers. | Confirmed |
| SEC-013 | Provide a controlled procedure for emergency access and account recovery. | Confirmed |
| SEC-014 | Make company ownership of access credentials and recovery arrangements independent of any one person's employment. | Confirmed |

# 5. Shared company and organisational data

| ID | Requirement | Status |
|---|---|---|
| ORG-001 | Represent one company with multiple camps and operational areas, not separate independent companies. | Confirmed |
| ORG-002 | Treat camps as physical and operational locations, not separate financial entities. | Confirmed |
| ORG-003 | Support company-wide departments and shared functions. | Confirmed |
| ORG-004 | Allow departments and organisational structures to change without changing employee identity. | Confirmed |
| ORG-005 | Distinguish physical location, department, project, work area and financial cost centre. | Confirmed |
| ORG-006 | Allow records to be tagged to Camp 1, Camp 2, multiple camps or company-wide operations where appropriate. | Confirmed |
| ORG-007 | Allow reports to be produced separately by camp or consolidated for the company. | Confirmed |
| ORG-008 | Represent factories at Camp 2 as operational units rather than separate companies. | Confirmed |
| ORG-009 | Represent the workshop as a department and the workshop building as a facility. | Confirmed |
| ORG-010 | Allow shared services based at one camp to support the other camp. | Confirmed |

# 6. Employee records and workforce

| ID | Requirement | Status |
|---|---|---|
| EMP-001 | Maintain one permanent employee identity throughout the employee's relationship with the company. | Confirmed |
| EMP-002 | Separate the internal database identity from the visible Company ID. | Confirmed |
| EMP-003 | Preserve Company ID when an employee changes occupation or is rehired. | Confirmed |
| EMP-004 | Maintain employment history rather than deleting former employees. | Confirmed |
| EMP-005 | Distinguish Active, Inactive, Resigned, Dismissed and Deceased employment statuses. | Confirmed |
| EMP-006 | Permit rehire of resigned employees using their existing identity. | Confirmed |
| EMP-007 | Prevent rehire of dismissed employees unless an authorised policy decision changes this rule. | Confirmed |
| EMP-008 | Separate main occupation from temporary daily work or task allocation. | Confirmed |
| EMP-009 | Record employee camp and department assignment history. | Confirmed |
| EMP-010 | Record skills, experience, qualifications and work authorisations centrally. | Confirmed |
| EMP-011 | Store employee photographs and documents against the permanent employee record. | Confirmed |
| EMP-012 | Record personal details and contact information where available. | Confirmed |
| EMP-013 | Support different address formats for Solomon Islanders and foreign employees. | Confirmed |
| EMP-014 | Record nationality separately and never infer it from a name or location. | Confirmed |
| EMP-015 | Support emergency contact details. | Confirmed |
| EMP-016 | Record NPF, TIN and related statutory registration details where available. | Confirmed |
| EMP-017 | Do not block employee registration because statutory details are missing. | Confirmed |
| EMP-018 | Keep sensitive medical records separate from ordinary employee and operational records. | Confirmed |
| EMP-019 | Restrict clinical information to authorised medical personnel. | Confirmed |
| EMP-020 | Allow management to see relevant work-related fitness restrictions without exposing unrelated clinical information. | Confirmed |
| EMP-021 | Prevent ordinary supervisors, accountants and technical support staff from accessing unrelated clinical records. | Confirmed |
| EMP-022 | Allow employees to move between camps, departments, teams and projects without creating duplicate identities. | Confirmed |

# 7. Attendance, leave and payroll

| ID | Requirement | Status |
|---|---|---|
| PAY-001 | Support configurable working schedules by camp, occupation and shift. | Confirmed |
| PAY-002 | Support the current standard schedule of Monday–Friday 08:00–12:00 and 13:00–17:00, Saturday 08:00–12:00. | Confirmed |
| PAY-003 | Support afternoon attendance entry without requiring clock-in and clock-out. | Confirmed |
| PAY-004 | Record Present, Absent and Sick attendance statuses. | Confirmed |
| PAY-005 | Require supervisor approval and appropriate medical documentation for sick leave. | Confirmed |
| PAY-006 | Allow authorised management to correct an absence retrospectively when appropriate. | Confirmed |
| PAY-007 | Record annual leave and approval history. | Confirmed |
| PAY-008 | Keep leave entitlements configurable and effective-dated. | Confirmed |
| PAY-009 | Preserve historical attendance and payroll records when policies change. | Confirmed |
| PAY-010 | Support public holidays by relevant province and actual work location. | Confirmed |
| PAY-011 | Require review before historical public holiday changes affect payroll calculations. | Confirmed |
| PAY-012 | Flag three consecutive scheduled working days of unexplained absence for a first warning. | Confirmed |
| PAY-013 | Flag a second separate occurrence for management review and possible dismissal. | Confirmed |
| PAY-014 | Exclude approved leave, approved sickness, Sundays and applicable holidays from unexplained absence counting. | Confirmed |
| PAY-015 | Calculate normal hourly wages, overtime and Sunday/public holiday premiums according to approved rules. | Confirmed |
| PAY-016 | Support standard overtime at 1.5 times the applicable hourly rate. | Confirmed |
| PAY-017 | Support Sunday and public holiday work at twice the applicable rate without stacking premiums. | Confirmed |
| PAY-018 | Apply the agreed security-specific premium exclusions. | Confirmed |
| PAY-019 | Record actual overtime even when approval is missing, but flag it for review. | Confirmed |
| PAY-020 | Keep overtime approval separate from attendance confirmation. | Confirmed |
| PAY-021 | Support fixed-income employees receiving their full agreed fortnightly pay without absence proration. | Confirmed |
| PAY-022 | Support the current security day and night shift arrangements. | Confirmed |
| PAY-023 | Record overnight shifts against the correct starting date. | Confirmed |
| PAY-024 | Support a configurable rain-stoppage hourly rate, initially SBD 7.50 for eligible hourly employees. | Confirmed |
| PAY-025 | Exclude fixed-income employees from the rain-stoppage hourly rule. | Confirmed |
| PAY-026 | Record rain hours separately from ordinary working hours. | Confirmed |
| PAY-027 | Exclude Security from the rain-day attendance rule. | Confirmed |
| PAY-028 | Record rain stoppages by event and affected employee hours rather than assuming a company-wide shutdown. | Confirmed |
| PAY-029 | Support configurable and effective-dated NPF contribution rates. | Confirmed |
| PAY-030 | Preserve original approved payroll calculations and record corrections, reasons, actors and differences. | Confirmed |
| PAY-031 | Support cash payment registers and detachable employee payslips. | Confirmed |
| PAY-032 | Record paid, collected, held and outstanding cash payments. | Confirmed |
| PAY-033 | Support partial and supplementary payments without changing the original gross payroll calculation. | Confirmed |
| PAY-034 | Avoid automatic recovery of overpayments from future wages without management approval. | Confirmed |
| PAY-035 | Support payroll preparation and operational reporting without requiring the full accounting module. | Confirmed |
| PAY-036 | Integrate with or exchange information with the existing advances and receipts web application where appropriate. | Open |
| PAY-037 | Define the treatment of Saturday afternoon overtime before implementation. | Open |
| PAY-038 | Validate leave entitlements and statutory rules against applicable Solomon Islands law before implementation. | Open |

# 8. Projects and operational planning

| ID | Requirement | Status |
|---|---|---|
| PRJ-001 | Maintain a central project register. | Confirmed |
| PRJ-002 | Support Planned, In Progress, Suspended, Completed and Abandoned statuses. | Confirmed |
| PRJ-003 | Allow projects to be associated with one camp, multiple camps or shared company operations. | Confirmed |
| PRJ-004 | Record project objectives, priorities, stages and milestones. | Confirmed |
| PRJ-005 | Record estimated progress without pretending estimates are exact measurements. | Confirmed |
| PRJ-006 | Distinguish current progress from the approved project plan. | Confirmed |
| PRJ-007 | Preserve original plans and approved revisions. | Confirmed |
| PRJ-008 | Allow Team Leaders to propose technical plan changes. | Confirmed |
| PRJ-009 | Reserve final approval of significant project changes to General Management. | Confirmed |
| PRJ-010 | Record estimated materials, machinery, workforce and completion dates. | Confirmed |
| PRJ-011 | Support provisional and approved project budgets with revisions. | Confirmed |
| PRJ-012 | Distinguish estimates from verified actual costs. | Confirmed |
| PRJ-013 | Record delays, reasons, affected milestones and proposed recovery actions. | Confirmed |
| PRJ-014 | Preserve original target dates when revised dates are approved. | Confirmed |
| PRJ-015 | Allow authorised personnel to stop unsafe work immediately without waiting for management approval. | Confirmed |
| PRJ-016 | Support weather-related delays, partial suspension and full project suspension. | Confirmed |
| PRJ-017 | Preserve project teams and responsibilities when projects are suspended unless management changes them. | Confirmed |
| PRJ-018 | Record project closeout, completion verification, outstanding defects and follow-up work. | Confirmed |
| PRJ-019 | Archive completed projects rather than deleting them. | Confirmed |
| PRJ-020 | Permit a closed project to be reopened with a recorded reason and preserved closure history. | Confirmed |
| PRJ-021 | Store project photographs, instructions, reports, decisions and chronological history. | Confirmed |
| PRJ-022 | Record project location coordinates and relevant access information. | Confirmed |
| PRJ-023 | Provide an initial Google Maps navigation link from project records. | Confirmed |
| PRJ-024 | Keep mapping-provider integration sufficiently abstract to allow future alternatives. | Confirmed |
| PRJ-025 | Allow authorised staff to capture and verify project coordinates. | Confirmed |
| PRJ-026 | Preserve project location data for offline access. | Confirmed |
| PRJ-027 | Preserve the distinction between project assignment completion, machine release and machine availability. | Confirmed |

# 9. Workforce allocation and roles

| ID | Requirement | Status |
|---|---|---|
| WFM-001 | Separate employee identity from organisational and operational assignments. | Confirmed |
| WFM-002 | Allow General Management to determine overall workforce allocation and project priorities. | Confirmed |
| WFM-003 | Allow Team Leaders to direct technical work and recommend workforce requirements. | Confirmed |
| WFM-004 | Use Team Clerks for administrative coordination and reporting, not as automatic technical supervisors. | Confirmed |
| WFM-005 | Assign Team Clerks to specific projects or missions where administrative support is needed. | Confirmed |
| WFM-006 | Allow temporary labour transfers between projects by agreement of the relevant Team Clerks. | Confirmed |
| WFM-007 | Record temporary transfers, duration and responsible Team Clerks. | Confirmed |
| WFM-008 | Prevent accidental double allocation while allowing legitimate split-day work. | Confirmed |
| WFM-009 | Reserve longer-term or permanent workforce reallocation to management. | Confirmed |
| WFM-010 | Record delegated authority against the relevant assignment and scope. | Confirmed |
| WFM-011 | Allow delegated overtime approval only within the authorised mission or team. | Confirmed |
| WFM-012 | Allow delegated stock or tool allocation within management-defined limits. | Confirmed |
| WFM-013 | Prevent Team Clerks from acquiring purchasing authority merely through stock-request permissions. | Confirmed |
| WFM-014 | Allow anyone to raise a safety concern and stop unsafe work in good faith. | Confirmed |
| WFM-015 | Allow authorised Team Clerks to remove a person from an unsafe task and suspend an operational authorisation pending review. | Confirmed |
| WFM-016 | Reserve restoration of suspended operator authorisations to General Management. | Confirmed |
| WFM-017 | Preserve authority boundaries between Team Leaders, Team Clerks, mechanics, storekeepers and management. | Confirmed |

# 10. Machinery, operators and workshop

| ID | Requirement | Status |
|---|---|---|
| MAC-001 | Maintain a central register of company machinery, trucks and vehicles. | Confirmed |
| MAC-002 | Record current physical location and project assignment separately. | Confirmed |
| MAC-003 | Record machinery movements, transport method, origin, destination and responsible persons. | Confirmed |
| MAC-004 | Support Available, In Use, Restricted, Under Repair and Out of Service statuses. | Confirmed |
| MAC-005 | Distinguish machinery readiness from project assignment. | Confirmed |
| MAC-006 | Record end-of-shift machinery readiness for the following working day. | Confirmed |
| MAC-007 | Record inspection events when machinery moves between work locations and after repairs or breakdowns. | Confirmed |
| MAC-008 | Allow mechanics to assess faults and manage routine repair priorities. | Confirmed |
| MAC-009 | Prevent operational assignment from overriding a mechanic's restriction or out-of-service status. | Confirmed |
| MAC-010 | Link machinery to projects and operational dependencies so management can understand breakdown consequences. | Confirmed |
| MAC-011 | Maintain individual machine service, repair and operating-cost histories. | Confirmed |
| MAC-012 | Record oil, coolant and other fluid quantities when known, without making quantity entry compulsory. | Confirmed |
| MAC-013 | Support routine maintenance records and future preventive maintenance schedules. | Confirmed |
| MAC-014 | Keep preventive maintenance scheduling inactive initially. | Confirmed |
| MAC-015 | Record internal and outsourced vehicle servicing in one service history. | Confirmed |
| MAC-016 | Support specialist dealership repairs for ordinary cars and light vehicles. | Confirmed |
| MAC-017 | Distinguish operator experience, demonstrated competence and formal authorisation. | Confirmed |
| MAC-018 | Record supervised trainee operation separately from independent authorised operation. | Confirmed |
| MAC-019 | Require direct physical supervision during trainee machine operation. | Confirmed |
| MAC-020 | Reserve independent machine authorisation to General Management. | Confirmed |
| MAC-021 | Record preferred machines, normal operators, temporary substitutions and reasons. | Confirmed |
| MAC-022 | Allow management to allocate machines and operators; do not automatically assign them. | Confirmed |
| MAC-023 | Record machine operating costs, including fuel, lubricants, service and repairs. | Confirmed |
| MAC-024 | Distinguish measured fuel usage from estimates. | Confirmed |
| MAC-025 | Design for future metered fuel issue records by machine, operator, date, quantity and available hour-meter reading. | Confirmed |
| MAC-026 | Defer full machinery telematics integration until a later stage. | Deferred |
| MAC-027 | Record specialist grader contractors separately from employee payroll. | Confirmed |
| MAC-028 | Preserve contractor engagement, weekly rate, work history and performance records. | Confirmed |
| MAC-029 | Keep the workshop as a self-managing technical team without creating an unnecessary workshop supervisor role. | Confirmed |
| MAC-030 | Preserve mechanics' personal tools separately from company warehouse tools. | Confirmed |

# 11. Inventory, warehouse and purchasing

| ID | Requirement | Status |
|---|---|---|
| INV-001 | Provide a central company inventory and warehouse structure. | Confirmed |
| INV-002 | Record receipts, issues, returns, transfers, counts and discrepancies. | Confirmed |
| INV-003 | Allow direct-to-project-site deliveries where appropriate. | Confirmed |
| INV-004 | Record actual quantities physically received and issued. | Confirmed |
| INV-005 | Separate request authority from physical stock control. | Confirmed |
| INV-006 | Allow Team Clerks to request materials and tools for assigned work. | Confirmed |
| INV-007 | Allow storekeepers to control physical stock and record fulfilment. | Confirmed |
| INV-008 | Record the recipient and condition of reusable tools issued to a project. | Confirmed |
| INV-009 | Record returns, damage, missing items and handovers. | Confirmed |
| INV-010 | Investigate missing tools rather than automatically assigning blame or deductions. | Confirmed |
| INV-011 | Measure ordinary liquids in litres regardless of container size. | Confirmed |
| INV-012 | Do not require exact partial-drum tracking for ordinary liquids. | Confirmed |
| INV-013 | Treat diesel drums as full or empty for current stock control. | Confirmed |
| INV-014 | Count a partially used diesel drum as empty. | Confirmed |
| INV-015 | Trigger a diesel low-stock warning at two full drums remaining. | Confirmed |
| INV-016 | Keep the diesel warning active until new stock is physically received, recorded and acknowledged. | Confirmed |
| INV-017 | Support future tank and metered-pump stock control. | Confirmed |
| INV-018 | Record food requests and delivery confirmations without imposing unnecessary inventory accounting on cooks. | Confirmed |
| INV-019 | Support photographs and exact specifications for spare-part requests. | Confirmed |
| INV-020 | Preserve the original requested item and record any approved change. | Confirmed |
| INV-021 | Support Brian's Chinese/English purchasing interface. | Confirmed |
| INV-022 | Prevent substitutions without clarification and approval where the requested item is exact. | Confirmed |
| INV-023 | Record bulk timber and material delivery checks, discrepancies and follow-up. | Confirmed |
| INV-024 | Keep full purchasing and supplier-accounting workflows outside the initial operational scope. | Deferred |
| INV-025 | Integrate with the existing receipts and expenses web application where practical, avoiding duplicate receipt entry. | Open |

# 12. Communications, instructions and reporting

| ID | Requirement | Status |
|---|---|---|
| COM-001 | Provide internal operational messaging. | Confirmed |
| COM-002 | Ensure both General Managers have access to all operational messages and groups. | Confirmed |
| COM-003 | Record message sent, delivered and read status where available. | Confirmed |
| COM-004 | Preserve messages and their history rather than silently deleting or editing them. | Confirmed |
| COM-005 | Provide a dedicated Management Instructions function separate from ordinary messages. | Confirmed |
| COM-006 | Require acknowledgement of management instructions. | Confirmed |
| COM-007 | Distinguish device delivery, message reading, acknowledgement and completion. | Confirmed |
| COM-008 | Keep unacknowledged instructions visible and escalate continued failures. | Confirmed |
| COM-009 | Allow Team Clerks to report blocked instructions and request clarification. | Confirmed |
| COM-010 | Preserve instruction ownership, reassignment and action history. | Confirmed |
| COM-011 | Support Urgent, High and Normal instruction priorities. | Confirmed |
| COM-012 | Allow optional instruction deadlines. | Confirmed |
| COM-013 | Provide a management noticeboard with controlled publishing rights. | Confirmed |
| COM-014 | Support voice, photograph and text reporting. | Confirmed |
| COM-015 | Preserve original Pijin audio alongside transcription or translation. | Confirmed |
| COM-016 | Flag uncertain transcription or translation rather than silently guessing. | Confirmed |
| COM-017 | Support Chinese/English communication where required. | Confirmed |
| COM-018 | Support one consolidated end-of-day report per active mission or work group. | Confirmed |
| COM-019 | Allow urgent reports during the day without waiting for the daily report. | Confirmed |
| COM-020 | Compile management briefings from operational reports and outstanding matters. | Confirmed |
| COM-021 | Provide predefined and flexible report generation. | Confirmed |
| COM-022 | Support PDF reports with consistent formatting and appropriate access controls. | Confirmed |
| COM-023 | Preserve issued reports as identifiable historical versions. | Confirmed |
| COM-024 | Record report generation, approval and distribution history. | Confirmed |

# 13. Dashboards and management overview

| ID | Requirement | Status |
|---|---|---|
| DASH-001 | Provide a company-wide General Management dashboard. | Confirmed |
| DASH-002 | Show a compact company overview followed by an attention and exception list. | Confirmed |
| DASH-003 | Present separate Camp 1 and Camp 2 operational summaries. | Confirmed |
| DASH-004 | Make the principal company status understandable within approximately 20–30 seconds. | Confirmed |
| DASH-005 | Include important workforce, project, machinery, safety, stock and delivery information. | Confirmed |
| DASH-006 | Keep unresolved and recurring problems visible until addressed. | Confirmed |
| DASH-007 | Distinguish confirmed facts, estimates and unknown information. | Confirmed |
| DASH-008 | Avoid showing a falsely healthy status merely because information has not been reported. | Confirmed |
| DASH-009 | Link dashboard summaries directly to underlying records and evidence. | Confirmed |
| DASH-010 | Keep system health warnings separate from operational alerts. | Confirmed |
| DASH-011 | Provide role-appropriate dashboards for Team Leaders, Team Clerks, mechanics, storekeepers and cooks. | Confirmed |
| DASH-012 | Provide a picture-first kitchen interface suitable for users with limited literacy. | Confirmed |
| DASH-013 | Give mechanics a practical text-oriented workshop interface. | Confirmed |
| DASH-014 | Provide critical system warnings for disk, database, backup, security and server failures. | Confirmed |
| DASH-015 | Keep critical warnings visible until resolved. | Confirmed |

# 14. User experience, language and accessibility

| ID | Requirement | Status |
|---|---|---|
| UX-001 | Maintain one consistent visual design system across modules and platforms. | Confirmed |
| UX-002 | Use dark green, black, white and muted reddish accents as the established design direction. | Confirmed |
| UX-003 | Maintain consistent typography, spacing, alignment, controls and status terminology. | Confirmed |
| UX-004 | Use picture-led interfaces for operational roles other than mechanics. | Confirmed |
| UX-005 | Use large, clear controls and short labels. | Confirmed |
| UX-006 | Minimise unnecessary typing for field staff. | Confirmed |
| UX-007 | Support Solomon Islands Pijin and English. | Confirmed |
| UX-008 | Support Chinese and English for relevant purchasing workflows. | Confirmed |
| UX-009 | Require competent human review of important translations, particularly safety instructions. | Confirmed |
| UX-010 | Preserve original audio and indicate translation uncertainty. | Confirmed |
| UX-011 | Support photographs and voice input where useful. | Confirmed |
| UX-012 | Ensure new modules follow the established design system rather than inventing their own. | Confirmed |
| UX-013 | Provide illustrated, role-specific user manuals. | Confirmed |
| UX-014 | Provide management and technical administration documentation. | Confirmed |

# 15. Safety, incidents and facilities

| ID | Requirement | Status |
|---|---|---|
| SAF-001 | Allow any worker to raise a safety concern. | Confirmed |
| SAF-002 | Allow unsafe work to be stopped immediately without prior management approval. | Confirmed |
| SAF-003 | Protect good-faith safety intervention from punishment. | Confirmed |
| SAF-004 | Record significant incidents, injuries and follow-up actions. | Confirmed |
| SAF-005 | Keep clinical medical records separate from ordinary incident and operational records. | Confirmed |
| SAF-006 | Provide restricted access to medical personnel for clinical information. | Confirmed |
| SAF-007 | Record emergency contacts, evacuation arrangements and relevant response information. | Confirmed |
| SAF-008 | Support helicopter evacuation arrangements and verified landing-zone information. | Confirmed |
| SAF-009 | Record facilities, buildings, water, power, sanitation, security and communications infrastructure. | Confirmed |
| SAF-010 | Support camp-specific facilities while allowing shared operational services. | Confirmed |
| SAF-011 | Keep roads, culverts and similar site works within the Projects/Site Works structure. | Confirmed |
| SAF-012 | Keep future emergency and evacuation procedures configurable as verified information becomes available. | Confirmed |

# 16. Contractors and external services

| ID | Requirement | Status |
|---|---|---|
| CON-001 | Maintain a register of relevant external contractors and service providers. | Confirmed |
| CON-002 | Record contractor trade, work history, engagement dates and performance. | Confirmed |
| CON-003 | Distinguish verified qualifications from informal reputation or opinion. | Confirmed |
| CON-004 | Record safety, reliability, workmanship and rework history where relevant. | Confirmed |
| CON-005 | Keep specialist grader operators separate from ordinary employee payroll records. | Confirmed |
| CON-006 | Support future contractor cost allocation to projects and financial records. | Confirmed |

# 17. Implementation, testing and transition

| ID | Requirement | Status |
|---|---|---|
| IMP-001 | Establish the shared architecture, database and security foundations before building individual modules. | Confirmed |
| IMP-002 | Develop the application progressively by module. | Confirmed |
| IMP-003 | Test modules against actual operational workflows. | Confirmed |
| IMP-004 | Test poor connectivity, offline operation and synchronisation. | Confirmed |
| IMP-005 | Test power failures, device loss, failed uploads and duplicate submissions. | Confirmed |
| IMP-006 | Test permissions, payroll calculations and data recovery. | Confirmed |
| IMP-007 | Conduct backup restoration tests. | Confirmed |
| IMP-008 | Pilot with selected management, Team Leaders, Team Clerks and mechanics. | Confirmed |
| IMP-009 | Record field feedback and correct practical problems before wider deployment. | Confirmed |
| IMP-010 | Do not force sensible operational procedures to fit a badly designed application. | Confirmed |
| IMP-011 | Do not migrate historical attendance and payroll data as part of the initial transition. | Confirmed |
| IMP-012 | Start the new system's operational history independently. | Confirmed |
| IMP-013 | Run existing and new systems in parallel during validation where necessary. | Confirmed |
| IMP-014 | Switch to the new system only after relevant modules have been tested, reconciled and accepted. | Confirmed |
| IMP-015 | Complete documentation and handover procedures so the system does not depend on one administrator. | Confirmed |
| IMP-016 | Keep company data and confidential records out of public source-code repositories. | Confirmed |
| IMP-017 | Require explicit approval before uploading project material to an external source-code repository. | Confirmed |

# 18. Deferred future capabilities

The following are recognised future requirements but are not part of the initial operational implementation:

| ID | Future capability | Status |
|---|---|---|
| FUT-001 | Full accounting and financial management. | Deferred |
| FUT-002 | General ledger, double-entry accounting and financial statements. | Deferred |
| FUT-003 | Accounts payable, receivable and bank reconciliation. | Deferred |
| FUT-004 | Advanced machinery telematics integration. | Deferred |
| FUT-005 | Integration with specialist external production systems. | Deferred |
| FUT-006 | Advanced employee self-service. | Deferred |
| FUT-007 | Expanded in-app mapping and geographical visualisation. | Deferred |
| FUT-008 | Automated preventive maintenance scheduling. | Deferred |
| FUT-009 | Further contractor and supplier financial integrations. | Deferred |

---

# 19. Register maintenance rules

1. Every requirement must have a unique permanent identifier.
2. Existing identifiers must not be reused.
3. Changes to confirmed requirements must be recorded and explained.
4. Superseded requirements remain in the historical record.
5. Technical implementation choices must not be confused with business requirements.
6. Open questions must be transferred to the Open Questions Register.
7. Important design decisions must be transferred to the Decision Register.
8. Field validation must produce recorded findings and resulting changes.
9. No requirement is considered implemented merely because a screen or button exists; its behaviour must be tested.
10. Requirements must be traceable to implementation and testing before final acceptance.

---

**End of Requirements Register — Version 0.1 Working Draft**
