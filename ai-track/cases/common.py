"""Общий модуль кейсов P1 (specs/AI-12.md; переиспользуют AI-28 и AI-31). Только stdlib и `jsonschema`.

- `load_case(case_dir)` — шаблон задачи, рубрика и схема сдачи кейса;
- `make_task(case_dir, variant_id, data)` — `task.json` варианта: шаблон + `variant_id` + `data` (содержимое
  `manifest.json` варианта), проверка по `ai-track/contracts/task.schema.json`, иначе `ValueError`;
- `case_errors(case_dir)` — структурные проверки материалов кейса (пустой список — норма): таблица допусков
  `teacher.md` ↔ поля шаблона, план пары ↔ PPA-13, `required_checks` ↔ чек-лист `task.md`, ID заблуждений ↔ банк,
  раздел «Честное ограничение варианта», рубрика (ADR 0018 D4), раздаваемые файлы без фикстурных решений и эталонов
  (DL-23).

Дописано в AI-28 (кейс П3, панель Rossmann): `panel_entries(panel_toml)` — записи `data` для `train.csv`, `store.csv`
из `panel.toml`; `check_panel_size(panel_dir, limit_mb)`; `case_config`/`gitignore_fragment` — режим хранения панели
у группы из `case.toml` (DL-25); формулировка «Честного ограничения» по кейсу — `HONEST_PHRASES` (AI-31 добавил
кейс П4 `p4-group`).

Состав каталога кейса: `task.template.json`, `results.case.schema.json`, `rubric.toml`, `task.md`, `teacher.md`.
Студентам раздаётся всё, кроме `teacher.md`.
"""
import copy
import json
import re
import tomllib
from pathlib import Path

from jsonschema import Draft202012Validator

AI = Path(__file__).resolve().parents[1]
REPO = AI.parent
TASK_SCHEMA = AI / "contracts" / "task.schema.json"
PRE_PILOT = AI / "config" / "pre_pilot.toml"
TEMPLATE_DIR = AI / "template"
FIXTURE_CASES = AI / "fixtures" / "cases"
BANK_DIR = REPO / "1. Дизайн и анализ экспериментов" / "bank"

TEMPLATE = "task.template.json"
CASE_SCHEMA = "results.case.schema.json"
RUBRIC = "rubric.toml"
TASK_MD = "task.md"
TEACHER_MD = "teacher.md"
CASE_FILES = (TEMPLATE, CASE_SCHEMA, RUBRIC, TASK_MD, TEACHER_MD)
TEACHER_ONLY = (TEACHER_MD,)

# Разделы и формулировки, общие для всех кейсов
SEC_HONEST = "Честное ограничение варианта"
SEC_TOL = "Допуски по полям"
SEC_PLAN = "План пары"
SEC_CHECKLIST = "Чек-лист"
HONEST_PHRASE = "варианты различаются реализацией случайности"
# Кейсы со своей формулировкой честного ограничения (каталог кейса → обязательная формулировка); остальные — HONEST_PHRASE
HONEST_PHRASES = {"p3-group": "варианты различаются составом пула и параметрами эффекта в коридоре (DL-18)",
                  "p4-group": "варианты различаются реализацией случайности; принятые варианты условны на отбор "
                              "(DL-17, DL-19)"}
TOL_TYPES = {"замкнутая форма": False, "Монте-Карло": True}   # тип строки таблицы допусков → есть ли у поля mc
PLAN_SECTION = "ppa_13"
RUBRIC_MIN, RUBRIC_MAX = 4, 6
LEVELS = ("level_0", "level_1", "level_2")
VERIFY_SUFFIX = "-verify"
FORBIDDEN_WORD = "reference"
FIXTURE_LINK = "fixtures/cases"

MC_ID = re.compile(r"MC-[a-z]+(?:-[a-z]+)*-\d+[a-z]")
BANK_ID = re.compile(r"\*ID:\*\s*`([^`]+)`")
RANGE = re.compile(r"^(\d+)\s*[–-]\s*(\d+)$")


# ---------------------------------------------------------------- загрузка и сборка задачи

def _json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_case(case_dir) -> dict:
    """Материалы кейса: {"template": шаблон task.json, "rubric": рубрика, "schema": схема сдачи кейса}."""
    case_dir = Path(case_dir)
    with open(case_dir / RUBRIC, "rb") as f:
        rubric = tomllib.load(f)
    return {"template": _json(case_dir / TEMPLATE), "rubric": rubric, "schema": _json(case_dir / CASE_SCHEMA)}


def make_task(case_dir, variant_id, data) -> dict:
    """`task.json` варианта: шаблон кейса + `variant_id` + `data` (список `{path, sha256, rows}` из manifest.json).

    Результат проверяется схемой `task`; при нарушении — `ValueError` с путями ошибок (без значений).
    """
    task = copy.deepcopy(load_case(case_dir)["template"])
    task["variant_id"] = variant_id
    task["data"] = copy.deepcopy(list(data))
    validator = Draft202012Validator(_json(TASK_SCHEMA))
    bad = sorted(e.json_path for e in validator.iter_errors(task))
    if bad:
        raise ValueError("task.json не проходит схему task: " + ", ".join(bad))
    return task


# ---------------------------------------------------------------- разбор markdown

def sections(text) -> dict:
    """Разделы `## …` markdown: заголовок → тело (до следующего `## `)."""
    out, name, buf = {}, None, []
    for line in text.splitlines():
        if line.startswith("## "):
            if name is not None:
                out[name] = "\n".join(buf)
            name, buf = line[3:].strip(), []
        elif name is not None:
            buf.append(line)
    if name is not None:
        out[name] = "\n".join(buf)
    return out


def section(text, prefix):
    """Тело первого раздела, чей заголовок начинается с `prefix`; None, если такого нет."""
    for name, body in sections(text).items():
        if name.startswith(prefix):
            return body
    return None


def table_rows(body) -> list[list[str]]:
    """Строки markdown-таблицы без заголовка и разделителя; ячейки без обрамляющих пробелов."""
    rows = [line.strip() for line in (body or "").splitlines() if line.strip().startswith("|")]
    cells = [[c.strip() for c in re.split(r"(?<!\\)\|", r[1:-1] if r.endswith("|") else r[1:])] for r in rows]
    return cells[2:]


def _unquote(cell):
    return cell.strip().strip("`").strip()


def tolerance_table(teacher_text) -> dict:
    """Таблица «Допуски по полям»: поле → тип строки (второй столбец)."""
    return {_unquote(r[0]): r[1] for r in table_rows(section(teacher_text, SEC_TOL)) if len(r) >= 2}


def plan_table(teacher_text) -> dict:
    """Таблица «План пары»: этап (`warmup`…) → [мин, макс] (второй столбец `a–b`; иначе — None)."""
    out = {}
    for r in table_rows(section(teacher_text, SEC_PLAN)):
        m = RANGE.match(r[1]) if len(r) >= 2 else None
        out[_unquote(r[0])] = [int(m.group(1)), int(m.group(2))] if m else None
    return out


def checklist(task_text) -> list[str]:
    """Нумерованный список раздела «Чек-лист» `task.md`, по порядку."""
    body = section(task_text, SEC_CHECKLIST) or ""
    return [m.group(1).strip() for m in re.finditer(r"^\d+\.\s+(.+)$", body, flags=re.M)]


def bank_ids(bank_dir=BANK_DIR) -> set:
    """ID заблуждений из банка вопросов (`*ID:* `MC-…``)."""
    ids = set()
    for p in sorted(Path(bank_dir).glob("*.md")):
        ids.update(BANK_ID.findall(p.read_text(encoding="utf-8")))
    return ids


# ---------------------------------------------------------------- проверки

def _plan_errors(teacher_text, pre_pilot=PRE_PILOT) -> list[str]:
    with open(pre_pilot, "rb") as f:
        ppa = tomllib.load(f)[PLAN_SECTION]
    stages = {k: v for k, v in ppa.items() if isinstance(v, list)}
    got = plan_table(teacher_text)
    errors = []
    if list(got) != list(stages):
        errors.append(f"teacher.md: этапы плана {list(got)} ≠ {PLAN_SECTION} {list(stages)}")
    for k, v in stages.items():
        if k in got and got[k] != v:
            errors.append(f"teacher.md: этап {k}: минуты не совпадают с {PLAN_SECTION}")
    if sum(v[1] for v in stages.values()) > ppa["total_max"]:
        errors.append(f"{PLAN_SECTION}: сумма максимумов больше total_max")
    return errors


def _tolerance_errors(template, teacher_text) -> list[str]:
    table = tolerance_table(teacher_text)
    fields = {f["name"]: "mc" in f for f in template["fields"]}
    errors = []
    if set(table) != set(fields):
        errors.append(f"teacher.md: «{SEC_TOL}»: поля таблицы ≠ поля шаблона "
                      f"(лишние {sorted(set(table) - set(fields))}, нет {sorted(set(fields) - set(table))})")
    for name, kind in table.items():
        if name in fields and TOL_TYPES.get(kind) is not fields[name]:
            errors.append(f"teacher.md: «{SEC_TOL}»: поле {name}: тип «{kind}» не соответствует mc в шаблоне")
    return errors


def _rubric_errors(rubric) -> list[str]:
    crit = rubric.get("criteria", [])
    errors = []
    if not rubric.get("version"):
        errors.append("rubric.toml: нет version")
    if not RUBRIC_MIN <= len(crit) <= RUBRIC_MAX:
        errors.append(f"rubric.toml: критериев {len(crit)}, нужно {RUBRIC_MIN}–{RUBRIC_MAX}")
    if sum(1 for c in crit if c.get("key") is True) != 1:
        errors.append("rubric.toml: ключевой критерий должен быть ровно один")
    for c in crit:
        for lv in ("id", "title", *LEVELS):
            if not str(c.get(lv, "")).strip():
                errors.append(f"rubric.toml: критерий {c.get('id')}: пусто {lv}")
        if not isinstance(c.get("key"), bool):
            errors.append(f"rubric.toml: критерий {c.get('id')}: key не bool")
    if not any(str(c.get("id", "")).endswith(VERIFY_SUFFIX) for c in crit):
        errors.append(f"rubric.toml: нет критерия *{VERIFY_SUFFIX} (независимая проверка чисел агента)")
    return errors


def distributed_files(case_dir) -> list[Path]:
    """Что раздаётся студентам: файлы кейса, кроме `teacher.md`, и шаблон репозитория `ai-track/template/`."""
    case_dir = Path(case_dir)
    files = [p for p in sorted(case_dir.rglob("*")) if p.is_file() and p.name not in TEACHER_ONLY]
    files += [p for p in sorted(TEMPLATE_DIR.rglob("*")) if p.is_file() and "__pycache__" not in p.parts]
    return files


def _nonblank(text):
    return [line.strip() for line in text.splitlines() if line.strip()]


def contains_lines(text, needle) -> bool:
    """Содержит ли `text` все непустые строки `needle` подряд (сравнение построчно, без пустых строк)."""
    hay, sub = _nonblank(text), _nonblank(needle)
    if not sub:
        return False
    return any(hay[i:i + len(sub)] == sub for i in range(len(hay) - len(sub) + 1))


def fixture_solutions(case_dir) -> list[Path]:
    """Фикстурные решения кейса: `ai-track/fixtures/cases/<кейс>/*/src/solution.py` (DL-23)."""
    return sorted((FIXTURE_CASES / Path(case_dir).name).glob("*/src/solution.py"))


def leak_errors(case_dir) -> list[str]:
    """Критерий 8 (DL-23): раздаваемые файлы не равны и не содержат фикстурных решений, без `reference`
    и без ссылок на `fixtures/cases`."""
    errors = []
    sols = {p: p.read_text(encoding="utf-8") for p in fixture_solutions(case_dir)}
    for p in distributed_files(case_dir):
        try:
            text = p.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            errors.append(f"{p.name}: не UTF-8 текст")
            continue
        if FORBIDDEN_WORD in text:
            errors.append(f"{p}: содержит «{FORBIDDEN_WORD}»")
        if FIXTURE_LINK in text:
            errors.append(f"{p}: ссылка на {FIXTURE_LINK}")
        for sp, src in sols.items():
            if text == src or contains_lines(text, src):
                errors.append(f"{p}: содержит фикстурное решение {sp.parent.parent.name}")
    return errors


def case_errors(case_dir) -> list[str]:
    """Структурные проверки материалов кейса (критерии 2–5 и 8 specs/AI-12.md); пустой список — норма."""
    case_dir = Path(case_dir)
    missing = [n for n in CASE_FILES if not (case_dir / n).is_file()]
    if missing:
        return [f"{case_dir.name}: нет файлов {missing}"]
    case = load_case(case_dir)
    template = case["template"]
    task_text = (case_dir / TASK_MD).read_text(encoding="utf-8")
    teacher_text = (case_dir / TEACHER_MD).read_text(encoding="utf-8")
    errors = []
    errors += _tolerance_errors(template, teacher_text)
    errors += _plan_errors(teacher_text)
    if checklist(task_text) != template.get("required_checks"):
        errors.append("task.md: чек-лист ≠ required_checks шаблона (дословно и по порядку)")
    known = bank_ids()
    for name in CASE_FILES:
        for mc_id in sorted(set(MC_ID.findall((case_dir / name).read_text(encoding="utf-8")))):
            if mc_id not in known:
                errors.append(f"{name}: {mc_id} нет в банке")
    phrase = HONEST_PHRASES.get(case_dir.name, HONEST_PHRASE)
    honest = section(teacher_text, SEC_HONEST)
    if honest is None or phrase not in honest:
        errors.append(f"teacher.md: нет раздела «{SEC_HONEST}» с формулировкой «{phrase}…»")
    errors += _rubric_errors(case["rubric"])
    errors += leak_errors(case_dir)
    return errors


# ---------------------------------------------------------------- панель кейса П3 (AI-28, DL-16, DL-25)

CASE_TOML = "case.toml"
PANEL_FILES = ("train", "store")          # ключи panel.toml: <имя>_sha256, <имя>_rows; файл data/<имя>.csv
PANEL_MODES = ("commit", "local")
PANEL_UNFILLED = "заполните panel.toml по первому запуску (AI-27)"


def panel_entries(panel_toml_path) -> list[dict]:
    """Записи `task.json.data` для панели: `[{path, sha256, rows}]` по `train.csv`, `store.csv` из `panel.toml`.

    Пустой sha256 или `rows = 0` (до первого запуска преподавателя) → `ValueError`.
    """
    with open(panel_toml_path, "rb") as f:
        panel = tomllib.load(f)
    out = []
    for name in PANEL_FILES:
        sha, rows = panel.get(f"{name}_sha256", ""), panel.get(f"{name}_rows", 0)
        if not sha or not rows:
            raise ValueError(PANEL_UNFILLED)
        out.append({"path": f"data/{name}.csv", "sha256": sha, "rows": int(rows)})
    return out


def check_panel_size(panel_dir, limit_mb) -> list[str]:
    """Файлы панели больше `limit_mb` МиБ (предел — `case.toml: github_file_limit_mb`); пустой список — норма."""
    errors = []
    for name in PANEL_FILES:
        p = Path(panel_dir) / f"{name}.csv"
        size_mb = p.stat().st_size / 2 ** 20
        if size_mb > limit_mb:
            errors.append(f"{p.name}: {size_mb:.1f} МиБ больше предела {limit_mb} МиБ — режим panel_mode = \"local\"")
    return errors


def case_config(case_dir) -> dict:
    """`case.toml` кейса; `panel_mode` ∈ PANEL_MODES, иначе `ValueError`."""
    with open(Path(case_dir) / CASE_TOML, "rb") as f:
        cfg = tomllib.load(f)
    if cfg.get("panel_mode") not in PANEL_MODES:
        raise ValueError(f"{CASE_TOML}: panel_mode должен быть одним из {PANEL_MODES}")
    return cfg


def gitignore_fragment(case_dir) -> list[str]:
    """Строки, которые раздача (AI-14) дописывает в `.gitignore` группы: `gitignore.local` в режиме `local`,
    пусто в режиме `commit`."""
    cfg = case_config(case_dir)
    return list(cfg["gitignore"]["local"]) if cfg["panel_mode"] == "local" else []
