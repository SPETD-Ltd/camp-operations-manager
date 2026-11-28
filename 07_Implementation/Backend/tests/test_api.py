import uuid
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, select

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
    MembershipRole,
    Permission,
    Role,
    RolePermission,
    SyncChange,
    SyncDevice,
    Site,
    Department,
    Project,
    Position,
    User,
)
from app.security import hash_password
from app.services.pay_rates import (
    PayRateNotFoundError,
    resolve_pay_rate,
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
        "employees.read",
        "employees.create",
        "employees.update",
        "employees.deactivate",
        "employees.activate",
        "assignments.read", "assignments.manage",
        "attendance.read", "attendance.manage", "attendance.review",
        "overtime.read", "overtime.manage", "overtime.review",
        "sites.read", "sites.manage",
        "departments.read", "departments.manage",
        "projects.read", "projects.manage",
        "positions.read", "positions.manage",
        "users.read",
        "users.manage",
        "roles.read",
        "roles.manage",
        "audit.read",
        "sync.connect",
        "sync.manage",
    ]
    with SessionLocal() as db:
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
        db.execute(delete(AttendanceReviewEvent).where(AttendanceReviewEvent.company_id == company_id))
        db.execute(delete(OvertimeReviewEvent).where(OvertimeReviewEvent.company_id == company_id))
        db.execute(delete(OvertimeRecord).where(OvertimeRecord.company_id == company_id))
        db.execute(delete(AttendanceRecord).where(AttendanceRecord.company_id == company_id))
        db.execute(
            delete(EmploymentAssignment).where(
                EmploymentAssignment.company_id == company_id
            )
        )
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
        db.commit()
    return api_context


def test_payroll_settings_defaults_update_and_audit(payroll_api_context):
    company_id = payroll_api_context["company"]["id"]
    headers = payroll_api_context["headers"]
    base = f"/api/v1/companies/{company_id}/payroll-settings"

    default = client.get(base, headers=headers)
    assert default.status_code == 200, default.text
    assert default.json()["currency_code"] == "SBD"
    assert default.json()["rain_day_hourly_rate"] == "7.50"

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

    with SessionLocal() as db:
        events = db.scalars(
            select(AuditLog.action).where(
                AuditLog.company_id == uuid.UUID(company_id),
                AuditLog.entity_type == "company_payroll_settings",
            )
        ).all()

    assert "payroll_settings.created" in events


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


@pytest.mark.parametrize(
    "permission_code,operation",
    [
        ("attendance.manage", "create"),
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

    if operation == "create":
        response = client.post(
            base,
            headers=api_context["headers"],
            json=_attendance_payload(records),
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
    assert reapproved.json()["revision"] == 2

    reconciled = client.post(
        reconcile_url,
        headers=api_context["headers"],
        json={"reason": "Verified allocation against approved attendance revision 2"},
    )
    assert reconciled.status_code == 200, reconciled.text
    assert reconciled.json()["attendance_reconciliation_required"] is False
    assert reconciled.json()["attendance_revision"] == 2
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
