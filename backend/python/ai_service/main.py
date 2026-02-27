"""
HelpNet AI Service - FastAPI Backend Integration
为 Go 后端和 Uni-app 前端提供 AI 能力接口
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from typing import Dict, Any, List, Optional
import asyncio
import json
from datetime import datetime
from loguru import logger
import os
import sys

# 添加 agents 目录到路径
agents_path = os.path.join(os.path.dirname(__file__), '../../../agents')
sys.path.insert(0, agents_path)

from coordinator.langgraph_coordinator import get_coordinator, AgentType


# ============ Pydantic Models ============

class AgriculturalListingRequest(BaseModel):
    """农产品上架请求"""
    user_id: int = Field(..., description="用户ID")
    image_url: str = Field(..., description="农产品图片URL")
    voice_text: str = Field("", description="语音转文字后的描述")
    location: str = Field("", description="产地位置")
    product_category: Optional[str] = Field(None, description="产品分类")


class ChatMessage(BaseModel):
    """聊天消息"""
    role: str = Field(..., description="角色: user/assistant")
    content: str = Field(..., description="消息内容")


class ComfortChatRequest(BaseModel):
    """心理陪伴对话请求"""
    user_id: int = Field(..., description="用户ID")
    message: str = Field(..., description="用户消息")
    chat_history: List[ChatMessage] = Field(default_factory=list, description="对话历史")
    is_anonymous: bool = Field(True, description="是否匿名")


class JobMatchRequest(BaseModel):
    """求职匹配请求"""
    user_id: int = Field(..., description="用户ID")
    resume_text: str = Field(..., description="简历文本内容")
    preferred_locations: List[str] = Field(default_factory=list, description="期望地区")
    preferred_salary: Optional[str] = Field(None, description="期望薪资")
    preferred_industries: List[str] = Field(default_factory=list, description="期望行业")


class APIResponse(BaseModel):
    """统一API响应"""
    code: int = Field(200, description="状态码")
    message: str = Field("success", description="消息")
    data: Optional[Dict[str, Any]] = Field(None, description="数据")
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat(), description="时间戳")


# ============ FastAPI App ============

app = FastAPI(
    title="HelpNet AI Service",
    description="AI Agent 服务 - 为助农直通车提供智能能力",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS 配置 - 允许前端调用
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境需要限制具体域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 初始化 Coordinator
coordinator = get_coordinator()


# ============ 健康检查 ============

@app.get("/health", tags=["系统"])
async def health_check():
    """健康检查接口"""
    return {
        "status": "ok",
        "service": "HelpNet AI Service",
        "version": "1.0.0",
        "agents": coordinator.get_agent_status(),
        "timestamp": datetime.now().isoformat()
    }


# ============ 农产品助手 API ============

@app.post("/api/v1/agricultural/create-listing", response_model=APIResponse, tags=["农产品助手"])
async def create_agricultural_listing(request: AgriculturalListingRequest):
    """
    创建农产品上架（AI辅助）

    流程:
    1. 图像识别产品类型和品质
    2. RAG检索市场数据
    3. 生成商品标题和描述
    4. 生成3种营销文案（微信/小红书/短视频）
    5. 给出定价建议

    Returns:
        APIResponse: 包含AI生成的商品信息
    """
    try:
        logger.info(f"Creating agricultural listing for user {request.user_id}")

        # 调用 Agricultural Agent
        result = await coordinator.process_agricultural_request(
            image_url=request.image_url,
            user_description=request.voice_text,
            location=request.location
        )

        if "error" in result:
            return APIResponse(
                code=500,
                message=f"AI处理失败: {result['error']}",
                data={"fallback": result.get("fallback_suggestions")}
            )

        # 构建响应数据（符合前端需要的格式）
        response_data = {
            "product_info": result.get("product_info", {}),
            "listing": result.get("listing", {}),
            "pricing": result.get("pricing", {}),
            "price_options": result.get("price_options", []),
            "confidence": result.get("confidence", 0),
            "suggestions": {
                "title": result.get("listing", {}).get("title"),
                "description": result.get("listing", {}).get("description"),
                "price": result.get("pricing", {}).get("price"),
                "marketing_copies": result.get("listing", {}).get("marketing_copies", [])
            }
        }

        # 记录到数据库（由Go后端处理）
        logger.info(f"AI generated listing for user {request.user_id}: {response_data['suggestions']['title']}")

        return APIResponse(
            code=200,
            message="AI生成成功",
            data=response_data
        )

    except Exception as e:
        logger.error(f"Error in create_agricultural_listing: {e}")
        return APIResponse(
            code=500,
            message=f"处理失败: {str(e)}",
            data=None
        )


@app.post("/api/v1/agricultural/create-listing/stream", tags=["农产品助手"])
async def create_agricultural_listing_stream(request: AgriculturalListingRequest):
    """
    创建农产品上架（流式输出）

    使用 SSE (Server-Sent Events) 返回实时处理进度
    前端可以实时显示AI处理状态

    Returns:
        StreamingResponse: SSE 流式响应
    """
    async def event_generator():
        try:
            agent = coordinator.agents[AgentType.AGRICULTURAL]

            step = 0
            async for chunk in agent.process_streaming(
                image_url=request.image_url,
                user_description=request.voice_text,
                location=request.location
            ):
                step += 1

                # 构建SSE数据
                sse_data = {
                    "step": step,
                    "content": chunk.content,
                    "metadata": chunk.metadata,
                    "is_final": chunk.is_final,
                    "error": chunk.error,
                    "timestamp": datetime.now().isoformat()
                }

                yield f"data: {json.dumps(sse_data, ensure_ascii=False)}\n\n"

                if chunk.is_final or chunk.error:
                    break

        except Exception as e:
            logger.error(f"Error in streaming: {e}")
            error_data = {
                "step": -1,
                "content": "",
                "error": str(e),
                "is_final": True,
                "timestamp": datetime.now().isoformat()
            }
            yield f"data: {json.dumps(error_data, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # 禁用Nginx缓冲
        }
    )


# ============ 心理陪伴 API ============

@app.post("/api/v1/comfort/chat", response_model=APIResponse, tags=["心理陪伴"])
async def comfort_chat(request: ComfortChatRequest):
    """
    心理陪伴对话

    功能:
    1. 情绪分析（识别用户情绪状态）
    2. 共情回应（温暖、真诚的回复）
    3. 危机检测（检测自伤、自杀倾向）
    4. 必要时转人工志愿者

    Returns:
        APIResponse: 包含AI回复和情绪分析
    """
    try:
        logger.info(f"Comfort chat for user {request.user_id}: {request.message[:50]}...")

        # 转换聊天历史格式
        chat_history = [
            {"role": msg.role, "content": msg.content}
            for msg in request.chat_history
        ]

        # 调用 Comfort Agent
        result = await coordinator.process_comfort_request(
            user_message=request.message,
            chat_history=chat_history
        )

        # 危机处理
        if result.get("need_human_intervention"):
            logger.warning(f"Crisis detected for user {request.user_id}")
            # TODO: 通知管理员、匹配志愿者
            # await _notify_crisis_team(request.user_id, result.get("intervention_alert"))

        response_data = {
            "reply": result["response"],
            "emotion": result.get("emotion"),
            "follow_up_suggestions": result.get("follow_up_suggestions"),
            "need_human_intervention": result.get("need_human_intervention", False),
            "crisis_alert": result.get("intervention_alert")
        }

        return APIResponse(
            code=200,
            message="success",
            data=response_data
        )

    except Exception as e:
        logger.error(f"Error in comfort_chat: {e}")
        return APIResponse(
            code=500,
            message=f"处理失败: {str(e)}",
            data=None
        )


@app.post("/api/v1/comfort/chat/stream", tags=["心理陪伴"])
async def comfort_chat_stream(request: ComfortChatRequest):
    """心理陪伴对话（流式输出）"""
    async def event_generator():
        try:
            agent = coordinator.agents[AgentType.COMFORT]

            chat_history = [
                {"role": msg.role, "content": msg.content}
                for msg in request.chat_history
            ]

            step = 0
            async for chunk in agent.chat_streaming(
                user_message=request.message,
                chat_history=chat_history
            ):
                step += 1

                sse_data = {
                    "step": step,
                    "content": chunk.content,
                    "metadata": chunk.metadata,
                    "is_final": chunk.is_final,
                    "error": chunk.error,
                    "timestamp": datetime.now().isoformat()
                }

                yield f"data: {json.dumps(sse_data, ensure_ascii=False)}\n\n"

                if chunk.is_final or chunk.error:
                    break

        except Exception as e:
            logger.error(f"Error in streaming: {e}")
            error_data = {
                "step": -1,
                "error": str(e),
                "is_final": True,
                "timestamp": datetime.now().isoformat()
            }
            yield f"data: {json.dumps(error_data, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive"}
    )


# ============ 求职匹配 API ============

@app.post("/api/v1/jobs/match", response_model=APIResponse, tags=["求职匹配"])
async def match_jobs(request: JobMatchRequest):
    """
    智能岗位匹配

    功能:
    1. 解析简历（提取技能、经验、教育）
    2. 向量搜索匹配岗位
    3. 计算匹配分数
    4. 生成个性化求职建议

    Returns:
        APIResponse: 包含推荐岗位列表
    """
    try:
        logger.info(f"Job matching for user {request.user_id}")

        job_preferences = {
            "expected_locations": request.preferred_locations,
            "expected_salary_range": request.preferred_salary,
            "expected_industries": request.preferred_industries
        }

        # 调用 Job Matching Agent
        result = await coordinator.process_job_matching_request(
            resume_content=request.resume_text,
            job_preferences=job_preferences
        )

        if "error" in result:
            return APIResponse(
                code=500,
                message=f"匹配失败: {result['error']}",
                data=None
            )

        response_data = {
            "candidate_profile": result.get("candidate_profile", {}),
            "recommended_jobs": result.get("recommended_jobs", []),
            "statistics": result.get("statistics", {})
        }

        return APIResponse(
            code=200,
            message="匹配成功",
            data=response_data
        )

    except Exception as e:
        logger.error(f"Error in match_jobs: {e}")
        return APIResponse(
            code=500,
            message=f"处理失败: {str(e)}",
            data=None
        )


# ============ 批量处理 API ============

@app.post("/api/v1/batch/process", tags=["批量处理"])
async def batch_process(
    background_tasks: BackgroundTasks,
    tasks: List[Dict[str, Any]]
):
    """
    批量处理AI任务

    用于批量处理农产品上架等场景
    在后台异步执行，完成后通过WebSocket通知

    Args:
        tasks: 任务列表，每个任务包含 type 和 params

    Returns:
        APIResponse: 包含批量任务ID
    """
    try:
        task_id = f"batch_{datetime.now().strftime('%Y%m%d%H%M%S')}"

        # 添加后台任务
        background_tasks.add_task(_process_batch_tasks, task_id, tasks)

        return APIResponse(
            code=200,
            message="批量任务已提交",
            data={
                "task_id": task_id,
                "total_tasks": len(tasks),
                "status": "processing"
            }
        )

    except Exception as e:
        logger.error(f"Error in batch_process: {e}")
        return APIResponse(
            code=500,
            message=f"提交失败: {str(e)}",
            data=None
        )


async def _process_batch_tasks(task_id: str, tasks: List[Dict[str, Any]]):
    """后台批量处理任务"""
    logger.info(f"Processing batch task {task_id} with {len(tasks)} tasks")

    results = []
    for i, task in enumerate(tasks):
        try:
            task_type = task.get("type")
            params = task.get("params", {})

            if task_type == "agricultural":
                result = await coordinator.process_agricultural_request(**params)
            elif task_type == "comfort":
                result = await coordinator.process_comfort_request(**params)
            elif task_type == "job_matching":
                result = await coordinator.process_job_matching_request(**params)
            else:
                result = {"error": f"Unknown task type: {task_type}"}

            results.append({
                "index": i,
                "success": "error" not in result,
                "data": result
            })

        except Exception as e:
            logger.error(f"Error processing task {i}: {e}")
            results.append({
                "index": i,
                "success": False,
                "error": str(e)
            })

    # TODO: 保存结果到数据库，通知前端
    logger.info(f"Batch task {task_id} completed: {len([r for r in results if r['success']])}/{len(tasks)} succeeded")


# ============ 启动事件 ============

@app.on_event("startup")
async def startup_event():
    """服务启动时的初始化"""
    logger.info("HelpNet AI Service starting...")
    logger.info(f"Available agents: {list(coordinator.agents.keys())}")
    logger.info("AI Service ready to accept requests!")


@app.on_event("shutdown")
async def shutdown_event():
    """服务关闭时的清理"""
    logger.info("HelpNet AI Service shutting down...")


# ============ Main Entry ============

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8001,  # AI服务使用8001端口，避免与Go后端冲突
        reload=True,
        log_level="info"
    )
