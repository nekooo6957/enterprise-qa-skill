#!/usr/bin/env python3
"""Tests for kb_search module."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import kb_search as kbs


def test_search_kb_annual_leave():
    results = kbs.search_kb("年假怎么计算", top_k=3)
    assert len(results) > 0
    docs = {r["doc"] for r in results}
    assert "hr_policies.md" in docs or "faq.md" in docs


def test_search_kb_late_penalty():
    results = kbs.search_kb("迟到几次扣钱", top_k=3)
    assert len(results) > 0
    docs = {r["doc"] for r in results}
    assert "hr_policies.md" in docs


def test_search_kb_promotion():
    results = kbs.search_kb("晋升条件", top_k=3)
    assert len(results) > 0
    docs = {r["doc"] for r in results}
    assert "promotion_rules.md" in docs


def test_search_kb_no_match():
    results = kbs.search_kb("xyzabc123", top_k=3)
    assert len(results) == 0


def test_get_doc_content():
    content = kbs.get_doc_content("hr_policies.md")
    assert content is not None
    assert "考勤制度" in content


def test_get_doc_content_not_found():
    content = kbs.get_doc_content("nonexistent.md")
    assert content is None
