"""Сверка числа из текста с выводами названных code-ячеек по значению (Q11, tests/README.md).

Число x с d знаками после запятой утверждает: истинное значение лежит в [x - 0.5*10^-d, x + 0.5*10^-d].
`confirm` принимает токен, если для какого-то числа v из вывода и какой-то производной f
|f(v) - x| <= 0.5*10^-d (граница включена). Арифметика на `Decimal`, без `float`.
Ячейки-источники называет вызывающий: общий пул «всех выводов ноутбука» не поддерживается намеренно.

Примеры (A выводит "share 0.5", C — "24.513", D — "75.487", F — "+0.297"):
    confirm("25%", [A], ("id", "pct", "complement100")) -> False
    confirm("24.5%", [C], ("id",))                      -> True
    confirm("24.5%", [D], ("complement100",))           -> True
    confirm("24.5%", [D], ("id", "pct"))                -> False
    confirm("0.29", [F])                                -> False   # подстрока «0.29» в «0.297» не подтверждение

Разделители тысяч: `1,237` всегда читается как 1237 (в тексте и в выводе); десятичная запятая с ровно
тремя знаками («1,237» как 1.237) не поддерживается. Ограничения: `error`, `text/html` и картинки не читаются;
тире «–» в диапазоне не знак (регулярка читает «54» из «37–54» как положительное).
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


def _j(x):
    return "".join(x) if isinstance(x, list) else (x or "")


def _output_text(cell):
    parts = []
    for o in cell.get("outputs", []) or []:
        t = o.get("output_type")
        if t == "stream":
            parts.append(_j(o.get("text", "")))
        elif t in ("execute_result", "display_data"):
            parts.append(_j((o.get("data") or {}).get("text/plain", "")))
    return "\n".join(parts)


def output_numbers(cell):
    """Числа из stream.text и text/plain code-ячейки, как `Decimal` (U+2212 -> '-').
    Число с разделителем тысяч `1,237` / `19,785.5` читается целиком (запятые удаляются)."""
    return [Decimal(m.group(0).replace("−", "-").replace(",", "")) for m in NUM_RE.finditer(_output_text(cell))]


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


def confirm(token, cells, derivations=("id",)):
    """True, если токен подтверждён значением из вывода названных ячеек (допуск по последнему знаку)."""
    _check_cells(cells)
    funcs = _funcs(derivations)
    x, d = parse_token(token)
    tol = Decimal(5) / (Decimal(10) ** (d + 1))
    for c in cells:
        for v in output_numbers(c):
            if any(abs(f(v) - x) <= tol for f in funcs):
                return True
    return False


def unconfirmed(tokens, cells, derivations=("id",)):
    """Отсортированные токены без повторов, для которых `confirm` = False."""
    return sorted({t for t in tokens if not confirm(t, cells, derivations)})
