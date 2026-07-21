"""
ctext.org 段注爬虫 —— 《说文解字注》→ JSON
============================================
从 ctext.org 逐卷下载段玉裁《说文解字注》全文，解析为结构化 JSON。

数据来源：ctext.org（CC-BY 许可）
使用请遵守 ctext.org 的使用条款。

用法：
    python fetch_duanzhu.py

输出：
    data/duanzhu.json —— 每条一字，包含字头、说文原文、段注全文

依赖：
    pip install requests beautifulsoup4
"""

import requests
import re
import json
import os
import time
from bs4 import BeautifulSoup

# ============================================================
# 配置
# ============================================================
BASE_URL = "https://ctext.org/wiki.pl?if=gb&res=125128"
OUTPUT = "data/duanzhu.json"

# ctext 各卷的 URL（说文解字注 30卷 + 序）
# 卷次对应 ctext 内部的 node 参数
CHAPTERS = {
    "序":      "https://ctext.org/wiki.pl?if=gb&chapter=902706",
    "卷一上":  "https://ctext.org/wiki.pl?if=gb&chapter=656957",
    "卷一下":  "https://ctext.org/wiki.pl?if=gb&chapter=998186",
    "卷二上":  "https://ctext.org/wiki.pl?if=gb&chapter=427175",
    "卷二下":  "https://ctext.org/wiki.pl?if=gb&chapter=903119",
    "卷三上":  "https://ctext.org/wiki.pl?if=gb&chapter=770209",
    "卷三下":  "https://ctext.org/wiki.pl?if=gb&chapter=674455",
    "卷四上":  "https://ctext.org/wiki.pl?if=gb&chapter=486068",
    "卷四下":  "https://ctext.org/wiki.pl?if=gb&chapter=898006",
    "卷五上":  "https://ctext.org/wiki.pl?if=gb&chapter=580293",
    "卷五下":  "https://ctext.org/wiki.pl?if=gb&chapter=207164",
    "卷六上":  "https://ctext.org/wiki.pl?if=gb&chapter=495103",
    "卷六下":  "https://ctext.org/wiki.pl?if=gb&chapter=253479",
    "卷七上":  "https://ctext.org/wiki.pl?if=gb&chapter=410424",
    "卷七下":  "https://ctext.org/wiki.pl?if=gb&chapter=294108",
    "卷八上":  "https://ctext.org/wiki.pl?if=gb&chapter=425204",
    "卷八下":  "https://ctext.org/wiki.pl?if=gb&chapter=275038",
    "卷九上":  "https://ctext.org/wiki.pl?if=gb&chapter=358408",
    "卷九下":  "https://ctext.org/wiki.pl?if=gb&chapter=466233",
    "卷十上":  "https://ctext.org/wiki.pl?if=gb&chapter=647394",
    "卷十下":  "https://ctext.org/wiki.pl?if=gb&chapter=531453",
    # 后续卷次需从页面实际链接中补全
}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (学术研究用途)"
}


def fetch_page(url: str) -> str:
    """下载一个页面，返回 HTML 文本"""
    resp = requests.get(url, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    return resp.text


def parse_chapter(html: str, chapter_name: str) -> list[dict]:
    """
    从一卷的 HTML 中解析出每条字头+段注。

    ctext 的格式大致为：
        <p><b>字头</b> 说文原文</p>
        <p>【注】段注内容...</p>
        或
        <p>字头，说文原文。注：段注内容</p>

    返回: [{"char": "一", "shuowen": "惟初太始...", "duanzhu": "段注...", "chapter": "卷一上"}, ...]
    """
    soup = BeautifulSoup(html, "html.parser")

    # ctext 的正文在 id="content" 或 class="wiki-content" 的 div 中
    content = soup.find("div", id="content") or soup.find("div", class_="wiki-content")
    if not content:
        content = soup

    # 取所有 <p> 标签
    paragraphs = content.find_all("p")
    if not paragraphs:
        paragraphs = content.find_all("div")

    entries = []
    current_char = None
    current_shuowen = []
    current_duanzhu = []

    for p in paragraphs:
        text = p.get_text(strip=True)
        if not text or len(text) < 2:
            continue

        # 检测是否是新字条的开始
        # ctext 格式通常：字头单独一行，或加粗
        bold = p.find("b")
        if bold:
            # 这是字头条目
            # 保存上一条
            if current_char and (current_shuowen or current_duanzhu):
                entries.append({
                    "char": current_char,
                    "shuowen": "".join(current_shuowen).strip(),
                    "duanzhu": "\n".join(current_duanzhu).strip(),
                    "chapter": chapter_name,
                })

            current_char = bold.get_text(strip=True)
            current_shuowen = [text.replace(current_char, "", 1).strip()]
            current_duanzhu = []
        elif text.startswith("注") or text.startswith("【注】") or "注" in text[:5]:
            # 段注内容
            duan_text = text
            if text.startswith("【注】"):
                duan_text = text[3:]
            elif text.startswith("注"):
                duan_text = text[1:]
            if current_char:
                current_duanzhu.append(duan_text.strip())
        elif text.startswith("○") or text.startswith("●"):
            # 反切/校记 等
            if current_char:
                current_shuowen.append(text)
        else:
            # 可能是续行
            if current_duanzhu and current_char:
                current_duanzhu.append(text)
            elif current_char:
                current_shuowen.append(text)

    # 保存最后一条
    if current_char and (current_shuowen or current_duanzhu):
        entries.append({
            "char": current_char,
            "shuowen": "".join(current_shuowen).strip(),
            "duanzhu": "\n".join(current_duanzhu).strip(),
            "chapter": chapter_name,
        })

    return entries


def main():
    print("=" * 60)
    print("《说文解字注》段注爬虫")
    print("数据来源: ctext.org")
    print("=" * 60)

    all_entries = []

    for chapter_name, url in CHAPTERS.items():
        print(f"\n[{chapter_name}] 下载中...")
        try:
            html = fetch_page(url)
            entries = parse_chapter(html, chapter_name)
            all_entries.extend(entries)
            print(f"  → 解析到 {len(entries)} 条")
        except Exception as e:
            print(f"  ✗ 失败: {e}")

        time.sleep(1.5)  # 礼貌爬取，避免被封

    # 保存
    os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
    with open(OUTPUT, "w", encoding="utf-8") as f:
        json.dump(all_entries, f, ensure_ascii=False, indent=2)

    print(f"\n{'=' * 60}")
    print(f"完成！共 {len(all_entries)} 条")
    print(f"输出: {OUTPUT}")
    print(f"{'=' * 60}")


if __name__ == "__main__":
    main()
