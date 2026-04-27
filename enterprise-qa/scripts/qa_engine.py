#!/usr/bin/env python3
"""
QA Engine - Main orchestrator for enterprise QA skill.

Integrates intent classification, database queries, knowledge base search,
and response generation into a unified workflow.

Usage:
    python scripts/qa_engine.py "张三的部门是什么？"
"""

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Optional, Union

# Add scripts directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from db_query import (
    query_employee_info,
    query_manager_of,
    query_projects_by_employee,
    query_department_members,
    query_department_count,
    query_attendance,
    query_performance,
    query_avg_kpi,
    query_project_count_for_employee,
    query_hire_duration_years,
    query_all_active_projects,
    query_active_projects_by_department,
)
from kb_search import search_kb
from intent_classifier import classify_intent, IntentType
from response_generator import (
    format_db_answer,
    format_kb_answer,
    format_mixed_promotion_answer,
    format_sql_injection_response,
    format_not_found,
    format_ambiguous_response,
)


def _extract_employee_name(query: str) -> Optional[str]:
    """Extract employee name or ID from query."""
    # Try EMP-ID pattern first
    m = re.search(r"EMP-\d+", query, re.IGNORECASE)
    if m:
        return m.group(0).upper()
    # Try known names
    known_names = ["张三", "李四", "王五", "赵六", "钱七", "孙八", "周九", "吴十", "CEO"]
    for name in known_names:
        if name in query:
            return name
    return None


def _extract_department(query: str) -> Optional[str]:
    """Extract department name from query."""
    depts = ["研发部", "产品部", "市场部", "管理层"]
    for d in depts:
        if d in query:
            return d
    return None


def _extract_month(query: str) -> Optional[str]:
    """Extract month in YYYY-MM format."""
    m = re.search(r"(\d{4})\s*年\s*(\d{1,2})\s*月", query)
    if m:
        return f"{m.group(1)}-{int(m.group(2)):02d}"
    # Simple month reference
    if "2月" in query or "二月" in query:
        return "2026-02"
    if "3月" in query or "三月" in query:
        return "2026-03"
    return None


def answer(question: str, output_json: bool = False) -> Union[dict[str, str], str]:
    """Main entry point: process a question and return the answer.

    Args:
        question: Natural language query from user.
        output_json: If True, return a JSON-serializable dict.

    Returns:
        Answer string or dict with 'answer' and 'sources' keys.
    """
    intent = classify_intent(question)

    # Handle SQL injection
    if intent == IntentType.SQL_INJECTION:
        result = format_sql_injection_response()
        if output_json:
            return {"answer": result, "sources": "安全过滤", "intent": "sql_injection"}
        return result

    # Handle ambiguous
    if intent == IntentType.AMBIGUOUS:
        result = format_ambiguous_response()
        if output_json:
            return {"answer": result, "sources": "追问澄清", "intent": "ambiguous"}
        return result

    # Pure KB query
    if intent == IntentType.KB_ONLY:
        kb_results = search_kb(question, top_k=3)
        result = format_kb_answer(question, kb_results)
        if output_json:
            sources = [f"{r['doc']} §{r['section']}" for r in kb_results]
            return {"answer": result, "sources": "; ".join(sources) if sources else "知识库", "intent": "kb_only"}
        return result

    # Pure DB query
    if intent == IntentType.DB_ONLY:
        answer_text = _handle_db_query(question)
        if output_json:
            return {"answer": answer_text, "sources": "database", "intent": "db_only"}
        return answer_text

    # Mixed query
    if intent == IntentType.MIXED:
        answer_text = _handle_mixed_query(question)
        if output_json:
            return {"answer": answer_text, "sources": "database + knowledge_base", "intent": "mixed"}
        return answer_text

    # Fallback
    result = format_ambiguous_response()
    if output_json:
        return {"answer": result, "sources": "追问澄清", "intent": "ambiguous"}
    return result


def _handle_db_query(question: str) -> str:
    """Handle database-only queries."""
    emp_name = _extract_employee_name(question)
    dept = _extract_department(question)
    month = _extract_month(question)

    # Employee basic info
    if emp_name and ("部门" in question or "邮箱" in question or "职级" in question):
        emp = query_employee_info(emp_name)
        if not emp:
            return format_not_found(emp_name)
        if "部门" in question:
            return format_db_answer(question, emp, "employees")
        if "邮箱" in question:
            return format_db_answer(question, emp, "employees")
        return format_db_answer(question, emp, "employees")

    # Manager query
    if emp_name and ("上级" in question or "经理" in question or "领导" in question):
        emp = query_employee_info(emp_name)
        if not emp:
            return format_not_found(emp_name)
        manager = query_manager_of(emp_name)
        if manager:
            return f"{emp.get('name', emp_name)} 的上级是 {manager.get('name', '未知')}。\n\n> 来源：employees 表"
        return f"{emp.get('name', emp_name)} 没有上级记录（可能是最高管理层）。\n\n> 来源：employees 表"

    # Projects query
    if emp_name and ("项目" in question or "负责" in question or "参与" in question):
        projects = query_projects_by_employee(emp_name)
        if not projects:
            emp = query_employee_info(emp_name)
            if not emp:
                return format_not_found(emp_name)
            return f"{emp.get('name', emp_name)} 暂未参与任何项目。\n\n> 来源：project_members 表"
        return format_db_answer(question, projects, "projects + project_members")

    # Cross-table: department active projects
    if dept and ("在研" in question or "进行" in question):
        projects = query_active_projects_by_department(dept)
        if projects:
            lines = [f"{'项目名称':<16} {'负责人':<8} {'状态':<8}"]
            for p in projects:
                lines.append(f"{p.get('name', '未知'):<16} {p.get('lead_name', '未知'):<8} {p.get('status', '未知'):<8}")
            return "\n".join(lines) + "\n\n> 来源：projects 表 + project_members 表 + employees 表"
        return f"{dept} 暂无任何在研项目。\n\n> 来源：projects 表"

    # Department count
    if dept and ("多少" in question or "人数" in question or "几个" in question):
        count = query_department_count(dept)
        members = query_department_members(dept)
        names = [m["name"] for m in members]
        return f"{dept} 共 {count} 人（{', '.join(names)}）。\n\n> 来源：employees 表 (department 筛选)"

    # Department members list
    if dept:
        members = query_department_members(dept)
        return format_db_answer(question, members, "employees")

    # Attendance / late count
    if emp_name and ("迟到" in question or "考勤" in question):
        emp = query_employee_info(emp_name)
        if not emp:
            return format_not_found(emp_name)
        target_month = month or "2026-02"
        late_count = query_attendance(emp_name, month=target_month, status="late")
        return format_db_answer(question, late_count, "attendance")

    # Performance / KPI
    if emp_name and ("绩效" in question or "KPI" in question or "kpi" in question.lower()):
        emp = query_employee_info(emp_name)
        if not emp:
            return format_not_found(emp_name)
        perf = query_performance(emp_name)
        return format_db_answer(question, perf, "performance_reviews")

    # Active projects
    if "在研" in question or "进行" in question:
        projects = query_all_active_projects()
        return format_db_answer(question, projects, "projects")

    # Generic employee lookup by ID
    if re.search(r"EMP-\d+", question, re.IGNORECASE):
        emp_id = re.search(r"EMP-\d+", question, re.IGNORECASE).group(0).upper()
        emp = query_employee_info(emp_id)
        if not emp:
            return format_not_found(emp_id)
        return f"{emp.get('name', '该员工')}，部门：{emp.get('department', '未知')}，职级：{emp.get('level', '未知')}，状态：{emp.get('status', '未知')}。\n\n> 来源：employees 表"

    # Fallback to KB search if DB yields nothing
    kb_results = search_kb(question, top_k=2)
    if kb_results:
        return format_kb_answer(question, kb_results)

    return format_ambiguous_response()


def _handle_mixed_query(question: str) -> str:
    """Handle mixed DB + KB queries (e.g., promotion eligibility)."""
    emp_name = _extract_employee_name(question)

    # Promotion eligibility
    if emp_name and ("晋升" in question or "条件" in question):
        emp = query_employee_info(emp_name)
        if not emp:
            return format_not_found(emp_name)
        years = query_hire_duration_years(emp_name) or 0.0
        avg_kpi = query_avg_kpi(emp_name)
        proj_count = query_project_count_for_employee(emp_name)
        return format_mixed_promotion_answer(
            emp.get("name", emp_name), emp, years, avg_kpi, proj_count
        )

    # Late + policy (e.g., "迟到几次扣钱")
    if "迟到" in question and ("扣" in question or "罚" in question):
        kb_results = search_kb(question, top_k=2)
        return format_kb_answer(question, kb_results)

    # Default: try KB first, then DB
    kb_results = search_kb(question, top_k=2)
    if kb_results:
        return format_kb_answer(question, kb_results)

    return _handle_db_query(question)


def main():
    parser = argparse.ArgumentParser(description="Enterprise QA Engine")
    parser.add_argument("question", nargs="?", help="Question to ask")
    parser.add_argument("--json", action="store_true", help="Output JSON format")
    args = parser.parse_args()

    if not args.question:
        # Read from stdin if no positional argument
        if sys.stdin.isatty():
            print("Usage: python qa_engine.py '你的问题'")
            sys.exit(1)
        args.question = sys.stdin.read().strip()

    result = answer(args.question, output_json=args.json)
    if args.json and isinstance(result, dict):
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(result)


if __name__ == "__main__":
    main()
