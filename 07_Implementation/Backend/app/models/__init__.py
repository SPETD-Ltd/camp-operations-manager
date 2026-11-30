from app.models.overtime import OvertimeRecord, OvertimeReviewEvent
from app.models.reference_data import (
    ReferenceDataCategory, ReferenceDataItem, ReferenceDataItemVersion,
)
from app.models.documents import (
    Document, DocumentVersion, DocumentStorageLocation,
    DocumentStorageCopy, DocumentAttachment,
)
from app.models.inventory import (
    InventoryItem, InventoryLocation, InventoryStockTransaction,
    InventoryStockTransactionLine, InventoryStockCount, InventoryStockCountLine,
    InventoryGoodsReceipt, InventoryGoodsReceiptLine,
    InventoryStockRequest, InventoryStockRequestLine, InventoryReorderThreshold,
    InventoryStockReservation, InventoryReorderAlert, InventoryReorderAlertEvent,
    InventoryStockIssue, InventoryStockReturn, InventoryStockReturnLine,
)
from app.models.safety import (
    SafetyHazard, SafetyStopWorkAction, SafetyStopWorkTarget,
    SafetyOperationalRestriction, SafetyRestrictionTarget,
)
from app.models.machinery import (
    MachineryCategory, MachineryType, MachineryTypeAuthorisationRequirement,
    MachineryAsset, MachineryLifecycleEvent, MachineryOwnershipPeriod, MachineryLocationEvent,
    MachineryOperationalStatusEvent, MachineryProjectAssignment,
    MachineryOperatorAssignment, MachineryMeterReading,
    MachineryMaintenancePlan, MachineryMaintenanceEvent,
    MachineryInspection, MachineryBreakdown, MachineryDefect, MachineryRepair,
    MachineryRepairDefect, MachineryRepairAssignment, MachineryRepairProgressEvent,
)
from app.models.project_team import ProjectTeamAppointment
from app.models.project_handover import ProjectTeamHandover
from app.models.project_priority import ProjectPriorityHistory
from app.models.project_decision import ProjectManagementDecision
from app.models.operational_plans import OperationalPlan, OperationalPlanRevision
from app.models.operational_work import OperationalWorkStage, OperationalActivity, OperationalMilestone
from app.models.operational_tasks import OperationalTask, OperationalTaskStatusHistory, OperationalTaskAssignmentHistory
from app.models.operational_task_collaboration import OperationalTaskContributor, OperationalTaskDependency
from app.models.operational_task_reporting import OperationalTaskProgressUpdate, OperationalTaskCompletionReport
from app.models.competency import (
    CompetencyDefinition,
    AuthorisationDefinition,
    OperationalTaskWorkforceRequirement,
    EmployeeCompetencyAssessment,
    EmployeeOperationalAuthorisation,
    EmployeeAuthorisationEvent,
)
from app.models.employee_qualification import EmployeeQualification, EmployeeQualificationEvent
from app.models.employee_experience import EmployeeExperienceRecord, EmployeeExperienceEvent
from app.models.training import (
    TrainingProgram, TrainingSession, TrainingParticipation,
    TrainingSessionAttendance, SupervisedWorkRecord,
    TrainingProgramEvent, TrainingParticipationEvent,
)
from app.models.project_lifecycle import ProjectStatusHistory
from app.models.project_locations import ProjectLocation, ProjectLocationAssignment
from app.models.project_relationships import ProjectSiteAssignment, ProjectDepartmentAssignment
from app.models.attendance import AttendanceRecord, AttendanceReviewEvent, AttendanceWorkEntry
from app.models.compensation import (
    CompanyPayrollSettings,
    EmployeePayRate,
    PositionPayRate,
)
from app.models.core import (
    Company,
    Department,
    Employee,
    EmploymentAssignment,
    Position,
    Project,
    Site,
)
from app.models.audit import AuditLog
from app.models.auth import (
    AuthSession,
    CompanyMembership,
    LoginRateLimit,
    MembershipRole,
    Permission,
    Role,
    RolePermission,
    User,
)
from app.models.sync import (
    SyncAuthAuditThrottle,
    SyncChange,
    SyncDevice,
    SyncCompanySequence,
    SyncEntityRevision,
    SyncOutboxEvent,
    SyncConflict,
)

__all__ = [
    "Document",
    "DocumentVersion",
    "DocumentStorageLocation",
    "DocumentStorageCopy",
    "DocumentAttachment",
    "MachineryCategory",
    "MachineryType",
    "MachineryTypeAuthorisationRequirement",
    "MachineryAsset",
    "MachineryLifecycleEvent",
    "MachineryOwnershipPeriod",
    "MachineryLocationEvent",
    "MachineryOperationalStatusEvent",
    "MachineryProjectAssignment",
    "MachineryOperatorAssignment",
    "MachineryMeterReading",
    "MachineryMaintenancePlan",
    "MachineryMaintenanceEvent",
    "MachineryInspection",
    "MachineryBreakdown",
    "MachineryDefect",
    "MachineryRepair",
    "MachineryRepairDefect",
    "MachineryRepairAssignment",
    "MachineryRepairProgressEvent",
    "SafetyHazard",
    "SafetyStopWorkAction",
    "SafetyStopWorkTarget",
    "SafetyOperationalRestriction",
    "SafetyRestrictionTarget",
    "InventoryItem",
    "InventoryLocation",
    "InventoryStockTransaction",
    "InventoryStockTransactionLine",
    "InventoryStockCount",
    "InventoryStockCountLine",
    "InventoryGoodsReceipt",
    "InventoryGoodsReceiptLine",
    "InventoryStockRequest",
    "InventoryStockRequestLine",
    "InventoryReorderThreshold",
    "InventoryStockReservation",
    "InventoryReorderAlert",
    "InventoryReorderAlertEvent",
    "InventoryStockIssue", "InventoryStockReturn", "InventoryStockReturnLine",
    "ReferenceDataCategory",
    "ReferenceDataItem",
    "ReferenceDataItemVersion",
    "AttendanceRecord",
    "AttendanceReviewEvent",
    "AttendanceWorkEntry",
    "OvertimeRecord",
    "OvertimeReviewEvent",
    "ProjectTeamAppointment",
    "ProjectTeamHandover",
    "ProjectPriorityHistory",
    "ProjectManagementDecision",
    "OperationalPlan",
    "OperationalPlanRevision",
    "OperationalWorkStage",
    "OperationalActivity",
    "OperationalMilestone",
    "OperationalTask",
    "OperationalTaskStatusHistory",
    "OperationalTaskAssignmentHistory",
    "OperationalTaskContributor",
    "OperationalTaskDependency",
    "OperationalTaskProgressUpdate",
    "OperationalTaskCompletionReport",
    "CompetencyDefinition",
    "AuthorisationDefinition",
    "OperationalTaskWorkforceRequirement",
    "EmployeeCompetencyAssessment",
    "EmployeeOperationalAuthorisation",
    "EmployeeAuthorisationEvent",
    "EmployeeQualification",
    "EmployeeQualificationEvent",
    "EmployeeExperienceRecord",
    "EmployeeExperienceEvent",
    "TrainingProgram",
    "TrainingSession",
    "TrainingParticipation",
    "TrainingSessionAttendance",
    "SupervisedWorkRecord",
    "TrainingProgramEvent",
    "TrainingParticipationEvent",
    "ProjectStatusHistory",
    "ProjectLocation",
    "ProjectLocationAssignment",
    "ProjectSiteAssignment",
    "ProjectDepartmentAssignment",
    "CompanyPayrollSettings",
    "PositionPayRate",
    "EmployeePayRate",
    "Company",
    "Site",
    "Department",
    "Project",
    "Position",
    "Employee",
    "EmploymentAssignment",
    "User",
    "CompanyMembership",
    "Role",
    "Permission",
    "RolePermission",
    "MembershipRole",
    "AuthSession",
    "LoginRateLimit",
    "AuditLog",
    "SyncAuthAuditThrottle",
    "SyncDevice",
    "SyncChange",
    "SyncCompanySequence",
    "SyncEntityRevision",
    "SyncOutboxEvent",
    "SyncConflict",
]
