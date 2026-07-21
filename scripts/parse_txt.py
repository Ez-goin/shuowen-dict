"""
解析流芳阁《说文解字》TXT 文件
格式：编号:N   部首   字头   拼音   释文   反切
字段间以 2+ 空格分隔
"""
import re
import json

TXT_PATH = r"C:\Users\33324\Downloads\说文解字 [流芳阁 lfglib.cn]-2857.txt"

with open(TXT_PATH, "r", encoding="utf-8") as f:
    raw_lines = f.readlines()

# 分析格式
print("=" * 60)
print("一、文件总览")
print(f"总行数: {len(raw_lines)}")

# 找第一条数据行（跳过标题和空行）
data_lines = []
for i, line in enumerate(raw_lines):
    line = line.strip()
    if line.startswith("编号:"):
        data_lines.append((i, line))

print(f"以'编号:'开头的行: {len(data_lines)}")
print(f"\n第一条: L{data_lines[0][0]}")
print(f"  内容: {data_lines[0][1][:200]}")
print(f"\n最后一条: L{data_lines[-1][0]}")
print(f"  内容: {data_lines[-1][1][:200]}")

# 分析分隔符
print("\n" + "=" * 60)
print("二、分隔符分析")
sample = data_lines[5][1]  # 第6条数据
print(f"样本: {sample[:200]}")

# 用 2+ 空格分割
parts = re.split(r' {2,}', sample)
print(f"按 2+ 空格分割得 {len(parts)} 段:")
for i, p in enumerate(parts):
    print(f"  [{i}]: '{p[:80]}'")

# 测试多条
print("\n测试前 20 条的分割一致性:")
split_counts = {}
for idx, (lineno, line) in enumerate(data_lines[:20]):
    parts = re.split(r' {2,}', line)
    n = len(parts)
    split_counts[n] = split_counts.get(n, 0) + 1
    if n != 6:
        print(f"  L{lineno}: {n} 段 ← 异常!")
        for j, p in enumerate(parts):
            print(f"    [{j}]: '{p[:100]}'")

print(f"\n分段数分布: {split_counts}")

# 统计 □ 分布
print("\n" + "=" * 60)
print("三、□ 缺字统计")
total = len(data_lines)
has_square = 0
square_in_head = 0  # 字头位置是 □
square_in_text = 0  # 释文中含 □
square_both = 0
clean = 0

for lineno, line in data_lines:
    parts = re.split(r' {2,}', line)
    if len(parts) < 6:
        continue

    # parts[0] = "编号:N", parts[1] = 部首, parts[2] = 字头, parts[3] = 拼音, parts[4] = 释文, parts[5] = 反切
    head = parts[2].strip()
    text = parts[4].strip() if len(parts) > 4 else ""

    head_sq = '□' in head
    text_sq = '□' in text

    if head_sq or text_sq:
        has_square += 1
    if head_sq:
        square_in_head += 1
    if text_sq:
        square_in_text += 1
    if head_sq and text_sq:
        square_both += 1
    if not head_sq and not text_sq:
        clean += 1

print(f"总数据行: {total}")
print(f"含 □ 的行: {has_square} ({has_square/total*100:.1f}%)")
print(f"  字头为 □: {square_in_head}")
print(f"  释文含 □: {square_in_text}")
print(f"  两者都有 □: {square_both}")
print(f"完全无 □: {clean}")

print("\n" + "=" * 60)
print("四、□ 字头示例（前 10 条）")
count = 0
for lineno, line in data_lines:
    parts = re.split(r' {2,}', line)
    if len(parts) >= 6 and '□' in parts[2]:
        print(f"  L{lineno}: 编号={parts[0]}, 部首={parts[1]}, 字头=□, 拼音={parts[3]}")
        print(f"    释文: {parts[4][:100]}...")
        print(f"    反切: {parts[5][:50]}")
        count += 1
        if count >= 10:
            break
