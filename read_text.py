# 读取《说文》TXT 文件
TXT_PATH="d:\\大学\\Myself\\shuowen-RAG\\shuowen.txt"

with open(TXT_PATH, 'r', encoding='utf-8') as f:   
  #（路径，模式，编码）-r = read：只能读取文件内容，不能修改、写入；文件不存在会直接报错。w write：清空原有内容，从头写入；文件不存在就新建；a append：在文件末尾追加文字，不覆盖原有内容
    lines = f.readlines()          #读取文件全部内容，按换行符 \n切割，返回一个列表lines
    #f.read()：读取全部内容，返回一整段字符串，不分行；
    #f.readline()：只读取第一行，每次调用往下读一行；
    #f.readlines()：一次性读取所有行，返回列表
print(f"总行数: {len(lines)}")      #len() ：统计列表里有多少个元素。
                                    #f "A{a}"把变量a变成字符串塞到字符串A中 
# 找"编号:"开头的行（数据行）
data_lines = [l.strip() for l in lines if l.strip().startswith("编号:")]  #l.strip()：清除一行首尾所有空白字符
print(f"数据行数: {len(data_lines)}")

