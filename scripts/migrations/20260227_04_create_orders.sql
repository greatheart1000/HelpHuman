-- ============================================
-- Migration: 20260227_04_create_orders
-- Description: 创建订单相关表
-- Version: 1.0.0
-- Date: 2026-02-27
-- ============================================

-- 订单表
CREATE TABLE IF NOT EXISTS order_orders (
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
    FOREIGN KEY (product_id) REFERENCES product_items(id),
    INDEX idx_buyer (buyer_id),
    INDEX idx_seller (seller_id),
    INDEX idx_product (product_id),
    INDEX idx_status (status),
    INDEX idx_order_no (order_no),
    INDEX idx_status_created (status, created_at DESC),
    INDEX idx_buyer_status (buyer_id, status, created_at DESC),
    INDEX idx_seller_status (seller_id, status, created_at DESC)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='订单表';

-- 订单操作日志表
CREATE TABLE IF NOT EXISTS order_logs (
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

-- 物流跟踪表
CREATE TABLE IF NOT EXISTS logistics_traces (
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

-- 购物车表
CREATE TABLE IF NOT EXISTS cart_items (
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

-- 用户收藏表
CREATE TABLE IF NOT EXISTS user_favorites (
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
-- Rollback
-- ============================================
-- DROP TABLE IF EXISTS user_favorites;
-- DROP TABLE IF EXISTS cart_items;
-- DROP TABLE IF EXISTS logistics_traces;
-- DROP TABLE IF EXISTS order_logs;
-- DROP TABLE IF EXISTS order_orders;
