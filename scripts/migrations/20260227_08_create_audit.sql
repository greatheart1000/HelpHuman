-- ============================================
-- Migration: 20260227_08_create_audit
-- Description: 创建审核表
-- Version: 1.0.0
-- Date: 2026-02-27
-- ============================================

-- 审核日志表
CREATE TABLE IF NOT EXISTS audit_logs (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    target_type ENUM('product', 'job', 'resume', 'help') NOT NULL,
    target_id BIGINT NOT NULL,

    auditor_id BIGINT DEFAULT NULL,
    status ENUM('pending', 'approved', 'rejected') DEFAULT 'pending',
    reason VARCHAR(255) DEFAULT NULL,

    ai_score DECIMAL(3, 2) DEFAULT NULL COMMENT 'AI可信度分数 (0-1)',
    ai_risk_tags JSON DEFAULT NULL COMMENT 'AI识别的风险标签',

    audited_at TIMESTAMP NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    INDEX idx_target (target_type, target_id),
    INDEX idx_status (status, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='审核表';

-- ============================================
-- Rollback
-- ============================================
-- DROP TABLE IF EXISTS audit_logs;
