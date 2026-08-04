# 智能企业知识问答助手 - 项目技术架构说明

## 一、项目整体技术架构

### 1.1 架构总览

本项目采用**分层架构**设计，基于LangChain框架，全程使用**LCEL（LangChain Expression Language）**编排工作流，严格遵循Runnable协议，使用管道符`|`和`RunnableLambda`构建所有链路。

```
┌─────────────────────────────────────────────────────────┐
│                    Streamlit Web界面                     │
│  (聊天对话框 / 文档上传 / 侧边栏配置 / 历史展示)         │
├─────────────────────────────────────────────────────────┤
│                   RAG问答主控制器                        │
│  (智能路由 / RAG链 / Agent链 / 记忆管理 / 数据持久化)    │
├─────────────────────────────────────────────────────────┤
│           LCEL工作流编排层（核心）                        │
│  ┌──────────┐  ┌──────────┐  ┌──────────────────────┐  │
│  │  RAG检索链│  │ Agent工具链│  │ 记忆+持久化处理链   │  │
│  └──────────┘  └──────────┘  └──────────────────────┘  │
├─────────────────────────────────────────────────────────┤
│                    数据存储层                            │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │ Chroma向量库  │  │ SQLite数据库 │  │  文件系统     │  │
│  │ (文档向量)    │  │ (对话历史)   │  │ (上传文档)    │  │
│  └──────────────┘  └──────────────┘  └──────────────┘  │
└─────────────────────────────────────────────────────────┘
```

### 1.2 技术栈清单

| 层级 | 技术选型 | 说明 |
|------|----------|------|
| 前端界面 | Streamlit | 快速构建Web交互界面 |
| 核心框架 | LangChain + LCEL | 大语言模型应用框架，表达式语言编排 |
| 大语言模型 | DeepSeek（兼容OpenAI API） | 对话生成与工具调用 |
| 嵌入模型 | DeepSeek Embedding | 文本向量化 |
| 向量数据库 | ChromaDB | 本地向量存储与检索 |
| 关系型数据库 | SQLite | 对话历史持久化 |
| 文档处理 | PyPDF + RecursiveCharacterTextSplitter | PDF加载 + 文本分块 |

---

## 二、核心功能模块详解

### 2.1 模块一：本地文档问答（RAG）

**文件：** `vector_store.py` + `rag_assistant.py`

**功能描述：**
- 支持PDF/TXT格式本地文档上传加载
- 自动文本分割（基于递归字符分割器）
- 使用DeepSeek Embeddings向量化
- 持久化存储到Chroma向量数据库
- 基于相似度检索的精准问答

**LCEL RAG链构建（关键代码）：**
```python
# 使用RunnableParallel并行执行检索和透传
self.rag_chain = (
    RunnableParallel({
        "context": RunnableLambda(lambda x: x["question"]) | retriever | RunnableLambda(format_docs),
        "question": RunnableLambda(lambda x: x["question"]),
        "chat_history": RunnableLambda(lambda x: x.get("chat_history", [])),
    })
    | rag_prompt
    | self.llm
    | StrOutputParser()
)
```

**工作流程：**
```
用户问题 → 文本向量化 → 向量相似度检索 → Top-K文档片段 
        → 拼接上下文 → LLM生成回答 → 返回结果
```

---

### 2.2 模块二：自定义Agent工具

**文件：** `custom_tools.py`

**功能描述：**
- 集成2个自定义Tool：实时时间查询工具、简易数学计算器工具
- 遵循LangChain BaseTool规范
- Agent自主判断问题类型，主动调用对应工具
- 支持Pydantic参数校验

**工具清单：**

| 工具名称 | 类名 | 功能描述 |
|----------|------|----------|
| time_query | TimeQueryTool | 查询当前日期、时间、星期几 |
| math_calculator | MathCalculatorTool | 执行基本数学运算（+、-、*、/、括号等） |

**智能路由逻辑：**
- 先检索知识库，有相关内容则走RAG链路
- 知识库无相关内容时，走Agent+工具链路
- Agent根据问题类型自主选择调用工具

---

### 2.3 模块三：对话历史记忆管理

**文件：** `memory.py`

**功能描述：**
- 搭载对话记忆组件，记住用户前文提问
- 支持多会话管理，每个会话独立记忆
- 可配置最大消息数，防止上下文过长
- 完全兼容LCEL，通过RunnableLambda集成到链路中

**核心类：**
- `InMemoryChatHistory`：内存对话历史，实现BaseChatMessageHistory接口
- `SessionMemoryManager`：会话记忆管理器，多会话管理
- `create_memory_runnable()`：创建记忆读取Runnable
- `create_save_memory_runnable()`：创建记忆保存Runnable

**记忆在LCEL中的使用方式：**
```python
# 将对话历史注入输入
memory_runnable = create_memory_runnable(session_id, memory_manager)
chain = memory_runnable | prompt | llm | output_parser
```

---

### 2.4 模块四：轻量化数据库存储

**文件：** `database.py`

**功能描述：**
- 基于SQLite关系型数据库
- 实现完整的数据增/查读写操作
- 专门持久存储用户历史提问记录
- 支持按会话ID查询、获取所有会话、删除会话

**数据表结构（chat_history）：**

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER | 主键，自增 |
| session_id | TEXT | 会话ID |
| user_question | TEXT | 用户问题 |
| ai_answer | TEXT | AI回答 |
| source_type | TEXT | 答案来源类型 |
| create_time | TIMESTAMP | 创建时间 |

**核心API：**
- `add_chat_record()`：添加对话记录（增）
- `get_chat_history()`：查询会话历史（查）
- `get_all_sessions()`：获取所有会话列表
- `delete_session()`：删除指定会话
- `get_recent_questions()`：获取最近提问

---

### 2.5 模块五：Streamlit Web界面

**文件：** `app.py`

**功能描述：**
- 基础聊天对话框（必备功能）
- 文档上传组件（支持PDF/TXT）
- 侧边知识库配置栏
- 历史提问展示区
- 会话管理（新建/清空/切换）

**界面布局：**
```
┌───────────────┬──────────────────────────────────┐
│  ⚙️ 知识库配置  │  🤖 智能企业知识问答助手           │
│  ───────────  │  ─────────────────────────        │
│  📊 统计信息   │                                  │
│  📁 文档上传   │         聊天对话区域               │
│  ⚠️ 危险操作   │                                  │
│  💬 会话管理   │                                  │
│  📜 历史提问   │  ┌──────────────────────────┐    │
│               │  │  用户输入框               │    │
│               │  └──────────────────────────┘    │
└───────────────┴──────────────────────────────────┘
```

---

## 三、分阶段开发步骤（由简到难）

### 阶段一：基础环境搭建（难度：★☆☆☆☆）

**目标：** 搭建项目基础框架和依赖环境

**步骤：**
1. 创建项目目录结构
2. 编写`requirements.txt`依赖清单
3. 配置`.env`环境变量模板
4. 安装所有依赖包

**产出：** 可运行的Python环境

---

### 阶段二：文档处理与向量库（难度：★★☆☆☆）

**目标：** 实现文档加载、分割、向量化存储

**步骤：**
1. 实现`DocumentProcessor`类（文档加载+分割）
2. 实现`VectorStoreManager`类（向量存储+检索）
3. 支持PDF/TXT两种格式
4. 测试文档入库和检索功能

**产出：** 可独立运行的向量数据库模块

---

### 阶段三：自定义工具开发（难度：★★☆☆☆）

**目标：** 开发2个自定义Agent工具

**步骤：**
1. 实现`TimeQueryTool`（实时时间查询）
2. 实现`MathCalculatorTool`（数学计算器）
3. 遵循LangChain BaseTool规范
4. 添加Pydantic参数校验
5. 编写工具工厂函数

**产出：** 可被Agent调用的自定义工具集

---

### 阶段四：对话记忆管理（难度：★★☆☆☆）

**目标：** 实现对话记忆组件

**步骤：**
1. 实现`InMemoryChatHistory`内存历史类
2. 实现`SessionMemoryManager`会话管理器
3. 创建`create_memory_runnable()` LCEL组件
4. 支持多会话独立管理
5. 添加最大消息数限制

**产出：** 可集成到LCEL链的记忆组件

---

### 阶段五：RAG问答链（LCEL）（难度：★★★☆☆）

**目标：** 使用LCEL构建RAG检索增强生成链

**步骤：**
1. 设计RAG系统提示词
2. 使用`RunnableParallel`并行执行检索和透传
3. 使用管道符`|`串联：检索 → 提示词 → LLM → 解析器
4. 集成对话历史记忆
5. 测试RAG问答效果

**产出：** 基于LCEL的RAG问答链

---

### 阶段六：Agent工具链（难度：★★★☆☆）

**目标：** 构建带工具调用能力的Agent

**步骤：**
1. 设计Agent系统提示词
2. 使用`create_tool_calling_agent`创建Agent
3. 创建`AgentExecutor`执行器
4. 集成自定义工具
5. 测试工具自动调用

**产出：** 带工具调用能力的Agent链

---

### 阶段七：智能路由与整合（难度：★★★★☆）

**目标：** 整合RAG与Agent，实现智能路由

**步骤：**
1. 实现智能路由逻辑：RAG优先，工具兜底
2. 构建`RAGAssistant`主控制器类
3. 集成所有模块（向量库、工具、记忆、数据库）
4. 实现完整的`ask()`问答接口
5. 异常处理与降级机制

**产出：** 完整的RAG助手核心类

---

### 阶段八：SQLite持久化（难度：★★☆☆☆）

**目标：** 实现对话历史持久化存储

**步骤：**
1. 设计`chat_history`数据表结构
2. 实现`ChatHistoryDB`数据库类
3. 实现增/查完整读写操作
4. 在问答流程中集成数据库
5. 测试数据持久化效果

**产出：** SQLite历史记录存储模块

---

### 阶段九：Streamlit Web界面（难度：★★★☆☆）

**目标：** 构建可视化Web交互界面

**步骤：**
1. 实现基础聊天对话框
2. 实现文档上传组件
3. 实现侧边知识库配置栏
4. 实现历史提问展示区
5. 集会话管理功能
6. 美化界面与交互体验

**产出：** 完整的Streamlit Web应用

---

## 四、LCEL编排规范说明

### 4.1 核心原则

1. **全程使用LCEL**：所有链路使用管道符`|`和Runnable组件构建
2. **禁止旧Chain**：不使用`LLMChain`、`RetrievalQA`等过时Chain类
3. **Runnable协议**：所有组件遵循Runnable接口规范
4. **组合优先**：使用`RunnableParallel`、`RunnableBranch`等组合子

### 4.2 常用LCEL组件

| 组件 | 用途 |
|------|------|
| `RunnableLambda` | 将函数转换为Runnable |
| `RunnableParallel` | 并行执行多个Runnable |
| `RunnablePassthrough` | 透传输入数据 |
| `RunnableBranch` | 条件分支路由 |
| `ChatPromptTemplate` | 聊天提示词模板 |
| `StrOutputParser` | 字符串输出解析器 |

### 4.3 链路示例

**RAG链：**
```python
chain = (
    RunnableParallel({
        "context": retriever | format_docs,
        "question": RunnablePassthrough(),
    })
    | prompt
    | llm
    | StrOutputParser()
)
```

**带记忆的链：**
```python
chain = (
    memory_runnable  # 注入chat_history
    | prompt
    | llm
    | StrOutputParser()
)
```

---

## 五、项目文件结构

```
enterprise-rag-assistant/
├── app.py                  # Streamlit Web界面
├── rag_assistant.py        # RAG助手主控制器（LCEL编排）
├── vector_store.py         # 文档处理与向量数据库
├── custom_tools.py         # 自定义Agent工具
├── memory.py               # 对话记忆管理
├── database.py             # SQLite数据库
├── requirements.txt        # Python依赖包清单
├── .env.example            # 环境变量示例
├── README.md               # 项目说明文档
├── data/                   # 示例数据目录
├── uploads/                # 文档上传目录
└── db/                     # 数据库目录
    ├── chroma/             # Chroma向量数据库
    └── chat_history.db     # SQLite数据库文件
```

---

## 六、快速启动指南

### 6.1 安装依赖

```bash
pip install -r requirements.txt
```

### 6.2 配置环境变量

```bash
# 复制.env.example为.env
# 编辑.env，填入你的DEEPSEEK_API_KEY
cp .env.example .env
```

**配置说明：**
- `OPENAI_API_KEY`：填入你的 DeepSeek API Key
- `OPENAI_API_BASE`：DeepSeek API 地址（默认 `https://api.deepseek.com/v1`）
- `LLM_MODEL_NAME`：对话模型名称（默认 `deepseek-chat`）
- `EMBEDDING_MODEL_NAME`：嵌入模型名称（默认 `deepseek-embedding`）

### 6.3 启动Web界面

```bash
streamlit run app.py
```

### 6.4 使用流程

1. 打开浏览器访问Streamlit界面
2. 在侧边栏上传PDF/TXT文档到知识库
3. 在聊天框输入问题，开始问答
4. 查看回答来源标签，了解答案来自知识库还是工具
5. 在侧边栏查看历史提问记录
