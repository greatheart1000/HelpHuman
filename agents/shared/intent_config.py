"""
意图配置管理模块
支持从 YAML 文件加载意图关键词配置
支持动态更新配置
"""

from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from pathlib import Path
import yaml
import os
from loguru import logger
from datetime import datetime
import threading


@dataclass
class IntentDefinition:
    """意图定义"""
    name: str
    agent_type: str
    description: str = ""
    keywords: List[str] = field(default_factory=list)
    examples: List[str] = field(default_factory=list)
    priority: int = 0
    enabled: bool = True


class IntentConfig:
    """
    意图配置管理器
    支持从 YAML 文件加载配置，支持热更新
    """

    def __init__(self, config_path: str = None):
        self.config_path = config_path or self._get_default_config_path()
        self._intents: Dict[str, IntentDefinition] = {}
        self._keyword_index: Dict[str, List[str]] = {}  # keyword -> intent_names
        self._last_loaded: datetime = None
        self._lock = threading.RLock()

        # 加载配置
        self.reload()

    def _get_default_config_path(self) -> str:
        """获取默认配置文件路径"""
        current_dir = Path(__file__).parent
        config_path = current_dir.parent / "config" / "intent_keywords.yaml"
        return str(config_path)

    def reload(self) -> bool:
        """
        重新加载配置文件

        Returns:
            bool: 是否成功
        """
        with self._lock:
            try:
                if not os.path.exists(self.config_path):
                    logger.warning(f"Config file not found: {self.config_path}")
                    self._load_default_config()
                    return False

                with open(self.config_path, 'r', encoding='utf-8') as f:
                    config_data = yaml.safe_load(f)

                self._parse_config(config_data)
                self._build_keyword_index()
                self._last_loaded = datetime.now()

                logger.info(f"Intent config loaded: {len(self._intents)} intents, "
                           f"{len(self._keyword_index)} keywords")
                return True

            except Exception as e:
                logger.error(f"Failed to load intent config: {e}")
                self._load_default_config()
                return False

    def _parse_config(self, config_data: Dict[str, Any]):
        """解析配置数据"""
        self._intents.clear()

        # 获取优先级配置
        priorities = config_data.get("priority", {})

        for intent_name, intent_data in config_data.items():
            if intent_name == "priority":
                continue

            if isinstance(intent_data, dict):
                priority = priorities.get(intent_name, 0)

                intent_def = IntentDefinition(
                    name=intent_name,
                    agent_type=intent_data.get("agent_type", "unknown"),
                    description=intent_data.get("description", ""),
                    keywords=intent_data.get("keywords", []),
                    examples=intent_data.get("examples", []),
                    priority=priority
                )
                self._intents[intent_name] = intent_def

    def _build_keyword_index(self):
        """构建关键词索引"""
        self._keyword_index.clear()

        for intent_name, intent_def in self._intents.items():
            for keyword in intent_def.keywords:
                keyword_lower = keyword.lower()
                if keyword_lower not in self._keyword_index:
                    self._keyword_index[keyword_lower] = []
                self._keyword_index[keyword_lower].append(intent_name)

    def _load_default_config(self):
        """加载默认配置（硬编码的备用配置）"""
        default_config = {
            "sell_product": {
                "agent_type": "agricultural",
                "keywords": ["卖", "出售", "上架", "农产品", "水果", "蔬菜"]
            },
            "price_inquiry": {
                "agent_type": "agricultural",
                "keywords": ["多少钱", "价格", "定价"]
            },
            "emotional_support": {
                "agent_type": "comfort",
                "keywords": ["难过", "焦虑", "压力", "心情不好"]
            },
            "chitchat": {
                "agent_type": "comfort",
                "keywords": ["你好", "在吗", "天气"]
            },
            "crisis_help": {
                "agent_type": "comfort",
                "keywords": ["不想活了", "自杀", "绝望"]
            },
            "find_job": {
                "agent_type": "job_matching",
                "keywords": ["找工作", "求职", "招聘", "岗位"]
            },
            "resume_help": {
                "agent_type": "job_matching",
                "keywords": ["简历", "自我介绍"]
            }
        }

        self._parse_config(default_config)
        self._build_keyword_index()
        logger.info("Loaded default intent config")

    def get_intent(self, intent_name: str) -> Optional[IntentDefinition]:
        """获取意图定义"""
        return self._intents.get(intent_name)

    def get_all_intents(self) -> Dict[str, IntentDefinition]:
        """获取所有意图"""
        return self._intents.copy()

    def get_keywords_for_intent(self, intent_name: str) -> List[str]:
        """获取指定意图的关键词"""
        intent = self._intents.get(intent_name)
        return intent.keywords if intent else []

    def get_intents_for_keyword(self, keyword: str) -> List[str]:
        """获取包含指定关键词的意图"""
        return self._keyword_index.get(keyword.lower(), [])

    def get_intents_by_agent_type(self, agent_type: str) -> List[IntentDefinition]:
        """获取指定 Agent 类型的所有意图"""
        return [
            intent for intent in self._intents.values()
            if intent.agent_type == agent_type
        ]

    def add_intent(self, intent_def: IntentDefinition) -> bool:
        """
        添加新意图

        Args:
            intent_def: 意图定义

        Returns:
            bool: 是否成功
        """
        with self._lock:
            try:
                self._intents[intent_def.name] = intent_def
                # 更新关键词索引
                for keyword in intent_def.keywords:
                    keyword_lower = keyword.lower()
                    if keyword_lower not in self._keyword_index:
                        self._keyword_index[keyword_lower] = []
                    if intent_def.name not in self._keyword_index[keyword_lower]:
                        self._keyword_index[keyword_lower].append(intent_def.name)
                return True
            except Exception as e:
                logger.error(f"Failed to add intent: {e}")
                return False

    def update_intent_keywords(
        self,
        intent_name: str,
        keywords: List[str]
    ) -> bool:
        """
        更新意图的关键词

        Args:
            intent_name: 意图名称
            keywords: 新的关键词列表

        Returns:
            bool: 是否成功
        """
        with self._lock:
            intent = self._intents.get(intent_name)
            if not intent:
                return False

            # 移除旧的关键词索引
            for old_keyword in intent.keywords:
                keyword_lower = old_keyword.lower()
                if keyword_lower in self._keyword_index:
                    if intent_name in self._keyword_index[keyword_lower]:
                        self._keyword_index[keyword_lower].remove(intent_name)

            # 更新关键词
            intent.keywords = keywords

            # 添加新的关键词索引
            for keyword in keywords:
                keyword_lower = keyword.lower()
                if keyword_lower not in self._keyword_index:
                    self._keyword_index[keyword_lower] = []
                if intent_name not in self._keyword_index[keyword_lower]:
                    self._keyword_index[keyword_lower].append(intent_name)

            return True

    def save_to_file(self, file_path: str = None) -> bool:
        """
        保存配置到文件

        Args:
            file_path: 文件路径，默认使用当前配置路径

        Returns:
            bool: 是否成功
        """
        path = file_path or self.config_path

        with self._lock:
            try:
                # 构建 YAML 数据
                config_data = {}
                priorities = {}

                for intent_name, intent_def in self._intents.items():
                    config_data[intent_name] = {
                        "agent_type": intent_def.agent_type,
                        "description": intent_def.description,
                        "keywords": intent_def.keywords,
                        "examples": intent_def.examples
                    }
                    if intent_def.priority > 0:
                        priorities[intent_name] = intent_def.priority

                config_data["priority"] = priorities

                # 确保目录存在
                os.makedirs(os.path.dirname(path), exist_ok=True)

                # 写入文件
                with open(path, 'w', encoding='utf-8') as f:
                    yaml.dump(config_data, f, allow_unicode=True, default_flow_style=False)

                logger.info(f"Intent config saved to {path}")
                return True

            except Exception as e:
                logger.error(f"Failed to save intent config: {e}")
                return False

    def get_keyword_count(self) -> int:
        """获取关键词总数"""
        return len(self._keyword_index)

    def get_intent_count(self) -> int:
        """获取意图总数"""
        return len(self._intents)

    def search_intents(self, query: str) -> List[str]:
        """
        搜索匹配的意图

        Args:
            query: 查询文本

        Returns:
            匹配的意图名称列表
        """
        query_lower = query.lower()
        matched_intents = set()

        for keyword, intents in self._keyword_index.items():
            if keyword in query_lower:
                matched_intents.update(intents)

        return list(matched_intents)


# 全局配置实例
_global_intent_config: Optional[IntentConfig] = None


def get_intent_config(config_path: str = None) -> IntentConfig:
    """
    获取意图配置实例

    Args:
        config_path: 配置文件路径

    Returns:
        IntentConfig: 意图配置实例
    """
    global _global_intent_config

    if _global_intent_config is None:
        _global_intent_config = IntentConfig(config_path)

    return _global_intent_config


def reset_intent_config():
    """重置意图配置"""
    global _global_intent_config
    _global_intent_config = None
