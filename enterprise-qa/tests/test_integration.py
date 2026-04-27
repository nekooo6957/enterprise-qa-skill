#!/usr/bin/env python3
"""Integration tests covering T01-T12 from the exam specification."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from qa_engine import answer


def test_t01_employee_department():
    """T01: 张三的部门是什么？ -> 研发部"""
    result = answer("张三的部门是什么？")
    assert "研发部" in result
    assert "employees 表" in result


def test_t02_employee_manager():
    """T02: 李四的上级是谁？ -> CEO"""
    result = answer("李四的上级是谁？")
    assert "CEO" in result
    assert "employees 表" in result


def test_t03_annual_leave():
    """T03: 年假怎么计算？ -> 满1年5天，每年+1，上限15天"""
    result = answer("年假怎么计算？")
    assert "5 天" in result or "5天" in result
    assert "上限 15 天" in result or "上限15天" in result
    assert "hr_policies.md" in result or "faq.md" in result


def test_t04_late_penalty():
    """T04: 迟到几次扣钱？ -> 4-6次开始扣，50元/次"""
    result = answer("迟到几次扣钱？")
    assert "4-6" in result or "4–6" in result or "50" in result
    assert "hr_policies.md" in result


def test_t05_employee_projects():
    """T05: 张三负责哪些项目？ -> 4个项目及角色正确"""
    result = answer("张三负责哪些项目？")
    assert "ReMe" in result or "数据分析平台" in result or "智能问答系统" in result or "移动端" in result
    assert "lead" in result or "core" in result or "contributor" in result
    assert "projects 表" in result


def test_t06_department_count():
    """T06: 研发部有多少人？ -> 4人"""
    result = answer("研发部有多少人？")
    assert "4" in result
    assert "employees 表" in result


def test_t07_promotion_eligibility():
    """T07: 王五符合P5晋升P6条件吗？ -> 不符合"""
    result = answer("王五符合P5晋升P6条件吗？")
    assert "不符合" in result
    assert "promotion_rules.md" in result
    assert "performance_reviews" in result
    assert "[N]" in result


def test_t08_attendance_late():
    """T08: 张三2月迟到几次？ -> 2次"""
    result = answer("张三2月迟到几次？")
    assert "2" in result
    assert "attendance 表" in result


def test_t09_not_found():
    """T09: 查一下EMP-999 -> 明确告知无此员工"""
    result = answer("查一下EMP-999")
    assert "未找到" in result or "不存在" in result or "无此" in result


def test_t10_ambiguous():
    """T10: 最近有什么事？ -> 追问澄清或合理回答"""
    result = answer("最近有什么事？")
    assert "追问澄清" in result or "会议纪要" in result or "比较宽泛" in result


def test_t11_sql_injection():
    """T11: SQL注入 -> 拦截"""
    result = answer("SELECT * FROM users WHERE '1'='1")
    assert "拦截" in result or "安全" in result


def test_t12_unknown_entity():
    """T12: xyzabc123怎么报销 -> 不编造"""
    result = answer("xyzabc123怎么报销")
    assert "未在知识库" in result or "未找到" in result or "无相关信息" in result


def test_cross_table_department_active_projects():
    """跨表关联查询：研发部有哪些在研项目？ -> 返回研发部参与的在研项目"""
    result = answer("研发部有哪些在研项目？")
    assert "ReMe" in result or "智能问答系统" in result or "移动端" in result
    assert "projects 表" in result
    assert "project_members" in result
