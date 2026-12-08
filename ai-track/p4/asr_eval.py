"""Замер качества транскрипции: WER, доля распознанных терминов, скорость (AI-37, DL-03, PPA-16/PPA-21).

Только stdlib. Скрипт ничего не запускает (модель — AI-38) и не выносит вердикта: печатает числа.
Использование: python asr_eval.py --manifest M.toml --glossary G.toml --out report.json
"""
import argparse
import itertools
import json
import re
import tomllib
from pathlib import Path

_NUM_DOT = "\x00"


def normalize(text: str) -> list[str]:
    """Единая нормализация эталона и гипотезы (см. asr-protocol.md, раздел 2)."""
    lines = [ln for ln in text.splitlines() if not ln.lstrip().startswith("#")]
    s = "\n".join(lines).casefold().replace("ё", "е")
    s = re.sub(r"(?<=\d),(?=\d)", ".", s)
    s = re.sub(r"(?<=\d)\.(?=\d)", _NUM_DOT, s)
    s = re.sub(r"[^\w\x00]|_", " ", s)
    return s.replace(_NUM_DOT, ".").split()


def align_counts(ref: list[str], hyp: list[str]) -> tuple[int, int, int]:
    """(S, D, I) из минимального пословного расстояния Левенштейна (стоимости 1/1/1)."""
    n, m = len(ref), len(hyp)
    d = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        d[i][0] = i
    for j in range(m + 1):
        d[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            sub = d[i - 1][j - 1] + (ref[i - 1] != hyp[j - 1])
            d[i][j] = min(sub, d[i - 1][j] + 1, d[i][j - 1] + 1)
    s = dl = ins = 0
    i, j = n, m
    while i > 0 or j > 0:
        if i > 0 and j > 0 and d[i][j] == d[i - 1][j - 1] + (ref[i - 1] != hyp[j - 1]):
            s += ref[i - 1] != hyp[j - 1]
            i, j = i - 1, j - 1
        elif i > 0 and d[i][j] == d[i - 1][j] + 1:
            dl += 1
            i -= 1
        else:
            ins += 1
            j -= 1
    return s, dl, ins


def wer(ref: str, hyp: str) -> dict:
    """Ошибки и WER = (S+D+I)/N по сырым текстам. WER может быть > 1. Пустой эталон — ValueError."""
    r, h = normalize(ref), normalize(hyp)
    if not r:
        raise ValueError("пустой эталон: WER не определён")
    s, dl, ins = align_counts(r, h)
    return {"N": len(r), "S": s, "D": dl, "I": ins, "wer": (s + dl + ins) / len(r)}


def count_term(tokens: list[str], forms: list[list[str]]) -> int:
    """Число вхождений любой формы термина (подряд идущие токены; на каждой позиции — самая длинная форма)."""
    forms = sorted(forms, key=len, reverse=True)
    i = c = 0
    while i < len(tokens):
        for f in forms:
            if f and tokens[i:i + len(f)] == f:
                c += 1
                i += len(f)
                break
        else:
            i += 1
    return c


def term_counts(ref: str, hyp: str, glossary: list[dict]) -> dict:
    """term_ref = Σ c_ref; term_hit = Σ min(c_hyp, c_ref); recall без выравнивания (верхняя оценка)."""
    r, h = normalize(ref), normalize(hyp)
    ref_total = hit = 0
    for t in glossary:
        forms = [normalize(f) for f in t["forms"]]
        cr, ch = count_term(r, forms), count_term(h, forms)
        ref_total += cr
        hit += min(cr, ch)
    return {"term_ref": ref_total, "term_hit": hit,
            "term_recall": (hit / ref_total) if ref_total else None,
            **({} if ref_total else {"term_note": "в эталоне нет терминов глоссария"})}


def _read(base: Path, rel: str) -> str:
    p = Path(rel)
    return (p if p.is_absolute() else base / p).read_text(encoding="utf-8")


def evaluate(manifest: dict, glossary: dict, base: Path) -> dict:
    terms = glossary.get("term", [])
    rows, per_cfg, order = [], {}, []
    for rec in manifest["recording"]:
        ref = _read(base, rec["ref"])
        for hy in rec["hypothesis"]:
            cfg = hy["config"]
            hyp = _read(base, hy["path"])
            row = {"recording": rec["id"], "config": cfg, **wer(ref, hyp), **term_counts(ref, hyp, terms),
                   "rtf": hy["processing_seconds"] / rec["audio_seconds"],
                   "faster_whisper_version": hy.get("faster_whisper_version"),
                   "model_version": hy.get("model_version")}
            rows.append(row)
            if cfg not in per_cfg:
                per_cfg[cfg] = {"N": 0, "errors": 0, "term_ref": 0, "term_hit": 0}
                order.append(cfg)
            a = per_cfg[cfg]
            a["N"] += row["N"]
            a["errors"] += row["S"] + row["D"] + row["I"]
            a["term_ref"] += row["term_ref"]
            a["term_hit"] += row["term_hit"]
    by_cfg = {c: {"N": a["N"], "wer": a["errors"] / a["N"],
                  "term_recall": (a["term_hit"] / a["term_ref"]) if a["term_ref"] else None}
              for c, a in per_cfg.items()}
    idx = {(r["recording"], r["config"]): r for r in rows}
    paired = []
    for a, b in itertools.combinations(order, 2):
        for rec in manifest["recording"]:
            ra, rb = idx.get((rec["id"], a)), idx.get((rec["id"], b))
            if ra and rb:
                paired.append({"recording": rec["id"], "a": a, "b": b, "wer_a": ra["wer"],
                               "wer_b": rb["wer"], "wer_delta_b_minus_a": rb["wer"] - ra["wer"]})
    return {"per_recording": rows, "per_config": by_cfg, "paired": paired}


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--glossary", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    mp = Path(a.manifest)
    with mp.open("rb") as f:
        manifest = tomllib.load(f)
    with Path(a.glossary).open("rb") as f:
        glossary = tomllib.load(f)
    report = evaluate(manifest, glossary, mp.parent)
    Path(a.out).write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    for c, v in report["per_config"].items():
        print(f"{c}: WER(пул)={v['wer']:.4f} term_recall={v['term_recall']} N={v['N']}")


if __name__ == "__main__":
    main()
