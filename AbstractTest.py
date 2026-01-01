import time
import requests
import xml.etree.ElementTree as ET
import json
import csv
import os

BASE = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
API_KEY = "cb2d872914550ef1f70e00644321a765f107"
EMAIL = "zb18267427769@outlook.com"
TOOL = "patient-help-project"

def esearch(term, retmax=20):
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
    r = requests.get(url, params={k:v for k,v in params.items() if v})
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
    r = requests.get(url, params={k:v for k,v in params.items() if v})
    r.raise_for_status()
    return r.text

def parse_pubmed_xml(xml_text):
    root = ET.fromstring(xml_text)
    out = []
    for article in root.findall(".//PubmedArticle"):
        pmid = article.findtext(".//PMID")
        title = article.findtext(".//ArticleTitle") or ""
        # AbstractText 可能有多段、还可能带 Label（结构化摘要）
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

# 1) 搜索 prolactinoma 相关文献
term = "prolactinoma[Title/Abstract]"
pmids = esearch(term, retmax=10)
print("PMIDs:", pmids)

# 2) 拉取并解析摘要（示例：批量一次取 20 篇）
xml_text = efetch_xml(pmids)

# 3) 抽取 title + abstract
records = parse_pubmed_xml(xml_text)

json_path = os.path.join("data", "prolactinoma_records.json")
with open(json_path, "w", encoding="utf-8") as f:
    json.dump(records, f, ensure_ascii=False, indent=2)
print(f"Saved JSON -> {json_path}")

csv_path = os.path.join("data", "prolactinoma_records.csv")
with open(csv_path, "w", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=["pmid", "title", "abstract"])
    writer.writeheader()
    for r in records:
        writer.writerow({
            "pmid": r.get("pmid", ""),
            "title": r.get("title", ""),
            "abstract": r.get("abstract", "")
        })
print(f"Saved CSV -> {csv_path}")

for r in records[:5]:
    print("______")
    print(r["pmid"])
    print(r["title"])
    print(r["abstract"][:500], "..." if len(r["abstract"]) > 500 else "")
