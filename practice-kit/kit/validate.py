"""Валидатор каркаса практики — формат `practice-skeleton/2` (ENV-34a; инварианты ENV-127…129).

Только stdlib (`tomllib`, `ast`). Команды из корня репозитория:

    python -m practice_kit.validate practice-kit/skeletons/p2-checkout
    python -m practice_kit validate --all [--strict] [--json]

`validate(path, registry=None) -> Report`. `Report.errors` — то, что на сборке станет `BuildError`;
`Report.warnings` — то, что сборка обязана превратить в ошибку (`--strict`). Каждая запись —
`Issue(path, reason)`: путь относительно корня репозитория (с номером строки, если он известен) и причина.

Что проверяется (все проверки машинные; формулировки правил — README kit-а):
  схема      обязательные поля и типы, закрытые множества kind / role / step.type, неизвестные поля,
             уникальные id, минуты и порядок фаз (ENV-08 §B), ссылки на файлы;
  шаг        compute / visualize / arrive заполнены, два и более подходов, машинные проверки есть
             в check/, рубрика 4–6 критериев × 3 уровня, решение и проверка на месте; в checkpoint
             нет заготовки «реализуй функцию» (ENV-129); `NUMBERS` эталона шага объявлен и читается
             тем же разбором, что в сборщике (`numbers_keys`, ENV-34c-fix);
  контекст   в текстах нет чисел вне allowed_constants (токенизатор `env/practice.py`, ENV-128),
             нет имён и сфер старых практик; плейсхолдеры разрешаются из реестра.
"""
import ast
import json
import re
import sys
import tomllib
from collections import namedtuple
from pathlib import Path

from practice_kit import schema as S
from practice_kit import refs as R

Issue = namedtuple("Issue", ["path", "reason"])

ROLES_STEP = ("checkpoint", "self")      # крупный шаг живёт только в этих фазах
EXT_MD = {"text": ".md", "rubrics": ".md", "solution": ".py", "check": ".py"}


def _is_int(x):
    return isinstance(x, int) and not isinstance(x, bool)


def _is_num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _text(x):
    return isinstance(x, str) and x.strip() != ""


# P1-07 §4: текст ссылки = заголовок раздела лекции (в нём бывают цифры, напр. «шаги 1–4»). Это название
# раздела, а не число-утверждение каркаса: для ENV-135 ссылка `[…]({{ref.<id>}})` вырезается целиком.
REF_LINK_RX = re.compile(r"\[[^\]]*\]\(\{\{ref\.[^{}]+\}\}\)")


def _mask_ref_links(text):
    return REF_LINK_RX.sub(lambda m: " " * len(m.group(0)), text)


def _str_list(x, at_least=0, unique=False):
    return (isinstance(x, list) and len(x) >= at_least and all(_text(i) for i in x)
            and (not unique or len(set(x)) == len(x)))


class Report:
    """Список ошибок и предупреждений одного каркаса."""

    def __init__(self):
        self.errors = []
        self.warnings = []

    def _rel(self, path, line=None):
        p = Path(path).resolve()
        try:
            out = p.relative_to(S.ROOT).as_posix()
        except ValueError:
            out = p.as_posix()
        return f"{out}:{line}" if line else out

    def error(self, path, reason, line=None):
        self.errors.append(Issue(self._rel(path, line), reason))

    def warn(self, path, reason, line=None):
        self.warnings.append(Issue(self._rel(path, line), reason))

    @property
    def ok(self):
        return not self.errors


def _walk_strings(node, trail=""):
    """Все строки TOML-документа: `[(где, значение)]`."""
    if isinstance(node, str):
        yield trail or "<root>", node
    elif isinstance(node, list):
        for i, x in enumerate(node):
            yield from _walk_strings(x, f"{trail}[{i}]")
    elif isinstance(node, dict):
        for key, x in node.items():
            yield from _walk_strings(x, f"{trail}.{key}" if trail else key)


def _rubric_table(text):
    """Первая таблица Markdown: `(шапка, строки)`; вторая строка — разделитель. `None`, если таблицы нет."""
    rows, current = [], []
    for line in text.split("\n"):
        if line.lstrip().startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            current.append(cells)
        elif current:
            break
    if len(current) < 2:
        return None
    if not all(re.fullmatch(r":?-+:?", c) for c in current[1]):
        return None
    return current[0], current[2:]


# ---------------------------------------------------------------- NUMBERS: один разбор для валидатора и сборщика
# До ENV-34c-fix валидатор читал `NUMBERS` через `ast` (любая раскладка), а сборщик — построчной регэксплой
# «четыре пробела, ключ, запятая» до строки `)`: кортеж в одну строку проходил валидатор и падал на сборке
# с «NUMBERS пуст». Спека ENV-34 §A раскладку не нормирует, поэтому правило одно — `ast`: кортеж или список
# строковых литералов в любой раскладке, а причины отказов (`numbers_problem`) общие для обеих сторон.
Numbers = namedtuple("Numbers", ["line", "keys"])   # строка объявления; `[(строка, ключ)]` в порядке записи
NUMBERS_FORM = "NUMBERS — кортеж или список строк-ключей реестра чисел (в одну или несколько строк)"
NUMBERS_EMPTY = "NUMBERS пуст: эталон шага публикует в реестр чисел хотя бы один ключ"
NUMBERS_MISSING = "эталон шага не объявляет NUMBERS — кортеж строк-ключей, которые он публикует в реестр чисел"


class NumbersError(ValueError):
    """Объявление `NUMBERS` — не кортеж (список) строковых литералов: `reason` и `line` — для отчёта и BuildError."""

    def __init__(self, reason, line=None):
        super().__init__(reason)
        self.reason, self.line = reason, line


def numbers_keys(tree):
    """Ключи `NUMBERS` эталона или проверки — единственный разбор для валидатора и сборщика (ENV-34c-fix).

    `tree` — модуль после `ast.parse`. Читает присваивания `NUMBERS = (...)` и `NUMBERS: T = (...)` на верхнем
    уровне любой корректной раскладки — то, что валидатор пропускает, сборщик (`build.declared_numbers`) читает
    так же. Возвращает `Numbers(строка объявления, [(строка, ключ)])` — повторы внутри файла сохранены, их
    проверяет `numbers_problem`; `None`, если `NUMBERS` в файле не объявлен. Не кортеж строковых литералов —
    `NumbersError` с причиной и строкой.
    """
    line, keys, declared = None, [], False
    for node in tree.body:
        if isinstance(node, ast.Assign):
            targets = node.targets
        elif isinstance(node, ast.AnnAssign) and node.value is not None:
            targets = [node.target]
        else:
            continue
        if not any(isinstance(t, ast.Name) and t.id == "NUMBERS" for t in targets):
            continue
        if not declared:
            line, declared = node.lineno, True
        value = node.value
        if not isinstance(value, (ast.Tuple, ast.List)) or not all(
                isinstance(e, ast.Constant) and isinstance(e.value, str) for e in value.elts):
            raise NumbersError(NUMBERS_FORM, node.lineno)
        keys.extend((e.lineno, e.value) for e in value.elts)
    return Numbers(line, keys) if declared else None


def numbers_problem(decl):
    """Первая причина, почему объявленные ключи `NUMBERS` (`Numbers`) не годятся: `(строка, причина)` или `None`.

    Правило одно для валидатора и сборщика: имя `[a-z][a-z0-9_]*` (`schema.NAME_RX`), без повторов внутри файла,
    не пусто. Повторы между файлами каркаса проверяет только валидатор — реестр чисел один на каркас.
    """
    for line_no, key in decl.keys:
        if not re.fullmatch(S.NAME_RX, key):
            return line_no, f"ключ реестра чисел {key!r} — имя [a-z][a-z0-9_]*"
    seen = set()
    for line_no, key in decl.keys:
        if key in seen:
            return line_no, f"ключ реестра чисел {key!r} объявлен дважды"
        seen.add(key)
    if not decl.keys:
        return decl.line, NUMBERS_EMPTY
    return None


class _Skeleton:
    def __init__(self, root, registry):
        self.root = root
        self.toml = root / "skeleton.toml"
        self.rep = Report()
        self.registry = registry          # пространство имён → множество ключей внешнего реестра (сборка)
        self.doc = {}
        self.blocks, self.order = {}, []  # id → таблица блока; порядок объявления
        self.steps = {}                   # id шага → [block.step]
        self.text_path = {}               # id блока → путь к text/*.md
        self.phase_of = {}                # id блока-содержимого → kind его фазы
        self.tools = {}                   # имя инструмента → id блока
        self.needs = set()
        self.allowed = []                 # float-значения allowed_constants
        self.numbers = set()              # реестр чисел каркаса: NUMBERS из solution/*.py и check/*.py
        self.check_names = {}             # имя машинной проверки → id шага
        self.used = {}                    # resolves-путь файла → id блока, который на него ссылается
        self.hours = None
        self.v3 = False                    # контракт /3 (ADR 0056); /2 — прежние правила
        self.v4 = False                    # контракт /4 (ADR 0058); /3 — заморожен
        self.tickets = None                # разобранный tickets.toml для /3

    # ---- общий ход
    def run(self):
        loaded = self._load()
        self._layout()
        if not loaded:
            return self.rep
        self._top()
        self._blocks()
        self._phases()
        self._context_blocks()
        self._texts()
        self._files()
        return self.rep

    def _load(self):
        if not self.toml.is_file():
            self.rep.error(self.toml, "в каталоге каркаса нет skeleton.toml")
            return False
        try:
            self.doc = tomllib.loads(self.toml.read_text(encoding="utf-8"))
        except (tomllib.TOMLDecodeError, UnicodeDecodeError) as exc:
            self.rep.error(self.toml, f"skeleton.toml не читается как TOML: {exc}")
            return False
        self.v3 = self.doc.get("schema") == S.SCHEMA_V3
        self.v4 = self.doc.get("schema") == S.SCHEMA_V4
        return True

    def _keys(self, table, allowed, required, where):
        """Неизвестные поля — ошибка (схема закрыта), отсутствие обязательных — ошибка."""
        unknown = sorted(k for k in table if k not in allowed)
        for key in unknown:
            self.rep.error(self.toml, f"{where}: неизвестное поле {key!r}; допустимы только {', '.join(sorted(allowed))}")
        missing = sorted(required - table.keys())
        if missing:
            self.rep.error(self.toml, f"{where}: нет обязательных полей: {', '.join(missing)}")

    # ---- структура каталога
    def _layout(self):
        if not self.root.is_dir():
            self.rep.error(self.root, "каталог каркаса не существует")
            return
        allowed = {"skeleton.toml", *S.MANAGED_DIRS}
        if self.v3 or self.v4:
            allowed |= {"tickets.toml", "assessment.md"}
        for p in sorted(self.root.iterdir()):
            if p.name not in allowed:
                self.rep.error(p, f"в каркасе посторонний файл {p.name!r}: допустимы skeleton.toml, "
                                  f"{', '.join(d + '/' for d in S.MANAGED_DIRS)}")
        for p in sorted(self.root.rglob("*.ipynb")):
            self.rep.error(p, "ноутбук в каркасе kit-а: собранные ноутбуки живут вне git (ENV-140)")

    # ---- верхний уровень
    def _top(self):
        d, rep, t = self.doc, self.rep, self.toml
        keys = S.TOP_KEYS_V4 if self.v4 else S.TOP_KEYS_V3 if self.v3 else S.TOP_KEYS
        self._keys(d, keys, keys, "skeleton.toml")
        expected = S.SCHEMA_V4 if self.v4 else S.SCHEMA_V3 if self.v3 else S.SCHEMA
        if d.get("schema") != expected:
            rep.error(t, f"schema = {d.get('schema')!r}: ожидается {expected!r}")
        if self.v4:
            mode = d.get("checks_mode", S.DEFAULT_CHECKS_MODE)
            if mode not in S.CHECKS_MODES:
                rep.error(t, f"checks_mode = {mode!r}: допустимы {', '.join(S.CHECKS_MODES)}")
            tools = d.get("tools")
            if not _str_list(tools, at_least=1, unique=True):
                rep.error(t, "tools — для /4 обязателен: непустой список уникальных имён инструментов kit/tools.py")
            else:
                # PF-00 §5.1 п.3: порядок определений — по действующему (последнему) определению имени (у
                # sample_size и format_number легаси- и типизированная версии; в преамбулу идёт типизированная).
                # PF-2-1: список tools каркаса p2-checkout идёт в порядке первых определений файла (P2-01 §4.0) —
                # допустимы оба порядка файла: первые определения и действующие (последние).
                names = S.tool_names()
                _tsrc = S.TOOLS_PATH.read_text(encoding="utf-8")
                _tseg = S.tool_segments(_tsrc)[1]
                effective = tuple(sorted(names, key=lambda n: _tsrc.find(_tseg[n])))
                for name in tools:
                    if name not in names:
                        rep.error(t, f"tools: {name!r} не определено в kit/tools.py (def/class верхнего уровня)")
                if (list(tools) != [n for n in names if n in tools]
                        and list(tools) != [n for n in effective if n in tools]):
                    rep.error(t, "tools: порядок обязан совпадать с порядком определений в kit/tools.py")
        sid = d.get("id")
        if not isinstance(sid, str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", sid):
            rep.error(t, "id — латиница нижнего регистра, цифры и дефисы")
        elif sid != self.root.name:
            rep.error(t, f"id = {sid!r} не совпадает с каталогом {self.root.name!r}: имя каталога — один источник правды")
        if not _is_int(d.get("version")) or d["version"] < 1:
            rep.error(t, "version — целое число ≥ 1")
        if not _text(d.get("title")):
            rep.error(t, "title — непустая строка")
        lectures = d.get("lectures")
        if not _str_list(lectures, at_least=1) or not all(re.fullmatch(S.LECTURE_RX, x) for x in lectures):
            rep.error(t, "lectures — «опирается на»: номера лекций двумя цифрами и практики как П<номер>")
        hours = d.get("hours")
        if not _is_num(hours) or hours not in S.HOURS:
            rep.error(t, f"hours — {' или '.join(str(h) for h in S.HOURS)}, сейчас {hours!r}")
        elif _is_num(hours):
            self.hours = hours
        needs = d.get("needs")
        if not _str_list(needs, at_least=1, unique=True) or not all(re.fullmatch(S.NAME_RX, x) for x in needs):
            rep.error(t, "needs — непустой список уникальных имён [a-z][a-z0-9_]* (словарь домена)")
        self.needs = {x for x in needs if isinstance(x, str)} if isinstance(needs, list) else set()
        consts = d.get("allowed_constants")
        if not isinstance(consts, list) or not all(isinstance(x, str) and S.NUMBER_LITERAL_RX.fullmatch(x) for x in consts):
            rep.error(t, "allowed_constants — список строк-чисел: цифры[.цифры][eстепень]")
        else:
            self.allowed = [float(x) for x in consts]
            if len(set(self.allowed)) != len(self.allowed):
                rep.error(t, "allowed_constants: значения повторяются")
        if "context_blocks" in d and not _str_list(d["context_blocks"], unique=True):
            rep.error(t, "context_blocks — список уникальных ссылок на блоки")
        extra = d.get("extra_rubrics")
        if extra is not None and not _str_list(extra, at_least=1, unique=True):
            rep.error(t, "extra_rubrics — непустой список уникальных ссылок на рубрики")
        requires = d.get("requires", [])
        if not isinstance(requires, list):
            rep.error(t, "requires — массив таблиц [[requires]]")
            requires = []
        seen = set()
        for i, r in enumerate(requires):
            if not isinstance(r, dict):
                rep.error(t, f"requires[{i}] — не таблица")
                continue
            where = f"requires[{i}]"
            self._keys(r, S.REQUIRES_KEYS, S.REQUIRES_KEYS, where)
            for field in ("id", "metric"):
                if not isinstance(r.get(field), str) or not re.fullmatch(S.NAME_RX, r[field]):
                    rep.error(t, f"{where}: {field} — имя [a-z][a-z0-9_]*")
            rid = r.get("id")
            if rid in seen:
                rep.error(t, f"{where}: повторяющийся id {rid!r}")
            seen.add(rid)
            lo, hi = r.get("lo"), r.get("hi")
            if not (_is_num(lo) and _is_num(hi)):
                rep.error(t, f"{where}: lo и hi — числа")
            elif lo > hi:
                rep.error(t, f"{where}: коридор пуст — lo > hi")
        if not isinstance(d.get("block"), list) or not d.get("block"):
            rep.error(t, "нет ни одного [[block]]")
        if self.v3 or self.v4:
            self._top_v3()

    def _top_v3(self):
        """Поля контракта /3: опорная лекция и порядок билета, файлы банка и правила оценивания."""
        d, rep, t = self.doc, self.rep, self.toml
        lecture = d.get("ticket_lecture")
        if not isinstance(lecture, str) or not re.fullmatch(r"\d{2}", lecture):
            rep.error(t, "ticket_lecture — две цифры, например \"01\"")
        elif isinstance(d.get("lectures"), list) and lecture not in d["lectures"]:
            rep.error(t, f"ticket_lecture {lecture!r} не входит в lectures («опирается на»)")
        if d.get("ticket_order") not in S.TICKET_ORDERS:
            rep.error(t, f"ticket_order = {d.get('ticket_order')!r}; допустимы {', '.join(S.TICKET_ORDERS)}")
        for key, name in (("tickets", "tickets.toml"), ("assessment", "assessment.md")):
            if d.get(key) != name:
                rep.error(t, f"{key} = {d.get(key)!r}: ожидается {name!r} в корне каркаса")

        tpath = self.root / "tickets.toml"
        if tpath.is_file():
            self.used[tpath.resolve()] = "tickets"
            self._tickets(tpath)
        else:
            rep.error(tpath, "файла нет: контракт /3 требует tickets.toml")

        apath = self.root / "assessment.md"
        if not apath.is_file():
            rep.error(apath, "файла нет: контракт /3 требует assessment.md")
        else:
            self.used[apath.resolve()] = "assessment"
            try:
                text = apath.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError) as exc:
                rep.error(apath, f"файл не читается — {exc}")
            else:
                if not text.strip():
                    rep.error(apath, "assessment.md пуст")
                for line_no, line in enumerate(text.split("\n"), 1):
                    self._legacy(line, apath, line_no)
                    self._placeholder(line, apath, line_no)
                bad = self._bad_number(text, org=True)
                if bad is not None:
                    tok, line_no = bad
                    rep.error(apath, f"число «{tok}» вне allowed_constants ∪ ORG_CONSTANTS "
                                     f"(организационный текст: только закрытый список)", line_no)

    def _bad_number(self, text, org=False):
        """Первое число текста вне allowed_constants (+ORG_CONSTANTS для организационных текстов)."""
        for tok, value, line_no in S.number_tokens(text):
            if value in self.allowed:
                continue
            if org and tok in S.ORG_CONSTANTS:
                continue
            return tok, line_no
        return None

    def _tickets(self, path):
        """`tickets.toml` формата practice-tickets/2 (P1-02 §2.6): 30 карточек, якоря 0/5/10, hints, без followup."""
        def bad(reason, line=None):
            self.rep.error(path, reason, line)

        def text_problem(value):
            if "|" in value:
                return "символ | ломает markdown-таблицу tickets.md; перепишите словами"
            if "\n" in value or "\r" in value:
                return "перевод строки недопустим в поле карточки"
            return None

        try:
            doc = tomllib.loads(path.read_text(encoding="utf-8"))
        except (tomllib.TOMLDecodeError, UnicodeDecodeError, OSError) as exc:
            bad(f"tickets.toml не читается как TOML: {exc}")
            return
        self.tickets = doc if isinstance(doc, dict) else None
        if not isinstance(doc, dict):
            bad("tickets.toml — не таблица")
            return
        top = {"schema", "lecture", "practice", "topics", "ticket"}
        unknown = sorted(set(doc) - top)
        missing = sorted(top - set(doc))
        if unknown:
            bad(f"tickets.toml: неизвестные поля {unknown}")
        if missing:
            bad(f"tickets.toml: нет обязательных полей {missing}")
        if doc.get("schema") != S.TICKETS_SCHEMA:
            bad(f"tickets.toml: schema = {doc.get('schema')!r}: ожидается {S.TICKETS_SCHEMA!r}")
        if doc.get("lecture") != self.doc.get("ticket_lecture"):
            bad(f"tickets.toml: lecture = {doc.get('lecture')!r} != ticket_lecture каркаса {self.doc.get('ticket_lecture')!r}")
        if doc.get("practice") != self.doc.get("id"):
            bad(f"tickets.toml: practice = {doc.get('practice')!r} != id каркаса {self.doc.get('id')!r}")
        topics = doc.get("topics")
        if not _str_list(topics, at_least=1, unique=True):
            bad("tickets.toml: topics — непустой список уникальных непустых тем")
            topics = []
        elif len(topics) != S.TICKET_TOPICS_COUNT:
            bad(f"tickets.toml: тем {len(topics)}, а нужно {S.TICKET_TOPICS_COUNT}")
        cards = doc.get("ticket")
        if not isinstance(cards, list):
            bad("tickets.toml: [[ticket]] — массив таблиц")
            return
        if len(cards) != S.TICKET_COUNT:
            bad(f"tickets.toml: записей {len(cards)}, а нужно ровно {S.TICKET_COUNT}")
        prefix = str(self.doc.get("id", "")).split("-")[0]
        seen = set()
        for i, card in enumerate(cards):
            where = f"tickets.toml ticket[{i}]"
            if not isinstance(card, dict):
                bad(f"{where}: не таблица")
                continue
            if "followup" in card:
                bad(f"{where}: поле followup удалено в practice-tickets/2 — подсказка хранится в hints")
            ck = {"id", "topic", "question", "hints", "criteria"}
            c_unknown = sorted(set(card) - ck)
            c_missing = sorted(ck - set(card))
            if c_unknown:
                bad(f"{where}: неизвестные поля {c_unknown}")
            if c_missing:
                bad(f"{where}: нет обязательных полей {c_missing}")
            cid = card.get("id")
            if not isinstance(cid, str) or not re.fullmatch(rf"{re.escape(prefix)}-\d\d", cid):
                bad(f"{where}: id = {cid!r} — ожидается {prefix}-NN (две цифры)")
            elif cid in seen:
                bad(f"{where}: id {cid!r} повторяется")
            else:
                seen.add(cid)
            if not _text(card.get("topic")) or card.get("topic") not in topics:
                bad(f"{where}: topic = {card.get('topic')!r} не входит в topics")
            if not _text(card.get("question")):
                bad(f"{where}: question — непустая строка")
            else:
                problem = text_problem(card["question"])
                if problem:
                    bad(f"{where}: question — {problem}")
                bad_num = self._bad_number(card["question"], org=True)
                if bad_num is not None:
                    bad(f"{where}: question — число «{bad_num[0]}» вне ORG_CONSTANTS")
            hints = card.get("hints")
            if not isinstance(hints, list) or not hints:
                bad(f"{where}: hints — непустой список подсказок (≥ 1)")
            else:
                for j, hint in enumerate(hints):
                    if not _text(hint):
                        bad(f"{where}: hints[{j}] — непустая строка")
                        continue
                    problem = text_problem(hint)
                    if problem:
                        bad(f"{where}: hints[{j}] — {problem}")
                    bad_num = self._bad_number(hint, org=True)
                    if bad_num is not None:
                        bad(f"{where}: hints[{j}] — число «{bad_num[0]}» вне ORG_CONSTANTS")
            crit = card.get("criteria")
            if not isinstance(crit, list):
                bad(f"{where}: [[ticket.criteria]] — массив таблиц (три якоря)")
                continue
            if len(crit) != len(S.TICKET_ANCHORS):
                bad(f"{where}: criteria — якорей {len(crit)}, а нужно ровно три {list(S.TICKET_ANCHORS)}")
            levels = []
            for j, anchor in enumerate(crit):
                if not isinstance(anchor, dict):
                    bad(f"{where}: criteria[{j}] — таблица якоря")
                    continue
                ak = {"level", "text"}
                a_unknown = sorted(set(anchor) - ak)
                a_missing = sorted(ak - set(anchor))
                if a_unknown:
                    bad(f"{where}: criteria[{j}] — неизвестные поля {a_unknown}")
                if a_missing:
                    bad(f"{where}: criteria[{j}] — нет полей {a_missing}")
                level = anchor.get("level")
                if not _is_int(level) or level not in S.TICKET_ANCHORS:
                    bad(f"{where}: criteria[{j}].level = {level!r} — допустимы только "
                        f"{', '.join(str(x) for x in S.TICKET_ANCHORS)}")
                elif level in levels:
                    bad(f"{where}: criteria[{j}].level = {level} повторяется")
                else:
                    levels.append(level)
                text = anchor.get("text")
                if not _text(text):
                    bad(f"{where}: criteria[{j}].text — непустая строка")
                else:
                    problem = text_problem(text)
                    if problem:
                        bad(f"{where}: criteria[{j}].text — {problem}")
                    bad_num = self._bad_number(text, org=True)
                    if bad_num is not None:
                        bad(f"{where}: criteria[{j}].text — число «{bad_num[0]}» вне ORG_CONSTANTS")
            if sorted(levels) != list(S.TICKET_ANCHORS):
                bad(f"{where}: criteria — уровни {sorted(levels)}, а нужны ровно "
                    f"{list(S.TICKET_ANCHORS)} без повторов")
        expected = {f"{prefix}-{i:02d}" for i in range(1, S.TICKET_COUNT + 1)}
        extra = sorted(seen - expected)
        lack = sorted(expected - seen)
        if extra or lack:
            bad(f"tickets.toml: id должны быть ровно {prefix}-01…{prefix}-{S.TICKET_COUNT:02d} без повторов"
                + (f"; лишние {extra}" if extra else "") + (f"; нет {lack}" if lack else ""))
        for topic in topics if isinstance(topics, list) else []:
            count = sum(1 for card in cards if isinstance(card, dict) and card.get("topic") == topic)
            if count < 1:
                bad(f"tickets.toml: тема «{topic}» — нет ни одного билета")
        for i, topic in enumerate(topics if isinstance(topics, list) else []):
            if _text(topic):
                bad_num = self._bad_number(topic, org=True)
                if bad_num is not None:
                    bad(f"tickets.toml topics[{i}]: число «{bad_num[0]}» вне ORG_CONSTANTS")

    # ---- файлы
    def _file(self, ref, where, sub, bid, required=True):
        """Ссылка на файл каталога `sub`: относительный путь вида `<sub>/<имя>.<ext>`, файл есть и не пуст."""
        ext = EXT_MD[sub]
        if not isinstance(ref, str) or not ref.strip():
            if required:
                self.rep.error(self.toml, f"{where}: нет ссылки на файл ({sub}/…)")
            return None
        p = Path(ref)
        if (p.is_absolute() or ".." in p.parts or "\\" in ref or len(p.parts) != 2
                or p.parts[0] != sub or p.suffix != ext):
            self.rep.error(self.toml, f"{where}: {ref!r} — ожидается путь вида {sub}/<имя>{ext} внутри каркаса")
            return None
        path = self.root / p
        if not path.is_file():
            self.rep.error(self.toml, f"{where}: файла нет — {ref}")
            return None
        try:
            empty = not path.read_text(encoding="utf-8").strip()
        except (UnicodeDecodeError, OSError):
            empty = True
        if empty:
            self.rep.error(path, f"{where}: файл пуст — {ref}")
        owner = self.used.get(path.resolve())
        if owner is not None:
            self.rep.error(self.toml, f"{where}: файл {ref} уже используется блоком {owner!r}; у каждого блока свой файл")
        else:
            self.used[path.resolve()] = bid
        return path

    def _bank(self, ref, where):
        if not isinstance(ref, str) or not re.fullmatch(r"[A-Za-z0-9_-]+\.md", ref):
            self.rep.error(self.toml, f"{where}: bank — имя файла банка без каталога, например 02-p2-power.md")
            return
        bank_dir = S.course_bank_dir()
        if bank_dir is not None and not (bank_dir / ref).is_file():
            self.rep.error(self.toml, f"{where}: файла {ref} нет в {bank_dir.name}/ Курса I")

    # ---- блоки
    def _blocks(self):
        current = None
        for i, b in enumerate(self.doc.get("block", []) if isinstance(self.doc.get("block"), list) else []):
            where = f"block[{i}]"
            if not isinstance(b, dict):
                self.rep.error(self.toml, f"{where}: блок — не таблица")
                continue
            phase_keys = S.PHASE_KEYS_V4 if self.v4 else S.PHASE_KEYS_V3 if self.v3 else S.PHASE_KEYS
            self._keys(b, phase_keys | S.CONTENT_KEYS, frozenset(), where)
            bid = b.get("id")
            if not isinstance(bid, str) or not re.fullmatch(S.ID_RX, bid):
                self.rep.error(self.toml, f"{where}: id — 1–16 символов [A-Za-z0-9_-]")
                continue
            where = f"block {bid!r}"
            if bid in self.blocks:
                self.rep.error(self.toml, f"{where}: повторяющийся id — id блоков уникальны")
                continue
            self.blocks[bid] = b
            self.order.append(bid)
            if not _text(b.get("title")):
                self.rep.error(self.toml, f"{where}: title — непустая строка")
            self.text_path[bid] = self._file(b.get("text"), where, "text", bid)
            has_kind, has_role = "kind" in b, "role" in b
            if has_kind == has_role:
                self.rep.error(self.toml, f"{where}: нужно ровно одно из kind (фаза) и role (блок-содержимое)")
                continue
            if has_role:
                self._content(b, bid, current)
            else:
                current = self._phase(b, bid)
        for ref in self.doc.get("extra_rubrics", []) if isinstance(self.doc.get("extra_rubrics"), list) else []:
            path = self._file(ref, "extra_rubrics", "rubrics", "extra_rubrics", required=False)
            if path is not None:
                self._rubric(path, "extra_rubrics")

    def _phase(self, b, bid):
        """Фаза practice (ENV-08 §B) или открыватель /3. Возвращает kind из закрытого множества или None."""
        where = f"block {bid!r}"
        if self.v4:
            self._keys(b, S.PHASE_KEYS_V4, frozenset(("id", "kind", "title", "text")), where)
            kind = b.get("kind")
            if kind not in S.KINDS_V4:
                self.rep.error(self.toml, f"{where}: kind = {kind!r}; допустимы {', '.join(S.KINDS_V4)}")
                return None
            if kind == "case":
                if isinstance(b.get("step"), dict):
                    self.steps[bid] = b["step"]
                    self._step(b["step"], bid, kind)
                else:
                    self.rep.error(self.toml, f"{where}: в case нет [block.step] — шаг несёт ровно один кейс")
            elif "step" in b:
                self.rep.error(self.toml, f"{where}: [block.step] есть только у case, не у {kind}")
            return kind
        if self.v3:
            self._keys(b, S.PHASE_KEYS_V3, frozenset(("id", "kind", "title", "text")), where)
            kind = b.get("kind")
            if kind not in S.KINDS_V3:
                self.rep.error(self.toml, f"{where}: kind = {kind!r}; допустимы {', '.join(S.KINDS_V3)}")
                return None
            if kind == "case":
                if isinstance(b.get("step"), dict):
                    self.steps[bid] = b["step"]
                    self._step(b["step"], bid, kind)
                else:
                    self.rep.error(self.toml, f"{where}: в case нет [block.step] — шаг несёт ровно один кейс")
            elif "step" in b:
                self.rep.error(self.toml, f"{where}: [block.step] есть только у case, не у {kind}")
            return kind
        self._keys(b, S.PHASE_KEYS, frozenset(("id", "kind", "minutes", "title", "text")), where)
        kind = b.get("kind")
        if kind not in S.KINDS:
            self.rep.error(self.toml, f"{where}: kind = {kind!r}; допустимы {', '.join(S.KINDS)}")
            return None
        if not _is_int(b.get("minutes")) or b["minutes"] < 1:
            self.rep.error(self.toml, f"{where}: minutes — целое число ≥ 1")
        if "bank" in b and kind != "warmup":
            self.rep.error(self.toml, f"{where}: поле bank допустимо только в warmup")
        if "bank" in b and kind == "warmup":
            self._bank(b["bank"], where)
        if "step" in b:
            if kind not in ROLES_STEP:
                self.rep.error(self.toml, f"{where}: крупный шаг живёт только в checkpoint или self, не в {kind}")
            elif isinstance(b["step"], dict):
                self.steps[bid] = b["step"]
                self._step(b["step"], bid, kind)
            else:
                self.rep.error(self.toml, f"{where}: [block.step] — таблица")
        elif kind == "checkpoint":
            self.rep.error(self.toml, f"{where}: в checkpoint нет [block.step] — точка несёт ровно один крупный шаг")
        return kind

    def _content(self, b, bid, current):
        where = f"block {bid!r}"
        self._keys(b, S.CONTENT_KEYS, frozenset(("id", "role", "title", "text")), where)
        role = b.get("role")
        allowed_roles = S.ROLES_V4 if self.v4 else S.ROLES_V3 if self.v3 else S.ROLES
        if role not in allowed_roles:
            self.rep.error(self.toml, f"{where}: role = {role!r}; допустимы {', '.join(allowed_roles)}")
            return
        if current is None:
            self.rep.error(self.toml, f"{where}: блок-содержимое идёт после открывателя своей фазы")
            return
        self.phase_of[bid] = current
        if role == "tool":
            tool = b.get("tool")
            if not isinstance(tool, str) or not re.fullmatch(S.NAME_RX, tool):
                self.rep.error(self.toml, f"{where}: role = tool требует tool — имя инструмента [a-z][a-z0-9_]*")
            elif tool in self.tools:
                self.rep.error(self.toml, f"{where}: инструмент {tool!r} уже выдан блоком {self.tools[tool]!r}")
            else:
                self.tools[tool] = bid
        elif "tool" in b:
            self.rep.error(self.toml, f"{where}: поле tool допустимо только при role = tool")
        if role == "exercise":
            if current not in ("self", "warmup"):
                self.rep.error(self.toml, f"{where}: упражнение «функция по формуле» допустимо только в self / warmup, "
                                          f"а блок лежит в фазе {current}")
            self._file(b.get("solution"), where, "solution", bid)
        elif "solution" in b:
            self.rep.error(self.toml, f"{where}: поле solution у блока-содержимого допустимо только при role = exercise")

    def _step(self, st, bid, kind):
        where = f"block {bid!r} · step"
        self._keys(st, S.STEP_KEYS, S.STEP_KEYS, where)
        if st.get("type") not in S.STEP_TYPES:
            self.rep.error(self.toml, f"{where}: type = {st.get('type')!r}; допустимы {', '.join(S.STEP_TYPES)}")
        for field in ("question", "compute", "visualize", "arrive", "artefact"):
            if not _text(st.get(field)):
                self.rep.error(self.toml, f"{where}: {field} — непустая строка (обязательное поле шага)")
        lists = (("inputs", 0), ("forbidden", 0), ("student_decides", 1), ("allowed_approaches", 2), ("machine_checks", 1))
        for field, at_least in lists:
            if not _str_list(st.get(field), at_least=at_least, unique=True):
                word = {0: "список", 1: "непустой список", 2: "список из двух и более"}[at_least]
                self.rep.error(self.toml, f"{where}: {field} — {word} уникальных непустых строк")
        for name in st.get("machine_checks", []) if isinstance(st.get("machine_checks"), list) else []:
            if not isinstance(name, str) or not re.fullmatch(S.NAME_RX, name):
                self.rep.error(self.toml, f"{where}: machine_checks: {name!r} — имя [a-z][a-z0-9_]*")
            elif name in self.check_names:
                self.rep.error(self.toml, f"{where}: машинная проверка {name!r} уже объявлена шагом {self.check_names[name]!r}")
            else:
                self.check_names[name] = bid
        rubric = self._file(st.get("rubric"), where, "rubrics", bid)
        if rubric is not None:
            self._rubric(rubric, where)
        solution = self._file(st.get("solution"), where, "solution", bid)
        if solution is not None:
            self._python(solution, where, "solution")
        check = self._file(st.get("check"), where, "check", bid)
        if check is not None:
            idents = self._python(check, where, "check")
            for name in st.get("machine_checks", []) if isinstance(st.get("machine_checks"), list) else []:
                if isinstance(name, str) and name not in idents:
                    self.rep.error(check, f"{where}: машинная проверка {name!r} не описана в check/{check.name}")
        if self.v4:
            # P1-07 §3: необязательный разбор шага text/<шаг>-notes.md (свёрнут в <details>); файл может
            # отсутствовать — тогда ячейки разбора в тетради нет.
            notes = self.root / "text" / f"{bid}-notes.md"
            if notes.is_file():
                self.used[notes.resolve()] = bid
        if kind in ("checkpoint", "case"):
            self._no_stub(st, bid, where, kind)

    def _no_stub(self, st, bid, where, kind):
        """ENV-129: в точке нет заготовки «реализуй функцию» — функция по формуле это tool или упражнение."""
        materials = [(self.toml, "\n".join(str(st.get(f) or "") for f in ("question", "compute", "visualize", "arrive")))]
        text_path = self.text_path.get(bid)
        if text_path is not None and text_path.is_file():
            try:
                materials.append((text_path, text_path.read_text(encoding="utf-8")))
            except (UnicodeDecodeError, OSError):
                pass
        for path, text in materials:
            found = S.STUB_PHRASE_RX.search(text)
            if found:
                self.rep.error(path, f"{where}: в {kind} заготовка «{found.group(0)}» — функция по формуле "
                                     f"выдаётся инструментом (role = tool) или упражнением в self / warmup")
            for _line, snippet in S.stub_functions(text):
                self.rep.error(path, f"{where}: в {kind} функция с пустым телом `{snippet}` — это заготовка, а не шаг")

    def _rubric(self, path, where):
        """Рубрика — таблица «критерий × три уровня», 4–6 критериев, четыре обязательных аспекта."""
        try:
            table = _rubric_table(path.read_text(encoding="utf-8"))
        except (UnicodeDecodeError, OSError):
            table = None
        if table is None:
            self.rep.error(path, f"{where}: в рубрике нет таблицы «| Критерий | Уровень | Уровень | Уровень |»")
            return
        header, rows = table
        if len(header) != S.RUBRIC_COLUMNS:
            self.rep.error(path, f"{where}: у рубрики {len(header)} столбец(а), а нужно {S.RUBRIC_COLUMNS}: критерий и три уровня")
        if not S.RUBRIC_MIN <= len(rows) <= S.RUBRIC_MAX:
            self.rep.error(path, f"{where}: в рубрике {len(rows)} критериев, а нужно от {S.RUBRIC_MIN} до {S.RUBRIC_MAX}")
        for i, row in enumerate(rows, 1):
            if len(row) != S.RUBRIC_COLUMNS:
                self.rep.error(path, f"{where}: строка {i} рубрики — {len(row)} ячейки, а нужно {S.RUBRIC_COLUMNS}")
            for j, cell in enumerate(row, 1):
                if not cell:
                    self.rep.error(path, f"{where}: пустая ячейка рубрики (критерий {i}, столбец {j})")
        firsts = [r[0].lower() for r in rows if r]
        for needle, label in S.RUBRIC_ASPECTS:
            if not any(needle in f for f in firsts):
                self.rep.error(path, f"{where}: в рубрике нет аспекта «{label}»")

    def _python(self, path, where, sub):
        """Эталон или проверка разбирается `ast`; `NUMBERS` читается общим со сборщиком разбором (`numbers_keys`)
        и идёт в реестр чисел; в эталоне шага (`sub == "solution"`) объявление обязательно. Возвращает имена идентификаторов."""
        try:
            source = path.read_text(encoding="utf-8")
            tree = ast.parse(source)
        except (SyntaxError, UnicodeDecodeError, OSError, ValueError) as exc:
            self.rep.error(path, f"{where}: файл не разбирается — {exc}")
            return set()
        try:
            decl = numbers_keys(tree)
        except NumbersError as exc:
            self.rep.error(path, f"{where}: {exc.reason}", exc.line)
        else:
            if decl is None:
                if sub == "solution":
                    self.rep.error(path, f"{where}: {NUMBERS_MISSING}")
            else:
                problem = numbers_problem(decl)
                if problem is not None:
                    self.rep.error(path, f"{where}: {problem[1]}", problem[0])
                    self.numbers.update(key for _line_no, key in decl.keys)
                else:
                    for line_no, key in decl.keys:
                        if key in self.numbers:
                            self.rep.error(path, f"{where}: ключ реестра чисел {key!r} объявлен дважды", line_no)
                        else:
                            self.numbers.add(key)
        if sub == "solution" and re.search(r"raise\s+NotImplementedError", source):
            self.rep.warn(path, f"{where}: эталон — контракт без реализации; на сборке это ошибка, а не молчаливый пропуск")
        return set(S.IDENT_RX.findall(source))

    # ---- фазы: порядок и минуты (ENV-08 §B, ENV-28)
    def _phases(self):
        if self.v4:
            self._phases_v4()
            return
        if self.v3:
            self._phases_v3()
            return
        phases = [(b["kind"], b.get("minutes"), bid) for bid in self.order
                  for b in (self.blocks[bid],) if b.get("kind") in S.KINDS]
        kinds = [k for k, _, _ in phases]
        lead = 0
        while lead < len(kinds) and kinds[lead] == "self":
            lead += 1
        trail = 0
        while trail < len(kinds) - lead and kinds[-1 - trail] == "self":
            trail += 1
        core = kinds[lead:len(kinds) - trail]
        expected = ["warmup", "intro"] + ["checkpoint"] * S.CHECKPOINT_COUNT + ["wrapup"]
        if core != expected:
            self.rep.error(self.toml, f"порядок фаз: [self]… → warmup → intro → checkpoint × {S.CHECKPOINT_COUNT} → wrapup → [self]…; "
                                      f"сейчас: {' → '.join(kinds) if kinds else 'фаз нет'}")
        in_class = [m for k, m, _ in phases if k != "self" and _is_int(m)]
        sub = S.CHECKPOINT_COUNT * S.SUB_MINUTES
        if sum(in_class) + sub != S.TOTAL_MINUTES:
            self.rep.error(self.toml, f"тайминг: минуты блоков в аудитории ({sum(in_class)}) + подфазы трёх точек ({sub}) = "
                                      f"{sum(in_class) + sub}, а нужно {S.TOTAL_MINUTES}")
        for kind, minutes, bid in phases:
            if not _is_int(minutes):
                continue
            where = f"block {bid!r}"
            if kind == "warmup" and minutes != S.WARMUP_MINUTES:
                self.rep.error(self.toml, f"{where}: у warmup ровно {S.WARMUP_MINUTES} минут, сейчас {minutes}")
            if kind == "intro" and minutes != S.INTRO_MINUTES:
                self.rep.error(self.toml, f"{where}: у intro ровно {S.INTRO_MINUTES} минут, сейчас {minutes}")
            if kind == "checkpoint" and not S.CHECKPOINT_MIN <= minutes <= S.CHECKPOINT_MAX:
                self.rep.error(self.toml, f"{where}: точка — {S.CHECKPOINT_MIN}–{S.CHECKPOINT_MAX} минут, сейчас {minutes}")
            if kind == "self" and not S.SELF_MIN_RANGE[0] <= minutes <= S.SELF_MIN_RANGE[1]:
                self.rep.warn(self.toml, f"{where}: бюджет self-шага — {'–'.join(str(x) for x in S.SELF_MIN_RANGE)} минут, сейчас {minutes}")
        self_minutes = sum(m for k, m, _ in phases if k == "self" and _is_int(m))
        if self.hours == 3.0 and self_minutes != S.TOTAL_MINUTES:
            self.rep.error(self.toml, f"hours = 3: первая пара — self-фазы суммарно на {S.TOTAL_MINUTES} минут, сейчас {self_minutes}")

    def _phases_v3(self):
        """Порядок /3 (ADR 0051 D1, ADR 0056): brief → ticket → case × N → submission, минут нет."""
        kinds = [(b["kind"], bid) for bid in self.order
                 for b in (self.blocks[bid],) if b.get("kind") in S.KINDS_V3]
        seq = [k for k, _ in kinds]
        if not seq:
            self.rep.error(self.toml, "в /3 нет ни одного открывателя: нужен brief → ticket → case × N → submission")
            return
        if seq.count("brief") != 1 or seq[0] != "brief":
            self.rep.error(self.toml, "порядок /3: ровно один brief и он первый")
        if seq.count("ticket") != 1:
            self.rep.error(self.toml, "порядок /3: ровно один ticket")
        if seq.count("submission") != 1 or seq[-1] != "submission":
            self.rep.error(self.toml, "порядок /3: ровно один submission и он последний")
        if seq.count("case") < 1:
            self.rep.error(self.toml, "порядок /3: нужен хотя бы один case")
        if "ticket" in seq and "brief" in seq:
            ti = seq.index("ticket")
            order = self.doc.get("ticket_order")
            if order == "ticket-first":
                if ti != 1:
                    self.rep.error(self.toml, "порядок /3 при ticket-first: ticket второй, сразу после brief")
            else:
                first_case = seq.index("case") if "case" in seq else len(seq)
                if not (seq.index("brief") < ti < first_case):
                    self.rep.error(self.toml, "порядок /3: ticket после brief и до первого case")
            if "case" in seq and ti > seq.index("case"):
                self.rep.error(self.toml, "порядок /3: case идёт после ticket")
            bad = [(k, bid) for k, bid in kinds if k not in ("brief", "ticket", "case", "submission")]
            for k, bid in bad:
                self.rep.error(self.toml, f"block {bid!r}: kind {k!r} вне /3")

    def _phases_v4(self):
        """Порядок /4 (ADR 0058): brief → data → task → criteria → [method|tool]* → case+."""
        seq = [b.get("kind") or b.get("role") for bid in self.order for b in (self.blocks[bid],)]
        first = list(S.STUDENT_KINDS_V4)
        if seq[:4] != first:
            self.rep.error(self.toml, "порядок /4: первые четыре блока — " + " → ".join(first) + "; сейчас: "
                                      + (" → ".join(seq[:4]) if seq[:4] else "блоков нет"))
        for kind in first:
            if seq.count(kind) != 1:
                self.rep.error(self.toml, f"порядок /4: ровно один {kind}, сейчас {seq.count(kind)}")
        rest = seq[4:]
        i = 0
        while i < len(rest) and rest[i] in S.ROLES_V4:
            i += 1
        tail = rest[i:]
        if not tail or any(k != "case" for k in tail):
            self.rep.error(self.toml, "порядок /4: после справочника и инструментов — только case (≥ 1); "
                                      f"сейчас: {' → '.join(rest) if rest else 'пусто'}")

    # ---- context_blocks: только то, что кейс вправе переписать
    def _context_blocks(self):
        refs = self.doc.get("context_blocks", [])
        for ref in refs if isinstance(refs, list) else []:
            if not isinstance(ref, str):
                continue
            bid, dot, part = ref.partition(".")
            b = self.blocks.get(bid)
            if b is None:
                self.rep.error(self.toml, f"context_blocks: {ref!r} — такого блока нет")
            elif not dot:
                whole = "brief" if (self.v3 or self.v4) else "intro"
                if b.get("kind") != whole:
                    via = f"{bid}.discussion" + (f" или {bid}.n<k>" if self.v4 else f" или {bid}.task")
                    self.rep.error(self.toml, f"context_blocks: {ref!r} — целиком кейс переписывает только блок {whole}; "
                                              f"шаг — как {via}; определения, формулы, условия "
                                              f"применимости и рубрики контекстом не бывают")
            elif part not in (S.CONTEXT_PARTS if self.v4 else S.CONTEXT_PARTS_LEGACY) \
                    and not (self.v4 and re.fullmatch(r"n[1-9]\d*", part)):
                if self.v4:
                    self.rep.error(self.toml, f"context_blocks: {ref!r} — часть шага называется discussion "
                                              f"(в /4 ещё n<k> — абзац перед частью k эталона, P1-07 §3)")
                else:
                    self.rep.error(self.toml, f"context_blocks: {ref!r} — часть шага называется task или discussion")
            elif bid not in self.steps:
                self.rep.error(self.toml, f"context_blocks: {ref!r} — у блока нет шага")

    # ---- тексты: плейсхолдеры, числа, старый контекст
    def _placeholder(self, text, path, line=None, where=None):
        for m in S.PLACEHOLDER_RX.finditer(text):
            inner = m.group(1).strip()
            ok = S.PLACEHOLDER_OK_RX.fullmatch(inner)
            label = f"{'строка ' + str(line) + ': ' if line else ''}{where + ': ' if where else ''}"
            if ok is None:
                self.rep.error(path, f"{label}неизвестный плейсхолдер {{{{{inner}}}}}: допустимы {{{{entities.*}}}}, "
                                     f"{{{{case.*}}}}, {{{{n.*}}}}, {{{{ref.*}}}} с именем [A-Za-z_][A-Za-z0-9_]*", line)
                continue
            ns, key = ok.groups()
            if ns in self.registry:
                if key not in self.registry[ns]:
                    self.rep.error(path, f"{label}плейсхолдер {{{{{ns}.{key}}}}} не разрешается из реестра", line)
            elif ns == "entities" and key not in self.needs:
                self.rep.error(path, f"{label}плейсхолдер {{{{{ns}.{key}}}}} не разрешается из реестра: имени нет в needs", line)
            elif ns == "n" and key not in self.numbers:
                self.rep.error(path, f"{label}плейсхолдер {{{{{ns}.{key}}}}} не разрешается из реестра: ключ не объявлен "
                                     f"в NUMBERS эталонов", line)
            elif ns == "ref":
                # P1-07 §4: ссылка на раздел лекции сайта — id объявлен в kit/refs.toml; заголовок и slug
                # проверяет сборка (build.render → refs.resolve: заголовок обязан быть в lecture.ipynb).
                try:
                    known_refs = R.load_refs()
                except Exception as exc:                       # noqa: BLE001 — причина уже в тексте
                    self.rep.error(path, f"{label}ссылка {{{{ref.{key}}}}} не проверяется: {exc}", line)
                    known_refs = {}
                if known_refs and key not in known_refs:
                    self.rep.error(path, f"{label}ссылка {{{{ref.{key}}}}} не объявлена в kit/refs.toml", line)
            # `case.*` без реестра кейса проверяется на сборке (R2): здесь — только синтаксис.

    def _legacy(self, text, path, line=None):
        for rx, source in S.LEGACY_CONTEXT:
            m = re.search(rx, text, re.I)
            if m:
                self.rep.error(path, f"контекст старой практики: «{m.group(0)}» — {source}; в каркасе метод, "
                                     f"а не кейс, имя приходит плейсхолдером", line)

    def _texts(self):
        for where, value in _walk_strings(self.doc):
            self._placeholder(value, self.toml, None, where)
            self._legacy(value, self.toml)
        org_files = {}
        if self.v3:
            for bid, path in self.text_path.items():
                kind = (self.blocks.get(bid) or {}).get("kind")
                if path is not None and kind in ("brief", "ticket", "submission"):
                    org_files[path.resolve()] = kind
            org_files[(self.root / "assessment.md").resolve()] = None
        elif self.v4:
            for bid, path in self.text_path.items():
                kind = (self.blocks.get(bid) or {}).get("kind")
                if path is not None and kind in S.STUDENT_KINDS_V4:
                    org_files[path.resolve()] = kind
            org_files[(self.root / "assessment.md").resolve()] = None
        for path in sorted(self.root.rglob("*.md")):
            try:
                text = path.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError) as exc:
                self.rep.error(path, f"файл не читается — {exc}")
                continue
            is_org = path.resolve() in org_files
            org_kind = org_files.get(path.resolve())
            if path.resolve() == (self.root / "assessment.md").resolve():
                continue          # assessment.md уже проверен в _top_v3
            for line_no, line in enumerate(text.split("\n"), 1):
                self._placeholder(line, path, line_no)
                if is_org:
                    self._org_placeholder(line, path, line_no, org_kind)
                    if self.v4:
                        self._v4_org_markers(line, path, line_no)
                self._legacy(line, path, line_no)
            for tok, value, line_no in S.number_tokens(_mask_ref_links(text)):
                if value in self.allowed:
                    continue
                if is_org and tok in S.ORG_CONSTANTS:
                    continue
                if not is_org:
                    self.rep.error(path, f"число «{tok}» вне allowed_constants: числа в текст каркаса приходят "
                                         f"только подстановкой {{{{n.*}}}}", line_no)
                else:
                    self.rep.error(path, f"число «{tok}» вне allowed_constants ∪ ORG_CONSTANTS "
                                         f"(организационный текст: только закрытый список)", line_no)

    def _org_placeholder(self, text, path, line, kind):
        """В текстах brief/ticket/submission нет {{n.*}}; {{case.brief}} — только в brief."""
        for m in S.PLACEHOLDER_RX.finditer(text):
            ok = S.PLACEHOLDER_OK_RX.fullmatch(m.group(1).strip())
            if not ok:
                continue
            ns, key = ok.group(1), ok.group(2)
            if ns == "n":
                self.rep.error(path, f"плейсхолдер {{{{{ns}.{key}}}}} запрещён в организационном тексте: "
                                     f"он не несёт данных кейса", line)
            elif ns == "case" and not (kind == "brief" and key == "brief"):
                self.rep.error(path, f"плейсхолдер {{{{{ns}.{key}}}}} разрешён только как {{{{case.brief}}}} "
                                     f"в brief", line)

    def _v4_org_markers(self, line, path, line_no):
        """Текст студента /4 не говорит о процессе сдачи и не несёт структуры шагов."""
        low = line.lower()
        for marker in S.PROCESS_MARKERS_V4:
            if marker in low:
                self.rep.error(path, f"процесс/структура шагов в тексте студента: маркер «{marker}»", line_no)
                break
        if re.search(S.STEP_STRUCTURE_RX_V4, line):
            self.rep.error(path, "процесс/структура шагов в тексте студента: идентификатор или заголовок шага",
                           line_no)

    def _files(self):
        for sub in S.MANAGED_DIRS:
            directory = self.root / sub
            if not directory.is_dir():
                continue
            for path in sorted(directory.rglob("*")):
                if path.is_file() and path.resolve() not in self.used:
                    self.rep.error(path, "файл не указан в skeleton.toml: у каждого файла каркаса ровно одна ссылка")


def validate(path, registry=None):
    """Проверить каркас. `registry` — `{'entities' | 'case' | 'n': множество ключей}` — внешние реестры сборки
    (домен, кейс, numbers.json); для указанного пространства имён плейсхолдеры разрешаются только из него."""
    root = Path(path)
    if root.is_file() or root.name == "skeleton.toml":
        root = root.parent
    return _Skeleton(root, dict(registry or {})).run()


def cli(argv=None):
    import argparse

    parser = argparse.ArgumentParser(prog="practice_kit validate", description="Проверить каркасы практики (practice-skeleton/2).")
    parser.add_argument("paths", nargs="*", help="каталог каркаса или skeleton.toml; без путей — с --all")
    parser.add_argument("--all", action="store_true", help="все каркасы practice-kit/skeletons/*/")
    parser.add_argument("--strict", action="store_true", help="предупреждения считать ошибками")
    parser.add_argument("--json", action="store_true", help="отчёт машиночитаемым JSON")
    args = parser.parse_args(argv)
    def _target(p):
        # id каркаса — краткая форма пути `practice-kit/skeletons/<id>` (брифы и спеки пишут `validate p1-clt-delta`).
        path = Path(p)
        if not path.exists() and not path.is_absolute() and len(path.parts) == 1:
            cand = S.SKELETON_DIR / p
            if cand.is_dir():
                return cand
        return path

    targets = sorted(S.skeleton_paths()) if args.all else [_target(p) for p in args.paths]
    if not targets:
        parser.error("укажите каркас или --all")
    reports = [(Path(t), validate(t)) for t in targets]
    n_errors = sum(len(r.errors) for _, r in reports)
    n_warnings = sum(len(r.warnings) for _, r in reports)
    if args.json:
        print(json.dumps([{"skeleton": name.as_posix(), "ok": r.ok,
                           "errors": [i._asdict() for i in r.errors],
                           "warnings": [i._asdict() for i in r.warnings]} for name, r in reports],
                         ensure_ascii=False, indent=2))
    else:
        for name, r in reports:
            status = "OK  " if r.ok and not (args.strict and r.warnings) else "FAIL"
            shown = name.parent if name.name == "skeleton.toml" else name
            try:
                shown = shown.resolve().relative_to(S.ROOT).as_posix()
            except ValueError:
                shown = shown.as_posix()
            print(f"{status} {shown}")
            for issue in r.errors:
                print(f"  ОШИБКА     {issue.path}: {issue.reason}")
            for issue in r.warnings:
                print(f"  ПРЕДУПРЕЖД. {issue.path}: {issue.reason}")
    print(f"итог: каркасов — {len(reports)}, ошибок — {n_errors}, предупреждений — {n_warnings}"
          f"{'; --strict: предупреждения считаются ошибками' if args.strict else ''}")
    failed = sum(1 for _, r in reports if r.errors or (args.strict and r.warnings))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(cli(sys.argv[1:]))
