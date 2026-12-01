"""Тесты B07b: П7 «Финальный кейс» — рубрика 5 × 3, правило зачёта, сводка для решения, эталон в <details>.

Инварианты INV-1…INV-5 из specs/B07b.md («Инварианты для тестов»). Состояние корпуса читается из
ревизии B07B_REV (по умолчанию HEAD) через `git show`, ноутбук парсится через json (без nbformat).
Проверки «что изменила задача» (раздел «Что изменила задача») — только по коммитам с темой `B07b:`
относительно их родителей (`git show <h>^` против `git show <h>`), учётные файлы DoD разрешены.

Прогон на родителе be46e11 (состояние до задачи): `B07B_REV=be46e11^ pytest tests/test_B07b.py`.
"""
import json
import os
import re
import subprocess
from pathlib import Path
from urllib.parse import quote, unquote

import pytest

ROOT = Path(__file__).resolve().parent.parent
COURSE_DIR_NAME = "1. Дизайн и анализ экспериментов"
P7_DIR = f"{COURSE_DIR_NAME}/П7. Финальный кейс"
NB_REL = f"{P7_DIR}/practice.ipynb"
README_REL = f"{P7_DIR}/README.md"
ADR8_REL = "docs/decisions/0008-final-case-p7.md"
RAW_PREFIX = "https://github.com/Alberelloo/Hypothesis-Testing-Course/tree/main/"
REV = os.environ.get("B07B_REV", "HEAD")

# Учётные файлы DoD (CLAUDE.md §6: паспорт, статус, отчёты, тесты) и файлы самой задачи.
ALLOWED_COMMIT_FILES = {
    NB_REL, README_REL, ADR8_REL,
    "reports/coder-B07b.md", "reports/tester-B07b.md", "reports/reviewer-B07b.md",
    "specs/B07b.md", "tests/test_B07b.py", "tests/test_B07a.py", "tests/README.md",
    "docs/PROGRESS.md", "IMPROVEMENT-BACKLOG.md",
}

CRITERIA = [
    "К1. План до данных", "К2. Доверие к данным", "К3. Оценка эффекта",
    "К4. Guardrail", "К5. Решение и коммуникация",
]
MASTERY_SENTENCE = "Работа зачтена, если сумма ≥ 8 из 10 и ни по одному критерию нет 0."
LEVEL_HEADERS = ["0 — не выполнено", "1 — частично", "2 — выполнено"]
# Параметры плана из INV-4 (нормализованная запись: без пробелов, запятая → точка).
PLAN_PARAMS = {"5%", "80%", "90%", "95%", "0.3", "14", "8", "5.2"}
FORBIDDEN_IN_ETALON = ["безопасно", "значимо не ухудшил", "с 95% вероятностью", "продлим тест"]
# Число (с точкой, экспонентой или без), необязательная единица (%, п.п., ₽) — для INV-4.
NUM_RE = re.compile(r"(?<![\w.,])(\d+(?:[.,]\d+)?(?:e-\d+)?)(?!\d)(\s*(?:%|п\.п\.|₽))?")
URL_RE = re.compile(r"https?://\S+")


# ---------- общий доступ к состоянию и парсинг ----------

def _git(*args):
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=str(ROOT),
                          capture_output=True, encoding="utf-8", check=True).stdout


def _show(rel, rev=None):
    return _git("show", f"{rev or REV}:{rel}")


def _nb(rev=None):
    return json.loads(_show(NB_REL, rev))


def src(cell):
    s = cell.get("source", "")
    return "".join(s) if isinstance(s, list) else s


def _outputs_stream(cell):
    parts = []
    for o in cell.get("outputs", []) or []:
        if o.get("output_type") == "stream":
            t = o.get("text", "")
            parts.append("".join(t) if isinstance(t, list) else t)
    return "".join(parts)


def _section8(cells):
    """Ячейки раздела 8 от заголовка «## 8.» до следующего «## » (или конца)."""
    start = [i for i, c in enumerate(cells)
             if c["cell_type"] == "markdown" and src(c).startswith("## 8. ")]
    assert len(start) == 1, f"заголовков «## 8.»: {len(start)}"
    i0 = start[0]
    end = len(cells)
    for j in range(i0 + 1, len(cells)):
        if cells[j]["cell_type"] == "markdown" and src(cells[j]).startswith("## "):
            end = j
            break
    return list(range(i0, end))


def _strip_links(text):
    """Ссылки [текст](url) → текст; голые URL вырезаны (чтобы %20 и «09» из адресов не давали ложных чисел)."""
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    return URL_RE.sub(" ", text)


def _table_blocks(text):
    """Группы подряд идущих строк, начинающихся с «|» (одна группа = одна таблица)."""
    blocks, cur = [], []
    for line in text.splitlines():
        if line.strip().startswith("|"):
            cur.append(line.strip())
        elif cur:
            blocks.append(cur)
            cur = []
    if cur:
        blocks.append(cur)
    return blocks


def _cells_of_row(row):
    return [c.strip() for c in row.strip().strip("|").split("|")]


def _rubric(nb):
    sec = _section8(nb["cells"])
    rub = [i for i in sec if nb["cells"][i]["cell_type"] == "markdown" and "### Рубрика" in src(nb["cells"][i])]
    return sec, rub


def _etalon_index(cells):
    idx = [i for i, c in enumerate(cells)
           if c["cell_type"] == "markdown" and "<details>" in src(c) and "<summary>Эталон решения" in src(c)]
    assert len(idx) == 1, f"ячеек с <details> и «Эталон решения»: {len(idx)}"
    return idx[0]


def _normalize_numbers(text):
    """Запятая → точка; пробелы внутри групп цифр (53 364) убираются."""
    text = text.replace(",", ".")
    return re.sub(r"(?<=\d) (?=\d{3}(?!\d))", "", text)


def _numbers(text):
    """(число, ключ) для чисел с точкой, с %, п.п., ₽ или целых ≥ 10. Ключ — число + «%», если было %."""
    out = []
    for m in NUM_RE.finditer(_normalize_numbers(text)):
        num, unit = m.group(1), (m.group(2) or "").strip()
        if "." in num or unit or int(re.match(r"\d+", num).group(0)) >= 10:
            key = num + ("%" if "%" in unit else "")
            out.append((num, key))
    return out


def _b07b_commits():
    rows = _git("log", "--format=%H%x09%s", "HEAD").splitlines()
    out = []
    for r in rows:
        h, _, subj = r.partition("\t")
        if subj.startswith("B07b:"):
            out.append(h)
    return out


# ---------- INV-1 (структурный): рубрика — одна ячейка, одна таблица 4 × 5, все ячейки непустые ----------

def test_inv_1_rubric_one_cell_one_table_4cols_5rows_k1_k5_all_filled():
    """INV-1: в разделе 8 ровно одна markdown-ячейка с «### Рубрика»; в ней одна таблица из 4 столбцов;
    шапка начинается с «| Критерий |»; ровно 5 строк данных с К1…К5 по порядку (названия из спеки);
    все 20 ячеек непустые (после strip, не «—»)."""
    nb = _nb()
    sec, rub = _rubric(nb)
    assert len(rub) == 1, f"ячеек с «### Рубрика» в разделе 8: {len(rub)}"
    text = src(nb["cells"][rub[0]])
    blocks = _table_blocks(text)
    assert len(blocks) == 1, f"таблиц в ячейке рубрики: {len(blocks)}"
    rows = blocks[0]
    assert rows[0].startswith("| Критерий |"), rows[0]
    assert re.fullmatch(r"\|(\s*-+\s*\|){4}", rows[1]), f"разделитель: {rows[1]}"
    data = rows[2:]
    assert len(data) == 5, f"строк данных: {len(data)}"
    problems = []
    for k, row in enumerate(data, start=1):
        cells = _cells_of_row(row)
        if len(cells) != 4:
            problems.append(f"строка {k}: столбцов {len(cells)}")
            continue
        if cells[0] != CRITERIA[k - 1]:
            problems.append(f"строка {k}: критерий «{cells[0]}», ожидался «{CRITERIA[k - 1]}»")
        for col, val in enumerate(cells):
            if val in ("", "—"):
                problems.append(f"строка {k}, столбец {col}: пусто")
    assert not problems, problems


# ---------- INV-2 (контентный): уровни 0/1/2 в шапке; mastery-правило с 8 и 10 ----------

def test_inv_2_header_levels_0_1_2_and_mastery_cell_with_8_and_10():
    """INV-2: в шапке таблицы уровни «0 — не выполнено», «1 — частично», «2 — выполнено»; в разделе 8 есть
    ячейка с mastery-правилом (содержит «8» и «10»; текст совпадает с формулировкой спеки)."""
    nb = _nb()
    sec, rub = _rubric(nb)
    header = _cells_of_row(_table_blocks(src(nb["cells"][rub[0]]))[0][0])
    assert header[1:] == LEVEL_HEADERS, header
    mastery = [i for i in sec if i not in rub and nb["cells"][i]["cell_type"] == "markdown"
               and "зачт" in src(nb["cells"][i]).casefold()]
    assert len(mastery) == 1, f"ячеек с mastery-правилом: {len(mastery)}"
    text = " ".join(src(nb["cells"][mastery[0]]).split())
    assert "8" in text and "10" in text, text
    assert MASTERY_SENTENCE in text, text


# ---------- INV-3 (структурный): эталон в <details>, 150–300 слов, порядок ячеек ----------

def test_inv_3_etalon_details_150_to_300_words_after_rubric_and_summary():
    """INV-3: в разделе 8 есть markdown-ячейка с «<details>» и «<summary>Эталон решения»; число слов внутри
    <details> (без тегов, без URL) — от 150 до 300; ячейка эталона идёт после рубрики и после code-ячейки
    «Сводка для решения»."""
    nb = _nb()
    cells = nb["cells"]
    e = _etalon_index(cells)
    assert e in _section8(cells), "эталон вне раздела 8"
    body = src(cells[e])
    m = re.search(r"<details>(.*?)</details>", body, re.S)
    assert m, "нет закрытого блока <details>…</details>"
    inner = _strip_links(m.group(1))
    inner = re.sub(r"<[^>]+>", " ", inner)
    words = [w for w in inner.split() if re.search(r"[^\W_]", w)]
    print(f"\nслов внутри <details> (без тегов и URL): {len(words)}")
    assert 150 <= len(words) <= 300, f"слов в эталоне: {len(words)}"
    rub = _rubric(nb)[1]
    summ = [i for i, c in enumerate(cells) if c["cell_type"] == "code" and "Сводка для решения" in src(c)]
    assert len(summ) == 1, f"ячеек «Сводка для решения»: {summ}"
    assert e > rub[0] and e > summ[0], f"порядок: рубрика {rub[0]}, сводка {summ[0]}, эталон {e}"


def test_inv_3_section8_order_task_rubric_rule_summary_etalon_breakdown():
    """INV-3 / Требуемый результат п. 1–6: раздел 8 — строго в порядке: заголовок, задание (структура
    «Решение → Основание → Ограничения → Следующий шаг»), рубрика, правило зачёта, code-сводка,
    эталон, разбор «Как эталон набирает 10 из 10»."""
    nb = _nb()
    cells = nb["cells"]
    sec = _section8(cells)
    kinds = []
    for i in sec:
        s = src(cells[i])
        if i == sec[0]:
            kinds.append("heading")
        elif cells[i]["cell_type"] == "code":
            kinds.append("summary" if "Сводка для решения" in s else "other-code")
        elif "### Рубрика" in s:
            kinds.append("rubric")
        elif "<details>" in s:
            kinds.append("etalon")
        elif s.startswith("**Правило зачёта.**"):
            kinds.append("rule")
        elif "Как эталон набирает 10 из 10" in s:
            kinds.append("breakdown")
        elif s.startswith("Напишите решение для продакта"):
            kinds.append("task")
        else:
            kinds.append("unknown")
    assert kinds == ["heading", "task", "rubric", "rule", "summary", "etalon", "breakdown"], kinds
    task = src(cells[sec[1]])
    pos = [task.find(w) for w in ["Решение", "Основание", "Ограничения", "Следующий шаг"]]
    assert all(p >= 0 for p in pos) and pos == sorted(pos), f"структура задания: {pos}"


# ---------- INV-4 (контентный): числа эталона ⊂ stream-вывод сводки ----------

def test_inv_4_every_etalon_number_is_in_summary_stream_output():
    """INV-4: каждое число эталона (с точкой/запятой, %, п.п., ₽ или целое ≥ 10; URL вырезаны) встречается
    (после запятая → точка) в stream-выводе code-ячейки, непосредственно предшествующей эталону.
    Исключения — только параметры плана {5%, 80%, 90%, 95%, 0.3 п.п., 14, 8, 5.2}."""
    nb = _nb()
    cells = nb["cells"]
    e = _etalon_index(cells)
    prev = cells[e - 1]
    assert prev["cell_type"] == "code" and "Сводка для решения" in src(prev), "ячейка перед эталоном — не сводка"
    out = _normalize_numbers(_outputs_stream(prev))
    body = src(cells[e])
    m = re.search(r"<details>(.*?)</details>", body, re.S)
    text = re.sub(r"<[^>]+>", " ", _strip_links(m.group(1)))
    found = _numbers(text)
    assert found, "в эталоне не найдено ни одного числа — проверка бессмысленна"
    missing = []
    for num, key in found:
        if key in PLAN_PARAMS:
            continue
        if not re.search(rf"(?<![\d.]){re.escape(num)}(?!\d)", out):
            missing.append(num)
    print(f"\nчисел в эталоне: {len(found)}; без подтверждения: {missing}")
    assert not missing, f"числа эталона без подтверждения выводом сводки: {missing}"


# ---------- INV-5 (контентный): вывод «не катим», ITT, android 5.2, ссылка по ADR 0002 D3, запреты ----------

def test_inv_5_etalon_conclusion_itt_android_link_and_forbidden_phrases():
    """INV-5: эталон содержит «не катим» (без учёта регистра), «ITT», «android 5.2», ссылку на папку
    лекции 04 или 09 в формате ADR 0002 D3; не содержит «безопасно», «значимо не ухудшил»,
    «с 95% вероятностью», «продлим тест»."""
    nb = _nb()
    body = src(nb["cells"][_etalon_index(nb["cells"])])
    low = body.casefold()
    assert "не катим" in low, "нет вывода «не катим»"
    assert "ITT" in body, "нет ITT"
    assert "android 5.2" in body, "нет «android 5.2»"
    folders = {}
    for prefix in ("04. ", "09. "):
        f = [p for p in _git("ls-tree", "-d", "--name-only", REV, COURSE_DIR_NAME + "/").splitlines()
             if Path(p).name.startswith(prefix)]
        assert len(f) == 1, f"папок «{prefix}» в курсе: {f}"
        folders[prefix] = RAW_PREFIX + quote(f[0])
    urls = re.findall(r"\]\((https://github\.com/[^)\s]+)\)", body)
    assert any(u in folders.values() for u in urls), f"ссылки на 04/09 по D3: {urls} vs {folders}"
    for u in urls:
        if "Hypothesis-Testing-Course/tree/main/" in u:
            path = unquote(u.split("tree/main/", 1)[1])
            assert u == RAW_PREFIX + quote(path), f"ссылка не по ADR 0002 D3: {u}"
    for bad in FORBIDDEN_IN_ETALON:
        assert bad not in low, f"запрещённая подстрока в эталоне: «{bad}»"


# ---------- «Что изменила задача»: коммиты «B07b:» против родителей ----------

def test_changed_commits_touch_only_allowed_files():
    """Коммиты с темой «B07b:» меняют только файлы задачи и учётные файлы DoD (сравнение с родителем)."""
    commits = _b07b_commits()
    assert commits, "нет коммитов с темой «B07b:»"
    bad = {}
    for h in commits:
        changed = _git("diff", "--name-only", f"{h}^", h).splitlines()
        extra = sorted(set(changed) - ALLOWED_COMMIT_FILES)
        if extra:
            bad[h[:7]] = extra
    assert not bad, f"файлы вне разрешённого списка: {bad}"


def test_changed_commits_keep_cells_0_to_51_source_and_only_readme_line_added():
    """Коммиты B07b не меняют исходники ячеек 0–51 П7 (разделы 1–7) и добавляют в README П7 ровно одну строку."""
    for h in _b07b_commits():
        old = json.loads(_show(NB_REL, f"{h}^"))["cells"]
        new = json.loads(_show(NB_REL, h))["cells"]
        for i in range(52):
            assert old[i]["cell_type"] == new[i]["cell_type"], f"{h[:7]}: тип ячейки {i}"
            assert src(old[i]) == src(new[i]), f"{h[:7]}: source ячейки {i} изменён"
        diff = _git("diff", "-U0", f"{h}^", h, "--", README_REL).splitlines()
        added = [l for l in diff if l.startswith("+") and not l.startswith("+++")]
        removed = [l for l in diff if l.startswith("-") and not l.startswith("---")]
        if added or removed:
            assert len(added) == 1 and not removed, f"{h[:7]}: README: +{len(added)} -{len(removed)}"
            assert "Рубрика" in added[0] and "раздел" in added[0], added[0]


def test_changed_adr_0008_has_rubric_section_and_r1_r6():
    """ADR 0008 после задачи содержит раздел о рубрике (3 уровня, mastery 8/10 без нулей) и пункты R1–R6."""
    text = _show(ADR8_REL)
    assert "## Рубрика: 3 уровня вместо 5×2 аудита, mastery 8/10 без нулей (B07b)" in text
    for k in range(1, 7):
        assert re.search(rf"\*\*R{k}\.", text), f"нет пункта R{k}"


# ---------- сверка с детектором B04 и запрещённые формулировки ----------

def test_no_forbidden_guardrail_phrases_in_p7_by_b04_detector():
    """Детектор B04 INV-1 (R1/R2) на ревизии B07b не находит нарушений в единицах П7 (включая рубрику К4)."""
    import test_B04 as b4  # детектор B04 (tests/test_B04.py), тот же, что в B04 INV-1
    viol = [v for v in b4._violations(REV) if v[0] == "П7"]
    assert not viol, viol


def test_rubric_k4_has_no_незначим_plus_безопасн_pair():
    """К4 (уровни 0/1) не содержит пары «незначим…» + «безопасн…» в одном абзаце (ADR 0008 R3)."""
    nb = _nb()
    sec, rub = _rubric(nb)
    row = [r for r in _table_blocks(src(nb["cells"][rub[0]]))[0] if r.startswith("| К4")][0]
    norm = " ".join(row.split()).casefold()
    assert not re.search(r"незначим\w*.{0,60}безопасн\w*", norm), norm
    assert "безопасн" not in norm, norm
