# 向量数据库与 Embedding

## 什么是 Embedding

Embedding（嵌入）是将文本、图像等非结构化数据转换为**固定维度的稠密向量**的技术。语义相近的内容，其向量在空间中距离更近。

```
"人工智能" → [0.12, -0.34, 0.56, ..., 0.08]   (1024维)
"机器学习" → [0.15, -0.31, 0.52, ..., 0.11]   (相近)
"今天天气" → [-0.22, 0.45, -0.18, ..., 0.33]  (较远)
```

## 常用 Embedding 模型

| 模型 | 维度 | 特点 |
|------|------|------|
| BGE-M3 | 1024 | 中英双语，支持 Dense+Sparse 混合 |
| text-embedding-ada-002 | 1536 | OpenAI 商业模型 |
| BGE-large-zh | 1024 | 中文优化 |
| M3E | 768 | 中文轻量模型 |

本项目使用 **BGE-M3**，路径：`rag_qa/models/bge-m3/`

## BGE-M3 混合检索

BGE-M3 同时输出两种向量：

### 稠密向量（Dense Embedding）
- 基于 Transformer 语义编码
- 擅长捕捉语义相似性
- 例：「汽车」和「轿车」向量相近

### 稀疏向量（Sparse Embedding）
- 类似 BM25 的关键词权重
- 擅长精确关键词匹配
- 例：「Python 3.10 新特性」精确匹配版本号

### 融合策略：RRF（Reciprocal Rank Fusion）

```
RRF_score(d) = Σ 1 / (k + rank_i(d))
```

将 Dense 和 Sparse 两路检索结果按排名融合，取 Top-K 作为候选。

## 向量数据库

### 为什么需要向量数据库

普通数据库无法高效进行高维向量相似度搜索。向量数据库针对 ANN（近似最近邻）搜索优化，支持毫秒级检索百万级向量。

### Milvus（本项目使用）

开源向量数据库，支持：
- 稠密向量 + 稀疏向量混合存储
- 多种索引类型（IVF_FLAT、HNSW 等）
- 分区、过滤（按 source 字段过滤学科）
- 水平扩展

**本项目配置**（`config.ini.example`）：
```ini
[milvus]
host = localhost
port = 19530
database_name = itcast
collection_name = edurag_final
```

### 其他向量数据库

| 数据库 | 类型 | 特点 |
|--------|------|------|
| Faiss | 库 | Meta 开源，高性能，无服务端 |
| Chroma | 嵌入式 | 轻量，适合原型开发 |
| Pinecone | 云服务 | 全托管，免运维 |
| Weaviate | 开源 | 支持混合搜索、GraphQL |
| Qdrant | 开源 | Rust 实现，性能优秀 |

## 文档入库流程

```
原始文档（PDF/MD/TXT...）
    ↓ 加载
Document 对象（page_content + metadata）
    ↓ 切分
Parent Chunks（1200字）→ Child Chunks（300字）
    ↓ Embedding
向量 + 原始文本 + 元数据
    ↓ 写入
Milvus Collection
```

### 元数据字段

| 字段 | 说明 |
|------|------|
| source | 学科类别（ai / java / ops 等） |
| file_path | 原始文件路径 |
| timestamp | 入库时间 |
| parent_id | 父块 ID（用于检索后返回完整上下文） |

## 检索流程

```
用户问题
    ↓ BGE-M3 Embedding
Query 向量
    ↓ Milvus 混合检索（Dense + Sparse，Top-K=5）
候选文档列表
    ↓ BGE-Reranker 重排序（取 Top-2）
最终上下文文档
    ↓ 注入 Prompt
LLM 生成答案
```

## 重排序（Reranker）

初步向量检索基于 Bi-Encoder（问题和文档分别编码），速度块但精度有限。

Reranker 使用 Cross-Encoder，将「问题+文档」拼接后一起编码，精度更高但速度较慢，适合对少量候选（Top-20）做精排。

本项目使用 **BGE-Reranker-Large**，路径：`rag_qa/models/bge-reranker-large/`

## 性能优化

1. **索引选择**：数据量大时用 HNSW 索引，小数据量用 FLAT 精确搜索
2. **缓存**：Redis 缓存热门问题的检索结果和答案
3. **批量 Embedding**：入库时批量处理，提升吞吐量
4. **分区过滤**：按 source 字段过滤，减少搜索范围
5. **量化**：INT8 量化降低存储和计算成本

## 常见问题

**Q：Embedding 模型可以换吗？**
A：可以，但换模型后需要重新对所有文档做 Embedding 并重建索引。

**Q：Chunk 大小如何选？**
A：太小丢失上下文，太大引入噪声。本项目父块 1200 字、子块 300 字，检索子块、返回父块。

**Q：向量数据库和 Elasticsearch 有什么区别？**
A：Elasticsearch 擅长关键词搜索（BM25），向量数据库擅长语义搜索。混合检索结合两者优势。

## 课程实践

- 使用 BGE-M3 对 `ai_data` 目录文档做 Embedding 入库
- Milvus 存储向量，支持按学科（source=ai）过滤检索
- BGE-Reranker 对检索结果精排，提升 RAG 答案质量
