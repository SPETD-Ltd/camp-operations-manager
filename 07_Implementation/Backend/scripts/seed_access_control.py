"""Create or synchronise the central permission and role-template catalogue."""

from app.access_control_catalogue import seed_access_control
from app.database import SessionLocal


def main():
    with SessionLocal() as db:
        with db.begin():
            templates = seed_access_control(db, audit_changes=True)

    print("Access-control catalogue synchronised.")
    print(f"Standard role templates: {len(templates)}")
    for code, role in templates.items():
        print(f"  {code}: {role.name}")


if __name__ == "__main__":
    main()
