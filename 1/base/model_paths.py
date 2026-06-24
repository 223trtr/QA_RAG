"""模型路径：优先使用本地缓存，否则直接从 HuggingFace 加载。"""

import os

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# (本地相对路径, HuggingFace repo_id)
MODEL_REGISTRY = {
    "bge-m3": ("rag_qa/models/bge-m3", "BAAI/bge-m3"),
    "bge-reranker-large": ("rag_qa/models/bge-reranker-large", "BAAI/bge-reranker-large"),
    "bert-base-chinese": ("rag_qa/models/bert-base-chinese", "bert-base-chinese"),
}


def _local_ready(local_path: str) -> bool:
    """本地目录存在且含 config.json 视为已下载。"""
    return os.path.isdir(local_path) and os.path.isfile(os.path.join(local_path, "config.json"))


def resolve_model(name: str) -> str:
    """返回本地路径或 HuggingFace repo_id。"""
    if name not in MODEL_REGISTRY:
        raise KeyError(f"未知模型: {name}，可选: {list(MODEL_REGISTRY)}")
    local_rel, hf_id = MODEL_REGISTRY[name]
    local_path = os.path.join(PROJECT_ROOT, local_rel)
    if _local_ready(local_path):
        return local_path
    return hf_id


def local_dir(name: str) -> str:
    """返回模型本地存储目录（用于 download_models.py）。"""
    local_rel, _ = MODEL_REGISTRY[name]
    return os.path.join(PROJECT_ROOT, local_rel)
