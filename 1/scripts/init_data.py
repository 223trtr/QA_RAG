#!/usr/bin/env python3
"""
一键初始化项目数据：
  - MySQL：建库、FAQ 表、导入 CSV、对话历史表
  - Redis：清除 BM25 缓存（导入后自动重建）
  - Milvus：建库、向量入库（rag_qa/data/*_data/）

用法:
  python scripts/init_data.py              # 全部初始化（已有数据则跳过）
  python scripts/init_data.py --force      # 强制重新导入
  python scripts/init_data.py --mysql-only # 仅 MySQL
  python scripts/init_data.py --milvus-only
"""

import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import pymysql
from pymilvus import MilvusClient

from base import Config, logger

CSV_PATH = os.path.join(ROOT, "mysql_qa", "data", "JP学科知识问答.csv")
DATA_ROOT = os.path.join(ROOT, "rag_qa", "data")
BM25_CACHE_KEYS = ("qa_original_questions", "qa_tokenized_questions")


def ensure_config():
    cfg = os.path.join(ROOT, "config.ini")
    if not os.path.isfile(cfg):
        print("[错误] 未找到 config.ini，请先执行: cp config.ini.example config.ini")
        sys.exit(1)


def ensure_mysql_database(conf: Config):
    print("\n[MySQL] 检查数据库...")
    conn = pymysql.connect(
        host=conf.MYSQL_HOST,
        port=conf.MYSQL_PORT,
        user=conf.MYSQL_USER,
        password=conf.MYSQL_PASSWORD,
        charset="utf8mb4",
    )
    try:
        with conn.cursor() as cur:
            cur.execute(
                f"CREATE DATABASE IF NOT EXISTS `{conf.MYSQL_DATABASE}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
        conn.commit()
        print(f"  数据库 `{conf.MYSQL_DATABASE}` 已就绪")
    finally:
        conn.close()


def init_conversations_table(mysql_client):
    mysql_client.cursor.execute("""
        CREATE TABLE IF NOT EXISTS conversations (
            id INT AUTO_INCREMENT PRIMARY KEY,
            session_id VARCHAR(36) NOT NULL,
            question TEXT NOT NULL,
            answer TEXT NOT NULL,
            timestamp DATETIME NOT NULL,
            INDEX idx_session_id (session_id)
        )
    """)
    mysql_client.connection.commit()
    print("  conversations 表已就绪")


def init_mysql(force: bool) -> int:
    from mysql_qa.db.mysql_client import MySQLClient

    conf = Config()
    ensure_mysql_database(conf)
    client = MySQLClient()

    if force and client.count_jpkb() > 0:
        client.cursor.execute("TRUNCATE TABLE jpkb")
        client.connection.commit()
        print("  已清空 jpkb 表")

    if not os.path.isfile(CSV_PATH):
        print(f"  [警告] FAQ 文件不存在: {CSV_PATH}")
        inserted = 0
    else:
        inserted = client.insert_data(CSV_PATH, skip_if_exists=not force)
        if inserted:
            print(f"  FAQ 导入 {inserted} 条")
        else:
            print(f"  FAQ 已有 {client.count_jpkb()} 条，跳过")

    init_conversations_table(client)
    total = client.count_jpkb()
    client.close()
    return total


def clear_bm25_cache():
    from mysql_qa.cache.redis_client import RedisClient

    try:
        redis = RedisClient()
        for key in BM25_CACHE_KEYS:
            redis.client.delete(key)
        print("\n[Redis] BM25 缓存已清除，启动服务后将自动重建")
    except Exception as e:
        print(f"\n[Redis] 警告: 无法连接 Redis ({e})，请确认 Redis 已启动")


def ensure_milvus_database(conf: Config):
    uri = f"http://{conf.MILVUS_HOST}:{conf.MILVUS_PORT}"
    client = MilvusClient(uri=uri)
    dbs = client.list_databases()
    if conf.MILVUS_DATABASE_NAME not in dbs:
        client.create_database(conf.MILVUS_DATABASE_NAME)
        print(f"  已创建 Milvus 数据库: {conf.MILVUS_DATABASE_NAME}")
    else:
        print(f"  Milvus 数据库已存在: {conf.MILVUS_DATABASE_NAME}")


def milvus_doc_count(conf: Config) -> int:
    uri = f"http://{conf.MILVUS_HOST}:{conf.MILVUS_PORT}"
    client = MilvusClient(uri=uri, db_name=conf.MILVUS_DATABASE_NAME)
    if not client.has_collection(conf.MILVUS_COLLECTION_NAME):
        return 0
    stats = client.get_collection_stats(conf.MILVUS_COLLECTION_NAME)
    return int(stats.get("row_count", 0))


def discover_data_dirs() -> list:
    """扫描 rag_qa/data/ 下所有 *_data 目录。"""
    if not os.path.isdir(DATA_ROOT):
        return []
    dirs = []
    for name in sorted(os.listdir(DATA_ROOT)):
        path = os.path.join(DATA_ROOT, name)
        if os.path.isdir(path) and name.endswith("_data"):
            dirs.append(path)
    return dirs


def init_milvus(force: bool) -> int:
    from rag_qa.core.document_processor import process_documents
    from rag_qa.core.vector_store import VectorStore

    conf = Config()
    print("\n[Milvus] 检查向量库...")

    try:
        ensure_milvus_database(conf)
    except Exception as e:
        print(f"  [错误] Milvus 连接失败: {e}")
        print("  请确认 Milvus 已启动且 config.ini 配置正确")
        return 0

    count = milvus_doc_count(conf)
    if count > 0 and not force:
        print(f"  集合 `{conf.MILVUS_COLLECTION_NAME}` 已有 {count} 条，跳过入库")
        return count

    data_dirs = discover_data_dirs()
    if not data_dirs:
        print(f"  [警告] 未找到知识库目录（{DATA_ROOT}/*_data/）")
        return 0

    if force and count > 0:
        uri = f"http://{conf.MILVUS_HOST}:{conf.MILVUS_PORT}"
        client = MilvusClient(uri=uri, db_name=conf.MILVUS_DATABASE_NAME)
        client.drop_collection(conf.MILVUS_COLLECTION_NAME)
        print(f"  已删除旧集合 `{conf.MILVUS_COLLECTION_NAME}`")

    total_chunks = 0
    store = VectorStore()

    for dir_path in data_dirs:
        source = os.path.basename(dir_path).replace("_data", "")
        print(f"  处理 {source}_data ...")
        chunks = process_documents(dir_path)
        if chunks:
            store.add_documents(chunks)
            total_chunks += len(chunks)
            print(f"    -> 入库 {len(chunks)} 个文档块")
        else:
            print(f"    -> 无有效文档")

    print(f"  向量库入库完成，共 {total_chunks} 个文档块")
    return total_chunks


def main():
    parser = argparse.ArgumentParser(description="EduRAG 数据一键初始化")
    parser.add_argument("--force", action="store_true", help="强制重新导入（清空已有数据）")
    parser.add_argument("--mysql-only", action="store_true", help="仅初始化 MySQL")
    parser.add_argument("--milvus-only", action="store_true", help="仅初始化 Milvus 向量库")
    args = parser.parse_args()

    ensure_config()
    print("=" * 50)
    print("EduRAG 数据初始化")
    print("=" * 50)

    do_mysql = not args.milvus_only
    do_milvus = not args.mysql_only

    if do_mysql:
        init_mysql(force=args.force)
        clear_bm25_cache()

    if do_milvus:
        init_milvus(force=args.force)

    print("\n" + "=" * 50)
    print("初始化完成。启动服务: python app.py")
    print("=" * 50)


if __name__ == "__main__":
    main()
