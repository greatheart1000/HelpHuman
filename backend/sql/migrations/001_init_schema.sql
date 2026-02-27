-- 帮助网助农直通车数据库初始化脚本
-- 版本: 1.0
-- 日期: 2026-02-27

-- 创建数据库
CREATE DATABASE IF NOT EXISTS helpnet CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE helpnet;

-- ============================================
-- 用户相关表
-- ============================================

-- 用户表
CREATE TABLE IF NOT EXISTS user_users (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    phone VARCHAR(20) UNIQUE NOT NULL COMMENT '手机号',
    password_hash VARCHAR(255) COMMENT '密码哈希',
    nickname VARCHAR(50) COMMENT '昵称',
    avatar_url VARCHAR(500) COMMENT '头像URL',
    gender ENUM('male', 'female', 'other') COMMENT '性别',
    birth_date DATE COMMENT '生日',
    real_name VARCHAR(50) COMMENT '真实姓名',
    id_card_hash VARCHAR(255) COMMENT '身份证哈希',
    is_verified BOOLEAN DEFAULT FALSE COMMENT '是否实名认证',
    verified_at TIMESTAMP NULL COMMENT '认证时间',
    credit_score INT DEFAULT 60 COMMENT '信用分',
    role ENUM('farmer', 'buyer', 'volunteer', 'admin') DEFAULT 'buyer' COMMENT '用户角色',
    is_active BOOLEAN DEFAULT TRUE COMMENT '是否激活',
    is_banned BOOLEAN DEFAULT FALSE COMMENT '是否被封禁',
    province VARCHAR(50) COMMENT '省份',
    city VARCHAR(50) COMMENT '城市',
    district VARCHAR(50) COMMENT '区县',
    address VARCHAR(255) COMMENT '详细地址',
    latitude DECIMAL(10, 7) COMMENT '纬度',
    longitude DECIMAL(11, 7) COMMENT '经度',
    last_login_at TIMESTAMP NULL COMMENT '最后登录时间',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    deleted_at TIMESTAMP NULL,
    INDEX idx_phone (phone),
    INDEX idx_location (province, city),
    INDEX idx_role (role),
    INDEX idx_created (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='用户表';

-- 用户资料表
CREATE TABLE IF NOT EXISTS user_profiles (
    user_id BIGINT UNSIGNED PRIMARY KEY,
    bio TEXT COMMENT '个人简介',
    preferences JSON COMMENT '用户偏好设置',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES user_users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='用户资料表';

-- ============================================
-- 商品相关表
-- ============================================

-- 商品品类表
CREATE TABLE IF NOT EXISTS dict_product_categories (
    id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(50) NOT NULL COMMENT '品类名称',
    parent_id INT UNSIGNED DEFAULT NULL COMMENT '父品类ID',
    icon VARCHAR(100) COMMENT '图标',
    sort_order INT DEFAULT 0 COMMENT '排序',
    is_active BOOLEAN DEFAULT TRUE COMMENT '是否启用',
    INDEX idx_parent (parent_id),
    FOREIGN KEY (parent_id) REFERENCES dict_product_categories(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='商品品类表';

-- 农产品表
CREATE TABLE IF NOT EXISTS product_items (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    seller_id BIGINT UNSIGNED NOT NULL COMMENT '卖家ID',
    category_id INT UNSIGNED NOT NULL COMMENT '品类ID',
    title VARCHAR(100) NOT NULL COMMENT '商品标题',
    description TEXT COMMENT '商品描述',
    story TEXT COMMENT '农户故事',
    images JSON COMMENT '商品图片列表',
    video_url VARCHAR(500) COMMENT '视频URL',
    price DECIMAL(10, 2) NOT NULL COMMENT '单价',
    original_price DECIMAL(10, 2) COMMENT '原价',
    stock INT DEFAULT 0 COMMENT '库存',
    unit VARCHAR(20) DEFAULT '斤' COMMENT '单位',
    origin_province VARCHAR(50) COMMENT '产地省份',
    origin_city VARCHAR(50) COMMENT '产地城市',
    origin_address VARCHAR(255) COMMENT '产地详细地址',
    latitude DECIMAL(10, 7) COMMENT '纬度',
    longitude DECIMAL(11, 7) COMMENT '经度',
    ai_generated_copy JSON COMMENT 'AI生成的营销文案',
    ai_suggested_price DECIMAL(10, 2) COMMENT 'AI建议价格',
    status ENUM('pending', 'approved', 'rejected', 'sold_out') DEFAULT 'pending' COMMENT '状态',
    reject_reason VARCHAR(255) COMMENT '拒绝原因',
    view_count INT DEFAULT 0 COMMENT '浏览次数',
    fav_count INT DEFAULT 0 COMMENT '收藏次数',
    sold_count INT DEFAULT 0 COMMENT '已售数量',
    published_at TIMESTAMP NULL COMMENT '发布时间',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    deleted_at TIMESTAMP NULL,
    INDEX idx_seller (seller_id),
    INDEX idx_category (category_id),
    INDEX idx_location (origin_province, origin_city, status),
    INDEX idx_status_published (status, published_at DESC),
    INDEX idx_price (price),
    INDEX idx_category_status (category_id, status, published_at DESC),
    FULLTEXT INDEX ft_title_desc (title, description, story),
    FOREIGN KEY (seller_id) REFERENCES user_users(id),
    FOREIGN KEY (category_id) REFERENCES dict_product_categories(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='农产品表';

-- ============================================
-- 订单相关表
-- ============================================

-- 订单表
CREATE TABLE IF NOT EXISTS order_orders (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    order_no VARCHAR(32) UNIQUE NOT NULL COMMENT '订单号',
    buyer_id BIGINT UNSIGNED NOT NULL COMMENT '买家ID',
    seller_id BIGINT UNSIGNED NOT NULL COMMENT '卖家ID',
    product_id BIGINT UNSIGNED NOT NULL COMMENT '商品ID',
    product_snapshot JSON COMMENT '商品快照',
    quantity INT NOT NULL COMMENT '数量',
    unit_price DECIMAL(10, 2) NOT NULL COMMENT '单价',
    total_amount DECIMAL(10, 2) NOT NULL COMMENT '总金额',
    freight_fee DECIMAL(10, 2) DEFAULT 0 COMMENT '运费',
    receiver_name VARCHAR(50) NOT NULL COMMENT '收货人',
    receiver_phone VARCHAR(20) NOT NULL COMMENT '收货电话',
    receiver_address VARCHAR(500) NOT NULL COMMENT '收货地址',
    logistics_company VARCHAR(50) COMMENT '物流公司',
    tracking_number VARCHAR(100) COMMENT '物流单号',
    status ENUM('pending', 'paid', 'shipped', 'completed', 'refunded', 'cancelled') DEFAULT 'pending' COMMENT '订单状态',
    payment_status ENUM('unpaid', 'paid', 'refunded') DEFAULT 'unpaid' COMMENT '支付状态',
    paid_at TIMESTAMP NULL COMMENT '支付时间',
    shipped_at TIMESTAMP NULL COMMENT '发货时间',
    completed_at TIMESTAMP NULL COMMENT '完成时间',
    auto_confirm_at TIMESTAMP NULL COMMENT '自动确认时间',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_buyer_status (buyer_id, status, created_at DESC),
    INDEX idx_seller_status (seller_id, status, created_at DESC),
    INDEX idx_product (product_id),
    INDEX idx_status_created (status, created_at DESC),
    FOREIGN KEY (buyer_id) REFERENCES user_users(id),
    FOREIGN KEY (seller_id) REFERENCES user_users(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='订单表';

-- 订单操作日志
CREATE TABLE IF NOT EXISTS order_logs (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    order_id BIGINT UNSIGNED NOT NULL COMMENT '订单ID',
    operator_id BIGINT UNSIGNED NOT NULL COMMENT '操作人ID',
    action ENUM('created', 'paid', 'shipped', 'completed', 'refunded', 'cancelled') COMMENT '操作类型',
    remark VARCHAR(255) COMMENT '备注',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_order (order_id),
    INDEX idx_operator (operator_id),
    FOREIGN KEY (order_id) REFERENCES order_orders(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='订单操作日志';

-- 物流跟踪表
CREATE TABLE IF NOT EXISTS logistics_traces (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    order_id BIGINT UNSIGNED NOT NULL COMMENT '订单ID',
    status VARCHAR(50) COMMENT '物流状态',
    description VARCHAR(255) COMMENT '描述',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_order (order_id),
    FOREIGN KEY (order_id) REFERENCES order_orders(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='物流跟踪表';

-- ============================================
-- IM消息相关表
-- ============================================

-- 会话表
CREATE TABLE IF NOT EXISTS chat_conversations (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    user_id_1 BIGINT UNSIGNED NOT NULL COMMENT '用户1 ID',
    user_id_2 BIGINT UNSIGNED NOT NULL COMMENT '用户2 ID',
    unread_count_1 INT DEFAULT 0 COMMENT '用户1未读数',
    unread_count_2 INT DEFAULT 0 COMMENT '用户2未读数',
    last_message_at TIMESTAMP NULL COMMENT '最后消息时间',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_user1 (user_id_1),
    INDEX idx_user2 (user_id_2),
    INDEX idx_last_message (last_message_at DESC),
    FOREIGN KEY (user_id_1) REFERENCES user_users(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id_2) REFERENCES user_users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='会话表';

-- 消息表
CREATE TABLE IF NOT EXISTS chat_messages (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    conversation_id BIGINT UNSIGNED NOT NULL COMMENT '会话ID',
    sender_id BIGINT UNSIGNED NOT NULL COMMENT '发送者ID',
    receiver_id BIGINT UNSIGNED NOT NULL COMMENT '接收者ID',
    msg_type ENUM('text', 'image', 'voice', 'system') DEFAULT 'text' COMMENT '消息类型',
    content TEXT COMMENT '消息内容',
    media_url VARCHAR(500) COMMENT '媒体文件URL',
    duration INT COMMENT '语音时长(秒)',
    is_ai_generated BOOLEAN DEFAULT FALSE COMMENT '是否AI生成',
    ai_emotion JSON COMMENT 'AI情绪分析',
    is_read BOOLEAN DEFAULT FALSE COMMENT '是否已读',
    read_at TIMESTAMP NULL COMMENT '读取时间',
    is_deleted BOOLEAN DEFAULT FALSE COMMENT '是否删除',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_conversation_time (conversation_id, created_at DESC),
    INDEX idx_sender (sender_id, created_at DESC),
    INDEX idx_receiver_unread (receiver_id, is_read, created_at DESC),
    FOREIGN KEY (conversation_id) REFERENCES chat_conversations(id) ON DELETE CASCADE,
    FOREIGN KEY (sender_id) REFERENCES user_users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='消息表';

-- ============================================
-- 其他表
-- ============================================

-- 审核表
CREATE TABLE IF NOT EXISTS audit_logs (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    target_type ENUM('product', 'user', 'order') NOT NULL COMMENT '目标类型',
    target_id BIGINT UNSIGNED NOT NULL COMMENT '目标ID',
    auditor_id BIGINT UNSIGNED COMMENT '审核人ID',
    status ENUM('pending', 'approved', 'rejected') DEFAULT 'pending' COMMENT '审核状态',
    reason VARCHAR(255) COMMENT '审核原因',
    ai_score DECIMAL(3, 2) COMMENT 'AI评分',
    ai_risk_tags JSON COMMENT 'AI风险标签',
    audited_at TIMESTAMP NULL COMMENT '审核时间',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_target (target_type, target_id),
    INDEX idx_status (status),
    FOREIGN KEY (auditor_id) REFERENCES user_users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='审核表';

-- 收藏表
CREATE TABLE IF NOT EXISTS user_favorites (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    user_id BIGINT UNSIGNED NOT NULL COMMENT '用户ID',
    product_id BIGINT UNSIGNED NOT NULL COMMENT '商品ID',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uk_user_product (user_id, product_id),
    INDEX idx_user (user_id),
    INDEX idx_product (product_id),
    FOREIGN KEY (user_id) REFERENCES user_users(id) ON DELETE CASCADE,
    FOREIGN KEY (product_id) REFERENCES product_items(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='收藏表';

-- 购物车表
CREATE TABLE IF NOT EXISTS cart_items (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    user_id BIGINT UNSIGNED NOT NULL COMMENT '用户ID',
    product_id BIGINT UNSIGNED NOT NULL COMMENT '商品ID',
    quantity INT DEFAULT 1 COMMENT '数量',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uk_user_product (user_id, product_id),
    INDEX idx_user (user_id),
    FOREIGN KEY (user_id) REFERENCES user_users(id) ON DELETE CASCADE,
    FOREIGN KEY (product_id) REFERENCES product_items(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='购物车表';

-- ============================================
-- 初始数据
-- ============================================

-- 初始化品类数据
INSERT INTO dict_product_categories (name, parent_id, sort_order) VALUES
('水果', NULL, 1),
('蔬菜', NULL, 2),
('禽蛋', NULL, 3),
('杂粮', NULL, 4),
('水产', NULL, 5),
('干货', NULL, 6);

-- 初始化水果子品类
INSERT INTO dict_product_categories (name, parent_id, sort_order) VALUES
('苹果', 1, 1),
('橙子', 1, 2),
('香蕉', 1, 3),
('葡萄', 1, 4),
('草莓', 1, 5);

-- ============================================
-- 完成
-- ============================================
