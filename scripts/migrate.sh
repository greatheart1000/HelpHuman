#!/bin/bash
# ============================================
# 数据库迁移执行脚本
# Description: 按顺序执行所有迁移文件
# Version: 1.0.0
# Date: 2026-02-27
# ============================================

# 数据库配置
DB_HOST="localhost"
DB_PORT="3306"
DB_NAME="helpnet"
DB_USER="root"
DB_PASS="your_password"

# 迁移文件目录
MIGRATIONS_DIR="$(dirname "$0")/migrations"

# 颜色输出
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${YELLOW}===========================================${NC}"
echo -e "${YELLOW}HelpNet 数据库迁移工具${NC}"
echo -e "${YELLOW}===========================================${NC}"

# 检查 MySQL 连接
echo -e "\n${YELLOW}检查数据库连接...${NC}"
mysql -h${DB_HOST} -P${DB_PORT} -u${DB_USER} -p${DB_PASS} -e "SELECT 1;" > /dev/null 2>&1
if [ $? -ne 0 ]; then
    echo -e "${RED}数据库连接失败，请检查配置${NC}"
    exit 1
fi
echo -e "${GREEN}数据库连接成功${NC}"

# 创建数据库 (如果不存在)
echo -e "\n${YELLOW}创建数据库...${NC}"
mysql -h${DB_HOST} -P${DB_PORT} -u${DB_USER} -p${DB_PASS} -e "CREATE DATABASE IF NOT EXISTS ${DB_NAME} DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
echo -e "${GREEN}数据库就绪${NC}"

# 创建迁移记录表
echo -e "\n${YELLOW}初始化迁移记录...${NC}"
mysql -h${DB_HOST} -P${DB_PORT} -u${DB_USER} -p${DB_PASS} ${DB_NAME} << 'EOFSQL'
CREATE TABLE IF NOT EXISTS schema_migrations (
    id INT PRIMARY KEY AUTO_INCREMENT,
    version VARCHAR(20) UNIQUE NOT NULL,
    name VARCHAR(255) NOT NULL,
    executed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='数据库迁移记录表';
EOFSQL

# 执行迁移文件
echo -e "\n${YELLOW}开始执行迁移...${NC}"

for migration_file in ${MIGRATIONS_DIR}/*.sql; do
    if [ -f "$migration_file" ]; then
        filename=$(basename "$migration_file")
        version=$(echo "$filename" | cut -d'_' -f1)
        name=$(echo "$filename" | cut -d'_' -f2- | sed 's/.sql$//')
        
        # 检查是否已执行
        executed=$(mysql -h${DB_HOST} -P${DB_PORT} -u${DB_USER} -p${DB_PASS} ${DB_NAME} -N -e "SELECT COUNT(*) FROM schema_migrations WHERE version='${version}';")
        
        if [ "$executed" -gt 0 ]; then
            echo -e "${YELLOW}[跳过]${NC} $filename (已执行)"
        else
            echo -e "${GREEN}[执行]${NC} $filename"
            mysql -h${DB_HOST} -P${DB_PORT} -u${DB_USER} -p${DB_PASS} ${DB_NAME} < "$migration_file"
            
            if [ $? -eq 0 ]; then
                mysql -h${DB_HOST} -P${DB_PORT} -u${DB_USER} -p${DB_PASS} ${DB_NAME} -e "INSERT INTO schema_migrations (version, name) VALUES ('${version}', '${name}');"
                echo -e "${GREEN}  ✓ 完成${NC}"
            else
                echo -e "${RED}  ✗ 失败${NC}"
                exit 1
            fi
        fi
    fi
done

# 显示迁移状态
echo -e "\n${YELLOW}===========================================${NC}"
echo -e "${YELLOW}迁移执行完成${NC}"
echo -e "${YELLOW}===========================================${NC}"
echo -e "\n执行的迁移:"
mysql -h${DB_HOST} -P${DB_PORT} -u${DB_USER} -p${DB_PASS} ${DB_NAME} -e "SELECT version, name, executed_at FROM schema_migrations ORDER BY id;"

echo -e "\n${GREEN}数据库迁移完成！${NC}"
