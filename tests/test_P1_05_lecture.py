"""P1-05-1: лекция 02 — блок «Дельта-метод» и ячейка 55 (specs/P1-05.md §3, I1–I4).

I1  12 разделов §3.2 по порядку; таблица «когда какой метод» — 8 строк, начинающихся с `| **`;
    шаги 1–4: асимптотика → градиент (Тейлор) → квадратичная форма → подстановка.
I2  в блоке нет «линеаризац», «позже», «практик», «занятие 05»; нет чисел-результатов.
I3  (P1-07-0) база 9b1b2d99 — 128 ячеек; изменены ровно ячейки 17 (заголовок non-inferiority)
    и 32 (блок «Дельта-метод»: 5 заголовков ATX и `<details open>`); якорь `gM_Ap0KwRdda`
    (индекс 31) указывает на блок ниже; все прочие ячейки побайтно равны базе.
P1-05-7a (specs/P1-05.md §12.1, R3–R5) — точечные правки текста блока: остаток R_n при одной/двух
производных, условие положительной корреляции в «Правиле» и «Главных выводах», обозначения K и z.
"""
import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REL = "1. Дизайн и анализ экспериментов/02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb"
NB = ROOT / REL
CID = "l02-delta-method"
ANCHOR = "gM_Ap0KwRdda"
BASE = "9b1b2d99"
SHA256_BLOCK = "ea2d66d39af9bd3e2c1189b9459975ed4cdc973e33f7c27955b3ca960c9fbdf7"   # состояние P1-07-0
SHA256_55 = "3ef0b6bfd76b93280b421e89c537431b5375fc48b592a05e69530a77423c0ba7"
FORBIDDEN = ("линеаризац", "позже", "практик", "занятие 05")

SECTIONS = (
    "**Задача.**",
    "**Шаг 1. Асимптотика оценки.**",
    "**Шаг 2. Градиент (разложение Тейлора).**",
    "**Шаг 3. Квадратичная форма.**",
    "**Шаг 4. Подстановка (plug-in).**",
    "#### Сквозной пример: отношение двух средних — шаги 1–4",
    "#### Эффект между группами",
    "#### Таблица «Когда какой метод»",
    "**Когда дельта-метод работает плохо:**",
    "#### Условия применимости и проверка",
    "**Рецепт.**",
)


def _src(cell):
    src = cell.get("source") or ""
    return src if isinstance(src, str) else "".join(src)


def _cid(cell):
    return cell.get("id") or (cell.get("metadata") or {}).get("id")


def _load():
    return json.loads(NB.read_text(encoding="utf-8"))


def _block(nb=None):
    nb = nb or _load()
    cells = nb["cells"]
    ids = [_cid(c) for c in cells]
    assert ids.count(CID) == 1, f"ячейка {CID}: найдено {ids.count(CID)}"
    return nb, cells[ids.index(CID)], ids


def _base_nb():
    out = subprocess.run(["git", "show", f"{BASE}:{REL}"], cwd=ROOT, capture_output=True, check=True)
    return json.loads(out.stdout.decode("utf-8"))


def test_i1_block_structure_12_sections_and_8_rows():
    """I1: блок — markdown-ячейка на месте (сразу после якоря), `<details>`-обёртка; 12 разделов §3.2
    строго по порядку; шаги 1–4 на месте; таблица «когда какой метод» — 8 строк с формулами."""
    nb, cell, ids = _block()
    assert ids.index(CID) == ids.index(ANCHOR) + 1
    assert cell["cell_type"] == "markdown"
    assert cell.get("id") == CID and (cell.get("metadata") or {}) == {"id": CID, "toc": False}  # L02-02d: metadata.toc=false
    assert set(cell) == {"cell_type", "id", "metadata", "source"}
    assert hashlib.sha256(_src(cell).encode("utf-8")).hexdigest() == SHA256_BLOCK
    assert nb["nbformat"] == 4

    src = _src(cell)
    # <details>: внешняя обёртка блока + справка «Что значит O_p(1)» (шаг 2)
    assert src.startswith("<details open><summary>Дельта-метод: вывод, отношение двух средних и таблица «когда какой метод»</summary>")
    assert src.rstrip().endswith("</details>")
    assert src.count("<details open>") == 1          # P1-07-0 (В-2): внешняя обёртка раскрыта
    assert src.count("<details>") == 1                # вложенная справка «Что значит O_p(1)» закрыта
    assert src.count("<details") == src.count("</details>") == 2
    assert src.count("<summary>") == src.count("</summary>") == 2
    assert re.search(r"</summary>\n\n", src) and "\n\n</details>" in src
    assert "<summary>Что значит $O_p(1)$</summary>" in src
    assert "metadata" not in src and "slideshow" not in src

    pos = 0
    for head in SECTIONS:
        i = src.find(head, pos)
        assert i >= 0, f"нет раздела §3.2 (или нарушен порядок): {head!r}"
        pos = i + len(head)

    rows = [ln for ln in src.splitlines() if ln.startswith("| **")]
    assert len(rows) == 8, len(rows)
    for r, lab in zip(rows, ["**Value**"] * 2 + ["**Ratio**"] * 3 + ["**Квантиль**"] * 3):
        assert r.startswith("| " + lab), r[:60]
    assert rows[0].startswith("| **Value** | **Absolute**")
    assert rows[1].startswith("| **Value** | **Uplift**")
    assert rows[2].startswith("| **Ratio** | **В группе**")
    assert rows[3].startswith("| **Ratio** | **Absolute**")
    assert rows[4].startswith("| **Ratio** | **Uplift**")
    assert rows[5].startswith("| **Квантиль** | **iid**")
    assert rows[6].startswith("| **Квантиль** | **кластеризация**")
    assert rows[7].startswith("| **Квантиль** | **эффект**")
    # формулы дословно из ячейки 49 (4 условия: формула отношения, SE, квантильная аппроксимация, бутстреп)
    assert r"\widehat{\mathrm{Var}}(\hat e)=\dfrac{s_t^2}{n_t}+\dfrac{s_c^2}{n_c}" in rows[0]
    assert r"\dfrac{\bar X_t^2}{\bar X_c^4}" in rows[1]
    assert r"\dfrac{1}{n}\Bigl[\dfrac{s_X^2}{\bar Y^2}-2\dfrac{\bar X}{\bar Y^3}s_{XY}" in rows[2]
    assert r"\widehat{\mathrm{Var}}(\hat r_t)+\widehat{\mathrm{Var}}(\hat r_c)" in rows[3]
    assert r"\dfrac{\hat r_t^2}{\hat r_c^4}\widehat{\mathrm{Var}}(\hat r_c)" in rows[4]
    assert r"X_{(\lceil np\rceil)}" in rows[5] and r"L=n(p-z\sigma)" in rows[5] and r"U=n(p+z\sigma)+1" in rows[5]
    assert r"\hat\sigma_{\mathrm{eff}}" in rows[6] and r"\sum S_i/\sum N_i" in rows[6] \
        and r"L=K(p-z\hat\sigma_{\mathrm{eff}})" in rows[6] and r"U=K(p+z\hat\sigma_{\mathrm{eff}})+1" in rows[6]
    assert "кластерный бутстреп по пользователям" in rows[7] and "перцентили бутстреп-распределения" in rows[7]

    # обозначения t/c + сноска про кейс (без запрещённого «практик»)
    assert "Обозначения в таблице — как в остальной лекции" in src
    assert "в кейсе B — тестовая, A — контрольная" in src
    # формулы шагов 1–4, сквозного примера, эффектов, условий
    for needle in (r"\xrightarrow{d} \mathcal{N}(0, \Sigma)", r"\nabla g(\theta)^{\top}(\hat{\theta}_n - \theta)",
                   r"R_n = O_p(1/n)", r"\sqrt n R_n \to_p 0", r"\nabla g(\theta)^{\top}\Sigma\,\nabla g(\theta)",
                   r"\frac{1}{n-1}", r"z_{1-\alpha/2}", r"r = \frac{\mu_X}{\mu_Y}", r"\hat r = \frac{\bar X}{\bar Y}",
                   r"\widehat{\mathrm{Var}}(\hat r)=\frac{1}{n}\Big[\frac{s_X^2}{\bar Y^2}",
                   r"\widehat{\mathrm{Var}}(\hat u)", r"h(r_c, r_t) = r_t/r_c",
                   "отношение средних", "а не среднее индивидуальных отношений",
                   r"\mu_Y>0", "бутстрепу по пользователям", "симуляция — проверка, не доказательство",
                   "Применяем дельта-метод"):
        assert needle in src, needle
    # слово «бутстрап» (эталон 49) → «бутстреп», как в остальной лекции
    assert "бутстрап" not in src and "бутстреп" in src


def test_i2_forbidden_words_and_no_result_numbers():
    """I2: в блоке нет «линеаризац», «позже», «практик», «занятие 05» (регистронезависимо); чисел-результатов
    нет — вне формул встречаются только структурные номера шагов/списка."""
    _, cell, _ = _block()
    src = _src(cell)
    low = src.lower()
    for bad in FORBIDDEN:
        assert bad not in low, bad

    outside = re.sub(r"\$\$.*?\$\$", " ", src, flags=re.S)
    outside = re.sub(r"\$[^$\n]+\$", " ", outside)
    outside = re.sub(r"\*\*Шаг \d\.", "**Шаг N.", outside)
    outside = re.sub(r"\*Шаг \d\.\*", "*Шаг N.*", outside)
    outside = outside.replace("шаги 1–4", "шаги N–N")
    outside = re.sub(r"(?m)^\d+\. ", "N. ", outside)
    digits = re.findall(r"\d", outside)
    assert not digits, re.findall(r".{0,25}\d.{0,25}", outside)


def test_i3_cell55_and_other_cells_equal_base():
    """I3 (P1-07-0): база 9b1b2d99 — 128 ячеек; изменены ровно ячейки 17 и 32 (заголовки ATX,
    `<details open>`), все прочие побайтно равны базе; якорь `gM_Ap0KwRdda` (31) → блок (32)."""
    nb = _load()
    base = _base_nb()
    cells, b_cells = nb["cells"], base["cells"]
    # L02-02b: [68] b15-session-break удалён (128→127), остальные survivor-id в том же порядке.
    assert len(cells) == 119 and len(b_cells) == 128
    assert [_cid(c) for c in cells] == ([_cid(c) for c in b_cells if _cid(c) not in ("b15-session-break", "c39", "c40", "v3-02-sample-size", "b14-func-md", "b14-func", "b14-demo", "b14-check", "b14-plot", "b14-demo-md")][:43] + ["mde-effect-takeaway"] + [_cid(c) for c in b_cells if _cid(c) not in ("b15-session-break", "c39", "c40", "v3-02-sample-size", "b14-func-md", "b14-func", "b14-demo", "b14-check", "b14-plot", "b14-demo-md")][43:])
    assert not any(_cid(c) == "b15-session-break" for c in cells)
    assert {k: v for k, v in nb.items() if k != "cells"} == {k: v for k, v in base.items() if k != "cells"}
    # L02-01a: изменённые ячейки (17/32 от P1-07-0 и 2,4,5,6,7 от L02-01a) принимаются только через
    # зарегистрированный слой l0201; защищённые SHA и структура 17/31/32 проверяются ниже без изменений.
    import test_AI_core_untouched as ai
    assert ai.l0201_problems(nb) == []
    assert _cid(cells[17]) == "PsZii5EdGQID" and _cid(cells[31]) == ANCHOR and _cid(cells[32]) == CID
    # изменены только source двух ячеек (metadata/id/тип — как на базе)
    for i in (17, 32):
        for k in set(cells[i]) | set(b_cells[i]):
            if k == "source":
                continue
            if i == 32 and k == "metadata":
                bm, cm = dict(b_cells[i].get('metadata') or {}), dict(cells[i].get('metadata') or {})
                assert cm.get('toc') is False and {k2: v for k2, v in cm.items() if k2 != 'toc'} == bm, (i, k)
            else:
                assert cells[i].get(k) == b_cells[i].get(k), (i, k)
        assert cells[i]["cell_type"] == b_cells[i]["cell_type"] == "markdown"
    # якорь 31 (бывшая ячейка 55) не менялся с P1-05-7a; блок 32 — состояние P1-07-0
    assert hashlib.sha256(_src(cells[31]).encode("utf-8")).hexdigest() == SHA256_55
    assert hashlib.sha256(_src(cells[32]).encode("utf-8")).hexdigest() == SHA256_BLOCK
    old = _src(cells[31])
    assert "дельта-методом (вывод и таблица «когда какой метод» — в блоке «Дельта-метод» ниже в этой лекции; обзор — [X5 Tech](https://habr.com/ru/companies/X5Tech/articles/740476/)), либо бутстрепом по пользователям." in old
    assert "линеаризац" not in old.lower()
    assert "практика П1" not in old and "занятие 05" not in old and "позже в курсе), либо с помощью" not in old
    # блок 32 — следующая ячейка после якоря 31, ссылка «ниже» разрешается
    assert 32 == 31 + 1


def test_r3_r4_r5_round_fixes():
    """P1-05-7a (specs/P1-05.md §12.1, R3–R5).
    R3: $R_n=O_p(1/n)$ — только при двух производных; при одной — $o_p(n^{-1/2})$; в обоих случаях $\\sqrt n R_n\\to_p0$.
    R4: условие положительной корреляции — и в «Правиле», и во 2-м пункте «Главных выводов».
    R5: $K$ — число событий и $z=z_{1-\\alpha/2}$ в строках квантиля — в строке обозначений таблицы."""
    _, cell, _ = _block()
    src = _src(cell)
    assert ("при двух производных $R_n = O_p(1/n)$, при одной $R_n = o_p(n^{-1/2})$; "
            "в обоих случаях $\\sqrt n R_n \\to_p 0$.") in src
    assert "то $R_n = O_p(1/n)$ и" not in src
    assert ("События одного пользователя зависимы; при положительной корреляции событий внутри пользователя "
            "(обычно так) наивный расчёт по событиям занижает разброс.") in src
    assert ("При положительной корреляции событий внутри пользователя (обычно так) наивные ДИ по событиям "
            "для среднего чека и квантильных метрик дают покрытие ниже номинального.") in src
    assert "$K$ — число событий; в строках квантиля $z=z_{1-\\alpha/2}$." in src
