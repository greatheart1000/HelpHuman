# HelpNet AI Agent System - Architecture

## System Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                         CLIENT LAYER                             │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐         │
│  │ WeChat   │  │  Uni-app │  │   Web    │  │  Mobile  │         │
│  │ Mini App │  │  (Vue3)  │  │  (H5)    │  │   App    │         │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘  └────┬─────┘         │
└───────┼────────────┼────────────┼────────────┼──────────────────┘
        │            │            │            │
        └────────────┴────────────┴────────────┘
                            │
                    HTTPS/WSS (SSE)
                            │
┌─────────────────────────────────────────────────────────────────┐
│                      API GATEWAY (FastAPI)                       │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │  REST Endpoints                                          │   │
│  │  - POST /api/v1/agricultural/listing                     │   │
│  │  - POST /api/v1/comfort/chat                             │   │
│  │  - POST /api/v1/jobs/match                               │   │
│  │  - POST /api/v1/asr/transcribe                           │   │
│  └──────────────────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │  SSE Streaming Endpoints                                 │   │
│  │  - POST /api/v1/agricultural/listing/stream              │   │
│  │  - POST /api/v1/comfort/chat/stream                      │   │
│  └──────────────────────────────────────────────────────────┘   │
└──────────────────────────────────────┬───────────────────────────┘
                                       │
┌──────────────────────────────────────┴───────────────────────────┐
│              LANGRAPH COORDINATOR (Orchestration Layer)          │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │  Agent Router                                            │   │
│  │  - Route requests to appropriate agent                   │   │
│  │  - Validate parameters                                   │   │
│  │  - Handle errors & fallbacks                             │   │
│  └──────────────────────────────────────────────────────────┘   │
└───────────────────┬──────────────────────┬───────────────────────┘
                    │                      │
        ┌───────────┴───────┐ ┌──────────┴──────────┐
        │                  │ │                    │
┌───────┴────────┐ ┌───────┴────────┐ ┌────────┴─────────┐
│  AGRICULTURAL  │ │    COMFORT      │ │   JOB MATCHING   │
│     AGENT      │ │     AGENT       │ │      AGENT       │
├────────────────┤ ├─────────────────┤ ├──────────────────┤
│ LangGraph WF:  │ │  LangGraph WF:  │ │  LangGraph WF:   │
│ 1. Image       │ │  1. Emotion     │ │  1. Resume Parse │
│    Analysis    │ │     Analysis    │ │  2. Job Search   │
│ 2. Market      │ │  2. Crisis      │ │  3. Job Match    │
│    Research    │ │     Detection   │ │  4. Cover Letter │
│ 3. Copywriting │ │  3. RAG         │ │  5. Finalize     │
│ 4. Pricing     │ │  4. Response    │ │                  │
│ 5. Finalize    │ │  5. Crisis Hdl  │ │                  │
└───────┬────────┘ └────────┬────────┘ └────────┬─────────┘
        │                   │                    │
        └───────────────────┴────────────────────┘
                            │
┌─────────────────────────────────────────────────────────────────┐
│                    SHARED INFRASTRUCTURE                         │
│  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────┐ │
│  │  LLM CLIENT      │  │  VECTOR STORE    │  │  PROMPT MGR  │ │
│  │  - Qwen          │  │  - Milvus        │  │  - Templates │ │
│  │  - OpenAI        │  │  - RAG KBs       │  │  - Formatting│ │
│  │  - Zhipu AI      │  │  - Embeddings    │  │              │ │
│  └──────────────────┘  └──────────────────┘  └──────────────┘ │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │  STREAMING UTILITIES                                     │   │
│  │  - SSE Generator                                         │   │
│  │  - Token Counter                                         │   │
│  │  - Response Builder                                      │   │
│  └──────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
                            │
┌─────────────────────────────────────────────────────────────────┐
│                     EXTERNAL SERVICES                            │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐       │
│  │  Qwen    │  │  Milvus  │  │   ASR    │  │  Vision  │       │
│  │   API    │  │   DB     │  │  Service │  │   API    │       │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘       │
└─────────────────────────────────────────────────────────────────┘
```

## Agent Workflow Details

### Agricultural Agent Flow

```
INPUT: image_url + user_description + location
  │
  ├─> [STEP 1] Image Analysis
  │   └─> Vision Model: Product type, variety, grade, features
  │
  ├─> [STEP 2] Market Research (RAG)
  │   └─> Vector Search: Similar products, price range
  │
  ├─> [STEP 3] Copywriting Generation
  │   ├─> Product title
  │   ├─> Detailed description
  │   └─> 3 Marketing copies (WeChat/Xiaohongshu/Video)
  │
  ├─> [STEP 4] Pricing Suggestion
  │   ├─> Market analysis
  │   ├─> 3-tier pricing (low/medium/high)
  │   └─> Recommended price with reasoning
  │
  └─> [STEP 5] Finalize
      └─> Integrated result for product listing

OUTPUT: Complete product listing with AI-generated content
```

### Comfort Agent Flow

```
INPUT: user_message + chat_history + user_profile
  │
  ├─> [STEP 1] Emotion Analysis
  │   └─> Sentiment: Primary emotion, intensity, keywords
  │
  ├─> [CONDITION] Is negative emotion detected?
  │   │
  │   ├─> YES ─> [STEP 2A] Crisis Detection
  │   │   ├─> Keyword scanning (suicide, self-harm, etc.)
  │   │   └─> LLM deep analysis
  │   │
  │   ├─> [CONDITION] Is crisis high severity?
  │   │   │
  │   │   ├─> YES ─> [STEP 3A] Crisis Handling
  │   │   │   ├─> Safe response generation
  │   │   │   ├─> Helpline information
  │   │   │   ├─> Admin alert notification
  │   │   │   └─> Volunteer matching trigger
  │   │   │
  │   │   └─> NO ─> Continue to normal flow
  │   │
  │   └─> NO ─> [STEP 2B] Skip crisis detection
  │
  ├─> [STEP 3B] RAG Retrieval
  │   └─> Context-appropriate response scripts
  │
  ├─> [STEP 4] Response Generation
  │   ├─> Empathetic response
  │   ├─> Follow-up suggestions
  │   └─> Warm closing
  │
  └─> OUTPUT

OUTPUT: Empathetic response + emotion analysis + crisis alert (if needed)
```

### Job Matching Agent Flow

```
INPUT: resume_content + job_preferences
  │
  ├─> [STEP 1] Resume Parsing
  │   ├─> Personal info extraction
  │   ├─> Work experience parsing
  │   ├─> Skills identification
  │   ├─> Education background
  │   └─> Job preferences
  │
  ├─> [STEP 2] Job Search
  │   ├─> Vector search in job database
  │   ├─> Filter by location/salary/industry
  │   └─> Return candidate jobs
  │
  ├─> [STEP 3] Job Matching (for each candidate)
  │   ├─> Skills compatibility score
  │   ├─> Experience relevance score
  │   ├─> Salary expectation match
  │   ├─> Location match
  │   └─> Overall match score (weighted)
  │
  ├─> [STEP 4] Cover Letter Generation
  │   ├─> For top 3 matches
  │   ├─> Personalized cover letter
  │   ├─> Chat message template
  │   └─> Application tips
  │
  └─> [STEP 5] Finalize
      ├─> Sort by match score
      ├─> Filter by recommendation level
      └─> Format output

OUTPUT: Ranked job recommendations with cover letters
```

## Data Flow Example: Agricultural Product Listing

```
USER (Farmer)
  │
  ├─> Uploads photo of apples
  ├─> Records voice: "自家种的烟台苹果，很甜"
  └─> Selects location: 山东烟台
        │
        ▼
┌────────────────────────────────────────────────────────────┐
│  API Request: POST /api/v1/agricultural/listing/stream     │
│  {                                                          │
│    "image_url": "https://cdn.helpnet.com/apple.jpg",       │
│    "user_description": "自家种的烟台苹果，很甜",            │
│    "location": "山东烟台"                                   │
│  }                                                          │
└────────────────────────────────────────────────────────────┘
        │
        ▼ (SSE Stream)
┌────────────────────────────────────────────────────────────┐
│  data: {"content": "正在分析农产品图片...", "step": 1}      │
│  data: {"content": "识别到: 红富士苹果", "step": 1,         │
│         "result": {"type": "红富士", "grade": "一级"}}      │
│  data: {"content": "正在研究市场数据...", "step": 2}        │
│  data: {"content": "找到 5 个同类商品", "step": 2}          │
│  data: {"content": "正在生成营销文案...", "step": 3}        │
│  data: {"content": "已生成标题: 山东烟台红富士苹果...",      │
│         "step": 3}                                          │
│  data: {"content": "正在分析定价...", "step": 4}            │
│  data: {"content": "建议定价: 29.9元", "step": 4}           │
│  data: {"content": "处理完成！", "step": 5, "is_final":true,│
│         "final_result": {...}}                              │
└────────────────────────────────────────────────────────────┘
        │
        ▼
FRONTEND displays real-time updates to farmer
        │
        ▼
FARMER reviews and confirms
        │
        ▼
PRODUCT LISTING created with AI-generated content
```

## Technology Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| **Workflow** | LangGraph | Stateful agent orchestration |
| **LLM** | Qwen/OpenAI/Zhipu | Language model interface |
| **RAG** | Milvus | Vector similarity search |
| **API** | FastAPI | REST + SSE streaming |
| **Async** | asyncio | Concurrent processing |
| **Vision** | GPT-4V/Qwen-VL | Image understanding |
| **ASR** | 阿里云/腾讯云 | Speech-to-text |

## Key Design Decisions

1. **LangGraph over LangChain**
   - Stateful workflows with checkpoints
   - Visual debugging capabilities
   - Better error handling

2. **Milvus over Faiss**
   - Scalable for production
   - Built-in filtering capabilities
   - Easier integration

3. **SSE over WebSocket**
   - Simpler implementation
   - Better for one-way streaming
   - Native browser support

4. **Multi-LLM Support**
   - Cost optimization (cheaper models for simple tasks)
   - Redundancy (fallback if one provider fails)
   - Flexibility (switch providers as needed)

---

**Architecture Version**: 1.0
**Last Updated**: 2026-02-27
**Maintainer**: AI Engineer Agent
