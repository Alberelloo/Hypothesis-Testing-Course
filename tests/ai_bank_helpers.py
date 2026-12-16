"""Общие хелперы AI-трека для наборов банка разминок (specs/AI-01.md, «Инварианты для тестов»).

Модуль без побочных эффектов при импорте: не импортирует тесты (test_B12bank.py, test_Q04.py исполняют git на
уровне модуля), а держит копии их детекторов и читает рабочее дерево, а не git-ревизию. Параметризован именем
файла набора, чтобы AI-02/AI-03/AI-05 переиспользовали его без правки.

Копии:
- D3_PREFIX, NUM_RE, R1, RB, OLD_RE, FORBIDDEN_SUBSTR, SOURCE_OK, Q_HEAD, _questions, _parts, _correct,
  _number_violations — tests/test_B12bank.py;
- REF_RE и логика inv2_errors — tests/test_Q04.py (здесь — по рабочему дереву).
Новое: course_order(), parse_set(), AI_RE, misconceptions(), all_ids(), inv2_errors_worktree().
"""
import json
import re
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
C1 = "1. Дизайн и анализ экспериментов"
BANK_DIR = ROOT / C1 / "bank"
LETTERS = "ABCD"

# ---------------------------------------------------------------- копии из tests/test_B12bank.py
D3_PREFIX = "https://github.com/Alberelloo/Hypothesis-Testing-Course/tree/main/"  # ADR 0002 D3
R1 = re.compile(r"(?i)значимо\s+не\s+(ухудш\w*|хуже|вырос\w*)")
RB = re.compile(r"(?i)(безопасн\w*|не\s+ухудшил\w*|вреда\s+нет|никакого\s+вреда|всё\s+выполнено)")
OLD = r"(?:1\.0[1-8]|2\.0[1-9]|2\.1[01]|3\.0[12])"
OLD_RE = re.compile(r"(?<![\d.,])" + OLD + r"(?![\d%])")
FORBIDDEN_SUBSTR = ["0.001", "0.0005", "**Опирается на:**", "**Курс:**", "**Статус:**"]
NUM_RE = re.compile(r"\d+[.,]\d+|\d{2,}")
SOURCE_OK = ("stats-review", "CONSOLIDATED §", "ADR 0013", "ADR 0005", "занятие ")
Q_HEAD = re.compile(r"(?m)^## Вопрос (\d+)\. ")
D3_LINK = re.compile(r"\]\((" + re.escape(D3_PREFIX) + r"[^)\s]*)\)")
FOLDER_NUM_RE = re.compile(r"(\d\d|П\d)\. ")

# ---------------------------------------------------------------- копия из tests/test_Q04.py
REF_RE = re.compile(r'(занятие|семинар) (\d\d|П\d), «([^»]+)»(?: и «([^»]+)»)?')

# ---------------------------------------------------------------- новое (AI-01)
AI_RE = re.compile(r"(?i)агент|claude|cursor|copilot|chatgpt|gpt|нейросет|\bИИ\b|\bAI\b|LLM|языков\w* модел")
# допустимые формы поля «*Источник:*» для новых наборов AI-трека (спека AI-01, «Шапка и оформление»)
SOURCE_STRICT = re.compile(r"занятие (\d\d|П\d), «[^»]+»|stats-review §2|CONSOLIDATED §\d+")
ID_RE = re.compile(r"\*ID:\*\s*`([^`]+)`")
WRONG_RE = re.compile(r"(?m)^- \*\*([A-D]) — неверно\.\*\*(.*)$")
MISC_RE = re.compile(r"\*Заблуждение:\*(.*?)\*Источник:\*")


def _questions(text):
    """(k, блок) для каждого «## Вопрос k.»; блок — до следующего «## » или конца файла."""
    out = []
    for part in re.split(r"(?m)^(?=## )", text):
        m = Q_HEAD.match(part)
        if m:
            out.append((int(m.group(1)), part))
    return out


def _parts(block):
    """(условие, варианты, текст внутри <details>, число <details>) для блока вопроса."""
    i = block.find("\n- **A.**")
    cond = block[:i] if i >= 0 else block
    opts = re.findall(r"(?m)^- \*\*([A-D])\.\*\* ", block)
    m = re.search(r'<details markdown="1">(.*?)</details>', block, re.S)
    det = m.group(1) if m else ""
    return cond, opts, det, block.count('<details markdown="1">')


def _correct(det):
    """Строка «**Правильный ответ: X.**» из details (ровно одна) или None."""
    hits = re.findall(r"\*\*Правильный ответ:[^*]*\*\*", det)
    if len(hits) != 1:
        return None
    m = re.fullmatch(r"\*\*Правильный ответ: ([A-D])\.\*\*", hits[0])
    return m.group(1) if m else None


def _norm(x):
    return x.replace(",", ".")


def _number_violations(block):
    """Правило чисел ADR 0017 D4: числа вариантов и разбора, которых нет в условии того же вопроса."""
    i = block.find("\n- **A.**")
    cond = block[:i] if i >= 0 else block
    cond = re.sub(r"^## Вопрос \d+\. [^\n]*\n", "", cond)
    answer = block[i:] if i >= 0 else ""
    answer = re.sub(r"\*Источник:\*[^\n]*", " ", answer)
    answer = re.sub(r"\]\([^)]*\)", "]", answer)
    answer = re.sub(r"занят\w*\s+\d\d", " ", answer)
    answer = re.sub(r"П\d+", " ", answer)
    answer = re.sub(r"ADR \d{4}", " ", answer)
    answer = re.sub(r"§\s*\d+", " ", answer)
    cond_nums = {_norm(x) for x in NUM_RE.findall(cond)}
    return sorted({_norm(x) for x in NUM_RE.findall(answer)} - cond_nums)


def _folder_num(path):
    parts = path.split("/")
    m = FOLDER_NUM_RE.match(parts[1] + " ") if len(parts) > 1 else None
    return m.group(1) if m else None


def d3_folder(url):
    """Относительный путь папки по D3-URL."""
    return unquote(url[len(D3_PREFIX):]).rstrip("/")


# ---------------------------------------------------------------- порядок курса
_RECOMMENDED_RE = re.compile(r"^Рекомендуемый порядок:\s*(.+?)\s*$", re.M)


def course_order(root=ROOT):
    """Порядок занятий курса из README курса: строка «Рекомендуемый порядок: 01 → 02 → П1 → …»
    (ENV-56a, карта по темам); на старых ревизиях — блоки «### M1…M7» со строками «→»."""
    text = (Path(root) / C1 / "README.md").read_text(encoding="utf-8")
    m = _RECOMMENDED_RE.search(text)
    if m:
        return [x.strip() for x in m.group(1).split("→") if x.strip()]
    order, in_block = [], False
    for ln in text.splitlines():
        if ln.startswith("### "):
            in_block = bool(re.match(r"### M\d\b", ln))
            continue
        if ln.startswith("## "):
            in_block = False
        if in_block and "→" in ln:
            order += [x.strip() for x in ln.split("→") if x.strip()]
    return order


# ---------------------------------------------------------------- разбор набора
def set_path(name, root=ROOT):
    return Path(root) / C1 / "bank" / name


def parse_set(path):
    """Разбор набора банка в dict: шапка, вопросы, варианты, правильные/неверные, ID, «Где разобрано»."""
    path = Path(path)
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    sem_line = next((ln for ln in lines if ln.startswith("> **Семинар:**")), "")
    m = re.search(r"\*\*Занятия:\*\*\s*([^·]+)", sem_line)
    header_lessons = {x.strip() for x in m.group(1).split(",")} if m else set()
    h1 = lines[0] if lines else ""
    msem = re.match(r"^# Разминка к (П[1-7]): ", h1)
    questions = []
    for k, block in _questions(text):
        cond, opt_letters, det, n_det = _parts(block)
        opts = dict(re.findall(r"(?m)^- \*\*([A-D])\.\*\* (.*)$", block))
        wrong = {}
        for letter, rest in WRONG_RE.findall(det):
            mm = MISC_RE.search(rest)
            src = rest.split("*Источник:*", 1)[1] if "*Источник:*" in rest else ""
            src = ID_RE.sub("", src).strip().rstrip(".").strip()
            mid = ID_RE.search(rest)
            wrong[letter] = {"rest": rest, "misconception": mm.group(1).strip() if mm else None,
                             "source": src, "id": mid.group(1) if mid else None}
        i = det.find("**Где разобрано:**")
        where_urls = D3_LINK.findall(det[i:]) if i >= 0 else []
        questions.append({
            "k": k, "block": block, "cond": cond, "opt_letters": opt_letters, "opts": opts,
            "details": det, "n_details": n_det, "correct": _correct(det), "wrong": wrong,
            "where_urls": where_urls,
            "where_lessons": {_folder_num(d3_folder(u)) for u in where_urls},
        })
    return {"name": path.name, "path": path, "text": text, "h1": h1,
            "seminar": msem.group(1) if msem else None, "sem_line": sem_line,
            "header_lessons": header_lessons, "questions": questions}


def bank_sets(root=ROOT):
    """Имена наборов банка в рабочем дереве (без index.md)."""
    return sorted(p.name for p in (Path(root) / C1 / "bank").glob("*.md") if p.name != "index.md")


def misconceptions(text):
    """Тексты «*Заблуждение:*» (до «*Источник:*») в файле банка."""
    return [m.group(1).strip() for m in MISC_RE.finditer(text)]


def all_ids(root=ROOT):
    """(набор, ID) по всем «*ID:* `…`» банка."""
    out = []
    for n in bank_sets(root):
        out += [(n, i) for i in ID_RE.findall(set_path(n, root).read_text(encoding="utf-8"))]
    return out


# ---------------------------------------------------------------- ссылки «занятие NN, «Раздел»» (как inv2_errors в test_Q04)
def _nb_files_for_key(key, root=ROOT):
    base = Path(root) / C1
    out = []
    for d in sorted(base.iterdir()):
        if d.is_dir() and d.name.startswith(f"{key}. "):
            out += [d / f for f in ("lecture.ipynb", "practice.ipynb") if (d / f).is_file()]
    return out


def _md_heading_lines(nb_path):
    nb = json.loads(Path(nb_path).read_text(encoding="utf-8"))
    out = []
    for c in nb["cells"]:
        if c.get("cell_type") != "markdown":
            continue
        src = c.get("source", "")
        src = "".join(src) if isinstance(src, list) else (src or "")
        for ln in src.splitlines():
            s = ln.lstrip()
            if s.startswith("#") or s.startswith("**"):
                out.append(s)
    return out


def section_refs(text):
    """(kind, key, name) по ссылкам «занятие|семинар NN/ПN, «Раздел»» (и второй «и «…»»)."""
    rows = []
    for m in REF_RE.finditer(text):
        names = [m.group(3)] + ([m.group(4)] if m.group(4) else [])
        rows += [(m.group(1), m.group(2), n) for n in names]
    return rows


def inv2_errors_worktree(text, root=ROOT):
    """Ссылки на разделы, для которых в ноутбуках папки нет строки-заголовка с этим именем."""
    cache, errs = {}, []
    for kind, key, name in section_refs(text):
        if key not in cache:
            nbs = _nb_files_for_key(key, root)
            cache[key] = (nbs, [h for nb in nbs for h in _md_heading_lines(nb)])
        nbs, heads = cache[key]
        if not nbs:
            errs.append(f"{kind} {key}: нет папки/ноутбука")
        elif not any(name in h for h in heads):
            errs.append(f"{kind} {key}, «{name}»: нет строки-заголовка с этим именем")
    return errs
