"""Сверка числа из текста с выводами названных code-ячеек по значению (Q11, tests/README.md).

Число x с d знаками после запятой утверждает: истинное значение лежит в [x - 0.5*10^-d, x + 0.5*10^-d].
`confirm` принимает токен, если для какого-то числа v из вывода и какой-то производной f
|f(v) - x| <= 0.5*10^-d (граница включена). Арифметика на `Decimal`, без `float`.
Ячейки-источники называет вызывающий: общий пул «всех выводов ноутбука» не поддерживается намеренно.

Источник подтверждения — только результат ячейки (ENV-80), т.е. текст, который напечатал код читателя
или который ядро вернуло как значение:
  * `stream` канала `stdout` — печать кода (`print`); канал не назван — считается `stdout`;
  * `execute_result` и `display_data` без widget-view — значение (`text/plain`).
Не результат и не подтверждает:
  * `stream` канала `stderr` — вид `log`: сообщения библиотек, предупреждения, прогресс-бары. Их курс
    не вычисляет, часть меняется от прогона к прогону («took 23 seconds», «5.88s/it»);
  * вывод с `application/vnd.jupyter.widget-view+json` — вид `widget`: его `text/plain` — repr виджета
    (значения по умолчанию и границы слайдеров), а не значение ячейки.
Токен, который законно подтверждается только логом или repr виджета, записывается в `NONRESULT_EXCEPTIONS`
с пояснением; `confirm` применяет запись, только если вызов назвал занятие (`lesson`).

Примеры (A выводит "share 0.5", C — "24.513", D — "75.487", F — "+0.297"):
    confirm("25%", [A], ("id", "pct", "complement100")) -> False
    confirm("24.5%", [C], ("id",))                      -> True
    confirm("24.5%", [D], ("complement100",))           -> True
    confirm("24.5%", [D], ("id", "pct"))                -> False
    confirm("0.29", [F])                                -> False   # подстрока «0.29» в «0.297» не подтверждение

Разделители тысяч: `1,237` всегда читается как 1237 (в тексте и в выводе); десятичная запятая с ровно
тремя знаками («1,237» как 1.237) не поддерживается. Ограничения: `error`, `text/html` и картинки не читаются;
тире «–» в диапазоне не знак (регулярка читает «54» из «37–54» как положительное). Числа из repr фигур
(`Figure size 640x480`) и напечатанные библиотекой в `stdout` от печати кода не отличаются и читаются.
"""
import re
from decimal import Decimal

_GROUPED = r"\d{1,3}(?:,\d{3})+(?:\.\d+)?"
NUM_RE = re.compile(r"(?<![\w.])[-+−]?(?:" + _GROUPED + r"|\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)(?![\w])")
_TOKEN_RE = re.compile(r"[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?")
_GROUPED_TOKEN_RE = re.compile(r"[-+−]?" + _GROUPED)

DERIVATIONS = {
    "id": lambda v: v,
    "pct": lambda v: 100 * v,
    "complement100": lambda v: 100 - v,
    "complement1_pct": lambda v: 100 * (1 - v),
    "neg": lambda v: -v,
    "abs": lambda v: abs(v),
}

RESULT = "result"  # значение ячейки: stream/stdout, execute_result, display_data без widget-view
LOG = "log"        # stream/stderr: лог библиотеки, предупреждение, прогресс-бар
WIDGET = "widget"  # вывод с widget-view: text/plain — repr виджета
NONRESULT_KINDS = (LOG, WIDGET)
WIDGET_VIEW_MIME = "application/vnd.jupyter.widget-view+json"

# Явные исключения из правила источника (ENV-80): {(занятие, id ячейки, токен): пояснение}.
# Токен названной ячейки подтверждается и не-результатом (log/widget); пояснение — не короче 30 символов.
# Проверка списка (занятие, ячейка, пояснение, запись не устарела) — tests/test_ENV17.py.
# Сейчас пусто: в корпусе нет токена, который законно подтверждается только логом или repr виджета.
NONRESULT_EXCEPTIONS = {}


def _j(x):
    return "".join(x) if isinstance(x, list) else (x or "")


def output_kind(output):
    """Вид вывода: RESULT, LOG, WIDGET или None (не текстовый источник: `error`, прочие типы)."""
    t = output.get("output_type")
    if t == "stream":
        return LOG if output.get("name") == "stderr" else RESULT
    if t in ("execute_result", "display_data"):
        return WIDGET if WIDGET_VIEW_MIME in (output.get("data") or {}) else RESULT
    return None


def _output_text(cell, kinds=(RESULT,)):
    """Текст выводов ячейки видов `kinds`; по умолчанию — только результаты (ENV-80)."""
    parts = []
    for o in cell.get("outputs", []) or []:
        if output_kind(o) not in kinds:
            continue
        if o.get("output_type") == "stream":
            parts.append(_j(o.get("text", "")))
        else:
            parts.append(_j((o.get("data") or {}).get("text/plain", "")))
    return "\n".join(parts)


def output_numbers(cell, kinds=(RESULT,)):
    """Числа из выводов ячейки видов `kinds` (по умолчанию — только результаты), как `Decimal` (U+2212 -> '-').
    Число с разделителем тысяч `1,237` / `19,785.5` читается целиком (запятые удаляются)."""
    return [Decimal(m.group(0).replace("−", "-").replace(",", "")) for m in NUM_RE.finditer(_output_text(cell, kinds))]


def _cell_id(cell):
    return cell.get("id") or (cell.get("metadata") or {}).get("id")


def parse_token(tok):
    """Значение токена и число знаков после запятой. ValueError, если это не число."""
    s = tok.strip()
    for suffix in ("п.п.", "%"):
        if s.endswith(suffix):
            s = s[: -len(suffix)].strip()
    s = s.replace("−", "-")
    # «1,237» всегда тысячи; десятичная запятая ровно с тремя знаками не поддерживается
    s = s.replace(",", "") if _GROUPED_TOKEN_RE.fullmatch(s) else s.replace(",", ".")
    if not _TOKEN_RE.fullmatch(s):
        raise ValueError(f"не число: {tok!r}")
    d = Decimal(s)
    return d, max(0, -d.as_tuple().exponent)


def _check_cells(cells):
    if not cells:
        raise ValueError("cells пуст: назовите ячейки-источники")
    for c in cells:
        if c.get("cell_type") != "code":
            raise ValueError("источник должен быть code-ячейкой")


def _funcs(derivations):
    out = []
    for name in derivations:
        if name not in DERIVATIONS:
            raise ValueError(f"неизвестная производная: {name!r}")
        out.append(DERIVATIONS[name])
    return out


def is_exception(lesson, cell, token):
    """True, если (lesson, id ячейки, token) — запись `NONRESULT_EXCEPTIONS`."""
    return (lesson, _cell_id(cell), token) in NONRESULT_EXCEPTIONS


def confirm(token, cells, derivations=("id",), lesson=None):
    """True, если токен подтверждён результатом из вывода названных ячеек (допуск по последнему знаку).

    `lesson` — номер занятия; для записи `NONRESULT_EXCEPTIONS` с этим занятием, id ячейки и токеном
    источником становится и не-результат (log/widget) этой ячейки. Без `lesson` читаются только результаты."""
    _check_cells(cells)
    funcs = _funcs(derivations)
    x, d = parse_token(token)
    tol = Decimal(5) / (Decimal(10) ** (d + 1))
    for c in cells:
        kinds = (RESULT,) + NONRESULT_KINDS if is_exception(lesson, c, token) else (RESULT,)
        for v in output_numbers(c, kinds):
            if any(abs(f(v) - x) <= tol for f in funcs):
                return True
    return False


def unconfirmed(tokens, cells, derivations=("id",), lesson=None):
    """Отсортированные токены без повторов, для которых `confirm` = False."""
    return sorted({t for t in tokens if not confirm(t, cells, derivations, lesson)})
