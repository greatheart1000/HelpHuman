-- ============================================
-- Migration: 20260227_03_create_products
-- Description: 创建农产品相关表
-- Version: 1.0.0
-- Date: 2026-02-27
-- ============================================

-- 农产品表
CREATE TABLE IF NOT EXISTS product_items (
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
    INDEX idx_price (price),
    INDEX idx_category_status (category_id, status, published_at DESC),
    INDEX idx_seller_status (seller_id, status),
    FULLTEXT INDEX ft_title_description (title, description) WITH PARSER ngram
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='农产品表';

-- ============================================
-- Rollback
-- ============================================
-- DROP TABLE IF EXISTS product_items;
