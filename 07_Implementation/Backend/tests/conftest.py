import os

import pytest


def pytest_sessionstart(session):
    expected_database = "camp_operations_test"
    expected_user = "campops_test"

    # Refuse to start unless the dedicated test configuration is active.
    required_values = {
        "CAMP_OPS_TEST_MODE": "1",
        "APP_ENV": "development",
        "DB_NAME": expected_database,
        "DB_USER": expected_user,
        "DB_HOST": "127.0.0.1",
        "DB_PORT": "5433",
    }

    mismatches = [
        f"{key} must be {expected!r}"
        for key, expected in required_values.items()
        if os.environ.get(key) != expected
    ]

    if mismatches:
        pytest.exit(
            "DATABASE SAFETY CHECK FAILED:\n"
            + "\n".join(mismatches)
            + "\nNo tests were run.",
            returncode=4,
        )

    # Import the application's actual SQLAlchemy engine only after
    # the environment has passed the initial checks.
    try:
        from sqlalchemy import text
        from app.database import engine

        if engine.url.database != expected_database:
            pytest.exit(
                "DATABASE SAFETY CHECK FAILED: application engine "
                "is configured for the wrong database. No tests were run.",
                returncode=4,
            )

        if engine.url.username != expected_user:
            pytest.exit(
                "DATABASE SAFETY CHECK FAILED: application engine "
                "is configured with the wrong database role. No tests were run.",
                returncode=4,
            )

        with engine.connect() as connection:
            row = connection.execute(
                text(
                    """
                    SELECT
                        current_database(),
                        current_user,
                        current_setting('port'),
                        host(inet_server_addr())::text
                    """
                )
            ).one()

        actual_database, actual_user, actual_port, actual_address = row

        if (
            actual_database != expected_database
            or actual_user != expected_user
            or actual_port != "5433"
            or actual_address != "127.0.0.1"
        ):
            pytest.exit(
                "DATABASE SAFETY CHECK FAILED: PostgreSQL returned "
                f"{row!r}. No tests were run.",
                returncode=4,
            )

        print(
            "\nDATABASE SAFETY CHECK PASSED\n"
            f"  Database: {actual_database}\n"
            f"  Role:     {actual_user}\n"
            f"  Server:   {actual_address}:{actual_port}\n"
            "  Test execution is permitted.\n"
        )

    except pytest.exit.Exception:
        raise
    except Exception as exc:
        pytest.exit(
            "DATABASE SAFETY CHECK FAILED while verifying PostgreSQL: "
            f"{type(exc).__name__}: {exc}\nNo tests were run.",
            returncode=4,
        )
