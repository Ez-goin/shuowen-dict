"""
《说文解字》全功能词典 + AI 问答
================================
"""

import streamlit as st
import json, os, re, base64
from datetime import datetime

st.set_page_config(page_title="说文解字·全功能词典", page_icon="📚", layout="wide")

# ============================================================
CSS = """
<style>
@font-face { font-family: 'FZ-Zhuan'; src: url('/static/fonts/FZ-Zhuan.woff') format('woff'); }
.seal-big { font-family: 'FZ-Zhuan', serif; font-size: 140px; color: #6B3A1F; text-align: center; line-height: 1.3; }
.seal-caption { font-size: 13px; color: #999; text-align: center; margin-top: -10px; }
.sw-box { background: linear-gradient(135deg, #fdf8f0, #faf3e6); padding: 20px 24px; border-radius: 10px;
          border-left: 4px solid #c9a96e; font-family: "Noto Serif SC", serif; font-size: 17px; line-height: 2.1; }
.dz-box { background: linear-gradient(135deg, #f2f7f2, #eaf2ea); padding: 20px 24px; border-radius: 10px;
          border-left: 4px solid #6a9b6a; font-size: 15px; line-height: 2.0; }
.stats-grid { display: flex; gap: 16px; justify-content: center; flex-wrap: wrap; margin: 20px 0; }
.stat-card { background: #fff; border-radius: 10px; padding: 18px 24px; text-align: center;
             box-shadow: 0 2px 8px rgba(0,0,0,0.06); min-width: 120px; }
.stat-num { font-size: 28px; font-weight: 700; color: #6B3A1F; }
.stat-label { font-size: 12px; color: #999; margin-top: 4px; }
.footer { text-align: center; color: #bbb; font-size: 12px; margin-top: 40px; padding: 20px; }
</style>
"""

# ============================================================
# 缓存
# ============================================================
@st.cache_resource
def load_data():
    # 检查数据文件是否存在（公共版不包含数据）
    required_files = ["data/mastameta_chars.json", "data/shuowen_clean.json"]
    missing = [f for f in required_files if not os.path.exists(f)]
    if missing:
        st.error(f"⚠️ 数据文件未找到：{', '.join(missing)}")
        st.info("公共版不包含数据文件。请参考 README.md 准备数据，或联系作者获取完整版。")
        st.stop()

    with open("data/mastameta_chars.json", "r", encoding="utf-8") as f:
        mastameta = json.load(f)
    with open("data/shuowen_clean.json", "r", encoding="utf-8") as f:
        shuowen = json.load(f)
    dz_path = "data/duanzhu.json"
    if os.path.exists(dz_path):
        with open(dz_path, "r", encoding="utf-8") as f:
            duanzhu = json.load(f)
        dz_map = {}
        for r in duanzhu:
            ch, txt = r.get("char", ""), r.get("text", "") or r.get("duanzhu", "")
            if ch and txt:
                dz_map[ch] = txt
        for r in shuowen:
            if r.get("char", "") in dz_map:
                r["duanzhu"] = dz_map[r["char"]]
    sw_index = {}
    for r in shuowen:
        ch = r.get("char", "")
        if ch and not r.get("char_missing"):
            sw_index[ch] = r
    return mastameta, sw_index

@st.cache_resource
def load_rag():
    from rag_engine import BookRAG
    return BookRAG()

@st.cache_resource
def load_xinzheng_map():
    p = "data/xinzheng_pages.json"
    if not os.path.exists(p):
        return {}
    return json.load(open(p, "r", encoding="utf-8"))

@st.cache_data
def load_bushou_map():
    # 优先加载预生成的 bushou_map（加速），否则在线构建
    prebuilt = "data/bushou_map.json"
    if os.path.exists(prebuilt):
        return json.load(open(prebuilt, "r", encoding="utf-8"))
    sw_path = "data/shuowen_clean.json"
    if not os.path.exists(sw_path):
        return {}
    with open(sw_path, "r", encoding="utf-8") as f:
        sw = json.load(f)
    bm = {}
    for r in sw:
        bs = r.get("bushou", "")
        ch = r.get("char", "")
        if bs and ch and not r.get("char_missing"):
            bm.setdefault(bs, []).append(ch)
    return bm

# ============================================================
BUSHOUS = ["一部","示部","玉部","口部","走部","水部","火部","女部","手部","木部",
           "人部","心部","目部","石部","竹部","糸部","虫部","言部","車部","金部",
           "門部","阜部","隹部","雨部","食部","馬部","魚部","鳥部","鹿部","鼎部"]

# ============================================================
def render_home():
    st.title("📚 说文解字 · 全功能数字词典")
    st.markdown("集**许慎原文** · **段玉裁注** · **季旭昇新证** · **甲骨金文** · **AI 问答** 于一体")

    # 统计卡片
    cols = st.columns(6)
    stats = [("收录字头", "39,675"), ("说文原文", "9,831"), ("段注覆盖", "8,503"),
             ("新证扫描", "1,347"), ("甲骨金文编", "8部"), ("AI就绪", "✓")]
    for i, (label, val) in enumerate(stats):
        with cols[i]:
            st.markdown(f'<div class="stat-card"><div class="stat-num">{val}</div><div class="stat-label">{label}</div></div>',
                        unsafe_allow_html=True)

    st.markdown("---")
    st.subheader("🔍 开始查字")
    st.caption("在左侧输入汉字，或点击下方示例")

    cols = st.columns(10)
    examples = ["一","元","天","示","王","玉","水","火","人","女"]
    for i, ch in enumerate(examples):
        with cols[i]:
            if st.button(ch, key=f"ex_{ch}", use_container_width=True):
                st.session_state.char_input = ch
                st.rerun()


def render_char_detail(ch, mastameta, sw_index):
    info = mastameta.get(ch)
    sw_entry = sw_index.get(ch)

    # 小篆
    st.markdown(f'<div class="seal-big">{ch}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="seal-caption">小篆 · {ch}</div>', unsafe_allow_html=True)
    st.markdown("---")

    if not sw_entry:
        st.info(f"《说文》未收「{ch}」字")
        if info:
            parsed = parse_raw(info.get("raw", ""))
            _render_meta(parsed)
        render_dict_images(ch)
        return

    # 基本信息条
    bushou, pinyin, fanqie = sw_entry.get("bushou",""), "、".join(sw_entry.get("pinyin",[])), sw_entry.get("fanqie","")
    shuowen = sw_entry.get("shuowen","")
    duanzhu = sw_entry.get("duanzhu","")

    cols = st.columns([1,1,1,3])
    with cols[0]: st.metric("部首", bushou)
    with cols[1]: st.metric("拼音", pinyin)
    with cols[2]: st.metric("反切", fanqie or "—")

    # 说文原文
    st.markdown("#### 📜 说文解字")
    st.markdown(f'<div class="sw-box">{shuowen}</div>', unsafe_allow_html=True)

    # 段注
    if duanzhu and duanzhu != shuowen:
        st.markdown("#### 📖 段玉裁注")
        st.markdown(f'<div class="dz-box">{duanzhu}</div>', unsafe_allow_html=True)

    # 古籍扫描
    render_dict_images(ch)

    # 出土文献
    if info:
        parsed = parse_raw(info.get("raw", ""))
        _render_meta(parsed)
        if parsed["甲骨文"] or parsed["金文"] or parsed["楚简"]:
            st.markdown("#### 🔬 出土文献出处")
            c1, c2, c3 = st.columns(3)
            with c1:
                st.caption("**甲骨文**")
                for r in parsed["甲骨文"][:6]: st.caption(f"• {r}")
                if not parsed["甲骨文"]: st.caption("—")
            with c2:
                st.caption("**金文**")
                for r in parsed["金文"][:6]: st.caption(f"• {r}")
                if not parsed["金文"]: st.caption("—")
            with c3:
                st.caption("**楚简/秦简**")
                for r in parsed["楚简"][:6]: st.caption(f"• {r}")
                if not parsed["楚简"]: st.caption("—")


def _render_meta(parsed):
    if parsed.get("注音") or parsed.get("拼音"):
        c1, c2 = st.columns(2)
        c1.caption(f"注音：{parsed['注音'] or '—'}")
        c2.caption(f"异体：{parsed['异体'] or '—'}")


def parse_raw(raw):
    r = {"注音":"","拼音":"","异体":"","说文引用":"","甲骨文":[],"金文":[],"楚简":[],"秦简":[]}
    for p in raw.split()[1:4]:
        if any(c in p for c in "ㄅㄆㄇㄈㄉㄊㄋㄌㄍㄎㄏㄐㄑㄒㄓㄔㄕㄖㄗㄘㄙㄧㄨㄩㄚㄛㄜㄝㄞㄟㄠㄡㄢㄣㄤㄥㄦ"):
            r["注音"] = p; break
    m = re.search(r"[a-zü]+[1-5]", raw)
    if m: r["拼音"] = m.group()
    m = re.search(r"▽\s*(\S+)", raw)
    if m: r["异体"] = m.group(1)
    for kw, k in [("甲","甲骨文"),("金","金文"),("楚","楚简"),("睡虎地","秦简"),("老子","秦简")]:
        refs = re.findall(rf"{kw}\s+(\S+)", raw)
        if refs: r[k].extend(refs)
    return r


def render_dict_images(ch):
    xinzheng_map = load_xinzheng_map()
    available = []
    if ch in xinzheng_map:
        fp = f"static/img/說文新證/{xinzheng_map[ch]}"
        if os.path.exists(fp):
            available.append(("季旭昇《说文新证》", xinzheng_map[ch], fp))
    if not available:
        return
    st.markdown("#### 📖 古籍扫描页")
    for title, fname, fpath in available:
        with st.expander(f"{title} — 第{int(fname[4:8])}页"):
            with open(fpath, "rb") as f:
                b64 = base64.b64encode(f.read()).decode()
            st.markdown(f'<div style="text-align:center"><img src="data:image/png;base64,{b64}" '
                        f'style="max-width:100%;border:1px solid #e0e0e0;border-radius:4px;"></div>',
                        unsafe_allow_html=True)


# ============================================================
def render_sidebar(mastameta):
    with st.sidebar:
        st.title("📚 说文解字")
        st.caption(f"收录 {len(mastameta)} 字 · 多源综合")
        st.markdown("---")

        st.markdown("### 🔍 查字")
        char_input = st.text_input("输入", placeholder="汉字", max_chars=5, label_visibility="collapsed")

        st.markdown("### 📂 部首")
        bs = st.selectbox("选部首", [""] + BUSHOUS, format_func=lambda x: x or "— 选部首 —", label_visibility="collapsed")
        if bs:
            bm = load_bushou_map()
            chars = bm.get(bs, [])
            st.caption(f"{bs} · {len(chars)} 字")
            if chars:
                for row in range(0, min(len(chars), 80), 8):
                    cols = st.columns(8)
                    for j in range(8):
                        idx = row + j
                        if idx < len(chars):
                            with cols[j]:
                                if st.button(chars[idx], key=f"bs_{idx}", use_container_width=True):
                                    st.session_state.char_input = chars[idx]
                                    st.rerun()

        st.markdown("---")
        with st.expander("📚 数据源"):
            st.caption("许慎《说文》原文 — 9,831 条")
            st.caption("段玉裁《说文注》— 8,503 字")
            st.caption("季旭昇《说文新证》— 1,347 页扫描")
            st.caption("Mastameta 综合版 — 39,675 字")
            st.caption("课程材料 + 8部古文字编")

        if st.session_state.get("history"):
            with st.expander(f"📝 历史 ({len(st.session_state.history)})"):
                for h in reversed(st.session_state.history[-15:]):
                    if st.button(f"{h['char']} {h['time']}", key=f"h_{h['time']}"):
                        st.session_state.char_input = h['char']; st.rerun()

        with st.expander("ℹ️ 关于"):
            st.caption("中国人民大学文学院 Ez-goin · 数字人文实践")
            st.caption("Python · Streamlit · Ollama")
            st.caption("2026 年 7 月")

        st.markdown("---")
        st.caption("© 2026 Ez-goin")

    return char_input


def render_ai_tab():
    st.title("🤖 说文 AI 问答")
    st.caption("字义 · 体例 · 六书 · 段注 · 甲骨 · 金文 · 无所不问")

    cols = st.columns(3)
    qs = ["《说文》540部首的编排逻辑？","六书各是什么意思？举例说明。",
          "段玉裁注的最大贡献是什么？","示部的字有什么共同特征？",
          "《说文》古文和籀文的区别？","许慎为什么把「一」放在第一篇？"]
    for i, q in enumerate(qs):
        with cols[i%3]:
            if st.button(q, key=f"gq_{i}", use_container_width=True):
                st.session_state.gq = q; st.rerun()

    st.markdown("---")
    q = st.text_area("你的问题", placeholder="关于《说文》的任何问题...", key="gq_input", height=80, label_visibility="collapsed")
    if st.session_state.get("gq"):
        q = st.session_state.pop("gq")

    if q:
        with st.spinner("🤖 思考中..."):
            try:
                rag = load_rag()
                ans, srcs, t = rag.ask(q)
                st.markdown("### 📖 回答")
                st.markdown(ans)
                st.caption(f"检索 {t['retrieve']}s · 生成 {t['generate']}s · 参考 {len(srcs)} 条")
                with st.expander("📚 来源"):
                    for i, s in enumerate(srcs[:5]):
                        st.caption(f"{i+1}. {s.get('字头','?')} ({s.get('部首','')}) — {s.get('text','')[:120]}")
            except Exception as e:
                st.error(f"失败: {e}\n请确认 Ollama 在运行。")


# ============================================================
def main():
    st.markdown(CSS, unsafe_allow_html=True)
    if "history" not in st.session_state:
        st.session_state.history = []
    mastameta, sw_index = load_data()
    char_input = render_sidebar(mastameta)

    tab1, tab2 = st.tabs(["🔍 查字", "🤖 AI 问答"])

    with tab1:
        if "char_input" in st.session_state and st.session_state.char_input:
            char_input = st.session_state.pop("char_input")
        if not char_input:
            render_home()
        else:
            ch = char_input.strip()[0]
            if not st.session_state.history or st.session_state.history[-1]["char"] != ch:
                st.session_state.history.append({"char": ch, "time": datetime.now().strftime("%H:%M")})
            render_char_detail(ch, mastameta, sw_index)
            # 字级 AI
            st.markdown("---")
            st.caption(f"💬 关于「{ch}」的 AI 问答")
            cq = st.text_input("追问", placeholder=f"如：{ch}的甲骨文怎么解读？", key=f"cq_{ch}", label_visibility="collapsed")
            if cq:
                with st.spinner("..."):
                    try:
                        ans, _, _ = load_rag().ask(f"{ch}：{cq}")
                        st.markdown(ans)
                    except Exception as e:
                        st.error(str(e))

    with tab2:
        render_ai_tab()

    st.markdown('<div class="footer">© 2026 Ez-goin · 说文解字全功能数字词典 · 数字人文实践</div>',
                unsafe_allow_html=True)


if __name__ == "__main__":
    main()
