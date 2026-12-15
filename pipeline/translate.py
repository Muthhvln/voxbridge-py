import json
import urllib.parse
import urllib.request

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


def _google_translate(text: str, target_lang: str) -> str:
    text = (text or "").strip()
    if not text:
        return ""
    tl = GOOGLE_LANG_MAP.get(target_lang, target_lang)
    try:
        url = (
            "https://translate.googleapis.com/translate_a/single"
            f"?client=gtx&sl=auto&tl={urllib.parse.quote(tl)}"
            f"&dt=t&q={urllib.parse.quote(text)}"
        )
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            translated = "".join(part[0] for part in data[0] if part and part[0])
            return translated.strip() or text
    except Exception as e:
        print(f"[Translate Error] {e}")
        return text


def translate_text(text: str, target_lang: str = "ta") -> str:
    return _google_translate(text, target_lang)


def summarize_entries(rows, target_lang: str = "en") -> str:
    if not rows:
        return "No transcripts available to summarize."

    orig_points = []
    tr_points = []
    seen = set()

    for r in reversed(rows):
        if len(r) >= 4:
            spk, orig, tr = r[-3], (r[-2] or "").strip(), (r[-1] or "").strip()
            key = (orig or tr).lower()
            if not key or key in seen or len(key) < 12:
                continue
            seen.add(key)
            if orig:
                orig_points.append(f"• [{spk}] {orig}")
            if tr and tr != orig:
                tr_points.append(f"• [{spk}] {tr}")

    if not orig_points and not tr_points:
        return "No valid transcript text found."

    lang_name = LANG_NAMES.get(target_lang, target_lang)
    sections = []

    if orig_points:
        sections.append("=== Original Highlights ===\n" + "\n".join(orig_points[-6:]))

    if tr_points:
        sections.append(f"=== Translated Highlights ({lang_name}) ===\n" + "\n".join(tr_points[-6:]))

    return "\n\n".join(sections)
