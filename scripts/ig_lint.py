#!/usr/bin/env python3
"""Linter determinístico em Python 3 stdlib para postagens de Instagram (PT-BR).

Valida:
- Comprimento da legenda (ideal < 60 palavras em carrosséis; teto técnico 2200 chars)
- Prévia dos primeiros 125 caracteres (corte mobile antes de "... mais")
- Teto oficial de 5 hashtags (legenda + comentários combinados)
- Contagem de palavras por slide de carrossel e alerta de capa > 8 palavras
- Detector de termos de AI slop em PT-BR e clichês de contraste ("não é sobre X, é sobre Y")
- Detector de caracteres invisíveis Unicode (zero-width, bidi, soft hyphen, etc.)
- Aviso de travessões/meias-riscas (U+2014 e U+2013)
- Detecção de placeholders não preenchidos ({{seu dado}})
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ig_lint_rules import (
    AI_SLOP_PATTERNS,
    CAPTION_MAX_CHARS,
    CAPTION_PREVIEW_LIMIT,
    CAROUSEL_CAPTION_IDEAL_WORDS,
    CAROUSEL_CAPTION_MAX_WORDS,
    COVER_MAX_WORDS,
    HASHTAG_RE,
    INVISIBLE_CHARS,
    MAX_HASHTAGS,
    PLACEHOLDER_RE,
    SLIDE_HARD_WORDS,
    SLIDE_RECOMMENDED_WORDS,
    URL_RE,
    WORD_RE,
    count_words,
    extract_hashtags,
    find_ai_slop,
    find_invisible_chars,
    load_input,
    parse_text_post,
)

def lint_post(data: dict[str, Any]) -> dict[str, Any]:
    raw_format = data.get("format")
    raw_caption = data.get("caption")
    raw_comments = data.get("comments")
    raw_slides = data.get("slides")
    if raw_format is not None and not isinstance(raw_format, str):
        raise ValueError("Campo 'format' deve ser string ou null.")
    if raw_caption is not None and not isinstance(raw_caption, str):
        raise ValueError("Campo 'caption' deve ser string ou null.")
    if raw_comments is not None and not isinstance(raw_comments, str):
        raise ValueError("Campo 'comments' deve ser string ou null.")
    if raw_slides is not None and not isinstance(raw_slides, list):
        raise ValueError("Campo 'slides' deve ser uma lista.")

    post_format = (raw_format or "carousel").lower()
    caption = raw_caption or ""
    comments = raw_comments or ""
    slides = raw_slides or []

    errors: list[str] = []
    warnings: list[str] = []
    slop_hits: list[dict[str, str]] = []
    invisible_hits: list[dict[str, Any]] = []
    slide_reports: list[dict[str, Any]] = []

    # 1. Legenda e janela de 125 caracteres
    caption_chars = len(caption)
    caption_words = count_words(caption)
    preview_125 = caption[:CAPTION_PREVIEW_LIMIT].replace("\n", " / ")
    is_truncated = caption_chars > CAPTION_PREVIEW_LIMIT

    if caption_chars > CAPTION_MAX_CHARS:
        errors.append(
            f"Legenda excede o limite técnico do Instagram ({caption_chars} > {CAPTION_MAX_CHARS} caracteres)."
        )

    if post_format in {"carousel", "carrossel"}:
        if caption_words > CAROUSEL_CAPTION_MAX_WORDS:
            errors.append(
                f"Legenda de carrossel muito longa ({caption_words} palavras; acima de {CAROUSEL_CAPTION_MAX_WORDS} compete com o deslize)."
            )
        elif caption_words > CAROUSEL_CAPTION_IDEAL_WORDS:
            warnings.append(
                f"Legenda de carrossel acima da faixa ideal ({caption_words} palavras; ideal < {CAROUSEL_CAPTION_IDEAL_WORDS})."
            )

    first_line = caption.strip().splitlines()[0].strip() if caption.strip() else ""
    if first_line.startswith("#"):
        errors.append("A primeira linha da legenda começa com hashtag (desperdiça a janela de 125 caracteres).")
    if re.match(r"^(oi|olá|bom dia|boa tarde|boa noite)\s+(gente|pessoal|galera)\b", first_line, flags=re.IGNORECASE):
        warnings.append("A primeira linha abre com saudação genérica dentro dos 125 caracteres iniciais.")

    if not caption.strip() and not slides:
        errors.append("Post vazio: informe uma legenda ou ao menos um slide.")
    elif not caption.strip() and slides:
        warnings.append("Nenhuma seção [LEGENDA] ou texto de legenda informado.")

    # 2. Hashtags (teto oficial de 5, legenda + comentários; normaliza NFC para acentos)
    caption_tags = extract_hashtags(caption)
    comment_tags = extract_hashtags(comments)
    all_tags = caption_tags + comment_tags
    total_tags = len(all_tags)
    seen_tags: set[str] = set()
    duplicate_tags: list[str] = []
    unique_tags: list[str] = []
    for tag in all_tags:
        key = tag.lower()
        if key in seen_tags:
            if key not in {d.lower() for d in duplicate_tags}:
                duplicate_tags.append(tag)
        else:
            seen_tags.add(key)
            unique_tags.append(tag)
    if total_tags > MAX_HASHTAGS:
        errors.append(
            f"Excesso de hashtags: {total_tags} encontradas (legenda: {len(caption_tags)}, comentários: {len(comment_tags)}). Teto oficial: {MAX_HASHTAGS}."
        )
    elif total_tags == 0 and caption.strip():
        warnings.append("Nenhuma hashtag encontrada. Recomendado usar 3 a 5 tags hiperespecíficas.")
    if duplicate_tags:
        warnings.append(
            f"Hashtags duplicadas detectadas ({', '.join('#' + t for t in duplicate_tags)}). Use apenas tags únicas."
        )

    # 3. Slides de carrossel
    for idx, slide in enumerate(slides, start=1):
        if isinstance(slide, str):
            lines = [ln.strip() for ln in slide.splitlines() if ln.strip()]
            headline = lines[0] if lines else ""
            body = " ".join(lines[1:]) if len(lines) > 1 else ""
        elif isinstance(slide, dict):
            headline = (slide.get("headline") or "").strip()
            body = (slide.get("body") or "").strip()
        else:
            raise ValueError(f"Slide {idx} deve ser string ou objeto.")

        headline_words = count_words(headline)
        body_words = count_words(body)
        total_words = headline_words + body_words

        slide_status = "ok"
        if idx == 1 and headline_words > 10:
            errors.append(
                f"Capa (Slide 1) com headline longa demais: {headline_words} palavras (meta <= {COVER_MAX_WORDS}; teto rígido 10)."
            )
            slide_status = "error"
        elif idx == 1 and headline_words > COVER_MAX_WORDS:
            warnings.append(
                f"Capa (Slide 1) acima da meta ideal: {headline_words} palavras (meta <= {COVER_MAX_WORDS}; erro bloqueante acima de 10)."
            )
            slide_status = "warning"
        if total_words > SLIDE_HARD_WORDS:
            errors.append(
                f"Slide {idx} denso demais: {total_words} palavras (quebra a regra dos 3s; teto {SLIDE_HARD_WORDS})."
            )
            slide_status = "error"
        elif total_words > SLIDE_RECOMMENDED_WORDS:
            warnings.append(
                f"Slide {idx} acima da faixa recomendada: {total_words} palavras (ideal 10-{SLIDE_RECOMMENDED_WORDS})."
            )
            if slide_status == "ok":
                slide_status = "warning"

        combined_slide = f"{headline} {body}".strip()
        slop_hits.extend(find_ai_slop(combined_slide, f"slide_{idx}"))
        inv = find_invisible_chars(combined_slide)
        if inv:
            invisible_hits.extend({**h, "location": f"slide_{idx}"} for h in inv)

        if "\u2014" in combined_slide or "\u2013" in combined_slide:
            warnings.append(f"Slide {idx} contém travessão (U+2014) ou meia-risca (U+2013). Prefira vírgula, parênteses ou ponto.")

        if PLACEHOLDER_RE.search(combined_slide):
            warnings.append(f"Slide {idx} possui placeholder não preenchido (ex.: {{{{seu dado}}}}).")

        slide_reports.append(
            {
                "slide": idx,
                "headline_words": headline_words,
                "body_words": body_words,
                "total_words": total_words,
                "status": slide_status,
            }
        )

    # 4. AI slop, Unicode invisível, travessões e placeholders na legenda/comentários
    for loc, txt in (("caption", caption), ("comments", comments)):
        if not txt:
            continue
        slop_hits.extend(find_ai_slop(txt, loc))
        inv = find_invisible_chars(txt)
        if inv:
            invisible_hits.extend({**h, "location": loc} for h in inv)
        if "\u2014" in txt or "\u2013" in txt:
            warnings.append(f"{loc} contém travessão (U+2014) ou meia-risca (U+2013). Prefira vírgula, parênteses ou ponto.")
        if PLACEHOLDER_RE.search(txt):
            warnings.append(f"{loc} possui placeholder não preenchido (ex.: {{{{seu dado}}}}).")

    for hit in slop_hits:
        errors.append(f"AI slop em {hit['location']}: {hit['label']} ('{hit['excerpt']}').")

    for hit in invisible_hits:
        errors.append(
            f"Caractere invisível em {hit['location']} (idx {hit['index']}): {hit['codepoint']} ({hit['name']})."
        )

    return {
        "ok": len(errors) == 0,
        "format": post_format,
        "caption": {
            "chars": caption_chars,
            "max_chars": CAPTION_MAX_CHARS,
            "words": caption_words,
            "truncated_at_125": is_truncated,
            "preview_125": preview_125,
        },
        "hashtags": {
            "caption_count": len(caption_tags),
            "comment_count": len(comment_tags),
            "total": total_tags,
            "unique_total": len(unique_tags),
            "duplicates": duplicate_tags,
            "limit": MAX_HASHTAGS,
            "tags": all_tags,
        },
        "slides": slide_reports,
        "ai_slop": slop_hits,
        "invisible_chars": invisible_hits,
        "errors": errors,
        "warnings": warnings,
    }


def render_text(report: dict[str, Any]) -> str:
    lines: list[str] = []
    status = "APROVADO" if report["ok"] else "REPROVADO"
    lines.append(f"STATUS: {status} | Formato: {report['format']}")
    cap = report["caption"]
    lines.append(
        f"LEGENDA: {cap['words']} palavras | {cap['chars']}/{cap['max_chars']} caracteres | "
        f"Truncada em 125: {'sim' if cap['truncated_at_125'] else 'não'}"
    )
    lines.append(f"PRÉVIA 125: \"{cap['preview_125']}\"")
    ht = report["hashtags"]
    lines.append(
        f"HASHTAGS: {ht['total']}/{ht['limit']} (legenda: {ht['caption_count']}, comentários: {ht['comment_count']})"
    )
    if report["slides"]:
        lines.append("SLIDES:")
        for s in report["slides"]:
            lines.append(
                f"  - Slide {s['slide']}: {s['total_words']} palavras "
                f"(headline: {s['headline_words']}, corpo: {s['body_words']}) [{s['status'].upper()}]"
            )
    if report["errors"]:
        lines.append(f"ERROS ({len(report['errors'])}):")
        for e in report["errors"]:
            lines.append(f"  [ERRO] {e}")
    if report["warnings"]:
        lines.append(f"ALERTAS ({len(report['warnings'])}):")
        for w in report["warnings"]:
            lines.append(f"  [ALERTA] {w}")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    epilog = """Exemplos de uso:
  python3 scripts/ig_lint.py post.json
  python3 scripts/ig_lint.py post.txt --json
  python3 scripts/ig_lint.py --input roteiro.json --format json

Esquema JSON esperado:
  {
    "format": "carousel",
    "caption": "5 ajustes no slide 2 para aumentar salvamentos.",
    "comments": "",
    "slides": [
      {"headline": "5 ajustes para dobrar salvamentos", "body": "Guia rápido"},
      {"headline": "Slide 2 é segunda capa", "body": "Use dado ou tensão direta."}
    ]
  }
"""
    parser = argparse.ArgumentParser(
        description="Linter determinístico para posts e carrosséis de Instagram (PT-BR).",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=epilog,
    )
    parser.add_argument("file", nargs="?", help="Caminho do arquivo .json ou .txt/.md para validar.")
    parser.add_argument("--input", dest="input_file", help="Alternativa para informar o arquivo de entrada.")
    parser.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        help="Formato de saída do relatório (padrão: text).",
    )
    parser.add_argument("--json", action="store_true", help="Atalho para --format json.")
    parser.add_argument("--strict", action="store_true", help="Retorna código 1 também quando houver alertas.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    out_format = "json" if args.json else args.format
    target = args.input_file or args.file
    if not target:
        if out_format == "json":
            print(json.dumps({"ok": False, "error": "Nenhum arquivo de entrada informado."}, ensure_ascii=False, indent=2))
        else:
            parser.print_help()
        return 2

    try:
        data = load_input(target)
        report = lint_post(data)
    except FileNotFoundError:
        msg = f"Arquivo não encontrado: {target}"
        if out_format == "json":
            print(json.dumps({"ok": False, "error": msg}, ensure_ascii=False, indent=2))
        else:
            print(f"Erro: {msg}", file=sys.stderr)
        return 2
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        msg = f"Erro ao ler entrada: {exc}"
        if out_format == "json":
            print(json.dumps({"ok": False, "error": msg}, ensure_ascii=False, indent=2))
        else:
            print(msg, file=sys.stderr)
        return 2
    if args.strict and report["warnings"]:
        report["ok"] = False
    if out_format == "json":
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(render_text(report))
    passed = report["ok"] and (not args.strict or not report["warnings"])
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
