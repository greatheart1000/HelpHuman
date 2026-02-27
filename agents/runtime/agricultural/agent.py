"""
农业助手 Agent
使用 LangGraph 实现农产品图像识别、文案生成和定价建议
"""

from typing import Dict, Any, Optional, List, TypedDict, Annotated
import operator
from enum import Enum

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


class AgentState(TypedDict):
    """Agent 状态"""
    messages: Annotated[List[BaseMessage], operator.add]
    image_url: Optional[str]
    user_description: Optional[str]
    location: Optional[str]

    # 中间结果
    image_analysis: Optional[Dict[str, Any]]
    market_data: Optional[List[Dict[str, Any]]]
    generated_copy: Optional[Dict[str, Any]]
    pricing_suggestion: Optional[Dict[str, Any]]

    # 最终结果
    final_result: Optional[Dict[str, Any]]

    # 元数据
    error: Optional[str]
    token_usage: Optional[Dict[str, Any]]


class WorkflowStep(Enum):
    """工作流步骤"""
    START = "start"
    IMAGE_ANALYSIS = "image_analysis"
    MARKET_RESEARCH = "market_research"
    COPYWRITING = "copywriting"
    PRICING = "pricing"
    FINALIZE = "finalize"
    ERROR = "error"


class AgriculturalAgent:
    """农业助手 Agent"""

    def __init__(
        self,
        llm_client: Optional[LLMClient] = None,
        knowledge_base: Optional[RAGKnowledgeBase] = None
    ):
        self.llm = llm_client or get_llm()
        self.knowledge_base = knowledge_base or get_knowledge_base(
            RAGKnowledgeBase.TYPE_AGRICULTURAL
        )
        self.prompt_manager = get_prompt_manager()

        # 构建 LangGraph 工作流
        self.workflow = self._build_workflow()

    def _build_workflow(self) -> StateGraph:
        """构建 LangGraph 工作流"""

        # 创建状态图
        workflow = StateGraph(AgentState)

        # 添加节点
        workflow.add_node(WorkflowStep.IMAGE_ANALYSIS, self._analyze_image)
        workflow.add_node(WorkflowStep.MARKET_RESEARCH, self._research_market)
        workflow.add_node(WorkflowStep.COPYWRITING, self._generate_copy)
        workflow.add_node(WorkflowStep.PRICING, self._suggest_pricing)
        workflow.add_node(WorkflowStep.FINALIZE, self._finalize_result)
        workflow.add_node(WorkflowStep.ERROR, self._handle_error)

        # 设置入口点
        workflow.set_entry_point(WorkflowStep.IMAGE_ANALYSIS)

        # 添加边（定义执行流程）
        workflow.add_edge(WorkflowStep.IMAGE_ANALYSIS, WorkflowStep.MARKET_RESEARCH)
        workflow.add_edge(WorkflowStep.MARKET_RESEARCH, WorkflowStep.COPYWRITING)
        workflow.add_edge(WorkflowStep.COPYWRITING, WorkflowStep.PRICING)
        workflow.add_edge(WorkflowStep.PRICING, WorkflowStep.FINALIZE)
        workflow.add_edge(WorkflowStep.FINALIZE, END)
        workflow.add_edge(WorkflowStep.ERROR, END)

        # 添加条件边（错误处理）
        workflow.add_conditional_edges(
            WorkflowStep.IMAGE_ANALYSIS,
            self._check_error,
            {
                "error": WorkflowStep.ERROR,
                "continue": WorkflowStep.MARKET_RESEARCH
            }
        )

        workflow.add_conditional_edges(
            WorkflowStep.MARKET_RESEARCH,
            self._check_error,
            {
                "error": WorkflowStep.ERROR,
                "continue": WorkflowStep.COPYWRITING
            }
        )

        workflow.add_conditional_edges(
            WorkflowStep.COPYWRITING,
            self._check_error,
            {
                "error": WorkflowStep.ERROR,
                "continue": WorkflowStep.PRICING
            }
        )

        workflow.add_conditional_edges(
            WorkflowStep.PRICING,
            self._check_error,
            {
                "error": WorkflowStep.ERROR,
                "continue": WorkflowStep.FINALIZE
            }
        )

        return workflow.compile()

    async def _analyze_image(self, state: AgentState) -> AgentState:
        """步骤1: 分析农产品图片"""
        logger.info("Step 1: Analyzing product image")

        try:
            # 构建图像分析 Prompt
            messages = [
                HumanMessage(content=[
                    {
                        "type": "text",
                        "text": self.prompt_manager.get(PromptType.AGRICULTURAL_IMAGE_ANALYSIS)
                    },
                    {
                        "type": "image_url",
                        "image_url": {"url": state["image_url"]}
                    }
                ])
            ]

            # 调用 LLM（使用多模态模型）
            response = await self.llm.achat(messages, model="qwen-vl-max")

            # 解析结果 - 兼容 LLMResponse 对象和字典
            import json
            content = response.content if hasattr(response, 'content') else response.get("content", "")
            image_analysis = json.loads(content)

            state["image_analysis"] = image_analysis
            state["messages"].append(AIMessage(content=f"Image analysis completed: {image_analysis.get('product_type', 'unknown')}"))

            logger.info(f"Image analysis result: {image_analysis}")

        except Exception as e:
            logger.error(f"Error in image analysis: {e}")
            state["error"] = f"图像分析失败: {str(e)}"

        return state

    async def _research_market(self, state: AgentState) -> AgentState:
        """步骤2: 市场研究（RAG检索）"""
        logger.info("Step 2: Researching market data")

        try:
            # 使用RAG检索同类产品信息
            # 这里使用产品类型作为查询
            product_type = state["image_analysis"]["product_type"]

            # 实际应用中，这里会从向量数据库检索
            # 现在用模拟数据
            state["market_data"] = self._get_mock_market_data(product_type)

            state["messages"].append(
                AIMessage(content=f"Market research completed for {product_type}")
            )

            logger.info(f"Market data retrieved: {len(state['market_data'])} similar products")

        except Exception as e:
            logger.error(f"Error in market research: {e}")
            state["error"] = f"市场研究失败: {str(e)}"

        return state

    async def _generate_copy(self, state: AgentState) -> AgentState:
        """步骤3: 生成营销文案"""
        logger.info("Step 3: Generating marketing copy")

        try:
            # 构建文案生成 Prompt
            prompt = self.prompt_manager.get(
                PromptType.AGRICULTURAL_COPYWRITING,
                image_analysis=state["image_analysis"],
                user_description=state.get("user_description", ""),
                location=state.get("location", ""),
                reference_products=state["market_data"][:3]  # 取前3个参考
            )

            messages = [HumanMessage(content=prompt)]

            # 调用 LLM
            response = await self.llm.achat(messages)

            # 解析结果 - 兼容 LLMResponse 对象和字典
            import json
            content = response.content if hasattr(response, 'content') else response.get("content", "")
            generated_copy = json.loads(content)

            state["generated_copy"] = generated_copy
            state["messages"].append(
                AIMessage(content=f"Copywriting generated: {generated_copy.get('title', 'unknown')}")
            )

            logger.info(f"Generated copy with {len(generated_copy.get('marketing_copies', []))} variations")

        except Exception as e:
            logger.error(f"Error in copywriting: {e}")
            state["error"] = f"文案生成失败: {str(e)}"

        return state

    async def _suggest_pricing(self, state: AgentState) -> AgentState:
        """步骤4: 定价建议"""
        logger.info("Step 4: Suggesting pricing")

        try:
            # 构建定价建议 Prompt
            prompt = self.prompt_manager.get(
                PromptType.AGRICULTURAL_PRICING,
                product_type=state["image_analysis"].get("product_type", ""),
                grade=state["image_analysis"].get("grade", ""),
                location=state.get("location", ""),
                expected_price="",  # 可以从用户输入获取
                market_data=state["market_data"]
            )

            messages = [HumanMessage(content=prompt)]

            # 调用 LLM
            response = await self.llm.achat(messages)

            # 解析结果 - 兼容 LLMResponse 对象和字典
            import json
            content = response.content if hasattr(response, 'content') else response.get("content", "")
            pricing_suggestion = json.loads(content)

            state["pricing_suggestion"] = pricing_suggestion
            state["messages"].append(
                AIMessage(content=f"Pricing suggested: {pricing_suggestion.get('recommended', {}).get('price', 'N/A')}")
            )

            logger.info(f"Pricing suggestion: {pricing_suggestion.get('recommended', {})}")

        except Exception as e:
            logger.error(f"Error in pricing: {e}")
            state["error"] = f"定价建议失败: {str(e)}"

        return state

    async def _finalize_result(self, state: AgentState) -> AgentState:
        """步骤5: 整合最终结果"""
        logger.info("Step 5: Finalizing result")

        try:
            # 整合所有结果
            final_result = {
                "product_info": {
                    "type": state["image_analysis"]["product_type"],
                    "variety": state["image_analysis"]["variety"],
                    "grade": state["image_analysis"]["grade"],
                },
                "listing": {
                    "title": state["generated_copy"]["title"],
                    "description": state["generated_copy"]["description"],
                    "marketing_copies": state["generated_copy"]["marketing_copies"]
                },
                "pricing": state["pricing_suggestion"]["recommended"],
                "price_options": state["pricing_suggestion"]["suggested_prices"],
                "confidence": state["image_analysis"]["confidence"]
            }

            state["final_result"] = final_result
            state["messages"].append(AIMessage(content="Final result generated successfully"))

            logger.info("Final result generated")

        except Exception as e:
            logger.error(f"Error in finalizing: {e}")
            state["error"] = f"结果整合失败: {str(e)}"

        return state

    async def _handle_error(self, state: AgentState) -> AgentState:
        """错误处理"""
        logger.error(f"Handling error: {state['error']}")

        state["final_result"] = {
            "error": state["error"],
            "fallback_suggestions": "抱歉，处理过程中遇到问题。建议您手动填写商品信息。"
        }

        return state

    def _check_error(self, state: AgentState) -> str:
        """检查是否有错误"""
        if state.get("error"):
            return "error"
        return "continue"

    def _get_mock_market_data(self, product_type: str) -> List[Dict[str, Any]]:
        """获取模拟市场数据（实际应用中从数据库获取）"""
        return [
            {
                "product_name": product_type,
                "price": 29.9,
                "grade": "一级",
                "location": "山东",
                "sales_count": 150
            },
            {
                "product_name": product_type,
                "price": 35.0,
                "grade": "特级",
                "location": "山东",
                "sales_count": 80
            }
        ]

    async def process(
        self,
        image_url: str,
        user_description: str = "",
        location: str = ""
    ) -> Dict[str, Any]:
        """
        处理农产品发布请求

        Args:
            image_url: 农产品图片URL
            user_description: 用户描述
            location: 产地

        Returns:
            Dict[str, Any]: 处理结果
        """
        logger.info(f"Processing agricultural product: {image_url}")

        # 初始化状态
        initial_state: AgentState = {
            "messages": [],
            "image_url": image_url,
            "user_description": user_description,
            "location": location,
            "image_analysis": None,
            "market_data": None,
            "generated_copy": None,
            "pricing_suggestion": None,
            "final_result": None,
            "error": None,
            "token_usage": None
        }

        # 执行工作流
        try:
            final_state = await self.workflow.ainvoke(initial_state)

            # 统计token使用
            token_counter = TokenCounter()
            # 粗略估算token使用
            token_counter.add_input(500)  # 图像输入
            token_counter.add_output(2000)  # 文本输出

            final_state["token_usage"] = token_counter.get_usage()

            return final_state["final_result"] or {"error": final_state["error"]}

        except Exception as e:
            logger.error(f"Error in process: {e}")
            return {
                "error": f"处理失败: {str(e)}",
                "fallback_suggestions": "抱歉，处理过程中遇到问题。建议您手动填写商品信息。"
            }

    async def process_streaming(
        self,
        image_url: str,
        user_description: str = "",
        location: str = ""
    ):
        """
        流式处理农产品发布请求

        Args:
            image_url: 农产品图片URL
            user_description: 用户描述
            location: 产地

        Yields:
            StreamingChunk: 流式输出块
        """
        from shared.streaming import StreamingChunk

        logger.info(f"Processing agricultural product with streaming: {image_url}")

        # 步骤1: 图像分析
        yield StreamingChunk(content="正在分析农产品图片...", metadata={"step": "image_analysis", "status": "processing"})

        initial_state: AgentState = {
            "messages": [],
            "image_url": image_url,
            "user_description": user_description,
            "location": location,
            "image_analysis": None,
            "market_data": None,
            "generated_copy": None,
            "pricing_suggestion": None,
            "final_result": None,
            "error": None,
            "token_usage": None
        }

        try:
            # 图像分析
            state = await self._analyze_image(initial_state)
            if state.get("error"):
                yield StreamingChunk(error=state["error"], is_final=True)
                return

            yield StreamingChunk(
                content=f"识别到: {state['image_analysis']['product_type']}",
                metadata={"step": "image_analysis", "status": "completed", "result": state["image_analysis"]}
            )

            # 市场研究
            yield StreamingChunk(content="正在研究市场数据...", metadata={"step": "market_research", "status": "processing"})
            state = await self._research_market(state)
            yield StreamingChunk(
                content=f"找到 {len(state['market_data'])} 个同类商品",
                metadata={"step": "market_research", "status": "completed"}
            )

            # 文案生成
            yield StreamingChunk(content="正在生成营销文案...", metadata={"step": "copywriting", "status": "processing"})
            state = await self._generate_copy(state)
            if state.get("error"):
                yield StreamingChunk(error=state["error"], is_final=True)
                return

            yield StreamingChunk(
                content=f"已生成标题: {state['generated_copy']['title']}",
                metadata={"step": "copywriting", "status": "completed"}
            )

            # 定价建议
            yield StreamingChunk(content="正在分析定价...", metadata={"step": "pricing", "status": "processing"})
            state = await self._suggest_pricing(state)
            if state.get("error"):
                yield StreamingChunk(error=state["error"], is_final=True)
                return

            yield StreamingChunk(
                content=f"建议定价: {state['pricing_suggestion']['recommended']['price']}元",
                metadata={"step": "pricing", "status": "completed"}
            )

            # 整合结果
            state = await self._finalize_result(state)

            # 返回最终结果
            yield StreamingChunk(
                content="处理完成！",
                metadata={"step": "finalize", "status": "completed", "final_result": state["final_result"]},
                is_final=True
            )

        except Exception as e:
            logger.error(f"Error in process_streaming: {e}")
            yield StreamingChunk(error=str(e), is_final=True)


# 便捷函数
async def create_product_listing(
    image_url: str,
    user_description: str = "",
    location: str = ""
) -> Dict[str, Any]:
    """创建农产品上架（便捷函数）"""
    agent = AgriculturalAgent()
    return await agent.process(image_url, user_description, location)


# 测试代码
if __name__ == "__main__":
    import asyncio

    async def test():
        agent = AgriculturalAgent()

        # 测试用例（使用示例图片URL）
        result = await agent.process(
            image_url="https://example.com/apple.jpg",  # 替换为实际URL
            user_description="自家种的烟台苹果，很甜",
            location="山东烟台"
        )

        print("Result:", result)

    asyncio.run(test())
