-- ============================================
-- Migration: 20260227_09_seed_data
-- Description: 初始化基础数据
-- Version: 1.0.0
-- Date: 2026-02-27
-- ============================================

-- ============================================
-- 品类数据初始化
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
-- 系统配置初始化
-- ============================================

-- 清空原有配置
DELETE FROM system_configs WHERE id > 0;

-- 插入系统配置
INSERT INTO system_configs (`key`, value, description) VALUES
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

-- ============================================
-- 测试账号
-- ============================================

-- 测试用户 (password_hash 需要在应用启动时通过bcrypt生成)
INSERT INTO user_users (phone, password_hash, nickname, role, is_verified, credit_score) VALUES
('13800000001', '$2a$12$placeholder_hash', '测试管理员', 'admin', TRUE, 100),
('13800000002', '$2a$12$placeholder_hash', '测试果农', 'user', TRUE, 95),
('13800000003', '$2a$12$placeholder_hash', '测试买家', 'user', TRUE, 100);

COMMIT;

-- ============================================
-- Rollback
-- ============================================
-- DELETE FROM user_users WHERE phone IN ('13800000001', '13800000002', '13800000003');
-- DELETE FROM system_configs WHERE id > 0;
-- DELETE FROM dict_product_categories WHERE id > 0;
