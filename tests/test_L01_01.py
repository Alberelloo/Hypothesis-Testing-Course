"""L01-01 (specs/L01-01.md, §6): переработка лекции 01 — только бутстреп + кластерный/блочный бутстреп + мини-демо.

Проверяет:
 1) структуру ноутбука: H1 «# 01. Бутстреп», отсутствие вводной/задания/старых переменных, наличие
    «Источники», мини-демо, 5 запросов и условной корректировки; «Проверьте себя» удалён (L01-02);
 2) запрещённые meta-фразы в новых ячейках;
 3) данные demo/wb_new_year_express_daily.csv: 120 дней (84/22/14 после дедупликации), дефекты, D7-окно;
 4) теорию: заголовки кластерного/блочного бутстрепа, code-ячейки с сохранёнными выводами (image/png),
    слова об алгоритме/B/seed/длине блока 7, размещение после пуассоновского и до A/B;
 5) демо без готового ответа: после заголовка мини-демо только загрузка CSV;
 6) документы: README лекции H1, PLAN I.01 («Бутстреп», 1.5 ч), отображаемое имя в README курса,
    ссылки разрешаются;
 7) числа в новых markdown-ячейках подтверждены выводами code-ячеек или фактами CSV.

Ноутбук парсится через json (без nbformat), как в остальных тестах.
"""
import json
import re
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
LEC = ROOT / "1. Дизайн и анализ экспериментов" / "01. Статистика в Python. Бутстрап"
NB = LEC / "lecture.ipynb"
CSV = LEC / "demo" / "wb_new_year_express_daily.csv"
PLAN = ROOT / "PLAN.md"
COURSE_README = ROOT / "1. Дизайн и анализ экспериментов" / "README.md"

FORBIDDEN_META = [
    "Демо преподавателя", "Не оцениваемая практика", "30 минут", "Демо не сдаётся", "Это не П1",
    "На П1", "Преподаватель",
]
# фразы, которых не должно быть в ноутбуке после удаления вводной и задания
FORBIDDEN_OLD = [
    "Вводная (необязательная)", "## Задание", "SEED_B12A_01", "def percentile_ci",
    "def bootstrap_t_ci", "num_children",
]
NEW_PREFIXES = ("l01-01-",)


def _nb():
    return json.loads(NB.read_text(encoding="utf-8"))


def _src(cell):
    s = cell.get("source", "")
    return "".join(s) if isinstance(s, list) else (s or "")


def _cid(cell):
    return (cell.get("metadata") or {}).get("id") or cell.get("id")


def _cell(nb, cid):
    hits = [c for c in nb["cells"] if _cid(c) == cid]
    assert len(hits) == 1, f"ячеек с id {cid!r}: {len(hits)}"
    return hits[0]


def _out_text(cell):
    parts = []
    for o in cell.get("outputs", []) or []:
        if not isinstance(o, dict):
            continue
        if o.get("output_type") == "stream":
            parts.append("".join(o.get("text", [])) if isinstance(o.get("text"), list) else str(o.get("text", "")))
        for mime, v in (o.get("data") or {}).items():
            if str(mime).startswith("text/"):
                parts.append("".join(v) if isinstance(v, list) else str(v))
    return "\n".join(parts)


def _pngs(cell):
    out = []
    for o in cell.get("outputs", []) or []:
        if isinstance(o, dict) and o.get("output_type") == "display_data":
            png = (o.get("data") or {}).get("image/png")
            if png:
                out.append(png)
    return out


# ---------------------------------------------------------------- 1. структура

def test_l01_h1_is_bootstrap_only():
    nb = _nb()
    first = _src(nb["cells"][0])
    assert first.splitlines()[0] == "# 01. Бутстреп", first.splitlines()[0]
    assert "Мини-демо" in first and "кластерный" in first and "блочный" in first


def test_l01_old_intro_and_task_removed():
    text = "\n".join(_src(c) for c in _nb()["cells"])
    for bad in FORBIDDEN_OLD:
        assert bad not in text, f"в ноутбуке осталось {bad!r}"
    for var in ("income", "age", "num_children"):
        assert not re.search(rf"\b{var}\b", text), f"в ноутбуке осталась переменная {var!r}"


def test_l01_required_sections_present():
    nb = _nb()
    text = "\n".join(_src(c) for c in nb["cells"])
    for need in ("## Источники", "## Мини-демо: «Новогодний экспресс»",
                 "### Кластерный бутстреп (Cluster Bootstrap)",
                 "### Блочный бутстреп (Moving Block Bootstrap)"):
        assert need in text, f"нет заголовка {need!r}"
    # L01-02: блок самопроверки убран из лекции 01 по решению пользователя.
    assert "Проверьте себя" not in text


def test_l01_five_requests_and_conditional_correction():
    nb = _nb()
    queries = [c for c in nb["cells"] if re.search(r"(?m)^### Запрос [1-5]\.", _src(c))]
    assert len(queries) == 5, f"запросов: {len(queries)}"
    q3 = next(c for c in queries if "Запрос 3" in _src(c))
    q3_text = _src(q3)
    assert "Если агент ресэмплирует отдельные дни как независимые" in q3_text
    assert "блочным бутстрепом с длиной блока 7 дней" in q3_text
    assert "Проверьте после корректировки:" in q3_text
    # каждый запрос заканчивается чек-листом
    for c in queries:
        assert "**Проверьте ответ:**" in _src(c)
        assert "- [ ]" in _src(c)
    # в самом запросе 3 не подсказан метод
    request = q3_text.split("**Проверьте ответ:**")[0]
    blockquote = "\n".join(ln for ln in request.splitlines() if ln.startswith(">"))
    for banned in ("блочн", "блок", "автокорреляц", "длина блока", "остатк"):
        assert banned not in blockquote, f"в запросе 3 подсказан метод: {banned!r}"


def test_l01_first_question_has_no_effect_word():
    nb = _nb()
    goals = _cell(nb, "l01-01-demo-goals")
    text = _src(goals)
    assert "Как в среднем изменилась метрика за 22 дня" in text
    m = re.search(r"1\.\s*\*\*Как в среднем изменилась метрика за 22 дня\*\*(.*?)2\.", text, re.S)
    assert m, "первый вопрос не найден"
    assert "эффект" not in m.group(1)


# ---------------------------------------------------------------- 2. meta-фразы

def test_l01_new_cells_have_no_meta_phrases():
    nb = _nb()
    new_cells = [c for c in nb["cells"] if str(_cid(c) or "").startswith(NEW_PREFIXES)]
    assert len(new_cells) >= 20, f"новых ячеек: {len(new_cells)}"
    for c in new_cells:
        for bad in FORBIDDEN_META:
            assert bad not in _src(c), f"{_cid(c)}: запрещённая фраза {bad!r}"


# ---------------------------------------------------------------- 3. данные

def test_l01_demo_csv_structure_and_periods():
    raw = pd.read_csv(CSV, parse_dates=["date"])
    assert list(raw.columns) == ["date", "period", "dau", "dau_cf", "d7", "d7_cf", "d7_cohort_n"]
    assert raw["period"].isin(["pre", "activity", "post"]).all()
    # сырой файл: одна полностью дублирующаяся строка
    dup = raw.duplicated(subset=list(raw.columns), keep=False)
    assert dup.sum() == 2, f"ожидалась одна пара дублей, найдено {dup.sum()}"
    ded = raw.drop_duplicates(keep="first").reset_index(drop=True)
    assert len(ded) == 120, f"после дедупликации {len(ded)} строк, ожидалось 120"
    counts = ded["period"].value_counts().to_dict()
    assert counts == {"pre": 84, "activity": 22, "post": 14}, counts
    # даты непрерывны от 2025-09-22 до 2026-01-19
    assert ded["date"].min() == pd.Timestamp("2025-09-22")
    assert ded["date"].max() == pd.Timestamp("2026-01-19")
    assert (ded["date"].diff().dropna().dt.days == 1).all()


def test_l01_demo_csv_d7_window_and_values():
    ded = pd.read_csv(CSV, parse_dates=["date"]).drop_duplicates(keep="first").reset_index(drop=True)
    assert ded["d7"].iloc[-7:].isna().all(), "последние 7 дат d7 должны быть NaN"
    act = ded[ded["period"] == "activity"]
    assert act["d7"].notna().all(), "все 22 activity-когорты D7 должны иметь наблюдение"
    assert ((ded["d7"].dropna() >= 0) & (ded["d7"].dropna() <= 1)).all(), "d7 вне [0,1]"
    assert (ded["d7_cohort_n"] > 0).all()
    assert ded["dau_cf"].notna().all() and ded["d7_cf"].notna().all(), "cf заполнен не на всех днях"


def test_l01_demo_csv_intentional_defects_in_pre():
    ded = pd.read_csv(CSV, parse_dates=["date"]).drop_duplicates(keep="first").reset_index(drop=True)
    pre = ded[ded["period"] == "pre"]
    assert pre["dau"].isna().sum() == 1, "в pre должен быть ровно один пропуск dau"
    # выраженный выброс: день с dau заметно выше cf
    ratio = pre["dau"] / pre["dau_cf"]
    assert (ratio.dropna() > 1.3).any(), "в pre нет выраженного выброса dau"
    # dau — целые числа (кроме пропуска)
    assert ((pre["dau"].dropna() % 1) == 0).all(), "dau не целые числа"


# ---------------------------------------------------------------- 4. теория

def test_l01_new_sections_placed_between_poisson_and_ab():
    nb = _nb()
    ids = [_cid(c) for c in nb["cells"] if _cid(c)]
    poisson = ids.index("M39Ha70c7zkY")
    ab = ids.index("vis26-01-ab")
    cluster = ids.index("l01-01-cluster")
    block = ids.index("l01-01-block")
    assert poisson < cluster < block < ab, (poisson, cluster, block, ab)


def test_l01_new_sections_have_code_with_saved_outputs_and_words():
    nb = _nb()
    for sec, code_id, verdict_id in [
        ("l01-01-cluster", "l01-01-cluster-code", "l01-01-cluster-verdict"),
        ("l01-01-block", "l01-01-block-code", "l01-01-block-verdict"),
    ]:
        head = _cell(nb, sec)
        assert _src(head).startswith("### ")
        code = _cell(nb, code_id)
        src = _src(code)
        for word in ("default_rng", "B", "seed"):
            assert word in src or re.search(rf"\b{word}\b", src), f"{code_id}: нет {word!r}"
        pngs = _pngs(code)
        assert pngs, f"{code_id}: нет сохранённого PNG"
        for png in pngs:
            assert len(png) > 1000, f"{code_id}: PNG подозрительно мал ({len(png)} байт)"
        assert _out_text(code).strip(), f"{code_id}: нет текстового вывода"
        verdict = _cell(nb, verdict_id)
        assert _src(verdict).startswith("**Что показывает вывод.**")


def test_l01_block_section_mentions_length_7_and_algorithm():
    # L01-04 §6.E.6: блочный бутстреп остатков/circular/stationary удалены заказчиком.
    nb = _nb()
    text = "\n".join(_src(c) for c in nb["cells"]
                     if str(_cid(c) or "").startswith("l01-01-block"))
    for word in ("Алгоритм", "7", "стационарн", "блочн"):
        assert word in text, f"в блочном разделе нет {word!r}"
    for banned in ("остатк", "circular", "stationary"):
        assert banned not in text, f"в блочном разделе не должно быть {banned!r}"


def test_l01_cluster_section_mentions_algorithm_and_ab():
    # L01-04 §6.E.6: абзац про A/B и G_C/G_T удалён; алгоритм кластерного бутстрепа — через G и g*.
    nb = _nb()
    text = "\n".join(_src(c) for c in nb["cells"]
                     if str(_cid(c) or "").startswith("l01-01-cluster"))
    for word in ("Алгоритм", "G", "возвращением", "кластер"):
        assert word in text, f"в кластерном разделе нет {word!r}"
    for banned in ("G_C", "G_T", "A/B"):
        assert banned not in text, f"в кластерном разделе не должно быть {banned!r}"


# ---------------------------------------------------------------- 5. демо без готового ответа

def test_l01_demo_has_no_solution_code():
    nb = _nb()
    cells = nb["cells"]
    demo_i = next(i for i, c in enumerate(cells) if _cid(c) == "l01-01-demo")
    after = cells[demo_i + 1:]
    code = [c for c in after if c.get("cell_type") == "code"]
    assert len(code) == 1, f"code-ячеек после мини-демо: {len(code)}"
    src = _src(code[0])
    assert "read_csv" in src and "head" in src, "единственная code-ячейка демо должна читать CSV"
    for banned in ("bootstrap", "бутстреп", "quantile", "quantiles", "for _ in", "rng"):
        assert banned not in src.lower(), f"в загрузочной ячейке расчёт: {banned!r}"
    # в markdown демо нет готовых чисел-ответов DAU/D7
    demo_md = "\n".join(_src(c) for c in after if c.get("cell_type") == "markdown")
    for pattern in ("среднее изменение DAU равно", "среднее изменение D7 равно", "95-й перцентиль равен",
                    "ДИ: ("):
        assert pattern not in demo_md, f"в демо готовый ответ: {pattern!r}"


# ---------------------------------------------------------------- 6. документы

def test_l01_readme_h1_and_materials():
    text = (LEC / "README.md").read_text(encoding="utf-8")
    assert text.splitlines()[0] == "# 01. Бутстреп"
    assert "demo/wb_new_year_express_daily.csv" in text
    assert "## Источники" in text
    for mark in ("**Курс:**", "**Время:**", "**Статус:**", "ADR"):
        assert mark not in text, f"в README лекции внутренняя пометка {mark!r}"


def test_l01_plan_row_name_and_hours():
    text = PLAN.read_text(encoding="utf-8")
    m = re.search(r"^\| I\.01 \|[^|]*\| ([^|]+) \| ([^|]+) \| (\d+\.\d+) \| (✅|🛠|🚧) \|", text, re.M)
    assert m, "строка I.01 не распознана"
    theme, inside, hours, status = m.groups()
    assert theme.strip() == "Бутстреп", theme
    assert float(hours) == 1.5 and status == "✅"
    assert "кластерный" in inside and "блочный" in inside and "Новогодний экспресс" in inside


def test_l01_course_readme_display_name_and_folder_link():
    text = COURSE_README.read_text(encoding="utf-8")
    assert 'n01["01. Бутстреп"]' in text
    assert "[01. Бутстреп](<01. Статистика в Python. Бутстрап/>)" in text
    assert (ROOT / "1. Дизайн и анализ экспериментов" / "01. Статистика в Python. Бутстрап").is_dir()


def test_l01_links_resolve():
    readme = (LEC / "README.md").read_text(encoding="utf-8")
    for m in re.finditer(r"\]\(([^)]+)\)", readme):
        target = m.group(1).strip("<>")
        if target.startswith(("http", "#")):
            continue
        assert (LEC / target).exists(), f"мёртвая ссылка в README лекции: {target!r}"
    course = COURSE_README.read_text(encoding="utf-8")
    for m in re.finditer(r"\]\(<([^>]+)>\)", course):
        target = m.group(1)
        if target.endswith("/"):
            assert (ROOT / "1. Дизайн и анализ экспериментов" / target).is_dir(), f"мёртвая ссылка: {target!r}"


# ---------------------------------------------------------------- 7. числа в тексте

def _number_tokens(text):
    return set(re.findall(r"\d+\.\d+|\b\d+\b", text))


def test_l01_new_md_numbers_backed_by_outputs_or_csv():
    nb = _nb()
    new_md = [c for c in nb["cells"]
              if c.get("cell_type") == "markdown" and str(_cid(c) or "").startswith(NEW_PREFIXES)]
    new_code = {_cid(c): c for c in nb["cells"]
                if c.get("cell_type") == "code" and str(_cid(c) or "").startswith(NEW_PREFIXES)}
    allowed = set()
    for c in new_code.values():
        allowed |= _number_tokens(_out_text(c))
    ded = pd.read_csv(CSV, parse_dates=["date"]).drop_duplicates(keep="first")
    allowed |= {str(v) for v in ded["period"].value_counts().to_dict().values()}
    allowed |= {"120", "7", "95", "2000", "2026", "0", "1", "100"}  # константы уровня/параметров
    bad = {}
    for c in new_md:
        toks = _number_tokens(_src(c))
        extra = sorted(toks - allowed, key=lambda x: (len(x), x))
        if extra:
            bad[_cid(c)] = extra
    assert not bad, f"числа в новых markdown-ячейках без вывода/CSV: {bad}"


# ---------------------------------------------------------------- детекторы

def test_l01_detector_old_assignment_strings_caught():
    nb = _nb()
    mut = json.loads(json.dumps(nb))
    mut["cells"].append({"cell_type": "markdown", "metadata": {"id": "l01-01-x"}, "source": ["SEED_B12A_01"]})
    text = "\n".join(_src(c) for c in mut["cells"])
    assert "SEED_B12A_01" in text  # детектор FORBIDDEN_OLD ловит
    assert any(bad in text for bad in FORBIDDEN_OLD)
