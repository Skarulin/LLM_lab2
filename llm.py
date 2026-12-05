import json
import re
from langchain_openai import ChatOpenAI
from config import get_api_token, get_base_url, get_model_name

def get_llm():
    return ChatOpenAI(
        model=get_model_name(),
        base_url=get_base_url(),
        api_key=get_api_token(),
        temperature=0,
    )

def extract_json(raw_text: str):
    text = raw_text.strip()
    fence = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if fence:
        text = fence.group(1)
    else:
        first = text.find("{")
        last = text.rfind("}")
        if first != -1 and last != -1 and last > first:
            text = text[first:last + 1]
    try:
        return json.loads(text)
    except Exception:
        return None