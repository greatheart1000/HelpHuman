# HelpNet AI Service - Backend Integration Guide

**Purpose**: 为 Go 后端和 Uni-app 前端提供 AI Agent 能力接口

---

## 🚀 Quick Start

### 1. Install Dependencies

```bash
cd backend/python/ai_service
pip install -r requirements.txt
```

### 2. Configure Environment

Create `.env` file:

```bash
# LLM Configuration
QWEN_API_KEY=your_qwen_api_key
QWEN_MODEL=qwen-turbo

# Vector Database
MILVUS_HOST=localhost
MILVUS_PORT=19530

# Service Configuration
API_HOST=0.0.0.0
API_PORT=8001
LOG_LEVEL=INFO
```

### 3. Start Service

```bash
python main.py
```

Service will be available at `http://localhost:8001`

API Documentation: `http://localhost:8001/docs`

---

## 📡 API Endpoints

### Agricultural Assistant

**Create Product Listing**
```http
POST /api/v1/agricultural/create-listing
Content-Type: application/json

{
  "user_id": 123,
  "image_url": "https://cdn.helpnet.com/products/apple.jpg",
  "voice_text": "自家种的烟台苹果，很甜",
  "location": "山东烟台",
  "product_category": "水果"
}
```

**Response:**
```json
{
  "code": 200,
  "message": "AI生成成功",
  "data": {
    "product_info": {
      "type": "红富士苹果",
      "variety": "红富士",
      "grade": "一级"
    },
    "suggestions": {
      "title": "山东烟台红富士苹果 产地直供",
      "description": "来自烟台自家果园...",
      "price": 29.9,
      "marketing_copies": [...]
    }
  },
  "timestamp": "2026-02-27T14:00:00"
}
```

**Streaming Version:**
```http
POST /api/v1/agricultural/create-listing/stream
```

Returns Server-Sent Events (SSE) with real-time progress.

### Psychological Companion

**Chat**
```http
POST /api/v1/comfort/chat
Content-Type: application/json

{
  "user_id": 123,
  "message": "我最近工作压力很大",
  "chat_history": [
    {"role": "user", "content": "你好"},
    {"role": "assistant", "content": "你好，有什么我可以帮你的吗？"}
  ],
  "is_anonymous": true
}
```

**Response:**
```json
{
  "code": 200,
  "message": "success",
  "data": {
    "reply": "我能理解你现在的感受...",
    "emotion": {
      "primary_emotion": "anxiety",
      "intensity": 0.7
    },
    "follow_up_suggestions": ["想多聊聊吗？"],
    "need_human_intervention": false
  }
}
```

### Job Matching

**Match Jobs**
```http
POST /api/v1/jobs/match
Content-Type: application/json

{
  "user_id": 123,
  "resume_text": "张三，Java开发工程师，3年经验...",
  "preferred_locations": ["北京", "上海"],
  "preferred_salary": "10k-15k",
  "preferred_industries": ["互联网", "制造业"]
}
```

---

## 🔗 Integration with Go Backend

### Option 1: HTTP REST API

Go backend calls Python AI service via HTTP:

```go
// Go backend example
func CreateAgriculturalListing(userID int, imageURL, voiceText, location string) (*AIListingResponse, error) {
    payload := map[string]interface{}{
        "user_id": userID,
        "image_url": imageURL,
        "voice_text": voiceText,
        "location": location,
    }

    resp, err := http.Post(
        "http://localhost:8001/api/v1/agricultural/create-listing",
        "application/json",
        bytes.NewBuffer(json.Marshal(payload)),
    )

    if err != nil {
        return nil, err
    }
    defer resp.Body.Close()

    var result AIListingResponse
    json.NewDecoder(resp.Body).Decode(&result)
    return &result, nil
}
```

### Option 2: gRPC (Future)

For better performance, implement gRPC interface:

1. Define `.proto` file
2. Generate Go and Python stubs
3. Implement bidirectional streaming

---

## 🔗 Integration with Uni-app Frontend

### SSE Streaming (Recommended)

For real-time progress updates:

```javascript
// Uni-app frontend example
async function createAgriculturalListing(imageURL, voiceText, location) {
  uni.request({
    url: 'http://localhost:8001/api/v1/agricultural/create-listing/stream',
    method: 'POST',
    data: {
      user_id: getApp().globalData.userID,
      image_url: imageURL,
      voice_text: voiceText,
      location: location
    },
    responseType: 'text',
    success: (res) => {
      // Parse SSE stream
      const lines = res.data.split('\n');
      lines.forEach(line => {
        if (line.startsWith('data: ')) {
          const data = JSON.parse(line.substring(6));
          console.log('Step:', data.step, 'Content:', data.content);

          if (data.is_final) {
            // 处理最终结果
            this.saveListing(data.metadata.final_result);
          }
        }
      });
    }
  });
}
```

### Regular HTTP Request

```javascript
// Simple HTTP request
async function chatWithAI(message) {
  const res = await uni.request({
    url: 'http://localhost:8001/api/v1/comfort/chat',
    method: 'POST',
    data: {
      user_id: getApp().globalData.userID,
      message: message,
      chat_history: this.chatHistory
    }
  });

  const data = res.data.data;
  this.chatHistory.push({
    role: 'assistant',
    content: data.reply
  });

  return data;
}
```

---

## 📊 Data Flow

```
┌─────────────┐
│  Uni-app    │
│  Frontend   │
└──────┬──────┘
       │ HTTPS/SSE
       ▼
┌─────────────────────────────────────────────────────┐
│            Go Backend (Port 8080)                   │
│  - User authentication                              │
│  - Business logic                                   │
│  - Data persistence                                 │
└──────┬──────────────────────────────────────────────┘
       │ HTTP (Internal)
       ▼
┌─────────────────────────────────────────────────────┐
│       Python AI Service (Port 8001)                 │
│  - Agricultural Agent                               │
│  - Psychological Agent                              │
│  - Job Matching Agent                               │
│  - RAG Knowledge Base                               │
└──────┬──────────────────────────────────────────────┘
       │
       ▼
┌─────────────────────────────────────────────────────┐
│         External Services                           │
│  - Qwen LLM API                                     │
│  - Milvus Vector DB                                 │
│  - Vision/ASR APIs                                  │
└─────────────────────────────────────────────────────┘
```

---

## 🔧 Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `QWEN_API_KEY` | 通义千问 API Key | Required |
| `QWEN_MODEL` | 模型名称 | qwen-turbo |
| `MILVUS_HOST` | Milvus 主机 | localhost |
| `MILVUS_PORT` | Milvus 端口 | 19530 |
| `API_HOST` | 服务主机 | 0.0.0.0 |
| `API_PORT` | 服务端口 | 8001 |
| `LOG_LEVEL` | 日志级别 | INFO |

### Docker Deployment

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["python", "main.py"]

EXPOSE 8001
```

Build and run:
```bash
docker build -t helpnet-ai-service .
docker run -p 8001:8001 --env-file .env helpnet-ai-service
```

---

## 📈 Monitoring

### Health Check

```bash
curl http://localhost:8001/health
```

### Metrics

The service exposes the following metrics:

- Request latency
- Agent execution time
- Token usage
- Error rates
- Queue depth (batch processing)

### Logging

Logs are written to stdout in JSON format:

```json
{
  "timestamp": "2026-02-27T14:00:00Z",
  "level": "INFO",
  "message": "Creating agricultural listing for user 123",
  "context": {
    "user_id": 123,
    "agent": "agricultural"
  }
}
```

---

## 🐛 Troubleshooting

### Service won't start

```bash
# Check if port 8001 is available
netstat -tulpn | grep 8001

# Check dependencies
pip list | grep -E "langgraph|fastapi|qwen"
```

### Agent errors

```bash
# Check LLM API key
echo $QWEN_API_KEY

# Test LLM connection
python -c "from dashscope import Generation; print(Generation.call(...))"

# Check Milvus connection
curl http://localhost:19530/healthz
```

### SSE not working

- Ensure no proxy is buffering the response
- Check CORS settings
- Verify client supports EventSource

---

## 🔒 Security

### Authentication

For internal service-to-service communication, use API keys or mTLS:

```python
# Middleware for API key validation
@app.middleware("http")
async def verify_api_key(request: Request, call_next):
    api_key = request.headers.get("X-API-Key")
    if api_key != os.getenv("INTERNAL_API_KEY"):
        raise HTTPException(status_code=401, detail="Invalid API key")
    return await call_next(request)
```

### Rate Limiting

```python
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter

@app.post("/api/v1/comfort/chat")
@limiter.limit("30/minute")
async def comfort_chat(...):
    ...
```

---

## 📞 Support

For integration issues or questions:
- Backend Team Lead: @BackendDeveloper
- Frontend Team Lead: @FrontendDeveloper
- AI Engineer: @AIEngineer

---

**Let's build technology that connects with warmth!** ❤️
