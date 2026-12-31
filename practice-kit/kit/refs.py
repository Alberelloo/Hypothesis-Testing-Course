"""Резолвер ссылок teacher-ноутбука П1 на разделы лекции сайта (P1-07 §4, инвариант I2).

`{{ref.<id>}}` → `https://alberelloo.github.io/Design_and_Analysis_of_Experiments-AITH-2027/course-1/l<lecture>/#<slug>`,
где `<id> → {lecture, heading}` объявлено в `kit/refs.toml`. Заголовок обязан быть ATX-заголовком в
`lecture.ipynb` лекции `<lecture>`: иначе `BuildError` — ссылка вела бы в никуда.

`slug()` — та же функция, что `pymdownx.slugs.slugify(case='lower', unicode=True)` (`site/build_site.py`:
`toc.slugify` в mkdocs.yml): нормализация NFC, обрезка, нижний регистр, удаление не-слов/дефисов/пробелов,
пробел → `-`. Никакого «схлопывания» и обрезки дефисов pymdownx не делает: `MDE & sample size calculation`
→ `mde--sample-size-calculation`. Тест сверяет с реальным pymdownx, если он доступен.
"""
import json
import re
import tomllib
import unicodedata
from functools import lru_cache
from pathlib import Path

from . import schema as S

ROOT = Path(__file__).resolve().parents[2]
REFS_PATH = Path(__file__).resolve().with_name("refs.toml")
COURSE_DIR = ROOT / "1. Дизайн и анализ экспериментов"
SITE = "https://alberelloo.github.io/Design_and_Analysis_of_Experiments-AITH-2027"
COURSE = "course-1"

# Тот же порядок и те же классы, что в pymdownx.slugs (MIT): RE_TAGS → normalize → strip → lower →
# RE_INVALID → replace(' ', sep). Нормализация — NFC: так у pymdownx по умолчанию (`normalize='NFC'`).
_RE_TAGS = re.compile(r"</?[^>]*>", re.UNICODE)
_RE_INVALID = re.compile(r"[^\w\- ]", re.UNICODE)
_HEADING_RX = re.compile(r"^ {0,3}#{1,6}[ \t]+(.+?)[ \t]*$")


def slug(text):
    """Slug заголовка — эквивалент `pymdownx.slugs.slugify(case='lower')(text, '-')`."""
    value = _RE_TAGS.sub("", unicodedata.normalize("NFC", str(text))).strip().lower()
    return _RE_INVALID.sub("", value).replace(" ", "-")


def load_refs(path=None):
    """`{id: {lecture, heading}}` из `kit/refs.toml` (закрытая таблица: только refs.<id>.{lecture, heading})."""
    path = Path(path) if path is not None else REFS_PATH
    try:
        doc = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError, UnicodeDecodeError) as exc:
        raise S.build_error()(f"{path}: refs.toml не читается: {exc}")
    refs = doc.get("refs")
    if not isinstance(refs, dict) or not refs:
        raise S.build_error()(f"{path}: нет таблицы [refs]")
    out = {}
    for ref_id, item in refs.items():
        if not isinstance(item, dict) or set(item) != {"lecture", "heading"}:
            raise S.build_error()(f"{path}: refs.{ref_id} — нужны ровно lecture и heading")
        lecture, heading = item.get("lecture"), item.get("heading")
        if not isinstance(lecture, str) or not re.fullmatch(r"\d{2}", lecture):
            raise S.build_error()(f"{path}: refs.{ref_id}.lecture = {lecture!r}: нужны две цифры, например \"02\"")
        if not isinstance(heading, str) or not heading.strip():
            raise S.build_error()(f"{path}: refs.{ref_id}.heading — непустая строка")
        out[str(ref_id)] = {"lecture": lecture, "heading": heading.strip()}
    return out


def lecture_path(lecture):
    """Путь к `lecture.ipynb` лекции `lecture` (две цифры) в папке Курса I."""
    matches = sorted(COURSE_DIR.glob(f"{int(lecture):02d}. */lecture.ipynb"))
    if not matches:
        raise S.build_error()(f"ссылка: лекция {lecture!r} не найдена в {COURSE_DIR.name}/")
    return matches[0]


@lru_cache(maxsize=None)
def _headings(lecture):
    """Множество текстов ATX-заголовков лекции (по markdown-ячейкам `lecture.ipynb`)."""
    path = lecture_path(lecture)
    try:
        nb = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise S.build_error()(f"ссылка: {path.name} лекции {lecture} не читается: {exc}")
    found = set()
    for cell in nb.get("cells", []):
        if cell.get("cell_type") != "markdown":
            continue
        source = cell.get("source", "")
        text = "".join(source) if isinstance(source, list) else str(source)
        for line in text.split("\n"):
            m = _HEADING_RX.match(line)
            if m:
                found.add(m.group(1).rstrip("#").strip())
    return frozenset(found)


def check_heading(lecture, heading, where=""):
    """`BuildError`, если ATX-заголовка `heading` нет в `lecture.ipynb` лекции `lecture`."""
    if heading not in _headings(lecture):
        raise S.build_error()(
            f"{where + ': ' if where else ''}заголовка «{heading}» нет в lecture.ipynb лекции {lecture}: "
            f"ссылка {{ref.*}} вела бы в никуда")
    return heading


def url(lecture, heading, where=""):
    """URL раздела: `<SITE>/course-1/l<lecture>/#<slug>`, заголовок проверяется по ноутбуку лекции."""
    check_heading(lecture, heading, where)
    return f"{SITE}/{COURSE}/l{lecture}/#{slug(heading)}"


def resolve(ref_id, refs=None, where=""):
    """URL по id ссылки; неизвестный id или отсутствующий заголовок → `BuildError`."""
    table = load_refs() if refs is None else refs
    if ref_id not in table:
        raise S.build_error()(
            f"{where + ': ' if where else ''}ссылка {{{{ref.{ref_id}}}}} не объявлена в kit/refs.toml")
    item = table[ref_id]
    return url(item["lecture"], item["heading"], where)


def candidate_urls(refs=None):
    """Множество URL всех объявленных ссылок (без проверки заголовка) — для маскировки в детекторах текста."""
    table = load_refs() if refs is None else refs
    return frozenset(
        f"{SITE}/{COURSE}/l{item['lecture']}/#{slug(item['heading'])}" for item in table.values())
