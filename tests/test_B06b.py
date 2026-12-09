"""Тесты B06b: занятия 13, 16, 17 (содержательные ошибки 13, 16, 17 из бэклога B06).
INV-1…INV-5 из specs/B06b.md (ред. 3).

Объекты проверки:
- INV-1: ноутбуки 13, 16, 17 на ревизии REV (по умолчанию HEAD). Для демонстрации падения на
  предыдущих состояниях: B06B_REV=19bd8a3 (круг 1) или B06B_REV=19bd8a3^ (родитель первого коммита).
- INV-2…INV-4 (по задаче): изменения B06b относительно BASE = родитель первого коммита задачи
  (19bd8a3^) до TIP = последний код-коммит круга 2 (0ec55cd). Файлы — по коммитам B06B_COMMITS.
- INV-5: регрессия (сборка сайта).

Правила тестов:
- ноутбуки парсятся через json.loads(... encoding='utf-8'), без nbformat;
- git вызывается через subprocess, сети и внешних данных нет;
- регулярки применяются к декодированному тексту markdown-ячеек, re.I.
"""
import copy
import fnmatch
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
C1 = "1. Дизайн и анализ экспериментов"
NB = {
    "13": f"{C1}/13. Байесовские AB тесты/lecture.ipynb",
    "16": f"{C1}/16. Мета-анализ AB тестов/lecture.ipynb",
    "17": f"{C1}/17. AB тесты в компаниях/lecture.ipynb",
}
B06B_COMMITS = ["19bd8a3", "0ec55cd", "588ea8b"]  # коммиты с темой «B06b:» (круг 1, круг 2, отчёт)
BASE = "19bd8a3^"   # родитель первого коммита задачи
TIP = "0ec55cd"     # последний код-коммит круга 2
REV = os.environ.get("B06B_REV", "HEAD")  # ревизия для INV-1 (состояние корпуса)


# ---------------------------------------------------------------- хелперы
def _git(*args):
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=ROOT,
                          capture_output=True, text=True, encoding="utf-8", check=True).stdout


def _nb(rev, rel):
    return json.loads(_git("show", f"{rev}:{rel}"))


def _text(x):
    return "".join(x) if isinstance(x, list) else (x or "")


def _md(nb):
    """[(индекс ячейки, текст)] для markdown-ячеек."""
    return [(i, _text(c.get("source"))) for i, c in enumerate(nb["cells"])
            if c.get("cell_type") == "markdown"]


def _md_cells_matching(nb, patterns):
    """markdown-ячейки, в которых найдены ВСЕ регулярки (триггер)."""
    return [(i, t) for i, t in _md(nb) if all(re.search(p, t, re.I) for p in patterns)]


# ---------------------------------------------------------------- таблица INV-1 (ред. 3)
# FORBIDDEN: нет ни в одной markdown-ячейке ноутбука.
FORBIDDEN = [
    pytest.param("13", r"HDI[^\n]{0,30}крайне сильно пересекаются", id="13-forbidden-HDI-пересекаются"),
    pytest.param("13", r"это и делает Подход 2", id="13-forbidden-Подход2-делает"),
    pytest.param("16", r"два независимых события со своими вероятностями", id="16-F1-forbidden-независимых-событий"),
    pytest.param("16", r"вероятность получить такую вероятность совместных событий", id="16-F2-forbidden-вероятность-совместных"),
    pytest.param("16", r"Её цена\s*—\s*более широкий интервал\.", id="16-HK-forbidden-цена-шире"),
    pytest.param("16", r"p-value не вероятност", id="16-F1-forbidden-p-value-не-вероятность"),
    pytest.param("16", r"не «?вероятность совместного появления", id="16-F1-forbidden-совместного-появления"),
    pytest.param("16", r"Röver|Rover", id="16-HK-forbidden-Röver-ссылка"),
    pytest.param("17", r"Настоящие взаимодействия редки", id="17-b-forbidden-настоящие-редки"),
    pytest.param("17", r"нижн\w* границ", id="17-ab-forbidden-нижняя-граница"),
]

# CONDITIONAL: (триггер — все регулярки в ячейке; требуемое — каждая регулярка в каждой такой ячейке).
# Каждый триггер должен сработать хотя бы в одной ячейке.
CONDITIONAL = [
    pytest.param("13", [r"между вариантами B и C"],
                 [r"совместн", r"P\(p_B\s*>\s*p_C\)|ожидаем\w* потер"],
                 id="13-B-vs-C-совместная-апостериорная"),
    pytest.param("16", [r"P\[0\.051, 0\.051\]"], [r"глобальн", r"хотя бы в одном"],
                 id="16-F2-P0051-глобальная-H0"),
    pytest.param("16", [r"перемножени"],
                 [r"Произведение p-value[^.]{0,20}статистик", r"не мета-p-value|не является мета"],
                 id="16-F1-перемножение-статистика-не-мета"),
    pytest.param("16", [r"масштаб\w* остатков", r"совпали"], [r"Пауле", r"момент", r"положительн"],
                 id="16-PM-Пауле-Мандель-момент-положительн"),
    pytest.param("16", [r"Хартунга\s*—\s*Кнаппа даёт заявленные"], [r"max\(1,\s*q\)", r"не всегда"],
                 id="16-HK-max1q-не-всегда"),
    pytest.param("17", [r"0\.002%"], [r"обнаруж"],
                 id="17-ac-0002-обнаружено"),
    pytest.param("17", [r"Сравните эти цифры"], [r"мощн", r"ложн", r"не распространённост"],
                 id="17-a-мощн-ложн-не-распространённость"),
]

# Строки таблицы спеки ред. 3 (8 строк): каждая должна быть выполнена (изменена ячейка с якорем).
TABLE_ROWS = [
    pytest.param("13", "между вариантами B и C", id="row-13"),
    pytest.param("16", "Ответ: такие комбинации", id="row-16-F1"),
    pytest.param("16", "P[0.051, 0.051] = 0.018", id="row-16-F2"),
    pytest.param("16", "Здесь две стандартные ошибки совпали", id="row-16-PM"),
    pytest.param("16", "Модель фиксированных эффектов верна только при", id="row-16-HK"),
    pytest.param("17", "Сравните эти цифры с реальными", id="row-17-a"),
    pytest.param("17", "Настоящие взаимодействия редки", id="row-17-b"),
    pytest.param("17", "Что показали реальные данные", id="row-17-c"),
]

# Разрешённые ячейки для INV-3 (по исходному тексту на базе): только ячейки строк таблицы.
ALLOWED_CELL_ANCHORS = {
    "13": ["между вариантами B и C"],
    "16": ["Модель фиксированных эффектов верна", "Здесь две стандартные ошибки совпали",
           "Ответ: такие комбинации", "P[0.051, 0.051] = 0.018"],
    "17": ["Сравните эти цифры с реальными", "Настоящие взаимодействия редки",
           "Что показали реальные данные"],
}

# Дословные тексты «Стало» из таблицы спеки ред. 3 (с ведущей фразой ячейки, на которую опирается триггер).
STALO = [
    ("13", "Однако по отдельным распределениям прироста против A нельзя решить, есть ли победитель между вариантами B и C: "
           "Отдельные распределения прироста против A не отвечают на вопрос «B или C»: перекрытие маргинальных HDI "
           "не означает отсутствия разницы — та же ловушка, что и с перекрытием доверительных интервалов двух групп. "
           "Сравнение B и C требует **совместной** апостериорной: например, $P(p_B > p_C)$ или ожидаемых потерь от выбора, "
           "посчитанных по совместным сэмплам. Подход 2 ниже тоже опирается на совместные сэмплы: он сравнивает каждый "
           "вариант с лучшим из остальных."),
    ("16", "Почему перемножение? Произведение p-value — это **статистика**, выбранная потому, что она мала, когда "
           "p-value в совокупности малы. При верной глобальной $H_0$ и независимых тестах само произведение $p_1p_2$ — "
           "вероятность, что *оба* p-value окажутся не больше наблюдаемых (прямоугольник у начала координат). Но это не "
           "мета-p-value: «такие же или более экстремальные» исходы — все пары с произведением не больше наблюдаемого, "
           "и эта область больше прямоугольника. Её вероятность и есть красная площадь на картинках ниже."),
    ("16", "P[0.051, 0.051] = 0.018, то есть стат. значимый результат! Интерпретация такого мета-p-value: "
           "мета-p-value — вероятность при верной **глобальной** $H_0$ (верны все $k$ нулевых гипотез, тесты независимы) "
           "получить произведение p-value не больше наблюдаемого. Отвержение означает лишь, что **хотя бы в одном** тесте "
           "эффект ненулевой; о размере и знаке общего эффекта метод Фишера ничего не утверждает."),
    ("16", "Здесь две стандартные ошибки совпали в этом примере. По построению масштаб остатков равен единице только у "
           "оценки Пауле — Манделя: она подбирает $\\tau^2$ так, что взвешенная сумма квадратов остатков равна $k-p$ "
           "(если оценка $\\tau^2$ положительна; при усечении в ноль масштаб равен $Q/(k-p)<1$). У оценки методом "
           "моментов (DerSimonian — Laird), которая используется здесь, масштаб равен $Q^*/(k-p)$ и в общем случае не "
           "равен 1, поэтому `scale=1` стоит указывать явно."),
    ("16", "поправка Хартунга — Кнаппа даёт заявленные 94–95%. Обычно интервал HK шире, но не всегда: множитель $q$ "
           "может быть меньше 1, и при малом наблюдаемом разбросе интервал HK уже нормального даже с квантилем "
           "$t_{k-1}$. Поэтому часто используют модификацию с $\\max(1, q)$."),
    ("17", "Сравните эти цифры с реальными, но осторожно. 0.002% — доля комбинаций, где взаимодействие **обнаружено** "
           "(аномально малое p-value) на одном из четырёх продуктов за один день. Это доля обнаружений, а не "
           "распространённость взаимодействий. Проверка маломощна (см. выше в этом занятии), поэтому часть реальных, "
           "особенно слабых, взаимодействий пропущена. А часть обнаруженных может оказаться ложной: проверяются тысячи "
           "пар. Строгой границы ни в одну сторону эта доля не даёт."),
    ("17", "Обнаруженные взаимодействия редки (у Microsoft 0.002% комбинаций на одном продукте); это доля обнаружений, "
           "а не распространённость: слабые взаимодействия проверка пропускает, а часть обнаруженных может быть ложной."),
    ("17", "Что показали реальные данные? **Microsoft** взяла четыре крупных продукта. На четвёртом взаимодействие "
           "обнаружено в 0.002% комбинаций, примерно 1 из 50 000."),
]


# ---------------------------------------------------------------- INV-1
@pytest.mark.parametrize("key,pattern", FORBIDDEN)
def test_inv_1_forbidden(key, pattern):
    nb = _nb(REV, NB[key])
    hits = [i for i, t in _md(nb) if re.search(pattern, t, re.I)]
    assert not hits, f"[{REV}] ноутбук {key}: запрещённая формулировка «{pattern}» в ячейках {hits}"


@pytest.mark.parametrize("key,trigger,required", CONDITIONAL)
def test_inv_1_conditional(key, trigger, required):
    nb = _nb(REV, NB[key])
    triggered = _md_cells_matching(nb, trigger)
    assert triggered, f"[{REV}] ноутбук {key}: триггер {trigger} не сработал ни в одной ячейке"
    bad = []
    for i, t in triggered:
        missing = [r for r in required if not re.search(r, t, re.I)]
        if missing:
            bad.append((i, missing))
    assert not bad, f"[{REV}] ноутбук {key}: в ячейках с триггером {trigger} нет требуемого (ячейка, нет): {bad}"


@pytest.mark.parametrize("key,anchor", TABLE_ROWS)
def test_inv_1_table_row_applied(key, anchor):
    old = _nb(BASE, NB[key])
    # Сравнение по позициям из BASE — только в ревизии задачи TIP (0ec55cd, 106 ячеек, позиции совпадают с BASE).
    # На HEAD после B10c ноутбук 13 короче (106 → 74), позиции сдвинуты: позиция 101 не существует. Поэтому HEAD → TIP.
    new = _nb(TIP if REV == "HEAD" else REV, NB[key])
    # Число ячеек здесь не проверяем: на HEAD оно законно меняется последующими задачами (B07c дописал
    # 4 ячейки в конец 17). Точное равенство числа ячеек — по коммитам задачи против родителей
    # (test_inv_1_commits_keep_cell_count_vs_parent).
    anchored = [i for i, t in _md(old) if anchor in t]
    assert anchored, f"якорь «{anchor}» не найден в базе {BASE} — строка таблицы неверно описана"
    changed = [i for i in anchored
               if _text(new["cells"][i]["source"]) != _text(old["cells"][i]["source"])]
    assert changed, f"[{REV}] строка таблицы «{anchor}»: ячейка {anchored} не изменена относительно {BASE}"


def test_inv_1_forbidden_vs_required():
    """Самопроверка спеки: FORBIDDEN не находит дословных текстов «Стало»; CONDITIONAL находит."""
    forbidden = [(p.values[0], p.values[1], p.id) for p in FORBIDDEN]
    for key, text in STALO:
        for fk, pat, pid in forbidden:
            if fk == key:
                assert not re.search(pat, text, re.I), f"«Стало» ({key}: {text[:60]}…) матчит FORBIDDEN {pid}"
    for ck, trigger, required in (p.values for p in CONDITIONAL):
        matches = [t for k, t in STALO if k == ck and all(re.search(p, t, re.I) for p in trigger)]
        assert matches, f"CONDITIONAL {trigger} ({ck}): ни одно «Стало» не срабатывает"
        for t in matches:
            missing = [r for r in required if not re.search(r, t, re.I)]
            assert not missing, f"«Стало» ({ck}: {t[:60]}…) не содержит требуемого {missing}"


# ---------------------------------------------------------------- INV-2
LESSON_NUM = re.compile(r"\b(0[1-9]|1[0-7]|П[1-7])\b")
LESSON_CTX = re.compile(r"занят|семинар|лекци", re.I)


def _lesson_refs(text):
    """Число номеров занятий с контекстом «занят/семинар/лекци» в 40 символах перед номером."""
    n = 0
    for m in LESSON_NUM.finditer(text):
        if LESSON_CTX.search(text[max(0, m.start() - 40):m.start()]):
            n += 1
    return n


def test_inv_2_cell13_no_lesson_number_and_no_new_refs():
    old = _nb(BASE, NB["13"])
    new = _nb(TIP, NB["13"])
    assert len(old["cells"]) == len(new["cells"])
    triggered = _md_cells_matching(new, [r"между вариантами B и C"])
    assert triggered, f"ячейка 13 с триггером не найдена на {TIP}"
    for i, t in triggered:
        assert not re.search(r"занят\w*\s+\d\d", t, re.I), f"ячейка {i}: «занятие NN» в тексте"
        old_t = _text(old["cells"][i]["source"])
        assert _lesson_refs(t) <= _lesson_refs(old_t), (
            f"ячейка {i}: номеров занятий {_lesson_refs(t)} > база {_lesson_refs(old_t)}")


def test_inv_2_detector_synthetic():
    assert _lesson_refs("см. занятие 13") == 1
    assert _lesson_refs("см. семинар П4") == 1
    assert _lesson_refs("число 13 без контекста") == 0


# ---------------------------------------------------------------- INV-3
def test_inv_3_commits_touch_only_allowed_files():
    allowed_exact = {NB["13"], NB["16"], NB["17"], "docs/PROGRESS.md", "IMPROVEMENT-BACKLOG.md",
                     "tests/test_B06b.py", "tests/README.md", "specs/B06b.md"}
    allowed_globs = ["reports/*B06b*.md"]  # учётные и pipeline-артефакты задачи
    for c in B06B_COMMITS:
        files = [f for f in _git("show", "--name-only", "--format=", c).splitlines() if f]
        assert files, f"коммит {c} не меняет файлов"
        bad = [f for f in files
               if f not in allowed_exact and not any(fnmatch.fnmatch(f, g) for g in allowed_globs)]
        assert not bad, f"коммит {c} меняет неразрешённые файлы: {bad}"


@pytest.mark.parametrize("key", ["13", "16", "17"])
def test_inv_3_code_cells_and_outputs_unchanged(key):
    old = _nb(BASE, NB[key])
    new = _nb(TIP, NB[key])
    assert len(old["cells"]) == len(new["cells"]), "число ячеек изменилось"
    for i, (co, cn) in enumerate(zip(old["cells"], new["cells"])):
        assert co.get("cell_type") == cn.get("cell_type"), f"ячейка {i}: тип изменился"
        if co.get("cell_type") == "code":
            assert co == cn, f"ячейка {i} (code): исходник, выводы или метаданные изменены"


@pytest.mark.parametrize("key", ["13", "16", "17"])
def test_inv_3_changed_md_cells_are_allowed(key):
    """Изменённые markdown-ячейки обязаны быть ячейками строк таблицы спеки (ячейки вне таблицы — FAIL)."""
    old = _nb(BASE, NB[key])
    new = _nb(TIP, NB[key])
    changed = [i for i, (co, cn) in enumerate(zip(old["cells"], new["cells"]))
               if co.get("cell_type") == "markdown"
               and _text(co.get("source")) != _text(cn.get("source"))]
    unauthorized = [i for i in changed
                    if not any(a in _text(old["cells"][i]["source"]) for a in ALLOWED_CELL_ANCHORS[key])]
    assert not unauthorized, (
        f"ноутбук {key}: изменены ячейки вне строк таблицы спеки B06b: {unauthorized} "
        f"(первые 80 симв.: {[_text(old['cells'][i]['source'])[:80] for i in unauthorized]})")


@pytest.mark.parametrize("key", ["13", "16", "17"])
def test_inv_3_notebook_identical_except_md_source(key):
    """Всё, кроме source markdown-ячеек, совпадает с базой (метаданные, id, порядок, картинки)."""
    old = _nb(BASE, NB[key])
    new = _nb(TIP, NB[key])
    norm = copy.deepcopy(new)
    for i, c in enumerate(norm["cells"]):
        if c.get("cell_type") == "markdown":
            c["source"] = old["cells"][i]["source"]
    assert norm == old, "ноутбук отличается от базы не только source markdown-ячеек"


# ---------------------------------------------------------------- INV-4
NUM = re.compile(r"\d+\.\d+|\d+%")


def _outputs_text(nb):
    """Выводы code-ячеек: stream, text/plain и text/html (без <script> и тегов). Картинки не берутся."""
    parts = []
    for c in nb["cells"]:
        if c.get("cell_type") != "code":
            continue
        for o in c.get("outputs", []):
            if o.get("output_type") == "stream":
                parts.append(_text(o.get("text")))
                continue
            data = o.get("data", {})
            if "text/plain" in data:
                parts.append(_text(data["text/plain"]))
            if "text/html" in data:
                h = _text(data["text/html"])
                h = re.sub(r"<script\b.*?</script>", " ", h, flags=re.S | re.I)
                parts.append(re.sub(r"<[^>]+>", " ", h))
    return "\n".join(parts)


def _present(token, text):
    return re.search(rf"(?<![\d.]){re.escape(token)}(?!\d)", text) is not None


def _unsupported_numbers(new_text, old_text, outputs):
    """Числа нового текста, которых нет ни в выводах, ни в той же ячейке до правки."""
    return sorted({n for n in NUM.findall(new_text)
                   if not _present(n, outputs) and not _present(n, old_text)})


# ---------------------------------------------------------------- Q29: названные ячейки-источники
# Ключ — (ноутбук, id markdown-ячейки на TIP, токен NUM.findall); значение — id code-ячеек того же ноутбука на HEAD,
# чей вывод печатает величину, о которой говорит фраза (правило — specs/Q29.md, tests/README.md). Подтверждающий
# текст ключа — выводы ТОЛЬКО названных ячеек HEAD; компаратор — прежний _present; обходной путь «число есть в той
# же ячейке на BASE» применяется первым. На TIP все числа изменённых ячеек 13/16/17 закрыты обходным путём, поэтому
# карта пуста; новое число в этих ячейках потребует ключа.
Q29_SOURCES = {}

# Ключи, которые своя названная ячейка-источник не подтверждает, но которые заклассифицированы явно
# (specs/Q32.md, tests/README.md). Здесь их нет: на TIP все числа изменённых ячеек закрыты обходным путём BASE.
Q29_PARAMS = {}


def _q29_cid(c):
    return c.get("id") or (c.get("metadata") or {}).get("id")


def q29_notebooks(keys=("13", "16", "17")):
    """Реальные данные проверки: {ноутбук: (BASE, TIP, HEAD)}."""
    return {k: (_nb(BASE, NB[k]), _nb(TIP, NB[k]), _nb("HEAD", NB[k])) for k in keys}


def q29_keys(nbs):
    """Контролируемые ключи (ноутбук, id md-ячейки TIP, токен) изменённых md-ячеек после обходного пути BASE."""
    keys = []
    for nb_key, (old, new, _head) in nbs.items():
        for co, cn in zip(old["cells"], new["cells"]):
            if co.get("cell_type") != "markdown":
                continue
            ot, nt = _text(co.get("source")), _text(cn.get("source"))
            if ot == nt:
                continue
            for n in NUM.findall(nt):
                if _present(n, ot):
                    continue
                if (nb_key, _q29_cid(cn), n) not in keys:
                    keys.append((nb_key, _q29_cid(cn), n))
    return keys


def q29_check(nbs, sources, params=None):
    """Отвергнутые ключи: токен без ключа в sources (если нет записи в params) или не найденный (_present) в
    выводах названных ячеек HEAD. nbs — {ноутбук: (BASE, TIP, HEAD)}."""
    if params is None:
        params = Q29_PARAMS
    bad = []
    for key in q29_keys(nbs):
        if key in params and key not in sources:
            continue
        if key not in sources:
            bad.append(key)
            continue
        head = nbs[key[0]][2]
        cells = [c for c in head["cells"] if c.get("cell_type") == "code" and _q29_cid(c) in sources[key]]
        if not _present(key[2], _outputs_text({"cells": cells})):
            bad.append(key)
    return bad


@pytest.mark.parametrize("key", ["13", "16", "17"])
def test_inv_4_numbers_in_changed_md_cells_supported(key):
    """Числа изменённых md-ячеек (TIP против BASE) есть в той же ячейке на BASE или в выводах своей названной
    ячейки-источника HEAD (Q29_SOURCES) или заклассифицированы в Q29_PARAMS; карта полна; неподтверждённых нет."""
    nbs = q29_notebooks((key,))
    sources = {k: v for k, v in Q29_SOURCES.items() if k[0] == key}
    params = {k: v for k, v in Q29_PARAMS.items() if k[0] == key}
    foreign = 0
    for k, ids in sources.items():
        others = tuple(_q29_cid(c) for c in nbs[key][2]["cells"]
                       if c.get("cell_type") == "code" and _q29_cid(c) not in ids)
        if k not in q29_check(nbs, {k: others}):
            foreign += 1
    print(f"\n[info] Q29 test_B06b.py[{key}]: ключей {len(sources)}, из них в пуле подтверждались и чужой ячейкой {foreign}")
    keys = q29_keys(nbs)
    clean = {k for k in params if k not in sources}
    have = set(sources) | clean
    missing = [k for k in keys if k not in have]
    extra = [k for k in have if k not in keys]
    assert not missing and not extra, (f"ноутбук {key}: карта Q29_SOURCES ∪ Q29_PARAMS неполна: "
                                       f"нет ключей {missing}; лишние {extra}")
    bad = q29_check(nbs, sources)
    assert bad == [], (f"ноутбук {key}: числа без источника и без записи в Q29_PARAMS: {sorted(set(bad))}")


def test_inv_4_detector_catches_synthetic_violation():
    outputs = "stream: 0.5 и 12%"
    assert _unsupported_numbers("новое 0.777 и 12%", "старое 12%", outputs) == ["0.777"]
    assert _unsupported_numbers("старое 0.5 и 12%", "старое 12%", outputs) == []
    assert _unsupported_numbers("0.50 — не то же, что 0.5", "", outputs) == ["0.50"]


# ---------------------------------------------------------------- INV-5
def test_inv_5_build_site_exit_zero(built_site):
    r = built_site.proc
    assert r.returncode == 0, f"site/build_site.py: код {r.returncode}\n{r.stderr[-2000:]}"


def _count_equal_to_parent(child_nb, parent_nb):
    """Инъекционно проверяемый предикат: число ячеек ребёнка равно числу ячеек родителя."""
    return len(child_nb["cells"]) == len(parent_nb["cells"])


@pytest.mark.parametrize("commit", B06B_COMMITS)
def test_inv_1_commits_keep_cell_count_vs_parent(commit):
    """Коммиты задачи B06b: для каждого файла, который коммит меняет, число ячеек равно родителю."""
    files = [f for f in _git("show", "--name-only", "--format=", commit).splitlines() if f.endswith(".ipynb")]
    for rel in files:
        parent = _nb(f"{commit}^", rel)
        child = _nb(commit, rel)
        assert _count_equal_to_parent(child, parent), (
            f"{commit}: в {rel} ячеек {len(child['cells'])} против родителя {len(parent['cells'])}")


def test_inv_1_count_check_catches_injected_cell_in_b06b_commit():
    """Инъекция: копия ноутбука коммита 19bd8a3 с лишней и с удалённой ячейкой — предикат ловит оба."""
    rel = NB["17"]
    parent = _nb("19bd8a3^", rel)
    child = _nb("19bd8a3", rel)
    assert _count_equal_to_parent(child, parent), "без инъекции коммит должен проходить"
    extra = copy.deepcopy(child)
    extra["cells"].append(copy.deepcopy(child["cells"][0]))
    missing = copy.deepcopy(child)
    del missing["cells"][-1]
    assert not _count_equal_to_parent(extra, parent), "лишняя ячейка не поймана"
    assert not _count_equal_to_parent(missing, parent), "удалённая ячейка не поймана"
