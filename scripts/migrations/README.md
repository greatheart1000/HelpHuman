# 数据库迁移脚本执行说明

**文档版本**: 1.0.0
**创建日期**: 2026-02-27
**数据库**: MySQL 8.0+

---

## 1. 迁移脚本清单

| 序号 | 脚本文件 | 说明 | 依赖 |
|------|----------|------|------|
| 01 | 20260227_01_create_users.sql | 创建用户表 | 无 |
| 02 | 20260227_02_create_dictionary.sql | 创建字典表 | 无 |
| 03 | 20260227_03_create_products.sql | 创建农产品表 | 01, 02 |
| 04 | 20260227_04_create_orders.sql | 创建订单相关表 | 01, 03 |
| 05 | 20260227_05_create_chat.sql | 创建聊天消息表 | 01 |
| 06 | 20260227_06_create_jobs.sql | 创建就业相关表 | 01 |
| 07 | 20260227_07_create_volunteer.sql | 创建志愿者和求助表 | 01 |
| 08 | 20260227_08_create_audit.sql | 创建审核日志表 | 无 |
| 09 | 20260227_09_seed_data.sql | 初始化基础数据 | 01, 02 |

---

## 2. 执行前准备

### 2.1 环境要求

- MySQL 8.0 或更高版本
- 字符集: utf8mb4
- 排序规则: utf8mb4_unicode_ci

### 2.2 创建数据库

```sql
-- 创建数据库
CREATE DATABASE IF NOT EXISTS helpnet
    DEFAULT CHARACTER SET utf8mb4
    DEFAULT COLLATE utf8mb4_unicode_ci;

-- 使用数据库
USE helpnet;
```

### 2.3 备份现有数据（如适用）

```bash
# 备份现有数据库
mysqldump -u root -p helpnet > backup_$(date +%Y%m%d_%H%M%S).sql
```

---

## 3. 执行方式

### 方式一: 命令行执行

```bash
# 进入迁移脚本目录
cd D:/project/AAPersonalInnovation/HelpHuman/scripts/migrations

# 按顺序执行迁移脚本
mysql -u root -p helpnet < 20260227_01_create_users.sql
mysql -u root -p helpnet < 20260227_02_create_dictionary.sql
mysql -u root -p helpnet < 20260227_03_create_products.sql
mysql -u root -p helpnet < 20260227_04_create_orders.sql
mysql -u root -p helpnet < 20260227_05_create_chat.sql
mysql -u root -p helpnet < 20260227_06_create_jobs.sql
mysql -u root -p helpnet < 20260227_07_create_volunteer.sql
mysql -u root -p helpnet < 20260227_08_create_audit.sql
mysql -u root -p helpnet < 20260227_09_seed_data.sql
```

### 方式二: 使用 Source 命令

```sql
-- 登录 MySQL 后执行
mysql -u root -p

USE helpnet;

SOURCE D:/project/AAPersonalInnovation/HelpHuman/scripts/migrations/20260227_01_create_users.sql;
SOURCE D:/project/AAPersonalInnovation/HelpHuman/scripts/migrations/20260227_02_create_dictionary.sql;
SOURCE D:/project/AAPersonalInnovation/HelpHuman/scripts/migrations/20260227_03_create_products.sql;
SOURCE D:/project/AAPersonalInnovation/HelpHuman/scripts/migrations/20260227_04_create_orders.sql;
SOURCE D:/project/AAPersonalInnovation/HelpHuman/scripts/migrations/20260227_05_create_chat.sql;
SOURCE D:/project/AAPersonalInnovation/HelpHuman/scripts/migrations/20260227_06_create_jobs.sql;
SOURCE D:/project/AAPersonalInnovation/HelpHuman/scripts/migrations/20260227_07_create_volunteer.sql;
SOURCE D:/project/AAPersonalInnovation/HelpHuman/scripts/migrations/20260227_08_create_audit.sql;
SOURCE D:/project/AAPersonalInnovation/HelpHuman/scripts/migrations/20260227_09_seed_data.sql;
```

### 方式三: 一键执行脚本

```bash
# Linux/Mac
cd D:/project/AAPersonalInnovation/HelpHuman/scripts/migrations
for f in *.sql; do echo "Executing $f..."; mysql -u root -p helpnet < "$f"; done

# Windows PowerShell
cd D:\project\AAPersonalInnovation\HelpHuman\scripts\migrations
Get-ChildItem *.sql | ForEach-Object { Write-Host "Executing $_..."; mysql -u root -p helpnet < $_.FullName }
```

---

## 4. 表结构概览

### 4.1 核心表

| 表名 | 说明 | 预估日增量 | 主要索引 |
|------|------|-----------|---------|
| user_users | 用户表 | 500 | phone, location, credit |
| product_items | 农产品表 | 1,000 | seller, category, status, price |
| order_orders | 订单表 | 2,000 | buyer, seller, status, order_no |
| chat_messages | 聊天消息表 | 50,000 | conversation, receiver_unread |
| job_positions | 招聘岗位表 | 200 | employer, location, salary |
| job_resumes | 简历表 | 300 | user, status |
| volunteer_profiles | 志愿者表 | 50 | user, status |
| help_requests | 求助表 | 100 | category, status, volunteer |
| audit_logs | 审核日志表 | 3,000 | target, status |

### 4.2 辅助表

| 表名 | 说明 |
|------|------|
| dict_product_categories | 农产品品类字典 |
| system_configs | 系统配置 |
| order_logs | 订单操作日志 |
| logistics_traces | 物流跟踪 |
| cart_items | 购物车 |
| user_favorites | 用户收藏 |
| chat_conversations | 聊天会话 |

---

## 5. 外键关系图

```
user_users (用户表)
    |
    +--< product_items (农产品) [seller_id]
    |       |
    |       +--< order_orders (订单) [product_id]
    |       +--< cart_items (购物车) [product_id]
    |       +--< user_favorites (收藏) [product_id]
    |       +--< audit_logs (审核) [target_type='product']
    |
    +--< order_orders (订单) [buyer_id, seller_id]
    |       |
    |       +--< order_logs (订单日志) [order_id]
    |       +--< logistics_traces (物流跟踪) [order_id]
    |
    +--< chat_conversations (会话) [user1_id, user2_id]
    |       |
    |       +--< chat_messages (消息) [conversation_id]
    |
    +--< job_positions (岗位) [employer_id]
    |       |
    |       +--< audit_logs (审核) [target_type='job']
    |
    +--< job_resumes (简历) [user_id]
    |       |
    |       +--< audit_logs (审核) [target_type='resume']
    |
    +--< volunteer_profiles (志愿者) [user_id]
    |       |
    |       +--< help_requests (求助) [matched_volunteer_id]
    |
    +--< help_requests (求助) [user_id]
            |
            +--< audit_logs (审核) [target_type='help']

dict_product_categories (品类字典)
    |
    +--< dict_product_categories (自关联) [parent_id]
    +--< product_items (农产品) [category_id]
```

---

## 6. 验证检查

### 6.1 检查表是否创建成功

```sql
-- 查看所有表
SHOW TABLES;

-- 预期输出 (共16张表):
-- audit_logs
-- cart_items
-- chat_conversations
-- chat_messages
-- dict_product_categories
-- help_requests
-- job_positions
-- job_resumes
-- logistics_traces
-- order_logs
-- order_orders
-- product_items
-- system_configs
-- user_favorites
-- user_users
-- volunteer_profiles
```

### 6.2 检查外键约束

```sql
-- 检查所有外键
SELECT
    TABLE_NAME,
    COLUMN_NAME,
    REFERENCED_TABLE_NAME,
    REFERENCED_COLUMN_NAME
FROM information_schema.KEY_COLUMN_USAGE
WHERE REFERENCED_TABLE_SCHEMA = 'helpnet'
ORDER BY TABLE_NAME, COLUMN_NAME;
```

### 6.3 检查索引

```sql
-- 查看指定表的索引
SHOW INDEX FROM user_users;
SHOW INDEX FROM product_items;
SHOW INDEX FROM order_orders;
```

### 6.4 检查种子数据

```sql
-- 检查品类数据 (预期: 6个一级品类 + 38个二级品类 = 44条)
SELECT COUNT(*) AS category_count FROM dict_product_categories;

-- 检查系统配置 (预期: 16条配置)
SELECT COUNT(*) AS config_count FROM system_configs;

-- 检查测试用户 (预期: 3个用户)
SELECT id, phone, nickname, role FROM user_users WHERE phone LIKE '138000000%';
```

---

## 7. 回滚操作

如果需要回滚，请按以下顺序执行（反向删除）:

```sql
-- 回滚种子数据
DELETE FROM user_users WHERE phone IN ('13800000001', '13800000002', '13800000003');
DELETE FROM system_configs;
DELETE FROM dict_product_categories;

-- 删除表（按依赖关系反向删除）
DROP TABLE IF EXISTS audit_logs;
DROP TABLE IF EXISTS help_requests;
DROP TABLE IF EXISTS volunteer_profiles;
DROP TABLE IF EXISTS job_resumes;
DROP TABLE IF EXISTS job_positions;
DROP TABLE IF EXISTS chat_messages;
DROP TABLE IF EXISTS chat_conversations;
DROP TABLE IF EXISTS user_favorites;
DROP TABLE IF EXISTS cart_items;
DROP TABLE IF EXISTS logistics_traces;
DROP TABLE IF EXISTS order_logs;
DROP TABLE IF EXISTS order_orders;
DROP TABLE IF EXISTS product_items;
DROP TABLE IF EXISTS system_configs;
DROP TABLE IF EXISTS dict_product_categories;
DROP TABLE IF EXISTS user_users;
```

---

## 8. 常见问题

### Q1: 外键约束失败

**错误**: `ERROR 1822 (HY000): Failed to add the foreign key constraint`

**解决方案**: 确保按照正确顺序执行脚本，被引用的表必须先创建。

### Q2: 分区表问题

**错误**: `ERROR 1503 (HY000): A PRIMARY KEY must include all columns in the table's partitioning function`

**解决方案**: `chat_messages` 表使用 `YEAR(created_at) * 100 + MONTH(created_at)` 分区，该表达式已正确配置。

### Q3: 全文索引问题

**错误**: `ERROR 1191 (HY000): Can't find FULLTEXT index matching the column list`

**解决方案**: 确保 MySQL 配置了 ngram 解析器，在 `my.cnf` 中添加:
```ini
[mysqld]
ngram_token_size=2
```

### Q4: JSON 字段问题

**错误**: `ERROR 1064 (42000): You have an error in your SQL syntax`

**解决方案**: JSON 类型需要 MySQL 5.7.8+ 版本，请升级 MySQL。

---

## 9. 性能优化建议

### 9.1 执行后优化

```sql
-- 分析表统计信息
ANALYZE TABLE user_users, product_items, order_orders, chat_messages;

-- 优化表碎片
OPTIMIZE TABLE user_users, product_items, order_orders;
```

### 9.2 定期维护

```sql
-- 建议每周执行一次
-- 清理已删除的数据（软删除变硬删除）
DELETE FROM product_items WHERE deleted_at < DATE_SUB(NOW(), INTERVAL 90 DAY);
DELETE FROM user_users WHERE deleted_at < DATE_SUB(NOW(), INTERVAL 180 DAY);

-- 优化表
OPTIMIZE TABLE product_items, user_users;
```

---

## 10. 版本历史

| 版本 | 日期 | 修订说明 |
|------|------|---------|
| 1.0.0 | 2026-02-27 | 初始版本，包含16张核心表 |

---

**注意**: 生产环境执行前，请务必在测试环境验证脚本正确性！
