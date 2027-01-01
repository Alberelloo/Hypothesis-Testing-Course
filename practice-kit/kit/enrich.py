"""LLM-стадия text (ENV-34b; спека ENV-34 раздел C, ENV-143, ENV-144) — `python -m practice_kit compose`.

Модель пишет только текст вокруг детерминированных чисел. Вход — фиксированный промпт (`kit/prompt.md`) и факты
кейса, выход — блоки `{id: текст}` с плейсхолдерами: `{{n.<ключ>}}` разрешается в реестр чисел сборки,
`{{case.*}}` и `{{entities.*}}` — во вход кейса и словарь домена. После вырезания плейсхолдеров и URL в тексте
модели не остаётся чисел вне `allowed_constants` каркаса (ENV-143) — иначе `BuildError`.

Сеть и модель — только здесь, и только в подкоманде `compose` (ENV-144). Сетевых библиотек в kit-е нет: провайдер
`llm` запускает внешнюю программу-адаптер (подпроцесс: JSON на входе, JSON на выходе) и требует явного согласия
`--consent-llm`; без него — `BuildError`. `build` эту стадию не вызывает: читает готовый `llm/blocks.json` и
сверяет хеши промпта, обёртки и источников — устарел, значит `BuildError`. Провайдер по умолчанию `template` —
детерминированные тексты из `llm/templates.toml`, без модели и сети.
"""
import argparse
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
import tomllib
from pathlib import Path

from . import schema as S

KIT = S.ROOT / "practice-kit"
BLOCKS_SCHEMA = "practice-llm-blocks/1"
PROMPT_PATH = KIT / "kit" / "prompt.md"
URL_RX = re.compile(r"https?://\S+|www\.\S+")
# P1-09 §4.1/§4.8: текст markdown-ссылки = заголовок раздела лекции (например, «… — шаги 1–4»),
# а validate.py маскирует такие ссылки перед проверкой чисел (`REF_LINK_RX` там же). Здесь — то же
# правило для блоков нарративов: цифры заголовка ссылки не «собственное число модели».
REF_LINK_RX = re.compile(r"\[[^\]]*\]\(\{\{ref\.[^{}]+\}\}\)")
NETWORK_RX = re.compile(r"https?://|raw\.githubusercontent\.com|kagglehub"
                        r"|\b(?:urllib|requests|httpx|socket|openai|anthropic)\b|\bhttp\.", re.I)
# Текстовые детекторы курса — закрытый список (новая строка — только с задачей и источником). Отрицание
# («незначимо» не значит «безопасно») — правильное утверждение: частица «не» перед глаголом снимает срабатывание.
FORBIDDEN = (
    (re.compile(r"незначим\w*[^.!?]{0,60}(?<!не )(?<!Не )(?<!не)(?:значит|означает|следовает|следовательно)"
                r"[^.!?]{0,30}(?:безопасн|нет вреда|не вредит|невредн)", re.I),
     "ENV-120: «незначимо» прочитано как «безопасно»"),
    (re.compile(r"(?:значим\w*|p-?value\s*[<≤])[^.!?]{0,30}(?<!не )(?<!не)(?:значит|означает|доказыва\w*)"
                r"[^.!?]{0,20}(?:существу\w*|реальн\w*|есть эффект)", re.I),
     "ENV-120: «p < α ⇒ эффект существует»"),
    (re.compile(r"симуляци\w*[^.!?]{0,60}(?:доказыва\w*|доказана|это доказательство)", re.I),
     "CLAUDE.md §3.1: симуляция выдана за доказательство"),
    (re.compile(r"доверительн\w* интервал[^.!?]{0,80}вероятн\w*[^.!?]{0,40}(?:параметр|истинн\w* эффект)", re.I),
     "запрещённый шаг каркаса: доверительный интервал истолкован как вероятность параметра"),
)
BuildError = S.build_error()


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _rel(path):
    path = path.resolve()
    try:
        return path.relative_to(S.ROOT).as_posix()
    except ValueError:                    # копия кейса вне репозитория (тесты): полный путь
        return path.as_posix()


# ---------------------------------------------------------------- проверки текста
def _numbers(text):
    """Числовые токены текста после вырезания плейсхолдеров, URL и markdown-ссылок на разделы:
    `[(токен, значение, значащих цифр, строка)]`."""
    env = S.env_practice()
    out = []
    for line_no, line in enumerate(text.split("\n"), 1):
        cut = REF_LINK_RX.sub(lambda m: " " * len(m.group(0)), line)
        cut = S.PLACEHOLDER_RX.sub(lambda m: " " * len(m.group(0)), URL_RX.sub(" ", cut))
        out.extend((tok, value, sig, line_no)
                   for tok, value, _unit, sig in env._iter_numbers(env._normalize(cut)))
    return out


def _close(value, x):
    try:
        return abs(float(value) - float(x)) <= 1e-12
    except (TypeError, ValueError):
        return False


def check_text(text, where, code=False):
    """Текстовые детекторы: запрещённые обороты, сетевые обращения (ENV-142), имена и сферы старых практик."""
    for rx, reason in FORBIDDEN:
        m = rx.search(text)
        if m:
            raise BuildError(f"{where}: {reason}: «{m.group(0)[:80]}»")
    m = NETWORK_RX.search(text)
    if m:
        raise BuildError(f"{where}: сетевое обращение в {'коде' if code else 'тексте'} ноутбука: «{m.group(0)}» (ENV-142)")
    for rx, reason in S.LEGACY_CONTEXT:
        m = re.search(rx, text, re.I)
        if m:
            raise BuildError(f"{where}: контекст старой практики «{m.group(0)}»: {reason}")


def validate_blocks(blocks, n_keys, allowed, context_blocks, ctx_keys, entities):
    """ENV-143 (а) и границы стадии text: состав блоков, собственные числа, разрешение плейсхолдеров, детекторы."""
    extra = sorted(set(blocks) ^ set(context_blocks))
    if extra:
        raise BuildError(f"llm/blocks.json: блоки {extra} не совпадают с context_blocks каркаса")
    for bid, text in blocks.items():
        if not isinstance(text, str) or not text.strip():
            raise BuildError(f"llm/blocks.json: блок {bid!r} пуст")
        where = f"llm/blocks.json[{bid!r}]"
        own = [(tok, line) for tok, value, _sig, line in _numbers(text) if not any(_close(value, c) for c in allowed)]
        if own:
            raise BuildError(f"{where}: собственное число модели {own[0][0]!r} (строка {own[0][1]}) вне "
                             f"allowed_constants каркаса (ENV-143)")
        for m in S.PLACEHOLDER_RX.finditer(text):
            ok = S.PLACEHOLDER_OK_RX.fullmatch(m.group(1).strip())
            if not ok:
                raise BuildError(f"{where}: плейсхолдер {m.group(0)!r} не вида {{{{entities|case|n.<ключ>}}}}")
            ns, key = ok.group(1), ok.group(2)
            if ns == "n" and key not in n_keys:
                raise BuildError(f"{where}: {{{{n.{key}}}}} — такого ключа нет в NUMBERS каркаса")
            if ns == "case" and key not in ctx_keys and key != "brief":
                raise BuildError(f"{where}: {{{{case.{key}}}}} — нет во входе кейса")
            if ns == "entities" and key not in entities:
                raise BuildError(f"{where}: {{{{entities.{key}}}}} — нет в словаре домена")
        check_text(S.PLACEHOLDER_RX.sub(" ", text), where)


# ---- provenance: что входит в хеши стадии text
def _sources(inp):
    paths = [inp["case_path"], inp["domain_path"], inp["skel_dir"] / "skeleton.toml",
             *sorted((inp["case_path"].parent / "llm").glob("*"))]
    return [{"path": _rel(p), "sha256": _sha(p.read_bytes())} for p in paths if p.is_file() and p.name != "blocks.json"]


def _fresh(inp):
    return {"prompt": _sha(PROMPT_PATH.read_bytes()), "wrapper": _sha(Path(__file__).read_bytes()),
            "sources": _sources(inp)}


def load_blocks(inp, n_keys, allowed):
    """Готовые блоки стадии text: сверяет хеши промпта, обёртки и источников и прогоняет предохранители."""
    path = inp["case_path"].parent / "llm" / "blocks.json"
    hint = f"python -m practice_kit compose {inp['case']['id']}"
    if not path.is_file():
        raise BuildError(f"нет {_rel(path)}: подготовьте блоки стадии text — {hint}")
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise BuildError(f"{_rel(path)} не читается как JSON: {exc}; повторите {hint}")
    if doc.get("schema") != BLOCKS_SCHEMA or doc.get("case") != inp["case"]["id"]:
        raise BuildError(f"{_rel(path)}: schema или case не совпадают с кейсом; повторите {hint}")
    fresh = _fresh(inp)
    stale = [name for name, got, want in (("промпта", doc.get("prompt_sha256"), fresh["prompt"]),
                                          ("обёртки", doc.get("wrapper_sha256"), fresh["wrapper"]),
                                          ("источников", doc.get("sources"), fresh["sources"])) if got != want]
    if stale:
        raise BuildError(f"{_rel(path)} устарел: хеши {', '.join(stale)} разошлись; повторите {hint}")
    validate_blocks(doc["blocks"], n_keys, allowed, inp["skel"]["context_blocks"],
                    set(inp["case"]["context"]), inp["domain"]["entities"])
    manifest = None
    if doc["provider"] == "llm":
        manifest = {"model": doc["model"], "prompt_sha256": doc["prompt_sha256"], "sources": doc["sources"],
                    "attempts": doc["attempts"], "wrapper_sha256": doc["wrapper_sha256"]}
    info = {"provider": doc["provider"], "blocks_sha256": _sha(path.read_bytes()), "manifest": manifest}
    return doc["blocks"], info


# ---------------------------------------------------------------- провайдеры
def _fill_case(text, ctx, where):
    """Подставляет только `{{case.<поле>}}`; `{{n.*}}` и `{{entities.*}}` уходят в блоки как есть — их разрешает сборка."""
    def sub(m):
        name = m.group(1).strip()
        ok = S.PLACEHOLDER_OK_RX.fullmatch(name)
        if ok and ok.group(1) != "case":
            return m.group(0)
        if not ok or ok.group(2) not in ctx:
            raise BuildError(f"{where}: плейсхолдер {m.group(0)!r} — ожидается {{{{case.<поле>}}}} из входа кейса")
        return str(ctx[ok.group(2)])
    return S.PLACEHOLDER_RX.sub(sub, text)


def template_blocks(inp):
    """Детерминированный провайдер: тексты `llm/templates.toml`, ветвление — только по объявленному [expect]."""
    case = inp["case"]
    path = inp["case_path"].parent / "llm" / "templates.toml"
    if not path.is_file():
        raise BuildError(f"нет {_rel(path)} — исходники провайдера template")
    doc = tomllib.loads(path.read_text(encoding="utf-8"))
    ctx = dict(case["context"])
    ctx["brief"] = case["brief"]
    expect = case["expect"]
    hold = not (expect["primary_significant"] and expect["ni_proven"])
    ctx["expect_primary"] = ctx.pop("if_primary_significant" if expect["primary_significant"] else "if_primary_missed")
    # P1-04: if_harm_* и if_ni_* — необязательные ключи контекста: новый кейс их не объявляет, разборы не ветвятся.
    ctx["expect_guard"] = ctx.pop("if_harm_detected" if expect["guard_harm_detected"] else "if_harm_missed", "")
    ctx["expect_ni"] = ctx.pop("if_ni_proven" if expect["ni_proven"] else "if_ni_failed", "")
    ctx["next_step"] = ctx.pop("next_step_hold" if hold else "next_step_rollout")
    for name in ("if_primary_significant", "if_primary_missed", "if_harm_detected", "if_harm_missed",
                 "if_ni_failed", "if_ni_proven", "next_step_hold", "next_step_rollout"):
        ctx.pop(name, None)
    return {b["id"]: _fill_case(b["text"], ctx, f"llm/templates.toml[{b['id']!r}]").strip() for b in doc["block"]}


def run_adapter(command, payload):
    """Внешний адаптер модели: подпроцесс, JSON на stdin → `{"blocks": {...}, "attempts": n}` на stdout."""
    if isinstance(command, str):             # в Windows-режиме shlex оставляет кавычки в токенах — снимаем
        command = [part.strip('"') for part in shlex.split(command, posix=(os.name != "nt"))]
    try:
        done = subprocess.run(command, input=json.dumps(payload, ensure_ascii=False),
                              capture_output=True, text=True, encoding="utf-8", timeout=600)
    except (OSError, subprocess.SubprocessError) as exc:
        raise BuildError(f"адаптер модели не запустился: {exc}")
    if done.returncode != 0:
        raise BuildError(f"адаптер модели завершился с кодом {done.returncode}: {done.stderr.strip()[:300]}")
    try:
        return json.loads(done.stdout)
    except ValueError as exc:
        raise BuildError(f"адаптер модели вернул не JSON: {exc}")


def compose(case_ref, provider="template", model=None, consent=False, adapter=None):
    """Стадия text → `cases/<case>/llm/blocks.json`. Сеть — только через адаптер и только с согласия."""
    from .build import declared_numbers, load_inputs, resolve_case   # импорт здесь: build импортирует enrich

    inp = load_inputs(resolve_case(case_ref))
    case, skel = inp["case"], inp["skel"]
    n_keys = ({key for keys in declared_numbers(inp["skel_dir"]).values() for key in keys}
              | set(inp["domain"]["fmt"]))
    allowed = [float(x) for x in skel["allowed_constants"]]
    prompt = PROMPT_PATH.read_text(encoding="utf-8")
    payload = {
        "prompt": prompt,
        "case": {"id": case["id"], "title": case["title"], "brief": case["brief"], "context": case["context"],
                 "expect": case["expect"]},
        "entities": inp["domain"]["entities"],
        "allowed_constants": skel["allowed_constants"],
        "numbers_keys": sorted(n_keys),
        "blocks": list(skel["context_blocks"]),
        "blocks_with_numbers": [b for b in skel["context_blocks"] if b.endswith(".discussion")],
    }
    if provider == "template":
        blocks, attempts = template_blocks(inp), 1
    elif provider == "llm":
        if not consent:
            raise BuildError("модель без явного согласия: для --provider llm нужен флаг --consent-llm (ENV-144)")
        if not model or not adapter:
            raise BuildError("--provider llm требует --model <имя модели> и --adapter <команда>")
        out = run_adapter(adapter, payload)
        blocks, attempts = out.get("blocks"), int(out.get("attempts", 1))
        if not isinstance(blocks, dict):
            raise BuildError("адаптер модели вернул blocks не словарём")
    else:
        raise BuildError(f"провайдер {provider!r}: допустимы template, llm")
    if attempts < 1 or attempts > 3:
        raise BuildError(f"попыток модели {attempts}: не более трёх, каждая — в отчёте (спека ENV-34, б)")
    validate_blocks(blocks, n_keys, allowed, skel["context_blocks"], set(case["context"]), inp["domain"]["entities"])
    fresh = _fresh(inp)
    doc = {"schema": BLOCKS_SCHEMA, "case": case["id"], "provider": provider, "model": model, "attempts": attempts,
           "prompt_sha256": fresh["prompt"], "wrapper_sha256": fresh["wrapper"], "sources": fresh["sources"],
           "blocks": blocks}
    path = inp["case_path"].parent / "llm" / "blocks.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    return {"path": path, "blocks": sorted(blocks), "provider": provider, "model": model}


def cli(argv=None):
    parser = argparse.ArgumentParser(prog="practice_kit compose",
                                     description="Стадия text: блоки кейса вокруг детерминированных чисел.")
    parser.add_argument("case", help="id, каталог кейса или путь к case.toml")
    parser.add_argument("--provider", choices=("template", "llm"), default="template",
                        help="template — детерминированные тексты без модели; llm — внешняя модель через адаптер")
    parser.add_argument("--model", help="имя и версия модели (для провайдера llm)")
    parser.add_argument("--adapter", help="команда адаптера модели: JSON на stdin, JSON на stdout")
    parser.add_argument("--consent-llm", action="store_true",
                        help="явное согласие на вызов модели вне сборки (без него провайдер llm — BuildError)")
    args = parser.parse_args(argv)
    try:
        out = compose(args.case, provider=args.provider, model=args.model, consent=args.consent_llm,
                      adapter=args.adapter)
    except BuildError as exc:
        print(f"ОШИБКА СТАДИИ TEXT: {exc}", file=sys.stderr)
        return 1
    print(f"OK {out['path']} — блоков {len(out['blocks'])}, провайдер {out['provider']}"
          f"{'' if out['model'] is None else ', модель ' + out['model']}")
    return 0


if __name__ == "__main__":
    sys.exit(cli())
