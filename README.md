# NEXDRIVE

**基于 RAG、LangGraph ReAct Agent 与多工具协同的智能用车和车辆养护平台。**

`Python 3.11` `FastAPI` `LangGraph` `LangChain` `ChromaDB` `Streamlit` `Pytest`

NEXDRIVE 面向个人车主，打通车辆档案、保养记录、行驶成本、实时天气、知识库问答和月度报告，
形成从结构化数据管理到智能决策辅助的完整业务闭环。项目采用前后端分离架构，AI Agent 只能
通过受控工具访问当前登录用户的数据，不直接执行 SQL，也不能覆盖服务层的权限边界。

## 业务背景

车辆数据通常分散在保养票据、用车记录、天气应用和用户手册中，车主难以持续追踪费用、维护
周期和驾驶风险。NEXDRIVE 将这些信息组织为统一的车辆资产，并使用 RAG 与 ReAct Agent 提供
可追溯、与当前车辆上下文相关的辅助建议。

> AI 输出仅用于辅助参考，不能替代车辆用户手册、专业维修诊断或紧急救援。

## 核心功能

- **认证与隔离**：注册、登录、JWT、密码哈希、Token 过期处理和多用户数据隔离。
- **车辆管理**：多车辆档案的新增、查看、编辑、删除和当前车辆切换。
- **记录管理**：保养记录与行驶费用记录完整 CRUD，支持车辆筛选和时间排序。
- **数据仪表盘**：月度里程、平均油耗、四类费用、每公里成本和近六个月趋势。
- **位置与天气**：浏览器 Geolocation、高德地理编码、和风实时天气及手动城市降级。
- **RAG 知识库**：车辆知识文件加载、切分、哈希去重、DashScope Embedding、ChromaDB 检索
  和来源标注。
- **智能助手**：LangGraph ReAct Agent、多工具协同、动态 Prompt 和 SSE 流式响应。
- **月度报告**：结构化数据汇总、可选 AI 分析、固定章节和 Markdown 下载。
- **工程质量**：分层架构、统一异常处理、系统状态接口、Mock 外部服务测试、Pytest 与 Ruff。

## 技术架构

```mermaid
flowchart LR
    U["浏览器用户"] --> ST["Streamlit 前端"]
    ST -->|"HTTP / SSE + JWT"| API["FastAPI API"]
    API --> AUTH["JWT 鉴权与用户上下文"]
    AUTH --> SVC["Service 业务层"]
    SVC --> REPO["Repository 数据层"]
    REPO --> DB["SQLite"]

    AUTH --> AGENT["LangGraph ReAct Agent"]
    AGENT --> TOOLS["受控 Tools"]
    TOOLS --> SVC
    TOOLS --> RAG["RAG Service"]
    RAG --> CHROMA["ChromaDB"]
    RAG --> DS["DashScope Embedding"]
    TOOLS --> AMAP["高德 Web API"]
    TOOLS --> QW["和风天气 API"]
    AGENT --> LLM["DashScope 通义千问"]
```

核心依赖关系保持为：

```text
API → Service → Repository → Database
Agent → Tools → Service / RAG
```

Tool 只负责编排服务，不直接实现 HTTP、SQL 或用户所有权逻辑。

## Agent 工作流程

```mermaid
sequenceDiagram
    participant UI as Streamlit
    participant API as FastAPI SSE
    participant A as ReAct Agent
    participant T as Tools
    participant S as Service / RAG

    UI->>API: 用户问题 + JWT + vehicle_id + location
    API->>API: 解析 JWT，构造 AgentRuntimeContext
    API->>A: 注入可信请求级上下文
    A->>T: 选择车辆、保养、天气、RAG 或报告工具
    T->>S: 调用受控业务服务
    S-->>T: 返回结构化真实数据或明确错误
    T-->>A: 工具结果
    A-->>API: 生成回答
    API-->>UI: message / tool / done / error SSE
```

每次请求都会创建独立的 `AgentRuntimeContext`，其中保存后端认证得到的 `user_id`、当前车辆、
位置和报告状态。用户输入与模型工具参数不能覆盖可信身份。报告工具可在当前请求内切换
`report_prompt.txt`，不会通过全局变量污染其他用户或并发请求。

当前 Agent 工具包括：

1. `rag_summarize`
2. `get_user_location`
3. `get_weather`
4. `get_current_user`
5. `get_vehicle_profile`
6. `get_maintenance_records`
7. `get_monthly_driving_summary`
8. `fill_context_for_report`

## RAG 工作流程

```mermaid
flowchart LR
    DOC["车辆知识 TXT / PDF"] --> LOAD["Document Loader"]
    LOAD --> SPLIT["Text Splitter"]
    SPLIT --> HASH["文件哈希与增量去重"]
    HASH --> EMB["DashScope Embedding"]
    EMB --> VDB["ChromaDB"]
    Q["用户问题"] --> RET["Retriever"]
    VDB --> RET
    RET --> CTX["相关片段 + 来源文件"]
    CTX --> PROMPT["RAG Prompt"]
    PROMPT --> AGENT["ReAct Agent"]
```

知识库初始化会根据文件哈希处理新增、修改和删除内容；检索结果保留来源文件信息。仓库只提交
原始知识文件，不提交本地 ChromaDB 运行数据。

## 技术栈

| 层次 | 技术 |
|---|---|
| 前端 | Streamlit、Pandas |
| API | FastAPI、Pydantic、SSE |
| Agent | LangGraph、LangChain、ReAct、多工具协同 |
| RAG | ChromaDB、DashScope Embedding、增量哈希索引 |
| 数据 | SQLAlchemy、SQLite、Repository 模式 |
| 安全 | JWT、PBKDF2-SHA256、用户所有权校验、CORS |
| 外部服务 | DashScope、高德地图 Web API、和风天气 API |
| 质量 | Pytest、Ruff、compileall、FastAPI TestClient、Streamlit AppTest |

## 目录结构

```text
NEXDRIVE/
├─ backend/
│  ├─ app/
│  │  ├─ api/routes/          # 认证、车辆、记录、天气、报告、Agent、系统状态
│  │  ├─ agent/               # AgentRuntimeContext、ReAct Agent、Tools
│  │  ├─ core/                # 配置、安全、异常、日志、模型工厂
│  │  ├─ database/            # SQLAlchemy Engine、Base、初始化
│  │  ├─ models/              # ORM 实体
│  │  ├─ repositories/        # 数据访问与用户过滤
│  │  ├─ services/            # 业务规则和外部服务
│  │  ├─ rag/                 # 加载、切分、ChromaDB、Retriever
│  │  ├─ prompts/             # 主对话、RAG、报告 Prompt
│  │  ├─ scripts/             # 数据库、知识库、演示数据初始化
│  │  └─ main.py
│  ├─ data/knowledge/         # 可公开的车辆知识文件
│  ├─ tests/
│  ├─ .env.example
│  ├─ pyproject.toml
│  └─ requirements.txt
├─ frontend/
│  ├─ views/                  # 仪表盘、车辆、记录、助手、月报
│  ├─ api_client.py
│  ├─ app.py
│  └─ requirements.txt
├─ scripts/                   # Windows 启动和测试脚本
├─ .gitignore
├─ README.md
└─ requirements-dev.txt
```

## 本地运行

### 1. 创建 Python 环境

推荐 Python 3.11：

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r backend\requirements.txt
python -m pip install -r frontend\requirements.txt
python -m pip install -r requirements-dev.txt
```

也可以使用 Conda 创建 Python 3.11 环境。

### 2. 配置环境变量

```powershell
Copy-Item backend\.env.example backend\.env
```

编辑本地 `backend/.env`。真实密钥只能保存在该文件中，不要提交到 Git。

| 变量 | 说明 |
|---|---|
| `DASHSCOPE_API_KEY` | 通义千问聊天与 Embedding |
| `CHAT_MODEL_NAME` | 聊天模型，默认 `qwen-plus` |
| `EMBEDDING_MODEL_NAME` | Embedding 模型 |
| `JWT_SECRET_KEY` | JWT 签名密钥，生产环境必须使用高强度随机值 |
| `JWT_ALGORITHM` | 默认 `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Access Token 有效期 |
| `DATABASE_URL` | SQLAlchemy 数据库 URL |
| `AMAP_WEB_KEY` | 高德 Web 服务 Key |
| `QWEATHER_API_HOST` | 和风天气专属 API Host |
| `QWEATHER_API_KEY` | 和风天气 API Key |
| `CORS_ORIGINS` | 允许访问后端的前端来源 |
| `LOG_LEVEL` | 日志等级 |
| `TIMEZONE` | 月度统计时区 |
| `RAG_CHUNK_SIZE` | RAG 分片长度 |
| `RAG_CHUNK_OVERLAP` | RAG 分片重叠 |
| `RAG_TOP_K` | 检索返回片段数 |

### 3. 初始化数据库

```powershell
cd backend
python -m app.scripts.init_database
```

### 4. 初始化知识库

```powershell
python -m app.scripts.init_knowledge_base
```

知识库初始化需要有效的 DashScope Key 和可用额度。未配置时，认证、车辆、记录和基础结构化
报告仍可运行，系统会返回明确配置错误，不会伪造 RAG 结果。

### 5. 启动后端

```powershell
cd backend
python -m uvicorn app.main:app --reload --port 8000
```

### 6. 启动前端

另开一个终端：

```powershell
cd frontend
python -m streamlit run app.py --server.port 8501
```

访问：

- 前端：<http://127.0.0.1:8501>
- FastAPI 文档：<http://127.0.0.1:8000/docs>
- 健康检查：<http://127.0.0.1:8000/health>

浏览器定位在 `localhost` 上可用；部署到远端时需要 HTTPS。

## 自动化测试

在项目根目录执行：

```powershell
python -m compileall backend/app frontend
python -m ruff check .
python -m pytest
```

当前仓库包含 **32 项 Pytest 测试**，覆盖：

- 注册、登录、JWT 与用户数据隔离
- 车辆、保养、行驶记录 CRUD 和级联删除
- 月度汇总、近六个月趋势和报告上下文
- Agent 请求隔离、工具调用与 SSE 事件
- RAG 增量更新和来源信息
- 高德与和风天气 MockTransport
- Streamlit 登录、中文导航、空状态与浏览器定位状态
- 演示数据幂等性

外部 API 单元测试使用 Mock，不消耗真实额度。真实服务是否可用取决于本地 Key、账户额度、
供应商状态和网络环境。

## API 概览

| 模块 | 主要接口 |
|---|---|
| 认证 | `POST /api/auth/register`、`POST /api/auth/login`、`GET /api/auth/me` |
| 车辆 | `POST/GET /api/vehicles`、`GET/PUT/DELETE /api/vehicles/{id}` |
| 保养 | `POST/GET /api/maintenance`、`GET/PUT/DELETE /api/maintenance/{id}` |
| 行驶 | `POST/GET /api/driving-records`、汇总、趋势与详情接口 |
| 天气 | `GET /api/weather/location`、`current`、`hourly` |
| 报告 | `GET /api/reports/monthly` |
| Agent | `POST /api/chat/stream` |
| 系统 | `GET /health`、`GET /api/system/status`、`GET /api/system/rag-status` |

除健康检查、认证和 OpenAPI 外，业务接口均要求有效 JWT。

## 项目亮点

1. **请求级 Agent 上下文**：可信用户身份与车辆上下文由后端注入，避免全局状态串扰。
2. **模型权限受控**：Agent Tool 只能调用 Service，无法绕过 JWT 所有权校验直接访问数据库。
3. **动态 Prompt 切换**：报告工具在单次请求内切换专用 Prompt，不污染其他对话。
4. **可追溯 RAG**：知识文件增量更新、哈希去重、ChromaDB 检索和来源返回。
5. **真实业务闭环**：车辆、保养、行驶、费用、天气、报告与 AI 助手相互联动。
6. **流式交互**：SSE 输出模型消息、工具状态、完成和错误事件。
7. **可降级设计**：外部服务不可用时返回明确错误；非 AI 业务仍可独立运行。
8. **测试友好**：外部 HTTP 使用 MockTransport，Agent、RAG、API 和 Streamlit 均有自动测试。

## 安全说明

- 密码使用随机盐和 PBKDF2-SHA256 哈希保存，不存储明文密码。
- JWT 中的用户身份由后端签名和解析，请求体及模型参数不接受 `user_id`。
- 车辆、保养、行驶、报告和 Agent 工具均按当前登录用户过滤。
- API Key 和 JWT Secret 仅从环境变量读取，接口和日志不返回密钥。
- `.env`、虚拟环境、数据库、ChromaDB、日志、缓存和 ZIP 已通过 `.gitignore` 排除。
- 公开仓库只提供 `.env.example`，其中不包含真实凭据。

## 当前限制

- 使用 SQLite，适合本地演示和单机部署；生产环境应迁移到正式数据库并增加迁移与备份机制。
- 当前未接入 OBD、厂商车联网、地图导航、支付或紧急救援。
- 对话历史保存在 Streamlit Session 中，未实现跨设备持久化。
- 外部 API 的可用性、配额、计费和数据准确性由服务供应商负责。
- AI 与知识库只能提供通用辅助建议，不能替代专业维修诊断。
