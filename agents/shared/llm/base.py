"""
LLM 基础接口封装
支持多个 LLM 提供商：通义千问、OpenAI、智谱
支持流式输出、多模态（图像）、Embedding
"""

from typing import Optional, Dict, Any, List, AsyncGenerator, Union
from enum import Enum
from abc import ABC, abstractmethod
import os
import asyncio
import json
from dotenv import load_dotenv
from loguru import logger

load_dotenv()


class LLMProvider(Enum):
    """LLM 提供商"""
    QWEN = "qwen"
    OPENAI = "openai"
    ZHIPU = "zhipu"
    DEEPSEEK = "deepseek"


class LLMResponse:
    """统一的 LLM 响应格式"""

    def __init__(
        self,
        content: str = "",
        usage: Dict[str, int] = None,
        model: str = "",
        finish_reason: str = "stop",
        raw_response: Any = None
    ):
        self.content = content
        self.usage = usage or {"input_tokens": 0, "output_tokens": 0}
        self.model = model
        self.finish_reason = finish_reason
        self.raw_response = raw_response

    def to_dict(self) -> Dict[str, Any]:
        return {
            "content": self.content,
            "usage": self.usage,
            "model": self.model,
            "finish_reason": self.finish_reason
        }


class LLMClient:
    """统一的 LLM 客户端接口"""

    def __init__(
        self,
        provider: LLMProvider = LLMProvider.QWEN,
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2000,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        **kwargs
    ):
        self.provider = provider
        self.model = model or self._get_default_model()
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.api_key = api_key
        self.base_url = base_url
        self.kwargs = kwargs

        # 初始化具体的客户端
        self._client = self._init_client()
        logger.info(f"LLM Client initialized: provider={provider.value}, model={self.model}")

    def _get_default_model(self) -> str:
        """获取默认模型"""
        defaults = {
            LLMProvider.QWEN: os.getenv("QWEN_MODEL", "qwen-turbo"),
            LLMProvider.OPENAI: os.getenv("OPENAI_MODEL", "gpt-4-turbo"),
            LLMProvider.ZHIPU: "glm-4",
            LLMProvider.DEEPSEEK: "deepseek-chat",
        }
        return defaults.get(self.provider, "qwen-turbo")

    def _get_api_key(self, env_key: str) -> str:
        """获取 API Key"""
        key = self.api_key or os.getenv(env_key)
        if not key:
            raise ValueError(f"{env_key} not found. Please set environment variable or pass api_key parameter.")
        return key

    def _init_client(self):
        """初始化具体的 LLM 客户端"""
        if self.provider == LLMProvider.QWEN:
            return self._init_qwen()
        elif self.provider == LLMProvider.OPENAI:
            return self._init_openai()
        elif self.provider == LLMProvider.ZHIPU:
            return self._init_zhipu()
        elif self.provider == LLMProvider.DEEPSEEK:
            return self._init_deepseek()
        else:
            raise ValueError(f"Unsupported provider: {self.provider}")

    def _init_qwen(self):
        """初始化通义千问客户端"""
        try:
            import dashscope
            api_key = self._get_api_key("QWEN_API_KEY")
            dashscope.api_key = api_key
            return dashscope
        except ImportError:
            raise ImportError("Please install dashscope: pip install dashscope")

    def _init_openai(self):
        """初始化 OpenAI 客户端"""
        try:
            from openai import AsyncOpenAI
            api_key = self._get_api_key("OPENAI_API_KEY")
            return AsyncOpenAI(
                api_key=api_key,
                base_url=self.base_url or os.getenv("OPENAI_BASE_URL")
            )
        except ImportError:
            raise ImportError("Please install openai: pip install openai")

    def _init_zhipu(self):
        """初始化智谱客户端"""
        try:
            from zhipuai import ZhipuAI
            api_key = self._get_api_key("ZHIPUAI_API_KEY")
            return ZhipuAI(api_key=api_key)
        except ImportError:
            raise ImportError("Please install zhipuai: pip install zhipuai")

    def _init_deepseek(self):
        """初始化 DeepSeek 客户端"""
        try:
            from openai import AsyncOpenAI
            api_key = self._get_api_key("DEEPSEEK_API_KEY")
            return AsyncOpenAI(
                api_key=api_key,
                base_url=self.base_url or "https://api.deepseek.com/v1"
            )
        except ImportError:
            raise ImportError("Please install openai: pip install openai")

    async def achat(
        self,
        messages: List[Dict[str, Any]],
        stream: bool = False,
        **kwargs
    ) -> Union[LLMResponse, AsyncGenerator[str, None]]:
        """
        异步聊天接口

        Args:
            messages: 消息列表 [{"role": "user", "content": "..."}]
                     支持多模态: [{"role": "user", "content": [
                         {"type": "text", "text": "..."},
                         {"type": "image_url", "image_url": {"url": "..."}}
                     ]}]
            stream: 是否流式输出
            **kwargs: 额外参数

        Returns:
            LLMResponse 或 AsyncGenerator (流式)
        """
        if self.provider == LLMProvider.QWEN:
            return await self._achat_qwen(messages, stream, **kwargs)
        elif self.provider == LLMProvider.OPENAI:
            return await self._achat_openai(messages, stream, **kwargs)
        elif self.provider == LLMProvider.ZHIPU:
            return await self._achat_zhipu(messages, stream, **kwargs)
        elif self.provider == LLMProvider.DEEPSEEK:
            return await self._achat_deepseek(messages, stream, **kwargs)

    async def _achat_qwen(
        self,
        messages: List[Dict[str, Any]],
        stream: bool = False,
        **kwargs
    ) -> LLMResponse:
        """通义千问异步调用"""
        from dashscope import Generation

        # 检查是否有多模态内容
        has_multimodal = any(
            isinstance(msg.get("content"), list) for msg in messages
        )

        if has_multimodal:
            # 使用多模态模型
            model = kwargs.get("model", "qwen-vl-max")
        else:
            model = kwargs.get("model", self.model)

        # QWEN SDK 是同步的，用线程池转异步
        loop = asyncio.get_event_loop()

        try:
            if stream:
                # 流式调用
                response = await loop.run_in_executor(
                    None,
                    lambda: Generation.call(
                        model=model,
                        messages=messages,
                        result_format='message',
                        stream=True,
                        temperature=kwargs.get("temperature", self.temperature),
                        max_tokens=kwargs.get("max_tokens", self.max_tokens),
                        incremental_output=True,
                        **{k: v for k, v in kwargs.items() if k not in ["model", "temperature", "max_tokens"]}
                    )
                )

                # 返回流式生成器
                return self._stream_qwen_response(response)
            else:
                # 非流式调用
                response = await loop.run_in_executor(
                    None,
                    lambda: Generation.call(
                        model=model,
                        messages=messages,
                        result_format='message',
                        stream=False,
                        temperature=kwargs.get("temperature", self.temperature),
                        max_tokens=kwargs.get("max_tokens", self.max_tokens),
                        **{k: v for k, v in kwargs.items() if k not in ["model", "temperature", "max_tokens"]}
                    )
                )

                if response.status_code != 200:
                    raise Exception(f"QWEN API error: {response.code} - {response.message}")

                return LLMResponse(
                    content=response.output.choices[0].message.content,
                    usage={
                        "input_tokens": response.usage.input_tokens,
                        "output_tokens": response.usage.output_tokens,
                    },
                    model=model,
                    raw_response=response
                )
        except Exception as e:
            logger.error(f"QWEN API error: {e}")
            raise

    async def _stream_qwen_response(self, response) -> AsyncGenerator[str, None]:
        """处理通义千问流式响应"""
        content = ""
        for chunk in response:
            if chunk.status_code == 200:
                delta = chunk.output.choices[0].message.content
                if delta:
                    content += delta
                    yield delta
            else:
                raise Exception(f"QWEN streaming error: {chunk.message}")

    async def _achat_openai(
        self,
        messages: List[Dict[str, Any]],
        stream: bool = False,
        **kwargs
    ) -> Union[LLMResponse, AsyncGenerator[str, None]]:
        """OpenAI 异步调用"""
        try:
            response = await self._client.chat.completions.create(
                model=kwargs.get("model", self.model),
                messages=messages,
                stream=stream,
                temperature=kwargs.get("temperature", self.temperature),
                max_tokens=kwargs.get("max_tokens", self.max_tokens),
                **{k: v for k, v in kwargs.items() if k not in ["model", "temperature", "max_tokens"]}
            )

            if stream:
                return self._stream_openai_response(response)
            else:
                return LLMResponse(
                    content=response.choices[0].message.content,
                    usage={
                        "input_tokens": response.usage.prompt_tokens,
                        "output_tokens": response.usage.completion_tokens,
                    },
                    model=response.model,
                    finish_reason=response.choices[0].finish_reason,
                    raw_response=response
                )
        except Exception as e:
            logger.error(f"OpenAI API error: {e}")
            raise

    async def _stream_openai_response(self, response) -> AsyncGenerator[str, None]:
        """处理 OpenAI 流式响应"""
        async for chunk in response:
            if chunk.choices and chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content

    async def _achat_zhipu(
        self,
        messages: List[Dict[str, Any]],
        stream: bool = False,
        **kwargs
    ) -> Union[LLMResponse, AsyncGenerator[str, None]]:
        """智谱异步调用"""
        try:
            # 智谱SDK是同步的，用线程池转异步
            loop = asyncio.get_event_loop()

            if stream:
                response = await loop.run_in_executor(
                    None,
                    lambda: self._client.chat.completions.create(
                        model=kwargs.get("model", self.model),
                        messages=messages,
                        stream=True,
                        temperature=kwargs.get("temperature", self.temperature),
                        **{k: v for k, v in kwargs.items() if k not in ["model", "temperature"]}
                    )
                )
                return self._stream_zhipu_response(response)
            else:
                response = await loop.run_in_executor(
                    None,
                    lambda: self._client.chat.completions.create(
                        model=kwargs.get("model", self.model),
                        messages=messages,
                        stream=False,
                        temperature=kwargs.get("temperature", self.temperature),
                        **{k: v for k, v in kwargs.items() if k not in ["model", "temperature"]}
                    )
                )

                return LLMResponse(
                    content=response.choices[0].message.content,
                    usage={
                        "input_tokens": response.usage.prompt_tokens,
                        "output_tokens": response.usage.completion_tokens,
                    },
                    model=response.model,
                    raw_response=response
                )
        except Exception as e:
            logger.error(f"Zhipu API error: {e}")
            raise

    async def _stream_zhipu_response(self, response) -> AsyncGenerator[str, None]:
        """处理智谱流式响应"""
        for chunk in response:
            if chunk.choices and chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content

    async def _achat_deepseek(
        self,
        messages: List[Dict[str, Any]],
        stream: bool = False,
        **kwargs
    ) -> Union[LLMResponse, AsyncGenerator[str, None]]:
        """DeepSeek 异步调用（兼容 OpenAI 接口）"""
        return await self._achat_openai(messages, stream, **kwargs)

    async def astream_chat(
        self,
        messages: List[Dict[str, Any]],
        **kwargs
    ) -> AsyncGenerator[str, None]:
        """
        异步流式聊天接口

        Args:
            messages: 消息列表
            **kwargs: 额外参数

        Yields:
            str: 每个输出的文本片段
        """
        result = await self.achat(messages, stream=True, **kwargs)
        async for chunk in result:
            yield chunk

    def chat(
        self,
        messages: List[Dict[str, Any]],
        **kwargs
    ) -> LLMResponse:
        """同步聊天接口"""
        return asyncio.run(self.achat(messages, **kwargs))

    async def get_embedding(
        self,
        text: Union[str, List[str]],
        **kwargs
    ) -> List[List[float]]:
        """
        获取文本向量

        Args:
            text: 单个文本或文本列表
            **kwargs: 额外参数

        Returns:
            向量列表
        """
        if self.provider == LLMProvider.QWEN:
            return await self._get_embedding_qwen(text, **kwargs)
        elif self.provider == LLMProvider.OPENAI:
            return await self._get_embedding_openai(text, **kwargs)
        else:
            raise NotImplementedError(f"Embedding not implemented for {self.provider}")

    async def _get_embedding_qwen(
        self,
        text: Union[str, List[str]],
        **kwargs
    ) -> List[List[float]]:
        """通义千问 Embedding"""
        import dashscope
        from dashscope import TextEmbedding

        texts = [text] if isinstance(text, str) else text

        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(
            None,
            lambda: TextEmbedding.call(
                model=kwargs.get("model", "text-embedding-v2"),
                input=texts
            )
        )

        if response.status_code != 200:
            raise Exception(f"QWEN Embedding error: {response.message}")

        return [item["embedding"] for item in response.output["embeddings"]]

    async def _get_embedding_openai(
        self,
        text: Union[str, List[str]],
        **kwargs
    ) -> List[List[float]]:
        """OpenAI Embedding"""
        texts = [text] if isinstance(text, str) else text

        response = await self._client.embeddings.create(
            model=kwargs.get("model", "text-embedding-3-small"),
            input=texts
        )

        return [item.embedding for item in response.data]

    async def analyze_image(
        self,
        image_url: str,
        prompt: str = "请描述这张图片",
        **kwargs
    ) -> LLMResponse:
        """
        分析图片（多模态）

        Args:
            image_url: 图片URL或Base64
            prompt: 分析提示词
            **kwargs: 额外参数

        Returns:
            LLMResponse: 分析结果
        """
        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": image_url}}
                ]
            }
        ]

        # 使用多模态模型
        if self.provider == LLMProvider.QWEN:
            kwargs["model"] = kwargs.get("model", "qwen-vl-max")
        elif self.provider == LLMProvider.OPENAI:
            kwargs["model"] = kwargs.get("model", "gpt-4-vision-preview")

        return await self.achat(messages, **kwargs)

    async def count_tokens(self, text: str) -> int:
        """
        估算文本的 Token 数量

        Args:
            text: 输入文本

        Returns:
            int: Token 数量估算
        """
        # 简单估算：中文约 1.5 字/token，英文约 4 字符/token
        chinese_chars = sum(1 for c in text if '\u4e00' <= c <= '\u9fff')
        other_chars = len(text) - chinese_chars

        return int(chinese_chars / 1.5 + other_chars / 4)


# 便捷函数
def create_llm(
    provider: str = "qwen",
    **kwargs
) -> LLMClient:
    """创建 LLM 客户端的便捷函数"""
    provider_enum = LLMProvider(provider.lower())
    return LLMClient(provider=provider_enum, **kwargs)


# 单例模式（全局共享）
_global_llm: Optional[LLMClient] = None


def get_llm(
    provider: str = None,
    **kwargs
) -> LLMClient:
    """
    获取全局 LLM 实例

    Args:
        provider: 可选的提供商，如果提供则创建新实例
        **kwargs: 额外参数

    Returns:
        LLMClient: LLM客户端实例
    """
    global _global_llm

    if provider:
        return create_llm(provider, **kwargs)

    if _global_llm is None:
        _global_llm = create_llm()
    return _global_llm


def reset_llm():
    """重置全局 LLM 实例"""
    global _global_llm
    _global_llm = None
