"""
Mastameta 說文解字綜合版 → 全功能 JSON
=======================================
⚠️ 注意：这是本地数据构建脚本，依赖 GoldenDict MDX 词典文件。
   从 GitHub clone 后无法直接运行，参考用。

从 MDX 提取所有单字条目，包括多源说文数据。
提取 .mdd 中的小篆图片到 img/ 目录。

输出:
  data/mastameta_chars.json  — 所有单字结构化数据
  img/C*.png                  — 提取的图片文件
"""

import json, os, re, sys, subprocess

# ============================================================
# ⚠️ 本地路径 — 使用时请根据自己的环境修改
# ============================================================
MDX_TXT = r"C:\Users\33324\Downloads\說文解字 綜合\說文解字.mdx.txt"
MDD_IMG = r"C:\Users\33324\Downloads\說文解字.1.mdd"
OUT_JSON = "data/mastameta_chars.json"
IMG_DIR = "img"
OUT_DIR = os.path.dirname(__file__) or "."


def parse_all_entries():
    """解析 MDX 文本，分类提取"""
    print("读取 MDX 文本...")
    with open(MDX_TXT, "r", encoding="utf-8") as f:
        content = f.read()

    entries = content.split("\n</>\n")
    print(f"总条目: {len(entries)}")

    chars = {}       # 单字 → 数据
    ref_types = {}   # 分类条目 (Xu, XL, etc)
    other = []

    for e in entries:
        parts = e.split("\n", 1)
        if len(parts) < 2:
            continue
        key = parts[0].strip()
        html = parts[1]

        # 提取纯文本
        text = re.sub(r"<[^>]+>", " ", html)
        text = re.sub(r"&[a-z]+;", " ", text)
        text = re.sub(r"\s+", " ", text).strip()

        if not key:
            continue

        # 分类
        if re.match(r"^[A-Z]+[0-9]", key):  # 如 XL001, SZ001, Xu001
            pfx = re.match(r"^([A-Z]+)", key).group(1)
            if pfx not in ref_types:
                ref_types[pfx] = []
            ref_types[pfx].append({"key": key, "text": text[:300]})
        elif len(key) == 1 or (len(key) >= 1 and "一" <= key[0] <= "鿿"):
            # 单字条目
            chars[key] = text
        elif len(key) > 1 and all("一" <= c <= "鿿" for c in key):
            # 多字词条
            chars[key] = text
        else:
            other.append(key)

    print(f"单字/词条: {len(chars)}")
    for pfx, items in sorted(ref_types.items()):
        print(f"  {pfx}: {len(items)}")
    print(f"其他: {len(other)}")

    return chars, ref_types


def parse_char_data(chars):
    """解析单字的紧凑数据格式"""
    parsed = {}
    for ch, text in chars.items():
        if not text:
            continue

        # 格式示例: 一 ㄧ 一 𲴲 一上 ▽ yī 弌 13.7.1 25.7.1 ...
        parts = text.split()

        info = {
            "char": ch,
            "raw": text,
            "zhuyin": parts[1] if len(parts) > 1 and parts[1][0] in "ㄅㄆㄇㄈㄉㄊㄋㄌㄍㄎㄏㄐㄑㄒㄓㄔㄕㄖㄗㄘㄙㄧㄨㄩㄚㄛㄜㄝㄞㄟㄠㄡㄢㄣㄤㄥㄦ" else "",
            "pinyin": "",
            "variant": "",
            "oracle_bone": [],   # 甲骨文出处
            "bronze": [],        # 金文出处
            "chu_bamboo": [],    # 楚简出处
            "qin_bamboo": [],    # 秦简出处
            "han_bamboo": [],    # 汉简出处
            "shuowen_ref": "",   # 说文引用
            "page_refs": [],     # 页码引用
        }

        # 提取拼音
        pinyin_match = re.search(r"[a-zü]+[1-5]", text)
        if pinyin_match:
            info["pinyin"] = pinyin_match.group()

        # 提取异体
        variant_match = re.search(r"▽\s*(\S+)", text)
        if variant_match:
            info["variant"] = variant_match.group(1)

        # 提取出处信息
        for kw, field in [("甲", "oracle_bone"), ("金", "bronze"),
                          ("楚", "chu_bamboo"), ("隸", "han_bamboo")]:
            refs = re.findall(rf"{kw}\s+(\S+)", text)
            if refs:
                info[field] = refs

        # 说文引用
        sw_ref = re.search(r"說文[·古文]?\s*(\S+)", text)
        if sw_ref:
            info["shuowen_ref"] = sw_ref.group()

        # 图片引用
        img_refs = re.findall(r"/C(\d+)\.png", text)
        if img_refs:
            info["images"] = [f"C{r}.png" for r in img_refs]

        parsed[ch] = info

    return parsed


def extract_images():
    """从 .mdd 提取小篆/字形图片"""
    img_path = os.path.join(OUT_DIR, IMG_DIR)
    os.makedirs(img_path, exist_ok=True)

    # 先检查已经有多少图片
    existing = set(os.listdir(img_path)) if os.path.exists(img_path) else set()
    if len(existing) > 10000:
        print(f"图片已存在: {len(existing)} 张")
        return

    print(f"从 {MDD_IMG} 提取图片到 {IMG_DIR}/ ...")
    # mdict -x 提取 mdd 内容
    subprocess.run(
        ["mdict", "-x", MDD_IMG, "-d", img_path],
        capture_output=True
    )
    extracted = set(os.listdir(img_path))
    print(f"提取完成: {len(extracted)} 张图片")


def main():
    os.chdir(os.path.join(OUT_DIR)) if OUT_DIR else None

    # 1. 解析
    chars, ref_types = parse_all_entries()

    # 2. 结构化
    print("\n解析单字数据...")
    parsed = parse_char_data(chars)
    print(f"结构化: {len(parsed)} 字")

    # 3. 保存
    out_path = os.path.join(OUT_DIR, OUT_JSON)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(parsed, f, ensure_ascii=False, indent=2)
    print(f"已保存: {out_path} ({os.path.getsize(out_path)/1024/1024:.1f} MB)")

    # 4. 提取图片
    print(f"\n提取图片...")
    extract_images()

    # 5. 示例
    print(f"\n=== 示例 ===")
    for ch in ["一", "示", "王", "元"]:
        if ch in parsed:
            print(f"\n{ch}: {json.dumps(parsed[ch], ensure_ascii=False, indent=2)[:300]}")


if __name__ == "__main__":
    main()
