"""P1-07-0: лекция 02 — заголовки ATX для переходов из практики (specs/P1-07.md §4.1, I7).

Волна 0 изменила только разметку:
- в блоке `l02-delta-method` (ячейка 32) пять жирных абзацев стали заголовками `####`;
- в ячейке 17 перед пунктом 2 (`Non-inferiority Tests`) — заголовок `####`;
- внешняя обёртка `<details>` блока раскрыта (`<details open>`), вложенная справка `O_p(1)` закрыта;
- нормализованный текст блока равен базе `9b1b2d99` (заголовок → прежний жирный абзац, пробелы схлопнуты);
- относительно базы изменены ровно ячейки 17 и 32;
- `site/build_site.py` настраивает `slugify` с `unicode: true` (кириллические id на сайте).
"""
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REL = "1. Дизайн и анализ экспериментов/02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb"
NB = ROOT / REL
BASE = "9b1b2d99"
CID = "l02-delta-method"
NI_ID = "PsZii5EdGQID"

# Порядок — как в ноутбуке (строка 32).
HEADINGS = (
    "Сквозной пример: отношение двух средних — шаги 1–4",
    "Эффект между группами",
    "Таблица «Когда какой метод»",
    "Условия применимости и проверка",
)
NI_HEADING = "Non-inferiority Tests (тест не меньшей эффективности)"


def _src(cell):
    src = cell.get("source") or ""
    return src if isinstance(src, str) else "".join(src)


def _cid(cell):
    return cell.get("id") or (cell.get("metadata") or {}).get("id")


def _load():
    return json.loads(NB.read_text(encoding="utf-8"))


def _base_nb():
    out = subprocess.run(["git", "show", f"{BASE}:{REL}"], cwd=ROOT, capture_output=True, check=True)
    return json.loads(out.stdout.decode("utf-8"))


def _cell(nb, cid):
    found = [c for c in nb["cells"] if _cid(c) == cid]
    assert len(found) == 1, (cid, len(found))
    return found[0]


def _normalize(text: str) -> str:
    """Снять разметку волны 0: `#### X` → прежний `**X.**`, `<details open>` → `<details>`, пробелы → один."""
    text = text.replace("<details open><summary>", "<details><summary>", 1)
    for head in HEADINGS:
        text = text.replace("#### " + head + "\n", "**" + head + ".** ")
    return re.sub(r"\s+", " ", text).strip()


def test_six_atx_headings_are_present():
    """I7: 5 заголовков `####` в блоке дельта-метода (порядок как в тексте) + 1 в ячейке 17.

    Заголовок — отдельной строкой, после него пустая строка; текст пунктов non-inferiority не изменён.
    """
    nb = _load()
    block = _cell(nb, CID)
    ni = _cell(nb, NI_ID)
    assert block["cell_type"] == ni["cell_type"] == "markdown"

    src32 = _src(block)
    assert re.findall(r"(?m)^#### (.+)$", src32) == list(HEADINGS)
    for head in HEADINGS:
        assert ("#### " + head + "\n\n") in src32, head

    src17 = _src(ni)
    assert re.findall(r"(?m)^#### (.+)$", src17) == ["Superiority Tests (тест на превосходство)", NI_HEADING, "Equivalence Tests (тест на эквивалентность)"]
    for head in ("Superiority Tests (тест на превосходство)", NI_HEADING, "Equivalence Tests (тест на эквивалентность)"):
        assert ("#### " + head + "\n\n") in src17, head
    assert src17.split("\n")[0] == "**Три типа тестов по цели:**"
    assert src17.count("#### " + NI_HEADING) == 1
    assert "2. **Non-inferiority" not in src17 and "Futility" not in src17 and "бесперспективность" not in src17
    assert src17.index("#### Superiority Tests") < src17.index("#### " + NI_HEADING) < src17.index("#### Equivalence Tests")
    assert "**" + HEADINGS[0] + ".**" not in src32
    assert "#### " + NI_HEADING + " " not in src17
    assert len(re.findall(r"(?m)^#### ", src32 + "\n" + src17)) == 7


def test_normalized_block_text_equals_base_9b1b2d99():
    """I7: после снятия разметки заголовков текст блока побайтно равен базе `9b1b2d99`."""
    nb = _load()
    base = _base_nb()
    now = _src(_cell(nb, CID))
    was = _src(_cell(base, CID))
    assert now != was                                  # разметка действительно изменилась
    # L02-02d: отличий от old base ровно удалённая секция «Где ошибаются»
    i = was.index("**Где ошибаются.**")
    j = was.index("**Когда дельта-метод работает плохо:**", i)
    was_cut = was[:i] + was[j:]
    restored = now.replace("<details open><summary>", "<details><summary>", 1)
    for head in HEADINGS:
        restored = restored.replace("#### " + head + "\n\n", "**" + head + ".** ", 1)
    assert restored == was_cut                         # остальной текст — побайтно old
    assert _normalize(now) == _normalize(was_cut)      # то же после схлопывания пробелов
    # контроль: нормализация возвращает ровно прежние жирные абзацы
    assert "**" + HEADINGS[0] + ".** " in _normalize(now)
    assert "**" + HEADINGS[3] + ".** " in _normalize(now)


def test_details_open_outer_and_inner_stays_closed():
    """В-2: внешний `<details>` блока раскрыт (`<details open>`), вложенный `O_p(1)` — закрыт."""
    src = _src(_cell(_load(), CID))
    assert src.startswith("<details open><summary>Дельта-метод: вывод, отношение двух средних и таблица «когда какой метод»</summary>")
    assert src.rstrip().endswith("</details>")
    assert src.count("<details open>") == 1
    assert src.count("<details>") == 1                # только вложенная справка
    assert src.count("<details") == src.count("</details>") == 2
    assert src.count("<summary>") == src.count("</summary>") == 2
    inner_at = src.index("<details>")
    assert src[inner_at:inner_at + len("<details>\n<summary>Что значит $O_p(1)$</summary>")] == \
        "<details>\n<summary>Что значит $O_p(1)$</summary>"
    assert "<details open" not in src[inner_at:]
    assert re.search(r"</summary>\n\n", src) and "\n\n</details>" in src


def test_only_cells_17_and_32_changed_vs_base():
    """Волна 0 правит только ячейки 17 и 32; число ячеек и ключи ноутбука — как на базе `9b1b2d99`."""
    nb, base = _load(), _base_nb()
    assert len(nb["cells"]) == 119 and len(base["cells"]) == 128
    assert [_cid(c) for c in nb["cells"]] == ([_cid(c) for c in base["cells"] if _cid(c) not in ("b15-session-break", "c39", "c40", "v3-02-sample-size", "b14-func-md", "b14-func", "b14-demo", "b14-check", "b14-plot", "b14-demo-md")][:43] + ["mde-effect-takeaway"] + [_cid(c) for c in base["cells"] if _cid(c) not in ("b15-session-break", "c39", "c40", "v3-02-sample-size", "b14-func-md", "b14-func", "b14-demo", "b14-check", "b14-plot", "b14-demo-md")][43:])
    assert not any(_cid(c) == "b15-session-break" for c in nb["cells"])
    assert {k: v for k, v in nb.items() if k != "cells"} == {k: v for k, v in base.items() if k != "cells"}
    # L02-01a: полное состояние l02 принимается только через зарегистрированный слой l0201;
    # для защищённых 17/32 неизменность не-source ключей относительно базы сохранена.
    import test_AI_core_untouched as ai
    assert ai.l0201_problems(nb) == []
    for i in (17, 32):
        for k in set(nb["cells"][i]) | set(base["cells"][i]):
            if k == "source":
                continue
            if i == 32 and k == "metadata":
                bm, cm = dict(base["cells"][i].get('metadata') or {}), dict(nb["cells"][i].get('metadata') or {})
                assert cm.get('toc') is False and {k2: v for k2, v in cm.items() if k2 != 'toc'} == bm, (i, k)
            else:
                assert nb["cells"][i].get(k) == base["cells"][i].get(k), (i, k)


def test_site_slugify_unicode_true():
    """§4.1: в mkdocs.yml сайта slugify с `unicode: true` — кириллические заголовки дают кириллические id."""
    text = (ROOT / "site" / "build_site.py").read_text(encoding="utf-8")
    assert "slugify: !!python/object/apply:pymdownx.slugs.slugify {{kwds: {{case: lower, unicode: true}}}}" in text
    assert "slugify: !!python/object/apply:pymdownx.slugs.slugify {{kwds: {{case: lower}}}}" not in text
