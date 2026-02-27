# API接口规范文档

**文档版本**: 1.0
**创建日期**: 2026-02-27
**Base URL**: `https://api.helpnet.example.com/v1`

---

## 1. 接口规范

### 1.1 通用规范

**协议**: HTTPS
**数据格式**: JSON
**字符编码**: UTF-8

### 1.2 请求头

```http
Content-Type: application/json
Authorization: Bearer {jwt_token}
X-Request-ID: {uuid}
X-Client-Version: 1.0.0
```

### 1.3 响应格式

**成功响应**:
```json
{
  "code": 0,
  "message": "success",
  "data": {},
  "timestamp": 1709025600
}
```

**错误响应**:
```json
{
  "code": 10001,
  "message": "参数错误",
  "details": "手机号格式不正确",
  "timestamp": 1709025600
}
```

### 1.4 状态码

| Code | Message | 说明 |
|------|---------|------|
| 0 | success | 成功 |
| 10001 | 参数错误 | 参数校验失败 |
| 10002 | 未登录 | JWT Token缺失或无效 |
| 10003 | 无权限 | 权限不足 |
| 10004 | 资源不存在 | |
| 10005 | 请求过于频繁 | 触发限流 |
| 20001 | 用户已存在 | |
| 20002 | 密码错误 | |
| 30001 | 库存不足 | |
| 30002 | 订单已支付 | |
| 50000 | 服务器错误 | 内部错误 |

---

## 2. 用户认证模块

### 2.1 发送验证码

**接口**: `POST /auth/sms-code`

**请求**:
```json
{
  "phone": "13800138000",
  "type": "login"  // login/register/reset_password
}
```

**响应**:
```json
{
  "code": 0,
  "message": "验证码已发送",
  "data": {
    "expire_in": 300  // 过期时间(秒)
  }
}
```

### 2.2 手机号登录/注册

**接口**: `POST /auth/login`

**请求**:
```json
{
  "phone": "13800138000",
  "code": "123456"
}
```

**响应**:
```json
{
  "code": 0,
  "message": "登录成功",
  "data": {
    "user_id": 10001,
    "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "expire_in": 604800,
    "is_new_user": false,
    "need_profile": true
  }
}
```

### 2.3 微信登录

**接口**: `POST /auth/wechat-login`

**请求**:
```json
{
  "code": "wx_login_code"
}
```

**响应**:
```json
{
  "code": 0,
  "data": {
    "user_id": 10001,
    "token": "...",
    "openid": "oXXXX..."
  }
}
```

### 2.4 实名认证

**接口**: `POST /user/verify`

**请求**:
```json
{
  "real_name": "张三",
  "id_card": "110101199001011234"
}
```

**响应**:
```json
{
  "code": 0,
  "data": {
    "is_verified": true,
    "verified_at": "2026-02-27T10:00:00Z"
  }
}
```

---

## 3. 农产品模块

### 3.1 发布农产品 (AI辅助)

**接口**: `POST /products`

**请求**:
```json
{
  "images": ["https://cdn.example.com/1.jpg"],
  "voice_url": "https://cdn.example.com/voice.mp3",
  "category_id": 1,
  "price": 29.9,
  "stock": 500,
  "unit": "斤",
  "origin_province": "山东",
  "origin_city": "烟台",
  "origin_address": "栖霞市xxx村"
}
```

**响应**:
```json
{
  "code": 0,
  "data": {
    "product_id": 20001,
    "status": "pending",
    "ai_generated": {
      "title": "山东烟台红富士苹果",
      "description": "自家果园种植，不打蜡、不催熟...",
      "marketing_copies": [
        {
          "platform": "wechat",
          "content": "【产地直供】..."
        }
      ],
      "suggested_price": 28.5
    }
  }
}
```

### 3.2 浏览农产品列表

**接口**: `GET /products`

**请求参数**:
```
?page=1
&page_size=20
&category_id=1
&province=山东
&sort=price_asc  // price_asc/price_desc/distance/hot
&keyword=苹果
```

**响应**:
```json
{
  "code": 0,
  "data": {
    "total": 156,
    "page": 1,
    "page_size": 20,
    "items": [
      {
        "id": 20001,
        "title": "山东烟台红富士苹果",
        "cover_image": "https://...",
        "price": 29.9,
        "stock": 500,
        "location": "山东烟台",
        "seller": {
          "id": 10001,
          "nickname": "果农老王",
          "credit_score": 95
        },
        "distance": 125.5,  // 公里
        "status": "approved"
      }
    ]
  }
}
```

### 3.3 商品详情

**接口**: `GET /products/{id}`

**响应**:
```json
{
  "code": 0,
  "data": {
    "id": 20001,
    "title": "山东烟台红富士苹果",
    "description": "...",
    "story": "我是烟台栖霞的果农...",
    "images": ["url1", "url2"],
    "video_url": "url3",
    "price": 29.9,
    "original_price": 35.0,
    "stock": 500,
    "unit": "斤",
    "sold_count": 328,
    "location": "山东烟台栖霞市xxx村",
    "seller": {
      "id": 10001,
      "nickname": "果农老王",
      "avatar": "url",
      "credit_score": 95,
      "is_verified": true
    },
    "ai_generated_copy": {
      "wechat": "...",
      "xiaohongshu": "..."
    },
    "created_at": "2026-02-27T10:00:00Z"
  }
}
```

---

## 4. 就业模块

### 4.1 发布岗位

**接口**: `POST /jobs`

**请求**:
```json
{
  "title": "仓库管理员",
  "category": "物流",
  "description": "负责仓库日常管理...",
  "requirements": "身体健康，能搬运...",
  "salary_min": 4000,
  "salary_max": 6000,
  "work_type": "full_time",
  "province": "广东",
  "city": "深圳",
  "address": "宝安区xxx路",
  "contact_person": "李经理",
  "contact_phone": "13900139000"
}
```

**响应**:
```json
{
  "code": 0,
  "data": {
    "job_id": 30001,
    "status": "pending"
  }
}
```

### 4.2 搜索岗位

**接口**: `GET /jobs`

**请求参数**:
```
?keyword=仓库管理员
&province=广东
&city=深圳
&salary_min=3000
&salary_max=8000
&work_type=full_time
&page=1
```

**响应**:
```json
{
  "code": 0,
  "data": {
    "total": 45,
    "items": [
      {
        "id": 30001,
        "title": "仓库管理员",
        "category": "物流",
        "salary_min": 4000,
        "salary_max": 6000,
        "is_negotiable": false,
        "location": "广东深圳宝安区",
        "work_type": "full_time",
        "employer": {
          "name": "XX物流公司",
          "is_verified": true
        },
        "created_at": "2026-02-27"
      }
    ]
  }
}
```

### 4.3 创建简历 (AI优化)

**接口**: `POST /resumes`

**请求**:
```json
{
  "name": "张三",
  "gender": "male",
  "birth_year": 1990,
  "phone": "13800138000",
  "raw_experience": "我在工厂干了5年仓管，负责收货发货，会用电脑",  // 口语化输入
  "skills": ["仓库管理", "电脑操作"],
  "expected_salary_min": 5000,
  "expected_salary_max": 7000,
  "expected_provinces": ["广东", "福建"]
}
```

**响应**:
```json
{
  "code": 0,
  "data": {
    "resume_id": 40001,
    "ai_optimized_resume": {
      "summary": "5年仓储管理经验，熟练操作ERP系统...",
      "experience": [
        {
          "company": "XX制造厂",
          "position": "仓库管理员",
          "duration": "2019-01 至今",
          "description": "负责原材料和成品的收发存管理，使用用友ERP系统进行库存管理..."
        }
      ],
      "skills": ["仓储管理", "ERP系统", "Office办公软件"]
    },
    "ai_suggested_positions": [
      "仓库管理员",
      "物流专员"
    ]
  }
}
```

### 4.4 投递简历

**接口**: `POST /jobs/{job_id}/apply`

**请求**:
```json
{
  "resume_id": 40001,
  "cover_letter": "我很适合这个岗位..."
}
```

**响应**:
```json
{
  "code": 0,
  "message": "投递成功"
}
```

---

## 5. 订单模块

### 5.1 创建订单

**接口**: `POST /orders`

**请求**:
```json
{
  "product_id": 20001,
  "quantity": 10,
  "receiver_name": "李四",
  "receiver_phone": "13900139000",
  "receiver_address": "广东深圳南山区xxx"
}
```

**响应**:
```json
{
  "code": 0,
  "data": {
    "order_id": 50001,
    "order_no": "2026022712345678",
    "total_amount": 299.0,
    "freight_fee": 10.0,
    "payable_amount": 309.0,
    "payment_params": {
      "method": "wechat",
      "params": "..."  // 直接调起支付
    }
  }
}
```

### 5.2 支付回调

**接口**: `POST /orders/{order_no}/payment-callback`

**由微信/支付宝回调，无需前端调用**

### 5.3 确认收货

**接口**: `POST /orders/{order_id}/confirm`

**响应**:
```json
{
  "code": 0,
  "message": "确认成功"
}
```

---

## 6. IM消息模块

### 6.1 发送消息

**接口**: `POST /messages`

**请求**:
```json
{
  "receiver_id": 10002,
  "msg_type": "text",
  "content": "你好，这个苹果怎么卖？"
}
```

**响应**:
```json
{
  "code": 0,
  "data": {
    "message_id": 60001,
    "conversation_id": 1001
  }
}
```

### 6.2 获取会话列表

**接口**: `GET /conversations`

**响应**:
```json
{
  "code": 0,
  "data": {
    "conversations": [
      {
        "conversation_id": 1001,
        "user": {
          "id": 10002,
          "nickname": "果农老王",
          "avatar": "url"
        },
        "last_message": {
          "content": "好的，我马上发货",
          "created_at": "2026-02-27T12:00:00Z"
        },
        "unread_count": 2
      }
    ]
  }
}
```

### 6.3 获取历史消息

**接口**: `GET /messages/{conversation_id}`

**请求参数**:
```
?before_id=60001  // 获取此消息之前的消息
&limit=20
```

**响应**:
```json
{
  "code": 0,
  "data": {
    "messages": [
      {
        "id": 60000,
        "sender_id": 10001,
        "receiver_id": 10002,
        "msg_type": "text",
        "content": "你好",
        "is_read": true,
        "created_at": "2026-02-27T11:00:00Z"
      }
    ],
    "has_more": true
  }
}
```

---

## 7. 暖心树洞模块

### 7.1 AI陪伴 (发送消息)

**接口**: `POST /comfort/chat`

**请求**:
```json
{
  "message": "我最近失业了，感觉很迷茫，不知道该怎么办..."
}
```

**响应**:
```json
{
  "code": 0,
  "data": {
    "response": "我能理解你现在的感受。失业确实会让人...",
    "emotion": {
      "primary": "anxiety",
      "score": 0.78
    },
    "need_human_intervention": false,
    "suggestions": [
      "要不要我帮你看看附近有什么工作机会？"
    ]
  }
}
```

### 7.2 发布求助

**接口**: `POST /help-requests`

**请求**:
```json
{
  "title": "家里人生病急需用钱",
  "category": "financial",
  "content": "详细描述...",
  "is_anonymous": true
}
```

**响应**:
```json
{
  "code": 0,
  "data": {
    "help_id": 70001,
    "status": "pending",
    "ai_risk_level": "low"
  }
}
```

---

## 8. WebSocket接口

### 8.1 连接

**URL**: `wss://api.helpnet.example.com/ws?token={jwt}`

### 8.2 消息格式

**客户端 → 服务端**:
```json
{
  "type": "message",
  "data": {
    "to": 10002,
    "content": "你好"
  }
}
```

**服务端 → 客户端**:
```json
{
  "type": "new_message",
  "data": {
    "message_id": 60001,
    "from": 10002,
    "content": "你好",
    "created_at": "2026-02-27T12:00:00Z"
  }
}
```

**事件类型**:
- `new_message`: 新消息
- `message_read`: 消息已读
- `order_update`: 订单状态更新
- `system_notification`: 系统通知

---

## 9. 错误处理

### 9.1 错误码清单

| 错误码 | 说明 | 处理建议 |
|-------|------|---------|
| 10002 | 未登录 | 跳转登录页 |
| 10003 | 无权限 | 提示权限不足 |
| 10005 | 请求过于频繁 | 提示稍后重试 |
| 30001 | 库存不足 | 提示商品已售罄 |
| 50000 | 服务器错误 | 提示稍后重试，联系客服 |

### 9.2 重试策略

| 场景 | 重试次数 | 间隔 |
|-----|---------|------|
| 网络超时 | 3次 | 1s, 2s, 4s |
| 500错误 | 2次 | 2s, 5s |
| 限流 | 1次 | 5s |

---

## 10. 限流规则

| 接口类型 | 限制 |
|---------|------|
| 登录/注册 | 10次/分钟/IP |
| 发送验证码 | 5次/小时/手机号 |
| 发布商品 | 10次/天/用户 |
| AI聊天 | 100次/天/用户 |
| 普通接口 | 100次/分钟/用户 |

---

## 11. 测试环境

**测试Base URL**: `https://api-staging.helpnet.example.com/v1`

**测试账号**:
```
手机号: 13800138000
验证码: 123456 (通用)
```

---

**下一步**: 查看产品路线图 → [ROADMAP.md](./ROADMAP.md)
