"""
LangGraph 编排器
统一协调和管理所有 AI Agents，实现意图识别、路由和结果聚合
"""

from typing import Dict, Any, Optional, List, Union, AsyncGenerator, Callable
from enum import Enum
from dataclasses import dataclass, field
import asyncio
import re
from datetime import datetime

from loguru import logger

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from runtime.agricultural.agent import AgriculturalAgent
from runtime.comfort.agent import PsychologicalAgent
from runtime.job_matching.agent import JobMatchingAgent
from shared.llm.base import LLMClient, get_llm, LLMResponse
from shared.streaming import StreamingChunk, get_streaming_orchestrator
from shared.vector_store import get_vector_store, RAGKnowledgeBase, get_knowledge_base
from shared.prompts import PromptType, get_prompt_manager


class AgentType(Enum):
    """Agent 类型"""
    AGRICULTURAL = "agricultural"
    COMFORT = "comfort"
    JOB_MATCHING = "job_matching"
    UNKNOWN = "unknown"


class IntentCategory(Enum):
    """意图类别"""
    # 农业相关
    SELL_PRODUCT = "sell_product"           # 卖农产品
    PRICE_INQUIRY = "price_inquiry"         # 询价
    FARMING_ADVICE = "farming_advice"       # 种植建议

    # 心理相关
    EMOTIONAL_SUPPORT = "emotional_support" # 情感支持
    CHITCHAT = "chitchat"                   # 闲聊
    CRISIS_HELP = "crisis_help"             # 危机求助

    # 求职相关
    FIND_JOB = "find_job"                   # 找工作
    RESUME_HELP = "resume_help"             # 简历帮助
    CAREER_ADVICE = "career_advice"         # 职业建议

    # 通用
    UNKNOWN = "unknown"                     # 未知


@dataclass
class IntentResult:
    """意图识别结果"""
    category: IntentCategory
    agent_type: AgentType
    confidence: float
    keywords: List[str] = field(default_factory=list)
    entities: Dict[str, Any] = field(default_factory=dict)
    raw_response: str = ""


@dataclass
class RouteResult:
    """路由结果"""
    agent_type: AgentType
    handler: Callable
    params: Dict[str, Any]
    metadata: Dict[str, Any] = field(default_factory=dict)


class IntentRecognizer:
    """
    意图识别器
    支持基于规则的快速识别和基于LLM的深度识别
    """

    # 关键词规则
    INTENT_KEYWORDS = {
        IntentCategory.SELL_PRODUCT: [
            "卖", "出售", "上架", "发布商品", "我要卖", "农产品",
            "水果", "蔬菜", "土特产", "鸡蛋", "蜂蜜", "玉米", "苹果", "橙子"
        ],
        IntentCategory.PRICE_INQUIRY: [
            "多少钱", "价格", "卖多少钱", "怎么定价", "什么价"
        ],
        IntentCategory.EMOTIONAL_SUPPORT: [
            "难过", "开心", "焦虑", "担心", "压力", "累", "烦",
            "迷茫", "孤独", "寂寞", "想找人聊", "心情不好"
        ],
        IntentCategory.CHITCHAT: [
            "你好", "在吗", "早上好", "晚上好", "天气", "吃饭"
        ],
        IntentCategory.CRISIS_HELP: [
            "不想活了", "自杀", "结束生命", "轻生", "绝望", "活不下去"
        ],
        IntentCategory.FIND_JOB: [
            "找工作", "求职", "招聘", "应聘", "职位", "岗位",
            "招人", "兼职", "全职", "我想工作"
        ],
        IntentCategory.RESUME_HELP: [
            "简历", "怎么写简历", "简历模板", "自我介绍"
        ],
    }

    # 意图到Agent的映射
    INTENT_AGENT_MAP = {
        IntentCategory.SELL_PRODUCT: AgentType.AGRICULTURAL,
        IntentCategory.PRICE_INQUIRY: AgentType.AGRICULTURAL,
        IntentCategory.FARMING_ADVICE: AgentType.AGRICULTURAL,

        IntentCategory.EMOTIONAL_SUPPORT: AgentType.COMFORT,
        IntentCategory.CHITCHAT: AgentType.COMFORT,
        IntentCategory.CRISIS_HELP: AgentType.COMFORT,

        IntentCategory.FIND_JOB: AgentType.JOB_MATCHING,
        IntentCategory.RESUME_HELP: AgentType.JOB_MATCHING,
        IntentCategory.CAREER_ADVICE: AgentType.JOB_MATCHING,

        IntentCategory.UNKNOWN: AgentType.UNKNOWN,
    }

    def __init__(self, llm_client: LLMClient = None):
        self.llm = llm_client or get_llm()
        self.prompt_manager = get_prompt_manager()

    def recognize_by_rules(self, text: str) -> IntentResult:
        """
        基于规则的快速意图识别

        Args:
            text: 用户输入文本

        Returns:
            IntentResult: 意图识别结果
        """
        text_lower = text.lower()
        matched_intents = {}

        # 检查每个意图的关键词
        for intent, keywords in self.INTENT_KEYWORDS.items():
            matched_keywords = [kw for kw in keywords if kw in text_lower]
            if matched_keywords:
                score = len(matched_keywords) / len(keywords)
                matched_intents[intent] = {
                    "score": score,
                    "keywords": matched_keywords
                }

        if not matched_intents:
            return IntentResult(
                category=IntentCategory.UNKNOWN,
                agent_type=AgentType.UNKNOWN,
                confidence=0.0,
                keywords=[]
            )

        # 选择得分最高的意图
        best_intent = max(matched_intents.keys(), key=lambda x: matched_intents[x]["score"])
        match_data = matched_intents[best_intent]

        return IntentResult(
            category=best_intent,
            agent_type=self.INTENT_AGENT_MAP[best_intent],
            confidence=min(0.9, match_data["score"] * 2),  # 规则匹配最高0.9
            keywords=match_data["keywords"]
        )

    async def recognize_by_llm(self, text: str, context: Dict[str, Any] = None) -> IntentResult:
        """
        基于LLM的深度意图识别

        Args:
            text: 用户输入文本
            context: 上下文信息

        Returns:
            IntentResult: 意图识别结果
        """
        prompt = f"""请分析以下用户输入的意图，并返回JSON格式的结果。

用户输入: {text}

上下文: {context or "无"}

请识别意图类别（从以下选项中选择）:
- sell_product: 卖农产品
- price_inquiry: 询价
- farming_advice: 种植建议
- emotional_support: 情感支持
- chitchat: 闲聊
- crisis_help: 危机求助
- find_job: 找工作
- resume_help: 简历帮助
- career_advice: 职业建议
- unknown: 未知

输出格式（JSON）:
{{
    "intent": "意图类别",
    "confidence": 0.95,
    "keywords": ["关键词1", "关键词2"],
    "entities": {{"提取的实体": "值"}},
    "reasoning": "判断理由"
}}
"""

        try:
            messages = [{"role": "user", "content": prompt}]
            response = await self.llm.achat(messages)

            import json
            result = json.loads(response.content)

            intent = IntentCategory(result.get("intent", "unknown"))

            return IntentResult(
                category=intent,
                agent_type=self.INTENT_AGENT_MAP.get(intent, AgentType.UNKNOWN),
                confidence=result.get("confidence", 0.5),
                keywords=result.get("keywords", []),
                entities=result.get("entities", {}),
                raw_response=response.content
            )

        except Exception as e:
            logger.error(f"LLM intent recognition failed: {e}")
            # 回退到规则识别
            return self.recognize_by_rules(text)

    async def recognize(
        self,
        text: str,
        use_llm: bool = True,
        context: Dict[str, Any] = None
    ) -> IntentResult:
        """
        综合意图识别

        Args:
            text: 用户输入文本
            use_llm: 是否使用LLM深度识别
            context: 上下文信息

        Returns:
            IntentResult: 意图识别结果
        """
        # 先用规则快速识别
        rule_result = self.recognize_by_rules(text)

        # 如果规则匹配置信度高，直接返回
        if rule_result.confidence >= 0.7:
            logger.info(f"Rule-based intent: {rule_result.category.value} (confidence: {rule_result.confidence})")
            return rule_result

        # 否则使用LLM深度识别
        if use_llm:
            llm_result = await self.recognize_by_llm(text, context)

            # 如果LLM置信度更高，使用LLM结果
            if llm_result.confidence > rule_result.confidence:
                logger.info(f"LLM-based intent: {llm_result.category.value} (confidence: {llm_result.confidence})")
                return llm_result

        return rule_result


class AgentRouter:
    """
    Agent 路由器
    根据意图将请求路由到对应的Agent
    """

    def __init__(self, coordinator):
        self.coordinator = coordinator
        self._handlers = self._register_handlers()

    def _register_handlers(self) -> Dict[AgentType, Callable]:
        """注册各Agent的处理函数"""
        return {
            AgentType.AGRICULTURAL: self._route_to_agricultural,
            AgentType.COMFORT: self._route_to_comfort,
            AgentType.JOB_MATCHING: self._route_to_job_matching,
        }

    async def route(
        self,
        intent: IntentResult,
        request: Dict[str, Any]
    ) -> RouteResult:
        """
        根据意图路由请求

        Args:
            intent: 意图识别结果
            request: 原始请求

        Returns:
            RouteResult: 路由结果
        """
        agent_type = intent.agent_type

        if agent_type == AgentType.UNKNOWN:
            # 未知意图，尝试猜测或使用默认处理
            agent_type = self._guess_agent(request)

        handler = self._handlers.get(agent_type)
        if not handler:
            raise ValueError(f"No handler for agent type: {agent_type}")

        return await handler(intent, request)

    def _guess_agent(self, request: Dict[str, Any]) -> AgentType:
        """根据请求内容猜测Agent类型"""
        # 如果有图片，大概率是农业相关
        if request.get("image_url"):
            return AgentType.AGRICULTURAL

        # 如果有简历内容，是求职相关
        if request.get("resume_content"):
            return AgentType.JOB_MATCHING

        # 默认使用心理陪伴
        return AgentType.COMFORT

    async def _route_to_agricultural(
        self,
        intent: IntentResult,
        request: Dict[str, Any]
    ) -> RouteResult:
        """路由到农业Agent"""
        agent = self.coordinator.agents.get(AgentType.AGRICULTURAL)
        if not agent:
            raise ValueError("Agricultural Agent not initialized")

        params = {
            "image_url": request.get("image_url", ""),
            "user_description": request.get("user_description", ""),
            "location": request.get("location", ""),
        }

        return RouteResult(
            agent_type=AgentType.AGRICULTURAL,
            handler=agent.process,
            params=params,
            metadata={"intent": intent.category.value}
        )

    async def _route_to_comfort(
        self,
        intent: IntentResult,
        request: Dict[str, Any]
    ) -> RouteResult:
        """路由到心理陪伴Agent"""
        agent = self.coordinator.agents.get(AgentType.COMFORT)
        if not agent:
            raise ValueError("Comfort Agent not initialized")

        params = {
            "user_message": request.get("user_message", ""),
            "chat_history": request.get("chat_history", []),
            "user_profile": request.get("user_profile"),
        }

        return RouteResult(
            agent_type=AgentType.COMFORT,
            handler=agent.chat,
            params=params,
            metadata={
                "intent": intent.category.value,
                "crisis_detected": intent.category == IntentCategory.CRISIS_HELP
            }
        )

    async def _route_to_job_matching(
        self,
        intent: IntentResult,
        request: Dict[str, Any]
    ) -> RouteResult:
        """路由到求职匹配Agent"""
        agent = self.coordinator.agents.get(AgentType.JOB_MATCHING)
        if not agent:
            raise ValueError("Job Matching Agent not initialized")

        params = {
            "resume_content": request.get("resume_content", ""),
            "job_preferences": request.get("job_preferences"),
        }

        return RouteResult(
            agent_type=AgentType.JOB_MATCHING,
            handler=agent.match_jobs,
            params=params,
            metadata={"intent": intent.category.value}
        )


class ResultAggregator:
    """
    结果聚合器
    整合多个Agent的结果，统一格式输出
    """

    @staticmethod
    def aggregate(
        agent_type: AgentType,
        result: Dict[str, Any],
        metadata: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        聚合结果

        Args:
            agent_type: Agent类型
            result: Agent返回的原始结果
            metadata: 额外元数据

        Returns:
            Dict: 统一格式的结果
        """
        base_result = {
            "agent_type": agent_type.value,
            "timestamp": datetime.now().isoformat(),
            "success": "error" not in result,
            "metadata": metadata or {}
        }

        if agent_type == AgentType.AGRICULTURAL:
            return ResultAggregator._aggregate_agricultural(result, base_result)
        elif agent_type == AgentType.COMFORT:
            return ResultAggregator._aggregate_comfort(result, base_result)
        elif agent_type == AgentType.JOB_MATCHING:
            return ResultAggregator._aggregate_job_matching(result, base_result)
        else:
            return {**base_result, "data": result}

    @staticmethod
    def _aggregate_agricultural(result: Dict[str, Any], base: Dict[str, Any]) -> Dict[str, Any]:
        """聚合农业Agent结果"""
        if "error" in result:
            return {
                **base,
                "success": False,
                "error": result["error"],
                "fallback_suggestions": result.get("fallback_suggestions")
            }

        return {
            **base,
            "data": {
                "product_info": result.get("product_info", {}),
                "listing": result.get("listing", {}),
                "pricing": result.get("pricing", {}),
                "price_options": result.get("price_options", []),
                "confidence": result.get("confidence", 0.0)
            }
        }

    @staticmethod
    def _aggregate_comfort(result: Dict[str, Any], base: Dict[str, Any]) -> Dict[str, Any]:
        """聚合心理陪伴Agent结果"""
        return {
            **base,
            "data": {
                "response": result.get("response", ""),
                "emotion": result.get("emotion"),
                "follow_up_suggestions": result.get("follow_up_suggestions", []),
            },
            "alerts": {
                "need_human_intervention": result.get("need_human_intervention", False),
                "intervention_alert": result.get("intervention_alert")
            }
        }

    @staticmethod
    def _aggregate_job_matching(result: Dict[str, Any], base: Dict[str, Any]) -> Dict[str, Any]:
        """聚合求职匹配Agent结果"""
        if "error" in result:
            return {
                **base,
                "success": False,
                "error": result["error"],
                "statistics": result.get("statistics", {})
            }

        return {
            **base,
            "data": {
                "candidate_profile": result.get("candidate_profile", {}),
                "recommended_jobs": result.get("recommended_jobs", []),
            },
            "statistics": result.get("statistics", {})
        }


class LangGraphCoordinator:
    """LangGraph 编排器"""

    def __init__(self):
        self.llm = get_llm()
        self.vector_store = get_vector_store()
        self.prompt_manager = get_prompt_manager()

        # 初始化所有 Agents
        self.agents: Dict[AgentType, Any] = {}
        self._initialize_agents()

        # 初始化意图识别器和路由器
        self.intent_recognizer = IntentRecognizer(self.llm)
        self.router = AgentRouter(self)

        # 流式输出编排器
        self.streaming_orchestrator = get_streaming_orchestrator()

        logger.info("LangGraphCoordinator initialized")

    def _initialize_agents(self):
        """初始化所有 Agents"""
        try:
            self.agents[AgentType.AGRICULTURAL] = AgriculturalAgent(
                llm_client=self.llm,
                knowledge_base=get_knowledge_base(RAGKnowledgeBase.TYPE_AGRICULTURAL)
            )
            logger.info("Agricultural Agent initialized")

            self.agents[AgentType.COMFORT] = PsychologicalAgent(
                llm_client=self.llm,
                knowledge_base=get_knowledge_base(RAGKnowledgeBase.TYPE_PSYCHOLOGICAL)
            )
            logger.info("Psychological Agent initialized")

            self.agents[AgentType.JOB_MATCHING] = JobMatchingAgent(
                llm_client=self.llm,
                knowledge_base=get_knowledge_base(RAGKnowledgeBase.TYPE_JOB)
            )
            logger.info("Job Matching Agent initialized")

        except Exception as e:
            logger.error(f"Error initializing agents: {e}")
            raise

    async def process_request(
        self,
        request: Dict[str, Any],
        auto_route: bool = True
    ) -> Dict[str, Any]:
        """
        处理通用请求（自动路由）

        Args:
            request: 请求内容
            auto_route: 是否自动路由

        Returns:
            Dict[str, Any]: 处理结果
        """
        try:
            if auto_route:
                # 意图识别
                text = (
                    request.get("user_message", "") or
                    request.get("user_description", "") or
                    request.get("resume_content", "")
                )

                intent = await self.intent_recognizer.recognize(text)
                logger.info(f"Recognized intent: {intent.category.value}")

                # 路由
                route_result = await self.router.route(intent, request)

                # 执行
                handler = route_result.handler
                result = await handler(**route_result.params)

                # 聚合结果
                return ResultAggregator.aggregate(
                    route_result.agent_type,
                    result,
                    route_result.metadata
                )
            else:
                # 直接路由到指定Agent
                agent_type = request.get("agent_type")
                if not agent_type:
                    raise ValueError("agent_type is required when auto_route=False")

                return await self._process_by_type(agent_type, request)

        except Exception as e:
            logger.error(f"Error processing request: {e}")
            return {
                "success": False,
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }

    async def _process_by_type(self, agent_type: str, request: Dict[str, Any]) -> Dict[str, Any]:
        """按类型处理请求"""
        try:
            agent_type_enum = AgentType(agent_type)
        except ValueError:
            raise ValueError(f"Unknown agent type: {agent_type}")

        if agent_type_enum == AgentType.AGRICULTURAL:
            result = await self.process_agricultural_request(
                image_url=request.get("image_url", ""),
                user_description=request.get("user_description", ""),
                location=request.get("location", "")
            )
        elif agent_type_enum == AgentType.COMFORT:
            result = await self.process_comfort_request(
                user_message=request.get("user_message", ""),
                chat_history=request.get("chat_history")
            )
        elif agent_type_enum == AgentType.JOB_MATCHING:
            result = await self.process_job_matching_request(
                resume_content=request.get("resume_content", ""),
                job_preferences=request.get("job_preferences")
            )
        else:
            raise ValueError(f"No handler for agent type: {agent_type}")

        return ResultAggregator.aggregate(agent_type_enum, result)

    async def process_agricultural_request(
        self,
        image_url: str,
        user_description: str = "",
        location: str = ""
    ) -> Dict[str, Any]:
        """处理农产品发布请求"""
        agent = self.agents[AgentType.AGRICULTURAL]
        return await agent.process(image_url, user_description, location)

    async def process_comfort_request(
        self,
        user_message: str,
        chat_history: List[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """处理心理陪伴请求"""
        agent = self.agents[AgentType.COMFORT]
        return await agent.chat(user_message, chat_history)

    async def process_job_matching_request(
        self,
        resume_content: str,
        job_preferences: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """处理求职匹配请求"""
        agent = self.agents[AgentType.JOB_MATCHING]
        return await agent.match_jobs(resume_content, job_preferences)

    async def recognize_intent(self, text: str) -> IntentResult:
        """
        识别用户意图

        Args:
            text: 用户输入文本

        Returns:
            IntentResult: 意图识别结果
        """
        return await self.intent_recognizer.recognize(text)

    def get_agent_status(self) -> Dict[str, Any]:
        """获取所有Agent的状态"""
        return {
            "agents": {
                agent_type.value: {
                    "initialized": agent_type in self.agents,
                    "type": agent_type.name
                }
                for agent_type in AgentType
            },
            "total_agents": len(self.agents),
            "llm_provider": str(self.llm.provider.value) if self.llm else "none",
            "vector_store_connected": self.vector_store is not None,
            "timestamp": datetime.now().isoformat()
        }

    async def health_check(self) -> Dict[str, Any]:
        """健康检查"""
        status = self.get_agent_status()

        # 测试LLM连接
        try:
            test_response = await self.llm.achat([{"role": "user", "content": "ping"}])
            status["llm_healthy"] = True
        except Exception as e:
            status["llm_healthy"] = False
            status["llm_error"] = str(e)

        # 检查向量存储
        try:
            status["vector_store_count"] = self.vector_store.count()
            status["vector_store_healthy"] = True
        except Exception as e:
            status["vector_store_healthy"] = False
            status["vector_store_error"] = str(e)

        status["overall_healthy"] = (
            status["llm_healthy"] and
            status["vector_store_healthy"] and
            len(self.agents) == 3
        )

        return status


# 全局单例
_coordinator: LangGraphCoordinator = None


def get_coordinator() -> LangGraphCoordinator:
    """获取 Coordinator 单例"""
    global _coordinator
    if _coordinator is None:
        _coordinator = LangGraphCoordinator()
    return _coordinator


def reset_coordinator():
    """重置 Coordinator"""
    global _coordinator
    _coordinator = None
