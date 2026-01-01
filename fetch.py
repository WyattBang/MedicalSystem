import os
import time
import json
import csv
import re
import requests
import xml.etree.ElementTree as ET
from dotenv import load_dotenv


BASE = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"

# 环境变量
load_dotenv()
API_KEY = os.getenv("NCBI_API_KEY", "").strip()
EMAIL = os.getenv("NCBI_EMAIL", "your_email@example.com").strip()
TOOL = os.getenv("NCBI_TOOL", "patient-help-project").strip()

# 疾病列表
DISEASES = [
    "prolactinoma",          # 泌乳素瘤
    '"type 2 diabetes mellitus"[Title/Abstract]',          # 2型糖尿病
    '"hypertension"[Title/Abstract]',                       # 高血压
    '"thyroid nodule"[Title/Abstract]',                     # 甲状腺结节
    '"gastroesophageal reflux disease"[Title/Abstract]',    # 胃食管反流（GERD）
]

RETMAX_PER_DISEASE = 10       # 每个疾病抓取多少篇
SLEEP_SECONDS = 0.2          # 节流

def slugify(name: str) -> str:
    """将疾病名转成安全文件名：小写、空格->下划线、去掉特殊字符"""
    name = name.strip().lower()
    name = re.sub(r"\s+", "_", name)
    name = re.sub(r"[^a-z0-9_]+", "", name)
    return name or "unknown"

def build_term(disease: str) -> str:
    """
    如果 disease 已经包含 PubMed 字段限定（如 [Title/Abstract] / [MeSH Terms]），则直接使用；
    否则默认加上 [Title/Abstract]。
    """
    d = disease.strip()
    if "[" in d and "]" in d:
        return d
    return f"{d}[Title/Abstract]"

def esearch(term: str, retmax: int = 10):
    url = f"{BASE}/esearch.fcgi"
    params = {
        "db": "pubmed",
        "term": term,
        "retmax": retmax,
        "retmode": "json",
        "api_key": API_KEY or None,
        "email": EMAIL,
        "tool": TOOL,
    }
    # 去掉 None 参数
    params = {k: v for k, v in params.items() if v}
    r = requests.get(url, params=params, timeout=30)
    r.raise_for_status()
    return r.json()["esearchresult"]["idlist"]

def efetch_xml(pmids):
    url = f"{BASE}/efetch.fcgi"
    params = {
        "db": "pubmed",
        "id": ",".join(pmids),
        "retmode": "xml",
        "api_key": API_KEY or None,
        "email": EMAIL,
        "tool": TOOL,
    }
    params = {k: v for k, v in params.items() if v}
    r = requests.get(url, params=params, timeout=60)
    r.raise_for_status()
    return r.text

def parse_pubmed_xml(xml_text: str):
    root = ET.fromstring(xml_text)
    out = []
    for article in root.findall(".//PubmedArticle"):
        pmid = article.findtext(".//PMID") or ""
        title = article.findtext(".//ArticleTitle") or ""

        abstract_parts = []
        for ab in article.findall(".//Abstract/AbstractText"):
            label = ab.attrib.get("Label")
            txt = "".join(ab.itertext()).strip()
            if not txt:
                continue
            abstract_parts.append(f"{label}: {txt}" if label else txt)

        abstract = "\n".join(abstract_parts).strip()
        out.append({"pmid": pmid, "title": title, "abstract": abstract})
    return out

def save_records(disease_slug: str, term: str, records):
    os.makedirs("data", exist_ok=True)

    payload = {
        "disease": disease_slug,
        "term": term,
        "count": len(records),
        "records": records,
    }

    json_path = os.path.join("data", f"{disease_slug}_records.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    csv_path = os.path.join("data", f"{disease_slug}_records.csv")
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["pmid", "title", "abstract"])
        writer.writeheader()
        for r in records:
            writer.writerow({
                "pmid": r.get("pmid", ""),
                "title": r.get("title", ""),
                "abstract": r.get("abstract", ""),
            })

    print(f"Saved -> {json_path} and {csv_path}")

def fetch_one_disease(disease: str, retmax: int = 10):
    term = build_term(disease)
    pmids = esearch(term, retmax=retmax)
    print(f"\nDisease: {disease}")
    print(f"Term:    {term}")
    print(f"PMIDs:   {pmids}")

    if not pmids:
        # 也存一个空文件，便于前端显示“该疾病暂时无结果”
        return term, []

    # 轻微节流，避免紧接着打 efetch
    time.sleep(SLEEP_SECONDS)

    xml_text = efetch_xml(pmids)
    records = parse_pubmed_xml(xml_text)
    return term, records

def main():
    for disease in DISEASES:
        term, records = fetch_one_disease(disease, retmax=RETMAX_PER_DISEASE)
        disease_slug = slugify(disease)
        save_records(disease_slug, term, records)

        time.sleep(SLEEP_SECONDS)

if __name__ == "__main__":
    main()
