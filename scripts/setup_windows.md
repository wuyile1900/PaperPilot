# Windows 本地开发启动指南（无需 Docker）

## 前提条件

- Python 3.11+
- Node.js 20+

## 第一步：安装 PostgreSQL + pgvector

### 1.1 安装 PostgreSQL

1. 下载 PostgreSQL 17 安装包：https://www.postgresql.org/download/windows/
2. 运行安装程序，记住你设置的密码（建议设为 `postgres`）
3. 保持默认端口 `5432`
4. 安装完成后，打开 **pgAdmin 4**（或命令行）

### 1.2 创建数据库

```sql
CREATE DATABASE paperpilot;
```

### 1.3 安装 pgvector 扩展

Windows 上最简单的方式：

```bash
# 用 pip 安装（会自带 PostgreSQL 扩展文件）
pip install pgvector

# 然后进 psql 执行：
psql -U postgres -d paperpilot -c "CREATE EXTENSION IF NOT EXISTS vector;"
```

如果报错，备选方案：用 `sqlalchemy` + `sqlite` 开发（见文末备选方案）。

## 第二步：安装 Redis

### 方案A：直接安装（推荐）

1. 下载 Redis for Windows：https://github.com/tporadowski/redis/releases
2. 下载 `Redis-x64-5.0.14.1.msi`，双击安装，一路 Next
3. 安装后 Redis 会自动作为服务启动

### 方案B：用 Python 替代（如果安装失败）

项目中 Redis 只用于缓存和会话，不是核心依赖。如果装不上 Redis，可以暂时不用，后续再加。

## 第三步：配置环境变量

```bash
cd "D:\WorkPlace\AgentTest\PaperPilot\backend"

# 编辑 .env 文件，填入你的真实 API Key
notepad .env
```

需要修改的字段：
- `ANTHROPIC_API_KEY`：你的 Claude API Key（格式 `sk-ant-...`）
- `OPENAI_API_KEY`：你的 OpenAI API Key（格式 `sk-...`）

> 注：如果你只有 Kimi / 通义千问 / DeepSeek 的 key，也可以适配，告诉我。

## 第四步：安装 Python 依赖

```bash
cd "D:\WorkPlace\AgentTest\PaperPilot\backend"

# 创建虚拟环境
python -m venv venv
venv\Scripts\activate

# 安装依赖（如果 marker-pdf 安装慢/失败，先跳过它）
pip install fastapi uvicorn sqlalchemy alembic psycopg2-binary asyncpg pgvector
pip install anthropic openai httpx
pip install pymupdf tiktoken numpy scikit-learn
pip install python-jose passlib redis python-dotenv
pip install pytest pytest-asyncio

# Marker 是可选的（重量级），可以先不装，系统会自动 fallback 到 PyMuPDF
# pip install marker-pdf
```

## 第五步：初始化数据库

```bash
cd "D:\WorkPlace\AgentTest\PaperPilot\backend"
venv\Scripts\activate

# 自动创建表
python -c "import asyncio; from app.db.database import init_db; asyncio.run(init_db())"
```

## 第六步：启动后端

```bash
cd "D:\WorkPlace\AgentTest\PaperPilot\backend"
venv\Scripts\activate
uvicorn app.main:app --reload
```

看到 `Application startup complete.` 即成功。访问 http://localhost:8000/docs 看 Swagger API 文档。

## 第七步：启动前端

```bash
cd "D:\WorkPlace\AgentTest\PaperPilot\frontend"
npm install
npm run dev
```

访问 http://localhost:3000

---

## 备选方案：如果 PostgreSQL 装不上

如果 pgvector 在 Windows 上编译失败，可以改用 **SQLite + FAISS** 做本地开发：

```bash
pip install faiss-cpu
```

然后修改 `app/db/database.py` 把 PostgreSQL 换成 SQLite（不需要改其他代码）。需要的话告诉我，我帮你改。

---

## 快速检查清单

| 服务 | 检查命令 | 预期结果 |
|------|---------|---------|
| PostgreSQL | `psql -U postgres -c "SELECT 1"` | 返回 1 |
| pgvector | `psql -U postgres -d paperpilot -c "SELECT * FROM pg_extension WHERE extname='vector';"` | 有记录 |
| Redis | `redis-cli ping` | 返回 PONG |
| 后端 | `curl http://localhost:8000/health` | `{"status": "ok"}` |
| 前端 | 浏览器访问 `http://localhost:3000` | 看到 PaperPilot 首页 |
