import json
import random

def read_lines(path, start, end):
    with open("corpus_md/" + path, encoding="utf-8") as f:
        lines = f.readlines()
    return "".join(lines[start - 1:end]).strip()

with open("indexes/chunks_structural.json", encoding="utf-8") as f:
    chunks = json.load(f)

print("чанк открывается по своим строкам")
for c in random.sample(chunks, 5):
    file_slice = read_lines(c["path"], c["start_line"], c["end_line"])
    ok = c["text"][:200] in file_slice or file_slice[:200] in c["text"]
    print(c["chunk_id"], c["path"], c["start_line"], c["end_line"],
          "ок" if ok else "НЕ СОВПАЛО")

print()
print("по пути и строке находим ID фрагмента")
for c in random.sample(chunks, 5):
    mid = (c["start_line"] + c["end_line"]) // 2
    ids = []
    for other in chunks:
        if other["path"] != c["path"]:
            continue
        if other["start_line"] <= mid <= other["end_line"]:
            ids.append(other["chunk_id"])
    print(c["path"], "строка", mid, "id:", ids,
          "ок" if c["chunk_id"] in ids else "НЕ СОВПАЛО")

print()
print("URL есть у каждого чанка")
bad = 0
for c in chunks:
    if not c["url"].startswith("https://www.postgresql.org/docs/17/"):
        bad += 1
print("чанков", len(chunks), "без URL", bad)