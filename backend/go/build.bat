@echo off
REM HelpNet Backend Build Script for Windows
REM Usage: build.bat [dev|prod]

setlocal

REM 设置Go环境
set GOOS=windows
set GOARCH=amd64

REM 获取构建模式
set BUILD_MODE=%1
if "%BUILD_MODE%"=="" set BUILD_MODE=dev

echo ========================================
echo HelpNet Backend Build Script
echo Mode: %BUILD_MODE%
echo ========================================

REM 切换到脚本所在目录
cd /d "%~dp0"

REM 下载依赖
echo.
echo [1/3] Downloading dependencies...
go mod tidy
if %errorlevel% neq 0 (
    echo ERROR: Failed to download dependencies
    exit /b 1
)

REM 验证代码
echo.
echo [2/3] Verifying code...
go vet ./...
if %errorlevel% neq 0 (
    echo WARNING: Code verification failed, continuing...
)

REM 构建
echo.
echo [3/3] Building...
if "%BUILD_MODE%"=="prod" (
    set CGO_ENABLED=0
    go build -ldflags="-s -w" -o helpnet-server.exe ./cmd/server
) else (
    go build -o helpnet-server.exe ./cmd/server
)

if %errorlevel% neq 0 (
    echo ERROR: Build failed
    exit /b 1
)

echo.
echo ========================================
echo Build completed successfully!
echo Output: helpnet-server.exe
echo ========================================

REM 显示文件信息
dir helpnet-server.exe

endlocal
