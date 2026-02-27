-- ============================================
-- Migration: 20260227_01_create_users
-- Description: 创建用户相关表
-- Version: 1.0.0
-- Date: 2026-02-27
-- ============================================

-- 用户表
CREATE TABLE IF NOT EXISTS user_users (
    id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '用户ID',
    phone VARCHAR(20) UNIQUE NOT NULL COMMENT '手机号',
    password_hash VARCHAR(255) DEFAULT NULL COMMENT '密码哈希',
    wechat_openid VARCHAR(100) UNIQUE DEFAULT NULL COMMENT '微信OpenID',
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
    INDEX idx_wechat (wechat_openid),
    INDEX idx_location (province, city),
    INDEX idx_credit (credit_score),
    INDEX idx_created (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户表';

-- ============================================
-- Rollback
-- ============================================
-- DROP TABLE IF EXISTS user_users;
