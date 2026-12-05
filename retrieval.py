import json
import re
from pathlib import Path
import faiss
import numpy as np
from sentence_transformers import SentenceTransformer
from rank_bm25 import BM25Okapi
from chunking import chunks_for_line_range

ENCODER = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

def all_chunks():
    with open("indexes/chunks_structural.json", encoding="utf-8") as f:
        return json.load(f)

def _safe(rel):
    base = Path("corpus_md").resolve()
    p = (base / rel).resolve()
    if str(p).startswith(str(base)):
        return p
    return None

def search_docs(query, k=5):
    model = SentenceTransformer(ENCODER)
    qv = model.encode([query], normalize_embeddings=True)
    index = faiss.read_index("indexes/faiss_structural.index")
    _, ids = index.search(np.asarray(qv, dtype=np.float32), k)
    chunks = all_chunks()
    result = []
    for i in ids[0]:
        if i != -1:
            result.append(chunks[int(i)])
    return result

def search_fulltext(query, k=5):
    with open("indexes/bm25_corpus.json", encoding="utf-8") as f:
        payload = json.load(f)
    bm25 = BM25Okapi(payload["tokenized"])
    return bm25.get_top_n(query.lower().split(), payload["chunks"], n=k)

def grep_corpus(pattern, dir=".", max_matches=20):
    root = _safe(dir)
    if root is None or not root.is_dir():
        return [{"error": "нет каталога: " + dir}]
    try:
        rx = re.compile(pattern)
    except re.error as e:
        return [{"error": "плохая регулярка: " + str(e)}]
    chunks = all_chunks()
    base = Path("corpus_md").resolve()
    out = []
    for f in sorted(root.rglob("*.md")):
        rel = str(f.relative_to(base))
        lines = f.read_text(encoding="utf-8").splitlines()
        for i, line in enumerate(lines, 1):
            if rx.search(line):
                out.append({
                    "path": rel, "line": i, "text": line.strip(),
                    "chunk_ids": chunks_for_line_range(chunks, rel, i, i),
                })
                if len(out) >= max_matches:
                    return out
    return out

def list_dir(rel_path="."):
    p = _safe(rel_path)
    if p is None or not p.is_dir():
        return [{"error": "нет каталога: " + rel_path}]
    items = []
    for x in sorted(p.iterdir()):
        if x.is_dir():
            items.append({"name": x.name, "type": "dir"})
        else:
            items.append({"name": x.name, "type": "file"})
    return items

def read_file(rel_path, start=1, end=0):
    p = _safe(rel_path)
    if p is None or not p.is_file():
        return [{"error": "нет файла: " + rel_path}]
    lines = p.read_text(encoding="utf-8").splitlines()
    if end <= 0:
        end = min(start + 100, len(lines))
    return [{
        "path": rel_path, "start": start, "end": end,
        "text": "\n".join(lines[start - 1:end]),
    }]

def resolve_sources(ids):
    by_id = {}
    for c in all_chunks():
        by_id[c["chunk_id"]] = c
    out = []
    for i in ids:
        c = by_id.get(i)
        if c is None:
            continue
        out.append({
            "chunk_id": i, "url": c["url"], "path": c["path"],
            "start_line": c["start_line"], "end_line": c["end_line"],
        })
    return out