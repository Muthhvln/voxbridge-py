import json
import os
import time
import urllib.parse
import urllib.request
from groq import Groq

LANG_NAMES = {
    "ta": "Tamil",
    "en": "English",
    "hi": "Hindi",
    "ml": "Malayalam",
    "ja": "Japanese",
    "fr": "French",
    "zh": "Chinese (Simplified)",
    "de": "German",
    "es": "Spanish",
}

GOOGLE_LANG_MAP = {
    "zh": "zh-CN",
}

EXCLUDE_KEYWORDS = ("whisper", "orpheus", "guard", "safeguard", "tts", "embed")
PREFERRED_ORDER = ("llama-3.3", "llama-3.1", "gpt-oss-20b", "qwen", "gpt-oss-120b", "gemma")

_groq_cooldown_until = 0.0
_client = None
_cached_models = None


def _get_client(timeout: float = 12.0, max_retries: int = 0):
    global _client
    if timeout == 12.0 and max_retries == 0:
        if _client is None:
            _client = Groq(
                api_key=os.getenv("GROQ_API_KEY"),
                max_retries=0,
                timeout=12.0,
            )
        return _client
    return Groq(
        api_key=os.getenv("GROQ_API_KEY"),
        max_retries=max_retries,
        timeout=timeout,
    )


def _get_available_models(force_refresh: bool = False) -> list[str]:
    global _cached_models
    if _cached_models is not None and not force_refresh:
        return _cached_models

    try:
        raw = [m.id for m in _get_client().models.list().data]
        chat_models = [
            m for m in raw
            if not any(bad in m.lower() for bad in EXCLUDE_KEYWORDS)
        ]

        def _rank(model_id: str) -> int:
            low = model_id.lower()
            for idx, pref in enumerate(PREFERRED_ORDER):
                if pref in low:
                    return idx
            return len(PREFERRED_ORDER)

        chat_models.sort(key=_rank)
        _cached_models = chat_models
        print(f"[Groq Auto-Models] Selected order: {_cached_models[:3]}")
    except Exception as e:
        print(f"[Groq Model Discovery Error] {e}")
        _cached_models = []

    return _cached_models


def _google_translate(text: str, target_lang: str) -> str:
    tl = GOOGLE_LANG_MAP.get(target_lang, target_lang)
    try:
        url = (
            "https://translate.googleapis.com/translate_a/single"
            f"?client=gtx&sl=auto&tl={urllib.parse.quote(tl)}"
            f"&dt=t&q={urllib.parse.quote(text)}"
        )
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=12) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            translated = "".join(part[0] for part in data[0] if part and part[0])
            return translated.strip() or text
    except Exception as e:
        print(f"[Fallback Error] {e}")
        return text


def translate_text(text: str, target_lang: str = "ta") -> str:
    global _groq_cooldown_until, _cached_models
    text = (text or "").strip()
    if not text:
        return ""

    if time.time() < _groq_cooldown_until:
        return _google_translate(text, target_lang)

    models = _get_available_models()
    if not models:
        return _google_translate(text, target_lang)

    lang_name = LANG_NAMES.get(target_lang, target_lang)
    for model in list(models):
        try:
            resp = _get_client().chat.completions.create(
                model=model,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            f"You are a real-time speech translator. Translate the user's text "
                            f"naturally into {lang_name}. Output ONLY the translated text, "
                            f"with no explanations or quotes."
                        ),
                    },
                    {"role": "user", "content": text},
                ],
                temperature=0.2,
                max_tokens=300,
            )
            return resp.choices[0].message.content.strip()
        except Exception as e:
            err = str(e)
            if "429" in err:
                _groq_cooldown_until = time.time() + 30.0
                print("[Groq 429] Switching to instant fallback for 30s...")
                return _google_translate(text, target_lang)
            if "404" in err or "model_not_found" in err:
                if _cached_models and model in _cached_models:
                    _cached_models.remove(model)
                continue
            print(f"[Translate Error] {e} -> using fallback")
            return _google_translate(text, target_lang)

    return _google_translate(text, target_lang)


def summarize_entries(rows, target_lang: str = "en") -> str:
    if not rows:
        return "No transcripts available to summarize."

    lines = []
    for r in reversed(rows):
        if len(r) >= 4:
            spk, orig, tr = r[-3], r[-2], r[-1]
            text = (tr or orig or "").strip()
            if text:
                lines.append(f"{spk}: {text}")
        elif len(r) >= 2:
            lines.append(str(r[-1]))

    if not lines:
        return "No valid transcript text found."

    transcript = "\n".join(lines[-50:])
    lang_name = LANG_NAMES.get(target_lang, target_lang)
    client = _get_client(timeout=15.0, max_retries=1)

    for model in _get_available_models()[:3]:
        try:
            resp = client.chat.completions.create(
                model=model,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            f"Summarize the following conversation transcript into 3-5 clear, "
                            f"concise bullet points and key takeaways in {lang_name}."
                        ),
                    },
                    {"role": "user", "content": transcript},
                ],
                temperature=0.3,
                max_tokens=450,
            )
            return resp.choices[0].message.content.strip()
        except Exception as e:
            print(f"[Summary {model} Error] {e}")
            continue

    unique = list(dict.fromkeys(lines))
    top_points = unique[-5:]
    fallback_text = "Key Points (Rate-limit Fallback):\n" + "\n".join(f"• {pt}" for pt in top_points)
    return _google_translate(fallback_text, target_lang)
