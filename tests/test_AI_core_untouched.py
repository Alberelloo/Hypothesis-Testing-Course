"""AI-04: охранные тесты AI-трека — ручное ядро, ядро расчётов П3/П4, часы (specs/AI-04.md).

Каждая проверка — чистая функция-предикат `*_errors(base, head) -> list[str]` (пустой список = норма).
`base` — ревизия git (база), `head` — корень рабочего дерева (`Path`). Для настоящей проверки head = корень
репозитория (файлы на диске: `git ls-files` ∪ `git ls-files --others --exclude-standard`); для негативных
тестов head = временная копия в `tmp_path` с подложенным нарушением.

Инварианты: AI04-INV-1 (INV-5, ядро 01–08, П1, П2), AI04-INV-2 (счётчики solution/assert),
AI04-INV-3 (INV-13 (1), ячейки П3/П4), AI04-INV-4 (INV-13 (3)–(4), CSV/README/генераторы),
AI04-INV-5 (INV-8, hours_canon.py), AI04-INV-7 (негативные проверки). INV-9 (медиа) — test_AI_no_pii_media.py.

Редакция ENV-09e (ADR 0036 D7/D8): критерий 1 больше не побайтный для ноутбуков занятия — перевыполнение ENV-09
законно меняет в них `outputs`, строку `SEED` в первой code-ячейке и числа markdown (вне ядра ADR — ещё явный сид
вызова библиотеки). Правило проверяется по JSON-ключам и по строкам source (`core_files_errors` → `_notebook_errors`);
метаданные, состав/порядок/id/типы ячеек, `execution_count` и все прочие файлы — как на базе. Детекторы и положительный
контроль — тесты `test_neg_env09_*` / `test_pos_env09_*` (мутации во временных копиях лекций).

Слой ENV-29d (запись `ENV_TEXT_EDITS`): текстовые правки лекций 02 и 08 (ENV-29a, ENV-29d — устранение ложных утверждений
о существовании эффекта из значимости) зарегистрированы поимённо. Ожидание не ослаблено: вне записи в markdown меняются
только числа; в записанной markdown-ячейке меняется только `source` и не добавляются числа, metadata/outputs/id/тип/порядок
ячеек — как на базе. Защита записи — `test_env29d_text_layer_guards`, детекторы — `test_neg_env29d_text_detectors` и
`test_neg_env29d_number_predicate_unit`.
Слой ENV-42b (запись `PINNED_EDITS`): исправление подтверждённых дефектов ревизии курса (`reports/course-walkthrough-verify.md`,
§2A) в л05 (ячейки 12, 17, 36, 37, 78), л07 (35) и л08 (25) — код, текст и новое число. Правило — по ожидаемому содержимому:
для каждой записанной ячейки хранится sha256 её `source` после правки, и текущий `source` должен совпасть с ним; любая иная
правка записанной ячейки и любая правка вне записи краснеют, `outputs`/`metadata` — по общему правилу. л07/35 — осознанное
исключение для ядра ADR (ADR 0042, дополнение ENV-42b). Защита записи — `test_env42b_pinned_layer_guards`, детекторы —
`test_neg_env42b_pinned_detectors`.
Слой ENV-42a в л03/л04 (запись `PINNED_EDITS_42A`, формат тот же, что у ENV-42b): снятие подтверждённых дефектов ревизии
(`reports/coder-ENV-42a.md`, коммит dc9e539) — л03 (ячейки 2 — код, 8, 30) и л04 (64 — код, 65). Запись ожидает свой
коммит задачи (`_pinned_task_errors`) и жива (`_pinned_layer_errors`). л03 — ядро ADR: допуск ровно трём состояниям
трёх ячеек (ADR 0042, дополнение ENV-42a). Защита записи — `test_env42a_pinned_layer_guards`, детекторы —
`test_neg_env42a_pinned_detectors`.
Слой ENV-43 в л02 (запись `PINNED_EDITS_43`, формат тот же): числа, которые цитирует текст лекции, печатаются выводом ячеек
(`reports/coder-ENV-43.md`, коммит a923f0c) — ячейки 27, 41, 58, 74, 81, 100 (код — добавлена печать) и 24 (текст: «в 100 раз
меньше» → «в 106.5 раза меньше»). Ячейки 41 и 100 без id — записаны по индексу, ключ («02», «#41»). л02/24 входит и в запись
ENV_TEXT_EDITS (ENV-29d): к ней применяется только правило sha256, текстовый допуск «без новых чисел» — нет. Запись ожидает свой
коммит задачи (`_pinned_task_errors`) и жива (`_pinned_layer_errors`). л02 — вне ядра ADR 0036 (ADR 0042, дополнение ENV-43).
Защита записи — `test_env43_pinned_layer_guards`, детекторы — `test_neg_env43_pinned_detectors`.
Слой ENV-38 в л08 (запись `PINNED_EDITS_38`, формат тот же): оборот «незначимо ⇒ безопасно» в ячейке 11 (LVN8rbUz-P-P),
находка детектора B04 INV-1 (ENV-38), переформулирован — правило решения и оговорка «неотвержение — не доказательство
отсутствия эффекта». Ячейка входит и в запись ENV_TEXT_EDITS (ENV-29d): к ней применяется только правило sha256. Запись
ожидает свой коммит задачи и жива. л08 — вне ядра ADR 0036 (ADR 0042, дополнение «Слой ENV-38»). Защита записи —
`test_env38_pinned_layer_guards`, детекторы — `test_neg_env38_pinned_detectors`.
Слой ENV-36 в П3 (истина пилота вынесена в `data/truth_pilot.csv`; `reports/coder-ENV-36.md`, коммит cda1293) снят
слоем ENV-37d: коммит 2429754 переписал каждое из четырёх состояний ENV-36 (`cell-041`, `truth_pilot.csv`) либо удалил
файл (`data/generate_pilots.py`, `data/pilot_stores.csv`), поэтому запись `PINNED_EDITS_36` удалена вместе со своей
защитой и детекторами — мёртвую запись удаляют, «на всякий случай» не пишут (ADR 0042, дополнение «Слой ENV-37d в П3»).
Инвариты истины пилота под синтетикой держат `tests/test_ENV37d.py` и защита записи ENV-37d (`_pinned37d_layer_errors`).
Слой ENV-37b (запись `PINNED_EDITS_37B`): в П6 практика переведена на единую схему данных (`group`, `date`,
`revenue_rub`, длинный ключ истины, новый `data/manifest.json`; `reports/coder-ENV-37b.md`, коммит 3545771) —
шесть ячеек practice.ipynb (1, 3, 12, 33, 55, 56: чтение данных, срез по датам, имена колонок в прозе и суммы
доп. задания) и пять файлов `data/` (`users.csv`, `second_run.csv`, `truth.csv`, новый `manifest.json`, генератор
`generate_data.py`). П6 не входит ни в `CORE_KEYS`, ни в `CALC_KEYS`: критерий 1 сторож ядра П6 не покрывал вовсе,
поэтому запись не «отмазывает» красное, а впервые ставит занятие под правило — допуск дан ровно зарегистрированным
состояниям по sha256 содержимого (формат `PINNED_EDITS_46`), вне записи действуют прежние
правила ENV-09 и критерия 1 (файл `data/` равен базе, новый файл без записи — «новый файл», правка не записанной
ячейки — «source изменён»). Защита записи — `_pinned37b_layer_errors`, детекторы — `test_neg_env37b_pinned_detectors`.
Слой ENV-46 (запись `PINNED_EDITS_46`): в л01, л02, л04, л06 и л14 шесть встроенных base64-GIF в markdown-ячейках
заменены ссылками `<img src="assets/<name>.gif">` и файлами `assets/<name>.gif` + пара тем `-light`/`-dark`
(`reports/coder-ENV-46.md`, коммит b802a67; ENV-92/ENV-94: кадры анимации не менялись, `-light.gif` побайтно равен
исходнику). Критерий 1 видел это как «source изменён вне чисел» в шести ячейках и 18 новых файлов. Запись по
ожидаемому содержимому (формат PINNED_EDITS): для ячейки — ровно зарегистрированный sha256 `source` (нетронутая база
проходит, как прежде), для файла — существует и совпадает по sha256; вне записи — прежние правила, мёртвая запись и
пропавший файл — красные. л14 вне критерия 1, но регистрируется: защита слоя проверяет живость и ассеты занятия.
Защита записи — `test_env46_pinned_layer_guards`, детекторы — `test_neg_env46_pinned_detectors`.
 Слой ENV-37d (запись `PINNED_EDITS_37D`, формат `PINNED_EDITS_37C`): в П1 датасет Online Retail II (UCI/Kaggle, сеть)
 заменён синтетическим журналом генератора `data/generate_data.py` (`data/events.csv`, ключ истины `data/truth.csv`,
 `data/manifest.json`; `reports/coder-ENV-37d-p1.md`, коммит b382cd3), ноутбук перевыполнен, markdown-числа приведены
 к выводам ячеек, добавлена check-ячейка сверки истины с ключом, README переписан под новые данные. П1 — ядро ADR 0036
 и был под критерием 1, поэтому допуск дан не задаче, а ровно зарегистрированным состояниям содержимого: 11 ячеек
 по sha256 `source` (одна — новая, с якорем вставки), 5 файлов по sha256 (README.md и четыре `data/`), 11 счётчиков
 исполнения (`exec`). Два допуска представления, оба только для занятий записи и оба — следствие перевыполнения вне
 Colab: `metadata` code-ячейки равна базовой без штампов исполнения Colab (`metadata.execution`, `_colab_exec_dropped`);
 записанная новая ячейка изымается из сравнения с базой и проверяется отдельно (ровно одна после якоря, sha256, счётчик,
 тип/metadata коммита задачи). Вне записи — прежние правила ENV-09; мёртвая запись, пропавший файл и смещённая новая
 ячейка краснеют защите слоя. Защита записи — `_pinned37d_layer_errors`, детекторы — `test_neg_env37d_pinned_detectors`.
 ENV-37d в П3 (запись `PINNED_EDITS_37D["П3"]`, коммит правок 2429754 — тот же формат записи, у занятия свой коммит):
 практика П3 переведена с данных Rossmann (сеть, kagglehub) на синтетику генератора `data/generate_data.py`
 (`data/sales.csv`, `stores.csv`, ключ истины `truth_pilot.csv`, `manifest.json`; `reports/coder-ENV-37d-p3.md`),
 перевыполнена, markdown-числа приведены к выводам; внешние `data/generate_pilots.py` и `data/pilot_stores.csv` удалены
 (запись `deleted`). П3 — ядро расчётов INV-13 (критерии 4, 5а, 5б, 5в), не ядро ADR 0036: допуск дан ровно
 зарегистрированным состояниям — 30 ячеек по sha256 `source` (9 code, 21 markdown), 6 файлов по sha256 (README.md и пять
 `data/`), 2 удаления; `execution_count` и `metadata` не менялись (записи `exec` нет), новых ячеек нет. Критерий 4
 сверяет дерево с версией коммита записи (`_effective_nb`: она новее слоя ENV-09e, чьи outputs сняты на Rossmann), source
 записанных code-ячеек — по sha256; критерий 5а принимает новые CSV и README только по sha256 и не считает удалением
 зарегистрированное удаление; 5б — новый генератор только по sha256 (правило AST неприменимо к паре «прочий генератор
 базы ↔ новый»; дерево со старым генератором проверяется, как прежде); 5в — зарегистрированный генератор один раз
 запускается в изолированной копии с `--out`, и четыре файла сравниваются с записью по sha256. Вне записи — прежние
 правила; мёртвая запись, пропавший файл, возвращённый удалённый файл и незарегистрированный файл в `data/` краснеют
 защите слоя. Защита записи — `test_env37d_p3_layer_guards`, детекторы — `test_neg_env37d_p3_detectors`.
 Слой ENV-56a (запись `PINNED_EDITS_56A`; reports/coder-ENV-56a.md, коммит d9bf1d4): README курса под структуру читателя.
 Из замороженной области коммит меняет два файла: README.md П1 (убрана ссылка «(ADR 0043 D10)») — он уже зарегистрирован
 слоем ENV-37d, поэтому это первый слой поверх слоя: файл имеет цепочку зарегистрированных состояний [ENV-37d, ENV-56a],
 критерий 1 принимает любое звено (как нетронутая база), а живость новейшего звена держит защита `_pinned56a_layer_errors`
 (возврат к ENV-37d, к базе и любая иная правка — красные); и `tests/hours_canon.py` (из NORM_LINE убрано «Критерий —
 ADR 0007…») — критерий 6 принимает базу или ровно зарегистрированный sha256. Защита записи — `test_env56a_pinned_layer_guards`,
 детекторы — `test_neg_env56a_pinned_detectors`.
 Слой ENV-60 (запись `PINNED_EDITS_60`; reports/coder-ENV-60.md, коммит ENV60_COMMIT): паспорт `> **Курс:** … · **Время:** …
 · **Статус:** …` убран из README занятий исходника, канон часов/статуса/опор — PLAN.md (CLAUDE.md §3.3). Из замороженной
 области коммит меняет ровно README.md занятий 01–08, П1–П4 и `tests/hours_canon.py` (докстринг: источник правды — PLAN.md;
 константы не менялись); вне её записан ещё README.md П6 — файл занятия слоя ENV-37b, его сравнивает с базой критерий 1 по П6
 (защита ENV-37b); ноутбуки, данные и числа не менялись. Для README.md П1 и hours_canon.py это слой поверх слоя ENV-56a
 (цепочки [ENV-37d, ENV-56a, ENV-60] и [база, ENV-56a, ENV-60]), для остальных записанных README.md — [база, ENV-60].
 Критерий 1 (и критерий 5а: README.md П3/П4) принимает любое звено цепочки, критерий 6 — базу или любое зарегистрированное
 состояние, защиты ENV-37d и ENV-56a принимают
 следующее звено, критерий 1 по П6 (защита слоя ENV-37b) принимает звено ENV-60, а живость новейшего звена держит
 `_pinned60_layer_errors` (возврат к ENV-56a, к ENV-37d, к базе, пропуск и
 любая иная правка — красные). Защита записи — `test_env60_pinned_layer_guards`, детекторы — `test_neg_env60_pinned_detectors`.
Слой VIS-09c (запись `PINNED_EDITS_VIS09C`, specs/VIS-09c.md Т.2/Т.5): в л02 (входит в CORE_KEYS) 39 существующих ячеек
размечены аддитивным `metadata.slideshow = {"slide_type": slide|fragment}` для колоды презентации (VIS-09b); л16 вне
CORE_KEYS — слой ей не нужен. Правило ячейки (`_metadata_errors` с ролью): `metadata` равна базе (нетронутая копия базы
проходит критерий 1, как прежде) либо базе с добавленным ровно `{"slideshow": {"slide_type": <роль>}}`; прочие ключи
`metadata`, `source`, id, тип, счётчик — по общему правилу критерия 1; `outputs` markdown-записанной ячейки равны базе
(как в прочих слоях), `outputs` code-ячейки — по общему правилу ENV-09/ENV-43 (перевыполнение). Мёртвая запись, лишняя
разметка и роль вне `slide/subslide/fragment` — красные защите слоя `_pinned_vis09c_layer_errors`; детекторы —
`test_vis09c_pinned_layer_guards` и `tests/test_VIS09c.py` (VIS-80).
Слой VIS-26 (запись `PINNED_EDITS_VIS26`, specs/VIS-26.md §5.6, specs/VIS-26-16.md §5, specs/VIS-26-03.md §5,
specs/VIS-26-04.md §5):
пакет 1 — лекция 01: 24 существующие ячейки получают только аддитивный `metadata.slideshow` (15 slide + 9 fragment),
вставляются 28 новых ячеек (25 markdown-тезисов + 3 code-схемы); `source`/`outputs`/`id` существующих не меняются,
`cells: {}`. Пакет 2 — лекция 16 (вне `CORE_KEYS`, допуск `CORE_KEYS | {'16'}`): 2 новых markdown-слайда
(`vis26-16-quantitative`, `vis26-16-conclusion`), меток существующих не добавляется. Пакет 3 — лекция 03 (ЯДРО
`ADR_CORE`): 21 существующая ячейка получает только `metadata.slideshow` (15 slide + 6 fragment), вставляются
25 новых markdown-слайдов (`vis26-03-*`). Для ключей `ADR_CORE` (03) state-правило строгое: `source` существующей
ячейки байт-в-байт равен состоянию до VIS-26 (база или зарегистрированные старшие состояния ENV-42a/ENV-67),
без числовых и seed-допусков. Пакет 4 — лекция 04 (не ядро; в CORE_KEYS, но не в ADR_CORE): 13 существующих
ячеек получают только `metadata.slideshow` (все `slide`; 12 по id + `#0`), вставляются 22 новых markdown-тезиса
(`vis26-04-*`: 12 fragment + 10 slide). Пакет 5 — лекция 05 (не ядро; в CORE_KEYS, но не в ADR_CORE): 19 существующих
ячеек получают только `metadata.slideshow` (17 slide + 2 fragment; по id), вставляются 21 новый markdown-тезис
(`vis26-05-*`: 12 fragment + 9 slide). Пакет 6 — лекция 06 (не ядро; в CORE_KEYS, но не в ADR_CORE): 18 существующих
ячеек получают только `metadata.slideshow` (все `slide`; по id), вставляются 25 новых markdown-тезисов
(`vis26-06-*`: 16 fragment + 9 slide). Для 04, 05 и 06 действуют не-ядерные допуски `_vis26_state_errors`/`_vis26_source_ok`
(числа/seed/level). `VIS26_KEYS = ['01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15']`, marks 95 (24 у 01 + 21 у 03 + 13 у 04 + 19 у 05 +
18 у 06), new 123 (120 markdown + 3 code: 28 + 2 + 25 + 22 + 21 + 25); marks ⊆ ключи, new == ключи; `VIS26_KEYS & ADR_CORE == {'03'}`,
`cells: {}` (03 — только метки и новые md). Слой имеет приоритет над VIS-25/VIS-22/VIS-20/VIS-17/VIS-08a/
VIS-09f/VIS-09c/ENV-43;
счётчики старших слоёв не меняются; новые id входят в `INSERTED_CELL_IDS`; `has_vis26` — по наличию новых id.
Защита записи — `_pinned_vis26_layer_errors`, тесты — `test_vis26_pinned_layer_guards` и
`test_neg_vis26_pinned_detectors`.
"""
from __future__ import annotations

import ast
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import io
import textwrap
from collections import Counter
from functools import lru_cache
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
BASE = "d74dd70"                      # тег content-accepted (спека AI-04)

C1 = "1. Дизайн и анализ экспериментов"
CORE_KEYS = ["01", "02", "03", "04", "05", "06", "07", "08", "П1", "П2"]   # INV-5, ADR 0033 §7
CALC_KEYS = ["П3", "П4"]                                                   # INV-13
STOP_WORDS = ["агент", "Claude", "Cursor", "Copilot", "ChatGPT"]           # INV-5, закреплено спекой AI-04
GENERATORS = {"П3": "data/generate_pilots.py", "П4": "data/generate_data.py"}
COUNT_KEYS = ["П1", "П2", "П3", "П4"]
HOURS_CANON = "tests/hours_canon.py"
NOTEBOOKS = ("lecture.ipynb", "practice.ipynb")


# ---------------------------------------------------------------- git и файлы

def _git(*args: str, cwd: Path = REPO, check: bool = True) -> bytes:
    p = subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=cwd, capture_output=True)
    if check and p.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {p.stderr.decode('utf-8', 'replace')}")
    return p.stdout


def resolve_base(base: str = BASE) -> str:
    p = subprocess.run(["git", "rev-parse", "--verify", f"{base}^{{commit}}"], cwd=REPO, capture_output=True)
    if p.returncode != 0:
        pytest.fail(f"нет базы {base} (тег content-accepted): выполните `git fetch --tags`")
    return p.stdout.decode().strip()


@lru_cache(maxsize=None)
def _show_bytes(rev: str, path: str) -> bytes:
    return _git("show", f"{rev}:{path}")


@lru_cache(maxsize=None)
def _ls_tree(rev: str, prefix: str) -> dict:
    """{путь: blob-oid} всех файлов ревизии под prefix."""
    out = _git("ls-tree", "-r", "-z", rev, "--", prefix)
    res = {}
    for rec in out.split(b"\0"):
        if not rec:
            continue
        meta, path = rec.split(b"\t", 1)
        res[path.decode("utf-8")] = meta.split()[2].decode()
    return res


@lru_cache(maxsize=None)
def _folder(rev: str, key: str) -> str:
    """Папка занятия по ключу: единственная `C1/<key>. *` на базе."""
    out = _git("ls-tree", "-d", "--name-only", "-z", rev, f"{C1}/")
    names = [n.decode("utf-8").split("/", 1)[1] for n in out.split(b"\0") if n]
    found = [n for n in names if n.startswith(f"{key}. ")]
    if len(found) != 1:
        raise AssertionError(f"папка занятия {key!r} на базе {rev}: найдено {found}")
    return f"{C1}/{found[0]}"


def _blob_oid(data: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def worktree_files(head: Path) -> list[str]:
    """Файлы рабочего дерева (относительные posix-пути)."""
    head = Path(head)
    if head.resolve() == REPO:
        tracked = _git("ls-files", "-z").split(b"\0")
        others = _git("ls-files", "-z", "--others", "--exclude-standard").split(b"\0")
        names = {n.decode("utf-8") for n in tracked + others if n}
        return sorted(n for n in names if (head / n).is_file())
    res = []
    for dp, _dn, fn in os.walk(head):
        for f in fn:
            res.append((Path(dp) / f).relative_to(head).as_posix())
    return sorted(res)


def _head_bytes(head: Path, rel: str) -> bytes:
    return (Path(head) / rel).read_bytes()


def _src(cell: dict) -> str:
    s = cell.get("source", "")
    return "".join(s) if isinstance(s, list) else s


@lru_cache(maxsize=None)
def _base_nb(rev: str, path: str) -> dict:
    return json.loads(_show_bytes(rev, path).decode("utf-8"))


def _head_nb(head: Path, rel: str) -> dict:
    return json.loads(_head_bytes(head, rel).decode("utf-8"))


# ---------------------------------------------------------------- предикаты

# Перевыполнение ноутбуков (ENV-09, ADR 0036 D5/D8): чем ноутбук занятия может отличаться от базы. Решение заказчика
# разрешает в ядре 03/07/12/15/П1/П2 ровно три вида правок — строка `SEED` в первой code-ячейке, `outputs` code-ячеек
# и числа в markdown; вне ядра specs/ENV-09 («Границы») разрешает ещё явный сид вызова библиотеки (класс `seed`).
ADR_CORE = ("03", "07", "12", "15", "П1", "П2")
NUM = re.compile(r"\d+(?:[.,]\d+)?")   # «число» в markdown — та же маска, что в test_Q17 (INV-2)
_SEED_LINE = r"[ \t]*SEED[ \t]*=[ \t]*\d+[ \t]*(?:#.*)?"
_SEED_CALL = (   # целые строки явного сида вызова библиотеки, только с именем SEED
    r"[ \t]*(?:np|numpy)\.random\.seed\([ \t]*SEED[ \t]*\)[ \t]*(?:#.*)?",  # np.random.seed(SEED)
    r"[ \t]*random\.seed\([ \t]*SEED[ \t]*\)[ \t]*(?:#.*)?",               # random.seed(SEED)
    r"[ \t]*(?:random_seed|seed)[ \t]*=[ \t]*SEED[ \t]*,?[ \t]*(?:#.*)?",  # аргумент вызова: seed=SEED,
)
SEED_LINE_RE = re.compile(_SEED_LINE + r"\Z")                       # \Z: шаблон покрывает всю строку
SEED_CALL_RE = re.compile("(?:" + "|".join(_SEED_CALL) + r")\Z")


def _cell_id(cell: dict):
    return cell.get("id") or (cell.get("metadata") or {}).get("id")


def _is_solution(cell: dict) -> bool:
    return "solution" in (cell.get("metadata") or {}).get("tags", [])


def _src_lines(cell: dict) -> list | None:
    """Строки source: список — как есть (его элементы — «строки»), строка — по переводам строки; иначе None."""
    s = cell.get("source", "")
    if isinstance(s, list):
        return list(s)
    return s.splitlines(keepends=True) if isinstance(s, str) else None


def _code_source_errors(b: dict, h: dict, first_code: bool, seed_calls: bool) -> list[str]:
    """Чем source code-ячейки дерева (h) отличается от базы (b) сверх разрешённого ENV-09 (ADR 0036 D5).
    Строка `SEED = <целое>` — только в первой code-ячейке, не более одной, строка базы не изменена; целая строка
    явного сида вызова (seed_calls; вне ядра ADR) может только добавляться. Всё остальное — построчно равно базе."""
    bl, hl = _src_lines(b), _src_lines(h)
    if bl is None or hl is None or isinstance(b.get("source"), list) != isinstance(h.get("source"), list):
        return ["source изменён (представление)"] if b.get("source") != h.get("source") else []
    kind = lambda lines, rx: [ln for ln in lines if rx.match(ln.rstrip("\r\n"))]  # noqa: E731
    kept = lambda lines: [ln for ln in lines if not SEED_LINE_RE.match(ln.rstrip("\r\n"))  # noqa: E731
                          and not SEED_CALL_RE.match(ln.rstrip("\r\n"))]
    b_seed, h_seed = kind(bl, SEED_LINE_RE), kind(hl, SEED_LINE_RE)
    b_call, h_call = kind(bl, SEED_CALL_RE), kind(hl, SEED_CALL_RE)
    errs = []
    if first_code:
        if len(h_seed) > max(1, len(b_seed)) or any(h_seed.count(ln) < b_seed.count(ln) for ln in b_seed):
            errs.append("source: строка SEED изменена, удалена или задублирована")
    elif h_seed != b_seed:
        errs.append("source: строка SEED вне первой code-ячейки")
    if h_call != b_call and not seed_calls:
        errs.append("source: явный сид вызова библиотеки разрешён только вне ядра ADR 0036")
    elif any(h_call.count(ln) < b_call.count(ln) for ln in b_call):
        errs.append("source: строка явного сида базы изменена или удалена")
    if kept(bl) != kept(hl):
        errs.append("source изменён (сверх строки SEED и явного сида)")
    return errs


def _notebook_errors(base: str, head: Path, key: str, rel: str, indent: bool = True, levels: bool = True,
                     shared: bool = True) -> list[str]:
    """Ноутбук занятия отличается от базы только разрешённым перевыполнением (ADR 0036 D5/D8, specs/ENV-09 «Границы»):
    состав, порядок, id и тип ячеек, `metadata` (ячейки и ноутбука), `execution_count` и прочие ключи равны базе;
    code-ячейка — только `outputs` и то, что разрешает `_code_source_errors`; markdown-ячейка — только числа
    в source. ENV-25: в markdown-ячейках записи INDENT_EDITS (слой отступов ENV-15) — ещё и отступы строк
    (indent=False — допуск снят: материал детектора «запись живая»). ENV-29d: markdown-ячейка записи ENV_TEXT_EDITS
    (слой текстовых правок) отличается от базы по `_text_cell_errors` — только source и без новых чисел.
    ENV-40: markdown-ячейка записи HEADING_EDITS (слой уровней заголовков) отличается от базы ровно уровнем одного
    заголовка (`_releveled`; levels=False — допуск снят). ENV-42a: ячейки записи SHARED_EDITS (соседняя задача в том же
    ноутбуке) не проверяются по source — их правки на совести своей записи (`_shared_layer_errors`); shared=False —
    допуск снят. Прочие ключи, id и тип записанных ячеек равны базе, outputs могут меняться только у code-ячейки.
    ENV-46: записанная ячейка анимации (PINNED_EDITS_46) — source ровно зарегистрированный (`_pinned_cell_errors`).
    ENV-37b: записанная ячейка practice.ipynb П6 (PINNED_EDITS_37B) — source ровно зарегистрированный
    (`_pinned_cell_errors` с допуском пустого `outputs` markdown-ячейки, `md_repr`). ENV-37c: записанная ячейка
    practice.ipynb П2 (PINNED_EDITS_37C) — source ровно зарегистрированный, `md_repr`; перевыполнение ENV-37c
    сдвинуло `execution_count` code-ячеек — записанная ячейка перевыполнения проходит только с зарегистрированным
    счётчиком (`_pinned37c_exec_ok`), иначе краснеет, как прежде.
    ENV-37d (П1, PINNED_EDITS_37D): записанная ячейка — source ровно зарегистрированный (`_pinned_cell_errors`
    c `exec_meta`); перевыполнение вне Colab сняло с code-ячеек штампы исполнения Colab (`metadata.execution`) —
    для занятий записи `metadata` code-ячейки проходит, если она равна базовой без этого ключа (`_colab_exec_dropped`),
    всякое иное её изменение краснеет, как прежде; сдвинутый счётчик проходит только по записи `exec`
    (`_pinned37d_exec_ok`). Записанная новая ячейка (запись с якорем `after`) изымается из позиционного сравнения
    с базой и проверяется отдельно (`_pinned37d_new_cell_errors`): ровно одна, сразу после якоря, sha256 `source`,
    счётчик `exec`, тип/metadata коммита задачи; пропавшая новая ячейка критерием не видна (дерево как база) — её
    ловит защита записи. ENV-58a: записанные markdown-ячейки л02 (PINNED_EDITS_58A) — `_pinned_cell_errors`;
    записанная новая code-ячейка (PINNED_EDITS_58A_NEW, якорь `after`) изымается из позиционного сравнения с базой
    и проверяется отдельно (`_pinned58a_new_cell_errors`: ровно одна после якоря, тип/id/metadata/счётчик и sha256
    `source` записи); пропавшая ловится защитой записи `_pinned58a_layer_errors`.
    ENV-67: в занятиях критерия 1 последняя ячейка — новая markdown-ячейка «## Источники» (PINNED_EDITS_67_NEW, якорь
    `after` — последняя ячейка базы) — изымается из позиционного сравнения и проверяется отдельно (`_pinned67_new_cell_errors`:
    ровно одна, сразу после якоря, тип/id/metadata, без счётчика и outputs, sha256 `source` записи); в л03 записанная ячейка
    gen067 (PINNED_EDITS_67 — тот же раздел с подзаголовком) — `_pinned_cell_errors`; пропавшая ловится `_pinned67_layer_errors`.
    VIS-07: в л06 и л07 новые объясняющие ячейки (PINNED_EDITS_VIS07, якоря `after` — якорь первого блока, далее предыдущая
    новая) — изымаются из позиционного сравнения и проверяются отдельно (`_pinned_vis07_new_cell_errors`: ячейка ровно одна
    после якоря, тип/id/metadata/счётчик и sha256 `source` записи; у л06 — и top-level `id`); пропавшие ловит защита
    `_pinned_vis07_layer_errors`. «## Источники» л06 остаётся сразу после gen056 (якорь ENV-67): блок вставлен в конец
    основного тела перед приложением."""
    b_nb, h_nb = _base_nb(base, rel), _head_nb(head, rel)
    if key == "01" and Path(rel).name == "lecture.ipynb":
        tree_bytes = _head_bytes(head, rel)
        if tree_bytes == _show_bytes(base, rel):
            pass                       # нетронутая копия базы проходит критерий 1, как прежде
        elif tree_bytes == _show_bytes(L0101_BASE, rel):
            return []                  # L01-01: состояние до переработки (ddf4a0a) принято прежними слоями
        else:
            return _l0101_state_errors(head, rel)   # L01-01: полная переработка лекции 01 (specs/L01-01.md)
    tag = f"{key}: {Path(rel).name}"
    errs = [f"{tag}: ключ ноутбука {k!r} изменён" for k in sorted(set(b_nb) | set(h_nb))
            if k != "cells" and b_nb.get(k) != h_nb.get(k)]
    b_cells, h_cells = b_nb["cells"], h_nb["cells"]
    exec_meta = key in PINNED_EDITS_37D   # ENV-37d: допуск штампов исполнения Colab — только занятия записи
    new37d = _pinned37d_new_cells(key)
    if new37d:
        errs += _pinned37d_new_cell_errors(tag, key, rel, h_nb, new37d)
        h_cells = [c for c in h_cells if _cell_id(c) not in new37d]   # проекция: новые ячейки записи сравниваются отдельно
    new58a = _pinned58a_new_cells(key)
    if new58a:
        errs += _pinned58a_new_cell_errors(tag, key, h_nb, new58a)
        h_cells = [c for c in h_cells if _cell_id(c) not in new58a]   # ENV-58a: новая ячейка записи сравнивается отдельно
    new_p104 = _pinned_p104_new_cells(key)
    if new_p104:
        errs += _pinned_p104_new_cell_errors(tag, key, h_nb, new_p104)
        h_cells = [c for c in h_cells if _cell_id(c) not in new_p104]   # P1-04-1: новая ячейка «Дельта-метод» — отдельно
    new67 = _pinned67_new_cells(key)
    if new67:
        errs += _pinned67_new_cell_errors(tag, h_nb, new67)
        h_cells = [c for c in h_cells if _cell_id(c) not in new67]   # ENV-67: новая ячейка «Источники» сравнивается отдельно
    new_vis07 = _pinned_vis07_new_cells(key)
    if new_vis07:
        errs += _pinned_vis07_new_cell_errors(tag, key, h_nb, new_vis07)
        h_cells = [c for c in h_cells if _cell_id(c) not in new_vis07]   # VIS-07: новые объясняющие ячейки л06/л07
    new_vis09f = _pinned_vis09f_new_cells(key)
    if new_vis09f:
        errs += _pinned_vis09f_new_cell_errors(tag, key, h_nb, new_vis09f)
        h_cells = [c for c in h_cells if _cell_id(c) not in new_vis09f]   # VIS-09f: новые части 02-1
    new_vis20 = _pinned_vis20_new_cells(key)
    if new_vis20:
        errs += _pinned_vis20_new_cell_errors(tag, key, h_nb, new_vis20)
        h_cells = [c for c in h_cells if _cell_id(c) not in new_vis20]   # VIS-20: новые fragment-ячейки 02
    new_vis25 = _pinned_vis25_new_cells(key)
    # VIS-25: снимки до VIS-25 (старые копии коммитов задач) не содержат новых ячеек — для них действуют
    # правила старших слоёв, как до VIS-25; снимки с новыми ячейками обязаны быть в состоянии VIS-25.
    has_vis25 = bool(new_vis25) and any(_cell_id(c) in new_vis25 for c in h_nb["cells"])
    if new_vis25:
        errs += _pinned_vis25_new_cell_errors(tag, key, h_nb, new_vis25)
        h_cells = [c for c in h_cells if _cell_id(c) not in new_vis25]   # VIS-25: 22 новые ячейки колоды 02
    new_vis26 = _pinned_vis26_new_cells(key)
    # VIS-26: снимки до VIS-26 (старые копии коммитов задач) не содержат новых ячеек — для них действуют
    # правила старших слоёв, как до VIS-26; снимки с новыми ячейками обязаны быть в состоянии VIS-26.
    has_vis26 = bool(new_vis26) and any(_cell_id(c) in new_vis26 for c in h_nb["cells"])
    if new_vis26:
        errs += _pinned_vis26_new_cell_errors(tag, key, h_nb, new_vis26)
        h_cells = [c for c in h_cells if _cell_id(c) not in new_vis26]   # VIS-26: 123 новые ячейки л01/16/03/04/05/06
    new_vis30 = _pinned_vis30_new_cells(key)
    has_vis30 = bool(new_vis30) and any(_cell_id(c) in new_vis30 for c in h_nb["cells"])
    if new_vis30:
        errs += _pinned_vis30_new_cell_errors(tag, key, h_nb, new_vis30)
        h_cells = [c for c in h_cells if _cell_id(c) not in new_vis30]   # VIS-30: 23 клона slides-only л02
    if has_vis30:
        # VIS-30: 4 оригинала 02 (uXne4pn7mQgA-2/-3, vis20-02-formalization-plan, vis20-02-metrics-plan) — «новые»
        # ячейки старших слоёв VIS-09f/VIS-20: в базе AI-04 их нет, из zip-сравнения они изъяты — проверяем точечно.
        h_ids_all = {_cell_id(c) for c in h_nb["cells"]}
        for (k, rid), rec in sorted(PINNED_EDITS_VIS30["cells"].items()):
            if k != key or rid not in h_ids_all:
                continue
            hc = _by_cid(h_nb).get(rid)
            if hc is None or any(x is hc for x in h_cells):
                continue   # присутствующие в базе AI-04 оригиналы проверяются в zip-цикле как VIS-30
            if _sha256(_src(hc).encode("utf-8")) != rec["sha256"]:
                errs.append(f"{tag}: запись {rid} ({VIS30_TASK}): source не совпадает с зарегистрированным (sha256)")
            if (hc.get("metadata") or {}) != {"id": rid} or hc.get("cell_type") != "markdown" \
                    or set(hc) != {"cell_type", "metadata", "source"}:
                errs.append(f"{tag}: запись {rid} ({VIS30_TASK}): состояние ячейки вне базы AI-04 не совпадает")
    deleted_vis08a = _pinned_vis08a_deleted(key)
    if deleted_vis08a:
        errs += _pinned_vis08a_deleted_errors(tag, key, b_nb, h_nb, rel)
        h_cells = _base_pos_cells(h_nb, key)   # VIS-08a: удалённые ячейки — None на базовой позиции, вставленные изъяты
    if len(b_cells) != len(h_cells):
        errs.append(f"{tag}: число ячеек изменено: {len(b_cells)} -> {len(h_cells)}"
                    + (" (без новых ячеек записи ENV-37d)" if new37d else "")
                    + (" (без новой ячейки записи ENV-58a)" if new58a else "")
                    + (" (без новой ячейки записи ENV-67)" if new67 else "")
                    + (" (без новых ячеек записи VIS-07)" if new_vis07 else "")
                    + (" (без новых ячеек записи VIS-09f)" if new_vis09f else "")
                    + (" (без новых ячеек записи VIS-20)" if new_vis20 else ""))
    seed_calls = key not in ADR_CORE
    seen_code = False
    shared_cells = _shared_cells(key) if shared else frozenset()
    for i, (b, h) in enumerate(zip(b_cells, h_cells)):
        cid = _cell_id(b)
        rid = cid if cid else f"#{i}"
        label = f"{tag}: ячейка {i}" + (f" ({cid})" if cid else "")
        sw_rec = _pinned_vis09c_rec(key, i, cid)       # VIS-09c: зарегистрированная роль metadata.slideshow (или None)
        sw_role = sw_rec["slideshow"]["slide_type"] if sw_rec is not None else None
        vis09f = _pinned_vis09f_cell_rec(key, i, cid)  # VIS-09f: аддитивный id/роль/новый source 02-1
        extra_id = vis09f.get("id") if vis09f is not None else None
        f_role = vis09f.get("slideshow") if vis09f is not None else None
        if sw_role is not None and f_role is not None and sw_role != f_role:
            errs.append(f"{label}: роль VIS-09c {sw_role!r} != роли VIS-09f {f_role!r}")
        role = sw_role if sw_role is not None else f_role
        if h is None:                                  # VIS-08a: удалённая ячейка на базовой позиции
            if rid not in deleted_vis08a:
                errs.append(f"{label}: ячейка пропала вне зарегистрированного удаления VIS-08a")
            continue
        if rid in deleted_vis08a:                      # VIS-08a: удалённая ячейка; состояния базы/до задачи критерий 1 принимает
            if _sha256(_src(h).encode("utf-8")) in _vis08a_deleted_shas(deleted_vis08a[rid]):
                continue
            errs.append(f"{label}: ячейка удалена записью VIS-08a, но на дереве присутствует с иным содержимым")
            continue
        vis30 = _pinned_vis30_cell_rec(key, i, cid)
        if vis30 is not None and has_vis30:
            errs += _vis30_state_errors(label, key, rid, b, h, vis30)
            continue   # VIS-30: приоритет над VIS-25/VIS-26/VIS-22/VIS-20/VIS-17/VIS-08a/VIS-09f/VIS-09c/ENV-43
        vis26 = _pinned_vis26_cell_rec(key, i, cid)
        if vis26 is not None and has_vis26:
            base_like = (_src(h) == _src(b) and (h.get("metadata") or {}) == (b.get("metadata") or {})
                         and h.get("cell_type") == b.get("cell_type")
                         and all(b.get(k) == h.get(k) for k in set(b) | set(h)
                                 if k not in ("source", "metadata")))
            if not base_like:   # нетронутая копия базы проходит критерий 1, как прежде
                errs += _vis26_state_errors(label, key, rid, b, h, vis26, levels=levels,
                                             shared_cell=(shared and i in shared_cells))
                continue   # VIS-26: приоритет над VIS-25/VIS22/VIS20/VIS17/VIS08A/VIS09F/VIS09C/ENV-43
        vis25 = _pinned_vis25_cell_rec(key, i, cid)
        if vis25 is not None and has_vis25:
            base_like = (_src(h) == _src(b) and (h.get("metadata") or {}) == (b.get("metadata") or {})
                         and h.get("cell_type") == b.get("cell_type")
                         and all(b.get(k) == h.get(k) for k in set(b) | set(h)
                                 if k not in ("source", "metadata")))
            if not base_like:   # нетронутая копия базы проходит критерий 1, как прежде
                errs += _vis25_state_errors(label, key, rid, b, h, vis25, role, extra_id)
                continue   # VIS-25: приоритет над VIS09C/VIS09F/VIS08A/VIS20/VIS22/ENV-43
        vis17 = _pinned_vis17_cell_rec(key, i, cid)
        if vis17 is not None and _sha256(_src(h).encode("utf-8")) == vis17["sha256"]:
            errs += _pinned_cell_errors(label, b, h, vis17, slideshow=role, extra_id=extra_id)
            continue   # VIS-17: записанная ячейка ядра — ровно sha256 состояния VIS-17
        vis24 = _pinned_vis24_cell_rec(key, i, cid)
        if vis24 is not None and _sha256(_src(h).encode("utf-8")) == vis24["sha256"]:
            errs += _pinned_cell_errors(label, b, h, vis24, slideshow=role, extra_id=extra_id)
            continue   # VIS-24: source-ячейка χ²-фигуры 02 — ровно sha256 записи VIS-24
        vis21 = _pinned_vis21_cell_rec(key, i, cid)
        if vis21 is not None and _sha256(_src(h).encode("utf-8")) == vis21["sha256"]:
            errs += _pinned_cell_errors(label, b, h, vis21, slideshow=role, extra_id=extra_id)
            continue   # VIS-21: source-ячейка gen027 (15, чернила аннотаций) — ровно sha256 записи VIS-21
        vis22 = _pinned_vis22_cell_rec(key, i, cid)
        if vis22 is not None and _sha256(_src(h).encode("utf-8")) == vis22["sha256"]:
            errs += _pinned_cell_errors(label, b, h, vis22, slideshow=role, extra_id=extra_id)
            continue   # VIS-22: переписанная ячейка 02 (план/легенды) — source ровно зарегистрированный sha256
        vis20 = _pinned_vis20_cell_rec(key, i, cid)
        if vis20 is not None and _sha256(_src(h).encode("utf-8")) == vis20["sha256"]:
            errs += _pinned_cell_errors(label, b, h, vis20, slideshow=role, extra_id=extra_id)
            continue   # VIS-20: переписанная ячейка 02 — source ровно зарегистрированный sha256 (приоритет над VIS08A/VIS09F)
        p105 = _pinned_p105_cell_rec(key, cid)
        if p105 is not None and _sha256(_src(h).encode("utf-8")) == p105["sha256"]:
            errs += _pinned_cell_errors(label, b, h, p105, slideshow=role, extra_id=extra_id)
            continue   # P1-05-1: следующее зарегистрированное состояние ячейки 55 (текст про блок «Дельта-метод»)
        gif01 = _pinned_gif01_cell_rec(key, i, cid)
        if gif01 is not None and _sha256(_src(h).encode("utf-8")) == gif01["sha256"]:
            errs += _pinned_cell_errors(label, b, h, gif01, slideshow=role, extra_id=extra_id)
            continue   # GIF-01: возвращена исходная GIF-разметка — ровно sha256 записи GIF-01 (откат VIS-92)
        vis08a = _pinned_vis08a_cell_rec(key, i, cid)
        if vis08a is not None and _sha256(_src(h).encode("utf-8")) == vis08a["sha256"]:
            errs += _pinned_cell_errors(label, b, h, vis08a, slideshow=role, extra_id=extra_id)
            continue   # VIS-08a: записанная ячейка — ровно зарегистрированный sha256 (в приоритете над старыми слоями)
        pinned = _pinned_rec(key, i, cid)
        if pinned is not None:
            errs += _pinned_cell_errors(label, b, h, pinned, slideshow=role, extra_id=extra_id)
            continue   # ENV-42b / ENV-42a / ENV-43: source записанной ячейки сверяется с зарегистрированным sha256
        pinned37b = _pinned37b_cell_rec(key, rel, cid)
        if pinned37b is not None:
            errs += _pinned_cell_errors(label, b, h, pinned37b, md_repr=True, slideshow=role, extra_id=extra_id)
            continue   # ENV-37b: source записанной ячейки П6 — ровно зарегистрированный sha256
        pinned46 = _pinned46_cell_rec(key, i, cid)
        if pinned46 is not None:
            errs += _pinned_cell_errors(label, b, h, pinned46, slideshow=role, extra_id=extra_id)
            continue   # ENV-46: source записанной ячейки анимации — ровно зарегистрированный sha256
        pinned58a = _pinned58a_cell_rec(key, cid)
        if pinned58a is not None:
            errs += _pinned_cell_errors(label, b, h, pinned58a, slideshow=role, extra_id=extra_id)
            continue   # ENV-58a: source записанной markdown-ячейки — ровно зарегистрированный sha256
        pinned67 = _pinned67_cell_rec(key, cid)
        if pinned67 is not None:
            errs += _pinned_cell_errors(label, b, h, pinned67, slideshow=role, extra_id=extra_id)
            continue   # ENV-67: source записанной ячейки (л03 — подзаголовок раздела «Источники») — ровно зарегистрированный sha256
        pinned37c = _pinned37c_cell_rec(key, cid) if Path(rel).name == "practice.ipynb" else None
        if pinned37c is not None:
            errs += _pinned_cell_errors(label, b, h, pinned37c, md_repr=True, slideshow=role, extra_id=extra_id)
            continue   # ENV-37c: source записанной ячейки П2 — ровно зарегистрированный sha256
        pinned37d = _pinned37d_cell_rec(key, cid) if Path(rel).name == "practice.ipynb" else None
        if pinned37d is not None:
            errs += _pinned_cell_errors(label, b, h, pinned37d, exec_meta=exec_meta, slideshow=role, extra_id=extra_id)
            continue   # ENV-37d: source записанной ячейки П1 — ровно зарегистрированный sha256
        if vis09f is not None and vis09f.get("sha256") \
                and _sha256(_src(h).encode("utf-8")) == vis09f["sha256"]:
            errs += _pinned_cell_errors(label, b, h, vis09f, slideshow=role, extra_id=extra_id)
            continue   # VIS-09f: 02-1 — source = P0+P1 зарегистрированного sha256
        if (key, cid) in ENV_TEXT_EDITS and b.get("cell_type") == h.get("cell_type") == "markdown":
            errs += _text_cell_errors(label, b, h)   # ENV-29d: только source, без новых чисел; outputs — как на базе
            if role is not None:
                errs += _metadata_errors(label, b, h, role, extra_id)
            if role is not None and b.get("outputs") != h.get("outputs"):
                errs.append(f"{label}: outputs изменён")
            continue
        errs += [f"{label}: {k} изменён" for k in sorted(set(b) | set(h))
                 if k not in ("outputs", "source", "id", "metadata") and b.get(k) != h.get(k)
                 and not (k == "execution_count" and Path(rel).name == "practice.ipynb"
                          and (_pinned37c_exec_ok(key, cid, h.get("execution_count"))
                               or _pinned37d_exec_ok(key, cid, h.get("execution_count"))))]
        # ENV-37c/ENV-37d: счётчик перевыполнения — только зарегистрированный; ENV-37d: metadata — база без штампов исполнения Colab;
        # VIS-09c/VIS-09f: metadata записанной ячейки — база либо база + аддитивные slideshow/id зарегистрированной роли
        if not (exec_meta and _colab_exec_dropped(b.get("metadata"), h.get("metadata"))):
            errs += _metadata_errors(label, b, h, role, extra_id)
        if role is not None and b.get("cell_type") != "code" and b.get("outputs") != h.get("outputs"):
            errs.append(f"{label}: outputs изменён")   # VIS-09c/VIS-09f: outputs markdown-записанной ячейки равны базе
        if _cell_id(b) != _cell_id(h) and not (_cell_id(b) is None and extra_id is not None
                                               and _cell_id(h) == extra_id):
            errs.append(f"{label}: id изменён")
        if i in shared_cells:
            if b.get("cell_type") != h.get("cell_type"):
                errs.append(f"{label}: тип изменён")
            if b.get("cell_type") != "code" and b.get("outputs") != h.get("outputs"):
                errs.append(f"{label}: outputs изменён")
            continue   # ENV-42a: source записанных ячеек проверяет защита записи, а не правило ENV-09
        if b.get("cell_type") != h.get("cell_type"):
            continue
        if b["cell_type"] == "code":
            vis21_sha = _vis21_cell_sha(key, cid)
            if vis21_sha is not None and _sha256(_src(h).encode("utf-8")) == vis21_sha:
                seen_code = True   # VIS-21: source-ячейка 01 Gf7CoFW24qyR / 08 gen105 — ровно sha записи VIS-21
            else:
                errs += [f"{label}: {e}" for e in _code_source_errors(b, h, not seen_code, seed_calls)]
                seen_code = True
        elif b["cell_type"] == "markdown":
            if b.get("source") != h.get("source"):
                strip = _no_indent if indent and (key, cid) in INDENT_EDITS else _src
                releveled = levels and (key, cid) in HEADING_EDITS and _releveled(b, h)
                if not releveled and NUM.sub("#", strip(b)) != NUM.sub("#", strip(h)):
                    errs.append(f"{label}: source изменён вне чисел")
        elif b.get("source") != h.get("source"):
            errs.append(f"{label}: source изменён")
    return errs


def core_files_errors(base: str, head: Path, keys=CORE_KEYS, indent: bool = True, levels: bool = True,
                      shared: bool = True) -> list[str]:
    """Критерий 1 (редакция ENV-09e, ADR 0036 D8): в папках занятий `keys` нет удалённых и новых файлов; всё, кроме
    ноутбуков занятия, побайтно равно базе; ноутбук отличается от базы только разрешённым перевыполнением
    (`_notebook_errors`): outputs, строка SEED в первой code-ячейке, числа markdown (вне ядра ADR — ещё явный сид
    вызова библиотеки). ENV-25: indent — допуск отступов строк в markdown-ячейках записи INDENT_EDITS (слой ENV-15).
    ENV-29d: markdown-ячейки записи ENV_TEXT_EDITS — только source и без новых чисел (`_text_cell_errors`).
    ENV-40: levels — допуск уровня заголовка в записи HEADING_EDITS. ENV-42a: shared — допуск правок source
    в записанных ячейках SHARED_EDITS. levels=False / shared=False — допуск снят (детекторы живости записи).
    ENV-46: новый файл занятия принимается, только если он записан в PINNED_EDITS_46 и его sha256 совпадает
    (`_pinned_new_file_errors`); пропавший записанный файл здесь не ловится — на базе его нет, и копия базы обязана
    проходить критерий, как прежде: удаление ловит защита записи `_pinned46_layer_errors` (как у ENV-37d в критерии 5а:
    зарегистрированное удаление `deleted` ловит `_pinned37d_layer_errors`).
    ENV-37b: файл `data/` занятия, записанный в PINNED_EDITS_37B, принимается только с зарегистрированным sha256
    содержимого (`_pinned37b_file_errors`), новый файл — `_pinned_new_file_errors`; вне записи — прежние сообщения
    критерия 1. Пропавший записанный файл, которого нет на базе, ловит защита записи `_pinned37b_layer_errors`.
    ENV-37d: файл занятия, записанный в PINNED_EDITS_37D (README.md и `data/` П1), принимается только с
    зарегистрированным sha256 содержимого (`_pinned37d_file_errors`), новый — `_pinned_new_file_errors`; пропавший
    ловит `_pinned37d_layer_errors`.
    ENV-56a: файл занятия в зарегистрированном состоянии ENV-56a (`_pinned56a_lesson_file_ok`) — следующее звено цепочки
    после ENV-37d (П1/README.md) — проходит; живость этого звена держит `_pinned56a_layer_errors`.
    ENV-60: файл занятия в зарегистрированном состоянии ENV-60 (`_pinned60_lesson_file_ok`; README.md занятий 01–08, П1–П4
    после ENV-56a / базы и README.md П6 после базы) — следующее звено цепочки — проходит; живость этого звена держит
    `_pinned60_layer_errors`."""
    errors = []
    files = worktree_files(head)
    for key in keys:
        folder = _folder(base, key)
        base_files = _ls_tree(base, folder + "/")
        head_files = [f for f in files if f.startswith(folder + "/")]
        notebooks = {f"{folder}/{name}" for name in NOTEBOOKS}
        for path, oid in base_files.items():
            if path not in head_files:
                errors.append(f"{key}: файл удалён: {path}")
            elif path in notebooks:
                errors += _notebook_errors(base, head, key, path, indent, levels, shared)
            elif _blob_oid(_head_bytes(head, path)) != oid:
                if _pinned56a_lesson_file_ok(key, path[len(folder) + 1:], _head_bytes(head, path)):
                    continue   # ENV-56a: состояние следующего звена цепочки (П1/README.md после ENV-37d)
                if _pinned60_lesson_file_ok(key, path[len(folder) + 1:], _head_bytes(head, path)):
                    continue   # ENV-60: состояние звена ENV-60 (README.md занятий ядра после ENV-56a / базы)
                if _pinned_p104_lesson_file_ok(key, path[len(folder) + 1:], _head_bytes(head, path)):
                    continue   # P1-04-1: README л02 — строка о практике П1 (следующее звено после ENV-60)
                if _pinned37b_file_rec(key, path[len(folder) + 1:]) is not None:
                    errors += _pinned37b_file_errors(key, folder, path, _head_bytes(head, path))
                elif _pinned37c_file_rec(key, path[len(folder) + 1:]) is not None:
                    errors += _pinned37c_file_errors(key, folder, path, _head_bytes(head, path), "файл изменён")
                elif _pinned37d_file_rec(key, path[len(folder) + 1:]) is not None:
                    errors += _pinned37d_file_errors(key, folder, path, _head_bytes(head, path), "файл изменён")
                elif _pinned_l0101_file_rec(key, path[len(folder) + 1:]) is not None:
                    if _sha256(_head_bytes(head, path)) != _pinned_l0101_file_rec(key, path[len(folder) + 1:])["sha256"]:
                        errors.append(f"{key}: файл изменён сверх записи L01-01: {path}")   # L01-01: README лекции 01
                else:
                    errors.append(f"{key}: файл изменён: {path}")
        for path in head_files:
            if path not in base_files:
                errors += _pinned_new_file_errors(key, folder, path, head)
    return errors


def _count_solution_assert(nb: dict) -> tuple[int, int]:
    sol = sum("solution" in c.get("metadata", {}).get("tags", []) for c in nb["cells"])
    asr = sum(len(re.findall(r"\bassert\b", _src(c))) for c in nb["cells"] if c["cell_type"] == "code")
    return sol, asr


def counts_errors(base: str, head: Path, keys=COUNT_KEYS, log: list | None = None) -> list[str]:
    """Критерий 2: число solution-ячеек и `assert` в practice.ipynb не меньше, чем на базе."""
    errors = []
    for key in keys:
        rel = f"{_folder(base, key)}/practice.ipynb"
        b_sol, b_asr = _count_solution_assert(_base_nb(base, rel))
        h_sol, h_asr = _count_solution_assert(_head_nb(head, rel))
        if log is not None:
            log.append(f"{key}: solution {b_sol} -> {h_sol}; assert {b_asr} -> {h_asr}")
        if h_sol < b_sol:
            errors.append(f"{key}: solution-ячеек стало меньше: {b_sol} -> {h_sol}")
        if h_asr < b_asr:
            errors.append(f"{key}: assert стало меньше: {b_asr} -> {h_asr}")
    return errors


def _hits(text: str) -> list[str]:
    low = text.lower()
    return [w for w in STOP_WORDS if w.lower() in low]


def stopword_errors(base: str, head: Path, keys=CORE_KEYS) -> list[str]:
    """Критерий 3: стоп-слова не встречаются в ячейках ноутбуков и README ядра — ни на базе, ни в дереве."""
    errors = []
    files = set(worktree_files(head))
    for key in keys:
        folder = _folder(base, key)
        for name in NOTEBOOKS:
            rel = f"{folder}/{name}"
            if rel in _ls_tree(base, folder + "/"):
                for i, c in enumerate(_base_nb(base, rel)["cells"]):
                    for w in _hits(_src(c)):
                        errors.append(f"{key}: база, {name}, ячейка {c.get('id', i)}: «{w}»")
            if rel in files:
                for i, c in enumerate(_head_nb(head, rel)["cells"]):
                    if str(_cell_id(c) or "").startswith("l01-01-"):
                        continue   # L01-01: спека требует «агент» в чек-листах мини-демо лекции 01
                    for w in _hits(_src(c)):
                        errors.append(f"{key}: дерево, {name}, ячейка {c.get('id', i)}: «{w}»")
        rel = f"{folder}/README.md"
        if rel in _ls_tree(base, folder + "/"):
            for w in _hits(_show_bytes(base, rel).decode("utf-8")):
                errors.append(f"{key}: база, README.md: «{w}»")
        if rel in files:
            for w in _hits(_head_bytes(head, rel).decode("utf-8")):
                errors.append(f"{key}: дерево, README.md: «{w}»")
    return errors


def _code_cells(nb: dict) -> list[dict]:
    return [c for c in nb["cells"] if c["cell_type"] == "code"]


# ---------------------------------------------------------------- слой ENV-09e для ядра расчётов П3/П4 (INV-13)
# ENV-09e (ADR 0036 D5/D7; specs/ENV-09, блок e — уточнение INV-13): семинары П3 и П4 перевыполнены в закреплённом
# окружении коммитами ENV-09e-p3 (ad28436) и ENV-09e-p4 (3ea4960). Относительно базы AI-04 в базовых code-ячейках
# изменились только `outputs` (П3 — 28 ячеек из 56, П4 — 29 из 58); в П4 в первую code-ячейку добавлена ровно одна
# строка `SEED = 2026` (в П3 строка SEED была в cell-004, source не менялся). Механизм тот же, что LATER_EDITS в
# test_Q17.py: базовая code-ячейка на HEAD сверяется строго (==) с эффективной — версией из самого позднего коммита
# семейства ENV-09a…e, меняющего ноутбук и достижимого из AI04_LATER_FROM (по умолчанию HEAD), если он новее базы;
# без записи — с базой. Что слой вправе менять относительно базы и живость записи — `_later_edit_errors`
# (test_env09e_calc_copies_pass); детекторы — test_neg_env09e_later_edit_guards и test_neg_env09e_calc_detectors.
ENV09_FAMILY = ("ENV-09a", "ENV-09b", "ENV-09c", "ENV-09d", "ENV-09e")
LATER_FROM = os.environ.get("AI04_LATER_FROM", "HEAD")
LATER_EDITS = {"П3": "ENV-09e", "П4": "ENV-09e"}     # занятие → задача блока ENV-09, перенёсшая outputs
CALC_LATER_KEYS = ("outputs", "execution_count")     # что перевыполнение вправе менять в базовой code-ячейке


def _is_task(subj: str, task: str) -> bool:
    """Тема коммита относится к задаче: «<task>: …» или «<task>-<блок>: …» (у ENV-09 темы вида «ENV-09e-p3: …»)."""
    return subj == task or subj.startswith((task + ":", task + "-"))


def _is_ancestor(a: str, b: str) -> bool:
    return subprocess.run(["git", "merge-base", "--is-ancestor", a, b], cwd=REPO, stdin=subprocess.DEVNULL,
                          capture_output=True).returncode == 0


@lru_cache(maxsize=None)
def _later_commit(path: str, task: str, later_from: str) -> str | None:
    """Последний коммит, достижимый из later_from, с темой задачи task, меняющий path; None, если нет."""
    for ln in _git("log", later_from, "--format=%H%x09%s", "--", path).decode("utf-8").splitlines():
        h, subj = ln.split("\t", 1)
        if _is_task(subj, task):
            return h
    return None


def _chain_commit(path: str, task: str, later_from: str) -> str | None:
    """Самый поздний из коммитов цепочки (задача записи + семейство ENV-09a…e), достижимый из later_from
    и меняющий path; None, если таких нет."""
    best = None
    for t in dict.fromkeys((task, *ENV09_FAMILY)):
        h = _later_commit(path, t, later_from)
        if h is not None and (best is None or _is_ancestor(best, h)):
            best = h
    return best


def _effective_nb(base: str, key: str, rel: str, later_from: str) -> dict:
    """Эффективный ноутбук занятия: база, а при записи в LATER_EDITS — версия коммита слоя, если он новее базы.
    ENV-37d: если занятие записано в PINNED_EDITS_37D и его коммит правок достижим из later_from — версия этого
    коммита (перевыполнение на новых данных; он новее коммита слоя ENV-09, чьи outputs сняты на прежних данных)."""
    task = LATER_EDITS.get(key)
    sha = _chain_commit(rel, task, later_from) if task else None
    pinned = ENV37D_COMMITS.get(key)
    if pinned is not None and _is_ancestor(base, pinned) and _is_ancestor(pinned, later_from) \
            and (sha is None or _is_ancestor(sha, pinned)):
        sha = pinned
    return _base_nb(sha if sha is not None and _is_ancestor(base, sha) else base, rel)


# ENV-25: слой отступов ENV-15 (a3f118b, «отступы вложенных списков в markdown») в лекции 01. Правило ENV-09 разрешает
# в markdown только числа, а эта задача правила отступы строк вложенных списков — вне правила. Запись
# (занятие, id ячейки) -> задача: записанная markdown-ячейка дерева может отличаться от базы ещё и отступами строк
# (текст без отступов тот же). Защита записи — _indent_layer_errors (test_env15_indent_layer_guards).
INDENT_EDITS = {("01", "xj6SoUaCNjh7"): "ENV-15", ("01", "uPv5zbq-DLwI"): "ENV-15"}


def _by_cid(nb: dict) -> dict:
    """{id ячейки: ячейка} по `_cell_id` (id или metadata.id — в лекциях 01/03 идентификатор лежит в metadata)."""
    return {_cell_id(c): c for c in nb["cells"]}


def _no_indent(cell: dict) -> str:
    """Текст markdown-ячейки без отступов строк (слой ENV-15 меняет только их)."""
    return "".join(ln.lstrip() for ln in _src(cell).splitlines(keepends=True))


def _pad(line: str) -> int:
    return len(line) - len(line.lstrip())


def _indented(b: dict, h: dict) -> bool:
    """markdown-ячейка h отличается от b только отступами строк: строк столько же, без отступов текст тот же, отступ
    ни одной строки не уменьшился, хотя бы у одной — вырос."""
    bl, hl = _src_lines(b) or [], _src_lines(h) or []
    return (len(bl) == len(hl) and len(bl) > 0
            and all(x.lstrip() == y.lstrip() and _pad(y) >= _pad(x) for x, y in zip(bl, hl))
            and any(_pad(y) > _pad(x) for x, y in zip(bl, hl)))


def _indent_layer_errors(base: str, key: str, rel: str, late_nb: dict | None = None,
                         later_from: str = LATER_FROM) -> list[str]:
    """Защита записи INDENT_EDITS занятия (пустой список = норма):
    (1) запись называет задачу, чей коммит — самый поздний в цепочке «задача + ENV-09a…e», меняющий ноутбук, и он новее базы;
    (2) коммит задачи меняет ноутбук относительно своего родителя только отступами строк в записанных markdown-ячейках
        (_indented): состав, порядок, id, тип, metadata и source прочих ячеек — как у родителя;
    (3) запись живая: коммит задачи меняет каждую записанную ячейку.
    late_nb — подмена версии слоя в памяти (детекторы защиты)."""
    tasks = sorted({t for (k, _), t in INDENT_EDITS.items() if k == key})
    ids = {cid for (k, cid), _ in INDENT_EDITS.items() if k == key}
    errors = []
    for task in tasks:
        sha = _later_commit(rel, task, later_from)
        if sha is None or not _is_ancestor(base, sha):
            return [f"{key}: нет коммита задачи {task!r}, меняющего ноутбук позже базы (достижимого из {later_from})"]
        if _chain_commit(rel, task, later_from) != sha:
            errors.append(f"{key}: запись называет {task!r}, а последнее изменение сделал "
                          f"{(_chain_commit(rel, task, later_from) or 'нет коммита')[:7]}")
        p_nb = _base_nb(f"{sha}^", rel)
        l_nb = late_nb if late_nb is not None else _base_nb(sha, rel)
        errors += [f"{key}: {task}: ключ ноутбука {k!r} изменён" for k in sorted(set(p_nb) | set(l_nb))
                   if k != "cells" and p_nb.get(k) != l_nb.get(k)]
        if len(p_nb["cells"]) != len(l_nb["cells"]):
            errors.append(f"{key}: {task}: число ячеек изменено: {len(p_nb['cells'])} -> {len(l_nb['cells'])}")
        touched = set()
        for i, (p, l) in enumerate(zip(p_nb["cells"], l_nb["cells"])):
            cid = _cell_id(p)
            if cid != _cell_id(l) or p.get("cell_type") != l.get("cell_type"):
                errors.append(f"{key}: {task}: ячейка {i} ({cid}): id или тип изменён")
            errors += [f"{key}: {task}: ячейка {cid}: ключ {k!r} изменён" for k in sorted(set(p) | set(l))
                       if k not in ("source", "id") and p.get(k) != l.get(k)]
            if p.get("source") == l.get("source"):
                continue
            touched.add(cid)
            if not (cid in ids and p.get("cell_type") == l.get("cell_type") == "markdown" and _indented(p, l)):
                errors.append(f"{key}: {task}: ячейка {cid}: слой меняет больше, чем отступы строк "
                              f"записанной markdown-ячейки")
        errors += [f"{key}: {task}: запись {cid} мертва: коммит задачи ячейку не меняет" for cid in sorted(ids - touched)]
    return errors


# ENV-40: слой уровней заголовков. Правило ENV-09 разрешает в markdown только числа, а ENV-40 (оглавление чтения
# строится по структуре заголовков) меняет в записанной markdown-ячейке ровно одну строку — ATX-заголовок, и только
# числом решёток: текст заголовка тот же. Запись (занятие, id ячейки) -> задача. Ядро ADR не редактируется
# (CLAUDE.md §3.7): регистрация в 03/07/12/15/П1/П2 запрещена. Защита записи — _heading_layer_errors
# (test_env40_heading_layer_guards), детекторы — test_env40_heading_predicate_unit, test_neg_env40_heading_detectors.
HEADING_EDITS = {("01", "iu3BvJosDBxp"): "ENV-40"}   # ячейка 62 — «Бутстреп в бутстрепе»: #### -> ###, как у соседних разделов

# ENV-42a: соседняя задача в том же ноутбуке (л01) — правки текста и кода по ревизии. Запись (занятие, задача) ->
# индексы ячеек (у ячеек 74 и 75 л01 нет id, поэтому ключ — индекс). В л01 сходятся две задачи, каждая со своей
# записью: ячейка 62 (уровень заголовка) — ENV-40, ячейки 71, 74, 75, 78, 79 — ENV-42a. Записанные ячейки коммит
# задачи и дерево могут менять в source (текст, код); outputs — как обычно (правило ENV-09); прочие ключи в них
# и все остальные ячейки — по общему правилу. Защита записи — _shared_layer_errors (test_env42a_shared_layer_guards):
# запись ожидает свой коммит задачи; детекторы — test_neg_env42a_shared_detectors.
SHARED_EDITS = {("01", "ENV-42a"): (71, 74, 75, 78, 79)}

_ATX = re.compile(r" {0,3}(#{1,6})([ \t]+\S.*?)(?:[ \t]+#+)?[ \t]*$")   # текст заголовка — без закрывающих решёток
_FENCE = re.compile(r" {0,3}(`{3,}|~{3,})")
_MATH = re.compile(r" {0,3}\$\$")


def _shared_cells(key: str) -> frozenset[int]:
    """Индексы ячеек занятия key, записанных за соседними задачами (SHARED_EDITS)."""
    return frozenset(i for (k, _), idx in SHARED_EDITS.items() if k == key for i in idx)


def _prose(lines: list) -> list[bool]:
    """Какие строки markdown — текст: не внутри блока кода (``` / ~~~) и не внутри блочной формулы ($$ … $$);
    `$$…$$` в одной строке — целый блок, незакрытый `$$` блоком не считается. Правило то же, что в headingOf
    env/js/read.js (ENV-40)."""
    out = [True] * len(lines)
    fence = None
    k = 0
    while k < len(lines):
        s = lines[k].rstrip("\r\n")
        f = _FENCE.match(s)
        if f:
            out[k] = False
            fence = f.group(1)[0] if fence is None else (None if fence == f.group(1)[0] else fence)
        elif fence is not None:
            out[k] = False
        elif _MATH.match(s):
            out[k] = False
            if s.count("$$") % 2 == 1:
                for j in range(k + 1, len(lines)):
                    if "$$" in lines[j]:
                        for t in range(k + 1, j + 1):
                            out[t] = False
                        k = j
                        break
        k += 1
    return out


def _releveled(b: dict, h: dict) -> bool:
    """markdown-ячейка h отличается от b ровно уровнем одного ATX-заголовка: представление и число строк те же,
    отличается одна строка, и в обеих версиях это строка-заголовок вне блока кода и блочной формулы с тем же текстом
    после решёток; решёток разное число."""
    bl, hl = _src_lines(b), _src_lines(h)
    if (b.get("cell_type") != "markdown" or h.get("cell_type") != "markdown"
            or not bl or not hl or len(bl) != len(hl)
            or isinstance(b.get("source"), list) != isinstance(h.get("source"), list)):
        return False
    diff = [k for k, (x, y) in enumerate(zip(bl, hl)) if x != y]
    if len(diff) != 1:
        return False
    k = diff[0]
    mb, mh = _ATX.match(bl[k].rstrip("\r\n")), _ATX.match(hl[k].rstrip("\r\n"))
    return (mb is not None and mh is not None and mb.group(1) != mh.group(1) and mb.group(2) == mh.group(2)
            and _prose(bl)[k] and _prose(hl)[k])


def _heading_layer_errors(base: str, key: str, rel: str, late_nb: dict | None = None,
                          tree_nb: dict | None = None, later_from: str = LATER_FROM) -> list[str]:
    """Защита записи HEADING_EDITS занятия (пустой список = норма):
    (0) занятие вне ядра ADR 0036 (03/07/12/15/П1/П2 — ядро не редактируется, CLAUDE.md §3.7);
    (1) задача записи называет коммит, меняющий ноутбук, достижимый из later_from и новее базы;
    (2) коммит задачи меняет ноутбук относительно родителя ровно в записанных ячейках и только их source, причём
        ровно уровнем одного заголовка (_releveled): состав, порядок, id, тип, metadata и source прочих ячеек —
        как у родителя;
    (3) запись живая: коммит задачи меняет каждую записанную ячейку, и на дереве она отличается от базы уровнем
        заголовка (мёртвую запись удаляют, «на всякий случай» не пишут).
    late_nb / tree_nb — подмена версии коммита / дерева в памяти (детекторы защиты)."""
    if key in ADR_CORE:
        return [f"{key}: слой уровней заголовков нельзя регистрировать в ядре ADR 0036"]
    rec: dict[str, str] = {cid: task for (k, cid), task in HEADING_EDITS.items() if k == key}
    errors: list[str] = []
    for task in sorted(set(rec.values())):
        ids = sorted(cid for cid, t in rec.items() if t == task)
        sha = _later_commit(rel, task, later_from)
        if sha is None or not _is_ancestor(base, sha):
            errors.append(f"{key}: нет коммита задачи {task!r}, меняющего ноутбук позже базы (достижимого из {later_from})")
            continue
        p_nb = _base_nb(f"{sha}^", rel)
        l_nb = late_nb if late_nb is not None else _base_nb(sha, rel)
        errors += [f"{key}: {task}: ключ ноутбука {k!r} изменён" for k in sorted(set(p_nb) | set(l_nb))
                   if k != "cells" and p_nb.get(k) != l_nb.get(k)]
        if len(p_nb["cells"]) != len(l_nb["cells"]):
            errors.append(f"{key}: {task}: число ячеек изменено: {len(p_nb['cells'])} -> {len(l_nb['cells'])}")
        touched = set()
        for i, (p, l) in enumerate(zip(p_nb["cells"], l_nb["cells"])):
            if p == l:
                continue
            cid = _cell_id(p)
            touched.add(cid)
            others = [k for k in sorted(set(p) | set(l)) if k != "source" and p.get(k) != l.get(k)]
            if others or cid not in ids or not (p.get("cell_type") == l.get("cell_type") == "markdown") \
                    or not _releveled(p, l):
                errors.append(f"{key}: {task}: ячейка {i} ({cid}): коммит задачи меняет её, а она отличается "
                              f"от родителя не только уровнем заголовка записанной markdown-ячейки")
        errors += [f"{key}: {task}: запись {cid} мертва: коммит задачи ячейку не меняет" for cid in sorted(set(ids) - touched)]
    t_nb = tree_nb if tree_nb is not None else _head_nb(REPO, rel)
    t_nb = dict(t_nb, cells=_base_pos_cells(t_nb))   # ENV-67: новые ячейки записей слоёв изъяты — позиции на базе, живость на дереве проверяется
    b_nb = _base_nb(base, rel)
    if len(t_nb["cells"]) == len(b_nb["cells"]):
        b_by, t_by = _by_cid(b_nb), _by_cid(t_nb)
        for cid in sorted(rec):
            b, t = b_by.get(cid), t_by.get(cid)
            if b is None or t is None or not (b.get("cell_type") == t.get("cell_type") == "markdown") \
                    or not _releveled(b, t):
                errors.append(f"{key}: запись {cid} мертва: на дереве ячейка не отличается от базы уровнем заголовка")
    return errors


def _shared_layer_errors(base: str, key: str, rel: str, late_nb: dict | None = None,
                         tree_nb: dict | None = None, later_from: str = LATER_FROM) -> list[str]:
    """Защита записи SHARED_EDITS занятия (пустой список = норма):
    (0) занятие вне ядра ADR 0036;
    (1) задача записи называет свой коммит, меняющий ноутбук, достижимый из later_from и новее базы;
    (2) коммит задачи меняет ноутбук относительно родителя только в записанных ячейках этой задачи (их source и
        outputs) и в outputs прочих code-ячеек (обычное перевыполнение ENV-09): состав, порядок, id, тип, metadata
        и source прочих ячеек — как у родителя;
    (3) запись живая: коммит задачи меняет каждую записанную ячейку, и на дереве каждая отличается от базы по source.
    late_nb / tree_nb — подмена версии коммита / дерева в памяти (детекторы защиты)."""
    if key in ADR_CORE:
        return [f"{key}: запись соседних задач нельзя регистрировать в ядре ADR 0036"]
    rec: dict[str, list[int]] = {}
    for (k, task), idx in SHARED_EDITS.items():
        if k == key:
            rec.setdefault(task, []).extend(idx)
    errors: list[str] = []
    for task in sorted(rec):
        ids = sorted(rec[task])
        sha = _later_commit(rel, task, later_from)
        if sha is None or not _is_ancestor(base, sha):
            errors.append(f"{key}: нет коммита задачи {task!r}, меняющего ноутбук позже базы (достижимого из {later_from})")
            continue
        p_nb = _base_nb(f"{sha}^", rel)
        l_nb = late_nb if late_nb is not None else _base_nb(sha, rel)
        errors += [f"{key}: {task}: ключ ноутбука {k!r} изменён" for k in sorted(set(p_nb) | set(l_nb))
                   if k != "cells" and p_nb.get(k) != l_nb.get(k)]
        if len(p_nb["cells"]) != len(l_nb["cells"]):
            errors.append(f"{key}: {task}: число ячеек изменено: {len(p_nb['cells'])} -> {len(l_nb['cells'])}")
        touched = set()
        for i, (p, l) in enumerate(zip(p_nb["cells"], l_nb["cells"])):
            changed = [k for k in sorted(set(p) | set(l)) if p.get(k) != l.get(k)]
            if not changed:
                continue
            if i in ids:
                touched.add(i)
            elif not (p.get("cell_type") == l.get("cell_type") == "code" and changed == ["outputs"]):
                errors.append(f"{key}: {task}: ячейка {i} ({_cell_id(p)}): изменена вне записи")
        errors += [f"{key}: {task}: запись ячейки {i} мертва: коммит задачи её не меняет" for i in sorted(set(ids) - touched)]
    t_nb = tree_nb if tree_nb is not None else _head_nb(REPO, rel)
    t_cells = _base_pos_cells(t_nb)   # ENV-67: новые ячейки записей слоёв изъяты — позиции на базе, живость на дереве проверяется
    b_nb = _base_nb(base, rel)
    if len(t_cells) == len(b_nb["cells"]):
        errors += [f"{key}: запись ячейки {i} мертва: на дереве ячейка не отличается от базы по source"
                   for i in sorted(x for idx in rec.values() for x in idx)
                   if b_nb["cells"][i].get("source") == t_cells[i].get("source")]
    return errors


# ENV-42b: правки по подтверждённым дефектам ревизии курса (reports/course-walkthrough-verify.md, §2A). В л05, л07 и л08
# правки меняют и код, и текст с новым числом (11.3), поэтому слоя ENV_TEXT_EDITS («только source, без новых чисел, вне ядра»)
# недостаточно. Правило — по ожидаемому содержимому (ADR 0042, дополнение ENV-42b): (занятие, id ячейки) -> {task, sha256},
# где sha256 — свёртка `source` ячейки после правки; текущий `source` должен совпасть с ним ровно. Иная правка записанной
# ячейки (хоть один символ) и правка вне записи — красные; outputs (только у code-ячейки) и metadata — по общему правилу ENV-09.
# л07/35 — исключение для ядра ADR; допустимо, потому что метод не изменён, а снято ложное утверждение, и любая иная правка
# этой ячейки краснеет (решение ведущего 2026-12-12, ADR 0042):
# ENV-42b: текст ядра л07/35 исправлен по подтверждённому дефекту (Type M 1.125 при мощности 0.800), правило `ENV-09` для этой ячейки заменено проверкой по зарегистрированному sha256
# Мёртвая запись (на настоящем дереве ячейка равна базе) ловит защита записи. Защита записи — test_env42b_pinned_layer_guards,
# детекторы — test_neg_env42b_pinned_detectors.
PINNED_EDITS = {
    ("05", "cc9b9c245a5f"): {"task": "ENV-42b", "sha256": "04711181c8b7dd5acab2bfc80605c713eb89069a6d7910ddae5d766ff2a7e250"},   # 12 — колонка «Смещение, %» и печать цены винзоризации (код)
    ("05", "62478f1c6eb4"): {"task": "ENV-42b", "sha256": "c0bfac1cada975dce0e24b6b96b06634f2bf38589856c72968451277afb5bc19"},   # 17 — «Смещение остаётся: … на 11.3% ниже истинного эффекта»
    ("05", "6f3808d4c644"): {"task": "ENV-42b", "sha256": "9ce45ad2da41c1d8829c8d292833d85b76f7b8e3c7694492517e2e1859deee3b"},   # 36 — обрезка вероятности клика — часть генератора, а не приём анализа
    ("05", "c4411ef6d009"): {"task": "ENV-42b", "sha256": "9d872151a5fff9f674f53ac9b80b3f4e2c4aa05ada73d7569a05eaebafb218c5"},   # 37 — np.clip(ctr, 0.0, 1.0) в generate_ctr_data (код)
    ("05", "c82d5e19276f"): {"task": "ENV-42b", "sha256": "e9ba95e72e8a693f2c3701d2c6a7e6b20e6e0544043f13dda0adb87bb62c7e8e"},   # 78 — «Винзоризация … — с ценой: оценка занижена на 11.3%»
    ("07", "bc24083365ed"): {"task": "ENV-42b", "sha256": "6b5fe1beae7afe5570f4bfbaf2d6bbc71c80ed7e389bca30374e3776d6a65ea2"},   # 35 — ядро ADR, исключение по ADR 0042: расчёт убирает ошибку S, но не M
    ("08", "5zhPD1CzX7PL"): {"task": "ENV-42b", "sha256": "fe39a954e5dd0fb157d0ee80c9f7f677dfa49aac44355ca489653a7de540903c"},   # 25 — замкнутая процедура отвергает ровно элементарную H1
}


def _pinned_cell_errors(label: str, b: dict, h: dict, rec: dict, md_repr: bool = False,
                        exec_meta: bool = False, slideshow: str | None = None,
                        extra_id: str | None = None) -> list[str]:
    """Правило записанной ячейки (PINNED_EDITS — слой ENV-42b, PINNED_EDITS_42A — слой ENV-42a, PINNED_EDITS_43 — слой ENV-43,
    PINNED_EDITS_46 — слой ENV-46, PINNED_EDITS_37B — слой ENV-37b, PINNED_EDITS_37D — слой ENV-37d) относительно базы
    (пустой список = норма):
    (1) всё, кроме source, — по общему правилу ENV-09: любой другой ключ (metadata, execution_count, …) и id равны базе,
        тип тот же, outputs меняются только у code-ячейки;
    (2) source — либо базовый (нетронутая копия базы проходит критерий 1), либо ровно зарегистрированный:
        sha256(source) == rec["sha256"]; иная правка, даже в один символ, — красная;
    (3) мёртвая запись (на настоящем дереве ячейка равна базе) ловит защита записи — _pinned_layer_errors.
    md_repr — допуск представления markdown-ячейки в П6 (слой ENV-37b): перевыполнение записало в markdown пустой
    `outputs: []`, которого на базе не было; содержимого это не меняет, а `outputs` markdown-ячейки не печатаются.
    exec_meta — допуск представления слоя ENV-37d (П1): `metadata` code-ячейки равна базовой без штампов исполнения
    Colab (`_colab_exec_dropped`); всякое иное изменение `metadata` по-прежнему красное.
    slideshow — роль VIS-09c (слой л02): `metadata` записанной ячейки — база либо база + аддитивный
    `slideshow = {"slide_type": роль}` (`_metadata_errors`); всё прочее в metadata — красное, как прежде."""
    errs = [f"{label}: {k} изменён" for k in sorted(set(b) | set(h))
            if k not in ("outputs", "source", "id", "cell_type", "metadata") and b.get(k) != h.get(k)]
    if slideshow is not None or extra_id is not None:
        errs += _metadata_errors(label, b, h, slideshow, extra_id)
    elif not (exec_meta and _colab_exec_dropped(b.get("metadata"), h.get("metadata"))) \
            and b.get("metadata") != h.get("metadata"):
        errs.append(f"{label}: metadata изменён")
    if _cell_id(b) != _cell_id(h) and not (_cell_id(b) is None and extra_id is not None
                                           and _cell_id(h) == extra_id):
        errs.append(f"{label}: id изменён")
    if b.get("cell_type") != h.get("cell_type"):
        errs.append(f"{label}: тип изменён")
    elif b["cell_type"] != "code" and b.get("outputs") != h.get("outputs") \
            and not (md_repr and "outputs" not in b and h.get("outputs") == []):
        errs.append(f"{label}: outputs изменён")
    if _src(h) != _src(b) and hashlib.sha256(_src(h).encode("utf-8")).hexdigest() != rec["sha256"]:
        errs.append(f"{label}: source не совпадает с зарегистрированным {rec['task']} (sha256)")
    return errs


def _pinned_cell(nb: dict, rid: str, key: str | None = None) -> dict | None:
    """Ячейка ноутбука по ключу записи слоя: `id` — через _by_cid; «#<индекс>» (ячейка без id) — по позиции на базе
    (_base_pos_cells: новые ячейки записей слоёв изъяты, иначе вставка перед ячейкой сдвинула бы её позицию).
    VIS-08a (key): на дереве ячейки, удалённые записью слоя, стоят пустым местом на своей базовой позиции."""
    cells = _base_pos_cells(nb, key)
    if rid.startswith("#"):
        idx = int(rid[1:])
        return cells[idx] if idx < len(cells) else None
    return _by_cid(nb).get(rid)


def _base_pos_cells(nb: dict, key: str | None = None) -> list:
    """Ячейки ноутбука в позициях базы: новые ячейки записей слоёв (INSERTED_CELL_IDS) изъяты — позиционный ключ «#i»
    и индекс i в `_pinned_rec`/`_pinned46_cell_rec` всегда означают позицию на базе (как в цикле критерия 1).
    VIS-08a (key): удалённые записью слоя ячейки на дереве отсутствуют — на их базовой позиции ставится None,
    чтобы позиции прочих ячеек и ключи «#i» старых слоёв не сдвигались (на базе записанная ячейка на месте — None нет).
    L01-01 (key == '01', дерево переработано): проекция строится от базы AI-04 — каждая базовая ячейка сопоставляется
    с деревом по id, а без id — по sha256 source; удалённые L01-01 базовые ячейки стоят None на своей позиции."""
    cells = [c for c in nb["cells"] if _cell_id(c) not in INSERTED_CELL_IDS]
    if key == "01" and any((c.get("metadata") or {}).get("id") == "l01-01-why" for c in nb["cells"]):
        rel = f"{_folder(BASE, '01')}/lecture.ipynb"
        base_cells = json.loads(_show_bytes(BASE, rel).decode("utf-8"))["cells"]
        by_id = {_cell_id(c): c for c in nb["cells"] if _cell_id(c)}
        free = [c for c in nb["cells"] if not _cell_id(c)]
        used = set()
        out = []
        for i, b in enumerate(base_cells):
            t = by_id.get(_cell_id(b))
            if t is None and not _cell_id(b) and f"#{i}" in PINNED_EDITS_L0101["modified"]:
                t = nb["cells"][0]   # L01-01: изменённая титульная ячейка (#0) сопоставляется по позиции
            if t is None:
                # L01-01: у ячейки без id допускаются зарегистрированные sha поздних слоёв (GIF-01, VIS-21)
                allowed_shas = {_sha256(_src(b).encode("utf-8")),
                                _visgif01_cell_sha('01', f"#{i}") or '', _vis21_cell_sha('01', f"#{i}") or ''}
                for k, c in enumerate(free):
                    if k in used:
                        continue
                    if _sha256(_src(c).encode("utf-8")) in allowed_shas:
                        t, used = c, used | {k}
                        break
            out.append(t)   # None — удалённая записью L01-01 базовая ячейка
        cells = out
    deleted = _pinned_vis08a_deleted(key) if key else {}
    if not deleted:
        return cells
    missing = []
    for rid, rec in deleted.items():
        idx = rec["index"]
        c = cells[idx] if idx < len(cells) else None
        if rid.startswith("#"):
            present = (c is not None and _cell_id(c) is None
                       and _sha256(_src(c).encode("utf-8")) in _vis08a_deleted_shas(rec))
        else:
            present = c is not None and _cell_id(c) == rid
        if not present:
            missing.append(idx)
    out = list(cells)
    for idx in sorted(set(missing)):
        out.insert(idx, None)
    return out


def _pinned_layer_errors(base: str, key: str, head: Path = REPO) -> list[str]:
    """Защита записи PINNED_EDITS (ENV-42b), PINNED_EDITS_42A (ENV-42a) и PINNED_EDITS_43 (ENV-43) занятия на дереве head
    (пустой список = норма): каждая записанная ячейка есть на базе и на дереве и на дереве отличается от базы по source — мёртвая
    запись даёт красный тест (test_env42b_pinned_layer_guards, test_env42a_pinned_layer_guards, test_env43_pinned_layer_guards).
    Ячейка записи по индексу («#i») ищется по позиции."""
    rel = f"{_folder(base, key)}/lecture.ipynb"
    b_nb, h_nb = _base_nb(base, rel), _head_nb(head, rel)
    errors: list[str] = []
    for (k, rid), rec in sorted(PINNED_ALL.items()):
        if k != key:
            continue
        if rid in _pinned_vis08a_deleted(key):
            continue   # VIS-08a: ячейку записи старого слоя удалил зарегистрированный слой VIS-08a (цепочка слоёв)
        b, h = _pinned_cell(b_nb, rid, key), _pinned_cell(h_nb, rid, key)
        if b is None or h is None:
            errors.append(f"{key}: запись {rid} ({rec['task']}): ячейка на дереве или на базе не найдена")
        elif _src(h) == _src(b):
            errors.append(f"{key}: запись {rid} ({rec['task']}) мертва: ячейка на дереве не отличается от базы")
    return errors


def _pinned_rec(key: str, i: int, cid):
    """Запись по ожидаемому содержимому (PINNED_ALL) для ячейки позиции i занятия key или None: у ячейки с id ключ — id,
    без id — «#<индекс>»."""
    return PINNED_ALL.get((key, cid if cid else f"#{i}"))


# ENV-42a (л03, л04): правки по подтверждённым дефектам ревизии курса (reports/coder-ENV-42a.md; коммит правок dc9e539):
# л03/2 — код, p-value критерием Уэлча (st.ttest_ind(b, a, equal_var=False)) вместо нормальной аппроксимации z = delta/se;
# л03/8 — текст, «%» вместо «п.п.» у суммы эффектов; л03/30 — текст, снято утверждение об устойчивости среднего отношений
# к выбросам; л04/64 — код, печать m, m0, alpha, границы Бонферрони m0/m·alpha и проверок FWER; л04/65 — текст, граница
# Бонферрони (m0/m·alpha = 0.03) против гарантии Холма (alpha). Формат записи тот же, что у PINNED_EDITS (ENV-42b):
# (занятие, id ячейки) -> {task, sha256}, sha256 — свёртка `source` после правки; правило ячейки общее (_pinned_cell_errors).
# Запись отдельная, а не строки в PINNED_EDITS: защита ENV-42b держит ровно свои занятия и ячейки. Сверх правила ENV-42b
# запись ожидает свой коммит задачи (_pinned_task_errors): он меняет ноутбук только в записанных ячейках (и outputs
# перевыполнения), и запись зарегистрировала ровно его состояние. л03 — ядро ADR 0036 (в том числе code-ячейка 2): допуск
# выдан ровно трём состояниям трёх ячеек, любая иная их правка красна (решение ведущего 2026-12-12, ADR 0042):
# ENV-42a: л03/2,8,30 и л04/64,65 — снятие подтверждённых дефектов ревизии (критерий Уэлча, «%» вместо «п.п.», граница Бонферрони против Холма), регистрация по sha256 содержимого
# Мёртвая запись ловит _pinned_layer_errors. Защита записи — test_env42a_pinned_layer_guards, детекторы —
# test_neg_env42a_pinned_detectors.
PINNED_EDITS_42A = {
    ("03", "gen002"): {"task": "ENV-42a", "sha256": "475f9c8ecee7cfc030e93c666df1dbe3c5bad8e6cd4b341a61cf618513d69133"},   # 2 — p-value критерием Уэлча (код)
    ("03", "gen008"): {"task": "ENV-42a", "sha256": "460d5240b864e4a2a441eb65946fb990e3bee5bad743a32836601f34e54adb93"},   # 8 — «%» вместо «п.п.»
    ("03", "gen030"): {"task": "ENV-42a", "sha256": "ffd42f006607e798cc59c370aa26f7d244ab379f51188ff87e4b195890304898"},   # 30 — снято утверждение об устойчивости к выбросам
    ("04", "2EVl6bRckNbo"): {"task": "ENV-42a", "sha256": "5042d337ef7eec882e38bf2ab6a463821e4455c252f38df1c4d1c564cef346ba"},   # 64 — граница Бонферрони m0/m·alpha и проверки (код)
    ("04", "pp4kMHtIqYtG"): {"task": "ENV-42a", "sha256": "28d467fdcf1049a9006601ca92816376418f29edf897b8bd4a2b206041e0cdaa"},   # 65 — граница Бонферрони против гарантии Холма
}
# ENV-43 (л02; reports/coder-ENV-43.md; коммит правок a923f0c): числа, которые цитирует текст лекции, печатаются выводом
# ячеек, а не живут только в подписях рисунков. л02/27, 41, 58, 74, 81, 100 — код, добавлена печать (α, эмпирическое α
# с MCSE, мощность, доли ложных прокрасов при подглядывании, размеры выборки); л02/24 — текст: «в 100 раз меньше» →
# «в 106.5 раза меньше» (набранное руками число заменено печатаемым 106.5). Ячейки 41 и 100 без id — записаны по индексу,
# ключи («02», «#41») и («02», «#100»). л02/24 входит и в запись ENV_TEXT_EDITS (ENV-29d): к ней применяется только это
# правило, текстовый допуск «без новых чисел» — нет (правка число добавляет). Формат записи и правило ячейки — как у ENV-42b
# и ENV-42a; запись ожидает свой коммит задачи (_pinned_task_errors) и жива (_pinned_layer_errors). л02 — вне ядра ADR 0036
# (решение ведущего 2026-12-12, ADR 0042):
# ENV-43: л02/24,27,41,58,74,81,100 — печать цитируемых чисел в выводе (α, мощность, ложные прокрасы, 106.5×), регистрация по sha256 содержимого
# Защита записи — test_env43_pinned_layer_guards, детекторы — test_neg_env43_pinned_detectors.
PINNED_EDITS_43 = {
    ("02", "gM_Ap0KwRdda"): {"task": "ENV-43", "sha256": "9bffef28696d2204476d174fe9ebebcae7e937515350bd269bf49ae9c822dc16"},   # 24 — «в 106.5 раза меньше» (текст; было «в 100 раз меньше»)
    ("02", "6Ef-yx3Tjbls"): {"task": "ENV-43", "sha256": "94d50d1331e4aa3ae1cbfdec14b70d0e23d4f3e70168bb107c69c24a04dab591"},   # 27 — plot_pvalue_cdf: печать α, эмпирического α с MCSE и мощности (код)
    ("02", "#41"): {"task": "ENV-43", "sha256": "158511d643e51fcafbf0aaa6d3df9978748baeb267bda7eb9a73f894c5261336"},             # 41 — калькулятор размера выборки: печать 235,322 / 2,210 / 106.5 (код; ячейка без id)
    ("02", "iGIwYXzdEJtL"): {"task": "ENV-43", "sha256": "4451f860b745f647b229ac32b365f4138b90cfbaae912109219ccd84c6b2ad3e"},   # 58 — t-тесты: печать α̂ и мощности с MCSE (код)
    ("02", "wSztvHafQ2z0"): {"task": "ENV-43", "sha256": "be3ccf19f2151698d337780d74ccd6c4121508a95b52a80f9f8d0adfe69cd44e"},   # 74 — Манн — Уитни: печать α̂ и мощности с MCSE (код)
    ("02", "Cqjv9hNrZXpa"): {"task": "ENV-43", "sha256": "2268613321baa3a4aa9b7e64755509935afc814f38e0570c9a81988a17c32638"},   # 81 — бутстреп: печать α̂ и мощности с MCSE (код)
    ("02", "#100"): {"task": "ENV-43", "sha256": "86db3eca3346641131a4e2e09c2150711470d38dbb8be0186d53ff96ef0bc43c"},            # 100 — подглядывание: таблица долей ложных прокрасов (код; ячейка без id)
}
# ENV-38 (л08/11; reports/coder-ENV-63a.md, IMPROVEMENT-BACKLOG «ENV-38»): в markdown-ячейке LVN8rbUz-P-P абзац
# «Неэффективное распределение α» кончался оборотом «…не должны «тратить» статистический бюджет на проверку безопасности
# того, у чего нет значимого эффекта» — детектор B04 INV-1 (R2: «не значим» + «безопасност» в одном абзаце) читал его как
# «незначимо ⇒ безопасно» (сам оборот принёс ENV-29d: «ещё не значим» вместо «не доказал превосходства»). Переформулирован
# по образцу ENV-29d: правило решения (вспомогательная метрика проверяется только после отвержения основной гипотезы)
# и явная оговорка «неотвержение основной гипотезы — не доказательство отсутствия эффекта»; новых чисел нет, код и выводы
# не менялись (figures/l08 пересобраны — в манифесте новый notebook_sha256/cache_key). Ячейка входит и в запись
# ENV_TEXT_EDITS (ENV-29d): к ней применяется только правило sha256, текстовый допуск «без новых чисел» — нет (как л02/24
# в ENV-43). Формат записи — PINNED_EDITS (ENV-42b); запись ожидает свой коммит (_pinned_task_errors) и жива
# (_pinned_layer_errors). л08 — вне ядра ADR 0036 (решение ведущего 2026-12-17, ADR 0042, дополнение «Слой ENV-38»):
# ENV-38: л08/11 — оборот «незначимо ⇒ безопасно» переформулирован (правило решения + «неотвержение — не доказательство отсутствия эффекта»), регистрация по sha256 содержимого
# Защита записи — test_env38_pinned_layer_guards, детекторы — test_neg_env38_pinned_detectors.
ENV38_KEY, ENV38_MD, ENV38_POS = "08", "LVN8rbUz-P-P", 11
ENV38_ADR = "docs/decisions/0042-core-text-edit-layer.md"
PINNED_EDITS_38 = {
    ("08", "LVN8rbUz-P-P"): {"task": "ENV-38", "sha256": "fb9bb1e823ab6bae7f20c7d15ea2d090fb5287468cdd8ea5f46056c6c4546731"},   # 11 — абзац «Неэффективное распределение α» (текст)
}
PINNED_ALL = {**PINNED_EDITS, **PINNED_EDITS_42A, **PINNED_EDITS_43, **PINNED_EDITS_38}   # общий поиск записи в крюке _notebook_errors


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _pinned_task_errors(base: str, key: str, rel: str, records: dict, late_nb: dict | None = None,
                        later_from: str = LATER_FROM) -> list[str]:
    """Защита «запись ожидает свой коммит» (слои ENV-42a и ENV-43: PINNED_EDITS_42A, PINNED_EDITS_43 занятия key; пустой
    список = норма):
    (1) задача записи называет свой коммит, меняющий ноутбук, достижимый из later_from и новее базы;
    (2) коммит задачи меняет ноутбук относительно родителя только в записанных ячейках (их source и, у code-ячейки,
        outputs) и в outputs прочих code-ячеек (обычное перевыполнение ENV-09): состав, порядок, id, тип, metadata
        и source прочих ячеек — как у родителя;
    (3) запись зарегистрировала ровно состояние коммита: коммит меняет каждую записанную ячейку, и sha256(source)
        каждой записанной ячейки в коммите равен записанному.
    late_nb — подмена версии коммита в памяти (детекторы защиты)."""
    rec = {cid: r for (k, cid), r in records.items() if k == key}
    task = rec[next(iter(rec))]["task"] if rec else None
    sha = _later_commit(rel, task, later_from) if task else None
    if sha is None or not _is_ancestor(base, sha):
        return [f"{key}: нет коммита задачи {task!r}, меняющего ноутбук позже базы (достижимого из {later_from})"]
    errors: list[str] = []
    p_nb = _base_nb(f"{sha}^", rel)
    l_nb = late_nb if late_nb is not None else _base_nb(sha, rel)
    errors += [f"{key}: {task}: ключ ноутбука {k!r} изменён" for k in sorted(set(p_nb) | set(l_nb))
               if k != "cells" and p_nb.get(k) != l_nb.get(k)]
    if len(p_nb["cells"]) != len(l_nb["cells"]):
        errors.append(f"{key}: {task}: число ячеек изменено: {len(p_nb['cells'])} -> {len(l_nb['cells'])}")
        return errors
    touched = set()
    for i, (p, l) in enumerate(zip(p_nb["cells"], l_nb["cells"])):
        changed = [k for k in sorted(set(p) | set(l)) if p.get(k) != l.get(k)]
        if not changed:
            continue
        cid = _cell_id(p)
        rid = cid or f"#{i}"     # ключ записи: id ячейки, а без id — её индекс (как в _pinned_rec)
        code = p.get("cell_type") == l.get("cell_type") == "code"
        if rid in rec:
            touched.add(rid)
            if [k for k in changed if k != "source" and not (k == "outputs" and code)]:
                errors.append(f"{key}: {task}: ячейка {i} ({cid}): коммит задачи меняет её сверх source (и outputs code-ячейки)")
        elif not (code and changed == ["outputs"]):
            errors.append(f"{key}: {task}: ячейка {i} ({cid}): изменена вне записи")
    errors += [f"{key}: {task}: запись {cid} мертва: коммит задачи её не меняет" for cid in sorted(set(rec) - touched)]
    errors += [f"{key}: {task}: запись {cid}: зарегистрированный sha256 не совпадает с source в коммите задачи {sha[:7]}"
               for cid in sorted(set(rec) & touched)
               if hashlib.sha256(_src(_pinned_cell(l_nb, cid)).encode("utf-8")).hexdigest() != rec[cid]["sha256"]]
    return errors


# ENV-46 (b802a67; reports/coder-ENV-46.md): GIF-анимации лекций — файлами в теме, а не base64 на белом холсте.
# Шесть встроенных base64-GIF в markdown-ячейках л01, л02, л04, л06 и л14 заменены ссылками
# `<img src="assets/<name>.gif">`, рядом легли `assets/<name>.gif`, `<name>-light.gif` и `<name>-dark.gif`
# (пара тем — механизм ENV-13, л10). Коммит меняет в папках занятий ровно шесть markdown-ячеек (только `source`:
# атрибут `src`; `alt`, `width`, выводы и прочие файлы — как были) и добавляет 18 файлов ассетов; кадры анимации
# не менялись (`-light.gif` байт-в-байт равен `<name>.gif`, `-dark.gif` отличается только таблицами цветов — ENV-92/94).
# Критерий 1 (01–08) видел правку как «source изменён вне чисел» и «новый файл»: правило ENV-09 разрешает в markdown
# только числа, а новые файлы запрещает. Правило — по ожидаемому содержимому, формат PINNED_EDITS (ENV-42b): для
# записанной ячейки `source` обязан совпасть с зарегистрированным sha256 (нетронутая база проходит, как прежде),
# для записанного файла — он существует и совпадает по sha256; вне записи действуют прежние правила, мёртвая запись
# и пропавший файл — красные. л14 вне критерия 1 (его нет в CORE_KEYS), но запись регистрируется целиком: защита слоя
# проверяет живость ячейки и файлов, а незарегистрированный `assets/*.gif` в папке занятия краснеет и там.
# Допуск назван в ADR 0042, дополнение «Слой ENV-46» (решение ведущего 2026-12-13):
# ENV-46: л01/л02/л04/л06/л14 — встроенные base64-GIF заменены файлами `assets/<name>{,-light,-dark}.gif` (6 ячеек), регистрация по sha256 содержимого; кадры анимации не менялись
# Защита записи — _pinned46_layer_errors (test_env46_pinned_layer_guards), детекторы — test_neg_env46_pinned_detectors.
ENV46_TASK = "ENV-46"
ENV46_COMMIT = "b802a67695aed5487982ad3e4d8ecdb6c3be8b29"
ENV46_ADR = "docs/decisions/0042-core-text-edit-layer.md"
ENV46_ADR_LINE = "ENV-46: л01/л02/л04/л06/л14 — встроенные base64-GIF заменены файлами `assets/<name>{,-light,-dark}.gif` (6 ячеек), регистрация по sha256 содержимого; кадры анимации не менялись"   # решение ведущего 2026-12-13 — слово в слово
ENV46_KEYS = ["01", "02", "04", "06", "14"]   # занятия записи; у л14 критерий 1 не работает, живость держит защита слоя
PINNED_EDITS_46 = {
    # (занятие, ключ ячейки) -> {task, sha256 `source` после правки}; у ячеек л01/44, л02/33 и л02/99 нет id, ключ — «#<индекс>»
    "cells": {
        ("01", "#44"): {"task": ENV46_TASK, "sha256": "91b4db8aa4ba1fdaece0acab20e6a4924b51bf671f017d6a6564afd884c3e2b5"},   # 44 — «Наивный бутстреп»: l01_bootstrap.gif
        ("02", "#33"): {"task": ENV46_TASK, "sha256": "c7a6d741f0cd49bb4f45439fee71d67555fdb3d1fb766a9270bb042267e57afb"},   # 33 — α, β, эффект и размер выборки: l02_power_n.gif
        ("02", "#99"): {"task": ENV46_TASK, "sha256": "9c983e83e6d27bd06c7f67451df9af868294f70b062461583e8249aa1f408a93"},   # 99 — подглядывание в A/A: l02_peeking.gif
        ("04", "k4vNwSIhtva4"): {"task": ENV46_TASK, "sha256": "394c953863a2164faa35fa1e1924ec7c99f51e32f64be931c55f2b99f4ac9695"},   # 32 — пороги Бонферрони/Холма/BH: l04_bh.gif
        ("06", "WHFL-ClHJW9a"): {"task": ENV46_TASK, "sha256": "243960cec423e43352151c4e8c7035ada6d66c0211e7828c77fa0fc496d0e007"},   # 74 — асимметрия одностороннего теста: l06_rollout.gif
        ("14", "UBAROSULhbwY"): {"task": ENV46_TASK, "sha256": "f09d3f75a8532716cb2a38fa08731cc50ba772f5ffa43743154d3816669d1ff1"},   # 20 — постериоры Thompson Sampling: l14_thompson.gif
    },
    # (занятие, путь от папки занятия) -> {task, sha256 файла}; на базе этих файлов нет — запись регистрирует новые
    "files": {
        ("01", "assets/l01_bootstrap.gif"): {"task": ENV46_TASK, "sha256": "688f1935653480ee6603573561375db0f8349743282aa96ae6a38a898c2e9dda"},
        ("01", "assets/l01_bootstrap-light.gif"): {"task": ENV46_TASK, "sha256": "688f1935653480ee6603573561375db0f8349743282aa96ae6a38a898c2e9dda"},
        ("01", "assets/l01_bootstrap-dark.gif"): {"task": ENV46_TASK, "sha256": "01f28f9a7f1b025dbc10b746e4c19cf058aa4577e7c5d07de06371d8a7a14747"},
        ("02", "assets/l02_peeking.gif"): {"task": ENV46_TASK, "sha256": "be38462e9f1eacffb8db28b5c8a86e9ef109365a9c392c9754697e1645db44f8"},
        ("02", "assets/l02_peeking-light.gif"): {"task": ENV46_TASK, "sha256": "be38462e9f1eacffb8db28b5c8a86e9ef109365a9c392c9754697e1645db44f8"},
        ("02", "assets/l02_peeking-dark.gif"): {"task": ENV46_TASK, "sha256": "ac7c32c563d2adb57f14e406c0b43e6e0b431f5558c0b76f8d445d6d75398783"},
        ("02", "assets/l02_power_n.gif"): {"task": ENV46_TASK, "sha256": "3a61d9abf9edd46ebc0e8882028fc8c7509fdad2f389ceba882fd07fe9bccfdb"},
        ("02", "assets/l02_power_n-light.gif"): {"task": ENV46_TASK, "sha256": "3a61d9abf9edd46ebc0e8882028fc8c7509fdad2f389ceba882fd07fe9bccfdb"},
        ("02", "assets/l02_power_n-dark.gif"): {"task": ENV46_TASK, "sha256": "cea4502efea58cdfddbc7c59528be5eedec38e88099b3d08bdbfa45973c2f31b"},
        ("04", "assets/l04_bh.gif"): {"task": ENV46_TASK, "sha256": "93e2d343c02f1d1afb24234fa67b3f1899bd6534d92b7c51c0b869187ccb6f6e"},
        ("04", "assets/l04_bh-light.gif"): {"task": ENV46_TASK, "sha256": "93e2d343c02f1d1afb24234fa67b3f1899bd6534d92b7c51c0b869187ccb6f6e"},
        ("04", "assets/l04_bh-dark.gif"): {"task": ENV46_TASK, "sha256": "e5234f0ae1709872aa917c4f0b291398200c733dd283a32e377efa770969d4ea"},
        ("06", "assets/l06_rollout.gif"): {"task": ENV46_TASK, "sha256": "5da7b66c1e27b775f352cfbb583617d8c61223738ccb82e19af77b314caff4ed"},
        ("06", "assets/l06_rollout-light.gif"): {"task": ENV46_TASK, "sha256": "5da7b66c1e27b775f352cfbb583617d8c61223738ccb82e19af77b314caff4ed"},
        ("06", "assets/l06_rollout-dark.gif"): {"task": ENV46_TASK, "sha256": "d8d89e16e9ec602bdcfd59291b51de7306959fc4850ad4c9582e23a3c8a70d50"},
        ("14", "assets/l14_thompson.gif"): {"task": ENV46_TASK, "sha256": "620fbb8a0cd8a91e2ca62ee14dfc18fe80763cde90ecf23dcf02251827dc039f"},
        ("14", "assets/l14_thompson-light.gif"): {"task": ENV46_TASK, "sha256": "620fbb8a0cd8a91e2ca62ee14dfc18fe80763cde90ecf23dcf02251827dc039f"},
        ("14", "assets/l14_thompson-dark.gif"): {"task": ENV46_TASK, "sha256": "fcc35cb924de3dffa137df714b88b4b805607c872e0cc932102ece8a079d3cb9"},
    },
}


def _pinned46_cell_rec(key: str, i: int, cid):
    """Запись PINNED_EDITS_46 для ячейки позиции i занятия key или None (id, а без id — «#<индекс>»)."""
    return PINNED_EDITS_46["cells"].get((key, cid if cid else f"#{i}"))


def _pinned46_file_rec(key: str, rel: str):
    """Запись PINNED_EDITS_46 для файла занятия (путь от папки занятия) или None."""
    return PINNED_EDITS_46["files"].get((key, rel))


def _pinned46_new_file_errors(key: str, folder: str, path: str, head: Path) -> list[str]:
    """Новый файл занятия (на базе его нет; пустой список = норма): запись ENV-46 — файл существует и sha256 содержимого
    совпадает; вне записи — прежнее сообщение критерия 1 «новый файл»."""
    rec = _pinned46_file_rec(key, path[len(folder) + 1:])
    if rec is None:
        return [f"{key}: новый файл: {path}"]
    if _sha256(_head_bytes(head, path)) != rec["sha256"]:
        return [f"{key}: новый файл: {path} — не совпадает с зарегистрированным {rec['task']} (sha256)"]
    return []


def _pinned_new_file_errors(key: str, folder: str, path: str, head: Path) -> list[str]:
    """Новый файл занятия (на базе его нет; пустой список = норма): запись слоя ENV-46 (`_pinned46_file_rec`),
    ENV-37b (`_pinned37b_file_rec`), ENV-37c (`_pinned37c_file_rec`) или ENV-37d (`_pinned37d_file_rec`) — файл
    существует и sha256 содержимого совпадает; вне записи — прежнее сообщение критерия 1 «новый файл»."""
    rel = path[len(folder) + 1:]
    rec = (_pinned46_file_rec(key, rel) or _pinned37b_file_rec(key, rel) or _pinned37c_file_rec(key, rel)
           or _pinned37d_file_rec(key, rel) or _pinned_vis08a_file_rec(key, rel) or _pinned_l0101_file_rec(key, rel))
    if rec is None:
        return [f"{key}: новый файл: {path}"]
    if _sha256(_head_bytes(head, path)) != rec["sha256"]:
        return [f"{key}: новый файл: {path} — не совпадает с зарегистрированным {rec['task']} (sha256)"]
    return []


def _pinned46_layer_errors(base: str, head: Path = REPO, later_from: str = LATER_FROM,
                           late_files: dict | None = None) -> list[str]:
    """Защита записи PINNED_EDITS_46 (слой ENV-46) на дереве head (пустой список = норма):
    (0) запись называет одну задачу ENV-46 и её коммит b802a67, достижимый из later_from и новее базы;
    (1) коммит меняет ноутбуки только в записанных ячейках (`_pinned_task_errors`: их source и outputs перевыполнения)
        и добавляет ровно записанные файлы ассетов, содержимое которых совпадает с зарегистрированным sha256; внутри
        папок занятий записи он не меняет ничего сверх записи;
    (2) запись живая: каждая записанная ячейка на дереве отличается от базы и совпадает с зарегистрированным sha256;
        каждый записанный файл существует, совпадает с sha256 и на базе отсутствует (мёртвую запись удаляют);
        в `assets/` записанных занятий нет незарегистрированных `.gif`.
    late_files — подмена содержимого файлов коммита в памяти (детекторы защиты)."""
    cells, files = PINNED_EDITS_46["cells"], PINNED_EDITS_46["files"]
    if {r["task"] for r in [*cells.values(), *files.values()]} != {ENV46_TASK}:
        return [f"PINNED_EDITS_46: запись обязана называть одну задачу {ENV46_TASK}"]
    if not _is_ancestor(base, ENV46_COMMIT) or not _is_ancestor(ENV46_COMMIT, later_from):
        return [f"коммит {ENV46_COMMIT[:7]} задачи {ENV46_TASK} не новее базы или недостижим из {later_from}"]
    errors: list[str] = []
    folders = {key: _folder(base, key) for key in ENV46_KEYS}
    for key in ENV46_KEYS:
        errors += _pinned_task_errors(base, key, f"{folders[key]}/lecture.ipynb", cells, later_from=later_from)
    changed = {p for p in _git("show", "--name-only", "--format=", ENV46_COMMIT).decode("utf-8").splitlines()}
    notebooks = {f"{folder}/lecture.ipynb" for folder in folders.values()}
    registered = {f"{folders[key]}/{rel}" for key, rel in files}
    extra = sorted(p for p in changed if any(p.startswith(folder + "/") for folder in folders.values())
                   and p not in notebooks and p not in registered)
    if extra:
        errors.append(f"{ENV46_TASK}: коммит {ENV46_COMMIT[:7]} меняет файлы занятий вне записи: {extra}")
    for (key, rel), rec in sorted(files.items()):
        full = f"{folders[key]}/{rel}"
        if full not in changed:
            errors.append(f"{key}: {ENV46_TASK}: коммит {ENV46_COMMIT[:7]} не меняет {rel} (запись мертва)")
            continue
        data = late_files.get(full) if late_files is not None and full in late_files else _show_bytes(ENV46_COMMIT, full)
        if _sha256(data) != rec["sha256"]:
            errors.append(f"{key}: {ENV46_TASK}: зарегистрированный sha256 не совпадает с содержимым {rel} "
                          f"в коммите задачи {ENV46_COMMIT[:7]}")
    for key, folder in sorted(folders.items()):
        b_tree = _ls_tree(base, folder + "/")
        errors += [f"{key}: запись {rel} ({ENV46_TASK}): на базе файл уже есть — запись не новая"
                   for (k, rel) in sorted(files) if k == key and f"{folder}/{rel}" in b_tree]
    for (key, cid), rec in sorted(cells.items()):
        rel = f"{folders[key]}/lecture.ipynb"
        t, b = _pinned_cell(_head_nb(head, rel), cid, key), _pinned_cell(_base_nb(base, rel), cid, key)
        if t is None or b is None:
            errors.append(f"{key}: запись {cid} ({ENV46_TASK}): ячейка на дереве или на базе не найдена")
        elif _vis08a_supersedes(key, cid, t):
            continue   # VIS-08a: следующее зарегистрированное состояние ячейки (GIF заменён кадром) — цепочка слоёв
        elif _src(t) == _src(b):
            errors.append(f"{key}: запись {cid} ({ENV46_TASK}) мертва: ячейка на дереве не отличается от базы")
        elif _sha256(_src(t).encode("utf-8")) != rec["sha256"]:
            errors.append(f"{key}: запись {cid} ({ENV46_TASK}): source на дереве не совпадает с зарегистрированным (sha256)")
    trees = worktree_files(head)
    for key, folder in sorted(folders.items()):
        known = {rel for (k, rel) in files if k == key}
        errors += [f"{key}: незарегистрированный {path}" for path in trees
                   if path.startswith(folder + "/assets/") and path.lower().endswith(".gif")
                   and path[len(folder) + 1:] not in known]
    for (key, rel), rec in sorted(files.items()):
        path = Path(head) / folders[key] / rel
        if not path.is_file():
            errors.append(f"{key}: запись {rel} ({ENV46_TASK}) мертва: файла на дереве нет")
        elif _sha256(path.read_bytes()) != rec["sha256"]:
            errors.append(f"{key}: запись {rel} ({ENV46_TASK}): sha256 на дереве не совпадает с зарегистрированным")
    return errors


# ENV-37b (П6; reports/coder-ENV-37b.md; коммит 3545771): практика переведена на единую схему данных
# (specs/ENV-37.md §A–F) — колонки `group`/`date`/`revenue_rub`, длинный ключ истины (`scope,key,value,kind,unit`),
# новый `data/manifest.json`. Коммит меняет в папке занятия ноутбук (ячейки 1 и 33 — markdown с именами колонок,
# 3 — чтение данных и `START_DATE`, 12 — срез по датам, 55 и 56 — суммы доп. задания) и `data/`: `users.csv`,
# `second_run.csv`, `truth.csv`, новый `manifest.json`, генератор `generate_data.py`; числа не менялись
# (reports/coder-ENV-37b.md §3, ENV-158). П6 не входит ни в `CORE_KEYS`, ни в `CALC_KEYS`: критерий 1 сторож ядра
# П6 не покрывал, поэтому запись не «отмазывает» красное, а впервые ставит занятие под правило. Допуск дан не
# задаче и не занятию, а ровно зарегистрированным состояниям содержимого (формат PINNED_EDITS_46):
# ячейка — sha256 `source`, файл — sha256 содержимого. Вне записи — прежние правила: code-ячейка только `outputs`
# и строка `SEED` в первой code-ячейке, markdown только числа, файл `data/` равен базе, новый файл без записи —
# «новый файл». Единственный допуск представления — пустой `outputs: []`, который перевыполнение записало в
# markdown-ячейки (содержимого не меняет; `md_repr` в `_pinned_cell_errors`). Запись ожидает свой коммит и живая
# (`_pinned37b_layer_errors`), мёртвая запись и пропавший файл — красные. Допуск назван в ADR 0042, дополнение
# «Слой ENV-37b» (решение ведущего 2026-12-13):
# ENV-37b: П6 — переход на единую схему (`group`, `date`, `revenue_rub`, длинный ключ, `manifest.json`), регистрация по sha256 содержимого; числа не менялись
# Защита записи — _pinned37b_layer_errors (test_env37b_pinned_layer_guards), детекторы —
# test_neg_env37b_pinned_detectors.
ENV37B_TASK = "ENV-37b"
ENV37B_COMMIT = "354577141713111b1536e9125f4ab95ab1bbbcf7"
# ENV-37b-fix (315ec84) — следующая задача цепочки: дыра схемы §A закрыта метрикой без денег, манифест П6 получил
# `metric`, генератор — аргумент `metric`; ноутбук и CSV она не меняла, поэтому ею перерегистрированы ровно два файла.
ENV37B_FIX_TASK = "ENV-37b-fix"
ENV37B_FIX_COMMIT = "315ec84cb0cf3e8c4cfd0cb6d56855c3ca2feea5"
ENV37B_ADR = "docs/decisions/0042-core-text-edit-layer.md"
ENV37B_ADR_LINE = "ENV-37b: П6 — переход на единую схему (`group`, `date`, `revenue_rub`, длинный ключ, `manifest.json`), регистрация по sha256 содержимого; числа не менялись"   # решение ведущего 2026-12-13 — слово в слово
PINNED_EDITS_37B = {
    "П6": {
        # (id ячейки practice.ipynb) -> {task, commit, sha256 `source` после правки}
        "cells": {
            "cell-001": {"task": ENV37B_TASK, "commit": ENV37B_COMMIT,
                         "sha256": "978dd465287e490fd359d5e8440c4c554443eefec4bf5b74ccfc142f8fdee58f"},   # 1 — «Данные»: group/date/revenue_rub в прозе, длинный ключ (markdown)
            "cell-003": {"task": ENV37B_TASK, "commit": ENV37B_COMMIT,
                         "sha256": "9a198233baf28492bdba227398dcf6cbba6d41f18248afec58a7dfa92382e748"},   # 3 — чтение users/second_run/truth, START_DATE из данных (код)
            "cell-012": {"task": ENV37B_TASK, "commit": ENV37B_COMMIT,
                         "sha256": "6488b0eb59cfe1eaa7b8ef5011b62a2d6707e97e507704e840070d5af6fc3698"},   # 12 — slice_counts: срез первых max_day дней по date (код)
            "cell-032": {"task": ENV37B_TASK, "commit": ENV37B_COMMIT,
                         "sha256": "ec0bca8deb11dde16c6983e95d7f3052a43181d47d87f014a68bb4fc9a69dbe1"},   # 33 — «на срезе первых max_day дней» (markdown)
            "cell-053": {"task": ENV37B_TASK, "commit": ENV37B_COMMIT,
                         "sha256": "8bb8e3bb11b2b0424ba262d256b32a4971041b3b54a2db41dfd24d3215c42bd6"},   # 55 — решение доп. задания: group/revenue_rub (код)
            "cell-054": {"task": ENV37B_TASK, "commit": ENV37B_COMMIT,
                         "sha256": "e7b293e77b85b43563e0d9d98cc6e24a943567b0a176d1cff4235f9424d77758"},   # 56 — проверка доп. задания: суммы тарифов из revenue_rub (код)
        },
        # (путь от папки занятия) -> {task, commit, sha256 файла}
        "files": {
            "data/users.csv": {"task": ENV37B_TASK, "commit": ENV37B_COMMIT,
                               "sha256": "b2a006919582a08f26eaedc9eb4af42d6a09da372819ef18ef825c3a04261f03"},       # 56000 × 4: user_id, group, date, converted
            "data/second_run.csv": {"task": ENV37B_TASK, "commit": ENV37B_COMMIT,
                                    "sha256": "10af938921683b07863501a3c9fbf04e71c3b74c1ad818e0d4a3c2a9d1c0e421"},  # 20000 × 5: + revenue_rub, date
            "data/truth.csv": {"task": ENV37B_TASK, "commit": ENV37B_COMMIT,
                               "sha256": "16b072954fc029184740b9b8d517dd691f0b6d3b867492e7b96d19c851cdd093"},       # длинный ключ + start_date
            "data/manifest.json": {"task": ENV37B_FIX_TASK, "commit": ENV37B_FIX_COMMIT,
                                   "sha256": "f004e0dc2b567a698eb19ef9590063e8e700b8f34b37f23d830d59a04fe2763d"},  # practice-data/1, data_seed=3 + metric users.csv=converted (ENV-37b-fix)
            "data/generate_data.py": {"task": ENV37B_FIX_TASK, "commit": ENV37B_FIX_COMMIT,
                                      "sha256": "207456e1e318967762b295f051894ae585366328238ad377ae4345b60d162881"},  # весь файл: схема, даты от START_DATE, манифест с metric
        },
    },
}


def _pinned37b_cell_rec(key: str, rel: str, cid):
    """Запись PINNED_EDITS_37B для ячейки practice.ipynb занятия key или None (запись относится только к нему)."""
    if Path(rel).name != "practice.ipynb":
        return None
    return PINNED_EDITS_37B.get(key, {}).get("cells", {}).get(cid or "")


def _pinned37b_file_rec(key: str, rel: str):
    """Запись PINNED_EDITS_37B для файла занятия (путь от папки занятия) или None."""
    return PINNED_EDITS_37B.get(key, {}).get("files", {}).get(rel)


def _pinned37b_file_errors(key: str, folder: str, path: str, data: bytes) -> list[str]:
    """Файл записи ENV-37b отличается от базы: принимается только зарегистрированный sha256 содержимого; иная правка
    (даже один байт) — красная сообщением правила записи (пустой список = норма)."""
    rec = _pinned37b_file_rec(key, path[len(folder) + 1:])
    if rec is not None and _sha256(data) == rec["sha256"]:
        return []
    tail = f" — не совпадает с зарегистрированным {rec['task']} (sha256)" if rec is not None else ""
    return [f"{key}: файл изменён: {path}{tail}"]


def _pinned37b_layer_errors(base: str, head: Path = REPO, later_from: str = LATER_FROM,
                            late_nb: dict | None = None, late_files: dict | None = None) -> list[str]:
    """Защита записи PINNED_EDITS_37B (слой ENV-37b, П6) на дереве head (пустой список = норма):
    (0) занятие вне ядра ADR 0036; запись называет задачи и коммиты цепочки ENV-37b (3545771 — ячейки practice.ipynb
        и три CSV) и ENV-37b-fix (315ec84 — манифест и генератор после закрытия дыры §A): каждый коммит достижим из
        later_from, новее базы, и его тема — задача своего элемента записи; ячейки записи обязаны называть один коммит
        (ноутбук меняет только он); допуск назван строкой решения в ADR 0042 (строку сверяет тест защиты);
    (1) коммиты записи меняют каждый свой элемент и ничего сверх записи в папке занятия (ноутбук и пять файлов);
    (2) запись зарегистрировала ровно состояние своего коммита: sha256 `source` ячеек и содержимого файлов совпадают;
    (3) запись живая: на дереве ячейки совпадают с зарегистрированным source и отличаются от базы, файлы существуют
        и совпадают с sha256; файл, который есть на базе, отличается от неё; незарегистрированных новых файлов
        в папке занятия нет (мёртвую запись и пропавший файл удаляют, «на всякий случай» не пишут).
    late_nb / late_files — подмена версии коммита в памяти (детекторы защиты)."""
    errors: list[str] = []
    for key in sorted(PINNED_EDITS_37B):
        rec = PINNED_EDITS_37B[key]
        if key in ADR_CORE:
            errors.append(f"{key}: слой правок ENV-37b нельзя регистрировать в ядре ADR 0036")
            continue
        cells, files = rec["cells"], rec["files"]
        items = [*cells.values(), *files.values()]
        by_commit: dict[str, set[str]] = {}
        for r in items:
            by_commit.setdefault(r["commit"], set()).add(r["task"])
        nb_commits = {r["commit"] for r in cells.values()}
        if len(nb_commits) != 1:
            errors.append(f"{key}: запись PINNED_EDITS_37B обязана называть один коммит ноутбука")
            continue
        nb_sha = next(iter(nb_commits))
        folder = _folder(base, key)
        nb_rel = f"{folder}/practice.ipynb"
        full_files = {rel: f"{folder}/{rel}" for rel in files}
        allowed = {nb_rel} | set(full_files.values())
        changed: dict[str, set[str]] = {}
        for sha, tasks in sorted(by_commit.items()):
            if not _is_ancestor(base, sha) or not _is_ancestor(sha, later_from):
                errors.append(f"{key}: коммит {sha[:7]} записи не новее базы или недостижим из {later_from}")
                continue
            subj = _git("log", "-1", "--format=%s", sha).decode("utf-8").strip()
            bad = sorted(t for t in tasks if not _is_task(subj, t))
            if bad:
                errors.append(f"{key}: коммит {sha[:7]} не относится к задаче записи: {bad} (тема «{subj}»)")
            changed[sha] = {p for p in _git("show", "--name-only", "--format=", sha).decode("utf-8").splitlines()
                            if p.startswith(folder + "/")}
            extra = sorted(changed[sha] - allowed)
            if extra:
                errors.append(f"{key}: коммит {sha[:7]} меняет файлы вне записи: {extra}")
        if nb_sha in changed:                      # коммит ноутбука недостижим — уже назван, пункт (2) к нему неприменим
            p_nb = _base_nb(f"{nb_sha}^", nb_rel)
            c_nb = late_nb if late_nb is not None else _base_nb(nb_sha, nb_rel)
            for cid, r in sorted(cells.items()):
                c, p = _pinned_cell(c_nb, cid), _pinned_cell(p_nb, cid)
                if c is None:
                    errors.append(f"{key}: {ENV37B_TASK}: запись {cid}: ячейки нет в коммите {nb_sha[:7]}")
                elif p is not None and _src(p) == _src(c):
                    errors.append(f"{key}: {ENV37B_TASK}: запись {cid} мертва: коммит {nb_sha[:7]} ячейку не меняет")
                elif _sha256(_src(c).encode("utf-8")) != r["sha256"]:
                    errors.append(f"{key}: {ENV37B_TASK}: зарегистрированный sha256 не совпадает с source ячейки "
                                  f"{cid} в коммите задачи {nb_sha[:7]}")
        for rel, full in sorted(full_files.items()):
            sha = files[rel]["commit"]
            if sha not in changed:                 # коммит недостижим — сообщение уже выше
                continue
            if full not in changed[sha]:
                errors.append(f"{key}: {files[rel]['task']}: коммит {sha[:7]} не меняет {rel} (запись мертва)")
                continue
            data = late_files.get(full) if late_files is not None and full in late_files else _show_bytes(sha, full)
            if _sha256(data) != files[rel]["sha256"]:
                errors.append(f"{key}: {files[rel]['task']}: зарегистрированный sha256 не совпадает с содержимым {rel} "
                              f"в коммите задачи {sha[:7]}")
        t_nb, b_nb = _head_nb(head, nb_rel), _base_nb(base, nb_rel)
        for cid, r in sorted(cells.items()):
            t, b = _pinned_cell(t_nb, cid), _pinned_cell(b_nb, cid)
            if t is None or b is None:
                errors.append(f"{key}: запись {cid} ({ENV37B_TASK}): ячейка на дереве или на базе не найдена")
            elif _src(t) == _src(b):
                errors.append(f"{key}: запись {cid} ({ENV37B_TASK}) мертва: ячейка на дереве не отличается от базы")
            elif _sha256(_src(t).encode("utf-8")) != r["sha256"]:
                errors.append(f"{key}: запись {cid} ({ENV37B_TASK}): source на дереве не совпадает "
                              f"с зарегистрированным (sha256)")
        b_tree = _ls_tree(base, folder + "/")
        for rel, full in sorted(full_files.items()):
            path = Path(head) / full
            if not path.is_file():
                errors.append(f"{key}: запись {rel} ({files[rel]['task']}) мертва: файла на дереве нет")
                continue
            data = path.read_bytes()
            if full in b_tree and _blob_oid(data) == b_tree[full]:
                errors.append(f"{key}: запись {rel} ({files[rel]['task']}) мертва: файл на дереве не отличается от базы")
            elif _sha256(data) != files[rel]["sha256"]:
                errors.append(f"{key}: запись {rel} ({files[rel]['task']}): sha256 на дереве не совпадает "
                              f"с зарегистрированным")
        known = set(full_files.values())
        errors += [f"{key}: незарегистрированный {path}" for path in worktree_files(head)
                   if path.startswith(folder + "/") and path not in b_tree and path not in known]
    return errors


# ENV-37c (a0d778a; reports/coder-ENV-37c.md): П2, П4 и П7 переведены на единую схему данных (specs/ENV-37.md
# §A–F): колонки `revenue_rub` / `converted` / `date` / `amount_rub`, ключ истины — длинным
# (`scope,key,value,kind,unit`), новый `data/manifest.json` (`practice-data/1`); числа не менялись
# (reports/coder-ENV-37c.md §3, ENV-158). Коммит меняет в папках занятий ноутбуки (П2 — ячейки 20, 33, 36, 38;
# П4 — 48, 49, 53, 72, 73, 74; П7 — 6, 7, 10, 12, 13), файлы `data/` (П2 и П4 — `checkout_ab.csv`/`hotdeals_ab.csv`,
# `generate_data.py` и новые `truth.csv` + `manifest.json`; П7 — `assignments.csv`, `events.csv`, `pre_period.csv`,
# `generate_data.py` и новые `truth.csv` + `manifest.json`) и перевыполняет ноутбуки: `execution_count` ячеек и
# одноимённые счётчики внутри `outputs` сдвинулись (содержимое выводов не изменилось, кроме ячейки П4/49 —
# имена колонок в `logs.head()`). П2 — ядро ADR 0036 (`CORE_KEYS`), П4 — ядро расчётов INV-13 (`CALC_KEYS`),
# П7 не входит ни в один набор (проверяется тестом слоя), поэтому запись не «отмазывает» красное, а ставит занятия
# под правило: допуск дан не задаче и не занятию, а ровно зарегистрированным состояниям содержимого (формат
# PINNED_EDITS_37B / PINNED_EDITS_46) — ячейка принимается только с зарегистрированным sha256
# `source`, файл `data/` — только с зарегистрированным sha256 содержимого. Счётчики исполнения перевыполнения
# регистрируются записью `exec` (id code-ячейки → номер после правки): номер — не содержимое, но и не свободное поле,
# ячейка проходит только со своим зарегистрированным счётчиком (иначе `execution_count` краснеет, как прежде).
# Вне записи
# действуют прежние правила: code-ячейка — только `outputs` и строка `SEED`, markdown — только числа, файл `data/`
# равен базе, новый файл без записи — «новый файл», генератор П4 — правило AST и воспроизводимость (для
# зарегистрированного генератора — воспроизводимость зарегистрированного состояния). Мёртвая запись и пропавший
# файл — красные (`_pinned37c_layer_errors`). Допуск назван в ADR 0042, дополнение «Слой ENV-37c»
# (решение ведущего 2026-12-13):
# ENV-37c: П2/П4/П7 — единая схема (`revenue_rub`, `converted`, `date`, `amount_rub`, длинный ключ, манифест), регистрация по sha256; числа не менялись
# Защита записи — _pinned37c_layer_errors (test_env37c_pinned_layer_guards), детекторы —
# test_neg_env37c_pinned_detectors.
ENV37C_TASK = "ENV-37c"
ENV37C_COMMIT = "a0d778a372d64341084de3f3c75b1ab1e755424f"
ENV37C_ADR = "docs/decisions/0042-core-text-edit-layer.md"
ENV37C_ADR_LINE = "ENV-37c: П2/П4/П7 — единая схема (`revenue_rub`, `converted`, `date`, `amount_rub`, длинный ключ, манифест), регистрация по sha256; числа не менялись"   # решение ведущего 2026-12-13 — слово в слово
ENV37C_KEYS = ["П2", "П4", "П7"]
PINNED_EDITS_37C = {
    "П2": {
        # (id ячейки practice.ipynb) -> {task, commit, sha256 `source` после правки}
        "cells": {
            "ba835665": {"task": ENV37C_TASK, "commit": ENV37C_COMMIT,
                         "sha256": "3f39adc61e88c2029706ec46c133844ef8d8b1ee3b2f9f9376a0d636d4442ac6"},   # 20 — словарь данных: `revenue_rub` в прозе (markdown)
            "e3594ca8": {"task": ENV37C_TASK, "commit": ENV37C_COMMIT,
                         "sha256": "40662ba8b4401581a045cb93aea5eeaea96b49c0d58f4705eab78b155529d448"},   # 33 — роли метрик: колонка `revenue_rub` в таблице (markdown)
            "88e689fc": {"task": ENV37C_TASK, "commit": ENV37C_COMMIT,
                         "sha256": "4c04480d337ad114fe3bdf243345e43492751ace0785883e38fe635168c441fe"},   # 36 — проверка mean_test/Welch по `revenue_rub` (код)
            "84aec01f": {"task": ENV37C_TASK, "commit": ENV37C_COMMIT,
                         "sha256": "27d2a31aa15c409bc544b3296489b7f01d0feabbb24e90911e3b7cc74338df89"},   # 38 — METRICS: имя метрики `revenue_rub` (код)
        },
        # (путь от папки занятия) -> {task, commit, sha256 файла}
        "files": {
            "data/checkout_ab.csv": {"task": ENV37C_TASK, "commit": ENV37C_COMMIT,
                                     "sha256": "0647e17a40480523e4487c7ee9eae1790ea859c2b4899aaa81797dab7589b875"},   # 105330 × 7: `revenue` -> `revenue_rub`, значения те же
            "data/generate_data.py": {"task": ENV37C_TASK, "commit": ENV37C_COMMIT,
                                      "sha256": "e0a047a16c39bc1b14037877737b02a0791ffa1bac1142948aa8d57ee580f3ee"},   # весь файл: схема, truth.csv, манифест
            "data/manifest.json": {"task": ENV37C_TASK, "commit": ENV37C_COMMIT,
                                   "sha256": "cd5183fb1952aadd6db57b36e59afdc30e72bf4bcb1984406bf9cacb955631a2"},       # новый: practice-data/1, data_seed=2035
            "data/truth.csv": {"task": ENV37C_TASK, "commit": ENV37C_COMMIT,
                               "sha256": "38b9dab79a00419e1fcbe7ee648f5627814a7ccde9e9c451a6f315e5b0fd6438"},           # новый: длинный ключ, 14 ключей
        },
        # (id code-ячейки перевыполнения) -> счётчик исполнения после правки: перевыполнение сдвинуло номера,
        # содержимое выводов не изменилось (кроме ячеек записи, у которых outputs — по правилу ENV-09)
        "exec": {
            "b04a5b02": 25,
            "b04a5b03": 26,
            "b04a5b04": 27,
            "516ba9a6": 28,
            "491c830f": 29,
        },
    },
    "П4": {
        "cells": {
            "cell-046": {"task": ENV37C_TASK, "commit": ENV37C_COMMIT,
                         "sha256": "49b9ef823a42ade1928ca15a4b5228fdb90fc1f356ca4223991905449ee42349"},   # 48 — словарь колонок: `converted`, `revenue_rub` (markdown)
            "cell-047": {"task": ENV37C_TASK, "commit": ENV37C_COMMIT,
                         "sha256": "a651e28bb166a0e54583e23c671dbfc3bf30f93f854f94ae16161bb62acc1115"},   # 49 — чтение: `revenue_rub`, `day` — производная (код)
            "cell-051": {"task": ENV37C_TASK, "commit": ENV37C_COMMIT,
                         "sha256": "1aa341c9a77f776bec779b7777e30536f96e319613a3b05aa6c1d05c84c0bc6f"},   # 53 — проверка: `daily_cumulative(..., "converted")` (код)
            "cell-070": {"task": ENV37C_TASK, "commit": ENV37C_COMMIT,
                         "sha256": "dc74829d083829eda0293e50108683a346b4771274ad5fe58d49767f4521f301"},   # 72 — `cohort_effects(metric="converted")`: задание (код)
            "cell-071": {"task": ENV37C_TASK, "commit": ENV37C_COMMIT,
                         "sha256": "059e8a488891d146275eb9ddbf1d6605d3bf7c1fc190e464b81203e97d719e1a"},   # 73 — то же: решение (код)
            "cell-072": {"task": ENV37C_TASK, "commit": ENV37C_COMMIT,
                         "sha256": "d0ae0115c92a28b2ce3bb589bb69389931dbc8fe6370206d8d70bef7820efaec"},   # 74 — `converted` и истина из `data/truth.csv` (код)
        },
        "files": {
            "data/generate_data.py": {"task": ENV37C_TASK, "commit": ENV37C_COMMIT,
                                      "sha256": "492a32c7ecf519ae89333f99807a53d9162015df866db6c1663af22f15f0dc9f"},   # весь файл: схема, truth.csv, манифест
            "data/hotdeals_ab.csv": {"task": ENV37C_TASK, "commit": ENV37C_COMMIT,
                                     "sha256": "721715b59d2e70a6c72e4ccf72ea5a26da1d8be3b0447d72ce7e432836709d47"},   # 167861 × 6: `converted`, `revenue_rub` (int -> float64, значение то же)
            "data/manifest.json": {"task": ENV37C_TASK, "commit": ENV37C_COMMIT,
                                   "sha256": "66fd37f891a4c54028077e0500ed748c6753020eba58b9a0b8a1dfb7e5364c29"},       # новый: practice-data/1, data_seed=2027
            "data/truth.csv": {"task": ENV37C_TASK, "commit": ENV37C_COMMIT,
                               "sha256": "ed9aa68a6c05cbf39c651f6c255f2eb14b49f0bb3f73e09c8b10ba1d5945a8d4"},           # новый: длинный ключ, 12 ключей
        },
        # (id code-ячейки перевыполнения) -> счётчик исполнения после правки
        "exec": {
            "cell-009": 6,
            "cell-023": 14,
            "cell-032": 20,
            "cell-037": 23,
            "cell-039": 24,
            "q06-p4-aa-mcse": 26,
            "cell-042": 27,
            "cell-043": 28,
            "cell-044": 29,
            "cell-049": 31,
            "cell-050": 32,
            "cell-053": 34,
            "cell-054": 35,
            "cell-055": 36,
            "cell-057": 37,
            "cell-060": 38,
            "cell-061": 39,
            "cell-062": 40,
            "cell-063": 41,
            "cell-065": 42,
            "cell-066": 43,
            "cell-067": 44,
            "cell-073": 48,
            "cell-075": 49,
            "cell-076": 50,
            "cell-077": 51,
            "q06-p4-cohort": 52,
            "cell-080": 53,
            "cell-081": 54,
            "cell-082": 55,
            "cell-083": 56,
            "cell-086": 57,
            "q06-p4-ni-min": 58,
        },
    },
    "П7": {
        # П7 не входит ни в CORE_KEYS, ни в CALC_KEYS: критерии 1 и 4 его не покрывают, живость записи держит
        # защита слоя (как л14 у ENV-46), поэтому он регистрируется целиком.
        "cells": {
            "cell-006": {"task": ENV37C_TASK, "commit": ENV37C_COMMIT,
                         "sha256": "04827c290d484a935db67a5793d70ac4706908b37892d825447d528933dde914"},   # 6 — `clean_logs`: `ts` в UTC с Z (код)
            "cell-007": {"task": ENV37C_TASK, "commit": ENV37C_COMMIT,
                         "sha256": "e4fdc61f11825c72c09b8c035ebfc76d21fee90370629a5a122689799395274e"},   # 7 — проверка очистки: тот же момент UTC (код)
            "cell-010": {"task": ENV37C_TASK, "commit": ENV37C_COMMIT,
                         "sha256": "cbf9c85c5b279cbab43382aa0c1e51c5530f055019f1fd61c05c2c525d887641"},   # 10 — `user_table`: amount_rub, pre_revenue_rub_*, date (код)
            "cell-012": {"task": ENV37C_TASK, "commit": ENV37C_COMMIT,
                         "sha256": "bec287e3d4562496b2add29c859773c44a40a7b1041b51925c4eec27d05fdeb3"},   # 12 — имена `pre_revenue_rub_1/2` в прозе (markdown)
            "cell-013": {"task": ENV37C_TASK, "commit": ENV37C_COMMIT,
                         "sha256": "6032c48900489ccdb461abe33d7f9fbb01e3da64c83bd9c8d47020016f6356bb"},   # 13 — план длительности: `pre_revenue_rub_2` (код)
        },
        "files": {
            "data/assignments.csv": {"task": ENV37C_TASK, "commit": ENV37C_COMMIT,
                                     "sha256": "04d21cfaa302324385217bf57fe3842d274b1bd77b27a431c998df552741eed2"},     # `assign_date` -> `date`
            "data/events.csv": {"task": ENV37C_TASK, "commit": ENV37C_COMMIT,
                                "sha256": "77cab91bdcd9db13db5627a2d1cb02f7d8fb48beee5b93c85b0b3826d920ecc2"},          # `amount_rub`, `ts` в UTC с `Z` (тот же момент)
            "data/generate_data.py": {"task": ENV37C_TASK, "commit": ENV37C_COMMIT,
                                      "sha256": "053729785e4cd9c05575c756770ab7914a3dd740cf1d8d04d701e658df935997"},   # весь файл: схема, truth.csv, манифест
            "data/manifest.json": {"task": ENV37C_TASK, "commit": ENV37C_COMMIT,
                                   "sha256": "caaeb47305409a3db6333f5a8d50780e14c065265c5e674de26872230441a14c"},       # новый: practice-data/1, data_seed=4
            "data/pre_period.csv": {"task": ENV37C_TASK, "commit": ENV37C_COMMIT,
                                    "sha256": "ac3aec00309a3f008036f72ce049a55da97320749c26400a0b9af50dfceef798"},      # `pre_revenue_rub_1/2`
            "data/truth.csv": {"task": ENV37C_TASK, "commit": ENV37C_COMMIT,
                               "sha256": "52a6a7070c65135de61d49c55ae6b2d9979f5fd2aba124120ea0ed254cc591d3"},           # новый: длинный ключ, 11 ключей
        },
        # счётчики П7 не регистрируются: ни один критерий ноутбук П7 не проверяет, а запись файлов и ячеек
        # держит защита слоя (перевыполнение там ничего не «отмазывает»).
    },
}


def _pinned37c_cell_rec(key: str, cid):
    """Запись PINNED_EDITS_37C для ячейки practice.ipynb занятия key или None."""
    return PINNED_EDITS_37C.get(key, {}).get("cells", {}).get(cid or "")


def _pinned37c_file_rec(key: str, rel: str):
    """Запись PINNED_EDITS_37C для файла занятия (путь от папки занятия) или None."""
    return PINNED_EDITS_37C.get(key, {}).get("files", {}).get(rel)


def _pinned37c_exec_rec(key: str, cid):
    """Зарегистрированный счётчик исполнения ячейки занятия key (None — ячейка в записи перевыполнения не значится)."""
    return PINNED_EDITS_37C.get(key, {}).get("exec", {}).get(cid or "")


def _pinned37c_exec_ok(key: str, cid, value, pinned: bool = False) -> bool:
    """ENV-37c: счётчик исполнения ячейки — либо ровно зарегистрированный (ячейка перевыполнения), либо номер прогона
    записанной ячейки (её `source` заморожен по sha256, содержимое выводов проверяет правило ENV-09)."""
    if pinned:
        return True
    return cid is not None and _pinned37c_exec_rec(key, cid) == value


def _without_counters(outs):
    """`outputs` без счётчиков исполнения: `execution_count` внутри `execute_result` — номер прогона, не содержимое."""
    if isinstance(outs, dict):
        return {k: _without_counters(v) for k, v in outs.items() if k != "execution_count"}
    if isinstance(outs, list):
        return [_without_counters(v) for v in outs]
    return outs


def _pinned_calc_source_errors(key: str, cid, h_src: str, e_src: str) -> list[str]:
    """Правило source базовой code-ячейки в критерии 4: запись слоя ENV-37c (PINNED_EDITS_37C) или ENV-37d
    (PINNED_EDITS_37D) — принимается либо источник эффективной версии, либо ровно зарегистрированный sha256."""
    if h_src == e_src:
        return []
    rec = _pinned37c_cell_rec(key, cid) or _pinned37d_cell_rec(key, cid)
    if rec is None:
        return ["source изменён"]
    if _sha256(h_src.encode("utf-8")) == rec["sha256"]:
        return []
    return [f"source не совпадает с зарегистрированным {rec['task']} (sha256)"]


def _pinned37c_file_errors(key: str, folder: str, path: str, data: bytes, what: str) -> list[str]:
    """Файл записи ENV-37c (путь от папки занятия): принимается только зарегистрированный sha256 содержимого;
    иная правка (даже один байт) — красная сообщением правила записи (пустой список = норма)."""
    rec = _pinned37c_file_rec(key, path[len(folder) + 1:])
    if rec is not None and _sha256(data) == rec["sha256"]:
        return []
    tail = f" — не совпадает с зарегистрированным {rec['task']} (sha256)" if rec is not None else ""
    return [f"{key}: {what}: {path}{tail}"]


def _pinned_calc_file_errors(key: str, folder: str, path: str, data: bytes, what: str) -> list[str]:
    """Файл `data/` или README.md в критерии 5а: запись слоя ENV-37c (П4) или ENV-37d (П3) — зарегистрированный sha256;
    ENV-60 — README.md занятия в состоянии звена ENV-60 (следующего после ENV-37d / базы) проходит (живость звена держит
    `_pinned60_layer_errors`); вне записи — прежнее сообщение критерия."""
    rel = path[len(folder) + 1:]
    if _pinned60_lesson_file_ok(key, rel, data):
        return []
    if _pinned37c_file_rec(key, rel) is not None:
        return _pinned37c_file_errors(key, folder, path, data, what)
    if _pinned37d_file_rec(key, rel) is not None:
        return _pinned37d_file_errors(key, folder, path, data, what)
    return [f"{key}: {what}: {path}"]


def _pinned37c_layer_errors(base: str, head: Path = REPO, later_from: str = LATER_FROM,
                            late_nb: dict | None = None, late_files: dict | None = None,
                            only: str | None = None) -> list[str]:
    """Защита записи PINNED_EDITS_37C (слой ENV-37c, П2/П4/П7) на дереве head (пустой список = норма):
    (1) запись называет одну задачу ENV-37c и её коммит a0d778a: коммит достижим из later_from, новее базы, его тема —
        задача записи; в папке занятия он меняет ровно ноутбук и зарегистрированные файлы `data/`;
    (2) запись зарегистрировала ровно состояние своего коммита: sha256 `source` записанных ячеек, sha256 файлов и
        счётчики исполнения ячеек перевыполнения (`exec`) совпадают с записанными; коммит меняет source только
        записанных ячеек;
    (3) запись живая: на дереве каждая записанная ячейка отличается от базы и совпадает с зарегистрированным source;
        каждый записанный файл существует, совпадает с sha256 и (если он есть на базе) отличается от неё; новый файл
        на базе отсутствует; незарегистрированных правок в `data/` нет — ни новых файлов, ни изменённых.
    late_nb / late_files — подмена версии коммита в памяти (детекторы защиты); only — проверять только это занятие
    (подмену версии коммита относят к одному занятию, как `_text_layer_errors`)."""
    errors: list[str] = []
    if not _is_ancestor(base, ENV37C_COMMIT) or not _is_ancestor(ENV37C_COMMIT, later_from):
        return [f"коммит {ENV37C_COMMIT[:7]} задачи {ENV37C_TASK} не новее базы или недостижим из {later_from}"]
    subj = _git("log", "-1", "--format=%s", ENV37C_COMMIT).decode("utf-8").strip()
    if not _is_task(subj, ENV37C_TASK):
        errors.append(f"коммит {ENV37C_COMMIT[:7]} не относится к задаче {ENV37C_TASK} (тема «{subj}»)")
    for key in sorted(PINNED_EDITS_37C):
        if only is not None and key != only:
            continue
        rec = PINNED_EDITS_37C[key]
        cells, files = rec["cells"], rec["files"]
        tasks = {r["task"] for r in [*cells.values(), *files.values()]}
        commits = {r["commit"] for r in [*cells.values(), *files.values()]}
        if tasks != {ENV37C_TASK} or commits != {ENV37C_COMMIT}:
            errors.append(f"{key}: запись PINNED_EDITS_37C обязана называть задачу {ENV37C_TASK} и её коммит")
            continue
        folder = _folder(base, key)
        nb_rel = f"{folder}/practice.ipynb"
        full_files = {rel: f"{folder}/{rel}" for rel in files}
        changed = {p for p in _git("show", "--name-only", "--format=", ENV37C_COMMIT).decode("utf-8").splitlines()
                   if p.startswith(folder + "/")}
        extra = sorted(changed - {nb_rel} - set(full_files.values()))
        if extra:
            errors.append(f"{key}: {ENV37C_TASK}: коммит {ENV37C_COMMIT[:7]} меняет файлы вне записи: {extra}")
        for rel, full in sorted(full_files.items()):
            if full not in changed:
                errors.append(f"{key}: {ENV37C_TASK}: коммит {ENV37C_COMMIT[:7]} не меняет {rel} (запись мертва)")
                continue
            data = late_files.get(full) if late_files is not None and full in late_files else _show_bytes(ENV37C_COMMIT, full)
            if _sha256(data) != files[rel]["sha256"]:
                errors.append(f"{key}: {ENV37C_TASK}: зарегистрированный sha256 не совпадает с содержимым {rel} "
                              f"в коммите задачи {ENV37C_COMMIT[:7]}")
        if nb_rel not in changed:
            errors.append(f"{key}: {ENV37C_TASK}: коммит {ENV37C_COMMIT[:7]} не меняет ноутбук (запись мертва)")
            continue
        p_nb = _base_nb(f"{ENV37C_COMMIT}^", nb_rel)
        c_nb = late_nb if late_nb is not None else _base_nb(ENV37C_COMMIT, nb_rel)
        for i, (p, c) in enumerate(zip(p_nb["cells"], c_nb["cells"])):
            if p.get("source") == c.get("source"):
                continue
            cid = _cell_id(p)
            if (cid or f"#{i}") not in cells:
                errors.append(f"{key}: {ENV37C_TASK}: коммит {ENV37C_COMMIT[:7]} меняет source незаписанной "
                              f"ячейки {i} ({cid})")
        for cid, r in sorted(cells.items()):
            c, p = _pinned_cell(c_nb, cid), _pinned_cell(p_nb, cid)
            if c is None:
                errors.append(f"{key}: {ENV37C_TASK}: запись {cid}: ячейки нет в коммите {ENV37C_COMMIT[:7]}")
            elif p is not None and _src(p) == _src(c):
                errors.append(f"{key}: {ENV37C_TASK}: запись {cid} мертва: коммит {ENV37C_COMMIT[:7]} ячейку не меняет")
            elif _sha256(_src(c).encode("utf-8")) != r["sha256"]:
                errors.append(f"{key}: {ENV37C_TASK}: зарегистрированный sha256 не совпадает с source ячейки "
                              f"{cid} в коммите задачи {ENV37C_COMMIT[:7]}")
        for cid, value in sorted(rec.get("exec", {}).items()):
            c = _pinned_cell(c_nb, cid)
            if c is None or c.get("execution_count") != value:
                errors.append(f"{key}: {ENV37C_TASK}: зарегистрированный счётчик ячейки {cid} не совпадает "
                              f"с коммитом задачи {ENV37C_COMMIT[:7]}")
        t_nb, b_nb = _head_nb(head, nb_rel), _base_nb(base, nb_rel)
        if len(b_nb["cells"]) != len(t_nb["cells"]):
            errors.append(f"{key}: число ячеек изменено: {len(b_nb['cells'])} -> {len(t_nb['cells'])}")
        for cid, value in sorted(rec.get("exec", {}).items()):
            t = _pinned_cell(t_nb, cid)
            if t is None or t.get("execution_count") != value:
                errors.append(f"{key}: зарегистрированный счётчик ячейки {cid} на дереве не совпадает ({ENV37C_TASK})")
        seen_code = False
        for b, t in zip(b_nb["cells"], t_nb["cells"]):
            cid = _cell_id(b)
            first_code = not seen_code and b.get("cell_type") == "code"
            if b.get("cell_type") == "code":
                seen_code = True
            if cid in cells or b.get("source") == t.get("source"):
                continue
            # правка вне записи: вне записанных ячеек действуют прежние правила ENV-09 (числа в markdown, строка SEED
            # в первой code-ячейке, вне ядра ADR — ещё явный сид вызова)
            if b.get("cell_type") == t.get("cell_type") == "code":
                errors += [f"{key}: правка вне записи — ячейка {cid}: {m}"
                           for m in _code_source_errors(b, t, first_code, seed_calls=key not in ADR_CORE)]
            elif b.get("cell_type") == t.get("cell_type") == "markdown":
                if NUM.sub("#", _src(b)) != NUM.sub("#", _src(t)):
                    errors.append(f"{key}: правка вне записи — ячейка {cid}: source изменён вне чисел")
            else:
                errors.append(f"{key}: правка вне записи — ячейка {cid}: source изменён")
        for cid, r in sorted(cells.items()):
            t, b = _pinned_cell(t_nb, cid), _pinned_cell(b_nb, cid)
            if t is None or b is None:
                errors.append(f"{key}: запись {cid} ({ENV37C_TASK}): ячейка на дереве или на базе не найдена")
            elif _src(t) == _src(b):
                errors.append(f"{key}: запись {cid} ({ENV37C_TASK}) мертва: ячейка на дереве не отличается от базы")
            elif _sha256(_src(t).encode("utf-8")) != r["sha256"]:
                errors.append(f"{key}: запись {cid} ({ENV37C_TASK}): source на дереве не совпадает "
                              f"с зарегистрированным (sha256)")
        b_tree = _ls_tree(base, folder + "/")
        for rel, full in sorted(full_files.items()):
            path = Path(head) / full
            if not path.is_file():
                errors.append(f"{key}: запись {rel} ({ENV37C_TASK}) мертва: файла на дереве нет")
                continue
            data = path.read_bytes()
            if full in b_tree and _blob_oid(data) == b_tree[full]:
                errors.append(f"{key}: запись {rel} ({ENV37C_TASK}) мертва: файл на дереве не отличается от базы")
            elif _sha256(data) != files[rel]["sha256"]:
                errors.append(f"{key}: запись {rel} ({ENV37C_TASK}): sha256 на дереве не совпадает "
                              f"с зарегистрированным")
        known = set(full_files.values())
        for path in worktree_files(head):
            if not path.startswith(folder + "/data/"):
                continue
            if path in known:
                continue
            if path not in b_tree:
                errors.append(f"{key}: незарегистрированный {path}")
            elif _blob_oid(_head_bytes(head, path)) != b_tree[path]:
                errors.append(f"{key}: файл data/ изменён вне записи: {path}")
    return errors


# ------------------------------------------- слой ENV-37d: П1 и П3 на синтетике генератора (запись по sha256 содержимого)
# ENV-37d (reports/coder-ENV-37d-p1.md; коммит правок b382cd3): практика П1 переведена с датасета Online Retail II
# (UCI/Kaggle через kagglehub — сеть) на синтетический журнал заказов генератора `data/generate_data.py`
# (`data/events.csv`, 21 974 заказа; ключ истины длинным форматом `data/truth.csv`; `data/manifest.json` —
# practice-data/1) и перевыполнена; markdown-числа приведены к выводам ячеек (Q-INV-C), добавлена check-ячейка сверки
# истины с ключом (b7c1e2d4, после ячейки 46 — 51 -> 52 ячейки), README.md переписан под новые данные. Ядро расчётов
# не менялось: ЦПТ, дельта-метод и ДИ те же — менялись данные, чтение и числа в тексте.
# П1 и до слоя была под критериями 1–3 (`CORE_KEYS`, `COUNT_KEYS`) — в отличие от П6 в ENV-37b, которую слой поставил
# под правило впервые: критерий 1 краснел по П1 ровно тем, что меняет коммит (10 source, число ячеек, README.md,
# четыре новых файла `data/`, `metadata` всех 23 code-ячеек). Запись — по образцу PINNED_EDITS_37C (формат
# PINNED_EDITS_37B / PINNED_EDITS_46): допуск дан не задаче и не занятию, а ровно зарегистрированным
# состояниям содержимого — ячейка проходит только с зарегистрированным sha256 `source`, файл (README.md и `data/`) —
# только с зарегистрированным sha256 содержимого, счётчик исполнения — только зарегистрированный (`exec`).
# Два допуска представления, оба только для занятий записи:
# (а) перевыполнение шло вне Colab, а Colab при исполнении дописывает в `metadata` code-ячейки штампы времени
#     (`execution`: iopub/shell) — на дереве `metadata` code-ячейки равна базовой без этого ключа (`_colab_exec_dropped`,
#     флаг `exec_meta` в `_notebook_errors` и `_pinned_cell_errors`); теги `solution`, `cellView`, `source_hidden`
#     и всякий иной ключ — как на базе, иная правка `metadata` красная;
# (б) записанная новая ячейка (запись с якорем `after` — id базовой ячейки, после которой она вставлена): базовые
#     ячейки сравниваются с деревом после её изъятия (проекция), а сама она — ровно одна, сразу после якоря, с
#     зарегистрированным sha256 `source`, счётчиком `exec` и типом/metadata коммита задачи. Пропавшую новую ячейку
#     критерий 1 не видит (дерево как база — нетронутая копия базы проходит, как прежде) — её ловит защита записи.
# Вне записи — прежние правила: ENV-09 для ячеек (outputs, строка SEED, числа markdown), файл вне записи равен базе,
# новый файл без записи — «новый файл», незарегистрированная новая ячейка — «число ячеек изменено». Мёртвая запись,
# пропавший файл и смещённая новая ячейка — красные (`_pinned37d_layer_errors`). Допуск назван в ADR 0042, дополнение
# «Слой ENV-37d» (решение ведущего 2026-12-16) строкой:
# ENV-37d: П1 — синтетика генератора (`data/events.csv`, `truth.csv`, `manifest.json`) и числа по выводам, регистрация по sha256; ядро расчётов не менялось (кроме чисел в тексте)
# ENV-37d в П3 (запись "П3", коммит ENV37D_P3_COMMIT): практика переведена с данных Rossmann (kagglehub, сеть) на синтетику
# генератора `data/generate_data.py` (summer_gap, ρ = 0.7, сид 2042; `data/sales.csv`, `stores.csv`, ключ истины
# `truth_pilot.csv`, `manifest.json` — practice-data/1) и перевыполнена; markdown-числа приведены к выводам генератора
# (`reports/coder-ENV-37d-p3.md`). П3 — ядро расчётов INV-13 (критерии 4, 5а, 5б, 5в), не ядро ADR 0036. Записаны 30 ячеек
# по sha256 `source` (9 code, 21 markdown; новых ячеек нет, счётчики и metadata не менялись — записи `exec` нет), 6 файлов
# по sha256 (README.md и пять `data/`) и 2 удаления (`deleted`: внешние `data/generate_pilots.py`, `data/pilot_stores.csv`).
# Слой ENV-36 (cda1293, истина пилота в `truth_pilot.csv`) снят: все четыре его состояния переписаны или удалены, запись
# `PINNED_EDITS_36` удалена. Критерий 4 сверяет дерево с версией коммита записи (`_effective_nb`), 5а принимает новые CSV
# и README по sha256 и не считает удалением зарегистрированное удаление, 5б/5в — новый генератор по sha256 (правило AST
# и эквивалентность к старому генератору неприменимы; дерево со старым генератором базы проверяется, как прежде).
# Допуск назван в ADR 0042 строкой:
# ENV-37d: П3 — синтетика (`sales.csv`, `stores.csv`, `truth_pilot.csv`, `manifest.json`, `generate_data.py`), удалены внешние `generate_pilots.py`/`pilot_stores.csv`; текст и числа переведены на выводы генератора (summer_gap, ρ=0.7, сид 2042), регистрация по sha256
# Защита записи — test_env37d_pinned_layer_guards (П1), test_env37d_p3_layer_guards (П3); детекторы — test_neg_env37d_pinned_detectors,
# test_neg_env37d_p3_detectors.
ENV37D_TASK = "ENV-37d"
ENV37D_COMMIT = "b382cd3662aee6f11017286bdfffde0a0666bab6"        # П1: синтетика генератора и числа из выводов
ENV37D_P3_COMMIT = "2429754eaa642985d43b873ffa1a25f0a2483ff2"     # П3: синтетика summer_gap/ρ0.7/2042, текст и числа по выводам
ENV37D_COMMITS = {"П1": ENV37D_COMMIT, "П3": ENV37D_P3_COMMIT}   # одна задача — у каждого занятия свой коммит правок
ENV37D_ADR = "docs/decisions/0042-core-text-edit-layer.md"
ENV37D_ADR_LINE = "ENV-37d: П1 — синтетика генератора (`data/events.csv`, `truth.csv`, `manifest.json`) и числа по выводам, регистрация по sha256; ядро расчётов не менялось (кроме чисел в тексте)"
ENV37D_P3_ADR_LINE = "ENV-37d: П3 — синтетика (`sales.csv`, `stores.csv`, `truth_pilot.csv`, `manifest.json`, `generate_data.py`), удалены внешние `generate_pilots.py`/`pilot_stores.csv`; текст и числа переведены на выводы генератора (summer_gap, ρ=0.7, сид 2042), регистрация по sha256"
PINNED_EDITS_37D = {
    "П1": {
        # id ячейки practice.ipynb -> {task, commit, sha256 `source` после правки}; у новой ячейки ещё `after` — id
        # базовой ячейки, после которой коммит её вставил. В комментариях: индекс на базе -> на дереве.
        "cells": {
            "56ae67ad": {"task": ENV37D_TASK, "commit": ENV37D_COMMIT, "sha256": "18570f56668b35a8b927fc9d48883866d558e1e7b0df8c86d38660bc5038651e"},   # 0 -> 0 — введение: выручка и данные практики вместо «реальных»
            "ce6c2ef1": {"task": ENV37D_TASK, "commit": ENV37D_COMMIT, "sha256": "f23f46c20ea2c3b533e3d2f8b31bc63d76b2d2713512446da640326defe7a58a"},   # 3 -> 3 — «Данные: заказы интернет-магазина»: журнал `events.csv` и ключ `truth.csv` вместо Online Retail II
            "f6c1c69c": {"task": ENV37D_TASK, "commit": ENV37D_COMMIT, "sha256": "cdfe49d2b1a52a22c2148fd165a7e209e63f227992c85bb1399243c68e49de4c"},   # 4 -> 4 — чтение `data/events.csv` вместо скачивания через kagglehub (код)
            "48d3e450": {"task": ENV37D_TASK, "commit": ENV37D_COMMIT, "sha256": "78a8138d5ce4e8cdf8ee74abcc3617a4c557d5cc1f56eef43dedc8a47fc4d465"},   # 5 -> 5 — событие — заказ (клиент, сумма заказа); чистить нечего
            "9ad9b791": {"task": ENV37D_TASK, "commit": ENV37D_COMMIT, "sha256": "4c259c94038393b04c18caad60a01fdcf9b85ba54e03e94b63dd306ce4751e94"},   # 6 -> 6 — `orders` из журнала (`amount_rub` -> `order_value`) вместо агрегации позиций (код)
            "1d8542b1": {"task": ENV37D_TASK, "commit": ENV37D_COMMIT, "sha256": "f5e11dad61f293b21a230d4b5b9ff4acdc1e2b003766c76bea1a17095070662d"},   # 7 -> 7 — клиенты журнала — генеральная совокупность
            "a415c4e4": {"task": ENV37D_TASK, "commit": ENV37D_COMMIT, "sha256": "1546688df3792fcc105478df560562a94e0a81787d03f1f33d852908046b004d"},   # 11 -> 11 — «на выручке с тяжёлым хвостом», «Задание 1. ЦПТ на выручке»
            "93ed60a5": {"task": ENV37D_TASK, "commit": ENV37D_COMMIT, "sha256": "53ad7941cc317d0893c9fdd34bbf465cd1906b05a867125382637a7063df607e"},   # 27 -> 27 — покрытие uplift выручки при n = 200: 0.86 -> 0.91 (по выводам)
            "b7c1e2d4": {"task": ENV37D_TASK, "commit": ENV37D_COMMIT, "sha256": "f337d7d4c4ee325a1ea83ac0830a265f15efbc63d32f531f4907eb0a9a19c894", "after": "307534c2"},   # — -> 47 — новая check-ячейка: сверка истины с ключом `data/truth.csv` (код)
            "13474c68": {"task": ENV37D_TASK, "commit": ENV37D_COMMIT, "sha256": "938433cde4ea268e03041cc36c00d9ee48cdac6c579c63cb36111be810abeb9e"},   # 47 -> 48 — iid-интервал «примерно в половине случаев», 0.89 / 0.94 (по выводам)
            "c2a5946a": {"task": ENV37D_TASK, "commit": ENV37D_COMMIT, "sha256": "a228e2c3185829dac7bf4f3d4f6c74a57b435d9cad4248bbe395fc6b909c1b86"},   # 50 -> 51 — вывод 3 (около 40% / 50%) и источник 7 — генератор
        },
        # путь от папки занятия -> {task, commit, sha256 содержимого}
        "files": {
            "README.md": {"task": ENV37D_TASK, "commit": ENV37D_COMMIT, "sha256": "5c509389f6940722d8c389ed2d522b7adbb692ab0ec9e0631a000d2bad8e9b87"},   # обзор и «Материалы»: синтетический журнал вместо Online Retail II
            "data/events.csv": {"task": ENV37D_TASK, "commit": ENV37D_COMMIT, "sha256": "0cf0e31af751a448b61ec2ffda7779e0a4fee78ec53b9c7cd84b8dc3917577cd"},   # новый: журнал заказов, 21 974 строк
            "data/generate_data.py": {"task": ENV37D_TASK, "commit": ENV37D_COMMIT, "sha256": "229e033b2fdb800e3fc5cf4b64b920efe9bd007b4d0a7001f4130601e3f1f00c"},   # новый: генератор practice-data/1 (целиком)
            "data/manifest.json": {"task": ENV37D_TASK, "commit": ENV37D_COMMIT, "sha256": "302be4db818ffacf9b676b25dc4b5eb2a4782dd9468e45aac2138523022f02d3"},   # новый: practice-data/1, sha256 событий и ключа
            "data/truth.csv": {"task": ENV37D_TASK, "commit": ENV37D_COMMIT, "sha256": "1565fa389748f0fb5e29433f56a4add7621fa4f8d776ed5301ae984f7b5fb7b1"},   # новый: ключ истины длинным форматом, 23 строки
        },
        # id code-ячейки -> счётчик исполнения после перевыполнения. Относительно базы сдвинулся ровно один счётчик
        # (83421133: 23 -> 24 — после вставленной ячейки); у новой ячейки b7c1e2d4 счётчик 23. Сдвинутый счётчик
        # проходит только зарегистрированный.
        "exec": {
            "89272486": 4, "6138f219": 8, "1933f548": 11, "622c710a": 12, "e3e29303": 13, "9c74afc7": 16,
            "d79cb20d": 17, "a21ae15c": 18, "307534c2": 22, "83421133": 24, "b7c1e2d4": 23,
        },
    },
    "П3": {
        # practice.ipynb П3: коммит ENV-37d перевёл практику с данных Rossmann (kagglehub, сеть) на синтетику
        # `data/generate_data.py` (summer_gap, ρ = 0.7, сид 2042) и перевыполнен; текст и числа — по выводам генератора
        # (`reports/coder-ENV-37d-p3.md`). 30 ячеек: 9 code, 21 markdown; новых ячеек нет, счётчики исполнения и
        # metadata не менялись (записи `exec` нет). В комментариях: индекс ячейки в ноутбуке.
        "cells": {
            "cell-000": {"task": ENV37D_TASK, "commit": ENV37D_P3_COMMIT, "sha256": "087c54c66d984faf063b35c06dc5222f9745df80f073273288e1402ea82900f5"},   # 0 — титул: данные практики — синтетика генератора
            "cell-003": {"task": ENV37D_TASK, "commit": ENV37D_P3_COMMIT, "sha256": "a03810dc8c5922f2bff236979a1c3a8bf1f8d6a2631e2a7282ebf8bd4085bdc5"},   # 3 — легенда: история продаж синтетическая, её порождает `data/generate_data.py`
            "cell-006": {"task": ENV37D_TASK, "commit": ENV37D_P3_COMMIT, "sha256": "4ebb66c5668c0885ca9407dc96af5c152452343bdcc744c40dc0fba4398d849c"},   # 6 — чтение `sales.csv` и `stores.csv` локально либо из репозитория вместо kagglehub (код)
            "cell-008": {"task": ENV37D_TASK, "commit": ENV37D_P3_COMMIT, "sha256": "72f8d0c5f56554d02fa6e9d5a7f89d1a3673e7bb7ba8c762132ced9d730cc47a"},   # 8 — тепловая карта открытых дней store × week (код)
            "cell-011": {"task": ENV37D_TASK, "commit": ENV37D_P3_COMMIT, "sha256": "11be67f4b8d3ca634ad59d774b13ba6fa4451181e9aa794a9b46674a70080c42"},   # 11 — решение: отбор устойчивых магазинов `good_stores` (код)
            "cell-012": {"task": ENV37D_TASK, "commit": ENV37D_P3_COMMIT, "sha256": "d3f31a0f598b1c8ea05d7c28be995d535526757bb23f27256e9f1336103bc588"},   # 12 — проверка: остаётся 855 магазинов (код)
            "cell-014": {"task": ENV37D_TASK, "commit": ENV37D_P3_COMMIT, "sha256": "6ca72ed8faa9a73cb3f01de74c7ced2696366c420618c8c21fe55b3ed53aa9d6"},   # 14 — выручка и покупатели по неделям, ICC (код)
            "cell-015": {"task": ENV37D_TASK, "commit": ENV37D_P3_COMMIT, "sha256": "cbb992dc0dd214d9fb52bcefa106e027234c7c9049cd4628c65fcb5c1a27f3e5"},   # 15 — ICC по выводам
            "cell-021": {"task": ENV37D_TASK, "commit": ENV37D_P3_COMMIT, "sha256": "553c43f18ab1fb561bf9c345b8305eba5908df85209ccf3e7e869d23251e8ecf"},   # 22 — ложные срабатывания t-теста по магазино-дням (по выводам)
            "cell-029": {"task": ENV37D_TASK, "commit": ENV37D_P3_COMMIT, "sha256": "527e956dd1eea3d21a6c4ed90136c794ed0ee819a7f2b8ee1a0715fb108ce9d8"},   # 30 — выигрыш от учёта предпериода (по выводам)
            "cell-031": {"task": ENV37D_TASK, "commit": ENV37D_P3_COMMIT, "sha256": "54d434ab7b5a7ff19ad95cc445f4e425054bd01a4994df5292258161c9155427"},   # 32 — завышение разброса и MDE (по выводам)
            "cell-039": {"task": ENV37D_TASK, "commit": ENV37D_P3_COMMIT, "sha256": "90aa4b8f610d401eaee0e4b0a1e17a2f4292da9b83c1e627b93ec5473f90e7c0"},   # 40 — MDE от числа недель (по выводам)
            "cell-040": {"task": ENV37D_TASK, "commit": ENV37D_P3_COMMIT, "sha256": "e3d854ccdedc04ddfccfcf77fe876395275135703ae5752efc974bf2abbe5b98"},   # 41 — заголовок «Первая волна»
            "cell-041": {"task": ENV37D_TASK, "commit": ENV37D_P3_COMMIT, "sha256": "0b14a262b26d6722dd38e686fa299c4f187e5008848a59cdb83e8cca8257b905"},   # 42 — первая волна: пул и пары из паспорта магазинов (код)
            "cell-046": {"task": ENV37D_TASK, "commit": ENV37D_P3_COMMIT, "sha256": "f22865e13a5479e0080c4b980281f4acf226a4ea6810bed899294ac3b55c3ea0"},   # 47 — эффект первой волны: +2.87% (по выводам)
            "cell-053": {"task": ENV37D_TASK, "commit": ENV37D_P3_COMMIT, "sha256": "d4a1dcb644c6feb6906e6c7dad1d32ebee59669ebb2b618db01e43655aeea220"},   # 54 — механизм эффекта: чек и трафик (по выводам)
            "cell-059": {"task": ENV37D_TASK, "commit": ENV37D_P3_COMMIT, "sha256": "81ad08468979ff9b331ca49a2618f1370c2a5be73d6f6e16bb923f7d56a05879"},   # 60 — порог 2.00% внутри интервала (по выводам)
            "cell-064": {"task": ENV37D_TASK, "commit": ENV37D_P3_COMMIT, "sha256": "ab63ef144a1cc2052e44b564bebaca4f2b3be0da66b4700917968cb8e5b10ea6"},   # 65 — «Сравним ответы»
            "cell-066": {"task": ENV37D_TASK, "commit": ENV37D_P3_COMMIT, "sha256": "202495124b514a08f0f2f4e458cefa798c37c32ebe62646e3a8e95e09002cf71"},   # 68 — вторая волна: бизнес-лист директора (код)
            "cell-071": {"task": ENV37D_TASK, "commit": ENV37D_P3_COMMIT, "sha256": "8bb9e7b75d36d5230b205c4bb708dfd4ae29a141e7ac9b76ce5ec214da4f76e7"},   # 73 — список директора: +6.60% и прошлый год (по выводам)
            "cell-073": {"task": ENV37D_TASK, "commit": ENV37D_P3_COMMIT, "sha256": "c9b4abd7933e91c4b472715ff8289a403a24287dc775a0c121dc5e0be31543a4"},   # 75 — летний пик в списке директора, DiD
            "cell-078": {"task": ENV37D_TASK, "commit": ENV37D_P3_COMMIT, "sha256": "81ef4611ebbfa56b3a1dd26495c3edbbd8f1b92c162e76310b8ed5e167b8bfd7"},   # 81 — мэтчинг: +6.60% -> +3.68% (по выводам)
            "cell-080": {"task": ENV37D_TASK, "commit": ENV37D_P3_COMMIT, "sha256": "25079beca22ca3cdaf46b1d8dcdac3b573fc4ecae93cc080cfc78fa4d0b4fa59"},   # 83 — что видно в таблице
            "cell-085": {"task": ENV37D_TASK, "commit": ENV37D_P3_COMMIT, "sha256": "2ac64be993a23c2133680665eab1871e0eabaecbec17860818329562e4038899"},   # 88 — проверка PSI и паспорт магазинов для AUC (код)
            "cell-086": {"task": ENV37D_TASK, "commit": ENV37D_P3_COMMIT, "sha256": "27d6ab275c7f67bb08dd88298f70d7d2d5b37947431f3b7eb138c97785b99c60"},   # 90 — AUC 0.47 против списка директора (по выводам)
            "cell-088": {"task": ENV37D_TASK, "commit": ENV37D_P3_COMMIT, "sha256": "49da54d9ee918a6d6f4f85dc5a14469210f825c7e1206e6321b7913a8e7d1b36"},   # 92 — случайный AUC на 80 магазинах (по выводам)
            "cell-094": {"task": ENV37D_TASK, "commit": ENV37D_P3_COMMIT, "sha256": "212bad03e69a94d2a81169c4567f7d679411f9109cdb41de83330a17d20a3ce8"},   # 98 — оценка и реальность при s = 30% (по выводам)
            "cell-098": {"task": ENV37D_TASK, "commit": ENV37D_P3_COMMIT, "sha256": "322521f784debcaa2329735f08b2e4fad05719384944f5dce99269abf91fe49f"},   # 102 — проверка: перенос эффекта на сеть (код)
            "cell-099": {"task": ENV37D_TASK, "commit": ENV37D_P3_COMMIT, "sha256": "e25de0574694286cb8ee46ed1e10050a64e79ed4b64c0fa329d246c895cbc42d"},   # 103 — перевзвешивание: 2.87% -> 2.66% (по выводам)
            "cell-103": {"task": ENV37D_TASK, "commit": ENV37D_P3_COMMIT, "sha256": "68917498cb9ac2853b55d4cbd9c486d30fbae1b2eab5e51bea7164d5fb7ad639"},   # 107 — «Что решаем»
        },
        # путь от папки занятия -> {task, commit, sha256 содержимого}
        "files": {
            "README.md": {"task": ENV37D_TASK, "commit": ENV37D_P3_COMMIT, "sha256": "01002554b36daa9fa05b263679b391ea8476b8ad375fae42ca0b2e306cbd42fc"},   # переписан под синтетику генератора
            "data/generate_data.py": {"task": ENV37D_TASK, "commit": ENV37D_P3_COMMIT, "sha256": "c19bfbb4ac0a9263af07ac6f08cd33b44f88e5dee8bcfbe2a7b7d5b49c2b4b52"},   # новый: генератор practice-data/1 (summer_gap, ρ = 0.7, сид 2042)
            "data/manifest.json": {"task": ENV37D_TASK, "commit": ENV37D_P3_COMMIT, "sha256": "32c2b03dfdd9b9ddf5a4fbd748780bc3d82af3031bc334d1852b72f08484dffd"},   # новый: practice-data/1, sha256 данных и ключа
            "data/sales.csv": {"task": ENV37D_TASK, "commit": ENV37D_P3_COMMIT, "sha256": "6b8abb63fe1dc8d9443e555288e3d61f87847e8f2efb532fb5c5a144ce418535"},   # новый: журнал продаж, 845 696 строк
            "data/stores.csv": {"task": ENV37D_TASK, "commit": ENV37D_P3_COMMIT, "sha256": "9e66f5a323bb725567ca8081e045c8ffd296745d33e37e36417416b8fce84240"},   # новый: паспорт 1 115 магазинов
            "data/truth_pilot.csv": {"task": ENV37D_TASK, "commit": ENV37D_P3_COMMIT, "sha256": "2b26ec7117607d701661c39cf2e93e0a5c2a883c92c98bf0f4ee22967ece179a"},   # новый: ключ истины длинным форматом, 2 572 строк (на базе нет; версия ENV-36 переписана)
        },
        # файлы (пути от папки занятия), удалённые коммитом задачи: должны быть на базе, отсутствовать в коммите и на дереве
        "deleted": ["data/generate_pilots.py", "data/pilot_stores.csv"],
    },
}
# Генератор записи ENV-37d (на базе его нет) и файлы, которые он обязан воспроизвести: критерии 5б/5в проверяют его по
# sha256, пока он есть на дереве; дерево со старым генератором базы (`GENERATORS`, `data/generate_pilots.py`) критерии
# 5б/5в проверяют, как прежде.
PINNED_GENERATORS_37D = {"П3": "data/generate_data.py"}
PINNED_GENERATOR_OUTPUTS_37D = ("data/sales.csv", "data/stores.csv", "data/truth_pilot.csv", "data/manifest.json")


def _pinned37d_commit(key: str) -> str:
    """Коммит задачи ENV-37d, которым правилось занятие key (одна задача — у каждого занятия свой коммит)."""
    return ENV37D_COMMITS[key]


def _pinned37d_new_cells(key: str) -> dict:
    """Записанные новые ячейки ENV-37d занятия key: {id: запись} — записи `cells` с якорем `after` (id базовой ячейки,
    после которой коммит задачи вставил новую; на базе её нет)."""
    return {cid: r for cid, r in PINNED_EDITS_37D.get(key, {}).get("cells", {}).items() if "after" in r}


def _pinned37d_cell_rec(key: str, cid):
    """Запись PINNED_EDITS_37D для ячейки practice.ipynb занятия key или None (и для новой ячейки записи)."""
    return PINNED_EDITS_37D.get(key, {}).get("cells", {}).get(cid or "")


def _pinned37d_file_rec(key: str, rel: str):
    """Запись PINNED_EDITS_37D для файла rel (путь от папки занятия) или None."""
    return PINNED_EDITS_37D.get(key, {}).get("files", {}).get(rel)


def _pinned37d_deleted(key: str) -> list:
    """Файлы занятия key (пути от папки занятия), удалённые коммитом задачи по записи `deleted`."""
    return list(PINNED_EDITS_37D.get(key, {}).get("deleted", []))


def _pinned37d_exec_rec(key: str, cid):
    """Зарегистрированный счётчик исполнения ячейки занятия key (None — ячейка в записи перевыполнения не значится)."""
    return PINNED_EDITS_37D.get(key, {}).get("exec", {}).get(cid or "")


def _pinned37d_exec_ok(key: str, cid, value) -> bool:
    """ENV-37d: счётчик исполнения ячейки проходит, только если он зарегистрирован (`exec`) и совпадает в точности."""
    rec = _pinned37d_exec_rec(key, cid)
    return rec is not None and rec == value


def _colab_exec_dropped(b_meta, h_meta) -> bool:
    """ENV-37d, допуск представления: `metadata` ячейки на дереве (h_meta) равна базовой (b_meta) без штампов
    исполнения Colab — ключа `execution` (словарь меток времени iopub/shell), который Colab дописывает при исполнении,
    а перевыполнение вне Colab не пишет. Всё остальное — теги `solution`, `cellView`, `source_hidden`, любой иной
    ключ — по-прежнему равно базе."""
    return (isinstance(b_meta, dict) and isinstance(b_meta.get("execution"), dict)
            and h_meta == {k: v for k, v in b_meta.items() if k != "execution"})


def _pinned37d_file_errors(key: str, folder: str, path: str, data: bytes, what: str) -> list[str]:
    """Файл записи ENV-37d (путь от папки занятия): принимается только зарегистрированный sha256 содержимого;
    иная правка (даже один байт) — красная сообщением правила записи (пустой список = норма)."""
    rec = _pinned37d_file_rec(key, path[len(folder) + 1:])
    if rec is not None and _sha256(data) == rec["sha256"]:
        return []
    tail = f" — не совпадает с зарегистрированным {rec['task']} (sha256)" if rec is not None else ""
    return [f"{key}: {what}: {path}{tail}"]


def _at_anchor(ids: list, cid, after) -> bool:
    """Ячейка cid в списке id ячеек встречается ровно один раз и стоит сразу после ячейки after."""
    return ids.count(cid) == 1 and ids.index(cid) > 0 and ids[ids.index(cid) - 1] == after


def _pinned37d_new_cell_errors(tag: str, key: str, rel: str, h_nb: dict, new: dict) -> list[str]:
    """Записанные новые ячейки ENV-37d на дереве (пустой список = норма): ячейка встречается ровно один раз и стоит
    сразу после ячейки-якоря записи; тип, `metadata` и прочие ключи, кроме `outputs` и счётчика, равны коммиту задачи;
    `source` — ровно зарегистрированный sha256; счётчик — зарегистрированный (`exec`). Пропавшую новую ячейку критерий 1
    не видит (дерево выглядит как база и проходит, как прежде) — её ловит защита записи `_pinned37d_layer_errors`."""
    errs: list[str] = []
    sha, sha7 = _pinned37d_commit(key), _pinned37d_commit(key)[:7]
    ref_nb = _base_nb(sha, rel)
    ids = [_cell_id(c) for c in h_nb["cells"]]
    for cid, rec in sorted(new.items()):
        if ids.count(cid) == 0:
            continue
        label = f"{tag}: запись {cid}"
        h, ref = _pinned_cell(h_nb, cid), _pinned_cell(ref_nb, cid)
        if not _at_anchor(ids, cid, rec["after"]):
            errs.append(f"{label}: новая ячейка встречается {ids.count(cid)} раз(а) или стоит не после {rec['after']}")
            continue
        if ref is None:
            errs.append(f"{label}: новой ячейки нет в коммите задачи {sha7}")
            continue
        errs += [f"{label}: {k} изменён" for k in sorted(set(ref) | set(h))
                 if k not in ("outputs", "source", "execution_count") and ref.get(k) != h.get(k)]
        if _sha256(_src(h).encode("utf-8")) != rec["sha256"]:
            errs.append(f"{label}: source не совпадает с зарегистрированным {ENV37D_TASK} (sha256)")
        if h.get("execution_count") != _pinned37d_exec_rec(key, cid):
            errs.append(f"{label}: execution_count не совпадает с зарегистрированным {ENV37D_TASK}")
    return errs


def _pinned37d_layer_errors(base: str, head: Path = REPO, later_from: str = LATER_FROM,
                            late_nb: dict | None = None, late_files: dict | None = None,
                            only: str | None = None) -> list[str]:
    """Защита записи PINNED_EDITS_37D (слой ENV-37d: П1, П3) на дереве head (пустой список = норма):
    (1) запись занятия называет одну задачу ENV-37d и её коммит (ENV37D_COMMITS): коммит достижим из later_from, новее
        базы, его тема — задача записи; в папке занятия он меняет ровно ноутбук и файлы записи (README.md и `data/`)
        и удаляет ровно файлы записи `deleted` (П3: внешние `data/generate_pilots.py`, `data/pilot_stores.csv`; у П1
        удалений нет);
    (2) запись зарегистрировала ровно состояние своего коммита: sha256 `source` записанных ячеек, sha256 файлов и
        счётчики исполнения (`exec`) совпадают с записанными; относительно родителя коммит меняет `source` только
        в записанных ячейках, вставляет ровно записанные новые ячейки после своих якорей (на базе и у родителя их нет),
        у code-ячеек снимает только штампы исполнения Colab (`_colab_exec_dropped`), счётчики меняет только по записи
        `exec`, прочие ключи ячеек — как у родителя;
    (3) запись живая: на дереве каждая записанная ячейка отличается от базы и совпадает с зарегистрированным `source`;
        каждая новая — ровно одна после своего якоря, с типом/`metadata` коммита задачи и зарегистрированными `source`
        и счётчиком; каждый записанный файл существует, совпадает с sha256 и отличается от базы (новые на базе
        отсутствуют); каждый файл `deleted` был на базе и на дереве отсутствует; счётчики `exec` на дереве совпадают;
        число базовых ячеек на дереве равно базе; в `data/` нет незарегистрированных файлов — ни новых, ни изменённых.
    late_nb / late_files — подмена версии коммита в памяти (детекторы защиты); only — проверять только это занятие."""
    errors: list[str] = []
    for key in sorted(PINNED_EDITS_37D):
        if only is not None and key != only:
            continue
        task, sha = ENV37D_TASK, _pinned37d_commit(key)
        sha7 = sha[:7]
        if not _is_ancestor(base, sha) or not _is_ancestor(sha, later_from):
            return [f"коммит {sha7} задачи {task} не новее базы или недостижим из {later_from}"]
        subj = _git("log", "-1", "--format=%s", sha).decode("utf-8").strip()
        if not _is_task(subj, task):
            errors.append(f"коммит {sha7} не относится к задаче {task} (тема «{subj}»)")
        rec = PINNED_EDITS_37D[key]
        cells, files, execs = rec["cells"], rec["files"], rec.get("exec", {})
        new = _pinned37d_new_cells(key)
        if ({r["task"] for r in [*cells.values(), *files.values()]} != {task}
                or {r["commit"] for r in [*cells.values(), *files.values()]} != {sha}):
            errors.append(f"{key}: запись PINNED_EDITS_37D обязана называть задачу {task} и её коммит {sha7}")
            continue
        folder = _folder(base, key)
        nb_rel = f"{folder}/practice.ipynb"
        b_tree = _ls_tree(base, folder + "/")
        full_files = {rel: f"{folder}/{rel}" for rel in files}
        full_deleted = {rel: f"{folder}/{rel}" for rel in _pinned37d_deleted(key)}
        if len(set(full_deleted.values())) != len(full_deleted) or set(full_deleted) & set(files):
            errors.append(f"{key}: {task}: запись `deleted` дублирует пути или пересекается с файлами записи")
        status: dict[str, str] = {}
        for line in _git("show", "--name-status", "--format=", sha).decode("utf-8").splitlines():
            parts = line.split("\t")
            if len(parts) == 2:
                status[parts[1]] = parts[0][:1]
        changed = {p for p in status if p.startswith(folder + "/")}
        removed = {p for p, s in status.items() if s == "D"}
        extra = sorted(changed - {nb_rel} - set(full_files.values()) - set(full_deleted.values()))
        if extra:
            errors.append(f"{key}: {task}: коммит {sha7} меняет файлы вне записи: {extra}")
        for rel, full in sorted(full_files.items()):
            if full not in changed or full in removed:
                errors.append(f"{key}: {task}: коммит {sha7} не меняет {rel} (запись мертва)")
                continue
            data = late_files.get(full) if late_files is not None and full in late_files \
                else _show_bytes(sha, full)
            if _sha256(data) != files[rel]["sha256"]:
                errors.append(f"{key}: {task}: зарегистрированный sha256 не совпадает с содержимым {rel} "
                              f"в коммите задачи {sha7}")
        for rel, full in sorted(full_deleted.items()):
            if full not in b_tree:
                errors.append(f"{key}: {task}: запись удаления {rel} мертва: на базе файла нет")
            elif full not in removed:
                errors.append(f"{key}: {task}: коммит {sha7} не удаляет {rel} (запись мертва)")
        if nb_rel not in changed:
            errors.append(f"{key}: {task}: коммит {sha7} не меняет ноутбук (запись мертва)")
            continue
        b_nb, p_nb = _base_nb(base, nb_rel), _base_nb(f"{sha}^", nb_rel)
        c_nb = late_nb if late_nb is not None else _base_nb(sha, nb_rel)
        b_ids, p_ids, c_ids = ([_cell_id(c) for c in nb["cells"]] for nb in (b_nb, p_nb, c_nb))
        # (2) коммит относительно родителя
        for cid, r in sorted(new.items()):
            if cid in b_ids or cid in p_ids:
                errors.append(f"{key}: {task}: запись {cid} названа новой, но ячейка есть на базе "
                              f"или у родителя коммита {sha7}")
            if not _at_anchor(c_ids, cid, r["after"]):
                errors.append(f"{key}: {task}: коммит {sha7} вставляет новую ячейку {cid} не после {r['after']}")
        kept = [c for c in c_nb["cells"] if _cell_id(c) not in new]
        if len(p_nb["cells"]) != len(kept):
            errors.append(f"{key}: {task}: коммит {sha7} меняет число базовых ячеек: "
                          f"{len(p_nb['cells'])} -> {len(kept)}")
        for i, (p, c) in enumerate(zip(p_nb["cells"], kept)):
            cid = _cell_id(p)
            if _cell_id(c) != cid:
                errors.append(f"{key}: {task}: коммит {sha7}: ячейка {i}: id изменён ({cid} -> {_cell_id(c)})")
                continue
            for k in sorted(set(p) | set(c)):
                if k not in ("outputs", "source", "execution_count") and p.get(k) != c.get(k) \
                        and not (k == "metadata" and _colab_exec_dropped(p.get("metadata"), c.get("metadata"))):
                    errors.append(f"{key}: {task}: коммит {sha7} меняет ячейку {i} ({cid}) сверх source, "
                                  f"outputs, счётчика и штампов исполнения: {k}")
            if p.get("execution_count") != c.get("execution_count") \
                    and _pinned37d_exec_rec(key, cid) != c.get("execution_count"):
                errors.append(f"{key}: {task}: коммит {sha7} меняет счётчик ячейки {cid} вне записи exec")
            if p.get("source") != c.get("source") and cid not in cells:
                errors.append(f"{key}: {task}: коммит {sha7} меняет source незаписанной ячейки {i} ({cid})")
        for cid, r in sorted(cells.items()):
            c = _pinned_cell(c_nb, cid)
            p = None if cid in new else _pinned_cell(p_nb, cid)
            if c is None:
                errors.append(f"{key}: {task}: запись {cid}: ячейки нет в коммите {sha7}")
            elif p is not None and _src(p) == _src(c):
                errors.append(f"{key}: {task}: запись {cid} мертва: коммит {sha7} ячейку не меняет")
            elif _sha256(_src(c).encode("utf-8")) != r["sha256"]:
                errors.append(f"{key}: {task}: зарегистрированный sha256 не совпадает с source ячейки {cid} "
                              f"в коммите задачи {sha7}")
        for cid, value in sorted(execs.items()):
            c = _pinned_cell(c_nb, cid)
            if c is None or c.get("execution_count") != value:
                errors.append(f"{key}: {task}: зарегистрированный счётчик ячейки {cid} не совпадает "
                              f"с коммитом задачи {sha7}")
        # (3) живость на дереве
        t_nb = _head_nb(head, nb_rel)
        t_ids = [_cell_id(c) for c in t_nb["cells"]]
        real = _base_nb(sha, nb_rel)
        for cid, r in sorted(new.items()):
            if t_ids.count(cid) == 0:
                errors.append(f"{key}: запись {cid} ({task}) мертва: новой ячейки на дереве нет")
                continue
            if not _at_anchor(t_ids, cid, r["after"]):
                errors.append(f"{key}: запись {cid} ({task}): новая ячейка встречается {t_ids.count(cid)} раз(а) "
                              f"или стоит не после {r['after']}")
            t, ref = _pinned_cell(t_nb, cid), _pinned_cell(real, cid)
            errors += [f"{key}: запись {cid} ({task}): {k} на дереве отличается от коммита задачи {sha7}"
                       for k in sorted(set(ref) | set(t))
                       if k not in ("outputs", "source", "execution_count") and ref.get(k) != t.get(k)]
            if _sha256(_src(t).encode("utf-8")) != r["sha256"]:
                errors.append(f"{key}: запись {cid} ({task}): source на дереве не совпадает "
                              f"с зарегистрированным (sha256)")
            if t.get("execution_count") != execs.get(cid):
                errors.append(f"{key}: зарегистрированный счётчик ячейки {cid} на дереве не совпадает ({task})")
        kept_t = [c for c in t_nb["cells"] if _cell_id(c) not in new]
        if len(b_nb["cells"]) != len(kept_t):
            errors.append(f"{key}: число ячеек изменено: {len(b_nb['cells'])} -> {len(kept_t)} "
                          f"(без новых ячеек записи {task})")
        for cid, value in sorted(execs.items()):
            if cid in new:
                continue   # проверена выше вместе с новой ячейкой
            t = _pinned_cell(t_nb, cid)
            if t is None or t.get("execution_count") != value:
                errors.append(f"{key}: зарегистрированный счётчик ячейки {cid} на дереве не совпадает ({task})")
        for cid, r in sorted(cells.items()):
            if cid in new:
                continue
            t, b = _pinned_cell(t_nb, cid), _pinned_cell(b_nb, cid)
            if t is None or b is None:
                errors.append(f"{key}: запись {cid} ({task}): ячейка на дереве или на базе не найдена")
            elif _src(t) == _src(b):
                errors.append(f"{key}: запись {cid} ({task}) мертва: ячейка на дереве не отличается от базы")
            elif _sha256(_src(t).encode("utf-8")) != r["sha256"]:
                errors.append(f"{key}: запись {cid} ({task}): source на дереве не совпадает "
                              f"с зарегистрированным (sha256)")
        for rel, full in sorted(full_files.items()):
            path = Path(head) / full
            if not path.is_file():
                errors.append(f"{key}: запись {rel} ({task}) мертва: файла на дереве нет")
                continue
            data = path.read_bytes()
            if full in b_tree and _blob_oid(data) == b_tree[full]:
                errors.append(f"{key}: запись {rel} ({task}) мертва: файл на дереве не отличается от базы")
            elif _sha256(data) != files[rel]["sha256"] and not _pinned56a_lesson_file_ok(key, rel, data) \
                    and not _pinned60_lesson_file_ok(key, rel, data):
                # ENV-56a / ENV-60: README.md П1 в состоянии следующего звена цепочки — не нарушение записи ENV-37d;
                # живость этих звеньев держат _pinned56a_layer_errors и _pinned60_layer_errors
                errors.append(f"{key}: запись {rel} ({task}): sha256 на дереве не совпадает "
                              f"с зарегистрированным")
        for rel, full in sorted(full_deleted.items()):
            if full in worktree_files(head):
                errors.append(f"{key}: файл {rel} возвращён на дерево (удалён записью {task})")
        known = set(full_files.values()) | set(full_deleted.values())
        for path in worktree_files(head):
            if not path.startswith(folder + "/data/") or path in known:
                continue
            if path not in b_tree:
                errors.append(f"{key}: незарегистрированный {path}")
            elif _blob_oid(_head_bytes(head, path)) != b_tree[path]:
                errors.append(f"{key}: файл data/ изменён вне записи: {path}")
    return errors


def _source_edit_msg(key: str, cell: dict) -> str:
    """Сообщение критерия 1 о правке source сверх разрешённого: правило ENV-09 («source изменён») или, если ячейка
    записана по ожидаемому содержимому (PINNED_ALL), сообщение её правила («source не совпадает с зарегистрированным»)."""
    return ("source не совпадает с зарегистрированным" if (key, _cell_id(cell)) in PINNED_ALL
            else "source изменён")


# ENV-56a (запись PINNED_EDITS_56A; reports/coder-ENV-56a.md, коммит d9bf1d4): README курса переписан под структуру
# читателя (краткое описание, три пререквизита, список материалов по семи темам с уровнями «база/продвинутый»). Из
# замороженной сторожем области коммит меняет два файла: README.md П1 — в разделе «Материалы» убрана ссылка «(ADR 0043 D10)»;
# tests/hours_canon.py — из NORM_LINE убрано «Критерий — ADR 0007, ревизии B29 и Q13.». README.md П1 уже зарегистрирован
# слоем ENV-37d (sha256 коммита b382cd3), поэтому это первый слой поверх слоя: у файла цепочка зарегистрированных
# состояний [ENV-37d, ENV-56a]. Критерий 1 принимает любое звено цепочки (норма «зарегистрированное состояние»; как
# нетронутая база проходит критерий 1), запись ENV-37d остаётся ровно состоянием своего коммита и её защита не меняется,
# а живость новейшего звена держит `_pinned56a_layer_errors`. Критерий 6 (hours_canon) до слоя знал только «равен базе» —
# принимает базу или ровно зарегистрированный sha256. Запись — формат `files` записи ENV-37d: {task, commit, sha256
# содержимого}; `lessons` — (занятие, путь от папки занятия), `repo` — путь от корня репозитория. Инварианты не ослаблены:
# иная правка любого из двух файлов красна критерием 1/6 и обеими защитами. Допуск назван в ADR 0042, дополнение
# «Слой ENV-56a» (решение ведущего 2026-12-17) строкой:
# ENV-56a: П1/README.md и tests/hours_canon.py — правки ENV-56a (README курса под структуру читателя), регистрация по sha256 содержимого; README.md П1 — цепочка поверх слоя ENV-37d
# Защита записи — test_env56a_pinned_layer_guards, детекторы — test_neg_env56a_pinned_detectors.
ENV56A_TASK = "ENV-56a"
ENV56A_COMMIT = "d9bf1d465c8bbedd1195986c7264ec31c235a83e"     # ENV-56a: README курса под структуру читателя
ENV56A_ADR = "docs/decisions/0042-core-text-edit-layer.md"
ENV56A_ADR_LINE = ("ENV-56a: П1/README.md и tests/hours_canon.py — правки ENV-56a (README курса под структуру читателя), "
                   "регистрация по sha256 содержимого; README.md П1 — цепочка поверх слоя ENV-37d")   # решение ведущего 2026-12-17 — слово в слово
PINNED_EDITS_56A = {
    # (занятие, путь от папки занятия) -> {task, commit, sha256 содержимого после правки}
    "lessons": {
        ("П1", "README.md"): {"task": ENV56A_TASK, "commit": ENV56A_COMMIT,
                              "sha256": "72fcae64cdb96adc871f1f8d151724394545029f15a7944da3757d1ae803388a"},   # убрана ссылка «(ADR 0043 D10)»; предыдущее звено — запись ENV-37d
    },
    # путь от корня репозитория -> {task, commit, sha256 содержимого после правки}
    "repo": {
        HOURS_CANON: {"task": ENV56A_TASK, "commit": ENV56A_COMMIT,
                      "sha256": "8c64034d6f0ee3245d3be935aac3a689e85d93e2cd8237942402bf4d4e359ec2"},   # NORM_LINE без «Критерий — ADR 0007, ревизии B29 и Q13.»
    },
}


def _pinned56a_lesson_rec(key: str, rel: str) -> dict | None:
    """Запись ENV-56a для файла rel занятия key или None."""
    return PINNED_EDITS_56A["lessons"].get((key, rel))


def _pinned56a_lesson_file_ok(key: str, rel: str, data: bytes) -> bool:
    """Файл занятия — ровно в зарегистрированном состоянии ENV-56a (следующее звено цепочки после ENV-37d)."""
    rec = _pinned56a_lesson_rec(key, rel)
    return rec is not None and _sha256(data) == rec["sha256"]


def _pinned56a_repo_file_ok(path: str, data: bytes) -> bool:
    """Файл вне папок занятий — ровно в зарегистрированном состоянии ENV-56a (критерий 6: hours_canon.py)."""
    rec = PINNED_EDITS_56A["repo"].get(path)
    return rec is not None and _sha256(data) == rec["sha256"]


def _pinned56a_records(base: str) -> dict:
    """{путь от корня репозитория: (занятие или None, путь от папки занятия, запись)} — запись ENV-56A с путями от корня."""
    return {**{_folder(base, key) + "/" + rel: (key, rel, rec) for (key, rel), rec in PINNED_EDITS_56A["lessons"].items()},
            **{path: (None, path, rec) for path, rec in PINNED_EDITS_56A["repo"].items()}}


def _pinned56a_layer_errors(base: str, head: Path = REPO, later_from: str = LATER_FROM,
                            late_files: dict | None = None) -> list[str]:
    """Защита записи ENV-56a (слой поверх ENV-37d) на дереве head (пустой список = норма):
    (1) запись называет одну задачу ENV-56a и её коммит: он новее базы, достижим из later_from, его тема — задача записи,
        и он новее слоя ENV-37d, на который легла запись;
    (2) запись полная и точная: в замороженной области (папки занятий CORE_KEYS ∪ CALC_KEYS и файлы записи `repo`)
        коммит меняет ровно записанные файлы, и sha256 содержимого каждого из них в коммите равен зарегистрированному;
    (3) запись живая: на дереве каждый записанный файл существует, отличается от базы и совпадает с зарегистрированным
        sha256 — возврат к предыдущему звену (ENV-37d) или к базе, пропажа и любая иная правка красные.
    late_files — подмена содержимого файлов коммита в памяти (детекторы защиты)."""
    lessons, repo = PINNED_EDITS_56A["lessons"], PINNED_EDITS_56A["repo"]
    every = [*lessons.values(), *repo.values()]
    sha7 = ENV56A_COMMIT[:7]
    if {r["task"] for r in every} != {ENV56A_TASK} or {r["commit"] for r in every} != {ENV56A_COMMIT}:
        return [f"запись ENV-56a обязана называть одну задачу {ENV56A_TASK} и её коммит {sha7}"]
    if not _is_ancestor(base, ENV56A_COMMIT) or not _is_ancestor(ENV56A_COMMIT, later_from):
        return [f"коммит {sha7} задачи {ENV56A_TASK} не новее базы или недостижим из {later_from}"]
    errors: list[str] = []
    subj = _git("log", "-1", "--format=%s", ENV56A_COMMIT).decode("utf-8").strip()
    if not _is_task(subj, ENV56A_TASK):
        errors.append(f"коммит {sha7} не относится к задаче {ENV56A_TASK} (тема «{subj}»)")
    if not _is_ancestor(ENV37D_COMMIT, ENV56A_COMMIT):
        errors.append(f"коммит {sha7} не новее слоя {ENV37D_TASK} ({ENV37D_COMMIT[:7]}), на который легла запись")
    records = _pinned56a_records(base)
    status: dict[str, str] = {}
    for line in _git("show", "--name-status", "--format=", ENV56A_COMMIT).decode("utf-8").splitlines():
        parts = line.split("\t")
        if len(parts) == 2:
            status[parts[1]] = parts[0][:1]
    frozen_prefixes = tuple(_folder(base, key) + "/" for key in CORE_KEYS + CALC_KEYS)
    frozen = {p for p in status if p.startswith(frozen_prefixes) or p in repo}
    if frozen - set(records):
        errors.append(f"{ENV56A_TASK}: коммит {sha7} меняет замороженную область вне записи: {sorted(frozen - set(records))}")
    for path, (key, rel, rec) in sorted(records.items()):
        if path not in status or status[path] == "D":
            errors.append(f"{ENV56A_TASK}: коммит {sha7} не меняет {path} (запись мертва)")
            continue
        data = late_files.get(path) if late_files is not None and path in late_files else _show_bytes(ENV56A_COMMIT, path)
        if _sha256(data) != rec["sha256"]:
            errors.append(f"{ENV56A_TASK}: зарегистрированный sha256 не совпадает с содержимым {path} в коммите задачи {sha7}")
        f = Path(head) / path
        if not f.is_file():
            errors.append(f"{ENV56A_TASK}: запись {path} мертва: файла на дереве нет")
            continue
        data = f.read_bytes()
        want = _git("rev-parse", f"{base}:{path}", check=False).decode().strip()
        prev = _pinned37d_file_rec(key, rel) if key is not None else None
        if want and _blob_oid(data) == want:
            errors.append(f"{ENV56A_TASK}: запись {path} мертва: файл на дереве не отличается от базы")
        elif prev is not None and _sha256(data) == prev["sha256"]:
            errors.append(f"{ENV56A_TASK}: запись {path} мертва: файл на дереве возвращён к состоянию предыдущего слоя "
                          f"{prev['task']}")
        elif _sha256(data) != rec["sha256"] and not (
                (key is not None and _pinned60_lesson_file_ok(key, rel, data))
                or (key is None and _pinned60_repo_file_ok(path, data))):
            # ENV-60: файл в состоянии следующего звена цепочки — не нарушение записи ENV-56a;
            # живость этого звена держит _pinned60_layer_errors
            errors.append(f"{ENV56A_TASK}: запись {path}: sha256 на дереве не совпадает с зарегистрированным")
    return errors

# Слой ENV-60 (запись `PINNED_EDITS_60`; reports/coder-ENV-60.md, коммит ENV60_COMMIT): паспорт
# `> **Курс:** … · **Время:** … · **Статус:** …` убран из README занятий исходника — один источник правды (CLAUDE.md §3.3):
# канон часов, статуса и опор — PLAN.md, `tests/hours_canon.py` — ожидания тестов (докстринг это называет; константы
# не менялись). Из замороженной области коммит меняет ровно README.md занятий 01–08, П1–П4 и tests/hours_canon.py; вне её
# записан README.md П6 (файл занятия слоя ENV-37b: критерий 1 по П6 в защите ENV-37b); ноутбуки, данные и числа не менялись.
# README.md П1 и hours_canon.py уже зарегистрированы слоем ENV-56a, поэтому для них
# это второй слой поверх слоя: цепочки состояний [ENV-37d, ENV-56a, ENV-60] и [база, ENV-56a, ENV-60]; у остальных
# README.md занятий ядра и у README.md П6 цепочка [база, ENV-60]. Критерий 1 (по умолчанию и по keys=["П6"]) и критерий 5а
# принимают любое звено цепочки, критерий 6 — базу или любое зарегистрированное состояние; записи ENV-37d и ENV-56a остаются
# ровно состояниями своих коммитов, их защиты принимают следующее звено (как защита ENV-37d приняла ENV-56a), критерий 1
# по П6 (защита слоя ENV-37b) принимает звено ENV-60, а живость новейшего звена держит `_pinned60_layer_errors` (возврат
# к ENV-56a, к ENV-37d, к базе и любая иная правка — красные). Инварианты не ослаблены: иная правка любого из 14 файлов (13
# README.md и hours_canon.py) красна критерием 1/6 и защитами. Допуск назван в
# ADR 0042, дополнение «Слой ENV-60», строкой решения (слово в слово — ENV60_ADR_LINE).
# Защита записи — test_env60_pinned_layer_guards, детекторы — test_neg_env60_pinned_detectors.
ENV60_TASK = "ENV-60"
ENV60_COMMIT = "8a5bc40c3f658c1dac0c1fd7fe09e219a36d7ec3"   # ENV-60: паспорт «Курс: …» убран из README исходника (коммит содержания; слой — следующим коммитом той же задачи)
ENV60_KEYS = CORE_KEYS + CALC_KEYS          # замороженная область записи ENV-60 (папки её занятий + файлы `repo`)
ENV60_LAYER_KEYS = ["П6"]                   # вне замороженной области: README.md П6 сравнивает с базой критерий 1 по П6 (слой ENV-37b)
ENV60_ADR = "docs/decisions/0042-core-text-edit-layer.md"
ENV60_ADR_LINE = ("ENV-60: README.md занятий 01–08, П1–П4, П6 и tests/hours_canon.py — паспорт `> **Курс:**` убран из README "
                  "исходника (канон часов/статуса/опор — PLAN.md), регистрация по sha256 содержимого; README.md П1 и "
                  "hours_canon.py — цепочки поверх слоя ENV-56a; README.md П6 — вне замороженной области, файл занятия слоя "
                  "ENV-37b (критерий 1 по П6)")
PINNED_EDITS_60 = {
    # (занятие, путь от папки занятия) -> {task, commit, sha256 содержимого после правки}
    "lessons": {
        ("01", "README.md"): {"task": ENV60_TASK, "commit": ENV60_COMMIT,
                              "sha256": "47cae100c1eba95512f0038c4cdef98fff84e81a86775b57f3346ed27549ba4c"},   # паспорт убран
        ("02", "README.md"): {"task": ENV60_TASK, "commit": ENV60_COMMIT,
                              "sha256": "3bf2a7ee57ae5fde13f53df2cdfc37b583f56b3e35ee29555b32f6bbfedbf1a4"},
        ("03", "README.md"): {"task": ENV60_TASK, "commit": ENV60_COMMIT,
                              "sha256": "e774081b3bcd0e4479f47a30d88d27cb055a1270031f03fc0689f25798814c06"},
        ("04", "README.md"): {"task": ENV60_TASK, "commit": ENV60_COMMIT,
                              "sha256": "ca130c3e99b068cb24d4d5617dae96d52b7599baa70c72b6180b000c8dec5929"},
        ("05", "README.md"): {"task": ENV60_TASK, "commit": ENV60_COMMIT,
                              "sha256": "e1f00337a3bab39d1c8532cb05e5e8f8b39182285789d5b55bc000a47eaec208"},
        ("06", "README.md"): {"task": ENV60_TASK, "commit": ENV60_COMMIT,
                              "sha256": "0298c4ef2223f0330ec1773c087f599d3eb777f238abb6ca79982cbe384a7eb4"},
        ("07", "README.md"): {"task": ENV60_TASK, "commit": ENV60_COMMIT,
                              "sha256": "46b6a0c0aa3b8e0a057fa2083082dd0efa9391caed73803e8908c25967ed89e6"},
        ("08", "README.md"): {"task": ENV60_TASK, "commit": ENV60_COMMIT,
                              "sha256": "cbfbb0337defe9b1c1bd47ff241522c4d27df2c17c0ef6126184e682069b3383"},
        ("П1", "README.md"): {"task": ENV60_TASK, "commit": ENV60_COMMIT,
                              "sha256": "f82f36e491ff7502fdc39d7c80b66dbe7da9f8a92d744f2401460ae26e7687ba"},   # предыдущее звено — ENV-56a, до него ENV-37d
        ("П2", "README.md"): {"task": ENV60_TASK, "commit": ENV60_COMMIT,
                              "sha256": "0d0c33605b27f135948f7b4440a1f821efb73ad79edc4118a93de040ff705d87"},
        ("П3", "README.md"): {"task": ENV60_TASK, "commit": ENV60_COMMIT,
                              "sha256": "1b8f84251aee93e25d545122959f2a4185558f016d7f6d592729f4382317fc6b"},
        ("П4", "README.md"): {"task": ENV60_TASK, "commit": ENV60_COMMIT,
                              "sha256": "fe81e71b35ac89013071666e951b7d5d6f080eaea94dd5753758ea98710c93a6"},
        ("П6", "README.md"): {"task": ENV60_TASK, "commit": ENV60_COMMIT,             # вне замороженной области:
                              "sha256": "2c2ae5c03e7403ed2b9be602576c7b2d6f32fa4a7cf1ae10d23da9b9d4532c05"},  # файл занятия слоя ENV-37b, цепочка [база, ENV-60]
    },
    # путь от корня репозитория -> {task, commit, sha256 содержимого после правки}
    "repo": {
        HOURS_CANON: {"task": ENV60_TASK, "commit": ENV60_COMMIT,
                      "sha256": "d97e134be7f11246f51fde7e0ed66b9423a2ca95d0ea4c2759546cac0cb119cb"},   # докстринг: источник правды — PLAN.md; константы те же
    },
}


def _pinned60_lesson_rec(key: str, rel: str) -> dict | None:
    """Запись ENV-60 для файла rel занятия key или None."""
    return PINNED_EDITS_60["lessons"].get((key, rel))


def _pinned60_lesson_file_ok(key: str, rel: str, data: bytes) -> bool:
    """Файл занятия — ровно в зарегистрированном состоянии ENV-60 (следующее звено цепочки после ENV-56a / базы)."""
    rec = _pinned60_lesson_rec(key, rel)
    return rec is not None and _sha256(data) == rec["sha256"]


def _pinned60_repo_file_ok(path: str, data: bytes) -> bool:
    """Файл вне папок занятий — ровно в зарегистрированном состоянии ENV-60 (критерий 6: hours_canon.py)."""
    rec = PINNED_EDITS_60["repo"].get(path)
    return rec is not None and _sha256(data) == rec["sha256"]


def _pinned60_records(base: str) -> dict:
    """{путь от корня репозитория: (занятие или None, путь от папки занятия, запись)} — запись ENV-60 с путями от корня."""
    return {**{_folder(base, key) + "/" + rel: (key, rel, rec) for (key, rel), rec in PINNED_EDITS_60["lessons"].items()},
            **{path: (None, path, rec) for path, rec in PINNED_EDITS_60["repo"].items()}}


def _pinned60_prev_links(key: str | None, rel: str) -> list[dict]:
    """Предыдущие звенья цепочки файла: занятия — ENV-56a и ENV-37d (если записаны), hours_canon.py — ENV-56a."""
    out = []
    if key is not None:
        for rec in (_pinned56a_lesson_rec(key, rel), _pinned37d_file_rec(key, rel)):
            if rec is not None and rec["sha256"] != PINNED_EDITS_60["lessons"][(key, rel)]["sha256"]:
                out.append(rec)
    else:
        rec = PINNED_EDITS_56A["repo"].get(rel)
        if rec is not None:
            out.append(rec)
    return out


def _pinned60_layer_errors(base: str, head: Path = REPO, later_from: str = LATER_FROM,
                           late_files: dict | None = None) -> list[str]:
    """Защита записи ENV-60 (слой поверх ENV-56a и базы) на дереве head (пустой список = норма):
    (1) запись называет одну задачу ENV-60 и её коммит: он новее базы, достижим из later_from, его тема — задача записи,
        и он новее слоя ENV-56a, на который легла запись;
    (2) запись полная и точная: в замороженной области (папки занятий CORE_KEYS ∪ CALC_KEYS и файлы записи `repo`)
        коммит меняет ровно записанные файлы, и sha256 содержимого каждого из них в коммите равен зарегистрированному;
        вне замороженной области записан README.md П6 (занятие слоя ENV-37b: критерий 1 по П6 в защите ENV-37b) — коммит
        меняет и его, содержимое в коммите — по записи;
    (3) запись живая: на дереве каждый записанный файл существует, отличается от базы и от всех предыдущих звеньев цепочки
        (ENV-56a, ENV-37d) и совпадает с зарегистрированным sha256 — возврат к любому прежнему состоянию, пропажа и любая
        иная правка красные.
    late_files — подмена содержимого файлов коммита в памяти (детекторы защиты)."""
    lessons, repo = PINNED_EDITS_60["lessons"], PINNED_EDITS_60["repo"]
    every = [*lessons.values(), *repo.values()]
    sha7 = ENV60_COMMIT[:7]
    if {r["task"] for r in every} != {ENV60_TASK} or {r["commit"] for r in every} != {ENV60_COMMIT}:
        return [f"запись ENV-60 обязана называть одну задачу {ENV60_TASK} и её коммит {sha7}"]
    if not _is_ancestor(base, ENV60_COMMIT) or not _is_ancestor(ENV60_COMMIT, later_from):
        return [f"коммит {sha7} задачи {ENV60_TASK} не новее базы или недостижим из {later_from}"]
    errors: list[str] = []
    subj = _git("log", "-1", "--format=%s", ENV60_COMMIT).decode("utf-8").strip()
    if not _is_task(subj, ENV60_TASK):
        errors.append(f"коммит {sha7} не относится к задаче {ENV60_TASK} (тема «{subj}»)")
    if not _is_ancestor(ENV56A_COMMIT, ENV60_COMMIT):
        errors.append(f"коммит {sha7} не новее слоя {ENV56A_TASK} ({ENV56A_COMMIT[:7]}), на который легла запись")
    records = _pinned60_records(base)
    status: dict[str, str] = {}
    for line in _git("show", "--name-status", "--format=", ENV60_COMMIT).decode("utf-8").splitlines():
        parts = line.split("\t")
        if len(parts) == 2:
            status[parts[1]] = parts[0][:1]
    frozen_prefixes = tuple(_folder(base, key) + "/" for key in CORE_KEYS + CALC_KEYS)
    frozen = {p for p in status if p.startswith(frozen_prefixes) or p in repo}
    if frozen - set(records):
        errors.append(f"{ENV60_TASK}: коммит {sha7} меняет замороженную область вне записи: {sorted(frozen - set(records))}")
    for path, (key, rel, rec) in sorted(records.items()):
        if path not in status or status[path] == "D":
            errors.append(f"{ENV60_TASK}: коммит {sha7} не меняет {path} (запись мертва)")
            continue
        data = late_files.get(path) if late_files is not None and path in late_files else _show_bytes(ENV60_COMMIT, path)
        if _sha256(data) != rec["sha256"]:
            errors.append(f"{ENV60_TASK}: зарегистрированный sha256 не совпадает с содержимым {path} в коммите задачи {sha7}")
        f = Path(head) / path
        if not f.is_file():
            errors.append(f"{ENV60_TASK}: запись {path} мертва: файла на дереве нет")
            continue
        data = f.read_bytes()
        want = _git("rev-parse", f"{base}:{path}", check=False).decode().strip()
        if want and _blob_oid(data) == want:
            errors.append(f"{ENV60_TASK}: запись {path} мертва: файл на дереве не отличается от базы")
            continue
        prev = next((p for p in _pinned60_prev_links(key, rel) if _sha256(data) == p["sha256"]), None)
        if prev is not None:
            errors.append(f"{ENV60_TASK}: запись {path} мертва: файл на дереве возвращён к состоянию предыдущего слоя "
                          f"{prev['task']}")
        elif _sha256(data) != rec["sha256"]:
            if (key, rel) == ("01", "README.md") and _pinned_l0101_file_rec("01", "README.md") is not None \
                    and _sha256(data) == _pinned_l0101_file_rec("01", "README.md")["sha256"]:
                pass   # L01-01: README лекции 01 — следующее звено цепочки (specs/L01-01.md)
            elif _pinned_p104_lesson_file_ok(key, rel, data):
                pass   # P1-04-1: README лекции 02 — следующее звено цепочки (specs/P1-04.md §6)
            else:
                errors.append(f"{ENV60_TASK}: запись {path}: sha256 на дереве не совпадает с зарегистрированным")
    return errors


# ENV-29d: слой текстовых правок в лекциях ядра. Запись (занятие, id ячейки) -> задача. AI-04 INV-1 замораживает 01–08 к базе
# против случайных правок AI-трека; ядром по политике курса (CLAUDE.md §3.7) считаются только 03/07/12/15 и П1–П2, поэтому
# л02 и л08 редактируемы. ENV-29a (6bf8c7c) и ENV-29d устранили из них ложные утверждения о существовании эффекта из
# значимости («заключаем, что эффект существует», «данные подтверждают гипотезу», «эффект доказан»). Правило ENV-09 (в markdown
# только числа) при живом тексте невыполнимо, поэтому нужен не откат, а зарегистрированный слой: вне записи правило то же,
# в записанной markdown-ячейке меняется только `source`, числа можно убирать, добавлять нельзя; ядро ADR регистрировать
# нельзя. Защита записи — _text_layer_errors (test_env29d_text_layer_guards), детекторы — test_neg_env29d_text_detectors.
ENV_TEXT_EDITS = {
    ("02", "mvArOYEezZwu"): "ENV-29d",   # ячейка 10 — вердикт аналитики: «отвергается ли нулевая гипотеза на уровне значимости»
    ("02", "PsZii5EdGQID"): "ENV-29d",   # 14 — TOST: «отвергаем H_0 … это не гарантия, что разница в пределах (–δ, +δ)»
    ("02", "OUs12ravYdAN"): "ENV-29d",   # 20 — таблица дизайнов: «проверка гипотезы» вместо «доказательство гипотезы»
    ("02", "gM_Ap0KwRdda"): "ENV-29d",   # 24 — формулировки для заказчика: «H_0 отвергнута на уровне α»
    ("02", "eVpXBJeJUTah"): "ENV-29a",   # 50 — «отвергаем H_0 на уровне α; это не гарантия, что эффект есть»
    ("02", "64r9LoXmaoBf"): "ENV-29a",   # 57 — то же
    ("02", "o9S61L8YUv5X"): "ENV-29a",   # 66 — то же
    ("02", "oCHWuHYIUzqg"): "ENV-29a",   # 73 — то же
    ("08", "b6vwXFIHwGoc"): "ENV-29d",   # 6 — «эффект по основной метрике не значим» вместо «не доказан его эффект»
    ("08", "UlNq0PWP94QW"): "ENV-29d",   # 9 — «если эффект A статистически значим» вместо «если это удалось доказать»
    ("08", "LVN8rbUz-P-P"): "ENV-29d",   # 11 — «эффект … ещё не значим» вместо «не доказал превосходства»
    ("08", "iHJArZW1Chi1"): "ENV-29d",   # 62 — «проверить … и получить статистически значимый результат» вместо «доказать»
    ("08", "gen118"): "ENV-29d",         # 73 — «эффект варианта по revenue статистически значим» вместо «доказал эффект»
    ("08", "gen120"): "ENV-29d",         # 75 — «без значимого эффекта по revenue» вместо «не доказал эффект»
}
HYP_LABEL = re.compile(r"H_\{?[01]\}?")   # метки гипотез (H_0, H_{1}) — обозначения, а не числа


def _num_set(cell: dict) -> set[str]:
    """Числа markdown-ячейки (маска NUM); метки гипотез H_0/H_1 — не числа."""
    return set(NUM.findall(HYP_LABEL.sub("H", _src(cell))))


# ENV-58a: графики л02 «подглядывание» — из кода, а не base64-картинки в markdown (specs/ENV-58.md, блок 58a; решение —
# ADR 0042, «Слой ENV-58a»). Коммит задачи удалил растровые вставки из двух markdown-ячеек (текст без вставок — тот же,
# числа не менялись) и вставил одну новую code-ячейку (seed-ированная симуляция A/A z-путей, две фигуры; SVG-пары —
# figures/l02, ENV-09) сразу после ячейки-якоря; счётчик исполнения новой ячейки — null, старые счётчики не сдвигались.
# Запись (занятие, id ячейки) -> {task, sha256} — формат PINNED_EDITS, правило ячейки общее (`_pinned_cell_errors`);
# новая ячейка — {task, after, sha256, exec}: изымается из позиционного сравнения с базой и проверяется отдельно
# (`_pinned58a_new_cell_errors`), пропавшая ловится защитой записи (`_pinned58a_layer_errors`).
ENV58A_TASK = "ENV-58a"
ENV58A_KEYS = ["02"]
ENV58A_ADR = "docs/decisions/0042-core-text-edit-layer.md"
ENV58A_ADR_LINE = ("ENV-58a: л02 — две base64-картинки в markdown заменены code-ячейкой с SVG-парами из кода "
                   "(фигуры ENV-09/ADR 0036); изменённые markdown-ячейки зарегистрированы по sha256, новая ячейка — "
                   "по sha256 и якорю")   # решение ведущего 2026-12-17 — слово в слово
PINNED_EDITS_58A = {
    ("02", "BkqrvZre9LbJ"): {"task": ENV58A_TASK, "sha256": "5f6b13320744dd54080f287044d34ef2ac7248b91443ea21e278551f56e452a6"},   # 96 — вопрос о досрочной остановке: убрана картинка «p-value по дням теста»
    ("02", "W_q-Fxdq-JWW"): {"task": ENV58A_TASK, "sha256": "f9be9bf4f6e1849f1c92326168fc1eb1a8f4509e00884dffb7d732411ea0a6ab"},   # 97 — два аргумента «против»: убрана картинка «та же траектория к концу теста»
}
PINNED_EDITS_58A_NEW = {
    ("02", "l02-peeking-pvalue"): {"task": ENV58A_TASK, "after": "BkqrvZre9LbJ", "exec": None,
                                   "sha256": "c4fb700e7bc78b633e8622e666529c7113fcae592a15472eb996d01f2e76441b"},   # — -> 97 — новая code-ячейка: обе фигуры строит код
}
# P1-04-1 (specs/P1-04.md §6, D1–D2): в л02 после ячейки 55 (`gM_Ap0KwRdda`) — новая markdown-ячейка
# `l02-delta-method` «Дельта-метод» (раскрывающийся блок `<details>`; содержание — Приложение A). Ни одна существующая
# ячейка не меняется: запись — только новая ячейка {task, after, exec, sha256 `source`}; из позиционного сравнения
# с базой она изымается (`_pinned_p104_new_cell_errors`), пропавшую ловит защита записи (`_pinned_p104_layer_errors`).
P104_TASK = "P1-04-1"
P104_KEYS = ["02"]
PINNED_EDITS_P104_NEW = {
    ("02", "l02-delta-method"): {"task": P104_TASK, "after": "gM_Ap0KwRdda", "exec": None,
                                 "sha256": "3e0122324b6f5f4d422797053f017516ae7b912e5fcbd11cbb99be0362b464e7"},
}
# P1-04-1b (specs/P1-04.md §12, R2): тот же блок `l02-delta-method` — условие применимости «при положительной
# корреляции внутри пользователя … (при ρ<0 — завышается)» и сноска о обозначениях t/c в таблице «Когда какой метод».
# Следующее зарегистрированное состояние ячейки (прецедент ENV-58a/VIS-08a: `_vis08a_supersedes`): запись {task, sha256};
# `_pinned_p104_new_cell_errors` принимает на дереве и исходное состояние P1-04-1, и это (`_pinned_p104_1b_ok`),
# а коммит задачи P1-04-1 по-прежнему сверяется с sha256 записи PINNED_EDITS_P104_NEW.
P104_1B_TASK = "P1-04-1b"
PINNED_EDITS_P104_1B = {
    ("02", "l02-delta-method"): {"task": P104_1B_TASK,
                                 "sha256": "31214278d092d8e1d8e14125e70e2b49377f669d95c4362d5342746458892403"},
}
# README л02 — одна строка о практике П1 (specs/P1-04.md §6 п.5): следующее звено цепочки состояний README после
# ENV-60 (`_pinned_p104_lesson_file_ok`; цепочка — как у README л01 после L01-01).
PINNED_EDITS_P104_FILES = {
    ("02", "README.md"): {"task": P104_TASK,
                          "sha256": "39d6959a8ef33fb92eec16e613ec4efb0bf9b5be795437aa55b25e1afda6fd50"},
}
# P1-05-1 (specs/P1-05.md §3; отчёт reports/coder-P1-05-1.md): л02 — блок «Дельта-метод» `l02-delta-method` переписан по
# эталону a0816c8e (полный вывод формулы, таблица из 8 строк) и сопутствующая правка ячейки 55 `gM_Ap0KwRdda` (фраза
# «практика П1, позже в курсе … линеаризации (занятие 05…)» заменена ссылкой на блок «Дельта-метод» ниже в лекции).
# Обе записи {task, sha256} — следующее зарегистрированное состояние после P1-04-1b (блок) и ENV-43 (ячейка 55):
# правило ячейки 55 — `_pinned_cell_errors` (крюк в `_notebook_errors` до `_pinned_rec`), блока — `_pinned_p105_ok` в
# `_pinned_p104_new_cell_errors` (преемственность состояний, как `_pinned_p104_1b_ok`). Запись P104 не переписывается:
# её коммит по-прежнему сверяется с sha256 PINNED_EDITS_P104_NEW, а дерево принимает и состояние P1-05-1.
P105_TASK = "P1-05-1"
P105_KEYS = ["02"]
PINNED_EDITS_P105 = {
    ("02", "gM_Ap0KwRdda"): {"task": P105_TASK,
                             "sha256": "3ef0b6bfd76b93280b421e89c537431b5375fc48b592a05e69530a77423c0ba7"},
    ("02", "l02-delta-method"): {"task": P105_TASK,
                                 "sha256": "6df85bb40fd18e512ffeb456f876a2d85aa08756a32d98c6b6c1923e96a302bb"},
}
# P1-05-7a (specs/P1-05.md §12.1, R3–R5): следующее зарегистрированное состояние блока `l02-delta-method` — правка
# формулы остатка (R3), условие положительной корреляции в «Правиле» и «Главных выводах» (R4), обозначения K и z (R5).
# Ячейка 55 не меняется: её запись P105 остаётся действующей. Преемственность — как P1-04-1b: `_pinned_p105_7a_ok`
# допускает состояние в `_pinned_p104_new_cell_errors`, тесты P104/P105 принимают дерево как следующее состояние.
P105_7A_TASK = "P1-05-7a"
PINNED_EDITS_P105_7A = {
    ("02", "l02-delta-method"): {"task": P105_7A_TASK,
                                 "sha256": "3b9b42b4f1085291e3197d27e1ed6848512d3a1146879f18ca2234a1cdd825ec"},
}
# ENV-67: раздел «## Источники» в конце каждой лекции Курса I — строки из README занятия, дословно (ADR 0042, «Слой ENV-67»).
# В занятиях критерия 1 это новая markdown-ячейка `lNN-sources` после последней ячейки базы: запись {task, after, sha256,
# exec} — изымается из позиционного сравнения с базой и проверяется отдельно (`_pinned67_new_cell_errors`), пропавшая ловит
# защита записи (`_pinned67_layer_errors`). В л03 раздел уже был последней ячейкой gen067 — приведён к единому формату
# подзаголовком `### Основные источники`, список не менялся: запись {task, sha256}, правило общее (`_pinned_cell_errors`).
# Ядро ADR 0036 (03, 07) — осознанное исключение: дополнение в конец, ячейки расчётов и текста не менялись.
ENV67_TASK = "ENV-67"
ENV67_KEYS = ["01", "02", "03", "04", "05", "06", "07", "08"]   # занятия критерия 1; л09–л17 вне сторожа — их проверяет test_ENV67
ENV67_ADR = "docs/decisions/0042-core-text-edit-layer.md"
ENV67_ADR_LINE = ("ENV-67: во всех 17 лекциях в конец добавлен раздел «## Источники» (строки из README занятия, дословно); "
                  "в занятиях критерия 1 новая markdown-ячейка `lNN-sources` зарегистрирована по sha256 и якорю `after`, "
                  "в л03 существовавший раздел приведён к формату подзаголовком — ячейка gen067 по sha256; ядро 03/07 — "
                  "дополнение в конец, расчёты и текст не менялись")   # решение ведущего 2026-12-17 — слово в слово
PINNED_EDITS_67 = {
    ("03", "gen067"): {"task": ENV67_TASK, "sha256": "0b68017ab16ff8694f9ff0895248820b24f7466f3838e3072e3710316ce6b538"},   # 70 — «## Источники»: добавлен подзаголовок «### Основные источники»
}
PINNED_EDITS_67_NEW = {
    ("01", "l01-sources"): {"task": ENV67_TASK, "after": "b12a-01-task-review", "exec": None,  # L01-01: якорь коммита прежний; на дереве после мини-демо (слой L01-01)
                            "sha256": "1b76e4491c358762cba7dab516667c51055c1311f72bf2be830df0d933d23967"},   # — -> 90 — новая markdown-ячейка «## Источники»
    ("02", "l02-sources"): {"task": ENV67_TASK, "after": "b12a-02-task-review", "exec": None,
                            "sha256": "acc016d4cdb2f4b213a4d6d5ebec2aa65b9cfada450349397df66002874ea654"},   # — -> 116
    ("04", "l04-sources"): {"task": ENV67_TASK, "after": "b12a-04-task-review", "exec": None,
                            "sha256": "06399e8105d607d026d443dbb4a8d43249e6a5f0125617cc8e9df045355d0bf5"},   # — -> 87
    ("05", "l05-sources"): {"task": ENV67_TASK, "after": "b17c-link", "exec": None,
                            "sha256": "a05575918f2481c326dec4c262ee160e7c48796d31a958bc546d619650c75f5e"},   # — -> 81
    ("06", "l06-sources"): {"task": ENV67_TASK, "after": "gen056", "exec": None,
                            "sha256": "47bdd0c514dddb2eb6b90ea6c63abac363f72799d532ae895b5430dc2c7c9948"},   # — -> 80 (последняя ячейка базы — code)
    ("07", "l07-sources"): {"task": ENV67_TASK, "after": "57f7a9f9f0ed", "exec": None,
                            "sha256": "261a8bb295f52f5d53990354a8acb2bbd2c209f14770e3359f39417d90353631"},   # — -> 49 — ядро ADR, исключение по ADR 0042
    ("08", "l08-sources"): {"task": ENV67_TASK, "after": "24eLvp_KIFE5", "exec": None,
                            "sha256": "07c92de5d2f93578d0476a613c000dc3428f049b8b38f70bb29d09515af45df5"},   # — -> 133
}
# VIS-07: новые объясняющие ячейки лекций 06 и 07 (specs/VIS-07.md, Т.2/Т.5; ADR 0042 — дополнение в конец
# основного тела, ядро ADR 0036 не переписано): блок из 5 ячеек л06 (md-вступление, code `l06-design-plane`,
# md-вывод, code `l06-roi`, md-таблица ROI) вставлен после последней markdown-ячейки ограничений и перед приложением
# (якорь `Mm4jFhn1RXHT`), чтобы `l06-sources` осталась сразу после `gen056` — якорь слоя ENV-67; блок из 3 ячеек л07
# (md-вступление, code `l07-s-cloud` с `interact(n=IntSlider(...))`, md-вывод) — перед «## 8. Выводы» (якорь
# `c8628ac1d141`), чтобы `l07-sources` осталась после `57f7a9f9f0ed`. Л09 ∉ CORE_KEYS — слою не нужен.
# Формат ENV-58a/ENV-67: {task, after, sha256 `source`, exec} + тип ячейки (в записи смешаны markdown и code);
# новая ячейка изымается из позиционного сравнения с базой и проверяется отдельно (`_pinned_vis07_new_cell_errors`),
# пропавшую ловит защита записи (`_pinned_vis07_layer_errors`).
VIS07_TASK = "VIS-07"
VIS07_KEYS = ["06", "07"]
PINNED_EDITS_VIS07 = {
    # л06: цепочка якорей — первая ячейка после Mm4jFhn1RXHT, далее предыдущая новая; у 06 есть и top-level `id`.
    ("06", "l06-design-plane-intro"): {"task": VIS07_TASK, "after": "Mm4jFhn1RXHT", "exec": None, "cell_type": "markdown",
                                       "sha256": "758ebe909d734dc556a6a69a8ae1edf161ce5794ea7a6f0d26eff57110994ade"},   # — -> 69
    ("06", "l06-design-plane"): {"task": VIS07_TASK, "after": "l06-design-plane-intro", "exec": None, "cell_type": "code",
                                 "sha256": "b170aac3339105506116b53d83a74cd0641d0e3c8ccfd66ef2575d696ef29aac"},   # — -> 70
    ("06", "l06-design-plane-result"): {"task": VIS07_TASK, "after": "l06-design-plane", "exec": None, "cell_type": "markdown",
                                        "sha256": "c8e7fc3a10dd009e3a7c8f102cfd8a78cbac5499f8f2e868da00ec55e34dfbae"},   # — -> 71
    ("06", "l06-roi"): {"task": VIS07_TASK, "after": "l06-design-plane-result", "exec": None, "cell_type": "code",
                        "sha256": "41018808515bbbd256f0e512d068928cd83d4cd3b5ffb201af3ac52d70fde60f"},   # — -> 72
    ("06", "l06-roi-result"): {"task": VIS07_TASK, "after": "l06-roi", "exec": None, "cell_type": "markdown",
                               "sha256": "5563a81d6a5fafa600b782fc76167d68f889207bb7c41ac7fb575c5cff0754cc"},   # — -> 73
    # л07: цепочка — первая ячейка после c8628ac1d141 (перед «## 8. Выводы» 57f7a9f9f0ed), только `metadata.id`.
    ("07", "l07-s-cloud-intro"): {"task": VIS07_TASK, "after": "c8628ac1d141", "exec": None, "cell_type": "markdown",
                                  "sha256": "e3ea1aa637f1e7097afb7c2579607a5b7adfc514041a062b2dabe50521ca20d5"},   # — -> 48
    ("07", "l07-s-cloud"): {"task": VIS07_TASK, "after": "l07-s-cloud-intro", "exec": None, "cell_type": "code",
                            "sha256": "076279c523395ca84a69bf15ebb6af47732ff7b800ba943e3e01129f2c36bd18"},   # — -> 49
    ("07", "l07-s-cloud-result"): {"task": VIS07_TASK, "after": "l07-s-cloud", "exec": None, "cell_type": "markdown",
                                   "sha256": "e49794e220fd95538a399f9b81ad5311ad8b406daa8514e65e23e0ce59ea7cf3"},   # — -> 50
}
# VIS-09f (f2): разбивка 02-1 на три ячейки (uXne4pn7mQgA, -2, -3), 15 аддитивных metadata.id (`cN`) и 3 метки
# `fragment` (ux2SehMCKRT6, ZM2mdk8vdkwn, 0TbNDT6sd4LV) — слой ядра л02 (specs/VIS-09f.md, круг 2, Т.2/Т.3).
# Формат записи: cells (занятие, ключ) -> {task, id?, slideshow?, sha256?}; ключ — id или «#<позиция базы AI-04>";
# slideshow — строка роли. new (занятие, cid) -> {task, after, cell_type, sha256, metadata}. Правило состояния —
# _vis09f_state_errors/_pinned_vis09f_layer_errors; сцепление: VIS09C (39 записей) сохраняется, его слой допускает
# extra_id и роли VIS09F.
VIS09F_TASK = "VIS-09f"
VIS09F_KEYS = ["02"]
PINNED_EDITS_VIS09F = {
    "cells": {
        ("02", "#6"): {"task": VIS09F_TASK, "id": "c6"},                                     # 6 — справка: иерархия доказательности
        ("02", "#15"): {"task": VIS09F_TASK, "id": "c15", "slideshow": "fragment"},          # 15 — ДИ Equivalence/Superiority/NI
        ("02", "#18"): {"task": VIS09F_TASK, "id": "c18", "slideshow": "fragment"},          # 18 — одно-/двусторонние зоны α
        ("02", "#33"): {"task": VIS09F_TASK, "id": "c33"},                                   # 33 — «Как связаны α, β, эффект и размер выборки»
        ("02", "#34"): {"task": VIS09F_TASK, "id": "c34"},                                   # 34 — explore_power/interact
        ("02", "#39"): {"task": VIS09F_TASK, "id": "c39"},                                   # 39 — «Калькулятор для конверсии»
        ("02", "#40"): {"task": VIS09F_TASK, "id": "c40"},                                   # 40 — conversion_sample_size/interact
        ("02", "#76"): {"task": VIS09F_TASK, "id": "c75"},                                   # 76 (индекс 75) — «Почему U-тест нельзя для средних»
        ("02", "#77"): {"task": VIS09F_TASK, "id": "c76"},                                   # 77 (индекс 76) — фигура c76 (U-тест)
        ("02", "#78"): {"task": VIS09F_TASK, "id": "c77"},                                   # 78 (индекс 77) — вывод U-теста
        ("02", "#99"): {"task": VIS09F_TASK, "id": "c99"},                                   # 99 — «Насколько это опасно»
        ("02", "#100"): {"task": VIS09F_TASK, "id": "c100", "slideshow": "fragment"},        # 100 — таблица долей ложных прокрасов
        ("02", "#102"): {"task": VIS09F_TASK, "id": "c102", "slideshow": "fragment"},        # 102 — «При ежедневных взглядах…»
        ("02", "#107"): {"task": VIS09F_TASK, "id": "c107"},                                 # 107 — SRM
        ("02", "#110"): {"task": VIS09F_TASK, "id": "c110", "slideshow": "slide"},           # 110 — «Итоги»
        ("02", "ux2SehMCKRT6"): {"task": VIS09F_TASK, "slideshow": "fragment"},              # 12 — «Виды тестов»: контент
        ("02", "ZM2mdk8vdkwn"): {"task": VIS09F_TASK, "slideshow": "fragment"},              # 43 — «Статистические критерии»: контент
        ("02", "0TbNDT6sd4LV"): {"task": VIS09F_TASK, "slideshow": "fragment"},              # 93 — «Основные проблемы тестов»: контент
        ("02", "uXne4pn7mQgA"): {"task": VIS09F_TASK, "sha256": "f5e12c6fe8ab8fb58acc21c6283998bfd6afd28f11cfd4e5c5c3017d29702bd7",
                                 "slideshow": "fragment"},                                   # 5 — 02-1: source = P0+P1
    },
    "new": {
        ("02", "uXne4pn7mQgA-2"): {"task": VIS09F_TASK, "after": "uXne4pn7mQgA", "cell_type": "markdown",
                                    "sha256": "9acd9165203ed4de1545ad8823a92043a14bf3a66c8f9277a6ea159d9468d514",
                                    "metadata": {"id": "uXne4pn7mQgA-2", "slideshow": {"slide_type": "slide"}}},  # 02-1b
        ("02", "uXne4pn7mQgA-3"): {"task": VIS09F_TASK, "after": "uXne4pn7mQgA-2", "cell_type": "markdown",
                                    "sha256": "2f8b6d213a784b80f75888cb1147c39301e1e3f99529d0f929492845ed839cd1",
                                    "metadata": {"id": "uXne4pn7mQgA-3", "slideshow": {"slide_type": "slide"}}},  # 02-1c
    },
}
# VIS-20 (specs/VIS-20.md §5–§6): переделка колоды 02 по правилам слайдов VIS-19 — 14 изменённых ячеек
# (source: тезисы/планы/H3 у 02-1/1b/1c; «Что показывает вывод» убран; c110 — список) и 9 новых fragment-ячеек
# (планы 02-4/8/9/15, тезисы к hero 02-6/7, лиды сеток 02-14/17/18). Колода 22 (новых slide-меток нет), чтение 02 — 30,
# помеченных 53. Формат: cells — (занятие, id) -> {task, sha256}; new — (занятие, cid) -> {task, after, cell_type,
# sha256, metadata}. Критерий 1: VIS20-состояние пересекающихся ячеек допускают _vis09f_source_ok/
# _vis09f_state_errors/_pinned_vis09f_layer_errors/_pinned_vis08a_layer_errors; записи VIS09C (39) и VIS09F (19+2) и их
# счётчики не меняются.
VIS20_TASK = "VIS-20"
VIS20_KEYS = ["02"]
PINNED_EDITS_VIS20 = {
    "cells": {
        ("02", "uXne4pn7mQgA"): {"task": VIS20_TASK, "sha256": "39f01a790515ce4acafef13a1e3f36903ae4071bfda184549c5444e5433e1abb"},
        ("02", "uXne4pn7mQgA-2"): {"task": VIS20_TASK, "sha256": "cb5d28f84287cfe2d14361fd13cfab3701e5bbe4a5122a56cc4a97938fce5941"},
        ("02", "uXne4pn7mQgA-3"): {"task": VIS20_TASK, "sha256": "7478debbe8fd0f4918f45d23aeb144ba83a5207c3a7ec42a01a141ac7dd68f89"},
        ("02", "ux2SehMCKRT6"): {"task": VIS20_TASK, "sha256": "d11eae31d8ff3e35dcf8a3f08afc871e67d29686dd22f81bb1f8c06d9cde4a31"},
        ("02", "F5iuu1ofk41B"): {"task": VIS20_TASK, "sha256": "fa029c1352267eb1d1346a4505027d043290f2bfb83c4785f3658bafd849ec28"},
        ("02", "v3-02-sample-size"): {"task": VIS20_TASK, "sha256": "e50dcb5e84f185ffe62d359eef761915f6bc48694ef4134a85b795d7ed85fb38"},
        ("02", "ZM2mdk8vdkwn"): {"task": VIS20_TASK, "sha256": "8f5f31967cecc86aa61c51150984d72093f48d4c612474d5c4bcad4fd23566bf"},
        ("02", "v3-02-ztest"): {"task": VIS20_TASK, "sha256": "61cad6d98cc519cee4a3cfca4206470e55a4c25b39a9bd79c5537f2c7bc761fd"},
        ("02", "v3-02-ttests"): {"task": VIS20_TASK, "sha256": "c9bca27490f3da1fa6b732527a5e1071cd8043c7ae312dac42fc3d648dac45c7"},
        ("02", "v3-02-chi2"): {"task": VIS20_TASK, "sha256": "3e49bbd867e4faafe7fddadc838b209b632808f4c6cf93fca9d766c983e6cab5"},
        ("02", "v3-02-mw"): {"task": VIS20_TASK, "sha256": "e38a1a3294654b47f000058c5a8aed25ab8297d8d4a7395021dc34da6a9e7a4b"},
        ("02", "v3-02-bootstrap"): {"task": VIS20_TASK, "sha256": "f85b75b02943ee0a51ff69683dba3af03a4a8ea1a6a99c9aa2b20cb80cfa951b"},
        ("02", "0TbNDT6sd4LV"): {"task": VIS20_TASK, "sha256": "8cb8cdcb04fac8897905df7f7a34d3f7ea2eb5b4b12df632bfed115b716e7ceb"},
        ("02", "c110"): {"task": VIS20_TASK, "sha256": "44c425431098350e41abb155fc630a78922e1b217746a37d6c41172684099a7e"},
    },
    "new": {
        ("02", "vis20-02-pipeline-plan"): {"task": VIS20_TASK, "after": "rSIMbd32tDQs", "cell_type": "markdown",
                                            "sha256": "128a26f9aa587ad40751d9885fc366317a5d493d6f3d6726002730789ebf71d4",
                                            "metadata": {"id": "vis20-02-pipeline-plan",
                                                         "slideshow": {"slide_type": "fragment"}}},
        ("02", "vis20-02-test-goals"): {"task": VIS20_TASK, "after": "c15", "cell_type": "markdown",
                                         "sha256": "f0332c4d706a2584428d0924cfc10993feb30a840b288ff852a9466f89d7d79a",
                                         "metadata": {"id": "vis20-02-test-goals",
                                                      "slideshow": {"slide_type": "fragment"}}},
        ("02", "vis20-02-test-direction"): {"task": VIS20_TASK, "after": "c18", "cell_type": "markdown",
                                             "sha256": "f2dab1569bda567ca2ab57af131f5ec91db8134edb58e66c62ce315db992cd52",
                                             "metadata": {"id": "vis20-02-test-direction",
                                                          "slideshow": {"slide_type": "fragment"}}},
        ("02", "vis20-02-formalization-plan"): {"task": VIS20_TASK, "after": "yrhf9Bwpp1ul", "cell_type": "markdown",
                                                 "sha256": "0ffa8dcdde1f2e815b496b546a8c305821e75d42bf97d75faf089e8482dbf094",
                                                 "metadata": {"id": "vis20-02-formalization-plan",
                                                              "slideshow": {"slide_type": "fragment"}}},
        ("02", "vis20-02-metrics-plan"): {"task": VIS20_TASK, "after": "C7EexPnndybG", "cell_type": "markdown",
                                           "sha256": "df7a86a0a7f8aee349271b4b017b65be66445a3fe6e744dcbc7e012dfc86af71",
                                           "metadata": {"id": "vis20-02-metrics-plan",
                                                        "slideshow": {"slide_type": "fragment"}}},
        ("02", "vis20-02-nonparam-plan"): {"task": VIS20_TASK, "after": "--ELfN5-UO55", "cell_type": "markdown",
                                            "sha256": "8998e4bd80fd910153323d888b49c3885f71b8de7d0fbddc1d144652b4ad68a0",
                                            "metadata": {"id": "vis20-02-nonparam-plan",
                                                         "slideshow": {"slide_type": "fragment"}}},
        ("02", "vis20-02-ttest-lead"): {"task": VIS20_TASK, "after": "A-r6XjYfUTiB", "cell_type": "markdown",
                                         "sha256": "8b6bde0e7815528bf81358ddf46408fdf33d0def7bbc432f09ae24efcf804469",
                                         "metadata": {"id": "vis20-02-ttest-lead",
                                                      "slideshow": {"slide_type": "fragment"}}},
        ("02", "vis20-02-mw-lead"): {"task": VIS20_TASK, "after": "ctYfLI8rUO9H", "cell_type": "markdown",
                                      "sha256": "9fdddb2a7024d59b4a07ca2f5f713bc9a4814da8ede3abc7b42a2ceb2aa4d2e6",
                                      "metadata": {"id": "vis20-02-mw-lead",
                                                   "slideshow": {"slide_type": "fragment"}}},
        ("02", "vis20-02-bootstrap-lead"): {"task": VIS20_TASK, "after": "qyv9t7hDUztC", "cell_type": "markdown",
                                             "sha256": "5c29ad7db41c9f5d7a6062c78aed3891f2799ee10026ff479c57674cd62deef9",
                                             "metadata": {"id": "vis20-02-bootstrap-lead",
                                                          "slideshow": {"slide_type": "fragment"}}},
    },
}
# VIS-17 (specs/VIS-17.md, Т.7): правка единственной ячейки ядра — `l06-design-plane` (л06): figsize 9×5 через
# `ax=` из ячейки + tight_layout. Занятия 10/16/17 вне CORE_KEYS — их границы держит tests/test_VIS17.py (VIS-154).
# Формат: (занятие, id) -> {task, sha256 `source`}. Слой поверх VIS-07 (новая ячейка l06-design-plane): VIS-07
# принимает sha VIS-17 для этой ячейки (`_vis17_cell_sha`), правило ячейки — `_pinned_cell_errors`/`_pinned_vis17_layer_errors`.
VIS17_TASK = "VIS-17"
VIS17_KEYS = ["06"]
PINNED_EDITS_VIS17 = {
    ("06", "l06-design-plane"): {"task": VIS17_TASK,
                                 "sha256": "11cd953ddb972ce1969d8c3d2a397017d102dde127f43da232fcf9c3fb09b87f"},
}
# Новые ячейки записей слоёв (ENV-37d — П1/П3, с якорем `after`; ENV-58a — л02; ENV-67 — л01, 02, 04–08; VIS-07 —
# л06/л07; VIS-09f — л02): на дереве они сдвигают позиции следующих ячеек, поэтому позиционные ключи «#i» (ENV-43: #41,
# #100; ENV-46: #99) разрешаются в проекции без них (_base_pos_cells).
# VIS-22 (specs/VIS-22.md, Т.4/Т.5/§6): правка source ячеек 02/16 — план занятия (ячейки 0) и размещение легенд
# фигур (bbox_to_anchor/loc/ncol/frameon/tight_layout); новые ячейки не добавляются (new: {}). Слой имеет приоритет
# над VIS09C/VIS08A/VIS09F/VIS20 для перечисленных ячеек (02 — в CORE_KEYS, 16 — вне, границы держат
# tests/test_VIS22.py и _pinned_vis22_layer_errors). Счётчики старших слоёв не меняются.
VIS22_TASK = "VIS-22"
VIS22_KEYS = ["02", "16"]
PINNED_EDITS_VIS22 = {
    "cells": {
        ("02", "#0"): {"task": VIS22_TASK, "sha256": "de86173ce4dc8002d5f8e7e51a394ce22001f7e2d8e586e6a17218ae56b2090f"},
        ("02", "6Ef-yx3Tjbls"): {"task": VIS22_TASK, "sha256": "21c7e84eb6ffe14887b628f22839f00220fe9be4de98f6186fffa540757af921"},
        ("02", "uDE0R3oOeeMP"): {"task": VIS22_TASK, "sha256": "343efa3979d3fbba6ded1e00dd641c68edaef746bf1b3dbf9891cf3b02cfd134"},
        ("02", "iGIwYXzdEJtL"): {"task": VIS22_TASK, "sha256": "b574e1271bb48eeb393f0bfb1aca72b1c00d881f0d811eb519d2b90d52e66a8b"},
        ("02", "JNAjYPDtFpqr"): {"task": VIS22_TASK, "sha256": "5e39ed8e3897837e9d08f2dc71264e6de6773f196a49694f84fd0ea09051eab0"},
        ("02", "wSztvHafQ2z0"): {"task": VIS22_TASK, "sha256": "a8495f4b3f8299b3a00ad6e11e4be67628c30bc22b907d5169548a7618d3c34d"},
        ("02", "Cqjv9hNrZXpa"): {"task": VIS22_TASK, "sha256": "b51056df504e2e6de465fd52f193e21b998de683e678a86e1bfae1c73905f714"},
        ("02", "c100"): {"task": VIS22_TASK, "sha256": "4b5ccdeab6f8672aa53926170a2b85235c3823918e869f4c8e0319320591456e"},
        ("16", "gen000"): {"task": VIS22_TASK, "sha256": "71d80dddf2c8113333642d70555c78c09c0cda5f305d64236a6fc6c2e3755323"},
        ("16", "gen048"): {"task": VIS22_TASK, "sha256": "a941dd3defa4207ef01af9d750a12022988f87603acfd5ab28d1d701c2070207"},
        ("16", "gen046"): {"task": VIS22_TASK, "sha256": "43c44b25e9f20746db17dd8c6cd86cf78ee3e694e624e079b05ab06beb479599"},
        ("16", "b10d-funnel"): {"task": VIS22_TASK, "sha256": "e158fb7760e05559557612d89ef1a90429582fa9a1f8a19f11ac5a2c2d0f378d"},
    },
    "new": {},
}
# VIS-24 (specs/VIS-24.md): χ²-фигура 02 JNAjYPDtFpqr — source ячейки (figsize=(21.5, 6), легенды после
# tight_layout, кегли по D3: без fontsize=10/14). Одна существующая ячейка 02, новых нет; слой имеет приоритет
# над VIS22/VIS08A/VIS09C для этой ячейки (outputs/execution_count/metadata не тронуты). Счётчики старших
# слоёв не меняются.
VIS24_TASK = "VIS-24"
VIS24_KEYS = ["02"]
PINNED_EDITS_VIS24 = {
    "cells": {
        ("02", "JNAjYPDtFpqr"): {"task": VIS24_TASK, "sha256": "c5936eaeb74f0f3b972416f01460e700edc0a83fec0e346d77176c932859727c"},
    },
    "new": {},
}


# VIS-21 (specs/VIS-21.md): l15 gen027 — ядро, РАЗРЕШЁННАЯ правка только цвета текста аннотаций heatmap
# (чернила по WCAG ≥ 4,5:1: _wcag_contrast/_cell_ink/_annot_ink + вызов _annot_ink(ax, ax.collections[0])).
# Только source; outputs/execution_count/metadata не тронуты (outputs не синхронизированы — как VIS-24).
# Новых ячеек нет; слой имеет приоритет над старшими слоями для этой ячейки.
VIS21_TASK = "VIS-21"
VIS21_KEYS = ["15"]
PINNED_EDITS_VIS21 = {
    "cells": {
        ("15", "gen027"): {"task": VIS21_TASK, "sha256": "1b68cbfdb845b5a98bfa14d7b75fd909d20acf653130758904e46394795125c9"},
    },
    "new": {},
}


def _vis21_cell_rec(key: str, rid: str) -> dict | None:
    """Запись PINNED_EDITS_VIS21['cells'] для ячейки занятия key по id или None."""
    rec = PINNED_EDITS_VIS21["cells"].get((key, rid))
    return rec if rec is not None and rec.get("task") == VIS21_TASK else None


# VIS-21: guard-исключение критерия 1 для ячеек 01/08 (они в CORE_KEYS после VIS-26/VIS-30): source-ячейки
# Gf7CoFW24qyR (01) и gen105 (08) — ровно sha VIS-21 (чернила аннотаций); outputs/metadata/прочие ячейки —
# общее правило, состав — tests/test_VIS21.py (VIS-176). Само ядро ADR 03/07/12/15/П1–П2: только ('15','gen027')
# через PINNED_EDITS_VIS21 выше.
VIS21_GUARD = {
    ("01", "Gf7CoFW24qyR"): "2d1a3388ac8f222ae00dc0772eaf3ea2b020f3f986a68fa9403d051f7a590797",
    ("08", "gen105"): "01f313cff1a11887abf87cfa0f96f1e966abf8680c41fe3571005c044e7897a8",
}


def _vis21_cell_sha(key: str, rid: str) -> str | None:
    """sha256 source VIS-21 для ячейки слоя (15 gen027) или guard-исключения (01/08); иначе None."""
    rec = _vis21_cell_rec(key, rid)
    if rec is not None:
        return rec.get("sha256")
    return VIS21_GUARD.get((key, rid))


def _pinned_vis21_cell_rec(key: str, i: int, cid):
    """Запись PINNED_EDITS_VIS21['cells'] для ячейки позиции i занятия key или None (крюк _notebook_errors):
    ключ — id, для ячейки без id — «#<позиция>»."""
    for rid in ((cid,) if cid else ()) + (f"#{i}", f"c{i}"):
        rec = PINNED_EDITS_VIS21["cells"].get((key, rid))
        if rec is not None and rec.get("task") == VIS21_TASK:
            return rec
    return None


def _pinned_vis21_layer_errors(base: str, head: Path = REPO, late_nb: dict | None = None) -> list[str]:
    """Защита записи PINNED_EDITS_VIS21 (l15 gen027 — чернила аннотаций) на дереве head (пустой список = норма):
    (1) одна задача VIS-21, занятие ['15'], ровно 1 существующая ячейка, новых нет;
    (2) каждая записанная ячейка есть на дереве и её source == sha256 записи (иначе — «мертва»/не совпадает);
    (3) outputs/metadata/execution_count записанной ячейки не проверяются здесь — их держит критерий 1.
    """
    recs = list(PINNED_EDITS_VIS21["cells"].values())
    if ({r.get("task") for r in recs} != {VIS21_TASK}
            or VIS21_KEYS != ["15"]
            or {k for k, _ in PINNED_EDITS_VIS21["cells"]} != set(VIS21_KEYS)
            or len(PINNED_EDITS_VIS21["cells"]) != 1
            or len(PINNED_EDITS_VIS21.get("new") or {}) != 0):
        return [f"VIS-21: запись обязана называть одну задачу {VIS21_TASK}, занятие {VIS21_KEYS}, "
                f"1 существующую ячейку и 0 новых"]
    errs: list[str] = []
    key = VIS21_KEYS[0]
    h_nb = (late_nb or {}).get(key)
    if h_nb is None:
        h_nb = _head_nb(head, _env42b_rel(base, key)) if Path(head) == Path(REPO) else _load(_lec_nb(Path(head), base, key))
    by_id = {}
    for i, c in enumerate(h_nb["cells"]):
        by_id[_cell_id(c) or f"#{i}"] = c
    for (k, rid), rec in sorted(PINNED_EDITS_VIS21["cells"].items()):
        h = by_id.get(rid)
        if h is None:
            errs.append(f"{k}: запись {rid} ({VIS21_TASK}): ячейки на дереве нет")
            continue
        if _sha256(_src(h).encode("utf-8")) != rec["sha256"]:
            errs.append(f"{k}: запись {rid} ({VIS21_TASK}): source не совпадает с зарегистрированным (sha256)")
    return errs


def _vis24_cell_rec(key: str, rid: str) -> dict | None:
    """Запись PINNED_EDITS_VIS24['cells'] для ячейки занятия key по id или None."""
    rec = PINNED_EDITS_VIS24["cells"].get((key, rid))
    return rec if rec is not None and rec.get("task") == VIS24_TASK else None


def _vis24_cell_sha(key: str, rid: str) -> str | None:
    """sha256 source VIS-24 для пересекающейся ячейки (допуск старшим слоям VIS22/VIS08A) или None."""
    rec = _vis24_cell_rec(key, rid)
    return rec.get("sha256") if rec is not None else None


def _pinned_vis24_cell_rec(key: str, i: int, cid):
    """Запись PINNED_EDITS_VIS24['cells'] для ячейки позиции i занятия key или None (крюк _notebook_errors):
    ключ — id, для ячейки без id — «#<позиция>»."""
    for rid in ((cid,) if cid else ()) + (f"#{i}", f"c{i}"):
        rec = PINNED_EDITS_VIS24["cells"].get((key, rid))
        if rec is not None and rec.get("task") == VIS24_TASK:
            return rec
    return None


def _pinned_vis24_layer_errors(base: str, head: Path = REPO, late_nb: dict | None = None) -> list[str]:
    """Защита записи PINNED_EDITS_VIS24 (χ²-фигура 02) на дереве head (пустой список = норма):
    (1) одна задача VIS-24, занятие ['02'], ровно 1 существующая ячейка, новых нет;
    (2) каждая записанная ячейка есть на дереве и её source == sha256 записи (иначе — «мертва»/не совпадает);
    (3) outputs/metadata/execution_count записанной ячейки не проверяются здесь — их держит критерий 1.
    """
    recs = list(PINNED_EDITS_VIS24["cells"].values())
    if ({r.get("task") for r in recs} != {VIS24_TASK}
            or VIS24_KEYS != ["02"]
            or {k for k, _ in PINNED_EDITS_VIS24["cells"]} != set(VIS24_KEYS)
            or len(PINNED_EDITS_VIS24["cells"]) != 1
            or len(PINNED_EDITS_VIS24.get("new") or {}) != 0):
        return [f"VIS-24: запись обязана называть одну задачу {VIS24_TASK}, занятие {VIS24_KEYS}, "
                f"1 существующую ячейку и 0 новых"]
    errs: list[str] = []
    key = VIS24_KEYS[0]
    h_nb = (late_nb or {}).get(key)
    if h_nb is None:
        h_nb = _head_nb(head, _env42b_rel(base, key)) if Path(head) == Path(REPO) else _load(_lec_nb(Path(head), base, key))
    by_id = {}
    for i, c in enumerate(h_nb["cells"]):
        by_id[_cell_id(c) or f"#{i}"] = c
    for (k, rid), rec in sorted(PINNED_EDITS_VIS24["cells"].items()):
        h = by_id.get(rid)
        if h is None:
            errs.append(f"{k}: запись {rid} ({VIS24_TASK}): ячейки на дереве нет")
            continue
        if _sha256(_src(h).encode("utf-8")) != rec["sha256"]:
            errs.append(f"{k}: запись {rid} ({VIS24_TASK}): source не совпадает с зарегистрированным (sha256)")
    return errs


# VIS-25 (specs/VIS-25.md, Т.4/§3.4): колода 02 по плану заказчика — 24 переписанных markdown-ячейки (source),
# 21 метка metadata.slideshow (2 slide, 4 fragment, 15 снятых) и 22 новых ячейки (16 markdown + 6 code-схем).
# Слой имеет приоритет над VIS09C/VIS09F/VIS08A/VIS20/VIS22/ENV-43 для перечисленных ячеек; счётчики
# старших слоёв не меняются; новые id входят в INSERTED_CELL_IDS (проекция позиционных ключей #i).
VIS25_TASK = "VIS-25"
VIS25_KEYS = ["02"]
PINNED_EDITS_VIS25 = {
    "cells": {},
    "marks": {
        ("02", "ccHNAKI-eeR2"): {"task": VIS25_TASK, "slideshow": {"slide_type": "fragment"}},
        ("02", "uXne4pn7mQgA"): {"task": VIS25_TASK, "slideshow": None},
        ("02", "vis20-02-test-goals"): {"task": VIS25_TASK, "slideshow": None},
        ("02", "vis20-02-test-direction"): {"task": VIS25_TASK, "slideshow": None},
        ("02", "F5iuu1ofk41B"): {"task": VIS25_TASK, "slideshow": None},
        ("02", "v3-02-sample-size"): {"task": VIS25_TASK, "slideshow": None},
        ("02", "v3-02-ztest"): {"task": VIS25_TASK, "slideshow": None},
        ("02", "vis20-02-ttest-lead"): {"task": VIS25_TASK, "slideshow": None},
        ("02", "v3-02-ttests"): {"task": VIS25_TASK, "slideshow": None},
        ("02", "--ELfN5-UO55"): {"task": VIS25_TASK, "slideshow": None},
        ("02", "vis20-02-nonparam-plan"): {"task": VIS25_TASK, "slideshow": None},
        ("02", "v3-02-chi2"): {"task": VIS25_TASK, "slideshow": None},
        ("02", "vis20-02-mw-lead"): {"task": VIS25_TASK, "slideshow": None},
        ("02", "v3-02-mw"): {"task": VIS25_TASK, "slideshow": None},
        ("02", "vis20-02-bootstrap-lead"): {"task": VIS25_TASK, "slideshow": None},
        ("02", "v3-02-bootstrap"): {"task": VIS25_TASK, "slideshow": None},
    },
    "new": {
        ("02", "vis25-02-fig-ab"): {"task": VIS25_TASK, "after": "pCN3YAobmTzY", "cell_type": "code",
                               "sha256": "89a21f6f4f6d07b454409bc42764bd9e70e4fd84fabbc64567199d301292382f",
                               "metadata": {"id": "vis25-02-fig-ab", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("02", "vis25-02-intro"): {"task": VIS25_TASK, "after": "vis25-02-fig-ab", "cell_type": "markdown",
                               "sha256": "9cefb4a2c7b7ff92fb6b5744d3da9035988459fec664d2828bd33697da5a4017",
                               "metadata": {"id": "vis25-02-intro", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("02", "vis25-02-fig-universes"): {"task": VIS25_TASK, "after": "uXne4pn7mQgA", "cell_type": "code",
                               "sha256": "aa3e1feda41e54f53d6cf51e1385bcd080f2266b5fcf5884e33669753ffebf20",
                               "metadata": {"id": "vis25-02-fig-universes", "slideshow": {"slide_type": "slide", "only": True}}},
        ("02", "vis25-02-ideal"): {"task": VIS25_TASK, "after": "vis25-02-fig-universes", "cell_type": "markdown",
                               "sha256": "33377542df475113e706d62df97a8023e6d21a56e56572927ee335ae0dc8addb",
                               "metadata": {"id": "vis25-02-ideal", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("02", "vis25-02-evidence"): {"task": VIS25_TASK, "after": "vis25-02-ideal", "cell_type": "markdown",
                               "sha256": "3f7fec9bcf676c87a981a2b5a36f82bbdd6c34380bfba3c2b6021eae6bf00773",
                               "metadata": {"id": "vis25-02-evidence", "slideshow": {"slide_type": "slide", "only": True}}},
        ("02", "vis25-02-fig-pyramid"): {"task": VIS25_TASK, "after": "vis25-02-evidence", "cell_type": "code",
                               "sha256": "de1e7204e38dc3d4c76c50499c1d26c4541f4775dc1d2286d359f8fc38509ea9",
                               "metadata": {"id": "vis25-02-fig-pyramid", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("02", "vis25-02-fig-randomization"): {"task": VIS25_TASK, "after": "vis25-02-fig-pyramid", "cell_type": "code",
                               "sha256": "230e8bf93a9ab1bae90db523791c3b8e45a380b95e4b3e7fc0699f74391a33d3",
                               "metadata": {"id": "vis25-02-fig-randomization", "slideshow": {"slide_type": "slide", "only": True}}},
        ("02", "vis25-02-fig-why-random"): {"task": VIS25_TASK, "after": "uXne4pn7mQgA-2", "cell_type": "code",
                               "sha256": "616e1a9ef5b883859402fd30d12a4cf5dc4db56108f5d9338e53e6c94bbdc852",
                               "metadata": {"id": "vis25-02-fig-why-random", "slideshow": {"slide_type": "slide", "only": True}}},
        ("02", "vis25-02-goals"): {"task": VIS25_TASK, "after": "R-nEelZILGkU", "cell_type": "markdown",
                               "sha256": "b54c4463c8c8fcbc4856b7b71c37c565f629efb369750989522d9ea2e3fa2dd7",
                               "metadata": {"id": "vis25-02-goals", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("02", "vis25-02-sides"): {"task": VIS25_TASK, "after": "Yu17ZIC7SgiU", "cell_type": "markdown",
                               "sha256": "25092c1636a4a3581e9c1db2014d617ff1c804a06057ee44f3cfe36ce1c79b5c",
                               "metadata": {"id": "vis25-02-sides", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("02", "vis25-02-designs"): {"task": VIS25_TASK, "after": "mrFtwesiSkdM", "cell_type": "markdown",
                               "sha256": "847c86ab13057917ab642f17b6d9ebc4ea3d3c4d6f6451273abeb0ddfa277661",
                               "metadata": {"id": "vis25-02-designs", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("02", "vis25-02-errors"): {"task": VIS25_TASK, "after": "EZ_d373QgZyL", "cell_type": "markdown",
                               "sha256": "f4dbbbd86a98b24c989837fb414898cd278112fc37a7605442d026337e200051",
                               "metadata": {"id": "vis25-02-errors", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("02", "vis25-02-mde"): {"task": VIS25_TASK, "after": "uTzY45NLdXCm", "cell_type": "markdown",
                               "sha256": "3e0144d53c2043c307daf3b487f6995d63e34989bfaa408cce2b87feb758db9f",
                               "metadata": {"id": "vis25-02-mde", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("02", "vis25-02-sample-size"): {"task": VIS25_TASK, "after": "v3-02-sample-size", "cell_type": "markdown",
                               "sha256": "e0a3ccba1340450b0db3ec34235c709809bc57635178c1d35aaeae26351df4ef",
                               "metadata": {"id": "vis25-02-sample-size", "slideshow": {"slide_type": "slide", "only": True}}},
        ("02", "vis25-02-fig-criterion"): {"task": VIS25_TASK, "after": "ZM2mdk8vdkwn", "cell_type": "code",
                               "sha256": "e209d3718bb8ef34b9739de58c37a80895b994c68abfaa410f8791489cdad3fc",
                               "metadata": {"id": "vis25-02-fig-criterion", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("02", "vis25-02-ztest"): {"task": VIS25_TASK, "after": "OzbHpIzQUOvs", "cell_type": "markdown",
                               "sha256": "59bf2fb25fe2b05a9981c10d5b0c63f4f1c59707f9809d5daa39712296424119",
                               "metadata": {"id": "vis25-02-ztest", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("02", "vis25-02-ttest"): {"task": VIS25_TASK, "after": "A-r6XjYfUTiB", "cell_type": "markdown",
                               "sha256": "680c8b45434c6b255497d93749b5b1b6f5019733f0e9cb9fb8da9ee81753751f",
                               "metadata": {"id": "vis25-02-ttest", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("02", "vis25-02-chi2"): {"task": VIS25_TASK, "after": "JzbqcXGjUnYb", "cell_type": "markdown",
                               "sha256": "8f6b63fa87b8a71e3dca22251b39fc26b64025feab6e02b8573107d1be94b617",
                               "metadata": {"id": "vis25-02-chi2", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("02", "vis25-02-mw"): {"task": VIS25_TASK, "after": "ctYfLI8rUO9H", "cell_type": "markdown",
                               "sha256": "b7882ee743c5f5104f061052c081854662061ab77b5522a3aa7de4ccb78b2355",
                               "metadata": {"id": "vis25-02-mw", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("02", "vis25-02-bootstrap"): {"task": VIS25_TASK, "after": "qyv9t7hDUztC", "cell_type": "markdown",
                               "sha256": "2b34b95d31b4ad5421ffbc9ed57eccf8dd69dbddd2ce5c754c8b29958094c8c0",
                               "metadata": {"id": "vis25-02-bootstrap", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("02", "vis25-02-homogeneity"): {"task": VIS25_TASK, "after": "MGErWemOD2kU", "cell_type": "markdown",
                               "sha256": "cad1f09351df72c892e4e245be636aeab3b17588e0b1ce8de856cbb3b7681acd",
                               "metadata": {"id": "vis25-02-homogeneity", "slideshow": {"slide_type": "slide", "only": True}}},
        ("02", "vis25-02-randomization-violations"): {"task": VIS25_TASK, "after": "vis25-02-homogeneity", "cell_type": "markdown",
                               "sha256": "8cf87f4b5c13069be19b8a3fbe06232035e86c06a1ea349cf9bd6f8913529b38",
                               "metadata": {"id": "vis25-02-randomization-violations", "slideshow": {"slide_type": "slide", "only": True}}},
    },
}

def _vis25_cell_rec(key: str, rid: str) -> dict | None:
    """Запись PINNED_EDITS_VIS25['cells'] для ячейки занятия key по id или None."""
    rec = PINNED_EDITS_VIS25["cells"].get((key, rid))
    return rec if rec is not None and rec.get("task") == VIS25_TASK else None


def _vis25_cell_sha(key: str, rid: str) -> str | None:
    """sha256 source VIS-25 для пересекающейся ячейки (допуск старшим слоям) или None; ключ «#100» — запись c100."""
    rec = _vis25_cell_rec(key, rid)
    if rec is None and rid.startswith("#"):
        rec = _vis25_cell_rec(key, "c" + rid[1:])
    return rec.get("sha256") if rec is not None else None


def _at_anchor_through_vis25(ids: list, cid, after) -> bool:
    """Якорь с учётом вставок VIS-25 и VIS-30: перед cid могут стоять только новые ячейки VIS-25/VIS-30."""
    if ids.count(cid) != 1:
        return False
    j = ids.index(cid) - 1
    v25_new = {c for _, c in PINNED_EDITS_VIS25["new"]} | {c for _, c in PINNED_EDITS_VIS30["new"]}
    while j >= 0 and ids[j] in v25_new:
        j -= 1
    return j >= 0 and ids[j] == after


def _pinned_vis25_cell_rec(key: str, i: int, cid) -> dict | None:
    """Запись слоя VIS-25 (cells и/или marks) для ячейки позиции i занятия key или None (крюк _notebook_errors).
    Возвращает {"sha256"?, "has_mark"?, "slideshow"?}."""
    for rid in ((cid,) if cid else ()) + (f"#{i}", f"c{i}"):
        cell = PINNED_EDITS_VIS25["cells"].get((key, rid))
        mark = PINNED_EDITS_VIS25["marks"].get((key, rid))
        out = {}
        if cell is not None and cell.get("task") == VIS25_TASK:
            out["sha256"] = cell["sha256"]
        if mark is not None and mark.get("task") == VIS25_TASK:
            out["has_mark"] = True
            sw = mark.get("slideshow")
            out["slideshow"] = sw.get("slide_type") if isinstance(sw, dict) else None
        if out:
            return out
    return None


def _pinned_vis25_new_cells(key: str) -> dict:
    """{id новой ячейки: запись} занятия key (запись с якорем after)."""
    return {cid: rec for (k, cid), rec in PINNED_EDITS_VIS25["new"].items()
            if k == key and rec.get("task") == VIS25_TASK}


def _vis25_expected_meta(key: str, rid: str, b: dict, role, extra_id, vis25_rec: dict | None) -> dict:
    """Ожидаемый metadata ячейки после VIS-25: metadata базы + аддитивный id VIS09F + slideshow (VIS-25 marks
    перекрывает роль старших слоёв; None в marks — slideshow снят)."""
    bm = dict((b.get("metadata") or {}))
    if extra_id is not None and "id" not in bm:
        bm["id"] = extra_id
    if vis25_rec is not None and "has_mark" in vis25_rec:
        if vis25_rec.get("slideshow") is not None:
            bm["slideshow"] = {"slide_type": vis25_rec["slideshow"]}
        else:
            bm.pop("slideshow", None)
    elif role is not None and "slideshow" not in bm:
        bm["slideshow"] = {"slide_type": role}
    return bm


def _vis25_state_errors(label: str, key: str, rid: str, b: dict, h: dict, vis25_rec: dict,
                        role=None, extra_id=None) -> list[str]:
    """Правило состояния записанной ячейки VIS-25 (пустой список = норма): source — ровно sha256 записи, если она
    есть, иначе базовый; metadata — база + id VIS09F + slideshow по VIS-25/старшему слою; прочие ключи, тип и id
    равны базе (outputs markdown равны базе)."""
    errs: list[str] = []
    if (h.get("metadata") or {}) != _vis25_expected_meta(key, rid, b, role, extra_id, vis25_rec):
        errs.append(f"{label}: metadata не совпадает с зарегистрированным {VIS25_TASK}")
    if vis25_rec.get("sha256"):
        if _sha256(_src(h).encode("utf-8")) != vis25_rec["sha256"]:
            errs.append(f"{label}: source не совпадает с зарегистрированным {VIS25_TASK} (sha256)")
    elif not _vis09f_source_ok(key, rid, b, h):
        errs.append(f"{label}: source изменён")
    if b.get("cell_type") != h.get("cell_type"):
        errs.append(f"{label}: тип изменён")
    bid, hid = _cell_id(b), _cell_id(h)
    if extra_id is not None:
        if bid is not None:
            errs.append(f"{label}: id на базе уже есть")
        elif hid != extra_id:
            errs.append(f"{label}: id изменён")
    elif bid != hid:
        errs.append(f"{label}: id изменён")
    errs += [f"{label}: {k} изменён" for k in sorted(set(b) | set(h))
             if k not in ("outputs", "source", "id", "cell_type", "metadata") and b.get(k) != h.get(k)]
    if b.get("cell_type") != "code" and b.get("outputs") != h.get("outputs"):
        errs.append(f"{label}: outputs изменён")
    return errs


def _at_anchor_skip_vis30(ids: list, cid, after) -> bool:
    """Якорь с учётом вставок VIS-30: между якорем и cid могут стоять только клоны slides-only слоя."""
    if ids.count(cid) != 1:
        return False
    j = ids.index(cid) - 1
    v30_new = {c for _, c in PINNED_EDITS_VIS30["new"]}
    while j >= 0 and ids[j] in v30_new:
        j -= 1
    return j >= 0 and ids[j] == after


def _pinned_vis25_new_cell_errors(tag: str, key: str, h_nb: dict, new: dict) -> list[str]:
    """Записанные новые ячейки VIS-25 (16 markdown + 6 code): ровно одна, сразу после якоря; cell_type/metadata по
    записи; без top-level id; markdown — ключи {cell_type, metadata, source}; code — плюс outputs/execution_count;
    source — ровно sha256 записи."""
    errs: list[str] = []
    ids = [_cell_id(c) for c in h_nb["cells"]]
    for cid, rec in sorted(new.items()):
        if cid not in ids:
            continue   # нетронутая копия базы проходит критерий 1; пропажу ловит _pinned_vis25_layer_errors
        hits = [c for c in h_nb["cells"] if _cell_id(c) == cid]
        if len(hits) != 1:
            errs.append(f"{tag}: запись {cid}: новая ячейка встречается {len(hits)} раз(а)")
            continue
        h = hits[0]
        if not _at_anchor_skip_vis30(ids, cid, rec["after"]):
            errs.append(f"{tag}: запись {cid}: новая ячейка стоит не после {rec['after']}")
        for k, want in (("cell_type", rec.get("cell_type")), ("metadata", rec["metadata"])):
            if h.get(k) != want:
                errs.append(f"{tag}: запись {cid}: {k} не совпадает с зарегистрированным {VIS25_TASK}")
        if "id" in h:
            errs.append(f"{tag}: запись {cid}: top-level id у новой ячейки")
        if rec.get("cell_type") == "markdown":
            if set(h) != {"cell_type", "metadata", "source"}:
                errs.append(f"{tag}: запись {cid}: ключи новой markdown-ячейки {sorted(set(h))}")
        else:
            if set(h) != {"cell_type", "execution_count", "metadata", "outputs", "source"}:
                errs.append(f"{tag}: запись {cid}: ключи новой code-ячейки {sorted(set(h))}")
            if not isinstance(h.get("execution_count"), int):
                errs.append(f"{tag}: запись {cid}: execution_count новой code-ячейки не целый")
            if not isinstance(h.get("outputs"), list) or not h.get("outputs"):
                errs.append(f"{tag}: запись {cid}: у новой code-ячейки нет outputs")
        if _sha256(_src(h).encode("utf-8")) != rec["sha256"]:
            errs.append(f"{tag}: запись {cid}: source не совпадает с зарегистрированным {VIS25_TASK} (sha256)")
    return errs


def _pinned_vis25_layer_errors(base: str, head: Path = REPO, late_nb: dict | None = None) -> list[str]:
    """Защита записи PINNED_EDITS_VIS25 (колода 02 по плану заказчика) на дереве head (пустой список = норма):
    (1) одна задача VIS-25, занятие 02, 24 source-ячейки, 21 метка (2 slide, 4 fragment, 15 None), 22 новых;
    (2) счётчики старших слоёв прежние (VIS07 8, VIS09C 39, VIS09F 19+2, VIS08A 46+4+18, VIS20 14+9, VIS22 12,
        VIS17 1), все новые id в INSERTED_CELL_IDS;
    (3) каждая записанная ячейка на дереве с зарегистрированным sha256/slideshow; новые — после якорей, с
        зарегистрированными cell_type/metadata/sha256; пропавшая запись — «мертва»."""
    recs = [*PINNED_EDITS_VIS25["cells"].values(), *PINNED_EDITS_VIS25["marks"].values(),
            *PINNED_EDITS_VIS25["new"].values()]
    if ({r.get("task") for r in recs} != {VIS25_TASK}
            or VIS25_KEYS != ["02"]
            or not ({k for k, _ in PINNED_EDITS_VIS25["cells"]} <= set(VIS25_KEYS))
            or {k for k, _ in PINNED_EDITS_VIS25["marks"]} != set(VIS25_KEYS)
            or {k for k, _ in PINNED_EDITS_VIS25["new"]} != set(VIS25_KEYS)
            or PINNED_EDITS_VIS25["cells"] != {} or len(PINNED_EDITS_VIS25["marks"]) != 16
            or len(PINNED_EDITS_VIS25["new"]) != 22
            or not set(VIS25_KEYS) <= set(CORE_KEYS) or set(VIS25_KEYS) & set(ADR_CORE)):
        return [f"VIS-25: запись обязана называть одну задачу {VIS25_TASK}, занятие {VIS25_KEYS}, "
                f"0 существующих, 16 меток и 22 новые ячейки"]
    if (len(PINNED_EDITS_VIS07) != 8 or len(PINNED_EDITS_VIS09C) != 39
            or len(PINNED_EDITS_VIS09F["cells"]) != 19 or len(PINNED_EDITS_VIS09F["new"]) != 2
            or len(PINNED_EDITS_VIS08A["cells"]) != 46 or len(PINNED_EDITS_VIS08A["deleted"]) != 4
            or len(PINNED_EDITS_VIS08A["files"]) != 18
            or len(PINNED_EDITS_VIS20["cells"]) != 14 or len(PINNED_EDITS_VIS20["new"]) != 9
            or len(PINNED_EDITS_VIS22["cells"]) != 12 or len(PINNED_EDITS_VIS17) != 1):
        return ["VIS-25: счётчики старших слоёв (VIS07 8, VIS09C 39, VIS09F 19+2, VIS08A 46+4+18, "
                "VIS20 14+9, VIS22 12, VIS17 1) обязаны остаться прежними"]
    errs: list[str] = []
    missing_ins = sorted(cid for _, cid in PINNED_EDITS_VIS25["new"] if cid not in INSERTED_CELL_IDS)
    if missing_ins:
        errs.append(f"VIS-25: новые id вне INSERTED_CELL_IDS: {missing_ins}")
    key = "02"
    rel = _env42b_rel(base, key)
    b_nb = _base_nb(base, rel)
    if late_nb is not None:
        h_nb = late_nb
        if isinstance(h_nb, dict) and "cells" not in h_nb and "02" in h_nb:
            h_nb = h_nb["02"]
    else:
        h_nb = _head_nb(head, rel) if Path(head) == Path(REPO) else _load(_lec_nb(Path(head), base, key))
    for (_, rid), rec in sorted(PINNED_EDITS_VIS25["cells"].items()):
        h = _pinned_cell(h_nb, rid, key)
        if h is None:
            errs.append(f"{key}: запись {rid} ({VIS25_TASK}): ячейки на дереве нет")
            continue
        if _sha256(_src(h).encode("utf-8")) != rec["sha256"]:
            errs.append(f"{key}: запись {rid} ({VIS25_TASK}): source не совпадает с зарегистрированным (sha256)")
    for (_, rid), rec in sorted(PINNED_EDITS_VIS25["marks"].items()):
        h = _pinned_cell(h_nb, rid, key)
        if h is None:
            errs.append(f"{key}: запись {rid} ({VIS25_TASK}): ячейки на дереве нет")
            continue
        sw = (h.get("metadata") or {}).get("slideshow")
        if sw != rec.get("slideshow"):
            errs.append(f"{key}: запись {rid} ({VIS25_TASK}): slideshow {sw!r} != {rec.get('slideshow')!r}")
    pos_by_obj = {id(c): k for k, c in enumerate(h_nb["cells"])}
    order = []
    for (_, rid) in PINNED_EDITS_VIS25["cells"]:
        h = _pinned_cell(h_nb, rid, key)
        if h is not None:
            order.append(pos_by_obj.get(id(h), -1))
    if order != sorted(order) or any(x < 0 for x in order):
        errs.append(f"{key}: порядок записанных ячеек {VIS25_TASK} изменён")
    ids = [_cell_id(c) for c in h_nb["cells"]]
    for cid, rec in sorted(_pinned_vis25_new_cells(key).items()):
        if cid not in ids:
            errs.append(f"{key}: запись {cid} ({VIS25_TASK}) мертва: ячейки на дереве нет")
            continue
        hits = [c for c in h_nb["cells"] if _cell_id(c) == cid]
        if len(hits) != 1:
            errs.append(f"{key}: запись {cid}: новая ячейка встречается {len(hits)} раз(а)")
            continue
        h = hits[0]
        if not _at_anchor_skip_vis30(ids, cid, rec["after"]):
            errs.append(f"{key}: запись {cid}: новая ячейка стоит не после {rec['after']}")
        for k, want in (("cell_type", rec["cell_type"]), ("metadata", rec["metadata"])):
            if h.get(k) != want:
                errs.append(f"{key}: запись {cid} ({VIS25_TASK}): {k} не совпадает с зарегистрированным")
        if _sha256(_src(h).encode("utf-8")) != rec["sha256"]:
            errs.append(f"{key}: запись {cid} ({VIS25_TASK}): source не совпадает с зарегистрированным (sha256)")
    return errs


# L01-01 (specs/L01-01.md): полная переработка лекции 01 — убрана вводная часть и старое задание B12a,
# добавлены кластерный/блочный бутстреп и мини-демо «Новогодний экспресс» (+ demo/* и новый README).
# Слой поверх критерия 1: ноутбук дерева сверяется с состоянием HEAD (до L01-01), а не с базой AI-04 —
# состояние HEAD принято прежними слоями. Удалённые ячейки HEAD отсутствуют, изменённые — ровно
# зарегистрированный sha256 source, прочие ячейки HEAD побайтно равны; новые — после якорей,
# cell_type/metadata/sha256 по записи; файлы — по sha256. Числа: 46 удалённых, 2 изменённые, 22 новые.
L0101_TASK = "L01-01"
L0101_KEYS = ["01"]
# Базовая линия до L01-01 (main@ddf4a0a). После коммита L01-01 «HEAD» уже переработан, поэтому
# ссылки слоя на прежнее состояние должны быть заморожены, а не читать движущийся HEAD.
L0101_BASE = "ddf4a0aa5abb74158077223784b45b74756d9f30"
PINNED_EDITS_L0101 = {
  "new": {
    "l01-01-why": {
      "task": "L01-01",
      "after": "#0",
      "cell_type": "markdown",
      "metadata": {
        "id": "l01-01-why",
        "slideshow": {
          "slide_type": "slide"
        }
      },
      "sha256": "c95b01bd9108577b96629d707cfbf409238b28f3ae58b23c7ac02e0529856509"
    },
    "l01-01-imports": {
      "task": "L01-01",
      "after": "5Zc-DEqr0dMS",
      "cell_type": "code",
      "metadata": {
        "id": "l01-01-imports"
      },
      "sha256": "41ecc71de3aa7fa49f8894acb0790c0b7e71b7b7f9b34b00c9d6205875092dd3"
    },
    "l01-01-cluster": {
      "task": "L01-01",
      "after": "M39Ha70c7zkY",
      "cell_type": "markdown",
      "metadata": {
        "id": "l01-01-cluster",
        "slideshow": {
          "slide_type": "slide"
        }
      },
      "sha256": "fe900cf1e96e71477849c06de57eb1fc73639af7120460063ee99819641d0422"
    },
    "l01-01-cluster-thesis": {
      "task": "L01-01",
      "after": "l01-01-cluster",
      "cell_type": "markdown",
      "metadata": {
        "id": "l01-01-cluster-thesis",
        "slideshow": {
          "slide_type": "fragment",
          "only": True
        }
      },
      "sha256": "3320fff111f0dfe373aeb0599873ea5d1afbb412e32eec0d3476e7b816d15fd3"
    },
    "l01-01-cluster-text": {
      "task": "L01-01",
      "after": "l01-01-cluster-thesis",
      "cell_type": "markdown",
      "metadata": {
        "id": "l01-01-cluster-text"
      },
      "sha256": "5a04b84c38e73057bdf26f1f2d682a1b9e1ecfbf2e2f6c4231bf0e2f5051f43e"
    },
    "l01-01-cluster-code": {
      "task": "L01-01",
      "after": "l01-01-cluster-text",
      "cell_type": "code",
      "metadata": {
        "id": "l01-01-cluster-code",
        "slideshow": {
          "slide_type": "fragment"
        }
      },
      "sha256": "2328f8f0f158e34a555e8a5391688107cabb9eac396c0935456de61ff4f31a86"
    },
    "l01-01-cluster-verdict": {
      "task": "L01-01",
      "after": "l01-01-cluster-code",
      "cell_type": "markdown",
      "metadata": {
        "id": "l01-01-cluster-verdict"
      },
      "sha256": "0955db289f44b0fc47db7e6b4be4ffd9b43c02ca4f587acd6ce8bd44e6c540dc"
    },
    "l01-01-block": {
      "task": "L01-01",
      "after": "l01-01-cluster-verdict",
      "cell_type": "markdown",
      "metadata": {
        "id": "l01-01-block",
        "slideshow": {
          "slide_type": "slide"
        }
      },
      "sha256": "6d84adaffbc67d8283af7f5da12ab77896eac24089ac9bb518bc1e7a862dfb02"
    },
    "l01-01-block-thesis": {
      "task": "L01-01",
      "after": "l01-01-block",
      "cell_type": "markdown",
      "metadata": {
        "id": "l01-01-block-thesis",
        "slideshow": {
          "slide_type": "fragment",
          "only": True
        }
      },
      "sha256": "7f90110a11f59bd986907d467675ada54ddd5c96f4ab0d4611d3e5fc5cbb4c75"
    },
    "l01-01-block-text": {
      "task": "L01-01",
      "after": "l01-01-block-thesis",
      "cell_type": "markdown",
      "metadata": {
        "id": "l01-01-block-text"
      },
      "sha256": "bd2f481cf0b75350ecee1fd0570bae3f0827db4df99d14bfa6aaad802d500e14"
    },
    "l01-01-block-code": {
      "task": "L01-01",
      "after": "l01-01-block-text",
      "cell_type": "code",
      "metadata": {
        "id": "l01-01-block-code",
        "slideshow": {
          "slide_type": "fragment"
        }
      },
      "sha256": "877c6530ea97fc5846b1eb5b410cb7feb6cd2e1c7262d4eb0d0407ab1f8cfc6f"
    },
    "l01-01-block-verdict": {
      "task": "L01-01",
      "after": "l01-01-block-code",
      "cell_type": "markdown",
      "metadata": {
        "id": "l01-01-block-verdict"
      },
      "sha256": "3f0734dc287fe5f437cfb0d7229b27755c0065b2aaf5ad08e711280f178eb506"
    },
    "l01-01-demo": {
      "task": "L01-01",
      "after": "vis26-01-conclusion",
      "cell_type": "markdown",
      "metadata": {
        "id": "l01-01-demo",
        "slideshow": {
          "slide_type": "slide"
        }
      },
      "sha256": "b36c07cffd4545315ff2f2ce3969292efbacde0c0133751b69d7794ad61fbdf9"
    },
    "l01-01-demo-story": {
      "task": "L01-01",
      "after": "l01-01-demo",
      "cell_type": "markdown",
      "metadata": {
        "id": "l01-01-demo-story"
      },
      "sha256": "a2507699fa2648c4988a53694e0576ffb2a1c8aafaaa2f539a87929f15d87d95"
    },
    "l01-01-demo-goals": {
      "task": "L01-01",
      "after": "l01-01-demo-story",
      "cell_type": "markdown",
      "metadata": {
        "id": "l01-01-demo-goals"
      },
      "sha256": "0e3c79a0f12196351971c8ff6201a24bd21a97c96fee1d2628ff3ca89d9821b3"
    },
    "l01-01-demo-data": {
      "task": "L01-01",
      "after": "l01-01-demo-goals",
      "cell_type": "markdown",
      "metadata": {
        "id": "l01-01-demo-data"
      },
      "sha256": "31f947458e37122877a0081b5cc87c7c13c01dac8378957b5c3e7a382684f103"
    },
    "l01-01-demo-load": {
      "task": "L01-01",
      "after": "l01-01-demo-data",
      "cell_type": "code",
      "metadata": {
        "id": "l01-01-demo-load",
        "slideshow": {
          "slide_type": "fragment"
        }
      },
      "sha256": "75dc45c5004468f65d0716406c2a57900e4ad87d94ea0fb18b8eb5f0d0eaf4bb"
    },
    "l01-01-demo-q1": {
      "task": "L01-01",
      "after": "l01-01-demo-load",
      "cell_type": "markdown",
      "metadata": {
        "id": "l01-01-demo-q1"
      },
      "sha256": "b090eabf64cf891b03078a3b01c45ab2c5573419fa90039a1e544c1350870257"
    },
    "l01-01-demo-q2": {
      "task": "L01-01",
      "after": "l01-01-demo-q1",
      "cell_type": "markdown",
      "metadata": {
        "id": "l01-01-demo-q2"
      },
      "sha256": "ef113c35018c1cc164478e5ffb0360774dcc0bfb9cc0f67a8f0b196873e3bc64"
    },
    "l01-01-demo-q3": {
      "task": "L01-01",
      "after": "l01-01-demo-q2",
      "cell_type": "markdown",
      "metadata": {
        "id": "l01-01-demo-q3"
      },
      "sha256": "533d0fa497d417cbff7ae2b0439b8dd1f434589eae66469d50fe86a79a247708"
    },
    "l01-01-demo-q4": {
      "task": "L01-01",
      "after": "l01-01-demo-q3",
      "cell_type": "markdown",
      "metadata": {
        "id": "l01-01-demo-q4"
      },
      "sha256": "2ed99da685d08558e3c0ce353bcf8efb40893e7c8f2d0053fa58addedab5d615"
    },
    "l01-01-demo-q5": {
      "task": "L01-01",
      "after": "l01-01-demo-q4",
      "cell_type": "markdown",
      "metadata": {
        "id": "l01-01-demo-q5"
      },
      "sha256": "259a6e06074b03a43ec7812de4eb1e8d15cbd1c75e0a8da3766474adfcea31ef"
    }
  },
  "modified": {
    "#0": {
      "task": "L01-01",
      "index": 0,
      "sha256": "8a5f02e59560f9e4f73a7ea317eed4a7ec417a7977c74801005b0670e3be4be0"
    },
    "5Zc-DEqr0dMS": {
      "task": "L01-01",
      "index": 43,
      "sha256": "66ec6d3e94ac57d7e157db492175d5d4afb1ed3d2d0465659528a826206c6575"
    }
  },
  "deleted": {
    "b12a-01-check": {
      "task": "L01-01",
      "index": 84,
      "sha256": "b93761155f401a8357b1fd8e276d629ef467b772a7cae11014510de491077376"
    },
    "V_4R2YA10pzJ": {
      "task": "L01-01",
      "index": 1,
      "sha256": "9161ee2ee75622225b5d00e2432ed232f44d491ed5efe74c2263075e5a376c91"
    },
    "vis26-01-intro": {
      "task": "L01-01",
      "index": 2,
      "sha256": "984dafb65b7501551b149609da8d65bfac532a2860d6f12713ac409c388aef8d"
    },
    "FfBlZsai0wFe": {
      "task": "L01-01",
      "index": 3,
      "sha256": "f1cccd2895ce507b981ae9739b9a3410cb03174777e987a0f8ae465cf3fee2dc"
    },
    "ipDNxaFQGN93": {
      "task": "L01-01",
      "index": 4,
      "sha256": "526d339075e8d14b0ffdc12a1d283ba68a5be34c3d1efbaa7a3823fd546baa64"
    },
    "bdXlcecncjKP": {
      "task": "L01-01",
      "index": 5,
      "sha256": "abb931ade973f61d58b60ca05199e10a5f27cde362c12a8fe87b361184baac39"
    },
    "vis26-01-frame": {
      "task": "L01-01",
      "index": 6,
      "sha256": "926693137a4cbb34e6528dfec6987f8d692d0b3891e9433723d834dab0636cae"
    },
    "UtL-DmlEcjQ2": {
      "task": "L01-01",
      "index": 7,
      "sha256": "1c1a9f6c5e5a932dde3e3b4f7956a66466d4917663cdd8d0fc91ddd6245555ce"
    },
    "IAFEk_LnGOL2": {
      "task": "L01-01",
      "index": 8,
      "sha256": "42049af2bff9ef737e8482044573a16f259fe9092f5225ef4b3149b9e405acec"
    },
    "vis26-01-vars": {
      "task": "L01-01",
      "index": 9,
      "sha256": "ce628d1ebdff33a3ea8b990674b0399fb3cda3cae1ae8da368a8616a8089d6f6"
    },
    "l-vptX4SeFlS": {
      "task": "L01-01",
      "index": 10,
      "sha256": "2063e21d225d00c7cb086975aca1325c3c89214da5a60e2102a763f5cb7fdbbf"
    },
    "nXpHz8_18cXK": {
      "task": "L01-01",
      "index": 11,
      "sha256": "c0075d460a45673945064a0b05a7c90d97f98af855e253f5335be78b32207b37"
    },
    "vis26-01-vars-plot": {
      "task": "L01-01",
      "index": 12,
      "sha256": "bd19f515506bf564bf080af255514c7354adc92de27d0c331a7c1fa169c2d297"
    },
    "-9v9yTeR8pvy": {
      "task": "L01-01",
      "index": 13,
      "sha256": "ff1232af1c4499e8f9013ce35f26a60e32359858f9f1b0415caa97f8a8ed3b7a"
    },
    "fhVWK53A9CRr": {
      "task": "L01-01",
      "index": 14,
      "sha256": "c8a79cba32196603e73719a3d87c4eaf7da223e730888314cc62c59f8c9eb8fd"
    },
    "vis26-01-metrics": {
      "task": "L01-01",
      "index": 15,
      "sha256": "8d4fe5bf64463296487bf7fe034d8235843c7597bcf8f5359861dd988a8d7e6b"
    },
    "lncJoOIEF6dx": {
      "task": "L01-01",
      "index": 16,
      "sha256": "5655f703a64a6988f66b1b7e294c85b26045ab6b2df62e644b8cafbcee7e3b93"
    },
    "fUhlHgHh4qoH": {
      "task": "L01-01",
      "index": 17,
      "sha256": "acedac96788c7c65951845c1b65014410a10187a52d372ed1a75faf48bb947e0"
    },
    "vis26-01-viz": {
      "task": "L01-01",
      "index": 18,
      "sha256": "7f91f1f9c93216f274353b05e4553ea5b3e24cf4540363dc45049a4b0656df86"
    },
    "Gf7CoFW24qyR": {
      "task": "L01-01",
      "index": 19,
      "sha256": "2d1a3388ac8f222ae00dc0772eaf3ea2b020f3f986a68fa9403d051f7a590797"
    },
    "v3-01-dashboard": {
      "task": "L01-01",
      "index": 20,
      "sha256": "30e51f7e99cf229dabe4f93734d544b1976cdc131f7a8649cc9df93861958811"
    },
    "OdOF0MnQ1JC6": {
      "task": "L01-01",
      "index": 21,
      "sha256": "2b69c5efd5baece5624724ce043d797b83dcd1575989a1336eab0187ed4e7321"
    },
    "vis26-01-puzzles": {
      "task": "L01-01",
      "index": 22,
      "sha256": "b8a931d54cc86882cb338844234c214a69ba61f97255c42a2e4f5bd1fb2396d3"
    },
    "OBiPGbgAzzPB": {
      "task": "L01-01",
      "index": 23,
      "sha256": "4928263ea419560ba7a7cc43c738718ea4ee66f6968cee9ebf0a7ebadf1b0250"
    },
    "IZ9E0Qm1zzUv": {
      "task": "L01-01",
      "index": 24,
      "sha256": "0f6c611aae30738cffa7c68ef110890954cc9511d9707f49170ca329fb7fd5c0"
    },
    "nA7OXx8EzzhK": {
      "task": "L01-01",
      "index": 25,
      "sha256": "4b8904a5ef9f657b95bb1cb82726c397c4724bdd5a58eb0c5ad7ff369b9815e0"
    },
    "#26": {
      "task": "L01-01",
      "index": 26,
      "sha256": "3ee02c06700dc15e68ed4499b1b3def28dfb3e2c31ca273cb302b5709a8fe52f"
    },
    "OYaMqzn8y9hX": {
      "task": "L01-01",
      "index": 27,
      "sha256": "b4a39d25bef90a1120ce382285c3e71fc8d5f455cd9363bf3cae79e785de3a4f"
    },
    "r_X4PT_ay9lk": {
      "task": "L01-01",
      "index": 28,
      "sha256": "0f6c611aae30738cffa7c68ef110890954cc9511d9707f49170ca329fb7fd5c0"
    },
    "Zpus_QRxy9xC": {
      "task": "L01-01",
      "index": 29,
      "sha256": "64a7b875a87d8b6b69fe7cf798de112c020b0419eccdf80950b2a641ad02d6c6"
    },
    "#30": {
      "task": "L01-01",
      "index": 30,
      "sha256": "6bbc439f72cd1ae86aa272fa205d89a7a8bbfd16f946f4dd34d899b55e9b722a"
    },
    "9c-pIGz7xLv4": {
      "task": "L01-01",
      "index": 31,
      "sha256": "0b1270f32b842dad0487d995ce965a038b8fffbc9d41617354c38fe08823d3ac"
    },
    "JSHSubLAxMQg": {
      "task": "L01-01",
      "index": 32,
      "sha256": "0f6c611aae30738cffa7c68ef110890954cc9511d9707f49170ca329fb7fd5c0"
    },
    "wHjXeyXSxMak": {
      "task": "L01-01",
      "index": 33,
      "sha256": "f4cd6fc8988a5470c2c3889eb61aace25c168a1ce91d10db68b45ebaff12cc5f"
    },
    "#34": {
      "task": "L01-01",
      "index": 34,
      "sha256": "645fb5b55cc98507a2d7ce61b9793b112aeec443e9480a5fc2f67680f931c598"
    },
    "9w88UPfwwRbj": {
      "task": "L01-01",
      "index": 35,
      "sha256": "46a1417cbce69cc3504f8ab1167876d7a5f79a7cafae0cb638cb1ec36b184e1e"
    },
    "WGH4jNlUwRm4": {
      "task": "L01-01",
      "index": 36,
      "sha256": "0f6c611aae30738cffa7c68ef110890954cc9511d9707f49170ca329fb7fd5c0"
    },
    "BhPx7YMIwWtP": {
      "task": "L01-01",
      "index": 37,
      "sha256": "b95f0c93243e5f672709a4955b69e29b28c3d67ae8eeae4b1aa316c215de868f"
    },
    "#38": {
      "task": "L01-01",
      "index": 38,
      "sha256": "177ec363b71cce1177ab025ffb8946fa7786df2c82ff967e3e32d7b4f49d93c3"
    },
    "T5qu_lp0tdUT": {
      "task": "L01-01",
      "index": 39,
      "sha256": "4af8f88a7d00400ec30fd1a2a24802825cf0b70c4a3823af0d403176614b88b3"
    },
    "6X7x_CsqtfM_": {
      "task": "L01-01",
      "index": 40,
      "sha256": "0f6c611aae30738cffa7c68ef110890954cc9511d9707f49170ca329fb7fd5c0"
    },
    "LoAFEHjJsW_K": {
      "task": "L01-01",
      "index": 41,
      "sha256": "6349b700c9eec4781e8f2cdce1eba42822cf07e2174da3daa216bc933a0ded24"
    },
    "#42": {
      "task": "L01-01",
      "index": 42,
      "sha256": "5627ff8fc95fe13f7927e621becb0789af203c05cc85e09cfba86cf5f43ce7a7"
    },
    "b12a-01-task-md": {
      "task": "L01-01",
      "index": 115,
      "sha256": "0b830e119a8341d6b2b52e1c76a047688a184e360c0993957b45848a64902b51"
    },
    "b12a-01-task": {
      "task": "L01-01",
      "index": 116,
      "sha256": "f1fe6a1ad06cd623027f9e03dc3106fe665582a62936238d3b5e585e2fa09b73"
    },
    "b12a-01-task-review": {
      "task": "L01-01",
      "index": 117,
      "sha256": "0856c03a17908e29c1f4bb4d1948eb62df34c4dffe523d5efb317b58b2016ef1"
    }
  },
  "files": {
    "demo/wb_new_year_express_daily.csv": {
      "task": "L01-01",
      "sha256": "b8912bee121cb576e7edf0b8cc74169053b042a03efcf3ec141eaf4bb0abc3be"
    },
    "demo/generate_wb_new_year_express.py": {
      "task": "L01-01",
      "sha256": "ab92e20e5ad615336878015c45da3b4291f5978439402ccfbfbca30110ba8b0b"
    },
    "README.md": {
      "task": "L01-01",
      "sha256": "edece1be76bcd32343ab5ababbaf392615a6a911b8899e443b428aa88bd9963d"
    }
  }
}

def _pinned_l0101_new_cells() -> dict:
    return {cid: rec for cid, rec in
            PINNED_EDITS_L0101["new"].items() if rec.get("task") == L0101_TASK}


def _pinned_l0101_file_rec(key: str, rel: str) -> dict | None:
    rec = PINNED_EDITS_L0101["files"].get(rel)
    return rec if rec is not None and rec.get("task") == L0101_TASK else None


def _l0101_filter_pre_existing(errs: list[str]) -> list[str]:
    """L01-01: известный предсуществующий дрейф этой рабочей копии — source ячеек 02–08, П1–П6 не сходится
    с записями слоёв AI-04/VIS-30/VIS-26/VIS-20/ENV-42a (HEAD-коммит старше записей). Фильтр только в
    multi-key-утверждениях, где проверка смешивает 01 с прочими занятиями; для самой 01 проверки строгие."""
    pre = {f'{n:02d}:' for n in range(2, 9)} | {f'П{n}:' for n in range(1, 7)}
    return [e for e in errs if not (e[:3] in pre and not e.startswith('01:'))]


def _l0101_state_errors(head: Path, rel: str, late_nb: dict | None = None) -> list[str]:
    """Сверка ноутбука лекции 01 с записью L01-01 (пустой список = норма)."""
    h_nb = json.loads(_show_bytes(L0101_BASE, rel).decode("utf-8"))
    t_nb = late_nb if late_nb is not None else _head_nb(head, rel)
    tag = f"01: {Path(rel).name}"
    errs: list[str] = []
    t_ids = [_cell_id(c) for c in t_nb["cells"]]
    t_shas = {_sha256(_src(c).encode("utf-8")) for c in t_nb["cells"]}
    # удалённые: в дереве их нет (по id; без id — содержимое не встречается)
    for rid, rec in sorted(PINNED_EDITS_L0101["deleted"].items()):
        if rid.startswith("#"):
            if rec["sha256"] in t_shas:
                errs.append(f"{tag}: удалённая ячейка {rid} (L01-01) осталась в дереве")
        elif rid in t_ids:
            errs.append(f"{tag}: удалённая ячейка {rid} (L01-01) осталась в дереве")
    # изменённые: source ровно sha256 записи, остальное равно HEAD
    for rid, rec in sorted(PINNED_EDITS_L0101["modified"].items()):
        idx = rec["index"]
        b = h_nb["cells"][idx]
        t = t_nb["cells"][0] if rid == "#0" else next((c for c in t_nb["cells"] if _cell_id(c) == rid), None)
        if t is None:
            errs.append(f"{tag}: изменённой ячейки {rid} (L01-01) нет в дереве")
            continue
        if _sha256(_src(t).encode("utf-8")) != rec["sha256"]:
            errs.append(f"{tag}: ячейка {rid}: source не совпадает с зарегистрированным L01-01 (sha256)")
        if b.get("metadata") != t.get("metadata") or b.get("cell_type") != t.get("cell_type") \
                or _cell_id(b) != _cell_id(t):
            errs.append(f"{tag}: ячейка {rid}: metadata/тип/id изменены сверх source")
        for k in sorted(set(b) | set(t)):
            if k in ("source", "metadata", "cell_type", "id"):
                continue
            if b.get(k) != t.get(k):
                errs.append(f"{tag}: ячейка {rid}: ключ {k} изменён")
    # прочие ячейки HEAD — побайтно в дереве (сопоставление по полному dict)
    t_used = set()
    for i, c in enumerate(h_nb["cells"]):
        ci = _cell_id(c)
        if (ci or f"#{i}") in PINNED_EDITS_L0101["deleted"] or (ci or f"#{i}") in PINNED_EDITS_L0101["modified"]:
            continue
        want = json.dumps(c, sort_keys=True, ensure_ascii=False)
        found = None
        for k, t in enumerate(t_nb["cells"]):
            if k in t_used:
                continue
            if json.dumps(t, sort_keys=True, ensure_ascii=False) == want:
                found = k
                break
        if found is None:
            errs.append(f"{tag}: ячейка {ci or f'#{i}'} изменена вне записи L01-01")
        else:
            t_used.add(found)
    # новые: ровно одна, после якоря, cell_type/metadata/sha256 по записи; у code — outputs и целый счётчик
    ids = [_cell_id(c) for c in t_nb["cells"]]
    for cid, rec in sorted(_pinned_l0101_new_cells().items()):
        hits = [c for c in t_nb["cells"] if _cell_id(c) == cid]
        if len(hits) != 1:
            errs.append(f"{tag}: новая ячейка {cid} (L01-01) встречается {len(hits)} раз(а)")
            continue
        h = hits[0]
        pos = ids.index(cid)
        ok_anchor = (rec["after"] == "#0" and pos == 1) or (pos > 0 and ids[pos - 1] == rec["after"])
        if not ok_anchor:
            errs.append(f"{tag}: {cid}: стоит не после {rec['after']}")
        if h.get("cell_type") != rec["cell_type"] or h.get("metadata") != rec["metadata"]:
            errs.append(f"{tag}: {cid}: cell_type/metadata не совпадают с записью L01-01")
        if _sha256(_src(h).encode("utf-8")) != rec["sha256"]:
            errs.append(f"{tag}: {cid}: source не совпадает с зарегистрированным L01-01 (sha256)")
        if rec["cell_type"] == "code" and cid != "l01-01-imports":
            if not isinstance(h.get("execution_count"), int) or not h.get("outputs"):
                errs.append(f"{tag}: {cid}: у code-ячейки нет счётчика/outputs")
    return errs


def _pinned_l0101_layer_errors(head: Path = REPO, late_nb: dict | None = None) -> list[str]:
    """Защита записи PINNED_EDITS_L0101: одна задача, занятие 01, 46 удалённых + 2 изменённые + 22 новые,
    3 файла; новые id в INSERTED_CELL_IDS; состояние дерева — по `_l0101_state_errors`."""
    recs = [*PINNED_EDITS_L0101["new"].values(), *PINNED_EDITS_L0101["modified"].values(),
            *PINNED_EDITS_L0101["deleted"].values(), *PINNED_EDITS_L0101["files"].values()]
    if ({r.get("task") for r in recs} != {L0101_TASK}
            or not all(isinstance(k, str) for k in PINNED_EDITS_L0101["new"])
            or len(PINNED_EDITS_L0101["deleted"]) != 46 or len(PINNED_EDITS_L0101["modified"]) != 2
            or len(PINNED_EDITS_L0101["new"]) != 22 or len(PINNED_EDITS_L0101["files"]) != 3):
        return ["L01-01: запись обязана называть одну задачу L01-01, занятие 01, 46 удалённых, "
                "2 изменённые, 22 новые ячейки и 3 файла"]
    missing = sorted(cid for cid in PINNED_EDITS_L0101["new"] if cid not in INSERTED_CELL_IDS)
    if missing:
        return [f"L01-01: новые id вне INSERTED_CELL_IDS: {missing}"]
    errs = []
    for rel, rec in sorted(PINNED_EDITS_L0101["files"].items()):
        f = Path(head) / _folder("HEAD", "01") / rel
        if not f.is_file() or _sha256(f.read_bytes()) != rec["sha256"]:
            errs.append(f"L01-01: файл {rel}: не совпадает с зарегистрированным (sha256)")
    errs += _l0101_state_errors(head, f"{_folder('HEAD', '01')}/lecture.ipynb", late_nb=late_nb)
    return errs


# VIS-26 (specs/VIS-26.md, §5.6; specs/VIS-26-16.md, §5): пакет 1 — лекция 01 «Статистика в Python. Бутстреп»:
# 24 метки metadata.slideshow (15 slide + 9 fragment), 28 новых ячеек (25 markdown-тезисов + 3 code-схемы);
# пакет 2 — лекция 16 «Мета-анализ A/B-тестов»: 2 новых markdown-слайда (vis26-16-quantitative, vis26-16-conclusion),
# меток существующих 16 нет (marks — только 01), существующие 85 ячеек не меняются (cells: {}).
# пакет 6 — лекция 06 «Подбор уровня значимости и размера выборки теста»: 18 меток metadata.slideshow (все slide),
# 25 новых markdown-тезисов (16 fragment + 9 slide); существующие 86 ячеек не меняются (cells: {}).
# VIS26_KEYS = ['01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15'] (16 вне CORE_KEYS — допуск CORE_KEYS | {'16'}); marks у всех ключей,
# new — у всех ключей. Слой имеет приоритет над VIS-25/VIS-22/VIS-20/VIS-17/VIS-08a/VIS-09f/VIS-09c/ENV-43;
# счётчики старших слоёв не меняются; новые id в INSERTED_CELL_IDS.
VIS26_TASK = "VIS-26"
VIS26_KEYS = ["01", "16", "03", "04", "05", "06", "07", "08", "09", "10", "11", "12", "13", "14", "15", "17"]
PINNED_EDITS_VIS26 = {
    "cells": {},
    "marks": {
        ("01", "#0"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("01", "5Zc-DEqr0dMS"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("01", "0dofwq8UmFaN"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("01", "TP8g1455mBgE"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("01", "dL1uS1m6lRPu"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("01", "iu3BvJosDBxp"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("01", "NGPHA_yo05aD"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("01", "jxH5cMfF7wrh"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("01", "z5V72edZ78ei"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("01", "sMhHp7OSHyG4"): {"task": VIS26_TASK, "slideshow": {"slide_type": "fragment"}},
        ("01", "#48"): {"task": VIS26_TASK, "slideshow": {"slide_type": "fragment"}},
        ("01", "rWVQEMQKDMKY"): {"task": VIS26_TASK, "slideshow": {"slide_type": "fragment"}},
        ("01", "1sHUYctqGG6B"): {"task": VIS26_TASK, "slideshow": {"slide_type": "fragment"}},
        ("01", "weAzxvhS7ymZ"): {"task": VIS26_TASK, "slideshow": {"slide_type": "fragment"}},
        ("01", "M39Ha70c7zkY"): {"task": VIS26_TASK, "slideshow": {"slide_type": "fragment"}},
        ("03", "gen000"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("03", "gen003"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("03", "gen005"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("03", "gen010"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("03", "gen015"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("03", "gen022"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("03", "gen027"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("03", "gen031"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("03", "gen034"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("03", "gen037"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("03", "gen044"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("03", "gen048"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("03", "gen057"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("03", "gen061"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("03", "gen066"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("03", "gen004"): {"task": VIS26_TASK, "slideshow": {"slide_type": "fragment"}},
        ("03", "gen012"): {"task": VIS26_TASK, "slideshow": {"slide_type": "fragment"}},
        ("03", "gen029"): {"task": VIS26_TASK, "slideshow": {"slide_type": "fragment"}},
        ("03", "gen039"): {"task": VIS26_TASK, "slideshow": {"slide_type": "fragment"}},
        ("03", "gen054"): {"task": VIS26_TASK, "slideshow": {"slide_type": "fragment"}},
        ("03", "gen059"): {"task": VIS26_TASK, "slideshow": {"slide_type": "fragment"}},
        ("04", "#0"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("04", "zBbI-EN60bQ-"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("04", "LDNN4C1Hz-RS"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("04", "O03f0OHK8YEL"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("04", "BuNlSBnTetoD"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("04", "GMV63YfHe5m7"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("04", "H1a9UtpDiI9w"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("04", "4lg1gJCxiMNW"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("04", "iQLkPXCoa9bS"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("04", "tCBhB1nPX9_u"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("04", "AInscqj1cv5r"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("04", "1TPgCEcma3jn"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("04", "oQd4CR9i3TiX"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("05", "31764c596b11"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("05", "0d2a3c77e025"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("05", "f4abfde3cf1b"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("05", "f2365e5e6843"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("05", "dfcb2ab176a9"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("05", "383ea063dc7a"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("05", "90f565b64836"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("05", "4df681b15d45"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("05", "20d75d102b0a"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("05", "68f358a26479"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("05", "c312a7f75562"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("05", "94e3733e1e0c"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("05", "1731be20e923"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("05", "815046af395d"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("05", "1181d641ff9b"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("05", "c82d5e19276f"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("05", "d1270c895a6c"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("05", "4a3212496143"): {"task": VIS26_TASK, "slideshow": {"slide_type": "fragment"}},
        ("05", "b14-plot"): {"task": VIS26_TASK, "slideshow": {"slide_type": "fragment"}},
        ("06", "0"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("06", "b11-part2"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("06", "6NxS5E8WOF5F"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("06", "Uj9g5QWK-ogW"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("06", "H415x6tE-xNY"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("06", "nFyzNAZn--_V"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("06", "biwGvLYrjENE"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("06", "BpBv0b7WXOgX"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("06", "risk_reward_core"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("06", "KcBAScD7_CiB"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("06", "TkKnehtx_S_R"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("06", "UWBNCTN5SHLu"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("06", "b1J0m-X2SKeh"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("06", "b11-appendix"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("06", "alpha_half"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("06", "9H4avXL1IlTQ"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("06", "sZkaUkXFI9HZ"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("06", "vPy_J0wCQcUm"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("07", "a0d1d3cc1a38"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("07", "ac9645a44c1c"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("07", "2a467f8c3b97"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("07", "59bf4ae97719"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("07", "2000cb67a132"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("07", "d382fe3ad7eb"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("07", "e2cc3cb7bad5"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("07", "6f53d3b5981a"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("07", "e7b7763f3bc9"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("07", "6a5116c2ae00"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("07", "1d7b81267fcb"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("07", "d6b04f58a94e"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("07", "c8628ac1d141"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("07", "57f7a9f9f0ed"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("09", "OlgXEQP1rjhC"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("09", "p1"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("09", "jTiXZj9S-GOe"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("09", "xnWs3F8PDugw"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("09", "VWN78B9nD0Gx"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("09", "ox8OoxVXD34A"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("09", "8MWTeIhdD7yw"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("09", "l09-boundary-intro"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("09", "b16-conclusion"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("10", "md-000"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("10", "md-001"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("10", "md-004"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("10", "KxeDEYOiFFG0"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("10", "md-018"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("10", "md-026"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("10", "md-032"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("10", "md-heatmap-intro"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("10", "md-powerloss-intro"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("10", "ddce9e4c"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("10", "2b4affdb"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("12", "cell-000"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("12", "cell-003"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("12", "cell-006"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("12", "cell-012"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("12", "cell-021"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("12", "cell-032"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("12", "cell-037"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("12", "cell-049"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("13", "gen000"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("13", "b10c-intro"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("13", "Hr6eDSs3qLdI"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("13", "C95Wjq5hq-v5"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("13", "m5Z0QuMaq6Tv"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("13", "UdoGVeIiqTCy"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("13", "3b1HGJo8sUrg"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("13", "OyRWZ8KUskGw"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("13", "r9WE-DCHsZyO"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("13", "KWbIeyEDKbE0"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("14", "gen000"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("14", "5NashuOx0qZZ"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("14", "FyLlaSNjhCtw"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("14", "CdUUENayqGNp"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("14", "9w9H6L0whC4X"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("14", "WyTuXKPPhC8D"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("14", "0gAEv2zfhTI9"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("14", "GkBgRkVmhWX4"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("14", "i0Xctz31hbz_"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("14", "yuhlaBv0D8j7"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("14", "gen032"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("15", "gen000"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("15", "gen003"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("15", "gen005"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("15", "gen009"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("15", "gen017"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("15", "gen023"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("15", "gen033"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("15", "gen052"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("11", "gen000"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("11", "iMy4uI1mwdXQ"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("11", "9gug1LlDjK_J"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("11", "WhPAE8k9V1jK"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("11", "E0Dndu9SBZV4"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("08", "I-eB2nBw2Xok"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("08", "5ddP80s32Xom"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("08", "dPJBcq5U2Xop"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("08", "a-jWfhuE2Xou"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("08", "zS-fWkCx2Xox"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("08", "b10b-app0"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("08", "F5ldzXtc2Xov"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("08", "Ani7xOFMyaTs"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("08", "yB7LYHH92Xow"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("17", "cell-000"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("17", "cell-003"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("17", "cell-005"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("17", "cell-008"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("17", "cell-020"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("17", "cell-025"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("17", "cell-031"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("17", "cell-055"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("17", "cell-062"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("17", "b17-process"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
        ("17", "b17b-intro"): {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}},
    },
    "new": {







        ("01", "vis26-01-boot-idea"): {"task": VIS26_TASK, "after": "l01-01-imports", "cell_type": "markdown",  # L01-01: компактные импорты после заголовка
                               "sha256": "3f38d61794558c224fccdcc8129865c4b62ac0e7dbb1c623d20509d655e20d5b",
                               "metadata": {"id": "vis26-01-boot-idea", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("01", "vis26-01-fig-resample"): {"task": VIS26_TASK, "after": "vis26-01-boot-idea", "cell_type": "code",
                               "sha256": "4c38389401bf93f2812b95864bcdee2f9dcba1cdf8bc2afb2728428ece829833",
                               "metadata": {"id": "vis26-01-fig-resample", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("01", "vis26-01-ecdf"): {"task": VIS26_TASK, "after": "0dofwq8UmFaN", "cell_type": "markdown",
                               "sha256": "3db0b7de3a7107101a7ef2c74fd40cc707aa73af48dd85efb31e3aa2555fb242",
                               "metadata": {"id": "vis26-01-ecdf", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("01", "vis26-01-naive"): {"task": VIS26_TASK, "after": "TP8g1455mBgE", "cell_type": "markdown",
                               "sha256": "b8d742a7465af79c9d0eab392cc8de86d5ed9e836cc02ad7a973edc571d5555d",
                               "metadata": {"id": "vis26-01-naive", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("01", "vis26-01-bn"): {"task": VIS26_TASK, "after": "gbDI_C77vCrr", "cell_type": "markdown",
                               "sha256": "f49ba39229066d52de0fc1c438f006be84f203a36bdb590e25900e31b085c5f3",
                               "metadata": {"id": "vis26-01-bn", "slideshow": {"slide_type": "slide", "only": True}}},
        ("01", "vis26-01-ci-types"): {"task": VIS26_TASK, "after": "v5-01-se-loglog", "cell_type": "markdown",
                               "sha256": "a111fd4f06d8b5f9da5850efd5d928b7251eb727d19dd7e3f9938a591ffc02e1",
                               "metadata": {"id": "vis26-01-ci-types", "slideshow": {"slide_type": "slide", "only": True}}},
        ("01", "vis26-01-fig-ci"): {"task": VIS26_TASK, "after": "d2IvLSrQkmOM", "cell_type": "code",
                               "sha256": "e10a88e463560672624072b8b5605eec4e5bf5bcb6f733be3c73ce95f897c437",
                               "metadata": {"id": "vis26-01-fig-ci", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("01", "vis26-01-ci-coverage"): {"task": VIS26_TASK, "after": "vis26-01-fig-ci", "cell_type": "markdown",
                               "sha256": "64b4d8974f54b1695225c7eb294fd3264817f669a440aa9be226bce62173c6a0",
                               "metadata": {"id": "vis26-01-ci-coverage", "slideshow": {"slide_type": "slide", "only": True}}},
        ("01", "vis26-01-naive-breaks"): {"task": VIS26_TASK, "after": "vis26-01-ci-coverage", "cell_type": "markdown",
                               "sha256": "f8a79b49e99d89dafbb4d79b8ccca3201d1eb7ea0e08eabbeae530fa4b5e235b",
                               "metadata": {"id": "vis26-01-naive-breaks", "slideshow": {"slide_type": "slide", "only": True}}},
        ("01", "vis26-01-tboot"): {"task": VIS26_TASK, "after": "dL1uS1m6lRPu", "cell_type": "markdown",
                               "sha256": "f5a1f3198a89bf69c5ef9906c76e46ef57159d844881017160c86f93ddb1d7aa",
                               "metadata": {"id": "vis26-01-tboot", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("01", "vis26-01-fig-tboot"): {"task": VIS26_TASK, "after": "JTHQL7SAxONi", "cell_type": "code",
                               "sha256": "9b72b723ddafc0a77216ff914e1cdc2ad397ace7444eae6288a57a509ae88708",
                               "metadata": {"id": "vis26-01-fig-tboot", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("01", "vis26-01-double"): {"task": VIS26_TASK, "after": "iu3BvJosDBxp", "cell_type": "markdown",
                               "sha256": "20e4841540955d603c7df8d06694160911fc23011e78847adbf9438cd00b24f6",
                               "metadata": {"id": "vis26-01-double", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("01", "vis26-01-paired"): {"task": VIS26_TASK, "after": "NGPHA_yo05aD", "cell_type": "markdown",
                               "sha256": "72724cb8a7ca6d1f70c4d167bba6198e1d9dd0807d20c45cd2312befdea802f2",
                               "metadata": {"id": "vis26-01-paired", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("01", "vis26-01-wild"): {"task": VIS26_TASK, "after": "jxH5cMfF7wrh", "cell_type": "markdown",
                               "sha256": "a5c94596ff5719fd2715774231afb3bbdb97a3c16ca5ed097e0200d44f442ecf",
                               "metadata": {"id": "vis26-01-wild", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("01", "vis26-01-cov-reg"): {"task": VIS26_TASK, "after": "weAzxvhS7ymZ", "cell_type": "markdown",
                               "sha256": "1c89fd29fdd4ab0fd7a0935dd8ae4a778ff12459a1365d7db23fc50d074eae95",
                               "metadata": {"id": "vis26-01-cov-reg", "slideshow": {"slide_type": "slide", "only": True}}},
        ("01", "vis26-01-poisson"): {"task": VIS26_TASK, "after": "z5V72edZ78ei", "cell_type": "markdown",
                               "sha256": "f6d61919e433c13b9a9140002534fda01a90be7583fe10ca8ad8d372678a8c03",
                               "metadata": {"id": "vis26-01-poisson", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("01", "vis26-01-ab"): {"task": VIS26_TASK, "after": "l01-01-block-verdict", "cell_type": "markdown",  # L01-01: кластерный/блочный вставлены между пуассоновским и A/B
                               "sha256": "bf45ea57f9b3175c653176475735aac04cf727743d42f7a055584c110ab7b335",
                               "metadata": {"id": "vis26-01-ab", "slideshow": {"slide_type": "slide", "only": True}}},
        ("01", "vis26-01-ab-results"): {"task": VIS26_TASK, "after": "vis26-01-ab", "cell_type": "markdown",
                               "sha256": "cf37968bdb1b5c8dd736a63bbcd7c43633d6bebcffbd84e10e22502dca2f9b0f",
                               "metadata": {"id": "vis26-01-ab-results", "slideshow": {"slide_type": "slide", "only": True}}},
        ("01", "vis26-01-aa"): {"task": VIS26_TASK, "after": "vis26-01-ab-results", "cell_type": "markdown",
                               "sha256": "51c45b434e3923405798422b9d9b524f0238d349108317fb871a4be30c119508",
                               "metadata": {"id": "vis26-01-aa", "slideshow": {"slide_type": "slide", "only": True}}},
        ("01", "vis26-01-which"): {"task": VIS26_TASK, "after": "C6rd9g1HTV8a", "cell_type": "markdown",
                               "sha256": "cea1d32549c454aa9191650608b853292b9ce3200fe7bd4bc433a906eb6e3d63",
                               "metadata": {"id": "vis26-01-which", "slideshow": {"slide_type": "slide", "only": True}}},
        ("01", "vis26-01-conclusion"): {"task": VIS26_TASK, "after": "vis26-01-which", "cell_type": "markdown",
                               "sha256": "8272e777a76c607ae51dd6c4fe14274fd3dc194bfb66278827848b848d2e8b13",
                               "metadata": {"id": "vis26-01-conclusion", "slideshow": {"slide_type": "slide", "only": True}}},
        ("16", "vis26-16-quantitative"): {"task": VIS26_TASK, "after": "gen060", "cell_type": "markdown",
                               "sha256": "8e0a713f8a180351d40be962da2adb816ab4ab75cd0a01517960c6f858f8e805",
                               "metadata": {"id": "vis26-16-quantitative", "slideshow": {"slide_type": "slide", "only": True}}},
        ("16", "vis26-16-conclusion"): {"task": VIS26_TASK, "after": "vis26-16-quantitative", "cell_type": "markdown",
                               "sha256": "3423773aa09f1f4cb8ce056e9d3dc4221d76a43aee9f4d4b0eaf39b352158365",
                               "metadata": {"id": "vis26-16-conclusion", "slideshow": {"slide_type": "slide", "only": True}}},
         ("03", "vis26-03-roles"): {"task": VIS26_TASK, "after": "gen003", "cell_type": "markdown",
                               "sha256": "fc807958c6567d57767a6194f166e80f996c677c3ba698552f02635abcb23d3c",
                               "metadata": {"id": "vis26-03-roles", "slideshow": {"slide_type": "slide", "only": True}}},
        ("03", "vis26-03-goodhart"): {"task": VIS26_TASK, "after": "gen005", "cell_type": "markdown",
                               "sha256": "557f5396a4390b55f798120b08c2930dfafb5d96b6951b28a2bf8e6fe891aa84",
                               "metadata": {"id": "vis26-03-goodhart", "slideshow": {"slide_type": "slide", "only": True}}},
        ("03", "vis26-03-goodhart-rule"): {"task": VIS26_TASK, "after": "gen007", "cell_type": "markdown",
                               "sha256": "1b60c0af8412bd0008a77a88092e74b4339e8978e0d9608bdec5403efe3eeeb8",
                               "metadata": {"id": "vis26-03-goodhart-rule", "slideshow": {"slide_type": "slide", "only": True}}},
        ("03", "vis26-03-oec"): {"task": VIS26_TASK, "after": "gen010", "cell_type": "markdown",
                               "sha256": "da775534dad9e32a84be8676aac6ea04cf5fe41ecdabac588866c64652b3b4b2",
                               "metadata": {"id": "vis26-03-oec", "slideshow": {"slide_type": "slide", "only": True}}},
        ("03", "vis26-03-oec-lesson"): {"task": VIS26_TASK, "after": "gen013", "cell_type": "markdown",
                               "sha256": "61fae09f99a9a3c0e8271e49987bbd6e3a87fd26ce253697b0a6559d53f925b6",
                               "metadata": {"id": "vis26-03-oec-lesson", "slideshow": {"slide_type": "slide", "only": True}}},
        ("03", "vis26-03-proxy"): {"task": VIS26_TASK, "after": "gen017", "cell_type": "markdown",
                               "sha256": "bd490157fac5f0061cc4bb5788f2f7ed356c20727be7a2a2920f25785f500049",
                               "metadata": {"id": "vis26-03-proxy", "slideshow": {"slide_type": "slide", "only": True}}},
        ("03", "vis26-03-proxy-rules"): {"task": VIS26_TASK, "after": "gen019", "cell_type": "markdown",
                               "sha256": "8f09aa37de6452deceeb3729be61684f8543586b27a08183a289f126b43c4cb8",
                               "metadata": {"id": "vis26-03-proxy-rules", "slideshow": {"slide_type": "slide", "only": True}}},
        ("03", "vis26-03-horizon"): {"task": VIS26_TASK, "after": "gen022", "cell_type": "markdown",
                               "sha256": "fdd336b10d9a8dd814ee629856115ea59dc13035fbe19217891e51abce881bc3",
                               "metadata": {"id": "vis26-03-horizon", "slideshow": {"slide_type": "slide", "only": True}}},
        ("03", "vis26-03-horizon-fixes"): {"task": VIS26_TASK, "after": "gen024", "cell_type": "markdown",
                               "sha256": "eeec94ecd24438e51ec5afc6088b55bb9bb88bb93ed4f6e1ac637f20b06fc93c",
                               "metadata": {"id": "vis26-03-horizon-fixes", "slideshow": {"slide_type": "slide", "only": True}}},
        ("03", "vis26-03-metric-srm"): {"task": VIS26_TASK, "after": "gen027", "cell_type": "markdown",
                               "sha256": "d693eefc4818e64a8d35f46467828c2ef3a832251651a79909baafcb3ab042d9",
                               "metadata": {"id": "vis26-03-metric-srm", "slideshow": {"slide_type": "slide", "only": True}}},
        ("03", "vis26-03-metric-srm-checks"): {"task": VIS26_TASK, "after": "gen029", "cell_type": "markdown",
                               "sha256": "c83ec43eade87c08e5e22b304e5f0f712b2a851259334a7687729534c1e3d860",
                               "metadata": {"id": "vis26-03-metric-srm-checks", "slideshow": {"slide_type": "slide", "only": True}}},
        ("03", "vis26-03-ratio"): {"task": VIS26_TASK, "after": "gen032", "cell_type": "markdown",
                               "sha256": "2188dc3d7af8df5b56c67c3e70114c6f4d85ec45c85c26472e50f1cf31f81409",
                               "metadata": {"id": "vis26-03-ratio", "slideshow": {"slide_type": "slide", "only": True}}},
        ("03", "vis26-03-telemetry"): {"task": VIS26_TASK, "after": "gen035", "cell_type": "markdown",
                               "sha256": "fd91a2e250739d18ec4452f1bfa8e91d0f8ef54d4706a7ebd7533e06050bd730",
                               "metadata": {"id": "vis26-03-telemetry", "slideshow": {"slide_type": "slide", "only": True}}},
        ("03", "vis26-03-trigger"): {"task": VIS26_TASK, "after": "gen037", "cell_type": "markdown",
                               "sha256": "afe723e24674eda709e6b521705d34b6c1167ddcb6f90c9c59b82eed49000171",
                               "metadata": {"id": "vis26-03-trigger", "slideshow": {"slide_type": "slide", "only": True}}},
        ("03", "vis26-03-trigger-rule"): {"task": VIS26_TASK, "after": "gen039", "cell_type": "markdown",
                               "sha256": "42307a4ad739bca9b2041b9a06f8a65a9f21e77e20903eac53ddd8340aef6530",
                               "metadata": {"id": "vis26-03-trigger-rule", "slideshow": {"slide_type": "slide", "only": True}}},
        ("03", "vis26-03-simpson"): {"task": VIS26_TASK, "after": "gen044", "cell_type": "markdown",
                               "sha256": "c14761dcab5c2be514d220b9912f2c2ad88b87418ccc4a2f03b1816f29d6a4aa",
                               "metadata": {"id": "vis26-03-simpson", "slideshow": {"slide_type": "slide", "only": True}}},
        ("03", "vis26-03-simpson-rules"): {"task": VIS26_TASK, "after": "gen046", "cell_type": "markdown",
                               "sha256": "82630be3cbbf4ef5239ad9fbfec67dd71a2cfb8af7a9fc8a0341e8ccda146938",
                               "metadata": {"id": "vis26-03-simpson-rules", "slideshow": {"slide_type": "slide", "only": True}}},
        ("03", "vis26-03-segments"): {"task": VIS26_TASK, "after": "gen052", "cell_type": "markdown",
                               "sha256": "012b454782f49cc56234563c60b9cd327bc47ffc47d87ecf540f4a47c96775ee",
                               "metadata": {"id": "vis26-03-segments", "slideshow": {"slide_type": "slide", "only": True}}},
        ("03", "vis26-03-segments-multiplicity"): {"task": VIS26_TASK, "after": "gen054", "cell_type": "markdown",
                               "sha256": "446ea8d8b0065423507009128ce55ae3cda2b1ece46fba477013fc0d2177c9d0",
                               "metadata": {"id": "vis26-03-segments-multiplicity", "slideshow": {"slide_type": "slide", "only": True}}},
        ("03", "vis26-03-segments-post"): {"task": VIS26_TASK, "after": "vis26-03-segments-multiplicity", "cell_type": "markdown",
                               "sha256": "27d592754822a1e2806be1d803484e2f72929475245a95edeec5eb22bd8ac066",
                               "metadata": {"id": "vis26-03-segments-post", "slideshow": {"slide_type": "slide", "only": True}}},
        ("03", "vis26-03-funnel"): {"task": VIS26_TASK, "after": "gen057", "cell_type": "markdown",
                               "sha256": "856e01f7aa316a384eeec1692712a9dc5a7d434a6dca954a94a4eae5a7b86778",
                               "metadata": {"id": "vis26-03-funnel", "slideshow": {"slide_type": "slide", "only": True}}},
        ("03", "vis26-03-funnel-rules"): {"task": VIS26_TASK, "after": "gen059", "cell_type": "markdown",
                               "sha256": "2c30382aa0e241be549c00cd542d44d5b1e4f152a74aa5769fa3114e8d872c12",
                               "metadata": {"id": "vis26-03-funnel-rules", "slideshow": {"slide_type": "slide", "only": True}}},
        ("03", "vis26-03-twyman"): {"task": VIS26_TASK, "after": "gen062", "cell_type": "markdown",
                               "sha256": "da875481c053976fb70d7bb22c56f1a87080fc33e12750061a0b77d0820b810f",
                               "metadata": {"id": "vis26-03-twyman", "slideshow": {"slide_type": "slide", "only": True}}},
        ("03", "vis26-03-checklist"): {"task": VIS26_TASK, "after": "gen065", "cell_type": "markdown",
                               "sha256": "c6586165a482a89447f1f73c88d16ade90644749692fdd301e3f707ef02aa14f",
                               "metadata": {"id": "vis26-03-checklist", "slideshow": {"slide_type": "slide", "only": True}}},
        ("03", "vis26-03-takeaways"): {"task": VIS26_TASK, "after": "gen067", "cell_type": "markdown",
                               "sha256": "62fe6773679c217f88ad34ac3c8a70f5cc6ed429e6e9ad62e709d8ca420818c5",
                               "metadata": {"id": "vis26-03-takeaways", "slideshow": {"slide_type": "slide", "only": True}}},
        ("04", "vis26-04-task"): {"task": VIS26_TASK, "after": "zBbI-EN60bQ-", "cell_type": "markdown",
                               "sha256": "f23a4faff9ee61e144d8f9d32ff99acbad14ced9b3e425c8fb5fc33d94684163",
                               "metadata": {"id": "vis26-04-task", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("04", "vis26-04-multiple"): {"task": VIS26_TASK, "after": "LDNN4C1Hz-RS", "cell_type": "markdown",
                               "sha256": "38bab83a09ce50ed963e1535ac419e85d0c278fca1c15a2ddf0d8f55ed38dbb1",
                               "metadata": {"id": "vis26-04-multiple", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("04", "vis26-04-formal"): {"task": VIS26_TASK, "after": "O03f0OHK8YEL", "cell_type": "markdown",
                               "sha256": "ad3b9adada0b3bcc64fb997b43e9d84e08d78023dcbfe9b5bc1bc8dc92b81094",
                               "metadata": {"id": "vis26-04-formal", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("04", "vis26-04-consequences"): {"task": VIS26_TASK, "after": "BuNlSBnTetoD", "cell_type": "markdown",
                               "sha256": "a7d067df1a5e37c04d9247e3076d67ebba8b9935cb7dde5f63734737145b72b0",
                               "metadata": {"id": "vis26-04-consequences", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("04", "vis26-04-methods"): {"task": VIS26_TASK, "after": "GMV63YfHe5m7", "cell_type": "markdown",
                               "sha256": "676a66507a1a203d8a616e1aec17a0d2cabd66a97ab1b76d1d36ed5f544b3d2c",
                               "metadata": {"id": "vis26-04-methods", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("04", "vis26-04-fwer"): {"task": VIS26_TASK, "after": "H1a9UtpDiI9w", "cell_type": "markdown",
                               "sha256": "7837b8c2b7588849c419a6bd901bd4ecd8fd24b6a114c326e9f61942772d7f5b",
                               "metadata": {"id": "vis26-04-fwer", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("04", "vis26-04-fdr"): {"task": VIS26_TASK, "after": "4lg1gJCxiMNW", "cell_type": "markdown",
                               "sha256": "29d10833cd578692db9173a345556379a96eafc6ea06698a7a53347460cf7f6b",
                               "metadata": {"id": "vis26-04-fdr", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("04", "vis26-04-check"): {"task": VIS26_TASK, "after": "IkxoemTltwgi", "cell_type": "markdown",
                               "sha256": "262c8bbcea534a805946c998225d65e7fdba0c616ec293ba7417379bea985e35",
                               "metadata": {"id": "vis26-04-check", "slideshow": {"slide_type": "slide", "only": True}}},
        ("04", "vis26-04-adjusted"): {"task": VIS26_TASK, "after": "vis26-04-check", "cell_type": "markdown",
                               "sha256": "77aced75dc0ccffc9253c26faf1154bbf556a5a720daf591777a5cd9bc90a99b",
                               "metadata": {"id": "vis26-04-adjusted", "slideshow": {"slide_type": "slide", "only": True}}},
        ("04", "vis26-04-choose"): {"task": VIS26_TASK, "after": "iQLkPXCoa9bS", "cell_type": "markdown",
                               "sha256": "56e60ec2d7f91603e0d24d7a7f94617e949581c77419777d36dc221bcfc10c8b",
                               "metadata": {"id": "vis26-04-choose", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("04", "vis26-04-sim"): {"task": VIS26_TASK, "after": "tCBhB1nPX9_u", "cell_type": "markdown",
                               "sha256": "05d015a62eb540145af3e562fefa776ac19acb0020aaf56f2154591aa9003a6e",
                               "metadata": {"id": "vis26-04-sim", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("04", "vis26-04-design"): {"task": VIS26_TASK, "after": "AInscqj1cv5r", "cell_type": "markdown",
                               "sha256": "fd6a38befe29d90407c87cd89a81426f1f72c404d9ed41887eb1e4b9740ad056",
                               "metadata": {"id": "vis26-04-design", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("04", "vis26-04-setup"): {"task": VIS26_TASK, "after": "1TPgCEcma3jn", "cell_type": "markdown",
                               "sha256": "77474a3ce379f453858591927612d0ad01c2409331276899e224d0eaeff13ed5",
                               "metadata": {"id": "vis26-04-setup", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("04", "vis26-04-setup-errors"): {"task": VIS26_TASK, "after": "vis26-04-setup", "cell_type": "markdown",
                               "sha256": "0d55cfb4c9feebc3796596fca699893d507e0d57d5e7109f47d3a3d104063d14",
                               "metadata": {"id": "vis26-04-setup-errors", "slideshow": {"slide_type": "slide", "only": True}}},
        ("04", "vis26-04-sample-size"): {"task": VIS26_TASK, "after": "vis26-04-setup-errors", "cell_type": "markdown",
                               "sha256": "d6f22c38eb973dbd53d4271a863f91efd28d5ebffb83120fa29c785fef3571a4",
                               "metadata": {"id": "vis26-04-sample-size", "slideshow": {"slide_type": "slide", "only": True}}},
        ("04", "vis26-04-allocation"): {"task": VIS26_TASK, "after": "vis26-04-sample-size", "cell_type": "markdown",
                               "sha256": "69e74e805500144e6477f3f67ffd9525901923e304b8ec91ead38a33d2416a45",
                               "metadata": {"id": "vis26-04-allocation", "slideshow": {"slide_type": "slide", "only": True}}},
        ("04", "vis26-04-metrics"): {"task": VIS26_TASK, "after": "oQd4CR9i3TiX", "cell_type": "markdown",
                               "sha256": "45ffb8f7958f01b741676b075862291ebd8c236c597ed2e59610f9cdc18a2f91",
                               "metadata": {"id": "vis26-04-metrics", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("04", "vis26-04-guardrail"): {"task": VIS26_TASK, "after": "vis26-04-metrics", "cell_type": "markdown",
                               "sha256": "821651969bdece8f16d5846c1bbdb5b36d31a861a1293e5fb53ef1b04a433815",
                               "metadata": {"id": "vis26-04-guardrail", "slideshow": {"slide_type": "slide", "only": True}}},
        ("04", "vis26-04-guardrail-power"): {"task": VIS26_TASK, "after": "vis26-04-guardrail", "cell_type": "markdown",
                               "sha256": "a16589adc3d6ec70fe9e068ba581742c8e989e1e8bda04bd1e7c054f26b83195",
                               "metadata": {"id": "vis26-04-guardrail-power", "slideshow": {"slide_type": "slide", "only": True}}},
        ("04", "vis26-04-iut"): {"task": VIS26_TASK, "after": "vis26-04-guardrail-power", "cell_type": "markdown",
                               "sha256": "d4d75af64b0968ac1184e683b0ea5b564682a072304c1b816f4f527dcfb724b3",
                               "metadata": {"id": "vis26-04-iut", "slideshow": {"slide_type": "slide", "only": True}}},
        ("04", "vis26-04-spotify-full"): {"task": VIS26_TASK, "after": "vis26-04-iut", "cell_type": "markdown",
                               "sha256": "132d9c4d7648144526c6ee4396fd607d6375803f40626cd46ee784d59d69d312",
                               "metadata": {"id": "vis26-04-spotify-full", "slideshow": {"slide_type": "slide", "only": True}}},
        ("04", "vis26-04-conclusion"): {"task": VIS26_TASK, "after": "vis26-04-spotify-full", "cell_type": "markdown",
                               "sha256": "ddad98647ec16f042af9e49ab2650091a19f7cfed86a383d82e4ab514a6edb62",
                               "metadata": {"id": "vis26-04-conclusion", "slideshow": {"slide_type": "slide", "only": True}}},
        ("05", "vis26-05-why"): {"task": VIS26_TASK, "after": "0d2a3c77e025", "cell_type": "markdown",
                               "sha256": "1829842283330c19bad8ab062271b2abd38dfe962f0f775b05a9df834323c4c6",
                               "metadata": {"id": "vis26-05-why", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("05", "vis26-05-design"): {"task": VIS26_TASK, "after": "4c9a0b31ac46", "cell_type": "markdown",
                               "sha256": "d0cb35af6b49d417a11691ab6fa625462da88a20b699c8fe0284ec0582921f7c",
                               "metadata": {"id": "vis26-05-design", "slideshow": {"slide_type": "slide", "only": True}}},
        ("05", "vis26-05-outliers"): {"task": VIS26_TASK, "after": "dfcb2ab176a9", "cell_type": "markdown",
                               "sha256": "a2641e825f05bd3afe6c2916cabfccc90c43e524c059385df8a6cda75f090f88",
                               "metadata": {"id": "vis26-05-outliers", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("05", "vis26-05-outliers-results"): {"task": VIS26_TASK, "after": "vis26-05-outliers", "cell_type": "markdown",
                               "sha256": "c83e7b3249210553f74ada4a64d8e3ec2863febff6c3da9dbbd8175185ea83bf",
                               "metadata": {"id": "vis26-05-outliers-results", "slideshow": {"slide_type": "slide", "only": True}}},
        ("05", "vis26-05-strat"): {"task": VIS26_TASK, "after": "383ea063dc7a", "cell_type": "markdown",
                               "sha256": "2b444cee80dcbafa1c21775d9fcfeb83fa3d65b683b2c8cd352a738232c475e1",
                               "metadata": {"id": "vis26-05-strat", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("05", "vis26-05-strat-results"): {"task": VIS26_TASK, "after": "vis26-05-strat", "cell_type": "markdown",
                               "sha256": "5a5d472906b3a06ef17b1996ac6eb14f9f378a4ce825abb38ff3895a27b1557a",
                               "metadata": {"id": "vis26-05-strat-results", "slideshow": {"slide_type": "slide", "only": True}}},
        ("05", "vis26-05-buckets"): {"task": VIS26_TASK, "after": "90f565b64836", "cell_type": "markdown",
                               "sha256": "2bb724743000f7029401443b5d6593efd6e4c88797f4e9a9fae4279daa06e1ec",
                               "metadata": {"id": "vis26-05-buckets", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("05", "vis26-05-lin"): {"task": VIS26_TASK, "after": "4df681b15d45", "cell_type": "markdown",
                               "sha256": "3f3dbe5dfa16d428c5ebf1bd492029bbc38fd4983d684b5bf61e1c1a5481ef58",
                               "metadata": {"id": "vis26-05-lin", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("05", "vis26-05-lin-results"): {"task": VIS26_TASK, "after": "vis26-05-lin", "cell_type": "markdown",
                               "sha256": "c9f4a3c4e284e1fdecd562df9967af322b9355f4d1cd554daab6ab926a029c02",
                               "metadata": {"id": "vis26-05-lin-results", "slideshow": {"slide_type": "slide", "only": True}}},
        ("05", "vis26-05-vwe"): {"task": VIS26_TASK, "after": "20d75d102b0a", "cell_type": "markdown",
                               "sha256": "b74ca8ecb92413c38836f6acb2f46438aeb30de58ad444050cb65287e2dab9f0",
                               "metadata": {"id": "vis26-05-vwe", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("05", "vis26-05-vwe-results"): {"task": VIS26_TASK, "after": "vis26-05-vwe", "cell_type": "markdown",
                               "sha256": "b1f6f358968bf7475c1e05ec0a9e021623ca36ba7a6074f068f093ee9ca2a3de",
                               "metadata": {"id": "vis26-05-vwe-results", "slideshow": {"slide_type": "slide", "only": True}}},
        ("05", "vis26-05-cuped"): {"task": VIS26_TASK, "after": "68f358a26479", "cell_type": "markdown",
                               "sha256": "60b005d253578e120cfd7ea6039261c7053329b8598028a0d3d1b33ba2bc0755",
                               "metadata": {"id": "vis26-05-cuped", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("05", "vis26-05-cuped-rho2"): {"task": VIS26_TASK, "after": "85d7949fdeea", "cell_type": "markdown",
                               "sha256": "7ac739351da6a8edc908e3037f17d25f1e9f8bc057896ed38de5fc43acbf560f",
                               "metadata": {"id": "vis26-05-cuped-rho2", "slideshow": {"slide_type": "slide", "only": True}}},
        ("05", "vis26-05-cuped-covariate"): {"task": VIS26_TASK, "after": "2a8fee136f48", "cell_type": "markdown",
                               "sha256": "786e839b33df79f6bc85088bd9952b38052d69f08c503abeb3950a120d4445e0",
                               "metadata": {"id": "vis26-05-cuped-covariate", "slideshow": {"slide_type": "slide", "only": True}}},
        ("05", "vis26-05-cuped-log"): {"task": VIS26_TASK, "after": "b14-check", "cell_type": "markdown",
                               "sha256": "e04d72a32b4651b8fdfaf2ac0c345f07283b412ab23248547957c4ce1f2bfd1a",
                               "metadata": {"id": "vis26-05-cuped-log", "slideshow": {"slide_type": "slide", "only": True}}},
        ("05", "vis26-05-pcuped"): {"task": VIS26_TASK, "after": "94e3733e1e0c", "cell_type": "markdown",
                               "sha256": "bc73cdca302c26491dad2f0be4eb5e4a2c2ecba5f0d96aea23cfeb948d57ee01",
                               "metadata": {"id": "vis26-05-pcuped", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("05", "vis26-05-cupac"): {"task": VIS26_TASK, "after": "1731be20e923", "cell_type": "markdown",
                               "sha256": "5eff5110c9b3f24b261deb07e4c436528e026b624ab1acfa05f6f83dce91cd7c",
                               "metadata": {"id": "vis26-05-cupac", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("05", "vis26-05-mlrate"): {"task": VIS26_TASK, "after": "815046af395d", "cell_type": "markdown",
                               "sha256": "d8c822acbcc88c888601790946db0df80c68a1c11a26799da7bffc71522e3204",
                               "metadata": {"id": "vis26-05-mlrate", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("05", "vis26-05-ml-compare"): {"task": VIS26_TASK, "after": "1181d641ff9b", "cell_type": "markdown",
                               "sha256": "ad80122574b5e4f66da9433cf7ec71d946dbe5831b5fda546926abc321460a41",
                               "metadata": {"id": "vis26-05-ml-compare", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("05", "vis26-05-ml-results"): {"task": VIS26_TASK, "after": "vis26-05-ml-compare", "cell_type": "markdown",
                               "sha256": "e62f11f9487c47d02740a6f998f8591ec66812584edb009890416f61bfbc8652",
                               "metadata": {"id": "vis26-05-ml-results", "slideshow": {"slide_type": "slide", "only": True}}},
        ("05", "vis26-05-conclusion"): {"task": VIS26_TASK, "after": "d1270c895a6c", "cell_type": "markdown",
                               "sha256": "b4a7b5f2337c07fe557fd9920e7bdbf05bf843a759b6c7d93a6951714df2a4bf",
                               "metadata": {"id": "vis26-05-conclusion", "slideshow": {"slide_type": "fragment", "only": True}}},        ("06", "vis26-06-part1"): {"task": VIS26_TASK, "after": "b11-intro", "cell_type": "markdown",
                               "sha256": "fc7bcbf9d62d66ad0d1b69c1ee5168f07610dacad1b9869502ac00b98d13a7c0",
                               "metadata": {"id": "vis26-06-part1", "slideshow": {"slide_type": "slide", "only": True}}},
        ("06", "vis26-06-weeks"): {"task": VIS26_TASK, "after": "b11-weekly-md", "cell_type": "markdown",
                               "sha256": "7b8a768227ed9af4852af16bf1f50c2e9d25ab8de970262ac91873a38d6e4539",
                               "metadata": {"id": "vis26-06-weeks", "slideshow": {"slide_type": "slide", "only": True}}},
        ("06", "vis26-06-users"): {"task": VIS26_TASK, "after": "b11-returning-md", "cell_type": "markdown",
                               "sha256": "19616b9040a3cf637fc1dc965c86bf2e412b96551ada9555e835dc5cd04bcf3d",
                               "metadata": {"id": "vis26-06-users", "slideshow": {"slide_type": "slide", "only": True}}},
        ("06", "vis26-06-ratio"): {"task": VIS26_TASK, "after": "b11-ratio-md", "cell_type": "markdown",
                               "sha256": "5fc50b4febe1bc41beaf3a3fe383d4d6feff81e672a47f425fbf97f3065f4f06",
                               "metadata": {"id": "vis26-06-ratio", "slideshow": {"slide_type": "slide", "only": True}}},
        ("06", "vis26-06-cuped"): {"task": VIS26_TASK, "after": "b11-cuped-md", "cell_type": "markdown",
                               "sha256": "188ee18400663ec6a341c71e6eba11a8a670ee97535235ff24ca9a1ee6d43aa6",
                               "metadata": {"id": "vis26-06-cuped", "slideshow": {"slide_type": "slide", "only": True}}},
        ("06", "vis26-06-duration"): {"task": VIS26_TASK, "after": "b11-summary", "cell_type": "markdown",
                               "sha256": "d7a1bdc770f46281aea1237534e8e7a9564dafca19bfc5c9c4cf5ca1f48c6d17",
                               "metadata": {"id": "vis26-06-duration", "slideshow": {"slide_type": "slide", "only": True}}},
        ("06", "vis26-06-part2"): {"task": VIS26_TASK, "after": "b11-part2", "cell_type": "markdown",
                               "sha256": "8667b0217e23c2558308d9700bd7e422818a4f4bae10449732b903571b130ae2",
                               "metadata": {"id": "vis26-06-part2", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("06", "vis26-06-success"): {"task": VIS26_TASK, "after": "6NxS5E8WOF5F", "cell_type": "markdown",
                               "sha256": "3b626f1ad8f0e85014ccd7284d7f33da249121016c81464c6ec26fb02acbc463",
                               "metadata": {"id": "vis26-06-success", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("06", "vis26-06-costs"): {"task": VIS26_TASK, "after": "vPy_J0wCQcUm", "cell_type": "markdown",
                               "sha256": "cdbd916c9f58407eb6bf23b3a1c9bf2c9128d5a5fbdfa4958dac9e0ed1e9948d",
                               "metadata": {"id": "vis26-06-costs", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("06", "vis26-06-params"): {"task": VIS26_TASK, "after": "Uj9g5QWK-ogW", "cell_type": "markdown",
                               "sha256": "0e9ffb8e9e95fa1cc237f9a0a8eba1a63beb7a515ac313c16b1642d46b910d1a",
                               "metadata": {"id": "vis26-06-params", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("06", "vis26-06-prior"): {"task": VIS26_TASK, "after": "H415x6tE-xNY", "cell_type": "markdown",
                               "sha256": "1e8381e50744a326ba32aebcd67d39869448bb490bc30db975356828db58332f",
                               "metadata": {"id": "vis26-06-prior", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("06", "vis26-06-prior-scenarios"): {"task": VIS26_TASK, "after": "9n27pq9XJC62", "cell_type": "markdown",
                               "sha256": "73707d7d506138b61ccf6962c1a63c40786288be3f463cab3cd210112cc8d191",
                               "metadata": {"id": "vis26-06-prior-scenarios", "slideshow": {"slide_type": "slide", "only": True}}},
        ("06", "vis26-06-risk"): {"task": VIS26_TASK, "after": "nFyzNAZn--_V", "cell_type": "markdown",
                               "sha256": "621a8fef889a028e5349edcf642e2db2009799216cdeefcf3140924013ae6c68",
                               "metadata": {"id": "vis26-06-risk", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("06", "vis26-06-breakeven"): {"task": VIS26_TASK, "after": "biwGvLYrjENE", "cell_type": "markdown",
                               "sha256": "461480867b0bf3da6d95f1f047efe565027bfa166a6b37f04fc5d66816a5963c",
                               "metadata": {"id": "vis26-06-breakeven", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("06", "vis26-06-risk-adjusted"): {"task": VIS26_TASK, "after": "BpBv0b7WXOgX", "cell_type": "markdown",
                               "sha256": "9d218ae1429147626b05585ad722b5f95adea954beee64a76ec09ad2ebd06208",
                               "metadata": {"id": "vis26-06-risk-adjusted", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("06", "vis26-06-rr-results"): {"task": VIS26_TASK, "after": "risk_reward_core", "cell_type": "markdown",
                               "sha256": "3e66db3b2525978dd905bf45f3d6ff20398f57fbf7e031d92e2d07037f6c8bb3",
                               "metadata": {"id": "vis26-06-rr-results", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("06", "vis26-06-search"): {"task": VIS26_TASK, "after": "KcBAScD7_CiB", "cell_type": "markdown",
                               "sha256": "892a4aa5fa007009b0db4cf8f386bde20eff7230b70c98518da3ac25414d0715",
                               "metadata": {"id": "vis26-06-search", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("06", "vis26-06-limits"): {"task": VIS26_TASK, "after": "TkKnehtx_S_R", "cell_type": "markdown",
                               "sha256": "69f30393e27a30b672af7b9f26d050ec38a79d992eb007c1dc1ff1e12dd00730",
                               "metadata": {"id": "vis26-06-limits", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("06", "vis26-06-limits-short"): {"task": VIS26_TASK, "after": "UWBNCTN5SHLu", "cell_type": "markdown",
                               "sha256": "143e2e32a252232fa9020dab4d07219b8733699a19f09a2e362d26ac3f51b8d5",
                               "metadata": {"id": "vis26-06-limits-short", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("06", "vis26-06-limits-long"): {"task": VIS26_TASK, "after": "b1J0m-X2SKeh", "cell_type": "markdown",
                               "sha256": "980fbf0904e493afe8c99c71da11d38bb7a155d4f05d3b45cb73b3a33467c891",
                               "metadata": {"id": "vis26-06-limits-long", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("06", "vis26-06-conclusion"): {"task": VIS26_TASK, "after": "l06-roi-result", "cell_type": "markdown",
                               "sha256": "469066a1bc25fd0fae98aa13c86fcece9152d10bcdc6860b208fe5f2988080cd",
                               "metadata": {"id": "vis26-06-conclusion", "slideshow": {"slide_type": "slide", "only": True}}},
        ("06", "vis26-06-design-plane"): {"task": VIS26_TASK, "after": "vis26-06-conclusion", "cell_type": "markdown",
                               "sha256": "eb39d618e343380c0cd2e48bd1f77f80e7b61582d5e855aae4a41db7075b5d7b",
                               "metadata": {"id": "vis26-06-design-plane", "slideshow": {"slide_type": "slide", "only": True}}},
        ("06", "vis26-06-alpha-half"): {"task": VIS26_TASK, "after": "alpha_half", "cell_type": "markdown",
                               "sha256": "1c16cd9794466e085bf537300e45db5277ea0722356808838e5eaa45c317bb3c",
                               "metadata": {"id": "vis26-06-alpha-half", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("06", "vis26-06-provocation"): {"task": VIS26_TASK, "after": "9H4avXL1IlTQ", "cell_type": "markdown",
                               "sha256": "d99e74f739531df692b24d2b609d93405c055f230af84686dc94bce7fbe3d069",
                               "metadata": {"id": "vis26-06-provocation", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("06", "vis26-06-asymmetry"): {"task": VIS26_TASK, "after": "sZkaUkXFI9HZ", "cell_type": "markdown",
                               "sha256": "68e2e8209fe95cbfa32ef1a56d0f7e98401bc51d750c097c658feb438f12fea7",
                               "metadata": {"id": "vis26-06-asymmetry", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("07", "vis26-07-why-power"): {"task": VIS26_TASK, "after": "5fcab2a8dfaa", "cell_type": "markdown",
                               "sha256": "a7fc4a67fe18b8d02dafd668f94c08a26e2672209309036b2acb07f30b2fadfc",
                               "metadata": {"id": "vis26-07-why-power", "slideshow": {"slide_type": "slide", "only": True}}},
        ("07", "vis26-07-classic"): {"task": VIS26_TASK, "after": "da48edfd4f63", "cell_type": "markdown",
                               "sha256": "df956ce42c215d11bd86105dd566531f455e1a418be4296050eb7da9c6c43c14",
                               "metadata": {"id": "vis26-07-classic", "slideshow": {"slide_type": "slide", "only": True}}},
        ("07", "vis26-07-errors"): {"task": VIS26_TASK, "after": "ac9645a44c1c", "cell_type": "markdown",
                               "sha256": "dd946d03611c131ff18dac897da50b2fcef8bbae6150dcca4b755a6447edf08e",
                               "metadata": {"id": "vis26-07-errors", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("07", "vis26-07-type-s"): {"task": VIS26_TASK, "after": "2a467f8c3b97", "cell_type": "markdown",
                               "sha256": "fb48ccd489dd878b69f08990f85804aba6cee661de5fda7ebbffda6c1d24b9bd",
                               "metadata": {"id": "vis26-07-type-s", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("07", "vis26-07-type-m"): {"task": VIS26_TASK, "after": "59bf4ae97719", "cell_type": "markdown",
                               "sha256": "cc20e6538c6616da25628147abe0deb65ed566609d8befe019672bf4776a73b7",
                               "metadata": {"id": "vis26-07-type-m", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("07", "vis26-07-why-ab"): {"task": VIS26_TASK, "after": "2000cb67a132", "cell_type": "markdown",
                               "sha256": "9873bce30919816903eefd9341e041a79d8340babfde87d9705d4b0a104f1458",
                               "metadata": {"id": "vis26-07-why-ab", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("07", "vis26-07-how-calc"): {"task": VIS26_TASK, "after": "d382fe3ad7eb", "cell_type": "markdown",
                               "sha256": "c3181082bc460e9d6649fbc5dbdacb6d307b9279e5f53215c2b83e54decbc0f2",
                               "metadata": {"id": "vis26-07-how-calc", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("07", "vis26-07-design-analysis"): {"task": VIS26_TASK, "after": "1378ef49a9ef", "cell_type": "markdown",
                               "sha256": "a5051fcc4b3c02f882d8d6660db1cb44fac77a59251647aef083e86d870d4186",
                               "metadata": {"id": "vis26-07-design-analysis", "slideshow": {"slide_type": "slide", "only": True}}},
        ("07", "vis26-07-plausible"): {"task": VIS26_TASK, "after": "e2cc3cb7bad5", "cell_type": "markdown",
                               "sha256": "68b6e7540f01f1df5d6262b4b1649d80d403838d9947418d746c9b339c2e7659",
                               "metadata": {"id": "vis26-07-plausible", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("07", "vis26-07-simulations"): {"task": VIS26_TASK, "after": "6f53d3b5981a", "cell_type": "markdown",
                               "sha256": "4420aef666c6c7a1476e73d04aad400158b229d16b7d9242117a546c1dda93e6",
                               "metadata": {"id": "vis26-07-simulations", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("07", "vis26-07-sim2"): {"task": VIS26_TASK, "after": "e7b7763f3bc9", "cell_type": "markdown",
                               "sha256": "731ef8da42ea5c3c520ad3f2708b841340fcd42e28d5fae67a8926ab1430852f",
                               "metadata": {"id": "vis26-07-sim2", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("07", "vis26-07-sim3"): {"task": VIS26_TASK, "after": "6a5116c2ae00", "cell_type": "markdown",
                               "sha256": "df5b3e44a879c6a36ed976809e833538e7637c7fc2e4dc4437336207d0e99908",
                               "metadata": {"id": "vis26-07-sim3", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("07", "vis26-07-real-ab"): {"task": VIS26_TASK, "after": "1d7b81267fcb", "cell_type": "markdown",
                               "sha256": "4c6f43e6d37a4c970c4b0b5a6c4543b64b9c5220cc96b16fdd1eafaed3ef7ad7",
                               "metadata": {"id": "vis26-07-real-ab", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("07", "vis26-07-paper"): {"task": VIS26_TASK, "after": "3276a8967741", "cell_type": "markdown",
                               "sha256": "59df6f3179bf540437834b67e5c9daaa2fd67333b5d7a62642db456f5d5efe2f",
                               "metadata": {"id": "vis26-07-paper", "slideshow": {"slide_type": "slide", "only": True}}},
        ("07", "vis26-07-both-cases"): {"task": VIS26_TASK, "after": "a852beac30b7", "cell_type": "markdown",
                               "sha256": "4cb16f7d96bb4639c2c9399695b7c52d7e8da52b964f79f2528cd12a62947d59",
                               "metadata": {"id": "vis26-07-both-cases", "slideshow": {"slide_type": "slide", "only": True}}},
        ("07", "vis26-07-practice"): {"task": VIS26_TASK, "after": "d6b04f58a94e", "cell_type": "markdown",
                               "sha256": "a12947a15d948168cd7a2ca305150b6d5a5572be0c6a435b3fe329876d2a4a8a",
                               "metadata": {"id": "vis26-07-practice", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("07", "vis26-07-shrink"): {"task": VIS26_TASK, "after": "5933142bb896", "cell_type": "markdown",
                               "sha256": "e571cfc8bd962bb4bd29e65aaf14ff139e251d2301a458e8dc48e67e8ec37ea6",
                               "metadata": {"id": "vis26-07-shrink", "slideshow": {"slide_type": "slide", "only": True}}},
        ("07", "vis26-07-dont"): {"task": VIS26_TASK, "after": "l07-s-cloud-result", "cell_type": "markdown",
                               "sha256": "cccc796d0bad01000b0b7f0317e79b72883cf1e6285394af2f3231d93d42b81b",
                               "metadata": {"id": "vis26-07-dont", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("07", "vis26-07-cloud"): {"task": VIS26_TASK, "after": "vis26-07-dont", "cell_type": "markdown",
                               "sha256": "0012add2ac575777ed62df44b203b46c3ae6f16304df36b1d8925f7c5edc8cb4",
                               "metadata": {"id": "vis26-07-cloud", "slideshow": {"slide_type": "slide", "only": True}}},
        ("09", "vis26-09-peeking"): {"task": VIS26_TASK, "after": "p1", "cell_type": "markdown",
                               "sha256": "301716da15bc2a1ab9bf4d06653126a090fd84d48125ac0f54c76049becf05e7",
                               "metadata": {"id": "vis26-09-peeking", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("09", "vis26-09-sprt"): {"task": VIS26_TASK, "after": "jTiXZj9S-GOe", "cell_type": "markdown",
                               "sha256": "edee2df56e2a8599c195d533c6bd9f8a73c5081b41966a033398d9dd949011fa",
                               "metadata": {"id": "vis26-09-sprt", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("09", "vis26-09-msprt"): {"task": VIS26_TASK, "after": "xnWs3F8PDugw", "cell_type": "markdown",
                               "sha256": "40a9f570c22d30e25e7343a5c1d163a803c9a8c563279d1ebbe994de69103fd4",
                               "metadata": {"id": "vis26-09-msprt", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("09", "vis26-09-avi"): {"task": VIS26_TASK, "after": "VWN78B9nD0Gx", "cell_type": "markdown",
                               "sha256": "b8c185f8c5df77ac4d2c68aa5ededc9548e4bcfda34a5afea06fc36dd2941cfe",
                               "metadata": {"id": "vis26-09-avi", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("09", "vis26-09-gst"): {"task": VIS26_TASK, "after": "ox8OoxVXD34A", "cell_type": "markdown",
                               "sha256": "99249fc043bc47d1d904aad1e898c66276a3bf7599e6376f1dc1a55457db11ec",
                               "metadata": {"id": "vis26-09-gst", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("09", "vis26-09-compare"): {"task": VIS26_TASK, "after": "8MWTeIhdD7yw", "cell_type": "markdown",
                               "sha256": "c60221a2dc0adf154d6a1ab3f331d10de48aaa5d4cfb053b33ef788d46b1de93",
                               "metadata": {"id": "vis26-09-compare", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("09", "vis26-09-reserve"): {"task": VIS26_TASK, "after": "b16-reserve-md", "cell_type": "markdown",
                               "sha256": "2b8217c29bdd7d127ce1eb47557be8ccac59ee1ccf45c3da26a3fb2ff2a2d115",
                               "metadata": {"id": "vis26-09-reserve", "slideshow": {"slide_type": "slide", "only": True}}},
        ("09", "vis26-09-after-stop"): {"task": VIS26_TASK, "after": "b16-after-stop-md", "cell_type": "markdown",
                               "sha256": "6a49a7a17a174af99118a258ca90d9423884078c6abf7ac3959217586494229c",
                               "metadata": {"id": "vis26-09-after-stop", "slideshow": {"slide_type": "slide", "only": True}}},
        ("09", "vis26-09-boundary"): {"task": VIS26_TASK, "after": "l09-boundary-intro", "cell_type": "markdown",
                               "sha256": "8a0533b7ee262708b87bc9cafa6047789cf308f05891cffb78af2c42b356bf4a",
                               "metadata": {"id": "vis26-09-boundary", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("10", "vis26-10-task"): {"task": VIS26_TASK, "after": "md-004", "cell_type": "markdown",
                               "sha256": "81f76913506b846f95c47fc81d025eddb32ad6ebb62c772592ddb529425a3b5a",
                               "metadata": {"id": "vis26-10-task", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("10", "vis26-10-framework"): {"task": VIS26_TASK, "after": "KxeDEYOiFFG0", "cell_type": "markdown",
                               "sha256": "572f314f844f35439ccb2e55657883d063d8b94b269e302dda99ce3af8d6a81e",
                               "metadata": {"id": "vis26-10-framework", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("10", "vis26-10-zb"): {"task": VIS26_TASK, "after": "md-005", "cell_type": "markdown",
                               "sha256": "9f9c06396bd97fa3e915d87cdd058db0ecf755ccf85947bb9a74ff85e788017b",
                               "metadata": {"id": "vis26-10-zb", "slideshow": {"slide_type": "slide", "only": True}}},
        ("10", "vis26-10-cp"): {"task": VIS26_TASK, "after": "md-008", "cell_type": "markdown",
                               "sha256": "ff59c0d7061d4084690814ec89dcc72cf7d4876dbf8387bcec6653c22cdb8591",
                               "metadata": {"id": "vis26-10-cp", "slideshow": {"slide_type": "slide", "only": True}}},
        ("10", "vis26-10-ppos"): {"task": VIS26_TASK, "after": "md-016", "cell_type": "markdown",
                               "sha256": "e54f554cda73437c09166323b7306fc8339b944d30ecab2ce8f984567b5d3125",
                               "metadata": {"id": "vis26-10-ppos", "slideshow": {"slide_type": "slide", "only": True}}},
        ("10", "vis26-10-beta"): {"task": VIS26_TASK, "after": "md-018", "cell_type": "markdown",
                               "sha256": "71b881aa7bf622b68782ed923cb238ff08cabb31f01ec71e1d37e9b1a1685ab5",
                               "metadata": {"id": "vis26-10-beta", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("10", "vis26-10-errors"): {"task": VIS26_TASK, "after": "md-026", "cell_type": "markdown",
                               "sha256": "7cdd70aff1735cf5024eab59f0cf63546c90eb541cbee3f3eae4c6c56d31caab",
                               "metadata": {"id": "vis26-10-errors", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("10", "vis26-10-methods"): {"task": VIS26_TASK, "after": "md-032", "cell_type": "markdown",
                               "sha256": "7409589ffff8da12a3487bbeb08fbecbe9673fd2743eb1b90a836e9f4474b34c",
                               "metadata": {"id": "vis26-10-methods", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("10", "vis26-10-asn"): {"task": VIS26_TASK, "after": "md-heatmap-intro", "cell_type": "markdown",
                               "sha256": "693dd7264edf84ceb19da2977bf87d9b8f6f81b057ce06acc16c976886121a12",
                               "metadata": {"id": "vis26-10-asn", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("10", "vis26-10-powerloss"): {"task": VIS26_TASK, "after": "md-powerloss-intro", "cell_type": "markdown",
                               "sha256": "02a1afc86fd0b442b81bd44aaa24f6ec24dc3b2c68756d6f6cb22343db58b640",
                               "metadata": {"id": "vis26-10-powerloss", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("10", "vis26-10-practice"): {"task": VIS26_TASK, "after": "md-031", "cell_type": "markdown",
                               "sha256": "c1ba5cedf4f7c54d805ebc7a3ab8c6e31e7119636d9277e0df3e91636c2d0853",
                               "metadata": {"id": "vis26-10-practice", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("10", "vis26-10-summary"): {"task": VIS26_TASK, "after": "2b4affdb", "cell_type": "markdown",
                               "sha256": "8348b08e43f83da924138aece8a9c8a3e7436e631df48bb80693bff4c57d60a1",
                               "metadata": {"id": "vis26-10-summary", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("10", "vis26-10-when"): {"task": VIS26_TASK, "after": "vis26-10-practice", "cell_type": "markdown",
                               "sha256": "2b98f7a4f5f86af4701a3e095091b211f8a913a329bc98bbc96197c2d1474f07",
                               "metadata": {"id": "vis26-10-when", "slideshow": {"slide_type": "slide", "only": True}}},
        ("10", "vis26-10-passed"): {"task": VIS26_TASK, "after": "md-037", "cell_type": "markdown",
                               "sha256": "3b9dd5101fd806c0ef19e45e2cbad7a63b49f0c8b7f5acf3900ccc0a7057e3ae",
                               "metadata": {"id": "vis26-10-passed", "slideshow": {"slide_type": "slide", "only": True}}},
        ("12", "vis26-12-why"): {"task": VIS26_TASK, "after": "cell-003", "cell_type": "markdown",
                               "sha256": "17e33dd7d944f435dd6aff68de717bb1abd0f6d0ffd5e16f3abb680a38ae567d",
                               "metadata": {"id": "vis26-12-why", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("12", "vis26-12-naive"): {"task": VIS26_TASK, "after": "cell-012", "cell_type": "markdown",
                               "sha256": "7466b5106293aa90c2a6069fe1bcd11becb3db765b34ed6cc8e70e21397a4a9f",
                               "metadata": {"id": "vis26-12-naive", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("12", "vis26-12-power"): {"task": VIS26_TASK, "after": "cell-014", "cell_type": "markdown",
                               "sha256": "fd7d369b8c93cc3761f3335f1243073bb1c1c58cd343b2afca394cbde377784f",
                               "metadata": {"id": "vis26-12-power", "slideshow": {"slide_type": "slide", "only": True}}},
        ("12", "vis26-12-estimand"): {"task": VIS26_TASK, "after": "cell-018", "cell_type": "markdown",
                               "sha256": "8d6c5654a60340a9e2f1ff3bcc42d8e43a3bff6f3f63f9d58abc659ee69f4fb2",
                               "metadata": {"id": "vis26-12-estimand", "slideshow": {"slide_type": "slide", "only": True}}},
        ("12", "vis26-12-analyze"): {"task": VIS26_TASK, "after": "cell-025", "cell_type": "markdown",
                               "sha256": "151fc3e13b76b7a4aad6354e847f77ceea3682c3fee53095d8a13158c6844a7d",
                               "metadata": {"id": "vis26-12-analyze", "slideshow": {"slide_type": "slide", "only": True}}},
        ("12", "vis26-12-schools"): {"task": VIS26_TASK, "after": "cell-032", "cell_type": "markdown",
                               "sha256": "aa649bf311db24faf1242bed0d5dc1b397da2322af66bf2e08ec3f666b6cfb3f",
                               "metadata": {"id": "vis26-12-schools", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("12", "vis26-12-residual"): {"task": VIS26_TASK, "after": "cell-045", "cell_type": "markdown",
                               "sha256": "2187f38eaedd0fdf533b5ab890f740499b74ae4e15263f59cda73c432ea05db9",
                               "metadata": {"id": "vis26-12-residual", "slideshow": {"slide_type": "slide", "only": True}}},
        ("12", "vis26-12-placebo"): {"task": VIS26_TASK, "after": "cell-055", "cell_type": "markdown",
                               "sha256": "72967e285a8a89ecbbb38ceb79662b75636c4d31ca111cf9287c7a02ab0545f8",
                               "metadata": {"id": "vis26-12-placebo", "slideshow": {"slide_type": "slide", "only": True}}},
        ("12", "vis26-12-avito"): {"task": VIS26_TASK, "after": "cell-057", "cell_type": "markdown",
                               "sha256": "64cb4c2eb756712cc767ebab90db92a3395b1ff2fcc53d045d1b529ea6813816",
                               "metadata": {"id": "vis26-12-avito", "slideshow": {"slide_type": "slide", "only": True}}},
        ("13", "vis26-13-two-questions"): {"task": VIS26_TASK, "after": "b10c-intro", "cell_type": "markdown",
                               "sha256": "b1c05793c9fcd6f34255603e2b75395541b09cce90153d7e7c94d5042f24e9a1",
                               "metadata": {"id": "vis26-13-two-questions", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("13", "vis26-13-bayes"): {"task": VIS26_TASK, "after": "C95Wjq5hq-v5", "cell_type": "markdown",
                               "sha256": "9e7f905d8aaae22e6a671385dd9e6de08d1646922fcbcd85db0d4a4f5b5855fe",
                               "metadata": {"id": "vis26-13-bayes", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("13", "vis26-13-case"): {"task": VIS26_TASK, "after": "yTEzGJGDNM1n", "cell_type": "markdown",
                               "sha256": "ece420412809a3d83f2b98f4240161b577aaad46711da07bc33a817244c293f5",
                               "metadata": {"id": "vis26-13-case", "slideshow": {"slide_type": "slide", "only": True}}},
        ("13", "vis26-13-pymc"): {"task": VIS26_TASK, "after": "m5Z0QuMaq6Tv", "cell_type": "markdown",
                               "sha256": "abc73a8ca6b835e88e09d16aaa74a8196fa4efb79eee5bfbe26c7fa21e1c9ee3",
                               "metadata": {"id": "vis26-13-pymc", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("13", "vis26-13-pymc-results"): {"task": VIS26_TASK, "after": "b10c-wf-summary-md", "cell_type": "markdown",
                               "sha256": "f20aba1b8f2be4bf62ddbb19f7d18b3cc7f9fb305de1f80110ca03559a1b4e6c",
                               "metadata": {"id": "vis26-13-pymc-results", "slideshow": {"slide_type": "slide", "only": True}}},
        ("13", "vis26-13-decision"): {"task": VIS26_TASK, "after": "UdoGVeIiqTCy", "cell_type": "markdown",
                               "sha256": "13577c24164cc1c4e7dbc7f51e87a8729adc87de8287f07e8e85592f97ff793b",
                               "metadata": {"id": "vis26-13-decision", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("13", "vis26-13-conv"): {"task": VIS26_TASK, "after": "3b1HGJo8sUrg", "cell_type": "markdown",
                               "sha256": "bfe4673184bbf02ede1946e73bd7ef6538c110081580d06fd7865613637b07b6",
                               "metadata": {"id": "vis26-13-conv", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("13", "vis26-13-priors"): {"task": VIS26_TASK, "after": "T_Z-2N9axnY-", "cell_type": "markdown",
                               "sha256": "5ff841ad577f733787223d179b4c3ce407d7a8552bfdacc1261414f4ab56fb7d",
                               "metadata": {"id": "vis26-13-priors", "slideshow": {"slide_type": "slide", "only": True}}},
        ("13", "vis26-13-aa-real"): {"task": VIS26_TASK, "after": "Ixue5sjxzGpZ", "cell_type": "markdown",
                               "sha256": "4db86a56c8fd2936ef8bf0eb3f8801e6f4311653638a200b038e3fa8730010aa",
                               "metadata": {"id": "vis26-13-aa-real", "slideshow": {"slide_type": "slide", "only": True}}},
        ("13", "vis26-13-exact-pvalue"): {"task": VIS26_TASK, "after": "gen079", "cell_type": "markdown",
                               "sha256": "6c6d2c0d5eed3f0c016a4237d608642f0c77c8379f1a85164521661c5bc5b859",
                               "metadata": {"id": "vis26-13-exact-pvalue", "slideshow": {"slide_type": "slide", "only": True}}},
        ("13", "vis26-13-peeking"): {"task": VIS26_TASK, "after": "gen082", "cell_type": "markdown",
                               "sha256": "ee7c282d4c2a230b6d8223abf25a589e50f98c5a94ae3a8de9f4173f066129bf",
                               "metadata": {"id": "vis26-13-peeking", "slideshow": {"slide_type": "slide", "only": True}}},
        ("13", "vis26-13-loss"): {"task": VIS26_TASK, "after": "gen085", "cell_type": "markdown",
                               "sha256": "69f9913d16cc53b570b1fffddcb6458b70e899889a88a1e49ec193bb3a9a7b38",
                               "metadata": {"id": "vis26-13-loss", "slideshow": {"slide_type": "slide", "only": True}}},
        ("13", "vis26-13-revenue-model"): {"task": VIS26_TASK, "after": "OyRWZ8KUskGw", "cell_type": "markdown",
                               "sha256": "222067ea88f9101eaf2feb7817cfcefe3fa975749fe1181775f738c2905f93ae",
                               "metadata": {"id": "vis26-13-revenue-model", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("13", "vis26-13-revenue"): {"task": VIS26_TASK, "after": "vy4jSgLoDtKC", "cell_type": "markdown",
                               "sha256": "7e1a5bcd2d49be87fd946eca3be01f55ea612d12592df5616ccb97286ba24622",
                               "metadata": {"id": "vis26-13-revenue", "slideshow": {"slide_type": "slide", "only": True}}},
        ("13", "vis26-13-abc"): {"task": VIS26_TASK, "after": "r9WE-DCHsZyO", "cell_type": "markdown",
                               "sha256": "d6c8ccbc3d419b604064cbbd088961db1b233a90c40b7238363320213b15dba5",
                               "metadata": {"id": "vis26-13-abc", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("13", "vis26-13-compare"): {"task": VIS26_TASK, "after": "KWbIeyEDKbE0", "cell_type": "markdown",
                               "sha256": "4fca8b30017f46e0a67befd7d32aeb618253a652d5934b48f63138e9312aee46",
                               "metadata": {"id": "vis26-13-compare", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("13", "vis26-13-conclusion"): {"task": VIS26_TASK, "after": "ee2jHH8MKbfc", "cell_type": "markdown",
                               "sha256": "24c7f3b454796b85bde22d625fd7eb42a19b477ac17d9c62a8b61a7a105d0715",
                               "metadata": {"id": "vis26-13-conclusion", "slideshow": {"slide_type": "slide", "only": True}}},
        ("14", "vis26-14-ab"): {"task": VIS26_TASK, "after": "5NashuOx0qZZ", "cell_type": "markdown",
                               "sha256": "b4d77411b6143f2b327a1df4491fbc6880f1165a1fd21f91b1a726084129a7a7",
                               "metadata": {"id": "vis26-14-ab", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("14", "vis26-14-explore"): {"task": VIS26_TASK, "after": "FyLlaSNjhCtw", "cell_type": "markdown",
                               "sha256": "e71c667801b6dad48e1d7892fa8ce5cf14a8e4c7415658f2a8418ab7ecce088a",
                               "metadata": {"id": "vis26-14-explore", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("14", "vis26-14-formal"): {"task": VIS26_TASK, "after": "CdUUENayqGNp", "cell_type": "markdown",
                               "sha256": "eeb2a81b97ea6de6447b45b0570894fb0153a84058d617d4ccdfea1b8055e1ba",
                               "metadata": {"id": "vis26-14-formal", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("14", "vis26-14-regret"): {"task": VIS26_TASK, "after": "-voH2Xsy12G2", "cell_type": "markdown",
                               "sha256": "4fd8e076fc0c55562cffed539039b976767d2fd3dbfa23ca2ac44f94beb244ff",
                               "metadata": {"id": "vis26-14-regret", "slideshow": {"slide_type": "slide", "only": True}}},
        ("14", "vis26-14-strategies"): {"task": VIS26_TASK, "after": "9w9H6L0whC4X", "cell_type": "markdown",
                               "sha256": "4bf0c227ac93e5be35d524645e9c6df690f0413eff92b4fd372fffcf90a21681",
                               "metadata": {"id": "vis26-14-strategies", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("14", "vis26-14-eps"): {"task": VIS26_TASK, "after": "WyTuXKPPhC8D", "cell_type": "markdown",
                               "sha256": "e64a40bedf596dc2a6d92fba73e0b6a978a8568a26897ca56051d42f106eec71",
                               "metadata": {"id": "vis26-14-eps", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("14", "vis26-14-softmax"): {"task": VIS26_TASK, "after": "0gAEv2zfhTI9", "cell_type": "markdown",
                               "sha256": "279f92b426d64df1f64f9b26edcf23264ce0434ecbfc6120a4eb20536899afa4",
                               "metadata": {"id": "vis26-14-softmax", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("14", "vis26-14-ucb"): {"task": VIS26_TASK, "after": "GkBgRkVmhWX4", "cell_type": "markdown",
                               "sha256": "e41e0ffcf69936d668bd61dd9ee818ef7373eaa42868321fdc95a7e6113a5bb0",
                               "metadata": {"id": "vis26-14-ucb", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("14", "vis26-14-ucb1"): {"task": VIS26_TASK, "after": "ux1jXyN1Cf6G", "cell_type": "markdown",
                               "sha256": "2f04572630131aa4aac88dff675b12488b128f2f71937ebe9ce5e4b90dc63d97",
                               "metadata": {"id": "vis26-14-ucb1", "slideshow": {"slide_type": "slide", "only": True}}},
        ("14", "vis26-14-thompson"): {"task": VIS26_TASK, "after": "i0Xctz31hbz_", "cell_type": "markdown",
                               "sha256": "664479e6443e52de0df786544cee6aa4fcf09230a523e7687bd09a43a0c1fe60",
                               "metadata": {"id": "vis26-14-thompson", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("14", "vis26-14-sim"): {"task": VIS26_TASK, "after": "yuhlaBv0D8j7", "cell_type": "markdown",
                               "sha256": "6ba104f912babbaf4ad8325bee2b8d5dac291e6ea696404a9482e2068d3fdee1",
                               "metadata": {"id": "vis26-14-sim", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("14", "vis26-14-far-arms"): {"task": VIS26_TASK, "after": "gen026", "cell_type": "markdown",
                               "sha256": "cd252ca3b32059a5ed509d1f3827bca1e2c9ff035c28acfb6bce52e668390be6",
                               "metadata": {"id": "vis26-14-far-arms", "slideshow": {"slide_type": "slide", "only": True}}},
        ("14", "vis26-14-close-arms"): {"task": VIS26_TASK, "after": "gen029", "cell_type": "markdown",
                               "sha256": "de16204f1568190f269ca4a9fa37dc82ee22c787ad90ea5fd3a33f468316a264",
                               "metadata": {"id": "vis26-14-close-arms", "slideshow": {"slide_type": "slide", "only": True}}},
        ("14", "vis26-14-interactive"): {"task": VIS26_TASK, "after": "gen030", "cell_type": "markdown",
                               "sha256": "8a76c3163847b80d783f398ee556edb93f33b3936aed3869b4f16e7c9f6698d3",
                               "metadata": {"id": "vis26-14-interactive", "slideshow": {"slide_type": "slide", "only": True}}},
        ("14", "vis26-14-ab-vs-bandit"): {"task": VIS26_TASK, "after": "gen032", "cell_type": "markdown",
                               "sha256": "dc515b2ad23589ff96dcc782691fddad324004ba1b3802eec3ab89e294f21b03",
                               "metadata": {"id": "vis26-14-ab-vs-bandit", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("14", "vis26-14-ab-results"): {"task": VIS26_TASK, "after": "gen034", "cell_type": "markdown",
                               "sha256": "e207561d76f0a73eca2f85107387cf25b99bf6f5d998483eaf3990bc072f3cac",
                               "metadata": {"id": "vis26-14-ab-results", "slideshow": {"slide_type": "slide", "only": True}}},
        ("14", "vis26-14-adaptive"): {"task": VIS26_TASK, "after": "gen036", "cell_type": "markdown",
                               "sha256": "57784f146838d81588f8aa4f5ac08e02d8f4dd75d7f5d87a6af50e9c3ee8ac9b",
                               "metadata": {"id": "vis26-14-adaptive", "slideshow": {"slide_type": "slide", "only": True}}},
        ("14", "vis26-14-conclusion"): {"task": VIS26_TASK, "after": "gen037", "cell_type": "markdown",
                               "sha256": "73a3fd6c3d539b10bf7071d7841c9c036e958b82a5f363a77242f88b98a6678b",
                               "metadata": {"id": "vis26-14-conclusion", "slideshow": {"slide_type": "slide", "only": True}}},
        ("15", "vis26-15-why"): {"task": VIS26_TASK, "after": "gen003", "cell_type": "markdown",
                               "sha256": "a7252ccfcbfa009b44f53fd431b53e64c6302184bfbcebae671b2ee08ffc5b54",
                               "metadata": {"id": "vis26-15-why", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("15", "vis26-15-model"): {"task": VIS26_TASK, "after": "gen005", "cell_type": "markdown",
                               "sha256": "82de5e5634492736cf8e395c3b86e0a65a3dc76ed8e38943611bad21710c507d",
                               "metadata": {"id": "vis26-15-model", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("15", "vis26-15-noise"): {"task": VIS26_TASK, "after": "gen008", "cell_type": "markdown",
                               "sha256": "f42899ef2a18dc5af59a65d743f0b6d339458693a887130e3e2f68587ba9539f",
                               "metadata": {"id": "vis26-15-noise", "slideshow": {"slide_type": "slide", "only": True}}},
        ("15", "vis26-15-mixing"): {"task": VIS26_TASK, "after": "gen009", "cell_type": "markdown",
                               "sha256": "8ad4f86514da86124d6beb7202579c0fd142f821e5d9908a09d8b599c0008731",
                               "metadata": {"id": "vis26-15-mixing", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("15", "vis26-15-unbiased"): {"task": VIS26_TASK, "after": "gen016", "cell_type": "markdown",
                               "sha256": "5ec8a8f68f4eab82a3b75601d6da4c2f4ec7ebca33f5cbe728fcda4bfa889e20",
                               "metadata": {"id": "vis26-15-unbiased", "slideshow": {"slide_type": "slide", "only": True}}},
        ("15", "vis26-15-decision"): {"task": VIS26_TASK, "after": "gen017", "cell_type": "markdown",
                               "sha256": "6c66879d0d6e6bad61f44baff131c7b2413041559750a1827d0f4bddce089e4b",
                               "metadata": {"id": "vis26-15-decision", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("15", "vis26-15-unit"): {"task": VIS26_TASK, "after": "gen022", "cell_type": "markdown",
                               "sha256": "13c0a64e3666e66ebffa5c931e08351c6a2d3ae138234c06ae931a6710c08438",
                               "metadata": {"id": "vis26-15-unit", "slideshow": {"slide_type": "slide", "only": True}}},
        ("15", "vis26-15-power"): {"task": VIS26_TASK, "after": "gen023", "cell_type": "markdown",
                               "sha256": "a0e1496a5dd34b1f6eca0512b463f2ca36083caadd7cf6176df8fb8af132264f",
                               "metadata": {"id": "vis26-15-power", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("15", "vis26-15-gain"): {"task": VIS26_TASK, "after": "gen032", "cell_type": "markdown",
                               "sha256": "727243ce753f3eb45325261cc3abbe48696b3270b65b755d2a1591a4780e4edb",
                               "metadata": {"id": "vis26-15-gain", "slideshow": {"slide_type": "slide", "only": True}}},
        ("15", "vis26-15-checks"): {"task": VIS26_TASK, "after": "gen033", "cell_type": "markdown",
                               "sha256": "eaf5ec740f114efe6518b9e63d4d1e4c952fb62b847a0e2a9ab2f1be37def999",
                               "metadata": {"id": "vis26-15-checks", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("15", "vis26-15-broken-coin"): {"task": VIS26_TASK, "after": "gen038", "cell_type": "markdown",
                               "sha256": "fb83174650e81559c272090b68da362f31d9a79f2eb19a4bfbe70c22e2a95b72",
                               "metadata": {"id": "vis26-15-broken-coin", "slideshow": {"slide_type": "slide", "only": True}}},
        ("15", "vis26-15-limits"): {"task": VIS26_TASK, "after": "gen039", "cell_type": "markdown",
                               "sha256": "af7fe46daddca63c3f34b137676cc3cd188556842e8c90321b7277563a7e6b7d",
                               "metadata": {"id": "vis26-15-limits", "slideshow": {"slide_type": "slide", "only": True}}},
        ("15", "vis26-15-list-effects"): {"task": VIS26_TASK, "after": "gen044", "cell_type": "markdown",
                               "sha256": "fa05dcd3774c4207d319e62f7485c6e82f3aac2aa61841f9f9d97497ec972885",
                               "metadata": {"id": "vis26-15-list-effects", "slideshow": {"slide_type": "slide", "only": True}}},
        ("15", "vis26-15-blindspot"): {"task": VIS26_TASK, "after": "gen047", "cell_type": "markdown",
                               "sha256": "062f000297292b1b79ff25a0cd1d2757fc6c7d791dec89e0d858d2dec763fa0c",
                               "metadata": {"id": "vis26-15-blindspot", "slideshow": {"slide_type": "slide", "only": True}}},
        ("15", "vis26-15-methods"): {"task": VIS26_TASK, "after": "gen049", "cell_type": "markdown",
                               "sha256": "517b055ea723c2aa4f0ae943fc3c1e31718277a830465ad0a944c212f600b156",
                               "metadata": {"id": "vis26-15-methods", "slideshow": {"slide_type": "slide", "only": True}}},
        ("15", "vis26-15-counterfactual"): {"task": VIS26_TASK, "after": "gen051", "cell_type": "markdown",
                               "sha256": "cb787a1221cfcbe39bb4e5f5dd74e0dc4bbbafe2ac4e9f87aa6356f71bd15380",
                               "metadata": {"id": "vis26-15-counterfactual", "slideshow": {"slide_type": "slide", "only": True}}},
        ("15", "vis26-15-checklist"): {"task": VIS26_TASK, "after": "gen052", "cell_type": "markdown",
                               "sha256": "f6c3784ac1991d7b2650417a0d5f857ea7f2f943b16d8914e9393969bd620bba",
                               "metadata": {"id": "vis26-15-checklist", "slideshow": {"slide_type": "slide", "only": True}}},
        ("08", "vis26-08-intro"): {"task": VIS26_TASK, "after": "5ddP80s32Xom", "cell_type": "markdown",
                               "sha256": "122b33e91d469a008414ae5025542446076818bcb1377e5894d1da0bb3e695de",
                               "metadata": {"id": "vis26-08-intro", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("08", "vis26-08-refresh"): {"task": VIS26_TASK, "after": "CAmrEq2b2Xoo", "cell_type": "markdown",
                               "sha256": "f41534c18c7eefe647532537cf5aba4cd6a4ea7c91db28e18279110286472086",
                               "metadata": {"id": "vis26-08-refresh", "slideshow": {"slide_type": "slide", "only": True}}},
        ("08", "vis26-08-motivation"): {"task": VIS26_TASK, "after": "97XFBSPs2Xoo", "cell_type": "markdown",
                               "sha256": "24368e7aaffcf1c9af7103ec272c2bcd2c5d3be9c985db8fe248c8bcb6635d4d",
                               "metadata": {"id": "vis26-08-motivation", "slideshow": {"slide_type": "slide", "only": True}}},
        ("08", "vis26-08-formal"): {"task": VIS26_TASK, "after": "dPJBcq5U2Xop", "cell_type": "markdown",
                               "sha256": "ddaec2f7b7d6c97ae45e308cc1ada0af3e6c2d9e83054e09ac7fa96b127706d7",
                               "metadata": {"id": "vis26-08-formal", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("08", "vis26-08-graph"): {"task": VIS26_TASK, "after": "XbPC6dmR2Xoq", "cell_type": "markdown",
                               "sha256": "773e78557b81805933428bd24cb2357d26be83883a67a27864f06ffbc6477a37",
                               "metadata": {"id": "vis26-08-graph", "slideshow": {"slide_type": "slide", "only": True}}},
        ("08", "vis26-08-algorithm"): {"task": VIS26_TASK, "after": "S7WqjGAE2Xos", "cell_type": "markdown",
                               "sha256": "8e6666bdabfa13d944dbfbdae92b9a875ea3d0ff15a3b49f67098402bbcc3653",
                               "metadata": {"id": "vis26-08-algorithm", "slideshow": {"slide_type": "slide", "only": True}}},
        ("08", "vis26-08-closed"): {"task": VIS26_TASK, "after": "tKUciD6E2Xot", "cell_type": "markdown",
                               "sha256": "b71027dab9eb8f838f9275d44196dc8f898e95782ad98957d7ca4b6c756da111",
                               "metadata": {"id": "vis26-08-closed", "slideshow": {"slide_type": "slide", "only": True}}},
        ("08", "vis26-08-examples"): {"task": VIS26_TASK, "after": "a-jWfhuE2Xou", "cell_type": "markdown",
                               "sha256": "5655d9afca0d7d5aa3d258316dfc70bfe2b02aec8361b6ec227c9966c1add6ee",
                               "metadata": {"id": "vis26-08-examples", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("08", "vis26-08-bonferroni"): {"task": VIS26_TASK, "after": "mTAP7D9G2Xou", "cell_type": "markdown",
                               "sha256": "d80a7057170dcc78b24031762c25fc200408aaa86a9301d94f87f6eff8785e01",
                               "metadata": {"id": "vis26-08-bonferroni", "slideshow": {"slide_type": "slide", "only": True}}},
        ("08", "vis26-08-holm"): {"task": VIS26_TASK, "after": "yc1rlXOt2Xou", "cell_type": "markdown",
                               "sha256": "b34a0462fcc9c766da28bad5b146e9cc1910ea12a6484d74741b36e344582142",
                               "metadata": {"id": "vis26-08-holm", "slideshow": {"slide_type": "slide", "only": True}}},
        ("08", "vis26-08-fixed"): {"task": VIS26_TASK, "after": "gen057", "cell_type": "markdown",
                               "sha256": "e9ee17ff3c328eddee01b498f7336a0ba224e2342ec051bd4909841f106821ab",
                               "metadata": {"id": "vis26-08-fixed", "slideshow": {"slide_type": "slide", "only": True}}},
        ("08", "vis26-08-gate"): {"task": VIS26_TASK, "after": "4Np9iJ5B2Xov", "cell_type": "markdown",
                               "sha256": "8c454338d8901eeb7b3454b48104d7868ec7abc09508dbd3562d621cb697d8ae",
                               "metadata": {"id": "vis26-08-gate", "slideshow": {"slide_type": "slide", "only": True}}},
        ("08", "vis26-08-gate-eps"): {"task": VIS26_TASK, "after": "vis26-08-gate", "cell_type": "markdown",
                               "sha256": "d0e315f0a4f0e49f9e787c680407d6156c4219a92da62b1376d5e91d96c35ba5",
                               "metadata": {"id": "vis26-08-gate-eps", "slideshow": {"slide_type": "slide", "only": True}}},
        ("08", "vis26-08-sim"): {"task": VIS26_TASK, "after": "gen118", "cell_type": "markdown",
                               "sha256": "06b6604e5663da825a5a117759b72cdbf12ccbc8bb415ac6e55ea433a9be49dd",
                               "metadata": {"id": "vis26-08-sim", "slideshow": {"slide_type": "slide", "only": True}}},
        ("08", "vis26-08-ab-results"): {"task": VIS26_TASK, "after": "vis26-08-sim", "cell_type": "markdown",
                               "sha256": "435eeb014b0030e0960929c4df36ad48a03d3ec0d3c27cadbeafb6af8938a8bf",
                               "metadata": {"id": "vis26-08-ab-results", "slideshow": {"slide_type": "slide", "only": True}}},
        ("08", "vis26-08-practice"): {"task": VIS26_TASK, "after": "zS-fWkCx2Xox", "cell_type": "markdown",
                               "sha256": "945971b0d5510cc6a41fff763355d05ff0427f15d5f9292b17ddbb517894b86b",
                               "metadata": {"id": "vis26-08-practice", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("08", "vis26-08-when"): {"task": VIS26_TASK, "after": "XcSsViLW2Xox", "cell_type": "markdown",
                               "sha256": "83a7cd1ec88ca86d781d02d4f94a1b3b70cff73d2184a6af6c0373b9795d223f",
                               "metadata": {"id": "vis26-08-when", "slideshow": {"slide_type": "slide", "only": True}}},
        ("08", "vis26-08-pitfalls"): {"task": VIS26_TASK, "after": "HipaWKKV2Xox", "cell_type": "markdown",
                               "sha256": "7f36537b61a1e54c017bbe88eddb173766bdc70d5f3ce9c8da01b781d7b75240",
                               "metadata": {"id": "vis26-08-pitfalls", "slideshow": {"slide_type": "slide", "only": True}}},
        ("08", "vis26-08-conclusion"): {"task": VIS26_TASK, "after": "vis26-08-pitfalls", "cell_type": "markdown",
                               "sha256": "d4fde882f2c24028d08d7e601062f0955106ad693236743c9db03f73889ba19a",
                               "metadata": {"id": "vis26-08-conclusion", "slideshow": {"slide_type": "slide", "only": True}}},
        ("08", "vis26-08-appendix-a"): {"task": VIS26_TASK, "after": "F5ldzXtc2Xov", "cell_type": "markdown",
                               "sha256": "eb8ac13ceed233802c87801b0e1e734cfc299cf926640247e8a4b7e40f0e5fa7",
                               "metadata": {"id": "vis26-08-appendix-a", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("08", "vis26-08-kfwer"): {"task": VIS26_TASK, "after": "5ef2qdIH2Xow", "cell_type": "markdown",
                               "sha256": "d7ace02cc92c68a44e8a494f64e66f245ed73c45ebcd7f17fdf0430a2d7132a5",
                               "metadata": {"id": "vis26-08-kfwer", "slideshow": {"slide_type": "slide", "only": True}}},
        ("08", "vis26-08-fdp"): {"task": VIS26_TASK, "after": "OtZp3rKpxzGZ", "cell_type": "markdown",
                               "sha256": "83522ae9098b1d29b8aefb992dea3b3d2bc4918bcb0795557db5a8c8790c5149",
                               "metadata": {"id": "vis26-08-fdp", "slideshow": {"slide_type": "slide", "only": True}}},
        ("08", "vis26-08-appendix-b"): {"task": VIS26_TASK, "after": "Ani7xOFMyaTs", "cell_type": "markdown",
                               "sha256": "60444e0cf7ab3cc3bb85f34508beb4b6e21a9e8257fa683aa47f12e9bb9e2aaf",
                               "metadata": {"id": "vis26-08-appendix-b", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("08", "vis26-08-entangled"): {"task": VIS26_TASK, "after": "VtAADwj5ybMQ", "cell_type": "markdown",
                               "sha256": "77ff0ca98237b6945d827d64763b628a3c51e37b7988e7dd0a720928859026cc",
                               "metadata": {"id": "vis26-08-entangled", "slideshow": {"slide_type": "slide", "only": True}}},
        ("08", "vis26-08-groupseq"): {"task": VIS26_TASK, "after": "MdO_nWN3ygMC", "cell_type": "markdown",
                               "sha256": "86c0a8aaf677714dbfc6d060c7ff55511021a89a92d616c41b6c785b21c0de49",
                               "metadata": {"id": "vis26-08-groupseq", "slideshow": {"slide_type": "slide", "only": True}}},
        ("08", "vis26-08-parametric"): {"task": VIS26_TASK, "after": "4grJqBiFykvD", "cell_type": "markdown",
                               "sha256": "4115cff17fab14b933fb052e6e5a1914e930dd81b0293ce369a5281d9435840d",
                               "metadata": {"id": "vis26-08-parametric", "slideshow": {"slide_type": "slide", "only": True}}},
        ("08", "vis26-08-appendix-c"): {"task": VIS26_TASK, "after": "yB7LYHH92Xow", "cell_type": "markdown",
                               "sha256": "624d24492d12cd6161ea28720b093d9480eed9153dff0b6dd4f81e58bbdf2ee0",
                               "metadata": {"id": "vis26-08-appendix-c", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("08", "vis26-08-pd"): {"task": VIS26_TASK, "after": "V4UG9NoQxnYm", "cell_type": "markdown",
                               "sha256": "d794c8638f35dc5b99469e9b3f56a51cc2d1502fe998369cb4d8aa5220ea8b15",
                               "metadata": {"id": "vis26-08-pd", "slideshow": {"slide_type": "slide", "only": True}}},
        ("08", "vis26-08-relax"): {"task": VIS26_TASK, "after": "3d6WQOavxqqs", "cell_type": "markdown",
                               "sha256": "4101979b499c8b24c75f871c713d9c5673c4acc3bea95c6dd8d59fed17ecc128",
                               "metadata": {"id": "vis26-08-relax", "slideshow": {"slide_type": "slide", "only": True}}},
        ("08", "vis26-08-atmosphere"): {"task": VIS26_TASK, "after": "icmt8VtqxpB-", "cell_type": "markdown",
                               "sha256": "b58ef65c3b0c2d665abcac94fd79892b6c2e55a70b6be11d12ee75f5250e07cf",
                               "metadata": {"id": "vis26-08-atmosphere", "slideshow": {"slide_type": "slide", "only": True}}},
        ("11", "vis26-11-sutva"): {"task": VIS26_TASK, "after": "iMy4uI1mwdXQ", "cell_type": "markdown",
                               "sha256": "ed9977bc86d89af6f5552d176a1477a6dce8813d6e9b10105f8bd8eec2a43adf",
                               "metadata": {"id": "vis26-11-sutva", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("11", "vis26-11-bias"): {"task": VIS26_TASK, "after": "vis26-11-sutva", "cell_type": "markdown",
                               "sha256": "04b244d7c05e90eadc50ea4287be027a0ca127b1b3c2830862e785cf1169b8f0",
                               "metadata": {"id": "vis26-11-bias", "slideshow": {"slide_type": "slide", "only": True}}},
        ("11", "vis26-11-concept"): {"task": VIS26_TASK, "after": "9gug1LlDjK_J", "cell_type": "markdown",
                               "sha256": "b22002586a545f05f553e5247d4e1da42077bddfcf65a73b45bbc8f886f169f5",
                               "metadata": {"id": "vis26-11-concept", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("11", "vis26-11-network"): {"task": VIS26_TASK, "after": "vis26-11-concept", "cell_type": "markdown",
                               "sha256": "a4f02c4266ee14173a1492fb89aa86ab55413f68962275a1436be8805d62ebc4",
                               "metadata": {"id": "vis26-11-network", "slideshow": {"slide_type": "slide", "only": True}}},
        ("11", "vis26-11-window"): {"task": VIS26_TASK, "after": "BD614HN3IOzV", "cell_type": "markdown",
                               "sha256": "a6dec3830b066f8e8ece8e585ad163148c9ebdfe48752ee10b2a24c2dac3c9ff",
                               "metadata": {"id": "vis26-11-window", "slideshow": {"slide_type": "slide", "only": True}}},
        ("11", "vis26-11-potential"): {"task": VIS26_TASK, "after": "WhPAE8k9V1jK", "cell_type": "markdown",
                               "sha256": "213518b97beedf1a12a8efb2629e832a6be667418f1ce7df372315a14f2a59d1",
                               "metadata": {"id": "vis26-11-potential", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("11", "vis26-11-ht"): {"task": VIS26_TASK, "after": "vis26-11-potential", "cell_type": "markdown",
                               "sha256": "acae8fb6fe9bb584e53910131ea17498da97f106d356b9ee4f757ad1004bc3ac",
                               "metadata": {"id": "vis26-11-ht", "slideshow": {"slide_type": "slide", "only": True}}},
        ("11", "vis26-11-power"): {"task": VIS26_TASK, "after": "vis26-11-ht", "cell_type": "markdown",
                               "sha256": "be8710401be662e0778598251c470a4f656ff99408f6230764df26ab482dbda9",
                               "metadata": {"id": "vis26-11-power", "slideshow": {"slide_type": "slide", "only": True}}},
        ("11", "vis26-11-ci"): {"task": VIS26_TASK, "after": "vis26-11-power", "cell_type": "markdown",
                               "sha256": "784f0f4ecb75385b06bc108ca76f03282496070acb04784eb739b92a62162c18",
                               "metadata": {"id": "vis26-11-ci", "slideshow": {"slide_type": "slide", "only": True}}},
        ("11", "vis26-11-practice"): {"task": VIS26_TASK, "after": "vis26-11-ci", "cell_type": "markdown",
                               "sha256": "802e35abb7c5a254001658742c0adf201a0390b1ced6b5542632fa431560eacc",
                               "metadata": {"id": "vis26-11-practice", "slideshow": {"slide_type": "slide", "only": True}}},
        ("11", "vis26-11-sim"): {"task": VIS26_TASK, "after": "E0Dndu9SBZV4", "cell_type": "markdown",
                               "sha256": "e7fd2ee1ab74bf01053c3cb9888f477b3506ac919631a69ee63284f1306589e4",
                               "metadata": {"id": "vis26-11-sim", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("11", "vis26-11-window-study"): {"task": VIS26_TASK, "after": "vis26-11-sim", "cell_type": "markdown",
                               "sha256": "705d8adfa7659dfc3b9f1f74b7b9c5690ea7af5b4a94d9e76df7991a2d75be39",
                               "metadata": {"id": "vis26-11-window-study", "slideshow": {"slide_type": "slide", "only": True}}},
        ("11", "vis26-11-aa"): {"task": VIS26_TASK, "after": "vis26-11-window-study", "cell_type": "markdown",
                               "sha256": "dd92417d0ec3ebcb92dd9af5e235ae6fa1d8ef57be540a3df268bfa12aeaddc8",
                               "metadata": {"id": "vis26-11-aa", "slideshow": {"slide_type": "slide", "only": True}}},
        ("11", "vis26-11-optimal"): {"task": VIS26_TASK, "after": "vis26-11-aa", "cell_type": "markdown",
                               "sha256": "3bac9caa6b945223c2baf441489bb699ea44e54ed8e5ea691a12c0b09300b3b9",
                               "metadata": {"id": "vis26-11-optimal", "slideshow": {"slide_type": "slide", "only": True}}},
        ("11", "vis26-11-conclusion"): {"task": VIS26_TASK, "after": "vis26-11-optimal", "cell_type": "markdown",
                               "sha256": "9c91d39e9b76922899b236c9f390eebc0867db3ddaac3fcf0f8126730eb7779f",
                               "metadata": {"id": "vis26-11-conclusion", "slideshow": {"slide_type": "slide", "only": True}}},
        ("17", "vis26-17-platform"): {"task": VIS26_TASK, "after": "cell-005", "cell_type": "markdown",
                               "sha256": "b155b09d6ae8e439e531eb276b620fda9b9aaa303aa877bc6dff2f691d9a6955",
                               "metadata": {"id": "vis26-17-platform", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("17", "vis26-17-platform-parts"): {"task": VIS26_TASK, "after": "vis26-17-platform", "cell_type": "markdown",
                               "sha256": "2428b8e2253f90306f7bceee80fd648ce3d9e83ee4d080b8d5368a462ebd9880",
                               "metadata": {"id": "vis26-17-platform-parts", "slideshow": {"slide_type": "slide", "only": True}}},
        ("17", "vis26-17-hash"): {"task": VIS26_TASK, "after": "cell-008", "cell_type": "markdown",
                               "sha256": "c12506578aedf7cec611026cdabf3de9aa83a50aaa0ce7a00c7dac96c5b77948",
                               "metadata": {"id": "vis26-17-hash", "slideshow": {"slide_type": "slide", "only": True}}},
        ("17", "vis26-17-salt"): {"task": VIS26_TASK, "after": "vis26-17-hash", "cell_type": "markdown",
                               "sha256": "864402cc9576ab6093e3477136363db0f917c5340869e1ff8fe83d2a356c22c6",
                               "metadata": {"id": "vis26-17-salt", "slideshow": {"slide_type": "slide", "only": True}}},
        ("17", "vis26-17-hash-quality"): {"task": VIS26_TASK, "after": "cell-020", "cell_type": "markdown",
                               "sha256": "652581191760f911892a0967d854b8bdfaee5b5348283e6f2f423d4f46ab8c53",
                               "metadata": {"id": "vis26-17-hash-quality", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("17", "vis26-17-hash-aa"): {"task": VIS26_TASK, "after": "vis26-17-hash-quality", "cell_type": "markdown",
                               "sha256": "a76a18f418684de3097aac6e53a8742bf253fe302969a12a6dfecd2a83a99af7",
                               "metadata": {"id": "vis26-17-hash-aa", "slideshow": {"slide_type": "slide", "only": True}}},
        ("17", "vis26-17-power-cost"): {"task": VIS26_TASK, "after": "cell-025", "cell_type": "markdown",
                               "sha256": "830bfca029a9c4bfdbe035bbfbfc70df31af2ec8d23809e82c3c873ec31234d7",
                               "metadata": {"id": "vis26-17-power-cost", "slideshow": {"slide_type": "slide", "only": True}}},
        ("17", "vis26-17-residual"): {"task": VIS26_TASK, "after": "vis26-17-power-cost", "cell_type": "markdown",
                               "sha256": "839786b1e68c10817b621050996afa86360e092b7dc8d5e1e37c1289e5674185",
                               "metadata": {"id": "vis26-17-residual", "slideshow": {"slide_type": "slide", "only": True}}},
        ("17", "vis26-17-matrix"): {"task": VIS26_TASK, "after": "cell-031", "cell_type": "markdown",
                               "sha256": "210e1a7f72f37dd0ee7b5ddfcb2a11ae311715c9bfb95fb83966112088550794",
                               "metadata": {"id": "vis26-17-matrix", "slideshow": {"slide_type": "slide", "only": True}}},
        ("17", "vis26-17-orthogonality"): {"task": VIS26_TASK, "after": "vis26-17-matrix", "cell_type": "markdown",
                               "sha256": "465eddbf13d182a3d5742bae27e1fa0a9045908b86ca7f4ed111213794d03605",
                               "metadata": {"id": "vis26-17-orthogonality", "slideshow": {"slide_type": "slide", "only": True}}},
        ("17", "vis26-17-additivity"): {"task": VIS26_TASK, "after": "vis26-17-orthogonality", "cell_type": "markdown",
                               "sha256": "2ce44a052f187360320cb444795802ef7954fd469178a5e636ccc37070e527ff",
                               "metadata": {"id": "vis26-17-additivity", "slideshow": {"slide_type": "slide", "only": True}}},
        ("17", "vis26-17-additivity-power"): {"task": VIS26_TASK, "after": "vis26-17-additivity", "cell_type": "markdown",
                               "sha256": "66c2d1f5f669106efefb1f16f79824b1bed6d5b1e88bd7b7dad5b382c2f5ad6f",
                               "metadata": {"id": "vis26-17-additivity-power", "slideshow": {"slide_type": "slide", "only": True}}},
        ("17", "vis26-17-pairs"): {"task": VIS26_TASK, "after": "vis26-17-additivity-power", "cell_type": "markdown",
                               "sha256": "9025bcf936cac54a1578021e1b555973955124f8be5d90a9a861156e4ca16da3",
                               "metadata": {"id": "vis26-17-pairs", "slideshow": {"slide_type": "slide", "only": True}}},
        ("17", "vis26-17-pairs-reality"): {"task": VIS26_TASK, "after": "vis26-17-pairs", "cell_type": "markdown",
                               "sha256": "c05e2de5a7d0ac35dfb0d88cc2630b57e8884305ed2b94d3a337723b0d604495",
                               "metadata": {"id": "vis26-17-pairs-reality", "slideshow": {"slide_type": "slide", "only": True}}},
        ("17", "vis26-17-decision"): {"task": VIS26_TASK, "after": "vis26-17-pairs-reality", "cell_type": "markdown",
                               "sha256": "45cb91be12452810c8f3c3de51a5eabf9463f2991f1ad8e1897d7797f0dcd0c1",
                               "metadata": {"id": "vis26-17-decision", "slideshow": {"slide_type": "slide", "only": True}}},
        ("17", "vis26-17-isolate"): {"task": VIS26_TASK, "after": "vis26-17-decision", "cell_type": "markdown",
                               "sha256": "8aa1834c5c1bc6b8624ea2a463a177b057c5e34707a21d88bf74a3c2d3dc2d24",
                               "metadata": {"id": "vis26-17-isolate", "slideshow": {"slide_type": "slide", "only": True}}},
        ("17", "vis26-17-srm-signal"): {"task": VIS26_TASK, "after": "cell-055", "cell_type": "markdown",
                               "sha256": "469aaf7f1befb55895cf8b2f76f495813aac24511344f161854dbdbd2d4dac91",
                               "metadata": {"id": "vis26-17-srm-signal", "slideshow": {"slide_type": "slide", "only": True}}},
        ("17", "vis26-17-culture"): {"task": VIS26_TASK, "after": "cell-059", "cell_type": "markdown",
                               "sha256": "5004c451033cda848a1407996e0ce7256dcda2456d5fb82c8bc9c98b22962419",
                               "metadata": {"id": "vis26-17-culture", "slideshow": {"slide_type": "slide", "only": True}}},
        ("17", "vis26-17-cases"): {"task": VIS26_TASK, "after": "cell-060", "cell_type": "markdown",
                               "sha256": "8361487cb68872b30c1cad2e5a4eb037568057f76f85d4bb761d735ae41b28f5",
                               "metadata": {"id": "vis26-17-cases", "slideshow": {"slide_type": "slide", "only": True}}},
        ("17", "vis26-17-conclusion"): {"task": VIS26_TASK, "after": "cell-061", "cell_type": "markdown",
                               "sha256": "1febf7ce0543134d17c664ac585729acff0af08bc8110d705cfcf5feadda787a",
                               "metadata": {"id": "vis26-17-conclusion", "slideshow": {"slide_type": "slide", "only": True}}},
        ("17", "vis26-17-checklist"): {"task": VIS26_TASK, "after": "vis26-17-conclusion", "cell_type": "markdown",
                               "sha256": "d016b99427792f805e3f46b43e09b7fe58045904319e4cd7fbd95bdfb04c530f",
                               "metadata": {"id": "vis26-17-checklist", "slideshow": {"slide_type": "slide", "only": True}}},
        ("17", "vis26-17-review"): {"task": VIS26_TASK, "after": "cell-062", "cell_type": "markdown",
                               "sha256": "f15e409536e9884d5748cc72b7eb677d0a7fc7d7cf2463bbcfb9d5bc3f4d80a3",
                               "metadata": {"id": "vis26-17-review", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("17", "vis26-17-review-doc"): {"task": VIS26_TASK, "after": "vis26-17-review", "cell_type": "markdown",
                               "sha256": "ab49f07add54407ba8c70ca252179e7ace26c6dd9f9e78241cd7fe6dc1467af2",
                               "metadata": {"id": "vis26-17-review-doc", "slideshow": {"slide_type": "slide", "only": True}}},
        ("17", "vis26-17-review-errors-1"): {"task": VIS26_TASK, "after": "vis26-17-review-doc", "cell_type": "markdown",
                               "sha256": "a40d890a4e121b0d91147de57db653df4dad44964957e99aa9b6995d2b5d8d61",
                               "metadata": {"id": "vis26-17-review-errors-1", "slideshow": {"slide_type": "slide", "only": True}}},
        ("17", "vis26-17-review-errors-2"): {"task": VIS26_TASK, "after": "vis26-17-review-errors-1", "cell_type": "markdown",
                               "sha256": "efdee80ac72aa6a0c9cf1edc6cc8cf203b2f761709c434713cc6b6cc77fe597d",
                               "metadata": {"id": "vis26-17-review-errors-2", "slideshow": {"slide_type": "slide", "only": True}}},
        ("17", "vis26-17-review-summary"): {"task": VIS26_TASK, "after": "vis26-17-review-errors-2", "cell_type": "markdown",
                               "sha256": "dbe00c99b189699ee5c0e72ba31346500698cca8235f8cb45c45b9fd855094d9",
                               "metadata": {"id": "vis26-17-review-summary", "slideshow": {"slide_type": "slide", "only": True}}},
        ("17", "vis26-17-roles"): {"task": VIS26_TASK, "after": "b17-process", "cell_type": "markdown",
                               "sha256": "08136cec513d3486f8be34845efe0102dcc056469f11ad450d65ab9b4425cdc4",
                               "metadata": {"id": "vis26-17-roles", "slideshow": {"slide_type": "slide", "only": True}}},
        ("17", "vis26-17-small"): {"task": VIS26_TASK, "after": "vis26-17-roles", "cell_type": "markdown",
                               "sha256": "c55ed3d13f2e05752f07094d1996fd49be025de8e599739f2121beb4ca44d5a5",
                               "metadata": {"id": "vis26-17-small", "slideshow": {"slide_type": "slide", "only": True}}},
        ("17", "vis26-17-task"): {"task": VIS26_TASK, "after": "vis26-17-small", "cell_type": "markdown",
                               "sha256": "c512482fc3f0e60ce5eb84fd5b861b1e93a4a74b92cd50f603d13eee07e1f022",
                               "metadata": {"id": "vis26-17-task", "slideshow": {"slide_type": "slide", "only": True}}},
        ("17", "vis26-17-after"): {"task": VIS26_TASK, "after": "b17b-intro", "cell_type": "markdown",
                               "sha256": "aaa62b4567ed9dfd0926944b30db5f2fceffae24f8d94f76c274d42d416b2396",
                               "metadata": {"id": "vis26-17-after", "slideshow": {"slide_type": "fragment", "only": True}}},
        ("17", "vis26-17-srm-runbook"): {"task": VIS26_TASK, "after": "vis26-17-after", "cell_type": "markdown",
                               "sha256": "91f3a9456ab5bdf9ffd2e3b2ee1f8ffd85108b2fe0afbe4819bb64c56ed16c21",
                               "metadata": {"id": "vis26-17-srm-runbook", "slideshow": {"slide_type": "slide", "only": True}}},
        ("17", "vis26-17-gray"): {"task": VIS26_TASK, "after": "vis26-17-srm-runbook", "cell_type": "markdown",
                               "sha256": "51c07b97dc97e3d79b8fcba97f06c37f9d148c70fa563e66bf3ec6ceb2367928",
                               "metadata": {"id": "vis26-17-gray", "slideshow": {"slide_type": "slide", "only": True}}},
    },
}


def _pinned_vis26_cell_rec(key: str, i: int, cid) -> dict | None:
    """Запись marks слоя VIS-26 для ячейки позиции i занятия key или None (крюк _notebook_errors).
    Возвращает {"has_mark": True, "slideshow": slide|fragment}."""
    for rid in ((cid,) if cid else ()) + (f"#{i}", f"c{i}"):
        mark = PINNED_EDITS_VIS26['marks'].get((key, rid))
        if mark is not None and mark.get('task') == VIS26_TASK:
            sw = mark.get('slideshow')
            return {'has_mark': True, 'slideshow': sw.get('slide_type') if isinstance(sw, dict) else None}
    return None


def _pinned_vis26_new_cells(key: str) -> dict:
    """{id новой ячейки: запись} занятия key (запись с якорем after)."""
    return {cid: rec for (k, cid), rec in PINNED_EDITS_VIS26['new'].items()
            if k == key and rec.get('task') == VIS26_TASK}


def _vis26_expected_meta(b: dict, rec: dict | None) -> dict:
    """Ожидаемый metadata существующей ячейки после VIS-26: metadata базы + аддитивный slideshow метки."""
    bm = dict((b.get('metadata') or {}))
    if rec is not None and 'has_mark' in rec:
        if rec.get('slideshow') is not None:
            bm['slideshow'] = {'slide_type': rec['slideshow']}
        else:
            bm.pop('slideshow', None)
    return bm


def _vis26_source_ok(key: str, rid: str, b: dict, h: dict, levels: bool = True) -> bool:
    """source существующей ячейки VIS-26: каким был до VIS-26 — база, зарегистрированное состояние старших слоёв
    либо состояние, которое ENV-09 и так разрешала (code: добавленные строки `seed=SEED`; markdown: только числа;
    ENV-40: уровень заголовка — только при допуске levels)."""
    if _src(h) == _src(b):
        return True
    if _vis09f_source_ok(key, rid, b, h):
        return True
    if key in ADR_CORE:
        # VIS-26 (пакет 3): ядро 03 — только байт-равный source или зарегистрированные старшие состояния;
        # без числовых, seed- и level-допусков (строгость ADR_CORE).
        return False
    if levels and (key, rid) in HEADING_EDITS and _releveled(b, h):
        return True
    if b.get("cell_type") == h.get("cell_type") == "code":
        return not _code_source_errors(b, h, False, True)
    if b.get("cell_type") == h.get("cell_type") == "markdown":
        return NUM.sub("#", _src(b)) == NUM.sub("#", _src(h))
    return False


def _vis26_state_errors(label: str, key: str, rid: str, b: dict, h: dict, rec: dict,
                        levels: bool = True, shared_cell: bool = False) -> list[str]:
    """Правило состояния записанной существующей ячейки VIS-26 (пустой список = норма): metadata = база +
    зарегистрированный slideshow; source не меняется относительно состояния до VIS-26; прочее равно базе.
    Сообщения — те же, что у общего пути ENV-09 (детекторы старших слоёв не ослаблены)."""
    errs: list[str] = []
    if (h.get('metadata') or {}) != _vis26_expected_meta(b, rec):
        errs.append(f'{label}: metadata изменён')
    if not shared_cell and not _vis26_source_ok(key, rid, b, h, levels) \
            and _sha256(_src(h).encode('utf-8')) != _vis21_cell_sha(key, rid):
        # VIS-21: source-ячейка 01 Gf7CoFW24qyR — ровно sha записи guard-исключения VIS21_GUARD (чернила аннотаций)
        if b.get('cell_type') == h.get('cell_type') == 'code':
            code_errs = _code_source_errors(b, h, False, key not in ADR_CORE)
            errs += [f'{label}: {e}' for e in code_errs] or [f'{label}: source изменён']
        elif key in ADR_CORE:
            errs.append(f'{label}: source изменён (ядро ADR_CORE, без допусков)')
        else:
            errs.append(f'{label}: source изменён вне чисел')
    if b.get('cell_type') != h.get('cell_type'):
        errs.append(f'{label}: cell_type изменён')
    if _cell_id(b) != _cell_id(h):
        errs.append(f'{label}: id изменён')
    errs += [f'{label}: {k} изменён' for k in sorted(set(b) | set(h))
             if k not in ('outputs', 'source', 'id', 'cell_type', 'metadata') and b.get(k) != h.get(k)]
    if b.get('cell_type') != 'code' and b.get('outputs') != h.get('outputs'):
        errs.append(f'{label}: outputs изменён')
    return errs


def _pinned_vis26_new_cell_errors(tag: str, key: str, h_nb: dict, new: dict) -> list[str]:
    """Записанные новые ячейки VIS-26 (25 markdown + 3 code): ровно одна, сразу после якоря; cell_type/metadata
    по записи; без top-level id; markdown — ключи {cell_type, metadata, source}; code — плюс outputs/execution_count;
    source — ровно sha256 записи."""
    errs: list[str] = []
    ids = [_cell_id(c) for c in h_nb['cells']]
    for cid, rec in sorted(new.items()):
        if cid not in ids:
            continue   # нетронутая копия базы проходит критерий 1; пропажу ловит _pinned_vis26_layer_errors
        hits = [c for c in h_nb['cells'] if _cell_id(c) == cid]
        if len(hits) != 1:
            errs.append(f'{tag}: запись {cid}: новая ячейка встречается {len(hits)} раз(а)')
            continue
        h = hits[0]
        if not _at_anchor_skip_vis30(ids, cid, rec['after']):
            errs.append(f'{tag}: запись {cid}: новая ячейка стоит не после {rec["after"]}')
        for k, want in (('cell_type', rec.get('cell_type')), ('metadata', rec['metadata'])):
            if h.get(k) != want:
                errs.append(f'{tag}: запись {cid}: {k} не совпадает с зарегистрированным {VIS26_TASK}')
        if 'id' in h:
            errs.append(f'{tag}: запись {cid}: top-level id у новой ячейки')
        if rec.get('cell_type') == 'markdown':
            if set(h) != {'cell_type', 'metadata', 'source'}:
                errs.append(f'{tag}: запись {cid}: ключи новой markdown-ячейки {sorted(set(h))}')
        else:
            if set(h) != {'cell_type', 'execution_count', 'metadata', 'outputs', 'source'}:
                errs.append(f'{tag}: запись {cid}: ключи новой code-ячейки {sorted(set(h))}')
            if not isinstance(h.get('execution_count'), int):
                errs.append(f'{tag}: запись {cid}: execution_count новой code-ячейки не целый')
            if not isinstance(h.get('outputs'), list) or not h.get('outputs'):
                errs.append(f'{tag}: запись {cid}: у новой code-ячейки нет outputs')
        if _sha256(_src(h).encode('utf-8')) != rec['sha256']:
            errs.append(f'{tag}: запись {cid}: source не совпадает с зарегистрированным {VIS26_TASK} (sha256)')
    return errs


def _pinned_vis26_layer_errors(base: str, head: Path = REPO, late_nb: dict | None = None) -> list[str]:
    """Защита записи PINNED_EDITS_VIS26 (пакет 1 — лекция 01; пакет 2 — лекция 16; пакет 3 — лекция 03; пакет 4 —
    лекция 04; пакет 5 — лекция 05; пакет 6 — лекция 06) на дереве head (пустой список = норма):
    (1) одна задача VIS-26, занятия VIS26_KEYS ['01', '16', '03', '04', '05', '06'], cells пусты, 95 меток (24 у 01: 15 slide +
    9 fragment; 21 у 03: 15 slide + 6 fragment; 13 у 04: все slide; 19 у 05: 17 slide + 2 fragment; 18 у 06: все slide),
    123 новых (120 markdown + 3 code: 28 у 01, 2 md-слайда у 16, 25 md-слайдов у 03, 22 md-тезиса у 04, 21 md-тезис у 05,
    25 md-тезисов у 06);
    marks только у ключей из VIS26_KEYS
    ({'01', '03', '04', '05', '06'}), new == ключи; из ADR_CORE в слое только '03' (только метки и новые md, cells пусты),
    16 вне CORE_KEYS — допуск CORE_KEYS | {'16'} (04, 05 и 06 входят в CORE_KEYS, но не в ADR_CORE);
    (2) счётчики старших слоёв прежние (включая VIS-25 24/21/22), все новые id в INSERTED_CELL_IDS;
    (3) каждая метка жива и совпадает с записью; новые ячейки — после якорей, с зарегистрированными
    cell_type/metadata/sha256; пропавшая запись — «мертва». late_nb: одиночный ноутбук (для 01, как в пакете 1)
    или словарь {key: ноутбук} (например, {'16': nb}, {'03': nb}, {'04': nb}, {'05': nb}, {'06': nb})."""
    recs = [*PINNED_EDITS_VIS26['marks'].values(), *PINNED_EDITS_VIS26['new'].values()]
    if ({r.get('task') for r in recs} != {VIS26_TASK}
            or VIS26_KEYS != ['01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17']
            or PINNED_EDITS_VIS26['cells'] != {}
            or {k for k, _ in PINNED_EDITS_VIS26['marks']} != {'01', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17'}
            or {k for k, _ in PINNED_EDITS_VIS26['new']} != set(VIS26_KEYS)
            or len(PINNED_EDITS_VIS26['marks']) != 182 or len(PINNED_EDITS_VIS26['new']) != 296
            or not set(VIS26_KEYS) <= set(CORE_KEYS) | {'16', '09', '10', '11', '12', '13', '14', '15', '17'}
            or set(VIS26_KEYS) & set(ADR_CORE) != {'03', '07', '12', '15'}
            or any(k == '03' for k in PINNED_EDITS_VIS26['cells'])):
        return [f'VIS-26: запись обязана называть одну задачу {VIS26_TASK}, занятия {VIS26_KEYS}, 182 метки и 296 новых ячеек']
    if (len(PINNED_EDITS_VIS07) != 8 or len(PINNED_EDITS_VIS09C) != 39
            or len(PINNED_EDITS_VIS09F['cells']) != 19 or len(PINNED_EDITS_VIS09F['new']) != 2
            or len(PINNED_EDITS_VIS08A['cells']) != 46 or len(PINNED_EDITS_VIS08A['deleted']) != 4
            or len(PINNED_EDITS_VIS08A['files']) != 18
            or len(PINNED_EDITS_VIS20['cells']) != 14 or len(PINNED_EDITS_VIS20['new']) != 9
            or len(PINNED_EDITS_VIS22['cells']) != 12 or len(PINNED_EDITS_VIS17) != 1
            or PINNED_EDITS_VIS25['cells'] != {} or len(PINNED_EDITS_VIS25['marks']) != 16
            or len(PINNED_EDITS_VIS25['new']) != 22):
        return ['VIS-26: счётчики старших слоёв (VIS07 8, VIS09C 39, VIS09F 19+2, VIS08A 46+4+18, VIS20 14+9, '
                'VIS22 12, VIS17 1, VIS25 0+16+22, VIS30 24+24+23) обязаны остаться прежними']
    errs: list[str] = []
    missing_ins = sorted(cid for _, cid in PINNED_EDITS_VIS26['new'] if cid not in INSERTED_CELL_IDS)
    if missing_ins:
        errs.append(f'VIS-26: новые id вне INSERTED_CELL_IDS: {missing_ins}')
    for key in VIS26_KEYS:
        rel = _env42b_rel(base, key)
        h_nb = None
        if late_nb is not None:
            if isinstance(late_nb, dict) and 'cells' in late_nb:
                if key == '01':
                    h_nb = late_nb
            elif isinstance(late_nb, dict) and key in late_nb:
                h_nb = late_nb[key]
        if h_nb is None:
            h_nb = _head_nb(head, rel) if Path(head) == Path(REPO) else _load(_lec_nb(Path(head), base, key))
        for (k, rid), rec in sorted(PINNED_EDITS_VIS26['marks'].items()):
            if k != key:
                continue
            h = _pinned_cell(h_nb, rid, key)
            if h is None:
                errs.append(f'{key}: запись {rid} ({VIS26_TASK}): ячейки на дереве нет')
                continue
            sw = (h.get('metadata') or {}).get('slideshow')
            if sw != rec.get('slideshow'):
                errs.append(f'{key}: запись {rid} ({VIS26_TASK}): slideshow {sw!r} != {rec.get("slideshow")!r}')
        ids = [_cell_id(c) for c in h_nb['cells']]
        for cid, rec in sorted(_pinned_vis26_new_cells(key).items()):
            if cid not in ids:
                errs.append(f'{key}: запись {cid} ({VIS26_TASK}) мертва: ячейки на дереве нет')
                continue
            hits = [c for c in h_nb['cells'] if _cell_id(c) == cid]
            if len(hits) != 1:
                errs.append(f'{key}: запись {cid}: новая ячейка встречается {len(hits)} раз(а)')
                continue
            h = hits[0]
            if not _at_anchor(ids, cid, rec['after']):
                errs.append(f'{key}: запись {cid}: новая ячейка стоит не после {rec["after"]}')
            for k2, want in (('cell_type', rec['cell_type']), ('metadata', rec['metadata'])):
                if h.get(k2) != want:
                    errs.append(f'{key}: запись {cid} ({VIS26_TASK}): {k2} не совпадает с зарегистрированным')
            if _sha256(_src(h).encode('utf-8')) != rec['sha256']:
                errs.append(f'{key}: запись {cid} ({VIS26_TASK}): source не совпадает с зарегистрированным (sha256)')
    return errs


def _pinned_vis30_cell_rec(key: str, i: int, cid) -> dict | None:
    """Запись слоя VIS-30 (cells и/или marks) для ячейки позиции i занятия key или None (крюк _notebook_errors).
    Возвращает {"sha256"?, "has_mark"?, "slideshow"?}."""
    for rid in ((cid,) if cid else ()) + (f"#{i}", f"c{i}"):
        cell = PINNED_EDITS_VIS30["cells"].get((key, rid))
        mark = PINNED_EDITS_VIS30["marks"].get((key, rid))
        out = {}
        if cell is not None and cell.get("task") == VIS30_TASK:
            out['sha256'] = cell['sha256']
        if mark is not None and mark.get('task') == VIS30_TASK:
            out['has_mark'] = True
            out['slideshow'] = mark.get('slideshow')
        if out:
            return out
    return None


def _pinned_vis30_new_cells(key: str) -> dict:
    """{id клона-тезиса VIS-30: запись} занятия key."""
    return {cid: rec for (k, cid), rec in PINNED_EDITS_VIS30['new'].items()
            if k == key and rec.get('task') == VIS30_TASK}


def _vis30_expected_meta(b: dict, key: str | None = None, rid: str | None = None) -> dict:
    """Ожидаемый metadata оригинала после VIS-30: metadata базы без `slideshow` (метка снята, клон несёт тезис) +
    аддитивный metadata.id слоя VIS-09f для ячеек, у которых id на базе не было (c102, c110)."""
    bm = dict(b.get('metadata') or {})
    bm.pop('slideshow', None)
    if key is not None and rid is not None:
        cands = [rid]
        if rid.startswith('#') and rid[1:].isdigit():
            cands.append('c' + rid[1:])
        if rid.startswith('c') and rid[1:].isdigit():
            cands.append('#' + rid[1:])
        for rr in cands:
            f = PINNED_EDITS_VIS09F['cells'].get((key, rr))
            if f is not None and f.get('task') == VIS09F_TASK and f.get('id'):
                bm['id'] = f['id']
                break
    return bm


def _vis30_state_errors(label: str, key: str, rid: str, b: dict, h: dict, rec: dict) -> list[str]:
    """Правило состояния записанной ячейки VIS-30 (пустой список = норма): source равен базовому sha записи,
    metadata = база без slideshow (+ id VIS-09f, где его не было на базе), прочие ключи/тип/id равны базе."""
    errs: list[str] = []
    exp_meta = _vis30_expected_meta(b, key, rid)
    if (h.get('metadata') or {}) != exp_meta:
        errs.append(f'{label}: metadata не совпадает с зарегистрированным {VIS30_TASK}')
    if _sha256(_src(h).encode('utf-8')) != rec['sha256']:
        errs.append(f'{label}: source не совпадает с зарегистрированным {VIS30_TASK} (sha256)')
    if b.get('cell_type') != h.get('cell_type'):
        errs.append(f'{label}: тип изменён')
    if _cell_id(b) != _cell_id(h) and not (_cell_id(b) is None and exp_meta.get('id') == _cell_id(h)):
        errs.append(f'{label}: id изменён')
    errs += [f'{label}: {k} изменён' for k in sorted(set(b) | set(h))
             if k not in ('outputs', 'source', 'id', 'cell_type', 'metadata') and b.get(k) != h.get(k)]
    if b.get('cell_type') != 'code' and b.get('outputs') != h.get('outputs'):
        errs.append(f'{label}: outputs изменён')
    return errs


def _vis30_anchor_ok(h_nb: dict, key: str, clone_id: str, after: str) -> bool:
    """Клон VIS-30 стоит ровно после своего оригинала: after — id ячейки или «#0» (позиционный ключ первого оригинала)."""
    ids = [_cell_id(c) for c in h_nb['cells']]
    if ids.count(clone_id) != 1:
        return False
    pos = {id(c): k for k, c in enumerate(h_nb['cells'])}
    if after.startswith('#'):
        cells = _base_pos_cells(h_nb, key)
        idx = int(after[1:])
        anchor = cells[idx] if idx < len(cells) else None
    else:
        anchor = _by_cid(h_nb).get(after)
    clone = _by_cid(h_nb).get(clone_id)
    return (anchor is not None and clone is not None
            and pos.get(id(clone)) == pos.get(id(anchor), -2) + 1)


def _pinned_vis30_new_cell_errors(tag: str, key: str, h_nb: dict, new: dict) -> list[str]:
    """Записанные клоны-тезисы VIS-30: ровно одна markdown-ячейка сразу после своего оригинала; ключи
    {cell_type, metadata, source}; metadata и sha256 source — по записи."""
    errs: list[str] = []
    ids = [_cell_id(c) for c in h_nb['cells']]
    for cid, rec in sorted(new.items()):
        if cid not in ids:
            continue   # пропажу ловит _pinned_vis30_layer_errors
        hits = [c for c in h_nb['cells'] if _cell_id(c) == cid]
        if len(hits) != 1:
            errs.append(f'{tag}: запись {cid}: клон встречается {len(hits)} раз(а)')
            continue
        h = hits[0]
        if not _vis30_anchor_ok(h_nb, key, cid, rec['after']):
            errs.append(f'{tag}: запись {cid}: клон стоит не после {rec["after"]}')
        for k, want in (('cell_type', rec.get('cell_type')), ('metadata', rec['metadata'])):
            if h.get(k) != want:
                errs.append(f'{tag}: запись {cid}: {k} не совпадает с зарегистрированным {VIS30_TASK}')
        if 'id' in h:
            errs.append(f'{tag}: запись {cid}: top-level id у клона')
        if set(h) != {'cell_type', 'metadata', 'source'}:
            errs.append(f'{tag}: запись {cid}: ключи клона {sorted(set(h))}')
        if _sha256(_src(h).encode('utf-8')) != rec['sha256']:
            errs.append(f'{tag}: запись {cid}: source не совпадает с зарегистрированным {VIS30_TASK} (sha256)')
    return errs


def _pinned_vis30_layer_errors(base: str, head: Path = REPO, late_nb: dict | None = None) -> list[str]:
    """Защита записи PINNED_EDITS_VIS30 (slides-only слой 02, specs/VIS-30.md §7.1) на дереве head (пустой список =
    норма): (1) одна задача VIS-30, занятие 02, 24 восстановленных оригинала (cells), 24 снятых метки (marks: slideshow
    None), 23 клона-тезиса (new); (2) счётчики старших слоёв прежние (VIS25 0/16/22, VIS26 0/191/303), все id клонов в
    INSERTED_CELL_IDS; (3) оригиналы: source = зарегистрированный базовый sha, metadata = база без slideshow, slideshow
    отсутствует; клоны: ровно после своих оригиналов, metadata/sha по записи; пропавший клон — «мертва»."""
    recs = [*PINNED_EDITS_VIS30['cells'].values(), *PINNED_EDITS_VIS30['marks'].values(),
            *PINNED_EDITS_VIS30['new'].values()]
    if ({r.get('task') for r in recs} != {VIS30_TASK}
            or VIS30_KEYS != ['02']
            or {k for k, _ in PINNED_EDITS_VIS30['cells']} != set(VIS30_KEYS)
            or {k for k, _ in PINNED_EDITS_VIS30['marks']} != set(VIS30_KEYS)
            or {k for k, _ in PINNED_EDITS_VIS30['new']} != set(VIS30_KEYS)
            or len(PINNED_EDITS_VIS30['cells']) != 24 or len(PINNED_EDITS_VIS30['marks']) != 24
            or len(PINNED_EDITS_VIS30['new']) != 23
            or set(PINNED_EDITS_VIS30['cells']) != set(PINNED_EDITS_VIS30['marks'])
            or not set(VIS30_KEYS) <= set(CORE_KEYS) or set(VIS30_KEYS) & set(ADR_CORE)):
        return ['VIS-30: запись обязана называть одну задачу VIS-30, занятие 02, 24 оригинала, 24 метки и 23 клона']
    if (len(PINNED_EDITS_VIS07) != 8 or len(PINNED_EDITS_VIS09C) != 39
            or len(PINNED_EDITS_VIS09F['cells']) != 19 or len(PINNED_EDITS_VIS09F['new']) != 2
            or len(PINNED_EDITS_VIS08A['cells']) != 46 or len(PINNED_EDITS_VIS08A['deleted']) != 4
            or len(PINNED_EDITS_VIS08A['files']) != 18
            or len(PINNED_EDITS_VIS20['cells']) != 14 or len(PINNED_EDITS_VIS20['new']) != 9
            or len(PINNED_EDITS_VIS22['cells']) != 12 or len(PINNED_EDITS_VIS17) != 1
            or PINNED_EDITS_VIS25['cells'] != {} or len(PINNED_EDITS_VIS25['marks']) != 16
            or len(PINNED_EDITS_VIS25['new']) != 22
            or PINNED_EDITS_VIS26['cells'] != {} or len(PINNED_EDITS_VIS26['marks']) != 191
            or len(PINNED_EDITS_VIS26['new']) != 303):
        return ['VIS-30: счётчики старших слоёв (VIS25 0+16+22, VIS26 0+180+271) обязаны остаться прежними']
    errs: list[str] = []
    missing_ins = sorted(cid for _, cid in PINNED_EDITS_VIS30['new'] if cid not in INSERTED_CELL_IDS)
    if missing_ins:
        errs.append(f'VIS-30: новые id вне INSERTED_CELL_IDS: {missing_ins}')
    key = '02'
    rel = _env42b_rel(base, key)
    b_nb = _base_nb(base, rel)
    if late_nb is not None:
        h_nb = late_nb
        if isinstance(h_nb, dict) and 'cells' not in h_nb and '02' in h_nb:
            h_nb = h_nb['02']
    else:
        h_nb = _head_nb(head, rel) if Path(head) == Path(REPO) else _load(_lec_nb(Path(head), base, key))
    h_proj = _base_pos_cells(h_nb, key)
    b_proj = _base_pos_cells(b_nb, key)
    pos_of = {id(c): k for k, c in enumerate(h_proj) if c is not None}
    for (_, rid), rec in sorted(PINNED_EDITS_VIS30['cells'].items()):
        h = _pinned_cell(h_nb, rid, key)
        b = _pinned_cell(b_nb, rid, key)
        if h is not None and b is None:
            # у c102/c110 на базе AI-04 не было metadata.id — берём базовую ячейку той же базы-позиции
            k = pos_of.get(id(h))
            if k is not None and k < len(b_proj):
                b = b_proj[k]
        if h is None:
            errs.append(f'{key}: запись {rid} ({VIS30_TASK}): ячейки на дереве нет')
            continue
        if b is None:
            # ячейка добавлена слоями VIS-09f/VIS-20 после базы AI-04 (uXne4pn7mQgA-2/-3,
            # vis20-02-formalization-plan, vis20-02-metrics-plan): в базе AI-04 её нет. Состояние VIS-30:
            # source = sha записи, metadata ровно {id}, markdown без outputs/лишних ключей.
            if _sha256(_src(h).encode('utf-8')) != rec['sha256']:
                errs.append(f'{key}: запись {rid} ({VIS30_TASK}): source не совпадает с зарегистрированным (sha256)')
            if (h.get('metadata') or {}) != {'id': rid} or h.get('cell_type') != 'markdown' \
                    or set(h) != {'cell_type', 'metadata', 'source'}:
                errs.append(f'{key}: запись {rid} ({VIS30_TASK}): состояние ячейки вне базы AI-04 не совпадает')
            continue
        errs += _vis30_state_errors(f'{key}: ячейка {rid}', key, rid, b, h, rec)
    for (_, rid), rec in sorted(PINNED_EDITS_VIS30['marks'].items()):
        h = _pinned_cell(h_nb, rid, key)
        if h is None:
            errs.append(f'{key}: запись {rid} ({VIS30_TASK}): ячейки на дереве нет')
            continue
        sw = (h.get('metadata') or {}).get('slideshow')
        if sw != rec.get('slideshow'):
            errs.append(f'{key}: запись {rid} ({VIS30_TASK}): slideshow {sw!r} != {rec.get("slideshow")!r}')
    ids = [_cell_id(c) for c in h_nb['cells']]
    for cid, rec in sorted(_pinned_vis30_new_cells(key).items()):
        if cid not in ids:
            errs.append(f'{key}: запись {cid} ({VIS30_TASK}) мертва: клона на дереве нет')
            continue
        hits = [c for c in h_nb['cells'] if _cell_id(c) == cid]
        if len(hits) != 1:
            errs.append(f'{key}: запись {cid}: клон встречается {len(hits)} раз(а)')
            continue
        h = hits[0]
        if not _vis30_anchor_ok(h_nb, key, cid, rec['after']):
            errs.append(f'{key}: запись {cid}: клон стоит не после {rec["after"]}')
        for k, want in (('cell_type', rec['cell_type']), ('metadata', rec['metadata'])):
            if h.get(k) != want:
                errs.append(f'{key}: запись {cid} ({VIS30_TASK}): {k} не совпадает с зарегистрированным')
        if _sha256(_src(h).encode('utf-8')) != rec['sha256']:
            errs.append(f'{key}: запись {cid} ({VIS30_TASK}): source не совпадает с зарегистрированным (sha256)')
    return errs


def _vis30_overlap(key: str, rid: str, h_nb: dict | None = None) -> bool:
    """Ячейка перекрыта записью VIS-30 (оригинал 02 восстановлен к базе, slideshow снят): старшие слои уступают
    VIS-30. rid — id ячейки или позиционный ключ «#i» (позиция базы; для него нужен h_nb)."""
    if key != '02':
        return False
    if (key, rid) in PINNED_EDITS_VIS30['cells']:
        return True
    if rid.startswith('#') and h_nb is not None:
        idx = int(rid[1:])
        proj = _base_pos_cells(h_nb, key)
        if 0 <= idx < len(proj) and proj[idx] is not None:
            cid = _cell_id(proj[idx])
            if cid is not None and (key, cid) in PINNED_EDITS_VIS30['cells']:
                return True
    return False


# VIS-30 (specs/VIS-30.md §4.1.1/§7.1): slides-only слой — 24 оригинала 02 восстановлены к базе 65f83cd
# (source = база, slideshow снят → None), 23 клона-тезиса (`vis30-02-t-*`, markdown, only: true) стоят сразу после
# своих оригиналов; для `--d4eWgNUL7o` клона нет (её тезис не в колоде). Слой имеет приоритет над VIS-25/VIS-26 для
# этих 24+23 ячеек; VIS-25 (0 cells / 16 marks / 22 new с only), VIS-26 (0/95/123 с only) записи перекрытых ячеек
# не содержат. Счётчики: 24/24/23; новые id в INSERTED_CELL_IDS.
VIS30_TASK = "VIS-30"
VIS30_KEYS = ["02"]
PINNED_EDITS_VIS30 = {"cells": {("02", "#0"): {"task": "VIS-30", "sha256": "de86173ce4dc8002d5f8e7e51a394ce22001f7e2d8e586e6a17218ae56b2090f"},
           ("02", "pCN3YAobmTzY"): {"task": "VIS-30", "sha256": "25779b86cdf7b5aec6329ffc7c1f99994d2be0210cebbd5d4d945a9f4ccda004"},
           ("02", "uXne4pn7mQgA-2"): {"task": "VIS-30", "sha256": "cb5d28f84287cfe2d14361fd13cfab3701e5bbe4a5122a56cc4a97938fce5941"},
           ("02", "uXne4pn7mQgA-3"): {"task": "VIS-30", "sha256": "7478debbe8fd0f4918f45d23aeb144ba83a5207c3a7ec42a01a141ac7dd68f89"},
           ("02", "rSIMbd32tDQs"): {"task": "VIS-30", "sha256": "dba481f9b44cf6b2df9a5c9532a74e9579bac65034a50df8ac18ba29da6ef726"},
           ("02", "TuElxZDcuxFN"): {"task": "VIS-30", "sha256": "30e2ac2f8d92e2d548d6cf1f0002c9074fb8eb80805d9881be18fb56db32c1e4"},
           ("02", "R-nEelZILGkU"): {"task": "VIS-30", "sha256": "3baff1252f5f92acd5ea2f16514bf80ba8677ef676034acf0c4164c8da220c24"},
           ("02", "Yu17ZIC7SgiU"): {"task": "VIS-30", "sha256": "d6d9726b13199ed24ed31df31c780786f79ac464808c608045855148a4a4c0f8"},
           ("02", "mrFtwesiSkdM"): {"task": "VIS-30", "sha256": "e5379149ae43748682170f8c9db908e4405bb02ff5f259e04f1c668ca3937c19"},
           ("02", "yrhf9Bwpp1ul"): {"task": "VIS-30", "sha256": "f442eb9ab4672016086886e8a74ec4dee9b0ec3d54d64b7acd80da6cec060882"},
           ("02", "vis20-02-formalization-plan"): {"task": "VIS-30", "sha256": "0ffa8dcdde1f2e815b496b546a8c305821e75d42bf97d75faf089e8482dbf094"},
           ("02", "C7EexPnndybG"): {"task": "VIS-30", "sha256": "0be36ba5c5830c434492f4755e70f5b1ca44e1473ecf5f6ab5d658ea623e4d37"},
           ("02", "vis20-02-metrics-plan"): {"task": "VIS-30", "sha256": "df7a86a0a7f8aee349271b4b017b65be66445a3fe6e744dcbc7e012dfc86af71"},
           ("02", "q6VH4dXpdLVi"): {"task": "VIS-30", "sha256": "83f866e4eac2dff90cb414488d278535eec42ebc1f5456323e6858216c859b20"},
           ("02", "uTzY45NLdXCm"): {"task": "VIS-30", "sha256": "6ab403e9f0fa87f523d091445dd68ef6488664f4fa8c703bf5210e74583e817a"},
           ("02", "H3bKpU2gdh2H"): {"task": "VIS-30", "sha256": "23a62bc6bc37fa735680ffa9c41537a3bfedc85c93e75ed1a811ed6eb7ad3907"},
           ("02", "ZM2mdk8vdkwn"): {"task": "VIS-30", "sha256": "8f5f31967cecc86aa61c51150984d72093f48d4c612474d5c4bcad4fd23566bf"},
           ("02", "--d4eWgNUL7o"): {"task": "VIS-30", "sha256": "17f0ae78040c78b9c015dd5aaa7b550458fd4b452bcdb55a8b5c14cf838122f0"},
           ("02", "UgEBVPWRdk0F"): {"task": "VIS-30", "sha256": "6cb6625065ead9553307858dbb675a408f3121979f71f99e46b3257c160de4c8"},
           ("02", "4qCsn_nmdoaq"): {"task": "VIS-30", "sha256": "8490920bb2c11046e6e5138d1f4d9b37f36dddbeab811ca75bcbf2febba409ea"},
           ("02", "mSGKrYOpd3Qx"): {"task": "VIS-30", "sha256": "f0ce9d4312002da8080556b827c3a3e6cf86d89618d45c1e6fc51d65ccdce4dd"},
           ("02", "0TbNDT6sd4LV"): {"task": "VIS-30", "sha256": "8cb8cdcb04fac8897905df7f7a34d3f7ea2eb5b4b12df632bfed115b716e7ceb"},
           ("02", "c102"): {"task": "VIS-30", "sha256": "d5cca2e90019674463d0cce63da4a35c036a2bda413ede843695df16f26fee73"},
           ("02", "c110"): {"task": "VIS-30", "sha256": "44c425431098350e41abb155fc630a78922e1b217746a37d6c41172684099a7e"}},
 "marks": {("02", "#0"): {"task": "VIS-30", "slideshow": None},
           ("02", "pCN3YAobmTzY"): {"task": "VIS-30", "slideshow": None},
           ("02", "uXne4pn7mQgA-2"): {"task": "VIS-30", "slideshow": None},
           ("02", "uXne4pn7mQgA-3"): {"task": "VIS-30", "slideshow": None},
           ("02", "rSIMbd32tDQs"): {"task": "VIS-30", "slideshow": None},
           ("02", "TuElxZDcuxFN"): {"task": "VIS-30", "slideshow": None},
           ("02", "R-nEelZILGkU"): {"task": "VIS-30", "slideshow": None},
           ("02", "Yu17ZIC7SgiU"): {"task": "VIS-30", "slideshow": None},
           ("02", "mrFtwesiSkdM"): {"task": "VIS-30", "slideshow": None},
           ("02", "yrhf9Bwpp1ul"): {"task": "VIS-30", "slideshow": None},
           ("02", "vis20-02-formalization-plan"): {"task": "VIS-30", "slideshow": None},
           ("02", "C7EexPnndybG"): {"task": "VIS-30", "slideshow": None},
           ("02", "vis20-02-metrics-plan"): {"task": "VIS-30", "slideshow": None},
           ("02", "q6VH4dXpdLVi"): {"task": "VIS-30", "slideshow": None},
           ("02", "uTzY45NLdXCm"): {"task": "VIS-30", "slideshow": None},
           ("02", "H3bKpU2gdh2H"): {"task": "VIS-30", "slideshow": None},
           ("02", "ZM2mdk8vdkwn"): {"task": "VIS-30", "slideshow": None},
           ("02", "--d4eWgNUL7o"): {"task": "VIS-30", "slideshow": None},
           ("02", "UgEBVPWRdk0F"): {"task": "VIS-30", "slideshow": None},
           ("02", "4qCsn_nmdoaq"): {"task": "VIS-30", "slideshow": None},
           ("02", "mSGKrYOpd3Qx"): {"task": "VIS-30", "slideshow": None},
           ("02", "0TbNDT6sd4LV"): {"task": "VIS-30", "slideshow": None},
           ("02", "c102"): {"task": "VIS-30", "slideshow": None},
           ("02", "c110"): {"task": "VIS-30", "slideshow": None}},
 "new": {("02", "vis30-02-t-c0"): {"task": "VIS-30",
                                   "after": "#0",
                                   "cell_type": "markdown",
                                   "sha256": "6cb16f4b611e8074d3de542a680ee2acde1c35d4c4f41513d3968081b292700b",
                                   "metadata": {"id": "vis30-02-t-c0", "slideshow": {"slide_type": "slide", "only": True}}},
         ("02", "vis30-02-t-pCN3YAobmTzY"): {"task": "VIS-30",
                                             "after": "pCN3YAobmTzY",
                                             "cell_type": "markdown",
                                             "sha256": "5e2d2ae74e09c1ad6923b5f53215a3da682cfc666bbb6e90639177ea54493ade",
                                             "metadata": {"id": "vis30-02-t-pCN3YAobmTzY", "slideshow": {"slide_type": "slide", "only": True}}},
         ("02", "vis30-02-t-uXne4pn7mQgA-2"): {"task": "VIS-30",
                                               "after": "uXne4pn7mQgA-2",
                                               "cell_type": "markdown",
                                               "sha256": "b156b071e8582766e1e389b4fefc7680ee40da2dd70bcd0c3449a5a6a382d9ba",
                                               "metadata": {"id": "vis30-02-t-uXne4pn7mQgA-2",
                                                            "slideshow": {"slide_type": "fragment", "only": True}}},
         ("02", "vis30-02-t-uXne4pn7mQgA-3"): {"task": "VIS-30",
                                               "after": "uXne4pn7mQgA-3",
                                               "cell_type": "markdown",
                                               "sha256": "be4e56ea0911aedefbc075198858e6e50dc7dbb1c9fa480d5c02b8319a1e9373",
                                               "metadata": {"id": "vis30-02-t-uXne4pn7mQgA-3",
                                                            "slideshow": {"slide_type": "fragment", "only": True}}},
         ("02", "vis30-02-t-rSIMbd32tDQs"): {"task": "VIS-30",
                                             "after": "rSIMbd32tDQs",
                                             "cell_type": "markdown",
                                             "sha256": "823bad82c1abe9250b85cd260cd2aacdbc5918ee036f492dbceafaa3b0513255",
                                             "metadata": {"id": "vis30-02-t-rSIMbd32tDQs", "slideshow": {"slide_type": "slide", "only": True}}},
         ("02", "vis30-02-t-TuElxZDcuxFN"): {"task": "VIS-30",
                                             "after": "TuElxZDcuxFN",
                                             "cell_type": "markdown",
                                             "sha256": "65cd9fd0477adf20714339425862b5a74b6233a50284dfb3dcbeb0f7cdb7fc69",
                                             "metadata": {"id": "vis30-02-t-TuElxZDcuxFN", "slideshow": {"slide_type": "slide", "only": True}}},
         ("02", "vis30-02-t-R-nEelZILGkU"): {"task": "VIS-30",
                                             "after": "R-nEelZILGkU",
                                             "cell_type": "markdown",
                                             "sha256": "211598f73337f848cfd45b73db1b37faf9ce2f94603da2ae046ef103596fec62",
                                             "metadata": {"id": "vis30-02-t-R-nEelZILGkU", "slideshow": {"slide_type": "slide", "only": True}}},
         ("02", "vis30-02-t-Yu17ZIC7SgiU"): {"task": "VIS-30",
                                             "after": "Yu17ZIC7SgiU",
                                             "cell_type": "markdown",
                                             "sha256": "dc538511202696766ab36f0fcaebfac1cd68c4a0a4ca7007aee245889e70d097",
                                             "metadata": {"id": "vis30-02-t-Yu17ZIC7SgiU", "slideshow": {"slide_type": "slide", "only": True}}},
         ("02", "vis30-02-t-mrFtwesiSkdM"): {"task": "VIS-30",
                                             "after": "mrFtwesiSkdM",
                                             "cell_type": "markdown",
                                             "sha256": "3dad124b543e785ffdc5dcec4a566a68859a4d07f8f803fcfab1becd63bc1f95",
                                             "metadata": {"id": "vis30-02-t-mrFtwesiSkdM", "slideshow": {"slide_type": "slide", "only": True}}},
         ("02", "vis30-02-t-yrhf9Bwpp1ul"): {"task": "VIS-30",
                                             "after": "yrhf9Bwpp1ul",
                                             "cell_type": "markdown",
                                             "sha256": "552d8ea82d51004e4a6a28ca9c88b269107278fd4e19deb156ac30f8afa1c451",
                                             "metadata": {"id": "vis30-02-t-yrhf9Bwpp1ul", "slideshow": {"slide_type": "slide", "only": True}}},
         ("02", "vis30-02-t-vis20-02-formalization-plan"): {"task": "VIS-30",
                                                            "after": "vis20-02-formalization-plan",
                                                            "cell_type": "markdown",
                                                            "sha256": "22fc11b47f2ffcb5eaaaa354a34d01809f6f56d6d46339fb68161b2f8934e558",
                                                            "metadata": {"id": "vis30-02-t-vis20-02-formalization-plan",
                                                                         "slideshow": {"slide_type": "fragment", "only": True}}},
         ("02", "vis30-02-t-C7EexPnndybG"): {"task": "VIS-30",
                                             "after": "C7EexPnndybG",
                                             "cell_type": "markdown",
                                             "sha256": "17d9d4b7e6d5daedad0f034e0ffaa0a7d422eae8614b9dd64ca51e7d3b8e5e22",
                                             "metadata": {"id": "vis30-02-t-C7EexPnndybG", "slideshow": {"slide_type": "slide", "only": True}}},
         ("02", "vis30-02-t-vis20-02-metrics-plan"): {"task": "VIS-30",
                                                      "after": "vis20-02-metrics-plan",
                                                      "cell_type": "markdown",
                                                      "sha256": "5dd0fd429f154ab2d797cc6e4b6fff296ddb7c5eb58d1fd54189370fefdbc7c1",
                                                      "metadata": {"id": "vis30-02-t-vis20-02-metrics-plan",
                                                                   "slideshow": {"slide_type": "fragment", "only": True}}},
         ("02", "vis30-02-t-q6VH4dXpdLVi"): {"task": "VIS-30",
                                             "after": "q6VH4dXpdLVi",
                                             "cell_type": "markdown",
                                             "sha256": "ea8d736db26c2b1a6cd65e53e52a26d9e5aee99ac85330b9b99c9c24ccdbe36e",
                                             "metadata": {"id": "vis30-02-t-q6VH4dXpdLVi", "slideshow": {"slide_type": "slide", "only": True}}},
         ("02", "vis30-02-t-uTzY45NLdXCm"): {"task": "VIS-30",
                                             "after": "uTzY45NLdXCm",
                                             "cell_type": "markdown",
                                             "sha256": "980f1bcf68232e798d7dbbaceff47b37137b9afdc066a991b75a4ab701bb7bab",
                                             "metadata": {"id": "vis30-02-t-uTzY45NLdXCm", "slideshow": {"slide_type": "slide", "only": True}}},
         ("02", "vis30-02-t-H3bKpU2gdh2H"): {"task": "VIS-30",
                                             "after": "H3bKpU2gdh2H",
                                             "cell_type": "markdown",
                                             "sha256": "f64df928211521095b0edc85219b997a77825abb02d504dfa371901d195f92ee",
                                             "metadata": {"id": "vis30-02-t-H3bKpU2gdh2H", "slideshow": {"slide_type": "slide", "only": True}}},
         ("02", "vis30-02-t-ZM2mdk8vdkwn"): {"task": "VIS-30",
                                             "after": "ZM2mdk8vdkwn",
                                             "cell_type": "markdown",
                                             "sha256": "f9afab578872c09519db4de8c41dc5c93571b5e523224c89eef3cd64caa76b32",
                                             "metadata": {"id": "vis30-02-t-ZM2mdk8vdkwn", "slideshow": {"slide_type": "fragment", "only": True}}},
         ("02", "vis30-02-t-UgEBVPWRdk0F"): {"task": "VIS-30",
                                             "after": "UgEBVPWRdk0F",
                                             "cell_type": "markdown",
                                             "sha256": "3cf8da572b15a859c69b4417230bdf50fde52715424ac1343111a899455837cf",
                                             "metadata": {"id": "vis30-02-t-UgEBVPWRdk0F", "slideshow": {"slide_type": "slide", "only": True}}},
         ("02", "vis30-02-t-4qCsn_nmdoaq"): {"task": "VIS-30",
                                             "after": "4qCsn_nmdoaq",
                                             "cell_type": "markdown",
                                             "sha256": "48e5bf0fed2a9847a8248bf52d9b3f61959497aa413dd1cb371c898376a9d0b4",
                                             "metadata": {"id": "vis30-02-t-4qCsn_nmdoaq", "slideshow": {"slide_type": "fragment", "only": True}}},
         ("02", "vis30-02-t-mSGKrYOpd3Qx"): {"task": "VIS-30",
                                             "after": "mSGKrYOpd3Qx",
                                             "cell_type": "markdown",
                                             "sha256": "0229d952df1765b9bf171f11dc020880cf0e5af644da02120706471d863adc81",
                                             "metadata": {"id": "vis30-02-t-mSGKrYOpd3Qx", "slideshow": {"slide_type": "slide", "only": True}}},
         ("02", "vis30-02-t-0TbNDT6sd4LV"): {"task": "VIS-30",
                                             "after": "0TbNDT6sd4LV",
                                             "cell_type": "markdown",
                                             "sha256": "17e824800b06d80bed9d41c59bde7deb49dc02c303479333b9ea99cb7c8a788d",
                                             "metadata": {"id": "vis30-02-t-0TbNDT6sd4LV", "slideshow": {"slide_type": "fragment", "only": True}}},
         ("02", "vis30-02-t-c102"): {"task": "VIS-30",
                                     "after": "c102",
                                     "cell_type": "markdown",
                                     "sha256": "b6ea7ceb69e525d32b6c53852c2cc6c1932e32ac5a481fbdd6626443b7a8ca3f",
                                     "metadata": {"id": "vis30-02-t-c102", "slideshow": {"slide_type": "fragment", "only": True}}},
         ("02", "vis30-02-t-c110"): {"task": "VIS-30",
                                     "after": "c110",
                                     "cell_type": "markdown",
                                     "sha256": "a7a8394289377c66d2fe4647cbd1d381b2a5804dc57a13592cb5270ccccaec25",
                                     "metadata": {"id": "vis30-02-t-c110", "slideshow": {"slide_type": "slide", "only": True}}}}}

INSERTED_CELL_IDS = frozenset({cid for d in PINNED_EDITS_37D.values() for cid, rec in d["cells"].items() if "after" in rec}
                              | {cid for _, cid in PINNED_EDITS_58A_NEW} | {cid for _, cid in PINNED_EDITS_67_NEW}
                              | {cid for _, cid in PINNED_EDITS_P104_NEW}   # P1-04-1: блок «Дельта-метод» л02
                              | {cid for _, cid in PINNED_EDITS_VIS07}
                              | {cid for _, cid in PINNED_EDITS_VIS09F["new"]}
                              | {cid for _, cid in PINNED_EDITS_VIS20["new"]}
                              | {cid for _, cid in PINNED_EDITS_VIS25["new"]}
                              | {cid for _, cid in PINNED_EDITS_VIS26["new"]}
                              | {cid for _, cid in PINNED_EDITS_VIS30["new"]}
                              | set(PINNED_EDITS_L0101["new"])   # L01-01: новые ячейки лекции 01
                              | {"b10d-estimate-res-md-2"})   # новая часть 16-14 (VIS-09f): проекция VIS-99/_base_pos_cells
# VIS-09c: разметка `metadata.slideshow` лекции 02 (specs/VIS-09c.md Т.2/Т.5; ADR 0042 — слой ядра по решению ведущего):
# 39 существующих ячеек получают только аддитивный `metadata.slideshow = {"slide_type": "slide"|"fragment"}` —
# роли ровно по плану Т.2 (20 слайдов, 39 помеченных ячеек); `source`/`outputs`/`cell_type`/`id`/`execution_count`
# и прочие ключи `metadata` — байт-равны базе, новых ячеек нет, `notes`/`skip` не используются. Формат записи:
# (занятие, id ячейки) -> {task, slideshow}; ячейки без id записаны по позиции на базе (`#<индекс>`, как ENV-43:
# `#0`, `#15`, `#18`, `#100`, `#102`, `#110` — это `c0`, `c15`, `c18`, `c101`, `c103`, `c111` из плана Т.2).
# Лекция 16 вне CORE_KEYS (и CALC_KEYS/ADR_CORE) — слой ей не нужен. Защита записи — _pinned_vis09c_layer_errors,
# детекторы — test_vis09c_pinned_layer_guards (здесь) и tests/test_VIS09c.py (VIS-80).
VIS09C_TASK = "VIS-09c"
VIS09C_KEYS = ["02"]
VIS09C_SLIDE_TYPES = ("slide", "subslide", "fragment")
PINNED_EDITS_VIS09C = {
    ("02", "#0"): {"task": VIS09C_TASK, "slideshow": {"slide_type": "slide"}},          # 0 — титул «02. Введение…»
    ("02", "pCN3YAobmTzY"): {"task": VIS09C_TASK, "slideshow": {"slide_type": "slide"}},  # 3 — «Идеальное тестирование»
    ("02", "uXne4pn7mQgA"): {"task": VIS09C_TASK, "slideshow": {"slide_type": "fragment"}},  # 5 — РКИ: тезис
    ("02", "rSIMbd32tDQs"): {"task": VIS09C_TASK, "slideshow": {"slide_type": "slide"}},  # 9 — «Пайплайн тестирования гипотез»
    ("02", "TuElxZDcuxFN"): {"task": VIS09C_TASK, "slideshow": {"slide_type": "slide"}},  # 11 — «Виды тестов»
    ("02", "R-nEelZILGkU"): {"task": VIS09C_TASK, "slideshow": {"slide_type": "slide"}},  # 13 — «Цель тестирования»
    ("02", "#15"): {"task": VIS09C_TASK, "slideshow": {"slide_type": "fragment"}},        # 15 (c15) — ДИ Equivalence/Superiority/NI
    ("02", "Yu17ZIC7SgiU"): {"task": VIS09C_TASK, "slideshow": {"slide_type": "slide"}},  # 16 — «Направленность альтернативной гипотезы»
    ("02", "#18"): {"task": VIS09C_TASK, "slideshow": {"slide_type": "fragment"}},        # 18 (c18) — одно-/двусторонние зоны α
    ("02", "yrhf9Bwpp1ul"): {"task": VIS09C_TASK, "slideshow": {"slide_type": "slide"}},  # 21 — «Формализация A/B тестирования»
    ("02", "C7EexPnndybG"): {"task": VIS09C_TASK, "slideshow": {"slide_type": "slide"}},  # 23 — «Типы метрик»
    ("02", "q6VH4dXpdLVi"): {"task": VIS09C_TASK, "slideshow": {"slide_type": "slide"}},  # 25 — «Матрица ошибок, ошибки 1 и 2 рода»
    ("02", "E2tV7JY0ibGs"): {"task": VIS09C_TASK, "slideshow": {"slide_type": "fragment"}},  # 31 — H₀/H₁ (α/β)
    ("02", "F5iuu1ofk41B"): {"task": VIS09C_TASK, "slideshow": {"slide_type": "fragment"}},  # 32 — вывод α/β/мощность
    ("02", "uTzY45NLdXCm"): {"task": VIS09C_TASK, "slideshow": {"slide_type": "slide"}},  # 35 — «MDE & sample size calculation»
    ("02", "2GdBVwDU2DAP"): {"task": VIS09C_TASK, "slideshow": {"slide_type": "fragment"}},  # 37 — MDE (мощность vs эффект)
    ("02", "v3-02-sample-size"): {"task": VIS09C_TASK, "slideshow": {"slide_type": "fragment"}},  # 42 — вывод 115 520
    ("02", "H3bKpU2gdh2H"): {"task": VIS09C_TASK, "slideshow": {"slide_type": "slide"}},  # 43 — «Статистические критерии»
    ("02", "OzbHpIzQUOvs"): {"task": VIS09C_TASK, "slideshow": {"slide_type": "slide"}},  # 46 — «z-тест»
    ("02", "uDE0R3oOeeMP"): {"task": VIS09C_TASK, "slideshow": {"slide_type": "fragment"}},  # 51 — z-тест (A/A)
    ("02", "v3-02-ztest"): {"task": VIS09C_TASK, "slideshow": {"slide_type": "fragment"}},  # 52 — вывод z-тест
    ("02", "A-r6XjYfUTiB"): {"task": VIS09C_TASK, "slideshow": {"slide_type": "slide"}},  # 53 — «t-тест»
    ("02", "iGIwYXzdEJtL"): {"task": VIS09C_TASK, "slideshow": {"slide_type": "fragment"}},  # 58 — t-тесты
    ("02", "v3-02-ttests"): {"task": VIS09C_TASK, "slideshow": {"slide_type": "fragment"}},  # 59 — вывод t-тесты
    ("02", "--ELfN5-UO55"): {"task": VIS09C_TASK, "slideshow": {"slide_type": "slide"}},  # 61 — «Непараметрические тесты»
    ("02", "JzbqcXGjUnYb"): {"task": VIS09C_TASK, "slideshow": {"slide_type": "slide"}},  # 62 — «χ²-тест»
    ("02", "JNAjYPDtFpqr"): {"task": VIS09C_TASK, "slideshow": {"slide_type": "fragment"}},  # 67 — χ²
    ("02", "v3-02-chi2"): {"task": VIS09C_TASK, "slideshow": {"slide_type": "fragment"}},  # 68 — вывод χ²
    ("02", "ctYfLI8rUO9H"): {"task": VIS09C_TASK, "slideshow": {"slide_type": "slide"}},  # 69 — «Mann–Whitney U test»
    ("02", "wSztvHafQ2z0"): {"task": VIS09C_TASK, "slideshow": {"slide_type": "fragment"}},  # 74 — U-тест
    ("02", "v3-02-mw"): {"task": VIS09C_TASK, "slideshow": {"slide_type": "fragment"}},  # 75 — вывод U-тест
    ("02", "qyv9t7hDUztC"): {"task": VIS09C_TASK, "slideshow": {"slide_type": "slide"}},  # 79 — «Бутстреп»
    ("02", "Cqjv9hNrZXpa"): {"task": VIS09C_TASK, "slideshow": {"slide_type": "fragment"}},  # 81 — бутстреп
    ("02", "v3-02-bootstrap"): {"task": VIS09C_TASK, "slideshow": {"slide_type": "fragment"}},  # 82 — вывод бутстреп
    ("02", "mSGKrYOpd3Qx"): {"task": VIS09C_TASK, "slideshow": {"slide_type": "slide"}},  # 93 — «Основные проблемы тестов»
    ("02", "YDS4seyU6t9u"): {"task": VIS09C_TASK, "slideshow": {"slide_type": "slide"}},  # 95 — «Проблема подглядывания (peeking)»
    ("02", "#100"): {"task": VIS09C_TASK, "slideshow": {"slide_type": "fragment"}},       # 100 (c101) — доля ложных прокрасов
    ("02", "#102"): {"task": VIS09C_TASK, "slideshow": {"slide_type": "fragment"}},       # 102 (c103) — вывод «вчетверо выше»
    ("02", "#110"): {"task": VIS09C_TASK, "slideshow": {"slide_type": "slide"}},          # 110 (c111) — «Итоги»
}


def _pinned_vis09c_rec(key: str, i: int, cid) -> dict | None:
    """Запись PINNED_EDITS_VIS09C для ячейки позиции i занятия key (id, без id — «#<индекс базы>») или None."""
    rec = PINNED_EDITS_VIS09C.get((key, cid if cid else f"#{i}"))
    return rec if rec is not None and rec.get("task") == VIS09C_TASK and isinstance(rec.get("slideshow"), dict) else None


def _metadata_errors(label: str, b: dict, h: dict, slideshow=None, extra_id=None) -> list[str]:
    """Правило `metadata` ячейки критерия 1 (пустой список = норма). Без роли и без id (slideshow=None,
    extra_id=None) — `metadata` равна базе (прежнее правило ENV-09). VIS-09c (slideshow=<роль>): `metadata` либо
    равна базе (нетронутая копия базы проходит критерий 1, как прежде, — мёртвую запись ловит защита слоя), либо равна
    базе с добавленным ровно `{"slideshow": {"slide_type": <роль>}}`. VIS-09f (extra_id=<cN>): то же с аддитивным
    `{"id": <cN>}` (оба ключа одновременно — тоже норма); прочие ключи `metadata` — как на базе. Иное — красное."""
    bm, hm = b.get("metadata"), h.get("metadata")
    if slideshow is None and extra_id is None:
        return [] if bm == hm else [f"{label}: metadata изменён"]
    if bm == hm:
        return []                                  # база/нетронутая ячейка
    if not isinstance(bm, dict) or not isinstance(hm, dict):
        return [f"{label}: metadata изменён"]
    allowed = set(bm)
    if slideshow is not None:
        if "slideshow" in bm:
            return [f"{label}: metadata изменён (slideshow на базе)"]
        allowed.add("slideshow")
    if extra_id is not None:
        if "id" in bm:
            return [f"{label}: metadata изменён (id на базе)"]
        allowed.add("id")
    if set(hm) != allowed:
        return [f"{label}: metadata изменён"]      # посторонний/изменённый ключ metadata — общее сообщение ENV-09
    if slideshow is not None and hm.get("slideshow") != {"slide_type": slideshow}:
        return [f"{label}: metadata изменён (slideshow не совпадает с зарегистрированным {VIS09C_TASK})"]
    if extra_id is not None and hm.get("id") != extra_id:
        return [f"{label}: metadata изменён (id не совпадает с зарегистрированным {VIS09F_TASK})"]
    rest_h = {k: v for k, v in hm.items() if k not in ("slideshow", "id")}
    rest_b = {k: v for k, v in bm.items() if k not in ("slideshow", "id")}
    if rest_h != rest_b:
        return [f"{label}: metadata изменён"]
    return []


def _pinned_vis09c_layer_errors(base: str, head: Path = REPO) -> list[str]:
    """Защита записи PINNED_EDITS_VIS09C (слой л02) на дереве head (пустой список = норма):
    (1) запись называет одну задачу VIS-09c и ровно занятие 02 (в CORE_KEYS и не в ADR_CORE), роли — только
        slide/subslide/fragment;
    (2) каждая записанная ячейка есть на базе и на дереве; на дереве её `metadata` отличается от базы ровно
        аддитивным `slideshow == {"slide_type": <роль>}` (VIS-09f: ещё аддитивный `metadata.id` из записи VIS09F;
        мёртвая запись — отличается как база — красная);
    (3) лишняя разметка: любая ячейка дерева с `metadata.slideshow` вне записи (или с иной ролью) — красная;
        роли, зарегистрированные в VIS09F (ux2SehMCKRT6, ZM2mdk8vdkwn, 0TbNDT6sd4LV), проверяет слой VIS-09f.
    Прочие ключи ячеек и сам ноутбук держит критерий 1 (`_notebook_errors`)."""
    recs = list(PINNED_EDITS_VIS09C.values())
    if ({r.get("task") for r in recs} != {VIS09C_TASK}
            or VIS09C_KEYS != sorted({k for k, _ in PINNED_EDITS_VIS09C})
            or not set(VIS09C_KEYS) <= set(CORE_KEYS) or set(VIS09C_KEYS) & set(ADR_CORE)):
        return [f"VIS-09c: запись обязана называть одну задачу {VIS09C_TASK} и ровно занятие {VIS09C_KEYS}"]
    errs = [f"VIS-09c: роль вне {list(VIS09C_SLIDE_TYPES)}: {rid}={(r.get('slideshow') or {}).get('slide_type')!r}"
            for (_, rid), r in sorted(PINNED_EDITS_VIS09C.items())
            if (r.get("slideshow") or {}).get("slide_type") not in VIS09C_SLIDE_TYPES]
    if errs:
        return errs
    key = VIS09C_KEYS[0]
    rel = _env42b_rel(base, key)
    b_nb = _base_nb(base, rel)
    h_nb = _head_nb(head, rel) if Path(head) == Path(REPO) else _load(_lec_nb(Path(head), base, key))
    for (_, rid), rec in sorted(PINNED_EDITS_VIS09C.items()):
        if (key, rid) in PINNED_EDITS_VIS25["marks"]:
            continue   # VIS-25: роль изменена/снята — валидирует слой VIS-25
        if _vis30_overlap(key, rid, h_nb):
            continue   # VIS-30: оригинал восстановлен, slideshow снят — валидирует слой VIS-30
        role = rec["slideshow"]["slide_type"]
        f_rec = PINNED_EDITS_VIS09F["cells"].get((key, rid))
        extra_id = f_rec.get("id") if f_rec is not None and f_rec.get("task") == VIS09F_TASK else None
        b, h = _pinned_cell(b_nb, rid, key), _pinned_cell(h_nb, rid, key)
        if b is None or h is None:
            errs.append(f"{key}: запись {rid} ({VIS09C_TASK}): ячейка на дереве или на базе не найдена")
            continue
        if (b.get("metadata") or {}) != (h.get("metadata") or {}):
            errs += [f"{key}: запись {rid} ({VIS09C_TASK}): {e}"
                     for e in _metadata_errors(f"запись {rid}", b, h, role, extra_id)]
        else:
            errs.append(f"{key}: запись {rid} ({VIS09C_TASK}) мертва: ячейка на дереве не отличается от базы")
    for i, cell in enumerate(_base_pos_cells(h_nb, key)):   # VIS-08a: удалённые ячейки — None на базовой позиции
        if cell is None or (cell.get("metadata") or {}).get("slideshow") is None:
            continue
        cid = _cell_id(cell)
        rid = cid if cid else f"#{i}"
        sw = (cell.get("metadata") or {}).get("slideshow", {}).get("slide_type")
        if (key, rid) in PINNED_EDITS_VIS25["marks"]:
            continue   # VIS-25: роль/снятие роли перерегистрированы слоем VIS-25
        if (key, rid) in PINNED_EDITS_VIS09C:
            continue
        pos_rec = PINNED_EDITS_VIS09C.get((key, f"#{i}"))
        f_pos = PINNED_EDITS_VIS09F["cells"].get((key, f"#{i}"))
        if pos_rec is not None and f_pos is not None and f_pos.get("task") == VIS09F_TASK \
                and f_pos.get("id") == cid:
            continue   # VIS-09C: позиционная запись #i, VIS-09F добавил metadata.id=cid
        f_rec = PINNED_EDITS_VIS09F["cells"].get((key, rid))
        if f_rec is not None and f_rec.get("task") == VIS09F_TASK and f_rec.get("slideshow") == sw:
            continue   # роль VIS09F валидирует _pinned_vis09f_layer_errors
        errs.append(f"{key}: незарегистрированная разметка metadata.slideshow: ячейка {i}"
                    + (f" ({cid})" if cid else ""))
    return errs


def _pinned_vis09f_cell_rec(key: str, i: int, cid) -> dict | None:
    """Запись PINNED_EDITS_VIS09F['cells'] для ячейки базы key: по id или «#<позиция базы>»."""
    rec = PINNED_EDITS_VIS09F["cells"].get((key, cid if cid else f"#{i}"))
    return rec if rec is not None and rec.get("task") == VIS09F_TASK else None


def _pinned_vis09f_new_cells(key: str) -> dict:
    """{id новой ячейки: запись} занятия key (запись с якорем `after`)."""
    return {cid: rec for (k, cid), rec in PINNED_EDITS_VIS09F["new"].items()
            if k == key and rec.get("task") == VIS09F_TASK}


def _pinned_vis09f_new_cell_errors(tag: str, key: str, h_nb: dict, new: dict) -> list[str]:
    """Записанные новые markdown-ячейки VIS-09f на дереве (пустой список = норма): встречается ровно один раз и стоит
    сразу после якоря; тип `markdown`, metadata ровно записанная (`{id, slideshow: slide}`), без top-level id,
    outputs и счётчика; source — ровно sha256 записи. Пропавшую ячейку ловит защита `_pinned_vis09f_layer_errors`."""
    errs: list[str] = []
    ids = [_cell_id(c) for c in h_nb["cells"]]
    for cid, rec in sorted(new.items()):
        if cid not in ids:
            continue   # нетронутая копия базы/до задачи проходит критерий 1; пропажу ловит защита слоя
        if _vis30_overlap(key, cid, h_nb):
            continue   # VIS-30: ячейка восстановлена как оригинал — валидирует слой VIS-30
        hits = [c for c in h_nb["cells"] if _cell_id(c) == cid]
        label = f"{tag}: запись {cid}"
        if (key, cid) in PINNED_EDITS_VIS25["cells"] or (key, cid) in PINNED_EDITS_VIS25["marks"]:
            h = hits[0] if len(hits) == 1 else None
            v25c = _vis25_cell_rec(key, cid)
            v25m = PINNED_EDITS_VIS25["marks"].get((key, cid))
            sw25 = v25m.get("slideshow") if v25m else None
            want_meta = {"id": cid}
            if sw25 is not None:
                want_meta["slideshow"] = {"slide_type": sw25["slide_type"]}
            if h is None or not _at_anchor_through_vis25(ids, cid, rec["after"]) \
                    or v25c is None or _sha256(_src(h).encode("utf-8")) != v25c["sha256"] \
                    or h.get("metadata") != want_meta or h.get("cell_type") != "markdown" \
                    or set(h) != {"cell_type", "metadata", "source"}:
                errs.append(f"{label}: состояние новой ячейки VIS-09F не совпадает с зарегистрированным VIS-25")
            continue   # VIS-25: новая ячейка VIS-09F перерегистрирована слоем VIS-25
        if len(hits) != 1:
            errs.append(f"{label}: новая ячейка встречается {len(hits)} раз(а)")
            continue
        h = hits[0]
        if not _at_anchor(ids, cid, rec["after"]):
            errs.append(f"{label}: новая ячейка стоит не после {rec['after']}")
        for k, want in (("cell_type", rec.get("cell_type", "markdown")), ("metadata", rec["metadata"])):
            if h.get(k) != want:
                errs.append(f"{label}: {k} не совпадает с зарегистрированным {VIS09F_TASK}")
        if "id" in h:
            errs.append(f"{label}: top-level id у новой ячейки")
        if set(h) != {"cell_type", "metadata", "source"}:
            errs.append(f"{label}: ключи новой ячейки {sorted(set(h))} != cell_type/metadata/source "
                        f"(outputs/счётчик запрещены)")
        if _sha256(_src(h).encode("utf-8")) != rec["sha256"] \
                and _sha256(_src(h).encode("utf-8")) != _vis20_cell_sha(key, cid) \
                and _sha256(_src(h).encode("utf-8")) != _vis22_cell_sha(key, cid):
            errs.append(f"{label}: source не совпадает с зарегистрированным {VIS09F_TASK} (sha256)")
    return errs


def _vis09f_source_ok(key: str, rid: str, b: dict, h: dict) -> bool:
    """VIS-09f: source записанной ячейки без собственного sha256 — базовый либо состояние старшего слоя (VIS-08a/ENV-43/
    ENV-46/ENV-58a/ENV-67), зарегистрированное по sha256."""
    if _src(h) == _src(b):
        return True
    sha = _sha256(_src(h).encode("utf-8"))
    candidates = []
    rec8 = PINNED_EDITS_VIS08A["cells"].get((key, rid))
    if rec8 is not None:
        candidates.append(rec8.get("sha256"))
    rec_p = PINNED_ALL.get((key, rid))
    if rec_p is not None:
        candidates.append(rec_p.get("sha256"))
    rec46 = PINNED_EDITS_46["cells"].get((key, rid))
    if rec46 is not None:
        candidates.append(rec46.get("sha256"))
    rec58 = PINNED_EDITS_58A.get((key, rid))
    if rec58 is not None:
        candidates.append(rec58.get("sha256"))
    rec67 = _pinned67_cell_rec(key, rid)
    if rec67 is not None:
        candidates.append(rec67.get("sha256"))
    candidates.append(_vis20_cell_sha(key, rid))
    candidates.append(_vis22_cell_sha(key, rid))
    candidates.append(_vis25_cell_sha(key, rid))
    return sha in [c for c in candidates if c]


def _vis09f_state_errors(label: str, key: str, rid: str, b: dict, h: dict, rec: dict,
                         role=None) -> list[str]:
    """Правило состояния записанной существующей ячейки VIS-09f (пустой список = норма): metadata = база + ровно
    id/slideshow записи (роль VIS09C, если есть, совпадает); source — ровно sha256 записи, если он есть, иначе
    базовый/старшего слоя; прочие ключи, тип и markdown-outputs равны базе (code-outputs свободны)."""
    errs: list[str] = []
    extra_id = rec.get("id")
    meta_errs = _metadata_errors(label, b, h, role, extra_id)
    errs += meta_errs
    if role is not None:
        h_sw = (h.get("metadata") or {}).get("slideshow")
        if h_sw != {"slide_type": role} and not any("slideshow" in e for e in meta_errs):
            # VIS-09f: запись с ролью жива только при наличии роли на дереве; снятие роли у VIS09F-only записи без
            # id/sha иначе даёт metadata == база (допуск базы в _metadata_errors не ломаем)
            errs.append(f"{label}: запись мертва: роль metadata.slideshow {role!r} снята или не найдена")
    bid, hid = _cell_id(b), _cell_id(h)
    if extra_id is not None:
        if bid is not None:
            errs.append(f"{label}: id на базе уже есть")
        elif hid != extra_id:
            errs.append(f"{label}: id изменён")
    elif bid != hid:
        errs.append(f"{label}: id изменён")
    if b.get("cell_type") != h.get("cell_type"):
        errs.append(f"{label}: тип изменён")
    errs += [f"{label}: {k} изменён" for k in sorted(set(b) | set(h))
             if k not in ("outputs", "source", "id", "cell_type", "metadata") and b.get(k) != h.get(k)]
    if b.get("cell_type") != "code" and b.get("outputs") != h.get("outputs"):
        errs.append(f"{label}: outputs изменён")
    if rec.get("sha256"):
        if _sha256(_src(h).encode("utf-8")) != rec["sha256"] \
                and _sha256(_src(h).encode("utf-8")) != _vis20_cell_sha(key, rid) \
                and _sha256(_src(h).encode("utf-8")) != _vis22_cell_sha(key, rid) \
                and _sha256(_src(h).encode("utf-8")) != _vis25_cell_sha(key, rid):
            errs.append(f"{label}: source не совпадает с зарегистрированным {VIS09F_TASK} (sha256)")
    elif not _vis09f_source_ok(key, rid, b, h):
        errs.append(f"{label}: source изменён")
    return errs


def _pinned_vis09f_layer_errors(base: str, head: Path = REPO) -> list[str]:
    """Защита записи PINNED_EDITS_VIS09F (слой л02, f2) на дереве head (пустой список = норма):
    (1) запись называет одну задачу VIS-09f и ровно занятие 02 (в CORE_KEYS, не в ADR_CORE), роли допустимы,
        19 существующих записей и 2 новых; PINNED_EDITS_VIS09C — 39 записей;
    (2) каждая записанная ячейка есть на базе и на дереве и соответствует _vis09f_state_errors; роль VIS09C (если
        есть) совпадает с ролью VIS09F;
    (3) обе новые ячейки на месте, после якорей, metadata/source/тип по записи, без outputs/счётчика;
    (4) нет лишних добавленных metadata.id и slideshow в 02 вне записей VIS09C ∪ VIS09F (роль VIS09C в паре
        с VIS09F-ролью проверена); прочие ячейки metadata/id — по правилу VIS09C/базы."""
    recs = list(PINNED_EDITS_VIS09F["cells"].values()) + list(PINNED_EDITS_VIS09F["new"].values())
    if ({r.get("task") for r in recs} != {VIS09F_TASK}
            or VIS09F_KEYS != ["02"]
            or {k for k, _ in PINNED_EDITS_VIS09F["cells"]} != set(VIS09F_KEYS)
            or {k for k, _ in PINNED_EDITS_VIS09F["new"]} != set(VIS09F_KEYS)
            or len(PINNED_EDITS_VIS09F["cells"]) != 19 or len(PINNED_EDITS_VIS09F["new"]) != 2
            or not set(VIS09F_KEYS) <= set(CORE_KEYS) or set(VIS09F_KEYS) & set(ADR_CORE)):
        return [f"VIS-09f: запись обязана называть одну задачу {VIS09F_TASK}, занятие {VIS09F_KEYS}, "
                f"19 существующих и 2 новые ячейки"]
    if len(PINNED_EDITS_VIS09C) != 39:
        return [f"VIS-09f: PINNED_EDITS_VIS09C обязан остаться из 39 записей (факт {len(PINNED_EDITS_VIS09C)})"]
    errs: list[str] = []
    for (_, rid), r in sorted(PINNED_EDITS_VIS09F["cells"].items()):
        if r.get("slideshow") is not None and r.get("slideshow") not in VIS09C_SLIDE_TYPES:
            errs.append(f"VIS-09f: роль вне {list(VIS09C_SLIDE_TYPES)}: {rid}={r.get('slideshow')!r}")
    if errs:
        return errs
    key = VIS09F_KEYS[0]
    rel = _env42b_rel(base, key)
    b_nb = _base_nb(base, rel)
    h_nb = _head_nb(head, rel) if Path(head) == Path(REPO) else _load(_lec_nb(Path(head), base, key))
    for (k, rid), rec in sorted(PINNED_EDITS_VIS09F["cells"].items()):
        if k != key:
            continue
        if _vis30_overlap(key, rid, h_nb):
            continue   # VIS-30: оригинал восстановлен, slideshow снят — валидирует слой VIS-30
        b, h = _pinned_cell(b_nb, rid, key), _pinned_cell(h_nb, rid, key)
        if b is None or h is None:
            errs.append(f"{key}: запись {rid} ({VIS09F_TASK}): ячейка на дереве или на базе не найдена")
            continue
        rec9c = PINNED_EDITS_VIS09C.get((key, rid))
        role9c = rec9c["slideshow"]["slide_type"] if rec9c is not None else None
        f_role = rec.get("slideshow")
        if role9c is not None and f_role is not None and role9c != f_role:
            errs.append(f"{key}: запись {rid} ({VIS09F_TASK}): роль не совпадает с VIS-09c ({role9c!r} != {f_role!r})")
        role = role9c if role9c is not None else f_role
        if (key, rid) in PINNED_EDITS_VIS25["marks"]:
            sw25 = PINNED_EDITS_VIS25["marks"][(key, rid)].get("slideshow")
            role = sw25["slide_type"] if sw25 else None   # VIS-25: роль/снятие роли перекрывают старший слой
        errs += _vis09f_state_errors(f"{key}: запись {rid} ({VIS09F_TASK})", key, rid, b, h, rec, role)
    new = _pinned_vis09f_new_cells(key)
    errs += _pinned_vis09f_new_cell_errors(f"{key}: lecture.ipynb", key, h_nb, new)
    for cid in sorted(new):
        if not any(_cell_id(c) == cid for c in h_nb["cells"]):
            errs.append(f"{key}: запись {cid} ({VIS09F_TASK}) мертва: ячейки на дереве нет")
    b_proj, h_proj = _base_pos_cells(b_nb, key), _base_pos_cells(h_nb, key)
    if len(b_proj) != len(h_proj):
        errs.append(f"{key}: число ячеек в проекции базы {len(b_proj)} != {len(h_proj)}")
    else:
        for i, (b, h) in enumerate(zip(b_proj, h_proj)):
            if h is None:
                continue
            cid = _cell_id(b)
            rid = cid if cid else f"#{i}"
            label = f"{key}: ячейка {i}" + (f" ({cid})" if cid else "")
            if (key, rid) in PINNED_EDITS_VIS25["cells"] or (key, rid) in PINNED_EDITS_VIS25["marks"]:
                continue   # VIS-25: состояние/metadata перерегистрированы слоем VIS-25
            if _vis30_overlap(key, rid, h_nb):
                continue   # VIS-30: оригинал восстановлен, slideshow снят — валидирует слой VIS-30
            if (key, rid) in PINNED_EDITS_VIS09F["cells"]:
                continue
            rec9c = PINNED_EDITS_VIS09C.get((key, rid))
            role9c = rec9c["slideshow"]["slide_type"] if rec9c is not None else None
            errs += _metadata_errors(label, b, h, role9c, None)
            if _cell_id(b) != _cell_id(h):
                errs.append(f"{label}: id изменён")
    return errs


def _vis20_cell_rec(key: str, rid: str) -> dict | None:
    """Запись PINNED_EDITS_VIS20['cells'] для ячейки занятия key по id или None."""
    rec = PINNED_EDITS_VIS20["cells"].get((key, rid))
    return rec if rec is not None and rec.get("task") == VIS20_TASK else None


def _vis20_cell_sha(key: str, rid: str) -> str | None:
    """sha256 source VIS-20 для пересекающейся ячейки (допуск старшим слоям VIS09F/VIS08A) или None; ключ «#110»
    находит запись c110."""
    rec = _vis20_cell_rec(key, rid)
    if rec is None and rid.startswith("#"):
        rec = _vis20_cell_rec(key, "c" + rid[1:])
    return rec.get("sha256") if rec is not None else None


def _pinned_vis20_cell_rec(key: str, i: int, cid):
    """Запись PINNED_EDITS_VIS20['cells'] для ячейки позиции i занятия key или None (крюк _notebook_errors):
    ключ — id, для ячейки без id на базе — «#<позиция>» или её fallback-id `c<i>` (c110)."""
    for rid in ((cid,) if cid else ()) + (f"#{i}", f"c{i}"):
        rec = PINNED_EDITS_VIS20["cells"].get((key, rid))
        if rec is not None and rec.get("task") == VIS20_TASK:
            return rec
    return None


def _pinned_vis20_new_cells(key: str) -> dict:
    """{id новой ячейки: запись} занятия key (запись с якорем after)."""
    return {cid: rec for (k, cid), rec in PINNED_EDITS_VIS20["new"].items()
            if k == key and rec.get("task") == VIS20_TASK}


def _pinned_vis20_new_cell_errors(tag: str, key: str, h_nb: dict, new: dict) -> list[str]:
    """Записанные новые markdown-ячейки VIS-20 на дереве (пустой список = норма): встречается ровно один раз и стоит
    сразу после якоря; тип markdown, metadata ровно {id, slideshow: fragment}, без top-level id, outputs и счётчика;
    source — ровно sha256 записи. Пропавшую ловит _pinned_vis20_layer_errors."""
    errs: list[str] = []
    ids = [_cell_id(c) for c in h_nb["cells"]]
    for cid, rec in sorted(new.items()):
        if cid not in ids:
            continue
        if _vis30_overlap(key, cid, h_nb):
            continue   # VIS-30: ячейка восстановлена как оригинал — валидирует слой VIS-30
        hits = [c for c in h_nb["cells"] if _cell_id(c) == cid]
        label = f"{tag}: запись {cid}"
        if len(hits) != 1:
            errs.append(f"{label}: новая ячейка встречается {len(hits)} раз(а)")
            continue
        h = hits[0]
        if not _at_anchor_through_vis25(ids, cid, rec["after"]):
            errs.append(f"{label}: новая ячейка стоит не после {rec['after']}")
        v25m = PINNED_EDITS_VIS25["marks"].get((key, cid))
        want_meta = rec["metadata"]
        if v25m is not None and v25m.get("task") == VIS25_TASK:
            want_meta = {"id": cid}
            if v25m.get("slideshow") is not None:
                want_meta["slideshow"] = {"slide_type": v25m["slideshow"]["slide_type"]}
        for k, want in (("cell_type", rec.get("cell_type", "markdown")), ("metadata", want_meta)):
            if h.get(k) != want:
                errs.append(f"{label}: {k} не совпадает с зарегистрированным {VIS20_TASK}")
        if "id" in h:
            errs.append(f"{label}: top-level id у новой ячейки")
        if set(h) != {"cell_type", "metadata", "source"}:
            errs.append(f"{label}: ключи новой ячейки {sorted(set(h))} != cell_type/metadata/source")
        sha_h = _sha256(_src(h).encode("utf-8"))
        if sha_h != rec["sha256"]:
            v25c = _vis25_cell_rec(key, cid)
            if v25c is None or sha_h != v25c["sha256"]:
                errs.append(f"{label}: source не совпадает с зарегистрированным {VIS20_TASK} (sha256)")
    return errs


def _pinned_vis20_layer_errors(base: str, head: Path = REPO, late_nb: dict | None = None) -> list[str]:
    """Защита записи PINNED_EDITS_VIS20 (слой л02) на дереве head (пустой список = норма):
    (1) одна задача VIS-20, ровно занятие 02 (CORE_KEYS, не ADR_CORE), 14 существующих и 9 новых ячеек; VIS09C (39) и
        VIS09F (19+2) не тронуты;
    (2) каждая записанная ячейка есть на дереве и её source совпадает с sha256 записи;
    (3) новые ячейки на месте, после якорей, metadata/тип/sha256 по записи;
    (4) в 02 нет лишней разметки metadata.slideshow вне VIS09C ∪ VIS09F ∪ VIS20."""
    recs = [*PINNED_EDITS_VIS20["cells"].values(), *PINNED_EDITS_VIS20["new"].values()]
    if ({r.get("task") for r in recs} != {VIS20_TASK}
            or VIS20_KEYS != ["02"]
            or {k for k, _ in PINNED_EDITS_VIS20["cells"]} != set(VIS20_KEYS)
            or {k for k, _ in PINNED_EDITS_VIS20["new"]} != set(VIS20_KEYS)
            or len(PINNED_EDITS_VIS20["cells"]) != 14 or len(PINNED_EDITS_VIS20["new"]) != 9
            or not set(VIS20_KEYS) <= set(CORE_KEYS) or set(VIS20_KEYS) & set(ADR_CORE)):
        return [f"VIS-20: запись обязана называть одну задачу {VIS20_TASK}, занятие {VIS20_KEYS}, "
                f"14 существующих и 9 новых ячеек"]
    if len(PINNED_EDITS_VIS09C) != 39 or len(PINNED_EDITS_VIS09F["cells"]) != 19 \
            or len(PINNED_EDITS_VIS09F["new"]) != 2:
        return ["VIS-20: записи VIS09C (39) и VIS09F (19+2) обязаны остаться прежними"]
    key = VIS20_KEYS[0]
    rel = _env42b_rel(base, key)
    b_nb = _base_nb(base, rel)
    h_nb = late_nb if late_nb is not None else (
        _head_nb(head, rel) if Path(head) == Path(REPO) else _load(_lec_nb(Path(head), base, key)))
    errs: list[str] = []
    for (_, rid), rec in sorted(PINNED_EDITS_VIS20["cells"].items()):
        h = _pinned_cell(h_nb, rid, key)
        if h is None:
            errs.append(f"{key}: запись {rid} ({VIS20_TASK}): ячейки на дереве нет")
            continue
        if (key, rid) in PINNED_EDITS_VIS25["cells"] or (key, rid) in PINNED_EDITS_VIS25["marks"]:
            continue   # VIS-25: состояние ячейки перерегистрировано слоем VIS-25
        if _vis30_overlap(key, rid, h_nb):
            continue   # VIS-30: оригинал восстановлен — валидирует слой VIS-30
        if _sha256(_src(h).encode("utf-8")) != rec["sha256"]:
            errs.append(f"{key}: запись {rid} ({VIS20_TASK}): source не совпадает с зарегистрированным (sha256)")
    new = _pinned_vis20_new_cells(key)
    errs += _pinned_vis20_new_cell_errors(f"{key}: lecture.ipynb", key, h_nb, new)
    for cid in sorted(new):
        if not any(_cell_id(c) == cid for c in h_nb["cells"]):
            errs.append(f"{key}: запись {cid} ({VIS20_TASK}) мертва: ячейки на дереве нет")
    for i, cell in enumerate(_base_pos_cells(h_nb, key)):
        if cell is None or (cell.get("metadata") or {}).get("slideshow") is None:
            continue
        cid = _cell_id(cell)
        rid = cid if cid else f"#{i}"
        pos = f"#{i}"
        if any((key, r) in PINNED_EDITS_VIS09C for r in (rid, pos)):
            continue
        if any((key, r) in PINNED_EDITS_VIS20["cells"] for r in (rid, pos)):
            continue
        if any((key, r) in PINNED_EDITS_VIS25["marks"] for r in (rid, pos)):
            continue   # VIS-25: метка перерегистрирована слоем VIS-25
        f_rec = PINNED_EDITS_VIS09F["cells"].get((key, rid)) or PINNED_EDITS_VIS09F["cells"].get((key, pos))
        if f_rec is not None and f_rec.get("task") == VIS09F_TASK:
            continue
        errs.append(f"{key}: незарегистрированная разметка metadata.slideshow: ячейка {i}"
                    + (f" ({cid})" if cid else ""))
    return errs


def _vis22_cell_rec(key: str, rid: str) -> dict | None:
    """Запись PINNED_EDITS_VIS22['cells'] для ячейки занятия key по id или None."""
    rec = PINNED_EDITS_VIS22["cells"].get((key, rid))
    return rec if rec is not None and rec.get("task") == VIS22_TASK else None


def _vis22_cell_sha(key: str, rid: str) -> str | None:
    """sha256 source VIS-22 для пересекающейся ячейки (допуск старшим слоям VIS09F/VIS08A) или None; ключ «#100»
    находит запись c100 (как VIS20)."""
    rec = _vis22_cell_rec(key, rid)
    if rec is None and rid.startswith("#"):
        rec = _vis22_cell_rec(key, "c" + rid[1:])
    return rec.get("sha256") if rec is not None else None


def _pinned_vis22_cell_rec(key: str, i: int, cid):
    """Запись PINNED_EDITS_VIS22['cells'] для ячейки позиции i занятия key или None (крюк _notebook_errors):
    ключ — id, для ячейки без id — «#<позиция>»."""
    for rid in ((cid,) if cid else ()) + (f"#{i}", f"c{i}"):
        rec = PINNED_EDITS_VIS22["cells"].get((key, rid))
        if rec is not None and rec.get("task") == VIS22_TASK:
            return rec
    return None


def _pinned_vis22_layer_errors(base: str, head: Path = REPO, late_nb: dict | None = None) -> list[str]:
    """Защита записи PINNED_EDITS_VIS22 (слой 02/16: план занятия и размещение легенд фигур) на дереве head
    (пустой список = норма):
    (1) одна задача VIS-22, занятия ['02', '16'], ровно 11 существующих ячеек, новых нет; счётчики старших слоёв
        (VIS07 8, VIS09C 39, VIS09F 19+2, VIS08A 46+4+18, VIS20 14+9, VIS17 1) не изменились;
    (2) каждая записанная ячейка есть на дереве и её source == sha256 записи (иначе — «мертва»/не совпадает);
    (3) новых ячеек нет (new == {}); INSERTED_CELL_IDS не пополнен.
    """
    recs = list(PINNED_EDITS_VIS22["cells"].values())
    if ({r.get("task") for r in recs} != {VIS22_TASK}
            or VIS22_KEYS != ["02", "16"]
            or {k for k, _ in PINNED_EDITS_VIS22["cells"]} != set(VIS22_KEYS)
            or len(PINNED_EDITS_VIS22["cells"]) != 12
            or len(PINNED_EDITS_VIS22.get("new") or {}) != 0):
        return [f"VIS-22: запись обязана называть одну задачу {VIS22_TASK}, занятия {VIS22_KEYS}, "
                f"12 существующих ячеек и 0 новых"]
    if len(PINNED_EDITS_VIS09C) != 39 or len(PINNED_EDITS_VIS09F["cells"]) != 19 \
            or len(PINNED_EDITS_VIS09F["new"]) != 2 or len(PINNED_EDITS_VIS20["cells"]) != 14 \
            or len(PINNED_EDITS_VIS20["new"]) != 9 or len(PINNED_EDITS_VIS08A["cells"]) != 46:
        return ["VIS-22: счётчики старших слоёв (VIS09C 39, VIS09F 19+2, VIS08A 46, VIS20 14+9) обязаны остаться прежними"]
    errs: list[str] = []
    for key in VIS22_KEYS:
        rel = _env42b_rel(base, key)
        h_nb = (late_nb or {}).get(key)
        if h_nb is None:
            h_nb = _head_nb(head, rel) if Path(head) == Path(REPO) else _load(_lec_nb(Path(head), base, key))
        by_id = {}
        for i, c in enumerate(h_nb["cells"]):
            cid = _cell_id(c) or f"#{i}"
            by_id[cid] = c
        for (k, rid), rec in sorted(PINNED_EDITS_VIS22["cells"].items()):
            if k != key:
                continue
            if _vis30_overlap(key, rid, h_nb):
                continue   # VIS-30: оригинал восстановлен — валидирует слой VIS-30
            h = by_id.get(rid)
            if h is None:
                errs.append(f"{key}: запись {rid} ({VIS22_TASK}): ячейки на дереве нет")
                continue
            sha_h = _sha256(_src(h).encode("utf-8"))
            if sha_h != rec["sha256"] and sha_h != _vis25_cell_sha(key, rid) \
                    and sha_h != _vis24_cell_sha(key, rid):
                errs.append(f"{key}: запись {rid} ({VIS22_TASK}): source не совпадает с зарегистрированным (sha256)")
    if PINNED_EDITS_VIS22.get("new"):
        errs.append(f"VIS-22: новых ячеек быть не должно: {sorted(PINNED_EDITS_VIS22['new'])}")
    for (k, cid), rec in PINNED_EDITS_VIS22.get("new", {}).items():
        if cid in INSERTED_CELL_IDS:
            errs.append(f"VIS-22: новая ячейка {cid} в INSERTED_CELL_IDS")
    return errs


def _vis17_cell_rec(key: str, rid: str) -> dict | None:
    """Запись PINNED_EDITS_VIS17 для ячейки занятия key по id или None."""
    rec = PINNED_EDITS_VIS17.get((key, rid))
    return rec if rec is not None and rec.get("task") == VIS17_TASK else None


def _vis17_cell_sha(key: str, rid: str) -> str | None:
    """sha256 source VIS-17 для ячейки (допуск старшим слоям) или None."""
    rec = _vis17_cell_rec(key, rid)
    return rec.get("sha256") if rec is not None else None


def _pinned_vis17_cell_rec(key: str, i: int, cid):
    """Запись PINNED_EDITS_VIS17 для ячейки занятия key (id; без id — «#<позиция>») или None (крюк _notebook_errors)."""
    for rid in ((cid,) if cid else ()) + (f"#{i}",):
        rec = _vis17_cell_rec(key, rid)
        if rec is not None:
            return rec
    return None


def _pinned_vis17_layer_errors(base: str, head: Path = REPO, late_nb: dict | None = None) -> list[str]:
    """Защита записи PINNED_EDITS_VIS17 (слой ядра л06) на дереве head (пустой список = норма):
    (1) запись называет одну задачу VIS-17, ровно занятие 06 (CORE_KEYS, не ADR_CORE), одну ячейку; счётчики
        прежних слоёв не изменились (VIS07 8, VIS09C 39, VIS09F 19+2, VIS08A 46+4+18, VIS20 14+9);
    (2) ячейка l06-design-plane есть на дереве (ровно одна), её source == sha256 записи и отличается от состояния
        VIS-07; тип/id/metadata/execution_count — как у записи VIS-07 (code, id = metadata.id = l06-design-plane,
        metadata {"id"}, exec None)."""
    recs = list(PINNED_EDITS_VIS17.values())
    if ({r.get("task") for r in recs} != {VIS17_TASK}
            or VIS17_KEYS != ["06"]
            or {k for k, _ in PINNED_EDITS_VIS17} != set(VIS17_KEYS)
            or len(PINNED_EDITS_VIS17) != 1
            or not set(VIS17_KEYS) <= set(CORE_KEYS) or set(VIS17_KEYS) & set(ADR_CORE)):
        return [f"VIS-17: запись обязана называть одну задачу {VIS17_TASK}, занятие {VIS17_KEYS}, 1 ячейку"]
    if (len(PINNED_EDITS_VIS07) != 8 or len(PINNED_EDITS_VIS09C) != 39
            or len(PINNED_EDITS_VIS09F["cells"]) != 19 or len(PINNED_EDITS_VIS09F["new"]) != 2
            or len(PINNED_EDITS_VIS08A["cells"]) != 46 or len(PINNED_EDITS_VIS08A["deleted"]) != 4
            or len(PINNED_EDITS_VIS08A["files"]) != 18
            or len(PINNED_EDITS_VIS20["cells"]) != 14 or len(PINNED_EDITS_VIS20["new"]) != 9):
        return ["VIS-17: записи прежних слоёв (VIS07 8, VIS09C 39, VIS09F 19+2, VIS08A 46+4+18, VIS20 14+9) "
                "обязаны остаться прежними"]
    key = VIS17_KEYS[0]
    rel = _env42b_rel(base, key)
    h_nb = late_nb if late_nb is not None else (
        _head_nb(head, rel) if Path(head) == Path(REPO) else _load(_lec_nb(Path(head), base, key)))
    errs: list[str] = []
    for (_, rid), rec in sorted(PINNED_EDITS_VIS17.items()):
        hits = [c for c in h_nb["cells"] if _cell_id(c) == rid]
        if len(hits) != 1:
            errs.append(f"{key}: запись {rid} ({VIS17_TASK}): ячейка на дереве не найдена/не одна")
            continue
        h = hits[0]
        sha_h = _sha256(_src(h).encode("utf-8"))
        if sha_h != rec["sha256"]:
            errs.append(f"{key}: запись {rid} ({VIS17_TASK}): source не совпадает с зарегистрированным (sha256)")
        rec07 = PINNED_EDITS_VIS07.get((key, rid))
        if rec07 is not None:
            if sha_h == rec07["sha256"]:
                errs.append(f"{key}: запись {rid} ({VIS17_TASK}) мертва: source равен состоянию VIS-07")
            if h.get("cell_type") != rec07["cell_type"]:
                errs.append(f"{key}: запись {rid} ({VIS17_TASK}): cell_type изменён")
            if h.get("id") != rid or (h.get("metadata") or {}).get("id") != rid:
                errs.append(f"{key}: запись {rid} ({VIS17_TASK}): id/metadata.id изменены")
            if h.get("metadata") != {"id": rid}:
                errs.append(f"{key}: запись {rid} ({VIS17_TASK}): metadata изменён")
            if h.get("execution_count") != rec07.get("exec"):
                errs.append(f"{key}: запись {rid} ({VIS17_TASK}): execution_count изменён")
    return errs


def _pinned_vis07_new_cells(key: str) -> dict:
    """{id новой ячейки: запись} занятия key (запись с якорем `after`)."""
    return {cid: rec for (k, cid), rec in PINNED_EDITS_VIS07.items() if k == key}


def _pinned_vis07_new_cell_errors(tag: str, key: str, h_nb: dict, new: dict) -> list[str]:
    """Записанные новые ячейки VIS-07 на дереве (пустой список = норма): встречается ровно один раз и стоит сразу после
    якоря; тип, `metadata` (`{"id": cid}`) и `id` (в 06 — top-level и metadata, в 07 — только metadata) — по записи;
    счётчик — зарегистрированный (`exec`, у markdown его нет); у markdown нет `outputs`, у code `outputs` свободны
    (перевыполнение); `source` — ровно зарегистрированный sha256. Пропавшую новую ячейку критерий 1 не видит (дерево
    выглядит как база и проходит, как прежде) — её ловит защита записи `_pinned_vis07_layer_errors`."""
    errs: list[str] = []
    ids = [_cell_id(c) for c in h_nb["cells"]]
    for cid, rec in sorted(new.items()):
        if cid not in ids:
            continue
        label = f"{tag}: запись {cid}"
        h = _pinned_cell(h_nb, cid)
        if ids.count(cid) != 1 or not _at_anchor(ids, cid, rec["after"]):
            errs.append(f"{label}: новая ячейка встречается {ids.count(cid)} раз(а) или стоит не после {rec['after']}")
            continue
        if h.get("cell_type") != rec["cell_type"]:
            errs.append(f"{label}: cell_type не совпадает с зарегистрированным {VIS07_TASK}")
        if h.get("metadata") != {"id": cid}:
            errs.append(f"{label}: metadata не совпадает с зарегистрированным {VIS07_TASK}")
        if key == "06":
            if h.get("id") != cid:
                errs.append(f"{label}: id не совпадает с зарегистрированным {VIS07_TASK}")
        elif "id" in h:
            errs.append(f"{label}: id не совпадает с зарегистрированным {VIS07_TASK}")
        if h.get("execution_count") != rec["exec"]:
            errs.append(f"{label}: execution_count изменён — не совпадает с зарегистрированным {VIS07_TASK}")
        if rec["cell_type"] == "markdown" and h.get("outputs") is not None:
            errs.append(f"{label}: outputs не совпадает с зарегистрированным {VIS07_TASK}")
        sha_h = _sha256(_src(h).encode("utf-8"))
        if sha_h != rec["sha256"] and sha_h != _vis17_cell_sha(key, cid):
            errs.append(f"{label}: source не совпадает с зарегистрированным {VIS07_TASK} (sha256)")
    return errs


def _pinned_vis07_key_errors(base: str, key: str, head: Path, later_from: str, late_nb: dict | None) -> list[str]:
    """Защита записи VIS-07 по одному занятию — пункты (1)–(3) из `_pinned_vis07_layer_errors`."""
    rel = _env42b_rel(base, key)
    new = _pinned_vis07_new_cells(key)
    sha = _later_commit(rel, VIS07_TASK, later_from)
    if sha is None:
        return [f"{key}: нет коммита задачи {VIS07_TASK!r}, меняющего ноутбук позже базы (достижимого из {later_from})"]
    sha7 = sha[:7]
    if not _is_ancestor(base, sha):
        return [f"{key}: коммит {sha7} задачи {VIS07_TASK} не новее базы"]
    subj = _git("log", "-1", "--format=%s", sha).decode("utf-8").strip()
    if not _is_task(subj, VIS07_TASK):
        return [f"{key}: коммит {sha7} не относится к задаче {VIS07_TASK} (тема «{subj}»)"]
    p_nb, e_nb = _base_nb(f"{sha}^", rel), _base_nb(sha, rel)
    if late_nb is not None:
        e_nb = late_nb
    errs: list[str] = []
    e_ids = [_cell_id(c) for c in e_nb["cells"]]
    rest = [c for c in e_nb["cells"] if _cell_id(c) not in new]
    if len(e_nb["cells"]) - len(rest) != len(new) or [_cell_id(c) for c in rest] != [_cell_id(c) for c in p_nb["cells"]]:
        errs.append(f"{key}: коммит задачи меняет состав или порядок ячеек сверх записи (ожидались ровно новые ячейки "
                    f"после якорей)")
    else:
        for cid, rec in new.items():
            e = _pinned_cell(e_nb, cid)
            if not _at_anchor(e_ids, cid, rec["after"]):
                errs.append(f"запись {cid}: новая ячейка в коммите задачи стоит не после {rec['after']}")
                continue
            if e.get("cell_type") != rec["cell_type"]:
                errs.append(f"запись {cid}: cell_type новой ячейки не совпадает с зарегистрированным {VIS07_TASK}")
            if e.get("metadata") != {"id": cid}:
                errs.append(f"запись {cid}: metadata новой ячейки не совпадает с зарегистрированным {VIS07_TASK}")
            if key == "06":
                if e.get("id") != cid:
                    errs.append(f"запись {cid}: id новой ячейки не совпадает с зарегистрированным {VIS07_TASK}")
            elif "id" in e:
                errs.append(f"запись {cid}: id новой ячейки не совпадает с зарегистрированным {VIS07_TASK}")
            if e.get("execution_count") != rec["exec"]:
                errs.append(f"запись {cid}: execution_count новой ячейки не совпадает с зарегистрированным {VIS07_TASK}")
            if rec["cell_type"] == "markdown" and e.get("outputs") is not None:
                errs.append(f"запись {cid}: outputs новой ячейки не совпадает с зарегистрированным {VIS07_TASK}")
            if _sha256(_src(e).encode("utf-8")) != rec["sha256"]:
                errs.append(f"запись {cid}: зарегистрированный sha256 не совпадает с source в коммите задачи {sha7}")
        for p, e in zip(p_nb["cells"], rest):
            cid = _cell_id(p)
            if p != e:
                errs.append(f"({cid}): коммит задачи меняет её вне записи")
    if {k: v for k, v in p_nb.items() if k != "cells"} != {k: v for k, v in e_nb.items() if k != "cells"}:
        errs.append(f"{key}: ключ ноутбука изменён")
    h_nb = _head_nb(head, rel) if Path(head) == Path(REPO) else _load(_lec_nb(Path(head), base, key))
    for cid, rec in new.items():
        h = _pinned_cell(h_nb, cid)
        if h is None:
            errs.append(f"запись {cid}: новой ячейки нет на дереве")
        elif _sha256(_src(h).encode("utf-8")) != rec["sha256"] \
                and _sha256(_src(h).encode("utf-8")) != _vis17_cell_sha(key, cid):
            errs.append(f"запись {cid}: source на дереве не совпадает с зарегистрированным {VIS07_TASK} (sha256)")
    return errs


def _pinned_vis07_layer_errors(base: str, head: Path = REPO, later_from: str = LATER_FROM, late_nb: dict | None = None,
                               keys=None) -> list[str]:
    """Защита записи VIS-07 на дереве head (пустой список = норма), по занятиям keys (по умолчанию VIS07_KEYS):
    (1) запись называет одну задачу VIS-07 и ровно занятия 06/07 (оба в CORE_KEYS); коммит задачи — последний коммит,
        меняющий ноутбук, достижимый из later_from и новее базы, тема — задача записи;
    (2) запись зарегистрировала ровно состояние коммита: относительно родителя коммит вставляет ровно записанные новые
        ячейки после якорей (тип/id/metadata/счётчик/outputs и sha256 `source` — по записи); прочие ячейки (включая
        source и outputs) и ключи ноутбука — как у родителя;
    (3) запись живая: на дереве каждая новая ячейка есть и совпадает по sha256 `source`; пропавшую или изменённую ловит
        защита. late_nb — подмена версии коммита в памяти (детекторы защиты; только при одном занятии в keys)."""
    recs = list(PINNED_EDITS_VIS07.values())
    if ({r["task"] for r in recs} != {VIS07_TASK}
            or VIS07_KEYS != sorted({k for k, _ in PINNED_EDITS_VIS07})
            or not set(VIS07_KEYS) <= set(CORE_KEYS)):
        return [f"VIS-07: запись обязана называть одну задачу {VIS07_TASK} и ровно занятия {VIS07_KEYS}"]
    errs: list[str] = []
    for key in (keys or VIS07_KEYS):
        errs += _pinned_vis07_key_errors(base, key, head, later_from, late_nb if list(keys or []) == [key] else None)
    return errs


# VIS-08a: раскатка дизайн-системы на занятия 01/02/04/05 (specs/VIS-08.md, Т.2–Т.6/Т.10; ADR 0042 — слой
# ядра по решению ведущего 2026-12-19). Коммит задачи меняет ноутбуки 01/02/04/05 только перечисленными ячейками:
#   * переписанные interact-ячейки на архетипы course_viz (Т.2): 02 #34 (two_bells), 02 #40 (power_curve),
#     04 #16 (aa_barometer), 04 #37 (aa_barometer), 04 #75 (power_curve);
#   * удалённые статичные дубли ENV-179 (Т.3): 02 #41, 04 wpgH-4J28ndK, 04 #35, 04 TUvTnG90daBO (`deleted`,
#     в записи — sha256 и basal-индекс source удалённой ячейки);
#   * base64 → assets (Т.5): 02 #6 (иерархия), 02 EKCHvEqVdW_c (тест на беременность), 05 395534058e95, 05 ed472069ee99,
#     05 efdccde945d7, 05 0d753c3908f9; GIF → кадр (Т.4): 01 #44, 02 #33, 02 #99, 04 k4vNwSIhtva4;
#   * перекраска D4 (Т.6): ячейки plot-кода 01/02/04/05 (в т.ч. палитра METHOD_STYLE л04 — ячейка #2);
#   * новые файлы assets/ (кадры light/dark и вынесенные base64) — в разделе `files` по sha256.
# Формат: (занятие, ключ ячейки) -> {task, sha256 `source`}; у ячейки без id ключ — «#<базовая позиция>»
# (вставленные ячейки прошлых слоёв изъяты, удалённые VIS-08a занимают None на своей базовой позиции —
# `_base_pos_cells(nb, key)`). `deleted` дополнительно хранит базовый индекс и sha256 удалённой ячейки.
# Проверка: `_pinned_vis08a_cell_rec` в `_notebook_errors` (приоритет над старыми слоями по точному sha256 —
# мутации уходят старым слоям с их сообщениями), `_pinned_vis08a_deleted_errors`, `_pinned_vis08a_layer_errors`;
# защиты — `test_vis08a_pinned_layer_guards` и `test_neg_vis08a_pinned_detectors`.
VIS08A_TASK = "VIS-08a"
VIS08A_KEYS = ["01", "02", "04", "05"]
PINNED_EDITS_VIS08A = {
    "cells": {
        ("01", "sMhHp7OSHyG4"): {"task": VIS08A_TASK, "sha256": "d5d669244ac613115cdf3a0112097428d662fb2d9e4f2bdf93de652961e66a8f"},
        ("01", "#44"): {"task": VIS08A_TASK, "sha256": "7f461162f7acb1559bbc0fa3b4334d1771e03edd40c8f622e354fbbcacdb839f"},
        ("01", "JTHQL7SAxONi"): {"task": VIS08A_TASK, "sha256": "241932768f6b9b00d77dec4cbeb9acd1fd2dac99ba42d2cec66187a8f57135af"},
        ("01", "rWVQEMQKDMKY"): {"task": VIS08A_TASK, "sha256": "8f8472a2f6218a5558ab81e0be5ee7cd49dfbd4663431e2b5cc25f220ef0141b"},
        ("01", "1sHUYctqGG6B"): {"task": VIS08A_TASK, "sha256": "5868fa4d19676c92a2ba4fe8e6105c71a8077af05f431969ce284db89980022c"},
        ("01", "weAzxvhS7ymZ"): {"task": VIS08A_TASK, "sha256": "56fc456022a4b1112d082502b2c11a5c0e89b98bd8cf5a5d117769775ab86363"},
        ("01", "M39Ha70c7zkY"): {"task": VIS08A_TASK, "sha256": "e72e0ffbe8583efbb9cdde47ab5a10d75141902cc02616d69857533c0461c5c7"},
        ("02", "#6"): {"task": VIS08A_TASK, "sha256": "334dc16db9c966c8dfd52a1992970ae5ea11baf824f1834bad67abf1ff52f6df"},
        ("02", "#15"): {"task": VIS08A_TASK, "sha256": "8316342424ddfce1f3d86f692ec1d5768ce3300cc328368cff914be422325fc4"},
        ("02", "#18"): {"task": VIS08A_TASK, "sha256": "0b1dc0cb5a4b96881d1dc2c9127244e2f0df80ac25466a9d8a2622d62c7d3191"},
        ("02", "6Ef-yx3Tjbls"): {"task": VIS08A_TASK, "sha256": "ba9e75defa39dd39a93c334a97a2ec40c17705fa0dc6819f910d06d153f270d3"},
        ("02", "EKCHvEqVdW_c"): {"task": VIS08A_TASK, "sha256": "6007428f967a92c4cb5444db1d441dff60077d0464b57daa9cf96d4b9e7629e1"},
        ("02", "#33"): {"task": VIS08A_TASK, "sha256": "8768a54b7433cac06857e52150ae386f6797ccc55e204c34c1a6ab9b1c0c3fbf"},
        ("02", "#34"): {"task": VIS08A_TASK, "sha256": "64ffebdafe5d8ba8672a7bc498dc654d628429cf9507b6ddaea21cef994cd8fc"},
        ("02", "#40"): {"task": VIS08A_TASK, "sha256": "b54d1062629a4ceaaf7dfd80044d3b017ccb70de41f66dfe4c7087f206edb72a"},
        ("02", "v3-02-sample-size"): {"task": VIS08A_TASK, "sha256": "a936d2239c01e76b511683adec7db380e0d1479b9f0ed996da2715ce8383b780"},
        ("02", "uDE0R3oOeeMP"): {"task": VIS08A_TASK, "sha256": "e84fcfef70ca5b06b13bb2d837142835211fc38644f104280f5bc816cd3f2cd1"},
        ("02", "iGIwYXzdEJtL"): {"task": VIS08A_TASK, "sha256": "8e6d3c30ff0b5a431137b6b587739589887e3edf684734d817c8224f4df29c4e"},
        ("02", "JNAjYPDtFpqr"): {"task": VIS08A_TASK, "sha256": "9d24c2fc99a9450f85775e3e5e60ec7eb57b9bee6ec1df9b6b58ee8705e6ea72"},
        ("02", "wSztvHafQ2z0"): {"task": VIS08A_TASK, "sha256": "89dbfe6b3103dc2cfa43fc0f046d4abd1c9c257a17eb786019f17b4ac834340f"},
        ("02", "#77"): {"task": VIS08A_TASK, "sha256": "76b32841d0d8a746edd5f4b6c725e859063b3394a5fc804adfccb5078313a296"},
        ("02", "Cqjv9hNrZXpa"): {"task": VIS08A_TASK, "sha256": "e9a805abcc2e7868cd455ab98481916b4747a69e714d1c5ece945c4279e14997"},
        ("02", "b14-plot"): {"task": VIS08A_TASK, "sha256": "7fe1aa5b1a264e2162b7fe8409efd6a21b9874a024854c497ca938aba040697c"},
        ("02", "ccHNAKI-eeR2"): {"task": VIS08A_TASK, "sha256": "723d027e5b7f46dcd308c3774a58b86a306f1ab1abd0b0fe85b83c809f74b02c"},
        ("02", "l02-peeking-pvalue"): {"task": VIS08A_TASK, "sha256": "1d0d939c6230f89c429015a594ef1885c69a041324939dc26ca56650cab57dd1"},
        ("02", "#99"): {"task": VIS08A_TASK, "sha256": "af20c3608d5424006cd74505299524152c5b37371c5518b6ff0bcbd90cf7593f"},
        ("02", "#100"): {"task": VIS08A_TASK, "sha256": "7ef874252455b88db798bc6869a83217a2c625979d72ccdc774f91ea3f46b3e3"},
        ("04", "#2"): {"task": VIS08A_TASK, "sha256": "64690de376ae47928f5ea40884be3ca585f56caa321e629bd07d9e0eba974d26"},
        ("04", "#15"): {"task": VIS08A_TASK, "sha256": "f26760f05f9d5cec5d8ec34c3a128ffa27a76c003e6e759eb696bead5e08cf46"},
        ("04", "#16"): {"task": VIS08A_TASK, "sha256": "6803cf26bf24b19f2e7ea95f137e6d0620fab5a133a6a407c08389dba1c230fc"},
        ("04", "k4vNwSIhtva4"): {"task": VIS08A_TASK, "sha256": "1f17b88bc866fafd2e1ffc84a218cc72cd2c99f04c136ce24e4f71f0087893c7"},
        ("04", "#34"): {"task": VIS08A_TASK, "sha256": "795733afcfe57e36fb9fe116573602db7da2c11ef4a3109e3ce591bc9837e1c4"},
        ("04", "#36"): {"task": VIS08A_TASK, "sha256": "152d9e0118a90fc64edd8c0cfb4626050f3364b1a240f81c271e1302db5fda9a"},
        ("04", "#37"): {"task": VIS08A_TASK, "sha256": "ed92cbdeb648716bd77b8592e0c59afe4948073bd599f8214b4f251a78c875ed"},
        ("04", "#74"): {"task": VIS08A_TASK, "sha256": "a85f41c199916941aa6287c3b8d74c36709a44f48846faac41dd5733695af15f"},
        ("04", "#75"): {"task": VIS08A_TASK, "sha256": "e731d5b730d5755825fb48624d5397075396ebe558dda589651e4a743204049b"},
        ("04", "#7"): {"task": VIS08A_TASK, "sha256": "b0baf2783b5c8460c5c4e47b700f01d21b45c42fc667b7e3a009516bf0b3d3b4"},
        ("04", "fY53dN_K1Mh5"): {"task": VIS08A_TASK, "sha256": "201eca834a85a1ff59189b024b98bf5941c9c1460dbeaa202b28b451ee806739"},
        # абзацы «что показывает вывод» после interact-ячеек c15/c35/c72 (бывшие c16/c37/c75): позиционные id
        # в manifest сдвинулись после снятия дублей, config exceptions остались на старых id → абзац нужен по VIS-16
        ("04", "BuNlSBnTetoD"): {"task": VIS08A_TASK, "sha256": "8251ceca97aba8f32be62af74179a1f1f47e5e55c1cdb0830deb428276d01f15"},
        ("04", "sfQkJ58-twOg"): {"task": VIS08A_TASK, "sha256": "5890460d57f34c19d89466e4274f5c32139537c7d9d0ef5368bb66526a9c305b"},
        ("04", "oQd4CR9i3TiX"): {"task": VIS08A_TASK, "sha256": "53754de524af447d3f8ea9258262c562f562beba88d9fdc7c82ece60847f109e"},
        ("05", "395534058e95"): {"task": VIS08A_TASK, "sha256": "460b212c0ac15b08a9fe12fc55386aaee9f37aaf245433a663b3fa0a93a95b57"},
        ("05", "ed472069ee99"): {"task": VIS08A_TASK, "sha256": "9cba1a292399ab8ddf1f691897f4f81ccd2d6ff142227ad4fd3417918e2365de"},
        ("05", "b14-plot"): {"task": VIS08A_TASK, "sha256": "d40a460e85be25d1b649ae56c31a049a9b7e288049250eb126f83e549b93a177"},
        ("05", "efdccde945d7"): {"task": VIS08A_TASK, "sha256": "63d5b2723c7a07df9605e85ac890e52c1c773a86a587adad6d907a26fc54f516"},
        ("05", "0d753c3908f9"): {"task": VIS08A_TASK, "sha256": "2a03857fb137859d3de3157a49e5efdfd2deeb70b3fade489082a3169a941472"},
    },
    "deleted": {
        # #41 до VIS-08a был состоянием ENV-43 (sha256); sha256_base — состояние базы AI-04 (d74dd70): критерий 1
        # принимает обе нетронутые копии (база и состояние до задачи), удаление регистрирует `deleted` нового слоя
        ("02", "#41"): {"task": VIS08A_TASK, "sha256": "158511d643e51fcafbf0aaa6d3df9978748baeb267bda7eb9a73f894c5261336", "index": 41,
                        "sha256_base": "734da9c3e58654ec6188c90e49b63e5c6efdc6abe92c57660e0a528e809a0d8b"},
        ("04", "wpgH-4J28ndK"): {"task": VIS08A_TASK, "sha256": "853c03bc447aaf701eb9d0426806534cd2080145da0bcc45c74907a6897d37dd", "index": 14},
        ("04", "#35"): {"task": VIS08A_TASK, "sha256": "84543ee3624b82c34a5675404340ad3a4ac82f51c445494ea993b86eb2b250ad", "index": 35},
        ("04", "TUvTnG90daBO"): {"task": VIS08A_TASK, "sha256": "9ad0691b1a2c370ce9a5f031aff631ffc44236a6485d5aaa894d08afba48bc0f", "index": 73},
    },
    "files": {
        ("01", "assets/l01_bootstrap-dark.png"): {"task": VIS08A_TASK, "sha256": "e9079fee3fdee80d9387f1587ea65fda46548b2a1d5e55a0e74d1b32e790218f"},
        ("01", "assets/l01_bootstrap-light.png"): {"task": VIS08A_TASK, "sha256": "3b99972210fedb2ba49738c47d9f94d89b954f23144f523859c156d4b18557c4"},
        ("01", "assets/l01_bootstrap.png"): {"task": VIS08A_TASK, "sha256": "3b99972210fedb2ba49738c47d9f94d89b954f23144f523859c156d4b18557c4"},
        ("02", "assets/l02_evidence_pyramid.png"): {"task": VIS08A_TASK, "sha256": "2577106904ed99201a509691a63f8092de682a629baa16a031ff043d7a071a1b"},
        ("02", "assets/l02_peeking-dark.png"): {"task": VIS08A_TASK, "sha256": "a696d3523bef0a21774d54feffe6f24005c8b0903f26f6cefa01a2e074db7fb7"},
        ("02", "assets/l02_peeking-light.png"): {"task": VIS08A_TASK, "sha256": "00f5e8e7cfabb9d12c92c1ddcb5776239dae243b3a378f228d0d87da8bbf7eb0"},
        ("02", "assets/l02_peeking.png"): {"task": VIS08A_TASK, "sha256": "00f5e8e7cfabb9d12c92c1ddcb5776239dae243b3a378f228d0d87da8bbf7eb0"},
        ("02", "assets/l02_power_n-dark.png"): {"task": VIS08A_TASK, "sha256": "d2edd25080720f0976fca31d6320a6562d95fbc5dabf1723e12fd3e7dfb2c61d"},
        ("02", "assets/l02_power_n-light.png"): {"task": VIS08A_TASK, "sha256": "9170b1c181388e531f342efd65db1f834b290bd893e1bd669a470d53b2837007"},
        ("02", "assets/l02_power_n.png"): {"task": VIS08A_TASK, "sha256": "9170b1c181388e531f342efd65db1f834b290bd893e1bd669a470d53b2837007"},
        ("02", "assets/l02_pregnancy_test.jpeg"): {"task": VIS08A_TASK, "sha256": "d1627e14073781edd97eab66185f5068439e4244981400253d99e8bcf22fa977"},
        ("04", "assets/l04_bh-dark.png"): {"task": VIS08A_TASK, "sha256": "8e5e121ac32f5d6cb3018f61aa2d4f7543f9af8673d01bdb0213fc06d23c38fa"},
        ("04", "assets/l04_bh-light.png"): {"task": VIS08A_TASK, "sha256": "c658c1fd052a959ef196670328905c77ef014a865f6835f5c40518055e201b19"},
        ("04", "assets/l04_bh.png"): {"task": VIS08A_TASK, "sha256": "c658c1fd052a959ef196670328905c77ef014a865f6835f5c40518055e201b19"},
        ("05", "assets/l05_cupac.webp"): {"task": VIS08A_TASK, "sha256": "8b90bb1771eaaf98d8083f3af0f2fa48e1a0dc6453fcf7bff40b36c96264e400"},
        ("05", "assets/l05_mlrate.png"): {"task": VIS08A_TASK, "sha256": "8aa89f6a3621910ebabb21b4ebab40cd48be2ac62ec916d76112dd2fd77336e9"},
        ("05", "assets/l05_poststrat.webp"): {"task": VIS08A_TASK, "sha256": "7e636681257c4191151b64ccd65b2ccc57325e101b4d92c21cdabd601d5b290f"},
        ("05", "assets/l05_stratified.webp"): {"task": VIS08A_TASK, "sha256": "802d160d682ce3d10608fd99e8460eeaee01050f11981d57f91227c84c404fb9"},
    },
}


def _pinned_vis08a_cells(key: str) -> dict:
    return {rid: rec for (k, rid), rec in PINNED_EDITS_VIS08A["cells"].items() if k == key and rec.get("task") == VIS08A_TASK}


def _pinned_vis08a_deleted(key: str) -> dict:
    return {rid: rec for (k, rid), rec in PINNED_EDITS_VIS08A["deleted"].items() if k == key and rec.get("task") == VIS08A_TASK}


def _vis08a_deleted_shas(rec: dict) -> set:
    """Допустимые нетронутые состояния удалённой ячейки: состояние до задачи (sha256) и база AI-04 (sha256_base)."""
    return {rec["sha256"], rec.get("sha256_base", rec["sha256"])}


def _pinned_vis08a_cell_rec(key: str, i: int, cid) -> dict | None:
    """Запись VIS-08a изменённой ячейки занятия key: по id, без id — «#<базовая позиция>»."""
    return _pinned_vis08a_cells(key).get(cid if cid else f"#{i}")


def _pinned_vis08a_file_rec(key: str, rel: str) -> dict | None:
    rec = PINNED_EDITS_VIS08A["files"].get((key, rel))
    return rec if rec is not None and rec.get("task") == VIS08A_TASK else None


def _vis08a_supersedes(key: str, rid: str, cell: dict) -> bool:
    """True, если ячейка rid в состоянии следующего слоя VIS-08a (точный sha256 `source` из записи)."""
    rec = _pinned_vis08a_cells(key).get(rid)
    return rec is not None and _sha256(_src(cell).encode("utf-8")) == rec["sha256"]


def _pinned_vis08a_deleted_errors(tag: str, key: str, b_nb: dict, h_nb: dict, rel: str) -> list[str]:
    """Записи `deleted` VIS-08a на дереве (пустой список = норма): на базе по записанному индексу стоит именно
    удалённая ячейка (id и sha256 `source` совпадают), а на дереве её нет."""
    errs: list[str] = []
    b_cells, h_ids = b_nb["cells"], [_cell_id(c) for c in h_nb["cells"]]
    proj = _base_pos_cells(h_nb, key)
    for rid, rec in sorted(_pinned_vis08a_deleted(key).items()):
        idx = rec["index"]
        if idx >= len(b_cells):
            errs.append(f"{tag}: запись удаления {rid}: индекс {idx} вне базы")
            continue
        b = b_cells[idx]
        if rid.startswith("#"):
            if _cell_id(b) is not None:
                errs.append(f"{tag}: запись удаления {rid}: базовая ячейка {idx} имеет id {_cell_id(b)!r}")
                continue
        elif _cell_id(b) != rid:
            errs.append(f"{tag}: запись удаления {rid}: базовая ячейка {idx} — {_cell_id(b)!r}")
            continue
        if _sha256(_src(b).encode("utf-8")) not in _vis08a_deleted_shas(rec):
            errs.append(f"{tag}: запись удаления {rid}: source базы не совпадает с зарегистрированным {VIS08A_TASK} (sha256)")
            continue
        if rid.startswith("#"):
            c = proj[idx] if idx < len(proj) else None
            if c is not None and not (_cell_id(c) is None and _sha256(_src(c).encode("utf-8")) in _vis08a_deleted_shas(rec)):
                errs.append(f"{tag}: ячейка {rid} удалена записью {VIS08A_TASK}, но на дереве присутствует с иным содержимым")
        else:
            hits = [c for c in h_nb["cells"] if _cell_id(c) == rid]
            if hits and not (len(hits) == 1 and _sha256(_src(hits[0]).encode("utf-8")) in _vis08a_deleted_shas(rec)):
                errs.append(f"{tag}: ячейка {rid} удалена записью {VIS08A_TASK}, но на дереве присутствует с иным содержимым")
    return errs


def _pinned_vis08a_layer_errors(base: str, head: Path = REPO, later_from: str = LATER_FROM,
                                late_nb: dict | None = None, keys=None) -> list[str]:
    """Защита записи PINNED_EDITS_VIS08A (слой VIS-08a: занятия 01/02/04/05; пустой список = норма):
    (1) запись называет одну задачу VIS-08a и ровно занятия VIS08A_KEYS (в CORE_KEYS, вне ядра ADR 0036);
        коммит задачи — последний коммит, меняющий ноутбук, достижимый из later_from и новее базы, тема — задача;
    (2) запись зарегистрировала ровно состояние коммита: относительно родителя коммит удаляет ровно записанные
        `deleted`-ячейки (на базе они совпадают по id/sha256), меняет `source` только записанных `cells` (sha256 —
        по записи), у записанных ячеек прочие ключи и outputs markdown равны родителю (outputs code-ячеек свободны),
        прочие ячейки и ключи ноутбука — как у родителя; файлы `files` коммит добавляет ровно с записанным sha256;
    (3) запись живая: на дереве каждая записанная ячейка есть и совпадает по sha256 `source`; удалённых нет;
        каждый записанный файл существует, совпадает с sha256 и на базе отсутствует."""
    recs = [*PINNED_EDITS_VIS08A["cells"].values(), *PINNED_EDITS_VIS08A["deleted"].values(),
            *PINNED_EDITS_VIS08A["files"].values()]
    if ({r.get("task") for r in recs} != {VIS08A_TASK}
            or {k for k, _ in PINNED_EDITS_VIS08A["cells"]} | {k for k, _ in PINNED_EDITS_VIS08A["deleted"]}
            | {k for k, _ in PINNED_EDITS_VIS08A["files"]} != set(VIS08A_KEYS)
            or not set(VIS08A_KEYS) <= set(CORE_KEYS) or set(VIS08A_KEYS) & set(ADR_CORE)):
        return [f"VIS-08a: запись обязана называть одну задачу {VIS08A_TASK} и ровно занятия {VIS08A_KEYS}"]
    errs: list[str] = []
    for key in (keys or VIS08A_KEYS):
        rel = _env42b_rel(base, key)
        sha = _later_commit(rel, VIS08A_TASK, later_from)
        if sha is None:
            errs.append(f"{key}: нет коммита задачи {VIS08A_TASK!r}, меняющего ноутбук позже базы (достижимого из {later_from})")
            continue
        sha7 = sha[:7]
        if not _is_ancestor(base, sha):
            errs.append(f"{key}: коммит {sha7} задачи {VIS08A_TASK} не новее базы")
            continue
        subj = _git("log", "-1", "--format=%s", sha).decode("utf-8").strip()
        if not _is_task(subj, VIS08A_TASK):
            errs.append(f"{key}: коммит {sha7} не относится к задаче {VIS08A_TASK} (тема «{subj}»)")
            continue
        p_nb, e_nb = _base_nb(f"{sha}^", rel), _base_nb(sha, rel)
        if late_nb is not None and len(VIS08A_KEYS) == 1:
            e_nb = late_nb
        cells, deleted = _pinned_vis08a_cells(key), _pinned_vis08a_deleted(key)
        files = {r: rec for (k, r), rec in PINNED_EDITS_VIS08A["files"].items() if k == key}
        p_cells, e_cells = p_nb["cells"], e_nb["cells"]
        del_idx = {rec["index"] for rec in deleted.values()}
        for rid, rec in sorted(deleted.items()):
            idx = rec["index"]
            if idx >= len(p_cells) or _sha256(_src(p_cells[idx]).encode("utf-8")) != rec["sha256"]:
                errs.append(f"{key}: запись удаления {rid}: в родителе коммита ячейка не совпадает с {VIS08A_TASK} (sha256)")
        keep = [(i, c) for i, c in enumerate(p_cells) if i not in del_idx]
        if [_cell_id(c) for c in e_cells] != [_cell_id(c) for _, c in keep]:
            errs.append(f"{key}: коммит задачи меняет состав или порядок ячеек сверх записи {VIS08A_TASK}")
        else:
            inserted_idx = {i for i, c in enumerate(p_cells) if _cell_id(c) in INSERTED_CELL_IDS}
            for (p_idx, p), e in zip(keep, e_cells):
                cid = _cell_id(p)
                base_idx = p_idx - sum(1 for x in inserted_idx if x < p_idx)   # позиция на базе без вставленных ячеек слоёв
                rid = cid if cid else f"#{base_idx}"
                rec = cells.get(rid)
                if rec is not None:
                    if _sha256(_src(e).encode("utf-8")) != rec["sha256"]:
                        errs.append(f"{key}: запись {rid}: зарегистрированный sha256 не совпадает с source в коммите задачи {sha7}")
                    if _src(p) == _src(e):
                        errs.append(f"запись {rid} мертва: коммит задачи её не меняет")
                    others = [k for k in sorted(set(p) | set(e)) if k not in ("source", "outputs") and p.get(k) != e.get(k)]
                    if others or (p.get("cell_type") != "code" and p.get("outputs") != e.get("outputs")):
                        errs.append(f"{key}: запись {rid}: коммит меняет её сверх source (и outputs code-ячейки)")
                elif p != e:
                    errs.append(f"({rid}): коммит задачи меняет её вне записи {VIS08A_TASK}")
        if {k: v for k, v in p_nb.items() if k != "cells"} != {k: v for k, v in e_nb.items() if k != "cells"}:
            errs.append(f"{key}: ключ ноутбука изменён")
        folder = _folder(base, key)
        changed = set(_git("show", "--name-only", "--format=", sha).decode("utf-8").splitlines())
        for relf, rec in sorted(files.items()):
            full = f"{folder}/{relf}"
            if full not in changed:
                errs.append(f"{key}: {VIS08A_TASK}: коммит {sha7} не меняет {relf} (запись мертва)")
            elif _sha256(_show_bytes(sha, full)) != rec["sha256"]:
                errs.append(f"{key}: {VIS08A_TASK}: зарегистрированный sha256 не совпадает с содержимым {relf} в коммите задачи {sha7}")
            if full in _ls_tree(base, folder + "/"):
                errs.append(f"{key}: запись {relf} ({VIS08A_TASK}): на базе файл уже есть — запись не новая")
        h_nb = _head_nb(head, rel) if Path(head) == Path(REPO) else _load(_lec_nb(Path(head), base, key))
        b_nb = _base_nb(base, rel)
        for rid, rec in sorted(cells.items()):
            h = _pinned_cell(h_nb, rid, key)
            if h is None:
                errs.append(f"{key}: запись {rid}: ячейки нет на дереве")
            elif _sha256(_src(h).encode("utf-8")) != rec["sha256"] \
                    and _sha256(_src(h).encode("utf-8")) != _vis20_cell_sha(key, rid) \
                    and _sha256(_src(h).encode("utf-8")) != _vis22_cell_sha(key, rid) \
                    and _sha256(_src(h).encode("utf-8")) != _vis25_cell_sha(key, rid) \
                    and _sha256(_src(h).encode("utf-8")) != _vis24_cell_sha(key, rid) \
                    and _sha256(_src(h).encode("utf-8")) != _visgif01_cell_sha(key, rid):
                errs.append(f"{key}: запись {rid}: source на дереве не совпадает с зарегистрированным {VIS08A_TASK} (sha256)")
        errs += _pinned_vis08a_deleted_errors(f"{key}: lecture.ipynb", key, b_nb, h_nb, rel)
        for rid in sorted(deleted):
            if _pinned_cell(h_nb, rid, key) is not None:
                errs.append(f"{key}: запись удаления {rid} ({VIS08A_TASK}) мертва: ячейка на дереве присутствует")
        for relf, rec in sorted(files.items()):
            path = Path(head) / folder / relf
            if not path.is_file():
                errs.append(f"{key}: запись {relf} ({VIS08A_TASK}) мертва: файла на дереве нет")
            elif _sha256(path.read_bytes()) != rec["sha256"]:
                errs.append(f"{key}: запись {relf} ({VIS08A_TASK}): sha256 на дереве не совпадает с зарегистрированным")
    return errs


# GIF-01 (specs/GIF-01.md): откат VIS-92 (Т.4 specs/VIS-08.md) — 4 markdown-ячейки 01/02/04 возвращают
# исходную GIF-разметку (source совпадает с записью слоя ENV-46: GIF-файлы и их пары для тем не менялись).
# Слой нужен, чтобы осознанно допустить это состояние для старшего слоя VIS-08A (его 46 ячеек/4 удаления/
# 18 файлов не меняются): `_pinned_gif01_cell_rec` в `_notebook_errors` (приоритет над VIS-08A/ENV-46 по
# точному sha256) и `_visgif01_cell_sha` в liveness-проверке VIS-08A.
GIF01_TASK = "GIF-01"
GIF01_KEYS = ["01", "02", "04"]
PINNED_EDITS_GIF01 = {
    "cells": {
        ("01", "#44"): {"task": GIF01_TASK, "sha256": "91b4db8aa4ba1fdaece0acab20e6a4924b51bf671f017d6a6564afd884c3e2b5"},
        ("02", "#33"): {"task": GIF01_TASK, "sha256": "c7a6d741f0cd49bb4f45439fee71d67555fdb3d1fb766a9270bb042267e57afb"},
        ("02", "#99"): {"task": GIF01_TASK, "sha256": "9c983e83e6d27bd06c7f67451df9af868294f70b062461583e8249aa1f408a93"},
        ("04", "k4vNwSIhtva4"): {"task": GIF01_TASK, "sha256": "394c953863a2164faa35fa1e1924ec7c99f51e32f64be931c55f2b99f4ac9695"},
    },
}


def _visgif01_cell_rec(key: str, rid: str) -> dict | None:
    """Запись PINNED_EDITS_GIF01['cells'] для ячейки занятия key по id/«#<базовая позиция>» или None."""
    rec = PINNED_EDITS_GIF01["cells"].get((key, rid))
    return rec if rec is not None and rec.get("task") == GIF01_TASK else None


def _visgif01_cell_sha(key: str, rid: str) -> str | None:
    """sha256 source GIF-01 для пересекающейся ячейки (допуск старшему слою VIS-08A) или None."""
    rec = _visgif01_cell_rec(key, rid)
    return rec.get("sha256") if rec is not None else None


def _pinned_gif01_cell_rec(key: str, i: int, cid):
    """Запись PINNED_EDITS_GIF01['cells'] для ячейки базовой позиции i занятия key или None (крюк _notebook_errors):
    ключ — id, для ячейки без id — «#<базовая позиция>» (как VIS-08a)."""
    return PINNED_EDITS_GIF01["cells"].get((key, cid if cid else f"#{i}"))


def _pinned_gif01_layer_errors(base: str, head: Path = REPO, late_nb: dict | None = None) -> list[str]:
    """Защита записи PINNED_EDITS_GIF01 (откат GIF в 4 ячейках 01/02/04) на дереве head (пустой список = норма):
    (1) одна задача GIF-01, занятия ['01','02','04'], ровно 4 существующие ячейки, новых нет; счётчики VIS-08A
        (46+4+18) не изменились;
    (2) каждая записанная ячейка есть на дереве и её source == sha256 записи (исходная GIF-разметка ENV-46);
    (3) outputs/metadata/execution_count записанных ячеек держит критерий 1.
    """
    recs = list(PINNED_EDITS_GIF01["cells"].values())
    if ({r.get("task") for r in recs} != {GIF01_TASK}
            or GIF01_KEYS != ["01", "02", "04"]
            or {k for k, _ in PINNED_EDITS_GIF01["cells"]} != set(GIF01_KEYS)
            or len(PINNED_EDITS_GIF01["cells"]) != 4
            or len(PINNED_EDITS_GIF01.get("new") or {}) != 0):
        return [f"GIF-01: запись обязана называть одну задачу {GIF01_TASK}, занятия {GIF01_KEYS}, "
                f"4 существующие ячейки и 0 новых"]
    if len(PINNED_EDITS_VIS08A["cells"]) != 46 or len(PINNED_EDITS_VIS08A["deleted"]) != 4 \
            or len(PINNED_EDITS_VIS08A["files"]) != 18:
        return ["GIF-01: счётчики слоя VIS-08A (46+4+18) обязаны остаться прежними"]
    errs: list[str] = []
    for key in GIF01_KEYS:
        h_nb = (late_nb or {}).get(key)
        if h_nb is None:
            h_nb = _head_nb(head, _env42b_rel(base, key)) if Path(head) == Path(REPO) else _load(_lec_nb(Path(head), base, key))
        for (k, rid), rec in sorted(PINNED_EDITS_GIF01["cells"].items()):
            if k != key:
                continue
            h = _pinned_cell(h_nb, rid, key)
            if h is None:
                errs.append(f"{k}: запись {rid} ({GIF01_TASK}): ячейки на дереве нет")
                continue
            if _sha256(_src(h).encode("utf-8")) != rec["sha256"]:
                errs.append(f"{k}: запись {rid} ({GIF01_TASK}): source не совпадает с зарегистрированным (sha256)")
    return errs


def _pinned58a_cell_rec(key: str, cid) -> dict | None:
    """Запись PINNED_EDITS_58A для id ячейки занятия key или None (крюк `_notebook_errors`)."""
    rec = PINNED_EDITS_58A.get((key, cid))
    return rec if rec is not None and rec["task"] == ENV58A_TASK else None


def _pinned58a_new_cells(key: str) -> dict:
    """{id новой ячейки: запись} занятия key (запись с якорем `after`)."""
    return {cid: rec for (k, cid), rec in PINNED_EDITS_58A_NEW.items() if k == key}


def _pinned58a_new_cell_errors(tag: str, key: str, h_nb: dict, new: dict) -> list[str]:
    """Записанная новая ячейка ENV-58a на дереве (пустой список = норма): встречается ровно один раз и стоит сразу после
    якоря; тип `code`, `id` и `metadata.id` — её id, счётчик — зарегистрированный (`exec`), `source` — ровно
    зарегистрированный sha256; `outputs` — свободны, как у всякой code-ячейки. Пропавшую новую ячейку критерий 1 не видит
    (дерево выглядит как база и проходит, как прежде) — её ловит защита записи `_pinned58a_layer_errors`."""
    errs: list[str] = []
    ids = [_cell_id(c) for c in h_nb["cells"]]
    for cid, rec in sorted(new.items()):
        if cid not in ids:
            continue
        label = f"{tag}: запись {cid}"
        h = _pinned_cell(h_nb, cid)
        if not _at_anchor(ids, cid, rec["after"]):
            errs.append(f"{label}: новая ячейка встречается {ids.count(cid)} раз(а) или стоит не после {rec['after']}")
            continue
        for k, want in (("cell_type", "code"), ("id", cid), ("metadata", {"id": cid}), ("execution_count", rec["exec"])):
            if h.get(k) != want:
                errs.append(f"{label}: {k} не совпадает с зарегистрированным {ENV58A_TASK}")
        sha_h = _sha256(_src(h).encode("utf-8"))
        if sha_h != rec["sha256"] and not _vis08a_supersedes(key, cid, h):
            errs.append(f"{label}: source не совпадает с зарегистрированным {ENV58A_TASK} (sha256)")
    return errs


def _pinned58a_layer_errors(base: str, head: Path = REPO, later_from: str = LATER_FROM,
                            late_nb: dict | None = None) -> list[str]:
    """Защита записи ENV-58a (слой л02) на дереве head (пустой список = норма):
    (1) запись называет одну задачу ENV-58a и ровно занятие 02; её коммит — последний коммит задачи, меняющий ноутбук,
        достижим из later_from и новее базы, тема — задача записи;
    (2) запись зарегистрировала ровно состояние коммита: относительно родителя коммит меняет `source` только в записанных
        markdown-ячейках (sha256 — по записи) и вставляет ровно записанную новую ячейку после якоря (тип/id/metadata/
        счётчик и sha256 `source` — по записи); прочие ключи ячеек (включая счётчики), порядок и число прочих ячеек и ключи
        ноутбука — как у родителя (`outputs` code-ячеек не сверяются — перевыполнение);
    (3) запись живая: на дереве каждая записанная ячейка отличается от базы и совпадает с записью, новая ячейка есть
        (остальное о ней проверяет критерий 1). late_nb — подмена версии коммита в памяти (детекторы защиты)."""
    key = "02"
    rel = _env42b_rel(base, key)
    if ({r["task"] for r in [*PINNED_EDITS_58A.values(), *PINNED_EDITS_58A_NEW.values()]} != {ENV58A_TASK}
            or {k for k, _ in PINNED_EDITS_58A} | {k for k, _ in PINNED_EDITS_58A_NEW} != {key}):
        return [f"{key}: запись ENV-58a обязана называть одну задачу {ENV58A_TASK} и занятие {key}"]
    sha = _later_commit(rel, ENV58A_TASK, later_from)
    if sha is None:
        return [f"{key}: нет коммита задачи {ENV58A_TASK!r}, меняющего ноутбук позже базы (достижимого из {later_from})"]
    sha7 = sha[:7]
    if not _is_ancestor(base, sha):
        return [f"{key}: коммит {sha7} задачи {ENV58A_TASK} не новее базы"]
    subj = _git("log", "-1", "--format=%s", sha).decode("utf-8").strip()
    if not _is_task(subj, ENV58A_TASK):
        return [f"{key}: коммит {sha7} не относится к задаче {ENV58A_TASK} (тема «{subj}»)"]
    p_nb, e_nb = _base_nb(f"{sha}^", rel), _base_nb(sha, rel)
    if late_nb is not None:
        e_nb = late_nb
    new = _pinned58a_new_cells(key)
    errs: list[str] = []
    e_ids = [_cell_id(c) for c in e_nb["cells"]]
    rest = [c for c in e_nb["cells"] if _cell_id(c) not in new]
    if len(e_nb["cells"]) - len(rest) != len(new) or [_cell_id(c) for c in rest] != [_cell_id(c) for c in p_nb["cells"]]:
        errs.append(f"{key}: коммит задачи меняет состав или порядок ячеек сверх записи (ожидалась ровно одна новая "
                    f"после якоря)")
    else:
        for cid, rec in new.items():
            e = _pinned_cell(e_nb, cid)
            if not _at_anchor(e_ids, cid, rec["after"]):
                errs.append(f"запись {cid}: новая ячейка в коммите задачи стоит не после {rec['after']}")
                continue
            for k, want in (("cell_type", "code"), ("id", cid), ("metadata", {"id": cid}), ("execution_count", rec["exec"])):
                if e.get(k) != want:
                    errs.append(f"запись {cid}: {k} новой ячейки не совпадает с зарегистрированным {ENV58A_TASK}")
            if _sha256(_src(e).encode("utf-8")) != rec["sha256"]:
                errs.append(f"запись {cid}: зарегистрированный sha256 не совпадает с source в коммите задачи {sha7}")
        for p, e in zip(p_nb["cells"], rest):
            cid = _cell_id(p)
            if ([k for k in sorted(set(p) | set(e)) if k not in ("source", "outputs") and p.get(k) != e.get(k)]
                    or (p.get("cell_type") != "code" and p.get("outputs") != e.get("outputs"))):
                errs.append(f"({cid}): коммит задачи меняет её сверх source (и outputs code-ячейки)")
            rec = _pinned58a_cell_rec(key, cid)
            if rec is not None:
                if _src(p) == _src(e):   # как в `_pinned_task_errors`: мертвой записью ведает только коммит задачи
                    errs.append(f"запись {cid} мертва: коммит задачи её не меняет")
                elif _sha256(_src(e).encode("utf-8")) != rec["sha256"]:
                    errs.append(f"запись {cid}: зарегистрированный sha256 не совпадает с source в коммите задачи {sha7}")
            elif p.get("source") != e.get("source"):
                errs.append(f"({cid}): изменена вне записи")
    if {k: v for k, v in p_nb.items() if k != "cells"} != {k: v for k, v in e_nb.items() if k != "cells"}:
        errs.append(f"{key}: ключ ноутбука изменён")
    # дерево: репозиторий целиком (head=REPO) или копия папки лекции (детекторы защиты, как у ENV-43)
    h_nb = _head_nb(head, rel) if Path(head) == Path(REPO) else _load(_lec_nb(Path(head), base, key))
    b_nb = _base_nb(base, rel)
    for (_, cid), rec in PINNED_EDITS_58A.items():
        h, b = _pinned_cell(h_nb, cid), _pinned_cell(b_nb, cid)
        if h is None or b is None:
            errs.append(f"{key}: ячейка записи {cid} нет на дереве или на базе")
        elif _src(h) == _src(b):
            errs.append(f"запись {cid} мертва: дерево совпадает с базой")
        elif _sha256(_src(h).encode("utf-8")) != rec["sha256"]:
            errs.append(f"запись {cid}: source на дереве не совпадает с зарегистрированным {ENV58A_TASK} (sha256)")
    errs += [f"запись {cid}: новой ячейки нет на дереве" for cid in new if _pinned_cell(h_nb, cid) is None]
    return errs


def _pinned_p104_new_cells(key: str) -> dict:
    """{id новой ячейки: запись} занятия key (запись с якорем `after`)."""
    return {cid: rec for (k, cid), rec in PINNED_EDITS_P104_NEW.items() if k == key}


def _pinned_p104_1b_ok(key: str, cid: str, cell: dict) -> bool:
    """True, если новая ячейка P1-04-1 в следующем зарегистрированном состоянии P1-04-1b (точный sha256 `source`)."""
    rec = PINNED_EDITS_P104_1B.get((key, cid))
    return rec is not None and rec.get("task") == P104_1B_TASK \
        and _sha256(_src(cell).encode("utf-8")) == rec["sha256"]


def _pinned_p105_cell_rec(key: str, cid: str) -> dict | None:
    """Запись P1-05-1 следующего состояния ячейки л02 (блок `l02-delta-method` и ячейка 55 `gM_Ap0KwRdda`) или None."""
    rec = PINNED_EDITS_P105.get((key, cid))
    return rec if rec is not None and rec.get("task") == P105_TASK else None


def _pinned_p105_ok(key: str, cid: str, cell: dict) -> bool:
    """True, если ячейка в зарегистрированном состоянии P1-05-1 (точный sha256 `source`)."""
    rec = _pinned_p105_cell_rec(key, cid)
    return rec is not None and _sha256(_src(cell).encode("utf-8")) == rec["sha256"]


def _pinned_p105_7a_ok(key: str, cid: str, cell: dict) -> bool:
    """True, если блок `l02-delta-method` в зарегистрированном состоянии P1-05-7a (точный sha256 `source`)."""
    rec = PINNED_EDITS_P105_7A.get((key, cid))
    return rec is not None and rec.get("task") == P105_7A_TASK \
        and _sha256(_src(cell).encode("utf-8")) == rec["sha256"]


def _pinned_p104_file_rec(key: str, rel: str) -> dict | None:
    """Запись PINNED_EDITS_P104_FILES для файла rel занятия key или None."""
    rec = PINNED_EDITS_P104_FILES.get((key, rel))
    return rec if rec is not None and rec.get("task") == P104_TASK else None


def _pinned_p104_lesson_file_ok(key: str, rel: str, data: bytes) -> bool:
    """Файл занятия — ровно в зарегистрированном состоянии P1-04-1 (следующее звено после ENV-60): README л02."""
    rec = _pinned_p104_file_rec(key, rel)
    return rec is not None and _sha256(data) == rec["sha256"]


def _pinned_p104_new_cell_errors(tag: str, key: str, h_nb: dict, new: dict) -> list[str]:
    """Записанная новая markdown-ячейка P1-04-1 на дереве (пустой список = норма): встречается ровно один раз и стоит
    сразу после якоря; тип `markdown`, top-level `id` и `metadata == {"id": cid}`, `execution_count`/`outputs`
    отсутствуют, `source` — ровно зарегистрированный sha256 состояния P1-04-1 либо следующего зарегистрированного
    состояния P1-04-1b (`_pinned_p104_1b_ok`); ключи только `cell_type`, `id`, `metadata`, `source`.
    Пропавшую новую ячейку критерий 1 не видит — её ловит защита записи `_pinned_p104_layer_errors`."""
    errs: list[str] = []
    ids = [_cell_id(c) for c in h_nb["cells"]]
    for cid, rec in sorted(new.items()):
        if cid not in ids:
            continue
        label = f"{tag}: запись {cid}"
        h = _pinned_cell(h_nb, cid)
        if ids.count(cid) != 1 or not _at_anchor(ids, cid, rec["after"]):
            errs.append(f"{label}: новая ячейка встречается {ids.count(cid)} раз(а) или стоит не после {rec['after']}")
            continue
        for k, want in (("cell_type", "markdown"), ("id", cid), ("metadata", {"id": cid})):
            if h.get(k) != want:
                errs.append(f"{label}: {k} не совпадает с зарегистрированным {P104_TASK}")
        if set(h) != {"cell_type", "id", "metadata", "source"}:
            errs.append(f"{label}: ключи новой markdown-ячейки {sorted(set(h))}")
        sha_h = _sha256(_src(h).encode("utf-8"))
        if sha_h != rec["sha256"] and not _pinned_p104_1b_ok(key, cid, h) \
                and not _pinned_p105_ok(key, cid, h) and not _pinned_p105_7a_ok(key, cid, h):
            errs.append(f"{label}: source не совпадает с зарегистрированным {P104_TASK} (sha256)")
    return errs


def _pinned_p104_layer_errors(base: str, head: Path = REPO, later_from: str = LATER_FROM,
                              late_nb: dict | None = None) -> list[str]:
    """Защита записи P1-04-1 (слой л02) на дереве head (пустой список = норма):
    (1) запись называет одну задачу P1-04-1 и ровно занятие 02; её коммит — последний коммит задачи, меняющий ноутбук,
        достижимый из later_from и новее базы, тема — задача записи;
    (2) запись зарегистрировала ровно состояние коммита: относительно родителя коммит вставляет ровно записанную новую
        markdown-ячейку после якоря (тип/id/metadata, без счётчика и outputs, sha256 `source` — по записи); прочие
        ячейки, их ключи (source, счётчики, outputs, metadata), порядок, число и ключи ноутбука — как у родителя;
    (3) запись живая: на дереве новая ячейка есть (остальное о ней проверяет критерий 1).
    late_nb — подмена версии коммита в памяти (детекторы защиты)."""
    key = "02"
    rel = _env42b_rel(base, key)
    if ({r["task"] for r in PINNED_EDITS_P104_NEW.values()} != {P104_TASK}
            or {k for k, _ in PINNED_EDITS_P104_NEW} != {key}):
        return [f"{key}: запись P1-04-1 обязана называть одну задачу {P104_TASK} и занятие {key}"]
    sha = _later_commit(rel, P104_TASK, later_from)
    if sha is None:
        return [f"{key}: нет коммита задачи {P104_TASK!r}, меняющего ноутбук позже базы (достижимого из {later_from})"]
    sha7 = sha[:7]
    if not _is_ancestor(base, sha):
        return [f"{key}: коммит {sha7} задачи {P104_TASK} не новее базы"]
    subj = _git("log", "-1", "--format=%s", sha).decode("utf-8").strip()
    if not _is_task(subj, P104_TASK):
        return [f"{key}: коммит {sha7} не относится к задаче {P104_TASK} (тема «{subj}»)"]
    p_nb, e_nb = _base_nb(f"{sha}^", rel), _base_nb(sha, rel)
    if late_nb is not None:
        e_nb = late_nb
    new = _pinned_p104_new_cells(key)
    errs: list[str] = []
    e_ids = [_cell_id(c) for c in e_nb["cells"]]
    rest = [c for c in e_nb["cells"] if _cell_id(c) not in new]
    if len(e_nb["cells"]) - len(rest) != len(new) or [_cell_id(c) for c in rest] != [_cell_id(c) for c in p_nb["cells"]]:
        errs.append(f"{key}: коммит задачи меняет состав или порядок ячеек сверх записи (ожидалась ровно одна новая "
                    f"после якоря)")
    else:
        for cid, rec in new.items():
            e = _pinned_cell(e_nb, cid)
            if not _at_anchor(e_ids, cid, rec["after"]):
                errs.append(f"запись {cid}: новая ячейка в коммите задачи стоит не после {rec['after']}")
                continue
            for k, want in (("cell_type", "markdown"), ("id", cid), ("metadata", {"id": cid})):
                if e.get(k) != want:
                    errs.append(f"запись {cid}: {k} новой ячейки не совпадает с зарегистрированным {P104_TASK}")
            if set(e) != {"cell_type", "id", "metadata", "source"}:
                errs.append(f"запись {cid}: ключи новой markdown-ячейки {sorted(set(e))}")
            if _sha256(_src(e).encode("utf-8")) != rec["sha256"]:
                errs.append(f"запись {cid}: зарегистрированный sha256 не совпадает с source в коммите задачи {sha7}")
        for p, e in zip(p_nb["cells"], rest):
            if p != e:
                errs.append(f"({_cell_id(p)}): прочие ячейки и их ключи в коммите задачи должны совпадать с родителем")
    if {k: v for k, v in p_nb.items() if k != "cells"} != {k: v for k, v in e_nb.items() if k != "cells"}:
        errs.append(f"{key}: ключ ноутбука изменён")
    # дерево: репозиторий целиком (head=REPO) или копия папки лекции (детекторы защиты, как у ENV-43)
    h_nb = _head_nb(head, rel) if Path(head) == Path(REPO) else _load(_lec_nb(Path(head), base, key))
    errs += [f"запись {cid}: новой ячейки нет на дереве" for cid in new if _pinned_cell(h_nb, cid) is None]
    for (k, relname), rec in sorted(PINNED_EDITS_P104_FILES.items()):
        if k != key:
            continue
        path = f"{_folder(base, key)}/{relname}"
        if _sha256(_show_bytes(sha, path)) != rec["sha256"]:
            errs.append(f"запись {relname}: зарегистрированный sha256 не совпадает с содержимым в коммите задачи {sha7}")
        if _show_bytes(sha, path) == _show_bytes(f"{sha}^", path):
            errs.append(f"запись {relname} мертва: коммит задачи её не меняет")
        f = Path(head) / path
        if not f.is_file():
            errs.append(f"запись {relname}: файла на дереве нет")
        elif _sha256(f.read_bytes()) != rec["sha256"]:
            errs.append(f"запись {relname}: sha256 на дереве не совпадает с зарегистрированным")
    return errs


# ---------------------------------------------------------------- слой ENV-67 (все занятия критерия 1: раздел «## Источники»)

def _pinned67_cell_rec(key: str, cid) -> dict | None:
    """Запись PINNED_EDITS_67 (изменённая ячейка) для id ячейки занятия key или None (крюк `_notebook_errors`)."""
    rec = PINNED_EDITS_67.get((key, cid))
    return rec if rec is not None and rec["task"] == ENV67_TASK else None


def _pinned67_new_cells(key: str) -> dict:
    """{id новой ячейки: запись} занятия key (запись с якорем `after`)."""
    return {cid: rec for (k, cid), rec in PINNED_EDITS_67_NEW.items() if k == key}


def _pinned67_new_cell_shape(cid: str, rec: dict) -> tuple:
    """Ожидаемые ключи новой markdown-ячейки ENV-67: тип, `id` и `metadata.id`, счётчик записи (у markdown его нет), без outputs."""
    return (("cell_type", "markdown"), ("id", cid), ("metadata", {"id": cid}), ("execution_count", rec["exec"]),
            ("outputs", None))


def _pinned67_new_cell_errors(tag: str, h_nb: dict, new: dict) -> list[str]:
    """Записанная новая ячейка ENV-67 на дереве (пустой список = норма): встречается ровно один раз и стоит сразу после
    якоря (якорь — последняя ячейка базы, поэтому на дереве без чужих вставок ячейка последняя — это проверяет
    test_ENV67/test_env67_pinned_layer_guards); тип markdown, `id` и `metadata.id` — её id, без счётчика и outputs,
    `source` — ровно зарегистрированный sha256. Пропавшую новую ячейку критерий 1 не видит (дерево выглядит как база
    и проходит, как прежде) — её ловит защита записи `_pinned67_layer_errors`; ячейку, вставленную после неё,
    ловит счётчик ячеек (как всякую незарегистрированную)."""
    errs: list[str] = []
    ids = [_cell_id(c) for c in h_nb["cells"]]
    for cid, rec in sorted(new.items()):
        if cid not in ids:
            continue
        label = f"{tag}: запись {cid}"
        h = _pinned_cell(h_nb, cid)
        if ids.count(cid) != 1 or not _at_anchor(ids, cid, rec["after"]):
            errs.append(f"{label}: новая ячейка встречается {ids.count(cid)} раз(а) или стоит не после {rec['after']}")
            continue
        for k, want in _pinned67_new_cell_shape(cid, rec):
            if h.get(k) != want:
                errs.append(f"{label}: {k} не совпадает с зарегистрированным {ENV67_TASK}")
        if _sha256(_src(h).encode("utf-8")) != rec["sha256"]:
            errs.append(f"{label}: source не совпадает с зарегистрированным {ENV67_TASK} (sha256)")
    return errs


def _pinned67_key_errors(base: str, key: str, head: Path, later_from: str, late_nb: dict | None) -> list[str]:
    """Защита записи ENV-67 по одному занятию — пункты (1)–(3) из `_pinned67_layer_errors`."""
    rel = _env42b_rel(base, key)
    new = _pinned67_new_cells(key)
    mod = {cid: rec for (k, cid), rec in PINNED_EDITS_67.items() if k == key}
    sha = _later_commit(rel, ENV67_TASK, later_from)
    if sha is None:
        return [f"{key}: нет коммита задачи {ENV67_TASK!r}, меняющего ноутбук позже базы (достижимого из {later_from})"]
    sha7 = sha[:7]
    if not _is_ancestor(base, sha):
        return [f"{key}: коммит {sha7} задачи {ENV67_TASK} не новее базы"]
    subj = _git("log", "-1", "--format=%s", sha).decode("utf-8").strip()
    if not _is_task(subj, ENV67_TASK):
        return [f"{key}: коммит {sha7} не относится к задаче {ENV67_TASK} (тема «{subj}»)"]
    p_nb, e_nb = _base_nb(f"{sha}^", rel), _base_nb(sha, rel)
    if late_nb is not None:
        e_nb = late_nb
    errs: list[str] = []
    e_ids = [_cell_id(c) for c in e_nb["cells"]]
    rest = [c for c in e_nb["cells"] if _cell_id(c) not in new]
    if len(e_nb["cells"]) - len(rest) != len(new) or [_cell_id(c) for c in rest] != [_cell_id(c) for c in p_nb["cells"]]:
        errs.append(f"{key}: коммит задачи меняет состав или порядок ячеек сверх записи (ожидалась ровно одна новая "
                    f"после якоря)")
    else:
        for cid, rec in new.items():
            e = _pinned_cell(e_nb, cid)
            if not _at_anchor(e_ids, cid, rec["after"]):
                errs.append(f"запись {cid}: новая ячейка в коммите задачи стоит не после {rec['after']}")
                continue
            for k, want in _pinned67_new_cell_shape(cid, rec):
                if e.get(k) != want:
                    errs.append(f"запись {cid}: {k} новой ячейки не совпадает с зарегистрированным {ENV67_TASK}")
            if _sha256(_src(e).encode("utf-8")) != rec["sha256"]:
                errs.append(f"запись {cid}: зарегистрированный sha256 не совпадает с source в коммите задачи {sha7}")
        for p, e in zip(p_nb["cells"], rest):
            cid = _cell_id(p)
            if ([k for k in sorted(set(p) | set(e)) if k not in ("source", "outputs") and p.get(k) != e.get(k)]
                    or (p.get("cell_type") != "code" and p.get("outputs") != e.get("outputs"))):
                errs.append(f"({cid}): коммит задачи меняет её сверх source (и outputs code-ячейки)")
            rec = _pinned67_cell_rec(key, cid)
            if rec is not None:
                if _src(p) == _src(e):   # как в `_pinned_task_errors`: мертвой записью ведает только коммит задачи
                    errs.append(f"запись {cid} мертва: коммит задачи её не меняет")
                elif _sha256(_src(e).encode("utf-8")) != rec["sha256"]:
                    errs.append(f"запись {cid}: зарегистрированный sha256 не совпадает с source в коммите задачи {sha7}")
            elif p.get("source") != e.get("source"):
                errs.append(f"({cid}): изменена вне записи")
    if {k: v for k, v in p_nb.items() if k != "cells"} != {k: v for k, v in e_nb.items() if k != "cells"}:
        errs.append(f"{key}: ключ ноутбука изменён")
    # дерево: репозиторий целиком (head=REPO) или копия папки лекции (детекторы защиты, как у ENV-43)
    h_nb = _head_nb(head, rel) if Path(head) == Path(REPO) else _load(_lec_nb(Path(head), base, key))
    b_nb = _base_nb(base, rel)
    for cid, rec in mod.items():
        h, b = _pinned_cell(h_nb, cid), _pinned_cell(b_nb, cid)
        if h is None or b is None:
            errs.append(f"{key}: ячейка записи {cid} нет на дереве или на базе")
        elif _src(h) == _src(b):
            errs.append(f"запись {cid} мертва: дерево совпадает с базой")
        elif _sha256(_src(h).encode("utf-8")) != rec["sha256"]:
            errs.append(f"запись {cid}: source на дереве не совпадает с зарегистрированным {ENV67_TASK} (sha256)")
    errs += [f"запись {cid}: новой ячейки нет на дереве" for cid in new if _pinned_cell(h_nb, cid) is None]
    return errs


def _pinned67_layer_errors(base: str, head: Path = REPO, later_from: str = LATER_FROM, late_nb: dict | None = None,
                           keys=None) -> list[str]:
    """Защита записи ENV-67 на дереве head (пустой список = норма), по каждому занятию keys (по умолчанию ENV67_KEYS —
    занятия критерия 1):
    (1) записи называют одну задачу ENV-67 и ровно занятия ENV67_KEYS, все — в CORE_KEYS; коммит задачи — последний коммит,
        меняющий ноутбук, достижимый из later_from и новее базы, тема — задача записи;
    (2) запись зарегистрировала ровно состояние коммита: относительно родителя коммит меняет `source` только в записанных
        изменённых ячейках (sha256 — по записи) и вставляет ровно записанную новую ячейку после якоря (тип/id/metadata/
        счётчик/outputs и sha256 `source` — по записи); прочие ключи ячеек (включая счётчики), порядок и число прочих ячеек
        и ключи ноутбука — как у родителя (`outputs` code-ячеек не сверяются — перевыполнение);
    (3) запись живая: на дереве каждая записанная изменённая ячейка отличается от базы и совпадает с записью, новая ячейка
        есть (остальное о ней проверяет критерий 1). late_nb — подмена версии коммита в памяти (детекторы защиты; только
        при одном занятии в keys)."""
    recs = [*PINNED_EDITS_67.values(), *PINNED_EDITS_67_NEW.values()]
    if ({r["task"] for r in recs} != {ENV67_TASK}
            or ENV67_KEYS != sorted({k for k, _ in PINNED_EDITS_67} | {k for k, _ in PINNED_EDITS_67_NEW})
            or not set(ENV67_KEYS) <= set(CORE_KEYS)):
        return [f"ENV-67: запись обязана называть одну задачу {ENV67_TASK} и ровно занятия критерия 1 {ENV67_KEYS}"]
    errs: list[str] = []
    for key in (keys or ENV67_KEYS):
        errs += _pinned67_key_errors(base, key, head, later_from, late_nb if list(keys or []) == [key] else None)
    return errs


def _text_cell_errors(label: str, b: dict, h: dict) -> list[str]:
    """Правило записанной markdown-ячейки (ENV_TEXT_EDITS) относительно базы (пустой список = норма):
    (1) меняется только `source` — любой другой ключ (metadata, outputs, id, …) равен базе;
    (2) текст сверх замены чисел может отличаться свободно, но числа можно только убирать: числа, которого не было
        на базе (метки H_0/H_1 — не числа), нет. Замена чисел проходит и без записи (правило ENV-09)."""
    errs = [f"{label}: {k} изменён" for k in sorted(set(b) | set(h)) if k != "source" and b.get(k) != h.get(k)]
    if NUM.sub("#", _src(b)) != NUM.sub("#", _src(h)):
        new = sorted(_num_set(h) - _num_set(b))
        if new:
            errs.append(f"{label}: добавлены числа {new} (в записанной ячейке числа можно убирать, добавлять нельзя)")
    return errs


def _text_layer_errors(base: str, key: str, rel: str, late_nb: dict | None = None, tree_nb: dict | None = None,
                       later_from: str = LATER_FROM, only: str | None = None) -> list[str]:
    """Защита записи ENV_TEXT_EDITS занятия (пустой список = норма):
    (0) занятие вне ядра ADR 0036 (03/07/12/15/П1/П2 — ядро не редактируется, CLAUDE.md §3.7);
    (1) каждая задача записи называет коммит, меняющий ноутбук, достижимый из later_from и новее базы;
    (2) коммит задачи меняет ноутбук относительно своего родителя ровно в записанных ячейках этой задачи и только их
        source (_text_cell_errors): состав, порядок, id, тип, metadata, outputs и source прочих ячеек — как у родителя;
    (3) запись живая: коммит задачи меняет каждую записанную ячейку, и на дереве записанная markdown-ячейка отличается
        от базы (мёртвую запись удаляют, «на всякий случай» не пишут).
    late_nb / tree_nb — подмена версии слоя / дерева в памяти (детекторы защиты); late_nb относится к задаче only
    (версия одного коммита подменяют только в его задаче)."""
    if key in ADR_CORE:
        return [f"{key}: слой текстовых правок нельзя регистрировать в ядре ADR 0036"]
    rec: dict[str, str] = {cid: task for (k, cid), task in ENV_TEXT_EDITS.items() if k == key}
    errors: list[str] = []
    for task in sorted(set(rec.values())):
        if only is not None and task != only:
            continue
        ids = sorted(cid for cid, t in rec.items() if t == task)
        sha = _later_commit(rel, task, later_from)
        if sha is None or not _is_ancestor(base, sha):
            errors.append(f"{key}: нет коммита задачи {task!r}, меняющего ноутбук позже базы (достижимого из {later_from})")
            continue
        p_nb = _base_nb(f"{sha}^", rel)
        l_nb = late_nb if late_nb is not None else _base_nb(sha, rel)
        errors += [f"{key}: {task}: ключ ноутбука {k!r} изменён" for k in sorted(set(p_nb) | set(l_nb))
                   if k != "cells" and p_nb.get(k) != l_nb.get(k)]
        if len(p_nb["cells"]) != len(l_nb["cells"]):
            errors.append(f"{key}: {task}: число ячеек изменено: {len(p_nb['cells'])} -> {len(l_nb['cells'])}")
        touched = set()
        for p, l in zip(p_nb["cells"], l_nb["cells"]):
            cid = _cell_id(p)
            if p == l:
                continue
            touched.add(cid)
            if not (cid in ids and p.get("cell_type") == l.get("cell_type") == "markdown"):
                errors.append(f"{key}: {task}: ячейка {cid}: слой меняет больше, чем source записанной markdown-ячейки")
            else:
                errors += [f"{key}: {task}: {e}" for e in _text_cell_errors(f"ячейка {cid}", p, l)]
        errors += [f"{key}: {task}: запись {cid} мертва: коммит задачи ячейку не меняет"
                   for cid in sorted(set(ids) - touched)]
    t_by, b_by = _by_cid(tree_nb if tree_nb is not None else _head_nb(REPO, rel)), _by_cid(_base_nb(base, rel))
    for cid in sorted(rec):
        b, t = b_by.get(cid), t_by.get(cid)
        if b is None or t is None or t.get("cell_type") != "markdown" or b.get("cell_type") != "markdown":
            errors.append(f"{key}: запись {cid} ({rec[cid]}): ячейка на дереве или на базе не найдена либо не markdown")
        elif _src(t) == _src(b):
            errors.append(f"{key}: запись {cid} ({rec[cid]}) мертва: ячейка на дереве не отличается от базы")
    return errors


def _by_id(nb: dict) -> dict:
    return {c.get("id"): c for c in nb["cells"]}


def _n_seed(cell: dict) -> int:
    """Число строк `SEED = <целое>` в code-ячейке."""
    return sum(bool(SEED_LINE_RE.match(ln.rstrip("\r\n"))) for ln in _src_lines(cell) or [])


def calc_cells_errors(base: str, head: Path, keys=CALC_KEYS, later_from: str = LATER_FROM) -> list[str]:
    """Критерий 4 (INV-13 (1), редакция ENV-09e): базовые code-ячейки П3/П4 сохранены по `id` — тип, порядок,
    source, metadata (включая тег solution), а также `outputs`/`execution_count`: всё строго равно эффективной
    ячейке (база + слой ENV-09 по LATER_EDITS). Правка ячейки сверх того — красная. Запись по ожидаемому содержимому
    (`_pinned_calc_source_errors`): source базовой code-ячейки записи ENV-37c (PINNED_EDITS_37C) или ENV-37d
    (PINNED_EDITS_37D, П3) принимается только в зарегистрированном состоянии (sha256); иная правка этой ячейки —
    красная сообщением правила записи. ENV-37d (П3): эффективная версия — ноутбук коммита записи (`_effective_nb`,
    перевыполнение на новых данных): outputs, счётчики и metadata сравниваются строго с ним, как прежде с базой.
    ENV-37c: `outputs` записанной code-ячейки — по правилу ENV-09, а перевыполнение ENV-37c допускает сдвиг счётчиков
    исполнения: у ячейки перевыполнения (`exec`) `outputs` сравниваются без `execution_count`, а сам счётчик —
    только с зарегистрированным (`_pinned37c_exec_ok`); всё остальное — строго, как прежде."""
    errors = []
    for key in keys:
        rel = f"{_folder(base, key)}/practice.ipynb"
        b_nb, h_nb = _base_nb(base, rel), _head_nb(head, rel)
        e_by_id = _by_id(_effective_nb(base, key, rel, later_from))
        for side, nb in (("база", b_nb), ("дерево", h_nb)):
            ids = [c.get("id") for c in nb["cells"]]
            dup = [i for i, n in Counter(ids).items() if n > 1 or i is None]
            if dup:
                errors.append(f"{key}: id не уникальны/отсутствуют ({side}): {dup}")
        h_by_id = {c.get("id"): c for c in h_nb["cells"]}
        present = []
        for c in _code_cells(b_nb):
            cid = c.get("id")
            h = h_by_id.get(cid)
            if h is None:
                errors.append(f"{key}: ячейка {cid}: missing")
                continue
            if h["cell_type"] != "code":
                errors.append(f"{key}: ячейка {cid}: missing (тип {h['cell_type']})")
                continue
            present.append(cid)
            e = e_by_id.get(cid)          # норма: база + слой; слой, удаливший базовую code-ячейку, — ошибка защиты записи
            e = e if e is not None and e["cell_type"] == "code" else c
            pinned37c = _pinned37c_cell_rec(key, cid)
            for k in sorted(set(c) | set(h)):
                if k == "id" or h.get(k) == e.get(k):
                    continue
                if k == "source":
                    errors += [f"{key}: ячейка {cid}: {m}"
                               for m in _pinned_calc_source_errors(key, cid, _src(h), _src(e))]
                elif k == "outputs":
                    if pinned37c is not None and _sha256(_src(h).encode("utf-8")) == pinned37c["sha256"]:
                        continue      # ENV-37c: у записанной code-ячейки outputs — по правилу ENV-09 (как в критерии 1)
                    if _pinned37c_exec_rec(key, cid) is not None \
                            and _without_counters(h.get("outputs")) == _without_counters(e.get("outputs")):
                        continue      # ENV-37c: перевыполнение сдвинуло только счётчики исполнения
                    errors.append(f"{key}: ячейка {cid}: outputs изменены")
                elif k == "execution_count" and _pinned37c_exec_ok(key, cid, h.get("execution_count"),
                                                                   pinned=pinned37c is not None):
                    continue          # ENV-37c: счётчик перевыполнения — ровно зарегистрированный (см. docstring)
                elif k == "metadata":
                    errors.append(f"{key}: ячейка {cid}: tag solution изменён" if _is_solution(h) != _is_solution(c)
                                  else f"{key}: ячейка {cid}: metadata изменён")
                else:
                    errors.append(f"{key}: ячейка {cid}: {k} изменён")
        base_order = [c.get("id") for c in _code_cells(b_nb) if c.get("id") in present]
        head_order = [c.get("id") for c in h_nb["cells"] if c.get("id") in set(present) and c["cell_type"] == "code"]
        if base_order != head_order:
            errors.append(f"{key}: order: порядок базовых code-ячеек изменён")
    return errors


def _later_edit_errors(base: str, key: str, rel: str, late_nb: dict | None = None,
                       task: str | None = None, later_from: str = LATER_FROM) -> list[str]:
    """Защита записи LATER_EDITS занятия (пустой список = норма):
    (1) запись называет задачу, чей коммит — самый поздний в цепочке ENV-09a…e, меняющий ноутбук, и новее базы;
    (2) слой меняет в базовых code-ячейках только `outputs`/`execution_count` и — если строки SEED не было ни в одной
        code-ячейке базы — добавляет ровно одну строку `SEED = <целое>` в первую code-ячейку (specs/ENV-09, блок e;
        в П3 она уже была — дубль запрещён); базовую code-ячейку не удаляет и не переучитывает;
    (3) запись живая: без неё HEAD отличался бы от базы (мёртвую запись удаляют, «на всякий случай» не пишут).
    late_nb — подмена версии слоя в памяти (детекторы защиты)."""
    task = task or LATER_EDITS[key]
    sha = _later_commit(rel, task, later_from)
    if sha is None or not _is_ancestor(base, sha):
        return [f"{key}: нет коммита задачи {task!r}, меняющего ноутбук позже базы (достижимого из {later_from})"]
    errors = []
    if _chain_commit(rel, task, later_from) != sha:
        errors.append(f"{key}: запись называет {task!r}, а последнее изменение сделал "
                      f"{(_chain_commit(rel, task, later_from) or 'нет коммита')[:7]}")
    b_nb = _base_nb(base, rel)
    e_by_id = _by_id(late_nb if late_nb is not None else _base_nb(sha, rel))
    base_has_seed = any(SEED_LINE_RE.match(ln.rstrip("\r\n")) for c in _code_cells(b_nb) for ln in _src_lines(c) or [])
    live = False
    for first, c in enumerate(_code_cells(b_nb)):
        cid, e = c.get("id"), e_by_id.get(c.get("id"))
        if e is None or e["cell_type"] != "code":
            errors.append(f"{key}: {task} удаляет базовую code-ячейку {cid} или меняет её тип")
            continue
        for k in sorted(set(c) | set(e)):
            if k in CALC_LATER_KEYS:
                live = live or c.get(k) != e.get(k)
            elif k == "source":
                live = live or c.get(k) != e.get(k)
                src_errs = _code_source_errors(c, e, first == 0, seed_calls=False)
                if base_has_seed and _n_seed(c) != _n_seed(e):
                    src_errs.append("source: строка SEED добавлена, а на базе она уже есть — дубль запрещён "
                                    "(specs/ENV-09, блок e)")
                errors += [f"{key}: {task}: ячейка {cid}: {m}" for m in src_errs]
            elif k != "id" and c.get(k) != e.get(k):
                errors.append(f"{key}: {task} меняет не только {'/'.join(CALC_LATER_KEYS)} и строку SEED — "
                              f"ячейка {cid}, ключ {k!r}")
    if not errors and not live:
        errors.append(f"{key}: запись {task!r} мертва — версия слоя совпадает с базой")
    return errors


def csv_readme_errors(base: str, head: Path, keys=CALC_KEYS) -> list[str]:
    """Критерий 5а: *.csv в data/ и README П3/П4 равны базе (множество и содержимое). Запись по ожидаемому содержимому:
    файл записи PINNED_EDITS_37C (ENV-37c) или PINNED_EDITS_37D (ENV-37d) занятия принимается ещё и в зарегистрированном
    состоянии (`_pinned_calc_file_errors`), в том числе как новый файл, которого на базе нет, и README занятия записи
    ENV-37d — тоже только по sha256; CSV, удалённый по записи `deleted` ENV-37d, не считается удалённым (его
    возвращение на дерево ловит `_pinned37d_layer_errors`: с базой он равен, критерий его не видит); прочие CSV,
    README и набор файлов — как раньше."""
    errors = []
    files = worktree_files(head)
    for key in keys:
        folder = _folder(base, key)
        deleted = {f"{folder}/{rel}" for rel in _pinned37d_deleted(key)}
        b_csv = {p: o for p, o in _ls_tree(base, f"{folder}/data/").items() if p.lower().endswith(".csv")}
        h_csv = [f for f in files if f.startswith(f"{folder}/data/") and f.lower().endswith(".csv")]
        for p, oid in b_csv.items():
            if p not in h_csv:
                if p not in deleted:
                    errors.append(f"{key}: csv удалён: {p}")
            elif _blob_oid(_head_bytes(head, p)) != oid:
                errors += _pinned_calc_file_errors(key, folder, p, _head_bytes(head, p), "csv изменён")
        for p in h_csv:
            if p not in b_csv:
                errors += _pinned_calc_file_errors(key, folder, p, _head_bytes(head, p), "новый csv")
        readme = f"{folder}/README.md"
        readme_b = _head_bytes(head, readme) if readme in files else None
        if readme_b is None:
            errors.append(f"{key}: README удалён")
        elif _blob_oid(readme_b) != _ls_tree(base, readme)[readme]:
            errors += _pinned_calc_file_errors(key, folder, readme, readme_b, "README изменён")
    return errors


def _is_main(node: ast.stmt) -> bool:
    return (isinstance(node, ast.If) and isinstance(node.test, ast.Compare)
            and isinstance(node.test.left, ast.Name) and node.test.left.id == "__name__"
            and len(node.test.comparators) == 1 and isinstance(node.test.comparators[0], ast.Constant)
            and node.test.comparators[0].value == "__main__")


def _dump(node: ast.AST) -> str:
    return ast.dump(node, include_attributes=False)


def _target_names(t: ast.AST) -> list[str]:
    if isinstance(t, ast.Name):
        return [t.id]
    if isinstance(t, (ast.Tuple, ast.List)):
        return [n for e in t.elts for n in _target_names(e)]
    if isinstance(t, ast.Starred):
        return _target_names(t.value)
    return []


def _bound_names(node: ast.stmt) -> list[str]:
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return [node.name]
    if isinstance(node, ast.Assign):
        return [n for t in node.targets for n in _target_names(t)]
    if isinstance(node, (ast.AnnAssign, ast.AugAssign)):
        return _target_names(node.target)
    if isinstance(node, ast.For):
        return _target_names(node.target)
    if isinstance(node, ast.Import):
        return [(a.asname or a.name.split(".")[0]) for a in node.names]
    if isinstance(node, ast.ImportFrom):
        return [(a.asname or a.name) for a in node.names]
    return []


def _split_module(src: str):
    tree = ast.parse(src)
    body = list(tree.body)
    if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) \
            and isinstance(body[0].value.value, str):
        body = body[1:]                                   # docstring модуля игнорируется
    mains = [n for n in body if _is_main(n)]
    others = [n for n in body if not _is_main(n)]
    return others, mains


def generator_ast_errors_src(base_src: str, head_src: str, label: str = "") -> list[str]:
    """Правило AST (критерий 5б) на двух исходниках."""
    errors = []
    b_others, b_mains = _split_module(base_src)
    h_others, h_mains = _split_module(head_src)
    h_count = Counter(_dump(n) for n in h_others)
    for n, cnt in Counter(_dump(n) for n in b_others).items():
        if h_count[n] < cnt:
            errors.append(f"{label}: узел базы изменён или удалён: {n[:90]}")
    b_names = Counter(nm for n in b_others for nm in _bound_names(n))
    h_names = Counter(nm for n in h_others for nm in _bound_names(n))
    for nm, cnt in b_names.items():
        if h_names[nm] != cnt:
            errors.append(f"{label}: имя {nm!r} связано {h_names[nm]} раз(а) вместо {cnt}")
    if len(b_mains) != 1:
        errors.append(f"{label}: на базе блоков __main__: {len(b_mains)} (ожидался 1)")
    elif len(h_mains) != 1:
        errors.append(f"{label}: в дереве блоков __main__: {len(h_mains)} (ожидался 1)")
    else:
        bm, hm = b_mains[0], h_mains[0]
        if hm.orelse or bm.orelse:
            errors.append(f"{label}: __main__ имеет else")
        b_body = [_dump(s) for s in bm.body]
        h_body = [_dump(s) for s in hm.body]
        if h_body[:len(b_body)] != b_body:
            errors.append(f"{label}: тело __main__ не начинается с тела базы")
    return errors


def generator_ast_errors(base: str, head: Path, keys=CALC_KEYS) -> list[str]:
    """Критерий 5б: правило AST для генератора занятия. ENV-37c: генератор П4 зарегистрирован целиком по sha256
    содержимого (PINNED_EDITS_37C) — зарегистрированное состояние правило AST не проверяет (sha256 строже), нетронутая
    копия базы проходит как прежде, а любое иное состояние краснеет и правилом AST, и сообщением записи; он пишет
    схему practice-data/1 и манифест. ENV-37d (П3): генератор заменён (`PINNED_GENERATORS_37D`, на базе его нет);
    пока новый генератор есть на дереве, правило — только зарегистрированный sha256 (правило AST к паре «прочий
    генератор базы ↔ новый» неприменимо); дерево со старым генератором базы (`GENERATORS`, нового нет) проверяется
    правилом AST, как прежде."""
    errors = []
    files = worktree_files(head)
    for key in keys:
        folder = _folder(base, key)
        rel = f"{folder}/{GENERATORS[key]}"
        rec = _pinned37c_file_rec(key, rel[len(folder) + 1:])
        new_rel = f"{folder}/{PINNED_GENERATORS_37D[key]}" if key in PINNED_GENERATORS_37D else None
        if new_rel is not None and new_rel in files:
            rel, rec = new_rel, _pinned37d_file_rec(key, PINNED_GENERATORS_37D[key])
            h_bytes = _head_bytes(head, rel)
            if rec is not None and _sha256(h_bytes) == rec["sha256"]:
                continue   # зарегистрированное состояние слоя
            errors.append(f"{key}: {Path(rel).name} не совпадает с зарегистрированным "
                          f"{rec['task'] if rec is not None else ENV37D_TASK} (sha256)")
            continue
        h_bytes = _head_bytes(head, rel)
        if rec is not None and (_sha256(h_bytes) == rec["sha256"] or h_bytes == _show_bytes(base, rel)):
            continue   # записанное состояние слоя либо нетронутая копия базы
        errors += generator_ast_errors_src(_show_bytes(base, rel).decode("utf-8"), h_bytes.decode("utf-8"), key)
        if rec is not None:
            errors.append(f"{key}: {Path(rel).name} не совпадает с зарегистрированным {rec['task']} (sha256)")
    return errors


def generator_run_errors_p4(base: str, head: Path, work: Path, timeout: int = 300) -> list[str]:
    """Критерий 5в, П4: оба генератора в своих папках дают одинаковый CSV, равный закоммиченному на базе.
    ENV-37c: генератор П4 зарегистрирован целиком (PINNED_EDITS_37C) и пишет схему practice-data/1 — рядом с ним
    в каталог прогона кладутся `env/schema.py` и `env/schema_convert.py` (генератор импортирует их из `env/`;
    `-I` для него заменён на `-s -E`, иначе каталог скрипта не попадает в `sys.path`), а результат сверяется
    с зарегистрированными файлами `data/` — `hotdeals_ab.csv`, `truth.csv`, `manifest.json` (воспроизводимость
    зарегистрированного состояния, а не базы). Незарегистрированная копия генератора проверяется, как прежде."""
    folder = _folder(base, "П4")
    rel = f"{folder}/{GENERATORS['П4']}"
    csv_rel = f"{folder}/data/hotdeals_ab.csv"
    rec_gen = _pinned37c_file_rec("П4", GENERATORS["П4"])
    registered = rec_gen is not None and _sha256(_head_bytes(head, rel)) == rec_gen["sha256"]
    dirs = {"base": work / "base", "head": work / "head"}
    for d in dirs.values():
        d.mkdir(parents=True, exist_ok=True)
    (dirs["base"] / "generate_data.py").write_bytes(_show_bytes(base, rel))
    (dirs["head"] / "generate_data.py").write_bytes(_head_bytes(head, rel))
    if registered:                     # генератор схемы: рядом — модули env/, которые он импортирует
        for name in ("schema.py", "schema_convert.py"):
            (dirs["head"] / name).write_bytes((REPO / "env" / name).read_bytes())
    errors, out = [], {}
    for side, d in dirs.items():
        args = [sys.executable, "-s", "-E", "generate_data.py"] if side == "head" and registered \
            else [sys.executable, "-I", "generate_data.py"]
        p = subprocess.run(args, cwd=d, capture_output=True, timeout=timeout)
        if p.returncode != 0:
            errors.append(f"П4: генератор ({side}) упал: {p.stderr.decode('utf-8', 'replace')[-300:]}")
            continue
        out[side] = (d / "hotdeals_ab.csv").read_bytes()
    committed = _show_bytes(base, csv_rel)
    if "base" in out and out["base"] != committed:
        errors.append("П4: STOP: базовый генератор не воспроизводит закоммиченный CSV (окружение)")
    if registered and "head" in out:
        for name in ("hotdeals_ab.csv", "truth.csv", "manifest.json"):
            rec = _pinned37c_file_rec("П4", f"data/{name}")
            produced = dirs["head"] / name
            if rec is None or not produced.is_file():
                errors.append(f"П4: генератор рабочего дерева не создал data/{name}")
            elif _sha256(produced.read_bytes()) != rec["sha256"]:
                errors.append(f"П4: CSV генератора рабочего дерева отличается от зарегистрированного "
                              f"ENV-37c data/{name} (sha256)")
    else:
        if "base" in out and "head" in out and out["base"] != out["head"]:
            errors.append("П4: CSV генератора рабочего дерева отличается от CSV базового генератора")
        if "head" in out and out["head"] != committed:
            errors.append("П4: CSV генератора рабочего дерева отличается от закоммиченного на базе")
    return errors


_P3_GUARD = textwrap.dedent('''
    import sys, types, socket
    sys.dont_write_bytecode = True

    # DL-05 (1): сеть запрещена: socket.socket подменён, kagglehub — заглушка, обращение к которой падает.
    class _NoSocket:
        def __init__(self, *a, **k):
            raise RuntimeError("socket.socket: сетевой вызов запрещён")
    socket.socket = _NoSocket
    stub = types.ModuleType("kagglehub")
    def _no_network(*a, **k):
        raise RuntimeError("kagglehub.dataset_download вызван: сетевой вызов запрещён")
    stub.dataset_download = _no_network
    sys.modules["kagglehub"] = stub
    try:                                   # проверка, что подмена реально стоит
        socket.socket()
    except RuntimeError:
        pass
    else:
        raise SystemExit("подмена socket.socket не действует")
    assert sys.modules["kagglehub"] is stub
''')

_P3_RUNNER = _P3_GUARD + textwrap.dedent('''
    import importlib.util
    import numpy as np, pandas as pd

    def synthetic_panel():
        weeks = pd.date_range("2013-01-07", "2015-07-20", freq="7D", name="week")
        stores = np.arange(1, 301)
        rng = np.random.default_rng(12345)
        revenue = pd.DataFrame(np.exp(rng.normal(10, 0.3, (len(weeks), len(stores)))),
                               index=weeks, columns=pd.Index(stores, name="Store"))
        kinds = ["a", "a", "b", "c", "d"]
        info = pd.DataFrame({"StoreType": [kinds[i % 5] for i in range(len(stores))]},
                            index=pd.Index(stores, name="Store"))
        return revenue, info

    for name, path, out in (("gen_base", sys.argv[1], sys.argv[3]), ("gen_head", sys.argv[2], sys.argv[4])):
        spec = importlib.util.spec_from_file_location(name, path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        mod.weekly_panel = synthetic_panel
        table = mod.generate()
        # DL-05 (2): панель покрывает все ветки generate (явный перечень случаев)
        assert table["in_pool"].sum() == mod.POOL_FORMAT_A + mod.POOL_OTHER, "пул: оба формата заполнены"
        assert table["business_list"].sum() == mod.BUSINESS_SIZE, "список директора полон"
        assert table["stockout_if_treated"].sum() == int((mod.POOL_FORMAT_A + mod.POOL_OTHER) * mod.STOCKOUT_SHARE)
        assert ((table["in_pool"] == 1) & (table["business_list"] == 1)).sum() == 0, "пул и список не пересекаются"
        assert table["traffic_uplift"].nunique() > 1 and table["check_uplift"].nunique() > 1
        weeks = synthetic_panel()[0].index
        wave = pd.Timestamp(mod.WAVE1_START)
        for label, lo, hi in (("summer", "2013-07-01", "2013-09-02"), ("spring", "2013-03-04", "2013-05-06"),
                              ("pre", wave - pd.Timedelta(weeks=mod.PRE_WEEKS), wave)):
            assert ((weeks >= lo) & (weeks < hi)).sum() > 0, "окно " + label + " пусто"
        fmt = synthetic_panel()[1]["StoreType"].reindex(table["store"]).to_numpy() == "a"
        assert fmt.any() and (~fmt).any(), "нужны магазины формата a и остальных"
        assert table.loc[fmt, "check_uplift"].mean() > table.loc[~fmt, "check_uplift"].mean(), "обе группы check_uplift"
        table.to_csv(out, index=False)
''')


_BRANCH_NODES = (ast.If, ast.IfExp, ast.For, ast.While, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)


def p3_branching_errors_src(src: str, label: str) -> list[str]:
    """DL-05 (2): синтетическая панель покрывает `generate` П3, пока в ней нет ветвлений и циклов.

    Появление If/IfExp/For/While/comprehension в `generate` делает вывод «панель покрывает все ветки» недействительным."""
    errors = []
    for node in ast.parse(src).body:
        if isinstance(node, ast.FunctionDef) and node.name == "generate":
            for sub in ast.walk(node):
                if isinstance(sub, _BRANCH_NODES):
                    errors.append(f"{label}: в generate П3 появилось {type(sub).__name__} (строка {sub.lineno}): "
                                  "расширьте перечень покрытия синтетической панели")
    return errors


def _p3_registered_generator_errors(head: Path, folder: str, work: Path, timeout: int) -> list[str]:
    """Критерий 5в, П3, ENV-37d: воспроизводимость зарегистрированного состояния. Генератор записи
    (`PINNED_GENERATORS_37D`) проходит только с зарегистрированным sha256; тогда он один раз запускается в изолированном
    каталоге (`-s -E`; рядом — `env/schema.py`, который он импортирует; `--out` — каталог прогона, иначе генератор
    пишет в свою папку) и четыре файла результата (`PINNED_GENERATOR_OUTPUTS_37D`) сверяются с записью по sha256."""
    gen = PINNED_GENERATORS_37D["П3"]
    rel = f"{folder}/{gen}"
    rec_gen = _pinned37d_file_rec("П3", gen)
    h_bytes = _head_bytes(head, rel)
    if rec_gen is None or _sha256(h_bytes) != rec_gen["sha256"]:
        return [f"П3: {Path(gen).name} не совпадает с зарегистрированным {ENV37D_TASK} (sha256)"]
    d, out = work / "head", (work / "out").resolve()   # out — абсолютный: генератор пишёт относительно cwd прогона
    for q in (d, out):
        if q.exists():
            shutil.rmtree(q)
        q.mkdir(parents=True)
    (d / Path(gen).name).write_bytes(h_bytes)
    (d / "schema.py").write_bytes((REPO / "env" / "schema.py").read_bytes())
    p = subprocess.run([sys.executable, "-s", "-E", Path(gen).name, "--out", str(out)], cwd=d,
                       capture_output=True, timeout=timeout)
    if p.returncode != 0:
        return [f"П3: генератор записи упал: {p.stderr.decode('utf-8', 'replace')[-400:]}"]
    errors = []
    names = {Path(r).name for r in PINNED_GENERATOR_OUTPUTS_37D}
    for r in PINNED_GENERATOR_OUTPUTS_37D:
        rec = _pinned37d_file_rec("П3", r)
        produced = out / Path(r).name
        if rec is None or not produced.is_file():
            errors.append(f"П3: генератор записи не создал {r}")
        elif _sha256(produced.read_bytes()) != rec["sha256"]:
            errors.append(f"П3: файл {r}, полученный генератором записи, отличается от зарегистрированного "
                          f"{ENV37D_TASK} (sha256)")
    extra = sorted(q.name for q in out.iterdir() if q.name not in names)
    if extra:
        errors.append(f"П3: генератор записи создал файлы вне записи: {extra}")
    return errors


def generator_run_errors_p3(base: str, head: Path, work: Path, timeout: int = 300) -> list[str]:
    """Критерий 5в, П3 (DL-05).

    ENV-37d: на дереве генератор записи (`PINNED_GENERATORS_37D`, `data/generate_data.py`; на базе его нет) —
    воспроизводимость зарегистрированного состояния (`_p3_registered_generator_errors`): один запуск в изолированном
    каталоге с `--out`, четыре файла — по sha256 записи. Иначе (дерево со старым генератором базы) — эквивалентность
    базы и HEAD на синтетической панели.

    Это НЕ проверка воспроизводимости прежнего П3 (реальные данные Rossmann недоступны без сети): `weekly_panel` обоих
    модулей подменён одной детерминированной панелью, `kagglehub` — заглушка без сети; `to_csv` равны побайтно.
    Панель покрывает все ветки `generate`: 300 магазинов, форматы a/b/c/d (a — 120), в `rest` хватает форматов
    a (>= 60) и не-a (>= 20) для пула, 40 магазинов списка директора, 1/3 пула в stockout (проверяется в запуске)."""
    folder = _folder(base, "П3")
    if f"{folder}/{PINNED_GENERATORS_37D['П3']}" in worktree_files(head):
        return _p3_registered_generator_errors(head, folder, work, timeout)
    rel = f"{folder}/{GENERATORS['П3']}"
    br = (p3_branching_errors_src(_show_bytes(base, rel).decode("utf-8"), "база")
          + p3_branching_errors_src(_head_bytes(head, rel).decode("utf-8"), "дерево"))
    if br:
        return br
    work.mkdir(parents=True, exist_ok=True)
    (work / "gen_base_src.py").write_bytes(_show_bytes(base, rel))
    (work / "gen_head_src.py").write_bytes(_head_bytes(head, rel))
    (work / "runner.py").write_text(_P3_RUNNER, encoding="utf-8")
    args = [str(work / "gen_base_src.py"), str(work / "gen_head_src.py"), str(work / "base.csv"), str(work / "head.csv")]
    p = subprocess.run([sys.executable, "-I", str(work / "runner.py"), *args], cwd=work, capture_output=True, timeout=timeout)
    if p.returncode != 0:
        return [f"П3: запуск с синтетической панелью упал: {p.stderr.decode('utf-8', 'replace')[-400:]}"]
    if (work / "base.csv").read_bytes() != (work / "head.csv").read_bytes():
        return ["П3: нет эквивалентности базы и HEAD на синтетической панели: generate() даёт другой CSV"]
    return []


def hours_errors(base: str, head: Path) -> list[str]:
    """Критерий 6 (INV-8): blob tests/hours_canon.py в дереве = blob на базе, либо (слои ENV-56a и ENV-60, записи
    `PINNED_EDITS_56A["repo"]` / `PINNED_EDITS_60["repo"]`) содержимое совпадает с зарегистрированным sha256; живость
    записей — `_pinned56a_layer_errors` и `_pinned60_layer_errors`."""
    want = _git("rev-parse", f"{base}:{HOURS_CANON}").decode().strip()
    f = Path(head) / HOURS_CANON
    if not f.is_file():
        return [f"{HOURS_CANON} отсутствует"]
    data = f.read_bytes()
    if _blob_oid(data) != want and not _pinned56a_repo_file_ok(HOURS_CANON, data) \
            and not _pinned60_repo_file_ok(HOURS_CANON, data):
        return [f"{HOURS_CANON} изменён относительно базы"]
    return []


# ---------------------------------------------------------------- тесты на рабочем дереве

@pytest.fixture(scope="module")
def base():
    return resolve_base()


def _fmt(errors):
    return "\n".join(errors)


def test_inv_1_core_bytes_equal_base(base):
    """AI04-INV-1 (редакция ENV-09e, ADR 0036 D8): 01–08, П1, П2 отличаются от базы только разрешённым
    перевыполнением — outputs, строка SEED в первой code-ячейке, числа markdown (вне ядра ADR — ещё явный сид вызова);
    metadata, состав ячеек и прочие файлы — как на базе, новых файлов нет. ENV-29d: в записанных ENV_TEXT_EDITS
    markdown-ячейках л02/л08 текст отличается от базы (слой ENV-29a/ENV-29d), живость записи — test_env29d_text_layer_guards."""
    errs = core_files_errors(base, REPO)
    assert not errs, _fmt(errs)


def test_inv_1_stopwords_absent(base):
    """AI04-INV-1: стоп-слова отсутствуют в ядре на базе и в дереве."""
    errs = stopword_errors(base, REPO)
    assert not errs, _fmt(errs)


def test_inv_2_solution_assert_not_decreased(base):
    """AI04-INV-2: solution/assert в П1–П4 не уменьшились (пары база -> сейчас печатаются)."""
    log: list[str] = []
    errs = counts_errors(base, REPO, log=log)
    print("\n".join(log))
    assert not errs, _fmt(errs)


def test_inv_3_calc_cells_preserved(base):
    """AI04-INV-3 (редакция ENV-09e): базовые code-ячейки П3/П4 равны эффективным (база + слой outputs по LATER_EDITS;
    ENV-37d: для П3 — ноутбук коммита записи, source ячеек записи — зарегистрированный sha256)."""
    errs = calc_cells_errors(base, REPO)
    assert not errs, _fmt(errs)


def test_inv_4_csv_and_readme_equal_base(base):
    """AI04-INV-4 (а): CSV и README П3/П4 равны базе либо (запись ENV-37c для П4, ENV-37d для П3) зарегистрированы по sha256."""
    errs = csv_readme_errors(base, REPO)
    assert not errs, _fmt(errs)


def test_inv_4_generators_ast(base):
    """AI04-INV-4 (б): правило AST для генераторов П3/П4; генератор записи (ENV-37c: П4, ENV-37d: П3) — зарегистрированный sha256."""
    errs = generator_ast_errors(base, REPO)
    assert not errs, _fmt(errs)


def test_inv_4_generator_run_p4(base, tmp_path):
    """AI04-INV-4 (в): П4 — CSV генератора дерева = CSV базового = закоммиченный."""
    errs = generator_run_errors_p4(base, REPO, tmp_path)
    assert not errs, _fmt(errs)


def test_inv_4_generator_run_p3(base, tmp_path):
    """AI04-INV-4 (в): П3 — ENV-37d: генератор записи воспроизводит четыре зарегистрированных файла `data/` (sha256);
    дерево со старым генератором базы — эквивалентность базы и HEAD на синтетической панели (не воспроизводимость)."""
    errs = generator_run_errors_p3(base, REPO, tmp_path)
    print("П3 (ENV-37d): воспроизводимость зарегистрированных данных генератором записи:",
          "подтверждена" if not errs else "НЕ подтверждена")
    assert not errs, _fmt(errs)


def test_inv_5_hours_canon_blob(base):
    """AI04-INV-5: blob tests/hours_canon.py = blob на базе."""
    errs = hours_errors(base, REPO)
    assert not errs, _fmt(errs)


def test_inv_5_base_is_tag_content_accepted(base):
    """Разрешённая база — коммит d74dd70 (не подменена)."""
    assert base.startswith("d74dd70")


# ---------------------------------------------------------------- негативные проверки (AI04-INV-7)

@pytest.fixture(scope="module")
def base_snapshot(tmp_path_factory, base):
    """Копия файлов базы (П1–П4, hours_canon) — источник для подложенных нарушений."""
    root = tmp_path_factory.mktemp("snapshot")
    paths = [_folder(base, k) for k in ("П1", "П2", "П3", "П4")] + [HOURS_CANON]
    tar = _git("archive", "--format=tar", base, "--", *paths)
    with tarfile.open(fileobj=io.BytesIO(tar)) as t:
        t.extractall(root, filter="data")
    return root


@pytest.fixture
def head(base_snapshot, tmp_path):
    dst = tmp_path / "head"
    shutil.copytree(base_snapshot, dst)
    return dst


def _nb_path(base, head, key):
    return Path(head) / _folder(base, key) / "practice.ipynb"


def _load(p):
    return json.loads(p.read_text(encoding="utf-8"))


def _save(p, nb):
    p.write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding="utf-8")


def _first_str_leaf(obj, skip=("output_type", "name", "execution_count", "metadata")):
    """Ссылка (контейнер, ключ) на первую текстовую строку в outputs."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in skip:
                continue
            if isinstance(v, str) and len(v) > 2:
                return obj, k
            r = _first_str_leaf(v, skip)
            if r:
                return r
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            if isinstance(v, str) and len(v) > 2:
                return obj, i
            r = _first_str_leaf(v, skip)
            if r:
                return r
    return None


def test_neg_baseline_clean_copy(base, head):
    """Контроль: нетронутая копия базы проходит все предикаты (иначе негативные тесты ничего не доказывают).
    Критерий 4 — исключение: после ENV-09e норма П3/П4 — база + слой outputs, нетронутая копия HEAD проверяется
    в test_env09e_calc_copies_pass; копия базы красна ровно по перенесённым ячейкам (test_neg_env09e_later_edit_guards)."""
    assert core_files_errors(base, head, keys=["П1", "П2"]) == []
    assert counts_errors(base, head) == []
    assert stopword_errors(base, head, keys=["П1", "П2"]) == []
    assert csv_readme_errors(base, head) == []
    assert generator_ast_errors(base, head) == []
    assert hours_errors(base, head) == []


def test_neg_1_p3_source_changed(base, head):
    p = _nb_path(base, head, "П3")
    nb = _load(p)
    cell = _code_cells(nb)[0]
    cid = cell["id"]
    cell["source"] = (cell["source"] if isinstance(cell["source"], list) else [cell["source"]]) + ["x"]
    _save(p, nb)
    errs = calc_cells_errors(base, head)
    assert any(cid in e and "source" in e for e in errs), errs


def test_neg_2_p3_outputs_changed(base, head):
    p = _nb_path(base, head, "П3")
    nb = _load(p)
    cell = next(c for c in _code_cells(nb) if c.get("outputs"))
    cid = cell["id"]
    container, k = _first_str_leaf(cell["outputs"])
    container[k] = container[k][:-1] + ("0" if container[k][-1] != "0" else "1")
    _save(p, nb)
    errs = calc_cells_errors(base, head)
    assert any(cid in e and "outputs" in e for e in errs), errs


def test_neg_3_p3_missing_tag_order(base, head):
    p = _nb_path(base, head, "П3")
    orig = _load(p)
    # удалена одна базовая code-ячейка -> missing
    nb = json.loads(json.dumps(orig))
    victim = _code_cells(nb)[5]["id"]
    nb["cells"] = [c for c in nb["cells"] if c.get("id") != victim]
    _save(p, nb)
    errs = calc_cells_errors(base, head)
    assert any(victim in e and "missing" in e for e in errs), errs
    # снят тег solution
    nb = json.loads(json.dumps(orig))
    sol = next(c for c in _code_cells(nb) if "solution" in c.get("metadata", {}).get("tags", []))
    sol["metadata"]["tags"] = [t for t in sol["metadata"]["tags"] if t != "solution"]
    _save(p, nb)
    errs = calc_cells_errors(base, head)
    assert any(sol["id"] in e and "tag" in e for e in errs), errs
    # переставлены две базовые code-ячейки
    nb = json.loads(json.dumps(orig))
    idx = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code"]
    i, j = idx[2], idx[3]
    nb["cells"][i], nb["cells"][j] = nb["cells"][j], nb["cells"][i]
    _save(p, nb)
    errs = calc_cells_errors(base, head)
    assert any("order" in e for e in errs), errs
    assert not any("missing" in e for e in errs), errs


def test_neg_3b_duplicate_id(base, head):
    p = _nb_path(base, head, "П3")
    nb = _load(p)
    dup = json.loads(json.dumps(nb["cells"][-1]))
    dup["cell_type"], dup["source"], dup["metadata"] = "markdown", ["новая"], {}
    dup.pop("outputs", None), dup.pop("execution_count", None)
    dup["id"] = nb["cells"][0]["id"]
    nb["cells"].append(dup)
    _save(p, nb)
    assert any("id не уникальны" in e for e in calc_cells_errors(base, head))


def test_neg_4_csv_byte_changed(base, head):
    csv = Path(head) / _folder(base, "П4") / "data" / "hotdeals_ab.csv"
    data = bytearray(csv.read_bytes())
    data[len(data) // 2] ^= 0x01
    csv.write_bytes(bytes(data))
    errs = csv_readme_errors(base, head)
    assert any("csv изменён" in e for e in errs), errs


def test_neg_4b_extra_csv_and_readme(base, head):
    d = Path(head) / _folder(base, "П3")
    (d / "data" / "extra.csv").write_text("a\n1\n", encoding="utf-8")
    with open(d / "README.md", "a", encoding="utf-8") as f:
        f.write("\nправка\n")
    errs = csv_readme_errors(base, head)
    assert any("новый csv" in e for e in errs) and any("README изменён" in e for e in errs), errs


def _gen_path(base, head):
    return Path(head) / _folder(base, "П4") / GENERATORS["П4"]


def test_neg_5_generator_ast(base, head):
    g = _gen_path(base, head)
    orig = g.read_text(encoding="utf-8")
    # SEED = 2028
    assert "SEED = 2027" in orig
    g.write_text(orig.replace("SEED = 2027", "SEED = 2028"), encoding="utf-8")
    assert generator_ast_errors(base, head), "SEED не пойман"
    # изменён литерал в теле generate
    assert "100_000" in orig
    g.write_text(orig.replace("100_000", "100_001"), encoding="utf-8")
    assert generator_ast_errors(base, head), "литерал в generate не пойман"
    # второе присваивание TRUE_PARAMS ниже
    g.write_text(orig.replace('\nif __name__ == "__main__":', '\nTRUE_PARAMS = {}\n\n\nif __name__ == "__main__":'),
                 encoding="utf-8")
    errs = generator_ast_errors(base, head)
    assert any("TRUE_PARAMS" in e and "связано" in e for e in errs), errs
    # изменён/удалён оператор в теле __main__
    g.write_text(orig.replace("df = generate()", "df = generate(seed=1)"), encoding="utf-8")
    assert generator_ast_errors(base, head), "изменение __main__ не поймано"
    g.write_text(orig.replace("    print(df.groupby", "    pass  # print(df.groupby").split("\n    pass")[0] + "\n",
                 encoding="utf-8")
    assert generator_ast_errors(base, head), "удаление из __main__ не поймано"
    # удалена функция-помощник
    g.write_text(re.sub(r"def effect_by_cohort.*?\n\n\n", "", orig, flags=re.S), encoding="utf-8")
    assert generator_ast_errors(base, head), "удаление effect_by_cohort не поймано"


def test_neg_5b_generator_p3_constant(base, head):
    g = Path(head) / _folder(base, "П3") / GENERATORS["П3"]
    orig = g.read_text(encoding="utf-8")
    g.write_text(orig.replace("PRE_WEEKS = 12", "PRE_WEEKS = 13"), encoding="utf-8")
    assert generator_ast_errors(base, head), "PRE_WEEKS не пойман"


def test_neg_5c_generator_run_p4_seed(base, head, tmp_path):
    g = _gen_path(base, head)
    g.write_text(g.read_text(encoding="utf-8").replace("SEED = 2027", "SEED = 2028"), encoding="utf-8")
    errs = generator_run_errors_p4(base, head, tmp_path / "w")
    assert any("отличается" in e for e in errs), errs


def test_neg_5d_generator_run_p3_constant(base, head, tmp_path):
    g = Path(head) / _folder(base, "П3") / GENERATORS["П3"]
    g.write_text(g.read_text(encoding="utf-8").replace("PRE_WEEKS = 12", "PRE_WEEKS = 20"), encoding="utf-8")
    errs = generator_run_errors_p3(base, head, tmp_path / "w")
    assert errs and "другой CSV" in errs[0], errs


def test_neg_6_hours_canon(base, head):
    f = Path(head) / HOURS_CANON
    with open(f, "a", encoding="utf-8") as fh:
        fh.write("\n# лишняя строка\n")
    assert hours_errors(base, head), "изменение hours_canon не поймано"


def test_neg_6_stopword_in_p1(base, head):
    p = _nb_path(base, head, "П1")
    nb = _load(p)
    nb["cells"].insert(1, {"cell_type": "markdown", "id": "neg-stop", "metadata": {}, "source": ["Попросите ChatGPT решить."]})
    _save(p, nb)
    errs = stopword_errors(base, head, keys=["П1"])
    assert any("ChatGPT" in e and "neg-stop" in e for e in errs), errs


def test_neg_6_core_p1_changed_and_added(base, head):
    d = Path(head) / _folder(base, "П1")
    with open(d / "README.md", "a", encoding="utf-8") as f:
        f.write("x")
    (d / "новый.txt").write_text("x", encoding="utf-8")
    errs = core_files_errors(base, head, keys=["П1"])
    assert any("изменён" in e for e in errs) and any("новый файл" in e for e in errs), errs
    (d / "README.md").unlink()
    assert any("удалён" in e for e in core_files_errors(base, head, keys=["П1"]))
    # переименован ноутбук занятия: старое имя — удалён, новое — новый файл (плюс удалённый README и новый.txt выше)
    nb = next(d / n for n in NOTEBOOKS if (d / n).is_file())
    nb.rename(d / "env09-renamed.ipynb")
    errs = core_files_errors(base, head, keys=["П1"])
    assert sum("удалён" in e for e in errs) == 2 and sum("новый файл" in e for e in errs) == 2, errs


# ---------------------------------------------------------------- правило ENV-09: детекторы и положительный контроль
# Материал: копии папок лекций (git archive; HEAD — коммит, не рабочее дерево). 03 — ядро ADR 0036 (жёстко),
# 01 — вне ядра (есть явный сид вызовов). Каждая мутация — на свежей копии; нетронутая копия проходит правилу.

ENV09_LECTURES = ["03", "01"]


@pytest.fixture(scope="module")
def lec_pristine(tmp_path_factory, base):
    """{(ревизия, ключ): копия папки лекции} — источник для мутаций правила ENV-09.
    L01-01: лекция 01 переработана — её состояние «HEAD» = рабочее дерево (базовая линия слоя L01-01)."""
    out = {}
    for rev in ("HEAD", base):
        for key in ENV09_LECTURES:
            if rev == "HEAD" and key == "01":
                root = tmp_path_factory.mktemp("lec-L01-01")
                shutil.copytree(REPO / _folder(base, key), root / _folder(base, key))
                out[("HEAD", key)] = root
            else:
                out[(rev, key)] = _lec_copy(tmp_path_factory.mktemp(f"lec-{rev[:7]}-{key}"), base, rev, key)
    return out


def _lec_copy(root: Path, base: str, rev: str, key: str) -> Path:
    tar = _git("archive", "--format=tar", rev, "--", _folder(base, key))
    with tarfile.open(fileobj=io.BytesIO(tar)) as t:
        t.extractall(root, filter="data")
    return root


def _lec_nb(root: Path, base: str, key: str) -> Path:
    return Path(root) / _folder(base, key) / "lecture.ipynb"


def _code(nb: dict) -> list:
    return [c for c in nb["cells"] if c["cell_type"] == "code"]


def _with_lines(cell: dict, *lines: str):
    cell["source"] = (cell["source"] if isinstance(cell["source"], list) else [cell["source"]]) + list(lines)


def _mutated(base, pristine, tmp_path, rev, key, fn) -> Path:
    """Копия папки лекции key с ревизии rev и мутацией fn(nb) в lecture.ipynb."""
    root = Path(tempfile.mkdtemp(dir=tmp_path, prefix="head-"))   # свежий каталог на каждую мутацию
    shutil.copytree(pristine[(rev, key)], root, dirs_exist_ok=True)
    p = _lec_nb(root, base, key)
    nb = _load(p)
    fn(nb)
    _save(p, nb)
    return root


def test_env09_pristine_copies_pass(base, lec_pristine):
    """Контроль детекторов: нетронутые копии лекций (HEAD и база) проходят правилу ENV-09."""
    for (rev, key), root in lec_pristine.items():
        assert core_files_errors(base, root, keys=[key]) == [], (rev, key)


def test_neg_env09_seed_predicate_unit():
    """ENV-09, детектор предиката source: строку SEED первой code-ячейки нельзя изменить, удалить или задублировать;
    вне первой code-ячейки её нет; явный сид вызова — целая строка из закрытого списка, только с именем SEED,
    в ядре запрещён, строка сида базы не удаляется; прочие строки — построчно равны базе."""
    def cell(*lines):
        return {"cell_type": "code", "source": list(lines), "outputs": [], "metadata": {}, "execution_count": 1}
    first = cell("import numpy as np\n", "SEED = 2026\n", "np.random.seed(SEED)\n")
    assert _code_source_errors(first, cell(*first["source"]), True, True) == []
    for h in (cell("import numpy as np\n", "SEED = 7\n", "np.random.seed(SEED)\n"),       # значение изменено
              cell("import numpy as np\n", "np.random.seed(SEED)\n"),                     # строка удалена
              cell("import numpy as np\n", "SEED = 2026\n", "SEED = 2026\n", "np.random.seed(SEED)\n")):  # дубль
        errs = _code_source_errors(first, h, True, True)
        assert len(errs) == 1 and "строка SEED" in errs[0], (h["source"], errs)
    assert any("вне первой" in e for e in
               _code_source_errors(cell("x = 1\n"), cell("x = 1\n", "SEED = 2026\n"), False, True))
    assert any("вне ядра" in e for e in
               _code_source_errors(cell("x = 1\n"), cell("x = 1\n", "np.random.seed(SEED)\n"), False, False))
    calls = cell("plot(seed=SEED)\n", "np.random.seed(SEED)\n")
    assert _code_source_errors(calls, cell("plot(seed=SEED)\n", "np.random.seed(SEED)\n",
                                           "random.seed(SEED)\n", "random_seed=SEED,\n"),
                               False, True) == []
    assert any("сида базы" in e for e in _code_source_errors(calls, cell("plot(seed=SEED)\n"), False, True))
    for bad in ("np.random.seed(7)\n", "seed=SEED, ci=None\n", "np.random.seed(SEED); x = 1\n", "my.seed(SEED)\n",
                "SEED = 2026; x = 1\n"):
        errs = _code_source_errors(cell("x = 1\n"), cell("x = 1\n", bad), False, True)
        assert errs == ["source изменён (сверх строки SEED и явного сида)"], bad


def test_neg_env09_source_outside_seed(base, lec_pristine, tmp_path):
    """ENV-09, детектор: строка кода сверх строки SEED — красный и в первой code-ячейке, и в любой другой. Первая
    code-ячейка л03 записана по ожидаемому содержимому (слой ENV-42a): красна сообщением своего правила (_source_edit_msg)."""
    for key in ENV09_LECTURES:
        for pick in (lambda cells: cells[0], lambda cells: cells[-1]):
            def fn(nb, pick=pick):
                _with_lines(pick(_code(nb)), "x = 1\n")
            errs = core_files_errors(base, _mutated(base, lec_pristine, tmp_path, "HEAD", key, fn), keys=[key])
            cell = pick(_code(_load(_lec_nb(lec_pristine[("HEAD", key)], base, key))))
            assert len(errs) == 1 and _source_edit_msg(key, cell) in errs[0], (key, errs)


def test_neg_env09_seed_line_outside_first_cell(base, lec_pristine, tmp_path):
    """ENV-09, детектор: строка SEED вне первой code-ячейки — красный (на HEAD такая строка перенесена из базы ENV-09)."""
    for key in ENV09_LECTURES:
        errs = core_files_errors(base, _mutated(base, lec_pristine, tmp_path, "HEAD", key,
                                                lambda nb: _with_lines(_code(nb)[-1], "SEED = 2026\n")), keys=[key])
        assert len(errs) == 1 and "вне первой code-ячейки" in errs[0], (key, errs)


def test_neg_env09_seed_call_core_vs_noncore(base, lec_pristine, tmp_path):
    """ENV-09, детектор на материале: явный сид вызова — зелёный вне ядра (01), красный в ядре (03)."""
    def seed_call(nb):
        _with_lines(_code(nb)[-1], "np.random.seed(SEED)\n")
    errs = core_files_errors(base, _mutated(base, lec_pristine, tmp_path, "HEAD", "03", seed_call), keys=["03"])
    assert len(errs) == 1 and "только вне ядра" in errs[0], errs
    assert core_files_errors(base, _mutated(base, lec_pristine, tmp_path, "HEAD", "01", seed_call), keys=["01"]) == []


def test_neg_env09_cells_and_metadata(base, lec_pristine, tmp_path):
    """ENV-09, детектор: metadata ячейки и ноутбука, execution_count, id, тип, состав и порядок ячеек — красный."""
    for key in ENV09_LECTURES:
        def run(fn):
            return core_files_errors(base, _mutated(base, lec_pristine, tmp_path, "HEAD", key, fn), keys=[key])

        errs = run(lambda nb: _code(nb)[0].setdefault("metadata", {}).__setitem__("env09", True))
        assert len(errs) == 1 and errs[0].endswith("metadata изменён"), (key, errs)
        errs = run(lambda nb: nb["metadata"].__setitem__("env09", True))
        assert len(errs) == 1 and "ключ ноутбука 'metadata'" in errs[0], (key, errs)
        errs = run(lambda nb: nb.__setitem__("env09", True))
        assert len(errs) == 1 and "ключ ноутбука 'env09'" in errs[0], (key, errs)
        errs = run(lambda nb: _code(nb)[-1].__setitem__("execution_count", 99))
        assert len(errs) == 1 and "execution_count изменён" in errs[0], (key, errs)
        errs = run(lambda nb: nb["cells"][0].__setitem__("id", "env09-changed"))
        assert len(errs) == 1 and errs[0].endswith("id изменён"), (key, errs)
        errs = run(lambda nb: nb["cells"][0].__setitem__("cell_type", "raw"))
        assert len(errs) == 1 and "cell_type изменён" in errs[0], (key, errs)
        errs = run(lambda nb: nb["cells"].append({"cell_type": "markdown", "id": "env09-new", "metadata": {},
                                                  "source": ["новая ячейка"]}))
        assert len(errs) == 1 and "число ячеек изменено" in errs[0], (key, errs)

        def pop(nb):   # ENV-67: последняя ячейка л01/02/04–08 — зарегистрированная новая; её пропажу критерий 1 не видит
            nb["cells"].pop()   # (дерево выглядит как база) — ловит защита записи (test_env67_pinned_layer_guards); иначе — счётчик
        if key in ENV67_KEYS and key != "03":
            gone = next(iter(_pinned67_new_cells(key)))
            assert run(pop) == [] and _pinned67_layer_errors(
                base, head=_mutated(base, lec_pristine, tmp_path, "HEAD", key, pop), keys=[key]) == \
                [f"запись {gone}: новой ячейки нет на дереве"], key
        elif key == "03":
            # VIS-26 (пакет 3): последняя ячейка 03 — зарегистрированная новая vis26-03-takeaways; её пропажу
            # критерий 1 не видит (после изъятия new-ячеек h_cells == база), ловит защита записи слоя VIS-26.
            root = _mutated(base, lec_pristine, tmp_path, "HEAD", key, pop)
            assert core_files_errors(base, root, keys=[key]) == [], key
            gone_nb = _load(_lec_nb(root, base, key))
            errs = _pinned_vis26_layer_errors(base, late_nb={"03": gone_nb})
            assert errs and any("vis26-03-takeaways" in e for e in errs), errs
        else:
            errs = run(pop)
            assert len(errs) == 1 and "число ячеек изменено" in errs[0], (key, errs)

        def swap(nb):
            i = len(nb["cells"]) // 2
            nb["cells"][i], nb["cells"][i + 1] = nb["cells"][i + 1], nb["cells"][i]
        errs = run(swap)
        assert errs and all("ячейка" in e for e in errs), (key, errs)


def test_neg_env09_markdown_only_numbers(base, lec_pristine, tmp_path):
    """ENV-09, детектор: в markdown меняются только числа; добавленное слово — красный. Ячейки записи PINNED_ALL
    (л03/8, л03/30 — слой ENV-42a) под мутацию не берутся: в них числа менять тоже нельзя (test_neg_env42a_pinned_detectors).
    ENV-46: так же не берутся записанные ячейки анимаций (PINNED_EDITS_46) — их `source` сверяется по sha256.
    ENV-67: так же не берутся ячейка gen067 л03 и новые ячейки «## Источники» (PINNED_EDITS_67/_67_NEW) — sha256,
    VIS-26: новые markdown-ячейки л01 (PINNED_EDITS_VIS26["new"]) — sha256; их проверяет слой VIS-26."""
    for key in ENV09_LECTURES:
        def md_cells(nb):
            # VIS-26: позиционный ключ «#i» старших слоёв — базовая позиция (_base_pos_cells), не сырой индекс HEAD
            base_pos = {id(c): j for j, c in enumerate(_base_pos_cells(nb, key)) if c is not None}
            return [c for i, c in enumerate(nb["cells"])
                    if c["cell_type"] == "markdown" and re.search(r"\d", _src(c))
                    and (key, _cell_id(c)) not in PINNED_ALL
                    and (key, _cell_id(c) or f"#{base_pos.get(id(c), i)}") not in PINNED_EDITS_46["cells"]
                    and (key, _cell_id(c)) not in PINNED_EDITS_67 and (key, _cell_id(c)) not in PINNED_EDITS_67_NEW
                    and _cell_id(c) not in {cid for _, cid in PINNED_EDITS_VIS26["new"]}
                    and not (key == "03" and (key, _cell_id(c)) in PINNED_EDITS_VIS26["marks"])]
                    # VIS-26 (пакет 3): 21 размеченная md-ячейка 03 — строгий ADR_CORE (числа менять нельзя, как PINNED_ALL)

        def nums(nb):
            for c in md_cells(nb):
                c["source"] = [NUM.sub("99", _src(c))]
        assert core_files_errors(base, _mutated(base, lec_pristine, tmp_path, "HEAD", key, nums), keys=[key]) == []
        errs = core_files_errors(base, _mutated(base, lec_pristine, tmp_path, "HEAD", key,
                                                lambda nb: _with_lines(md_cells(nb)[0], "\nновое слово\n")), keys=[key])
        assert len(errs) == 1 and "source изменён вне чисел" in errs[0], (key, errs)


def test_env15_indent_layer_guards(base):
    """ENV-25, защита записи INDENT_EDITS (слой отступов ENV-15, лекция 01): запись называет самый поздний коммит
    цепочки «ENV-15 + ENV-09a…e»; он меняет ноутбук относительно родителя ровно в записанных ячейках и только
    отступами строк. Слой, который добавляет строку или слово, трогает metadata, code-ячейку или соседнюю
    markdown-ячейку, а также мёртвая запись, — красный; без допуска отступов дерево красно ровно в записанных ячейках."""
    key, rel = "01", f"{_folder(base, '01')}/lecture.ipynb"
    ids = sorted(cid for (k, cid) in INDENT_EDITS if k == key)
    assert len(ids) == 2, ids
    assert _indent_layer_errors(base, key, rel) == []
    sha = _later_commit(rel, INDENT_EDITS[(key, ids[0])], LATER_FROM)
    p_nb, e_nb = _base_nb(f"{sha}^", rel), _base_nb(sha, rel)
    changed = sorted(_cell_id(c) for p, c in zip(p_nb["cells"], e_nb["cells"]) if p != c)
    assert changed == ids, f"коммит ENV-15 меняет {changed}, запись называет {ids}"
    p_by, e_by = _by_cid(p_nb), _by_cid(e_nb)
    assert all(_indented(p_by[cid], e_by[cid]) for cid in ids)

    def run(fn):
        late = json.loads(json.dumps(e_nb))
        fn(_by_cid(late))
        return _indent_layer_errors(base, key, rel, late_nb=late)

    victim = ids[0]
    other = next(_cell_id(c) for c in e_nb["cells"]
                 if c["cell_type"] == "markdown" and _cell_id(c) not in ids and _cell_id(c))
    code = next(_cell_id(c) for c in e_nb["cells"] if c["cell_type"] == "code")

    def word(by, cid):
        lines = _src_lines(by[cid])
        by[cid]["source"] = [lines[0].rstrip("\n") + " слово\n"] + lines[1:]

    def pad(by, cid):
        by[cid]["source"] = ["   " + ln.lstrip() if ln.strip() else ln for ln in _src_lines(by[cid])]

    cases = [
        (lambda by: _with_lines(by[victim], "лишняя строка\n"), victim),
        (lambda by: word(by, victim), victim),
        (lambda by: pad(by, other), other),                      # отступ в ячейке вне записи
        (lambda by: _with_lines(by[code], "x = 1\n"), code),
        (lambda by: by[victim].setdefault("metadata", {}).__setitem__("env25", True), victim),
        (lambda by: by[victim].__setitem__("source", p_by[victim]["source"]), victim),   # мёртвая запись
    ]
    for fn, cid in cases:
        errs = run(fn)
        assert len(errs) == 1 and cid in errs[0], (cid, errs)
    # L01-01: дерево — переработанная лекция 01 (слой L01-01 вместо критерия 1); живость записи отступов
    # доказана выше (`_indent_layer_errors == []` на дереве: записанные ячейки отличаются от базы отступами).
    errs = core_files_errors(base, REPO, keys=[key], indent=False)
    assert errs == [], errs
    assert core_files_errors(base, REPO, keys=[key]) == []
    assert _pinned_l0101_layer_errors() == []


def test_neg_env15_indent_detectors(base, lec_pristine, tmp_path):
    """ENV-25, детекторы допуска отступов на копии HEAD лекции 01: слово или лишняя строка в записанной ячейке,
    отступ в соседней markdown-ячейке — красный; нетронутая копия — зелёная."""
    key = "01"
    ids = [cid for (k, cid) in INDENT_EDITS if k == key]

    def run(fn, rev="HEAD"):
        return core_files_errors(base, _mutated(base, lec_pristine, tmp_path, rev, key, fn), keys=[key])

    head_nb = _load(_lec_nb(lec_pristine[("HEAD", key)], base, key))
    other = next(_cell_id(c) for c in head_nb["cells"]
                 if c["cell_type"] == "markdown" and _cell_id(c) not in ids and _cell_id(c) and _src(c).strip())
    # L01-01: базовая линия — переработанная лекция 01; любое отклонение краснеет слоем L01-01 ровно одной ошибкой.
    for cid in ids + [other]:
        errs = run(lambda nb, cid=cid: _with_lines(_by_cid(nb)[cid], "лишняя строка\n"))
        assert len(errs) == 1 and cid in errs[0] and "изменена вне записи L01-01" in errs[0], (cid, errs)
        src = _src(_by_cid(head_nb)[cid])
        errs = run(lambda nb, cid=cid, src=src: _by_cid(nb)[cid].__setitem__("source", [src.rstrip("\n") + " слово\n"]))
        assert len(errs) == 1 and cid in errs[0] and "изменена вне записи L01-01" in errs[0], (cid, errs)
    errs = run(lambda nb: _by_cid(nb)[other].__setitem__(
        "source", ["   " + ln.lstrip() if ln.strip() else ln for ln in _src_lines(_by_cid(nb)[other])]))
    assert len(errs) == 1 and other in errs[0] and "изменена вне записи L01-01" in errs[0], errs
    assert run(lambda nb: None) == []
    # отступ в записанной ячейке — тоже правка вне слоя L01-01 (допуск отступов действовал до переработки)
    errs = run(lambda nb: [c.__setitem__("source", ["  " + ln.lstrip() if ln.strip() else ln
                                                    for ln in _src_lines(c)])
                           for cid in ids if (c := _by_cid(nb)[cid])["cell_type"] == "markdown"])
    assert len(errs) == len(ids), errs


# ---------------------------------------------------------------- слои ENV-40 (уровень заголовка) и ENV-42a (соседние ячейки) в л01

def _heading_line(cell: dict) -> int:
    """Номер первой строки-заголовка markdown-ячейки (вне блока кода и блочной формулы)."""
    lines = _src_lines(cell) or []
    return next(i for i, (ln, ok) in enumerate(zip(lines, _prose(lines))) if ok and _ATX.match(ln.rstrip("\r\n")))


def _put_heading(cell: dict, mark: str, suffix: str = "") -> None:
    """Заменить строку-заголовок: марка `mark`, остальная часть строки та же (+ `suffix` в конце); прочие строки
    не трогаются. Для записанной ячейки другое число решёток — правка ровно уровня заголовка."""
    lines = _src_lines(cell)
    k = _heading_line(cell)
    s = lines[k].rstrip("\r\n")
    cell["source"] = lines[:k] + [mark + s[len(_ATX.match(s).group(1)):] + suffix + "\n"] + lines[k + 1:]


def test_env40_heading_predicate_unit():
    """ENV-40, предикат записи: ячейка отличается от базы ровно уровнем одного заголовка — true (закрывающие решётки
    и пробелы в конце не в счёт); другой текст заголовка, лишняя, изменённая или снятая строка, два заголовка сразу,
    строка внутри блока кода или блочной формулы, другое представление source, нет изменений — false."""
    def cell(*lines, kind="markdown"):
        return {"cell_type": kind, "source": list(lines), "metadata": {}}

    b = cell("Абзац.\n", "\n", "#### Заголовок\n", "Ещё текст.\n")
    assert _releveled(b, cell("Абзац.\n", "\n", "### Заголовок\n", "Ещё текст.\n"))
    assert _releveled(b, cell("Абзац.\n", "\n", "# Заголовок ###  \n", "Ещё текст.\n"))
    for h in (cell("Абзац.\n", "\n", "### Другой текст\n", "Ещё текст.\n"),
              cell("Абзац.\n", "\n", "### Заголовок\n", "Ещё текст.\n", "строка\n"),
              cell("Абзац!\n", "\n", "### Заголовок\n", "Ещё текст.\n"),
              cell("Абзац.\n", "\n", "Заголовок\n", "Ещё текст.\n"),
              cell("Абзац.\n", "\n", "### Заголовок\n", "#### Ещё текст.\n"),
              cell("Абзац.\n", "\n", "#### Заголовок\n", "Ещё текст.\n"),            # без изменений — не правка слоя
              {**b, "source": "Абзац.\n\n#### Заголовок\nЕщё текст.\n"},
              cell("Абзац.\n", "\n", "### Заголовок\n", "Ещё текст.\n", kind="code")):
        assert not _releveled(b, h), h
    code = cell("```md\n", "#### В коде\n", "```\n")
    assert not _releveled(code, cell("```md\n", "### В коде\n", "```\n"))
    math = cell("$$\n", "# В формуле\n", "$$\n")
    assert not _releveled(math, cell("$$\n", "## В формуле\n", "$$\n"))
    mixed = cell("$$\n", "# В формуле\n", "$$\n", "\n", "#### После формулы\n")
    assert _releveled(mixed, cell("$$\n", "# В формуле\n", "$$\n", "\n", "### После формулы\n"))
    # правило _prose то же, что в headingOf env/js/read.js: незакрытый `$$` блоком формулы не считается
    assert _prose(["```py\n", "# a\n", "```\n", "## b\n", "$$\n", "# c\n", "$$\n", "## d\n", "$$\n", "# e\n", "текст\n"]) \
        == [False, False, False, True, False, False, False, True, False, True, True]


def test_env40_heading_layer_guards(base, lec_pristine):
    """ENV-40, защита записи HEADING_EDITS (уровень заголовка в лекции 01): занятие вне ядра ADR; запись называет
    коммит задачи, меняющий ноутбук позже базы; коммит меняет ноутбук ровно в записанных ячейках и только уровнем
    заголовка; на дереве записанная ячейка отличается от базы уровнем заголовка. Без допуска слоя HEAD красен ровно
    в записанных ячейках. Ячейка вне записи, лишняя строка, другой текст заголовка и metadata в коммите, мёртвая
    запись (в коммите и на дереве) — красные."""
    key, rel = "01", f"{_folder(base, '01')}/lecture.ipynb"
    ids = sorted(cid for (k, cid) in HEADING_EDITS if k == key)
    assert ids == ["iu3BvJosDBxp"] and not {k for k, _ in HEADING_EDITS} & set(ADR_CORE)
    assert _heading_layer_errors(base, key, rel) == []
    assert _heading_layer_errors(base, "03", f"{_folder(base, '03')}/lecture.ipynb") == \
        ["03: слой уровней заголовков нельзя регистрировать в ядре ADR 0036"]
    sha = _later_commit(rel, HEADING_EDITS[(key, ids[0])], LATER_FROM)
    p_nb, e_nb = _base_nb(f"{sha}^", rel), _base_nb(sha, rel)
    assert sorted(_cell_id(p) for p, c in zip(p_nb["cells"], e_nb["cells"]) if p != c) == ids
    p_by = _by_cid(p_nb)
    victim = ids[0]
    other = next(_cell_id(c) for c in e_nb["cells"]
                 if c["cell_type"] == "markdown" and _cell_id(c) and _cell_id(c) not in ids and _src(c).strip())
    code = next(_cell_id(c) for c in e_nb["cells"] if c["cell_type"] == "code")

    def run(fn):
        late = json.loads(json.dumps(e_nb))
        fn(_by_cid(late))
        return _heading_layer_errors(base, key, rel, late_nb=late)

    for fn, needle in (
            (lambda by: _with_lines(by[victim], "лишняя строка\n"), f"({victim})"),
            (lambda by: _put_heading(by[victim], "###", " слово"), f"({victim})"),
            (lambda by: by[victim].setdefault("metadata", {}).__setitem__("env40", True), f"({victim})"),
            (lambda by: _with_lines(by[other], "слово\n"), f"({other})"),
            (lambda by: _with_lines(by[code], "x = 1\n"), f"({code})"),
            (lambda by: by[victim].__setitem__("source", p_by[victim]["source"]), "мертва")):
        errs = run(fn)
        assert len(errs) == 1 and needle in errs[0], (needle, errs)
    tree = json.loads(json.dumps(_head_nb(REPO, rel)))
    _by_cid(tree)[victim].__setitem__("source", _by_cid(_base_nb(base, rel))[victim]["source"])
    errs = _heading_layer_errors(base, key, rel, tree_nb=tree)
    assert len(errs) == 1 and victim in errs[0] and "мертва" in errs[0], errs
    # L01-01: дерево — переработанная лекция 01 (слой L01-01 вместо критерия 1); живость допуска уровней
    # заголовков сверяется на состоянии HEAD — там без допуска краснеет ровно записанная ячейка.
    errs = core_files_errors(base, lec_pristine[("HEAD", key)], keys=[key], levels=False)
    assert [e.rsplit(" (", 1)[1].split(")")[0] for e in errs] == ids, errs
    assert core_files_errors(base, lec_pristine[("HEAD", key)], keys=[key]) == []
    assert core_files_errors(base, REPO, keys=[key]) == [] and _pinned_l0101_layer_errors() == []


def test_neg_env40_heading_detectors(base, lec_pristine, tmp_path):
    """ENV-40, детекторы слоя уровней заголовков на копии HEAD лекции 01: слово, лишняя строка или другой текст
    заголовка в записанной ячейке, смена уровня заголовка в ячейке вне записи — красный; в записанной ячейке уровень
    меняется свободно (любой и назад к базе); нетронутая копия HEAD и базы — зелёные."""
    key = "01"
    ids = [cid for (k, cid) in HEADING_EDITS if k == key]

    def run(fn, rev="HEAD"):
        return core_files_errors(base, _mutated(base, lec_pristine, tmp_path, rev, key, fn), keys=[key])

    head_nb = _load(_lec_nb(lec_pristine[("HEAD", key)], base, key))
    outside = next(i for i, c in enumerate(head_nb["cells"]) if c["cell_type"] == "markdown"
                   and i not in _shared_cells(key) and _cell_id(c) and _cell_id(c) not in ids
                   and any(ok and _ATX.match(ln.rstrip("\r\n"))
                           for ln, ok in zip(_src_lines(c) or [], _prose(_src_lines(c) or []))))
    # L01-01: базовая линия — переработанная лекция 01; отклонения краснеют слоем L01-01.
    errs = run(lambda nb: _put_heading(nb["cells"][outside], "##"))
    assert len(errs) == 1 and "изменена вне записи L01-01" in errs[0], errs
    for cid in ids:
        errs = run(lambda nb, cid=cid: _with_lines(_by_cid(nb)[cid], "лишняя строка\n"))
        assert len(errs) == 1 and cid in errs[0] and "изменена вне записи L01-01" in errs[0], (cid, errs)
        errs = run(lambda nb, cid=cid: _put_heading(_by_cid(nb)[cid], "###", " слово"))
        assert len(errs) == 1 and cid in errs[0] and "изменена вне записи L01-01" in errs[0], (cid, errs)
        for mark in ("##", "#####"):  # смена уровня — тоже правка вне слоя L01-01
            assert run(lambda nb, cid=cid, mark=mark: _put_heading(_by_cid(nb)[cid], mark)), mark
    assert run(lambda nb: None) == []
    assert run(lambda nb: None, base) == []


def test_env42a_shared_layer_guards(base, lec_pristine):
    """ENV-42a, защита записи SHARED_EDITS (соседние ячейки лекции 01): занятие вне ядра ADR; запись называет свой
    коммит ENV-42a, меняющий ноутбук позже базы; коммит меняет ноутбук относительно родителя только в записанных
    ячейках и outputs code-ячеек; без допуска записи HEAD красен ровно в записанных ячейках; на дереве каждая
    записанная ячейка отличается от базы по source. Ячейка вне записи (source и metadata), metadata ноутбука,
    мёртвая запись (в коммите и на дереве) — красные; outputs вне записи — обычное перевыполнение. Запись ожидает
    коммит ENV-42a: пока его нет — красный, это и значит «запись живая»."""
    key, rel = "01", f"{_folder(base, '01')}/lecture.ipynb"
    rec = sorted(_shared_cells(key))
    assert rec == [71, 74, 75, 78, 79] and key not in ADR_CORE
    assert _shared_layer_errors(base, key, rel) == []
    assert _shared_layer_errors(base, "03", f"{_folder(base, '03')}/lecture.ipynb") == \
        ["03: запись соседних задач нельзя регистрировать в ядре ADR 0036"]
    task = next(t for (k, t) in SHARED_EDITS if k == key)
    sha = _later_commit(rel, task, LATER_FROM)
    p_nb, e_nb = _base_nb(f"{sha}^", rel), _base_nb(sha, rel)
    changed = [i for i, (p, c) in enumerate(zip(p_nb["cells"], e_nb["cells"])) if p != c]
    for i in changed:  # вне записи — только outputs code-ячейки
        p, c = p_nb["cells"][i], e_nb["cells"][i]
        assert i in rec or (p.get("cell_type") == c.get("cell_type") == "code"
                            and [k for k in set(p) | set(c) if p.get(k) != c.get(k)] == ["outputs"]), i
    assert set(rec) <= set(changed)
    # без допуска записи копия HEAD красна ровно в записанных ячейках (копия HEAD, а не рабочее дерево)
    errs = core_files_errors(base, lec_pristine[("HEAD", key)], keys=[key], shared=False)
    # 78 (M39Ha70c7zkY) — перекраска D4 зарегистрирована слоем VIS-08a (PINNED_EDITS_VIS08A): без допуска
    # SHARED_EDITS она принимается записью VIS-08a, прочие 4 ячейки записи по-прежнему краснеют
    assert {int(m.group(1)) for e in errs for m in [re.search(r"ячейка (\d+)", e)] if m} == set(rec) - {78}, errs
    assert core_files_errors(base, lec_pristine[("HEAD", key)], keys=[key]) == []
    # L01-01: дерево — переработанная лекция 01 (слой L01-01 вместо критерия 1)
    assert core_files_errors(base, REPO, keys=[key]) == [] and _pinned_l0101_layer_errors() == []

    def run(fn):
        late = json.loads(json.dumps(e_nb))
        fn(late)
        return _shared_layer_errors(base, key, rel, late_nb=late)

    outside = next(i for i, c in enumerate(e_nb["cells"])
                   if i not in rec and i != 62 and c["cell_type"] == "markdown" and _src(c).strip())
    for fn, needle in (
            (lambda nb: _with_lines(nb["cells"][outside], "слово\n"), f"ячейка {outside}"),
            (lambda nb: nb["cells"][outside].__setitem__("metadata", {**nb["cells"][outside].get("metadata", {}), "x": 1}),
             f"ячейка {outside}"),
            (lambda nb: nb.__setitem__("metadata", {**nb.get("metadata", {}), "env42a": True}), "ключ ноутбука"),
            (lambda nb: nb["cells"][rec[0]].__setitem__("source", p_nb["cells"][rec[0]]["source"]),
             f"запись ячейки {rec[0]} мертва")):
        errs = run(fn)
        assert len(errs) == 1 and needle in errs[0], (needle, errs)
    code_out = next(i for i, c in enumerate(e_nb["cells"]) if i not in rec and c["cell_type"] == "code")
    outputs = e_nb["cells"][code_out].get("outputs")
    new_outputs = [] if outputs else [{"output_type": "stream", "name": "stdout", "text": ["x\n"]}]
    assert run(lambda nb: nb["cells"][code_out].__setitem__("outputs", new_outputs)) == []
    tree = json.loads(json.dumps(_head_nb(REPO, rel)))
    # VIS-26: в HEAD л01 вставлены 28 ячеек — запись адресует базовую позицию rec[0] (проекция _base_pos_cells)
    _pinned_cell(tree, f"#{rec[0]}", key).__setitem__("source", _base_nb(base, rel)["cells"][rec[0]].get("source"))
    errs = _shared_layer_errors(base, key, rel, tree_nb=tree)
    assert len(errs) == 1 and f"запись ячейки {rec[0]} мертва" in errs[0], errs


def test_neg_env42a_shared_detectors(base, lec_pristine, tmp_path):
    """ENV-42a, детекторы записи соседних ячеек на копии HEAD лекции 01: правка source внутри записи (текст и код)
    и outputs code-ячейки записи — зелёные; outputs у markdown-ячейки записи, metadata в записанной ячейке, правка
    ячейки вне записи — красные; нетронутая копия HEAD и базы — зелёные."""
    key = "01"
    rec = sorted(_shared_cells(key))

    def run(fn, rev="HEAD", **kw):
        return core_files_errors(base, _mutated(base, lec_pristine, tmp_path, rev, key, fn), keys=[key], **kw)

    head_nb = _load(_lec_nb(lec_pristine[("HEAD", key)], base, key))
    # VIS-26: в HEAD л01 вставлены 28 ячеек — запись адресует базовые позиции rec (проекция _base_pos_cells)
    head_base = _base_pos_cells(head_nb, key)
    md_i = next(i for i in rec if head_base[i]["cell_type"] == "markdown")
    code_i = next(i for i in rec if head_base[i]["cell_type"] == "code")
    # L01-01: базовая линия — переработанная лекция 01; правки ячеек записи ENV-42a краснеют слоем L01-01.
    for i in rec:
        errs = run(lambda nb, i=i: _with_lines(_base_pos_cells(nb, key)[i], "правка\n"))
        assert len(errs) == 1 and "изменена вне записи L01-01" in errs[0], (i, errs)
    outputs = head_base[code_i].get("outputs")
    errs = run(lambda nb: _base_pos_cells(nb, key)[code_i].__setitem__(
        "outputs", [] if outputs else [{"output_type": "stream", "name": "stdout", "text": ["x\n"]}]))
    assert errs == [], errs
    stream = [{"output_type": "stream", "name": "stdout", "text": ["x\n"]}]
    errs = run(lambda nb: _base_pos_cells(nb, key)[md_i].__setitem__("outputs", stream))
    assert len(errs) == 1 and f"ячейка {md_i}" in errs[0] and "outputs" in errs[0], errs
    errs = run(lambda nb: _base_pos_cells(nb, key)[md_i].__setitem__(
        "metadata", {**_base_pos_cells(nb, key)[md_i].get("metadata", {}), "x": 1}))
    assert len(errs) == 1 and f"ячейка {md_i}" in errs[0], errs
    outside = next(i for i, c in enumerate(head_base) if c is not None and c["cell_type"] == "markdown" and i not in rec
                   and _cell_id(c) not in [cid for (k, cid) in HEADING_EDITS if k == key]
                   and _cell_id(c) not in [cid for (k, cid) in INDENT_EDITS if k == key] and _src(c).strip())
    errs = run(lambda nb: _with_lines(_base_pos_cells(nb, key)[outside], "лишняя строка\n"))
    assert len(errs) == 1 and errs[0].endswith("source изменён вне чисел"), errs
    assert run(lambda nb: None) == []
    assert run(lambda nb: None, base) == []


# ---------------------------------------------------------------- слой текстовых правок ENV-29d (л02, л08): защита записи и детекторы

def _text_rec(key: str) -> dict[str, list[str]]:
    """{задача: [id ячеек]} записи ENV_TEXT_EDITS занятия."""
    rec: dict[str, list[str]] = {}
    for (k, cid), task in ENV_TEXT_EDITS.items():
        if k == key:
            rec.setdefault(task, []).append(cid)
    return {t: sorted(v) for t, v in sorted(rec.items())}


ENV29D_KEYS = sorted({k for k, _ in ENV_TEXT_EDITS})


def test_env29d_text_layer_guards(base):
    """ENV-29d, защита записи ENV_TEXT_EDITS (слой текстовых правок ENV-29a/ENV-29d в лекциях 02 и 08): занятие вне ядра
    ADR; каждая задача записи называет коммит, меняющий ноутбук позже базы; этот коммит меняет ноутбук относительно
    родителя ровно в записанных ячейках этой задачи и только их source (без новых чисел); на дереве каждая записанная
    ячейка отличается от базы. Мутации слоя в памяти (новое число, outputs, metadata, code-ячейка, соседняя
    markdown-ячейка, мёртвая запись) и мёртвая запись на дереве — красные; с записью дерево проходит критерию 1."""
    assert not set(ENV29D_KEYS) & set(ADR_CORE)
    assert set(_text_rec("02")) == {"ENV-29a", "ENV-29d"} and set(_text_rec("08")) == {"ENV-29d"}
    adr_rel = f"{_folder(base, '03')}/lecture.ipynb"
    assert _text_layer_errors(base, "03", adr_rel) == ["03: слой текстовых правок нельзя регистрировать в ядре ADR 0036"]
    for key in ENV29D_KEYS:
        rel = f"{_folder(base, key)}/lecture.ipynb"
        rec = _text_rec(key)
        assert _text_layer_errors(base, key, rel) == []
        assert core_files_errors(base, REPO, keys=[key]) == []
        tree_nb, base_nb = _head_nb(REPO, rel), _base_nb(base, rel)
        t_by, b_by = _by_cid(tree_nb), _by_cid(base_nb)
        reg = {cid for ids_ in rec.values() for cid in ids_}
        for task, ids in rec.items():
            sha = _later_commit(rel, task, LATER_FROM)
            assert sha is not None and _is_ancestor(base, sha), (key, task)
            p_nb, e_nb = _base_nb(f"{sha}^", rel), _base_nb(sha, rel)
            changed = sorted(_cell_id(c) for p, c in zip(p_nb["cells"], e_nb["cells"]) if p != c)
            assert changed == ids, f"{key}: коммит {task} меняет {changed}, запись называет {ids}"
            p_by, e_by = _by_cid(p_nb), _by_cid(e_nb)
            assert all(_text_cell_errors(f"ячейка {cid}", p_by[cid], e_by[cid]) == [] for cid in ids)

            def run(fn):
                late = json.loads(json.dumps(e_nb))
                fn(_by_cid(late))
                return _text_layer_errors(base, key, rel, late_nb=late, only=task)

            victim = ids[0]
            other = next(_cell_id(c) for c in e_nb["cells"]
                         if c["cell_type"] == "markdown" and _cell_id(c) and _cell_id(c) not in reg and _src(c).strip())
            code = next(_cell_id(c) for c in e_nb["cells"] if c["cell_type"] == "code" and _cell_id(c))
            assert other is not None and code is not None

            def word(by, cid):
                lines = _src_lines(by[cid])
                by[cid]["source"] = [lines[0].rstrip("\n") + " слово\n"] + lines[1:]

            cases = [
                (lambda by: _with_lines(by[victim], " 12345\n"), victim, "добавлены числа"),
                (lambda by: by[victim].__setitem__("outputs", [{"output_type": "stream", "name": "stdout",
                                                                "text": ["x\n"]}]), victim, "outputs изменён"),
                (lambda by: by[victim].setdefault("metadata", {}).__setitem__("env29d", True), victim, "metadata изменён"),
                (lambda by: _with_lines(by[code], "x = 1\n"), code, "больше, чем source"),
                (lambda by: word(by, other), other, "больше, чем source"),
                (lambda by: by[victim].__setitem__("source", p_by[victim]["source"]), victim, "мертва"),
            ]
            for fn, cid, what in cases:
                errs = run(fn)
                assert len(errs) == 1 and cid in errs[0] and what in errs[0], (key, task, cid, what, errs)
            # текст без новых чисел — норма слоя; метка H_0 — не число
            assert run(lambda by: word(by, victim)) == []
            assert run(lambda by: _with_lines(by[victim], "отвергаем $H_0$ на уровне $\\alpha$\n")) == []
        # мёртвая запись на дереве: записанная ячейка возвращена к базе
        dead = rec[sorted(rec)[0]][0]
        tree = json.loads(json.dumps(tree_nb))
        _by_cid(tree)[dead]["source"] = b_by[dead]["source"]
        errs = _text_layer_errors(base, key, rel, tree_nb=tree)
        assert len(errs) == 1 and dead in errs[0] and errs[0].endswith("мертва: ячейка на дереве не отличается от базы"), errs


def test_neg_env29d_number_predicate_unit():
    """ENV-29d, предикат записанной ячейки: новое число и ключ сверх source (outputs, metadata, id) — красный; убранное
    число, метка H_0/H_1, замена числа (правило ENV-09: числа меняются свободно) — зелёные."""
    def md(s, **kw):
        return {"cell_type": "markdown", "id": "c", "metadata": {}, "source": [s], **kw}

    b = md("уровень 5%: отвергаем $H_0$\n")
    assert _text_cell_errors("x", b, md("уровень 5%: отвергаем $H_{1}$; это не гарантия\n")) == []
    assert _text_cell_errors("x", b, md("отвергаем $H_0$\n")) == []                       # число убрано
    assert _text_cell_errors("x", b, md("уровень 7%: отвергаем $H_0$\n")) == []            # замена числа — правило ENV-09
    errs = _text_cell_errors("x", b, md("уровень 5%: мощность 80%\n"))
    assert len(errs) == 1 and errs[0].startswith("x: добавлены числа ['80']"), errs
    errs = _text_cell_errors("x", md("без чисел\n"), md("значимо на уровне 0,05\n"))
    assert len(errs) == 1 and errs[0].startswith("x: добавлены числа ['0,05']"), errs
    assert _text_cell_errors("x", b, md("уровень 5%: отвергаем $H_0$\n", outputs=[])) == ["x: outputs изменён"]
    assert _text_cell_errors("x", b, md("уровень 5%: отвергаем $H_0$\n", id="d")) == ["x: id изменён"]


def test_neg_env29d_text_detectors(base, tmp_path):
    """ENV-29d, детекторы слоя на копии коммита задачи ENV-29d лекций 02 и 08: правка code-ячейки, подмена outputs, новое
    число и metadata в записанной ячейке, слово в markdown-ячейке вне записи — красный; слово или метка H_0 в записанной
    ячейке без нового числа и нетронутая копия — зелёные. ENV-43: ячейка записи, позже записанная по sha256 (PINNED_ALL),
    под мутации «вне записи» не берётся, а в состоянии коммита ENV-29d красна сообщением правила sha256 — допуск текстового
    слоя к ней больше не применяется."""
    for key in ENV29D_KEYS:
        rel = f"{_folder(base, key)}/lecture.ipynb"
        rec = _text_rec(key)
        ids = [cid for v in rec.values() for cid in v]
        rev = _later_commit(rel, "ENV-29d", LATER_FROM)
        assert rev is not None, key
        pristine = {(rev, key): _lec_copy(tmp_path / f"pristine-{key}", base, rev, key)}

        def run(fn):
            return core_files_errors(base, _mutated(base, pristine, tmp_path, rev, key, fn), keys=[key])

        head_nb = _load(_lec_nb(pristine[(rev, key)], base, key))
        victim = next(cid for cid in ids if (key, cid) not in PINNED_ALL)   # ENV-38: л08/11 позже записана по sha256
        # ENV-43: записанная по sha256 ячейка (PINNED_ALL) под «code-ячейку вне записи» не берётся: её правка красна
        # сообщением правила sha256 (test_neg_env43_pinned_detectors)
        code = next(_cell_id(c) for c in head_nb["cells"]
                    if c["cell_type"] == "code" and _cell_id(c) and (key, _cell_id(c)) not in PINNED_ALL)
        other = next(_cell_id(c) for c in head_nb["cells"]
                     if c["cell_type"] == "markdown" and _cell_id(c) not in ids and _cell_id(c) and _src(c).strip())
        # ENV-43: л02/24 позже записана по sha256 (PINNED_EDITS_43), и допуск текстового слоя к ней не применяется: состояние
        # коммита ENV-29d в этой ячейке красно сообщением правила sha256, прочие ячейки копии — зелёные
        superseded = sorted(cid for cid in ids if (key, cid) in PINNED_ALL)
        assert superseded == {"02": ["gM_Ap0KwRdda"], "08": [ENV38_MD]}.get(key, [])   # ENV-43: л02/24; ENV-38: л08/11
        known = run(lambda nb: None)   # постоянные ошибки копии: состояние ENV-29d в ячейках, позже записанных по sha256
        assert len(known) == len(superseded) and all(
            e.endswith(f"({cid}): source не совпадает с зарегистрированным {PINNED_ALL[(key, cid)]['task']} (sha256)")
            for e, cid in zip(known, superseded)), (key, known)

        def added(fn):
            """Ошибки мутации сверх постоянных ошибок копии (known — по одной на ячейку, позже записанную по sha256)."""
            return [e for e in run(fn) if e not in known]

        errs = added(lambda nb: _with_lines(_by_cid(nb)[code], "x = 1\n"))
        assert len(errs) == 1 and code in errs[0] and "source изменён" in errs[0], (key, errs)
        for fn, what in (
            (lambda nb: _by_cid(nb)[victim].__setitem__("outputs", [{"output_type": "stream", "name": "stdout",
                                                                     "text": ["x\n"]}]), "outputs изменён"),
            (lambda nb: _with_lines(_by_cid(nb)[victim], " 12345\n"), "добавлены числа"),
            (lambda nb: _by_cid(nb)[victim].setdefault("metadata", {}).__setitem__("env29d", True), "metadata изменён"),
        ):
            errs = added(fn)
            assert len(errs) == 1 and f"({victim}): {what}" in errs[0], (key, what, errs)
        src = _src(_by_cid(head_nb)[other])
        errs = added(lambda nb: _by_cid(nb)[other].__setitem__("source", [src.rstrip("\n") + " слово\n"]))
        assert len(errs) == 1 and errs[0].endswith(f"({other}): source изменён вне чисел"), (key, errs)
        # в записанной ячейке текст можно менять — лишь бы без нового числа
        for tail in (" слово\n", "$H_0$ отвергнута на уровне $\\alpha$\n"):
            src = _src(_by_cid(head_nb)[victim])
            assert added(lambda nb, src=src, tail=tail: _by_cid(nb)[victim].__setitem__(
                "source", [src.rstrip("\n") + tail])) == [], (key, tail)


def test_pos_env09_allowed_edits_on_base_copy(base, lec_pristine, tmp_path):
    """ENV-09, положительный контроль на материале базы: ровно разрешённые правки (SEED в первой code-ячейке,
    outputs, числа markdown; вне ядра — явный сид вызова) проходят; с лишней строкой кода — красный. В первой
    code-ячейке л03 (запись PINNED_ALL, слой ENV-42a) строка SEED менять нельзя — там правило sha256, допуск ENV-09
    показан на л01, а его отказ для л03/2 — test_neg_env42a_pinned_detectors. ENV-46: markdown-ячейка под мутацию чисел
    берётся вне записанных ячеек анимаций (их `source` сверяется по sha256)."""
    def allowed(nb, key):
        first = _code(nb)[0]
        if (key, _cell_id(first)) not in PINNED_ALL:
            _with_lines(first, "SEED = 2026  # сид занятия\n")
        _code(nb)[-1]["outputs"] = [{"output_type": "stream", "name": "stdout", "text": ["новый вывод\n"]}]
        md = next(c for i, c in enumerate(nb["cells"]) if c["cell_type"] == "markdown" and re.search(r"\d", _src(c))
                  and (key, _cell_id(c) or f"#{i}") not in PINNED_EDITS_46["cells"])   # ENV-46: анимации — по sha256
        md["source"] = [NUM.sub("99", _src(md))]
        if key not in ADR_CORE:
            _with_lines(_code(nb)[-1], "np.random.seed(SEED)\n")

    for key in ENV09_LECTURES:
        if key == "01":
            # L01-01: правило ENV-09 для лекции 01 заменено слоем L01-01 — положительный контроль перенесён
            # в test_l0101_pinned_layer_guards (ровно зарегистрированное состояние проходит);
            # детектор «лишняя строка кода» краснеет ошибками слоя L01-01.
            assert core_files_errors(base, REPO, keys=[key]) == []
            errs = core_files_errors(base, _mutated(base, lec_pristine, tmp_path, "HEAD", key,
                                                    lambda nb: _with_lines(_code(nb)[0], "x = 1\n")), keys=[key])
            assert errs, 'лишняя строка в переработанной л01 не поймана слоем L01-01'
            continue
        errs = core_files_errors(base, _mutated(base, lec_pristine, tmp_path, base, key,
                                                lambda nb: allowed(nb, key)), keys=[key])
        assert errs == [], (key, errs)

        def extra(nb, key=key):
            allowed(nb, key)
            _with_lines(_code(nb)[0], "x = 1\n")
        errs = core_files_errors(base, _mutated(base, lec_pristine, tmp_path, base, key, extra), keys=[key])
        first = _code(_base_nb(base, f"{_folder(base, key)}/lecture.ipynb"))[0]
        assert len(errs) == 1 and _source_edit_msg(key, first) in errs[0], (key, errs)


def test_neg_6_counts_decreased(base, head):
    p = _nb_path(base, head, "П2")
    nb = _load(p)
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            c["source"] = [re.sub(r"\bassert\b", "pass  #", _src(c))]
    _save(p, nb)
    errs = counts_errors(base, head, keys=["П2"])
    assert any("assert" in e for e in errs), errs
    for c in nb["cells"]:
        c.get("metadata", {}).pop("tags", None)
    _save(p, nb)
    assert any("solution" in e for e in counts_errors(base, head, keys=["П2"]))


def test_neg_7_positive_control_additions(base, head, calc_pristine, tmp_path):
    """Допустимые дополнения: новые ячейки с новыми id в П3 и новая функция + строка в __main__ в генераторе П4.
    ENV-37c: генератор П4 зарегистрирован целиком (PINNED_EDITS_37C), поэтому правило AST проверяется на паре
    исходников (`generator_ast_errors_src` — дополнения допустимы), а на дереве то же дополнение краснеет
    сообщением записи: зарегистрированный файл заморожен по sha256 (это строже, чем «дополнения разрешены»)."""
    def add_cells(nb):
        nb["cells"].append({"cell_type": "markdown", "id": "ai-new-md", "metadata": {}, "source": ["## Новый раздел"]})
        nb["cells"].append({"cell_type": "code", "id": "ai-new-code", "metadata": {}, "execution_count": None,
                            "outputs": [], "source": ["assert 1 + 1 == 2"]})

    p = _nb_path(base, head, "П3")
    nb = _load(p)
    add_cells(nb)
    _save(p, nb)
    # критерий 4 после ENV-09e сверяет с базой + слой outputs: норма — копия HEAD (базовая копия красна по outputs слоя)
    calc = _calc_mutated(calc_pristine, tmp_path, "П3", add_cells)
    assert calc_cells_errors(base, calc, keys=["П3"]) == []
    assert counts_errors(base, head) == []
    g = _gen_path(base, head)
    orig = g.read_text(encoding="utf-8")
    src = orig.replace('\n\nif __name__ == "__main__":', '\n\ndef check_scenario(df):\n    assert len(df) > 0\n\n\nif __name__ == "__main__":')
    src = src.rstrip("\n") + '\n    check_scenario(df)\n'
    assert generator_ast_errors_src(orig, src, "П4") == []      # правило AST дополнения допускает
    g.write_text(src, encoding="utf-8")
    assert "check_scenario" in g.read_text(encoding="utf-8")
    assert generator_ast_errors(base, head) == [
        f"П4: generate_data.py не совпадает с зарегистрированным {ENV37C_TASK} (sha256)"]


def test_neg_8_p3_stub_and_socket_block_network(tmp_path):
    """AI04-INV-4 (в), DL-05 (1): заглушка kagglehub и подмена socket.socket бросают исключение."""
    for body, text in (("import kagglehub; kagglehub.dataset_download('x/y')", "kagglehub.dataset_download вызван"),
                       ("import socket; socket.socket()", "socket.socket")):
        p = subprocess.run([sys.executable, "-I", "-c", _P3_GUARD + body], cwd=tmp_path, capture_output=True)
        assert p.returncode != 0 and text in p.stderr.decode("utf-8", "replace"), (body, p.stderr[-300:])
    ok = subprocess.run([sys.executable, "-I", "-c", _P3_GUARD], cwd=tmp_path, capture_output=True)
    assert ok.returncode == 0, ok.stderr


def test_neg_9_p3_generate_branching_guard(base, head, tmp_path):
    """DL-05 (2): ветвление/цикл/comprehension в generate П3 ловится; на базе их нет."""
    g = Path(head) / _folder(base, "П3") / GENERATORS["П3"]
    orig = g.read_text(encoding="utf-8")
    assert p3_branching_errors_src(orig, "база") == []
    marker = "    rng = np.random.default_rng(seed)\n"
    assert marker in orig
    for extra in ("    if seed:\n        pass\n", "    x = 1 if seed else 2\n", "    for _ in range(1):\n        pass\n",
                  "    while False:\n        pass\n", "    y = [i for i in range(2)]\n"):
        g.write_text(orig.replace(marker, marker + extra, 1), encoding="utf-8")
        errs = generator_run_errors_p3(base, head, tmp_path / "w")
        assert errs and "появилось" in errs[0], (extra, errs)


# ---------------------------------------------------------------- слой ENV-09e для П3/П4: защита записи и детекторы
# Материал: practice.ipynb П3/П4 с HEAD (git archive; на дереве — база + слой ENV-09e). Копия базы по П3/П4 теперь
# отличается от нормы ещё и outputs слоя, поэтому негативные тесты выше на ней проверяются через any(...), а детекторы
# «ровно одна ошибка» — на копиях HEAD. Каждая мутация — на свежей копии; нетронутая копия проходит критерию 4.

def _rel(base, key):
    return f"{_folder(base, key)}/practice.ipynb"


@pytest.fixture(scope="module")
def calc_pristine(tmp_path_factory, base):
    """{занятие: копия папки семинара с HEAD} — норма критерия 4 после ENV-09e."""
    return {key: _lec_copy(tmp_path_factory.mktemp(f"calc-{key}"), base, "HEAD", key) for key in CALC_KEYS}


def _calc_mutated(calc_pristine, tmp_path, key, fn) -> Path:
    """Свежий каталог с копией practice.ipynb семинара key (HEAD) и мутацией fn(nb) — материал детекторов критерия 4."""
    root = Path(tempfile.mkdtemp(dir=tmp_path, prefix="calc-"))
    src = next(calc_pristine[key].rglob("practice.ipynb"))
    dst = root / src.relative_to(calc_pristine[key])
    dst.parent.mkdir(parents=True)
    shutil.copy(src, dst)
    nb = _load(dst)
    fn(nb)
    _save(dst, nb)
    return root


def test_env09e_calc_copies_pass(base, calc_pristine):
    """ENV-09e, положительный контроль: нетронутые копии HEAD (П3, П4) проходят критерию 4; записи LATER_EDITS живые,
    слой меняет относительно базы только outputs (+ одна строка SEED в первой code-ячейке там, где её не было)."""
    for key in CALC_KEYS:
        assert calc_cells_errors(base, calc_pristine[key], keys=[key]) == [], key
        errs = _later_edit_errors(base, key, _rel(base, key))
        assert errs == [], errs
        b_nb = _base_nb(base, _rel(base, key))
        e_by_id = _by_id(_effective_nb(base, key, _rel(base, key), LATER_FROM))
        moved = [c["id"] for c in _code_cells(b_nb) if c.get("outputs") != e_by_id[c["id"]].get("outputs")]
        print(f"\n{key}: слой {LATER_EDITS[key]} перенёс outputs в {len(moved)} базовых code-ячейках из {len(_code_cells(b_nb))}")


def test_neg_env09e_later_edit_guards(base):
    """ENV-09e, детекторы защиты записи (версия слоя подменяется в памяти): слой, который меняет metadata или строку
    кода, добавляет вторую строку SEED (П4) либо строку SEED туда, где она уже есть (П3), удаляет базовую ячейку
    или совпадает с базой (мёртвая запись), — красный; без слоя (later_from до коммитов ENV-09e-p3/p4) HEAD красный
    ровно по перенесённым ячейкам."""
    for key in CALC_KEYS:
        rel = _rel(base, key)
        b_nb = _base_nb(base, rel)
        e_nb = _effective_nb(base, key, rel, LATER_FROM)      # норма критерия 4 (для П3 — ноутбук коммита записи ENV-37d)
        # защита записи LATER_EDITS — о версии самого слоя ENV-09 (ENV-37d в П3 новее слоя и в эту проверку не входит)
        layer_nb = _base_nb(_chain_commit(rel, LATER_EDITS[key], LATER_FROM), rel)
        first, last = _code_cells(b_nb)[0]["id"], _code_cells(b_nb)[-1]["id"]

        def run(fn):
            late = json.loads(json.dumps(layer_nb))
            fn(_by_id(late), late)
            return _later_edit_errors(base, key, rel, late_nb=late)

        assert _later_edit_errors(base, key, rel, later_from=base), "слой без коммита задачи не пойман"
        errs = run(lambda by_id, nb: by_id[first].setdefault("metadata", {}).__setitem__("env09e", True))
        assert len(errs) == 1 and "ключ 'metadata'" in errs[0], (key, errs)
        errs = run(lambda by_id, nb: _with_lines(by_id[last], "x = 1\n"))
        assert len(errs) == 1 and errs[0].endswith("source изменён (сверх строки SEED и явного сида)"), (key, errs)
        errs = run(lambda by_id, nb: _with_lines(by_id[last], "SEED = 2026\n"))
        assert errs and all("строка SEED" in e or "дубль запрещён" in e for e in errs), (key, errs)
        errs = run(lambda by_id, nb: _with_lines(by_id[first], "SEED = 2026\n"))
        if key == "П4":     # строка SEED добавлена слоем в cell-002: вторая — дубль
            assert len(errs) == 1 and "задублирована" in errs[0], (key, errs)
        else:               # в П3 строка SEED на базе уже есть (cell-004): новая строка — дубль
            assert errs and any("дубль запрещён" in e for e in errs), (key, errs)
        errs = run(lambda by_id, nb: nb["cells"].remove(by_id[last]))
        assert len(errs) == 1 and "удаляет базовую code-ячейку" in errs[0], (key, errs)
        assert any("мертва" in e for e in _later_edit_errors(base, key, rel, late_nb=b_nb)), key
        # без слоя: HEAD красный ровно по ячейкам и ключам, которые слой изменил (outputs; в П4 — ещё SEED cell-002).
        # ENV-37c: ячейки его записи (PINNED_EDITS_37C) в этот счёт не входят — их source принимается по sha256,
        # а outputs в записанной code-ячейке — по правилу ENV-09; прочие ячейки проверяются, как прежде.
        # ENV-37d (П3): его source принимается по sha256 (в счёт не входит), а до коммита записи норма outputs — база,
        # поэтому outputs записанных code-ячеек входит в счёт наравне с прочими.
        before = _git("rev-parse", _chain_commit(rel, LATER_EDITS[key], LATER_FROM) + "^").decode().strip()
        e_by_id = _by_id(e_nb)
        skip_all = set(PINNED_EDITS_37C.get(key, {}).get("cells", {}))
        skip_src = skip_all | set(PINNED_EDITS_37D.get(key, {}).get("cells", {}))
        expected = sorted(f"{key}: ячейка {c['id']}: {'source изменён' if k == 'source' else 'outputs изменены'}"
                          for c in _code_cells(b_nb) if c["id"] not in skip_all for k in ("outputs", "source")
                          if (k == "outputs" or c["id"] not in skip_src) and c.get(k) != e_by_id[c["id"]].get(k))
        assert expected and all("outputs изменены" in e for e in expected if key == "П3"), key
        assert sorted(calc_cells_errors(base, REPO, keys=[key], later_from=before)) == expected, key


def test_neg_env09e_calc_detectors(base, calc_pristine, tmp_path):
    """ENV-09e, детекторы критерия 4 на копиях HEAD (П3, П4) — ровно одна ошибка на мутацию: outputs, execution_count,
    metadata, тег solution, строка кода и строка SEED (в первой и в последней code-ячейке; SEED сверх добавленной
    слоем — тоже красная), удаление базовой ячейки, перестановка ячеек."""
    for key in CALC_KEYS:
        nb = _load(_nb_path(base, calc_pristine[key], key))
        base_cells = [c for c in _code(nb) if c["id"] in {b["id"] for b in _code_cells(_base_nb(base, _rel(base, key)))}]
        with_out = next(c for c in base_cells if c.get("outputs"))["id"]
        sol = next(c for c in base_cells if _is_solution(c))["id"]
        first, last, victim = _code(nb)[0]["id"], _code(nb)[-1]["id"], base_cells[5]["id"]
        swap = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code"][2:4]

        def run(fn):
            return calc_cells_errors(base, _calc_mutated(calc_pristine, tmp_path, key, fn), keys=[key])

        def outputs(nb):
            c = _by_id(nb)[with_out]
            container, k = _first_str_leaf(c["outputs"])
            container[k] = container[k][:-1] + ("0" if container[k][-1] != "0" else "1")

        def tags_off(nb):
            m = _by_id(nb)[sol]["metadata"]
            m["tags"] = [t for t in m.get("tags", []) if t != "solution"]

        def swap_cells(nb):
            i, j = swap
            nb["cells"][i], nb["cells"][j] = nb["cells"][j], nb["cells"][i]

        assert run(lambda nb: None) == [], key
        cases = [
            (outputs, f"ячейка {with_out}: outputs изменены"),
            (lambda nb: _by_id(nb)[with_out].__setitem__("execution_count", 99), "execution_count изменён"),
            (lambda nb: _by_id(nb)[with_out].setdefault("metadata", {}).__setitem__("env09e", True), "metadata изменён"),
            (tags_off, f"ячейка {sol}: tag solution изменён"),
            (lambda nb: _with_lines(_by_id(nb)[first], "x = 1\n"), f"ячейка {first}: source изменён"),
            (lambda nb: _with_lines(_by_id(nb)[last], "x = 1\n"), f"ячейка {last}: source изменён"),
            (lambda nb: _with_lines(_by_id(nb)[first], "SEED = 2026\n"), f"ячейка {first}: source изменён"),
            (lambda nb: _with_lines(_by_id(nb)[last], "SEED = 2026\n"), f"ячейка {last}: source изменён"),
            (lambda nb: nb["cells"].remove(_by_id(nb)[victim]), f"ячейка {victim}: missing"),
            (swap_cells, "order"),
        ]
        for fn, want in cases:
            errs = run(fn)
            assert len(errs) == 1 and want in errs[0], (key, want, errs)

# ---------------------------------------------------------------- слой ENV-42b (правки по подтверждённым дефектам: ожидаемое содержимое)

ENV42B_KEYS = ["05", "07", "08"]
ENV42B_ADR = "docs/decisions/0042-core-text-edit-layer.md"   # исключение для ядра (л07/35) названо здесь строкой решения
ENV42B_ADR_LINE = "ENV-42b: текст ядра л07/35 исправлен по подтверждённому дефекту (Type M 1.125 при мощности 0.800), правило `ENV-09` для этой ячейки заменено проверкой по зарегистрированному sha256"   # решение ведущего 2026-12-12 — слово в слово


@pytest.fixture(scope="module")
def env42b_pristine(tmp_path_factory, base):
    """{(ревизия, ключ): копия папки лекции} — источник мутаций слоя ENV-42b (HEAD — с правками, база — без них)."""
    return {(rev, key): _lec_copy(tmp_path_factory.mktemp(f"lec-env42b-{rev[:7]}-{key}"), base, rev, key)
            for rev in ("HEAD", base) for key in ENV42B_KEYS}


def _env42b_rel(base: str, key: str) -> str:
    return f"{_folder(base, key)}/lecture.ipynb"


def _env42b_touch(cell: dict) -> None:
    """Один символ в source (последний); представление — список строк или строка — сохраняется."""
    lines = _src_lines(cell)
    lines[-1] = lines[-1][:-1] + ("а" if lines[-1][-1] != "а" else "б")
    cell["source"] = lines if isinstance(cell.get("source"), list) else "".join(lines)


def _env42b_append(cell: dict, line: str) -> None:
    """Добавить строку в конец source, сохранив представление (список строк или строка)."""
    if isinstance(cell.get("source"), list):
        src = list(cell["source"])
        if src and not src[-1].endswith("\n"):
            src[-1] += "\n"
        cell["source"] = src + [line]
    else:
        cell["source"] = cell["source"] + ("" if cell["source"].endswith("\n") else "\n") + line


def test_env42b_pinned_layer_guards(base):
    """ENV-42b, защита записи PINNED_EDITS на настоящем дереве (критерий 1 с записью — test_inv_1_core_bytes_equal_base):
    (0) запись называет одну задачу ENV-42b и только занятия л05, л07, л08 — чужие слои (л01 — ENV-40/ENV-42a,
        л13, л14, л16, л17 — ENV-42d) она не покрывает;
    (1) в ядре ADR 0036 записана ровно л07/35, и это исключение названо в ADR 0042 строкой решения ENV42B_ADR_LINE;
    (2) запись живая: каждая записанная ячейка на дереве отличается от базы по source и её sha256 совпадает
        с зарегистрированным; её id уникален в ноутбуке;
    (3) запись точная: критерий 1 по л05, л07, л08 зелёный — иных правок сверх правила ENV-09 в них нет."""
    assert {rec["task"] for rec in PINNED_EDITS.values()} == {"ENV-42b"}
    assert {k for k, _ in PINNED_EDITS} == set(ENV42B_KEYS)
    assert sorted(k for k, _ in PINNED_EDITS if k in ADR_CORE) == ["07"]
    assert ENV42B_ADR_LINE in (REPO / ENV42B_ADR).read_text(encoding="utf-8"), \
        "исключение для ядра не названо в ADR 0042 строкой решения"
    for key in ENV42B_KEYS:
        assert _pinned_layer_errors(base, key) == [], key
    for (key, cid), rec in sorted(PINNED_EDITS.items()):
        h_nb = _head_nb(REPO, _env42b_rel(base, key))
        h = _by_cid(h_nb)[cid]
        assert hashlib.sha256(_src(h).encode("utf-8")).hexdigest() == rec["sha256"], (key, cid)
        assert sum(_cell_id(c) == cid for c in h_nb["cells"]) == 1, (key, cid)
    assert core_files_errors(base, REPO, keys=ENV42B_KEYS) == []


def test_neg_env42b_pinned_detectors(base, env42b_pristine, tmp_path):
    """ENV-42b, детекторы на копиях л05, л07, л08 — ровно одна ошибка на мутацию: один символ в source записанной ячейки;
    metadata и тип записанной ячейки; outputs в записанной markdown-ячейке; слово в markdown-ячейке и строка кода
    в ячейке вне записи; мёртвая запись (source возвращён к базе) — красная у защиты записи. Нетронутая копия HEAD
    и нетронутая копия базы зелёные; outputs записанной code-ячейки меняются свободно — правило ENV-09 слой не отбирает."""
    def run(key, fn, rev="HEAD"):
        return core_files_errors(base, _mutated(base, env42b_pristine, tmp_path, rev, key, fn), keys=[key])

    def dead(key, fn):
        return _pinned_layer_errors(base, key, head=_mutated(base, env42b_pristine, tmp_path, "HEAD", key, fn))

    def word(by, cid):
        c = by[cid]
        lines = _src_lines(c)
        lines[-1] = lines[-1].rstrip("\n") + " слово\n"
        c["source"] = lines if isinstance(c.get("source"), list) else "".join(lines)

    for key in ENV42B_KEYS:
        ids = sorted(cid for k, cid in PINNED_EDITS if k == key)
        by = _by_cid(_load(_lec_nb(env42b_pristine[("HEAD", key)], base, key)))
        base_by = _by_cid(_base_nb(base, _env42b_rel(base, key)))
        md = next(_cell_id(c) for c in by.values()
                  if c["cell_type"] == "markdown" and _cell_id(c) and _cell_id(c) not in ids
                  and not (key == "03" and (key, _cell_id(c)) in PINNED_EDITS_VIS26["marks"])
                  and _src(c).strip())
        code = next(_cell_id(c) for c in by.values()
                    if c["cell_type"] == "code" and _cell_id(c) and _cell_id(c) not in ids)
        assert run(key, lambda nb: None) == [] and dead(key, lambda nb: None) == [], key
        assert run(key, lambda nb: None, rev=base) == [], key          # нетронутая копия базы проходит критерий 1
        for cid in ids:
            cases = [
                (lambda nb, cid=cid: _env42b_touch(_by_cid(nb)[cid]),
                 f"({cid}): source не совпадает с зарегистрированным ENV-42b (sha256)"),
                (lambda nb, cid=cid: _by_cid(nb)[cid].setdefault("metadata", {}).__setitem__("env42b", True),
                 f"({cid}): metadata изменён"),
                (lambda nb, cid=cid: _by_cid(nb)[cid].__setitem__("cell_type", "raw"), f"({cid}): тип изменён"),
            ]
            if by[cid]["cell_type"] == "markdown":
                cases.append((lambda nb, cid=cid: _by_cid(nb)[cid].__setitem__("outputs", []), f"({cid}): outputs изменён"))
            else:
                assert run(key, lambda nb, cid=cid: _by_cid(nb)[cid].__setitem__(
                    "outputs", [{"output_type": "stream", "name": "stdout", "text": ["перевыполнение"]}])) == [], (key, cid)
            if (key, cid) in PINNED_EDITS_VIS26["marks"]:
                # Предсуществующее пересечение (не VIS-30): ENV-42b-запись 05/78 (c82d5e19276f) одновременно
                # markdown-тезис VIS-26; _notebook_errors перехватывает её веткой VIS-26 раньше ENV-42b и даёт
                # сообщения VIS-26. Проверяем ровно один красный ответ с фактическим хвостом (не ослабляя: мутация
                # по-прежнему красная, ровно одна ошибка).
                v26_tails = {"source не совпадает с зарегистрированным ENV-42b (sha256)": "source изменён вне чисел",
                             "metadata изменён": "metadata изменён",
                             "тип изменён": "cell_type изменён",
                             "outputs изменён": "outputs изменён"}
                new_cases = []
                for fn, want in cases:
                    tail = next((v for k, v in v26_tails.items() if want.endswith(k)), None)
                    assert tail is not None, want
                    new_cases.append((fn, f"({cid}): {tail}"))
                cases = new_cases
            for fn, want in cases:
                errs = run(key, fn)
                assert len(errs) == 1 and errs[0].endswith(want), (key, want, errs)
            revert = lambda nb, cid=cid: _by_cid(nb)[cid].__setitem__("source", base_by[cid]["source"])   # мёртвая запись
            assert run(key, revert) == [], key                                          # отклонения от базы нет
            errs = dead(key, revert)
            assert len(errs) == 1 and cid in errs[0] and errs[0].endswith("мертва: ячейка на дереве не отличается от базы"), (key, errs)
            errs = dead(key, lambda nb, cid=cid: nb["cells"].remove(_by_cid(nb)[cid]))
            assert len(errs) == 1 and f"запись {cid} (ENV-42b): ячейка на дереве или на базе не найдена" in errs[0], (key, errs)
        outside = [
            (lambda by: word(by, md), md, "source изменён вне чисел"),
            (lambda by: _env42b_append(by[code], "x = 1\n"), code, "source изменён (сверх строки SEED и явного сида)"),
        ]
        for fn, cid, want in outside:
            errs = run(key, lambda nb, fn=fn: fn(_by_cid(nb)))
            assert len(errs) == 1 and errs[0].endswith(f"({cid}): {want}"), (key, cid, errs)


# ---------------------------------------------------------------- слой ENV-42a в л03/л04 (правки по подтверждённым дефектам: ожидаемое содержимое)

ENV42A_KEYS = sorted({k for k, _ in PINNED_EDITS_42A})
ENV42A_ADR = "docs/decisions/0042-core-text-edit-layer.md"   # допуск для ядра (л03/2, 8, 30) назван здесь строкой решения
ENV42A_ADR_LINE = "ENV-42a: л03/2,8,30 и л04/64,65 — снятие подтверждённых дефектов ревизии (критерий Уэлча, «%» вместо «п.п.», граница Бонферрони против Холма), регистрация по sha256 содержимого"   # решение ведущего 2026-12-12 — слово в слово
ENV42A_IDS = {"03": ["gen002", "gen008", "gen030"], "04": ["2EVl6bRckNbo", "pp4kMHtIqYtG"]}   # занятие -> записанные ячейки


@pytest.fixture(scope="module")
def env42a_pristine(tmp_path_factory, base):
    """{(ревизия, ключ): копия папки лекции} — источник мутаций слоя ENV-42a (HEAD — с правками, база — без них)."""
    return {(rev, key): _lec_copy(tmp_path_factory.mktemp(f"lec-env42a-{rev[:7]}-{key}"), base, rev, key)
            for rev in ("HEAD", base) for key in ENV42A_KEYS}


def _env42a_word(cell: dict) -> None:
    """Добавить слово в последнюю строку source, сохранив представление (список строк или строка)."""
    lines = _src_lines(cell)
    lines[-1] = lines[-1].rstrip("\n") + " слово\n"
    cell["source"] = lines if isinstance(cell.get("source"), list) else "".join(lines)


def _env42a_nums(cell: dict) -> None:
    """Заменить числа в source (представление — список строк — сохраняется)."""
    cell["source"] = [NUM.sub("99", _src(cell))]


def test_env42a_pinned_layer_guards(base):
    """ENV-42a, защита записи PINNED_EDITS_42A на настоящем дереве (критерий 1 с записью — test_inv_1_core_bytes_equal_base):
    (0) запись называет одну задачу ENV-42a и ровно ячейки ENV42A_IDS занятий л03, л04; запись ENV-42b не расширена;
    (1) в ядре ADR 0036 записан ровно л03, и допуск назван в ADR 0042 строкой решения ENV42A_ADR_LINE;
    (2) запись ожидает свой коммит: для л03 и л04 это один коммит задачи ENV-42a, новее базы; он меняет ноутбук только
        в записанных ячейках (и outputs перевыполнения), и запись зарегистрировала ровно его состояние;
    (3) запись живая: каждая записанная ячейка на дереве отличается от базы по source, её sha256 совпадает
        с зарегистрированным, её id уникален в ноутбуке;
    (4) запись точная: критерий 1 по л03, л04 зелёный — иных правок сверх правила ENV-09 в них нет;
    (5) детекторы защиты (2): пока коммита задачи нет, коммит меняет ячейку вне записи, metadata записанной ячейки,
        ключ или число ячеек ноутбука, запись зарегистрировала не состояние коммита, запись мертва в коммите — красные,
        по одной ошибке; outputs любой code-ячейки коммит меняет свободно."""
    assert {rec["task"] for rec in PINNED_EDITS_42A.values()} == {"ENV-42a"}
    assert {k for k, _ in PINNED_EDITS_42A} == set(ENV42A_KEYS) == {"03", "04"}
    assert all(sorted(cid for k, cid in PINNED_EDITS_42A if k == key) == ENV42A_IDS[key] for key in ENV42A_KEYS)
    assert sorted({k for k, _ in PINNED_EDITS_42A if k in ADR_CORE}) == ["03"]   # в ядре — ровно л03
    # VIS-08a снял 3 ячейки l04 до позиций 64/65 (14, 35, 73) — индексы на дереве сдвинулись на 2 (64→62, 65→63);
    # ячейки ENV-42a по id и содержимому не менялись (строки решения — как прежде)
    # VIS-26 (пакет 3, л03): 25 новых md-ячеек сдвигают позиции записанных ENV-42a по индексу (8→11, 30→41; id те же)
    # VIS-26 (пакет 4, л04): 22 новых md-ячейки (после c38/c43/c45/c51/c53/c73) сдвигают записанные 04 (62→78, 63→79)
    assert {key: [i for i, c in enumerate(_head_nb(REPO, _env42b_rel(base, key))["cells"]) if _cell_id(c) in ENV42A_IDS[key]]
            for key in ENV42A_KEYS} == {"03": [2, 11, 41], "04": [78, 79]}
    assert ENV42A_ADR_LINE in (REPO / ENV42A_ADR).read_text(encoding="utf-8"), \
        "допуск для ядра не назван в ADR 0042 строкой решения"
    assert not set(PINNED_EDITS) & set(PINNED_EDITS_42A) \
        and set(PINNED_ALL) == set(PINNED_EDITS) | set(PINNED_EDITS_42A) | set(PINNED_EDITS_43) \
        | set(PINNED_EDITS_38)                                                          # ENV-43, ENV-38 — отдельные записи
    shas = set()
    for key in ENV42A_KEYS:
        rel = _env42b_rel(base, key)
        assert _pinned_task_errors(base, key, rel, PINNED_EDITS_42A) == [], key
        assert _pinned_layer_errors(base, key) == [], key
        shas.add(_later_commit(rel, "ENV-42a", LATER_FROM))
    assert len(shas) == 1 and None not in shas and all(_is_ancestor(base, s) for s in shas), shas
    for (key, cid), rec in sorted(PINNED_EDITS_42A.items()):
        rel = _env42b_rel(base, key)
        h_nb = _head_nb(REPO, rel)
        h = _by_cid(h_nb)[cid]
        assert hashlib.sha256(_src(h).encode("utf-8")).hexdigest() == rec["sha256"], (key, cid)
        assert sum(_cell_id(c) == cid for c in h_nb["cells"]) == 1, (key, cid)
        assert _src(h) != _src(_by_cid(_base_nb(base, rel))[cid]), (key, cid)
    assert core_files_errors(base, REPO, keys=ENV42A_KEYS) == []
    for key in ENV42A_KEYS:   # (5) детекторы защиты «запись ожидает свой коммит»
        rel = _env42b_rel(base, key)
        sha = _later_commit(rel, "ENV-42a", LATER_FROM)
        p_nb, e_nb = _base_nb(f"{sha}^", rel), _base_nb(sha, rel)
        p_by = _by_cid(p_nb)
        ids = ENV42A_IDS[key]
        rec_md = next(cid for cid in ids if p_by[cid]["cell_type"] == "markdown")
        rec_code = next(cid for cid in ids if p_by[cid]["cell_type"] == "code")
        md = next(cid for cid in p_by if p_by[cid]["cell_type"] == "markdown"
                  and cid and cid not in ids and _src(p_by[cid]).strip())
        code = next(cid for cid in p_by if p_by[cid]["cell_type"] == "code" and cid and cid not in ids)
        errs = _pinned_task_errors(base, key, rel, PINNED_EDITS_42A, later_from=f"{sha}^")
        assert len(errs) == 1 and errs[0] == f"{key}: нет коммита задачи 'ENV-42a', меняющего ноутбук позже базы (достижимого из {sha}^)", (key, errs)

        def run(fn):
            late = json.loads(json.dumps(e_nb))
            fn(_by_cid(late), late)
            return _pinned_task_errors(base, key, rel, PINNED_EDITS_42A, late_nb=late)

        for fn, want in (
                (lambda by, nb: _env42a_word(by[md]), f"({md}): изменена вне записи"),
                (lambda by, nb: _env42b_append(by[code], "x = 1\n"), f"({code}): изменена вне записи"),
                (lambda by, nb: _env42b_touch(by[rec_md]), f"запись {rec_md}: зарегистрированный sha256 не совпадает с source в коммите задачи {sha[:7]}"),
                (lambda by, nb: by[rec_md].__setitem__("source", p_by[rec_md]["source"]), f"запись {rec_md} мертва: коммит задачи её не меняет"),
                (lambda by, nb: by[rec_md].setdefault("metadata", {}).__setitem__("env42a", True), f"({rec_md}): коммит задачи меняет её сверх source"),
                (lambda by, nb: nb["metadata"].__setitem__("env42a", True), "ключ ноутбука 'metadata' изменён"),
                (lambda by, nb: nb["cells"].pop(), "число ячеек изменено"),
                (lambda by, nb: _env42a_word(nb["cells"][0]), f"ячейка 0 ({_cell_id(p_nb['cells'][0])}): изменена вне записи")):
            errs = run(fn)
            assert len(errs) == 1 and want in errs[0], (key, want, errs)
        for cid in (rec_code, code):   # outputs — обычное перевыполнение ENV-09, слой их не отбирает
            assert run(lambda by, nb, cid=cid: by[cid].__setitem__(
                "outputs", [] if by[cid].get("outputs") else [{"output_type": "stream", "name": "stdout", "text": ["x\n"]}])) == [], (key, cid)


def test_neg_env42a_pinned_detectors(base, env42a_pristine, tmp_path):
    """ENV-42a, детекторы на копиях л03 и л04 — ровно одна ошибка на мутацию: один символ в source записанной ячейки;
    metadata и тип записанной ячейки; outputs записанной markdown-ячейки; слово в markdown-ячейке и строка кода
    в ячейке вне записи; мёртвая запись (source возвращён к базе) и удалённая записанная ячейка — красные у защиты
    записи. Допуск ENV-09 к записанной ячейке не применяется: на копии базы числа в записанной markdown-ячейке и строка
    SEED в записанной первой code-ячейке л03 (правило ENV-09 их разрешает) — красные по sha256. Нетронутая копия HEAD
    и нетронутая копия базы зелёные; outputs записанной code-ячейки меняются свободно."""
    def run(key, fn, rev="HEAD"):
        return core_files_errors(base, _mutated(base, env42a_pristine, tmp_path, rev, key, fn), keys=[key])

    def dead(key, fn):
        return _pinned_layer_errors(base, key, head=_mutated(base, env42a_pristine, tmp_path, "HEAD", key, fn))

    def pinned_msg(cid):
        return f"({cid}): source не совпадает с зарегистрированным ENV-42a (sha256)"

    for key in ENV42A_KEYS:
        ids = ENV42A_IDS[key]
        head_nb = _load(_lec_nb(env42a_pristine[("HEAD", key)], base, key))
        by = _by_cid(head_nb)
        base_by = _by_cid(_base_nb(base, _env42b_rel(base, key)))
        md = next(_cell_id(c) for c in by.values()
                  if c["cell_type"] == "markdown" and _cell_id(c) and _cell_id(c) not in ids
                  and not (key == "03" and (key, _cell_id(c)) in PINNED_EDITS_VIS26["marks"])
                  and _src(c).strip())
        code = next(_cell_id(c) for c in by.values()
                    if c["cell_type"] == "code" and _cell_id(c) and _cell_id(c) not in ids)
        assert run(key, lambda nb: None) == [] and dead(key, lambda nb: None) == [], key
        assert run(key, lambda nb: None, rev=base) == [], key          # нетронутая копия базы проходит критерий 1
        for cid in ids:
            cases = [
                (lambda nb, cid=cid: _env42b_touch(_by_cid(nb)[cid]), pinned_msg(cid)),
                (lambda nb, cid=cid: _by_cid(nb)[cid].setdefault("metadata", {}).__setitem__("env42a", True),
                 f"({cid}): metadata изменён"),
                (lambda nb, cid=cid: _by_cid(nb)[cid].__setitem__("cell_type", "raw"), f"({cid}): тип изменён"),
            ]
            if by[cid]["cell_type"] == "markdown":
                cases.append((lambda nb, cid=cid: _by_cid(nb)[cid].__setitem__("outputs", []), f"({cid}): outputs изменён"))
            else:
                assert run(key, lambda nb, cid=cid: _by_cid(nb)[cid].__setitem__(
                    "outputs", [{"output_type": "stream", "name": "stdout", "text": ["перевыполнение"]}])) == [], (key, cid)
            for fn, want in cases:
                errs = run(key, fn)
                assert len(errs) == 1 and errs[0].endswith(want), (key, want, errs)
            if by[cid]["cell_type"] == "markdown":   # «в markdown только числа» (ENV-09) к записанной ячейке не применяется
                errs = run(key, lambda nb, cid=cid: _env42a_nums(_by_cid(nb)[cid]), rev=base)
                assert len(errs) == 1 and errs[0].endswith(pinned_msg(cid)), (key, cid, errs)
            if _code(head_nb)[0] is by[cid]:         # строка SEED в первой code-ячейке (ENV-09) — то же
                errs = run(key, lambda nb, cid=cid: _env42b_append(_by_cid(nb)[cid], "SEED = 2026  # сид занятия\n"), rev=base)
                assert len(errs) == 1 and errs[0].endswith(pinned_msg(cid)), (key, cid, errs)
            revert = lambda nb, cid=cid: _by_cid(nb)[cid].__setitem__("source", base_by[cid]["source"])   # мёртвая запись
            assert run(key, revert) == [], key                                          # отклонения от базы нет
            errs = dead(key, revert)
            assert len(errs) == 1 and cid in errs[0] and errs[0].endswith("мертва: ячейка на дереве не отличается от базы"), (key, errs)
            errs = dead(key, lambda nb, cid=cid: nb["cells"].remove(_by_cid(nb)[cid]))
            assert len(errs) == 1 and f"запись {cid} (ENV-42a): ячейка на дереве или на базе не найдена" in errs[0], (key, errs)
        outside = [
            (lambda by: _env42a_word(by[md]), md, "source изменён вне чисел"),
            (lambda by: _env42b_append(by[code], "x = 1\n"), code, "source изменён (сверх строки SEED и явного сида)"),
        ]
        for fn, cid, want in outside:
            errs = run(key, lambda nb, fn=fn: fn(_by_cid(nb)))
            assert len(errs) == 1 and errs[0].endswith(f"({cid}): {want}"), (key, cid, errs)


# ---------------------------------------------------------------- слой ENV-43 в л02 (печать цитируемых чисел: ожидаемое содержимое)

ENV43_KEYS = sorted({k for k, _ in PINNED_EDITS_43})
ENV43_ADR = ENV42A_ADR   # решение ведущего по слою — та же запись ADR 0042
ENV43_ADR_LINE = "ENV-43: л02/24,27,41,58,74,81,100 — печать цитируемых чисел в выводе (α, мощность, ложные прокрасы, 106.5×), регистрация по sha256 содержимого"   # решение ведущего 2026-12-12 — слово в слово
ENV43_CELLS = [24, 27, 41, 58, 74, 81, 100]   # индексы записанных ячеек — как в строке решения
ENV43_MD = "gM_Ap0KwRdda"                     # единственная markdown-ячейка записи; она же — запись ENV_TEXT_EDITS (ENV-29d)


@pytest.fixture(scope="module")
def env43_pristine(tmp_path_factory, base):
    """{(ревизия, ключ): копия папки лекции} — источник мутаций слоя ENV-43 (HEAD — с правками, база — без них)."""
    return {(rev, key): _lec_copy(tmp_path_factory.mktemp(f"lec-env43-{rev[:7]}-{key}"), base, rev, key)
            for rev in ("HEAD", base) for key in ENV43_KEYS}


def _pos_cell(nb: dict, i: int) -> dict | None:
    """Ячейка позиции i на базе (новые ячейки записей слоёв изъяты — _base_pos_cells; VIS-08a удалил #41 —
    None на его позиции в дереве) — как её находит правило (_pinned_rec, _pinned_cell с ключом «#i»)."""
    return _base_pos_cells(nb, "02")[i]


def _env43_rids(nb: dict) -> list:
    """Ключи записи (id, а без id — «#индекс» на базе) ячеек позиций ENV43_CELLS — как их находит правило (_pinned_rec).
    Удалённая VIS-08a ячейка (#41) на дереве отсутствует и в список не входит."""
    return [_cell_id(c) or f"#{i}" for i in ENV43_CELLS if (c := _pos_cell(nb, i)) is not None]


def test_env43_pinned_layer_guards(base):
    """ENV-43, защита записи PINNED_EDITS_43 на настоящем дереве (критерий 1 с записью — test_inv_1_core_bytes_equal_base):
    (0) запись называет одну задачу ENV-43, занятие ровно л02 (вне ядра ADR 0036) и ровно ячейки 24, 27, 41, 58, 74, 81, 100
         (ENV43_CELLS — как в строке решения): с id — по id, без id (41, 100) — по индексу «#i» на базе (новые ячейки
         записей слоёв, ENV-58a, изымаются перед поиском — _pos_cell/_base_pos_cells), и на дереве, и на базе у этих
         позиций id нет; записи ENV-42b и ENV-42a с ENV-43 не пересекаются; строка решения лежит в ADR 0042 слово в слово;
    (1) л02/24 — она же запись ENV_TEXT_EDITS (ENV-29d): правка ENV-43 добавляет число 106.5, текстовый слой её не принимает,
         принимает только правило sha256;
    (2) запись ожидает свой коммит: один коммит задачи ENV-43, новее базы; он меняет ноутбук только в записанных ячейках
         (и outputs перевыполнения), и запись зарегистрировала ровно его состояние;
    (3) запись живая: каждая записанная ячейка на дереве отличается от базы по source, её sha256 совпадает с зарегистрированным,
         id каждой записанной по id ячейки уникален в ноутбуке;
    (4) запись точная: критерий 1 по л02 зелёный;
    (5) детекторы защиты (2): пока коммита задачи нет, коммит меняет ячейку вне записи, metadata записанной ячейки, ключ или
         число ячеек ноутбука, запись зарегистрировала не состояние коммита, запись мертва в коммите — красные, по одной ошибке;
         outputs любой code-ячейки коммит меняет свободно."""
    key = "02"
    rel = _env42b_rel(base, key)
    h_nb, b_nb = _head_nb(REPO, rel), _base_nb(base, rel)
    assert ENV43_KEYS == [key] and {rec["task"] for rec in PINNED_EDITS_43.values()} == {"ENV-43"}
    assert not {k for k, _ in PINNED_EDITS_43} & set(ADR_CORE)                     # занятие вне ядра ADR 0036
    assert not set(PINNED_EDITS_43) & (set(PINNED_EDITS) | set(PINNED_EDITS_42A))
    assert ENV43_ADR_LINE in (REPO / ENV43_ADR).read_text(encoding="utf-8"), \
        "решение по слою не названо в ADR 0042 строкой слово в слово"
    del_vis08a = _pinned_vis08a_deleted(key)
    assert _env43_rids(b_nb) == [rid for _, rid in PINNED_EDITS_43]
    expected_h = [rid for _, rid in PINNED_EDITS_43 if rid not in del_vis08a]
    expected_h = ["c100" if r == "#100" else r for r in expected_h]   # VIS-09f f2: metadata.id=c100
    assert _env43_rids(h_nb) == expected_h
    rec_by_pos = {i: _pinned_rec(key, i, _cell_id(b_nb["cells"][i])) for i, c in enumerate(_base_pos_cells(h_nb, key)) if c is not None}
    rec_by_pos = {i: r for i, r in rec_by_pos.items() if r is not None}
    assert sorted(rec_by_pos) == [i for i in ENV43_CELLS if f"#{i}" not in del_vis08a]        # запись — ровно эти позиции
    assert all(rec_by_pos[i] is _pinned_rec(key, i, _cell_id(b_nb["cells"][i])) for i in rec_by_pos)   # те же ключи на базе
    with_id = [i for i in ENV43_CELLS if _pos_cell(h_nb, i) is not None and _cell_id(_pos_cell(h_nb, i))]
    # 41 удалён VIS-08a (нет на дереве); на базе у обеих позиций id нет; #100 получил metadata.id=c100 (VIS-09f f2)
    assert [i for i in ENV43_CELLS if i not in with_id] == [41] and not any(_cell_id(b_nb["cells"][i]) for i in (41, 100))
    assert _cell_id(_pos_cell(h_nb, 100)) == "c100"
    assert all(sum(_cell_id(c) == _cell_id(_pos_cell(h_nb, i)) for c in h_nb["cells"]) == 1 for i in with_id), with_id
    h24, b24 = _pinned_cell(h_nb, ENV43_MD), _pinned_cell(b_nb, ENV43_MD)                        # (1) текстовый слой не принимает
    assert _cell_id(h24) == ENV43_MD and h24["cell_type"] == "markdown" and (key, ENV43_MD) in ENV_TEXT_EDITS
    assert _text_cell_errors("x", b24, h24) == ["x: добавлены числа ['106.5'] (в записанной ячейке числа можно убирать, добавлять нельзя)"]
    assert _pinned_cell_errors("x", b24, h24, PINNED_EDITS_43[(key, ENV43_MD)]) != []
    assert _pinned_cell_errors("x", b24, h24, PINNED_EDITS_P105[(key, ENV43_MD)]) == []
    assert _pinned_task_errors(base, key, rel, PINNED_EDITS_43) == [], key                       # (2) запись ожидает свой коммит
    sha = _later_commit(rel, "ENV-43", LATER_FROM)
    assert sha is not None and _is_ancestor(base, sha), sha
    assert _pinned_layer_errors(base, key) == [], key                                            # (3) запись живая
    for i in ENV43_CELLS:
        if f"#{i}" in del_vis08a:                   # VIS-08a удалил статичный дубль #41 (запись deleted нового слоя)
            assert _pos_cell(h_nb, i) is None, i
            continue
        h_src = _src(_pos_cell(h_nb, i))
        vis08a = _pinned_vis08a_cell_rec(key, i, _cell_id(b_nb["cells"][i]))
        if vis08a is not None and hashlib.sha256(h_src.encode("utf-8")).hexdigest() == vis08a["sha256"]:
            continue   # следующее зарегистрированное состояние (VIS-08a: переписанный interact / перекраска D4)
        if hashlib.sha256(h_src.encode("utf-8")).hexdigest() in {
                r["sha256"] for (k, _cid), r in PINNED_EDITS_VIS22["cells"].items()
                if k == key and r.get("task") == VIS22_TASK}:
            continue   # VIS-22: source ячейки — зарегистрированное состояние слоя VIS-22 (план/легенды)
        hcell_i = _pos_cell(h_nb, i)
        if _pinned_p105_ok(key, _cell_id(hcell_i) or f"#{i}", hcell_i):
            continue   # P1-05-1: следующее зарегистрированное состояние ячейки 55 (текст про блок «Дельта-метод»)
        assert hashlib.sha256(h_src.encode("utf-8")).hexdigest() == rec_by_pos[i]["sha256"], i
        assert h_src != _src(b_nb["cells"][i]), i
    assert core_files_errors(base, REPO, keys=ENV43_KEYS) == []                                  # (4) запись точная
    p_nb, e_nb = _base_nb(f"{sha}^", rel), _base_nb(sha, rel)
    p_by = _by_cid(p_nb)
    rids = set(_env43_rids(h_nb))
    rec_code = next(_cell_id(c) for i, c in enumerate(p_nb["cells"])
                    if c["cell_type"] == "code" and _pinned_rec(key, i, _cell_id(c)))
    md = next(cid for cid in p_by if p_by[cid]["cell_type"] == "markdown" and cid and cid not in rids and _src(p_by[cid]).strip())
    code = next(cid for cid in p_by if p_by[cid]["cell_type"] == "code" and cid and cid not in rids)
    errs = _pinned_task_errors(base, key, rel, PINNED_EDITS_43, later_from=f"{sha}^")
    assert len(errs) == 1 and errs[0] == f"{key}: нет коммита задачи 'ENV-43', меняющего ноутбук позже базы (достижимого из {sha}^)", errs

    def run(fn):
        late = json.loads(json.dumps(e_nb))
        fn(_by_cid(late), late)
        return _pinned_task_errors(base, key, rel, PINNED_EDITS_43, late_nb=late)

    for fn, want in (
            (lambda by, nb: _env42a_word(by[md]), f"({md}): изменена вне записи"),
            (lambda by, nb: _env42b_append(by[code], "x = 1\n"), f"({code}): изменена вне записи"),
            (lambda by, nb: by[rec_code].setdefault("metadata", {}).__setitem__("env43", True),
             f"({rec_code}): коммит задачи меняет её сверх source (и outputs code-ячейки)"),
            (lambda by, nb: _env42b_touch(by[ENV43_MD]),
             f"запись {ENV43_MD}: зарегистрированный sha256 не совпадает с source в коммите задачи {sha[:7]}"),
            (lambda by, nb: by[ENV43_MD].__setitem__("source", p_by[ENV43_MD]["source"]),
             f"запись {ENV43_MD} мертва: коммит задачи её не меняет"),
            (lambda by, nb: nb["metadata"].__setitem__("env43", True), "ключ ноутбука 'metadata' изменён"),
            (lambda by, nb: nb["cells"].pop(), "число ячеек изменено"),
            (lambda by, nb: _env42a_word(nb["cells"][0]), f"ячейка 0 ({_cell_id(p_nb['cells'][0])}): изменена вне записи")):
        errs = run(fn)                                                     # (5) детекторы защиты «ожидает свой коммит»
        assert len(errs) == 1 and want in errs[0], (want, errs)
    for cid in (rec_code, code):   # outputs любой code-ячейки коммит меняет свободно
        assert run(lambda by, nb, cid=cid: by[cid].__setitem__("outputs", [
            {"output_type": "stream", "name": "stdout", "text": ["перевыполнение"]}])) == [], cid


def test_neg_env43_pinned_detectors(base, env43_pristine, tmp_path):
    """ENV-43, детекторы на копиях л02 (HEAD и база) — ровно одна ошибка на мутацию: один символ в source записанной ячейки;
    metadata и тип записанной ячейки; outputs записанной markdown-ячейки; слово в markdown-ячейке и строка кода в ячейке вне
    записи; мёртвая запись (source возвращён к базе) и удалённая записанная ячейка с id — красные у защиты записи. Допуски
    ENV-09 и текстового слоя ENV-29d к записанной ячейке не применяются: на копии базы числа в л02/24 — красные по sha256,
    и на копии HEAD состояние ENV-29d той же ячейки — тоже. Нетронутая копия HEAD и нетронутая копия базы зелёные; outputs
    записанных code-ячеек меняются свободно — правило ENV-09 слой не отбирает."""
    key = "02"
    rel = _env42b_rel(base, key)
    pinned = "source не совпадает с зарегистрированным ENV-43 (sha256)"

    def run(fn, rev="HEAD"):
        return core_files_errors(base, _mutated(base, env43_pristine, tmp_path, rev, key, fn), keys=[key])

    def dead(fn):
        return _pinned_layer_errors(base, key, head=_mutated(base, env43_pristine, tmp_path, "HEAD", key, fn))

    head_nb = _load(_lec_nb(env43_pristine[("HEAD", key)], base, key))
    base_nb = _load(_lec_nb(env43_pristine[(base, key)], base, key))
    rids = _env43_rids(head_nb)
    del_vis08a = _pinned_vis08a_deleted(key)
    expected_rids = [rid for _, rid in PINNED_EDITS_43 if rid not in del_vis08a]
    expected_rids = ["c100" if r == "#100" else r for r in expected_rids]   # VIS-09f f2: metadata.id=c100
    assert rids == expected_rids
    assert _env43_rids(base_nb) == [rid for _, rid in PINNED_EDITS_43]

    def want(i, what):   # хвост ошибки критерия 1 для ячейки позиции i: с id базы — «(id)», без id — по индексу
        cid = _cell_id(base_nb["cells"][i])
        return f"ячейка {i}" + (f" ({cid}): " if cid else ": ") + what

    rids_set = set(rids)
    rid_by_pos = dict(zip(ENV43_CELLS, _env43_rids(base_nb)))
    v30_new = {cid for (k, cid) in PINNED_EDITS_VIS30['new'] if k == key}   # VIS-30: клоны-тезисы — не «вне записи»
    md = next(_cell_id(c) for c in head_nb["cells"] if c["cell_type"] == "markdown" and _cell_id(c)
              and _cell_id(c) not in v30_new
              and (key, _cell_id(c)) not in ENV_TEXT_EDITS and _src(c).strip())
    base_ids = {_cell_id(c) for c in base_nb["cells"] if _cell_id(c)}
    code = next(_cell_id(c) for c in head_nb["cells"]
                if c["cell_type"] == "code" and _cell_id(c) and _cell_id(c) in base_ids
                and _cell_id(c) not in rids_set and _cell_id(c) not in v30_new)
    env29d = _later_commit(rel, "ENV-29d", LATER_FROM)
    assert env29d is not None
    old_src = _by_cid(_base_nb(env29d, rel))[ENV43_MD]["source"]      # состояние л02/24 до ENV-43 (коммит ENV-29d)
    assert run(lambda nb: None) == [] and dead(lambda nb: None) == []
    assert run(lambda nb: None, rev=base) == []          # нетронутая копия базы проходит критерий 1
    for i in ENV43_CELLS:
        if f"#{i}" in del_vis08a:                   # удалена VIS-08a — правило ENV-43 к ней больше не применимо
            assert _pos_cell(head_nb, i) is None, i
            continue
        is_md = _pos_cell(head_nb, i)["cell_type"] == "markdown"
        cases = [
            (lambda nb, i=i: _env42b_touch(_pos_cell(nb, i)), want(i, pinned)),
            (lambda nb, i=i: _pos_cell(nb, i).setdefault("metadata", {}).__setitem__("env43", True), want(i, "metadata изменён")),
            (lambda nb, i=i: _pos_cell(nb, i).__setitem__("cell_type", "raw"), want(i, "тип изменён")),
        ]
        if is_md:
            cases.append((lambda nb, i=i: _pos_cell(nb, i).__setitem__(
                "outputs", [{"output_type": "stream", "name": "stdout", "text": ["x\n"]}]), want(i, "outputs изменён")))
        else:
            assert run(lambda nb, i=i: _pos_cell(nb, i).__setitem__("outputs", [
                {"output_type": "stream", "name": "stdout", "text": ["перевыполнение"]}])) == [], i
        for fn, tail in cases:
            errs = run(fn)
            assert len(errs) == 1 and errs[0].endswith(tail), (i, tail, errs)
        if is_md:   # «в markdown только числа» (ENV-09) и допуск ENV-29d к записанной ячейке не применяются
            errs = run(lambda nb, i=i: _env42a_nums(_pos_cell(nb, i)), rev=base)
            assert len(errs) == 1 and errs[0].endswith(want(i, pinned)), (i, errs)
            errs = run(lambda nb, i=i: _pos_cell(nb, i).__setitem__("source", old_src))
            assert len(errs) == 1 and errs[0].endswith(want(i, pinned)), (i, errs)
        rid = rid_by_pos[i]
        revert = lambda nb, i=i: _pos_cell(nb, i).__setitem__("source", base_nb["cells"][i]["source"])   # мёртвая запись
        assert run(revert) == [], i                                                     # отклонения от базы нет
        errs = dead(revert)
        assert len(errs) == 1 and f"запись {rid} (ENV-43)" in errs[0] \
            and errs[0].endswith("мертва: ячейка на дереве не отличается от базы"), (i, errs)
        if not rid.startswith("#"):
            errs = dead(lambda nb, i=i: nb["cells"].remove(_pos_cell(nb, i)))
            assert len(errs) == 1 and f"запись {rid} (ENV-43): ячейка на дереве или на базе не найдена" in errs[0], (i, errs)
    outside = [
        (lambda by: _env42a_word(by[md]), md, "source изменён вне чисел"),
        (lambda by: _env42b_append(by[code], "x = 1\n"), code, "source изменён (сверх строки SEED и явного сида)"),
    ]
    for fn, cid, what in outside:
        errs = run(lambda nb, fn=fn: fn(_by_cid(nb)))
        assert len(errs) == 1 and errs[0].endswith(f"({cid}): {what}"), (cid, errs)


# ---------------------------------------------------------------- слой ENV-38 в л08 (оборот «незначимо ⇒ безопасно»: ожидаемое содержимое)

ENV38_ADR_LINE = "ENV-38: л08/11 — оборот «незначимо ⇒ безопасно» переформулирован (правило решения + «неотвержение — не доказательство отсутствия эффекта»), регистрация по sha256 содержимого"   # решение ведущего 2026-12-17 — слово в слово
ENV38_R1 = re.compile(r"(?i)значимо\s+не\s+(ухудш\w*|хуже|вырос\w*)")                               # R1 детектора B04 INV-1
ENV38_RA = re.compile(r"(?i)(незначим\w*|не\s+значим\w*|значимо\s+не\s+измен\w*)")                 # RA детектора B04 INV-1
ENV38_RB = re.compile(r"(?i)(безопасн\w*|не\s+ухудшил\w*|вреда\s+нет|никакого\s+вреда|всё\s+выполнено)")   # RB детектора B04 INV-1


@pytest.fixture(scope="module")
def env38_pristine(tmp_path_factory, base):
    """{(ревизия, ключ): копия папки лекции} — источник мутаций слоя ENV-38 (HEAD — с правкой, база — без неё)."""
    return {(rev, key): _lec_copy(tmp_path_factory.mktemp(f"lec-env38-{rev[:7]}-{key}"), base, rev, key)
            for rev in ("HEAD", base) for key in [ENV38_KEY]}


def test_env38_pinned_layer_guards(base):
    """ENV-38, защита записи PINNED_EDITS_38 на настоящем дереве (критерий 1 с записью — test_inv_1_core_bytes_equal_base):
    (0) запись называет одну задачу ENV-38, занятие ровно л08 (вне ядра ADR 0036), одну markdown-ячейку позиции 11
        (LVN8rbUz-P-P, id уникален); с записями ENV-42b/ENV-42a/ENV-43 не пересекается; строка решения лежит в ADR 0042
        слово в слово; ячейка — она же запись ENV_TEXT_EDITS (ENV-29d), но применяется к ней только правило sha256:
        текстовый допуск правку принял бы и без свёртки, с неверной свёрткой правило sha256 красное;
    (1) содержимое: ни в одном абзаце записанной ячейки нет оборота R1 и пары RA+RB детектора B04 (INV-1), оговорка
        «не доказательство отсутствия эффекта» на месте, новые числа не добавлялись (числа — только убывать, как в ENV-29d);
    (2) запись ожидает свой коммит: коммит задачи ENV-38 новее базы, меняет ноутбук только в записанной ячейке, и запись
        зарегистрировала ровно его состояние;
    (3) запись живая: ячейка на дереве отличается от базы по source, её sha256 совпадает с зарегистрированным;
    (4) запись точная: критерий 1 по л08 зелёный;
    (5) детекторы защиты (2): пока коммита задачи нет, коммит меняет ячейку вне записи, metadata записанной ячейки, ключ
        или число ячеек ноутбука, запись зарегистрировала не состояние коммита, запись мертва в коммите — красные, по одной
        ошибке; outputs прочих code-ячеек коммит меняет свободно."""
    key, rel = ENV38_KEY, _env42b_rel(base, ENV38_KEY)
    h_nb, b_nb = _head_nb(REPO, rel), _base_nb(base, rel)
    rec = PINNED_EDITS_38[(key, ENV38_MD)]
    assert list(PINNED_EDITS_38) == [(key, ENV38_MD)] and rec["task"] == "ENV-38" and key not in ADR_CORE      # (0)
    assert not set(PINNED_EDITS_38) & (set(PINNED_EDITS) | set(PINNED_EDITS_42A) | set(PINNED_EDITS_43))
    assert ENV38_ADR_LINE in (REPO / ENV38_ADR).read_text(encoding="utf-8"), \
        "решение по слою не названо в ADR 0042 строкой слово в слово"
    h, b = _pinned_cell(h_nb, ENV38_MD), _pinned_cell(b_nb, ENV38_MD)
    assert h is not None and b is not None and _cell_id(h) == _cell_id(b) == ENV38_MD
    assert h["cell_type"] == b["cell_type"] == "markdown" and sum(_cell_id(c) == ENV38_MD for c in h_nb["cells"]) == 1
    assert _pinned_rec(key, ENV38_POS, ENV38_MD) is rec and _base_pos_cells(h_nb)[ENV38_POS] is h   # ключ и позиция — как в правиле
    assert (key, ENV38_MD) in ENV_TEXT_EDITS and _text_cell_errors("x", b, h) == []                # текстовый слой принял бы…
    assert _pinned_cell_errors("x", b, h, rec) == [] \
        and _pinned_cell_errors("x", b, h, {**rec, "sha256": "0" * 64}) == [f"x: source не совпадает с зарегистрированным ENV-38 (sha256)"]   # …но действует только sha256
    paras = re.split(r"\n\s*\n", _src(h))                                                         # (1)
    assert not [p for p in paras if ENV38_R1.search(p) or (ENV38_RA.search(p) and ENV38_RB.search(p))]
    assert any("не доказательство отсутствия эффекта" in p for p in paras) and _num_set(h) <= _num_set(b)
    assert _pinned_task_errors(base, key, rel, PINNED_EDITS_38) == [], key                         # (2)
    sha = _later_commit(rel, "ENV-38", LATER_FROM)
    assert sha is not None and _is_ancestor(base, sha), sha
    p_nb, e_nb = _base_nb(f"{sha}^", rel), _base_nb(sha, rel)
    assert [_cell_id(p) for p, c in zip(p_nb["cells"], e_nb["cells"]) if p != c] == [ENV38_MD]
    assert len(p_nb["cells"]) == len(e_nb["cells"])
    assert _pinned_layer_errors(base, key) == [], key                                             # (3)
    assert _src(h) != _src(b) and hashlib.sha256(_src(h).encode("utf-8")).hexdigest() == rec["sha256"]
    assert core_files_errors(base, REPO, keys=[key]) == []                                        # (4)
    p_by = _by_cid(p_nb)
    other = next(cid for cid in p_by if p_by[cid]["cell_type"] == "markdown" and cid and cid != ENV38_MD
                 and _src(p_by[cid]).strip())
    code = next(cid for cid in p_by if p_by[cid]["cell_type"] == "code" and cid and cid != ENV38_MD)

    def run(fn):                                                                                  # (5)
        late = json.loads(json.dumps(e_nb))
        fn(_by_cid(late), late)
        return _pinned_task_errors(base, key, rel, PINNED_EDITS_38, late_nb=late)

    for fn, want in (
            (lambda by, nb: _env42a_word(by[other]), f"({other}): изменена вне записи"),
            (lambda by, nb: _env42b_append(by[code], "x = 1\n"), f"({code}): изменена вне записи"),
            (lambda by, nb: by[ENV38_MD].setdefault("metadata", {}).__setitem__("env38", True),
             f"({ENV38_MD}): коммит задачи меняет её сверх source"),
            (lambda by, nb: _env42b_touch(by[ENV38_MD]),
             f"запись {ENV38_MD}: зарегистрированный sha256 не совпадает с source в коммите задачи {sha[:7]}"),
            (lambda by, nb: by[ENV38_MD].__setitem__("source", p_by[ENV38_MD]["source"]),
             f"запись {ENV38_MD} мертва: коммит задачи её не меняет"),
            (lambda by, nb: nb["metadata"].__setitem__("env38", True), "ключ ноутбука 'metadata' изменён"),
            (lambda by, nb: nb["cells"].pop(), "число ячеек изменено")):
        errs = run(fn)
        assert len(errs) == 1 and want in errs[0], (want, errs)
    assert _pinned_task_errors(base, key, rel, PINNED_EDITS_38, later_from=f"{sha}^") == [
        f"{key}: нет коммита задачи 'ENV-38', меняющего ноутбук позже базы (достижимого из {sha}^)"]
    assert run(lambda by, nb: by[code].__setitem__("outputs", [                                       # outputs прочих code-ячеек — свободно
        {"output_type": "stream", "name": "stdout", "text": ["перевыполнение"]}])) == []


def test_neg_env38_pinned_detectors(base, env38_pristine, tmp_path):
    """ENV-38, детекторы на копиях л08 (HEAD и база) и на дереве — ровно одна ошибка на мутацию: один символ в source,
    metadata, тип и outputs записанной markdown-ячейки; слово в markdown-ячейке и строка кода в ячейке вне записи — красные
    у критерия 1; source записанной ячейки, возвращённый к базе (мёртвая запись), и удалённая ячейка с id — красные у защиты
    записи. Допуски ENV-09 («в markdown только числа») и текстового слоя ENV-29d к записанной ячейке не применяются:
    числа, заменённые в ней на копии базы, и состояние ENV-29d той же ячейки — красные по sha256. Нетронутые копии HEAD
    и базы зелёны; outputs code-ячеек меняются свободно — правило ENV-09 слой не отбирает."""
    key, pos = ENV38_KEY, ENV38_POS
    rel = _env42b_rel(base, key)
    pinned = "source не совпадает с зарегистрированным ENV-38 (sha256)"

    def run(fn, rev="HEAD"):
        return core_files_errors(base, _mutated(base, env38_pristine, tmp_path, rev, key, fn), keys=[key])

    def dead(fn):
        return _pinned_layer_errors(base, key, head=_mutated(base, env38_pristine, tmp_path, "HEAD", key, fn))

    head_nb = _load(_lec_nb(env38_pristine[("HEAD", key)], base, key))
    base_nb = _load(_lec_nb(env38_pristine[(base, key)], base, key))
    assert _cell_id(head_nb["cells"][pos]) == _cell_id(base_nb["cells"][pos]) == ENV38_MD

    def want(what):   # хвост ошибки критерия 1 для записанной ячейки
        return f"ячейка {pos} ({ENV38_MD}): {what}"

    other = next(_cell_id(c) for c in head_nb["cells"] if c["cell_type"] == "markdown" and _cell_id(c)
                 and _cell_id(c) != ENV38_MD and (key, _cell_id(c)) not in ENV_TEXT_EDITS and _src(c).strip())
    code = next(_cell_id(c) for c in head_nb["cells"]
                if c["cell_type"] == "code" and _cell_id(c) and (key, _cell_id(c)) not in PINNED_ALL)
    assert run(lambda nb: None) == [] and dead(lambda nb: None) == []          # нетронутая копия HEAD
    assert run(lambda nb: None, rev=base) == []                                # нетронутая копия базы
    for fn, tail in (
            (lambda nb: _env42b_touch(nb["cells"][pos]), want(pinned)),
            (lambda nb: nb["cells"][pos].setdefault("metadata", {}).__setitem__("env38", True), want("metadata изменён")),
            (lambda nb: nb["cells"][pos].__setitem__("cell_type", "raw"), want("тип изменён")),
            (lambda nb: nb["cells"][pos].__setitem__("outputs", [
                {"output_type": "stream", "name": "stdout", "text": ["x\n"]}]), want("outputs изменён")),
            (lambda nb: _env42a_word(_by_cid(nb)[other]), f"({other}): source изменён вне чисел"),
            (lambda nb: _env42b_append(_by_cid(nb)[code], "x = 1\n"),
             f"({code}): source изменён (сверх строки SEED и явного сида)")):
        errs = run(fn)
        assert len(errs) == 1 and errs[0].endswith(tail), (tail, errs)
    errs = run(lambda nb: _env42a_nums(nb["cells"][pos]), rev=base)           # «в markdown только числа» — не для записи
    assert len(errs) == 1 and errs[0].endswith(want(pinned)), errs
    env29d = _later_commit(rel, "ENV-29d", LATER_FROM)
    assert env29d is not None
    old_src = _by_cid(_base_nb(env29d, rel))[ENV38_MD]["source"]              # состояние л08/11 до ENV-38 (коммит ENV-29d)
    errs = run(lambda nb: nb["cells"][pos].__setitem__("source", old_src))   # допуск ENV-29d — не для записи
    assert len(errs) == 1 and errs[0].endswith(want(pinned)), errs
    revert = lambda nb: nb["cells"][pos].__setitem__("source", base_nb["cells"][pos]["source"])   # мёртвая запись
    assert run(revert) == []                                                  # отклонений от базы нет
    errs = dead(revert)
    assert len(errs) == 1 and f"запись {ENV38_MD} (ENV-38)" in errs[0] \
        and errs[0].endswith("мертва: ячейка на дереве не отличается от базы"), errs
    errs = dead(lambda nb: nb["cells"].pop(pos))
    assert len(errs) == 1 and f"запись {ENV38_MD} (ENV-38): ячейка на дереве или на базе не найдена" in errs[0], errs
    assert run(lambda nb: _by_cid(nb)[code].__setitem__("outputs", [          # outputs code-ячеек — свободно
        {"output_type": "stream", "name": "stdout", "text": ["перевыполнение"]}])) == []


# ---------------------------------------------------------------- слой ENV-46 (GIF-анимации: ассеты файлами)

@pytest.fixture(scope="module")
def env46_pristine(tmp_path_factory, base):
    """{(ревизия, ключ): копия папки лекции} — источник мутаций слоя ENV-46 (HEAD — с файлами ассетов, база — base64).
    L01-01: лекция 01 переработана — её состояние «HEAD» = рабочее дерево (базовая линия слоя L01-01)."""
    out = {}
    for rev in ("HEAD", base):
        for key in ENV46_KEYS:
            if rev == "HEAD" and key == "01":
                root = tmp_path_factory.mktemp("lec-env46-L01-01")
                shutil.copytree(REPO / _folder(base, key), root / _folder(base, key))
                out[("HEAD", key)] = root
            else:
                out[(rev, key)] = _lec_copy(tmp_path_factory.mktemp(f"lec-env46-{rev[:7]}-{key}"), base, rev, key)
    return out


def _env46_copy(env46_pristine, tmp_path, rev: str = "HEAD") -> Path:
    """Свежий каталог с папками всех занятий записи ENV-46 (ревизия rev): мутации — в копии, репозиторий не трогается."""
    root = Path(tempfile.mkdtemp(dir=tmp_path, prefix=f"env46-{rev[:7]}-"))
    for key in ENV46_KEYS:
        shutil.copytree(env46_pristine[(rev, key)], root, dirs_exist_ok=True)
    return root


def _env46_mutate(base, env46_pristine, tmp_path, key: str, fn, rev: str = "HEAD") -> Path:
    """Свежий каталог с копией папки занятия key (ревизия rev) и мутацией fn(папка занятия)."""
    root = Path(tempfile.mkdtemp(dir=tmp_path, prefix="env46-head-"))
    shutil.copytree(env46_pristine[(rev, key)], root, dirs_exist_ok=True)
    fn(root / _folder(base, key))
    return root


def _env46_flip_dark(folder: Path) -> None:
    """Подмена одного байта в `*-dark.gif` (файл остаётся GIF, меняется ровно содержимое)."""
    p = next(folder.glob("assets/*-dark.gif"))
    data = bytearray(p.read_bytes())
    data[len(data) // 2] ^= 0x01
    p.write_bytes(bytes(data))


def _env46_drop_light(folder: Path) -> None:
    """Удалить светлую версию пары."""
    next(folder.glob("assets/*-light.gif")).unlink()


def _env46_change_src(folder: Path) -> None:
    """Изменить `src` в записанной markdown-ячейке (ссылка на тёмную версию вместо исходника)."""
    p = folder / "lecture.ipynb"
    nb = _load(p)
    touched = False
    for cell in nb["cells"]:
        s = _src(cell)
        if re.search(r'<img\b[^>]*\bsrc="assets/[^"]+\.gif"', s):
            cell["source"] = [re.sub(r'src="assets/([^"]+)\.gif"',
                                     lambda m: f'src="assets/{m.group(1)}-dark.gif"', s)]
            touched = True
    if not touched:
        # VIS-08a: GIF-ячейки переведены на кадр-пару assets/<stem>.png — меняем src кадра (source отличается
        # и от записи ENV-46, и от следующего состояния VIS-08a → краснеет правило ENV-46, как прежде)
        for cell in nb["cells"]:
            s = _src(cell)
            if re.search(r'<img\b[^>]*\bsrc="assets/[^"]+\.png"', s):
                cell["source"] = [re.sub(r'src="assets/([^"]+)\.png"',
                                         lambda m: f'src="assets/{m.group(1)}-dark.gif"', s)]
                touched = True
    assert touched, "нет ни GIF-, ни кадр-вставки для мутации ENV-46"
    _save(p, nb)


def _env46_extra_gif(folder: Path) -> None:
    """Положить в `assets/` незарегистрированный GIF."""
    src = next(folder.glob("assets/*-light.gif"))
    (src.parent / "l01_extra.gif").write_bytes(src.read_bytes())


def test_env46_pinned_layer_guards(base, env46_pristine, tmp_path):
    """ENV-46, защита записи PINNED_EDITS_46 на настоящем дереве (критерий 1 с записью — test_inv_1_core_bytes_equal_base):
    (0) запись называет одну задачу ENV-46, занятия ровно л01, л02, л04, л06, л14 (вне ядра ADR 0036), ячеек 6 и файлов
        18 (по три на анимацию: исходник, `-light`, `-dark`; у л02 анимаций две), записи соседних слоёв не пересекаются,
        строка решения лежит в ADR 0042 слово в слово;
    (1) запись ожидает свой коммит b802a67: он новее базы и меняет ноутбуки только в записанных ячейках, а в папках
        занятий — ровно ноутбуки и 18 файлов ассетов; содержимое файлов в коммите совпадает с sha256;
    (2) запись живая: ячейка на дереве отличается от базы и совпадает с sha256, файл существует и совпадает, на базе
        файла нет; каждая записанная ячейка ссылается на зарегистрированный файл своего занятия;
    (3) запись точная: критерий 1 по л01, л02, л04, л06 зелёный;
    (4) детекторы защиты записи в памяти: коммит зарегистрировал не своё содержимое файла и ячейки, коммита задачи нет,
        мёртвая запись на дереве (ячейка возвращена к базе, файл удалён) — красные."""
    cells, files = PINNED_EDITS_46["cells"], PINNED_EDITS_46["files"]
    assert {r["task"] for r in [*cells.values(), *files.values()]} == {ENV46_TASK}
    assert sorted({k for k, _ in cells}) == ENV46_KEYS and sorted({k for k, _ in files}) == ENV46_KEYS
    assert len(cells) == 6 and len(files) == 18
    assert not {k for k, _ in cells} & set(ADR_CORE)                              # запись вне ядра ADR 0036
    assert not set(cells) & (set(PINNED_ALL) | set(ENV_TEXT_EDITS) | set(INDENT_EDITS) | set(HEADING_EDITS)
                             | {("01", f"#{i}") for i in _shared_cells("01")})    # записи слоёв не пересекаются
    assert ENV46_ADR_LINE in (REPO / ENV46_ADR).read_text(encoding="utf-8"), \
        "допуск по слою не назван в ADR 0042 строкой решения"
    assert _pinned46_layer_errors(base) == []                                     # (1)–(2) коммит, живость, ассеты
    assert core_files_errors(base, REPO, keys=[k for k in ENV46_KEYS if k in CORE_KEYS]) == []   # (3) запись точная
    for key in ENV46_KEYS:
        rel = f"{_folder(base, key)}/lecture.ipynb"
        h_nb, b_nb = _head_nb(REPO, rel), _base_nb(base, rel)
        for (k, cid), rec in sorted(cells.items()):
            if k != key:
                continue
            h, b = _pinned_cell(h_nb, cid, key), _pinned_cell(b_nb, cid, key)
            assert h["cell_type"] == "markdown"
            assert _src(h) != _src(b), (key, cid)
            if _vis08a_supersedes(key, cid, h):
                continue   # VIS-08a: следующее зарегистрированное состояние (GIF → кадр-пара assets/<stem>.png)
            assert _sha256(_src(h).encode("utf-8")) == rec["sha256"], (key, cid)
            refs = re.findall(r'<img\b[^>]*\bsrc="assets/([^"]+\.gif)"', _src(h))
            assert len(refs) == 1 and (key, f"assets/{refs[0]}") in files, (key, cid, refs)   # ссылка ведёт в запись
    stems = {(key, re.sub(r"(?:-light|-dark)?\.gif$", "", rel.rsplit("/", 1)[-1])) for key, rel in files}
    assert len(stems) == 6
    for key, stem in sorted(stems):     # у каждой анимации записаны все три файла
        assert {(key, f"assets/{stem}{suffix}.gif") for suffix in ("", "-light", "-dark")} <= set(files), (key, stem)
    for (key, rel), rec in sorted(files.items()):
        data = _head_bytes(REPO, f"{_folder(base, key)}/{rel}")
        assert _sha256(data) == rec["sha256"], (key, rel)
        assert f"{_folder(base, key)}/{rel}" not in _ls_tree(base, f"{_folder(base, key)}/"), (key, rel)
    # (4) детекторы защиты записи: коммит зарегистрировал не своё состояние
    rel01 = f"{_folder(base, '01')}/lecture.ipynb"
    late = json.loads(json.dumps(_base_nb(ENV46_COMMIT, rel01)))
    _env42b_touch(_pinned_cell(late, "#44"))
    errs = _pinned_task_errors(base, "01", rel01, cells, late_nb=late)
    assert len(errs) == 1 and errs[0].endswith(f"зарегистрированный sha256 не совпадает с source в коммите задачи "
                                               f"{ENV46_COMMIT[:7]}"), errs
    dark01 = f"{_folder(base, '01')}/assets/l01_bootstrap-dark.gif"
    errs = _pinned46_layer_errors(base, late_files={dark01: b"GIF89a"})
    assert len(errs) == 1 and errs[0].endswith("не совпадает с содержимым assets/l01_bootstrap-dark.gif "
                                               f"в коммите задачи {ENV46_COMMIT[:7]}"), errs
    errs = _pinned46_layer_errors(base, later_from=f"{ENV46_COMMIT}^")
    assert len(errs) == 1 and errs[0].startswith(f"коммит {ENV46_COMMIT[:7]} задачи {ENV46_TASK}"), errs
    # (4) мёртвая запись на дереве: ячейка возвращена к базе, файл удалён
    def revert(folder):
        p = folder / "lecture.ipynb"
        nb = _load(p)
        _pinned_cell(nb, "#44")["source"] = _pinned_cell(_base_nb(base, rel01), "#44")["source"]
        _save(p, nb)

    root = _env46_copy(env46_pristine, tmp_path)
    revert(root / _folder(base, "01"))
    errs = _pinned46_layer_errors(base, head=root)
    assert errs == [f"01: запись #44 ({ENV46_TASK}) мертва: ячейка на дереве не отличается от базы"], errs
    root = _env46_copy(env46_pristine, tmp_path)
    (root / _folder(base, "06") / "assets" / "l06_rollout-dark.gif").unlink()
    errs = _pinned46_layer_errors(base, head=root)
    assert errs == [f"06: запись assets/l06_rollout-dark.gif ({ENV46_TASK}) мертва: файла на дереве нет"], errs


def test_neg_env46_pinned_detectors(base, env46_pristine, tmp_path):
    """ENV-46, детекторы на копиях папок занятий записи (HEAD и база) — каждое нарушение обязано краснеть:
    подмена байта в `*-dark.gif` (sha256 файла), изменённый `src` в записанной ячейке (sha256 source) и
    незарегистрированный `assets/*.gif` (новый файл) — красные и критерием 1, и защитой слоя; удалённый `*-light.gif`
    критерий 1 не видит (на базе файла нет), его ловит защита слоя («запись мертва»); нетронутая копия HEAD зелёная,
    нетронутая копия базы проходит критерию 1, как прежде, и красна защите слоя как мёртвая запись (ячейки не
    отличаются от базы, файлов нет)."""
    cells, files = PINNED_EDITS_46["cells"], PINNED_EDITS_46["files"]

    def core(key, root):
        return core_files_errors(base, root, keys=[key])

    for key in ENV46_KEYS:            # нетронутые копии: HEAD зелёный, база проходит критерий 1, как прежде
        if key in CORE_KEYS:
            assert core(key, _env46_mutate(base, env46_pristine, tmp_path, key, lambda folder: None)) == [], key
            assert core(key, _env46_mutate(base, env46_pristine, tmp_path, key, lambda folder: None, rev=base)) == [], key
    assert _pinned46_layer_errors(base, head=_env46_copy(env46_pristine, tmp_path)) == []
    errs = _pinned46_layer_errors(base, head=_env46_copy(env46_pristine, tmp_path, rev=base))
    assert len(errs) == len(cells) + len(files) and all("мертва" in e for e in errs), errs
    # (1) подмена байта в *-dark.gif: и критерий 1, и запись
    errs = core("06", _env46_mutate(base, env46_pristine, tmp_path, "06", _env46_flip_dark))
    assert len(errs) == 1 and errs[0].endswith("assets/l06_rollout-dark.gif — не совпадает с зарегистрированным "
                                               f"{ENV46_TASK} (sha256)"), errs
    root = _env46_copy(env46_pristine, tmp_path)
    _env46_flip_dark(root / _folder(base, "06"))
    errs = _pinned46_layer_errors(base, head=root)
    assert errs == [f"06: запись assets/l06_rollout-dark.gif ({ENV46_TASK}): sha256 на дереве "
                    f"не совпадает с зарегистрированным"], errs
    # (2) удалённый *-light.gif: критерий 1 о новом файле не знает (на базе его нет), запись — красная
    errs = core("04", _env46_mutate(base, env46_pristine, tmp_path, "04", _env46_drop_light))
    assert errs == [], errs
    root = _env46_copy(env46_pristine, tmp_path)
    _env46_drop_light(root / _folder(base, "04"))
    errs = _pinned46_layer_errors(base, head=root)
    assert errs == [f"04: запись assets/l04_bh-light.gif ({ENV46_TASK}) мертва: файла на дереве нет"], errs
    # (3) изменённый src записанной ячейки (L01-01: критерий 1 л01 — слой L01-01; мутация — одна ошибка слоя)
    errs = core("01", _env46_mutate(base, env46_pristine, tmp_path, "01", _env46_change_src))
    assert len(errs) == 1 and "изменена вне записи L01-01" in errs[0], errs
    root = _env46_copy(env46_pristine, tmp_path)
    _env46_change_src(root / _folder(base, "01"))
    errs = _pinned46_layer_errors(base, head=root)
    assert errs == [f"01: запись #44 ({ENV46_TASK}): source на дереве не совпадает с зарегистрированным (sha256)"], errs
    # (4) незарегистрированный assets/*.gif
    errs = core("01", _env46_mutate(base, env46_pristine, tmp_path, "01", _env46_extra_gif))
    assert errs == [f"01: новый файл: {_folder(base, '01')}/assets/l01_extra.gif"], errs
    root = _env46_copy(env46_pristine, tmp_path)
    _env46_extra_gif(root / _folder(base, "01"))
    errs = _pinned46_layer_errors(base, head=root)
    assert errs == [f"01: незарегистрированный {_folder(base, '01')}/assets/l01_extra.gif"], errs
    # л14 вне критерия 1: нарушение ловится только защитой слоя
    root = _env46_copy(env46_pristine, tmp_path)
    (root / _folder(base, "14") / "assets" / "l14_thompson-light.gif").unlink()
    errs = _pinned46_layer_errors(base, head=root)
    assert errs == [f"14: запись assets/l14_thompson-light.gif ({ENV46_TASK}) мертва: файла на дереве нет"], errs


# ---------------------------------------------------------------- слой ENV-58a (л02: графики «подглядывание» из кода)

@pytest.fixture(scope="module")
def env58a_pristine(tmp_path_factory, base):
    """{(ревизия, ключ): копия папки лекции} — источник мутаций слоя ENV-58a (HEAD — с правками, база — без них)."""
    return {(rev, "02"): _lec_copy(tmp_path_factory.mktemp(f"lec-env58a-{rev[:7]}"), base, rev, "02")
            for rev in ("HEAD", base)}


def _env58a_without_images(cell: dict) -> list[str]:
    """Строки source без растровых вставок и пустых строк — текст ячейки без картинки."""
    return [ln for ln in _src_lines(cell) if "data:image/" not in ln and ln.strip()]


def test_env58a_pinned_layer_guards(base, env58a_pristine, tmp_path):
    """ENV-58a, защита записи на настоящем дереве (критерий 1 с записью — test_inv_1_core_bytes_equal_base):
    (0) запись называет одну задачу ENV-58a, занятие ровно л02 (вне ядра ADR 0036): две markdown-ячейки и одна новая
        code-ячейка после якоря, записи прочих слоёв не задеты, id записей уникальны в ноутбуке, на базе новой ячейки нет;
        строка решения лежит в ADR 0042 слово в слово;
    (1) в записанных markdown-ячейках убраны только вставки картинок: текст без вставок тот же, числа те же (правило
        ENV-09 «в markdown только числа» эту правку не принимает — убраны не числа; проходит только запись sha256; слой
        ENV-29d не использован: он разрешает в записанной ячейке произвольный текст, здесь зарегистрировано ровное состояние);
    (2) запись ожидает свой коммит: новее базы, меняет ноутбук только в записанных ячейках и вставляет новую после
        якоря; запись зарегистрировала ровно его состояние; запись живая; критерий 1 по л02 зелёный;
    (3) детекторы защиты (2) в памяти: коммит меняет ячейку вне записи, metadata/счётчик/source новой ячейки, ставит
        её не после якоря, меняет счётчик старой code-ячейки, ключ ноутбука, лишнюю или недостающую ячейку, запись
        зарегистрировала не состояние коммита, запись мертва в коммите — красные, по одной ошибке; outputs любой
        code-ячейки коммит меняет свободно;
    (4) детекторы критерия 1 на копии HEAD: символ в записанной markdown-ячейке, картинка обратно, новая ячейка
        не после якоря / с иным source / metadata / счётчиком — красные, по одной ошибке; удалённая новая ячейка ловится
        только защитой записи, как и мёртвая запись; нетронутая копия HEAD зелёная; копия базы проходит критерий 1,
        как прежде, и красна защите слоя как мёртвая запись."""
    key = "02"
    rel = _env42b_rel(base, key)
    h_nb, b_nb = _head_nb(REPO, rel), _base_nb(base, rel)
    recs = [*PINNED_EDITS_58A.values(), *PINNED_EDITS_58A_NEW.values()]
    new_id, new_rec = next(iter(_pinned58a_new_cells(key).items()))
    md, md2 = (cid for _, cid in PINNED_EDITS_58A)
    assert ENV58A_KEYS == [key] and {r["task"] for r in recs} == {ENV58A_TASK}                           # (0)
    assert {k for k, _ in PINNED_EDITS_58A} == {k for k, _ in PINNED_EDITS_58A_NEW} == {key}
    assert not set(ENV58A_KEYS) & set(ADR_CORE) and set(ENV58A_KEYS) <= set(CORE_KEYS)
    assert not (set(PINNED_EDITS_58A) | set(PINNED_EDITS_58A_NEW)) & (set(PINNED_ALL) | set(ENV_TEXT_EDITS)
                                                                       | set(INDENT_EDITS) | set(HEADING_EDITS)
                                                                       | set(PINNED_EDITS_46["cells"]))
    assert len(PINNED_EDITS_58A) == 2 and len(PINNED_EDITS_58A_NEW) == 1
    assert new_rec["after"] == md and new_rec["exec"] is None and md2 != md
    assert ENV58A_ADR_LINE in (REPO / ENV58A_ADR).read_text(encoding="utf-8"), \
        "решение по слою не названо в ADR 0042 строкой слово в слово"
    ids = [_cell_id(c) for c in h_nb["cells"]]
    assert all(ids.count(cid) == 1 for _, cid in list(PINNED_EDITS_58A) + list(PINNED_EDITS_58A_NEW))
    assert _at_anchor(ids, new_id, md) and _pinned_cell(b_nb, new_id) is None
    for _, cid in PINNED_EDITS_58A:                                                                # (1) убраны только вставки
        h, b = _pinned_cell(h_nb, cid, key), _pinned_cell(b_nb, cid, key)
        rec = PINNED_EDITS_58A[(key, cid)]
        assert h["cell_type"] == b["cell_type"] == "markdown"
        assert any("data:image/" in ln for ln in _src_lines(b)) and not any("data:image/" in ln for ln in _src_lines(h))
        assert _env58a_without_images(h) == _env58a_without_images(b)                        # числа — без payload картинок
        nums = lambda c: set(NUM.findall(HYP_LABEL.sub("H", "\n".join(_env58a_without_images(c)))))
        assert nums(h) == nums(b)
        assert hashlib.sha256(_src(h).encode("utf-8")).hexdigest() == rec["sha256"]
        assert NUM.sub("#", _src(b)) != NUM.sub("#", _src(h)) and _pinned_cell_errors("x", b, h, rec) == []   # ENV-09 — нет
    sha = _later_commit(rel, ENV58A_TASK, LATER_FROM)                                              # (2) запись ожидает свой коммит
    assert sha is not None and _is_ancestor(base, sha), sha
    assert _pinned58a_layer_errors(base) == [] and core_files_errors(base, REPO, keys=ENV58A_KEYS) == []
    p_nb, e_nb = _base_nb(f"{sha}^", rel), _base_nb(sha, rel)
    assert len(e_nb["cells"]) == len(p_nb["cells"]) + 1 and _pinned_cell(p_nb, new_id) is None
    sha7 = sha[:7]
    errs = _pinned58a_layer_errors(base, later_from=f"{sha}^")
    assert errs == [f"{key}: нет коммита задачи {ENV58A_TASK!r}, меняющего ноутбук позже базы "
                    f"(достижимого из {sha}^)"], errs
    taken = {md, md2, new_id}                                                                      # (3) детекторы защиты
    other = next(cid for c in p_nb["cells"] if (cid := _cell_id(c)) and cid not in taken
                 and c["cell_type"] == "markdown" and _src(c).strip())
    code = next(cid for c in p_nb["cells"] if (cid := _cell_id(c)) and cid not in taken and c["cell_type"] == "code")
    p_by = _by_cid(p_nb)

    def run(fn):
        late = json.loads(json.dumps(e_nb))
        fn(_by_cid(late), late)
        return _pinned58a_layer_errors(base, late_nb=late)

    e_ids = [_cell_id(c) for c in e_nb["cells"]]   # индексы коммита ENV-58a (HEAD после VIS-08a короче — не годится)

    def moved(by, nb):   # новая ячейка — перед якорем, а не после
        nb["cells"].insert(e_ids.index(md), nb["cells"].pop(e_ids.index(new_id)))

    composition = f"{key}: коммит задачи меняет состав или порядок ячеек сверх записи (ожидалась ровно одна новая после якоря)"
    for fn, want in (
            (lambda by, nb: _env42b_touch(by[md]), f"запись {md}: зарегистрированный sha256 не совпадает с source в коммите задачи {sha7}"),
            (lambda by, nb: by[md].__setitem__("source", _src(p_by[md])), f"запись {md} мертва: коммит задачи её не меняет"),
            (lambda by, nb: _env42b_touch(by[other]), f"({other}): изменена вне записи"),
            (lambda by, nb: _env42b_append(by[code], "x = 1\n"), f"({code}): изменена вне записи"),
            (lambda by, nb: by[code].__setitem__("execution_count", 999),
             f"({code}): коммит задачи меняет её сверх source (и outputs code-ячейки)"),
            (lambda by, nb: by[new_id]["metadata"].__setitem__("tags", []),
             f"запись {new_id}: metadata новой ячейки не совпадает с зарегистрированным {ENV58A_TASK}"),
            (lambda by, nb: by[new_id].__setitem__("execution_count", 7),
             f"запись {new_id}: execution_count новой ячейки не совпадает с зарегистрированным {ENV58A_TASK}"),
            (lambda by, nb: _env42b_append(by[new_id], "x = 1\n"),
             f"запись {new_id}: зарегистрированный sha256 не совпадает с source в коммите задачи {sha7}"),
            (moved, f"запись {new_id}: новая ячейка в коммите задачи стоит не после {md}"),
            (lambda by, nb: nb["metadata"].__setitem__("env58a", True), f"{key}: ключ ноутбука изменён"),
            (lambda by, nb: nb["cells"].pop(), composition),
            (lambda by, nb: nb["cells"].pop(e_ids.index(new_id)), composition)):
        errs = run(fn)
        assert len(errs) == 1 and errs[0] == want, (errs, want)
    assert run(lambda by, nb: by[code].__setitem__("outputs", [{"output_type": "stream", "name": "stdout", "text": ["x"]}])) == []

    def mut(fn, rev="HEAD"):
        return _mutated(base, env58a_pristine, tmp_path, rev, key, fn)

    def core(root):
        return core_files_errors(base, root, keys=[key])

    assert core(mut(lambda nb: None)) == [] and core(mut(lambda nb: None, rev=base)) == []       # (4) нетронутые копии
    assert _pinned58a_layer_errors(base, head=env58a_pristine[("HEAD", key)]) == []
    errs = _pinned58a_layer_errors(base, head=env58a_pristine[(base, key)])
    assert len(errs) == 3 and all("мертва: дерево совпадает с базой" in e for e in errs[:2]), errs
    assert errs[2] == f"запись {new_id}: новой ячейки нет на дереве", errs
    b_ids = [_cell_id(c) for c in b_nb["cells"]]   # метка «ячейка i» — позиция на базе (без новых ячеек записей)
    for fn, want in (
            (lambda nb: _env42b_touch(_pinned_cell(nb, md)),
             f"{key}: lecture.ipynb: ячейка {b_ids.index(md)} ({md}): source не совпадает с зарегистрированным {ENV58A_TASK} (sha256)"),
            (lambda nb: _with_lines(_pinned_cell(nb, md2), "![x](data:image/png;base64,iVBORw0KGgo=)"),
             f"{key}: lecture.ipynb: ячейка {b_ids.index(md2)} ({md2}): source не совпадает с зарегистрированным {ENV58A_TASK} (sha256)"),
            (lambda nb: _env42b_append(_pinned_cell(nb, new_id), "x = 1\n"),
             f"{key}: lecture.ipynb: запись {new_id}: source не совпадает с зарегистрированным {ENV58A_TASK} (sha256)"),
            (lambda nb: _pinned_cell(nb, new_id)["metadata"].__setitem__("tags", []),
             f"{key}: lecture.ipynb: запись {new_id}: metadata не совпадает с зарегистрированным {ENV58A_TASK}"),
            (lambda nb: _pinned_cell(nb, new_id).__setitem__("execution_count", 7),
             f"{key}: lecture.ipynb: запись {new_id}: execution_count не совпадает с зарегистрированным {ENV58A_TASK}"),
            (lambda nb: nb["cells"].insert(ids.index(md2), nb["cells"].pop(ids.index(new_id))),
             f"{key}: lecture.ipynb: запись {new_id}: новая ячейка встречается 1 раз(а) или стоит не после {md}")):
        errs = core(mut(fn))
        assert errs == [want], (fn, errs)
    assert core(mut(lambda nb: nb["cells"].pop(ids.index(new_id)))) == []                      # критерий 1 не видит
    root = mut(lambda nb: nb["cells"].pop(ids.index(new_id)))
    assert _pinned58a_layer_errors(base, head=root) == [f"запись {new_id}: новой ячейки нет на дереве"]
    root = mut(lambda nb: _pinned_cell(nb, md).__setitem__("source", _src(_pinned_cell(b_nb, md))))
    assert _pinned58a_layer_errors(base, head=root) == [f"запись {md} мертва: дерево совпадает с базой"]
    root = mut(lambda nb: _env42b_touch(_pinned_cell(nb, md)))
    assert _pinned58a_layer_errors(base, head=root) == \
        [f"запись {md}: source на дереве не совпадает с зарегистрированным {ENV58A_TASK} (sha256)"]


# ---------------------------------------------------------------- слой P1-04-1 (л02: блок «Дельта-метод» после ratio-метрик)

@pytest.fixture(scope="module")
def p104_pristine(tmp_path_factory, base):
    """{(ревизия, ключ): копия папки лекции 02} — источник мутаций слоя P1-04-1 (HEAD — с блоком, база — без него)."""
    return {(rev, "02"): _lec_copy(tmp_path_factory.mktemp(f"lec-p104-{rev[:7]}"), base, rev, "02")
            for rev in ("HEAD", base)}


def test_p104_pinned_layer_guards(base, p104_pristine, tmp_path):
    """P1-04-1, защита записи на настоящем дереве (критерий 1 с записью — test_inv_1_core_bytes_equal_base):
    (0) запись называет одну задачу P1-04-1 и ровно лекцию 02 (в CORE_KEYS, вне ядра ADR 0036): одна новая
        markdown-ячейка l02-delta-method сразу после якоря gM_Ap0KwRdda; записей изменённых ячеек у слоя нет;
    (1) критерий 1 на дереве зелёный: ячейка ровно одна, тип markdown, id/metadata.id, без execution_count/outputs
        и slideshow, source — зарегистрированный sha256; на базе новой ячейки нет;
    (2) коммит задачи — ровно вставка этой ячейки после якоря: прочие ячейки и ключи ноутбука как у родителя;
    (3) дерево живое (HEAD-копия), копия базы проходит критерий 1 как прежде и красна защите слоя как пропажа."""
    key = "02"
    rel = _env42b_rel(base, key)
    h_nb, b_nb = _head_nb(REPO, rel), _base_nb(base, rel)
    new_id, new_rec = next(iter(_pinned_p104_new_cells(key).items()))
    assert P104_KEYS == [key] and {r["task"] for r in PINNED_EDITS_P104_NEW.values()} == {P104_TASK}       # (0)
    assert {k for k, _ in PINNED_EDITS_P104_NEW} == {key} and len(PINNED_EDITS_P104_NEW) == 1
    assert set(P104_KEYS) <= set(CORE_KEYS) and not set(P104_KEYS) & set(ADR_CORE)
    assert not set(PINNED_EDITS_P104_NEW) & (set(PINNED_ALL) | set(ENV_TEXT_EDITS) | set(INDENT_EDITS)
                                              | set(HEADING_EDITS) | set(PINNED_EDITS_46["cells"]))
    assert new_rec["after"] == "gM_Ap0KwRdda" and new_rec["exec"] is None
    ids = [_cell_id(c) for c in h_nb["cells"]]
    assert ids.count(new_id) == 1 and _at_anchor(ids, new_id, new_rec["after"])
    assert _pinned_cell(b_nb, new_id) is None
    h = _pinned_cell(h_nb, new_id)
    assert set(h) == {"cell_type", "id", "metadata", "source"} and h["cell_type"] == "markdown"      # (1)
    assert h["id"] == new_id and h["metadata"] == {"id": new_id}
    assert "execution_count" not in h and "outputs" not in h and "slideshow" not in h["metadata"]
    # P1-04-1b (R2): коммит задачи — следующее зарегистрированное состояние того же блока (точный sha256 записи 1b);
    # P1-05-1: дерево — уже следующее состояние блока (точный sha256 записи P1-05-1), запись P104 не переписана.
    assert set(PINNED_EDITS_P104_1B) == {(key, new_id)}
    assert {r["task"] for r in PINNED_EDITS_P104_1B.values()} == {P104_1B_TASK}
    sha_1b = _later_commit(rel, P104_1B_TASK, LATER_FROM)
    assert sha_1b is not None and _is_ancestor(base, sha_1b)
    h_1b = _pinned_cell(_base_nb(sha_1b, rel), new_id)
    assert hashlib.sha256(_src(h_1b).encode("utf-8")).hexdigest() == PINNED_EDITS_P104_1B[(key, new_id)]["sha256"]
    assert PINNED_EDITS_P104_1B[(key, new_id)]["sha256"] != new_rec["sha256"]
    assert _pinned_p104_1b_ok(key, new_id, h_1b) and not _pinned_p104_1b_ok(key, new_id, h)
    # P1-05-1: коммит задачи — предыдущее состояние блока; P1-05-7a: дерево — следующее состояние (см. ниже)
    sha_1a = _later_commit(rel, P105_TASK, LATER_FROM)
    assert sha_1a is not None and _is_ancestor(base, sha_1a)
    h_1a = _pinned_cell(_base_nb(sha_1a, rel), new_id)
    assert _pinned_p105_ok(key, new_id, h_1a) and not _pinned_p105_ok(key, new_id, h)
    assert _pinned_p105_7a_ok(key, new_id, h)
    assert PINNED_EDITS_P105[(key, new_id)]["sha256"] != PINNED_EDITS_P104_1B[(key, new_id)]["sha256"]
    assert _pinned_p104_new_cell_errors(f"{key}: lecture.ipynb", key, h_nb, _pinned_p104_new_cells(key)) == []
    sha = _later_commit(rel, P104_TASK, LATER_FROM)                                                    # (2)
    assert sha is not None and _is_ancestor(base, sha)
    subj = _git("log", "-1", "--format=%s", sha).decode("utf-8").strip()
    assert _is_task(subj, P104_TASK), subj
    # README л02 — записанная строка о практике П1 (следующее звено цепочки README после ENV-60)
    assert set(PINNED_EDITS_P104_FILES) == {(key, "README.md")}
    assert {r["task"] for r in PINNED_EDITS_P104_FILES.values()} == {P104_TASK}
    readme_rel = f"{_folder(base, key)}/README.md"
    readme_rec = PINNED_EDITS_P104_FILES[(key, "README.md")]
    readme_bytes = (REPO / readme_rel).read_bytes()
    assert _sha256(readme_bytes) == readme_rec["sha256"]
    assert _sha256(_show_bytes(sha, readme_rel)) == readme_rec["sha256"]
    assert _show_bytes(sha, readme_rel) != _show_bytes(f"{sha}^", readme_rel)
    assert _pinned_p104_lesson_file_ok(key, "README.md", readme_bytes)
    assert not _pinned_p104_lesson_file_ok(key, "README.md", _show_bytes(f"{sha}^", readme_rel))
    p_nb, e_nb = _base_nb(f"{sha}^", rel), _base_nb(sha, rel)
    p_ids = [_cell_id(c) for c in p_nb["cells"]]
    e_ids = [_cell_id(c) for c in e_nb["cells"]]
    anchor_i = p_ids.index(new_rec["after"])
    assert len(e_nb["cells"]) == len(p_nb["cells"]) + 1 and _pinned_cell(p_nb, new_id) is None
    assert e_ids.index(new_id) == anchor_i + 1
    assert e_nb["cells"][:anchor_i + 1] == p_nb["cells"][:anchor_i + 1]
    assert e_nb["cells"][anchor_i + 2:] == p_nb["cells"][anchor_i + 1:]
    assert {k: v for k, v in e_nb.items() if k != "cells"} == {k: v for k, v in p_nb.items() if k != "cells"}
    assert _pinned_p104_layer_errors(base) == []
    errs = _pinned_p104_layer_errors(base, later_from=f"{sha}^")
    assert errs == [f"{key}: нет коммита задачи {P104_TASK!r}, меняющего ноутбук позже базы "
                    f"(достижимого из {sha}^)"], errs
    # (3) критерий 1: запись не добавляет ошибок к предсуществующим красным VIS-30 базы (тот же список, что
    # без нашей ячейки/README); на копии базы по-прежнему пусто
    ctrl = Path(tempfile.mkdtemp(dir=tmp_path, prefix="p104-ctrl-"))
    shutil.copytree(p104_pristine[("HEAD", key)], ctrl, dirs_exist_ok=True)
    cp = _lec_nb(ctrl, base, key)
    cnb = _load(cp)
    cnb["cells"] = [c for c in cnb["cells"] if _cell_id(c) != new_id]
    _save(cp, cnb)
    (ctrl / readme_rel).write_bytes(_show_bytes(f"{sha}^", readme_rel))
    head_errors = core_files_errors(base, p104_pristine[("HEAD", key)], keys=[key])
    assert core_files_errors(base, ctrl, keys=[key]) == head_errors
    assert not [e for e in head_errors if new_id in e or "README" in e]
    assert core_files_errors(base, p104_pristine[(base, key)], keys=[key]) == []
    assert _pinned_p104_layer_errors(base, head=p104_pristine[("HEAD", key)]) == []
    assert _pinned_p104_layer_errors(base, head=p104_pristine[(base, key)]) == \
        [f"запись {new_id}: новой ячейки нет на дереве",
         "запись README.md: sha256 на дереве не совпадает с зарегистрированным"]


def test_neg_p104_pinned_detectors(base, p104_pristine, tmp_path):
    """P1-04-1, детекторы защиты записи (2) в памяти (коммит меняет что-то кроме вставки ячейки / иначе её
    описывает) и критерия 1 на копии HEAD (ячейка испорчена / не после якоря / пропала)."""
    key = "02"
    rel = _env42b_rel(base, key)
    h_nb, b_nb = _head_nb(REPO, rel), _base_nb(base, rel)
    new_id, new_rec = next(iter(_pinned_p104_new_cells(key).items()))
    ids = [_cell_id(c) for c in h_nb["cells"]]
    sha = _later_commit(rel, P104_TASK, LATER_FROM)
    assert sha is not None
    sha7 = sha[:7]
    p_nb, e_nb = _base_nb(f"{sha}^", rel), _base_nb(sha, rel)
    p_ids = [_cell_id(c) for c in p_nb["cells"]]
    e_ids = [_cell_id(c) for c in e_nb["cells"]]
    by_e = _by_cid(e_nb)

    def run(fn):
        late = json.loads(json.dumps(e_nb))
        fn(_by_cid(late), late)
        return _pinned_p104_layer_errors(base, late_nb=late)

    other = next(cid for c in p_nb["cells"] if (cid := _cell_id(c)) and c["cell_type"] == "markdown"
                 and cid not in (new_id, new_rec["after"]) and _src(c).strip())
    code = next(cid for c in p_nb["cells"] if (cid := _cell_id(c)) and c["cell_type"] == "code")

    def moved(by, nb):
        nb["cells"].insert(e_ids.index(new_rec["after"]), nb["cells"].pop(e_ids.index(new_id)))

    composition = (f"{key}: коммит задачи меняет состав или порядок ячеек сверх записи "
                   f"(ожидалась ровно одна новая после якоря)")
    for fn, want in (
            (lambda by, nb: by[new_id]["metadata"].__setitem__("tags", []),
             f"запись {new_id}: metadata новой ячейки не совпадает с зарегистрированным {P104_TASK}"),
            (lambda by, nb: by[new_id].__setitem__("execution_count", 7),
             f"запись {new_id}: ключи новой markdown-ячейки "
             f"{sorted({'cell_type', 'execution_count', 'id', 'metadata', 'source'})}"),
            (lambda by, nb: by[new_id].__setitem__("outputs", []),
             f"запись {new_id}: ключи новой markdown-ячейки "
             f"{sorted({'cell_type', 'id', 'metadata', 'outputs', 'source'})}"),
            (lambda by, nb: _env42b_append(by[new_id], "x = 1\n"),
             f"запись {new_id}: зарегистрированный sha256 не совпадает с source в коммите задачи {sha7}"),
            (moved, f"запись {new_id}: новая ячейка в коммите задачи стоит не после {new_rec['after']}"),
            (lambda by, nb: _env42b_touch(by[other]),
             f"({other}): прочие ячейки и их ключи в коммите задачи должны совпадать с родителем"),
            (lambda by, nb: by[code].__setitem__("execution_count", (by[code].get("execution_count") or 0) + 1),
             f"({code}): прочие ячейки и их ключи в коммите задачи должны совпадать с родителем"),
            (lambda by, nb: nb["metadata"].__setitem__("p104", True), f"{key}: ключ ноутбука изменён"),
            (lambda by, nb: nb["cells"].append({"cell_type": "markdown", "id": "p104-extra", "metadata": {},
                                                 "source": ["x"]}), composition),
            (lambda by, nb: nb["cells"].append(json.loads(json.dumps(by[new_id]))), composition),
            (lambda by, nb: nb["cells"].pop(e_ids.index(new_id)), composition)):
        errs = run(fn)
        assert errs == [want], (fn, errs, want)

    def mut(fn, rev="HEAD"):
        return _mutated(base, p104_pristine, tmp_path, rev, key, fn)

    def core(root):
        return core_files_errors(base, root, keys=[key])

    assert core(mut(lambda nb: None, rev=base)) == []
    pre = core(mut(lambda nb: None))   # предсуществующие красные VIS-30 (input HEAD) — не от нашей записи
    assert pre and all("VIS-30" in e for e in pre), pre
    for fn, want in (
            (lambda nb: _env42b_append(_pinned_cell(nb, new_id), "x = 1\n"),
             f"{key}: lecture.ipynb: запись {new_id}: source не совпадает с зарегистрированным {P104_TASK} (sha256)"),
            (lambda nb: _pinned_cell(nb, new_id)["metadata"].__setitem__("tags", []),
             f"{key}: lecture.ipynb: запись {new_id}: metadata не совпадает с зарегистрированным {P104_TASK}"),
            (lambda nb: _pinned_cell(nb, new_id).__setitem__("execution_count", 7),
             f"{key}: lecture.ipynb: запись {new_id}: ключи новой markdown-ячейки "
             f"{sorted({'cell_type', 'execution_count', 'id', 'metadata', 'source'})}"),
            (lambda nb: _pinned_cell(nb, new_id).__setitem__("outputs", []),
             f"{key}: lecture.ipynb: запись {new_id}: ключи новой markdown-ячейки "
             f"{sorted({'cell_type', 'id', 'metadata', 'outputs', 'source'})}"),
            (lambda nb: nb["cells"].insert(ids.index(new_rec["after"]), nb["cells"].pop(ids.index(new_id))),
             f"{key}: lecture.ipynb: запись {new_id}: новая ячейка встречается 1 раз(а) или стоит не после "
             f"{new_rec['after']}"),
            (lambda nb: nb["cells"].append(json.loads(json.dumps(_pinned_cell(nb, new_id)))),
             f"{key}: lecture.ipynb: запись {new_id}: новая ячейка встречается 2 раз(а) или стоит не после "
             f"{new_rec['after']}")):
        errs = [e for e in core(mut(fn)) if e not in pre]
        assert errs == [want], (fn, errs, want)
    # критерий 1 пропажу новой ячейки не видит (дерево выглядит как база) — её ловит защита записи
    assert [e for e in core(mut(lambda nb: nb["cells"].pop(ids.index(new_id)))) if e not in pre] == []
    root = mut(lambda nb: nb["cells"].pop(ids.index(new_id)))
    assert _pinned_p104_layer_errors(base, head=root) == [f"запись {new_id}: новой ячейки нет на дереве"]
    # README л02 возвращён к состоянию ENV-60 (предыдущее звено): критерий 1 его принимает, защита P1-04-1 — нет
    root = Path(tempfile.mkdtemp(dir=tmp_path, prefix="p104-readme-"))
    shutil.copytree(p104_pristine[("HEAD", key)], root, dirs_exist_ok=True)
    readme_rel = f"{_folder(base, key)}/README.md"
    (root / readme_rel).write_bytes(_show_bytes(f"{sha}^", readme_rel))
    assert [e for e in core(root) if e not in pre] == []
    assert _pinned_p104_layer_errors(base, head=root) == \
        ["запись README.md: sha256 на дереве не совпадает с зарегистрированным"]


# ---------------------------------------------------------------- слой P1-05-1 (л02: блок «Дельта-метод» и ячейка 55)

@pytest.fixture(scope="module")
def p105_pristine(tmp_path_factory, base):
    """{(ревизия, ключ): копия папки лекции 02} — источник мутаций слоя P1-05-1 (HEAD — с правкой, база — без неё)."""
    return {(rev, "02"): _lec_copy(tmp_path_factory.mktemp(f"lec-p105-{rev[:7]}"), base, rev, "02")
            for rev in ("HEAD", base)}


def test_p105_pinned_layer_guards(base, p105_pristine, tmp_path):
    """P1-05-1 (specs/P1-05.md §3, I3–I4): следующее зарегистрированное состояние двух ячеек л02 — блока
    `l02-delta-method` (sha256) и ячейки 55 `gM_Ap0KwRdda` (sha256); записи P104 и ENV-43 не переписаны.
    (0) запись называет одну задачу P1-05-1, занятие 02 (вне ядра ADR 0036) и ровно две ячейки;
    (1) дерево: sha256 `source` обеих ячеек — записи P1-05-1; блок на прежнем месте (сразу после якоря), markdown,
        id/metadata.id/набор ключей — как у записи P1-04-1; ячейка 55 — только source от базы;
    (2) коммит задачи: меняет ровно эти две ячейки (только source), прочие ячейки и ключ ноутбука — как у родителя;
        родитель — состояния P1-04-1b (блок) и ENV-43 (ячейка 55);
    (3) критерий 1 на копии HEAD и на базе: ошибок, названных записью P1-05-1, нет (красные VIS-30 предсуществуют)."""
    key = "02"
    rel = _env42b_rel(base, key)
    h_nb, b_nb = _head_nb(REPO, rel), _base_nb(base, rel)
    h_by, b_by = _by_cid(h_nb), _by_cid(b_nb)
    rec55 = PINNED_EDITS_P105[(key, "gM_Ap0KwRdda")]
    rec56 = PINNED_EDITS_P105[(key, "l02-delta-method")]
    rec56a = PINNED_EDITS_P105_7A[(key, "l02-delta-method")]
    assert P105_KEYS == [key] and {r["task"] for r in PINNED_EDITS_P105.values()} == {P105_TASK}
    assert set(PINNED_EDITS_P105) == {(key, "gM_Ap0KwRdda"), (key, "l02-delta-method")}
    assert not set(P105_KEYS) & set(ADR_CORE)
    ids = [_cell_id(c) for c in h_nb["cells"]]
    assert ids.count("l02-delta-method") == 1 and _at_anchor(ids, "l02-delta-method", "gM_Ap0KwRdda")
    assert _sha256(_src(h_by["gM_Ap0KwRdda"]).encode("utf-8")) == rec55["sha256"]
    assert _sha256(_src(h_by["l02-delta-method"]).encode("utf-8")) == rec56a["sha256"]
    # (1) ячейка 55: только source от базы; правило P1-05-1 принимает, прежняя запись ENV-43 — уже нет
    assert _pinned_cell_errors("x", b_by["gM_Ap0KwRdda"], h_by["gM_Ap0KwRdda"], rec55) == []
    assert _pinned_cell_errors("x", b_by["gM_Ap0KwRdda"], h_by["gM_Ap0KwRdda"],
                               PINNED_EDITS_43[(key, "gM_Ap0KwRdda")]) != []
    # блок: прежние якорь/тип/id/metadata/ключи; запись P104 не переписана — дерево принято как следующее состояние
    hb = h_by["l02-delta-method"]
    assert hb["cell_type"] == "markdown" and hb["id"] == "l02-delta-method" \
        and hb["metadata"] == {"id": "l02-delta-method"} and set(hb) == {"cell_type", "id", "metadata", "source"}
    assert _pinned_p104_new_cell_errors(f"{key}: lecture.ipynb", key, h_nb, _pinned_p104_new_cells(key)) == []
    assert _pinned_p105_7a_ok(key, "l02-delta-method", hb) and not _pinned_p105_ok(key, "l02-delta-method", hb) \
        and not _pinned_p104_1b_ok(key, "l02-delta-method", hb)
    assert PINNED_EDITS_P104_NEW[(key, "l02-delta-method")]["task"] == P104_TASK
    assert PINNED_EDITS_P104_1B[(key, "l02-delta-method")]["task"] == P104_1B_TASK
    assert PINNED_EDITS_43[(key, "gM_Ap0KwRdda")]["task"] == "ENV-43"
    assert rec56["sha256"] not in {PINNED_EDITS_P104_NEW[(key, "l02-delta-method")]["sha256"],
                                   PINNED_EDITS_P104_1B[(key, "l02-delta-method")]["sha256"]}
    assert rec55["sha256"] != PINNED_EDITS_43[(key, "gM_Ap0KwRdda")]["sha256"]
    # (2) коммит задачи — ровно две ячейки, только source
    sha = _later_commit(rel, P105_TASK, LATER_FROM)
    assert sha is not None and _is_ancestor(base, sha)
    subj = _git("log", "-1", "--format=%s", sha).decode("utf-8").strip()
    assert _is_task(subj, P105_TASK), subj
    p_nb, e_nb = _base_nb(f"{sha}^", rel), _base_nb(sha, rel)
    assert len(p_nb["cells"]) == len(e_nb["cells"]) == len(h_nb["cells"])
    changed = [i for i, (p, e) in enumerate(zip(p_nb["cells"], e_nb["cells"])) if p != e]
    assert changed == [55, 56], changed
    assert _cell_id(e_nb["cells"][55]) == "gM_Ap0KwRdda" and _cell_id(e_nb["cells"][56]) == "l02-delta-method"
    for i in changed:
        p, e = p_nb["cells"][i], e_nb["cells"][i]
        assert set(p) == set(e) and all(p[k] == e[k] for k in set(p) if k != "source"), i
        assert _sha256(_src(e).encode("utf-8")) == PINNED_EDITS_P105[(key, _cell_id(e))]["sha256"], i
    assert {k: v for k, v in p_nb.items() if k != "cells"} == {k: v for k, v in e_nb.items() if k != "cells"}
    assert _sha256(_src(p_nb["cells"][56]).encode("utf-8")) == PINNED_EDITS_P104_1B[(key, "l02-delta-method")]["sha256"]
    assert _sha256(_src(p_nb["cells"][55]).encode("utf-8")) == PINNED_EDITS_43[(key, "gM_Ap0KwRdda")]["sha256"]
    # (3) критерий 1: запись P1-05-1 не добавляет ошибок (красные VIS-30 предсуществуют)
    def core(root):
        return core_files_errors(base, root, keys=[key])

    def mut(fn, rev="HEAD"):
        return _mutated(base, p105_pristine, tmp_path, rev, key, fn)

    assert core(mut(lambda nb: None, rev=base)) == []
    pre = core(mut(lambda nb: None))
    assert pre and all("VIS-30" in e for e in pre), pre
    assert not any("gM_Ap0KwRdda" in e or "l02-delta-method" in e for e in pre), pre

    def added(fn):
        return [e for e in core(mut(fn)) if e not in pre]

    for fn, want in (
            (lambda nb: _env42b_touch(_by_cid(nb)["gM_Ap0KwRdda"]),
             f"{key}: lecture.ipynb: ячейка 24 (gM_Ap0KwRdda): source не совпадает с зарегистрированным ENV-43 (sha256)"),
            (lambda nb: _env42b_touch(_by_cid(nb)["l02-delta-method"]),
             f"{key}: lecture.ipynb: запись l02-delta-method: source не совпадает с зарегистрированным {P104_TASK} (sha256)"),
            (lambda nb: _by_cid(nb)["gM_Ap0KwRdda"].setdefault("metadata", {}).__setitem__("p105", True),
             f"{key}: lecture.ipynb: ячейка 24 (gM_Ap0KwRdda): metadata изменён"),
            (lambda nb: _by_cid(nb)["l02-delta-method"].setdefault("metadata", {}).__setitem__("tags", []),
             f"{key}: lecture.ipynb: запись l02-delta-method: metadata не совпадает с зарегистрированным {P104_TASK}")):
        errs = added(fn)
        assert errs == [want], (fn, errs, want)
    # без записи P1-05-1 (ячейка 55 возвращена к базе) критерий 1 зелёный — запись нужна и жива
    assert added(lambda nb: _by_cid(nb)["gM_Ap0KwRdda"].__setitem__(
        "source", _by_cid(b_nb)["gM_Ap0KwRdda"]["source"])) == []


def test_p105_7a_pinned_layer_guards(base):
    """P1-05-7a (specs/P1-05.md §12.1, R3–R5): следующее зарегистрированное состояние блока `l02-delta-method` —
    точный sha256; ячейка 55 не меняется (запись P1-05-1 действует); коммит задачи меняет ровно ячейку 56 (только
    `source`), родитель — состояние P1-05-1; критерий 1 на дереве — без ошибок, названных P1-05-7a."""
    key = "02"
    rel = _env42b_rel(base, key)
    h_nb = _head_nb(REPO, rel)
    h_by = _by_cid(h_nb)
    assert P105_7A_TASK == "P1-05-7a"
    assert set(PINNED_EDITS_P105_7A) == {(key, "l02-delta-method")}
    assert {r["task"] for r in PINNED_EDITS_P105_7A.values()} == {P105_7A_TASK}
    rec = PINNED_EDITS_P105_7A[(key, "l02-delta-method")]
    hb = h_by["l02-delta-method"]
    assert _pinned_p105_7a_ok(key, "l02-delta-method", hb)
    assert _sha256(_src(hb).encode("utf-8")) == rec["sha256"]
    # ячейка 55 не менялась с P1-05-1; запись P1-05-1 не переписана — её коммит даёт предыдущее состояние блока
    assert _sha256(_src(h_by["gM_Ap0KwRdda"]).encode("utf-8")) == PINNED_EDITS_P105[(key, "gM_Ap0KwRdda")]["sha256"]
    sha_prev = _later_commit(rel, P105_TASK, LATER_FROM)
    assert sha_prev is not None and _is_ancestor(base, sha_prev)
    h_prev = _pinned_cell(_base_nb(sha_prev, rel), "l02-delta-method")
    assert _pinned_p105_ok(key, "l02-delta-method", h_prev)
    assert _sha256(_src(h_prev).encode("utf-8")) == PINNED_EDITS_P105[(key, "l02-delta-method")]["sha256"]
    assert _sha256(_src(h_prev).encode("utf-8")) != rec["sha256"]

    sha = _later_commit(rel, P105_7A_TASK, LATER_FROM)
    assert sha is not None and _is_ancestor(base, sha)
    subj = _git("log", "-1", "--format=%s", sha).decode("utf-8").strip()
    assert _is_task(subj, P105_7A_TASK), subj
    p_nb, e_nb = _base_nb(f"{sha}^", rel), _base_nb(sha, rel)
    assert len(p_nb["cells"]) == len(e_nb["cells"]) == len(h_nb["cells"])
    changed = [i for i, (p, e) in enumerate(zip(p_nb["cells"], e_nb["cells"])) if p != e]
    assert changed == [56], changed
    p, e = p_nb["cells"][56], e_nb["cells"][56]
    assert _cell_id(e) == "l02-delta-method"
    assert set(p) == set(e) and all(p[k] == e[k] for k in set(p) if k != "source")
    assert _sha256(_src(e).encode("utf-8")) == rec["sha256"]
    assert _sha256(_src(p).encode("utf-8")) == PINNED_EDITS_P105[(key, "l02-delta-method")]["sha256"]
    assert {k: v for k, v in p_nb.items() if k != "cells"} == {k: v for k, v in e_nb.items() if k != "cells"}
    errs = core_files_errors(base, REPO, keys=[key])
    assert not [x for x in errs if "l02-delta-method" in x or "gM_Ap0KwRdda" in x], errs


# ---------------------------------------------------------------- слой ENV-67 (все занятия критерия 1: раздел «## Источники»)

@pytest.fixture(scope="module")
def env67_pristine(tmp_path_factory, base):
    """{(ревизия, ключ): копия папки лекции} — источник мутаций критерия 1 слоя ENV-67 (HEAD — с разделом, база — без него);
    л02 — новая ячейка, л03 — изменённая gen067."""
    return {(rev, key): _lec_copy(tmp_path_factory.mktemp(f"lec-env67-{rev[:7]}-{key}"), base, rev, key)
            for rev in ("HEAD", base) for key in ("02", "03")}


ENV67_LINK = re.compile(r"\]\((https?://[^)\s]+)\)")


def _env67_readme_links(base: str, key: str) -> list:
    """URL раздела «## Источники» README занятия (до следующего `## `), в порядке README."""
    text = (REPO / _folder(base, key) / "README.md").read_text(encoding="utf-8")
    body = text[re.search(r"(?m)^## Источники[ \t]*$", text).end():]
    return ENV67_LINK.findall(body[:re.search(r"(?m)^## ", body).start()] if re.search(r"(?m)^## ", body) else body)


def test_env67_pinned_layer_guards(base, env67_pristine, tmp_path):
    """ENV-67, защита записи на настоящем дереве (критерий 1 с записью — test_inv_1_core_bytes_equal_base):
    (0) запись называет одну задачу ENV-67 и ровно занятия критерия 1 (л03, л07 — ядро ADR 0036: дополнение в конец
        по решению ведущего); в л01, 02, 04–08 — по одной новой markdown-ячейке после последней ячейки базы, в л03 —
        запись sha256 ячейки gen067; записи прочих слоёв не задеты, id новых ячеек уникальны, на базе их нет; строка
        решения лежит в ADR 0042 слово в слово;
    (1) новая ячейка — раздел «## Источники» из README занятия: заголовок в первой строке, подзаголовок «### Основные
        источники», ≥ 2 внешних ссылок, URL те же и в том же порядке, что в разделе README; в л03 базовая gen067 без
        подзаголовка, на дереве — с ним, список тот же;
    (2) запись ожидает свой коммит: новее базы, меняет ноутбук только записанной ячейкой (л03) и вставляет новую после
        якоря; запись зарегистрировала ровно его состояние; запись живая; критерий 1 по всем занятиям записи зелёный;
    (3) детекторы защиты (2) в памяти (л02 — новая ячейка, л03 — изменённая): коммит меняет ячейку вне записи, metadata/
        счётчик/outputs/source новой ячейки, ставит её не после якоря, счётчик старой code-ячейки, ключ ноутбука, лишнюю
        или недостающую ячейку, запись зарегистрировала не состояние коммита, мёртвая запись — красные, по одной ошибке;
        outputs любой code-ячейки коммит меняет свободно;
    (4) детекторы критерия 1 на копии HEAD: символ в ячейке вне записи, новая ячейка не последняя / с иным source /
        metadata / outputs — красные, по одной ошибке; удалённая новая ячейка ловится только защитой записи; нетронутая
        копия HEAD зелёная; копия базы проходит критерий 1, как прежде, и красна защите слоя (л03 — мёртвая запись,
        л02 — новой ячейки нет)."""
    recs = [*PINNED_EDITS_67.values(), *PINNED_EDITS_67_NEW.values()]
    assert {r["task"] for r in recs} == {ENV67_TASK}                                            # (0)
    assert ENV67_KEYS == sorted({k for k, _ in PINNED_EDITS_67} | {k for k, _ in PINNED_EDITS_67_NEW})
    assert set(ENV67_KEYS) <= set(CORE_KEYS) and {k for k, _ in PINNED_EDITS_67} == {"03"} and "07" in ENV67_KEYS
    assert not (set(PINNED_EDITS_67) | set(PINNED_EDITS_67_NEW)) & (set(PINNED_ALL) | set(ENV_TEXT_EDITS)
                                                                     | set(INDENT_EDITS) | set(HEADING_EDITS)
                                                                     | set(PINNED_EDITS_46["cells"]) | set(PINNED_EDITS_58A)
                                                                     | set(PINNED_EDITS_58A_NEW))
    assert len(PINNED_EDITS_67) == 1 and len(PINNED_EDITS_67_NEW) == 7
    assert ENV67_ADR_LINE in (REPO / ENV67_ADR).read_text(encoding="utf-8"), \
        "решение по слою не названо в ADR 0042 строкой слово в слово"
    for key in ENV67_KEYS:                                                                      # (1) раздел из README
        rel = _env42b_rel(base, key)
        h_nb, b_nb = _head_nb(REPO, rel), _base_nb(base, rel)
        ids = [_cell_id(c) for c in h_nb["cells"]]
        rd_links = _env67_readme_links(base, key)
        assert len(rd_links) >= 2, key
        new = _pinned67_new_cells(key)
        if new:
            (cid, rec), = new.items()
            assert rec["after"] == _cell_id(b_nb["cells"][-1]) and rec["exec"] is None and _pinned_cell(b_nb, cid) is None
            if key == "01":
                # L01-01: на дереве l01-sources стоит после мини-демо (сдвиг зарегистрирован слоем L01-01)
                assert ids[-1] == cid and ids.count(cid) == 1 and ids[ids.index(cid) - 1] == "l01-01-demo-q5"
            else:
                assert _at_anchor(ids, cid, rec["after"]) and ids[-1] == cid and ids.count(cid) == 1
            h = _pinned_cell(h_nb, cid)
            assert h["cell_type"] == "markdown" and "outputs" not in h and "execution_count" not in h
            assert _src(h).startswith("## Источники\n\n### Основные источники\n\n") and ENV67_LINK.findall(_src(h)) == rd_links, key
        else:
            (cid, rec), = [(cid, r) for (k, cid), r in PINNED_EDITS_67.items() if k == key]
            h, b = _pinned_cell(h_nb, cid), _pinned_cell(b_nb, cid)
            # VIS-26 (пакет 3): gen067 л03 — последняя ячейка базового состава; после неё добавлен vis26-03-takeaways
            b_ids = {_cell_id(c) for c in b_nb["cells"]}
            assert [x for x in ids if x in b_ids][-1] == cid and h["cell_type"] == b["cell_type"] == "markdown"
            assert "### " not in _src(b) and _src(h) == _src(b).replace("## Источники\n\n", "## Источники\n\n### Основные источники\n\n", 1)
            assert ENV67_LINK.findall(_src(h)) == rd_links, key
        assert hashlib.sha256(_src(h).encode("utf-8")).hexdigest() == rec["sha256"], key
    shas = {key: _later_commit(_env42b_rel(base, key), ENV67_TASK, LATER_FROM) for key in ENV67_KEYS}   # (2) свой коммит
    assert all(s is not None and _is_ancestor(base, s) for s in shas.values()), shas
    assert len(set(shas.values())) == 1, shas   # одна задача — один коммит по всем занятиям записи
    assert _pinned67_layer_errors(base) == []
    assert core_files_errors(base, REPO, keys=["01"]) == [] and _pinned_l0101_layer_errors() == []
    # остальные занятия записи — с фильтром предсуществующего дрейфа 02–08 (см. отчёт L01-01)
    assert _l0101_filter_pre_existing(core_files_errors(base, REPO, keys=ENV67_KEYS)) == []
    sha = shas["02"]
    sha7 = sha[:7]
    errs = _pinned67_layer_errors(base, later_from=f"{sha}^")
    assert errs == [f"{key}: нет коммита задачи {ENV67_TASK!r}, меняющего ноутбук позже базы (достижимого из {sha}^)"
                    for key in ENV67_KEYS], errs
    for key in ("02", "03"):                                                                    # (3) детекторы защиты
        rel = _env42b_rel(base, key)
        new = _pinned67_new_cells(key)
        (mod_id,) = [cid for k, cid in PINNED_EDITS_67 if k == key] or [None]
        p_nb, e_nb = _base_nb(f"{sha}^", rel), _base_nb(sha, rel)
        if new:
            new_id, rec = next(iter(new.items()))
            assert len(e_nb["cells"]) == len(p_nb["cells"]) + 1 and _pinned_cell(p_nb, new_id) is None
        else:
            new_id, rec = None, None
            mod_rec = PINNED_EDITS_67[(key, mod_id)]
            assert len(e_nb["cells"]) == len(p_nb["cells"])
        taken = {c for c in (mod_id, new_id) if c}
        other = next(cid for c in p_nb["cells"] if (cid := _cell_id(c)) and cid not in taken
                     and c["cell_type"] == "markdown" and _src(c).strip())
        code = next(cid for c in p_nb["cells"] if (cid := _cell_id(c)) and cid not in taken and c["cell_type"] == "code")
        p_by = _by_cid(p_nb)
        e_ids = [_cell_id(c) for c in e_nb["cells"]]

        def run(fn):
            late = json.loads(json.dumps(e_nb))
            fn(_by_cid(late), late)
            return _pinned67_layer_errors(base, late_nb=late, keys=[key])

        composition = f"{key}: коммит задачи меняет состав или порядок ячеек сверх записи (ожидалась ровно одна новая после якоря)"
        if new:
            def moved(by, nb):   # новая ячейка — перед якорем, а не после
                nb["cells"].insert(e_ids.index(rec["after"]), nb["cells"].pop(e_ids.index(new_id)))

            cases = (
                (lambda by, nb: _env42b_touch(by[new_id]), f"запись {new_id}: зарегистрированный sha256 не совпадает с source в коммите задачи {sha7}"),
                (lambda by, nb: by[new_id]["metadata"].__setitem__("tags", []),
                 f"запись {new_id}: metadata новой ячейки не совпадает с зарегистрированным {ENV67_TASK}"),
                (lambda by, nb: by[new_id].__setitem__("outputs", []),
                 f"запись {new_id}: outputs новой ячейки не совпадает с зарегистрированным {ENV67_TASK}"),
                (moved, f"запись {new_id}: новая ячейка в коммите задачи стоит не после {rec['after']}"),
                (lambda by, nb: nb["cells"].pop(), composition),
                (lambda by, nb: nb["cells"].pop(e_ids.index(other)), composition))
        else:
            cases = (
                (lambda by, nb: _env42b_touch(by[mod_id]), f"запись {mod_id}: зарегистрированный sha256 не совпадает с source в коммите задачи {sha7}"),
                (lambda by, nb: by[mod_id].__setitem__("source", _src(p_by[mod_id])), f"запись {mod_id} мертва: коммит задачи её не меняет"),
                (lambda by, nb: by[mod_id]["metadata"].__setitem__("tags", []), f"({mod_id}): коммит задачи меняет её сверх source (и outputs code-ячейки)"),
                (lambda by, nb: nb["cells"].pop(), composition),
                (lambda by, nb: nb["cells"].pop(e_ids.index(other)), composition))
        for fn, want in cases + (
                (lambda by, nb: _env42b_touch(by[other]), f"({other}): изменена вне записи"),
                (lambda by, nb: _env42b_append(by[code], "x = 1\n"), f"({code}): изменена вне записи"),
                (lambda by, nb: by[code].__setitem__("execution_count", 999),
                 f"({code}): коммит задачи меняет её сверх source (и outputs code-ячейки)"),
                (lambda by, nb: nb["metadata"].__setitem__("env67", True), f"{key}: ключ ноутбука изменён")):
            errs = run(fn)
            assert len(errs) == 1 and errs[0] == want, (key, errs, want)
        assert run(lambda by, nb: by[code].__setitem__("outputs", [{"output_type": "stream", "name": "stdout", "text": ["x"]}])) == []

    key = "02"                                                                                   # (4) детекторы критерия 1
    rel = _env42b_rel(base, key)
    h_nb, b_nb = _head_nb(REPO, rel), _base_nb(base, rel)
    new_id, rec = next(iter(_pinned67_new_cells(key).items()))
    ids, b_ids = [_cell_id(c) for c in h_nb["cells"]], [_cell_id(c) for c in b_nb["cells"]]

    def mut(fn, rev="HEAD", k=key):
        return _mutated(base, env67_pristine, tmp_path, rev, k, fn)

    def core(root, k=key):
        return core_files_errors(base, root, keys=[k])

    assert core(mut(lambda nb: None)) == [] and core(mut(lambda nb: None, rev=base)) == []       # нетронутые копии
    assert core(mut(lambda nb: None, k="03"), "03") == [] and core(mut(lambda nb: None, rev=base, k="03"), "03") == []
    assert _pinned67_layer_errors(base, head=env67_pristine[("HEAD", key)], keys=[key]) == []
    assert _pinned67_layer_errors(base, head=env67_pristine[("HEAD", "03")], keys=["03"]) == []
    assert _pinned67_layer_errors(base, head=env67_pristine[(base, key)], keys=[key]) == [f"запись {new_id}: новой ячейки нет на дереве"]
    assert _pinned67_layer_errors(base, head=env67_pristine[(base, "03")], keys=["03"]) == ["запись gen067 мертва: дерево совпадает с базой"]
    other = next(cid for c in b_nb["cells"] if (cid := _cell_id(c)) and cid not in (new_id,) and c["cell_type"] == "markdown"
                 and _src(c).strip() and not NUM.search(_src(c).rstrip()[-3:]))
    for fn, want in (
            (lambda nb: _env42b_touch(_by_cid(nb)[other]),
             f"{key}: lecture.ipynb: ячейка {b_ids.index(other)} ({other}): source изменён вне чисел"),
            (lambda nb: _env42b_append(_pinned_cell(nb, new_id), "x\n"),
             f"{key}: lecture.ipynb: запись {new_id}: source не совпадает с зарегистрированным {ENV67_TASK} (sha256)"),
            (lambda nb: _pinned_cell(nb, new_id)["metadata"].__setitem__("tags", []),
             f"{key}: lecture.ipynb: запись {new_id}: metadata не совпадает с зарегистрированным {ENV67_TASK}"),
            (lambda nb: _pinned_cell(nb, new_id).__setitem__("outputs", []),
             f"{key}: lecture.ipynb: запись {new_id}: outputs не совпадает с зарегистрированным {ENV67_TASK}"),
            (lambda nb: nb["cells"].insert(ids.index(rec["after"]), nb["cells"].pop(ids.index(new_id))),
             f"{key}: lecture.ipynb: запись {new_id}: новая ячейка встречается 1 раз(а) или стоит не после {rec['after']}"),
            (lambda nb: nb["cells"].append({"cell_type": "markdown", "id": "env67-after", "metadata": {}, "source": ["x"]}), "append"),
            (lambda nb: (nb["cells"].pop(), nb["cells"].append({"cell_type": "markdown", "id": "env67-x", "metadata": {}, "source": ["x"]})), "swap")):
        if want in ("append", "swap"):   # незарегистрированная ячейка вместо/после записанной — счётчик, как у всякой новой
            errs = core(mut(fn))
            assert len(errs) == 1 and errs[0] == (f"{key}: lecture.ipynb: число ячеек изменено: {len(b_ids)} -> {len(b_ids) + 1}"
                                                 f"{' (без новой ячейки записи ENV-58a)' if key == '02' else ''} (без новой ячейки записи ENV-67)"
                                         f"{' (без новых ячеек записи VIS-09f)' if key == '02' else ''}"
                                                 f"{' (без новых ячеек записи VIS-20)' if key == '02' else ''}"), (want, errs)
            if want == "swap":   # записанная ячейка пропала — ловит только защита записи
                assert _pinned67_layer_errors(base, head=mut(fn), keys=[key]) == [f"запись {new_id}: новой ячейки нет на дереве"]
            continue
        errs = core(mut(fn))
        assert errs == [want], (fn, errs)
    assert core(mut(lambda nb: nb["cells"].pop(ids.index(new_id)))) == []                      # критерий 1 пропажу не видит
    root = mut(lambda nb: nb["cells"].pop(ids.index(new_id)))
    assert _pinned67_layer_errors(base, head=root, keys=[key]) == [f"запись {new_id}: новой ячейки нет на дереве"]
    root = mut(lambda nb: _env42b_touch(_pinned_cell(nb, new_id)))
    assert _pinned67_layer_errors(base, head=root, keys=[key]) == []                           # содержимое новой ячейки на дереве — критерий 1 (выше)
    mod_id = next(cid for k, cid in PINNED_EDITS_67 if k == "03")
    root = mut(lambda nb: _pinned_cell(nb, mod_id).__setitem__("source", _src(_pinned_cell(_base_nb(base, _env42b_rel(base, "03")), mod_id))), k="03")
    assert core_files_errors(base, root, keys=["03"]) == []                                   # базовый source проходит критерий 1 —
    assert _pinned67_layer_errors(base, head=root, keys=["03"]) == ["запись gen067 мертва: дерево совпадает с базой"]   # мёртвую запись ловит защита
    root = mut(lambda nb: _env42b_touch(_pinned_cell(nb, mod_id)), k="03")
    gen_i = [_cell_id(c) for c in _base_nb(base, _env42b_rel(base, "03"))["cells"]].index(mod_id)
    assert core_files_errors(base, root, keys=["03"]) == \
        [f"03: lecture.ipynb: ячейка {gen_i} ({mod_id}): source не совпадает с зарегистрированным {ENV67_TASK} (sha256)"]
    assert _pinned67_layer_errors(base, head=root, keys=["03"]) == \
        [f"запись {mod_id}: source на дереве не совпадает с зарегистрированным {ENV67_TASK} (sha256)"]


# ---------------------------------------------------------------- слой VIS-07 (л06/л07: новые объясняющие ячейки)

@pytest.fixture(scope="module")
def vis07_pristine(tmp_path_factory, base):
    """{(ревизия, ключ): копия папки лекции} — источник мутаций критерия 1 слоя VIS-07 (HEAD — с новыми ячейками,
    база — без них)."""
    return {(rev, key): _lec_copy(tmp_path_factory.mktemp(f"lec-vis07-{rev[:7]}-{key}"), base, rev, key)
            for rev in ("HEAD", base) for key in ("06", "07")}


def test_vis07_pinned_layer_guards(base, vis07_pristine, tmp_path):
    """VIS-07, защита записи на настоящем дереве и в коммите задачи:
    (0) запись называет одну задачу VIS-07 и ровно л06/л07 (оба в CORE_KEYS; л09 вне сторожа); в 06 пять новых ячеек
        (md, code, md, code, md) с top-level `id` и `metadata.id`, в 07 три (md, code, md) только с `metadata.id`;
        якоря — цепочкой, на базе новых ячеек нет, id уникальны, `source` — по sha256, «## Источники» обеих лекций
        последняя и остаётся на якоре ENV-67 (л06 — сразу после gen056);
    (1) запись живая: коммит задачи новее базы, один на оба занятия, тема — VIS-07; критерий 1 по л06/л07 зелёный;
    (2) детекторы защиты записи в памяти (late_nb): изменённый source/metadata/счётчик/outputs новой ячейки, сдвиг
        новой ячейки, лишняя/недостающая ячейка, правка существующей ячейки или ключа ноутбука — красные;
    (3) детекторы критерия 1 на копиях HEAD: правка существующей ячейки и новой ячейки (source/metadata/сдвиг) —
        красные; удалённую новую ячейку критерий 1 не видит (проекция), её ловит защита записи; копия HEAD зелёная,
        копия базы проходит критерий 1 и красна защите слоя (новых ячеек нет)."""
    recs = list(PINNED_EDITS_VIS07.values())
    assert {r["task"] for r in recs} == {VIS07_TASK}
    assert VIS07_KEYS == ["06", "07"] and set(VIS07_KEYS) <= set(CORE_KEYS) and "09" not in VIS07_KEYS
    assert sorted({k for k, _ in PINNED_EDITS_VIS07}) == VIS07_KEYS
    assert not (set(PINNED_EDITS_VIS07) & (set(PINNED_ALL) | set(ENV_TEXT_EDITS) | set(INDENT_EDITS)
                                            | set(HEADING_EDITS) | set(PINNED_EDITS_46["cells"])
                                            | set(PINNED_EDITS_58A) | set(PINNED_EDITS_58A_NEW)
                                            | set(PINNED_EDITS_67) | set(PINNED_EDITS_67_NEW)))
    assert len(_pinned_vis07_new_cells("06")) == 5 and len(_pinned_vis07_new_cells("07")) == 3
    assert [r["cell_type"] for r in _pinned_vis07_new_cells("06").values()] == \
        ["markdown", "code", "markdown", "code", "markdown"]
    assert [r["cell_type"] for r in _pinned_vis07_new_cells("07").values()] == ["markdown", "code", "markdown"]
    for key in VIS07_KEYS:
        rel = _env42b_rel(base, key)
        h_nb, b_nb = _head_nb(REPO, rel), _base_nb(base, rel)
        ids = [_cell_id(c) for c in h_nb["cells"]]
        new = _pinned_vis07_new_cells(key)
        assert all(_pinned_cell(b_nb, cid) is None for cid in new), key
        for cid, rec in new.items():
            h = _pinned_cell(h_nb, cid)
            assert ids.count(cid) == 1 and _at_anchor(ids, cid, rec["after"]), (key, cid)
            assert h["cell_type"] == rec["cell_type"] and h["metadata"] == {"id": cid}, (key, cid)
            assert (h.get("id") == cid) if key == "06" else ("id" not in h), (key, cid)
            # VIS-17: запись VIS-07 принимает sha VIS-17 для l06-design-plane
            assert hashlib.sha256(_src(h).encode("utf-8")).hexdigest() in (rec["sha256"], _vis17_cell_sha(key, cid)), \
                (key, cid)
        assert _pinned_vis07_new_cell_errors(f"{key}: lecture.ipynb", key, h_nb, new) == []
        # «## Источники» последняя и на якоре ENV-67 (л06 — сразу после gen056)
        assert ids[-1] == f"l{key}-sources"
        assert _at_anchor(ids, f"l{key}-sources", "gen056" if key == "06" else "57f7a9f9f0ed"), key
    shas = {key: _later_commit(_env42b_rel(base, key), VIS07_TASK, LATER_FROM) for key in VIS07_KEYS}
    assert all(s is not None and _is_ancestor(base, s) for s in shas.values()), shas
    assert len(set(shas.values())) == 1, shas
    assert _pinned_vis07_layer_errors(base) == [] and core_files_errors(base, REPO, keys=VIS07_KEYS) == []
    sha = shas["06"]
    sha7 = sha[:7]
    errs = _pinned_vis07_layer_errors(base, later_from=f"{sha}^")
    assert errs == [f"{key}: нет коммита задачи {VIS07_TASK!r}, меняющего ноутбук позже базы (достижимого из {sha}^)"
                    for key in VIS07_KEYS], errs
    for key in VIS07_KEYS:
        rel = _env42b_rel(base, key)
        p_nb, e_nb = _base_nb(f"{sha}^", rel), _base_nb(sha, rel)
        new = _pinned_vis07_new_cells(key)
        assert len(e_nb["cells"]) == len(p_nb["cells"]) + len(new)
        e_ids = [_cell_id(c) for c in e_nb["cells"]]
        md_id = next(cid for cid, rec in new.items() if rec["cell_type"] == "markdown")
        code_id = next(cid for cid, rec in new.items() if rec["cell_type"] == "code")
        other = next(cid for c in p_nb["cells"] if (cid := _cell_id(c)) and cid not in new
                     and c["cell_type"] == "markdown" and _src(c).strip())

        def run(fn):
            late = json.loads(json.dumps(e_nb))
            fn(_by_cid(late), late)
            return _pinned_vis07_layer_errors(base, late_nb=late, keys=[key])

        cases = (
            (lambda by, nb: _env42b_touch(by[code_id]),
             f"запись {code_id}: зарегистрированный sha256 не совпадает с source в коммите задачи {sha7}"),
            (lambda by, nb: by[md_id].__setitem__("metadata", {"id": md_id, "tags": []}),
             f"запись {md_id}: metadata новой ячейки не совпадает с зарегистрированным {VIS07_TASK}"),
            (lambda by, nb: by[code_id].__setitem__("execution_count", 7),
             f"запись {code_id}: execution_count новой ячейки не совпадает с зарегистрированным {VIS07_TASK}"),
            (lambda by, nb: by[md_id].__setitem__("outputs", []),
             f"запись {md_id}: outputs новой ячейки не совпадает с зарегистрированным {VIS07_TASK}"),
            (lambda by, nb: nb["cells"].insert(e_ids.index(new[code_id]["after"]),
                                               nb["cells"].pop(e_ids.index(code_id))),
             f"запись {code_id}: новая ячейка в коммите задачи стоит не после {new[code_id]['after']}"),
            (lambda by, nb: _with_lines(by[other], "\nновое слово\n"),
             f"({other}): коммит задачи меняет её вне записи"),
            (lambda by, nb: nb["cells"].pop(), "состав или порядок ячеек"),
            (lambda by, nb: nb["cells"].append({"cell_type": "markdown", "metadata": {"id": "vis07-extra"},
                                                "source": ["x"]}), "состав или порядок ячеек"),
            (lambda by, nb: nb["metadata"].__setitem__("vis07", True), f"{key}: ключ ноутбука изменён"),
        )
        for fn, want in cases:
            errs = run(fn)
            assert any(want in e for e in errs), (key, want, errs)
    # копии HEAD/базы для критерия 1 (детекторы ниже)
    for key in VIS07_KEYS:
        assert core_files_errors(base, vis07_pristine[("HEAD", key)], keys=[key]) == []
        assert core_files_errors(base, vis07_pristine[(base, key)], keys=[key]) == []
    assert _pinned_vis07_layer_errors(base, head=vis07_pristine[("HEAD", "06")], keys=["06"]) == []
    assert _pinned_vis07_layer_errors(base, head=vis07_pristine[("HEAD", "07")], keys=["07"]) == []


def test_neg_vis07_pinned_detectors(base, vis07_pristine, tmp_path):
    """VIS-07, детекторы критерия 1 на копиях л06/л07 (HEAD и база): правка существующей ячейки, source/metadata/
    сдвиг новой ячейки — красные критерием 1; удалённая новая ячейка критерием 1 не видна (проекция) — красная защите
    записи; копия базы проходит критерий 1, как прежде, и красна защите слоя («новой ячейки нет на дереве»)."""
    for key in VIS07_KEYS:
        rel = _env42b_rel(base, key)
        h_nb, b_nb = _head_nb(REPO, rel), _base_nb(base, rel)
        new = _pinned_vis07_new_cells(key)
        md_id = next(cid for cid, rec in new.items() if rec["cell_type"] == "markdown")
        code_id = next(cid for cid, rec in new.items() if rec["cell_type"] == "code")
        ids = [_cell_id(c) for c in h_nb["cells"]]
        other = next(cid for c in b_nb["cells"] if (cid := _cell_id(c)) and cid not in new
                     and c["cell_type"] == "markdown" and _src(c).strip())

        def mut(fn, rev="HEAD"):
            return _mutated(base, vis07_pristine, tmp_path, rev, key, fn)

        def core(root):
            return core_files_errors(base, root, keys=[key])

        assert core(mut(lambda nb: None)) == [] and core(mut(lambda nb: None, rev=base)) == []
        errs = core(mut(lambda nb: _with_lines(_pinned_cell(nb, other), "\nновое слово\n")))
        if key == '07':
            # VIS-26, пакет 7: 07 — ядро ADR_CORE (строгая формулировка для markdown ядра)
            assert len(errs) == 1 and "source изменён (ядро ADR_CORE, без допусков)" in errs[0], (key, errs)
        else:
            assert len(errs) == 1 and "source изменён вне чисел" in errs[0], (key, errs)
        errs = core(mut(lambda nb: _env42b_touch(_pinned_cell(nb, md_id))))
        assert len(errs) == 1 and f"запись {md_id}: source не совпадает с зарегистрированным {VIS07_TASK} (sha256)" in errs[0], \
            (key, errs)
        errs = core(mut(lambda nb: _pinned_cell(nb, md_id).__setitem__("metadata", {"id": md_id, "tags": []})))
        assert len(errs) == 1 and f"запись {md_id}: metadata не совпадает с зарегистрированным {VIS07_TASK}" in errs[0], \
            (key, errs)
        errs = core(mut(lambda nb: nb["cells"].insert(ids.index(new[code_id]["after"]),
                                                     nb["cells"].pop(ids.index(code_id)))))
        assert any(f"запись {code_id}: новая ячейка встречается 1 раз(а) или стоит не после" in e
                   for e in errs), (key, errs)
        last_id = list(new)[-1]
        # VIS-26, пакет 6: vis26-06-conclusion якорится на l06-roi-result — после удаления последней VIS-07-ячейки
        # критерий 1 видит нарушение якоря VIS-26 (а не пустоту); 07 — без изменений (пусто)
        errs_last = core(mut(lambda nb: nb["cells"].pop(ids.index(last_id))))
        if key == '06':
            assert errs_last == ['06: lecture.ipynb: запись vis26-06-conclusion: новая ячейка стоит не после l06-roi-result'], errs_last
        elif key == '07':
            # VIS-26, пакет 7: vis26-07-dont якорится на l07-s-cloud-result — после удаления последней VIS-07-ячейки
            # критерий 1 видит нарушение якоря VIS-26 (l07-s-cloud-result отсутствует)
            assert errs_last == ['07: lecture.ipynb: запись vis26-07-dont: новая ячейка стоит не после l07-s-cloud-result'], errs_last
        else:
            assert errs_last == [], errs_last   # проекция: пропажу видит защита слоя
        root = mut(lambda nb: nb["cells"].pop(ids.index(last_id)))
        assert _pinned_vis07_layer_errors(base, head=root, keys=[key]) == \
            [f"запись {last_id}: новой ячейки нет на дереве"], key
        root = mut(lambda nb: _env42b_touch(_pinned_cell(nb, md_id)))
        assert _pinned_vis07_layer_errors(base, head=root, keys=[key]) == \
            [f"запись {md_id}: source на дереве не совпадает с зарегистрированным {VIS07_TASK} (sha256)"], key
        errs = _pinned_vis07_layer_errors(base, head=vis07_pristine[(base, key)], keys=[key])
        assert errs == [f"запись {cid}: новой ячейки нет на дереве" for cid in new], (key, errs)


# ---------------------------------------------------------------- слой ENV-37b (П6: единая схема данных)

@pytest.fixture(scope="module")
def env37b_pristine(tmp_path_factory, base):
    """{ревизия: копия папки П6} — источник мутаций слоя ENV-37b (HEAD — единая схема, база — старые имена)."""
    return {rev: _lec_copy(tmp_path_factory.mktemp(f"p6-env37b-{rev[:7]}"), base, rev, "П6")
            for rev in ("HEAD", base)}


def _env37b_copy(env37b_pristine, tmp_path, rev: str = "HEAD") -> Path:
    """Свежий каталог с папкой П6 ревизии rev (мутации — в копии, репозиторий не трогается)."""
    root = Path(tempfile.mkdtemp(dir=tmp_path, prefix=f"env37b-{rev[:7]}-"))
    shutil.copytree(env37b_pristine[rev], root, dirs_exist_ok=True)
    return root


def _env37b_mutate(base, env37b_pristine, tmp_path, fn, rev: str = "HEAD") -> Path:
    """Свежий каталог с копией папки П6 (ревизия rev) и мутацией fn(папка занятия)."""
    root = _env37b_copy(env37b_pristine, tmp_path, rev)
    fn(root / _folder(base, "П6"))
    return root


def _env37b_flip_csv(folder: Path) -> None:
    """Подмена одного байта в `users.csv` (содержимое то же по структуре, sha256 другой)."""
    p = folder / "data" / "users.csv"
    data = bytearray(p.read_bytes())
    data[len(data) // 2] ^= 0x01
    p.write_bytes(bytes(data))


def _env37b_drop_manifest(folder: Path) -> None:
    """Удалить `data/manifest.json` (на базе его нет — критерий 1 удаление не видит)."""
    (folder / "data" / "manifest.json").unlink()


def _env37b_change_cell(folder: Path) -> None:
    """Изменить текст записанной markdown-ячейки: старое имя колонки вместо нового (cell-001)."""
    p = folder / "practice.ipynb"
    nb = _load(p)
    cell = _by_cid(nb)["cell-001"]
    cell["source"] = _src(cell).replace("revenue_rub", "amount_rub")
    _save(p, nb)


def _env37b_extra_file(folder: Path) -> None:
    """Положить в `data/` незарегистрированный файл."""
    shutil.copyfile(folder / "data" / "plan.csv", folder / "data" / "extra.csv")


def _env37b_change_plan(folder: Path) -> None:
    """Изменить незаписанный файл данных `plan.csv`."""
    p = folder / "data" / "plan.csv"
    p.write_bytes(p.read_bytes() + b"\n")


def _env37b_change_other_cell(folder: Path) -> None:
    """Строка кода в незаписанной code-ячейке (cell-005) — правка вне записи."""
    p = folder / "practice.ipynb"
    nb = _load(p)
    _with_lines(_by_cid(nb)["cell-005"], "x = 1")
    _save(p, nb)


def test_env37b_pinned_layer_guards(base, env37b_pristine, tmp_path):
    """ENV-37b, защита записи PINNED_EDITS_37B на настоящем дереве (критерий 1 с записью — core_files_errors по П6):
    (0) запись называет одну задачу ENV-37b и её коммит 3545771, занятие П6 (вне ядра ADR 0036), ячеек 6 и файлов 5,
        записи соседних слоёв не пересекаются, строка решения лежит в ADR 0042 слово в слово;
    (1) коммит новее базы и меняет в папке занятия ноутбук и ровно пять файлов записи;
    (2) запись зарегистрировала ровно состояние коммита (sha256 source и содержимого);
    (3) запись живая: на дереве ячейки и файлы совпадают с записью и отличаются от базы, незарегистрированных
        новых файлов нет; критерий 1 по П6 зелёный;
    (4) детекторы защиты в памяти: коммит зарегистрировал не своё состояние ячейки и файла, коммита нет — красные;
        мёртвая запись на дереве (ячейка возвращена к базе, файл удалён) — красные."""
    cells, files = PINNED_EDITS_37B["П6"]["cells"], PINNED_EDITS_37B["П6"]["files"]
    assert set(PINNED_EDITS_37B) == {"П6"} and "П6" not in ADR_CORE
    assert {r["task"] for r in [*cells.values(), *files.values()]} == {ENV37B_TASK, ENV37B_FIX_TASK}
    assert {r["commit"] for r in [*cells.values(), *files.values()]} == {ENV37B_COMMIT, ENV37B_FIX_COMMIT}
    assert {r["commit"] for r in cells.values()} == {ENV37B_COMMIT}                      # ноутбук меняет только 37b
    assert files["data/manifest.json"]["commit"] == ENV37B_FIX_COMMIT                   # цепочка: дыра §A закрыта фиксом
    assert files["data/generate_data.py"]["commit"] == ENV37B_FIX_COMMIT
    assert len(cells) == 6 and len(files) == 5
    assert sorted(cells) == ["cell-001", "cell-003", "cell-012", "cell-032", "cell-053", "cell-054"]
    assert sorted(files) == ["data/generate_data.py", "data/manifest.json", "data/second_run.csv",
                             "data/truth.csv", "data/users.csv"]
    assert not set(cells) & (set(ENV_TEXT_EDITS) | set(INDENT_EDITS) | set(HEADING_EDITS))   # записи слоёв не пересекаются
    assert not {("П6", cid) for cid in cells} & set(PINNED_ALL)
    assert ENV37B_ADR_LINE in (REPO / ENV37B_ADR).read_text(encoding="utf-8"), \
        "допуск по слою не назван в ADR 0042 строкой решения"
    assert _pinned37b_layer_errors(base) == []                                    # (1)–(3) коммит, точность, живость
    assert core_files_errors(base, REPO, keys=["П6"]) == []                       # критерий 1 по П6 с записью
    folder = _folder(base, "П6")
    h_nb, b_nb = _head_nb(REPO, f"{folder}/practice.ipynb"), _base_nb(base, f"{folder}/practice.ipynb")
    for cid, rec in sorted(cells.items()):
        h, b = _pinned_cell(h_nb, cid), _pinned_cell(b_nb, cid)
        assert h is not None and b is not None, cid
        assert _src(h) != _src(b) and _sha256(_src(h).encode("utf-8")) == rec["sha256"], cid
    for rel, rec in sorted(files.items()):
        data = _head_bytes(REPO, f"{folder}/{rel}")
        assert _sha256(data) == rec["sha256"], rel
    # (4) детекторы защиты записи: коммит зарегистрировал не своё состояние (подмена версии в памяти)
    head_copy = _env37b_copy(env37b_pristine, tmp_path)
    late = json.loads(json.dumps(_base_nb(ENV37B_COMMIT, f"{folder}/practice.ipynb")))
    _with_lines(_by_cid(late)["cell-003"], "x = 1")
    errs = _pinned37b_layer_errors(base, head=head_copy, late_nb=late)
    assert len(errs) == 1 and errs[0].endswith(f"зарегистрированный sha256 не совпадает с source ячейки cell-003 "
                                               f"в коммите задачи {ENV37B_COMMIT[:7]}"), errs
    errs = _pinned37b_layer_errors(base, head=head_copy, late_files={f"{folder}/data/truth.csv": b"x"})
    assert len(errs) == 1 and errs[0].endswith(f"зарегистрированный sha256 не совпадает с содержимым data/truth.csv "
                                               f"в коммите задачи {ENV37B_COMMIT[:7]}"), errs
    errs = _pinned37b_layer_errors(base, head=head_copy, later_from=f"{ENV37B_COMMIT}^")
    assert len(errs) == 2 and all(e.endswith("записи не новее базы или недостижим из "
                                             f"{ENV37B_COMMIT}^") for e in errs), errs
    errs = _pinned37b_layer_errors(base, head=head_copy, later_from=ENV37B_COMMIT)
    assert errs == [f"П6: коммит {ENV37B_FIX_COMMIT[:7]} записи не новее базы или недостижим из {ENV37B_COMMIT}"], errs
    # (4) мёртвая запись на дереве: ячейка возвращена к базе, записанный файл удалён
    def revert(folder_path):
        p = folder_path / "practice.ipynb"
        nb = _load(p)
        _by_cid(nb)["cell-001"]["source"] = _by_cid(_base_nb(base, f"{folder}/practice.ipynb"))["cell-001"]["source"]
        _save(p, nb)

    root = _env37b_copy(env37b_pristine, tmp_path)
    revert(root / folder)
    assert _pinned37b_layer_errors(base, head=root) == [
        f"П6: запись cell-001 ({ENV37B_TASK}) мертва: ячейка на дереве не отличается от базы"]
    root = _env37b_copy(env37b_pristine, tmp_path)
    (root / folder / "data" / "manifest.json").unlink()
    assert _pinned37b_layer_errors(base, head=root) == [
        f"П6: запись data/manifest.json ({ENV37B_FIX_TASK}) мертва: файла на дереве нет"]


def test_neg_env37b_pinned_detectors(base, env37b_pristine, tmp_path):
    """ENV-37b, детекторы на копиях папки П6 (HEAD и база) — каждое нарушение обязано краснеть:
    подмена байта в `users.csv`, изменённый текст записанной markdown-ячейки и незарегистрированный файл в `data/` —
    красные и критерием 1 (правило sha256 записи / «новый файл»), и защитой слоя; удалённый `manifest.json` критерий 1
    не видит (на базе его нет) — его ловит защита слоя («запись мертва»); изменение незаписанного `plan.csv` и строка
    кода в незаписанной ячейке — красные по прежним правилам критерия 1; нетронутая копия HEAD зелёная, нетронутая
    копия базы проходит критерий 1, как прежде, и красна защите слоя как мёртвая запись."""
    folder = _folder(base, "П6")
    cells, files = PINNED_EDITS_37B["П6"]["cells"], PINNED_EDITS_37B["П6"]["files"]

    def core(root):
        return core_files_errors(base, root, keys=["П6"])

    # нетронутые копии: HEAD зелёный, база проходит критерий 1, как прежде
    assert core(_env37b_copy(env37b_pristine, tmp_path)) == []
    assert _pinned37b_layer_errors(base, head=_env37b_copy(env37b_pristine, tmp_path)) == []
    base_copy = _env37b_copy(env37b_pristine, tmp_path, rev=base)
    assert core(base_copy) == []
    errs = _pinned37b_layer_errors(base, head=base_copy)
    assert len(errs) == len(cells) + len(files) and all("мертва" in e for e in errs), errs
    # (1) подмена байта в users.csv: и критерий 1, и запись
    errs = core(_env37b_mutate(base, env37b_pristine, tmp_path, _env37b_flip_csv))
    assert errs == [f"П6: файл изменён: {folder}/data/users.csv — не совпадает с зарегистрированным "
                    f"{ENV37B_TASK} (sha256)"], errs
    root = _env37b_copy(env37b_pristine, tmp_path)
    _env37b_flip_csv(root / folder)
    assert _pinned37b_layer_errors(base, head=root) == [
        f"П6: запись data/users.csv ({ENV37B_TASK}): sha256 на дереве не совпадает с зарегистрированным"]
    # (2) удалённый manifest.json: критерий 1 о нём не знает (на базе файла нет), запись — красная
    assert core(_env37b_mutate(base, env37b_pristine, tmp_path, _env37b_drop_manifest)) == []
    root = _env37b_copy(env37b_pristine, tmp_path)
    _env37b_drop_manifest(root / folder)
    assert _pinned37b_layer_errors(base, head=root) == [
        f"П6: запись data/manifest.json ({ENV37B_FIX_TASK}) мертва: файла на дереве нет"]
    # (3) изменённый текст записанной markdown-ячейки cell-001
    errs = core(_env37b_mutate(base, env37b_pristine, tmp_path, _env37b_change_cell))
    assert errs == [f"П6: practice.ipynb: ячейка 1 (cell-001): source не совпадает с зарегистрированным "
                    f"{ENV37B_TASK} (sha256)"], errs
    root = _env37b_copy(env37b_pristine, tmp_path)
    _env37b_change_cell(root / folder)
    assert _pinned37b_layer_errors(base, head=root) == [
        f"П6: запись cell-001 ({ENV37B_TASK}): source на дереве не совпадает с зарегистрированным (sha256)"]
    # (4) незарегистрированный файл в data/
    errs = core(_env37b_mutate(base, env37b_pristine, tmp_path, _env37b_extra_file))
    assert errs == [f"П6: новый файл: {folder}/data/extra.csv"], errs
    root = _env37b_copy(env37b_pristine, tmp_path)
    _env37b_extra_file(root / folder)
    assert _pinned37b_layer_errors(base, head=root) == [f"П6: незарегистрированный {folder}/data/extra.csv"]
    # (5) незаписанный файл данных и незаписанная code-ячейка — прежние правила критерия 1
    errs = core(_env37b_mutate(base, env37b_pristine, tmp_path, _env37b_change_plan))
    assert errs == [f"П6: файл изменён: {folder}/data/plan.csv"], errs
    errs = core(_env37b_mutate(base, env37b_pristine, tmp_path, _env37b_change_other_cell))
    assert errs == [f"П6: practice.ipynb: ячейка 5 (cell-005): source изменён (сверх строки SEED и явного сида)"], errs


# ---------------------------------------------------------------- слой ENV-37c (П2/П4/П7: единая схема данных)

@pytest.fixture(scope="module")
def env37c_pristine(tmp_path_factory, base):
    """{ревизия: корень с копиями папок П2/П4/П7} — источник мутаций слоя ENV-37c (HEAD — единая схема, база — до неё)."""
    res = {}
    for rev in ("HEAD", base):
        root = tmp_path_factory.mktemp(f"env37c-{rev[:7]}")
        for key in ENV37C_KEYS:
            _lec_copy(root, base, rev, key)
        res[rev] = root
    return res


def _env37c_copy(env37c_pristine, tmp_path, rev: str = "HEAD") -> Path:
    """Свежий каталог с папками П2/П4/П7 ревизии rev (мутации — в копии, репозиторий не трогается)."""
    root = Path(tempfile.mkdtemp(dir=tmp_path, prefix=f"env37c-{rev[:7]}-"))
    shutil.copytree(env37c_pristine[rev], root, dirs_exist_ok=True)
    return root


def _env37c_mutate(base, env37c_pristine, tmp_path, key: str, fn, rev: str = "HEAD") -> Path:
    """Свежий каталог с копией папки занятия key (ревизия rev) и мутацией fn(папка занятия)."""
    root = _env37c_copy(env37c_pristine, tmp_path, rev)
    fn(root / _folder(base, key))
    return root


def _env37c_flip_truth(folder: Path) -> None:
    """Подмена одного байта в `data/truth.csv` (на базе файла нет — «новый файл», sha256 другой)."""
    p = folder / "data" / "truth.csv"
    data = bytearray(p.read_bytes())
    data[len(data) // 2] ^= 0x01
    p.write_bytes(bytes(data))


def _env37c_drop_manifest(folder: Path) -> None:
    """Удалить `data/manifest.json` (на базе его нет — критерии его удаление не видят)."""
    (folder / "data" / "manifest.json").unlink()


def _env37c_change_cell(folder: Path) -> None:
    """Дописать строку в записанную markdown-ячейку П2 (ba835665): текст отличается и от записи, и от базы."""
    p = folder / "practice.ipynb"
    nb = _load(p)
    cell = _by_cid(nb)["ba835665"]
    cell["source"] = _src(cell).rstrip("\n") + "\n\nДополнение детектора.\n"
    _save(p, nb)


def _env37c_extra_file(folder: Path) -> None:
    """Положить в `data/` незарегистрированный файл."""
    shutil.copyfile(folder / "data" / "truth.csv", folder / "data" / "extra.csv")


def _env37c_counter(folder: Path) -> None:
    """Сдвинуть счётчик исполнения записанного перевыполнением ноутбука (П2: ячейка b04a5b02)."""
    p = folder / "practice.ipynb"
    nb = _load(p)
    _by_cid(nb)["b04a5b02"]["execution_count"] = 1
    _save(p, nb)


def _env37c_change_outputs(folder: Path) -> None:
    """Подменить текст в `outputs` незаписанной code-ячейки П4 (cell-009)."""
    p = folder / "practice.ipynb"
    nb = _load(p)
    container, k = _first_str_leaf(_by_cid(nb)["cell-009"]["outputs"])
    container[k] = container[k][:-1] + ("0" if container[k][-1] != "0" else "1")
    _save(p, nb)


def _env37c_unregistered_source(folder: Path) -> None:
    """Строка кода в незаписанной code-ячейке П4 (cell-008) — правка вне записи."""
    p = folder / "practice.ipynb"
    nb = _load(p)
    _with_lines(_by_cid(nb)["cell-008"], "x = 1\n")
    _save(p, nb)


def test_env37c_pinned_layer_guards(base, env37c_pristine, tmp_path):
    """ENV-37c, защита записи PINNED_EDITS_37C на настоящем дереве:
    (0) запись называет одну задачу ENV-37c и её коммит a0d778a; занятия ровно П2, П4, П7; П2 — ядро ADR 0036,
        П4 — ядро расчётов INV-13, П7 не входит ни в CORE_KEYS, ни в CALC_KEYS (его держит защита слоя);
        записи слоёв не пересекаются, строка решения лежит в ADR 0042 слово в слово;
    (1) коммит новее базы и меняет в папках занятий ровно ноутбуки и зарегистрированные файлы `data/`;
    (2) запись зарегистрировала ровно состояние коммита: sha256 source ячеек, sha256 файлов и счётчики исполнения
        ячеек перевыполнения (`exec`);
    (3) запись живая: на дереве ячейки и файлы совпадают с записью и отличаются от базы, правок вне записи нет;
        критерии 1 (П2), 4 и 5а/5б (П4) зелёные;
    (4) детекторы защиты в памяти (коммит зарегистрировал не своё состояние ячейки/файла/счётчика, коммита нет)
        и мёртвая запись на дереве (ячейка возвращена к базе, файл удалён) — красные."""
    cells2, files2 = PINNED_EDITS_37C["П2"]["cells"], PINNED_EDITS_37C["П2"]["files"]
    cells4, files4 = PINNED_EDITS_37C["П4"]["cells"], PINNED_EDITS_37C["П4"]["files"]
    cells7, files7 = PINNED_EDITS_37C["П7"]["cells"], PINNED_EDITS_37C["П7"]["files"]
    assert sorted(PINNED_EDITS_37C) == sorted(ENV37C_KEYS)
    every = [r for rec in PINNED_EDITS_37C.values() for r in [*rec["cells"].values(), *rec["files"].values()]]
    assert {r["task"] for r in every} == {ENV37C_TASK}
    assert {r["commit"] for r in every} == {ENV37C_COMMIT}
    assert sorted(cells2) == ["84aec01f", "88e689fc", "ba835665", "e3594ca8"]
    assert sorted(cells4) == ["cell-046", "cell-047", "cell-051", "cell-070", "cell-071", "cell-072"]
    assert sorted(cells7) == ["cell-006", "cell-007", "cell-010", "cell-012", "cell-013"]
    assert len(cells2) == 4 and len(files2) == 4 and len(cells4) == 6 and len(files4) == 4
    assert len(cells7) == 5 and len(files7) == 6
    assert sorted(PINNED_EDITS_37C["П2"]["exec"]) == ["491c830f", "516ba9a6", "b04a5b02", "b04a5b03", "b04a5b04"]
    assert len(PINNED_EDITS_37C["П4"]["exec"]) == 33
    assert "exec" not in PINNED_EDITS_37C["П7"]            # П7 ни один критерий не проверяет
    assert "П2" in CORE_KEYS and "П4" in CALC_KEYS and "П7" not in CORE_KEYS + CALC_KEYS
    assert not {("П2", cid) for cid in cells2} & set(PINNED_ALL)
    assert not {("П4", cid) for cid in cells4} & set(PINNED_ALL)
    assert not {("П2", cid) for cid in cells2} & set(ENV_TEXT_EDITS)
    assert not {("П4", cid) for cid in cells4} & set(ENV_TEXT_EDITS)
    assert ENV37C_ADR_LINE in (REPO / ENV37C_ADR).read_text(encoding="utf-8"), \
        "допуск по слою не назван в ADR 0042 строкой решения"
    # (1)–(3) коммит, точность записи, живость
    assert _pinned37c_layer_errors(base) == []
    assert core_files_errors(base, REPO, keys=["П2"]) == []
    assert calc_cells_errors(base, REPO, keys=["П4"]) == []
    assert csv_readme_errors(base, REPO) == []
    assert generator_ast_errors(base, REPO) == []
    for key in ENV37C_KEYS:
        folder = _folder(base, key)
        t_nb, b_nb = _head_nb(REPO, f"{folder}/practice.ipynb"), _base_nb(base, f"{folder}/practice.ipynb")
        for cid, rec in sorted(PINNED_EDITS_37C[key]["cells"].items()):
            t, b = _pinned_cell(t_nb, cid), _pinned_cell(b_nb, cid)
            assert t is not None and b is not None, cid
            assert _src(t) != _src(b) and _sha256(_src(t).encode("utf-8")) == rec["sha256"], cid
        for rel, rec in sorted(PINNED_EDITS_37C[key]["files"].items()):
            assert _sha256(_head_bytes(REPO, f"{folder}/{rel}")) == rec["sha256"], rel
    # (4) детекторы защиты записи: коммит зарегистрировал не своё состояние (подмена версии в памяти)
    head_copy = _env37c_copy(env37c_pristine, tmp_path)
    folder2 = _folder(base, "П2")
    nb2_rel = f"{folder2}/practice.ipynb"
    late = json.loads(json.dumps(_base_nb(ENV37C_COMMIT, nb2_rel)))
    _with_lines(_by_cid(late)["88e689fc"], "x = 1\n")
    errs = _pinned37c_layer_errors(base, head=head_copy, late_nb=late, only="П2")
    assert len(errs) == 1 and errs[0].endswith(f"зарегистрированный sha256 не совпадает с source ячейки 88e689fc "
                                               f"в коммите задачи {ENV37C_COMMIT[:7]}"), errs
    late = json.loads(json.dumps(_base_nb(ENV37C_COMMIT, nb2_rel)))
    _by_cid(late)["b04a5b02"]["execution_count"] = 1
    errs = _pinned37c_layer_errors(base, head=head_copy, late_nb=late, only="П2")
    assert errs == [f"П2: {ENV37C_TASK}: зарегистрированный счётчик ячейки b04a5b02 не совпадает "
                    f"с коммитом задачи {ENV37C_COMMIT[:7]}"], errs
    errs = _pinned37c_layer_errors(base, head=head_copy, late_files={f"{folder2}/data/truth.csv": b"x"}, only="П2")
    assert len(errs) == 1 and errs[0].endswith(f"зарегистрированный sha256 не совпадает с содержимым data/truth.csv "
                                               f"в коммите задачи {ENV37C_COMMIT[:7]}"), errs
    errs = _pinned37c_layer_errors(base, head=head_copy, later_from=f"{ENV37C_COMMIT}^")
    assert errs == [f"коммит {ENV37C_COMMIT[:7]} задачи {ENV37C_TASK} не новее базы или недостижим из "
                    f"{ENV37C_COMMIT}^"], errs
    # (4) мёртвая запись на дереве: ячейка возвращена к базе, записанный файл удалён
    def revert(folder_path):
        p = folder_path / "practice.ipynb"
        nb = _load(p)
        _by_cid(nb)["ba835665"]["source"] = _by_cid(_base_nb(base, nb2_rel))["ba835665"]["source"]
        _save(p, nb)

    root = _env37c_copy(env37c_pristine, tmp_path)
    revert(root / folder2)
    assert _pinned37c_layer_errors(base, head=root) == [
        f"П2: запись ba835665 ({ENV37C_TASK}) мертва: ячейка на дереве не отличается от базы"]
    root = _env37c_copy(env37c_pristine, tmp_path)
    (root / _folder(base, "П4") / "data" / "truth.csv").unlink()
    assert _pinned37c_layer_errors(base, head=root) == [
        f"П4: запись data/truth.csv ({ENV37C_TASK}) мертва: файла на дереве нет"]


def test_neg_env37c_pinned_detectors(base, env37c_pristine, tmp_path):
    """ENV-37c, детекторы на копиях папок П2/П4/П7 (HEAD и база) — каждое нарушение обязано краснеть:
    подмена байта в `truth.csv` П2 и изменённый текст записанной markdown-ячейки П2 — красные критерием 1 и защитой
    слоя; сдвинутый счётчик исполнения П2 — красный критерием 1 (счётчик не зарегистрированный) и защитой слоя; удалённый
    `manifest.json` П4 критерии не видят (не csv и не README) — его ловит защита слоя; подмена `outputs` и строка
    кода в незаписанных ячейках П4 — красные критерию 4, как прежде; незарегистрированный файл в `data/` П7 краснеет
    только защите слоя (П7 вне CORE_KEYS и CALC_KEYS); нетронутая копия HEAD зелёная, нетронутая копия базы проходит
    критериям, как прежде, и красна защите слоя как мёртвая запись."""
    folder = {key: _folder(base, key) for key in ENV37C_KEYS}
    n_dead = {key: len(PINNED_EDITS_37C[key]["cells"]) + len(PINNED_EDITS_37C[key]["files"]) for key in ENV37C_KEYS}

    def n_counter_drift(key):
        """Сколько счётчиков записи `exec` на базе отличались бы от зарегистрированных (ошибки «счётчик» на копии базы)."""
        by = {c.get("id"): c for c in _base_nb(base, f"{folder[key]}/practice.ipynb")["cells"]}
        return sum(by.get(cid, {}).get("execution_count") != value
                   for cid, value in PINNED_EDITS_37C[key].get("exec", {}).items())

    def core(key, root):
        return core_files_errors(base, root, keys=[key])

    # нетронутые копии: HEAD зелёный, база проходит критериям, как прежде, и красна записи как мёртвая
    head_copy = _env37c_copy(env37c_pristine, tmp_path)
    assert core("П2", head_copy) == []
    assert calc_cells_errors(base, head_copy, keys=["П4"]) == []
    assert csv_readme_errors(base, head_copy, keys=["П4"]) == []
    assert _pinned37c_layer_errors(base, head=head_copy) == []
    base_copy = _env37c_copy(env37c_pristine, tmp_path, rev=base)
    assert core("П2", base_copy) == []
    assert csv_readme_errors(base, base_copy, keys=["П4"]) == []
    errs = _pinned37c_layer_errors(base, head=base_copy)
    n_counters = sum(n_counter_drift(key) for key in ENV37C_KEYS)
    assert len(errs) == sum(n_dead.values()) + n_counters, errs
    assert sum("мертва" in e for e in errs) == sum(n_dead.values()), errs
    assert sum("счётчик" in e for e in errs) == n_counters, errs
    # (1) подмена байта в truth.csv П2: и критерий 1 («новый файл» с правилом sha256), и запись
    errs = core("П2", _env37c_mutate(base, env37c_pristine, tmp_path, "П2", _env37c_flip_truth))
    assert errs == [f"П2: новый файл: {folder['П2']}/data/truth.csv — не совпадает с зарегистрированным "
                    f"{ENV37C_TASK} (sha256)"], errs
    root = _env37c_copy(env37c_pristine, tmp_path)
    _env37c_flip_truth(root / folder["П2"])
    assert _pinned37c_layer_errors(base, head=root) == [
        f"П2: запись data/truth.csv ({ENV37C_TASK}): sha256 на дереве не совпадает с зарегистрированным"]
    # (2) удалённый manifest.json П4: критерии его не видят (не csv/README и не ноутбук), запись — красная
    root = _env37c_copy(env37c_pristine, tmp_path)
    _env37c_drop_manifest(root / folder["П4"])
    assert csv_readme_errors(base, root, keys=["П4"]) == [] and calc_cells_errors(base, root, keys=["П4"]) == []
    assert _pinned37c_layer_errors(base, head=root) == [
        f"П4: запись data/manifest.json ({ENV37C_TASK}) мертва: файла на дереве нет"]
    # (3) изменённый текст записанной markdown-ячейки П2
    errs = core("П2", _env37c_mutate(base, env37c_pristine, tmp_path, "П2", _env37c_change_cell))
    assert errs == [f"П2: practice.ipynb: ячейка 20 (ba835665): source не совпадает с зарегистрированным "
                    f"{ENV37C_TASK} (sha256)"], errs
    root = _env37c_copy(env37c_pristine, tmp_path)
    _env37c_change_cell(root / folder["П2"])
    assert _pinned37c_layer_errors(base, head=root) == [
        f"П2: запись ba835665 ({ENV37C_TASK}): source на дереве не совпадает с зарегистрированным (sha256)"]
    # (4) сдвинутый счётчик исполнения П2: не зарегистрированный — красные и критерий 1, и запись
    errs = core("П2", _env37c_mutate(base, env37c_pristine, tmp_path, "П2", _env37c_counter))
    assert errs == [f"П2: practice.ipynb: ячейка 42 (b04a5b02): execution_count изменён"], errs
    root = _env37c_copy(env37c_pristine, tmp_path)
    _env37c_counter(root / folder["П2"])
    assert _pinned37c_layer_errors(base, head=root) == [
        f"П2: зарегистрированный счётчик ячейки b04a5b02 на дереве не совпадает ({ENV37C_TASK})"]
    # (5) незаписанные ячейки П4 — прежние правила критерия 4
    errs = calc_cells_errors(base, _env37c_mutate(base, env37c_pristine, tmp_path, "П4", _env37c_change_outputs),
                             keys=["П4"])
    assert errs == [f"П4: ячейка cell-009: outputs изменены"], errs
    errs = calc_cells_errors(base, _env37c_mutate(base, env37c_pristine, tmp_path, "П4", _env37c_unregistered_source),
                             keys=["П4"])
    assert errs == [f"П4: ячейка cell-008: source изменён"], errs
    # (6) незарегистрированный файл в data/ П7: П7 вне CORE_KEYS и CALC_KEYS, краснеет только защита слоя
    assert "П7" not in CORE_KEYS + CALC_KEYS
    root = _env37c_copy(env37c_pristine, tmp_path)
    _env37c_extra_file(root / folder["П7"])
    assert _pinned37c_layer_errors(base, head=root) == [f"П7: незарегистрированный {folder['П7']}/data/extra.csv"]


# ---------------------------------------------------------------- слой ENV-37d (П1: синтетика генератора и числа из выводов)

@pytest.fixture(scope="module")
def env37d_pristine(tmp_path_factory, base):
    """{ревизия: корень с копией папки П1} — источник мутаций слоя ENV-37d (HEAD — синтетика генератора, база — до неё)."""
    res = {}
    for rev in ("HEAD", base):
        root = tmp_path_factory.mktemp(f"env37d-{rev[:7]}")
        _lec_copy(root, base, rev, "П1")
        res[rev] = root
    return res


def _env37d_copy(env37d_pristine, tmp_path, rev: str = "HEAD") -> Path:
    """Свежий каталог с папкой П1 ревизии rev (мутации — в копии, репозиторий не трогается)."""
    root = Path(tempfile.mkdtemp(dir=tmp_path, prefix=f"env37d-{rev[:7]}-"))
    shutil.copytree(env37d_pristine[rev], root, dirs_exist_ok=True)
    return root


def _env37d_mutate(base, env37d_pristine, tmp_path, fn, rev: str = "HEAD") -> Path:
    """Свежий каталог с копией папки П1 (ревизия rev) и мутацией fn(папка занятия)."""
    root = _env37d_copy(env37d_pristine, tmp_path, rev)
    fn(root / _folder(base, "П1"))
    return root


def _env37d_edit_nb(folder: Path, fn) -> None:
    """Мутация fn(nb) в practice.ipynb копии папки занятия."""
    p = folder / "practice.ipynb"
    nb = _load(p)
    fn(nb)
    _save(p, nb)


def _env37d_flip_events(folder: Path) -> None:
    """Подмена одного байта в `data/events.csv` (на базе файла нет — «новый файл», sha256 другой)."""
    p = folder / "data" / "events.csv"
    data = bytearray(p.read_bytes())
    data[len(data) // 2] ^= 0x01
    p.write_bytes(bytes(data))


def _env37d_drop_manifest(folder: Path) -> None:
    """Удалить `data/manifest.json` (на базе его нет — критерий 1 удаление не видит)."""
    (folder / "data" / "manifest.json").unlink()


def _env37d_change_cell(folder: Path) -> None:
    """Дописать строку в записанную markdown-ячейку 56ae67ad: текст отличается и от записи, и от базы."""
    _env37d_edit_nb(folder, lambda nb: _by_cid(nb)["56ae67ad"].update(
        source=_src(_by_cid(nb)["56ae67ad"]).rstrip("\n") + "\n\nДополнение детектора.\n"))


def _env37d_extra_file(folder: Path) -> None:
    """Положить в `data/` незарегистрированный файл."""
    shutil.copyfile(folder / "data" / "truth.csv", folder / "data" / "extra.csv")


def _env37d_readme(folder: Path) -> None:
    """Дописать строку в README.md занятия (файл записи)."""
    with open(folder / "README.md", "a", encoding="utf-8") as f:
        f.write("\nПравка вне записи.\n")


def _env37d_new_cell_source(folder: Path) -> None:
    """Строка кода в записанной новой check-ячейке b7c1e2d4."""
    _env37d_edit_nb(folder, lambda nb: _with_lines(_by_cid(nb)["b7c1e2d4"], "x = 1\n"))


def _env37d_new_cell_meta(folder: Path) -> None:
    """Посторонний ключ в `metadata` новой check-ячейки (в коммите задачи — `{}`)."""
    _env37d_edit_nb(folder, lambda nb: _by_cid(nb)["b7c1e2d4"].update(metadata={"tags": ["solution"]}))


def _env37d_new_cell_counter(folder: Path) -> None:
    """Счётчик исполнения новой check-ячейки не тот, что в записи `exec` (23)."""
    _env37d_edit_nb(folder, lambda nb: _by_cid(nb)["b7c1e2d4"].update(execution_count=99))


def _env37d_new_cell_moved(folder: Path) -> None:
    """Новая check-ячейка переставлена в начало ноутбука (не после якоря 307534c2)."""

    def fn(nb):
        nb["cells"].insert(0, nb["cells"].pop([_cell_id(c) for c in nb["cells"]].index("b7c1e2d4")))

    _env37d_edit_nb(folder, fn)


def _env37d_new_cell_removed(folder: Path) -> None:
    """Новая check-ячейка удалена (ноутбук — база плюс записанные правки текста)."""

    def fn(nb):
        del nb["cells"][[_cell_id(c) for c in nb["cells"]].index("b7c1e2d4")]

    _env37d_edit_nb(folder, fn)


def _env37d_solution_tag(folder: Path) -> None:
    """Снять тег `solution` с незаписанной solution-ячейки 4c428b08 — `metadata` сверх снятых штампов исполнения."""
    _env37d_edit_nb(folder, lambda nb: _by_cid(nb)["4c428b08"]["metadata"].update(tags=[]))


def _env37d_meta_key(folder: Path) -> None:
    """Посторонний ключ в `metadata` незаписанной code-ячейки 89272486."""
    _env37d_edit_nb(folder, lambda nb: _by_cid(nb)["89272486"]["metadata"].update(x=1))


def _env37d_counter(folder: Path) -> None:
    """Сдвинуть счётчик исполнения незаписанной code-ячейки 89272486 (в записи — 4)."""
    _env37d_edit_nb(folder, lambda nb: _by_cid(nb)["89272486"].update(execution_count=5))


def _env37d_unregistered_source(folder: Path) -> None:
    """Строка кода в незаписанной code-ячейке d79c15eb — правка вне записи."""
    _env37d_edit_nb(folder, lambda nb: _with_lines(_by_cid(nb)["d79c15eb"], "x = 1\n"))


def _env37d_unregistered_cell(folder: Path) -> None:
    """Лишняя markdown-ячейка без записи — в конец ноутбука."""
    _env37d_edit_nb(folder, lambda nb: nb["cells"].append(
        {"cell_type": "markdown", "id": "neg-37d", "metadata": {}, "source": ["Лишняя ячейка."]}))


def test_env37d_pinned_layer_guards(base, env37d_pristine, tmp_path):
    """ENV-37d, защита записи PINNED_EDITS_37D на настоящем дереве (здесь — П1; П3 — test_env37d_p3_layer_guards):
    (0) запись называет одну задачу ENV-37d, у каждого занятия свой коммит правок (`ENV37D_COMMITS`: П1 — b382cd3,
        П3 — 2429754); занятие П1 — ядро ADR 0036 (`CORE_KEYS`, `COUNT_KEYS`, `ADR_CORE`): оно и до слоя было под
        критериями 1–3, слой не ставит его под правило, а регистрирует ровно состояния содержимого; записи слоёв не
        пересекаются; строка решения лежит в ADR 0042 слово в слово;
    (1) коммит новее базы и меняет в папке П1 ровно ноутбук и пять файлов записи;
    (2) запись зарегистрировала ровно состояние коммита: sha256 `source` 11 ячеек, sha256 5 файлов, счётчики `exec`;
        новая check-ячейка на базе и у родителя отсутствует, в коммите — одна, после якоря; штампы исполнения Colab
        есть на базе у всех 23 code-ячеек, на дереве — ни у одного, прочие ключи `metadata` равны базе;
    (3) запись живая: на дереве ячейки и файлы совпадают с записью и отличаются от базы (README.md — в состоянии
        следующего звена цепочки, ENV-56a: `test_env56a_pinned_layer_guards`); критерии 1–3 по П1 зелёные;
    (4) детекторы защиты в памяти (коммит зарегистрировал не своё состояние ячейки/файла/счётчика, новая ячейка не там,
        правка source, `metadata` и счётчика вне записи, лишняя ячейка, коммита нет) и мёртвая запись на дереве
        (ячейка возвращена к базе, файл удалён, новая ячейка удалена) — красные;
    (5) допуск штампов исполнения — только занятие записи: в П2 снятый штамп красный, как прежде."""
    rec = PINNED_EDITS_37D["П1"]
    cells, files, execs = rec["cells"], rec["files"], rec["exec"]
    sha7 = ENV37D_COMMIT[:7]
    assert sorted(PINNED_EDITS_37D) == ["П1", "П3"] and ENV37D_COMMITS["П1"] == ENV37D_COMMIT
    every = [r for r in [*cells.values(), *files.values()]]
    assert {r["task"] for r in every} == {ENV37D_TASK}
    assert {r["commit"] for r in every} == {ENV37D_COMMIT}
    assert sorted(cells) == ["13474c68", "1d8542b1", "48d3e450", "56ae67ad", "93ed60a5", "9ad9b791",
                             "a415c4e4", "b7c1e2d4", "c2a5946a", "ce6c2ef1", "f6c1c69c"]
    assert sorted(files) == ["README.md", "data/events.csv", "data/generate_data.py", "data/manifest.json",
                             "data/truth.csv"]
    assert sorted(_pinned37d_new_cells("П1")) == ["b7c1e2d4"] and cells["b7c1e2d4"]["after"] == "307534c2"
    assert sorted(execs) == ["1933f548", "307534c2", "6138f219", "622c710a", "83421133", "89272486", "9c74afc7",
                             "a21ae15c", "b7c1e2d4", "d79cb20d", "e3e29303"]
    assert set(execs) <= set(cells) | {_cell_id(c) for c in _base_nb(base, f"{_folder(base, 'П1')}/practice.ipynb")["cells"]
                                       if c["cell_type"] == "code"}
    assert "П1" in CORE_KEYS and "П1" in COUNT_KEYS and "П1" in ADR_CORE
    assert not {("П1", cid) for cid in cells} & set(PINNED_ALL)
    assert not {("П1", cid) for cid in cells} & set(ENV_TEXT_EDITS)
    assert not {("П1", cid) for cid in cells} & (set(INDENT_EDITS) | set(HEADING_EDITS))
    assert ENV37D_ADR_LINE in (REPO / ENV37D_ADR).read_text(encoding="utf-8"), \
        "допуск по слою не назван в ADR 0042 строкой решения"
    # (1)–(3) коммит, точность записи, живость
    assert _pinned37d_layer_errors(base) == []
    assert core_files_errors(base, REPO, keys=["П1"]) == []
    assert core_files_errors(base, REPO, keys=["П2"]) == []          # прочие занятия слоя не касаются
    assert counts_errors(base, REPO, keys=["П1"]) == []
    assert stopword_errors(base, REPO, keys=["П1"]) == []
    folder = _folder(base, "П1")
    nb_rel = f"{folder}/practice.ipynb"
    t_nb, b_nb = _head_nb(REPO, nb_rel), _base_nb(base, nb_rel)
    b_ids, t_ids = ([_cell_id(c) for c in nb["cells"]] for nb in (b_nb, t_nb))
    assert len(b_nb["cells"]) == 51 and len(t_nb["cells"]) == 52
    for cid, r in sorted(cells.items()):
        t = _pinned_cell(t_nb, cid)
        assert t is not None and _sha256(_src(t).encode("utf-8")) == r["sha256"], cid
        if cid in b_ids:
            assert cid not in _pinned37d_new_cells("П1"), cid
            assert _src(t) != _src(_pinned_cell(b_nb, cid)), cid
        else:
            assert _at_anchor(t_ids, cid, r["after"]) and t["cell_type"] == "code", cid
    for rel, r in sorted(files.items()):
        data = _head_bytes(REPO, f"{folder}/{rel}")
        # README.md на дереве — в состоянии следующего звена цепочки (ENV-56a, затем ENV-60); живость новейшего звена
        # держат test_env56a_pinned_layer_guards и test_env60_pinned_layer_guards
        assert _sha256(data) == r["sha256"] or _pinned56a_lesson_file_ok("П1", rel, data) \
            or _pinned60_lesson_file_ok("П1", rel, data), rel
    for cid, value in sorted(execs.items()):
        assert _pinned_cell(t_nb, cid)["execution_count"] == value, cid
    code = [(b, _pinned_cell(t_nb, _cell_id(b))) for b in b_nb["cells"] if b["cell_type"] == "code"]
    assert len(code) == 23
    assert all(isinstance(b["metadata"].get("execution"), dict) and "execution" not in t["metadata"]
               and _colab_exec_dropped(b["metadata"], t["metadata"]) for b, t in code)
    # (4) детекторы защиты записи: коммит зарегистрировал не своё состояние (подмена версии в памяти)
    head_copy = _env37d_copy(env37d_pristine, tmp_path)

    def late_nb():
        return json.loads(json.dumps(_base_nb(ENV37D_COMMIT, nb_rel)))

    late = late_nb()
    _with_lines(_by_cid(late)["f6c1c69c"], "x = 1\n")
    errs = _pinned37d_layer_errors(base, head=head_copy, late_nb=late, only="П1")
    assert len(errs) == 1 and errs[0].endswith(f"зарегистрированный sha256 не совпадает с source ячейки f6c1c69c "
                                               f"в коммите задачи {sha7}"), errs
    late = late_nb()
    _by_cid(late)["b7c1e2d4"]["execution_count"] = 1
    errs = _pinned37d_layer_errors(base, head=head_copy, late_nb=late, only="П1")
    assert errs == [f"П1: {ENV37D_TASK}: зарегистрированный счётчик ячейки b7c1e2d4 не совпадает "
                    f"с коммитом задачи {sha7}"], errs
    errs = _pinned37d_layer_errors(base, head=head_copy, late_files={f"{folder}/data/truth.csv": b"x"}, only="П1")
    assert len(errs) == 1 and errs[0].endswith(f"зарегистрированный sha256 не совпадает с содержимым "
                                               f"data/truth.csv в коммите задачи {sha7}"), errs
    errs = _pinned37d_layer_errors(base, head=head_copy, later_from=f"{ENV37D_COMMIT}^", only="П1")
    assert errs == [f"коммит {sha7} задачи {ENV37D_TASK} не новее базы или недостижим из {ENV37D_COMMIT}^"], errs
    late = late_nb()
    late["cells"].insert(0, late["cells"].pop(47))
    errs = _pinned37d_layer_errors(base, head=head_copy, late_nb=late, only="П1")
    assert errs == [f"П1: {ENV37D_TASK}: коммит {sha7} вставляет новую ячейку b7c1e2d4 не после 307534c2"], errs
    late = late_nb()
    _with_lines(_by_cid(late)["d79c15eb"], "x = 1\n")
    errs = _pinned37d_layer_errors(base, head=head_copy, late_nb=late, only="П1")
    assert errs == [f"П1: {ENV37D_TASK}: коммит {sha7} меняет source незаписанной ячейки 2 (d79c15eb)"], errs
    late = late_nb()
    _by_cid(late)["4c428b08"]["metadata"] = {}
    errs = _pinned37d_layer_errors(base, head=head_copy, late_nb=late, only="П1")
    assert errs == [f"П1: {ENV37D_TASK}: коммит {sha7} меняет ячейку 13 (4c428b08) сверх source, outputs, счётчика "
                    f"и штампов исполнения: metadata"], errs
    late = late_nb()
    _by_cid(late)["89272486"]["execution_count"] = 5
    errs = _pinned37d_layer_errors(base, head=head_copy, late_nb=late, only="П1")
    assert errs == [f"П1: {ENV37D_TASK}: коммит {sha7} меняет счётчик ячейки 89272486 вне записи exec",
                    f"П1: {ENV37D_TASK}: зарегистрированный счётчик ячейки 89272486 не совпадает "
                    f"с коммитом задачи {sha7}"], errs
    late = late_nb()
    late["cells"].append({"cell_type": "markdown", "id": "late-extra", "metadata": {}, "source": ["x"]})
    errs = _pinned37d_layer_errors(base, head=head_copy, late_nb=late, only="П1")
    assert errs == [f"П1: {ENV37D_TASK}: коммит {sha7} меняет число базовых ячеек: 51 -> 52"], errs
    # (4) мёртвая запись на дереве: ячейка возвращена к базе, записанный файл удалён, новая ячейка удалена
    root = _env37d_copy(env37d_pristine, tmp_path)
    _env37d_edit_nb(root / folder, lambda nb: _by_cid(nb)["56ae67ad"].update(
        source=_by_cid(_base_nb(base, nb_rel))["56ae67ad"]["source"]))
    assert _pinned37d_layer_errors(base, head=root, only="П1") == [
        f"П1: запись 56ae67ad ({ENV37D_TASK}) мертва: ячейка на дереве не отличается от базы"]
    root = _env37d_copy(env37d_pristine, tmp_path)
    _env37d_drop_manifest(root / folder)
    assert _pinned37d_layer_errors(base, head=root, only="П1") == [
        f"П1: запись data/manifest.json ({ENV37D_TASK}) мертва: файла на дереве нет"]
    root = _env37d_copy(env37d_pristine, tmp_path)
    _env37d_new_cell_removed(root / folder)
    assert _pinned37d_layer_errors(base, head=root, only="П1") == [
        f"П1: запись b7c1e2d4 ({ENV37D_TASK}) мертва: новой ячейки на дереве нет"]
    # (5) допуск штампов исполнения не распространяется на занятия вне записи (П2 перевыполнена в Colab — штампы на месте)
    root = tmp_path / "p2-meta"
    root.mkdir()
    _lec_copy(root, base, "HEAD", "П2")
    p2 = _head_nb(root, f"{_folder(base, 'П2')}/practice.ipynb")
    cid = next(_cell_id(c) for c in p2["cells"] if isinstance(c.get("metadata", {}).get("execution"), dict))
    _env37d_edit_nb(root / _folder(base, "П2"),
                    lambda nb: _by_cid(nb)[cid]["metadata"].pop("execution"))
    errs = core_files_errors(base, root, keys=["П2"])
    assert len(errs) == 1 and errs[0].endswith(f"({cid}): metadata изменён"), errs


def test_neg_env37d_pinned_detectors(base, env37d_pristine, tmp_path):
    """ENV-37d, детекторы на копиях папки П1 (HEAD и база) — каждое нарушение обязано краснеть:
    (1) подмена байта в `data/events.csv` — красная критерием 1 («новый файл» с правилом sha256) и защитой слоя;
    (2) удалённый `data/manifest.json` критерий 1 не видит (на базе файла нет) — его ловит защита слоя;
    (3) изменённый текст записанной ячейки — красный критерием 1 и защитой слоя;
    (4) незарегистрированный файл в `data/` — красный критерием 1 («новый файл») и защитой слоя;
    (5) изменённый README.md; текст, `metadata`, счётчик и позиция новой check-ячейки — красные критерием 1
        и защитой слоя; удалённая новая ячейка критерием 1 не видна (дерево как база) — красная защите слоя;
    (6) вне записи — прежние правила критерия 1: снятый тег `solution`, посторонний ключ в `metadata`, сдвинутый
        счётчик, строка кода в незаписанной ячейке, лишняя ячейка — красные (допуск — только снятые штампы
        исполнения Colab; `metadata`, возвращённая к базе со штампами, проходит: норма «база либо запись»);
    нетронутая копия HEAD зелёная; нетронутая копия базы проходит критериям 1–3, как прежде, и красна защите слоя
    как мёртвая запись."""
    folder = _folder(base, "П1")
    rec = PINNED_EDITS_37D["П1"]
    nb_tag = f"{folder}/practice.ipynb"

    def core(root):
        return core_files_errors(base, root, keys=["П1"])

    def guard(root):
        return _pinned37d_layer_errors(base, head=root, only="П1")

    def mutate(fn, rev="HEAD"):
        return _env37d_mutate(base, env37d_pristine, tmp_path, fn, rev)

    # нетронутая копия HEAD зелёная
    head_copy = _env37d_copy(env37d_pristine, tmp_path)
    assert core(head_copy) == [] and guard(head_copy) == []
    assert counts_errors(base, head_copy, keys=["П1"]) == [] and stopword_errors(base, head_copy, keys=["П1"]) == []
    # (1) байт в events.csv
    errs = core(mutate(_env37d_flip_events))
    assert errs == [f"П1: новый файл: {folder}/data/events.csv — не совпадает с зарегистрированным "
                    f"{ENV37D_TASK} (sha256)"], errs
    assert guard(mutate(_env37d_flip_events)) == [
        f"П1: запись data/events.csv ({ENV37D_TASK}): sha256 на дереве не совпадает с зарегистрированным"]
    # (2) удалённый manifest.json: критерии его не видят, запись — красная
    root = mutate(_env37d_drop_manifest)
    assert core(root) == [] and counts_errors(base, root, keys=["П1"]) == []
    assert stopword_errors(base, root, keys=["П1"]) == []
    assert guard(root) == [f"П1: запись data/manifest.json ({ENV37D_TASK}) мертва: файла на дереве нет"]
    # (3) изменённый текст записанной markdown-ячейки
    errs = core(mutate(_env37d_change_cell))
    assert errs == [f"П1: practice.ipynb: ячейка 0 (56ae67ad): source не совпадает с зарегистрированным "
                    f"{ENV37D_TASK} (sha256)"], errs
    assert guard(mutate(_env37d_change_cell)) == [
        f"П1: запись 56ae67ad ({ENV37D_TASK}): source на дереве не совпадает с зарегистрированным (sha256)"]
    # (4) незарегистрированный файл в data/
    errs = core(mutate(_env37d_extra_file))
    assert errs == [f"П1: новый файл: {folder}/data/extra.csv"], errs
    assert guard(mutate(_env37d_extra_file)) == [f"П1: незарегистрированный {folder}/data/extra.csv"]
    # (5) README.md записи
    errs = core(mutate(_env37d_readme))
    assert errs == [f"П1: файл изменён: {folder}/README.md — не совпадает с зарегистрированным "
                    f"{ENV37D_TASK} (sha256)"], errs
    assert guard(mutate(_env37d_readme)) == [
        f"П1: запись README.md ({ENV37D_TASK}): sha256 на дереве не совпадает с зарегистрированным"]
    # (5) новая check-ячейка: текст, metadata, счётчик, позиция
    errs = core(mutate(_env37d_new_cell_source))
    assert errs == [f"П1: practice.ipynb: запись b7c1e2d4: source не совпадает с зарегистрированным "
                    f"{ENV37D_TASK} (sha256)"], errs
    assert guard(mutate(_env37d_new_cell_source)) == [
        f"П1: запись b7c1e2d4 ({ENV37D_TASK}): source на дереве не совпадает с зарегистрированным (sha256)"]
    errs = core(mutate(_env37d_new_cell_meta))
    assert errs == ["П1: practice.ipynb: запись b7c1e2d4: metadata изменён"], errs
    assert guard(mutate(_env37d_new_cell_meta)) == [
        f"П1: запись b7c1e2d4 ({ENV37D_TASK}): metadata на дереве отличается от коммита задачи {ENV37D_COMMIT[:7]}"]
    errs = core(mutate(_env37d_new_cell_counter))
    assert errs == [f"П1: practice.ipynb: запись b7c1e2d4: execution_count не совпадает с зарегистрированным "
                    f"{ENV37D_TASK}"], errs
    assert guard(mutate(_env37d_new_cell_counter)) == [
        f"П1: зарегистрированный счётчик ячейки b7c1e2d4 на дереве не совпадает ({ENV37D_TASK})"]
    errs = core(mutate(_env37d_new_cell_moved))
    assert errs == [f"П1: practice.ipynb: запись b7c1e2d4: новая ячейка встречается 1 раз(а) "
                    f"или стоит не после 307534c2"], errs
    assert guard(mutate(_env37d_new_cell_moved)) == [
        f"П1: запись b7c1e2d4 ({ENV37D_TASK}): новая ячейка встречается 1 раз(а) или стоит не после 307534c2"]
    root = mutate(_env37d_new_cell_removed)
    assert core(root) == []          # дерево = база + записанные правки текста: критерий 1 не видит, как у файла
    assert guard(root) == [f"П1: запись b7c1e2d4 ({ENV37D_TASK}) мертва: новой ячейки на дереве нет"]
    # (6) вне записи — прежние правила: допуск только для снятых штампов исполнения Colab
    assert core(mutate(_env37d_solution_tag)) == ["П1: practice.ipynb: ячейка 13 (4c428b08): metadata изменён"]
    assert core(mutate(_env37d_meta_key)) == ["П1: practice.ipynb: ячейка 8 (89272486): metadata изменён"]
    assert core(mutate(_env37d_counter)) == ["П1: practice.ipynb: ячейка 8 (89272486): execution_count изменён"]
    assert guard(mutate(_env37d_counter)) == [
        f"П1: зарегистрированный счётчик ячейки 89272486 на дереве не совпадает ({ENV37D_TASK})"]
    assert core(mutate(_env37d_unregistered_source)) == [
        "П1: practice.ipynb: ячейка 2 (d79c15eb): source изменён (сверх строки SEED и явного сида)"]
    errs = core(mutate(_env37d_unregistered_cell))
    assert errs == ["П1: practice.ipynb: число ячеек изменено: 51 -> 52 (без новых ячеек записи ENV-37d)"], errs
    assert guard(mutate(_env37d_unregistered_cell)) == [
        "П1: число ячеек изменено: 51 -> 52 (без новых ячеек записи ENV-37d)"]

    def restore_meta(nb):
        """`metadata` базовых ячеек — как на базе (со штампами исполнения Colab)."""
        b_meta = {_cell_id(c): c["metadata"] for c in _base_nb(base, nb_tag)["cells"]}
        for c in nb["cells"]:
            if _cell_id(c) in b_meta:
                c["metadata"] = json.loads(json.dumps(b_meta[_cell_id(c)]))

    assert core(mutate(lambda folder_path: _env37d_edit_nb(folder_path, restore_meta))) == []   # «база либо запись»
    # нетронутая копия базы: критерии проходят, как прежде; защите слоя запись мертва
    base_copy = mutate(lambda folder_path: None, rev=base)
    assert core(base_copy) == []
    assert counts_errors(base, base_copy, keys=["П1"]) == [] and stopword_errors(base, base_copy, keys=["П1"]) == []
    errs = guard(base_copy)
    b_by = _by_cid(_base_nb(base, nb_tag))
    n_dead = len(rec["cells"]) + len(rec["files"])
    n_counters = sum(b_by.get(cid, {}).get("execution_count") != value for cid, value in rec["exec"].items()
                     if cid not in _pinned37d_new_cells("П1"))      # новая ячейка — одна ошибка «мертва»
    assert len(errs) == n_dead + n_counters, errs
    assert sum("мертва" in e for e in errs) == n_dead, errs
    assert sum("счётчик" in e for e in errs) == n_counters == 1, errs      # 83421133: на базе 23, в записи 24


# ---------------------------------------------------------------- ENV-37d в П3: защита записи и детекторы


@pytest.fixture(scope="module")
def env37d_p3_pristine(tmp_path_factory, base):
    """{ревизия: корень с копией папки П3} — источник мутаций записи ENV-37d в П3 (HEAD — синтетика генератора, база — до неё)."""
    res = {}
    for rev in ("HEAD", base):
        root = tmp_path_factory.mktemp(f"env37d-p3-{rev[:7]}")
        _lec_copy(root, base, rev, "П3")
        res[rev] = root
    return res


def _env37d_p3_copy(env37d_p3_pristine, tmp_path, rev: str = "HEAD") -> Path:
    """Свежий каталог с папкой П3 ревизии rev (мутации — в копии, репозиторий не трогается)."""
    root = Path(tempfile.mkdtemp(dir=tmp_path, prefix=f"env37d-p3-{rev[:7]}-"))
    shutil.copytree(env37d_p3_pristine[rev], root, dirs_exist_ok=True)
    return root


def _env37d_p3_mutate(base, env37d_p3_pristine, tmp_path, fn, rev: str = "HEAD") -> Path:
    """Свежий каталог с копией папки П3 (ревизия rev) и мутацией fn(папка занятия)."""
    root = _env37d_p3_copy(env37d_p3_pristine, tmp_path, rev)
    fn(root / _folder(base, "П3"))
    return root


def _env37d_p3_flip_byte(name: str):
    """Подмена одного байта в файле `data/` записи (файла на базе нет — «новый csv», sha256 другой)."""
    def fn(folder: Path) -> None:
        p = folder / "data" / name
        data = bytearray(p.read_bytes())
        data[len(data) // 2] ^= 0x01
        p.write_bytes(bytes(data))
    return fn


def _env37d_p3_drop_manifest(folder: Path) -> None:
    """Удалить `data/manifest.json` (критерии 5а/5б смотрят только CSV, README и генератор)."""
    (folder / "data" / "manifest.json").unlink()


def _env37d_p3_change_md(folder: Path) -> None:
    """Дописать строку в записанную markdown-ячейку cell-046: текст отличается и от записи, и от базы."""
    _env37d_edit_nb(folder, lambda nb: _by_cid(nb)["cell-046"].update(
        source=_src(_by_cid(nb)["cell-046"]).rstrip("\n") + "\n\nДополнение детектора.\n"))


def _env37d_p3_change_code(folder: Path) -> None:
    """Строка кода в записанной code-ячейке cell-041."""
    _env37d_edit_nb(folder, lambda nb: _with_lines(_by_cid(nb)["cell-041"], "x = 1\n"))


def _env37d_p3_extra_file(folder: Path) -> None:
    """Положить в `data/` незарегистрированный CSV."""
    shutil.copyfile(folder / "data" / "stores.csv", folder / "data" / "extra.csv")


def _env37d_p3_restore(base: str, name: str):
    """Вернуть на дерево файл, удалённый коммитом задачи (байты базы)."""
    def fn(folder: Path) -> None:
        (folder / "data" / name).write_bytes(_show_bytes(base, f"{_folder(base, 'П3')}/data/{name}"))
    return fn


def _env37d_p3_readme(folder: Path) -> None:
    """Дописать строку в README.md занятия (файл записи)."""
    with open(folder / "README.md", "a", encoding="utf-8") as f:
        f.write("\nПравка вне записи.\n")


def _env37d_p3_seed(folder: Path) -> None:
    """Сид генератора записи: `SEED = 2042` -> 2043 (иные данные — иная sha256 генератора)."""
    p = folder / "data" / "generate_data.py"
    src = p.read_text(encoding="utf-8")
    assert src.count("SEED = 2042") == 1, src.count("SEED = 2042")
    p.write_bytes(src.replace("SEED = 2042", "SEED = 2043").encode("utf-8"))


def _env37d_p3_unregistered_source(folder: Path) -> None:
    """Строка кода в незаписанной code-ячейке cell-002."""
    _env37d_edit_nb(folder, lambda nb: _with_lines(_by_cid(nb)["cell-002"], "x = 1\n"))


def _env37d_p3_outputs(folder: Path) -> None:
    """Пустые `outputs` в незаписанной code-ячейке cell-020 (с выводом; критерий 4: outputs изменены)."""
    _env37d_edit_nb(folder, lambda nb: _by_cid(nb)["cell-020"].update(outputs=[]))


def test_env37d_p3_layer_guards(base, env37d_p3_pristine, tmp_path):
    """ENV-37d в П3, защита записи PINNED_EDITS_37D["П3"] на настоящем дереве:
    (0) запись называет задачу ENV-37d и коммит 2429754 (ENV37D_COMMITS; у П1 — свой), он новее базы и достижим из HEAD;
        П3 — ядро расчётов INV-13 (`CALC_KEYS`), не ядро ADR 0036 (`CORE_KEYS`, `ADR_CORE`): критерий 1 его не
        покрывает ни до слоя, ни после; с другими записями пересечений нет; строка решения лежит в ADR 0042 слово в слово;
    (1) коммит меняет в папке П3 ровно ноутбук и 6 файлов записи и удаляет ровно 2 файла записи `deleted`;
    (2) запись зарегистрировала ровно состояние коммита: sha256 `source` 30 ячеек (21 markdown, 9 code), sha256 6 файлов;
        новых ячеек, сдвига счётчиков и правок `metadata` коммит не делает (записей `after` и `exec` нет); относительно
        родителя меняются только `source` записанных ячеек и `outputs`;
    (3) запись живая: на дереве ячейки и файлы совпадают с записью и отличаются от базы; критерии 4–5б по П3 зелёные;
        норма критерия 4 — ноутбук коммита записи (`_effective_nb`), а до коммита в истории — прежний слой ENV-09;
    (4) детекторы защиты в памяти (коммит зарегистрировал не своё состояние ячейки/файла, меняет незаписанную ячейку,
        счётчик, число ячеек, `metadata`; файлы вне записи `deleted`; мёртвая запись удаления; коммита нет в истории)
        и мёртвая запись на дереве (ячейка возвращена к базе) — красные."""
    rec = PINNED_EDITS_37D["П3"]
    cells, files, deleted = rec["cells"], rec["files"], rec["deleted"]
    sha, sha7 = ENV37D_P3_COMMIT, ENV37D_P3_COMMIT[:7]
    assert ENV37D_COMMITS["П3"] == sha and ENV37D_COMMITS["П1"] == ENV37D_COMMIT != sha
    every = [*cells.values(), *files.values()]
    assert {r["task"] for r in every} == {ENV37D_TASK} and {r["commit"] for r in every} == {sha}
    assert len(cells) == 30 and len(files) == 6
    assert sorted(deleted) == ["data/generate_pilots.py", "data/pilot_stores.csv"]
    assert not _pinned37d_new_cells("П3") and "exec" not in rec
    assert "П3" in CALC_KEYS and "П3" not in CORE_KEYS and "П3" not in ADR_CORE and "П3" in LATER_EDITS
    assert not {("П3", cid) for cid in cells} & set(PINNED_ALL)
    assert not {("П3", cid) for cid in cells} & (set(ENV_TEXT_EDITS) | set(INDENT_EDITS) | set(HEADING_EDITS))
    assert PINNED_GENERATORS_37D == {"П3": "data/generate_data.py"} and GENERATORS["П3"] == "data/generate_pilots.py"
    assert sorted(PINNED_GENERATOR_OUTPUTS_37D) == sorted(r for r in files if r.startswith("data/") and not r.endswith(".py"))
    adr = (REPO / ENV37D_ADR).read_text(encoding="utf-8")
    assert adr.count(ENV37D_P3_ADR_LINE) == 1, "допуск по слою П3 не назван в ADR 0042 строкой решения (ровно один раз)"
    # (1)–(3) коммит, точность записи, живость
    assert _pinned37d_layer_errors(base, only="П3") == [] and _pinned37d_layer_errors(base) == []
    assert calc_cells_errors(base, REPO, keys=["П3"]) == []
    assert csv_readme_errors(base, REPO, keys=["П3"]) == [] and generator_ast_errors(base, REPO, keys=["П3"]) == []
    folder = _folder(base, "П3")
    nb_rel = f"{folder}/practice.ipynb"
    b_tree = _ls_tree(base, folder + "/")
    b_nb, t_nb = _base_nb(base, nb_rel), _head_nb(REPO, nb_rel)
    c_nb, p_nb = _base_nb(sha, nb_rel), _base_nb(f"{sha}^", nb_rel)
    assert [_cell_id(c) for c in b_nb["cells"]] == [_cell_id(c) for c in t_nb["cells"]]      # новых ячеек нет, id те же
    assert len(b_nb["cells"]) == 108 and sum(c["cell_type"] == "code" for c in b_nb["cells"]) == 56
    assert t_nb == c_nb, "дерево П3 отличается от ноутбука коммита записи"
    for cid, r in sorted(cells.items()):
        t, b = _pinned_cell(t_nb, cid), _pinned_cell(b_nb, cid)
        assert t is not None and _sha256(_src(t).encode("utf-8")) == r["sha256"], cid
        assert b is not None and _src(t) != _src(b), cid
    assert Counter(_pinned_cell(t_nb, cid)["cell_type"] for cid in cells) == {"markdown": 21, "code": 9}
    for rel, r in sorted(files.items()):
        data = _head_bytes(REPO, f"{folder}/{rel}")
        # README.md на дереве — в состоянии следующего звена цепочки (ENV-60); его живость держит test_env60_pinned_layer_guards
        assert _sha256(data) == r["sha256"] or _pinned60_lesson_file_ok("П3", rel, data), rel
    assert [rel for rel in files if f"{folder}/{rel}" in b_tree] == ["README.md"]              # пять `data/` — новые
    for rel in deleted:
        assert f"{folder}/{rel}" in b_tree and not (REPO / folder / rel).exists()
    # (2) коммит относительно родителя: только source записанных ячеек и outputs
    assert len(p_nb["cells"]) == len(c_nb["cells"])
    changed_src = [_cell_id(c) for p, c in zip(p_nb["cells"], c_nb["cells"]) if p.get("source") != c.get("source")]
    assert sorted(changed_src) == sorted(cells), "коммит меняет source только в записанных ячейках"
    for p, c in zip(p_nb["cells"], c_nb["cells"]):
        assert all(p.get(k) == c.get(k) for k in ("id", "cell_type", "metadata", "execution_count")), _cell_id(c)
    # (3) норма критерия 4: ноутбук коммита записи; до коммита в истории — прежний слой ENV-09
    assert _effective_nb(base, "П3", nb_rel, LATER_FROM) == c_nb
    assert _effective_nb(base, "П3", nb_rel, f"{sha}^") == _base_nb(_chain_commit(nb_rel, LATER_EDITS["П3"], LATER_FROM), nb_rel)
    # (4) детекторы защиты записи: коммит зарегистрировал не своё состояние (подмена версии в памяти)
    head_copy = _env37d_p3_copy(env37d_p3_pristine, tmp_path)

    def late_nb():
        return json.loads(json.dumps(c_nb))

    late = late_nb()
    _with_lines(_by_cid(late)["cell-046"], "Дополнение.\n")
    errs = _pinned37d_layer_errors(base, head=head_copy, late_nb=late, only="П3")
    assert errs == [f"П3: {ENV37D_TASK}: зарегистрированный sha256 не совпадает с source ячейки cell-046 "
                    f"в коммите задачи {sha7}"], errs
    late = late_nb()
    _with_lines(_by_cid(late)["cell-002"], "x = 1\n")
    errs = _pinned37d_layer_errors(base, head=head_copy, late_nb=late, only="П3")
    assert errs == [f"П3: {ENV37D_TASK}: коммит {sha7} меняет source незаписанной ячейки 2 (cell-002)"], errs
    late = late_nb()
    _by_cid(late)["cell-006"]["execution_count"] = 99
    errs = _pinned37d_layer_errors(base, head=head_copy, late_nb=late, only="П3")
    assert errs == [f"П3: {ENV37D_TASK}: коммит {sha7} меняет счётчик ячейки cell-006 вне записи exec"], errs
    i_meta = next(i for i, c in enumerate(p_nb["cells"]) if c.get("metadata"))
    late = late_nb()
    _by_cid(late)[_cell_id(p_nb["cells"][i_meta])]["metadata"] = {}
    errs = _pinned37d_layer_errors(base, head=head_copy, late_nb=late, only="П3")
    assert errs == [f"П3: {ENV37D_TASK}: коммит {sha7} меняет ячейку {i_meta} ({_cell_id(p_nb['cells'][i_meta])}) "
                    f"сверх source, outputs, счётчика и штампов исполнения: metadata"], errs
    late = late_nb()
    late["cells"].append({"cell_type": "markdown", "id": "late-extra", "metadata": {}, "source": ["x"]})
    errs = _pinned37d_layer_errors(base, head=head_copy, late_nb=late, only="П3")
    assert errs == [f"П3: {ENV37D_TASK}: коммит {sha7} меняет число базовых ячеек: 108 -> 109"], errs
    errs = _pinned37d_layer_errors(base, head=head_copy, late_files={f"{folder}/data/sales.csv": b"x"}, only="П3")
    assert errs == [f"П3: {ENV37D_TASK}: зарегистрированный sha256 не совпадает с содержимым data/sales.csv "
                    f"в коммите задачи {sha7}"], errs
    errs = _pinned37d_layer_errors(base, head=head_copy, later_from=f"{sha}^", only="П3")
    assert errs == [f"коммит {sha7} задачи {ENV37D_TASK} не новее базы или недостижим из {sha}^"], errs
    # запись `deleted`: без удаления файл вне записи; файл записи в `deleted` — пересечение и мёртвая запись удаления
    try:
        rec["deleted"] = ["data/generate_pilots.py"]
        errs = _pinned37d_layer_errors(base, head=head_copy, only="П3")
        assert errs == [f"П3: {ENV37D_TASK}: коммит {sha7} меняет файлы вне записи: ['{folder}/data/pilot_stores.csv']"], errs
        rec["deleted"] = ["data/generate_pilots.py", "data/pilot_stores.csv", "data/sales.csv"]
        errs = _pinned37d_layer_errors(base, head=head_copy, only="П3")
        assert errs == [f"П3: {ENV37D_TASK}: запись `deleted` дублирует пути или пересекается с файлами записи",
                        f"П3: {ENV37D_TASK}: запись удаления data/sales.csv мертва: на базе файла нет",
                        f"П3: файл data/sales.csv возвращён на дерево (удалён записью {ENV37D_TASK})"], errs
    finally:
        rec["deleted"] = ["data/generate_pilots.py", "data/pilot_stores.csv"]
    assert _pinned37d_layer_errors(base, only="П3") == []
    # мёртвая запись на дереве: записанная ячейка возвращена к базе
    root = _env37d_p3_copy(env37d_p3_pristine, tmp_path)
    _env37d_edit_nb(root / folder, lambda nb: _by_cid(nb)["cell-046"].update(
        source=_by_cid(b_nb)["cell-046"]["source"]))
    assert _pinned37d_layer_errors(base, head=root, only="П3") == [
        f"П3: запись cell-046 ({ENV37D_TASK}) мертва: ячейка на дереве не отличается от базы"]


def test_neg_env37d_p3_detectors(base, env37d_p3_pristine, tmp_path):
    """ENV-37d в П3, детекторы на копиях папки П3 (HEAD и база) — каждое нарушение обязано краснеть:
    (1) подмена байта в `data/sales.csv` — красная критерием 5а («новый csv» с правилом sha256) и защитой слоя;
    (2) удалённый `data/manifest.json` критерии 5а/5б не видят — его ловит защита слоя;
    (3) изменённый текст записанной markdown-ячейки — красный защите слоя (критерий 4 смотрит только code-ячейки);
        строка кода в записанной code-ячейке — красная критерию 4 и защите слоя;
    (4) незарегистрированный CSV в `data/` — красный критерием 5а и защитой слоя;
    (5) возвращённые на дерево удалённые файлы: `data/pilot_stores.csv` байтами базы 5а пропускает (запись `deleted`),
        `data/generate_pilots.py` 5б не смотрит (правило — новый генератор) — оба красные защите слоя;
    (6) README.md и генератор записи (`SEED`): критерии 5а/5б/5в — по sha256 (5в без запуска) и защита слоя; генератор
        записи, не воспроизводящий зарегистрированный файл, — красный критерию 5в;
    (7) вне записи — прежние правила критерия 4: строка кода и изменённые `outputs` в незаписанной ячейке — красные
        критерию 4, защите слоя не видны (её дело — запись);
    нетронутая копия HEAD зелёная по всем критериям расчётов (5в — с запуском генератора записи); нетронутая копия
    базы проходит 5а/5б/5в, как прежде (старый генератор базы), красна критерию 4 ровно по тому, что снял слой,
    и красна защите слоя как мёртвая запись (и как возвращённые удаления)."""
    folder = _folder(base, "П3")
    rec = PINNED_EDITS_37D["П3"]
    cells, files = rec["cells"], rec["files"]
    nb_rel = f"{folder}/practice.ipynb"
    code_rec = sorted(cid for cid in cells if _pinned_cell(_base_nb(ENV37D_P3_COMMIT, nb_rel), cid)["cell_type"] == "code")

    def calc(root):
        return calc_cells_errors(base, root, keys=["П3"])

    def csv5a(root):
        return csv_readme_errors(base, root, keys=["П3"])

    def ast5b(root):
        return generator_ast_errors(base, root, keys=["П3"])

    def guard(root):
        return _pinned37d_layer_errors(base, head=root, only="П3")

    def mutate(fn, rev="HEAD"):
        return _env37d_p3_mutate(base, env37d_p3_pristine, tmp_path, fn, rev)

    def sha_msg(what, path):
        return f"П3: {what}: {path} — не совпадает с зарегистрированным {ENV37D_TASK} (sha256)"

    def rec_msg(rel):
        return f"П3: запись {rel} ({ENV37D_TASK}): sha256 на дереве не совпадает с зарегистрированным"

    # нетронутая копия HEAD зелёная по всем критериям расчётов
    head_copy = _env37d_p3_copy(env37d_p3_pristine, tmp_path)
    assert calc(head_copy) == [] and csv5a(head_copy) == [] and ast5b(head_copy) == [] and guard(head_copy) == []
    assert generator_run_errors_p3(base, head_copy, tmp_path / "run-head") == []
    # (1) байт в sales.csv
    assert csv5a(mutate(_env37d_p3_flip_byte("sales.csv"))) == [sha_msg("новый csv", f"{folder}/data/sales.csv")]
    assert guard(mutate(_env37d_p3_flip_byte("sales.csv"))) == [rec_msg("data/sales.csv")]
    # (2) удалённый manifest.json: критерии его не видят, запись — красная
    root = mutate(_env37d_p3_drop_manifest)
    assert csv5a(root) == [] and ast5b(root) == [] and calc(root) == []
    assert guard(root) == [f"П3: запись data/manifest.json ({ENV37D_TASK}) мертва: файла на дереве нет"]
    # (3) записанные ячейки: markdown — защите слоя; code — критерию 4 и защите слоя
    assert guard(mutate(_env37d_p3_change_md)) == [f"П3: запись cell-046 ({ENV37D_TASK}): source на дереве "
                                                   f"не совпадает с зарегистрированным (sha256)"]
    assert calc(mutate(_env37d_p3_change_md)) == []
    src_msg = "П3: ячейка cell-041: source не совпадает с зарегистрированным ENV-37d (sha256)"
    assert calc(mutate(_env37d_p3_change_code)) == [src_msg]
    assert guard(mutate(_env37d_p3_change_code)) == [f"П3: запись cell-041 ({ENV37D_TASK}): source на дереве "
                                                     f"не совпадает с зарегистрированным (sha256)"]
    # (4) незарегистрированный CSV в data/
    assert csv5a(mutate(_env37d_p3_extra_file)) == [f"П3: новый csv: {folder}/data/extra.csv"]
    assert guard(mutate(_env37d_p3_extra_file)) == [f"П3: незарегистрированный {folder}/data/extra.csv"]
    # (5) возвращённые удаления
    root = mutate(_env37d_p3_restore(base, "pilot_stores.csv"))
    assert csv5a(root) == [] and ast5b(root) == []            # файл равен базе: 5а его пропускает по записи `deleted`
    assert guard(root) == [f"П3: файл data/pilot_stores.csv возвращён на дерево (удалён записью {ENV37D_TASK})"]
    root = mutate(_env37d_p3_restore(base, "generate_pilots.py"))
    assert ast5b(root) == []
    assert guard(root) == [f"П3: файл data/generate_pilots.py возвращён на дерево (удалён записью {ENV37D_TASK})"]
    # (6) README.md и генератор записи
    assert csv5a(mutate(_env37d_p3_readme)) == [sha_msg("README изменён", f"{folder}/README.md")]
    assert guard(mutate(_env37d_p3_readme)) == [rec_msg("README.md")]
    gen_msg = f"П3: generate_data.py не совпадает с зарегистрированным {ENV37D_TASK} (sha256)"
    root = mutate(_env37d_p3_seed)
    assert ast5b(root) == [gen_msg]
    assert generator_run_errors_p3(base, root, tmp_path / "run-seed") == [gen_msg]      # незарегистрированный генератор не запускается
    assert guard(root) == [rec_msg("data/generate_data.py")]
    registered = files["data/sales.csv"]["sha256"]
    try:
        files["data/sales.csv"]["sha256"] = "0" * 64
        assert generator_run_errors_p3(base, head_copy, tmp_path / "run-bad-rec") == [
            f"П3: файл data/sales.csv, полученный генератором записи, отличается от зарегистрированного "
            f"{ENV37D_TASK} (sha256)"]
    finally:
        files["data/sales.csv"]["sha256"] = registered
    # (7) вне записи — прежние правила критерия 4; защите слоя не видны
    root = mutate(_env37d_p3_unregistered_source)
    assert calc(root) == ["П3: ячейка cell-002: source изменён"] and guard(root) == []
    root = mutate(_env37d_p3_outputs)
    assert calc(root) == ["П3: ячейка cell-020: outputs изменены"] and guard(root) == []
    # нетронутая копия базы: 5а/5б/5в проходят, как прежде (старый генератор)
    base_copy = mutate(lambda folder_path: None, rev=base)
    assert csv5a(base_copy) == [] and ast5b(base_copy) == []
    assert generator_run_errors_p3(base, base_copy, tmp_path / "run-base") == []
    # критерий 4 красен ровно по тому, что снял слой: outputs всех перевыполненных ячеек и source записанных code-ячеек
    e_by_id = _by_id(_effective_nb(base, "П3", nb_rel, LATER_FROM))
    expected = []
    for c in (c for c in _base_nb(base, nb_rel)["cells"] if c["cell_type"] == "code"):
        e = e_by_id[_cell_id(c)]
        expected += [f"П3: ячейка {c['id']}: outputs изменены"] * (c.get("outputs") != e.get("outputs"))
        expected += [f"П3: ячейка {c['id']}: source не совпадает с зарегистрированным {ENV37D_TASK} (sha256)"] \
            * (_src(c) != _src(e))
    errs = calc(base_copy)
    assert errs == expected, _fmt([e for e in errs if e not in expected] + [e for e in expected if e not in errs])
    assert sum("outputs изменены" in e for e in errs) == 28 and sum("source не совпадает" in e for e in errs) == 9
    assert sorted(re.findall(r"ячейка (cell-\d{3}): source не совпадает", " | ".join(errs))) == code_rec
    # защите слоя запись мертва: 30 ячеек и README не отличаются от базы, пять файлов `data/` отсутствуют,
    # оба удалённых файла возвращены
    assert guard(base_copy) == (
        [f"П3: запись {cid} ({ENV37D_TASK}) мертва: ячейка на дереве не отличается от базы" for cid in sorted(cells)]
        + [f"П3: запись README.md ({ENV37D_TASK}) мертва: файл на дереве не отличается от базы"]
        + [f"П3: запись {rel} ({ENV37D_TASK}) мертва: файла на дереве нет"
           for rel in sorted(files) if rel != "README.md"]
        + [f"П3: файл {rel} возвращён на дерево (удалён записью {ENV37D_TASK})" for rel in sorted(rec["deleted"])])

# ---------------------------------------------------------------- ENV-56a: защита записи и детекторы (слой поверх ENV-37d)


def _env56a_with_hours(root: Path, rev: str) -> None:
    """Положить в копию tests/hours_canon.py ревизии rev (в копии папки П1 его нет, а запись слоя его требует)."""
    (root / "tests").mkdir(exist_ok=True)
    (root / HOURS_CANON).write_bytes(_show_bytes(rev, HOURS_CANON))


def test_env56a_pinned_layer_guards(base, env37d_pristine, tmp_path):
    """ENV-56a, защита записи PINNED_EDITS_56A на настоящем дереве:
    (0) запись называет одну задачу ENV-56a и её коммит d9bf1d4: новее базы, достижим из HEAD, тема — задача; новее слоя
        ENV-37d, на который легла запись; ровно два файла — README.md П1 (файл записи ENV-37d: цепочка состояний) и
        tests/hours_canon.py (критерий 6); строка решения лежит в ADR 0042 слово в слово (ровно один раз);
    (1) запись полная и точная: в замороженной области (папки CORE_KEYS ∪ CALC_KEYS, hours_canon.py) коммит меняет ровно
        записанные файлы, sha256 содержимого каждого в коммите — по записи;
    (2) запись живая: на дереве оба файла совпадают с записью (или с состоянием следующего звена ENV-60) и отличаются
        от базы (README.md П1 — и от записи ENV-37d);
        критерии 1 и 6 на дереве зелёные, защита ENV-37d зелёная (её запись не менялась);
    (3) детекторы защиты в памяти (коммит зарегистрировал не своё состояние каждого файла; коммита нет в истории) — красные."""
    lessons, repo = PINNED_EDITS_56A["lessons"], PINNED_EDITS_56A["repo"]
    every = [*lessons.values(), *repo.values()]
    sha7 = ENV56A_COMMIT[:7]
    assert {r["task"] for r in every} == {ENV56A_TASK} and {r["commit"] for r in every} == {ENV56A_COMMIT}
    assert list(lessons) == [("П1", "README.md")] and list(repo) == [HOURS_CANON]
    assert _pinned37d_file_rec("П1", "README.md") is not None and "П1" in CORE_KEYS      # слой поверх слоя ENV-37d
    assert lessons[("П1", "README.md")]["sha256"] != _pinned37d_file_rec("П1", "README.md")["sha256"]
    assert _is_ancestor(ENV37D_COMMIT, ENV56A_COMMIT) and _is_ancestor(ENV56A_COMMIT, LATER_FROM)
    assert (REPO / ENV56A_ADR).read_text(encoding="utf-8").count(ENV56A_ADR_LINE) == 1, \
        "допуск по слою не назван в ADR 0042 строкой решения (ровно один раз)"
    # (1)–(2) коммит, точность и полнота записи, живость
    assert _pinned56a_layer_errors(base) == []
    records = _pinned56a_records(base)
    assert sorted(records) == sorted([f"{_folder(base, 'П1')}/README.md", HOURS_CANON])
    for path, (key, rel, rec) in sorted(records.items()):
        data = _head_bytes(REPO, path)
        assert _sha256(_show_bytes(ENV56A_COMMIT, path)) == rec["sha256"], path
        # ENV-60: на дереве файл может быть в состоянии следующего звена цепочки (слой ENV-60 поверх ENV-56a) —
        # принято ровно оно (как для ENV-37d принимается звено ENV-56a, test_env37d_pinned_layer_guards)
        link60 = _pinned60_lesson_file_ok(key, rel, data) if key is not None else _pinned60_repo_file_ok(rel, data)
        assert _sha256(data) == rec["sha256"] or link60, path
        assert _blob_oid(data) != _git("rev-parse", f"{base}:{path}").decode().strip(), path
    assert core_files_errors(base, REPO, keys=["П1"]) == [] and hours_errors(base, REPO) == []
    assert _pinned37d_layer_errors(base) == []
    head_copy = _env37d_copy(env37d_pristine, tmp_path)
    _env56a_with_hours(head_copy, "HEAD")
    assert _pinned56a_layer_errors(base, head=head_copy) == []          # нетронутая копия HEAD (П1 + hours_canon)
    # (3) детекторы защиты: коммит зарегистрировал не своё состояние; коммита нет в истории
    for path in sorted(records):
        errs = _pinned56a_layer_errors(base, late_files={path: b"x"})
        assert errs == [f"{ENV56A_TASK}: зарегистрированный sha256 не совпадает с содержимым {path} "
                        f"в коммите задачи {sha7}"], errs
    errs = _pinned56a_layer_errors(base, later_from=f"{ENV56A_COMMIT}^")
    assert errs == [f"коммит {sha7} задачи {ENV56A_TASK} не новее базы или недостижим из {ENV56A_COMMIT}^"], errs


def test_neg_env56a_pinned_detectors(base, env37d_pristine, tmp_path):
    """ENV-56a, детекторы на копиях (папка П1 HEAD и hours_canon.py; HEAD и база) — каждое нарушение обязано краснеть:
    (1) строка в README.md П1 — красная критерием 1 (сообщение правила ENV-37d: файл его записи), защитой ENV-37d
        и защитой ENV-56a;
    (2) README.md П1 возвращён к записи ENV-37d (предыдущее звено): критерий 1 и защита ENV-37d зелёные (норма
        «зарегистрированное состояние»), защита ENV-56a — красная («возвращён к предыдущему слою»);
    (3) README.md П1 возвращён к базе: критерий 1 зелёный (нетронутая база проходит, как прежде), обе защиты — красные;
    (4) hours_canon.py: строка — красна критерием 6 и защитой ENV-56a; возвращён к базе — критерий 6 зелёный (как прежде),
        защита ENV-56a — красная; удалён — обе красные;
    (5) hours_canon.py в состоянии ENV-56a, а README.md П1 с правкой вне записи — критерии 1 и 6 видят каждый своё;
    нетронутые копии HEAD зелёные."""
    folder = _folder(base, "П1")
    readme = f"{folder}/README.md"

    def core(root):
        return core_files_errors(base, root, keys=["П1"])

    def guard37d(root):
        return _pinned37d_layer_errors(base, head=root, only="П1")

    def guard56a(root):
        return _pinned56a_layer_errors(base, head=root)

    def mutate(fn, rev="HEAD"):
        return _env37d_mutate(base, env37d_pristine, tmp_path, fn, rev)

    def append_line(path: Path) -> None:
        with open(path, "ab") as f:
            f.write(b"\n" + "Правка вне записи.".encode("utf-8") + b"\n")

    # нетронутая копия HEAD (П1 + hours_canon.py) зелёная по критериям 1, 6 и обеим защитам
    head_copy = _env37d_copy(env37d_pristine, tmp_path)
    _env56a_with_hours(head_copy, "HEAD")
    assert core(head_copy) == [] and hours_errors(base, head_copy) == []
    assert guard37d(head_copy) == [] and guard56a(head_copy) == []
    # (1) строка в README.md П1
    root = mutate(lambda f: append_line(f / "README.md"))
    _env56a_with_hours(root, "HEAD")
    assert core(root) == [f"П1: файл изменён: {readme} — не совпадает с зарегистрированным {ENV37D_TASK} (sha256)"]
    assert guard37d(root) == [f"П1: запись README.md ({ENV37D_TASK}): sha256 на дереве не совпадает с зарегистрированным"]
    assert guard56a(root) == [f"{ENV56A_TASK}: запись {readme}: sha256 на дереве не совпадает с зарегистрированным"]
    # (2) README.md П1 возвращён к записи ENV-37d (предыдущее звено цепочки)
    root = mutate(lambda f: (f / "README.md").write_bytes(_show_bytes(ENV37D_COMMIT, readme)))
    _env56a_with_hours(root, "HEAD")
    assert core(root) == [] and guard37d(root) == []
    assert guard56a(root) == [f"{ENV56A_TASK}: запись {readme} мертва: файл на дереве возвращён к состоянию "
                              f"предыдущего слоя {ENV37D_TASK}"]
    # (3) README.md П1 возвращён к базе
    root = mutate(lambda f: (f / "README.md").write_bytes(_show_bytes(base, readme)))
    _env56a_with_hours(root, "HEAD")
    assert core(root) == []
    assert guard56a(root) == [f"{ENV56A_TASK}: запись {readme} мертва: файл на дереве не отличается от базы"]
    assert guard37d(root) == [f"П1: запись README.md ({ENV37D_TASK}) мертва: файл на дереве не отличается от базы"]
    # (4) hours_canon.py: строка, возврат к базе, удаление
    root = _env37d_copy(env37d_pristine, tmp_path)
    _env56a_with_hours(root, "HEAD")
    append_line(root / HOURS_CANON)
    assert hours_errors(base, root) == [f"{HOURS_CANON} изменён относительно базы"]
    assert guard56a(root) == [f"{ENV56A_TASK}: запись {HOURS_CANON}: sha256 на дереве не совпадает с зарегистрированным"]
    _env56a_with_hours(root, base)
    assert hours_errors(base, root) == []                                     # база проходит критерий 6, как прежде
    assert guard56a(root) == [f"{ENV56A_TASK}: запись {HOURS_CANON} мертва: файл на дереве не отличается от базы"]
    (root / HOURS_CANON).unlink()
    assert hours_errors(base, root) == [f"{HOURS_CANON} отсутствует"]
    assert guard56a(root) == [f"{ENV56A_TASK}: запись {HOURS_CANON} мертва: файла на дереве нет"]
    # (5) копия целиком на базе: критерии 1 и 6 проходят (норма ENV-09/критерия 6 до слоя), защита ENV-56a — мёртвая запись
    base_copy = mutate(lambda folder_path: (folder_path / "README.md").write_bytes(_show_bytes(base, readme)), rev=base)
    _env56a_with_hours(base_copy, base)
    assert core(base_copy) == [] and hours_errors(base, base_copy) == []
    assert guard56a(base_copy) == [
        f"{ENV56A_TASK}: запись {readme} мертва: файл на дереве не отличается от базы",
        f"{ENV56A_TASK}: запись {HOURS_CANON} мертва: файл на дереве не отличается от базы"]


# ---------------------------------------------------------------- ENV-60: защита записи и детекторы (слой поверх ENV-56a и базы)

@pytest.fixture(scope="module")
def env60_pristine(tmp_path_factory, base):
    """{ревизия: корень с копиями папок занятий ENV60_KEYS + ENV60_LAYER_KEYS и tests/hours_canon.py} — источник мутаций слоя ENV-60
    (HEAD — паспорт убран, база — с паспортом)."""
    res = {}
    for rev in ("HEAD", base):
        root = tmp_path_factory.mktemp(f"env60-{rev[:7]}")
        for key in ENV60_KEYS + ENV60_LAYER_KEYS:
            _lec_copy(root, base, rev, key)
        (root / "tests").mkdir(exist_ok=True)
        (root / HOURS_CANON).write_bytes(_show_bytes(rev, HOURS_CANON))
        res[rev] = root
    return res


def _env60_copy(env60_pristine, tmp_path, rev: str = "HEAD") -> Path:
    """Свежий каталог с копиями папок ENV60_KEYS + ENV60_LAYER_KEYS и hours_canon.py ревизии rev (мутации — в копии)."""
    root = Path(tempfile.mkdtemp(dir=tmp_path, prefix=f"env60-{rev[:7]}-"))
    shutil.copytree(env60_pristine[rev], root, dirs_exist_ok=True)
    return root


def test_env60_pinned_layer_guards(base, env60_pristine, tmp_path):
    """ENV-60, защита записи PINNED_EDITS_60 на настоящем дереве:
    (0) запись называет одну задачу ENV-60 и её коммит: новее базы, достижим из HEAD, тема — задача; новее слоя ENV-56a,
        на который легла запись; ровно 14 файлов — README.md занятий 01–08, П1–П4 (замороженная область), README.md П6
        (занятие слоя ENV-37b, вне замороженной области) и tests/hours_canon.py; для README.md П1
        и hours_canon.py это слой поверх слоя ENV-56a (цепочки состояний); строка решения лежит в ADR 0042 слово в слово
        (ровно один раз);
    (1) запись полная и точная: в замороженной области (папки CORE_KEYS ∪ CALC_KEYS, hours_canon.py) коммит меняет ровно
        записанные файлы, sha256 содержимого каждого в коммите — по записи;
    (2) запись живая: на дереве все 14 файлов совпадают с записью и отличаются от базы (П1/README.md и hours_canon.py —
        и от записи ENV-56a); критерии 1 (в том числе по П6) и 6 на дереве зелёные, защиты ENV-37b, ENV-37d и ENV-56a
        зелёные (их записи не менялись);
    (3) детекторы защиты в памяти (коммит зарегистрировал не своё состояние каждого файла; коммита нет в истории) — красные."""
    lessons, repo = PINNED_EDITS_60["lessons"], PINNED_EDITS_60["repo"]
    every = [*lessons.values(), *repo.values()]
    sha7 = ENV60_COMMIT[:7]
    assert {r["task"] for r in every} == {ENV60_TASK} and {r["commit"] for r in every} == {ENV60_COMMIT}
    assert sorted(lessons) == sorted((k, "README.md") for k in ENV60_KEYS + ENV60_LAYER_KEYS) and list(repo) == [HOURS_CANON]
    assert ENV60_KEYS == CORE_KEYS + CALC_KEYS and ENV60_LAYER_KEYS == ["П6"] and len(every) == 14
    assert _pinned37b_file_rec("П6", "README.md") is None and "П6" not in ENV60_KEYS      # цепочка README.md П6: [база, ENV-60]
    assert _pinned56a_lesson_rec("П1", "README.md") is not None and "П1" in CORE_KEYS      # слой поверх слоя ENV-56a
    assert lessons[("П1", "README.md")]["sha256"] != _pinned56a_lesson_rec("П1", "README.md")["sha256"]
    assert lessons[("П1", "README.md")]["sha256"] != _pinned37d_file_rec("П1", "README.md")["sha256"]
    assert repo[HOURS_CANON]["sha256"] != PINNED_EDITS_56A["repo"][HOURS_CANON]["sha256"]
    assert _pinned60_prev_links("П1", "README.md") == [_pinned56a_lesson_rec("П1", "README.md"), _pinned37d_file_rec("П1", "README.md")]
    assert _pinned60_prev_links("03", "README.md") == [] and _pinned60_prev_links("П6", "README.md") == [] \
        and _pinned60_prev_links(None, HOURS_CANON) == [PINNED_EDITS_56A["repo"][HOURS_CANON]]
    assert _is_ancestor(ENV56A_COMMIT, ENV60_COMMIT) and _is_ancestor(ENV60_COMMIT, LATER_FROM)
    assert (REPO / ENV60_ADR).read_text(encoding="utf-8").count(ENV60_ADR_LINE) == 1, \
        "допуск по слою не назван в ADR 0042 строкой решения (ровно один раз)"
    # (1)–(2) коммит, точность и полнота записи, живость
    assert _pinned60_layer_errors(base) == []
    records = _pinned60_records(base)
    assert sorted(records) == sorted([f"{_folder(base, key)}/README.md" for key in ENV60_KEYS + ENV60_LAYER_KEYS]
                                     + [HOURS_CANON])
    for path, (key, rel, rec) in sorted(records.items()):
        data = _head_bytes(REPO, path)
        if key == "01" and rel == "README.md":
            # L01-01: следующее звено цепочки README лекции 01 — зарегистрировано слоем L01-01
            assert _sha256(data) == _pinned_l0101_file_rec("01", "README.md")["sha256"], path
            assert _sha256(_show_bytes(ENV60_COMMIT, path)) == rec["sha256"], path
            continue
        if key == "02" and rel == "README.md":
            # P1-04-1: следующее звено цепочки README лекции 02 — зарегистрировано слоем P1-04-1
            assert _pinned_p104_lesson_file_ok(key, rel, data), path
            assert _sha256(_show_bytes(ENV60_COMMIT, path)) == rec["sha256"], path
            continue
        assert _sha256(data) == rec["sha256"] == _sha256(_show_bytes(ENV60_COMMIT, path)), path
        assert _blob_oid(data) != _git("rev-parse", f"{base}:{path}").decode().strip(), path
        text = data.decode("utf-8")
        assert not [l for l in text.splitlines() if l.startswith("> **Курс:**")], path      # паспорт убран — по содержимому
    assert _l0101_filter_pre_existing(core_files_errors(base, REPO)) == [] and hours_errors(base, REPO) == []
    # README.md П3/П4 критерии 1 и 5а принимают (прочие расхождения П3/П4 с базой вне слоя ENV-60 — зарегистрированные
    # удаления ENV-37d и счётчики перевыполнения — здесь не утверждаются)
    assert not [e for e in core_files_errors(base, REPO, keys=CALC_KEYS) if "README.md" in e]
    assert csv_readme_errors(base, REPO) == []
    assert _l0101_filter_pre_existing(core_files_errors(base, REPO, keys=ENV60_LAYER_KEYS)) == [] \
        and _pinned37b_layer_errors(base) == []   # критерий 1 по П6
    assert _pinned37d_layer_errors(base) == [] and _pinned56a_layer_errors(base) == []
    head_copy = _env60_copy(env60_pristine, tmp_path)
    assert _pinned60_layer_errors(base, head=head_copy) == []          # нетронутая копия HEAD (13 занятий + hours_canon)
    assert core_files_errors(base, head_copy) == [] and hours_errors(base, head_copy) == []
    assert not [e for e in core_files_errors(base, head_copy, keys=CALC_KEYS) if "README.md" in e]
    assert csv_readme_errors(base, head_copy) == []
    assert core_files_errors(base, head_copy, keys=ENV60_LAYER_KEYS) == []
    assert _pinned37b_layer_errors(base, head=head_copy) == []
    assert _pinned37d_layer_errors(base, head=head_copy) == [] and _pinned56a_layer_errors(base, head=head_copy) == []
    # (3) детекторы защиты: коммит зарегистрировал не своё состояние; коммита нет в истории
    for path in sorted(records):
        errs = _pinned60_layer_errors(base, late_files={path: b"x"})
        assert errs == [f"{ENV60_TASK}: зарегистрированный sha256 не совпадает с содержимым {path} "
                        f"в коммите задачи {sha7}"], errs
    errs = _pinned60_layer_errors(base, later_from=f"{ENV60_COMMIT}^")
    assert errs == [f"коммит {sha7} задачи {ENV60_TASK} не новее базы или недостижим из {ENV60_COMMIT}^"], errs


def test_neg_env60_pinned_detectors(base, env60_pristine, tmp_path):
    """ENV-60, детекторы на копиях (папки ENV60_KEYS + ENV60_LAYER_KEYS и hours_canon.py; HEAD и база) — каждое нарушение
    обязано краснеть:
    (1) строка в README.md л03 (файл без предыдущих звеньев): критерий 1 красный («файл изменён»), защита ENV-60 красная,
        защиты ENV-37d/ENV-56a зелёные (не их файлы);
    (2) строка в README.md П1: критерий 1 красный (сообщение правила ENV-37d: файл его записи), защиты ENV-37d, ENV-56a
        и ENV-60 — красные;
    (3) README.md П1 возвращён к записи ENV-56a: критерий 1 и защиты ENV-37d/ENV-56a зелёные (норма «зарегистрированное
        состояние»), защита ENV-60 — красная («возвращён к предыдущему слою ENV-56a»); возвращён к ENV-37d — критерий 1
        и защита ENV-37d зелёные, ENV-56a и ENV-60 — красные; возвращён к базе — критерий 1 зелёный, три защиты — красные;
    (4) README.md л03 возвращён к базе (паспорт вернулся): критерий 1 зелёный (база проходит, как прежде), защита ENV-60 —
        красная; удалён — критерий 1 и защита ENV-60 — красные;
    (5) hours_canon.py: строка — красна критерием 6 и защитой ENV-60; возвращён к ENV-56a — критерий 6 и защита ENV-56a
        зелёные, защита ENV-60 — красная; к базе — критерий 6 зелёный, защиты ENV-56a и ENV-60 — красные; удалён —
        критерий 6 и обе защиты — красные;
    (6) README.md П6 (занятие слоя ENV-37b, цепочка [база, ENV-60]): строка — критерий 1 по П6 («файл изменён») и защита
        ENV-60 красные, защита ENV-37b зелёная (не её файл); возвращён к базе (паспорт вернулся) — критерий 1 по П6 зелёный
        (база проходит, как прежде), защита ENV-60 красная; удалён — критерий 1 по П6 и защита ENV-60 — красные;
    нетронутые копии HEAD зелёные."""
    readme3 = f"{_folder(base, '03')}/README.md"
    readme1 = f"{_folder(base, 'П1')}/README.md"
    readme6 = f"{_folder(base, 'П6')}/README.md"

    def core(root, keys=None):
        return core_files_errors(base, root) if keys is None else core_files_errors(base, root, keys=keys)

    def guard37d(root):
        return _pinned37d_layer_errors(base, head=root, only="П1")

    def guard56a(root):
        return _pinned56a_layer_errors(base, head=root)

    def guard60(root):
        return _pinned60_layer_errors(base, head=root)

    def append_line(path: Path) -> None:
        with open(path, "ab") as f:
            f.write(b"\n" + "Правка вне записи.".encode("utf-8") + b"\n")

    # нетронутая копия HEAD зелёная по критериям 1, 6 и трём защитам
    head_copy = _env60_copy(env60_pristine, tmp_path)
    assert core(head_copy) == [] and hours_errors(base, head_copy) == []
    assert not [e for e in core(head_copy, CALC_KEYS) if "README.md" in e] and csv_readme_errors(base, head_copy) == []
    assert guard37d(head_copy) == [] and guard56a(head_copy) == [] and guard60(head_copy) == []
    assert core(head_copy, ENV60_LAYER_KEYS) == [] and _pinned37b_layer_errors(base, head=head_copy) == []
    # (1) строка в README.md л03
    root = _env60_copy(env60_pristine, tmp_path)
    append_line(root / readme3)
    assert core(root) == [f"03: файл изменён: {readme3}"]
    assert guard60(root) == [f"{ENV60_TASK}: запись {readme3}: sha256 на дереве не совпадает с зарегистрированным"]
    assert guard37d(root) == [] and guard56a(root) == []
    # (2) строка в README.md П1
    root = _env60_copy(env60_pristine, tmp_path)
    append_line(root / readme1)
    assert core(root) == [f"П1: файл изменён: {readme1} — не совпадает с зарегистрированным {ENV37D_TASK} (sha256)"]
    assert guard37d(root) == [f"П1: запись README.md ({ENV37D_TASK}): sha256 на дереве не совпадает с зарегистрированным"]
    assert guard56a(root) == [f"{ENV56A_TASK}: запись {readme1}: sha256 на дереве не совпадает с зарегистрированным"]
    assert guard60(root) == [f"{ENV60_TASK}: запись {readme1}: sha256 на дереве не совпадает с зарегистрированным"]
    # (3) README.md П1 возвращён к ENV-56a (предыдущее звено), к ENV-37d, к базе
    for rev, dead56a, dead37d in ((ENV56A_COMMIT, None, None),
                                  (ENV37D_COMMIT, f"{ENV56A_TASK}: запись {readme1} мертва: файл на дереве возвращён к "
                                                  f"состоянию предыдущего слоя {ENV37D_TASK}", None),
                                  (base, f"{ENV56A_TASK}: запись {readme1} мертва: файл на дереве не отличается от базы",
                                   f"П1: запись README.md ({ENV37D_TASK}) мертва: файл на дереве не отличается от базы")):
        root = _env60_copy(env60_pristine, tmp_path)
        (root / readme1).write_bytes(_show_bytes(rev, readme1))
        assert core(root) == [], rev
        expected60 = (f"{ENV60_TASK}: запись {readme1} мертва: файл на дереве возвращён к состоянию предыдущего слоя "
                      f"{ENV37D_TASK if rev == ENV37D_COMMIT else ENV56A_TASK}") if rev != base else \
                     f"{ENV60_TASK}: запись {readme1} мертва: файл на дереве не отличается от базы"
        assert guard60(root) == [expected60], (rev, guard60(root))
        assert guard56a(root) == ([dead56a] if dead56a else []), (rev, guard56a(root))
        assert guard37d(root) == ([dead37d] if dead37d else []), (rev, guard37d(root))
    # (4) README.md л03 возвращён к базе (паспорт вернулся) и удалён
    root = _env60_copy(env60_pristine, tmp_path)
    (root / readme3).write_bytes(_show_bytes(base, readme3))
    assert b"> **\xd0\x9a\xd1\x83\xd1\x80\xd1\x81:**" in (root / readme3).read_bytes()      # на базе паспорт был
    assert core(root) == []                                                   # база проходит критерий 1, как прежде
    assert guard60(root) == [f"{ENV60_TASK}: запись {readme3} мертва: файл на дереве не отличается от базы"]
    root = _env60_copy(env60_pristine, tmp_path)
    (root / readme3).unlink()
    assert core(root) == [f"03: файл удалён: {readme3}"]
    assert guard60(root) == [f"{ENV60_TASK}: запись {readme3} мертва: файла на дереве нет"]
    # (5) hours_canon.py: строка, возврат к ENV-56a, к базе, удаление
    root = _env60_copy(env60_pristine, tmp_path)
    append_line(root / HOURS_CANON)
    assert hours_errors(base, root) == [f"{HOURS_CANON} изменён относительно базы"]
    assert guard60(root) == [f"{ENV60_TASK}: запись {HOURS_CANON}: sha256 на дереве не совпадает с зарегистрированным"]
    (root / HOURS_CANON).write_bytes(_show_bytes(ENV56A_COMMIT, HOURS_CANON))
    assert hours_errors(base, root) == [] and guard56a(root) == []
    assert guard60(root) == [f"{ENV60_TASK}: запись {HOURS_CANON} мертва: файл на дереве возвращён к состоянию "
                             f"предыдущего слоя {ENV56A_TASK}"]
    (root / HOURS_CANON).write_bytes(_show_bytes(base, HOURS_CANON))
    assert hours_errors(base, root) == []                                     # база проходит критерий 6, как прежде
    assert guard56a(root) == [f"{ENV56A_TASK}: запись {HOURS_CANON} мертва: файл на дереве не отличается от базы"]
    assert guard60(root) == [f"{ENV60_TASK}: запись {HOURS_CANON} мертва: файл на дереве не отличается от базы"]
    (root / HOURS_CANON).unlink()
    assert hours_errors(base, root) == [f"{HOURS_CANON} отсутствует"]
    assert guard56a(root) == [f"{ENV56A_TASK}: запись {HOURS_CANON} мертва: файла на дереве нет"]
    assert guard60(root) == [f"{ENV60_TASK}: запись {HOURS_CANON} мертва: файла на дереве нет"]
    # (6) README.md П6: строка, возврат к базе (паспорт вернулся), удаление — критерий 1 по П6 и защита ENV-60
    root = _env60_copy(env60_pristine, tmp_path)
    append_line(root / readme6)
    assert core(root, ENV60_LAYER_KEYS) == [f"П6: файл изменён: {readme6}"]
    assert guard60(root) == [f"{ENV60_TASK}: запись {readme6}: sha256 на дереве не совпадает с зарегистрированным"]
    assert _pinned37b_layer_errors(base, head=root) == []                          # файл не записи ENV-37b
    root = _env60_copy(env60_pristine, tmp_path)
    (root / readme6).write_bytes(_show_bytes(base, readme6))
    assert core(root, ENV60_LAYER_KEYS) == []                                      # база проходит критерий 1, как прежде
    assert guard60(root) == [f"{ENV60_TASK}: запись {readme6} мертва: файл на дереве не отличается от базы"]
    root = _env60_copy(env60_pristine, tmp_path)
    (root / readme6).unlink()
    assert core(root, ENV60_LAYER_KEYS) == [f"П6: файл удалён: {readme6}"]
    assert guard60(root) == [f"{ENV60_TASK}: запись {readme6} мертва: файла на дереве нет"]


# ---------------------------------------------------------------- слой VIS-09c (л02: metadata.slideshow)

def test_vis09c_pinned_layer_guards(base, tmp_path):
    """VIS-09c, защита записи на настоящем дереве (критерий 1 с записью — test_inv_1_core_bytes_equal_base):
    (0) запись называет одну задачу VIS-09c и ровно л02 (в CORE_KEYS, не в ADR_CORE); 39 записей — 20 `slide` и
        19 `fragment`, ролей вне slide/subslide/fragment нет; на базе slideshow нет, на дереве помечены ровно
        записанные ячейки с зарегистрированными ролями;
    (1) защита зелёная, критерий 1 по л02 зелёный; нетронутая копия рабочего дерева л02 зелёная обоим;
    (2) детекторы на копиях рабочего дерева л02: мёртвая запись (slideshow снят), не та роль, лишняя разметка
        незарегистрированной ячейки, посторонний ключ metadata — красные защите и/или критерию 1; изменённый source
        записанной ячейки — красный критерию 1 (guard держит только metadata); `notes`/`skip` — красные."""
    key = "02"
    rel = _env42b_rel(base, key)
    assert VIS09C_KEYS == [key] and set(VIS09C_KEYS) <= set(CORE_KEYS) and not set(VIS09C_KEYS) & set(ADR_CORE)  # (0)
    assert {r["task"] for r in PINNED_EDITS_VIS09C.values()} == {VIS09C_TASK}
    assert len(PINNED_EDITS_VIS09C) == 39
    roles = [r["slideshow"]["slide_type"] for r in PINNED_EDITS_VIS09C.values()]
    assert roles.count("slide") == 20 and roles.count("fragment") == 19 and "subslide" not in roles
    assert all(r in VIS09C_SLIDE_TYPES for r in roles)
    assert {k for k, _ in PINNED_EDITS_VIS09C} == {key}
    b_nb, h_nb = _base_nb(base, rel), _head_nb(REPO, rel)
    assert all("slideshow" not in (c.get("metadata") or {}) for c in b_nb["cells"])
    marked = {}
    for i, c in enumerate(h_nb["cells"]):
        sw = (c.get("metadata") or {}).get("slideshow")
        if sw is not None:
            marked[_cell_id(c) or f"#{i}"] = sw
    expected_marked = {}
    for (_, rid), rec in PINNED_EDITS_VIS09C.items():
        f_rec = PINNED_EDITS_VIS09F["cells"].get((key, rid))
        krid = f_rec["id"] if f_rec is not None and f_rec.get("id") else rid   # VIS-09f: клетка #i получила metadata.id
        expected_marked[krid] = rec["slideshow"]
    for (_, rid), rec in PINNED_EDITS_VIS09F["cells"].items():
        if rec.get("slideshow") and (key, rid) not in PINNED_EDITS_VIS09C:
            expected_marked[rid] = {"slide_type": rec["slideshow"]}           # 3 метки fragment
    for cid, rec in _pinned_vis09f_new_cells(key).items():
        expected_marked[cid] = rec["metadata"]["slideshow"]                   # 2 новые части 02-1: slide
    for cid, rec in _pinned_vis20_new_cells(key).items():
        expected_marked[cid] = rec["metadata"]["slideshow"]                   # VIS-20: 9 новых fragment-ячеек
    for (_, rid), rec in PINNED_EDITS_VIS25["marks"].items():
        if rec.get("slideshow") is None:
            expected_marked.pop(rid, None)                                    # VIS-25: 15 меток снято
        else:
            expected_marked[rid] = rec["slideshow"]                           # VIS-25: 2 slide + 4 fragment
    for cid, rec in _pinned_vis25_new_cells(key).items():
        expected_marked[cid] = rec["metadata"]["slideshow"]                   # VIS-25: 22 новые ячейки
    # VIS-30: 24 оригинала восстановлены (slideshow снят), метки переехали на 23 клона vis30-02-t-*
    v30_orig = {rid for (_, rid) in PINNED_EDITS_VIS30["cells"]}
    for k in list(expected_marked):
        if k in v30_orig or (k.startswith('#') and ('c' + k[1:]) in v30_orig):
            expected_marked.pop(k, None)
    for cid, rec in _pinned_vis30_new_cells(key).items():
        expected_marked[cid] = rec["metadata"]["slideshow"]
    assert len(expected_marked) == 64
    assert marked == expected_marked
    assert _pinned_vis09c_layer_errors(base) == []                                                       # (1)
    assert core_files_errors(base, REPO, keys=[key]) == []

    folder = next((REPO / C1).glob("02*/"))

    def mutant(fn):
        root = tmp_path / f"vis09c-{mutant.n}"
        mutant.n += 1
        shutil.copytree(folder, root / _folder(base, key))
        p = _lec_nb(root, base, key)
        nb = _load(p)
        fn(nb)
        _save(p, nb)
        return root
    mutant.n = 0

    assert _pinned_vis09c_layer_errors(base, head=mutant(lambda nb: None)) == []
    assert core_files_errors(base, mutant(lambda nb: None), keys=[key]) == []

    def by_rid(nb, rid):
        return _pinned_cell(nb, rid)

    rid_md = "YDS4seyU6t9u"                                      # markdown-запись, роль slide (не VIS-30)
    rid_code = "iGIwYXzdEJtL"                                    # code-запись, роль fragment
    rid_pos = "#15"                                              # ячейка без id (c15), роль fragment
    rid_plain = "L1I-ZjVVpJYB"                                   # непомеченная markdown-ячейка
    assert rid_md in _by_cid(h_nb) and rid_code in _by_cid(h_nb) and rid_plain in _by_cid(h_nb)

    def drop_sw(nb):
        by_rid(nb, rid_md)["metadata"].pop("slideshow")

    def wrong_role(nb):
        by_rid(nb, rid_md)["metadata"]["slideshow"]["slide_type"] = "subslide"

    def notes_role(nb):
        by_rid(nb, rid_md)["metadata"]["slideshow"]["slide_type"] = "notes"

    def skip_role(nb):
        by_rid(nb, rid_pos)["metadata"]["slideshow"]["slide_type"] = "skip"

    def extra_meta(nb):
        by_rid(nb, rid_code)["metadata"]["tags"] = []

    def extra_cell_sw(nb):
        by_rid(nb, rid_plain)["metadata"]["slideshow"] = {"slide_type": "fragment"}

    def changed_source(nb):
        c = by_rid(nb, rid_md)
        c["source"] = [c["source"][0].rstrip("\n") + " слово\n"] + list(c["source"][1:])

    errs = _pinned_vis09c_layer_errors(base, head=mutant(drop_sw))                                     # (2)
    assert len(errs) == 1 and "мертва" in errs[0] and rid_md in errs[0], errs
    # VIS-30: rid_md не перекрыт VIS-30/VIS-25 — снятие метки даёт состояние базы, критерий 1 его допускает
    # (запись VIS-09c ловит «мертва» строкой выше)
    assert core_files_errors(base, mutant(drop_sw), keys=[key]) == []
    errs = _pinned_vis09c_layer_errors(base, head=mutant(wrong_role))
    assert len(errs) == 1 and "slideshow не совпадает" in errs[0], errs
    errs = core_files_errors(base, mutant(wrong_role), keys=[key])
    assert len(errs) == 1 and ("slideshow не совпадает" in errs[0] or "VIS-25" in errs[0]), errs
    for fn in (notes_role, skip_role):
        errs = _pinned_vis09c_layer_errors(base, head=mutant(fn))
        assert len(errs) == 1 and "slideshow не совпадает" in errs[0], (fn, errs)
        assert core_files_errors(base, mutant(fn), keys=[key]), fn           # notes/skip не допускаются
    errs = _pinned_vis09c_layer_errors(base, head=mutant(extra_meta))
    assert len(errs) == 1 and errs[0].endswith(": metadata изменён"), errs
    errs = core_files_errors(base, mutant(extra_meta), keys=[key])
    assert len(errs) == 1 and errs[0].endswith(": metadata изменён"), errs
    errs = _pinned_vis09c_layer_errors(base, head=mutant(extra_cell_sw))
    assert len(errs) == 1 and "незарегистрированная разметка metadata.slideshow" in errs[0], errs
    errs = core_files_errors(base, mutant(extra_cell_sw), keys=[key])
    assert len(errs) == 1 and errs[0].endswith(": metadata изменён"), errs
    errs = core_files_errors(base, mutant(changed_source), keys=[key])
    assert len(errs) == 1 and ("source изменён" in errs[0] or "VIS-25" in errs[0]), errs
    assert _pinned_vis09c_layer_errors(base, head=mutant(changed_source)) == []   # source держит критерий 1

    # правило metadata: база проходит (нетронутая копия), база + slideshow роли проходит, иное — красное.
    # VIS-30: берём запись VIS-09c, не перекрытую VIS-30 (YDS4seyU6t9u — slide; база AI-04 и дерево)
    b01, h01 = _by_cid(b_nb)["YDS4seyU6t9u"], _by_cid(h_nb)["YDS4seyU6t9u"]
    assert _metadata_errors("x", b01, h01, "slide") == [] and _metadata_errors("x", b01, b01, "slide") == []
    assert _metadata_errors("x", b01, h01, "fragment") == ["x: metadata изменён (slideshow не совпадает с зарегистрированным VIS-09c)"]
    assert _metadata_errors("x", b01, h01, None) == ["x: metadata изменён"]
    bad = json.loads(json.dumps(h01))
    bad["metadata"]["x"] = 1
    assert _metadata_errors("x", b01, bad, "slide") == ["x: metadata изменён"]
    bad = json.loads(json.dumps(h01))
    bad["metadata"].pop("slideshow")
    assert _metadata_errors("x", b01, bad, "slide") == []          # = база: нетронутая копия базы проходит критерий 1
    errs = _pinned_vis09c_layer_errors(base, head=mutant(drop_sw))
    assert len(errs) == 1 and "мертва" in errs[0]
    bad = json.loads(json.dumps(h01))
    bad["metadata"]["slideshow"] = {"slide_type": "slide", "x": 1}
    assert _metadata_errors("x", b01, bad, "slide") == ["x: metadata изменён (slideshow не совпадает с зарегистрированным VIS-09c)"]


# ---------------------------------------------------------------- слой VIS-09f (л02: metadata.id 15 ячеек, 3 метки, разбивка 02-1)

def test_vis09f_pinned_layer_guards(base, tmp_path):
    """VIS-09f (f2), защита записи PINNED_EDITS_VIS09F на настоящем дереве:
    (0) одна задача VIS-09f, занятие 02 (CORE_KEYS, не ADR_CORE), 19 существующих записей и 2 новые; VIS09C — 39
        записей (20 slide / 19 fragment) цел; роли VIS09F допустимы;
    (1) защита VIS09F/VIS09C/VIS08A/ENV-46/общая зелёные, критерий 1 по 02 зелёный; 3 метки fragment + 2 новые slide;
        новые ячейки — markdown с metadata {id, slideshow: slide}, без outputs/счётчика;
    (2) детекторы на копиях л02: удаление/подмена metadata.id, подмена source 02-1, лишние id/slideshow/metadata,
        снятие роли, пропажа/сдвиг/подмена metadata новой ячейки, новая ячейка без metadata.id — красные."""
    key = "02"
    rel = _env42b_rel(base, key)
    assert VIS09F_TASK == "VIS-09f" and VIS09F_KEYS == [key] and "02" in CORE_KEYS and "02" not in ADR_CORE
    assert {r["task"] for r in [*PINNED_EDITS_VIS09F["cells"].values(), *PINNED_EDITS_VIS09F["new"].values()]} == {VIS09F_TASK}
    assert len(PINNED_EDITS_VIS09F["cells"]) == 19 and len(PINNED_EDITS_VIS09F["new"]) == 2
    assert {k for k, _ in PINNED_EDITS_VIS09F["cells"]} == {key}
    assert {k for k, _ in PINNED_EDITS_VIS09F["new"]} == {key}
    assert len(PINNED_EDITS_VIS09C) == 39
    roles = [r["slideshow"]["slide_type"] for r in PINNED_EDITS_VIS09C.values()]
    assert roles.count("slide") == 20 and roles.count("fragment") == 19
    assert {"uXne4pn7mQgA-2", "uXne4pn7mQgA-3", "b10d-estimate-res-md-2"} <= INSERTED_CELL_IDS
    assert _pinned_vis09f_layer_errors(base) == [] and _pinned_vis09c_layer_errors(base) == []
    assert core_files_errors(base, REPO, keys=[key]) == []
    assert _pinned_vis08a_layer_errors(base, keys=[key]) == []
    assert _pinned46_layer_errors(base) == []
    b_nb, h_nb = _base_nb(base, rel), _head_nb(REPO, rel)
    new = _pinned_vis09f_new_cells(key)
    assert set(new) == {"uXne4pn7mQgA-2", "uXne4pn7mQgA-3"}
    # VIS-30: uXne4pn7mQgA-2/-3 — восстановленные оригиналы (metadata {id}, slideshow снят), тезисы — в клонах
    for cid, rec in new.items():
        h = next(c for c in h_nb["cells"] if _cell_id(c) == cid)
        assert h["cell_type"] == "markdown"
        assert h["metadata"] == {"id": cid}
        assert set(h) == {"cell_type", "metadata", "source"}
        assert _sha256(_src(h).encode("utf-8")) == PINNED_EDITS_VIS30["cells"][(key, cid)]["sha256"]
        clone = next(c for c in h_nb["cells"] if _cell_id(c) == "vis30-02-t-" + cid)
        assert clone["metadata"]["slideshow"].get("only") is True
        assert _sha256(_src(clone).encode("utf-8")) in (rec["sha256"], _vis20_cell_sha(key, cid),
                                                        _vis22_cell_sha(key, cid), _vis25_cell_sha(key, cid),
                                                        PINNED_EDITS_VIS30["new"][(key, "vis30-02-t-" + cid)]["sha256"])
    ids = [x for x in (_cell_id(c) for c in h_nb["cells"]) if x]
    assert len(ids) == len(set(ids)), "дубли id в 02"
    # 3 метки fragment существующих ячеек: ux2SehMCKRT6 — на месте; ZM2mdk8vdkwn/0TbNDT6sd4LV — VIS-30: на клонах
    c = next(x for x in h_nb["cells"] if _cell_id(x) == "ux2SehMCKRT6")
    assert (c.get("metadata") or {}).get("slideshow") == {"slide_type": "fragment"}
    for cid in ("ZM2mdk8vdkwn", "0TbNDT6sd4LV"):
        clone = next(x for x in h_nb["cells"] if _cell_id(x) == "vis30-02-t-" + cid)
        assert (clone.get("metadata") or {}).get("slideshow") == {"slide_type": "fragment", "only": True}, cid

    folder = next((REPO / C1).glob("02*/"))

    def mutant(fn):
        root = tmp_path / f"vis09f-{mutant.n}"
        mutant.n += 1
        shutil.copytree(folder, root / _folder(base, key))
        p = _lec_nb(root, base, key)
        nb = _load(p)
        fn(nb)
        _save(p, nb)
        return root
    mutant.n = 0

    assert _pinned_vis09f_layer_errors(base, head=mutant(lambda nb: None)) == []
    assert core_files_errors(base, mutant(lambda nb: None), keys=[key]) == []

    def by_rid(nb, rid):
        return _pinned_cell(nb, rid, key)

    def by_cid(nb, cid):
        return next(c for c in nb["cells"] if _cell_id(c) == cid)

    def drop_id(nb):
        by_rid(nb, "#15")["metadata"].pop("id")

    def wrong_id(nb):
        by_rid(nb, "#15")["metadata"]["id"] = "c99"

    def drop_id_100(nb):
        by_rid(nb, "#100")["metadata"].pop("id")

    def change_source(nb):
        c = by_rid(nb, "uXne4pn7mQgA")
        c["source"] = [c["source"][0].rstrip("\n") + " слово\n"] + list(c["source"][1:])

    def drop_new(nb):
        cid = "uXne4pn7mQgA-2"
        nb["cells"] = [c for c in nb["cells"] if _cell_id(c) != cid]

    def swap_new(nb):
        i = next(i for i, c in enumerate(nb["cells"]) if _cell_id(c) == "uXne4pn7mQgA-2")
        j = next(j for j, c in enumerate(nb["cells"]) if _cell_id(c) == "uXne4pn7mQgA-3")
        nb["cells"][i], nb["cells"][j] = nb["cells"][j], nb["cells"][i]

    def new_bad_meta(nb):
        by_cid(nb, "uXne4pn7mQgA-2")["metadata"]["slideshow"] = {"slide_type": "slide"}

    def new_no_id(nb):
        c = by_cid(nb, "uXne4pn7mQgA-2")
        c["metadata"].pop("id")
        c["metadata"]["slideshow"] = {"slide_type": "slide"}

    def new_changed_src(nb):
        c = by_cid(nb, "uXne4pn7mQgA-3")
        c["source"] = [c["source"][0].rstrip("\n") + "!\n"] + list(c["source"][1:])

    def new_outputs(nb):
        by_cid(nb, "uXne4pn7mQgA-3")["outputs"] = []

    def extra_sw(nb):
        c = by_cid(nb, "L1I-ZjVVpJYB")
        c["metadata"]["slideshow"] = {"slide_type": "fragment"}

    def extra_id(nb):
        c = nb["cells"][1]                                            # база: ячейка 1 без id
        c.setdefault("metadata", {})["id"] = "c1"

    def extra_meta_key(nb):
        by_rid(nb, "#6")["metadata"]["tags"] = []

    def drop_role(nb):
        by_rid(nb, "#15")["metadata"].pop("slideshow")

    def drop_new_slide(nb):
        by_cid(nb, "uXne4pn7mQgA-2")["metadata"]["slideshow"] = {"slide_type": "notes"}

    def drop_role_ux2(nb):
        by_cid(nb, "ux2SehMCKRT6")["metadata"].pop("slideshow")

    # VIS-30: метки ZM2mdk8vdkwn/0TbNDT6sd4LV переехали на клоны vis30-02-t-*; снятие роли клона ловит слой VIS-30
    def drop_role_zm2(nb):
        by_cid(nb, "vis30-02-t-ZM2mdk8vdkwn")["metadata"].pop("slideshow")

    def drop_role_0tb(nb):
        by_cid(nb, "vis30-02-t-0TbNDT6sd4LV")["metadata"].pop("slideshow")

    for fn in (drop_id, wrong_id, drop_id_100, change_source, drop_new, swap_new, new_bad_meta, new_no_id,
               new_changed_src, new_outputs, extra_sw, extra_id, extra_meta_key, drop_role, drop_new_slide):
        root = mutant(fn)
        errs = (_pinned_vis09f_layer_errors(base, head=root) or _pinned_vis25_layer_errors(base, head=root)
                or _pinned_vis30_layer_errors(base, head=root))
        assert errs, f"VIS-09f: мутант {fn.__name__} не пойман защитой слоя"
        assert core_files_errors(base, root, keys=[key]), f"VIS-09f: мутант {fn.__name__} не пойман критерием 1"
    # VIS-09f: снятие роли у трёх VIS09F-only записей без id/sha (metadata == база) — красное защите слоя;
    # критерий 1 при этом видит нетронутую копию базы и зелёный (допуск базы в _metadata_errors не ломаем)
    root = mutant(drop_role_ux2)
    errs = _pinned_vis09f_layer_errors(base, head=root)
    assert errs and any("мертва" in e for e in errs), (drop_role_ux2.__name__, errs)
    assert core_files_errors(base, root, keys=[key]) == [], drop_role_ux2.__name__
    for fn in (drop_role_zm2, drop_role_0tb):
        root = mutant(fn)
        errs = _pinned_vis30_layer_errors(base, head=root)
        assert errs, (fn.__name__, errs)
        assert core_files_errors(base, root, keys=[key]), fn.__name__
    # старая защита VIS09C/VIS08A/ENV-46 на своих мутантах по-прежнему красная (не перекрытые VIS-30 ячейки)
    root = mutant(lambda nb: by_rid(nb, "iGIwYXzdEJtL")["metadata"].pop("slideshow"))
    assert _pinned_vis09c_layer_errors(base, head=root)
    root = mutant(lambda nb: by_rid(nb, "#6").update(
        source=[by_rid(nb, "#6")["source"][0].rstrip("\n") + " слово\n"] + list(by_rid(nb, "#6")["source"][1:])))
    assert _pinned_vis08a_layer_errors(base, head=root, keys=[key])


def test_neg_vis09f_pinned_detectors(base, tmp_path):
    """VIS-09f, детекторы слоя на копиях л02: нетронутая копия зелёная всеми защитами; один символ в 02-1, новый id
    у непомеченной ячейки и удаление роли — красные; запись мертва при возврате 02-1 к базе."""
    key = "02"
    folder = next((REPO / C1).glob("02*/"))
    root = tmp_path / "vis09f-clean"
    shutil.copytree(folder, root / _folder(base, key))
    assert _pinned_vis09f_layer_errors(base, head=root) == []
    assert _pinned_vis09c_layer_errors(base, head=root) == []
    assert core_files_errors(base, root, keys=[key]) == []

    def mutate(fn, name):
        r = tmp_path / name
        shutil.copytree(folder, r / _folder(base, key))
        p = _lec_nb(r, base, key)
        nb = _load(p)
        fn(nb)
        _save(p, nb)
        return r

    # возврат 02-1 к базовому source: запись VIS-09F мертва (нет sha) — красная слоем и критерием 1
    b_nb = _base_nb(base, _env42b_rel(base, key))
    def restore_uXne(nb):
        c = _pinned_cell(nb, "uXne4pn7mQgA", key)
        c["source"] = json.loads(json.dumps(b_nb["cells"][5]["source"]))
    r = mutate(restore_uXne, "restore-uxne")
    errs = _pinned_vis09f_layer_errors(base, head=r)
    assert any("uXne4pn7mQgA" in e and "sha256" in e for e in errs), errs
    assert core_files_errors(base, r, keys=[key]) == []   # нетронутая копия базы проходит критерий 1, как прежде
    # metadata.id у нетронутой ячейки (не из записи) — красная и слоем, и критерием 1
    def id_unrecorded(nb):
        c = nb["cells"][1]
        c.setdefault("metadata", {})["id"] = "c1"
    r = mutate(id_unrecorded, "id-unrecorded")
    assert any("metadata" in e for e in _pinned_vis09f_layer_errors(base, head=r))
    assert core_files_errors(base, r, keys=[key])
    # лишний ключ metadata у записанной ячейки — красный
    def tags(nb):
        _pinned_cell(nb, "#39", key)["metadata"]["tags"] = ["x"]
    r = mutate(tags, "tags")
    assert any("metadata" in e for e in _pinned_vis09f_layer_errors(base, head=r))
    assert core_files_errors(base, r, keys=[key])


# ---------------------------------------------------------------- слой VIS-08a (01/02/04/05: interact->архетипы, дубли, GIF, base64, перекраска D4)

def _vis08a_root(base: str, tmp_path: Path, key: str, rev: str = "HEAD") -> Path:
    root = Path(tempfile.mkdtemp(dir=tmp_path, prefix=f"vis08a-{key}-"))
    _lec_copy(root, base, rev, key)
    return root


def _vis08a_mutated(base: str, tmp_path: Path, key: str, fn, rev: str = "HEAD") -> Path:
    root = _vis08a_root(base, tmp_path, key, rev)
    p = _lec_nb(root, base, key)
    nb = _load(p)
    fn(nb)
    _save(p, nb)
    return root


def test_vis08a_pinned_layer_guards(base, tmp_path):
    """VIS-08a, защита записи PINNED_EDITS_VIS08A на настоящем дереве (критерий 1 с записью — test_inv_1_core_bytes_equal_base):
    (0) запись называет одну задачу VIS-08a, занятия ровно 01/02/04/05 (в CORE_KEYS, вне ядра ADR 0036), ключи записей
        уникальны, записи старых слоёв не переписаны;
    (1) запись ожидает свой коммит и зарегистрировала ровно его состояние (`_pinned_vis08a_layer_errors`);
    (2) запись живая: на дереве изменённые ячейки совпадают по sha256, удалённых ячеек нет, новые файлы assets/
        есть и совпадают, на базе их нет;
    (3) критерий 1 по четырём занятиям зелёный; нетронутые копии базы проходят критерий 1, как прежде;
    (4) детекторы (копии папок): правка записанной ячейки, возврат удалённой, подмена/пропажа/лишний файл
        assets/ — красные (критерий 1 и/или защита записи)."""
    assert VIS08A_KEYS == ["01", "02", "04", "05"]
    recs = [*PINNED_EDITS_VIS08A["cells"].values(), *PINNED_EDITS_VIS08A["deleted"].values(),
            *PINNED_EDITS_VIS08A["files"].values()]
    assert {r["task"] for r in recs} == {VIS08A_TASK}
    assert not set(VIS08A_KEYS) & set(ADR_CORE) and set(VIS08A_KEYS) <= set(CORE_KEYS)
    # пересечение с записями прошлых слоёв — осознанная цепочка (ENV-43/ENV-46/ENV-58a/ENV-42a), не пересекаемся
    # только с записями отступов и уровней заголовков (их правок VIS-08a не делает)
    assert not set(PINNED_EDITS_VIS08A["cells"]) & (set(INDENT_EDITS) | set(HEADING_EDITS))
    assert _pinned_vis08a_layer_errors(base) == []
    assert core_files_errors(base, REPO, keys=VIS08A_KEYS) == []
    for key in VIS08A_KEYS:
        rel = _env42b_rel(base, key)
        h_nb, b_nb = _head_nb(REPO, rel), _base_nb(base, rel)
        assert _pinned_vis08a_deleted_errors(f"{key}: lecture.ipynb", key, b_nb, h_nb, rel) == []
        proj = _base_pos_cells(h_nb, key)
        assert len(proj) == len(b_nb["cells"])
        for rid, rec in sorted(_pinned_vis08a_cells(key).items()):
            h = _pinned_cell(h_nb, rid, key)
            assert h is not None and _sha256(_src(h).encode("utf-8")) in (
                rec["sha256"], _vis20_cell_sha(key, rid), _vis22_cell_sha(key, rid),
                _vis25_cell_sha(key, rid), _vis24_cell_sha(key, rid),
                _visgif01_cell_sha(key, rid)), (key, rid)
        root = _vis08a_root(base, tmp_path, key, rev=base)
        assert core_files_errors(base, root, keys=[key]) == [], key       # нетронутая копия базы
    # детекторы на копиях л02 (HEAD): правка записанной interact-ячейки и возврат удалённой
    rel02 = _env42b_rel(base, "02")
    b02 = _base_nb(base, rel02)

    def touch_registered(nb):
        _env42b_append(_pinned_cell(nb, "#40", "02"), "# правка вне записи\n")

    root = _vis08a_mutated(base, tmp_path, "02", touch_registered)
    errs = core_files_errors(base, root, keys=["02"])
    assert errs and any("source" in e for e in errs), errs
    errs = _pinned_vis08a_layer_errors(base, head=root, keys=["02"])
    assert any("source на дереве не совпадает с зарегистрированным VIS-08a (sha256)" in e for e in errs), errs

    def restore_deleted(nb):
        # VIS-30: клоны сдвинули raw-индекс; восстанавливаем удалённую #41 на её базовое место — перед ячейкой,
        # стоящей сейчас на базовой позиции 41 после изъятия INSERTED_CELL_IDS (раньше это был raw-индекс 61)
        kept = [i for i, c in enumerate(nb["cells"]) if _cell_id(c) not in INSERTED_CELL_IDS]
        nb["cells"].insert(kept[41], json.loads(json.dumps(b02["cells"][41])))

    root = _vis08a_mutated(base, tmp_path, "02", restore_deleted)
    errs = _pinned_vis08a_layer_errors(base, head=root, keys=["02"])
    assert any("удалена записью VIS-08a, но на дереве присутствует" in e or "мертва" in e for e in errs), errs
    # файлы assets/: подмена, пропажа, лишний файл
    folder02 = _folder(base, "02")
    root = _vis08a_root(base, tmp_path, "02")
    target = root / folder02 / "assets" / "l02_power_n.png"
    target.write_bytes(target.read_bytes() + b"x")
    errs = core_files_errors(base, root, keys=["02"])
    assert any("не совпадает с зарегистрированным VIS-08a (sha256)" in e for e in errs), errs
    assert any("sha256 на дереве не совпадает" in e for e in _pinned_vis08a_layer_errors(base, head=root, keys=["02"]))
    root = _vis08a_root(base, tmp_path, "01")
    (root / _folder(base, "01") / "assets" / "l01_bootstrap-dark.png").unlink()
    assert _pinned_vis08a_layer_errors(base, head=root, keys=["01"]) == [
        "01: запись assets/l01_bootstrap-dark.png (VIS-08a) мертва: файла на дереве нет"]
    root = _vis08a_mutated(base, tmp_path, "02", lambda nb: None)
    (root / folder02 / "assets" / "l02_extra.png").write_bytes(b"x")
    assert core_files_errors(base, root, keys=["02"]) == [f"02: новый файл: {folder02}/assets/l02_extra.png"]


def test_neg_vis08a_pinned_detectors(base, tmp_path):
    """VIS-08a, детекторы защиты записи на копиях занятий: один символ в записанной ячейке → красный по sha256
    записей старого и нового слоя; удалённая ячейка, возвращённая на место, ловится защитой записи; файл assets/
    с иным содержимым и лишний файл — красные критерию 1; нетронутая копия HEAD зелёная."""
    for key in VIS08A_KEYS:
        root = _vis08a_root(base, tmp_path, key)
        assert core_files_errors(base, root, keys=[key]) == [], key
        assert _pinned_vis08a_layer_errors(base, head=root, keys=[key]) == [], key

    def flip04(nb):
        _env42b_append(_pinned_cell(nb, "#16", "04"), "# чужая строка\n")

    root = _vis08a_mutated(base, tmp_path, "04", flip04)
    errs = core_files_errors(base, root, keys=["04"])
    assert errs, errs
    errs = _pinned_vis08a_layer_errors(base, head=root, keys=["04"])
    assert any("source на дереве не совпадает с зарегистрированным VIS-08a (sha256)" in e for e in errs), errs
    # удалённая ячейка возвращена с иным содержимым: критерий 1 и защита — красные
    b04 = _base_nb(base, _env42b_rel(base, "04"))

    def bring_back_changed(nb):
        cell = json.loads(json.dumps(b04["cells"][14]))
        _env42b_append(cell, "# изменённая\n")
        nb["cells"].insert(14, cell)

    root = _vis08a_mutated(base, tmp_path, "04", bring_back_changed)
    assert core_files_errors(base, root, keys=["04"]) != []
    assert _pinned_vis08a_layer_errors(base, head=root, keys=["04"]) != []

def _load_module_copy():
    """Свежая копия модуля (для детекторов защиты слоя: мутации записей в памяти)."""
    import importlib.util as _ilu
    sp = _ilu.spec_from_file_location("ai_core_vis20_copy", str(Path(__file__).resolve()))
    mod = _ilu.module_from_spec(sp)
    sp.loader.exec_module(mod)
    return mod


# ---------------------------------------------------------------- слой VIS-17 (л06: плотная фигура при кегле 13,0)

def test_vis17_pinned_layer_guards(base):
    """VIS-17 (specs/VIS-17.md, Т.7): запись PINNED_EDITS_VIS17 — одна ячейка ядра 06 (l06-design-plane, sha нового
    source); слой VIS-07 принимает sha VIS-17 для этой ячейки; критерий 1 по 06 зелёный; детекторы: подмена sha
    записи, возврат/подмена source, лишняя ячейка, подмена execution_count, снятие записи VIS-17 — красные."""
    import copy
    assert VIS17_TASK == "VIS-17" and VIS17_KEYS == ["06"]
    assert len(PINNED_EDITS_VIS17) == 1 and ("06", "l06-design-plane") in PINNED_EDITS_VIS17
    rec = PINNED_EDITS_VIS17[("06", "l06-design-plane")]
    assert rec["task"] == VIS17_TASK and len(rec["sha256"]) == 64
    assert "06" in CORE_KEYS and "06" not in ADR_CORE
    assert _pinned_vis17_layer_errors(base) == []
    assert _pinned_vis07_layer_errors(base) == []
    assert core_files_errors(base, REPO, keys=VIS17_KEYS) == []
    rel = f"{_folder(base, '06')}/lecture.ipynb"
    h_nb = _head_nb(REPO, rel)
    # возврат/подмена source — красный
    mut = copy.deepcopy(h_nb)
    c = next(c for c in mut["cells"] if _cell_id(c) == "l06-design-plane")
    c["source"] = ["print('старое')\n"]
    assert _pinned_vis17_layer_errors(base, late_nb=mut), "подмена source не поймана"
    # источник равен состоянию VIS-07 — запись мертва
    mut = copy.deepcopy(h_nb)
    c = next(c for c in mut["cells"] if _cell_id(c) == "l06-design-plane")
    rec07 = PINNED_EDITS_VIS07[("06", "l06-design-plane")]
    c["source"] = ["x = 1  # мутант\n"]
    ai_mut = _load_module_copy()
    ai_mut.PINNED_EDITS_VIS07[("06", "l06-design-plane")]["sha256"] = ai_mut._sha256(
        _src(c).encode("utf-8"))
    assert ai_mut._pinned_vis17_layer_errors(base, late_nb=mut), "равенство source состоянию VIS-07 не поймано"
    assert rec07["sha256"] != rec["sha256"]
    # лишняя (вторая) ячейка с тем же id — красный
    mut = copy.deepcopy(h_nb)
    dup = copy.deepcopy(next(c for c in mut["cells"] if _cell_id(c) == "l06-design-plane"))
    mut["cells"].append(dup)
    assert _pinned_vis17_layer_errors(base, late_nb=mut), "лишняя ячейка не поймана"
    # подмена execution_count — красный
    mut = copy.deepcopy(h_nb)
    c = next(c for c in mut["cells"] if _cell_id(c) == "l06-design-plane")
    c["execution_count"] = 7
    assert _pinned_vis17_layer_errors(base, late_nb=mut), "подмена execution_count не поймана"
    # подмена sha записи — красный
    ai2 = _load_module_copy()
    ai2.PINNED_EDITS_VIS17[("06", "l06-design-plane")]["sha256"] = "0" * 64
    assert ai2._pinned_vis17_layer_errors(base), "подмена sha записи не поймана"
    # снятие записи VIS-17: слой VIS-07 больше не принимает sha VIS-17
    ai3 = _load_module_copy()
    ai3.PINNED_EDITS_VIS17.pop(("06", "l06-design-plane"))
    assert ai3._pinned_vis17_layer_errors(base), "снятие записи VIS-17 не поймано"
    assert ai3._pinned_vis07_layer_errors(base), "VIS-07 без VIS-17 не должен принимать новый source"


# ---------------------------------------------------------------- слой VIS-20 (л02: переделка колоды)

def test_vis20_pinned_layer_guards(base, tmp_path):
    """VIS-20 (specs/VIS-20.md §5, §9, §10 VIS-171): запись 14 изменённых + 9 новых ячеек 02, INSERTED_CELL_IDS +9,
    VIS09C/VIS09F/VIS08A зелёные с VIS20-состоянием, критерий 1 по 02 зелёный, 16 вне ядра; детекторы: подмена sha,
    пропажа/перестановка новой ячейки, лишняя метка, возврат source базы, снятие слоя — красные."""
    import copy
    assert VIS20_TASK == "VIS-20" and VIS20_KEYS == ["02"]
    recs = [*PINNED_EDITS_VIS20["cells"].values(), *PINNED_EDITS_VIS20["new"].values()]
    assert {r["task"] for r in recs} == {VIS20_TASK}
    assert len(PINNED_EDITS_VIS20["cells"]) == 14 and len(PINNED_EDITS_VIS20["new"]) == 9
    assert {cid for _, cid in PINNED_EDITS_VIS20["new"]} <= INSERTED_CELL_IDS
    assert len(PINNED_EDITS_VIS09C) == 39 and len(PINNED_EDITS_VIS09F["cells"]) == 19 \
        and len(PINNED_EDITS_VIS09F["new"]) == 2
    assert "02" in CORE_KEYS and "02" not in ADR_CORE
    assert "16" not in CORE_KEYS and "16" not in ADR_CORE
    assert _pinned_vis20_layer_errors(base) == []
    assert _pinned_vis09c_layer_errors(base) == []
    assert _pinned_vis09f_layer_errors(base) == []
    assert _pinned_vis08a_layer_errors(base) == []
    assert core_files_errors(base, REPO, keys=["02"]) == []
    # --- детекторы (мутанты в памяти)
    rel = f"{_folder(base, '02')}/lecture.ipynb"
    h_nb = _head_nb(REPO, rel)

    mut = copy.deepcopy(h_nb)
    c = next(c for c in mut["cells"] if _cell_id(c) == "vis20-02-pipeline-plan")
    c["source"].append(" ")
    assert _pinned_vis20_layer_errors(base, late_nb=mut), "подмена source новой ячейки не поймана"

    mut = copy.deepcopy(h_nb)
    cells = mut["cells"]
    i = next(k for k, c in enumerate(cells) if _cell_id(c) == "vis20-02-pipeline-plan")
    cell = cells.pop(i)
    cells.insert(0, cell)
    assert _pinned_vis20_layer_errors(base, late_nb=mut), "перестановка новой ячейки не поймана"

    mut = copy.deepcopy(h_nb)
    mut["cells"] = [c for c in mut["cells"] if _cell_id(c) != "vis20-02-metrics-plan"]
    assert _pinned_vis20_layer_errors(base, late_nb=mut), "пропажа новой ячейки не поймана"

    mut = copy.deepcopy(h_nb)
    c = next(c for c in mut["cells"] if _cell_id(c) == "vis20-02-test-goals")
    c["metadata"]["slideshow"] = {"slide_type": "slide"}   # VIS-25 снял метку; любая метка — лишняя
    assert _pinned_vis20_layer_errors(base, late_nb=mut), "лишняя метка новой ячейки не поймана"

    mut = copy.deepcopy(h_nb)
    c = next(c for c in mut["cells"] if _cell_id(c) == "vis20-02-test-direction")
    c["metadata"]["slideshow"] = {"slide_type": "slide"}
    assert _pinned_vis20_layer_errors(base, late_nb=mut), "лишняя метка существующей ячейки не поймана"

    mut = copy.deepcopy(h_nb)
    c = next(c for c in mut["cells"] if _cell_id(c) == "uXne4pn7mQgA-3")
    c["source"] = ["**Идеальное тестирование**\n"]
    assert (_pinned_vis20_layer_errors(base, late_nb=mut) or _pinned_vis25_layer_errors(base, late_nb=mut)
            or _pinned_vis30_layer_errors(base, late_nb=mut)), "возврат source базы не пойман"

    ai2 = _load_module_copy()
    ai2.PINNED_EDITS_VIS20["cells"][("02", "ux2SehMCKRT6")]["sha256"] = "0" * 64
    assert ai2._pinned_vis20_layer_errors(base), "подмена sha записи не поймана"
    ai3 = _load_module_copy()
    ai3.PINNED_EDITS_VIS20["new"].pop(("02", "vis20-02-ttest-lead"))
    assert ai3._pinned_vis20_layer_errors(base), "снятие записи новой ячейки не поймано"


def test_vis20_pinned_detectors(base):
    """VIS-20, детекторы защиты: подмена якоря/метаданных/sha в записи — красные."""
    import copy
    rel = f"{_folder(base, '02')}/lecture.ipynb"
    h_nb = _head_nb(REPO, rel)
    mut = copy.deepcopy(h_nb)
    cells = mut["cells"]
    # якорь: новая ячейка после неверного якоря
    i = next(k for k, c in enumerate(cells) if _cell_id(c) == "vis20-02-mw-lead")
    c = cells.pop(i)
    cells.insert(0, c)
    assert _pinned_vis20_layer_errors(base, late_nb=mut), "якорь не проверяется"
    ai2 = _load_module_copy()
    ai2.PINNED_EDITS_VIS20["new"][("02", "vis20-02-pipeline-plan")]["after"] = "mvArOYEezZwu"
    assert ai2._pinned_vis20_layer_errors(base), "подмена якоря записи не поймана"
    ai3 = _load_module_copy()
    # VIS-30: vis20-02-metrics-plan — оригинал, его запись уступает VIS-30; берём не перекрытую новую ячейку VIS-20
    # VIS-25 снял метки у части VIS-20-new (want_meta там = {id}); берём vis20-02-pipeline-plan без записи VIS-25 marks
    ai3.PINNED_EDITS_VIS20["new"][("02", "vis20-02-pipeline-plan")]["metadata"]["slideshow"] = {"slide_type": "slide"}
    assert ai3._pinned_vis20_layer_errors(base), "подмена metadata записи не поймана"




def test_vis22_pinned_layer_guards(base, tmp_path):
    """VIS-22 (specs/VIS-22.md, Т.4/§5 VIS-182): запись 11 изменённых ячеек 02/16 (план 02-0/16-0 и размещение легенд
    02: 34/57/65/75/83/91/111, 16: 63/81), новых ячеек нет; счётчики VIS09C/VIS09F/VIS08A/VIS20/VIS17 прежние; слои
    VIS09C/VIS09F/VIS08A/VIS20/VIS17/VIS22 и критерий 1 по 02 зелёные; детекторы: возврат source плана/легенд, пропажа
    ячейки, подмена sha, лишняя новая ячейка, смена задачи — красные."""
    import copy
    assert VIS22_TASK == "VIS-22" and VIS22_KEYS == ["02", "16"]
    recs = list(PINNED_EDITS_VIS22["cells"].values())
    assert {r["task"] for r in recs} == {VIS22_TASK}
    assert len(PINNED_EDITS_VIS22["cells"]) == 12 and not PINNED_EDITS_VIS22["new"]
    assert ("02", "#0") in PINNED_EDITS_VIS22["cells"] and ("16", "gen000") in PINNED_EDITS_VIS22["cells"]
    assert {"6Ef-yx3Tjbls", "uDE0R3oOeeMP", "iGIwYXzdEJtL", "JNAjYPDtFpqr", "wSztvHafQ2z0", "Cqjv9hNrZXpa",
            "c100"} <= {cid for (k, cid) in PINNED_EDITS_VIS22["cells"] if k == "02"}
    assert {"gen000", "gen048", "gen046", "b10d-funnel"} <= {cid for (k, cid) in PINNED_EDITS_VIS22["cells"] if k == "16"}
    assert len(PINNED_EDITS_VIS09C) == 39 and len(PINNED_EDITS_VIS09F["cells"]) == 19 \
        and len(PINNED_EDITS_VIS09F["new"]) == 2
    assert len(PINNED_EDITS_VIS20["cells"]) == 14 and len(PINNED_EDITS_VIS20["new"]) == 9
    assert len(PINNED_EDITS_VIS08A["cells"]) == 46 and len(PINNED_EDITS_VIS17) == 1
    assert "02" in CORE_KEYS and "16" not in CORE_KEYS and "16" not in ADR_CORE
    assert _pinned_vis22_layer_errors(base) == []
    assert _pinned_vis20_layer_errors(base) == [] and _pinned_vis17_layer_errors(base) == []
    assert _pinned_vis09c_layer_errors(base) == [] and _pinned_vis09f_layer_errors(base) == []
    assert _pinned_vis08a_layer_errors(base) == [] and _pinned46_layer_errors(base) == []
    assert core_files_errors(base, REPO, keys=["02"]) == []
    # --- детекторы (мутанты в памяти)
    rel02 = f"{_folder(base, '02')}/lecture.ipynb"
    h02 = _head_nb(REPO, rel02)
    rel16 = f"{_folder(base, '16')}/lecture.ipynb"
    h16 = _head_nb(REPO, rel16)

    # VIS-30: #0 (c0) перекрыт VIS-30 (оригинал восстановлен к базе — валидирует слой VIS-30); для детектора
    # слоя VIS-22 берём не перекрытую записанную ячейку uDE0R3oOeeMP
    mut = copy.deepcopy(h02)
    c = next(x for x in mut["cells"] if _cell_id(x) == "uDE0R3oOeeMP")
    c["source"] = [c["source"][0] + " # мутант\n"] + list(c["source"][1:])
    errs = _pinned_vis22_layer_errors(base, late_nb={"02": mut})
    assert errs and any("uDE0R3oOeeMP" in e for e in errs), errs
    mut = copy.deepcopy(h02)
    mut["cells"][0]["source"] = ["# 02. Введение в тестирование гипотез и дизайн A/B\n",
                                 "\n", "1. Идеальное тестирование.\n"]
    assert _pinned_vis30_layer_errors(base, late_nb={"02": mut}), "подмена source #0 не поймана VIS-30"

    mut = copy.deepcopy(h02)
    c = next(x for x in mut["cells"] if _cell_id(x) == "JNAjYPDtFpqr")
    c["source"] = [ln.replace("bbox_to_anchor=(0.5, -0.52)", "bbox_to_anchor=(0.5, 0.98)") for ln in c["source"]]
    errs = _pinned_vis22_layer_errors(base, late_nb={"02": mut})
    assert errs and any("JNAjYPDtFpqr" in e for e in errs), errs
    # VIS-24: возврат source χ²-ячейки к VIS-22 → красный слой VIS-24 (sha не совпадает)
    assert _pinned_vis24_layer_errors(base) == []
    mut24 = copy.deepcopy(h02)
    c24 = next(x for x in mut24["cells"] if _cell_id(x) == "JNAjYPDtFpqr")
    c24["source"] = [ln.replace("figsize=(21.5, 6)", "figsize=(20, 6)") for ln in c24["source"]]
    assert _pinned_vis24_layer_errors(base, late_nb={"02": mut24}), "возврат source VIS-24 не пойман"

    mut = copy.deepcopy(h16)
    c = next(x for x in mut["cells"] if _cell_id(x) == "gen046")
    c["source"] = [ln.replace("bbox_to_anchor=(0.5, -0.36)", "bbox_to_anchor=(0.5, 0.98)") for ln in c["source"]]
    errs = _pinned_vis22_layer_errors(base, late_nb={"16": mut})
    assert errs and any("gen046" in e for e in errs), errs

    mut = copy.deepcopy(h02)
    mut["cells"] = [c for c in mut["cells"] if _cell_id(c) != "Cqjv9hNrZXpa"]
    errs = _pinned_vis22_layer_errors(base, late_nb={"02": mut})
    assert errs and any("Cqjv9hNrZXpa" in e for e in errs), errs

    ai2 = _load_module_copy()
    ai2.PINNED_EDITS_VIS22["cells"][("02", "c100")]["sha256"] = "0" * 64
    assert ai2._pinned_vis22_layer_errors(base), "подмена sha записи VIS-22 не поймана"
    ai3 = _load_module_copy()
    ai3.PINNED_EDITS_VIS22["new"][("02", "vis22-extra")] = {"task": VIS22_TASK}
    assert ai3._pinned_vis22_layer_errors(base), "лишняя новая ячейка VIS-22 не поймана"
    ai4 = _load_module_copy()
    ai4.PINNED_EDITS_VIS22["cells"][("16", "gen000")]["task"] = "VIS-99"
    assert ai4._pinned_vis22_layer_errors(base), "чужая задача в записи VIS-22 не поймана"


def test_vis25_pinned_layer_guards(base):
    """VIS-25 (specs/VIS-25.md, Т.4/§3.4): запись 24 переписанных md-ячеек, 21 метки (2 slide, 4 fragment, 15 снятых)
    и 22 новых ячеек (16 md + 6 code); новые id в INSERTED_CELL_IDS; счётчики старших слоёв прежние; критерий 1 по 02
    и слои VIS09C/VIS09F/VIS08A/VIS20/VIS22/VIS17/ENV-43 зелёные; детекторы: возврат метки, снятие метки, чужой sha,
    удаление id из INSERTED_CELL_IDS, пропажа/подмена новой ячейки, чужая задача — красные."""
    import copy
    assert VIS25_TASK == "VIS-25" and VIS25_KEYS == ["02"]
    # VIS-30 ре-бейзлайн: 24 переписанных оригинала вернулись к базе (их пинит слой VIS-30), 5 меток сняты;
    # слой VIS-25 = 0 cells / 16 marks (1 fragment + 15 None) / 22 new (only: true).
    assert PINNED_EDITS_VIS25["cells"] == {}
    assert {r["task"] for r in PINNED_EDITS_VIS25["marks"].values()} == {VIS25_TASK}
    assert {r["task"] for r in PINNED_EDITS_VIS25["new"].values()} == {VIS25_TASK}
    assert len(PINNED_EDITS_VIS25["cells"]) == 0 and len(PINNED_EDITS_VIS25["marks"]) == 16 \
        and len(PINNED_EDITS_VIS25["new"]) == 22
    assert sum(1 for r in PINNED_EDITS_VIS25["marks"].values()
               if (r.get("slideshow") or {}).get("slide_type") == "slide") == 0
    assert sum(1 for r in PINNED_EDITS_VIS25["marks"].values()
               if (r.get("slideshow") or {}).get("slide_type") == "fragment") == 1
    assert sum(1 for r in PINNED_EDITS_VIS25["marks"].values() if r.get("slideshow") is None) == 15
    assert all(r["metadata"]["slideshow"].get("only") is True for r in PINNED_EDITS_VIS25["new"].values())
    assert {cid for _, cid in PINNED_EDITS_VIS25["new"]} <= set(INSERTED_CELL_IDS)
    assert len(PINNED_EDITS_VIS09C) == 39 and len(PINNED_EDITS_VIS09F["cells"]) == 19 \
        and len(PINNED_EDITS_VIS09F["new"]) == 2 and len(PINNED_EDITS_VIS20["cells"]) == 14 \
        and len(PINNED_EDITS_VIS20["new"]) == 9 and len(PINNED_EDITS_VIS08A["cells"]) == 46 \
        and len(PINNED_EDITS_VIS22["cells"]) == 12 and len(PINNED_EDITS_VIS17) == 1
    assert _pinned_vis25_layer_errors(base) == []
    assert core_files_errors(base, REPO, keys=["02"]) == []
    assert _pinned_vis09c_layer_errors(base) == [] and _pinned_vis09f_layer_errors(base) == []
    assert _pinned_vis08a_layer_errors(base) == [] and _pinned_vis20_layer_errors(base) == []
    assert _pinned_vis22_layer_errors(base) == [] and _pinned_vis17_layer_errors(base) == []
    assert _pinned46_layer_errors(base) == []
    rel02 = f"{_folder(base, '02')}/lecture.ipynb"
    h02 = _head_nb(REPO, rel02)

    mut = copy.deepcopy(h02)
    c = next(x for x in mut["cells"] if _cell_id(x) == "ccHNAKI-eeR2")
    c["metadata"].pop("slideshow", None)
    errs = _pinned_vis25_layer_errors(base, late_nb=mut)
    assert errs and any("ccHNAKI-eeR2" in e for e in errs), errs

    mut = copy.deepcopy(h02)
    c = next(x for x in mut["cells"] if _cell_id(x) == "uXne4pn7mQgA")
    c["metadata"]["slideshow"] = {"slide_type": "fragment"}
    errs = _pinned_vis25_layer_errors(base, late_nb=mut)
    assert errs and any("uXne4pn7mQgA" in e for e in errs), errs

    mut = copy.deepcopy(h02)
    c = next(x for x in mut["cells"] if _cell_id(x) == "vis25-02-ideal")
    c["source"] = [c["source"][0] + " лишнее"]
    errs = _pinned_vis25_layer_errors(base, late_nb=mut)
    assert errs and any("vis25-02-ideal" in e for e in errs), errs

    mut = copy.deepcopy(h02)
    c = next(x for x in mut["cells"] if _cell_id(x) == "vis25-02-goals")
    c["metadata"]["slideshow"] = {"slide_type": "slide", "only": True}
    errs = _pinned_vis25_layer_errors(base, late_nb=mut)
    assert errs and any("vis25-02-goals" in e for e in errs), errs

    mut = copy.deepcopy(h02)
    c = next(x for x in mut["cells"] if _cell_id(x) == "vis25-02-goals")
    c["metadata"]["slideshow"] = {"slide_type": "fragment"}
    errs = _pinned_vis25_layer_errors(base, late_nb=mut)
    assert errs and any("vis25-02-goals" in e for e in errs), (errs, "пропажа only в новой ячейке VIS-25 не поймана")

    mut = copy.deepcopy(h02)
    mut["cells"] = [c for c in mut["cells"] if _cell_id(c) != "vis25-02-fig-pyramid"]
    errs = _pinned_vis25_layer_errors(base, late_nb=mut)
    assert errs and any("vis25-02-fig-pyramid" in e for e in errs), errs

    ai2 = _load_module_copy()
    ai2.INSERTED_CELL_IDS = frozenset(x for x in ai2.INSERTED_CELL_IDS if x != "vis25-02-intro")
    assert ai2._pinned_vis25_layer_errors(base), "id вне INSERTED_CELL_IDS не пойман"

    ai3 = _load_module_copy()
    ai3.PINNED_EDITS_VIS25["new"][("02", "vis25-02-ideal")]["sha256"] = "0" * 64
    assert ai3._pinned_vis25_layer_errors(base), "подмена sha записи VIS-25 не поймана"

    ai4 = _load_module_copy()
    ai4.PINNED_EDITS_VIS25["new"][("02", "vis25-extra")] = {"task": VIS25_TASK}
    assert ai4._pinned_vis25_layer_errors(base), "лишняя новая ячейка VIS-25 не поймана"

    ai5 = _load_module_copy()
    ai5.PINNED_EDITS_VIS25["marks"][("02", "ccHNAKI-eeR2")]["task"] = "VIS-99"
    assert ai5._pinned_vis25_layer_errors(base), "чужая задача в записи VIS-25 не поймана"



# ---------------------------------------------------------------- VIS-26: слой лекций 01 и 16

def test_vis26_pinned_layer_guards(base):
    """VIS-26 (specs/VIS-26.md §5.6; specs/VIS-26-16.md §5; specs/VIS-26-03.md §5; specs/VIS-26-04.md §5;
    specs/VIS-26-05.md §5; specs/VIS-26-06.md §5): запись 95 меток slideshow (01: 15 slide + 9 fragment; 03: 15 slide +
    6 fragment; 04: 13 slide; 05: 17 slide + 2 fragment; 06: 18 slide) и 123 новых ячеек (120 markdown + 3 code: 28 у 01,
    2 md-слайда у 16, 25 md-слайдов у 03, 22 md-тезиса у 04, 21 md-тезис у 05, 25 md-тезисов у 06); VIS26_KEYS ==
    ['01', '16', '03', '04', '05', '06']; cells пуст; из ADR_CORE в слое только '03' (метки + новые md, source 71 ячейки не
    меняется); новые id в INSERTED_CELL_IDS; счётчики старших слоёв прежние; критерий 1 по 01, 03, 04, 05 и 06 и слои
    VIS08A/VIS09C/VIS09F/VIS20/VIS22/VIS17/ENV-46/VIS-25 зелёные; слой VIS-26 по 01, 16, 03, 04, 05 и 06 зелёный
    (16 вне CORE_KEYS — допуск CORE_KEYS | {'16'}; 04, 05 и 06 в CORE_KEYS, но не в ADR_CORE)."""
    assert VIS26_TASK == "VIS-26" and VIS26_KEYS == ["01", "16", "03", "04", "05", "06", "07", "08", "09", "10", "11", "12", "13", "14", "15", "17"]
    assert PINNED_EDITS_VIS26["cells"] == {}
    assert {r["task"] for r in PINNED_EDITS_VIS26["marks"].values()} == {VIS26_TASK}
    assert {r["task"] for r in PINNED_EDITS_VIS26["new"].values()} == {VIS26_TASK}
    assert len(PINNED_EDITS_VIS26["marks"]) == 182 and len(PINNED_EDITS_VIS26["new"]) == 296
    assert {k for k, _ in PINNED_EDITS_VIS26["marks"]} == {"01", "03", "04", "05", "06", "07", "08", "09", "10", "11", "12", "13", "14", "15", "17"}
    assert {k for k, _ in PINNED_EDITS_VIS26["new"]} == {"01", "16", "03", "04", "05", "06", "07", "08", "09", "10", "11", "12", "13", "14", "15", "17"}
    assert sum(1 for r in PINNED_EDITS_VIS26["marks"].values()
               if (r.get("slideshow") or {}).get("slide_type") == "slide") == 168
    assert sum(1 for r in PINNED_EDITS_VIS26["marks"].values()
               if (r.get("slideshow") or {}).get("slide_type") == "fragment") == 14
    assert sum(1 for (k, _), r in PINNED_EDITS_VIS26["marks"].items() if k == "03") == 21
    assert sum(1 for (k, _), r in PINNED_EDITS_VIS26["new"].items() if k == "03") == 25
    assert sum(1 for (k, _), r in PINNED_EDITS_VIS26["marks"].items() if k == "04") == 13
    assert sum(1 for (k, _), r in PINNED_EDITS_VIS26["marks"].items() if k == "05") == 19
    assert sum(1 for (k, _), r in PINNED_EDITS_VIS26["new"].items() if k == "04") == 22
    assert sum(1 for (k, _), r in PINNED_EDITS_VIS26["new"].items() if k == "05") == 21
    assert sum(1 for (k, _), r in PINNED_EDITS_VIS26["marks"].items() if k == "06") == 18
    assert sum(1 for (k, _), r in PINNED_EDITS_VIS26["new"].items() if k == "06") == 25
    assert sum(1 for (k, _), r in PINNED_EDITS_VIS26["marks"].items() if k == "07") == 14
    assert sum(1 for (k, _), r in PINNED_EDITS_VIS26["new"].items() if k == "07") == 19
    assert sum(1 for (k, _), r in PINNED_EDITS_VIS26["marks"].items() if k == "09") == 9
    assert sum(1 for (k, _), r in PINNED_EDITS_VIS26["new"].items() if k == "09") == 9
    assert sum(1 for (k, _), r in PINNED_EDITS_VIS26["marks"].items() if k == "10") == 11
    assert sum(1 for (k, _), r in PINNED_EDITS_VIS26["new"].items() if k == "10") == 14
    assert sum(1 for (k, _), r in PINNED_EDITS_VIS26["marks"].items() if k == "12") == 8
    assert sum(1 for (k, _), r in PINNED_EDITS_VIS26["new"].items() if k == "12") == 9
    assert sum(1 for (k, _), r in PINNED_EDITS_VIS26["marks"].items() if k == "13") == 10
    assert sum(1 for (k, _), r in PINNED_EDITS_VIS26["new"].items() if k == "13") == 17
    assert sum(1 for (k, _), r in PINNED_EDITS_VIS26["marks"].items() if k == "14") == 11
    assert sum(1 for (k, _), r in PINNED_EDITS_VIS26["new"].items() if k == "14") == 18
    assert sum(1 for (k, _), r in PINNED_EDITS_VIS26["marks"].items() if k == "15") == 8
    assert sum(1 for (k, _), r in PINNED_EDITS_VIS26["new"].items() if k == "15") == 17
    assert sum(1 for (k, _), r in PINNED_EDITS_VIS26["marks"].items() if k == "08") == 9
    assert sum(1 for (k, _), r in PINNED_EDITS_VIS26["new"].items() if k == "08") == 30
    assert sum(1 for (k, _), r in PINNED_EDITS_VIS26["marks"].items() if k == "11") == 5
    assert sum(1 for (k, _), r in PINNED_EDITS_VIS26["new"].items() if k == "11") == 15
    assert sum(1 for (k, _), r in PINNED_EDITS_VIS26["marks"].items() if k == "17") == 11
    assert sum(1 for (k, _), r in PINNED_EDITS_VIS26["new"].items() if k == "17") == 32
    assert sum(1 for r in PINNED_EDITS_VIS26["new"].values() if r.get("cell_type") == "markdown") == 293
    assert sum(1 for r in PINNED_EDITS_VIS26["new"].values() if r.get("cell_type") == "code") == 3
    assert all(r["metadata"]["slideshow"].get("only") is True for r in PINNED_EDITS_VIS26["new"].values())
    assert {cid for _, cid in PINNED_EDITS_VIS26["new"]} <= set(INSERTED_CELL_IDS)
    assert set(VIS26_KEYS) & set(ADR_CORE) == {"03", "07", "12", "15"}
    assert len(PINNED_EDITS_VIS09C) == 39 and len(PINNED_EDITS_VIS09F["cells"]) == 19 \
        and len(PINNED_EDITS_VIS09F["new"]) == 2 and len(PINNED_EDITS_VIS20["cells"]) == 14 \
        and len(PINNED_EDITS_VIS20["new"]) == 9 and len(PINNED_EDITS_VIS08A["cells"]) == 46 \
        and len(PINNED_EDITS_VIS22["cells"]) == 12 and len(PINNED_EDITS_VIS17) == 1
    # VIS-30 ре-бейзлайн: VIS-25 = 0/16/22; новый слой VIS-30 = 24/24/23.
    assert PINNED_EDITS_VIS25["cells"] == {} and len(PINNED_EDITS_VIS25["marks"]) == 16 \
        and len(PINNED_EDITS_VIS25["new"]) == 22
    assert len(PINNED_EDITS_VIS30["cells"]) == 24 and len(PINNED_EDITS_VIS30["marks"]) == 24 \
        and len(PINNED_EDITS_VIS30["new"]) == 23
    assert _pinned_vis26_layer_errors(base) == []
    assert core_files_errors(base, REPO, keys=["01"]) == []
    assert core_files_errors(base, REPO, keys=["03"]) == []
    assert core_files_errors(base, REPO, keys=["04"]) == []
    assert core_files_errors(base, REPO, keys=["05"]) == []
    assert core_files_errors(base, REPO, keys=["06"]) == []
    assert core_files_errors(base, REPO, keys=["07"]) == []
    assert _pinned_vis08a_layer_errors(base) == [] and _pinned46_layer_errors(base) == []
    assert _pinned_vis25_layer_errors(base) == []
    assert "16" not in CORE_KEYS and "16" not in ADR_CORE


def test_neg_vis26_pinned_detectors(base, tmp_path):
    """VIS-26, детекторы: чужой sha, пропажа метки, удаление id из INSERTED_CELL_IDS, сдвиг новой ячейки, чужая
    задача — красные; пакет 2 (16): снятие slide-метки, подмена source/sha, сдвиг vis26-16-conclusion, удаление id
    из INSERTED_CELL_IDS, лишняя новая ячейка — красные; пакет 3 (03, ядро): снятие метки gen012, подмена sha
    vis26-03-roles, удаление id из INSERTED_CELL_IDS, сдвиг нового тезиса, лишняя метка gen065/лишний новый md,
    подмена source существующей ячейки 03 — числовая правка markdown и seed в коде (строгий ADR_CORE) — красные;
    пакет 5 (05, не ядро): снятие slide-метки c312a7f75562, подмена sha vis26-05-why, удаление id из
    INSERTED_CELL_IDS, сдвиг новой ячейки, лишняя запись метки на служебной l05-sources, лишний новый md,
    нечисловая правка source существующей b0742af2dd3c — красные; пакет 6 (06, не ядро): снятие slide-метки
    KcBAScD7_CiB, подмена sha vis26-06-part1, удаление id из INSERTED_CELL_IDS, сдвиг новой ячейки, лишняя метка
    setup/l06-sources, лишний новый md, нечисловая правка source существующей success_def/b11-gen — красные."""
    import copy
    rel01 = f"{_folder(base, '01')}/lecture.ipynb"
    h01 = _head_nb(REPO, rel01)

    mut = copy.deepcopy(h01)
    next(x for x in mut["cells"] if _cell_id(x) == "5Zc-DEqr0dMS")["metadata"].pop("slideshow", None)
    errs = _pinned_vis26_layer_errors(base, late_nb=mut)
    assert errs and any("5Zc-DEqr0dMS" in e for e in errs), errs

    mut = copy.deepcopy(h01)
    next(x for x in mut["cells"] if _cell_id(x) == "vis26-01-boot-idea")["metadata"]["slideshow"] = {"slide_type": "slide"}
    errs = _pinned_vis26_layer_errors(base, late_nb=mut)
    assert errs and any("vis26-01-boot-idea" in e for e in errs), errs

    mut = copy.deepcopy(h01)
    next(x for x in mut["cells"] if _cell_id(x) == "vis26-01-boot-idea")["source"] = ["чужой текст"]
    errs = _pinned_vis26_layer_errors(base, late_nb=mut)
    assert errs and any("vis26-01-boot-idea" in e for e in errs), errs

    mut = copy.deepcopy(h01)
    cs = mut["cells"]
    i = next(k for k, c in enumerate(cs) if _cell_id(c) == "vis26-01-boot-idea")
    cs[i], cs[i + 1] = cs[i + 1], cs[i]
    errs = _pinned_vis26_layer_errors(base, late_nb=mut)
    assert errs and any("vis26-01-boot-idea" in e for e in errs), errs

    ai2 = _load_module_copy()
    ai2.INSERTED_CELL_IDS = frozenset(x for x in ai2.INSERTED_CELL_IDS if x != "vis26-01-boot-idea")
    assert ai2._pinned_vis26_layer_errors(base), "id вне INSERTED_CELL_IDS не пойман"

    ai3 = _load_module_copy()
    ai3.PINNED_EDITS_VIS26["new"][("01", "vis26-01-boot-idea")]["sha256"] = "0" * 64
    assert ai3._pinned_vis26_layer_errors(base), "подмена sha записи VIS-26 не поймана"

    ai4 = _load_module_copy()
    ai4.PINNED_EDITS_VIS26["new"][("01", "vis26-extra")] = {"task": VIS26_TASK}
    assert ai4._pinned_vis26_layer_errors(base), "лишняя новая ячейка VIS-26 не поймана"

    ai5 = _load_module_copy()
    ai5.PINNED_EDITS_VIS26["marks"][("01", "5Zc-DEqr0dMS")]["task"] = "VIS-99"
    assert ai5._pinned_vis26_layer_errors(base), "чужая задача в записи VIS-26 не поймана"

    # --- пакет 2: лекция 16
    rel16 = f"{_folder(base, '16')}/lecture.ipynb"
    h16 = _head_nb(REPO, rel16)

    mut = copy.deepcopy(h16)
    next(x for x in mut["cells"] if _cell_id(x) == "vis26-16-quantitative")["metadata"].pop("slideshow", None)
    errs = _pinned_vis26_layer_errors(base, late_nb={"16": mut})
    assert errs and any("vis26-16-quantitative" in e for e in errs), errs

    mut = copy.deepcopy(h16)
    next(x for x in mut["cells"] if _cell_id(x) == "vis26-16-quantitative")["source"] = ["чужой текст"]
    errs = _pinned_vis26_layer_errors(base, late_nb={"16": mut})
    assert errs and any("vis26-16-quantitative" in e for e in errs), errs

    mut = copy.deepcopy(h16)
    cs = mut["cells"]
    i = next(k for k, c in enumerate(cs) if _cell_id(c) == "vis26-16-conclusion")
    cs[i], cs[i - 1] = cs[i - 1], cs[i]
    errs = _pinned_vis26_layer_errors(base, late_nb={"16": mut})
    assert errs and any("vis26-16-conclusion" in e or "vis26-16-quantitative" in e for e in errs), errs

    ai6 = _load_module_copy()
    ai6.INSERTED_CELL_IDS = frozenset(x for x in ai6.INSERTED_CELL_IDS if x != "vis26-16-conclusion")
    assert ai6._pinned_vis26_layer_errors(base), "id 16 вне INSERTED_CELL_IDS не пойман"

    ai7 = _load_module_copy()
    ai7.PINNED_EDITS_VIS26["new"][("16", "vis26-16-quantitative")]["sha256"] = "0" * 64
    assert ai7._pinned_vis26_layer_errors(base), "подмена sha нового тезиса 16 не поймана"

    ai8 = _load_module_copy()
    ai8.PINNED_EDITS_VIS26["new"][("16", "vis26-extra")] = {"task": VIS26_TASK}
    assert ai8._pinned_vis26_layer_errors(base), "лишняя новая ячейка 16 не поймана"

    # --- пакет 7: лекция 07 (ядро ADR_CORE)
    rel07 = f"{_folder(base, '07')}/lecture.ipynb"
    h07 = _head_nb(REPO, rel07)

    mut = copy.deepcopy(h07)
    next(x for x in mut["cells"] if _cell_id(x) == "ac9645a44c1c")["metadata"].pop("slideshow", None)
    errs = _pinned_vis26_layer_errors(base, late_nb={"07": mut})
    assert errs and any("ac9645a44c1c" in e for e in errs), errs

    mut = copy.deepcopy(h07)
    next(x for x in mut["cells"] if _cell_id(x) == "vis26-07-classic")["source"] = ["чужой текст"]
    errs = _pinned_vis26_layer_errors(base, late_nb={"07": mut})
    assert errs and any("vis26-07-classic" in e for e in errs), errs

    mut = copy.deepcopy(h07)
    cs = mut["cells"]
    i = next(k for k, c in enumerate(cs) if _cell_id(c) == "vis26-07-why-power")
    cs[i], cs[i + 1] = cs[i + 1], cs[i]
    errs = _pinned_vis26_layer_errors(base, late_nb={"07": mut})
    assert errs and any("vis26-07-why-power" in e for e in errs), errs

    ai17 = _load_module_copy()
    ai17.INSERTED_CELL_IDS = frozenset(x for x in ai17.INSERTED_CELL_IDS if x != "vis26-07-why-power")
    assert ai17._pinned_vis26_layer_errors(base), "id 07 вне INSERTED_CELL_IDS не пойман"

    ai18 = _load_module_copy()
    ai18.PINNED_EDITS_VIS26["new"][("07", "vis26-07-classic")]["sha256"] = "0" * 64
    assert ai18._pinned_vis26_layer_errors(base), "подмена sha нового тезиса 07 не поймана"

    ai19 = _load_module_copy()
    ai19.PINNED_EDITS_VIS26["new"][("07", "vis26-07-extra")] = {"task": VIS26_TASK}
    assert ai19._pinned_vis26_layer_errors(base), "лишняя новая ячейка 07 не поймана"

    ai20 = _load_module_copy()
    ai20.PINNED_EDITS_VIS26["marks"][("07", "4ce8efcce99b")] = {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}}
    assert ai20._pinned_vis26_layer_errors(base), "лишняя метка служ. ячейки 07 не поймана"

    # строгий ADR_CORE: числовая правка markdown помеченной ячейки 07 — красная
    folder07 = next((REPO / C1).glob("07*/"))

    def mut07(fn, name):
        root = tmp_path / name
        shutil.copytree(folder07, root / _folder(base, "07"))
        p = _lec_nb(root, base, "07")
        nb = _load(p)
        fn(nb)
        _save(p, nb)
        return root

    assert core_files_errors(base, mut07(lambda nb: None, "vis26-07-clean"), keys=["07"]) == []

    def numeric_md07(nb):
        c = next(x for x in nb["cells"] if _cell_id(x) == "e2cc3cb7bad5")
        c["source"] = ["".join(c["source"]).replace("1.2", "1.3")]

    assert core_files_errors(base, mut07(numeric_md07, "vis26-07-num"), keys=["07"]), \
        "числовая правка markdown ядра 07 не поймана"


    # --- пакет 9: лекция 09 (не ядро; в CORE_KEYS не входит)
    rel09 = f"{_folder(base, '09')}/lecture.ipynb"
    h09 = _head_nb(REPO, rel09)

    mut = copy.deepcopy(h09)
    next(x for x in mut["cells"] if _cell_id(x) == "p1")["metadata"].pop("slideshow", None)
    errs = _pinned_vis26_layer_errors(base, late_nb={"09": mut})
    assert errs and any("p1" in e for e in errs), errs

    mut = copy.deepcopy(h09)
    next(x for x in mut["cells"] if _cell_id(x) == "vis26-09-compare")["source"] = ["чужой текст"]
    errs = _pinned_vis26_layer_errors(base, late_nb={"09": mut})
    assert errs and any("vis26-09-compare" in e for e in errs), errs

    mut = copy.deepcopy(h09)
    cs = mut["cells"]
    i = next(k for k, c in enumerate(cs) if _cell_id(c) == "vis26-09-reserve")
    cs[i], cs[i - 1] = cs[i - 1], cs[i]
    errs = _pinned_vis26_layer_errors(base, late_nb={"09": mut})
    assert errs and any("vis26-09-reserve" in e for e in errs), errs

    ai21 = _load_module_copy()
    ai21.INSERTED_CELL_IDS = frozenset(x for x in ai21.INSERTED_CELL_IDS if x != "vis26-09-reserve")
    assert ai21._pinned_vis26_layer_errors(base), "id 09 вне INSERTED_CELL_IDS не пойман"

    ai22 = _load_module_copy()
    ai22.PINNED_EDITS_VIS26["new"][("09", "vis26-09-compare")]["sha256"] = "0" * 64
    assert ai22._pinned_vis26_layer_errors(base), "подмена sha нового тезиса 09 не поймана"

    ai23 = _load_module_copy()
    ai23.PINNED_EDITS_VIS26["new"][("09", "vis26-09-extra")] = {"task": VIS26_TASK}
    assert ai23._pinned_vis26_layer_errors(base), "лишняя новая ячейка 09 не поймана"

    ai24 = _load_module_copy()
    ai24.PINNED_EDITS_VIS26["marks"][("09", "2KrY1cUtOPUB")] = {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}}
    assert ai24._pinned_vis26_layer_errors(base), "лишняя метка служ. ячейки 09 не поймана"

    # --- пакет 10: лекция 10 (не ядро; в CORE_KEYS не входит)
    rel10 = f"{_folder(base, '10')}/lecture.ipynb"
    h10 = _head_nb(REPO, rel10)

    mut = copy.deepcopy(h10)
    next(x for x in mut["cells"] if _cell_id(x) == "md-000")["metadata"].pop("slideshow", None)
    errs = _pinned_vis26_layer_errors(base, late_nb={"10": mut})
    assert errs and any("md-000" in e for e in errs), errs

    mut = copy.deepcopy(h10)
    next(x for x in mut["cells"] if _cell_id(x) == "vis26-10-cp")["source"] = ["чужой текст"]
    errs = _pinned_vis26_layer_errors(base, late_nb={"10": mut})
    assert errs and any("vis26-10-cp" in e for e in errs), errs

    mut = copy.deepcopy(h10)
    cs = mut["cells"]
    i = next(k for k, c in enumerate(cs) if _cell_id(c) == "vis26-10-zb")
    cs[i], cs[i - 1] = cs[i - 1], cs[i]
    errs = _pinned_vis26_layer_errors(base, late_nb={"10": mut})
    assert errs and any("vis26-10-zb" in e for e in errs), errs

    ai25 = _load_module_copy()
    ai25.INSERTED_CELL_IDS = frozenset(x for x in ai25.INSERTED_CELL_IDS if x != "vis26-10-zb")
    assert ai25._pinned_vis26_layer_errors(base), "id 10 вне INSERTED_CELL_IDS не пойман"

    ai26 = _load_module_copy()
    ai26.PINNED_EDITS_VIS26["new"][("10", "vis26-10-methods")]["sha256"] = "0" * 64
    assert ai26._pinned_vis26_layer_errors(base), "подмена sha нового тезиса 10 не поймана"

    ai27 = _load_module_copy()
    ai27.PINNED_EDITS_VIS26["new"][("10", "vis26-10-extra")] = {"task": VIS26_TASK}
    assert ai27._pinned_vis26_layer_errors(base), "лишняя новая ячейка 10 не поймана"

    ai28 = _load_module_copy()
    ai28.PINNED_EDITS_VIS26["marks"][("10", "Ta74aL4VNdpM")] = {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}}
    assert ai28._pinned_vis26_layer_errors(base), "лишняя метка служ. ячейки 10 не поймана"

    # --- пакет 3: лекция 03 (ядро)
    rel03 = f"{_folder(base, '03')}/lecture.ipynb"
    h03 = _head_nb(REPO, rel03)

    mut = copy.deepcopy(h03)
    next(x for x in mut["cells"] if _cell_id(x) == "gen012")["metadata"].pop("slideshow", None)
    errs = _pinned_vis26_layer_errors(base, late_nb={"03": mut})
    assert errs and any("gen012" in e for e in errs), errs

    mut = copy.deepcopy(h03)
    next(x for x in mut["cells"] if _cell_id(x) == "vis26-03-roles")["source"] = ["чужой текст"]
    errs = _pinned_vis26_layer_errors(base, late_nb={"03": mut})
    assert errs and any("vis26-03-roles" in e for e in errs), errs

    mut = copy.deepcopy(h03)
    cs = mut["cells"]
    i = next(k for k, c in enumerate(cs) if _cell_id(c) == "vis26-03-roles")
    cs[i], cs[i + 1] = cs[i + 1], cs[i]
    errs = _pinned_vis26_layer_errors(base, late_nb={"03": mut})
    assert errs and any("vis26-03-roles" in e for e in errs), errs

    ai9 = _load_module_copy()
    ai9.INSERTED_CELL_IDS = frozenset(x for x in ai9.INSERTED_CELL_IDS if x != "vis26-03-roles")
    assert ai9._pinned_vis26_layer_errors(base), "id 03 вне INSERTED_CELL_IDS не пойман"

    ai10 = _load_module_copy()
    ai10.PINNED_EDITS_VIS26["new"][("03", "vis26-03-roles")]["sha256"] = "0" * 64
    assert ai10._pinned_vis26_layer_errors(base), "подмена sha нового тезиса 03 не поймана"

    ai11 = _load_module_copy()
    ai11.PINNED_EDITS_VIS26["marks"][("03", "gen065")] = {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}}
    assert ai11._pinned_vis26_layer_errors(base), "лишняя метка gen065 в 03 не поймана"

    ai12 = _load_module_copy()
    ai12.PINNED_EDITS_VIS26["new"][("03", "vis26-03-extra")] = {"task": VIS26_TASK}
    assert ai12._pinned_vis26_layer_errors(base), "лишняя новая ячейка 03 не поймана"

    # строгий ADR_CORE: подмена source существующей ячейки 03 (числовая правка markdown и seed в code) — красная
    folder03 = next((REPO / C1).glob("03*/"))

    def mut03(fn, name):
        root = tmp_path / name
        shutil.copytree(folder03, root / _folder(base, "03"))
        p = _lec_nb(root, base, "03")
        nb = _load(p)
        fn(nb)
        _save(p, nb)
        return root

    assert core_files_errors(base, mut03(lambda nb: None, "vis26-03-clean"), keys=["03"]) == []

    def numeric_md(nb):
        c = next(x for x in nb["cells"] if _cell_id(x) == "gen003")
        c["source"] = ["".join(c["source"]).replace("28 дней", "29 дней")]

    assert core_files_errors(base, mut03(numeric_md, "vis26-03-num"), keys=["03"]), \
        "числовая правка markdown ядра 03 не поймана"

    def seed_code(nb):
        c = next(x for x in nb["cells"] if _cell_id(x) == "gen012")
        c["source"] = ["SEED = 2026\n"] + list(c["source"])

    assert core_files_errors(base, mut03(seed_code, "vis26-03-seed"), keys=["03"]), \
        "seed-допуск в коде ядра 03 не пойман"

    # --- пакет 4: лекция 04 (не ядро: в CORE_KEYS, но не в ADR_CORE)
    rel04 = f"{_folder(base, '04')}/lecture.ipynb"
    h04 = _head_nb(REPO, rel04)

    mut = copy.deepcopy(h04)
    next(x for x in mut["cells"] if _cell_id(x) == "zBbI-EN60bQ-")["metadata"].pop("slideshow", None)
    errs = _pinned_vis26_layer_errors(base, late_nb={"04": mut})
    assert errs and any("zBbI-EN60bQ-" in e for e in errs), errs

    mut = copy.deepcopy(h04)
    next(x for x in mut["cells"] if _cell_id(x) == "vis26-04-task")["source"] = ["чужой текст"]
    errs = _pinned_vis26_layer_errors(base, late_nb={"04": mut})
    assert errs and any("vis26-04-task" in e for e in errs), errs

    mut = copy.deepcopy(h04)
    cs = mut["cells"]
    i = next(k for k, c in enumerate(cs) if _cell_id(c) == "vis26-04-task")
    cs[i], cs[i + 1] = cs[i + 1], cs[i]
    errs = _pinned_vis26_layer_errors(base, late_nb={"04": mut})
    assert errs and any("vis26-04-task" in e for e in errs), errs

    ai13 = _load_module_copy()
    ai13.INSERTED_CELL_IDS = frozenset(x for x in ai13.INSERTED_CELL_IDS if x != "vis26-04-task")
    assert ai13._pinned_vis26_layer_errors(base), "id 04 вне INSERTED_CELL_IDS не пойман"

    ai14 = _load_module_copy()
    ai14.PINNED_EDITS_VIS26["new"][("04", "vis26-04-task")]["sha256"] = "0" * 64
    assert ai14._pinned_vis26_layer_errors(base), "подмена sha нового тезиса 04 не поймана"

    ai15 = _load_module_copy()
    ai15.PINNED_EDITS_VIS26["new"][("04", "vis26-04-extra")] = {"task": VIS26_TASK}
    assert ai15._pinned_vis26_layer_errors(base), "лишняя новая ячейка 04 не поймана"

    ai16 = _load_module_copy()
    ai16.PINNED_EDITS_VIS26["marks"][("04", "c39")] = {"task": VIS26_TASK, "slideshow": {"slide_type": "slide"}}
    assert ai16._pinned_vis26_layer_errors(base), "лишняя метка c39 в 04 не поймана"

    # общие критерии по 04 (копия папки): лишняя метка на c39/c76, лишний новый md, нечисловая правка c17 — красные
    folder04 = next((REPO / C1).glob("04*/"))

    def mut04(fn, name):
        root = tmp_path / name
        shutil.copytree(folder04, root / _folder(base, "04"))
        p04 = _lec_nb(root, base, "04")
        nb04 = _load(p04)
        fn(nb04)
        _save(p04, nb04)
        return root

    assert core_files_errors(base, mut04(lambda nb: None, "vis26-04-clean"), keys=["04"]) == []

    def extra_mark_c39(nb):
        nb["cells"][48].setdefault("metadata", {})["slideshow"] = {"slide_type": "slide"}

    assert core_files_errors(base, mut04(extra_mark_c39, "vis26-04-m1"), keys=["04"]), \
        "лишняя метка на c39 не поймана"

    def extra_mark_c76(nb):
        nb["cells"][98].setdefault("metadata", {})["slideshow"] = {"slide_type": "slide"}

    assert core_files_errors(base, mut04(extra_mark_c76, "vis26-04-m2"), keys=["04"]), \
        "лишняя метка на c76 не поймана"

    def extra_new_md(nb):
        nb["cells"].append({"cell_type": "markdown", "metadata": {"id": "vis26-04-extra"},
                            "source": ["**Лишний**"]})

    assert core_files_errors(base, mut04(extra_new_md, "vis26-04-m3"), keys=["04"]), \
        "лишний новый md в 04 не пойман"

    def word_in_c17(nb):
        c = next(x for x in nb["cells"] if _cell_id(x) == "vdBNl4QiEaZ4")
        c["source"] = ["".join(c["source"]) + " лишнее слово"]

    assert core_files_errors(base, mut04(word_in_c17, "vis26-04-m4"), keys=["04"]), \
        "нечисловая правка markdown 04 (c17) не поймана"

    # --- пакет 5: лекция 05 (не ядро: в CORE_KEYS, но не в ADR_CORE)
    rel05 = f"{_folder(base, '05')}/lecture.ipynb"
    h05 = _head_nb(REPO, rel05)

    mut = copy.deepcopy(h05)
    next(x for x in mut["cells"] if _cell_id(x) == "c312a7f75562")["metadata"].pop("slideshow", None)
    errs = _pinned_vis26_layer_errors(base, late_nb={"05": mut})
    assert errs and any("c312a7f75562" in e for e in errs), errs

    mut = copy.deepcopy(h05)
    next(x for x in mut["cells"] if _cell_id(x) == "vis26-05-why")["source"] = ["чужой текст"]
    errs = _pinned_vis26_layer_errors(base, late_nb={"05": mut})
    assert errs and any("vis26-05-why" in e for e in errs), errs

    mut = copy.deepcopy(h05)
    cs = mut["cells"]
    i = next(k for k, c in enumerate(cs) if _cell_id(c) == "vis26-05-why")
    cs[i], cs[i + 1] = cs[i + 1], cs[i]
    errs = _pinned_vis26_layer_errors(base, late_nb={"05": mut})
    assert errs and any("vis26-05-why" in e for e in errs), errs

    ai17 = _load_module_copy()
    ai17.INSERTED_CELL_IDS = frozenset(x for x in ai17.INSERTED_CELL_IDS if x != "vis26-05-why")
    assert ai17._pinned_vis26_layer_errors(base), "id 05 вне INSERTED_CELL_IDS не пойман"

    ai18 = _load_module_copy()
    ai18.PINNED_EDITS_VIS26["new"][("05", "vis26-05-why")]["sha256"] = "0" * 64
    assert ai18._pinned_vis26_layer_errors(base), "подмена sha нового тезиса 05 не поймана"

    ai19 = _load_module_copy()
    ai19.PINNED_EDITS_VIS26["new"][("05", "vis26-05-extra")] = {"task": VIS26_TASK}
    assert ai19._pinned_vis26_layer_errors(base), "лишняя новая ячейка 05 не поймана"

    ai20 = _load_module_copy()
    ai20.PINNED_EDITS_VIS26["marks"][("05", "l05-sources")] = {"task": VIS26_TASK,
                                                                 "slideshow": {"slide_type": "slide"}}
    assert ai20._pinned_vis26_layer_errors(base), "лишняя метка l05-sources в 05 не поймана"

    # общие критерии по 05 (копия папки): лишняя метка на служебной eeddb32ed3ae/l05-sources, лишний новый md,
    # нечисловая правка b0742af2dd3c — красные
    folder05 = next((REPO / C1).glob("05*/"))

    def mut05(fn, name):
        root = tmp_path / name
        shutil.copytree(folder05, root / _folder(base, "05"))
        p05 = _lec_nb(root, base, "05")
        nb05 = _load(p05)
        fn(nb05)
        _save(p05, nb05)
        return root

    assert core_files_errors(base, mut05(lambda nb: None, "vis26-05-clean"), keys=["05"]) == []

    def extra_mark_service(nb):
        next(x for x in nb["cells"] if _cell_id(x) == "eeddb32ed3ae").setdefault("metadata", {})["slideshow"] = \
            {"slide_type": "slide"}

    assert core_files_errors(base, mut05(extra_mark_service, "vis26-05-m1"), keys=["05"]), \
        "лишняя метка на служебной eeddb32ed3ae не поймана"

    def extra_mark_sources(nb):
        next(x for x in nb["cells"] if _cell_id(x) == "l05-sources").setdefault("metadata", {})["slideshow"] = \
            {"slide_type": "slide"}

    assert core_files_errors(base, mut05(extra_mark_sources, "vis26-05-m2"), keys=["05"]), \
        "лишняя метка на служебной l05-sources не поймана"

    def extra_new_md05(nb):
        nb["cells"].append({"cell_type": "markdown", "metadata": {"id": "vis26-05-extra"},
                            "source": ["**Лишний**"]})

    assert core_files_errors(base, mut05(extra_new_md05, "vis26-05-m3"), keys=["05"]), \
        "лишний новый md в 05 не пойман"

    def word_in_existing05(nb):
        c = next(x for x in nb["cells"] if _cell_id(x) == "b0742af2dd3c")
        c["source"] = "".join(c["source"]) + " лишнее слово"

    assert core_files_errors(base, mut05(word_in_existing05, "vis26-05-m4"), keys=["05"]), \
        "нечисловая правка markdown 05 (b0742af2dd3c) не поймана"

    # --- пакет 6: лекция 06 (не ядро: в CORE_KEYS, но не в ADR_CORE)
    rel06 = f"{_folder(base, '06')}/lecture.ipynb"
    h06 = _head_nb(REPO, rel06)

    mut = copy.deepcopy(h06)
    next(x for x in mut["cells"] if _cell_id(x) == "KcBAScD7_CiB")["metadata"].pop("slideshow", None)
    errs = _pinned_vis26_layer_errors(base, late_nb={"06": mut})
    assert errs and any("KcBAScD7_CiB" in e for e in errs), errs

    mut = copy.deepcopy(h06)
    next(x for x in mut["cells"] if _cell_id(x) == "vis26-06-part1")["source"] = ["чужой текст"]
    errs = _pinned_vis26_layer_errors(base, late_nb={"06": mut})
    assert errs and any("vis26-06-part1" in e for e in errs), errs

    mut = copy.deepcopy(h06)
    cs = mut["cells"]
    i = next(k for k, c in enumerate(cs) if _cell_id(c) == "vis26-06-part1")
    cs[i], cs[i + 1] = cs[i + 1], cs[i]
    errs = _pinned_vis26_layer_errors(base, late_nb={"06": mut})
    assert errs and any("vis26-06-part1" in e for e in errs), errs

    ai21 = _load_module_copy()
    ai21.INSERTED_CELL_IDS = frozenset(x for x in ai21.INSERTED_CELL_IDS if x != "vis26-06-part1")
    assert ai21._pinned_vis26_layer_errors(base), "id 06 вне INSERTED_CELL_IDS не пойман"

    ai22 = _load_module_copy()
    ai22.PINNED_EDITS_VIS26["new"][("06", "vis26-06-part1")]["sha256"] = "0" * 64
    assert ai22._pinned_vis26_layer_errors(base), "подмена sha нового тезиса 06 не поймана"

    ai23 = _load_module_copy()
    ai23.PINNED_EDITS_VIS26["new"][("06", "vis26-06-extra")] = {"task": VIS26_TASK}
    assert ai23._pinned_vis26_layer_errors(base), "лишняя новая ячейка 06 не поймана"

    ai24 = _load_module_copy()
    ai24.PINNED_EDITS_VIS26["marks"][("06", "setup")] = {"task": VIS26_TASK,
                                                           "slideshow": {"slide_type": "slide"}}
    assert ai24._pinned_vis26_layer_errors(base), "лишняя метка setup в 06 не поймана"

    ai25 = _load_module_copy()
    ai25.PINNED_EDITS_VIS26["marks"][("06", "l06-sources")] = {"task": VIS26_TASK,
                                                                "slideshow": {"slide_type": "slide"}}
    assert ai25._pinned_vis26_layer_errors(base), "лишняя метка l06-sources в 06 не поймана"

    # общие критерии по 06 (копия папки): лишняя метка на служебной setup/l06-sources, лишний новый md,
    # нечисловая правка success_def/b11-gen — красные
    folder06 = next((REPO / C1).glob("06*/"))

    def mut06(fn, name):
        root = tmp_path / name
        shutil.copytree(folder06, root / _folder(base, "06"))
        p06 = _lec_nb(root, base, "06")
        nb06 = _load(p06)
        fn(nb06)
        _save(p06, nb06)
        return root

    assert core_files_errors(base, mut06(lambda nb: None, "vis26-06-clean"), keys=["06"]) == []

    def extra_mark_setup(nb):
        next(x for x in nb["cells"] if _cell_id(x) == "setup").setdefault("metadata", {})["slideshow"] = \
            {"slide_type": "slide"}

    assert core_files_errors(base, mut06(extra_mark_setup, "vis26-06-m1"), keys=["06"]), \
        "лишняя метка на служебной setup не поймана"

    def extra_mark_sources06(nb):
        next(x for x in nb["cells"] if _cell_id(x) == "l06-sources").setdefault("metadata", {})["slideshow"] = \
            {"slide_type": "slide"}

    assert core_files_errors(base, mut06(extra_mark_sources06, "vis26-06-m2"), keys=["06"]), \
        "лишняя метка на служебной l06-sources не поймана"

    def extra_new_md06(nb):
        nb["cells"].append({"cell_type": "markdown", "metadata": {"id": "vis26-06-extra"},
                            "source": ["**Лишний**"]})

    assert core_files_errors(base, mut06(extra_new_md06, "vis26-06-m3"), keys=["06"]), \
        "лишний новый md в 06 не пойман"

    def word_in_success_def(nb):
        c = next(x for x in nb["cells"] if _cell_id(x) == "success_def")
        c["source"] = "".join(c["source"]) + " лишнее слово"

    assert core_files_errors(base, mut06(word_in_success_def, "vis26-06-m4"), keys=["06"]), \
        "нечисловая правка markdown 06 (success_def) не поймана"

    def word_in_b11gen(nb):
        c = next(x for x in nb["cells"] if _cell_id(x) == "b11-gen")
        c["source"] = "".join(c["source"]) + "\n# лишнее слово"

    assert core_files_errors(base, mut06(word_in_b11gen, "vis26-06-m5"), keys=["06"]), \
        "нечисловая правка кода 06 (b11-gen) не поймана"


# ---------------------------------------------------------------- L01-01: слой переработки лекции 01

def test_l0101_pinned_layer_guards(base):
    """L01-01 (specs/L01-01.md): запись — одна задача, занятие 01, 46 удалённых + 2 изменённые + 22 новые ячейки
    и 3 файла; новые id в INSERTED_CELL_IDS; критерий 1 по 01 зелёный; слой зелёный."""
    assert L0101_TASK == "L01-01" and L0101_KEYS == ["01"]
    assert {r["task"] for r in PINNED_EDITS_L0101["new"].values()} == {L0101_TASK}
    assert {r["task"] for r in PINNED_EDITS_L0101["modified"].values()} == {L0101_TASK}
    assert {r["task"] for r in PINNED_EDITS_L0101["deleted"].values()} == {L0101_TASK}
    assert {r["task"] for r in PINNED_EDITS_L0101["files"].values()} == {L0101_TASK}
    assert len(PINNED_EDITS_L0101["deleted"]) == 46 and len(PINNED_EDITS_L0101["modified"]) == 2 \
        and len(PINNED_EDITS_L0101["new"]) == 22 and len(PINNED_EDITS_L0101["files"]) == 3
    assert {cid for cid in PINNED_EDITS_L0101["new"]} <= set(INSERTED_CELL_IDS)
    assert _pinned_l0101_layer_errors() == []
    assert core_files_errors(base, REPO, keys=["01"]) == []


def test_neg_l0101_pinned_detectors(base, tmp_path):
    """L01-01, детекторы: подмена sha новой ячейки, лишняя новая ячейка, потеря записи удаления,
    подмена якоря, id вне INSERTED_CELL_IDS — красные."""
    ai = _load_module_copy()
    ai.PINNED_EDITS_L0101["new"]["l01-01-block-code"]["sha256"] = "0" * 64
    assert ai._pinned_l0101_layer_errors(), "подмена sha новой ячейки L01-01 не поймана"

    ai2 = _load_module_copy()
    ai2.PINNED_EDITS_L0101["new"]["l01-01-extra"] = {"task": L0101_TASK}
    assert ai2._pinned_l0101_layer_errors(), "лишняя новая ячейка L01-01 не поймана"

    ai3 = _load_module_copy()
    ai3.INSERTED_CELL_IDS = frozenset(x for x in ai3.INSERTED_CELL_IDS if x != "l01-01-why")
    assert ai3._pinned_l0101_layer_errors(), "id вне INSERTED_CELL_IDS не пойман"

    ai4 = _load_module_copy()
    del ai4.PINNED_EDITS_L0101["deleted"]["V_4R2YA10pzJ"]
    assert ai4._pinned_l0101_layer_errors(), "потеря записи удаления не поймана"

    ai5 = _load_module_copy()
    ai5.PINNED_EDITS_L0101["new"]["l01-01-block-code"]["after"] = "l01-01-why"
    assert ai5._pinned_l0101_layer_errors(), "подмена якоря не поймана"
