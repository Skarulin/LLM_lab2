import json
import time
from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool
from llm import get_llm, extract_json
from retrieval import (
    search_docs, search_fulltext, grep_corpus, list_dir, read_file,
    resolve_sources, all_chunks,
)
from chunking import chunks_for_line_range
from schema import RAGAnswer

SYSTEM = """Ты агент по документации PostgreSQL 17.
Выбирай инструмент под задачу: search_docs — для общих вопросов,
search_fulltext — для нескольких терминов, grep_corpus — для точных идентификаторов,
list_dir/read_file — для чтения разделов целиком.
Если данных не хватает, остановись и скажи об этом."""

FINAL = """Собери ответ по фрагментам ниже.
Верни ТОЛЬКО JSON без обёрток и комментариев, поля:
answer (строка), source_ids (список строк — ID из [скобок]), status (answered | partial | insufficient_context).

Вопрос: {question}

Фрагменты:
{context}"""

@tool
def tool_search_docs(query: str, k: int = 5):
    """Векторный поиск по документации. query — запрос, k — сколько фрагментов вернуть."""
    return search_docs(query, k=k)

@tool
def tool_search_fulltext(query: str, k: int = 5):
    """Полнотекстовый поиск BM25 по словам. query — запрос, k — сколько фрагментов вернуть."""
    return search_fulltext(query, k=k)

@tool
def tool_grep(pattern: str, dir: str = ".", max_matches: int = 20):
    """Поиск регулярного выражения по Markdown-файлам корпуса. pattern — шаблон, dir — каталог, max_matches — предел совпадений."""
    return grep_corpus(pattern, dir=dir, max_matches=max_matches)

@tool
def tool_list_dir(path: str = "."):
    """Список файлов и каталогов внутри корпуса. path — относительный путь."""
    return list_dir(path)

@tool
def tool_read_file(path: str, start: int = 1, end: int = 0):
    """Прочитать диапазон строк файла. path — путь, start — с какой строки, end — по какую (0 = 100 строк)."""
    return read_file(path, start=start, end=end)

TOOLS = [tool_search_docs, tool_search_fulltext, tool_grep, tool_list_dir, tool_read_file]
BY_NAME = {}
for t in TOOLS:
    BY_NAME[t.name] = t.func

def collect_ids(result):
    ids = []
    for item in result:
        if type(item) != dict:
            continue
        if "chunk_id" in item:
            ids.append(item["chunk_id"])
        if "chunk_ids" in item:
            for cid in item["chunk_ids"]:
                ids.append(cid)
        if "path" in item and "start" in item and "end" in item:
            for cid in chunks_for_line_range(all_chunks(), item["path"], item["start"], item["end"]):
                ids.append(cid)
    return ids

def run_agent(question, max_steps=8, max_chars=6000):
    llm = get_llm().bind_tools(TOOLS)
    messages = [SystemMessage(content=SYSTEM), HumanMessage(content=question)]
    log = []
    used = set()
    start = time.time()
    stop = "limit_reached"
    step = 0

    for step in range(max_steps):
        resp = llm.invoke(messages)
        messages.append(resp)
        if not resp.tool_calls:
            stop = "model_finished"
            break
        for call in resp.tool_calls:
            fn = BY_NAME.get(call["name"])
            if fn is None:
                result = [{"error": "нет инструмента: " + call["name"]}]
            else:
                try:
                    result = fn(**call["args"])
                except Exception as e:
                    result = [{"error": str(e)}]
            ids = collect_ids(result)
            for cid in ids:
                used.add(cid)
            log.append({
                "step": step, "tool": call["name"], "args": call["args"],
                "ids": ids, "result": result,
            })
            messages.append(ToolMessage(
                content=json.dumps(result, ensure_ascii=False, default=str),
                tool_call_id=call["id"]))

    chunks = {}
    for c in all_chunks():
        chunks[c["chunk_id"]] = c

    parts = []
    total = 0
    for cid in used:
        c = chunks.get(cid)
        if c is None:
            continue
        block = "[" + cid + "] " + c["path"] + ":" + str(c["start_line"]) + "-" + str(c["end_line"]) + "\n" + c["text"] + "\n\n"
        if total + len(block) > max_chars:
            break
        parts.append(block)
        total += len(block)

    prompt = FINAL.format(question=question, context="".join(parts))
    resp = get_llm().invoke([HumanMessage(content=prompt)])
    data = extract_json(resp.content)

    if data is None:
        ans = RAGAnswer(answer="модель вернула не-JSON", source_ids=[], status="insufficient_context")
        validation_ok = False
    else:
        try:
            ans = RAGAnswer(**data)
        except Exception:
            ans = RAGAnswer(answer="не прошло схему", source_ids=[], status="insufficient_context")
            validation_ok = False
        else:
            real = []
            for cid in ans.source_ids:
                if cid in used:
                    real.append(cid)
            if ans.status != "insufficient_context" and len(real) == 0:
                ans = RAGAnswer(answer="ссылки не из контекста", source_ids=[], status="insufficient_context")
                validation_ok = False
            else:
                ans.source_ids = real
                validation_ok = True

    return {
        **ans.model_dump(),
        "validation_ok": validation_ok,
        "empty_retrieval": len(log) == 0,
        "sources": resolve_sources(ans.source_ids),
        "used_ids": list(used),
        "log": log,
        "stop": stop,
        "elapsed": time.time() - start,
        "steps": step + 1,
        "tool_calls": len(log),
        "raw_answer": resp.content,
    }