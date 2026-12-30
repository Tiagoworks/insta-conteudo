"""Constantes, padrões de AI slop, caracteres invisíveis e parsers para ig_lint.py."""
from __future__ import annotations
import json
import re
import unicodedata
from pathlib import Path
from typing import Any

CAPTION_PREVIEW_LIMIT = 125
CAPTION_MAX_CHARS = 2200
MAX_HASHTAGS = 5
COVER_MAX_WORDS = 8
SLIDE_RECOMMENDED_WORDS = 35
SLIDE_HARD_WORDS = 40
CAROUSEL_CAPTION_IDEAL_WORDS = 60
CAROUSEL_CAPTION_MAX_WORDS = 90

# Caracteres invisíveis / marcas d'água Unicode comuns
INVISIBLE_CHARS: dict[int, str] = {
    0x00AD: "SOFT HYPHEN",
    0x034F: "COMBINING GRAPHEME JOINER",
    0x061C: "ARABIC LETTER MARK",
    0x180E: "MONGOLIAN VOWEL SEPARATOR",
    0x200B: "ZERO WIDTH SPACE",
    0x200C: "ZERO WIDTH NON-JOINER",
    0x200D: "ZERO WIDTH JOINER",
    0x200E: "LEFT-TO-RIGHT MARK",
    0x200F: "RIGHT-TO-LEFT MARK",
    0x202A: "LEFT-TO-RIGHT EMBEDDING",
    0x202B: "RIGHT-TO-LEFT EMBEDDING",
    0x202C: "POP DIRECTIONAL FORMATTING",
    0x202D: "LEFT-TO-RIGHT OVERRIDE",
    0x202E: "RIGHT-TO-LEFT OVERRIDE",
    0x2060: "WORD JOINER",
    0x2061: "FUNCTION APPLICATION",
    0x2062: "INVISIBLE TIMES",
    0x2063: "INVISIBLE SEPARATOR",
    0x2064: "INVISIBLE PLUS",
    0xFEFF: "BYTE ORDER MARK / ZWNBSP",
}

# Lista calibrada de AI slop e muletas editoriais em PT-BR (regex, rótulo)
AI_SLOP_PATTERNS: list[tuple[str, str]] = [
    (r"\bnão é sobre\b.{1,60}\bé sobre\b", "fórmula batida: 'não é sobre X, é sobre Y'"),
    (r"\bmais do que\b[^.,;!?\n]{1,40},\s*(?:é|trata-se de)\b", "fórmula batida: 'mais do que X, é Y'"),
    (r"\bnão\s+[a-zà-öø-ÿ]+\s+[^.,;!?\n]{1,45},\s*(?:apenas|só|mas\s+sim)\s+[a-zà-öø-ÿ]+", "antítese clichê de IA: 'não [verbo] X, apenas/só [verbo] Y'"),
    (r"\bescolhas sustentáveis\b", "abstração genérica: 'escolhas sustentáveis'"),
    (r"\brotina real\b", "abstração genérica: 'rotina real'"),
    (r"\bcobra a conta\b", "clichê gasto: 'cobra a conta'"),
    (r"\bobserve o gatilho\b", "conselho vago de coach: 'observe o gatilho'"),
    (r"\bciclo tudo ou nada\b", "clichê genérico: 'ciclo tudo ou nada'"),
    (r"\bfaz toda a diferença\b", "clichê vazio: 'faz toda a diferença'"),
    (r"\bno mundo de hoje\b", "abertura clichê: 'no mundo de hoje'"),
    (r"\bna era digital\b", "abertura clichê: 'na era digital'"),
    (r"\bem um cenário cada vez mais\b", "abertura clichê: 'em um cenário cada vez mais'"),
    (r"\bvamos mergulhar\b", "muleta de IA: 'vamos mergulhar'"),
    (r"\bvocê já parou para pensar\b", "abertura clichê: 'você já parou para pensar'"),
    (r"\bdivisor de águas\b", "clichê inflado: 'divisor de águas'"),
    (r"\brevolucionári[oa]s?\b", "adjetivo inflado: 'revolucionário'"),
    (r"\bdisruptiv[oa]s?\b", "adjetivo inflado: 'disruptivo'"),
    (r"\btransformador(?:a|es|as)?\b", "adjetivo inflado: 'transformador'"),
    (r"\bholístic[oa]s?\b", "buzzword vazia: 'holístico'"),
    (r"\bsinérgic[oa]s?\b", "buzzword vazia: 'sinérgico'"),
    (r"\bexponencial\b", "adjetivo inflado: 'exponencial'"),
    (r"\bimprescindíve(?:l|is)\b", "adjetivo inflado: 'imprescindível'"),
    (r"\bextraordinári[oa]s?\b", "adjetivo inflado: 'extraordinário'"),
    (r"\bem conclusão\b", "fechamento robótico: 'em conclusão'"),
    (r"\bem resumo\b", "fechamento robótico: 'em resumo'"),
    (r"\bpor fim,? mas não menos importante\b", "fechamento robótico: 'por fim, mas não menos importante'"),
    (r"\bfica a reflexão\b", "fechamento clichê: 'fica a reflexão'"),
    (r"\bsegredo revelado\b", "clickbait/slop: 'segredo revelado'"),
    (r"\bdesbloquei[ea]\b", "tradução literal/slop: 'desbloqueie'"),
    (r"\bpotencializ[ea](?:r|m)?\b", "verbo abstrato: 'potencialize'"),
    (r"\belev[ea] seus resultados\b", "promessa genérica: 'eleve seus resultados'"),
    (r"\baqui está o que ninguém te conta\b", "clichê de gancho: 'o que ninguém te conta'"),
    (r"\bmarque \d+ amigos\b", "engagement bait: 'marque X amigos'"),
]

# Ignora cores hex (#FFF, #FFFFFF) e fragmentos de URL
URL_RE = re.compile(r"(?:https?://|www\.)[^\s<>]+", re.IGNORECASE)
HASHTAG_RE = re.compile(
    r"(?<![\w/])#(?!(?:[0-9A-Fa-f]{3}|[0-9A-Fa-f]{6})\b)([A-Za-zÀ-ÖØ-öø-ÿ0-9_]+)"
)
WORD_RE = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿ0-9]+(?:[-'][A-Za-zÀ-ÖØ-öø-ÿ0-9]+)*")
PLACEHOLDER_RE = re.compile(r"\{\{[^}]+\}\}")


def count_words(text: str) -> int:
    return len(WORD_RE.findall(unicodedata.normalize("NFC", text)))


def extract_hashtags(text: str) -> list[str]:
    normalized = unicodedata.normalize("NFC", text)
    without_urls = URL_RE.sub(" ", normalized)
    return HASHTAG_RE.findall(without_urls)


def find_invisible_chars(text: str) -> list[dict[str, Any]]:
    hits: list[dict[str, Any]] = []
    for idx, ch in enumerate(text):
        code = ord(ch)
        if code in INVISIBLE_CHARS or unicodedata.category(ch) == "Cf":
            hits.append(
                {
                    "index": idx,
                    "codepoint": f"U+{code:04X}",
                    "name": INVISIBLE_CHARS.get(code, unicodedata.name(ch, "FORMAT_CHAR")),
                }
            )
    return hits


def find_ai_slop(text: str, location: str) -> list[dict[str, str]]:
    hits: list[dict[str, str]] = []
    for pattern, label in AI_SLOP_PATTERNS:
        for match in re.finditer(pattern, text, flags=re.IGNORECASE):
            hits.append(
                {
                    "location": location,
                    "label": label,
                    "excerpt": match.group(0),
                }
            )
    return hits


def load_input(path: str) -> dict[str, Any]:
    raw = Path(path).read_text(encoding="utf-8")
    if path.lower().endswith(".json"):
        if not raw.strip():
            raise ValueError("Arquivo JSON vazio.")
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise ValueError("O arquivo JSON deve conter um objeto na raiz.")
        for key in ("format", "caption", "comments"):
            val = data.get(key)
            if val is not None and not isinstance(val, str):
                raise ValueError(f"Campo '{key}' no JSON deve ser string ou null.")
        slides = data.get("slides")
        if slides is not None and not isinstance(slides, list):
            raise ValueError("Campo 'slides' no JSON deve ser uma lista.")
        if isinstance(slides, list):
            for idx, slide in enumerate(slides, start=1):
                if not isinstance(slide, (str, dict)):
                    raise ValueError(f"Slide {idx} no JSON deve ser string ou objeto.")
                if isinstance(slide, dict):
                    for skey in ("headline", "body"):
                        sval = slide.get(skey)
                        if sval is not None and not isinstance(sval, str):
                            raise ValueError(f"Campo '{skey}' do slide {idx} deve ser string ou null.")
        return data
    return parse_text_post(raw)


def parse_text_post(raw: str) -> dict[str, Any]:
    """Lê texto livre ou markdown simples com seções opcionais."""
    data: dict[str, Any] = {
        "format": "carousel",
        "caption": raw.strip(),
        "comments": "",
        "slides": [],
    }
    # Suporta blocos marcados por [SLIDE N] ou ---
    if re.search(r"^\s*\[SLIDE\s+\d+\]", raw, flags=re.IGNORECASE | re.MULTILINE):
        parts = re.split(
            r"^\s*\[(SLIDE\s+\d+|LEGENDA|CAPTION|COMENT[AÁ]RIOS?|COMMENTS)\]\s*$",
            raw,
            flags=re.IGNORECASE | re.MULTILINE,
        )
        slides: list[dict[str, str]] = []
        caption_parts: list[str] = []
        comment_parts: list[str] = []
        for i in range(1, len(parts), 2):
            tag = parts[i].upper()
            body = parts[i + 1].strip() if i + 1 < len(parts) else ""
            if tag.startswith("SLIDE"):
                lines = [ln.strip() for ln in body.splitlines() if ln.strip()]
                headline = lines[0] if lines else ""
                rest = " ".join(lines[1:]) if len(lines) > 1 else ""
                slides.append({"headline": headline, "body": rest})
            elif tag in {"LEGENDA", "CAPTION"}:
                caption_parts.append(body)
            elif tag.startswith("COMENT"):
                comment_parts.append(body)
        if slides:
            data["slides"] = slides
        data["caption"] = "\n".join(caption_parts).strip()
        data["comments"] = "\n".join(comment_parts).strip()
    return data
