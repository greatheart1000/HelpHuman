# Quick Integration Guide for Team Members

**For**: BackendDeveloper, FrontendDeveloper, DatabaseExpert
**From**: AIEngineer
**Date**: 2026-02-27

---

## 🚀 AI Service is Ready!

The AI Agent system is **100% complete** and ready for integration. Here's what you need to know:

---

## 📁 Where is the AI Service?

**Location**: `backend/python/ai_service/`

**Key Files**:
- `main.py` - FastAPI service (port 8001)
- `requirements.txt` - Python dependencies
- `README.md` - Full integration guide

**Core System**: `agents/`
- All AI agents and workflows
- RAG knowledge bases
- LangGraph orchestration

---

## 🔗 For BackendDeveloper (Go)

### 1. Add AI Service Client

Create `backend/go/pkg/ai/client.go`:

```go
package ai

import (
    "bytes"
    "encoding/json"
    "net/http"
    "time"
)

const (
    AI_SERVICE_URL = "http://localhost:8001"
)

type Client struct {
    HTTPClient *http.Client
    APIKey     string
}

type AIListingRequest struct {
    UserID      int    `json:"user_id"`
    ImageURL    string `json:"image_url"`
    VoiceText   string `json:"voice_text"`
    Location    string `json:"location"`
}

type AIListingResponse struct {
    Code      int             `json:"code"`
    Message   string          `json:"message"`
    Data      *ListingData    `json:"data"`
    Timestamp string          `json:"timestamp"`
}

func NewClient(apiKey string) *Client {
    return &Client{
        HTTPClient: &http.Client{Timeout: 30 * time.Second},
        APIKey:     apiKey,
    }
}

func (c *Client) CreateListing(req *AIListingRequest) (*AIListingResponse, error) {
    body, _ := json.Marshal(req)
    httpReq, _ := http.NewRequest(
        "POST",
        AI_SERVICE_URL + "/api/v1/agricultural/create-listing",
        bytes.NewBuffer(body),
    )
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

### 2. Use in Product Handler

```go
// In handlers/product.go
func (h *ProductHandler) CreateProductWithAI(c *gin.Context) {
    var req struct {
        ImageURL  string `json:"image_url"`
        VoiceText string `json:"voice_text"`
        Location  string `json:"location"`
    }
    c.BindJSON(&req)

    // Call AI service
    aiClient := ai.NewClient(os.Getenv("AI_SERVICE_API_KEY"))
    aiResult, err := aiClient.CreateListing(&ai.AIListingRequest{
        UserID:    c.GetInt("user_id"),
        ImageURL:  req.ImageURL,
        VoiceText: req.VoiceText,
        Location:  req.Location,
    })

    if err != nil {
        c.JSON(500, gin.H{"error": err.Error()})
        return
    }

    // Save to database
    product := &models.Product{
        UserID:      c.GetInt("user_id"),
        Title:       aiResult.Data.Suggestions.Title,
        Description: aiResult.Data.Suggestions.Description,
        Price:       aiResult.Data.Suggestions.Price,
        AIGenerated: true,
    }

    h.service.Create(product)
    c.JSON(200, product)
}
```

---

## 🎨 For FrontendDeveloper (Uni-app)

### 1. Connect to SSE Streaming

Create `frontend/src/api/ai.js`:

```javascript
export const aiAPI = {
  // Generate product listing with streaming
  async generateListing(params, onProgress, onComplete, onError) {
    const eventSource = new EventSource(
      'http://localhost:8001/api/v1/agricultural/create-listing/stream',
      {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          user_id: getApp().globalData.userId,
          image_url: params.imageUrl,
          voice_text: params.voiceText,
          location: params.location
        })
      }
    )

    eventSource.onmessage = (event) => {
      const data = JSON.parse(event.data)

      if (data.error) {
        onError(data.error)
        eventSource.close()
        return
      }

      // Update progress
      onProgress({
        step: data.step,
        content: data.content,
        metadata: data.metadata
      })

      // Final result
      if (data.is_final && data.metadata.final_result) {
        onComplete(data.metadata.final_result)
        eventSource.close()
      }
    }

    eventSource.onerror = (error) => {
      onError('Connection error')
      eventSource.close()
    }

    return eventSource
  }
}
```

### 2. Use in Sell Page

In `frontend/src/pages/sell/index.vue`:

```vue
<template>
  <view class="sell-page">
    <!-- Upload Section -->
    <button @click="uploadImage">上传农产品图片</button>
    <button @click="recordVoice">录制语音描述</button>

    <!-- AI Generation -->
    <button @click="generateWithAI" :disabled="generating">
      {{ generating ? 'AI正在生成...' : 'AI辅助生成' }}
    </button>

    <!-- Progress Steps -->
    <view v-for="step in steps" :key="step.id" class="step-item">
      <uni-icons :type="step.status === 'completed' ? 'checkmarkempty' : 'spinner-cycle'" />
      <text>{{ step.content }}</text>
    </view>

    <!-- Result Form -->
    <view v-if="result" class="result-form">
      <uni-forms>
        <uni-forms-item label="商品标题">
          <uni-easyinput v-model="result.suggestions.title" />
        </uni-forms-item>
        <uni-forms-item label="商品描述">
          <uni-easyinput type="textarea" v-model="result.suggestions.description" />
        </uni-forms-item>
        <uni-forms-item label="建议价格">
          <uni-easyinput type="number" v-model="result.suggestions.price" />
        </uni-forms-item>
      </uni-forms>

      <!-- Marketing Copies -->
      <uni-card
        v-for="(copy, idx) in result.suggestions.marketing_copies"
        :key="idx"
        :title="copy.platform + '文案'"
      >
        <text>{{ copy.content }}</text>
        <button slot="actions" @click="copyToClipboard(copy.content)">复制</button>
      </uni-card>

      <button @click="confirmListing">确认发布</button>
    </view>
  </view>
</template>

<script>
import { aiAPI } from '@/api/ai.js'

export default {
  data() {
    return {
      imageUrl: '',
      voiceText: '',
      location: '',
      generating: false,
      steps: [],
      result: null
    }
  },
  methods: {
    async generateWithAI() {
      this.generating = true
      this.steps = []
      this.result = null

      await aiAPI.generateListing(
        {
          imageUrl: this.imageUrl,
          voiceText: this.voiceText,
          location: this.location
        },
        // onProgress
        (data) => {
          this.steps.push({
            id: data.step,
            content: data.content,
            status: 'processing'
          })
        },
        // onComplete
        (finalResult) => {
          this.result = finalResult
          this.generating = false

          // Mark last step as completed
          if (this.steps.length > 0) {
            this.steps[this.steps.length - 1].status = 'completed'
          }
        },
        // onError
        (error) => {
          console.error('AI error:', error)
          this.generating = false
          uni.showToast({ title: 'AI处理失败', icon: 'error' })
        }
      )
    },

    async confirmListing() {
      const res = await uni.request({
        url: 'http://localhost:8080/api/v1/products/create',
        method: 'POST',
        data: {
          user_id: getApp().globalData.userId,
          title: this.result.suggestions.title,
          description: this.result.suggestions.description,
          price: this.result.suggestions.price,
          ai_generated: true
        }
      })

      if (res.data.code === 200) {
        uni.showToast({ title: '发布成功', icon: 'success' })
        setTimeout(() => {
          uni.navigateBack()
        }, 1500)
      }
    }
  }
}
</script>
```

---

## 🗄️ For DatabaseExpert

### 1. Add AI Tables to Migration Script

Add to `backend/sql/migrations/001_init_schema.sql`:

```sql
-- AI Agent Results Storage
CREATE TABLE ai_results (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    user_id BIGINT NOT NULL,
    agent_type ENUM('agricultural', 'comfort', 'job_matching') NOT NULL,
    request_data JSON NOT NULL,
    response_data JSON NOT NULL,
    token_usage JSON,
    execution_time_ms INT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    INDEX idx_user_agent (user_id, agent_type),
    INDEX idx_created (created_at),
    INDEX idx_agent_type (agent_type)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='AI Agent执行结果';

-- Chat Messages (for Comfort Agent)
CREATE TABLE chat_messages (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    conversation_id BIGINT NOT NULL,
    user_id BIGINT NOT NULL,
    role ENUM('user', 'assistant') NOT NULL,
    content TEXT NOT NULL,
    emotion_data JSON,
    is_crisis BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    INDEX idx_conversation (conversation_id, created_at),
    INDEX idx_user (user_id, created_at),
    INDEX idx_crisis (is_crisis, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='AI聊天消息记录';

-- Conversations (for Comfort Agent)
CREATE TABLE conversations (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    user_id BIGINT NOT NULL,
    is_anonymous BOOLEAN DEFAULT TRUE,
    status ENUM('active', 'closed', 'escalated') DEFAULT 'active',
    assigned_volunteer_id BIGINT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    INDEX idx_user (user_id, status),
    INDEX idx_volunteer (assigned_volunteer_id, status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='心理陪伴对话';
```

### 2. Execute Migration

```bash
cd backend/sql/migrations
mysql -u root -p helpnet < 001_init_schema.sql
```

---

## 🧪 Testing the Integration

### 1. Start AI Service

```bash
cd backend/python/ai_service
pip install -r requirements.txt
python main.py
```

### 2. Test Health Endpoint

```bash
curl http://localhost:8001/health
```

Expected response:
```json
{
  "status": "ok",
  "service": "HelpNet AI Service",
  "agents": {
    "agricultural": {"initialized": true},
    "comfort": {"initialized": true},
    "job_matching": {"initialized": true}
  }
}
```

### 3. Test Agricultural Agent

```bash
curl -X POST http://localhost:8001/api/v1/agricultural/create-listing \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": 1,
    "image_url": "https://example.com/apple.jpg",
    "voice_text": "自家种的烟台苹果，很甜",
    "location": "山东烟台"
  }'
```

---

## 📞 Need Help?

I'm available to help with:
- Debugging integration issues
- Optimizing API calls
- Adjusting prompt templates
- Adding new features

Just message me! 🤖

---

**AIEngineer** - *Building intelligence with warmth* ❤️
