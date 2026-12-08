"""Ключ варианта П3 методами ноутбука на данных варианта (specs/AI-27.md; ADR 0033 D3.4; DL-16, DL-20).

Вариант П3 — легенда `pilot_stores.csv` (`generate(seed, params)` генератора семинара) на панели Rossmann
закреплённой версии; панель у всех вариантов одна. Эталон `reference` — оценки **на данных варианта**
(панель + легенда), посчитанные исполнением ячеек `practice.ipynb` по `cells.toml` (`common/nbexec.py`), а не
копией кода ноутбука. Код этого модуля в сеть не ходит: ячейка загрузки исполняется только с подменённым
`kagglehub`, который возвращает каталог панели (`kagglehub_stub`).

Порядок для одного кандидата: `open_panel` (один раз) → `legend` → `check_legend` (M0) → `run_candidate`
(ячейки разделов 5–6 и задания 10) → `accept` (M1–M3) → `run_key_cells` (разделы 7–9) → `make_key` → M4
(`check_key` с тестовой задачей `task_fixture`) — последнее делает `build.py`.
"""
import ast
import contextlib
import importlib
import io
import math
import os
import runpy
import sys
import tempfile
import tomllib
import types
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
AI_TRACK = HERE.parents[1]
REPO = AI_TRACK.parent
if str(AI_TRACK) not in sys.path:
    sys.path.insert(0, str(AI_TRACK))

from variants.common.mc import normal_approx_ok  # noqa: E402
from variants.common.nbexec import CellError, code_cells, load_notebook, run_cells  # noqa: E402

TASK_ID = "p3-group-offline"
CONTRACT_VERSION = 1
KEY_VERSION = 1
GENERATOR_NAME = "course:П3/generate_pilots@AI-26"
SYNTHETIC_SUFFIX = "+synthetic"
KAGGLE_HANDLE = "pratyushakar/rossmann-store-sales"
CELLS_PATH = HERE / "cells.toml"
KNOWN_ERRORS_PATH = HERE / "known_errors.toml"
ADV_FLAG = "adv_fields_included"
SCENARIO_CHECKS = ("C0", "C1", "C2", "C3")
SELECTION_CHECKS = ("M1", "M2", "M3", "M4")
_STDOUT = "_p3_stdout"
_GATE = "_p3_gate_assert"
TOLERATED = "_p3_tolerated"   # ns[TOLERATED]: кортеж id ячеек из tolerate_assert, чей assert сработал (AI-24c, C1)
MC_CHECK = "mc_normal_approx"

# Строка таблицы `checks` раздела 7, из которой берутся AUC и перестановочный p (DL-20).
ADV_ROW = "Список и мэтчинг, признаки предпериода"
ADV_REPS = 100   # число случайных разбиений в cell-085; сверяется с R_SPLITS ноутбука (DL-13)

EFFECT_UNIT = "лог-разность (≈ доля)"
# поле → (метод, путь к значению в пространстве имён ноутбука, путь к MCSE или None, группа, единица, описание)
# группа "adv" — поля ячейки cell-085, которые пишутся только при доступном scikit-learn (DL-20).
REFERENCE = {
    "naive_did_effect": ("did_all", ("naive2", "effect"), None, "", EFFECT_UNIT,
                         "Вторая волна: DiD списка директора против всей сети без первой волны (cell-070)"),
    "naive_did_se": ("did_all", ("naive2", "se"), None, "", EFFECT_UNIT,
                     "Ошибка Уэлча по магазинам для naive_did_effect (cell-070)"),
    "placebo_effect": ("did_all", ("placebo2", "effect"), None, "", EFFECT_UNIT,
                       "Плацебо: тот же DiD на датах год назад, t2 − 52 (cell-070)"),
    "placebo_se": ("did_all", ("placebo2", "se"), None, "", EFFECT_UNIT,
                   "Ошибка Уэлча по магазинам для placebo_effect (cell-070)"),
    "did_matched_effect": ("did_matched", ("estimates2", "DiD с мэтчингом"), None, "", EFFECT_UNIT,
                           "DiD с контролем, подобранным match_controls по предпериоду (cell-077)"),
    "synth_effect": ("synth_nnls", ("estimates2", "Синтетический контроль"), None, "", EFFECT_UNIT,
                     "Синтетический контроль по 60 неделям до старта (cell-077)"),
    "yoy_effect": ("did_yoy", ("wave2_yoy", "effect"), None, "", EFFECT_UNIT,
                   "Коррекция на прошлый год: разность Δ сейчас и Δ год назад (cell-077)"),
    "yoy_se": ("did_yoy", ("wave2_yoy", "se"), None, "", EFFECT_UNIT,
               "Ошибка Уэлча по магазинам для yoy_effect (cell-077)"),
    "adv_auc": ("gbm_cv5", ("checks", "AUC", ADV_ROW), None, "adv", "безразмерная",
                "ROC AUC adversarial validation: список против мэтчинга, признаки предпериода (cell-085)"),
    "adv_perm_p": ("permutation_plus1", ("checks", "p (перестановки)", ADV_ROW), ("mcse_p",), "adv", "доля",
                   "Перестановочный p той же строки: (1 + #{AUC случайных разбиений ≥ AUC}) / (R + 1) (cell-085)"),
    "psi_level": ("psi_quantile5", ("psi_level",), None, "adv", "безразмерная",
                  "PSI списка к сети по уровню продаж предпериода (cell-085)"),
    "psi_year": ("psi_quantile5", ("psi_year",), None, "adv", "безразмерная",
                 "PSI списка к сети по изменению год назад (cell-085)"),
    "breakeven": ("margin_cost", ("BREAKEVEN",), None, "", "доля выручки",
                  "Порог окупаемости зоны (cell-057, печать раздела 9)"),
    "wave1_effect": ("paired_t", ("wave1", "effect"), None, "", EFFECT_UNIT,
                     "Первая волна, ITT по парам (cell-045, сводка раздела 9)"),
    "wave1_se": ("paired_t", ("wave1", "se"), None, "", EFFECT_UNIT,
                 "Ошибка парной оценки первой волны (cell-045)"),
    "network_effect": ("format_reweight", ("network", "effect"), None, "", EFFECT_UNIT,
                       "Перенос первой волны на сеть: перевзвешивание по доле формата a (cell-098)"),
    "network_se": ("format_reweight", ("network", "se"), None, "", EFFECT_UNIT,
                   "Ошибка переноса на сеть (cell-098)"),
}
MC_FIELDS = {"adv_perm_p": {"reps": ADV_REPS, "seed_param": "seed"}}


class NotStubbed(RuntimeError):
    """Ячейку загрузки нельзя исполнять без подменённого `kagglehub`: она пошла бы в сеть."""


# --- пути курса (glob от корня, без строковых литералов пути) ---

def _one(pattern):
    found = sorted(REPO.glob(pattern))
    if len(found) != 1:
        raise FileNotFoundError(f"{pattern}: найдено {len(found)}")
    return found[0]


def lesson_dir() -> Path:
    return _one("*/П3. */")


def notebook_path() -> Path:
    return lesson_dir() / "practice.ipynb"


def generator_path() -> Path:
    return lesson_dir() / "data" / "generate_pilots.py"


def load_cells(path=CELLS_PATH) -> dict:
    with open(path, "rb") as f:
        return tomllib.load(f)


def load_known_errors(path=KNOWN_ERRORS_PATH) -> dict:
    """Секции `known_errors.toml`: {имя: {field, value_from, misconception_id, label}}."""
    with open(path, "rb") as f:
        return tomllib.load(f)


def cell_id(entry: str) -> str:
    """'cell-028:store_features' → 'cell-028'."""
    return entry.split(":", 1)[0]


# --- подмены импорта ---

@contextlib.contextmanager
def kagglehub_stub(panel_dir):
    """`kagglehub.dataset_download(handle)` → каталог панели; сеть не используется. Восстанавливает модуль."""
    panel_dir = str(Path(panel_dir).resolve())
    stub = types.ModuleType("kagglehub")

    def dataset_download(handle, *args, **kwargs):
        if not str(handle).startswith(KAGGLE_HANDLE):
            raise ValueError(f"неожиданный датасет {handle!r}")
        return panel_dir

    stub.dataset_download = dataset_download
    stub._p3_panel_dir = panel_dir
    saved = sys.modules.get("kagglehub")
    sys.modules["kagglehub"] = stub
    try:
        yield stub
    finally:
        if saved is None:
            sys.modules.pop("kagglehub", None)
        else:
            sys.modules["kagglehub"] = saved


def _stub_active() -> bool:
    mod = sys.modules.get("kagglehub")
    return mod is not None and hasattr(mod, "_p3_panel_dir")


def sklearn_available() -> bool:
    try:
        importlib.import_module("sklearn.ensemble")
        importlib.import_module("sklearn.model_selection")
    except ImportError:
        return False
    return True


def _unavailable(*args, **kwargs):
    raise RuntimeError("scikit-learn недоступен: ячейки adversarial validation не исполняются (DL-20)")


@contextlib.contextmanager
def sklearn_stub():
    """Пока scikit-learn недоступен: импорт в cell-002 проходит, вызов — RuntimeError. Восстанавливает модули."""
    names = ("sklearn", "sklearn.ensemble", "sklearn.model_selection")
    saved = {n: sys.modules.get(n, KeyError) for n in names}
    root = types.ModuleType("sklearn")
    ens, sel = types.ModuleType("sklearn.ensemble"), types.ModuleType("sklearn.model_selection")
    ens.GradientBoostingClassifier = _unavailable
    sel.cross_val_score = _unavailable
    root.ensemble, root.model_selection = ens, sel
    sys.modules.update({"sklearn": root, "sklearn.ensemble": ens, "sklearn.model_selection": sel})
    try:
        yield
    finally:
        for n, mod in saved.items():
            if mod is KeyError:
                sys.modules.pop(n, None)
            else:
                sys.modules[n] = mod


# --- исполнение ячеек ---

def _exec_defs(nb, entry, ns):
    """'cell-NNN:имя' — исполнить из ячейки только верхнеуровневое определение функции `имя`."""
    cid, name = entry.split(":", 1)
    tree = ast.parse(code_cells(nb)[cid])
    nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name]
    if len(nodes) != 1:
        raise KeyError(f"{cid}: нет единственного определения {name}")
    exec(compile(ast.Module(nodes, []), f"<{cid}:{name}>", "exec"), ns)


def exec_cells(nb, entries, cwd, ns, cells=None, stdout=None) -> dict:
    """Исполняет записи `cells.toml` по порядку; assert-ы ячеек из `tolerate_assert` не прерывают исполнение.

    Сообщение такого assert-а ячейки `gate` сохраняется в ns[_GATE]; id каждой ячейки со сработавшим допускаемым
    assert-ом дописывается в кортеж ns[TOLERATED] (новый кортеж — копии `setup` не делят состояние). Ячейку
    `kagglehub_cell` без подмены
    `kagglehub` — отказ (`NotStubbed`) до исполнения. Печать ячеек — в `stdout` (по умолчанию глотается).
    """
    cells = load_cells() if cells is None else cells
    tolerate = set(cells["tolerate_assert"])
    sink = io.StringIO() if stdout is None else stdout
    with contextlib.redirect_stdout(sink):
        for entry in entries:
            if cell_id(entry) == cells["kagglehub_cell"] and not _stub_active():
                raise NotStubbed(f"{entry}: kagglehub не подменён — ячейка загрузки пошла бы в сеть")
            if ":" in entry:
                _exec_defs(nb, entry, ns)
                continue
            try:
                run_cells(nb, [entry], cwd, ns)
            except CellError as e:
                if entry in tolerate and isinstance(e.__cause__, AssertionError):
                    ns[TOLERATED] = tuple(ns.get(TOLERATED, ())) + (entry,)
                    if entry == cells["gate"]:
                        ns[_GATE] = str(e.__cause__)
                    continue
                raise
            if entry == cells["gate"]:
                ns[_GATE] = None
    return ns


@dataclass
class Panel:
    """Панель, открытая один раз на сборку: генератор, недельная выручка и пространство имён ячеек `setup`."""
    panel_dir: Path
    gen: dict
    revenue: object
    info: object
    setup_ns: dict
    nb: dict
    cells: dict
    adv: bool


def open_panel(panel_dir, stdout=None) -> Panel:
    """Генератор П3 (runpy) и ячейки `setup` на панели `panel_dir`; `weekly_panel` читается один раз."""
    cells = load_cells()
    nb = load_notebook(notebook_path())
    adv = sklearn_available()
    with kagglehub_stub(panel_dir), tempfile.TemporaryDirectory() as work, \
            (contextlib.nullcontext() if adv else sklearn_stub()):
        gen = runpy.run_path(str(generator_path()))
        revenue, info = gen["weekly_panel"]()
        setup_ns = exec_cells(nb, cells["setup"], work, {"__name__": "__nbexec__"}, cells, stdout)
    return Panel(Path(panel_dir), gen, revenue, info, setup_ns, nb, cells, adv)


def legend(panel: Panel, seed, params):
    """`generate(seed, params)` генератора П3 на панели (недельная панель — уже прочитанная)."""
    generate = panel.gen["generate"]
    saved = generate.__globals__["weekly_panel"]
    generate.__globals__["weekly_panel"] = lambda: (panel.revenue, panel.info)
    try:
        return generate(seed, dict(params))
    finally:
        generate.__globals__["weekly_panel"] = saved


def check_legend(panel: Panel, table, params):
    """M0: `check_scenario` AI-26. → (True, "") или (False, "C<n>: …")."""
    try:
        panel.gen["check_scenario"](table, panel.revenue, panel.info, dict(params))
    except AssertionError as e:
        return False, str(e).splitlines()[0]
    return True, ""


def run_candidate(panel: Panel, table, work, stdout=None) -> dict:
    """Пишет легенду в work/data/pilot_stores.csv и исполняет ячейки `candidate` на копии `setup`."""
    data = Path(work) / "data"
    data.mkdir(parents=True, exist_ok=True)
    table.to_csv(data / "pilot_stores.csv", index=False)
    ns = dict(panel.setup_ns)
    return exec_cells(panel.nb, panel.cells["candidate"], work, ns, panel.cells, stdout)


def run_key_cells(panel: Panel, ns, work, stdout=None) -> dict:
    """Ячейки разделов 7–9 (`key`); без scikit-learn ячейки `adv` пропускаются."""
    skip = set() if panel.adv else set(panel.cells["adv"])
    entries = [e for e in panel.cells["key"] if cell_id(e) not in skip]
    return exec_cells(panel.nb, entries, work, ns, panel.cells, stdout)


def accept(ns):
    """Отбор M1–M3 по пространству имён ноутбука. → (bool, reason); reason = "" или "<Mn>: observed=<число>".

    M1 `naive2.low > BREAKEVEN` и M2 `placebo2.low > 0` — assert-ы проверки задания 9 (cell-070);
    M3 `yoy_effect < naive_did_effect` — `cell-078`, `cell-103`: коррекция на прошлый год снижает оценку.
    Если в ns есть итог assert-а cell-070, вердикт M1/M2 обязан с ним совпасть (иначе — ошибка, а не отказ).
    """
    naive_low = float(ns["naive2"]["low"])
    placebo_low = float(ns["placebo2"]["low"])
    yoy, naive = float(ns["wave2_yoy"]["effect"]), float(ns["naive2"]["effect"])
    if not naive_low > float(ns["BREAKEVEN"]):
        verdict = (False, f"M1: observed={naive_low!r}")
    elif not placebo_low > 0:
        verdict = (False, f"M2: observed={placebo_low!r}")
    elif not yoy < naive:
        verdict = (False, f"M3: observed={yoy - naive!r}")
    else:
        verdict = (True, "")
    if _GATE in ns:
        gate_failed = ns[_GATE] is not None
        m12_failed = not verdict[0] and verdict[1][:2] in ("M1", "M2")
        if gate_failed != m12_failed:
            raise RuntimeError(f"accept() расходится с проверкой задания 9: assert={ns[_GATE]!r}, "
                               f"отбор={verdict!r}")
    return verdict


# --- ключ ---

def _lookup(ns, path):
    obj = ns[path[0]]
    for k in path[1:]:
        obj = obj[k]
    return obj


def _number(value, where):
    value = float(value)
    if not math.isfinite(value):
        raise ValueError(f"{where}: нечисловое значение {value!r}")
    return value


def _plain(value):
    if isinstance(value, (bool, str)):
        return value
    return float(value)


def reference_fields(adv: bool) -> list:
    return [name for name, spec in REFERENCE.items() if adv or spec[3] != "adv"]


def make_reference(ns, adv: bool) -> dict:
    """{field: {method: {value[, mcse]}}} по таблице REFERENCE; MCSE перестановочного p — из ячейки q06-p3-mcse."""
    if adv and int(ns["R_SPLITS"]) != ADV_REPS:
        raise ValueError(f"R_SPLITS = {ns['R_SPLITS']} ≠ {ADV_REPS}: mcse не согласован с mc.reps (DL-13)")
    out = {}
    for name in reference_fields(adv):
        method, path, mcse_path, _, _, _ = REFERENCE[name]
        ref = {"value": _number(_lookup(ns, path), name)}
        if mcse_path is not None:
            ref["mcse"] = _number(_lookup(ns, mcse_path), f"{name}.mcse")
        out[name] = {method: ref}
    return out


def make_known_errors(reference) -> list:
    """Записи `known_errors.toml`: значение — эталон поля `value_from` (значение, которое даёт ошибка)."""
    out = []
    for spec in load_known_errors().values():
        (src,) = reference[spec["value_from"]].values()
        out.append({"field": spec["field"], "value": src["value"], "misconception_id": spec["misconception_id"],
                    "label": spec["label"]})
    return out


def make_key(ns, *, variant_id, seed, params, params_sha256, commit, synthetic, adv, truth) -> dict:
    """Ключ принятого варианта по `variant-key.schema.json` (все условия C0–C3, M1–M4 выполнены).

    При полях `adv_*` — `self_checks.mc_normal_approx = normal_approx_ok(adv_perm_p, ADV_REPS)` (только признак).
    """
    reference = make_reference(ns, adv)
    self_checks = {name: True for name in SCENARIO_CHECKS + SELECTION_CHECKS}
    self_checks[ADV_FLAG] = bool(adv)
    if adv:
        # признак без отбраковки: adv_perm_p не оценивается (DL-26), а p ≥ 1/(R+1) (specs/AI-24c.md, B)
        p = reference["adv_perm_p"][REFERENCE["adv_perm_p"][0]]["value"]
        self_checks[MC_CHECK] = normal_approx_ok(p, ADV_REPS)
    return {
        "task_id": TASK_ID,
        "contract_version": CONTRACT_VERSION,
        "variant_id": variant_id,
        "key_version": KEY_VERSION,
        "generator": {"name": GENERATOR_NAME + (SYNTHETIC_SUFFIX if synthetic else ""), "commit": commit,
                      "seed": int(seed), "params_sha256": params_sha256},
        "dgp_truth": {k: _plain(v) for k, v in truth.items()},
        "reference": reference,
        "known_errors": make_known_errors(reference),
        "self_checks": self_checks,
    }


def task_fixture(variant_id, data, adv=True) -> dict:
    """ТЕСТОВАЯ задача для `check_key` (M4) и фикстуры: все поля `reference`; условие кейса — AI-28."""
    fields = []
    for name in reference_fields(adv):
        method, _, _, _, unit, description = REFERENCE[name]
        f = {"name": name, "kind": "number", "unit": unit, "description": description, "allowed_methods": [method]}
        if name in MC_FIELDS:
            f["mc"] = dict(MC_FIELDS[name])
        fields.append(f)
    return {
        "task_id": TASK_ID,
        "contract_version": CONTRACT_VERSION,
        "variant_id": variant_id,
        "data": data,
        "entrypoint": {"module": "src/solution.py", "function": "run", "args": ["data_dir"]},
        "results_schema": {"id": "results", "version": 1},
        "fields": fields,
        "required_checks": ["Тестовая задача фикстуры AI-27: условие кейса и обязательные проверки — AI-28"],
    }


os.environ.setdefault("MPLBACKEND", "Agg")
