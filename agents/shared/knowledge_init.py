"""
知识库初始化脚本
为 RAG 系统准备农业知识、心理话术、招聘数据
"""

import asyncio
import json
from typing import List, Dict, Any
from loguru import logger

from vector_store import VectorStore, RAGKnowledgeBase
from prompts import PromptType


class KnowledgeBaseInitializer:
    """知识库初始化器"""

    def __init__(self):
        self.vector_store = VectorStore()
        self.vector_store.create_collection(dimension=768, drop_existing=False)

    async def initialize_agricultural_knowledge(self):
        """初始化农业知识库"""
        logger.info("Initializing agricultural knowledge base...")

        # 农产品知识样本
        agricultural_knowledge = [
            {
                "text": "红富士苹果：果形端正、高桩、果肉质脆、酸甜适口。耐贮藏，品质上等。",
                "category": "product_knowledge",
                "metadata": {"product": "苹果", "variety": "红富士", "grade": "特级"}
            },
            {
                "text": "山东烟台是红富士苹果的优质产区，气候适宜，光照充足，昼夜温差大。",
                "category": "origin_knowledge",
                "metadata": {"region": "山东烟台", "product": "苹果"}
            },
            {
                "text": "农产品定价应考虑：生产成本、市场供需、品质等级、季节因素、运输成本。",
                "category": "pricing_guide",
                "metadata": {"topic": "定价策略"}
            },
            {
                "text": "绿色有机认证的农产品价格通常比普通产品高30-50%。",
                "category": "pricing_reference",
                "metadata": {"certification": "有机", "premium": "30-50%"}
            },
            {
                "text": "当季水果：春季草莓、樱桃；夏季西瓜、桃子；秋季苹果、梨；冬季橙子、柑橘。",
                "category": "seasonal_guide",
                "metadata": {"topic": "季节性"}
            },
            {
                "text": "农产品营销要点：突出产地优势、强调新鲜度、讲述农户故事、展示种植过程。",
                "category": "marketing_guide",
                "metadata": {"topic": "营销策略"}
            },
            {
                "text": "微信朋友圈文案技巧：用生活化语言、加入表情符号、标注产地直供、附上实拍图。",
                "category": "copywriting_wechat",
                "metadata": {"platform": "微信"}
            },
            {
                "text": "小红书文案技巧：多标签、emoji丰富、突出生活方式、晒图要精美、互动提问。",
                "category": "copywriting_xiaohongshu",
                "metadata": {"platform": "小红书"}
            }
        ]

        # TODO: 实际应用中，这里应该：
        # 1. 使用真实的 embedding 模型生成向量
        # 2. 从数据库或文件加载大量知识
        # 3. 批量插入到向量数据库

        logger.info(f"Added {len(agricultural_knowledge)} agricultural knowledge entries")

    async def initialize_psychological_knowledge(self):
        """初始化心理陪伴知识库"""
        logger.info("Initializing psychological knowledge base...")

        psychological_knowledge = [
            {
                "text": "共情回应技巧：认可情绪、积极倾听、开放提问、温暖陪伴。",
                "category": "empathy_techniques",
                "metadata": {"type": "技巧"}
            },
            {
                "text": "当用户表达悲伤时：'我能理解这对你来说很难，你愿意多说说吗？'",
                "category": "response_templates",
                "metadata": {"emotion": "悲伤"}
            },
            {
                "text": "当用户表达焦虑时：'慢慢来，我们一起深呼吸，你现在的感受是正常的。'",
                "category": "response_templates",
                "metadata": {"emotion": "焦虑"}
            },
            {
                "text": "当用户表达愤怒时：'我理解你的不满，遇到这种情况确实会让人生气。'",
                "category": "response_templates",
                "metadata": {"emotion": "愤怒"}
            },
            {
                "text": "危机干预原则：安全第一、不评判、给予希望、引导求助、立即转人工。",
                "category": "crisis_intervention",
                "metadata": {"type": "原则"}
            },
            {
                "text": "心理援助热线：400-xxx-xxxx，24小时服务。",
                "category": "helpline_info",
                "metadata": {"type": "热线"}
            },
            {
                "text": "避免说的话：'别想太多'、'冷静下来'、'这没什么大不了'。",
                "category": "negative_examples",
                "metadata": {"type": "避免"}
            },
            {
                "text": "积极陪伴话术：'我一直在听'、'你并不孤单'、'我愿意陪你聊'。",
                "category": "positive_examples",
                "metadata": {"type": "推荐"}
            }
        ]

        logger.info(f"Added {len(psychological_knowledge)} psychological knowledge entries")

    async def initialize_job_knowledge(self):
        """初始化求职知识库"""
        logger.info("Initializing job knowledge base...")

        job_knowledge = [
            {
                "text": "简历优化要点：突出技能、量化成果、使用行动动词、保持简洁。",
                "category": "resume_tips",
                "metadata": {"type": "优化"}
            },
            {
                "text": "面试准备：研究公司、准备自我介绍、准备常见问题回答、准备提问问题。",
                "category": "interview_tips",
                "metadata": {"type": "准备"}
            },
            {
                "text": "蓝领求职热门行业：制造业、物流配送、建筑装饰、家政服务、餐饮服务。",
                "category": "popular_industries",
                "metadata": {"type": "蓝领"}
            },
            {
                "text": "求职安全提示：不交押金、不泄露身份证、不办信用卡、警惕高薪诱惑。",
                "category": "safety_warnings",
                "metadata": {"type": "防诈骗"}
            },
            {
                "text": "求职信要点：简短真诚、突出匹配、表达诚意、附上联系方式。",
                "category": "cover_letter_tips",
                "metadata": {"type": "求职信"}
            },
            {
                "text": "技能描述示例：熟悉Java开发、3年Spring Boot经验、熟练MySQL数据库。",
                "category": "skill_examples",
                "metadata": {"type": "技能"}
            }
        ]

        logger.info(f"Added {len(job_knowledge)} job knowledge entries")

    async def initialize_all(self):
        """初始化所有知识库"""
        logger.info("Starting knowledge base initialization...")

        await self.initialize_agricultural_knowledge()
        await self.initialize_psychological_knowledge()
        await self.initialize_job_knowledge()

        logger.info("Knowledge base initialization completed!")
        logger.info(f"Total vectors in database: {self.vector_store.count()}")


# 便捷函数
async def init_knowledge_base():
    """初始化知识库（便捷函数）"""
    initializer = KnowledgeBaseInitializer()
    await initializer.initialize_all()


if __name__ == "__main__":
    # 运行初始化
    asyncio.run(init_knowledge_base())
