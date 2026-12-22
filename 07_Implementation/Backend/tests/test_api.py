import uuid
import hashlib
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import delete, func, select, text
from sqlalchemy.exc import DBAPIError, IntegrityError

from app.access_control_catalogue import seed_access_control
from app.database import SessionLocal
from app.main import app
from app.models import (
    AuditLog,
    AttendanceRecord,
    AttendanceReviewEvent,
    AttendanceWorkEntry,
    OvertimeRecord,
    OvertimeReviewEvent,
    AuthSession,
    Company,
    CompanyPayrollSettings,
    EmployeePayRate,
    PositionPayRate,
    CompanyMembership,
    Employee,
    EmploymentAssignment,
    EmploymentPeriod,
    EmploymentStatusEvent,
    MembershipRole,
    Permission,
    Role,
    RolePermission,
    SyncChange,
    SyncDevice,
    SyncCompanySequence,
    SyncEntityRevision,
    SyncOutboxEvent,
    SyncConflict,
    Site,
    Department,
    Project,
    ProjectTeamAppointment,
    ProjectTeamHandover,
    ProjectPriorityHistory,
    ProjectManagementDecision,
    OperationalPlan,
    OperationalPlanRevision,
    OperationalWorkStage,
    OperationalActivity,
    OperationalMilestone,
    OperationalTask,
    OperationalTaskStatusHistory,
    OperationalTaskAssignmentHistory,
    OperationalTaskContributor,
    OperationalTaskDependency,
    OperationalTaskProgressUpdate,
    OperationalTaskCompletionReport,
    CompetencyDefinition,
    AuthorisationDefinition,
    OperationalTaskWorkforceRequirement,
    EmployeeCompetencyAssessment,
    EmployeeOperationalAuthorisation,
    EmployeeAuthorisationEvent,
    EmployeeQualification,
    EmployeeQualificationEvent,
    EmployeeExperienceRecord,
    EmployeeExperienceEvent,
    TrainingProgram, TrainingSession, TrainingParticipation,
    TrainingSessionAttendance, SupervisedWorkRecord,
    TrainingProgramEvent, TrainingParticipationEvent,
    ProjectLocation,
    ProjectLocationAssignment,
    ProjectSiteAssignment,
    ProjectDepartmentAssignment,
    Position,
    User,
    ReferenceDataCategory,
    ReferenceDataItem,
    ReferenceDataItemVersion,
    Document, DocumentVersion, DocumentStorageLocation,
    DocumentStorageCopy, DocumentAttachment,
    DocumentUploadSession, DocumentUploadChunk,
    DocumentScanJob, DocumentScanAttempt, DocumentPromotionJob,
    MachineryCategory, MachineryType, MachineryTypeAuthorisationRequirement,
    MachineryAsset, MachineryLifecycleEvent, MachineryOwnershipPeriod, MachineryLocationEvent,
    MachineryOperationalStatusEvent, MachineryProjectAssignment,
    MachineryOperatorAssignment, MachineryMeterReading, MachineryMeterReadingCorrection,
    MachineryMaintenancePlan, MachineryMaintenanceEvent, MachineryMaintenanceLabourEntry, MachineryMaintenancePartIssue, MachineryMaintenanceFinding, MachineryMaintenanceVerification,
    MachineryInspection, MachineryBreakdown, MachineryBreakdownLifecycleEvent, MachineryDefect, MachineryRepair,
    MachineryRepairDefect, MachineryBreakdownRepair, MachineryRepairAssignment, MachineryRepairAssignmentEvent, MachineryRepairProgressEvent,
    MachineryRepairLabourEntry, MachineryRepairLabourApprovalEvent, MachineryRepairPartIssue, MachineryRepairPartDisposition, MachineryFuelIssue,
    MachineryDefectLifecycleEvent, MachineryDefectAssignmentEvent,
    SafetyHazard, SafetyStopWorkAction, SafetyStopWorkTarget,
    SafetyOperationalRestriction, SafetyRestrictionTarget,
    InventoryItem, InventoryLocation, InventoryStockTransaction,
    InventoryStockTransactionLine, InventoryStockCount, InventoryStockCountLine,
    InventoryGoodsReceipt, InventoryGoodsReceiptLine,
    InventoryStockRequest, InventoryStockRequestLine, InventoryReorderThreshold,
    InventoryStockReservation, InventoryReorderAlert, InventoryReorderAlertEvent,
    InventoryStockIssue, InventoryStockReturn, InventoryStockReturnLine,
    InventoryStockTransfer, InventoryStockTransferLine,
    InventoryStockTransferReceipt, InventoryStockTransferReceiptLine,
    InventoryStockTransferDiscrepancy, InventoryStockTransferDiscrepancyLine,
    InventoryStockAdjustment, InventoryStockAdjustmentLine,
    InventoryContainerReclassification, InventoryContainerReclassificationLine,
    InventoryToolAsset, InventoryToolEvent,
    InventoryToolCustodyHandover, InventoryToolCustodyHandoverLine,
    InventoryToolMissingInvestigation, InventoryToolMissingInvestigationNote,
    ProjectLocation,
)
from app.security import CurrentAuth, hash_password
from app.services.document_access import (
    require_document_attach_access,
    require_document_read_access,
    resolve_document_target,
)
from app.services.pay_rates import (
    PayRateNotFoundError,
    resolve_pay_rate,
)
from app.services.sync_outbox import (
    record_sync_conflict,
    record_sync_outbox_event,
)


client = TestClient(app)


@pytest.fixture
def api_context():
    """Create an isolated company, user and permission set for API tests."""

    suffix = uuid.uuid4().hex
    company = Company(
        id=uuid.uuid4(),
        code=f"TST-{suffix[:10].upper()}",
        name="Temporary API Test Company",
        legal_name="Temporary API Test Company Ltd",
    )
    user = User(
        username=f"api_test_{suffix[:12]}",
        email=f"api_test_{suffix[:12]}@example.invalid",
        password_hash=hash_password("Test-Password-2026!"),
        is_active=True,
    )
    role = Role(
        company_id=company.id,
        code=f"api_test_{suffix[:20]}",
        name="API Test Administrator",
        description="Temporary role used only by automated API tests.",
    )

    permission_codes = [
        "company.read",
        "inventory.read", "inventory.manage",
        "inventory.items.read", "inventory.items.manage",
        "inventory.locations.read", "inventory.locations.manage",
        "inventory.stock.read", "inventory.stock.issue", "inventory.issues.read",
        "inventory.issues.acknowledge", "inventory.reservations.read",
        "inventory.reservations.create", "inventory.reservations.release",
        "inventory.returns.read", "inventory.returns.receive",
        "inventory.returns.acknowledge",
        "inventory.transfers.read", "inventory.transfers.create",
        "inventory.transfers.dispatch", "inventory.transfers.receive",
        "inventory.transfers.discrepancy.report",
        "inventory.transfers.discrepancy.review",
        "inventory.transfers.discrepancy.close",
        "inventory.counts.read", "inventory.counts.create",
        "inventory.counts.review", "inventory.counts.post",
        "inventory.adjustments.read", "inventory.adjustments.create",
        "inventory.adjustments.review", "inventory.adjustments.post",
        "inventory.containers.read", "inventory.containers.reclassify",
        "inventory.containers.review", "inventory.containers.post",
        "inventory.tools.read", "inventory.tools.register",
        "inventory.tools.handover", "inventory.tools.handover.acknowledge",
        "inventory.tools.missing.report", "inventory.tools.missing.investigate", "inventory.tools.missing.resolve",
        "inventory.thresholds.manage",
        "inventory.alerts.read", "inventory.alerts.acknowledge",
        "inventory.receipts.read", "inventory.receipts.receive",
        "inventory.requests.read", "inventory.requests.create",
        "inventory.requests.submit", "inventory.requests.approve",
        "machinery.read", "machinery.manage",
        "reference_data.read", "reference_data.manage",
        "employees.read",
        "employees.create",
        "employees.update",
        "employees.deactivate",
        "employees.activate",
        "employment.history.read",
        "sync.delivery.employment_period",
        "sync.delivery.employment_status_event",
        "assignments.read", "assignments.manage",
        "attendance.read", "attendance.manage", "attendance.review",
        "overtime.read", "overtime.manage", "overtime.review",
        "sites.read", "sites.manage",
        "departments.read", "departments.manage",
        "projects.read", "projects.manage",
        "project_teams.read", "project_teams.manage",
        "project_locations.read", "project_locations.manage",
        "operational_plans.read", "operational_plans.propose", "operational_plans.approve",
        "tasks.read", "tasks.audit.read", "tasks.notes.read",
        "tasks.propose", "tasks.approve", "tasks.assign",
        "tasks.acknowledge", "tasks.manage", "tasks.verify",
        "documents.read", "documents.create", "documents.manage",
        "documents.upload", "documents.download", "documents.attach",
        "documents.detach", "documents.archive", "documents.storage.manage",
        "documents.audit.read", "documents.read.confidential",
        "documents.read.restricted",
        "competencies.read", "competencies.manage",
        "authorisations.read", "authorisations.manage",
        "workforce_demand.read",
        "competency_evidence.read", "competency_evidence.manage",
        "authorisation_records.read", "authorisation_records.grant",
        "authorisation_records.suspend", "authorisation_records.restore",
        "authorisation_records.withdraw",
        "qualification_records.read", "qualification_records.manage",
        "qualification_records.verify", "qualification_records.withdraw",
        "experience_records.read", "experience_records.manage",
        "experience_records.review", "experience_records.withdraw",
        "training_records.read", "training_records.manage",
        "positions.read", "positions.manage",
        "users.read",
        "users.manage",
        "roles.read",
        "roles.manage",
        "audit.read",
        "sync.connect",
        "sync.replica.full",
        "sync.manage",
        "sync.delivery.project",
        "sync.delivery.task",
        "sync.delivery.task_contributor",
        "sync.delivery.task_assignment_history",
        "sync.delivery.task_status_history",
        "sync.delivery.task_dependency",
        "sync.delivery.task_workforce_requirement",
    ]
    with SessionLocal() as db:
        # Keep the dedicated test database aligned with the canonical permission catalogue.
        # New catalogue entries must be available even when the database was bootstrapped
        # before the current feature branch was checked out.
        seed_access_control(db, audit_changes=False)

        # Insert the company first because the role has a company FK.
        db.add(company)
        db.flush()

        db.add_all([user, role])
        db.flush()

        # Permissions are shared system records created by bootstrap.
        # Reuse them; never create or delete duplicates in API tests.
        permissions = db.scalars(
            select(Permission).where(
                Permission.code.in_(permission_codes)
            )
        ).all()

        found_codes = {permission.code for permission in permissions}
        missing_codes = set(permission_codes) - found_codes
        if missing_codes:
            raise RuntimeError(
                f"Required permissions missing from database: {sorted(missing_codes)}"
            )

        membership = CompanyMembership(
            user_id=user.id,
            company_id=company.id,
            is_active=True,
        )
        db.add(membership)
        db.flush()

        db.add(
            MembershipRole(
                membership_id=membership.id,
                company_id=company.id,
                role_id=role.id,
                scope_type="company",
            )
        )

        for permission in permissions:
            db.add(
                RolePermission(
                    role_id=role.id,
                    permission_id=permission.id,
                )
            )

        db.commit()

        company_id = company.id
        user_id = user.id
        role_id = role.id
        membership_id = membership.id
        company_data = {
            "id": str(company.id),
            "code": company.code,
            "name": company.name,
        }
        username = user.username

    login = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": username,
            "password": "Test-Password-2026!",
        },
    )
    assert login.status_code == 200, login.text

    headers = {
        "Authorization": f"Bearer {login.json()['access_token']}"
    }

    yield {
        "company": company_data,
        "headers": headers,
        "user_id": str(user_id),
        "role_id": str(role_id),
        "membership_id": str(membership_id),
    }

    # Remove only records belonging to this temporary test identity.
    with SessionLocal() as db:
        # Test teardown may bypass historical immutability; application code may not.
        def delete_guarded(model, table_name: str) -> None:
            # Keep DDL locks short. Disabling every inventory trigger in one
            # transaction held ShareRowExclusiveLocks across the whole schema
            # and could deadlock with the next API test's ordinary inserts.
            db.execute(text(f"ALTER TABLE {table_name} DISABLE TRIGGER USER"))
            db.execute(delete(model).where(model.company_id == company_id))
            db.execute(text(f"ALTER TABLE {table_name} ENABLE TRIGGER USER"))
            db.commit()

        delete_guarded(MachineryMaintenancePartIssue, "machinery_maintenance_part_issues")
        delete_guarded(MachineryFuelIssue, "machinery_fuel_issues")
        delete_guarded(MachineryRepairPartDisposition, "machinery_repair_part_dispositions")
        delete_guarded(MachineryRepairPartIssue, "machinery_repair_part_issues")
        delete_guarded(MachineryOperationalStatusEvent, "machinery_operational_status_events")
        delete_guarded(MachineryBreakdownLifecycleEvent, "machinery_breakdown_lifecycle_events")
        delete_guarded(MachineryDefectLifecycleEvent, "machinery_defect_lifecycle_events")
        delete_guarded(MachineryDefectAssignmentEvent, "machinery_defect_assignment_events")
        delete_guarded(MachineryRepairAssignmentEvent, "machinery_repair_assignment_events")
        delete_guarded(MachineryRepairLabourApprovalEvent, "machinery_repair_labour_approval_events")
        delete_guarded(MachineryRepairLabourEntry, "machinery_repair_labour_entries")
        db.execute(delete(MachineryRepairProgressEvent).where(MachineryRepairProgressEvent.company_id == company_id))
        db.execute(delete(MachineryRepairAssignment).where(MachineryRepairAssignment.company_id == company_id))
        db.execute(delete(MachineryBreakdownRepair).where(MachineryBreakdownRepair.company_id == company_id))
        db.execute(delete(MachineryRepairDefect).where(MachineryRepairDefect.company_id == company_id))
        db.execute(delete(MachineryRepair).where(MachineryRepair.company_id == company_id))
        db.execute(delete(MachineryDefect).where(MachineryDefect.company_id == company_id))
        db.execute(delete(MachineryBreakdown).where(MachineryBreakdown.company_id == company_id))
        db.execute(delete(MachineryInspection).where(MachineryInspection.company_id == company_id))
        db.execute(delete(MachineryMaintenanceLabourEntry).where(MachineryMaintenanceLabourEntry.company_id == company_id))
        delete_guarded(MachineryMaintenanceFinding, "machinery_maintenance_findings")
        delete_guarded(MachineryMaintenanceVerification, "machinery_maintenance_verifications")
        db.execute(delete(MachineryMaintenanceEvent).where(MachineryMaintenanceEvent.company_id == company_id))
        db.execute(delete(MachineryMaintenancePlan).where(MachineryMaintenancePlan.company_id == company_id))
        db.execute(delete(MachineryOperatorAssignment).where(MachineryOperatorAssignment.company_id == company_id))
        db.execute(delete(MachineryProjectAssignment).where(MachineryProjectAssignment.company_id == company_id))
        db.execute(delete(MachineryLocationEvent).where(MachineryLocationEvent.company_id == company_id))
        delete_guarded(InventoryToolEvent, "inventory_tool_events")
        delete_guarded(InventoryToolMissingInvestigationNote, "inventory_tool_missing_investigation_notes")
        delete_guarded(InventoryToolMissingInvestigation, "inventory_tool_missing_investigations")
        delete_guarded(InventoryToolCustodyHandoverLine, "inventory_tool_custody_handover_lines")
        delete_guarded(InventoryToolCustodyHandover, "inventory_tool_custody_handovers")
        delete_guarded(InventoryStockTransactionLine, "inventory_stock_transaction_lines")
        delete_guarded(InventoryToolAsset, "inventory_tool_assets")
        delete_guarded(InventoryContainerReclassificationLine, "inventory_container_reclassification_lines")
        delete_guarded(InventoryContainerReclassification, "inventory_container_reclassifications")
        delete_guarded(InventoryStockAdjustmentLine, "inventory_stock_adjustment_lines")
        delete_guarded(InventoryStockAdjustment, "inventory_stock_adjustments")
        delete_guarded(InventoryStockCountLine, "inventory_stock_count_lines")
        delete_guarded(InventoryStockCount, "inventory_stock_counts")
        delete_guarded(InventoryStockReturnLine, "inventory_stock_return_lines")
        delete_guarded(InventoryStockReturn, "inventory_stock_returns")
        delete_guarded(InventoryStockTransferDiscrepancyLine, "inventory_stock_transfer_discrepancy_lines")
        delete_guarded(InventoryStockTransferDiscrepancy, "inventory_stock_transfer_discrepancies")
        delete_guarded(InventoryStockTransferReceiptLine, "inventory_stock_transfer_receipt_lines")
        delete_guarded(InventoryStockTransferReceipt, "inventory_stock_transfer_receipts")
        delete_guarded(InventoryStockTransferLine, "inventory_stock_transfer_lines")
        delete_guarded(InventoryStockTransfer, "inventory_stock_transfers")
        delete_guarded(InventoryStockIssue, "inventory_stock_issues")
        delete_guarded(InventoryReorderAlertEvent, "inventory_reorder_alert_events")
        delete_guarded(InventoryReorderAlert, "inventory_reorder_alerts")
        delete_guarded(InventoryStockReservation, "inventory_stock_reservations")
        delete_guarded(InventoryGoodsReceiptLine, "inventory_goods_receipt_lines")
        delete_guarded(InventoryStockRequestLine, "inventory_stock_request_lines")
        delete_guarded(InventoryGoodsReceipt, "inventory_goods_receipts")
        delete_guarded(InventoryStockRequest, "inventory_stock_requests")
        delete_guarded(InventoryReorderThreshold, "inventory_reorder_thresholds")
        delete_guarded(InventoryStockTransaction, "inventory_stock_transactions")
        db.execute(delete(InventoryLocation).where(InventoryLocation.company_id == company_id))
        db.execute(delete(InventoryItem).where(InventoryItem.company_id == company_id))
        db.execute(delete(SafetyRestrictionTarget).where(SafetyRestrictionTarget.company_id == company_id))
        db.execute(delete(SafetyStopWorkTarget).where(SafetyStopWorkTarget.company_id == company_id))
        db.execute(delete(MachineryOperationalStatusEvent).where(MachineryOperationalStatusEvent.company_id == company_id))
        db.execute(delete(SafetyOperationalRestriction).where(SafetyOperationalRestriction.company_id == company_id))
        db.execute(delete(SafetyStopWorkAction).where(SafetyStopWorkAction.company_id == company_id))
        db.execute(delete(SafetyHazard).where(SafetyHazard.company_id == company_id))
        db.execute(delete(MachineryMeterReadingCorrection).where(MachineryMeterReadingCorrection.company_id == company_id))
        db.execute(delete(MachineryMeterReading).where(MachineryMeterReading.company_id == company_id))
        db.execute(delete(MachineryLifecycleEvent).where(MachineryLifecycleEvent.company_id == company_id))
        db.execute(delete(MachineryOwnershipPeriod).where(MachineryOwnershipPeriod.company_id == company_id))
        db.execute(delete(MachineryTypeAuthorisationRequirement).where(MachineryTypeAuthorisationRequirement.company_id == company_id))
        db.execute(text("DELETE FROM machinery_external_service_records WHERE company_id = :company_id"), {"company_id": company_id})
        db.execute(delete(MachineryAsset).where(MachineryAsset.company_id == company_id))
        db.execute(text("DELETE FROM machinery_inspection_checklist_templates WHERE company_id = :company_id"), {"company_id": company_id})
        db.execute(delete(MachineryType).where(MachineryType.company_id == company_id))
        db.execute(delete(MachineryCategory).where(MachineryCategory.company_id == company_id))
        db.execute(delete(SyncConflict).where(SyncConflict.company_id == company_id))
        delete_guarded(SyncOutboxEvent, "sync_outbox_events")
        db.execute(delete(SyncEntityRevision).where(SyncEntityRevision.company_id == company_id))
        db.execute(delete(SyncCompanySequence).where(SyncCompanySequence.company_id == company_id))
        db.execute(delete(DocumentAttachment).where(DocumentAttachment.company_id == company_id))
        db.execute(delete(DocumentPromotionJob).where(DocumentPromotionJob.company_id == company_id))
        delete_guarded(DocumentScanAttempt, "document_scan_attempts")
        db.execute(delete(DocumentScanJob).where(DocumentScanJob.company_id == company_id))
        delete_guarded(DocumentUploadChunk, "document_upload_chunks")
        # Upload sessions are retained by the application; teardown alone
        # bypasses the explicit delete guard for isolated test-company cleanup.
        db.execute(text(
            "ALTER TABLE document_upload_sessions "
            "DISABLE TRIGGER trg_document_upload_session_delete_guard"
        ))
        db.execute(
            delete(DocumentUploadSession).where(
                DocumentUploadSession.company_id == company_id
            )
        )
        db.execute(text(
            "ALTER TABLE document_upload_sessions "
            "ENABLE TRIGGER trg_document_upload_session_delete_guard"
        ))
        db.commit()
        db.execute(delete(DocumentStorageCopy).where(DocumentStorageCopy.company_id == company_id))
        db.execute(delete(DocumentVersion).where(DocumentVersion.company_id == company_id))
        db.execute(delete(Document).where(Document.company_id == company_id))
        db.execute(delete(DocumentStorageLocation).where(DocumentStorageLocation.company_id == company_id))
        db.execute(delete(ReferenceDataItemVersion).where(ReferenceDataItemVersion.company_id == company_id))
        db.execute(delete(ReferenceDataItem).where(ReferenceDataItem.company_id == company_id))
        db.execute(delete(ReferenceDataCategory).where(ReferenceDataCategory.company_id == company_id))
        db.execute(
            delete(SyncChange).where(SyncChange.company_id == company_id)
        )
        db.execute(
            delete(SyncDevice).where(SyncDevice.company_id == company_id)
        )
        db.execute(delete(EmployeePayRate).where(EmployeePayRate.company_id == company_id))
        db.execute(delete(PositionPayRate).where(PositionPayRate.company_id == company_id))
        db.execute(delete(CompanyPayrollSettings).where(CompanyPayrollSettings.company_id == company_id))
        db.execute(delete(AttendanceWorkEntry).where(AttendanceWorkEntry.company_id == company_id))
        delete_guarded(AttendanceReviewEvent, "attendance_review_events")
        delete_guarded(OvertimeReviewEvent, "overtime_review_events")
        db.execute(delete(OvertimeRecord).where(OvertimeRecord.company_id == company_id))
        db.execute(delete(AttendanceRecord).where(AttendanceRecord.company_id == company_id))
        db.execute(delete(ProjectTeamHandover).where(ProjectTeamHandover.company_id == company_id))
        db.execute(delete(OperationalTaskWorkforceRequirement).where(OperationalTaskWorkforceRequirement.company_id == company_id))
        db.execute(delete(TrainingProgramEvent).where(TrainingProgramEvent.company_id == company_id))
        db.execute(delete(TrainingParticipationEvent).where(TrainingParticipationEvent.company_id == company_id))
        db.execute(delete(SupervisedWorkRecord).where(SupervisedWorkRecord.company_id == company_id))
        db.execute(delete(TrainingSessionAttendance).where(TrainingSessionAttendance.company_id == company_id))
        db.execute(delete(TrainingParticipation).where(TrainingParticipation.company_id == company_id))
        db.execute(delete(TrainingSession).where(TrainingSession.company_id == company_id))
        db.execute(delete(TrainingProgram).where(TrainingProgram.company_id == company_id))
        db.execute(delete(EmployeeExperienceEvent).where(EmployeeExperienceEvent.company_id == company_id))
        db.execute(delete(EmployeeExperienceRecord).where(EmployeeExperienceRecord.company_id == company_id))
        db.execute(delete(EmployeeQualificationEvent).where(EmployeeQualificationEvent.company_id == company_id))
        db.execute(delete(EmployeeQualification).where(EmployeeQualification.company_id == company_id))
        db.execute(delete(EmployeeAuthorisationEvent).where(EmployeeAuthorisationEvent.company_id == company_id))
        db.execute(delete(EmployeeOperationalAuthorisation).where(EmployeeOperationalAuthorisation.company_id == company_id))
        db.execute(delete(EmployeeCompetencyAssessment).where(EmployeeCompetencyAssessment.company_id == company_id))
        db.execute(delete(OperationalTaskCompletionReport).where(OperationalTaskCompletionReport.company_id == company_id))
        db.execute(delete(OperationalTaskProgressUpdate).where(OperationalTaskProgressUpdate.company_id == company_id))
        db.execute(delete(OperationalTaskDependency).where(OperationalTaskDependency.company_id == company_id))
        db.execute(delete(OperationalTaskContributor).where(OperationalTaskContributor.company_id == company_id))
        db.execute(delete(OperationalTaskAssignmentHistory).where(OperationalTaskAssignmentHistory.company_id == company_id))
        db.execute(delete(OperationalTaskStatusHistory).where(OperationalTaskStatusHistory.company_id == company_id))
        db.execute(delete(OperationalTask).where(OperationalTask.company_id == company_id))
        db.execute(delete(CompetencyDefinition).where(CompetencyDefinition.company_id == company_id))
        db.execute(delete(AuthorisationDefinition).where(AuthorisationDefinition.company_id == company_id))
        db.execute(delete(OperationalMilestone).where(OperationalMilestone.company_id == company_id))
        db.execute(delete(OperationalActivity).where(OperationalActivity.company_id == company_id))
        db.execute(delete(OperationalWorkStage).where(OperationalWorkStage.company_id == company_id))
        db.execute(delete(OperationalPlanRevision).where(OperationalPlanRevision.company_id == company_id))
        db.execute(delete(OperationalPlan).where(OperationalPlan.company_id == company_id))
        db.execute(delete(ProjectManagementDecision).where(ProjectManagementDecision.company_id == company_id))
        db.execute(delete(ProjectPriorityHistory).where(ProjectPriorityHistory.company_id == company_id))
        db.execute(delete(ProjectTeamAppointment).where(ProjectTeamAppointment.company_id == company_id))
        db.execute(delete(ProjectLocationAssignment).where(ProjectLocationAssignment.company_id == company_id))
        db.execute(delete(ProjectLocation).where(ProjectLocation.company_id == company_id))
        db.execute(delete(ProjectSiteAssignment).where(ProjectSiteAssignment.company_id == company_id))
        db.execute(delete(ProjectDepartmentAssignment).where(ProjectDepartmentAssignment.company_id == company_id))
        db.execute(
            delete(EmploymentAssignment).where(
                EmploymentAssignment.company_id == company_id
            )
        )
        # Onboarding now creates a permanent employment-period record.
        # Remove append-only history in test teardown before deleting its parent.
        delete_guarded(EmploymentStatusEvent, "employment_status_events")
        delete_guarded(EmploymentPeriod, "employment_periods")
        db.execute(
            delete(MembershipRole).where(
                MembershipRole.company_id == company_id
            )
        )
        db.execute(delete(Project).where(Project.company_id == company_id))
        db.execute(delete(Position).where(Position.company_id == company_id))
        db.execute(delete(Department).where(Department.company_id == company_id))
        db.execute(delete(Site).where(Site.company_id == company_id))
        db.execute(
            delete(Employee).where(Employee.company_id == company_id)
        )
        company_user_ids = list(
            db.scalars(
                select(CompanyMembership.user_id).where(
                    CompanyMembership.company_id == company_id
                )
            ).all()
        )
        db.execute(
            delete(AuthSession).where(
                AuthSession.user_id.in_(company_user_ids)
            )
        )
        db.execute(
            delete(RolePermission).where(
                RolePermission.role_id.in_(
                    select(Role.id).where(Role.company_id == company_id)
                )
            )
        )
        db.execute(
            delete(CompanyMembership).where(
                CompanyMembership.company_id == company_id
            )
        )
        db.execute(
            delete(User).where(User.id.in_(company_user_ids))
        )
        db.execute(delete(Role).where(Role.company_id == company_id))
        db.execute(delete(Company).where(Company.id == company_id))
        db.commit()


@pytest.fixture
def test_company(api_context):
    return api_context["company"]


@pytest.fixture
def auth_headers(api_context):
    return api_context["headers"]


@pytest.mark.parametrize(
    ("resource", "payload"),
    [
        ("sites", {"code": "NORTH", "name": "Northern Site"}),
        ("departments", {"code": "OPS", "name": "Operations"}),
        ("projects", {"code": "ROAD-01", "name": "Road Project"}),
        ("positions", {"code": "OPERATOR", "name": "Equipment Operator"}),
    ],
)
def test_organisation_register_lifecycle(
    test_company, auth_headers, resource, payload
):
    base = f"/api/v1/companies/{test_company['id']}/{resource}"

    created = client.post(base, headers=auth_headers, json=payload)
    assert created.status_code == 201, created.text
    item = created.json()
    assert item["code"] == payload["code"]
    assert item["is_active"] is True

    listed = client.get(base, headers=auth_headers)
    assert listed.status_code == 200
    assert any(row["id"] == item["id"] for row in listed.json())

    updated = client.patch(
        f"{base}/{item['id']}",
        headers=auth_headers,
        json={"name": "Updated Register Name"},
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["name"] == "Updated Register Name"

    if resource == "projects":
        premature_completion = client.post(
            f"/api/v1/companies/{test_company['id']}/projects/{item['id']}/status",
            headers=auth_headers,
            json={
                "new_status": "completed",
                "reason": "Completion is blocked until closeout controls exist",
            },
        )
        assert premature_completion.status_code == 409

        abandoned = client.post(
            f"/api/v1/companies/{test_company['id']}/projects/{item['id']}/status",
            headers=auth_headers,
            json={
                "new_status": "abandoned",
                "reason": "Register lifecycle test uses the controlled abandonment path",
            },
        )
        assert abandoned.status_code == 201, abandoned.text

    deactivated = client.patch(
        f"{base}/{item['id']}",
        headers=auth_headers,
        json={"is_active": False},
    )
    assert deactivated.status_code == 200, deactivated.text
    assert deactivated.json()["is_active"] is False

    active_list = client.get(base, headers=auth_headers)
    assert all(row["id"] != item["id"] for row in active_list.json())

    all_list = client.get(
        base, headers=auth_headers, params={"include_inactive": True}
    )
    assert any(row["id"] == item["id"] for row in all_list.json())


@pytest.mark.parametrize("resource", ["sites", "departments", "projects", "positions"])
def test_organisation_duplicate_code_returns_conflict(
    test_company, auth_headers, resource
):
    base = f"/api/v1/companies/{test_company['id']}/{resource}"
    payload = {"code": "DUPLICATE", "name": "Duplicate Test"}

    first = client.post(base, headers=auth_headers, json=payload)
    assert first.status_code == 201, first.text

    second = client.post(
        base,
        headers=auth_headers,
        json={"code": " duplicate ", "name": "Another Record"},
    )
    assert second.status_code == 409


@pytest.mark.parametrize(
    "resource,entity_type,create_extra,update_fields",
    [
        ("sites", "site", {}, {"description": "Updated description"}),
        ("departments", "department", {}, {"description": "Updated description"}),
        (
            "positions",
            "position",
            {"rain_day_eligible": False},
            {"rain_day_eligible": True},
        ),
    ],
)
def test_organisation_reference_mutations_write_transactional_sync_events(
    test_company, auth_headers, resource, entity_type, create_extra, update_fields
):
    base = f"/api/v1/companies/{test_company['id']}/{resource}"
    created_payload = {
        "code": f"SYNC-{entity_type.upper()}",
        "name": f"Sync {entity_type.title()}",
        "description": "Initial description",
        **create_extra,
    }
    created = client.post(base, headers=auth_headers, json=created_payload)
    assert created.status_code == 201, created.text
    item_id = uuid.UUID(created.json()["id"])

    updated = client.patch(
        f"{base}/{item_id}",
        headers=auth_headers,
        json=update_fields,
    )
    assert updated.status_code == 200, updated.text

    deactivated = client.patch(
        f"{base}/{item_id}",
        headers=auth_headers,
        json={"is_active": False},
    )
    assert deactivated.status_code == 200, deactivated.text

    expected_create_payload = {
        "id": str(item_id),
        "company_id": str(uuid.UUID(test_company["id"])),
        "code": f"SYNC-{entity_type.upper()}",
        "description": "Initial description",
        "name": f"Sync {entity_type.title()}",
        "is_active": True,
        **create_extra,
    }
    with SessionLocal() as db:
        events = db.scalars(
            select(SyncOutboxEvent)
            .where(
                SyncOutboxEvent.company_id == uuid.UUID(test_company["id"]),
                SyncOutboxEvent.entity_type == entity_type,
                SyncOutboxEvent.entity_id == item_id,
            )
            .order_by(SyncOutboxEvent.company_revision)
        ).all()

        assert len(events) == 3
        assert [event.operation_type for event in events] == [
            "create", "update", "update"
        ]
        assert [event.entity_revision for event in events] == [1, 2, 3]
        assert events[0].payload == expected_create_payload
        assert events[1].payload == update_fields
        assert events[2].payload == {"is_active": False}
        assert all(event.actor_user_id is not None for event in events)
        assert all(event.origin_device_id is None for event in events)
        assert all(event.source_change_id is None for event in events)


def test_project_date_update_cannot_create_invalid_range(
    test_company, auth_headers
):
    base = f"/api/v1/companies/{test_company['id']}/projects"
    created = client.post(
        base,
        headers=auth_headers,
        json={
            "code": "DATES",
            "name": "Date Validation Project",
            "start_date": "2026-01-10",
            "end_date": "2026-01-20",
        },
    )
    assert created.status_code == 201, created.text

    invalid = client.patch(
        f"{base}/{created.json()['id']}",
        headers=auth_headers,
        json={"start_date": "2026-02-01"},
    )
    assert invalid.status_code == 422

    telematics = client.post(
        base_url, headers=headers,
        json={"meter_type": "hour_meter", "reading_value": "130", "unit": "hours",
              "reading_at": (second_at + timedelta(hours=1)).isoformat(),
              "source": "telematics"},
    )
    assert telematics.status_code == 409, telematics.text
    assert "telematics ingestion" in telematics.json()["detail"].lower()


def test_organisation_read_permission_does_not_allow_changes(api_context):
    from sqlalchemy import delete, select

    with SessionLocal() as db:
        permission_id = db.scalar(
            select(Permission.id).where(Permission.code == "sites.manage")
        )
        db.execute(
            delete(RolePermission).where(
                RolePermission.role_id == uuid.UUID(api_context["role_id"]),
                RolePermission.permission_id == permission_id,
            )
        )
        db.commit()

    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    base = f"/api/v1/companies/{company_id}/sites"

    assert client.get(base, headers=headers).status_code == 200

    denied = client.post(
        base,
        headers=headers,
        json={"code": "NO-CREATE", "name": "Must Not Be Created"},
    )
    assert denied.status_code == 403


def test_organisation_read_permission_is_required(api_context):
    with SessionLocal() as db:
        permission_id = db.scalar(
            select(Permission.id).where(Permission.code == "sites.read")
        )
        db.execute(
            delete(RolePermission).where(
                RolePermission.role_id == uuid.UUID(api_context["role_id"]),
                RolePermission.permission_id == permission_id,
            )
        )
        db.commit()

    response = client.get(
        f"/api/v1/companies/{api_context['company']['id']}/sites",
        headers=api_context["headers"],
    )
    assert response.status_code == 403


def test_organisation_register_is_company_isolated(auth_headers):
    response = client.get(
        f"/api/v1/companies/{uuid.uuid4()}/sites",
        headers=auth_headers,
    )
    assert response.status_code == 404


def test_organisation_changes_are_audited(test_company, auth_headers):
    base = f"/api/v1/companies/{test_company['id']}/sites"
    created = client.post(
        base,
        headers=auth_headers,
        json={"code": "AUDIT", "name": "Audit Test Site"},
    )
    assert created.status_code == 201, created.text
    item_id = created.json()["id"]

    updated = client.patch(
        f"{base}/{item_id}",
        headers=auth_headers,
        json={"name": "Audited Site"},
    )
    assert updated.status_code == 200, updated.text

    with SessionLocal() as db:
        actions = set(
            db.scalars(
                select(AuditLog.action).where(
                    AuditLog.company_id == uuid.UUID(test_company["id"]),
                    AuditLog.entity_id == item_id,
                )
            ).all()
        )

    assert "sites.created" in actions
    assert "sites.updated" in actions


def test_company_endpoints_require_authentication():
    response = client.get("/api/v1/companies")
    assert response.status_code == 401


def test_company_creation_is_reserved_for_provisioning(auth_headers):
    response = client.post(
        "/api/v1/companies",
        headers=auth_headers,
        json={
            "code": f"TST-{uuid.uuid4().hex[:10].upper()}",
            "name": "Not Allowed Company",
        },
    )

    assert response.status_code == 403


def test_create_and_retrieve_company(test_company, auth_headers):
    response = client.get(
        f"/api/v1/companies/{test_company['id']}",
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert response.json()["id"] == test_company["id"]
    assert response.json()["code"] == test_company["code"]
    assert response.json()["name"] == "Temporary API Test Company"


def test_company_list_contains_authorized_company(test_company, auth_headers):
    response = client.get(
        "/api/v1/companies",
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert any(
        item["id"] == test_company["id"]
        for item in response.json()
    )


def test_company_outside_membership_is_not_visible(auth_headers):
    response = client.get(
        f"/api/v1/companies/{uuid.uuid4()}",
        headers=auth_headers,
    )

    assert response.status_code == 404


def test_create_retrieve_and_list_employee(test_company, auth_headers):
    response = client.post(
        "/api/v1/employees",
        headers=auth_headers,
        json={
            "company_id": test_company["id"],
            "employee_number": "  tst-employee-001  ",
            "first_name": "  Alex  ",
            "last_name": "  Example  ",
            "preferred_name": "  Al  ",
        },
    )

    assert response.status_code == 201, response.text
    employee = response.json()

    assert employee["employee_number"] == "TST-EMPLOYEE-001"
    assert employee["first_name"] == "Alex"
    assert employee["last_name"] == "Example"
    assert employee["preferred_name"] == "Al"

    retrieved = client.get(
        f"/api/v1/employees/{employee['id']}",
        headers=auth_headers,
    )
    assert retrieved.status_code == 200
    assert retrieved.json()["id"] == employee["id"]

    listed = client.get(
        "/api/v1/employees",
        headers=auth_headers,
        params={"company_id": test_company["id"]},
    )
    assert listed.status_code == 200
    assert any(item["id"] == employee["id"] for item in listed.json())


def test_duplicate_employee_number_returns_conflict(
    test_company, auth_headers
):
    employee_data = {
        "company_id": test_company["id"],
        "employee_number": "TST-DUPLICATE-001",
        "first_name": "Temporary",
        "last_name": "Employee",
    }

    first = client.post(
        "/api/v1/employees",
        headers=auth_headers,
        json=employee_data,
    )
    assert first.status_code == 201, first.text

    duplicate_data = {
        **employee_data,
        "employee_number": "  tst-duplicate-001  ",
    }
    second = client.post(
        "/api/v1/employees",
        headers=auth_headers,
        json=duplicate_data,
    )

    assert second.status_code == 409


def test_employee_requires_existing_company(auth_headers):
    response = client.post(
        "/api/v1/employees",
        headers=auth_headers,
        json={
            "company_id": str(uuid.uuid4()),
            "employee_number": "TST-NO-COMPANY",
            "first_name": "Temporary",
            "last_name": "Employee",
        },
    )

    assert response.status_code == 404


def test_missing_employee_returns_404(auth_headers):
    response = client.get(
        f"/api/v1/employees/{uuid.uuid4()}",
        headers=auth_headers,
    )
    assert response.status_code == 404


def test_employee_endpoints_require_authentication(test_company):
    response = client.get(
        "/api/v1/employees",
        params={"company_id": test_company["id"]},
    )
    assert response.status_code == 401


def test_whitespace_only_employee_fields_are_rejected(
    test_company, auth_headers
):
    base_data = {
        "company_id": test_company["id"],
        "employee_number": "TST-VALIDATION-001",
        "first_name": "Temporary",
        "last_name": "Employee",
    }

    blank_number = client.post(
        "/api/v1/employees",
        headers=auth_headers,
        json={**base_data, "employee_number": "     "},
    )
    assert blank_number.status_code == 422

    blank_first_name = client.post(
        "/api/v1/employees",
        headers=auth_headers,
        json={**base_data, "first_name": "     "},
    )
    assert blank_first_name.status_code == 422

    blank_last_name = client.post(
        "/api/v1/employees",
        headers=auth_headers,
        json={**base_data, "last_name": "     "},
    )
    assert blank_last_name.status_code == 422


def test_company_access_requires_permission(api_context):
    """Membership alone must not grant access without the required permission."""
    company_id = uuid.UUID(api_context["company"]["id"])

    with SessionLocal() as db:
        permission = db.scalar(
            select(Permission).where(Permission.code == "company.read")
        )
        assert permission is not None

        db.execute(
            delete(RolePermission).where(
                RolePermission.permission_id == permission.id,
                RolePermission.role_id.in_(
                    select(Role.id).where(
                        Role.code.like("api_test_%")
                    )
                ),
            )
        )
        db.commit()

    response = client.get(
        f"/api/v1/companies/{company_id}",
        headers=api_context["headers"],
    )
    assert response.status_code == 403


def test_employee_from_another_company_is_not_visible(
    api_context,
):
    """A valid login must not expose another company's employee records."""
    other_company = Company(
        code=f"OTH-{uuid.uuid4().hex[:10].upper()}",
        name="Separate Test Company",
    )

    with SessionLocal() as db:
        db.add(other_company)
        db.flush()

        employee = Employee(
            company_id=other_company.id,
            employee_number="OTHER-001",
            first_name="Private",
            last_name="Employee",
        )
        db.add(employee)
        db.commit()

        other_company_id = other_company.id
        employee_id = employee.id

    try:
        response = client.get(
            f"/api/v1/employees/{employee_id}",
            headers=api_context["headers"],
        )
        assert response.status_code == 404

        # Explicitly requesting another company's employees must also fail.
        explicit_list = client.get(
            "/api/v1/employees",
            headers=api_context["headers"],
            params={"company_id": str(other_company_id)},
        )
        assert explicit_list.status_code == 404

        # Creating an employee in another company must be rejected.
        creation = client.post(
            "/api/v1/employees",
            headers=api_context["headers"],
            json={
                "company_id": str(other_company_id),
                "employee_number": "UNAUTHORISED-001",
                "first_name": "Private",
                "last_name": "Employee",
            },
        )
        assert creation.status_code == 404

        # The company itself must not appear in the authorised company list.
        companies = client.get(
            "/api/v1/companies",
            headers=api_context["headers"],
        )
        assert companies.status_code == 200
        assert all(
            item["id"] != str(other_company_id)
            for item in companies.json()
        )

        listed = client.get(
            "/api/v1/employees",
            headers=api_context["headers"],
        )
        assert listed.status_code == 200
        assert all(
            item["company_id"] != str(other_company_id)
            for item in listed.json()
        )
    finally:
        with SessionLocal() as db:
            db.execute(
                delete(Employee).where(Employee.company_id == other_company_id)
            )
            db.execute(
                delete(Company).where(Company.id == other_company_id)
            )
            db.commit()



def test_employee_read_requires_permission(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])

    with SessionLocal() as db:
        permission = db.scalar(
            select(Permission).where(Permission.code == "employees.read")
        )
        assert permission is not None

        role = db.scalar(
            select(Role).where(Role.company_id == company_id)
        )
        assert role is not None

        db.execute(
            delete(RolePermission).where(
                RolePermission.role_id == role.id,
                RolePermission.permission_id == permission.id,
            )
        )
        db.commit()

    response = client.get(
        "/api/v1/employees",
        headers=api_context["headers"],
        params={"company_id": str(company_id)},
    )
    assert response.status_code == 403


def test_employee_creation_requires_permission(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])

    with SessionLocal() as db:
        permission = db.scalar(
            select(Permission).where(Permission.code == "employees.create")
        )
        assert permission is not None

        role = db.scalar(
            select(Role).where(Role.company_id == company_id)
        )
        assert role is not None

        db.execute(
            delete(RolePermission).where(
                RolePermission.role_id == role.id,
                RolePermission.permission_id == permission.id,
            )
        )
        db.commit()

    response = client.post(
        "/api/v1/employees",
        headers=api_context["headers"],
        json={
            "company_id": str(company_id),
            "employee_number": "NO-PERMISSION-001",
            "first_name": "Test",
            "last_name": "Employee",
        },
    )
    assert response.status_code == 403


def test_company_user_account_lifecycle(api_context):
    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    suffix = uuid.uuid4().hex[:12]
    username = f"new_user_{suffix}"
    email = f"new_user_{suffix}@example.invalid"
    created_user_id = None
    membership_id = None

    try:
        created = client.post(
            f"/api/v1/companies/{company_id}/users",
            headers=headers,
            json={
                "username": username,
                "email": email,
                "password": "Secure-Test-Password-2026!",
            },
        )
        assert created.status_code == 201, created.text

        membership = created.json()
        created_user_id = membership["user_id"]
        membership_id = membership["id"]

        assert membership["company_id"] == company_id
        assert membership["is_active"] is True

        listed = client.get(
            f"/api/v1/companies/{company_id}/users",
            headers=headers,
        )
        assert listed.status_code == 200, listed.text

        account = next(
            item for item in listed.json()
            if item["user_id"] == created_user_id
        )
        assert account["username"] == username
        assert account["email"] == email
        assert account["user_is_active"] is True
        assert account["membership_is_active"] is True

        deactivated = client.patch(
            f"/api/v1/companies/{company_id}/memberships/{membership_id}",
            headers=headers,
            json={"is_active": False},
        )
        assert deactivated.status_code == 200, deactivated.text
        assert deactivated.json()["is_active"] is False

        reactivated = client.patch(
            f"/api/v1/companies/{company_id}/memberships/{membership_id}",
            headers=headers,
            json={"is_active": True},
        )
        assert reactivated.status_code == 200, reactivated.text
        assert reactivated.json()["is_active"] is True

    finally:
        if created_user_id:
            with SessionLocal() as db:
                db.execute(
                    delete(CompanyMembership).where(
                        CompanyMembership.id == uuid.UUID(membership_id)
                    )
                )
                db.execute(
                    delete(AuthSession).where(
                        AuthSession.user_id == uuid.UUID(created_user_id)
                    )
                )
                db.execute(
                    delete(User).where(
                        User.id == uuid.UUID(created_user_id)
                    )
                )
                db.commit()


def test_company_user_creation_rejects_duplicate_username(api_context):
    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    existing_username = None

    with SessionLocal() as db:
        existing_username = db.scalar(
            select(User.username).where(
                User.id == uuid.UUID(
                    # The authenticated test user belongs to this context.
                    client.get(
                        "/api/v1/auth/me",
                        headers=headers,
                    ).json()["id"]
                )
            )
        )

    response = client.post(
        f"/api/v1/companies/{company_id}/users",
        headers=headers,
        json={
            "username": existing_username,
            "email": f"duplicate_{uuid.uuid4().hex[:12]}@example.invalid",
            "password": "Secure-Test-Password-2026!",
        },
    )

    assert response.status_code == 409



def test_company_role_administration_lifecycle(api_context):
    company_id = api_context["company"]["id"]
    headers = api_context["headers"]

    created = client.post(
        f"/api/v1/companies/{company_id}/roles",
        headers=headers,
        json={
            "code": "field_supervisor",
            "name": "Field Supervisor",
            "description": "Supervises field operations.",
            "permission_codes": ["employees.read", "users.read"],
        },
    )
    assert created.status_code == 201, created.text
    role = created.json()
    role_id = role["id"]

    assert role["code"] == "field_supervisor"
    assert role["permission_codes"] == ["employees.read", "users.read"]

    listed = client.get(
        f"/api/v1/companies/{company_id}/roles",
        headers=headers,
    )
    assert listed.status_code == 200, listed.text
    assert any(item["id"] == role_id for item in listed.json())

    catalogue = client.get(
        f"/api/v1/companies/{company_id}/permissions",
        headers=headers,
    )
    assert catalogue.status_code == 200, catalogue.text
    assert "employees.read" in {
        item["code"] for item in catalogue.json()
    }

    updated = client.patch(
        f"/api/v1/companies/{company_id}/roles/{role_id}",
        headers=headers,
        json={
            "name": "Senior Field Supervisor",
            "permission_codes": ["employees.read"],
        },
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["name"] == "Senior Field Supervisor"
    assert updated.json()["permission_codes"] == ["employees.read"]

    with SessionLocal() as db:
        event = db.scalar(
            select(AuditLog).where(
                AuditLog.action == "role.updated",
                AuditLog.entity_id == role_id,
            )
        )
        assert event is not None
        assert event.details == {
            "changed_fields": ["name", "permission_codes"],
            "before": {
                "name": "Field Supervisor",
                "description": "Supervises field operations.",
                "permission_codes": ["employees.read", "users.read"],
            },
            "after": {
                "name": "Senior Field Supervisor",
                "description": "Supervises field operations.",
                "permission_codes": ["employees.read"],
            },
        }

    fetched = client.get(
        f"/api/v1/companies/{company_id}/roles/{role_id}",
        headers=headers,
    )
    assert fetched.status_code == 200, fetched.text
    assert fetched.json()["name"] == "Senior Field Supervisor"

    with SessionLocal() as db:
        db.execute(
            delete(RolePermission).where(
                RolePermission.role_id == uuid.UUID(role_id)
            )
        )
        db.execute(
            delete(Role).where(Role.id == uuid.UUID(role_id))
        )
        db.commit()


def test_role_administrator_cannot_grant_unheld_permission(api_context):
    company_id = api_context["company"]["id"]
    headers = api_context["headers"]

    response = client.post(
        f"/api/v1/companies/{company_id}/roles",
        headers=headers,
        json={
            "code": "unauthorised_role",
            "name": "Unauthorised Role",
            "permission_codes": ["payroll.manage"],
        },
    )
    assert response.status_code == 403, response.text

    with SessionLocal() as db:
        role = db.scalar(
            select(Role).where(
                Role.company_id == uuid.UUID(company_id),
                Role.code == "unauthorised_role",
            )
        )
        assert role is None


def test_role_code_conflict_returns_409(api_context):
    company_id = api_context["company"]["id"]
    headers = api_context["headers"]

    payload = {
        "code": "duplicate_role",
        "name": "Duplicate Role",
        "permission_codes": [],
    }

    first = client.post(
        f"/api/v1/companies/{company_id}/roles",
        headers=headers,
        json=payload,
    )
    assert first.status_code == 201, first.text

    second = client.post(
        f"/api/v1/companies/{company_id}/roles",
        headers=headers,
        json=payload,
    )
    assert second.status_code == 409, second.text

    with SessionLocal() as db:
        role = db.scalar(
            select(Role).where(
                Role.company_id == uuid.UUID(company_id),
                Role.code == "duplicate_role",
            )
        )
        if role is not None:
            db.execute(
                delete(RolePermission).where(
                    RolePermission.role_id == role.id
                )
            )
            db.delete(role)
            db.commit()




def test_cannot_revoke_last_active_company_administrator_assignment(
    api_context,
):
    company_id = api_context["company"]["id"]
    membership_id = api_context["membership_id"]
    role_id = api_context["role_id"]

    with SessionLocal() as db:
        assignment = db.scalar(
            select(MembershipRole).where(
                MembershipRole.membership_id == uuid.UUID(membership_id),
                MembershipRole.role_id == uuid.UUID(role_id),
                MembershipRole.scope_type == "company",
                MembershipRole.is_active.is_(True),
            )
        )
        assert assignment is not None
        assignment_id = str(assignment.id)

    response = client.patch(
        (
            f"/api/v1/companies/{company_id}/memberships/"
            f"{membership_id}/roles/{assignment_id}"
        ),
        headers=api_context["headers"],
        json={"is_active": False},
    )

    assert response.status_code == 409, response.text
    assert "last active administrator" in response.json()["detail"]

    with SessionLocal() as db:
        assignment = db.get(MembershipRole, uuid.UUID(assignment_id))
        assert assignment is not None
        assert assignment.is_active is True


def test_add_existing_company_member_and_reject_duplicate(api_context):
    company_id = api_context["company"]["id"]
    suffix = uuid.uuid4().hex[:12]
    user = User(
        username=f"existing_member_{suffix}",
        email=f"existing_member_{suffix}@example.invalid",
        password_hash="test-only-not-a-real-password-hash",
        is_active=True,
    )

    with SessionLocal() as db:
        db.add(user)
        db.commit()
        user_id = user.id

    try:
        url = f"/api/v1/companies/{company_id}/memberships"
        payload = {"user_id": str(user_id)}

        created = client.post(
            url,
            headers=api_context["headers"],
            json=payload,
        )
        assert created.status_code == 201, created.text
        membership_id = created.json()["id"]

        duplicate = client.post(
            url,
            headers=api_context["headers"],
            json=payload,
        )
        assert duplicate.status_code == 409, duplicate.text

    finally:
        with SessionLocal() as db:
            db.execute(
                delete(MembershipRole).where(
                    MembershipRole.membership_id == membership_id
                )
            ) if "membership_id" in locals() else None
            db.execute(
                delete(CompanyMembership).where(
                    CompanyMembership.user_id == user_id,
                    CompanyMembership.company_id
                    == uuid.UUID(company_id),
                )
            )
            db.execute(delete(User).where(User.id == user_id))
            db.commit()


def test_membership_role_assignment_lifecycle(api_context):
    company_id = api_context["company"]["id"]
    membership_id = api_context["membership_id"]
    headers = api_context["headers"]

    with SessionLocal() as db:
        permission = db.scalar(
            select(Permission).where(Permission.code == "employees.read")
        )
        role = Role(
            company_id=uuid.UUID(company_id),
            code=f"assignment_test_{uuid.uuid4().hex[:12]}",
            name="Assignment Lifecycle Test",
        )
        db.add(role)
        db.flush()
        db.add(RolePermission(role_id=role.id, permission_id=permission.id))
        db.commit()
        role_id = str(role.id)

    base_url = (
        f"/api/v1/companies/{company_id}/memberships/"
        f"{membership_id}/roles"
    )

    try:
        created = client.post(
            base_url,
            headers=headers,
            json={"role_id": role_id, "scope_type": "company"},
        )
        assert created.status_code == 201, created.text
        assignment = created.json()
        assignment_id = assignment["id"]
        assert assignment["is_active"] is True
        assert assignment["scope_type"] == "company"

        duplicate = client.post(
            base_url,
            headers=headers,
            json={"role_id": role_id, "scope_type": "company"},
        )
        assert duplicate.status_code == 409, duplicate.text

        listed = client.get(base_url, headers=headers)
        assert listed.status_code == 200, listed.text
        assert any(item["id"] == assignment_id for item in listed.json())

        revoked = client.patch(
            f"{base_url}/{assignment_id}",
            headers=headers,
            json={"is_active": False},
        )
        assert revoked.status_code == 200, revoked.text
        assert revoked.json()["is_active"] is False

        # The inactive historical assignment remains visible.
        listed = client.get(base_url, headers=headers)
        assert listed.status_code == 200, listed.text
        historical = next(
            item for item in listed.json()
            if item["id"] == assignment_id
        )
        assert historical["is_active"] is False

        reactivated = client.patch(
            f"{base_url}/{assignment_id}",
            headers=headers,
            json={"is_active": True},
        )
        assert reactivated.status_code == 200, reactivated.text
        assert reactivated.json()["is_active"] is True

        with SessionLocal() as db:
            actions = set(
                db.scalars(
                    select(AuditLog.action).where(
                        AuditLog.entity_type == "membership_role",
                        AuditLog.entity_id == assignment_id,
                    )
                ).all()
            )
            assert "membership_role.assigned" in actions
            assert "membership_role.revoked" in actions
            assert "membership_role.reactivated" in actions

    finally:
        with SessionLocal() as db:
            db.execute(
                delete(MembershipRole).where(
                    MembershipRole.membership_id
                    == uuid.UUID(membership_id),
                    MembershipRole.role_id == uuid.UUID(role_id),
                )
            )
            db.execute(
                delete(RolePermission).where(
                    RolePermission.role_id == uuid.UUID(role_id)
                )
            )
            db.execute(
                delete(Role).where(Role.id == uuid.UUID(role_id))
            )
            db.commit()


def test_membership_role_assignment_rejects_unheld_permission(api_context):
    company_id = api_context["company"]["id"]
    membership_id = api_context["membership_id"]
    headers = api_context["headers"]

    with SessionLocal() as db:
        permission = db.scalar(
            select(Permission).where(Permission.code == "payroll.manage")
        )
        assert permission is not None

        role = Role(
            company_id=uuid.UUID(company_id),
            code=f"forbidden_assignment_{uuid.uuid4().hex[:12]}",
            name="Forbidden Assignment Test",
        )
        db.add(role)
        db.flush()
        db.add(RolePermission(role_id=role.id, permission_id=permission.id))
        db.commit()
        role_id = str(role.id)

    try:
        response = client.post(
            (
                f"/api/v1/companies/{company_id}/memberships/"
                f"{membership_id}/roles"
            ),
            headers=headers,
            json={"role_id": role_id, "scope_type": "company"},
        )
        assert response.status_code == 403, response.text

        with SessionLocal() as db:
            assignment = db.scalar(
                select(MembershipRole).where(
                    MembershipRole.membership_id
                    == uuid.UUID(membership_id),
                    MembershipRole.role_id == uuid.UUID(role_id),
                    MembershipRole.is_active.is_(True),
                )
            )
            assert assignment is None

    finally:
        with SessionLocal() as db:
            db.execute(
                delete(MembershipRole).where(
                    MembershipRole.role_id == uuid.UUID(role_id)
                )
            )
            db.execute(
                delete(RolePermission).where(
                    RolePermission.role_id == uuid.UUID(role_id)
                )
            )
            db.execute(
                delete(Role).where(Role.id == uuid.UUID(role_id))
            )
            db.commit()


def test_revoked_administrator_role_does_not_prevent_last_admin_protection(
    api_context,
):
    company_id = uuid.UUID(api_context["company"]["id"])
    membership_id = uuid.UUID(api_context["membership_id"])
    role_id = uuid.UUID(api_context["role_id"])
    suffix = uuid.uuid4().hex[:12]
    secondary_user_id = None
    secondary_membership_id = None
    assignment_id = None

    try:
        with SessionLocal() as db:
            secondary_user = User(
                username=f"revoked_admin_{suffix}",
                password_hash="test-only-not-a-real-password-hash",
                is_active=True,
            )
            db.add(secondary_user)
            db.flush()

            secondary_membership = CompanyMembership(
                user_id=secondary_user.id,
                company_id=company_id,
                is_active=True,
            )
            db.add(secondary_membership)
            db.flush()

            revoked_assignment = MembershipRole(
                company_id=company_id,
                membership_id=secondary_membership.id,
                role_id=role_id,
                scope_type="company",
                is_active=False,
            )
            db.add(revoked_assignment)
            db.commit()

            secondary_user_id = secondary_user.id
            secondary_membership_id = secondary_membership.id
            assignment_id = revoked_assignment.id

        response = client.patch(
            (
                f"/api/v1/companies/{company_id}/memberships/"
                f"{membership_id}"
            ),
            headers=api_context["headers"],
            json={"is_active": False},
        )

        assert response.status_code == 409, response.text
        assert "last active administrator" in response.json()["detail"]

    finally:
        with SessionLocal() as db:
            if assignment_id:
                db.execute(
                    delete(MembershipRole).where(
                        MembershipRole.id == assignment_id
                    )
                )
            if secondary_membership_id:
                db.execute(
                    delete(CompanyMembership).where(
                        CompanyMembership.id == secondary_membership_id
                    )
                )
            if secondary_user_id:
                db.execute(
                    delete(User).where(User.id == secondary_user_id)
                )
            db.commit()


def test_role_update_cannot_remove_last_company_administrator(
    api_context,
):
    company_id = api_context["company"]["id"]
    role_id = api_context["role_id"]

    response = client.patch(
        f"/api/v1/companies/{company_id}/roles/{role_id}",
        headers=api_context["headers"],
        json={"permission_codes": ["users.read"]},
    )

    assert response.status_code == 409, response.text
    assert "last active administrator" in response.json()["detail"]

    with SessionLocal() as db:
        remaining_codes = set(
            db.scalars(
                select(Permission.code)
                .join(
                    RolePermission,
                    RolePermission.permission_id == Permission.id,
                )
                .where(RolePermission.role_id == uuid.UUID(role_id))
            ).all()
        )

    assert {"users.manage", "roles.manage"} <= remaining_codes


def test_audit_history_is_company_scoped_filtered_and_paginated(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    actor_id = uuid.UUID(api_context["user_id"])
    now = datetime.now(timezone.utc)

    with SessionLocal() as db:
        db.add_all([
            AuditLog(
                actor_user_id=actor_id,
                company_id=company_id,
                action="employee.created",
                entity_type="employee",
                entity_id="EMP-AUDIT-001",
                details={"employee_number": "EMP-AUDIT-001"},
                ip_address="192.0.2.10",
                user_agent="Audit test client",
                created_at=now,
            ),
            AuditLog(
                actor_user_id=actor_id,
                company_id=company_id,
                action="employee.created",
                entity_type="employee",
                entity_id="EMP-AUDIT-002",
                details={"employee_number": "EMP-AUDIT-002"},
                created_at=now - timedelta(minutes=1),
            ),
            AuditLog(
                actor_user_id=actor_id,
                company_id=uuid.uuid4(),
                action="employee.created",
                entity_type="employee",
                entity_id="OTHER-COMPANY-001",
                details={"must_not_be_visible": True},
                created_at=now,
            ),
        ])
        db.commit()

    response = client.get(
        f"/api/v1/companies/{company_id}/audit-logs",
        headers=api_context["headers"],
        params={
            "action": "employee.created",
            "entity_type": "employee",
            "actor_user_id": str(actor_id),
            "limit": 1,
            "offset": 0,
        },
    )

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["total"] == 2
    assert payload["limit"] == 1
    assert payload["offset"] == 0
    assert len(payload["items"]) == 1
    assert payload["items"][0]["company_id"] == str(company_id)
    assert payload["items"][0]["entity_id"] == "EMP-AUDIT-001"
    assert payload["items"][0]["ip_address"] == "192.0.2.10"
    assert payload["items"][0]["user_agent"] == "Audit test client"

    unfiltered = client.get(
        f"/api/v1/companies/{company_id}/audit-logs",
        headers=api_context["headers"],
    )
    assert unfiltered.status_code == 200
    assert all(
        item["company_id"] == str(company_id)
        for item in unfiltered.json()["items"]
    )


def test_audit_history_requires_audit_read_permission(api_context):
    with SessionLocal() as db:
        permission_id = db.scalar(
            select(Permission.id).where(Permission.code == "audit.read")
        )
        db.execute(
            delete(RolePermission).where(
                RolePermission.role_id == uuid.UUID(api_context["role_id"]),
                RolePermission.permission_id == permission_id,
            )
        )
        db.commit()

    response = client.get(
        f"/api/v1/companies/{api_context['company']['id']}/audit-logs",
        headers=api_context["headers"],
    )

    assert response.status_code == 403


def test_audit_history_rejects_invalid_date_range(api_context):
    response = client.get(
        f"/api/v1/companies/{api_context['company']['id']}/audit-logs",
        headers=api_context["headers"],
        params={
            "start_at": "2026-11-25T12:00:00+11:00",
            "end_at": "2026-11-25T11:00:00+11:00",
        },
    )

    assert response.status_code == 422


def test_noop_role_update_does_not_create_audit_event(api_context):
    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    code = f"noop_test_{uuid.uuid4().hex[:8]}"

    created = client.post(
        f"/api/v1/companies/{company_id}/roles",
        headers=headers,
        json={
            "code": code,
            "name": "No-op Test Role",
            "description": "Unchanged description.",
            "permission_codes": ["employees.read"],
        },
    )
    assert created.status_code == 201, created.text
    role_id = created.json()["id"]

    try:
        updated = client.patch(
            f"/api/v1/companies/{company_id}/roles/{role_id}",
            headers=headers,
            json={
                "name": "No-op Test Role",
                "description": "Unchanged description.",
                "permission_codes": ["employees.read"],
            },
        )
        assert updated.status_code == 200, updated.text

        with SessionLocal() as db:
            events = db.scalars(
                select(AuditLog).where(
                    AuditLog.action == "role.updated",
                    AuditLog.entity_id == role_id,
                )
            ).all()
            assert events == []
    finally:
        with SessionLocal() as db:
            db.execute(
                delete(RolePermission).where(
                    RolePermission.role_id == uuid.UUID(role_id)
                )
            )
            db.execute(
                delete(Role).where(Role.id == uuid.UUID(role_id))
            )
            db.commit()


def test_audit_history_rejects_company_without_membership(api_context):
    other_company_id = uuid.uuid4()

    response = client.get(
        f"/api/v1/companies/{other_company_id}/audit-logs",
        headers=api_context["headers"],
    )

    assert response.status_code == 404


def test_audit_history_enforces_page_size_limit(api_context):
    response = client.get(
        f"/api/v1/companies/{api_context['company']['id']}/audit-logs",
        headers=api_context["headers"],
        params={"limit": 101},
    )

    assert response.status_code == 422


def _create_secondary_auditor(api_context):
    suffix = uuid.uuid4().hex[:12]
    company_id = uuid.UUID(api_context["company"]["id"])

    user = User(
        username=f"audit_test_{suffix}",
        email=f"audit_test_{suffix}@example.invalid",
        password_hash=hash_password("Test-Password-2026!"),
        is_active=True,
    )
    role = Role(
        company_id=company_id,
        code=f"audit_test_{suffix}",
        name="Temporary Audit Test Role",
        description="Temporary role for auditor safeguard tests.",
    )

    with SessionLocal() as db:
        permission = db.scalar(
            select(Permission).where(Permission.code == "audit.read")
        )
        assert permission is not None

        db.add(user)
        db.flush()

        membership = CompanyMembership(
            user_id=user.id,
            company_id=company_id,
            is_active=True,
        )
        db.add_all([membership, role])
        db.flush()

        db.add_all([
            RolePermission(
                role_id=role.id,
                permission_id=permission.id,
            ),
            MembershipRole(
                membership_id=membership.id,
                company_id=company_id,
                role_id=role.id,
                scope_type="company",
                is_active=True,
            ),
        ])
        db.commit()

        return {
            "membership_id": str(membership.id),
            "role_id": str(role.id),
        }


def _remove_audit_permission_from_fixture_role(api_context):
    role_id = uuid.UUID(api_context["role_id"])
    with SessionLocal() as db:
        codes = set(
            db.scalars(
                select(Permission.code)
                .join(
                    RolePermission,
                    RolePermission.permission_id == Permission.id,
                )
                .where(RolePermission.role_id == role_id)
            ).all()
        )

    assert "audit.read" in codes
    codes.remove("audit.read")

    response = client.patch(
        (
            f"/api/v1/companies/{api_context['company']['id']}"
            f"/roles/{api_context['role_id']}"
        ),
        headers=api_context["headers"],
        json={"permission_codes": sorted(codes)},
    )
    assert response.status_code == 200, response.text


def test_role_update_cannot_remove_last_company_audit_access(api_context):
    secondary = _create_secondary_auditor(api_context)
    _remove_audit_permission_from_fixture_role(api_context)

    response = client.patch(
        (
            f"/api/v1/companies/{api_context['company']['id']}"
            f"/roles/{secondary['role_id']}"
        ),
        headers=api_context["headers"],
        json={"permission_codes": []},
    )

    assert response.status_code == 409, response.text
    assert "last active auditor" in response.json()["detail"]

    with SessionLocal() as db:
        remaining = set(
            db.scalars(
                select(Permission.code)
                .join(
                    RolePermission,
                    RolePermission.permission_id == Permission.id,
                )
                .where(
                    RolePermission.role_id == uuid.UUID(secondary["role_id"])
                )
            ).all()
        )
    assert "audit.read" in remaining


def test_cannot_revoke_last_active_auditor_assignment(api_context):
    secondary = _create_secondary_auditor(api_context)
    _remove_audit_permission_from_fixture_role(api_context)

    with SessionLocal() as db:
        assignment = db.scalar(
            select(MembershipRole).where(
                MembershipRole.membership_id
                == uuid.UUID(secondary["membership_id"]),
                MembershipRole.role_id == uuid.UUID(secondary["role_id"]),
                MembershipRole.is_active.is_(True),
            )
        )
        assert assignment is not None
        assignment_id = str(assignment.id)

    response = client.patch(
        (
            f"/api/v1/companies/{api_context['company']['id']}/memberships/"
            f"{secondary['membership_id']}/roles/{assignment_id}"
        ),
        headers=api_context["headers"],
        json={"is_active": False},
    )

    assert response.status_code == 409, response.text
    assert "last active auditor assignment" in response.json()["detail"]

    with SessionLocal() as db:
        assignment = db.get(MembershipRole, uuid.UUID(assignment_id))
        assert assignment is not None
        assert assignment.is_active is True


def test_cannot_deactivate_last_active_auditor_membership(api_context):
    secondary = _create_secondary_auditor(api_context)
    _remove_audit_permission_from_fixture_role(api_context)

    response = client.patch(
        (
            f"/api/v1/companies/{api_context['company']['id']}/memberships/"
            f"{secondary['membership_id']}"
        ),
        headers=api_context["headers"],
        json={"is_active": False},
    )

    assert response.status_code == 409, response.text
    assert "last active auditor" in response.json()["detail"]

    with SessionLocal() as db:
        membership = db.get(
            CompanyMembership, uuid.UUID(secondary["membership_id"])
        )
        assert membership is not None
        assert membership.is_active is True


def test_concurrent_auditor_revocations_cannot_remove_last_auditor(api_context):
    first = _create_secondary_auditor(api_context)
    second = _create_secondary_auditor(api_context)

    # Leave exactly two active company-level auditors.
    _remove_audit_permission_from_fixture_role(api_context)

    assignment_ids = []
    with SessionLocal() as db:
        for auditor in (first, second):
            assignment = db.scalar(
                select(MembershipRole).where(
                    MembershipRole.membership_id
                    == uuid.UUID(auditor["membership_id"]),
                    MembershipRole.role_id == uuid.UUID(auditor["role_id"]),
                    MembershipRole.is_active.is_(True),
                )
            )
            assert assignment is not None
            assignment_ids.append(str(assignment.id))

    barrier = Barrier(2)

    def revoke(assignment):
        concurrent_client = TestClient(app)
        barrier.wait(timeout=10)
        return concurrent_client.patch(
            (
                f"/api/v1/companies/{api_context['company']['id']}"
                f"/memberships/{assignment['membership_id']}"
                f"/roles/{next_id[assignment['membership_id']]}"
            ),
            headers=api_context["headers"],
            json={"is_active": False},
        )

    next_id = {
        first["membership_id"]: assignment_ids[0],
        second["membership_id"]: assignment_ids[1],
    }

    with ThreadPoolExecutor(max_workers=2) as executor:
        responses = list(executor.map(revoke, (first, second)))

    assert sorted(response.status_code for response in responses) == [200, 409]

    with SessionLocal() as db:
        remaining = db.scalars(
            select(MembershipRole.is_active).where(
                MembershipRole.id.in_(
                    [uuid.UUID(value) for value in assignment_ids]
                )
            )
        ).all()

    assert sum(remaining) == 1


@pytest.fixture
def assignment_records(api_context):
    """Create employee and company registers for assignment API tests."""
    suffix = uuid.uuid4().hex[:10].upper()
    company_id = uuid.UUID(api_context["company"]["id"])

    with SessionLocal() as db:
        site = Site(
            company_id=company_id,
            code=f"S-{suffix}",
            name="Assignment Test Site",
        )
        inactive_site = Site(
            company_id=company_id,
            code=f"SI-{suffix}",
            name="Inactive Test Site",
            is_active=False,
        )
        department = Department(
            company_id=company_id,
            code=f"D-{suffix}",
            name="Assignment Test Department",
        )
        project = Project(
            company_id=company_id,
            code=f"P-{suffix}",
            name="Assignment Test Project",
        )
        position = Position(
            company_id=company_id,
            code=f"POS-{suffix}",
            name="Assignment Test Position",
        )
        employee = Employee(
            company_id=company_id,
            employee_number=f"E-{suffix}",
            first_name="Test",
            last_name="Employee",
        )
        db.add_all([
            site, inactive_site, department, project, position, employee
        ])
        db.commit()

        return {
            "employee_id": str(employee.id),
            "site_id": str(site.id),
            "inactive_site_id": str(inactive_site.id),
            "department_id": str(department.id),
            "project_id": str(project.id),
            "position_id": str(position.id),
        }


def test_employment_assignment_lifecycle_and_audit(
    api_context, assignment_records
):
    headers = api_context["headers"]
    records = assignment_records
    base = f"/api/v1/employees/{records['employee_id']}/assignments"

    created = client.post(
        base,
        headers=headers,
        json={
            "site_id": records["site_id"],
            "department_id": records["department_id"],
            "project_id": records["project_id"],
            "position_id": records["position_id"],
            "start_date": "2026-01-01",
            "notes": "  Initial assignment  ",
        },
    )
    assert created.status_code == 201, created.text
    assignment = created.json()
    assignment_id = assignment["id"]

    assert assignment["notes"] == "Initial assignment"
    assert assignment["employee_id"] == records["employee_id"]
    assert assignment["end_date"] is None

    listed = client.get(base, headers=headers)
    assert listed.status_code == 200
    assert any(row["id"] == assignment_id for row in listed.json())

    detail = client.get(
        f"{base}/{assignment_id}", headers=headers
    )
    assert detail.status_code == 200
    assert detail.json()["id"] == assignment_id

    updated = client.patch(
        f"{base}/{assignment_id}",
        headers=headers,
        json={"notes": "Updated assignment notes", "project_id": None},
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["notes"] == "Updated assignment notes"
    assert updated.json()["project_id"] is None

    # Existing assignment history remains editable even if its site
    # is subsequently deactivated.
    with SessionLocal() as db:
        site = db.get(Site, uuid.UUID(records["site_id"]))
        site.is_active = False
        db.commit()

    notes_update = client.patch(
        f"{base}/{assignment_id}",
        headers=headers,
        json={"notes": "Updated after site deactivation"},
    )
    assert notes_update.status_code == 200, notes_update.text

    ended = client.post(
        f"{base}/{assignment_id}/end",
        headers=headers,
        json={"end_date": "2026-01-10"},
    )
    assert ended.status_code == 200, ended.text
    assert ended.json()["end_date"] == "2026-01-10"

    repeated_end = client.post(
        f"{base}/{assignment_id}/end",
        headers=headers,
        json={"end_date": "2026-01-11"},
    )
    assert repeated_end.status_code == 409

    edit_ended = client.patch(
        f"{base}/{assignment_id}",
        headers=headers,
        json={"notes": "Must not change"},
    )
    assert edit_ended.status_code == 409

    with SessionLocal() as db:
        saved = db.get(
            EmploymentAssignment, uuid.UUID(assignment_id)
        )
        assert saved is not None
        assert saved.end_date.isoformat() == "2026-01-10"

        actions = set(
            db.scalars(
                select(AuditLog.action).where(
                    AuditLog.company_id == uuid.UUID(
                        api_context["company"]["id"]
                    ),
                    AuditLog.entity_id == assignment_id,
                )
            ).all()
        )
        assignment_events = db.scalars(
            select(SyncOutboxEvent)
            .where(
                SyncOutboxEvent.company_id == uuid.UUID(
                    api_context["company"]["id"]
                ),
                SyncOutboxEvent.entity_type == "employment_assignment",
                SyncOutboxEvent.entity_id == uuid.UUID(assignment_id),
            )
            .order_by(SyncOutboxEvent.company_revision)
        ).all()
        employee_events = db.scalars(
            select(SyncOutboxEvent).where(
                SyncOutboxEvent.company_id == uuid.UUID(
                    api_context["company"]["id"]
                ),
                SyncOutboxEvent.entity_type == "employee",
                SyncOutboxEvent.entity_id == uuid.UUID(records["employee_id"]),
            )
        ).all()

    assert len(assignment_events) == 3
    assert [event.operation_type for event in assignment_events] == [
        "create", "update", "update"
    ]
    assert [event.entity_revision for event in assignment_events] == [1, 2, 3]
    assert assignment_events[0].payload == {
        "id": assignment_id,
        "company_id": api_context["company"]["id"],
        "employee_id": records["employee_id"],
        "site_id": records["site_id"],
        "department_id": records["department_id"],
        "project_id": records["project_id"],
        "position_id": records["position_id"],
        "start_date": "2026-01-01",
        "end_date": None,
    }
    assert assignment_events[1].payload == {"project_id": None}
    assert assignment_events[2].payload == {"end_date": "2026-01-10"}
    assert all("notes" not in event.payload for event in assignment_events)
    assert len(employee_events) == 3
    assert all(event.payload == {"is_active": True} for event in employee_events)

    assert "assignment.created" in actions
    assert "assignment.updated" in actions
    assert "assignment.ended" in actions


def test_assignment_rejects_inactive_new_references(
    api_context, assignment_records
):
    records = assignment_records
    base = f"/api/v1/employees/{records['employee_id']}/assignments"

    response = client.post(
        base,
        headers=api_context["headers"],
        json={
            "site_id": records["inactive_site_id"],
            "position_id": records["position_id"],
            "start_date": "2026-01-01",
        },
    )
    assert response.status_code == 409


def test_assignment_rejects_invalid_date_range(
    api_context, assignment_records
):
    records = assignment_records
    base = f"/api/v1/employees/{records['employee_id']}/assignments"

    response = client.post(
        base,
        headers=api_context["headers"],
        json={
            "site_id": records["site_id"],
            "position_id": records["position_id"],
            "start_date": "2026-02-01",
            "end_date": "2026-01-31",
        },
    )
    assert response.status_code == 422


def test_assignment_read_permission_is_required(
    api_context, assignment_records
):
    with SessionLocal() as db:
        permission_id = db.scalar(
            select(Permission.id).where(
                Permission.code == "assignments.read"
            )
        )
        db.execute(
            delete(RolePermission).where(
                RolePermission.role_id == uuid.UUID(
                    api_context["role_id"]
                ),
                RolePermission.permission_id == permission_id,
            )
        )
        db.commit()

    response = client.get(
        f"/api/v1/employees/{assignment_records['employee_id']}/assignments",
        headers=api_context["headers"],
    )
    assert response.status_code == 403


def test_assignment_manage_permission_is_required(
    api_context, assignment_records
):
    with SessionLocal() as db:
        permission_id = db.scalar(
            select(Permission.id).where(
                Permission.code == "assignments.manage"
            )
        )
        db.execute(
            delete(RolePermission).where(
                RolePermission.role_id == uuid.UUID(
                    api_context["role_id"]
                ),
                RolePermission.permission_id == permission_id,
            )
        )
        db.commit()

    records = assignment_records
    response = client.post(
        f"/api/v1/employees/{records['employee_id']}/assignments",
        headers=api_context["headers"],
        json={
            "site_id": records["site_id"],
            "position_id": records["position_id"],
            "start_date": "2026-01-01",
        },
    )
    assert response.status_code == 403


def test_employee_profile_update_and_audit(api_context):
    company_id = api_context["company"]["id"]
    headers = api_context["headers"]

    created = client.post(
        "/api/v1/employees",
        headers=headers,
        json={
            "company_id": company_id,
            "employee_number": "EDIT-001",
            "first_name": "Original",
            "middle_name": "Middle",
            "last_name": "Employee",
            "preferred_name": "Old",
        },
    )
    assert created.status_code == 201, created.text
    employee_id = created.json()["id"]

    updated = client.patch(
        f"/api/v1/employees/{employee_id}",
        headers=headers,
        json={
            "employee_number": " edit-001 ",
            "first_name": "  Updated  ",
            "middle_name": None,
            "preferred_name": "  New  ",
        },
    )
    assert updated.status_code == 200, updated.text
    payload = updated.json()
    assert payload["employee_number"] == "EDIT-001"
    assert payload["first_name"] == "Updated"
    assert payload["middle_name"] is None
    assert payload["preferred_name"] == "New"
    assert payload["last_name"] == "Employee"

    with SessionLocal() as db:
        events = db.scalars(
            select(AuditLog).where(
                AuditLog.entity_type == "employee",
                AuditLog.entity_id == employee_id,
                AuditLog.action == "employee.updated",
            )
        ).all()
        assert len(events) == 1
        assert set(events[0].details["changed_fields"]) == {
            "first_name", "middle_name", "preferred_name"
        }


def test_employee_update_rejects_duplicate_number(api_context):
    company_id = api_context["company"]["id"]
    headers = api_context["headers"]

    first = client.post(
        "/api/v1/employees",
        headers=headers,
        json={
            "company_id": company_id,
            "employee_number": "UPDATE-DUP-001",
            "first_name": "First",
            "last_name": "Employee",
        },
    )
    second = client.post(
        "/api/v1/employees",
        headers=headers,
        json={
            "company_id": company_id,
            "employee_number": "UPDATE-DUP-002",
            "first_name": "Second",
            "last_name": "Employee",
        },
    )
    assert first.status_code == 201, first.text
    assert second.status_code == 201, second.text

    response = client.patch(
        f"/api/v1/employees/{second.json()['id']}",
        headers=headers,
        json={"employee_number": "UPDATE-DUP-001"},
    )
    assert response.status_code == 409


def test_employee_deactivation_reactivation_and_status_filter(api_context):
    company_id = api_context["company"]["id"]
    headers = api_context["headers"]

    created = client.post(
        "/api/v1/employees",
        headers=headers,
        json={
            "company_id": company_id,
            "employee_number": "LIFECYCLE-001",
            "first_name": "Lifecycle",
            "last_name": "Employee",
        },
    )
    assert created.status_code == 201, created.text
    employee_id = created.json()["id"]

    deactivated = client.post(
        f"/api/v1/employees/{employee_id}/deactivate",
        headers=headers,
    )
    assert deactivated.status_code == 200, deactivated.text
    assert deactivated.json()["is_active"] is False

    inactive = client.get(
        "/api/v1/employees",
        headers=headers,
        params={"company_id": company_id, "is_active": False},
    )
    assert inactive.status_code == 200
    assert any(item["id"] == employee_id for item in inactive.json())

    active = client.get(
        "/api/v1/employees",
        headers=headers,
        params={"company_id": company_id, "is_active": True},
    )
    assert active.status_code == 200
    assert all(item["id"] != employee_id for item in active.json())

    reactivated = client.post(
        f"/api/v1/employees/{employee_id}/reactivate",
        headers=headers,
    )
    assert reactivated.status_code == 200, reactivated.text
    assert reactivated.json()["is_active"] is True

    with SessionLocal() as db:
        actions = set(db.scalars(
            select(AuditLog.action).where(
                AuditLog.entity_type == "employee",
                AuditLog.entity_id == employee_id,
            )
        ).all())
        assert {"employee.deactivated", "employee.reactivated"} <= actions


def test_employee_management_requires_company_permissions(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    headers = api_context["headers"]

    created = client.post(
        "/api/v1/employees",
        headers=headers,
        json={
            "company_id": str(company_id),
            "employee_number": "NO-MANAGE-001",
            "first_name": "Permission",
            "last_name": "Test",
        },
    )
    assert created.status_code == 201, created.text
    employee_id = created.json()["id"]

    with SessionLocal() as db:
        role = db.scalar(
            select(Role).where(Role.company_id == company_id)
        )
        assert role is not None
        denied_permissions = db.scalars(
            select(Permission.id).where(
                Permission.code.in_([
                    "employees.update",
                    "employees.deactivate",
                    "employees.activate",
                ])
            )
        ).all()
        db.execute(
            delete(RolePermission).where(
                RolePermission.role_id == role.id,
                RolePermission.permission_id.in_(denied_permissions),
            )
        )
        db.commit()

    update = client.patch(
        f"/api/v1/employees/{employee_id}",
        headers=headers,
        json={"first_name": "Blocked"},
    )
    assert update.status_code == 403

    deactivate = client.post(
        f"/api/v1/employees/{employee_id}/deactivate",
        headers=headers,
    )
    assert deactivate.status_code == 403

    reactivate = client.post(
        f"/api/v1/employees/{employee_id}/reactivate",
        headers=headers,
    )
    assert reactivate.status_code == 403


def test_employee_onboarding_creates_employee_assignment_and_audit(
    api_context, assignment_records
):
    company_id = api_context["company"]["id"]
    records = assignment_records
    employee_number = f"ONB-{uuid.uuid4().hex[:10].upper()}"

    response = client.post(
        "/api/v1/employees/onboard",
        headers=api_context["headers"],
        json={
            "company_id": company_id,
            "employee_number": employee_number.lower(),
            "first_name": "  Alex  ",
            "last_name": "  Worker  ",
            "site_id": records["site_id"],
            "department_id": records["department_id"],
            "project_id": records["project_id"],
            "position_id": records["position_id"],
            "start_date": "2026-11-26",
            "notes": "  Initial placement  ",
        },
    )

    assert response.status_code == 201, response.text
    result = response.json()
    employee = result["employee"]
    assignment = result["assignment"]

    assert employee["employee_number"] == employee_number
    assert employee["first_name"] == "Alex"
    assert employee["last_name"] == "Worker"
    assert assignment["employee_id"] == employee["id"]
    assert assignment["company_id"] == company_id
    assert assignment["site_id"] == records["site_id"]
    assert assignment["department_id"] == records["department_id"]
    assert assignment["project_id"] == records["project_id"]
    assert assignment["position_id"] == records["position_id"]
    assert assignment["notes"] == "Initial placement"

    with SessionLocal() as db:
        actions = set(
            db.scalars(
                select(AuditLog.action).where(
                    AuditLog.entity_id.in_([
                        employee["id"], assignment["id"]
                    ])
                )
            ).all()
        )
        saved_employee = db.get(Employee, uuid.UUID(employee["id"]))
        saved_assignment = db.get(
            EmploymentAssignment, uuid.UUID(assignment["id"])
        )

    assert saved_employee is not None
    assert saved_assignment is not None
    assert {"employee.created", "assignment.created"} <= actions


def test_employee_onboarding_invalid_reference_rolls_back_employee(
    api_context, assignment_records
):
    company_id = api_context["company"]["id"]
    employee_number = f"ROLL-{uuid.uuid4().hex[:10].upper()}"

    response = client.post(
        "/api/v1/employees/onboard",
        headers=api_context["headers"],
        json={
            "company_id": company_id,
            "employee_number": employee_number,
            "first_name": "Rollback",
            "last_name": "Test",
            "site_id": str(uuid.uuid4()),
            "position_id": assignment_records["position_id"],
            "start_date": "2026-11-26",
        },
    )

    assert response.status_code == 404, response.text
    with SessionLocal() as db:
        saved = db.scalar(
            select(Employee).where(
                Employee.company_id == uuid.UUID(company_id),
                Employee.employee_number == employee_number,
            )
        )
    assert saved is None


def test_employee_onboarding_duplicate_number_returns_conflict(
    api_context, assignment_records
):
    company_id = api_context["company"]["id"]
    employee_number = f"DUP-{uuid.uuid4().hex[:10].upper()}"
    payload = {
        "company_id": company_id,
        "employee_number": employee_number,
        "first_name": "Duplicate",
        "last_name": "Test",
        "site_id": assignment_records["site_id"],
        "position_id": assignment_records["position_id"],
        "start_date": "2026-11-26",
    }

    first = client.post(
        "/api/v1/employees/onboard",
        headers=api_context["headers"],
        json=payload,
    )
    assert first.status_code == 201, first.text

    second = client.post(
        "/api/v1/employees/onboard",
        headers=api_context["headers"],
        json=payload,
    )
    assert second.status_code == 409, second.text

    with SessionLocal() as db:
        count = len(db.scalars(
            select(Employee).where(
                Employee.company_id == uuid.UUID(company_id),
                Employee.employee_number == employee_number,
            )
        ).all())
    assert count == 1


@pytest.mark.parametrize("permission_code", [
    "employees.create",
    "assignments.manage",
])
def test_employee_onboarding_requires_both_permissions(
    api_context, assignment_records, permission_code
):
    company_id = uuid.UUID(api_context["company"]["id"])
    employee_number = f"NOPERM-{uuid.uuid4().hex[:10].upper()}"

    with SessionLocal() as db:
        permission_id = db.scalar(
            select(Permission.id).where(Permission.code == permission_code)
        )
        db.execute(
            delete(RolePermission).where(
                RolePermission.role_id == uuid.UUID(api_context["role_id"]),
                RolePermission.permission_id == permission_id,
            )
        )
        db.commit()

    response = client.post(
        "/api/v1/employees/onboard",
        headers=api_context["headers"],
        json={
            "company_id": str(company_id),
            "employee_number": employee_number,
            "first_name": "Permission",
            "last_name": "Test",
            "site_id": assignment_records["site_id"],
            "position_id": assignment_records["position_id"],
            "start_date": "2026-11-26",
        },
    )
    assert response.status_code == 403, response.text

    with SessionLocal() as db:
        saved = db.scalar(
            select(Employee).where(
                Employee.company_id == company_id,
                Employee.employee_number == employee_number,
            )
        )
    assert saved is None


@pytest.fixture
def payroll_api_context(api_context):
    role_id = uuid.UUID(api_context["role_id"])
    with SessionLocal() as db:
        permissions = db.scalars(
            select(Permission).where(
                Permission.code.in_(["payroll.read", "payroll.manage"])
            )
        ).all()
        for permission in permissions:
            db.add(RolePermission(role_id=role_id, permission_id=permission.id))
        db.add(CompanyPayrollSettings(
            company_id=uuid.UUID(api_context["company"]["id"]),
            currency_code="SBD",
            rain_day_hourly_rate=Decimal("7.50"),
        ))
        db.commit()
    return api_context


def test_payroll_settings_require_explicit_configuration_update_and_audit(payroll_api_context):
    company_id = payroll_api_context["company"]["id"]
    headers = payroll_api_context["headers"]
    base = f"/api/v1/companies/{company_id}/payroll-settings"

    with SessionLocal() as db:
        db.execute(
            delete(CompanyPayrollSettings).where(
                CompanyPayrollSettings.company_id == uuid.UUID(company_id)
            )
        )
        db.commit()

    unconfigured = client.get(base, headers=headers)
    assert unconfigured.status_code == 409, unconfigured.text

    updated = client.put(
        base,
        headers=headers,
        json={
            "currency_code": "sbd",
            "rain_day_hourly_rate": "8.25",
        },
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["currency_code"] == "SBD"
    assert updated.json()["rain_day_hourly_rate"] == "8.25"

    configured = client.get(base, headers=headers)
    assert configured.status_code == 200, configured.text
    assert configured.json()["currency_code"] == "SBD"
    assert configured.json()["rain_day_hourly_rate"] == "8.25"

    with SessionLocal() as db:
        events = db.scalars(
            select(AuditLog.action).where(
                AuditLog.company_id == uuid.UUID(company_id),
                AuditLog.entity_type == "company_payroll_settings",
            )
        ).all()

    assert "payroll_settings.created" in events


def test_pay_rate_operations_require_explicit_company_currency(
    payroll_api_context, assignment_records
):
    company_id = uuid.UUID(payroll_api_context["company"]["id"])
    employee_id = assignment_records["employee_id"]
    position_id = assignment_records["position_id"]
    headers = payroll_api_context["headers"]
    with SessionLocal() as db:
        db.execute(
            delete(CompanyPayrollSettings).where(
                CompanyPayrollSettings.company_id == company_id
            )
        )
        db.commit()

    position_rates = (
        f"/api/v1/companies/{company_id}/pay-rates/positions/{position_id}"
    )
    employee_rates = f"/api/v1/employees/{employee_id}/pay-rates"
    payload = {
        "pay_type": "hourly",
        "amount": "10.00",
        "effective_from": "2026-01-01",
    }

    assert client.get(position_rates, headers=headers).status_code == 409
    assert client.post(position_rates, headers=headers, json=payload).status_code == 409
    assert client.get(employee_rates, headers=headers).status_code == 409
    assert client.post(
        f"{employee_rates}/{position_id}", headers=headers, json=payload
    ).status_code == 409


def test_company_currency_cannot_change_after_payroll_history_exists(
    payroll_api_context, assignment_records
):
    company_id = payroll_api_context["company"]["id"]
    position_id = assignment_records["position_id"]
    headers = payroll_api_context["headers"]
    rate_url = (
        f"/api/v1/companies/{company_id}/pay-rates/positions/{position_id}"
    )
    created = client.post(
        rate_url,
        headers=headers,
        json={
            "pay_type": "hourly",
            "amount": "10.00",
            "effective_from": "2026-01-01",
        },
    )
    assert created.status_code == 201, created.text

    settings_url = f"/api/v1/companies/{company_id}/payroll-settings"
    changed = client.put(
        settings_url,
        headers=headers,
        json={
            "currency_code": "USD",
            "rain_day_hourly_rate": "7.50",
        },
    )
    assert changed.status_code == 409, changed.text

    current = client.get(settings_url, headers=headers)
    assert current.status_code == 200, current.text
    assert current.json()["currency_code"] == "SBD"


def test_payroll_settings_reject_invalid_currency_and_rain_rate(payroll_api_context):
    base = (
        f"/api/v1/companies/{payroll_api_context['company']['id']}"
        "/payroll-settings"
    )
    headers = payroll_api_context["headers"]

    invalid_currency = client.put(
        base,
        headers=headers,
        json={"currency_code": "US dollars", "rain_day_hourly_rate": "7.50"},
    )
    assert invalid_currency.status_code == 422

    invalid_rate = client.put(
        base,
        headers=headers,
        json={"currency_code": "SBD", "rain_day_hourly_rate": "-1"},
    )
    assert invalid_rate.status_code == 422


def test_position_rain_day_eligibility_is_configurable(payroll_api_context):
    company_id = payroll_api_context["company"]["id"]
    headers = payroll_api_context["headers"]
    base = f"/api/v1/companies/{company_id}/positions"

    default = client.post(
        base,
        headers=headers,
        json={"code": "RAIN-DEFAULT", "name": "General Labour"},
    )
    assert default.status_code == 201, default.text
    assert default.json()["rain_day_eligible"] is True

    security = client.post(
        base,
        headers=headers,
        json={
            "code": "RAIN-SECURITY",
            "name": "Security",
            "rain_day_eligible": False,
        },
    )
    assert security.status_code == 201, security.text
    assert security.json()["rain_day_eligible"] is False

    position_id = security.json()["id"]
    changed = client.patch(
        f"{base}/{position_id}",
        headers=headers,
        json={"rain_day_eligible": True},
    )
    assert changed.status_code == 200, changed.text
    assert changed.json()["rain_day_eligible"] is True

    with SessionLocal() as db:
        details = db.scalars(
            select(AuditLog.details).where(
                AuditLog.company_id == uuid.UUID(company_id),
                AuditLog.entity_id == position_id,
                AuditLog.action == "positions.updated",
            )
        ).all()

    assert any(
        "rain_day_eligible" in item.get("changed_fields", [])
        for item in details
    )


def test_position_pay_rate_lifecycle_overlap_and_audit(
    payroll_api_context, assignment_records
):
    company_id = payroll_api_context["company"]["id"]
    position_id = assignment_records["position_id"]
    headers = payroll_api_context["headers"]
    base = (
        f"/api/v1/companies/{company_id}/pay-rates/positions/{position_id}"
    )

    created = client.post(
        base,
        headers=headers,
        json={
            "pay_type": "hourly",
            "amount": "10.00",
            "effective_from": "2026-01-01",
        },
    )
    assert created.status_code == 201, created.text
    rate = created.json()
    assert rate["amount"] == "10.00"
    assert rate["pay_period"] is None

    listed = client.get(base, headers=headers)
    assert listed.status_code == 200
    assert len(listed.json()) == 1

    overlap = client.post(
        base,
        headers=headers,
        json={
            "pay_type": "hourly",
            "amount": "11.00",
            "effective_from": "2026-06-01",
        },
    )
    assert overlap.status_code == 409

    ended = client.post(
        f"{base}/{rate['id']}/end",
        headers=headers,
        json={"effective_to": "2026-06-30"},
    )
    assert ended.status_code == 200, ended.text
    assert ended.json()["effective_to"] == "2026-06-30"

    replacement = client.post(
        base,
        headers=headers,
        json={
            "pay_type": "hourly",
            "amount": "11.00",
            "effective_from": "2026-07-01",
        },
    )
    assert replacement.status_code == 201, replacement.text

    with SessionLocal() as db:
        actions = db.scalars(
            select(AuditLog.action).where(
                AuditLog.company_id == uuid.UUID(company_id),
                AuditLog.entity_type == "position_pay_rate",
            )
        ).all()

    assert "position_pay_rate.created" in actions
    assert "position_pay_rate.ended" in actions


def test_employee_pay_rate_is_specific_to_employee_and_position(
    payroll_api_context, assignment_records
):
    employee_id = assignment_records["employee_id"]
    position_id = assignment_records["position_id"]
    headers = payroll_api_context["headers"]
    base = f"/api/v1/employees/{employee_id}/pay-rates"

    created = client.post(
        f"{base}/{position_id}",
        headers=headers,
        json={
            "pay_type": "hourly",
            "amount": "11.00",
            "effective_from": "2026-01-01",
        },
    )
    assert created.status_code == 201, created.text
    assert created.json()["employee_id"] == employee_id
    assert created.json()["position_id"] == position_id

    listed = client.get(base, headers=headers)
    assert listed.status_code == 200
    assert len(listed.json()) == 1
    assert listed.json()[0]["amount"] == "11.00"

    overlap = client.post(
        f"{base}/{position_id}",
        headers=headers,
        json={
            "pay_type": "hourly",
            "amount": "12.00",
            "effective_from": "2026-02-01",
        },
    )
    assert overlap.status_code == 409


def test_position_pay_rate_can_end_after_position_deactivation(
    payroll_api_context, assignment_records
):
    company_id = payroll_api_context["company"]["id"]
    position_id = uuid.UUID(assignment_records["position_id"])
    headers = payroll_api_context["headers"]
    base = f"/api/v1/companies/{company_id}/pay-rates/positions/{position_id}"

    created = client.post(
        base,
        headers=headers,
        json={
            "pay_type": "hourly",
            "amount": "10.00",
            "effective_from": "2026-01-01",
        },
    )
    assert created.status_code == 201, created.text

    with SessionLocal() as db:
        position = db.get(Position, position_id)
        position.is_active = False
        db.commit()

    ended = client.post(
        f"{base}/{created.json()['id']}/end",
        headers=headers,
        json={"effective_to": "2026-06-30"},
    )
    assert ended.status_code == 200, ended.text
    assert ended.json()["effective_to"] == "2026-06-30"


def test_inactive_employee_cannot_receive_new_pay_rate(
    payroll_api_context, assignment_records
):
    employee_id = uuid.UUID(assignment_records["employee_id"])
    position_id = assignment_records["position_id"]
    headers = payroll_api_context["headers"]

    with SessionLocal() as db:
        employee = db.get(Employee, employee_id)
        employee.is_active = False
        db.commit()

    response = client.post(
        f"/api/v1/employees/{employee_id}/pay-rates/{position_id}",
        headers=headers,
        json={
            "pay_type": "hourly",
            "amount": "11.00",
            "effective_from": "2026-01-01",
        },
    )

    assert response.status_code == 409, response.text


def test_employee_pay_rate_can_end_after_employee_deactivation(
    payroll_api_context, assignment_records
):
    employee_id = uuid.UUID(assignment_records["employee_id"])
    position_id = assignment_records["position_id"]
    headers = payroll_api_context["headers"]
    base = f"/api/v1/employees/{employee_id}/pay-rates"

    created = client.post(
        f"{base}/{position_id}",
        headers=headers,
        json={
            "pay_type": "hourly",
            "amount": "11.00",
            "effective_from": "2026-01-01",
        },
    )
    assert created.status_code == 201, created.text

    with SessionLocal() as db:
        employee = db.get(Employee, employee_id)
        employee.is_active = False
        db.commit()

    ended = client.post(
        f"{base}/{position_id}/{created.json()['id']}/end",
        headers=headers,
        json={"effective_to": "2026-06-30"},
    )
    assert ended.status_code == 200, ended.text
    assert ended.json()["effective_to"] == "2026-06-30"




def test_pay_rate_resolver_prefers_employee_override_and_respects_dates(
    payroll_api_context, assignment_records
):
    company_id = uuid.UUID(payroll_api_context["company"]["id"])
    employee_id = uuid.UUID(assignment_records["employee_id"])
    position_id = uuid.UUID(assignment_records["position_id"])

    default_rate = PositionPayRate(
        company_id=company_id,
        position_id=position_id,
        pay_type="hourly",
        pay_period=None,
        amount="10.00",
        effective_from=date(2026, 1, 1),
    )
    override = EmployeePayRate(
        company_id=company_id,
        employee_id=employee_id,
        position_id=position_id,
        pay_type="hourly",
        pay_period=None,
        amount="11.00",
        effective_from=date(2026, 3, 1),
        effective_to=date(2026, 6, 30),
    )

    with SessionLocal() as db:
        db.add_all([default_rate, override])
        db.commit()

        before_override = resolve_pay_rate(
            db,
            company_id=company_id,
            employee_id=employee_id,
            position_id=position_id,
            work_date=date(2026, 2, 15),
        )
        during_override = resolve_pay_rate(
            db,
            company_id=company_id,
            employee_id=employee_id,
            position_id=position_id,
            work_date=date(2026, 4, 15),
        )
        after_override = resolve_pay_rate(
            db,
            company_id=company_id,
            employee_id=employee_id,
            position_id=position_id,
            work_date=date(2026, 7, 1),
        )

    assert before_override.source == "position_default"
    assert before_override.amount == Decimal("10.00")
    assert during_override.source == "employee_override"
    assert during_override.amount == Decimal("11.00")
    assert after_override.source == "position_default"
    assert after_override.amount == Decimal("10.00")


def test_pay_rate_resolver_does_not_carry_override_to_another_position(
    payroll_api_context, assignment_records
):
    company_id = uuid.UUID(payroll_api_context["company"]["id"])
    employee_id = uuid.UUID(assignment_records["employee_id"])
    original_position_id = uuid.UUID(assignment_records["position_id"])

    other_position = Position(
        company_id=company_id,
        code=f"ALT-{uuid.uuid4().hex[:10].upper()}",
        name="Temporary Alternate Position",
    )

    with SessionLocal() as db:
        db.add(other_position)
        db.flush()

        db.add_all([
            PositionPayRate(
                company_id=company_id,
                position_id=original_position_id,
                pay_type="hourly",
                amount="10.00",
                effective_from=date(2026, 1, 1),
            ),
            PositionPayRate(
                company_id=company_id,
                position_id=other_position.id,
                pay_type="hourly",
                amount="17.00",
                effective_from=date(2026, 1, 1),
            ),
            EmployeePayRate(
                company_id=company_id,
                employee_id=employee_id,
                position_id=original_position_id,
                pay_type="hourly",
                amount="11.00",
                effective_from=date(2026, 1, 1),
            ),
        ])
        db.commit()

        result = resolve_pay_rate(
            db,
            company_id=company_id,
            employee_id=employee_id,
            position_id=other_position.id,
            work_date=date(2026, 4, 1),
        )

    assert result.source == "position_default"
    assert result.amount == Decimal("17.00")


def test_pay_rate_resolver_rejects_missing_rate(
    payroll_api_context, assignment_records
):
    with SessionLocal() as db:
        with pytest.raises(PayRateNotFoundError):
            resolve_pay_rate(
                db,
                company_id=uuid.UUID(payroll_api_context["company"]["id"]),
                employee_id=uuid.UUID(assignment_records["employee_id"]),
                position_id=uuid.UUID(assignment_records["position_id"]),
                work_date=date(2026, 4, 1),
            )

def test_pay_rate_validation_rejects_invalid_fixed_period_and_dates(
    payroll_api_context, assignment_records
):
    company_id = payroll_api_context["company"]["id"]
    position_id = assignment_records["position_id"]
    base = (
        f"/api/v1/companies/{company_id}/pay-rates/positions/{position_id}"
    )
    headers = payroll_api_context["headers"]

    missing_period = client.post(
        base,
        headers=headers,
        json={
            "pay_type": "fixed",
            "amount": "1000",
            "effective_from": "2026-01-01",
        },
    )
    assert missing_period.status_code == 422

    invalid_dates = client.post(
        base,
        headers=headers,
        json={
            "pay_type": "hourly",
            "amount": "10",
            "effective_from": "2026-03-01",
            "effective_to": "2026-02-28",
        },
    )
    assert invalid_dates.status_code == 422


def test_payroll_permissions_are_required_and_separate(payroll_api_context):
    company_id = payroll_api_context["company"]["id"]
    headers = payroll_api_context["headers"]
    role_id = uuid.UUID(payroll_api_context["role_id"])

    with SessionLocal() as db:
        manage_id = db.scalar(
            select(Permission.id).where(Permission.code == "payroll.manage")
        )
        db.execute(
            delete(RolePermission).where(
                RolePermission.role_id == role_id,
                RolePermission.permission_id == manage_id,
            )
        )
        db.commit()

    settings_url = f"/api/v1/companies/{company_id}/payroll-settings"
    assert client.get(settings_url, headers=headers).status_code == 200

    denied = client.put(
        settings_url,
        headers=headers,
        json={"currency_code": "SBD", "rain_day_hourly_rate": "7.50"},
    )
    assert denied.status_code == 403

    with SessionLocal() as db:
        read_id = db.scalar(
            select(Permission.id).where(Permission.code == "payroll.read")
        )
        db.execute(
            delete(RolePermission).where(
                RolePermission.role_id == role_id,
                RolePermission.permission_id == read_id,
            )
        )
        db.commit()

    denied_read = client.get(settings_url, headers=headers)
    assert denied_read.status_code == 403


@pytest.fixture
def attendance_records(api_context, assignment_records):
    records = dict(assignment_records)
    response = client.post(
        f"/api/v1/employees/{records['employee_id']}/assignments",
        headers=api_context["headers"],
        json={
            "site_id": records["site_id"],
            "position_id": records["position_id"],
            "project_id": records["project_id"],
            "start_date": "2026-01-01",
        },
    )
    assert response.status_code == 201, response.text
    records["assignment_id"] = response.json()["id"]
    return records


def _attendance_payload(records, work_date="2026-11-26"):
    return {
        "work_date": work_date,
        "shift_type": "standard",
        "status": "present",
        "notes": "Daily attendance",
        "work_entries": [
            {
                "assignment_id": records["assignment_id"],
                "site_id": records["site_id"],
                "position_id": records["position_id"],
                "project_id": records["project_id"],
                "ordinary_hours": "4.00",
                "notes": "Morning",
            },
            {
                "assignment_id": records["assignment_id"],
                "site_id": records["site_id"],
                "position_id": records["position_id"],
                "project_id": records["project_id"],
                "ordinary_hours": "3.50",
                "notes": "Afternoon",
            },
        ],
    }


def test_attendance_recording_foundation_and_audit(
    api_context, attendance_records
):
    records = attendance_records
    base = f"/api/v1/employees/{records['employee_id']}/attendance"

    created = client.post(
        base,
        headers=api_context["headers"],
        json=_attendance_payload(records),
    )
    assert created.status_code == 201, created.text
    result = created.json()

    assert result["employee_id"] == records["employee_id"]
    assert result["work_date"] == "2026-11-26"
    assert result["status"] == "present"
    assert result["revision"] == 1
    assert len(result["work_entries"]) == 2
    assert sum(
        float(entry["ordinary_hours"]) for entry in result["work_entries"]
    ) == 7.5

    listed = client.get(
        base,
        headers=api_context["headers"],
        params={"from_date": "2026-11-26", "to_date": "2026-11-26"},
    )
    assert listed.status_code == 200, listed.text
    assert [row["id"] for row in listed.json()] == [result["id"]]

    detail = client.get(
        f"{base}/{result['id']}", headers=api_context["headers"]
    )
    assert detail.status_code == 200, detail.text
    assert detail.json()["id"] == result["id"]

    with SessionLocal() as db:
        actions = set(db.scalars(
            select(AuditLog.action).where(
                AuditLog.entity_type == "attendance_record",
                AuditLog.entity_id == result["id"],
            )
        ).all())

    assert "attendance.created" in actions


def test_attendance_rejects_work_outside_assignment_dates(
    api_context, attendance_records
):
    records = attendance_records
    response = client.post(
        f"/api/v1/employees/{records['employee_id']}/attendance",
        headers=api_context["headers"],
        json=_attendance_payload(records, work_date="2025-12-31"),
    )
    assert response.status_code == 409, response.text


def test_attendance_rejects_assignment_owned_by_another_employee(
    api_context, attendance_records
):
    from datetime import date

    records = attendance_records
    company_id = uuid.UUID(api_context["company"]["id"])

    with SessionLocal() as db:
        other_employee = Employee(
            company_id=company_id,
            employee_number=f"OTHER-{uuid.uuid4().hex[:10].upper()}",
            first_name="Other",
            last_name="Employee",
        )
        db.add(other_employee)
        db.flush()

        other_assignment = EmploymentAssignment(
            company_id=company_id,
            employee_id=other_employee.id,
            site_id=uuid.UUID(records["site_id"]),
            position_id=uuid.UUID(records["position_id"]),
            project_id=uuid.UUID(records["project_id"]),
            start_date=date(2026, 1, 1),
        )
        db.add(other_assignment)
        db.commit()
        other_assignment_id = str(other_assignment.id)

    payload = _attendance_payload(records)
    payload["work_entries"][0]["assignment_id"] = other_assignment_id

    response = client.post(
        f"/api/v1/employees/{records['employee_id']}/attendance",
        headers=api_context["headers"],
        json=payload,
    )
    assert response.status_code == 404, response.text


@pytest.mark.parametrize(
    "reference_field",
    ["site_id", "position_id", "project_id"],
)
def test_attendance_rejects_inactive_register_references(
    api_context, attendance_records, reference_field
):
    records = attendance_records
    company_id = uuid.UUID(api_context["company"]["id"])

    if reference_field == "site_id":
        inactive_id = records["inactive_site_id"]
    else:
        with SessionLocal() as db:
            suffix = uuid.uuid4().hex[:10].upper()

            if reference_field == "position_id":
                item = Position(
                    company_id=company_id,
                    code=f"INPOS-{suffix}",
                    name="Inactive Attendance Position",
                    is_active=False,
                )
            else:
                item = Project(
                    company_id=company_id,
                    code=f"INPROJ-{suffix}",
                    name="Inactive Attendance Project",
                    is_active=False,
                )

            db.add(item)
            db.commit()
            inactive_id = str(item.id)

    payload = _attendance_payload(records)
    payload["work_entries"][0][reference_field] = inactive_id

    response = client.post(
        f"/api/v1/employees/{records['employee_id']}/attendance",
        headers=api_context["headers"],
        json=payload,
    )
    assert response.status_code == 409, response.text


@pytest.mark.parametrize(
    "status_value,include_entries",
    [("present", False), ("absent", True)],
)
def test_attendance_status_and_work_entry_validation(
    api_context, attendance_records, status_value, include_entries
):
    records = attendance_records
    payload = _attendance_payload(records)
    payload["status"] = status_value

    if not include_entries:
        payload["work_entries"] = []

    response = client.post(
        f"/api/v1/employees/{records['employee_id']}/attendance",
        headers=api_context["headers"],
        json=payload,
    )
    assert response.status_code == 422, response.text


def test_attendance_duplicate_employee_date_shift_returns_conflict(
    api_context, attendance_records
):
    records = attendance_records
    base = f"/api/v1/employees/{records['employee_id']}/attendance"
    payload = _attendance_payload(records)

    first = client.post(base, headers=api_context["headers"], json=payload)
    assert first.status_code == 201, first.text

    second = client.post(base, headers=api_context["headers"], json=payload)
    assert second.status_code == 409, second.text


def test_mixed_scope_attendance_is_hidden_from_single_site_reader(
    api_context, attendance_records
):
    records = dict(attendance_records)
    company_id = uuid.UUID(api_context["company"]["id"])

    with SessionLocal() as db:
        suffix = uuid.uuid4().hex[:10].upper()
        other_site = Site(
            company_id=company_id,
            code=f"AT-{suffix}",
            name="Other Attendance Scope Site",
        )
        db.add(other_site)
        db.commit()
        other_site_id = str(other_site.id)

    other_assignment = client.post(
        f"/api/v1/employees/{records['employee_id']}/assignments",
        headers=api_context["headers"],
        json={
            "site_id": other_site_id,
            "department_id": records["department_id"],
            "project_id": records["project_id"],
            "position_id": records["position_id"],
            "start_date": "2026-01-01",
        },
    )
    assert other_assignment.status_code == 201, other_assignment.text

    payload = _attendance_payload(records)
    payload["work_entries"][1]["assignment_id"] = other_assignment.json()["id"]
    payload["work_entries"][1]["site_id"] = other_site_id
    created = client.post(
        f"/api/v1/employees/{records['employee_id']}/attendance",
        headers=api_context["headers"],
        json=payload,
    )
    assert created.status_code == 201, created.text

    suffix = uuid.uuid4().hex[:12]
    scoped_user = User(
        username=f"attendance_scope_{suffix}",
        email=f"attendance_scope_{suffix}@example.invalid",
        password_hash=hash_password("Test-Password-2026!"),
        is_active=True,
    )
    scoped_role = Role(
        company_id=company_id,
        code=f"attendance_scope_{suffix}",
        name="Site Attendance Reader",
        description="Test-only site-scoped attendance access",
    )
    with SessionLocal() as db:
        db.add_all([scoped_user, scoped_role])
        db.flush()
        membership = CompanyMembership(
            user_id=scoped_user.id, company_id=company_id, is_active=True
        )
        db.add(membership)
        db.flush()
        db.add(MembershipRole(
            membership_id=membership.id,
            company_id=company_id,
            role_id=scoped_role.id,
            scope_type="site",
            site_id=uuid.UUID(records["site_id"]),
        ))
        permission = db.scalar(
            select(Permission).where(Permission.code == "attendance.read")
        )
        db.add(RolePermission(role_id=scoped_role.id, permission_id=permission.id))
        scoped_username = scoped_user.username
        db.commit()

    login = client.post(
        "/api/v1/auth/login",
        json={"identifier": scoped_username, "password": "Test-Password-2026!"},
    )
    assert login.status_code == 200, login.text
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    base = f"/api/v1/employees/{records['employee_id']}/attendance"

    listed = client.get(base, headers=headers)
    assert listed.status_code == 200, listed.text
    assert listed.json() == []

    denied = client.get(f"{base}/{created.json()['id']}", headers=headers)
    assert denied.status_code == 403, denied.text

    denied_history = client.get(
        f"{base}/{created.json()['id']}/review-history", headers=headers
    )
    assert denied_history.status_code == 403, denied_history.text


@pytest.mark.parametrize(
    "permission_code,operation",
    [
        ("attendance.manage", "create"),
        ("attendance.manage", "create_absence"),
        ("attendance.read", "read"),
    ],
)
def test_attendance_permissions_are_required(
    api_context, attendance_records, permission_code, operation
):
    records = attendance_records
    role_id = uuid.UUID(api_context["role_id"])

    with SessionLocal() as db:
        permission_id = db.scalar(
            select(Permission.id).where(Permission.code == permission_code)
        )
        assert permission_id is not None

        db.execute(
            delete(RolePermission).where(
                RolePermission.role_id == role_id,
                RolePermission.permission_id == permission_id,
            )
        )
        db.commit()

    base = f"/api/v1/employees/{records['employee_id']}/attendance"

    if operation in {"create", "create_absence"}:
        payload = _attendance_payload(records)
        if operation == "create_absence":
            payload.update({"status": "absent", "work_entries": []})
        response = client.post(
            base,
            headers=api_context["headers"],
            json=payload,
        )
    else:
        response = client.get(base, headers=api_context["headers"])

    assert response.status_code == 403, response.text


def test_attendance_submission_approval_and_review_history(
    api_context, attendance_records
):
    records = attendance_records
    base = f"/api/v1/employees/{records['employee_id']}/attendance"

    created = client.post(
        base, headers=api_context["headers"],
        json=_attendance_payload(records),
    )
    assert created.status_code == 201, created.text
    record = created.json()
    record_url = f"{base}/{record['id']}"

    assert record["workflow_status"] == "draft"
    assert record["submitted_at"] is None
    assert record["approved_at"] is None

    # A draft cannot be approved directly.
    premature = client.post(
        f"{record_url}/approve",
        headers=api_context["headers"],
        json={"notes": "Premature approval"},
    )
    assert premature.status_code == 409, premature.text

    submitted = client.post(
        f"{record_url}/submit",
        headers=api_context["headers"],
        json={"notes": "Submitted for review"},
    )
    assert submitted.status_code == 200, submitted.text
    submitted_data = submitted.json()
    assert submitted_data["workflow_status"] == "submitted"
    assert submitted_data["submitted_by"] == api_context["user_id"]
    assert submitted_data["submitted_at"] is not None

    # A record cannot be submitted twice.
    duplicate_submit = client.post(
        f"{record_url}/submit",
        headers=api_context["headers"],
        json={},
    )
    assert duplicate_submit.status_code == 409, duplicate_submit.text

    approved = client.post(
        f"{record_url}/approve",
        headers=api_context["headers"],
        json={"notes": "Attendance checked and approved"},
    )
    assert approved.status_code == 200, approved.text
    approved_data = approved.json()
    assert approved_data["workflow_status"] == "approved"
    assert approved_data["approved_by"] == api_context["user_id"]
    assert approved_data["approved_at"] is not None

    duplicate_approval = client.post(
        f"{record_url}/approve",
        headers=api_context["headers"],
        json={},
    )
    assert duplicate_approval.status_code == 409, duplicate_approval.text

    history = client.get(
        f"{record_url}/review-history",
        headers=api_context["headers"],
    )
    assert history.status_code == 200, history.text
    assert [event["action"] for event in history.json()] == [
        "submitted", "approved"
    ]
    assert [event["revision"] for event in history.json()] == [1, 1]

    with SessionLocal() as db:
        actions = set(db.scalars(
            select(AuditLog.action).where(
                AuditLog.entity_type == "attendance_record",
                AuditLog.entity_id == record["id"],
            )
        ).all())

    assert "attendance.created" in actions
    assert "attendance.submitted" in actions
    assert "attendance.approved" in actions


def test_attendance_draft_edit_and_return_for_correction_workflow(
    api_context, attendance_records
):
    records = attendance_records
    base = f"/api/v1/employees/{records['employee_id']}/attendance"

    created = client.post(
        base, headers=api_context["headers"], json=_attendance_payload(records)
    )
    assert created.status_code == 201, created.text
    record_url = f"{base}/{created.json()['id']}"

    no_change_payload = _attendance_payload(records)
    no_change_payload["reason"] = "Checked draft without changing values"
    no_change = client.put(
        f"{record_url}/draft",
        headers=api_context["headers"],
        json=no_change_payload,
    )
    assert no_change.status_code == 200, no_change.text
    assert no_change.json()["revision"] == 1

    edited_payload = _attendance_payload(records)
    edited_payload["reason"] = "Corrected the morning hours before submission"
    edited_payload["work_entries"][0]["ordinary_hours"] = "4.25"
    edited_payload["work_entries"][0]["notes"] = "Edited morning"
    edited = client.put(
        f"{record_url}/draft",
        headers=api_context["headers"],
        json=edited_payload,
    )
    assert edited.status_code == 200, edited.text
    assert edited.json()["revision"] == 2
    assert edited.json()["workflow_status"] == "draft"
    assert next(
        entry for entry in edited.json()["work_entries"]
        if entry["notes"] == "Edited morning"
    )["ordinary_hours"] == "4.25"

    submitted = client.post(
        f"{record_url}/submit",
        headers=api_context["headers"],
        json={"notes": "Please review"},
    )
    assert submitted.status_code == 200, submitted.text
    assert submitted.json()["workflow_status"] == "submitted"

    # Submitted records cannot be edited directly.
    blocked_edit = client.put(
        f"{record_url}/draft",
        headers=api_context["headers"],
        json=edited_payload,
    )
    assert blocked_edit.status_code == 409, blocked_edit.text

    returned = client.post(
        f"{record_url}/return-for-correction",
        headers=api_context["headers"],
        json={"reason": "Please correct the morning hours against the timesheet."},
    )
    assert returned.status_code == 200, returned.text
    assert returned.json()["workflow_status"] == "returned"
    assert returned.json()["revision"] == 2
    assert returned.json()["submitted_by"] == api_context["user_id"]
    assert returned.json()["submitted_at"] == submitted.json()["submitted_at"]

    premature_approval = client.post(
        f"{record_url}/approve",
        headers=api_context["headers"],
        json={"notes": "Returned records cannot be approved"},
    )
    assert premature_approval.status_code == 409, premature_approval.text

    # The submitter can edit a returned record, but it remains returned
    # until the corrected revision is explicitly resubmitted.
    corrected_payload = _attendance_payload(records)
    corrected_payload["reason"] = "Applied the reviewer's requested correction"
    corrected_payload["work_entries"][0]["ordinary_hours"] = "5.00"
    corrected_payload["work_entries"][0]["notes"] = "Corrected morning"
    corrected = client.put(
        f"{record_url}/draft",
        headers=api_context["headers"],
        json=corrected_payload,
    )
    assert corrected.status_code == 200, corrected.text
    assert corrected.json()["workflow_status"] == "returned"
    assert corrected.json()["revision"] == 3

    resubmitted = client.post(
        f"{record_url}/submit",
        headers=api_context["headers"],
        json={"notes": "Corrected and resubmitted"},
    )
    assert resubmitted.status_code == 200, resubmitted.text
    assert resubmitted.json()["workflow_status"] == "submitted"
    assert resubmitted.json()["revision"] == 3

    approved = client.post(
        f"{record_url}/approve",
        headers=api_context["headers"],
        json={"notes": "Corrected record approved"},
    )
    assert approved.status_code == 200, approved.text
    assert approved.json()["workflow_status"] == "approved"

    history = client.get(
        f"{record_url}/review-history", headers=api_context["headers"]
    )
    assert history.status_code == 200, history.text
    events = history.json()
    assert [event["action"] for event in events] == [
        "draft_updated", "submitted", "correction_requested",
        "draft_updated", "submitted", "approved",
    ]
    assert [event["revision"] for event in events] == [2, 2, 2, 3, 3, 3]
    assert events[0]["notes"] == "Corrected the morning hours before submission"
    assert events[2]["notes"] == (
        "Please correct the morning hours against the timesheet."
    )
    assert events[2]["details"]["new_status"] == "returned"
    assert events[2]["details"]["previous_status"] == "submitted"

    with SessionLocal() as db:
        actions = set(db.scalars(
            select(AuditLog.action).where(
                AuditLog.entity_type == "attendance_record",
                AuditLog.entity_id == created.json()["id"],
            )
        ).all())
    assert "attendance.draft_updated" in actions
    assert "attendance.correction_requested" in actions


def test_attendance_draft_edit_requires_manage_permission(
    api_context, attendance_records
):
    records = attendance_records
    base = f"/api/v1/employees/{records['employee_id']}/attendance"
    created = client.post(
        base, headers=api_context["headers"], json=_attendance_payload(records)
    )
    assert created.status_code == 201, created.text
    record_url = f"{base}/{created.json()['id']}"

    role_id = uuid.UUID(api_context["role_id"])
    with SessionLocal() as db:
        permission_id = db.scalar(
            select(Permission.id).where(Permission.code == "attendance.manage")
        )
        assert permission_id is not None
        db.execute(
            delete(RolePermission).where(
                RolePermission.role_id == role_id,
                RolePermission.permission_id == permission_id,
            )
        )
        db.commit()

    payload = _attendance_payload(records)
    payload["reason"] = "Attempted without attendance management permission"
    denied = client.put(
        f"{record_url}/draft",
        headers=api_context["headers"],
        json=payload,
    )
    assert denied.status_code == 403, denied.text

    unchanged = client.get(record_url, headers=api_context["headers"])
    assert unchanged.status_code == 200, unchanged.text
    assert unchanged.json()["revision"] == 1
    assert unchanged.json()["workflow_status"] == "draft"


def test_attendance_return_for_correction_requires_review_permission(
    api_context, attendance_records
):
    records = attendance_records
    base = f"/api/v1/employees/{records['employee_id']}/attendance"
    created = client.post(
        base, headers=api_context["headers"], json=_attendance_payload(records)
    )
    assert created.status_code == 201, created.text
    record_url = f"{base}/{created.json()['id']}"

    submitted = client.post(
        f"{record_url}/submit", headers=api_context["headers"], json={}
    )
    assert submitted.status_code == 200, submitted.text

    role_id = uuid.UUID(api_context["role_id"])
    with SessionLocal() as db:
        permission_id = db.scalar(
            select(Permission.id).where(Permission.code == "attendance.review")
        )
        db.execute(
            delete(RolePermission).where(
                RolePermission.role_id == role_id,
                RolePermission.permission_id == permission_id,
            )
        )
        db.commit()

    denied = client.post(
        f"{record_url}/return-for-correction",
        headers=api_context["headers"],
        json={"reason": "Must not be allowed"},
    )
    assert denied.status_code == 403, denied.text

    detail = client.get(record_url, headers=api_context["headers"])
    assert detail.status_code == 200, detail.text
    assert detail.json()["workflow_status"] == "submitted"


def test_attendance_approval_requires_review_permission(
    api_context, attendance_records
):
    records = attendance_records
    base = f"/api/v1/employees/{records['employee_id']}/attendance"

    created = client.post(
        base, headers=api_context["headers"],
        json=_attendance_payload(records),
    )
    assert created.status_code == 201, created.text
    record_url = f"{base}/{created.json()['id']}"

    submitted = client.post(
        f"{record_url}/submit",
        headers=api_context["headers"],
        json={},
    )
    assert submitted.status_code == 200, submitted.text

    role_id = uuid.UUID(api_context["role_id"])
    with SessionLocal() as db:
        permission_id = db.scalar(
            select(Permission.id).where(
                Permission.code == "attendance.review"
            )
        )
        assert permission_id is not None
        db.execute(
            delete(RolePermission).where(
                RolePermission.role_id == role_id,
                RolePermission.permission_id == permission_id,
            )
        )
        db.commit()

    denied = client.post(
        f"{record_url}/approve",
        headers=api_context["headers"],
        json={},
    )
    assert denied.status_code == 403, denied.text

    # The record remains submitted after the denied approval.
    detail = client.get(record_url, headers=api_context["headers"])
    assert detail.status_code == 200, detail.text
    assert detail.json()["workflow_status"] == "submitted"


def test_approved_attendance_correction_preserves_history_and_requires_reapproval(
    api_context, attendance_records
):
    records = attendance_records
    base = f"/api/v1/employees/{records['employee_id']}/attendance"

    created = client.post(
        base,
        headers=api_context["headers"],
        json=_attendance_payload(records),
    )
    assert created.status_code == 201, created.text
    record_url = f"{base}/{created.json()['id']}"

    submitted = client.post(
        f"{record_url}/submit",
        headers=api_context["headers"],
        json={"notes": "Original submission"},
    )
    assert submitted.status_code == 200, submitted.text

    approved = client.post(
        f"{record_url}/approve",
        headers=api_context["headers"],
        json={"notes": "Original approval"},
    )
    assert approved.status_code == 200, approved.text

    correction = _attendance_payload(records)
    correction["work_entries"][0]["ordinary_hours"] = "5.00"
    correction["work_entries"][0]["notes"] = "Corrected morning hours"
    correction["reason"] = "Supervisor confirmed the original hours were incorrect"

    corrected = client.post(
        f"{record_url}/correct",
        headers=api_context["headers"],
        json=correction,
    )
    assert corrected.status_code == 200, corrected.text
    corrected_data = corrected.json()

    assert corrected_data["revision"] == 2
    assert corrected_data["workflow_status"] == "draft"
    assert corrected_data["submitted_at"] is None
    assert corrected_data["approved_at"] is None
    assert corrected_data["approved_by"] is None
    corrected_morning = next(
        entry for entry in corrected_data["work_entries"]
        if entry["notes"] == "Corrected morning hours"
    )
    assert corrected_morning["ordinary_hours"] == "5.00"

    history = client.get(
        f"{record_url}/review-history",
        headers=api_context["headers"],
    )
    assert history.status_code == 200, history.text
    events = history.json()

    assert [event["action"] for event in events] == [
        "submitted", "approved", "corrected"
    ]
    assert [event["revision"] for event in events] == [1, 1, 2]

    correction_event = events[2]
    assert correction_event["notes"] == correction["reason"]
    assert correction_event["details"]["reason"] == correction["reason"]
    before_hours = {
        entry["ordinary_hours"]
        for entry in correction_event["details"]["before"]["work_entries"]
    }
    after_hours = {
        entry["ordinary_hours"]
        for entry in correction_event["details"]["after"]["work_entries"]
    }
    assert before_hours == {"4.00", "3.50"}
    assert after_hours == {"5.00", "3.50"}

    # The corrected revision must pass through review again.
    resubmitted = client.post(
        f"{record_url}/submit",
        headers=api_context["headers"],
        json={"notes": "Corrected revision submitted"},
    )
    assert resubmitted.status_code == 200, resubmitted.text
    assert resubmitted.json()["revision"] == 2

    reapproved = client.post(
        f"{record_url}/approve",
        headers=api_context["headers"],
        json={"notes": "Corrected revision approved"},
    )
    assert reapproved.status_code == 200, reapproved.text
    assert reapproved.json()["workflow_status"] == "approved"

    final_history = client.get(
        f"{record_url}/review-history",
        headers=api_context["headers"],
    )
    assert final_history.status_code == 200, final_history.text
    assert [event["action"] for event in final_history.json()] == [
        "submitted", "approved", "corrected", "submitted", "approved"
    ]
    assert [event["revision"] for event in final_history.json()] == [
        1, 1, 2, 2, 2
    ]


def test_attendance_correction_rejects_unapproved_record(
    api_context, attendance_records
):
    records = attendance_records
    base = f"/api/v1/employees/{records['employee_id']}/attendance"

    created = client.post(
        base,
        headers=api_context["headers"],
        json=_attendance_payload(records),
    )
    assert created.status_code == 201, created.text

    correction = _attendance_payload(records)
    correction["reason"] = "Attempted correction before approval"

    response = client.post(
        f"{base}/{created.json()['id']}/correct",
        headers=api_context["headers"],
        json=correction,
    )
    assert response.status_code == 409, response.text


def test_attendance_correction_requires_review_permission(
    api_context, attendance_records
):
    records = attendance_records
    base = f"/api/v1/employees/{records['employee_id']}/attendance"

    created = client.post(
        base,
        headers=api_context["headers"],
        json=_attendance_payload(records),
    )
    assert created.status_code == 201, created.text
    record_url = f"{base}/{created.json()['id']}"

    submitted = client.post(
        f"{record_url}/submit",
        headers=api_context["headers"],
        json={},
    )
    assert submitted.status_code == 200, submitted.text

    approved = client.post(
        f"{record_url}/approve",
        headers=api_context["headers"],
        json={},
    )
    assert approved.status_code == 200, approved.text

    role_id = uuid.UUID(api_context["role_id"])
    with SessionLocal() as db:
        permission_id = db.scalar(
            select(Permission.id).where(
                Permission.code == "attendance.review"
            )
        )
        assert permission_id is not None
        db.execute(
            delete(RolePermission).where(
                RolePermission.role_id == role_id,
                RolePermission.permission_id == permission_id,
            )
        )
        db.commit()

    correction = _attendance_payload(records)
    correction["reason"] = "This user must not be allowed to correct"

    denied = client.post(
        f"{record_url}/correct",
        headers=api_context["headers"],
        json=correction,
    )
    assert denied.status_code == 403, denied.text

    detail = client.get(record_url, headers=api_context["headers"])
    assert detail.status_code == 200, detail.text
    assert detail.json()["workflow_status"] == "approved"
    assert detail.json()["revision"] == 1


def _configure_rain_test_rate(records, amount="10.00", pay_type="hourly"):
    with SessionLocal() as db:
        company_id = db.get(Employee, uuid.UUID(records["employee_id"])).company_id
        db.add(
            PositionPayRate(
                company_id=company_id,
                position_id=uuid.UUID(records["position_id"]),
                pay_type=pay_type,
                pay_period="fortnightly" if pay_type == "fixed" else None,
                amount=amount,
                effective_from=date(2026, 1, 1),
            )
        )
        db.add(
            CompanyPayrollSettings(
                company_id=company_id,
                currency_code="SBD",
                rain_day_hourly_rate=Decimal("8.25"),
            )
        )
        db.commit()


def test_attendance_draft_edit_preserves_historical_rain_rate_snapshot(
    api_context, attendance_records
):
    records = attendance_records
    _configure_rain_test_rate(records)

    base = f"/api/v1/employees/{records['employee_id']}/attendance"
    payload = _attendance_payload(records)
    payload["work_entries"][0]["rain_hours"] = "1.00"
    created = client.post(base, headers=api_context["headers"], json=payload)
    assert created.status_code == 201, created.text
    record_url = f"{base}/{created.json()['id']}"

    with SessionLocal() as db:
        company_id = db.get(
            Employee, uuid.UUID(records["employee_id"])
        ).company_id
        settings = db.get(CompanyPayrollSettings, company_id)
        settings.rain_day_hourly_rate = Decimal("12.00")
        db.commit()

    revised = _attendance_payload(records)
    revised["work_entries"][0]["ordinary_hours"] = "5.00"
    revised["work_entries"][0]["rain_hours"] = "1.00"
    revised["reason"] = "Adjust ordinary hours without changing the recorded rain rate"
    updated = client.put(
        f"{record_url}/draft",
        headers=api_context["headers"],
        json=revised,
    )
    assert updated.status_code == 200, updated.text
    morning = next(
        entry for entry in updated.json()["work_entries"]
        if entry["notes"] == "Morning"
    )
    assert morning["ordinary_hours"] == "5.00"
    assert morning["rain_hours"] == "1.00"
    assert morning["rain_rate_snapshot"] == "8.25"


def test_attendance_rain_hours_capture_configured_rate_snapshot(
    api_context, attendance_records
):
    records = attendance_records
    _configure_rain_test_rate(records)

    payload = _attendance_payload(records)
    payload["work_entries"][0]["ordinary_hours"] = "4.00"
    payload["work_entries"][0]["rain_hours"] = "4.00"

    response = client.post(
        f"/api/v1/employees/{records['employee_id']}/attendance",
        headers=api_context["headers"],
        json=payload,
    )
    assert response.status_code == 201, response.text

    morning = next(
        entry for entry in response.json()["work_entries"]
        if entry["notes"] == "Morning"
    )
    assert morning["ordinary_hours"] == "4.00"
    assert morning["rain_hours"] == "4.00"
    assert morning["rain_rate_snapshot"] == "8.25"

    afternoon = next(
        entry for entry in response.json()["work_entries"]
        if entry["notes"] == "Afternoon"
    )
    assert afternoon["rain_hours"] == "0.00"
    assert afternoon["rain_rate_snapshot"] is None


def test_attendance_rejects_rain_for_ineligible_position(
    api_context, attendance_records
):
    records = attendance_records
    _configure_rain_test_rate(records)

    with SessionLocal() as db:
        position = db.get(Position, uuid.UUID(records["position_id"]))
        position.rain_day_eligible = False
        db.commit()

    payload = _attendance_payload(records)
    payload["work_entries"][0]["rain_hours"] = "2.00"

    response = client.post(
        f"/api/v1/employees/{records['employee_id']}/attendance",
        headers=api_context["headers"],
        json=payload,
    )
    assert response.status_code == 409


def test_attendance_rejects_rain_for_fixed_pay_employee(
    api_context, attendance_records
):
    records = attendance_records
    _configure_rain_test_rate(records, pay_type="fixed")

    payload = _attendance_payload(records)
    payload["work_entries"][0]["rain_hours"] = "2.00"

    response = client.post(
        f"/api/v1/employees/{records['employee_id']}/attendance",
        headers=api_context["headers"],
        json=payload,
    )
    assert response.status_code == 409


def test_attendance_rejects_rain_on_security_shift(
    api_context, attendance_records
):
    records = attendance_records
    _configure_rain_test_rate(records)

    payload = _attendance_payload(records)
    payload["shift_type"] = "security_day"
    payload["work_entries"][0]["rain_hours"] = "2.00"

    response = client.post(
        f"/api/v1/employees/{records['employee_id']}/attendance",
        headers=api_context["headers"],
        json=payload,
    )
    assert response.status_code == 409


def test_attendance_supports_rain_only_work_entry(
    api_context, attendance_records
):
    records = attendance_records
    _configure_rain_test_rate(records)

    payload = _attendance_payload(records)
    payload["work_entries"][0]["ordinary_hours"] = "0.00"
    payload["work_entries"][0]["rain_hours"] = "8.00"

    response = client.post(
        f"/api/v1/employees/{records['employee_id']}/attendance",
        headers=api_context["headers"],
        json=payload,
    )
    assert response.status_code == 201, response.text

    morning = next(
        entry for entry in response.json()["work_entries"]
        if entry["notes"] == "Morning"
    )
    assert morning["ordinary_hours"] == "0.00"
    assert morning["rain_hours"] == "8.00"
    assert morning["rain_rate_snapshot"] == "8.25"


def test_attendance_rejects_rain_without_applicable_pay_rate(
    api_context, attendance_records
):
    records = attendance_records
    payload = _attendance_payload(records)
    payload["work_entries"][0]["rain_hours"] = "2.00"

    response = client.post(
        f"/api/v1/employees/{records['employee_id']}/attendance",
        headers=api_context["headers"],
        json=payload,
    )
    assert response.status_code == 409




def test_attendance_correction_preserves_historical_rain_rate_snapshot(
    api_context, attendance_records
):
    records = attendance_records
    _configure_rain_test_rate(records)

    base = f"/api/v1/employees/{records['employee_id']}/attendance"
    payload = _attendance_payload(records)
    payload["work_entries"][0]["rain_hours"] = "4.00"

    created = client.post(base, headers=api_context["headers"], json=payload)
    assert created.status_code == 201, created.text
    record_id = created.json()["id"]
    record_url = f"{base}/{record_id}"

    assert next(
        entry for entry in created.json()["work_entries"]
        if entry["notes"] == "Morning"
    )["rain_rate_snapshot"] == "8.25"

    assert client.post(
        f"{record_url}/submit", headers=api_context["headers"], json={}
    ).status_code == 200
    approved = client.post(
        f"{record_url}/approve", headers=api_context["headers"], json={}
    )
    assert approved.status_code == 200, approved.text

    with SessionLocal() as db:
        company_id = db.get(
            Employee, uuid.UUID(records["employee_id"])
        ).company_id
        settings = db.get(CompanyPayrollSettings, company_id)
        settings.rain_day_hourly_rate = Decimal("12.50")
        db.commit()

    correction = _attendance_payload(records)
    correction["work_entries"][0]["ordinary_hours"] = "5.00"
    correction["work_entries"][0]["rain_hours"] = "4.00"
    correction["work_entries"][0]["notes"] = "Corrected morning"
    correction["reason"] = "Correct ordinary hours; retain historical rain rate"

    corrected = client.post(
        f"{record_url}/correct",
        headers=api_context["headers"],
        json=correction,
    )
    assert corrected.status_code == 200, corrected.text

    morning = next(
        entry for entry in corrected.json()["work_entries"]
        if entry["notes"] == "Corrected morning"
    )
    assert morning["ordinary_hours"] == "5.00"
    assert morning["rain_hours"] == "4.00"
    assert morning["rain_rate_snapshot"] == "8.25"


def test_attendance_correction_rejects_ambiguous_historical_rain_snapshots(
    api_context, attendance_records
):
    records = attendance_records
    _configure_rain_test_rate(records)

    base = f"/api/v1/employees/{records['employee_id']}/attendance"
    payload = _attendance_payload(records)
    for entry in payload["work_entries"]:
        entry["rain_hours"] = "2.00"

    created = client.post(base, headers=api_context["headers"], json=payload)
    assert created.status_code == 201, created.text
    record_url = f"{base}/{created.json()['id']}"

    assert client.post(
        f"{record_url}/submit", headers=api_context["headers"], json={}
    ).status_code == 200
    approved = client.post(
        f"{record_url}/approve", headers=api_context["headers"], json={}
    )
    assert approved.status_code == 200, approved.text

    correction = _attendance_payload(records)
    correction["work_entries"][0]["rain_hours"] = "2.00"
    correction["work_entries"][1]["rain_hours"] = "2.00"
    correction["work_entries"][0]["notes"] = "Corrected morning"
    correction["work_entries"][1]["notes"] = "Corrected afternoon"
    correction["reason"] = "Correct notes without changing historical rain rates"

    response = client.post(
        f"{record_url}/correct",
        headers=api_context["headers"],
        json=correction,
    )
    assert response.status_code == 409, response.text
    assert "cannot be matched unambiguously" in response.json()["detail"]

    unchanged = client.get(record_url, headers=api_context["headers"])
    assert unchanged.status_code == 200, unchanged.text
    assert unchanged.json()["workflow_status"] == "approved"
    assert unchanged.json()["revision"] == 1
    assert {
        entry["notes"]: entry["rain_rate_snapshot"]
        for entry in unchanged.json()["work_entries"]
    } == {"Morning": "8.25", "Afternoon": "8.25"}


def test_attendance_correction_uses_unique_rain_entry_not_exact_non_rain_match(
    api_context, attendance_records
):
    records = attendance_records
    _configure_rain_test_rate(records)

    base = f"/api/v1/employees/{records['employee_id']}/attendance"
    payload = _attendance_payload(records)
    payload["work_entries"][0]["rain_hours"] = "2.00"

    created = client.post(base, headers=api_context["headers"], json=payload)
    assert created.status_code == 201, created.text
    record_url = f"{base}/{created.json()['id']}"

    assert client.post(
        f"{record_url}/submit", headers=api_context["headers"], json={}
    ).status_code == 200
    approved = client.post(
        f"{record_url}/approve", headers=api_context["headers"], json={}
    )
    assert approved.status_code == 200, approved.text

    with SessionLocal() as db:
        employee = db.get(Employee, uuid.UUID(records["employee_id"]))
        settings = db.get(CompanyPayrollSettings, employee.company_id)
        settings.rain_day_hourly_rate = Decimal("12.50")
        db.commit()

    correction = _attendance_payload(records)
    # Exact note match points to the old non-rain entry.
    correction["work_entries"][0]["notes"] = "Afternoon"
    correction["work_entries"][0]["rain_hours"] = "2.00"
    correction["work_entries"][1]["notes"] = "Corrected afternoon"
    correction["reason"] = "Preserve the original rain-rate snapshot"

    corrected = client.post(
        f"{record_url}/correct",
        headers=api_context["headers"],
        json=correction,
    )
    assert corrected.status_code == 200, corrected.text
    rain_entry = next(
        entry for entry in corrected.json()["work_entries"]
        if entry["rain_hours"] == "2.00"
    )
    assert rain_entry["rain_rate_snapshot"] == "8.25"


def test_attendance_correction_rejects_new_rain_without_company_settings(
    api_context, attendance_records
):
    records = attendance_records
    _configure_rain_test_rate(records)

    base = f"/api/v1/employees/{records['employee_id']}/attendance"
    payload = _attendance_payload(records)

    created = client.post(base, headers=api_context["headers"], json=payload)
    assert created.status_code == 201, created.text
    record_url = f"{base}/{created.json()['id']}"

    assert client.post(
        f"{record_url}/submit", headers=api_context["headers"], json={}
    ).status_code == 200
    approved = client.post(
        f"{record_url}/approve", headers=api_context["headers"], json={}
    )
    assert approved.status_code == 200, approved.text

    with SessionLocal() as db:
        company_id = db.get(
            Employee, uuid.UUID(records["employee_id"])
        ).company_id
        settings = db.get(CompanyPayrollSettings, company_id)
        db.delete(settings)
        db.commit()

    correction = _attendance_payload(records)
    correction["work_entries"][0]["rain_hours"] = "2.00"
    correction["reason"] = "Add rain hours"

    response = client.post(
        f"{record_url}/correct",
        headers=api_context["headers"],
        json=correction,
    )
    assert response.status_code == 409, response.text
    assert "payroll settings" in response.json()["detail"].lower()

    unchanged = client.get(record_url, headers=api_context["headers"])
    assert unchanged.status_code == 200, unchanged.text
    assert unchanged.json()["workflow_status"] == "approved"
    assert unchanged.json()["revision"] == 1


def _create_overtime_test_record(records, headers, requested="2.00", actual="0.00"):
    attendance_url = (
        f"/api/v1/employees/{records['employee_id']}/attendance"
    )
    attendance = client.post(
        attendance_url,
        headers=headers,
        json=_attendance_payload(records),
    )
    assert attendance.status_code == 201, attendance.text

    attendance_id = attendance.json()["id"]
    overtime_url = f"{attendance_url}/{attendance_id}/overtime"
    payload = {
        "assignment_id": records["assignment_id"],
        "site_id": records["site_id"],
        "position_id": records["position_id"],
        "project_id": records["project_id"],
        "category": "weekday",
        "requested_hours": requested,
        "actual_hours": actual,
        "notes": "Overtime workflow test",
    }
    created = client.post(overtime_url, headers=headers, json=payload)
    return attendance_url, attendance_id, overtime_url, created


def test_overtime_actual_hours_review_and_approval_workflow(
    api_context, attendance_records
):
    records = attendance_records
    attendance_url, attendance_id, overtime_url, created = (
        _create_overtime_test_record(
            records, api_context["headers"], actual="2.50"
        )
    )
    assert created.status_code == 201, created.text
    overtime = created.json()

    assert overtime["requested_hours"] == "2.00"
    assert overtime["actual_hours"] == "2.50"
    assert overtime["approval_status"] == "pending"
    assert overtime["review_required"] is True
    assert overtime["attendance_reconciliation_required"] is False

    approved = client.post(
        f"{overtime_url}/{overtime['id']}/approve",
        headers=api_context["headers"],
        json={"approved_hours": "2.00", "notes": "Approved for testing"},
    )
    assert approved.status_code == 200, approved.text
    assert approved.json()["approval_status"] == "approved"
    assert approved.json()["actual_hours"] == "2.50"
    assert approved.json()["review_required"] is True
    assert "exceeds approved hours" in approved.json()["review_reason"]

    updated = client.patch(
        f"{overtime_url}/{overtime['id']}/actual",
        headers=api_context["headers"],
        json={"actual_hours": "1.50"},
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["actual_hours"] == "1.50"
    assert updated.json()["review_required"] is False
    assert updated.json()["review_reason"] is None


def test_overtime_context_must_match_attendance_work_entry(
    api_context, attendance_records
):
    records = attendance_records
    attendance_url = (
        f"/api/v1/employees/{records['employee_id']}/attendance"
    )
    attendance = client.post(
        attendance_url,
        headers=api_context["headers"],
        json=_attendance_payload(records),
    )
    assert attendance.status_code == 201, attendance.text

    # The assignment's project is recorded on the work entries.
    # Supplying no project must not create unrelated overtime.
    payload = {
        "assignment_id": records["assignment_id"],
        "site_id": records["site_id"],
        "position_id": records["position_id"],
        "project_id": None,
        "category": "weekday",
        "requested_hours": "2.00",
        "actual_hours": "0.00",
    }
    response = client.post(
        f"{attendance_url}/{attendance.json()['id']}/overtime",
        headers=api_context["headers"],
        json=payload,
    )
    assert response.status_code == 409, response.text
    assert "match a work entry" in response.json()["detail"]


def test_rejected_overtime_preserves_actual_hours(
    api_context, attendance_records
):
    records = attendance_records
    _, _, overtime_url, created = _create_overtime_test_record(
        records, api_context["headers"], actual="1.25"
    )
    assert created.status_code == 201, created.text
    overtime = created.json()

    rejected = client.post(
        f"{overtime_url}/{overtime['id']}/reject",
        headers=api_context["headers"],
        json={"reason": "Not authorised in advance"},
    )
    assert rejected.status_code == 200, rejected.text
    assert rejected.json()["approval_status"] == "rejected"
    assert rejected.json()["approved_hours"] == "0.00"
    assert rejected.json()["actual_hours"] == "1.25"
    assert rejected.json()["review_required"] is True


def test_attendance_correction_keeps_overtime_reconciliation_flag(
    api_context, attendance_records
):
    records = attendance_records
    attendance_url, attendance_id, overtime_url, created = (
        _create_overtime_test_record(records, api_context["headers"])
    )
    assert created.status_code == 201, created.text
    overtime_id = created.json()["id"]

    record_url = f"{attendance_url}/{attendance_id}"
    submitted = client.post(
        f"{record_url}/submit",
        headers=api_context["headers"],
        json={"notes": "Submit before correction"},
    )
    assert submitted.status_code == 200, submitted.text

    approved = client.post(
        f"{record_url}/approve",
        headers=api_context["headers"],
        json={"notes": "Approve before correction"},
    )
    assert approved.status_code == 200, approved.text

    correction = _attendance_payload(records)
    correction["reason"] = "Correcting attendance for overtime test"
    corrected = client.post(
        f"{record_url}/correct",
        headers=api_context["headers"],
        json=correction,
    )
    assert corrected.status_code == 200, corrected.text

    listed = client.get(overtime_url, headers=api_context["headers"])
    assert listed.status_code == 200, listed.text
    overtime = next(item for item in listed.json() if item["id"] == overtime_id)
    assert overtime["attendance_reconciliation_required"] is True
    assert overtime["review_required"] is True
    assert overtime["attendance_revision"] == 1

    history = client.get(
        f"{overtime_url}/{overtime_id}/review-history",
        headers=api_context["headers"],
    )
    assert history.status_code == 200, history.text
    reconciliation_events = [
        event for event in history.json()
        if event["action"] == "reconciliation_required"
    ]
    assert len(reconciliation_events) == 1

    draft_edit = _attendance_payload(records)
    draft_edit["work_entries"][0]["ordinary_hours"] = "5.00"
    draft_edit["work_entries"][0]["notes"] = "Adjusted after review"
    draft_edit["reason"] = "Apply the additional correction before resubmission"
    edited = client.put(
        f"{record_url}/draft",
        headers=api_context["headers"],
        json=draft_edit,
    )
    assert edited.status_code == 200, edited.text
    assert edited.json()["workflow_status"] == "draft"
    assert edited.json()["revision"] == 3

    history = client.get(
        f"{overtime_url}/{overtime_id}/review-history",
        headers=api_context["headers"],
    )
    assert history.status_code == 200, history.text
    reconciliation_events = [
        event for event in history.json()
        if event["action"] == "reconciliation_required"
    ]
    assert len(reconciliation_events) == 2
    assert reconciliation_events[1]["details"]["attendance_revision_before"] == 2
    assert reconciliation_events[1]["details"]["attendance_revision_after"] == 3

    # A later actual-hours edit must not clear the correction flag.
    updated = client.patch(
        f"{overtime_url}/{overtime_id}/actual",
        headers=api_context["headers"],
        json={"actual_hours": "1.00"},
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["attendance_reconciliation_required"] is True
    assert updated.json()["review_required"] is True
    assert "Attendance was corrected" in updated.json()["review_reason"]

    # A draft correction cannot be used to clear the reconciliation requirement.
    reconcile_url = f"{overtime_url}/{overtime_id}/reconcile"
    blocked = client.post(
        reconcile_url,
        headers=api_context["headers"],
        json={"reason": "Checked corrected attendance"},
    )
    assert blocked.status_code == 409, blocked.text
    assert "approved" in blocked.json()["detail"].lower()

    resubmitted = client.post(
        f"{record_url}/submit",
        headers=api_context["headers"],
        json={"notes": "Resubmit corrected attendance"},
    )
    assert resubmitted.status_code == 200, resubmitted.text

    reapproved = client.post(
        f"{record_url}/approve",
        headers=api_context["headers"],
        json={"notes": "Approve corrected attendance"},
    )
    assert reapproved.status_code == 200, reapproved.text
    assert reapproved.json()["revision"] == 3

    reconciled = client.post(
        reconcile_url,
        headers=api_context["headers"],
        json={"reason": "Verified allocation against approved attendance revision 3"},
    )
    assert reconciled.status_code == 200, reconciled.text
    assert reconciled.json()["attendance_reconciliation_required"] is False
    assert reconciled.json()["attendance_revision"] == 3
    # The actual hours were entered without an approved overtime amount.
    # Resolving attendance reconciliation must not clear that separate review.
    assert reconciled.json()["review_required"] is True
    assert "without approval" in reconciled.json()["review_reason"]

    history = client.get(
        f"{overtime_url}/{overtime_id}/review-history",
        headers=api_context["headers"],
    )
    assert history.status_code == 200, history.text
    assert any(event["action"] == "reconciled" for event in history.json())


def test_site_scoped_reviewer_can_approve_overtime_for_their_site(
    api_context, attendance_records
):
    records = attendance_records
    _, _, overtime_url, created = _create_overtime_test_record(
        records, api_context["headers"]
    )
    assert created.status_code == 201, created.text
    overtime_id = created.json()["id"]

    suffix = uuid.uuid4().hex[:12]
    reviewer = User(
        username=f"ot_reviewer_{suffix}",
        email=f"ot_reviewer_{suffix}@example.invalid",
        password_hash=hash_password("Test-Password-2026!"),
        is_active=True,
    )
    reviewer_role = Role(
        company_id=uuid.UUID(api_context["company"]["id"]),
        code=f"ot_reviewer_{suffix}",
        name="Site Overtime Reviewer",
        description="Test-only site-scoped overtime reviewer",
    )

    with SessionLocal() as db:
        db.add_all([reviewer, reviewer_role])
        db.flush()

        membership = CompanyMembership(
            user_id=reviewer.id,
            company_id=uuid.UUID(api_context["company"]["id"]),
            is_active=True,
        )
        db.add(membership)
        db.flush()

        db.add(MembershipRole(
            membership_id=membership.id,
            company_id=uuid.UUID(api_context["company"]["id"]),
            role_id=reviewer_role.id,
            scope_type="site",
            site_id=uuid.UUID(records["site_id"]),
        ))

        permission = db.scalar(
            select(Permission).where(
                Permission.code == "overtime.review"
            )
        )
        db.add(RolePermission(
            role_id=reviewer_role.id,
            permission_id=permission.id,
        ))
        manage_permission = db.scalar(
            select(Permission).where(Permission.code == "overtime.manage")
        )
        db.add(RolePermission(
            role_id=reviewer_role.id,
            permission_id=manage_permission.id,
        ))
        reviewer_username = reviewer.username
        db.commit()

    login = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": reviewer_username,
            "password": "Test-Password-2026!",
        },
    )
    assert login.status_code == 200, login.text
    reviewer_headers = {
        "Authorization": f"Bearer {login.json()['access_token']}"
    }

    approved = client.post(
        f"{overtime_url}/{overtime_id}/approve",
        headers=reviewer_headers,
        json={"approved_hours": "2.00"},
    )
    assert approved.status_code == 200, approved.text
    assert approved.json()["approval_status"] == "approved"
    assert approved.json()["approved_hours"] == "2.00"

    actual = client.patch(
        f"{overtime_url}/{overtime_id}/actual",
        headers=reviewer_headers,
        json={"actual_hours": "2.25"},
    )
    assert actual.status_code == 200, actual.text
    assert actual.json()["actual_hours"] == "2.25"


def test_site_scoped_assignment_access_filters_history_and_blocks_cross_site_changes(
    api_context, attendance_records
):
    records = attendance_records
    company_id = uuid.UUID(api_context["company"]["id"])

    with SessionLocal() as db:
        suffix = uuid.uuid4().hex[:10].upper()
        other_site = Site(
            company_id=company_id,
            code=f"AS-{suffix}",
            name="Other Assignment Scope Site",
        )
        db.add(other_site)
        db.commit()
        other_site_id = str(other_site.id)

    other_assignment = client.post(
        f"/api/v1/employees/{records['employee_id']}/assignments",
        headers=api_context["headers"],
        json={
            "site_id": other_site_id,
            "department_id": records["department_id"],
            "project_id": records["project_id"],
            "position_id": records["position_id"],
            "start_date": "2026-01-01",
        },
    )
    assert other_assignment.status_code == 201, other_assignment.text

    suffix = uuid.uuid4().hex[:12]
    scoped_user = User(
        username=f"assignment_scope_{suffix}",
        email=f"assignment_scope_{suffix}@example.invalid",
        password_hash=hash_password("Test-Password-2026!"),
        is_active=True,
    )
    scoped_role = Role(
        company_id=company_id,
        code=f"assignment_scope_{suffix}",
        name="Site Assignment Manager",
        description="Test-only site-scoped assignment access",
    )
    with SessionLocal() as db:
        db.add_all([scoped_user, scoped_role])
        db.flush()
        membership = CompanyMembership(
            user_id=scoped_user.id, company_id=company_id, is_active=True
        )
        db.add(membership)
        db.flush()
        db.add(MembershipRole(
            membership_id=membership.id,
            company_id=company_id,
            role_id=scoped_role.id,
            scope_type="site",
            site_id=uuid.UUID(records["site_id"]),
        ))
        permissions = db.scalars(
            select(Permission).where(
                Permission.code.in_(("assignments.read", "assignments.manage"))
            )
        ).all()
        db.add_all([
            RolePermission(role_id=scoped_role.id, permission_id=item.id)
            for item in permissions
        ])
        scoped_username = scoped_user.username
        db.commit()

    login = client.post(
        "/api/v1/auth/login",
        json={"identifier": scoped_username, "password": "Test-Password-2026!"},
    )
    assert login.status_code == 200, login.text
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    base = f"/api/v1/employees/{records['employee_id']}/assignments"

    listed = client.get(base, headers=headers)
    assert listed.status_code == 200, listed.text
    assert [item["id"] for item in listed.json()] == [records["assignment_id"]]

    outside_id = other_assignment.json()["id"]
    denied_read = client.get(f"{base}/{outside_id}", headers=headers)
    assert denied_read.status_code == 403, denied_read.text

    denied_old_scope = client.patch(
        f"{base}/{outside_id}", headers=headers, json={"notes": "Not authorised"}
    )
    assert denied_old_scope.status_code == 403, denied_old_scope.text

    denied_transfer = client.patch(
        f"{base}/{records['assignment_id']}",
        headers=headers,
        json={"site_id": other_site_id},
    )
    assert denied_transfer.status_code == 403, denied_transfer.text


def test_assignment_history_protects_allocation_and_end_date(
    api_context, attendance_records
):
    records = attendance_records
    headers = api_context["headers"]
    base = f"/api/v1/employees/{records['employee_id']}/assignments"
    assignment_url = f"{base}/{records['assignment_id']}"
    attendance_url = f"/api/v1/employees/{records['employee_id']}/attendance"

    attendance = client.post(
        attendance_url,
        headers=headers,
        json=_attendance_payload(records, work_date="2026-11-26"),
    )
    assert attendance.status_code == 201, attendance.text

    protected_edit = client.patch(
        assignment_url,
        headers=headers,
        json={"project_id": None},
    )
    assert protected_edit.status_code == 409, protected_edit.text

    notes_edit = client.patch(
        assignment_url,
        headers=headers,
        json={"notes": "Administrative note update"},
    )
    assert notes_edit.status_code == 200, notes_edit.text
    assert notes_edit.json()["notes"] == "Administrative note update"
    assert notes_edit.json()["project_id"] == records["project_id"]

    early_end = client.post(
        f"{assignment_url}/end",
        headers=headers,
        json={"end_date": "2026-11-25"},
    )
    assert early_end.status_code == 409, early_end.text
    assert "2026-11-26" in early_end.text

    valid_end = client.post(
        f"{assignment_url}/end",
        headers=headers,
        json={"end_date": "2026-11-26"},
    )
    assert valid_end.status_code == 200, valid_end.text
    assert valid_end.json()["end_date"] == "2026-11-26"

def test_attendance_correction_preserves_deactivated_historical_references(
    api_context, attendance_records
):
    records = attendance_records
    headers = api_context["headers"]
    base = f"/api/v1/employees/{records['employee_id']}/attendance"

    created = client.post(
        base, headers=headers, json=_attendance_payload(records)
    )
    assert created.status_code == 201, created.text
    record_url = f"{base}/{created.json()['id']}"

    assert client.post(
        f"{record_url}/submit", headers=headers, json={}
    ).status_code == 200
    approved = client.post(
        f"{record_url}/approve", headers=headers, json={}
    )
    assert approved.status_code == 200, approved.text

    with SessionLocal() as db:
        for model, key in (
            (Site, "site_id"),
            (Position, "position_id"),
            (Project, "project_id"),
        ):
            item = db.get(model, uuid.UUID(records[key]))
            item.is_active = False
        db.commit()

    correction = _attendance_payload(records)
    correction["reason"] = "Retain original historical work allocation"
    corrected = client.post(
        f"{record_url}/correct", headers=headers, json=correction
    )
    assert corrected.status_code == 200, corrected.text
    assert corrected.json()["revision"] == 2


def test_overtime_accepts_deactivated_references_on_matching_attendance(
    api_context, attendance_records
):
    records = attendance_records
    headers = api_context["headers"]
    attendance_url = f"/api/v1/employees/{records['employee_id']}/attendance"

    attendance = client.post(
        attendance_url, headers=headers, json=_attendance_payload(records)
    )
    assert attendance.status_code == 201, attendance.text

    with SessionLocal() as db:
        for model, key in (
            (Site, "site_id"),
            (Position, "position_id"),
            (Project, "project_id"),
        ):
            item = db.get(model, uuid.UUID(records[key]))
            item.is_active = False
        db.commit()

    overtime_url = f"{attendance_url}/{attendance.json()['id']}/overtime"
    payload = {
        "assignment_id": records["assignment_id"],
        "site_id": records["site_id"],
        "position_id": records["position_id"],
        "project_id": records["project_id"],
        "category": "weekday",
        "requested_hours": "2.00",
        "actual_hours": "0.00",
        "notes": "Historical allocation overtime",
    }
    created = client.post(overtime_url, headers=headers, json=payload)
    assert created.status_code == 201, created.text


def test_site_scoped_reviewer_cannot_approve_overtime_at_another_site(
    api_context, attendance_records
):
    records = dict(attendance_records)
    company_id = uuid.UUID(api_context["company"]["id"])

    # Create a second site in the same company.
    with SessionLocal() as db:
        suffix = uuid.uuid4().hex[:10].upper()
        other_site = Site(
            company_id=company_id,
            code=f"OS-{suffix}",
            name="Other Overtime Test Site",
        )
        db.add(other_site)
        db.commit()
        other_site_id = str(other_site.id)

    # Give the same employee a separate assignment at the second site,
    # retaining the original department, project and position.
    assignment = client.post(
        f"/api/v1/employees/{records['employee_id']}/assignments",
        headers=api_context["headers"],
        json={
            "site_id": other_site_id,
            "department_id": records["department_id"],
            "project_id": records["project_id"],
            "position_id": records["position_id"],
            "start_date": "2026-01-01",
        },
    )
    assert assignment.status_code == 201, assignment.text

    other_site_records = dict(records)
    other_site_records["site_id"] = other_site_id
    other_site_records["assignment_id"] = assignment.json()["id"]

    _, _, overtime_url, created = _create_overtime_test_record(
        other_site_records, api_context["headers"]
    )
    assert created.status_code == 201, created.text
    overtime_id = created.json()["id"]

    # Create a reviewer whose only review grant is for the original site.
    suffix = uuid.uuid4().hex[:12]
    reviewer = User(
        username=f"ot_site_boundary_{suffix}",
        email=f"ot_site_boundary_{suffix}@example.invalid",
        password_hash=hash_password("Test-Password-2026!"),
        is_active=True,
    )
    reviewer_role = Role(
        company_id=company_id,
        code=f"ot_site_boundary_{suffix}",
        name="Site Boundary Reviewer",
        description="Test-only site-scoped overtime reviewer",
    )

    with SessionLocal() as db:
        db.add_all([reviewer, reviewer_role])
        db.flush()

        membership = CompanyMembership(
            user_id=reviewer.id,
            company_id=company_id,
            is_active=True,
        )
        db.add(membership)
        db.flush()

        db.add(MembershipRole(
            membership_id=membership.id,
            company_id=company_id,
            role_id=reviewer_role.id,
            scope_type="site",
            site_id=uuid.UUID(records["site_id"]),
        ))

        permission = db.scalar(
            select(Permission).where(
                Permission.code == "overtime.review"
            )
        )
        db.add(RolePermission(
            role_id=reviewer_role.id,
            permission_id=permission.id,
        ))
        manage_permission = db.scalar(
            select(Permission).where(Permission.code == "overtime.manage")
        )
        db.add(RolePermission(
            role_id=reviewer_role.id,
            permission_id=manage_permission.id,
        ))
        reviewer_username = reviewer.username
        db.commit()

    login = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": reviewer_username,
            "password": "Test-Password-2026!",
        },
    )
    assert login.status_code == 200, login.text
    reviewer_headers = {
        "Authorization": f"Bearer {login.json()['access_token']}"
    }

    denied = client.post(
        f"{overtime_url}/{overtime_id}/approve",
        headers=reviewer_headers,
        json={"approved_hours": "2.00"},
    )
    assert denied.status_code == 403, denied.text

    denied_actual = client.patch(
        f"{overtime_url}/{overtime_id}/actual",
        headers=reviewer_headers,
        json={"actual_hours": "2.25"},
    )
    assert denied_actual.status_code == 403, denied_actual.text


def test_project_scoped_reviewer_can_approve_same_project_across_sites(
    api_context, attendance_records
):
    records = dict(attendance_records)
    company_id = uuid.UUID(api_context["company"]["id"])

    with SessionLocal() as db:
        suffix = uuid.uuid4().hex[:10].upper()
        other_site = Site(
            company_id=company_id,
            code=f"PS-{suffix}",
            name="Project Scope Test Site",
        )
        db.add(other_site)
        db.commit()
        other_site_id = str(other_site.id)

    assignment = client.post(
        f"/api/v1/employees/{records['employee_id']}/assignments",
        headers=api_context["headers"],
        json={
            "site_id": other_site_id,
            "department_id": records["department_id"],
            "project_id": records["project_id"],
            "position_id": records["position_id"],
            "start_date": "2026-01-01",
        },
    )
    assert assignment.status_code == 201, assignment.text

    other_records = {
        **records,
        "site_id": other_site_id,
        "assignment_id": assignment.json()["id"],
    }
    _, _, overtime_url, created = _create_overtime_test_record(
        other_records, api_context["headers"]
    )
    assert created.status_code == 201, created.text

    suffix = uuid.uuid4().hex[:12]
    reviewer = User(
        username=f"ot_project_{suffix}",
        email=f"ot_project_{suffix}@example.invalid",
        password_hash=hash_password("Test-Password-2026!"),
        is_active=True,
    )
    role = Role(
        company_id=company_id,
        code=f"ot_project_{suffix}",
        name="Project Overtime Reviewer",
        description="Test-only project reviewer",
    )

    with SessionLocal() as db:
        db.add_all([reviewer, role])
        db.flush()
        membership = CompanyMembership(
            user_id=reviewer.id,
            company_id=company_id,
            is_active=True,
        )
        db.add(membership)
        db.flush()
        db.add(MembershipRole(
            membership_id=membership.id,
            company_id=company_id,
            role_id=role.id,
            scope_type="project",
            project_id=uuid.UUID(records["project_id"]),
        ))
        permission = db.scalar(
            select(Permission).where(
                Permission.code == "overtime.review"
            )
        )
        db.add(RolePermission(
            role_id=role.id,
            permission_id=permission.id,
        ))
        username = reviewer.username
        db.commit()

    login = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": username,
            "password": "Test-Password-2026!",
        },
    )
    assert login.status_code == 200, login.text
    headers = {
        "Authorization": f"Bearer {login.json()['access_token']}"
    }

    approved = client.post(
        f"{overtime_url}/{created.json()['id']}/approve",
        headers=headers,
        json={"approved_hours": "2.00"},
    )
    assert approved.status_code == 200, approved.text
    assert approved.json()["approval_status"] == "approved"


def test_overtime_duplicate_allocation_is_rejected(
    api_context, attendance_records
):
    records = attendance_records
    _, _, overtime_url, created = _create_overtime_test_record(
        records, api_context["headers"]
    )
    assert created.status_code == 201, created.text

    duplicate_payload = {
        "assignment_id": records["assignment_id"],
        "site_id": records["site_id"],
        "position_id": records["position_id"],
        "project_id": records["project_id"],
        "category": "weekday",
        "requested_hours": "2.00",
        "actual_hours": "0.00",
        "notes": "Duplicate submission",
    }
    duplicate = client.post(
        overtime_url,
        headers=api_context["headers"],
        json=duplicate_payload,
    )
    assert duplicate.status_code == 409, duplicate.text
    assert "already exists" in duplicate.json()["detail"]

    listed = client.get(overtime_url, headers=api_context["headers"])
    assert listed.status_code == 200, listed.text
    assert len(listed.json()) == 1

def test_attendance_and_review_history_pagination(
    api_context, attendance_records
):
    records = attendance_records
    base = f"/api/v1/employees/{records['employee_id']}/attendance"
    headers = api_context["headers"]

    older = client.post(
        base,
        headers=headers,
        json=_attendance_payload(records, work_date="2026-11-26"),
    )
    newer = client.post(
        base,
        headers=headers,
        json=_attendance_payload(records, work_date="2026-11-27"),
    )
    assert older.status_code == 201, older.text
    assert newer.status_code == 201, newer.text

    first_page = client.get(
        base, headers=headers, params={"limit": 1, "offset": 0}
    )
    second_page = client.get(
        base, headers=headers, params={"limit": 1, "offset": 1}
    )
    assert first_page.status_code == 200, first_page.text
    assert second_page.status_code == 200, second_page.text
    assert [row["id"] for row in first_page.json()] == [newer.json()["id"]]
    assert [row["id"] for row in second_page.json()] == [older.json()["id"]]

    record_url = f"{base}/{newer.json()['id']}"
    submitted = client.post(
        f"{record_url}/submit", headers=headers, json={"notes": "Review"}
    )
    assert submitted.status_code == 200, submitted.text
    approved = client.post(
        f"{record_url}/approve", headers=headers, json={"notes": "Approved"}
    )
    assert approved.status_code == 200, approved.text

    history_url = f"{record_url}/review-history"
    history_first = client.get(
        history_url, headers=headers, params={"limit": 1, "offset": 0}
    )
    history_second = client.get(
        history_url, headers=headers, params={"limit": 1, "offset": 1}
    )
    assert history_first.status_code == 200, history_first.text
    assert history_second.status_code == 200, history_second.text
    assert [event["action"] for event in history_first.json()] == ["submitted"]
    assert [event["action"] for event in history_second.json()] == ["approved"]

    invalid_limit = client.get(
        base, headers=headers, params={"limit": 201}
    )
    invalid_offset = client.get(
        base, headers=headers, params={"offset": -1}
    )
    assert invalid_limit.status_code == 422
    assert invalid_offset.status_code == 422


def test_project_team_appointments_are_date_ranged_and_audited(
    test_company, auth_headers
):
    today = date.today()
    suffix = uuid.uuid4().hex[:10].upper()
    project_response = client.post(
        f"/api/v1/companies/{test_company['id']}/projects",
        headers=auth_headers,
        json={"code": f"TEAM-{suffix}", "name": "Project Team Test"},
    )
    assert project_response.status_code == 201, project_response.text
    project_id = project_response.json()["id"]

    with SessionLocal() as db:
        leader = Employee(
            company_id=uuid.UUID(test_company["id"]),
            employee_number=f"TL-{suffix}",
            first_name="Test",
            last_name="Leader",
            is_active=True,
        )
        clerk = Employee(
            company_id=uuid.UUID(test_company["id"]),
            employee_number=f"TC-{suffix}",
            first_name="Test",
            last_name="Clerk",
            is_active=True,
        )
        db.add_all([leader, clerk])
        db.commit()
        leader_id = str(leader.id)
        clerk_id = str(clerk.id)

    base = (
        f"/api/v1/companies/{test_company['id']}/projects/"
        f"{project_id}/team-appointments"
    )
    leader_created = client.post(
        base,
        headers=auth_headers,
        json={
            "employee_id": leader_id,
            "responsibility": "team_leader",
            "start_date": today.isoformat(),
            "scope_of_responsibility": "Technical project leadership",
        },
    )
    assert leader_created.status_code == 201, leader_created.text
    assert leader_created.json()["assigned_by_user_id"]

    clerk_created = client.post(
        base,
        headers=auth_headers,
        json={
            "employee_id": clerk_id,
            "responsibility": "team_clerk",
            "start_date": today.isoformat(),
        },
    )
    assert clerk_created.status_code == 201, clerk_created.text

    overlapping = client.post(
        base,
        headers=auth_headers,
        json={
            "employee_id": clerk_id,
            "responsibility": "team_leader",
            "start_date": today.isoformat(),
        },
    )
    assert overlapping.status_code == 409

    active = client.get(base, headers=auth_headers)
    assert active.status_code == 200
    assert len(active.json()) == 2

    ended = client.post(
        f"{base}/{leader_created.json()['id']}/end",
        headers=auth_headers,
        json={"end_date": today.isoformat()},
    )
    assert ended.status_code == 200, ended.text
    assert ended.json()["end_date"] == today.isoformat()

    replacement = client.post(
        base,
        headers=auth_headers,
        json={
            "employee_id": clerk_id,
            "responsibility": "team_leader",
            "start_date": (today + timedelta(days=1)).isoformat(),
        },
    )
    assert replacement.status_code == 201, replacement.text

    historical = client.get(
        base, headers=auth_headers, params={"include_history": True}
    )
    assert historical.status_code == 200
    assert len(historical.json()) == 3

    tomorrow = client.get(
        base, headers=auth_headers,
        params={"as_of": (today + timedelta(days=1)).isoformat()},
    )
    assert tomorrow.status_code == 200
    assert any(
        item["id"] == replacement.json()["id"] for item in tomorrow.json()
    )


def test_project_team_appointments_require_separate_permissions(api_context):
    with SessionLocal() as db:
        project_permission = db.scalar(
            select(Permission.id).where(Permission.code == "project_teams.manage")
        )
        db.execute(
            delete(RolePermission).where(
                RolePermission.role_id == uuid.UUID(api_context["role_id"]),
                RolePermission.permission_id == project_permission,
            )
        )
        db.commit()

    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    project = client.post(
        f"/api/v1/companies/{company_id}/projects",
        headers=headers,
        json={"code": "TEAM-PERM", "name": "Permission Test Project"},
    )
    assert project.status_code == 201, project.text

    with SessionLocal() as db:
        employee = Employee(
            company_id=uuid.UUID(company_id),
            employee_number=f"PERM-{uuid.uuid4().hex[:10].upper()}",
            first_name="Permission",
            last_name="Test",
            is_active=True,
        )
        db.add(employee)
        db.commit()
        employee_id = str(employee.id)

    base = (
        f"/api/v1/companies/{company_id}/projects/"
        f"{project.json()['id']}/team-appointments"
    )
    assert client.get(base, headers=headers).status_code == 200
    denied = client.post(
        base,
        headers=headers,
        json={
            "employee_id": employee_id,
            "responsibility": "team_leader",
            "start_date": date.today().isoformat(),
        },
    )
    assert denied.status_code == 403

def test_project_team_appointments_enforce_exact_project_scope(api_context):
    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    suffix = uuid.uuid4().hex[:10].upper()

    project_a = client.post(
        f"/api/v1/companies/{company_id}/projects",
        headers=headers,
        json={"code": f"PA-{suffix}", "name": "Authorised Project"},
    )
    project_b = client.post(
        f"/api/v1/companies/{company_id}/projects",
        headers=headers,
        json={"code": f"PB-{suffix}", "name": "Unauthorised Project"},
    )
    assert project_a.status_code == 201, project_a.text
    assert project_b.status_code == 201, project_b.text

    with SessionLocal() as db:
        membership_id = uuid.UUID(api_context["membership_id"])
        role_id = uuid.UUID(api_context["role_id"])
        project_a_id = uuid.UUID(project_a.json()["id"])
        db.execute(
            delete(MembershipRole).where(
                MembershipRole.membership_id == membership_id
            )
        )
        db.add(
            MembershipRole(
                membership_id=membership_id,
                company_id=uuid.UUID(company_id),
                role_id=role_id,
                scope_type="project",
                project_id=project_a_id,
                is_active=True,
            )
        )
        db.commit()

    base_a = (
        f"/api/v1/companies/{company_id}/projects/"
        f"{project_a.json()['id']}/team-appointments"
    )
    base_b = (
        f"/api/v1/companies/{company_id}/projects/"
        f"{project_b.json()['id']}/team-appointments"
    )

    assert client.get(base_a, headers=headers).status_code == 200
    assert client.get(base_b, headers=headers).status_code == 403

    project_list = client.get(
        f"/api/v1/companies/{company_id}/projects",
        headers=headers,
    )
    assert project_list.status_code == 200, project_list.text
    assert [item["id"] for item in project_list.json()] == [project_a.json()["id"]]

    project_detail_a = client.get(
        f"/api/v1/companies/{company_id}/projects/{project_a.json()['id']}",
        headers=headers,
    )
    project_detail_b = client.get(
        f"/api/v1/companies/{company_id}/projects/{project_b.json()['id']}",
        headers=headers,
    )
    assert project_detail_a.status_code == 200
    assert project_detail_b.status_code == 403

    project_update_a = client.patch(
        f"/api/v1/companies/{company_id}/projects/{project_a.json()['id']}",
        headers=headers,
        json={"name": "Authorised Project Updated"},
    )
    project_update_b = client.patch(
        f"/api/v1/companies/{company_id}/projects/{project_b.json()['id']}",
        headers=headers,
        json={"name": "Unauthorised Project Updated"},
    )
    assert project_update_a.status_code == 200
    assert project_update_b.status_code == 403

    with SessionLocal() as db:
        employee = Employee(
            company_id=uuid.UUID(company_id),
            employee_number=f"PS-{suffix}",
            first_name="Project",
            last_name="Scoped",
            is_active=True,
        )
        db.add(employee)
        db.commit()
        employee_id = str(employee.id)

    payload = {
        "employee_id": employee_id,
        "responsibility": "team_leader",
        "start_date": date.today().isoformat(),
    }
    allowed = client.post(base_a, headers=headers, json=payload)
    assert allowed.status_code == 201, allowed.text

    denied = client.post(base_b, headers=headers, json=payload)
    assert denied.status_code == 403

def test_project_lifecycle_requires_team_leader_and_preserves_history(api_context):
    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    today = date.today()
    suffix = uuid.uuid4().hex[:10].upper()

    created = client.post(
        f"/api/v1/companies/{company_id}/projects",
        headers=headers,
        json={"code": f"LIFE-{suffix}", "name": "Lifecycle Test Project"},
    )
    assert created.status_code == 201, created.text
    project_id = created.json()["id"]
    assert created.json()["status"] == "planned"

    base = f"/api/v1/companies/{company_id}/projects/{project_id}"
    history_url = f"{base}/status-history"

    initial_history = client.get(history_url, headers=headers)
    assert initial_history.status_code == 200
    assert len(initial_history.json()) == 1
    assert initial_history.json()[0]["new_status"] == "planned"
    assert initial_history.json()[0]["changed_by_user_id"] == api_context["user_id"]

    premature_completion = client.post(
        f"{base}/status",
        headers=headers,
        json={"new_status": "completed", "reason": "Attempt before closeout workflow"},
    )
    assert premature_completion.status_code == 409

    invalid_transition = client.post(
        f"{base}/status",
        headers=headers,
        json={"new_status": "suspended", "reason": "Cannot suspend a project before it starts"},
    )
    assert invalid_transition.status_code == 409

    start_without_leader = client.post(
        f"{base}/status",
        headers=headers,
        json={"new_status": "in_progress", "reason": "Attempt without a Team Leader"},
    )
    assert start_without_leader.status_code == 409

    with SessionLocal() as db:
        employee = Employee(
            company_id=uuid.UUID(company_id),
            employee_number=f"LIFE-{suffix}",
            first_name="Lifecycle",
            last_name="Leader",
            is_active=True,
        )
        db.add(employee)
        db.commit()
        employee_id = str(employee.id)

    appointment_url = f"{base}/team-appointments"
    leader = client.post(
        appointment_url,
        headers=headers,
        json={
            "employee_id": employee_id,
            "responsibility": "team_leader",
            "start_date": (today - timedelta(days=1)).isoformat(),
        },
    )
    assert leader.status_code == 201, leader.text

    started = client.post(
        f"{base}/status",
        headers=headers,
        json={"new_status": "in_progress", "reason": "Work is authorised to begin"},
    )
    assert started.status_code == 201, started.text
    assert started.json()["previous_status"] == "planned"
    assert started.json()["new_status"] == "in_progress"

    backwards_transition = client.post(
        f"{base}/status",
        headers=headers,
        json={"new_status": "planned", "reason": "Attempt to reverse active project"},
    )
    assert backwards_transition.status_code == 409

    premature_deactivation = client.patch(
        f"/api/v1/companies/{company_id}/projects/{project_id}",
        headers=headers,
        json={"is_active": False},
    )
    assert premature_deactivation.status_code == 409

    blocked_end = client.post(
        f"{appointment_url}/{leader.json()['id']}/end",
        headers=headers,
        json={"end_date": (today - timedelta(days=1)).isoformat()},
    )
    assert blocked_end.status_code == 409

    suspended = client.post(
        f"{base}/status",
        headers=headers,
        json={"new_status": "suspended", "reason": "Temporary operational suspension"},
    )
    assert suspended.status_code == 201, suspended.text

    ended = client.post(
        f"{appointment_url}/{leader.json()['id']}/end",
        headers=headers,
        json={"end_date": (today - timedelta(days=1)).isoformat()},
    )
    assert ended.status_code == 200, ended.text

    replacement = client.post(
        appointment_url,
        headers=headers,
        json={
            "employee_id": employee_id,
            "responsibility": "team_leader",
            "start_date": today.isoformat(),
        },
    )
    assert replacement.status_code == 201, replacement.text

    resumed = client.post(
        f"{base}/status",
        headers=headers,
        json={"new_status": "in_progress", "reason": "Replacement Team Leader appointed"},
    )
    assert resumed.status_code == 201, resumed.text

    final_history = client.get(history_url, headers=headers)
    assert final_history.status_code == 200
    assert [item["new_status"] for item in final_history.json()] == [
        "planned", "in_progress", "suspended", "in_progress"
    ]
    assert final_history.json()[-1]["changed_by_user_id"] == api_context["user_id"]

def test_project_locations_support_verification_reuse_and_assignment_history(api_context):
    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    today = date.today()
    suffix = uuid.uuid4().hex[:10].upper()

    project = client.post(
        f"/api/v1/companies/{company_id}/projects",
        headers=headers,
        json={"code": f"LOC-{suffix}", "name": "Location Test Project"},
    )
    assert project.status_code == 201, project.text
    project_id = project.json()["id"]

    invalid_pair = client.post(
        f"/api/v1/companies/{company_id}/project-locations",
        headers=headers,
        json={
            "code": f"BAD-{suffix}",
            "name": "Invalid Coordinate Pair",
            "latitude": "-9.4",
        },
    )
    assert invalid_pair.status_code == 422

    invalid_range = client.post(
        f"/api/v1/companies/{company_id}/project-locations",
        headers=headers,
        json={
            "code": f"BADR-{suffix}",
            "name": "Invalid Coordinate Range",
            "latitude": "91",
            "longitude": "160",
        },
    )
    assert invalid_range.status_code == 422

    location_response = client.post(
        f"/api/v1/companies/{company_id}/project-locations",
        headers=headers,
        json={
            "code": f"LOC-{suffix}",
            "name": "Northern Work Area",
            "description": "Reusable project location",
            "latitude": "-9.430100",
            "longitude": "160.020200",
            "physical_description": "Cleared work area beside the access track",
            "access_roads": "Main camp road",
            "landmarks": "Large mango tree at entrance",
        },
    )
    assert location_response.status_code == 201, location_response.text
    location_id = location_response.json()["id"]
    assert location_response.json()["recorded_by_user_id"] == api_context["user_id"]
    assert location_response.json()["verified_at"] is None

    verify_url = (
        f"/api/v1/companies/{company_id}/project-locations/{location_id}/verify"
    )
    verified = client.post(verify_url, headers=headers)
    assert verified.status_code == 200, verified.text
    assert verified.json()["verified_by_user_id"] == api_context["user_id"]
    assert verified.json()["verified_at"] is not None

    updated = client.patch(
        f"/api/v1/companies/{company_id}/project-locations/{location_id}",
        headers=headers,
        json={"latitude": "-9.430200", "longitude": "160.020300"},
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["verified_by_user_id"] is None
    assert updated.json()["verified_at"] is None

    with SessionLocal() as db:
        update_event = db.scalar(
            select(AuditLog)
            .where(
                AuditLog.company_id == uuid.UUID(company_id),
                AuditLog.action == "project_location.updated",
                AuditLog.entity_id == location_id,
            )
            .order_by(AuditLog.created_at.desc())
            .limit(1)
        )
        assert update_event is not None
        assert update_event.details["changes"]["latitude"] == {
            "from": "-9.430100",
            "to": "-9.430200",
        }

    verified_again = client.post(verify_url, headers=headers)
    assert verified_again.status_code == 200, verified_again.text

    project_locations_url = (
        f"/api/v1/companies/{company_id}/projects/{project_id}/locations"
    )
    assignment = client.post(
        project_locations_url,
        headers=headers,
        json={
            "location_id": location_id,
            "relationship_type": "main_work_site",
            "start_date": today.isoformat(),
            "notes": "Primary work area",
        },
    )
    assert assignment.status_code == 201, assignment.text
    assert assignment.json()["location"]["id"] == location_id
    assert assignment.json()["location"]["latitude"] == "-9.430200"

    duplicate = client.post(
        project_locations_url,
        headers=headers,
        json={
            "location_id": location_id,
            "relationship_type": "main_work_site",
            "start_date": (today + timedelta(days=1)).isoformat(),
        },
    )
    assert duplicate.status_code == 409

    second_project = client.post(
        f"/api/v1/companies/{company_id}/projects",
        headers=headers,
        json={"code": f"LOC2-{suffix}", "name": "Second Location Test Project"},
    )
    assert second_project.status_code == 201, second_project.text
    second_assignment = client.post(
        f"/api/v1/companies/{company_id}/projects/{second_project.json()['id']}/locations",
        headers=headers,
        json={
            "location_id": location_id,
            "relationship_type": "supporting_facility",
            "start_date": today.isoformat(),
        },
    )
    assert second_assignment.status_code == 201, second_assignment.text

    ended = client.post(
        f"{project_locations_url}/{assignment.json()['id']}/end",
        headers=headers,
        json={"end_date": today.isoformat()},
    )
    assert ended.status_code == 200, ended.text
    assert ended.json()["end_date"] == today.isoformat()

    history = client.get(
        project_locations_url,
        headers=headers,
        params={"include_history": True},
    )
    assert history.status_code == 200
    assert len(history.json()) == 1
    assert history.json()[0]["end_date"] == today.isoformat()

def test_project_camp_and_department_relationships_are_dated_and_controlled(api_context):
    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    today = date.today()
    yesterday = today - timedelta(days=1)
    suffix = uuid.uuid4().hex[:10].upper()

    project = client.post(
        f"/api/v1/companies/{company_id}/projects",
        headers=headers,
        json={"code": f"LINK-{suffix}", "name": "Camp and Department Links"},
    )
    assert project.status_code == 201, project.text
    project_id = project.json()["id"]
    base = f"/api/v1/companies/{company_id}/projects/{project_id}"

    sites = []
    for code, name in [
        (f"CAMP1-{suffix}", "Primary Camp"),
        (f"CAMP2-{suffix}", "Supporting Camp"),
        (f"CAMP3-{suffix}", "Other Camp"),
    ]:
        response = client.post(
            f"/api/v1/companies/{company_id}/sites",
            headers=headers,
            json={"code": code, "name": name},
        )
        assert response.status_code == 201, response.text
        sites.append(response.json())

    departments = []
    for code, name in [
        (f"DEPT1-{suffix}", "Responsible Department"),
        (f"DEPT2-{suffix}", "Supporting Department"),
        (f"DEPT3-{suffix}", "Other Department"),
    ]:
        response = client.post(
            f"/api/v1/companies/{company_id}/departments",
            headers=headers,
            json={"code": code, "name": name},
        )
        assert response.status_code == 201, response.text
        departments.append(response.json())

    primary_camp = client.post(
        f"{base}/sites",
        headers=headers,
        json={
            "site_id": sites[0]["id"],
            "relationship_type": "primary",
            "start_date": yesterday.isoformat(),
        },
    )
    assert primary_camp.status_code == 201, primary_camp.text

    supporting_camp = client.post(
        f"{base}/sites",
        headers=headers,
        json={
            "site_id": sites[1]["id"],
            "relationship_type": "supporting",
            "start_date": today.isoformat(),
        },
    )
    assert supporting_camp.status_code == 201, supporting_camp.text

    second_primary = client.post(
        f"{base}/sites",
        headers=headers,
        json={
            "site_id": sites[2]["id"],
            "relationship_type": "primary",
            "start_date": today.isoformat(),
        },
    )
    assert second_primary.status_code == 201, second_primary.text

    duplicate_primary_same_camp = client.post(
        f"{base}/sites",
        headers=headers,
        json={
            "site_id": sites[0]["id"],
            "relationship_type": "primary",
            "start_date": today.isoformat(),
        },
    )
    assert duplicate_primary_same_camp.status_code == 409

    camp_list = client.get(f"{base}/sites", headers=headers)
    assert camp_list.status_code == 200
    assert len(camp_list.json()) == 3
    assert {item["relationship_type"] for item in camp_list.json()} == {
        "primary", "supporting"
    }

    blocked_site_deactivation = client.patch(
        f"/api/v1/companies/{company_id}/sites/{sites[0]['id']}",
        headers=headers,
        json={"is_active": False},
    )
    assert blocked_site_deactivation.status_code == 409

    ended_primary_camp = client.post(
        f"{base}/sites/{primary_camp.json()['id']}/end",
        headers=headers,
        json={"end_date": yesterday.isoformat()},
    )
    assert ended_primary_camp.status_code == 200, ended_primary_camp.text

    deactivated_site = client.patch(
        f"/api/v1/companies/{company_id}/sites/{sites[0]['id']}",
        headers=headers,
        json={"is_active": False},
    )
    assert deactivated_site.status_code == 200, deactivated_site.text

    responsible_department = client.post(
        f"{base}/departments",
        headers=headers,
        json={
            "department_id": departments[0]["id"],
            "relationship_type": "responsible",
            "start_date": yesterday.isoformat(),
        },
    )
    assert responsible_department.status_code == 201, responsible_department.text

    supporting_department = client.post(
        f"{base}/departments",
        headers=headers,
        json={
            "department_id": departments[1]["id"],
            "relationship_type": "supporting",
            "start_date": today.isoformat(),
        },
    )
    assert supporting_department.status_code == 201, supporting_department.text

    second_responsible = client.post(
        f"{base}/departments",
        headers=headers,
        json={
            "department_id": departments[2]["id"],
            "relationship_type": "responsible",
            "start_date": today.isoformat(),
        },
    )
    assert second_responsible.status_code == 201, second_responsible.text

    duplicate_responsible_same_department = client.post(
        f"{base}/departments",
        headers=headers,
        json={
            "department_id": departments[0]["id"],
            "relationship_type": "responsible",
            "start_date": today.isoformat(),
        },
    )
    assert duplicate_responsible_same_department.status_code == 409

    department_list = client.get(f"{base}/departments", headers=headers)
    assert department_list.status_code == 200
    assert len(department_list.json()) == 3

    blocked_department_deactivation = client.patch(
        f"/api/v1/companies/{company_id}/departments/{departments[0]['id']}",
        headers=headers,
        json={"is_active": False},
    )
    assert blocked_department_deactivation.status_code == 409

    ended_responsible_department = client.post(
        f"{base}/departments/{responsible_department.json()['id']}/end",
        headers=headers,
        json={"end_date": yesterday.isoformat()},
    )
    assert ended_responsible_department.status_code == 200, ended_responsible_department.text

    deactivated_department = client.patch(
        f"/api/v1/companies/{company_id}/departments/{departments[0]['id']}",
        headers=headers,
        json={"is_active": False},
    )
    assert deactivated_department.status_code == 200, deactivated_department.text

    with SessionLocal() as db:
        site_assignment_ids = [
            uuid.UUID(primary_camp.json()["id"]),
            uuid.UUID(supporting_camp.json()["id"]),
            uuid.UUID(second_primary.json()["id"]),
        ]
        department_assignment_ids = [
            uuid.UUID(responsible_department.json()["id"]),
            uuid.UUID(supporting_department.json()["id"]),
            uuid.UUID(second_responsible.json()["id"]),
        ]
        site_events = db.scalars(
            select(SyncOutboxEvent)
            .where(
                SyncOutboxEvent.company_id == uuid.UUID(company_id),
                SyncOutboxEvent.entity_type == "project_site_assignment",
                SyncOutboxEvent.entity_id.in_(site_assignment_ids),
            )
            .order_by(SyncOutboxEvent.company_revision)
        ).all()
        department_events = db.scalars(
            select(SyncOutboxEvent)
            .where(
                SyncOutboxEvent.company_id == uuid.UUID(company_id),
                SyncOutboxEvent.entity_type == "project_department_assignment",
                SyncOutboxEvent.entity_id.in_(department_assignment_ids),
            )
            .order_by(SyncOutboxEvent.company_revision)
        ).all()

    assert len(site_events) == 4
    site_event_map = {
        (str(event.entity_id), event.operation_type): event.payload
        for event in site_events
    }
    assert site_event_map[(primary_camp.json()["id"], "create")] == {
        "id": primary_camp.json()["id"],
        "company_id": company_id,
        "project_id": project_id,
        "site_id": sites[0]["id"],
        "relationship_type": "primary",
        "start_date": yesterday.isoformat(),
        "end_date": None,
    }
    assert site_event_map[(primary_camp.json()["id"], "update")] == {
        "end_date": yesterday.isoformat()
    }
    assert site_event_map[(supporting_camp.json()["id"], "create")]["site_id"] == sites[1]["id"]
    assert site_event_map[(second_primary.json()["id"], "create")]["site_id"] == sites[2]["id"]
    assert len(department_events) == 4
    department_event_map = {
        (str(event.entity_id), event.operation_type): event.payload
        for event in department_events
    }
    assert department_event_map[(responsible_department.json()["id"], "create")] == {
        "id": responsible_department.json()["id"],
        "company_id": company_id,
        "project_id": project_id,
        "department_id": departments[0]["id"],
        "relationship_type": "responsible",
        "start_date": yesterday.isoformat(),
        "end_date": None,
    }
    assert department_event_map[(responsible_department.json()["id"], "update")] == {
        "end_date": yesterday.isoformat()
    }
    assert department_event_map[(supporting_department.json()["id"], "create")]["department_id"] == departments[1]["id"]
    assert department_event_map[(second_responsible.json()["id"], "create")]["department_id"] == departments[2]["id"]
    assert all(event.actor_user_id is not None for event in site_events + department_events)
    assert all("notes" not in event.payload for event in site_events + department_events)

    camp_history = client.get(
        f"{base}/sites",
        headers=headers,
        params={"include_history": True},
    )
    assert camp_history.status_code == 200
    assert any(item["end_date"] == yesterday.isoformat() for item in camp_history.json())


def test_project_team_handover_is_atomic_audited_and_acknowledged(api_context):
    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    today = date.today()
    tomorrow = today + timedelta(days=1)
    suffix = uuid.uuid4().hex[:10].upper()

    project = client.post(
        f"/api/v1/companies/{company_id}/projects",
        headers=headers,
        json={"code": f"HAND-{suffix}", "name": "Project Handover Test"},
    )
    assert project.status_code == 201, project.text
    project_id = project.json()["id"]

    with SessionLocal() as db:
        outgoing_employee = Employee(
            company_id=uuid.UUID(company_id),
            employee_number=f"HO-{suffix}-1",
            first_name="Outgoing",
            last_name="Leader",
            is_active=True,
        )
        incoming_employee = Employee(
            company_id=uuid.UUID(company_id),
            employee_number=f"HO-{suffix}-2",
            first_name="Incoming",
            last_name="Leader",
            is_active=True,
        )
        db.add_all([outgoing_employee, incoming_employee])
        db.commit()
        outgoing_employee_id = str(outgoing_employee.id)
        incoming_employee_id = str(incoming_employee.id)

    base = f"/api/v1/companies/{company_id}/projects/{project_id}"
    appointment_url = f"{base}/team-appointments"
    outgoing = client.post(
        appointment_url,
        headers=headers,
        json={
            "employee_id": outgoing_employee_id,
            "responsibility": "team_leader",
            "start_date": today.isoformat(),
        },
    )
    assert outgoing.status_code == 201, outgoing.text

    started = client.post(
        f"{base}/status",
        headers=headers,
        json={"new_status": "in_progress", "reason": "Project authorised to start"},
    )
    assert started.status_code == 201, started.text

    handover_url = f"{base}/handovers/team-appointments/{outgoing.json()['id']}"
    created = client.post(
        handover_url,
        headers=headers,
        json={
            "incoming_employee_id": incoming_employee_id,
            "handover_date": today.isoformat(),
            "handover_summary": "Transfer of project leadership and current work position.",
            "current_stage_and_progress": "Initial site preparation underway.",
            "outstanding_work": "Complete the access drainage.",
            "workforce_and_requirements": "Review next week's crew requirements.",
            "machinery_status": "Excavator operational.",
            "materials_and_purchases": "Culvert materials partly delivered.",
            "open_instructions": "Confirm the revised site access route.",
            "delays_and_problems": "Recent rain delayed earthworks.",
            "safety_concerns": "Maintain the temporary exclusion zone.",
            "supporting_record_references": "See current project reports and safety records.",
        },
    )
    assert created.status_code == 201, created.text
    handover = created.json()
    assert handover["status"] == "awaiting_acknowledgement"
    assert handover["outgoing_employee_id"] == outgoing_employee_id
    assert handover["incoming_employee_id"] == incoming_employee_id

    appointments_today = client.get(
        appointment_url, headers=headers, params={"as_of": today.isoformat()}
    )
    appointments_tomorrow = client.get(
        appointment_url, headers=headers, params={"as_of": tomorrow.isoformat()}
    )
    assert appointments_today.status_code == 200
    assert [item["employee_id"] for item in appointments_today.json()] == [
        outgoing_employee_id
    ]
    assert appointments_tomorrow.status_code == 200
    assert [item["employee_id"] for item in appointments_tomorrow.json()] == [
        incoming_employee_id
    ]

    acknowledge_url = f"{base}/handovers/{handover['id']}/acknowledge"
    incoming_ack = client.post(
        acknowledge_url,
        headers=headers,
        json={
            "person": "incoming",
            "acknowledgement_note": "Incoming Team Leader reviewed and accepted the handover.",
        },
    )
    assert incoming_ack.status_code == 200, incoming_ack.text
    assert incoming_ack.json()["status"] == "awaiting_acknowledgement"

    outgoing_ack = client.post(
        acknowledge_url,
        headers=headers,
        json={
            "person": "outgoing",
            "acknowledgement_note": "Outgoing Team Leader confirmed the information handed over.",
        },
    )
    assert outgoing_ack.status_code == 200, outgoing_ack.text
    assert outgoing_ack.json()["status"] == "completed"
    assert outgoing_ack.json()["incoming_acknowledged_by_user_id"] == api_context["user_id"]
    assert outgoing_ack.json()["outgoing_acknowledged_by_user_id"] == api_context["user_id"]

    handovers = client.get(f"{base}/handovers", headers=headers)
    assert handovers.status_code == 200
    assert len(handovers.json()) == 1
    assert handovers.json()[0]["id"] == handover["id"]


def test_project_team_handover_records_unavailable_outgoing_person(api_context):
    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    today = date.today()
    suffix = uuid.uuid4().hex[:10].upper()

    project = client.post(
        f"/api/v1/companies/{company_id}/projects",
        headers=headers,
        json={"code": f"HOVR-{suffix}", "name": "Unavailable Outgoing Test"},
    )
    assert project.status_code == 201, project.text
    project_id = project.json()["id"]

    with SessionLocal() as db:
        outgoing_employee = Employee(
            company_id=uuid.UUID(company_id),
            employee_number=f"HOVR-{suffix}-1",
            first_name="Former",
            last_name="Employee",
            is_active=True,
        )
        incoming_employee = Employee(
            company_id=uuid.UUID(company_id),
            employee_number=f"HOVR-{suffix}-2",
            first_name="Replacement",
            last_name="Employee",
            is_active=True,
        )
        db.add_all([outgoing_employee, incoming_employee])
        db.commit()
        outgoing_employee_id = str(outgoing_employee.id)
        incoming_employee_id = str(incoming_employee.id)

    base = f"/api/v1/companies/{company_id}/projects/{project_id}"
    appointment = client.post(
        f"{base}/team-appointments",
        headers=headers,
        json={
            "employee_id": outgoing_employee_id,
            "responsibility": "team_clerk",
            "start_date": today.isoformat(),
        },
    )
    assert appointment.status_code == 201, appointment.text
    with SessionLocal() as db:
        outgoing_employee = db.get(Employee, uuid.UUID(outgoing_employee_id))
        outgoing_employee.is_active = False
        db.commit()

    handover_url = f"{base}/handovers/team-appointments/{appointment.json()['id']}"
    missing_reason = client.post(
        handover_url,
        headers=headers,
        json={
            "incoming_employee_id": incoming_employee_id,
            "handover_date": today.isoformat(),
            "handover_summary": "Administrative duties transferred.",
        },
    )
    assert missing_reason.status_code == 409

    created = client.post(
        handover_url,
        headers=headers,
        json={
            "incoming_employee_id": incoming_employee_id,
            "handover_date": today.isoformat(),
            "handover_summary": "Administrative duties transferred.",
            "outgoing_unavailable_reason": "Outgoing employee has left employment and cannot acknowledge.",
        },
    )
    assert created.status_code == 201, created.text
    assert created.json()["status"] == "awaiting_acknowledgement"

    acknowledged = client.post(
        f"{base}/handovers/{created.json()['id']}/acknowledge",
        headers=headers,
        json={"person": "incoming", "acknowledgement_note": "Incoming clerk accepted the handover."},
    )
    assert acknowledged.status_code == 200, acknowledged.text
    assert acknowledged.json()["status"] == "management_override"
    assert acknowledged.json()["outgoing_acknowledged_at"] is None


def test_project_priority_is_management_controlled_and_historic(api_context):
    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    suffix = uuid.uuid4().hex[:10].upper()

    created = client.post(
        f"/api/v1/companies/{company_id}/projects",
        headers=headers,
        json={
            "code": f"PRIO-{suffix}",
            "name": "Priority History Test",
            "priority": "high",
        },
    )
    assert created.status_code == 201, created.text
    project_id = created.json()["id"]
    assert created.json()["priority"] == "high"

    base = f"/api/v1/companies/{company_id}/projects/{project_id}"
    history_url = f"{base}/priority-history"
    initial_history = client.get(history_url, headers=headers)
    assert initial_history.status_code == 200
    assert len(initial_history.json()) == 1
    assert initial_history.json()[0]["previous_priority"] is None
    assert initial_history.json()[0]["new_priority"] == "high"
    assert initial_history.json()[0]["changed_by_user_id"] == api_context["user_id"]

    changed = client.post(
        f"{base}/priority",
        headers=headers,
        json={
            "new_priority": "low",
            "reason": "Reduce priority while another project requires urgent resources.",
        },
    )
    assert changed.status_code == 201, changed.text
    assert changed.json()["previous_priority"] == "high"
    assert changed.json()["new_priority"] == "low"
    assert changed.json()["changed_by_user_id"] == api_context["user_id"]

    unchanged = client.post(
        f"{base}/priority",
        headers=headers,
        json={"new_priority": "low", "reason": "No actual change"},
    )
    assert unchanged.status_code == 409

    bypass_attempt = client.patch(
        base,
        headers=headers,
        json={"priority": "high"},
    )
    assert bypass_attempt.status_code == 422

    history = client.get(history_url, headers=headers)
    assert history.status_code == 200
    assert [item["new_priority"] for item in history.json()] == ["high", "low"]

    project_detail = client.get(base, headers=headers)
    assert project_detail.status_code == 200
    assert project_detail.json()["priority"] == "low"


def test_project_management_decisions_are_append_only_and_audited(api_context):
    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    suffix = uuid.uuid4().hex[:10].upper()

    created = client.post(
        f"/api/v1/companies/{company_id}/projects",
        headers=headers,
        json={"code": f"DEC-{suffix}", "name": "Management Decision Test"},
    )
    assert created.status_code == 201, created.text
    project_id = created.json()["id"]
    with SessionLocal() as db:
        related_priority_record_id = db.scalar(
            select(ProjectPriorityHistory.id).where(
                ProjectPriorityHistory.company_id == uuid.UUID(company_id),
                ProjectPriorityHistory.project_id == uuid.UUID(project_id),
            )
        )

    base = f"/api/v1/companies/{company_id}/projects/{project_id}/decisions"
    decision = client.post(
        base,
        headers=headers,
        json={
            "decision_category": "scope",
            "matter_considered": "Whether to extend the project access road.",
            "decision_outcome": "Approve the additional access-road section.",
            "reason": "The revised site layout requires reliable vehicle access.",
            "effective_at": datetime.now(timezone.utc).isoformat(),
            "related_record_type": "project_priority_history",
            "related_record_id": str(related_priority_record_id),
            "supporting_record_references": "Management meeting notes, 29 November.",
        },
    )
    assert decision.status_code == 201, decision.text
    record = decision.json()
    assert record["decision_category"] == "scope"
    assert record["decision_maker_user_id"] == api_context["user_id"]
    assert record["related_record_type"] == "project_priority_history"

    listed = client.get(base, headers=headers)
    assert listed.status_code == 200
    assert len(listed.json()) == 1
    assert listed.json()[0]["id"] == record["id"]

    invalid_reference = client.post(
        base,
        headers=headers,
        json={
            "decision_category": "other",
            "matter_considered": "A reference without its record identifier.",
            "decision_outcome": "Do not accept incomplete references.",
            "reason": "Validation test.",
            "related_record_type": "project_status_history",
        },
    )
    assert invalid_reference.status_code == 422


def test_operational_plan_revisions_preserve_proposals_and_management_decisions(api_context):
    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    today = date.today()
    future = today + timedelta(days=30)
    suffix = uuid.uuid4().hex[:10].upper()

    project = client.post(
        f"/api/v1/companies/{company_id}/projects",
        headers=headers,
        json={"code": f"PLAN-{suffix}", "name": "Operational Plan Revision Test"},
    )
    assert project.status_code == 201, project.text
    project_id = project.json()["id"]

    with SessionLocal() as db:
        employee = Employee(
            company_id=uuid.UUID(company_id),
            employee_number=f"PLAN-{suffix}-TL",
            first_name="Plan",
            last_name="Leader",
            is_active=True,
        )
        db.add(employee)
        support_employee = Employee(
            company_id=uuid.UUID(company_id),
            employee_number=f"PLAN-{suffix}-SUP",
            first_name="Support",
            last_name="Worker",
            is_active=True,
        )
        db.add(support_employee)
        position = Position(
            company_id=uuid.UUID(company_id),
            code=f"TRD-{suffix}",
            name="Task Read Test Position",
            is_active=True,
        )
        db.add(position)
        db.commit()
        employee_id = str(employee.id)
        support_employee_id = str(support_employee.id)
        position_id = str(position.id)

    base = f"/api/v1/companies/{company_id}/projects/{project_id}"

    location = client.post(
        f"/api/v1/companies/{company_id}/project-locations",
        headers=headers,
        json={
            "code": f"PL-{suffix}",
            "name": "Plan Test Work Area",
            "latitude": -9.430000,
            "longitude": 159.950000,
        },
    )
    assert location.status_code == 201, location.text
    location_id = location.json()["id"]

    assignment = client.post(
        f"{base}/locations",
        headers=headers,
        json={
            "location_id": location_id,
            "relationship_type": "main_work_site",
            "start_date": today.isoformat(),
        },
    )
    assert assignment.status_code == 201, assignment.text

    leader = client.post(
        f"{base}/team-appointments",
        headers=headers,
        json={
            "employee_id": employee_id,
            "responsibility": "team_leader",
            "start_date": today.isoformat(),
        },
    )
    assert leader.status_code == 201, leader.text

    plans_url = f"{base}/operational-plans"
    created = client.post(
        plans_url,
        headers=headers,
        json={
            "code": f"OP-{suffix}",
            "title": "Initial field preparation plan",
            "description": "Prepare the initial work area and access.",
            "objective": "Make the work area safe and ready.",
            "project_location_id": location_id,
            "responsible_team_leader_appointment_id": leader.json()["id"],
            "planned_start_date": today.isoformat(),
            "planned_completion_date": future.isoformat(),
            "estimated_duration_hours": "120.00",
            "priority": "high",
            "revision_reason": "Initial operational plan.",
        },
    )
    assert created.status_code == 201, created.text
    plan_id = created.json()["id"]

    revisions_url = f"{plans_url}/{plan_id}/revisions"
    revisions = client.get(revisions_url, headers=headers)
    assert revisions.status_code == 200
    assert len(revisions.json()) == 1
    first = revisions.json()[0]
    assert first["revision_number"] == 1
    assert first["status"] == "draft"
    assert first["priority"] == "high"
    assert first["project_location_id"] == location_id
    assert first["responsible_team_leader_appointment_id"] == leader.json()["id"]

    structure_url = f"{revisions_url}/{first['id']}"
    stage = client.post(
        f"{structure_url}/stages",
        headers=headers,
        json={
            "stage_code": "ST-01",
            "name": "Site preparation",
            "description": "Prepare the access and initial work area.",
            "sequence_no": 1,
            "planned_start_date": today.isoformat(),
            "planned_completion_date": future.isoformat(),
            "completion_conditions": "Access and work area are ready for the next stage.",
        },
    )
    assert stage.status_code == 201, stage.text
    stage_id = stage.json()["id"]

    activity = client.post(
        f"{structure_url}/activities",
        headers=headers,
        json={
            "activity_code": "ACT-01",
            "stage_id": stage_id,
            "title": "Clear and prepare the access area",
            "expected_outcome": "Safe and usable access to the work area.",
            "sequence_no": 1,
            "planned_start_date": today.isoformat(),
            "planned_completion_date": future.isoformat(),
            "completion_criteria": "Access route inspected and accepted.",
        },
    )
    assert activity.status_code == 201, activity.text
    activity_id = activity.json()["id"]

    milestone = client.post(
        f"{structure_url}/milestones",
        headers=headers,
        json={
            "milestone_code": "MS-01",
            "activity_id": activity_id,
            "title": "Access route ready",
            "sequence_no": 1,
            "planned_date": (today + timedelta(days=15)).isoformat(),
            "completion_evidence_requirements": "Inspection record and photographs.",
        },
    )
    assert milestone.status_code == 201, milestone.text
    assert milestone.json()["stage_id"] == stage_id

    blocked_stage_move = client.patch(
        f"{structure_url}/activities/{activity_id}",
        headers=headers,
        json={"stage_id": None},
    )
    assert blocked_stage_move.status_code == 409

    stages = client.get(f"{structure_url}/stages", headers=headers)
    activities = client.get(f"{structure_url}/activities", headers=headers)
    milestones = client.get(f"{structure_url}/milestones", headers=headers)
    assert len(stages.json()) == 1
    assert len(activities.json()) == 1
    assert len(milestones.json()) == 1

    invalid_stage_sequence = client.patch(
        f"{structure_url}/stages/{stage_id}",
        headers=headers,
        json={"sequence_no": None},
    )
    assert invalid_stage_sequence.status_code == 422

    protected_stage_delete = client.delete(
        f"{structure_url}/stages/{stage_id}",
        headers=headers,
    )
    assert protected_stage_delete.status_code == 409
    protected_activity_delete = client.delete(
        f"{structure_url}/activities/{activity_id}",
        headers=headers,
    )
    assert protected_activity_delete.status_code == 409

    updated = client.patch(
        f"{revisions_url}/{first['id']}",
        headers=headers,
        json={"title": "Revised field preparation plan"},
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["title"] == "Revised field preparation plan"

    submitted = client.post(
        f"{revisions_url}/{first['id']}/submit",
        headers=headers,
    )
    assert submitted.status_code == 200, submitted.text
    assert submitted.json()["status"] == "proposed"

    locked_structure = client.post(
        f"{structure_url}/stages",
        headers=headers,
        json={
            "stage_code": "ST-02",
            "name": "Late draft change",
            "sequence_no": 2,
        },
    )
    assert locked_structure.status_code == 409

    premature_revision = client.post(
        revisions_url,
        headers=headers,
        json={
            "title": "Another draft",
            "revision_reason": "Must wait for the current proposal decision.",
        },
    )
    assert premature_revision.status_code == 409

    approved = client.post(
        f"{revisions_url}/{first['id']}/decision",
        headers=headers,
        json={
            "decision": "approve",
            "reason": "Management approves the initial operational plan.",
        },
    )
    assert approved.status_code == 200, approved.text
    assert approved.json()["status"] == "approved"
    assert approved.json()["decision_by_user_id"] == api_context["user_id"]

    tasks_url = f"{base}/tasks"
    task = client.post(
        tasks_url,
        headers=headers,
        json={
            "task_code": "TASK-01",
            "title": "Prepare and inspect the access route",
            "description": "Complete the initial access preparation.",
            "expected_outcome": "A safe and usable access route.",
            "category_code": "site_preparation",
            "priority": "high",
            "plan_revision_id": first["id"],
            "stage_id": stage_id,
            "activity_id": activity_id,
            "project_location_id": location_id,
            "planned_start_date": today.isoformat(),
            "target_completion_date": future.isoformat(),
            "expected_duration_hours": "8.00",
            "completion_criteria": "The Team Leader inspects and accepts the route.",
            "acknowledgement_required": True,
        },
    )
    assert task.status_code == 201, task.text
    task_id = task.json()["id"]
    assert task.json()["status"] == "proposed"
    assert task.json()["stage_id"] == stage_id
    assert task.json()["activity_id"] == activity_id
    assert task.json()["category_code"] == "SITE_PREPARATION"

    contributor = client.post(
        f"{tasks_url}/{task_id}/contributors",
        headers=headers,
        json={
            "employee_id": support_employee_id,
            "contribution_role": "Supporting worker",
            "notes": "Assists with preparation and inspection.",
        },
    )
    assert contributor.status_code == 201, contributor.text
    contributor_id = contributor.json()["id"]

    duplicate_contributor = client.post(
        f"{tasks_url}/{task_id}/contributors",
        headers=headers,
        json={"employee_id": support_employee_id},
    )
    assert duplicate_contributor.status_code == 409

    contributor_list = client.get(
        f"{tasks_url}/{task_id}/contributors",
        headers=headers,
    )
    assert len(contributor_list.json()) == 1
    assert contributor_list.json()[0]["employee_id"] == support_employee_id

    proposed_update = client.patch(
        f"{tasks_url}/{task_id}",
        headers=headers,
        json={"description": "Updated before management approval."},
    )
    assert proposed_update.status_code == 200

    task_approved = client.post(
        f"{tasks_url}/{task_id}/decision",
        headers=headers,
        json={
            "decision": "approve",
            "reason": "The task is consistent with the approved operational plan.",
        },
    )
    assert task_approved.status_code == 200, task_approved.text
    assert task_approved.json()["status"] == "approved"

    routine_task = client.post(
        tasks_url,
        headers=headers,
        json={
            "task_code": "TASK-02",
            "title": "Routine site inspection",
            "category_code": "inspection",
            "approval_required": False,
            "verification_required": False,
        },
    )
    assert routine_task.status_code == 201, routine_task.text
    assert routine_task.json()["status"] == "approved"
    assert routine_task.json()["approval_required"] is False
    routine_task_id = routine_task.json()["id"]

    dependency = client.post(
        f"{tasks_url}/{task_id}/dependencies",
        headers=headers,
        json={
            "prerequisite_task_id": routine_task_id,
            "relationship_type": "finish_to_start",
            "lag_days": 1,
            "reason": "The inspection must be completed before the access preparation task proceeds.",
        },
    )
    assert dependency.status_code == 201, dependency.text
    dependency_id = dependency.json()["id"]
    assert dependency.json()["direction"] == "predecessor"

    dependencies = client.get(
        f"{tasks_url}/{task_id}/dependencies",
        headers=headers,
    )
    assert len(dependencies.json()) == 1
    assert dependencies.json()[0]["prerequisite_task_id"] == routine_task_id

    circular_dependency = client.post(
        f"{tasks_url}/{routine_task_id}/dependencies",
        headers=headers,
        json={
            "prerequisite_task_id": task_id,
            "relationship_type": "finish_to_start",
            "reason": "This would create a cycle.",
        },
    )
    assert circular_dependency.status_code == 409

    ended_dependency = client.post(
        f"{tasks_url}/{task_id}/dependencies/{dependency_id}/end",
        headers=headers,
        json={"reason": "The work sequence was revised before either task was assigned."},
    )
    assert ended_dependency.status_code == 200, ended_dependency.text
    assert ended_dependency.json()["is_active"] is False

    active_dependency = client.post(
        f"{tasks_url}/{task_id}/dependencies",
        headers=headers,
        json={
            "prerequisite_task_id": routine_task_id,
            "relationship_type": "finish_to_start",
            "lag_days": 0,
            "reason": "The routine inspection must be completed before the main task starts.",
        },
    )
    assert active_dependency.status_code == 201, active_dependency.text
    active_dependency_id = active_dependency.json()["id"]

    contributor_owner_conflict = client.post(
        f"{tasks_url}/{task_id}/assign",
        headers=headers,
        json={
            "employee_id": support_employee_id,
            "reason": "Must not make a contributor the owner while their contributor record is active.",
        },
    )
    assert contributor_owner_conflict.status_code == 409

    ended_contributor = client.post(
        f"{tasks_url}/{task_id}/contributors/{contributor_id}/end",
        headers=headers,
        json={"reason": "Supporting work is complete before task ownership is assigned."},
    )
    assert ended_contributor.status_code == 200, ended_contributor.text
    assert ended_contributor.json()["ended_at"] is not None

    with SessionLocal() as db:
        contributor_events = db.scalars(
            select(SyncOutboxEvent).where(
                SyncOutboxEvent.entity_type == "task_contributor",
                SyncOutboxEvent.entity_id == uuid.UUID(contributor_id),
            ).order_by(SyncOutboxEvent.company_revision)
        ).all()
        assert [event.operation_type for event in contributor_events] == ["create", "update"]
        assert contributor_events[0].payload == {
            "project_id": project_id,
            "task_id": task_id,
            "added_at": contributor_events[0].payload["added_at"],
        }
        assert contributor_events[1].payload["ended_at"] is not None
        for event in contributor_events:
            assert "notes" not in event.payload
            assert "contribution_role" not in event.payload
            assert "end_reason" not in event.payload
            assert "added_by_user_id" not in event.payload
            assert "ended_by_user_id" not in event.payload

    assigned = client.post(
        f"{tasks_url}/{task_id}/assign",
        headers=headers,
        json={
            "employee_id": employee_id,
            "reason": "Assign the project Team Leader as the accountable task owner.",
        },
    )
    assert assigned.status_code == 200, assigned.text
    assert assigned.json()["status"] == "assigned"
    assert assigned.json()["responsible_employee_id"] == employee_id

    premature_start = client.post(
        f"{tasks_url}/{task_id}/status",
        headers=headers,
        json={"new_status": "in_progress", "reason": "Must wait for acknowledgement."},
    )
    assert premature_start.status_code == 409

    acknowledged = client.post(
        f"{tasks_url}/{task_id}/acknowledge",
        headers=headers,
        json={"note": "Management recorded the employee's acknowledgement."},
    )
    assert acknowledged.status_code == 200, acknowledged.text
    assert acknowledged.json()["status"] == "acknowledged"

    dependency_blocked_start = client.post(
        f"{tasks_url}/{task_id}/status",
        headers=headers,
        json={"new_status": "in_progress", "reason": "The prerequisite inspection is not complete yet."},
    )
    assert dependency_blocked_start.status_code == 409

    routine_assigned = client.post(
        f"{tasks_url}/{routine_task_id}/assign",
        headers=headers,
        json={
            "employee_id": support_employee_id,
            "reason": "Assign the support worker to complete the prerequisite inspection.",
        },
    )
    assert routine_assigned.status_code == 200, routine_assigned.text

    routine_started = client.post(
        f"{tasks_url}/{routine_task_id}/status",
        headers=headers,
        json={"new_status": "in_progress", "reason": "Routine inspection has started."},
    )
    assert routine_started.status_code == 200, routine_started.text

    routine_completion = client.post(
        f"{tasks_url}/{routine_task_id}/completion-reports",
        headers=headers,
        json={
            "reported_by_employee_id": support_employee_id,
            "work_performed": "Completed the routine inspection and confirmed the access route is suitable.",
            "completion_comments": "No outstanding items.",
        },
    )
    assert routine_completion.status_code == 201, routine_completion.text
    assert routine_completion.json()["status"] == "not_required"
    assert routine_completion.json()["verification_required"] is False

    unnecessary_verification = client.post(
        f"{tasks_url}/{routine_task_id}/completion-reports/{routine_completion.json()['id']}/decision",
        headers=headers,
        json={"decision": "verify", "reason": "No independent verification was required."},
    )
    assert unnecessary_verification.status_code == 409

    started = client.post(
        f"{tasks_url}/{task_id}/status",
        headers=headers,
        json={"new_status": "in_progress", "reason": "Work has started."},
    )
    assert started.status_code == 200, started.text
    assert started.json()["status"] == "in_progress"
    assert started.json()["actual_start_at"] is not None

    blocked = client.post(
        f"{tasks_url}/{task_id}/status",
        headers=headers,
        json={"new_status": "blocked", "reason": "Heavy rain has made the access route unsafe."},
    )
    assert blocked.status_code == 200, blocked.text
    assert blocked.json()["status"] == "blocked"

    resumed = client.post(
        f"{tasks_url}/{task_id}/status",
        headers=headers,
        json={"new_status": "in_progress", "reason": "Weather cleared and access is safe again."},
    )
    assert resumed.status_code == 200, resumed.text
    assert resumed.json()["status"] == "in_progress"

    progress_update = client.post(
        f"{tasks_url}/{task_id}/progress-updates",
        headers=headers,
        json={
            "reported_by_employee_id": employee_id,
            "work_completed": "The access route has been cleared and inspected.",
            "remaining_work": "Final acceptance inspection.",
            "workforce_changes": "One supporting worker assisted.",
            "machinery_used": "Company excavator.",
            "materials_consumed": "Minor gravel placement.",
            "difficulties": "Work paused during heavy rain.",
            "revised_completion_estimate": future.isoformat(),
            "comments": "Work resumed after weather improved.",
        },
    )
    assert progress_update.status_code == 201, progress_update.text
    assert progress_update.json()["update_number"] == 1

    progress_history = client.get(
        f"{tasks_url}/{task_id}/progress-updates",
        headers=headers,
    )
    assert len(progress_history.json()) == 1

    first_completion = client.post(
        f"{tasks_url}/{task_id}/completion-reports",
        headers=headers,
        json={
            "actual_completion_at": datetime.now(timezone.utc).isoformat(),
            "reported_by_employee_id": employee_id,
            "work_performed": "Completed access preparation and carried out the required inspection.",
            "outstanding_items": "Management acceptance inspection remains.",
            "completion_comments": "Work is ready for independent verification.",
            "evidence_summary": "Inspection notes and site photographs recorded.",
        },
    )
    assert first_completion.status_code == 201, first_completion.text
    assert first_completion.json()["report_number"] == 1
    assert first_completion.json()["status"] == "pending_verification"
    assert first_completion.json()["verification_required"] is True

    returned_report = client.post(
        f"{tasks_url}/{task_id}/completion-reports/{first_completion.json()['id']}/decision",
        headers=headers,
        json={
            "decision": "return",
            "reason": "The acceptance inspection requires one additional drainage photograph.",
        },
    )
    assert returned_report.status_code == 200, returned_report.text
    assert returned_report.json()["status"] == "returned"

    after_return = client.get(f"{tasks_url}/{task_id}", headers=headers)
    assert after_return.json()["status"] == "in_progress"
    assert after_return.json()["completed_at"] is None

    second_completion = client.post(
        f"{tasks_url}/{task_id}/completion-reports",
        headers=headers,
        json={
            "actual_completion_at": datetime.now(timezone.utc).isoformat(),
            "reported_by_employee_id": employee_id,
            "work_performed": "Added the requested drainage evidence and reconfirmed the completed work.",
            "completion_comments": "All completion criteria have now been met.",
            "evidence_summary": "Updated inspection notes and drainage photograph.",
        },
    )
    assert second_completion.status_code == 201, second_completion.text
    assert second_completion.json()["report_number"] == 2

    verified_report = client.post(
        f"{tasks_url}/{task_id}/completion-reports/{second_completion.json()['id']}/decision",
        headers=headers,
        json={
            "decision": "verify",
            "reason": "The work and supporting evidence satisfy the completion criteria.",
        },
    )
    assert verified_report.status_code == 200, verified_report.text
    assert verified_report.json()["status"] == "verified"

    final_task = client.get(f"{tasks_url}/{task_id}", headers=headers)
    assert final_task.json()["status"] == "verified"
    assert final_task.json()["completed_at"] is not None
    assert final_task.json()["verified_at"] is not None

    completion_history = client.get(
        f"{tasks_url}/{task_id}/completion-reports",
        headers=headers,
    )
    assert [item["status"] for item in completion_history.json()] == [
        "returned", "verified",
    ]

    task_status_history = client.get(
        f"{tasks_url}/{task_id}/status-history",
        headers=headers,
    )
    assert [item["new_status"] for item in task_status_history.json()] == [
        "proposed", "approved", "assigned", "acknowledged",
        "in_progress", "blocked", "in_progress", "completed",
        "in_progress", "completed", "verified",
    ]
    task_assignment_history = client.get(
        f"{tasks_url}/{task_id}/assignment-history",
        headers=headers,
    )
    assert task_assignment_history.status_code == 200
    assert len(task_assignment_history.json()) == 1
    assert task_assignment_history.json()[0]["new_employee_id"] == employee_id

    assignment_history_id = task_assignment_history.json()[0]["id"]
    with SessionLocal() as db:
        assignment_events = db.scalars(
            select(SyncOutboxEvent).where(
                SyncOutboxEvent.entity_type == "task_assignment_history",
                SyncOutboxEvent.entity_id == uuid.UUID(assignment_history_id),
            )
        ).all()
        assert len(assignment_events) == 1
        assert assignment_events[0].operation_type == "create"
        assert assignment_events[0].payload == {
            "project_id": project_id,
            "task_id": task_id,
            "assigned_at": assignment_events[0].payload["assigned_at"],
        }
        assert "employee_id" not in assignment_events[0].payload
        assert "previous_employee_id" not in assignment_events[0].payload
        assert "new_employee_id" not in assignment_events[0].payload
        assert "reason" not in assignment_events[0].payload
        assert "assigned_by_user_id" not in assignment_events[0].payload

    with SessionLocal() as db:
        task_events = db.scalars(
            select(SyncOutboxEvent)
            .where(
                SyncOutboxEvent.company_id == uuid.UUID(company_id),
                SyncOutboxEvent.entity_type == "task",
                SyncOutboxEvent.entity_id == uuid.UUID(task_id),
            )
            .order_by(SyncOutboxEvent.company_revision)
        ).all()
        assert [event.operation_type for event in task_events] == [
            "create", "update", "update", "update", "update", "update",
            "update", "update", "update", "update", "update", "update",
        ]
        assert task_events[0].payload["status"] == "proposed"
        assert task_events[2].payload["status"] == "approved"
        assert task_events[3].payload["responsible_employee_id"] == employee_id
        assert task_events[4].payload["status"] == "acknowledged"
        assert task_events[-1].payload["status"] == "verified"
        dependency_events = db.scalars(
            select(SyncOutboxEvent)
            .where(
                SyncOutboxEvent.company_id == uuid.UUID(company_id),
                SyncOutboxEvent.entity_type == "task_dependency",
                SyncOutboxEvent.entity_id.in_([
                    uuid.UUID(dependency_id), uuid.UUID(active_dependency_id)
                ]),
            )
            .order_by(SyncOutboxEvent.company_revision)
        ).all()
        assert [event.operation_type for event in dependency_events] == [
            "create", "update", "create"
        ]
        assert dependency_events[0].entity_id == uuid.UUID(dependency_id)
        assert dependency_events[1].entity_id == uuid.UUID(dependency_id)
        assert dependency_events[2].entity_id == uuid.UUID(active_dependency_id)
        assert set(dependency_events[0].payload) == {
            "project_id", "prerequisite_task_id", "dependent_task_id",
            "relationship_type", "lag_days", "is_active", "created_at",
        }
        assert set(dependency_events[1].payload) == {"is_active", "ended_at"}
        assert all(
            "reason" not in event.payload
            and "end_reason" not in event.payload
            and "created_by_user_id" not in event.payload
            and "ended_by_user_id" not in event.payload
            for event in dependency_events
        )

        task_history_rows = db.scalars(
            select(OperationalTaskStatusHistory).where(
                OperationalTaskStatusHistory.company_id == uuid.UUID(company_id),
                OperationalTaskStatusHistory.task_id == uuid.UUID(task_id),
            )
        ).all()
        task_history_events = db.scalars(
            select(SyncOutboxEvent).where(
                SyncOutboxEvent.company_id == uuid.UUID(company_id),
                SyncOutboxEvent.entity_type == "task_status_history",
                SyncOutboxEvent.entity_id.in_([row.id for row in task_history_rows]),
            )
        ).all()
        assert {event.entity_id for event in task_history_events} == {
            row.id for row in task_history_rows
        }
        assert all(
            set(event.payload) == {
                "project_id", "task_id", "previous_status", "new_status", "changed_at"
            }
            and "changed_by_user_id" not in event.payload
            and "reason" not in event.payload
            for event in task_history_events
        )
        forbidden_task_sync_fields = {
            "created_by_user_id", "issuing_authority_user_id",
            "acknowledged_by_user_id", "blocked_by_user_id",
            "suspended_by_user_id", "cancelled_by_user_id", "verified_by_user_id",
            "acknowledgement_note", "blocked_reason", "suspension_reason",
            "cancellation_reason", "reason", "note",
        }
        assert all(
            not (forbidden_task_sync_fields & set(event.payload))
            for event in task_events
        )

    unnecessary_decision = client.post(
        f"{tasks_url}/{routine_task_id}/decision",
        headers=headers,
        json={"decision": "approve", "reason": "Already approved at creation."},
    )
    assert unnecessary_decision.status_code == 409

    second = client.post(
        revisions_url,
        headers=headers,
        json={
            "title": "Updated field preparation plan",
            "description": "Revised work sequence after site review.",
            "objective": "Prepare the work area and access in the revised sequence.",
            "project_location_id": location_id,
            "responsible_team_leader_appointment_id": leader.json()["id"],
            "planned_start_date": today.isoformat(),
            "planned_completion_date": future.isoformat(),
            "estimated_duration_hours": "136.00",
            "priority": "normal",
            "revision_reason": "Adjust the sequence and duration after site review.",
        },
    )
    assert second.status_code == 201, second.text
    assert second.json()["revision_number"] == 2
    assert second.json()["status"] == "draft"

    task_against_draft = client.post(
        tasks_url,
        headers=headers,
        json={
            "task_code": "TASK-03",
            "title": "Premature task",
            "category_code": "GENERAL",
            "plan_revision_id": second.json()["id"],
        },
    )
    assert task_against_draft.status_code == 409

    second_submit = client.post(
        f"{revisions_url}/{second.json()['id']}/submit",
        headers=headers,
    )
    assert second_submit.status_code == 200

    rejected = client.post(
        f"{revisions_url}/{second.json()['id']}/decision",
        headers=headers,
        json={
            "decision": "reject",
            "reason": "The revised duration needs further technical justification.",
        },
    )
    assert rejected.status_code == 200, rejected.text
    assert rejected.json()["status"] == "rejected"

    final_revisions = client.get(revisions_url, headers=headers)
    assert final_revisions.status_code == 200
    assert [item["status"] for item in final_revisions.json()] == [
        "approved",
        "rejected",
    ]


def test_task_workforce_requirements_are_versioned_and_company_safe(api_context):
    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    today = date.today()
    suffix = uuid.uuid4().hex[:10].upper()

    project = client.post(
        f"/api/v1/companies/{company_id}/projects",
        headers=headers,
        json={"code": f"WR-{suffix}", "name": "Workforce Requirement Test"},
    )
    assert project.status_code == 201, project.text
    project_id = project.json()["id"]
    base = f"/api/v1/companies/{company_id}/projects/{project_id}"

    task = client.post(
        f"{base}/tasks",
        headers=headers,
        json={
            "task_code": f"WORK-{suffix}",
            "title": "Prepare rice nursery beds",
            "category_code": "field_preparation",
            "approval_required": False,
            "verification_required": False,
            "planned_start_date": today.isoformat(),
            "target_completion_date": (today + timedelta(days=14)).isoformat(),
        },
    )
    assert task.status_code == 201, task.text
    task_id = task.json()["id"]

    competency = client.post(
        f"/api/v1/companies/{company_id}/competency-definitions",
        headers=headers,
        json={
            "code": f"RICE-NURSERY-{suffix}",
            "name": "Rice nursery preparation",
            "category_code": "AGRONOMY",
            "applicable_activity": "Nursery bed preparation",
        },
    )
    assert competency.status_code == 201, competency.text
    competency_id = competency.json()["id"]

    authorisation = client.post(
        f"/api/v1/companies/{company_id}/authorisation-definitions",
        headers=headers,
        json={
            "code": f"TRACTOR-{suffix}",
            "name": "Tractor operation",
            "scope_type": "equipment_type",
        },
    )
    assert authorisation.status_code == 201, authorisation.text
    authorisation_id = authorisation.json()["id"]

    requirements_url = f"{base}/tasks/{task_id}/workforce-requirements"
    payload = {
        "requirement_code": "NURSERY-TEAM",
        "required_headcount": 4,
        "competency_definition_id": competency_id,
        "required_competency_level": "PRACTICAL",
        "authorisation_definition_id": authorisation_id,
        "required_authorisation_level": "CURRENT",
        "minimum_experience_months": 3,
        "supervision_required": True,
        "required_start_date": today.isoformat(),
        "required_end_date": (today + timedelta(days=7)).isoformat(),
        "estimated_hours_per_person": "16.00",
        "notes": "Four workers with practical nursery preparation experience.",
    }
    created = client.post(requirements_url, headers=headers, json=payload)
    assert created.status_code == 201, created.text
    assert created.json()["version_number"] == 1
    assert created.json()["required_headcount"] == 4
    assert created.json()["competency_definition_id"] == competency_id
    assert created.json()["authorisation_definition_id"] == authorisation_id

    duplicate = client.post(requirements_url, headers=headers, json=payload)
    assert duplicate.status_code == 409

    revised_payload = {
        **payload,
        "required_headcount": 6,
        "estimated_hours_per_person": "20.00",
        "notes": "Increased crew for the revised nursery preparation schedule.",
        "revision_reason": "Management increased the crew after reviewing the revised nursery area.",
    }
    revised = client.post(
        f"{requirements_url}/{created.json()['id']}/revise",
        headers=headers,
        json=revised_payload,
    )
    assert revised.status_code == 201, revised.text
    assert revised.json()["version_number"] == 2
    assert revised.json()["required_headcount"] == 6

    history = client.get(requirements_url, headers=headers)
    assert history.status_code == 200
    assert [item["version_number"] for item in history.json()] == [1, 2]
    assert history.json()[0]["is_current"] is False
    assert history.json()[1]["is_current"] is True
    assert history.json()[0]["superseded_by_user_id"] == api_context["user_id"]
    assert history.json()[0]["supersede_reason"] == revised_payload["revision_reason"]

    current = client.get(
        f"{requirements_url}?include_history=false",
        headers=headers,
    )
    assert current.status_code == 200
    assert len(current.json()) == 1
    assert current.json()[0]["version_number"] == 2

    invalid_dates = {
        **payload,
        "requirement_code": "INVALID-DATES",
        "required_start_date": (today + timedelta(days=20)).isoformat(),
        "required_end_date": (today + timedelta(days=25)).isoformat(),
    }
    invalid = client.post(requirements_url, headers=headers, json=invalid_dates)
    assert invalid.status_code == 422

    ended = client.post(
        f"{requirements_url}/{revised.json()['id']}/end",
        headers=headers,
        json={"reason": "The nursery preparation requirement has been withdrawn."},
    )
    assert ended.status_code == 200, ended.text
    assert ended.json()["is_current"] is False
    assert ended.json()["supersede_reason"] == "The nursery preparation requirement has been withdrawn."

    no_current = client.get(
        f"{requirements_url}?include_history=false",
        headers=headers,
    )
    assert no_current.status_code == 200
    assert no_current.json() == []

    # The outbox records version lifecycle markers, never the private
    # catalogue references, free-text notes/reasons or actor identifiers.
    with SessionLocal() as db:
        events = db.scalars(
            select(SyncOutboxEvent)
            .where(
                SyncOutboxEvent.entity_type == "task_workforce_requirement",
                SyncOutboxEvent.entity_id.in_([
                    uuid.UUID(created.json()["id"]), uuid.UUID(revised.json()["id"])
                ]),
            )
            .order_by(SyncOutboxEvent.company_revision)
        ).all()
        assert [
            (str(event.entity_id), event.operation_type) for event in events
        ] == [
            (created.json()["id"], "create"),
            (created.json()["id"], "update"),
            (revised.json()["id"], "create"),
            (revised.json()["id"], "update"),
        ]
        forbidden = {
            "notes", "supersede_reason", "reason", "created_by_user_id",
            "superseded_by_user_id", "required_position_id",
            "competency_definition_id", "authorisation_definition_id",
        }
        for event in events:
            assert not forbidden.intersection(event.payload)
        assert events[0].payload == {
            "project_id": project_id,
            "task_id": task_id,
            "requirement_code": "NURSERY-TEAM",
            "version_number": 1,
        }
        assert events[2].payload == {
            "project_id": project_id,
            "task_id": task_id,
            "requirement_code": "NURSERY-TEAM",
            "version_number": 2,
        }



def test_workforce_demand_report_consolidates_current_task_requirements_and_enforces_scope(api_context):
    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    today = date.today()
    suffix = uuid.uuid4().hex[:10].upper()

    def create_project(code):
        response = client.post(
            f"/api/v1/companies/{company_id}/projects",
            headers=headers,
            json={"code": f"{code}-{suffix}", "name": f"{code} Workforce Project"},
        )
        assert response.status_code == 201, response.text
        return response.json()["id"]

    def create_task(project_id, code, *, start=None, end=None):
        payload = {
            "task_code": f"{code}-{suffix}",
            "title": f"{code} operational work",
            "category_code": "GENERAL",
            "approval_required": False,
            "verification_required": False,
        }
        if start is not None:
            payload["planned_start_date"] = start.isoformat()
        if end is not None:
            payload["target_completion_date"] = end.isoformat()
        response = client.post(
            f"/api/v1/companies/{company_id}/projects/{project_id}/tasks",
            headers=headers,
            json=payload,
        )
        assert response.status_code == 201, response.text
        return response.json()["id"]

    project_a_id = create_project("WDA")
    project_b_id = create_project("WDB")

    task_a_id = create_task(
        project_a_id, "DATED", start=today, end=today + timedelta(days=14)
    )
    task_a_unscheduled_id = create_task(project_a_id, "UNSCHEDULED")
    task_b_id = create_task(
        project_b_id, "OTHER", start=today + timedelta(days=1), end=today + timedelta(days=4)
    )

    requirement_a_url = (
        f"/api/v1/companies/{company_id}/projects/{project_a_id}/"
        f"tasks/{task_a_id}/workforce-requirements"
    )
    requirement_a = client.post(
        requirement_a_url,
        headers=headers,
        json={
            "requirement_code": "FIELD-CREW",
            "required_headcount": 4,
            "required_start_date": today.isoformat(),
            "required_end_date": (today + timedelta(days=7)).isoformat(),
            "estimated_hours_per_person": "16.00",
        },
    )
    assert requirement_a.status_code == 201, requirement_a.text
    revised_a = client.post(
        f"{requirement_a_url}/{requirement_a.json()['id']}/revise",
        headers=headers,
        json={
            "requirement_code": "FIELD-CREW",
            "required_headcount": 6,
            "required_start_date": today.isoformat(),
            "required_end_date": (today + timedelta(days=7)).isoformat(),
            "estimated_hours_per_person": "20.00",
            "revision_reason": "Management increased the required crew after reviewing the work area.",
        },
    )
    assert revised_a.status_code == 201, revised_a.text

    unscheduled_url = (
        f"/api/v1/companies/{company_id}/projects/{project_a_id}/"
        f"tasks/{task_a_unscheduled_id}/workforce-requirements"
    )
    unscheduled = client.post(
        unscheduled_url,
        headers=headers,
        json={"requirement_code": "GENERAL-HAND", "required_headcount": 3},
    )
    assert unscheduled.status_code == 201, unscheduled.text

    requirement_b_url = (
        f"/api/v1/companies/{company_id}/projects/{project_b_id}/"
        f"tasks/{task_b_id}/workforce-requirements"
    )
    requirement_b = client.post(
        requirement_b_url,
        headers=headers,
        json={
            "requirement_code": "TRACTOR-CREW",
            "required_headcount": 2,
            "estimated_hours_per_person": "10.00",
        },
    )
    assert requirement_b.status_code == 201, requirement_b.text

    report_url = f"/api/v1/companies/{company_id}/workforce/demand"
    params = {
        "period_start": today.isoformat(),
        "period_end": (today + timedelta(days=7)).isoformat(),
    }
    report = client.get(report_url, headers=headers, params=params)
    assert report.status_code == 200, report.text
    data = report.json()

    assert data["project_count"] == 2
    assert data["dated_requirement_count"] == 2
    assert data["dated_required_headcount_total"] == 8
    assert data["dated_estimated_person_hours_total"] == "140.00"
    assert data["dated_requirements_without_hours_estimate"] == 0
    assert data["unscheduled_requirement_count"] == 1
    assert data["unscheduled_required_headcount_total"] == 3

    project_a = next(item for item in data["projects"] if item["project_id"] == project_a_id)
    assert len(project_a["requirements"]) == 1
    assert project_a["requirements"][0]["source_requirement_id"] == revised_a.json()["id"]
    assert project_a["requirements"][0]["version_number"] == 2
    assert project_a["requirements"][0]["required_headcount"] == 6
    assert project_a["requirements"][0]["estimated_person_hours"] == "120.00"
    assert project_a["requirements"][0]["date_status"] == "dated"
    assert project_a["requirements"][0]["start_date_source"] == "requirement"
    assert len(project_a["unscheduled_requirements"]) == 1
    assert project_a["unscheduled_requirements"][0]["date_status"] == "unscheduled"

    project_b = next(item for item in data["projects"] if item["project_id"] == project_b_id)
    assert project_b["requirements"][0]["start_date_source"] == "task_plan"
    assert project_b["requirements"][0]["end_date_source"] == "task_plan"

    filtered = client.get(
        report_url,
        headers=headers,
        params={**params, "project_id": project_a_id},
    )
    assert filtered.status_code == 200, filtered.text
    assert [item["project_id"] for item in filtered.json()["projects"]] == [project_a_id]

    invalid_period = client.get(
        report_url,
        headers=headers,
        params={
            "period_start": (today + timedelta(days=2)).isoformat(),
            "period_end": today.isoformat(),
        },
    )
    assert invalid_period.status_code == 422

    with SessionLocal() as db:
        membership_id = uuid.UUID(api_context["membership_id"])
        role_id = uuid.UUID(api_context["role_id"])
        db.execute(
            delete(MembershipRole).where(
                MembershipRole.membership_id == membership_id
            )
        )
        db.add(
            MembershipRole(
                membership_id=membership_id,
                company_id=uuid.UUID(company_id),
                role_id=role_id,
                scope_type="project",
                project_id=uuid.UUID(project_a_id),
                is_active=True,
            )
        )
        db.commit()

    scoped_report = client.get(report_url, headers=headers, params=params)
    assert scoped_report.status_code == 200, scoped_report.text
    assert [item["project_id"] for item in scoped_report.json()["projects"]] == [project_a_id]

    denied_project = client.get(
        report_url,
        headers=headers,
        params={**params, "project_id": project_b_id},
    )
    assert denied_project.status_code == 404



def test_employee_competency_assessments_preserve_history_and_require_separate_permissions(api_context):
    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    suffix = uuid.uuid4().hex[:10].upper()
    today = date.today()

    employee = client.post(
        "/api/v1/employees",
        headers=headers,
        json={
            "company_id": company_id,
            "employee_number": f"COMP-{suffix}",
            "first_name": "Competency",
            "last_name": "Candidate",
        },
    )
    assert employee.status_code == 201, employee.text
    employee_id = employee.json()["id"]

    definition = client.post(
        f"/api/v1/companies/{company_id}/competency-definitions",
        headers=headers,
        json={
            "code": f"RICE-PREP-{suffix}",
            "name": "Rice field preparation",
            "category_code": "PRODUCTIVE_OPERATIONS",
            "applicable_activity": "Field preparation",
        },
    )
    assert definition.status_code == 201, definition.text
    definition_id = definition.json()["id"]

    base = (
        f"/api/v1/companies/{company_id}/employees/{employee_id}/"
        "competency-assessments"
    )
    first_payload = {
        "competency_definition_id": definition_id,
        "assessed_at": (datetime.now(timezone.utc) - timedelta(days=2)).isoformat(),
        "assessment_method": "direct_observation",
        "outcome": "developing",
        "assessed_level": "basic",
        "observed_conditions": "Observed during normal field preparation work.",
        "findings": "Understands the preparation sequence but still needs guidance on depth consistency.",
        "limitations": "Requires periodic checks while working independently.",
        "recommended_development": "Complete further supervised field preparation.",
        "follow_up_action": "Team Leader to review after the next work cycle.",
        "evidence_summary": "Direct observation and review of completed field rows.",
        "next_review_date": (today + timedelta(days=30)).isoformat(),
    }
    first = client.post(base, headers=headers, json=first_payload)
    assert first.status_code == 201, first.text
    assert first.json()["outcome"] == "developing"
    assert first.json()["assessed_level"] == "BASIC"
    assert first.json()["previous_assessment_id"] is None

    second_payload = {
        **first_payload,
        "assessed_at": datetime.now(timezone.utc).isoformat(),
        "assessment_method": "practical_demonstration",
        "outcome": "demonstrated",
        "assessed_level": "independent",
        "findings": "Completed the field preparation sequence consistently to the required standard.",
        "limitations": None,
        "recommended_development": "Continue normal practical experience.",
        "follow_up_action": None,
        "evidence_summary": "Practical demonstration reviewed by the assessor.",
    }
    second = client.post(base, headers=headers, json=second_payload)
    assert second.status_code == 201, second.text
    assert second.json()["outcome"] == "demonstrated"
    assert second.json()["assessed_level"] == "INDEPENDENT"
    assert second.json()["previous_assessment_id"] == first.json()["id"]

    history = client.get(base, headers=headers)
    assert history.status_code == 200, history.text
    assert len(history.json()) == 2
    assert [item["id"] for item in history.json()] == [
        second.json()["id"],
        first.json()["id"],
    ]

    current = client.get(
        base,
        headers=headers,
        params={"include_history": "false"},
    )
    assert current.status_code == 200, current.text
    assert len(current.json()) == 1
    assert current.json()[0]["id"] == second.json()["id"]

    filtered = client.get(
        base,
        headers=headers,
        params={"competency_definition_id": definition_id},
    )
    assert filtered.status_code == 200
    assert len(filtered.json()) == 2

    future_assessment = client.post(
        base,
        headers=headers,
        json={
            **second_payload,
            "assessed_at": (datetime.now(timezone.utc) + timedelta(days=1)).isoformat(),
        },
    )
    assert future_assessment.status_code == 422

    foreign_definition = client.post(
        base,
        headers=headers,
        json={
            **second_payload,
            "competency_definition_id": str(uuid.uuid4()),
        },
    )
    assert foreign_definition.status_code == 404

    invalid_review_date = client.post(
        base,
        headers=headers,
        json={
            **first_payload,
            "next_review_date": (today - timedelta(days=3)).isoformat(),
        },
    )
    assert invalid_review_date.status_code == 422

    deactivated = client.post(
        f"/api/v1/employees/{employee_id}/deactivate",
        headers=headers,
    )
    assert deactivated.status_code == 200, deactivated.text
    inactive_employee_assessment = client.post(
        base,
        headers=headers,
        json=second_payload,
    )
    assert inactive_employee_assessment.status_code == 409

    with SessionLocal() as db:
        permission_id = db.scalar(
            select(Permission.id).where(Permission.code == "competency_evidence.manage")
        )
        db.execute(
            delete(RolePermission).where(
                RolePermission.role_id == uuid.UUID(api_context["role_id"]),
                RolePermission.permission_id == permission_id,
            )
        )
        db.commit()

    readable = client.get(base, headers=headers)
    assert readable.status_code == 200
    denied = client.post(
        base,
        headers=headers,
        json=second_payload,
    )
    assert denied.status_code == 403

    with SessionLocal() as db:
        audit_actions = db.scalars(
            select(AuditLog.action).where(
                AuditLog.company_id == uuid.UUID(company_id),
                AuditLog.entity_type == "employee_competency_assessment",
                AuditLog.entity_id.in_([
                    first.json()["id"],
                    second.json()["id"],
                ]),
            )
        ).all()
    assert audit_actions.count("employee.competency_assessment_recorded") == 2



def test_employee_operational_authorisations_enforce_scope_and_preserve_decision_history(api_context):
    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    suffix = uuid.uuid4().hex[:10].upper()
    today = date.today()

    employee = client.post(
        "/api/v1/employees",
        headers=headers,
        json={
            "company_id": company_id,
            "employee_number": f"AUTH-{suffix}",
            "first_name": "Authorisation",
            "last_name": "Candidate",
        },
    )
    assert employee.status_code == 201, employee.text
    employee_id = employee.json()["id"]

    competency = client.post(
        f"/api/v1/companies/{company_id}/competency-definitions",
        headers=headers,
        json={
            "code": f"FORKLIFT-SKILL-{suffix}",
            "name": "Forklift operation",
            "category_code": "MACHINERY_OPERATION",
        },
    )
    assert competency.status_code == 201, competency.text

    assessment = client.post(
        f"/api/v1/companies/{company_id}/employees/{employee_id}/competency-assessments",
        headers=headers,
        json={
            "competency_definition_id": competency.json()["id"],
            "assessed_at": datetime.now(timezone.utc).isoformat(),
            "assessment_method": "practical_demonstration",
            "outcome": "demonstrated",
            "assessed_level": "independent",
            "findings": "Demonstrated safe and consistent forklift operation.",
        },
    )
    assert assessment.status_code == 201, assessment.text

    definition = client.post(
        f"/api/v1/companies/{company_id}/authorisation-definitions",
        headers=headers,
        json={
            "code": f"FORKLIFT-AUTH-{suffix}",
            "name": "Forklift operation authorisation",
            "scope_type": "activity",
        },
    )
    assert definition.status_code == 201, definition.text

    base = (
        f"/api/v1/companies/{company_id}/employees/{employee_id}/authorisations"
    )
    grant_payload = {
        "authorisation_definition_id": definition.json()["id"],
        "scope_code": "forklift_operation",
        "authorisation_level": "independent",
        "effective_start_date": today.isoformat(),
        "expiry_date": (today + timedelta(days=30)).isoformat(),
        "conditions": "Operate only within the rated capacity and normal site conditions.",
        "restrictions": "No elevated-load handling.",
        "supporting_assessment_id": assessment.json()["id"],
        "grant_reason": "Management approved independent operation after practical assessment.",
    }

    granted = client.post(base, headers=headers, json=grant_payload)
    assert granted.status_code == 201, granted.text
    grant_id = granted.json()["id"]
    assert granted.json()["scope_type"] == "activity"
    assert granted.json()["scope_code"] == "FORKLIFT_OPERATION"
    assert granted.json()["authorisation_level"] == "INDEPENDENT"
    assert granted.json()["effective_status"] == "active"
    assert granted.json()["status"] == "active"

    duplicate = client.post(base, headers=headers, json=grant_payload)
    assert duplicate.status_code == 409

    history_url = f"{base}/{grant_id}/history"
    initial_history = client.get(history_url, headers=headers)
    assert initial_history.status_code == 200
    assert [item["event_type"] for item in initial_history.json()] == ["granted"]

    suspended = client.post(
        f"{base}/{grant_id}/suspend",
        headers=headers,
        json={"reason": "Immediate temporary suspension pending a safety review."},
    )
    assert suspended.status_code == 200, suspended.text
    assert suspended.json()["status"] == "suspended"
    assert suspended.json()["effective_status"] == "suspended"

    duplicate_while_suspended = client.post(base, headers=headers, json=grant_payload)
    assert duplicate_while_suspended.status_code == 409

    restored = client.post(
        f"{base}/{grant_id}/restore",
        headers=headers,
        json={"reason": "Review completed; the operator may resume under the recorded conditions."},
    )
    assert restored.status_code == 200, restored.text
    assert restored.json()["status"] == "active"
    assert restored.json()["effective_status"] == "active"

    withdrawn = client.post(
        f"{base}/{grant_id}/withdraw",
        headers=headers,
        json={"reason": "The company has withdrawn this operational permission."},
    )
    assert withdrawn.status_code == 200, withdrawn.text
    assert withdrawn.json()["status"] == "withdrawn"
    assert withdrawn.json()["effective_status"] == "withdrawn"

    cannot_restore_withdrawn = client.post(
        f"{base}/{grant_id}/restore",
        headers=headers,
        json={"reason": "Attempt to restore a withdrawn grant."},
    )
    assert cannot_restore_withdrawn.status_code == 409

    history = client.get(history_url, headers=headers)
    assert history.status_code == 200, history.text
    assert [item["event_type"] for item in history.json()] == [
        "granted", "suspended", "restored", "withdrawn"
    ]
    assert all(item["reason"] for item in history.json())

    expired_payload = {
        **grant_payload,
        "effective_start_date": (today - timedelta(days=30)).isoformat(),
        "expiry_date": (today - timedelta(days=1)).isoformat(),
        "grant_reason": "Historical grant entered for completeness.",
        "supporting_assessment_id": None,
    }
    expired = client.post(base, headers=headers, json=expired_payload)
    assert expired.status_code == 201, expired.text
    assert expired.json()["status"] == "active"
    assert expired.json()["effective_status"] == "expired"

    future_payload = {
        **grant_payload,
        "effective_start_date": (today + timedelta(days=1)).isoformat(),
        "expiry_date": (today + timedelta(days=31)).isoformat(),
        "grant_reason": "Future-dated grant after the previous grant expired.",
    }
    future = client.post(base, headers=headers, json=future_payload)
    assert future.status_code == 201, future.text
    assert future.json()["effective_status"] == "not_yet_effective"

    site = client.post(
        f"/api/v1/companies/{company_id}/sites",
        headers=headers,
        json={"code": f"AUTH-SITE-{suffix}", "name": "Authorisation Test Site"},
    )
    assert site.status_code == 201, site.text
    site_definition = client.post(
        f"/api/v1/companies/{company_id}/authorisation-definitions",
        headers=headers,
        json={
            "code": f"SITE-AUTH-{suffix}",
            "name": "Site-scoped operational authorisation",
            "scope_type": "site",
        },
    )
    assert site_definition.status_code == 201, site_definition.text
    site_grant = client.post(
        base,
        headers=headers,
        json={
            "authorisation_definition_id": site_definition.json()["id"],
            "site_id": site.json()["id"],
            "authorisation_level": "restricted",
            "effective_start_date": today.isoformat(),
            "grant_reason": "Management approved a site-limited operational authorisation.",
        },
    )
    assert site_grant.status_code == 201, site_grant.text
    assert site_grant.json()["scope_type"] == "site"
    assert site_grant.json()["site_code"] == site.json()["code"]

    project = client.post(
        f"/api/v1/companies/{company_id}/projects",
        headers=headers,
        json={"code": f"AUTH-PROJECT-{suffix}", "name": "Authorisation Test Project"},
    )
    assert project.status_code == 201, project.text
    project_definition = client.post(
        f"/api/v1/companies/{company_id}/authorisation-definitions",
        headers=headers,
        json={
            "code": f"PROJECT-AUTH-{suffix}",
            "name": "Project-scoped operational authorisation",
            "scope_type": "project",
        },
    )
    assert project_definition.status_code == 201, project_definition.text
    project_grant = client.post(
        base,
        headers=headers,
        json={
            "authorisation_definition_id": project_definition.json()["id"],
            "project_id": project.json()["id"],
            "authorisation_level": "supervised",
            "effective_start_date": today.isoformat(),
            "grant_reason": "Management approved a project-limited operational authorisation.",
        },
    )
    assert project_grant.status_code == 201, project_grant.text
    assert project_grant.json()["scope_type"] == "project"
    assert project_grant.json()["project_code"] == project.json()["code"]

    machine_definition = client.post(
        f"/api/v1/companies/{company_id}/authorisation-definitions",
        headers=headers,
        json={
            "code": f"MACHINE-AUTH-{suffix}",
            "name": "Specific machine authorisation",
            "scope_type": "specific_machine",
        },
    )
    assert machine_definition.status_code == 201, machine_definition.text
    unsupported_machine_grant = client.post(
        base,
        headers=headers,
        json={
            **grant_payload,
            "authorisation_definition_id": machine_definition.json()["id"],
            "scope_code": "EXCAVATOR-01",
        },
    )
    assert unsupported_machine_grant.status_code == 409

    invalid_supporting_assessment = client.post(
        base,
        headers=headers,
        json={
            **future_payload,
            "supporting_assessment_id": str(uuid.uuid4()),
            "grant_reason": "Must reject an assessment belonging to another identity.",
        },
    )
    assert invalid_supporting_assessment.status_code == 404

    listed = client.get(base, headers=headers)
    assert listed.status_code == 200, listed.text
    assert len(listed.json()) == 5

    with SessionLocal() as db:
        permission_id = db.scalar(
            select(Permission.id).where(Permission.code == "authorisation_records.grant")
        )
        db.execute(
            delete(RolePermission).where(
                RolePermission.role_id == uuid.UUID(api_context["role_id"]),
                RolePermission.permission_id == permission_id,
            )
        )
        db.commit()

    readable = client.get(base, headers=headers)
    assert readable.status_code == 200
    denied_grant = client.post(base, headers=headers, json=future_payload)
    assert denied_grant.status_code == 403

    with SessionLocal() as db:
        event_types = db.scalars(
            select(EmployeeAuthorisationEvent.event_type).where(
                EmployeeAuthorisationEvent.company_id == uuid.UUID(company_id),
                EmployeeAuthorisationEvent.authorisation_id == uuid.UUID(grant_id),
            ).order_by(EmployeeAuthorisationEvent.event_at)
        ).all()
        audit_actions = db.scalars(
            select(AuditLog.action).where(
                AuditLog.company_id == uuid.UUID(company_id),
                AuditLog.entity_type == "employee_operational_authorisation",
                AuditLog.entity_id == grant_id,
            )
        ).all()
    assert event_types == ["granted", "suspended", "restored", "withdrawn"]
    assert len(audit_actions) == 4



def test_employee_qualifications_preserve_verification_and_lifecycle_history(api_context):
    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    suffix = uuid.uuid4().hex[:10].upper()
    today = date.today()

    employee = client.post(
        "/api/v1/employees",
        headers=headers,
        json={
            "company_id": company_id,
            "employee_number": f"QUAL-{suffix}",
            "first_name": "Qualification",
            "last_name": "Candidate",
        },
    )
    assert employee.status_code == 201, employee.text
    employee_id = employee.json()["id"]
    base = (
        f"/api/v1/companies/{company_id}/employees/{employee_id}/qualifications"
    )

    payload = {
        "qualification_name": "Heavy vehicle driver licence",
        "category_code": "DRIVING_LICENCE",
        "issuing_organisation": "Solomon Islands Licensing Authority",
        "certificate_number": f"LIC-{suffix}",
        "issue_date": today.isoformat(),
        "expiry_date": (today + timedelta(days=365)).isoformat(),
        "jurisdiction": "Solomon Islands",
        "applicable_activities": "Driving authorised heavy vehicles.",
        "evidence_summary": "Original licence sighted by management.",
    }
    created = client.post(base, headers=headers, json=payload)
    assert created.status_code == 201, created.text
    qualification_id = created.json()["id"]
    assert created.json()["category_code"] == "DRIVING_LICENCE"
    assert created.json()["record_status"] == "active"
    assert created.json()["validity_status"] == "current"
    assert created.json()["verification_status"] == "unverified"

    invalid_dates = client.post(
        base,
        headers=headers,
        json={
            **payload,
            "certificate_number": f"BAD-{suffix}",
            "expiry_date": (today - timedelta(days=1)).isoformat(),
        },
    )
    assert invalid_dates.status_code == 422

    verified = client.post(
        f"{base}/{qualification_id}/verifications",
        headers=headers,
        json={
            "verification_outcome": "verified",
            "verification_method": "original_document",
            "verified_at": datetime.now(timezone.utc).isoformat(),
            "original_document_inspected": True,
            "issuing_organisation_checked": False,
            "verification_source": "Original physical licence inspected by management.",
        },
    )
    assert verified.status_code == 201, verified.text
    assert verified.json()["verification_status"] == "verified"
    assert verified.json()["latest_verification_method"] == "original_document"

    later_review = client.post(
        f"{base}/{qualification_id}/verifications",
        headers=headers,
        json={
            "verification_outcome": "requires_follow_up",
            "verification_method": "issuing_organisation",
            "verified_at": datetime.now(timezone.utc).isoformat(),
            "original_document_inspected": False,
            "issuing_organisation_checked": True,
            "concerns": "Issuer confirmation is required because the register entry could not be located.",
        },
    )
    assert later_review.status_code == 201, later_review.text
    assert later_review.json()["verification_status"] == "requires_follow_up"

    replacement = client.post(
        base,
        headers=headers,
        json={
            **payload,
            "certificate_number": f"LIC-RENEWED-{suffix}",
            "issue_date": today.isoformat(),
            "expiry_date": (today + timedelta(days=730)).isoformat(),
            "evidence_summary": "Renewed licence record.",
        },
    )
    assert replacement.status_code == 201, replacement.text
    replacement_id = replacement.json()["id"]

    superseded = client.post(
        f"{base}/{qualification_id}/supersede",
        headers=headers,
        json={
            "replacement_qualification_id": replacement_id,
            "reason": "A renewed licence has replaced the previous certificate.",
        },
    )
    assert superseded.status_code == 200, superseded.text
    assert superseded.json()["record_status"] == "superseded"
    assert superseded.json()["superseded_by_qualification_id"] == replacement_id
    assert superseded.json()["verification_status"] == "requires_follow_up"

    duplicate_transition = client.post(
        f"{base}/{qualification_id}/withdraw",
        headers=headers,
        json={"reason": "This record has already been superseded."},
    )
    assert duplicate_transition.status_code == 409

    withdrawn = client.post(
        f"{base}/{replacement_id}/withdraw",
        headers=headers,
        json={"reason": "The issuing authority cancelled this qualification record."},
    )
    assert withdrawn.status_code == 200, withdrawn.text
    assert withdrawn.json()["record_status"] == "withdrawn"
    assert withdrawn.json()["validity_status"] == "withdrawn"

    cannot_verify_withdrawn = client.post(
        f"{base}/{replacement_id}/verifications",
        headers=headers,
        json={
            "verification_outcome": "verified",
            "verification_method": "original_document",
            "verified_at": datetime.now(timezone.utc).isoformat(),
            "original_document_inspected": True,
        },
    )
    assert cannot_verify_withdrawn.status_code == 409

    expired = client.post(
        base,
        headers=headers,
        json={
            **payload,
            "certificate_number": f"LIC-EXPIRED-{suffix}",
            "issue_date": (today - timedelta(days=400)).isoformat(),
            "expiry_date": (today - timedelta(days=1)).isoformat(),
        },
    )
    assert expired.status_code == 201, expired.text
    assert expired.json()["validity_status"] == "expired"
    assert expired.json()["verification_status"] == "unverified"

    future_verification = client.post(
        f"{base}/{expired.json()['id']}/verifications",
        headers=headers,
        json={
            "verification_outcome": "verified",
            "verification_method": "original_document",
            "verified_at": (datetime.now(timezone.utc) + timedelta(days=1)).isoformat(),
            "original_document_inspected": True,
        },
    )
    assert future_verification.status_code == 422

    history = client.get(
        f"{base}/{qualification_id}/history",
        headers=headers,
    )
    assert history.status_code == 200, history.text
    assert [event["event_type"] for event in history.json()] == [
        "verification_recorded",
        "verification_recorded",
        "superseded",
    ]
    assert [event["verification_outcome"] for event in history.json()[:2]] == [
        "verified",
        "requires_follow_up",
    ]
    assert history.json()[-1]["replacement_qualification_id"] == replacement_id
    assert all(event["actor_user_id"] == api_context["user_id"] for event in history.json())

    listed = client.get(base, headers=headers)
    assert listed.status_code == 200, listed.text
    assert len(listed.json()) == 3

    with SessionLocal() as db:
        permission_id = db.scalar(
            select(Permission.id).where(
                Permission.code == "qualification_records.verify"
            )
        )
        db.execute(
            delete(RolePermission).where(
                RolePermission.role_id == uuid.UUID(api_context["role_id"]),
                RolePermission.permission_id == permission_id,
            )
        )
        db.commit()

    still_readable = client.get(base, headers=headers)
    assert still_readable.status_code == 200
    denied_verification = client.post(
        f"{base}/{expired.json()['id']}/verifications",
        headers=headers,
        json={
            "verification_outcome": "verified",
            "verification_method": "original_document",
            "verified_at": datetime.now(timezone.utc).isoformat(),
            "original_document_inspected": True,
        },
    )
    assert denied_verification.status_code == 403

    with SessionLocal() as db:
        events = db.scalars(
            select(EmployeeQualificationEvent).where(
                EmployeeQualificationEvent.company_id == uuid.UUID(company_id),
                EmployeeQualificationEvent.employee_id == uuid.UUID(employee_id),
            )
        ).all()
        audit_actions = db.scalars(
            select(AuditLog.action).where(
                AuditLog.company_id == uuid.UUID(company_id),
                AuditLog.entity_type == "employee_qualification",
            )
        ).all()
    assert len(events) == 4
    assert len(audit_actions) == 7



def test_employee_experience_records_distinguish_evidence_and_preserve_reviews(api_context):
    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    suffix = uuid.uuid4().hex[:10].upper()
    today = date.today()

    employee = client.post(
        "/api/v1/employees",
        headers=headers,
        json={
            "company_id": company_id,
            "employee_number": f"EXP-{suffix}",
            "first_name": "Experience",
            "last_name": "Candidate",
        },
    )
    assert employee.status_code == 201, employee.text
    employee_id = employee.json()["id"]
    base = f"/api/v1/companies/{company_id}/employees/{employee_id}/experience"

    payload = {
        "skill_or_activity": "Grader operation",
        "equipment_type_or_professional_area": "Motor grader",
        "employer_or_organisation": "Previous employer",
        "start_date": (today - timedelta(days=1500)).isoformat(),
        "end_date": (today - timedelta(days=400)).isoformat(),
        "experience_duration_months": 36,
        "operating_conditions": "Rural road construction and maintenance.",
        "work_performed": "Operated a motor grader for road formation, drainage shaping and maintenance.",
        "evidence_basis": "self_reported",
        "evidence_summary": "Experience described by the employee during onboarding.",
    }
    created = client.post(base, headers=headers, json=payload)
    assert created.status_code == 201, created.text
    experience_id = created.json()["id"]
    assert created.json()["evidence_basis"] == "self_reported"
    assert created.json()["review_status"] == "unreviewed"
    assert created.json()["record_status"] == "active"

    invalid_dates = client.post(
        base,
        headers=headers,
        json={
            **payload,
            "skill_or_activity": "Invalid future experience",
            "start_date": (today + timedelta(days=1)).isoformat(),
        },
    )
    assert invalid_dates.status_code == 422

    invalid_current = client.post(
        base,
        headers=headers,
        json={
            **payload,
            "skill_or_activity": "Invalid current experience",
            "is_current": True,
            "end_date": today.isoformat(),
        },
    )
    assert invalid_current.status_code == 422

    first_review = client.post(
        f"{base}/{experience_id}/reviews",
        headers=headers,
        json={
            "review_outcome": "corroborated",
            "review_method": "reference_checked",
            "reviewed_at": datetime.now(timezone.utc).isoformat(),
            "review_source": "Former employer reference checked by management.",
            "findings": "The former employer confirmed the stated grader operating duties and approximate period.",
        },
    )
    assert first_review.status_code == 201, first_review.text
    assert first_review.json()["review_status"] == "corroborated"

    second_review = client.post(
        f"{base}/{experience_id}/reviews",
        headers=headers,
        json={
            "review_outcome": "disputed",
            "review_method": "company_work_records_reviewed",
            "reviewed_at": datetime.now(timezone.utc).isoformat(),
            "findings": "The available company records do not support the full duration claimed.",
        },
    )
    assert second_review.status_code == 201, second_review.text
    assert second_review.json()["review_status"] == "disputed"

    invalid_review_source = client.post(
        f"{base}/{experience_id}/reviews",
        headers=headers,
        json={
            "review_outcome": "corroborated",
            "review_method": "reference_checked",
            "reviewed_at": datetime.now(timezone.utc).isoformat(),
            "findings": "A source is required for reference checking.",
        },
    )
    assert invalid_review_source.status_code == 422

    current_experience = client.post(
        base,
        headers=headers,
        json={
            "skill_or_activity": "Rice field preparation",
            "equipment_type_or_professional_area": "Agricultural operations",
            "start_date": (today - timedelta(days=180)).isoformat(),
            "is_current": True,
            "experience_duration_months": 6,
            "work_performed": "Prepared and maintained rice field areas as part of current company duties.",
            "evidence_basis": "company_observed",
            "evidence_summary": "Based on recorded company work and Team Leader observations.",
        },
    )
    assert current_experience.status_code == 201, current_experience.text
    current_experience_id = current_experience.json()["id"]
    assert current_experience.json()["is_current"] is True
    assert current_experience.json()["evidence_basis"] == "company_observed"

    withdrawn = client.post(
        f"{base}/{current_experience_id}/withdraw",
        headers=headers,
        json={"reason": "The entry was recorded against the wrong employee and must be withdrawn."},
    )
    assert withdrawn.status_code == 200, withdrawn.text
    assert withdrawn.json()["record_status"] == "withdrawn"

    cannot_review_withdrawn = client.post(
        f"{base}/{current_experience_id}/reviews",
        headers=headers,
        json={
            "review_outcome": "corroborated",
            "review_method": "practical_demonstration",
            "reviewed_at": datetime.now(timezone.utc).isoformat(),
            "findings": "A withdrawn record cannot receive a new review.",
        },
    )
    assert cannot_review_withdrawn.status_code == 409

    history = client.get(f"{base}/{experience_id}/history", headers=headers)
    assert history.status_code == 200, history.text
    assert [event["event_type"] for event in history.json()] == [
        "review_recorded",
        "review_recorded",
    ]
    assert [event["review_outcome"] for event in history.json()] == [
        "corroborated",
        "disputed",
    ]
    assert all(event["actor_user_id"] == api_context["user_id"] for event in history.json())

    listed = client.get(base, headers=headers)
    assert listed.status_code == 200, listed.text
    assert len(listed.json()) == 2

    with SessionLocal() as db:
        permission_id = db.scalar(
            select(Permission.id).where(
                Permission.code == "experience_records.review"
            )
        )
        db.execute(
            delete(RolePermission).where(
                RolePermission.role_id == uuid.UUID(api_context["role_id"]),
                RolePermission.permission_id == permission_id,
            )
        )
        db.commit()

    still_readable = client.get(base, headers=headers)
    assert still_readable.status_code == 200
    denied_review = client.post(
        f"{base}/{experience_id}/reviews",
        headers=headers,
        json={
            "review_outcome": "corroborated",
            "review_method": "management_review",
            "reviewed_at": datetime.now(timezone.utc).isoformat(),
            "findings": "Review permission has been removed.",
        },
    )
    assert denied_review.status_code == 403

    with SessionLocal() as db:
        events = db.scalars(
            select(EmployeeExperienceEvent).where(
                EmployeeExperienceEvent.company_id == uuid.UUID(company_id),
                EmployeeExperienceEvent.employee_id == uuid.UUID(employee_id),
            )
        ).all()
        audit_actions = db.scalars(
            select(AuditLog.action).where(
                AuditLog.company_id == uuid.UUID(company_id),
                AuditLog.entity_type == "employee_experience_record",
            )
        ).all()
    assert len(events) == 3
    assert len(audit_actions) == 5



def test_training_programmes_sessions_participation_and_supervised_work(api_context):
    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    suffix = uuid.uuid4().hex[:10].upper()
    today = datetime.now(timezone.utc).date()

    trainee_response = client.post(
        "/api/v1/employees", headers=headers,
        json={"company_id": company_id, "employee_number": f"TRN-{suffix}-T",
              "first_name": "Training", "last_name": "Trainee"},
    )
    supervisor_response = client.post(
        "/api/v1/employees", headers=headers,
        json={"company_id": company_id, "employee_number": f"TRN-{suffix}-S",
              "first_name": "Training", "last_name": "Supervisor"},
    )
    assert trainee_response.status_code == 201, trainee_response.text
    assert supervisor_response.status_code == 201, supervisor_response.text
    trainee_id = trainee_response.json()["id"]
    supervisor_id = supervisor_response.json()["id"]

    competency_response = client.post(
        f"/api/v1/companies/{company_id}/competency-definitions",
        headers=headers,
        json={"code": f"TRN-{suffix}", "name": "Grader operation",
              "category_code": "MACHINERY", "applicable_activity": "Grader operation"},
    )
    assert competency_response.status_code == 201, competency_response.text
    competency_id = competency_response.json()["id"]

    authorisation_definition_response = client.post(
        f"/api/v1/companies/{company_id}/authorisation-definitions",
        headers=headers,
        json={"code": f"SUP-{suffix}", "name": "Grader operation supervisor",
              "scope_type": "activity"},
    )
    assert authorisation_definition_response.status_code == 201, authorisation_definition_response.text
    authorisation_definition_id = authorisation_definition_response.json()["id"]

    grant_response = client.post(
        f"/api/v1/companies/{company_id}/employees/{supervisor_id}/authorisations",
        headers=headers,
        json={"authorisation_definition_id": authorisation_definition_id,
              "scope_code": "GRADER_OPERATION", "authorisation_level": "SUPERVISOR",
              "effective_start_date": (today - timedelta(days=1)).isoformat(),
              "grant_reason": "Management confirmed the employee is authorised to supervise grader operation."},
    )
    assert grant_response.status_code == 201, grant_response.text
    supervisor_authorisation_id = grant_response.json()["id"]

    programme_response = client.post(
        f"/api/v1/companies/{company_id}/training-programmes",
        headers=headers,
        json={"programme_code": f"TRN-{suffix}", "programme_name": "Grader familiarisation",
              "description": "Practical introduction and supervised operation.",
              "category_code": "MACHINERY", "competency_definition_id": competency_id,
              "provider_type": "internal", "planned_start_date": (today - timedelta(days=1)).isoformat(),
              "planned_end_date": today.isoformat(), "status": "planned",
              "responsible_employee_id": supervisor_id},
    )
    assert programme_response.status_code == 201, programme_response.text
    programme_id = programme_response.json()["id"]

    now = datetime.now(timezone.utc)
    session_response = client.post(
        f"/api/v1/companies/{company_id}/training-programmes/{programme_id}/sessions",
        headers=headers,
        json={"starts_at": (now - timedelta(hours=2)).isoformat(),
              "ends_at": (now - timedelta(hours=1)).isoformat(),
              "duration_minutes": 60, "trainer_employee_id": supervisor_id,
              "subject": "Grader controls and safe operating procedure",
              "practical_activities": "Pre-start inspection and familiarisation."},
    )
    assert session_response.status_code == 201, session_response.text
    session_id = session_response.json()["id"]

    participation_response = client.post(
        f"/api/v1/companies/{company_id}/training-programmes/{programme_id}/participations",
        headers=headers,
        json={"employee_id": trainee_id, "enrolled_on": (today - timedelta(days=1)).isoformat(),
              "participation_status": "enrolled",
              "comments": "Initial practical training."},
    )
    assert participation_response.status_code == 201, participation_response.text
    participation_id = participation_response.json()["id"]

    attendance_response = client.post(
        f"/api/v1/companies/{company_id}/training-sessions/{session_id}/attendance",
        headers=headers,
        json={"participation_id": participation_id, "attendance_status": "attended"},
    )
    assert attendance_response.status_code == 201, attendance_response.text
    assert attendance_response.json()["attendance_status"] == "attended"

    duplicate_attendance = client.post(
        f"/api/v1/companies/{company_id}/training-sessions/{session_id}/attendance",
        headers=headers,
        json={"participation_id": participation_id, "attendance_status": "attended"},
    )
    assert duplicate_attendance.status_code == 409

    supervised_response = client.post(
        f"/api/v1/companies/{company_id}/supervised-work",
        headers=headers,
        json={"trainee_employee_id": trainee_id,
              "supervisor_employee_id": supervisor_id,
              "supervisor_authorisation_id": supervisor_authorisation_id,
              "activity_code": "GRADER_OPERATION",
              "activity_description": "Supervised grader operation",
              "programme_id": programme_id, "participation_id": participation_id,
              "competency_definition_id": competency_id,
              "starts_at": (now - timedelta(hours=4)).isoformat(),
              "ends_at": (now - timedelta(hours=3)).isoformat(),
              "duration_minutes": 60, "direct_supervision_confirmed": True,
              "work_performed": "Completed pre-start checks and supervised basic manoeuvres.",
              "observations": "Followed instructions and maintained safe awareness.",
              "training_outcome": "in_progress",
              "follow_up_requirements": "Continue supervised practice."},
    )
    assert supervised_response.status_code == 201, supervised_response.text
    assert supervised_response.json()["supervisor_authorisation_id"] == supervisor_authorisation_id
    assert supervised_response.json()["direct_supervision_confirmed"] is True

    wrong_supervisor_authorisation = client.post(
        f"/api/v1/companies/{company_id}/supervised-work",
        headers=headers,
        json={"trainee_employee_id": supervisor_id,
              "supervisor_employee_id": trainee_id,
              "supervisor_authorisation_id": supervisor_authorisation_id,
              "activity_code": "GRADER_OPERATION",
              "activity_description": "Invalid supervisor identity",
              "starts_at": (now - timedelta(hours=4)).isoformat(),
              "ends_at": (now - timedelta(hours=3)).isoformat(),
              "direct_supervision_confirmed": True,
              "work_performed": "This must not be accepted.",
              "training_outcome": "in_progress"},
    )
    assert wrong_supervisor_authorisation.status_code == 422

    listed_programmes = client.get(
        f"/api/v1/companies/{company_id}/training-programmes", headers=headers,
    )
    listed_sessions = client.get(
        f"/api/v1/companies/{company_id}/training-programmes/{programme_id}/sessions",
        headers=headers,
    )
    listed_participations = client.get(
        f"/api/v1/companies/{company_id}/training-programmes/{programme_id}/participations",
        headers=headers,
    )
    listed_supervised = client.get(
        f"/api/v1/companies/{company_id}/supervised-work?trainee_employee_id={trainee_id}",
        headers=headers,
    )
    assert listed_programmes.status_code == 200 and len(listed_programmes.json()) == 1
    assert listed_sessions.status_code == 200 and len(listed_sessions.json()) == 1
    assert listed_participations.status_code == 200 and len(listed_participations.json()) == 1
    assert listed_supervised.status_code == 200 and len(listed_supervised.json()) == 1

    programme_status_url = f"/api/v1/companies/{company_id}/training-programmes/{programme_id}/status"
    started_programme = client.post(
        programme_status_url, headers=headers,
        json={"new_status": "in_progress", "reason": "The first training session has started."},
    )
    assert started_programme.status_code == 200, started_programme.text
    premature_completion = client.post(
        programme_status_url, headers=headers,
        json={"new_status": "completed", "reason": "This must wait for participant outcomes."},
    )
    assert premature_completion.status_code == 409

    completed_participation = client.post(
        f"/api/v1/companies/{company_id}/training-programmes/{programme_id}/participations/{participation_id}/status",
        headers=headers,
        json={"new_status": "completed",
              "training_outcome": "Completed the familiarisation session and demonstrated the basic checks.",
              "reason": "The participant attended the session and completed the required practical objectives."},
    )
    assert completed_participation.status_code == 200, completed_participation.text
    assert completed_participation.json()["participation_status"] == "completed"

    completed_programme = client.post(
        programme_status_url, headers=headers,
        json={"new_status": "completed", "reason": "All sessions and participant outcomes are final."},
    )
    assert completed_programme.status_code == 200, completed_programme.text
    assert completed_programme.json()["status"] == "completed"
    cannot_reopen_programme = client.post(
        programme_status_url, headers=headers,
        json={"new_status": "planned", "reason": "A completed programme cannot be reopened."},
    )
    assert cannot_reopen_programme.status_code == 409

    programme_history = client.get(
        f"/api/v1/companies/{company_id}/training-programmes/{programme_id}/history",
        headers=headers,
    )
    participation_history = client.get(
        f"/api/v1/companies/{company_id}/training-programmes/{programme_id}/participations/{participation_id}/history",
        headers=headers,
    )
    assert programme_history.status_code == 200
    assert [event["new_status"] for event in programme_history.json()] == ["in_progress", "completed"]
    assert participation_history.status_code == 200
    assert [event["new_status"] for event in participation_history.json()] == ["completed"]

    with SessionLocal() as db:
        manage_permission_id = db.scalar(
            select(Permission.id).where(Permission.code == "training_records.manage")
        )
        db.execute(delete(RolePermission).where(
            RolePermission.role_id == uuid.UUID(api_context["role_id"]),
            RolePermission.permission_id == manage_permission_id,
        ))
        db.commit()

    still_readable = client.get(
        f"/api/v1/companies/{company_id}/training-programmes", headers=headers,
    )
    denied_create = client.post(
        f"/api/v1/companies/{company_id}/training-programmes",
        headers=headers,
        json={"programme_code": f"DENY-{suffix}", "programme_name": "Permission test",
              "category_code": "TEST", "provider_type": "internal"},
    )
    assert still_readable.status_code == 200
    assert denied_create.status_code == 403

    with SessionLocal() as db:
        actions = db.scalars(select(AuditLog.action).where(
            AuditLog.company_id == uuid.UUID(company_id),
            AuditLog.entity_type.in_(("training_programme", "training_session",
                                      "training_participation", "training_session_attendance",
                                      "supervised_work_record")),
        )).all()
    assert len(actions) == 8


# DM-017: company-scoped reference values use stable identities and
# append-only effective-dated versions.
def test_reference_data_versioning_and_effective_dates(api_context):
    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    base = f"/api/v1/companies/{company_id}/reference-data"
    today = date.today()
    future = today + timedelta(days=10)
    retirement = today + timedelta(days=20)

    category_response = client.post(
        f"{base}/categories",
        headers=headers,
        json={
            "code": "MACHINERY_TYPE",
            "name": "Machinery type",
            "owner_module": "machinery",
            "description": "Controlled machinery classification.",
            "is_hierarchical": True,
        },
    )
    assert category_response.status_code == 201, category_response.text
    category = category_response.json()

    root_response = client.post(
        f"{base}/categories/{category['id']}/items",
        headers=headers,
        json={
            "code": "EARTHMOVING",
            "display_name": "Earthmoving equipment",
            "effective_from": today.isoformat(),
            "change_reason": "Initial company reference value.",
        },
    )
    assert root_response.status_code == 201, root_response.text
    root = root_response.json()
    assert root["current_version"]["version_number"] == 1

    child_response = client.post(
        f"{base}/categories/{category['id']}/items",
        headers=headers,
        json={
            "code": "EXCAVATOR",
            "display_name": "Excavator",
            "parent_item_id": root["id"],
            "effective_from": today.isoformat(),
            "change_reason": "Initial child classification.",
        },
    )
    assert child_response.status_code == 201, child_response.text
    child = child_response.json()

    child_revision = client.post(
        f"{base}/items/{child['id']}/versions",
        headers=headers,
        json={
            "description": "A child value whose parent must be retained.",
            "effective_from": future.isoformat(),
            "change_reason": "Add a description without changing the parent.",
        },
    )
    assert child_revision.status_code == 201, child_revision.text
    assert child_revision.json()["parent_item_id"] == root["id"]

    empty_revision = client.post(
        f"{base}/items/{root['id']}/versions",
        headers=headers,
        json={
            "effective_from": future.isoformat(),
            "change_reason": "Attempt an empty revision.",
        },
    )
    assert empty_revision.status_code == 422

    renamed = client.post(
        f"{base}/items/{root['id']}/versions",
        headers=headers,
        json={
            "display_name": "Earthmoving machinery",
            "description": "Updated wording, same stable reference identity.",
            "parent_item_id": None,
            "effective_from": future.isoformat(),
            "is_active": True,
            "change_reason": "Management-approved terminology update.",
        },
    )
    assert renamed.status_code == 201, renamed.text
    assert renamed.json()["version_number"] == 2

    backdated = client.post(
        f"{base}/items/{root['id']}/versions",
        headers=headers,
        json={
            "display_name": "Backdated value",
            "effective_from": (today + timedelta(days=5)).isoformat(),
            "change_reason": "Attempt a backdated version.",
        },
    )
    assert backdated.status_code == 422

    today_items = client.get(
        f"{base}/categories/{category['id']}/items",
        headers=headers,
        params={"as_of_date": today.isoformat()},
    )
    assert today_items.status_code == 200, today_items.text
    today_root = next(row for row in today_items.json() if row["id"] == root["id"])
    assert today_root["current_version"]["display_name"] == "Earthmoving equipment"

    future_items = client.get(
        f"{base}/categories/{category['id']}/items",
        headers=headers,
        params={"as_of_date": future.isoformat()},
    )
    assert future_items.status_code == 200, future_items.text
    future_root = next(row for row in future_items.json() if row["id"] == root["id"])
    assert future_root["current_version"]["display_name"] == "Earthmoving machinery"
    future_child = next(row for row in future_items.json() if row["id"] == child["id"])
    assert future_child["current_version"]["parent_item_id"] == root["id"]

    retired = client.post(
        f"{base}/items/{child['id']}/versions",
        headers=headers,
        json={
            "display_name": "Excavator",
            "description": None,
            "parent_item_id": root["id"],
            "effective_from": retirement.isoformat(),
            "is_active": False,
            "change_reason": "Retired for lifecycle validation.",
        },
    )
    assert retired.status_code == 201, retired.text

    history = client.get(
        f"{base}/items/{root['id']}/history", headers=headers
    )
    assert history.status_code == 200
    assert [row["version_number"] for row in history.json()] == [1, 2]

    current_items = client.get(
        f"{base}/categories/{category['id']}/items",
        headers=headers,
        params={"as_of_date": retirement.isoformat()},
    )
    assert current_items.status_code == 200
    assert all(row["id"] != child["id"] for row in current_items.json())

    historical_items = client.get(
        f"{base}/categories/{category['id']}/items",
        headers=headers,
        params={"as_of_date": retirement.isoformat(), "include_inactive": "true"},
    )
    assert historical_items.status_code == 200
    retired_child = next(row for row in historical_items.json() if row["id"] == child["id"])
    assert retired_child["current_version"]["is_active"] is False


def test_reference_data_mutations_write_transactional_sync_events(api_context):
    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    base = f"/api/v1/companies/{company_id}/reference-data"
    today = date.today()
    future = today + timedelta(days=10)

    category_response = client.post(
        f"{base}/categories",
        headers=headers,
        json={
            "code": "SYNC_REFERENCE",
            "name": "Sync reference category",
            "description": "Company reference data for sync testing.",
            "owner_module": "operations",
            "allow_custom_values": True,
            "is_hierarchical": True,
        },
    )
    assert category_response.status_code == 201, category_response.text
    category_id = uuid.UUID(category_response.json()["id"])

    item_response = client.post(
        f"{base}/categories/{category_id}/items",
        headers=headers,
        json={
            "code": "SYNC_VALUE",
            "display_name": "Initial value",
            "effective_from": today.isoformat(),
            "change_reason": "Initial value for sync test.",
        },
    )
    assert item_response.status_code == 201, item_response.text
    item = item_response.json()
    item_id = uuid.UUID(item["id"])
    first_version_id = uuid.UUID(item["current_version"]["id"])

    version_response = client.post(
        f"{base}/items/{item_id}/versions",
        headers=headers,
        json={
            "description": "Second effective version.",
            "effective_from": future.isoformat(),
            "change_reason": "Add description to the reference value.",
        },
    )
    assert version_response.status_code == 201, version_response.text
    second_version_id = uuid.UUID(version_response.json()["id"])

    category_retired = client.patch(
        f"{base}/categories/{category_id}/active",
        headers=headers,
        json={"is_active": False},
    )
    assert category_retired.status_code == 200, category_retired.text

    with SessionLocal() as db:
        category_events = db.scalars(
            select(SyncOutboxEvent)
            .where(
                SyncOutboxEvent.company_id == uuid.UUID(company_id),
                SyncOutboxEvent.entity_type == "reference_category",
                SyncOutboxEvent.entity_id == category_id,
            )
            .order_by(SyncOutboxEvent.company_revision)
        ).all()
        item_events = db.scalars(
            select(SyncOutboxEvent).where(
                SyncOutboxEvent.company_id == uuid.UUID(company_id),
                SyncOutboxEvent.entity_type == "reference_item",
                SyncOutboxEvent.entity_id == item_id,
            )
        ).all()
        version_events = db.scalars(
            select(SyncOutboxEvent)
            .where(
                SyncOutboxEvent.company_id == uuid.UUID(company_id),
                SyncOutboxEvent.entity_type == "reference_item_version",
                SyncOutboxEvent.entity_id.in_(
                    [first_version_id, second_version_id]
                ),
            )
            .order_by(SyncOutboxEvent.company_revision)
        ).all()

        assert len(category_events) == 2
        assert [event.operation_type for event in category_events] == [
            "create", "update"
        ]
        assert category_events[0].payload == {
            "id": str(category_id),
            "company_id": company_id,
            "allow_custom_values": True,
            "code": "SYNC_REFERENCE",
            "description": "Company reference data for sync testing.",
            "is_hierarchical": True,
            "name": "Sync reference category",
            "owner_module": "operations",
            "is_active": True,
        }
        assert category_events[1].payload == {"is_active": False}

        assert len(item_events) == 1
        assert item_events[0].payload == {
            "id": str(item_id),
            "company_id": company_id,
            "category_id": str(category_id),
            "code": "SYNC_VALUE",
        }
        assert len(version_events) == 2
        assert [event.entity_revision for event in version_events] == [1, 1]
        assert [event.entity_id for event in version_events] == [
            first_version_id, second_version_id
        ]
        assert version_events[0].company_revision < version_events[1].company_revision
        assert version_events[0].payload == {
            "id": str(first_version_id),
            "company_id": company_id,
            "category_id": str(category_id),
            "change_reason": "Initial value for sync test.",
            "description": None,
            "display_name": "Initial value",
            "effective_from": today.isoformat(),
            "is_active": True,
            "item_id": str(item_id),
            "parent_item_id": None,
            "version_number": 1,
        }
        assert version_events[1].payload == {
            "id": str(second_version_id),
            "company_id": company_id,
            "category_id": str(category_id),
            "change_reason": "Add description to the reference value.",
            "description": "Second effective version.",
            "display_name": "Initial value",
            "effective_from": future.isoformat(),
            "is_active": True,
            "item_id": str(item_id),
            "parent_item_id": None,
            "version_number": 2,
        }
        all_events = category_events + item_events + version_events
        assert all(event.actor_user_id == uuid.UUID(api_context["user_id"])
                   for event in all_events)
        assert all(event.origin_device_id is None for event in all_events)
        assert all(event.source_change_id is None for event in all_events)


def test_reference_data_rejects_hierarchy_cycles_and_parent_retirement(api_context):
    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    base = f"/api/v1/companies/{company_id}/reference-data"
    today = date.today()
    future = today + timedelta(days=5)

    category = client.post(
        f"{base}/categories", headers=headers,
        json={"code": "HIERARCHY_TEST", "name": "Hierarchy test", "owner_module": "test", "is_hierarchical": True},
    )
    assert category.status_code == 201, category.text
    category_id = category.json()["id"]

    parent = client.post(
        f"{base}/categories/{category_id}/items", headers=headers,
        json={"code": "PARENT", "display_name": "Parent", "effective_from": today.isoformat(), "change_reason": "Initial parent value."},
    )
    assert parent.status_code == 201, parent.text
    parent_id = parent.json()["id"]

    child = client.post(
        f"{base}/categories/{category_id}/items", headers=headers,
        json={"code": "CHILD", "display_name": "Child", "parent_item_id": parent_id, "effective_from": today.isoformat(), "change_reason": "Initial child value."},
    )
    assert child.status_code == 201, child.text
    child_id = child.json()["id"]

    cycle = client.post(
        f"{base}/items/{parent_id}/versions", headers=headers,
        json={"display_name": "Parent", "parent_item_id": child_id, "effective_from": future.isoformat(), "is_active": True, "change_reason": "Attempt a hierarchy cycle."},
    )
    assert cycle.status_code == 422, cycle.text

    retire_parent = client.post(
        f"{base}/items/{parent_id}/versions", headers=headers,
        json={"display_name": "Parent", "parent_item_id": None, "effective_from": future.isoformat(), "is_active": False, "change_reason": "Attempt to retire a parent with an active child."},
    )
    assert retire_parent.status_code == 409, retire_parent.text


def test_reference_data_company_scope_and_category_controls(api_context):
    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    base = f"/api/v1/companies/{company_id}/reference-data"

    category = client.post(
        f"{base}/categories", headers=headers,
        json={"code": "LOCKED_LIST", "name": "Locked list", "owner_module": "test", "allow_custom_values": False},
    )
    assert category.status_code == 201, category.text

    rejected = client.post(
        f"{base}/categories/{category.json()['id']}/items", headers=headers,
        json={"code": "VALUE", "display_name": "Value", "change_reason": "Attempt custom value."},
    )
    assert rejected.status_code == 403

    foreign_company = str(uuid.uuid4())
    hidden = client.get(
        f"/api/v1/companies/{foreign_company}/reference-data/categories",
        headers=headers,
    )
    # The API deliberately hides companies where the user has no membership.
    assert hidden.status_code == 404


# DM-014: document identity and file-storage metadata are separated from
# physical files, with company-safe relationships and storage-copy controls.
def test_document_metadata_storage_and_attachment_constraints(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    user_id = uuid.UUID(api_context["user_id"])
    now = datetime.now(timezone.utc)
    checksum = "a" * 64

    with SessionLocal() as db:
        document = Document(
            company_id=company_id,
            title="Excavator inspection photograph",
            description="Original evidence image.",
            confidentiality="internal",
            status="active",
            created_by_user_id=user_id,
        )
        db.add(document)
        db.flush()

        version = DocumentVersion(
            company_id=company_id,
            document_id=document.id,
            version_number=1,
            original_filename="inspection.jpg",
            mime_type="image/jpeg",
            file_size_bytes=1024,
            sha256_checksum=checksum,
            upload_status="verified",
            change_reason="Initial original evidence file.",
            created_by_user_id=user_id,
            uploaded_by_user_id=user_id,
            uploaded_at=now,
        )
        location = DocumentStorageLocation(
            company_id=company_id,
            code="PRIMARY_LOCAL",
            name="Primary local document storage",
            storage_type="local",
            provider_code="local_filesystem",
            encryption_status="encrypted",
            health_status="available",
            last_health_check_at=now,
            is_primary=True,
            is_active=True,
            created_by_user_id=user_id,
        )
        db.add_all([version, location])
        db.flush()

        copy = DocumentStorageCopy(
            company_id=company_id,
            document_version_id=version.id,
            storage_location_id=location.id,
            storage_key="objects/aa/aa/inspection.jpg",
            copy_role="primary",
            replication_status="verified",
            checksum_verified_at=now,
            last_verified_at=now,
        )
        attachment = DocumentAttachment(
            company_id=company_id,
            document_id=document.id,
            document_version_id=version.id,
            target_record_type="project",
            target_record_id=uuid.uuid4(),
            attachment_purpose="inspection_evidence",
            description="Inspection evidence attached to a project record.",
            attached_by_user_id=user_id,
        )
        db.add_all([copy, attachment])
        db.flush()

        # A company can have only one active primary storage location.
        with pytest.raises(IntegrityError):
            with db.begin_nested():
                db.add(DocumentStorageLocation(
                    company_id=company_id,
                    code="SECOND_PRIMARY",
                    name="Invalid second primary location",
                    storage_type="nas",
                    provider_code="company_nas",
                    is_primary=True,
                    is_active=True,
                    created_by_user_id=user_id,
                ))
                db.flush()

        secondary = DocumentStorageLocation(
            company_id=company_id,
            code="SECONDARY_NAS",
            name="Secondary NAS storage",
            storage_type="nas",
            provider_code="company_nas",
            encryption_status="encrypted",
            health_status="available",
            is_primary=False,
            is_active=True,
            created_by_user_id=user_id,
        )
        db.add(secondary)
        db.flush()

        # One version cannot have two live primary copies.
        with pytest.raises(IntegrityError):
            with db.begin_nested():
                db.add(DocumentStorageCopy(
                    company_id=company_id,
                    document_version_id=version.id,
                    storage_location_id=secondary.id,
                    storage_key="objects/aa/aa/second-primary.jpg",
                    copy_role="primary",
                    replication_status="available",
                ))
                db.flush()

        # Storage keys are relative and may not traverse parent directories.
        with pytest.raises(IntegrityError):
            with db.begin_nested():
                db.add(DocumentStorageCopy(
                    company_id=company_id,
                    document_version_id=version.id,
                    storage_location_id=secondary.id,
                    storage_key="../outside/inspection.jpg",
                    copy_role="replica",
                    replication_status="available",
                ))
                db.flush()

        # Stored/verified versions must have file size, MIME type and SHA-256.
        with pytest.raises(IntegrityError):
            with db.begin_nested():
                db.add(DocumentVersion(
                    company_id=company_id,
                    document_id=document.id,
                    version_number=2,
                    original_filename="broken.pdf",
                    mime_type="application/pdf",
                    file_size_bytes=200,
                    sha256_checksum=None,
                    upload_status="verified",
                    change_reason="Invalid incomplete file metadata.",
                    created_by_user_id=user_id,
                ))
                db.flush()

        # The same active document link cannot be duplicated.
        with pytest.raises(IntegrityError):
            with db.begin_nested():
                db.add(DocumentAttachment(
                    company_id=company_id,
                    document_id=document.id,
                    document_version_id=version.id,
                    target_record_type="project",
                    target_record_id=attachment.target_record_id,
                    attachment_purpose="duplicate_link",
                    attached_by_user_id=user_id,
                ))
                db.flush()

        db.commit()


def test_document_attachment_cannot_reference_another_documents_version(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    user_id = uuid.UUID(api_context["user_id"])

    with SessionLocal() as db:
        first = Document(
            company_id=company_id, title="First document",
            confidentiality="internal", created_by_user_id=user_id,
        )
        second = Document(
            company_id=company_id, title="Second document",
            confidentiality="internal", created_by_user_id=user_id,
        )
        db.add_all([first, second])
        db.flush()
        version = DocumentVersion(
            company_id=company_id,
            document_id=second.id,
            version_number=1,
            original_filename="second.pdf",
            upload_status="pending_upload",
            change_reason="Initial pending file registration.",
            created_by_user_id=user_id,
        )
        db.add(version)
        db.flush()

        with pytest.raises(IntegrityError):
            with db.begin_nested():
                db.add(DocumentAttachment(
                    company_id=company_id,
                    document_id=first.id,
                    document_version_id=version.id,
                    target_record_type="project",
                    target_record_id=uuid.uuid4(),
                    attachment_purpose="invalid_cross_document_version",
                    attached_by_user_id=user_id,
                ))
                db.flush()
        db.commit()


# Synchronisation foundation: company and entity revisions, durable outbox,
# conflict preservation, and GM desktop delivery/acknowledgement cursors.
def test_sync_and_review_event_tables_are_protected_as_append_only(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    actor_id = uuid.UUID(api_context["user_id"])

    with SessionLocal() as db:
        project = Project(
            company_id=company_id,
            code=f"SYNC-APPEND-{uuid.uuid4().hex[:8].upper()}",
            name="Append-only regression project",
        )
        db.add(project)
        db.flush()
        event = record_sync_outbox_event(
            db,
            company_id=company_id,
            entity_type="project",
            entity_id=project.id,
            operation_type="create",
            payload={"name": "Append-only regression"},
            actor_user_id=actor_id,
        )
        db.commit()
        event_id = event.id

        with pytest.raises(IntegrityError):
            with db.begin_nested():
                db.execute(
                    text("UPDATE sync_outbox_events SET payload = '{}'::jsonb WHERE id = :id"),
                    {"id": event_id},
                )

        with pytest.raises(IntegrityError):
            with db.begin_nested():
                db.execute(
                    text("DELETE FROM sync_outbox_events WHERE id = :id"),
                    {"id": event_id},
                )

        protected_tables = set(db.execute(text(
            "SELECT event_object_table FROM information_schema.triggers "
            "WHERE trigger_schema = 'public' AND trigger_name IN ("
            "'trg_sync_outbox_events_append_only', "
            "'trg_attendance_review_events_append_only', "
            "'trg_overtime_review_events_append_only')"
        )).scalars())
        assert protected_tables == {
            "sync_outbox_events",
            "attendance_review_events",
            "overtime_review_events",
        }


def test_sync_outbox_assigns_monotonic_company_and_entity_revisions(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    actor_id = uuid.UUID(api_context["user_id"])
    now = datetime.now(timezone.utc)

    with SessionLocal() as db:
        project = Project(
            company_id=company_id,
            code=f"SYNC-REV-{uuid.uuid4().hex[:8].upper()}",
            name="Revision regression project",
        )
        db.add(project)
        db.flush()
        entity_id = project.id
        first = record_sync_outbox_event(
            db, company_id=company_id, entity_type="Project",
            entity_id=entity_id, operation_type="create",
            payload={"name": "Initial project"}, actor_user_id=actor_id,
            occurred_at=now,
        )
        second = record_sync_outbox_event(
            db, company_id=company_id, entity_type="project",
            entity_id=entity_id, operation_type="update",
            payload={"name": "Updated project"}, actor_user_id=actor_id,
            occurred_at=now + timedelta(seconds=1),
        )
        deleted = record_sync_outbox_event(
            db, company_id=company_id, entity_type="project",
            entity_id=entity_id, operation_type="delete",
            payload={"deleted": True}, actor_user_id=actor_id,
            occurred_at=now + timedelta(seconds=2),
        )
        db.commit()

        assert [first.company_revision, second.company_revision, deleted.company_revision] == [1, 2, 3]
        assert [first.entity_revision, second.entity_revision, deleted.entity_revision] == [1, 2, 3]
        assert deleted.is_tombstone is True


def test_sync_inbound_change_is_idempotently_accepted_into_outbox(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    user_id = uuid.UUID(api_context["user_id"])
    membership_id = uuid.UUID(api_context["membership_id"])
    device_id = uuid.uuid4()
    entity_id = uuid.uuid4()
    now = datetime.now(timezone.utc)
    payload = {"status": "updated_offline"}

    with SessionLocal() as db:
        device = SyncDevice(
            id=device_id, company_id=company_id, membership_id=membership_id,
            installation_id=uuid.uuid4(), device_name="Test GM device",
            device_type="gm_desktop", platform="Linux", app_version="test",
            device_token_hash="b" * 64,
        )
        db.add(device)
        db.flush()
        change = SyncChange(
            company_id=company_id, device_id=device_id,
            change_id=uuid.uuid4(), actor_user_id=user_id,
            origin_user_id=user_id, entity_type="project", entity_id=entity_id,
            operation_type="update", occurred_at=now, base_revision=1,
            payload=payload, status="received",
        )
        db.add(change)
        db.flush()

        event = record_sync_outbox_event(
            db, company_id=company_id, entity_type="project",
            entity_id=entity_id, operation_type="update", payload=payload,
            actor_user_id=user_id, occurred_at=now,
            origin_device_id=device_id, source_change_id=change.id,
        )
        retry = record_sync_outbox_event(
            db, company_id=company_id, entity_type="project",
            entity_id=entity_id, operation_type="update", payload=payload,
            actor_user_id=user_id, occurred_at=now,
            origin_device_id=device_id, source_change_id=change.id,
        )
        db.commit()

        assert event.id == retry.id
        assert event.company_revision == 1
        assert change.status == "accepted"
        assert change.processed_at is not None


def test_sync_conflict_is_preserved_without_overwriting_inbound_change(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    user_id = uuid.UUID(api_context["user_id"])
    membership_id = uuid.UUID(api_context["membership_id"])
    device_id = uuid.uuid4()
    entity_id = uuid.uuid4()
    now = datetime.now(timezone.utc)

    with SessionLocal() as db:
        device = SyncDevice(
            id=device_id, company_id=company_id, membership_id=membership_id,
            installation_id=uuid.uuid4(), device_name="Conflict test device",
            device_type="gm_desktop", platform="Linux", app_version="test",
            device_token_hash="c" * 64,
        )
        db.add(device)
        db.flush()
        change = SyncChange(
            company_id=company_id, device_id=device_id,
            change_id=uuid.uuid4(), actor_user_id=user_id,
            origin_user_id=user_id, entity_type="project", entity_id=entity_id,
            operation_type="update", occurred_at=now, base_revision=4,
            payload={"priority": "high"}, status="received",
        )
        db.add(change)
        db.flush()
        conflict = record_sync_conflict(
            db, company_id=company_id, sync_change_id=change.id,
            conflict_type="concurrent_update", server_revision=5,
            details={"reason": "The project was changed centrally while this device was offline."},
        )
        db.commit()

        assert conflict.status == "open"
        assert conflict.base_revision == 4
        assert conflict.server_revision == 5
        assert change.status == "conflict"


def test_gm_device_pulls_pages_and_acknowledges_only_delivered_revisions(api_context, monkeypatch):
    # This test isolates cursor/pagination behaviour. Snapshot entitlement is
    # covered separately and is not the subject of this regression.
    monkeypatch.setattr(
        "app.api.sync.require_current_gm_snapshot_entitlement",
        lambda db, *, device, auth: None,
    )
    company_id = uuid.UUID(api_context["company"]["id"])
    user_id = uuid.UUID(api_context["user_id"])
    device_credential = "gm-sync-device-credential-2026-0001"
    registration = client.post(
        f"/api/v1/sync/companies/{company_id}/devices",
        headers=api_context["headers"],
        json={
            "installation_id": str(uuid.uuid4()),
            "device_name": "GM Linux test replica",
            "device_type": "gm_desktop",
            "platform": "Linux",
            "app_version": "test",
            "device_credential": device_credential,
        },
    )
    assert registration.status_code == 201, registration.text
    device_id = registration.json()["id"]
    device_headers = {
        **api_context["headers"],
        "X-Sync-Device-Token": device_credential,
    }

    with SessionLocal() as db:
        project = Project(
            company_id=company_id,
            code=f"SYNC-PULL-{uuid.uuid4().hex[:8].upper()}",
            name="GM delta regression project",
        )
        db.add(project)
        db.flush()
        entity_id = project.id
        now = datetime.now(timezone.utc)
        record_sync_outbox_event(
            db, company_id=company_id, entity_type="project",
            entity_id=entity_id, operation_type="create",
            payload={"name": "First event"}, actor_user_id=user_id,
            occurred_at=now,
        )
        record_sync_outbox_event(
            db, company_id=company_id, entity_type="project",
            entity_id=entity_id, operation_type="update",
            payload={"name": "Second event"}, actor_user_id=user_id,
            occurred_at=now + timedelta(seconds=1),
        )
        db.commit()

    first_page = client.get(
        f"/api/v1/sync/devices/{device_id}/changes",
        headers=device_headers,
        params={"limit": 1},
    )
    assert first_page.status_code == 200, first_page.text
    assert first_page.json()["through_revision"] == 1
    assert first_page.json()["has_more"] is True
    assert len(first_page.json()["changes"]) == 1

    second_page = client.get(
        f"/api/v1/sync/devices/{device_id}/changes",
        headers=device_headers,
        params={"after_revision": 1, "limit": 1},
    )
    assert second_page.status_code == 200, second_page.text
    assert second_page.json()["through_revision"] == 2
    assert second_page.json()["has_more"] is False

    too_far = client.post(
        f"/api/v1/sync/devices/{device_id}/acknowledge",
        headers=device_headers,
        json={"through_revision": 3},
    )
    assert too_far.status_code == 422

    acknowledged = client.post(
        f"/api/v1/sync/devices/{device_id}/acknowledge",
        headers=device_headers,
        json={"through_revision": 2},
    )
    assert acknowledged.status_code == 200, acknowledged.text
    assert acknowledged.json()["last_acknowledged_revision"] == 2

    backwards = client.post(
        f"/api/v1/sync/devices/{device_id}/acknowledge",
        headers=device_headers,
        json={"through_revision": 1},
    )
    assert backwards.status_code == 409

    empty = client.get(
        f"/api/v1/sync/devices/{device_id}/changes",
        headers=device_headers,
    )
    assert empty.status_code == 200
    assert empty.json()["changes"] == []



def test_gm_delta_resolves_task_contributor_for_recipient_and_redacts_actor(
    api_context, monkeypatch
):
    company_id = uuid.UUID(api_context["company"]["id"])
    headers = api_context["headers"]
    suffix = uuid.uuid4().hex[:10].upper()
    today = date.today()

    project = client.post(
        f"/api/v1/companies/{company_id}/projects",
        headers=headers,
        json={"code": f"GM-CHILD-{suffix}", "name": "GM child delivery test"},
    )
    assert project.status_code == 201, project.text
    project_id = project.json()["id"]

    task = client.post(
        f"/api/v1/companies/{company_id}/projects/{project_id}/tasks",
        headers=headers,
        json={
            "task_code": f"GM-TASK-{suffix}",
            "title": "Test recipient-specific contributor delivery",
            "category_code": "field_preparation",
            "approval_required": False,
            "verification_required": False,
            "planned_start_date": today.isoformat(),
            "target_completion_date": (today + timedelta(days=7)).isoformat(),
        },
    )
    assert task.status_code == 201, task.text
    task_id = task.json()["id"]

    with SessionLocal() as db:
        employee = Employee(
            company_id=company_id,
            employee_number=f"GM-EMP-{suffix}",
            first_name="Sync",
            last_name="Worker",
            is_active=True,
        )
        db.add(employee)
        db.commit()
        employee_id = employee.id

        employees_read_id = db.scalar(
            select(Permission.id).where(Permission.code == "employees.read")
        )
        db.execute(
            delete(RolePermission).where(
                RolePermission.role_id == uuid.UUID(api_context["role_id"]),
                RolePermission.permission_id == employees_read_id,
            )
        )
        db.commit()

    contributor = client.post(
        f"/api/v1/companies/{company_id}/projects/{project_id}/tasks/{task_id}/contributors",
        headers=headers,
        json={
            "employee_id": str(employee_id),
            "contribution_role": "Sensitive role text",
            "notes": "Sensitive contributor notes",
        },
    )
    assert contributor.status_code == 201, contributor.text

    credential = "gm-child-delivery-credential-2026-0001"
    registration = client.post(
        f"/api/v1/sync/companies/{company_id}/devices",
        headers=headers,
        json={
            "installation_id": str(uuid.uuid4()),
            "device_name": "GM child delivery test",
            "device_type": "gm_desktop",
            "platform": "Linux",
            "app_version": "test",
            "device_credential": credential,
        },
    )
    assert registration.status_code == 201, registration.text

    # Exercise recipient projection independently of snapshot installation.
    # Parent ordering and snapshot entitlement have their own dedicated guards.
    monkeypatch.setattr(
        "app.api.sync.require_current_gm_snapshot_entitlement",
        lambda db, *, device, auth: None,
    )
    monkeypatch.setattr(
        "app.api.sync._gm_installed_task_ids",
        lambda db, *, device: (
            {uuid.UUID(task_id)} if device.last_acknowledged_revision else set()
        ),
    )
    device_headers = {**headers, "X-Sync-Device-Token": credential}
    parent_page = client.get(
        f"/api/v1/sync/devices/{registration.json()['id']}/changes",
        headers=device_headers,
        params={"limit": 500},
    )
    assert parent_page.status_code == 200, parent_page.text
    task_event = next(
        item for item in parent_page.json()["changes"]
        if item["entity_type"] == "task"
    )
    assert task_event["actor_user_id"] is None
    assert not any(
        item["entity_type"] == "task_contributor"
        for item in parent_page.json()["changes"]
    )
    assert parent_page.json()["has_more"] is True

    parent_ack = client.post(
        f"/api/v1/sync/devices/{registration.json()['id']}/acknowledge",
        headers=device_headers,
        json={"through_revision": parent_page.json()["through_revision"]},
    )
    assert parent_ack.status_code == 200, parent_ack.text

    child_page = client.get(
        f"/api/v1/sync/devices/{registration.json()['id']}/changes",
        headers=device_headers,
        params={"limit": 500},
    )
    assert child_page.status_code == 200, child_page.text
    contributor_event = next(
        item for item in child_page.json()["changes"]
        if item["entity_type"] == "task_contributor"
    )
    assert contributor_event["payload"]["id"] == contributor.json()["id"]
    assert contributor_event["payload"]["employee_id"] is None
    assert contributor_event["payload"]["employee_visibility"] == "restricted"
    assert contributor_event["actor_user_id"] is None
    assert "notes" not in contributor_event["payload"]
    assert "contribution_role" not in contributor_event["payload"]
    assert "end_reason" not in contributor_event["payload"]


def test_device_connection_permission_alone_cannot_pull_full_company_replica(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    role_id = uuid.UUID(api_context["role_id"])
    credential = "limited-sync-device-credential-2026-0001"

    with SessionLocal() as db:
        replica_permission_id = db.scalar(
            select(Permission.id).where(
                Permission.code == "sync.replica.full"
            )
        )
        assert replica_permission_id is not None
        db.execute(
            delete(RolePermission).where(
                RolePermission.role_id == role_id,
                RolePermission.permission_id == replica_permission_id,
            )
        )
        db.commit()

    registration = client.post(
        f"/api/v1/sync/companies/{company_id}/devices",
        headers=api_context["headers"],
        json={
            "installation_id": str(uuid.uuid4()),
            "device_name": "Limited sync test device",
            "device_type": "gm_desktop",
            "platform": "Linux",
            "app_version": "test",
            "device_credential": credential,
        },
    )
    assert registration.status_code == 201, registration.text

    pull = client.get(
        f"/api/v1/sync/devices/{registration.json()['id']}/changes",
        headers={
            **api_context["headers"],
            "X-Sync-Device-Token": credential,
        },
    )
    assert pull.status_code == 403, pull.text


def test_android_device_cannot_pull_unscoped_company_outbox(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    credential = "android-sync-device-credential-2026-0001"
    registration = client.post(
        f"/api/v1/sync/companies/{company_id}/devices",
        headers=api_context["headers"],
        json={
            "installation_id": str(uuid.uuid4()),
            "device_name": "Android Team Clerk test device",
            "device_type": "android",
            "platform": "Android",
            "app_version": "test",
            "device_credential": credential,
        },
    )
    assert registration.status_code == 201, registration.text
    device_id = registration.json()["id"]
    response = client.get(
        f"/api/v1/sync/devices/{device_id}/changes",
        headers={
            **api_context["headers"],
            "X-Sync-Device-Token": credential,
        },
    )
    assert response.status_code == 403


# DM-004: core machinery identity, ownership, location, status and meter history.
def test_machinery_core_identity_and_history_constraints(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    user_id = uuid.UUID(api_context["user_id"])
    now = datetime.now(timezone.utc)
    today = now.date()

    with SessionLocal() as db:
        category = MachineryCategory(
            company_id=company_id,
            code="HEAVY_MACHINERY",
            name="Heavy machinery",
            requires_operator=True,
            requires_prestart_inspection=True,
            created_by_user_id=user_id,
        )
        db.add(category)
        db.flush()

        machinery_type = MachineryType(
            company_id=company_id,
            category_id=category.id,
            code="EXCAVATOR",
            name="Excavator",
            meter_type="hour_meter",
            requires_operator_authorisation=True,
            requires_prestart_inspection=True,
            created_by_user_id=user_id,
        )
        db.add(machinery_type)
        db.flush()

        asset = MachineryAsset(
            company_id=company_id,
            asset_code="EXC-001",
            name="Main excavator",
            machinery_type_id=machinery_type.id,
            manufacturer="Caterpillar",
            model="320D",
            serial_number="CAT-320D-TEST-001",
            lifecycle_status="active",
            created_by_user_id=user_id,
        )
        db.add(asset)
        db.flush()

        ownership = MachineryOwnershipPeriod(
            company_id=company_id,
            machinery_asset_id=asset.id,
            ownership_type="owned",
            owner_name="SPETD Ltd",
            start_date=today,
            recorded_by_user_id=user_id,
        )
        location = ProjectLocation(
            company_id=company_id,
            code="WORKSHOP",
            name="Main workshop",
            physical_description="Camp 1 workshop area",
            recorded_by_user_id=user_id,
        )
        db.add_all([ownership, location])
        db.flush()

        lifecycle_event = MachineryLifecycleEvent(
            company_id=company_id,
            machinery_asset_id=asset.id,
            status="active",
            effective_at=now,
            reason="Initial asset commissioning record.",
            recorded_by_user_id=user_id,
        )
        location_event = MachineryLocationEvent(
            company_id=company_id,
            machinery_asset_id=asset.id,
            event_type="arrival",
            to_location_id=location.id,
            effective_at=now,
            reason="Initial machine location registration.",
            recorded_by_user_id=user_id,
        )
        status_event = MachineryOperationalStatusEvent(
            company_id=company_id,
            machinery_asset_id=asset.id,
            status="available",
            effective_at=now,
            reason="Initial operational status assessment.",
            recorded_by_user_id=user_id,
        )
        meter = MachineryMeterReading(
            company_id=company_id,
            machinery_asset_id=asset.id,
            meter_type="hour_meter",
            reading_value=Decimal("1250.50"),
            unit="hours",
            reading_at=now,
            source="manual",
            recorded_by_user_id=user_id,
        )
        db.add_all([lifecycle_event, location_event, status_event, meter])
        db.flush()

        assert asset.asset_code == "EXC-001"
        assert machinery_type.category_id == category.id
        assert meter.reading_value == Decimal("1250.50")

        with pytest.raises(IntegrityError):
            with db.begin_nested():
                db.add(MachineryOwnershipPeriod(
                    company_id=company_id,
                    machinery_asset_id=asset.id,
                    ownership_type="owned",
                    owner_name="SPETD Ltd",
                    start_date=today,
                    recorded_by_user_id=user_id,
                ))
                db.flush()

        with pytest.raises(IntegrityError):
            with db.begin_nested():
                db.add(MachineryAsset(
                    company_id=company_id,
                    asset_code="EXC-002",
                    name="Duplicate serial test",
                    machinery_type_id=machinery_type.id,
                    serial_number="CAT-320D-TEST-001",
                    created_by_user_id=user_id,
                ))
                db.flush()

        with pytest.raises(IntegrityError):
            with db.begin_nested():
                db.add(MachineryMeterReading(
                    company_id=company_id,
                    machinery_asset_id=asset.id,
                    meter_type="hour_meter",
                    reading_value=Decimal("-1"),
                    unit="hours",
                    reading_at=now + timedelta(minutes=1),
                    source="manual",
                    recorded_by_user_id=user_id,
                ))
                db.flush()

        with pytest.raises(IntegrityError):
            with db.begin_nested():
                db.add(MachineryOperationalStatusEvent(
                    company_id=company_id,
                    machinery_asset_id=asset.id,
                    status="running_fast_and_loose",
                    effective_at=now + timedelta(minutes=1),
                    reason="Invalid status should be rejected.",
                    recorded_by_user_id=user_id,
                ))
                db.flush()

        db.commit()



def test_machinery_project_and_operator_assignments_require_valid_links(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    user_id = uuid.UUID(api_context["user_id"])
    now = datetime.now(timezone.utc)

    with SessionLocal() as db:
        category = MachineryCategory(
            company_id=company_id, code="VEHICLES", name="Vehicles",
            created_by_user_id=user_id,
        )
        db.add(category)
        db.flush()
        machinery_type = MachineryType(
            company_id=company_id, category_id=category.id,
            code="EXCAVATOR", name="Excavator", meter_type="hour_meter",
            requires_operator_authorisation=True, created_by_user_id=user_id,
        )
        db.add(machinery_type)
        db.flush()
        asset = MachineryAsset(
            company_id=company_id, asset_code="EXC-ASSIGN-01",
            name="Assignment test excavator", machinery_type_id=machinery_type.id,
            created_by_user_id=user_id,
        )
        operator = Employee(
            company_id=company_id, employee_number="LAB901",
            first_name="Operator", last_name="One", is_active=True,
        )
        trainee = Employee(
            company_id=company_id, employee_number="LAB902",
            first_name="Trainee", last_name="Two", is_active=True,
        )
        project_one = Project(
            company_id=company_id, code="MACH-P1", name="Machinery project one",
            status="planned", priority="normal", is_active=True,
        )
        project_two = Project(
            company_id=company_id, code="MACH-P2", name="Machinery project two",
            status="planned", priority="normal", is_active=True,
        )
        db.add_all([asset, operator, trainee, project_one, project_two])
        db.flush()

        definition = AuthorisationDefinition(
            company_id=company_id, code="EXCAVATOR_OPERATOR",
            name="Excavator operator", scope_type="equipment_type",
            description="Authority to operate the excavator type.", is_active=True,
        )
        db.add(definition)
        db.flush()

        operator_grant = EmployeeOperationalAuthorisation(
            company_id=company_id, employee_id=operator.id,
            authorisation_definition_id=definition.id,
            scope_type="equipment_type", scope_code="EXCAVATOR",
            authorisation_level="A", effective_start_date=date.today(),
            grant_reason="Test authorisation grant.", granted_at=now,
            granted_by_user_id=user_id, status="active",
        )
        trainee_grant = EmployeeOperationalAuthorisation(
            company_id=company_id, employee_id=trainee.id,
            authorisation_definition_id=definition.id,
            scope_type="equipment_type", scope_code="EXCAVATOR",
            authorisation_level="A", effective_start_date=date.today(),
            grant_reason="Test supervisor authorisation grant.", granted_at=now,
            granted_by_user_id=user_id, status="active",
        )
        db.add_all([operator_grant, trainee_grant])
        db.flush()

        requirement = MachineryTypeAuthorisationRequirement(
            company_id=company_id, machinery_type_id=machinery_type.id,
            authorisation_definition_id=definition.id,
            minimum_authorisation_level="A", is_required=True,
            created_by_user_id=user_id,
        )
        project_assignment = MachineryProjectAssignment(
            company_id=company_id, machinery_asset_id=asset.id,
            project_id=project_one.id, start_at=now,
            assigned_by_user_id=user_id,
        )
        independent_assignment = MachineryOperatorAssignment(
            company_id=company_id, machinery_asset_id=asset.id,
            employee_id=operator.id, assignment_type="independent",
            authorisation_id=operator_grant.id, start_at=now,
            assigned_by_user_id=user_id,
        )
        supervised_assignment = MachineryOperatorAssignment(
            company_id=company_id, machinery_asset_id=asset.id,
            employee_id=trainee.id, assignment_type="supervised",
            supervisor_employee_id=operator.id,
            supervisor_authorisation_id=operator_grant.id,
            start_at=now, assigned_by_user_id=user_id,
        )
        db.add_all([requirement, project_assignment, independent_assignment, supervised_assignment])
        db.flush()

        with pytest.raises(IntegrityError):
            with db.begin_nested():
                db.add(MachineryProjectAssignment(
                    company_id=company_id, machinery_asset_id=asset.id,
                    project_id=project_two.id, start_at=now + timedelta(minutes=1),
                    assigned_by_user_id=user_id,
                ))
                db.flush()

        with pytest.raises(IntegrityError):
            with db.begin_nested():
                db.add(MachineryOperatorAssignment(
                    company_id=company_id, machinery_asset_id=asset.id,
                    employee_id=trainee.id, assignment_type="supervised",
                    supervisor_employee_id=operator.id,
                    supervisor_authorisation_id=trainee_grant.id,
                    start_at=now + timedelta(minutes=1),
                    assigned_by_user_id=user_id,
                ))
                db.flush()

        db.commit()
        assert requirement.machinery_type_id == machinery_type.id
        assert project_assignment.project_id == project_one.id
        assert independent_assignment.authorisation_id == operator_grant.id
        assert supervised_assignment.supervisor_authorisation_id == operator_grant.id



def test_machinery_maintenance_plan_and_event_constraints(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    user_id = uuid.UUID(api_context["user_id"])
    now = datetime.now(timezone.utc)
    today = now.date()

    with SessionLocal() as db:
        category = MachineryCategory(
            company_id=company_id, code="MAINTENANCE_TEST",
            name="Maintenance test category", created_by_user_id=user_id,
        )
        db.add(category)
        db.flush()
        machinery_type = MachineryType(
            company_id=company_id, category_id=category.id,
            code="GENERATOR", name="Generator", meter_type="hour_meter",
            created_by_user_id=user_id,
        )
        db.add(machinery_type)
        db.flush()
        asset = MachineryAsset(
            company_id=company_id, asset_code="GEN-001",
            name="Main generator", machinery_type_id=machinery_type.id,
            created_by_user_id=user_id,
        )
        db.add(asset)
        db.flush()

        plan = MachineryMaintenancePlan(
            company_id=company_id,
            plan_code="GEN-250H",
            name="250-hour generator service",
            machinery_type_id=machinery_type.id,
            maintenance_type="service",
            interval_type="operating_hours",
            interval_value=Decimal("250"),
            warning_threshold=Decimal("25"),
            effective_start_date=today,
            is_active=True,
            created_by_user_id=user_id,
        )
        db.add(plan)
        db.flush()

        scheduled = MachineryMaintenanceEvent(
            company_id=company_id,
            machinery_asset_id=asset.id,
            maintenance_plan_id=plan.id,
            status="scheduled",
            due_meter_type="hour_meter",
            due_meter_value=Decimal("1500"),
            created_by_user_id=user_id,
            notes="Schedule from the 250-hour service interval.",
        )
        db.add(scheduled)
        db.flush()

        with pytest.raises(IntegrityError):
            with db.begin_nested():
                db.add(MachineryMaintenancePlan(
                    company_id=company_id,
                    plan_code="BAD-SCOPE",
                    name="Invalid plan scope",
                    machinery_type_id=machinery_type.id,
                    machinery_asset_id=asset.id,
                    maintenance_type="service",
                    interval_type="calendar_days",
                    interval_value=Decimal("30"),
                    effective_start_date=today,
                    created_by_user_id=user_id,
                ))
                db.flush()

        with pytest.raises(IntegrityError):
            with db.begin_nested():
                db.add(MachineryMaintenancePlan(
                    company_id=company_id,
                    plan_code="BAD-INTERVAL",
                    name="Invalid zero interval",
                    machinery_type_id=machinery_type.id,
                    maintenance_type="service",
                    interval_type="operating_hours",
                    interval_value=Decimal("0"),
                    effective_start_date=today,
                    created_by_user_id=user_id,
                ))
                db.flush()

        with pytest.raises(IntegrityError):
            with db.begin_nested():
                db.add(MachineryMaintenanceEvent(
                    company_id=company_id,
                    machinery_asset_id=asset.id,
                    status="scheduled",
                    created_by_user_id=user_id,
                ))
                db.flush()

        with pytest.raises(IntegrityError):
            with db.begin_nested():
                db.add(MachineryMaintenanceEvent(
                    company_id=company_id,
                    machinery_asset_id=asset.id,
                    status="completed",
                    due_at=now,
                    created_by_user_id=user_id,
                ))
                db.flush()

        with pytest.raises(IntegrityError):
            with db.begin_nested():
                db.add(MachineryMaintenanceEvent(
                    company_id=company_id,
                    machinery_asset_id=asset.id,
                    status="in_progress",
                    due_at=now,
                    created_by_user_id=user_id,
                ))
                db.flush()

        with pytest.raises(IntegrityError):
            with db.begin_nested():
                db.add(MachineryMaintenanceEvent(
                    company_id=company_id,
                    machinery_asset_id=asset.id,
                    status="deferred",
                    due_at=now,
                    created_by_user_id=user_id,
                ))
                db.flush()

        db.commit()
        assert scheduled.maintenance_plan_id == plan.id
        assert scheduled.due_meter_value == Decimal("1500")



def test_machinery_inspection_defect_breakdown_and_repair_integrity(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    user_id = uuid.UUID(api_context["user_id"])
    now = datetime.now(timezone.utc)

    with SessionLocal() as db:
        category = MachineryCategory(
            company_id=company_id, code="WORKSHOP_TEST",
            name="Workshop test category", created_by_user_id=user_id,
        )
        db.add(category)
        db.flush()
        machinery_type = MachineryType(
            company_id=company_id, category_id=category.id,
            code="TEST_MACHINE", name="Test machine", meter_type="hour_meter",
            created_by_user_id=user_id,
        )
        db.add(machinery_type)
        db.flush()
        asset = MachineryAsset(
            company_id=company_id, asset_code="WORK-001",
            name="Workshop test machine", machinery_type_id=machinery_type.id,
            created_by_user_id=user_id,
        )
        other_asset = MachineryAsset(
            company_id=company_id, asset_code="WORK-002",
            name="Second test machine", machinery_type_id=machinery_type.id,
            created_by_user_id=user_id,
        )
        inspector = Employee(
            company_id=company_id, employee_number="WORK-EMP-01",
            first_name="Workshop", last_name="Inspector",
        )
        mechanic = Employee(
            company_id=company_id, employee_number="WORK-EMP-02",
            first_name="Workshop", last_name="Mechanic",
        )
        db.add_all([asset, other_asset, inspector, mechanic])
        db.flush()

        inspection = MachineryInspection(
            company_id=company_id, machinery_asset_id=asset.id,
            inspector_employee_id=inspector.id, inspection_type="post_breakdown",
            inspected_at=now, machine_condition="major_defects",
            outcome="defect_found", summary="Hydraulic hose leaking.",
            created_by_user_id=user_id,
        )
        breakdown = MachineryBreakdown(
            company_id=company_id, machinery_asset_id=asset.id,
            reported_by_employee_id=inspector.id, reported_at=now,
            description="Hydraulic hose failed during operation.",
            symptoms="Oil leak and loss of hydraulic pressure.",
            machine_stopped=True, safety_concern=True,
            status="reported", created_by_user_id=user_id,
        )
        db.add_all([inspection, breakdown])
        db.flush()

        defect = MachineryDefect(
            company_id=company_id, machinery_asset_id=asset.id,
            inspection_id=inspection.id, breakdown_id=breakdown.id,
            reported_by_employee_id=inspector.id,
            assigned_to_employee_id=mechanic.id, reported_at=now,
            category="hydraulic", severity="critical", safety_related=True,
            operation_restricted=True,
            description="Hydraulic hose ruptured and requires replacement.",
            immediate_action="Machine stopped and isolated.",
            created_by_user_id=user_id,
        )
        db.add(defect)
        db.flush()

        repair = MachineryRepair(
            company_id=company_id, machinery_asset_id=asset.id,
            breakdown_id=breakdown.id, repair_code="REP-0001",
            status="in_progress", priority="critical",
            diagnosis="Hydraulic hose failure.", started_at=now,
            created_by_user_id=user_id,
        )
        db.add(repair)
        db.flush()

        link = MachineryRepairDefect(
            company_id=company_id, repair_id=repair.id,
            defect_id=defect.id, machinery_asset_id=asset.id,
        )
        assignment = MachineryRepairAssignment(
            company_id=company_id, repair_id=repair.id,
            employee_id=mechanic.id, assigned_by_user_id=user_id,
            assigned_at=now, role="Mechanic",
        )
        progress = MachineryRepairProgressEvent(
            company_id=company_id, repair_id=repair.id,
            recorded_by_employee_id=mechanic.id,
            event_type="diagnosis", recorded_at=now,
            status_after="in_progress", notes="Confirmed failed hydraulic hose.",
        )
        db.add_all([link, assignment, progress])
        db.flush()

        # A defect cannot point to an inspection belonging to a different asset.
        with pytest.raises(IntegrityError):
            with db.begin_nested():
                db.add(MachineryDefect(
                    company_id=company_id, machinery_asset_id=other_asset.id,
                    inspection_id=inspection.id,
                    reported_by_employee_id=inspector.id, reported_at=now,
                    category="mechanical", severity="low",
                    description="Cross-asset inspection link must fail.",
                    created_by_user_id=user_id,
                ))
                db.flush()

        # A repair cannot be linked to a breakdown for a different asset.
        with pytest.raises(IntegrityError):
            with db.begin_nested():
                db.add(MachineryRepair(
                    company_id=company_id, machinery_asset_id=other_asset.id,
                    breakdown_id=breakdown.id, repair_code="REP-BAD-1",
                    created_by_user_id=user_id,
                ))
                db.flush()

        # A critical safety defect cannot be recorded without restricting use.
        with pytest.raises(IntegrityError):
            with db.begin_nested():
                db.add(MachineryDefect(
                    company_id=company_id, machinery_asset_id=asset.id,
                    reported_by_employee_id=inspector.id, reported_at=now,
                    category="safety", severity="critical", safety_related=True,
                    operation_restricted=False,
                    description="Unsafe defect must trigger restriction.",
                    created_by_user_id=user_id,
                ))
                db.flush()

        # Return to service requires explicit technical readiness evidence.
        with pytest.raises(IntegrityError):
            with db.begin_nested():
                db.add(MachineryRepair(
                    company_id=company_id, machinery_asset_id=asset.id,
                    repair_code="REP-BAD-2", status="returned_to_service",
                    created_by_user_id=user_id,
                ))
                db.flush()

        repair.status = "returned_to_service"
        repair.completed_at = now
        repair.work_performed = "Replaced hydraulic hose and pressure-tested the system."
        repair.readiness_outcome = "ready_with_restrictions"
        repair.restrictions = "Operate below the specified pressure until follow-up inspection."
        repair.test_results = "Pressure test passed; follow-up inspection scheduled."
        repair.returned_to_service_at = now
        repair.returned_to_service_by_employee_id = mechanic.id

        db.commit()
        assert link.machinery_asset_id == asset.id
        assert assignment.employee_id == mechanic.id
        assert progress.status_after == "in_progress"
        assert repair.readiness_outcome == "ready_with_restrictions"



def test_safety_hazard_stop_work_restriction_and_machine_status_integrity(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    user_id = uuid.UUID(api_context["user_id"])
    now = datetime.now(timezone.utc)

    with SessionLocal() as db:
        category = MachineryCategory(
            company_id=company_id, code="SAFETY_TEST",
            name="Safety test category", created_by_user_id=user_id,
        )
        db.add(category)
        db.flush()
        machinery_type = MachineryType(
            company_id=company_id, category_id=category.id,
            code="SAFETY_MACHINE", name="Safety test machine",
            meter_type="hour_meter", created_by_user_id=user_id,
        )
        db.add(machinery_type)
        db.flush()
        asset = MachineryAsset(
            company_id=company_id, asset_code="SAFE-001",
            name="Safety test machine", machinery_type_id=machinery_type.id,
            created_by_user_id=user_id,
        )
        reporter = Employee(
            company_id=company_id, employee_number="SAFE-EMP-01",
            first_name="Safety", last_name="Reporter",
        )
        db.add_all([asset, reporter])
        db.flush()

        hazard = SafetyHazard(
            company_id=company_id, hazard_code="HAZ-0001",
            reported_at=now, reported_by_employee_id=reporter.id,
            machinery_asset_id=asset.id, category="company_specific_machine_hazard",
            severity="critical", status="immediate_action",
            description="Hydraulic leak creates a serious operating hazard.",
            immediate_action="Machine stopped and isolated.",
            created_by_user_id=user_id,
        )
        db.add(hazard)
        db.flush()

        stop_action = SafetyStopWorkAction(
            company_id=company_id, action_code="STOP-0001",
            hazard_id=hazard.id, stopped_by_employee_id=reporter.id,
            stopped_at=now, scope_type="machine",
            reason="Unsafe hydraulic leak.",
            protective_measures="Engine stopped; keys secured; area marked.",
            status="active", created_by_user_id=user_id,
        )
        db.add(stop_action)
        db.flush()

        stop_target = SafetyStopWorkTarget(
            company_id=company_id, stop_work_action_id=stop_action.id,
            target_type="machine", machinery_asset_id=asset.id,
        )
        restriction = SafetyOperationalRestriction(
            company_id=company_id, restriction_code="REST-0001",
            hazard_id=hazard.id, stop_work_action_id=stop_action.id,
            restriction_type="machinery_prohibited", severity="critical",
            status="active", management_approval_required=True,
            reason="Do not operate until inspected and repaired.",
            controls="Keep machine isolated and keys controlled.",
            imposed_at=now, imposed_by_employee_id=reporter.id,
            created_by_user_id=user_id,
        )
        db.add_all([stop_target, restriction])
        db.flush()

        restriction_target = SafetyRestrictionTarget(
            company_id=company_id, restriction_id=restriction.id,
            target_type="machine", machinery_asset_id=asset.id,
        )
        db.add(restriction_target)
        db.flush()
        restricted_status = db.scalar(
            select(MachineryOperationalStatusEvent).where(
                MachineryOperationalStatusEvent.company_id == company_id,
                MachineryOperationalStatusEvent.safety_restriction_id == restriction.id,
            )
        )
        assert restricted_status is not None
        assert restricted_status.status == "restricted"

        # A target row must contain exactly the identifier matching its type.
        with pytest.raises(IntegrityError):
            with db.begin_nested():
                db.add(SafetyRestrictionTarget(
                    company_id=company_id, restriction_id=restriction.id,
                    target_type="machine", employee_id=reporter.id,
                ))
                db.flush()

        # A stop-work action cannot be resumed without named responsibility and evidence.
        with pytest.raises(IntegrityError):
            with db.begin_nested():
                db.add(SafetyStopWorkAction(
                    company_id=company_id, action_code="STOP-BAD-1",
                    stopped_by_employee_id=reporter.id, stopped_at=now,
                    scope_type="machine", reason="Missing restart evidence.",
                    status="resumed", created_by_user_id=user_id,
                ))
                db.flush()

        # A work stoppage requiring management approval cannot be resumed without it.
        with pytest.raises(IntegrityError):
            with db.begin_nested():
                db.add(SafetyStopWorkAction(
                    company_id=company_id, action_code="STOP-BAD-2",
                    stopped_by_employee_id=reporter.id, stopped_at=now,
                    scope_type="machine", reason="Management approval required.",
                    status="resumed", management_approval_required=True,
                    resumed_at=now, resumed_by_employee_id=reporter.id,
                    resume_notes="Restart requested without GM approval.",
                    created_by_user_id=user_id,
                ))
                db.flush()

        # Active machine restrictions block new operator assignments at database level.
        with pytest.raises(IntegrityError):
            with db.begin_nested():
                db.add(MachineryOperatorAssignment(
                    company_id=company_id, machinery_asset_id=asset.id,
                    employee_id=reporter.id, assignment_type="independent",
                    start_at=now, assigned_by_user_id=user_id,
                ))
                db.flush()

        # A restricted machine cannot be allocated to a project.
        project = Project(
            company_id=company_id, code="SAFE-PROJ",
            name="Safety restriction test project",
        )
        db.add(project)
        db.flush()
        with pytest.raises(IntegrityError):
            with db.begin_nested():
                db.add(MachineryProjectAssignment(
                    company_id=company_id, machinery_asset_id=asset.id,
                    project_id=project.id, start_at=now,
                    assigned_by_user_id=user_id,
                ))
                db.flush()

        # A machine cannot be marked available while its restriction is active.
        with pytest.raises(IntegrityError):
            with db.begin_nested():
                db.add(MachineryOperationalStatusEvent(
                    company_id=company_id, machinery_asset_id=asset.id,
                    status="available", effective_at=now,
                    reason="Must be blocked by active restriction.",
                    recorded_by_user_id=user_id,
                ))
                db.flush()

        # Repair completion cannot override an active safety restriction.
        with pytest.raises(IntegrityError):
            with db.begin_nested():
                db.add(MachineryRepair(
                    company_id=company_id, machinery_asset_id=asset.id,
                    repair_code="SAFE-RETURN-BLOCKED", status="returned_to_service",
                    started_at=now, completed_at=now, returned_to_service_at=now,
                    returned_to_service_by_employee_id=reporter.id,
                    readiness_outcome="ready", created_by_user_id=user_id,
                ))
                db.flush()

        # A restriction cannot be cleared without a decision maker and written clearance.
        with pytest.raises(IntegrityError):
            with db.begin_nested():
                db.add(SafetyOperationalRestriction(
                    company_id=company_id, restriction_code="REST-BAD-1",
                    restriction_type="machinery_prohibited", severity="high",
                    status="cleared", reason="Invalid clearance.", imposed_at=now,
                    imposed_by_employee_id=reporter.id,
                    created_by_user_id=user_id,
                ))
                db.flush()

        # A restriction requiring GM approval cannot be cleared by evidence alone.
        with pytest.raises(IntegrityError):
            with db.begin_nested():
                restriction.status = "cleared"
                restriction.cleared_at = now
                restriction.cleared_by_user_id = user_id
                restriction.clearance_notes = "Inspection and repair verified."
                db.flush()

        restriction.status = "cleared"
        restriction.cleared_at = now
        restriction.cleared_by_user_id = user_id
        restriction.clearance_notes = "Inspection and repair verified."
        restriction.management_approved_by_user_id = user_id
        restriction.management_approved_at = now
        db.flush()
        available_status = MachineryOperationalStatusEvent(
            company_id=company_id, machinery_asset_id=asset.id,
            status="available", safety_restriction_id=None,
            effective_at=now + timedelta(seconds=1),
            reason="Safety restriction cleared after GM approval.",
            recorded_by_user_id=user_id,
        )
        db.add(available_status)
        db.commit()
        assert restricted_status.safety_restriction_id == restriction.id
        assert available_status.safety_restriction_id is None
        assert stop_target.machinery_asset_id == asset.id
        assert restriction_target.machinery_asset_id == asset.id



def test_inventory_ledger_locations_counts_and_diesel_drum_rules(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    user_id = uuid.UUID(api_context["user_id"])
    now = datetime.now(timezone.utc)

    with SessionLocal() as db:
        warehouse = InventoryLocation(
            company_id=company_id, location_code="WH-01",
            name="Camp 1 Warehouse", location_type="warehouse",
            created_by_user_id=user_id,
        )
        db.add(warehouse)
        db.flush()
        workshop = InventoryLocation(
            company_id=company_id, location_code="WS-01",
            name="Camp 1 Workshop Store", location_type="workshop",
            parent_location_id=warehouse.id, created_by_user_id=user_id,
        )
        bolts = InventoryItem(
            company_id=company_id, item_code="BOLT-M12",
            name="M12 Hex Bolt", category="fasteners",
            stock_method="quantity", base_unit="pcs",
            created_by_user_id=user_id,
        )
        diesel = InventoryItem(
            company_id=company_id, item_code="FILTER-200",
            name="Diesel 200 L Drum", category="diesel_fuel",
            stock_method="full_empty_containers", base_unit="drum",
            container_capacity_litres=Decimal("200"),
            created_by_user_id=user_id,
        )
        receiver = Employee(
            company_id=company_id, employee_number="INV-RECEIVER-01",
            first_name="Inventory", last_name="Receiver",
        )
        db.add_all([workshop, bolts, diesel, receiver])
        db.flush()

        def post_transaction(code, transaction_type, line_values):
            transaction = InventoryStockTransaction(
                company_id=company_id, transaction_code=code,
                transaction_type=transaction_type, status="draft",
                occurred_at=now, created_by_user_id=user_id,
            )
            db.add(transaction)
            db.flush()
            lines = [InventoryStockTransactionLine(
                company_id=company_id, transaction_id=transaction.id,
                line_number=index, item_id=item.id,
                **values,
            ) for index, (item, values) in enumerate(line_values, start=1)]
            db.add_all(lines)
            db.flush()
            linked_receipts = {}
            for _, values in line_values:
                receipt_line_id = values.get("goods_receipt_line_id")
                if receipt_line_id is not None:
                    receipt_line = db.get(InventoryGoodsReceiptLine, receipt_line_id)
                    linked_receipts[receipt_line.goods_receipt_id] = db.get(
                        InventoryGoodsReceipt, receipt_line.goods_receipt_id
                    )
            for linked_receipt in linked_receipts.values():
                linked_receipt.stock_transaction_id = transaction.id
            db.flush()
            transaction.status = "posted"
            transaction.posted_at = now
            transaction.posted_by_user_id = user_id
            db.flush()
            for linked_receipt in linked_receipts.values():
                linked_receipt.status = "posted"
                linked_receipt.posted_at = now
                linked_receipt.posted_by_user_id = user_id
            db.flush()
            return transaction, lines

        bolts_receipt = InventoryGoodsReceipt(
            company_id=company_id, receipt_code="GRN-BOLTS-001",
            location_id=warehouse.id, received_at=now,
            received_by_employee_id=receiver.id, supplier_name="Test Supplier",
            status="draft", created_by_user_id=user_id,
        )
        db.add(bolts_receipt)
        db.flush()
        bolts_receipt_line = InventoryGoodsReceiptLine(
            company_id=company_id, goods_receipt_id=bolts_receipt.id,
            line_number=1, item_id=bolts.id,
            quantity_received=Decimal("10"), quantity_accepted=Decimal("10"),
            quantity_rejected=Decimal("0"), unit="pcs",
        )
        db.add(bolts_receipt_line)
        db.flush()

        receipt, receipt_lines = post_transaction(
            "STK-REC-001", "receipt", [
                (bolts, dict(movement_type="receipt", from_location_id=None,
                             to_location_id=warehouse.id, quantity=Decimal("10"),
                             unit="pcs", stock_condition="available",
                             goods_receipt_line_id=bolts_receipt_line.id)),
            ],
        )
        post_transaction(
            "STK-ISS-001", "issue", [
                (bolts, dict(movement_type="issue", from_location_id=warehouse.id,
                             to_location_id=None, quantity=Decimal("3"),
                             unit="pcs", stock_condition="available")),
            ],
        )
        post_transaction(
            "STK-TRF-001", "transfer", [
                (bolts, dict(movement_type="transfer", from_location_id=warehouse.id,
                             to_location_id=workshop.id, quantity=Decimal("2"),
                             unit="pcs", stock_condition="available")),
            ],
        )

        warehouse_balance = db.execute(text("""
            SELECT quantity_on_hand FROM inventory_stock_balances
            WHERE company_id=:company_id AND item_id=:item_id
              AND location_id=:location_id AND stock_condition='available'
              AND container_state IS NULL
        """), {"company_id": company_id, "item_id": bolts.id,
               "location_id": warehouse.id}).scalar_one()
        workshop_balance = db.execute(text("""
            SELECT quantity_on_hand FROM inventory_stock_balances
            WHERE company_id=:company_id AND item_id=:item_id
              AND location_id=:location_id AND stock_condition='available'
              AND container_state IS NULL
        """), {"company_id": company_id, "item_id": bolts.id,
               "location_id": workshop.id}).scalar_one()
        assert warehouse_balance == Decimal("5.000")
        assert workshop_balance == Decimal("2.000")

        # Posting cannot make a location/item/condition/container balance negative.
        with pytest.raises(IntegrityError):
            with db.begin_nested():
                overissue = InventoryStockTransaction(
                    company_id=company_id, transaction_code="STK-OVERISSUE-001",
                    transaction_type="issue", occurred_at=now,
                    created_by_user_id=user_id,
                )
                db.add(overissue)
                db.flush()
                db.add(InventoryStockTransactionLine(
                    company_id=company_id, transaction_id=overissue.id,
                    line_number=1, item_id=bolts.id, movement_type="issue",
                    from_location_id=warehouse.id, to_location_id=None,
                    quantity=Decimal("99"), unit="pcs",
                ))
                db.flush()
                overissue.status = "posted"
                overissue.posted_at = now
                overissue.posted_by_user_id = user_id
                db.flush()

        # Posted transaction headers are immutable as well as their lines.
        with pytest.raises(IntegrityError):
            with db.begin_nested():
                receipt.notes = "Attempted edit after posting."
                db.flush()

        # Posted ledger lines are immutable; corrections must use new movements.
        with pytest.raises(IntegrityError):
            with db.begin_nested():
                receipt_lines[0].quantity = Decimal("99")
                db.flush()

        # A transaction cannot be posted without at least one movement line.
        with pytest.raises(IntegrityError):
            with db.begin_nested():
                empty = InventoryStockTransaction(
                    company_id=company_id, transaction_code="STK-EMPTY-001",
                    transaction_type="receipt", occurred_at=now,
                    created_by_user_id=user_id, status="posted",
                    posted_at=now, posted_by_user_id=user_id,
                )
                db.add(empty)
                db.flush()

        # A line's movement type must agree with the parent transaction document.
        with pytest.raises(IntegrityError):
            with db.begin_nested():
                bad = InventoryStockTransaction(
                    company_id=company_id, transaction_code="STK-BAD-001",
                    transaction_type="receipt", occurred_at=now,
                    created_by_user_id=user_id,
                )
                db.add(bad)
                db.flush()
                db.add(InventoryStockTransactionLine(
                    company_id=company_id, transaction_id=bad.id,
                    line_number=1, item_id=bolts.id, movement_type="issue",
                    from_location_id=warehouse.id, to_location_id=None,
                    quantity=Decimal("1"), unit="pcs",
                ))
                db.flush()

        # Diesel is counted as full or empty 200-litre drums, never fractional drums.
        diesel_receipt = InventoryGoodsReceipt(
            company_id=company_id, receipt_code="GRN-FILTER-001",
            location_id=warehouse.id, received_at=now,
            received_by_employee_id=receiver.id, supplier_name="Fuel Supplier",
            status="draft", created_by_user_id=user_id,
        )
        db.add(diesel_receipt)
        db.flush()
        diesel_receipt_line = InventoryGoodsReceiptLine(
            company_id=company_id, goods_receipt_id=diesel_receipt.id,
            line_number=1, item_id=diesel.id,
            quantity_received=Decimal("3"), quantity_accepted=Decimal("3"),
            quantity_rejected=Decimal("0"), unit="drum",
            container_state="full",
        )
        db.add(diesel_receipt_line)
        db.flush()
        post_transaction(
            "DSL-REC-001", "receipt", [
                (diesel, dict(movement_type="receipt", from_location_id=None,
                              to_location_id=warehouse.id, quantity=Decimal("3"),
                              unit="drum", to_container_state="full",
                              goods_receipt_line_id=diesel_receipt_line.id)),
            ],
        )
        # A raw ledger transaction must not bypass the reviewed source document.
        with pytest.raises(IntegrityError):
            with db.begin_nested():
                post_transaction(
                    "DSL-RECLASS-001", "container_reclassification", [
                        (diesel, dict(movement_type="container_reclassify",
                                      from_location_id=warehouse.id, to_location_id=warehouse.id,
                                      quantity=Decimal("1"), unit="drum",
                                      from_container_state="full", to_container_state="empty")),
                    ],
                )
        diesel_balances = db.execute(text("""
            SELECT container_state, quantity_on_hand, full_container_litres
            FROM inventory_stock_balances
            WHERE company_id=:company_id AND item_id=:item_id
              AND location_id=:location_id AND stock_condition='available'
            ORDER BY container_state
        """), {"company_id": company_id, "item_id": diesel.id,
               "location_id": warehouse.id}).all()
        assert [(row.container_state, row.quantity_on_hand) for row in diesel_balances] == [
            ("full", Decimal("3.000")),
        ]
        assert diesel_balances[0].full_container_litres == Decimal("600.000")

        # Measurement identity cannot be changed after posted stock exists.
        with pytest.raises(IntegrityError):
            with db.begin_nested():
                diesel.container_capacity_litres = Decimal("250")
                db.flush()

        with pytest.raises(IntegrityError):
            with db.begin_nested():
                bad_diesel = InventoryStockTransaction(
                    company_id=company_id, transaction_code="DSL-BAD-001",
                    transaction_type="adjustment", occurred_at=now,
                    created_by_user_id=user_id,
                )
                db.add(bad_diesel)
                db.flush()
                db.add(InventoryStockTransactionLine(
                    company_id=company_id, transaction_id=bad_diesel.id,
                    line_number=1, item_id=diesel.id, movement_type="adjustment_in",
                    to_location_id=warehouse.id, quantity=Decimal("0.5"),
                    unit="drum", to_container_state="full",
                ))
                db.flush()

        counter = Employee(
            company_id=company_id, employee_number="INV-COUNT-01",
            first_name="Stock", last_name="Counter",
        )
        db.add(counter)
        db.flush()
        count = InventoryStockCount(
            company_id=company_id, count_code="COUNT-001",
            location_id=warehouse.id, counted_at=now,
            counted_by_employee_id=counter.id,
            created_by_user_id=user_id,
        )
        db.add(count)
        db.flush()
        count_line = InventoryStockCountLine(
            company_id=company_id, count_id=count.id, line_number=1,
            item_id=bolts.id, system_quantity=Decimal("5"),
            counted_quantity=Decimal("4"), unit="pcs",
        )
        db.add(count_line)
        assert count_line.counted_quantity == Decimal("4")
        # Keep all posted-ledger test records inside this transaction and roll them back.
        # Production ledger immutability must remain intact; test cleanup must not bypass it.
        db.rollback()



def test_inventory_receipts_stock_requests_and_location_reorder_thresholds(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    user_id = uuid.UUID(api_context["user_id"])
    now = datetime.now(timezone.utc)

    with SessionLocal() as db:
        item = InventoryItem(
            company_id=company_id, item_code="FILTER-001",
            name="Engine Oil Filter", category="machinery_filters",
            stock_method="quantity", base_unit="pcs",
            created_by_user_id=user_id,
        )
        location = InventoryLocation(
            company_id=company_id, location_code="WH-REC-01",
            name="Central Warehouse", location_type="warehouse",
            created_by_user_id=user_id,
        )
        receiver = Employee(
            company_id=company_id, employee_number="INV-WORKFLOW-01",
            first_name="Inventory", last_name="Receiver",
        )
        db.add_all([item, location, receiver])
        db.flush()

        receipt = InventoryGoodsReceipt(
            company_id=company_id, receipt_code="GRN-0001",
            location_id=location.id, received_at=now,
            received_by_employee_id=receiver.id,
            supplier_name="Approved Parts Supplier",
            supplier_delivery_reference="DEL-7781",
            status="draft", created_by_user_id=user_id,
        )
        db.add(receipt)
        db.flush()
        receipt_line = InventoryGoodsReceiptLine(
            company_id=company_id, goods_receipt_id=receipt.id,
            line_number=1, item_id=item.id,
            quantity_expected=Decimal("12"),
            quantity_received=Decimal("12"),
            quantity_accepted=Decimal("10"),
            quantity_rejected=Decimal("2"), unit="pcs",
            stock_condition="available",
            discrepancy_notes="Two filters were damaged and rejected.",
        )
        db.add(receipt_line)
        db.flush()

        receipt_tx = InventoryStockTransaction(
            company_id=company_id, transaction_code="GRN-STK-0001",
            transaction_type="receipt", occurred_at=now,
            created_by_user_id=user_id,
        )
        db.add(receipt_tx)
        db.flush()
        db.add(InventoryStockTransactionLine(
            company_id=company_id, transaction_id=receipt_tx.id,
            line_number=1, item_id=item.id, movement_type="receipt",
            to_location_id=location.id, quantity=Decimal("10"), unit="pcs",
            stock_condition="available", goods_receipt_line_id=receipt_line.id,
        ))
        db.flush()
        receipt.stock_transaction_id = receipt_tx.id
        db.flush()
        receipt_tx.status = "posted"
        receipt_tx.posted_at = now
        receipt_tx.posted_by_user_id = user_id
        db.flush()
        receipt.stock_transaction_id = receipt_tx.id
        receipt.status = "posted"
        receipt.posted_at = now
        receipt.posted_by_user_id = user_id
        db.flush()

        request = InventoryStockRequest(
            company_id=company_id, request_code="REQ-0001",
            requested_by_employee_id=receiver.id,
            requested_at=now, purpose="Scheduled generator servicing.",
            status="draft", created_by_user_id=user_id,
        )
        db.add(request)
        db.flush()
        request_line = InventoryStockRequestLine(
            company_id=company_id, request_id=request.id,
            line_number=1, item_id=item.id,
            quantity_requested=Decimal("4"), unit="pcs",
            technical_specification="Genuine compatible filter only.",
        )
        db.add(request_line)
        db.flush()
        request.status = "submitted"
        db.flush()
        request_line.quantity_approved = Decimal("4")
        db.flush()
        request.status = "approved"
        request.approved_by_user_id = user_id
        request.approved_at = now
        request.approval_notes = "Approved for scheduled maintenance."
        db.flush()

        threshold = InventoryReorderThreshold(
            company_id=company_id, item_id=item.id, location_id=location.id,
            minimum_quantity=Decimal("8"), unit="pcs",
            stock_condition="available", created_by_user_id=user_id,
        )
        db.add(threshold)
        db.flush()
        assert db.scalar(select(InventoryReorderAlert).where(
            InventoryReorderAlert.company_id == company_id,
            InventoryReorderAlert.threshold_id == threshold.id,
            InventoryReorderAlert.status == "open",
        )) is None

        reservation = InventoryStockReservation(
            company_id=company_id, reservation_code="RSV-0001",
            request_line_id=request_line.id, item_id=item.id,
            location_id=location.id, quantity_reserved=Decimal("3"),
            unit="pcs", stock_condition="available", status="active",
            reserved_at=now, created_by_user_id=user_id,
        )
        db.add(reservation)
        db.flush()

        reserved_availability = db.execute(text("""
            SELECT quantity_on_hand, quantity_reserved, quantity_available
            FROM inventory_stock_availability
            WHERE company_id=:company_id AND item_id=:item_id
              AND location_id=:location_id AND stock_condition='available'
              AND container_state IS NULL
        """), {"company_id": company_id, "item_id": item.id,
               "location_id": location.id}).one()
        assert reserved_availability.quantity_on_hand == Decimal("10.000")
        assert reserved_availability.quantity_reserved == Decimal("3.000")
        assert reserved_availability.quantity_available == Decimal("7.000")

        # A separate approved request cannot reserve stock already committed or unavailable.
        second_request = InventoryStockRequest(
            company_id=company_id, request_code="REQ-0002",
            requested_by_employee_id=receiver.id, requested_at=now,
            purpose="Large project stock requirement.",
            status="draft", created_by_user_id=user_id,
        )
        db.add(second_request)
        db.flush()
        second_request_line = InventoryStockRequestLine(
            company_id=company_id, request_id=second_request.id,
            line_number=1, item_id=item.id,
            quantity_requested=Decimal("20"), unit="pcs",
        )
        db.add(second_request_line)
        db.flush()
        second_request.status = "submitted"
        db.flush()
        second_request_line.quantity_approved = Decimal("20")
        db.flush()
        second_request.status = "approved"
        second_request.approved_by_user_id = user_id
        second_request.approved_at = now
        second_request.approval_notes = "Approved for test of physical reservation limits."
        db.flush()
        with pytest.raises(IntegrityError):
            with db.begin_nested():
                db.add(InventoryStockReservation(
                    company_id=company_id, reservation_code="RSV-OVERSTOCK-01",
                    request_line_id=second_request_line.id, item_id=item.id,
                    location_id=location.id, quantity_reserved=Decimal("20"),
                    unit="pcs", stock_condition="available", status="active",
                    reserved_at=now, created_by_user_id=user_id,
                ))
                db.flush()

        # An unreserved issue cannot consume stock committed to another request.
        with pytest.raises(IntegrityError):
            with db.begin_nested():
                unreserved_issue = InventoryStockTransaction(
                    company_id=company_id, transaction_code="ISS-UNRESERVED-BLOCKED",
                    transaction_type="issue", occurred_at=now,
                    created_by_user_id=user_id,
                )
                db.add(unreserved_issue)
                db.flush()
                db.add(InventoryStockTransactionLine(
                    company_id=company_id, transaction_id=unreserved_issue.id,
                    line_number=1, item_id=item.id, movement_type="issue",
                    from_location_id=location.id, quantity=Decimal("8"),
                    unit="pcs", stock_condition="available",
                ))
                db.flush()
                unreserved_issue.status = "posted"
                unreserved_issue.posted_at = now
                unreserved_issue.posted_by_user_id = user_id
                db.flush()

        # A reservation cannot exceed the remaining approved request quantity.
        with pytest.raises(IntegrityError):
            with db.begin_nested():
                reservation.quantity_reserved = Decimal("5")
                db.flush()

        issue_tx = InventoryStockTransaction(
            company_id=company_id, transaction_code="ISS-REQ-0001",
            transaction_type="issue", occurred_at=now,
            created_by_user_id=user_id,
        )
        db.add(issue_tx)
        db.flush()
        db.add(InventoryStockTransactionLine(
            company_id=company_id, transaction_id=issue_tx.id,
            line_number=1, item_id=item.id, movement_type="issue",
            from_location_id=location.id, quantity=Decimal("3"),
            unit="pcs", stock_condition="available",
            stock_request_line_id=request_line.id,
            reservation_id=uuid.UUID(reservation_id),
        ))
        db.flush()
        issue_tx.status = "posted"
        issue_tx.posted_at = now
        issue_tx.posted_by_user_id = user_id
        db.flush()
        reservation.status = "fulfilled"
        db.flush()

        reservation_fulfilment = db.execute(text("""
            SELECT quantity_reserved, quantity_issued, quantity_outstanding
            FROM inventory_stock_reservation_fulfilment
            WHERE company_id=:company_id AND reservation_id=:reservation_id
        """), {"company_id": company_id, "reservation_id": reservation.id}).one()
        assert reservation_fulfilment.quantity_reserved == Decimal("3.000")
        assert reservation_fulfilment.quantity_issued == Decimal("3.000")
        assert reservation_fulfilment.quantity_outstanding == Decimal("0.000")

        fulfilment = db.execute(text("""
            SELECT quantity_approved, quantity_issued, quantity_outstanding
            FROM inventory_stock_request_fulfilment
            WHERE company_id=:company_id AND request_line_id=:line_id
        """), {"company_id": company_id, "line_id": request_line.id}).one()
        assert fulfilment.quantity_approved == Decimal("4.000")
        assert fulfilment.quantity_issued == Decimal("3.000")
        assert fulfilment.quantity_outstanding == Decimal("1.000")

        # The approved request quantity cannot be exceeded by later issue transactions.
        with pytest.raises(IntegrityError):
            with db.begin_nested():
                overissue = InventoryStockTransaction(
                    company_id=company_id, transaction_code="ISS-OVER-REQ-0001",
                    transaction_type="issue", occurred_at=now,
                    created_by_user_id=user_id,
                )
                db.add(overissue)
                db.flush()
                db.add(InventoryStockTransactionLine(
                    company_id=company_id, transaction_id=overissue.id,
                    line_number=1, item_id=item.id, movement_type="issue",
                    from_location_id=location.id, quantity=Decimal("2"),
                    unit="pcs", stock_condition="available",
                    stock_request_line_id=request_line.id,
                ))
                db.flush()
                overissue.status = "posted"
                overissue.posted_at = now
                overissue.posted_by_user_id = user_id
                db.flush()

        availability = db.execute(text("""
            SELECT quantity_on_hand, quantity_reserved, quantity_available,
                   minimum_quantity, is_below_minimum
            FROM inventory_stock_availability
            WHERE company_id=:company_id AND item_id=:item_id
              AND location_id=:location_id AND stock_condition='available'
              AND container_state IS NULL
        """), {"company_id": company_id, "item_id": item.id,
               "location_id": location.id}).one()
        assert availability.quantity_on_hand == Decimal("7.000")
        assert availability.quantity_reserved == Decimal("0.000")
        assert availability.quantity_available == Decimal("7.000")
        assert availability.minimum_quantity == Decimal("8.000")
        assert availability.is_below_minimum is True

        alert = db.scalar(select(InventoryReorderAlert).where(
            InventoryReorderAlert.company_id == company_id,
            InventoryReorderAlert.threshold_id == threshold.id,
            InventoryReorderAlert.status == "open",
        ))
        assert alert is not None
        assert alert.quantity_available_at_last_detection == Decimal("7.000")
        opened_event = db.scalar(select(InventoryReorderAlertEvent).where(
            InventoryReorderAlertEvent.company_id == company_id,
            InventoryReorderAlertEvent.alert_id == alert.id,
            InventoryReorderAlertEvent.event_type == "opened",
        ))
        assert opened_event is not None
        with pytest.raises(IntegrityError):
            with db.begin_nested():
                opened_event.notes = "Attempted history alteration."
                db.flush()
        alert.status = "acknowledged"
        alert.acknowledged_at = now
        alert.acknowledged_by_user_id = user_id
        db.flush()

        # Raising/retiring the threshold resolves the alert with an immutable event.
        threshold.minimum_quantity = Decimal("5")
        db.flush()
        db.refresh(alert)
        assert alert.status == "resolved"
        alert_events = set(db.scalars(select(InventoryReorderAlertEvent.event_type).where(
            InventoryReorderAlertEvent.company_id == company_id,
            InventoryReorderAlertEvent.alert_id == alert.id,
        )))
        assert {"opened", "acknowledged", "resolved"}.issubset(alert_events)

        # A later threshold breach creates a new alert cycle instead of reopening history.
        threshold.minimum_quantity = Decimal("9")
        db.flush()
        renewed_alert = db.scalar(select(InventoryReorderAlert).where(
            InventoryReorderAlert.company_id == company_id,
            InventoryReorderAlert.threshold_id == threshold.id,
            InventoryReorderAlert.status == "open",
        ))
        assert renewed_alert is not None and renewed_alert.id != alert.id

        # A request cannot be marked fulfilled while an approved quantity remains outstanding.
        with pytest.raises(IntegrityError):
            with db.begin_nested():
                request.status = "fulfilled"
                db.flush()

        final_issue = InventoryStockTransaction(
            company_id=company_id, transaction_code="ISS-REQ-0001-FINAL",
            transaction_type="issue", occurred_at=now,
            created_by_user_id=user_id,
        )
        db.add(final_issue)
        db.flush()
        db.add(InventoryStockTransactionLine(
            company_id=company_id, transaction_id=final_issue.id,
            line_number=1, item_id=item.id, movement_type="issue",
            from_location_id=location.id, quantity=Decimal("1"),
            unit="pcs", stock_condition="available",
            stock_request_line_id=request_line.id,
        ))
        db.flush()
        final_issue.status = "posted"
        final_issue.posted_at = now
        final_issue.posted_by_user_id = user_id
        db.flush()
        request.status = "fulfilled"
        db.flush()
        completed_fulfilment = db.execute(text("""
            SELECT quantity_issued, quantity_outstanding
            FROM inventory_stock_request_fulfilment
            WHERE company_id=:company_id AND request_line_id=:line_id
        """), {"company_id": company_id, "line_id": request_line.id}).one()
        assert completed_fulfilment.quantity_issued == Decimal("4.000")
        assert completed_fulfilment.quantity_outstanding == Decimal("0.000")
        db.refresh(renewed_alert)
        assert renewed_alert.quantity_available_at_last_detection == Decimal("6.000")

        # All workflow and ledger records are rolled back after the assertions.
        db.rollback()



def test_inventory_catalogue_availability_and_alert_api(api_context):
    company_id = api_context["company"]["id"]
    headers = api_context["headers"]

    # Inventory endpoints remain protected by the normal authenticated API boundary.
    assert client.get(f"/api/v1/companies/{company_id}/inventory/items").status_code == 401

    item_response = client.post(
        f"/api/v1/companies/{company_id}/inventory/items",
        headers=headers,
        json={
            "item_code": "diesel-200l",
            "name": "Diesel 200 L Drum",
            "category": "fuel",
            "stock_method": "full_empty_containers",
            "base_unit": "drum",
            "container_capacity_litres": "200",
        },
    )
    assert item_response.status_code == 201, item_response.text
    item = item_response.json()
    assert item["item_code"] == "FILTER-200L"
    assert item["container_capacity_litres"] == "200.000"

    with SessionLocal() as db:
        item_events = db.scalars(
            select(SyncOutboxEvent).where(
                SyncOutboxEvent.company_id == uuid.UUID(company_id),
                SyncOutboxEvent.entity_type == "inventory_item",
                SyncOutboxEvent.entity_id == uuid.UUID(item["id"]),
            )
        ).all()
    assert len(item_events) == 1
    assert item_events[0].operation_type == "create"
    assert item_events[0].payload["item_code"] == "FILTER-200L"
    assert item_events[0].payload["container_capacity_litres"] == "200.000"
    assert "created_by_user_id" not in item_events[0].payload

    location_response = client.post(
        f"/api/v1/companies/{company_id}/inventory/locations",
        headers=headers,
        json={
            "location_code": "camp1-warehouse",
            "name": "Camp 1 Main Warehouse",
            "location_type": "warehouse",
        },
    )
    assert location_response.status_code == 201, location_response.text
    location = location_response.json()
    with SessionLocal() as db:
        location_events = db.scalars(
            select(SyncOutboxEvent).where(
                SyncOutboxEvent.company_id == uuid.UUID(company_id),
                SyncOutboxEvent.entity_type == "inventory_location",
                SyncOutboxEvent.entity_id == uuid.UUID(location["id"]),
            )
        ).all()
    assert len(location_events) == 1
    assert location_events[0].operation_type == "create"
    assert location_events[0].payload["location_code"] == "CAMP1-WAREHOUSE"
    assert "created_by_user_id" not in location_events[0].payload

    threshold_response = client.post(
        f"/api/v1/companies/{company_id}/inventory/reorder-thresholds",
        headers=headers,
        json={
            "item_id": item["id"],
            "location_id": location["id"],
            "minimum_quantity": "2",
            "unit": "drum",
            "stock_condition": "available",
            "container_state": "full",
        },
    )
    assert threshold_response.status_code == 201, threshold_response.text
    with SessionLocal() as db:
        threshold_event = db.scalar(select(SyncOutboxEvent).where(
            SyncOutboxEvent.company_id == uuid.UUID(company_id),
            SyncOutboxEvent.entity_type == "inventory_reorder_threshold",
            SyncOutboxEvent.entity_id == uuid.UUID(threshold_response.json()["id"]),
        ))
        assert threshold_event is not None
        assert threshold_event.operation_type == "create"
        assert threshold_event.payload["minimum_quantity"] == "2.000"
        assert "created_by_user_id" not in threshold_event.payload

    availability_response = client.get(
        f"/api/v1/companies/{company_id}/inventory/availability?below_minimum_only=true",
        headers=headers,
    )
    assert availability_response.status_code == 200, availability_response.text
    availability = availability_response.json()
    assert len(availability) == 1
    assert availability[0]["quantity_available"] == "0"
    assert availability[0]["minimum_quantity"] == "2.000"
    assert availability[0]["is_below_minimum"] is True

    alerts_response = client.get(
        f"/api/v1/companies/{company_id}/inventory/reorder-alerts?status=open",
        headers=headers,
    )
    assert alerts_response.status_code == 200, alerts_response.text
    alerts = alerts_response.json()
    assert len(alerts) == 1
    alert_id = alerts[0]["id"]

    acknowledge_response = client.post(
        f"/api/v1/companies/{company_id}/inventory/reorder-alerts/{alert_id}/acknowledge",
        headers=headers,
    )
    assert acknowledge_response.status_code == 200, acknowledge_response.text
    assert acknowledge_response.json()["status"] == "acknowledged"
    with SessionLocal() as db:
        acknowledgement_events = db.scalars(select(SyncOutboxEvent).where(
            SyncOutboxEvent.company_id == uuid.UUID(company_id),
            SyncOutboxEvent.entity_type == "inventory_reorder_alert_acknowledgement",
        )).all()
        acknowledgement_event = next(
            (event for event in acknowledgement_events if event.payload["alert_id"] == alert_id), None
        )
        assert acknowledgement_event is not None
        assert acknowledgement_event.operation_type == "create"
        assert acknowledgement_event.payload["event_type"] == "acknowledged"
        assert "actor_user_id" not in acknowledgement_event.payload
        assert "notes" not in acknowledgement_event.payload

    events_response = client.get(
        f"/api/v1/companies/{company_id}/inventory/reorder-alerts/{alert_id}/events",
        headers=headers,
    )
    assert events_response.status_code == 200, events_response.text
    assert {event["event_type"] for event in events_response.json()} == {"opened", "acknowledged"}

    items_response = client.get(
        f"/api/v1/companies/{company_id}/inventory/items",
        headers=headers,
    )
    assert items_response.status_code == 200
    assert [entry["id"] for entry in items_response.json()] == [item["id"]]



def test_inventory_goods_receipt_and_stock_request_api(api_context):
    from datetime import datetime, timezone

    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    user_id = uuid.UUID(api_context["user_id"])

    # Physical issue authority belongs to a separate storekeeper identity.
    storekeeper_username = f"storekeeper_{uuid.uuid4().hex[:10]}"
    storekeeper_password = "Storekeeper-Test-2026!"
    with SessionLocal() as db:
        storekeeper = User(
            username=storekeeper_username,
            email=f"{storekeeper_username}@example.invalid",
            password_hash=hash_password(storekeeper_password),
            is_active=True,
        )
        storekeeper_role = Role(
            company_id=uuid.UUID(company_id),
            code=f"storekeeper_{uuid.uuid4().hex[:10]}",
            name="Test Storekeeper",
            description="Temporary stock issue test role.",
        )
        db.add_all([storekeeper, storekeeper_role])
        db.flush()
        storekeeper_membership = CompanyMembership(
            user_id=storekeeper.id, company_id=uuid.UUID(company_id), is_active=True
        )
        db.add(storekeeper_membership)
        db.flush()
        issue_permission_ids = db.scalars(
            select(Permission.id).where(Permission.code.in_([
                "inventory.stock.issue",
                "inventory.reservations.create",
                "inventory.reservations.release",
                "inventory.returns.receive",
                "inventory.transfers.create",
                "inventory.transfers.dispatch",
                "inventory.transfers.receive",
                "inventory.transfers.discrepancy.report",
                "inventory.counts.create",
                "inventory.adjustments.create",
                "inventory.containers.reclassify",
            ]))
        ).all()
        db.add_all([
            *[RolePermission(role_id=storekeeper_role.id, permission_id=permission_id) for permission_id in issue_permission_ids],
            MembershipRole(
                membership_id=storekeeper_membership.id,
                company_id=uuid.UUID(company_id),
                role_id=storekeeper_role.id,
                scope_type="company",
            ),
        ])
        storekeeper_user_id = str(storekeeper.id)
        db.commit()

    storekeeper_login = client.post(
        "/api/v1/auth/login",
        json={"identifier": storekeeper_username, "password": storekeeper_password},
    )
    assert storekeeper_login.status_code == 200, storekeeper_login.text
    storekeeper_headers = {
        "Authorization": f"Bearer {storekeeper_login.json()['access_token']}"
    }

    with SessionLocal() as db:
        receiver = Employee(
            company_id=uuid.UUID(company_id),
            employee_number="INV-API-RECEIVER-01",
            first_name="Stock",
            last_name="Receiver",
        )
        storekeeper_employee = Employee(
            company_id=uuid.UUID(company_id),
            employee_number="INV-API-STOREKEEPER-01",
            first_name="Warehouse",
            last_name="Storekeeper",
        )
        db.add_all([receiver, storekeeper_employee])
        db.flush()
        receiver_id = str(receiver.id)
        storekeeper_employee_id = str(storekeeper_employee.id)
        db.commit()

    item_response = client.post(
        f"/api/v1/companies/{company_id}/inventory/items",
        headers=headers,
        json={
            "item_code": "FILTER-API-001",
            "name": "Generator Oil Filter",
            "category": "machinery_filters",
            "stock_method": "quantity",
            "base_unit": "pcs",
        },
    )
    assert item_response.status_code == 201, item_response.text
    item_id = item_response.json()["id"]

    location_response = client.post(
        f"/api/v1/companies/{company_id}/inventory/locations",
        headers=headers,
        json={
            "location_code": "WH-API-001",
            "name": "Central Warehouse",
            "location_type": "warehouse",
        },
    )
    assert location_response.status_code == 201, location_response.text
    location_id = location_response.json()["id"]

    now = datetime.now(timezone.utc).isoformat()
    receipt_response = client.post(
        f"/api/v1/companies/{company_id}/inventory/goods-receipts",
        headers=headers,
        json={
            "receipt_code": "GRN-API-001",
            "location_id": location_id,
            "received_at": now,
            "received_by_employee_id": receiver_id,
            "supplier_name": "Approved Parts Supplier",
            "supplier_delivery_reference": "DEL-API-7781",
            "lines": [{
                "item_id": item_id,
                "quantity_expected": "12",
                "quantity_received": "12",
                "quantity_accepted": "10",
                "quantity_rejected": "2",
                "unit": "pcs",
                "stock_condition": "available",
                "discrepancy_notes": "Two filters damaged on arrival.",
            }],
        },
    )
    assert receipt_response.status_code == 201, receipt_response.text
    receipt_id = receipt_response.json()["id"]
    assert receipt_response.json()["status"] == "draft"

    post_receipt = client.post(
        f"/api/v1/companies/{company_id}/inventory/goods-receipts/{receipt_id}/post",
        headers=headers,
    )
    assert post_receipt.status_code == 200, post_receipt.text
    assert post_receipt.json()["status"] == "posted"
    assert post_receipt.json()["stock_transaction_id"] is not None
    with SessionLocal() as db:
        receipt_events = db.scalars(select(SyncOutboxEvent).where(
            SyncOutboxEvent.company_id == uuid.UUID(company_id),
            SyncOutboxEvent.entity_type == "inventory_goods_receipt",
            SyncOutboxEvent.entity_id == uuid.UUID(receipt_id),
        ).order_by(SyncOutboxEvent.entity_revision)).all()
        assert [event.operation_type for event in receipt_events] == ["create", "update"]
        assert receipt_events[0].payload["status"] == "draft"
        assert receipt_events[-1].payload["status"] == "posted"
        assert receipt_events[-1].payload["stock_transaction_id"] == post_receipt.json()["stock_transaction_id"]
        assert "notes" not in receipt_events[0].payload
        assert "discrepancy_notes" not in receipt_events[0].payload["lines"][0]
        assert "created_by_user_id" not in receipt_events[0].payload

    availability = client.get(
        f"/api/v1/companies/{company_id}/inventory/availability?item_id={item_id}&location_id={location_id}",
        headers=headers,
    )
    assert availability.status_code == 200, availability.text
    assert len(availability.json()) == 1
    assert availability.json()[0]["quantity_on_hand"] == "10.000"

    request_response = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-requests",
        headers=headers,
        json={
            "request_code": "REQ-API-001",
            "requested_by_employee_id": receiver_id,
            "requested_at": now,
            "needed_by": now,
            "purpose": "Scheduled generator servicing.",
            "lines": [{
                "item_id": item_id,
                "quantity_requested": "4",
                "unit": "pcs",
                "technical_specification": "Genuine compatible filter only.",
            }],
        },
    )
    assert request_response.status_code == 201, request_response.text
    request_id = request_response.json()["id"]

    with SessionLocal() as db:
        request_line = db.scalar(select(InventoryStockRequestLine).where(
            InventoryStockRequestLine.company_id == uuid.UUID(company_id),
            InventoryStockRequestLine.request_id == uuid.UUID(request_id),
        ))
        request_line_id = str(request_line.id)

    submit_response = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-requests/{request_id}/submit",
        headers=headers,
    )
    assert submit_response.status_code == 200, submit_response.text
    assert submit_response.json()["status"] == "submitted"

    decision_response = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-requests/{request_id}/decision",
        headers=headers,
        json={
            "decision": "approved",
            "approval_notes": "Approved for scheduled generator servicing.",
            "line_approvals": [{
                "request_line_id": request_line_id,
                "quantity_approved": "4",
            }],
        },
    )
    assert decision_response.status_code == 200, decision_response.text
    assert decision_response.json()["status"] == "approved"
    assert uuid.UUID(decision_response.json()["approved_by_user_id"]) == user_id

    reservation_response = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-reservations",
        headers=storekeeper_headers,
        json={
            "reservation_code": "RSV-API-001",
            "request_line_id": request_line_id,
            "location_id": location_id,
            "quantity_reserved": "1",
            "unit": "pcs",
            "reserved_at": now,
        },
    )
    assert reservation_response.status_code == 201, reservation_response.text
    reservation_id = reservation_response.json()["id"]
    assert reservation_response.json()["status"] == "active"
    with SessionLocal() as db:
        reservation_create_event = db.scalar(select(SyncOutboxEvent).where(
            SyncOutboxEvent.company_id == uuid.UUID(company_id),
            SyncOutboxEvent.entity_type == "inventory_stock_reservation",
            SyncOutboxEvent.entity_id == uuid.UUID(reservation_id),
        ))
        assert reservation_create_event is not None
        assert reservation_create_event.operation_type == "create"
        assert reservation_create_event.payload["quantity_reserved"] == "1.000"
        assert reservation_create_event.payload["location_id"] == location_id
        assert "release_reason" not in reservation_create_event.payload
        assert "created_by_user_id" not in reservation_create_event.payload

    approver_cannot_issue = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-issues",
        headers=headers,
        json={
            "issue_code": "ISS-API-000",
            "request_id": request_id,
            "location_id": location_id,
            "issued_at": now,
            "issued_to_employee_id": receiver_id,
            "lines": [{
                "request_line_id": request_line_id,
                "quantity": "1",
                "unit": "pcs",
            }],
        },
    )
    assert approver_cannot_issue.status_code == 403

    reserved_issue = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-issues",
        headers=storekeeper_headers,
        json={
            "issue_code": "ISS-API-001",
            "request_id": request_id,
            "location_id": location_id,
            "issued_at": now,
            "issued_to_employee_id": receiver_id,
            "notes": "One reserved filter issued to the workshop.",
            "lines": [{
                "request_line_id": request_line_id,
                "reservation_id": reservation_id,
                "quantity": "1",
                "unit": "pcs",
            }],
        },
    )
    assert reserved_issue.status_code == 201, reserved_issue.text
    issue_id = reserved_issue.json()["id"]
    assert reserved_issue.json()["status"] == "posted"
    assert reserved_issue.json()["issued_by_user_id"] == storekeeper_user_id
    assert reserved_issue.json()["issued_by_user_id"] != str(user_id)
    with SessionLocal() as db:
        issue_create_event = db.scalar(select(SyncOutboxEvent).where(
            SyncOutboxEvent.company_id == uuid.UUID(company_id),
            SyncOutboxEvent.entity_type == "inventory_stock_issue",
            SyncOutboxEvent.entity_id == uuid.UUID(issue_id),
        ))
        assert issue_create_event is not None
        assert issue_create_event.operation_type == "create"
        assert issue_create_event.payload["status"] == "posted"
        assert "notes" not in issue_create_event.payload
        assert "issued_by_user_id" not in issue_create_event.payload
        issue_transaction_event = db.scalar(select(SyncOutboxEvent).where(
            SyncOutboxEvent.company_id == uuid.UUID(company_id),
            SyncOutboxEvent.entity_type == "inventory_stock_transaction",
            SyncOutboxEvent.entity_id == uuid.UUID(reserved_issue.json()["stock_transaction_id"]),
        ))
        assert issue_transaction_event is not None
        assert {line["reservation_id"] for line in issue_transaction_event.payload["lines"]} == {reservation_id}

    reservation_list = client.get(
        f"/api/v1/companies/{company_id}/inventory/stock-reservations?request_line_id={request_line_id}",
        headers=headers,
    )
    assert reservation_list.status_code == 200, reservation_list.text
    assert next(row for row in reservation_list.json() if row["id"] == reservation_id)["status"] == "fulfilled"
    with SessionLocal() as db:
        reservation_events = db.scalars(select(SyncOutboxEvent).where(
            SyncOutboxEvent.company_id == uuid.UUID(company_id),
            SyncOutboxEvent.entity_type == "inventory_stock_reservation",
            SyncOutboxEvent.entity_id == uuid.UUID(reservation_id),
        ).order_by(SyncOutboxEvent.entity_revision)).all()
        assert [event.operation_type for event in reservation_events] == ["create", "update"]
        assert reservation_events[-1].payload["status"] == "fulfilled"
        assert reservation_events[-1].payload["updated_at"] is not None
        assert set(reservation_events[-1].payload) == {"status", "updated_at"}

    second_reservation = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-reservations",
        headers=storekeeper_headers,
        json={
            "reservation_code": "RSV-API-002",
            "request_line_id": request_line_id,
            "location_id": location_id,
            "quantity_reserved": "1",
            "unit": "pcs",
            "reserved_at": now,
        },
    )
    assert second_reservation.status_code == 201, second_reservation.text
    second_reservation_id = second_reservation.json()["id"]

    release_response = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-reservations/{second_reservation_id}/release",
        headers=storekeeper_headers,
        json={"release_reason": "Project no longer needs this quantity."},
    )
    assert release_response.status_code == 200, release_response.text
    assert release_response.json()["status"] == "released"
    assert release_response.json()["released_by_user_id"] == storekeeper_user_id
    with SessionLocal() as db:
        released_events = db.scalars(select(SyncOutboxEvent).where(
            SyncOutboxEvent.company_id == uuid.UUID(company_id),
            SyncOutboxEvent.entity_type == "inventory_stock_reservation",
            SyncOutboxEvent.entity_id == uuid.UUID(second_reservation_id),
        ).order_by(SyncOutboxEvent.entity_revision)).all()
        assert [event.operation_type for event in released_events] == ["create", "update"]
        assert released_events[-1].payload["status"] == "released"
        assert "released_at" in released_events[-1].payload
        assert "updated_at" in released_events[-1].payload
        assert "release_reason" not in released_events[-1].payload
        assert "released_by_user_id" not in released_events[-1].payload

    ordinary_issue = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-issues",
        headers=storekeeper_headers,
        json={
            "issue_code": "ISS-API-002",
            "request_id": request_id,
            "location_id": location_id,
            "issued_at": now,
            "issued_to_employee_id": receiver_id,
            "notes": "Two additional filters issued.",
            "lines": [{
                "request_line_id": request_line_id,
                "quantity": "2",
                "unit": "pcs",
            }],
        },
    )
    assert ordinary_issue.status_code == 201, ordinary_issue.text
    second_issue_id = ordinary_issue.json()["id"]

    issue_list = client.get(
        f"/api/v1/companies/{company_id}/inventory/stock-issues?request_id={request_id}",
        headers=headers,
    )
    assert issue_list.status_code == 200, issue_list.text
    assert {row["id"] for row in issue_list.json()} == {issue_id, second_issue_id}

    issuer_cannot_acknowledge = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-issues/{issue_id}/acknowledge",
        headers=storekeeper_headers,
        json={},
    )
    assert issuer_cannot_acknowledge.status_code == 403

    # The database independently rejects acknowledgement by the physical issuer.
    with SessionLocal() as db:
        with pytest.raises(IntegrityError):
            db.execute(
                text("""
                    UPDATE inventory_stock_issues
                    SET status='acknowledged', acknowledged_at=now(),
                        acknowledged_by_user_id=:issuer_id
                    WHERE id=:issue_id
                """),
                {"issuer_id": uuid.UUID(storekeeper_user_id), "issue_id": uuid.UUID(issue_id)},
            )
        db.rollback()

    acknowledgement = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-issues/{issue_id}/acknowledge",
        headers=headers,
        json={"acknowledgement_notes": "Received the reserved filter."},
    )
    assert acknowledgement.status_code == 200, acknowledgement.text
    assert acknowledgement.json()["status"] == "acknowledged"
    assert acknowledgement.json()["acknowledged_by_user_id"] == str(user_id)
    with SessionLocal() as db:
        issue_events = db.scalars(select(SyncOutboxEvent).where(
            SyncOutboxEvent.company_id == uuid.UUID(company_id),
            SyncOutboxEvent.entity_type == "inventory_stock_issue",
            SyncOutboxEvent.entity_id == uuid.UUID(issue_id),
        ).order_by(SyncOutboxEvent.entity_revision)).all()
        assert [event.operation_type for event in issue_events] == ["create", "update"]
        assert issue_events[-1].payload["status"] == "acknowledged"
        assert "acknowledgement_notes" not in issue_events[-1].payload

    duplicate_acknowledgement = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-issues/{issue_id}/acknowledge",
        headers=headers,
        json={},
    )
    assert duplicate_acknowledgement.status_code == 409

    excess_issue = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-issues",
        headers=storekeeper_headers,
        json={
            "issue_code": "ISS-API-003",
            "request_id": request_id,
            "location_id": location_id,
            "issued_at": now,
            "issued_to_employee_id": receiver_id,
            "lines": [{
                "request_line_id": request_line_id,
                "quantity": "2",
                "unit": "pcs",
            }],
        },
    )
    assert excess_issue.status_code == 409

    after_issue = client.get(
        f"/api/v1/companies/{company_id}/inventory/availability?item_id={item_id}&location_id={location_id}",
        headers=headers,
    )
    assert after_issue.status_code == 200, after_issue.text
    assert after_issue.json()[0]["quantity_on_hand"] == "7.000"

    final_issue = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-issues",
        headers=storekeeper_headers,
        json={
            "issue_code": "ISS-API-004",
            "request_id": request_id,
            "location_id": location_id,
            "issued_at": now,
            "issued_to_employee_id": receiver_id,
            "lines": [{
                "request_line_id": request_line_id,
                "quantity": "1",
                "unit": "pcs",
            }],
        },
    )
    assert final_issue.status_code == 201, final_issue.text
    assert final_issue.json()["status"] == "posted"
    fulfilled_request = client.get(
        f"/api/v1/companies/{company_id}/inventory/stock-requests",
        headers=headers,
    )
    assert fulfilled_request.status_code == 200, fulfilled_request.text
    assert next(row for row in fulfilled_request.json() if row["id"] == request_id)["status"] == "fulfilled"

    second_issue_record = next(row for row in issue_list.json() if row["id"] == second_issue_id)
    with SessionLocal() as db:
        original_issue_line = db.scalar(
            select(InventoryStockTransactionLine).where(
                InventoryStockTransactionLine.company_id == uuid.UUID(company_id),
                InventoryStockTransactionLine.transaction_id == uuid.UUID(second_issue_record["stock_transaction_id"]),
                InventoryStockTransactionLine.movement_type == "issue",
            )
        )
        original_issue_line_id = str(original_issue_line.id)

    usable_return = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-returns",
        headers=storekeeper_headers,
        json={
            "return_code": "RET-API-001",
            "original_issue_id": second_issue_id,
            "location_id": location_id,
            "returned_at": now,
            "returned_by_employee_id": receiver_id,
            "received_by_employee_id": storekeeper_employee_id,
            "notes": "One unused filter returned in usable condition.",
            "lines": [{
                "original_issue_transaction_line_id": original_issue_line_id,
                "quantity_returned": "1",
                "unit": "pcs",
                "return_condition": "usable",
            }],
        },
    )
    assert usable_return.status_code == 201, usable_return.text
    assert usable_return.json()["status"] == "draft"
    usable_return_id = usable_return.json()["id"]

    # A second draft may be prepared before the first is posted. Posting both
    # must still respect the original issue quantity.
    overlapping_draft_return = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-returns",
        headers=storekeeper_headers,
        json={
            "return_code": "RET-API-OVERLAP",
            "original_issue_id": second_issue_id,
            "location_id": location_id,
            "returned_at": now,
            "returned_by_employee_id": receiver_id,
            "received_by_employee_id": storekeeper_employee_id,
            "notes": "Regression case: competing draft return for the same issued quantity.",
            "lines": [{
                "original_issue_transaction_line_id": original_issue_line_id,
                "quantity_returned": "2",
                "unit": "pcs",
                "return_condition": "usable",
            }],
        },
    )
    assert overlapping_draft_return.status_code == 201, overlapping_draft_return.text
    overlapping_draft_return_id = overlapping_draft_return.json()["id"]
    with SessionLocal() as db:
        return_create_event = db.scalar(select(SyncOutboxEvent).where(
            SyncOutboxEvent.company_id == uuid.UUID(company_id),
            SyncOutboxEvent.entity_type == "inventory_stock_return",
            SyncOutboxEvent.entity_id == uuid.UUID(usable_return_id),
        ))
        assert return_create_event is not None
        assert return_create_event.operation_type == "create"
        assert len(return_create_event.payload["lines"]) == 1
        assert return_create_event.payload["lines"][0]["quantity_returned"] == "1.000"
        assert "notes" not in return_create_event.payload
        assert "notes" not in return_create_event.payload["lines"][0]
    posted_usable_return = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-returns/{usable_return_id}/post",
        headers=storekeeper_headers,
    )
    assert posted_usable_return.status_code == 200, posted_usable_return.text
    assert posted_usable_return.json()["status"] == "posted"
    with SessionLocal() as db:
        return_events = db.scalars(select(SyncOutboxEvent).where(
            SyncOutboxEvent.company_id == uuid.UUID(company_id),
            SyncOutboxEvent.entity_type == "inventory_stock_return",
            SyncOutboxEvent.entity_id == uuid.UUID(usable_return_id),
        ).order_by(SyncOutboxEvent.entity_revision)).all()
        assert [event.operation_type for event in return_events] == ["create", "update"]
        assert return_events[-1].payload["status"] == "posted"
        return_transaction_event = db.scalar(select(SyncOutboxEvent).where(
            SyncOutboxEvent.company_id == uuid.UUID(company_id),
            SyncOutboxEvent.entity_type == "inventory_stock_transaction",
            SyncOutboxEvent.entity_id == uuid.UUID(posted_usable_return.json()["stock_transaction_id"]),
        ))
        assert return_transaction_event is not None
        assert {line["return_line_id"] for line in return_transaction_event.payload["lines"]} == {
            line["id"] for line in return_events[0].payload["lines"]
        }

    damaged_return = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-returns",
        headers=storekeeper_headers,
        json={
            "return_code": "RET-API-002",
            "original_issue_id": second_issue_id,
            "location_id": location_id,
            "returned_at": now,
            "returned_by_employee_id": receiver_id,
            "received_by_employee_id": storekeeper_employee_id,
            "notes": "One damaged filter returned for inspection.",
            "lines": [{
                "original_issue_transaction_line_id": original_issue_line_id,
                "quantity_returned": "1",
                "unit": "pcs",
                "return_condition": "damaged",
            }],
        },
    )
    assert damaged_return.status_code == 201, damaged_return.text
    damaged_return_id = damaged_return.json()["id"]
    posted_damaged_return = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-returns/{damaged_return_id}/post",
        headers=storekeeper_headers,
    )
    assert posted_damaged_return.status_code == 200, posted_damaged_return.text
    assert posted_damaged_return.json()["status"] == "posted"

    # The overlapping draft passed draft-time validation, but must not post
    # after the usable and damaged returns have consumed the original issue.
    rejected_overlapping_post = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-returns/{overlapping_draft_return_id}/post",
        headers=storekeeper_headers,
    )
    assert rejected_overlapping_post.status_code == 409, rejected_overlapping_post.text
    with SessionLocal() as db:
        overlapping_record = db.get(
            InventoryStockReturn, uuid.UUID(overlapping_draft_return_id)
        )
        assert overlapping_record.status == "draft"
        overlapping_transaction = db.get(
            InventoryStockTransaction, overlapping_record.stock_transaction_id
        )
        assert overlapping_transaction.status == "draft"

    return_list = client.get(
        f"/api/v1/companies/{company_id}/inventory/stock-returns?original_issue_id={second_issue_id}",
        headers=headers,
    )
    assert return_list.status_code == 200, return_list.text
    assert {row["id"] for row in return_list.json()} == {
        usable_return_id, damaged_return_id, overlapping_draft_return_id
    }

    excess_return = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-returns",
        headers=storekeeper_headers,
        json={
            "return_code": "RET-API-003",
            "original_issue_id": second_issue_id,
            "location_id": location_id,
            "returned_at": now,
            "returned_by_employee_id": receiver_id,
            "received_by_employee_id": storekeeper_employee_id,
            "lines": [{
                "original_issue_transaction_line_id": original_issue_line_id,
                "quantity_returned": "0.1",
                "unit": "pcs",
                "return_condition": "usable",
            }],
        },
    )
    assert excess_return.status_code == 409

    returned_availability = client.get(
        f"/api/v1/companies/{company_id}/inventory/availability?item_id={item_id}&location_id={location_id}",
        headers=headers,
    )
    assert returned_availability.status_code == 200, returned_availability.text
    available_row = next(row for row in returned_availability.json() if row["stock_condition"] == "available")
    damaged_row = next(row for row in returned_availability.json() if row["stock_condition"] == "damaged")
    assert available_row["quantity_on_hand"] == "7.000"
    assert damaged_row["quantity_on_hand"] == "1.000"

    # Posted issue identity cannot be altered directly in the database.
    with SessionLocal() as db:
        with pytest.raises(IntegrityError):
            db.execute(
                text("UPDATE inventory_stock_issues SET issue_code=:code WHERE id=:issue_id"),
                {"code": "ISS-TAMPERED", "issue_id": issue_id},
            )
        db.rollback()

    # Dispatch moves stock out of the source immediately, but it remains
    # visible as in-transit until the destination records each physical arrival.
    destination_response = client.post(
        f"/api/v1/companies/{company_id}/inventory/locations",
        headers=headers,
        json={
            "location_code": "CAMP-2-STORE",
            "name": "Camp 2 Store",
            "location_type": "warehouse",
        },
    )
    assert destination_response.status_code == 201, destination_response.text
    destination_id = destination_response.json()["id"]

    transfer_response = client.post(
        f"/api/v1/companies/{company_id}/inventory/transfers",
        headers=headers,
        json={
            "transfer_code": "TRF-API-001",
            "source_location_id": location_id,
            "destination_location_id": destination_id,
            "requested_at": now,
            "notes": "Transfer between camp stores.",
            "lines": [{
                "item_id": item_id,
                "quantity_dispatched": "4",
                "unit": "pcs",
                "stock_condition": "available",
            }],
        },
    )
    assert transfer_response.status_code == 201, transfer_response.text
    transfer_id = transfer_response.json()["id"]
    with SessionLocal() as db:
        transfer_create_event = db.scalar(select(SyncOutboxEvent).where(
            SyncOutboxEvent.company_id == company_id,
            SyncOutboxEvent.entity_type == "inventory_stock_transfer",
            SyncOutboxEvent.entity_id == uuid.UUID(transfer_id),
        ))
        assert transfer_create_event is not None
        assert transfer_create_event.operation_type == "create"
        assert transfer_create_event.payload["status"] == "draft"
        assert len(transfer_create_event.payload["lines"]) == 1
        assert "notes" not in transfer_create_event.payload
        assert "created_by_user_id" not in transfer_create_event.payload
    transfer_lines = client.get(
        f"/api/v1/companies/{company_id}/inventory/transfers/{transfer_id}/lines",
        headers=headers,
    )
    assert transfer_lines.status_code == 200, transfer_lines.text
    transfer_line_id = transfer_lines.json()[0]["id"]

    excessive_transfer = client.post(
        f"/api/v1/companies/{company_id}/inventory/transfers",
        headers=headers,
        json={
            "transfer_code": "TRF-API-OVER",
            "source_location_id": location_id,
            "destination_location_id": destination_id,
            "requested_at": now,
            "lines": [{
                "item_id": item_id,
                "quantity_dispatched": "100",
                "unit": "pcs",
                "stock_condition": "available",
            }],
        },
    )
    assert excessive_transfer.status_code == 201, excessive_transfer.text
    excessive_dispatch = client.post(
        f"/api/v1/companies/{company_id}/inventory/transfers/{excessive_transfer.json()['id']}/dispatch",
        headers=storekeeper_headers,
        json={
            "dispatched_at": now,
            "dispatched_by_employee_id": storekeeper_employee_id,
        },
    )
    assert excessive_dispatch.status_code == 409

    dispatched_transfer = client.post(
        f"/api/v1/companies/{company_id}/inventory/transfers/{transfer_id}/dispatch",
        headers=storekeeper_headers,
        json={
            "dispatched_at": now,
            "dispatched_by_employee_id": storekeeper_employee_id,
        },
    )
    assert dispatched_transfer.status_code == 200, dispatched_transfer.text
    assert dispatched_transfer.json()["status"] == "in_transit"
    with SessionLocal() as db:
        transfer_events = db.scalars(select(SyncOutboxEvent).where(
            SyncOutboxEvent.company_id == company_id,
            SyncOutboxEvent.entity_type == "inventory_stock_transfer",
            SyncOutboxEvent.entity_id == uuid.UUID(transfer_id),
        ).order_by(SyncOutboxEvent.entity_revision)).all()
        assert [event.operation_type for event in transfer_events] == ["create", "update"]
        assert transfer_events[-1].payload["status"] == "in_transit"
        assert "updated_at" in transfer_events[-1].payload
        assert "dispatched_by_user_id" not in transfer_events[-1].payload
        dispatch_transaction_event = db.scalar(select(SyncOutboxEvent).where(
            SyncOutboxEvent.company_id == company_id,
            SyncOutboxEvent.entity_type == "inventory_stock_transaction",
            SyncOutboxEvent.entity_id == uuid.UUID(dispatched_transfer.json()["dispatch_transaction_id"]),
        ))
        assert dispatch_transaction_event is not None
        assert dispatch_transaction_event.payload["lines"][0]["transfer_line_id"] == transfer_line_id

    source_after_dispatch = client.get(
        f"/api/v1/companies/{company_id}/inventory/availability?item_id={item_id}&location_id={location_id}",
        headers=headers,
    )
    source_available = next(row for row in source_after_dispatch.json() if row["stock_condition"] == "available")
    assert source_available["quantity_on_hand"] == "3.000"

    in_transit = client.get(
        f"/api/v1/companies/{company_id}/inventory/transfers/in-transit?transfer_id={transfer_id}",
        headers=headers,
    )
    assert in_transit.status_code == 200, in_transit.text
    assert in_transit.json()[0]["quantity_in_transit"] == 4.0
    destination_before_receipt = client.get(
        f"/api/v1/companies/{company_id}/inventory/availability?item_id={item_id}&location_id={destination_id}",
        headers=headers,
    )
    assert destination_before_receipt.status_code == 200, destination_before_receipt.text
    assert destination_before_receipt.json() == []

    first_arrival = client.post(
        f"/api/v1/companies/{company_id}/inventory/transfers/{transfer_id}/receive",
        headers=storekeeper_headers,
        json={
            "receipt_code": "TRR-API-001",
            "received_at": now,
            "received_by_employee_id": storekeeper_employee_id,
            "lines": [
                {
                    "transfer_line_id": transfer_line_id,
                    "quantity_received": "2",
                    "stock_condition": "available",
                },
                {
                    "transfer_line_id": transfer_line_id,
                    "quantity_received": "1",
                    "stock_condition": "damaged",
                },
            ],
        },
    )
    # One transfer line may appear only once per receipt event. The duplicate
    # above is deliberately rejected by request validation; receive the two
    # condition buckets in separate receipt events below.
    assert first_arrival.status_code == 422

    first_arrival = client.post(
        f"/api/v1/companies/{company_id}/inventory/transfers/{transfer_id}/receive",
        headers=storekeeper_headers,
        json={
            "receipt_code": "TRR-API-001",
            "received_at": now,
            "received_by_employee_id": storekeeper_employee_id,
            "lines": [{
                "transfer_line_id": transfer_line_id,
                "quantity_received": "2",
                "stock_condition": "available",
            }],
        },
    )
    assert first_arrival.status_code == 201, first_arrival.text
    assert first_arrival.json()["status"] == "posted"
    with SessionLocal() as db:
        receipt_event = db.scalar(select(SyncOutboxEvent).where(
            SyncOutboxEvent.company_id == company_id,
            SyncOutboxEvent.entity_type == "inventory_stock_transfer_receipt",
            SyncOutboxEvent.entity_id == uuid.UUID(first_arrival.json()["id"]),
        ))
        assert receipt_event is not None
        assert receipt_event.operation_type == "create"
        assert receipt_event.payload["status"] == "posted"
        assert len(receipt_event.payload["lines"]) == 1
        assert "notes" not in receipt_event.payload
        assert "received_by_user_id" not in receipt_event.payload
        receipt_transaction_event = db.scalar(select(SyncOutboxEvent).where(
            SyncOutboxEvent.company_id == company_id,
            SyncOutboxEvent.entity_type == "inventory_stock_transaction",
            SyncOutboxEvent.entity_id == uuid.UUID(first_arrival.json()["stock_transaction_id"]),
        ))
        assert receipt_transaction_event is not None
        assert receipt_transaction_event.payload["lines"][0]["transfer_receipt_line_id"] == receipt_event.payload["lines"][0]["id"]

    excess_arrival = client.post(
        f"/api/v1/companies/{company_id}/inventory/transfers/{transfer_id}/receive",
        headers=storekeeper_headers,
        json={
            "receipt_code": "TRR-API-OVER",
            "received_at": now,
            "received_by_employee_id": storekeeper_employee_id,
            "lines": [{
                "transfer_line_id": transfer_line_id,
                "quantity_received": "2.1",
                "stock_condition": "available",
            }],
        },
    )
    assert excess_arrival.status_code == 409

    second_arrival = client.post(
        f"/api/v1/companies/{company_id}/inventory/transfers/{transfer_id}/receive",
        headers=storekeeper_headers,
        json={
            "receipt_code": "TRR-API-002",
            "received_at": now,
            "received_by_employee_id": storekeeper_employee_id,
            "lines": [{
                "transfer_line_id": transfer_line_id,
                "quantity_received": "1",
                "stock_condition": "damaged",
            }],
        },
    )
    assert second_arrival.status_code == 201, second_arrival.text
    assert second_arrival.json()["status"] == "posted"

    partial_transfer = client.get(
        f"/api/v1/companies/{company_id}/inventory/transfers",
        headers=headers,
    )
    assert next(row for row in partial_transfer.json() if row["id"] == transfer_id)["status"] == "partially_received"
    in_transit = client.get(
        f"/api/v1/companies/{company_id}/inventory/transfers/in-transit?transfer_id={transfer_id}",
        headers=headers,
    )
    assert in_transit.status_code == 200, in_transit.text
    assert in_transit.json()[0]["quantity_in_transit"] == 1.0

    final_arrival = client.post(
        f"/api/v1/companies/{company_id}/inventory/transfers/{transfer_id}/receive",
        headers=storekeeper_headers,
        json={
            "receipt_code": "TRR-API-003",
            "received_at": now,
            "received_by_employee_id": storekeeper_employee_id,
            "lines": [{
                "transfer_line_id": transfer_line_id,
                "quantity_received": "1",
                "stock_condition": "available",
            }],
        },
    )
    assert final_arrival.status_code == 201, final_arrival.text
    completed_transfer = client.get(
        f"/api/v1/companies/{company_id}/inventory/transfers",
        headers=headers,
    )
    assert next(row for row in completed_transfer.json() if row["id"] == transfer_id)["status"] == "received"
    transfer_receipts = client.get(
        f"/api/v1/companies/{company_id}/inventory/transfers/{transfer_id}/receipts",
        headers=headers,
    )
    assert transfer_receipts.status_code == 200, transfer_receipts.text
    assert len(transfer_receipts.json()) == 3
    first_receipt_id = transfer_receipts.json()[0]["id"]
    first_receipt_lines = client.get(
        f"/api/v1/companies/{company_id}/inventory/transfers/{transfer_id}/receipts/{first_receipt_id}/lines",
        headers=headers,
    )
    assert first_receipt_lines.status_code == 200, first_receipt_lines.text
    assert first_receipt_lines.json()[0]["stock_condition"] == "available"
    in_transit = client.get(
        f"/api/v1/companies/{company_id}/inventory/transfers/in-transit?transfer_id={transfer_id}",
        headers=headers,
    )
    assert in_transit.status_code == 200, in_transit.text
    assert in_transit.json() == []

    destination_stock = client.get(
        f"/api/v1/companies/{company_id}/inventory/availability?item_id={item_id}&location_id={destination_id}",
        headers=headers,
    )
    assert destination_stock.status_code == 200, destination_stock.text
    destination_available = next(row for row in destination_stock.json() if row["stock_condition"] == "available")
    destination_damaged = next(row for row in destination_stock.json() if row["stock_condition"] == "damaged")
    assert destination_available["quantity_on_hand"] == "3.000"
    assert destination_damaged["quantity_on_hand"] == "1.000"

    # A second transfer demonstrates the controlled missing-in-transit path.
    # Use a separate item so this loss scenario does not alter the original
    # item's later physical-count expectations.
    loss_item_response = client.post(
        f"/api/v1/companies/{company_id}/inventory/items",
        headers=headers,
        json={
            "item_code": "FILTER-LOSS-API",
            "name": "Transfer Loss Test Filter",
            "category": "machinery_filters",
            "stock_method": "quantity",
            "base_unit": "pcs",
        },
    )
    assert loss_item_response.status_code == 201, loss_item_response.text
    loss_item_id = loss_item_response.json()["id"]
    loss_item_receipt = client.post(
        f"/api/v1/companies/{company_id}/inventory/goods-receipts",
        headers=headers,
        json={
            "receipt_code": "GRN-LOSS-API",
            "location_id": location_id,
            "received_at": now,
            "received_by_employee_id": receiver_id,
            "supplier_name": "Transfer loss test supplier",
            "lines": [{
                "item_id": loss_item_id,
                "quantity_expected": "2",
                "quantity_received": "2",
                "quantity_accepted": "2",
                "quantity_rejected": "0",
                "unit": "pcs",
                "stock_condition": "available",
            }],
        },
    )
    assert loss_item_receipt.status_code == 201, loss_item_receipt.text
    loss_item_receipt_post = client.post(
        f"/api/v1/companies/{company_id}/inventory/goods-receipts/{loss_item_receipt.json()['id']}/post",
        headers=headers,
    )
    assert loss_item_receipt_post.status_code == 200, loss_item_receipt_post.text

    loss_transfer = client.post(
        f"/api/v1/companies/{company_id}/inventory/transfers",
        headers=headers,
        json={
            "transfer_code": "TRF-LOSS-API",
            "source_location_id": location_id,
            "destination_location_id": destination_id,
            "requested_at": now,
            "notes": "Second camp transfer with one missing item.",
            "lines": [{
                "item_id": loss_item_id,
                "quantity_dispatched": "2",
                "unit": "pcs",
                "stock_condition": "available",
            }],
        },
    )
    assert loss_transfer.status_code == 201, loss_transfer.text
    loss_transfer_id = loss_transfer.json()["id"]
    loss_transfer_lines = client.get(
        f"/api/v1/companies/{company_id}/inventory/transfers/{loss_transfer_id}/lines",
        headers=headers,
    )
    assert loss_transfer_lines.status_code == 200, loss_transfer_lines.text
    loss_transfer_line_id = loss_transfer_lines.json()[0]["id"]
    loss_dispatch = client.post(
        f"/api/v1/companies/{company_id}/inventory/transfers/{loss_transfer_id}/dispatch",
        headers=storekeeper_headers,
        json={
            "dispatched_at": now,
            "dispatched_by_employee_id": storekeeper_employee_id,
        },
    )
    assert loss_dispatch.status_code == 200, loss_dispatch.text

    discrepancy_report = client.post(
        f"/api/v1/companies/{company_id}/inventory/transfers/{loss_transfer_id}/discrepancies",
        headers=storekeeper_headers,
        json={
            "discrepancy_code": "DSP-LOSS-API",
            "reported_at": now,
            "reported_by_employee_id": storekeeper_employee_id,
            "reason_code": "missing",
            "reason_details": "One filter was not present at the receiving camp after the vehicle was unloaded.",
            "lines": [{"transfer_line_id": loss_transfer_line_id, "quantity_lost": "1"}],
        },
    )
    assert discrepancy_report.status_code == 201, discrepancy_report.text
    discrepancy_id = discrepancy_report.json()["id"]
    assert discrepancy_report.json()["status"] == "draft"
    with SessionLocal() as db:
        discrepancy_create_event = db.scalar(select(SyncOutboxEvent).where(
            SyncOutboxEvent.company_id == company_id,
            SyncOutboxEvent.entity_type == "inventory_stock_transfer_discrepancy",
            SyncOutboxEvent.entity_id == uuid.UUID(discrepancy_id),
        ))
        assert discrepancy_create_event is not None
        assert discrepancy_create_event.operation_type == "create"
        assert discrepancy_create_event.payload["reason_code"] == "missing"
        assert discrepancy_create_event.payload["lines"][0]["quantity_lost"] == "1.000"
        assert "reason_details" not in discrepancy_create_event.payload
        assert "notes" not in discrepancy_create_event.payload
        assert "created_by_user_id" not in discrepancy_create_event.payload

    reporter_cannot_review = client.post(
        f"/api/v1/companies/{company_id}/inventory/transfers/{loss_transfer_id}/discrepancies/{discrepancy_id}/review",
        headers=storekeeper_headers,
    )
    assert reporter_cannot_review.status_code == 403

    discrepancy_review = client.post(
        f"/api/v1/companies/{company_id}/inventory/transfers/{loss_transfer_id}/discrepancies/{discrepancy_id}/review",
        headers=headers,
    )
    assert discrepancy_review.status_code == 200, discrepancy_review.text
    assert discrepancy_review.json()["status"] == "reviewed"
    discrepancy_close = client.post(
        f"/api/v1/companies/{company_id}/inventory/transfers/{loss_transfer_id}/discrepancies/{discrepancy_id}/close",
        headers=headers,
    )
    assert discrepancy_close.status_code == 200, discrepancy_close.text
    assert discrepancy_close.json()["status"] == "posted"
    with SessionLocal() as db:
        discrepancy_events = db.scalars(select(SyncOutboxEvent).where(
            SyncOutboxEvent.company_id == company_id,
            SyncOutboxEvent.entity_type == "inventory_stock_transfer_discrepancy",
            SyncOutboxEvent.entity_id == uuid.UUID(discrepancy_id),
        ).order_by(SyncOutboxEvent.entity_revision)).all()
        assert [event.operation_type for event in discrepancy_events] == ["create", "update", "update"]
        assert [event.payload["status"] for event in discrepancy_events] == ["draft", "reviewed", "posted"]
        assert "posted_by_user_id" not in discrepancy_events[-1].payload
        assert "cancellation_reason" not in discrepancy_events[-1].payload

    discrepancy_lines = client.get(
        f"/api/v1/companies/{company_id}/inventory/transfers/{loss_transfer_id}/discrepancies/{discrepancy_id}/lines",
        headers=headers,
    )
    assert discrepancy_lines.status_code == 200, discrepancy_lines.text
    assert discrepancy_lines.json()[0]["quantity_lost"] == "1.000"

    loss_in_transit = client.get(
        f"/api/v1/companies/{company_id}/inventory/transfers/in-transit?transfer_id={loss_transfer_id}",
        headers=headers,
    )
    assert loss_in_transit.status_code == 200, loss_in_transit.text
    assert loss_in_transit.json()[0]["quantity_closed_lost"] == 1.0
    assert loss_in_transit.json()[0]["quantity_in_transit"] == 1.0

    over_loss_report = client.post(
        f"/api/v1/companies/{company_id}/inventory/transfers/{loss_transfer_id}/discrepancies",
        headers=storekeeper_headers,
        json={
            "discrepancy_code": "DSP-LOSS-OVER",
            "reported_at": now,
            "reported_by_employee_id": storekeeper_employee_id,
            "reason_code": "missing",
            "reason_details": "Attempt to close more quantity than remains in transit.",
            "lines": [{"transfer_line_id": loss_transfer_line_id, "quantity_lost": "2"}],
        },
    )
    assert over_loss_report.status_code == 409

    # Cancelling an unposted discrepancy must preserve stock and transit
    # quantities while retaining the cancellation evidence.
    cancellable_discrepancy = client.post(
        f"/api/v1/companies/{company_id}/inventory/transfers/{loss_transfer_id}/discrepancies",
        headers=storekeeper_headers,
        json={
            "discrepancy_code": "DSP-LOSS-CANCEL",
            "reported_at": now,
            "reported_by_employee_id": storekeeper_employee_id,
            "reason_code": "missing",
            "reason_details": "The item could not initially be located.",
            "lines": [{"transfer_line_id": loss_transfer_line_id, "quantity_lost": "1"}],
        },
    )
    assert cancellable_discrepancy.status_code == 201, cancellable_discrepancy.text
    cancellable_discrepancy_id = cancellable_discrepancy.json()["id"]

    cancellation_reason = "The item was located before the discrepancy was closed."
    cancelled_discrepancy = client.post(
        f"/api/v1/companies/{company_id}/inventory/transfers/{loss_transfer_id}/discrepancies/{cancellable_discrepancy_id}/cancel",
        headers=storekeeper_headers,
        json={"reason": cancellation_reason},
    )
    assert cancelled_discrepancy.status_code == 200, cancelled_discrepancy.text
    cancelled_data = cancelled_discrepancy.json()
    assert cancelled_data["status"] == "cancelled"
    assert cancelled_data["cancellation_reason"] == cancellation_reason
    assert cancelled_data["cancelled_by_user_id"] is not None
    assert cancelled_data["cancelled_at"] is not None

    with SessionLocal() as db:
        cancellation_events = db.scalars(select(SyncOutboxEvent).where(
            SyncOutboxEvent.company_id == company_id,
            SyncOutboxEvent.entity_type == "inventory_stock_transfer_discrepancy",
            SyncOutboxEvent.entity_id == uuid.UUID(cancellable_discrepancy_id),
        ).order_by(SyncOutboxEvent.entity_revision)).all()
        assert [event.operation_type for event in cancellation_events] == ["create", "update"]
        assert [event.payload["status"] for event in cancellation_events] == ["draft", "cancelled"]
        assert "cancellation_reason" not in cancellation_events[-1].payload
        assert "cancelled_by_user_id" not in cancellation_events[-1].payload

    cancellation_in_transit = client.get(
        f"/api/v1/companies/{company_id}/inventory/transfers/in-transit?transfer_id={loss_transfer_id}",
        headers=headers,
    )
    assert cancellation_in_transit.status_code == 200, cancellation_in_transit.text
    assert cancellation_in_transit.json()[0]["quantity_closed_lost"] == 1.0
    assert cancellation_in_transit.json()[0]["quantity_in_transit"] == 1.0

    repeated_cancellation = client.post(
        f"/api/v1/companies/{company_id}/inventory/transfers/{loss_transfer_id}/discrepancies/{cancellable_discrepancy_id}/cancel",
        headers=storekeeper_headers,
        json={"reason": cancellation_reason},
    )
    assert repeated_cancellation.status_code == 409

    # A reviewed discrepancy requires review authority to cancel.
    reviewed_cancellable_discrepancy = client.post(
        f"/api/v1/companies/{company_id}/inventory/transfers/{loss_transfer_id}/discrepancies",
        headers=storekeeper_headers,
        json={
            "discrepancy_code": "DSP-LOSS-CANCEL-REV",
            "reported_at": now,
            "reported_by_employee_id": storekeeper_employee_id,
            "reason_code": "missing",
            "reason_details": "The item was initially unaccounted for during the receiving check.",
            "lines": [{"transfer_line_id": loss_transfer_line_id, "quantity_lost": "1"}],
        },
    )
    assert reviewed_cancellable_discrepancy.status_code == 201, reviewed_cancellable_discrepancy.text
    reviewed_cancellable_discrepancy_id = reviewed_cancellable_discrepancy.json()["id"]

    review_for_cancellation = client.post(
        f"/api/v1/companies/{company_id}/inventory/transfers/{loss_transfer_id}/discrepancies/{reviewed_cancellable_discrepancy_id}/review",
        headers=headers,
    )
    assert review_for_cancellation.status_code == 200, review_for_cancellation.text
    assert review_for_cancellation.json()["status"] == "reviewed"

    # A reviewer scoped only to the destination site must not cancel a
    # reviewed discrepancy spanning two independently scoped locations.
    source_site_response = client.post(
        f"/api/v1/companies/{company_id}/sites",
        headers=headers,
        json={
            "code": f"DISC-SRC-{uuid.uuid4().hex[:8].upper()}",
            "name": "Discrepancy Source Site",
        },
    )
    assert source_site_response.status_code == 201, source_site_response.text
    destination_site_response = client.post(
        f"/api/v1/companies/{company_id}/sites",
        headers=headers,
        json={
            "code": f"DISC-DST-{uuid.uuid4().hex[:8].upper()}",
            "name": "Discrepancy Destination Site",
        },
    )
    assert destination_site_response.status_code == 201, destination_site_response.text

    source_site_id = uuid.UUID(source_site_response.json()["id"])
    destination_site_id = uuid.UUID(destination_site_response.json()["id"])

    with SessionLocal() as db:
        source_location = db.get(InventoryLocation, uuid.UUID(location_id))
        destination_location = db.get(InventoryLocation, uuid.UUID(destination_id))
        assert source_location is not None
        assert destination_location is not None
        source_location.site_id = source_site_id
        destination_location.site_id = destination_site_id

        reviewer_suffix = uuid.uuid4().hex[:10]
        scoped_reviewer = User(
            username=f"discrepancy_reviewer_{reviewer_suffix}",
            email=f"discrepancy_reviewer_{reviewer_suffix}@example.invalid",
            password_hash=hash_password("Test-Password-2026!"),
            is_active=True,
        )
        scoped_reviewer_role = Role(
            company_id=uuid.UUID(company_id),
            code=f"discrepancy_reviewer_{reviewer_suffix}",
            name="Destination-Scoped Discrepancy Reviewer",
            description="Test-only reviewer scoped to the destination site.",
        )
        db.add_all([scoped_reviewer, scoped_reviewer_role])
        db.flush()

        scoped_reviewer_membership = CompanyMembership(
            user_id=scoped_reviewer.id,
            company_id=uuid.UUID(company_id),
            is_active=True,
        )
        db.add(scoped_reviewer_membership)
        db.flush()

        db.add(MembershipRole(
            membership_id=scoped_reviewer_membership.id,
            company_id=uuid.UUID(company_id),
            role_id=scoped_reviewer_role.id,
            scope_type="site",
            site_id=destination_site_id,
        ))

        review_permission = db.scalar(
            select(Permission).where(
                Permission.code == "inventory.transfers.discrepancy.review"
            )
        )
        assert review_permission is not None
        db.add(RolePermission(
            role_id=scoped_reviewer_role.id,
            permission_id=review_permission.id,
        ))
        scoped_reviewer_username = scoped_reviewer.username
        db.commit()

    scoped_reviewer_login = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": scoped_reviewer_username,
            "password": "Test-Password-2026!",
        },
    )
    assert scoped_reviewer_login.status_code == 200, scoped_reviewer_login.text
    scoped_reviewer_headers = {
        "Authorization": f"Bearer {scoped_reviewer_login.json()['access_token']}"
    }

    destination_only_cancellation = client.post(
        f"/api/v1/companies/{company_id}/inventory/transfers/{loss_transfer_id}/discrepancies/{reviewed_cancellable_discrepancy_id}/cancel",
        headers=scoped_reviewer_headers,
        json={"reason": "Destination-only reviewer must not cancel a cross-site discrepancy."},
    )
    assert destination_only_cancellation.status_code == 403, destination_only_cancellation.text

    with SessionLocal() as db:
        unchanged_status = db.execute(
            text(
                "SELECT status FROM inventory_stock_transfer_discrepancies "
                "WHERE id = :discrepancy_id"
            ),
            {"discrepancy_id": uuid.UUID(reviewed_cancellable_discrepancy_id)},
        ).scalar_one()
        assert unchanged_status == "reviewed"

    reporter_cannot_cancel_reviewed = client.post(
        f"/api/v1/companies/{company_id}/inventory/transfers/{loss_transfer_id}/discrepancies/{reviewed_cancellable_discrepancy_id}/cancel",
        headers=storekeeper_headers,
        json={"reason": "The item was located before closure."},
    )
    assert reporter_cannot_cancel_reviewed.status_code == 403

    reviewed_cancellation_reason = "The item was located and verified before closure."
    reviewer_cancels_discrepancy = client.post(
        f"/api/v1/companies/{company_id}/inventory/transfers/{loss_transfer_id}/discrepancies/{reviewed_cancellable_discrepancy_id}/cancel",
        headers=headers,
        json={"reason": reviewed_cancellation_reason},
    )
    assert reviewer_cancels_discrepancy.status_code == 200, reviewer_cancels_discrepancy.text
    reviewed_cancelled_data = reviewer_cancels_discrepancy.json()
    assert reviewed_cancelled_data["status"] == "cancelled"
    assert reviewed_cancelled_data["cancellation_reason"] == reviewed_cancellation_reason
    assert reviewed_cancelled_data["reviewed_by_user_id"] == reviewed_cancelled_data["cancelled_by_user_id"]
    assert reviewed_cancelled_data["cancelled_at"] is not None

    with SessionLocal() as db:
        reviewed_cancellation_events = db.scalars(select(SyncOutboxEvent).where(
            SyncOutboxEvent.company_id == company_id,
            SyncOutboxEvent.entity_type == "inventory_stock_transfer_discrepancy",
            SyncOutboxEvent.entity_id == uuid.UUID(reviewed_cancellable_discrepancy_id),
        ).order_by(SyncOutboxEvent.entity_revision)).all()
        assert [event.operation_type for event in reviewed_cancellation_events] == ["create", "update", "update"]
        assert [event.payload["status"] for event in reviewed_cancellation_events] == [
            "draft", "reviewed", "cancelled",
        ]
        assert "cancellation_reason" not in reviewed_cancellation_events[-1].payload
        assert "cancelled_by_user_id" not in reviewed_cancellation_events[-1].payload

    reviewed_cancellation_in_transit = client.get(
        f"/api/v1/companies/{company_id}/inventory/transfers/in-transit?transfer_id={loss_transfer_id}",
        headers=headers,
    )
    assert reviewed_cancellation_in_transit.status_code == 200, reviewed_cancellation_in_transit.text
    assert reviewed_cancellation_in_transit.json()[0]["quantity_closed_lost"] == 1.0
    assert reviewed_cancellation_in_transit.json()[0]["quantity_in_transit"] == 1.0

    final_loss_transfer_arrival = client.post(
        f"/api/v1/companies/{company_id}/inventory/transfers/{loss_transfer_id}/receive",
        headers=storekeeper_headers,
        json={
            "receipt_code": "TRR-LOSS-API",
            "received_at": now,
            "received_by_employee_id": storekeeper_employee_id,
            "lines": [{
                "transfer_line_id": loss_transfer_line_id,
                "quantity_received": "1",
                "stock_condition": "available",
            }],
        },
    )
    assert final_loss_transfer_arrival.status_code == 201, final_loss_transfer_arrival.text
    with SessionLocal() as db:
        loss_transfer_events = db.scalars(select(SyncOutboxEvent).where(
            SyncOutboxEvent.company_id == company_id,
            SyncOutboxEvent.entity_type == "inventory_stock_transfer",
            SyncOutboxEvent.entity_id == uuid.UUID(loss_transfer_id),
        ).order_by(SyncOutboxEvent.entity_revision)).all()
        assert loss_transfer_events[0].operation_type == "create"
        assert [event.payload["status"] for event in loss_transfer_events[1:]] == [
            "in_transit", "in_transit", "closed_with_discrepancy",
        ]
    closed_loss_transfer = client.get(
        f"/api/v1/companies/{company_id}/inventory/transfers",
        headers=headers,
    )
    assert next(row for row in closed_loss_transfer.json() if row["id"] == loss_transfer_id)["status"] == "closed_with_discrepancy"
    closed_loss_transfer_filtered = client.get(
        f"/api/v1/companies/{company_id}/inventory/transfers?status=closed_with_discrepancy",
        headers=headers,
    )
    assert closed_loss_transfer_filtered.status_code == 200, closed_loss_transfer_filtered.text
    assert [row["id"] for row in closed_loss_transfer_filtered.json()] == [loss_transfer_id]
    closed_loss_in_transit = client.get(
        f"/api/v1/companies/{company_id}/inventory/transfers/in-transit?transfer_id={loss_transfer_id}",
        headers=headers,
    )
    assert closed_loss_in_transit.status_code == 200, closed_loss_in_transit.text
    assert closed_loss_in_transit.json() == []

    # A count snapshot is protected against stock movements made while the
    # physical count is underway. The reviewer must be a different user.
    stale_count = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-counts",
        headers=storekeeper_headers,
        json={
            "count_code": "CNT-API-STALE",
            "location_id": location_id,
            "counted_at": now,
            "counted_by_employee_id": storekeeper_employee_id,
            "lines": [
                {"item_id": item_id, "counted_quantity": "3", "unit": "pcs", "stock_condition": "available"},
                {"item_id": item_id, "counted_quantity": "1", "unit": "pcs", "stock_condition": "damaged"},
            ],
        },
    )
    assert stale_count.status_code == 201, stale_count.text
    stale_count_id = stale_count.json()["id"]

    count_intervening_receipt = client.post(
        f"/api/v1/companies/{company_id}/inventory/goods-receipts",
        headers=headers,
        json={
            "receipt_code": "RCPT-COUNT-STALE",
            "location_id": location_id,
            "received_at": now,
            "received_by_employee_id": storekeeper_employee_id,
            "supplier_name": "Count movement test",
            "lines": [{
                "item_id": item_id,
                "quantity_received": "1",
                "quantity_accepted": "1",
                "quantity_rejected": "0",
                "unit": "pcs",
                "stock_condition": "available",
            }],
        },
    )
    assert count_intervening_receipt.status_code == 201, count_intervening_receipt.text
    count_intervening_post = client.post(
        f"/api/v1/companies/{company_id}/inventory/goods-receipts/{count_intervening_receipt.json()['id']}/post",
        headers=headers,
    )
    assert count_intervening_post.status_code == 200, count_intervening_post.text

    stale_review = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-counts/{stale_count_id}/review",
        headers=headers,
    )
    assert stale_review.status_code == 409
    stale_cancel = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-counts/{stale_count_id}/cancel",
        headers=storekeeper_headers,
        json={"reason": "Stock moved after snapshot; count must be repeated."},
    )
    assert stale_cancel.status_code == 200, stale_cancel.text
    assert stale_cancel.json()["status"] == "cancelled"

    reconciled_count = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-counts",
        headers=storekeeper_headers,
        json={
            "count_code": "CNT-API-001",
            "location_id": location_id,
            "counted_at": now,
            "counted_by_employee_id": storekeeper_employee_id,
            "notes": "Physical count after receipt movement.",
            "lines": [
                {"item_id": item_id, "counted_quantity": "4", "unit": "pcs", "stock_condition": "available"},
                {"item_id": item_id, "counted_quantity": "1", "unit": "pcs", "stock_condition": "damaged"},
            ],
        },
    )
    assert reconciled_count.status_code == 201, reconciled_count.text
    reconciled_count_id = reconciled_count.json()["id"]
    count_lines = client.get(
        f"/api/v1/companies/{company_id}/inventory/stock-counts/{reconciled_count_id}/lines",
        headers=headers,
    )
    assert count_lines.status_code == 200, count_lines.text
    available_count_line = next(row for row in count_lines.json() if row["stock_condition"] == "available")
    assert available_count_line["system_quantity"] == "4.000"
    assert available_count_line["variance"] == "0.000"

    corrected_count_line = client.put(
        f"/api/v1/companies/{company_id}/inventory/stock-counts/{reconciled_count_id}/lines/{available_count_line['id']}",
        headers=storekeeper_headers,
        json={"counted_quantity": "3"},
    )
    assert corrected_count_line.status_code == 200, corrected_count_line.text
    assert corrected_count_line.json()["variance"] == "-1.000"
    with SessionLocal() as db:
        correction_event = db.scalar(
            select(AuditLog).where(
                AuditLog.company_id == uuid.UUID(company_id),
                AuditLog.action == "inventory.stock_count_line_corrected",
                AuditLog.entity_id == available_count_line["id"],
            )
        )
        assert correction_event is not None
        assert correction_event.actor_user_id == uuid.UUID(storekeeper_user_id)
        assert correction_event.details["counted_quantity_before"] == "4.000"
        assert correction_event.details["counted_quantity_after"] == "3"
        assert correction_event.details["variance_before"] == "0.000"
        assert correction_event.details["variance_after"] == "-1.000"

    count_review = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-counts/{reconciled_count_id}/review",
        headers=headers,
    )
    assert count_review.status_code == 200, count_review.text
    assert count_review.json()["status"] == "reviewed"
    count_post = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-counts/{reconciled_count_id}/post",
        headers=headers,
    )
    assert count_post.status_code == 200, count_post.text
    assert count_post.json()["status"] == "posted"
    assert count_post.json()["posted_transaction_id"] is not None

    source_after_count = client.get(
        f"/api/v1/companies/{company_id}/inventory/availability?item_id={item_id}&location_id={location_id}",
        headers=headers,
    )
    source_available_after_count = next(row for row in source_after_count.json() if row["stock_condition"] == "available")
    assert source_available_after_count["quantity_on_hand"] == "3.000"

    zero_variance_count = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-counts",
        headers=storekeeper_headers,
        json={
            "count_code": "CNT-API-ZERO",
            "location_id": destination_id,
            "counted_at": now,
            "counted_by_employee_id": storekeeper_employee_id,
            "lines": [
                {"item_id": item_id, "counted_quantity": "3", "unit": "pcs", "stock_condition": "available"},
                {"item_id": item_id, "counted_quantity": "1", "unit": "pcs", "stock_condition": "damaged"},
                {"item_id": loss_item_id, "counted_quantity": "1", "unit": "pcs", "stock_condition": "available"},
            ],
        },
    )
    assert zero_variance_count.status_code == 201, zero_variance_count.text
    zero_count_id = zero_variance_count.json()["id"]
    zero_review = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-counts/{zero_count_id}/review",
        headers=headers,
    )
    assert zero_review.status_code == 200, zero_review.text
    zero_post = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-counts/{zero_count_id}/post",
        headers=headers,
    )
    assert zero_post.status_code == 200, zero_post.text
    assert zero_post.json()["status"] == "posted"
    assert zero_post.json()["posted_transaction_id"] is None

    # Standalone stock adjustments require a documented reason, an independent
    # reviewer and exact ledger movements. Increases and decreases use the same
    # immutable adjustment transaction workflow.
    found_adjustment = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-adjustments",
        headers=storekeeper_headers,
        json={
            "adjustment_code": "ADJ-API-FOUND",
            "location_id": location_id,
            "adjusted_at": now,
            "requested_by_employee_id": storekeeper_employee_id,
            "reason_code": "found_stock",
            "reason_details": "One additional filter was found during a shelf inspection.",
            "lines": [{
                "item_id": item_id,
                "direction": "increase",
                "quantity": "1",
                "unit": "pcs",
                "stock_condition": "available",
            }],
        },
    )
    assert found_adjustment.status_code == 201, found_adjustment.text
    found_adjustment_id = found_adjustment.json()["id"]
    found_review = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-adjustments/{found_adjustment_id}/review",
        headers=headers,
    )
    assert found_review.status_code == 200, found_review.text
    found_post = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-adjustments/{found_adjustment_id}/post",
        headers=headers,
    )
    assert found_post.status_code == 200, found_post.text
    assert found_post.json()["status"] == "posted"
    assert found_post.json()["posted_transaction_id"] is not None
    found_lines = client.get(
        f"/api/v1/companies/{company_id}/inventory/stock-adjustments/{found_adjustment_id}/lines",
        headers=headers,
    )
    assert found_lines.status_code == 200, found_lines.text
    assert found_lines.json()[0]["direction"] == "increase"

    loss_adjustment = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-adjustments",
        headers=storekeeper_headers,
        json={
            "adjustment_code": "ADJ-API-LOSS",
            "location_id": location_id,
            "adjusted_at": now,
            "requested_by_employee_id": storekeeper_employee_id,
            "reason_code": "loss",
            "reason_details": "One filter was confirmed missing after a recount.",
            "lines": [{
                "item_id": item_id,
                "direction": "decrease",
                "quantity": "1",
                "unit": "pcs",
                "stock_condition": "available",
            }],
        },
    )
    assert loss_adjustment.status_code == 201, loss_adjustment.text
    loss_adjustment_id = loss_adjustment.json()["id"]
    loss_review = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-adjustments/{loss_adjustment_id}/review",
        headers=headers,
    )
    assert loss_review.status_code == 200, loss_review.text
    loss_post = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-adjustments/{loss_adjustment_id}/post",
        headers=headers,
    )
    assert loss_post.status_code == 200, loss_post.text
    assert loss_post.json()["status"] == "posted"

    overdraw_adjustment = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-adjustments",
        headers=storekeeper_headers,
        json={
            "adjustment_code": "ADJ-API-OVERDRAW",
            "location_id": location_id,
            "adjusted_at": now,
            "requested_by_employee_id": storekeeper_employee_id,
            "reason_code": "loss",
            "reason_details": "Test an impossible loss that exceeds all available stock.",
            "lines": [{
                "item_id": item_id,
                "direction": "decrease",
                "quantity": "100",
                "unit": "pcs",
                "stock_condition": "available",
            }],
        },
    )
    assert overdraw_adjustment.status_code == 201, overdraw_adjustment.text
    overdraw_id = overdraw_adjustment.json()["id"]
    overdraw_review = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-adjustments/{overdraw_id}/review",
        headers=headers,
    )
    assert overdraw_review.status_code == 200, overdraw_review.text
    overdraw_post = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-adjustments/{overdraw_id}/post",
        headers=headers,
    )
    assert overdraw_post.status_code == 409
    overdraw_cancel = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-adjustments/{overdraw_id}/cancel",
        headers=headers,
        json={"reason": "Rejected because available stock is insufficient."},
    )
    assert overdraw_cancel.status_code == 200, overdraw_cancel.text
    assert overdraw_cancel.json()["status"] == "cancelled"

    final_source_stock = client.get(
        f"/api/v1/companies/{company_id}/inventory/availability?item_id={item_id}&location_id={location_id}",
        headers=headers,
    )
    final_source_available = next(row for row in final_source_stock.json() if row["stock_condition"] == "available")
    assert final_source_available["quantity_on_hand"] == "3.000"

    # Full/empty drum reclassification records an opened/part-used drum as
    # operationally "empty". It never invents a measured residual fuel volume.
    drum_item = client.post(
        f"/api/v1/companies/{company_id}/inventory/items",
        headers=headers,
        json={
            "item_code": "FILTER-DRUM-API",
            "name": "Diesel Drum 200L",
            "category": "fuel",
            "stock_method": "full_empty_containers",
            "base_unit": "drum",
            "container_capacity_litres": "200",
        },
    )
    assert drum_item.status_code == 201, drum_item.text
    drum_item_id = drum_item.json()["id"]

    drum_receipt = client.post(
        f"/api/v1/companies/{company_id}/inventory/goods-receipts",
        headers=headers,
        json={
            "receipt_code": "GRN-DRUM-API",
            "location_id": location_id,
            "received_at": now,
            "received_by_employee_id": receiver_id,
            "supplier_name": "Fuel Supplier",
            "supplier_delivery_reference": "FILTER-DELIVERY-API",
            "lines": [{
                "item_id": drum_item_id,
                "quantity_expected": "3",
                "quantity_received": "3",
                "quantity_accepted": "3",
                "quantity_rejected": "0",
                "unit": "drum",
                "stock_condition": "available",
                "container_state": "full",
            }],
        },
    )
    assert drum_receipt.status_code == 201, drum_receipt.text
    drum_receipt_post = client.post(
        f"/api/v1/companies/{company_id}/inventory/goods-receipts/{drum_receipt.json()['id']}/post",
        headers=headers,
    )
    assert drum_receipt_post.status_code == 200, drum_receipt_post.text

    fractional_reclassification = client.post(
        f"/api/v1/companies/{company_id}/inventory/container-reclassifications",
        headers=storekeeper_headers,
        json={
            "reclassification_code": "DRUM-FRACTION-API",
            "location_id": location_id,
            "reclassified_at": now,
            "reason_details": "This invalid request attempts to split a whole drum quantity.",
            "lines": [{"item_id": drum_item_id, "quantity": "0.5", "unit": "drum"}],
        },
    )
    assert fractional_reclassification.status_code == 422

    reclassification = client.post(
        f"/api/v1/companies/{company_id}/inventory/container-reclassifications",
        headers=storekeeper_headers,
        json={
            "reclassification_code": "DRUM-OPEN-API",
            "location_id": location_id,
            "reclassified_at": now,
            "reason_details": "One drum was opened and partially used by the generator team.",
            "lines": [{"item_id": drum_item_id, "quantity": "1", "unit": "drum"}],
        },
    )
    assert reclassification.status_code == 201, reclassification.text
    reclassification_id = reclassification.json()["id"]
    assert reclassification.json()["status"] == "draft"

    creator_cannot_review_container = client.post(
        f"/api/v1/companies/{company_id}/inventory/container-reclassifications/{reclassification_id}/review",
        headers=storekeeper_headers,
    )
    assert creator_cannot_review_container.status_code == 403

    reclassification_review = client.post(
        f"/api/v1/companies/{company_id}/inventory/container-reclassifications/{reclassification_id}/review",
        headers=headers,
    )
    assert reclassification_review.status_code == 200, reclassification_review.text
    assert reclassification_review.json()["status"] == "reviewed"

    reclassification_post = client.post(
        f"/api/v1/companies/{company_id}/inventory/container-reclassifications/{reclassification_id}/post",
        headers=headers,
    )
    assert reclassification_post.status_code == 200, reclassification_post.text
    assert reclassification_post.json()["status"] == "posted"
    assert reclassification_post.json()["posted_transaction_id"] is not None

    drum_lines = client.get(
        f"/api/v1/companies/{company_id}/inventory/container-reclassifications/{reclassification_id}/lines",
        headers=headers,
    )
    assert drum_lines.status_code == 200, drum_lines.text
    assert drum_lines.json()[0]["from_container_state"] == "full"
    assert drum_lines.json()[0]["to_container_state"] == "empty"

    drum_availability = client.get(
        f"/api/v1/companies/{company_id}/inventory/availability?item_id={drum_item_id}&location_id={location_id}",
        headers=headers,
    )
    assert drum_availability.status_code == 200, drum_availability.text
    drum_buckets = {row["container_state"]: row["quantity_on_hand"] for row in drum_availability.json()}
    assert drum_buckets == {"full": "2.000", "empty": "1.000"}

    # A reviewed request cannot convert more full drums than the location has.
    excessive_reclassification = client.post(
        f"/api/v1/companies/{company_id}/inventory/container-reclassifications",
        headers=storekeeper_headers,
        json={
            "reclassification_code": "DRUM-OVER-API",
            "location_id": location_id,
            "reclassified_at": now,
            "reason_details": "Attempt to reclassify more full drums than remain in stock.",
            "lines": [{"item_id": drum_item_id, "quantity": "3", "unit": "drum"}],
        },
    )
    assert excessive_reclassification.status_code == 201, excessive_reclassification.text
    excessive_id = excessive_reclassification.json()["id"]
    excessive_review = client.post(
        f"/api/v1/companies/{company_id}/inventory/container-reclassifications/{excessive_id}/review",
        headers=headers,
    )
    assert excessive_review.status_code == 200, excessive_review.text
    excessive_post = client.post(
        f"/api/v1/companies/{company_id}/inventory/container-reclassifications/{excessive_id}/post",
        headers=headers,
    )
    assert excessive_post.status_code == 409
    excessive_cancel = client.post(
        f"/api/v1/companies/{company_id}/inventory/container-reclassifications/{excessive_id}/cancel",
        headers=headers,
        json={"reason": "Rejected because only two full drums remain."},
    )
    assert excessive_cancel.status_code == 200, excessive_cancel.text
    assert excessive_cancel.json()["status"] == "cancelled"

    # Company scope is checked independently of a valid bearer token.
    wrong_company = str(uuid.uuid4())
    cross_company = client.get(
        f"/api/v1/companies/{wrong_company}/inventory/items",
        headers=headers,
    )
    assert cross_company.status_code == 404

    # Every successfully posted API movement is represented by exactly one
    # complete header-plus-lines outbox aggregate in the same transaction.
    with SessionLocal() as db:
        posted_transactions = db.scalars(
            select(InventoryStockTransaction).where(
                InventoryStockTransaction.company_id == uuid.UUID(company_id),
                InventoryStockTransaction.status == "posted",
            )
        ).all()
        transaction_events = db.scalars(
            select(SyncOutboxEvent).where(
                SyncOutboxEvent.company_id == uuid.UUID(company_id),
                SyncOutboxEvent.entity_type == "inventory_stock_transaction",
            )
        ).all()
        posted_ids = {transaction.id for transaction in posted_transactions}
        event_ids = {event.entity_id for event in transaction_events}
        assert event_ids == posted_ids
        for event in transaction_events:
            assert event.operation_type == "create"
            assert event.payload["status"] == "posted"
            assert event.payload["lines"]
            assert "notes" not in event.payload
            assert "source_reference" not in event.payload
            assert "created_by_user_id" not in event.payload
            assert "posted_by_user_id" not in event.payload
            line_count = db.scalar(
                select(func.count()).select_from(InventoryStockTransactionLine).where(
                    InventoryStockTransactionLine.company_id == uuid.UUID(company_id),
                    InventoryStockTransactionLine.transaction_id == event.entity_id,
                )
            )
            assert len(event.payload["lines"]) == line_count
            for source_link in (
                "goods_receipt_line_id", "stock_count_line_id",
                "stock_adjustment_line_id", "container_reclassification_line_id",
                "transfer_line_id", "transfer_receipt_line_id",
            ):
                assert source_link in event.payload["lines"][0]

        def entity_events(entity_type, entity_id):
            return db.scalars(
                select(SyncOutboxEvent).where(
                    SyncOutboxEvent.company_id == uuid.UUID(company_id),
                    SyncOutboxEvent.entity_type == entity_type,
                    SyncOutboxEvent.entity_id == uuid.UUID(entity_id),
                ).order_by(SyncOutboxEvent.entity_revision)
            ).all()

        count_events = entity_events("inventory_stock_count", reconciled_count_id)
        assert [event.operation_type for event in count_events] == [
            "create", "update", "update", "update",
        ]
        assert count_events[0].payload["status"] == "draft"
        assert count_events[1].payload["lines"]
        assert count_events[2].payload["status"] == "reviewed"
        assert count_events[3].payload["status"] == "posted"
        assert "notes" not in count_events[0].payload
        stale_count_events = entity_events("inventory_stock_count", stale_count_id)
        assert [event.payload["status"] for event in stale_count_events] == ["draft", "cancelled"]

        zero_count_events = entity_events("inventory_stock_count", zero_count_id)
        assert [event.payload["status"] for event in zero_count_events] == [
            "draft", "reviewed", "posted",
        ]

        for adjustment_id, final_status in (
            (found_adjustment_id, "posted"),
            (loss_adjustment_id, "posted"),
            (overdraw_id, "cancelled"),
        ):
            adjustment_events = entity_events("inventory_stock_adjustment", adjustment_id)
            assert [event.operation_type for event in adjustment_events] == [
                "create", "update", "update",
            ]
            assert adjustment_events[0].payload["status"] == "draft"
            assert adjustment_events[-1].payload["status"] == final_status
            assert "reason_details" not in adjustment_events[0].payload
            assert "notes" not in adjustment_events[0].payload

        for record_id, final_status in (
            (reclassification_id, "posted"),
            (excessive_id, "cancelled"),
        ):
            reclassification_events = entity_events(
                "inventory_container_reclassification", record_id
            )
            assert [event.operation_type for event in reclassification_events] == [
                "create", "update", "update",
            ]
            assert reclassification_events[0].payload["status"] == "draft"
            assert reclassification_events[-1].payload["status"] == final_status
            assert "reason_details" not in reclassification_events[0].payload
            assert "cancellation_reason" not in reclassification_events[-1].payload

def test_inventory_permissions_are_separated_and_legacy_grants_do_not_bypass(api_context):
    """Granular inventory capabilities must be independently enforced."""
    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    role_id = uuid.UUID(api_context["role_id"])

    def revoke(code):
        with SessionLocal() as db:
            permission_id = db.scalar(
                select(Permission.id).where(Permission.code == code)
            )
            assert permission_id is not None
            db.execute(
                delete(RolePermission).where(
                    RolePermission.role_id == role_id,
                    RolePermission.permission_id == permission_id,
                )
            )
            db.commit()

    item_url = f"/api/v1/companies/{company_id}/inventory/items"
    revoke("inventory.items.manage")

    denied_create = client.post(
        item_url,
        headers=headers,
        json={
            "item_code": "DENIED-ITEM-001",
            "name": "Permission Boundary Test Item",
            "category": "test",
            "stock_method": "quantity",
            "base_unit": "pcs",
        },
    )
    allowed_read = client.get(item_url, headers=headers)

    # The legacy broad inventory.manage grant remains assigned to this role,
    # but it must not substitute for the new item-management grant.
    assert denied_create.status_code == 403
    assert allowed_read.status_code == 200

    revoke("inventory.items.read")
    denied_read = client.get(item_url, headers=headers)
    assert denied_read.status_code == 403

    # Approval is independent from physical receipt authority and from the
    # legacy broad inventory.manage permission. Use a real submitted request so
    # the test exercises the permission boundary after object-scope resolution.
    with SessionLocal() as db:
        employee = Employee(
            company_id=uuid.UUID(company_id),
            employee_number=f"PERM-{uuid.uuid4().hex[:10].upper()}",
            first_name="Permission",
            last_name="Requester",
        )
        item = InventoryItem(
            company_id=uuid.UUID(company_id),
            item_code=f"PERM-{uuid.uuid4().hex[:10].upper()}",
            name="Permission Test Stock Item",
            category="test",
            stock_method="quantity",
            base_unit="pcs",
            created_by_user_id=uuid.UUID(api_context["user_id"]),
        )
        db.add_all([employee, item])
        db.flush()
        stock_request = InventoryStockRequest(
            company_id=uuid.UUID(company_id),
            request_code=f"PERM-{uuid.uuid4().hex[:10].upper()}",
            requested_by_employee_id=employee.id,
            requested_at=datetime.now(timezone.utc),
            purpose="Permission boundary regression test.",
            status="draft",
            created_by_user_id=uuid.UUID(api_context["user_id"]),
        )
        db.add(stock_request)
        db.flush()
        db.add(InventoryStockRequestLine(
            company_id=uuid.UUID(company_id),
            request_id=stock_request.id,
            line_number=1,
            item_id=item.id,
            quantity_requested=Decimal("1"),
            unit="pcs",
        ))
        db.flush()
        stock_request.status = "submitted"
        db.flush()
        db.commit()
        submitted_request_id = str(stock_request.id)

    revoke("inventory.requests.approve")
    denied_decision = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-requests/{submitted_request_id}/decision",
        headers=headers,
        json={"decision": "rejected", "approval_notes": "Not authorised."},
    )
    assert denied_decision.status_code == 403


def test_inventory_location_scoped_reads_and_threshold_writes(api_context):
    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    client = TestClient(app)
    now = datetime.now(timezone.utc)

    site_a = client.post(
        f"/api/v1/companies/{company_id}/sites",
        headers=headers,
        json={"code": f"INV-SCOPE-A-{uuid.uuid4().hex[:6].upper()}", "name": "Inventory Scope Site A"},
    )
    site_b = client.post(
        f"/api/v1/companies/{company_id}/sites",
        headers=headers,
        json={"code": f"INV-SCOPE-B-{uuid.uuid4().hex[:6].upper()}", "name": "Inventory Scope Site B"},
    )
    assert site_a.status_code == 201, site_a.text
    assert site_b.status_code == 201, site_b.text
    site_a_id = site_a.json()["id"]
    site_b_id = site_b.json()["id"]

    location_a = client.post(
        f"/api/v1/companies/{company_id}/inventory/locations",
        headers=headers,
        json={"location_code": "SCOPE-WH-A", "name": "Scope Warehouse A", "location_type": "warehouse", "site_id": site_a_id},
    )
    location_b = client.post(
        f"/api/v1/companies/{company_id}/inventory/locations",
        headers=headers,
        json={"location_code": "SCOPE-WH-B", "name": "Scope Warehouse B", "location_type": "warehouse", "site_id": site_b_id},
    )
    assert location_a.status_code == 201, location_a.text
    assert location_b.status_code == 201, location_b.text
    location_a_id = location_a.json()["id"]
    location_b_id = location_b.json()["id"]

    item_a = client.post(
        f"/api/v1/companies/{company_id}/inventory/items",
        headers=headers,
        json={"item_code": "SCOPE-ITEM-A", "name": "Scoped Item A", "category": "test", "stock_method": "quantity", "base_unit": "pcs"},
    )
    item_b = client.post(
        f"/api/v1/companies/{company_id}/inventory/items",
        headers=headers,
        json={"item_code": "SCOPE-ITEM-B", "name": "Scoped Item B", "category": "test", "stock_method": "quantity", "base_unit": "pcs"},
    )
    assert item_a.status_code == 201, item_a.text
    assert item_b.status_code == 201, item_b.text

    for location_id in (location_a_id, location_b_id):
        threshold = client.post(
            f"/api/v1/companies/{company_id}/inventory/reorder-thresholds",
            headers=headers,
            json={
                "item_id": item_a.json()["id"],
                "location_id": location_id,
                "minimum_quantity": "1",
                "unit": "pcs",
                "stock_condition": "available",
            },
        )
        assert threshold.status_code == 201, threshold.text

    # Convert the fixture user's broad company grant into a site-A-only grant.
    # The same bearer token now exercises the real scope checks against DB state.
    with SessionLocal() as db:
        membership_role = db.scalar(select(MembershipRole).where(
            MembershipRole.membership_id == uuid.UUID(api_context["membership_id"]),
            MembershipRole.role_id == uuid.UUID(api_context["role_id"]),
        ))
        assert membership_role is not None
        membership_role.scope_type = "site"
        membership_role.site_id = uuid.UUID(site_a_id)
        membership_role.project_id = None
        db.commit()

    scoped_locations = client.get(
        f"/api/v1/companies/{company_id}/inventory/locations",
        headers=headers,
    )
    assert scoped_locations.status_code == 200, scoped_locations.text
    assert [row["id"] for row in scoped_locations.json()] == [location_a_id]

    scoped_availability = client.get(
        f"/api/v1/companies/{company_id}/inventory/availability?item_id={item_a.json()['id']}",
        headers=headers,
    )
    assert scoped_availability.status_code == 200, scoped_availability.text
    assert {row["location_id"] for row in scoped_availability.json()} == {location_a_id}

    forbidden_availability = client.get(
        f"/api/v1/companies/{company_id}/inventory/availability?item_id={item_a.json()['id']}&location_id={location_b_id}",
        headers=headers,
    )
    assert forbidden_availability.status_code == 403

    scoped_threshold = client.post(
        f"/api/v1/companies/{company_id}/inventory/reorder-thresholds",
        headers=headers,
        json={
            "item_id": item_b.json()["id"],
            "location_id": location_a_id,
            "minimum_quantity": "2",
            "unit": "pcs",
            "stock_condition": "available",
        },
    )
    assert scoped_threshold.status_code == 201, scoped_threshold.text
    forbidden_threshold = client.post(
        f"/api/v1/companies/{company_id}/inventory/reorder-thresholds",
        headers=headers,
        json={
            "item_id": item_b.json()["id"],
            "location_id": location_b_id,
            "minimum_quantity": "2",
            "unit": "pcs",
            "stock_condition": "available",
        },
    )
    assert forbidden_threshold.status_code == 403


def test_inventory_tool_asset_registration_reconciles_to_existing_stock(api_context):
    company_id = api_context["company"]["id"]
    headers = api_context["headers"]

    with SessionLocal() as db:
        receiver = Employee(
            company_id=uuid.UUID(company_id),
            employee_number=f"TOOL-REG-{uuid.uuid4().hex[:8].upper()}",
            first_name="Tool",
            last_name="Receiver",
        )
        db.add(receiver)
        incoming_employee = Employee(
            company_id=uuid.UUID(company_id),
            employee_number=f"TOOL-IN-{uuid.uuid4().hex[:8].upper()}",
            first_name="Incoming",
            last_name="Team Clerk",
        )
        db.add(incoming_employee)
        project = Project(
            company_id=uuid.UUID(company_id),
            code=f"TOOL-PROJ-{uuid.uuid4().hex[:8].upper()}",
            name="Reusable Tool Handover Test Project",
            status="in_progress",
        )
        db.add(project)
        db.flush()
        today = date.today()
        db.add_all([
            ProjectTeamAppointment(
                company_id=uuid.UUID(company_id),
                project_id=project.id,
                employee_id=receiver.id,
                responsibility="team_clerk",
                start_date=today - timedelta(days=30),
                end_date=today,
                assigned_by_user_id=uuid.UUID(api_context["user_id"]),
                scope_of_responsibility="Outgoing project tool custodian.",
            ),
            ProjectTeamAppointment(
                company_id=uuid.UUID(company_id),
                project_id=project.id,
                employee_id=incoming_employee.id,
                responsibility="team_clerk",
                start_date=today + timedelta(days=1),
                end_date=None,
                assigned_by_user_id=uuid.UUID(api_context["user_id"]),
                scope_of_responsibility="Incoming project tool custodian.",
            ),
        ])
        db.commit()
        receiver_id = str(receiver.id)
        incoming_employee_id = str(incoming_employee.id)
        project_id = str(project.id)

    item_response = client.post(
        f"/api/v1/companies/{company_id}/inventory/items",
        headers=headers,
        json={
            "item_code": "TOOL-REGISTER-001",
            "name": "Company Cordless Drill",
            "category": "power_tools",
            "manufacturer": "Black & Decker",
            "stock_method": "individual_asset",
            "base_unit": "each",
        },
    )
    assert item_response.status_code == 201, item_response.text
    item_id = item_response.json()["id"]

    location_response = client.post(
        f"/api/v1/companies/{company_id}/inventory/locations",
        headers=headers,
        json={
            "location_code": "TOOL-STORE-001",
            "name": "Reusable Tool Store",
            "location_type": "storage_area",
        },
    )
    assert location_response.status_code == 201, location_response.text
    location_id = location_response.json()["id"]

    now = datetime.now(timezone.utc).isoformat()
    receipt_response = client.post(
        f"/api/v1/companies/{company_id}/inventory/goods-receipts",
        headers=headers,
        json={
            "receipt_code": "TOOL-GRN-001",
            "location_id": location_id,
            "received_at": now,
            "received_by_employee_id": receiver_id,
            "supplier_name": "Approved Tool Supplier",
            "supplier_delivery_reference": "TOOL-DEL-001",
            "lines": [{
                "item_id": item_id,
                "quantity_expected": "3",
                "quantity_received": "3",
                "quantity_accepted": "3",
                "quantity_rejected": "0",
                "unit": "each",
                "stock_condition": "available",
            }],
        },
    )
    assert receipt_response.status_code == 201, receipt_response.text
    receipt_id = receipt_response.json()["id"]
    posted_receipt = client.post(
        f"/api/v1/companies/{company_id}/inventory/goods-receipts/{receipt_id}/post",
        headers=headers,
    )
    assert posted_receipt.status_code == 200, posted_receipt.text

    registered_assets = []
    for asset_tag, serial in (("DRILL-001", "BD-SERIAL-001"), ("DRILL-002", "BD-SERIAL-002"), ("DRILL-003", "BD-SERIAL-003")):
        response = client.post(
            f"/api/v1/companies/{company_id}/inventory/tool-assets",
            headers=headers,
            json={
                "item_id": item_id,
                "asset_tag": asset_tag,
                "serial_number": serial,
                "location_id": location_id,
                "stock_condition": "available",
            },
        )
        assert response.status_code == 201, response.text
        registered_assets.append(response.json())

    assert {asset["asset_tag"] for asset in registered_assets} == {"DRILL-001", "DRILL-002", "DRILL-003"}

    damaged_receipt = client.post(
        f"/api/v1/companies/{company_id}/inventory/goods-receipts",
        headers=headers,
        json={
            "receipt_code": "TOOL-GRN-002",
            "location_id": location_id,
            "received_at": now,
            "received_by_employee_id": receiver_id,
            "supplier_name": "Approved Tool Supplier",
            "supplier_delivery_reference": "TOOL-DEL-002",
            "lines": [{
                "item_id": item_id,
                "quantity_expected": "1",
                "quantity_received": "1",
                "quantity_accepted": "1",
                "quantity_rejected": "0",
                "unit": "each",
                "stock_condition": "quarantined",
            }],
        },
    )
    assert damaged_receipt.status_code == 201, damaged_receipt.text
    damaged_post = client.post(
        f"/api/v1/companies/{company_id}/inventory/goods-receipts/{damaged_receipt.json()['id']}/post",
        headers=headers,
    )
    assert damaged_post.status_code == 200, damaged_post.text

    damaged_registration = client.post(
        f"/api/v1/companies/{company_id}/inventory/tool-assets",
        headers=headers,
        json={
            "item_id": item_id,
            "asset_tag": "DRILL-DMG-001",
            "serial_number": "BD-SERIAL-DMG-001",
            "location_id": location_id,
            "stock_condition": "quarantined",
        },
    )
    assert damaged_registration.status_code == 201, damaged_registration.text
    damaged_asset = damaged_registration.json()
    assert damaged_asset["status"] == "under_repair"
    all_registered_assets = registered_assets + [damaged_asset]

    excess_damaged_registration = client.post(
        f"/api/v1/companies/{company_id}/inventory/tool-assets",
        headers=headers,
        json={
            "item_id": item_id,
            "asset_tag": "DRILL-DMG-002",
            "serial_number": "BD-SERIAL-DMG-002",
            "location_id": location_id,
            "stock_condition": "quarantined",
        },
    )
    assert excess_damaged_registration.status_code == 409

    listed = client.get(
        f"/api/v1/companies/{company_id}/inventory/tool-assets?item_id={item_id}&location_id={location_id}",
        headers=headers,
    )
    assert listed.status_code == 200, listed.text
    assert {asset["id"] for asset in listed.json()} == {asset["id"] for asset in all_registered_assets}

    for asset in registered_assets:
        events = client.get(
            f"/api/v1/companies/{company_id}/inventory/tool-assets/{asset['id']}/events",
            headers=headers,
        )
        assert events.status_code == 200, events.text
        assert len(events.json()) == 1
        assert events.json()[0]["event_type"] == "registered"

    availability = client.get(
        f"/api/v1/companies/{company_id}/inventory/availability?item_id={item_id}&location_id={location_id}",
        headers=headers,
    )
    assert availability.status_code == 200, availability.text
    initial_balances = {row["stock_condition"]: row["quantity_on_hand"] for row in availability.json()}
    assert initial_balances["available"] == "3.000"
    assert initial_balances["quarantined"] == "1.000"

    excess_registration = client.post(
        f"/api/v1/companies/{company_id}/inventory/tool-assets",
        headers=headers,
        json={
            "item_id": item_id,
            "asset_tag": "DRILL-004",
            "serial_number": "BD-SERIAL-004",
            "location_id": location_id,
            "stock_condition": "available",
        },
    )
    assert excess_registration.status_code == 409

    # Tool identity and event history cannot be edited directly.
    first_asset_id = uuid.UUID(registered_assets[0]["id"])
    with SessionLocal() as db:
        with pytest.raises(IntegrityError):
            db.execute(
                text("UPDATE inventory_tool_assets SET notes='tampered' WHERE id=:asset_id"),
                {"asset_id": first_asset_id},
            )
            db.flush()
        db.rollback()

        with pytest.raises(IntegrityError):
            db.execute(
                text("UPDATE inventory_tool_events SET notes='tampered' WHERE tool_asset_id=:asset_id"),
                {"asset_id": first_asset_id},
            )
            db.flush()
        db.rollback()

        # The generic stock ledger cannot issue an individual-asset item
        # without an exact registered tool identity.
        transaction = InventoryStockTransaction(
            company_id=uuid.UUID(company_id),
            transaction_code=f"TOOL-AGG-{uuid.uuid4().hex[:12].upper()}",
            transaction_type="issue",
            status="draft",
            occurred_at=datetime.now(timezone.utc),
            created_by_user_id=uuid.UUID(api_context["user_id"]),
        )
        db.add(transaction)
        db.flush()
        with pytest.raises(IntegrityError):
            db.add(InventoryStockTransactionLine(
                company_id=uuid.UUID(company_id),
                transaction_id=transaction.id,
                line_number=1,
                item_id=uuid.UUID(item_id),
                movement_type="issue",
                from_location_id=uuid.UUID(location_id),
                quantity=Decimal("1"),
                unit="each",
                stock_condition="available",
            ))
            db.flush()
        db.rollback()

    # A separate company user acts as the storekeeper; the requester-side user reviews and acknowledges.
    second_username = f"tool_clerk_{uuid.uuid4().hex[:12]}"
    second_password = "Tool-Clerk-Test-2026!"
    with SessionLocal() as db:
        second_user = User(
            username=second_username,
            email=f"{second_username}@example.invalid",
            password_hash=hash_password(second_password),
            is_active=True,
        )
        db.add(second_user)
        db.flush()
        second_membership = CompanyMembership(
            user_id=second_user.id,
            company_id=uuid.UUID(company_id),
            is_active=True,
        )
        db.add(second_membership)
        db.flush()
        db.add(MembershipRole(
            membership_id=second_membership.id,
            company_id=uuid.UUID(company_id),
            role_id=uuid.UUID(api_context["role_id"]),
            scope_type="company",
        ))
        db.commit()
        second_user_id = str(second_user.id)

    second_login = client.post(
        "/api/v1/auth/login",
        json={"identifier": second_username, "password": second_password},
    )
    assert second_login.status_code == 200, second_login.text
    clerk_headers = {"Authorization": f"Bearer {second_login.json()['access_token']}"}

    with SessionLocal() as db:
        storekeeper_employee = Employee(
            company_id=uuid.UUID(company_id),
            employee_number=f"TOOL-STORE-{uuid.uuid4().hex[:8].upper()}",
            first_name="Warehouse",
            last_name="Storekeeper",
        )
        db.add(storekeeper_employee)
        db.commit()
        storekeeper_employee_id = str(storekeeper_employee.id)

    request_response = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-requests",
        headers=headers,
        json={
            "request_code": "TOOL-REQ-001",
            "requested_by_employee_id": receiver_id,
            "project_id": project_id,
            "requested_at": now,
            "needed_by": now,
            "purpose": "Issue company cordless drills to the project Team Clerk.",
            "lines": [{
                "item_id": item_id,
                "quantity_requested": "3",
                "unit": "each",
                "technical_specification": "The two individually tagged company drills.",
            }],
        },
    )
    assert request_response.status_code == 201, request_response.text
    request_id = request_response.json()["id"]
    with SessionLocal() as db:
        request_line = db.scalar(select(InventoryStockRequestLine).where(
            InventoryStockRequestLine.company_id == uuid.UUID(company_id),
            InventoryStockRequestLine.request_id == uuid.UUID(request_id),
        ))
        request_line_id = str(request_line.id)

    submitted = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-requests/{request_id}/submit",
        headers=headers,
    )
    assert submitted.status_code == 200, submitted.text
    approved = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-requests/{request_id}/decision",
        headers=headers,
        json={
            "decision": "approved",
            "approval_notes": "Approved for project use.",
            "line_approvals": [{
                "request_line_id": request_line_id,
                "quantity_approved": "3",
            }],
        },
    )
    assert approved.status_code == 200, approved.text

    anonymous_issue = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-issues",
        headers=clerk_headers,
        json={
            "issue_code": "TOOL-ISS-ANON",
            "request_id": request_id,
            "location_id": location_id,
            "issued_at": now,
            "issued_to_employee_id": receiver_id,
            "lines": [{
                "request_line_id": request_line_id,
                "quantity": "1",
                "unit": "each",
            }],
        },
    )
    assert anonymous_issue.status_code == 422, anonymous_issue.text

    # Force submitted order to differ from the stable primary-key lock order.
    registered_assets.sort(key=lambda asset: asset["id"], reverse=True)

    issue_response = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-issues",
        headers=clerk_headers,
        json={
            "issue_code": "TOOL-ISS-001",
            "request_id": request_id,
            "location_id": location_id,
            "issued_at": now,
            "issued_to_employee_id": receiver_id,
            "notes": "Two individually tagged drills issued to the project Team Clerk.",
            "lines": [{
                "request_line_id": request_line_id,
                "quantity": "3",
                "unit": "each",
                "tool_asset_ids": [asset["id"] for asset in registered_assets],
            }],
        },
    )
    assert issue_response.status_code == 201, issue_response.text
    issue_id = issue_response.json()["id"]
    assert issue_response.json()["status"] == "posted"

    with SessionLocal() as db:
        issued_assets = db.scalars(select(InventoryToolAsset).where(
            InventoryToolAsset.company_id == uuid.UUID(company_id),
            InventoryToolAsset.id.in_([uuid.UUID(asset["id"]) for asset in registered_assets]),
        )).all()
        assert len(issued_assets) == 3
        assert all(asset.status == "issued" for asset in issued_assets)
        assert all(asset.current_location_id is None for asset in issued_assets)
        assert all(asset.current_custodian_employee_id == uuid.UUID(receiver_id) for asset in issued_assets)

        issue_lines = db.scalars(select(InventoryStockTransactionLine).where(
            InventoryStockTransactionLine.company_id == uuid.UUID(company_id),
            InventoryStockTransactionLine.transaction_id == uuid.UUID(issue_response.json()["stock_transaction_id"]),
            InventoryStockTransactionLine.movement_type == "issue",
        ).order_by(InventoryStockTransactionLine.line_number)).all()
        assert len(issue_lines) == 3
        assert all(line.quantity == Decimal("1") and line.tool_asset_id is not None for line in issue_lines)
        # Issue movement line order must preserve the exact asset selection order.
        assert [str(line.tool_asset_id) for line in issue_lines] == [
            asset["id"] for asset in registered_assets
        ]
        issue_line_ids = [str(line.id) for line in issue_lines]

    issued_asset_list = client.get(
        f"/api/v1/companies/{company_id}/inventory/tool-assets?status=issued",
        headers=headers,
    )
    assert issued_asset_list.status_code == 200, issued_asset_list.text
    assert len(issued_asset_list.json()) == 3

    issue_ack = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-issues/{issue_id}/acknowledge",
        headers=headers,
        json={"acknowledgement_notes": "Received both tagged drills for the project."},
    )
    assert issue_ack.status_code == 200, issue_ack.text
    assert issue_ack.json()["status"] == "acknowledged"
    assert issue_ack.json()["acknowledged_by_user_id"] == api_context["user_id"]

    availability_before_handover = client.get(
        f"/api/v1/companies/{company_id}/inventory/availability?item_id={item_id}&location_id={location_id}",
        headers=headers,
    )
    assert availability_before_handover.status_code == 200, availability_before_handover.text
    balance_before_handover = availability_before_handover.json()

    handover_response = client.post(
        f"/api/v1/companies/{company_id}/inventory/tool-custody-handovers",
        headers=clerk_headers,
        json={
            "handover_code": "TOOL-HO-001",
            "project_id": project_id,
            "outgoing_employee_id": receiver_id,
            "incoming_employee_id": incoming_employee_id,
            "notes": "Outgoing Team Clerk transfers all outstanding company tools.",
        },
    )
    assert handover_response.status_code == 201, handover_response.text
    handover_id = handover_response.json()["id"]
    assert handover_response.json()["status"] == "pending"

    # The outgoing preparer cannot accept their own handover.
    self_handover_ack = client.post(
        f"/api/v1/companies/{company_id}/inventory/tool-custody-handovers/{handover_id}/acknowledge",
        headers=clerk_headers,
        json={"acknowledgement_notes": "Self-acceptance must be blocked."},
    )
    assert self_handover_ack.status_code == 403

    cancelled_handover = client.post(
        f"/api/v1/companies/{company_id}/inventory/tool-custody-handovers/{handover_id}/cancel",
        headers=clerk_headers,
        json={"cancellation_reason": "The planned transfer was postponed."},
    )
    assert cancelled_handover.status_code == 200, cancelled_handover.text
    assert cancelled_handover.json()["status"] == "cancelled"

    handover_response = client.post(
        f"/api/v1/companies/{company_id}/inventory/tool-custody-handovers",
        headers=clerk_headers,
        json={
            "handover_code": "TOOL-HO-002",
            "project_id": project_id,
            "outgoing_employee_id": receiver_id,
            "incoming_employee_id": incoming_employee_id,
            "notes": "Fresh handover after cancellation of the postponed attempt.",
        },
    )
    assert handover_response.status_code == 201, handover_response.text
    handover_id = handover_response.json()["id"]

    handover_lines = client.get(
        f"/api/v1/companies/{company_id}/inventory/tool-custody-handovers/{handover_id}/lines",
        headers=headers,
    )
    assert handover_lines.status_code == 200, handover_lines.text
    assert {line["asset_tag"] for line in handover_lines.json()} == {"DRILL-001", "DRILL-002", "DRILL-003"}
    assert all(line["from_employee_id"] == receiver_id for line in handover_lines.json())
    assert all(line["to_employee_id"] == incoming_employee_id for line in handover_lines.json())

    acknowledged_handover = client.post(
        f"/api/v1/companies/{company_id}/inventory/tool-custody-handovers/{handover_id}/acknowledge",
        headers=headers,
        json={"acknowledgement_notes": "I accept responsibility for both listed drills."},
    )
    assert acknowledged_handover.status_code == 200, acknowledged_handover.text
    assert acknowledged_handover.json()["status"] == "acknowledged"
    assert acknowledged_handover.json()["acknowledged_by_user_id"] == api_context["user_id"]

    duplicate_handover_ack = client.post(
        f"/api/v1/companies/{company_id}/inventory/tool-custody-handovers/{handover_id}/acknowledge",
        headers=clerk_headers,
        json={},
    )
    assert duplicate_handover_ack.status_code == 409

    with SessionLocal() as db:
        handed_over_assets = db.scalars(select(InventoryToolAsset).where(
            InventoryToolAsset.company_id == uuid.UUID(company_id),
            InventoryToolAsset.id.in_([uuid.UUID(asset["id"]) for asset in registered_assets]),
        )).all()
        assert all(asset.current_custodian_employee_id == uuid.UUID(incoming_employee_id) for asset in handed_over_assets)
        handover_events = db.scalars(select(InventoryToolEvent).where(
            InventoryToolEvent.company_id == uuid.UUID(company_id),
            InventoryToolEvent.event_type == "handed_over",
        )).all()
        assert len(handover_events) == 3
        assert all(event.project_id == uuid.UUID(project_id) for event in handover_events)

    availability_after_handover = client.get(
        f"/api/v1/companies/{company_id}/inventory/availability?item_id={item_id}&location_id={location_id}",
        headers=headers,
    )
    assert availability_after_handover.status_code == 200, availability_after_handover.text
    assert availability_after_handover.json() == balance_before_handover

    # A missing report is an investigation event, not a second stock movement.
    missing_asset_id = registered_assets[2]["id"]
    availability_before_loss = client.get(
        f"/api/v1/companies/{company_id}/inventory/availability?item_id={item_id}&location_id={location_id}",
        headers=headers,
    )
    assert availability_before_loss.status_code == 200, availability_before_loss.text
    missing_report = client.post(
        f"/api/v1/companies/{company_id}/inventory/tool-assets/{missing_asset_id}/missing-investigations",
        headers=clerk_headers,
        json={
            "investigation_code": "TOOL-MISS-001",
            "report_reason": "The third drill could not be located during the project tool check.",
            "report_notes": "Last recorded with the incoming Team Clerk at the project site.",
        },
    )
    assert missing_report.status_code == 201, missing_report.text
    missing_investigation_id = missing_report.json()["id"]
    assert missing_report.json()["status"] == "open"
    assert missing_report.json()["last_known_custodian_employee_id"] == incoming_employee_id

    duplicate_missing_report = client.post(
        f"/api/v1/companies/{company_id}/inventory/tool-assets/{missing_asset_id}/missing-investigations",
        headers=headers,
        json={
            "investigation_code": "TOOL-MISS-DUP",
            "report_reason": "Attempt to open a second investigation for the same missing asset.",
        },
    )
    assert duplicate_missing_report.status_code == 409

    missing_note = client.post(
        f"/api/v1/companies/{company_id}/inventory/tool-missing-investigations/{missing_investigation_id}/notes",
        headers=clerk_headers,
        json={"note_text": "Checked the workshop, work areas and the project tool register."},
    )
    assert missing_note.status_code == 201, missing_note.text
    missing_notes = client.get(
        f"/api/v1/companies/{company_id}/inventory/tool-missing-investigations/{missing_investigation_id}/notes",
        headers=headers,
    )
    assert missing_notes.status_code == 200, missing_notes.text
    assert len(missing_notes.json()) == 1
    missing_note_id = missing_note.json()["id"]
    with SessionLocal() as db:
        with pytest.raises(IntegrityError):
            db.execute(
                text("UPDATE inventory_tool_missing_investigation_notes SET note_text='tampered' WHERE id=:note_id"),
                {"note_id": uuid.UUID(missing_note_id)},
            )
            db.flush()
        db.rollback()

    self_resolve_missing = client.post(
        f"/api/v1/companies/{company_id}/inventory/tool-missing-investigations/{missing_investigation_id}/resolve",
        headers=clerk_headers,
        json={"outcome": "confirmed_lost", "resolution_notes": "The reporting user cannot resolve their own case."},
    )
    assert self_resolve_missing.status_code == 403

    confirmed_lost = client.post(
        f"/api/v1/companies/{company_id}/inventory/tool-missing-investigations/{missing_investigation_id}/resolve",
        headers=headers,
        json={
            "outcome": "confirmed_lost",
            "resolution_notes": "Search completed. The tool remains unlocated and the loss is confirmed for the asset register.",
        },
    )
    assert confirmed_lost.status_code == 200, confirmed_lost.text
    assert confirmed_lost.json()["status"] == "confirmed_lost"
    assert confirmed_lost.json()["resolved_by_user_id"] == api_context["user_id"]

    with SessionLocal() as db:
        lost_asset = db.get(InventoryToolAsset, uuid.UUID(missing_asset_id))
        assert lost_asset.status == "missing"
        assert lost_asset.current_custodian_employee_id == uuid.UUID(incoming_employee_id)
        lost_events = db.scalars(select(InventoryToolEvent.event_type).where(
            InventoryToolEvent.company_id == uuid.UUID(company_id),
            InventoryToolEvent.tool_asset_id == uuid.UUID(missing_asset_id),
        )).all()
        assert "missing_reported" in lost_events
        assert "missing_confirmed_lost" in lost_events

    availability_after_loss = client.get(
        f"/api/v1/companies/{company_id}/inventory/availability?item_id={item_id}&location_id={location_id}",
        headers=headers,
    )
    assert availability_after_loss.status_code == 200, availability_after_loss.text
    assert availability_after_loss.json() == availability_before_loss.json()

    # A second missing tool is found in the field and returned to issued custody.
    recovered_asset_id = registered_assets[0]["id"]
    recovered_report = client.post(
        f"/api/v1/companies/{company_id}/inventory/tool-assets/{recovered_asset_id}/missing-investigations",
        headers=headers,
        json={
            "investigation_code": "TOOL-MISS-002",
            "report_reason": "The first drill was temporarily unaccounted for during the site check.",
        },
    )
    assert recovered_report.status_code == 201, recovered_report.text
    recovered_investigation_id = recovered_report.json()["id"]
    recovered_note = client.post(
        f"/api/v1/companies/{company_id}/inventory/tool-missing-investigations/{recovered_investigation_id}/notes",
        headers=headers,
        json={"note_text": "A search was started and the project team was asked to check the work areas."},
    )
    assert recovered_note.status_code == 201, recovered_note.text
    recovered_resolution = client.post(
        f"/api/v1/companies/{company_id}/inventory/tool-missing-investigations/{recovered_investigation_id}/resolve",
        headers=clerk_headers,
        json={
            "outcome": "recovered",
            "resolution_notes": "The drill was found at the project workshop and returned to the recorded custodian.",
            "found_by_employee_id": incoming_employee_id,
        },
    )
    assert recovered_resolution.status_code == 200, recovered_resolution.text
    assert recovered_resolution.json()["status"] == "recovered"
    assert recovered_resolution.json()["found_by_employee_id"] == incoming_employee_id

    with SessionLocal() as db:
        recovered_asset = db.get(InventoryToolAsset, uuid.UUID(recovered_asset_id))
        assert recovered_asset.status == "issued"
        assert recovered_asset.current_custodian_employee_id == uuid.UUID(incoming_employee_id)
        recovered_events = db.scalars(select(InventoryToolEvent.event_type).where(
            InventoryToolEvent.company_id == uuid.UUID(company_id),
            InventoryToolEvent.tool_asset_id == uuid.UUID(recovered_asset_id),
        )).all()
        assert "missing_reported" in recovered_events
        assert "recovered" in recovered_events

    availability_after_recovery = client.get(
        f"/api/v1/companies/{company_id}/inventory/availability?item_id={item_id}&location_id={location_id}",
        headers=headers,
    )
    assert availability_after_recovery.status_code == 200, availability_after_recovery.text
    assert availability_after_recovery.json() == availability_after_loss.json()

    return_response = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-returns",
        headers=clerk_headers,
        json={
            "return_code": "TOOL-RET-001",
            "original_issue_id": issue_id,
            "location_id": location_id,
            "returned_at": now,
            "returned_by_employee_id": incoming_employee_id,
            "received_by_employee_id": storekeeper_employee_id,
            "notes": "Both drills physically returned; one requires repair inspection.",
            "lines": [
                {
                    "original_issue_transaction_line_id": issue_line_ids[0],
                    "quantity_returned": "1",
                    "unit": "each",
                    "return_condition": "usable",
                    "notes": "First drill checked and usable.",
                },
                {
                    "original_issue_transaction_line_id": issue_line_ids[1],
                    "quantity_returned": "1",
                    "unit": "each",
                    "return_condition": "damaged",
                    "notes": "Second drill has a damaged trigger and is quarantined.",
                },
            ],
        },
    )
    assert return_response.status_code == 201, return_response.text
    return_id = return_response.json()["id"]
    with SessionLocal() as db:
        return_create_event = db.scalar(select(SyncOutboxEvent).where(
            SyncOutboxEvent.company_id == uuid.UUID(company_id),
            SyncOutboxEvent.entity_type == "inventory_stock_return",
            SyncOutboxEvent.entity_id == uuid.UUID(return_id),
        ))
        assert return_create_event is not None
        assert return_create_event.operation_type == "create"
        assert len(return_create_event.payload["lines"]) == 2
        assert all("notes" not in line for line in return_create_event.payload["lines"])
        assert "notes" not in return_create_event.payload
    posted_return = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-returns/{return_id}/post",
        headers=clerk_headers,
    )
    assert posted_return.status_code == 200, posted_return.text
    assert posted_return.json()["status"] == "posted"
    with SessionLocal() as db:
        source_return_event = db.scalar(select(SyncOutboxEvent).where(
            SyncOutboxEvent.company_id == uuid.UUID(company_id),
            SyncOutboxEvent.entity_type == "inventory_stock_return",
            SyncOutboxEvent.entity_id == uuid.UUID(return_id),
            SyncOutboxEvent.operation_type == "create",
        ))
        return_movement_event = db.scalar(select(SyncOutboxEvent).where(
            SyncOutboxEvent.company_id == uuid.UUID(company_id),
            SyncOutboxEvent.entity_type == "inventory_stock_transaction",
            SyncOutboxEvent.entity_id == uuid.UUID(posted_return.json()["stock_transaction_id"]),
        ))
        assert source_return_event is not None and return_movement_event is not None
        assert {line["return_line_id"] for line in return_movement_event.payload["lines"]} == {
            line["id"] for line in source_return_event.payload["lines"]
        }

    # The storekeeper who received/posted the return cannot acknowledge it.
    self_ack = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-returns/{return_id}/acknowledge",
        headers=clerk_headers,
        json={"acknowledgement_notes": "I received this return."},
    )
    assert self_ack.status_code == 403

    acknowledged_return = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-returns/{return_id}/acknowledge",
        headers=headers,
        json={"acknowledgement_notes": "I reviewed the returned drills and noted the damaged unit."},
    )
    assert acknowledged_return.status_code == 200, acknowledged_return.text
    assert acknowledged_return.json()["status"] == "acknowledged"
    assert acknowledged_return.json()["acknowledged_by_user_id"] == api_context["user_id"]
    with SessionLocal() as db:
        return_events = db.scalars(select(SyncOutboxEvent).where(
            SyncOutboxEvent.company_id == uuid.UUID(company_id),
            SyncOutboxEvent.entity_type == "inventory_stock_return",
            SyncOutboxEvent.entity_id == uuid.UUID(return_id),
        ).order_by(SyncOutboxEvent.entity_revision)).all()
        assert [event.operation_type for event in return_events] == ["create", "update", "update"]
        assert [event.payload["status"] for event in return_events[1:]] == ["posted", "acknowledged"]
        assert "acknowledgement_notes" not in return_events[-1].payload

    acknowledged_list = client.get(
        f"/api/v1/companies/{company_id}/inventory/stock-returns?status=acknowledged",
        headers=headers,
    )
    assert acknowledged_list.status_code == 200, acknowledged_list.text
    assert {row["id"] for row in acknowledged_list.json()} == {return_id}

    duplicate_ack = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-returns/{return_id}/acknowledge",
        headers=clerk_headers,
        json={},
    )
    assert duplicate_ack.status_code == 409

    duplicate_return = client.post(
        f"/api/v1/companies/{company_id}/inventory/stock-returns",
        headers=clerk_headers,
        json={
            "return_code": "TOOL-RET-002",
            "original_issue_id": issue_id,
            "location_id": location_id,
            "returned_at": now,
            "returned_by_employee_id": incoming_employee_id,
            "received_by_employee_id": storekeeper_employee_id,
            "lines": [{
                "original_issue_transaction_line_id": issue_line_ids[0],
                "quantity_returned": "1",
                "unit": "each",
                "return_condition": "usable",
            }],
        },
    )
    assert duplicate_return.status_code == 409

    # A tool back in warehouse stock is handled by the stock count/adjustment workflow,
    # not by opening a project-issued missing-tool investigation.
    warehouse_missing_report = client.post(
        f"/api/v1/companies/{company_id}/inventory/tool-assets/{registered_assets[0]['id']}/missing-investigations",
        headers=clerk_headers,
        json={
            "investigation_code": "TOOL-MISS-WH-001",
            "report_reason": "A warehouse discrepancy must use the physical count workflow.",
        },
    )
    assert warehouse_missing_report.status_code == 409

    with SessionLocal() as db:
        final_assets = db.scalars(select(InventoryToolAsset).where(
            InventoryToolAsset.company_id == uuid.UUID(company_id),
            InventoryToolAsset.id.in_([uuid.UUID(asset["id"]) for asset in all_registered_assets]),
        )).all()
        by_tag = {asset.asset_tag: asset for asset in final_assets}
        by_id = {str(asset.id): asset for asset in final_assets}
        selected_ids = [asset["id"] for asset in registered_assets]
        assert by_id[selected_ids[0]].status == "in_stock"
        assert by_id[selected_ids[0]].stock_condition == "available"
        assert by_id[selected_ids[1]].status == "under_repair"
        assert by_id[selected_ids[1]].stock_condition == "damaged"
        assert by_id[selected_ids[2]].status == "missing"
        assert by_id[selected_ids[2]].current_location_id is None
        assert by_id[selected_ids[2]].current_custodian_employee_id == uuid.UUID(incoming_employee_id)
        assert by_id[selected_ids[2]].current_project_id == uuid.UUID(project_id)
        assert by_tag["DRILL-DMG-001"].status == "under_repair"
        assert by_tag["DRILL-DMG-001"].stock_condition == "quarantined"
        assert all(asset.current_location_id == uuid.UUID(location_id) for asset in final_assets if str(asset.id) != selected_ids[2])

        event_types = {
            str(asset.id): set(db.scalars(select(InventoryToolEvent.event_type).where(
                InventoryToolEvent.company_id == uuid.UUID(company_id),
                InventoryToolEvent.tool_asset_id == asset.id,
            )).all())
            for asset in final_assets
        }
        assert event_types[selected_ids[0]] == {"registered", "issued", "handed_over", "missing_reported", "recovered", "returned"}
        assert event_types[selected_ids[1]] == {"registered", "issued", "handed_over", "returned"}
        assert event_types[selected_ids[2]] == {"registered", "issued", "handed_over", "missing_reported", "missing_confirmed_lost"}
        assert event_types[by_tag["DRILL-DMG-001"].id.__str__()] == {"registered"}

    final_availability = client.get(
        f"/api/v1/companies/{company_id}/inventory/availability?item_id={item_id}&location_id={location_id}",
        headers=headers,
    )
    assert final_availability.status_code == 200, final_availability.text
    balances = {row["stock_condition"]: row["quantity_on_hand"] for row in final_availability.json()}
    assert balances["available"] == "1.000"
    assert balances["quarantined"] == "1.000"
    assert balances["damaged"] == "1.000"

    # Individual tools cannot be created through anonymous positive
    # adjustments or drum/container reclassification movements.
    with SessionLocal() as db:
        adjustment = InventoryStockTransaction(
            company_id=uuid.UUID(company_id),
            transaction_code=f"TOOL-ADJ-IN-{uuid.uuid4().hex[:10].upper()}",
            transaction_type="adjustment",
            status="draft",
            occurred_at=datetime.now(timezone.utc),
            created_by_user_id=uuid.UUID(api_context["user_id"]),
        )
        db.add(adjustment)
        db.flush()
        with pytest.raises(IntegrityError) as rejected_adjustment:
            db.add(InventoryStockTransactionLine(
                company_id=uuid.UUID(company_id),
                transaction_id=adjustment.id,
                line_number=1,
                item_id=uuid.UUID(item_id),
                movement_type="adjustment_in",
                to_location_id=uuid.UUID(location_id),
                quantity=Decimal("1"),
                unit="each",
                stock_condition="available",
            ))
            db.flush()
        assert "anonymous aggregate movement is blocked" in str(rejected_adjustment.value.orig)
        db.rollback()

    # Tool identity, event history, handover aggregates and missing investigations
    # all have transactional outbox coverage without syncing private free text.
    with SessionLocal() as db:
        assets = db.scalars(
            select(InventoryToolAsset).where(
                InventoryToolAsset.company_id == uuid.UUID(company_id)
            )
        ).all()
        tool_events = db.scalars(
            select(InventoryToolEvent).where(
                InventoryToolEvent.company_id == uuid.UUID(company_id)
            )
        ).all()
        asset_outbox = db.scalars(
            select(SyncOutboxEvent).where(
                SyncOutboxEvent.company_id == uuid.UUID(company_id),
                SyncOutboxEvent.entity_type == "inventory_tool_asset",
            )
        ).all()
        tool_event_outbox = db.scalars(
            select(SyncOutboxEvent).where(
                SyncOutboxEvent.company_id == uuid.UUID(company_id),
                SyncOutboxEvent.entity_type == "inventory_tool_event",
            )
        ).all()
        registered_count = sum(event.event_type == "registered" for event in tool_events)
        assert {event.entity_id for event in asset_outbox if event.operation_type == "create"} == {asset.id for asset in assets}
        assert sum(event.operation_type == "update" for event in asset_outbox) == len(tool_events) - registered_count
        assert {event.entity_id for event in tool_event_outbox} == {event.id for event in tool_events}
        for event in tool_event_outbox:
            assert "actor_user_id" not in event.payload
            assert "notes" not in event.payload
            assert event.payload["event_type"] in {
                "registered", "issued", "returned", "handed_over",
                "missing_reported", "recovered", "missing_confirmed_lost",
            }
        for event in asset_outbox:
            assert "registered_by_user_id" not in event.payload
            assert "notes" not in event.payload

        handovers = db.scalars(
            select(InventoryToolCustodyHandover).where(
                InventoryToolCustodyHandover.company_id == uuid.UUID(company_id)
            )
        ).all()
        handover_outbox = db.scalars(
            select(SyncOutboxEvent).where(
                SyncOutboxEvent.company_id == uuid.UUID(company_id),
                SyncOutboxEvent.entity_type == "inventory_tool_custody_handover",
            )
        ).all()
        assert {event.entity_id for event in handover_outbox} == {handover.id for handover in handovers}
        for handover in handovers:
            events_for_handover = [event for event in handover_outbox if event.entity_id == handover.id]
            assert [event.operation_type for event in events_for_handover].count("create") == 1
            assert [event.operation_type for event in events_for_handover].count("update") == 1
            create_event = next(event for event in events_for_handover if event.operation_type == "create")
            persisted_line_count = db.scalar(
                select(func.count()).select_from(InventoryToolCustodyHandoverLine).where(
                    InventoryToolCustodyHandoverLine.company_id == uuid.UUID(company_id),
                    InventoryToolCustodyHandoverLine.handover_id == handover.id,
                )
            )
            assert len(create_event.payload["lines"]) == persisted_line_count
            assert "notes" not in create_event.payload
            assert "acknowledgement_notes" not in create_event.payload
            assert "cancellation_reason" not in create_event.payload

        investigations = db.scalars(
            select(InventoryToolMissingInvestigation).where(
                InventoryToolMissingInvestigation.company_id == uuid.UUID(company_id)
            )
        ).all()
        missing_outbox = db.scalars(
            select(SyncOutboxEvent).where(
                SyncOutboxEvent.company_id == uuid.UUID(company_id),
                SyncOutboxEvent.entity_type == "inventory_tool_missing_investigation",
            )
        ).all()
        assert {event.entity_id for event in missing_outbox} == {record.id for record in investigations}
        for investigation in investigations:
            events_for_investigation = [event for event in missing_outbox if event.entity_id == investigation.id]
            assert [event.operation_type for event in events_for_investigation].count("create") == 1
            assert [event.operation_type for event in events_for_investigation].count("update") == 1
        for event in missing_outbox:
            assert "report_reason" not in event.payload
            assert "report_notes" not in event.payload
            assert "resolution_notes" not in event.payload
            assert "reported_by_user_id" not in event.payload
            assert "resolved_by_user_id" not in event.payload

        request_events = db.scalars(
            select(SyncOutboxEvent).where(
                SyncOutboxEvent.company_id == uuid.UUID(company_id),
                SyncOutboxEvent.entity_type == "inventory_stock_request",
                SyncOutboxEvent.entity_id == uuid.UUID(request_id),
            ).order_by(SyncOutboxEvent.entity_revision)
        ).all()
        assert [event.operation_type for event in request_events] == [
            "create", "update", "update", "update"
        ]
        assert request_events[0].payload["lines"][0]["quantity_requested"] == "3.000"
        assert "purpose" not in request_events[0].payload
        assert "created_by_user_id" not in request_events[0].payload
        assert "technical_specification" not in request_events[0].payload["lines"][0]
        assert request_events[1].payload == {"status": "submitted"}
        assert request_events[2].payload["status"] == "approved"
        assert request_events[2].payload["lines"][0]["quantity_approved"] == "3.000"
        assert request_events[3].payload == {"status": "fulfilled"}

        issue_transaction_event = db.scalar(
            select(SyncOutboxEvent).where(
                SyncOutboxEvent.company_id == uuid.UUID(company_id),
                SyncOutboxEvent.entity_type == "inventory_stock_transaction",
                SyncOutboxEvent.entity_id == uuid.UUID(issue_response.json()["stock_transaction_id"]),
            )
        )
        assert issue_transaction_event is not None
        assert {line["stock_request_line_id"] for line in issue_transaction_event.payload["lines"]} == {request_line_id}


def test_inventory_location_mutations_require_their_action_permissions(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    user_id = uuid.UUID(api_context["user_id"])
    headers = api_context["headers"]
    role_id = uuid.UUID(api_context["role_id"])

    def revoke(permission_code):
        with SessionLocal() as db:
            permission_id = db.scalar(
                select(Permission.id).where(Permission.code == permission_code)
            )
            assert permission_id is not None
            db.execute(
                delete(RolePermission).where(
                    RolePermission.role_id == role_id,
                    RolePermission.permission_id == permission_id,
                )
            )
            db.commit()

    location = InventoryLocation(
        company_id=company_id,
        location_code=f"AUTH-WH-{uuid.uuid4().hex[:8].upper()}",
        name="Authorization Test Warehouse",
        location_type="warehouse",
        created_by_user_id=user_id,
    )
    with SessionLocal() as db:
        db.add(location)
        db.commit()
        location_id = str(location.id)

    revoke("inventory.locations.manage")
    denied_location = client.post(
        f"/api/v1/companies/{company_id}/inventory/locations",
        headers=headers,
        json={
            "location_code": f"DENIED-{uuid.uuid4().hex[:8].upper()}",
            "name": "Must Not Be Created",
            "location_type": "warehouse",
        },
    )
    assert denied_location.status_code == 403, denied_location.text

    revoke("inventory.receipts.receive")
    denied_receipt = client.post(
        f"/api/v1/companies/{company_id}/inventory/goods-receipts",
        headers=headers,
        json={
            "receipt_code": f"DENIED-GRN-{uuid.uuid4().hex[:8].upper()}",
            "location_id": location_id,
            "received_at": datetime.now(timezone.utc).isoformat(),
            "received_by_employee_id": str(uuid.uuid4()),
            "supplier_name": "Permission Test Supplier",
            "lines": [{
                "item_id": str(uuid.uuid4()),
                "quantity_received": "1",
                "quantity_accepted": "1",
                "quantity_rejected": "0",
                "unit": "pcs",
            }],
        },
    )
    assert denied_receipt.status_code == 403, denied_receipt.text


def test_project_scoped_inventory_request_creation_is_limited_to_assigned_project(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    membership_id = uuid.UUID(api_context["membership_id"])
    role_id = uuid.UUID(api_context["role_id"])
    headers = api_context["headers"]

    with SessionLocal() as db:
        project_a = Project(
            company_id=company_id,
            code=f"REQ-SCOPE-A-{uuid.uuid4().hex[:8].upper()}",
            name="Authorised Stock Request Project",
            status="in_progress",
        )
        project_b = Project(
            company_id=company_id,
            code=f"REQ-SCOPE-B-{uuid.uuid4().hex[:8].upper()}",
            name="Unauthorised Stock Request Project",
            status="in_progress",
        )
        employee = Employee(
            company_id=company_id,
            employee_number=f"REQ-SCOPE-{uuid.uuid4().hex[:8].upper()}",
            first_name="Project",
            last_name="Requester",
        )
        item = InventoryItem(
            company_id=company_id,
            item_code=f"REQ-SCOPE-{uuid.uuid4().hex[:8].upper()}",
            name="Project Scope Request Item",
            category="test",
            stock_method="quantity",
            base_unit="pcs",
            created_by_user_id=uuid.UUID(api_context["user_id"]),
        )
        db.add_all([project_a, project_b, employee, item])
        db.flush()
        membership_role = db.scalar(
            select(MembershipRole).where(
                MembershipRole.membership_id == membership_id,
                MembershipRole.role_id == role_id,
            )
        )
        assert membership_role is not None
        membership_role.scope_type = "project"
        membership_role.site_id = None
        membership_role.project_id = project_a.id
        db.commit()
        project_a_id = str(project_a.id)
        project_b_id = str(project_b.id)
        employee_id = str(employee.id)
        item_id = str(item.id)

    base = f"/api/v1/companies/{company_id}/inventory/stock-requests"

    def create_request(project_id):
        return client.post(
            base,
            headers=headers,
            json={
                "request_code": f"REQ-SCOPE-{uuid.uuid4().hex[:8].upper()}",
                "requested_by_employee_id": employee_id,
                "project_id": project_id,
                "requested_at": datetime.now(timezone.utc).isoformat(),
                "purpose": "Project-scoped inventory authorization test.",
                "lines": [{
                    "item_id": item_id,
                    "quantity_requested": "1",
                    "unit": "pcs",
                }],
            },
        )

    allowed = create_request(project_a_id)
    assert allowed.status_code == 201, allowed.text
    assert allowed.json()["project_id"] == project_a_id

    denied = create_request(project_b_id)
    assert denied.status_code == 403, denied.text


def test_inventory_project_mutations_require_project_action_permission(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    user_id = uuid.UUID(api_context["user_id"])
    headers = api_context["headers"]
    role_id = uuid.UUID(api_context["role_id"])

    with SessionLocal() as db:
        project = Project(
            company_id=company_id,
            code=f"AUTH-PROJ-{uuid.uuid4().hex[:8].upper()}",
            name="Authorization Boundary Project",
            status="in_progress",
        )
        outgoing = Employee(
            company_id=company_id,
            employee_number=f"AUTH-OUT-{uuid.uuid4().hex[:8].upper()}",
            first_name="Outgoing",
            last_name="Custodian",
        )
        incoming = Employee(
            company_id=company_id,
            employee_number=f"AUTH-IN-{uuid.uuid4().hex[:8].upper()}",
            first_name="Incoming",
            last_name="Custodian",
        )
        db.add_all([project, outgoing, incoming])
        db.commit()
        project_id = str(project.id)
        outgoing_id = str(outgoing.id)
        incoming_id = str(incoming.id)

    with SessionLocal() as db:
        permission_id = db.scalar(
            select(Permission.id).where(
                Permission.code == "inventory.tools.handover"
            )
        )
        assert permission_id is not None
        db.execute(
            delete(RolePermission).where(
                RolePermission.role_id == role_id,
                RolePermission.permission_id == permission_id,
            )
        )
        db.commit()

    denied_handover = client.post(
        f"/api/v1/companies/{company_id}/inventory/tool-custody-handovers",
        headers=headers,
        json={
            "handover_code": f"DENIED-HO-{uuid.uuid4().hex[:8].upper()}",
            "project_id": project_id,
            "outgoing_employee_id": outgoing_id,
            "incoming_employee_id": incoming_id,
            "notes": "Must be denied before creating a handover.",
        },
    )
    assert denied_handover.status_code == 403, denied_handover.text


def test_inventory_receipt_transfer_count_and_adjustment_writes_require_distinct_permissions(
    api_context,
):
    """High-impact stock writes must not inherit authority from broad legacy grants."""
    company_id = uuid.UUID(api_context["company"]["id"])
    user_id = uuid.UUID(api_context["user_id"])
    role_id = uuid.UUID(api_context["role_id"])
    headers = api_context["headers"]
    now = datetime.now(timezone.utc)

    with SessionLocal() as db:
        item = InventoryItem(
            company_id=company_id,
            item_code=f"AUTH-{uuid.uuid4().hex[:8].upper()}",
            name="Authorization Boundary Item",
            category="test",
            stock_method="quantity",
            base_unit="pcs",
            created_by_user_id=user_id,
        )
        source = InventoryLocation(
            company_id=company_id,
            location_code=f"AUTH-SRC-{uuid.uuid4().hex[:8].upper()}",
            name="Authorization Source Warehouse",
            location_type="warehouse",
            created_by_user_id=user_id,
        )
        destination = InventoryLocation(
            company_id=company_id,
            location_code=f"AUTH-DST-{uuid.uuid4().hex[:8].upper()}",
            name="Authorization Destination Warehouse",
            location_type="warehouse",
            created_by_user_id=user_id,
        )
        employee = Employee(
            company_id=company_id,
            employee_number=f"AUTH-{uuid.uuid4().hex[:8].upper()}",
            first_name="Authorization",
            last_name="Receiver",
        )
        db.add_all([item, source, destination, employee])
        db.commit()
        item_id = str(item.id)
        source_id = str(source.id)
        destination_id = str(destination.id)
        employee_id = str(employee.id)

    def revoke(permission_code):
        with SessionLocal() as db:
            permission_id = db.scalar(
                select(Permission.id).where(Permission.code == permission_code)
            )
            assert permission_id is not None
            db.execute(
                delete(RolePermission).where(
                    RolePermission.role_id == role_id,
                    RolePermission.permission_id == permission_id,
                )
            )
            db.commit()

    base = f"/api/v1/companies/{company_id}/inventory"

    revoke("inventory.receipts.receive")
    receipt = client.post(
        f"{base}/goods-receipts",
        headers=headers,
        json={
            "receipt_code": f"AUTH-GRN-{uuid.uuid4().hex[:8]}",
            "location_id": source_id,
            "received_at": now.isoformat(),
            "received_by_employee_id": employee_id,
            "supplier_name": "Permission test supplier",
            "lines": [{
                "item_id": item_id,
                "quantity_received": "1",
                "quantity_accepted": "1",
                "quantity_rejected": "0",
                "unit": "pcs",
            }],
        },
    )
    assert receipt.status_code == 403, receipt.text

    revoke("inventory.transfers.create")
    transfer = client.post(
        f"{base}/transfers",
        headers=headers,
        json={
            "transfer_code": f"AUTH-TRF-{uuid.uuid4().hex[:8]}",
            "source_location_id": source_id,
            "destination_location_id": destination_id,
            "requested_at": now.isoformat(),
            "lines": [{
                "item_id": item_id,
                "quantity_dispatched": "1",
                "unit": "pcs",
                "stock_condition": "available",
            }],
        },
    )
    assert transfer.status_code == 403, transfer.text

    revoke("inventory.counts.create")
    count = client.post(
        f"{base}/stock-counts",
        headers=headers,
        json={
            "count_code": f"AUTH-CNT-{uuid.uuid4().hex[:8]}",
            "location_id": source_id,
            "counted_at": now.isoformat(),
            "counted_by_employee_id": employee_id,
            "lines": [{
                "item_id": item_id,
                "counted_quantity": "0",
                "unit": "pcs",
                "stock_condition": "available",
            }],
        },
    )
    assert count.status_code == 403, count.text

    revoke("inventory.adjustments.create")
    adjustment = client.post(
        f"{base}/stock-adjustments",
        headers=headers,
        json={
            "adjustment_code": f"AUTH-ADJ-{uuid.uuid4().hex[:8]}",
            "location_id": source_id,
            "adjusted_at": now.isoformat(),
            "requested_by_employee_id": employee_id,
            "reason_code": "found_stock",
            "reason_details": "Permission boundary test for adjustment creation.",
            "lines": [{
                "item_id": item_id,
                "direction": "increase",
                "quantity": "1",
                "unit": "pcs",
                "stock_condition": "available",
            }],
        },
    )
    assert adjustment.status_code == 403, adjustment.text

    with SessionLocal() as db:
        assert db.scalar(
            select(func.count()).select_from(InventoryGoodsReceipt).where(
                InventoryGoodsReceipt.company_id == company_id,
                InventoryGoodsReceipt.receipt_code.like("AUTH-GRN-%"),
            )
        ) == 0
        assert db.scalar(
            select(func.count()).select_from(InventoryStockTransfer).where(
                InventoryStockTransfer.company_id == company_id,
                InventoryStockTransfer.transfer_code.like("AUTH-TRF-%"),
            )
        ) == 0
        assert db.scalar(
            select(func.count()).select_from(InventoryStockCount).where(
                InventoryStockCount.company_id == company_id,
                InventoryStockCount.count_code.like("AUTH-CNT-%"),
            )
        ) == 0
        assert db.scalar(
            select(func.count()).select_from(InventoryStockAdjustment).where(
                InventoryStockAdjustment.company_id == company_id,
                InventoryStockAdjustment.adjustment_code.like("AUTH-ADJ-%"),
            )
        ) == 0


def test_inventory_high_impact_writes_enforce_site_scope(api_context):
    """A warehouse grant for one site must not authorise stock writes at another."""
    company_id = uuid.UUID(api_context["company"]["id"])
    user_id = uuid.UUID(api_context["user_id"])
    membership_id = uuid.UUID(api_context["membership_id"])
    role_id = uuid.UUID(api_context["role_id"])
    headers = api_context["headers"]
    now = datetime.now(timezone.utc)

    site_a = client.post(
        f"/api/v1/companies/{company_id}/sites",
        headers=headers,
        json={
            "code": f"INV-WRITE-A-{uuid.uuid4().hex[:6].upper()}",
            "name": "Inventory Write Scope A",
        },
    )
    site_b = client.post(
        f"/api/v1/companies/{company_id}/sites",
        headers=headers,
        json={
            "code": f"INV-WRITE-B-{uuid.uuid4().hex[:6].upper()}",
            "name": "Inventory Write Scope B",
        },
    )
    assert site_a.status_code == 201, site_a.text
    assert site_b.status_code == 201, site_b.text

    location_a = client.post(
        f"/api/v1/companies/{company_id}/inventory/locations",
        headers=headers,
        json={
            "location_code": f"INV-WRITE-A-{uuid.uuid4().hex[:6].upper()}",
            "name": "Authorised Site A Warehouse",
            "location_type": "warehouse",
            "site_id": site_a.json()["id"],
        },
    )
    location_b = client.post(
        f"/api/v1/companies/{company_id}/inventory/locations",
        headers=headers,
        json={
            "location_code": f"INV-WRITE-B-{uuid.uuid4().hex[:6].upper()}",
            "name": "Unauthorised Site B Warehouse",
            "location_type": "warehouse",
            "site_id": site_b.json()["id"],
        },
    )
    assert location_a.status_code == 201, location_a.text
    assert location_b.status_code == 201, location_b.text

    item = client.post(
        f"/api/v1/companies/{company_id}/inventory/items",
        headers=headers,
        json={
            "item_code": f"INV-WRITE-{uuid.uuid4().hex[:8].upper()}",
            "name": "Inventory Scope Test Item",
            "category": "test",
            "stock_method": "quantity",
            "base_unit": "pcs",
        },
    )
    assert item.status_code == 201, item.text

    with SessionLocal() as db:
        employee = Employee(
            company_id=company_id,
            employee_number=f"INV-WRITE-{uuid.uuid4().hex[:8].upper()}",
            first_name="Site",
            last_name="Receiver",
        )
        db.add(employee)
        membership_role = db.scalar(
            select(MembershipRole).where(
                MembershipRole.membership_id == membership_id,
                MembershipRole.role_id == role_id,
            )
        )
        assert membership_role is not None
        membership_role.scope_type = "site"
        membership_role.site_id = uuid.UUID(site_a.json()["id"])
        membership_role.project_id = None
        db.commit()
        employee_id = str(employee.id)

    base = f"/api/v1/companies/{company_id}/inventory"
    denied_receipt = client.post(
        f"{base}/goods-receipts",
        headers=headers,
        json={
            "receipt_code": f"INV-SCOPE-GRN-{uuid.uuid4().hex[:8]}",
            "location_id": location_b.json()["id"],
            "received_at": now.isoformat(),
            "received_by_employee_id": employee_id,
            "lines": [{
                "item_id": item.json()["id"],
                "quantity_received": "1",
                "quantity_accepted": "1",
                "quantity_rejected": "0",
                "unit": "pcs",
            }],
        },
    )
    assert denied_receipt.status_code == 403, denied_receipt.text

    denied_transfer = client.post(
        f"{base}/transfers",
        headers=headers,
        json={
            "transfer_code": f"INV-SCOPE-TRF-{uuid.uuid4().hex[:8]}",
            "source_location_id": location_a.json()["id"],
            "destination_location_id": location_b.json()["id"],
            "requested_at": now.isoformat(),
            "lines": [{
                "item_id": item.json()["id"],
                "quantity_dispatched": "1",
                "unit": "pcs",
                "stock_condition": "available",
            }],
        },
    )
    assert denied_transfer.status_code == 403, denied_transfer.text

    denied_count = client.post(
        f"{base}/stock-counts",
        headers=headers,
        json={
            "count_code": f"INV-SCOPE-CNT-{uuid.uuid4().hex[:8]}",
            "location_id": location_b.json()["id"],
            "counted_at": now.isoformat(),
            "counted_by_employee_id": employee_id,
            "lines": [{
                "item_id": item.json()["id"],
                "counted_quantity": "0",
                "unit": "pcs",
                "stock_condition": "available",
            }],
        },
    )
    assert denied_count.status_code == 403, denied_count.text

    denied_adjustment = client.post(
        f"{base}/stock-adjustments",
        headers=headers,
        json={
            "adjustment_code": f"INV-SCOPE-ADJ-{uuid.uuid4().hex[:8]}",
            "location_id": location_b.json()["id"],
            "adjusted_at": now.isoformat(),
            "requested_by_employee_id": employee_id,
            "reason_code": "found_stock",
            "reason_details": "Site scope denial regression test.",
            "lines": [{
                "item_id": item.json()["id"],
                "direction": "increase",
                "quantity": "1",
                "unit": "pcs",
                "stock_condition": "available",
            }],
        },
    )
    assert denied_adjustment.status_code == 403, denied_adjustment.text



def test_sync_outbox_rejects_unregistered_entity_types_and_sensitive_fields(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    actor_id = uuid.UUID(api_context["user_id"])

    with SessionLocal() as db:
        with pytest.raises(ValueError, match="no registered delivery policy"):
            record_sync_outbox_event(
                db,
                company_id=company_id,
                entity_type="payroll_rate",
                entity_id=uuid.uuid4(),
                operation_type="create",
                payload={"amount": "100.00"},
                actor_user_id=actor_id,
            )

        with pytest.raises(ValueError, match="not approved"):
            record_sync_outbox_event(
                db,
                company_id=company_id,
                entity_type="employee",
                entity_id=uuid.uuid4(),
                operation_type="update",
                payload={"first_name": "Test", "tin": "restricted"},
                actor_user_id=actor_id,
            )


def test_task_read_separates_audit_notes_and_employee_reference_permissions(api_context):
    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    suffix = uuid.uuid4().hex[:10].upper()

    project = client.post(
        f"/api/v1/companies/{company_id}/projects",
        headers=headers,
        json={"code": f"TRD-{suffix}", "name": "Task Read Redaction Test"},
    )
    assert project.status_code == 201, project.text
    project_id = project.json()["id"]

    with SessionLocal() as db:
        employee = Employee(
            company_id=uuid.UUID(company_id),
            employee_number=f"TRD-{suffix}",
            first_name="Task",
            last_name="Worker",
            is_active=True,
        )
        db.add(employee)
        support_employee = Employee(
            company_id=uuid.UUID(company_id),
            employee_number=f"TRD-{suffix}-SUP",
            first_name="Support",
            last_name="Worker",
            is_active=True,
        )
        db.add(support_employee)
        position = Position(
            company_id=uuid.UUID(company_id),
            code=f"TRD-{suffix}",
            name="Task Read Test Position",
            is_active=True,
        )
        db.add(position)
        db.commit()
        employee_id = str(employee.id)
        support_employee_id = str(support_employee.id)
        position_id = str(position.id)

    tasks_url = (
        f"/api/v1/companies/{company_id}/projects/{project_id}/tasks"
    )
    created = client.post(
        tasks_url,
        headers=headers,
        json={
            "task_code": f"TRD-{suffix}",
            "title": "Prepare the work area",
            "description": "Clear and level the designated work area.",
            "expected_outcome": "A safe and accessible work area.",
            "completion_criteria": "Area inspected and signed off.",
            "category_code": "SITE_PREPARATION",
            "approval_required": False,
        },
    )
    assert created.status_code == 201, created.text
    task_id = created.json()["id"]

    assigned = client.post(
        f"{tasks_url}/{task_id}/assign",
        headers=headers,
        json={
            "employee_id": employee_id,
            "reason": "Worker selected for the task.",
        },
    )
    assert assigned.status_code == 200, assigned.text
    assert assigned.json()["responsible_employee_id"] == employee_id
    assert assigned.json()["responsible_employee_visibility"] == "visible"
    assert assigned.json()["created_by_user_id"] == api_context["user_id"]

    contributor = client.post(
        f"{tasks_url}/{task_id}/contributors",
        headers=headers,
        json={
            "employee_id": support_employee_id,
            "contribution_role": "Operator",
            "notes": "Support on the work area preparation.",
        },
    )
    assert contributor.status_code == 201, contributor.text
    assert contributor.json()["employee_id"] == support_employee_id
    assert contributor.json()["notes"] == "Support on the work area preparation."

    workforce_requirement = client.post(
        f"{tasks_url}/{task_id}/workforce-requirements",
        headers=headers,
        json={
            "requirement_code": "CREW",
            "required_headcount": 2,
            "required_position_id": position_id,
            "notes": "Two people required for safe preparation.",
        },
    )
    assert workforce_requirement.status_code == 201, workforce_requirement.text
    assert workforce_requirement.json()["notes"] == "Two people required for safe preparation."
    assert workforce_requirement.json()["required_position_id"] == position_id
    assert workforce_requirement.json()["position_visibility"] == "visible"

    started = client.post(
        f"{tasks_url}/{task_id}/status",
        headers=headers,
        json={"new_status": "in_progress", "reason": "Work has started."},
    )
    assert started.status_code == 200, started.text

    progress_update = client.post(
        f"{tasks_url}/{task_id}/progress-updates",
        headers=headers,
        json={
            "reported_by_employee_id": employee_id,
            "work_completed": "The work area has been prepared.",
            "remaining_work": "Final inspection.",
            "workforce_changes": "One support worker assisted.",
            "machinery_used": "Company excavator.",
            "materials_consumed": "Gravel for levelling.",
            "difficulties": "Access was delayed by rain.",
            "comments": "Work is proceeding safely.",
        },
    )
    assert progress_update.status_code == 201, progress_update.text
    assert progress_update.json()["reported_by_employee_id"] == employee_id
    assert progress_update.json()["work_completed"] == "The work area has been prepared."

    completion_report = client.post(
        f"{tasks_url}/{task_id}/completion-reports",
        headers=headers,
        json={
            "reported_by_employee_id": employee_id,
            "work_performed": "Prepared and inspected the work area.",
            "outstanding_items": "None.",
            "completion_comments": "Ready for management review.",
            "evidence_summary": "Inspection notes recorded.",
        },
    )
    assert completion_report.status_code == 201, completion_report.text
    assert completion_report.json()["reported_by_employee_id"] == employee_id
    assert completion_report.json()["work_performed"] == "Prepared and inspected the work area."

    with SessionLocal() as db:
        restricted_codes = [
            "tasks.audit.read",
            "tasks.notes.read",
            "employees.read",
            "positions.read",
        ]
        permission_ids = db.scalars(
            select(Permission.id).where(Permission.code.in_(restricted_codes))
        ).all()
        assert len(permission_ids) == len(restricted_codes)
        db.execute(
            delete(RolePermission).where(
                RolePermission.role_id == uuid.UUID(api_context["role_id"]),
                RolePermission.permission_id.in_(permission_ids),
            )
        )
        generic_audit = db.scalar(
            select(Permission.id).where(Permission.code == "audit.read")
        )
        assert generic_audit is not None
        assert db.scalar(
            select(RolePermission.role_id).where(
                RolePermission.role_id == uuid.UUID(api_context["role_id"]),
                RolePermission.permission_id == generic_audit,
            )
        ) is not None
        db.commit()

    # tasks.read and generic audit.read remain granted independently.
    task = client.get(f"{tasks_url}/{task_id}", headers=headers)
    assert task.status_code == 200, task.text
    task_data = task.json()
    assert task_data["status"] == "completed"
    assert task_data["description"] is None
    assert task_data["expected_outcome"] is None
    assert task_data["completion_criteria"] is None
    assert task_data["issuing_authority_user_id"] is None
    assert task_data["created_by_user_id"] is None
    assert task_data["responsible_employee_id"] is None
    assert task_data["responsible_employee_visibility"] == "restricted"

    status_history = client.get(
        f"{tasks_url}/{task_id}/status-history", headers=headers
    )
    assert status_history.status_code == 200, status_history.text
    assert status_history.json()
    assert all(row["changed_by_user_id"] is None for row in status_history.json())
    assert all(row["reason"] is None for row in status_history.json())

    assignment_history = client.get(
        f"{tasks_url}/{task_id}/assignment-history", headers=headers
    )
    assert assignment_history.status_code == 200, assignment_history.text
    assignment_data = assignment_history.json()[0]
    assert assignment_data["new_employee_id"] is None
    assert assignment_data["new_employee_visibility"] == "restricted"
    assert assignment_data["assigned_by_user_id"] is None
    assert assignment_data["reason"] is None

    contributors = client.get(
        f"{tasks_url}/{task_id}/contributors", headers=headers
    )
    assert contributors.status_code == 200, contributors.text
    contributor_data = contributors.json()[0]
    assert contributor_data["employee_id"] is None
    assert contributor_data["employee_visibility"] == "restricted"
    assert contributor_data["added_by_user_id"] is None
    assert contributor_data["notes"] is None
    assert contributor_data["contribution_role"] is None

    workforce_requirements = client.get(
        f"{tasks_url}/{task_id}/workforce-requirements", headers=headers
    )
    assert workforce_requirements.status_code == 200, workforce_requirements.text
    requirement_data = workforce_requirements.json()[0]
    assert requirement_data["created_by_user_id"] is None
    assert requirement_data["notes"] is None
    assert requirement_data["required_position_id"] is None
    assert requirement_data["position_visibility"] == "restricted"
    assert requirement_data["competency_visibility"] == "none"
    assert requirement_data["authorisation_visibility"] == "none"

    progress_history = client.get(
        f"{tasks_url}/{task_id}/progress-updates", headers=headers
    )
    assert progress_history.status_code == 200, progress_history.text
    progress_data = progress_history.json()[0]
    assert progress_data["reported_by_user_id"] is None
    assert progress_data["reported_by_employee_id"] is None
    assert progress_data["reported_by_employee_visibility"] == "restricted"
    assert progress_data["work_completed"] is None
    assert progress_data["remaining_work"] is None
    assert progress_data["machinery_used"] is None
    assert progress_data["comments"] is None

    completion_history = client.get(
        f"{tasks_url}/{task_id}/completion-reports", headers=headers
    )
    assert completion_history.status_code == 200, completion_history.text
    completion_data = completion_history.json()[0]
    assert completion_data["reported_by_user_id"] is None
    assert completion_data["reported_by_employee_id"] is None
    assert completion_data["reported_by_employee_visibility"] == "restricted"
    assert completion_data["work_performed"] is None
    assert completion_data["outstanding_items"] is None
    assert completion_data["completion_comments"] is None
    assert completion_data["evidence_summary"] is None



def test_document_access_policy_separates_confidentiality_and_target_scope(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    headers = api_context["headers"]
    suffix = uuid.uuid4().hex[:10].upper()

    project = client.post(
        f"/api/v1/companies/{company_id}/projects",
        headers=headers,
        json={"code": f"DOC-{suffix}", "name": "Document Access Test"},
    )
    assert project.status_code == 201, project.text
    project_id = uuid.UUID(project.json()["id"])

    task = client.post(
        f"/api/v1/companies/{company_id}/projects/{project_id}/tasks",
        headers=headers,
        json={
            "task_code": f"DOC-{suffix}",
            "title": "Inspect the work area",
            "category_code": "INSPECTION",
            "approval_required": False,
        },
    )
    assert task.status_code == 201, task.text
    task_id = uuid.UUID(task.json()["id"])

    with SessionLocal() as db:
        user_id = uuid.UUID(api_context["user_id"])
        user = db.get(User, user_id)
        auth_session = db.scalar(
            select(AuthSession).where(
                AuthSession.user_id == user_id,
                AuthSession.revoked_at.is_(None),
            )
        )
        assert user is not None
        assert auth_session is not None
        auth = CurrentAuth(user=user, session=auth_session)

        confidential = Document(
            company_id=company_id,
            title="Confidential inspection record",
            confidentiality="confidential",
            status="active",
            created_by_user_id=user_id,
        )
        restricted = Document(
            company_id=company_id,
            title="Restricted safety evidence",
            confidentiality="restricted",
            status="active",
            created_by_user_id=user_id,
        )
        archived = Document(
            company_id=company_id,
            title="Archived project record",
            confidentiality="internal",
            status="archived",
            created_by_user_id=user_id,
        )
        db.add_all([confidential, restricted, archived])
        db.commit()
        db.refresh(confidential)
        db.refresh(restricted)
        db.refresh(archived)

        require_document_read_access(db, auth, confidential)
        require_document_read_access(db, auth, restricted)
        require_document_read_access(db, auth, confidential, download=True)

        project_target = resolve_document_target(
            db, auth, company_id, "project", project_id
        )
        assert project_target.project_id == project_id
        assert project_target.target_record_type == "project"

        task_target = resolve_document_target(
            db, auth, company_id, "operational_task", task_id
        )
        assert task_target.project_id == project_id
        assert task_target.target_record_type == "operational_task"

        attached_project = require_document_attach_access(
            db, auth, company_id, "project", project_id
        )
        assert attached_project.record.id == project_id

        attached_task = require_document_attach_access(
            db, auth, company_id, "operational_task", task_id
        )
        assert attached_task.record.id == task_id

        with pytest.raises(HTTPException) as unknown_target:
            resolve_document_target(
                db, auth, company_id, "employee_medical_record", uuid.uuid4()
            )
        assert unknown_target.value.status_code == 404

        with pytest.raises(HTTPException) as wrong_company:
            resolve_document_target(
                db, auth, uuid.uuid4(), "project", project_id
            )
        assert wrong_company.value.status_code == 404

        with pytest.raises(HTTPException) as archived_download:
            require_document_read_access(db, auth, archived, download=True)
        assert archived_download.value.status_code == 404

        restricted_permission = db.scalar(
            select(Permission.id).where(
                Permission.code == "documents.read.restricted"
            )
        )
        confidential_permission = db.scalar(
            select(Permission.id).where(
                Permission.code == "documents.read.confidential"
            )
        )
        download_permission = db.scalar(
            select(Permission.id).where(
                Permission.code == "documents.download"
            )
        )
        tasks_read_permission = db.scalar(
            select(Permission.id).where(Permission.code == "tasks.read")
        )
        projects_manage_permission = db.scalar(
            select(Permission.id).where(Permission.code == "projects.manage")
        )
        assert all((
            restricted_permission,
            confidential_permission,
            download_permission,
            tasks_read_permission,
            projects_manage_permission,
        ))

        role_id = uuid.UUID(api_context["role_id"])
        db.execute(
            delete(RolePermission).where(
                RolePermission.role_id == role_id,
                RolePermission.permission_id.in_([
                    restricted_permission,
                    confidential_permission,
                    download_permission,
                    tasks_read_permission,
                    projects_manage_permission,
                ]),
            )
        )
        db.commit()

        with pytest.raises(HTTPException) as restricted_denied:
            require_document_read_access(db, auth, restricted)
        assert restricted_denied.value.status_code == 403

        with pytest.raises(HTTPException) as confidential_denied:
            require_document_read_access(db, auth, confidential)
        assert confidential_denied.value.status_code == 403

        with pytest.raises(HTTPException) as download_denied:
            require_document_read_access(db, auth, confidential, download=True)
        assert download_denied.value.status_code == 403

        with pytest.raises(HTTPException) as task_scope_denied:
            resolve_document_target(
                db, auth, company_id, "operational_task", task_id
            )
        assert task_scope_denied.value.status_code == 404

        with pytest.raises(HTTPException) as project_attach_denied:
            require_document_attach_access(
                db, auth, company_id, "project", project_id
            )
        assert project_attach_denied.value.status_code == 404


def test_document_metadata_api_creates_versions_and_controls_lifecycle(api_context):
    company_id = api_context["company"]["id"]
    headers = api_context["headers"]

    created = client.post(
        f"/api/v1/companies/{company_id}/documents",
        headers=headers,
        json={
            "title": "Camp 1 workshop inspection",
            "description": "Initial inspection record for the workshop.",
            "confidentiality": "internal",
            "original_filename": "workshop-inspection.pdf",
            "change_reason": "Initial document record created.",
        },
    )
    assert created.status_code == 201, created.text
    document = created.json()
    document_id = document["id"]
    assert document["title"] == "Camp 1 workshop inspection"
    assert document["confidentiality"] == "internal"
    assert document["status"] == "active"

    versions = client.get(
        f"/api/v1/companies/{company_id}/documents/{document_id}/versions",
        headers=headers,
    )
    assert versions.status_code == 200, versions.text
    assert len(versions.json()) == 1
    first_version = versions.json()[0]
    assert first_version["version_number"] == 1
    assert first_version["upload_status"] == "pending_upload"
    assert first_version["original_filename"] == "workshop-inspection.pdf"
    assert first_version["file_size_bytes"] is None
    assert first_version["sha256_checksum"] is None

    second_version = client.post(
        f"/api/v1/companies/{company_id}/documents/{document_id}/versions",
        headers=headers,
        json={
            "original_filename": "workshop-inspection-revised.pdf",
            "change_reason": "Corrected the inspection date and sign-off section.",
        },
    )
    assert second_version.status_code == 201, second_version.text
    assert second_version.json()["version_number"] == 2
    assert second_version.json()["upload_status"] == "pending_upload"

    updated = client.patch(
        f"/api/v1/companies/{company_id}/documents/{document_id}",
        headers=headers,
        json={
            "title": "Camp 1 workshop inspection record",
            "description": "Updated inspection record for the workshop.",
        },
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["title"] == "Camp 1 workshop inspection record"

    null_title_update = client.patch(
        f"/api/v1/companies/{company_id}/documents/{document_id}",
        headers=headers,
        json={"title": None},
    )
    assert null_title_update.status_code == 200, null_title_update.text
    assert null_title_update.json()["title"] == "Camp 1 workshop inspection record"

    classified = client.patch(
        f"/api/v1/companies/{company_id}/documents/{document_id}/confidentiality",
        headers=headers,
        json={
            "confidentiality": "confidential",
            "reason": "The supporting inspection contains commercially sensitive site details.",
        },
    )
    assert classified.status_code == 200, classified.text
    assert classified.json()["confidentiality"] == "confidential"

    detail = client.get(
        f"/api/v1/companies/{company_id}/documents/{document_id}",
        headers=headers,
    )
    assert detail.status_code == 200, detail.text
    assert detail.json()["confidentiality"] == "confidential"

    archived = client.post(
        f"/api/v1/companies/{company_id}/documents/{document_id}/archive",
        headers=headers,
        json={
            "status": "archived",
            "reason": "The inspection record has been superseded by the final signed copy.",
        },
    )
    assert archived.status_code == 200, archived.text
    assert archived.json()["status"] == "archived"

    standalone = client.get(
        f"/api/v1/companies/{company_id}/documents",
        headers=headers,
    )
    assert standalone.status_code == 200, standalone.text
    assert all(item["id"] != document_id for item in standalone.json())


def test_document_detail_requires_access_to_at_least_one_attached_target(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    headers = api_context["headers"]
    suffix = uuid.uuid4().hex[:10].upper()

    project = client.post(
        f"/api/v1/companies/{company_id}/projects",
        headers=headers,
        json={"code": f"DAT-{suffix}", "name": "Document Attachment Scope Test"},
    )
    assert project.status_code == 201, project.text
    project_id = uuid.UUID(project.json()["id"])

    created = client.post(
        f"/api/v1/companies/{company_id}/documents",
        headers=headers,
        json={
            "title": "Project evidence attachment",
            "original_filename": "project-evidence.jpg",
            "change_reason": "Initial evidence metadata record.",
        },
    )
    assert created.status_code == 201, created.text
    document_id = uuid.UUID(created.json()["id"])

    versions = client.get(
        f"/api/v1/companies/{company_id}/documents/{document_id}/versions",
        headers=headers,
    )
    assert versions.status_code == 200, versions.text
    version_id = uuid.UUID(versions.json()[0]["id"])

    with SessionLocal() as db:
        attachment = DocumentAttachment(
            company_id=company_id,
            document_id=document_id,
            document_version_id=version_id,
            target_record_type="project",
            target_record_id=project_id,
            attachment_purpose="project_evidence",
            attached_by_user_id=uuid.UUID(api_context["user_id"]),
        )
        db.add(attachment)
        db.commit()

    visible = client.get(
        f"/api/v1/companies/{company_id}/documents/{document_id}",
        headers=headers,
    )
    assert visible.status_code == 200, visible.text

    with SessionLocal() as db:
        projects_read = db.scalar(
            select(Permission.id).where(Permission.code == "projects.read")
        )
        assert projects_read is not None
        db.execute(
            delete(RolePermission).where(
                RolePermission.role_id == uuid.UUID(api_context["role_id"]),
                RolePermission.permission_id == projects_read,
            )
        )
        db.commit()

    hidden = client.get(
        f"/api/v1/companies/{company_id}/documents/{document_id}",
        headers=headers,
    )
    assert hidden.status_code == 404


def test_document_attachment_api_requires_verified_storage_and_scoped_authority(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    user_id = uuid.UUID(api_context["user_id"])
    headers = api_context["headers"]
    suffix = uuid.uuid4().hex[:10].upper()

    project = client.post(
        f"/api/v1/companies/{company_id}/projects",
        headers=headers,
        json={"code": f"ATT-{suffix}", "name": "Attachment API Test"},
    )
    assert project.status_code == 201, project.text
    project_id = uuid.UUID(project.json()["id"])

    created = client.post(
        f"/api/v1/companies/{company_id}/documents",
        headers=headers,
        json={
            "title": "Workshop inspection photograph",
            "original_filename": "workshop-inspection.jpg",
            "change_reason": "Initial inspection photograph metadata.",
        },
    )
    assert created.status_code == 201, created.text
    document_id = uuid.UUID(created.json()["id"])

    versions = client.get(
        f"/api/v1/companies/{company_id}/documents/{document_id}/versions",
        headers=headers,
    )
    assert versions.status_code == 200, versions.text
    version_id = uuid.UUID(versions.json()[0]["id"])

    pending = client.post(
        f"/api/v1/companies/{company_id}/documents/{document_id}/attachments",
        headers=headers,
        json={
            "document_version_id": str(version_id),
            "target_record_type": "project",
            "target_record_id": str(project_id),
            "attachment_purpose": "project_evidence",
        },
    )
    assert pending.status_code == 409

    now = datetime.now(timezone.utc)
    with SessionLocal() as db:
        version = db.get(DocumentVersion, version_id)
        assert version is not None
        version.mime_type = "image/jpeg"
        version.file_size_bytes = 4096
        version.sha256_checksum = "b" * 64
        version.upload_status = "verified"
        version.uploaded_by_user_id = user_id
        version.uploaded_at = now

        location = DocumentStorageLocation(
            company_id=company_id,
            code=f"ATTACH_{suffix}",
            name="Verified test primary storage",
            storage_type="local",
            provider_code="local_filesystem",
            encryption_status="encrypted",
            health_status="available",
            last_health_check_at=now,
            is_primary=True,
            is_active=True,
            created_by_user_id=user_id,
        )
        db.add(location)
        db.flush()
        db.add(DocumentStorageCopy(
            company_id=company_id,
            document_version_id=version_id,
            storage_location_id=location.id,
            storage_key=f"objects/test/{suffix.lower()}/inspection.jpg",
            copy_role="primary",
            replication_status="verified",
            checksum_verified_at=now,
            last_verified_at=now,
        ))
        db.commit()

    payload = {
        "document_version_id": str(version_id),
        "target_record_type": "project",
        "target_record_id": str(project_id),
        "attachment_purpose": "project_evidence",
    }
    attached = client.post(
        f"/api/v1/companies/{company_id}/documents/{document_id}/attachments",
        headers=headers,
        json=payload,
    )
    assert attached.status_code == 201, attached.text
    attachment = attached.json()
    assert attachment["document_version_id"] == str(version_id)
    assert attachment["target_record_type"] == "project"
    assert attachment["target_record_id"] == str(project_id)
    assert attachment["attachment_purpose"] == "project_evidence"
    assert "attached_by_user_id" not in attachment

    listed = client.get(
        f"/api/v1/companies/{company_id}/documents/{document_id}/attachments",
        headers=headers,
    )
    assert listed.status_code == 200, listed.text
    assert [item["id"] for item in listed.json()] == [attachment["id"]]

    duplicate = client.post(
        f"/api/v1/companies/{company_id}/documents/{document_id}/attachments",
        headers=headers,
        json=payload,
    )
    assert duplicate.status_code == 409

    detached = client.post(
        f"/api/v1/companies/{company_id}/documents/{document_id}/attachments/{attachment['id']}/detach",
        headers=headers,
        json={"reason": "The evidence has been superseded by the signed inspection report."},
    )
    assert detached.status_code == 200, detached.text
    assert detached.json()["id"] == attachment["id"]
    assert detached.json()["detached_at"] is not None

    after_detach = client.get(
        f"/api/v1/companies/{company_id}/documents/{document_id}/attachments",
        headers=headers,
    )
    assert after_detach.status_code == 200, after_detach.text
    assert after_detach.json() == []

    invalid_purpose = client.post(
        f"/api/v1/companies/{company_id}/documents/{document_id}/attachments",
        headers=headers,
        json={
            **payload,
            "attachment_purpose": "arbitrary_user_supplied_text",
        },
    )
    assert invalid_purpose.status_code == 422

    wrong_target_purpose = client.post(
        f"/api/v1/companies/{company_id}/documents/{document_id}/attachments",
        headers=headers,
        json={
            **payload,
            "attachment_purpose": "task_evidence",
        },
    )
    assert wrong_target_purpose.status_code == 422



def test_document_upload_session_chunk_ledger_and_database_state_guards(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    user_id = uuid.UUID(api_context["user_id"])
    now = datetime.now(timezone.utc)

    with SessionLocal() as db:
        document = Document(
            company_id=company_id,
            title="Upload session test document",
            confidentiality="internal",
            created_by_user_id=user_id,
        )
        db.add(document)
        db.flush()
        version = DocumentVersion(
            company_id=company_id,
            document_id=document.id,
            version_number=1,
            original_filename="upload-test.pdf",
            upload_status="pending_upload",
            change_reason="Initial upload session test version.",
            created_by_user_id=user_id,
        )
        db.add(version)
        db.flush()

        session = DocumentUploadSession(
            company_id=company_id,
            document_id=document.id,
            document_version_id=version.id,
            created_by_user_id=user_id,
            expected_size_bytes=10,
            expected_sha256="c" * 64,
            max_chunk_size_bytes=5,
            expires_at=now + timedelta(hours=1),
        )
        db.add(session)
        db.commit()
        db.refresh(session)

        with pytest.raises(DBAPIError):
            with db.begin_nested():
                db.add(DocumentUploadChunk(
                    company_id=company_id,
                    upload_session_id=session.id,
                    chunk_number=0,
                    offset_bytes=0,
                    size_bytes=4,
                    sha256_checksum="f" * 64,
                    storage_key=f"staging/{session.id}/undersized.chunk",
                ))
                db.flush()

        first_chunk = DocumentUploadChunk(
            company_id=company_id,
            upload_session_id=session.id,
            chunk_number=0,
            offset_bytes=0,
            size_bytes=5,
            sha256_checksum="a" * 64,
            storage_key=f"staging/{session.id}/00000000.chunk",
        )
        db.add(first_chunk)
        db.flush()
        session.received_size_bytes = 5
        session.next_chunk_number = 1
        db.commit()

        with pytest.raises(DBAPIError):
            with db.begin_nested():
                first_chunk.storage_deleted_at = now
                db.flush()
        db.refresh(first_chunk)

        with pytest.raises(DBAPIError):
            with db.begin_nested():
                session.status = "assembling"
                db.flush()
        db.refresh(session)
        assert session.status == "open"

        second_chunk = DocumentUploadChunk(
            company_id=company_id,
            upload_session_id=session.id,
            chunk_number=1,
            offset_bytes=5,
            size_bytes=5,
            sha256_checksum="b" * 64,
            storage_key=f"staging/{session.id}/00000001.chunk",
        )
        db.add(second_chunk)
        db.flush()
        session.received_size_bytes = 10
        session.next_chunk_number = 2
        db.commit()

        with pytest.raises(DBAPIError):
            with db.begin_nested():
                db.add(DocumentUploadChunk(
                    company_id=company_id,
                    upload_session_id=session.id,
                    chunk_number=3,
                    offset_bytes=10,
                    size_bytes=1,
                    sha256_checksum="d" * 64,
                    storage_key=f"staging/{session.id}/00000003.chunk",
                ))
                db.flush()

        with pytest.raises(DBAPIError):
            with db.begin_nested():
                session.expected_size_bytes = 11
                db.flush()
        db.refresh(session)
        assert session.expected_size_bytes == 10

        with pytest.raises(DBAPIError):
            with db.begin_nested():
                first_chunk.sha256_checksum = "e" * 64
                db.flush()
        db.refresh(first_chunk)
        assert first_chunk.sha256_checksum == "a" * 64

        with pytest.raises(DBAPIError):
            with db.begin_nested():
                db.delete(first_chunk)
                db.flush()
        db.refresh(first_chunk)

        session.status = "assembling"
        db.commit()
        with pytest.raises(DBAPIError):
            with db.begin_nested():
                session.status = "open"
                db.flush()
        db.refresh(session)
        assert session.status == "assembling"

        session.status = "quarantined"
        session.quarantine_storage_key = (
            f"quarantine/{company_id}/{session.id}/source.blob"
        )
        session.quarantined_at = datetime.now(timezone.utc)
        version.upload_status = "quarantined"
        db.commit()

        with pytest.raises(IntegrityError):
            with db.begin_nested():
                db.add(DocumentUploadSession(
                    company_id=company_id,
                    document_id=document.id,
                    document_version_id=version.id,
                    created_by_user_id=user_id,
                    expected_size_bytes=10,
                    max_chunk_size_bytes=5,
                    expires_at=now + timedelta(hours=1),
                ))
                db.flush()

        with pytest.raises(DBAPIError):
            with db.begin_nested():
                db.add(DocumentUploadChunk(
                    company_id=company_id,
                    upload_session_id=session.id,
                    chunk_number=2,
                    offset_bytes=10,
                    size_bytes=1,
                    sha256_checksum="f" * 64,
                    storage_key=f"staging/{session.id}/00000002.chunk",
                ))
                db.flush()

        with pytest.raises(DBAPIError):
            with db.begin_nested():
                session.quarantine_storage_key = (
                    f"quarantine/{company_id}/{session.id}/replacement.blob"
                )
                db.flush()
        db.refresh(session)
        assert session.status == "quarantined"
        assert session.quarantine_storage_key.endswith("source.blob")

        session.status = "verified"
        db.commit()

        with pytest.raises(DBAPIError):
            with db.begin_nested():
                session.status = "failed"
                db.flush()
        db.refresh(session)
        assert session.status == "verified"

        with pytest.raises(DBAPIError):
            with db.begin_nested():
                db.delete(session)
                db.flush()

        expired_document = Document(
            company_id=company_id,
            title="Expired upload session test document",
            confidentiality="internal",
            created_by_user_id=user_id,
        )
        db.add(expired_document)
        db.flush()
        expired_version = DocumentVersion(
            company_id=company_id,
            document_id=expired_document.id,
            version_number=1,
            original_filename="expired-upload.pdf",
            upload_status="uploading",
            change_reason="Expired upload session test version.",
            created_by_user_id=user_id,
        )
        db.add(expired_version)
        db.flush()
        expired_session = DocumentUploadSession(
            company_id=company_id,
            document_id=expired_document.id,
            document_version_id=expired_version.id,
            created_by_user_id=user_id,
            expected_size_bytes=1,
            max_chunk_size_bytes=1,
            created_at=now - timedelta(hours=2),
            expires_at=now - timedelta(hours=1),
        )
        db.add(expired_session)
        db.commit()
        db.refresh(expired_session)

        with pytest.raises(DBAPIError):
            with db.begin_nested():
                db.add(DocumentUploadChunk(
                    company_id=company_id,
                    upload_session_id=expired_session.id,
                    chunk_number=0,
                    offset_bytes=0,
                    size_bytes=1,
                    sha256_checksum="9" * 64,
                    storage_key=f"staging/{expired_session.id}/00000000.chunk",
                ))
                db.flush()
        db.refresh(expired_session)
        assert expired_session.status == "open"


def _create_document_for_upload_test(api_context, *, filename="upload.bin"):
    company_id = api_context["company"]["id"]
    created = client.post(
        f"/api/v1/companies/{company_id}/documents",
        headers=api_context["headers"],
        json={
            "title": "Resumable upload integration test",
            "original_filename": filename,
            "change_reason": "Create a document for the upload integration test.",
        },
    )
    assert created.status_code == 201, created.text
    versions = client.get(
        f"/api/v1/companies/{company_id}/documents/{created.json()['id']}/versions",
        headers=api_context["headers"],
    )
    assert versions.status_code == 200, versions.text
    return created.json()["id"], versions.json()[0]["id"]


def _start_document_upload(api_context, document_id, version_id, content):
    import hashlib

    company_id = api_context["company"]["id"]
    response = client.post(
        f"/api/v1/companies/{company_id}/documents/{document_id}/versions/{version_id}/upload-session",
        headers=api_context["headers"],
        json={
            "expected_size_bytes": len(content),
            "expected_sha256": hashlib.sha256(content).hexdigest(),
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_document_upload_api_resumes_chunks_and_finalizes_to_quarantine(
    api_context, monkeypatch, tmp_path
):
    import hashlib

    from app.services.document_storage import LocalFilesystemDocumentStorage

    monkeypatch.setattr(
        LocalFilesystemDocumentStorage,
        "from_environment",
        classmethod(lambda cls: cls(tmp_path)),
    )
    company_id = api_context["company"]["id"]
    document_id, version_id = _create_document_for_upload_test(
        api_context, filename="upload.pdf"
    )
    content = (b"%PDF-1.7\nCamp operations evidence\x00" * 200_000) + b"final"
    session = _start_document_upload(
        api_context, document_id, version_id, content
    )
    session_id = session["id"]
    chunk_size = session["max_chunk_size_bytes"]
    first = content[:chunk_size]
    second = content[chunk_size:]

    first_response = client.put(
        f"/api/v1/companies/{company_id}/documents/upload-sessions/{session_id}/chunks/0",
        headers={
            **api_context["headers"],
            "Content-Range": f"bytes 0-{len(first) - 1}/{len(content)}",
            "X-Chunk-SHA256": hashlib.sha256(first).hexdigest(),
        },
        content=first,
    )
    assert first_response.status_code == 200, first_response.text
    assert first_response.json()["received_size_bytes"] == len(first)
    assert first_response.json()["next_chunk_number"] == 1
    assert first_response.json()["duplicate"] is False

    duplicate = client.put(
        f"/api/v1/companies/{company_id}/documents/upload-sessions/{session_id}/chunks/0",
        headers={
            **api_context["headers"],
            "Content-Range": f"bytes 0-{len(first) - 1}/{len(content)}",
            "X-Chunk-SHA256": hashlib.sha256(first).hexdigest(),
        },
        content=first,
    )
    assert duplicate.status_code == 200, duplicate.text
    assert duplicate.json()["duplicate"] is True
    assert duplicate.json()["received_size_bytes"] == len(first)

    second_response = client.put(
        f"/api/v1/companies/{company_id}/documents/upload-sessions/{session_id}/chunks/1",
        headers={
            **api_context["headers"],
            "Content-Range": f"bytes {len(first)}-{len(content) - 1}/{len(content)}",
            "X-Chunk-SHA256": hashlib.sha256(second).hexdigest(),
        },
        content=second,
    )
    assert second_response.status_code == 200, second_response.text
    assert second_response.json()["received_size_bytes"] == len(content)
    assert second_response.json()["next_chunk_number"] == 2

    finalized = client.post(
        f"/api/v1/companies/{company_id}/documents/upload-sessions/{session_id}/finalize",
        headers=api_context["headers"],
    )
    assert finalized.status_code == 200, finalized.text
    assert finalized.json()["status"] == "quarantined"
    assert finalized.json()["received_size_bytes"] == len(content)

    storage = LocalFilesystemDocumentStorage(tmp_path)
    quarantine_key = f"quarantine/{company_id}/{session_id}/source.blob"
    assert storage.verify(
        quarantine_key,
        expected_size_bytes=len(content),
        expected_sha256=hashlib.sha256(content).hexdigest(),
    )
    with storage.open_read(quarantine_key) as stream:
        assert stream.read() == content

    with SessionLocal() as db:
        version = db.get(DocumentVersion, uuid.UUID(version_id))
        assert version.upload_status == "quarantined"
        assert version.file_size_bytes == len(content)
        assert version.sha256_checksum == hashlib.sha256(content).hexdigest()
        assert version.mime_type == "application/pdf"
        assert db.scalar(
            select(func.count(DocumentStorageCopy.id)).where(
                DocumentStorageCopy.company_id == uuid.UUID(company_id),
                DocumentStorageCopy.document_version_id == uuid.UUID(version_id),
            )
        ) == 0
        chunks = db.scalars(
            select(DocumentUploadChunk).where(
                DocumentUploadChunk.upload_session_id == uuid.UUID(session_id)
            )
        ).all()
        assert len(chunks) == 2
        scan_jobs = db.scalars(
            select(DocumentScanJob).where(
                DocumentScanJob.company_id == uuid.UUID(company_id),
                DocumentScanJob.document_version_id == uuid.UUID(version_id),
            )
        ).all()
        assert len(scan_jobs) == 1
        assert scan_jobs[0].status == "queued"
        assert scan_jobs[0].object_size_bytes == len(content)
        assert scan_jobs[0].object_sha256 == hashlib.sha256(content).hexdigest()

        upload_events = db.scalars(
            select(AuditLog).where(
                AuditLog.company_id == uuid.UUID(company_id),
                AuditLog.entity_type == "document_upload_session",
                AuditLog.entity_id == session_id,
                AuditLog.action.in_(
                    (
                        "document.upload_session_created",
                        "document.upload_quarantined",
                    )
                ),
            )
        ).all()
        assert {event.action for event in upload_events} == {
            "document.upload_session_created",
            "document.upload_quarantined",
        }
        quarantine_event = next(
            event for event in upload_events
            if event.action == "document.upload_quarantined"
        )
        assert quarantine_event.details["quarantine_only"] is True
        assert quarantine_event.details["sha256_checksum"] == hashlib.sha256(content).hexdigest()
        assert "content" not in quarantine_event.details
        assert "filename" not in quarantine_event.details

    for chunk_number, chunk_size_bytes in ((0, len(first)), (1, len(second))):
        key = (
            f"staging/{company_id}/{session_id}/{chunk_number:08d}.part"
        )
        with pytest.raises(FileNotFoundError):
            storage.inspect(key)

    retry_finalize = client.post(
        f"/api/v1/companies/{company_id}/documents/upload-sessions/{session_id}/finalize",
        headers=api_context["headers"],
    )
    assert retry_finalize.status_code == 200
    assert retry_finalize.json()["status"] == "quarantined"
    with SessionLocal() as db:
        assert db.scalar(
            select(func.count(DocumentScanJob.id)).where(
                DocumentScanJob.company_id == uuid.UUID(company_id),
                DocumentScanJob.document_version_id == uuid.UUID(version_id),
            )
        ) == 1


def test_document_upload_rejects_bad_chunk_and_full_file_checksums(
    api_context, monkeypatch, tmp_path
):
    import hashlib

    from app.services.document_storage import LocalFilesystemDocumentStorage

    monkeypatch.setattr(
        LocalFilesystemDocumentStorage,
        "from_environment",
        classmethod(lambda cls: cls(tmp_path)),
    )
    company_id = api_context["company"]["id"]
    document_id, version_id = _create_document_for_upload_test(api_context)
    content = b"evidence bytes that are not what the manifest claims"
    created_session = client.post(
        f"/api/v1/companies/{company_id}/documents/{document_id}/versions/{version_id}/upload-session",
        headers=api_context["headers"],
        json={
            "expected_size_bytes": len(content),
            "expected_sha256": "0" * 64,
        },
    )
    assert created_session.status_code == 201, created_session.text
    session_id = created_session.json()["id"]

    bad_chunk = client.put(
        f"/api/v1/companies/{company_id}/documents/upload-sessions/{session_id}/chunks/0",
        headers={
            **api_context["headers"],
            "Content-Range": f"bytes 0-{len(content) - 1}/{len(content)}",
            "X-Chunk-SHA256": "0" * 64,
        },
        content=content,
    )
    assert bad_chunk.status_code == 422

    correct_chunk = client.put(
        f"/api/v1/companies/{company_id}/documents/upload-sessions/{session_id}/chunks/0",
        headers={
            **api_context["headers"],
            "Content-Range": f"bytes 0-{len(content) - 1}/{len(content)}",
            "X-Chunk-SHA256": hashlib.sha256(content).hexdigest(),
        },
        content=content,
    )
    assert correct_chunk.status_code == 200, correct_chunk.text

    finalized = client.post(
        f"/api/v1/companies/{company_id}/documents/upload-sessions/{session_id}/finalize",
        headers=api_context["headers"],
    )
    assert finalized.status_code == 422, finalized.text
    assert "checksum" in finalized.json()["detail"]

    with SessionLocal() as db:
        upload = db.get(DocumentUploadSession, uuid.UUID(session_id))
        version = db.get(DocumentVersion, uuid.UUID(version_id))
        assert upload.status == "failed"
        assert upload.quarantine_storage_key is None
        assert version.upload_status == "failed"

    storage = LocalFilesystemDocumentStorage(tmp_path)
    with pytest.raises(FileNotFoundError):
        storage.inspect(f"quarantine/{company_id}/{session_id}/source.blob")


def test_document_upload_rejects_out_of_order_and_undersized_nonfinal_chunks(
    api_context, monkeypatch, tmp_path
):
    import hashlib

    from app.services.document_storage import LocalFilesystemDocumentStorage

    monkeypatch.setattr(
        LocalFilesystemDocumentStorage,
        "from_environment",
        classmethod(lambda cls: cls(tmp_path)),
    )
    company_id = api_context["company"]["id"]
    document_id, version_id = _create_document_for_upload_test(api_context)
    content = b"x" * (4 * 1024 * 1024 + 10)
    session = _start_document_upload(
        api_context, document_id, version_id, content
    )
    session_id = session["id"]
    small = b"too small for a non-final chunk"
    skipped = client.put(
        f"/api/v1/companies/{company_id}/documents/upload-sessions/{session_id}/chunks/1",
        headers={
            **api_context["headers"],
            "Content-Range": f"bytes 0-{len(small) - 1}/{len(content)}",
            "X-Chunk-SHA256": hashlib.sha256(small).hexdigest(),
        },
        content=small,
    )
    assert skipped.status_code == 422

    partial = client.put(
        f"/api/v1/companies/{company_id}/documents/upload-sessions/{session_id}/chunks/0",
        headers={
            **api_context["headers"],
            "Content-Range": f"bytes 0-{len(small) - 1}/{len(content)}",
            "X-Chunk-SHA256": hashlib.sha256(small).hexdigest(),
        },
        content=small,
    )
    assert partial.status_code == 422

    status = client.get(
        f"/api/v1/companies/{company_id}/documents/upload-sessions/{session_id}",
        headers=api_context["headers"],
    )
    assert status.status_code == 200
    assert status.json()["received_size_bytes"] == 0
    assert status.json()["next_chunk_number"] == 0


def test_document_upload_fails_closed_when_storage_is_not_configured(
    api_context, monkeypatch
):
    import hashlib

    from app.services.document_storage import (
        DocumentStorageUnavailable,
        LocalFilesystemDocumentStorage,
    )

    def unavailable(cls):
        raise DocumentStorageUnavailable("No approved storage root is configured.")

    monkeypatch.setattr(
        LocalFilesystemDocumentStorage,
        "from_environment",
        classmethod(unavailable),
    )
    company_id = api_context["company"]["id"]
    document_id, version_id = _create_document_for_upload_test(api_context)
    content = b"storage unavailable test"
    session = _start_document_upload(
        api_context, document_id, version_id, content
    )

    response = client.put(
        f"/api/v1/companies/{company_id}/documents/upload-sessions/{session['id']}/chunks/0",
        headers={
            **api_context["headers"],
            "Content-Range": f"bytes 0-{len(content) - 1}/{len(content)}",
            "X-Chunk-SHA256": hashlib.sha256(content).hexdigest(),
        },
        content=content,
    )
    assert response.status_code == 503
    assert "not configured" in response.json()["detail"].lower()

    status = client.get(
        f"/api/v1/companies/{company_id}/documents/upload-sessions/{session['id']}",
        headers=api_context["headers"],
    )
    assert status.status_code == 200
    assert status.json()["status"] == "open"
    assert status.json()["received_size_bytes"] == 0


def test_document_upload_rejects_filename_content_mismatch_before_quarantine(
    api_context, monkeypatch, tmp_path
):
    import hashlib

    from app.services.document_storage import LocalFilesystemDocumentStorage

    monkeypatch.setattr(
        LocalFilesystemDocumentStorage,
        "from_environment",
        classmethod(lambda cls: cls(tmp_path)),
    )
    company_id = api_context["company"]["id"]
    document_id, version_id = _create_document_for_upload_test(
        api_context, filename="evidence.pdf"
    )
    content = b"This is plain text, not a PDF document."
    session = _start_document_upload(
        api_context, document_id, version_id, content
    )
    session_id = session["id"]

    uploaded = client.put(
        f"/api/v1/companies/{company_id}/documents/upload-sessions/{session_id}/chunks/0",
        headers={
            **api_context["headers"],
            "Content-Range": f"bytes 0-{len(content) - 1}/{len(content)}",
            "X-Chunk-SHA256": hashlib.sha256(content).hexdigest(),
        },
        content=content,
    )
    assert uploaded.status_code == 200, uploaded.text

    finalized = client.post(
        f"/api/v1/companies/{company_id}/documents/upload-sessions/{session_id}/finalize",
        headers=api_context["headers"],
    )
    assert finalized.status_code == 415, finalized.text
    assert "extension" in finalized.json()["detail"].lower() or "supported" in finalized.json()["detail"].lower()

    with SessionLocal() as db:
        upload = db.get(DocumentUploadSession, uuid.UUID(session_id))
        version = db.get(DocumentVersion, uuid.UUID(version_id))
        assert upload.status == "failed"
        assert upload.quarantine_storage_key is None
        assert version.upload_status == "failed"
        assert version.mime_type is None

    storage = LocalFilesystemDocumentStorage(tmp_path)
    with pytest.raises(FileNotFoundError):
        storage.inspect(f"quarantine/{company_id}/{session_id}/source.blob")


def test_document_upload_cleanup_expires_sessions_and_preserves_quarantine(
    api_context,
):
    from app.services.document_uploads import cleanup_document_upload_storage

    class RecordingStorage:
        def __init__(self, existing):
            self.existing = set(existing)
            self.deleted = []
            self.fail_keys = set()

        def delete(self, storage_key):
            self.deleted.append(storage_key)
            if storage_key in self.fail_keys:
                raise PermissionError(storage_key)
            if storage_key not in self.existing:
                raise FileNotFoundError(storage_key)
            self.existing.remove(storage_key)

    now = datetime.now(timezone.utc)
    company_id = uuid.UUID(api_context["company"]["id"])
    user_id = uuid.UUID(api_context["user_id"])
    session_specs = (
        ("expired-open", "open"),
        ("stale-assembly", "assembling"),
        ("completed-quarantine", "quarantined"),
        ("failed-registered-quarantine", "failed_after_quarantine"),
    )
    created = {}
    existing_objects = set()

    for label, final_status in session_specs:
        document_id, version_id = _create_document_for_upload_test(
            api_context, filename=f"{label}.pdf"
        )
        with SessionLocal() as db:
            version = db.get(DocumentVersion, uuid.UUID(version_id))
            document = db.get(Document, uuid.UUID(document_id))
            session = DocumentUploadSession(
                company_id=company_id,
                document_id=document.id,
                document_version_id=version.id,
                created_by_user_id=user_id,
                status="open",
                expected_size_bytes=10,
                max_chunk_size_bytes=10,
                received_size_bytes=0,
                next_chunk_number=0,
                expires_at=now + timedelta(minutes=5),
                created_at=now,
            )
            db.add(session)
            db.flush()
            chunk_key = f"staging/{company_id}/{session.id}/00000000.chunk"
            chunk = DocumentUploadChunk(
                company_id=company_id,
                upload_session_id=session.id,
                chunk_number=0,
                offset_bytes=0,
                size_bytes=10,
                sha256_checksum="a" * 64,
                storage_key=chunk_key,
            )
            db.add(chunk)
            db.flush()
            session.received_size_bytes = 10
            session.next_chunk_number = 1
            version.upload_status = "uploading"
            db.flush()

            quarantine_key = (
                f"quarantine/{company_id}/{session.id}/source.blob"
            )
            if final_status in {"assembling", "quarantined", "failed_after_quarantine"}:
                session.status = "assembling"
                db.flush()
            if final_status in {"quarantined", "failed_after_quarantine"}:
                session.status = "quarantined"
                session.quarantine_storage_key = quarantine_key
                session.quarantined_at = now
                version.upload_status = "quarantined"
                version.mime_type = "application/pdf"
                version.file_size_bytes = 10
                version.sha256_checksum = "a" * 64
                version.uploaded_at = now
                version.uploaded_by_user_id = user_id
                db.flush()
                existing_objects.add(quarantine_key)
            if final_status == "failed_after_quarantine":
                session.status = "failed"
                version.upload_status = "failed"
                db.flush()
            db.commit()
            created[label] = {
                "session_id": session.id,
                "version_id": version.id,
                "chunk_id": chunk.id,
                "chunk_key": chunk_key,
                "quarantine_key": quarantine_key,
                "final_status": final_status,
            }
            existing_objects.add(chunk_key)

    storage = RecordingStorage(existing_objects)
    retry_chunk_key = created["expired-open"]["chunk_key"]
    storage.fail_keys.add(retry_chunk_key)
    future = now + timedelta(hours=3)
    with SessionLocal() as db:
        result = cleanup_document_upload_storage(
            db,
            storage,
            company_id=company_id,
            now=future,
            batch_size=10,
            assembling_grace=timedelta(hours=1),
        )
        assert result == {
            "expired_count": 1,
            "failed_assembly_count": 1,
            "chunks_deleted": 3,
            "quarantine_cleanup_completed": 3,
            "orphan_quarantine_objects_deleted": 2,
            "storage_errors": 1,
        }
        db.commit()

    assert created["completed-quarantine"]["quarantine_key"] not in storage.deleted
    assert created["failed-registered-quarantine"]["quarantine_key"] not in storage.deleted
    assert created["failed-registered-quarantine"]["quarantine_key"] in storage.existing
    assert created["expired-open"]["quarantine_key"] in storage.deleted
    assert created["stale-assembly"]["quarantine_key"] in storage.deleted
    assert retry_chunk_key in storage.existing

    with SessionLocal() as db:
        for label, expected_status in (
            ("expired-open", "expired"),
            ("stale-assembly", "failed"),
            ("completed-quarantine", "quarantined"),
            ("failed-registered-quarantine", "failed"),
        ):
            item = created[label]
            session = db.get(DocumentUploadSession, item["session_id"])
            version = db.get(DocumentVersion, item["version_id"])
            chunk = db.get(DocumentUploadChunk, item["chunk_id"])
            assert session.status == expected_status
            if label == "expired-open":
                assert chunk.storage_deleted_at is None
            else:
                assert chunk.storage_deleted_at == future
            if expected_status in {"expired", "failed"}:
                assert version.upload_status == "failed"
                assert session.quarantine_cleanup_completed_at == future
            else:
                assert version.upload_status == "quarantined"
                assert session.quarantine_cleanup_completed_at is None

        stale_item = created["stale-assembly"]
        stale_session = db.get(
            DocumentUploadSession, stale_item["session_id"]
        )
        stale_chunk = db.get(
            DocumentUploadChunk, stale_item["chunk_id"]
        )
        with pytest.raises(DBAPIError):
            with db.begin_nested():
                stale_chunk.storage_deleted_at = None
                db.flush()
        db.refresh(stale_chunk)
        with pytest.raises(DBAPIError):
            with db.begin_nested():
                stale_chunk.storage_key = "staging/replacement.chunk"
                db.flush()
        db.refresh(stale_chunk)
        with pytest.raises(DBAPIError):
            with db.begin_nested():
                stale_session.quarantine_cleanup_completed_at = future + timedelta(seconds=1)
                db.flush()
        db.refresh(stale_session)

        quarantined_item = created["completed-quarantine"]
        quarantined_session = db.get(
            DocumentUploadSession, quarantined_item["session_id"]
        )
        with pytest.raises(DBAPIError):
            with db.begin_nested():
                quarantined_session.quarantine_cleanup_completed_at = future
                db.flush()
        db.refresh(quarantined_session)

        cleanup_events = db.scalars(
            select(AuditLog).where(
                AuditLog.company_id == company_id,
                AuditLog.entity_type == "document_upload_session",
                AuditLog.entity_id.in_(
                    [
                        str(created["expired-open"]["session_id"]),
                        str(created["stale-assembly"]["session_id"]),
                    ]
                ),
                AuditLog.action.in_(
                    (
                        "document.upload_session_expired",
                        "document.upload_session_failed",
                    )
                ),
            )
        ).all()
        assert {event.action for event in cleanup_events} == {
            "document.upload_session_expired",
            "document.upload_session_failed",
        }
        assert all(
            event.actor_user_id is None
            and event.details["cleanup_job"] is True
            for event in cleanup_events
        )

    storage.fail_keys.clear()
    with SessionLocal() as db:
        retried = cleanup_document_upload_storage(
            db,
            storage,
            company_id=company_id,
            now=future + timedelta(minutes=1),
            batch_size=10,
        )
        assert retried == {
            "expired_count": 0,
            "failed_assembly_count": 0,
            "chunks_deleted": 1,
            "quarantine_cleanup_completed": 0,
            "orphan_quarantine_objects_deleted": 0,
            "storage_errors": 0,
        }
        db.commit()

    with SessionLocal() as db:
        retry_chunk = db.get(
            DocumentUploadChunk, created["expired-open"]["chunk_id"]
        )
        assert retry_chunk.storage_deleted_at == future + timedelta(minutes=1)

    deleted_before_retry = list(storage.deleted)
    with SessionLocal() as db:
        repeated = cleanup_document_upload_storage(
            db,
            storage,
            company_id=company_id,
            now=future + timedelta(days=1),
            batch_size=10,
        )
        assert repeated == {
            "expired_count": 0,
            "failed_assembly_count": 0,
            "chunks_deleted": 0,
            "quarantine_cleanup_completed": 0,
            "orphan_quarantine_objects_deleted": 0,
            "storage_errors": 0,
        }
        db.commit()
    assert storage.deleted == deleted_before_retry


def _finalize_small_quarantined_upload(api_context, monkeypatch, tmp_path):
    import hashlib

    from app.services.document_storage import LocalFilesystemDocumentStorage

    monkeypatch.setattr(
        LocalFilesystemDocumentStorage,
        "from_environment",
        classmethod(lambda cls: cls(tmp_path)),
    )
    company_id = api_context["company"]["id"]
    document_id, version_id = _create_document_for_upload_test(api_context, filename="upload.pdf")
    content = b"%PDF-1.7\nSmall scan worker test document."
    session = _start_document_upload(
        api_context, document_id, version_id, content
    )
    session_id = session["id"]
    response = client.put(
        f"/api/v1/companies/{company_id}/documents/upload-sessions/{session_id}/chunks/0",
        headers={
            **api_context["headers"],
            "Content-Range": f"bytes 0-{len(content) - 1}/{len(content)}",
            "X-Chunk-SHA256": hashlib.sha256(content).hexdigest(),
        },
        content=content,
    )
    assert response.status_code == 200, response.text
    finalized = client.post(
        f"/api/v1/companies/{company_id}/documents/upload-sessions/{session_id}/finalize",
        headers=api_context["headers"],
    )
    assert finalized.status_code == 200, finalized.text
    return company_id, document_id, version_id, session_id, content


def test_document_scan_worker_clean_result_keeps_document_quarantined(
    api_context, monkeypatch, tmp_path
):
    import hashlib

    from app.services.document_scan_jobs import run_one_document_scan
    from app.services.document_scanning import MalwareScanResult, MalwareScanVerdict
    from app.services.document_storage import LocalFilesystemDocumentStorage

    company_id, document_id, version_id, session_id, content = (
        _finalize_small_quarantined_upload(api_context, monkeypatch, tmp_path)
    )

    class CleanScanner:
        def scan(self, chunks):
            assert b"".join(chunks) == content
            return MalwareScanResult(
                verdict=MalwareScanVerdict.CLEAN,
                scanner_name="clamav",
                engine_version="1.4.2",
                signature_version="28123/Dec 03 2026",
                signature_database_built_at=datetime.now(timezone.utc),
            )

    with SessionLocal() as db:
        assert run_one_document_scan(
            db, LocalFilesystemDocumentStorage(tmp_path), CleanScanner(),
            company_id=uuid.UUID(company_id),
            document_version_id=uuid.UUID(version_id),
        ) is True
        job = db.scalar(
            select(DocumentScanJob).where(
                DocumentScanJob.company_id == uuid.UUID(company_id),
                DocumentScanJob.document_version_id == uuid.UUID(version_id),
            )
        )
        assert job.status == "clean"
        assert job.attempt_count == 1
        attempt = db.scalar(
            select(DocumentScanAttempt).where(
                DocumentScanAttempt.scan_job_id == job.id
            )
        )
        assert attempt.verdict == "clean"
        assert attempt.signature_database_built_at is not None
        assert attempt.scanner_policy_version == "clamav-signature-freshness-v1"
        assert attempt.object_sha256 == hashlib.sha256(content).hexdigest()
        version = db.get(DocumentVersion, uuid.UUID(version_id))
        session = db.get(DocumentUploadSession, uuid.UUID(session_id))
        assert version.upload_status == "quarantined"
        assert session.status == "quarantined"
        assert db.scalar(
            select(func.count(DocumentStorageCopy.id)).where(
                DocumentStorageCopy.company_id == uuid.UUID(company_id),
                DocumentStorageCopy.document_version_id == uuid.UUID(version_id),
            )
        ) == 0


def test_document_scan_worker_retries_scanner_unavailability(
    api_context, monkeypatch, tmp_path
):
    from app.services.document_scan_jobs import run_one_document_scan
    from app.services.document_scanning import MalwareScannerUnavailable
    from app.services.document_storage import LocalFilesystemDocumentStorage

    company_id, _, version_id, _, _ = _finalize_small_quarantined_upload(
        api_context, monkeypatch, tmp_path
    )

    class UnavailableScanner:
        def scan(self, chunks):
            raise MalwareScannerUnavailable("scanner unavailable")

    with SessionLocal() as db:
        assert run_one_document_scan(
            db, LocalFilesystemDocumentStorage(tmp_path), UnavailableScanner(),
            company_id=uuid.UUID(company_id),
            document_version_id=uuid.UUID(version_id),
        ) is True
        job = db.scalar(
            select(DocumentScanJob).where(
                DocumentScanJob.company_id == uuid.UUID(company_id),
                DocumentScanJob.document_version_id == uuid.UUID(version_id),
            )
        )
        attempt = db.scalar(
            select(DocumentScanAttempt).where(
                DocumentScanAttempt.scan_job_id == job.id
            )
        )
        assert job.status == "queued"
        assert job.attempt_count == 1
        assert job.last_error_code == "scanner_unavailable"
        assert attempt.verdict == "unavailable"
        assert attempt.completed_at >= attempt.started_at


def test_document_scan_claim_reaps_expired_lease_at_attempt_limit(
    api_context, monkeypatch, tmp_path
):
    from app.services.document_scan_jobs import claim_document_scan_job
    from app.services.document_storage import LocalFilesystemDocumentStorage

    company_id, _, version_id, _, _ = _finalize_small_quarantined_upload(
        api_context, monkeypatch, tmp_path
    )
    now = datetime.now(timezone.utc)

    with SessionLocal() as db:
        job = db.scalar(
            select(DocumentScanJob).where(
                DocumentScanJob.company_id == uuid.UUID(company_id),
                DocumentScanJob.document_version_id == uuid.UUID(version_id),
            )
        )
        job.status = "leased"
        job.attempt_count = job.max_attempts
        job.lease_token = uuid.uuid4()
        job.lease_expires_at = now - timedelta(seconds=1)
        job.leased_at = now - timedelta(minutes=20)
        db.commit()

        assert claim_document_scan_job(
            db, now=now, company_id=uuid.UUID(company_id)
        ) is None
        db.commit()
        db.refresh(job)
        assert job.status == "failed"
        assert job.lease_token is None
        assert job.lease_expires_at is None
        assert job.last_error_code == "worker_lease_expired_attempts_exhausted"


def test_document_scan_attempt_rows_are_immutable(
    api_context, monkeypatch, tmp_path
):
    from sqlalchemy.exc import DBAPIError

    from app.services.document_scan_jobs import run_one_document_scan
    from app.services.document_scanning import MalwareScanResult, MalwareScanVerdict
    from app.services.document_storage import LocalFilesystemDocumentStorage

    company_id, _, version_id, _, _ = _finalize_small_quarantined_upload(
        api_context, monkeypatch, tmp_path
    )

    class CleanScanner:
        def scan(self, chunks):
            for _ in chunks:
                pass
            return MalwareScanResult(
                verdict=MalwareScanVerdict.CLEAN,
                scanner_name="clamav",
                engine_version="1.4.2",
                signature_version="28123/Dec 03 2026",
            )

    with SessionLocal() as db:
        run_one_document_scan(
            db, LocalFilesystemDocumentStorage(tmp_path), CleanScanner(),
            company_id=uuid.UUID(company_id),
            document_version_id=uuid.UUID(version_id),
        )
        attempt = db.scalar(
            select(DocumentScanAttempt).where(
                DocumentScanAttempt.company_id == uuid.UUID(company_id),
                DocumentScanAttempt.scan_job_id.in_(
                    select(DocumentScanJob.id).where(
                        DocumentScanJob.document_version_id == uuid.UUID(version_id)
                    )
                ),
            )
        )
        assert attempt is not None
        with pytest.raises(DBAPIError):
            with db.begin_nested():
                attempt.verdict = "infected"
                db.flush()
        db.rollback()
        with pytest.raises(DBAPIError):
            with db.begin_nested():
                db.delete(attempt)
                db.flush()
        db.rollback()


def test_document_scan_worker_infected_result_never_promotes_or_deletes_quarantine(
    api_context, monkeypatch, tmp_path
):
    from app.services.document_scan_jobs import run_one_document_scan
    from app.services.document_scanning import MalwareScanResult, MalwareScanVerdict
    from app.services.document_storage import LocalFilesystemDocumentStorage

    company_id, _, version_id, session_id, _ = _finalize_small_quarantined_upload(
        api_context, monkeypatch, tmp_path
    )

    class InfectedScanner:
        def scan(self, chunks):
            for _ in chunks:
                pass
            return MalwareScanResult(
                verdict=MalwareScanVerdict.INFECTED,
                scanner_name="clamav",
                engine_version="1.4.2",
                signature_version="28123/Dec 03 2026",
                signature_name="Eicar-Test-Signature",
            )

    with SessionLocal() as db:
        assert run_one_document_scan(
            db, LocalFilesystemDocumentStorage(tmp_path), InfectedScanner(),
            company_id=uuid.UUID(company_id),
            document_version_id=uuid.UUID(version_id),
        ) is True
        job = db.scalar(
            select(DocumentScanJob).where(
                DocumentScanJob.company_id == uuid.UUID(company_id),
                DocumentScanJob.document_version_id == uuid.UUID(version_id),
            )
        )
        attempt = db.scalar(
            select(DocumentScanAttempt).where(
                DocumentScanAttempt.scan_job_id == job.id
            )
        )
        version = db.get(DocumentVersion, uuid.UUID(version_id))
        session = db.get(DocumentUploadSession, uuid.UUID(session_id))
        assert job.status == "infected"
        assert attempt.verdict == "infected"
        assert attempt.threat_identifier == "Eicar-Test-Signature"
        assert version.upload_status == "quarantined"
        assert session.status == "quarantined"
        assert db.scalar(
            select(func.count(DocumentStorageCopy.id)).where(
                DocumentStorageCopy.company_id == uuid.UUID(company_id),
                DocumentStorageCopy.document_version_id == uuid.UUID(version_id),
            )
        ) == 0
        assert LocalFilesystemDocumentStorage(tmp_path).verify(
            session.quarantine_storage_key,
            expected_size_bytes=job.object_size_bytes,
            expected_sha256=job.object_sha256,
        )


def test_document_scan_worker_rejects_quarantine_integrity_mismatch(
    api_context, monkeypatch, tmp_path
):
    from app.services.document_scan_jobs import run_one_document_scan

    company_id, _, version_id, _, _ = _finalize_small_quarantined_upload(
        api_context, monkeypatch, tmp_path
    )

    class MismatchProvider:
        def verify(self, storage_key, *, expected_size_bytes, expected_sha256):
            return False

    class MustNotScan:
        def scan(self, chunks):
            raise AssertionError("Scanner must not receive an unverified object.")

    with SessionLocal() as db:
        assert run_one_document_scan(
            db, MismatchProvider(), MustNotScan(),
            company_id=uuid.UUID(company_id),
            document_version_id=uuid.UUID(version_id),
        ) is True
        job = db.scalar(
            select(DocumentScanJob).where(
                DocumentScanJob.company_id == uuid.UUID(company_id),
                DocumentScanJob.document_version_id == uuid.UUID(version_id),
            )
        )
        attempt = db.scalar(
            select(DocumentScanAttempt).where(
                DocumentScanAttempt.scan_job_id == job.id
            )
        )
        assert job.status == "failed"
        assert job.last_error_code == "quarantine_integrity_mismatch"
        assert attempt.verdict == "error"
        assert attempt.scanner_name == "storage"


def test_document_scan_worker_hashes_the_exact_stream_consumed_by_scanner(
    api_context, monkeypatch, tmp_path
):
    import hashlib
    import io

    from app.services.document_scan_jobs import run_one_document_scan
    from app.services.document_scanning import MalwareScanResult, MalwareScanVerdict

    company_id, _, version_id, _, content = _finalize_small_quarantined_upload(
        api_context, monkeypatch, tmp_path
    )

    class ChangedAfterPrecheckProvider:
        def verify(self, storage_key, *, expected_size_bytes, expected_sha256):
            return True

        def open_read(self, storage_key):
            # Simulate a storage object changing after the independent precheck.
            return io.BytesIO(b"X" + content[1:])

    class CleanScanner:
        def scan(self, chunks):
            self.received = bytearray()
            for chunk in chunks:
                self.received.extend(chunk)
            return MalwareScanResult(
                verdict=MalwareScanVerdict.CLEAN,
                scanner_name="clamav",
                engine_version="1.4.2",
                signature_version="28123/Dec 03 2026",
            )

    scanner = CleanScanner()
    with SessionLocal() as db:
        assert run_one_document_scan(
            db, ChangedAfterPrecheckProvider(), scanner,
            company_id=uuid.UUID(company_id),
            document_version_id=uuid.UUID(version_id),
        ) is True
        job = db.scalar(
            select(DocumentScanJob).where(
                DocumentScanJob.company_id == uuid.UUID(company_id),
                DocumentScanJob.document_version_id == uuid.UUID(version_id),
            )
        )
        attempt = db.scalar(
            select(DocumentScanAttempt).where(
                DocumentScanAttempt.scan_job_id == job.id
            )
        )
        assert bytes(scanner.received) == b"X" + content[1:]
        assert job.status == "failed"
        assert job.last_error_code == "quarantine_integrity_mismatch"
        assert attempt.verdict == "error"
        assert attempt.scanner_name == "storage"
        assert attempt.object_sha256 == hashlib.sha256(content).hexdigest()


def _prepare_document_promotion_candidate(
    api_context,
    monkeypatch,
    tmp_path,
    *,
    signature_age=timedelta(minutes=5),
    scan_age: timedelta | None = None,
    scanner_policy_version: str | None = None,
):
    from app.services.document_scan_jobs import run_one_document_scan
    from app.services.document_scanning import MalwareScanResult, MalwareScanVerdict
    from app.services.document_storage import LocalFilesystemDocumentStorage

    company_id, document_id, version_id, session_id, content = (
        _finalize_small_quarantined_upload(api_context, monkeypatch, tmp_path)
    )
    signature_built_at = datetime.now(timezone.utc) - signature_age

    class CleanScanner:
        def scan(self, chunks):
            for _ in chunks:
                pass
            return MalwareScanResult(
                verdict=MalwareScanVerdict.CLEAN,
                scanner_name="clamav",
                engine_version="1.4.2",
                signature_version="28123/loaded-db",
                signature_database_built_at=signature_built_at,
            )

    provider = LocalFilesystemDocumentStorage(tmp_path)
    with SessionLocal() as db:
        assert run_one_document_scan(
            db, provider, CleanScanner(), company_id=uuid.UUID(company_id),
            document_version_id=uuid.UUID(version_id),
        ) is True
        target_scan_job = db.scalar(
            select(DocumentScanJob).where(
                DocumentScanJob.company_id == uuid.UUID(company_id),
                DocumentScanJob.document_version_id == uuid.UUID(version_id),
            )
        )
        assert target_scan_job is not None
        assert target_scan_job.status == "clean"
        if scan_age is not None:
            attempt = db.scalar(
                select(DocumentScanAttempt).where(
                    DocumentScanAttempt.company_id == uuid.UUID(company_id),
                    DocumentScanAttempt.scan_job_id == target_scan_job.id,
                )
            )
            completed_at = datetime.now(timezone.utc) - scan_age
            started_at = completed_at - timedelta(minutes=1)
            signature_built_at = started_at - timedelta(hours=1)
            db.execute(text("ALTER TABLE document_scan_attempts DISABLE TRIGGER USER"))
            db.execute(
                text(
                    "UPDATE document_scan_attempts "
                    "SET started_at = :started_at, completed_at = :completed_at, "
                    "signature_database_built_at = :signature_built_at "
                    "WHERE id = :attempt_id"
                ),
                {
                    "started_at": started_at,
                    "completed_at": completed_at,
                    "signature_built_at": signature_built_at,
                    "attempt_id": attempt.id,
                },
            )
            db.execute(text("ALTER TABLE document_scan_attempts ENABLE TRIGGER USER"))
        if scanner_policy_version is not None:
            attempt = db.scalar(
                select(DocumentScanAttempt).where(
                    DocumentScanAttempt.company_id == uuid.UUID(company_id),
                    DocumentScanAttempt.scan_job_id == target_scan_job.id,
                )
            )
            db.execute(text("ALTER TABLE document_scan_attempts DISABLE TRIGGER USER"))
            db.execute(
                text(
                    "UPDATE document_scan_attempts "
                    "SET scanner_policy_version = :policy_version WHERE id = :attempt_id"
                ),
                {"policy_version": scanner_policy_version, "attempt_id": attempt.id},
            )
            db.execute(text("ALTER TABLE document_scan_attempts ENABLE TRIGGER USER"))
        document = db.get(Document, uuid.UUID(document_id))
        location = DocumentStorageLocation(
            company_id=uuid.UUID(company_id),
            code="PROMOTION_PRIMARY",
            name="Promotion test primary",
            storage_type="local",
            provider_code="local_filesystem",
            encryption_status="encrypted",
            health_status="available",
            last_health_check_at=datetime.now(timezone.utc),
            is_primary=True,
            is_active=True,
            created_by_user_id=document.created_by_user_id,
        )
        db.add(location)
        db.commit()
        location_id = location.id

    return (
        company_id,
        document_id,
        version_id,
        session_id,
        content,
        location_id,
        provider,
    )


class _TestPromotionReadiness:
    def assert_ready(self, db, location, provider, *, now):
        assert location.is_primary is True
        assert location.is_active is True
        assert location.encryption_status == "encrypted"


def test_document_promotion_verifies_primary_copy_before_state_transition(
    api_context, monkeypatch, tmp_path
):
    from app.services.document_promotion_jobs import run_one_document_promotion

    (
        company_id,
        _,
        version_id,
        session_id,
        content,
        location_id,
        provider,
    ) = _prepare_document_promotion_candidate(
        api_context, monkeypatch, tmp_path
    )

    with SessionLocal() as db:
        from app.services.document_promotion_jobs import enqueue_ready_document_promotions
        assert enqueue_ready_document_promotions(db) == 1
        db.commit()
        assert enqueue_ready_document_promotions(db) == 0
        db.commit()
        assert run_one_document_promotion(
            db, provider, _TestPromotionReadiness()
        ) is True
        promotion = db.scalar(
            select(DocumentPromotionJob).where(
                DocumentPromotionJob.company_id == uuid.UUID(company_id),
                DocumentPromotionJob.document_version_id == uuid.UUID(version_id),
            )
        )
        version = db.get(DocumentVersion, uuid.UUID(version_id))
        session = db.get(DocumentUploadSession, uuid.UUID(session_id))
        copy = db.scalar(
            select(DocumentStorageCopy).where(
                DocumentStorageCopy.company_id == uuid.UUID(company_id),
                DocumentStorageCopy.document_version_id == uuid.UUID(version_id),
                DocumentStorageCopy.copy_role == "primary",
            )
        )

        assert promotion.status == "promoted"
        assert promotion.promoted_at is not None
        assert version.upload_status == "verified"
        assert session.status == "verified"
        assert copy is not None
        assert copy.storage_location_id == location_id
        assert copy.replication_status == "verified"
        assert copy.checksum_verified_at is not None
        assert copy.last_verified_at is not None
        assert provider.verify(
            copy.storage_key,
            expected_size_bytes=len(content),
            expected_sha256=hashlib.sha256(content).hexdigest(),
        )
        assert run_one_document_promotion(
            db, provider, _TestPromotionReadiness()
        ) is False
        assert db.scalar(
            select(func.count(DocumentStorageCopy.id)).where(
                DocumentStorageCopy.company_id == uuid.UUID(company_id),
                DocumentStorageCopy.document_version_id == uuid.UUID(version_id),
                DocumentStorageCopy.copy_role == "primary",
            )
        ) == 1


def test_document_promotion_stale_signature_creates_new_scan_generation(
    api_context, monkeypatch, tmp_path
):
    from app.services.document_promotion_jobs import run_one_document_promotion
    from app.services.document_scan_jobs import enqueue_document_rescan

    (
        company_id,
        _,
        version_id,
        session_id,
        _,
        _,
        provider,
    ) = _prepare_document_promotion_candidate(
        api_context,
        monkeypatch,
        tmp_path,
        signature_age=timedelta(hours=49),
    )

    with SessionLocal() as db:
        result = run_one_document_promotion(
            db, provider, _TestPromotionReadiness()
        )
        assert result is True

        promotion = db.scalar(
            select(DocumentPromotionJob).where(
                DocumentPromotionJob.company_id == uuid.UUID(company_id),
                DocumentPromotionJob.document_version_id == uuid.UUID(version_id),
            )
        )
        version = db.get(DocumentVersion, uuid.UUID(version_id))
        session = db.get(DocumentUploadSession, uuid.UUID(session_id))
        scan_jobs = db.scalars(
            select(DocumentScanJob)
            .where(
                DocumentScanJob.company_id == uuid.UUID(company_id),
                DocumentScanJob.document_version_id == uuid.UUID(version_id),
            )
            .order_by(DocumentScanJob.scan_generation)
        ).all()

        assert promotion.status == "failed"
        assert promotion.last_error_code == "scan_evidence_stale"
        assert version.upload_status == "quarantined"
        assert session.status == "quarantined"
        assert len(scan_jobs) == 2
        assert scan_jobs[0].scan_generation == 1
        assert scan_jobs[0].status == "clean"
        assert scan_jobs[1].scan_generation == 2
        assert scan_jobs[1].status == "queued"

        repeated = enqueue_document_rescan(db, scan_jobs[0])
        assert repeated.id == scan_jobs[1].id
        assert db.scalar(
            select(func.count(DocumentScanJob.id)).where(
                DocumentScanJob.company_id == uuid.UUID(company_id),
                DocumentScanJob.document_version_id == uuid.UUID(version_id),
            )
        ) == 2

        from app.services.document_scan_jobs import run_one_document_scan
        from app.services.document_scanning import MalwareScanResult, MalwareScanVerdict

        class FreshScanner:
            def scan(self, chunks):
                for _ in chunks:
                    pass
                return MalwareScanResult(
                    verdict=MalwareScanVerdict.CLEAN,
                    scanner_name="clamav",
                    engine_version="1.4.2",
                    signature_version="28124/current-db",
                    signature_database_built_at=datetime.now(timezone.utc) - timedelta(minutes=5),
                )

        assert run_one_document_scan(
            db, provider, FreshScanner(), company_id=uuid.UUID(company_id),
            document_version_id=uuid.UUID(version_id),
        ) is True
        assert run_one_document_promotion(
            db, provider, _TestPromotionReadiness()
        ) is True

        promotion_jobs = db.scalars(
            select(DocumentPromotionJob)
            .where(
                DocumentPromotionJob.company_id == uuid.UUID(company_id),
                DocumentPromotionJob.document_version_id == uuid.UUID(version_id),
            )
            .order_by(DocumentPromotionJob.created_at)
        ).all()
        version = db.get(DocumentVersion, uuid.UUID(version_id))
        session = db.get(DocumentUploadSession, uuid.UUID(session_id))
        assert len(promotion_jobs) == 2
        assert promotion_jobs[0].status == "failed"
        assert promotion_jobs[1].status == "promoted"
        assert promotion_jobs[0].destination_storage_key == promotion_jobs[1].destination_storage_key
        assert version.upload_status == "verified"
        assert session.status == "verified"


def test_document_promotion_never_overwrites_mismatched_destination(
    api_context, monkeypatch, tmp_path
):
    from app.services.document_promotion_jobs import (
        destination_key_for,
        run_one_document_promotion,
    )

    (
        company_id,
        _,
        version_id,
        session_id,
        content,
        _,
        provider,
    ) = _prepare_document_promotion_candidate(
        api_context, monkeypatch, tmp_path
    )
    digest = hashlib.sha256(content).hexdigest()
    destination_key = destination_key_for(
        uuid.UUID(company_id), uuid.UUID(version_id), digest
    )
    provider.write_atomic(
        destination_key,
        (b"tampered destination",),
        max_bytes=100,
    )

    with SessionLocal() as db:
        assert run_one_document_promotion(
            db, provider, _TestPromotionReadiness()
        ) is True
        promotion = db.scalar(
            select(DocumentPromotionJob).where(
                DocumentPromotionJob.company_id == uuid.UUID(company_id),
                DocumentPromotionJob.document_version_id == uuid.UUID(version_id),
            )
        )
        version = db.get(DocumentVersion, uuid.UUID(version_id))
        session = db.get(DocumentUploadSession, uuid.UUID(session_id))

        assert promotion.status == "failed"
        assert promotion.last_error_code == "promotion_integrity_mismatch"
        assert version.upload_status == "quarantined"
        assert session.status == "quarantined"
        assert provider.verify(
            destination_key,
            expected_size_bytes=len(b"tampered destination"),
            expected_sha256=hashlib.sha256(b"tampered destination").hexdigest(),
        )


def test_document_promotion_retries_when_backup_readiness_is_unavailable(
    api_context, monkeypatch, tmp_path
):
    from app.services.document_promotion_jobs import (
        PromotionPrerequisiteUnavailable,
        run_one_document_promotion,
    )

    (
        company_id,
        _,
        version_id,
        session_id,
        _,
        _,
        provider,
    ) = _prepare_document_promotion_candidate(
        api_context, monkeypatch, tmp_path
    )

    class BackupNotReady:
        def assert_ready(self, db, location, provider, *, now):
            raise PromotionPrerequisiteUnavailable("Independent backup is not verified.")

    with SessionLocal() as db:
        assert run_one_document_promotion(db, provider, BackupNotReady()) is True
        promotion = db.scalar(
            select(DocumentPromotionJob).where(
                DocumentPromotionJob.company_id == uuid.UUID(company_id),
                DocumentPromotionJob.document_version_id == uuid.UUID(version_id),
            )
        )
        version = db.get(DocumentVersion, uuid.UUID(version_id))
        session = db.get(DocumentUploadSession, uuid.UUID(session_id))

        assert promotion.status == "queued"
        assert promotion.last_error_code == "promotion_prerequisite_unavailable"
        assert promotion.available_at > datetime.now(timezone.utc)
        assert version.upload_status == "quarantined"
        assert session.status == "quarantined"
        assert db.scalar(
            select(func.count(DocumentStorageCopy.id)).where(
                DocumentStorageCopy.company_id == uuid.UUID(company_id),
                DocumentStorageCopy.document_version_id == uuid.UUID(version_id),
            )
        ) == 0



def test_document_promotion_stale_clean_scan_creates_new_scan_generation(
    api_context, monkeypatch, tmp_path
):
    from app.services.document_promotion_jobs import run_one_document_promotion

    (
        company_id,
        _,
        version_id,
        session_id,
        _,
        _,
        provider,
    ) = _prepare_document_promotion_candidate(
        api_context,
        monkeypatch,
        tmp_path,
        scan_age=timedelta(hours=25),
    )

    with SessionLocal() as db:
        assert run_one_document_promotion(
            db, provider, _TestPromotionReadiness()
        ) is True
        promotion = db.scalar(
            select(DocumentPromotionJob).where(
                DocumentPromotionJob.company_id == uuid.UUID(company_id),
                DocumentPromotionJob.document_version_id == uuid.UUID(version_id),
            )
        )
        version = db.get(DocumentVersion, uuid.UUID(version_id))
        session = db.get(DocumentUploadSession, uuid.UUID(session_id))
        generations = db.scalars(
            select(DocumentScanJob)
            .where(
                DocumentScanJob.company_id == uuid.UUID(company_id),
                DocumentScanJob.document_version_id == uuid.UUID(version_id),
            )
            .order_by(DocumentScanJob.scan_generation)
        ).all()

        assert promotion.status == "failed"
        assert promotion.last_error_code == "scan_evidence_stale"
        assert version.upload_status == "quarantined"
        assert session.status == "quarantined"
        assert [job.scan_generation for job in generations] == [1, 2]
        assert generations[1].status == "queued"


def test_document_promotion_reconciles_destination_after_precommit_failure(
    api_context, monkeypatch, tmp_path
):
    from app.services.document_promotion_jobs import (
        PromotionPrerequisiteUnavailable,
        run_one_document_promotion,
    )

    (
        company_id,
        _,
        version_id,
        session_id,
        content,
        location_id,
        provider,
    ) = _prepare_document_promotion_candidate(
        api_context, monkeypatch, tmp_path
    )

    class FailAfterDestinationWrite:
        calls = 0

        def assert_ready(self, db, location, provider, *, now):
            self.calls += 1
            assert location.is_primary is True
            if self.calls == 2:
                raise PromotionPrerequisiteUnavailable(
                    "Simulated worker loss after the destination write."
                )

    failing_readiness = FailAfterDestinationWrite()
    with SessionLocal() as db:
        assert run_one_document_promotion(
            db, provider, failing_readiness
        ) is True
        promotion = db.scalar(
            select(DocumentPromotionJob).where(
                DocumentPromotionJob.company_id == uuid.UUID(company_id),
                DocumentPromotionJob.document_version_id == uuid.UUID(version_id),
            )
        )
        assert promotion.status == "queued"
        destination_key = promotion.destination_storage_key
        assert provider.verify(
            destination_key,
            expected_size_bytes=len(content),
            expected_sha256=hashlib.sha256(content).hexdigest(),
        )
        promotion.available_at = datetime.now(timezone.utc) - timedelta(seconds=1)
        db.commit()

    with SessionLocal() as db:
        assert run_one_document_promotion(
            db, provider, _TestPromotionReadiness()
        ) is True
        promotion = db.scalar(
            select(DocumentPromotionJob).where(
                DocumentPromotionJob.company_id == uuid.UUID(company_id),
                DocumentPromotionJob.document_version_id == uuid.UUID(version_id),
            )
        )
        version = db.get(DocumentVersion, uuid.UUID(version_id))
        session = db.get(DocumentUploadSession, uuid.UUID(session_id))
        copy = db.scalar(
            select(DocumentStorageCopy).where(
                DocumentStorageCopy.company_id == uuid.UUID(company_id),
                DocumentStorageCopy.document_version_id == uuid.UUID(version_id),
                DocumentStorageCopy.copy_role == "primary",
            )
        )

        assert promotion.status == "promoted"
        assert promotion.destination_storage_key == destination_key
        assert version.upload_status == "verified"
        assert session.status == "verified"
        assert copy is not None
        assert copy.storage_location_id == location_id
        assert provider.verify(
            destination_key,
            expected_size_bytes=len(content),
            expected_sha256=hashlib.sha256(content).hexdigest(),
        )



def test_document_promotion_lease_is_exclusive_and_stale_claim_cannot_complete(
    api_context, monkeypatch, tmp_path
):
    from app.services.document_promotion_jobs import (
        _record_failure,
        claim_document_promotion_job,
        enqueue_ready_document_promotions,
    )

    (
        company_id,
        _,
        version_id,
        _,
        _,
        _,
        _,
    ) = _prepare_document_promotion_candidate(
        api_context, monkeypatch, tmp_path
    )

    now = datetime.now(timezone.utc)
    with SessionLocal() as first, SessionLocal() as second:
        assert enqueue_ready_document_promotions(first, now=now) == 1
        first.commit()

        first_claim = claim_document_promotion_job(
            first, now=now, lease_seconds=60
        )
        assert first_claim is not None

        # A second worker must skip the locked/live lease rather than claim it.
        second_claim = claim_document_promotion_job(
            second, now=now, lease_seconds=60
        )
        assert second_claim is None
        second.rollback()
        first.commit()

        # Once the lease has expired, another worker may claim with a new token.
        recovery_time = now + timedelta(seconds=61)
        recovered_claim = claim_document_promotion_job(
            second, now=recovery_time, lease_seconds=60
        )
        assert recovered_claim is not None
        assert recovered_claim.lease_token != first_claim.lease_token
        assert recovered_claim.attempt_number == 2
        second.commit()

        # The old lease holder cannot fail or complete the newer lease.
        assert _record_failure(
            second,
            first_claim,
            error_code="stale_worker_test",
            retryable=False,
            now=recovery_time,
        ) is False
        job = second.scalar(
            select(DocumentPromotionJob).where(
                DocumentPromotionJob.company_id == uuid.UUID(company_id),
                DocumentPromotionJob.document_version_id == uuid.UUID(version_id),
            )
        )
        assert job.status == "leased"
        assert job.lease_token == recovered_claim.lease_token
        assert job.attempt_count == 2



def test_document_promotion_legacy_scanner_policy_requires_rescan(
    api_context, monkeypatch, tmp_path
):
    from app.services.document_promotion_jobs import run_one_document_promotion

    (
        company_id,
        _,
        version_id,
        _,
        _,
        _,
        provider,
    ) = _prepare_document_promotion_candidate(
        api_context,
        monkeypatch,
        tmp_path,
        scanner_policy_version="legacy-policy-v0",
    )

    with SessionLocal() as db:
        assert run_one_document_promotion(
            db, provider, _TestPromotionReadiness()
        ) is True
        promotion = db.scalar(
            select(DocumentPromotionJob).where(
                DocumentPromotionJob.company_id == uuid.UUID(company_id),
                DocumentPromotionJob.document_version_id == uuid.UUID(version_id),
            )
        )
        generations = db.scalars(
            select(DocumentScanJob)
            .where(
                DocumentScanJob.company_id == uuid.UUID(company_id),
                DocumentScanJob.document_version_id == uuid.UUID(version_id),
            )
            .order_by(DocumentScanJob.scan_generation)
        ).all()
        assert promotion.status == "failed"
        assert promotion.last_error_code == "scan_evidence_stale"
        assert [job.scan_generation for job in generations] == [1, 2]
        assert generations[1].status == "queued"



def test_document_promotion_rescans_when_attempt_policy_is_not_current(
    api_context, monkeypatch, tmp_path
):
    from app.services.document_promotion_jobs import run_one_document_promotion

    (
        company_id,
        _,
        version_id,
        session_id,
        _,
        _,
        provider,
    ) = _prepare_document_promotion_candidate(
        api_context, monkeypatch, tmp_path
    )

    with SessionLocal() as db:
        attempt = db.scalar(
            select(DocumentScanAttempt).where(
                DocumentScanAttempt.company_id == uuid.UUID(company_id),
                DocumentScanAttempt.scan_job_id.in_(
                    select(DocumentScanJob.id).where(
                        DocumentScanJob.company_id == uuid.UUID(company_id),
                        DocumentScanJob.document_version_id == uuid.UUID(version_id),
                    )
                ),
            )
        )
        assert attempt is not None
        db.execute(text("ALTER TABLE document_scan_attempts DISABLE TRIGGER USER"))
        db.execute(
            text(
                "UPDATE document_scan_attempts "
                "SET scanner_policy_version = 'legacy-unverified' "
                "WHERE id = :attempt_id"
            ),
            {"attempt_id": attempt.id},
        )
        db.execute(text("ALTER TABLE document_scan_attempts ENABLE TRIGGER USER"))
        db.commit()
        db.expire_all()

        assert run_one_document_promotion(
            db, provider, _TestPromotionReadiness()
        ) is True

        promotion = db.scalar(
            select(DocumentPromotionJob).where(
                DocumentPromotionJob.company_id == uuid.UUID(company_id),
                DocumentPromotionJob.document_version_id == uuid.UUID(version_id),
            )
        )
        version = db.get(DocumentVersion, uuid.UUID(version_id))
        session = db.get(DocumentUploadSession, uuid.UUID(session_id))
        scan_jobs = db.scalars(
            select(DocumentScanJob)
            .where(
                DocumentScanJob.company_id == uuid.UUID(company_id),
                DocumentScanJob.document_version_id == uuid.UUID(version_id),
            )
            .order_by(DocumentScanJob.scan_generation)
        ).all()

        assert promotion.status == "failed"
        assert promotion.last_error_code == "scan_evidence_stale"
        assert version.upload_status == "quarantined"
        assert session.status == "quarantined"
        assert [job.scan_generation for job in scan_jobs] == [1, 2]
        assert scan_jobs[1].status == "queued"


def test_concurrent_issues_cannot_exceed_approved_request_quantity(api_context):
    """Two independent sessions cannot over-issue one request line from separate locations."""
    company_id = uuid.UUID(api_context["company"]["id"])
    user_id = uuid.UUID(api_context["user_id"])
    now = datetime.now(timezone.utc)
    suffix = uuid.uuid4().hex[:10].upper()

    with SessionLocal() as db:
        item = InventoryItem(
            company_id=company_id,
            item_code=f"CONC-{suffix}",
            name="Concurrent Issue Test Item",
            category="test_parts",
            stock_method="quantity",
            base_unit="pcs",
            created_by_user_id=user_id,
        )
        location_a = InventoryLocation(
            company_id=company_id,
            location_code=f"CONC-A-{suffix}",
            name="Concurrent Test Store A",
            location_type="warehouse",
            created_by_user_id=user_id,
        )
        location_b = InventoryLocation(
            company_id=company_id,
            location_code=f"CONC-B-{suffix}",
            name="Concurrent Test Store B",
            location_type="warehouse",
            created_by_user_id=user_id,
        )
        receiver = Employee(
            company_id=company_id,
            employee_number=f"CONC-{suffix}",
            first_name="Concurrency",
            last_name="Test",
        )
        db.add_all([item, location_a, location_b, receiver])
        db.flush()

        stock_request = InventoryStockRequest(
            company_id=company_id,
            request_code=f"CONC-REQ-{suffix}",
            requested_by_employee_id=receiver.id,
            requested_at=now,
            purpose="Regression test for concurrent issue limits.",
            status="draft",
            created_by_user_id=user_id,
        )
        db.add(stock_request)
        db.flush()
        request_line = InventoryStockRequestLine(
            company_id=company_id,
            request_id=stock_request.id,
            line_number=1,
            item_id=item.id,
            quantity_requested=Decimal("4"),
            unit="pcs",
        )
        db.add(request_line)
        db.flush()
        stock_request.status = "submitted"
        db.flush()
        request_line.quantity_approved = Decimal("4")
        db.flush()
        stock_request.status = "approved"
        stock_request.approved_by_user_id = user_id
        stock_request.approved_at = now
        stock_request.approval_notes = "Approved quantity: four pieces."
        db.flush()

        def receive_stock(location, label):
            receipt = InventoryGoodsReceipt(
                company_id=company_id,
                receipt_code=f"CONC-GRN-{label}-{suffix}",
                location_id=location.id,
                received_at=now,
                received_by_employee_id=receiver.id,
                supplier_name="Concurrency Test Supplier",
                supplier_delivery_reference=f"CONC-DEL-{label}-{suffix}",
                status="draft",
                created_by_user_id=user_id,
            )
            db.add(receipt)
            db.flush()
            receipt_line = InventoryGoodsReceiptLine(
                company_id=company_id,
                goods_receipt_id=receipt.id,
                line_number=1,
                item_id=item.id,
                quantity_expected=Decimal("5"),
                quantity_received=Decimal("5"),
                quantity_accepted=Decimal("5"),
                quantity_rejected=Decimal("0"),
                unit="pcs",
                stock_condition="available",
            )
            db.add(receipt_line)
            db.flush()
            transaction = InventoryStockTransaction(
                company_id=company_id,
                transaction_code=f"CONC-RCV-{label}-{suffix}",
                transaction_type="receipt",
                occurred_at=now,
                created_by_user_id=user_id,
            )
            db.add(transaction)
            db.flush()
            db.add(InventoryStockTransactionLine(
                company_id=company_id,
                transaction_id=transaction.id,
                line_number=1,
                item_id=item.id,
                movement_type="receipt",
                to_location_id=location.id,
                quantity=Decimal("5"),
                unit="pcs",
                stock_condition="available",
                goods_receipt_line_id=receipt_line.id,
            ))
            db.flush()
            receipt.stock_transaction_id = transaction.id
            db.flush()
            transaction.status = "posted"
            transaction.posted_at = now
            transaction.posted_by_user_id = user_id
            db.flush()
            receipt.status = "posted"
            receipt.posted_at = now
            receipt.posted_by_user_id = user_id
            db.flush()

        receive_stock(location_a, "A")
        receive_stock(location_b, "B")
        db.commit()

        request_line_id = request_line.id
        location_ids = (location_a.id, location_b.id)

    barrier = Barrier(2)

    def attempt_issue(location_id, label):
        with SessionLocal() as db:
            transaction = InventoryStockTransaction(
                company_id=company_id,
                transaction_code=f"CONC-ISS-{label}-{suffix}",
                transaction_type="issue",
                occurred_at=now,
                created_by_user_id=user_id,
            )
            db.add(transaction)
            db.flush()
            db.add(InventoryStockTransactionLine(
                company_id=company_id,
                transaction_id=transaction.id,
                line_number=1,
                item_id=item.id,
                movement_type="issue",
                from_location_id=location_id,
                quantity=Decimal("3"),
                unit="pcs",
                stock_condition="available",
                stock_request_line_id=request_line_id,
            ))
            db.flush()

            # Both independent transactions are ready before either attempts posting.
            barrier.wait(timeout=20)
            transaction.status = "posted"
            transaction.posted_at = now
            transaction.posted_by_user_id = user_id
            try:
                db.flush()
                db.commit()
                return ("posted", None)
            except IntegrityError as exc:
                original = exc.orig
                sqlstate = getattr(original, "sqlstate", None) or getattr(original, "pgcode", None)
                db.rollback()
                return ("rejected", sqlstate)

    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = [
            executor.submit(attempt_issue, location_ids[0], "A"),
            executor.submit(attempt_issue, location_ids[1], "B"),
        ]
        outcomes = [future.result(timeout=45) for future in futures]

    assert sorted(outcome[0] for outcome in outcomes) == ["posted", "rejected"]
    rejected = next(outcome for outcome in outcomes if outcome[0] == "rejected")
    assert rejected[1] == "23514"

    with SessionLocal() as db:
        fulfilment = db.execute(
            text("""
                SELECT quantity_approved, quantity_issued, quantity_outstanding
                FROM inventory_stock_request_fulfilment
                WHERE company_id=:company_id AND request_line_id=:line_id
            """),
            {"company_id": company_id, "line_id": request_line_id},
        ).one()
        assert fulfilment.quantity_approved == Decimal("4.000")
        assert fulfilment.quantity_issued == Decimal("3.000")
        assert fulfilment.quantity_outstanding == Decimal("1.000")



def _create_machinery_category_and_type(api_context):
    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    suffix = uuid.uuid4().hex[:8].upper()
    category_response = client.post(
        f"/api/v1/companies/{company_id}/machinery/categories",
        headers=headers,
        json={
            "code": f"PLANT-{suffix}",
            "name": "Plant and Heavy Equipment",
            "requires_operator": True,
            "requires_prestart_inspection": True,
        },
    )
    assert category_response.status_code == 201, category_response.text
    type_response = client.post(
        f"/api/v1/companies/{company_id}/machinery/types",
        headers=headers,
        json={
            "category_id": category_response.json()["id"],
            "code": f"EXCAVATOR-{suffix}",
            "name": "Hydraulic Excavator",
            "meter_type": "hour_meter",
            "requires_operator_authorisation": True,
            "requires_prestart_inspection": True,
        },
    )
    assert type_response.status_code == 201, type_response.text
    return category_response.json(), type_response.json()


def test_machinery_category_register_and_duplicate_code(api_context):
    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    payload = {
        "code": "POWER",
        "name": "Power Tools",
        "description": "Portable powered workshop and field tools",
    }

    created = client.post(
        f"/api/v1/companies/{company_id}/machinery/categories",
        headers=headers,
        json=payload,
    )
    assert created.status_code == 201, created.text
    assert created.json()["code"] == "POWER"

    listed = client.get(
        f"/api/v1/companies/{company_id}/machinery/categories",
        headers=headers,
    )
    assert listed.status_code == 200
    assert [item["code"] for item in listed.json()] == ["POWER"]

    duplicate = client.post(
        f"/api/v1/companies/{company_id}/machinery/categories",
        headers=headers,
        json={**payload, "name": "Duplicate"},
    )
    assert duplicate.status_code == 409


def test_machinery_type_and_asset_register(api_context):
    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    _, machinery_type = _create_machinery_category_and_type(api_context)

    created = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets",
        headers=headers,
        json={
            "asset_code": "EXC-001",
            "name": "Main Camp Excavator",
            "machinery_type_id": machinery_type["id"],
            "manufacturer": "Example Manufacturer",
            "model": "HX-200",
            "manufacture_year": 2024,
            "acquisition_date": "2024-02-01",
            "commissioning_date": "2024-02-15",
        },
    )
    assert created.status_code == 201, created.text
    assert created.json()["asset_code"] == "EXC-001"
    assert created.json()["lifecycle_status"] == "active"

    listed = client.get(
        f"/api/v1/companies/{company_id}/machinery/assets",
        headers=headers,
        params={"machinery_type_id": machinery_type["id"]},
    )
    assert listed.status_code == 200
    assert [asset["id"] for asset in listed.json()] == [created.json()["id"]]


def test_machinery_asset_rejects_commissioning_before_acquisition(api_context):
    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    _, machinery_type = _create_machinery_category_and_type(api_context)

    response = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets",
        headers=headers,
        json={
            "asset_code": "GEN-001",
            "name": "Workshop Generator",
            "machinery_type_id": machinery_type["id"],
            "acquisition_date": "2025-03-01",
            "commissioning_date": "2025-02-28",
        },
    )
    assert response.status_code == 422


def test_machinery_lifecycle_event_updates_asset_and_preserves_history(api_context):
    from datetime import datetime, timedelta, timezone

    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    _, machinery_type = _create_machinery_category_and_type(api_context)
    asset = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets",
        headers=headers,
        json={
            "asset_code": "TRK-001",
            "name": "Workshop Truck",
            "machinery_type_id": machinery_type["id"],
        },
    )
    assert asset.status_code == 201, asset.text
    asset_id = asset.json()["id"]
    effective_at = datetime.now(timezone.utc).isoformat()

    event = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/lifecycle-events",
        headers=headers,
        json={
            "status": "retired",
            "effective_at": effective_at,
            "reason": "Withdrawn from service pending disposal",
        },
    )
    assert event.status_code == 201, event.text
    assert event.json()["status"] == "retired"

    history = client.get(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/lifecycle-events",
        headers=headers,
    )
    assert history.status_code == 200
    assert len(history.json()) == 1

    duplicate_state = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/lifecycle-events",
        headers=headers,
        json={
            "status": "retired",
            "effective_at": (datetime.now(timezone.utc) + timedelta(minutes=1)).isoformat(),
            "reason": "Repeated status",
        },
    )
    assert duplicate_state.status_code == 409

    asset_after = client.get(
        f"/api/v1/companies/{company_id}/machinery/assets",
        headers=headers,
    )
    assert asset_after.status_code == 200
    assert asset_after.json()[0]["lifecycle_status"] == "retired"



def test_machinery_maintenance_plan_creation_and_scope(api_context):
    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    _, machinery_type = _create_machinery_category_and_type(api_context)

    response = client.post(
        f"/api/v1/companies/{company_id}/machinery/maintenance-plans",
        headers=headers,
        json={
            "plan_code": "EXC-250H",
            "name": "Excavator 250-hour service",
            "machinery_type_id": machinery_type["id"],
            "maintenance_type": "service",
            "interval_type": "operating_hours",
            "interval_value": "250.00",
            "warning_threshold": "25.00",
            "effective_start_date": "2026-01-01",
        },
    )
    assert response.status_code == 201, response.text
    assert response.json()["plan_code"] == "EXC-250H"
    assert response.json()["machinery_type_id"] == machinery_type["id"]
    assert response.json()["is_active"] is False

    listed = client.get(
        f"/api/v1/companies/{company_id}/machinery/maintenance-plans",
        headers=headers,
        params={"machinery_type_id": machinery_type["id"]},
    )
    assert listed.status_code == 200
    assert listed.json() == []

    history = client.get(
        f"/api/v1/companies/{company_id}/machinery/maintenance-plans",
        headers=headers,
        params={"machinery_type_id": machinery_type["id"], "include_inactive": True},
    )
    assert history.status_code == 200
    assert [plan["id"] for plan in history.json()] == [response.json()["id"]]


def test_machinery_maintenance_plan_requires_explicit_activation(api_context):
    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    _, machinery_type = _create_machinery_category_and_type(api_context)

    asset = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets",
        headers=headers,
        json={
            "asset_code": "PLAN-ACTIVATE-01",
            "name": "Maintenance Plan Activation Excavator",
            "machinery_type_id": machinery_type["id"],
        },
    )
    assert asset.status_code == 201, asset.text

    created = client.post(
        f"/api/v1/companies/{company_id}/machinery/maintenance-plans",
        headers=headers,
        json={
            "plan_code": "ACTIVATE-250H",
            "name": "Approved 250-hour service",
            "machinery_type_id": machinery_type["id"],
            "maintenance_type": "service",
            "interval_type": "operating_hours",
            "interval_value": "250",
            "effective_start_date": "2026-01-01",
        },
    )
    assert created.status_code == 201, created.text
    plan_id = created.json()["id"]
    assert created.json()["is_active"] is False

    activated = client.post(
        f"/api/v1/companies/{company_id}/machinery/maintenance-plans/{plan_id}/activate",
        headers=headers,
        json={"reason": "Management approved the service interval."},
    )
    assert activated.status_code == 200, activated.text
    assert activated.json()["is_active"] is True

    repeated = client.post(
        f"/api/v1/companies/{company_id}/machinery/maintenance-plans/{plan_id}/activate",
        headers=headers,
        json={"reason": "Duplicate activation attempt."},
    )
    assert repeated.status_code == 409

    scheduled = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset.json()['id']}/maintenance-events",
        headers=headers,
        json={
            "maintenance_plan_id": plan_id,
            "due_meter_type": "hour_meter",
            "due_meter_value": "1250",
        },
    )
    assert scheduled.status_code == 201, scheduled.text
    assert scheduled.json()["maintenance_plan_id"] == plan_id

    retired = client.post(
        f"/api/v1/companies/{company_id}/machinery/maintenance-plans/{plan_id}/retire",
        headers=headers,
        json={
            "effective_end_date": datetime.now(timezone.utc).date().isoformat(),
            "reason": "Superseded by a revised service plan.",
        },
    )
    assert retired.status_code == 200, retired.text
    assert retired.json()["is_active"] is False

    reactivation = client.post(
        f"/api/v1/companies/{company_id}/machinery/maintenance-plans/{plan_id}/activate",
        headers=headers,
        json={"reason": "Attempt to reactivate a retired plan."},
    )
    assert reactivation.status_code == 409


def test_machinery_maintenance_plan_retirement_preserves_history(api_context):
    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    _, machinery_type = _create_machinery_category_and_type(api_context)
    plan_response = client.post(
        f"/api/v1/companies/{company_id}/machinery/maintenance-plans",
        headers=headers,
        json={
            "plan_code": "RETIRE-001",
            "name": "Retirement test service",
            "machinery_type_id": machinery_type["id"],
            "maintenance_type": "service",
            "interval_type": "calendar_days",
            "interval_value": "30",
            "effective_start_date": "2026-01-01",
        },
    )
    assert plan_response.status_code == 201, plan_response.text
    plan_id = plan_response.json()["id"]
    retirement_date = datetime.now(timezone.utc).date().isoformat()
    retired = client.post(
        f"/api/v1/companies/{company_id}/machinery/maintenance-plans/{plan_id}/retire",
        headers=headers,
        json={
            "effective_end_date": retirement_date,
            "reason": "Replaced by the revised service interval.",
        },
    )
    assert retired.status_code == 200, retired.text
    assert retired.json()["is_active"] is False
    assert retired.json()["effective_end_date"] == retirement_date

    active = client.get(
        f"/api/v1/companies/{company_id}/machinery/maintenance-plans",
        headers=headers,
    )
    assert active.status_code == 200
    assert plan_id not in [row["id"] for row in active.json()]

    history = client.get(
        f"/api/v1/companies/{company_id}/machinery/maintenance-plans",
        headers=headers,
        params={"include_inactive": True},
    )
    assert history.status_code == 200
    assert plan_id in [row["id"] for row in history.json()]

    repeated = client.post(
        f"/api/v1/companies/{company_id}/machinery/maintenance-plans/{plan_id}/retire",
        headers=headers,
        json={
            "effective_end_date": retirement_date,
            "reason": "Duplicate retirement attempt.",
        },
    )
    assert repeated.status_code == 409


def test_machinery_maintenance_plan_rejects_invalid_scope_and_interval(api_context):
    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    _, machinery_type = _create_machinery_category_and_type(api_context)

    both_scopes = client.post(
        f"/api/v1/companies/{company_id}/machinery/maintenance-plans",
        headers=headers,
        json={
            "plan_code": "BAD-BOTH",
            "name": "Invalid dual-scope plan",
            "machinery_type_id": machinery_type["id"],
            "machinery_asset_id": "00000000-0000-0000-0000-000000000001",
            "maintenance_type": "service",
            "interval_type": "calendar_days",
            "interval_value": "30",
            "effective_start_date": "2026-01-01",
        },
    )
    assert both_scopes.status_code == 422

    fractional_days = client.post(
        f"/api/v1/companies/{company_id}/machinery/maintenance-plans",
        headers=headers,
        json={
            "plan_code": "BAD-DAYS",
            "name": "Fractional calendar interval",
            "machinery_type_id": machinery_type["id"],
            "maintenance_type": "inspection",
            "interval_type": "calendar_days",
            "interval_value": "7.50",
            "effective_start_date": "2026-01-01",
        },
    )
    assert fractional_days.status_code == 422


def test_machinery_maintenance_event_scheduling_and_meter_type(api_context):
    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    _, machinery_type = _create_machinery_category_and_type(api_context)

    asset = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets",
        headers=headers,
        json={
            "asset_code": "EXC-MAINT-01",
            "name": "Maintenance Test Excavator",
            "machinery_type_id": machinery_type["id"],
        },
    )
    assert asset.status_code == 201, asset.text
    asset_id = asset.json()["id"]

    plan = client.post(
        f"/api/v1/companies/{company_id}/machinery/maintenance-plans",
        headers=headers,
        json={
            "plan_code": "EXC-SERVICE",
            "name": "Excavator service interval",
            "machinery_type_id": machinery_type["id"],
            "maintenance_type": "service",
            "interval_type": "operating_hours",
            "interval_value": "250",
            "effective_start_date": "2026-01-01",
        },
    )
    assert plan.status_code == 201, plan.text
    assert plan.json()["is_active"] is False

    inactive_plan_schedule = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/maintenance-events",
        headers=headers,
        json={
            "maintenance_plan_id": plan.json()["id"],
            "due_meter_type": "hour_meter",
            "due_meter_value": "1250.00",
            "notes": "Next scheduled service",
        },
    )
    assert inactive_plan_schedule.status_code == 404

    scheduled = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/maintenance-events",
        headers=headers,
        json={
            "due_meter_type": "hour_meter",
            "due_meter_value": "1250.00",
            "notes": "Actual service record trigger",
        },
    )
    assert scheduled.status_code == 201, scheduled.text
    assert scheduled.json()["status"] == "scheduled"
    assert scheduled.json()["due_meter_value"] == "1250.00"

    wrong_meter = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/maintenance-events",
        headers=headers,
        json={
            "due_meter_type": "odometer",
            "due_meter_value": "1250",
        },
    )
    assert wrong_meter.status_code == 409

    listed = client.get(
        f"/api/v1/companies/{company_id}/machinery/maintenance-events",
        headers=headers,
        params={"machinery_asset_id": asset_id, "event_status": "scheduled"},
    )
    assert listed.status_code == 200
    assert len(listed.json()) == 1


def test_machinery_maintenance_plan_generation_is_idempotent_for_type_assets(api_context):
    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    _, machinery_type = _create_machinery_category_and_type(api_context)
    assets = []
    for code in ("PLAN-GEN-01", "PLAN-GEN-02"):
        response = client.post(
            f"/api/v1/companies/{company_id}/machinery/assets",
            headers=headers,
            json={
                "asset_code": code,
                "name": f"Maintenance generation {code}",
                "machinery_type_id": machinery_type["id"],
            },
        )
        assert response.status_code == 201, response.text
        assets.append(response.json())

    effective_start = date.today() - timedelta(days=45)
    plan = client.post(
        f"/api/v1/companies/{company_id}/machinery/maintenance-plans",
        headers=headers,
        json={
            "plan_code": "GEN-30D",
            "name": "Generated 30-day service",
            "machinery_type_id": machinery_type["id"],
            "maintenance_type": "service",
            "interval_type": "calendar_days",
            "interval_value": "30",
            "effective_start_date": effective_start.isoformat(),
        },
    )
    assert plan.status_code == 201, plan.text
    activated = client.post(
        f"/api/v1/companies/{company_id}/machinery/maintenance-plans/{plan.json()['id']}/activate",
        headers=headers,
        json={"reason": "Approved recurring service schedule."},
    )
    assert activated.status_code == 200, activated.text

    generated = client.post(
        f"/api/v1/companies/{company_id}/machinery/maintenance-plans/generate-events",
        headers=headers,
        params={"as_of_date": date.today().isoformat()},
    )
    assert generated.status_code == 200, generated.text
    body = generated.json()
    assert body["generated_count"] == 2
    assert body["skipped_count"] == 0
    assert {row["machinery_asset_id"] for row in body["results"]} == {
        asset["id"] for asset in assets
    }
    assert all(row["outcome"] == "created" for row in body["results"])
    expected_due = datetime.combine(
        effective_start + timedelta(days=30), datetime.min.time(), tzinfo=timezone.utc
    )
    assert all(datetime.fromisoformat(row["due_at"]) == expected_due for row in body["results"])

    repeated = client.post(
        f"/api/v1/companies/{company_id}/machinery/maintenance-plans/generate-events",
        headers=headers,
        params={"as_of_date": date.today().isoformat()},
    )
    assert repeated.status_code == 200, repeated.text
    assert repeated.json()["generated_count"] == 0
    assert repeated.json()["skipped_count"] == 2
    assert all(row["outcome"] == "skipped" for row in repeated.json()["results"])


def test_machinery_maintenance_plan_generation_uses_effective_meter_reading(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    user_id = uuid.UUID(api_context["user_id"])
    headers = api_context["headers"]
    _, machinery_type = _create_machinery_category_and_type(api_context)
    asset = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets",
        headers=headers,
        json={
            "asset_code": "PLAN-METER-01",
            "name": "Meter-based maintenance generation",
            "machinery_type_id": machinery_type["id"],
        },
    )
    assert asset.status_code == 201, asset.text
    asset_id = uuid.UUID(asset.json()["id"])

    with SessionLocal() as db:
        db.add(MachineryMeterReading(
            company_id=company_id,
            machinery_asset_id=asset_id,
            meter_type="hour_meter",
            reading_value=Decimal("875.50"),
            unit="hours",
            reading_at=datetime.now(timezone.utc),
            source="manual",
            recorded_by_user_id=user_id,
        ))
        db.commit()

    plan = client.post(
        f"/api/v1/companies/{company_id}/machinery/maintenance-plans",
        headers=headers,
        json={
            "plan_code": "GEN-250H",
            "name": "Generated 250-hour service",
            "machinery_type_id": machinery_type["id"],
            "maintenance_type": "service",
            "interval_type": "operating_hours",
            "interval_value": "250",
            "effective_start_date": date.today().isoformat(),
        },
    )
    assert plan.status_code == 201, plan.text
    activated = client.post(
        f"/api/v1/companies/{company_id}/machinery/maintenance-plans/{plan.json()['id']}/activate",
        headers=headers,
        json={"reason": "Approved hour-meter service interval."},
    )
    assert activated.status_code == 200, activated.text

    generated = client.post(
        f"/api/v1/companies/{company_id}/machinery/maintenance-plans/generate-events",
        headers=headers,
        params={"as_of_date": date.today().isoformat()},
    )
    assert generated.status_code == 200, generated.text
    assert generated.json()["generated_count"] == 1
    item = generated.json()["results"][0]
    assert item["outcome"] == "created"
    assert item["machinery_asset_id"] == str(asset_id)
    assert item["due_meter_type"] == "hour_meter"
    assert Decimal(item["due_meter_value"]) == Decimal("1125.50")
    assert item["due_at"] is None


def test_machinery_maintenance_event_requires_due_trigger(api_context):
    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    _, machinery_type = _create_machinery_category_and_type(api_context)
    asset = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets",
        headers=headers,
        json={
            "asset_code": "EXC-NODUE-01",
            "name": "Excavator Without Due Trigger",
            "machinery_type_id": machinery_type["id"],
        },
    )
    assert asset.status_code == 201, asset.text
    response = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset.json()['id']}/maintenance-events",
        headers=headers,
        json={"notes": "No due trigger"},
    )
    assert response.status_code == 422



def test_machinery_maintenance_execution_start_defer_cancel(api_context):
    from datetime import datetime, timedelta, timezone

    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    _, machinery_type = _create_machinery_category_and_type(api_context)
    asset = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets",
        headers=headers,
        json={"asset_code": "EXEC-001", "name": "Execution Test Excavator",
              "machinery_type_id": machinery_type["id"]},
    )
    assert asset.status_code == 201, asset.text
    event = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset.json()['id']}/maintenance-events",
        headers=headers,
        json={"due_at": (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()},
    )
    assert event.status_code == 201, event.text
    event_id = event.json()["id"]

    deferred = client.post(
        f"/api/v1/companies/{company_id}/machinery/maintenance-events/{event_id}/defer",
        headers=headers,
        json={"deferred_until": (datetime.now(timezone.utc) + timedelta(days=2)).isoformat(),
              "defer_reason": "Waiting for service parts"},
    )
    assert deferred.status_code == 200, deferred.text
    assert deferred.json()["status"] == "deferred"

    started_at = datetime.now(timezone.utc) + timedelta(minutes=1)
    started = client.post(
        f"/api/v1/companies/{company_id}/machinery/maintenance-events/{event_id}/start",
        headers=headers,
        json={"started_at": started_at.isoformat()},
    )
    assert started.status_code == 200, started.text
    assert started.json()["status"] == "in_progress"

    cancelled = client.post(
        f"/api/v1/companies/{company_id}/machinery/maintenance-events/{event_id}/cancel",
        headers=headers,
    )
    assert cancelled.status_code == 409


def test_machinery_maintenance_completion_records_meter_and_next_due(api_context):
    from datetime import datetime, timedelta, timezone

    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    _, machinery_type = _create_machinery_category_and_type(api_context)
    asset = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets",
        headers=headers,
        json={"asset_code": "EXEC-002", "name": "Completion Test Excavator",
              "machinery_type_id": machinery_type["id"]},
    )
    assert asset.status_code == 201, asset.text
    asset_id = asset.json()["id"]
    event = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/maintenance-events",
        headers=headers,
        json={"due_meter_type": "hour_meter", "due_meter_value": "1250"},
    )
    assert event.status_code == 201, event.text

    started_at = datetime.now(timezone.utc)
    started = client.post(
        f"/api/v1/companies/{company_id}/machinery/maintenance-events/{event.json()['id']}/start",
        headers=headers,
        json={"started_at": started_at.isoformat()},
    )
    assert started.status_code == 200, started.text

    from app.database import SessionLocal
    from app.models import Employee
    with SessionLocal() as db:
        employee = Employee(company_id=api_context["company"]["id"],
                             employee_number="MAINT-EXEC-01",
                             first_name="Workshop", last_name="Mechanic")
        db.add(employee)
        db.commit()
        employee_id = str(employee.id)

    completed_at = started_at + timedelta(minutes=90)
    completed = client.post(
        f"/api/v1/companies/{company_id}/machinery/maintenance-events/{event.json()['id']}/complete",
        headers=headers,
        json={"performed_at": completed_at.isoformat(),
              "performed_by_employee_id": employee_id,
              "performed_meter_value": "1254.5",
              "next_due_meter_value": "1504.5",
              "maintenance_reference": "WO-2026-001"},
    )
    assert completed.status_code == 200, completed.text
    assert completed.json()["status"] == "completed"
    assert completed.json()["performed_meter_value"] == "1254.50"
    assert completed.json()["next_due_meter_value"] == "1504.50"

    readings = client.get(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/meter-readings",
        headers=headers,
    )
    assert readings.status_code == 200
    assert len(readings.json()) == 1
    assert readings.json()[0]["source"] == "service_report"


def test_machinery_maintenance_due_status_projects_calendar_and_meter_readings(api_context):
    from datetime import datetime, timedelta, timezone

    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    _, machinery_type = _create_machinery_category_and_type(api_context)
    asset = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets",
        headers=headers,
        json={"asset_code": "DUE-001", "name": "Due Status Excavator",
              "machinery_type_id": machinery_type["id"]},
    )
    assert asset.status_code == 201, asset.text
    asset_id = asset.json()["id"]

    calendar_event = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/maintenance-events",
        headers=headers,
        json={"due_at": (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()},
    )
    assert calendar_event.status_code == 201, calendar_event.text

    meter_event = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/maintenance-events",
        headers=headers,
        json={"due_meter_type": "hour_meter", "due_meter_value": "500"},
    )
    assert meter_event.status_code == 201, meter_event.text

    reading = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/meter-readings",
        headers=headers,
        json={"meter_type": "hour_meter", "reading_value": "501", "unit": "hours",
              "reading_at": datetime.now(timezone.utc).isoformat(), "source": "manual"},
    )
    assert reading.status_code == 201, reading.text

    corrected = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/meter-readings/{reading.json()['id']}/correction",
        headers=headers,
        json={"action": "corrected", "corrected_value": "499",
              "reason": "Verified against the machine hour-meter photograph"},
    )
    assert corrected.status_code == 201, corrected.text

    later_reading = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/meter-readings",
        headers=headers,
        json={"meter_type": "hour_meter", "reading_value": "600", "unit": "hours",
              "reading_at": (datetime.now(timezone.utc) + timedelta(minutes=1)).isoformat(),
              "source": "manual"},
    )
    assert later_reading.status_code == 201, later_reading.text
    voided = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/meter-readings/{later_reading.json()['id']}/correction",
        headers=headers,
        json={"action": "voided", "reason": "Reading was recorded against the wrong machine"},
    )
    assert voided.status_code == 201, voided.text

    overdue = client.get(
        f"/api/v1/companies/{company_id}/machinery/maintenance-events",
        headers=headers,
        params={"machinery_asset_id": asset_id, "event_status": "overdue"},
    )
    assert overdue.status_code == 200, overdue.text
    assert {item["id"] for item in overdue.json()} == {
        calendar_event.json()["id"]
    }


def test_machinery_inspection_defect_and_repair_return_to_service(api_context):
    from datetime import datetime, timezone
    from app.database import SessionLocal
    from app.models import Employee, MachineryDefect

    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    _, machinery_type = _create_machinery_category_and_type(api_context)
    asset = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets",
        headers=headers,
        json={"asset_code": "WORKSHOP-001", "name": "Workshop Workflow Excavator",
              "machinery_type_id": machinery_type["id"]},
    )
    assert asset.status_code == 201, asset.text
    asset_id = asset.json()["id"]

    with SessionLocal() as db:
        employee = Employee(company_id=api_context["company"]["id"],
                             employee_number="WORKSHOP-EMP-01",
                             first_name="Workshop", last_name="Mechanic")
        db.add(employee)
        db.commit()
        employee_id = str(employee.id)
        inspector = Employee(
            company_id=company_id, employee_number="DEFECT-LIFE-INSPECTOR-01",
            first_name="Independent", last_name="Inspector",
        )
        db.add(inspector)
        db.commit()
        inspector_id = str(inspector.id)

    now = datetime.now(timezone.utc).isoformat()
    inspection = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/inspections",
        headers=headers,
        json={"inspector_employee_id": employee_id, "inspection_type": "periodic",
              "inspected_at": now, "machine_condition": "major_defects",
              "outcome": "defect_found", "summary": "Hydraulic hose leaking"},
    )
    assert inspection.status_code == 201, inspection.text

    defect = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/defects",
        headers=headers,
        json={"reported_by_employee_id": employee_id,
              "inspection_id": inspection.json()["id"], "reported_at": now,
              "category": "hydraulic", "severity": "high",
              "description": "Hydraulic hose leaking at the boom connection"},
    )
    assert defect.status_code == 201, defect.text

    repair = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/repairs",
        headers=headers,
        json={"repair_code": "HYD-REPAIR-001", "priority": "high",
              "defect_ids": [defect.json()["id"]], "diagnosis": "Hose seal failure"},
    )
    assert repair.status_code == 201, repair.text
    repair_id = repair.json()["id"]

    for next_status, extra in [
        ("assessed", {}),
        ("in_progress", {"work_performed": "Removed damaged hose"}),
        ("completed", {"work_performed": "Installed replacement hose",
                       "readiness_outcome": "ready", "test_results": "Pressure test passed"}),
        ("returned_to_service", {}),
    ]:
        transition = client.post(
            f"/api/v1/companies/{company_id}/machinery/repairs/{repair_id}/transition",
            headers=headers,
            json={"status": next_status, "recorded_by_employee_id": employee_id,
                  "recorded_at": datetime.now(timezone.utc).isoformat(),
                  "notes": f"Repair moved to {next_status}", **extra},
        )
        assert transition.status_code == 200, transition.text
        assert transition.json()["status"] == next_status

    status_history = client.get(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/operational-status/history",
        headers=headers,
    )
    assert status_history.status_code == 200, status_history.text
    assert status_history.json()[0]["status"] == "available"
    assert "returned to service" in status_history.json()[0]["reason"].lower()

    defects = client.get(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/defects",
        headers=headers,
    )
    assert defects.status_code == 200
    assert defects.json()[0]["status"] == "resolved"


def test_machinery_breakdown_report_creates_repair_work_order(api_context):
    from datetime import datetime, timezone
    from app.database import SessionLocal
    from app.models import Employee

    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    _, machinery_type = _create_machinery_category_and_type(api_context)
    asset = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets",
        headers=headers,
        json={"asset_code": "BREAKDOWN-001", "name": "Breakdown Test Loader",
              "machinery_type_id": machinery_type["id"]},
    )
    assert asset.status_code == 201, asset.text
    with SessionLocal() as db:
        employee = Employee(company_id=api_context["company"]["id"],
                             employee_number="BREAKDOWN-EMP-01",
                             first_name="Field", last_name="Operator")
        db.add(employee)
        db.commit()
        employee_id = str(employee.id)

    breakdown = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset.json()['id']}/breakdowns",
        headers=headers,
        json={"reported_by_employee_id": employee_id,
              "reported_at": datetime.now(timezone.utc).isoformat(),
              "description": "Engine stopped and would not restart",
              "machine_stopped": True, "safety_concern": False},
    )
    assert breakdown.status_code == 201, breakdown.text
    repair = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset.json()['id']}/repairs",
        headers=headers,
        json={"repair_code": "BREAKDOWN-REPAIR-001",
              "breakdown_id": breakdown.json()["id"], "priority": "critical"},
    )
    assert repair.status_code == 201, repair.text
    reports = client.get(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset.json()['id']}/breakdowns",
        headers=headers,
    )
    assert reports.status_code == 200
    assert reports.json()[0]["status"] == "repair_created"



def test_machinery_breakdown_lifecycle_history_tracks_repair_resolution_and_is_append_only(api_context):
    from datetime import datetime, timezone
    from app.database import SessionLocal
    from app.models import Employee

    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    _, machinery_type = _create_machinery_category_and_type(api_context)
    asset = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets",
        headers=headers,
        json={"asset_code": "BREAKDOWN-HISTORY-001", "name": "Breakdown History Loader",
              "machinery_type_id": machinery_type["id"]},
    )
    assert asset.status_code == 201, asset.text
    asset_id = asset.json()["id"]
    with SessionLocal() as db:
        employee = Employee(company_id=api_context["company"]["id"],
                             employee_number="BREAKDOWN-HISTORY-EMP-01",
                             first_name="History", last_name="Operator")
        db.add(employee)
        db.commit()
        employee_id = str(employee.id)

    reported_at = datetime.now(timezone.utc)
    breakdown = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/breakdowns",
        headers=headers,
        json={"reported_by_employee_id": employee_id,
              "reported_at": reported_at.isoformat(),
              "description": "Engine stopped and requires workshop repair",
              "machine_stopped": True, "safety_concern": False},
    )
    assert breakdown.status_code == 201, breakdown.text
    breakdown_id = breakdown.json()["id"]
    repair = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/repairs",
        headers=headers,
        json={"repair_code": "BREAKDOWN-HISTORY-REPAIR-001",
              "breakdown_id": breakdown_id, "priority": "high"},
    )
    assert repair.status_code == 201, repair.text
    repair_id = repair.json()["id"]

    for next_status, extra in [
        ("assessed", {}),
        ("in_progress", {"work_performed": "Repaired engine fuel supply"}),
        ("completed", {"readiness_outcome": "ready", "test_results": "Engine load test passed"}),
        ("returned_to_service", {}),
    ]:
        transition = client.post(
            f"/api/v1/companies/{company_id}/machinery/repairs/{repair_id}/transition",
            headers=headers,
            json={"status": next_status, "recorded_by_employee_id": employee_id,
                  "recorded_at": datetime.now(timezone.utc).isoformat(),
                  "notes": f"Repair moved to {next_status}", **extra},
        )
        assert transition.status_code == 200, transition.text

    history = client.get(
        f"/api/v1/companies/{company_id}/machinery/breakdowns/{breakdown_id}/lifecycle-events",
        headers=headers,
    )
    assert history.status_code == 200, history.text
    events = history.json()
    assert [event["new_status"] for event in events] == ["reported", "repair_created", "resolved"]
    assert events[0]["previous_status"] is None
    assert events[0]["recorded_by_employee_id"] == employee_id
    assert events[1]["recorded_by_employee_id"] is None
    assert events[1]["created_by_user_id"] == api_context["user_id"]
    assert events[2]["recorded_by_employee_id"] == employee_id
    assert events[2]["notes"] == "Repair moved to returned_to_service"

    with SessionLocal() as db:
        event_id = events[0]["id"]
        with pytest.raises(DBAPIError):
            db.execute(text(
                "UPDATE machinery_breakdown_lifecycle_events SET notes = 'tampered' WHERE id = :id"
            ), {"id": event_id})
            db.commit()
        db.rollback()
        with pytest.raises(DBAPIError):
            db.execute(text(
                "DELETE FROM machinery_breakdown_lifecycle_events WHERE id = :id"
            ), {"id": event_id})
            db.commit()
        db.rollback()


def test_machinery_operational_overview_summarises_workshop_backlog(api_context):
    from datetime import datetime, timezone
    from app.database import SessionLocal
    from app.models import Employee

    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    _, machinery_type = _create_machinery_category_and_type(api_context)
    asset = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets",
        headers=headers,
        json={"asset_code": "OVERVIEW-001", "name": "Overview Test Excavator",
              "machinery_type_id": machinery_type["id"]},
    )
    assert asset.status_code == 201, asset.text
    asset_id = asset.json()["id"]

    with SessionLocal() as db:
        employee = Employee(company_id=api_context["company"]["id"],
                            employee_number="OVERVIEW-EMP-01",
                            first_name="Overview", last_name="Operator")
        db.add(employee)
        db.commit()
        inspector = Employee(
            company_id=company_id, employee_number="DEFECT-LIFE-INSPECTOR-01",
            first_name="Independent", last_name="Inspector",
        )
        db.add(inspector)
        db.commit()
        employee_id = str(employee.id)
        inspector_id = str(inspector.id)

    now = datetime.now(timezone.utc).isoformat()
    breakdown = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/breakdowns",
        headers=headers,
        json={"reported_by_employee_id": employee_id, "reported_at": now,
              "description": "Hydraulic system failed", "machine_stopped": True,
              "safety_concern": True},
    )
    assert breakdown.status_code == 201, breakdown.text
    repair = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/repairs",
        headers=headers,
        json={"repair_code": "OVERVIEW-REPAIR-001",
              "breakdown_id": breakdown.json()["id"], "priority": "critical"},
    )
    assert repair.status_code == 201, repair.text

    meter_event = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/maintenance-events",
        headers=headers,
        json={"due_meter_type": "hour_meter", "due_meter_value": "500"},
    )
    assert meter_event.status_code == 201, meter_event.text
    meter_reading = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/meter-readings",
        headers=headers,
        json={"meter_type": "hour_meter", "reading_value": "501", "unit": "hours",
              "reading_at": now, "source": "manual"},
    )
    assert meter_reading.status_code == 201, meter_reading.text

    readiness_event = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/operational-status",
        headers=headers,
        json={"status": "out_of_service", "effective_at": now,
              "reason": "Awaiting safe return-to-service verification"},
    )
    assert readiness_event.status_code == 201, readiness_event.text

    overview = client.get(
        f"/api/v1/companies/{company_id}/machinery/overview",
        headers=headers,
    )
    assert overview.status_code == 200, overview.text
    data = overview.json()
    assert data["summary"]["active_assets"] == 1
    assert data["summary"]["current_operational_statuses"] == {"out_of_service": 1}
    assert data["readiness"][0]["event_id"] == readiness_event.json()["id"]
    assert data["readiness"][0]["status"] == "out_of_service"
    assert data["summary"]["assets_with_recorded_operational_restrictions"] == 1
    assert data["summary"]["open_breakdowns"] == 1
    assert data["summary"]["open_repairs"] == 1
    assert data["summary"]["maintenance_due_or_overdue"] == 1
    assert data["summary"]["maintenance_due_within_window"] == 1
    assert data["maintenance"][0]["id"] == meter_event.json()["id"]
    assert data["maintenance"][0]["status"] == "overdue"
    assert data["maintenance"][0]["latest_meter_value"] == "501.00"
    assert data["breakdowns"][0]["asset_code"] == "OVERVIEW-001"
    assert data["repairs"][0]["repair_code"] == "OVERVIEW-REPAIR-001"
    assert data["truncated"]["breakdowns"] is False


def test_machinery_repair_mechanic_assignments_and_progress_history(api_context):
    from datetime import datetime, timedelta, timezone
    from app.database import SessionLocal
    from app.models import Employee

    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    _, machinery_type = _create_machinery_category_and_type(api_context)
    asset = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets",
        headers=headers,
        json={"asset_code": "LABOUR-001", "name": "Workshop Labour Test Loader",
              "machinery_type_id": machinery_type["id"]},
    )
    assert asset.status_code == 201, asset.text
    with SessionLocal() as db:
        employee = Employee(company_id=company_id, employee_number="LABOUR-EMP-01",
                            first_name="Workshop", last_name="Mechanic")
        db.add(employee)
        db.commit()
        employee_id = str(employee.id)

    repair = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset.json()['id']}/repairs",
        headers=headers, json={"repair_code": "LABOUR-REPAIR-001"},
    )
    assert repair.status_code == 201, repair.text
    repair_id = repair.json()["id"]
    assigned_at = datetime.now(timezone.utc)
    assignment = client.post(
        f"/api/v1/companies/{company_id}/machinery/repairs/{repair_id}/assignments",
        headers=headers,
        json={"employee_id": employee_id, "assigned_at": assigned_at.isoformat(),
              "role": "Lead mechanic", "notes": "Hydraulic repair"},
    )
    assert assignment.status_code == 201, assignment.text
    assignment_id = assignment.json()["id"]

    duplicate = client.post(
        f"/api/v1/companies/{company_id}/machinery/repairs/{repair_id}/assignments",
        headers=headers,
        json={"employee_id": employee_id, "assigned_at": assigned_at.isoformat()},
    )
    assert duplicate.status_code == 409

    listed = client.get(
        f"/api/v1/companies/{company_id}/machinery/repairs/{repair_id}/assignments?active_only=true",
        headers=headers,
    )
    assert listed.status_code == 200
    assert len(listed.json()) == 1
    assert listed.json()[0]["role"] == "Lead mechanic"

    ended_at = assigned_at + timedelta(hours=3)
    ended = client.post(
        f"/api/v1/companies/{company_id}/machinery/repairs/{repair_id}/assignments/{assignment_id}/end",
        headers=headers, json={"unassigned_at": ended_at.isoformat()},
    )
    assert ended.status_code == 200, ended.text
    assert ended.json()["unassigned_at"] is not None

    progress = client.get(
        f"/api/v1/companies/{company_id}/machinery/repairs/{repair_id}/progress",
        headers=headers,
    )
    assert progress.status_code == 200
    assert progress.json() == []


def test_machinery_repair_labour_entries_are_attributable_and_assignment_scoped(api_context):
    from datetime import datetime, timedelta, timezone
    from app.database import SessionLocal
    from app.models import Employee
    from sqlalchemy import text
    from sqlalchemy.exc import DBAPIError

    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    _, machinery_type = _create_machinery_category_and_type(api_context)
    asset = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets",
        headers=headers,
        json={"asset_code": "LABOUR-TIME-001", "name": "Labour Time Test Loader",
              "machinery_type_id": machinery_type["id"]},
    )
    assert asset.status_code == 201, asset.text

    with SessionLocal() as db:
        mechanic = Employee(company_id=company_id, employee_number="LABOUR-TIME-EMP-01",
                            first_name="Time", last_name="Mechanic")
        unassigned = Employee(company_id=company_id, employee_number="LABOUR-TIME-EMP-02",
                              first_name="Unassigned", last_name="Mechanic")
        reviewer = Employee(company_id=company_id, employee_number="LABOUR-TIME-EMP-03",
                            first_name="Independent", last_name="Reviewer")
        db.add_all([mechanic, unassigned, reviewer])
        db.commit()
        mechanic_id = str(mechanic.id)
        unassigned_id = str(unassigned.id)
        reviewer_id = str(reviewer.id)

    repair = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset.json()['id']}/repairs",
        headers=headers, json={"repair_code": "LABOUR-TIME-REPAIR-001"},
    )
    assert repair.status_code == 201, repair.text
    repair_id = repair.json()["id"]
    now = datetime.now(timezone.utc)
    assignment = client.post(
        f"/api/v1/companies/{company_id}/machinery/repairs/{repair_id}/assignments",
        headers=headers,
        json={"employee_id": mechanic_id,
              "assigned_at": (now - timedelta(hours=2)).isoformat(),
              "role": "Mechanic"},
    )
    assert assignment.status_code == 201, assignment.text

    labour_url = f"/api/v1/companies/{company_id}/machinery/repairs/{repair_id}/labour-entries"
    payload = {
        "employee_id": mechanic_id,
        "worked_at": (now - timedelta(hours=1)).isoformat(),
        "minutes_spent": 30,
        "work_description": "Removed hydraulic pump and inspected seals",
    }
    recorded = client.post(labour_url, headers=headers, json=payload)
    assert recorded.status_code == 201, recorded.text
    assert recorded.json()["employee_id"] == mechanic_id
    assert recorded.json()["recorded_by_user_id"] == api_context["user_id"]

    assert recorded.json()["minutes_spent"] == 30

    # Independent labour review is append-only, attributable and chronological.
    approval_url = f"{labour_url}/{recorded.json()['id']}/approvals"
    review_payload = {
        "approved_by_employee_id": reviewer_id,
        "outcome": "approved",
        "decided_at": now.isoformat(),
        "notes": "Work checked against the repair record and accepted.",
    }
    self_review = client.post(approval_url, headers=headers, json={
        **review_payload, "approved_by_employee_id": mechanic_id,
    })
    assert self_review.status_code == 409, self_review.text
    early_review = client.post(approval_url, headers=headers, json={
        **review_payload, "decided_at": (now - timedelta(hours=2)).isoformat(),
    })
    assert early_review.status_code == 422, early_review.text
    approved = client.post(approval_url, headers=headers, json=review_payload)
    assert approved.status_code == 201, approved.text
    assert approved.json()["labour_entry_id"] == recorded.json()["id"]
    assert approved.json()["approved_by_employee_id"] == reviewer_id
    assert approved.json()["recorded_by_user_id"] == api_context["user_id"]
    assert approved.json()["outcome"] == "approved"
    approvals = client.get(approval_url, headers=headers)
    assert approvals.status_code == 200, approvals.text
    assert len(approvals.json()) == 1
    assert approvals.json()[0]["id"] == approved.json()["id"]
    stale_review = client.post(approval_url, headers=headers, json=review_payload)
    assert stale_review.status_code == 409, stale_review.text
    later_rejection = client.post(approval_url, headers=headers, json={
        **review_payload, "outcome": "rejected",
        "decided_at": (now + timedelta(minutes=1)).isoformat(),
        "notes": "Additional supporting detail is required.",
    })
    assert later_rejection.status_code == 201, later_rejection.text
    with SessionLocal() as db:
        with pytest.raises(DBAPIError):
            db.execute(text(
                "UPDATE machinery_repair_labour_approval_events SET notes = 'tampered' WHERE id = :id"
            ), {"id": approved.json()["id"]})
        db.rollback()
        with pytest.raises(DBAPIError):
            db.execute(text(
                "DELETE FROM machinery_repair_labour_approval_events WHERE id = :id"
            ), {"id": approved.json()["id"]})
        db.rollback()
    approvals = client.get(approval_url, headers=headers)
    assert [row["outcome"] for row in approvals.json()] == ["approved", "rejected"]

    # Labour evidence is append-only at the database boundary, not merely
    # because the API currently exposes no edit or delete route.
    with SessionLocal() as db:
        with pytest.raises(DBAPIError):
            db.execute(
                text("UPDATE machinery_repair_labour_entries SET minutes_spent = 31 WHERE id = :id"),
                {"id": recorded.json()["id"]},
            )
        db.rollback()
        with pytest.raises(DBAPIError):
            db.execute(
                text("DELETE FROM machinery_repair_labour_entries WHERE id = :id"),
                {"id": recorded.json()["id"]},
            )
        db.rollback()

    overlapping_entry = client.post(
        labour_url, headers=headers,
        json={**payload, "work_description": "Duplicate overlapping labour interval"},
    )
    assert overlapping_entry.status_code == 409

    ended_at = now - timedelta(minutes=30)
    ended = client.post(
        f"/api/v1/companies/{company_id}/machinery/repairs/{repair_id}/assignments/{assignment.json()['id']}/end",
        headers=headers, json={"unassigned_at": ended_at.isoformat()},
    )
    assert ended.status_code == 200, ended.text

    duration_crosses_assignment_end = client.post(
        labour_url, headers=headers, json={**payload, "minutes_spent": 90},
    )
    assert duration_crosses_assignment_end.status_code == 409

    history = client.get(labour_url, headers=headers)
    assert history.status_code == 200
    assert len(history.json()) == 1
    assert history.json()[0]["work_description"] == payload["work_description"]

    filtered = client.get(labour_url, headers=headers, params={"employee_id": mechanic_id})
    assert filtered.status_code == 200
    assert len(filtered.json()) == 1

    summary = client.get(
        f"/api/v1/companies/{company_id}/machinery/repairs/{repair_id}/execution-summary",
        headers=headers,
    )
    assert summary.status_code == 200, summary.text
    summary_data = summary.json()
    assert summary_data["repair_id"] == repair_id
    assert summary_data["labour_entry_count"] == 1
    assert summary_data["total_labour_minutes"] == 30
    assert summary_data["labour_by_employee"][0]["employee_id"] == mechanic_id
    assert summary_data["parts_issue_count"] == 0
    assert summary_data["parts_issued"] == []
    assert summary_data["measure"] == "issued_quantity_not_consumption"

    wrong_mechanic = client.post(
        labour_url, headers=headers,
        json={**payload, "employee_id": unassigned_id},
    )
    assert wrong_mechanic.status_code == 409

    invalid_duration = client.post(
        labour_url, headers=headers, json={**payload, "minutes_spent": 0},
    )
    assert invalid_duration.status_code == 422

    blank_description = client.post(
        labour_url, headers=headers, json={**payload, "work_description": "   "},
    )
    assert blank_description.status_code == 422

    repair_after = client.get(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset.json()['id']}/repairs",
        headers=headers,
    )
    assert repair_after.status_code == 200
    assert repair_after.json()[0]["time_spent_minutes"] is None


def test_machinery_project_assignment_and_location_history(api_context):
    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    suffix = uuid.uuid4().hex[:10].upper()
    now = datetime.now(timezone.utc)

    project_response = client.post(
        f"/api/v1/companies/{company_id}/projects",
        headers=headers,
        json={"code": f"MACH-{suffix}", "name": "Machinery Allocation Test"},
    )
    assert project_response.status_code == 201, project_response.text
    project_id = project_response.json()["id"]

    first_location = client.post(
        f"/api/v1/companies/{company_id}/project-locations",
        headers=headers,
        json={"code": f"ML1-{suffix}", "name": "Camp 1 Workshop"},
    )
    assert first_location.status_code == 201, first_location.text
    second_location = client.post(
        f"/api/v1/companies/{company_id}/project-locations",
        headers=headers,
        json={"code": f"ML2-{suffix}", "name": "Camp 2 Work Area"},
    )
    assert second_location.status_code == 201, second_location.text

    _, machinery_type = _create_machinery_category_and_type(api_context)
    asset = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets",
        headers=headers,
        json={"asset_code": f"MP-{suffix}", "name": "Project Assignment Excavator",
              "machinery_type_id": machinery_type["id"]},
    )
    assert asset.status_code == 201, asset.text
    asset_id = asset.json()["id"]

    assignment_url = (
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/project-assignments"
    )
    assignment = client.post(
        assignment_url,
        headers=headers,
        json={"project_id": project_id, "start_at": (now - timedelta(hours=1)).isoformat(),
              "purpose": "Excavation works", "notes": "Initial deployment"},
    )
    assert assignment.status_code == 201, assignment.text
    assignment_id = assignment.json()["id"]
    assert assignment.json()["assigned_by_user_id"] == api_context["user_id"]

    duplicate = client.post(
        assignment_url,
        headers=headers,
        json={"project_id": project_id, "start_at": now.isoformat()},
    )
    assert duplicate.status_code == 409

    current = client.get(assignment_url, headers=headers)
    assert current.status_code == 200
    assert [item["id"] for item in current.json()] == [assignment_id]

    ended = client.post(
        f"{assignment_url}/{assignment_id}/end",
        headers=headers,
        json={"end_at": (now + timedelta(minutes=1)).isoformat()},
    )
    assert ended.status_code == 200, ended.text
    assert ended.json()["end_at"] is not None

    history = client.get(assignment_url, headers=headers, params={"include_history": True})
    assert history.status_code == 200
    assert [item["id"] for item in history.json()] == [assignment_id]

    location_url = (
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/location-events"
    )
    arrival = client.post(
        location_url,
        headers=headers,
        json={"event_type": "arrival", "to_location_id": first_location.json()["id"],
              "effective_at": now.isoformat(), "reason": "Delivered to Camp 1 workshop"},
    )
    assert arrival.status_code == 201, arrival.text
    assert arrival.json()["from_location_id"] is None

    transfer_at = now + timedelta(minutes=5)
    transfer = client.post(
        location_url,
        headers=headers,
        json={"event_type": "transfer", "to_location_id": second_location.json()["id"],
              "effective_at": transfer_at.isoformat(), "reason": "Moved to Camp 2"},
    )
    assert transfer.status_code == 201, transfer.text
    assert transfer.json()["from_location_id"] == first_location.json()["id"]

    backdated = client.post(
        location_url,
        headers=headers,
        json={"event_type": "transfer", "to_location_id": first_location.json()["id"],
              "effective_at": (now + timedelta(minutes=2)).isoformat(),
              "reason": "Backdated location correction"},
    )
    assert backdated.status_code == 409

    location_history = client.get(location_url, headers=headers)
    assert location_history.status_code == 200
    assert [item["event_type"] for item in location_history.json()] == ["transfer", "arrival"]

    current_location = client.get(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/location",
        headers=headers,
    )
    assert current_location.status_code == 200, current_location.text
    assert current_location.json()["id"] == transfer.json()["id"]

    historical_location = client.get(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/location",
        headers=headers,
        params={"at": (now + timedelta(minutes=2)).isoformat()},
    )
    assert historical_location.status_code == 200, historical_location.text
    assert historical_location.json()["id"] == arrival.json()["id"]

    before_first_location = client.get(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/location",
        headers=headers,
        params={"at": (now - timedelta(minutes=1)).isoformat()},
    )
    assert before_first_location.status_code == 200
    assert before_first_location.json() is None

    naive_lookup = client.get(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/location",
        headers=headers,
        params={"at": now.replace(tzinfo=None).isoformat()},
    )
    assert naive_lookup.status_code == 422


def test_machinery_operational_status_history_and_as_of_lookup(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    user_id = uuid.UUID(api_context["user_id"])
    headers = api_context["headers"]
    suffix = uuid.uuid4().hex[:8].upper()
    _, machinery_type = _create_machinery_category_and_type(api_context)
    asset_response = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets",
        headers=headers,
        json={"asset_code": f"STATUS-{suffix}", "name": "Status history test machine",
              "machinery_type_id": machinery_type["id"]},
    )
    assert asset_response.status_code == 201, asset_response.text
    asset_id = uuid.UUID(asset_response.json()["id"])
    first_at = datetime.now(timezone.utc) - timedelta(hours=2)
    second_at = first_at + timedelta(hours=1)
    with SessionLocal() as db:
        db.add_all([
            MachineryOperationalStatusEvent(
                company_id=company_id, machinery_asset_id=asset_id,
                status="under_maintenance", effective_at=first_at,
                reason="Scheduled service", recorded_by_user_id=user_id,
            ),
            MachineryOperationalStatusEvent(
                company_id=company_id, machinery_asset_id=asset_id,
                status="available", effective_at=second_at,
                reason="Service completed", recorded_by_user_id=user_id,
            ),
        ])
        db.commit()

    base_url = f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}"
    current = client.get(f"{base_url}/operational-status", headers=headers)
    assert current.status_code == 200, current.text
    assert current.json()["status"] == "available"

    historical = client.get(
        f"{base_url}/operational-status", headers=headers,
        params={"at": (first_at + timedelta(minutes=30)).isoformat()},
    )
    assert historical.status_code == 200, historical.text
    assert historical.json()["status"] == "under_maintenance"

    before_history = client.get(
        f"{base_url}/operational-status", headers=headers,
        params={"at": (first_at - timedelta(minutes=1)).isoformat()},
    )
    assert before_history.status_code == 200
    assert before_history.json() is None

    naive = client.get(
        f"{base_url}/operational-status", headers=headers,
        params={"at": first_at.replace(tzinfo=None).isoformat()},
    )
    assert naive.status_code == 422

    history = client.get(f"{base_url}/operational-status-events", headers=headers)
    assert history.status_code == 200, history.text
    assert [row["status"] for row in history.json()] == ["available", "under_maintenance"]
    page = client.get(
        f"{base_url}/operational-status-events", headers=headers,
        params={"limit": 1, "offset": 1},
    )
    assert page.status_code == 200
    assert [row["status"] for row in page.json()] == ["under_maintenance"]


def test_machinery_meter_reading_history_and_monotonicity(api_context):
    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    _, machinery_type = _create_machinery_category_and_type(api_context)
    asset_response = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets",
        headers=headers,
        json={"asset_code": "METER-001", "name": "Meter Test Excavator",
              "machinery_type_id": machinery_type["id"]},
    )
    assert asset_response.status_code == 201, asset_response.text
    asset_id = asset_response.json()["id"]
    now = datetime.now(timezone.utc)
    base_url = f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/meter-readings"

    first = client.post(
        base_url, headers=headers,
        json={"meter_type": "hour_meter", "reading_value": "1250.5", "unit": "hours",
              "reading_at": now.isoformat(), "source": "manual", "notes": "Weekly check"},
    )
    assert first.status_code == 201, first.text
    assert first.json()["reading_value"] == "1250.50"

    backwards = client.post(
        base_url, headers=headers,
        json={"meter_type": "hour_meter", "reading_value": "1249", "unit": "hours",
              "reading_at": (now + timedelta(hours=1)).isoformat()},
    )
    assert backwards.status_code == 422

    duplicate_time = client.post(
        base_url, headers=headers,
        json={"meter_type": "hour_meter", "reading_value": "1251", "unit": "hours",
              "reading_at": now.isoformat()},
    )
    assert duplicate_time.status_code == 409

    later = client.post(
        base_url, headers=headers,
        json={"meter_type": "hour_meter", "reading_value": "1251.25", "unit": "hours",
              "reading_at": (now + timedelta(hours=1)).isoformat(), "source": "service_report"},
    )
    assert later.status_code == 201, later.text

    listed = client.get(base_url, headers=headers)
    assert listed.status_code == 200
    assert [row["reading_value"] for row in listed.json()] == ["1251.25", "1250.50"]


def test_machinery_operator_assignment_requires_current_equipment_authorisation(api_context):
    from app.models import CompetencyDefinition, Employee, EmployeeCompetencyAssessment, EmployeeOperationalAuthorisation, MachineryAsset, MachineryTypeAuthorisationRequirement

    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    suffix = uuid.uuid4().hex[:10].upper()
    now = datetime.now(timezone.utc)
    today = now.date()
    _, machinery_type = _create_machinery_category_and_type(api_context)
    asset = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets",
        headers=headers,
        json={"asset_code": f"OP-{suffix}", "name": "Operator Test Excavator",
              "machinery_type_id": machinery_type["id"]},
    )
    assert asset.status_code == 201, asset.text
    employee = client.post(
        "/api/v1/employees", headers=headers,
        json={"company_id": company_id, "employee_number": f"OP-{suffix}",
              "first_name": "Machinery", "last_name": "Operator"},
    )
    assert employee.status_code == 201, employee.text
    employee_id = employee.json()["id"]
    definition = client.post(
        f"/api/v1/companies/{company_id}/authorisation-definitions",
        headers=headers,
        json={"code": f"EXC-AUTH-{suffix}", "name": "Excavator operation",
              "scope_type": "equipment_type"},
    )
    assert definition.status_code == 201, definition.text
    definition_id = definition.json()["id"]
    with SessionLocal() as db:
        db.add(MachineryTypeAuthorisationRequirement(
            company_id=uuid.UUID(company_id),
            machinery_type_id=uuid.UUID(machinery_type["id"]),
            authorisation_definition_id=uuid.UUID(definition_id),
            minimum_authorisation_level="INDEPENDENT", is_required=True,
            created_by_user_id=uuid.UUID(api_context["user_id"]),
        ))
        db.commit()
    grant = client.post(
        f"/api/v1/companies/{company_id}/employees/{employee_id}/authorisations",
        headers=headers,
        json={"authorisation_definition_id": definition_id,
              "scope_code": machinery_type["code"],
              "authorisation_level": "independent",
              "effective_start_date": today.isoformat(),
              "expiry_date": (today + timedelta(days=30)).isoformat(),
              "grant_reason": "Approved following practical machinery assessment."},
    )
    assert grant.status_code == 201, grant.text
    from app.models import SafetyOperationalRestriction, SafetyRestrictionTarget

    restricted_employee = client.post(
        "/api/v1/employees", headers=headers,
        json={"company_id": company_id, "employee_number": f"OP-R-{suffix}",
              "first_name": "Restricted", "last_name": "Operator"},
    )
    assert restricted_employee.status_code == 201, restricted_employee.text
    with SessionLocal() as db:
        restriction = SafetyOperationalRestriction(
            company_id=uuid.UUID(company_id),
            restriction_code=f"OP-RESTRICT-{suffix}",
            restriction_type="employee_task_restricted",
            severity="high",
            status="active",
            reason="Operator task restriction pending review",
            imposed_at=now,
            imposed_by_employee_id=uuid.UUID(employee_id),
            created_by_user_id=uuid.UUID(api_context["user_id"]),
        )
        db.add(restriction)
        db.flush()
        db.add(SafetyRestrictionTarget(
            company_id=uuid.UUID(company_id),
            restriction_id=restriction.id,
            target_type="employee",
            employee_id=uuid.UUID(restricted_employee.json()["id"]),
        ))
        db.commit()
    restricted_supervisor_grant = client.post(
        f"/api/v1/companies/{company_id}/employees/{restricted_employee.json()['id']}/authorisations",
        headers=headers,
        json={"authorisation_definition_id": definition_id,
              "scope_code": machinery_type["code"],
              "authorisation_level": "independent",
              "effective_start_date": today.isoformat(),
              "expiry_date": (today + timedelta(days=30)).isoformat(),
              "grant_reason": "Approved following practical machinery assessment."},
    )
    assert restricted_supervisor_grant.status_code == 201, restricted_supervisor_grant.text
    url = f"/api/v1/companies/{company_id}/machinery/assets/{asset.json()['id']}/operator-assignments"
    restricted_supervisor_assignment = client.post(
        url, headers=headers,
        json={"employee_id": employee_id, "assignment_type": "supervised",
              "supervisor_employee_id": restricted_employee.json()["id"],
              "supervisor_authorisation_id": restricted_supervisor_grant.json()["id"],
              "start_at": (now + timedelta(minutes=1)).isoformat()},
    )
    assert restricted_supervisor_assignment.status_code == 409, restricted_supervisor_assignment.text
    assert "active safety restriction" in restricted_supervisor_assignment.json()["detail"].lower()

    restricted_assignment = client.post(
        url, headers=headers,
        json={"employee_id": restricted_employee.json()["id"],
              "assignment_type": "independent", "start_at": now.isoformat()},
    )
    assert restricted_assignment.status_code == 409, restricted_assignment.text

    self_supervised = client.post(
        url, headers=headers,
        json={"employee_id": employee_id, "assignment_type": "supervised",
              "supervisor_employee_id": employee_id,
              "supervisor_authorisation_id": grant.json()["id"],
              "start_at": now.isoformat()},
    )
    assert self_supervised.status_code == 422, self_supervised.text
    assert "cannot supervise their own" in str(self_supervised.json()["detail"]).lower()

    assigned = client.post(
        url, headers=headers,
        json={"employee_id": employee_id, "assignment_type": "independent",
              "authorisation_id": grant.json()["id"], "start_at": now.isoformat(),
              "notes": "Day shift operator"},
    )
    assert assigned.status_code == 201, assigned.text
    assignment_id = assigned.json()["id"]
    assert assigned.json()["assigned_by_user_id"] == api_context["user_id"]
    overview = client.get(
        f"/api/v1/companies/{company_id}/machinery/overview",
        headers=headers,
    )
    assert overview.status_code == 200, overview.text
    overview_data = overview.json()
    assert overview_data["summary"]["current_operator_assignments"] == 1
    assert len(overview_data["active_operators"]) == 1
    assert overview_data["active_operators"][0]["employee_id"] == employee_id
    assert overview_data["active_operators"][0]["asset_code"] == asset.json()["asset_code"]
    duplicate = client.post(
        url, headers=headers,
        json={"employee_id": employee_id, "assignment_type": "independent",
              "authorisation_id": grant.json()["id"],
              "start_at": (now + timedelta(minutes=5)).isoformat()},
    )
    assert duplicate.status_code == 409
    ended = client.post(
        f"{url}/{assignment_id}/end", headers=headers,
        json={"end_at": (now + timedelta(hours=8)).isoformat()},
    )
    assert ended.status_code == 200, ended.text
    history = client.get(url, headers=headers, params={"include_history": True})
    assert history.status_code == 200
    assert len(history.json()) == 1
    assert history.json()[0]["end_at"] is not None

    historical_active = client.get(
        url, headers=headers,
        params={"as_of": (now + timedelta(hours=1)).isoformat()},
    )
    assert historical_active.status_code == 200, historical_active.text
    assert [row["id"] for row in historical_active.json()] == [assignment_id]

    before_assignment = client.get(
        url, headers=headers,
        params={"as_of": (now - timedelta(minutes=1)).isoformat()},
    )
    assert before_assignment.status_code == 200
    assert before_assignment.json() == []

    after_assignment = client.get(
        url, headers=headers,
        params={"as_of": (now + timedelta(hours=9)).isoformat()},
    )
    assert after_assignment.status_code == 200
    assert after_assignment.json() == []

    company_history_url = f"/api/v1/companies/{company_id}/machinery/operator-assignments"
    supervised_operator = client.post(
        "/api/v1/employees", headers=headers,
        json={"company_id": company_id, "employee_number": f"OP-SUP-{suffix}",
              "first_name": "Supervised", "last_name": "Operator"},
    )
    assert supervised_operator.status_code == 201, supervised_operator.text
    supervised_grant = client.post(
        f"/api/v1/companies/{company_id}/employees/{supervised_operator.json()['id']}/authorisations",
        headers=headers,
        json={"authorisation_definition_id": definition_id,
              "scope_code": machinery_type["code"],
              "authorisation_level": "independent",
              "effective_start_date": today.isoformat(),
              "expiry_date": (today + timedelta(days=30)).isoformat(),
              "grant_reason": "Approved following practical machinery assessment."},
    )
    assert supervised_grant.status_code == 201, supervised_grant.text
    with SessionLocal() as db:
        competency_definition_code = f"OP-COMP-{suffix}"
        competency = CompetencyDefinition(
            company_id=uuid.UUID(company_id),
            code=competency_definition_code,
            name="Machinery practical operation",
            category_code="MACHINERY",
        )
        db.add(competency)
        db.flush()
        competency_definition_id = str(competency.id)
        other_competency = CompetencyDefinition(
            company_id=uuid.UUID(company_id),
            code=f"OP-COMP-OTHER-{suffix}",
            name="Other machinery competency",
            category_code="MACHINERY",
        )
        db.add(other_competency)
        db.flush()
        other_competency_definition_id = str(other_competency.id)
        operator_assessment = EmployeeCompetencyAssessment(
            company_id=uuid.UUID(company_id),
            employee_id=uuid.UUID(employee_id),
            competency_definition_id=competency.id,
            assessed_at=now,
            assessment_method="practical_demonstration",
            outcome="demonstrated",
            assessed_level="independent",
            next_review_date=today + timedelta(days=30),
            findings="Operator demonstrated safe machinery operation.",
            assessed_by_user_id=uuid.UUID(api_context["user_id"]),
        )
        db.add(operator_assessment)
        db.flush()
        db.query(EmployeeOperationalAuthorisation).filter(
            EmployeeOperationalAuthorisation.id == uuid.UUID(grant.json()["id"]),
            EmployeeOperationalAuthorisation.company_id == uuid.UUID(company_id),
        ).update({EmployeeOperationalAuthorisation.supporting_assessment_id: operator_assessment.id})
        db.commit()
        operator_assessment_id = str(operator_assessment.id)

    with SessionLocal() as db:
        db.query(EmployeeOperationalAuthorisation).filter(
            EmployeeOperationalAuthorisation.id.in_([
                uuid.UUID(grant.json()["id"]), uuid.UUID(supervised_grant.json()["id"]),
            ]),
            EmployeeOperationalAuthorisation.company_id == uuid.UUID(company_id),
        ).update({
            EmployeeOperationalAuthorisation.conditions: "Pre-start inspection and direct supervisor briefing required",
            EmployeeOperationalAuthorisation.restrictions: "No night operation; avoid unstable ground",
        }, synchronize_session=False)
        db.query(EmployeeOperationalAuthorisation).filter(
            EmployeeOperationalAuthorisation.id == uuid.UUID(supervised_grant.json()["id"]),
            EmployeeOperationalAuthorisation.company_id == uuid.UUID(company_id),
        ).update({
            EmployeeOperationalAuthorisation.conditions: "Supervised operation until practical review",
            EmployeeOperationalAuthorisation.restrictions: "No operation on saturated ground",
        })
        db.commit()
    supervised_assignment = client.post(
        url, headers=headers,
        json={"employee_id": supervised_operator.json()["id"],
              "assignment_type": "supervised",
              "supervisor_employee_id": employee_id,
              "supervisor_authorisation_id": grant.json()["id"],
              "start_at": (now + timedelta(hours=9)).isoformat()},
    )
    assert supervised_assignment.status_code == 201, supervised_assignment.text

    supervisor_filtered_history = client.get(
        company_history_url, headers=headers,
        params={"supervisor_employee_id": employee_id, "include_history": True},
    )
    assert supervisor_filtered_history.status_code == 200, supervisor_filtered_history.text
    assert [row["id"] for row in supervisor_filtered_history.json()] == [
        supervised_assignment.json()["id"]
    ]
    foreign_supervisor_filter = client.get(
        company_history_url, headers=headers,
        params={"supervisor_employee_id": str(uuid.uuid4()), "include_history": True},
    )
    assert foreign_supervisor_filter.status_code == 404

    asset_filtered_history = client.get(
        company_history_url, headers=headers,
        params={"machinery_asset_id": asset.json()["id"], "include_history": True},
    )
    assert asset_filtered_history.status_code == 200, asset_filtered_history.text
    assert {row["id"] for row in asset_filtered_history.json()} == {
        assignment_id, supervised_assignment.json()["id"]
    }

    type_filtered_history = client.get(
        company_history_url, headers=headers,
        params={"assignment_type": "independent", "include_history": True},
    )
    assert type_filtered_history.status_code == 200, type_filtered_history.text
    assert [row["id"] for row in type_filtered_history.json()] == [assignment_id]

    machinery_type_filtered_history = client.get(
        company_history_url, headers=headers,
        params={"machinery_type_id": machinery_type["id"], "include_history": True},
    )
    assert machinery_type_filtered_history.status_code == 200, machinery_type_filtered_history.text
    assert {row["id"] for row in machinery_type_filtered_history.json()} == {
        assignment_id, supervised_assignment.json()["id"]
    }
    _, other_machinery_type = _create_machinery_category_and_type(api_context)
    other_type_history = client.get(
        company_history_url, headers=headers,
        params={"machinery_type_id": other_machinery_type["id"], "include_history": True},
    )
    assert other_type_history.status_code == 200, other_type_history.text
    assert other_type_history.json() == []
    foreign_type_filter = client.get(
        company_history_url, headers=headers,
        params={"machinery_type_id": str(uuid.uuid4()), "include_history": True},
    )
    assert foreign_type_filter.status_code == 404

    combined_type_filter = client.get(
        company_history_url, headers=headers,
        params={"machinery_type_id": machinery_type["id"],
                "assignment_type": "supervised", "include_history": True},
    )
    assert combined_type_filter.status_code == 200, combined_type_filter.text
    assert [row["id"] for row in combined_type_filter.json()] == [
        supervised_assignment.json()["id"]
    ]

    operator_authorisation_history = client.get(
        company_history_url, headers=headers,
        params={"authorisation_id": grant.json()["id"], "include_history": True},
    )
    assert operator_authorisation_history.status_code == 200, operator_authorisation_history.text
    assert [row["id"] for row in operator_authorisation_history.json()] == [assignment_id]
    supervisor_authorisation_history = client.get(
        company_history_url, headers=headers,
        params={"supervisor_authorisation_id": grant.json()["id"], "include_history": True},
    )
    assert supervisor_authorisation_history.status_code == 200, supervisor_authorisation_history.text
    assert [row["id"] for row in supervisor_authorisation_history.json()] == [
        supervised_assignment.json()["id"]
    ]
    foreign_operator_authorisation_filter = client.get(
        company_history_url, headers=headers,
        params={"authorisation_id": str(uuid.uuid4()), "include_history": True},
    )
    assert foreign_operator_authorisation_filter.status_code == 404
    foreign_supervisor_authorisation_filter = client.get(
        company_history_url, headers=headers,
        params={"supervisor_authorisation_id": str(uuid.uuid4()), "include_history": True},
    )
    assert foreign_supervisor_authorisation_filter.status_code == 404

    operator_authorisation_active_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_status": "active", "include_history": True},
    )
    assert operator_authorisation_active_filter.status_code == 200, operator_authorisation_active_filter.text
    assert [row["id"] for row in operator_authorisation_active_filter.json()] == [assignment_id]
    operator_authorisation_suspended_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_status": "suspended", "include_history": True},
    )
    assert operator_authorisation_suspended_filter.status_code == 200
    assert operator_authorisation_suspended_filter.json() == []
    supervisor_authorisation_active_filter = client.get(
        company_history_url, headers=headers,
        params={"supervisor_authorisation_status": "active", "include_history": True},
    )
    assert supervisor_authorisation_active_filter.status_code == 200, supervisor_authorisation_active_filter.text
    assert [row["id"] for row in supervisor_authorisation_active_filter.json()] == [
        supervised_assignment.json()["id"]
    ]
    invalid_authorisation_status = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_status": "expired", "include_history": True},
    )
    assert invalid_authorisation_status.status_code == 422

    operator_level_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_level": "independent", "include_history": True},
    )
    assert operator_level_filter.status_code == 200, operator_level_filter.text
    assert [row["id"] for row in operator_level_filter.json()] == [assignment_id]
    supervisor_level_filter = client.get(
        company_history_url, headers=headers,
        params={"supervisor_authorisation_level": "independent", "include_history": True},
    )
    assert supervisor_level_filter.status_code == 200, supervisor_level_filter.text
    assert [row["id"] for row in supervisor_level_filter.json()] == [
        supervised_assignment.json()["id"]
    ]
    nonmatching_operator_level_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_level": "trainee", "include_history": True},
    )
    assert nonmatching_operator_level_filter.status_code == 200
    assert nonmatching_operator_level_filter.json() == []
    empty_operator_level_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_level": "", "include_history": True},
    )
    assert empty_operator_level_filter.status_code == 422

    operator_definition_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_definition_id": definition_id, "include_history": True},
    )
    assert operator_definition_filter.status_code == 200, operator_definition_filter.text
    assert [row["id"] for row in operator_definition_filter.json()] == [assignment_id]
    supervisor_definition_filter = client.get(
        company_history_url, headers=headers,
        params={"supervisor_authorisation_definition_id": definition_id, "include_history": True},
    )
    assert supervisor_definition_filter.status_code == 200, supervisor_definition_filter.text
    assert [row["id"] for row in supervisor_definition_filter.json()] == [
        supervised_assignment.json()["id"]
    ]
    other_definition = client.post(
        f"/api/v1/companies/{company_id}/authorisation-definitions",
        headers=headers,
        json={"code": f"OTHER-AUTH-{suffix}", "name": "Other operational permission",
              "scope_type": "activity"},
    )
    assert other_definition.status_code == 201, other_definition.text
    nonmatching_definition_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_definition_id": other_definition.json()["id"],
                "include_history": True},
    )
    assert nonmatching_definition_filter.status_code == 200, nonmatching_definition_filter.text
    assert nonmatching_definition_filter.json() == []
    invalid_operator_definition_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_definition_id": str(uuid.uuid4()), "include_history": True},
    )
    assert invalid_operator_definition_filter.status_code == 404
    invalid_supervisor_definition_filter = client.get(
        company_history_url, headers=headers,
        params={"supervisor_authorisation_definition_id": str(uuid.uuid4()), "include_history": True},
    )
    assert invalid_supervisor_definition_filter.status_code == 404

    operator_expiry_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_expires_on_or_before": (today + timedelta(days=30)).isoformat(),
                "include_history": True},
    )
    assert operator_expiry_filter.status_code == 200, operator_expiry_filter.text
    assert [row["id"] for row in operator_expiry_filter.json()] == [assignment_id]
    operator_not_yet_expiring = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_expires_on_or_before": (today + timedelta(days=29)).isoformat(),
                "include_history": True},
    )
    assert operator_not_yet_expiring.status_code == 200, operator_not_yet_expiring.text
    assert operator_not_yet_expiring.json() == []
    supervisor_expiry_filter = client.get(
        company_history_url, headers=headers,
        params={"supervisor_authorisation_expires_on_or_before": (today + timedelta(days=30)).isoformat(),
                "include_history": True},
    )
    assert supervisor_expiry_filter.status_code == 200, supervisor_expiry_filter.text
    assert [row["id"] for row in supervisor_expiry_filter.json()] == [
        supervised_assignment.json()["id"]
    ]
    invalid_operator_expiry_date = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_expires_on_or_before": "not-a-date", "include_history": True},
    )
    assert invalid_operator_expiry_date.status_code == 422

    with SessionLocal() as db:
        db.query(EmployeeOperationalAuthorisation).filter(
            EmployeeOperationalAuthorisation.id == uuid.UUID(grant.json()["id"]),
            EmployeeOperationalAuthorisation.company_id == uuid.UUID(company_id),
        ).update({EmployeeOperationalAuthorisation.expiry_date: None})
        db.commit()
    operator_has_expiry = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_has_expiry": True, "include_history": True},
    )
    assert operator_has_expiry.status_code == 200, operator_has_expiry.text
    assert operator_has_expiry.json() == []
    operator_has_no_expiry = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_has_expiry": False, "include_history": True},
    )
    assert operator_has_no_expiry.status_code == 200, operator_has_no_expiry.text
    assert [row["id"] for row in operator_has_no_expiry.json()] == [assignment_id]
    supervisor_has_expiry = client.get(
        company_history_url, headers=headers,
        params={"supervisor_authorisation_has_expiry": True, "include_history": True},
    )
    assert supervisor_has_expiry.status_code == 200, supervisor_has_expiry.text
    assert supervisor_has_expiry.json() == []
    supervisor_has_no_expiry = client.get(
        company_history_url, headers=headers,
        params={"supervisor_authorisation_has_expiry": False, "include_history": True},
    )
    assert supervisor_has_no_expiry.status_code == 200, supervisor_has_no_expiry.text
    assert [row["id"] for row in supervisor_has_no_expiry.json()] == [
        supervised_assignment.json()["id"]
    ]

    operator_effective_from = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_effective_on_or_after": today.isoformat(),
                "include_history": True},
    )
    assert operator_effective_from.status_code == 200, operator_effective_from.text
    assert [row["id"] for row in operator_effective_from.json()] == [assignment_id]
    operator_effective_before = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_effective_on_or_before": (today - timedelta(days=1)).isoformat(),
                "include_history": True},
    )
    assert operator_effective_before.status_code == 200, operator_effective_before.text
    assert operator_effective_before.json() == []
    supervisor_effective_from = client.get(
        company_history_url, headers=headers,
        params={"supervisor_authorisation_effective_on_or_after": today.isoformat(),
                "include_history": True},
    )
    assert supervisor_effective_from.status_code == 200, supervisor_effective_from.text
    assert [row["id"] for row in supervisor_effective_from.json()] == [
        supervised_assignment.json()["id"]
    ]
    supervisor_effective_before = client.get(
        company_history_url, headers=headers,
        params={"supervisor_authorisation_effective_on_or_before": (today - timedelta(days=1)).isoformat(),
                "include_history": True},
    )
    assert supervisor_effective_before.status_code == 200, supervisor_effective_before.text
    assert supervisor_effective_before.json() == []
    invalid_effective_date = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_effective_on_or_after": "not-a-date",
                "include_history": True},
    )
    assert invalid_effective_date.status_code == 422

    operator_reason_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_reason_contains": "PRACTICAL MACHINERY",
                "include_history": True},
    )
    assert operator_reason_filter.status_code == 200, operator_reason_filter.text
    assert [row["id"] for row in operator_reason_filter.json()] == [assignment_id]
    supervisor_reason_filter = client.get(
        company_history_url, headers=headers,
        params={"supervisor_authorisation_reason_contains": "practical machinery",
                "include_history": True},
    )
    assert supervisor_reason_filter.status_code == 200, supervisor_reason_filter.text
    assert [row["id"] for row in supervisor_reason_filter.json()] == [
        supervised_assignment.json()["id"]
    ]
    nonmatching_reason_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_reason_contains": "not present in the grant reason",
                "include_history": True},
    )
    assert nonmatching_reason_filter.status_code == 200, nonmatching_reason_filter.text
    assert nonmatching_reason_filter.json() == []
    empty_reason_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_reason_contains": "   ",
                "include_history": True},
    )
    assert empty_reason_filter.status_code == 422

    operator_assessment_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_assessment_id": operator_assessment_id,
                "include_history": True},
    )
    assert operator_assessment_filter.status_code == 200, operator_assessment_filter.text
    assert [row["id"] for row in operator_assessment_filter.json()] == [assignment_id]
    supervisor_assessment_filter = client.get(
        company_history_url, headers=headers,
        params={"supervisor_authorisation_assessment_id": operator_assessment_id,
                "include_history": True},
    )
    assert supervisor_assessment_filter.status_code == 200, supervisor_assessment_filter.text
    assert [row["id"] for row in supervisor_assessment_filter.json()] == [
        supervised_assignment.json()["id"]
    ]
    foreign_assessment_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_assessment_id": str(uuid.uuid4()),
                "include_history": True},
    )
    assert foreign_assessment_filter.status_code == 404

    operator_assessment_competency_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_assessment_competency_definition_id": competency_definition_id,
                "include_history": True},
    )
    assert operator_assessment_competency_filter.status_code == 200, operator_assessment_competency_filter.text
    assert [row["id"] for row in operator_assessment_competency_filter.json()] == [assignment_id]
    supervisor_assessment_competency_filter = client.get(
        company_history_url, headers=headers,
        params={"supervisor_authorisation_assessment_competency_definition_id": competency_definition_id,
                "include_history": True},
    )
    assert supervisor_assessment_competency_filter.status_code == 200, supervisor_assessment_competency_filter.text
    assert [row["id"] for row in supervisor_assessment_competency_filter.json()] == [
        supervised_assignment.json()["id"]
    ]
    nonmatching_operator_assessment_competency_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_assessment_competency_definition_id": other_competency_definition_id,
                "include_history": True},
    )
    assert nonmatching_operator_assessment_competency_filter.status_code == 200
    assert nonmatching_operator_assessment_competency_filter.json() == []
    unknown_supervisor_assessment_competency_filter = client.get(
        company_history_url, headers=headers,
        params={"supervisor_authorisation_assessment_competency_definition_id": str(uuid.uuid4()),
                "include_history": True},
    )
    assert unknown_supervisor_assessment_competency_filter.status_code == 404

    operator_assessment_competency_code_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_assessment_competency_definition_code": f" {competency_definition_code} ",
                "include_history": True},
    )
    assert operator_assessment_competency_code_filter.status_code == 200, operator_assessment_competency_code_filter.text
    assert [row["id"] for row in operator_assessment_competency_code_filter.json()] == [assignment_id]
    supervisor_assessment_competency_code_filter = client.get(
        company_history_url, headers=headers,
        params={"supervisor_authorisation_assessment_competency_definition_code": competency_definition_code,
                "include_history": True},
    )
    assert supervisor_assessment_competency_code_filter.status_code == 200, supervisor_assessment_competency_code_filter.text
    assert [row["id"] for row in supervisor_assessment_competency_code_filter.json()] == [
        supervised_assignment.json()["id"]
    ]
    nonmatching_assessment_competency_code_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_assessment_competency_definition_code": f"NO-MATCH-{suffix}",
                "include_history": True},
    )
    assert nonmatching_assessment_competency_code_filter.status_code == 200
    assert nonmatching_assessment_competency_code_filter.json() == []
    blank_assessment_competency_code_filter = client.get(
        company_history_url, headers=headers,
        params={"supervisor_authorisation_assessment_competency_definition_code": "   ",
                "include_history": True},
    )
    assert blank_assessment_competency_code_filter.status_code == 422

    operator_assessment_assessor_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_assessment_assessor_user_id": api_context["user_id"],
                "include_history": True},
    )
    assert operator_assessment_assessor_filter.status_code == 200, operator_assessment_assessor_filter.text
    assert [row["id"] for row in operator_assessment_assessor_filter.json()] == [assignment_id]
    supervisor_assessment_assessor_filter = client.get(
        company_history_url, headers=headers,
        params={"supervisor_authorisation_assessment_assessor_user_id": api_context["user_id"],
                "include_history": True},
    )
    assert supervisor_assessment_assessor_filter.status_code == 200, supervisor_assessment_assessor_filter.text
    assert [row["id"] for row in supervisor_assessment_assessor_filter.json()] == [
        supervised_assignment.json()["id"]
    ]
    unknown_assessment_assessor_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_assessment_assessor_user_id": str(uuid.uuid4()),
                "include_history": True},
    )
    assert unknown_assessment_assessor_filter.status_code == 404

    with SessionLocal() as db:
        assessor_username = db.scalar(select(User.username).where(
            User.id == uuid.UUID(api_context["user_id"])
        ))
    assert assessor_username
    operator_assessor_username_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_assessment_assessor_username_contains": assessor_username[2:],
                "include_history": True},
    )
    assert operator_assessor_username_filter.status_code == 200, operator_assessor_username_filter.text
    assert [row["id"] for row in operator_assessor_username_filter.json()] == [assignment_id]
    supervisor_assessor_username_filter = client.get(
        company_history_url, headers=headers,
        params={"supervisor_authorisation_assessment_assessor_username_contains": assessor_username.upper()[2:],
                "include_history": True},
    )
    assert supervisor_assessor_username_filter.status_code == 200, supervisor_assessor_username_filter.text
    assert [row["id"] for row in supervisor_assessor_username_filter.json()] == [
        supervised_assignment.json()["id"]
    ]
    unmatched_assessor_username_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_assessment_assessor_username_contains": "no-such-assessor-username",
                "include_history": True},
    )
    assert unmatched_assessor_username_filter.status_code == 200, unmatched_assessor_username_filter.text
    assert unmatched_assessor_username_filter.json() == []
    blank_assessor_username_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_assessment_assessor_username_contains": "   ",
                "include_history": True},
    )
    assert blank_assessor_username_filter.status_code == 422

    operator_assessor_active_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_assessment_assessor_is_active": True,
                "include_history": True},
    )
    assert operator_assessor_active_filter.status_code == 200, operator_assessor_active_filter.text
    assert [row["id"] for row in operator_assessor_active_filter.json()] == [assignment_id]
    operator_assessor_inactive_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_assessment_assessor_is_active": False,
                "include_history": True},
    )
    assert operator_assessor_inactive_filter.status_code == 200, operator_assessor_inactive_filter.text
    assert operator_assessor_inactive_filter.json() == []
    supervisor_assessor_active_filter = client.get(
        company_history_url, headers=headers,
        params={"supervisor_authorisation_assessment_assessor_is_active": True,
                "include_history": True},
    )
    assert supervisor_assessor_active_filter.status_code == 200, supervisor_assessor_active_filter.text
    assert [row["id"] for row in supervisor_assessor_active_filter.json()] == [
        supervised_assignment.json()["id"]
    ]
    supervisor_assessor_inactive_filter = client.get(
        company_history_url, headers=headers,
        params={"supervisor_authorisation_assessment_assessor_is_active": False,
                "include_history": True},
    )
    assert supervisor_assessor_inactive_filter.status_code == 200, supervisor_assessor_inactive_filter.text
    assert supervisor_assessor_inactive_filter.json() == []

    operator_assessor_membership_active_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_assessment_assessor_membership_is_active": True,
                "include_history": True},
    )
    assert operator_assessor_membership_active_filter.status_code == 200, operator_assessor_membership_active_filter.text
    assert [row["id"] for row in operator_assessor_membership_active_filter.json()] == [assignment_id]
    operator_assessor_membership_inactive_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_assessment_assessor_membership_is_active": False,
                "include_history": True},
    )
    assert operator_assessor_membership_inactive_filter.status_code == 200, operator_assessor_membership_inactive_filter.text
    assert operator_assessor_membership_inactive_filter.json() == []
    supervisor_assessor_membership_active_filter = client.get(
        company_history_url, headers=headers,
        params={"supervisor_authorisation_assessment_assessor_membership_is_active": True,
                "include_history": True},
    )
    assert supervisor_assessor_membership_active_filter.status_code == 200, supervisor_assessor_membership_active_filter.text
    assert [row["id"] for row in supervisor_assessor_membership_active_filter.json()] == [
        supervised_assignment.json()["id"]
    ]
    supervisor_assessor_membership_inactive_filter = client.get(
        company_history_url, headers=headers,
        params={"supervisor_authorisation_assessment_assessor_membership_is_active": False,
                "include_history": True},
    )
    assert supervisor_assessor_membership_inactive_filter.status_code == 200, supervisor_assessor_membership_inactive_filter.text
    assert supervisor_assessor_membership_inactive_filter.json() == []

    operator_assessment_outcome_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_assessment_outcome": "demonstrated",
                "include_history": True},
    )
    assert operator_assessment_outcome_filter.status_code == 200, operator_assessment_outcome_filter.text
    assert [row["id"] for row in operator_assessment_outcome_filter.json()] == [assignment_id]
    supervisor_assessment_outcome_filter = client.get(
        company_history_url, headers=headers,
        params={"supervisor_authorisation_assessment_outcome": "demonstrated",
                "include_history": True},
    )
    assert supervisor_assessment_outcome_filter.status_code == 200, supervisor_assessment_outcome_filter.text
    assert [row["id"] for row in supervisor_assessment_outcome_filter.json()] == [
        supervised_assignment.json()["id"]
    ]
    unmatched_assessment_outcome_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_assessment_outcome": "developing",
                "include_history": True},
    )
    assert unmatched_assessment_outcome_filter.status_code == 200, unmatched_assessment_outcome_filter.text
    assert unmatched_assessment_outcome_filter.json() == []

    operator_assessment_method_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_assessment_method": "practical_demonstration",
                "include_history": True},
    )
    assert operator_assessment_method_filter.status_code == 200, operator_assessment_method_filter.text
    assert [row["id"] for row in operator_assessment_method_filter.json()] == [assignment_id]
    supervisor_assessment_method_filter = client.get(
        company_history_url, headers=headers,
        params={"supervisor_authorisation_assessment_method": "practical_demonstration",
                "include_history": True},
    )
    assert supervisor_assessment_method_filter.status_code == 200, supervisor_assessment_method_filter.text
    assert [row["id"] for row in supervisor_assessment_method_filter.json()] == [
        supervised_assignment.json()["id"]
    ]
    unmatched_assessment_method_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_assessment_method": "direct_observation",
                "include_history": True},
    )
    assert unmatched_assessment_method_filter.status_code == 200, unmatched_assessment_method_filter.text
    assert unmatched_assessment_method_filter.json() == []
    invalid_assessment_method_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_assessment_method": "informal_chat",
                "include_history": True},
    )
    assert invalid_assessment_method_filter.status_code == 422

    operator_assessment_level_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_assessment_level": "  independent  ",
                "include_history": True},
    )
    assert operator_assessment_level_filter.status_code == 200, operator_assessment_level_filter.text
    assert [row["id"] for row in operator_assessment_level_filter.json()] == [assignment_id]
    supervisor_assessment_level_filter = client.get(
        company_history_url, headers=headers,
        params={"supervisor_authorisation_assessment_level": "INDEPENDENT",
                "include_history": True},
    )
    assert supervisor_assessment_level_filter.status_code == 200, supervisor_assessment_level_filter.text
    assert [row["id"] for row in supervisor_assessment_level_filter.json()] == [
        supervised_assignment.json()["id"]
    ]
    unmatched_assessment_level_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_assessment_level": "ADVANCED",
                "include_history": True},
    )
    assert unmatched_assessment_level_filter.status_code == 200, unmatched_assessment_level_filter.text
    assert unmatched_assessment_level_filter.json() == []
    blank_assessment_level_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_assessment_level": "   ",
                "include_history": True},
    )
    assert blank_assessment_level_filter.status_code == 422

    operator_assessment_date_lower_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_assessment_assessed_on_or_after": today.isoformat(),
                "include_history": True},
    )
    assert operator_assessment_date_lower_filter.status_code == 200, operator_assessment_date_lower_filter.text
    assert [row["id"] for row in operator_assessment_date_lower_filter.json()] == [assignment_id]
    operator_assessment_date_upper_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_assessment_assessed_on_or_before": today.isoformat(),
                "include_history": True},
    )
    assert operator_assessment_date_upper_filter.status_code == 200, operator_assessment_date_upper_filter.text
    assert [row["id"] for row in operator_assessment_date_upper_filter.json()] == [assignment_id]
    supervisor_assessment_date_filter = client.get(
        company_history_url, headers=headers,
        params={"supervisor_authorisation_assessment_assessed_on_or_after": today.isoformat(),
                "supervisor_authorisation_assessment_assessed_on_or_before": today.isoformat(),
                "include_history": True},
    )
    assert supervisor_assessment_date_filter.status_code == 200, supervisor_assessment_date_filter.text
    assert [row["id"] for row in supervisor_assessment_date_filter.json()] == [
        supervised_assignment.json()["id"]
    ]
    future_operator_assessment_date_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_assessment_assessed_on_or_after": (today + timedelta(days=1)).isoformat(),
                "include_history": True},
    )
    assert future_operator_assessment_date_filter.status_code == 200, future_operator_assessment_date_filter.text
    assert future_operator_assessment_date_filter.json() == []
    past_operator_assessment_date_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_assessment_assessed_on_or_before": (today - timedelta(days=1)).isoformat(),
                "include_history": True},
    )
    assert past_operator_assessment_date_filter.status_code == 200, past_operator_assessment_date_filter.text
    assert past_operator_assessment_date_filter.json() == []
    reversed_assessment_date_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_assessment_assessed_on_or_after": today.isoformat(),
                "operator_authorisation_assessment_assessed_on_or_before": (today - timedelta(days=1)).isoformat(),
                "include_history": True},
    )
    assert reversed_assessment_date_filter.status_code == 422

    operator_assessment_review_lower_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_assessment_review_on_or_after": (today + timedelta(days=30)).isoformat(),
                "include_history": True},
    )
    assert operator_assessment_review_lower_filter.status_code == 200, operator_assessment_review_lower_filter.text
    assert [row["id"] for row in operator_assessment_review_lower_filter.json()] == [assignment_id]
    operator_assessment_review_upper_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_assessment_review_on_or_before": (today + timedelta(days=30)).isoformat(),
                "include_history": True},
    )
    assert operator_assessment_review_upper_filter.status_code == 200, operator_assessment_review_upper_filter.text
    assert [row["id"] for row in operator_assessment_review_upper_filter.json()] == [assignment_id]
    supervisor_assessment_review_filter = client.get(
        company_history_url, headers=headers,
        params={"supervisor_authorisation_assessment_review_on_or_after": (today + timedelta(days=30)).isoformat(),
                "supervisor_authorisation_assessment_review_on_or_before": (today + timedelta(days=30)).isoformat(),
                "include_history": True},
    )
    assert supervisor_assessment_review_filter.status_code == 200, supervisor_assessment_review_filter.text
    assert [row["id"] for row in supervisor_assessment_review_filter.json()] == [
        supervised_assignment.json()["id"]
    ]
    future_assessment_review_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_assessment_review_on_or_after": (today + timedelta(days=31)).isoformat(),
                "include_history": True},
    )
    assert future_assessment_review_filter.status_code == 200, future_assessment_review_filter.text
    assert future_assessment_review_filter.json() == []
    past_assessment_review_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_assessment_review_on_or_before": (today + timedelta(days=29)).isoformat(),
                "include_history": True},
    )
    assert past_assessment_review_filter.status_code == 200, past_assessment_review_filter.text
    assert past_assessment_review_filter.json() == []
    reversed_assessment_review_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_assessment_review_on_or_after": (today + timedelta(days=31)).isoformat(),
                "operator_authorisation_assessment_review_on_or_before": (today + timedelta(days=29)).isoformat(),
                "include_history": True},
    )
    assert reversed_assessment_review_filter.status_code == 422

    operator_conditions_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_conditions_contains": "PRE-START INSPECTION",
                "include_history": True},
    )
    assert operator_conditions_filter.status_code == 200, operator_conditions_filter.text
    assert [row["id"] for row in operator_conditions_filter.json()] == [assignment_id]
    supervisor_conditions_filter = client.get(
        company_history_url, headers=headers,
        params={"supervisor_authorisation_conditions_contains": "pre-start inspection",
                "include_history": True},
    )
    assert supervisor_conditions_filter.status_code == 200, supervisor_conditions_filter.text
    assert [row["id"] for row in supervisor_conditions_filter.json()] == [
        supervised_assignment.json()["id"]
    ]
    operator_restrictions_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_restrictions_contains": "unstable ground",
                "include_history": True},
    )
    assert operator_restrictions_filter.status_code == 200, operator_restrictions_filter.text
    assert [row["id"] for row in operator_restrictions_filter.json()] == [assignment_id]
    supervisor_restrictions_filter = client.get(
        company_history_url, headers=headers,
        params={"supervisor_authorisation_restrictions_contains": "NIGHT OPERATION",
                "include_history": True},
    )
    assert supervisor_restrictions_filter.status_code == 200, supervisor_restrictions_filter.text
    assert [row["id"] for row in supervisor_restrictions_filter.json()] == [
        supervised_assignment.json()["id"]
    ]
    nonmatching_conditions_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_conditions_contains": "not in the conditions",
                "include_history": True},
    )
    assert nonmatching_conditions_filter.status_code == 200, nonmatching_conditions_filter.text
    assert nonmatching_conditions_filter.json() == []
    blank_restrictions_filter = client.get(
        company_history_url, headers=headers,
        params={"supervisor_authorisation_restrictions_contains": "   ",
                "include_history": True},
    )
    assert blank_restrictions_filter.status_code == 422

    operator_scope_type_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_scope_type": "equipment_type",
                "include_history": True},
    )
    assert operator_scope_type_filter.status_code == 200, operator_scope_type_filter.text
    assert [row["id"] for row in operator_scope_type_filter.json()] == [assignment_id]
    supervisor_scope_type_filter = client.get(
        company_history_url, headers=headers,
        params={"supervisor_authorisation_scope_type": "equipment_type",
                "include_history": True},
    )
    assert supervisor_scope_type_filter.status_code == 200, supervisor_scope_type_filter.text
    assert [row["id"] for row in supervisor_scope_type_filter.json()] == [
        supervised_assignment.json()["id"]
    ]
    nonmatching_scope_type_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_scope_type": "site",
                "include_history": True},
    )
    assert nonmatching_scope_type_filter.status_code == 200, nonmatching_scope_type_filter.text
    assert nonmatching_scope_type_filter.json() == []
    invalid_scope_type_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_scope_type": "machine",
                "include_history": True},
    )
    assert invalid_scope_type_filter.status_code == 422

    operator_scope_code_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_scope_code": machinery_type["code"],
                "include_history": True},
    )
    assert operator_scope_code_filter.status_code == 200, operator_scope_code_filter.text
    assert [row["id"] for row in operator_scope_code_filter.json()] == [assignment_id]
    supervisor_scope_code_filter = client.get(
        company_history_url, headers=headers,
        params={"supervisor_authorisation_scope_code": machinery_type["code"],
                "include_history": True},
    )
    assert supervisor_scope_code_filter.status_code == 200, supervisor_scope_code_filter.text
    assert [row["id"] for row in supervisor_scope_code_filter.json()] == [
        supervised_assignment.json()["id"]
    ]
    nonmatching_scope_code_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_scope_code": "NOT-" + machinery_type["code"],
                "include_history": True},
    )
    assert nonmatching_scope_code_filter.status_code == 200, nonmatching_scope_code_filter.text
    assert nonmatching_scope_code_filter.json() == []
    blank_scope_code_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_scope_code": "   ", "include_history": True},
    )
    assert blank_scope_code_filter.status_code == 422

    operator_scope_code_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_scope_code": machinery_type["code"],
                "include_history": True},
    )
    assert operator_scope_code_filter.status_code == 200, operator_scope_code_filter.text
    assert [row["id"] for row in operator_scope_code_filter.json()] == [assignment_id]
    supervisor_scope_code_filter = client.get(
        company_history_url, headers=headers,
        params={"supervisor_authorisation_scope_code": machinery_type["code"],
                "include_history": True},
    )
    assert supervisor_scope_code_filter.status_code == 200, supervisor_scope_code_filter.text
    assert [row["id"] for row in supervisor_scope_code_filter.json()] == [
        supervised_assignment.json()["id"]
    ]
    nonmatching_scope_code_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_scope_code": "NOT-" + machinery_type["code"],
                "include_history": True},
    )
    assert nonmatching_scope_code_filter.status_code == 200, nonmatching_scope_code_filter.text
    assert nonmatching_scope_code_filter.json() == []
    empty_scope_code_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_scope_code": "   ",
                "include_history": True},
    )
    assert empty_scope_code_filter.status_code == 422

    site = Site(company_id=uuid.UUID(company_id), code=f"AUTH-SITE-{suffix}", name="Authorisation Scope Test Site")
    with SessionLocal() as db:
        db.add(site)
        db.flush()
        site_id = site.id
        db.query(EmployeeOperationalAuthorisation).filter(
            EmployeeOperationalAuthorisation.id == uuid.UUID(grant.json()["id"]),
            EmployeeOperationalAuthorisation.company_id == uuid.UUID(company_id),
        ).update({
            EmployeeOperationalAuthorisation.scope_type: "site",
            EmployeeOperationalAuthorisation.scope_code: None,
            EmployeeOperationalAuthorisation.site_id: site_id,
        })
        db.commit()
    operator_site_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_site_id": str(site_id), "include_history": True},
    )
    assert operator_site_filter.status_code == 200, operator_site_filter.text
    assert [row["id"] for row in operator_site_filter.json()] == [assignment_id]
    supervisor_site_filter = client.get(
        company_history_url, headers=headers,
        params={"supervisor_authorisation_site_id": str(site_id), "include_history": True},
    )
    assert supervisor_site_filter.status_code == 200, supervisor_site_filter.text
    assert [row["id"] for row in supervisor_site_filter.json()] == [supervised_assignment.json()["id"]]
    nonmatching_site_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_site_id": str(uuid.uuid4()), "include_history": True},
    )
    assert nonmatching_site_filter.status_code == 404

    project = Project(company_id=uuid.UUID(company_id), code=f"AUTH-PROJECT-{suffix}", name="Authorisation Scope Test Project")
    with SessionLocal() as db:
        db.add(project)
        db.flush()
        project_id = project.id
        db.query(EmployeeOperationalAuthorisation).filter(
            EmployeeOperationalAuthorisation.id.in_([
                uuid.UUID(grant.json()["id"]),
                uuid.UUID(supervised_grant.json()["id"]),
            ]),
            EmployeeOperationalAuthorisation.company_id == uuid.UUID(company_id),
        ).update({
            EmployeeOperationalAuthorisation.scope_type: "project",
            EmployeeOperationalAuthorisation.scope_code: None,
            EmployeeOperationalAuthorisation.site_id: None,
            EmployeeOperationalAuthorisation.project_id: project_id,
        }, synchronize_session=False)
        db.commit()
    operator_project_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_project_id": str(project_id), "include_history": True},
    )
    assert operator_project_filter.status_code == 200, operator_project_filter.text
    assert [row["id"] for row in operator_project_filter.json()] == [assignment_id]
    supervisor_project_filter = client.get(
        company_history_url, headers=headers,
        params={"supervisor_authorisation_project_id": str(project_id), "include_history": True},
    )
    assert supervisor_project_filter.status_code == 200, supervisor_project_filter.text
    assert [row["id"] for row in supervisor_project_filter.json()] == [supervised_assignment.json()["id"]]
    nonmatching_project_filter = client.get(
        company_history_url, headers=headers,
        params={"operator_authorisation_project_id": str(uuid.uuid4()), "include_history": True},
    )
    assert nonmatching_project_filter.status_code == 404

    with SessionLocal() as db:
        db.query(MachineryAsset).filter(
            MachineryAsset.id == uuid.UUID(asset.json()["id"]),
            MachineryAsset.company_id == uuid.UUID(company_id),
        ).update({MachineryAsset.lifecycle_status: "retired"})
        db.commit()
    retired_asset_history = client.get(
        company_history_url, headers=headers,
        params={"asset_lifecycle_status": "retired", "include_history": True},
    )
    assert retired_asset_history.status_code == 200, retired_asset_history.text
    assert {row["id"] for row in retired_asset_history.json()} == {
        assignment_id, supervised_assignment.json()["id"]
    }
    active_asset_history = client.get(
        company_history_url, headers=headers,
        params={"asset_lifecycle_status": "active", "include_history": True},
    )
    assert active_asset_history.status_code == 200, active_asset_history.text
    assert active_asset_history.json() == []
    invalid_asset_lifecycle_filter = client.get(
        company_history_url, headers=headers,
        params={"asset_lifecycle_status": "under_repair", "include_history": True},
    )
    assert invalid_asset_lifecycle_filter.status_code == 422

    invalid_assignment_type = client.get(
        company_history_url, headers=headers,
        params={"assignment_type": "temporary"},
    )
    assert invalid_assignment_type.status_code == 422

    foreign_asset_filter = client.get(
        company_history_url, headers=headers,
        params={"machinery_asset_id": str(uuid.uuid4()), "include_history": True},
    )
    assert foreign_asset_filter.status_code == 404

    operator_history = client.get(
        company_history_url, headers=headers,
        params={"employee_id": employee_id, "include_history": True},
    )
    assert operator_history.status_code == 200, operator_history.text
    assert [row["id"] for row in operator_history.json()] == [assignment_id]

    operator_as_of = client.get(
        company_history_url, headers=headers,
        params={"employee_id": employee_id, "as_of": (now + timedelta(hours=1)).isoformat()},
    )
    assert operator_as_of.status_code == 200, operator_as_of.text
    assert [row["id"] for row in operator_as_of.json()] == [assignment_id]

    operator_date_range = client.get(
        company_history_url, headers=headers,
        params={"employee_id": employee_id,
                "from_at": (now + timedelta(hours=1)).isoformat(),
                "to_at": (now + timedelta(hours=2)).isoformat()},
    )
    assert operator_date_range.status_code == 200, operator_date_range.text
    assert [row["id"] for row in operator_date_range.json()] == [assignment_id]

    operator_outside_range = client.get(
        company_history_url, headers=headers,
        params={"employee_id": employee_id,
                "from_at": (now - timedelta(hours=2)).isoformat(),
                "to_at": (now - timedelta(hours=1)).isoformat()},
    )
    assert operator_outside_range.status_code == 200
    assert operator_outside_range.json() == []

    naive_operator_filter = client.get(
        company_history_url, headers=headers,
        params={"from_at": now.replace(tzinfo=None).isoformat()},
    )
    assert naive_operator_filter.status_code == 422
    conflicting_time_filters = client.get(
        company_history_url, headers=headers,
        params={"as_of": now.isoformat(), "from_at": (now - timedelta(hours=1)).isoformat()},
    )
    assert conflicting_time_filters.status_code == 422
    reversed_operator_range = client.get(
        company_history_url, headers=headers,
        params={"from_at": (now + timedelta(hours=2)).isoformat(),
                "to_at": (now + timedelta(hours=1)).isoformat()},
    )
    assert reversed_operator_range.status_code == 422

    naive_as_of = client.get(
        url, headers=headers,
        params={"as_of": now.replace(tzinfo=None).isoformat()},
    )
    assert naive_as_of.status_code == 422

    with SessionLocal() as db:
        db.query(Employee).filter(Employee.id == uuid.UUID(employee_id)).update(
            {Employee.is_active: False}
        )
        db.commit()
    inactive_operator_history = client.get(
        company_history_url, headers=headers,
        params={"operator_is_active": "false", "include_history": True},
    )
    assert inactive_operator_history.status_code == 200, inactive_operator_history.text
    assert [row["id"] for row in inactive_operator_history.json()] == [assignment_id]
    active_operator_history = client.get(
        company_history_url, headers=headers,
        params={"operator_is_active": "true", "include_history": True},
    )
    assert active_operator_history.status_code == 200, active_operator_history.text
    assert [row["id"] for row in active_operator_history.json()] == [
        supervised_assignment.json()["id"]
    ]
    inactive_supervisor_history = client.get(
        company_history_url, headers=headers,
        params={"supervisor_is_active": "false", "include_history": True},
    )
    assert inactive_supervisor_history.status_code == 200, inactive_supervisor_history.text
    assert [row["id"] for row in inactive_supervisor_history.json()] == [
        supervised_assignment.json()["id"]
    ]
    active_supervisor_history = client.get(
        company_history_url, headers=headers,
        params={"supervisor_is_active": "true", "include_history": True},
    )
    assert active_supervisor_history.status_code == 200, active_supervisor_history.text
    assert active_supervisor_history.json() == []


def test_machinery_operational_status_history_and_current_status(api_context):
    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    suffix = uuid.uuid4().hex[:10].upper()
    _, machinery_type = _create_machinery_category_and_type(api_context)
    asset = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets",
        headers=headers,
        json={"asset_code": f"STATUS-{suffix}", "name": "Status Test Excavator",
              "machinery_type_id": machinery_type["id"]},
    )
    assert asset.status_code == 201, asset.text
    base_url = (
        f"/api/v1/companies/{company_id}/machinery/assets/"
        f"{asset.json()['id']}/operational-status"
    )
    now = datetime.now(timezone.utc)
    invalid_restriction = client.post(
        base_url, headers=headers,
        json={"status": "restricted", "effective_at": now.isoformat(),
              "reason": "Safety restriction required"},
    )
    assert invalid_restriction.status_code == 422

    recorded = client.post(
        base_url, headers=headers,
        json={"status": "available", "effective_at": now.isoformat(),
              "reason": "Pre-start inspection completed", "notes": "Ready for work"},
    )
    assert recorded.status_code == 201, recorded.text
    assert recorded.json()["recorded_by_user_id"] == api_context["user_id"]
    current = client.get(base_url, headers=headers)
    assert current.status_code == 200, current.text
    assert current.json()["id"] == recorded.json()["id"]
    assert current.json()["status"] == "available"
    history = client.get(f"{base_url}/history", headers=headers)
    assert history.status_code == 200, history.text
    assert [row["id"] for row in history.json()] == [recorded.json()["id"]]


def test_machinery_defect_lifecycle_transitions_require_valid_workflow_evidence(api_context):
    from datetime import datetime, timedelta, timezone
    from app.database import SessionLocal
    from app.models import Employee, MachineryDefect

    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    _, machinery_type = _create_machinery_category_and_type(api_context)
    asset = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets",
        headers=headers,
        json={"asset_code": "DEFECT-LIFE-001", "name": "Defect Lifecycle Excavator",
              "machinery_type_id": machinery_type["id"]},
    )
    assert asset.status_code == 201, asset.text
    asset_id = asset.json()["id"]

    with SessionLocal() as db:
        employee = Employee(
            company_id=company_id, employee_number="DEFECT-LIFE-EMP-01",
            first_name="Defect", last_name="Technician",
        )
        inspector = Employee(
            company_id=company_id, employee_number="DEFECT-LIFE-INSPECTOR-01",
            first_name="Independent", last_name="Inspector",
        )
        db.add_all([employee, inspector])
        db.commit()
        employee_id = str(employee.id)
        inspector_id = str(inspector.id)

    now = datetime.now(timezone.utc)
    reported_at = now.isoformat()
    defect = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/defects",
        headers=headers,
        json={"reported_by_employee_id": employee_id, "reported_at": reported_at,
              "category": "mechanical", "severity": "medium",
              "description": "Loose mounting bracket requires inspection"},
    )
    assert defect.status_code == 201, defect.text
    defect_id = defect.json()["id"]
    transition_url = f"/api/v1/companies/{company_id}/machinery/defects/{defect_id}/transition"

    def transition(status, recorded_at, notes, recorded_by=employee_id):
        return client.post(
            transition_url, headers=headers,
            json={"status": status, "recorded_by_employee_id": recorded_by,
                  "recorded_at": recorded_at.isoformat(), "notes": notes},
        )

    # A defect cannot skip assessment and be closed.
    invalid_close = transition("closed", now + timedelta(seconds=1), "Attempted premature close")
    assert invalid_close.status_code == 409, invalid_close.text

    # Lifecycle evidence cannot be backdated before the original report.
    backdated = transition("assessed", now - timedelta(seconds=1), "Backdated assessment")
    assert backdated.status_code == 422, backdated.text

    missing_assessment_evidence = transition("assessed", now + timedelta(seconds=2), "   ")
    assert missing_assessment_evidence.status_code == 422, missing_assessment_evidence.text

    assessed = transition("assessed", now + timedelta(seconds=2), "Bracket inspected")
    assert assessed.status_code == 200, assessed.text
    assert assessed.json()["status"] == "assessed"

    missing_repair_plan = transition("repair_planned", now + timedelta(seconds=2, milliseconds=500), "   ")
    assert missing_repair_plan.status_code == 422, missing_repair_plan.text
    unchanged_after_missing_plan = client.get(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/defects",
        headers=headers,
    )
    assert unchanged_after_missing_plan.status_code == 200, unchanged_after_missing_plan.text
    assert any(item["id"] == defect_id and item["status"] == "assessed"
               for item in unchanged_after_missing_plan.json())

    missing_resolution_evidence = transition("resolved", now + timedelta(seconds=3), "   ")
    assert missing_resolution_evidence.status_code == 422, missing_resolution_evidence.text

    resolved = transition("resolved", now + timedelta(seconds=3), "Mounting bracket secured and checked")
    assert resolved.status_code == 200, resolved.text
    assert resolved.json()["status"] == "resolved"
    assert resolved.json()["resolved_at"] is not None
    assert resolved.json()["resolution_notes"] == "Mounting bracket secured and checked"

    missing_closeout_evidence = transition("closed", now + timedelta(seconds=4), "   ")
    assert missing_closeout_evidence.status_code == 422, missing_closeout_evidence.text
    unchanged_after_missing_closeout = client.get(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/defects",
        headers=headers,
    )
    assert unchanged_after_missing_closeout.status_code == 200, unchanged_after_missing_closeout.text
    assert any(item["id"] == defect_id and item["status"] == "resolved"
               for item in unchanged_after_missing_closeout.json())

    same_person_closeout = transition(
        "closed", now + timedelta(seconds=4, milliseconds=500),
        "Resolution evidence reviewed",
    )
    assert same_person_closeout.status_code == 409, same_person_closeout.text
    unchanged_after_same_person_closeout = client.get(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/defects",
        headers=headers,
    )
    assert unchanged_after_same_person_closeout.status_code == 200
    assert any(item["id"] == defect_id and item["status"] == "resolved"
               for item in unchanged_after_same_person_closeout.json())

    closed = transition(
        "closed", now + timedelta(seconds=4, milliseconds=500),
        "Resolution evidence independently reviewed", inspector_id,
    )
    assert closed.status_code == 200, closed.text
    assert closed.json()["status"] == "closed"

    history_url = f"/api/v1/companies/{company_id}/machinery/defects/{defect_id}/lifecycle-events"
    history = client.get(history_url, headers=headers)
    assert history.status_code == 200, history.text
    assert [(event["previous_status"], event["new_status"]) for event in history.json()] == [
        ("open", "assessed"), ("assessed", "resolved"), ("resolved", "closed"),
    ]
    assert [event["notes"] for event in history.json()] == [
        "Bracket inspected", "Mounting bracket secured and checked",
        "Resolution evidence independently reviewed",
    ]
    assert history.json()[-1]["recorded_by_employee_id"] == inspector_id

    from sqlalchemy import text
    with SessionLocal() as db:
        event_id = history.json()[0]["id"]
        with pytest.raises(Exception):
            db.execute(
                text("UPDATE machinery_defect_lifecycle_events SET notes = 'tampered' WHERE id = :id"),
                {"id": event_id},
            )
            db.flush()
        db.rollback()
        with pytest.raises(Exception):
            db.execute(
                text("DELETE FROM machinery_defect_lifecycle_events WHERE id = :id"),
                {"id": event_id},
            )
            db.flush()
        db.rollback()

    # A defect linked to an active repair must be resolved through that repair's
    # return-to-service workflow, not through a standalone defect transition.
    linked_defect = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/defects",
        headers=headers,
        json={"reported_by_employee_id": employee_id, "reported_at": reported_at,
              "category": "hydraulic", "severity": "high",
              "description": "Hydraulic fitting requires replacement"},
    )
    assert linked_defect.status_code == 201, linked_defect.text
    repair = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/repairs",
        headers=headers,
        json={"repair_code": "DEFECT-LIFE-REPAIR-001", "priority": "high",
              "defect_ids": [linked_defect.json()["id"]]},
    )
    assert repair.status_code == 201, repair.text
    assert linked_defect.json()["status"] == "open"

    # A stale or externally closed linked defect must not be changed indirectly
    # by a later repair transition.
    from sqlalchemy import update
    with SessionLocal() as db:
        db.execute(
            update(MachineryDefect)
            .where(MachineryDefect.id == linked_defect.json()["id"])
            .values(
                status="closed",
                resolved_at=now + timedelta(seconds=4, milliseconds=750),
                resolution_notes="External state corruption fixture",
            )
        )
        db.commit()

    closed_defect_detail = "A repair linked to a closed machinery defect cannot be changed."
    blocked_assignment = client.post(
        f"/api/v1/companies/{company_id}/machinery/repairs/{repair.json()['id']}/assignments",
        headers=headers,
        json={"employee_id": employee_id,
              "assigned_at": (now + timedelta(seconds=5)).isoformat(),
              "role": "mechanic"},
    )
    assert blocked_assignment.status_code == 409, blocked_assignment.text
    assert blocked_assignment.json()["detail"] == closed_defect_detail
    blocked_labour = client.post(
        f"/api/v1/companies/{company_id}/machinery/repairs/{repair.json()['id']}/labour-entries",
        headers=headers,
        json={"employee_id": employee_id,
              "worked_at": (now + timedelta(seconds=5)).isoformat(),
              "minutes_spent": 30,
              "work_description": "Attempted work after linked defect closeout"},
    )
    assert blocked_labour.status_code == 409, blocked_labour.text
    assert blocked_labour.json()["detail"] == closed_defect_detail

    blocked_repair_transition = client.post(
        f"/api/v1/companies/{company_id}/machinery/repairs/{repair.json()['id']}/transition",
        headers=headers,
        json={"status": "assessed", "recorded_by_employee_id": employee_id,
              "recorded_at": (now + timedelta(seconds=5)).isoformat(),
              "notes": "Attempt to alter a repair linked to a closed defect"},
    )
    assert blocked_repair_transition.status_code == 409, blocked_repair_transition.text
    assert blocked_repair_transition.json()["detail"] == (
        "A repair linked to a closed machinery defect cannot be changed."
    )
    with SessionLocal() as db:
        db.execute(
            update(MachineryDefect)
            .where(MachineryDefect.id == linked_defect.json()["id"])
            .values(status="open", resolved_at=None, resolution_notes=None)
        )
        db.commit()

    linked_transition = client.post(
        f"/api/v1/companies/{company_id}/machinery/defects/{linked_defect.json()['id']}/transition",
        headers=headers,
        json={"status": "resolved", "recorded_by_employee_id": employee_id,
              "recorded_at": (now + timedelta(seconds=5)).isoformat(),
              "notes": "Attempt to bypass repair close-out"},
    )
    assert linked_transition.status_code == 409, linked_transition.text

    # Entering in_repair requires a recorded commencement note, even when a
    # linked repair exists. Rejected evidence must not advance defect state.
    linked_assessment = client.post(
        f"/api/v1/companies/{company_id}/machinery/defects/{linked_defect.json()['id']}/transition",
        headers=headers,
        json={"status": "assessed", "recorded_by_employee_id": employee_id,
              "recorded_at": (now + timedelta(seconds=6)).isoformat(),
              "notes": "Hydraulic fitting inspected and repair scope confirmed"},
    )
    assert linked_assessment.status_code == 200, linked_assessment.text
    linked_plan = client.post(
        f"/api/v1/companies/{company_id}/machinery/defects/{linked_defect.json()['id']}/transition",
        headers=headers,
        json={"status": "repair_planned", "recorded_by_employee_id": employee_id,
              "recorded_at": (now + timedelta(seconds=7)).isoformat(),
              "notes": "Replace fitting and pressure-test hydraulic circuit"},
    )
    assert linked_plan.status_code == 200, linked_plan.text
    missing_commencement_evidence = client.post(
        f"/api/v1/companies/{company_id}/machinery/defects/{linked_defect.json()['id']}/transition",
        headers=headers,
        json={"status": "in_repair", "recorded_by_employee_id": employee_id,
              "recorded_at": (now + timedelta(seconds=8)).isoformat(), "notes": "   "},
    )
    assert missing_commencement_evidence.status_code == 422, missing_commencement_evidence.text
    unchanged_after_missing_commencement = client.get(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/defects",
        headers=headers,
    )
    assert unchanged_after_missing_commencement.status_code == 200, unchanged_after_missing_commencement.text
    assert any(item["id"] == linked_defect.json()["id"] and item["status"] == "repair_planned"
               for item in unchanged_after_missing_commencement.json())

    defects = client.get(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/defects?status=closed",
        headers=headers,
    )
    assert defects.status_code == 200, defects.text
    assert any(item["id"] == defect_id for item in defects.json())

    # A defect can be linked to multiple repair work orders. Returning one
    # completed repair to service must not resolve the defect while another
    # linked work order remains open.
    shared_defect = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/defects",
        headers=headers,
        json={"reported_by_employee_id": employee_id, "reported_at": reported_at,
              "category": "mechanical", "severity": "high",
              "description": "Shared defect requiring two separate repair activities"},
    )
    assert shared_defect.status_code == 201, shared_defect.text
    shared_defect_id = shared_defect.json()["id"]
    repair_ids = []
    for suffix in ("A", "B"):
        created = client.post(
            f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/repairs",
            headers=headers,
            json={"repair_code": f"DEFECT-MULTI-{suffix}", "priority": "high",
                  "defect_ids": [shared_defect_id]},
        )
        assert created.status_code == 201, created.text
        repair_ids.append(created.json()["id"])

    def repair_transition(repair_id, status, second, readiness=None):
        if status == "returned_to_service":
            inspection = client.post(
                f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/inspections",
                headers=headers,
                json={
                    "inspector_employee_id": inspector_id,
                    "inspection_type": "post_repair",
                    "inspected_at": (now + timedelta(seconds=second - 0.5)).isoformat(),
                    "machine_condition": "good",
                    "outcome": "ready",
                    "summary": "Independent post-repair inspection completed",
                },
            )
            assert inspection.status_code == 201, inspection.text
            verification = client.post(
                f"/api/v1/companies/{company_id}/machinery/repairs/{repair_id}/completion-verifications",
                headers=headers,
                json={
                    "verified_by_employee_id": inspector_id,
                    "verified_at": (now + timedelta(seconds=second - 0.25)).isoformat(),
                    "outcome": "approved",
                    "notes": "Independent completion review approved the repair.",
                },
            )
            assert verification.status_code == 201, verification.text
        payload = {
            "status": status,
            "recorded_by_employee_id": employee_id,
            "recorded_at": (now + timedelta(seconds=second)).isoformat(),
            "notes": f"Repair {status}",
        }
        if readiness is not None:
            payload["readiness_outcome"] = readiness
        if status == "completed":
            payload["test_results"] = "Post-repair operational test completed successfully"
            payload["final_meter_reading_value"] = 0
        response = client.post(
            f"/api/v1/companies/{company_id}/machinery/repairs/{repair_id}/transition",
            headers=headers, json=payload,
        )
        if status == "returned_to_service" and response.status_code == 200:
            acknowledgement = client.post(
                f"/api/v1/companies/{company_id}/machinery/repairs/{repair_id}/handover-acknowledgements",
                headers=headers,
                json={
                    "acknowledged_by_employee_id": inspector_id,
                    "acknowledged_at": (now + timedelta(seconds=second + 0.5)).isoformat(),
                    "notes": "Receiving operator independently acknowledged machine handover.",
                },
            )
            assert acknowledgement.status_code == 201, acknowledgement.text
        return response

    assert repair_transition(repair_ids[0], "assessed", 9).status_code == 200
    assert repair_transition(repair_ids[0], "in_progress", 10).status_code == 200
    assert repair_transition(repair_ids[0], "completed", 11, "ready").status_code == 200
    first_return = repair_transition(repair_ids[0], "returned_to_service", 12)
    assert first_return.status_code == 200, first_return.text
    still_open = client.get(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/defects",
        headers=headers,
    )
    assert still_open.status_code == 200, still_open.text
    remaining = next(item for item in still_open.json() if item["id"] == shared_defect_id)
    assert remaining["status"] == "repair_planned"
    assert remaining["resolved_at"] is None

    assert repair_transition(repair_ids[1], "assessed", 13).status_code == 200
    assert repair_transition(repair_ids[1], "in_progress", 14).status_code == 200
    assert repair_transition(repair_ids[1], "completed", 15, "ready").status_code == 200
    final_return = repair_transition(repair_ids[1], "returned_to_service", 16)
    assert final_return.status_code == 200, final_return.text
    resolved_shared = client.get(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/defects",
        headers=headers,
    )
    assert resolved_shared.status_code == 200, resolved_shared.text
    completed_defect = next(
        item for item in resolved_shared.json() if item["id"] == shared_defect_id
    )

    assert completed_defect["status"] == "resolved"
    assert completed_defect["resolved_at"] is not None

    # Cancelling the only linked repair must return the defect to assessment,
    # rather than leaving it stranded in repair_planned or in_repair.
    cancelled_defect = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/defects",
        headers=headers,
        json={"reported_by_employee_id": employee_id, "reported_at": reported_at,
              "category": "electrical", "severity": "medium",
              "description": "Electrical connector requires diagnosis"},
    )
    assert cancelled_defect.status_code == 201, cancelled_defect.text
    cancelled_repair = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/repairs",
        headers=headers,
        json={"repair_code": "DEFECT-CANCEL-001", "priority": "normal",
              "defect_ids": [cancelled_defect.json()["id"]]},
    )
    assert cancelled_repair.status_code == 201, cancelled_repair.text
    cancelled_repair_id = cancelled_repair.json()["id"]
    assert repair_transition(cancelled_repair_id, "assessed", 17).status_code == 200
    cancelled = repair_transition(cancelled_repair_id, "cancelled", 18)
    assert cancelled.status_code == 200, cancelled.text
    after_cancel = client.get(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/defects",
        headers=headers,
    )
    assert after_cancel.status_code == 200, after_cancel.text
    recovered_defect = next(
        item for item in after_cancel.json() if item["id"] == cancelled_defect.json()["id"]
    )
    assert recovered_defect["status"] == "assessed"
    assert recovered_defect["resolved_at"] is None


def test_machinery_breakdown_remains_open_until_all_linked_repairs_are_terminal(api_context):
    from datetime import datetime, timedelta, timezone
    from app.database import SessionLocal
    from app.models import Employee

    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    _, machinery_type = _create_machinery_category_and_type(api_context)
    asset = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets",
        headers=headers,
        json={"asset_code": "BREAKDOWN-MULTI-001", "name": "Multi Repair Breakdown Loader",
              "machinery_type_id": machinery_type["id"]},
    )
    assert asset.status_code == 201, asset.text
    asset_id = asset.json()["id"]

    with SessionLocal() as db:
        employee = Employee(company_id=company_id, employee_number="BREAKDOWN-MULTI-EMP-01",
                            first_name="Workshop", last_name="Mechanic")
        db.add(employee)
        db.commit()
        employee_id = str(employee.id)

    now = datetime.now(timezone.utc)
    breakdown = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/breakdowns",
        headers=headers,
        json={"reported_by_employee_id": employee_id, "reported_at": now.isoformat(),
              "description": "Hydraulic and electrical failures stopped the machine",
              "machine_stopped": True},
    )
    assert breakdown.status_code == 201, breakdown.text
    breakdown_id = breakdown.json()["id"]

    repairs = []
    for repair_code in ("BREAKDOWN-MULTI-REPAIR-001", "BREAKDOWN-MULTI-REPAIR-002"):
        response = client.post(
            f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/repairs",
            headers=headers,
            json={"repair_code": repair_code, "breakdown_id": breakdown_id},
        )
        assert response.status_code == 201, response.text
        repairs.append(response.json()["id"])

    def transition(repair_id, status, seconds, **extra):
        response = client.post(
            f"/api/v1/companies/{company_id}/machinery/repairs/{repair_id}/transition",
            headers=headers,
            json={"status": status, "recorded_by_employee_id": employee_id,
                  "recorded_at": (now + timedelta(seconds=seconds)).isoformat(),
                  "notes": f"Breakdown repair moved to {status}", **extra},
        )
        assert response.status_code == 200, response.text
        return response.json()

    transition(repairs[0], "assessed", 1)
    transition(repairs[0], "in_progress", 2)
    transition(repairs[0], "completed", 3, readiness_outcome="ready",
               test_results="Operational checks passed")
    transition(repairs[0], "returned_to_service", 4)

    current = client.get(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/breakdowns",
        headers=headers,
    )
    assert current.status_code == 200, current.text
    record = next(item for item in current.json() if item["id"] == breakdown_id)
    assert record["status"] == "repair_created"
    assert record["resolved_at"] is None

    transition(repairs[1], "assessed", 5)
    transition(repairs[1], "cancelled", 6)

    current = client.get(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/breakdowns",
        headers=headers,
    )
    assert current.status_code == 200, current.text
    record = next(item for item in current.json() if item["id"] == breakdown_id)
    assert record["status"] == "assessed"
    assert record["resolved_at"] is None
    assert record["resolution_notes"] is None


def test_machinery_inspection_checklist_templates_are_versioned_and_snapshotted(api_context):
    from datetime import datetime, timezone
    from app.database import SessionLocal
    from app.models import Employee

    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    category, machinery_type = _create_machinery_category_and_type(api_context)
    asset = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets",
        headers=headers,
        json={"asset_code": "TEMPLATE-INSPECT-001", "name": "Template Test Excavator",
              "machinery_type_id": machinery_type["id"]},
    )
    assert asset.status_code == 201, asset.text

    with SessionLocal() as db:
        inspector = Employee(
            company_id=company_id, employee_number="TEMPLATE-INSPECT-EMP-01",
            first_name="Checklist", last_name="Inspector",
        )
        db.add(inspector)
        db.commit()
        inspector_id = str(inspector.id)

    templates_url = f"/api/v1/companies/{company_id}/machinery/inspection-checklist-templates"
    template_payload = {
        "template_code": "EXC-PRESTART",
        "name": "Excavator pre-start checklist",
        "inspection_type": "pre_start",
        "machinery_category_id": category["id"],
        "items": [
            {"item_code": "engine.oil", "label": "Engine oil level"},
            {"item_code": "hydraulics", "label": "Hydraulic hoses and connections"},
        ],
    }
    first = client.post(templates_url, headers=headers, json=template_payload)
    assert first.status_code == 201, first.text
    assert first.json()["version"] == 1
    assert first.json()["is_active"] is True

    second_payload = {
        **template_payload,
        "name": "Excavator pre-start checklist revised",
        "items": [
            {"item_code": "engine.oil", "label": "Engine oil level and leaks"},
            {"item_code": "hydraulics", "label": "Hydraulic hoses and connections"},
            {"item_code": "seatbelt", "label": "Seatbelt condition"},
        ],
    }
    second = client.post(templates_url, headers=headers, json=second_payload)
    assert second.status_code == 201, second.text
    assert second.json()["version"] == 2

    active = client.get(templates_url, headers=headers)
    assert active.status_code == 200, active.text
    assert len(active.json()) == 1
    assert active.json()[0]["id"] == second.json()["id"]

    history = client.get(templates_url, headers=headers, params={"include_inactive": True})
    assert history.status_code == 200, history.text
    assert [item["version"] for item in history.json()] == [2, 1]

    inspection = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset.json()['id']}/inspections",
        headers=headers,
        json={
            "inspector_employee_id": inspector_id,
            "inspection_type": "pre_start",
            "inspected_at": datetime.now(timezone.utc).isoformat(),
            "machine_condition": "good",
            "outcome": "ready",
            "checklist_template_id": second.json()["id"],
            "checklist_results": [
                {"item_code": "engine.oil", "label": "Engine oil level and leaks", "result": "pass"},
                {"item_code": "hydraulics", "label": "Hydraulic hoses and connections", "result": "pass"},
                {"item_code": "seatbelt", "label": "Seatbelt condition", "result": "not_applicable", "notes": "Not fitted to this model."},
            ],
        },
    )
    assert inspection.status_code == 201, inspection.text
    saved = inspection.json()
    assert saved["checklist_template_id"] == second.json()["id"]
    assert saved["checklist_template_version"] == 2
    assert [item["item_code"] for item in saved["checklist_results"]] == [
        "engine.oil", "hydraulics", "seatbelt"
    ]
    assert [item["result"] for item in saved["checklist_results"]] == ["pass", "pass", "not_applicable"]
    assert saved["checklist_results"][0]["label"] == "Engine oil level and leaks"

    valid_checklist = {
        "inspector_employee_id": inspector_id,
        "inspection_type": "pre_start",
        "inspected_at": datetime.now(timezone.utc).isoformat(),
        "machine_condition": "good",
        "outcome": "ready",
        "checklist_template_id": second.json()["id"],
        "checklist_results": [
            {"item_code": "engine.oil", "label": "Engine oil level and leaks", "result": "pass"},
            {"item_code": "hydraulics", "label": "Hydraulic hoses and connections", "result": "pass"},
            {"item_code": "seatbelt", "label": "Seatbelt condition", "result": "not_applicable", "notes": "Not fitted to this model."},
        ],
    }
    invalid_result_sets = [
        valid_checklist["checklist_results"][:-1],
        valid_checklist["checklist_results"] + [
            {"item_code": "extra", "label": "Unexpected item", "result": "pass"}
        ],
        [
            {**valid_checklist["checklist_results"][0], "label": "Altered label"},
            *valid_checklist["checklist_results"][1:],
        ],
        [
            *valid_checklist["checklist_results"][:2],
            {"item_code": "seatbelt", "label": "Seatbelt condition", "result": "not_checked"},
        ],
    ]
    for invalid_results in invalid_result_sets:
        rejected = client.post(
            f"/api/v1/companies/{company_id}/machinery/assets/{asset.json()['id']}/inspections",
            headers=headers,
            json={**valid_checklist, "checklist_results": invalid_results},
        )
        assert rejected.status_code == 422, rejected.text

    failed_without_notes = [
        {"item_code": "engine.oil", "label": "Engine oil level and leaks", "result": "fail"},
        *valid_checklist["checklist_results"][1:],
    ]
    rejected = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset.json()['id']}/inspections",
        headers=headers,
        json={**valid_checklist, "outcome": "further_attention", "checklist_results": failed_without_notes},
    )
    assert rejected.status_code == 422, rejected.text

    wrong_type = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset.json()['id']}/inspections",
        headers=headers,
        json={
            "inspector_employee_id": inspector_id,
            "inspection_type": "periodic",
            "inspected_at": datetime.now(timezone.utc).isoformat(),
            "machine_condition": "good",
            "outcome": "ready",
            "checklist_template_id": second.json()["id"],
        },
    )
    assert wrong_type.status_code == 409


def test_machinery_inspection_records_structured_checklist_evidence(api_context):
    from datetime import datetime, timezone
    from app.database import SessionLocal
    from app.models import Employee

    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    _, machinery_type = _create_machinery_category_and_type(api_context)
    asset = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets",
        headers=headers,
        json={"asset_code": "INSPECT-CHECKLIST-001", "name": "Checklist Loader",
              "machinery_type_id": machinery_type["id"]},
    )
    assert asset.status_code == 201, asset.text

    with SessionLocal() as db:
        inspector = Employee(
            company_id=company_id, employee_number="INSPECT-CHECKLIST-EMP-01",
            first_name="Workshop", last_name="Inspector",
        )
        db.add(inspector)
        db.commit()
        inspector_id = str(inspector.id)

    endpoint = (
        f"/api/v1/companies/{company_id}/machinery/assets/"
        f"{asset.json()['id']}/inspections"
    )
    payload = {
        "inspector_employee_id": inspector_id,
        "inspection_type": "pre_start",
        "inspected_at": datetime.now(timezone.utc).isoformat(),
        "machine_condition": "minor_defects",
        "outcome": "further_attention",
        "summary": "Pre-start checks identified a loose mirror.",
        "checklist_results": [
            {"item_code": "engine.oil", "label": "Engine oil level",
             "result": "pass", "notes": "Within operating range."},
            {"item_code": "mirrors", "label": "Mirrors and visibility",
             "result": "fail", "notes": "Left mirror bracket loose."},
            {"item_code": "horn", "label": "Horn operation",
             "result": "not_checked"},
        ],
    }
    created = client.post(endpoint, headers=headers, json=payload)
    assert created.status_code == 201, created.text
    saved = created.json()["checklist_results"]
    assert len(saved) == 3
    assert [item["result"] for item in saved] == ["pass", "fail", "not_checked"]
    assert saved[1]["notes"] == "Left mirror bracket loose."

    invalid = {**payload, "outcome": "ready"}
    rejected = client.post(endpoint, headers=headers, json=invalid)
    assert rejected.status_code == 422, rejected.text

    duplicate = {**payload, "checklist_results": [
        {"item_code": "ENGINE.OIL", "label": "Engine oil", "result": "pass"},
        {"item_code": "engine.oil", "label": "Oil level", "result": "pass"},
    ]}
    rejected_duplicate = client.post(endpoint, headers=headers, json=duplicate)
    assert rejected_duplicate.status_code == 422, rejected_duplicate.text




def test_machinery_defect_assignments_are_attributed_and_append_only(api_context):
    from datetime import datetime, timedelta, timezone
    from app.database import SessionLocal
    from app.models import Employee

    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    _, machinery_type = _create_machinery_category_and_type(api_context)
    asset = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets",
        headers=headers,
        json={"asset_code": f"DEFECT-ASG-{uuid.uuid4().hex[:8].upper()}",
              "name": "Defect Assignment Excavator",
              "machinery_type_id": machinery_type["id"]},
    )
    assert asset.status_code == 201, asset.text
    asset_id = asset.json()["id"]

    with SessionLocal() as db:
        suffix = uuid.uuid4().hex[:8].upper()
        reporter = Employee(
            company_id=company_id, employee_number=f"DA-R-{suffix}",
            first_name="Defect", last_name="Reporter",
        )
        first_assignee = Employee(
            company_id=company_id, employee_number=f"DA-A-{suffix}",
            first_name="First", last_name="Assignee",
        )
        second_assignee = Employee(
            company_id=company_id, employee_number=f"DA-B-{suffix}",
            first_name="Second", last_name="Assignee",
        )
        db.add_all([reporter, first_assignee, second_assignee])
        db.commit()
        reporter_id = str(reporter.id)
        first_assignee_id = str(first_assignee.id)
        second_assignee_id = str(second_assignee.id)

    now = datetime.now(timezone.utc)
    defect = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/defects",
        headers=headers,
        json={
            "reported_by_employee_id": reporter_id,
            "assigned_to_employee_id": first_assignee_id,
            "reported_at": now.isoformat(),
            "category": "mechanical",
            "severity": "high",
            "description": "Hydraulic pump mounting requires corrective work.",
        },
    )
    assert defect.status_code == 201, defect.text
    defect_id = defect.json()["id"]
    assert defect.json()["assigned_to_employee_id"] == first_assignee_id

    assignment_url = (
        f"/api/v1/companies/{company_id}/machinery/defects/{defect_id}/assignment"
    )
    history_url = (
        f"/api/v1/companies/{company_id}/machinery/defects/{defect_id}/assignment-events"
    )

    def assign(new_assignee, seconds, notes):
        return client.post(
            assignment_url,
            headers=headers,
            json={
                "new_assignee_employee_id": new_assignee,
                "recorded_by_employee_id": reporter_id,
                "recorded_at": (now + timedelta(seconds=seconds)).isoformat(),
                "notes": notes,
            },
        )

    reassigned = assign(second_assignee_id, 1, "Transferred to the hydraulic technician.")
    assert reassigned.status_code == 200, reassigned.text
    assert reassigned.json()["assigned_to_employee_id"] == second_assignee_id

    unassigned = assign(None, 2, "Assignment removed pending roster confirmation.")
    assert unassigned.status_code == 200, unassigned.text
    assert unassigned.json()["assigned_to_employee_id"] is None

    out_of_order = client.post(
        assignment_url,
        headers=headers,
        json={
            "new_assignee_employee_id": first_assignee_id,
            "recorded_by_employee_id": reporter_id,
            "recorded_at": (now + timedelta(seconds=1)).isoformat(),
            "notes": "Out-of-order assignment attempt.",
        },
    )
    assert out_of_order.status_code == 422, out_of_order.text

    no_change = assign(None, 3, "No change should be rejected.")
    assert no_change.status_code == 409, no_change.text

    backdated = client.post(
        assignment_url,
        headers=headers,
        json={
            "new_assignee_employee_id": first_assignee_id,
            "recorded_by_employee_id": reporter_id,
            "recorded_at": (now - timedelta(seconds=1)).isoformat(),
            "notes": "Backdated assignment attempt.",
        },
    )
    assert backdated.status_code == 422, backdated.text

    invalid_employee = assign(str(uuid.uuid4()), 4, "Unknown employee attempt.")
    assert invalid_employee.status_code == 404, invalid_employee.text

    history = client.get(history_url, headers=headers)
    assert history.status_code == 200, history.text
    events = history.json()
    assert [
        (event["previous_assignee_employee_id"], event["new_assignee_employee_id"])
        for event in events
    ] == [
        (None, first_assignee_id),
        (first_assignee_id, second_assignee_id),
        (second_assignee_id, None),
    ]
    assert [event["notes"] for event in events] == [
        "Initial assignment recorded when the defect was reported.",
        "Transferred to the hydraulic technician.",
        "Assignment removed pending roster confirmation.",
    ]
    assert all(event["recorded_by_employee_id"] == reporter_id for event in events)
    assert all(event["created_by_user_id"] == api_context["user_id"] for event in events)

    with SessionLocal() as db:
        event_id = events[0]["id"]
        with pytest.raises(Exception):
            db.execute(
                text(
                    "UPDATE machinery_defect_assignment_events "
                    "SET notes = 'tampered' WHERE id = :id"
                ),
                {"id": event_id},
            )
        db.rollback()
        with pytest.raises(Exception):
            db.execute(
                text("DELETE FROM machinery_defect_assignment_events WHERE id = :id"),
                {"id": event_id},
            )
        db.rollback()

    transition_url = (
        f"/api/v1/companies/{company_id}/machinery/defects/{defect_id}/transition"
    )
    accepted = client.post(
        transition_url,
        headers=headers,
        json={
            "status": "accepted_risk",
            "recorded_by_employee_id": reporter_id,
            "recorded_at": (now + timedelta(seconds=4)).isoformat(),
            "notes": "Operations formally accepts the documented non-safety risk.",
        },
    )
    assert accepted.status_code == 200, accepted.text
    accepted_assignment = assign(
        first_assignee_id, 5, "Attempt to reassign an accepted risk."
    )
    assert accepted_assignment.status_code == 409, accepted_assignment.text

    backdated_transition = client.post(
        transition_url,
        headers=headers,
        json={
            "status": "assessed",
            "recorded_by_employee_id": reporter_id,
            "recorded_at": (now + timedelta(seconds=3)).isoformat(),
            "notes": "Backdated lifecycle transition must be rejected.",
        },
    )
    assert backdated_transition.status_code == 409, backdated_transition.text

    reassessed = client.post(
        transition_url,
        headers=headers,
        json={
            "status": "assessed",
            "recorded_by_employee_id": reporter_id,
            "recorded_at": (now + timedelta(seconds=6)).isoformat(),
            "notes": "Risk acceptance reviewed and withdrawn.",
        },
    )
    assert reassessed.status_code == 200, reassessed.text
    resolved = client.post(
        transition_url,
        headers=headers,
        json={
            "status": "resolved",
            "recorded_by_employee_id": reporter_id,
            "recorded_at": (now + timedelta(seconds=7)).isoformat(),
            "notes": "Corrective work completed.",
        },
    )
    assert resolved.status_code == 200, resolved.text
    closed = client.post(
        transition_url,
        headers=headers,
        json={
            "status": "closed",
            "recorded_by_employee_id": reporter_id,
            "recorded_at": (now + timedelta(seconds=8)).isoformat(),
            "notes": "Defect record formally closed.",
        },
    )
    assert closed.status_code == 200, closed.text
    closed_assignment = assign(
        first_assignee_id, 9, "Attempt to reassign a closed defect."
    )
    assert closed_assignment.status_code == 409, closed_assignment.text


def test_machinery_defects_link_only_to_failed_items_on_their_inspection(api_context):
    from datetime import datetime, timezone
    from app.database import SessionLocal
    from app.models import Employee

    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    _, machinery_type = _create_machinery_category_and_type(api_context)
    asset = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets",
        headers=headers,
        json={"asset_code": "DEFECT-ITEM-LINK-001", "name": "Checklist Link Excavator",
              "machinery_type_id": machinery_type["id"]},
    )
    assert asset.status_code == 201, asset.text
    asset_id = asset.json()["id"]

    with SessionLocal() as db:
        employee = Employee(
            company_id=company_id,
            employee_number=f"DEFECT-ITEM-{uuid.uuid4().hex[:8].upper()}",
            first_name="Checklist", last_name="Inspector",
        )
        db.add(employee)
        db.commit()
        employee_id = str(employee.id)

    now = datetime.now(timezone.utc).isoformat()
    inspection = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/inspections",
        headers=headers,
        json={
            "inspector_employee_id": employee_id,
            "inspection_type": "periodic",
            "inspected_at": now,
            "machine_condition": "minor_defects",
            "outcome": "further_attention",
            "summary": "Inspection identified a failed mirror check.",
            "checklist_results": [
                {"item_code": "mirrors.left", "label": "Left mirror",
                 "result": "fail", "notes": "Mirror bracket is loose."},
                {"item_code": "horn", "label": "Horn",
                 "result": "pass", "notes": "Operates correctly."},
            ],
        },
    )
    assert inspection.status_code == 201, inspection.text
    inspection_id = inspection.json()["id"]
    endpoint = (
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/defects"
    )
    base_payload = {
        "reported_by_employee_id": employee_id,
        "reported_at": now,
        "category": "structural",
        "severity": "medium",
        "description": "Inspection checklist defect requires corrective work.",
    }

    without_inspection = client.post(
        endpoint, headers=headers,
        json={**base_payload, "checklist_item_code": "mirrors.left"},
    )
    assert without_inspection.status_code == 422, without_inspection.text

    unknown_item = client.post(
        endpoint, headers=headers,
        json={**base_payload, "inspection_id": inspection_id,
              "checklist_item_code": "mirrors.right"},
    )
    assert unknown_item.status_code == 422, unknown_item.text

    passed_item = client.post(
        endpoint, headers=headers,
        json={**base_payload, "inspection_id": inspection_id,
              "checklist_item_code": "horn"},
    )
    assert passed_item.status_code == 422, passed_item.text

    linked = client.post(
        endpoint, headers=headers,
        json={**base_payload, "inspection_id": inspection_id,
              "checklist_item_code": "MIRRORS.LEFT"},
    )
    assert linked.status_code == 201, linked.text
    assert linked.json()["inspection_id"] == inspection_id
    assert linked.json()["checklist_item_code"] == "mirrors.left"

    general_inspection_defect = client.post(
        endpoint, headers=headers,
        json={**base_payload, "inspection_id": inspection_id,
              "description": "General inspection finding without an item-level link."},
    )
    assert general_inspection_defect.status_code == 201, general_inspection_defect.text
    assert general_inspection_defect.json()["checklist_item_code"] is None

def test_machinery_external_service_records_join_internal_service_history(api_context):
    from datetime import date
    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    _, machinery_type = _create_machinery_category_and_type(api_context)
    asset = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets",
        headers=headers,
        json={"asset_code": "EXT-SERVICE-001", "name": "External Service Excavator",
              "machinery_type_id": machinery_type["id"]},
    )
    assert asset.status_code == 201, asset.text
    asset_id = asset.json()["id"]
    base = f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}"
    payload = {
        "service_type": "scheduled_service",
        "provider_type": "dealer",
        "provider_name": "Island Machinery & Equipment",
        "provider_contact_name": "Service Desk",
        "provider_phone": "+677 30000",
        "service_reference": "JOB-2026-104",
        "invoice_reference": "INV-2026-881",
        "service_date": date.today().isoformat(),
        "service_completed_at": date.today().isoformat(),
        "meter_type": "hour_meter",
        "meter_reading_value": "1250.50",
        "work_performed": "Completed 1,000-hour service; replaced engine oil and filters.",
        "findings": "Minor seepage at hydraulic hose coupling.",
        "recommendations": "Monitor hose coupling during weekly inspection.",
        "follow_up_due_date": date.today().isoformat(),
        "service_cost": "4850.00",
        "currency_code": "SBD",
        "notes": "Dealer service report retained with invoice.",
    }
    created = client.post(f"{base}/external-services", headers=headers, json=payload)
    assert created.status_code == 201, created.text
    record = created.json()
    assert record["provider_name"] == payload["provider_name"]
    assert record["meter_unit"] == "hours"
    assert record["service_cost"] == "4850.00"
    assert record["currency_code"] == "SBD"

    listed = client.get(f"{base}/external-services", headers=headers)
    assert listed.status_code == 200, listed.text
    assert [item["id"] for item in listed.json()] == [record["id"]]

    history = client.get(f"{base}/service-history", headers=headers)
    assert history.status_code == 200, history.text
    assert len(history.json()) == 1
    assert history.json()[0]["source"] == "external"
    assert history.json()[0]["provider_name"] == "Island Machinery & Equipment"

    invalid_meter = {**payload, "meter_reading_value": None}
    rejected = client.post(f"{base}/external-services", headers=headers, json=invalid_meter)
    assert rejected.status_code == 422, rejected.text

    invalid_cost = {**payload, "service_cost": "-1.00"}
    rejected = client.post(f"{base}/external-services", headers=headers, json=invalid_cost)
    assert rejected.status_code == 422, rejected.text

    invalid_currency = {**payload, "currency_code": "sbd"}
    rejected = client.post(f"{base}/external-services", headers=headers, json=invalid_currency)
    assert rejected.status_code == 422, rejected.text


def test_machinery_fuel_issue_attribution_uses_posted_inventory_line(api_context):
    from app.database import SessionLocal
    from app.models import MachineryRepair, Project

    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    user_id = uuid.UUID(api_context["user_id"])
    _, machinery_type = _create_machinery_category_and_type(api_context)
    asset = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets",
        headers=headers,
        json={"asset_code": "FUEL-LINK-001", "name": "Fuel Link Excavator",
              "machinery_type_id": machinery_type["id"]},
    )
    assert asset.status_code == 201, asset.text
    asset_id = asset.json()["id"]

    with SessionLocal() as db:
        repair = MachineryRepair(
            company_id=uuid.UUID(company_id), machinery_asset_id=uuid.UUID(asset_id),
            repair_code=f"FUEL-REPAIR-{uuid.uuid4().hex[:8].upper()}",
            status="awaiting_parts", priority="normal",
            created_by_user_id=user_id,
        )
        db.add(repair)
        db.commit()
        repair_id = str(repair.id)

    now = datetime.now(timezone.utc)
    with SessionLocal() as db:
        operator = Employee(
            company_id=uuid.UUID(company_id),
            employee_number=f"FUEL-OP-{uuid.uuid4().hex[:8].upper()}",
            first_name="Fuel", last_name="Operator",
        )
        item = InventoryItem(
            company_id=uuid.UUID(company_id),
            item_code=f"FILTER-{uuid.uuid4().hex[:8].upper()}",
            name="Hydraulic filter",
            category="Fuel",
            stock_method="volume",
            base_unit="litre",
            created_by_user_id=user_id,
        )
        location = InventoryLocation(
            company_id=uuid.UUID(company_id),
            location_code=f"TANK-{uuid.uuid4().hex[:8].upper()}",
            name="Workshop parts store",
            location_type="storage_area",
            created_by_user_id=user_id,
        )
        db.add_all([operator, item, location])
        db.flush()
        project = Project(
            company_id=uuid.UUID(company_id),
            code=f"FUEL-PROJ-{uuid.uuid4().hex[:6].upper()}",
            name="Fuel Attribution Test Project",
        )
        db.add(project)
        db.flush()
        stock_request = InventoryStockRequest(
            company_id=uuid.UUID(company_id),
            project_id=project.id,
            request_code=f"FUEL-REQ-{uuid.uuid4().hex[:8].upper()}",
            requested_by_employee_id=operator.id,
            requested_at=now,
            purpose="Fuel issue for machinery operation",
            status="draft",
            created_by_user_id=user_id,
        )
        db.add(stock_request)
        db.flush()
        request_line = InventoryStockRequestLine(
            company_id=uuid.UUID(company_id),
            request_id=stock_request.id,
            line_number=1,
            item_id=item.id,
            quantity_requested=Decimal("280.500"),
            unit="litre",
        )
        db.add(request_line)
        issuer = User(
            username=f"fuel_issuer_{uuid.uuid4().hex[:12]}",
            email=f"fuel_issuer_{uuid.uuid4().hex[:12]}@example.invalid",
            password_hash=hash_password("Test-Password-2026!"),
            is_active=True,
        )
        db.add(issuer)
        db.flush()
        issuer_membership = CompanyMembership(
            user_id=issuer.id,
            company_id=uuid.UUID(company_id),
            is_active=True,
        )
        db.add(issuer_membership)
        db.commit()
        issuer_id = issuer.id
        request_id = str(stock_request.id)
        request_line_id = str(request_line.id)
        inventory_base = f"/api/v1/companies/{company_id}/inventory"
        receipt = client.post(
            f"{inventory_base}/goods-receipts",
            headers=headers,
            json={
                "receipt_code": f"FUEL-RECEIPT-{uuid.uuid4().hex[:8].upper()}",
                "location_id": str(location.id),
                "received_at": now.isoformat(),
                "received_by_employee_id": str(operator.id),
                "supplier_name": "Parts supplier",
                "lines": [{
                    "item_id": str(item.id),
                    "quantity_received": "500.000",
                    "quantity_accepted": "500.000",
                    "quantity_rejected": "0",
                    "unit": "litre",
                }],
            },
        )
        assert receipt.status_code == 201, receipt.text
        posted_receipt = client.post(
            f"{inventory_base}/goods-receipts/{receipt.json()['id']}/post",
            headers=headers,
        )
        assert posted_receipt.status_code == 200, posted_receipt.text

        request_base = f"/api/v1/companies/{company_id}/inventory/stock-requests/{request_id}"
        submitted = client.post(f"{request_base}/submit", headers=headers)
        assert submitted.status_code == 200, submitted.text
        decided = client.post(
            f"{request_base}/decision",
            headers=headers,
            json={
                "decision": "approved",
                "line_approvals": [
                    {"request_line_id": request_line_id, "quantity_approved": "280.500"}
                ],
            },
        )
        assert decided.status_code == 200, decided.text
        reserved = client.post(
            f"{inventory_base}/stock-reservations",
            headers=headers,
            json={
                "reservation_code": f"FUEL-RES-{uuid.uuid4().hex[:8].upper()}",
                "request_line_id": request_line_id,
                "location_id": str(location.id),
                "quantity_reserved": "185.500",
                "reserved_at": now.isoformat(),
                "unit": "litre",
            },
        )
        assert reserved.status_code == 201, reserved.text
        reservation_id = reserved.json()["id"]

        transaction = InventoryStockTransaction(
            company_id=uuid.UUID(company_id),
            transaction_code=f"FUEL-TXN-{uuid.uuid4().hex[:8].upper()}",
            transaction_type="issue",
            status="draft",
            occurred_at=now,
            created_by_user_id=user_id,
        )
        db.add(transaction)
        db.flush()
        line = InventoryStockTransactionLine(
            company_id=uuid.UUID(company_id),
            transaction_id=transaction.id,
            line_number=1,
            item_id=item.id,
            movement_type="issue",
            from_location_id=location.id,
            quantity=Decimal("185.500"),
            unit="litre",
            stock_request_line_id=request_line.id,
            reservation_id=uuid.UUID(reservation_id),
        )
        db.add(line)
        db.flush()
        transaction.status = "posted"
        transaction.posted_at = now
        transaction.posted_by_user_id = user_id
        db.flush()
        stock_issue = InventoryStockIssue(
            company_id=uuid.UUID(company_id),
            issue_code=f"FUEL-ISS-{uuid.uuid4().hex[:8].upper()}",
            request_id=stock_request.id,
            location_id=location.id,
            issued_at=now,
            issued_to_employee_id=operator.id,
            stock_transaction_id=transaction.id,
            status="posted",
            created_by_user_id=user_id,
            issued_by_user_id=issuer_id,
        )
        db.add(stock_issue)
        db.commit()
        line_id = str(line.id)
        operator_id = str(operator.id)
        project_id = str(project.id)
        project_code = project.code
        item_id = str(item.id)
        location_id = str(location.id)
        issue_id = str(stock_issue.id)

    base = f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/fuel-issues"
    payload = {
        "stock_transaction_line_id": line_id,
        "operator_employee_id": operator_id,
        "meter_type": "hour_meter",
        "meter_reading_value": "842.5",
        "measurement_method": "metered",
        "notes": "Pump meter reading recorded at issue.",
    }
    created = client.post(base, headers=headers, json=payload)
    assert created.status_code == 201, created.text
    record = created.json()
    assert record["stock_issue_id"] == issue_id
    assert record["stock_transaction_line_id"] == line_id
    assert record["item_id"] == item_id
    assert record["source_location_id"] == location_id
    assert record["quantity_litres"] == "185.500"
    assert record["operator_employee_id"] == operator_id
    assert record["issued_by_user_id"] == str(issuer_id)
    assert record["meter_reading_value"] == "842.50"
    assert record["measurement_method"] == "metered"

    # Link the immutable asset-level fuel attribution to one repair work order.
    repair_fuel_url = f"/api/v1/companies/{company_id}/machinery/repairs/{repair_id}/fuel-issues"
    linked = client.post(repair_fuel_url, headers=headers, json={"fuel_issue_id": record["id"]})
    assert linked.status_code == 201, linked.text
    assert linked.json()["repair_id"] == repair_id
    assert linked.json()["quantity_litres"] == "185.500"
    listed_repair_fuel = client.get(repair_fuel_url, headers=headers)
    assert listed_repair_fuel.status_code == 200, listed_repair_fuel.text
    assert [row["id"] for row in listed_repair_fuel.json()] == [record["id"]]

    duplicate_link = client.post(repair_fuel_url, headers=headers, json={"fuel_issue_id": record["id"]})
    assert duplicate_link.status_code == 409, duplicate_link.text

    closed_repair = MachineryRepair(
        company_id=uuid.UUID(company_id), machinery_asset_id=uuid.UUID(asset_id),
        repair_code=f"FUEL-CLOSED-{uuid.uuid4().hex[:8].upper()}",
        status="cancelled", priority="normal", created_by_user_id=user_id,
    )
    with SessionLocal() as db:
        db.add(closed_repair)
        db.commit()
        closed_repair_id = str(closed_repair.id)
    closed_link = client.post(
        f"/api/v1/companies/{company_id}/machinery/repairs/{closed_repair_id}/fuel-issues",
        headers=headers, json={"fuel_issue_id": record["id"]},
    )
    assert closed_link.status_code == 409, closed_link.text

    other_asset = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets",
        headers=headers,
        json={"asset_code": f"FUEL-OTHER-{uuid.uuid4().hex[:6].upper()}",
              "name": "Other Fuel Excavator", "machinery_type_id": machinery_type["id"]},
    )
    assert other_asset.status_code == 201, other_asset.text
    other_repair = MachineryRepair(
        company_id=uuid.UUID(company_id), machinery_asset_id=uuid.UUID(other_asset.json()["id"]),
        repair_code=f"FUEL-OTHER-REPAIR-{uuid.uuid4().hex[:6].upper()}",
        status="awaiting_parts", priority="normal", created_by_user_id=user_id,
    )
    with SessionLocal() as db:
        db.add(other_repair)
        db.commit()
        other_repair_id = str(other_repair.id)
    cross_asset_link = client.post(
        f"/api/v1/companies/{company_id}/machinery/repairs/{other_repair_id}/fuel-issues",
        headers=headers, json={"fuel_issue_id": record["id"]},
    )
    assert cross_asset_link.status_code == 422, cross_asset_link.text

    execution = client.get(
        f"/api/v1/companies/{company_id}/machinery/repairs/{repair_id}/execution-summary",
        headers=headers,
    )
    assert execution.status_code == 200, execution.text
    execution_data = execution.json()
    assert execution_data["fuel_issue_count"] == 1
    assert execution_data["total_fuel_litres_issued"] == "185.500"
    assert execution_data["fuel_issued"][0]["item_id"] == item_id
    assert execution_data["fuel_issued"][0]["total_litres_issued"] == "185.500"
    assert execution_data["measure"] == "issued_quantity_not_consumption"

    listed = client.get(base, headers=headers)
    assert listed.status_code == 200, listed.text
    assert [row["id"] for row in listed.json()] == [record["id"]]

    summary = client.get(
        f"/api/v1/companies/{company_id}/machinery/repairs/{repair_id}/execution-summary",
        headers=headers,
    )
    assert summary.status_code == 200, summary.text
    summary_data = summary.json()
    assert summary_data["repair_id"] == repair_id
    assert summary_data["labour_entry_count"] == 0
    assert summary_data["total_labour_minutes"] == 0
    assert summary_data["parts_issue_count"] == 0
    assert summary_data["parts_issued"] == []
    assert summary_data["fuel_issue_count"] == 1
    assert summary_data["total_fuel_litres_issued"] == "185.500"
    assert summary_data["fuel_issued"][0]["item_id"] == item_id
    assert summary_data["fuel_issued"][0]["total_litres_issued"] == "185.500"
    assert summary_data["measure"] == "issued_quantity_not_consumption"

    summary = client.get(f"{base}/summary", headers=headers)
    assert summary.status_code == 200, summary.text
    summary_record = summary.json()
    assert summary_record["machinery_asset_id"] == asset_id
    assert summary_record["issue_count"] == 1
    assert summary_record["total_litres_issued"] == "185.500"
    assert summary_record["metered_issue_count"] == 1
    assert summary_record["manual_issue_count"] == 0
    assert summary_record["measure"] == "issued_quantity_not_consumption"

    bounded_summary = client.get(
        f"{base}/summary",
        headers=headers,
        params={"from_date": now.date().isoformat(), "to_date": now.date().isoformat()},
    )
    assert bounded_summary.status_code == 200, bounded_summary.text
    assert bounded_summary.json()["total_litres_issued"] == "185.500"


    operator_summary = client.get(
        f"{base}/operators/summary", headers=headers,
        params={"from_date": now.date().isoformat(), "to_date": now.date().isoformat()},
    )
    assert operator_summary.status_code == 200, operator_summary.text
    operator_report = operator_summary.json()
    assert operator_report["issue_count"] == 1
    assert operator_report["total_litres_issued"] == "185.500"
    assert operator_report["operator_count"] == 1
    assert operator_report["operators"][0]["operator_employee_id"] == operator_id
    assert operator_report["operators"][0]["employee_number"].startswith("FUEL-OP-")
    assert operator_report["operators"][0]["total_litres_issued"] == "185.500"
    assert operator_report["operators"][0]["metered_issue_count"] == 1
    assert operator_report["measure"] == "issued_quantity_not_consumption"

    project_summary = client.get(
        f"{base}/projects/summary", headers=headers,
        params={"from_date": now.date().isoformat(), "to_date": now.date().isoformat()},
    )
    assert project_summary.status_code == 200, project_summary.text
    project_report = project_summary.json()
    assert project_report["issue_count"] == 1
    assert project_report["total_litres_issued"] == "185.500"
    assert project_report["project_count"] == 1
    assert project_report["unassigned_issue_count"] == 0
    assert project_report["projects"][0]["project_code"].startswith("FUEL-PROJ-")
    assert project_report["projects"][0]["project_name"] == "Fuel Attribution Test Project"
    assert project_report["projects"][0]["assignment_status"] == "assigned"
    assert project_report["projects"][0]["total_litres_issued"] == "185.500"
    assert project_report["projects"][0]["metered_issue_count"] == 1
    assert project_report["measure"] == "issued_quantity_not_consumption"

    # Add a manual issue between two metered observations. The interval must
    # include all fuel issued after the prior observation through the new one.
    with SessionLocal() as db:
        original_line = db.get(InventoryStockTransactionLine, uuid.UUID(line_id))
        original_issue = db.get(InventoryStockIssue, uuid.UUID(issue_id))
        assert original_line is not None and original_issue is not None
        interval_rows = [
            (2, Decimal("15.000"), now + timedelta(minutes=30), None, None, "manual"),
            (3, Decimal("60.000"), now + timedelta(hours=1), "hour_meter", Decimal("852.50"), "metered"),
            (4, Decimal("20.000"), now + timedelta(hours=2), "hour_meter", Decimal("852.50"), "metered"),
        ]
        for line_number, quantity, issued_at, meter_kind, meter_value, method in interval_rows:
            interval_transaction = InventoryStockTransaction(
                company_id=uuid.UUID(company_id),
                transaction_code=f"FUEL-INTERVAL-{uuid.uuid4().hex[:8].upper()}",
                transaction_type="issue",
                status="draft",
                occurred_at=issued_at,
                created_by_user_id=user_id,
            )
            db.add(interval_transaction)
            db.flush()
            movement_line = InventoryStockTransactionLine(
                company_id=uuid.UUID(company_id),
                transaction_id=interval_transaction.id,
                line_number=1,
                item_id=original_line.item_id,
                movement_type="issue",
                from_location_id=original_line.from_location_id,
                quantity=quantity,
                unit="litre",
                stock_request_line_id=original_line.stock_request_line_id,
            )
            db.add(movement_line)
            db.flush()
            interval_transaction.status = "posted"
            interval_transaction.posted_at = issued_at
            interval_transaction.posted_by_user_id = user_id
            db.flush()
            interval_issue = InventoryStockIssue(
                company_id=uuid.UUID(company_id),
                issue_code=f"FUEL-INTERVAL-ISS-{uuid.uuid4().hex[:8].upper()}",
                request_id=original_issue.request_id,
                location_id=original_issue.location_id,
                issued_at=issued_at,
                issued_to_employee_id=original_issue.issued_to_employee_id,
                stock_transaction_id=interval_transaction.id,
                status="posted",
                created_by_user_id=user_id,
                issued_by_user_id=issuer_id,
            )
            db.add(interval_issue)
            db.flush()
            db.add(MachineryFuelIssue(
                company_id=uuid.UUID(company_id),
                machinery_asset_id=uuid.UUID(asset_id),
                stock_issue_id=interval_issue.id,
                stock_transaction_line_id=movement_line.id,
                item_id=uuid.UUID(item_id),
                source_location_id=uuid.UUID(location_id),
                project_id=uuid.UUID(project_id),
                operator_employee_id=uuid.UUID(operator_id),
                issued_by_user_id=issuer_id,
                issued_at=issued_at,
                quantity_litres=quantity,
                meter_type=meter_kind,
                meter_reading_value=meter_value,
                measurement_method=method,
                created_by_user_id=user_id,
            ))
        db.commit()

    intervals_url = f"{base}/meter-intervals"
    intervals = client.get(intervals_url, headers=headers)
    assert intervals.status_code == 200, intervals.text
    interval_rows = intervals.json()
    assert len(interval_rows) == 2
    first_interval = interval_rows[0]
    assert first_interval["previous_issue_id"] == record["id"]
    assert first_interval["start_meter_reading"] == "842.50"
    assert first_interval["end_meter_reading"] == "852.50"
    assert first_interval["meter_delta"] == "10.00"
    assert first_interval["litres_issued"] == "75.000"
    assert first_interval["litres_issued_per_meter_unit"] == "7.500"
    assert first_interval["interval_status"] == "valid"
    assert first_interval["measure"] == "issued_quantity_per_meter_interval_not_consumption"
    assert interval_rows[1]["meter_delta"] is None
    assert interval_rows[1]["interval_status"] == "non_increasing_meter"
    assert interval_rows[1]["litres_issued"] == "20.000"

    filtered_intervals = client.get(
        intervals_url, headers=headers,
        params={"meter_type": "hour_meter", "from_date": now.date().isoformat(),
                "to_date": now.date().isoformat(), "limit": 1, "offset": 1},
    )
    assert filtered_intervals.status_code == 200, filtered_intervals.text
    assert len(filtered_intervals.json()) == 1, f"now={now!r}; intervals={interval_rows!r}; filtered={filtered_intervals.json()!r}"
    assert filtered_intervals.json()[0]["interval_status"] == "non_increasing_meter"

    invalid_interval_range = client.get(
        intervals_url, headers=headers,
        params={"from_date": (now.date() + timedelta(days=1)).isoformat(),
                "to_date": now.date().isoformat()},
    )
    assert invalid_interval_range.status_code == 422, invalid_interval_range.text


    empty_project_range = client.get(
        f"{base}/projects/summary", headers=headers,
        params={"from_date": (now.date() + timedelta(days=1)).isoformat()},
    )
    assert empty_project_range.status_code == 200, empty_project_range.text
    assert empty_project_range.json()["project_count"] == 0
    assert empty_project_range.json()["projects"] == []

    empty_operator_range = client.get(
        f"{base}/operators/summary", headers=headers,
        params={"from_date": (now.date() + timedelta(days=1)).isoformat()},
    )
    assert empty_operator_range.status_code == 200, empty_operator_range.text
    assert empty_operator_range.json()["operator_count"] == 0

    invalid_range = client.get(
        f"{base}/summary",
        headers=headers,
        params={"from_date": (now.date() + timedelta(days=1)).isoformat(), "to_date": now.date().isoformat()},
    )
    assert invalid_range.status_code == 422, invalid_range.text

    duplicate = client.post(base, headers=headers, json=payload)
    assert duplicate.status_code == 409, duplicate.text

    invalid_meter = {**payload, "meter_reading_value": None}
    rejected = client.post(base, headers=headers, json=invalid_meter)
    assert rejected.status_code == 422, rejected.text



def test_machinery_repair_parts_issue_attribution_uses_posted_inventory_line(api_context):
    from app.database import SessionLocal
    from app.models import MachineryRepair

    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    user_id = uuid.UUID(api_context["user_id"])
    _, machinery_type = _create_machinery_category_and_type(api_context)
    asset = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets",
        headers=headers,
        json={"asset_code": "PART-LINK-001", "name": "Parts Link Excavator",
              "machinery_type_id": machinery_type["id"]},
    )
    assert asset.status_code == 201, asset.text
    asset_id = asset.json()["id"]
    with SessionLocal() as db:
        repair = MachineryRepair(company_id=uuid.UUID(company_id), machinery_asset_id=uuid.UUID(asset_id), repair_code=f"PART-REPAIR-{uuid.uuid4().hex[:8].upper()}", status="awaiting_parts", priority="normal", created_by_user_id=user_id)
        db.add(repair)
        db.commit()
        repair_id = str(repair.id)

    now = datetime.now(timezone.utc)
    with SessionLocal() as db:
        operator = Employee(
            company_id=uuid.UUID(company_id),
            employee_number=f"PART-OP-{uuid.uuid4().hex[:8].upper()}",
            first_name="Parts", last_name="Operator",
        )
        item = InventoryItem(
            company_id=uuid.UUID(company_id),
            item_code=f"FILTER-{uuid.uuid4().hex[:8].upper()}",
            name="Hydraulic filter",
            category="Parts",
            stock_method="quantity",
            base_unit="each",
            created_by_user_id=user_id,
        )
        location = InventoryLocation(
            company_id=uuid.UUID(company_id),
            location_code=f"TANK-{uuid.uuid4().hex[:8].upper()}",
            name="Workshop parts store",
            location_type="storage_area",
            created_by_user_id=user_id,
        )
        db.add_all([operator, item, location])
        db.flush()
        stock_request = InventoryStockRequest(
            company_id=uuid.UUID(company_id),
            request_code=f"PART-REQ-{uuid.uuid4().hex[:8].upper()}",
            requested_by_employee_id=operator.id,
            requested_at=now,
            purpose="Parts issue for machinery operation",
            status="draft",
            created_by_user_id=user_id,
        )
        db.add(stock_request)
        db.flush()
        request_line = InventoryStockRequestLine(
            company_id=uuid.UUID(company_id),
            request_id=stock_request.id,
            line_number=1,
            item_id=item.id,
            quantity_requested=Decimal("185.500"),
            unit="each",
        )
        db.add(request_line)
        issuer = User(
            username=f"parts_issuer_{uuid.uuid4().hex[:12]}",
            email=f"parts_issuer_{uuid.uuid4().hex[:12]}@example.invalid",
            password_hash=hash_password("Test-Password-2026!"),
            is_active=True,
        )
        db.add(issuer)
        db.flush()
        issuer_membership = CompanyMembership(
            user_id=issuer.id,
            company_id=uuid.UUID(company_id),
            is_active=True,
        )
        db.add(issuer_membership)
        db.commit()
        issuer_id = issuer.id
        request_id = str(stock_request.id)
        request_line_id = str(request_line.id)
        inventory_base = f"/api/v1/companies/{company_id}/inventory"
        receipt = client.post(
            f"{inventory_base}/goods-receipts",
            headers=headers,
            json={
                "receipt_code": f"PART-RECEIPT-{uuid.uuid4().hex[:8].upper()}",
                "location_id": str(location.id),
                "received_at": now.isoformat(),
                "received_by_employee_id": str(operator.id),
                "supplier_name": "Parts supplier",
                "lines": [{
                    "item_id": str(item.id),
                    "quantity_received": "500.000",
                    "quantity_accepted": "500.000",
                    "quantity_rejected": "0",
                    "unit": "each",
                }],
            },
        )
        assert receipt.status_code == 201, receipt.text
        posted_receipt = client.post(
            f"{inventory_base}/goods-receipts/{receipt.json()['id']}/post",
            headers=headers,
        )
        assert posted_receipt.status_code == 200, posted_receipt.text

        request_base = f"/api/v1/companies/{company_id}/inventory/stock-requests/{request_id}"
        submitted = client.post(f"{request_base}/submit", headers=headers)
        assert submitted.status_code == 200, submitted.text
        decided = client.post(
            f"{request_base}/decision",
            headers=headers,
            json={
                "decision": "approved",
                "line_approvals": [
                    {"request_line_id": request_line_id, "quantity_approved": "185.500"}
                ],
            },
        )
        assert decided.status_code == 200, decided.text
        reserved = client.post(
            f"{inventory_base}/stock-reservations",
            headers=headers,
            json={
                "reservation_code": f"PART-RES-{uuid.uuid4().hex[:8].upper()}",
                "request_line_id": request_line_id,
                "location_id": str(location.id),
                "quantity_reserved": "185.500",
                "reserved_at": now.isoformat(),
                "unit": "each",
            },
        )
        assert reserved.status_code == 201, reserved.text
        reservation_id = reserved.json()["id"]

        transaction = InventoryStockTransaction(
            company_id=uuid.UUID(company_id),
            transaction_code=f"PART-TXN-{uuid.uuid4().hex[:8].upper()}",
            transaction_type="issue",
            status="draft",
            occurred_at=now,
            created_by_user_id=user_id,
        )
        db.add(transaction)
        db.flush()
        line = InventoryStockTransactionLine(
            company_id=uuid.UUID(company_id),
            transaction_id=transaction.id,
            line_number=1,
            item_id=item.id,
            movement_type="issue",
            from_location_id=location.id,
            quantity=Decimal("185.500"),
            unit="each",
            stock_request_line_id=request_line.id,
            reservation_id=uuid.UUID(reservation_id),
        )
        db.add(line)
        db.flush()
        transaction.status = "posted"
        transaction.posted_at = now
        transaction.posted_by_user_id = user_id
        db.flush()
        stock_issue = InventoryStockIssue(
            company_id=uuid.UUID(company_id),
            issue_code=f"PART-ISS-{uuid.uuid4().hex[:8].upper()}",
            request_id=stock_request.id,
            location_id=location.id,
            issued_at=now,
            issued_to_employee_id=operator.id,
            stock_transaction_id=transaction.id,
            status="posted",
            created_by_user_id=user_id,
            issued_by_user_id=issuer_id,
        )
        db.add(stock_issue)
        db.commit()
        line_id = str(line.id)
        operator_id = str(operator.id)
        item_id = str(item.id)
        location_id = str(location.id)
        issue_id = str(stock_issue.id)

    base = f"/api/v1/companies/{company_id}/machinery/repairs/{repair_id}/parts-issues"
    payload = {
        "stock_transaction_line_id": line_id,
        "notes": "Replacement hydraulic filter issued to repair work order.",
    }
    created = client.post(base, headers=headers, json=payload)
    assert created.status_code == 201, created.text
    record = created.json()
    assert record["stock_issue_id"] == issue_id
    assert record["stock_transaction_line_id"] == line_id
    assert record["item_id"] == item_id
    assert record["source_location_id"] == location_id
    assert record["quantity"] == "185.500"
    assert record["unit"] == "each"
    assert record["issued_to_employee_id"] == operator_id
    assert record["issued_by_user_id"] == str(issuer_id)
    assert record["repair_id"] == repair_id
    assert record["machinery_asset_id"] == asset_id

    listed = client.get(base, headers=headers)
    assert listed.status_code == 200, listed.text
    assert [row["id"] for row in listed.json()] == [record["id"]]

    duplicate = client.post(base, headers=headers, json=payload)
    assert duplicate.status_code == 409, duplicate.text

    from app.database import SessionLocal
    with SessionLocal() as db:
        receiver = Employee(
            company_id=uuid.UUID(company_id),
            employee_number=f"PART-RCV-{uuid.uuid4().hex[:8].upper()}",
            first_name="Stock",
            last_name="Receiver",
        )
        db.add(receiver)
        db.commit()
        receiver_id = str(receiver.id)

    inventory_base = f"/api/v1/companies/{company_id}/inventory"
    stock_return = client.post(
        f"{inventory_base}/stock-returns",
        headers=headers,
        json={
            "return_code": f"PART-RET-{uuid.uuid4().hex[:8].upper()}",
            "original_issue_id": issue_id,
            "location_id": location_id,
            "returned_at": (now + timedelta(minutes=5)).isoformat(),
            "returned_by_employee_id": operator_id,
            "received_by_employee_id": receiver_id,
            "notes": "Unused filter returned from repair.",
            "lines": [{
                "original_issue_transaction_line_id": line_id,
                "quantity_returned": "25.500",
                "unit": "each",
                "return_condition": "usable",
            }],
        },
    )
    assert stock_return.status_code == 201, stock_return.text
    posted_return = client.post(
        f"{inventory_base}/stock-returns/{stock_return.json()['id']}/post",
        headers=headers,
    )
    assert posted_return.status_code == 200, posted_return.text

    summary = client.get(
        f"/api/v1/companies/{company_id}/machinery/repairs/{repair_id}/execution-summary",
        headers=headers,
    )
    assert summary.status_code == 200, summary.text
    parts_summary = summary.json()["parts_issued"][0]
    assert parts_summary["quantity_issued"] == "185.500"
    assert parts_summary["quantity_returned"] == "25.500"
    assert parts_summary["quantity_outstanding"] == "160.000"

    disposition_url = (
        f"/api/v1/companies/{company_id}/machinery/repairs/{repair_id}/parts-issues/"
        f"{record['id']}/disposition"
    )
    incomplete_disposition = client.post(
        disposition_url, headers=headers,
        json={
            "recorded_by_employee_id": operator_id,
            "recorded_at": (now + timedelta(minutes=6)).isoformat(),
            "installed_quantity": "130.000",
            "scrapped_quantity": "10.000",
            "retained_quantity": "19.999",
            "notes": "Initial count does not account for all outstanding parts.",
        },
    )
    assert incomplete_disposition.status_code == 409, incomplete_disposition.text

    transition_url = f"/api/v1/companies/{company_id}/machinery/repairs/{repair_id}/transition"
    started = client.post(transition_url, headers=headers, json={
        "status": "in_progress", "recorded_by_employee_id": operator_id,
        "recorded_at": (now + timedelta(minutes=8)).isoformat(),
        "notes": "Repair work started after parts became available.",
    })
    assert started.status_code == 200, started.text
    blocked_completion = client.post(transition_url, headers=headers, json={
        "status": "completed", "recorded_by_employee_id": operator_id,
        "recorded_at": (now + timedelta(minutes=9)).isoformat(),
        "notes": "Attempted close-out before parts disposition.",
        "work_performed": "Hydraulic filter replaced and inspected.",
        "readiness_outcome": "ready",
        "test_results": "Functional test passed.",
        "final_meter_reading_value": "850.00",
    })
    assert blocked_completion.status_code == 409, blocked_completion.text

    disposition = client.post(
        disposition_url, headers=headers,
        json={
            "recorded_by_employee_id": operator_id,
            "recorded_at": (now + timedelta(minutes=7)).isoformat(),
            "installed_quantity": "130.000",
            "scrapped_quantity": "10.000",
            "retained_quantity": "20.000",
            "notes": "Filter installed; damaged packaging contents scrapped; spare quantity retained for follow-up.",
        },
    )
    assert disposition.status_code == 201, disposition.text
    assert disposition.json()["part_issue_id"] == record["id"]
    assert disposition.json()["recorded_by_employee_id"] == operator_id
    assert disposition.json()["recorded_by_user_id"] == str(user_id)
    assert disposition.json()["installed_quantity"] == "130.000"
    assert disposition.json()["scrapped_quantity"] == "10.000"
    assert disposition.json()["retained_quantity"] == "20.000"

    duplicate_disposition = client.post(
        disposition_url, headers=headers,
        json={
            "recorded_by_employee_id": operator_id,
            "recorded_at": (now + timedelta(minutes=8)).isoformat(),
            "installed_quantity": "160.000",
            "notes": "Duplicate disposition must be rejected.",
        },
    )
    assert duplicate_disposition.status_code == 409, duplicate_disposition.text

    completed = client.post(transition_url, headers=headers, json={
        "status": "completed", "recorded_by_employee_id": operator_id,
        "recorded_at": (now + timedelta(minutes=11)).isoformat(),
        "notes": "Repair closed after all issued parts were accounted for.",
        "work_performed": "Hydraulic filter replaced and inspected.",
        "readiness_outcome": "ready",
        "test_results": "Functional test passed.",
        "final_meter_reading_value": "851.00",
    })
    assert completed.status_code == 200, completed.text
    assert completed.json()["status"] == "completed"

    dispositions = client.get(
        f"/api/v1/companies/{company_id}/machinery/repairs/{repair_id}/parts-dispositions",
        headers=headers,
    )
    assert dispositions.status_code == 200, dispositions.text
    assert [item["id"] for item in dispositions.json()] == [disposition.json()["id"]]


    from sqlalchemy import text
    from sqlalchemy.exc import DBAPIError
    with SessionLocal() as db:
        with pytest.raises(DBAPIError, match="Machinery repair part dispositions are append-only"):
            db.execute(text(
                "UPDATE machinery_repair_part_dispositions SET notes = 'Tampered' WHERE id = :id"
            ), {"id": disposition.json()["id"]})
        db.rollback()
        with pytest.raises(DBAPIError, match="Machinery repair part dispositions are append-only"):
            db.execute(text(
                "DELETE FROM machinery_repair_part_dispositions WHERE id = :id"
            ), {"id": disposition.json()["id"]})
        db.rollback()






def test_machinery_maintenance_parts_issue_attribution_uses_posted_inventory_line(api_context):
    from app.database import SessionLocal
    from app.models import MachineryMaintenanceEvent, MachineryMaintenanceLabourEntry, MachineryRepair

    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    user_id = uuid.UUID(api_context["user_id"])
    _, machinery_type = _create_machinery_category_and_type(api_context)
    asset = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets",
        headers=headers,
        json={"asset_code": "PART-LINK-001", "name": "Parts Link Excavator",
              "machinery_type_id": machinery_type["id"]},
    )
    assert asset.status_code == 201, asset.text
    asset_id = asset.json()["id"]
    with SessionLocal() as db:
        event = MachineryMaintenanceEvent(
            company_id=uuid.UUID(company_id),
            machinery_asset_id=uuid.UUID(asset_id),
            status="scheduled",
            due_at=datetime.now(timezone.utc),
            created_by_user_id=user_id,
        )
        db.add(event)
        db.commit()
        event_id = str(event.id)

    now = datetime.now(timezone.utc)
    with SessionLocal() as db:
        operator = Employee(
            company_id=uuid.UUID(company_id),
            employee_number=f"PART-OP-{uuid.uuid4().hex[:8].upper()}",
            first_name="Parts", last_name="Operator",
        )
        item = InventoryItem(
            company_id=uuid.UUID(company_id),
            item_code=f"FILTER-{uuid.uuid4().hex[:8].upper()}",
            name="Hydraulic filter",
            category="Parts",
            stock_method="quantity",
            base_unit="each",
            created_by_user_id=user_id,
        )
        location = InventoryLocation(
            company_id=uuid.UUID(company_id),
            location_code=f"TANK-{uuid.uuid4().hex[:8].upper()}",
            name="Workshop parts store",
            location_type="storage_area",
            created_by_user_id=user_id,
        )
        db.add_all([operator, item, location])
        db.flush()
        stock_request = InventoryStockRequest(
            company_id=uuid.UUID(company_id),
            request_code=f"PART-REQ-{uuid.uuid4().hex[:8].upper()}",
            requested_by_employee_id=operator.id,
            requested_at=now,
            purpose="Parts issue for machinery operation",
            status="draft",
            created_by_user_id=user_id,
        )
        db.add(stock_request)
        db.flush()
        request_line = InventoryStockRequestLine(
            company_id=uuid.UUID(company_id),
            request_id=stock_request.id,
            line_number=1,
            item_id=item.id,
            quantity_requested=Decimal("185.500"),
            unit="each",
        )
        db.add(request_line)
        issuer = User(
            username=f"parts_issuer_{uuid.uuid4().hex[:12]}",
            email=f"parts_issuer_{uuid.uuid4().hex[:12]}@example.invalid",
            password_hash=hash_password("Test-Password-2026!"),
            is_active=True,
        )
        db.add(issuer)
        db.flush()
        issuer_membership = CompanyMembership(
            user_id=issuer.id,
            company_id=uuid.UUID(company_id),
            is_active=True,
        )
        db.add(issuer_membership)
        db.commit()
        issuer_id = issuer.id
        request_id = str(stock_request.id)
        request_line_id = str(request_line.id)
        inventory_base = f"/api/v1/companies/{company_id}/inventory"
        receipt = client.post(
            f"{inventory_base}/goods-receipts",
            headers=headers,
            json={
                "receipt_code": f"PART-RECEIPT-{uuid.uuid4().hex[:8].upper()}",
                "location_id": str(location.id),
                "received_at": now.isoformat(),
                "received_by_employee_id": str(operator.id),
                "supplier_name": "Parts supplier",
                "lines": [{
                    "item_id": str(item.id),
                    "quantity_received": "500.000",
                    "quantity_accepted": "500.000",
                    "quantity_rejected": "0",
                    "unit": "each",
                }],
            },
        )
        assert receipt.status_code == 201, receipt.text
        posted_receipt = client.post(
            f"{inventory_base}/goods-receipts/{receipt.json()['id']}/post",
            headers=headers,
        )
        assert posted_receipt.status_code == 200, posted_receipt.text

        request_base = f"/api/v1/companies/{company_id}/inventory/stock-requests/{request_id}"
        submitted = client.post(f"{request_base}/submit", headers=headers)
        assert submitted.status_code == 200, submitted.text
        decided = client.post(
            f"{request_base}/decision",
            headers=headers,
            json={
                "decision": "approved",
                "line_approvals": [
                    {"request_line_id": request_line_id, "quantity_approved": "185.500"}
                ],
            },
        )
        assert decided.status_code == 200, decided.text
        reserved = client.post(
            f"{inventory_base}/stock-reservations",
            headers=headers,
            json={
                "reservation_code": f"PART-RES-{uuid.uuid4().hex[:8].upper()}",
                "request_line_id": request_line_id,
                "location_id": str(location.id),
                "quantity_reserved": "185.500",
                "reserved_at": now.isoformat(),
                "unit": "each",
            },
        )
        assert reserved.status_code == 201, reserved.text
        reservation_id = reserved.json()["id"]

        transaction = InventoryStockTransaction(
            company_id=uuid.UUID(company_id),
            transaction_code=f"PART-TXN-{uuid.uuid4().hex[:8].upper()}",
            transaction_type="issue",
            status="draft",
            occurred_at=now,
            created_by_user_id=user_id,
        )
        db.add(transaction)
        db.flush()
        line = InventoryStockTransactionLine(
            company_id=uuid.UUID(company_id),
            transaction_id=transaction.id,
            line_number=1,
            item_id=item.id,
            movement_type="issue",
            from_location_id=location.id,
            quantity=Decimal("185.500"),
            unit="each",
            stock_request_line_id=request_line.id,
            reservation_id=uuid.UUID(reservation_id),
        )
        db.add(line)
        db.flush()
        transaction.status = "posted"
        transaction.posted_at = now
        transaction.posted_by_user_id = user_id
        db.flush()
        stock_issue = InventoryStockIssue(
            company_id=uuid.UUID(company_id),
            issue_code=f"PART-ISS-{uuid.uuid4().hex[:8].upper()}",
            request_id=stock_request.id,
            location_id=location.id,
            issued_at=now,
            issued_to_employee_id=operator.id,
            stock_transaction_id=transaction.id,
            status="posted",
            created_by_user_id=user_id,
            issued_by_user_id=issuer_id,
        )
        db.add(stock_issue)
        db.commit()
        line_id = str(line.id)
        operator_id = str(operator.id)
        item_id = str(item.id)
        location_id = str(location.id)
        issue_id = str(stock_issue.id)

    base = f"/api/v1/companies/{company_id}/machinery/maintenance-events/{event_id}/parts-issues"
    payload = {
        "stock_transaction_line_id": line_id,
        "notes": "Replacement hydraulic filter issued for scheduled maintenance.",
    }
    created = client.post(base, headers=headers, json=payload)
    assert created.status_code == 201, created.text
    record = created.json()
    assert record["stock_issue_id"] == issue_id
    assert record["stock_transaction_line_id"] == line_id
    assert record["item_id"] == item_id
    assert record["source_location_id"] == location_id
    assert record["quantity"] == "185.500"
    assert record["unit"] == "each"
    assert record["issued_to_employee_id"] == operator_id
    assert record["issued_by_user_id"] == str(issuer_id)
    assert record["maintenance_event_id"] == event_id
    assert record["machinery_asset_id"] == asset_id

    with SessionLocal() as db:
        db.add(MachineryMaintenanceLabourEntry(
            company_id=uuid.UUID(company_id),
            maintenance_event_id=uuid.UUID(event_id),
            employee_id=uuid.UUID(operator_id),
            recorded_by_user_id=user_id,
            worked_at=now,
            minutes_spent=90,
            work_description="Installed and checked the replacement hydraulic filter",
        ))
        db.commit()

    summary = client.get(
        f"/api/v1/companies/{company_id}/machinery/maintenance-events/{event_id}/execution-summary",
        headers=headers,
    )
    assert summary.status_code == 200, summary.text
    summary_data = summary.json()
    assert summary_data["event_id"] == event_id
    assert summary_data["labour_entry_count"] == 1
    assert summary_data["total_labour_minutes"] == 90
    assert summary_data["labour_by_employee"][0]["employee_id"] == operator_id
    assert summary_data["labour_by_employee"][0]["total_minutes"] == 90
    assert summary_data["parts_issue_count"] == 1
    assert len(summary_data["parts_issued"]) == 1
    assert summary_data["parts_issued"][0]["item_id"] == item_id
    assert summary_data["parts_issued"][0]["item_name"] == "Hydraulic filter"
    assert summary_data["parts_issued"][0]["quantity_issued"] == "185.500"
    assert summary_data["parts_issued"][0]["unit"] == "each"
    assert summary_data["measure"] == "issued_quantity_not_consumption"

    listed = client.get(base, headers=headers)
    assert listed.status_code == 200, listed.text
    assert [row["id"] for row in listed.json()] == [record["id"]]

    duplicate = client.post(base, headers=headers, json=payload)
    assert duplicate.status_code == 409, duplicate.text

    with SessionLocal() as db:
        repair = MachineryRepair(
            company_id=uuid.UUID(company_id),
            machinery_asset_id=uuid.UUID(asset_id),
            repair_code=f"PART-XREF-{uuid.uuid4().hex[:8].upper()}",
            status="awaiting_parts",
            priority="normal",
            created_by_user_id=user_id,
        )
        db.add(repair)
        db.commit()
        repair_id = str(repair.id)
    cross_attribution = client.post(
        f"/api/v1/companies/{company_id}/machinery/repairs/{repair_id}/parts-issues",
        headers=headers,
        json=payload,
    )
    assert cross_attribution.status_code == 409, cross_attribution.text





def test_machinery_meter_reading_corrections_preserve_history_and_monotonicity(api_context):
    from datetime import datetime, timedelta, timezone

    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    _, machinery_type = _create_machinery_category_and_type(api_context)
    asset = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets",
        headers=headers,
        json={"asset_code": "METER-COR-001", "name": "Meter Correction Excavator",
              "machinery_type_id": machinery_type["id"]},
    )
    assert asset.status_code == 201, asset.text
    asset_id = asset.json()["id"]
    first_at = datetime.now(timezone.utc) - timedelta(hours=2)
    second_at = datetime.now(timezone.utc) - timedelta(hours=1)

    first = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/meter-readings",
        headers=headers,
        json={"meter_type": "hour_meter", "reading_value": "100", "unit": "hours",
              "reading_at": first_at.isoformat(), "source": "manual"},
    )
    second = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/meter-readings",
        headers=headers,
        json={"meter_type": "hour_meter", "reading_value": "120", "unit": "hours",
              "reading_at": second_at.isoformat(), "source": "manual"},
    )
    assert first.status_code == 201, first.text
    assert second.status_code == 201, second.text

    invalid = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/meter-readings/{first.json()['id']}/correction",
        headers=headers,
        json={"action": "corrected", "corrected_value": "125", "reason": "Incorrect transcription"},
    )
    assert invalid.status_code == 422, invalid.text

    corrected = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/meter-readings/{first.json()['id']}/correction",
        headers=headers,
        json={"action": "corrected", "corrected_value": "110", "reason": "Verified against dashboard photograph"},
    )
    assert corrected.status_code == 201, corrected.text
    assert corrected.json()["original_reading_id"] == first.json()["id"]
    assert corrected.json()["corrected_value"] == "110.00"

    duplicate = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/meter-readings/{first.json()['id']}/correction",
        headers=headers,
        json={"action": "voided", "reason": "Duplicate entry"},
    )
    assert duplicate.status_code == 409, duplicate.text

    history = client.get(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/meter-reading-corrections",
        headers=headers,
    )
    assert history.status_code == 200, history.text
    assert len(history.json()) == 1
    assert history.json()[0]["reason"] == "Verified against dashboard photograph"

    effective = client.get(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/meter-readings/effective",
        headers=headers,
    )
    assert effective.status_code == 200, effective.text
    effective_by_id = {item["id"]: item for item in effective.json()}
    corrected_row = effective_by_id[first.json()["id"]]
    assert corrected_row["original_value"] == "100.00"
    assert corrected_row["effective_value"] == "110.00"
    assert corrected_row["correction_action"] == "corrected"
    assert corrected_row["correction_reason"] == "Verified against dashboard photograph"
    assert effective_by_id[second.json()["id"]]["effective_value"] == "120.00"



def test_machinery_meter_reading_can_be_voided_without_deleting_original(api_context):
    from datetime import datetime, timezone

    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    _, machinery_type = _create_machinery_category_and_type(api_context)
    asset = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets",
        headers=headers,
        json={"asset_code": "METER-VOID-001", "name": "Meter Void Excavator",
              "machinery_type_id": machinery_type["id"]},
    )
    assert asset.status_code == 201, asset.text
    asset_id = asset.json()["id"]
    reading = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/meter-readings",
        headers=headers,
        json={"meter_type": "hour_meter", "reading_value": "100", "unit": "hours",
              "reading_at": datetime.now(timezone.utc).isoformat(), "source": "manual"},
    )
    assert reading.status_code == 201, reading.text
    voided = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/meter-readings/{reading.json()['id']}/correction",
        headers=headers,
        json={"action": "voided", "reason": "Reading entered against the wrong asset"},
    )
    assert voided.status_code == 201, voided.text
    original = client.get(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/meter-readings",
        headers=headers,
    )
    assert original.status_code == 200, original.text
    assert any(item["id"] == reading.json()["id"] for item in original.json())

    effective = client.get(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/meter-readings/effective",
        headers=headers,
    )
    assert effective.status_code == 200, effective.text
    voided_row = next(item for item in effective.json() if item["id"] == reading.json()["id"])
    assert voided_row["original_value"] == "100.00"
    assert voided_row["effective_value"] is None
    assert voided_row["correction_action"] == "voided"
    assert voided_row["correction_reason"] == "Reading entered against the wrong asset"



def test_machinery_meter_usage_intervals_use_effective_readings_and_skip_voided_observations(api_context):
    from datetime import datetime, timedelta, timezone

    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    _, machinery_type = _create_machinery_category_and_type(api_context)
    asset = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets",
        headers=headers,
        json={"asset_code": "METER-USE-001", "name": "Meter Usage Excavator",
              "machinery_type_id": machinery_type["id"]},
    )
    assert asset.status_code == 201, asset.text
    asset_id = asset.json()["id"]
    now = datetime.now(timezone.utc).replace(microsecond=0)
    base = f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/meter-readings"
    readings = []
    for value, hours_ago in ((100, 3), (120, 2), (145, 1)):
        response = client.post(
            base, headers=headers,
            json={"meter_type": "hour_meter", "reading_value": str(value), "unit": "hours",
                  "reading_at": (now - timedelta(hours=hours_ago)).isoformat()},
        )
        assert response.status_code == 201, response.text
        readings.append(response.json())

    voided = client.post(
        f"{base}/{readings[1]['id']}/correction", headers=headers,
        json={"action": "voided", "reason": "Duplicate meter entry"},
    )
    assert voided.status_code == 201, voided.text

    usage_url = f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/meter-usage/intervals"
    summary = client.get(usage_url, headers=headers)
    assert summary.status_code == 200, summary.text
    intervals = summary.json()
    assert len(intervals) == 1
    assert intervals[0]["previous_reading_id"] == readings[0]["id"]
    assert intervals[0]["reading_id"] == readings[2]["id"]
    assert intervals[0]["start_value"] == "100.00"
    assert intervals[0]["end_value"] == "145.00"
    assert intervals[0]["usage"] == "45.00"
    assert intervals[0]["unit"] == "hours"
    assert intervals[0]["duration_seconds"] == 7200

    filtered = client.get(
        usage_url, headers=headers,
        params={"meter_type": "hour_meter", "from_date": now.date().isoformat(),
                "to_date": now.date().isoformat()},
    )
    assert filtered.status_code == 200, filtered.text
    assert len(filtered.json()) == 1

    reversed_range = client.get(
        usage_url, headers=headers,
        params={"from_date": (now.date() + timedelta(days=1)).isoformat(),
                "to_date": now.date().isoformat()},
    )
    assert reversed_range.status_code == 422, reversed_range.text


def test_machinery_maintenance_labour_entries_are_attributable_and_time_bounded(api_context):
    from datetime import datetime, timedelta, timezone
    from app.database import SessionLocal
    from app.models import Employee, MachineryMaintenanceEvent

    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    _, machinery_type = _create_machinery_category_and_type(api_context)
    asset = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets",
        headers=headers,
        json={"asset_code": "MAINT-LABOUR-001", "name": "Maintenance Labour Test Loader",
              "machinery_type_id": machinery_type["id"]},
    )
    assert asset.status_code == 201, asset.text

    now = datetime.now(timezone.utc)
    with SessionLocal() as db:
        mechanic = Employee(
            company_id=company_id,
            employee_number=f"MAINT-LABOUR-{uuid.uuid4().hex[:8].upper()}",
            first_name="Maintenance", last_name="Mechanic",
        )
        db.add(mechanic)
        db.flush()
        event = MachineryMaintenanceEvent(
            company_id=company_id,
            machinery_asset_id=uuid.UUID(asset.json()["id"]),
            status="in_progress",
            due_at=now,
            started_at=now - timedelta(hours=3),
            created_by_user_id=uuid.UUID(api_context["user_id"]),
        )
        db.add(event)
        db.commit()
        mechanic_id = str(mechanic.id)
        event_id = str(event.id)

    labour_url = (
        f"/api/v1/companies/{company_id}/machinery/maintenance-events/{event_id}/labour-entries"
    )
    payload = {
        "employee_id": mechanic_id,
        "worked_at": (now - timedelta(hours=1)).isoformat(),
        "minutes_spent": 75,
        "work_description": "Changed engine oil and replaced oil filter",
    }
    recorded = client.post(labour_url, headers=headers, json=payload)
    assert recorded.status_code == 201, recorded.text
    assert recorded.json()["employee_id"] == mechanic_id
    assert recorded.json()["recorded_by_user_id"] == api_context["user_id"]
    assert recorded.json()["minutes_spent"] == 75

    history = client.get(labour_url, headers=headers)
    assert history.status_code == 200
    assert len(history.json()) == 1
    assert history.json()[0]["work_description"] == payload["work_description"]

    filtered = client.get(labour_url, headers=headers, params={"employee_id": mechanic_id})
    assert filtered.status_code == 200
    assert len(filtered.json()) == 1

    invalid_duration = client.post(
        labour_url, headers=headers, json={**payload, "minutes_spent": 0},
    )
    assert invalid_duration.status_code == 422

    blank_description = client.post(
        labour_url, headers=headers, json={**payload, "work_description": "   "},
    )
    assert blank_description.status_code == 422

    before_start = client.post(
        labour_url, headers=headers,
        json={**payload, "worked_at": (now - timedelta(hours=4)).isoformat()},
    )
    assert before_start.status_code == 422

    future_work = client.post(
        labour_url, headers=headers,
        json={**payload, "worked_at": (now + timedelta(hours=1)).isoformat()},
    )
    assert future_work.status_code == 422


def test_machinery_maintenance_completion_findings_are_append_only_and_scoped(api_context):
    from datetime import datetime, timedelta, timezone
    from app.database import SessionLocal
    from app.models import Employee, MachineryMaintenanceEvent

    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    _, machinery_type = _create_machinery_category_and_type(api_context)
    asset = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets", headers=headers,
        json={"asset_code": "MAINT-FIND-001", "name": "Findings Test Loader", "machinery_type_id": machinery_type["id"]},
    )
    assert asset.status_code == 201, asset.text
    now = datetime.now(timezone.utc)
    with SessionLocal() as db:
        mechanic = Employee(company_id=uuid.UUID(company_id),
            employee_number=f"MAINT-FIND-{uuid.uuid4().hex[:8].upper()}",
            first_name="Maintenance", last_name="Mechanic")
        db.add(mechanic)
        db.flush()
        event = MachineryMaintenanceEvent(
            company_id=uuid.UUID(company_id), machinery_asset_id=uuid.UUID(asset.json()["id"]),
            status="completed", due_at=now - timedelta(days=1), started_at=now - timedelta(hours=2),
            performed_at=now - timedelta(hours=1), performed_by_employee_id=mechanic.id,
            created_by_user_id=uuid.UUID(api_context["user_id"]),
        )
        db.add(event)
        db.commit()
        event_id = str(event.id)

    base = f"/api/v1/companies/{company_id}/machinery/maintenance-events/{event_id}/findings"
    payload = {"finding_type": "recommendation", "title": "Monitor hydraulic hose",
        "description": "Hose shows early surface cracking; inspect again at the next service."}
    created = client.post(base, headers=headers, json=payload)
    assert created.status_code == 201, created.text
    record = created.json()
    assert record["maintenance_event_id"] == event_id
    assert record["finding_type"] == "recommendation"
    assert record["recorded_by_user_id"] == api_context["user_id"]
    listed = client.get(base, headers=headers)
    assert listed.status_code == 200
    assert [item["id"] for item in listed.json()] == [record["id"]]

    from sqlalchemy import text
    from sqlalchemy.exc import DBAPIError
    finding_id = record["id"]
    with SessionLocal() as db:
        with pytest.raises(DBAPIError, match="machinery maintenance findings are append-only"):
            db.execute(text(
                "UPDATE machinery_maintenance_findings SET title = 'Changed' WHERE id = :id"
            ), {"id": finding_id})
        db.rollback()
        with pytest.raises(DBAPIError, match="machinery maintenance findings are append-only"):
            db.execute(text(
                "DELETE FROM machinery_maintenance_findings WHERE id = :id"
            ), {"id": finding_id})
        db.rollback()

    assert client.post(base, headers=headers, json={**payload, "description": "   "}).status_code == 422
    assert client.post(base, headers=headers, json={**payload, "finding_type": "defect"}).status_code == 422

    with SessionLocal() as db:
        unfinished = MachineryMaintenanceEvent(
            company_id=uuid.UUID(company_id), machinery_asset_id=uuid.UUID(asset.json()["id"]),
            status="in_progress", due_at=now, started_at=now,
            created_by_user_id=uuid.UUID(api_context["user_id"]),
        )
        db.add(unfinished)
        db.commit()
        unfinished_id = str(unfinished.id)
    rejected = client.post(
        f"/api/v1/companies/{company_id}/machinery/maintenance-events/{unfinished_id}/findings",
        headers=headers, json=payload,
    )
    assert rejected.status_code == 409



def test_machinery_maintenance_completion_verifications_are_append_only_and_scoped(api_context):
    from datetime import datetime, timedelta, timezone
    from app.database import SessionLocal
    from app.models import Employee, MachineryMaintenanceEvent
    from sqlalchemy import text
    from sqlalchemy.exc import DBAPIError

    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    _, machinery_type = _create_machinery_category_and_type(api_context)
    asset = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets", headers=headers,
        json={"asset_code": "MAINT-VERIFY-001", "name": "Verification Test Loader", "machinery_type_id": machinery_type["id"]},
    )
    assert asset.status_code == 201, asset.text
    now = datetime.now(timezone.utc)
    with SessionLocal() as db:
        mechanic = Employee(
            company_id=uuid.UUID(company_id),
            employee_number=f"MAINT-VERIFY-{uuid.uuid4().hex[:8].upper()}",
            first_name="Maintenance", last_name="Mechanic",
        )
        db.add(mechanic)
        db.flush()
        completed = MachineryMaintenanceEvent(
            company_id=uuid.UUID(company_id), machinery_asset_id=uuid.UUID(asset.json()["id"]),
            status="completed", due_at=now - timedelta(days=1),
            started_at=now - timedelta(hours=2), performed_at=now - timedelta(hours=1),
            performed_by_employee_id=mechanic.id,
            created_by_user_id=uuid.UUID(api_context["user_id"]),
        )
        unfinished = MachineryMaintenanceEvent(
            company_id=uuid.UUID(company_id), machinery_asset_id=uuid.UUID(asset.json()["id"]),
            status="in_progress", due_at=now, started_at=now,
            created_by_user_id=uuid.UUID(api_context["user_id"]),
        )
        db.add_all([completed, unfinished])
        db.commit()
        event_id, unfinished_id = str(completed.id), str(unfinished.id)

    base = f"/api/v1/companies/{company_id}/machinery/maintenance-events/{event_id}/verifications"
    missing_reason = client.post(base, headers=headers, json={"verification_result": "rework_required"})
    assert missing_reason.status_code == 422
    accepted = client.post(base, headers=headers, json={"verification_result": "accepted"})
    assert accepted.status_code == 201, accepted.text
    record = accepted.json()
    assert record["maintenance_event_id"] == event_id
    assert record["verified_by_user_id"] == api_context["user_id"]
    rework = client.post(base, headers=headers, json={
        "verification_result": "rework_required",
        "note": "The hydraulic hose clamp needs to be replaced before acceptance.",
    })
    assert rework.status_code == 201, rework.text
    history = client.get(base, headers=headers)
    assert history.status_code == 200
    assert [item["verification_result"] for item in history.json()] == ["accepted", "rework_required"]

    unfinished_response = client.post(
        f"/api/v1/companies/{company_id}/machinery/maintenance-events/{unfinished_id}/verifications",
        headers=headers, json={"verification_result": "accepted"},
    )
    assert unfinished_response.status_code == 409

    with SessionLocal() as db:
        with pytest.raises(DBAPIError, match="machinery maintenance verifications are append-only"):
            db.execute(text(
                "UPDATE machinery_maintenance_verifications SET note = 'Changed' WHERE id = :id"
            ), {"id": record["id"]})
        db.rollback()
        with pytest.raises(DBAPIError, match="machinery maintenance verifications are append-only"):
            db.execute(text(
                "DELETE FROM machinery_maintenance_verifications WHERE id = :id"
            ), {"id": record["id"]})
        db.rollback()


def test_machinery_repair_links_multiple_breakdowns_and_preserves_each_history(api_context):
    from datetime import datetime, timedelta, timezone
    from app.database import SessionLocal
    from app.models import Employee, MachineryBreakdownRepair

    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    _, machinery_type = _create_machinery_category_and_type(api_context)
    asset = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets",
        headers=headers,
        json={"asset_code": "BREAKDOWN-LINKS-001", "name": "Multi Breakdown Loader",
              "machinery_type_id": machinery_type["id"]},
    )
    assert asset.status_code == 201, asset.text
    asset_id = asset.json()["id"]
    with SessionLocal() as db:
        employee = Employee(company_id=company_id, employee_number="BREAKDOWN-LINKS-EMP-01",
                            first_name="Workshop", last_name="Mechanic")
        db.add(employee)
        db.commit()
        employee_id = str(employee.id)

    now = datetime.now(timezone.utc)
    breakdown_ids = []
    for number, description in [(1, "Hydraulic hose failure"), (2, "Electrical starter failure")]:
        response = client.post(
            f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/breakdowns",
            headers=headers,
            json={"reported_by_employee_id": employee_id,
                  "reported_at": (now - timedelta(minutes=2) + timedelta(seconds=number)).isoformat(),
                  "description": description, "machine_stopped": True},
        )
        assert response.status_code == 201, response.text
        breakdown_ids.append(response.json()["id"])

    repair = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/repairs",
        headers=headers,
        json={"repair_code": "BREAKDOWN-LINKS-REPAIR-001",
              "breakdown_ids": breakdown_ids + [breakdown_ids[0]], "priority": "high"},
    )
    assert repair.status_code == 201, repair.text
    repair_id = repair.json()["id"]
    linked_breakdowns = client.get(
        f"/api/v1/companies/{company_id}/machinery/repairs/{repair_id}/breakdowns",
        headers=headers,
    )
    assert linked_breakdowns.status_code == 200, linked_breakdowns.text
    assert {item["id"] for item in linked_breakdowns.json()} == set(breakdown_ids)
    for breakdown_id in breakdown_ids:
        linked_repairs = client.get(
            f"/api/v1/companies/{company_id}/machinery/breakdowns/{breakdown_id}/repairs",
            headers=headers,
        )
        assert linked_repairs.status_code == 200, linked_repairs.text
        assert [item["id"] for item in linked_repairs.json()] == [repair_id]
    with SessionLocal() as db:
        links = db.query(MachineryBreakdownRepair).filter_by(
            company_id=company_id, repair_id=repair_id
        ).all()
        assert {str(link.breakdown_id) for link in links} == set(breakdown_ids)

    for next_status, extra in [
        ("assessed", {}),
        ("in_progress", {"work_performed": "Repaired both reported faults"}),
        ("completed", {"readiness_outcome": "ready", "test_results": "Functional checks passed"}),
        ("returned_to_service", {}),
    ]:
        response = client.post(
            f"/api/v1/companies/{company_id}/machinery/repairs/{repair_id}/transition",
            headers=headers,
            json={"status": next_status, "recorded_by_employee_id": employee_id,
                  "recorded_at": (now + timedelta(minutes=next_status == "returned_to_service" and 5 or 2)).isoformat(),
                  "notes": f"Repair {next_status}", **extra},
        )
        assert response.status_code == 200, response.text

    for breakdown_id in breakdown_ids:
        record = client.get(
            f"/api/v1/companies/{company_id}/machinery/breakdowns/{breakdown_id}/lifecycle-events",
            headers=headers,
        )
        assert record.status_code == 200, record.text
        assert [event["new_status"] for event in record.json()] == ["reported", "repair_created", "resolved"]


def test_machinery_repair_completion_requires_recorded_test_results(api_context):
    from datetime import datetime, timedelta, timezone
    from app.database import SessionLocal
    from app.models import Employee, MachineryMeterReading

    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    _, machinery_type = _create_machinery_category_and_type(api_context)
    asset = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets",
        headers=headers,
        json={"asset_code": f"REPAIR-TEST-{uuid.uuid4().hex[:8].upper()}",
              "name": "Repair Test Evidence Loader", "machinery_type_id": machinery_type["id"]},
    )
    assert asset.status_code == 201, asset.text
    with SessionLocal() as db:
        employee = Employee(
            company_id=company_id,
            employee_number=f"REPAIR-TEST-{uuid.uuid4().hex[:8].upper()}",
            first_name="Workshop", last_name="Mechanic",
        )
        reviewer = Employee(
            company_id=company_id,
            employee_number=f"REPAIR-VERIFY-{uuid.uuid4().hex[:8].upper()}",
            first_name="Workshop", last_name="Supervisor",
        )
        operator = Employee(
            company_id=company_id,
            employee_number=f"REPAIR-RECEIVE-{uuid.uuid4().hex[:8].upper()}",
            first_name="Equipment", last_name="Operator",
        )
        db.add_all([employee, reviewer, operator])
        db.commit()
        employee_id = str(employee.id)
        verifier_id = str(reviewer.id)
        operator_id = str(operator.id)
        db.add(MachineryMeterReading(
            company_id=company_id,
            machinery_asset_id=uuid.UUID(asset.json()["id"]),
            meter_type="hour_meter",
            reading_value=Decimal("1250.00"),
            unit="hours",
            reading_at=datetime.now(timezone.utc) + timedelta(minutes=2, seconds=30),
            source="manual",
            recorded_by_user_id=api_context["user_id"],
            notes="Baseline meter reading for repair close-out test.",
        ))
        db.commit()

    defect = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset.json()['id']}/defects",
        headers=headers,
        json={
            "reported_by_employee_id": operator_id,
            "reported_at": (datetime.now(timezone.utc) + timedelta(minutes=1)).isoformat(),
            "category": "hydraulic", "severity": "medium",
            "description": "Hydraulic hose leak requiring repair.",
        },
    )
    assert defect.status_code == 201, defect.text
    breakdown = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset.json()['id']}/breakdowns",
        headers=headers,
        json={
            "reported_by_employee_id": operator_id,
            "reported_at": (datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat(),
            "description": "Hydraulic failure requiring workshop repair.",
            "machine_stopped": True,
            "safety_concern": False,
        },
    )
    assert breakdown.status_code == 201, breakdown.text
    repair = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset.json()['id']}/repairs",
        headers=headers,
        json={
            "repair_code": f"REPAIR-TEST-{uuid.uuid4().hex[:8].upper()}",
            "defect_ids": [defect.json()["id"]],
            "breakdown_id": breakdown.json()["id"],
        },
    )
    assert repair.status_code == 201, repair.text
    repair_id = repair.json()["id"]
    base = f"/api/v1/companies/{company_id}/machinery/repairs/{repair_id}/transition"
    now = datetime.now(timezone.utc)

    for status_value, minute in (("assessed", 1), ("in_progress", 2)):
        response = client.post(
            base, headers=headers,
            json={"status": status_value, "recorded_by_employee_id": employee_id,
                  "recorded_at": (now + timedelta(minutes=minute)).isoformat(),
                  "notes": f"Repair {status_value}"},
        )
        assert response.status_code == 200, response.text

    assignment = client.post(
        f"/api/v1/companies/{company_id}/machinery/repairs/{repair_id}/assignments",
        headers=headers,
        json={"employee_id": employee_id, "assigned_at": (now + timedelta(minutes=2)).isoformat(),
              "role": "repair mechanic"},
    )
    assert assignment.status_code == 201, assignment.text
    labour_url = f"/api/v1/companies/{company_id}/machinery/repairs/{repair_id}/labour-entries"
    labour = client.post(labour_url, headers=headers, json={
        "employee_id": employee_id,
        "worked_at": (now + timedelta(minutes=2)).isoformat(),
        "minutes_spent": 1,
        "work_description": "Replaced hydraulic hose and tightened fittings.",
    })
    assert labour.status_code == 201, labour.text
    approval_url = f"{labour_url}/{labour.json()['id']}/approvals"

    completion = {
        "status": "completed",
        "recorded_by_employee_id": employee_id,
        "recorded_at": (now + timedelta(minutes=4)).isoformat(),
        "notes": "Repair work completed",
        "work_performed": "Replaced damaged hydraulic hose and checked connections",
        "readiness_outcome": "ready",
    }
    missing_meter = client.post(base, headers=headers, json={
        **completion,
        "test_results": "Hydraulic pressure test passed with no leaks.",
    })
    assert missing_meter.status_code == 409, missing_meter.text

    missing_review = client.post(
        base, headers=headers,
        json={**completion, "test_results": "Hydraulic pressure test passed with no leaks.",
              "final_meter_reading_value": "1251.00"},
    )
    assert missing_review.status_code == 409, missing_review.text

    rejected_review = client.post(approval_url, headers=headers, json={
        "approved_by_employee_id": verifier_id,
        "outcome": "rejected",
        "decided_at": (now + timedelta(minutes=3, seconds=10)).isoformat(),
        "notes": "The hose fitting needs another inspection.",
    })
    assert rejected_review.status_code == 201, rejected_review.text
    rejected_completion = client.post(
        base, headers=headers,
        json={**completion, "test_results": "Hydraulic pressure test passed with no leaks.",
              "final_meter_reading_value": "1251.00"},
    )
    assert rejected_completion.status_code == 409, rejected_completion.text

    approved_review = client.post(approval_url, headers=headers, json={
        "approved_by_employee_id": verifier_id,
        "outcome": "approved",
        "decided_at": (now + timedelta(minutes=3, seconds=20)).isoformat(),
        "notes": "Labour record and completed work checked.",
    })
    assert approved_review.status_code == 201, approved_review.text
    missing_tests = client.post(base, headers=headers, json={
        **completion, "final_meter_reading_value": "1251.00",
    })
    assert missing_tests.status_code == 422, missing_tests.text

    regressive_meter = client.post(base, headers=headers, json={
        **completion,
        "test_results": "Hydraulic pressure test passed with no leaks.",
        "final_meter_reading_value": "1249.99",
    })
    assert regressive_meter.status_code == 409, regressive_meter.text

    completed = client.post(
        base, headers=headers,
        json={**completion, "test_results": "Hydraulic pressure test passed with no leaks.",
              "final_meter_reading_value": "1251.00"},
    )
    assert completed.status_code == 200, completed.text
    assert completed.json()["status"] == "completed"
    assert completed.json()["test_results"] == "Hydraulic pressure test passed with no leaks."

    post_closeout_labour_review = client.post(approval_url, headers=headers, json={
        "approved_by_employee_id": verifier_id,
        "outcome": "approved",
        "decided_at": (now + timedelta(minutes=4, seconds=30)).isoformat(),
        "notes": "A completed repair must not accept further labour decisions.",
    })
    assert post_closeout_labour_review.status_code == 409, post_closeout_labour_review.text

    post_closeout_assignment = client.post(
        f"/api/v1/companies/{company_id}/machinery/repairs/{repair_id}/assignments",
        headers=headers,
        json={
            "employee_id": verifier_id,
            "assigned_at": (now + timedelta(minutes=4, seconds=40)).isoformat(),
            "role": "post-closeout test assignment",
        },
    )
    assert post_closeout_assignment.status_code == 409, post_closeout_assignment.text

    verification_url = (
        f"/api/v1/companies/{company_id}/machinery/repairs/{repair_id}/completion-verifications"
    )
    same_mechanic = client.post(
        verification_url, headers=headers,
        json={
            "verified_by_employee_id": employee_id,
            "verified_at": (now + timedelta(minutes=5)).isoformat(),
            "outcome": "approved",
            "notes": "The completing mechanic cannot independently verify this work.",
        },
    )
    assert same_mechanic.status_code == 409, same_mechanic.text

    verification = client.post(
        verification_url, headers=headers,
        json={
            "verified_by_employee_id": verifier_id,
            "verified_at": (now + timedelta(minutes=5)).isoformat(),
            "outcome": "approved",
            "notes": "Independent pressure test and visual inspection passed.",
        },
    )
    assert verification.status_code == 201, verification.text
    assert verification.json()["recorded_by_employee_id"] == verifier_id
    assert verification.json()["event_type"] == "readiness_decision"
    assert verification.json()["notes"].startswith("completion_verification_outcome=approved")

    return_url = base
    premature_return = client.post(return_url, headers=headers, json={
        "status": "returned_to_service", "recorded_by_employee_id": verifier_id,
        "recorded_at": (now + timedelta(minutes=5)).isoformat(),
        "notes": "Attempt before independent verification.",
    })
    assert premature_return.status_code == 409, premature_return.text

    rework = client.post(verification_url, headers=headers, json={
        "verified_by_employee_id": verifier_id,
        "verified_at": (now + timedelta(minutes=6)).isoformat(),
        "outcome": "rework_required", "notes": "Retighten the mounting bracket and retest.",
    })
    assert rework.status_code == 201, rework.text
    blocked_return = client.post(return_url, headers=headers, json={
        "status": "returned_to_service", "recorded_by_employee_id": verifier_id,
        "recorded_at": (now + timedelta(minutes=7)).isoformat(),
        "notes": "Latest verification requires rework.",
    })
    assert blocked_return.status_code == 409, blocked_return.text

    premature_rework = client.post(return_url, headers=headers, json={
        "status": "in_progress", "recorded_by_employee_id": employee_id,
        "recorded_at": (now + timedelta(minutes=6)).isoformat(),
        "notes": "Attempt to reopen before the rework decision.",
    })
    assert premature_rework.status_code == 409, premature_rework.text

    reopened = client.post(return_url, headers=headers, json={
        "status": "in_progress", "recorded_by_employee_id": employee_id,
        "recorded_at": (now + timedelta(minutes=8)).isoformat(),
        "notes": "Reopened for the independently identified corrective work.",
        "work_performed": "Retightened mounting bracket and repeated pressure test.",
    })
    assert reopened.status_code == 200, reopened.text
    assert reopened.json()["status"] == "in_progress"
    assert reopened.json()["completed_at"] is None
    assert reopened.json()["readiness_outcome"] is None
    assert reopened.json()["test_results"] is None

    second_labour = client.post(labour_url, headers=headers, json={
        "employee_id": employee_id,
        "worked_at": (now + timedelta(minutes=8)).isoformat(),
        "minutes_spent": 1,
        "work_description": "Retightened mounting bracket and repeated pressure test.",
    })
    assert second_labour.status_code == 201, second_labour.text
    second_approval = client.post(
        f"{labour_url}/{second_labour.json()['id']}/approvals",
        headers=headers,
        json={
            "approved_by_employee_id": verifier_id,
            "outcome": "approved",
            "decided_at": (now + timedelta(minutes=9, seconds=10)).isoformat(),
            "notes": "Corrective labour checked and accepted.",
        },
    )
    assert second_approval.status_code == 201, second_approval.text

    recommpletion = client.post(return_url, headers=headers, json={
        "status": "completed", "recorded_by_employee_id": employee_id,
        "recorded_at": (now + timedelta(minutes=10)).isoformat(),
        "notes": "Corrective work completed and retested.",
        "work_performed": "Retightened mounting bracket and repeated pressure test.",
        "readiness_outcome": "ready",
        "test_results": "Second pressure test passed with no leaks.",
        "final_meter_reading_value": "1252.00",
    })
    assert recommpletion.status_code == 200, recommpletion.text

    final_approval = client.post(verification_url, headers=headers, json={
        "verified_by_employee_id": verifier_id,
        "verified_at": (now + timedelta(minutes=11)).isoformat(),
        "outcome": "approved", "notes": "Corrective work checked; final functional test passed.",
    })
    assert final_approval.status_code == 201, final_approval.text
    missing_final_inspection = client.post(return_url, headers=headers, json={"status": "returned_to_service", "recorded_by_employee_id": verifier_id, "recorded_at": (now + timedelta(minutes=12)).isoformat(), "notes": "Attempt release without a post-repair inspection."})
    assert missing_final_inspection.status_code == 409, missing_final_inspection.text
    inspection_url = "/api/v1/companies/" + str(company_id) + "/machinery/assets/" + asset.json()["id"] + "/inspections"
    same_mechanic_inspection = client.post(inspection_url, headers=headers, json={"inspector_employee_id": employee_id, "inspection_type": "post_repair", "inspected_at": (now + timedelta(minutes=11, seconds=30)).isoformat(), "machine_condition": "good", "outcome": "ready", "summary": "Final inspection completed."})
    assert same_mechanic_inspection.status_code == 201, same_mechanic_inspection.text
    rejected_same_mechanic_release = client.post(return_url, headers=headers, json={"status": "returned_to_service", "recorded_by_employee_id": verifier_id, "recorded_at": (now + timedelta(minutes=12)).isoformat(), "notes": "Attempt release using the completing mechanic inspection."})
    assert rejected_same_mechanic_release.status_code == 409, rejected_same_mechanic_release.text
    final_inspection = client.post(inspection_url, headers=headers, json={"inspector_employee_id": operator_id, "inspection_type": "post_repair", "inspected_at": (now + timedelta(minutes=11, seconds=40)).isoformat(), "machine_condition": "good", "outcome": "ready", "summary": "Final independent inspection passed after corrective work."})
    assert final_inspection.status_code == 201, final_inspection.text
    returned = client.post(return_url, headers=headers, json={
        "status": "returned_to_service", "recorded_by_employee_id": verifier_id,
        "recorded_at": (now + timedelta(minutes=12)).isoformat(),
        "notes": "Independent approval recorded; machine released.",
    })
    assert returned.status_code == 200, returned.text
    assert returned.json()["status"] == "returned_to_service"

    handover_url = f"/api/v1/companies/{company_id}/machinery/repairs/{repair_id}/handover-acknowledgements"
    handover_payload = {
        "acknowledged_by_employee_id": operator_id,
        "acknowledged_at": (now + timedelta(minutes=13)).isoformat(),
        "notes": "Received machine after release; controls and operating condition explained.",
    }
    premature_handover = client.post(handover_url, headers=headers, json={
        **handover_payload,
        "acknowledged_at": (now + timedelta(minutes=12)).isoformat(),
    })
    assert premature_handover.status_code == 422, premature_handover.text
    repair_crew_handover = client.post(handover_url, headers=headers, json={
        **handover_payload,
        "acknowledged_by_employee_id": employee_id,
    })
    assert repair_crew_handover.status_code == 409, repair_crew_handover.text
    defect_url = f"/api/v1/companies/{company_id}/machinery/assets/{asset.json()['id']}/defects"
    before_handover_defects = client.get(defect_url, headers=headers)
    assert before_handover_defects.status_code == 200, before_handover_defects.text
    before_handover_defect = next(item for item in before_handover_defects.json() if item["id"] == defect.json()["id"])
    assert before_handover_defect["status"] == "in_repair"
    assert before_handover_defect["resolved_at"] is None
    breakdown_url = f"/api/v1/companies/{company_id}/machinery/assets/{asset.json()['id']}/breakdowns"
    before_handover_breakdowns = client.get(breakdown_url, headers=headers)
    assert before_handover_breakdowns.status_code == 200, before_handover_breakdowns.text
    before_handover_breakdown = next(
        item for item in before_handover_breakdowns.json()
        if item["id"] == breakdown.json()["id"]
    )
    assert before_handover_breakdown["status"] == "repair_created"
    assert before_handover_breakdown["resolved_at"] is None
    handover = client.post(handover_url, headers=headers, json=handover_payload)
    assert handover.status_code == 201, handover.text
    assert handover.json()["recorded_by_employee_id"] == operator_id
    after_handover_defects = client.get(defect_url, headers=headers)
    assert after_handover_defects.status_code == 200, after_handover_defects.text
    after_handover_defect = next(item for item in after_handover_defects.json() if item["id"] == defect.json()["id"])
    assert after_handover_defect["status"] == "resolved"
    assert datetime.fromisoformat(after_handover_defect["resolved_at"]) == datetime.fromisoformat(handover_payload["acknowledged_at"])
    after_handover_breakdowns = client.get(breakdown_url, headers=headers)
    assert after_handover_breakdowns.status_code == 200, after_handover_breakdowns.text
    after_handover_breakdown = next(
        item for item in after_handover_breakdowns.json()
        if item["id"] == breakdown.json()["id"]
    )
    assert after_handover_breakdown["status"] == "resolved"
    assert datetime.fromisoformat(after_handover_breakdown["resolved_at"]) == datetime.fromisoformat(
        handover_payload["acknowledged_at"]
    )
    breakdown_history = client.get(
        f"/api/v1/companies/{company_id}/machinery/breakdowns/{breakdown.json()['id']}/lifecycle-events",
        headers=headers,
    )
    assert breakdown_history.status_code == 200, breakdown_history.text
    assert [event["new_status"] for event in breakdown_history.json()] == [
        "reported", "repair_created", "resolved"
    ]
    assert breakdown_history.json()[-1]["recorded_by_employee_id"] == operator_id
    assert handover.json()["status_after"] == "returned_to_service"
    duplicate_handover = client.post(handover_url, headers=headers, json=handover_payload)
    assert duplicate_handover.status_code == 409, duplicate_handover.text
    progress = client.get(
        f"/api/v1/companies/{company_id}/machinery/repairs/{repair_id}/progress",
        headers=headers,
    )
    assert progress.status_code == 200, progress.text
    assert any(event["notes"].startswith("HANDOVER_ACKNOWLEDGED:") for event in progress.json())


def test_machinery_repair_cancellation_records_terminal_closeout_evidence(api_context):
    from datetime import datetime, timedelta, timezone
    from app.database import SessionLocal
    from app.models import Employee

    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    _, machinery_type = _create_machinery_category_and_type(api_context)
    asset = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets",
        headers=headers,
        json={
            "asset_code": f"CANCEL-TEST-{uuid.uuid4().hex[:8].upper()}",
            "name": "Cancellation Close-out Test Loader",
            "machinery_type_id": machinery_type["id"],
        },
    )
    assert asset.status_code == 201, asset.text

    with SessionLocal() as db:
        employee = Employee(
            company_id=company_id,
            employee_number=f"CANCEL-TEST-{uuid.uuid4().hex[:8].upper()}",
            first_name="Workshop",
            last_name="Coordinator",
        )
        db.add(employee)
        db.commit()
        employee_id = str(employee.id)

    repair = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset.json()['id']}/repairs",
        headers=headers,
        json={"repair_code": f"CANCEL-TEST-{uuid.uuid4().hex[:8].upper()}"},
    )
    assert repair.status_code == 201, repair.text
    repair_id = repair.json()["id"]
    transition_url = f"/api/v1/companies/{company_id}/machinery/repairs/{repair_id}/transition"
    now = datetime.now(timezone.utc)

    assignment = client.post(
        f"/api/v1/companies/{company_id}/machinery/repairs/{repair_id}/assignments",
        headers=headers,
        json={"employee_id": employee_id, "assigned_at": now.isoformat(), "role": "lead mechanic"},
    )
    assert assignment.status_code == 201, assignment.text

    competing_repair = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset.json()['id']}/repairs",
        headers=headers,
        json={"repair_code": f"CANCEL-OTHER-{uuid.uuid4().hex[:8].upper()}"},
    )
    assert competing_repair.status_code == 201, competing_repair.text
    overlapping = client.post(
        f"/api/v1/companies/{company_id}/machinery/repairs/{competing_repair.json()['id']}/assignments",
        headers=headers,
        json={"employee_id": employee_id, "assigned_at": now.isoformat(), "role": "second job"},
    )
    assert overlapping.status_code == 409, overlapping.text

    assessed = client.post(
        transition_url,
        headers=headers,
        json={
            "status": "assessed",
            "recorded_by_employee_id": employee_id,
            "recorded_at": (now + timedelta(minutes=1)).isoformat(),
            "notes": "Inspection completed; repair is not proceeding.",
        },
    )
    assert assessed.status_code == 200, assessed.text

    cancelled_at = now + timedelta(minutes=2)
    cancelled = client.post(
        transition_url,
        headers=headers,
        json={
            "status": "cancelled",
            "recorded_by_employee_id": employee_id,
            "recorded_at": cancelled_at.isoformat(),
            "notes": "Work order cancelled after duplicate report was confirmed.",
        },
    )
    assert cancelled.status_code == 200, cancelled.text
    assert cancelled.json()["status"] == "cancelled"
    assert datetime.fromisoformat(cancelled.json()["cancelled_at"].replace("Z", "+00:00")) == cancelled_at
    assert cancelled.json()["cancelled_by_employee_id"] == employee_id
    assignments = client.get(
        f"/api/v1/companies/{company_id}/machinery/repairs/{repair_id}/assignments",
        headers=headers,
    )
    assert assignments.status_code == 200, assignments.text
    assert assignments.json()[0]["unassigned_at"] == cancelled_at.isoformat().replace("+00:00", "Z") or datetime.fromisoformat(assignments.json()[0]["unassigned_at"].replace("Z", "+00:00")) == cancelled_at

    history = client.get(
        f"/api/v1/companies/{company_id}/machinery/repairs/{repair_id}/assignment-events",
        headers=headers,
    )
    assert history.status_code == 200, history.text
    assert [event["event_type"] for event in history.json()] == ["assigned", "unassigned"]
    assert all(event["assignment_id"] == assignment.json()["id"] for event in history.json())
    assert all(event["recorded_by_user_id"] == api_context["user_id"] for event in history.json())
    assert datetime.fromisoformat(history.json()[1]["recorded_at"].replace("Z", "+00:00")) == cancelled_at

    from sqlalchemy import text
    from sqlalchemy.exc import DBAPIError
    with SessionLocal() as db:
        with pytest.raises(DBAPIError, match="Machinery repair assignment events are append-only"):
            db.execute(text(
                "UPDATE machinery_repair_assignment_events SET notes = 'Tampered' WHERE id = :id"
            ), {"id": history.json()[0]["id"]})
        db.rollback()
        with pytest.raises(DBAPIError, match="Machinery repair assignment events are append-only"):
            db.execute(text(
                "DELETE FROM machinery_repair_assignment_events WHERE id = :id"
            ), {"id": history.json()[0]["id"]})
        db.rollback()

    reopened = client.post(
        transition_url,
        headers=headers,
        json={
            "status": "assessed",
            "recorded_by_employee_id": employee_id,
            "recorded_at": (now + timedelta(minutes=3)).isoformat(),
            "notes": "A cancelled work order cannot be reopened.",
        },
    )
    assert reopened.status_code == 409, reopened.text


def test_machinery_defect_cannot_close_while_linked_repair_is_active(api_context):
    from datetime import datetime, timedelta, timezone
    from app.database import SessionLocal
    from app.models import Employee

    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    _, machinery_type = _create_machinery_category_and_type(api_context)
    asset = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets",
        headers=headers,
        json={"asset_code": f"DEFECT-CLOSE-{uuid.uuid4().hex[:8].upper()}",
              "name": "Defect Close-out Guard Loader",
              "machinery_type_id": machinery_type["id"]},
    )
    assert asset.status_code == 201, asset.text

    with SessionLocal() as db:
        employee = Employee(
            company_id=company_id,
            employee_number=f"DCG-{uuid.uuid4().hex[:8].upper()}",
            first_name="Workshop",
            last_name="Supervisor",
        )
        db.add(employee)
        db.commit()
        employee_id = str(employee.id)

    now = datetime.now(timezone.utc)
    defect = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset.json()['id']}/defects",
        headers=headers,
        json={"reported_by_employee_id": employee_id, "reported_at": now.isoformat(),
              "category": "mechanical", "severity": "medium",
              "description": "Hydraulic hose leak requires workshop attention."},
    )
    assert defect.status_code == 201, defect.text

    repair = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset.json()['id']}/repairs",
        headers=headers,
        json={"repair_code": f"DEFECT-CLOSE-{uuid.uuid4().hex[:8].upper()}",
              "defect_ids": [defect.json()["id"]]},
    )
    assert repair.status_code == 201, repair.text

    transition_url = (
        f"/api/v1/companies/{company_id}/machinery/defects/{defect.json()['id']}/transition"
    )
    accepted = client.post(transition_url, headers=headers, json={
        "status": "accepted_risk", "recorded_by_employee_id": employee_id,
        "recorded_at": (now + timedelta(minutes=1)).isoformat(),
        "notes": "Risk formally accepted pending workshop disposition.",
    })
    assert accepted.status_code == 200, accepted.text

    close_attempt = client.post(transition_url, headers=headers, json={
        "status": "closed", "recorded_by_employee_id": employee_id,
        "recorded_at": (now + timedelta(minutes=2)).isoformat(),
        "notes": "Attempt to close while the linked repair remains active.",
    })
    assert close_attempt.status_code == 409, close_attempt.text

    still_accepted = client.get(
        f"/api/v1/companies/{company_id}/machinery/assets/{asset.json()['id']}/defects",
        headers=headers,
    )
    assert still_accepted.status_code == 200, still_accepted.text
    assert next(item for item in still_accepted.json()
                if item["id"] == defect.json()["id"])["status"] == "accepted_risk"


def test_safety_related_accepted_risk_defect_cannot_close_after_restriction_expires(api_context):
    from datetime import datetime, timedelta, timezone
    from app.database import SessionLocal
    from app.models import Employee, MachineryCategory, MachineryType, MachineryAsset, SafetyHazard, SafetyStopWorkAction, SafetyStopWorkTarget, SafetyOperationalRestriction, SafetyRestrictionTarget

    company_id = uuid.UUID(api_context["company"]["id"])
    user_id = uuid.UUID(api_context["user_id"])
    headers = api_context["headers"]
    now = datetime.now(timezone.utc)
    with SessionLocal() as db:
        suffix = uuid.uuid4().hex[:8].upper()
        employee = Employee(company_id=company_id, employee_number=f"RISK-{suffix}", first_name="Safety", last_name="Officer")
        category = MachineryCategory(company_id=company_id, code=f"RISK-{suffix}", name="Risk closeout category", created_by_user_id=user_id)
        db.add_all([employee, category])
        db.flush()
        machinery_type = MachineryType(company_id=company_id, category_id=category.id, code=f"RISK-TYPE-{suffix}", name="Risk closeout machine", created_by_user_id=user_id)
        db.add(machinery_type)
        db.flush()
        asset = MachineryAsset(company_id=company_id, asset_code=f"RISK-ASSET-{suffix}", name="Restricted risk closeout machine", machinery_type_id=machinery_type.id, created_by_user_id=user_id)
        db.add(asset)
        db.flush()
        hazard = SafetyHazard(company_id=company_id, hazard_code=f"RISK-HAZ-{suffix}", reported_at=now, reported_by_employee_id=employee.id, machinery_asset_id=asset.id, category="company_specific_machine_hazard", severity="high", status="immediate_action", description="Machine remains subject to a documented safety risk.", immediate_action="Keep machine restricted.", created_by_user_id=user_id)
        db.add(hazard)
        db.flush()
        stop = SafetyStopWorkAction(company_id=company_id, action_code=f"RISK-STOP-{suffix}", hazard_id=hazard.id, stopped_by_employee_id=employee.id, stopped_at=now, scope_type="machine", reason="Safety risk remains unresolved.", protective_measures="Machine isolated.", status="active", created_by_user_id=user_id)
        db.add(stop)
        db.flush()
        db.add(SafetyStopWorkTarget(company_id=company_id, stop_work_action_id=stop.id, target_type="machine", machinery_asset_id=asset.id))
        restriction = SafetyOperationalRestriction(company_id=company_id, restriction_code=f"RISK-REST-{suffix}", hazard_id=hazard.id, stop_work_action_id=stop.id, restriction_type="machinery_prohibited", severity="high", status="active", management_approval_required=False, reason="Do not operate until the safety risk is reassessed.", controls="Keep machine isolated.", imposed_at=now, expires_at=now + timedelta(minutes=1), imposed_by_employee_id=employee.id, created_by_user_id=user_id)
        db.add(restriction)
        db.flush()
        db.add(SafetyRestrictionTarget(company_id=company_id, restriction_id=restriction.id, target_type="machine", machinery_asset_id=asset.id))
        db.commit()
        asset_id, employee_id = str(asset.id), str(employee.id)

    defect = client.post(f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/defects", headers=headers, json={"reported_by_employee_id": employee_id, "reported_at": now.isoformat(), "category": "safety", "severity": "high", "safety_related": True, "operation_restricted": True, "description": "Safety guard is damaged and requires isolation.", "immediate_action": "Machine isolated pending formal risk control."})
    assert defect.status_code == 201, defect.text
    url = f"/api/v1/companies/{company_id}/machinery/defects/{defect.json()['id']}/transition"
    missing_rationale = client.post(url, headers=headers, json={"status": "accepted_risk", "recorded_by_employee_id": employee_id, "recorded_at": (now + timedelta(seconds=5)).isoformat(), "notes": "   "})
    assert missing_rationale.status_code == 422, missing_rationale.text
    unchanged = client.get(f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/defects", headers=headers)
    assert unchanged.status_code == 200, unchanged.text
    assert next(item for item in unchanged.json() if item["id"] == defect.json()["id"])["status"] == "open"

    accepted = client.post(url, headers=headers, json={"status": "accepted_risk", "recorded_by_employee_id": employee_id, "recorded_at": (now + timedelta(seconds=10)).isoformat(), "notes": "Risk accepted while the formal restriction remains in force, with the machine isolated pending reassessment."})
    assert accepted.status_code == 200, accepted.text
    assert accepted.json()["status"] == "accepted_risk"
    closed = client.post(url, headers=headers, json={"status": "closed", "recorded_by_employee_id": employee_id, "recorded_at": (now + timedelta(minutes=2)).isoformat(), "notes": "Attempted closure after restriction expiry."})
    assert closed.status_code == 409, closed.text



def test_new_meter_reading_validates_against_corrected_effective_values(api_context):
    from datetime import datetime, timedelta, timezone

    company_id = api_context["company"]["id"]
    headers = api_context["headers"]
    _, machinery_type = _create_machinery_category_and_type(api_context)
    asset = client.post(
        f"/api/v1/companies/{company_id}/machinery/assets",
        headers=headers,
        json={"asset_code": "METER-EFFECTIVE-ENTRY-01",
              "name": "Effective Meter Entry Excavator",
              "machinery_type_id": machinery_type["id"]},
    )
    assert asset.status_code == 201, asset.text
    asset_id = asset.json()["id"]
    base_url = f"/api/v1/companies/{company_id}/machinery/assets/{asset_id}/meter-readings"
    first_at = datetime.now(timezone.utc) - timedelta(hours=2)
    second_at = first_at + timedelta(hours=2)

    first = client.post(
        base_url, headers=headers,
        json={"meter_type": "hour_meter", "reading_value": "100", "unit": "hours",
              "reading_at": first_at.isoformat(), "source": "manual"},
    )
    second = client.post(
        base_url, headers=headers,
        json={"meter_type": "hour_meter", "reading_value": "120", "unit": "hours",
              "reading_at": second_at.isoformat(), "source": "manual"},
    )
    assert first.status_code == 201, first.text
    assert second.status_code == 201, second.text

    correction = client.post(
        f"{base_url}/{first.json()['id']}/correction",
        headers=headers,
        json={"action": "corrected", "corrected_value": "90",
              "reason": "Verified against the original meter photograph"},
    )
    assert correction.status_code == 201, correction.text

    middle = client.post(
        base_url, headers=headers,
        json={"meter_type": "hour_meter", "reading_value": "95", "unit": "hours",
              "reading_at": (first_at + timedelta(hours=1)).isoformat(),
              "source": "service_report"},
    )
    assert middle.status_code == 201, (
        "New readings must be checked against the corrected effective value, "
        f"not the immutable original value: {middle.text}"
    )

    invalid = client.post(
        base_url, headers=headers,
        json={"meter_type": "hour_meter", "reading_value": "85", "unit": "hours",
              "reading_at": (first_at + timedelta(minutes=30)).isoformat(),
              "source": "manual"},
    )
    assert invalid.status_code == 422

