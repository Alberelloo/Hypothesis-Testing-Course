"""Явный список объяснённых токенов (Q16, specs/Q16.md, tests/README.md, раздел «Сверка чисел»).

Токен, который проходит сверку `numcheck` только случайным совпадением (чужие числа в допуске) или вообще
не является измерением (номер занятия), не засчитывается: он записан в `EXPLAINED` с причиной, а `verify`
проверяет именно эту причину. `strip` вырезает из текста только опорную фразу (anchor), тот же токен
в другом месте проходит общую сверку. Если anchor оканчивается на «](», вместе с ним вырезается цель
ссылки до первой «)» (иначе URL остался бы в тексте и дал бы токены). Если закрывающей «)» нет, `strip`
ничего не вырезает (хвост ячейки не скрывается молча), а `verify` сообщает «ссылка якоря не закрыта».
Модуль: stdlib + numcheck.
"""
import json
import re
import sys
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import numcheck  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
COURSE = "1. Дизайн и анализ экспериментов"
NOTEBOOKS = {"04": "1. Дизайн и анализ экспериментов/04. Множественное тестирование гипотез/lecture.ipynb",
             "П4": "1. Дизайн и анализ экспериментов/П4. Последовательное тестирование/practice.ipynb"}
# регулярки потребителей (дубль test_B06c INV-4 и test_B04.NUM_RE)
CONSUMER_RE = {"П4": re.compile(r"[+-]\d+\.\d+"), "04": re.compile(r"\d+[.,]\d+|\d{2,}")}

EXPLAINED = (
    dict(lesson="П4", token="+0.2", anchor="в поздних когортах около +0.2 п.п.",
         kind="value", src_cell="cell-072", src_pattern=r"Дни 8–28: ([+-]\d+\.\d+) п\.п\.",
         reason="Оценка эффекта на конверсию по поздним когортам (пользователи дней 8–28, разность долей B − A), "
                "печатается в cell-072 как +0.17 п.п.; в тексте округлена до одного знака."),
    dict(lesson="04", token="05", anchor="CUPED, занятие 05, позже в курсе",
         kind="lesson_ref", ref_lesson="05", ref_marker="CUPED",
         reason="Номер занятия (ссылка вперёд на CUPED), не вычисленное значение."),
    dict(lesson="04", token="08", anchor="Гейткипинг из ([занятие 08](",
         kind="lesson_ref", ref_lesson="08", ref_marker="гейткипинг",
         reason="Номер занятия в ссылке на графический подход (гейткипинг), не вычисленное значение."),
)

_REQUIRED = {"value": ("src_cell", "src_pattern"), "lesson_ref": ("ref_lesson", "ref_marker")}


def _j(x):
    return "".join(x) if isinstance(x, list) else (x or "")


def strip(text, lesson):
    """Вырезает из text все anchor записей с entry["lesson"] == lesson."""
    for e in EXPLAINED:
        if e["lesson"] != lesson:
            continue
        a = e["anchor"]
        pos = 0
        while True:
            i = text.find(a, pos)
            if i < 0:
                break
            j = i + len(a)
            if a.endswith("]("):
                k = text.find(")", j)
                if k < 0:  # ссылка не закрыта: не стираем хвост, это ошибка errors()
                    break
                j = k + 1
            text = text[:i] + text[j:]
            pos = i
    return text


def _load(lesson):
    return json.loads((ROOT / NOTEBOOKS[lesson]).read_text(encoding="utf-8"))["cells"]


def _cell_by_id(cells, cid):
    return [c for c in cells if (c.get("id") or (c.get("metadata") or {}).get("id")) == cid]


def verify(entry, cells):
    """Проверка одной записи на cells ноутбука NOTEBOOKS[entry["lesson"]]; пустой список = верна."""
    lesson, token = entry.get("lesson"), entry.get("token")
    pre = f"{lesson} «{token}»: "
    errs = []
    kind = entry.get("kind")
    reason = entry.get("reason")
    if not isinstance(reason, str) or len(reason.strip()) < 30:
        errs.append(pre + "reason пуст или короче 30 символов")
    if kind not in _REQUIRED:
        return errs + [pre + f"kind вне {{value, lesson_ref}}: {kind!r}"]
    missing = [f for f in ("anchor",) + _REQUIRED[kind] if not entry.get(f)]
    if missing:
        return errs + [pre + f"нет обязательных полей: {missing}"]
    anchor = entry["anchor"]
    n = sum(_j(c.get("source")).count(anchor) for c in cells if c.get("cell_type") == "markdown")
    if n != 1:
        errs.append(pre + f"anchor встречается {n} раз в markdown, ожидалось ровно один")
    if anchor.endswith("](") and any(
            (t := _j(c.get("source"))).count(anchor) and ")" not in t[t.index(anchor) + len(anchor):]
            for c in cells if c.get("cell_type") == "markdown"):
        errs.append(pre + "ссылка якоря не закрыта: после «](» нет «)»")
    if token not in CONSUMER_RE[lesson].findall(anchor):
        errs.append(pre + "token не входит в числа, найденные регуляркой потребителя в anchor")
    if kind == "value":
        found = _cell_by_id(cells, entry["src_cell"])
        if len(found) != 1:
            return errs + [pre + f"ячейка {entry['src_cell']} найдена {len(found)} раз"]
        ms = re.findall(entry["src_pattern"], numcheck._output_text(found[0]))
        if len(ms) != 1:
            errs.append(pre + f"в выводе {entry['src_cell']} {len(ms)} совпадений src_pattern, ожидалось одно")
        else:
            v = Decimal(ms[0])
            x, d = numcheck.parse_token(token)
            if abs(v - x) > Decimal(5) / Decimal(10) ** (d + 1):
                errs.append(pre + f"значение в выводе {v} не подтверждает токен (допуск по последнему знаку)")
    else:
        base = ROOT / COURSE
        dirs = [p for p in base.iterdir() if p.is_dir() and p.name.startswith(f"{entry['ref_lesson']}. ")]
        if len(dirs) != 1:
            return errs + [pre + f"папок занятия {entry['ref_lesson']}: {len(dirs)}, ожидалась одна"]
        nbs = [dirs[0] / n for n in ("lecture.ipynb", "practice.ipynb") if (dirs[0] / n).exists()]
        if not nbs:
            return errs + [pre + "в папке занятия нет lecture.ipynb / practice.ipynb"]
        md = "\n".join(_j(c.get("source")) for p in nbs
                       for c in json.loads(p.read_text(encoding="utf-8"))["cells"] if c.get("cell_type") == "markdown")
        if entry["ref_marker"].lower() not in md.lower():
            errs.append(pre + f"в занятии {entry['ref_lesson']} нет маркера {entry['ref_marker']!r}")
    return errs


def errors(lesson, cells=None):
    """Ошибки всех записей lesson; пусто = все верны."""
    if cells is None:
        cells = _load(lesson)
    return [m for e in EXPLAINED if e["lesson"] == lesson for m in verify(e, cells)]
