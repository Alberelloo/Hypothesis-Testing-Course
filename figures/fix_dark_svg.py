"""figures/fix_dark_svg.py — детерминированный пост-проход по готовым dark-SVG (ENV-28b).

Зачем. `figures/restyle.py` входит в ключ кэша фигур, поэтому после ENV-28 (0feb006) манифесты 19
занятий STALE, а честный перевыгон каждого — минуты прогона ноутбука в Docker (3–4 часа на все).
Для этих занятий новый `restyle_dark` меняет в dark-SVG только цвета подписей и подложек (геометрия
та же), поэтому тот же результат даёт пост-проход по существующим dark-SVG. Эквивалентность
доказана побайтно на эталонных занятиях (reports/coder-ENV-28b.md): пост-проход старого dark-SVG
== dark-SVG честного перевыгона новым restyle. Только stdlib (как figures/build.py, ADR 0036 D1).

Правила — те же, что `restyle_dark` применяет к фигуре, но на готовом SVG:
1. Подпись роли темы → --text (#e8eaed): `<text>`/`<tspan>` с цветом чёрным или равным
   цвету текста темы (#262626, стиль seaborn) — критерий и допуск `_TOL` те же, что в
   `restyle._is_theme_text`/`restyle._is_black` (±1 шаг канала на округление). ENV-28c: допуск
   restyle 0.02 накрывал авторский #222222 заголовков на пастельных схемах л03 (светлый текст
   на светлом не читается) — сужен до 0.005 в обоих инструментах, расхождения с restyle нет;
   плюс обёртка `<g style="fill: …">` непосредственно внутри `<g id="text_N">`
   (маттекст: цвет пишется на обёртке и наследуется `<text>` без своего fill). Заданный автором
   цвет (#222222, #333333, #7f7f7f, белый…) не трогается.
2. Подложка подписи (bbox) → --bg-soft (#181c22) без рамки: `<path>`/`<rect>` со светлой заливкой
   (#ffffff, #f8f8f8, #f0f0f0, #eaeaea, white) внутри `<g id="patch_N">`, расположенной
   непосредственно внутри `<g id="text_N">` — так matplotlib записывает `get_bbox_patch()`.
   Авторская прозрачность (opacity) сохраняется; свойства рамки (stroke…) снимаются.
3. Не трогается всё остальное: заливки и контуры фигур данных (в т.ч. светлые — вне подложки
   подписи), оси, сетка, обёртки `<g style="fill: …">` вне текстовых групп, светлые SVG
   (обрабатываются только файлы `*-dark.svg`).

Гарантии. Правки — точечная замена значения в старт-теге, остальное побайтно на месте. После
правки исходник и результат разбираются как XML и сравниваются по элементам: различаться могут
только атрибуты style/fill элементов из списка правок и ровно так, как велит правило; иначе файл
не пишется (`ValueError`). Проход идемпотентен: повторный запуск не меняет ни байта.

Манифест. После правки пересчитываются sha256 dark-файлов (фигуры, кадры и эталоны interact), а
ключ кэша переклеивается на текущее окружение (`tool_sha256`, `cache_key` — как после прогона
`build.py`; прецедент — ENV-22): `build.py --verify` снова OK без прогона.

    python figures/fix_dark_svg.py --lesson l07 [--dry-run]
    python figures/fix_dark_svg.py --all [--dry-run] [--json reports-local/fix-dark.json]
    python figures/fix_dark_svg.py --check --all      # только проверка; rc=1, если есть нарушения
"""
import argparse
import hashlib
import importlib.util
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Палитра — figures/palette.py (генерируется из design/tokens.json, VIS-01): та же, что figures/restyle.py
# (сверяется тестом tests/test_ENV28.py). Импорт по пути — надёжно и в figures/runner.py (Docker: /work), и в тестах.
def _load_palette():
    spec = importlib.util.spec_from_file_location("figures_palette", Path(__file__).with_name("palette.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_palette = _load_palette()
DARK_TEXT = _palette.DARK_TEXT    # --text
DARK_PLATE = _palette.DARK_PLATE   # --bg-soft (подложка подписи)

# Цвет текста темы (rcParams['text.color'] стиля seaborn) и допуск сравнения — те же значения,
# что в figures/restyle.py (сверяется тестом tests/test_ENV28.py): допуск чуть больше одного шага
# квантования канала, авторские #222222/#333333 под ролевой цвет не попадают (ENV-28c).
THEME_TEXT = _palette.THEME_TEXT
_TOL = 0.005
# Светлые заливки подложки — закрытый список правила 2.
LIGHT_FILLS = tuple(_palette.LIGHT_FILLS)

_TOKEN = re.compile(r'<!--.*?-->|<\?.*?\?>|<(/?)([A-Za-z][\w:.-]*)((?:[^>"]|"[^"]*")*)>', re.S)
_ATTR = re.compile(r'\s([\w:.-]+)\s*=\s*"([^"]*)"')
_FILL_DECL = re.compile(r'(?<![\w-])fill:\s*([^;]+)')
_HEX = re.compile(r'^#([0-9a-f]{3}|[0-9a-f]{6})$')
_RGB = re.compile(r'^rgb\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\)$')
_NAMED = {"white": "#ffffff", "black": "#000000"}
_TEXT_GROUP = re.compile(r'^text_\d+$')
_PATCH_GROUP = re.compile(r'^patch_\d+$')


def _hex(color):
    """'#rrggbb' (нижний регистр) для цвета в записи matplotlib; None, если цвет не распознан."""
    if color is None:
        return None
    c = color.strip().strip('"\'').lower()
    if c in _NAMED:
        return _NAMED[c]
    m = _HEX.match(c)
    if m:
        h = m.group(1)
        return '#' + h if len(h) == 6 else '#' + ''.join(ch * 2 for ch in h)
    m = _RGB.match(c)
    if m:
        return '#%02x%02x%02x' % tuple(int(v) for v in m.groups())
    return None


def _near(a, b):
    """Цвета a и b совпадают поканально с допуском _TOL (как restyle._near)."""
    a, b = _hex(a), _hex(b)
    if a is None or b is None:
        return False
    return all(abs(int(a[i:i + 2], 16) - int(b[i:i + 2], 16)) / 255 <= _TOL for i in (1, 3, 5))


def is_role_dark(color):
    """Цвет подписи — роль темы, а не данных: чёрный или равный цвету текста темы (допуск `_TOL`).

    То же правило, что `restyle._is_theme_text` (там цвет темы — `rcParams['text.color']`, здесь
    его значение в фигурах курса — THEME_TEXT). До ENV-28c правила расходились: restyle сравнивал
    цвет темы с допуском 0.02 и накрывал авторский #222222 заголовков на пастельных схемах л03
    (светлый текст на светлом), проход сравнивал точно. Теперь допуск один и узкий в обоих
    инструментах: авторские тёмно-серые (#222222, #333333) остаются, результат совпадает с честным
    перевыгоном побайтно (reports/coder-ENV-28c.md).
    """
    return _near(color, "#000000") or _near(color, THEME_TEXT)


def _fill_of(tag_text):
    """(откуда, цвет): заливка старт-тега — из style ('style', 'fill: X') или атрибута fill ('attr', X);
    (None, None), если своего цвета нет."""
    attrs = list(_ATTR.finditer(tag_text))
    for a in attrs:
        if a.group(1) == "style":
            m = _FILL_DECL.search(a.group(2))
            if m:
                return "style", m.group(1).strip()
    for a in attrs:
        if a.group(1) == "fill":
            return "attr", a.group(2).strip()
    return None, None


def _set_style(tag_text, fn):
    """Старт-тег с новым значением style="…": fn(old_style) → new_style."""
    a = next(a for a in _ATTR.finditer(tag_text) if a.group(1) == "style")
    return tag_text[:a.start(2)] + fn(a.group(2)) + tag_text[a.end(2):]


def _text_style(style):
    """Style подписи после restyle: заменён только цвет заливки."""
    return _FILL_DECL.sub(f"fill: {DARK_TEXT}", style, count=1)


def _plate_style(style):
    """Style подложки после restyle: fill → --bg-soft, авторская opacity/fill-opacity на месте, рамки нет."""
    kept = [d.strip() for d in style.split(";") if d.strip().split(":", 1)[0].strip() in ("opacity", "fill-opacity")]
    return "; ".join([f"fill: {DARK_PLATE}"] + kept)


def fix_text(text):
    """Пост-проход над текстом dark-SVG → (новый текст, отчёт).

    Отчёт: `text`, `text_wrapper`, `plate` — сколько правок сделано; `left` — нарушения, которые
    правило не берёт ({text, plate}); `author_text` — {цвет: сколько} подписей с авторским цветом.
    """
    edits = []          # (ordinal, kind): kind — 'text' | 'plate'; сверяется с разбором XML
    stats = {"text": 0, "text_wrapper": 0, "plate": 0, "left": {"text": 0, "plate": 0}, "author_text": {}}
    out, pos, ordinal, stack = [], 0, 0, []   # stack: [id, свой fill обёртки | None, группа text_N, группа patch_N]

    def inherited():
        """Цвет ближайшей обёртки с собственным fill (как наследование fill в SVG); None — нет."""
        return next((fr[1] for fr in reversed(stack) if fr[1] is not None), None)

    for m in _TOKEN.finditer(text):
        tok = m.group(0)
        out.append(text[pos:m.start()])
        pos = m.end()
        if tok.startswith(("<!--", "<?")):
            out.append(tok)
            continue
        closing, tag, attrs = m.group(1), m.group(2), m.group(3)
        if closing:
            if tag == "g" and stack:
                stack.pop()
            out.append(tok)
            continue
        mine, ordinal = ordinal, ordinal + 1
        new = tok
        kind, fill = _fill_of(tok)
        in_text_group = bool(stack) and stack[-1][2]
        in_bbox_patch = bool(stack) and stack[-1][3]
        if tag in ("text", "tspan"):
            if kind is not None and is_role_dark(fill):
                # правило 1: подпись роли темы → --text
                if kind == "style":
                    new = _set_style(tok, _text_style)
                else:
                    new = re.sub(r'(\sfill\s*=\s*")[^"]*(")', rf"\g<1>{DARK_TEXT}\2", tok, count=1)
                edits.append((mine, "text"))
                stats["text"] += 1
            elif kind is not None:
                c = _hex(fill) or fill
                stats["author_text"][c] = stats["author_text"].get(c, 0) + 1
            elif is_role_dark(inherited()):
                stats["left"]["text"] += 1     # наследует ролевой тёмный от обёртки вне текстовой группы
        elif tag == "g":
            gid = next((a.group(2) for a in _ATTR.finditer(attrs) if a.group(1) == "id"), None)
            if in_text_group and kind is not None and is_role_dark(fill):
                # правило 1: обёртка маттекста внутри текстовой группы — цвет подписи лежит на ней
                new = _set_style(tok, _text_style)
                edits.append((mine, "text"))
                stats["text_wrapper"] += 1
                fill = DARK_TEXT
            if not attrs.rstrip().endswith("/"):
                stack.append([gid, fill if kind == "style" else None, bool(_TEXT_GROUP.match(gid or "")),
                              bool(_PATCH_GROUP.match(gid or "")) and in_text_group])
        elif tag in ("path", "rect") and in_bbox_patch and kind is not None and fill != "none":
            if (_hex(fill) or "").lower() in LIGHT_FILLS:
                # правило 2: светлая подложка подписи → --bg-soft без рамки
                if kind != "style":
                    raise ValueError("подложка подписи: fill атрибутом, а не style — пост-проход неприменим")
                new = _set_style(tok, _plate_style)
                edits.append((mine, "plate"))
                stats["plate"] += 1
            elif _near(fill, DARK_PLATE) is False:
                stats["left"]["plate"] += 1   # подложка другого цвета: нужен честный перевыгон
        out.append(new)
    out.append(text[pos:])
    result = "".join(out)
    if edits:
        _verify_xml(text, result, edits)
    return result, stats


def _verify_xml(before, after, edits):
    """Исходник и результат как XML различаются только атрибутами элементов из edits и ровно по правилу."""
    a, b = list(ET.fromstring(before).iter()), list(ET.fromstring(after).iter())
    if len(a) != len(b):
        raise ValueError(f"пост-проход изменил структуру XML: элементов {len(a)} -> {len(b)}")
    kinds = dict(edits)
    for i, (x, y) in enumerate(zip(a, b)):
        if x.tag != y.tag or x.text != y.text or x.tail != y.tail:
            raise ValueError(f"пост-проход изменил элемент {i} ({x.tag}) сверх атрибутов цвета")
        if x.attrib == y.attrib:
            continue
        if i not in kinds or set(x.attrib) != set(y.attrib):
            raise ValueError(f"пост-проход изменил элемент {i} ({x.tag}) вне списка правок")
        rule = _plate_style if kinds[i] == "plate" else _text_style
        for name in x.attrib:
            if x.attrib[name] != y.attrib[name] and not (name == "style" and y.attrib[name] == rule(x.attrib[name])):
                raise ValueError(f"пост-проход: элемент {i} ({x.tag}), атрибут {name} изменён не по правилу")


def check_text(text):
    """Нарушения в dark-SVG: {'text': n, 'plate': n} — ролевые тёмные подписи и светлые подложки."""
    _r, s = fix_text(text)
    return {"text": s["text"] + s["text_wrapper"] + s["left"]["text"], "plate": s["plate"] + s["left"]["plate"]}


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def _write_if_changed(path, text):
    if not path.is_file() or path.read_text(encoding="utf-8") != text:
        path.write_text(text, encoding="utf-8", newline="\n")


def _update_dark_sha(node, out):
    """Рекурсивно: sha256 dark-файлов манифеста — figures[].dark_sha256, эталоны interact (dark + sha256.dark)
    и кадры (files/sha256 — словарь либо параллельные списки, как build._pairs). Возвращает число изменённых sha."""
    n = 0
    if isinstance(node, dict):
        name = node.get("dark")
        if isinstance(name, str) and name.endswith("-dark.svg"):
            if isinstance(node.get("sha256"), dict) and node["sha256"].get("dark") != _sha256(out / name):
                node["sha256"]["dark"] = _sha256(out / name)
                n += 1
            if "dark_sha256" in node and node["dark_sha256"] != _sha256(out / name):
                node["dark_sha256"] = _sha256(out / name)
                n += 1
        if "files" in node:
            files, sha = node["files"], node.get("sha256")
            if isinstance(files, dict):
                files, sha = [files], [sha or {}]
            for f, s in zip(files or [], sha or []):
                if isinstance(f, dict) and isinstance(s, dict) and isinstance(f.get("dark"), str):
                    if s.get("dark") != _sha256(out / f["dark"]):
                        s["dark"] = _sha256(out / f["dark"])
                        n += 1
        for v in node.values():
            n += _update_dark_sha(v, out)
    elif isinstance(node, list):
        for v in node:
            n += _update_dark_sha(v, out)
    return n


def _load_build():
    spec = importlib.util.spec_from_file_location("figures_build", ROOT / "figures" / "build.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _dumps(m):
    return json.dumps(m, ensure_ascii=False, indent=1) + "\n"


def rekey_manifest(slug, build=None):
    """Ключ кэша манифеста занятия — на текущее окружение (те же поля, что build.py после прогона):
    tool_sha256 и cache_key. Возвращает (изменён?, ключ)."""
    build = build or _load_build()
    path = ROOT / "figures" / slug / "manifest.json"
    m = json.loads(path.read_text(encoding="utf-8"))
    nb_sha, req_sha, tool_sha = build._env_hashes(build._find_lesson(slug))
    key = build._cache_key(nb_sha, req_sha, tool_sha, build._docker_id())
    changed = (m.get("tool_sha256"), m.get("cache_key")) != (tool_sha, key)
    if changed:
        m["tool_sha256"], m["cache_key"] = tool_sha, key
        _write_if_changed(path, _dumps(m))
    return changed, key


def process_lesson(slug, dry_run=False, rekey=True):
    """Пост-проход по занятию: dark-SVG → манифест (sha256 dark, ключ кэша). Возвращает отчёт (dict)."""
    out = ROOT / "figures" / slug
    rep = {"slug": slug, "dark_files": 0, "changed_files": 0, "text": 0, "text_wrapper": 0, "plate": 0,
           "left": {"text": 0, "plate": 0}, "author_text": {}, "manifest_dark_sha": 0, "rekeyed": False,
           "files": []}
    for svg in sorted(out.rglob("*-dark.svg")):
        text = svg.read_bytes().decode("utf-8")
        new, s = fix_text(text)
        rep["dark_files"] += 1
        for k in ("text", "text_wrapper", "plate"):
            rep[k] += s[k]
        rep["left"]["text"] += s["left"]["text"]
        rep["left"]["plate"] += s["left"]["plate"]
        for c, n in s["author_text"].items():
            rep["author_text"][c] = rep["author_text"].get(c, 0) + n
        if new != text:
            rep["changed_files"] += 1
            rep["files"].append(svg.relative_to(out).as_posix())
            if not dry_run:
                svg.write_bytes(new.encode("utf-8"))
    if dry_run:
        return rep
    path = out / "manifest.json"
    if path.is_file():      # sha256 dark в манифесте — всегда по факту (идемпотентно), не только после правки
        m = json.loads(path.read_text(encoding="utf-8"))
        rep["manifest_dark_sha"] = _update_dark_sha(m, out)
        _write_if_changed(path, _dumps(m))
    rep["rekeyed"] = bool(rekey and rekey_manifest(slug)[0])
    return rep


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Пост-проход по dark-SVG: подписи темы и подложки (ENV-28b).")
    ap.add_argument("--lesson", help="слаг занятия (l07, p3) или all")
    ap.add_argument("--all", action="store_true", help="все занятия с манифестом")
    ap.add_argument("--check", action="store_true", help="только проверка: без записи, rc=1 при нарушениях")
    ap.add_argument("--dry-run", action="store_true", help="ничего не писать, только отчёт")
    ap.add_argument("--json", help="куда записать отчёт (JSON)")
    args = ap.parse_args()
    if not args.all and not args.lesson:
        ap.error("нужно --lesson <слаг|all> или --all")
    dry = args.dry_run or args.check
    slugs = ([d.parent.name for d in sorted((ROOT / "figures").glob("*/manifest.json"))]
             if args.all or args.lesson == "all" else [args.lesson])
    reports, bad = [], 0
    for slug in slugs:
        if not (ROOT / "figures" / slug / "manifest.json").is_file():
            sys.exit(f"нет манифеста занятия: figures/{slug}/manifest.json")
        r = process_lesson(slug, dry_run=dry)
        reports.append(r)
        bad += r["text"] + r["text_wrapper"] + sum(r["left"].values())
        print(f"{slug}: dark {r['dark_files']}, изменено {r['changed_files']}, подписи {r['text']} "
              f"(обёртки {r['text_wrapper']}), подложки {r['plate']}; авторских цветов "
              f"{sum(r['author_text'].values())}; осталось нарушений {r['left']['text'] + r['left']['plate']}; "
              f"sha в манифесте {r['manifest_dark_sha']}; ключ переклеен: {r['rekeyed']}")
    if args.json:
        Path(args.json).write_text(_dumps(reports), encoding="utf-8")
    if args.check and bad:
        sys.exit(1)


if __name__ == "__main__":
    main()
