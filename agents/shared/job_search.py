"""
岗位搜索引擎
支持向量搜索和关键词搜索的混合模式
"""

from typing import List, Dict, Any, Optional
from dataclasses import dataclass
import numpy as np
from loguru import logger

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from shared.vector_store import VectorStore, get_vector_store
from shared.embeddings import EmbeddingService, get_embedding_service


@dataclass
class Job:
    """岗位数据结构"""
    id: str
    company: str
    position: str
    location: str
    industry: str
    salary_range: str
    requirements: List[str]
    description: str
    benefits: List[str]
    skills_required: List[str] = None
    embedding_text: str = ""  # 用于生成向量的文本

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "company": self.company,
            "position": self.position,
            "location": self.location,
            "industry": self.industry,
            "salary_range": self.salary_range,
            "requirements": self.requirements,
            "description": self.description,
            "benefits": self.benefits,
            "skills_required": self.skills_required or []
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Job":
        return cls(
            id=data.get("id", ""),
            company=data.get("company", ""),
            position=data.get("position", ""),
            location=data.get("location", ""),
            industry=data.get("industry", ""),
            salary_range=data.get("salary_range", ""),
            requirements=data.get("requirements", []),
            description=data.get("description", ""),
            benefits=data.get("benefits", []),
            skills_required=data.get("skills_required", []),
            embedding_text=data.get("embedding_text", "")
        )

    def get_embedding_text(self) -> str:
        """生成用于嵌入的文本"""
        if self.embedding_text:
            return self.embedding_text

        parts = [
            f"职位: {self.position}",
            f"公司: {self.company}",
            f"行业: {self.industry}",
            f"地点: {self.location}",
            f"薪资: {self.salary_range}",
            f"要求: {', '.join(self.requirements)}",
            f"技能: {', '.join(self.skills_required or [])}",
            f"描述: {self.description}"
        ]
        return " ".join(parts)


@dataclass
class JobSearchResult:
    """岗位搜索结果"""
    job: Job
    score: float
    match_type: str  # "vector", "keyword", "hybrid"
    matched_skills: List[str] = None
    metadata: Dict[str, Any] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "job": self.job.to_dict(),
            "score": self.score,
            "match_type": self.match_type,
            "matched_skills": self.matched_skills or [],
            "metadata": self.metadata or {}
        }


class JobSearchEngine:
    """
    岗位搜索引擎
    支持向量搜索、关键词搜索和混合搜索
    """

    INDEX_NAME = "jobs_index"

    def __init__(
        self,
        vector_store: VectorStore = None,
        embedding_service: EmbeddingService = None,
        use_vector_search: bool = True
    ):
        self.vector_store = vector_store or get_vector_store(
            collection_name=self.INDEX_NAME,
            use_memory=True  # 默认使用内存模式
        )
        self.embedding_service = embedding_service or get_embedding_service(provider="mock")
        self.use_vector_search = use_vector_search
        self._fallback_jobs: List[Job] = []  # 备用模拟数据

        logger.info(f"JobSearchEngine initialized: use_vector_search={use_vector_search}")

    def set_fallback_jobs(self, jobs: List[Dict[str, Any]]):
        """设置备用岗位数据"""
        self._fallback_jobs = [Job.from_dict(job) for job in jobs]
        logger.info(f"Set {len(self._fallback_jobs)} fallback jobs")

    async def index_jobs(self, jobs: List[Dict[str, Any]]) -> bool:
        """
        将岗位索引到向量数据库

        Args:
            jobs: 岗位数据列表

        Returns:
            bool: 是否成功
        """
        try:
            job_objects = [Job.from_dict(job) for job in jobs]

            # 生成嵌入文本
            texts = [job.get_embedding_text() for job in job_objects]

            # 生成向量
            embeddings = await self.embedding_service.embed(texts)

            # 准备元数据
            metadatas = [job.to_dict() for job in job_objects]

            # 插入向量数据库
            await self.vector_store.insert(
                vectors=embeddings,
                texts=texts,
                metadatas=metadatas,
                categories=["job"] * len(jobs)
            )

            logger.info(f"Indexed {len(jobs)} jobs to vector store")
            return True

        except Exception as e:
            logger.error(f"Failed to index jobs: {e}")
            return False

    async def search(
        self,
        query: str,
        skills: List[str] = None,
        locations: List[str] = None,
        industries: List[str] = None,
        top_k: int = 10,
        min_score: float = 0.3,
        use_fallback: bool = True
    ) -> List[JobSearchResult]:
        """
        搜索岗位

        Args:
            query: 搜索查询（可以是技能、职位描述等）
            skills: 技能列表
            locations: 地点列表
            industries: 行业列表
            top_k: 返回数量
            min_score: 最低分数
            use_fallback: 是否在向量搜索失败时使用备用数据

        Returns:
            岗位搜索结果列表
        """
        results = []

        # 尝试向量搜索
        if self.use_vector_search:
            try:
                results = await self._vector_search(
                    query=query,
                    skills=skills,
                    locations=locations,
                    industries=industries,
                    top_k=top_k
                )
            except Exception as e:
                logger.warning(f"Vector search failed: {e}")

        # 如果向量搜索无结果，使用备用数据
        if not results and use_fallback:
            results = self._fallback_search(
                skills=skills or [],
                locations=locations or [],
                industries=industries or []
            )

        # 过滤低分结果
        results = [r for r in results if r.score >= min_score]

        # 排序并限制数量
        results.sort(key=lambda x: x.score, reverse=True)
        return results[:top_k]

    async def _vector_search(
        self,
        query: str,
        skills: List[str] = None,
        locations: List[str] = None,
        industries: List[str] = None,
        top_k: int = 10
    ) -> List[JobSearchResult]:
        """向量搜索"""
        # 构建查询文本
        query_parts = [query]
        if skills:
            query_parts.append(f"技能: {', '.join(skills)}")
        if locations:
            query_parts.append(f"地点: {', '.join(locations)}")
        if industries:
            query_parts.append(f"行业: {', '.join(industries)}")

        full_query = " ".join(query_parts)

        # 生成查询向量
        query_embeddings = await self.embedding_service.embed([full_query])
        query_vector = query_embeddings[0]

        # 向量搜索
        search_results = await self.vector_store.search(
            vector=query_vector,
            top_k=top_k * 2,  # 获取更多结果用于过滤
            category="job"
        )

        # 转换结果
        results = []
        for result in search_results:
            job_data = result.get("metadata", {})
            job = Job.from_dict(job_data)

            # 额外过滤
            if locations and job.location not in locations:
                continue
            if industries and job.industry not in industries:
                continue

            # 计算匹配的技能
            matched_skills = []
            if skills and job.skills_required:
                matched_skills = [
                    skill for skill in skills
                    if any(skill.lower() in rs.lower() for rs in job.skills_required)
                ]

            search_result = JobSearchResult(
                job=job,
                score=result.get("score", 0),
                match_type="vector",
                matched_skills=matched_skills,
                metadata={"raw_score": result.get("score", 0)}
            )
            results.append(search_result)

        return results

    def _fallback_search(
        self,
        skills: List[str],
        locations: List[str],
        industries: List[str]
    ) -> List[JobSearchResult]:
        """备用搜索（基于模拟数据）"""
        results = []

        for job in self._fallback_jobs:
            score = 0.0
            matched_skills = []

            # 技能匹配
            if skills and job.skills_required:
                for skill in skills:
                    if any(skill.lower() in rs.lower() for rs in job.skills_required):
                        score += 0.2
                        matched_skills.append(skill)

            # 地点匹配
            if locations and job.location in locations:
                score += 0.3

            # 行业匹配
            if industries and job.industry in industries:
                score += 0.2

            # 基础分数（确保有结果）
            score = max(score, 0.3)

            if score > 0:
                results.append(JobSearchResult(
                    job=job,
                    score=min(score, 1.0),
                    match_type="fallback",
                    matched_skills=matched_skills
                ))

        return results

    async def search_by_skills(
        self,
        skills: List[str],
        top_k: int = 10
    ) -> List[JobSearchResult]:
        """
        根据技能搜索岗位

        Args:
            skills: 技能列表
            top_k: 返回数量

        Returns:
            岗位搜索结果列表
        """
        query = f"技能: {', '.join(skills)}"
        return await self.search(query=query, skills=skills, top_k=top_k)

    async def search_by_resume(
        self,
        resume_skills: List[str],
        preferred_locations: List[str] = None,
        preferred_industries: List[str] = None,
        top_k: int = 10
    ) -> List[JobSearchResult]:
        """
        根据简历搜索匹配岗位

        Args:
            resume_skills: 简历中的技能
            preferred_locations: 期望地点
            preferred_industries: 期望行业
            top_k: 返回数量

        Returns:
            岗位搜索结果列表
        """
        query = f"寻找适合技能 {', '.join(resume_skills)} 的岗位"
        return await self.search(
            query=query,
            skills=resume_skills,
            locations=preferred_locations,
            industries=preferred_industries,
            top_k=top_k
        )

    def get_mock_jobs(self) -> List[Dict[str, Any]]:
        """获取模拟岗位数据"""
        return [
            {
                "id": "job_001",
                "company": "某某科技公司",
                "position": "Java开发工程师",
                "location": "北京",
                "industry": "互联网",
                "salary_range": "8k-15k",
                "requirements": ["Java", "Spring", "MySQL"],
                "description": "负责后端系统开发和维护",
                "benefits": ["五险一金", "双休", "年终奖"],
                "skills_required": ["Java", "Spring Boot", "MySQL", "Redis"]
            },
            {
                "id": "job_002",
                "company": "某某制造企业",
                "position": "生产主管",
                "location": "上海",
                "industry": "制造业",
                "salary_range": "6k-10k",
                "requirements": ["生产管理", "团队协作"],
                "description": "负责车间生产管理",
                "benefits": ["包食宿", "社保"],
                "skills_required": ["生产管理", "团队管理", "质量控制"]
            },
            {
                "id": "job_003",
                "company": "某某物流公司",
                "position": "仓库管理员",
                "location": "广州",
                "industry": "物流",
                "salary_range": "4k-7k",
                "requirements": ["细心", "责任心"],
                "description": "负责仓库货物管理",
                "benefits": ["社保", "加班费"],
                "skills_required": ["仓库管理", "Excel", "细心负责"]
            },
            {
                "id": "job_004",
                "company": "某某连锁超市",
                "position": "收银员",
                "location": "深圳",
                "industry": "零售",
                "salary_range": "3.5k-5k",
                "requirements": ["服务意识", "基础电脑操作"],
                "description": "负责收银和客户服务",
                "benefits": ["社保", "节日福利"],
                "skills_required": ["服务意识", "沟通能力", "收银操作"]
            },
            {
                "id": "job_005",
                "company": "某某建筑公司",
                "position": "施工员",
                "location": "成都",
                "industry": "建筑",
                "salary_range": "5k-9k",
                "requirements": ["施工经验", "安全管理"],
                "description": "负责现场施工管理",
                "benefits": ["包吃住", "意外险"],
                "skills_required": ["施工管理", "安全知识", "图纸识读"]
            },
            {
                "id": "job_006",
                "company": "某某互联网公司",
                "position": "前端开发工程师",
                "location": "北京",
                "industry": "互联网",
                "salary_range": "10k-18k",
                "requirements": ["JavaScript", "Vue/React", "CSS"],
                "description": "负责前端页面开发和优化",
                "benefits": ["五险一金", "弹性工作", "股票期权"],
                "skills_required": ["JavaScript", "Vue.js", "React", "CSS", "TypeScript"]
            },
            {
                "id": "job_007",
                "company": "某某电商公司",
                "position": "运营专员",
                "location": "杭州",
                "industry": "互联网",
                "salary_range": "6k-10k",
                "requirements": ["数据分析", "活动策划"],
                "description": "负责店铺运营和活动策划",
                "benefits": ["五险一金", "餐补", "交通补贴"],
                "skills_required": ["数据分析", "活动策划", "沟通能力", "Excel"]
            },
            {
                "id": "job_008",
                "company": "某某教育机构",
                "position": "课程顾问",
                "location": "上海",
                "industry": "教育",
                "salary_range": "5k-12k",
                "requirements": ["沟通能力", "销售经验"],
                "description": "负责课程销售和客户服务",
                "benefits": ["五险一金", "带薪培训", "绩效奖金"],
                "skills_required": ["沟通能力", "销售技巧", "客户服务"]
            }
        ]


# 全局搜索引擎实例
_global_job_search_engine: Optional[JobSearchEngine] = None


def get_job_search_engine(
    vector_store: VectorStore = None,
    embedding_service: EmbeddingService = None,
    use_vector_search: bool = True
) -> JobSearchEngine:
    """
    获取岗位搜索引擎实例

    Args:
        vector_store: 向量存储
        embedding_service: 嵌入服务
        use_vector_search: 是否使用向量搜索

    Returns:
        JobSearchEngine: 岗位搜索引擎实例
    """
    global _global_job_search_engine

    if _global_job_search_engine is None:
        _global_job_search_engine = JobSearchEngine(
            vector_store=vector_store,
            embedding_service=embedding_service,
            use_vector_search=use_vector_search
        )
        # 设置默认备用数据
        _global_job_search_engine.set_fallback_jobs(
            _global_job_search_engine.get_mock_jobs()
        )

    return _global_job_search_engine


def reset_job_search_engine():
    """重置岗位搜索引擎"""
    global _global_job_search_engine
    _global_job_search_engine = None
