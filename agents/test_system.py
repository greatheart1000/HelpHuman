"""
HelpNet AI Agent System - 测试脚本
用于验证各模块是否正常工作
"""

import asyncio
import sys
import os

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from loguru import logger


async def test_llm_client():
    """测试 LLM 客户端"""
    print("\n" + "="*50)
    print("测试 LLM 客户端")
    print("="*50)

    try:
        from agents.shared.llm.base import get_llm, LLMProvider

        llm = get_llm()
        print(f"LLM Provider: {llm.provider.value}")
        print(f"LLM Model: {llm.model}")

        # 测试简单调用（需要配置 API Key）
        # response = await llm.achat([{"role": "user", "content": "你好"}])
        # print(f"Response: {response.content}")

        print("LLM 客户端初始化成功!")
        return True

    except Exception as e:
        print(f"LLM 客户端测试失败: {e}")
        return False


async def test_vector_store():
    """测试向量存储"""
    print("\n" + "="*50)
    print("测试向量存储")
    print("="*50)

    try:
        from agents.shared.vector_store import get_vector_store
        import numpy as np

        store = get_vector_store(use_memory=True)
        print(f"向量存储类型: {type(store.store).__name__}")

        # 测试插入
        vectors = [np.random.rand(768).tolist()]
        texts = ["测试文本"]
        metadatas = [{"test": True}]

        await store.insert(vectors, texts, metadatas, ["test"])
        print(f"插入向量数量: {store.count()}")

        # 测试搜索
        results = await store.search(np.random.rand(768), top_k=1)
        print(f"搜索结果数量: {len(results)}")

        print("向量存储测试成功!")
        return True

    except Exception as e:
        print(f"向量存储测试失败: {e}")
        return False


async def test_prompt_manager():
    """测试 Prompt 管理器"""
    print("\n" + "="*50)
    print("测试 Prompt 管理器")
    print("="*50)

    try:
        from agents.shared.prompts import get_prompt_manager, PromptType

        manager = get_prompt_manager()

        # 列出所有 Prompt
        prompts = manager.list_prompts()
        print(f"可用 Prompt 数量: {len(prompts)}")

        # 测试格式化
        formatted = manager.get(
            PromptType.SENTIMENT_ANALYSIS,
            text="我今天很开心"
        )
        print(f"格式化 Prompt 长度: {len(formatted)}")

        print("Prompt 管理器测试成功!")
        return True

    except Exception as e:
        print(f"Prompt 管理器测试失败: {e}")
        return False


async def test_coordinator():
    """测试协调器"""
    print("\n" + "="*50)
    print("测试协调器")
    print("="*50)

    try:
        from agents.coordinator.langgraph_coordinator import get_coordinator

        coordinator = get_coordinator()
        print(f"已初始化 Agent 数量: {len(coordinator.agents)}")

        for agent_type in coordinator.agents:
            print(f"  - {agent_type.value}")

        # 测试意图识别
        intent = await coordinator.recognize_intent("我想卖苹果")
        print(f"意图识别结果: {intent.category.value}")
        print(f"置信度: {intent.confidence}")
        print(f"匹配的 Agent: {intent.agent_type.value}")

        print("协调器测试成功!")
        return True

    except Exception as e:
        print(f"协调器测试失败: {e}")
        return False


async def test_streaming():
    """测试流式输出"""
    print("\n" + "="*50)
    print("测试流式输出")
    print("="*50)

    try:
        from agents.shared.streaming import StreamingChunk, TokenCounter

        # 测试 StreamingChunk
        chunk = StreamingChunk(
            content="测试内容",
            metadata={"step": "test"},
            is_final=False
        )
        sse = chunk.to_sse()
        print(f"SSE 格式: {sse[:50]}...")

        # 测试 TokenCounter
        counter = TokenCounter(max_tokens=4000)
        counter.add_input(100)
        counter.add_output(200)
        usage = counter.get_usage()
        print(f"Token 使用: {usage['total_tokens']}")
        print(f"使用百分比: {usage['usage_percentage']:.1%}")

        print("流式输出测试成功!")
        return True

    except Exception as e:
        print(f"流式输出测试失败: {e}")
        return False


async def main():
    """运行所有测试"""
    print("\n" + "#"*60)
    print("# HelpNet AI Agent System - 系统测试")
    print("#"*60)

    results = {}

    # 运行测试
    results["LLM 客户端"] = await test_llm_client()
    results["向量存储"] = await test_vector_store()
    results["Prompt 管理器"] = await test_prompt_manager()
    results["协调器"] = await test_coordinator()
    results["流式输出"] = await test_streaming()

    # 打印结果
    print("\n" + "="*50)
    print("测试结果汇总")
    print("="*50)

    passed = 0
    failed = 0
    for name, result in results.items():
        status = "通过" if result else "失败"
        print(f"  {name}: {status}")
        if result:
            passed += 1
        else:
            failed += 1

    print(f"\n总计: {passed} 通过, {failed} 失败")

    return failed == 0


if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)
