# 助农直通车 - 数据库ER图设计

**文档版本**: 1.0
**创建日期**: 2026-02-27
**数据库**: MySQL 8.0

---

## 1. ER图 (Mermaid格式)

```mermaid
erDiagram
    %% 用户表
    user_users {
        bigint id PK
        varchar phone UK
        varchar password_hash
        varchar nickname
        varchar avatar_url
        enum gender
        date birth_date
        varchar real_name
        varchar id_card_hash
        boolean is_verified
        timestamp verified_at
        int credit_score
        enum role
        boolean is_active
        boolean is_banned
        varchar province
        varchar city
        varchar district
        varchar address
        decimal latitude
        decimal longitude
        timestamp last_login_at
        timestamp created_at
        timestamp updated_at
        timestamp deleted_at
    }

    %% 品类表
    dict_product_categories {
        int id PK
        varchar name
        int parent_id FK
        varchar icon
        int sort_order
        boolean is_active
    }

    %% 农产品表
    product_items {
        bigint id PK
        bigint seller_id FK
        int category_id FK
        varchar title
        text description
        text story
        json images
        varchar video_url
        decimal price
        decimal original_price
        int stock
        varchar unit
        varchar origin_province
        varchar origin_city
        varchar origin_address
        decimal latitude
        decimal longitude
        json ai_generated_copy
        decimal ai_suggested_price
        enum status
        varchar reject_reason
        int view_count
        int fav_count
        int sold_count
        timestamp published_at
        timestamp created_at
        timestamp updated_at
        timestamp deleted_at
    }

    %% 订单表
    order_orders {
        bigint id PK
        varchar order_no UK
        bigint buyer_id FK
        bigint seller_id FK
        bigint product_id FK
        json product_snapshot
        int quantity
        decimal unit_price
        decimal total_amount
        decimal freight_fee
        varchar receiver_name
        varchar receiver_phone
        varchar receiver_address
        varchar logistics_company
        varchar tracking_number
        enum status
        enum payment_status
        timestamp paid_at
        timestamp shipped_at
        timestamp completed_at
        timestamp auto_confirm_at
        timestamp created_at
        timestamp updated_at
    }

    %% 订单操作日志
    order_logs {
        bigint id PK
        bigint order_id FK
        bigint operator_id FK
        enum action
        varchar remark
        timestamp created_at
    }

    %% 会话表
    chat_conversations {
        bigint id PK
        bigint user_id_1 FK
        bigint user_id_2 FK
        int unread_count_1
        int unread_count_2
        timestamp last_message_at
        timestamp created_at
    }

    %% 消息表
    chat_messages {
        bigint id PK
        bigint conversation_id FK
        bigint sender_id FK
        bigint receiver_id FK
        enum msg_type
        text content
        varchar media_url
        int duration
        boolean is_ai_generated
        json ai_emotion
        boolean is_read
        timestamp read_at
        boolean is_deleted
        timestamp created_at
    }

    %% 审核表
    audit_logs {
        bigint id PK
        enum target_type
        bigint target_id
        bigint auditor_id FK
        enum status
        varchar reason
        decimal ai_score
        json ai_risk_tags
        timestamp audited_at
        timestamp created_at
    }

    %% 收藏表
    user_favorites {
        bigint id PK
        bigint user_id FK
        bigint product_id FK
        timestamp created_at
    }

    %% 购物车表
    cart_items {
        bigint id PK
        bigint user_id FK
        bigint product_id FK
        int quantity
        timestamp created_at
        timestamp updated_at
    }

    %% 物流跟踪表
    logistics_traces {
        bigint id PK
        bigint order_id FK
        varchar status
        varchar description
        timestamp created_at
    }

    %% 关系定义
    user_users ||--o{ product_items : "发布"
    user_users ||--o{ order_orders : "购买(买家)"
    user_users ||--o{ order_orders : "销售(卖家)"
    user_users ||--o{ chat_messages : "发送"
    user_users ||--o{ chat_messages : "接收"
    user_users ||--o{ audit_logs : "审核"
    user_users ||--o{ user_favorites : "收藏"
    user_users ||--o{ cart_items : "购物车"

    dict_product_categories ||--o{ dict_product_categories : "子品类"
    dict_product_categories ||--o{ product_items : "分类"

    product_items ||--o{ order_orders : "订单"
    product_items ||--o{ user_favorites : "收藏"
    product_items ||--o{ cart_items : "购物车"
    product_items ||--o{ audit_logs : "审核"

    order_orders ||--o{ order_logs : "日志"
    order_orders ||--o{ logistics_traces : "物流"

    chat_conversations ||--o{ chat_messages : "消息"
```

---

## 2. 表结构详细说明

### 2.1 商品表 (product_items)

**索引策略**:
```sql
-- 主键索引
PRIMARY KEY (id)

-- 唯一索引
-- 无

-- 普通索引
INDEX idx_seller (seller_id)
INDEX idx_category (category_id)
INDEX idx_location (origin_province, origin_city, status)
INDEX idx_status_published (status, published_at DESC)
INDEX idx_price (price)

-- 复合索引 (按查询频率优化)
INDEX idx_category_status (category_id, status, published_at DESC)
INDEX idx_seller_status (seller_id, status)

-- 全文索引 (Elasticsearch同步)
-- title, description, story
```

**字段说明**:

| 字段 | 类型 | 说明 | 示例 |
|------|------|------|------|
| images | JSON | 图片URL列表 | `["url1", "url2", "url3"]` |
| ai_generated_copy | JSON | AI生成的营销文案 | `{"wechat": "...", "xiaohongshu": "..."}` |
| product_snapshot | JSON | 订单快照 | 防止商品变更导致历史订单不一致 |

### 2.2 订单表 (order_orders)

**索引策略**:
```sql
PRIMARY KEY (id)
UNIQUE KEY uk_order_no (order_no)

INDEX idx_buyer_status (buyer_id, status, created_at DESC)
INDEX idx_seller_status (seller_id, status, created_at DESC)
INDEX idx_product (product_id)
INDEX idx_status_created (status, created_at DESC)
```

**订单状态流转**:
```
pending → paid → shipped → completed
   ↓         ↓         ↓
cancelled  refunded  refunded
```

### 2.3 消息表 (chat_messages)

**分表策略**:
```sql
-- 按月分表 (每月一张表)
chat_messages_202402
chat_messages_202403
...

-- 分表路由规则
table_name = "chat_messages_" + DATE_FORMAT(created_at, '%Y%m')
```

**索引**:
```sql
PRIMARY KEY (id)
INDEX idx_conversation_time (conversation_id, created_at DESC)
INDEX idx_sender (sender_id, created_at DESC)
INDEX idx_receiver_unread (receiver_id, is_read, created_at DESC)
```

---

## 3. 数据量预估

| 表名 | 预估日增量 | 预估年增量 | 3年预估 |
|------|-----------|-----------|---------|
| user_users | 500 | 182,500 | 547,500 |
| product_items | 1,000 | 365,000 | 1,095,000 |
| order_orders | 2,000 | 730,000 | 2,190,000 |
| chat_messages | 50,000 | 18,250,000 | 54,750,000 |
| audit_logs | 3,000 | 1,095,000 | 3,285,000 |

**分表决策**:
- `chat_messages`: 需要分表 (月数据量预计150万+)
- `order_orders`: 暂不分表，超过500万行时考虑分表
- `product_items`: 暂不分表，通过归档历史数据控制

---

## 4. 读写分离策略

```
                 ┌─────────────┐
                 │   写请求    │
                 └──────┬──────┘
                        ↓
                 ┌─────────────┐
                 │  MySQL主库  │
                 └──────┬──────┘
                        │ 同步
        ↓               ↓               ↓
┌──────────────┐ ┌──────────────┐ ┌──────────────┐
│  MySQL从库1  │ │  MySQL从库2  │ │  MySQL从库3  │
│  (读请求)    │ │  (读请求)    │ │  (读请求)    │
└──────────────┘ └──────────────┘ └──────────────┘
```

**路由规则**:
```go
func GetDB(mode string) *gorm.DB {
    switch mode {
    case "write":
        return masterDB
    case "read":
        // 轮询从库
        return slaveDBs[rand.Intn(len(slaveDBs))]
    default:
        return masterDB
    }
}

// 使用示例
func CreateProduct(product *Product) error {
    return GetDB("write").Create(product).Error
}

func GetProduct(id int64) (*Product, error) {
    var product Product
    err := GetDB("read").First(&product, id).Error
    return &product, err
}
```

---

## 5. 备份恢复策略

### 5.1 备份策略

| 备份类型 | 频率 | 保留时间 | 存储位置 |
|---------|------|---------|----------|
| 全量备份 | 每天 02:00 | 30天 | 阿里云OSS |
| 增量备份 | 每小时 | 7天 | 本地NAS |
| Binlog | 实时 | 7天 | 本地磁盘 |

### 5.2 恢复演练

```bash
#!/bin/bash
# 每月1号凌晨3点进行恢复演练

# 1. 从OSS下载全量备份
ossutil cp oss://helpnet-backup/full/mysql_$(date -d '1 day ago' +%Y%m%d).sql.gz /tmp/

# 2. 解压
gunzip /tmp/mysql_*.sql.gz

# 3. 恢复到测试库
mysql -h test-db -u root -p${DB_PASS} helpnet_test < /tmp/mysql_*.sql

# 4. 验证数据一致性
python verify_backup.py

# 5. 发送报告
curl -X POST ${WEBHOOK} -d "恢复演练完成"
```

---

## 6. 数据迁移脚本

### 6.1 初始化品类数据

```sql
-- 一级品类
INSERT INTO dict_product_categories (name, parent_id, sort_order) VALUES
('水果', NULL, 1),
('蔬菜', NULL, 2),
('禽蛋', NULL, 3),
('杂粮', NULL, 4),
('水产', NULL, 5),
('干货', NULL, 6);

-- 二级品类 (水果)
INSERT INTO dict_product_categories (name, parent_id, sort_order) VALUES
('苹果', 1, 1),
('橙子', 1, 2),
('香蕉', 1, 3),
('葡萄', 1, 4),
('草莓', 1, 5),
('芒果', 1, 6),
('樱桃', 1, 7),
('西瓜', 1, 8);

-- 二级品类 (蔬菜)
INSERT INTO dict_product_categories (name, parent_id, sort_order) VALUES
('白菜', 2, 1),
('萝卜', 2, 2),
('西红柿', 2, 3),
('黄瓜', 2, 4),
('豆角', 2, 5),
('茄子', 2, 6);
```

### 6.2 系统配置初始化

```sql
INSERT INTO system_configs (key, value, description) VALUES
('product.auto_audit', 'true', '是否开启AI自动审核'),
('product.auto_audit_threshold', '0.8', 'AI审核自动通过阈值'),
('order.auto_confirm_days', '7', '自动确认收货天数'),
('order.max_refund_hours', '24', '可申请退款小时数'),
('image.max_count', '9', '商品图片最大数量'),
('image.max_size_mb', '5', '单张图片最大尺寸(MB)'),
('voice.max_duration_sec', '60', '语音最大时长(秒)'),
('ai.default_model', 'qwen:turbo', '默认AI模型'),
('search.default_radius_km', '500', '默认搜索半径(公里)');
```

---

**文档变更记录**

| 版本 | 日期 | 修订人 | 修订说明 |
|------|------|--------|----------|
| 1.0 | 2026-02-27 | SystemArchitect | 初始版本 |
