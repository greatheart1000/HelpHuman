"""
向量数据库封装
支持 Milvus 向量存储和检索，以及内存模式（开发环境）
"""

from typing import List, Dict, Any, Optional, Tuple, Union
from abc import ABC, abstractmethod
import numpy as np
from dotenv import load_dotenv
import os
import json
from loguru import logger
from datetime import datetime

load_dotenv()


class BaseVectorStore(ABC):
    """向量存储基类"""

    @abstractmethod
    async def insert(
        self,
        vectors: List[np.ndarray],
        texts: List[str],
        metadatas: List[Dict[str, Any]],
        categories: List[str] = None
    ) -> bool:
        """插入向量"""
        pass

    @abstractmethod
    async def search(
        self,
        vector: np.ndarray,
        top_k: int = 10,
        category: str = None,
        expr: str = None
    ) -> List[Dict[str, Any]]:
        """向量搜索"""
        pass

    @abstractmethod
    async def delete(self, ids: List[int]) -> bool:
        """删除向量"""
        pass

    @abstractmethod
    def count(self) -> int:
        """统计向量数量"""
        pass


class InMemoryVectorStore(BaseVectorStore):
    """
    内存向量存储（用于开发/测试环境）
    使用余弦相似度进行搜索
    """

    def __init__(self, dimension: int = 768):
        self.dimension = dimension
        self._vectors: List[np.ndarray] = []
        self._texts: List[str] = []
        self._metadatas: List[Dict[str, Any]] = []
        self._categories: List[str] = []
        self._ids: List[int] = []
        self._next_id = 0
        logger.info("Initialized InMemoryVectorStore")

    async def insert(
        self,
        vectors: List[np.ndarray],
        texts: List[str],
        metadatas: List[Dict[str, Any]],
        categories: List[str] = None
    ) -> bool:
        """插入向量"""
        if categories is None:
            categories = ["general"] * len(texts)

        for i, (vec, text, meta, cat) in enumerate(zip(vectors, texts, metadatas, categories)):
            self._vectors.append(np.array(vec))
            self._texts.append(text)
            self._metadatas.append(meta)
            self._categories.append(cat)
            self._ids.append(self._next_id)
            self._next_id += 1

        logger.info(f"Inserted {len(texts)} vectors into memory store")
        return True

    async def search(
        self,
        vector: np.ndarray,
        top_k: int = 10,
        category: str = None,
        expr: str = None
    ) -> List[Dict[str, Any]]:
        """向量搜索（使用余弦相似度）"""
        if not self._vectors:
            return []

        query_vec = np.array(vector)
        query_norm = np.linalg.norm(query_vec)

        if query_norm == 0:
            return []

        # 计算所有向量的相似度
        scores = []
        for i, vec in enumerate(self._vectors):
            # 过滤类别
            if category and self._categories[i] != category:
                continue

            vec_norm = np.linalg.norm(vec)
            if vec_norm == 0:
                continue

            similarity = np.dot(query_vec, vec) / (query_norm * vec_norm)
            scores.append((i, similarity))

        # 按相似度排序
        scores.sort(key=lambda x: x[1], reverse=True)

        # 返回 top_k 结果
        results = []
        for idx, score in scores[:top_k]:
            results.append({
                "id": self._ids[idx],
                "text": self._texts[idx],
                "metadata": self._metadatas[idx],
                "category": self._categories[idx],
                "score": float(score)
            })

        return results

    async def delete(self, ids: List[int]) -> bool:
        """删除向量"""
        indices_to_remove = []
        for i, id_ in enumerate(self._ids):
            if id_ in ids:
                indices_to_remove.append(i)

        # 从后往前删除以避免索引问题
        for i in sorted(indices_to_remove, reverse=True):
            del self._vectors[i]
            del self._texts[i]
            del self._metadatas[i]
            del self._categories[i]
            del self._ids[i]

        logger.info(f"Deleted {len(indices_to_remove)} vectors from memory store")
        return True

    def count(self) -> int:
        """统计向量数量"""
        return len(self._vectors)

    def clear(self):
        """清空所有数据"""
        self._vectors.clear()
        self._texts.clear()
        self._metadatas.clear()
        self._categories.clear()
        self._ids.clear()
        self._next_id = 0


class MilvusVectorStore(BaseVectorStore):
    """Milvus 向量存储"""

    def __init__(
        self,
        host: str = None,
        port: str = None,
        collection_name: str = "helpnet_vectors",
        dimension: int = 768
    ):
        self.host = host or os.getenv("MILVUS_HOST", "localhost")
        self.port = port or os.getenv("MILVUS_PORT", "19530")
        self.collection_name = collection_name
        self.dimension = dimension
        self.collection = None
        self._connected = False

        self._connect()

    def _connect(self):
        """连接 Milvus"""
        try:
            from pymilvus import connections, utility

            connections.connect(
                alias="default",
                host=self.host,
                port=self.port
            )
            self._connected = True
            logger.info(f"Connected to Milvus at {self.host}:{self.port}")

            # 初始化 collection
            self._init_collection()

        except ImportError:
            logger.warning("pymilvus not installed, falling back to memory store")
            raise
        except Exception as e:
            logger.error(f"Failed to connect to Milvus: {e}")
            raise

    def _init_collection(self):
        """初始化 Collection"""
        from pymilvus import Collection, FieldSchema, CollectionSchema, DataType, utility

        if utility.has_collection(self.collection_name):
            self.collection = Collection(self.collection_name)
            logger.info(f"Using existing collection: {self.collection_name}")
        else:
            # 创建新 Collection
            fields = [
                FieldSchema(name="id", dtype=DataType.INT64, is_primary=True, auto_id=True),
                FieldSchema(name="vector", dtype=DataType.FLOAT_VECTOR, dim=self.dimension),
                FieldSchema(name="text", dtype=DataType.VARCHAR, max_length=65535),
                FieldSchema(name="metadata", dtype=DataType.JSON),
                FieldSchema(name="category", dtype=DataType.VARCHAR, max_length=100),
                FieldSchema(name="created_at", dtype=DataType.INT64),
            ]

            schema = CollectionSchema(
                fields=fields,
                description=f"HelpNet {self.collection_name} collection"
            )

            self.collection = Collection(
                name=self.collection_name,
                schema=schema
            )

            # 创建索引
            index_params = {
                "metric_type": "COSINE",
                "index_type": "IVF_FLAT",
                "params": {"nlist": 128}
            }
            self.collection.create_index(
                field_name="vector",
                index_params=index_params
            )

            logger.info(f"Created collection: {self.collection_name}")

    async def insert(
        self,
        vectors: List[np.ndarray],
        texts: List[str],
        metadatas: List[Dict[str, Any]],
        categories: List[str] = None
    ) -> bool:
        """插入向量"""
        if self.collection is None:
            raise ValueError("Collection not initialized")

        if categories is None:
            categories = ["general"] * len(texts)

        # 准备数据
        import time
        current_time = int(time.time())

        data = [
            [np.array(v).tolist() for v in vectors],
            texts,
            metadatas,
            categories,
            [current_time] * len(texts)
        ]

        # 插入
        self.collection.insert(data)
        self.collection.flush()

        logger.info(f"Inserted {len(texts)} vectors into {self.collection_name}")
        return True

    async def search(
        self,
        vector: np.ndarray,
        top_k: int = 10,
        category: str = None,
        expr: str = None
    ) -> List[Dict[str, Any]]:
        """向量搜索"""
        if self.collection is None:
            raise ValueError("Collection not initialized")

        # 加载到内存
        self.collection.load()

        # 构建搜索表达式
        if category and expr:
            expr = f'{expr} and category == "{category}"'
        elif category:
            expr = f'category == "{category}"'

        # 搜索参数
        search_params = {
            "metric_type": "COSINE",
            "params": {"nprobe": 10}
        }

        results = self.collection.search(
            data=[np.array(vector).tolist()],
            anns_field="vector",
            param=search_params,
            limit=top_k,
            expr=expr,
            output_fields=["text", "metadata", "category", "created_at"]
        )

        # 解析结果
        formatted_results = []
        for hit in results[0]:
            formatted_results.append({
                "id": hit.id,
                "text": hit.entity.get("text"),
                "metadata": hit.entity.get("metadata"),
                "category": hit.entity.get("category"),
                "score": float(hit.score),
                "created_at": hit.entity.get("created_at")
            })

        return formatted_results

    async def delete(self, ids: List[int]) -> bool:
        """删除向量"""
        if self.collection is None:
            raise ValueError("Collection not initialized")

        self.collection.delete(f"id in {ids}")
        self.collection.flush()
        logger.info(f"Deleted {len(ids)} vectors")
        return True

    def count(self) -> int:
        """统计向量数量"""
        if self.collection is None:
            return 0
        self.collection.load()
        return self.collection.num_entities

    def close(self):
        """关闭连接"""
        from pymilvus import connections
        connections.disconnect("default")
        logger.info("Disconnected from Milvus")


class VectorStore:
    """
    统一的向量数据库接口
    自动选择 Milvus 或内存存储
    """

    def __init__(
        self,
        collection_name: str = "helpnet_vectors",
        dimension: int = 768,
        use_memory: bool = None
    ):
        self.collection_name = collection_name
        self.dimension = dimension

        # 决定使用哪种存储
        if use_memory is None:
            use_memory = os.getenv("VECTOR_STORE_MODE", "auto").lower() in ["memory", "auto"]

        self._store: BaseVectorStore = None

        if use_memory:
            self._store = InMemoryVectorStore(dimension=dimension)
            logger.info("Using InMemoryVectorStore")
        else:
            try:
                self._store = MilvusVectorStore(
                    collection_name=collection_name,
                    dimension=dimension
                )
                logger.info("Using MilvusVectorStore")
            except Exception as e:
                logger.warning(f"Failed to init Milvus, falling back to memory store: {e}")
                self._store = InMemoryVectorStore(dimension=dimension)

    @property
    def store(self) -> BaseVectorStore:
        """获取底层存储"""
        return self._store

    async def insert(
        self,
        vectors: List[np.ndarray],
        texts: List[str],
        metadatas: List[Dict[str, Any]],
        categories: List[str] = None
    ) -> bool:
        """插入向量"""
        return await self._store.insert(vectors, texts, metadatas, categories)

    async def search(
        self,
        vector: np.ndarray,
        top_k: int = 10,
        category: str = None,
        expr: str = None
    ) -> List[Dict[str, Any]]:
        """向量搜索"""
        return await self._store.search(vector, top_k, category, expr)

    async def delete(self, ids: List[int]) -> bool:
        """删除向量"""
        return await self._store.delete(ids)

    def count(self) -> int:
        """统计向量数量"""
        return self._store.count()

    # 同步方法包装（向后兼容）
    def insert_sync(
        self,
        vectors: List[np.ndarray],
        texts: List[str],
        metadatas: List[Dict[str, Any]],
        categories: List[str] = None
    ):
        """同步插入"""
        import asyncio
        return asyncio.run(self.insert(vectors, texts, metadatas, categories))

    def search_sync(
        self,
        vector: np.ndarray,
        top_k: int = 10,
        category: str = None,
        expr: str = None
    ) -> List[Dict[str, Any]]:
        """同步搜索"""
        import asyncio
        return asyncio.run(self.search(vector, top_k, category, expr))


class RAGKnowledgeBase:
    """RAG 知识库管理"""

    # 知识库类型
    TYPE_AGRICULTURAL = "agricultural"
    TYPE_PSYCHOLOGICAL = "psychological"
    TYPE_JOB = "job"
    TYPE_GENERAL = "general"

    def __init__(
        self,
        vector_store: VectorStore,
        embedding_func=None
    ):
        self.vector_store = vector_store
        self._embedding_func = embedding_func

    def set_embedding_func(self, func):
        """设置 Embedding 函数"""
        self._embedding_func = func

    async def add_knowledge(
        self,
        texts: List[str],
        vectors: List[np.ndarray] = None,
        category: str = "general",
        metadatas: List[Dict[str, Any]] = None
    ):
        """
        添加知识

        Args:
            texts: 文本列表
            vectors: 向量列表（如果为None，需要设置embedding_func自动生成）
            category: 知识类别
            metadatas: 元数据列表
        """
        if metadatas is None:
            metadatas = [{}] * len(texts)

        # 如果没有提供向量，尝试使用 embedding 函数
        if vectors is None and self._embedding_func:
            vectors = await self._embedding_func(texts)
        elif vectors is None:
            raise ValueError("Either vectors or embedding_func must be provided")

        await self.vector_store.insert(
            vectors=vectors,
            texts=texts,
            metadatas=metadatas,
            categories=[category] * len(texts)
        )

    async def retrieve(
        self,
        query_vector: np.ndarray = None,
        query_text: str = None,
        category: str = "general",
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """
        检索相关知识

        Args:
            query_vector: 查询向量
            query_text: 查询文本（如果提供，会用embedding_func生成向量）
            category: 知识类别
            top_k: 返回数量

        Returns:
            检索结果列表
        """
        # 如果提供文本而不是向量，转换
        if query_vector is None and query_text and self._embedding_func:
            vectors = await self._embedding_func([query_text])
            query_vector = vectors[0]
        elif query_vector is None:
            raise ValueError("Either query_vector or query_text must be provided")

        return await self.vector_store.search(
            vector=query_vector,
            top_k=top_k,
            category=category
        )

    @staticmethod
    def format_context(results: List[Dict[str, Any]], max_length: int = 2000) -> str:
        """
        格式化为上下文

        Args:
            results: 检索结果
            max_length: 最大长度

        Returns:
            格式化后的上下文字符串
        """
        if not results:
            return "没有找到相关信息。"

        context_parts = []
        total_length = 0

        for i, result in enumerate(results, 1):
            part = f"[参考{i}] {result['text']}\n(相关度: {result['score']:.2f})"

            if total_length + len(part) > max_length:
                break

            context_parts.append(part)
            total_length += len(part)

        return "\n\n".join(context_parts)

    def get_mock_data(self, category: str) -> List[Dict[str, Any]]:
        """获取模拟数据（用于开发/测试）"""
        mock_data = {
            self.TYPE_AGRICULTURAL: [
                {
                    "text": "苹果是一种常见的水果，山东烟台是中国著名的苹果产区。红富士苹果以色泽鲜艳、口感脆甜著称。",
                    "metadata": {"source": "农业知识库", "topic": "苹果"},
                    "category": "agricultural"
                },
                {
                    "text": "农产品定价需要考虑市场供需、品质等级、运输成本等因素。建议参考当地批发市场价格。",
                    "metadata": {"source": "农业知识库", "topic": "定价"},
                    "category": "agricultural"
                },
                {
                    "text": "新鲜水果的营销文案应突出产地直供、新鲜采摘、无农药残留等卖点。",
                    "metadata": {"source": "营销知识库", "topic": "文案"},
                    "category": "agricultural"
                }
            ],
            self.TYPE_PSYCHOLOGICAL: [
                {
                    "text": "当用户表达悲伤时，首先要认可他们的情绪，说'我理解这对你来说很难'，然后温和地询问是否想多说一些。",
                    "metadata": {"source": "心理话术库", "emotion": "悲伤"},
                    "category": "psychological"
                },
                {
                    "text": "焦虑情绪的应对技巧：帮助用户聚焦当下，引导深呼吸，避免追问可能加重焦虑的细节问题。",
                    "metadata": {"source": "心理话术库", "emotion": "焦虑"},
                    "category": "psychological"
                },
                {
                    "text": "危机干预原则：安全第一，不激化情绪，提供希望，引导专业求助，立即转人工。",
                    "metadata": {"source": "危机干预指南", "type": "危机"},
                    "category": "psychological"
                }
            ],
            self.TYPE_JOB: [
                {
                    "text": "简历应包含个人信息、工作经历、技能标签、教育背景等核心内容。突出与目标岗位相关的经验和技能。",
                    "metadata": {"source": "求职指南", "topic": "简历"},
                    "category": "job"
                },
                {
                    "text": "岗位匹配度评估需要考虑技能匹配、经验相关性、薪资期望、地理位置等因素。",
                    "metadata": {"source": "招聘知识库", "topic": "匹配"},
                    "category": "job"
                },
                {
                    "text": "求职信应突出个人优势，表达求职诚意，语言真诚不夸张，适合直接发送。",
                    "metadata": {"source": "求职指南", "topic": "求职信"},
                    "category": "job"
                }
            ],
            self.TYPE_GENERAL: [
                {
                    "text": "内容审核标准：不得包含违法违规信息、虚假宣传、色情暴力、诈骗传销、政治敏感、人身攻击等内容。",
                    "metadata": {"source": "平台规范", "topic": "审核"},
                    "category": "general"
                }
            ]
        }

        return mock_data.get(category, [])


# 便捷函数
_global_vector_store: Optional[VectorStore] = None
_global_knowledge_bases: Dict[str, RAGKnowledgeBase] = {}


def get_vector_store(
    collection_name: str = "helpnet_vectors",
    dimension: int = 768,
    use_memory: bool = None
) -> VectorStore:
    """
    获取向量存储实例

    Args:
        collection_name: Collection 名称
        dimension: 向量维度
        use_memory: 是否使用内存存储

    Returns:
        VectorStore: 向量存储实例
    """
    global _global_vector_store

    if _global_vector_store is None:
        _global_vector_store = VectorStore(
            collection_name=collection_name,
            dimension=dimension,
            use_memory=use_memory
        )

    return _global_vector_store


def get_knowledge_base(category: str) -> RAGKnowledgeBase:
    """
    获取知识库实例

    Args:
        category: 知识库类型

    Returns:
        RAGKnowledgeBase: 知识库实例
    """
    if category not in _global_knowledge_bases:
        vector_store = get_vector_store()
        kb = RAGKnowledgeBase(vector_store)
        _global_knowledge_bases[category] = kb

    return _global_knowledge_bases[category]


def reset_vector_store():
    """重置向量存储"""
    global _global_vector_store, _global_knowledge_bases
    _global_vector_store = None
    _global_knowledge_bases.clear()
