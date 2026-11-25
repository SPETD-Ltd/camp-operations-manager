# Scalability and Data Retention Requirements

**Status:** Engineering requirements and future planning
**Scope:** Camp Operations Manager
**Policy note:** This document does not establish legal retention periods or company policy. Those require an explicit business decision informed by applicable law.

## 1. Purpose

Camp Operations Manager must support the company's operational growth without compromising data integrity, tenant isolation, security, auditability or recoverability.

Scalability and retention should be designed into the platform incrementally. Avoid premature infrastructure complexity, but do not make choices that unnecessarily prevent future growth.

## 2. Core principles

- PostgreSQL remains the authoritative operational database unless a future architecture decision explicitly changes this.
- Each company's records must remain correctly scoped and isolated.
- Each data category must have a clearly identified authoritative source.
- Historical records must not disappear merely because an employee, device, membership or project becomes inactive.
- Audit history must remain protected against ordinary application-level modification or deletion.
- Retention and deletion must be deliberate, authorised, traceable and recoverable where required.
- Performance improvements must preserve existing business rules and access controls.
- Retention periods must never be invented by developers.

## 3. Data categories requiring retention decisions

The following categories need documented retention, archival and disposal rules before automated purging is introduced.

| Data category | Considerations |
|---|---|
| Employee and personnel records | Employment history, status changes, personal information and statutory obligations |
| Payroll and financial records | Financial reporting, reconciliation, statutory obligations and dispute resolution |
| Attendance and timesheets | Payroll verification, operational history and employee disputes |
| Audit logs | Security investigations, accountability and evidence preservation |
| Synchronisation records | Device reconciliation, conflict handling, replay protection and troubleshooting |
| Device credentials and sessions | Security exposure, revocation and investigation requirements |
| Operational records | Projects, camps, equipment, production and historical reporting |
| Attachments and documents | Ownership, access permissions, legal holds and associated record lifecycle |
| Backups | Recovery objectives, backup rotation, secure disposal and restoration testing |
| Inactive or former records | Historical reporting and restrictions on further processing |

For every category, the eventual policy should specify:
- Applicable retention period and its legal or business basis.
- The event from which the period is calculated.
- Whether archival is required before disposal.
- Who may authorise disposal.
- Whether a legal hold or investigation suspends disposal.
- How deletion is recorded and verified.
- Whether copies remain in backups and when those copies expire.

Until approved policies exist, do not introduce automatic permanent deletion of operational or historical records.

## 4. Audit and security history

Audit records are important evidence of system activity.

Requirements:
- Preserve the existing protections against unauthorised alteration and truncation.
- Restrict access to audit records by permission and company scope.
- Record security-relevant administrative actions and their outcomes.
- Ensure future archival does not silently remove evidence needed for investigations.
- Define retention and legal-hold procedures before implementing audit-log purging.
- Keep audit access and retention controls separate from ordinary operational record management.

## 5. Synchronisation data

Synchronisation records may be required to identify missing changes, investigate conflicts and recover from interrupted transfers.

Before removing old synchronisation data, establish:
- The maximum supported offline period for devices.
- How devices recover after falling behind the available change history.
- Whether a full resynchronisation is available.
- How duplicate submissions and replay are handled.
- How revoked or lost devices are treated.
- Which records must remain available for audit and troubleshooting.

Any future cleanup process must not invalidate a legitimate device's ability to recover without a defined resynchronisation path.

## 6. Scalability requirements

### 6.1 Database growth

- Use appropriate indexes for frequently filtered and joined columns.
- Review query plans as real data volumes increase.
- Avoid loading unbounded record collections into application memory.
- Use pagination or bounded queries for large lists and histories.
- Monitor slow queries, database size, connection usage and transaction duration.
- Review indexes periodically; unnecessary indexes increase write and storage costs.

### 6.2 Application and background processing

- Keep long-running or resource-intensive work out of ordinary request-response paths where appropriate.
- Design background jobs to be safe to retry.
- Prevent duplicate processing when jobs or requests are repeated.
- Apply sensible timeouts and bounded concurrency.
- Keep external integrations resilient to temporary failures.
- Avoid introducing distributed infrastructure before actual demand justifies it.

### 6.3 Tenant isolation

- Preserve company-scoped access checks in every relevant API and service.
- Ensure background jobs and integrations enforce the same company boundaries.
- Test that identifiers from one company cannot expose or modify another company's records.
- Do not rely on user-interface filtering as a security boundary.

### 6.4 Files and attachments

- Keep large binary files out of ordinary database rows where appropriate.
- Use controlled storage with authenticated access and company-scoped authorisation.
- Preserve metadata, ownership and links to the relevant operational records.
- Define backup, retention and deletion behaviour before introducing automated cleanup.

### 6.5 Infrastructure

Monitor:
- Database size and growth rate.
- CPU, memory and storage utilisation.
- Connection pool saturation.
- API response times and error rates.
- Background job duration and failures.
- Backup completion and restoration results.

Infrastructure changes should follow measured requirements. Partitioning, read replicas, sharding and additional services are future options, not default prerequisites.

## 7. Backup and recovery

A backup is useful only if it can be restored.

The platform should have documented:
- Backup frequency and retention.
- Recovery Point Objective (RPO).
- Recovery Time Objective (RTO).
- Backup encryption and access restrictions.
- Off-site or otherwise isolated backup storage.
- Restoration testing and evidence of successful tests.
- Procedures for restoring a single company's data where technically and operationally appropriate.

RPO and RTO targets must be agreed as business requirements rather than guessed by developers.

## 8. Implementation approach

Introduce these capabilities in stages:

1. Preserve current tenant isolation, audit safeguards and database integrity.
2. Establish monitoring for database, application and synchronisation growth.
3. Document business-approved retention and recovery policies.
4. Implement controlled archival and disposal mechanisms for approved categories.
5. Test retention, backup restoration and recovery procedures.
6. Optimise queries and infrastructure using measured production behaviour.
7. Consider advanced scaling techniques only when evidence justifies them.

## 9. Decisions still required

The following are business or operational decisions, not assumptions for developers to make:

- Retention periods for each data category.
- Applicable statutory and contractual requirements.
- Legal-hold and investigation procedures.
- Backup retention and recovery targets.
- Maximum supported offline synchronisation period.
- Data export and company exit requirements.
- Who can approve archival and permanent disposal.
- Whether historical records must remain accessible after a company or project becomes inactive.

These decisions should be recorded and approved before corresponding automated deletion or disposal mechanisms are enabled.

## 10. Acceptance criteria

Future implementation is acceptable when:

- Company boundaries remain enforced across normal requests, background jobs and integrations.
- Large lists and histories are retrieved using bounded queries.
- Performance and resource usage can be monitored.
- Synchronisation recovery does not depend on retaining unbounded history indefinitely.
- Retention rules are explicit, approved and category-specific.
- Legal holds and audit requirements cannot be bypassed by routine cleanup.
- Backup restoration has been tested.
- Archival and disposal actions are authorised, traceable and verifiable.
- Scaling changes are supported by measured need and do not weaken security or correctness.
