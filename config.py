"""
RAG 系统配置 —— 换书只需修改这个文件
======================================
每本"书"就是一个字典，定义：
  - 数据文件路径
  - 字段如何映射到可检索文本
  - Prompt 怎么描述这本书
  - 前端怎么展示出处信息
"""

# ============================================================
# 当前激活的书（改成 'lunyu', 'shiji' 等即可切换）
# ============================================================
ACTIVE_BOOK = "shuowen_jizhu"  # 说文 + 段注 + 课程材料

# ============================================================
# 书库定义
# ============================================================
BOOKS = {
    "shuowen": {
        "name": "《说文解字》",
        "data_file": "data/shuowen_clean.json",
        "description": "《说文解字》十五卷，东汉许慎著，收录 9,353 字",
        "llm_model": "qwen2:7b",

        # 怎么把一条数据变成可检索的文本
        # record 是 JSON 里的一条，返回一个字符串
        "make_text": lambda r: (
            f"{r.get('char', '□') if not r.get('char_missing', False) else '□'} "
            f"{r.get('bushou', '')} "
            f"{' '.join(r.get('pinyin', []))} "
            f"{r.get('shuowen', '')}"
        ),

        # 怎么把一条数据变成展示用的元信息
        "make_meta": lambda r: {
            "字头": r.get("char", "?"),
            "部首": r.get("bushou", "?"),
            "拼音": "、".join(r.get("pinyin", [])) or "无",
            "反切": r.get("fanqie", "无"),
        },

        # 出处标注格式
        "source_format": "{char}（{bushou}部）",

        # LLM 系统提示
        "system_prompt": "你是专攻《说文解字》的古文字学者。根据提供的《说文》材料回答问题。",

        # 检索配置
        "default_k": 5,
        "similarity_threshold": 0.03,
    },

    # ——— 段玉裁《说文解字注》———
    "duanzhu": {
        "name": "《说文解字注》段玉裁",
        "data_file": "data/duanzhu.json",
        "description": "段玉裁《说文解字注》，9,895 条",
        "llm_model": "qwen2:7b",

        "make_text": lambda r: (
            f"{r.get('char', '')} "
            f"{r.get('chapter', '')} {r.get('bushou', '')}部 "
            f"{r.get('text', '')}"
        ),

        "make_meta": lambda r: {
            "字头": r.get("char", "?"),
            "卷次": r.get("chapter", "?"),
            "部首": r.get("bushou", "?"),
        },

        "source_format": "{char}（{bushou}部，{chapter}）",

        "system_prompt": "你是专攻《说文解字》的古文字学者，精通段玉裁《说文解字注》。根据材料回答。",

        "default_k": 5,
        "similarity_threshold": 0.02,
    },

    # ——— 说文原文 + 段注 联合检索 ———
    "shuowen_jizhu": {
        "name": "《说文》+ 段注 + 课程材料",
        "data_file": "data/shuowen_clean.json",
        "extra_file": "data/duanzhu.json",
        "extra_sources": ["data/course_ocr.json"],  # 课程 OCR 文本
        "description": "《说文》原文 + 段玉裁注 + 课程材料，多源联合检索",
        "llm_model": "qwen2:7b",

        "make_text": lambda r: (
            f"{r.get('char', '□') if not r.get('char_missing', False) else '□'} "
            f"{r.get('bushou', '')}部 "
            f"{' '.join(r.get('pinyin', []))} "
            f"《说文》{r.get('shuowen', '')} "
            f"段注：{r.get('duanzhu', '')}"
        ),

        "make_meta": lambda r: {
            "字头": r.get("char", "?"),
            "部首": r.get("bushou", "?"),
            "拼音": "、".join(r.get("pinyin", [])) or "无",
            "反切": r.get("fanqie", "无"),
            "段注": (r.get("duanzhu", "") or "（未收录）")[:80],
        },

        "source_format": "{char}（{bushou}部）",

        "system_prompt": (
            "你是专攻《说文解字》的古文字学者。"
            "你手头有两套材料：(1) 许慎《说文》原文、(2) 段玉裁《说文解字注》。"
            "请综合两套材料回答问题，引用段注时标注「段注曰」。"
        ),

        "default_k": 5,
        "similarity_threshold": 0.03,
    },

    # ——— 示例：换成一本章回小说（需要先准备好 JSON 数据）———
    "hongloumeng": {
        "name": "《红楼梦》",
        "data_file": "data/hongloumeng.json",
        "description": "《红楼梦》一百二十回，曹雪芹著",
        "llm_model": "qwen2:7b",

        # 假设 JSON 格式: {chapter, paragraph, text}
        "make_text": lambda r: (
            f"第{r.get('chapter', '')}回 {r.get('text', '')}"
        ),

        "make_meta": lambda r: {
            "回目": f"第{r.get('chapter', '?')}回",
            "段落": str(r.get("paragraph", "?")),
        },

        "source_format": "第{chapter}回 第{paragraph}段",

        "system_prompt": "你是红学研究者。根据提供的《红楼梦》原文回答问题。",

        "default_k": 5,
        "similarity_threshold": 0.02,
    },
}
