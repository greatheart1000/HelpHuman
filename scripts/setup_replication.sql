-- ============================================
-- MySQL主从复制配置脚本
-- Description: 配置主从复制实现读写分离
-- Version: 1.0.0
-- Date: 2026-02-27
-- ============================================

-- ============================================
-- 主库配置
-- ============================================

-- 1. 创建复制用户
CREATE USER IF NOT EXISTS 'replication_user'@'%' IDENTIFIED BY 'ChangeThisPassword123!';

-- 2. 授予复制权限
GRANT REPLICATION SLAVE ON *.* TO 'replication_user'@'%';

-- 3. 刷新权限
FLUSH PRIVILEGES;

-- 4. 查看主库状态 (记录 File 和 Position 值)
SHOW MASTER STATUS;

-- ============================================
-- 从库配置
-- ============================================

-- 5. 停止从库复制 (如果已运行)
-- STOP SLAVE;

-- 6. 配置从库连接主库信息
-- CHANGE MASTER TO
--   MASTER_HOST='主库IP地址',
--   MASTER_USER='replication_user',
--   MASTER_PASSWORD='ChangeThisPassword123!',
--   MASTER_LOG_FILE='记录的File值',
--   MASTER_LOG_POS=记录的Position值,
--   MASTER_CONNECT_RETRY=10;

-- 7. 启动从库复制
-- START SLAVE;

-- 8. 查看从库状态
-- SHOW SLAVE STATUS\G

-- ============================================
-- 读写分离应用层配置建议
-- ============================================

-- Go 示例:
-- dbWrite: 主库连接
-- dbRead: 从库连接列表 (轮询负载均衡)

-- func GetDB(mode string) *gorm.DB {
--     switch mode {
--     case "write":
--         return dbWrite
--     case "read":
--         return dbRead[rand.Intn(len(dbRead))]
--     default:
--         return dbWrite
--     }
-- }
