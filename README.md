# 📚 说文解字 · 全功能数字词典 + RAG 智能问答

> 《说文解字》在线词典 + AI 问答系统。集**许慎原文**、**段玉裁注**、**出土文献**于一体，支持**智能检索**与**大模型问答**。
>
> **数字人文实践项目** · 中国人民大学文学院

![截图](img/screenshot.png)

---

## ✨ 功能

| 功能 | 说明 |
|------|------|
| 🔍 **查字** | 输入汉字，查看说文原文、段注、拼音、反切、部首、出土文献出处 |
| 🤖 **AI 问答** | 基于 RAG 检索增强生成，回答关于《说文》字义、六书、体例等问题 |
| 📂 **部首浏览** | 按 540 部首浏览字头 |
| 🔗 **多源融合** | 说文原文 + 段玉裁注 + 课程材料 联合检索 |
| 📖 **古籍扫描** | （私密版）季旭昇《说文新证》扫描页查看 |

## ⚠️ 公共版说明

本仓库为 **公共演示版**，因版权原因：

- ✅ 完整代码已开源（MIT 许可）
- ❌ **不包含数据文件**（《说文》原文、段注、出土文献数据等）
- ❌ **不包含古籍扫描页**（季旭昇《说文新证》1,347 页）
- ❌ **不包含小篆字体文件**

如需完整版（含全部数据 + 古籍扫描 + 一键运行），请联系作者。

> **运行前请先自行准备数据**，详见下方说明。

---

## 🏗 架构

```
用户问题
    ↓
┌─ RAG 引擎 ──────────────────┐
│  TF-IDF 检索（字级 n-gram）  │  ← config.py 控制检索策略
│  + 字段精确过滤（部首/字头）  │
│  + 概念匹配（六书/古文等）    │
    ↓
┌─ 检索结果拼入 Context ──────┐
    ↓
┌─ Ollama LLM 生成回答 ───────┐
    ↓
带出处引用的答案
```

**换书设计**：只需修改 `config.py`，系统即可切换为《论语》《史记》《红楼梦》等其他古籍。详见 [`如何换书.md`](如何换书.md)。

## 🛠 技术栈

- **前端**：Streamlit
- **检索**：TF-IDF（`sklearn`，char-level n-gram 1~3）
- **LLM**：Ollama（默认 `qwen2:7b`）
- **向量库（备选）**：ChromaDB
- **数据**：JSON + 文本分析

## 📦 安装

### 前置要求

- Python 3.10+
- [Ollama](https://ollama.com/)（本地 LLM）

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 安装 Ollama 模型

```bash
ollama pull qwen2:7b
```

### 3. 准备数据

本项目**不包含数据文件**，需自行准备。详见 [`如何换书.md`](如何换书.md)。

**数据格式**（`data/shuowen_clean.json`）：

```json
[
  {
    "id": 1,
    "char": "一",
    "bushou": "一部",
    "pinyin": ["yi"],
    "shuowen": "惟初太始，道立於一，造分天地，化成萬物。",
    "fanqie": "於悉切"
  }
]
```

如果你需要《说文》原文数据，可通过以下方式获取：
- 从 [ctext.org](https://ctext.org/) 等开放平台获取
- 或使用 `scripts/` 下的脚本从自有数据源构建

### 4. 运行

```bash
# 可选：构建 TF-IDF 索引
python rag_engine.py

# 启动 Web 界面
streamlit run app.py
```

浏览器打开 `http://localhost:8501`。

## 📁 项目结构

```
shuowen-RAG/
├── app.py                 # Streamlit Web 应用
├── rag_engine.py          # RAG 核心引擎（TF-IDF + Ollama）
├── config.py              # 配置中心（换书改这里）
├── ingest_data.py         # ChromaDB 入库脚本
├── requirements.txt       # Python 依赖
├── 如何换书.md             # 换书指南
│
├── data/                  # 数据目录（自行准备）
├── static/                # 静态资源
├── scripts/               # 数据构建脚本
│   ├── fill_squares.py
│   ├── parse_txt.py
│   └── txt_to_json.py
│
├── build_multisource.py   # 多源数据构建（本地环境依赖）
├── fetch_duanzhu.py       # ctext.org 段注爬虫
├── parse_duanzhu.py       # 段注 DOCX 解析
├── parse_mastameta.py     # Mastameta MDX 解析
├── explore_data.py        # 数据探索工具
└── read_text.py           # TXT 读取示例
```

## 📜 许可证

MIT License — 详见 [LICENSE](LICENSE)

## 👩‍🎓 关于

中国人民大学文学院 Ez-goin · 数字人文实践  
2026 年 7 月

**数据来源说明**：
- 《说文解字》原文为东汉许慎著（公元100年），公有领域
- 段玉裁《说文解字注》为清代著作，公有领域
- 部分数据来自 [ctext.org](https://ctext.org/)（CC-BY 许可）
- 其他数据来源详见各构建脚本注释
