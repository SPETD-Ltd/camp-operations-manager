import uuid
from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace

from fastapi import HTTPException

import pytest
from sqlalchemy import delete, func, select, text, update
from sqlalchemy.exc import IntegrityError, ProgrammingError

from app.database import SessionLocal
from app.services.sync_delivery import build_sync_entity_scope_statement, resolve_sync_entity
from app.authorization import (
    get_authorized_company_ids,
    get_authorized_employee_statement,
    require_company_permission,
    require_employee_permission,
)
from app.models import (
    Company,
    CompanyMembership,
    Department,
    Employee,
    EmploymentAssignment,
    MembershipRole,
    Permission,
    Position,
    Project,
    OperationalTask,
    Role,
    RolePermission,
    Site,
    User,
)


@pytest.fixture
def isolation_context():
    """Create two isolated companies with separate roles and memberships."""

    suffix = uuid.uuid4().hex[:12]

    company_a = Company(
        code=f"ISO-A-{suffix.upper()}",
        name="Isolation Test Company A",
    )
    company_b = Company(
        code=f"ISO-B-{suffix.upper()}",
        name="Isolation Test Company B",
    )

    user = User(
        username=f"isolation_{suffix}",
        email=f"isolation_{suffix}@example.invalid",
        password_hash="test-only-not-used",
        is_active=True,
    )

    with SessionLocal() as db:
        db.add_all([company_a, company_b])
        db.flush()

        db.add(user)
        db.flush()

        role_a = Role(
            company_id=company_a.id,
            code=f"role_a_{suffix}",
            name="Company A Test Role",
        )
        role_b = Role(
            company_id=company_b.id,
            code=f"role_b_{suffix}",
            name="Company B Test Role",
        )
        db.add_all([role_a, role_b])
        db.flush()

        membership_a = CompanyMembership(
            user_id=user.id,
            company_id=company_a.id,
            is_active=True,
        )
        membership_b = CompanyMembership(
            user_id=user.id,
            company_id=company_b.id,
            is_active=True,
        )
        db.add_all([membership_a, membership_b])
        db.flush()

        # Establish one valid assignment for the ownership protection tests.
        db.add(
            MembershipRole(
                membership_id=membership_a.id,
                company_id=company_a.id,
                role_id=role_a.id,
                scope_type="company",
            )
        )
        db.commit()

        ids = {
            "company_a": company_a.id,
            "company_b": company_b.id,
            "user": user.id,
            "role_a": role_a.id,
            "role_b": role_b.id,
            "membership_a": membership_a.id,
            "membership_b": membership_b.id,
        }

    yield ids

    with SessionLocal() as db:
        db.execute(
            delete(MembershipRole).where(
                MembershipRole.membership_id.in_(
                    [ids["membership_a"], ids["membership_b"]]
                )
            )
        )
        db.execute(
            delete(CompanyMembership).where(
                CompanyMembership.id.in_(
                    [ids["membership_a"], ids["membership_b"]]
                )
            )
        )
        db.execute(
            delete(Role).where(
                Role.id.in_([ids["role_a"], ids["role_b"]])
            )
        )
        db.execute(delete(User).where(User.id == ids["user"]))
        db.execute(
            delete(Company).where(
                Company.id.in_([ids["company_a"], ids["company_b"]])
            )
        )
        db.commit()


def test_membership_cannot_receive_another_company_role(isolation_context):
    ids = isolation_context

    with SessionLocal() as db:
        db.add(
            MembershipRole(
                membership_id=ids["membership_b"],
                company_id=ids["company_b"],
                role_id=ids["role_a"],
                scope_type="company",
            )
        )

        with pytest.raises(ProgrammingError):
            db.flush()

        db.rollback()


def test_assigned_role_cannot_change_company(isolation_context):
    ids = isolation_context

    with SessionLocal() as db:
        statement = (
            update(Role)
            .where(Role.id == ids["role_a"])
            .values(company_id=ids["company_b"])
        )

        with pytest.raises(ProgrammingError):
            db.execute(statement)

        db.rollback()


def test_assigned_membership_cannot_change_company(isolation_context):
    ids = isolation_context

    with SessionLocal() as db:
        statement = (
            update(CompanyMembership)
            .where(CompanyMembership.id == ids["membership_a"])
            .values(company_id=ids["company_b"])
        )

        with pytest.raises(ProgrammingError):
            db.execute(statement)

        db.rollback()



def test_same_role_code_is_allowed_in_different_companies(isolation_context):
    ids = isolation_context

    with SessionLocal() as db:
        original = db.get(Role, ids["role_a"])
        shared_code = original.code

        db.add(
            Role(
                company_id=ids["company_b"],
                code=shared_code,
                name="Same Code, Different Company",
                is_system_role=False,
            )
        )

        db.flush()
        db.rollback()


def test_duplicate_role_code_is_rejected_within_company(isolation_context):
    ids = isolation_context

    with SessionLocal() as db:
        original = db.get(Role, ids["role_a"])

        db.add(
            Role(
                company_id=ids["company_a"],
                code=original.code,
                name="Duplicate Company Role",
                is_system_role=False,
            )
        )

        with pytest.raises(IntegrityError):
            db.flush()

        db.rollback()


def test_duplicate_system_template_code_is_rejected():
    shared_code = f"system_test_{uuid.uuid4().hex[:12]}"

    with SessionLocal() as db:
        db.add_all([
            Role(
                company_id=None,
                code=shared_code,
                name="System Template One",
                is_system_role=True,
            ),
            Role(
                company_id=None,
                code=shared_code,
                name="System Template Two",
                is_system_role=True,
            ),
        ])

        with pytest.raises(IntegrityError):
            db.flush()

        db.rollback()


@pytest.fixture
def company_boundary_context():
    """Create two companies with independent operational records."""

    suffix = uuid.uuid4().hex[:12]

    with SessionLocal() as db:
        company_a = Company(
            code=f"BOUND-A-{suffix.upper()}",
            name="Boundary Test Company A",
        )
        company_b = Company(
            code=f"BOUND-B-{suffix.upper()}",
            name="Boundary Test Company B",
        )
        db.add_all([company_a, company_b])
        db.flush()

        user = User(
            username=f"boundary_{suffix}",
            email=f"boundary_{suffix}@example.invalid",
            password_hash="test-only-not-used",
            is_active=True,
        )
        db.add(user)
        db.flush()

        role_a = Role(
            company_id=company_a.id,
            code=f"boundary_role_{suffix}",
            name="Boundary Test Role",
        )
        membership_a = CompanyMembership(
            user_id=user.id,
            company_id=company_a.id,
            is_active=True,
        )

        site_a = Site(
            company_id=company_a.id,
            code=f"SA-{suffix}",
            name="Company A Site",
        )
        site_b = Site(
            company_id=company_b.id,
            code=f"SB-{suffix}",
            name="Company B Site",
        )

        department_a = Department(
            company_id=company_a.id,
            code=f"DA-{suffix}",
            name="Company A Department",
        )
        department_b = Department(
            company_id=company_b.id,
            code=f"DB-{suffix}",
            name="Company B Department",
        )

        project_a = Project(
            company_id=company_a.id,
            code=f"PA-{suffix}",
            name="Company A Project",
        )
        project_b = Project(
            company_id=company_b.id,
            code=f"PB-{suffix}",
            name="Company B Project",
        )

        position_a = Position(
            company_id=company_a.id,
            code=f"POSA-{suffix}",
            name="Company A Position",
        )
        position_b = Position(
            company_id=company_b.id,
            code=f"POSB-{suffix}",
            name="Company B Position",
        )

        employee_a = Employee(
            company_id=company_a.id,
            employee_number=f"EA-{suffix}",
            first_name="Test",
            last_name="Employee A",
        )
        employee_b = Employee(
            company_id=company_b.id,
            employee_number=f"EB-{suffix}",
            first_name="Test",
            last_name="Employee B",
        )

        db.add_all([
            role_a,
            membership_a,
            site_a,
            site_b,
            department_a,
            department_b,
            project_a,
            project_b,
            position_a,
            position_b,
            employee_a,
            employee_b,
        ])
        db.commit()

        ids = {
            "company_a": company_a.id,
            "company_b": company_b.id,
            "user": user.id,
            "role_a": role_a.id,
            "membership_a": membership_a.id,
            "site_a": site_a.id,
            "site_b": site_b.id,
            "department_a": department_a.id,
            "department_b": department_b.id,
            "project_a": project_a.id,
            "project_b": project_b.id,
            "position_a": position_a.id,
            "position_b": position_b.id,
            "employee_a": employee_a.id,
            "employee_b": employee_b.id,
        }

    yield ids

    with SessionLocal() as db:
        db.execute(delete(MembershipRole).where(
            MembershipRole.membership_id == ids["membership_a"]
        ))
        db.execute(delete(EmploymentAssignment).where(
            EmploymentAssignment.company_id == ids["company_a"]
        ))
        db.execute(delete(Employee).where(
            Employee.id.in_([ids["employee_a"], ids["employee_b"]])
        ))
        db.execute(delete(Position).where(
            Position.id.in_([ids["position_a"], ids["position_b"]])
        ))
        # Project creation records append-only status history. Remove only
        # this fixture's history while bypassing its guard for test cleanup.
        db.execute(text("ALTER TABLE project_status_history DISABLE TRIGGER USER"))
        db.execute(text("ALTER TABLE project_priority_history DISABLE TRIGGER USER"))
        db.execute(
            text(
                "DELETE FROM project_status_history "
                "WHERE project_id IN (:project_a, :project_b)"
            ),
            {
                "project_a": ids["project_a"],
                "project_b": ids["project_b"],
            },
        )
        # Keep the append-only guard disabled through the parent delete as
        # PostgreSQL may invoke the child-table trigger during FK cascades.
        db.execute(
            text(
                "DELETE FROM project_priority_history "
                "WHERE project_id IN (:project_a, :project_b)"
            ),
            {
                "project_a": ids["project_a"],
                "project_b": ids["project_b"],
            },
        )
        db.execute(delete(Project).where(
            Project.id.in_([ids["project_a"], ids["project_b"]])
        ))
        db.execute(text("ALTER TABLE project_status_history ENABLE TRIGGER USER"))
        db.execute(text("ALTER TABLE project_priority_history ENABLE TRIGGER USER"))
        db.execute(delete(Department).where(
            Department.id.in_([
                ids["department_a"], ids["department_b"]
            ])
        ))
        db.execute(delete(Site).where(
            Site.id.in_([ids["site_a"], ids["site_b"]])
        ))
        db.execute(delete(CompanyMembership).where(
            CompanyMembership.id == ids["membership_a"]
        ))
        db.execute(delete(Role).where(Role.id == ids["role_a"]))
        db.execute(delete(User).where(User.id == ids["user"]))
        db.execute(delete(Company).where(
            Company.id.in_([ids["company_a"], ids["company_b"]])
        ))
        db.commit()


@pytest.mark.parametrize(
    ("scope_type", "target_field", "foreign_target"),
    [
        ("site", "site_id", "site_b"),
        ("department", "department_id", "department_b"),
        ("project", "project_id", "project_b"),
    ],
)
def test_role_scope_cannot_reference_another_company(
    company_boundary_context,
    scope_type,
    target_field,
    foreign_target,
):
    ids = company_boundary_context

    with SessionLocal() as db:
        values = {
            "membership_id": ids["membership_a"],
            "company_id": ids["company_a"],
            "role_id": ids["role_a"],
            "scope_type": scope_type,
        }
        values[target_field] = ids[foreign_target]

        db.add(MembershipRole(**values))

        with pytest.raises(IntegrityError):
            db.flush()

        db.rollback()


@pytest.mark.parametrize(
    ("target_field", "foreign_target"),
    [
        ("employee_id", "employee_b"),
        ("site_id", "site_b"),
        ("department_id", "department_b"),
        ("project_id", "project_b"),
        ("position_id", "position_b"),
    ],
)
def test_employment_assignment_cannot_reference_another_company(
    company_boundary_context,
    target_field,
    foreign_target,
):
    ids = company_boundary_context

    with SessionLocal() as db:
        values = {
            "company_id": ids["company_a"],
            "employee_id": ids["employee_a"],
            "site_id": ids["site_a"],
            "position_id": ids["position_a"],
            "start_date": date.today(),
        }
        values[target_field] = ids[foreign_target]

        db.add(EmploymentAssignment(**values))

        with pytest.raises(IntegrityError):
            db.flush()

        db.rollback()


def _add_employee_read_scope(db, ids, scope_type, target_id=None):
    permission = db.scalar(
        select(Permission).where(Permission.code == "employees.read")
    )
    assert permission is not None, "employees.read permission must be seeded"

    db.add(
        RolePermission(
            role_id=ids["role_a"],
            permission_id=permission.id,
        )
    )

    values = {
        "membership_id": ids["membership_a"],
        "company_id": ids["company_a"],
        "role_id": ids["role_a"],
        "scope_type": scope_type,
    }

    if scope_type == "site":
        values["site_id"] = target_id
    elif scope_type == "department":
        values["department_id"] = target_id
    elif scope_type == "project":
        values["project_id"] = target_id

    db.add(MembershipRole(**values))
    db.flush()


@pytest.mark.parametrize("scope_type", ["site", "department", "project"])
def test_employee_read_is_limited_to_current_assignment_scope(
    company_boundary_context,
    scope_type,
):
    ids = company_boundary_context
    today = date.today()
    suffix = uuid.uuid4().hex[:8]

    with SessionLocal() as db:
        other_site = Site(
            company_id=ids["company_a"],
            code=f"OS-{suffix}",
            name="Other Site",
        )
        other_department = Department(
            company_id=ids["company_a"],
            code=f"OD-{suffix}",
            name="Other Department",
        )
        other_project = Project(
            company_id=ids["company_a"],
            code=f"OP-{suffix}",
            name="Other Project",
        )

        outside = Employee(
            company_id=ids["company_a"],
            employee_number=f"OUT-{suffix}",
            first_name="Outside",
            last_name="Scope",
        )
        unassigned = Employee(
            company_id=ids["company_a"],
            employee_number=f"NONE-{suffix}",
            first_name="No",
            last_name="Assignment",
        )
        expired = Employee(
            company_id=ids["company_a"],
            employee_number=f"EXP-{suffix}",
            first_name="Expired",
            last_name="Assignment",
        )
        future = Employee(
            company_id=ids["company_a"],
            employee_number=f"FUT-{suffix}",
            first_name="Future",
            last_name="Assignment",
        )

        db.add_all([
            other_site,
            other_department,
            other_project,
            outside,
            unassigned,
            expired,
            future,
        ])
        db.flush()

        _add_employee_read_scope(
            db,
            ids,
            scope_type,
            ids[f"{scope_type}_a"],
        )

        base_assignment = {
            "company_id": ids["company_a"],
            "site_id": ids["site_a"],
            "department_id": ids["department_a"],
            "project_id": ids["project_a"],
            "position_id": ids["position_a"],
            "start_date": today,
        }

        matching_assignment = dict(base_assignment)
        matching_assignment["employee_id"] = ids["employee_a"]

        outside_assignment = dict(base_assignment)
        outside_assignment["employee_id"] = outside.id

        if scope_type == "site":
            outside_assignment["site_id"] = other_site.id
        elif scope_type == "department":
            outside_assignment["department_id"] = other_department.id
        else:
            outside_assignment["project_id"] = other_project.id

        expired_assignment = dict(base_assignment)
        expired_assignment.update({
            "employee_id": expired.id,
            "start_date": today - timedelta(days=366),
            "end_date": date.fromordinal(today.toordinal() - 1),
        })

        future_assignment = dict(base_assignment)
        future_assignment.update({
            "employee_id": future.id,
            "start_date": date.fromordinal(today.toordinal() + 1),
        })

        db.add_all([
            EmploymentAssignment(**matching_assignment),
            EmploymentAssignment(**outside_assignment),
            EmploymentAssignment(**expired_assignment),
            EmploymentAssignment(**future_assignment),
        ])
        db.flush()

        auth = SimpleNamespace(
            user=SimpleNamespace(id=ids["user"])
        )

        visible_ids = set(
            db.scalars(
                get_authorized_employee_statement(
                    auth,
                    "employees.read",
                    ids["company_a"],
                )
            ).all()
        )

        assert {employee.id for employee in visible_ids} == {ids["employee_a"]}

        with pytest.raises(HTTPException) as exc:
            require_employee_permission(
                db,
                auth,
                outside.id,
                "employees.read",
            )

        assert exc.value.status_code == 404


def test_company_scope_can_read_employee_without_assignment(
    company_boundary_context,
):
    ids = company_boundary_context

    with SessionLocal() as db:
        _add_employee_read_scope(db, ids, "company")

        auth = SimpleNamespace(
            user=SimpleNamespace(id=ids["user"])
        )

        visible_ids = set(
            db.scalars(
                get_authorized_employee_statement(
                    auth,
                    "employees.read",
                    ids["company_a"],
                )
            ).all()
        )

        assert ids["employee_a"] in {employee.id for employee in visible_ids}

        employee = require_employee_permission(
            db,
            auth,
            ids["employee_a"],
            "employees.read",
        )
        assert employee.id == ids["employee_a"]



def test_inactive_membership_loses_company_permissions(isolation_context):
    ids = isolation_context
    permission_code = f"isolation.test.{uuid.uuid4().hex}"

    with SessionLocal() as db:
        permission = Permission(
            code=permission_code,
            name="Isolation Test Permission",
        )
        db.add(permission)
        db.flush()

        db.add(
            RolePermission(
                role_id=ids["role_a"],
                permission_id=permission.id,
            )
        )
        db.flush()

        auth = SimpleNamespace(user=SimpleNamespace(id=ids["user"]))

        try:
            membership = require_company_permission(
                db, auth, ids["company_a"], permission_code
            )
            assert membership.id == ids["membership_a"]
            assert get_authorized_company_ids(
                db, auth, permission_code
            ) == [ids["company_a"]]

            membership.is_active = False
            db.flush()

            with pytest.raises(HTTPException) as exc_info:
                require_company_permission(
                    db, auth, ids["company_a"], permission_code
                )
            assert exc_info.value.status_code == 404

            assert get_authorized_company_ids(
                db, auth, permission_code
            ) == []

            # Keep the role assignment as historical audit information.
            assert db.scalar(
                select(MembershipRole.id).where(
                    MembershipRole.membership_id == ids["membership_a"],
                    MembershipRole.role_id == ids["role_a"],
                )
            ) is not None
        finally:
            db.execute(
                delete(RolePermission).where(
                    RolePermission.permission_id == permission.id
                )
            )
            db.delete(permission)
            db.commit()


def test_permission_removal_takes_effect_immediately(isolation_context):
    ids = isolation_context
    permission_code = f"isolation.revoke.{uuid.uuid4().hex}"

    with SessionLocal() as db:
        permission = Permission(
            code=permission_code,
            name="Permission Revocation Test",
        )
        db.add(permission)
        db.flush()

        db.add(
            RolePermission(
                role_id=ids["role_a"],
                permission_id=permission.id,
            )
        )
        db.flush()

        auth = SimpleNamespace(user=SimpleNamespace(id=ids["user"]))

        try:
            assert require_company_permission(
                db, auth, ids["company_a"], permission_code
            ).id == ids["membership_a"]

            db.execute(
                delete(RolePermission).where(
                    RolePermission.role_id == ids["role_a"],
                    RolePermission.permission_id == permission.id,
                )
            )
            db.flush()

            with pytest.raises(HTTPException) as exc_info:
                require_company_permission(
                    db, auth, ids["company_a"], permission_code
                )

            assert exc_info.value.status_code == 403
            assert get_authorized_company_ids(
                db, auth, permission_code
            ) == []
        finally:
            db.execute(
                delete(RolePermission).where(
                    RolePermission.permission_id == permission.id
                )
            )
            db.delete(permission)
            db.commit()


def test_role_revocation_takes_effect_immediately(isolation_context):
    ids = isolation_context
    permission_code = f"isolation.role.revoke.{uuid.uuid4().hex}"

    with SessionLocal() as db:
        permission = Permission(
            code=permission_code,
            name="Role Revocation Test",
        )
        db.add(permission)
        db.flush()

        db.add(
            RolePermission(
                role_id=ids["role_a"],
                permission_id=permission.id,
            )
        )
        db.flush()

        auth = SimpleNamespace(user=SimpleNamespace(id=ids["user"]))

        try:
            assert require_company_permission(
                db, auth, ids["company_a"], permission_code
            ).id == ids["membership_a"]

            assignment = db.scalar(
                select(MembershipRole).where(
                    MembershipRole.membership_id == ids["membership_a"],
                    MembershipRole.role_id == ids["role_a"],
                )
            )
            assert assignment is not None

            db.delete(assignment)
            db.flush()

            with pytest.raises(HTTPException) as exc_info:
                require_company_permission(
                    db, auth, ids["company_a"], permission_code
                )

            assert exc_info.value.status_code == 403
            assert get_authorized_company_ids(
                db, auth, permission_code
            ) == []
        finally:
            db.execute(
                delete(RolePermission).where(
                    RolePermission.permission_id == permission.id
                )
            )
            db.delete(permission)
            db.commit()


def _grant_sync_delivery_gate(db, ids, permission_code):
    permission = db.scalar(
        select(Permission).where(Permission.code == permission_code)
    )
    assert permission is not None, f"{permission_code} permission must be seeded"
    gate_role = Role(
        company_id=ids["company_a"],
        code=f"sync_gate_{uuid.uuid4().hex[:10]}",
        name="Sync Delivery Gate Test",
    )
    db.add(gate_role)
    db.flush()
    db.add(RolePermission(role_id=gate_role.id, permission_id=permission.id))
    db.add(
        MembershipRole(
            membership_id=ids["membership_a"],
            company_id=ids["company_a"],
            role_id=gate_role.id,
            scope_type="company",
        )
    )
    db.flush()
    return gate_role


def test_sync_employee_scope_uses_current_employee_read_scope(
    company_boundary_context,
):
    ids = company_boundary_context
    with SessionLocal() as db:
        database_today = db.scalar(select(func.current_date()))
        _add_employee_read_scope(
            db, ids, "site", ids["site_a"]
        )
        gate_role = _grant_sync_delivery_gate(
            db, ids, "sync.delivery.employee"
        )

        other_site = Site(
            company_id=ids["company_a"],
            code=f"SYNC-OTHER-{uuid.uuid4().hex[:8]}",
            name="Another active work site",
        )
        db.add(other_site)
        db.flush()
        matching_assignment = EmploymentAssignment(
            company_id=ids["company_a"],
            employee_id=ids["employee_a"],
            site_id=ids["site_a"],
            department_id=ids["department_a"],
            project_id=ids["project_a"],
            position_id=ids["position_a"],
            start_date=database_today,
        )
        uncovered_assignment = EmploymentAssignment(
            company_id=ids["company_a"],
            employee_id=ids["employee_a"],
            site_id=other_site.id,
            department_id=None,
            project_id=None,
            position_id=ids["position_a"],
            start_date=database_today,
        )
        db.add_all([matching_assignment, uncovered_assignment])
        db.flush()
        auth = SimpleNamespace(user=SimpleNamespace(id=ids["user"]))

        # One covered assignment must not expose an employee whose other
        # current allocation is outside the user's combined grants.
        visible = db.scalars(
            build_sync_entity_scope_statement(
                db, auth, ids["company_a"], "employee"
            )
        ).all()
        assert visible == []

        db.delete(uncovered_assignment)
        db.flush()
        visible = db.scalars(
            build_sync_entity_scope_statement(
                db, auth, ids["company_a"], "employee"
            )
        ).all()
        assert {item.id for item in visible} == {ids["employee_a"]}
        db.delete(matching_assignment)
        db.delete(other_site)
        db.execute(
            delete(MembershipRole).where(MembershipRole.role_id == gate_role.id)
        )
        db.delete(gate_role)
        db.commit()



def test_sync_task_scope_is_project_scoped_and_does_not_hide_inactive_projects(company_boundary_context):
    ids = company_boundary_context
    suffix = uuid.uuid4().hex[:8]
    with SessionLocal() as db:
        project_a = db.get(Project, ids["project_a"])
        project_a.is_active = False
        other_project = Project(
            company_id=ids["company_a"], code=f"TASK-OTHER-{suffix}",
            name="Out of scope task project",
        )
        db.add(other_project)
        db.flush()
        permission = db.scalar(select(Permission).where(Permission.code == "tasks.read"))
        assert permission is not None
        delivery_permission = db.scalar(select(Permission).where(Permission.code == "sync.delivery.task"))
        if delivery_permission is None:
            delivery_permission = Permission(
                code="sync.delivery.task", name="Task sync delivery",
                description="Task sync delivery test permission",
            )
            db.add(delivery_permission)
            db.flush()
        db.add(RolePermission(role_id=ids["role_a"], permission_id=permission.id))
        db.add(MembershipRole(
            membership_id=ids["membership_a"], company_id=ids["company_a"],
            role_id=ids["role_a"], scope_type="project", project_id=ids["project_a"],
        ))
        gate_role = _grant_sync_delivery_gate(db, ids, "sync.delivery.task")
        task_a = OperationalTask(
            company_id=ids["company_a"], project_id=ids["project_a"],
            task_code=f"IN-SCOPE-{suffix}", title="Visible task", category_code="CIVIL",
            issuing_authority_user_id=ids["user"], created_by_user_id=ids["user"],
        )
        task_other = OperationalTask(
            company_id=ids["company_a"], project_id=other_project.id,
            task_code=f"OUT-SCOPE-{suffix}", title="Hidden task", category_code="CIVIL",
            issuing_authority_user_id=ids["user"], created_by_user_id=ids["user"],
        )
        task_a2 = OperationalTask(
            company_id=ids["company_a"], project_id=ids["project_a"],
            task_code=f"IN-SCOPE-SECOND-{suffix}", title="Second visible task", category_code="CIVIL",
            issuing_authority_user_id=ids["user"], created_by_user_id=ids["user"],
        )
        task_other2 = OperationalTask(
            company_id=ids["company_a"], project_id=other_project.id,
            task_code=f"OUT-SCOPE-SECOND-{suffix}", title="Second hidden task", category_code="CIVIL",
            issuing_authority_user_id=ids["user"], created_by_user_id=ids["user"],
        )
        db.add_all([task_a, task_a2, task_other, task_other2])
        db.flush()
        from app.models import OperationalTaskDependency, OperationalTaskStatusHistory
        history_a = OperationalTaskStatusHistory(
            company_id=ids["company_a"], project_id=ids["project_a"],
            task_id=task_a.id, previous_status=None, new_status="proposed",
            changed_at=datetime.now(timezone.utc), changed_by_user_id=ids["user"],
            reason="Private history reason.",
        )
        history_other = OperationalTaskStatusHistory(
            company_id=ids["company_a"], project_id=other_project.id,
            task_id=task_other.id, previous_status=None, new_status="proposed",
            changed_at=datetime.now(timezone.utc), changed_by_user_id=ids["user"],
            reason="Private history reason.",
        )
        db.add_all([history_a, history_other])
        dependency_a = OperationalTaskDependency(
            company_id=ids["company_a"], project_id=ids["project_a"],
            prerequisite_task_id=task_a.id, dependent_task_id=task_a2.id,
            relationship_type="finish_to_start", lag_days=1,
            reason="Private dependency reason.", created_by_user_id=ids["user"],
        )
        dependency_other = OperationalTaskDependency(
            company_id=ids["company_a"], project_id=other_project.id,
            prerequisite_task_id=task_other.id, dependent_task_id=task_other2.id,
            relationship_type="finish_to_start", lag_days=1,
            reason="Private dependency reason.", created_by_user_id=ids["user"],
        )
        db.add_all([dependency_a, dependency_other])
        history_gate_permission = db.scalar(select(Permission).where(
            Permission.code == "sync.delivery.task_status_history"
        ))
        if history_gate_permission is None:
            history_gate_permission = Permission(
                code="sync.delivery.task_status_history",
                name="Task status history sync delivery",
                description="Task status history sync delivery test permission",
            )
            db.add(history_gate_permission)
            db.flush()
        history_gate_role = _grant_sync_delivery_gate(
            db, ids, "sync.delivery.task_status_history"
        )
        dependency_gate_permission = db.scalar(select(Permission).where(
            Permission.code == "sync.delivery.task_dependency"
        ))
        if dependency_gate_permission is None:
            dependency_gate_permission = Permission(
                code="sync.delivery.task_dependency",
                name="Task dependency sync delivery",
                description="Task dependency sync delivery test permission",
            )
            db.add(dependency_gate_permission)
            db.flush()
        dependency_gate_role = _grant_sync_delivery_gate(
            db, ids, "sync.delivery.task_dependency"
        )
        db.flush()
        auth = SimpleNamespace(user=SimpleNamespace(id=ids["user"]))
        visible = db.scalars(build_sync_entity_scope_statement(
            db, auth, ids["company_a"], "task"
        )).all()
        assert {task.id for task in visible} == {task_a.id, task_a2.id}
        assert resolve_sync_entity(
            db, auth, ids["company_a"], "task", task_a.id
        ).id == task_a.id
        with pytest.raises(HTTPException) as hidden_task:
            resolve_sync_entity(
                db, auth, ids["company_a"], "task", task_other.id
            )
        assert hidden_task.value.status_code == 404
        visible_history = db.scalars(build_sync_entity_scope_statement(
            db, auth, ids["company_a"], "task_status_history"
        )).all()
        assert {row.id for row in visible_history} == {history_a.id}
        assert resolve_sync_entity(
            db, auth, ids["company_a"], "task_status_history", history_a.id
        ).id == history_a.id
        with pytest.raises(HTTPException) as hidden_history:
            resolve_sync_entity(
                db, auth, ids["company_a"], "task_status_history", history_other.id
            )
        assert hidden_history.value.status_code == 404
        visible_dependencies = db.scalars(build_sync_entity_scope_statement(
            db, auth, ids["company_a"], "task_dependency"
        )).all()
        assert {row.id for row in visible_dependencies} == {dependency_a.id}
        assert resolve_sync_entity(
            db, auth, ids["company_a"], "task_dependency", dependency_a.id
        ).id == dependency_a.id
        with pytest.raises(HTTPException) as hidden_dependency:
            resolve_sync_entity(
                db, auth, ids["company_a"], "task_dependency", dependency_other.id
            )
        assert hidden_dependency.value.status_code == 404

        dependency_gate_permission_id = db.scalar(select(Permission.id).where(
            Permission.code == "sync.delivery.task_dependency"
        ))
        db.execute(delete(RolePermission).where(
            RolePermission.role_id == dependency_gate_role.id,
            RolePermission.permission_id == dependency_gate_permission_id,
        ))
        db.flush()
        with pytest.raises(HTTPException) as dependency_gate_error:
            build_sync_entity_scope_statement(
                db, auth, ids["company_a"], "task_dependency"
            )
        assert dependency_gate_error.value.status_code == 403

        history_gate_permission_id = db.scalar(select(Permission.id).where(
            Permission.code == "sync.delivery.task_status_history"
        ))
        db.execute(delete(RolePermission).where(
            RolePermission.role_id == history_gate_role.id,
            RolePermission.permission_id == history_gate_permission_id,
        ))
        db.flush()
        with pytest.raises(HTTPException) as history_gate_error:
            build_sync_entity_scope_statement(
                db, auth, ids["company_a"], "task_status_history"
            )
        assert history_gate_error.value.status_code == 403

        gate_permission_id = db.scalar(select(Permission.id).where(Permission.code == "sync.delivery.task"))
        db.execute(delete(RolePermission).where(
            RolePermission.role_id == gate_role.id,
            RolePermission.permission_id == gate_permission_id,
        ))
        db.flush()
        with pytest.raises(HTTPException) as exc:
            build_sync_entity_scope_statement(db, auth, ids["company_a"], "task")
        assert exc.value.status_code == 403
        db.rollback()


def test_sync_project_scope_filters_in_database_and_requires_delivery_gate(
    company_boundary_context,
):
    ids = company_boundary_context
    suffix = uuid.uuid4().hex[:8]
    with SessionLocal() as db:
        other_project = Project(
            company_id=ids["company_a"],
            code=f"OTHER-{suffix}",
            name="Out of scope project",
        )
        db.add(other_project)
        db.flush()

        read_permission = db.scalar(
            select(Permission).where(Permission.code == "projects.read")
        )
        assert read_permission is not None
        db.add(
            RolePermission(
                role_id=ids["role_a"],
                permission_id=read_permission.id,
            )
        )
        gate_role = _grant_sync_delivery_gate(
            db, ids, "sync.delivery.project"
        )
        db.add(
            MembershipRole(
                membership_id=ids["membership_a"],
                company_id=ids["company_a"],
                role_id=ids["role_a"],
                scope_type="project",
                project_id=ids["project_a"],
            )
        )
        db.flush()
        auth = SimpleNamespace(user=SimpleNamespace(id=ids["user"]))

        visible = db.scalars(
            build_sync_entity_scope_statement(
                db, auth, ids["company_a"], "project"
            )
        ).all()
        assert {item.id for item in visible} == {ids["project_a"]}

        # The scope builder must not work if its company-level sync gate is absent.
        db.execute(
            delete(RolePermission).where(
                RolePermission.role_id == gate_role.id,
                RolePermission.permission_id == db.scalar(
                    select(Permission.id).where(
                        Permission.code == "sync.delivery.project"
                    )
                ),
            )
        )
        db.flush()
        with pytest.raises(HTTPException) as exc:
            build_sync_entity_scope_statement(
                db, auth, ids["company_a"], "project"
            )
        assert exc.value.status_code == 403
        db.execute(
            delete(MembershipRole).where(MembershipRole.role_id == gate_role.id)
        )
        db.delete(gate_role)
        db.execute(text("ALTER TABLE project_status_history DISABLE TRIGGER USER"))
        db.execute(text("ALTER TABLE project_priority_history DISABLE TRIGGER USER"))
        db.delete(other_project)
        db.flush()
        db.execute(text("ALTER TABLE project_status_history ENABLE TRIGGER USER"))
        db.execute(text("ALTER TABLE project_priority_history ENABLE TRIGGER USER"))
        db.commit()
