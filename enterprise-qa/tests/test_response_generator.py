#!/usr/bin/env python3
"""Tests for response_generator module."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import response_generator as rg


def test_format_db_answer_employee():
    emp = {"name": "张三", "department": "研发部", "employee_id": "EMP-001"}
    result = rg.format_db_answer("张三的部门是什么？", emp, "employees")
    assert "研发部" in result
    assert "employees 表" in result


def test_format_db_answer_not_found():
    result = rg.format_db_answer("test", None, "employees")
    assert "未找到" in result


def test_format_db_answer_department_count():
    result = rg.format_db_answer("研发部有多少人？", 4, "employees")
    assert "4 人" in result
    assert "employees 表" in result


def test_format_db_answer_attendance():
    result = rg.format_db_answer("张三2月迟到几次？", 2, "attendance")
    assert "2 次" in result
    assert "attendance 表" in result


def test_format_kb_answer():
    results = [{"doc": "hr_policies.md", "section": "请假类型", "content": "年假规则"}]
    result = rg.format_kb_answer("年假怎么算？", results)
    assert "hr_policies.md" in result
    assert "请假类型" in result


def test_format_kb_answer_empty():
    result = rg.format_kb_answer("test", [])
    assert "未在知识库中找到" in result


def test_format_mixed_promotion():
    emp = {"name": "王五", "level": "P5", "employee_id": "EMP-003"}
    result = rg.format_mixed_promotion_answer("王五", emp, 2.2, 80.0, 1)
    assert "不符合" in result
    assert "performance_reviews 表" in result
    assert "[N]" in result


def test_format_sql_injection_response():
    result = rg.format_sql_injection_response()
    assert "安全" in result
    assert "拦截" in result


def test_format_not_found():
    result = rg.format_not_found("EMP-999")
    assert "EMP-999" in result
    assert "未找到" in result


def test_format_ambiguous_response():
    result = rg.format_ambiguous_response()
    assert "追问澄清" in result
