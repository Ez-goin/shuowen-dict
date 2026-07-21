"""
多源数据构建脚本
=================
⚠️ 注意：这是本地数据构建脚本，依赖本地环境中的 GoldenDict 词典库。
   从 GitHub clone 后无法直接运行，仅供参考数据构建流程。

1. 提取 GoldenDict 所有说文相关 MDX 的文字内容
2. 加入课程 OCR 文本
3. 提取所有 .mdd 图片到 static/img/
4. 构建统一检索索引

如需在本地运行，请将以下路径改为你自己的环境路径。
"""

import subprocess, os, json, re, shutil, sys

# ============================================================
# ⚠️ 本地路径 — 使用时请根据自己的环境修改
# ============================================================
BASE = r"D:\大学\Myself\shuowen-RAG"
GD_CK = r"D:\大学\GoldenDict\content\ciku"
COURSE = r"D:\大学\大学课程\大一下\说文解字"

# ============================================================
# 说文相关词典清单
# ============================================================
SW_DICTS = [
    # 汉字工具书
    ("汉字工具书/《說文解字》綜合文本圖像版本", "mastameta_full"),
    ("汉字工具书/說文新證", "shuowen_xinzheng"),
    ("汉字工具书/说文解字段注", "duanzhu_standalone"),
    ("汉字工具书/說文解字詁林【Part1】", "gulin1"),
    ("汉字工具书/說文解字詁林【Part2】", "gulin2"),
    ("汉字工具书/宋本玉篇", "yupian"),
    ("汉字工具书/古今字字典", "gujinzi"),
    ("汉字工具书/古文字通假字典", "tongjia"),
    ("汉字工具书/故训汇纂", "guxun"),
    ("汉字工具书/經籍䉵詁", "jingji_zuangu"),
    ("汉字工具书/王力古汉语字典", "wangli"),
    # 古文字文字编
    ("古文字文字编/古文字诂林100%", "guwenzi_gulin"),
    ("古文字文字编/古文字類編（增訂本）", "guwenzi_leibian"),
    ("古文字文字编/字源", "ziyuan"),
    ("古文字文字编/甲骨文字編", "jiagu_wenzibian"),
    ("古文字文字编/新甲骨文編", "xin_jiagu"),
    ("古文字文字编/金文編", "jinwen_bian"),
    ("古文字文字编/新金文編", "xin_jinwen"),
    ("古文字文字编/楚系簡帛文字編（增訂本）", "chujian"),
    ("古文字文字编/戰國文字編", "zhanguo"),
    ("古文字文字编/秦漢魏晉篆隸字形表", "qinhan_zhuanli"),
]

def extract_text_from_mdx(mdx_path, out_name):
    """从 MDX 提取所有文本内容"""
    out_txt = os.path.join(BASE, "data", f"{out_name}.txt")
    if os.path.exists(out_txt):
        print(f"  已存在: {out_name}.txt")
        return out_txt

    mdx_full = os.path.join(GD_CK, mdx_path + ".mdx")
    if not os.path.exists(mdx_full):
        print(f"  文件不存在: {mdx_full}")
        return None

    print(f"  提取: {out_name} ...")
    subprocess.run(["mdict", "-x", mdx_full], capture_output=True, cwd=BASE)
    # mdict -x creates <mdx>.mdx.txt next to the mdx file
    extracted = mdx_full + ".txt"
    if os.path.exists(extracted):
        shutil.move(extracted, out_txt)
        print(f"  -> {out_name}.txt ({os.path.getsize(out_txt)} bytes)")
        return out_txt
    return None


def extract_images_from_mdd(mdx_path, out_dir_name):
    """从 MDD 提取图片"""
    img_dir = os.path.join(BASE, "static", "img", out_dir_name)
    os.makedirs(img_dir, exist_ok=True)

    # 检查是否已提取
    existing = len(os.listdir(img_dir)) if os.path.exists(img_dir) else 0
    if existing > 10:
        print(f"  图片已存在: {existing} 张")
        return img_dir

    mdd_full = os.path.join(GD_CK, mdx_path + ".mdd")
    if not os.path.exists(mdd_full):
        return None

    print(f"  提取图片: {out_dir_name} ...")
    subprocess.run(["mdict", "-x", mdd_full, "-d", img_dir], capture_output=True)
    extracted = len(os.listdir(img_dir))
    print(f"  -> {extracted} 张图片")
    return img_dir


def build_course_text():
    """整合课程材料"""
    out_path = os.path.join(BASE, "data", "course_materials.json")
    if os.path.exists(out_path):
        return out_path

    materials = []

    # OCR 全文
    ocr_path = os.path.join(COURSE, "ocr_full_text.txt")
    if os.path.exists(ocr_path):
        with open(ocr_path, "r", encoding="utf-8") as f:
            materials.append({"source": "课程OCR", "text": f.read()})

    # DOCX images OCR
    docx_ocr = os.path.join(COURSE, "docx_images_ocr.json")
    if os.path.exists(docx_ocr):
        with open(docx_ocr, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, list):
                for item in data:
                    if isinstance(item, dict) and "text" in item:
                        materials.append({"source": f"DOCX图OCR-{item.get('image','')}", "text": item["text"]})

    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(materials, f, ensure_ascii=False, indent=2)
    print(f"课程材料: {out_path} ({len(materials)} 条)")
    return out_path


def main():
    os.chdir(BASE)
    print("=" * 60)
    print("多源数据构建")
    print("=" * 60)

    # 1. 提取所有 MDX 文本
    print("\n[1] 提取词典文本...")
    text_files = {}
    for mdx_path, out_name in SW_DICTS:
        result = extract_text_from_mdx(mdx_path, out_name)
        if result:
            text_files[out_name] = result

    # 2. 提取所有 MDD 图片
    print(f"\n[2] 提取词典图片...")
    img_dirs = {}
    for mdx_path, out_name in SW_DICTS:
        result = extract_images_from_mdd(mdx_path, out_name)
        if result:
            img_dirs[out_name] = result

    # 3. 整合课程材料
    print(f"\n[3] 整合课程材料...")
    course_path = build_course_text()

    # 4. 生成词典索引
    print(f"\n[4] 生成词典索引...")
    index = {}
    for name in text_files:
        index[name] = {
            "text": f"data/{name}.txt",
            "images": f"static/img/{name}/" if name in img_dirs else None,
        }

    index_path = os.path.join(BASE, "data", "dict_index.json")
    with open(index_path, "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False, indent=2)

    print(f"\n{'=' * 60}")
    print(f"完成!")
    print(f"  文本词典: {len(text_files)}")
    print(f"  图片词典: {len(img_dirs)}")
    print(f"  课程材料: {course_path}")
    print(f"{'=' * 60}")


if __name__ == "__main__":
    main()
