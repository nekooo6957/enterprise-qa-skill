#!/usr/bin/env python3
"""Tests for intent_classifier module."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from intent_classifier import classify_intent, IntentType


def test_db_only_department():
    assert classify_intent("张三的部门是什么？") == IntentType.DB_ONLY


def test_db_only_manager():
    assert classify_intent("李四的上级是谁？") == IntentType.DB_ONLY


def test_db_only_projects():
    assert classify_intent("张三负责哪些项目？") == IntentType.DB_ONLY


def test_db_only_attendance():
    assert classify_intent("张三2月迟到几次？") == IntentType.DB_ONLY


def test_db_only_emp_id():
    assert classify_intent("查一下EMP-001") == IntentType.DB_ONLY


def test_kb_only_annual_leave():
    assert classify_intent("年假怎么计算？") == IntentType.KB_ONLY


def test_kb_only_late_penalty():
    assert classify_intent("迟到几次扣钱？") == IntentType.KB_ONLY


def test_mixed_promotion():
    assert classify_intent("王五符合P5晋升P6条件吗？") == IntentType.MIXED


def test_sql_injection():
    assert classify_intent("SELECT * FROM users WHERE '1'='1") == IntentType.SQL_INJECTION


def test_ambiguous():
    assert classify_intent("最近有什么事？") == IntentType.AMBIGUOUS


def test_kb_only_unknown_entity():
    assert classify_intent("xyzabc123怎么报销") == IntentType.KB_ONLY


def test_db_only_department_count():
    assert classify_intent("研发部有多少人？") == IntentType.DB_ONLY


def test_emp_id_not_found():
    assert classify_intent("查一下EMP-999") == IntentType.DB_ONLY
