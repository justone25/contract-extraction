# 数据源重复问题分析与解决方案

## 问题描述

在规则引擎中，`rule_data_sources` 表经常出现重复数据，同一个规则的同一个数据源会被插入多次。

## 根本原因分析

### 1. 缺少唯一约束

**问题**:
```sql
CREATE TABLE rule_data_sources (
    id BIGSERIAL PRIMARY KEY,
    rule_id VARCHAR(50) NOT NULL,
    alias VARCHAR(100) NOT NULL,
    ...
);
```

- 表只有主键 `id`（自增）
- **没有任何唯一约束**来防止重复
- 允许完全相同的 `(rule_id, alias)` 组合多次插入

### 2. ON CONFLICT 无效

**问题**:
```sql
INSERT INTO rule_data_sources (...)
VALUES (...)
ON CONFLICT DO NOTHING;  -- ❌ 永远不会触发！
```

- `ON CONFLICT` 需要唯一约束或唯一索引才能工作
- 没有约束时，`ON CONFLICT` 子句被忽略
- 每次执行都会插入新记录

### 3. 多次执行初始化脚本

**场景**:
- 手动执行 `data.sql`
- 重启服务时 `DatabaseInitializer` 再次执行
- 测试脚本多次运行
- 数据清理后重新初始化

## 解决方案

### 1. 添加唯一约束

```sql
ALTER TABLE rule_data_sources 
ADD CONSTRAINT unique_rule_alias UNIQUE (rule_id, alias);
```

**原理**:
- 确保同一规则的同一别名只能有一个数据源
- 防止重复插入
- 使 `ON CONFLICT` 生效

### 2. 更新 schema.sql

```sql
CREATE TABLE IF NOT EXISTS rule_data_sources (
    id BIGSERIAL PRIMARY KEY,
    rule_id VARCHAR(50) NOT NULL,
    source_type VARCHAR(50) NOT NULL,
    field_name VARCHAR(100),
    alias VARCHAR(100) NOT NULL,
    system_name VARCHAR(100),
    method_name VARCHAR(100),
    params JSONB,
    extract_field VARCHAR(100),
    sort_order INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (rule_id) REFERENCES rules(rule_id) ON DELETE CASCADE,
    -- ✅ 添加唯一约束
    CONSTRAINT unique_rule_alias UNIQUE (rule_id, alias)
);
```

### 3. 更新 data.sql

```sql
INSERT INTO rule_data_sources (rule_id, source_type, field_name, alias, sort_order)
VALUES 
    ('R1', 'contract', 'loan_amount', 'contract_amount', 1),
    ('R1', 'contract', 'voucher_amount', 'voucher_amount', 3)
-- ✅ 指定冲突列
ON CONFLICT (rule_id, alias) DO NOTHING;
```

### 4. 清理现有重复数据

```sql
-- 删除重复记录（保留 id 最小的）
DELETE FROM rule_data_sources a USING rule_data_sources b
WHERE a.id > b.id 
  AND a.rule_id = b.rule_id 
  AND a.alias = b.alias;
```

## 验证

### 测试唯一约束

```sql
-- 尝试插入重复数据（应该失败）
INSERT INTO rule_data_sources (rule_id, source_type, field_name, alias, sort_order)
VALUES ('R1', 'contract', 'loan_amount', 'contract_amount', 1);

-- 结果：
-- ERROR: duplicate key value violates unique constraint "unique_rule_alias"
-- DETAIL: Key (rule_id, alias)=(R1, contract_amount) already exists.
```

### 测试 ON CONFLICT

```sql
-- 使用 ON CONFLICT 插入（应该被忽略）
INSERT INTO rule_data_sources (rule_id, source_type, field_name, alias, sort_order)
VALUES ('R1', 'contract', 'loan_amount', 'contract_amount', 1)
ON CONFLICT (rule_id, alias) DO NOTHING;

-- 结果：INSERT 0 0（0 行被插入）
```

### 验证数据完整性

```sql
-- 检查是否有重复
SELECT rule_id, alias, COUNT(*) as count 
FROM rule_data_sources 
GROUP BY rule_id, alias 
HAVING COUNT(*) > 1;

-- 结果：0 rows（没有重复）
```

## 最佳实践

### 1. 数据库设计

- ✅ 为所有可能重复的数据添加唯一约束
- ✅ 使用复合唯一约束（多列组合）
- ✅ 在表创建时就定义约束，而不是事后添加

### 2. 数据插入

- ✅ 使用 `ON CONFLICT` 处理重复
- ✅ 明确指定冲突列：`ON CONFLICT (col1, col2)`
- ✅ 选择合适的冲突处理策略：
  - `DO NOTHING` - 忽略重复
  - `DO UPDATE SET ...` - 更新现有记录

### 3. 初始化脚本

- ✅ 使用幂等性设计（可重复执行）
- ✅ 检查数据是否已存在
- ✅ 使用事务确保原子性

### 4. 测试

- ✅ 测试重复插入场景
- ✅ 验证约束是否生效
- ✅ 检查数据完整性

## 影响范围

### 已修复的文件

1. `schema.sql` - 添加唯一约束
2. `data.sql` - 更新 ON CONFLICT 子句
3. 数据库 - 添加约束并清理重复数据

### 不需要修改的代码

- Java 代码无需修改
- API 端点无需修改
- 业务逻辑无需修改

## 预防措施

### 1. 代码审查

- 检查所有表是否有适当的唯一约束
- 验证 INSERT 语句是否使用 ON CONFLICT

### 2. 数据库迁移

- 使用版本化的数据库迁移工具（如 Flyway, Liquibase）
- 每次修改都创建新的迁移脚本
- 不要直接修改已执行的脚本

### 3. 监控

- 定期检查数据重复
- 监控数据库约束违规
- 记录初始化脚本执行日志

## 总结

**问题**: 数据源表缺少唯一约束，导致重复数据

**原因**: 
1. 表结构设计不完善
2. ON CONFLICT 无法生效
3. 多次执行初始化脚本

**解决**: 
1. ✅ 添加 `UNIQUE (rule_id, alias)` 约束
2. ✅ 更新 `ON CONFLICT` 子句
3. ✅ 清理现有重复数据

**结果**: 
- 数据源不再重复
- 初始化脚本可安全重复执行
- 数据完整性得到保证

