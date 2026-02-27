-- ============================================
-- 数据库用户权限配置脚本
-- Description: 创建应用所需数据库用户和权限
-- Version: 1.0.0
-- Date: 2026-02-27
-- ============================================

-- 1. 应用主用户 (读写权限)
CREATE USER IF NOT EXISTS 'helpnet_app'@'%' IDENTIFIED BY 'ChangeAppPassword123!';
GRANT SELECT, INSERT, UPDATE, DELETE ON helpnet.* TO 'helpnet_app'@'%';
GRANT EXECUTE ON PROCEDURE helpnet.* TO 'helpnet_app'@'%';
GRANT EXECUTE ON FUNCTION helpnet.* TO 'helpnet_app'@'%';

-- 2. 只读用户 (报表/查询)
CREATE USER IF NOT EXISTS 'helpnet_readonly'@'%' IDENTIFIED BY 'ChangeReadPassword123!';
GRANT SELECT ON helpnet.* TO 'helpnet_readonly'@'%';

-- 3. 管理员用户 (DDL权限)
CREATE USER IF NOT EXISTS 'helpnet_admin'@'%' IDENTIFIED BY 'ChangeAdminPassword123!';
GRANT ALL PRIVILEGES ON helpnet.* TO 'helpnet_admin'@'%';
GRANT CREATE USER, RELOAD, PROCESS ON *.* TO 'helpnet_admin'@'%';

-- 4. 备份用户
CREATE USER IF NOT EXISTS 'helpnet_backup'@'%' IDENTIFIED BY 'ChangeBackupPassword123!';
GRANT SELECT, LOCK TABLES, SHOW VIEW, EVENT, TRIGGER ON helpnet.* TO 'helpnet_backup'@'%';
GRANT RELOAD ON *.* TO 'helpnet_backup'@'%';

-- 5. 刷新权限
FLUSH PRIVILEGES;
