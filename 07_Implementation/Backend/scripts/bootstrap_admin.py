from getpass import getpass
import re

from sqlalchemy import func, select, text

from app.access_control_catalogue import seed_access_control
from app.services.role_templates import template_version
from app.database import SessionLocal
from app.models import (
    Company,
    CompanyMembership,
    MembershipRole,
    Permission,
    Role,
    RolePermission,
    User,
)
from app.security import hash_password
from app.services.audit import record_audit_event


def bootstrap_admin(
    company_code: str,
    company_name: str,
    username: str,
    email: str | None,
    password: str,
):
    company_code = company_code.strip().upper()
    company_name = company_name.strip()
    username = username.strip().casefold()
    email = email.strip().casefold() if email else None

    if not re.fullmatch(r"[A-Z0-9][A-Z0-9_-]{1,29}", company_code):
        raise ValueError(
            "Company code must be 2–30 characters: letters, numbers, _ or -."
        )

    if not company_name or len(company_name) > 200:
        raise ValueError("Company name must contain 1–200 characters.")

    if not re.fullmatch(r"[a-z0-9][a-z0-9_.-]{1,79}", username):
        raise ValueError(
            "Username must be 2–80 characters and use lowercase letters, "
            "numbers, dots, underscores or hyphens."
        )

    if email and (
        len(email) > 254
        or "@" not in email
        or email.startswith("@")
        or email.endswith("@")
    ):
        raise ValueError("The email address is not valid.")

    if len(password) < 10:
        raise ValueError("Administrator password must be at least 10 characters.")

    with SessionLocal() as db:
        with db.begin():
            # Serialise bootstrap attempts, including simultaneous first runs.
            db.execute(text("SELECT pg_advisory_xact_lock(731904221)"))

            user_count = db.scalar(
                select(func.count()).select_from(User)
            )
            if user_count:
                raise RuntimeError(
                    "Bootstrap refused: user accounts already exist. "
                    "Use normal account administration instead."
                )

            if db.scalar(
                select(Company.id).where(
                    func.lower(Company.code) == company_code.casefold()
                )
            ):
                raise RuntimeError("That company code already exists.")

            # Seed the global templates and permissions in this transaction.
            templates = seed_access_control(db, audit_changes=True)
            admin_template = templates["company_admin"]

            company = Company(
                code=company_code,
                name=company_name,
            )
            db.add(company)
            db.flush()

            user = User(
                username=username,
                email=email,
                password_hash=hash_password(password),
                is_active=True,
            )
            db.add(user)
            db.flush()

            membership = CompanyMembership(
                user_id=user.id,
                company_id=company.id,
                is_active=True,
            )
            db.add(membership)
            db.flush()

            # Create a company-owned copy. Never assign the global template.
            role = Role(
                company_id=company.id,
                code=admin_template.code,
                name=admin_template.name,
                description=admin_template.description,
                is_system_role=False,
                template_code=admin_template.code,
                template_version=template_version(admin_template.code),
                template_baseline_permissions=sorted(
                    db.scalars(
                        select(Permission.code)
                        .join(RolePermission, RolePermission.permission_id == Permission.id)
                        .where(RolePermission.role_id == admin_template.id)
                    ).all()
                ),
            )
            db.add(role)
            db.flush()

            template_permission_ids = db.scalars(
                select(RolePermission.permission_id).where(
                    RolePermission.role_id == admin_template.id
                )
            ).all()

            for permission_id in template_permission_ids:
                db.add(
                    RolePermission(
                        role_id=role.id,
                        permission_id=permission_id,
                    )
                )

            db.add(
                MembershipRole(
                    membership_id=membership.id,
                    company_id=company.id,
                    role_id=role.id,
                    scope_type="company",
                )
            )

            db.flush()

            record_audit_event(
                db,
                actor_user_id=None,
                company_id=company.id,
                action="system.bootstrap_completed",
                entity_type="company",
                entity_id=company.id,
                details={
                    "company_code": company.code,
                    "company_name": company.name,
                    "initial_admin_user_id": str(user.id),
                    "initial_admin_username": user.username,
                    "membership_id": str(membership.id),
                    "role_id": str(role.id),
                    "role_code": role.code,
                    "permission_count": len(template_permission_ids),
                },
            )

            result = {
                "company_id": str(company.id),
                "user_id": str(user.id),
                "membership_id": str(membership.id),
                "role_id": str(role.id),
                "permission_count": len(template_permission_ids),
            }

        return result


def main():
    print("\nCAMP OPERATIONS MANAGER — INITIAL ADMINISTRATOR")
    print("This creates the first company and its first administrator.")
    print("It can only run while no user accounts exist.\n")

    company_code = input("Company code (short identifier): ").strip()
    company_name = input("Company name: ").strip()
    username = input("Administrator username: ").strip()
    email = input("Administrator email (optional): ").strip() or None

    password = getpass("Administrator password (minimum 10 characters): ")
    confirmation = getpass("Confirm administrator password: ")

    if password != confirmation:
        raise SystemExit("Passwords do not match. Nothing was created.")

    confirmation = input(
        "\nCreate the company and first administrator with these details? "
        "Type CREATE to continue: "
    )

    if confirmation != "CREATE":
        raise SystemExit("Cancelled. Nothing was created.")

    try:
        result = bootstrap_admin(
            company_code=company_code,
            company_name=company_name,
            username=username,
            email=email,
            password=password,
        )
    except Exception as exc:
        raise SystemExit(
            f"Bootstrap failed. No partial changes were committed.\n{exc}"
        )

    print("\nInitial administrator created successfully.")
    print(f"Company ID: {result['company_id']}")
    print(f"User ID: {result['user_id']}")
    print("Role: company_admin")
    print(f"Permissions assigned: {result['permission_count']}")
    print("\nKeep the administrator credentials secure.")


if __name__ == "__main__":
    main()
