# Transformer 架构详解

## 背景

2017 年，Google 在论文《Attention Is All You Need》中提出 Transformer 架构，彻底改变了 NLP 领域，成为 GPT、BERT、T5 以及当前所有大语言模型的基础。

## 核心思想

Transformer 完全基于**注意力机制（Attention）**，摒弃了 RNN/LSTM 的序列递归结构，实现了：
- **并行计算**：所有位置同时处理，训练速度大幅提升
- **长距离依赖**：任意两个位置直接建立联系，不受距离限制
- **可扩展性**：堆叠更多层、更大参数量，性能持续提升

## 整体架构

```
输入序列 → 输入嵌入 + 位置编码
              ↓
         Encoder（编码器，N 层）
              ↓
         Decoder（解码器，N 层）
              ↓
         线性层 + Softmax → 输出
```

实际应用中常只用 Encoder（如 BERT）或只用 Decoder（如 GPT）。

## 自注意力机制（Self-Attention）

### 核心公式

```
Attention(Q, K, V) = softmax(QK^T / √d_k) · V
```

- **Q（Query）**：查询向量，「我在找什么」
- **K（Key）**：键向量，「我有什么信息」
- **V（Value）**：值向量，「信息的实际内容」
- **d_k**：缩放因子，防止点积过大导致 Softmax 梯度消失

### 计算步骤

1. 输入 X 分别乘以 W_Q、W_K、W_V 得到 Q、K、V
2. 计算 Q 与 K 的点积，得到注意力分数
3. 除以 √d_k 缩放，再 Softmax 归一化
4. 用权重对 V 加权求和，得到输出

### 直观理解

每个词在理解自身含义时，会「关注」句子中其他所有词，并根据相关程度分配权重。例如：

> 「银行账户里的钱」

「银行」会更关注「账户」「钱」，而非「河岸」的含义。

## 多头注意力（Multi-Head Attention）

将 Q、K、V 拆分为 h 个头，各自独立计算注意力，最后拼接：

```
MultiHead(Q,K,V) = Concat(head_1, ..., head_h) · W_O
```

**优势**：
- 不同头关注不同类型的关系（语法、语义、指代等）
- 增强模型表达能力

## 位置编码（Positional Encoding）

Transformer 没有内置顺序信息，需要通过位置编码注入：

```
PE(pos, 2i)   = sin(pos / 10000^(2i/d))
PE(pos, 2i+1) = cos(pos / 10000^(2i/d))
```

将位置编码与词嵌入相加，使模型感知词语在序列中的位置。

## Encoder 结构（以 BERT 为代表）

每层 Encoder 包含：

1. **多头自注意力** + 残差连接 + LayerNorm
2. **前馈神经网络（FFN）** + 残差连接 + LayerNorm

```
FFN(x) = max(0, xW_1 + b_1)W_2 + b_2
```

BERT 使用**双向**自注意力，同时看到上下文，适合理解类任务（分类、NER、问答）。

## Decoder 结构（以 GPT 为代表）

每层 Decoder 包含：

1. **掩码多头自注意力**（Masked Self-Attention）：只能看到当前位置之前的词
2. **交叉注意力**（Cross-Attention）：关注 Encoder 输出（Encoder-Decoder 架构）
3. **前馈神经网络**

GPT 系列只使用 Decoder，采用**因果掩码**（Causal Mask），适合文本生成任务。

## 大模型中的 Transformer 演进

| 模型 | 架构 | 参数量级 | 特点 |
|------|------|----------|------|
| BERT | Encoder-only | 110M~340M | 双向理解，预训练+微调 |
| GPT-2/3 | Decoder-only | 1.5B~175B | 自回归生成 |
| T5 | Encoder-Decoder | 770M~11B | 统一文本到文本框架 |
| LLaMA | Decoder-only | 7B~70B | 开源，RMSNorm + SwiGLU |
| Qwen（通义千问） | Decoder-only | 0.5B~72B | 中英双语，长上下文 |

## 关键优化技术

### Layer Normalization

对每个样本的特征维度归一化，稳定训练。

### 残差连接（Residual Connection）

```
output = LayerNorm(x + SubLayer(x))
```

缓解深层网络梯度消失，支持堆叠更多层。

### KV Cache（推理加速）

生成每个新 token 时，缓存已计算的 K、V，避免重复计算，大幅提升推理速度。

### Flash Attention

优化注意力计算的内存访问模式，降低显存占用，加速训练与推理。

## 在课程中的应用

- **BERT**：用于查询分类（判断专业咨询 vs 通用知识）
- **BGE 系列**：基于 Transformer 的 Embedding 和 Reranker 模型
- **通义千问**：基于 Transformer Decoder 的大语言模型，用于 RAG 答案生成
- **LangChain**：封装 Transformer 模型的调用、Prompt 管理和 Chain 编排

## 学习建议

1. 先理解 Self-Attention 的计算过程（手算一个小例子）
2. 对比 BERT（Encoder）和 GPT（Decoder）的差异
3. 了解 Pre-training + Fine-tuning 范式
4. 关注 Scaling Law：模型越大、数据越多、计算越多，效果越好
