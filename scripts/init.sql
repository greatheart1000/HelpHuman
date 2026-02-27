-- 帮助网数据库初始化脚本
-- 版本: 1.0
-- 日期: 2026-02-27

-- 创建数据库
CREATE DATABASE IF NOT EXISTS helpnet DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE helpnet;

-- ============================================
-- 用户相关表
-- ============================================

-- 用户表
CREATE TABLE user_users (
    id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '用户ID',
    phone VARCHAR(20) UNIQUE NOT NULL COMMENT '手机号',
    password_hash VARCHAR(255) DEFAULT NULL COMMENT '密码哈希',
    wechat_openid VARCHAR(100) UNIQUE DEFAULT NULL COMMENT '微信OpenID',
    nickname VARCHAR(50) DEFAULT NULL COMMENT '昵称',
    avatar_url VARCHAR(500) DEFAULT NULL COMMENT '头像URL',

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
    INDEX idx_wechat (wechat_openid),
    INDEX idx_location (province, city),
    INDEX idx_credit (credit_score),
    INDEX idx_created (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户表';

-- ============================================
-- 字典表
-- ============================================

-- 农产品品类字典
CREATE TABLE dict_product_categories (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(50) NOT NULL COMMENT '品类名称',
    parent_id INT DEFAULT NULL COMMENT '父品类ID',
    icon VARCHAR(100) DEFAULT NULL COMMENT '图标',
    sort_order INT DEFAULT 0 COMMENT '排序',
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (parent_id) REFERENCES dict_product_categories(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='农产品品类字典表';

-- ============================================
-- 农产品相关表
-- ============================================

-- 农产品表
CREATE TABLE product_items (
    id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '商品ID',
    seller_id BIGINT NOT NULL COMMENT '卖家ID',
    category_id INT NOT NULL COMMENT '品类ID',

    -- 基本信息
    title VARCHAR(100) NOT NULL COMMENT '商品标题',
    description TEXT NOT NULL COMMENT '商品描述',
    story TEXT DEFAULT NULL COMMENT '农户故事',

    -- 媒体资源
    images JSON NOT NULL COMMENT '图片URL列表',
    video_url VARCHAR(500) DEFAULT NULL COMMENT '视频URL',

    -- 价格库存
    price DECIMAL(10, 2) NOT NULL COMMENT '单价 (元)',
    original_price DECIMAL(10, 2) DEFAULT NULL COMMENT '原价',
    stock INT DEFAULT 0 COMMENT '库存',
    unit VARCHAR(20) DEFAULT '斤' COMMENT '单位',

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
    status ENUM('pending', 'approved', 'rejected', 'sold_out') DEFAULT 'pending',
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

-- ============================================
-- 就业相关表
-- ============================================

-- 招聘岗位表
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
    benefits JSON DEFAULT NULL COMMENT '福利列表',

    -- 工作信息
    work_type ENUM('full_time', 'part_time', 'contract', 'intern') DEFAULT 'full_time',
    work_hours VARCHAR(50) DEFAULT NULL COMMENT '工作时间',

    -- 地理信息
    province VARCHAR(50) NOT NULL,
    city VARCHAR(50) NOT NULL,
    district VARCHAR(50) DEFAULT NULL,
    address VARCHAR(255) DEFAULT NULL,
    latitude DECIMAL(10, 7) DEFAULT NULL,
    longitude DECIMAL(10, 7) DEFAULT NULL,

    -- 联系方式
    contact_person VARCHAR(50) DEFAULT NULL,
    contact_phone VARCHAR(20) DEFAULT NULL,

    -- 状态
    status ENUM('pending', 'approved', 'rejected', 'closed', 'filled') DEFAULT 'pending',
    application_count INT DEFAULT 0,

    -- 时间戳
    published_at TIMESTAMP NULL,
    expires_at TIMESTAMP NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    deleted_at TIMESTAMP NULL,

    FOREIGN KEY (employer_id) REFERENCES user_users(id),
    INDEX idx_employer (employer_id),
    INDEX idx_location (province, city),
    INDEX idx_salary (salary_min, salary_max),
    INDEX idx_status (status, published_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='招聘岗位表';

-- 简历表
CREATE TABLE job_resumes (
    id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '简历ID',
    user_id BIGINT NOT NULL COMMENT '用户ID',

    -- 基本信息
    name VARCHAR(50) NOT NULL,
    gender ENUM('male', 'female') NOT NULL,
    birth_year INT NOT NULL,
    phone VARCHAR(20) NOT NULL,
    email VARCHAR(100) DEFAULT NULL,

    -- 求职意向
    expected_position VARCHAR(100) DEFAULT NULL,
    expected_salary_min INT DEFAULT NULL,
    expected_salary_max INT DEFAULT NULL,
    expected_provinces JSON DEFAULT NULL,

    -- 详细信息
    work_experience JSON DEFAULT NULL COMMENT '工作经历',
    education JSON DEFAULT NULL COMMENT '教育经历',
    skills JSON DEFAULT NULL COMMENT '技能标签',

    -- AI优化
    ai_optimized_resume JSON DEFAULT NULL,
    ai_suggested_positions JSON DEFAULT NULL,

    -- 状态
    status ENUM('draft', 'published', 'hidden') DEFAULT 'draft',
    view_count INT DEFAULT 0,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id) REFERENCES user_users(id),
    INDEX idx_user (user_id),
    INDEX idx_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='简历表';

-- ============================================
-- 订单相关表
-- ============================================

-- 订单表
CREATE TABLE order_orders (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    order_no VARCHAR(32) UNIQUE NOT NULL,

    -- 关联信息
    buyer_id BIGINT NOT NULL,
    seller_id BIGINT NOT NULL,
    product_id BIGINT NOT NULL,

    -- 商品快照
    product_snapshot JSON NOT NULL,

    -- 订单信息
    quantity INT NOT NULL,
    unit_price DECIMAL(10, 2) NOT NULL,
    total_amount DECIMAL(10, 2) NOT NULL,
    freight_fee DECIMAL(10, 2) DEFAULT 0,

    -- 收货信息
    receiver_name VARCHAR(50) NOT NULL,
    receiver_phone VARCHAR(20) NOT NULL,
    receiver_address VARCHAR(255) NOT NULL,

    -- 物流信息
    logistics_company VARCHAR(50) DEFAULT NULL,
    tracking_number VARCHAR(100) DEFAULT NULL,

    -- 状态
    status ENUM('pending', 'paid', 'shipped', 'completed', 'refunded', 'cancelled') DEFAULT 'pending',
    payment_status ENUM('unpaid', 'paid', 'refunded') DEFAULT 'unpaid',

    -- 时间戳
    paid_at TIMESTAMP NULL,
    shipped_at TIMESTAMP NULL,
    completed_at TIMESTAMP NULL,
    auto_confirm_at TIMESTAMP NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    FOREIGN KEY (buyer_id) REFERENCES user_users(id),
    FOREIGN KEY (seller_id) REFERENCES user_users(id),
    INDEX idx_buyer (buyer_id),
    INDEX idx_seller (seller_id),
    INDEX idx_status (status),
    INDEX idx_order_no (order_no)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='订单表';

-- ============================================
-- IM消息相关表
-- ============================================

-- 聊天会话表
CREATE TABLE chat_conversations (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    user1_id BIGINT NOT NULL,
    user2_id BIGINT NOT NULL,
    last_message_id BIGINT DEFAULT NULL,
    last_message_at TIMESTAMP NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    UNIQUE KEY uniq_users (user1_id, user2_id),
    INDEX idx_user1 (user1_id),
    INDEX idx_user2 (user2_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='聊天会话表';

-- 聊天消息表
CREATE TABLE chat_messages (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    conversation_id BIGINT NOT NULL,
    sender_id BIGINT NOT NULL,
    receiver_id BIGINT NOT NULL,

    msg_type ENUM('text', 'image', 'voice', 'video', 'system') NOT NULL,
    content TEXT NOT NULL,
    media_url VARCHAR(500) DEFAULT NULL,
    duration INT DEFAULT NULL,

    is_ai_generated BOOLEAN DEFAULT FALSE,
    ai_emotion JSON DEFAULT NULL,

    is_read BOOLEAN DEFAULT FALSE,
    read_at TIMESTAMP NULL,
    is_deleted BOOLEAN DEFAULT FALSE,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    INDEX idx_conversation (conversation_id, created_at),
    INDEX idx_sender (sender_id),
    INDEX idx_receiver (receiver_id, is_read)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='聊天消息表';

-- ============================================
-- 暖心树洞相关表
-- ============================================

-- 求助表
CREATE TABLE help_requests (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    user_id BIGINT NOT NULL,

    title VARCHAR(100) NOT NULL,
    category ENUM('emotional', 'financial', 'legal', 'medical', 'other') NOT NULL,
    content TEXT NOT NULL,
    images JSON DEFAULT NULL,

    is_anonymous BOOLEAN DEFAULT FALSE,

    ai_emotion_analysis JSON DEFAULT NULL,
    ai_risk_level ENUM('low', 'medium', 'high') DEFAULT 'low',

    matched_volunteer_id BIGINT DEFAULT NULL,
    volunteer_response TEXT DEFAULT NULL,

    status ENUM('pending', 'matched', 'in_progress', 'completed') DEFAULT 'pending',

    view_count INT DEFAULT 0,
    support_count INT DEFAULT 0,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id) REFERENCES user_users(id),
    INDEX idx_category (category, status),
    INDEX idx_status (status, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='求助表';

-- 志愿者表
CREATE TABLE volunteer_profiles (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    user_id BIGINT NOT NULL,

    specialty VARCHAR(100) DEFAULT NULL,
    credentials JSON DEFAULT NULL,
    experience_years INT DEFAULT 0,

    background_check_status ENUM('pending', 'passed', 'failed') DEFAULT 'pending',
    background_check_at TIMESTAMP NULL,

    total_help_count INT DEFAULT 0,
    total_hours DECIMAL(5, 1) DEFAULT 0,

    rating DECIMAL(2, 1) DEFAULT NULL,
    review_count INT DEFAULT 0,

    status ENUM('pending', 'active', 'suspended') DEFAULT 'pending',

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id) REFERENCES user_users(id),
    UNIQUE KEY idx_user (user_id),
    INDEX idx_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='志愿者表';

-- ============================================
-- 审核系统
-- ============================================

-- 审核日志表
CREATE TABLE audit_logs (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    target_type ENUM('product', 'job', 'resume', 'help') NOT NULL,
    target_id BIGINT NOT NULL,

    auditor_id BIGINT DEFAULT NULL,
    status ENUM('pending', 'approved', 'rejected') DEFAULT 'pending',
    reason VARCHAR(255) DEFAULT NULL,

    ai_score DECIMAL(3, 2) DEFAULT NULL,
    ai_risk_tags JSON DEFAULT NULL,

    audited_at TIMESTAMP NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    INDEX idx_target (target_type, target_id),
    INDEX idx_status (status, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='审核表';

-- ============================================
-- 系统配置
-- ============================================

-- 系统配置表
CREATE TABLE system_configs (
    id INT PRIMARY KEY AUTO_INCREMENT,
    key VARCHAR(100) UNIQUE NOT NULL,
    value TEXT NOT NULL,
    description VARCHAR(255) DEFAULT NULL,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='系统配置表';

-- ============================================
-- 初始化数据
-- ============================================

-- 插入农产品品类
INSERT INTO dict_product_categories (name, parent_id) VALUES
('水果', NULL),
('蔬菜', NULL),
('禽蛋', NULL),
('粮食', NULL),
('干货', NULL);

INSERT INTO dict_product_categories (name, parent_id) VALUES
('苹果', 1),
('橙子', 1),
('梨', 1),
('葡萄', 1),
('白菜', 2),
('萝卜', 2),
('西红柿', 2),
('鸡蛋', 3),
('鸭蛋', 3),
('大米', 4),
('小麦', 4),
('玉米', 4);

-- 插入系统配置
INSERT INTO system_configs (key, value, description) VALUES
('ai.model.text', 'qwen:turbo', '文本生成模型'),
('ai.model.vision', 'qwen:vl-plus', '视觉模型'),
('order.auto_confirm_days', '7', '自动确认收货天数'),
('order.max_cancel_hours', '24', '订单可取消时间(小时)'),
('product.need_audit', 'true', '商品是否需要审核'),
('user.default_credit_score', '100', '默认信用分');

-- ============================================
-- 创建测试账号
-- ============================================

-- 测试用户
INSERT INTO user_users (phone, password_hash, nickname, role, is_verified, credit_score) VALUES
('13800000001', '$2a$12$test', '测试管理员', 'admin', TRUE, 100),
('13800000002', '$2a$12$test', '测试果农', 'user', TRUE, 95),
('13800000003', '$2a$12$test', '测试买家', 'user', TRUE, 100);

-- 注: password_hash 的实际值需要在应用启动时通过bcrypt生成
-- 上述测试密码均为: 123456

-- ============================================
-- 收藏表
-- ============================================

CREATE TABLE user_favorites (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    user_id BIGINT NOT NULL,
    product_id BIGINT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id) REFERENCES user_users(id) ON DELETE CASCADE,
    FOREIGN KEY (product_id) REFERENCES product_items(id) ON DELETE CASCADE,
    UNIQUE KEY uniq_user_product (user_id, product_id),
    INDEX idx_user (user_id),
    INDEX idx_created (created_at DESC)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户收藏表';

-- ============================================
-- 购物车表
-- ============================================

CREATE TABLE cart_items (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    user_id BIGINT NOT NULL,
    product_id BIGINT NOT NULL,
    quantity INT NOT NULL DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id) REFERENCES user_users(id) ON DELETE CASCADE,
    FOREIGN KEY (product_id) REFERENCES product_items(id) ON DELETE CASCADE,
    UNIQUE KEY uniq_user_product (user_id, product_id),
    INDEX idx_user (user_id),
    INDEX idx_updated (updated_at DESC)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='购物车表';

-- ============================================
-- 物流跟踪表
-- ============================================

CREATE TABLE logistics_traces (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    order_id BIGINT NOT NULL,
    status VARCHAR(50) NOT NULL COMMENT '物流状态',
    description VARCHAR(255) NOT NULL COMMENT '状态描述',
    location VARCHAR(100) DEFAULT NULL COMMENT '当前位置',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (order_id) REFERENCES order_orders(id) ON DELETE CASCADE,
    INDEX idx_order (order_id),
    INDEX idx_created (created_at DESC)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='物流跟踪表';

-- ============================================
-- 订单操作日志表
-- ============================================

CREATE TABLE order_logs (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    order_id BIGINT NOT NULL,
    operator_id BIGINT NOT NULL COMMENT '操作人ID',
    action ENUM('create', 'pay', 'ship', 'confirm', 'refund', 'cancel') NOT NULL COMMENT '操作类型',
    remark VARCHAR(255) DEFAULT NULL COMMENT '备注',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (order_id) REFERENCES order_orders(id) ON DELETE CASCADE,
    FOREIGN KEY (operator_id) REFERENCES user_users(id),
    INDEX idx_order (order_id),
    INDEX idx_created (created_at DESC)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='订单操作日志表';

-- ============================================
-- 优化索引 - 添加复合索引和全文索引
-- ============================================

-- 产品表添加复合索引
ALTER TABLE product_items
    ADD INDEX idx_category_status (category_id, status, published_at DESC) AFTER idx_price,
    ADD INDEX idx_seller_status (seller_id, status);

-- 产品表添加全文索引 (需要 MySQL 5.7.6+)
ALTER TABLE product_items
    ADD FULLTEXT INDEX ft_title_description (title, description) WITH PARSER ngram;

-- 订单表添加复合索引
ALTER TABLE order_orders
    ADD INDEX idx_buyer_status (buyer_id, status, created_at DESC) AFTER idx_order_no,
    ADD INDEX idx_seller_status (seller_id, status, created_at DESC);

-- 聊天消息表添加复合索引
ALTER TABLE chat_messages
    ADD INDEX idx_receiver_unread (receiver_id, is_read, created_at DESC);

-- ============================================
-- 更新品类数据 - 添加更多品类
-- ============================================

-- 清空原有品类数据
DELETE FROM dict_product_categories WHERE id > 0;

-- 一级品类
INSERT INTO dict_product_categories (name, parent_id, sort_order, is_active) VALUES
('水果', NULL, 1, TRUE),
('蔬菜', NULL, 2, TRUE),
('禽蛋', NULL, 3, TRUE),
('杂粮', NULL, 4, TRUE),
('水产', NULL, 5, TRUE),
('干货', NULL, 6, TRUE);

-- 二级品类 (水果)
INSERT INTO dict_product_categories (name, parent_id, sort_order, is_active) VALUES
('苹果', 1, 1, TRUE),
('橙子', 1, 2, TRUE),
('香蕉', 1, 3, TRUE),
('葡萄', 1, 4, TRUE),
('草莓', 1, 5, TRUE),
('芒果', 1, 6, TRUE),
('樱桃', 1, 7, TRUE),
('西瓜', 1, 8, TRUE),
('梨', 1, 9, TRUE),
('桃子', 1, 10, TRUE);

-- 二级品类 (蔬菜)
INSERT INTO dict_product_categories (name, parent_id, sort_order, is_active) VALUES
('白菜', 2, 1, TRUE),
('萝卜', 2, 2, TRUE),
('西红柿', 2, 3, TRUE),
('黄瓜', 2, 4, TRUE),
('豆角', 2, 5, TRUE),
('茄子', 2, 6, TRUE),
('菠菜', 2, 7, TRUE),
('土豆', 2, 8, TRUE),
('辣椒', 2, 9, TRUE),
('洋葱', 2, 10, TRUE);

-- 二级品类 (禽蛋)
INSERT INTO dict_product_categories (name, parent_id, sort_order, is_active) VALUES
('鸡蛋', 3, 1, TRUE),
('鸭蛋', 3, 2, TRUE),
('鹅蛋', 3, 3, TRUE),
('鹌鹑蛋', 3, 4, TRUE);

-- 二级品类 (杂粮)
INSERT INTO dict_product_categories (name, parent_id, sort_order, is_active) VALUES
('大米', 4, 1, TRUE),
('小麦', 4, 2, TRUE),
('玉米', 4, 3, TRUE),
('小米', 4, 4, TRUE),
('黄豆', 4, 5, TRUE),
('红豆', 4, 6, TRUE),
('绿豆', 4, 7, TRUE);

-- 二级品类 (水产)
INSERT INTO dict_product_categories (name, parent_id, sort_order, is_active) VALUES
('淡水鱼', 5, 1, TRUE),
('海鲜', 5, 2, TRUE),
('虾类', 5, 3, TRUE),
('蟹类', 5, 4, TRUE);

-- 二级品类 (干货)
INSERT INTO dict_product_categories (name, parent_id, sort_order, is_active) VALUES
('菌菇', 6, 1, TRUE),
('干菜', 6, 2, TRUE),
('豆制品', 6, 3, TRUE),
('调料', 6, 4, TRUE);

-- ============================================
-- 更新系统配置数据
-- ============================================

-- 清空原有配置
DELETE FROM system_configs WHERE id > 0;

-- 插入系统配置
INSERT INTO system_configs (key, value, description) VALUES
-- AI配置
('ai.model.text', 'qwen:turbo', '文本生成模型'),
('ai.model.vision', 'qwen:vl-plus', '视觉模型'),
('ai.model.embedding', 'text-embedding-v3', '文本嵌入模型'),
('product.auto_audit', 'true', '是否开启AI自动审核'),
('product.auto_audit_threshold', '0.8', 'AI审核自动通过阈值'),
-- 订单配置
('order.auto_confirm_days', '7', '自动确认收货天数'),
('order.max_refund_hours', '24', '可申请退款小时数'),
('order.max_cancel_hours', '24', '订单可取消时间(小时)'),
-- 文件配置
('image.max_count', '9', '商品图片最大数量'),
('image.max_size_mb', '5', '单张图片最大尺寸(MB)'),
('video.max_duration_sec', '60', '视频最大时长(秒)'),
('voice.max_duration_sec', '60', '语音最大时长(秒)'),
-- 用户配置
('user.default_credit_score', '100', '默认信用分'),
-- 搜索配置
('search.default_radius_km', '500', '默认搜索半径(公里)'),
-- 系统配置
('system.maintenance_mode', 'false', '维护模式开关'),
('system.version', '1.0.0', '系统版本号');

COMMIT;
