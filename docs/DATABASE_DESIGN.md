# 数据库设计文档

**文档版本**: 1.0
**创建日期**: 2026-02-27
**数据库类型**: MySQL 8.0

---

## 1. 数据库概述

### 1.1 数据库命名规范

- **数据库名**: `helpnet`
- **表名**: 小写蛇形命名法 (snake_case)
- **字段名**: 小写蛇形命名法
- **主键**: `id` (BIGINT AUTO_INCREMENT)
- **时间字段**: `created_at`, `updated_at` (TIMESTAMP)
- **软删除**: `deleted_at` (TIMESTAMP NULL)

### 1.2 表分类

| 分类 | 表前缀 | 说明 |
|-----|-------|------|
| 用户相关 | `user_` | 用户、角色、权限 |
| 内容相关 | `product_`, `job_`, `help_` | 农产品、岗位、求助 |
| 交易相关 | `order_`, `payment_` | 订单、支付 |
| 消息相关 | `chat_` | IM消息 |
| 系统相关 | `system_` | 配置、日志 |

---

## 2. 核心表设计

### 2.1 用户表 (user_users)

**用途**: 存储用户基本信息

```sql
CREATE TABLE user_users (
    id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '用户ID',
    phone VARCHAR(20) UNIQUE NOT NULL COMMENT '手机号',
    password_hash VARCHAR(255) NOT NULL COMMENT '密码哈希',
    nickname VARCHAR(50) DEFAULT NULL COMMENT '昵称',
    avatar_url VARCHAR(500) DEFAULT NULL COMMENT '头像URL',
    gender ENUM('male', 'female', 'unknown') DEFAULT 'unknown' COMMENT '性别',
    birth_date DATE DEFAULT NULL COMMENT '生日',

    -- 认证信息
    real_name VARCHAR(50) DEFAULT NULL COMMENT '真实姓名',
    id_card_hash VARCHAR(255) DEFAULT NULL COMMENT '身份证号哈希',
    is_verified BOOLEAN DEFAULT FALSE COMMENT '是否实名认证',
    verified_at TIMESTAMP NULL COMMENT '认证时间',

    -- 信用系统
    credit_score INT DEFAULT 100 COMMENT '信用分 (0-100)',

    -- 角色权限
    role ENUM('user', 'admin', 'volunteer', 'merchant') DEFAULT 'user' COMMENT '角色',

    -- 状态
    is_active BOOLEAN DEFAULT TRUE COMMENT '是否激活',
    is_banned BOOLEAN DEFAULT FALSE COMMENT '是否封禁',

    -- 地理信息
    province VARCHAR(50) DEFAULT NULL COMMENT '省份',
    city VARCHAR(50) DEFAULT NULL COMMENT '城市',
    district VARCHAR(50) DEFAULT NULL COMMENT '区县',
    address VARCHAR(255) DEFAULT NULL COMMENT '详细地址',
    latitude DECIMAL(10, 7) DEFAULT NULL COMMENT '纬度',
    longitude DECIMAL(10, 7) DEFAULT NULL COMMENT '经度',

    -- 时间戳
    last_login_at TIMESTAMP NULL COMMENT '最后登录时间',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    deleted_at TIMESTAMP NULL COMMENT '删除时间',

    INDEX idx_phone (phone),
    INDEX idx_location (province, city),
    INDEX idx_credit (credit_score),
    INDEX idx_created (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户表';
```

### 2.2 农产品表 (product_items)

**用途**: 存储农产品信息

```sql
CREATE TABLE product_items (
    id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '商品ID',
    seller_id BIGINT NOT NULL COMMENT '卖家ID',
    category_id INT NOT NULL COMMENT '品类ID',

    -- 基本信息
    title VARCHAR(100) NOT NULL COMMENT '商品标题',
    description TEXT NOT NULL COMMENT '商品描述 (AI生成)',
    story TEXT DEFAULT NULL COMMENT '农户故事',

    -- 媒体资源
    images JSON NOT NULL COMMENT '图片URL列表 ["url1", "url2"]',
    video_url VARCHAR(500) DEFAULT NULL COMMENT '视频URL',

    -- 价格库存
    price DECIMAL(10, 2) NOT NULL COMMENT '单价 (元)',
    original_price DECIMAL(10, 2) DEFAULT NULL COMMENT '原价',
    stock INT DEFAULT 0 COMMENT '库存',
    unit VARCHAR(20) DEFAULT '斤' COMMENT '单位 (斤/公斤/个)',

    -- 产地信息
    origin_province VARCHAR(50) NOT NULL COMMENT '产地省份',
    origin_city VARCHAR(50) NOT NULL COMMENT '产地城市',
    origin_address VARCHAR(255) DEFAULT NULL COMMENT '详细地址',
    latitude DECIMAL(10, 7) DEFAULT NULL COMMENT '纬度',
    longitude DECIMAL(10, 7) DEFAULT NULL COMMENT '经度',

    -- AI生成内容
    ai_generated_copy JSON DEFAULT NULL COMMENT 'AI生成的营销文案',
    ai_suggested_price DECIMAL(10, 2) DEFAULT NULL COMMENT 'AI建议价格',

    -- 状态
    status ENUM('pending', 'approved', 'rejected', 'sold_out') DEFAULT 'pending' COMMENT '状态',
    reject_reason VARCHAR(255) DEFAULT NULL COMMENT '拒绝原因',

    -- 统计
    view_count INT DEFAULT 0 COMMENT '浏览次数',
    fav_count INT DEFAULT 0 COMMENT '收藏次数',
    sold_count INT DEFAULT 0 COMMENT '已售数量',

    -- 时间戳
    published_at TIMESTAMP NULL COMMENT '发布时间',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    deleted_at TIMESTAMP NULL,

    FOREIGN KEY (seller_id) REFERENCES user_users(id),
    INDEX idx_seller (seller_id),
    INDEX idx_category (category_id),
    INDEX idx_location (origin_province, origin_city),
    INDEX idx_status (status, published_at),
    INDEX idx_price (price)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='农产品表';
```

### 2.3 招聘岗位表 (job_positions)

**用途**: 存储招聘岗位信息

```sql
CREATE TABLE job_positions (
    id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '岗位ID',
    employer_id BIGINT NOT NULL COMMENT '企业ID',

    -- 基本信息
    title VARCHAR(100) NOT NULL COMMENT '岗位名称',
    category VARCHAR(50) NOT NULL COMMENT '岗位类别',
    description TEXT NOT NULL COMMENT '岗位描述',
    requirements TEXT DEFAULT NULL COMMENT '任职要求',

    -- 薪资福利
    salary_min INT NOT NULL COMMENT '最低薪资 (元)',
    salary_max INT NOT NULL COMMENT '最高薪资 (元)',
    is_negotiable BOOLEAN DEFAULT FALSE COMMENT '面议',
    benefits JSON DEFAULT NULL COMMENT '福利 ["五险一金", "包吃住"]',

    -- 工作信息
    work_type ENUM('full_time', 'part_time', 'contract', 'intern') DEFAULT 'full_time' COMMENT '工作类型',
    work_hours VARCHAR(50) DEFAULT NULL COMMENT '工作时间',

    -- 地理信息
    province VARCHAR(50) NOT NULL,
    city VARCHAR(50) NOT NULL,
    district VARCHAR(50) DEFAULT NULL,
    address VARCHAR(255) DEFAULT NULL,
    latitude DECIMAL(10, 7) DEFAULT NULL,
    longitude DECIMAL(10, 7) DEFAULT NULL,

    -- 联系方式
    contact_person VARCHAR(50) DEFAULT NULL COMMENT '联系人',
    contact_phone VARCHAR(20) DEFAULT NULL COMMENT '联系电话',

    -- 状态
    status ENUM('pending', 'approved', 'rejected', 'closed', 'filled') DEFAULT 'pending',
    application_count INT DEFAULT 0 COMMENT '申请人数',

    -- 时间戳
    published_at TIMESTAMP NULL,
    expires_at TIMESTAMP NULL COMMENT '过期时间',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    deleted_at TIMESTAMP NULL,

    FOREIGN KEY (employer_id) REFERENCES user_users(id),
    INDEX idx_employer (employer_id),
    INDEX idx_location (province, city),
    INDEX idx_salary (salary_min, salary_max),
    INDEX idx_status (status, published_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='招聘岗位表';
```

### 2.4 简历表 (job_resumes)

**用途**: 存储用户简历

```sql
CREATE TABLE job_resumes (
    id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '简历ID',
    user_id BIGINT NOT NULL COMMENT '用户ID',

    -- 基本信息
    name VARCHAR(50) NOT NULL COMMENT '姓名',
    gender ENUM('male', 'female') NOT NULL,
    birth_year INT NOT NULL COMMENT '出生年份',
    phone VARCHAR(20) NOT NULL COMMENT '手机号',
    email VARCHAR(100) DEFAULT NULL COMMENT '邮箱',

    -- 求职意向
    expected_position VARCHAR(100) DEFAULT NULL COMMENT '期望岗位',
    expected_salary_min INT DEFAULT NULL COMMENT '期望薪资最低',
    expected_salary_max INT DEFAULT NULL COMMENT '期望薪资最高',
    expected_provinces JSON DEFAULT NULL COMMENT '期望省份 ["山东", "江苏"]',

    -- 工作经历
    work_experience JSON DEFAULT NULL COMMENT '工作经历 (AI优化后)',
    education JSON DEFAULT NULL COMMENT '教育经历',
    skills JSON DEFAULT NULL COMMENT '技能标签 ["驾驶", "电焊"]',

    -- AI优化
    ai_optimized_resume JSON DEFAULT NULL COMMENT 'AI优化后的专业简历',
    ai_suggested_positions JSON DEFAULT NULL COMMENT 'AI推荐的岗位',

    -- 状态
    status ENUM('draft', 'published', 'hidden') DEFAULT 'draft',
    view_count INT DEFAULT 0 COMMENT '被查看次数',

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id) REFERENCES user_users(id),
    INDEX idx_user (user_id),
    INDEX idx_status (status),
    INDEX idx_skills (skills(255))  -- JSON索引 (MySQL 8.0+)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='简历表';
```

### 2.5 订单表 (order_orders)

**用途**: 存储交易订单

```sql
CREATE TABLE order_orders (
    id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '订单ID',
    order_no VARCHAR(32) UNIQUE NOT NULL COMMENT '订单号',

    -- 关联信息
    buyer_id BIGINT NOT NULL COMMENT '买家ID',
    seller_id BIGINT NOT NULL COMMENT '卖家ID',
    product_id BIGINT NOT NULL COMMENT '商品ID',

    -- 商品快照 (防止卖家修改后历史订单不一致)
    product_snapshot JSON NOT NULL COMMENT '下单时的商品信息快照',

    -- 订单信息
    quantity INT NOT NULL COMMENT '数量',
    unit_price DECIMAL(10, 2) NOT NULL COMMENT '单价',
    total_amount DECIMAL(10, 2) NOT NULL COMMENT '总金额',
    freight_fee DECIMAL(10, 2) DEFAULT 0 COMMENT '运费',

    -- 收货信息
    receiver_name VARCHAR(50) NOT NULL COMMENT '收货人',
    receiver_phone VARCHAR(20) NOT NULL COMMENT '收货电话',
    receiver_address VARCHAR(255) NOT NULL COMMENT '收货地址',

    -- 物流信息
    logistics_company VARCHAR(50) DEFAULT NULL COMMENT '物流公司',
    tracking_number VARCHAR(100) DEFAULT NULL COMMENT '物流单号',

    -- 状态
    status ENUM('pending', 'paid', 'shipped', 'completed', 'refunded', 'cancelled') DEFAULT 'pending',
    payment_status ENUM('unpaid', 'paid', 'refunded') DEFAULT 'unpaid',

    -- 时间戳
    paid_at TIMESTAMP NULL COMMENT '支付时间',
    shipped_at TIMESTAMP NULL COMMENT '发货时间',
    completed_at TIMESTAMP NULL COMMENT '完成时间',
    auto_confirm_at TIMESTAMP NULL COMMENT '自动确认收货时间',

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    FOREIGN KEY (buyer_id) REFERENCES user_users(id),
    FOREIGN KEY (seller_id) REFERENCES user_users(id),
    INDEX idx_buyer (buyer_id),
    INDEX idx_seller (seller_id),
    INDEX idx_status (status),
    INDEX idx_created (created_at),
    INDEX idx_order_no (order_no)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='订单表';
```

### 2.6 聊天消息表 (chat_messages)

**用途**: 存储IM聊天消息

```sql
CREATE TABLE chat_messages (
    id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '消息ID',
    conversation_id BIGINT NOT NULL COMMENT '会话ID',
    sender_id BIGINT NOT NULL COMMENT '发送者ID',
    receiver_id BIGINT NOT NULL COMMENT '接收者ID',

    -- 消息内容
    msg_type ENUM('text', 'image', 'voice', 'video', 'system') NOT NULL COMMENT '消息类型',
    content TEXT NOT NULL COMMENT '消息内容',
    media_url VARCHAR(500) DEFAULT NULL COMMENT '媒体文件URL',
    duration INT DEFAULT NULL COMMENT '语音/视频时长 (秒)',

    -- AI消息
    is_ai_generated BOOLEAN DEFAULT FALSE COMMENT '是否AI生成',
    ai_emotion JSON DEFAULT NULL COMMENT 'AI情绪分析结果',

    -- 状态
    is_read BOOLEAN DEFAULT FALSE COMMENT '是否已读',
    read_at TIMESTAMP NULL COMMENT '已读时间',
    is_deleted BOOLEAN DEFAULT FALSE COMMENT '是否删除',

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    INDEX idx_conversation (conversation_id, created_at),
    INDEX idx_sender (sender_id),
    INDEX idx_receiver (receiver_id),
    INDEX idx_unread (receiver_id, is_read)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='聊天消息表';
```

### 2.7 求助表 (help_requests)

**用途**: 存储用户求助

```sql
CREATE TABLE help_requests (
    id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '求助ID',
    user_id BIGINT NOT NULL COMMENT '求助者ID',

    -- 求助信息
    title VARCHAR(100) NOT NULL COMMENT '标题',
    category ENUM('emotional', 'financial', 'legal', 'medical', 'other') NOT NULL COMMENT '类别',
    content TEXT NOT NULL COMMENT '详细描述',
    images JSON DEFAULT NULL COMMENT '图片',

    -- 隐私设置
    is_anonymous BOOLEAN DEFAULT FALSE COMMENT '是否匿名',

    -- AI分析
    ai_emotion_analysis JSON DEFAULT NULL COMMENT 'AI情绪分析',
    ai_risk_level ENUM('low', 'medium', 'high') DEFAULT 'low' COMMENT '风险等级',

    -- 匹配志愿者
    matched_volunteer_id BIGINT DEFAULT NULL COMMENT '匹配的志愿者ID',
    volunteer_response TEXT DEFAULT NULL COMMENT '志愿者回复',

    -- 状态
    status ENUM('pending', 'matched', 'in_progress', 'completed') DEFAULT 'pending',

    -- 统计
    view_count INT DEFAULT 0,
    support_count INT DEFAULT 0 COMMENT '支持人数',

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id) REFERENCES user_users(id),
    INDEX idx_category (category, status),
    INDEX idx_status (status, created_at),
    INDEX idx_volunteer (matched_volunteer_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='求助表';
```

### 2.8 审核表 (audit_logs)

**用途**: 内容审核日志

```sql
CREATE TABLE audit_logs (
    id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '审核ID',
    target_type ENUM('product', 'job', 'resume', 'help') NOT NULL COMMENT '目标类型',
    target_id BIGINT NOT NULL COMMENT '目标ID',

    -- 审核信息
    auditor_id BIGINT DEFAULT NULL COMMENT '审核员ID',
    status ENUM('pending', 'approved', 'rejected') DEFAULT 'pending' COMMENT '审核结果',
    reason VARCHAR(255) DEFAULT NULL COMMENT '原因',

    -- AI预审
    ai_score DECIMAL(3, 2) DEFAULT NULL COMMENT 'AI可信度分数 (0-1)',
    ai_risk_tags JSON DEFAULT NULL COMMENT 'AI识别的风险标签',

    -- 时间戳
    audited_at TIMESTAMP NULL COMMENT '审核时间',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    INDEX idx_target (target_type, target_id),
    INDEX idx_status (status, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='审核表';
```

### 2.9 志愿者表 (volunteer_profiles)

**用途**: 志愿者资质信息

```sql
CREATE TABLE volunteer_profiles (
    id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '档案ID',
    user_id BIGINT NOT NULL COMMENT '用户ID',

    -- 专业资质
    specialty VARCHAR(100) DEFAULT NULL COMMENT '擅长领域',
    credentials JSON DEFAULT NULL COMMENT '资质证书',
    experience_years INT DEFAULT 0 COMMENT '从业年限',

    -- 背景调查
    background_check_status ENUM('pending', 'passed', 'failed') DEFAULT 'pending',
    background_check_at TIMESTAMP NULL,

    -- 服务统计
    total_help_count INT DEFAULT 0 COMMENT '帮助次数',
    total_hours DECIMAL(5, 1) DEFAULT 0 COMMENT '服务时长',

    -- 评价
    rating DECIMAL(2, 1) DEFAULT NULL COMMENT '评分 (0-5)',
    review_count INT DEFAULT 0 COMMENT '评价数量',

    -- 状态
    status ENUM('pending', 'active', 'suspended') DEFAULT 'pending',

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id) REFERENCES user_users(id),
    UNIQUE KEY idx_user (user_id),
    INDEX idx_status (status),
    INDEX idx_specialty (specialty)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='志愿者表';
```

---

## 3. 辅助表设计

### 3.1 品类表 (dict_product_categories)

```sql
CREATE TABLE dict_product_categories (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(50) NOT NULL COMMENT '品类名称',
    parent_id INT DEFAULT NULL COMMENT '父品类ID',
    icon VARCHAR(100) DEFAULT NULL COMMENT '图标',
    sort_order INT DEFAULT 0 COMMENT '排序',
    is_active BOOLEAN DEFAULT TRUE,

    FOREIGN KEY (parent_id) REFERENCES dict_product_categories(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='农产品品类字典表';
```

### 3.2 系统配置表 (system_configs)

```sql
CREATE TABLE system_configs (
    id INT PRIMARY KEY AUTO_INCREMENT,
    key VARCHAR(100) UNIQUE NOT NULL COMMENT '配置键',
    value TEXT NOT NULL COMMENT '配置值',
    description VARCHAR(255) DEFAULT NULL COMMENT '描述',
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='系统配置表';
```

---

## 4. ER关系图

```
user_users (用户)
    ├─→ product_items (农产品) [1:N]
    ├─→ job_positions (岗位) [1:N]
    ├─→ job_resumes (简历) [1:1]
    ├─→ order_orders (订单) [1:N 买家]
    ├─→ order_orders (订单) [1:N 卖家]
    ├─→ chat_messages (消息) [1:N 发送]
    ├─→ chat_messages (消息) [1:N 接收]
    ├─→ help_requests (求助) [1:N]
    └─→ volunteer_profiles (志愿者) [1:1]

product_items
    └─→ order_orders [1:N]

job_positions
    └─→ [应聘关系表] (暂未设计)
    └─→ job_resumes [N:N]

chat_messages
    └─→ chat_conversations (会话) [N:1] (未设计)
```

---

## 5. 索引策略

### 5.1 索引设计原则

1. **主键索引**: 所有表都有自增主键
2. **外键索引**: 所有外键字段建立索引
3. **查询索引**: 根据常用查询条件建立复合索引
4. **唯一索引**: phone, order_no等唯一字段

### 5.2 复合索引顺序

**原则**: 最左前缀 + 高选择性字段优先

```sql
-- 好
INDEX idx_location_status (province, city, status)

-- 差 (status选择性低)
INDEX idx_status_location (status, province, city)
```

---

## 6. 分表策略

### 6.1 需要分表的表

| 表名 | 分表依据 | 分表数量 | 触发条件 |
|-----|---------|---------|---------|
| `chat_messages` | 按月分表 | 36 (3年) | 月数据 > 1000万 |
| `order_orders` | 用户ID取模 | 16 | 订单 > 500万 |
| `audit_logs` | 按月分表 | 24 (2年) | 月数据 > 500万 |

### 6.2 分表实现 (ShardingSphere)

```yaml
sharding:
  tables:
    chat_messages:
      actual-data-nodes: ds0.chat_messages_$->{202401..202612}
      table-strategy:
        standard:
          sharding-column: created_at
          sharding-algorithm-name: chat_messages_month
```

---

## 7. 数据迁移

### 7.1 初始化数据

```sql
-- 品类数据
INSERT INTO dict_product_categories (name, parent_id) VALUES
('水果', NULL), ('蔬菜', NULL), ('禽蛋', NULL);

INSERT INTO dict_product_categories (name, parent_id) VALUES
('苹果', 1), ('橙子', 1), ('白菜', 2), ('鸡蛋', 3);

-- 系统配置
INSERT INTO system_configs (key, value, description) VALUES
('ai.model.text', 'qwen:qwen-turbo', '文本生成模型'),
('ai.model.vision', 'qwen:vl-plus', '视觉模型'),
('order.auto_confirm_days', '7', '自动确认收货天数');
```

---

## 8. 备份策略

| 备份类型 | 频率 | 保留时间 | 存储位置 |
|---------|------|---------|---------|
| 全量备份 | 每天 02:00 | 30天 | 阿里云OSS |
| 增量备份 | 每小时 | 7天 | 本地NAS |
| Binlog | 实时 | 7天 | 本地磁盘 |

**恢复演练**: 每月一次

---

**下一步**: 查看API接口规范 → [API_SPEC.md](./API_SPEC.md)
