"""P1-05-1: лекция 02 — блок «Дельта-метод» и ячейка 55 (specs/P1-05.md §3, I1–I4).

I1  12 разделов §3.2 по порядку; таблица «когда какой метод» — 8 строк, начинающихся с `| **`;
    шаги 1–4: асимптотика → градиент (Тейлор) → квадратичная форма → подстановка.
I2  в блоке нет «линеаризац», «позже», «практик», «занятие 05»; нет чисел-результатов.
I3  ячейка 55 `gM_Ap0KwRdda` указывает на блок ниже и не упоминает линеаризацию;
    все прочие ячейки л02 (кроме 55 и 56) побайтно равны базе 0c9f0519.
I4  figures/l02/manifest.json: notebook_sha256 = sha256(lecture.ipynb), cache_key сходится.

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
BASE = "0c9f0519"
SHA256_BLOCK = "3b9b42b4f1085291e3197d27e1ed6848512d3a1146879f18ca2234a1cdd825ec"   # состояние P1-05-7a
SHA256_55 = "3ef0b6bfd76b93280b421e89c537431b5375fc48b592a05e69530a77423c0ba7"
MANIFEST = ROOT / "figures" / "l02" / "manifest.json"

FORBIDDEN = ("линеаризац", "позже", "практик", "занятие 05")

SECTIONS = (
    "**Задача.**",
    "**Шаг 1. Асимптотика оценки.**",
    "**Шаг 2. Градиент (разложение Тейлора).**",
    "**Шаг 3. Квадратичная форма.**",
    "**Шаг 4. Подстановка (plug-in).**",
    "**Сквозной пример: отношение двух средних — шаги 1–4.**",
    "**Эффект между группами.**",
    "**Таблица «Когда какой метод».**",
    "**Где ошибаются.**",
    "**Когда дельта-метод работает плохо:**",
    "**Условия применимости и проверка.**",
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
    assert cell.get("id") == CID and (cell.get("metadata") or {}) == {"id": CID}
    assert set(cell) == {"cell_type", "id", "metadata", "source"}
    assert hashlib.sha256(_src(cell).encode("utf-8")).hexdigest() == SHA256_BLOCK
    assert nb["nbformat"] == 4

    src = _src(cell)
    # <details>: внешняя обёртка блока + справка «Что значит O_p(1)» (шаг 2)
    assert src.startswith("<details><summary>Дельта-метод: вывод, отношение двух средних и таблица «когда какой метод»</summary>")
    assert src.rstrip().endswith("</details>")
    assert src.count("<details>") == src.count("</details>") == 2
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
                   r"1+(\bar m-1)\rho", r"\mu_Y>0", "бутстрепу по пользователям", "симуляция — проверка, не доказательство",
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
    """I3: ячейка 55 `gM_Ap0KwRdda` указывает на блок ниже и не упоминает линеаризацию; изменены ровно две
    ячейки (55 и 56), все прочие побайтно равны базе 0c9f0519; ключ ноутбука тот же."""
    nb = _load()
    base = _base_nb()
    cells, b_cells = nb["cells"], base["cells"]
    assert len(cells) == len(b_cells) == 173
    assert {k: v for k, v in nb.items() if k != "cells"} == {k: v for k, v in base.items() if k != "cells"}
    changed = [i for i, (a, b) in enumerate(zip(cells, b_cells))
               if json.dumps(a, ensure_ascii=False, sort_keys=True) != json.dumps(b, ensure_ascii=False, sort_keys=True)]
    assert changed == [55, 56], changed
    assert _cid(cells[55]) == ANCHOR and _cid(cells[56]) == CID
    # на базе 0c9f0519 блок — состояние P1-04-1b; ячейка 55 — состояние ENV-43
    assert hashlib.sha256(_src(b_cells[56]).encode("utf-8")).hexdigest() == \
        "31214278d092d8e1d8e14125e70e2b49377f669d95c4362d5342746458892403"
    assert hashlib.sha256(_src(b_cells[55]).encode("utf-8")).hexdigest() == \
        "9bffef28696d2204476d174fe9ebebcae7e937515350bd269bf49ae9c822dc16"
    # ячейка 55: только source изменён (metadata/id/тип — как на базе)
    for k in set(cells[55]) | set(b_cells[55]):
        if k != "source":
            assert cells[55].get(k) == b_cells[55].get(k), k
    assert hashlib.sha256(_src(cells[55]).encode("utf-8")).hexdigest() == SHA256_55
    old = _src(cells[55])
    assert "дельта-методом (вывод и таблица «когда какой метод» — в блоке «Дельта-метод» ниже в этой лекции; обзор — [X5 Tech](https://habr.com/ru/companies/X5Tech/articles/740476/)), либо бутстрепом по пользователям." in old
    assert "линеаризац" not in old.lower()
    assert "практика П1" not in old and "занятие 05" not in old and "позже в курсе), либо с помощью" not in old
    # блок 56 — следующая ячейка после 55, ссылка «ниже» разрешается
    assert _cid(cells[56]) == CID and 56 == 55 + 1
    # ячейка 55 — markdown; блок тоже; прочие ячейки не тронуты (сравнение выше)
    assert cells[55]["cell_type"] == cells[56]["cell_type"] == "markdown"


def test_i4_figures_manifest_matches_notebook():
    """I4: figures/l02/manifest.json — свежий: notebook_sha256 = sha256 ноутбука, cache_key = _cache_key(...)."""
    man = json.loads(MANIFEST.read_text(encoding="utf-8"))
    nb_sha = hashlib.sha256(NB.read_bytes()).hexdigest()
    assert man["notebook_sha256"] == nb_sha
    key = hashlib.sha256("\n".join([man["notebook_sha256"], man["requirements_sha256"], man["tool_sha256"],
                                     man["docker_image_id"]]).encode("utf-8")).hexdigest()
    assert man["cache_key"] == key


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
