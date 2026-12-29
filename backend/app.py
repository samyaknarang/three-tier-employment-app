
import os

import psycopg
from psycopg.rows import dict_row
from dotenv import load_dotenv
from flask import Flask, jsonify, request

load_dotenv()

app = Flask(__name__)

# PostgreSQL connection configuration
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "127.0.0.1"),
    "port": int(os.getenv("DB_PORT", "5433")),
    "dbname": os.getenv("DB_NAME", "appdb"),
    "user": os.getenv("DB_USER"),
    "password": os.getenv("DB_PASSWORD"),
    "row_factory": dict_row
}


def get_db_connection():
    """Create a PostgreSQL connection."""
    return psycopg.connect(**DB_CONFIG)


def validate_employee(data):
    """Validate incoming employee data."""
    if not isinstance(data, dict):
        return False

    required = ["name", "role", "department"]

    return all(
        isinstance(data.get(field), str) and data[field].strip()
        for field in required
    )


# Health check: checks whether Flask is running
@app.route("/health", methods=["GET"])
def health_check():
    return jsonify({
        "status": "healthy",
        "application": "employee-management-api"
    }), 200


# Readiness check: checks database connectivity
@app.route("/ready", methods=["GET"])
def readiness_check():
    try:
        with get_db_connection() as conn:
            conn.execute("SELECT 1")

        return jsonify({
            "status": "ready",
            "database": "connected"
        }), 200

    except psycopg.Error:
        app.logger.exception("Database readiness check failed")
        return jsonify({
            "status": "not_ready",
            "database": "unavailable"
        }), 503


# GET all employees
@app.route("/api/employees", methods=["GET"])
def get_employees():
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT id, name, role, department
                    FROM employee_records
                    ORDER BY id
                """)

                employees = cur.fetchall()

        return jsonify(employees), 200

    except psycopg.Error:
        app.logger.exception("Failed to retrieve employees")
        return jsonify({"error": "Database operation failed"}), 500


# GET employee by ID
@app.route("/api/employees/<int:employee_id>", methods=["GET"])
def get_employee(employee_id):
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT id, name, role, department
                    FROM employee_records
                    WHERE id = %s
                """, (employee_id,))

                employee = cur.fetchone()

        if employee is None:
            return jsonify({"error": "Employee not found"}), 404

        return jsonify(employee), 200

    except psycopg.Error:
        app.logger.exception("Failed to retrieve employee")
        return jsonify({"error": "Database operation failed"}), 500


# POST create employee
@app.route("/api/employees", methods=["POST"])
def create_employee():
    data = request.get_json(silent=True)

    if not validate_employee(data):
        return jsonify({
            "error": "Name, role and department are required"
        }), 400

    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO employee_records
                    (name, role, department)
                    VALUES (%s, %s, %s)
                    RETURNING id, name, role, department
                """, (
                    data["name"].strip(),
                    data["role"].strip(),
                    data["department"].strip()
                ))

                employee = cur.fetchone()

        return jsonify(employee), 201

    except psycopg.Error:
        app.logger.exception("Failed to create employee")
        return jsonify({"error": "Database operation failed"}), 500


# PUT update employee
@app.route("/api/employees/<int:employee_id>", methods=["PUT"])
def update_employee(employee_id):
    data = request.get_json(silent=True)

    if not validate_employee(data):
        return jsonify({
            "error": "Name, role and department are required"
        }), 400

    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    UPDATE employee_records
                    SET name = %s,
                        role = %s,
                        department = %s
                    WHERE id = %s
                    RETURNING id, name, role, department
                """, (
                    data["name"].strip(),
                    data["role"].strip(),
                    data["department"].strip(),
                    employee_id
                ))

                employee = cur.fetchone()

        if employee is None:
            return jsonify({"error": "Employee not found"}), 404

        return jsonify(employee), 200

    except psycopg.Error:
        app.logger.exception("Failed to update employee")
        return jsonify({"error": "Database operation failed"}), 500


# DELETE employee
@app.route("/api/employees/<int:employee_id>", methods=["DELETE"])
def delete_employee(employee_id):
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    DELETE FROM employee_records
                    WHERE id = %s
                    RETURNING id
                """, (employee_id,))

                deleted = cur.fetchone()

        if deleted is None:
            return jsonify({"error": "Employee not found"}), 404

        return jsonify({
            "message": "Employee deleted successfully",
            "id": employee_id
        }), 200

    except psycopg.Error:
        app.logger.exception("Failed to delete employee")
        return jsonify({"error": "Database operation failed"}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=False)
