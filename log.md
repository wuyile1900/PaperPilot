# PaperPilot 开发日志

> 记录项目从搭建到跑通完整链路过程中遇到的所有问题及解决方案。

---

## 2026-05-23 — 项目启动与环境搭建

### 问题 1：启动失败 — 没有 Docker 环境

**现象**：后端启动报 `ModuleNotFoundError`，因为 `.env` 中配置的是 PostgreSQL + pgvector，依赖 Docker。

**思路**：用户明确说没有 Docker，需要一套零配置的本地开发方案。

**解决方案**：
- 数据库：PostgreSQL + pgvector → **SQLite**（单文件，零配置）
- 向量检索：pgvector → **ChromaDB**（纯 Python，pip 安装即可）
- 缓存：Redis → 暂时移除（非核心，后续再加）

**涉及文件**：
- `app/db/database.py` — 重写为 SQLite 同步引擎
- `app/models/*.py` — UUID 类型改为 `String(36)`（SQLite 不支持 PostgreSQL 的 UUID 类型）
- `app/services/retriever.py` — 重写为 ChromaDB 检索
- `backend/requirements.txt` — 移除 PostgreSQL 相关依赖

---

## 2026-05-23 — 后端启动排错

### 问题 2：ImportError: cannot import name 'async_engine'

**现象**：`app.db.database` 中没有 `async_engine`，但 `app/db/__init__.py` 还在导入它。

**原因**：从 async SQLAlchemy 切换到 sync SQLAlchemy 时，漏改了 `__init__.py`。

**解决方案**：`app/db/__init__.py` 中把 `async_engine` / `sync_engine` 改为 `engine` / `SessionLocal`。

---

### 问题 3：NameError: name 'Integer' is not defined

**现象**：`conversation.py` 中使用了 `Integer` 类型但没有导入。

**原因**：从 async 模型复制代码时漏了 `Integer` 导入。

**解决方案**：`app/models/conversation.py` 添加 `Integer` 到 SQLAlchemy 导入列表。

---

### 问题 4：ModuleNotFoundError: No module named 'passlib'

**现象**：依赖安装不完整。

**解决方案**：用 conda 创建独立环境，完整安装所有依赖。

```bash
conda create -n paperpilot python=3.11 -y
conda activate paperpilot
pip install fastapi uvicorn sqlalchemy alembic chromadb anthropic openai httpx pymupdf tiktoken numpy scikit-learn passlib[bcrypt] python-jose[cryptography] python-dotenv
```

---

## 2026-05-25 — 前端启动排错

### 问题 5：前端启动报 Invalid rewrite found

**现象**：`next.config.mjs` 中 `process.env.NEXT_PUBLIC_API_URL` 为 undefined，导致 destination 变成 `undefined/api/:path*`。

**解决方案**：直接硬编码 API URL：
```js
destination: 'http://localhost:8000/api/:path*'
```

---

### 问题 6：TypeScript 编译错误 — Unterminated string constant

**现象**：`lib/api.ts` 中使用了 Python 风格的三引号注释 `"""`，TypeScript 不支持。

**解决方案**：改为 JSDoc 风格注释 `/** */`。

---

### 问题 7：Next.js 报错 Cannot find module '_document.js'

**现象**：`.next` 缓存目录中缺少 `_document.js`。

**原因**：之前的编译失败后缓存损坏。

**解决方案**：删除 `.next` 缓存目录，重新启动前端。

```bash
rm -rf .next
npm run dev
```

---

### 问题 8：API_BASE 使用 localhost 导致连接失败

**现象**：浏览器端 fetch 请求到 `http://localhost:8000` 时，`localhost` 被优先解析为 IPv6 `::1`，但后端只监听 IPv4 `0.0.0.0`，导致连接失败。

**解决方案**：`lib/api.ts` 中把 `localhost` 改为 `127.0.0.1`：
```typescript
const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";
```

---

### 问题 9：请求 URL 尾部斜杠导致 307 重定向

**现象**：前端请求 `/api/v1/papers/`，但后端路由注册的是 `/api/v1/papers`，FastAPI 返回 307 重定向。浏览器对跨域 307 的处理有问题，导致 `Failed to fetch`。

**解决方案**：前端所有 API URL 去掉尾部斜杠：`/api/v1/papers/` → `/api/v1/papers`。

---

## 2026-05-25 — 数据库模型关系缺失

### 问题 10：Mapper 'User(users)' has no property 'papers'

**现象**：查询 papers 列表时后端报 500，`sqlalchemy.exc.InvalidRequestError`。

**原因**：`Paper` 模型中定义了 `user = relationship("User", back_populates="papers")`，但 `User` 模型中没有定义 `papers` 关系属性。同理 `conversations` 也缺失。

**解决方案**：`app/models/user.py` 中添加：
```python
papers = relationship("Paper", back_populates="user", cascade="all, delete-orphan")
conversations = relationship("Conversation", back_populates="user", cascade="all, delete-orphan")
```

---

## 2026-05-25 — PDF 解析失败

### 问题 11：上传后解析状态变为 failed，错误 "document closed"

**现象**：PDF 上传成功，状态变为 parsing，但随后变为 failed。

**根因分析**：
- `PDFParserService.parse()` 是 **async** 方法
- `_parse_paper_task` 是同步的后台任务函数
- 内部用 `asyncio.run(parser.parse(...))` 调用 async 方法
- FastAPI 本身在运行一个事件循环，`asyncio.run()` 试图创建新的事件循环，与主循环冲突
- PyMuPDF 的文档对象在这种冲突下被异常关闭

**解决方案**：把 `pdf_parser.py` 中所有 async 方法改为同步方法，去掉 `asyncio.run()`。

**还修复了一个隐藏 bug**：`_parse_with_pymupdf` 中 `len(doc)` 在 `doc.close()` 之后调用，PyMuPDF 关闭后访问属性会报 "document closed"。修复为在 close 之前获取页数。

---

### 问题 12：解析失败，错误 "name 'asyncio' is not defined"

**现象**：去掉 `asyncio.run()` 后，`_parse_paper_task` 中 `chunker.chunk_paper()` 也是 async 方法，同样需要 `asyncio.run()`，但 `asyncio` 没有 import。

**解决方案**：把 `chunker.py` 中的 `chunk_paper` 也改为同步方法，彻底消灭后台任务中的 async 调用。

---

### 问题 13：解析失败，错误 "We couldn't connect to 'https://huggingface.co'"

**现象**：BGE  embedding 模型需要从 HuggingFace 下载，但国内网络无法直接连接。

**解决方案**：在 `retriever.py` 中设置 HuggingFace 国内镜像：
```python
os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")
```

**附注**：第一次加载模型时需要下载约 1GB 的模型文件，下载完会自动缓存到本地，后续上传无需再次下载。

---

## 2026-05-25 — 认证相关调整

### 问题 14：上传接口需要登录认证

**现象**：未登录用户上传 PDF 时后端返回 401。

**解决方案**：在 `auth.py` 中添加 `get_current_user_optional` 函数（使用 `auto_error=False` 的 OAuth2 scheme），并在 `papers.py` 的 upload 接口中改用可选认证，未登录也能上传。

---

## 技术栈最终状态

| 层级 | 技术选型 |
|------|---------|
| 后端框架 | FastAPI |
| 数据库 | SQLite（开发）/ PostgreSQL（部署） |
| 向量库 | ChromaDB |
| Embedding | BAAI/bge-large-en-v1.5（本地模型） |
| LLM | Kimi (Moonshot) via OpenAI-compatible API |
| 前端 | Next.js 14 + TypeScript + Tailwind CSS |
| 部署 | Docker Compose（预留） |

---

## 核心设计决策

1. **不用 LangChain**：自研 ReAct Agent 核心，面试能讲清楚每一行代码的原理
2. **自研 ReAct + Function Calling**：Thought → Tool Selection → Execution → Observation 循环
3. **SPD-RAG 风格的 Sub-Agent 架构**：每篇论文一个独立 Agent，避免 "Lost in the Middle"
4. **结构感知分块**：基于论文章节树的分块策略，保留语义完整性
5. **引用溯源**：回答精确到页码，附带置信度评分
