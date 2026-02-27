# 技术架构设计文档

**文档版本**: 1.0
**创建日期**: 2026-02-27
**技术负责人**: [待定]

---

## 1. 总体架构

### 1.1 架构图

```
┌─────────────────────────────────────────────────────────────┐
│                         客户端层                              │
├──────────────┬──────────────┬──────────────┬────────────────┤
│  微信小程序   │    H5 Web    │   iOS App    │  Android App   │
│   (Uni-app)  │   (Uni-app)  │   (Uni-app)  │   (Uni-app)   │
└──────────────┴──────────────┴──────────────┴────────────────┘
                              ↓ HTTPS/WebSocket
┌─────────────────────────────────────────────────────────────┐
│                         API网关层                            │
│                     (Nginx + Kong)                          │
│           负载均衡 · 限流 · 鉴权 · 日志                       │
└──────────────┬──────────────┬──────────────┬────────────────┘
               ↓              ↓              ↓
┌──────────────────────────────────────────────────────────────┐
│                        业务服务层                             │
├──────────────────┬──────────────────┬───────────────────────┤
│   用户服务        │    交易服务       │      内容服务         │
│  (Go/Gin)        │   (Go/Gin)       │     (Go/Gin)         │
│ - 注册登录       │ - 订单管理        │ - 农产品管理         │
│ - 实名认证       │ - 支付对接        │ - 岗位管理           │
│ - 权限管理       │ - 担保交易        │ - 求助管理           │
│ - 信用分         │ - 退款售后        │ - 审核/AI预审        │
├──────────────────┴──────────────────┴───────────────────────┤
│                    IM 消息服务 (Go)                          │
│              - 单聊/群聊 - 消息推送 - 历史记录                │
└──────────────────────────────────────────────────────────────┘
               ↓                              ↓
┌──────────────────────────┐    ┌──────────────────────────┐
│    AI服务层 (Python)      │    │      基础设施层           │
├─────────────────────────┐│    ├─────────────────────────┤
│  FastAPI + LangGraph    ││    │  MySQL · Redis · Kafka  │
│                         ││    │  ES · Milvus · OSS      │
│ - 文案生成 Agent        ││    └─────────────────────────┘
│ - 心理陪伴 Agent        ││              ↓
│ - 简历优化 Agent        ││    ┌──────────────────────────┐
│ - 图像识别服务          │└────┤      第三方服务           │
│ - 语音转文字            │     │ - 微信/支付宝支付         │
│ - Prompt管理            │     │ - 阿里云实名认证         │
└─────────────────────────┘     │ - 通义千问/文心一言       │
                                 │ - 顺丰/中通物流           │
                                 └──────────────────────────┘
```

### 1.2 技术选型理由

#### 前端: Uni-app

**选择理由**:
- 一套代码，多端运行（小程序+H5+App）
- Vue3生态成熟，开发效率高
- 社区活跃，组件丰富
- 适合快速迭代MVP

**备选方案**: Taro (React技术栈)

#### 后端: Go + Python

**Go (业务服务)**:
- 性能强，并发处理能力优异
- 部署简单，单一二进制文件
- 适合微服务架构
- 强类型，减少运行时错误

**Python (AI服务)**:
- AI生态最成熟 (LangChain, Transformers, etc.)
- 快速迭代，便于调优Prompt
- 与Go服务通过gRPC/HTTP通信

**备选方案**: Java Spring Boot (企业级但开发慢)

#### 数据库: MySQL + Redis + Milvus

| 数据库 | 用途 | 选择理由 |
|--------|------|----------|
| **MySQL** | 主数据存储 | 成熟、事务支持强、运维友好 |
| **Redis** | 缓存/会话/分布式锁 | 高性能、数据结构丰富 |
| **Milvus** | 向量检索 | AI向量相似度搜索，性能高 |
| **Elasticsearch** | 全文搜索 | 农产品/岗位搜索，分词友好 |

#### 消息队列: Kafka

**用途**:
- 异步解耦 (AI生成任务)
- 削峰填谷 (秒杀活动)
- 日志收集

**备选方案**: RabbitMQ (更轻量但吞吐量低)

---

## 2. 核心模块设计

### 2.1 AI服务架构

```
┌─────────────────────────────────────────────────────┐
│                   AI网关 (FastAPI)                   │
│         请求路由 · 限流 · 日志 · 监控                │
└────────────┬────────────┬────────────┬──────────────┘
             ↓            ↓            ↓
┌─────────────────────────────────────────────────────┐
│                  Agent 工作流引擎                     │
│                    (LangGraph)                       │
│                                                      │
│  ┌──────────┐    ┌──────────┐    ┌──────────┐      │
│  │ 路由节点  │───→│ 处理节点  │───→│ 输出节点  │      │
│  └──────────┘    └──────────┘    └──────────┘      │
└──────────────┬──────────────────────────────────────┘
               ↓
┌─────────────────────────────────────────────────────┐
│                     RAG 知识库                        │
│  ├─ 农业知识库                                        │
│  ├─ 心理话术库                                        │
│  ├─ 招聘法规库                                        │
│  └─ 历史对话库                                        │
└─────────────────────────────────────────────────────┘
               ↓
┌─────────────────────────────────────────────────────┐
│                  LLM 接口层                          │
│  通义千问 · 文心一言 · ChatGPT                       │
└─────────────────────────────────────────────────────┘
```

#### 2.1.1 文案生成 Agent

**输入**:
- 农产品图片 (Base64/URL)
- 农户语音描述 (ASR转文字)
- 历史成交价格

**输出**:
```json
{
  "product_name": "山东烟台红富士苹果",
  "description": "这是一份精心生成的商品描述，突出产地、品质、口感...",
  "marketing_copies": [
    {
      "platform": "wechat",
      "content": "【产地直供】自家果园种的红富士，不打蜡、不催熟..."
    },
    {
      "platform": "xiaohongshu",
      "content": "🍎来自烟台的甜蜜暴击！果农伯伯凌晨采摘..."
    }
  ],
  "suggested_price": 29.9,
  "price_reason": "同类商品近期均价28-35元，建议定价29.9元"
}
```

**Prompt 设计**:
```
你是一位专业的农产品文案撰写专家。根据以下信息生成商品描述和营销文案：

【产品信息】
- 图片分析：{image_analysis}
- 农户描述：{user_description}
- 产地：{location}

【要求】
1. 突出产地、品质、口感
2. 语言朴实、真诚，避免夸大宣传
3. 生成3种不同风格的文案（微信朋友圈/小红书/短视频脚本）
4. 根据历史数据给出定价建议

【输出格式】
JSON格式，包含product_name, description, marketing_copies[], suggested_price, price_reason
```

#### 2.1.2 心理陪伴 Agent

**输入**:
- 用户消息: "我最近失业了，感觉很迷茫..."
- 历史对话: 上下文
- 用户画像: 年龄、性别、情绪状态

**输出**:
```json
{
  "response": "我能理解你现在的感受，失业确实会让人...",
  "emotion": {
    "primary": "anxiety",
    "score": 0.78,
    "risk_level": "low"
  },
  "suggestions": [
    "是否需要帮你看看附近的工作机会？",
    "想继续聊聊吗，我一直在"
  ],
  "need_human_intervention": false
}
```

**危机干预逻辑**:
```python
if emotion.risk_level == "high":
    # 检测到自杀/暴力倾向
    return {
        "response": "我很担心你的状态，马上会有专业志愿者来陪你...",
        "need_human_intervention": True,
        "alert_level": "urgent"
    }
```

### 2.2 智能匹配引擎

#### 2.2.1 岗位-求职者匹配

**算法**:
1. **向量匹配**: 将岗位JD和简历转为向量，计算余弦相似度
2. **规则过滤**: 地理位置距离、薪资范围、工作时间
3. **学习排序**: 根据用户反馈优化排序

**实现**:
```python
def match_jobs(resume, jobs, location, max_distance=50):
    # 1. 向量匹配
    resume_vector = embedding_model.encode(resume.skills)
    job_vectors = embedding_model.encode([j.skills for j in jobs])

    similarities = cosine_similarity(resume_vector, job_vectors)

    # 2. 地理过滤
    nearby_jobs = filter_by_distance(jobs, location, max_distance)

    # 3. 综合排序
    scored_jobs = []
    for job, sim in zip(jobs, similarities):
        score = sim * 0.7 + (job.salary / 10000) * 0.3
        scored_jobs.append((job, score))

    return sorted(scored_jobs, key=lambda x: x[1], reverse=True)[:10]
```

#### 2.2.2 农产品推荐

**策略**:
- 基于地域: 优先展示同省/邻近城市
- 基于季节: 推荐当季农产品
- 基于历史: 用户浏览/购买记录

### 2.3 IM消息系统

#### 技术方案

| 方案 | 优点 | 缺点 | 选择 |
|-----|------|------|------|
| WebSocket | 实时性好 | 长连接管理复杂 | ✅ 采用 |
| 轮询 | 简单 | 延迟高、浪费资源 | ❌ |
| 第三方IM (环信/融云) | 功能全 | 有成本、数据不自由 | ❌ |

#### 消息存储

```sql
CREATE TABLE chat_messages (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    conversation_id BIGINT NOT NULL,
    sender_id BIGINT NOT NULL,
    receiver_id BIGINT NOT NULL,
    msg_type ENUM('text', 'image', 'voice', 'system') NOT NULL,
    content TEXT,
    is_read BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_conversation (conversation_id, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

#### 消息推送流程

```
发送者 → API网关 → IM服务
                     ↓
                 写入MySQL (持久化)
                     ↓
                 推送到Redis (在线状态)
                     ↓
                 WebSocket推送 (实时)
                     ↓
             离线推送 (微信/短信)
```

---

## 3. 数据流转

### 3.1 农产品发布流程

```
用户端
  ↓ 上传图片+语音
API网关
  ↓ 路由到内容服务
内容服务 (Go)
  ↓ 调用AI服务 (gRPC)
AI服务 (Python)
  ├→ 图像识别 (Vision模型)
  ├→ ASR转文字 (语音模型)
  ├→ 文案生成 (LLM Agent)
  └→ 定价建议 (规则引擎)
  ↓ 返回结果
内容服务
  ↓ 数据落库 (MySQL)
  ├→ 商品表
  └→ 审核表 (AI预审结果)
  ↓ 返回给前端
用户端
  ↓ 用户确认/编辑
  ↓ 提交发布
  ↓ 人工审核 (高风险)
  ↓ 发布成功
```

### 3.2 交易流程

```
买家下单
  ↓
交易服务 (Go)
  ├→ 创建订单 (MySQL)
  ├→ 调用支付接口 (微信/支付宝)
  └→ 扣减库存 (Redis + MySQL)
  ↓
支付成功回调
  ↓
交易服务
  ├→ 更新订单状态
  ├→ 通知卖家 (WebSocket)
  └→ 触发物流消息
  ↓
卖家发货
  ↓
交易服务
  ├→ 更新物流信息
  └→ 通知买家
  ↓
买家确认收货 (7天自动确认)
  ↓
交易服务
  ├→ 资金解冻
  ├→ 转入卖家余额
  └→ 订单完成
```

---

## 4. 性能优化

### 4.1 缓存策略

| 数据 | 缓存位置 | 过期时间 | 更新策略 |
|-----|---------|---------|---------|
| 用户信息 | Redis | 1小时 | Lazy Update |
| 商品详情 | Redis + CDN | 30分钟 | Write Through |
| 首页推荐 | Redis | 10分钟 | 定时任务刷新 |
| Session | Redis | 7天 | TTL过期 |
| 向量索引 | Milvus | 永久 | 实时更新 |

### 4.2 数据库优化

**索引设计**:
```sql
-- 商品表
ALTER TABLE products ADD INDEX idx_location_category (location, category);
ALTER TABLE products ADD INDEX idx_created_status (created_at, status);

-- 订单表
ALTER TABLE orders ADD INDEX idx_user_status (user_id, status);
ALTER TABLE orders ADD INDEX idx_created (created_at);
```

**分表策略**:
- `chat_messages`: 按月分表 (每月数据量 > 1000万)
- `orders`: 按用户ID取模分表 (16张表)

### 4.3 异步处理

**场景**: AI文案生成 (耗时3-5秒)

**方案**: Kafka异步队列

```
用户发布商品
  ↓
内容服务: 快速创建商品记录 (status=pending)
  ↓
发送消息到Kafka: topic=ai.generate
  ↓
AI服务: 消费消息，异步生成文案
  ↓
回调API: 更新商品记录 (status=success)
  ↓
WebSocket: 通知前端
```

---

## 5. 安全设计

### 5.1 认证授权

**JWT Token流程**:
```
用户登录
  ↓
后端验证
  ↓
生成JWT (包含user_id, role, exp)
  ↓
返回给前端
  ↓
前端存储 (LocalStorage)
  ↓
后续请求携带 Token: Bearer {jwt}
  ↓
后端验证 + 解析用户信息
```

**权限模型** (RBAC):
```sql
-- 角色
CREATE TABLE roles (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(50) UNIQUE NOT NULL  -- 'user', 'admin', 'volunteer'
);

-- 权限
CREATE TABLE permissions (
    id INT PRIMARY KEY AUTO_INCREMENT,
    resource VARCHAR(50) NOT NULL,    -- 'product', 'order'
    action VARCHAR(20) NOT NULL        -- 'create', 'read', 'update', 'delete'
);

-- 角色-权限关联
CREATE TABLE role_permissions (
    role_id INT,
    permission_id INT,
    PRIMARY KEY (role_id, permission_id)
);
```

### 5.2 数据加密

| 数据类型 | 加密方式 | 存储位置 |
|---------|---------|---------|
| 密码 | bcrypt (cost=12) | MySQL |
| 手机号 | AES-256 | MySQL |
| 身份证号 | AES-256 | MySQL |
| 聊天记录 | AES-256 | MySQL |
| 传输数据 | TLS 1.3 | 网络层 |

### 5.3 防刷机制

**接口限流** (Redis + 令牌桶算法):
```go
func RateLimitMiddleware(user_id int64) bool {
    key := fmt.Sprintf("rate_limit:%d", user_id)
    count, _ := redis.Get(key).Int()

    if count >= 100 {  // 每分钟100次
        return false
    }

    redis.Incr(key)
    redis.Expire(key, 60*time.Second)
    return true
}
```

**验证码**:
- 注册/登录: 图形验证码 + 短信验证码
- 发布商品: 简单图形验证码 (防机器人)

---

## 6. 监控告警

### 6.1 监控指标

| 类别 | 指标 | 告警阈值 |
|-----|------|---------|
| **系统** | CPU使用率 | > 80% |
| **系统** | 内存使用率 | > 85% |
| **系统** | 磁盘使用率 | > 90% |
| **应用** | API响应时间 | P95 > 1s |
| **应用** | 错误率 | > 1% |
| **应用** | QPS | > 系统容量 |
| **业务** | 支付成功率 | < 95% |
| **AI** | LLM调用失败率 | > 5% |

### 6.2 日志系统

**ELK Stack**:
- **Logstash**: 收集各服务日志
- **Elasticsearch**: 存储和索引
- **Kibana**: 可视化查询

**日志级别**:
```
DEBUG: 开发环境详细信息
INFO: 关键业务流程 (用户登录、下单、支付)
WARN: 可恢复的异常 (重试成功)
ERROR: 需要关注的错误
```

---

## 7. 部署架构

### 7.1 容器化部署

**Docker Compose (开发环境)**:
```yaml
version: '3.8'
services:
  api-gateway:
    image: helpnet/api-gateway:latest
    ports: ["8080:8080"]

  user-service:
    image: helpnet/user-service:latest
    environment:
      - DB_HOST=mysql
      - REDIS_HOST=redis

  ai-service:
    image: helpnet/ai-service:latest
    ports: ["8000:8000"]

  mysql:
    image: mysql:8.0
    volumes:
      - mysql-data:/var/lib/mysql

  redis:
    image: redis:7-alpine

  milvus:
    image: milvusdb/milvus:latest
```

### 7.2 生产环境 (K8s)

**部署方案**:
- **阿里云 ACK** / **腾讯云 TKE**
- **RDS MySQL** (托管数据库)
- **Redis 集群** (主从 + 哨兵)
- **OSS** (对象存储，存图片/语音)
- **SLB** (负载均衡)

**扩容策略**:
- **HPA** (Horizontal Pod Autoscaler): CPU > 70% 自动扩容
- **VPA** (Vertical Pod Autoscaler): 自动调整资源配额

---

## 8. 技术债务管理

### 8.1 当前妥协

| 技术 | 原因 | 未来计划 |
|-----|------|---------|
| MySQL单表 | 快速启动 | 分库分表 (ShardingSphere) |
| 单机Redis | 成本考虑 | Redis集群 |
| 同步调用AI | 简化逻辑 | 全部异步化 (Kafka) |

### 8.2 技术选型再评估

每季度评估一次:
- 是否需要更换LLM (成本/效果)
- 是否需要自训练模型 (数据积累后)
- 是否需要引入新技术 (如WebAssembly)

---

**下一步**: 查看数据库设计 → [DATABASE_DESIGN.md](./DATABASE_DESIGN.md)
