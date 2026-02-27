# HelpNet - Full System Integration Architecture

**Version**: 1.0
**Date**: 2026-02-27
**Status**: Development Phase

---

## 🏗️ System Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                         CLIENT LAYER                             │
│                                                                   │
│  ┌────────────┐  ┌────────────┐  ┌────────────┐  ┌──────────┐  │
│  │   WeChat   │  │  Uni-app   │  │  H5 Web    │  │  Mobile  │  │
│  │  Mini App  │  │ (Vue3/iOS) │  │   (H5)     │  │   App    │  │
│  │            │  │  (Vue3/And) │  │            │  │          │  │
│  └─────┬──────┘  └─────┬──────┘  └─────┬──────┘  └────┬─────┘  │
└────────┼───────────────┼───────────────┼───────────────┼────────┘
         │              │               │               │
         └──────────────┴───────────────┴───────────────┘
                               │
                    HTTPS/WSS (SSL/TLS)
                               │
┌─────────────────────────────────────────────────────────────────┐
│                      API GATEWAY (Nginx)                         │
│  - Load Balancing                                                │
│  - SSL Termination                                               │
│  - Rate Limiting                                                  │
│  - Request Routing                                                │
└────────────────────┬────────────────────────────────────────────┘
                     │
        ┌────────────┴────────────┐
        │                          │
┌───────┴────────┐       ┌────────┴────────┐
│  Go Backend    │       │  Python AI      │
│  (Port 8080)   │       │  Service        │
│                │       │  (Port 8001)    │
├───────────────┤       ├─────────────────┤
│ - User Auth   │       │ - Agricultural  │
│ - Business    │◄─────►│   Agent        │
│   Logic       │  HTTP  │ - Comfort       │
│ - Data        │       │   Agent         │
│   Persistence │       │ - Job Matching  │
│ - IM System   │       │   Agent         │
└───────┬───────┘       └────────┬────────┘
        │                        │
        └────────────┬───────────┘
                     │
┌────────────────────┴──────────────────────────────────────────┐
│                    DATA LAYER                                  │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐        │
│  │    MySQL     │  │    Redis     │  │    Milvus    │        │
│  │  (Port 3306) │  │  (Port 6379) │  │  (Port 19530)│        │
│  ├──────────────┤  ├──────────────┤  ├──────────────┤        │
│  │ - users      │  │ - cache      │  │ - vectors    │        │
│  │ - products   │  │ - sessions   │  │ - embeddings │        │
│  │ - orders     │  │ - queue      │  │ - RAG KBs    │        │
│  │ - chat_logs  │  │ - locks      │  │              │        │
│  │ - ai_results │  │              │  │              │        │
│  └──────────────┘  └──────────────┘  └──────────────┘        │
└─────────────────────────────────────────────────────────────────┘
                     │
┌────────────────────┴──────────────────────────────────────────┐
│                 EXTERNAL SERVICES                              │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐     │
│  │  Qwen    │  │  WeChat  │  │  Alipay  │  │   OSS    │     │
│  │   LLM    │  │   Pay    │  │         │  │  Storage │     │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘     │
└─────────────────────────────────────────────────────────────────┘
```

---

## 🔄 Data Flow: Agricultural Product Listing

### Step-by-Step Flow

```
1. USER UPLOADS PRODUCT PHOTO
   ├─> Frontend: Uni-app page
   ├─> Image uploaded to OSS
   └─> Returns image URL

2. USER RECORDS VOICE DESCRIPTION
   ├─> Frontend: Voice recording
   ├─> Audio uploaded to OSS
   ├─> ASR service transcribes to text
   └─> Returns text description

3. USER CLICKS "AI辅助生成"
   ├─> Frontend sends request to Go Backend:
   │   {
   │     "image_url": "...",
   │     "voice_text": "...",
   │     "location": "山东烟台"
   │   }
   └─> Go Backend validates request

4. GO BACKEND CALLS AI SERVICE
   ├─> HTTP POST to http://localhost:8001/api/v1/agricultural/create-listing/stream
   ├─> AI Service processes with LangGraph workflow:
   │   ├─> [Step 1] Image Analysis (Vision API)
   │   ├─> [Step 2] Market Research (RAG from Milvus)
   │   ├─> [Step 3] Copywriting Generation (LLM)
   │   ├─> [Step 4] Pricing Analysis (Rule + LLM)
   │   └─> [Step 5] Finalize Result
   └─> Returns SSE stream with progress

5. FRONTEND DISPLAYS REAL-TIME PROGRESS
   ├─> SSE Event 1: "正在分析农产品图片..."
   ├─> SSE Event 2: "识别到: 红富士苹果"
   ├─> SSE Event 3: "正在研究市场数据..."
   ├─> SSE Event 4: "找到 5 个同类商品"
   ├─> SSE Event 5: "正在生成营销文案..."
   ├─> SSE Event 6: "已生成标题: 山东烟台红富士苹果..."
   ├─> SSE Event 7: "正在分析定价..."
   ├─> SSE Event 8: "建议定价: 29.9元"
   └─> SSE Event 9: "处理完成！" + final_result

6. USER REVIEWS AND EDITS
   ├─> Frontend displays AI-generated content
   ├─> User can edit title, description, price
   └─> User confirms or regenerates

7. PRODUCT LISTING CREATED
   ├─> Frontend sends final data to Go Backend
   ├─> Go Backend saves to MySQL:
   │   - products table
   │   - ai_results table (for analytics)
   └─> Returns success response
```

---

## 🗄️ Database Schema Integration

### New Tables Required

**ai_results** - Store AI agent results for analytics
```sql
CREATE TABLE ai_results (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    user_id BIGINT NOT NULL,
    agent_type VARCHAR(50) NOT NULL,  -- 'agricultural', 'comfort', 'job_matching'
    request_data JSON NOT NULL,
    response_data JSON NOT NULL,
    token_usage JSON,
    execution_time_ms INT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_user_agent (user_id, agent_type),
    INDEX idx_created (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

**chat_messages** - Store AI chat history
```sql
CREATE TABLE chat_messages (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    conversation_id BIGINT NOT NULL,
    user_id BIGINT NOT NULL,
    role ENUM('user', 'assistant') NOT NULL,
    content TEXT NOT NULL,
    emotion_data JSON,  -- For comfort agent
    is_crisis BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_conversation (conversation_id, created_at),
    INDEX idx_user (user_id, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

---

## 📡 Service Communication

### Go → Python AI Service

**Request Format:**
```go
type AIListingRequest struct {
    UserID      int    `json:"user_id"`
    ImageURL    string `json:"image_url"`
    VoiceText   string `json:"voice_text"`
    Location    string `json:"location"`
}

type AIListingResponse struct {
    Code      int                    `json:"code"`
    Message   string                 `json:"message"`
    Data      *AgriculturalListing   `json:"data"`
    Timestamp string                 `json:"timestamp"`
}
```

**Go Implementation:**
```go
package ai

import (
    "bytes"
    "encoding/json"
    "net/http"
    "time"
)

const AI_SERVICE_URL = "http://localhost:8001"

type Client struct {
    HTTPClient *http.Client
    APIKey     string
}

func NewClient(apiKey string) *Client {
    return &Client{
        HTTPClient: &http.Client{Timeout: 30 * time.Second},
        APIKey:     apiKey,
    }
}

func (c *Client) CreateAgriculturalListing(req *AIListingRequest) (*AIListingResponse, error) {
    body, _ := json.Marshal(req)
    httpReq, _ := http.NewRequest("POST", AI_SERVICE_URL+"/api/v1/agricultural/create-listing", bytes.NewBuffer(body))
    httpReq.Header.Set("Content-Type", "application/json")
    httpReq.Header.Set("X-API-Key", c.APIKey)

    resp, err := c.HTTPClient.Do(httpReq)
    if err != nil {
        return nil, err
    }
    defer resp.Body.Close()

    var result AIListingResponse
    json.NewDecoder(resp.Body).Decode(&result)
    return &result, nil
}
```

---

## 🎨 Frontend Integration

### Uni-app Component Example

```vue
<template>
  <view class="ai-assistant">
    <!-- Progress Steps -->
    <view v-for="step in steps" :key="step.id" class="step">
      <uni-icons :type="step.status === 'completed' ? 'checkmarkempty' : 'spinner-cycle'" />
      <text>{{ step.content }}</text>
    </view>

    <!-- Final Result -->
    <view v-if="finalResult" class="result">
      <uni-forms>
        <uni-forms-item label="商品标题">
          <uni-easyinput v-model="finalResult.suggestions.title" />
        </uni-forms-item>
        <uni-forms-item label="商品描述">
          <uni-easyinput type="textarea" v-model="finalResult.suggestions.description" />
        </uni-forms-item>
        <uni-forms-item label="建议价格">
          <uni-easyinput type="number" v-model="finalResult.suggestions.price" />
        </uni-forms-item>
      </uni-forms>

      <!-- Marketing Copies -->
      <uni-card v-for="(copy, idx) in finalResult.suggestions.marketing_copies" :key="idx" :title="copy.platform">
        <text>{{ copy.content }}</text>
      </uni-card>

      <button @click="confirmListing">确认发布</button>
    </view>
  </view>
</template>

<script>
export default {
  data() {
    return {
      steps: [],
      finalResult: null
    }
  },
  methods: {
    async generateWithAI() {
      // Create SSE connection
      const eventSource = new EventSource('http://localhost:8001/api/v1/agricultural/create-listing/stream')

      eventSource.onmessage = (event) => {
        const data = JSON.parse(event.data)

        // Update step
        this.steps.push({
          id: data.step,
          content: data.content,
          status: data.is_final ? 'completed' : 'processing'
        })

        // Handle final result
        if (data.is_final && data.metadata.final_result) {
          this.finalResult = data.metadata.final_result
          eventSource.close()
        }

        // Handle error
        if (data.error) {
          uni.showToast({ title: 'AI处理失败', icon: 'error' })
          eventSource.close()
        }
      }
    },

    async confirmListing() {
      // Send to Go backend
      const res = await uni.request({
        url: 'http://localhost:8080/api/v1/products/create',
        method: 'POST',
        data: {
          user_id: getApp().globalData.userID,
          title: this.finalResult.suggestions.title,
          description: this.finalResult.suggestions.description,
          price: this.finalResult.suggestions.price,
          ai_generated: true
        }
      })

      if (res.data.code === 200) {
        uni.navigateTo({ url: '/pages/success' })
      }
    }
  }
}
</script>
```

---

## 🔒 Security Considerations

### Service-to-Service Authentication

```python
# Python AI Service - Middleware
@app.middleware("http")
async def verify_internal_request(request: Request, call_next):
    # Verify X-API-Key header
    api_key = request.headers.get("X-API-Key")
    if api_key != os.getenv("INTERNAL_API_KEY"):
        raise HTTPException(status_code=401)

    # Verify request source IP
    allowed_ips = os.getenv("ALLOWED_SOURCE_IPS", "").split(",")
    client_ip = request.client.host
    if client_ip not in allowed_ips:
        raise HTTPException(status_code=403)

    return await call_next(request)
```

### Rate Limiting

```python
from slowapi import Limiter

limiter = Limiter(key_func=get_remote_address)

@app.post("/api/v1/comfort/chat")
@limiter.limit("30/minute")  # 30 requests per minute per user
async def comfort_chat(request: Request):
    ...
```

---

## 📊 Monitoring & Logging

### Centralized Logging

All services log to centralized system (ELK/Loki):

```
Go Backend    ──┐
Python AI     ──┼──> Log Aggregation ─> Grafana
Frontend      ──┘
```

### Metrics to Track

| Service | Metrics |
|---------|---------|
| Go Backend | Request count, latency, error rate, DB query time |
| Python AI | Agent execution time, token usage, LLM API latency, RAG query time |
| Frontend | Page load time, API response time, SSE connection drops |

---

## 🚀 Deployment Architecture

### Development Environment

```
┌─────────────────────────────────────────┐
│         Docker Compose                   │
├─────────────────────────────────────────┤
│  - go-backend (Port 8080)               │
│  - python-ai (Port 8001)                │
│  - mysql (Port 3306)                    │
│  - redis (Port 6379)                    │
│  - milvus (Port 19530)                  │
│  - nginx (Port 80/443)                  │
└─────────────────────────────────────────┘
```

### Production Environment

```
┌─────────────────────────────────────────┐
│         Kubernetes Cluster               │
├─────────────────────────────────────────┤
│  ┌────────────┐  ┌────────────┐         │
│  │ Go Backend │  │ Python AI  │         │
│  │  (3 pods)  │  │  (2 pods)  │         │
│  └────────────┘  └────────────┘         │
│                                         │
│  External Services (Managed):           │
│  - RDS MySQL                            │
│  - Redis Cluster                        │
│  - Milvus Cloud                         │
│  - OSS Storage                          │
└─────────────────────────────────────────┘
```

---

## 📞 Team Coordination

### Current Status

| Team | Component | Status | Next Step |
|------|-----------|--------|-----------|
| 🗄️ DatabaseExpert | MySQL Schema | 🔄 In Progress | Add `ai_results` table |
| 🎨 FrontendDeveloper | Uni-app Pages | 🔄 In Progress | Connect to AI SSE endpoints |
| ⚙️ BackendDeveloper | Go API | 🔄 In Progress | Integrate AI service calls |
| 🤖 AIEngineer | Python AI Service | ✅ Ready | Assist with integration |
| 🛡️ QASecurityEngineer | Testing | ⏸️ Waiting | Ready when components complete |

### Integration Checklist

- [ ] DatabaseExpert: Create `ai_results` and `chat_messages` tables
- [ ] BackendDeveloper: Implement AI service client in Go
- [ ] FrontendDeveloper: Implement SSE listeners in Uni-app
- [ ] AIEngineer: Provide API documentation and examples
- [ ] All: End-to-end integration testing
- [ ] All: Performance testing and optimization

---

**让我们携手构建一个有温度的互助平台！** ❤️

*Architecture Version: 1.0 | Last Updated: 2026-02-27*
