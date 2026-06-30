# OpenManus-rag 项目解析文档

> 本文档由代码静态分析自动生成，用于梳理 `OpenManus-rag` 项目的整体架构、模块职责、核心执行流程与运行方式。

---

## 一、项目概述

`OpenManus-rag` 是基于开源项目 **OpenManus**（来自 MetaGPT 团队 / FoundationAgents）的二次开发版本。它是一个**通用型 AI Agent 框架**，核心理念是：**不需要邀请码即可实现 Manus 的能力**。

### 定位

一个能够解决任意任务的通用 AI 助手，具备：

- 多工具调用（Python 执行、浏览器自动化、网页搜索、文件编辑、人机交互等）
- ReAct（Reasoning + Acting）推理循环
- 多 Agent 协作（PlanningFlow 规划流程）
- MCP（Model Context Protocol）协议支持
- 知识库（RAG 雏形）注入提示词

### 技术栈

| 维度         | 技术                                                            |
| ------------ | --------------------------------------------------------------- |
| 语言         | Python 3.12                                                     |
| 异步框架     | asyncio                                                         |
| LLM 接入     | OpenAI 兼容 API（支持 Azure / Bedrock / Ollama / DashScope 等） |
| Web 服务     | FastAPI + Uvicorn                                               |
| 数据校验     | Pydantic v2                                                     |
| 日志         | Loguru                                                          |
| 浏览器自动化 | Playwright + browser-use                                        |
| 包管理       | uv（推荐）/ pip                                                 |

---

## 二、目录结构

```
OpenManus-rag/
├── main.py                  # 【主入口】运行 Manus agent（CLI 交互）
├── app.py                   # FastAPI Web 服务入口（带前端 UI）
├── run_flow.py              # 多 Agent 规划流程入口（PlanningFlow）
├── run_mcp.py               # MCP 客户端 Agent 入口
├── run_mcp_server.py        # MCP 服务端启动脚本
├── sandbox_main.py          # 沙箱执行入口
├── setup.py                 # 打包配置
├── requirements.txt         # 依赖清单
│
├── app/                     # ★ 核心代码包
│   ├── config.py            # 全局配置加载（单例 Config）
│   ├── llm.py               # LLM 封装（多供应商、token 计数、重试）
│   ├── schema.py            # 数据模型（Message / Memory / ToolCall）
│   ├── logger.py            # 日志配置
│   ├── exceptions.py        # 自定义异常
│   ├── bedrock.py           # AWS Bedrock 客户端封装
│   │
│   ├── agent/               # ★ Agent 实现（继承链）
│   │   ├── base.py          #   BaseAgent（抽象基类，状态机 + 执行循环）
│   │   ├── react.py         #   ReActAgent（think + act 两步）
│   │   ├── toolcall.py      #   ToolCallAgent（工具调用核心逻辑）
│   │   ├── manus.py         #   Manus（主力 Agent，集成全套工具）
│   │   ├── browser.py       #   BrowserContextHelper（浏览器上下文助手）
│   │   ├── data_analysis.py #   DataAnalysis（数据分析 Agent）
│   │   ├── mcp.py           #   MCPAgent（MCP 协议 Agent）
│   │   ├── swe.py           #   SWEAgent（软件工程 Agent）
│   │   └── sandbox_agent.py #   SandboxAgent（沙箱 Agent）
│   │
│   ├── tool/                # ★ 工具集
│   │   ├── base.py          #   BaseTool / ToolResult 基类
│   │   ├── tool_collection.py # ToolCollection（工具集合管理）
│   │   ├── python_execute.py#   Python 代码执行
│   │   ├── web_search.py    #   网页搜索（多引擎 + 回退）
│   │   ├── browser_use_tool.py # 浏览器自动化
│   │   ├── str_replace_editor.py # 文件编辑（字符串替换）
│   │   ├── bash.py          #   Bash 命令执行
│   │   ├── planning.py      #   规划工具（PlanningTool）
│   │   ├── terminate.py     #   终止工具（结束任务）
│   │   ├── ask_human.py     #   人机交互（询问用户）
│   │   ├── mcp.py           #   MCP 客户端工具
│   │   ├── crawl4ai.py      #   网页爬取
│   │   ├── create_chat_completion.py
│   │   ├── search/          #   搜索引擎实现（Google/Baidu/Bing/DuckDuckGo）
│   │   ├── sandbox/         #   沙箱工具集
│   │   └── chart_visualization/ # 数据可视化工具
│   │
│   ├── flow/                # ★ 执行流程
│   │   ├── base.py          #   BaseFlow（多 Agent 流程基类）
│   │   ├── flow_factory.py  #   流程工厂
│   │   └── planning.py      #   PlanningFlow（基于计划的任务执行）
│   │
│   ├── prompt/              # ★ 提示词模板
│   │   ├── manus.py         #   Manus 系统提示词 + 知识库加载
│   │   ├── toolcall.py      #   工具调用提示词
│   │   ├── browser.py       #   浏览器提示词
│   │   ├── planning.py      #   规划提示词
│   │   └── ...
│   │
│   ├── knowledge/            # ★ RAG 检索模块
│   │   ├── __init__.py      #   导出 format_knowledge_context
│   │   └── retriever.py     #   BM25 检索器（切块/分词/索引/热更新）
│   ├── mcp/                 # MCP 协议服务端
│   │   └── server.py        #   FastMCP 服务器
│   ├── sandbox/             # 代码沙箱
│   ├── daytona/             # Daytona 远程沙箱
│   └── utils/               # 工具函数
│
├── config/                  # ★ 配置文件目录
│   ├── config.toml          #   当前生效配置（DashScope / kimi-k2.6）
│   ├── config.example.toml  #   配置示例（Anthropic）
│   ├── config.example-model-*.toml # 各供应商示例（azure/ollama/google/...）
│   └── mcp.example.json     #   MCP 服务器示例配置
│
├── knowledge/               # ★ 知识库（RAG）
│   └── travel_tools.txt     #   携程机票查询知识（URL 拼接方法）
│
├── templates/               # Web 前端模板（index.html）
├── static/                  # Web 静态资源
├── logs/                    # 运行日志输出目录
├── workspace/               # Agent 工作区（文件操作默认目录）
├── cases/                   # 测试用例
├── tests/                   # 单元测试
├── examples/                # 示例代码
└── .venv/                   # 虚拟环境
```

---

## 三、核心架构

### 3.1 Agent 继承体系

```
BaseAgent (app/agent/base.py)
  │  抽象基类，定义状态机（IDLE→RUNNING→FINISHED/ERROR）
  │  实现 run() 主循环（基于步数 max_steps）
  │  管理 Memory、LLM、状态转换
  │
  └── ReActAgent (app/agent/react.py)
        │  实现 think() → act() 的两步范式
        │  step() = think() + act()
        │
        └── ToolCallAgent (app/agent/toolcall.py)
              │  核心工具调用逻辑
              │  think(): 调用 LLM ask_tool() 决定使用哪些工具
              │  act():   执行工具，处理 ToolResult，处理 base64 截图
              │  管理特殊工具（Terminate）、卡死检测（is_stuck）
              │
              ├── Manus (app/agent/manus.py)        ← 主力 Agent
              ├── DataAnalysis (data_analysis.py)
              ├── SWEAgent (swe.py)
              └── MCPAgent (mcp.py)
```

### 3.2 核心执行流程（以 main.py 为例）

```
用户输入 prompt
    │
    ▼
Manus.create()  ── 异步工厂方法
    │  ├── 实例化 Manus
    │  └── initialize_mcp_servers()  ── 连接配置的 MCP 服务器
    │
    ▼
agent.run(prompt)
    │
    ▼
BaseAgent.run()  循环（最多 max_steps 步）
    │  每一步调用 step()
    │
    ▼
ReActAgent.step() = think() + act()
    │
    ├──► think():
    │      构造 messages（system_prompt + 历史 + next_step_prompt）
    │      调用 llm.ask_tool(tools=available_tools.to_params())
    │      LLM 返回 tool_calls（选择要执行的工具）
    │      把 assistant 消息写入 memory
    │
    └──► act():
           遍历 tool_calls
           调用 execute_tool() → ToolCollection.execute()
           工具返回 ToolResult（output / error / base64_image）
           把 tool 消息写入 memory
           检测特殊工具（terminate → state=FINISHED）
    │
    ▼
循环直到 FINISHED 或达到 max_steps
    │
    ▼
cleanup()  ── 清理浏览器、断开 MCP 连接
```

### 3.3 配置系统（单例模式）

`app/config.py` 的 `Config` 类采用**双重检查锁的单例模式**：

- 启动时读取 `config/config.toml`（若不存在则用 `config.example.toml`）
- 用 Pydantic 模型校验配置（`LLMSettings`、`BrowserSettings`、`SearchSettings`、`SandboxSettings`、`DaytonaSettings`、`MCPSettings` 等）
- 全局通过 `from app.config import config` 访问
- **关键特性**：`api_key` 优先读配置文件，否则回退环境变量 `DASHSCOPE_API_KEY`

### 3.4 LLM 封装（app/llm.py）

`LLM` 类是所有模型的统一入口，特点：

- **单例缓存**：`_instances` 字典按 `config_name` 缓存实例
- **多供应商**：根据 `api_type` 选择 `AsyncOpenAI` / `AsyncAzureOpenAI` / `BedrockClient`
- **三个核心方法**：
  - `ask()`：纯文本问答（支持流式）
  - `ask_tool()`：带工具调用的问答（Agent 决策用）
  - `ask_with_images()`：多模态（视觉）问答
- **Token 管理**：内置 `TokenCounter`，精确计算文本/图像/工具调用的 token 数，支持 `max_input_tokens` 限制
- **重试机制**：tenacity 指数退避（最多 6 次），但 `TokenLimitExceeded` 不重试
- **视觉模型识别**：`MULTIMODAL_MODELS` 列表判断是否支持图像

### 3.5 工具系统

所有工具继承 `BaseTool`，统一接口：

```python
async def execute(self, **kwargs) -> ToolResult
def to_param(self) -> dict   # 转成 OpenAI function-calling 格式
```

`ToolCollection` 管理多个工具，提供：

- `to_params()`：批量转成 LLM 可用的工具描述
- `execute(name, tool_input)`：按名执行
- `add_tool()` / `add_tools()`：动态添加（MCP 工具热加载）

**Manus 默认工具集**（`app/agent/manus.py`）：
| 工具 | 功能 |
|------|------|
| `PythonExecute` | 执行 Python 代码（多进程隔离 + 超时） |
| `BrowserUseTool` | 浏览器自动化（基于 browser-use） |
| `WebSearch` | 网页搜索（多引擎 + 自动回退） |
| `StrReplaceEditor` | 文件读取/编辑（字符串替换） |
| `AskHuman` | 向用户提问 |
| `Terminate` | 结束任务（特殊工具） |

### 3.6 知识库 RAG 机制（详细）

本项目的核心亮点之一是一套**轻量级、零外部依赖的 BM25 检索增强生成（RAG）**，实现位于 [app/knowledge/retriever.py](file:///Users/zhoukongcheng/project/OpenManus-rag/app/knowledge/retriever.py)，并通过 [app/agent/manus.py](file:///Users/zhoukongcheng/project/OpenManus-rag/app/agent/manus.py) 的 `think()` 动态注入。

> 设计演进：早期版本通过 `app/prompt/manus.py` 的 `_load_knowledge_base()` 把**整个知识库全量塞进 `SYSTEM_PROMPT`**（并转义 `{}` 避免与 `str.format()` 冲突）。现已废弃该方案，改为**按 query 动态检索 top-k 片段注入 `next_step_prompt`**，省 token 且相关性更高（见 [app/prompt/manus.py](file:///Users/zhoukongcheng/project/OpenManus-rag/app/prompt/manus.py) 顶部注释）。

#### 3.6.1 整体数据流

```
knowledge/*.txt/*.md（知识源文件）
        │
        ▼  启动/热更新时
_split_chunks()  ── 切分为 (title, body) 块
        │
        ▼
_tokenize()      ── 中英文混合分词 → token 列表
        │
        ▼
BM25Plus 索引    ── rank_bm25 构建（不可用时退化为 token overlap）
        │
        ▼  运行时检索
Manus.think()    ── 取 memory 中第一条 USER 消息作为 query
        │
        ├── _extract_user_query()       ── 提取原始任务
        ├── _retrieve_knowledge_for_current_task()
        │       └── format_knowledge_context(query, top_k=3, max_tokens=2000)
        │              ├── retrieve()    ── BM25 打分 + overlap 兜底 + token 预算截断
        │              └── format_context() ── 拼装为带分隔标记的参考文本
        │
        ▼  拼接到 next_step_prompt 尾部
ToolCallAgent.think()  ── 调用 LLM.ask_tool() 决策工具
```

#### 3.6.2 知识源与切分策略（Chunking）

知识库位于 [knowledge/](file:///Users/zhoukongcheng/project/OpenManus-rag/knowledge/) 目录，扫描 `*.txt` 与 `*.md`，当前文件为 [knowledge/travel_tools.txt](file:///Users/zhoukongcheng/project/OpenManus-rag/knowledge/travel_tools.txt)（携程机票 URL 拼接方法 + 城市代码）。

切分函数 `_split_chunks(content, source_name)` 按优先级采用三种策略：

| 优先级 | 切分依据            | 说明                                                                                           |
| ------ | ------------------- | ---------------------------------------------------------------------------------------------- |
| 1      | markdown `## ` 标题 | 以 `## ` 开头的行作为块边界，标题取该行去除 `#` 后的文本；末尾补一个 `len(lines)` 作为收尾边界 |
| 2      | `=====` 分隔线      | 匹配 `^={5,}\s*$` 的行作为分隔，块标题取该块内首个非空非分隔行                                 |
| 3      | 整文件一块          | 上述都不命中时，整个文件作为一个 chunk                                                         |

切分后每个 chunk 记录为三元组 `(source, title, body)`，其中 `source` 是文件名。

当前 `travel_tools.txt` 采用 `=====` 分隔线 + `## ` 标题混合写法，会被优先级 1（`## ` 标题）命中，切出「情况1：查询机票」「情况2：（待补充）」等块。

#### 3.6.3 分词器（中英文混合，无 jieba 依赖）

`_tokenize(text)` 的设计针对「URL 代码 + 中文描述」混合场景：

1. 全文转小写
2. **英文/数字/URL 片段**：正则 `[a-z0-9]+` 抽取词项（如 `flights`、`ctrip`、`sha`、`2026`）
3. **中文 bigram**：用正则 `[\u4e00-\u9fff]` 抽取所有汉字，做 2 字符滑动窗口（如「查询机票」→「查询」「询机」「机票」）
4. **中文单字兜底**：再把所有单字加入 token，避免短查询漏召（如查询「机票」时 bigram 缺失也能靠单字匹配）

不依赖 jieba，纯正则实现，启动快、零外部模型。

#### 3.6.4 索引构建（BM25 选型与优雅退化）

```python
try:
    from rank_bm25 import BM25Plus as _BM25   # 首选
except ImportError:
    try:
        from rank_bm25 import BM25Okapi as _BM25  # 次选
    except ImportError:
        _BM25_AVAILABLE = False               # 退化：token overlap
```

**为什么优先 `BM25Plus` 而非 `BM25Okapi`**：

- `BM25Okapi` 的 idf 公式 `log((N-n+0.5)/(n+0.5))` 在小语料（如 N=2, n=1）下会退化为 0，导致所有片段得分相同无法排序。
- `BM25Plus` 的 idf 公式 `log((N+1)/n)` 对 n≥1 恒为正，规避了小语料失效问题。
- 这正是本项目知识库（文件少、片段少）场景的关键选型考量。

索引构建：`self._tokenized = [_tokenize(f"{title} {body}") for ...]`，即把标题与正文拼在一起分词，让标题关键词也参与匹配。

#### 3.6.5 检索与打分（retrieve）

`retrieve(query, top_k=3, max_tokens=2000)` 流程：

1. **触发懒加载/热更新** `_maybe_reload()`
2. **query 分词**：同 3.6.3 的 `_tokenize`
3. **打分**：
   - BM25 可用时：`scores = self._bm25.get_scores(q_tokens)`
   - **兜底机制**：若所有 BM25 得分都 ≤ 0（小语料 idf 集体失效的已知问题），改用 `_overlap_scores()` 计算 query 与每个 chunk 的 token 交集大小作为分数
   - BM25 不可用时：直接用 overlap 打分
4. **排序与过滤**：按分数降序，**剔除分数为 0 的片段**（完全无匹配不召回）
5. **token 预算控制**：
   - 取 `top_k * 2` 个候选（多取一倍以备截断）
   - 逐个累加 `_count_tokens(body)`，超过 `max_tokens`（默认 2000）且已有结果时停止
   - 达到 `top_k`（默认 3）即停止

`_count_tokens` 优先用 `tiktoken`（`cl100k_base` 编码，与 GPT-4/gpt-3.5 对齐），不可用时退化为「字符数 ≈ token 数」估算。

#### 3.6.6 热更新与单例

`KnowledgeRetriever` 采用**双重检查锁的单例模式**（`__new__` + `_lock`），模块级实例 `_retriever = KnowledgeRetriever()`。

**热更新机制** `_maybe_reload()`：

- 计算目录与所有知识文件的 mtime 指纹 `_current_signature()`（取最大 mtime）
- 若指纹与缓存一致且索引存在，直接返回（缓存有效）
- 否则重新读取所有 `*.txt`/`*.md` → 切块 → 分词 → 重建 BM25 索引
- 目录被移除时清空索引

这意味着**运行期间编辑 `knowledge/` 下的文件，下一次 `think()` 检索会自动加载新内容**，无需重启。

#### 3.6.7 注入点（Manus.think 集成）

在 [app/agent/manus.py](file:///Users/zhoukongcheng/project/OpenManus-rag/app/agent/manus.py) 的 `think()` 中：

```python
# 轻量 RAG：按当前任务 query 检索知识库，动态注入 next_step_prompt
knowledge_ctx = self._retrieve_knowledge_for_current_task()
if knowledge_ctx:
    self.next_step_prompt = self.next_step_prompt + knowledge_ctx
```

- **query 来源** `_extract_user_query()`：取 `memory` 中第一条 `Role.USER` 消息（即用户原始任务）。因为 `next_step_prompt` 每步也以 USER 角色注入，所以只取第一条作为稳定 query。
- **注入位置**：拼接到 `next_step_prompt` 末尾（非 `SYSTEM_PROMPT`），每步 think 都会重新检索并注入。
- **检索失败容错**：`_retrieve_knowledge_for_current_task()` 用 try/except 包裹，异常时返回空串，不影响主流程。
- **格式化输出** `format_context()`：用 `=== 知识库参考 ===` / `--- [source] title ---` / `=== 知识库结束 ===` 包裹，明确标注来源。

#### 3.6.8 RAG 设计取舍总结

| 维度      | 方案                          | 理由                                      |
| --------- | ----------------------------- | ----------------------------------------- |
| 检索算法  | BM25Plus（关键词匹配）        | 轻量、无向量库依赖、知识库规模小          |
| 分词      | 正则 bigram + 单字兜底        | 无 jieba 依赖，中英混合够用               |
| embedding | **未采用**                    | 项目无向量数据库，BM25 已满足当前知识规模 |
| 切分      | `##` 标题 / `=====` 分隔线    | 语义边界清晰，优于固定字符数滑窗          |
| 注入位置  | `next_step_prompt`（每步）    | 比 `SYSTEM_PROMPT` 省 token，相关性高     |
| query     | 用户原始任务（固定）          | 简单稳定；未做 query 改写/多轮 query      |
| 热更新    | 目录 mtime 指纹               | 免重启更新知识库                          |
| 兜底      | overlap 打分 / 字符估算 token | 库缺失时优雅降级，不阻断流程              |

**局限与可扩展方向**：当前为纯 BM25 关键词检索，无语义召回；query 取首条用户消息，未做 query 重写或基于对话历史的 query 演进；知识库仅 `*.txt/*.md` 纯文本。若后续知识规模增大或需要语义匹配，可引入向量检索（如 chromadb + sentence-transformers）作为 BM25 的补充或替换，检索接口 `format_knowledge_context()` 已对外稳定暴露，替换实现不影响上层。

---

## 四、运行入口与模式

本项目提供 **4 种运行方式**：

| 入口          | 命令                 | 说明                                                |
| ------------- | -------------------- | --------------------------------------------------- |
| **CLI 模式**  | `python main.py`     | 默认。终端输入 prompt，Manus Agent 执行             |
| **Web 模式**  | `python app.py`      | FastAPI Web 界面，浏览器访问，SSE 实时推送执行过程  |
| **Flow 模式** | `python run_flow.py` | 多 Agent 规划流程（PlanningFlow，先规划再分步执行） |
| **MCP 模式**  | `python run_mcp.py`  | 基于 MCP 协议的 Agent（连接 stdio/sse 服务端）      |

### 当前配置（config/config.toml）

- **LLM**：`kimi-k2.6` via DashScope（阿里云兼容 OpenAI API）
- **视觉模型**：同上
- **搜索引擎**：主引擎 Baidu，回退 DuckDuckGo → Google → Bing
- **浏览器**：非无头模式，带反检测参数
- **Daytona**：远程沙箱已配置（API Key 已填）

---

## 五、数据模型（app/schema.py）

| 模型                    | 职责                                                                   |
| ----------------------- | ---------------------------------------------------------------------- |
| `Message`               | 对话消息（role/content/tool_calls/base64_image），支持工厂方法快速创建 |
| `Memory`                | 消息历史管理（`max_messages=100` 限制）                                |
| `ToolCall` / `Function` | 工具调用结构                                                           |
| `Role`                  | 枚举：system/user/assistant/tool                                       |
| `AgentState`            | 枚举：IDLE/RUNNING/FINISHED/ERROR                                      |
| `ToolChoice`            | 枚举：none/auto/required                                               |

---

## 六、依赖说明（requirements.txt）

核心依赖：

- `openai` ~1.66：LLM 客户端
- `fastapi` + `uvicorn`：Web 服务
- `pydantic` ~2.10：数据校验
- `playwright` + `browser-use`：浏览器自动化
- `tiktoken`：Token 计数
- `tenacity`：重试机制
- `loguru`：日志
- `mcp` ~1.5：MCP 协议
- `crawl4ai` / `beautifulsoup4` / `requests`：网页抓取
- `boto3`：AWS Bedrock
- `daytona-sdk`：Daytona 沙箱

---

## 七、设计亮点

1. **完整的 ReAct + Tool-Calling 范式**：思考-行动分离，工具调用标准化
2. **MCP 协议原生支持**：可作为 MCP 服务端暴露工具，也可作为客户端消费远程工具
3. **沙箱与远程执行**：支持本地 Docker 沙箱、Daytona 远程沙箱
4. **卡死检测**：`is_stuck()` 检测重复响应，自动注入新策略提示
5. **浏览器智能切换**：Manus.think() 中根据是否使用浏览器/截图，动态切换提示词
6. **知识库注入**：轻量 RAG，零成本扩展领域知识
7. **多模态支持**：自动识别视觉模型，处理 base64 截图
8. **完善的错误处理与重试**：tenacity 指数退避，Token 超限优雅降级

---

## 八、使用 uv 运行

### 环境准备

```bash
# 确认已安装 uv
uv --version

# 创建虚拟环境（项目已存在 .venv，可跳过）
uv venv --python 3.12

# 激活环境
source .venv/bin/activate

# 安装依赖
uv pip install -r requirements.txt
```

### 运行

```bash
# 方式 1：直接用 uv run（自动使用 .venv）
uv run main.py

# 方式 2：激活环境后运行
source .venv/bin/activate
python main.py

# 其他模式
uv run app.py          # Web 模式
uv run run_flow.py     # 规划流程模式
uv run run_mcp.py      # MCP 模式
```

### 配置检查

运行前请确保 `config/config.toml` 中的：

- `api_key`：已填写有效的 LLM API Key
- `base_url`：指向正确的 API 端点
- `model`：模型名称正确

---

## 九、总结

`OpenManus-rag` 是一个**结构清晰、功能完整**的通用 AI Agent 框架，具备：

- 🧠 完整的 ReAct 推理循环
- 🔧 丰富的工具生态（代码/浏览器/搜索/文件/MCP）
- 🤖 多 Agent 协作能力（PlanningFlow）
- 📚 知识库增强（RAG）
- 🌐 多供应商 LLM 接入
- 🖥️ CLI / Web 双模式

它适合作为构建自定义 AI Agent 应用的基础框架，也可直接用于自动化任务执行。
