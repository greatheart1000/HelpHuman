-- ============================================
-- Migration: 20260227_06_create_jobs
-- Description: 创建就业相关表
-- Version: 1.0.0
-- Date: 2026-02-27
-- ============================================

-- 招聘岗位表
CREATE TABLE IF NOT EXISTS job_positions (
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
CREATE TABLE IF NOT EXISTS job_resumes (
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
-- Rollback
-- ============================================
-- DROP TABLE IF EXISTS job_resumes;
-- DROP TABLE IF EXISTS job_positions;
