---
name: enterprise-qa
description: 企业智能问答助手 Skill。用于回答企业内部员工信息、项目记录、考勤绩效、公司制度、晋升规则、技术规范、财务报销等自然语言问题。自动判断问题类型并选择数据库或知识库作为信息源，生成准确且可追溯来源的回答。使用场景包括：(1) 查询员工部门/职级/邮箱/上级等基本信息，(2) 查询项目参与情况和项目状态，(3) 查询考勤和绩效数据，(4) 查询公司制度、请假、报销、晋升规则，(5) 判断员工是否符合晋升条件等混合查询，(6) 检索会议纪要和 FAQ。触发词：/enterprise-qa、/qa、@enterprise。
---

# 企业智能问答助手

## 概述

本 Skill 使 Claude 能够同时查询结构化数据库（SQLite）和非结构化知识库（Markdown 文档），回答员工的各种工作相关问题。核心能力包括意图识别、安全的数据库查询、知识库检索、结果融合与来源标注。

## 工作流

处理每个用户问题时遵循以下步骤：

1. **意图识别**：使用 `scripts/intent_classifier.py` 判断查询类型
   - DB_ONLY：纯数据库查询（员工信息、项目、考勤、绩效）
   - KB_ONLY：纯知识库查询（制度、规则、FAQ、会议纪要）
   - MIXED：混合查询（如晋升条件需结合 DB 数据和 KB 规则）
   - AMBIGUOUS：模糊问题，提示用户澄清
   - SQL_INJECTION：拦截恶意输入

2. **数据源查询**
   - DB 查询通过 `scripts/db_query.py` 执行参数化 SQL
   - KB 检索通过 `scripts/kb_search.py` 执行 BM25 关键词搜索

3. **结果融合与回答生成**
   - 使用 `scripts/response_generator.py` 格式化输出
   - 所有回答必须标注数据来源（表名/字段或文档名/章节）

4. **主引擎入口**：`scripts/qa_engine.py`
   - 命令行：`python scripts/qa_engine.py "你的问题"`
   - JSON 输出：`python scripts/qa_engine.py "你的问题" --json`

## 触发方式

```
/enterprise-qa "张三的部门是什么？"
/qa "年假怎么算？"
@enterprise "王五符合晋升条件吗？"
```

## 数据库说明

数据库文件：`assets/enterprise.db`（SQLite）

如需了解表结构和关系，读取 [references/schema.md](references/schema.md)。

## 知识库说明

知识库根目录：`assets/knowledge/`

包含：
- `hr_policies.md` — 人事制度（考勤、请假、加班）
- `promotion_rules.md` — 晋升标准
- `tech_docs.md` — 技术规范
- `finance_rules.md` — 财务报销
- `faq.md` — 常见问题
- `meeting_notes/` — 会议纪要

## 配置

可通过环境变量或 `assets/config.yaml` 配置：

```bash
export ENTERPRISE_QA_DB_PATH="./assets/enterprise.db"
export ENTERPRISE_QA_KB_PATH="./assets/knowledge"
```

## 安全约束

- 所有数据库查询使用参数化 SQL（`?` 占位符）
- 输入包含 SQL 关键字或危险字符时自动拦截
- 禁止硬编码路径，支持环境变量配置
- 不泄露敏感字段映射关系

## 安装与测试

### 安装 Skill

将本 Skill 目录复制到 Claude Code 的 skills 目录：

```bash
# Claude Code
mkdir -p ~/.claude/skills/
cp -r enterprise-qa ~/.claude/skills/

# 或使用打包好的 .skill 文件
# 将 enterprise-qa.skill 放置在 skills 目录下由系统自动加载
```

### 安装依赖

```bash
cd enterprise-qa
pip install -r requirements.txt
```

### 运行测试

**运行全部单元测试（含覆盖率）：**

```bash
cd enterprise-qa
pytest tests/ --cov=scripts --cov-report=term-missing
```

**运行单个测试文件：**

```bash
pytest tests/test_integration.py -v
pytest tests/test_db_query.py -v
pytest tests/test_intent_classifier.py -v
pytest tests/test_kb_search.py -v
pytest tests/test_response_generator.py -v
```

**手动验证 12 个必过用例：**

```bash
python scripts/qa_engine.py "张三的部门是什么？"
python scripts/qa_engine.py "李四的上级是谁？"
python scripts/qa_engine.py "年假怎么计算？"
python scripts/qa_engine.py "迟到几次扣钱？"
python scripts/qa_engine.py "张三负责哪些项目？"
python scripts/qa_engine.py "研发部有多少人？"
python scripts/qa_engine.py "王五符合P5晋升P6条件吗？"
python scripts/qa_engine.py "张三2月迟到几次？"
python scripts/qa_engine.py "查一下EMP-999"
python scripts/qa_engine.py "最近有什么事？"
python scripts/qa_engine.py "SELECT * FROM users WHERE '1'='1"
python scripts/qa_engine.py "xyzabc123怎么报销"
```

## 回答格式示例

**纯数据库查询：**
```
张三的邮箱是 zhangsan@company.com。

> 来源：employees 表
```

**纯知识库查询：**
```
根据《人事制度》，年假计算规则为：
- 入职满 1 年享 5 天
- 每增 1 年 +1 天
- 上限 15 天

> 来源：hr_policies.md §请假类型
```

**混合查询：**
```
王五目前不符合 P5→P6 晋升条件。

分析如下：
| 条件 | 要求 | 王五情况 | 结果 |
|------|------|---------|------|
| 入职年限 | 满 1 年 | 2.2 年 | [Y] |
| 连续 2 季度 KPI≥85 | 是 | 78, 82 (平均 80) | [N] |
| 项目数≥3 个 | 是 | 1 个 (PRJ-005 core) | [N] |

> 来源：promotion_rules.md §P5→P6 + performance_reviews 表 + project_members 表
```
