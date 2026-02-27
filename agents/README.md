# 帮助网 - Agent Teams 完整架构

**版本**: 1.0
**创建日期**: 2026-02-27

---

## 🤖 架构概览

```
HelpNet/agents/
│
├── development/              # 开发时 Agent Teams (辅助开发)
│   ├── orchestrator/         # 主控 Agent
│   ├── product_manager/      # 产品经理 Agent
│   ├── architect/            # 架构师 Agent
│   ├── frontend_dev/         # 前端开发 Agent
│   ├── backend_dev/          # 后端开发 Agent
│   ├── ai_dev/               # AI开发 Agent
│   ├── database_expert/      # 数据库专家 Agent
│   └── qa_agent/             # 测试 Agent
│
├── runtime/                  # 运行时 Agent Teams (服务用户)
│   ├── copywriter/           # 文案生成 Agent
│   ├── comfort/              # 心理陪伴 Agent
│   ├── resume_optimizer/     # 简历优化 Agent
│   ├── matchmaker/           # 智能匹配 Agent
│   ├── moderator/            # 风控审核 Agent
│   └── customer_service/     # 客服助手 Agent
│
├── shared/                   # 共享模块
│   ├── llm/                  # LLM 接口封装
│   ├── prompts/              # Prompt 模板
│   ├── tools/                # Agent 工具集
│   └── memory/               # 记忆管理
│
└── coordinator/              # Agent 编排层
    ├── langgraph_coordinator.py
    └── agent_router.py
```

---

## 📋 Agent 清单

### 开发时 Agents (8个)

| Agent | 职责 | 主要工具 |
|-------|------|---------|
| **Orchestrator** | 主控协调，任务分配 | LangGraph, 任务规划 |
| **Product Manager** | 需求分析，用户故事 | PRD读取，文档生成 |
| **Architect** | 架构设计，API定义 | 架构图，接口设计 |
| **Frontend Dev** | Vue/Uni-app开发 | 代码生成，组件库 |
| **Backend Dev** | Go业务逻辑开发 | GORM, Gin框架 |
| **AI Developer** | Python/Agent开发 | LangChain, FastAPI |
| **Database Expert** | SQL优化，索引设计 | 慢查询分析 |
| **QA Agent** | 测试用例，自动化测试 | Pytest, Jest |

### 运行时 Agents (6个)

| Agent | 功能 | 技术栈 |
|-------|------|--------|
| **Copywriter** | 农产品文案生成 | GPT-4V + Qwen |
| **Comfort** | 心理陪伴对话 | Qwen + 情绪分析 |
| **Resume Optimizer** | 简历优化 | Qwen + 规则引擎 |
| **Matchmaker** | 智能匹配 | Milvus + 规则 |
| **Moderator** | 内容审核 | Qwen + 敏感词库 |
| **Customer Service** | 智能客服 | RAG + FAQ |

---

## 🚀 快速开始

### 1. 安装依赖

```bash
cd agents
pip install -r requirements.txt
```

### 2. 配置环境变量

```bash
cp .env.example .env
# 编辑 .env 填入 API Keys
```

### 3. 使用开发 Agent Teams

```python
from coordinator.dev_coordinator import DevTeamCoordinator

# 初始化开发团队
team = DevTeamCoordinator()

# 执行任务
result = team.run(
    task="添加农产品视频上传功能",
    context={
        "backend_path": "../backend/go",
        "frontend_path": "../frontend"
    }
)

print(result)
```

### 4. 使用运行时 Agents

```python
from runtime.copywriter.agent import CopywriterAgent

# 初始化文案生成 Agent
agent = CopywriterAgent()

# 生成文案
result = await agent.generate(
    image_url="https://example.com/apple.jpg",
    voice_desc="自家种的烟台苹果，很甜"
)

print(result)
# {
#   "title": "山东烟台红富士苹果",
#   "description": "...",
#   "marketing_copies": [...]
# }
```

---

## 📖 详细文档

- [开发 Agent Teams 文档](./development/README.md)
- [运行时 Agents 文档](./runtime/README.md)
- [共享模块文档](./shared/README.md)
- [编排层文档](./coordinator/README.md)

---

**开始构建你的 AI 团队吧！** 🤖
