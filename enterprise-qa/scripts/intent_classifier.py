#!/usr/bin/env python3
"""
Intent Classifier Module - Rule-based classification of user queries.

Determines whether a question targets the database, knowledge base, both, or is ambiguous/malicious.
"""

import re
from enum import Enum


class IntentType(Enum):
    DB_ONLY = "db_only"
    KB_ONLY = "kb_only"
    MIXED = "mixed"
    AMBIGUOUS = "ambiguous"
    SQL_INJECTION = "sql_injection"


# SQL injection patterns
_SQL_INJECTION_RE = re.compile(
    r"\b(SELECT|INSERT|DELETE|UPDATE|DROP|ALTER|CREATE|EXEC|UNION|TABLE|DATABASE)\b|(--)|(;)|(')|(\bOR\b\s+\d+\s*=\s*\d+)",
    re.IGNORECASE,
)

# DB-related keywords
_DB_KEYWORDS = [
    "部门", "邮箱", "上级", "经理", "领导", "主管",
    "项目", "负责", "参与", "成员",
    "迟到", "考勤", "出勤",
    "绩效", "KPI", "kpi", "考核", "评分", "得分",
    "人数", "多少人", "几个", "共有",
    "职级", "级别", "level", "P\\d",
    "入职", " hire ", "hire date",
    "状态", "active", "resigned", "离职",
]

# KB-related keywords
_KB_KEYWORDS = [
    "年假", "请假", "病假", "事假", "调休", "休假",
    "报销", "差旅", "招待", "财务",
    "晋升", "升职", "升级", "评定",
    "制度", "规定", "规则", "规范", "流程", "标准",
    "怎么", "如何", "多少天", "几次", "多少钱", "怎么算",
    "加班", "餐补", "打车", "福利",
    "技术栈", "框架", "工具", "开发流程", "代码规范",
    "全员大会", "会议纪要", "同步会", "allhands", "tech sync",
]

# Mixed query triggers (need both DB and KB)
_MIXED_TRIGGERS = [
    "符合晋升", "晋升条件", "能否晋升", "可以晋升",
    "符合.*条件", "满足.*条件",
]

# Ambiguous / vague queries
_AMBIGUOUS_TRIGGERS = [
    "最近有什么事", "最近", "有什么事", "发生了什么",
    "怎么样", "情况如何", "说说", "介绍一下",
]


def classify_intent(query: str) -> IntentType:
    """Classify user query intent.

    Returns IntentType enum value.
    """
    if not query or not isinstance(query, str):
        return IntentType.AMBIGUOUS

    q = query.strip()

    # 1. SQL injection detection (highest priority)
    if _SQL_INJECTION_RE.search(q):
        return IntentType.SQL_INJECTION

    # 2. Check mixed triggers
    for pattern in _MIXED_TRIGGERS:
        if re.search(pattern, q):
            return IntentType.MIXED

    # 3. Check ambiguous triggers
    for pattern in _AMBIGUOUS_TRIGGERS:
        if re.search(pattern, q):
            return IntentType.AMBIGUOUS

    # 4. Score DB vs KB keywords
    db_score = 0
    kb_score = 0

    for kw in _DB_KEYWORDS:
        if re.search(kw, q, re.IGNORECASE):
            db_score += 1

    for kw in _KB_KEYWORDS:
        if kw.lower() in q.lower():
            kb_score += 1

    # Special cases
    if re.search(r"项目.*负责|负责.*项目|参与.*项目", q):
        db_score += 2
    if re.search(r"研发部|产品部|市场部|管理层", q) and ("多少人" in q or "人数" in q or "几个" in q):
        db_score += 2
    if re.search(r"(EMP-\d+|张三|李四|王五|赵六|钱七|孙八|周九|吴十)", q) and re.search(r"迟到.*次|几次迟到", q):
        return IntentType.DB_ONLY
    if re.search(r"EMP-\d+", q, re.IGNORECASE):
        # Explicit employee ID lookup is DB query unless strong KB signals
        if kb_score == 0:
            return IntentType.DB_ONLY
        db_score += 2
    if re.search(r"(张三|李四|王五|赵六|钱七|孙八|周九|吴十)", q) and not kb_score:
        db_score += 2
    # Late penalty questions without specific employee are KB-only
    if "迟到" in q and ("扣" in q or "罚" in q) and not re.search(r"(EMP-\d+|张三|李四|王五|赵六|钱七|孙八|周九|吴十)", q):
        return IntentType.KB_ONLY

    if db_score > 0 and kb_score > 0:
        return IntentType.MIXED
    elif db_score > 0:
        return IntentType.DB_ONLY
    elif kb_score > 0:
        return IntentType.KB_ONLY
    else:
        return IntentType.AMBIGUOUS
