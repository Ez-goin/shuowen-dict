import csv

# 打开《说文》CSV 文件（路径改成你实际存放的位置）
with open('D:/大学/你的路径/shuowen.csv', 'r', encoding='utf-8') as f:
    reader = csv.DictReader(f)
    
    # 打印列名——看看有哪些字段
    print("列名:", reader.fieldnames)
    
    # 打印前 5 行
    for i, row in enumerate(reader):
        if i >= 5:
            break
        print(f"--- 第{i+1}条 ---")
        for key, value in row.items():
            print(f"  {key}: {value}")