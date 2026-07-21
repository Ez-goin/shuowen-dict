"""
段注 DOCX → JSON 解析脚本
=========================
从 段注白文本.docx 提取结构化数据。
输出: data/duanzhu.json

格式: {char, chapter, bushou, text}
  - char: 字头
  - chapter: 卷次
  - bushou: 部首
  - text: 该字的完整注文（说文原文 + 段注混排）
"""

import json
import os
import re
from docx import Document

DOCX_PATH = "data/段注白文本.docx"
OUT_PATH = "data/duanzhu.json"


def parse():
    doc = Document(DOCX_PATH)
    print(f"总段落: {len(doc.paragraphs)}")

    entries = []
    current_chapter = ""
    current_bushou = ""

    for p in doc.paragraphs:
        text = p.text.strip() if p.text else ""
        if not text:
            continue

        style = p.style.name if p.style else ""
        is_bold = any(r.bold for r in p.runs if r.bold)

        # ——— 卷次 (Heading 1) ———
        if "Heading 1" in style:
            current_chapter = text.strip()
            continue

        # ——— 部首 (Heading 2) ———
        if "Heading 2" in style:
            current_bushou = text.strip()
            continue

        # ——— 字条 (加粗行) ———
        if is_bold and len(text) > 1:
            # 提取字头：第一个汉字（或多音节字头）
            first_char = text[0]

            # 尝试提取拼音（跟在字头后面的小写字母+数字）
            pinyin_match = re.match(r'^.[a-züāáǎàōóǒòēéěèīíǐìūúǔùǖǘǚǜ]+[1-5]?', text)
            if pinyin_match:
                pinyin_end = pinyin_match.end()
                pinyin = text[1:pinyin_end] if pinyin_end > 1 else ""
                rest = text[pinyin_end:]
            else:
                # 无拼音标记，字头可能多字
                pinyin = ""
                rest = text[1:] if len(text) > 1 else ""

            entries.append({
                "char": first_char,
                "chapter": current_chapter,
                "bushou": current_bushou,
                "text": rest.strip() if rest else "",
                "pinyin_raw": pinyin if pinyin else "",
            })
        elif not is_bold and entries:
            # 非加粗行 → 续接上一条的 text
            entries[-1]["text"] += "\n" + text

    print(f"解析到 {len(entries)} 条")
    return entries


def save(entries):
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(entries, f, ensure_ascii=False, indent=2)
    print(f"已保存: {OUT_PATH} ({os.path.getsize(OUT_PATH)/1024/1024:.1f} MB)")


if __name__ == "__main__":
    entries = parse()

    # 统计
    chapters = set(e["chapter"] for e in entries if e["chapter"])
    bushou_set = set(e["bushou"] for e in entries if e["bushou"])
    chars = [e["char"] for e in entries]
    print(f"卷次: {len(chapters)} / 部首: {len(bushou_set)} / 字头: {len(chars)}")

    # 示例
    for e in entries[:5]:
        print(f"\n  [{e['chapter']}] {e['char']} ({e['bushou']})")
        print(f"  {e['text'][:120]}...")

    save(entries)
