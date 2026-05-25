# PaperPilot — 智能科研文献分析 Agent

> **项目定位**：面向学术场景的垂直领域 AI Agent，聚焦科研文献的深度解析、多论文对比与综述生成。
>
> **目标用户**：计算机视觉 / 深度学习方向的研究人员与研究生。
>
> **核心目标**：求职作品集（大厂算法 / AI 工程岗），1 个月完成 MVP，第 2 个月持续迭代并开源。

---

## 一、项目总体

### 1.1 为什么要做这个项目？

当前 AI Agent 赛道同质化严重：90% 的求职作品是"ChatGPT 克隆"或"简单 RAG 问答"。PaperPilot 选择**科研文献分析**这一垂直领域，因为：

- **真实痛点**：学术论文结构复杂（标题层级、公式、图表、参考文献），传统 RAG 按固定字数切分会切断方法章节，导致检索质量差；跨论文对比和综述撰写是研究者的刚需，但现有工具支持薄弱。
- **技术深度**：需要处理长文本、多模态（图表）、结构化输出、引用溯源、多文档合成——这些都是大厂 AI 岗面试的核心考点。
- **差异化**：结合垂直领域 + 自研 Agent 架构 + 工程完整度，面试时能讲出独特的技术故事。
- **可迭代**：MVP 之后可以在算法深度（自研解析模型）、功能广度（协作、评测）、工程维度（性能优化、开源运营）上持续扩展。

### 1.2 核心功能

| 功能模块 | MVP 能力 | 迭代阶段扩展 |
|---------|---------|------------|
| **论文上传与解析** | 上传 PDF，自动提取标题、作者、摘要、章节结构、方法、实验 | 支持 Word/PPT、公式 OCR、图表理解 |
| **单论文深度问答** | 基于论文内容的 RAG 对话，回答带页码溯源 | 多轮对话优化、Context Window 管理 |
| **多论文对比分析** | 上传 2-5 篇论文，Agent 自动对比方法、实验结果 | 冲突检测（结论矛盾的论文自动标出） |
| **综述草稿生成** | 基于选中的多篇论文生成结构化文献综述 | 支持自定义综述模板、引用格式（APA/IEEE） |
| **技术路线提取** | 从方法章节自动抽取流程图/架构图描述 | 自动生成 Mermaid 流程图 |

### 1.3 竞争力体现

| 维度 | 具体体现 |
|------|---------|
| **技术栈匹配大厂需求** | LLM 应用开发（RAG、Agent、Function Calling）、向量数据库、流式处理、前后端分离、Docker 部署、可观测性——面试全覆盖 |
| **工程完整度** | 上传 → 解析 → 索引 → 对话 → 导出 完整闭环；可部署、可演示、可迭代 |
| **算法亮点** | 自研"论文结构感知分块"算法、引用溯源与置信度评分——从"工程 Demo"升级为"有算法创新的作品" |
| **差异化** | 垂直领域（科研文献）+ 多 Agent 协作架构（参考 SPD-RAG）+ 引用溯源（参考 GPT-Researcher） |

---

## 二、参考的热门 GitHub 项目

本项目的设计参考了以下 2025-2026 年 GitHub 上最热门的 AI Agent / RAG / 科研助手项目，取其精华并做出差异化。

### 2.1 GPT-Researcher (assafelovic/gpt-researcher) — 23.5K stars

**参考点**：
- **多角色 Agent 协作**：Editor（规划报告大纲）→ Researcher（调研）→ Reviewer（审核）→ Reviser（迭代修改）→ Writer（撰写）→ Publisher（导出）。PaperPilot 借鉴这一角色分工，设计"解析 Agent → 检索 Agent → 对比 Agent → 综述 Agent"的流水线。
- **引用溯源**：回答中嵌入引用链接，PaperPilot 将精确到**页码+段落**级别。
- **报告生成**：自动生成结构化长报告，PaperPilot 聚焦"文献综述"这一特定报告类型。
- **LangSmith 集成**：生产级可观测性，PaperPilot 将自研轻量级日志系统。

**差异化**：GPT-Researcher 聚焦**网络调研**，PaperPilot 聚焦**本地论文库的深度分析**，解决跨论文对比和结构化解析的痛点。

### 2.2 SPD-RAG (NebulAICompany/SPD-RAG) — 2026 年新论文 + 开源代码

**参考点**：
- **Per-Document Sub-Agent 架构**：协调层（Coordinator）分解查询 → 并行检索层（每个文档一个 Sub-Agent 独立检索推理）→ 合成层（Synthesis）合并结果。PaperPilot 的核心架构将基于此设计：每篇论文一个专属 Agent，避免传统 RAG 的"Lost in the Middle"问题。
- **层次化合成**：对大规模文档集使用递归 Map-Reduce 合并，PaperPilot 用于多论文综述场景。
- **成本-质量平衡**：SPD-RAG 在 Loong Benchmark 上达到全上下文基线 85.4% 的质量，仅 37.9% 的成本。PaperPilot 将展示类似的工程权衡能力。

**差异化**：SPD-RAG 是通用跨文档问答框架，PaperPilot 将其特化到**学术论文场景**，加入论文结构感知、引用格式处理、实验对比表生成等学术专属能力。

### 2.3 Anything-LLM (Mintplex-Labs/anything-llm) — 高 stars 全栈 AI 应用

**参考点**：
- **工程完整度**：Monorepo 结构（前端 + 后端 + 文档解析 + Docker），支持 30+ LLM Provider、多种向量数据库。PaperPilot 将采用类似的全栈架构。
- **Workspace 概念**：多工作区隔离不同项目，PaperPilot 设计"课题/项目"级别的论文库管理。
- **Docker 一键部署**：PaperPilot 将提供 `docker-compose up` 一键启动的部署方案。
- **多用户与权限**：PaperPilot MVP 先做单用户，迭代期加入多用户和共享。

**差异化**：Anything-LLM 是通用 AI 聊天工具，PaperPilot 是**垂直科研场景**的专用 Agent，在论文解析精度、学术问答质量、综述生成能力上远超通用方案。

### 2.4 CrewAI — 44.3K stars

**参考点**：
- **角色化 Agent**：为 Agent 分配角色（Researcher、Writer、Fact-Checker），通过角色 Prompt 引导行为。PaperPilot 的 Sub-Agent 将带角色定义（"方法提取专家"、"实验对比专家"）。
- **任务委托**：Agent 之间可以委托子任务，PaperPilot 的协调 Agent 将动态决定是否需要调用对比/综述工具。

**差异化**：CrewAI 是通用框架，PaperPilot 在其之上构建**领域特定的 Agent 编排逻辑**。

### 2.5 2025-2026 技术趋势总结

基于以上项目和技术社区趋势，PaperPilot 的架构决策：

| 趋势 | 决策 |
|------|------|
| **Agentic RAG > 传统 RAG** | 采用多 Agent 协作，而非单轮检索+生成 |
| **轻量级自研 > LangChain** | 自研 ReAct + Function Calling，不依赖 LangChain（臃肿、调试困难），面试能讲清楚每一行代码 |
| **层次化合成 > 长上下文** | 多论文场景用递归合成，不依赖超长上下文（成本高、精度下降） |
| **可观测性必备** | 自研请求追踪和评估体系，生产级思维 |
| **多模态支持** | MVP 先文本，迭代期加入图表理解 |

---

## 三、技术架构

### 3.1 总体架构

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              前端层 (Presentation)                           │
│  Next.js 14 (App Router) + TypeScript + Tailwind CSS + shadcn/ui            │
│  - 论文库管理、对话界面（流式输出）、对比视图、Markdown/表格渲染              │
│  - 文件上传（拖拽）、论文卡片、对话历史、导出按钮                            │
├─────────────────────────────────────────────────────────────────────────────┤
│                              API 网关层 (Gateway)                            │
│  FastAPI + OAuth2 JWT 认证 + 请求限流 + CORS                                 │
│  - RESTful API + Server-Sent Events (SSE) 流式响应                         │
├─────────────────────────────────────────────────────────────────────────────┤
│                          Agent 编排层 (Orchestration)                        │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────────────────┐  │
│  │ Coordinator  │  │ Tool Router  │  │ Citation Tracer                  │  │
│  │ 协调 Agent   │──│ 工具路由     │──│ 引用溯源模块（自研）              │  │
│  │ - 意图识别   │  │ - 检索工具   │  │ - 重排序 + 置信度评分             │  │
│  │ - 任务分解   │  │ - 对比工具   │  │ - 页码级溯源                     │  │
│  │ - Agent调度  │  │ - 综述工具   │  └──────────────────────────────────┘  │
│  └──────────────┘  │ - 导出工具   │                                         │
│                    └──────────────┘                                         │
├─────────────────────────────────────────────────────────────────────────────┤
│                          能力层 (Capabilities)                               │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────────────────┐  │
│  │ PDF Parser   │  │ Retriever    │  │ LLM Client                       │  │
│  │ (Marker)     │  │ (pgvector)   │  │ - Claude API (Sonnet)            │  │
│  │ - 结构化提取 │  │ - Embedding  │  │ - 本地模型 (迭代期)              │  │
│  │ - 章节树     │  │ - 相似度搜索 │  │ - Function Calling               │  │
│  └──────────────┘  │ - Re-ranker  │  │ - 流式输出                       │  │
│                    └──────────────┘  └──────────────────────────────────┘  │
├─────────────────────────────────────────────────────────────────────────────┤
│                          数据层 (Data)                                       │
│  PostgreSQL + pgvector (向量存储 + 关系数据)  │  Redis (缓存 + 会话)        │
│  - papers 表、chunks 表、conversations 表、users 表                        │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 3.2 Agent 核心设计（自研 ReAct + Function Calling）

**不依赖 LangChain / LangGraph！** 自研原因：
- LangChain 过度抽象，调试困难，面试时讲不清楚内部原理
- 自研能精确控制每一步的 Prompt、Token 消耗、错误处理
- 更能体现算法 + 工程能力

**ReAct 循环伪代码**：

```python
class PaperPilotAgent:
    def run(self, query: str, context: dict) -> str:
        # Step 1: 思考
        thought = self.llm.generate_thought(query, context)

        # Step 2: 选择工具（Function Calling）
        tool_call = self.llm.select_tool(thought, available_tools)

        # Step 3: 执行工具
        if tool_call:
            observation = self.execute_tool(tool_call)
            context["observations"].append(observation)
            return self.run(query, context)  # 递归直到无需工具

        # Step 4: 生成最终回答（带引用）
        answer = self.llm.generate_answer(query, context)
        return self.add_citations(answer, context)
```

**工具集（Tools）**：

| 工具名 | 功能 | 触发条件 |
|--------|------|---------|
| `paper_retriever` | 单论文检索：在指定论文中搜索相关段落 | 用户问某篇论文的具体内容 |
| `cross_paper_retriever` | 跨论文检索：在多篇论文中并行检索 | 用户问"几篇论文都怎么做的" |
| `comparison_tool` | 对比分析：提取多篇论文的方法/实验对比 | 用户明确要求对比 |
| `synthesis_tool` | 综述生成：基于多篇论文生成结构化综述 | 用户要求"写综述" |
| `export_tool` | 导出报告：生成 Markdown/PDF 格式报告 | 用户点击导出 |

**Sub-Agent 架构（借鉴 SPD-RAG）**：

当用户进行"多论文对比"或"综述生成"时：
1. **Coordinator** 分解用户查询为子任务
2. 为**每篇论文**创建一个 `PaperSubAgent`，独立执行检索和推理
3. 所有 Sub-Agent 的结果汇总到 **Synthesizer**
4. Synthesizer 生成最终回答

```
User Query: "对比一下这三篇点云分割论文的方法和实验"
                    │
                    ▼
            ┌───────────────┐
            │  Coordinator  │
            │  - 分解为3个子任务 │
            └───────┬───────┘
                    │
        ┌───────────┼───────────┐
        ▼           ▼           ▼
   ┌─────────┐ ┌─────────┐ ┌─────────┐
   │Sub-Agent│ │Sub-Agent│ │Sub-Agent│
   │(Paper 1)│ │(Paper 2)│ │(Paper 3)│
   │- 方法提取│ │- 方法提取│ │- 方法提取│
   │- 实验提取│ │- 实验提取│ │- 实验提取│
   └────┬────┘ └────┬────┘ └────┬────┘
        └───────────┼───────────┘
                    ▼
            ┌───────────────┐
            │  Synthesizer  │
            │  - 合并结果    │
            │  - 生成对比表  │
            └───────┬───────┘
                    ▼
              Final Answer
```

### 3.3 关键技术选型

| 组件 | 选型 | 理由 |
|------|------|------|
| **LLM（主模型）** | Claude API (Sonnet 4.x) | 长上下文（200K）、学术理解力强、Function Calling 稳定。后期可切换本地模型 |
| **LLM（Embedding）** | OpenAI `text-embedding-3-large` / 本地 BGE | 高质量向量，后期可完全本地化 |
| **Agent 核心** | **自研 ReAct + Function Calling** | 不用 LangChain！自己写核心逻辑，面试能讲原理 |
| **PDF 解析** | Marker（开源） | 比 PyPDF 强很多，保留章节结构、公式、表格。MVP 先用，后期自研改进 |
| **向量数据库** | pgvector（PostgreSQL 扩展） | 大厂常用，避免引入额外服务，关系数据 + 向量数据统一管理 |
| **后端框架** | FastAPI | Python、异步、自动 Swagger 文档，大厂 Python 后端标配 |
| **前端框架** | Next.js 14 (App Router) + TypeScript | React 生态最强框架，Vercel / 自部署都行，TypeScript 是加分项 |
| **UI 组件** | shadcn/ui + Tailwind CSS | 现代化组件库，快速搭建好看界面 |
| **流式通信** | SSE (Server-Sent Events) | 比 WebSocket 简单，适合 LLM 流式输出场景 |
| **缓存** | Redis | 会话缓存、热点查询缓存、速率限制 |
| **部署** | Docker Compose | 一键启动所有服务 |
| **可观测性** | 自研请求追踪中间件 | 记录每次请求的 Agent 思考链、工具调用、Token 消耗、延迟 |

---

## 四、算法亮点

### 亮点 1：论文结构感知的层次化分块（Hierarchical Structure-Aware Chunking）

**问题**：传统 RAG 按固定字数切分论文，会把"方法"章节切成碎片，导致 Agent 无法理解完整的方法描述。

**方案**：
1. **章节树提取**：先解析论文的标题层级（一级标题→二级标题→...），构建章节树
2. **语义分块**：对方法、实验等关键章节，按语义完整性分块（不以固定字数切断段落）
3. **上下文继承**：每个 Chunk 存储其父章节、同级前后 Chunk 的引用，检索时可动态组装上下文

**数据结构**：
```python
class PaperChunk:
    id: str
    paper_id: str
    section_path: str       # e.g., "3.1 > 3.1.2" (章节路径)
    section_type: str       # "abstract" | "introduction" | "method" | "experiment" | "conclusion"
    content: str
    prev_chunk_id: str      # 同级前一个 Chunk
    next_chunk_id: str      # 同级后一个 Chunk
    parent_chunk_id: str    # 父章节 Chunk
    token_count: int
    embedding: vector
```

**检索增强**：当检索到某个 Chunk 时，自动拉取 `prev_chunk_id` 和 `next_chunk_id` 作为上下文补充，保证语义完整性。

### 亮点 2：引用溯源与置信度评分（Citation Tracing + Confidence Scoring）

**问题**：RAG 回答经常"幻觉"，无法验证信息来源。

**方案**：
1. **页码级溯源**：每个 Chunk 记录原始 PDF 页码，回答中自动标注引用来源（如"根据第 5 页第 3 段"）
2. **置信度评分**：自研一个轻量级 Re-ranker 算法，综合以下特征给每段引用打分：
   - 向量相似度得分（Embedding cosine similarity）
   - 关键词匹配度（BM25）
   - 章节类型权重（方法章节 > 引言章节）
   - 最终生成一个 0-1 的置信度分数，低于阈值时提示用户"此回答置信度较低"

```python
def compute_confidence(chunk, query, llm_score) -> float:
    embed_score = cosine_similarity(chunk.embedding, query_embedding)
    bm25_score = bm25_match(chunk.content, query)
    section_weight = SECTION_WEIGHTS.get(chunk.section_type, 1.0)
    return 0.4 * embed_score + 0.3 * bm25_score + 0.2 * section_weight + 0.1 * llm_score
```

### 亮点 3：多论文对比的冲突检测（Cross-Paper Conflict Detection）

**问题**：当几篇论文的实验结论矛盾时，普通 RAG 会盲目合并信息。

**方案**：
1. 在 Synthesizer 阶段，提取各论文的关键结论（如"准确率 92.3%"、"比 baseline 高 5%"）
2. 使用 LLM 判断结论之间是否存在矛盾
3. 若发现矛盾，在回答中明确标出并呈现双方观点

**示例输出**：
> **关于 S3DIS 数据集上的 mIoU：**
> - PointNeXt [4] 报告 **74.9%**（Table 3, 第 6 页）
> - Point Transformer [5] 报告 **70.4%**（Table 2, 第 5 页）
> - ⚠️ **注意**：两者使用的 evaluation protocol 不同（PointNeXt 使用 6-fold cross-validation，Point Transformer 使用 single fold）

---

## 五、开发计划

### 5.1 第一阶段：MVP（30 天）

#### Week 1：基础骨架 + 论文解析

| 天数 | 任务 | 产出 |
|------|------|------|
| Day 1 | 项目初始化：创建目录结构，配置 FastAPI + SQLAlchemy + Alembic，设计数据库 Schema | 可运行的空 API 服务，Swagger 文档可访问 |
| Day 2 | 接入 Marker PDF 解析，设计论文结构化存储模型（Paper / Section / Chunk 表） | 上传 PDF → 解析 → 章节树提取链路 |
| Day 3 | 实现 Embedding 生成 + pgvector 向量入库；实现基础相似度检索 | 向量检索可用 |
| Day 4 | 实现基础 RAG 问答：检索 → 组装上下文 → LLM 生成回答 | 单论文简单问答可用 |
| Day 5-6 | 用 Streamlit 搭建临时前端，验证完整链路（上传 → 解析 → 问答） | 可演示的端到端 Demo |
| Day 7 | **自研 ReAct Agent 核心**：实现 Thought → Tool Selection → Execution → Observation 循环 | Agent 能调用检索工具回答问题 |

#### Week 2：Agent 核心 + 多论文能力

| 天数 | 任务 | 产出 |
|------|------|------|
| Day 8 | 设计 Tool 系统：定义检索、对比、综述、导出四个工具的 Schema | Tool 接口定义完成 |
| Day 9 | 实现 Tool Router 和 Function Calling 集成；Coordinator Agent 意图识别 | Agent 能根据问题选择正确工具 |
| Day 10 | **实现算法亮点 1**：论文结构感知分块（章节树提取 + 语义分块 + 上下文继承） | 检索质量显著提升 |
| Day 11 | **实现 Sub-Agent 架构**：Coordinator → Parallel Sub-Agents → Synthesizer | 多论文并行检索可用 |
| Day 12 | 实现多论文对比分析功能（方法对比表、实验对比表） | 对比功能可用 |
| Day 13 | 实现综述生成功能（基于多篇论文的 Map-Reduce 合成） | 综述功能可用 |
| Day 14 | Prompt 调优、边界 case 处理、错误恢复机制 | Agent 稳定性提升 |

#### Week 3：Next.js 前端 + 高级功能

| 天数 | 任务 | 产出 |
|------|------|------|
| Day 15-16 | Next.js 项目初始化，配置 Tailwind + shadcn/ui，实现论文库列表页 | 前端框架搭建完成 |
| Day 17-18 | 实现对话界面：流式输出（SSE）、消息历史、引用卡片高亮 | 核心交互完成 |
| Day 19 | 实现多论文对比视图：并排对比表格 | 对比功能有产品级界面 |
| Day 20 | 实现综述展示页：Markdown 渲染 + 导出按钮 | 综述功能有产品级界面 |
| Day 21 | 用户认证（JWT + 登录/注册）、论文库管理（创建/删除/标签） | 多用户基础（先单用户，架构预留） |

#### Week 4：部署 + 打磨 + 面试准备

| 天数 | 任务 | 产出 |
|------|------|------|
| Day 22-23 | 编写 Dockerfile 和 docker-compose.yml，配置 Nginx 反向代理 | Docker 一键部署可用 |
| Day 24 | 部署到服务器，配置域名 + HTTPS | 公网可访问的 Demo |
| Day 25-26 | 写 README（中英文）：项目介绍、架构图、本地启动步骤、截图/GIF | GitHub 仓库可展示 |
| Day 27 | **实现算法亮点 2**：引用溯源与置信度评分 | 回答带页码和置信度 |
| Day 28 | Bug 修复、性能优化（数据库索引、Redis 缓存）、Prompt 最终调优 | 体验流畅 |
| Day 29 | 录演示视频（3-5 分钟）：展示上传、问答、对比、综述全流程 | 求职时可直接发给面试官 |
| Day 30 | **准备面试讲稿**：项目亮点（3 个）、技术难点（2 个）、算法设计思路、性能优化点 | 15 分钟能讲清楚项目 |

### 5.2 第二阶段：迭代（30 天）

| 周次 | 目标 | 具体工作 |
|------|------|---------|
| Week 5 | **本地模型支持** | 接入开源模型（Qwen2.5 / Llama3）通过 Ollama / vLLM 部署，展示模型替换能力 |
| Week 6 | **算法深度** | 实现算法亮点 3（冲突检测）；自研轻量级 PDF 解析模块（替代 Marker）；图表理解（多模态） |
| Week 7 | **工程完善** | 实现可观测性面板（请求追踪、Token 消耗、延迟统计）；添加 RAG 评估体系（Answer Relevance、Faithfulness）；代码执行沙箱（E2B，用于论文中的实验复现） |
| Week 8 | **开源发布 + 运营** | 完善文档（Contributing Guide、Architecture Decision Records）；CI/CD（GitHub Actions）；发布到 GitHub 并撰写推广帖；准备 1 页项目海报（技术架构 + 演示二维码） |

### 5.3 里程碑检查点

| 检查点 | 时间 | 验收标准 |
|--------|------|---------|
| Checkpoint 1 | Day 7 | 能用 Streamlit 完成"上传 PDF → 问答"的完整链路 |
| Checkpoint 2 | Day 14 | Agent 能完成"多论文对比"和"综述生成"功能 |
| Checkpoint 3 | Day 21 | Next.js 前端完成，核心交互可用 |
| Checkpoint 4 | Day 30 | 公网可访问，README + 演示视频完成，面试讲稿准备好 |
| Checkpoint 5 | Day 60 | 开源发布，有完整的评估体系和可观测性 |

---

## 六、需要现学的技术（及学习资源）

| 技术 | 预估上手时间 | 推荐学习资源 |
|------|-------------|-------------|
| **FastAPI** | 1 天 | 官方 Tutorial（前 4 章） |
| **Next.js 14 App Router** | 2-3 天 | 官方 Docs Quick Start + AI 辅助写页面 |
| **pgvector** | 0.5 天 | 官方 README + 一篇教程博客 |
| **Docker Compose** | 1 天 | 官方 Docs + 跟着写 docker-compose.yml |
| **ReAct Agent** | 2-3 天 | 读原始论文 + 自己实现一遍（这是核心，值得花时间） |
| **TypeScript 基础** | 1-2 天 | 如果还没用过，先学基础类型系统 |

**总计约 1 周**，和 Week 1 开发并行。

---

## 七、项目目录结构（规划）

```
PaperPilot/
├── README.md                          # 项目介绍
├── Plan.md                            # 本文件
├── docker-compose.yml                 # 一键部署
├── backend/                           # FastAPI 后端
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                    # FastAPI 入口
│   │   ├── config.py                  # 配置管理
│   │   ├── api/
│   │   │   ├── papers.py              # 论文上传/管理接口
│   │   │   ├── chat.py                # 对话接口（SSE流式）
│   │   │   ├── compare.py             # 对比分析接口
│   │   │   ├── synthesis.py           # 综述生成接口
│   │   │   └── auth.py                # 认证接口
│   │   ├── core/
│   │   │   ├── agent.py               # ReAct Agent 核心
│   │   │   ├── coordinator.py         # 协调 Agent
│   │   │   ├── sub_agent.py           # Per-Paper Sub-Agent
│   │   │   ├── synthesizer.py         # 结果合成器
│   │   │   └── tools.py               # 工具定义
│   │   ├── services/
│   │   │   ├── pdf_parser.py          # PDF 解析服务
│   │   │   ├── chunker.py             # 论文结构感知分块（算法亮点1）
│   │   │   ├── retriever.py           # 向量检索服务
│   │   │   ├── citation_tracer.py     # 引用溯源（算法亮点2）
│   │   │   ├── conflict_detector.py   # 冲突检测（算法亮点3）
│   │   │   └── llm_client.py          # LLM 调用封装
│   │   ├── models/
│   │   │   ├── paper.py               # Paper ORM 模型
│   │   │   ├── chunk.py               # Chunk ORM 模型
│   │   │   ├── conversation.py        # 对话 ORM 模型
│   │   │   └── user.py                # 用户 ORM 模型
│   │   └── db/
│   │       ├── database.py            # 数据库连接
│   │       └── migrations/            # Alembic 迁移
│   ├── Dockerfile
│   ├── requirements.txt
│   └── pytest.ini
├── frontend/                          # Next.js 前端
│   ├── app/
│   │   ├── layout.tsx
│   │   ├── page.tsx                   # 首页/论文库
│   │   ├── papers/
│   │   │   └── [id]/
│   │   │       └── page.tsx           # 论文详情/对话页
│   │   ├── compare/
│   │   │   └── page.tsx               # 对比分析页
│   │   └── synthesis/
│   │       └── page.tsx               # 综述生成页
│   ├── components/
│   │   ├── PaperUpload.tsx            # 上传组件
│   │   ├── ChatInterface.tsx          # 对话界面
│   │   ├── ComparisonTable.tsx        # 对比表格
│   │   ├── SynthesisView.tsx          # 综述展示
│   │   └── CitationCard.tsx           # 引用卡片
│   ├── lib/
│   │   └── api.ts                     # API 调用封装
│   ├── Dockerfile
│   └── package.json
└── docs/                              # 文档
    ├── architecture.md                # 架构设计文档
    ├── agent_design.md                # Agent 设计文档
    ├── evaluation.md                  # 评估方案
    └── interview_notes.md             # 面试讲稿
```

---

## 八、风险评估与应对

| 风险 | 影响 | 应对方案 |
|------|------|---------|
| Marker 解析效果不理想 | 论文结构提取不准 | MVP 先用 Marker，Day 10 评估效果；如不理想，降级为 PyMuPDF + 自研启发式规则 |
| Next.js 学习曲线陡峭 | 前端进度延迟 | 先用 Streamlit 验证核心功能（Day 5-6），Next.js 可以边学边写，AI 辅助生成组件代码 |
| LLM API 成本高 | 开发阶段费用超支 | 开发期用 Claude Haiku（便宜），测试核心功能；演示和评估时用 Sonnet |
| 多 Agent 并行复杂 | Coordinator 调度出错 | 先用串行方式实现（Day 7-9），稳定后再并行化（Day 11） |
| 服务器资源不足 | 部署困难 | 先用 Docker Compose 本地跑通，服务器部署放在 Week 4 |

---

## 九、参考资料

### GitHub 项目
- [GPT-Researcher](https://github.com/assafelovic/gpt-researcher) — 多 Agent 研究管道，引用溯源
- [SPD-RAG](https://github.com/NebulAICompany/SPD-RAG) — Per-Document Sub-Agent 架构
- [Anything-LLM](https://github.com/Mintplex-Labs/anything-llm) — 全栈 AI 应用工程参考
- [CrewAI](https://github.com/joaomdmoura/crewAI) — 角色化多 Agent 框架

### 学术论文
- [SPD-RAG: Sub-Agent Per Document Retrieval-Augmented Generation](https://arxiv.org/abs/2603.08329) — 2026 年 3 月
- [Agentic Retrieval-Augmented Generation: A Survey](https://arxiv.org/abs/2501.09136) — Agentic RAG 综述
- [ReAct: Synergizing Reasoning and Acting in Language Models](https://arxiv.org/abs/2210.03629) — ReAct 原始论文

### 技术博客
- [The best open source frameworks for building AI agents in 2026](https://www.firecrawl.dev/blog/best-open-source-agent-frameworks)
- [Best LangChain Alternatives 2025](https://latenode.com/blog/platform-comparisons-alternatives/automation-platform-comparisons/best-langchain-alternatives-2025-top-12-frameworks-compared)

---

*Plan 版本: v1.0*
*创建日期: 2026-05-23*
*下一步: 确认计划后，开始生成项目脚手架代码*
