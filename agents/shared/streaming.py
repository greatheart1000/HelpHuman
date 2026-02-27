"""
流式输出工具
支持 SSE (Server-Sent Events) 和 Token 控制
"""

import asyncio
import json
from typing import AsyncGenerator, Dict, Any, Optional, Callable
from loguru import logger
from datetime import datetime


class StreamingChunk:
    """流式输出数据块"""

    def __init__(
        self,
        content: str = "",
        metadata: Dict[str, Any] = None,
        is_final: bool = False,
        error: str = None
    ):
        self.content = content
        self.metadata = metadata or {}
        self.is_final = is_final
        self.error = error
        self.timestamp = datetime.now().isoformat()

    def to_sse(self) -> str:
        """转换为 SSE 格式"""
        data = {
            "content": self.content,
            "metadata": self.metadata,
            "is_final": self.is_final,
            "timestamp": self.timestamp
        }

        if self.error:
            data["error"] = self.error

        return f"data: {json.dumps(data, ensure_ascii=False)}\n\n"

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "content": self.content,
            "metadata": self.metadata,
            "is_final": self.is_final,
            "error": self.error,
            "timestamp": self.timestamp
        }


class TokenCounter:
    """Token 计数器"""

    def __init__(
        self,
        max_tokens: int = 4000,
        warning_threshold: float = 0.8
    ):
        self.max_tokens = max_tokens
        self.warning_threshold = warning_threshold
        self.input_tokens = 0
        self.output_tokens = 0
        self.total_tokens = 0

    def add_input(self, tokens: int):
        """添加输入 token 数"""
        self.input_tokens += tokens
        self._update_total()

    def add_output(self, tokens: int):
        """添加输出 token 数"""
        self.output_tokens += tokens
        self._update_total()

    def _update_total(self):
        """更新总数"""
        self.total_tokens = self.input_tokens + self.output_tokens

    def is_near_limit(self) -> bool:
        """是否接近上限"""
        return self.total_tokens >= self.max_tokens * self.warning_threshold

    def is_over_limit(self) -> bool:
        """是否超过上限"""
        return self.total_tokens >= self.max_tokens

    def get_usage(self) -> Dict[str, Any]:
        """获取使用情况"""
        return {
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "total_tokens": self.total_tokens,
            "max_tokens": self.max_tokens,
            "usage_percentage": self.total_tokens / self.max_tokens,
            "is_near_limit": self.is_near_limit(),
            "is_over_limit": self.is_over_limit()
        }

    def estimate_cost(self, input_price: float = 0.0015, output_price: float = 0.002) -> float:
        """估算成本（每千token价格，单位：元）"""
        input_cost = (self.input_tokens / 1000) * input_price
        output_cost = (self.output_tokens / 1000) * output_price
        return input_cost + output_cost


async def stream_llm_response(
    llm_client,
    messages: list,
    on_chunk: Optional[Callable[[str], None]] = None,
    token_counter: Optional[TokenCounter] = None,
    **kwargs
) -> AsyncGenerator[StreamingChunk, None]:
    """
    流式处理 LLM 响应

    Args:
        llm_client: LLM 客户端
        messages: 消息列表
        on_chunk: 每个chunk的回调函数
        token_counter: Token计数器
        **kwargs: 额外参数

    Yields:
        StreamingChunk: 流式数据块
    """
    try:
        full_content = ""

        # 流式调用 LLM
        async for chunk in llm_client.astream_chat(messages, **kwargs):
            if not chunk:
                continue

            # 提取内容
            content = chunk.content if hasattr(chunk, 'content') else chunk

            # 累积内容
            full_content += content

            # 回调
            if on_chunk:
                on_chunk(content)

            # 更新token计数
            if token_counter:
                token_counter.add_output(len(content) // 2)  # 粗略估算

            # 生成chunk
            yield StreamingChunk(content=content)

        # 最终chunk
        yield StreamingChunk(content="", is_final=True, metadata={
            "full_content": full_content,
            "token_usage": token_counter.get_usage() if token_counter else None
        })

    except Exception as e:
        logger.error(f"Error in stream_llm_response: {e}")
        yield StreamingChunk(error=str(e), is_final=True)


class StreamingOrchestrator:
    """流式输出编排器"""

    def __init__(self):
        self._streams: Dict[str, asyncio.Queue] = {}

    def create_stream(self, stream_id: str) -> asyncio.Queue:
        """创建新的流"""
        queue = asyncio.Queue()
        self._streams[stream_id] = queue
        return queue

    async def send_chunk(self, stream_id: str, chunk: StreamingChunk):
        """发送数据块到指定流"""
        if stream_id in self._streams:
            await self._streams[stream_id].put(chunk)

    async def close_stream(self, stream_id: str):
        """关闭流"""
        if stream_id in self._streams:
            await self.send_chunk(stream_id, StreamingChunk(is_final=True))
            del self._streams[stream_id]

    def get_stream(self, stream_id: str) -> Optional[asyncio.Queue]:
        """获取流"""
        return self._streams.get(stream_id)


class ResponseBuilder:
    """响应构建器"""

    @staticmethod
    async def build_streaming_response(
        generator: AsyncGenerator[StreamingChunk, None],
        include_metadata: bool = True
    ) -> AsyncGenerator[str, None]:
        """
        构建流式响应

        Args:
            generator: StreamingChunk生成器
            include_metadata: 是否包含元数据

        Yields:
            str: SSE格式的响应
        """
        async for chunk in generator:
            if include_metadata:
                yield chunk.to_sse()
            else:
                yield f"data: {json.dumps({'content': chunk.content}, ensure_ascii=False)}\n\n"

    @staticmethod
    async def collect_full_response(
        generator: AsyncGenerator[StreamingChunk, None]
    ) -> Dict[str, Any]:
        """
        收集完整响应

        Args:
            generator: StreamingChunk生成器

        Returns:
            Dict[str, Any]: 完整响应
        """
        full_content = ""
        metadata = {}
        error = None

        async for chunk in generator:
            if chunk.error:
                error = chunk.error
                break

            full_content += chunk.content
            if chunk.metadata:
                metadata.update(chunk.metadata)

            if chunk.is_final:
                break

        return {
            "content": full_content,
            "metadata": metadata,
            "error": error
        }


# 全局单例
_streaming_orchestrator: StreamingOrchestrator = None


def get_streaming_orchestrator() -> StreamingOrchestrator:
    """获取流式输出编排器单例"""
    global _streaming_orchestrator
    if _streaming_orchestrator is None:
        _streaming_orchestrator = StreamingOrchestrator()
    return _streaming_orchestrator
