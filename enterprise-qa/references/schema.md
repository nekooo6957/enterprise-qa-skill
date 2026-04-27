# 数据库 Schema 参考

## 表结构概览

| 表名 | 用途 | 关键字段 |
|------|------|---------|
| employees | 员工信息 | employee_id, name, department, level, manager_id |
| projects | 项目记录 | project_id, name, lead_id, status, budget |
| project_members | 项目成员关联 | project_id, employee_id, role |
| attendance | 考勤记录 | employee_id, date, status |
| performance_reviews | 绩效考核 | employee_id, year, quarter, kpi_score, grade |

## 员工状态

- active: 在职
- on_leave: 休假中
- resigned: 已离职

## 项目状态

- planning: 规划中
- active: 进行中
- on_hold: 已暂停
- completed: 已完成

## 常用查询示例

```sql
-- 查询员工基本信息
SELECT * FROM employees WHERE employee_id = ?;

-- 查询员工上级
SELECT e.* FROM employees e
JOIN employees m ON e.manager_id = m.employee_id
WHERE e.employee_id = ?;

-- 查询员工参与的项目及角色
SELECT p.name, pm.role, p.status
FROM project_members pm
JOIN projects p ON pm.project_id = p.project_id
WHERE pm.employee_id = ?;

-- 查询部门人数
SELECT COUNT(*) FROM employees
WHERE department = ? AND status = 'active';

-- 查询某月迟到次数
SELECT COUNT(*) FROM attendance
WHERE employee_id = ? AND date LIKE '2026-02-%' AND status = 'late';

-- 查询平均 KPI
SELECT AVG(kpi_score) FROM performance_reviews WHERE employee_id = ?;
```

## 表关系

- employees.manager_id -> employees.employee_id (自关联)
- projects.lead_id -> employees.employee_id
- project_members.project_id -> projects.project_id
- project_members.employee_id -> employees.employee_id
- attendance.employee_id -> employees.employee_id
- performance_reviews.employee_id -> employees.employee_id
