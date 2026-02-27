#!/bin/bash
# HelpNet Backend Build Script for Linux/Mac
# Usage: ./build.sh [dev|prod]

set -e

# 获取构建模式
BUILD_MODE=${1:-dev}

echo "========================================"
echo "HelpNet Backend Build Script"
echo "Mode: $BUILD_MODE"
echo "========================================"

# 切换到脚本所在目录
cd "$(dirname "$0")"

# 下载依赖
echo ""
echo "[1/3] Downloading dependencies..."
go mod tidy

# 验证代码
echo ""
echo "[2/3] Verifying code..."
go vet ./... || echo "WARNING: Code verification failed, continuing..."

# 构建
echo ""
echo "[3/3] Building..."
if [ "$BUILD_MODE" = "prod" ]; then
    CGO_ENABLED=0 go build -ldflags="-s -w" -o helpnet-server ./cmd/server
else
    go build -o helpnet-server ./cmd/server
fi

echo ""
echo "========================================"
echo "Build completed successfully!"
echo "Output: helpnet-server"
echo "========================================"

# 显示文件信息
ls -la helpnet-server
