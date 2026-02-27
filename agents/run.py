#!/usr/bin/env python3
"""
HelpNet AI Agent System - 启动脚本
"""

import os
import sys
import argparse
import asyncio

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def run_api():
    """启动 API 服务"""
    import uvicorn

    print("="*60)
    print("HelpNet AI Agent API")
    print("="*60)

    uvicorn.run(
        "api.main:app",
        host=os.getenv("API_HOST", "0.0.0.0"),
        port=int(os.getenv("API_PORT", 8000)),
        reload=os.getenv("API_DEBUG", "true").lower() == "true",
        log_level="info"
    )


def run_tests():
    """运行测试"""
    from test_system import main as run_all_tests
    asyncio.run(run_all_tests())


def main():
    parser = argparse.ArgumentParser(description="HelpNet AI Agent System")
    parser.add_argument(
        "command",
        choices=["api", "test", "help"],
        default="help",
        nargs="?",
        help="Command to run: api, test, help"
    )

    args = parser.parse_args()

    if args.command == "api":
        run_api()
    elif args.command == "test":
        run_tests()
    else:
        print("""
HelpNet AI Agent System - 使用指南

命令:
  python run.py api    启动 API 服务
  python run.py test   运行系统测试
  python run.py help   显示帮助信息

API 端点:
  http://localhost:8000/docs        API 文档
  http://localhost:8000/health      健康检查
  http://localhost:8000/api/v1/...  API 接口

环境变量:
  QWEN_API_KEY       通义千问 API Key
  OPENAI_API_KEY     OpenAI API Key
  VECTOR_STORE_MODE  向量存储模式 (memory/milvus)
  API_HOST           API 服务地址
  API_PORT           API 服务端口
        """)


if __name__ == "__main__":
    main()
