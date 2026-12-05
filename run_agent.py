import json
import os
import time
from agent_rag import run_agent
from questions import QUESTIONS

os.makedirs("logs", exist_ok=True)

results = []
for q in QUESTIONS:
    t0 = time.time()
    ans = run_agent(q["question"])
    results.append({
        "id": q["id"], "type": q["type"], "question": q["question"],
        "answer": ans, "elapsed": time.time() - t0,
    })
    print(q["id"], ans["status"],
          "ok" if ans["validation_ok"] else "ошибка валидации",
          "пусто" if ans["empty_retrieval"] else "",
          ans["stop"], "%.2f" % (time.time() - t0))

with open("logs/agent.json", "w", encoding="utf-8") as f:
    json.dump(results, f, ensure_ascii=False, indent=2)

demo = run_agent("Покажи docs/indexes, затем прочитай docs/indexes/11.3-multicolumn.md, строки 1-60")
with open("logs/agent_demo.json", "w", encoding="utf-8") as f:
    json.dump(demo, f, ensure_ascii=False, indent=2)