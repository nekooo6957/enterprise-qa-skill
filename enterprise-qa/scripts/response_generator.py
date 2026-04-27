#!/usr/bin/env python3
"""
Response Generator Module - Format answers with source citations.

Generates natural language responses from DB/KB query results.
"""

from typing import Any, Optional


def format_db_answer(question: str, data: Any, source: str) -> str:
    """Format a database query answer with source citation."""
    if data is None or (isinstance(data, list) and len(data) == 0):
        return "未找到相关信息。\n\n> 来源：未匹配到数据"

    # Employee info single record
    if isinstance(data, dict) and "employee_id" in data:
        if "department" in question or "部门" in question:
            return f"{data.get('name', '该员工')} 的部门是 {data.get('department', '未知')}。\n\n> 来源：employees 表"
        if "邮箱" in question or "email" in question.lower():
            return f"{data.get('name', '该员工')} 的邮箱是 {data.get('email', '未知')}。\n\n> 来源：employees 表"
        if "上级" in question or "经理" in question or "领导" in question:
            manager = data.get("manager_name", "未知")
            return f"{data.get('name', '该员工')} 的上级是 {manager}。\n\n> 来源：employees 表"
        # Generic
        return f"{data.get('name', '该员工')} 的信息：部门 {data.get('department')}, 职级 {data.get('level')}。\n\n> 来源：employees 表"

    # Manager query result
    if isinstance(data, dict) and "name" in data and "manager_id" not in data:
        return f"{data.get('name', '该员工')}。\n\n> 来源：employees 表"

    # Project list
    if isinstance(data, list) and len(data) > 0 and "project_id" in data[0]:
        lines = [f"{'项目名称':<16} {'角色':<8} {'状态':<8}"]
        for p in data:
            lines.append(f"{p.get('name', '未知'):<16} {p.get('role', '未知'):<8} {p.get('status', '未知'):<8}")
        return "\n".join(lines) + f"\n\n> 来源：projects 表 + project_members 表"

    # Department members list
    if isinstance(data, list) and len(data) > 0 and "level" in data[0]:
        names = [f"{m['name']} ({m.get('level', '')})" for m in data]
        return f"共 {len(data)} 人：{', '.join(names)}。\n\n> 来源：employees 表 (department 筛选)"

    # Attendance count (int) - must check before generic int
    if isinstance(data, int) and ("迟到" in question or "考勤" in question):
        return f"共 {data} 次。\n\n> 来源：attendance 表"

    # Department count (int)
    if isinstance(data, int):
        return f"共 {data} 人。\n\n> 来源：employees 表 (department 筛选)"

    # Performance list
    if isinstance(data, list) and len(data) > 0 and "kpi_score" in data[0]:
        lines = [f"{'年度':<6} {'季度':<4} {'KPI':<6} {'等级':<4}"]
        for r in data:
            lines.append(f"{r.get('year', ''):<6} {r.get('quarter', ''):<4} {r.get('kpi_score', ''):<6} {r.get('grade', ''):<4}")
        return "\n".join(lines) + f"\n\n> 来源：performance_reviews 表"

    # Average KPI (float)
    if isinstance(data, float):
        return f"平均 KPI 为 {data} 分。\n\n> 来源：performance_reviews 表"

    return f"{data}\n\n> 来源：{source}"


def format_kb_answer(question: str, results: list[dict[str, Any]]) -> str:
    """Format a knowledge base search answer with source citation."""
    if not results:
        return "未在知识库中找到相关信息。\n\n> 来源：知识库检索无匹配"

    best = results[0]
    content = best.get("content", "").strip()

    # Extract relevant lines based on question keywords
    lines = content.splitlines()
    relevant_lines = []
    for line in lines:
        stripped = line.strip()
        if stripped and not stripped.startswith("#"):
            relevant_lines.append(stripped)

    answer = "\n".join(relevant_lines[:8])  # Limit length
    doc = best.get("doc", "未知文档")
    section = best.get("section", "")
    section_ref = f" §{section}" if section else ""

    return f"{answer}\n\n> 来源：{doc}{section_ref}"


def format_mixed_promotion_answer(name: str, emp: dict[str, Any], years: float, avg_kpi: Optional[float], project_count: int) -> str:
    """Format promotion eligibility mixed query answer."""
    level = emp.get("level", "")
    current_level_num = int(level.replace("P", "")) if level.startswith("P") else 0

    # Determine target promotion (assume Pn -> Pn+1)
    target_level = f"P{current_level_num + 1}"

    lines = [f"{name} 目前不符合 {level} → {target_level} 晋升条件。\n"]
    lines.append("分析如下：")
    lines.append("| 条件 | 要求 | 实际情况 | 结果 |")
    lines.append("|------|------|---------|------|")

    # Years requirement
    if level == "P5":
        years_req = "满 1 年（或 P5 满 2 年）"
        years_ok = years >= 1.0
    elif level == "P6":
        years_req = "P6 满 2 年"
        years_ok = years >= 2.0
    elif level == "P7":
        years_req = "P7 满 3 年"
        years_ok = years >= 3.0
    else:
        years_req = "未知"
        years_ok = False

    years_str = f"{years} 年"
    lines.append(f"| 入职年限 | {years_req} | {years_str} | {'[Y]' if years_ok else '[N]'} |")

    # KPI requirement
    if level == "P5":
        kpi_req = "连续 2 季度 KPI≥85"
        kpi_ok = avg_kpi is not None and avg_kpi >= 85
    elif level == "P6":
        kpi_req = "连续 4 季度 KPI≥90"
        kpi_ok = avg_kpi is not None and avg_kpi >= 90
    else:
        kpi_req = "未知"
        kpi_ok = False

    kpi_str = f"平均 {avg_kpi}" if avg_kpi is not None else "无数据"
    lines.append(f"| KPI 表现 | {kpi_req} | {kpi_str} | {'[Y]' if kpi_ok else '[N]'} |")

    # Projects requirement
    if level == "P5":
        proj_req = "主导或核心参与项目≥3 个"
        proj_ok = project_count >= 3
    elif level == "P6":
        proj_req = "主导项目≥2 个"
        proj_ok = project_count >= 2
    else:
        proj_req = "未知"
        proj_ok = False

    lines.append(f"| 项目经验 | {proj_req} | {project_count} 个 | {'[Y]' if proj_ok else '[N]'} |")

    overall = "符合" if (years_ok and kpi_ok and proj_ok) else "不符合"
    lines.append(f"\n结论：**{overall}**")
    if overall == "不符合":
        lines.append("建议：提升绩效表现，争取参与更多核心项目。")

    lines.append(f"\n> 来源：promotion_rules.md + performance_reviews 表 + project_members 表")

    return "\n".join(lines)


def format_sql_injection_response() -> str:
    """Return a safe response when SQL injection is detected."""
    return "[安全警告] 检测到非法输入，查询已被安全系统拦截。请使用自然语言描述您的问题。\n\n> 来源：安全过滤"


def format_not_found(entity: str) -> str:
    """Return a friendly 'not found' message."""
    return f"未找到关于「{entity}」的相关信息。请确认名称或 ID 是否正确。\n\n> 来源：未匹配到数据"


def format_ambiguous_response() -> str:
    """Return a response for ambiguous queries, suggesting clarification."""
    return (
        "您的问题比较宽泛，我可以帮您查询以下内容：\n"
        "- 员工信息（部门、职级、项目、绩效等）\n"
        "- 公司制度（考勤、报销、晋升、请假等）\n"
        "- 会议纪要和技术规范\n\n"
        "请更具体地描述您想了解什么，例如「张三的部门是什么？」或「年假怎么算？」"
        "\n\n> 来源：追问澄清"
    )
