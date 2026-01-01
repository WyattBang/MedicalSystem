import os
import json
import streamlit as st

DATA_DIR = "data"

st.set_page_config(page_title="患者帮助项目 - 文献库", layout="wide")
st.title("患者帮助项目：疾病文献库（Abstracts）")

# 1) 扫描 data 目录，找出所有 *_records.json 文件作为“疾病类别”
if not os.path.isdir(DATA_DIR):
    st.warning("未找到 data/ 目录。请先运行抓取脚本生成 data/*.json 文件。")
    st.stop()

files = [f for f in os.listdir(DATA_DIR) if f.endswith("_records.json")]
if not files:
    st.warning("data/ 目录下没有 *_records.json。请先抓取并保存数据。")
    st.stop()

# 将文件名映射为疾病名：prolactinoma_records.json -> prolactinoma
disease_names = sorted([f.replace("_records.json", "") for f in files])

# 2) 左侧选择疾病
st.sidebar.header("疾病选择")
selected = st.sidebar.selectbox("选择一个疾病类别", disease_names)

# 3) 读取对应 JSON
path = os.path.join(DATA_DIR, f"{selected}_records.json")
with open(path, "r", encoding="utf-8") as f:
    payload = json.load(f)
    records = payload["records"]

st.subheader(f"{selected}（共 {len(records)} 篇）")

# 4) 简单搜索（按标题/摘要关键词过滤）
q = st.text_input("关键词搜索（标题/摘要）", value="")
if q.strip():
    q_lower = q.lower()
    records = [
        r for r in records
        if (r.get("title","").lower().find(q_lower) >= 0) or (r.get("abstract","").lower().find(q_lower) >= 0)
    ]
    st.caption(f"筛选后：{len(records)} 篇")

# 5) 展示：论文列表 + 点开看摘要
for r in records:
    pmid = r.get("pmid", "")
    title = r.get("title", "").strip() or "(No title)"
    abstract = r.get("abstract", "").strip() or "(No abstract)"

    with st.expander(f"{title}  | PMID: {pmid}"):
        st.write(abstract)
        if pmid:
            st.markdown(f"PubMed 链接：https://pubmed.ncbi.nlm.nih.gov/{pmid}/")
