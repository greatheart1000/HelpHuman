# HelpNet 集成测试指南

**文档版本**: 1.0
**创建日期**: 2026-02-27
**适用环境**: 开发环境 (Development)

---

## 1. 环境准备

### 1.1 系统要求

- **Go**: 1.21+
- **Node.js**: 18+
- **MySQL**: 8.0+
- **Redis**: 7.0+

### 1.2 安装依赖

**后端依赖**:
```bash
cd backend/go
go mod tidy
go mod download
```

**前端依赖**:
```bash
cd frontend
npm install
# 或
pnpm install
```

---

## 2. 基础设施启动

### 2.1 使用 Docker Compose (推荐)

```bash
# 在项目根目录执行
docker-compose up -d mysql redis

# 查看服务状态
docker-compose ps

# 查看日志
docker-compose logs -f mysql
```

### 2.2 手动启动服务

**MySQL**:
```bash
# 确保MySQL服务运行在 localhost:3306
# 用户名: root
# 密码: helpnet123
# 数据库: helpnet
```

**Redis**:
```bash
# 确保Redis服务运行在 localhost:6379
redis-server
```

### 2.3 初始化数据库

```bash
# 连接MySQL创建数据库
mysql -u root -p
```

```sql
CREATE DATABASE IF NOT EXISTS helpnet CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

或使用初始化脚本:
```bash
mysql -u root -p < scripts/init.sql
```

---

## 3. 后端服务启动

### 3.1 配置说明

配置文件位置: `backend/go/config/config.yaml`

**关键配置项**:
```yaml
server:
  port: 8080           # 服务端口
  mode: debug          # 运行模式

database:
  host: localhost      # MySQL地址
  port: 3306
  username: root
  password: helpnet123
  database: helpnet

redis:
  host: localhost      # Redis地址
  port: 6379

jwt:
  secret: helpnet-dev-jwt-secret-key-change-in-production-2026
  expire_time: 168h    # Token有效期 7天
```

### 3.2 启动后端服务

```bash
cd backend/go

# 方式1: 直接运行
go run cmd/server/main.go

# 方式2: 编译后运行
go build -o helpnet-server cmd/server/main.go
./helpnet-server

# 方式3: 使用Air热重载 (开发推荐)
# 先安装Air: go install github.com/cosmtrek/air@latest
air
```

### 3.3 验证后端服务

```bash
# 健康检查
curl http://localhost:8080/health

# 预期响应
{
  "status": "ok",
  "service": "helpnet-backend",
  "version": "1.0.0"
}
```

---

## 4. 前端服务启动

### 4.1 配置说明

配置文件位置: `frontend/.env.development`

```env
# API Base URL
VITE_API_BASE_URL=http://localhost:8080/v1

# WebSocket URL
VITE_WS_URL=ws://localhost:8080/ws

# Debug mode
VITE_DEBUG=true
```

### 4.2 启动前端服务

```bash
cd frontend

# H5开发模式
npm run dev:h5

# 微信小程序开发模式
npm run dev:mp-weixin
```

前端服务默认运行在: `http://localhost:3000`

---

## 5. API端点测试

### 5.1 认证接口

**发送验证码**:
```bash
curl -X POST http://localhost:8080/v1/auth/sms-code \
  -H "Content-Type: application/json" \
  -d '{"phone": "13800138000", "type": "login"}'
```

**用户登录**:
```bash
curl -X POST http://localhost:8080/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"phone": "13800138000", "code": "123456"}'
```

**用户注册**:
```bash
curl -X POST http://localhost:8080/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"phone": "13800138000", "code": "123456", "nickname": "测试用户"}'
```

### 5.2 用户接口 (需要认证)

**获取用户信息**:
```bash
curl -X GET http://localhost:8080/v1/user/profile \
  -H "Authorization: Bearer YOUR_TOKEN_HERE"
```

**更新用户信息**:
```bash
curl -X PUT http://localhost:8080/v1/user/profile \
  -H "Authorization: Bearer YOUR_TOKEN_HERE" \
  -H "Content-Type: application/json" \
  -d '{"nickname": "新昵称"}'
```

**实名认证**:
```bash
curl -X POST http://localhost:8080/v1/user/verify \
  -H "Authorization: Bearer YOUR_TOKEN_HERE" \
  -H "Content-Type: application/json" \
  -d '{"real_name": "张三", "id_card": "110101199001011234"}'
```

### 5.3 农产品接口

**获取产品列表**:
```bash
curl -X GET "http://localhost:8080/v1/products?page=1&page_size=10"
```

**获取产品详情**:
```bash
curl -X GET http://localhost:8080/v1/products/1
```

**发布产品** (需要认证):
```bash
curl -X POST http://localhost:8080/v1/products \
  -H "Authorization: Bearer YOUR_TOKEN_HERE" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "山东烟台红富士苹果",
    "description": "自家果园种植",
    "price": 29.9,
    "stock": 500,
    "unit": "斤",
    "category_id": 1
  }'
```

### 5.4 就业接口

**获取岗位列表**:
```bash
curl -X GET "http://localhost:8080/v1/jobs?page=1&page_size=10&keyword=仓库"
```

**获取岗位详情**:
```bash
curl -X GET http://localhost:8080/v1/jobs/1
```

### 5.5 订单接口 (需要认证)

**创建订单**:
```bash
curl -X POST http://localhost:8080/v1/orders \
  -H "Authorization: Bearer YOUR_TOKEN_HERE" \
  -H "Content-Type: application/json" \
  -d '{
    "product_id": 1,
    "quantity": 10,
    "receiver_name": "李四",
    "receiver_phone": "13900139000",
    "receiver_address": "广东省深圳市南山区"
  }'
```

### 5.6 聊天接口 (需要认证)

**发送消息**:
```bash
curl -X POST http://localhost:8080/v1/messages \
  -H "Authorization: Bearer YOUR_TOKEN_HERE" \
  -H "Content-Type: application/json" \
  -d '{
    "receiver_id": 2,
    "msg_type": "text",
    "content": "你好，这个商品怎么卖？"
  }'
```

---

## 6. 常见问题排查

### 6.1 数据库连接失败

**错误信息**: `failed to connect to database`

**排查步骤**:
1. 确认MySQL服务已启动
2. 检查配置文件中的数据库连接信息
3. 验证用户名密码是否正确
4. 确认数据库 `helpnet` 已创建

```bash
# 测试数据库连接
mysql -h localhost -u root -phelpnet123 -e "SELECT 1"
```

### 6.2 Redis连接失败

**错误信息**: `failed to connect to redis`

**排查步骤**:
1. 确认Redis服务已启动
2. 检查配置文件中的Redis连接信息

```bash
# 测试Redis连接
redis-cli ping
# 预期响应: PONG
```

### 6.3 前端请求跨域问题

**解决方案**:
1. 确认后端配置中的 `allow_origins` 包含前端地址
2. 确认使用正确的API地址

```yaml
# config.yaml
server:
  allow_origins:
    - "http://localhost:3000"
    - "http://127.0.0.1:3000"
```

### 6.4 JWT Token无效

**错误信息**: `未登录` 或 `token无效`

**排查步骤**:
1. 确认Token格式正确: `Bearer <token>`
2. 检查Token是否过期
3. 确认JWT Secret配置一致

---

## 7. 测试账号

### 7.1 开发环境测试账号

```
手机号: 13800138000
验证码: 123456 (开发环境固定验证码)
```

### 7.2 创建测试用户

```bash
# 方式1: 使用注册接口
curl -X POST http://localhost:8080/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"phone": "13800138000", "code": "123456", "nickname": "测试用户"}'

# 方式2: 直接插入数据库
mysql -u root -phelpnet123 helpnet -e "
INSERT INTO users (phone, nickname, credit_score, created_at, updated_at)
VALUES ('13800138000', '测试用户', 80, NOW(), NOW());
"
```

---

## 8. API端点清单

### 8.1 认证模块 `/v1/auth`

| 方法 | 路径 | 描述 | 认证 |
|------|------|------|------|
| POST | /register | 用户注册 | 否 |
| POST | /login | 用户登录 | 否 |
| POST | /logout | 用户登出 | 是 |
| POST | /sms-code | 发送验证码 | 否 |

### 8.2 用户模块 `/v1/user`

| 方法 | 路径 | 描述 | 认证 |
|------|------|------|------|
| GET | /profile | 获取个人信息 | 是 |
| PUT | /profile | 更新个人信息 | 是 |
| POST | /verify | 实名认证 | 是 |
| GET | /credit | 获取信用分 | 是 |
| GET | /:id | 获取他人公开信息 | 是 |

### 8.3 农产品模块 `/v1/products`

| 方法 | 路径 | 描述 | 认证 |
|------|------|------|------|
| GET | / | 获取产品列表 | 否 |
| GET | /:id | 获取产品详情 | 否 |
| POST | / | 发布产品 | 是 |
| PUT | /:id | 更新产品 | 是 |
| DELETE | /:id | 删除产品 | 是 |

### 8.4 就业模块 `/v1/jobs`

| 方法 | 路径 | 描述 | 认证 |
|------|------|------|------|
| GET | / | 获取岗位列表 | 否 |
| GET | /:id | 获取岗位详情 | 否 |
| POST | / | 发布岗位 | 是 |
| POST | /:id/apply | 投递简历 | 是 |

### 8.5 订单模块 `/v1/orders`

| 方法 | 路径 | 描述 | 认证 |
|------|------|------|------|
| GET | / | 获取订单列表 | 是 |
| GET | /:id | 获取订单详情 | 是 |
| POST | / | 创建订单 | 是 |
| POST | /:id/confirm | 确认收货 | 是 |

### 8.6 聊天模块 `/v1/messages`

| 方法 | 路径 | 描述 | 认证 |
|------|------|------|------|
| GET | /conversations | 获取会话列表 | 是 |
| GET | /:conversation_id | 获取历史消息 | 是 |
| POST | / | 发送消息 | 是 |

### 8.7 WebSocket

| 路径 | 描述 |
|------|------|
| /ws?token=<jwt> | WebSocket连接 |

---

## 9. 日志与调试

### 9.1 后端日志

日志文件位置: `backend/go/logs/helpnet.log`

```bash
# 查看实时日志
tail -f backend/go/logs/helpnet.log

# 在代码中添加调试日志
logger.Debug("调试信息", zap.Any("data", data))
```

### 9.2 前端调试

```javascript
// 在代码中开启调试模式
console.log('API Response:', response);

// 使用Vue DevTools进行调试
```

### 9.3 数据库调试

```sql
-- 开启MySQL慢查询日志
SET GLOBAL slow_query_log = 'ON';
SET GLOBAL long_query_time = 1;

-- 查看最近执行的SQL
SHOW PROCESSLIST;
```

---

## 10. 性能测试

### 10.1 使用 wrk 进行压力测试

```bash
# 安装 wrk
# Windows: 下载 https://github.com/wg/wrk/releases

# 测试健康检查接口
wrk -t4 -c100 -d30s http://localhost:8080/health

# 测试产品列表接口
wrk -t4 -c100 -d30s http://localhost:8080/v1/products
```

### 10.2 使用 ab (Apache Bench)

```bash
# 测试并发性能
ab -n 1000 -c 100 http://localhost:8080/health
```

---

## 11. 附录

### 11.1 环境变量参考

| 变量名 | 默认值 | 描述 |
|--------|--------|------|
| SERVER_PORT | 8080 | 服务端口 |
| DB_HOST | localhost | 数据库地址 |
| DB_PORT | 3306 | 数据库端口 |
| DB_USERNAME | root | 数据库用户名 |
| DB_PASSWORD | helpnet123 | 数据库密码 |
| DB_DATABASE | helpnet | 数据库名称 |
| REDIS_HOST | localhost | Redis地址 |
| REDIS_PORT | 6379 | Redis端口 |
| JWT_SECRET | - | JWT密钥 |

### 11.2 相关文档

- [API接口规范](./API_SPEC.md)
- [数据库设计](./DATABASE_DESIGN.md)
- [技术架构](./TECH_ARCHITECTURE.md)
- [开发指南](./DEVELOPMENT_GUIDE.md)

---

**更新日期**: 2026-02-27
**维护者**: HelpNet Team
