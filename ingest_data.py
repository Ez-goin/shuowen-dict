"""
《说文解字》数据入库脚本
======================
读取 shuowen_clean.json（9831 条），向量化后存入 ChromaDB。

用法：
    python ingest_data.py

首次运行：自动创建 chroma_db/ 目录，全量导入（约 3-5 分钟）
重复运行：如果 collection 已存在，会先删除再重建
"""

import json
import os
import time
import chromadb

# ============================================================
# 配置
# ============================================================
DATA_PATH = os.path.join(os.path.dirname(__file__), "data", "shuowen_clean.json")
CHROMA_PATH = os.path.join(os.path.dirname(__file__), "chroma_db")
COLLECTION_NAME = "shuowen"
BATCH_SIZE = 500


def load_records():
    """加载数据"""
    print(f"[1/3] 加载数据: {DATA_PATH}")
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        records = json.load(f)
    print(f"      共 {len(records)} 条记录")
    return records


def build_documents(records):
    """构造文本块和元数据"""
    print(f"[2/3] 构造文本块...")
    documents, metadatas, ids = [], [], []

    for r in records:
        char = r["char"] if not r["char_missing"] else "□（缺字）"
        bushou = r["bushou"]
        pinyin_str = "、".join(r["pinyin"]) if r["pinyin"] else "音不详"
        shuowen = r["shuowen"]

        # 构造可读文本：字头、部首、拼音、释文全部包含
        text = f"{char}（{bushou}，{pinyin_str}），《说文》：{shuowen}"

        metadata = {
            "char": r["char"],
            "bushou": r["bushou"],
            "pinyin": "、".join(r["pinyin"]) if r["pinyin"] else "无",
            "fanqie": r["fanqie"] if r["fanqie"] else "无",
            "codepoint": r["codepoint"] or "无",
        }

        documents.append(text)
        metadatas.append(metadata)
        ids.append(f"sw_{r['id']}")

    print(f"      构造了 {len(documents)} 个文本块")
    return documents, metadatas, ids


def setup_chromadb():
    """初始化 ChromaDB — 使用默认 ONNX embedding，无需额外安装"""
    print(f"[3/3] 初始化 ChromaDB → {CHROMA_PATH}")
    print(f"      使用默认 embedding（all-MiniLM-L6-v2 ONNX）")

    client = chromadb.PersistentClient(path=CHROMA_PATH)

    # 如果已存在旧 collection，删除重建
    try:
        client.delete_collection(COLLECTION_NAME)
        print("      已删除旧 collection")
    except Exception:
        pass

    collection = client.create_collection(
        name=COLLECTION_NAME,
        metadata={
            "description": "《说文解字》9353字全文检索",
            "source": "流芳阁 lfglib.cn",
        },
    )

    print(f"      Collection '{COLLECTION_NAME}' 已创建")
    return client, collection


def ingest_batches(collection, documents, metadatas, ids):
    """分批导入"""
    total = len(documents)
    start_time = time.time()

    for i in range(0, total, BATCH_SIZE):
        batch_end = min(i + BATCH_SIZE, total)
        collection.add(
            documents=documents[i:batch_end],
            metadatas=metadatas[i:batch_end],
            ids=ids[i:batch_end],
        )

        elapsed = time.time() - start_time
        progress = batch_end / total * 100
        eta = (elapsed / batch_end) * (total - batch_end) if batch_end > 0 else 0
        print(f"      已导入 {batch_end}/{total} ({progress:.0f}%) | "
              f"耗时 {elapsed:.0f}s | 预计剩余 {eta:.0f}s")

    total_time = time.time() - start_time
    print(f"\n      ✅ 全部完成！{total} 条，耗时 {total_time:.1f}s "
          f"（{total/total_time:.0f} 条/秒）")


def verify(collection):
    """验证入库结果"""
    print(f"\n{'='*50}")
    print("验证入库结果")
    print(f"{'='*50}")
    print(f"  Collection 条目数: {collection.count()}")

    # 检索测试
    print(f"\n  检索测试: '示部'")
    results = collection.query(query_texts=["示部"], n_results=3)
    for i in range(len(results["documents"][0])):
        meta = results["metadatas"][0][i]
        dist = results["distances"][0][i]
        print(f"    #{i+1} [dist={dist:.3f}] {meta['char']} ({meta['bushou']}部)")


# ============================================================
if __name__ == "__main__":
    records = load_records()
    documents, metadatas, ids = build_documents(records)
    client, collection = setup_chromadb()
    ingest_batches(collection, documents, metadatas, ids)
    verify(collection)

    print(f"\n{'='*50}")
    print("🎉 入库完成！接下来：")
    print("   python rag_engine.py    # 命令行测试 RAG")
    print("   streamlit run app.py    # 启动 Web 界面")
    print(f"{'='*50}")
