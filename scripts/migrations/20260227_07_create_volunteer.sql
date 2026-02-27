-- ============================================
-- Migration: 20260227_07_create_volunteer
-- Description: 创建志愿者和求助相关表
-- Version: 1.0.0
-- Date: 2026-02-27
-- ============================================

-- 志愿者表
CREATE TABLE IF NOT EXISTS volunteer_profiles (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    user_id BIGINT NOT NULL,

    specialty VARCHAR(100) DEFAULT NULL COMMENT '擅长领域',
    credentials JSON DEFAULT NULL COMMENT '资质证书',
    experience_years INT DEFAULT 0 COMMENT '从业年限',

    background_check_status ENUM('pending', 'passed', 'failed') DEFAULT 'pending',
    background_check_at TIMESTAMP NULL,

    total_help_count INT DEFAULT 0 COMMENT '帮助次数',
    total_hours DECIMAL(5, 1) DEFAULT 0 COMMENT '服务时长',

    rating DECIMAL(2, 1) DEFAULT NULL COMMENT '评分 (0-5)',
    review_count INT DEFAULT 0 COMMENT '评价数量',

    status ENUM('pending', 'active', 'suspended') DEFAULT 'pending',

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id) REFERENCES user_users(id),
    UNIQUE KEY idx_user (user_id),
    INDEX idx_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='志愿者表';

-- 求助表
CREATE TABLE IF NOT EXISTS help_requests (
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
    FOREIGN KEY (matched_volunteer_id) REFERENCES volunteer_profiles(user_id),
    INDEX idx_category (category, status),
    INDEX idx_status (status, created_at),
    INDEX idx_volunteer (matched_volunteer_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='求助表';

-- ============================================
-- Rollback
-- ============================================
-- DROP TABLE IF EXISTS help_requests;
-- DROP TABLE IF EXISTS volunteer_profiles;
