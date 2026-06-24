#!/usr/bin/env python3
"""预下载 HuggingFace 模型到 rag_qa/models/（可选，首次运行也会自动从 HF 拉取）。"""

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

try:
    from huggingface_hub import snapshot_download
except ImportError:
    print("请先安装: pip install huggingface_hub")
    sys.exit(1)

from base.model_paths import MODEL_REGISTRY, local_dir


def download_all():
    for name, (_, repo_id) in MODEL_REGISTRY.items():
        target = local_dir(name)
        os.makedirs(target, exist_ok=True)
        print(f"\n>>> [{name}] {repo_id}")
        print(f"    -> {target}")
        snapshot_download(repo_id=repo_id, local_dir=target)
        print(f"    完成")
    print("\n全部模型已下载到本地缓存。")


if __name__ == "__main__":
    download_all()
