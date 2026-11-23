import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete

from app.database import SessionLocal
from app.main import app
from app.models import Company, Employee


client = TestClient(app)


@pytest.fixture
def test_company():
    code = f"TST-{uuid.uuid4().hex[:10].upper()}"

    response = client.post(
        "/api/v1/companies",
        json={
            "code": code,
            "name": "Temporary API Test Company",
            "legal_name": "Temporary API Test Company Ltd",
        },
    )

    assert response.status_code == 201, response.text
    company = response.json()

    yield company

    # Remove only records created for this test company.
    company_id = uuid.UUID(company["id"])
    with SessionLocal() as db:
        db.execute(
            delete(Employee).where(Employee.company_id == company_id)
        )
        db.execute(
            delete(Company).where(Company.id == company_id)
        )
        db.commit()


def test_create_and_retrieve_company(test_company):
    response = client.get(f"/api/v1/companies/{test_company['id']}")

    assert response.status_code == 200
    assert response.json()["id"] == test_company["id"]
    assert response.json()["code"] == test_company["code"]
    assert response.json()["name"] == "Temporary API Test Company"


def test_duplicate_company_code_returns_conflict(test_company):
    response = client.post(
        "/api/v1/companies",
        json={
            "code": test_company["code"].lower(),
            "name": "Another Temporary Company",
        },
    )

    assert response.status_code == 409


def test_create_retrieve_and_list_employee(test_company):
    response = client.post(
        "/api/v1/employees",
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

    retrieved = client.get(f"/api/v1/employees/{employee['id']}")
    assert retrieved.status_code == 200
    assert retrieved.json()["id"] == employee["id"]

    listed = client.get(
        "/api/v1/employees",
        params={"company_id": test_company["id"]},
    )
    assert listed.status_code == 200
    assert any(item["id"] == employee["id"] for item in listed.json())


def test_duplicate_employee_number_returns_conflict(test_company):
    employee_data = {
        "company_id": test_company["id"],
        "employee_number": "TST-DUPLICATE-001",
        "first_name": "Temporary",
        "last_name": "Employee",
    }

    first = client.post("/api/v1/employees", json=employee_data)
    assert first.status_code == 201, first.text

    duplicate_data = {
        **employee_data,
        "employee_number": "  tst-duplicate-001  ",
    }
    second = client.post("/api/v1/employees", json=duplicate_data)

    assert second.status_code == 409


def test_employee_requires_existing_company():
    response = client.post(
        "/api/v1/employees",
        json={
            "company_id": str(uuid.uuid4()),
            "employee_number": "TST-NO-COMPANY",
            "first_name": "Temporary",
            "last_name": "Employee",
        },
    )

    assert response.status_code == 404


def test_missing_company_returns_404():
    response = client.get(f"/api/v1/companies/{uuid.uuid4()}")
    assert response.status_code == 404


def test_missing_employee_returns_404():
    response = client.get(f"/api/v1/employees/{uuid.uuid4()}")
    assert response.status_code == 404


def test_whitespace_only_company_name_is_rejected():
    response = client.post(
        "/api/v1/companies",
        json={
            "code": f"TST-{uuid.uuid4().hex[:10].upper()}",
            "name": "     ",
        },
    )

    assert response.status_code == 422


def test_whitespace_only_employee_fields_are_rejected(test_company):
    base_data = {
        "company_id": test_company["id"],
        "employee_number": "TST-VALIDATION-001",
        "first_name": "Temporary",
        "last_name": "Employee",
    }

    blank_number = client.post(
        "/api/v1/employees",
        json={**base_data, "employee_number": "     "},
    )
    assert blank_number.status_code == 422

    blank_first_name = client.post(
        "/api/v1/employees",
        json={**base_data, "first_name": "     "},
    )
    assert blank_first_name.status_code == 422

    blank_last_name = client.post(
        "/api/v1/employees",
        json={**base_data, "last_name": "     "},
    )
    assert blank_last_name.status_code == 422
