"""
古籍 RAG 核心引擎（通用版）
===========================
TF-IDF 检索 + Ollama LLM，换书只需改 config.py。

架构：
    用户问题 → TF-IDF 检索 → 获取相关条目
            → 拼入 Prompt → Ollama LLM → 返回带出处回答

用法：
    from rag_engine import BookRAG
    rag = BookRAG()                        # 默认用 config.ACTIVE_BOOK
    rag = BookRAG("hongloumeng")           # 指定书
    answer, sources, timing = rag.ask("贾宝玉是谁？")
"""

import json, os, time, numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import ollama
import config


class BookRAG:
    """通用古籍 RAG 问答引擎"""

    def __init__(self, book: str = None):
        """
        book: config.py 中 BOOKS 的 key，默认用 ACTIVE_BOOK
        """
        book_key = book or config.ACTIVE_BOOK
        if book_key not in config.BOOKS:
            raise ValueError(f"未知的书: {book_key}，可用的有: {list(config.BOOKS.keys())}")

        self.cfg = config.BOOKS[book_key]
        self.model = self.cfg["llm_model"]
        self.k = self.cfg["default_k"]
        self.threshold = self.cfg["similarity_threshold"]

        self._load_data()
        self._build_index()
        print(f"[RAG] {self.cfg['name']} 就绪: TF-IDF + {self.model}")

    # ================================================================
    # 数据加载 & 索引
    # ================================================================
    def _load_data(self):
        base = os.path.dirname(__file__)
        path = os.path.join(base, self.cfg["data_file"])
        print(f"[RAG] 加载 {self.cfg['name']}: {path}")
        with open(path, "r", encoding="utf-8") as f:
            self.records = json.load(f)
        print(f"[RAG] 主数据 {len(self.records)} 条")

        # —— 加载附加数据（如段注）并合并 ——
        extra = self.cfg.get("extra_file")
        if extra:
            extra_path = os.path.join(base, extra)
            if os.path.exists(extra_path):
                print(f"[RAG] 加载附加数据: {extra}")
                with open(extra_path, "r", encoding="utf-8") as f:
                    extra_records = json.load(f)

                # 按字头合并：给每条主记录补上 duanzhu 字段
                duanzhu_map = {}
                for r in extra_records:
                    ch = r.get("char", "")
                    text = r.get("text", "") or r.get("duanzhu", "")
                    if ch:
                        duanzhu_map[ch] = text

                merged = 0
                for r in self.records:
                    ch = r.get("char", "")
                    if ch in duanzhu_map and duanzhu_map[ch]:
                        r["duanzhu"] = duanzhu_map[ch]
                        merged += 1

                print(f"[RAG] 段注合并: {merged}/{len(self.records)} 字匹配")
            else:
                print(f"[RAG] ⚠ 附加数据文件不存在: {extra_path}（跳过，仅用主数据）")

        # —— 加载额外文本源（如课程材料）——
        extra_sources = self.cfg.get("extra_sources", [])
        for src_path in extra_sources:
            full_path = os.path.join(base, src_path)
            if os.path.exists(full_path):
                print(f"[RAG] 加载额外文本源: {src_path}")
                with open(full_path, "r", encoding="utf-8") as f:
                    src_data = json.load(f)
                # 每条转为记录格式
                for item in src_data:
                    text = item.get("text", "") if isinstance(item, dict) else str(item)
                    if text:
                        self.records.append({
                            "char": "□",
                            "char_missing": True,
                            "bushou": item.get("source", "课程材料") if isinstance(item, dict) else "课程材料",
                            "pinyin": [],
                            "shuowen": "",
                            "fanqie": "",
                            "duanzhu": text,   # 把课程文本放入 duanzhu 字段参与检索
                            "is_extra": True,
                        })
                print(f"[RAG] 额外文本: {len(src_data)} 条已加入索引")

    def _build_index(self):
        print(f"[RAG] 构建 TF-IDF 索引...")
        make_text = self.cfg["make_text"]
        self.doc_texts = [make_text(r) for r in self.records]

        self.vectorizer = TfidfVectorizer(
            analyzer="char_wb", ngram_range=(1, 3),
            max_features=10000, sublinear_tf=True,
        )
        self.doc_vectors = self.vectorizer.fit_transform(self.doc_texts)
        print(f"[RAG] 索引: {self.doc_vectors.shape}")

    # ================================================================
    # 检索
    # ================================================================
    def _is_exhaustive_query(self, question: str) -> bool:
        """判断用户意图是否为「穷尽性检索」（需要全部结果）"""
        import re
        exhaustive_patterns = [
            r'有哪些', r'全部', r'所有', r'列出', r'列举',
            r'多少[个条种]', r'哪些', r'都是', r'包含.*字',
        ]
        return any(re.search(p, question) for p in exhaustive_patterns)

    def _try_field_filter(self, question: str) -> list[dict] | None:
        """
        识别结构化查询，直接从字段精确匹配。
        - 「X部有哪些字」→ 按部首过滤全部返回
        - 「X的段注」「X什么意思」→ 按字头精确匹配
        """
        import re

        # 模式 1：「X的段注」「X的意思」「解释X」「什么是X字」
        m = re.search(r'[「「]?([一-鿿])[」」]?的?(段注|意思|含义|解釋|解释|字形)', question)
        if not m:
            m = re.search(r'(解释|解釋|什么是|什麼是)[「「]?([一-鿿])[」」]?', question)
        if m:
            target_char = m.group(1) if len(m.group(1)) == 1 else m.group(2)
            results = [r for r in self.records if r.get("char", "") == target_char and not r.get("char_missing", False)]
            if results:
                print(f"[RAG] 单字精确匹配: {target_char}")
                return self._records_to_sources(results, score=1.0)
            return None

        # 模式 2：「X部有哪些字」「X部包含哪些字」「列出X部的字」
        m = re.search(r'[一-鿿]{1,3}部[有包含列]?哪?些?字?', question)
        if m:
            bushou_name = m.group(0)[:2]
            results = [r for r in self.records if r.get("bushou", "") == bushou_name]
            if results:
                print(f"[RAG] 部首过滤: {bushou_name} ({len(results)} 条)")
                return self._records_to_sources(results, score=0.9)
            return None

        # 模式 3：单独输入「X部」
        m = re.search(r'^([一-鿿]{1,2}部)$', question.strip())
        if m:
            bushou_name = m.group(1)
            results = [r for r in self.records if r.get("bushou", "") == bushou_name]
            if results:
                return self._records_to_sources(results, score=0.9)
            return None

        # 模式 4：小学关键概念精确匹配（古文、籀文、六书等）
        concept_map = {
            "古文": "古文是战国东方六国文字……",
            "籀文": "籀文（大篆）是秦系文字……",
            "六书": "六书是许慎在《说文叙》中总结的汉字结构分析理论……",
            "小篆": "小篆是秦始皇统一文字后的规范字体……",
            "甲骨文": "许慎从未见过甲骨文。甲骨文是1899年王懿荣发现的……",
        }
        for keyword, _ in concept_map.items():
            if keyword in question:
                # 搜课程材料中包含该关键词的条目
                results = [r for r in self.records
                          if r.get("is_extra") and keyword in r.get("duanzhu", "")]
                if results:
                    print(f"[RAG] 概念精确匹配: {keyword} ({len(results)} 条)")
                    return self._records_to_sources(results, score=1.0)
                break  # 只匹配第一个命中的概念

        return None  # 未识别

    def _records_to_sources(self, records: list[dict], score: float = 0.5) -> list[dict]:
        """把原始记录列表转为 source dict 列表"""
        make_meta = self.cfg["make_meta"]
        fmt = self.cfg["source_format"]
        make_text = self.cfg["make_text"]

        sources = []
        for r in records:
            source = make_meta(r).copy()
            source["text"] = make_text(r)
            source["score"] = round(score, 4)
            source["label"] = fmt.format(**r) if "{" in fmt else fmt
            sources.append(source)
        return sources

    def retrieve(self, question: str, k: int = None) -> list[dict]:
        """
        智能检索：
        - 穷尽性查询（「X部有哪些字」）→ 字段过滤，返回全部匹配
        - 语义查询（「王的字形来源」）→ TF-IDF，返回 top-k
        """
        if k is None:
            k = self.k

        # —— 字段过滤（命中即返回全部，不截断）——
        filtered = self._try_field_filter(question)
        if filtered:
            print(f"[RAG] 字段过滤命中: {len(filtered)} 条（全部返回）")
            return filtered

        # —— TF-IDF 语义检索 ——
        is_exhaustive = self._is_exhaustive_query(question)
        actual_k = max(k, 80) if is_exhaustive else k  # 穷尽查询放宽 k

        query_vec = self.vectorizer.transform([question])
        sims = cosine_similarity(query_vec, self.doc_vectors)[0]
        top_indices = np.argsort(sims)[::-1]

        make_meta = self.cfg["make_meta"]
        fmt = self.cfg["source_format"]

        sources = []
        for idx in top_indices:
            if sims[idx] < self.threshold:
                continue
            if len(sources) >= actual_k:
                break
            r = self.records[idx]
            source = make_meta(r).copy()
            source["text"] = self.doc_texts[idx]
            source["score"] = round(float(sims[idx]), 4)
            source["label"] = fmt.format(**r) if "{" in fmt else fmt
            sources.append(source)

        return sources

    # ================================================================
    # 生成
    # ================================================================
    def _build_context(self, sources):
        if not sources:
            return "（未检索到相关条目）"
        parts = []
        for i, s in enumerate(sources):
            parts.append(f"[{i+1}] {s['label']}\n    {s['text']}")
        return "\n\n".join(parts)

    def generate(self, question: str, sources: list[dict]) -> str:
        """调用 Ollama LLM"""
        context = self._build_context(sources)

        # 如果是穷尽查询（来源很多），加特别提示
        extra_hint = ""
        if len(sources) > 20:
            extra_hint = (
                f"材料共有 {len(sources)} 条，请全部列出，不要遗漏。"
                "可以分组呈现。"
            )
        elif len(sources) > 5:
            extra_hint = f"材料共有 {len(sources)} 条，请尽可能完整列出。"

        prompt = (
            f"## 参考材料\n{context}\n\n"
            f"## 用户问题\n{question}\n\n"
            f"## 要求\n"
            f"1. 基于参考材料回答，不编造\n"
            f"2. {extra_hint}\n"
            f"3. 关键信息注明出处\n"
            f"4. 学术但易懂\n\n"
            f"请回答："
        )

        response = ollama.chat(
            model=self.model,
            messages=[
                {"role": "system", "content": self.cfg["system_prompt"]},
                {"role": "user", "content": prompt},
            ],
            options={"temperature": 0.1},
        )
        return response["message"]["content"]

    # ================================================================
    # 全链路
    # ================================================================
    def ask(self, question: str, k: int = None) -> tuple[str, list[dict], dict]:
        """RAG 全链路：检索 → 生成"""
        timing = {}
        t0 = time.time()

        sources = self.retrieve(question, k)
        timing["retrieve"] = round(time.time() - t0, 2)

        t1 = time.time()
        answer = self.generate(question, sources)
        timing["generate"] = round(time.time() - t1, 2)
        timing["total"] = round(time.time() - t0, 2)

        return answer, sources, timing

    # ================================================================
    # 工具方法
    # ================================================================
    @property
    def name(self):
        return self.cfg["name"]

    @property
    def description(self):
        return self.cfg["description"]

    @property
    def record_count(self):
        return len(self.records)

    @classmethod
    def list_books(cls):
        """列出所有可用的书"""
        return {k: v["name"] for k, v in config.BOOKS.items()}

    @classmethod
    def available_books(cls):
        """列出当前有数据文件的书"""
        base = os.path.dirname(__file__)
        available = {}
        for k, v in config.BOOKS.items():
            if os.path.exists(os.path.join(base, v["data_file"])):
                available[k] = v["name"]
        return available


# ============================================================
# 命令行测试
# ============================================================
if __name__ == "__main__":
    print("=" * 60)
    print(f"可用书库: {BookRAG.available_books()}")
    print(f"当前书: {config.ACTIVE_BOOK}")
    print("=" * 60)

    rag = BookRAG()

    questions = [
        "示部有哪些字？",
        "王的字形来源是什么？",
    ]

    for q in questions:
        print(f"\n{'─' * 60}")
        print(f"[Q] {q}")
        answer, sources, timing = rag.ask(q)
        print(f"\n[A] {answer[:500]}")
        print(f"\n[S] ({len(sources)}):")
        for i, s in enumerate(sources):
            print(f"  {i+1}. {s['label']} [score={s['score']}]")
        print(f"[T] {timing}")

    print(f"\n{'=' * 60}")
    print("Test complete.")
