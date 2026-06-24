# EduRAG 智慧问答系统

集成 **MySQL BM25 + Redis 缓存 + Milvus 向量检索 + 通义千问** 的智能问答系统，支持 FAQ 精确匹配与 RAG 知识库检索。

## 功能特性

- MySQL + BM25 快速 FAQ 匹配
- RAG 检索增强生成（BGE-M3 混合检索 + BGE-Reranker 重排序）
- 多策略检索：直接检索 / 子查询 / HyDE / 回溯问题
- BERT 查询分类（专业咨询 vs 通用知识）
- 多轮对话历史（MySQL 存储）
- ChatGPT 风格 Web 前端 + WebSocket 流式输出

## 项目结构

```
├── app.py                  # FastAPI 入口（Web + API）
├── new_main.py             # 集成问答系统核心
├── config.ini.example      # 配置模板（复制为 config.ini）
├── base/                   # 配置与日志
├── mysql_qa/               # MySQL + Redis + BM25
├── rag_qa/                 # RAG 向量检索与生成
│   ├── core/               # RAG 核心逻辑
│   ├── data/ai_data/       # AI 学科知识库文档
│   └── models/             # 模型权重（需单独下载）
├── scripts/
│   ├── init_data.py        # 一键初始化 MySQL + Milvus 数据
│   └── download_models.py
└── legacy/                 # 旧版代码归档
```

## 环境要求

- Python 3.10+
- MySQL 8.0+
- Redis 6.0+
- Milvus 2.4+
- 通义千问 DashScope API Key

## 快速开始

### 1. 克隆并安装依赖

```bash
git clone <your-repo-url>
cd integrated_qa_system
pip install -r requirements.txt
```

### 2. 配置

```bash
cp config.ini.example config.ini
# 编辑 config.ini，填入 MySQL / Redis / Milvus / DashScope 配置
```

也支持环境变量覆盖敏感项：

```bash
export DASHSCOPE_API_KEY=your_key
export MYSQL_PASSWORD=your_password
```

### 3. 模型（约 4.7 GB，不纳入 Git）

首次启动时会**自动从 HuggingFace 下载**；也可提前下载到本地缓存：

```bash
python scripts/download_models.py
```

| 模型 | HuggingFace |
|------|-------------|
| BGE-M3 | `BAAI/bge-m3` |
| BGE-Reranker | `BAAI/bge-reranker-large` |
| BERT 中文 | `bert-base-chinese` |

### 4. 一键初始化数据

确保 MySQL、Redis、Milvus 已启动，然后执行：

```bash
python scripts/init_data.py
```

脚本会自动完成：

| 步骤 | 内容 |
|------|------|
| MySQL | 建库 → 建表 → 导入 FAQ（`mysql_qa/data/JP学科知识问答.csv`）→ 建对话历史表 |
| Redis | 清除 BM25 缓存（下次启动自动重建） |
| Milvus | 建库 → 扫描 `rag_qa/data/*_data/` → 向量入库 |

常用参数：

```bash
python scripts/init_data.py --force       # 强制重新导入（清空已有数据）
python scripts/init_data.py --mysql-only  # 仅初始化 MySQL
python scripts/init_data.py --milvus-only # 仅初始化向量库
```

### 5. 启动服务

```bash
python app.py
# 访问 http://localhost:8000
```

## API 接口

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/create_session` | 创建会话 |
| POST | `/api/query` | 非流式查询 |
| WS | `/api/stream` | 流式问答 |
| GET | `/api/history/{session_id}` | 获取历史 |
| DELETE | `/api/history/{session_id}` | 清除历史 |
| GET | `/api/sources` | 学科列表 |
| GET | `/health` | 健康检查 |

## 上传 GitHub

```bash
# 推送前检查（确认无密钥、无大模型文件）
python scripts/check_before_push.py

git add .
git status   # 确认没有 config.ini 和 rag_qa/models/bge-* 等

git commit -m "Initial commit: EduRAG integrated QA system"
git remote add origin https://github.com/你的用户名/仓库名.git
git push -u origin main
```

**切勿提交**：`config.ini`（含 API Key）、`rag_qa/models/` 下的大模型权重（约 4.7 GB）。
