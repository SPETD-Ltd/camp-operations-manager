import os

from fastapi.testclient import TestClient
from sqlalchemy import inspect

from app.database import engine, test_database_connection as check_database_connection
from app.main import app


client = TestClient(app)


def test_database_connection():
    user, database = check_database_connection()

    assert user == os.environ["DB_USER"]
    assert database == os.environ["DB_NAME"]


def test_core_tables_exist():
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())

    expected = {
        "alembic_version",
        "companies",
        "sites",
        "departments",
        "projects",
        "positions",
        "employees",
        "employment_assignments",
    }

    assert expected.issubset(tables)


def test_employee_assignment_relationships():
    inspector = inspect(engine)
    foreign_keys = inspector.get_foreign_keys("employment_assignments")

    relationships = {
        (fk["constrained_columns"][0], fk["referred_table"])
        for fk in foreign_keys
    }

    expected = {
        ("employee_id", "employees"),
        ("site_id", "sites"),
        ("department_id", "departments"),
        ("project_id", "projects"),
        ("position_id", "positions"),
    }

    assert expected.issubset(relationships)


def test_api_health():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_api_root():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["documentation"] == "/docs"


def test_api_database_health():
    response = client.get("/health/database")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
    assert response.json()["database"] == "connected"
