import json
import os
import time
from base_rag import run_basic
from questions import QUESTIONS

os.makedirs("logs", exist_ok=True)

results = []
for q in QUESTIONS:
    t0 = time.time()
    ans = run_basic(q["question"])
    results.append({
        "id": q["id"], "type": q["type"], "question": q["question"],
        "answer": ans, "elapsed": time.time() - t0,
    })
    print(q["id"], ans["status"],
          "ok" if ans["validation_ok"] else "ошибка валидации",
          "пусто" if ans["empty_retrieval"] else "",
          "%.2f" % (time.time() - t0))

with open("logs/basic.json", "w", encoding="utf-8") as f:
    json.dump(results, f, ensure_ascii=False, indent=2)