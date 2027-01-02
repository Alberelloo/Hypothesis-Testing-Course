"""Закрытые множества и реестры формата `practice-skeleton/2` (ENV-34a).

Единственный источник правды для валидатора (`validate.py`) и сборки (34b). Тайминг и `ID_RX` — те же,
что в `env/practice.py` (ENV-08 §B); их равенство проверяет тест `test_env127_schema_matches_env08`.
Токенизатор чисел везде один — `_iter_numbers` из `env/practice.py` (ENV-128); своей реализации в kit нет.
"""
import importlib.util
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]          # корень репозитория
SCHEMA = "practice-skeleton/2"
# Контракт /3 (ADR 0056): практика без фаз и минут — билет, кейс, сдача. /2 заморожен для П2–П7.
SCHEMA_V3 = "practice-skeleton/3"
# Контракт /4 (ADR 0058): минимальный студенческий ноутбук — brief → data → task → criteria,
# эталон, проверки, справочник и инструменты — teacher-only. /3 заморожен без носителя.
SCHEMA_V4 = "practice-skeleton/4"
ENV_MODULE = "practice_env_source"                  # имя модуля env/practice.py в sys.modules

# Фазы практики — те же kind, что metadata.practice (ENV-08 §B).
KINDS = ("self", "warmup", "intro", "checkpoint", "wrapup")
# Открыватели /3: brief → ticket → case × N → submission (порядок проверяет validate.py).
KINDS_V3 = ("brief", "ticket", "case", "submission")
# Открыватели /4: четыре общих открывателя и teacher-only case; остальное — teacher-only содержимое.
KINDS_V4 = ("brief", "data", "task", "criteria", "case")
STUDENT_KINDS_V4 = ("brief", "data", "task", "criteria")
# Блоки-содержимое внутри фазы (у блока ровно одно из kind / role):
#   method   — определения, формулы, условия применимости; LLM их не переписывает (спека ENV-34, раздел C);
#   tool     — готовый код инструмента (функция по формуле) + тот же метод-текст; «реализуй функцию» — не шаг;
#   exercise — упражнение-инструмент вне точки, с эталоном; разрешено только в self / warmup.
ROLES = ("method", "tool", "exercise")
# В /3 решений в student нет: exercise запрещён, остаются только справочник и инструменты.
ROLES_V3 = ("method", "tool")
ROLES_V4 = ROLES_V3
# Поле решения /4: заголовок и пустые code-ячейки, которые студент заполняет сам.
SOLUTION_FIELD_TITLE = "# Решение"
SOLUTION_FIELD_CELLS = 3
# Организационные тексты /4 — только про задачу и данные; процесс сдачи и структуры шагов в них нет.
PROCESS_MARKERS_V4 = (
    "билет", "дедлайн", "защит", "сдач", "пересдач", "апелляц", "лог сессии", "ваш ответ", "эталон",
    "рубрик", "не достигнут", "частично", "достигнут",
)
STEP_STRUCTURE_RX_V4 = r"(?m)^#{1,6}\s*Шаг\b|\bШаг\s+[A-ZА-Я]?\d+\b|\b[LAK]\d\b"
STEP_ID_RX_V4 = STEP_STRUCTURE_RX_V4
# Тип крупного шага (ADR 0043 D2).
STEP_TYPES = ("data-prep", "design", "validate", "estimate", "present", "decide")
HOURS = (1.5, 3.0)

WARMUP_MINUTES = 10
INTRO_MINUTES = 5
CHECKPOINT_COUNT = 3
CHECKPOINT_MIN = 10
CHECKPOINT_MAX = 15
SUB_MINUTES = 10            # подфазы точки: post 2 + explain 3 + review 5 (env/practice.py, SUB_MINUTES)
TOTAL_MINUTES = 90
SELF_MIN_RANGE = (20, 30)   # бюджет шага в self-фазе (спека ENV-34, раздел F) — предупреждение вне диапазона

ID_RX = r"^[A-Za-z0-9_-]{1,16}$"      # id блоков — как ID_RX в env/practice.py
NAME_RX = r"^[a-z][a-z0-9_]*$"        # needs, machine_checks, requires.id / metric, tool, ключи NUMBERS
LECTURE_RX = r"^(?:\d{2}|П\d)$"       # «опирается на»: лекция или практика текущего курса

# --- закрытые множества полей (неизвестное поле — ошибка: в каркасе нет места seed, company, params и т. п.)
TOP_KEYS = frozenset(("schema", "id", "version", "title", "lectures", "hours", "needs",
                      "allowed_constants", "context_blocks", "requires", "block"))
PHASE_KEYS = frozenset(("id", "kind", "minutes", "title", "text", "bank", "step"))
TOP_KEYS_V3 = TOP_KEYS | {"ticket_lecture", "ticket_order", "tickets", "assessment"}
PHASE_KEYS_V3 = frozenset(("id", "kind", "title", "text", "step"))     # без minutes и bank
# P1-07 §6: `checks_mode = "build"` — проверки шага (`check/<шаг>.py`) исполняются на сборке, а не ячейками
# в тетради; поле только у /4, отсутствие = прежнее поведение (ячейки role=check остаются в тетради).
# extra_rubrics — рубрики без шага (P1-10 §4.3.4): файл проверяется как рубрика шага и печатается в rubrics.md после шагов; только /4.
TOP_KEYS_V4 = TOP_KEYS_V3 | {"checks_mode", "extra_rubrics", "tools"}   # PF-00: tools — обязательный список /4
# PF-00: инструменты преамбулы /4 выбираются каркасом по именам сегментов kit/tools.py.
TOOLS_PATH = ROOT / "practice-kit" / "kit" / "tools.py"
TOOL_NAME_RX = r"^[A-Za-z_][A-Za-z0-9_]*$"
TOOL_SEGMENT_SEP = "\n\n"        # сегмент кончается "\n"; разделитель даёт ровно 2 пустые строки (как в tools.py)


def tool_segments(source: str) -> tuple[str, dict[str, str]]:
    """Разобрать текст Python-модуля на шапку и сегменты верхнего уровня (PF-00 §5.1).

    Шапка — все строки до первой строки `def `/`class ` верхнего уровня (включая пустые перед ней).
    Сегмент — узел FunctionDef/ClassDef верхнего уровня плюс все узлы верхнего уровня НЕ def/class
    (import, присваивания, выражения), идущие после предыдущего def/class и до него; текст сегмента —
    строки от первой строки первого такого узла (или от строки def/class, если их нет) до `end_lineno`
    узла включительно, с конечным "\n". Комментарии и пустые строки между концом предыдущего
    def/class и первым узлом сегмента в сегмент не входят. При повторном имени (легаси- и
    типизированная версии) значение — последнее определение, позиция в dict — по первому.
    Ошибки (`build_error()`): модуль без def/class верхнего уровня.
    """
    import ast
    tree = ast.parse(source)
    lines = source.split("\n")
    nodes = tree.body
    is_def = lambda n: isinstance(n, (ast.FunctionDef, ast.ClassDef))   # noqa: E731
    first = next((n for n in nodes if is_def(n)), None)
    if first is None:
        raise build_error()("tools.py: нет ни одного def/class верхнего уровня")
    head = "\n".join(lines[: first.lineno - 1]) + "\n"
    segments: dict[str, str] = {}
    pending: list = []
    for node in nodes[nodes.index(first):]:
        if not is_def(node):
            pending.append(node)
            continue
        start = pending[0].lineno if pending else node.lineno
        segments[node.name] = "\n".join(lines[start - 1: node.end_lineno]) + "\n"
        pending = []
    return head, segments


def tool_names(source: str | None = None) -> tuple[str, ...]:
    """Имена сегментов tools.py (или переданного текста) в порядке первого определения."""
    return tuple(tool_segments(TOOLS_PATH.read_text(encoding="utf-8") if source is None else source)[1])


PHASE_KEYS_V4 = PHASE_KEYS_V3
CHECKS_MODES = ("cells", "build")
DEFAULT_CHECKS_MODE = "cells"
# Порядок билета и разбора предыдущего кейса (ADR 0051 D1). П1 — ticket-first: предыдущего кейса нет.
TICKET_ORDERS = ("ticket-first", "review-then-ticket", "ticket-then-review")
TICKET_COUNT = 30                                              # ADR 0051 D4
TICKETS_SCHEMA = "practice-tickets/2"                          # P1-02 §2.6: шкала 0–10, hints, без followup
TICKET_ANCHORS = (0, 5, 10)                                    # §2.6: три якоря критериев билета
TICKET_TOPICS_COUNT = 11                                       # авторская редакция П1: список тем заказчика
# Организационные числа ADR 0050/0051/0053: закрытый список для текстов brief/ticket/submission,
# tickets.toml и assessment.md (там нет данных кейса — только устройство формата и оценивания).
# Новое организационное число — только с задачей. Сверка токенов — по записи токена (`0053` не `53`).
ORG_CONSTANTS = ("0", "1", "2", "3", "4", "5", "6", "7", "8", "10", "22.5", "23", "30", "45", "59", "100",
                 "0050", "0051", "0053")
CONTENT_KEYS = frozenset(("id", "role", "title", "text", "tool", "solution"))
STEP_KEYS = frozenset(("type", "question", "compute", "visualize", "arrive", "inputs", "artefact",
                       "student_decides", "allowed_approaches", "forbidden", "machine_checks",
                       "rubric", "solution", "check"))
REQUIRES_KEYS = frozenset(("id", "metric", "lo", "hi"))
MANAGED_DIRS = ("text", "solution", "check", "rubrics")
# Части шага, которые кейс вправе переписать. /4 (P1-08 §4.1): только discussion — абзац `<шаг>.task`
# в тетрадь не идёт; `n<k>` у /4 допустимы отдельно (validate.py). /2 и /3 (П2–П7) не меняем: у них task есть.
CONTEXT_PARTS = ("discussion",)
CONTEXT_PARTS_LEGACY = ("task", "discussion")

SKELETON_DIR = ROOT / "practice-kit" / "skeletons"

# --- плейсхолдеры: {{entities.*}} → needs (словарь домена), {{case.*}} → вход кейса, {{n.*}} → реестр чисел,
# {{ref.*}} → id ссылки из kit/refs.toml (P1-07 §4: https-ссылка на раздел лекции сайта)
PLACEHOLDER_RX = re.compile(r"\{\{([^{}]*)\}\}")
# id ссылки на раздел лекции может содержать дефис (`delta-table`, `ni-test` — kit/refs.toml).
PLACEHOLDER_OK_RX = re.compile(r"(entities|case|n|ref)\.([A-Za-z_][A-Za-z0-9_-]*)")
REF_PLACEHOLDER_PREFIX = "ref."
NUMBER_LITERAL_RX = re.compile(r"[+-]?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?")   # формат записи allowed_constants

# --- рубрика: 4–6 критериев × 3 уровня; четыре аспекта обязательны (ADR 0043 D3)
RUBRIC_MIN, RUBRIC_MAX, RUBRIC_COLUMNS = 4, 6, 4     # четвёртый столбец — название критерия
RUBRIC_ASPECTS = (
    ("подход", "выбор подхода и основание"),
    ("услови", "корректность условий применимости"),
    ("артефакт", "качество артефакта"),
    ("решение", "решение и следующий шаг"),
)

# --- контекст старых практик, которому в каркасе не место (ENV-128). Список закрытый: новая строка —
# только вместе с задачей и источником. Слова самого домена (маркетплейс, подписка, доставка, самовывоз,
# даркстор) сюда не входят — это кейсы одного домена, а не старые сферы (ADR 0043 D1).
LEGACY_CONTEXT = (
    (r"rossmann", "П3: внешний датасет Rossmann (reports/audit-practices-data.md, раздел 1)"),
    (r"online\s+retail", "П1: внешний датасет Online Retail II (там же)"),
    (r"kaggle", "П1, П3: внешние данные Kaggle (specs/ENV-34.md, ENV-142)"),
    (r"(?<![\w-])отел|гостиниц|(?<![a-z])hotel", "П4: сфера «бронирование отелей» (аудит, раздел 4)"),
    (r"тревел|(?<![a-z])travel(?![a-z])", "П4: та же сфера"),
    (r"дрогер", "П3: сфера «сеть дрогери» (аудит, раздел 4)"),
    (r"(?<![a-z])saas(?![a-z])|тарифн", "П6: сфера «подписка / SaaS, тарифы» (аудит, раздел 4)"),
    (r"великобритан|(?<![a-z])uk(?![a-z])|united\s+kingdom", "П1: данные по Великобритании (аудит, раздел 4)"),
)

# --- заготовка «реализуй функцию» в точке запрещена (ENV-129): формулировка или def с пустым телом.
STUB_PHRASE_RX = re.compile(
    r"реализуй(?:те)?\s+функцию|напиши(?:те)?\s+функцию|допиши(?:те)?\s+функцию"
    r"|верните\s+функцию|implement\s+the\s+function", re.I)
STUB_BODY_RX = re.compile(r"NotImplementedError|ВАШ\s+КОД|YOUR\s+CODE|\bTODO\b")
STUB_DEF_RX = re.compile(r"^([ \t]*)def\s+\w+\s*\(")
IDENT_RX = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


def stub_functions(text):
    """Имена функций в `text`, чьё тело — заготовка: `NotImplementedError`, `# ВАШ КОД` или только `pass` / `...`.

    Тело — строки с отступом глубже `def` до первой строки с отступом не глубже; докстрока не считается телом.
    """
    out = []
    lines = text.split("\n")
    for i, line in enumerate(lines):
        m = STUB_DEF_RX.match(line)
        if not m:
            continue
        base = len(m.group(1))
        body = []
        for nxt in lines[i + 1:]:
            if not nxt.strip():
                body.append(nxt)
                continue
            if len(nxt) - len(nxt.lstrip(" \t")) <= base:
                break
            body.append(nxt)
        joined = "\n".join(body)
        stripped = [b.strip() for b in body if b.strip()]
        if STUB_BODY_RX.search(joined) or all(b in ("pass", "...", '"""', "'''") or b.startswith(('"""', "'''")) for b in stripped):
            if stripped:
                out.append((i + 1, line.strip()))
    return out


def env_practice():
    """`env/practice.py`, загруженный по пути (в репозитории нет пакета `env`): токенизатор чисел C.1.

    Модуль один на процесс и лежит в `sys.modules`: `BuildError` из него — один и тот же класс для всех
    `except` сборки (иначе ошибка стадии text не ловится обработчиком CLI)."""
    path = ROOT / "env" / "practice.py"
    mod = sys.modules.get(ENV_MODULE)
    if mod is None or Path(getattr(mod, "__file__", "")).resolve() != path.resolve():
        spec = importlib.util.spec_from_file_location(ENV_MODULE, path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        sys.modules[ENV_MODULE] = mod
    return mod


def build_error():
    """Класс `BuildError` из env/practice.py — единая ошибка сборки (ENV-34b): не прошедший валидацию комплект не экспортируется."""
    return env_practice().BuildError


def number_tokens(text):
    """Числовые токены `text` — `[(tok, value, line)]`, токенизатор `_iter_numbers` из `env/practice.py`.

    Перед разбором плейсхолдеры заменяются пробелами той же длины (числа приходят только подстановкой),
    URL убирает `_normalize`. Строка считается по исходному тексту. Слепые зоны токенизатора — те же, что
    в ENV-08 C.1 (число без ведущей цифры, десятичная запятая, число словами), это граница формата.
    """
    mod = env_practice()
    out = []
    for line_no, line in enumerate(text.split("\n"), 1):
        norm = mod._normalize(PLACEHOLDER_RX.sub(lambda m: " " * len(m.group(0)), line))
        out.extend((tok, value, line_no) for tok, value, _unit, _sig in mod._iter_numbers(norm))
    return out


def course_bank_dir():
    """Каталог `bank/` Курса I (единственный каталог `^\\d\\. ` с `bank/`) или None — вне репозитория."""
    for course_dir in sorted(p for p in ROOT.iterdir() if p.is_dir() and re.match(r"^\d\. ", p.name)):
        if (course_dir / "bank").is_dir():
            return course_dir / "bank"
    return None


def skeleton_paths():
    """`skeleton.toml` всех каркасов `practice-kit/skeletons/*/` (по алфавиту id)."""
    if not SKELETON_DIR.is_dir():
        return []
    return sorted(SKELETON_DIR.glob("*/skeleton.toml"))
