# AI Agent 与 Function Calling

## 什么是 AI Agent

AI Agent（智能体）是在大语言模型基础上，具备**自主规划、工具调用、多步执行**能力的 AI 系统。

与普通 Chatbot 的区别：

| | Chatbot | Agent |
|--|---------|-------|
| 交互方式 | 单轮/多轮对话 | 自主规划 + 执行 |
| 能力边界 | 仅语言生成 | 可调用外部工具 |
| 任务复杂度 | 简单问答 | 复杂多步任务 |
| 示例 | 「什么是 RAG？」 | 「帮我查天气，然后发邮件通知」 |

## Agent 核心组件

```
┌─────────────────────────────────────┐
│              Agent                   │
│  ┌─────────┐  ┌──────────────────┐  │
│  │  LLM    │  │  Memory（记忆）   │  │
│  │（大脑）  │  │  短期 + 长期      │  │
│  └─────────┘  └──────────────────┘  │
│  ┌─────────┐  ┌──────────────────┐  │
│  │Planning │  │  Tools（工具）    │  │
│  │（规划）  │  │  搜索/API/代码等  │  │
│  └─────────┘  └──────────────────┘  │
└─────────────────────────────────────┘
```

### 1. LLM（推理引擎）
负责理解任务、制定计划、决定调用哪个工具。

### 2. Memory（记忆）
- **短期记忆**：当前对话上下文（Context Window 内）
- **长期记忆**：向量数据库存储的历史信息（类似本项目 conversations 表）

### 3. Planning（规划）
- **ReAct**：Reasoning + Acting，交替推理和行动
- **Plan-and-Execute**：先制定完整计划，再逐步执行

### 4. Tools（工具）
Agent 可以调用的外部能力：
- 搜索引擎（Google、Bing）
- 数据库查询（SQL）
- API 调用（天气、邮件、日历）
- 代码执行（Python REPL）
- 文件读写

## Function Calling（函数调用）

OpenAI 率先提出，现已成为行业标准。LLM 输出结构化的函数调用请求，由应用程序执行后返回结果。

### 工作流程

```
1. 定义可用函数（名称、描述、参数 schema）
2. 用户提问
3. LLM 判断是否需要调用函数，输出：
   {
     "name": "get_weather",
     "arguments": {"city": "北京"}
   }
4. 应用程序执行函数，返回结果
5. LLM 基于结果生成最终回答
```

### 代码示例

```python
tools = [
    {
        "type": "function",
        "function": {
            "name": "search_knowledge_base",
            "description": "在知识库中搜索相关信息",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "搜索关键词"},
                    "source": {"type": "string", "description": "学科类别"}
                },
                "required": ["query"]
            }
        }
    }
]

response = client.chat.completions.create(
    model="qwen-plus",
    messages=[{"role": "user", "content": "AI课程有哪些阶段？"}],
    tools=tools
)
```

## ReAct 框架

ReAct（Reasoning and Acting）是最经典的 Agent 框架：

```
Thought: 用户问AI课程阶段，我需要搜索知识库
Action: search_knowledge_base(query="AI课程阶段", source="ai")
Observation: 找到9个阶段：大模型语言基础、机器学习...
Thought: 我已经找到了完整信息，可以回答用户
Action: Finish
Answer: AI课程共9个阶段，分别是...
```

LangChain 提供 `AgentExecutor` 封装 ReAct 循环。

## LangChain Agent 开发

```python
from langchain.agents import create_react_agent, AgentExecutor
from langchain.tools import Tool

# 定义工具
tools = [
    Tool(
        name="RAG搜索",
        func=rag_system.generate_answer,
        description="在AI课程知识库中搜索答案"
    ),
    Tool(
        name="MySQL查询",
        func=bm25_search.search,
        description="在FAQ数据库中精确匹配问题"
    )
]

# 创建 Agent
agent = create_react_agent(llm, tools, prompt)
executor = AgentExecutor(agent=agent, tools=tools, verbose=True)

# 执行
result = executor.invoke({"input": "AI课程第五阶段是什么？"})
```

## 多 Agent 协作

复杂任务可拆分为多个专职 Agent：

```
用户任务
    ↓
Router Agent（路由）→ 判断任务类型
    ↓
Research Agent（检索）→ 搜索知识库
Writing Agent（写作）→ 生成报告
Review Agent（审核）→ 检查质量
    ↓
最终输出
```

框架：AutoGen、CrewAI、LangGraph

## LangGraph

LangChain 推出的 Agent 编排框架，用**有向图**定义 Agent 工作流：

```
[开始] → [查询分类] → [RAG检索] → [生成答案] → [结束]
                ↓ 通用知识
           [直接LLM回答] → [结束]
```

支持条件分支、循环、人工介入（Human-in-the-loop）。

## Agent  vs  RAG

| | RAG | Agent |
|--|-----|-------|
| 核心 | 检索 + 生成 | 规划 + 工具调用 |
| 适合 | 知识问答 | 复杂任务自动化 |
| 复杂度 | 低 | 高 |
| 可靠性 | 较高 | 需要更多调试 |

**最佳实践**：RAG 作为 Agent 的一个 Tool，Agent 负责决策何时检索、何时直接回答。

## 本项目与 Agent 的关系

当前 EduRAG 系统是 **RAG + BM25 混合架构**，已具备 Agent 的基础组件：

- LLM：通义千问
- Memory：MySQL conversations 表（5轮历史）
- Tool（可扩展）：BM25 搜索、RAG 检索、向量搜索
- 查询分类：自动路由到不同处理路径

**升级方向**：用 LangGraph 将现有流程重构为 Agent 工作流，支持更复杂的多步任务。

## 学习路径

1. 掌握 Function Calling 基础（OpenAI / DashScope API）
2. 学习 LangChain Agent 和 Tool 定义
3. 理解 ReAct 推理-行动循环
4. 实践 LangGraph 工作流编排
5. 了解 Multi-Agent 协作框架（CrewAI / AutoGen）

## 就业方向

Agent 开发是当前大模型应用开发的热门方向，岗位要求：
- 熟悉 LangChain / LlamaIndex / LangGraph
- 掌握 Function Calling 和 Tool 设计
- 了解 ReAct、Plan-and-Execute 等 Agent 范式
- 具备 RAG + Agent 结合的系统设计能力
