# Prompt 工程

## 什么是 Prompt 工程

Prompt 工程（Prompt Engineering）是设计和优化输入提示词（Prompt）的技术，目的是引导大语言模型（LLM）产生更准确、更可控的输出，而无需修改模型参数。

在大模型应用开发中，Prompt 工程是最低成本、最快速见效的优化手段。

## Prompt 的基本结构

```
[系统指令 System Prompt]   ← 定义模型角色和行为规范
[上下文 Context]           ← 检索到的文档、历史对话等
[用户问题 User Query]      ← 当前用户输入
[输出格式要求]             ← 指定回答格式（可选）
```

### 本项目 RAG Prompt 模板示例

```
你是一个智能助手，帮助用户回答问题。
如果提供了上下文，请基于上下文回答；如果没有上下文，请直接根据你的知识回答。

历史对话：
{history}

上下文：
{context}

问题：{question}

如果无法回答，请回复："信息不足，无法回答，请联系人工客服，电话：{phone}。"
回答：
```

## 核心 Prompt 技巧

### 1. 零样本提示（Zero-Shot）

直接给出任务描述，不提供示例：

```
请将以下文本分类为「正面」或「负面」：
「这个课程讲解非常清晰，收获很大！」
```

### 2. 少样本提示（Few-Shot）

提供几个示例，让模型模仿：

```
示例1：
问题：AI课程版本是什么？
分类：专业咨询

示例2：
问题：今天天气怎么样？
分类：通用知识

现在请分类：
问题：{query}
分类：
```

### 3. 思维链提示（Chain-of-Thought, CoT）

引导模型逐步推理：

```
问题：一个班级有 30 名学生，其中 60% 是男生，男生中有 1/3 参加了足球社，请问有多少男生参加了足球社？

请一步步思考：
```

模型输出：
```
30 × 60% = 18 名男生
18 × 1/3 = 6 名男生参加足球社
答案：6 名
```

### 4. 角色扮演（Role Prompting）

```
你是一位有 10 年经验的人工智能工程师，擅长用通俗易懂的语言解释复杂概念。
请向一位初学者解释什么是 RAG。
```

### 5. 输出格式约束

```
请以 JSON 格式输出，包含以下字段：
{
  "answer": "答案内容",
  "confidence": 0.0-1.0,
  "sources": ["引用来源1", "引用来源2"]
}
```

## RAG 场景下的 Prompt 设计

### 上下文注入

将检索到的文档片段拼入 Prompt：

```
上下文（请严格基于以下内容回答，不要编造）：
---
{context}
---

问题：{question}
```

### 防止幻觉的关键指令

- 「如果上下文中没有相关信息，请明确说明」
- 「不要编造上下文中不存在的内容」
- 「引用上下文中的原文作为依据」

### 多轮对话历史注入

```
历史对话：
Q: AI课程有哪些阶段？
A: 课程共9个阶段，包括大模型语言基础、机器学习...

Q: 第五阶段是什么？
A: 第五阶段是深度学习基础。

当前问题：{question}
```

## 高级 Prompt 策略

### 查询改写（Query Rewriting）

用于 RAG 检索前，将复杂问题简化：

```
原始问题：{query}
请生成一个更简洁、更适合检索的查询：
```

### 子查询拆分（Sub-Query Decomposition）

```
原始问题：{query}
请将这个问题拆分为 2-4 个独立的子问题，每行一个：
```

### HyDE（Hypothetical Document Embedding）

```
问题：{query}
请写一段可能包含答案的假设性文档（100字以内）：
```

用生成的假设文档去向量库检索，提升抽象问题的召回率。

### 回溯问题（Backtracking）

```
复杂问题：{query}
请先提出一个更基础、更核心的子问题，用于检索背景知识：
```

## Prompt 优化原则

| 原则 | 说明 |
|------|------|
| 明确具体 | 避免模糊指令，说清楚要什么 |
| 提供上下文 | 给出足够的背景信息 |
| 指定格式 | 需要结构化输出时明确格式 |
| 分步引导 | 复杂任务拆成多个步骤 |
| 设置边界 | 明确什么不能做、什么必须做 |
| 迭代测试 | 用真实问题测试，对比不同 Prompt 效果 |

## LangChain 中的 Prompt 管理

LangChain 提供 `PromptTemplate` 统一管理 Prompt：

```python
from langchain.prompts import PromptTemplate

template = PromptTemplate(
    template="上下文：{context}\n问题：{question}\n回答：",
    input_variables=["context", "question"]
)

prompt = template.format(context="...", question="...")
```

**优势**：
- 变量占位符，避免字符串拼接错误
- 模板复用，便于 A/B 测试
- 与 Chain、Agent 无缝集成

## 常见问题

**Q：Prompt 越长越好吗？**
A：不一定。过长 Prompt 会占用 Context Window，增加成本和延迟。应精简到必要信息。

**Q：如何评估 Prompt 效果？**
A：准备测试集，对比不同 Prompt 下的答案准确率、忠实度（RAGAS Faithfulness）等指标。

**Q：System Prompt 和 User Prompt 有什么区别？**
A：System Prompt 定义模型角色和全局规则（优先级高）；User Prompt 是具体任务输入。API 调用时分开传递。

## 课程相关实践

- 聊天机器人项目：基于 LangChain 管理 Prompt 模板
- RAG 系统：设计包含 context、history、question 的综合 Prompt
- 查询分类：用 Few-Shot Prompt 或微调 BERT 替代纯 Prompt 方案
- 策略选择：用 Prompt 让 LLM 生成子查询、假设文档等辅助检索
