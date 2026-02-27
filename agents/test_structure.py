"""
HelpNet AI Agent System - 代码结构验证脚本
验证代码结构和语法是否正确（不依赖外部库）
"""

import ast
import os
import sys


def validate_python_file(filepath):
    """验证 Python 文件语法"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        ast.parse(content)
        return True, None
    except SyntaxError as e:
        return False, str(e)
    except Exception as e:
        return False, str(e)


def check_file_exists(filepath):
    """检查文件是否存在"""
    return os.path.exists(filepath)


def main():
    print("\n" + "#"*60)
    print("# HelpNet AI Agent System - 代码结构验证")
    print("#"*60)

    base_path = os.path.dirname(os.path.abspath(__file__))

    # 需要验证的文件
    files_to_check = [
        # 核心模块
        ("shared/llm/base.py", "LLM 基础接口"),
        ("shared/vector_store.py", "向量存储"),
        ("shared/prompts.py", "Prompt 模板"),
        ("shared/streaming.py", "流式输出"),

        # Agent 实现
        ("runtime/agricultural/agent.py", "农业 Agent"),
        ("runtime/comfort/agent.py", "心理陪伴 Agent"),
        ("runtime/job_matching/agent.py", "求职匹配 Agent"),

        # 协调器
        ("coordinator/langgraph_coordinator.py", "协调器"),

        # API
        ("api/main.py", "API 服务"),

        # 初始化文件
        ("__init__.py", "主模块初始化"),
        ("shared/__init__.py", "共享模块初始化"),
        ("shared/llm/__init__.py", "LLM 模块初始化"),
        ("runtime/__init__.py", "运行时模块初始化"),
        ("runtime/agricultural/__init__.py", "农业模块初始化"),
        ("runtime/comfort/__init__.py", "心理陪伴模块初始化"),
        ("runtime/job_matching/__init__.py", "求职匹配模块初始化"),
    ]

    results = {
        "passed": [],
        "failed": [],
        "missing": []
    }

    print("\n文件检查:")
    print("-" * 60)

    for relative_path, description in files_to_check:
        filepath = os.path.join(base_path, relative_path)

        if not check_file_exists(filepath):
            results["missing"].append((relative_path, description))
            status = "缺失"
        else:
            is_valid, error = validate_python_file(filepath)
            if is_valid:
                results["passed"].append((relative_path, description))
                status = "通过"
            else:
                results["failed"].append((relative_path, description, error))
                status = f"语法错误: {error}"

        print(f"  [{status}] {description} ({relative_path})")

    # 打印结果
    print("\n" + "="*60)
    print("验证结果汇总")
    print("="*60)

    print(f"\n通过: {len(results['passed'])}")
    for path, desc in results['passed']:
        print(f"  + {desc}")

    if results['failed']:
        print(f"\n失败: {len(results['failed'])}")
        for path, desc, error in results['failed']:
            print(f"  - {desc}: {error}")

    if results['missing']:
        print(f"\n缺失: {len(results['missing'])}")
        for path, desc in results['missing']:
            print(f"  ? {desc}")

    # 检查目录结构
    print("\n" + "="*60)
    print("目录结构")
    print("="*60)

    dirs_to_check = [
        "shared",
        "shared/llm",
        "runtime",
        "runtime/agricultural",
        "runtime/comfort",
        "runtime/job_matching",
        "coordinator",
        "api",
    ]

    for dir_name in dirs_to_check:
        dir_path = os.path.join(base_path, dir_name)
        exists = os.path.isdir(dir_path)
        status = "存在" if exists else "缺失"
        print(f"  [{status}] {dir_name}/")

    # 总结
    total = len(files_to_check)
    passed = len(results['passed'])
    print("\n" + "="*60)
    print(f"总计: {passed}/{total} 文件通过验证")
    print("="*60)

    return len(results['failed']) == 0 and len(results['missing']) == 0


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
