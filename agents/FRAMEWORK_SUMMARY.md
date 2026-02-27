# HelpNet AI Agent 工作流框架

## 项目概述

本项目是一个基于 LangGraph 的 AI Agent 工作流框架，为"助农直通车"平台提供智能服务支持。

## 架构设计

```
agents/
├── api/                          # API 服务层
│   └── main.py                   # FastAPI 服务入口
├── coordinator/                  # 协调器层
│   └── langgraph_coordinator.py  # Agent 协调与路由
├── runtime/                      # Agent 运行时
│   ├── agricultural/             # 农产品文案 Agent
│   │   └── agent.py
│   ├── comfort/                  # 情感陪伴 Agent
│   │   └── agent.py
│   └── job_matching/             # 就业匹配 Agent
│       └── agent.py
├── shared/                       # 共享模块
│   ├── llm/                      # LLM 接口封装
│   │   └── base.py
│   ├── prompts.py                # Prompt 模板管理
│   ├── streaming.py              # 流式输出工具
│   └── vector_store.py           # 向量存储
└── tests/                        # 测试文件
```

## 核心功能

### 1. LLM 客户端 (`shared/llm/base.py`)

- 支持多个 LLM 提供商：通义千问、OpenAI、智谱 AI、DeepSeek
- 统一的异步接口
- 流式输出支持
- 多模态（图像）支持
- Embedding 支持

```python
from agents.shared.llm.base import get_llm

llm = get_llm()
response = await llm.achat([{"role": "user", "content": "你好"}])
```

### 2. 向量存储 (`shared/vector_store.py`)

- 支持 Milvus 和内存模式
- 自动回退机制
- RAG 知识库支持

```python
from agents.shared.vector_store import get_vector_store

store = get_vector_store(use_memory=True)
await store.insert(vectors, texts, metadatas)
results = await store.search(query_vector, top_k=5)
```

### 3. Prompt 管理 (`shared/prompts.py`)

- 集中管理所有 Prompt 模板
- 支持动态变量注入
- 支持自定义模板

```python
from agents.shared.prompts import get_prompt_manager, PromptType

manager = get_prompt_manager()
prompt = manager.get(PromptType.COMFORT_EMPATHY, user_message="...")
```

### 4. Agent 协调器 (`coordinator/langgraph_coordinator.py`)

- 意图识别（规则 + LLM）
- 自动路由到对应 Agent
- 结果聚合

```python
from agents.coordinator.langgraph_coordinator import get_coordinator

coordinator = get_coordinator()
result = await coordinator.process_request({
    "user_message": "我想卖苹果",
    "image_url": "..."
})
```

### 5. API 服务 (`api/main.py`)

- RESTful API
- SSE 流式输出
- 自动路由
- 健康检查

```bash
# 启动服务
python run.py api

# API 端点
POST /api/v1/process              # 通用请求（自动路由）
POST /api/v1/agricultural/listing # 农产品上架
POST /api/v1/comfort/chat         # 心理陪伴
POST /api/v1/jobs/match           # 求职匹配
```

## Agent 实现

### 农产品 Agent

工作流程：
1. 图像分析 → 识别产品类型、品质等级
2. 市场研究 → 检索同类产品价格
3. 文案生成 → 生成标题、描述、营销文案
4. 定价建议 → 基于市场数据给出定价

### 心理陪伴 Agent

工作流程：
1. 情绪分析 → 识别用户情绪
2. 危机检测 → 检测自杀/自伤等风险
3. RAG 检索 → 获取相关话术
4. 回应生成 → 生成共情回应

### 求职匹配 Agent

工作流程：
1. 简历解析 → 提取个人信息、技能、经历
2. 岗位搜索 → 搜索匹配岗位
3. 岗位匹配 → 计算匹配分数
4. 求职信生成 → 生成个性化求职信

## 快速开始

### 1. 安装依赖

```bash
cd agents
pip install -r requirements.txt
```

### 2. 配置环境变量

```bash
cp .env.example .env
# 编辑 .env 文件，配置 API Key
```

### 3. 运行测试

```bash
python run.py test
```

### 4. 启动服务

```bash
python run.py api
```

### 5. 访问 API 文档

打开浏览器访问: http://localhost:8000/docs

## 环境变量

| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| LLM_PROVIDER | LLM 提供商 | qwen |
| QWEN_API_KEY | 通义千问 API Key | - |
| OPENAI_API_KEY | OpenAI API Key | - |
| VECTOR_STORE_MODE | 向量存储模式 | memory |
| MILVUS_HOST | Milvus 地址 | localhost |
| API_HOST | API 服务地址 | 0.0.0.0 |
| API_PORT | API 服务端口 | 8000 |

## 开发指南

### 添加新的 Prompt 模板

在 `shared/prompts.py` 中添加：

```python
class PromptType(Enum):
    MY_NEW_PROMPT = "my_new_prompt"

class PromptTemplates:
    MY_NEW_PROMPT = PromptTemplate(
        name="my_new_prompt",
        template="...",
        ...
    )
```

### 添加新的 Agent

1. 在 `runtime/` 下创建新目录
2. 实现 Agent 类，使用 LangGraph 构建工作流
3. 在 `coordinator/langgraph_coordinator.py` 中注册

## 文件清单

| 文件 | 说明 |
|------|------|
| `api/main.py` | FastAPI 服务入口 |
| `coordinator/langgraph_coordinator.py` | Agent 协调器 |
| `runtime/agricultural/agent.py` | 农产品 Agent |
| `runtime/comfort/agent.py` | 心理陪伴 Agent |
| `runtime/job_matching/agent.py` | 求职匹配 Agent |
| `shared/llm/base.py` | LLM 客户端 |
| `shared/vector_store.py` | 向量存储 |
| `shared/prompts.py` | Prompt 模板 |
| `shared/streaming.py` | 流式输出工具 |
| `run.py` | 启动脚本 |
| `test_structure.py` | 代码结构验证 |
| `test_system.py` | 系统测试 |

## 技术栈

- **框架**: LangGraph + LangChain
- **LLM**: 通义千问 / OpenAI / 智谱 AI
- **向量数据库**: Milvus
- **API**: FastAPI
- **异步**: asyncio

## 版本信息

- 版本: 1.0.0
- 创建日期: 2026-02-27
- Python 版本: 3.10+
