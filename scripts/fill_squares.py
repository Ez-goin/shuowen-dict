"""
用 Unihan 数据填充 □ 字头。

匹配链：反切 → 部首号（kRSUnicode）→ 拼音（kMandarin）
"""
import json
import re
import os
from collections import defaultdict

UNIHAN_DIR = r"C:\Users\33324\AppData\Local\Tony Narlock\unihan_etl\Cache\downloads"
READINGS_PATH = os.path.join(UNIHAN_DIR, "Unihan_Readings.txt")
IRG_PATH = os.path.join(UNIHAN_DIR, "Unihan_IRGSources.txt")
IN_JSON = r"D:\大学\Myself\shuowen-RAG\data\shuowen_clean.json"
OUT_JSON = r"D:\大学\Myself\shuowen-RAG\data\shuowen_filled.json"
LOG_PATH = r"D:\大学\Myself\shuowen-RAG\data\fill_log.txt"

log_lines = []

def log(msg):
    print(msg)
    log_lines.append(msg)

# ============================================================
# 1. 构建 fanqie 索引（kFanqie → [codepoint, ...]）
# ============================================================
log("1/4 读取 kFanqie + kMandarin ...")
fanqie_index = defaultdict(list)
mandarin_map = {}

with open(READINGS_PATH, "r", encoding="utf-8") as f:
    for line in f:
        if not line.strip() or line.startswith("#"):
            continue
        parts = line.strip().split("\t")
        if len(parts) < 3:
            continue
        cp, field, val = parts[0], parts[1], parts[2]

        if field == "kFanqie":
            for one in val.strip().split():
                one = one.strip()
                if one.endswith("切"):
                    one = one[:-1]
                fanqie_index[one].append(cp)
        elif field == "kMandarin":
            mandarin_map[cp] = val.strip().lower()

log(f"  反切种类: {len(fanqie_index)}, 拼音条目: {len(mandarin_map)}")

# ============================================================
# 2. 构建部首索引（codepoint → radical_number）
# ============================================================
log("2/4 读取 kRSUnicode ...")
radical_map = {}

with open(IRG_PATH, "r", encoding="utf-8") as f:
    for line in f:
        if not line.strip() or line.startswith("#"):
            continue
        parts = line.strip().split("\t")
        if len(parts) < 3:
            continue
        cp, field, val = parts[0], parts[1], parts[2]

        if field == "kRSUnicode":
            rad_num = val.split(".")[0]
            try:
                radical_map[cp] = int(rad_num)
            except ValueError:
                pass

log(f"  部首号条目: {len(radical_map)}")

# ============================================================
# 3. 从已知字推导 部首名→部首号 映射
# ============================================================
log("3/4 加载 shuowen_clean.json + 构建部首映射 ...")
with open(IN_JSON, "r", encoding="utf-8") as f:
    records = json.load(f)

bushou_to_rad = {}
for r in records:
    if r["char_missing"] or not r["codepoint"]:
        continue
    cp = r["codepoint"]
    if cp in radical_map:
        rn = radical_map[cp]
        bn = r["bushou"]
        if bn not in bushou_to_rad:
            bushou_to_rad[bn] = rn

log(f"  部首名→号: {len(bushou_to_rad)} 个")

# ============================================================
# 4. 填充 □
# ============================================================
log("4/4 填充 □ 字头 ...")

filled = 0
unfilled = 0
reasons = defaultdict(int)
filled_samples = []

for r in records:
    if not r["char_missing"]:
        continue

    fq_raw = r["fanqie"].strip()
    if not fq_raw:
        unfilled += 1
        reasons["无反切"] += 1
        continue

    # 标准化反切
    fq = fq_raw
    if fq.endswith("切"):
        fq = fq[:-1]

    # 反切匹配
    cands = fanqie_index.get(fq, [])
    if not cands:
        # 去标点重试
        fq_simple = re.sub(r'[，,、\s]', '', fq)
        for k in fanqie_index:
            if re.sub(r'[，,、\s]', '', k) == fq_simple:
                cands = fanqie_index[k]
                break

    if not cands:
        unfilled += 1
        reasons["反切无匹配"] += 1
        continue

    # 单候选 → 直接取
    if len(cands) == 1:
        best = cands[0]
    else:
        # 多候选：部首号过滤
        target_rad = bushou_to_rad.get(r["bushou"])
        rad_match = [cp for cp in cands if radical_map.get(cp) == target_rad]

        if len(rad_match) == 1:
            best = rad_match[0]
        elif len(rad_match) > 1:
            # 拼音再过滤
            py = r["pinyin"][0].lower().rstrip("1234567890") if r["pinyin"] else ""
            py_match = [cp for cp in rad_match
                       if mandarin_map.get(cp, "").lower().startswith(py)]
            best = py_match[0] if py_match else rad_match[0]
        else:
            # 部首过滤无结果 → 用拼音
            py = r["pinyin"][0].lower().rstrip("1234567890") if r["pinyin"] else ""
            py_match = [cp for cp in cands
                       if mandarin_map.get(cp, "").lower().startswith(py)]
            best = py_match[0] if py_match else cands[0]

    # 提取字符
    try:
        cp_int = int(best[2:], 16)
        char = chr(cp_int)
    except:
        unfilled += 1
        reasons["码点转换失败"] += 1
        continue

    r["char"] = char
    r["codepoint"] = best
    r["char_missing"] = False
    filled += 1

    if filled <= 20:
        filled_samples.append(f"  #{r['id']} □ → {char} ({best}) bushou={r['bushou']} fanqie={fq_raw}")

# ============================================================
# 5. 输出
# ============================================================
with open(OUT_JSON, "w", encoding="utf-8") as f:
    json.dump(records, f, ensure_ascii=False, indent=2)

remaining = sum(1 for r in records if r["char_missing"])
log(f"\n{'='*50}")
log(f"填充结果:")
log(f"  成功: {filled}")
log(f"  未填充: {unfilled}")
log(f"  剩余缺字: {remaining} ({remaining/len(records)*100:.1f}%)")
log(f"原因分布: {dict(reasons)}")
log(f"\n填充示例（前 20 条）:")
for s in filled_samples:
    log(s)
log(f"\n已写入: {OUT_JSON}")

# 写日志文件
with open(LOG_PATH, "w", encoding="utf-8") as f:
    f.write("\n".join(log_lines))
print(f"日志已写入: {LOG_PATH}")
