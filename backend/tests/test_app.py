import pytest
import psycopg
from unittest.mock import MagicMock

import app as app_module


# ----------------------------------
# Fixtures
# ----------------------------------

@pytest.fixture
def client():
    """Create a Flask test client."""
    app_module.app.config.update(TESTING=True)

    with app_module.app.test_client() as test_client:
        yield test_client


@pytest.fixture
def mock_db(monkeypatch):
    """Mock PostgreSQL connection and cursor."""

    connection = MagicMock()
    cursor = MagicMock()

    connection.__enter__.return_value = connection
    connection.__exit__.return_value = False

    connection.cursor.return_value = cursor
    cursor.__enter__.return_value = cursor
    cursor.__exit__.return_value = False

    monkeypatch.setattr(
        app_module,
        "get_db_connection",
        lambda: connection
    )

    return connection, cursor


# ----------------------------------
# HEALTH CHECK TESTS
# ----------------------------------

def test_health_check(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.get_json() == {
        "status": "healthy",
        "application": "employee-management-api"
    }


def test_readiness_check(client, mock_db):
    connection, cursor = mock_db

    response = client.get("/ready")

    assert response.status_code == 200
    assert response.get_json()["status"] == "ready"

    connection.execute.assert_called_once_with("SELECT 1")


def test_readiness_database_failure(client, monkeypatch):
    def fail_connection():
        raise psycopg.OperationalError("Database unavailable")

    monkeypatch.setattr(
        app_module,
        "get_db_connection",
        fail_connection
    )

    response = client.get("/ready")

    assert response.status_code == 503
    assert response.get_json()["status"] == "not_ready"


# ----------------------------------
# GET EMPLOYEES TESTS
# ----------------------------------

def test_get_all_employees(client, mock_db):
    connection, cursor = mock_db

    employees = [
        {
            "id": 1,
            "name": "Sam",
            "role": "Analyst",
            "department": "Risk"
        },
        {
            "id": 2,
            "name": "Alex",
            "role": "Engineer",
            "department": "Technology"
        }
    ]

    cursor.fetchall.return_value = employees

    response = client.get("/api/employees")

    assert response.status_code == 200
    assert response.get_json() == employees


def test_get_employee_by_id(client, mock_db):
    connection, cursor = mock_db

    employee = {
        "id": 1,
        "name": "Sam",
        "role": "Analyst",
        "department": "Risk"
    }

    cursor.fetchone.return_value = employee

    response = client.get("/api/employees/1")

    assert response.status_code == 200
    assert response.get_json() == employee


def test_get_employee_not_found(client, mock_db):
    connection, cursor = mock_db

    cursor.fetchone.return_value = None

    response = client.get("/api/employees/999")

    assert response.status_code == 404
    assert response.get_json()["error"] == "Employee not found"


# ----------------------------------
# POST EMPLOYEE TESTS
# ----------------------------------

def test_create_employee(client, mock_db):
    connection, cursor = mock_db

    employee = {
        "id": 3,
        "name": "John",
        "role": "Developer",
        "department": "Engineering"
    }

    cursor.fetchone.return_value = employee

    payload = {
        "name": "John",
        "role": "Developer",
        "department": "Engineering"
    }

    response = client.post(
        "/api/employees",
        json=payload
    )

    assert response.status_code == 201
    assert response.get_json() == employee

    # Verify the values sent to the database.
    query_params = cursor.execute.call_args.args[1]

    assert query_params == (
        "John",
        "Developer",
        "Engineering"
    )


@pytest.mark.parametrize("payload", [
    {},
    {"name": "Sam", "role": "Analyst"},
    {"name": " ", "role": "Analyst", "department": "Risk"},
    [],
    None
])
def test_create_employee_invalid_data(client, mock_db, payload):
    connection, cursor = mock_db

    response = client.post(
        "/api/employees",
        json=payload
    )

    assert response.status_code == 400
    assert "error" in response.get_json()

    # Invalid requests must not execute database queries.
    cursor.execute.assert_not_called()


# ----------------------------------
# PUT EMPLOYEE TESTS
# ----------------------------------

def test_update_employee(client, mock_db):
    connection, cursor = mock_db

    updated_employee = {
        "id": 1,
        "name": "Sam",
        "role": "Senior Analyst",
        "department": "Risk"
    }

    cursor.fetchone.return_value = updated_employee

    payload = {
        "name": "Sam",
        "role": "Senior Analyst",
        "department": "Risk"
    }

    response = client.put(
        "/api/employees/1",
        json=payload
    )

    assert response.status_code == 200
    assert response.get_json() == updated_employee


def test_update_employee_not_found(client, mock_db):
    connection, cursor = mock_db

    cursor.fetchone.return_value = None

    payload = {
        "name": "Sam",
        "role": "Analyst",
        "department": "Risk"
    }

    response = client.put(
        "/api/employees/999",
        json=payload
    )

    assert response.status_code == 404
    assert response.get_json()["error"] == "Employee not found"


# ----------------------------------
# DELETE EMPLOYEE TESTS
# ----------------------------------

def test_delete_employee(client, mock_db):
    connection, cursor = mock_db

    cursor.fetchone.return_value = {"id": 1}

    response = client.delete("/api/employees/1")

    assert response.status_code == 200

    assert response.get_json() == {
        "message": "Employee deleted successfully",
        "id": 1
    }


def test_delete_employee_not_found(client, mock_db):
    connection, cursor = mock_db

    cursor.fetchone.return_value = None

    response = client.delete("/api/employees/999")

    assert response.status_code == 404
    assert response.get_json()["error"] == "Employee not found"


# ----------------------------------
# DATABASE ERROR TEST
# ----------------------------------

def test_get_employees_database_failure(client, monkeypatch):
    def fail_connection():
        raise psycopg.OperationalError("Database unavailable")

    monkeypatch.setattr(
        app_module,
        "get_db_connection",
        fail_connection
    )

    response = client.get("/api/employees")

    assert response.status_code == 500
    assert response.get_json()["error"] == "Database operation failed"