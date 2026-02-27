# 帮助网 - 项目文件清单

**生成时间**: 2026-02-27
**文件总数**: 12个

---

## 📂 项目目录结构

```
HelpNet/
│
├── 📄 README.md                     # [项目总览] 项目概述、愿景、技术栈
├── 📄 QUICKSTART.md                 # [快速上手] 15分钟启动开发环境
├── 📄 PROJECT_SUMMARY.md            # [文档总结] 项目概览和下一步行动
├── 📄 .gitignore                    # [Git配置] 忽略规则
│
├── 📄 docker-compose.yml            # [容器配置] MySQL, Redis, Milvus, Kafka, ES
│
├── 📁 docs/                         # 📚 完整文档目录 (40,000+字)
│   ├── 📄 PRD.md                    # 产品需求文档 (功能、用户、流程、MVP)
│   ├── 📄 TECH_ARCHITECTURE.md      # 技术架构设计 (系统设计、模块、安全)
│   ├── 📄 DATABASE_DESIGN.md        # 数据库设计 (表结构、索引、ER图)
│   ├── 📄 API_SPEC.md               # API接口规范 (RESTful定义、示例)
│   ├── 📄 ROADMAP.md                # 产品路线图 (阶段规划、里程碑)
│   └── 📄 DEVELOPMENT_GUIDE.md      # 开发指南 (规范、Git、测试、部署)
│
├── 📁 scripts/                      # 🔧 脚本工具
│   └── 📄 init.sql                  # 数据库初始化脚本 (20+张表)
│
└── 📁 [待创建]                      # 代码目录
    ├── 📁 frontend/                 # Uni-app前端项目
    ├── 📁 backend/
    │   ├── 📁 go/                   # Go业务服务
    │   └── 📁 python/               # AI服务 (FastAPI)
    └── 📁 tests/                    # 测试用例
```

---

## 📋 文档速查表

### 文档导航

| 当你需要... | 查看文档 | 路径 |
|-----------|---------|------|
| 了解项目是什么 | README.md | ./README.md |
| 快速启动开发环境 | QUICKSTART.md | ./QUICKSTART.md |
| 了解产品功能 | 产品需求文档 | ./docs/PRD.md |
| 理解技术架构 | 技术架构设计 | ./docs/TECH_ARCHITECTURE.md |
| 设计数据库 | 数据库设计 | ./docs/DATABASE_DESIGN.md |
| 开发API接口 | API接口规范 | ./docs/API_SPEC.md |
| 查看产品计划 | 产品路线图 | ./docs/ROADMAP.md |
| 学习开发规范 | 开发指南 | ./docs/DEVELOPMENT_GUIDE.md |

---

## 🎯 各文档核心内容

### 1. README.md (项目总览)
- ✅ 项目愿景和价值
- ✅ 三大核心功能介绍
- ✅ 技术栈概览
- ✅ 快速开始链接
- ✅ 文档导航

### 2. QUICKSTART.md (快速启动)
- ✅ 前置要求检查清单
- ✅ 5步启动流程
- ✅ 常见问题解决
- ✅ 验证安装方法

### 3. PRD.md (产品需求文档 - 8,000+字)
- ✅ 用户画像和痛点分析
- ✅ 详细功能列表 (P0/P1/P2优先级)
- ✅ 业务流程图
- ✅ MVP范围定义
- ✅ 数据指标和风险分析

### 4. TECH_ARCHITECTURE.md (技术架构 - 7,000+字)
- ✅ 系统架构图
- ✅ 技术选型理由
- ✅ AI服务架构 (Agent设计)
- ✅ 智能匹配引擎
- ✅ IM消息系统
- ✅ 性能优化方案
- ✅ 安全设计
- ✅ 监控告警

### 5. DATABASE_DESIGN.md (数据库设计 - 6,000+字)
- ✅ 20+张核心表SQL
- ✅ 字段详细注释
- ✅ 索引策略
- ✅ ER关系图
- ✅ 分表策略
- ✅ 备份计划

### 6. API_SPEC.md (API规范 - 5,000+字)
- ✅ RESTful接口定义
- ✅ 请求/响应示例
- ✅ 错误码清单
- ✅ 限流规则
- ✅ WebSocket协议
- ✅ 8大模块接口

### 7. ROADMAP.md (产品路线图 - 5,000+字)
- ✅ 4个发展阶段
- ✅ 详细开发计划
- ✅ 运营策略
- ✅ 资源规划
- ✅ 里程碑检查点
- ✅ 风险预案

### 8. DEVELOPMENT_GUIDE.md (开发指南 - 6,000+字)
- ✅ 环境准备
- ✅ 项目结构详解
- ✅ 代码规范 (Go/Python/前端)
- ✅ Git工作流
- ✅ 测试规范
- ✅ CI/CD流程
- ✅ 常见问题

### 9. docker-compose.yml (容器配置)
- ✅ MySQL 8.0
- ✅ Redis 7
- ✅ Milvus (向量数据库)
- ✅ Kafka (消息队列)
- ✅ Elasticsearch (搜索引擎)

### 10. init.sql (数据库初始化)
- ✅ 20+张表创建SQL
- ✅ 索引和外键
- ✅ 初始化数据
- ✅ 测试账号

---

## 📊 文档统计

| 指标 | 数值 |
|-----|------|
| **文档总数** | 8个Markdown文档 |
| **总字数** | ~40,000字 |
| **代码文件** | 2个 (yml + sql) |
| **数据表** | 20+张 |
| **API接口** | 50+个 |
| **配置项** | 完整的开发环境配置 |

---

## 🚀 使用建议

### 第一次接触项目
1. 先读 `README.md` 了解项目
2. 再读 `QUICKSTART.md` 启动环境
3. 深入阅读 `PRD.md` 理解产品

### 开发前准备
1. 执行 `QUICKSTART.md` 的5个步骤
2. 阅读 `DEVELOPMENT_GUIDE.md` 学习规范
3. 查看 `API_SPEC.md` 了解接口定义

### 架构设计
1. 读 `TECH_ARCHITECTURE.md` 理解整体架构
2. 读 `DATABASE_DESIGN.md` 设计数据表
3. 根据实际情况调整架构

### 项目管理
1. 参考 `ROADMAP.md` 制定迭代计划
2. 定期对照里程碑检查进度
3. 根据实际情况调整优先级

---

## 💡 快速查找

**按角色查找**:

- 产品经理 → `PRD.md` + `ROADMAP.md`
- 架构师 → `TECH_ARCHITECTURE.md` + `DATABASE_DESIGN.md`
- 后端开发 → `API_SPEC.md` + `DEVELOPMENT_GUIDE.md`
- AI开发 → `TECH_ARCHITECTURE.md` (AI服务部分)
- 前端开发 → `API_SPEC.md` (接口调用)
- 测试工程师 → `API_SPEC.md` + `PRD.md`
- 运维工程师 → `docker-compose.yml` + `DEVELOPMENT_GUIDE.md`

**按问题查找**:

| 问题 | 查看文档 |
|-----|---------|
| 产品做什么? | PRD.md |
| 技术怎么实现? | TECH_ARCHITECTURE.md |
| 数据怎么存? | DATABASE_DESIGN.md |
| 接口怎么调? | API_SPEC.md |
| 代码怎么写? | DEVELOPMENT_GUIDE.md |
| 项目怎么规划? | ROADMAP.md |

---

## 📞 文档反馈

如果发现文档:
- ❌ 有错误
- 🤔 不清晰
- ➕ 需要补充

请提交 Issue 或 Pull Request!

---

**让我们一起,用技术连接温暖!** ❤️
