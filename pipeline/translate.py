import re
import httpx
from config import GROQ_API_KEY, TARGET_LANG

GROQ_CHAT_URL = "https://api.groq.com/openai/v1/chat/completions"
MODEL = "qwen/qwen3.8-27b"

LANG_NAMES = {
    "ta": "Tamil",
    "hi": "Hindi",
    "ml": "Malayalam",
    "ja": "Japanese",
    "fr": "French",
    "zh-CN": "Simplified Chinese",
    "en": "English",
}

_client = httpx.Client(timeout=httpx.Timeout(20.0, connect=10.0))


def translate_text(text: str, target_lang: str = TARGET_LANG) -> str:
    if not text or not GROQ_API_KEY:
        return text
    lang_name = LANG_NAMES.get(target_lang, target_lang)
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": MODEL,
        "temperature": 0.1,
        "max_tokens": 150,
        "messages": [
            {
                "role": "system",
                "content": (
                    f"You are an expert subtitle translator. Translate the spoken dialogue into natural, "
                    f"grammatically correct {lang_name}. Capture the true conversational meaning and idioms "
                    f"(never translate literally word-for-word). Output ONLY the {lang_name} translation, nothing else."
                ),
            },
            {"role": "user", "content": text},
        ],
    }
    try:
        resp = _client.post(GROQ_CHAT_URL, headers=headers, json=payload)
        resp.raise_for_status()
        out = resp.json()["choices"][0]["message"]["content"].strip()
        out = re.sub(r"<think>.*?</think>", "", out, flags=re.DOTALL).strip()
        return out or text
    except Exception as e:
        print(f"[Translate Error] {e}", flush=True)
        return text
