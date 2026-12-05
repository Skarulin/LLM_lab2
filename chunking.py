import json
import hashlib
import os
import re

CORPUS_ROOT = "corpus_md"
CHUNKS_STRUCTURAL = "indexes/chunks_structural.json"
CHUNKS_FIXED = "indexes/chunks_fixed.json"
SOURCE_MAP = "indexes/chunk_source_map.json"

CHUNK_FIXED_SIZE = 1200
CHUNK_FIXED_OVERLAP = 200
CHUNK_STRUCTURAL_MIN = 1800

def make_chunk_id(rel_path, start_line, end_line):
    raw = rel_path + ":" + str(start_line) + ":" + str(end_line)
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:12]

def make_chunk(rel_path, url, text_lines, start, end):
    text = "".join(text_lines).strip()
    if not text:
        return None
    return {
        "chunk_id": make_chunk_id(rel_path, start, end),
        "text": text,
        "source_type": "doc",
        "path": rel_path,
        "start_line": start,
        "end_line": end,
        "url": url,
    }

def chunk_structural(md_path, rel_path, url):
    with open(md_path, "r", encoding="utf-8") as f:
        lines = f.readlines()
    chunks = []
    current_start = 1
    current_lines = []
    in_code = False

    for i, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith("```"):
            in_code = not in_code
        is_heading = bool(re.match(r"^#{1,4}\s", stripped))
        if not in_code and is_heading and current_lines:
            chunk = make_chunk(rel_path, url, current_lines, current_start, i - 1)
            if chunk is not None:
                chunks.append(chunk)
            current_lines = []
            current_start = i

        current_lines.append(line)

        current_size = len("".join(current_lines))
        if not in_code and stripped == "" and current_size > CHUNK_STRUCTURAL_MIN:
            chunk = make_chunk(rel_path, url, current_lines, current_start, i)
            if chunk is not None:
                chunks.append(chunk)
            current_lines = []
            current_start = i + 1

    if current_lines:
        chunk = make_chunk(rel_path, url, current_lines, current_start, len(lines))
        if chunk is not None:
            chunks.append(chunk)
    return chunks

def chunk_fixed(md_path, rel_path, url):
    with open(md_path, "r", encoding="utf-8") as f:
        text = f.read()
    chunks = []
    start_char = 0
    while start_char < len(text):
        end_char = min(start_char + CHUNK_FIXED_SIZE, len(text))
        piece = text[start_char:end_char]
        start_line = text[:start_char].count("\n") + 1
        end_line = start_line + piece.count("\n")
        chunk = make_chunk(rel_path, url, [piece], start_line, end_line)
        if chunk is not None:
            chunks.append(chunk)
        start_char += CHUNK_FIXED_SIZE - CHUNK_FIXED_OVERLAP
    return chunks

def chunks_for_line_range(chunks, path, start_line, end_line):
    ids = []
    for c in chunks:
        if c["path"] != path:
            continue
        if c["start_line"] <= end_line and start_line <= c["end_line"]:
            ids.append(c["chunk_id"])
    return ids

def build_chunks_all():
    structural_chunks = []
    fixed_chunks = []
    for root, _dirs, files in os.walk(CORPUS_ROOT):
        for name in files:
            if not name.endswith(".md"):
                continue
            abs_path = os.path.join(root, name)
            rel_path = os.path.relpath(abs_path, CORPUS_ROOT)
            with open(abs_path, "r", encoding="utf-8") as f:
                head_lines = f.readlines()
            url = ""
            for line in head_lines:
                if line.startswith("Source URL:"):
                    url = line.split(":", 1)[1].strip()
                    break
            structural_chunks.extend(chunk_structural(abs_path, rel_path, url))
            fixed_chunks.extend(chunk_fixed(abs_path, rel_path, url))

    os.makedirs(os.path.dirname(CHUNKS_STRUCTURAL), exist_ok=True)
    with open(CHUNKS_STRUCTURAL, "w", encoding="utf-8") as f:
        json.dump(structural_chunks, f, ensure_ascii=False, indent=2)
    with open(CHUNKS_FIXED, "w", encoding="utf-8") as f:
        json.dump(fixed_chunks, f, ensure_ascii=False, indent=2)
    print("structural chunks:", len(structural_chunks))
    print("fixed chunks:", len(fixed_chunks))

def build_source_map():
    with open(CHUNKS_STRUCTURAL, "r", encoding="utf-8") as f:
        chunks = json.load(f)
    source_map = {}
    for c in chunks:
        key = c["path"] + ":" + str(c["start_line"]) + "-" + str(c["end_line"])
        source_map[key] = c["chunk_id"]
    with open(SOURCE_MAP, "w", encoding="utf-8") as f:
        json.dump(source_map, f, ensure_ascii=False, indent=2)