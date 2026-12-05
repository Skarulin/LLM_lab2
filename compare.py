import json
from collections import Counter

with open("logs/basic.json", encoding="utf-8") as f:
    basic = json.load(f)
with open("logs/agent.json", encoding="utf-8") as f:
    agent = json.load(f)

for name, rows in [("базовый", basic), ("агентский", agent)]:
    c = Counter(r["answer"]["status"] for r in rows)
    times = []
    for r in rows:
        times.append(r["elapsed"])
    times.sort()
    med = times[len(times) // 2]
    print(name, "| answered:", c["answered"], "| partial:", c["partial"],
          "| insufficient:", c["insufficient_context"], "| медиана, с:", round(med, 2))

tools = Counter()
for r in agent:
    for e in r["answer"]["log"]:
        tools[e["tool"]] += 1
print("инструменты агента:", dict(tools))

for b, a in zip(basic, agent):
    print(b["id"], b["type"], "| базовый:", b["answer"]["status"], "| агент:", a["answer"]["status"])