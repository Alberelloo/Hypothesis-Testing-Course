"""Сборщик практики из каркаса и кейса (ENV-34b; спека ENV-34, разделы B–D) — `python -m practice_kit build`.

Стадии: данные (DGP: сид — поиск по requires и P1–P8) → код (каркас: инструменты, эталоны, проверки) → числа
(реестр: условия плана, константы, выходы шагов) → текст (блоки стадии text подставляются плейсхолдерами) →
сборка и исполнение ноутбука → валидация → комплект. Ядро — только исполнение; без сети и без вызова модели.

Что детерминировано: сид, таблицы, числа реестра, тексты, байты ноутбука, student-версии и манифеста — две сборки
в одном окружении от тех же исходников совпадают побайтно; вывод ячеек не зависит от опций pandas/numpy
вызывающего процесса (`_canonical_options`, ENV-65). Что описывает окружение, а не комплект: `env`
(версии python / numpy / pandas) и `source.commit`.

Валидация (любой провал — `BuildError`, комплект не записывается):
  * каркас — валидатор 34a без ошибок и предупреждений, плейсхолдеры разрешаются в реестры;
  * данные — requires каркаса и правдоподобие P1–P10 зелёные, сид-устойчивость не ниже объявленной;
  * код — эталон каждого шага публикует ровно объявленные ключи NUMBERS, машинные проверки шага исполнены;
  * текст — плейсхолдеров не осталось; числа markdown только из реестра или allowed_constants (ENV-135); нет
    запрещённых оборотов, имён старых практик и сетевых обращений в ячейках (ENV-142);
  * структура — `analyze_practice` и student-версия через `student_notebook` с детекторами C.1/C.2 (ENV-133).
"""
import argparse
import ast
import base64
import contextlib
import hashlib
import io
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tokenize
import tomllib
from pathlib import Path

from . import dgp as DGP
from . import dgp_prepay as DGP_PREPAY
from . import enrich
from . import schema as S
from . import refs as R
from .validate import NUMBERS_MISSING, NumbersError, numbers_keys, numbers_problem, validate

KIT = S.ROOT / "practice-kit"
OUT_ROOT = KIT / "out"
CASE_SCHEMA = "practice-case/2"
DOMAIN_SCHEMA = "practice-domain/1"
MANIFEST_SCHEMA = "practice-kit-manifest/1"
CASE_KEYS = frozenset(("schema", "id", "version", "title", "domain", "skeleton", "seed", "brief", "context",
                       "params", "data", "expect"))
CASE_OPTIONAL = frozenset(("plan", "dgp", "seed_select"))   # P1-04: [plan]; P1-05: dgp — id генератора (нет = ecom-checkout/1);
#                                                           PF-6-2: [[seed_select]] — отбор основного сида по наблюдаемым метрикам
CONTEXT_KEYS = frozenset(("history", "change", "owner", "risk", "units", "if_primary_significant",
                          "if_primary_missed", "next_step_hold", "next_step_rollout"))
CONTEXT_OPTIONAL = frozenset(("if_harm_detected", "if_harm_missed", "if_ni_failed", "if_ni_proven"))
PARAM_KEYS = frozenset(("p_base", "effect_primary", "guard_base", "effect_guard", "share_b", "alpha", "power",
                        "mde_abs", "ni_margin", "srm_threshold", "n_dup_rows", "n_both_groups", "mobile_share"))
DATA_KEYS = frozenset(("users_per_day", "days", "start_date"))
EXPECT_KEYS = frozenset(("primary_significant", "guard_harm_detected", "ni_proven"))
PLAN_KEYS = frozenset(("metrics", "fields", "show", "decision_rule", "srm_rule"))
PLAN_METRIC_KEYS = frozenset(("role", "metric", "kind", "unit"))
PLAN_METRIC_KINDS = ("share", "value", "ratio", "percentile")
DOMAIN_KEYS = frozenset(("schema", "id", "version", "title", "entities", "dgp", "mc", "p7", "seed", "fmt",
                         "tables", "plausible"))
DOMAIN_OPTIONAL = frozenset(("dgp_prepay",))   # P1-05: секция второго генератора (ecom-prepay/1)
DGP_IDS = (DGP.DGP_ID, DGP_PREPAY.DGP_ID)
TOOLS_P1_05_MARKER = "# ---- P1-05: инструменты сценария предоплаты"
TOOLS_PF21_MARKER = "# ---- PF-2-1: типизированные инструменты П2"
# P1-09 §4.3: "error" — голый DataFrame в конце ячейки → BuildError (волна 2 включила);
# "allow" — прежний execute_result.
P1_DF_RESULT = "error"
TOL = 1e-12
ID_RX = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
BuildError = S.build_error()

# Преамбула ноутбука: импорты, инструменты каркаса (файл kit/tools.py целиком) и реестр чисел.
PREAMBLE_HEAD = """# Инструменты каркаса и реестр чисел. Числа шагов публикуются в реестр и уходят в numbers.json.
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
"""
PREAMBLE_TAIL = '''


# ---- реестр чисел: каждое число тетради публикуется шагом; текст для тетради считается из значения
REGISTRY = {}
_CELL = {"id": None}          # id текущей ячейки — ставит сборщик перед исполнением


def publish(key, value, fmt="f4", kind="output"):
    """Занести число шага в реестр и вернуть значение — чтобы присвоить его переменной шага."""
    REGISTRY[key] = {"key": key, "value": value, "fmt": fmt, "kind": kind, "cell": _CELL["id"],
                     "text": format_number(value, fmt)}
    return value
'''

# P1-09 §4.7.3: типизированная копия хвоста преамбулы для /4 (P1). Тело publish — то же, что в
# PREAMBLE_TAIL (байты П2–П7 не трогаем): добавлены аннотации и докстринг.
PREAMBLE_TAIL_V4 = '''


# ---- реестр чисел: каждое число тетради публикуется шагом; текст для тетради считается из значения
REGISTRY = {}
_CELL = {"id": None}          # id текущей ячейки — ставит сборщик перед исполнением


def publish(key: str, value: float | int | str, fmt: str = "f4", kind: str = "output") -> float | int | str:
    """Публикует число в реестр тетради и возвращает исходное значение — так оно печатается в тексте и попадает в numbers.json."""
    REGISTRY[key] = {"key": key, "value": value, "fmt": fmt, "kind": kind, "cell": _CELL["id"],
                     "text": format_number(value, fmt)}
    return value
'''


# ---------------------------------------------------------------- входы
def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _read(path):
    return path.read_bytes()


def _load_toml(path):
    try:
        return tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError, UnicodeDecodeError) as exc:
        raise BuildError(f"{path}: не читается как TOML: {exc}")


def _check_keys(doc, required, where, optional=frozenset()):
    allowed = set(required) | set(optional)
    unknown = sorted(k for k in doc if k not in allowed)
    if unknown:
        raise BuildError(f"{where}: неизвестные поля {unknown}; допустимы только {sorted(allowed)}")
    missing = sorted(set(required) - doc.keys())
    if missing:
        raise BuildError(f"{where}: нет обязательных полей {missing}")


def _validate_plan(case, entities, where):
    """Необязательная таблица `[plan]` кейса (P1-04, §4): метрики, поля плана, показ и правила."""
    plan = case["plan"]
    _check_keys(plan, PLAN_KEYS, f"{where}: case.plan")
    metrics = plan["metrics"]
    if not isinstance(metrics, list) or not metrics:
        raise BuildError(f"{where}: case.plan.metrics — непустой список метрик плана")
    roles = []
    for i, m in enumerate(metrics):
        if not isinstance(m, dict):
            raise BuildError(f"{where}: case.plan.metrics[{i}] — таблица {{role, metric, kind, unit}}")
        _check_keys(m, PLAN_METRIC_KEYS, f"{where}: case.plan.metrics[{i}]")
        if not isinstance(m["role"], str) or not m["role"].strip():
            raise BuildError(f"{where}: case.plan.metrics[{i}].role — непустая строка")
        if m["metric"] not in entities:
            raise BuildError(f"{where}: case.plan.metrics[{i}].metric = {m['metric']!r} — нет в entities домена")
        if m["kind"] not in PLAN_METRIC_KINDS:
            raise BuildError(f"{where}: case.plan.metrics[{i}].kind = {m['kind']!r} — не из {list(PLAN_METRIC_KINDS)}")
        if not isinstance(m["unit"], str) or not m["unit"].strip():
            raise BuildError(f"{where}: case.plan.metrics[{i}].unit — непустая строка")
        roles.append(m["role"])
    if len(set(roles)) != len(roles):
        raise BuildError(f"{where}: case.plan.metrics — роли метрик повторяются: {roles}")
    fields = plan["fields"]
    if not isinstance(fields, dict):
        raise BuildError(f"{where}: case.plan.fields — таблица чисел")
    if not all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in fields.values()):
        raise BuildError(f"{where}: case.plan.fields — значения только числа")
    show = plan["show"]
    if not isinstance(show, list) or not all(isinstance(k, str) for k in show):
        raise BuildError(f"{where}: case.plan.show — список ключей [params]/[data]")
    known = set(case["params"]) | set(case["data"])
    unknown_show = [k for k in show if k not in known]
    if unknown_show:
        raise BuildError(f"{where}: case.plan.show — ключей нет в params/data: {unknown_show}")
    for key in ("decision_rule", "srm_rule"):
        if not isinstance(plan[key], str) or not plan[key].strip():
            raise BuildError(f"{where}: case.plan.{key} — непустая строка")


def resolve_case(ref):
    """id кейса, каталог кейса или путь к case.toml → путь к case.toml."""
    for cand in (KIT / "cases" / str(ref) / "case.toml", KIT / "cases" / str(ref),
                 Path(str(ref)), Path(str(ref)) / "case.toml"):
        if cand.is_file() and cand.name == "case.toml":
            return cand.resolve()
    raise BuildError(f"кейс {ref!r} не найден: ожидается id, каталог или путь к case.toml в practice-kit/cases/")


def _case_dgp_id(case):
    """id генератора кейса: необязательный `case.dgp`, отсутствие = прежний `ecom-checkout/1`."""
    return str(case.get("dgp", DGP.DGP_ID))


def _dgp_module(case):
    """Модуль генератора по id кейса (диспетчер generate/search_seed/stability)."""
    ident = _case_dgp_id(case)
    if ident == DGP_PREPAY.DGP_ID:
        return DGP_PREPAY
    if ident == DGP.DGP_ID:
        return DGP
    raise BuildError(f"case.dgp = {ident!r}: неизвестный генератор, допустимы {list(DGP_IDS)}")


def _dgp_path(case, domain):
    """Путь (от practice-kit/) к модулю фактического генератора — для sha манифеста."""
    return domain["dgp_prepay"]["path"] if _case_dgp_id(case) == DGP_PREPAY.DGP_ID else domain["dgp"]["path"]


def _drop_comment_lines(source: str) -> str:
    """Убрать из текста Python строки, целиком занятые комментарием (`# …`).

    P1-10 §4.1: внутренние комментарии tools.py (номера задач, инварианты, имена файлов) — не текст
    тетради. Инлайн-комментарии и строки внутри докстрингов/литералов не трогаются: разбор — по токенам
    `tokenize`, а не по префиксу строки. Три и более пустых строк подряд схлопываются в две.
    """
    lines = source.split("\n")
    remove = set()
    for tok in tokenize.generate_tokens(io.StringIO(source).readline):
        if tok.type == tokenize.COMMENT and not lines[tok.start[0] - 1][: tok.start[1]].strip():
            remove.add(tok.start[0] - 1)
    out, blank = [], 0
    for i, line in enumerate(lines):
        blank = blank + 1 if not line.strip() else 0
        if i not in remove and blank <= 2:
            out.append(line)
    return "\n".join(out)


def _preamble_tools(ctx, tools=None):
    """Текст `kit/tools.py` для преамбулы ноутбука.

    tools is None — прежнее поведение (P1-05/P1-09/P1-10; схемы /2, /3 и тесты, вызывающие без skel):
    ecom-prepay/1 — шапка + блок после маркера, прочие — текст до маркера (I11).
    tools — список имён из skeleton.toml (/4, PF-00 §5.1): шапка + выбранные сегменты в порядке
    списка, разделённые S.TOOL_SEGMENT_SEP; каждая часть без строк-комментариев.
    """
    if tools is None:
        src = (KIT / ctx["domain"]["dgp"]["path"]).with_name("tools.py").read_text(encoding="utf-8")
        cut = src.find(TOOLS_P1_05_MARKER)
        if _case_dgp_id(ctx["case"]) != DGP_PREPAY.DGP_ID or cut == -1:
            return src if cut == -1 else src[:cut].rstrip("\n") + "\n"
        try:
            i_func = src.index("def sample_size")
        except ValueError:
            raise BuildError("tools.py: нет `def sample_size` — шапку преамбулы П1 не собрать")
        end = src.find(TOOLS_PF21_MARKER)
        tail = src[cut:end] if end != -1 else src[cut:]
        return _drop_comment_lines(src[:i_func]) + "\n" + _drop_comment_lines(tail.rstrip("\n") + "\n")
    src = (KIT / ctx["domain"]["dgp"]["path"]).with_name("tools.py").read_text(encoding="utf-8")
    head, segments = S.tool_segments(src)
    missing = [name for name in tools if name not in segments]
    if missing:
        raise BuildError(f"skeleton.tools: имена не определены в kit/tools.py: {', '.join(missing)}")
    return (_drop_comment_lines(head) + "\n"
            + S.TOOL_SEGMENT_SEP.join(_drop_comment_lines(segments[name]) for name in tools))


def load_inputs(case_path):
    """Читает и проверяет кейс, домен и каркас. Возвращает пути и документы."""
    case = _load_toml(case_path)
    _check_keys(case, CASE_KEYS, case_path.name, optional=CASE_OPTIONAL)
    if case["schema"] != CASE_SCHEMA:
        raise BuildError(f"{case_path}: schema = {case['schema']!r}: ожидается {CASE_SCHEMA!r}")
    if not isinstance(case["id"], str) or not ID_RX.fullmatch(case["id"]) or case["id"] != case_path.parent.name:
        raise BuildError(f"{case_path}: id = {case.get('id')!r} не совпадает с каталогом кейса")
    dgp_id = _case_dgp_id(case)
    if dgp_id not in DGP_IDS:
        raise BuildError(f"{case_path}: case.dgp = {dgp_id!r}: допустимы {list(DGP_IDS)}")
    _check_keys(case["context"], CONTEXT_KEYS, "case.context", optional=CONTEXT_OPTIONAL)
    if dgp_id == DGP_PREPAY.DGP_ID:
        _check_keys(case["params"], DGP_PREPAY.PARAM_KEYS, "case.params")
        _check_keys(case["data"], DGP_PREPAY.DATA_KEYS, "case.data")
        _check_keys(case["expect"], DGP_PREPAY.EXPECT_KEYS, "case.expect")
    else:
        _check_keys(case["params"], PARAM_KEYS, "case.params")
        _check_keys(case["data"], DATA_KEYS, "case.data")
        _check_keys(case["expect"], EXPECT_KEYS, "case.expect")
    if not all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in case["params"].values()):
        raise BuildError(f"{case_path}: params — числа")
    if not all(isinstance(v, bool) for v in case["expect"].values()):
        raise BuildError(f"{case_path}: expect — логические значения")
    if not isinstance(case["seed"], int) or case["seed"] < 0:
        raise BuildError(f"{case_path}: seed — целое неотрицательное")
    if "seed_select" in case:
        _check_seed_select(case["seed_select"], case_path.name)

    domain_path = KIT / "domains" / str(case["domain"]) / "domain.toml"
    if not domain_path.is_file():
        raise BuildError(f"домен {case['domain']!r}: нет {domain_path}")
    domain = _load_toml(domain_path)
    _check_keys(domain, DOMAIN_KEYS, domain_path.name, optional=DOMAIN_OPTIONAL)
    if domain["schema"] != DOMAIN_SCHEMA or domain["id"] != case["domain"]:
        raise BuildError(f"{domain_path}: schema/id домена не совпадают с кейсом")
    if dgp_id == DGP_PREPAY.DGP_ID:
        if "dgp_prepay" not in domain:
            raise BuildError(f"{domain_path}: нет секции dgp_prepay для генератора {DGP_PREPAY.DGP_ID!r}")
        if domain["dgp_prepay"]["id"] != DGP_PREPAY.DGP_ID:
            raise BuildError(f"{domain_path}: dgp_prepay.id = {domain['dgp_prepay']['id']!r}, "
                             f"а генератор {DGP_PREPAY.DGP_ID!r}")
    elif domain["dgp"]["id"] != DGP.DGP_ID:
        raise BuildError(f"{domain_path}: dgp.id = {domain['dgp']['id']!r}, а генератор {DGP.DGP_ID!r}")
    if "plan" in case:
        _validate_plan(case, domain["entities"], case_path.name)
    skel_dir = KIT / "skeletons" / str(case["skeleton"])
    skel = _load_toml(skel_dir / "skeleton.toml")
    return {"case_path": case_path, "case": case, "domain_path": domain_path, "domain": domain,
            "skel_dir": skel_dir, "skel": skel}


SEED_SELECT_KEYS = frozenset(("id", "metric", "lo", "hi"))
SEED_SELECT_METRICS = frozenset(("p_naive_primary", "effect_naive_primary"))   # PF-6-2: observed наивного теста по строкам


def _check_seed_select(rows, where):
    """PF-6-2 (P6-01 §10.2): необязательная таблица `[[seed_select]]` — отбор основного сида по наблюдаемым метрикам.

    Строка `{id, metric, lo, hi}`: id — непустая строка без повторов; metric — ключ `observed` истины из
    SEED_SELECT_METRICS (DGP считает эти метрики только для кейсов с таблицей); lo, hi — числа, lo ≤ hi.
    Таблица действует только на основной сид в `dgp.search_seed` (в tries — `select:<id>`); в устойчивость не входит.
    """
    if not isinstance(rows, list) or not rows:
        raise BuildError(f"{where}: case.seed_select — непустая таблица {{id, metric, lo, hi}}")
    ids = []
    for i, row in enumerate(rows):
        if not isinstance(row, dict):
            raise BuildError(f"{where}: case.seed_select[{i}] — таблица {{id, metric, lo, hi}}")
        _check_keys(row, SEED_SELECT_KEYS, f"{where}: case.seed_select[{i}]")
        if not isinstance(row["id"], str) or not row["id"].strip():
            raise BuildError(f"{where}: case.seed_select[{i}].id — непустая строка")
        if row["metric"] not in SEED_SELECT_METRICS:
            raise BuildError(f"{where}: case.seed_select[{i}].metric = {row['metric']!r} — не из {sorted(SEED_SELECT_METRICS)}")
        if not all(isinstance(row[k], (int, float)) and not isinstance(row[k], bool) for k in ("lo", "hi")) \
                or not row["lo"] <= row["hi"]:
            raise BuildError(f"{where}: case.seed_select[{i}].lo/hi — числа, lo ≤ hi")
        ids.append(row["id"])
    if len(set(ids)) != len(ids):
        raise BuildError(f"{where}: case.seed_select — id повторяются: {ids}")


def declared_numbers(skel_dir):
    """Ключи NUMBERS всех шагов каркаса: {id шага: [ключи]} — из solution/<шаг>.py.

    Разбор — тот же, что в валидаторе (`validate.numbers_keys` + `numbers_problem`, ENV-34c-fix): кортеж или список
    строковых литералов в любой раскладке, причины отказов те же. До ENV-34c-fix объявление читалось построчной
    регэксплой «четыре пробела, ключ, запятая», и кортеж в одну строку, который валидатор пропускал,
    падал здесь с «NUMBERS пуст или ключи повторяются».
    """
    out = {}
    for path in sorted((skel_dir / "solution").glob("*.py")):
        src = path.read_text(encoding="utf-8")
        try:
            decl = numbers_keys(ast.parse(src))
        except SyntaxError as exc:
            raise BuildError(f"{path}: файл не разбирается — {exc}")
        except NumbersError as exc:
            raise BuildError(f"{path}: {exc.reason} (строка {exc.line})")
        if decl is None:
            raise BuildError(f"{path}: {NUMBERS_MISSING}")
        problem = numbers_problem(decl)
        if problem is not None:
            raise BuildError(f"{path}: {problem[1]} (строка {problem[0]})")
        out[path.stem] = [key for _line, key in decl.keys]
    return out


# ---------------------------------------------------------------- план и данные
def _plan(case, entities):
    """`data/plan.json` — условия плана до данных.

    Кейс с необязательной таблицей `[plan]` (P1-04, §4) отдаёт план как есть: список метрик с именами домена,
    показываемые ключи `[params]`/`[data]`, скалярные поля плана и правила. Без `[plan]` — прежний словарь
    дословно (П2–П7, байты `data/plan.json` не меняются).
    """
    if "plan" in case:
        raw = case["plan"]
        plan = {"metrics": [{"role": str(m["role"]), "name": entities[m["metric"]], "kind": str(m["kind"]),
                             "unit": str(m["unit"])} for m in raw["metrics"]]}
        for key in raw["show"]:
            plan[key] = case["params"][key] if key in case["params"] else case["data"][key]
        for key, value in raw["fields"].items():
            plan[key] = value
        plan["decision_rule"] = str(raw["decision_rule"])
        plan["srm_rule"] = str(raw["srm_rule"])
        return plan
    p, d = case["params"], case["data"]
    return {
        "metric_primary": entities["metric_primary"],
        "metric_secondary": entities["metric_secondary"],
        "metric_guard": entities["metric_guard"],
        "primary_two_sided": True,
        "secondary_family_size": 1,
        "p_base": float(p["p_base"]),
        "mde_abs": float(p["mde_abs"]),
        "share_b": float(p["share_b"]),
        "alpha": float(p["alpha"]),
        "power": float(p["power"]),
        "ni_margin": float(p["ni_margin"]),
        "srm_threshold": float(p["srm_threshold"]),
        "users_per_day": int(d["users_per_day"]),
        "days": int(d["days"]),
        "start_date": str(d["start_date"]),
        "decision_rule": ("rollout, если по основной метрике двусторонний p-value ниже alpha и нижняя граница "
                          "интервала уровня 1 − alpha выше нуля, а по контрольной метрике неухудшение доказано: "
                          "верхняя граница одностороннего интервала не выше ni_margin; иначе hold"),
        "srm_rule": "p-value критерия хи-квадрат против сплита плана ниже srm_threshold — эффекты не считаются",
    }


make_plan = _plan     # прежнее имя для внешних вызовов


def _dump_json(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2) + "\n"


def _write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, str):
        data = data.encode("utf-8")
    path.write_bytes(data)


# ---------------------------------------------------------------- исполнение кода ячейки
# Печать numpy «как во свежем интерпретаторе»: открытых умолчаний numpy не хранит, таблица сверяется с
# np.get_printoptions() свежего процесса в tests/test_ENV65.py.
_NUMPY_PRINT_DEFAULTS = {"precision": 8, "threshold": 1000, "edgeitems": 3, "linewidth": 75, "suppress": False,
                         "nanstr": "nan", "infstr": "inf", "sign": "-", "formatter": None, "floatmode": "maxprec",
                         "legacy": False, "override_repr": None}


@contextlib.contextmanager
def _canonical_options():
    """Ячейки исполняются с опциями процесса «как во свежем интерпретаторе» (ENV-136, ENV-65).

    Вывод `exec_cell` (to_string таблиц, repr массивов) зависит от глобальных опций pandas и печати numpy. Внутри
    блока они — умолчания: `reset_option("all")` pandas (под `ignore` — для устаревших опций он предупреждает) и
    `_NUMPY_PRINT_DEFAULTS`; фильтры warnings изолированы. Состояние вызывающего процесса (например, pytest, где
    `display.float_format` оставил чужой тест) возвращается на выходе, в том числе при падении ячейки — иначе
    сборка in-process отличалась бы от CLI-сборки.
    """
    import copy
    import warnings
    import numpy as np
    import pandas as pd
    config = pd._config.config
    saved_pd = copy.deepcopy(config._global_config)
    saved_np = np.get_printoptions()
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            pd.reset_option("all")
        np.set_printoptions(**{k: v for k, v in _NUMPY_PRINT_DEFAULTS.items() if k in saved_np})
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            yield
    finally:
        config._global_config.clear()
        config._global_config.update(saved_pd)
        np.set_printoptions(**saved_np)


def _repr(value):
    if value is None:
        return None
    if hasattr(value, "to_string") and callable(getattr(value, "to_string")):
        return value.to_string()
    return repr(value)


def _mpl_agg():
    """matplotlib → Agg (P1-07 §6): фигуры собираются после ячейки, без GUI. Нет matplotlib — None."""
    try:
        import matplotlib
    except Exception:                     # noqa: BLE001 — matplotlib не установлен: фигур нет
        return None
    try:
        if str(matplotlib.get_backend()).lower() != "agg":
            matplotlib.use("Agg", force=True)
    except Exception:                     # noqa: BLE001 — backend уже зафиксирован: работаем как есть
        pass
    return matplotlib


def _mpl_figures():
    """Открытые фигуры matplotlib в порядке Gcf — как inline-backend ноутбука после ячейки."""
    try:
        from matplotlib._pylab_helpers import Gcf
    except Exception:                     # noqa: BLE001
        try:
            from matplotlib._pylab_states import Gcf      # имя из P1-07 §6 (в matplotlib 3.10 — _pylab_helpers)
        except Exception:                 # noqa: BLE001
            return []
    managers = getattr(Gcf, "get_all_fig_managers", None)
    return [m.canvas.figure for m in managers()] if callable(managers) else []


def _png_repack(png):
    """PNG (после Pillow) → PNG с IDAT, пережатым `zlib.compress(raw, 6)` — байты одинаковы на Windows и Linux.

    Pillow выравнивает пиксели и фильтры scanline между ОС, но его zlib-поток всё ещё различается
    (Windows 42473 против Linux 48032 байт IDAT на тех же данных); `zlib.compress` из Python на обоих
    окружениях (zlib 1.3.1) даёт идентичный поток. IHDR и прочие чанки не меняются.
    """
    import struct
    import zlib
    sig = b"\x89PNG\r\n\x1a\n"
    if not png.startswith(sig):
        raise ValueError("не PNG")
    chunks, i = [], 8
    while i < len(png):
        length = struct.unpack(">I", png[i:i + 4])[0]
        chunks.append((png[i + 4:i + 8], png[i + 8:i + 8 + length]))
        i += 12 + length
    raw = zlib.decompress(b"".join(data for typ, data in chunks if typ == b"IDAT"))

    def chunk(typ, data):
        return struct.pack(">I", len(data)) + typ + data + struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)

    out = [sig]
    idat_done = False
    for typ, data in chunks:
        if typ == b"IDAT":
            if not idat_done:
                out.append(chunk(b"IDAT", zlib.compress(raw, 6)))
                idat_done = True
            continue
        out.append(chunk(typ, data))
    return b"".join(out)


def _figure_png(fig):
    """PNG фигуры (base64): ширина не меньше 1200 px — dpi поднимается, если фигура уже (P1-07 I6).

    P1-07-5c: байты PNG от matplotlib.savefig различаются между ОС (сжатие/метаданные) при одинаковых
    пикселях — перекодируем через Pillow (Image.open → save PNG), а затем пережимаем IDAT через
    `zlib.compress(raw, 6)` (Pillow-поток на Windows и Linux тоже различается), чтобы sha teacher
    совпадал на Windows и Linux CI. Pillow — зависимость matplotlib; импорт в try: нет Pillow/сбой —
    остаются байты matplotlib.
    """
    width = float(fig.get_figwidth())
    dpi = float(fig.get_dpi())
    if width > 0 and width * dpi < 1200:
        dpi = math.ceil(1200.0 / width)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=dpi)
    raw = buf.getvalue()
    try:
        from PIL import Image
        with Image.open(io.BytesIO(raw)) as img:
            out = io.BytesIO()
            img.save(out, format="PNG")
        raw = out.getvalue()
    except Exception:                     # noqa: BLE001 — Pillow нет/сбой: не ломать сборку
        return base64.b64encode(raw).decode("ascii")
    try:
        raw = _png_repack(raw)
    except Exception:                     # noqa: BLE001 — перепаковка не удалась: остаются байты Pillow
        pass
    return base64.b64encode(raw).decode("ascii")


def _close_figure(fig):
    try:
        import matplotlib.pyplot as plt
        plt.close(fig)
    except Exception:                     # noqa: BLE001 — закрытие не должно ронять ячейку
        pass


def _table_html(obj):
    """HTML таблицы для display_data (P1-08 §4.3): `border="1"` даёт сетку, `style="…"` снимается.

    GitHub режет инлайновые стили; `border` — атрибут, без CSS. `index=False` — без служебного индекса.
    """
    return re.sub(r'\sstyle="[^"]*"', "", obj.to_html(index=False, border=1))


def _display_data(obj):
    """display(obj) → data вывода ноутбука.

    Figure → PNG, объект с `to_html` (DataFrame/Series) → `text/html` + `text/plain` (P1-08 §4.3),
    `IPython.display.Markdown/HTML` → свой MIME, прочее → text/plain.
    """
    if obj is None:
        return None
    cls = type(obj)
    if cls.__name__ == "Figure" and str(cls.__module__).startswith("matplotlib"):
        data = {"image/png": _figure_png(obj), "text/plain": repr(obj)}
        _close_figure(obj)               # явный display не должен повториться сбором Gcf после ячейки
        return data
    if hasattr(obj, "to_html") and callable(getattr(obj, "to_html")) and hasattr(obj, "to_string"):
        # P1-08 §4.3: таблица — html (сетка, читается GitHub/nbconvert/Jupyter) + текстовый близнец
        return {"text/html": _table_html(obj), "text/plain": obj.to_string(index=False)}
    try:
        from IPython.display import HTML, Markdown
    except Exception:                     # noqa: BLE001 — IPython нет: только text/plain
        HTML = Markdown = None
    if Markdown is not None and isinstance(obj, Markdown):
        return {"text/markdown": str(obj.data)}
    if HTML is not None and isinstance(obj, HTML):
        return {"text/html": str(obj.data)}
    return {"text/plain": _repr(obj)}


def exec_cell(ns, source, cell_id, df_result="allow"):
    """Исполняет код ячейки как ноутбук: последний оператор-выражение → результат. Возвращает outputs.

    Печать и результат — выводы ячейки; stderr уходит выводом `stderr` (как в ноутбуке), исключение — наверх.
    P1-07 §6: в `ns` инъецируется `display(obj)`; `display(Figure)` и фигуры matplotlib, оставшиеся открытыми
    после ячейки (Gcf, backend Agg), → `display_data {image/png, text/plain}`; `IPython.display.Markdown/HTML` →
    `text/markdown | text/html`. P1-08 §4.3: `display(DataFrame)` (объект с `to_html`) →
    `display_data {text/html, text/plain}` — html с сеткой (`border="1"`), без `style="…"`, plain — `to_string`.
    P1-09 §4.3: при `df_result="error"` голый DataFrame последним выражением — `BuildError` (оберните в
    `display(...)`): в тетради тогда нет html-таблицы; по умолчанию `"allow"` — прежний `execute_result`.
    Порядок выводов — порядок печати и display; без display выводы прежние
    (stderr → stdout → execute_result), поэтому байты П2–П7 не меняются.
    """
    ns.setdefault("_CELL", {"id": None})["id"] = cell_id
    tree = ast.parse(source)
    last = None
    if tree.body and isinstance(tree.body[-1], ast.Expr):
        last = ast.Expression(tree.body.pop().value)
    out, err = io.StringIO(), io.StringIO()
    result = None
    shown = []                   # stream/display_data в порядке появления
    out_pos = err_pos = 0

    def flush(data=None):
        nonlocal out_pos, err_pos
        text = err.getvalue()[err_pos:]
        if text:
            shown.append({"output_type": "stream", "name": "stderr", "text": text})
            err_pos += len(text)
        text = out.getvalue()[out_pos:]
        if text:
            shown.append({"output_type": "stream", "name": "stdout", "text": text})
            out_pos += len(text)
        if data is not None:
            shown.append({"output_type": "display_data", "data": data, "metadata": {}})

    def display(*objs):
        for obj in objs:
            data = _display_data(obj)
            if data is not None:
                flush(data)

    ns["display"] = display
    _mpl_agg()
    import warnings
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err), warnings.catch_warnings():
        # Agg-показ фигуры: plt.show() в неинтерактивном backend — не ошибка и не вывод ячейки
        warnings.filterwarnings("ignore", message=r".*non-interactive.*")
        exec(compile(tree, f"<{cell_id}>", "exec"), ns)
        if last is not None:
            value = eval(compile(last, f"<{cell_id}>", "eval"), ns)
            if df_result == "error" and hasattr(value, "to_html"):
                raise BuildError(f"{cell_id}: DataFrame как результат ячейки — оберните в display(...): "
                                 f"в тетради нет html-таблицы (P1-09 I3)")
            result = _repr(value)
    # фигуры, оставшиеся открытыми после ячейки (plt.plot / plt.show) — как inline-backend ноутбука
    for fig in _mpl_figures():
        data = _display_data(fig)
        if data is not None:
            flush(data)
    if not shown:
        outputs = []
        if err.getvalue():
            outputs.append({"output_type": "stream", "name": "stderr", "text": err.getvalue()})
        if out.getvalue():
            outputs.append({"output_type": "stream", "name": "stdout", "text": out.getvalue()})
    else:
        outputs = shown
        if err.getvalue()[err_pos:]:
            outputs.append({"output_type": "stream", "name": "stderr", "text": err.getvalue()[err_pos:]})
        if out.getvalue()[out_pos:]:
            outputs.append({"output_type": "stream", "name": "stdout", "text": out.getvalue()[out_pos:]})
    if result is not None:
        outputs.append({"output_type": "execute_result", "execution_count": None, "data": {"text/plain": result},
                        "metadata": {}})
    return outputs


def _strip_docstring(source):
    """Исходник без модульной докстроки: контракт файла — разработчику, в ноутбуке он не нужен."""
    tree = ast.parse(source)
    if tree.body and isinstance(tree.body[0], ast.Expr) and isinstance(tree.body[0].value, ast.Constant) \
            and isinstance(tree.body[0].value.value, str):
        return "\n".join(source.split("\n")[tree.body[0].end_lineno:]).lstrip("\n")
    return source


def _split_opener(text):
    """self-фаза: `(открыватель — заголовок и врезка `>`, задача — остальное)`."""
    lines = text.split("\n")
    i = 1
    while i < len(lines) and not lines[i].strip():
        i += 1
    while i < len(lines) and lines[i].startswith(">"):
        i += 1
    return "\n".join(lines[:i]).strip(), "\n".join(lines[i:]).strip()


def _tokens(text):
    """Числовые токены `[(токен, значение, значащих цифр, строка)]` — токенизатор env/practice.py."""
    env = S.env_practice()
    out = []
    for line_no, line in enumerate(text.split("\n"), 1):
        clean = S.PLACEHOLDER_RX.sub(lambda m: " " * len(m.group(0)), line)
        out.extend((tok, value, sig, line_no) for tok, value, _unit, sig in env._iter_numbers(env._normalize(clean)))
    return out


def _same(a, b):
    try:
        return math.isclose(float(a), float(b), rel_tol=0.0, abs_tol=TOL)
    except (TypeError, ValueError):
        return a == b


# ---------------------------------------------------------------- сборка ячеек
def assemble(ctx, blocks):
    """Ячейки ноутбука по порядку блоков каркаса; markdown — с плейсхолдерами (подстановка после исполнения)."""
    skel, skel_dir = ctx["skel"], ctx["skel_dir"]
    if skel.get("schema") == S.SCHEMA_V4:
        return _assemble_v4(ctx, blocks)
    if skel.get("schema") == S.SCHEMA_V3:
        return _assemble_v3(ctx, blocks)
    cells = []

    def md(source, practice):
        cells.append({"cell_type": "markdown", "id": "", "metadata": {"practice": practice}, "source": source})

    def code(source, practice, extra=None):
        cell = {"cell_type": "code", "id": "", "metadata": {"practice": practice}, "execution_count": None,
                "outputs": [], "source": source}
        if extra:
            cell["metadata"].update(extra)
        cells.append(cell)

    def read(ref):
        return (skel_dir / ref).read_text(encoding="utf-8")

    def rubric(block, practice):
        text = read(block["step"]["rubric"])
        md(f'<details>\n<summary>Рубрика шага</summary>\n\n{text.strip()}\n\n</details>', practice)

    def step_files(block):
        solution = _strip_docstring(read(block["step"]["solution"]))
        check = _strip_docstring(read(block["step"]["check"]))
        return solution, check

    for block in skel["block"]:
        if "kind" in block:
            meta = {"id": block["id"], "title": block["title"], "minutes": block["minutes"], "kind": block["kind"]}
            if "bank" in block:
                meta["bank"] = block["bank"]
            text = read(block["text"])
            discussion = blocks.get(f"{block['id']}.discussion", "")
            task_llm = blocks.get(f"{block['id']}.task", "")
            if block["kind"] == "self":
                head, task = _split_opener(text)
                md(head, meta)
                md(f"{task}\n\n{task_llm}".strip(), {"role": "task"})
                solution, check = step_files(block)
                code(solution, {"role": "task"}, {"tags": ["solution"]})
                code(check, {"role": "task"}, {"tags": ["check"]})
                rubric(block, {"role": "task"})
                md(f"### Разбор эталона\n\n{discussion}", {"role": "task"})
            elif block["kind"] == "checkpoint":
                md(f"{text}\n\n{task_llm}".strip(), meta)
                solution, check = step_files(block)
                code(f"# @title Решение (нажмите, чтобы раскрыть)\n{solution}", {"role": "solution"},
                     {"tags": ["solution"], "cellView": "form", "jupyter": {"source_hidden": True}})
                code(check, {"role": "check"}, {"tags": ["check"]})
                rubric(block, {"role": "discussion"})
                md(f'<details>\n<summary>Разбор</summary>\n\n{discussion}\n\n</details>', {"role": "discussion"})
            else:
                md(text.strip(), meta)
        else:
            md(read(block["text"]).strip(), {"role": "task"})
    # Преамбула — сразу после открывателя первой фазы: инструменты и реестр объявлены до любого шага.
    tools = _preamble_tools(ctx)
    cells.insert(1, {"cell_type": "code", "id": "", "execution_count": None, "outputs": [],
                     "metadata": {"practice": {"role": "task"}, "tags": ["tool"]},
                     "source": PREAMBLE_HEAD + tools.strip("\n") + PREAMBLE_TAIL})
    for i, cell in enumerate(cells):
        cell["id"] = f"cell-{i:03d}"
    return cells


def _assemble_v3(ctx, blocks):
    """Ячейки practice-skeleton/3: brief → ticket → преамбула → справочник → case × N → submission.

    Teacher-only: solution (скрытая форма), check, рубрика и разбор — только внутри case.
    """
    skel, skel_dir = ctx["skel"], ctx["skel_dir"]
    cells = []

    def md(source, practice):
        cells.append({"cell_type": "markdown", "id": "", "metadata": {"practice": practice}, "source": source})

    def code(source, practice, extra=None):
        cell = {"cell_type": "code", "id": "", "metadata": {"practice": practice}, "execution_count": None,
                "outputs": [], "source": source}
        if extra:
            cell["metadata"].update(extra)
        cells.append(cell)

    def read(ref):
        return (skel_dir / ref).read_text(encoding="utf-8")

    def rubric(block):
        text = read(block["step"]["rubric"])
        md(f'<details>\n<summary>Рубрика шага</summary>\n\n{text.strip()}\n\n</details>', {"role": "discussion"})

    def step_files(block):
        solution = _strip_docstring(read(block["step"]["solution"]))
        check = _strip_docstring(read(block["step"]["check"]))
        return solution, check

    ticket_at = None
    for block in skel["block"]:
        if "kind" in block:
            meta = {"id": block["id"], "title": block["title"], "kind": block["kind"]}
            text = read(block["text"]).strip()
            if block["kind"] == "case":
                task_llm = blocks.get(f"{block['id']}.task", "")
                md(f"{text}\n\n{task_llm}".strip(), meta)
                solution, check = step_files(block)
                code(f"# @title Решение (нажмите, чтобы раскрыть)\n{solution}", {"role": "solution"},
                     {"tags": ["solution"], "cellView": "form", "jupyter": {"source_hidden": True}})
                code(check, {"role": "check"}, {"tags": ["check"]})
                rubric(block)
                md(f'<details>\n<summary>Разбор</summary>\n\n{blocks.get(block["id"] + ".discussion", "")}\n\n</details>',
                   {"role": "discussion"})
            else:
                md(text, meta)
                if block["kind"] == "ticket":
                    ticket_at = len(cells)
        else:
            md(read(block["text"]).strip(), {"role": "task"})
    if ticket_at is None:
        raise BuildError("каркас /3 без открывателя ticket")
    # Преамбула — после ticket, перед справочником: постановка и билет без кода.
    tools = _preamble_tools(ctx)
    cells.insert(ticket_at, {"cell_type": "code", "id": "", "execution_count": None, "outputs": [],
                             "metadata": {"practice": {"role": "task"}, "tags": ["tool"]},
                             "source": PREAMBLE_HEAD + tools.strip("\n") + PREAMBLE_TAIL})
    for i, cell in enumerate(cells):
        cell["id"] = f"cell-{i:03d}"
    return cells


PART_MARK_RX = re.compile(r"^\s*#\s*%%(.*)$")


def _split_solution(source, where=""):
    """Эталон шага → части по строкам `# %% <заголовок>`: `[(заголовок части, код части), …]`.

    `# %%` — процент-конвенция Jupyter/VS Code; текст после маркера — обязательный заголовок части.
    Код до первого маркера не становится отдельной частью: он приклеивается к части 1 — иначе нарративы
    `<шаг>.n<k>` съезжают на часть (P1-07 I12, дефект A1). Маркер без заголовка или эталон без маркеров →
    `BuildError`. Пустые части отбрасываются.
    """
    label = f"{where}: " if where else ""
    parts, prelude, cur = [], [], None
    for line in source.split("\n"):
        m = PART_MARK_RX.match(line)
        if m:
            heading = m.group(1).strip()
            if not heading:
                raise BuildError(f"{label}маркер `# %%` без заголовка — часть эталона обязана называться "
                                 f"(P1-07 I12)")
            cur = [heading, []]
            parts.append(cur)
        elif cur is None:
            prelude.append(line)
        else:
            cur[1].append(line)
    if not parts:
        raise BuildError(f"{label}в эталоне нет ни одного маркера `# %% <заголовок>` (P1-07 I12)")
    head, body = parts[0]
    code = "\n".join(body).strip("\n")
    lead = "\n".join(prelude).strip("\n")
    if lead.strip():
        code = lead + "\n\n" + code if code.strip() else lead
    merged = [(head, code)] + [(h, "\n".join(buf).strip("\n")) for h, buf in parts[1:]]
    return [(h, part) for h, part in merged if part.strip()]


def _rubric_table(rubric_text, where=""):
    """Рубрика 4×3 → markdown-таблица критериев для тетради (P1-09 §4.2, В-4).

    Колонки 1–2 `rubrics/<шаг>.md`: `**<критерий>** | • пункт<br>• пункт …`. Строки — в порядке
    `RUBRIC_ASPECTS` (по игле аспекта); ячейка 2 режется по `<br>`, каждый пункт получает префикс `• `,
    пункты склеиваются `<br>`; 2–4 пункта, иначе `BuildError`. H1 и вступление не попадают; колонки
    «Что не нужно»/«Средне» в тетрадь не рендерятся. Нет таблицы критериев → `BuildError`.
    """
    rows = []
    for line in str(rubric_text).split("\n"):
        s = line.strip()
        if not s.startswith("| **"):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if len(cells) < 2 or not cells[0]:
            continue
        items = []
        for part in re.split(r"<br\s*/?>", cells[1], flags=re.I):
            item = part.strip()
            if item.startswith(("• ", "- ", "– ")):
                item = item[2:].strip()
            if item:
                items.append(item)
        if items:
            rows.append((cells[0], items))
    if not rows:
        raise BuildError(f"{where + ': ' if where else ''}в рубрике нет таблицы критериев (P1-09 §4.2)")
    ordered = []
    for needle, _label in S.RUBRIC_ASPECTS:
        matches = [row for row in rows if needle in row[0].lower()]
        if not matches:
            raise BuildError(f"{where + ': ' if where else ''}в рубрике нет аспекта «{needle}» (P1-09 §4.2)")
        ordered.append(matches[0])
    if len(ordered) != len(rows):
        raise BuildError(f"{where + ': ' if where else ''}в рубрике лишние строки критериев (P1-09 §4.2)")
    lines = ["| Критерий | Что нужно было сделать |", "|---|---|"]
    for criterion, items in ordered:
        if not 2 <= len(items) <= 4:
            raise BuildError(f"{where + ': ' if where else ''}критерий {criterion!r}: пунктов {len(items)}, "
                             f"нужно 2–4 (P1-09 §4.2)")
        lines.append(f"| {criterion} | " + "<br>".join("• " + item for item in items) + " |")
    return "\n".join(lines)


def _assemble_v4(ctx, blocks):
    """Ячейки practice-skeleton/4: «аналитик в ноутбуке» (P1-07 §3, P1-08 §4.2, I1).

    Четыре общих открывателя — brief → data → task → criteria (студент = они + поле решения).
    Дальше teacher-only: преамбула инструментов и реестра (jupyter.source_hidden), справочник и инструменты
    (method/tool), затем шаги-кейсы. Каждый шаг — блок:

        discussion (постановка = text/<шаг>.md целиком; абзацев `<шаг>.task` больше нет — P1-08 §4.1)
        discussion (<details>Что нужно было сделать: rubrics/<шаг>.md → `_rubric_table`, таблица 2 колонки)
        для каждой части k эталона (solution/<шаг>.py по `# %%`):
            discussion (заголовок части + <шаг>.n<k> из templates, если непусто)
            solution (код части, metadata.practice.part = k)
        discussion (что получилось: <шаг>.discussion)

    P1-09 §4.5: ветки заметок («Разбор: где ошибаются и почему») больше нет — последняя ячейка
    шага = «Что получилось». Преамбула — `PREAMBLE_TAIL_V4` (типизированный publish, §4.7.3).
    Проверок `check/<шаг>.py` в тетради нет (checks_mode = "build": они исполняются на сборке, §6).
    Все ячейки шага несут metadata.practice.id = id шага — по нему сборщик исполняет проверку шага.
    """
    skel, skel_dir = ctx["skel"], ctx["skel_dir"]
    cells = []

    def md(source, practice, extra=None):
        cell = {"cell_type": "markdown", "id": "", "metadata": {"practice": practice}, "source": source}
        if extra:
            cell["metadata"].update(extra)
        cells.append(cell)

    def code(source, practice, extra=None):
        cell = {"cell_type": "code", "id": "", "metadata": {"practice": practice}, "execution_count": None,
                "outputs": [], "source": source}
        if extra:
            cell["metadata"].update(extra)
        cells.append(cell)

    def read(ref):
        return (skel_dir / ref).read_text(encoding="utf-8")

    def emit_preamble():
        """Преамбула П1 — до первого шага-кейса (блоков role=method/tool в скелете больше нет).

        P1-09 §4.7.4: `T-props`/`M-delta` удалены — преамбула встаёт после четырёх открывателей и
        перед первым шагом. P1-10 §4.2: ячейки `tools-doc` (T-code) больше нет.
        """
        nonlocal preamble_done
        if preamble_done:
            return
        tools = skel.get("tools")
        if not isinstance(tools, list):
            raise BuildError("skeleton.toml /4: поле tools обязательно (PF-00 §5.1)")
        tools = _preamble_tools(ctx, tools)
        code(PREAMBLE_HEAD + tools.strip("\n") + PREAMBLE_TAIL_V4, {"role": "tool"},
             {"tags": ["tool"], "jupyter": {"source_hidden": True}})
        preamble_done = True

    preamble_done = False
    for block in skel["block"]:
        if "kind" in block:
            kind = block["kind"]
            meta = {"id": block["id"], "title": block["title"], "kind": kind}
            text = read(block["text"]).strip()
            if kind in S.STUDENT_KINDS_V4:
                md(text, meta)
            elif kind == "case":
                emit_preamble()
                step = block["id"]
                base = {"role": "discussion", "id": step}
                md(text, {**base, "title": block["title"]})      # P1-08 §4.1: без <шаг>.task
                rubric_text = read(block["step"]["rubric"]).strip()
                table = _rubric_table(rubric_text, where=step)
                md(f'<details>\n<summary>Что нужно было сделать</summary>\n\n{table}\n\n</details>', dict(base))
                solution = _strip_docstring(read(block["step"]["solution"]))
                parts = _split_solution(solution, where=f"solution/{step}.py")
                # P1-07 I12: у каждой части эталона свой нарратив <шаг>.n<k> — число частей и число
                # непустых нарративов совпадают (иначе текст под заголовком описывал бы чужой код).
                narrative = {}
                for key, text in blocks.items():
                    m = re.fullmatch(re.escape(step) + r"\.n(\d+)", key)
                    if m and str(text).strip():
                        narrative[int(m.group(1))] = str(text).strip()
                if sorted(narrative) != list(range(1, len(parts) + 1)):
                    raise BuildError(f"{step}: частей эталона {len(parts)}, а непустых <шаг>.n<k> — "
                                     f"{sorted(narrative)}: нарратив ↔ код разъехались (P1-07 I12)")
                for k, (heading, part_src) in enumerate(parts, 1):
                    lead = narrative.get(k, "")
                    md("\n\n".join([f"### {heading}"] + ([lead] if lead else [])), dict(base))
                    code(part_src, {**base, "role": "solution", "part": k}, {"tags": ["solution"]})
                discussion = blocks.get(f"{step}.discussion", "").strip()
                if discussion:
                    md(f"### Что получилось\n\n{discussion}", dict(base))
            else:
                raise BuildError(f"блок {block['id']!r}: kind {kind!r} вне {S.KINDS_V4}")
        elif block.get("role") in ("method", "tool"):
            emit_preamble()
            role = block["role"]
            md(read(block["text"]).strip(), {"id": block["id"], "role": role, "title": block["title"]},
               {"tags": [role]})
        else:
            raise BuildError(f"блок {block.get('id')!r}: в /4 допустимы открыватели и method/tool")
    for i, cell in enumerate(cells):
        cell["id"] = f"cell-{i:03d}"
    return cells


def render_tickets_md(doc):
    """Человекочитаемая копия банка билетов: `## p1-NN · тема`, вопрос, таблица баллов 0/5/10, подсказки."""
    def esc(value):
        return str(value).replace("|", "\\|")

    lines = [f"# Билеты: {doc['practice']} (лекция {doc['lecture']})", ""]
    for card in doc["ticket"]:
        anchors = sorted(card["criteria"], key=lambda c: c["level"])
        lines += [
            f"## {card['id']} · {esc(card['topic'])}", "",
            f"**Вопрос.** {esc(card['question'])}", "",
            "| Балл | Критерий |", "|---|---|",
            *[f"| {a['level']} | {esc(a['text'])} |" for a in anchors],
            "",
            "**Подсказки экзаменатору**", "",
            *[f"- {esc(h)}" for h in card["hints"]],
            "",
        ]
    return "\n".join(lines).rstrip() + "\n"


# ---------------------------------------------------------------- реестр и текст
def collect_registry(registry, plan, case, domain, allowed):
    """numbers.json: выходы шагов (из REGISTRY), условия плана и константы. `{key: запись}`."""
    fmts = domain["fmt"]
    rows = {}
    for key, num in registry.items():
        rows[key] = dict(num)
    for key, value in plan.items():
        if not isinstance(value, (int, float)) or isinstance(value, bool) or key in rows:
            continue
        if key not in fmts:
            continue   # условие объявлено только для кода шагов — текстом тетради его называть нельзя
        from .tools import format_number
        rows[key] = {"key": key, "value": value, "text": format_number(value, fmts[key]), "cell": "data/plan.json",
                     "kind": "condition", "fmt": fmts[key]}
    for const in allowed:
        rows[const] = {"key": const, "value": float(const), "text": const, "cell": None, "kind": "constant",
                       "fmt": "str"}
    return rows


def render_values(rows, entities, case, blocks):
    values = {f"entities.{k}": v for k, v in entities.items()}
    values.update({f"case.{k}": v for k, v in case["context"].items()})
    values["case.brief"] = blocks["I"]
    values.update({f"n.{k}": r["text"] for k, r in rows.items()})
    return values

def render(text, values, where):
    def sub(m):
        name = m.group(1).strip()
        if name in values:
            return values[name]
        if name.startswith(S.REF_PLACEHOLDER_PREFIX):
            # P1-07 §4: {{ref.<id>}} → относительный href на раздел лекции; заголовок проверяется по ноутбуку
            return R.resolve(name[len(S.REF_PLACEHOLDER_PREFIX):], where=where)
        raise BuildError(f"{where}: плейсхолдер {{{{{name}}}}} не разрешается (entities / case / n / ref)")
    for _ in range(6):   # легенда кейса сама содержит имена домена: подставляем до полного разрешения
        if "{{" not in text:
            break
        newer = S.PLACEHOLDER_RX.sub(sub, text)
        if newer == text:
            break
        text = newer
    return text


TABLE_LINK_RX = re.compile(r"\[[^\]]*\]\([^)]+\)")
LINK_TARGET_RX = re.compile(r"\]\([^)]*\)")     # адреса ссылок — не «числа текста» (ENV-135 их не считает)


def check_markdown(cells, rows, allowed):
    """ENV-135 и текстовые детекторы: по всем markdown-ячейкам собранного ноутбука.

    P1-07 §4: ссылка внутри строки таблицы (|…[...](…)) — BuildError: переходы встраиваются в прозу.
    Ссылки-якоря резолвера — относительные пути (`../../../lectures/…`), сетевого обращения нет;
    посторонний https-адрес по-прежнему ловит детектор `enrich.check_text`. Адрес ссылки (относительный
    путь с цифрами «02», «%20») в проверку чисел ENV-135 не входит — как и https-URL раньше.
    """
    known = set()
    for row in rows.values():
        known.update(float(v) for _tok, v, _sig, _line in _tokens(str(row["text"])) if isinstance(v, (int, float)))
    known.update(float(c) for c in allowed)
    for cell in cells:
        if cell["cell_type"] != "markdown":
            continue
        text = cell["source"]
        where = cell["id"]
        # P1-09 §4.1: LaTeX-формулы дают «}}» вложенными фигурными скобками (\widehat{\operatorname{Var}});
        # остаток плейсхолдера — это совпадение PLACEHOLDER_RX ({{…}}), а не подстрока «}}» сама по себе.
        if S.PLACEHOLDER_RX.search(text):
            raise BuildError(f"{where}: остался плейсхолдер", cell=cell["id"])
        for line_no, line in enumerate(text.split("\n"), 1):
            if line.lstrip().startswith("|") and TABLE_LINK_RX.search(line):
                raise BuildError(f"{where}: ссылка внутри строки таблицы (строка {line_no}) — ссылки только в прозе "
                                 f"(P1-07 §4)", cell=cell["id"])
        enrich.check_text(text, where)
        # P2-01: текст markdown-ссылки — заголовок раздела лекции, а не число текста (validate.py уже
        # маскирует такие ссылки; ENV-135 не должен считать «40» из «(≈40 мин)» числом тетради).
        scan = TABLE_LINK_RX.sub("] ", text)
        for tok, value, sig, line in _tokens(scan):
            if sig >= 2 and not any(_same(value, k) for k in known):
                raise BuildError(f"{where}: число {tok!r} (строка {line}) вне реестра чисел и allowed_constants "
                                 f"(ENV-135)", cell=cell["id"])


# ---------------------------------------------------------------- манифест и отчёт
def _git(*args):
    try:
        return subprocess.run(["git", *args], cwd=S.ROOT, capture_output=True, text=True, timeout=20).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def _versions():
    out = {"python": "%d.%d" % sys.version_info[:2], "numpy": None, "pandas": None}
    try:
        import numpy
        import pandas
        out["numpy"], out["pandas"] = numpy.__version__, pandas.__version__
    except ImportError:
        pass
    req = S.ROOT / "env" / "requirements-kernel.txt"
    out["requirements_sha256"] = _sha(_read(req)) if req.is_file() else None
    return out


def _md_table(headers, lines):
    return "\n".join(["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers), *lines])


def report_markdown(mf, gen, stab, plan, checks):
    tries = _md_table(["сид", "итог", "что не прошло"],
                      [f"| {t['seed']} | {'принят' if t['ok'] else 'отклонён'} | {', '.join(t['failed']) or '—'} |"
                       for t in mf["seed_search"]["tries"]])
    plaus = _md_table(["id", "метрика", "значение", "коридор", "итог"],
                      [f"| {r['id']} | {r['metric']} | {r['value']:.6g} | [{r['lo']:g}; {r['hi']:g}] | "
                       f"{'ок' if r['ok'] else 'ПРОВАЛ'} |" for r in gen["plausibility"]])
    scen = _md_table(["условие", "метрика", "значение", "коридор", "итог"],
                     [f"| {r['id']} | {r['metric']} | {r['value']:.6g} | [{r['lo']:g}; {r['hi']:g}] | "
                      f"{'ок' if r['ok'] else 'ПРОВАЛ'} |" for r in gen["requires"]])
    step_checks = "\n".join(f"- **{step}**: " + ", ".join(f"`{name}` — ок" for name in names) for step, names in checks.items())
    if "checks" in mf:      # checks_mode = "build": проверки исполнены на сборке (P1-07 §6)
        records = mf["checks"]
        ok = sum(1 for rec in records.values() if rec.get("ok"))
        step_checks = f"проверки: {ok}/{len(records)} ok\n\n{step_checks}"
    return f"""# Отчёт о сборке: {mf["case"]["id"]} (версия {mf["case"]["version"]})

Комплект собран из каркаса `{mf["skeleton"]["id"]}` (версия {mf["skeleton"]["version"]}), кейса и домена
`{mf["domain"]["id"]}`. Все числа ниже посчитаны сборкой; сид данных — `{mf["seed"]}`.

## Сид: поиск и устойчивость

{tries}

Устойчивость (те же условия на {stab['total']} сидах подряд): принято {stab['accepted']} из {stab['total']},
норматив — не ниже {stab['min_accept']:.0%}.

## Условия сценария (requires каркаса)

{scen}

## Правдоподобие данных (P1–P10)

{plaus}

## Машинные проверки шагов

{step_checks}

## Стадия text

{mf["text"]["provider"]}: блоки `cases/{mf["case"]["id"]}/llm/blocks.json`, хеши промпта и источников сверены.
Модель: {"не вызывалась" if mf["llm"] is None else mf["llm"]["model"]}.

## Ревью

Ревьюёр: {mf["review"]["reviewer"]}. Числа тетради — в `numbers.md`; рубрики шагов — в `rubrics.md`.
"""


# ---------------------------------------------------------------- проверки шага на сборке
def _build_step_check(skel_dir, step, ns, names):
    """P1-07 §6: `check/<шаг>.py` исполняется на сборке после ячеек шага, в том же `ns`, без записи в тетрадь.

    Падение ассерта → `BuildError("<шаг>: проверка <name>: …")`, где `<name>` — имя машинной проверки из
    сообщения ассерта (`"<name>: …"`). Возвращает sha256 файла check для `manifest.checks`.
    """
    path = skel_dir / "check" / f"{step}.py"
    source = _strip_docstring(path.read_text(encoding="utf-8"))
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            exec(compile(source, f"<check {step}>", "exec"), ns)
    except AssertionError as exc:
        message = str(exc) or "assert без сообщения"
        name = message.split(":", 1)[0].strip()
        if name in names:
            detail = message.split(":", 1)[1].strip() if ":" in message else message
            raise BuildError(f"{step}: проверка {name}: {detail}")
        raise BuildError(f"{step}: проверка: {message}")
    except BuildError:
        raise
    except Exception as exc:                  # noqa: BLE001 — проверка упала не на ассерте: комплект не собран
        raise BuildError(f"{step}: проверка упала: {type(exc).__name__}: {exc}")
    return _sha(path.read_bytes())


# ---------------------------------------------------------------- главная функция
def build(case_ref, out=None, reviewer="", seed=None):
    """Собирает комплект кейса. Возвращает сводку; любой провал валидации — `BuildError`.

    `seed` (P1-02 §2.6, T1.1) — переопределение старта поиска сида **в памяти**: `case["seed"]`
    подменяется до `DGP.search_seed`, файлы `case.toml`/`blocks.json` на диске не меняются.
    `None` — каноническая сборка (seed из `case.toml`)."""
    if not str(reviewer).strip():
        raise BuildError("нужен --reviewer: комплект без ревью не экспортируется (спека ENV-34, предохранитель г)")
    inp = load_inputs(resolve_case(case_ref))
    case, domain, skel = inp["case"], inp["domain"], inp["skel"]
    seed_override = None
    if seed is not None:
        if isinstance(seed, bool) or not isinstance(seed, int) or seed < 0:
            raise BuildError("seed — целое неотрицательное число")
        seed_override = seed
        case["seed"] = seed
    entities = domain["entities"]
    missing = sorted(set(skel["needs"]) - set(entities))
    if missing:
        raise BuildError(f"домен {domain['id']!r}: нет имён needs каркаса: {missing}")
    declared = declared_numbers(inp["skel_dir"])
    # пространство `n` реестра: выходы шагов из NUMBERS + условия плана, для которых домен объявил формат
    n_keys = {key for keys in declared.values() for key in keys} | set(domain["fmt"])
    registry = {"entities": set(entities), "n": n_keys,
                "case": {"brief", *case["context"]}}
    rep = validate(inp["skel_dir"], registry=registry)
    if rep.errors or rep.warnings:
        detail = "; ".join(f"{i.path}: {i.reason}" for i in [*rep.errors, *rep.warnings])
        raise BuildError(f"каркас {skel['id']!r} не проходит валидатор (--strict): {detail}")
    allowed = [float(x) for x in skel["allowed_constants"]]
    blocks, llm = enrich.load_blocks(inp, n_keys, allowed)

    # ---- данные: генератор выбирается по id (case.dgp; отсутствие = ecom-checkout/1)
    dgp_mod = _dgp_module(case)
    requires = skel.get("requires", [])
    seed, tries, state = dgp_mod.search_seed(case, domain, requires)
    if seed is None:
        raise BuildError(f"сид не найден за {len(tries)} попыток от {case['seed']}: {tries[-1]['failed']}")
    gen = dgp_mod.generate(seed, case, domain, requires, state=state)
    if gen["failed"]:
        raise BuildError(f"сид {seed}: правдоподобие не сошлось: {gen['failed']}")
    stab = dgp_mod.stability(case, domain, requires, seed=seed)
    if stab["accepted"] < math.ceil(stab["min_accept"] * stab["total"] - TOL):
        raise BuildError(f"сид-устойчивость {stab['accepted']}/{stab['total']} ниже нормы {stab['min_accept']}")
    plan = _plan(case, entities)

    # ---- код: ячейки и исполнение
    ctx = {"skel": skel, "skel_dir": inp["skel_dir"], "domain": domain, "case": case}
    cells = assemble(ctx, blocks)
    checks_mode = (skel.get("checks_mode", S.DEFAULT_CHECKS_MODE)
                   if skel.get("schema") == S.SCHEMA_V4 else S.DEFAULT_CHECKS_MODE)
    build_checks = checks_mode == "build"
    out_dir = Path(out).resolve() if out else OUT_ROOT / f"{case['id']}@{case['version']}"
    work = out_dir / "data"
    work.mkdir(parents=True, exist_ok=True)
    for name, blob in gen["tables"].items():
        _write(work / name, blob)
    _write(work / "truth.json", _dump_json(gen["truth"]))
    _write(work / "plan.json", _dump_json(plan))
    cwd, ns, count, checks = os.getcwd(), {"__name__": "__main__"}, 0, {}
    check_records = {}
    os.chdir(out_dir)   # относительные пути `data/…` в ячейках — как в каталоге комплекта
    try:
        with _canonical_options():   # опции процесса — как во свежем интерпретаторе, как у CLI-сборки
            current = None

            def finish_step(step):
                """checks_mode = "build": check/<шаг>.py — после ячеек шага, в том же ns (P1-07 §6)."""
                names = list(skel_next_step(skel, step)["step"]["machine_checks"])
                sha = _build_step_check(inp["skel_dir"], step, ns, names)
                check_records[step] = {"ok": True, "names": names, "sha256": sha}
                checks[step] = names

            for cell in cells:
                step = None
                if build_checks:
                    p = (cell.get("metadata") or {}).get("practice") or {}
                    if p.get("id") in declared:
                        step = p.get("id")
                    if current is not None and step != current:
                        finish_step(current)
                        current = None
                if cell["cell_type"] != "code":
                    if step is not None:
                        current = step
                    continue
                count += 1
                try:
                    cell["outputs"] = exec_cell(
                        ns, cell["source"], cell["id"],
                        df_result=(P1_DF_RESULT if skel.get("schema") == S.SCHEMA_V4 else "allow"))
                except BuildError:
                    raise
                except Exception as exc:  # исполнение шага — часть валидации: падение = комплект не собран
                    raise BuildError(f"{cell['id']}: ячейка упала: {type(exc).__name__}: {exc}", cell=cell["id"])
                cell["execution_count"] = count
                for out_item in cell["outputs"]:
                    if out_item["output_type"] == "execute_result":
                        out_item["execution_count"] = count
                if step is not None:
                    current = step
            if build_checks and current is not None:
                finish_step(current)
    finally:
        os.chdir(cwd)
    published = {key: (num, num["cell"]) for key, num in ns["REGISTRY"].items()}
    # эталон каждого шага публикует ровно объявленные ключи NUMBERS
    by_cell = {}
    for key, (_num, cell_id) in published.items():
        by_cell.setdefault(cell_id, set()).add(key)
    solution_cells = {c["source"]: c["id"] for c in cells if c["cell_type"] == "code"}
    for step, keys in declared.items():
        if build_checks:
            # эталон шага — несколько ячеек-частей (`# %%`): ключи NUMBERS собираются по всем его solution-ячейкам
            got = set()
            for c in cells:
                p = (c.get("metadata") or {}).get("practice") or {}
                if c["cell_type"] == "code" and p.get("id") == step and p.get("role") == "solution":
                    got |= by_cell.get(c["id"], set())
        else:
            src = _strip_docstring((inp["skel_dir"] / "solution" / f"{step}.py").read_text(encoding="utf-8"))
            cell_id = next((cid for source, cid in solution_cells.items() if source.endswith(src)), None)
            got = by_cell.get(cell_id, set())
        if got != set(keys):
            raise BuildError(f"эталон {step}: в реестре {sorted(got)}, объявлено NUMBERS {sorted(keys)}")
        checks[step] = list(skel_next_step(skel, step)["step"]["machine_checks"])
    unknown = set(published) - {k for keys in declared.values() for k in keys}
    if unknown:
        raise BuildError(f"в реестре числа вне NUMBERS каркаса: {sorted(unknown)}")

    # ---- числа и текст
    rows = collect_registry(ns["REGISTRY"], plan, case, domain, skel["allowed_constants"])
    values = render_values(rows, entities, case, blocks)
    for cell in cells:
        if cell["cell_type"] == "markdown":
            cell["source"] = render(cell["source"], values, cell["id"])
        else:
            enrich.check_text(cell["source"], cell["id"], code=True)
    check_markdown(cells, rows, allowed)
    notebook = {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python",
                                                            "name": "python3"},
                                             "language_info": {"name": "python"}},
                "nbformat": 4, "nbformat_minor": 5}
    env = S.env_practice()
    env.analyze_practice(notebook)
    student, student_report = env.student_notebook(notebook, key_dir=work)

    # ---- комплект
    if out_dir.exists():
        shutil.rmtree(out_dir)
    data_dir = out_dir / "data"
    data_dir.mkdir(parents=True)
    _write(data_dir / "truth.json", _dump_json(gen["truth"]))
    _write(data_dir / "plan.json", _dump_json(plan))
    for name, blob in gen["tables"].items():
        _write(data_dir / name, blob)
    nb_bytes = (_dump_json(notebook)).encode("utf-8")
    _write(out_dir / "practice.ipynb", nb_bytes)
    student_dir = out_dir / "student"
    _write(student_dir / "practice.ipynb", _dump_json(student))
    env._copy_handout_data_src(data_dir, student_dir / "data")
    number_list = list(rows.values())
    _write(out_dir / "numbers.json", _dump_json(number_list))
    _write(out_dir / "numbers.md", "# Реестр чисел\n\n" + _md_table(
        ["ключ", "текст", "значение", "вид", "формат", "ячейка"],
        [f"| `{r['key']}` | {r['text']} | {r['value']!r} | {r['kind']} | {r['fmt']} | {r['cell'] or '—'} |"
         for r in number_list]) + "\n")
    step_of = {b["id"]: b for b in skel["block"] if "kind" in b and "step" in b}
    rubric_parts = [
        f"## {b['title']}\n\n{(inp['skel_dir'] / b['step']['rubric']).read_text(encoding='utf-8').strip()}"
        for b in step_of.values()]
    # P1-10 §4.3.4: рубрики без шага (extra_rubrics) — после рубрик шагов, заголовок = H1 файла без «# »
    for ref in skel.get("extra_rubrics", []):
        text = (inp['skel_dir'] / ref).read_text(encoding="utf-8").strip()
        rubric_parts.append(f"## {text.split(chr(10), 1)[0].lstrip('# ').strip()}\n\n{text}")
    _write(out_dir / "rubrics.md", "\n\n".join(rubric_parts) + "\n")
    if skel.get("schema") in (S.SCHEMA_V3, S.SCHEMA_V4):
        tickets_src = inp["skel_dir"] / skel["tickets"]
        assessment_src = inp["skel_dir"] / skel["assessment"]
        _write(out_dir / "tickets.toml", tickets_src.read_bytes())
        _write(out_dir / "assessment.md", assessment_src.read_bytes())
        tickets_doc = tomllib.loads(tickets_src.read_text(encoding="utf-8"))
        _write(out_dir / "tickets.md", render_tickets_md(tickets_doc))
    src_hashes = {p.relative_to(S.ROOT).as_posix(): _sha(_read(p)) for p in sorted(inp["skel_dir"].rglob("*")) if p.is_file()}
    for p in (inp["case_path"], inp["domain_path"], *sorted((inp["case_path"].parent / "llm").glob("*"))):
        if p.is_file():
            src_hashes[p.relative_to(S.ROOT).as_posix()] = _sha(_read(p))
    manifest = {
        "schema": MANIFEST_SCHEMA,
        "case": {"id": case["id"], "version": case["version"], "sha256": _sha(_read(inp["case_path"]))},
        "domain": {"id": domain["id"], "sha256": _sha(_read(inp["domain_path"]))},
        "skeleton": {"id": skel["id"], "version": skel["version"],
                     "sha256": _sha(_read(inp["skel_dir"] / "skeleton.toml")),
                     "schema": skel["schema"]},
        "dgp": {"id": _case_dgp_id(case), "sha256": _sha(_read(KIT / _dgp_path(case, domain)))},
        "seed": seed,
        "seed_override": seed_override,
        "seed_search": {"from": case["seed"], "max_tries": int(domain["seed"]["max_tries"]), "tries": tries},
        "seed_stability": stab,
        "tables": [{"name": name, "sha256": _sha(blob), "rows": blob.count(b"\n") - 1}
                   for name, blob in gen["tables"].items()],
        "truth_sha256": _sha(_dump_json(gen["truth"]).encode("utf-8")),
        "numbers_sha256": _sha(_dump_json(number_list).encode("utf-8")),
        "notebook_sha256": _sha(nb_bytes),
        "student_sha256": _sha(_dump_json(student).encode("utf-8")),
        "sources": src_hashes,
        "env": _versions(),
        "source": {"commit": _git("rev-parse", "HEAD") or None,
                   "dirty": bool(_git("status", "--porcelain", "--", "practice-kit"))},
        "scenario": gen["requires"],
        # P9 (устойчивость на сидах) считается по отдельным прогонам — его строка в том же списке, что P1–P8 и P10
        "plausibility": gen["plausibility"] + [{
            "id": "P9", "metric": "seed_stability_share", "value": stab["accepted"] / stab["total"],
            "lo": stab["min_accept"], "hi": 1.0, "ok": stab["accepted"] / stab["total"] >= stab["min_accept"]}],
        "text": {"provider": blocks_provider(llm), "blocks_sha256": llm["blocks_sha256"]},
        "llm": llm["manifest"],
        "review": {"reviewer": reviewer},
    }
    if build_checks:
        manifest["checks"] = check_records
    _write(out_dir / "manifest.json", _dump_json(manifest))
    _write(out_dir / "report.md", report_markdown(manifest, gen, stab, plan, checks))
    return {"out": out_dir, "seed": seed, "cells": len(cells), "numbers": len(number_list), "manifest": manifest}


def skel_next_step(skel, step):
    return next(b for b in skel["block"] if b.get("id") == step)


def blocks_provider(llm):
    return llm["provider"]


def cli(argv=None):
    parser = argparse.ArgumentParser(prog="practice_kit build", description="Собрать практику из каркаса и кейса.")
    parser.add_argument("case", nargs="?", help="id, каталог кейса или путь к case.toml")
    parser.add_argument("--case", dest="case_opt", help="то же, что позиционный аргумент")
    parser.add_argument("--out", help="каталог комплекта (по умолчанию practice-kit/out/<кейс>@<версия>/)")
    parser.add_argument("--reviewer", default="", help="кто ревьюировал комплект (без ревьюера сборка не экспортируется)")
    parser.add_argument("--seed", type=int, default=None,
                        help="переопределить старт поиска сида (в памяти; case.toml не меняется)")
    args = parser.parse_args(argv)
    ref = args.case_opt or args.case
    if not ref:
        parser.error("укажите кейс")
    try:
        summary = build(ref, out=args.out, reviewer=args.reviewer, seed=args.seed)
    except BuildError as exc:
        print(f"ОШИБКА СБОРКИ: {exc}", file=sys.stderr)
        return 1
    print(f"OK {summary['out']} — ячеек {summary['cells']}, чисел {summary['numbers']}, сид {summary['seed']}")
    return 0


if __name__ == "__main__":
    sys.exit(cli())
