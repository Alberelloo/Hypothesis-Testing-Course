"""Резолвер ссылок teacher-ноутбуков практик /4 на разделы лекций (P1-07 §4, PF-00 §5.2; инвариант I2).

`{{ref.<id>}}` → относительный путь из teacher-тетради экспорта Teacher-репозитория
(`teacher/practices/p1/teacher/practice.ipynb`, `site/build_versions.py:206`):

    ../../../lectures/<папка лекции NN>/lecture.ipynb#<заголовок>

— якорь JupyterLab: hash + текст заголовка, пробелы → `-` (пунктуация без изменений). Имя папки лекции
берётся из каталога курса (`1. Дизайн и анализ экспериментов/<NN>. …`), пробелы в нём кодируются `%20`,
кириллица остаётся как есть. `<id> → {lecture, heading}` объявлено в `kit/refs.toml`.

Заголовок обязан быть ATX-заголовком в `lecture.ipynb` лекции `<lecture>` **и единственным** среди её
ATX-заголовков: иначе `BuildError` — якорь неоднозначен или ведёт в никуда. На GitHub-рендере якоря у
заголовков `.ipynb` нет: ссылка открывает ноутбук, раздел ищется Ctrl+F по тексту ссылки (= заголовку).

`slug()` — эквивалент `pymdownx.slugs.slugify(case='lower')` (`site/build_site.py`: `toc.slugify` в
mkdocs.yml): оставлен только для сайта и теста `test_site_slugify_unicode_true`; в ссылках не участвует.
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

# Из `teacher/practices/p1/teacher/practice.ipynb` экспорта Teacher-репозитория (`site/build_versions.py:206`)
# три уровня вверх — корень teacher/, где лежат `lectures/<папка лекции NN>/lecture.ipynb`.
TEACHER_NB_DEPTH = "../../../"
LECTURES_DIR = "lectures"
LECTURE_FILE = "lecture.ipynb"

# Тот же порядок и те же классы, что в pymdownx.slugs (MIT): RE_TAGS → normalize → strip → lower →
# RE_INVALID → replace(' ', sep). Нормализация — NFC: так у pymdownx по умолчанию (`normalize='NFC'`).
_RE_TAGS = re.compile(r"</?[^>]*>", re.UNICODE)
_RE_INVALID = re.compile(r"[^\w\- ]", re.UNICODE)
_HEADING_RX = re.compile(r"^ {0,3}#{1,6}[ \t]+(.+?)[ \t]*$")


def slug(text):
    """Slug заголовка — эквивалент `pymdownx.slugs.slugify(case='lower')(text, '-')` (для сайта, не ссылок)."""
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
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", str(ref_id)):
            raise S.build_error()(f"{path}: refs.{ref_id} — id из латиницы нижнего регистра, цифр и дефисов")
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


def lecture_dirname(lecture):
    """Имя папки лекции в каталоге курса (= имя папки `lectures/<…>` экспорта Teacher-репо)."""
    return lecture_path(lecture).parent.name


def lecture_folder_href(lecture):
    """Имя папки лекции для href: пробелы → `%20`, кириллица и пунктуация — как есть."""
    return lecture_dirname(lecture).replace(" ", "%20")


def heading_fragment(heading):
    """Фрагмент якоря JupyterLab: текст заголовка, пробелы → `-`; пунктуация без изменений."""
    return str(heading).replace(" ", "-")


@lru_cache(maxsize=None)
def _headings(lecture):
    """Все тексты ATX-заголовков лекции (кортеж, дубли сохраняются) — по markdown-ячейкам `lecture.ipynb`."""
    path = lecture_path(lecture)
    try:
        nb = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise S.build_error()(f"ссылка: {path.name} лекции {lecture} не читается: {exc}")
    found = []
    for cell in nb.get("cells", []):
        if cell.get("cell_type") != "markdown":
            continue
        source = cell.get("source", "")
        text = "".join(source) if isinstance(source, list) else str(source)
        for line in text.split("\n"):
            m = _HEADING_RX.match(line)
            if m:
                found.append(m.group(1).rstrip("#").strip())
    return tuple(found)


def check_heading(lecture, heading, where=""):
    """`BuildError`, если ATX-заголовка `heading` нет в `lecture.ipynb` лекции `lecture` или он не единствен."""
    count = _headings(lecture).count(heading)
    label = where + ": " if where else ""
    if count == 0:
        raise S.build_error()(
            f"{label}заголовка «{heading}» нет в lecture.ipynb лекции {lecture}: "
            f"ссылка {{ref.*}} вела бы в никуда")
    if count > 1:
        raise S.build_error()(
            f"{label}заголовок «{heading}» встречается в lecture.ipynb лекции {lecture} {count} раз(а): "
            f"якорь неоднозначен — ссылка {{ref.*}} должна вести к единственному заголовку")
    return heading


def url(lecture, heading, where=""):
    """Относительный href раздела лекции: `../../../lectures/<папка>/lecture.ipynb#<фрагмент>`.

    Заголовок проверяется по ноутбуку лекции (есть и единствен). Глубина `TEACHER_NB_DEPTH` — раскладка
    Teacher-репозитория: `<out>/teacher/practices/p1/teacher/practice.ipynb`.
    """
    check_heading(lecture, heading, where)
    return (f"{TEACHER_NB_DEPTH}{LECTURES_DIR}/{lecture_folder_href(lecture)}/"
            f"{LECTURE_FILE}#{heading_fragment(heading)}")


def resolve(ref_id, refs=None, where=""):
    """Относительный href по id ссылки; неизвестный id или негодный заголовок → `BuildError`."""
    table = load_refs() if refs is None else refs
    if ref_id not in table:
        raise S.build_error()(
            f"{where + ': ' if where else ''}ссылка {{{{ref.{ref_id}}}}} не объявлена в kit/refs.toml")
    item = table[ref_id]
    return url(item["lecture"], item["heading"], where)
