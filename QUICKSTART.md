# PaperPilot — 零 Docker 快速启动指南

> 已适配 SQLite + ChromaDB，无需安装 PostgreSQL / Redis / Docker

## 环境要求

- Python 3.11+
- Node.js 20+
- API Key（Claude 或 OpenAI）

---

## 第一步：配置 API Key

```bash
cd "D:\WorkPlace\AgentTest\PaperPilot\backend"
# 编辑 .env 文件，填入你的真实 API Key
```

修改这两行：
```env
ANTHROPIC_API_KEY=sk-ant-api03-...   # 你的 Claude API Key
OPENAI_API_KEY=sk-...                # 你的 OpenAI API Key（用于 Embedding）
```

> 如果没有 Claude Key，也可以用 OpenAI 的 GPT-4 替代。告诉我，我帮你改配置。

---

## 第二步：启动后端（3 条命令）

```bash
cd "D:\WorkPlace\AgentTest\PaperPilot\backend"

# 1. 创建虚拟环境并激活
python -m venv venv
venv\Scripts\activate

# 2. 安装依赖（约 2-3 分钟）
pip install fastapi uvicorn sqlalchemy alembic
pip install chromadb anthropic openai httpx
pip install pymupdf tiktoken numpy scikit-learn
pip install python-jose passlib python-dotenv

# 3. 启动！
python -m uvicorn app.main:app --reload
```

看到 `Application startup complete.` 即成功。

- API 文档：http://localhost:8000/docs
- 健康检查：http://localhost:8000/health

> 第一次启动会自动创建 SQLite 数据库（`paperpilot.db`）和 ChromaDB 向量库（`chroma_db/`）

---

## 第三步：启动前端（2 条命令）

**新开一个终端窗口：**

```bash
cd "D:\WorkPlace\AgentTest\PaperPilot\frontend"

# 1. 安装依赖（首次，约 2-3 分钟）
npm install

# 2. 启动
npm run dev
```

访问 http://localhost:3000

---

## 目录结构

```
PaperPilot/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI 入口
│   │   ├── api/                 # REST API 路由
│   │   ├── core/                # ReAct Agent + Tools（核心）
│   │   ├── services/            # PDF解析 + 分块 + 检索
│   │   ├── models/              # 数据库模型
│   │   └── db/
│   │       └── database.py      # SQLite + ChromaDB
│   ├── .env                     # API Key 配置（你填）
│   └── requirements.txt
├── frontend/
│   ├── app/                     # Next.js 页面
│   └── lib/api.ts               # API 客户端
├── docker-compose.yml           # 以后部署用
└── nginx.conf
```

---

## 技术栈变化说明

| 原计划 | 当前（本地开发） | 原因 |
|--------|---------------|------|
| PostgreSQL + pgvector | SQLite + ChromaDB | 零配置，开箱即用 |
| async SQLAlchemy | sync SQLAlchemy | SQLite 同步更简单 |
| Redis | 暂无 | 缓存非核心，后续再加 |
| Marker PDF | PyMuPDF | Marker 太重，PyMuPDF 够用 |

> **部署时**可以无损切换回 PostgreSQL + pgvector + Redis，所有模型和 API 接口保持一致。

---

## 常见问题

**Q: `chromadb` 安装失败？**
> A: `pip install --upgrade pip` 后再试。Windows 上可能需要 Visual C++ Build Tools。

**Q: 启动后上传 PDF 报错？**
> A: 检查 `.env` 中的 API Key 是否有效。Claude Key 格式是 `sk-ant-api03-...`

**Q: 想换用 OpenAI GPT-4 而不是 Claude？**
> A: 告诉我，我改 `core/agent.py` 中的 client 初始化即可。

**Q: 之后怎么切回 PostgreSQL？**
> A: 只需改 `database.py` 和 `models/*.py` 中的字段类型，API 层完全不用动。
