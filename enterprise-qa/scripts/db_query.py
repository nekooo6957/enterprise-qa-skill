#!/usr/bin/env python3
"""
Database Query Module - Safe parameterized SQLite queries.

Provides interfaces to query employee, project, attendance, and performance data.
All queries use parameterization to prevent SQL injection.
"""

import sqlite3
import re
from pathlib import Path
from typing import Any, Optional, Union

# Default database path relative to skill root
DEFAULT_DB_PATH = Path(__file__).parent.parent / "assets" / "enterprise.db"

_SQL_INJECTION_PATTERNS = re.compile(
    r"(\b(SELECT|INSERT|DELETE|UPDATE|DROP|ALTER|CREATE|EXEC|UNION|--|;|\')\b)|(\'\s*OR\s*\'\d\')",
    re.IGNORECASE,
)

_EMP_ID_PATTERN = re.compile(r"^EMP-\d+$", re.IGNORECASE)


def _get_db_path() -> Path:
    """Resolve database path from environment or default."""
    import os

    env_path = os.environ.get("ENTERPRISE_QA_DB_PATH")
    if env_path:
        return Path(env_path)
    return DEFAULT_DB_PATH


def _connect() -> sqlite3.Connection:
    """Open a read-only database connection."""
    db_path = _get_db_path()
    if not db_path.exists():
        raise FileNotFoundError(f"Database not found: {db_path}")
    return sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)


def _validate_input(value: str) -> None:
    """Raise ValueError if input contains SQL injection patterns."""
    if _SQL_INJECTION_PATTERNS.search(value):
        raise ValueError("检测到非法输入，查询已拦截。")


def _resolve_employee(name_or_id: str) -> Optional[dict[str, Any]]:
    """Resolve employee by exact ID or name match."""
    _validate_input(name_or_id)
    conn = _connect()
    cursor = conn.cursor()

    if _EMP_ID_PATTERN.match(name_or_id):
        cursor.execute(
            "SELECT * FROM employees WHERE employee_id = ? COLLATE NOCASE",
            (name_or_id.upper(),),
        )
    else:
        cursor.execute(
            "SELECT * FROM employees WHERE name = ? COLLATE NOCASE",
            (name_or_id,),
        )

    row = cursor.fetchone()
    conn.close()

    if not row:
        return None

    return _row_to_dict(cursor, row)


def _row_to_dict(cursor: sqlite3.Cursor, row: sqlite3.Row) -> dict[str, Any]:
    """Convert a DB row to a dict keyed by column names."""
    return {desc[0]: row[i] for i, desc in enumerate(cursor.description)}


def query_employee_info(name_or_id: str) -> Optional[dict[str, Any]]:
    """Query basic employee info by name or employee_id."""
    return _resolve_employee(name_or_id)


def query_employee_by_id(emp_id: str) -> Optional[dict[str, Any]]:
    """Query employee by exact employee_id."""
    _validate_input(emp_id)
    if not _EMP_ID_PATTERN.match(emp_id):
        return None
    conn = _connect()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM employees WHERE employee_id = ? COLLATE NOCASE",
        (emp_id.upper(),),
    )
    row = cursor.fetchone()
    conn.close()
    if not row:
        return None
    return _row_to_dict(cursor, row)


def query_manager_of(name_or_id: str) -> Optional[dict[str, Any]]:
    """Query the manager of a given employee."""
    emp = _resolve_employee(name_or_id)
    if not emp or not emp.get("manager_id"):
        return None
    return query_employee_by_id(emp["manager_id"])


def query_projects_by_employee(name_or_id: str) -> list[dict[str, Any]]:
    """Query all projects an employee participates in, with roles."""
    emp = _resolve_employee(name_or_id)
    if not emp:
        return []
    emp_id = emp["employee_id"]
    conn = _connect()
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT p.project_id, p.name, p.status, pm.role, p.start_date, p.end_date
        FROM project_members pm
        JOIN projects p ON pm.project_id = p.project_id
        WHERE pm.employee_id = ?
        ORDER BY p.start_date
        """,
        (emp_id,),
    )
    rows = cursor.fetchall()
    conn.close()
    return [_row_to_dict(cursor, row) for row in rows]


def query_department_members(department: str) -> list[dict[str, Any]]:
    """Query active employees in a department."""
    _validate_input(department)
    conn = _connect()
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT employee_id, name, level, hire_date
        FROM employees
        WHERE department = ? COLLATE NOCASE AND status = 'active'
        ORDER BY hire_date
        """,
        (department,),
    )
    rows = cursor.fetchall()
    conn.close()
    return [_row_to_dict(cursor, row) for row in rows]


def query_department_count(department: str) -> int:
    """Count active employees in a department."""
    _validate_input(department)
    conn = _connect()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT COUNT(*) FROM employees WHERE department = ? COLLATE NOCASE AND status = 'active'",
        (department,),
    )
    count = cursor.fetchone()[0]
    conn.close()
    return count


def query_attendance(name_or_id: str, month: Optional[str] = None, status: Optional[str] = None) -> Union[list[dict[str, Any]], int]:
    """Query attendance records. If month is YYYY-MM, return count for that month+status."""
    emp = _resolve_employee(name_or_id)
    if not emp:
        return []
    emp_id = emp["employee_id"]
    conn = _connect()
    cursor = conn.cursor()

    if month and status:
        cursor.execute(
            "SELECT COUNT(*) FROM attendance WHERE employee_id = ? AND date LIKE ? AND status = ?",
            (emp_id, f"{month}%", status),
        )
        result = cursor.fetchone()[0]
        conn.close()
        return result

    cursor.execute(
        "SELECT date, status FROM attendance WHERE employee_id = ? ORDER BY date",
        (emp_id,),
    )
    rows = cursor.fetchall()
    conn.close()
    return [_row_to_dict(cursor, row) for row in rows]


def query_performance(name_or_id: str) -> list[dict[str, Any]]:
    """Query performance reviews for an employee."""
    emp = _resolve_employee(name_or_id)
    if not emp:
        return []
    emp_id = emp["employee_id"]
    conn = _connect()
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT year, quarter, kpi_score, grade
        FROM performance_reviews
        WHERE employee_id = ?
        ORDER BY year, quarter
        """,
        (emp_id,),
    )
    rows = cursor.fetchall()
    conn.close()
    return [_row_to_dict(cursor, row) for row in rows]


def query_avg_kpi(name_or_id: str) -> Optional[float]:
    """Query average KPI score for an employee."""
    emp = _resolve_employee(name_or_id)
    if not emp:
        return None
    emp_id = emp["employee_id"]
    conn = _connect()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT AVG(kpi_score) FROM performance_reviews WHERE employee_id = ?",
        (emp_id,),
    )
    result = cursor.fetchone()[0]
    conn.close()
    return round(result, 2) if result is not None else None


def query_all_active_projects() -> list[dict[str, Any]]:
    """Query all active (not completed/on_hold) projects with leads."""
    conn = _connect()
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT p.project_id, p.name, p.status, e.name as lead_name
        FROM projects p
        LEFT JOIN employees e ON p.lead_id = e.employee_id
        WHERE p.status IN ('active', 'planning')
        ORDER BY p.start_date
        """
    )
    rows = cursor.fetchall()
    conn.close()
    return [_row_to_dict(cursor, row) for row in rows]


def query_project_count_for_employee(name_or_id: str) -> int:
    """Count projects an employee participates in."""
    emp = _resolve_employee(name_or_id)
    if not emp:
        return 0
    emp_id = emp["employee_id"]
    conn = _connect()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT COUNT(*) FROM project_members WHERE employee_id = ?",
        (emp_id,),
    )
    result = cursor.fetchone()[0]
    conn.close()
    return result


def query_active_projects_by_department(department: str) -> list[dict[str, Any]]:
    """Query active/planning projects that have members from a given department."""
    _validate_input(department)
    conn = _connect()
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT DISTINCT p.project_id, p.name, p.status, e.name as lead_name
        FROM projects p
        JOIN project_members pm ON p.project_id = pm.project_id
        JOIN employees emp ON pm.employee_id = emp.employee_id
        LEFT JOIN employees e ON p.lead_id = e.employee_id
        WHERE p.status IN ('active', 'planning')
          AND emp.department = ? COLLATE NOCASE
          AND emp.status = 'active'
        ORDER BY p.start_date
        """,
        (department,),
    )
    rows = cursor.fetchall()
    conn.close()
    return [_row_to_dict(cursor, row) for row in rows]


def query_hire_duration_years(name_or_id: str) -> Optional[float]:
    """Calculate years since hire date (reference date: 2026-03-27)."""
    emp = _resolve_employee(name_or_id)
    if not emp or not emp.get("hire_date"):
        return None
    from datetime import date
    hire_date = date.fromisoformat(emp["hire_date"])
    ref_date = date(2026, 3, 27)
    delta = ref_date - hire_date
    return round(delta.days / 365.25, 1)
