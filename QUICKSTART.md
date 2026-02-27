# 快速启动指南

欢迎使用帮助网！这份指南将帮助你在 **15分钟** 内启动本地开发环境。

---

## 前置要求

确保你的系统已安装以下软件：

| 软件 | 最低版本 | 检查命令 |
|-----|---------|---------|
| Docker | 24.0+ | `docker --version` |
| Docker Compose | 2.0+ | `docker-compose --version` |
| Node.js | 18.0+ | `node --version` |
| Go | 1.21+ | `go version` |
| Python | 3.10+ | `python --version` |

---

## 五步启动

### 步骤 1: 启动基础服务 (3分钟)

```bash
# 克隆项目
git clone https://github.com/your-org/HelpNet.git
cd HelpNet

# 启动 Docker 容器 (MySQL, Redis, Milvus, Kafka, ES)
docker-compose up -d

# 检查服务状态
docker-compose ps
```

**预期输出**: 所有服务状态为 `Up`

### 步骤 2: 初始化数据库 (1分钟)

```bash
# 等待 MySQL 启动完成 (约 10 秒)
sleep 10

# 执行初始化脚本
docker exec -i helpnet_mysql mysql -uroot -phelpnet123 < scripts/init.sql

# 验证
docker exec -it helpnet_mysql mysql -uroot -phelpnet123 -e "USE helpnet; SHOW TABLES;"
```

**预期输出**: 显示 20+ 张表

### 步骤 3: 启动后端服务 (5分钟)

#### 3.1 启动 Go 服务

```bash
cd backend/go

# 下载依赖
go mod download

# 配置环境变量
cat > .env << EOF
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASS=helpnet123
DB_NAME=helpnet

REDIS_HOST=localhost
REDIS_PORT=6379

JWT_SECRET=your-secret-key-change-in-production
EOF

# 启动服务
go run cmd/main.go
```

服务将在 `http://localhost:8080` 启动

#### 3.2 启动 AI 服务 (Python)

**新开一个终端窗口**:

```bash
cd backend/python

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt

# 配置环境变量
cat > .env << EOF
DATABASE_URL=mysql+aiomysql://root:helpnet123@localhost:3306/helpnet
REDIS_URL=redis://localhost:6379
QWEN_API_KEY=your-qwen-api-key
EOF

# 启动服务
uvicorn app.main:app --reload --port 8000
```

服务将在 `http://localhost:8000` 启动

### 步骤 4: 启动前端 (3分钟)

**新开一个终端窗口**:

```bash
cd frontend

# 安装依赖
npm install

# 配置环境
cat > .env.development << EOF
VITE_API_BASE_URL=http://localhost:8080/v1
VITE_AI_API_BASE_URL=http://localhost:8000
EOF

# 启动开发服务器
npm run dev
```

前端将在 `http://localhost:3000` 启动

### 步骤 5: 验证安装 (3分钟)

#### 5.1 测试后端 API

```bash
# 健康检查
curl http://localhost:8080/health

# 预期输出: {"status":"ok"}
```

#### 5.2 测试 AI 服务

```bash
curl http://localhost:8000/health

# 预期输出: {"status":"healthy","models":"loaded"}
```

#### 5.3 访问前端

打开浏览器访问: `http://localhost:3000`

**测试账号**:
- 手机号: `13800000001`
- 密码: `123456`

---

## 常见问题

### Q1: Docker 容器启动失败?

```bash
# 查看日志
docker-compose logs mysql

# 重建容器
docker-compose down -v
docker-compose up -d
```

### Q2: 端口被占用?

修改 `docker-compose.yml` 中的端口映射:

```yaml
ports:
  - "3307:3306"  # 改用 3307
```

### Q3: Go 依赖下载慢?

```bash
# 使用国内代理
go env -w GOPROXY=https://goproxy.cn,direct
```

### Q4: 前端热更新不生效?

```bash
# 清除缓存重新安装
rm -rf node_modules package-lock.json
npm install
```

---

## 下一步

1. **阅读文档**:
   - [产品需求文档](docs/PRD.md) - 了解产品功能
   - [技术架构](docs/TECH_ARCHITECTURE.md) - 理解系统设计
   - [开发指南](docs/DEVELOPMENT_GUIDE.md) - 学习开发规范

2. **开始开发**:
   ```bash
   # 创建功能分支
   git checkout -b feature/your-feature-name

   # 开始编码...
   ```

3. **运行测试**:
   ```bash
   # 后端测试
   cd backend/go && go test ./...

   # AI服务测试
   cd backend/python && pytest

   # 前端测试
   cd frontend && npm test
   ```

---

## 获取帮助

- 📖 查看完整文档: [docs/](./docs/)
- 💬 提问: 提交 [Issue](https://github.com/your-org/HelpNet/issues)
- 📧 联系: helpnet@example.com

---

**祝你开发愉快！** 🚀
