#!/usr/bin/env python
"""
索引构建脚本
用于构建向量搜索索引，包括：
- 意图关键词向量索引
- 岗位向量索引
- 知识库向量索引
"""

import asyncio
import argparse
import json
import os
import sys
from pathlib import Path
from typing import List, Dict, Any

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from loguru import logger
from dotenv import load_dotenv

load_dotenv()


async def build_intent_index():
    """构建意图关键词向量索引"""
    from shared.embeddings import get_embedding_service
    from shared.vector_store import get_vector_store
    from shared.intent_config import get_intent_config

    logger.info("Building intent keyword index...")

    # 获取服务实例
    embedding_service = get_embedding_service()
    vector_store = get_vector_store(collection_name="intent_keywords_index")
    intent_config = get_intent_config()

    # 获取所有意图和关键词
    intents = intent_config.get_all_intents()

    texts = []
    metadatas = []
    categories = []

    for intent_name, intent_def in intents.items():
        # 为每个意图创建文本表示
        text_parts = [
            f"意图: {intent_name}",
            f"描述: {intent_def.description}",
            f"关键词: {', '.join(intent_def.keywords[:10])}",  # 限制关键词数量
            f"示例: {', '.join(intent_def.examples[:3])}"  # 限制示例数量
        ]
        text = " ".join(text_parts)
        texts.append(text)

        metadatas.append({
            "intent_name": intent_name,
            "agent_type": intent_def.agent_type,
            "keywords": intent_def.keywords,
            "priority": intent_def.priority
        })
        categories.append("intent")

    if not texts:
        logger.warning("No intents found to index")
        return False

    # 生成向量
    logger.info(f"Generating embeddings for {len(texts)} intents...")
    embeddings = await embedding_service.embed(texts)

    # 插入向量数据库
    logger.info("Inserting into vector store...")
    await vector_store.insert(
        vectors=embeddings,
        texts=texts,
        metadatas=metadatas,
        categories=categories
    )

    logger.info(f"Intent index built successfully: {len(texts)} intents indexed")
    return True


async def build_job_index(jobs_file: str = None):
    """
    构建岗位向量索引

    Args:
        jobs_file: 岗位数据文件路径 (JSON 格式)
    """
    from shared.job_search import get_job_search_engine

    logger.info("Building job index...")

    # 获取搜索引擎
    search_engine = get_job_search_engine()

    # 加载岗位数据
    if jobs_file and os.path.exists(jobs_file):
        logger.info(f"Loading jobs from file: {jobs_file}")
        with open(jobs_file, 'r', encoding='utf-8') as f:
            jobs = json.load(f)
    else:
        logger.info("Using mock job data")
        jobs = search_engine.get_mock_jobs()

    if not jobs:
        logger.warning("No jobs found to index")
        return False

    # 索引岗位
    logger.info(f"Indexing {len(jobs)} jobs...")
    success = await search_engine.index_jobs(jobs)

    if success:
        logger.info(f"Job index built successfully: {len(jobs)} jobs indexed")
    else:
        logger.error("Failed to build job index")

    return success


async def build_knowledge_index(
    category: str = "all",
    data_file: str = None
):
    """
    构建知识库向量索引

    Args:
        category: 知识库类型 (agricultural, psychological, job, general, all)
        data_file: 知识数据文件路径 (JSON 格式)
    """
    from shared.embeddings import get_embedding_service
    from shared.vector_store import get_vector_store, RAGKnowledgeBase

    logger.info(f"Building knowledge index for category: {category}")

    # 获取服务实例
    embedding_service = get_embedding_service()
    vector_store = get_vector_store(collection_name="knowledge_index")
    kb = RAGKnowledgeBase(vector_store)
    kb.set_embedding_func(embedding_service.embed)

    # 加载知识数据
    knowledge_data = {}

    if data_file and os.path.exists(data_file):
        logger.info(f"Loading knowledge from file: {data_file}")
        with open(data_file, 'r', encoding='utf-8') as f:
            knowledge_data = json.load(f)
    else:
        # 使用默认模拟数据
        logger.info("Using mock knowledge data")
        knowledge_data = _get_mock_knowledge_data()

    # 确定要索引的类别
    categories_to_index = []
    if category == "all":
        categories_to_index = [
            RAGKnowledgeBase.TYPE_AGRICULTURAL,
            RAGKnowledgeBase.TYPE_PSYCHOLOGICAL,
            RAGKnowledgeBase.TYPE_JOB,
            RAGKnowledgeBase.TYPE_GENERAL
        ]
    else:
        categories_to_index = [category]

    # 索引每个类别的知识
    total_indexed = 0
    for cat in categories_to_index:
        if cat not in knowledge_data:
            logger.warning(f"No knowledge data for category: {cat}")
            continue

        items = knowledge_data[cat]
        if not items:
            continue

        texts = [item.get("text", "") for item in items]
        metadatas = [item.get("metadata", {}) for item in items]

        logger.info(f"Indexing {len(texts)} items for category: {cat}")
        await kb.add_knowledge(
            texts=texts,
            category=cat,
            metadatas=metadatas
        )
        total_indexed += len(texts)

    logger.info(f"Knowledge index built successfully: {total_indexed} items indexed")
    return True


def _get_mock_knowledge_data() -> Dict[str, List[Dict[str, Any]]]:
    """获取模拟知识数据"""
    return {
        "agricultural": [
            {
                "text": "苹果是一种常见的水果，山东烟台是中国著名的苹果产区。红富士苹果以色泽鲜艳、口感脆甜著称。",
                "metadata": {"source": "农业知识库", "topic": "苹果"}
            },
            {
                "text": "农产品定价需要考虑市场供需、品质等级、运输成本等因素。建议参考当地批发市场价格。",
                "metadata": {"source": "农业知识库", "topic": "定价"}
            },
            {
                "text": "新鲜水果的营销文案应突出产地直供、新鲜采摘、无农药残留等卖点。",
                "metadata": {"source": "营销知识库", "topic": "文案"}
            },
            {
                "text": "种植蔬菜需要注意季节、土壤、水分和施肥。合理轮作可以减少病虫害。",
                "metadata": {"source": "农业知识库", "topic": "种植"}
            },
            {
                "text": "农产品电商平台销售技巧：图片清晰、描述真实、价格合理、物流快速。",
                "metadata": {"source": "电商知识库", "topic": "销售"}
            }
        ],
        "psychological": [
            {
                "text": "当用户表达悲伤时，首先要认可他们的情绪，说'我理解这对你来说很难'，然后温和地询问是否想多说一些。",
                "metadata": {"source": "心理话术库", "emotion": "悲伤"}
            },
            {
                "text": "焦虑情绪的应对技巧：帮助用户聚焦当下，引导深呼吸，避免追问可能加重焦虑的细节问题。",
                "metadata": {"source": "心理话术库", "emotion": "焦虑"}
            },
            {
                "text": "危机干预原则：安全第一，不激化情绪，提供希望，引导专业求助，立即转人工。",
                "metadata": {"source": "危机干预指南", "type": "危机"}
            },
            {
                "text": "积极倾听技巧：保持专注，用点头或简短回应表示理解，不要急于给建议。",
                "metadata": {"source": "心理话术库", "topic": "倾听"}
            },
            {
                "text": "建立信任的方法：保持真诚、尊重隐私、不评判、给予支持和鼓励。",
                "metadata": {"source": "心理话术库", "topic": "信任"}
            }
        ],
        "job": [
            {
                "text": "简历应包含个人信息、工作经历、技能标签、教育背景等核心内容。突出与目标岗位相关的经验和技能。",
                "metadata": {"source": "求职指南", "topic": "简历"}
            },
            {
                "text": "岗位匹配度评估需要考虑技能匹配、经验相关性、薪资期望、地理位置等因素。",
                "metadata": {"source": "招聘知识库", "topic": "匹配"}
            },
            {
                "text": "求职信应突出个人优势，表达求职诚意，语言真诚不夸张，适合直接发送。",
                "metadata": {"source": "求职指南", "topic": "求职信"}
            },
            {
                "text": "面试常见问题准备：自我介绍、职业规划、优缺点、离职原因、期望薪资。",
                "metadata": {"source": "求职指南", "topic": "面试"}
            },
            {
                "text": "职场软技能：沟通能力、团队协作、时间管理、问题解决、学习能力。",
                "metadata": {"source": "职场指南", "topic": "软技能"}
            }
        ],
        "general": [
            {
                "text": "内容审核标准：不得包含违法违规信息、虚假宣传、色情暴力、诈骗传销、政治敏感、人身攻击等内容。",
                "metadata": {"source": "平台规范", "topic": "审核"}
            },
            {
                "text": "客户服务原则：礼貌热情、耐心解答、解决问题、及时反馈。",
                "metadata": {"source": "服务规范", "topic": "客服"}
            }
        ]
    }


async def build_all_indexes():
    """构建所有索引"""
    logger.info("Building all indexes...")

    results = {
        "intent_index": await build_intent_index(),
        "job_index": await build_job_index(),
        "knowledge_index": await build_knowledge_index()
    }

    # 打印结果
    logger.info("=" * 50)
    logger.info("Index Build Results:")
    for name, success in results.items():
        status = "SUCCESS" if success else "FAILED"
        logger.info(f"  {name}: {status}")
    logger.info("=" * 50)

    return all(results.values())


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="Build vector search indexes")
    parser.add_argument(
        "--type",
        choices=["all", "intent", "job", "knowledge"],
        default="all",
        help="Index type to build"
    )
    parser.add_argument(
        "--jobs-file",
        type=str,
        help="Path to jobs data file (JSON)"
    )
    parser.add_argument(
        "--knowledge-file",
        type=str,
        help="Path to knowledge data file (JSON)"
    )
    parser.add_argument(
        "--knowledge-category",
        type=str,
        default="all",
        help="Knowledge category to index"
    )

    args = parser.parse_args()

    # 配置日志
    logger.remove()
    logger.add(
        sys.stderr,
        format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}",
        level="INFO"
    )

    # 执行索引构建
    if args.type == "all":
        success = asyncio.run(build_all_indexes())
    elif args.type == "intent":
        success = asyncio.run(build_intent_index())
    elif args.type == "job":
        success = asyncio.run(build_job_index(args.jobs_file))
    elif args.type == "knowledge":
        success = asyncio.run(build_knowledge_index(
            category=args.knowledge_category,
            data_file=args.knowledge_file
        ))
    else:
        success = False

    if success:
        logger.info("Index build completed successfully")
        sys.exit(0)
    else:
        logger.error("Index build failed")
        sys.exit(1)


if __name__ == "__main__":
    main()
