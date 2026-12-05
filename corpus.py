import os
import requests
from datetime import date
from bs4 import BeautifulSoup
from markdownify import markdownify

PAGES = [
    ("https://www.postgresql.org/docs/17/indexes-intro.html", "docs/indexes/11.1-intro.md"),
    ("https://www.postgresql.org/docs/17/indexes-types.html", "docs/indexes/11.2-types.md"),
    ("https://www.postgresql.org/docs/17/indexes-multicolumn.html", "docs/indexes/11.3-multicolumn.md"),
    ("https://www.postgresql.org/docs/17/indexes-ordering.html", "docs/indexes/11.4-ordering.md"),
    ("https://www.postgresql.org/docs/17/indexes-bitmap-scans.html", "docs/indexes/11.5-bitmap.md"),
    ("https://www.postgresql.org/docs/17/indexes-unique.html", "docs/indexes/11.6-unique.md"),
    ("https://www.postgresql.org/docs/17/indexes-expressional.html", "docs/indexes/11.7-expressional.md"),
    ("https://www.postgresql.org/docs/17/indexes-partial.html", "docs/indexes/11.8-partial.md"),
    ("https://www.postgresql.org/docs/17/indexes-index-only-scans.html", "docs/indexes/11.9-index-only.md"),
    ("https://www.postgresql.org/docs/17/indexes-opclass.html", "docs/indexes/11.10-opclass.md"),
    ("https://www.postgresql.org/docs/17/indexes-collations.html", "docs/indexes/11.11-collations.md"),
    ("https://www.postgresql.org/docs/17/indexes-examine.html", "docs/indexes/11.12-examining.md"),
    ("https://www.postgresql.org/docs/17/using-explain.html", "docs/query-plans/14.1-using-explain.md"),
]

def download_html(url, out_path):
    resp = requests.get(url, timeout=60)
    resp.raise_for_status()
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(resp.text)

def html_to_markdown(html_path, md_path, source_url):
    with open(html_path, "r", encoding="utf-8") as f:
        soup = BeautifulSoup(f.read(), "lxml")
    main = soup.find("div", {"id": "docContent"}) or soup.find("body")
    for tag in main.find_all(["script", "style", "nav", "header", "footer"]):
        tag.decompose()
    body = markdownify(str(main), heading_style="ATX", code_language="sql")
    os.makedirs(os.path.dirname(md_path), exist_ok=True)
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("Source URL: " + source_url + "\n")
        f.write("Downloaded: " + date.today().isoformat() + "\n\n")
        f.write(body)

def build_corpus():
    for url, rel_md in PAGES:
        html_path = os.path.join("raw_html", rel_md.replace(".md", ".html"))
        md_path = os.path.join("corpus_md", rel_md)
        download_html(url, html_path)
        html_to_markdown(html_path, md_path, url)
        print("saved:", md_path)