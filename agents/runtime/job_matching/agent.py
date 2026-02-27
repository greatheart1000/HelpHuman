"""
求职匹配 Agent
实现简历解析、岗位匹配和求职信生成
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


class JobMatchState(TypedDict):
    """求职匹配状态"""
    messages: Annotated[List[BaseMessage], operator.add]

    # 输入
    resume_content: str  # 简历内容（文本或OCR结果）
    resume_image: Optional[str]  # 简历图片URL
    job_preferences: Optional[Dict[str, Any]]  # 求职偏好

    # 中间结果
    parsed_resume: Optional[Dict[str, Any]]  # 解析后的简历
    candidate_jobs: Optional[List[Dict[str, Any]]]  # 候选岗位
    match_results: Optional[List[Dict[str, Any]]]  # 匹配结果

    # 最终结果
    recommended_jobs: Optional[List[Dict[str, Any]]]  # 推荐岗位
    cover_letters: Optional[Dict[str, str]]  # 求职信

    # 元数据
    error: Optional[str]
    token_usage: Optional[Dict[str, Any]]


class MatchRecommendation(Enum):
    """匹配推荐等级"""
    STRONGLY_RECOMMENDED = "strongly_recommended"
    RECOMMENDED = "recommended"
    CONSIDER = "consider"
    NOT_RECOMMENDED = "not_recommended"


class JobMatchingAgent:
    """求职匹配 Agent"""

    def __init__(
        self,
        llm_client: Optional[LLMClient] = None,
        knowledge_base: Optional[RAGKnowledgeBase] = None
    ):
        self.llm = llm_client or get_llm()
        self.knowledge_base = knowledge_base or get_knowledge_base(
            RAGKnowledgeBase.TYPE_JOB
        )
        self.prompt_manager = get_prompt_manager()

        # 构建 LangGraph 工作流
        self.workflow = self._build_workflow()

    def _build_workflow(self) -> StateGraph:
        """构建 LangGraph 工作流"""

        workflow = StateGraph(JobMatchState)

        # 添加节点
        workflow.add_node("parse_resume", self._parse_resume)
        workflow.add_node("search_jobs", self._search_jobs)
        workflow.add_node("match_jobs", self._match_jobs)
        workflow.add_node("generate_cover_letters", self._generate_cover_letters)
        workflow.add_node("finalize", self._finalize_result)
        workflow.add_node("error_handling", self._handle_error)

        # 设置入口点
        workflow.set_entry_point("parse_resume")

        # 添加边
        workflow.add_conditional_edges(
            "parse_resume",
            self._check_error,
            {
                "error": "error_handling",
                "continue": "search_jobs"
            }
        )

        workflow.add_conditional_edges(
            "search_jobs",
            self._check_error,
            {
                "error": "error_handling",
                "continue": "match_jobs"
            }
        )

        workflow.add_conditional_edges(
            "match_jobs",
            self._check_error,
            {
                "error": "error_handling",
                "continue": "generate_cover_letters"
            }
        )

        workflow.add_conditional_edges(
            "generate_cover_letters",
            self._check_error,
            {
                "error": "error_handling",
                "continue": "finalize"
            }
        )

        workflow.add_edge("finalize", END)
        workflow.add_edge("error_handling", END)

        return workflow.compile()

    async def _parse_resume(self, state: JobMatchState) -> JobMatchState:
        """步骤1: 解析简历"""
        logger.info("Step 1: Parsing resume")

        try:
            # 构建简历解析 Prompt
            prompt = self.prompt_manager.get(
                PromptType.JOB_RESUME_PARSE,
                resume_content=state["resume_content"]
            )

            messages = [HumanMessage(content=prompt)]

            # 调用 LLM
            response = await self.llm.achat(messages)

            # 解析结果 - 兼容 LLMResponse 对象和字典
            import json
            content = response.content if hasattr(response, 'content') else response.get("content", "")
            parsed_resume = json.loads(content)

            # 合并求职偏好
            if state.get("job_preferences"):
                prefs = parsed_resume.get("job_preferences", {})
                prefs.update(state["job_preferences"])
                parsed_resume["job_preferences"] = prefs

            state["parsed_resume"] = parsed_resume
            personal_info = parsed_resume.get('personal_info', {})
            state["messages"].append(
                AIMessage(content=f"Resume parsed for: {personal_info.get('name', 'Candidate')}")
            )

            skills = parsed_resume.get('skills', {})
            skill_count = len(skills.get('technical', [])) + len(skills.get('soft', []))
            logger.info(f"Resume parsed: {skill_count} skills identified")

        except Exception as e:
            logger.error(f"Error parsing resume: {e}")
            state["error"] = f"简历解析失败: {str(e)}"

        return state

    async def _search_jobs(self, state: JobMatchState) -> JobMatchState:
        """步骤2: 搜索候选岗位"""
        logger.info("Step 2: Searching for candidate jobs")

        try:
            # 从简历中提取关键信息
            skills = state["parsed_resume"].get("skills", [])
            preferred_locations = state["parsed_resume"].get("job_preferences", {}).get("expected_locations", [])
            preferred_industries = state["parsed_resume"].get("job_preferences", {}).get("expected_industries", [])

            # 实际应用中，这里会从数据库/向量数据库搜索
            # 现在用模拟数据
            candidate_jobs = self._get_mock_jobs(
                skills=skills,
                locations=preferred_locations,
                industries=preferred_industries
            )

            state["candidate_jobs"] = candidate_jobs
            state["messages"].append(
                AIMessage(content=f"Found {len(candidate_jobs)} candidate jobs")
            )

            logger.info(f"Found {len(candidate_jobs)} candidate jobs")

        except Exception as e:
            logger.error(f"Error searching jobs: {e}")
            state["error"] = f"岗位搜索失败: {str(e)}"

        return state

    async def _match_jobs(self, state: JobMatchState) -> JobMatchState:
        """步骤3: 匹配岗位"""
        logger.info("Step 3: Matching jobs with resume")

        try:
            match_results = []

            for job in state["candidate_jobs"]:
                # 为每个岗位进行匹配分析
                prompt = self.prompt_manager.get(
                    PromptType.JOB_MATCHING,
                    resume_info=state["parsed_resume"],
                    job_info=job
                )

                messages = [HumanMessage(content=prompt)]
                response = await self.llm.achat(messages)

                import json
                content = response.content if hasattr(response, 'content') else response.get("content", "")
                match_analysis = json.loads(content)

                # 添加岗位信息和匹配分数
                match_results.append({
                    "job": job,
                    "match_score": match_analysis.get("match_score", 0),
                    "score_breakdown": match_analysis.get("score_breakdown", {}),
                    "strengths": match_analysis.get("strengths", []),
                    "gaps": match_analysis.get("gaps", []),
                    "recommendation": match_analysis.get("recommendation", "不推荐"),
                    "suggestions": match_analysis.get("suggestions", [])
                })

            # 按匹配分数排序
            match_results.sort(key=lambda x: x["match_score"], reverse=True)

            state["match_results"] = match_results
            state["messages"].append(
                AIMessage(content=f"Matched {len(match_results)} jobs")
            )

            logger.info(f"Job matching completed. Top score: {match_results[0]['match_score'] if match_results else 0}")

        except Exception as e:
            logger.error(f"Error matching jobs: {e}")
            state["error"] = f"岗位匹配失败: {str(e)}"

        return state

    async def _generate_cover_letters(self, state: JobMatchState) -> JobMatchState:
        """步骤4: 生成求职信"""
        logger.info("Step 4: Generating cover letters")

        try:
            cover_letters = {}

            # 为前3个最匹配的岗位生成求职信
            top_matches = state["match_results"][:3]

            for i, match_result in enumerate(top_matches):
                job = match_result["job"]

                # 生成求职信
                prompt = self.prompt_manager.get(
                    PromptType.JOB_COVER_LETTER,
                    resume_info=state["parsed_resume"],
                    job_info=job,
                    match_analysis=match_result
                )

                messages = [HumanMessage(content=prompt)]
                response = await self.llm.achat(messages)

                import json
                content = response.content if hasattr(response, 'content') else response.get("content", "")
                cover_letter = json.loads(content)

                cover_letters[f"job_{i+1}_{job.get('position', 'unknown')}"] = cover_letter

            state["cover_letters"] = cover_letters
            state["messages"].append(
                AIMessage(content=f"Generated {len(cover_letters)} cover letters")
            )

            logger.info(f"Generated {len(cover_letters)} cover letters")

        except Exception as e:
            logger.error(f"Error generating cover letters: {e}")
            state["error"] = f"求职信生成失败: {str(e)}"

        return state

    async def _finalize_result(self, state: JobMatchState) -> JobMatchState:
        """步骤5: 整合最终结果"""
        logger.info("Step 5: Finalizing job recommendations")

        try:
            # 提取推荐岗位（只保留推荐和强烈推荐的）
            recommended_jobs = [
                match for match in state["match_results"]
                if match["recommendation"] in ["强烈推荐", "推荐"]
            ]

            # 构建最终结果
            final_result = {
                "candidate_profile": {
                    "name": state["parsed_resume"]["personal_info"].get("name", ""),
                    "skills": state["parsed_resume"]["skills"],
                    "experience": len(state["parsed_resume"].get("work_experience", [])),
                    "location": state["parsed_resume"]["personal_info"].get("location", "")
                },
                "recommended_jobs": [
                    {
                        "job": match["job"],
                        "match_score": match["match_score"],
                        "recommendation": match["recommendation"],
                        "strengths": match["strengths"],
                        "cover_letter": state["cover_letters"].get(
                            f"job_{i+1}_{match['job']['position']}",
                            {}
                        )
                    }
                    for i, match in enumerate(recommended_jobs[:5])
                ],
                "statistics": {
                    "total_candidates": len(state["candidate_jobs"]),
                    "matched_jobs": len(state["match_results"]),
                    "recommended_jobs": len(recommended_jobs),
                    "top_match_score": state["match_results"][0]["match_score"] if state["match_results"] else 0
                }
            }

            state["recommended_jobs"] = final_result
            state["messages"].append(AIMessage(content="Job recommendations finalized"))

            logger.info("Job recommendations finalized")

        except Exception as e:
            logger.error(f"Error finalizing: {e}")
            state["error"] = f"结果整合失败: {str(e)}"

        return state

    async def _handle_error(self, state: JobMatchState) -> JobMatchState:
        """错误处理"""
        logger.error(f"Handling error: {state.get('error')}")

        state["recommended_jobs"] = {
            "error": state["error"],
            "fallback_suggestions": [
                "完善简历中的技能描述",
                "扩大求职地区范围",
                "调整期望薪资"
            ]
        }

        return state

    def _check_error(self, state: JobMatchState) -> str:
        """检查是否有错误"""
        if state.get("error"):
            return "error"
        return "continue"

    def _get_mock_jobs(
        self,
        skills: List[str],
        locations: List[str],
        industries: List[str]
    ) -> List[Dict[str, Any]]:
        """获取模拟岗位数据（实际应用中从数据库获取）"""
        return [
            {
                "id": "job_001",
                "company": "某某科技公司",
                "position": "Java开发工程师",
                "location": locations[0] if locations else "北京",
                "industry": industries[0] if industries else "互联网",
                "salary_range": "8k-15k",
                "requirements": ["Java", "Spring", "MySQL"],
                "description": "负责后端系统开发和维护",
                "benefits": ["五险一金", "双休", "年终奖"]
            },
            {
                "id": "job_002",
                "company": "某某制造企业",
                "position": "生产主管",
                "location": locations[0] if locations else "上海",
                "industry": "制造业",
                "salary_range": "6k-10k",
                "requirements": ["生产管理", "团队协作"],
                "description": "负责车间生产管理",
                "benefits": ["包食宿", "社保"]
            },
            {
                "id": "job_003",
                "company": "某某物流公司",
                "position": "仓库管理员",
                "location": locations[0] if locations else "广州",
                "industry": "物流",
                "salary_range": "4k-7k",
                "requirements": ["细心", "责任心"],
                "description": "负责仓库货物管理",
                "benefits": ["社保", "加班费"]
            },
            {
                "id": "job_004",
                "company": "某某连锁超市",
                "position": "收银员",
                "location": locations[0] if locations else "深圳",
                "industry": "零售",
                "salary_range": "3.5k-5k",
                "requirements": ["服务意识", "基础电脑操作"],
                "description": "负责收银和客户服务",
                "benefits": ["社保", "节日福利"]
            },
            {
                "id": "job_005",
                "company": "某某建筑公司",
                "position": "施工员",
                "location": locations[0] if locations else "成都",
                "industry": "建筑",
                "salary_range": "5k-9k",
                "requirements": ["施工经验", "安全管理"],
                "description": "负责现场施工管理",
                "benefits": ["包吃住", "意外险"]
            }
        ]

    async def match_jobs(
        self,
        resume_content: str,
        job_preferences: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        匹配岗位

        Args:
            resume_content: 简历内容
            job_preferences: 求职偏好

        Returns:
            Dict[str, Any]: 匹配结果
        """
        logger.info("Starting job matching process")

        # 初始化状态
        initial_state: JobMatchState = {
            "messages": [],
            "resume_content": resume_content,
            "resume_image": None,
            "job_preferences": job_preferences,
            "parsed_resume": None,
            "candidate_jobs": None,
            "match_results": None,
            "recommended_jobs": None,
            "cover_letters": None,
            "error": None,
            "token_usage": None
        }

        try:
            # 执行工作流
            final_state = await self.workflow.ainvoke(initial_state)

            # 统计token使用
            token_counter = TokenCounter()
            token_counter.add_input(len(resume_content) + 1000)
            token_counter.add_output(3000)

            final_state["token_usage"] = token_counter.get_usage()

            return final_state["recommended_jobs"] or {
                "error": final_state["error"],
                "statistics": {}
            }

        except Exception as e:
            logger.error(f"Error in match_jobs: {e}")
            return {
                "error": f"匹配失败: {str(e)}",
                "statistics": {}
            }

    async def match_jobs_streaming(
        self,
        resume_content: str,
        job_preferences: Dict[str, Any] = None
    ):
        """
        流式匹配岗位

        Args:
            resume_content: 简历内容
            job_preferences: 求职偏好

        Yields:
            StreamingChunk: 流式输出块
        """
        from shared.streaming import StreamingChunk

        logger.info("Starting job matching with streaming")

        yield StreamingChunk(
            content="正在解析您的简历...",
            metadata={"step": "parse_resume", "status": "processing"}
        )

        initial_state: JobMatchState = {
            "messages": [],
            "resume_content": resume_content,
            "resume_image": None,
            "job_preferences": job_preferences,
            "parsed_resume": None,
            "candidate_jobs": None,
            "match_results": None,
            "recommended_jobs": None,
            "cover_letters": None,
            "error": None,
            "token_usage": None
        }

        try:
            # 解析简历
            state = await self._parse_resume(initial_state)
            if state.get("error"):
                yield StreamingChunk(error=state["error"], is_final=True)
                return

            parsed = state["parsed_resume"]
            yield StreamingChunk(
                content=f"识别到 {len(parsed.get('skills', []))} 项技能",
                metadata={"step": "parse_resume", "status": "completed", "skills": parsed.get("skills", [])}
            )

            # 搜索岗位
            yield StreamingChunk(
                content="正在搜索合适岗位...",
                metadata={"step": "search_jobs", "status": "processing"}
            )

            state = await self._search_jobs(state)

            yield StreamingChunk(
                content=f"找到 {len(state['candidate_jobs'])} 个相关岗位",
                metadata={"step": "search_jobs", "status": "completed"}
            )

            # 匹配岗位
            yield StreamingChunk(
                content="正在分析匹配度...",
                metadata={"step": "match_jobs", "status": "processing"}
            )

            state = await self._match_jobs(state)
            if state.get("error"):
                yield StreamingChunk(error=state["error"], is_final=True)
                return

            top_score = state["match_results"][0]["match_score"] if state["match_results"] else 0
            yield StreamingChunk(
                content=f"最高匹配度: {top_score:.0%}",
                metadata={"step": "match_jobs", "status": "completed", "top_score": top_score}
            )

            # 生成求职信
            yield StreamingChunk(
                content="正在生成求职信...",
                metadata={"step": "generate_cover_letters", "status": "processing"}
            )

            state = await self._generate_cover_letters(state)

            # 整合结果
            state = await self._finalize_result(state)

            yield StreamingChunk(
                content="匹配完成！",
                metadata={
                    "step": "finalize",
                    "status": "completed",
                    "result": state["recommended_jobs"]
                },
                is_final=True
            )

        except Exception as e:
            logger.error(f"Error in match_jobs_streaming: {e}")
            yield StreamingChunk(error=str(e), is_final=True)


# 便捷函数
async def find_jobs(
    resume_content: str,
    job_preferences: Dict[str, Any] = None
) -> Dict[str, Any]:
    """查找匹配岗位（便捷函数）"""
    agent = JobMatchingAgent()
    return await agent.match_jobs(resume_content, job_preferences)


# 测试代码
if __name__ == "__main__":
    import asyncio

    async def test():
        agent = JobMatchingAgent()

        # 测试简历
        test_resume = """
        张三，男，28岁，山东人

        工作经历：
        2020-2023: 某科技公司 Java开发工程师
        负责后端系统开发，使用Java、Spring Boot、MySQL

        技能：Java, Spring Boot, MySQL, Redis

        求职意向：
        期望行业：互联网、制造业
        期望地区：北京、上海
        期望薪资：10k-15k
        """

        result = await agent.match_jobs(
            resume_content=test_resume,
            job_preferences={
                "expected_locations": ["北京", "上海"],
                "expected_industries": ["互联网", "制造业"]
            }
        )

        print("Job matching result:", result)

    asyncio.run(test())
