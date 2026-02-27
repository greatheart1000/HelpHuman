"""
Embedding 模块
支持多种嵌入模型：本地模型、通义千问、OpenAI
提供统一的文本向量化接口
"""

from typing import List, Union, Optional, Dict, Any
from abc import ABC, abstractmethod
import numpy as np
import os
import asyncio
from functools import lru_cache
from loguru import logger
from dotenv import load_dotenv

load_dotenv()


class BaseEmbedding(ABC):
    """嵌入模型基类"""

    @abstractmethod
    async def embed(self, texts: Union[str, List[str]]) -> List[np.ndarray]:
        """将文本转换为向量"""
        pass

    @abstractmethod
    def get_dimension(self) -> int:
        """获取向量维度"""
        pass


class LocalEmbedding(BaseEmbedding):
    """
    本地嵌入模型
    使用 sentence-transformers 进行本地嵌入
    """

    def __init__(
        self,
        model_name: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
        device: str = None,
        cache_size: int = 1000
    ):
        self.model_name = model_name
        self.device = device or self._get_device()
        self._model = None
        self._dimension = None
        self._cache_size = cache_size

        logger.info(f"LocalEmbedding initialized: model={model_name}, device={self.device}")

    def _get_device(self) -> str:
        """自动选择设备"""
        try:
            import torch
            if torch.cuda.is_available():
                return "cuda"
            elif hasattr(torch.backends, 'mps') and torch.backends.mps.is_available():
                return "mps"
        except ImportError:
            pass
        return "cpu"

    def _load_model(self):
        """延迟加载模型"""
        if self._model is None:
            try:
                from sentence_transformers import SentenceTransformer
                self._model = SentenceTransformer(self.model_name, device=self.device)
                self._dimension = self._model.get_sentence_embedding_dimension()
                logger.info(f"Model loaded: {self.model_name}, dimension={self._dimension}")
            except ImportError:
                raise ImportError(
                    "Please install sentence-transformers: pip install sentence-transformers"
                )
        return self._model

    @lru_cache(maxsize=1000)
    def _cached_embed(self, text: str) -> tuple:
        """缓存单个文本的嵌入结果"""
        model = self._load_model()
        embedding = model.encode(text, convert_to_numpy=True)
        return tuple(embedding.tolist())

    async def embed(self, texts: Union[str, List[str]]) -> List[np.ndarray]:
        """
        将文本转换为向量

        Args:
            texts: 单个文本或文本列表

        Returns:
            向量列表
        """
        model = self._load_model()
        text_list = [texts] if isinstance(texts, str) else texts

        # 使用线程池执行 CPU 密集型任务
        loop = asyncio.get_event_loop()
        embeddings = await loop.run_in_executor(
            None,
            lambda: model.encode(text_list, convert_to_numpy=True)
        )

        return [np.array(emb) for emb in embeddings]

    def embed_sync(self, texts: Union[str, List[str]]) -> List[np.ndarray]:
        """同步嵌入接口"""
        model = self._load_model()
        text_list = [texts] if isinstance(texts, str) else texts
        embeddings = model.encode(text_list, convert_to_numpy=True)
        return [np.array(emb) for emb in embeddings]

    def get_dimension(self) -> int:
        """获取向量维度"""
        if self._dimension is None:
            self._load_model()
        return self._dimension


class QwenEmbedding(BaseEmbedding):
    """通义千问嵌入模型"""

    def __init__(
        self,
        model_name: str = "text-embedding-v2",
        api_key: str = None
    ):
        self.model_name = model_name
        self.api_key = api_key or os.getenv("QWEN_API_KEY")

        if not self.api_key:
            raise ValueError("QWEN_API_KEY not found")

        self._dimension = 1536  # 通义千问嵌入维度

        logger.info(f"QwenEmbedding initialized: model={model_name}")

    async def embed(self, texts: Union[str, List[str]]) -> List[np.ndarray]:
        """将文本转换为向量"""
        import dashscope
        from dashscope import TextEmbedding

        dashscope.api_key = self.api_key
        text_list = [texts] if isinstance(texts, str) else texts

        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(
            None,
            lambda: TextEmbedding.call(
                model=self.model_name,
                input=text_list
            )
        )

        if response.status_code != 200:
            raise Exception(f"QWEN Embedding error: {response.message}")

        return [np.array(item["embedding"]) for item in response.output["embeddings"]]

    def get_dimension(self) -> int:
        return self._dimension


class OpenAIEmbedding(BaseEmbedding):
    """OpenAI 嵌入模型"""

    def __init__(
        self,
        model_name: str = "text-embedding-3-small",
        api_key: str = None,
        base_url: str = None
    ):
        self.model_name = model_name
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.base_url = base_url or os.getenv("OPENAI_BASE_URL")

        if not self.api_key:
            raise ValueError("OPENAI_API_KEY not found")

        self._dimension = 1536  # 默认维度
        self._client = None

        logger.info(f"OpenAIEmbedding initialized: model={model_name}")

    def _get_client(self):
        """获取 OpenAI 客户端"""
        if self._client is None:
            try:
                from openai import AsyncOpenAI
                self._client = AsyncOpenAI(
                    api_key=self.api_key,
                    base_url=self.base_url
                )
            except ImportError:
                raise ImportError("Please install openai: pip install openai")
        return self._client

    async def embed(self, texts: Union[str, List[str]]) -> List[np.ndarray]:
        """将文本转换为向量"""
        client = self._get_client()
        text_list = [texts] if isinstance(texts, str) else texts

        response = await client.embeddings.create(
            model=self.model_name,
            input=text_list
        )

        return [np.array(item.embedding) for item in response.data]

    def get_dimension(self) -> int:
        return self._dimension


class MockEmbedding(BaseEmbedding):
    """模拟嵌入模型（用于测试）"""

    def __init__(self, dimension: int = 384):
        self._dimension = dimension
        logger.info(f"MockEmbedding initialized: dimension={dimension}")

    async def embed(self, texts: Union[str, List[str]]) -> List[np.ndarray]:
        """生成随机向量"""
        text_list = [texts] if isinstance(texts, str) else texts
        np.random.seed(42)  # 固定种子保证可重复性
        return [np.random.randn(self._dimension).astype(np.float32) for _ in text_list]

    def get_dimension(self) -> int:
        return self._dimension


class EmbeddingService:
    """
    统一的嵌入服务
    根据配置自动选择嵌入模型
    """

    def __init__(
        self,
        provider: str = "local",
        model_name: str = None,
        dimension: int = None,
        **kwargs
    ):
        self.provider = provider
        self._embedding: BaseEmbedding = None

        if provider == "local":
            self._embedding = LocalEmbedding(
                model_name=model_name or "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
                **kwargs
            )
        elif provider == "qwen":
            self._embedding = QwenEmbedding(
                model_name=model_name or "text-embedding-v2",
                **kwargs
            )
        elif provider == "openai":
            self._embedding = OpenAIEmbedding(
                model_name=model_name or "text-embedding-3-small",
                **kwargs
            )
        elif provider == "mock":
            self._embedding = MockEmbedding(
                dimension=dimension or 384
            )
        else:
            raise ValueError(f"Unknown embedding provider: {provider}")

        logger.info(f"EmbeddingService initialized: provider={provider}")

    async def embed(self, texts: Union[str, List[str]]) -> List[np.ndarray]:
        """将文本转换为向量"""
        return await self._embedding.embed(texts)

    def embed_sync(self, texts: Union[str, List[str]]) -> List[np.ndarray]:
        """同步嵌入接口"""
        if hasattr(self._embedding, 'embed_sync'):
            return self._embedding.embed_sync(texts)
        return asyncio.run(self.embed(texts))

    def get_dimension(self) -> int:
        """获取向量维度"""
        return self._embedding.get_dimension()

    async def similarity(self, text1: str, text2: str) -> float:
        """
        计算两个文本的相似度

        Args:
            text1: 第一个文本
            text2: 第二个文本

        Returns:
            相似度分数 (0-1)
        """
        embeddings = await self.embed([text1, text2])
        vec1, vec2 = embeddings[0], embeddings[1]

        # 余弦相似度
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)

        if norm1 == 0 or norm2 == 0:
            return 0.0

        return float(np.dot(vec1, vec2) / (norm1 * norm2))

    async def batch_similarity(
        self,
        query: str,
        candidates: List[str]
    ) -> List[float]:
        """
        计算查询文本与多个候选文本的相似度

        Args:
            query: 查询文本
            candidates: 候选文本列表

        Returns:
            相似度分数列表
        """
        all_texts = [query] + candidates
        embeddings = await self.embed(all_texts)
        query_vec = embeddings[0]

        similarities = []
        for candidate_vec in embeddings[1:]:
            norm1 = np.linalg.norm(query_vec)
            norm2 = np.linalg.norm(candidate_vec)

            if norm1 == 0 or norm2 == 0:
                similarities.append(0.0)
            else:
                sim = float(np.dot(query_vec, candidate_vec) / (norm1 * norm2))
                similarities.append(sim)

        return similarities


# 全局嵌入服务实例
_global_embedding_service: Optional[EmbeddingService] = None


def get_embedding_service(
    provider: str = None,
    model_name: str = None,
    dimension: int = None,
    **kwargs
) -> EmbeddingService:
    """
    获取嵌入服务实例

    Args:
        provider: 嵌入提供商 (local, qwen, openai, mock)
        model_name: 模型名称
        dimension: 向量维度
        **kwargs: 额外参数

    Returns:
        EmbeddingService: 嵌入服务实例
    """
    global _global_embedding_service

    if provider:
        # 如果指定了 provider，创建新实例
        return EmbeddingService(
            provider=provider,
            model_name=model_name,
            dimension=dimension,
            **kwargs
        )

    # 返回全局实例
    if _global_embedding_service is None:
        provider = os.getenv("EMBEDDING_PROVIDER", "local")
        _global_embedding_service = EmbeddingService(
            provider=provider,
            model_name=model_name,
            dimension=dimension,
            **kwargs
        )

    return _global_embedding_service


def reset_embedding_service():
    """重置嵌入服务"""
    global _global_embedding_service
    _global_embedding_service = None
