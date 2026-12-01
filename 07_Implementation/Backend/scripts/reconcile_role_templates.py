"""Preview or explicitly apply company-role template reconciliation.

Default mode is read-only. --apply performs changes. --adopt-legacy links
untracked matching roles by treating their existing deviations from the
current template as deliberate local customisations; it requires --apply.
"""
import argparse

from sqlalchemy import select

from app.access_control_catalogue import ROLE_TEMPLATES
from app.database import SessionLocal
from app.models import Role
from app.services.role_templates import (
    adopt_role_template_baseline,
    preview_role_template_reconciliation,
    reconcile_company_role_template,
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="Commit reconciliation changes.")
    parser.add_argument(
        "--adopt-legacy",
        action="store_true",
        help="Explicitly baseline untracked roles whose code matches a known template.",
    )
    args = parser.parse_args()
    if args.adopt_legacy and not args.apply:
        parser.error("--adopt-legacy requires --apply")

    with SessionLocal() as db:
        with db.begin():
            roles = db.scalars(
                select(Role)
                .where(
                    Role.company_id.is_not(None),
                    Role.is_system_role.is_(False),
                    Role.code.in_(ROLE_TEMPLATES.keys()),
                )
                .order_by(Role.company_id, Role.code, Role.id)
                .with_for_update()
            ).all()

            if not roles:
                print("No company-owned roles matching known templates.")
            for role in roles:
                if not role.template_code:
                    if args.apply and args.adopt_legacy:
                        result = adopt_role_template_baseline(db, role, role.code)
                        print(f"ADOPTED company={role.company_id} role={role.code}: {result}")
                    else:
                        print(
                            f"UNLINKED company={role.company_id} role={role.code}: "
                            "no baseline; untouched (use --apply --adopt-legacy after review)"
                        )
                    continue

                result = (
                    reconcile_company_role_template(db, role)
                    if args.apply
                    else preview_role_template_reconciliation(db, role)
                )
                print(f"{result['status'].upper()} company={role.company_id} role={role.code}: {result}")

        print("Changes committed." if args.apply else "Dry run only; no changes committed.")


if __name__ == "__main__":
    main()
