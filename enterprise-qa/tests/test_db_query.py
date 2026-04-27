#!/usr/bin/env python3
"""Tests for db_query module."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import db_query as dq


def test_query_employee_info_found():
    emp = dq.query_employee_info("张三")
    assert emp is not None
    assert emp["name"] == "张三"
    assert emp["department"] == "研发部"
    assert emp["level"] == "P6"


def test_query_employee_info_by_id():
    emp = dq.query_employee_info("EMP-001")
    assert emp is not None
    assert emp["name"] == "张三"


def test_query_employee_info_not_found():
    emp = dq.query_employee_info("EMP-999")
    assert emp is None


def test_query_manager_of():
    manager = dq.query_manager_of("张三")
    assert manager is not None
    assert manager["name"] == "CEO"


def test_query_projects_by_employee():
    projects = dq.query_projects_by_employee("张三")
    assert len(projects) == 4
    roles = {p["role"] for p in projects}
    assert roles == {"lead", "core", "contributor"}


def test_query_department_members():
    members = dq.query_department_members("研发部")
    assert len(members) == 4
    names = {m["name"] for m in members}
    assert names == {"张三", "李四", "钱七", "周九"}


def test_query_department_count():
    count = dq.query_department_count("研发部")
    assert count == 4


def test_query_attendance_late_count():
    count = dq.query_attendance("张三", month="2026-02", status="late")
    assert count == 2


def test_query_performance():
    perf = dq.query_performance("张三")
    assert len(perf) == 4
    assert perf[0]["grade"] == "A"


def test_query_avg_kpi():
    avg = dq.query_avg_kpi("王五")
    assert avg == 80.0


def test_query_project_count():
    count = dq.query_project_count_for_employee("王五")
    assert count == 1


def test_query_hire_duration():
    years = dq.query_hire_duration_years("张三")
    assert years > 2.5


def test_sql_injection_blocked():
    try:
        dq._validate_input("SELECT * FROM employees")
        assert False, "Should have raised ValueError"
    except ValueError:
        pass


def test_query_all_active_projects():
    projects = dq.query_all_active_projects()
    assert len(projects) >= 2
