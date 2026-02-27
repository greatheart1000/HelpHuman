"""
心理陪伴 Agent
提供共情对话、情绪分析和危机干预检测
"""

from typing import Dict, Any, Optional, List, TypedDict, Annotated
import operator
from enum import Enum
from datetime import datetime

from langgraph.graph import StateGraph, END
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '../..'))

from shared.llm.base import LLMClient, LLMProvider, get_llm
from shared.prompts import PromptType, get_prompt_manager
from shared.vector_store import RAGKnowledgeBase, get_knowledge_base
from shared.streaming import StreamingChunk, TokenCounter
from loguru import logger


class ComfortState(TypedDict):
    """心理陪伴状态"""
    messages: Annotated[List[BaseMessage], operator.add]
    user_message: str
    chat_history: List[Dict[str, Any]]
    user_profile: Optional[Dict[str, Any]]

    # 分析结果
    emotion_analysis: Optional[Dict[str, Any]]
    crisis_assessment: Optional[Dict[str, Any]]
    rag_context: Optional[str]

    # 最终结果
    response: Optional[str]
    follow_up_suggestions: Optional[List[str]]
    need_human_intervention: bool
    intervention_alert: Optional[Dict[str, Any]]

    # 元数据
    error: Optional[str]
    token_usage: Optional[Dict[str, Any]]


class EmotionType(Enum):
    """情绪类型"""
    JOY = "joy"
    SADNESS = "sadness"
    ANGER = "anger"
    ANXIETY = "anxiety"
    CALM = "calm"
    DESPAIR = "despair"
    HOPE = "hope"


class CrisisLevel(Enum):
    """危机等级"""
    NONE = "none"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class PsychologicalAgent:
    """心理陪伴 Agent"""

    # 危机关键词列表
    CRISIS_KEYWORDS = {
        "suicide": ["自杀", "轻生", "不想活了", "结束生命", "想死", "了结"],
        "self_harm": ["自残", "伤害自己", "割腕", "跳楼"],
        "violence": ["伤害别人", "报复", "毁灭", "杀人"],
        "despair": ["绝望", "无意义", "熬不下去", "活不下去", "崩溃"],
        "mental_health": ["幻觉", "幻听", "妄想", "精神分裂"]
    }

    def __init__(
        self,
        llm_client: Optional[LLMClient] = None,
        knowledge_base: Optional[RAGKnowledgeBase] = None
    ):
        self.llm = llm_client or get_llm()
        self.knowledge_base = knowledge_base or get_knowledge_base(
            RAGKnowledgeBase.TYPE_PSYCHOLOGICAL
        )
        self.prompt_manager = get_prompt_manager()

        # 构建 LangGraph 工作流
        self.workflow = self._build_workflow()

    def _build_workflow(self) -> StateGraph:
        """构建 LangGraph 工作流"""

        workflow = StateGraph(ComfortState)

        # 添加节点
        workflow.add_node("emotion_analysis", self._analyze_emotion)
        workflow.add_node("crisis_detection", self._detect_crisis)
        workflow.add_node("rag_retrieval", self._retrieve_rag)
        workflow.add_node("response_generation", self._generate_response)
        workflow.add_node("crisis_handling", self._handle_crisis)
        workflow.add_node("error_handling", self._handle_error)

        # 设置入口点
        workflow.set_entry_point("emotion_analysis")

        # 添加边
        workflow.add_conditional_edges(
            "emotion_analysis",
            self._after_emotion_analysis,
            {
                "crisis": "crisis_detection",
                "normal": "rag_retrieval"
            }
        )

        workflow.add_conditional_edges(
            "crisis_detection",
            self._check_crisis_level,
            {
                "urgent": "crisis_handling",
                "monitor": "rag_retrieval"
            }
        )

        workflow.add_edge("rag_retrieval", "response_generation")
        workflow.add_edge("response_generation", END)
        workflow.add_edge("crisis_handling", END)
        workflow.add_edge("error_handling", END)

        return workflow.compile()

    async def _analyze_emotion(self, state: ComfortState) -> ComfortState:
        """步骤1: 情绪分析"""
        logger.info("Step 1: Analyzing user emotion")

        try:
            # 构建情绪分析 Prompt
            prompt = self.prompt_manager.get(
                PromptType.SENTIMENT_ANALYSIS,
                text=state["user_message"]
            )

            messages = [HumanMessage(content=prompt)]

            # 调用 LLM
            response = await self.llm.achat(messages)

            # 解析结果 - 兼容 LLMResponse 对象和字典
            import json
            content = response.content if hasattr(response, 'content') else response.get("content", "")
            emotion_analysis = json.loads(content)

            state["emotion_analysis"] = emotion_analysis
            state["messages"].append(
                AIMessage(content=f"Emotion detected: {emotion_analysis.get('primary_emotion', 'unknown')}")
            )

            logger.info(f"Emotion analysis: {emotion_analysis}")

        except Exception as e:
            logger.error(f"Error in emotion analysis: {e}")
            state["error"] = f"情绪分析失败: {str(e)}"

        return state

    async def _detect_crisis(self, state: ComfortState) -> ComfortState:
        """步骤2: 危机检测"""
        logger.info("Step 2: Detecting crisis indicators")

        try:
            # 1. 关键词检测（快速判断）
            keyword_crisis = self._check_crisis_keywords(state["user_message"])

            # 2. LLM 深度分析
            prompt = self.prompt_manager.get(
                PromptType.COMFORT_CRISES_DETECTION,
                user_message=state["user_message"],
                chat_history=state.get("chat_history", [])
            )

            messages = [HumanMessage(content=prompt)]
            response = await self.llm.achat(messages)

            import json
            content = response.content if hasattr(response, 'content') else response.get("content", "")
            crisis_assessment = json.loads(content)

            # 结合关键词和LLM分析
            state["crisis_assessment"] = crisis_assessment

            if keyword_crisis:
                # 关键词检测到危机，提升等级
                current_severity = crisis_assessment.get("severity", "none")
                if current_severity in ["none", "low"]:
                    crisis_assessment["severity"] = "medium"
                risk_indicators = crisis_assessment.get("risk_indicators", [])
                risk_indicators.extend(keyword_crisis)
                crisis_assessment["risk_indicators"] = risk_indicators

            state["messages"].append(
                AIMessage(content=f"Crisis assessment: {crisis_assessment.get('severity', 'none')}")
            )

            logger.info(f"Crisis assessment: {crisis_assessment}")

        except Exception as e:
            logger.error(f"Error in crisis detection: {e}")
            # 不设置error，允许流程继续
            state["crisis_assessment"] = {
                "has_crisis": False,
                "severity": "none",
                "need_human_intervention": False
            }

        return state

    async def _retrieve_rag(self, state: ComfortState) -> ComfortState:
        """步骤3: RAG 知识检索"""
        logger.info("Step 3: Retrieving relevant knowledge")

        try:
            # 根据情绪类型检索相关话术
            primary_emotion = state.get("emotion_analysis", {}).get("primary_emotion", "calm")

            # 这里应该从向量数据库检索
            # 现在用模拟数据
            rag_context = self._get_mock_rag_context(primary_emotion)
            state["rag_context"] = rag_context

            logger.info(f"RAG context retrieved for emotion: {primary_emotion}")

        except Exception as e:
            logger.error(f"Error in RAG retrieval: {e}")
            state["rag_context"] = ""

        return state

    async def _generate_response(self, state: ComfortState) -> ComfortState:
        """步骤4: 生成共情回应"""
        logger.info("Step 4: Generating empathetic response")

        try:
            # 构建共情回应 Prompt
            chat_history_str = "\n".join([
                f"{msg['role']}: {msg['content']}"
                for msg in state.get("chat_history", [])[-5:]
            ])

            emotion_tags = state.get("emotion_analysis", {}).get("keywords", [])

            prompt = self.prompt_manager.get(
                PromptType.COMFORT_EMPATHY,
                user_message=state["user_message"],
                chat_history=chat_history_str,
                emotion_tags=", ".join(emotion_tags) if emotion_tags else "一般"
            )

            messages = [HumanMessage(content=prompt)]

            # 调用 LLM
            response = await self.llm.achat(messages)

            # 解析结果 - 兼容 LLMResponse 对象和字典
            import json
            content = response.content if hasattr(response, 'content') else response.get("content", "")
            result = json.loads(content)

            state["response"] = result.get("response", "我能理解你的感受，想多聊聊吗？")
            state["follow_up_suggestions"] = result.get("follow_up_suggestions", [])
            state["need_human_intervention"] = False

            state["messages"].append(AIMessage(content=state["response"]))

            logger.info(f"Response generated: {state['response'][:50]}...")

        except Exception as e:
            logger.error(f"Error in response generation: {e}")
            state["error"] = f"回应生成失败: {str(e)}"
            state["response"] = "我能理解你的感受，想多聊聊吗？"

        return state

    async def _handle_crisis(self, state: ComfortState) -> ComfortState:
        """危机处理"""
        logger.warning("Crisis detected! Handling crisis situation")

        try:
            crisis_assessment = state.get("crisis_assessment", {})
            crisis_type = crisis_assessment.get("crisis_type", [])
            severity = crisis_assessment.get("severity", "high")

            # 生成安全回应
            prompt = self.prompt_manager.get(
                PromptType.COMFORT_SAFE_RESPONSE,
                crisis_type=", ".join(crisis_type) if crisis_type else "未知",
                severity=severity,
                user_message=state["user_message"]
            )

            messages = [HumanMessage(content=prompt)]
            response = await self.llm.achat(messages)

            import json
            content = response.content if hasattr(response, 'content') else response.get("content", "")
            result = json.loads(content)

            state["response"] = result.get("response", "我很担心你的状态，马上会有专业志愿者来陪你。")
            state["need_human_intervention"] = True
            state["intervention_alert"] = {
                "user_message": state["user_message"],
                "crisis_level": severity,
                "crisis_type": crisis_type,
                "timestamp": datetime.now().isoformat(),
                "helpline": result.get("helpline_info"),
                "admin_notification": result.get("admin_notification")
            }

            state["messages"].append(AIMessage(content=state["response"]))

            logger.warning(f"Crisis handled: {state['intervention_alert']}")

            # TODO: 实际应用中，这里应该：
            # 1. 发送通知给管理员
            # 2. 记录到数据库
            # 3. 触发志愿者匹配
            # await self._notify_admins(state["intervention_alert"])
            # await self._match_volunteer(state["user_profile"])

        except Exception as e:
            logger.error(f"Error in crisis handling: {e}")
            state["error"] = f"危机处理失败: {str(e)}"
            state["response"] = "我很担心你的状态，马上会有专业志愿者来陪你。"

        return state

    async def _handle_error(self, state: ComfortState) -> ComfortState:
        """错误处理"""
        logger.error(f"Handling error: {state.get('error')}")

        state["response"] = "抱歉，我遇到了一些问题。但我愿意倾听你的故事。"
        state["need_human_intervention"] = False

        return state

    def _after_emotion_analysis(self, state: ComfortState) -> str:
        """情绪分析后的路由决策"""
        # 如果检测到负面情绪，进入危机检测流程
        emotion = state.get("emotion_analysis", {}).get("primary_emotion", "")
        sentiment = state.get("emotion_analysis", {}).get("sentiment", "")

        if emotion in ["despair", "anxiety"] or sentiment == "消极":
            return "crisis"
        return "normal"

    def _check_crisis_level(self, state: ComfortState) -> str:
        """检查危机等级"""
        severity = state.get("crisis_assessment", {}).get("severity", "none")
        need_intervention = state.get("crisis_assessment", {}).get("need_human_intervention", False)

        if severity in ["high", "urgent"] or need_intervention:
            return "urgent"
        return "monitor"

    def _check_crisis_keywords(self, text: str) -> List[str]:
        """检查危机关键词"""
        found = []
        for category, keywords in self.CRISIS_KEYWORDS.items():
            for keyword in keywords:
                if keyword in text:
                    found.append(f"{category}:{keyword}")
        return found

    def _get_mock_rag_context(self, emotion: str) -> str:
        """获取模拟RAG上下文"""
        contexts = {
            "sadness": """
[参考1] 倾听技巧：当用户表达悲伤时，首先认可他们的情绪。"我理解这对你来说很难。"
[参考2] 避免立即给出建议，先表达理解。"你想多说说吗？"
[参考3] 温暖的陪伴比解决问题更重要。"我在这陪你。"
            """,
            "anxiety": """
[参考1] 焦虑情绪的应对：帮助用户聚焦当下。
[参考2] 引导深呼吸："慢慢来，我们一起深呼吸。"
[参考3] 避免追问具体细节，可能加重焦虑。
            """,
            "anger": """
[参考1] 愤怒是正常的情绪，不要评判。
[参考2] 认可愤怒背后的需求："我理解你的不满。"
[参考3] 避免说"冷静下来"，这可能激化情绪。
            """,
            "despair": """
[参考1] 绝望情绪需要专业介入。
[参考2] 表达希望："虽然现在很难，但你是可以被帮助的。"
[参考3] 温和建议寻求专业帮助。
            """
        }
        return contexts.get(emotion, "[参考] 保持温暖和真诚的陪伴。")

    async def chat(
        self,
        user_message: str,
        chat_history: List[Dict[str, Any]] = None,
        user_profile: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        与用户对话

        Args:
            user_message: 用户消息
            chat_history: 对话历史
            user_profile: 用户画像

        Returns:
            Dict[str, Any]: 对话结果
        """
        logger.info(f"Processing comfort chat: {user_message[:50]}...")

        # 初始化状态
        initial_state: ComfortState = {
            "messages": [],
            "user_message": user_message,
            "chat_history": chat_history or [],
            "user_profile": user_profile,
            "emotion_analysis": None,
            "crisis_assessment": None,
            "rag_context": None,
            "response": None,
            "follow_up_suggestions": None,
            "need_human_intervention": False,
            "intervention_alert": None,
            "error": None,
            "token_usage": None
        }

        try:
            # 执行工作流
            final_state = await self.workflow.ainvoke(initial_state)

            # 统计token使用
            token_counter = TokenCounter()
            token_counter.add_input(len(user_message) + 500)  # 输入
            token_counter.add_output(len(final_state.get("response", "")) + 200)  # 输出

            final_state["token_usage"] = token_counter.get_usage()

            return {
                "response": final_state["response"],
                "emotion": final_state.get("emotion_analysis"),
                "follow_up_suggestions": final_state.get("follow_up_suggestions"),
                "need_human_intervention": final_state["need_human_intervention"],
                "intervention_alert": final_state.get("intervention_alert"),
                "token_usage": final_state["token_usage"]
            }

        except Exception as e:
            logger.error(f"Error in chat: {e}")
            return {
                "response": "我遇到了一些问题，但我愿意倾听你的故事。",
                "error": str(e),
                "need_human_intervention": False
            }

    async def chat_streaming(
        self,
        user_message: str,
        chat_history: List[Dict[str, Any]] = None,
        user_profile: Dict[str, Any] = None
    ):
        """
        流式对话

        Args:
            user_message: 用户消息
            chat_history: 对话历史
            user_profile: 用户画像

        Yields:
            StreamingChunk: 流式输出块
        """
        from shared.streaming import StreamingChunk

        logger.info(f"Processing comfort chat with streaming: {user_message[:50]}...")

        yield StreamingChunk(
            content="正在理解你的情绪...",
            metadata={"step": "emotion_analysis", "status": "processing"}
        )

        initial_state: ComfortState = {
            "messages": [],
            "user_message": user_message,
            "chat_history": chat_history or [],
            "user_profile": user_profile,
            "emotion_analysis": None,
            "crisis_assessment": None,
            "rag_context": None,
            "response": None,
            "follow_up_suggestions": None,
            "need_human_intervention": False,
            "intervention_alert": None,
            "error": None,
            "token_usage": None
        }

        try:
            # 情绪分析
            state = await self._analyze_emotion(initial_state)
            emotion = state.get("emotion_analysis", {}).get("primary_emotion", "")

            yield StreamingChunk(
                content=f"我感受到你可能有{emotion}的情绪",
                metadata={"step": "emotion_analysis", "status": "completed", "emotion": emotion}
            )

            # 危机检测
            if self._after_emotion_analysis(state) == "crisis":
                yield StreamingChunk(
                    content="正在评估...",
                    metadata={"step": "crisis_detection", "status": "processing"}
                )

                state = await self._detect_crisis(state)
                state = await self._retrieve_rag(state)

                if self._check_crisis_level(state) == "urgent":
                    state = await self._handle_crisis(state)

                    yield StreamingChunk(
                        content=state["response"],
                        metadata={
                            "step": "crisis_handling",
                            "status": "completed",
                            "intervention_alert": state.get("intervention_alert")
                        },
                        is_final=True
                    )
                    return
            else:
                # 正常流程
                state = await self._retrieve_rag(state)

            # 生成回应
            state = await self._generate_response(state)

            yield StreamingChunk(
                content=state["response"],
                metadata={
                    "step": "response_generation",
                    "status": "completed",
                    "follow_up_suggestions": state.get("follow_up_suggestions")
                },
                is_final=True
            )

        except Exception as e:
            logger.error(f"Error in chat_streaming: {e}")
            yield StreamingChunk(
                error=str(e),
                is_final=True
            )


# 便捷函数
async def provide_comfort(
    user_message: str,
    chat_history: List[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """提供心理陪伴（便捷函数）"""
    agent = PsychologicalAgent()
    return await agent.chat(user_message, chat_history)


# 测试代码
if __name__ == "__main__":
    import asyncio

    async def test():
        agent = PsychologicalAgent()

        # 测试正常对话
        result1 = await agent.chat(
            user_message="我最近工作压力很大，感觉很焦虑",
            chat_history=[]
        )
        print("Normal chat:", result1)

        # 测试危机检测
        result2 = await agent.chat(
            user_message="我真的撑不下去了，想结束这一切",
            chat_history=[]
        )
        print("Crisis chat:", result2)

    asyncio.run(test())
