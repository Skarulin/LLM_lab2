from langchain_core.prompts import ChatPromptTemplate
from llm import get_llm, extract_json
from retrieval import search_docs, resolve_sources
from schema import RAGAnswer

PROMPT = """Ты отвечаешь по документации PostgreSQL 17.
Опирайся только на фрагменты ниже. У каждого фрагмента есть ID в [скобках].
Если фрагменты подтверждают только часть ответа — status = partial.
Если данных нет — status = insufficient_context и коротко объясни, чего не хватает.
Верни только JSON без обёрток и комментариев, поля: answer (строка), source_ids (список строк), status (answered | partial | insufficient_context). URL не придумывай.

Фрагменты:
{context}

Вопрос: {question}"""

def run_basic(question, k=5, max_chars=6000):
    hits = search_docs(question, k=k)
    retrieved = []
    for h in hits:
        retrieved.append(h["chunk_id"])
    if not hits:
        return {
            "answer": "поиск не вернул фрагментов", "source_ids": [],
            "status": "insufficient_context", "validation_ok": True,
            "empty_retrieval": True, "retrieved_ids": [], "used_ids": [], "sources": [],
        }

    parts = []
    used = set()
    total = 0
    for h in hits:
        block = "[" + h["chunk_id"] + "] " + h["path"] + ":" + str(h["start_line"]) + "-" + str(h["end_line"]) + "\n" + h["text"] + "\n\n"
        if total + len(block) > max_chars:
            break
        parts.append(block)
        used.add(h["chunk_id"])
        total += len(block)

    chain = ChatPromptTemplate.from_template(PROMPT) | get_llm()
    resp = chain.invoke({"context": "".join(parts), "question": question})
    data = extract_json(resp.content)

    if data is None:
        return {
            "answer": "модель вернула не-JSON", "source_ids": [],
            "status": "insufficient_context", "validation_ok": False,
            "empty_retrieval": False, "retrieved_ids": retrieved,
            "used_ids": list(used), "sources": [], "raw_answer": resp.content,
        }
    try:
        ans = RAGAnswer(**data)
    except Exception:
        return {
            "answer": "ответ не прошёл схему", "source_ids": [],
            "status": "insufficient_context", "validation_ok": False,
            "empty_retrieval": False, "retrieved_ids": retrieved,
            "used_ids": list(used), "sources": [], "raw_answer": resp.content,
        }
    for cid in ans.source_ids:
        if cid not in used:
            return {
                "answer": "модель сослалась на ID вне контекста", "source_ids": [],
                "status": "insufficient_context", "validation_ok": False,
                "empty_retrieval": False, "retrieved_ids": retrieved,
                "used_ids": list(used), "sources": [], "raw_answer": resp.content,
            }
    if ans.status != "insufficient_context" and len(ans.source_ids) == 0:
        return {
            "answer": "нет ссылок при ответе", "source_ids": [],
            "status": "insufficient_context", "validation_ok": False,
            "empty_retrieval": False, "retrieved_ids": retrieved,
            "used_ids": list(used), "sources": [], "raw_answer": resp.content,
        }
    return {
        "answer": ans.answer, "source_ids": ans.source_ids, "status": ans.status,
        "validation_ok": True, "empty_retrieval": False,
        "retrieved_ids": retrieved, "used_ids": list(used),
        "sources": resolve_sources(ans.source_ids),
    }