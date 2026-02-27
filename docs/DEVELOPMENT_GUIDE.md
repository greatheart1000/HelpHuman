# 开发指南

**文档版本**: 1.0
**创建日期**: 2026-02-27

---

## 1. 快速开始

### 1.1 环境准备

**必备软件**:
```bash
# Node.js (前端)
node >= 18.0.0

# Go (后端)
go >= 1.21

# Python (AI服务)
python >= 3.10

# 数据库
mysql >= 8.0
redis >= 7.0

# 容器
docker >= 24.0
docker-compose
```

**推荐工具**:
- IDE: VSCode / GoLand / PyCharm
- API测试: Apifox / Postman
- 数据库管理: Navicat / DBeaver
- 容器管理: Docker Desktop

### 1.2 克隆项目

```bash
git clone https://github.com/your-org/HelpNet.git
cd HelpNet
```

### 1.3 本地开发

```bash
# 1. 启动基础服务 (MySQL, Redis, Milvus)
docker-compose up -d

# 2. 初始化数据库
mysql -u root -p < scripts/init.sql

# 3. 启动后端服务
cd backend/go
go mod download
go run main.go

# 4. 启动AI服务
cd backend/python
pip install -r requirements.txt
uvicorn main:app --reload

# 5. 启动前端
cd frontend
npm install
npm run dev
```

### 1.4 访问地址

| 服务 | 地址 | 账号密码 |
|-----|------|---------|
| 前端 | http://localhost:3000 | - |
| 后端API | http://localhost:8080 | - |
| AI服务 | http://localhost:8000 | - |
| MySQL | localhost:3306 | root/123456 |
| Redis | localhost:6379 | - |
| 管理后台 | http://localhost:3001 | admin/admin123 |

---

## 2. 项目结构

### 2.1 整体结构

```
HelpNet/
├── frontend/              # 前端 (Uni-app)
│   ├── src/
│   │   ├── pages/        # 页面
│   │   ├── components/   # 组件
│   │   ├── api/          # API封装
│   │   ├── store/        # 状态管理
│   │   └── utils/        # 工具函数
│   ├── package.json
│   └── vite.config.js
│
├── backend/              # 后端
│   ├── go/               # Go服务
│   │   ├── cmd/          # 入口
│   │   ├── internal/     # 内部代码
│   │   │   ├── handler/  # HTTP处理
│   │   │   ├── service/  # 业务逻辑
│   │   │   ├── repository/ # 数据访问
│   │   │   ├── model/    # 数据模型
│   │   │   └── middleware/ # 中间件
│   │   ├── api/          # API文档
│   │   └── go.mod
│   │
│   └── python/           # AI服务
│       ├── app/          # 应用代码
│       │   ├── api/      # 路由
│       │   ├── agents/   # Agent实现
│       │   ├── models/   # 模型调用
│       │   └── utils/    # 工具
│       ├── requirements.txt
│       └── pyproject.toml
│
├── scripts/              # 脚本
│   ├── init.sql         # 数据库初始化
│   └── deploy.sh        # 部署脚本
│
├── docker-compose.yml    # 容器编排
├── docs/                 # 文档
└── README.md
```

### 2.2 前端结构 (Uni-app)

```
frontend/src/
├── pages/
│   ├── index/           # 首页
│   ├── product/         # 农产品相关
│   ├── job/             # 求职相关
│   ├── user/            # 用户中心
│   └── chat/            # 聊天
├── components/
│   ├── product-card/    # 商品卡片
│   ├── ai-assistant/    # AI助手悬浮窗
│   └── image-uploader/  # 图片上传
├── api/
│   ├── product.js
│   ├── job.js
│   └── user.js
├── store/
│   ├── user.js          # 用户状态
│   └── cart.js
└── utils/
    ├── request.js       # HTTP封装
    └── auth.js          # 认证工具
```

### 2.3 后端结构 (Go)

```
backend/go/internal/
├── handler/             # HTTP处理器
│   ├── product.go
│   ├── order.go
│   └── user.go
├── service/             # 业务逻辑
│   ├── product_service.go
│   ├── order_service.go
│   └── ai_service.go    # AI客户端
├── repository/          # 数据访问
│   ├── product_repo.go
│   └── user_repo.go
├── model/               # 数据模型
│   ├── product.go
│   └── user.go
└── middleware/          # 中间件
    ├── auth.go
    └── rate_limit.go
```

### 2.4 AI服务结构 (Python)

```
backend/python/app/
├── api/                 # API路由
│   └── v1/
│       ├── generate.py  # 文案生成
│       └── chat.py      # AI对话
├── agents/              # Agent实现
│   ├── product_agent.py
│   └── comfort_agent.py
├── models/              # 模型封装
│   ├── llm.py
│   └── vision.py
├── prompts/             # Prompt模板
│   └── templates.yaml
└── utils/
    ├── logger.py
    └── config.py
```

---

## 3. 开发规范

### 3.1 Git工作流

**分支策略**:
```
main          - 生产环境
  develop     - 开发环境
    feature/* - 功能分支
    hotfix/*  - 紧急修复
```

**提交规范**:
```bash
# 格式
<type>(<scope>): <subject>

# 类型
feat:     新功能
fix:      Bug修复
docs:     文档
style:    格式
refactor: 重构
test:     测试
chore:    构建/工具

# 示例
feat(product): 添加AI文案生成功能
fix(order): 修复支付回调重复问题
docs(readme): 更新安装说明
```

**开发流程**:
```bash
# 1. 从develop创建功能分支
git checkout develop
git pull origin develop
git checkout -b feature/ai-copy

# 2. 开发并提交
git add .
git commit -m "feat(product): AI文案生成"

# 3. 推送并创建PR
git push origin feature/ai-copy

# 4. Code Review通过后合并到develop

# 5. 定期从develop合并到main发布
```

### 3.2 代码规范

#### Go代码规范

**遵循**: [Effective Go](https://go.dev/doc/effective_go)

**示例**:
```go
// 好的命名
func GetProductByID(ctx context.Context, id int64) (*Product, error) {
    // ...
}

// 差的命名
func getdata(i int64) (P, error) {
    // ...
}
```

**错误处理**:
```go
// 好的做法
product, err := repo.GetProduct(ctx, id)
if err != nil {
    if errors.Is(err, ErrNotFound) {
        return nil, ErrProductNotFound
    }
    return nil, fmt.Errorf("get product: %w", err)
}

// 避免忽略错误
product, _ := repo.GetProduct(ctx, id)  // ❌
```

#### Python代码规范

**遵循**: [PEP 8](https://pep8.org/)

**类型注解**:
```python
# 好的做法
async def generate_copy(
    image_url: str,
    description: str,
    user_id: int
) -> dict[str, Any]:
    ...

# 差的做法
async def generate_copy(image_url, desc, uid):
    ...
```

**异步编程**:
```python
# 好的做法 (使用asyncio)
async def process_products(products: list[Product]):
    tasks = [generate_copy(p) for p in products]
    results = await asyncio.gather(*tasks)
    return results

# 差的做法 (同步阻塞)
def process_products(products):
    results = []
    for p in products:
        result = generate_copy(p)  # 阻塞
        results.append(result)
    return results
```

#### 前端代码规范

**组件命名**:
```vue
<!-- 好的做法: 多个单词, PascalCase -->
<template>
  <ProductCard />
  <AiAssistant />
</template>

<!-- 差的做法: 单个单词 -->
<template>
  <card />
  <button />
</template>
```

**状态管理**:
```javascript
// 好的做法: 使用Pinia store
import { useProductStore } from '@/stores/product'

const productStore = useProductStore()
await productStore.fetchProducts()

// 差的做法: 直接调用API
const products = await api.getProducts()
```

### 3.3 API设计规范

**RESTful设计**:
```
GET    /products          # 列表
GET    /products/{id}     # 详情
POST   /products          # 创建
PUT    /products/{id}     # 更新
DELETE /products/{id}     # 删除
```

**响应格式**:
```json
{
  "code": 0,
  "message": "success",
  "data": {},
  "timestamp": 1709025600
}
```

**错误示例**:
```json
{
  "code": 10001,
  "message": "参数错误",
  "details": "price必须大于0"
}
```

### 3.4 数据库规范

**表名**: 小写蛇形, 复数形式
```
user_users ✅
product_items ✅
User ❌
productItem ❌
```

**字段命名**:
```
id ✅
created_at ✅
userId ❌
CreatedAt ❌
```

**索引命名**:
```
idx_字段名          # 普通索引
uniq_字段名         # 唯一索引
idx_字段1_字段2     # 复合索引
```

---

## 4. 测试规范

### 4.1 单元测试

**Go示例**:
```go
func TestGetProduct(t *testing.T) {
    tests := []struct {
        name    string
        id      int64
        want    *Product
        wantErr error
    }{
        {
            name: "正常获取",
            id:   1,
            want: &Product{ID: 1, Title: "苹果"},
        },
        {
            name:    "不存在",
            id:      999,
            wantErr: ErrNotFound,
        },
    }

    for _, tt := range tests {
        t.Run(tt.name, func(t *testing.T) {
            got, err := repo.GetProduct(context.Background(), tt.id)
            if err != tt.wantErr {
                t.Errorf("got err %v, want %v", err, tt.wantErr)
            }
            if !reflect.DeepEqual(got, tt.want) {
                t.Errorf("got %v, want %v", got, tt.want)
            }
        })
    }
}
```

**Python示例**:
```python
def test_generate_copy():
    result = generate_copy(
        image_url="https://example.com/apple.jpg",
        description="自家种的苹果"
    )

    assert result["title"] is not None
    assert "苹果" in result["title"]
    assert len(result["marketing_copies"]) == 3
```

**目标覆盖率**: > 70%

### 4.2 集成测试

```bash
# 使用Docker启动测试环境
docker-compose -f docker-compose.test.yml up -d

# 运行集成测试
go test -tags=integration ./...
```

### 4.3 API测试

**使用Apifox/Postman**:
1. 导入 `docs/API_SPEC.md`
2. 配置环境变量 (dev/staging/prod)
3. 编写测试用例
4. 自动化运行

---

## 5. 部署流程

### 5.1 CI/CD流水线

**GitHub Actions示例**:
```yaml
name: CI/CD

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Setup Go
        uses: actions/setup-go@v4
        with:
          go-version: '1.21'
      - name: Run tests
        run: |
          cd backend/go
          go test ./...

  build:
    needs: test
    runs-on: ubuntu-latest
    if: github.ref == 'refs/heads/main'
    steps:
      - name: Build image
        run: |
          docker build -t helpnet/api:${{ github.sha }} .
      - name: Push to registry
        run: |
          docker push helpnet/api:${{ github.sha }}

  deploy:
    needs: build
    runs-on: ubuntu-latest
    steps:
      - name: Deploy to production
        run: |
          kubectl set image deployment/api \
            api=helpnet/api:${{ github.sha }}
```

### 5.2 环境配置

**开发环境** (.env.development):
```
DB_HOST=localhost
DB_PORT=3306
REDIS_HOST=localhost
AI_API_KEY=sk-test-xxx
```

**生产环境** (.env.production):
```
DB_HOST=mysql.production.internal
REDIS_HOST=redis.production.internal
AI_API_KEY=sk-prod-xxx  # 从Secret管理读取
```

### 5.3 发布清单

**发布前检查**:
- [ ] 所有测试通过
- [ ] 代码审查完成
- [ ] 数据库迁移脚本准备
- [ ] 回滚方案准备
- [ ] 监控告警配置
- [ ] 发布文档更新

**发布步骤**:
1. 备份生产数据库
2. 执行数据库迁移
3. 灰度发布 (10%流量)
4. 观察监控指标
5. 全量发布
6. 验证核心功能
7. 发布公告

---

## 6. 常见问题

### 6.1 开发环境问题

**Q: Docker容器启动失败?**
```bash
# 查看日志
docker-compose logs mysql

# 重启
docker-compose restart mysql

# 重建
docker-compose up -d --force-recreate
```

**Q: 前端热更新不生效?**
```bash
# 清除缓存
rm -rf node_modules/.vite
npm run dev
```

**Q: Go模块下载慢?**
```bash
# 使用国内代理
go env -w GOPROXY=https://goproxy.cn,direct
```

### 6.2 AI服务问题

**Q: LLM调用超时?**
```python
# 设置合理超时
async def generate_with_timeout(prompt):
    try:
        result = await asyncio.wait_for(
            llm.generate(prompt),
            timeout=10.0
        )
        return result
    except asyncio.TimeoutError:
        return fallback_response()
```

**Q: AI生成质量差?**
1. 检查Prompt是否清晰
2. 尝试不同模型
3. 收集用户反馈
4. 微调模型 (数据积累后)

---

## 7. 最佳实践

### 7.1 性能优化

**数据库查询**:
```go
// ❌ N+1查询
users, _ := repo.GetUsers()
for _, user := range users {
    orders, _ := repo.GetOrdersByUser(user.ID)  // N次查询
}

// ✅ 预加载
users, _ := repo.GetUsersWithOrders()  // 1次查询
```

**缓存使用**:
```python
# ✅ 多级缓存
async def get_product(product_id: int):
    # L1: 本地缓存
    if product := local_cache.get(product_id):
        return product

    # L2: Redis
    if product := await redis.get(f"product:{product_id}"):
        local_cache.set(product_id, product)
        return product

    # L3: 数据库
    product = await db.get_product(product_id)
    await redis.set(f"product:{product_id}", product, ex=3600)
    return product
```

### 7.2 安全实践

**输入验证**:
```go
// ✅ 白名单验证
func validateCategory(category string) bool {
    allowed := []string{"fruit", "vegetable", "grain"}
    for _, c := range allowed {
        if c == category {
            return true
        }
    }
    return false
}
```

**SQL注入防护**:
```go
// ❌ 不安全
db.Query("SELECT * FROM products WHERE id = " + id)

// ✅ 使用参数化
db.Query("SELECT * FROM products WHERE id = ?", id)
```

### 7.3 监控告警

**关键指标**:
- API响应时间 (P95 < 1s)
- 错误率 (< 1%)
- 数据库慢查询 (> 100ms)
- AI调用成功率 (> 95%)

**告警规则**:
```yaml
- name: HighErrorRate
  condition: error_rate > 1%
  duration: 5m
  severity: warning

- name: SlowDatabase
  condition: db_query_time > 500ms
  duration: 10m
  severity: critical
```

---

## 8. 工具推荐

### 8.1 开发工具

| 工具 | 用途 | 链接 |
|-----|------|------|
| VSCode | 代码编辑器 | code.visualstudio.com |
| Apifox | API测试 | apifox.com |
| DBeaver | 数据库管理 | dbeaver.io |
| Postman | API调试 | postman.com |

### 8.2 AI工具

| 工具 | 用途 | 链接 |
|-----|------|------|
| LangSmith | Agent调试 | smith.langchain.com |
| PromptLayer | Prompt管理 | promptlayer.com |
| Weights & Biases | 实验跟踪 | wandb.ai |

---

## 9. 学习资源

### 9.1 技术文档

- [Uni-app官方文档](https://uniapp.dcloud.net.cn/)
- [Gin框架文档](https://gin-gonic.com/docs/)
- [FastAPI文档](https://fastapi.tiangolo.com/)
- [LangChain文档](https://python.langchain.com/)

### 9.2 最佳实践

- [Go Code Review Comments](https://github.com/golang/go/wiki/CodeReviewComments)
- [The Twelve-Factor App](https://12factor.net/)
- [Building Products with AI](https://www.buildingproductswithai.com/)

---

## 10. 联系方式

**技术问题**: 提Issue或联系技术负责人

**业务问题**: 联系产品经理

**紧急问题**: 电话/钉钉直接联系

---

**让我们一起，用技术连接温暖！** ❤️
