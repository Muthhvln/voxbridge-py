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
    "te": "Telugu",
    "ar": "Arabic",
    "nl": "Dutch",
    "ko": "Korean",
    "kn": "Kannada",
}

GOOGLE_LANG_MAP = {
    "zh": "zh-CN",
}

EXCLUDE_KEYWORDS = ("whisper", "orpheus", "guard", "safeguard", "tts", "embed")
PREFERRED_ORDER = ("llama-3.3", "llama-3.1", "gpt-oss-20b", "qwen", "gpt-oss-120b", "gemma")

_groq_cooldown_until = float("inf")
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

    paired_lines = []
    for r in reversed(rows):
        if len(r) >= 4:
            spk, orig, tr = r[-3], (r[-2] or "").strip(), (r[-1] or "").strip()
            if orig and tr and orig != tr:
                paired_lines.append(f"{spk} | Original: {orig} | Translation: {tr}")
            elif orig or tr:
                paired_lines.append(f"{spk}: {orig or tr}")
        elif len(r) >= 2:
            txt = str(r[-1]).strip()
            if txt:
                paired_lines.append(txt)

    if not paired_lines:
        return "No valid transcript text found."

    transcript = "\n".join(paired_lines[-50:])
    lang_name = LANG_NAMES.get(target_lang, target_lang)
    client = _get_client(timeout=18.0, max_retries=1)

    system_prompt = (
        f"You are an expert bilingual meeting summarizer. The input contains both Original "
        f"transcriptions and their Translations. Produce a clean, well-structured summary in "
        f"BOTH the original spoken language AND {lang_name} using this exact format:\n\n"
        f"=== Original Language Summary ===\n"
        f"• (3-5 concise bullet points in the original spoken language)\n\n"
        f"=== Translated Summary ({lang_name}) ===\n"
        f"• (matching 3-5 concise bullet points in {lang_name})\n\n"
        f"=== Key Takeaways ===\n"
        f"• (1-3 key action items or takeaways — include both original and {lang_name} if languages differ)\n\n"
        f"If the original language is already {lang_name}, provide only one concise Summary "
        f"and Key Takeaways without repeating."
    )

    for model in _get_available_models()[:3]:
        try:
            resp = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": transcript},
                ],
                temperature=0.3,
                max_tokens=750,
            )
            return resp.choices[0].message.content.strip()
        except Exception as e:
            print(f"[Summary {model} Error] {e}")
            continue

    unique = list(dict.fromkeys(paired_lines))[-5:]
    fallback_lines = []
    for item in unique:
        if " | Original: " in item and " | Translation: " in item:
            spk, rest = item.split(" | Original: ", 1)
            orig, tr = rest.split(" | Translation: ", 1)
            fallback_lines.append(f"• [{spk}] {orig}\n  -> {tr}")
        else:
            fallback_lines.append(f"• {item}")
    return "Key Points (Rate-limit Fallback):\n" + "\n".join(fallback_lines)
