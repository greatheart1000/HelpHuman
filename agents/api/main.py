"""
FastAPI 服务 - AI Agent Gateway
提供 RESTful API 和 WebSocket 支持
支持意图识别、自动路由和多Agent协调
"""

from fastapi import FastAPI, HTTPException, UploadFile, File, BackgroundTasks, Query
from fastapi.responses import StreamingResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Dict, Any, List, Optional, Union
import asyncio
import json
from loguru import logger
import uvicorn
from datetime import datetime

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from coordinator.langgraph_coordinator import (
    get_coordinator, AgentType, IntentCategory, IntentResult
)
from shared.llm.base import LLMProvider, get_llm
from shared.prompts import PromptType, get_prompt_manager


# ============ Pydantic Models ============

class AgriculturalRequest(BaseModel):
    """农产品发布请求"""
    image_url: str = Field(..., description="农产品图片URL")
    user_description: str = Field("", description="农户语音描述（转文字后）")
    location: str = Field("", description="产地")


class ComfortRequest(BaseModel):
    """心理陪伴请求"""
    user_message: str = Field(..., description="用户消息")
    chat_history: List[Dict[str, str]] = Field(default_factory=list, description="对话历史")
    user_profile: Optional[Dict[str, Any]] = Field(None, description="用户画像")


class JobMatchingRequest(BaseModel):
    """求职匹配请求"""
    resume_content: str = Field(..., description="简历内容")
    job_preferences: Optional[Dict[str, Any]] = Field(None, description="求职偏好")


class ASRRequest(BaseModel):
    """语音转文字请求"""
    audio_url: str = Field(..., description="音频文件URL")
    dialect: str = Field("mandarin", description="方言类型: mandarin, cantonese, sichuan, etc.")


class IntentRecognitionRequest(BaseModel):
    """意图识别请求"""
    text: str = Field(..., description="用户输入文本")
    context: Optional[Dict[str, Any]] = Field(None, description="上下文信息")
    use_llm: bool = Field(True, description="是否使用LLM深度识别")


class UniversalRequest(BaseModel):
    """通用请求（自动路由）"""
    # 通用字段
    text: Optional[str] = Field(None, description="用户输入文本")
    context: Optional[Dict[str, Any]] = Field(None, description="上下文信息")

    # 农业相关
    image_url: Optional[str] = Field(None, description="农产品图片URL")
    user_description: Optional[str] = Field(None, description="用户描述")
    location: Optional[str] = Field(None, description="产地")

    # 心理陪伴相关
    user_message: Optional[str] = Field(None, description="用户消息")
    chat_history: Optional[List[Dict[str, str]]] = Field(None, description="对话历史")
    user_profile: Optional[Dict[str, Any]] = Field(None, description="用户画像")

    # 求职相关
    resume_content: Optional[str] = Field(None, description="简历内容")
    job_preferences: Optional[Dict[str, Any]] = Field(None, description="求职偏好")

    # 路由控制
    auto_route: bool = Field(True, description="是否自动路由")
    agent_type: Optional[str] = Field(None, description="指定Agent类型")


# ============ API Responses ============

class APIResponse(BaseModel):
    """统一API响应格式"""
    success: bool
    data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class IntentResponse(BaseModel):
    """意图识别响应"""
    intent: str
    agent_type: str
    confidence: float
    keywords: List[str] = []
    entities: Dict[str, Any] = {}


class HealthResponse(BaseModel):
    """健康检查响应"""
    status: str
    service: str
    timestamp: str
    agents: Dict[str, Any]
    llm_provider: str
    vector_store_connected: bool


# ============ FastAPI App ============

app = FastAPI(
    title="HelpNet AI Agent API",
    description="""
AI Agent Gateway for HelpNet Platform

## Features
- **Agricultural Agent**: 农产品图片分析、文案生成、定价建议
- **Comfort Agent**: 心理陪伴对话、情绪分析、危机干预
- **Job Matching Agent**: 简历解析、岗位匹配、求职信生成

## Auto-Routing
支持基于意图的自动路由，系统会自动识别用户意图并分配到对应的Agent。

## Streaming
支持SSE流式输出，实时返回处理进度和结果。
    """,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境需要限制
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============ 依赖注入 ============

def get_coordinator_instance():
    """获取 Coordinator 实例"""
    return get_coordinator()


# ============ Health Check ============

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """健康检查"""
    coordinator = get_coordinator_instance()
    status = coordinator.get_agent_status()
    return {
        "status": "healthy",
        "service": "HelpNet AI Agent API",
        "timestamp": datetime.now().isoformat(),
        "agents": status["agents"],
        "llm_provider": status["llm_provider"],
        "vector_store_connected": status["vector_store_connected"]
    }


@app.get("/health/detail")
async def health_check_detail():
    """详细健康检查"""
    coordinator = get_coordinator_instance()
    return await coordinator.health_check()


# ============ 意图识别 API ============

@app.post("/api/v1/intent/recognize", response_model=IntentResponse)
async def recognize_intent(request: IntentRecognitionRequest):
    """
    意图识别

    分析用户输入的意图，返回意图类别和置信度
    """
    try:
        coordinator = get_coordinator_instance()
        intent = await coordinator.recognize_intent(request.text)

        return IntentResponse(
            intent=intent.category.value,
            agent_type=intent.agent_type.value,
            confidence=intent.confidence,
            keywords=intent.keywords,
            entities=intent.entities
        )

    except Exception as e:
        logger.error(f"Error in intent recognition: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============ 通用请求 API（自动路由）============

@app.post("/api/v1/process", response_model=APIResponse)
async def process_universal_request(request: UniversalRequest):
    """
    通用请求处理（自动路由）

    系统会自动识别用户意图并路由到对应的Agent处理
    """
    try:
        coordinator = get_coordinator_instance()

        # 构建请求字典
        request_dict = request.dict(exclude_none=True)

        # 处理请求
        result = await coordinator.process_request(
            request=request_dict,
            auto_route=request.auto_route
        )

        return APIResponse(
            success=result.get("success", True),
            data=result.get("data"),
            error=result.get("error"),
            metadata={
                "agent_type": result.get("agent_type"),
                "timestamp": result.get("timestamp"),
                "metadata": result.get("metadata")
            }
        )

    except Exception as e:
        logger.error(f"Error in universal request: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============ 农产品助手 API ============

@app.post("/api/v1/agricultural/listing", response_model=APIResponse)
async def create_agricultural_listing(request: AgriculturalRequest):
    """
    创建农产品上架

    使用 AI 分析图片并生成营销文案和定价建议
    """
    try:
        logger.info(f"Agricultural listing request: {request.image_url}")
        coordinator = get_coordinator_instance()

        result = await coordinator.process_agricultural_request(
            image_url=request.image_url,
            user_description=request.user_description,
            location=request.location
        )

        if "error" in result:
            return APIResponse(
                success=False,
                error=result["error"],
                metadata={"fallback_suggestions": result.get("fallback_suggestions")}
            )

        return APIResponse(
            success=True,
            data=result,
            metadata={"message": "农产品上架信息生成成功"}
        )

    except Exception as e:
        logger.error(f"Error in agricultural listing: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/agricultural/listing/stream")
async def create_agricultural_listing_stream(request: AgriculturalRequest):
    """
    创建农产品上架（流式输出）

    使用 SSE (Server-Sent Events) 返回实时进度
    """
    async def event_generator():
        try:
            coordinator = get_coordinator_instance()
            agent = coordinator.agents[AgentType.AGRICULTURAL]

            async for chunk in agent.process_streaming(
                image_url=request.image_url,
                user_description=request.user_description,
                location=request.location
            ):
                data = {
                    "content": chunk.content,
                    "metadata": chunk.metadata,
                    "is_final": chunk.is_final,
                    "error": chunk.error,
                    "timestamp": chunk.timestamp
                }
                yield f"data: {json.dumps(data, ensure_ascii=False)}\n\n"

                if chunk.is_final or chunk.error:
                    break

        except Exception as e:
            logger.error(f"Error in streaming: {e}")
            error_data = {"error": str(e), "is_final": True}
            yield f"data: {json.dumps(error_data, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )


# ============ 心理陪伴 API ============

@app.post("/api/v1/comfort/chat", response_model=APIResponse)
async def comfort_chat(request: ComfortRequest):
    """
    心理陪伴对话

    提供共情回应和情绪支持，包含危机检测
    """
    try:
        logger.info(f"Comfort chat request: {request.user_message[:50]}...")
        coordinator = get_coordinator_instance()

        result = await coordinator.process_comfort_request(
            user_message=request.user_message,
            chat_history=request.chat_history
        )

        # 危机情况处理
        if result.get("need_human_intervention"):
            logger.warning(f"Crisis detected: {result.get('intervention_alert')}")
            # TODO: 发送通知给管理员/志愿者

        return APIResponse(
            success=True,
            data={
                "response": result["response"],
                "emotion": result.get("emotion"),
                "follow_up_suggestions": result.get("follow_up_suggestions"),
                "need_human_intervention": result.get("need_human_intervention", False)
            },
            metadata={
                "crisis_alert": result.get("intervention_alert"),
                "token_usage": result.get("token_usage")
            }
        )

    except Exception as e:
        logger.error(f"Error in comfort chat: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/comfort/chat/stream")
async def comfort_chat_stream(request: ComfortRequest):
    """
    心理陪伴对话（流式输出）
    """
    async def event_generator():
        try:
            coordinator = get_coordinator_instance()
            agent = coordinator.agents[AgentType.COMFORT]

            async for chunk in agent.chat_streaming(
                user_message=request.user_message,
                chat_history=request.chat_history,
                user_profile=request.user_profile
            ):
                data = {
                    "content": chunk.content,
                    "metadata": chunk.metadata,
                    "is_final": chunk.is_final,
                    "error": chunk.error,
                    "timestamp": chunk.timestamp
                }
                yield f"data: {json.dumps(data, ensure_ascii=False)}\n\n"

                if chunk.is_final or chunk.error:
                    break

        except Exception as e:
            logger.error(f"Error in streaming: {e}")
            error_data = {"error": str(e), "is_final": True}
            yield f"data: {json.dumps(error_data, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )


# ============ 求职匹配 API ============

@app.post("/api/v1/jobs/match", response_model=APIResponse)
async def match_jobs(request: JobMatchingRequest):
    """
    智能岗位匹配

    根据简历内容匹配合适的岗位，并生成求职建议
    """
    try:
        logger.info("Job matching request")
        coordinator = get_coordinator_instance()

        result = await coordinator.process_job_matching_request(
            resume_content=request.resume_content,
            job_preferences=request.job_preferences
        )

        if "error" in result:
            return APIResponse(
                success=False,
                error=result["error"]
            )

        return APIResponse(
            success=True,
            data=result,
            metadata={
                "message": f"找到 {result.get('statistics', {}).get('recommended_jobs', 0)} 个推荐岗位"
            }
        )

    except Exception as e:
        logger.error(f"Error in job matching: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/jobs/match/stream")
async def match_jobs_stream(request: JobMatchingRequest):
    """
    智能岗位匹配（流式输出）
    """
    async def event_generator():
        try:
            coordinator = get_coordinator_instance()
            agent = coordinator.agents[AgentType.JOB_MATCHING]

            async for chunk in agent.match_jobs_streaming(
                resume_content=request.resume_content,
                job_preferences=request.job_preferences
            ):
                data = {
                    "content": chunk.content,
                    "metadata": chunk.metadata,
                    "is_final": chunk.is_final,
                    "error": chunk.error,
                    "timestamp": chunk.timestamp
                }
                yield f"data: {json.dumps(data, ensure_ascii=False)}\n\n"

                if chunk.is_final or chunk.error:
                    break

        except Exception as e:
            logger.error(f"Error in streaming: {e}")
            error_data = {"error": str(e), "is_final": True}
            yield f"data: {json.dumps(error_data, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )


# ============ 语音转文字 API ============

@app.post("/api/v1/asr/transcribe", response_model=APIResponse)
async def transcribe_audio(request: ASRRequest):
    """
    语音转文字 (ASR)

    支持多种方言识别
    """
    try:
        logger.info(f"ASR request: {request.audio_url}, dialect: {request.dialect}")

        # TODO: 集成实际的 ASR 服务（阿里云/腾讯云）
        result = await _mock_asr_transcribe(request.audio_url, request.dialect)

        return APIResponse(
            success=True,
            data={"text": result, "confidence": 0.95, "dialect": request.dialect},
            metadata={"dialect": request.dialect}
        )

    except Exception as e:
        logger.error(f"Error in ASR: {e}")
        raise HTTPException(status_code=500, detail=str(e))


async def _mock_asr_transcribe(audio_url: str, dialect: str) -> str:
    """模拟 ASR 转文字（实际应用中替换为真实服务）"""
    await asyncio.sleep(0.5)

    sample_transcriptions = {
        "mandarin": "自家种的烟台苹果，很甜，不打农药",
        "cantonese": "自己种嘅苹果好甜呀",
        "sichuan": "我屋头种的苹果巴适得很",
        "hokkien": "自己種的蘋果真甜"
    }

    return sample_transcriptions.get(dialect, sample_transcriptions["mandarin"])


# ============ Prompt 管理 API ============

@app.get("/api/v1/prompts")
async def list_prompts():
    """列出所有可用的 Prompt 模板"""
    prompt_manager = get_prompt_manager()
    return {"prompts": prompt_manager.list_prompts()}


@app.get("/api/v1/prompts/{prompt_name}")
async def get_prompt(prompt_name: str):
    """获取指定的 Prompt 模板"""
    try:
        prompt_type = PromptType(prompt_name)
        prompt_manager = get_prompt_manager()
        template = prompt_manager.get_template(prompt_type)

        if template:
            return {
                "name": template.name,
                "description": template.description,
                "template": template.template,
                "variables": template.variables,
                "version": template.version
            }
        else:
            raise HTTPException(status_code=404, detail=f"Prompt not found: {prompt_name}")

    except ValueError:
        raise HTTPException(status_code=404, detail=f"Prompt not found: {prompt_name}")


# ============ 批量处理 API ============

@app.post("/api/v1/batch/agricultural", response_model=APIResponse)
async def batch_create_listings(
    background_tasks: BackgroundTasks,
    requests: List[AgriculturalRequest]
):
    """
    批量创建农产品上架

    异步处理多个请求
    """
    try:
        logger.info(f"Batch agricultural listing: {len(requests)} items")

        task_id = f"batch_{datetime.now().strftime('%Y%m%d%H%M%S')}_{id(requests)}"

        background_tasks.add_task(_process_batch_agricultural, task_id, requests)

        return APIResponse(
            success=True,
            data={"task_id": task_id, "total": len(requests)},
            metadata={"message": "批量任务已提交，正在后台处理"}
        )

    except Exception as e:
        logger.error(f"Error in batch processing: {e}")
        raise HTTPException(status_code=500, detail=str(e))


async def _process_batch_agricultural(task_id: str, requests: List[AgriculturalRequest]):
    """后台批量处理任务"""
    coordinator = get_coordinator_instance()
    results = []

    for i, req in enumerate(requests):
        try:
            result = await coordinator.process_agricultural_request(
                image_url=req.image_url,
                user_description=req.user_description,
                location=req.location
            )
            results.append({"index": i, "success": True, "data": result})
        except Exception as e:
            results.append({"index": i, "success": False, "error": str(e)})

    # TODO: 将结果保存到数据库或通知用户
    success_count = sum(1 for r in results if r["success"])
    logger.info(f"Batch task {task_id} completed: {success_count}/{len(requests)} succeeded")


# ============ 启动服务 ============

@app.on_event("startup")
async def startup_event():
    """服务启动时的初始化"""
    logger.info("=" * 50)
    logger.info("HelpNet AI Agent API starting up...")
    logger.info("=" * 50)

    coordinator = get_coordinator_instance()
    logger.info(f"Available agents: {list(coordinator.agents.keys())}")

    # 执行健康检查
    health = await coordinator.health_check()
    logger.info(f"Health check: {health}")

    logger.info("HelpNet AI Agent API is ready!")


@app.on_event("shutdown")
async def shutdown_event():
    """服务关闭时的清理"""
    logger.info("HelpNet AI Agent API shutting down...")


# ============ 异常处理 ============

@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "error": exc.detail,
            "timestamp": datetime.now().isoformat()
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    logger.error(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "error": "Internal server error",
            "timestamp": datetime.now().isoformat()
        }
    )


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )


# ============ 农产品助手 API ============

@app.post("/api/v1/agricultural/listing", response_model=APIResponse)
async def create_agricultural_listing(request: AgriculturalRequest):
    """
    创建农产品上架

    使用 AI 分析图片并生成营销文案和定价建议
    """
    try:
        logger.info(f"Agricultural listing request: {request.image_url}")

        result = await coordinator.process_agricultural_request(
            image_url=request.image_url,
            user_description=request.user_description,
            location=request.location
        )

        if "error" in result:
            return APIResponse(
                success=False,
                error=result["error"],
                metadata={"fallback_suggestions": result.get("fallback_suggestions")}
            )

        return APIResponse(
            success=True,
            data=result,
            metadata={"message": "农产品上架信息生成成功"}
        )

    except Exception as e:
        logger.error(f"Error in agricultural listing: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/agricultural/listing/stream")
async def create_agricultural_listing_stream(request: AgriculturalRequest):
    """
    创建农产品上架（流式输出）

    使用 SSE (Server-Sent Events) 返回实时进度
    """
    async def event_generator():
        try:
            agent = coordinator.agents[AgentType.AGRICULTURAL]

            async for chunk in agent.process_streaming(
                image_url=request.image_url,
                user_description=request.user_description,
                location=request.location
            ):
                # 转换为 SSE 格式
                data = {
                    "content": chunk.content,
                    "metadata": chunk.metadata,
                    "is_final": chunk.is_final,
                    "error": chunk.error
                }
                yield f"data: {json.dumps(data, ensure_ascii=False)}\n\n"

                if chunk.is_final or chunk.error:
                    break

        except Exception as e:
            logger.error(f"Error in streaming: {e}")
            error_data = {"error": str(e), "is_final": True}
            yield f"data: {json.dumps(error_data, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )


# ============ 心理陪伴 API ============

@app.post("/api/v1/comfort/chat", response_model=APIResponse)
async def comfort_chat(request: ComfortRequest):
    """
    心理陪伴对话

    提供共情回应和情绪支持，包含危机检测
    """
    try:
        logger.info(f"Comfort chat request: {request.user_message[:50]}...")

        result = await coordinator.process_comfort_request(
            user_message=request.user_message,
            chat_history=request.chat_history
        )

        if result.get("need_human_intervention"):
            # 危机情况 - 需要通知管理员
            logger.warning(f"Crisis detected: {result.get('intervention_alert')}")
            # TODO: 发送通知给管理员/志愿者

        return APIResponse(
            success=True,
            data={
                "response": result["response"],
                "emotion": result.get("emotion"),
                "follow_up_suggestions": result.get("follow_up_suggestions"),
                "need_human_intervention": result.get("need_human_intervention", False)
            },
            metadata={
                "crisis_alert": result.get("intervention_alert"),
                "token_usage": result.get("token_usage")
            }
        )

    except Exception as e:
        logger.error(f"Error in comfort chat: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/comfort/chat/stream")
async def comfort_chat_stream(request: ComfortRequest):
    """
    心理陪伴对话（流式输出）
    """
    async def event_generator():
        try:
            agent = coordinator.agents[AgentType.COMFORT]

            async for chunk in agent.chat_streaming(
                user_message=request.user_message,
                chat_history=request.chat_history
            ):
                data = {
                    "content": chunk.content,
                    "metadata": chunk.metadata,
                    "is_final": chunk.is_final,
                    "error": chunk.error
                }
                yield f"data: {json.dumps(data, ensure_ascii=False)}\n\n"

                if chunk.is_final or chunk.error:
                    break

        except Exception as e:
            logger.error(f"Error in streaming: {e}")
            error_data = {"error": str(e), "is_final": True}
            yield f"data: {json.dumps(error_data, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream"
    )


# ============ 求职匹配 API ============

@app.post("/api/v1/jobs/match", response_model=APIResponse)
async def match_jobs(request: JobMatchingRequest):
    """
    智能岗位匹配

    根据简历内容匹配合适的岗位，并生成求职建议
    """
    try:
        logger.info(f"Job matching request")

        result = await coordinator.process_job_matching_request(
            resume_content=request.resume_content,
            job_preferences=request.job_preferences
        )

        if "error" in result:
            return APIResponse(
                success=False,
                error=result["error"]
            )

        return APIResponse(
            success=True,
            data=result,
            metadata={
                "message": f"找到 {result.get('statistics', {}).get('recommended_jobs', 0)} 个推荐岗位"
            }
        )

    except Exception as e:
        logger.error(f"Error in job matching: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============ 语音转文字 API ============

@app.post("/api/v1/asr/transcribe", response_model=APIResponse)
async def transcribe_audio(request: ASRRequest):
    """
    语音转文字 (ASR)

    支持多种方言识别
    """
    try:
        logger.info(f"ASR request: {request.audio_url}, dialect: {request.dialect}")

        # TODO: 集成实际的 ASR 服务（阿里云/腾讯云）
        # 这里使用模拟实现
        result = await _mock_asr_transcribe(request.audio_url, request.dialect)

        return APIResponse(
            success=True,
            data={"text": result, "confidence": 0.95},
            metadata={"dialect": request.dialect}
        )

    except Exception as e:
        logger.error(f"Error in ASR: {e}")
        raise HTTPException(status_code=500, detail=str(e))


async def _mock_asr_transcribe(audio_url: str, dialect: str) -> str:
    """模拟 ASR 转文字（实际应用中替换为真实服务）"""
    # 这里应该调用实际的 ASR API
    # 例如：阿里云、腾讯云、讯飞等
    await asyncio.sleep(0.5)  # 模拟网络延迟

    sample_transcriptions = {
        "mandarin": "自家种的烟台苹果，很甜，不打农药",
        "cantonese": "自己种嘅苹果好甜呀",
        "hokkien": "自己種的蘋果真甜"
    }

    return sample_transcriptions.get(dialect, sample_transcriptions["mandarin"])


# ============ 批量处理 API ============

@app.post("/api/v1/batch/agricultural", response_model=APIResponse)
async def batch_create_listings(
    background_tasks: BackgroundTasks,
    requests: List[AgriculturalRequest]
):
    """
    批量创建农产品上架

    异步处理多个请求
    """
    try:
        logger.info(f"Batch agricultural listing: {len(requests)} items")

        # 创建异步任务
        task_id = f"batch_{id(requests)}"

        # 在后台执行批量处理
        background_tasks.add_task(_process_batch_agricultural, task_id, requests)

        return APIResponse(
            success=True,
            data={"task_id": task_id, "total": len(requests)},
            metadata={"message": "批量任务已提交，正在后台处理"}
        )

    except Exception as e:
        logger.error(f"Error in batch processing: {e}")
        raise HTTPException(status_code=500, detail=str(e))


async def _process_batch_agricultural(task_id: str, requests: List[AgriculturalRequest]):
    """后台批量处理任务"""
    results = []
    for i, req in enumerate(requests):
        try:
            result = await coordinator.process_agricultural_request(
                image_url=req.image_url,
                user_description=req.user_description,
                location=req.location
            )
            results.append({"index": i, "success": True, "data": result})
        except Exception as e:
            results.append({"index": i, "success": False, "error": str(e)})

    # TODO: 将结果保存到数据库或通知用户
    logger.info(f"Batch task {task_id} completed: {len(results)}/{len(requests)} succeeded")


# ============ 启动服务 ============

@app.on_event("startup")
async def startup_event():
    """服务启动时的初始化"""
    logger.info("HelpNet AI Agent API starting up...")
    logger.info(f"Available agents: {list(coordinator.agents.keys())}")


@app.on_event("shutdown")
async def shutdown_event():
    """服务关闭时的清理"""
    logger.info("HelpNet AI Agent API shutting down...")


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
