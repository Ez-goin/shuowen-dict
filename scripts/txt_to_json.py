"""
流芳阁 TXT → 结构化 JSON
格式：编号:N   部首   字头   拼音   释文   反切
字段以 2+ 空格分隔

输出每条记录：
{
  "id": int,           # 编号
  "char": str,         # 字头（可能是 □）
  "codepoint": str,    # Unicode 码点 U+XXXX（□ 则为 null）
  "bushou": str,       # 部首名
  "pinyin": [str],     # 拼音列表（拆 / 分隔的多音）
  "shuowen": str,      # 释文全文
  "fanqie": str,       # 反切
  "char_missing": bool # 字头是否缺失
}
"""
import re
import json
import os

TXT_PATH = r"C:\Users\33324\Downloads\说文解字 [流芳阁 lfglib.cn]-2857.txt"
OUT_PATH = r"D:\大学\Myself\shuowen-RAG\data\shuowen.json"

# ============================================================
# 1. 读取 + 解析
# ============================================================
with open(TXT_PATH, "r", encoding="utf-8") as f:
    raw_lines = f.readlines()

records = []
parse_errors = []

for lineno, line in enumerate(raw_lines, start=1):  
    #enumerate(列表, start=1)：遍历每一行，同时获取行号
    #lineno = 当前行的行号，从 1 开始计数（不是默认 0）     
    #line = 当前这一行原始文本
    line = line.strip()
    if not line.startswith("编号:"):
        continue

    # 按 2+ 空格分割
    parts = re.split(r" {2,}", line)

    if len(parts) < 5:
        parse_errors.append({
            "lineno": lineno,
            "reason": f"只有 {len(parts)} 段（预期 5-6）",
            "preview": line[:120]
        })
        continue

    # 解析各字段
    # parts[0] = "编号:N"
    # parts[1] = 部首
    # parts[2] = 字头
    # parts[3] = 拼音
    # parts[4] = 释文（可能含 "  " 导致被误拆）
    # parts[5] = 反切（如果有）

    try:
        id_str = parts[0].replace("编号:", "").strip()
        record_id = int(id_str)
    except ValueError:
        parse_errors.append({"lineno": lineno, "reason": f"编号解析失败: {parts[0]}", "preview": line[:80]})
        continue

    bushou = parts[1].strip()
    char = parts[2].strip()
    pinyin_raw = parts[3].strip() if len(parts) > 3 else ""

    # 释文：parts[4] 到倒数第二段（因为释文可能含空格被误拆）
    if len(parts) >= 6:
        shuowen = "  ".join(parts[4:-1]).strip()
        fanqie = parts[-1].strip()
    elif len(parts) == 5:
        shuowen = parts[4].strip()
        fanqie = ""
    else:
        shuowen = ""
        fanqie = ""

    # 拼音拆分为列表
    pinyin_list = [p.strip() for p in pinyin_raw.split("/") if p.strip()]

    # Unicode 码点
    char_missing = ("□" in char)
    codepoint = None
    if not char_missing and char:
        try:
            cp = ord(char)
            codepoint = f"U+{cp:04X}"
        except:
            pass

    records.append({
        "id": record_id,
        "char": char,
        "codepoint": codepoint,
        "bushou": bushou,
        "pinyin": pinyin_list,
        "shuowen": shuowen,
        "fanqie": fanqie,
        "char_missing": char_missing
    })

# ============================================================
# 2. 统计报告
# ============================================================
total = len(records)
missing = sum(1 for r in records if r["char_missing"])
missing_in_text = sum(1 for r in records if "□" in r["shuowen"])
clean = sum(1 for r in records if not r["char_missing"] and "□" not in r["shuowen"])

print("=" * 50)
print("TXT → JSON 解析报告")
print("=" * 50)
print(f"总记录数: {total}")
print(f"字头缺失 (□): {missing} ({missing/total*100:.1f}%)")
print(f"释文含 □: {missing_in_text} ({missing_in_text/total*100:.1f}%)")
print(f"完全干净: {clean} ({clean/total*100:.1f}%)")
print(f"解析错误: {len(parse_errors)}")
print(f"编号范围: {records[0]['id']} - {records[-1]['id']}")

# 部首统计
from collections import Counter
bushou_counts = Counter(r["bushou"] for r in records)
print(f"部首种类: {len(bushou_counts)}")
print(f"最大部首: {bushou_counts.most_common(5)}")

# ============================================================
# 3. 写入 JSON
# ============================================================
os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)

with open(OUT_PATH, "w", encoding="utf-8") as f:
    json.dump(records, f, ensure_ascii=False, indent=2)

print(f"\n[OK] 已写入 {OUT_PATH}")
print(f"文件大小: {os.path.getsize(OUT_PATH) / 1024 / 1024:.1f} MB")

# 打印前 3 条示例
print("\n前 3 条示例:")
for r in records[:3]:
    print(f"  ID={r['id']} | {r['char']} ({r['codepoint'] or '无码点'}) | 部首={r['bushou']} | 拼音={r['pinyin']}")
    print(f"    释文: {r['shuowen'][:80]}...")
    print(f"    反切: {r['fanqie']}")

# 打印一条 □ 示例
if missing > 0:
    r = next(r for r in records if r["char_missing"])
    print(f"\n□ 字头示例:")
    print(f"  ID={r['id']} | 字头={r['char']} | 拼音={r['pinyin']} | 反切={r['fanqie']}")
    print(f"    释文: {r['shuowen'][:100]}...")
