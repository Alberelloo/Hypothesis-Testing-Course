"""ENV-28b — инварианты пост-прохода по готовым dark-SVG (`figures/fix_dark_svg.py`).

I-1. Правила прохода: ролевая тёмная подпись → --text; обёртка маттекста в текстовой группе → --text;
     светлая подложка подписи → --bg-soft без рамки (прозрачность автора на месте). Авторские цвета,
     фигуры данных, обёртки вне текстовых групп и комментарии — побайтно на месте (эталонная строка).
I-2. Палитра прохода = палитра `restyle.py`; критерий «ролевой тёмный» — тот же, что
     `restyle._is_theme_text`, без отклонений: допуск узкий (≤ 0.008, один шаг канала на округление),
     авторские #222222 и #333333 ролевыми не считаются ни в restyle, ни в проходе (ENV-28c).
I-3. Во всех dark-SVG всех занятий нет ролевых тёмных подписей и светлых подложек (ENV-107).
I-4. Мутация — вернуть #262626 в подпись dark-SVG — ловится `check_text` и снимается проходом побайтно.
I-5. Проход по копии занятия с «развернутыми» подписями и подложками возвращает репозиторные dark-SVG
     побайтно; *-light.svg не меняется; sha256 dark в манифесте сходится с файлами.
I-6. sha256 dark в манифестах = sha256 файлов; `build.py --verify` OK для всех занятий (нужен docker).
I-7. Идемпотентность: повторный проход не меняет ни байта.
"""
import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SLUGS = sorted(p.parent.name for p in (ROOT / "figures").glob("*/manifest.json"))
ROLE_MUTATION = re.compile(r'(<(?:text|tspan)\b[^>]*?)fill: #e8eaed')
PLATE_MUTATION = re.compile(r'(<g id="patch_\d+">\s*<path\b[^>]*?style=")fill: #181c22')
SRC = (
    '<svg xmlns="http://www.w3.org/2000/svg">\n'
    '<!-- комментарий с <text style="fill: #262626"> внутри -->\n'
    '<g id="text_1"><text style="font-size: 9px; text-anchor: middle; fill: #262626" x="1" y="2">3/4</text></g>\n'
    '<g id="text_2">\n<g id="patch_17">\n'
    '<path d="M0 0" style="fill: #ffffff; opacity: 0.8; stroke: #ffffff; stroke-linejoin: round"/>\n</g>\n'
    '<text style="font-size: 10px; fill: #262626" x="3" y="4">p = 0.03</text></g>\n'
    '<g id="text_19">\n<!-- H_0 -->\n<g style="fill: #262626" transform="translate(10 20)">\n'
    '<text style="font-size: 10px; font-family: DejaVu Sans; text-anchor: start">H</text></g></g>\n'
    '<g id="text_3"><text style="fill: #222222">Заголовок<tspan style="fill: #333333">тело</tspan></text>'
    '<text style="fill: #7f7f7f">серый</text><text style="fill: #000000">чёрный</text></g>\n'
    '<g style="fill: #262626"><text style="font-size: 10px">вне текстовой группы</text></g>\n'
    '<g id="patch_2"><path d="M1 1" style="fill: #ffffff; stroke: #cccccc"/></g>\n'
    '</svg>\n'
)
EXPECTED = (
    '<svg xmlns="http://www.w3.org/2000/svg">\n'
    '<!-- комментарий с <text style="fill: #262626"> внутри -->\n'
    '<g id="text_1"><text style="font-size: 9px; text-anchor: middle; fill: #e8eaed" x="1" y="2">3/4</text></g>\n'
    '<g id="text_2">\n<g id="patch_17">\n'
    '<path d="M0 0" style="fill: #181c22; opacity: 0.8"/>\n</g>\n'
    '<text style="font-size: 10px; fill: #e8eaed" x="3" y="4">p = 0.03</text></g>\n'
    '<g id="text_19">\n<!-- H_0 -->\n<g style="fill: #e8eaed" transform="translate(10 20)">\n'
    '<text style="font-size: 10px; font-family: DejaVu Sans; text-anchor: start">H</text></g></g>\n'
    '<g id="text_3"><text style="fill: #222222">Заголовок<tspan style="fill: #333333">тело</tspan></text>'
    '<text style="fill: #7f7f7f">серый</text><text style="fill: #e8eaed">чёрный</text></g>\n'
    '<g style="fill: #262626"><text style="font-size: 10px">вне текстовой группы</text></g>\n'
    '<g id="patch_2"><path d="M1 1" style="fill: #ffffff; stroke: #cccccc"/></g>\n'
    '</svg>\n'
)


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


DARK_SUFFIXES = ("-dark.svg", "-dark.png")   # SVG-фигуры и (ENV-47c) PNG: тяжёлые вызовы интерактива и фигуры format: png


def _dark_entries(node, out):
    """Независимый от инструмента обход манифеста: (путь dark-файла SVG/PNG, sha256 из манифеста).
    Три формы записи: figures[i] — `dark` + `dark_sha256`; interact.frames[k].files — `files{dark}` + `sha256.dark`;
    interact.ref — `dark` + `sha256.dark` (ENV-62: прежняя версия видела только `-dark.svg` и пропускала
    PNG-фигуры и ref-кадры — их sha не проверялись вовсе)."""
    if isinstance(node, dict):
        if isinstance(node.get("dark"), str) and node["dark"].endswith(DARK_SUFFIXES):
            if isinstance(node.get("sha256"), dict):
                yield out / node["dark"], node["sha256"].get("dark")
            if "dark_sha256" in node:
                yield out / node["dark"], node["dark_sha256"]
        if "files" in node:
            files, sha = node["files"], node.get("sha256")
            if isinstance(files, dict):
                files, sha = [files], [sha or {}]
            for f, s in zip(files or [], sha or []):
                if isinstance(f, dict) and isinstance(f.get("dark"), str):
                    yield out / f["dark"], (s or {}).get("dark")
        for v in node.values():
            yield from _dark_entries(v, out)
    elif isinstance(node, list):
        for v in node:
            yield from _dark_entries(v, out)


@pytest.fixture(scope="module")
def fix():
    return _load("fix_dark_svg", ROOT / "figures" / "fix_dark_svg.py")


def test_env28b_rules_and_byte_preserving_fragment(fix):
    """I-1: эталонная строка — изменены ровно fill подписи, обёртки маттекста и подложки."""
    out, stats = fix.fix_text(SRC)
    assert out == EXPECTED
    assert (stats["text"], stats["text_wrapper"], stats["plate"]) == (3, 1, 1)
    assert stats["author_text"] == {"#222222": 1, "#333333": 1, "#7f7f7f": 1}
    assert stats["left"] == {"text": 1, "plate": 0}     # наследованный тёмный вне текстовой группы — flagged
    assert fix.fix_text(out)[0] == out                  # I-7
    assert fix.check_text(EXPECTED) == {"text": 1, "plate": 0}
    assert fix.check_text(SRC) == {"text": 5, "plate": 1}


def test_env28b_palette_and_role_agree_with_restyle(fix):
    """I-2: палитра и критерий роли совпадают с `restyle._is_theme_text` — без отклонений (ENV-28c).
    Допуск узкий: авторские #222222 (4 шага от #262626) и #333333 — заголовки и подписи на светлых
    схемах л03 — ролевыми не являются, иначе перевыгон красит их в светлый --text на светлом фоне
    (reports/coder-ENV-28b.md, §5; coder-ENV-28c.md). Возврат широкого допуска (0.02) ловят
    граничные цвета: ±1 шаг от ролевого — ролевой, ±2 шага — уже нет."""
    restyle = _load("restyle_dark", ROOT / "figures" / "restyle.py")
    import matplotlib

    assert fix.DARK_TEXT == restyle.DARK_TEXT == "#e8eaed"
    assert fix.DARK_PLATE == restyle.DARK_PLATE == "#181c22"
    assert fix.THEME_TEXT == "#262626"
    assert restyle._TOL == fix._TOL <= 0.008          # допуск restyle и прохода один и узкий
    # Критерий restyle смотрит на rcParams['text.color']: в образе тестов стиль seaborn не установлен,
    # поэтому подставляем цвет темы, с которым runner и пишет dark-SVG.
    role = ("#262626", "#000000", "#252525", "#272727", "#010101")            # ролевые (±1 шаг)
    author = ("#222222", "#333333", "#242424", "#282828", "#1a1a1a", "#030303", "#050505",
              "#ffffff", "#7f7f7f", "#e8eaed", "#9aa3af", "#c44e52", "#404040")
    with matplotlib.rc_context({"text.color": fix.THEME_TEXT}):
        for color in role:
            assert restyle._is_theme_text(color) and fix.is_role_dark(color), color
        for color in author:
            assert not restyle._is_theme_text(color) and not fix.is_role_dark(color), color
        for color in role + author:
            assert fix.is_role_dark(color) == bool(restyle._is_theme_text(color)), color
    # авторские цвета л03 — не ролевые и без rcParams цвета темы (допуск 0.02 накрывал #222222)
    assert not restyle._is_theme_text("#222222") and not restyle._is_theme_text("#333333")


@pytest.mark.parametrize("slug", SLUGS)
def test_env28b_no_role_dark_text_in_dark_svg(fix, slug):
    """I-3 (ENV-107): в каждом dark-SVG занятия (фигуры и кадры interact) нет ролевых тёмных подписей
    и светлых подложек; файл — корректный XML."""
    out = ROOT / "figures" / slug
    offenders = []
    for svg in sorted(out.rglob("*-dark.svg")):
        ET.fromstring(svg.read_bytes())
        bad = fix.check_text(svg.read_bytes().decode("utf-8"))
        if bad != {"text": 0, "plate": 0}:
            offenders.append((svg.relative_to(out).as_posix(), bad))
    assert not offenders, offenders


def test_env28b_author_colours_stay_in_l03(fix):
    """ENV-28c: после честного перевыгона л03 узким restyle авторские цвета на светлых схемах
    (#222222 — заголовки и подписи на серых столбцах, #333333 — текст схем) остались тёмными:
    их число то же, что оставлял пост-проход ENV-28b (29), ролевых тёмных подписей нет."""
    dark = sorted((ROOT / "figures" / "l03").rglob("*-dark.svg"))
    assert len(dark) == 10
    counts = {"#222222": 0, "#333333": 0, "#262626": 0}
    for svg in dark:
        for m in re.finditer(r'<(?:text|tspan)\b[^>]*?fill: (#[0-9a-f]{6})', svg.read_text(encoding="utf-8")):
            if m.group(1) in counts:
                counts[m.group(1)] += 1
    assert counts == {"#222222": 19, "#333333": 10, "#262626": 0}


@pytest.mark.parametrize("slug", ["l03", "l08"])
def test_env28b_pass_restores_dark_and_leaves_light(fix, monkeypatch, tmp_path, slug):
    """I-4, I-5, I-7: в копии занятия подписи и подложки «разворачиваются» вспять (мутация);
    проход возвращает репозиторные dark-SVG побайтно; *-light.svg и манифест (кроме sha256 dark) не меняются."""
    origin = ROOT / "figures" / slug
    copy_root = tmp_path / "figures"
    shutil.copytree(origin, copy_root / slug)
    monkeypatch.setattr(fix, "ROOT", tmp_path)
    before_light = {p.relative_to(origin): p.read_bytes() for p in origin.rglob("*-light.*")}
    mutated, mutated_files = 0, set()
    for svg in sorted((copy_root / slug).rglob("*-dark.svg")):
        text = svg.read_text(encoding="utf-8")
        new, n_role = ROLE_MUTATION.subn(r"\1fill: #262626", text)
        new, n_plate = PLATE_MUTATION.subn(r"\1fill: #ffffff", new)
        if n_role or n_plate:
            assert fix.check_text(new) == {"text": n_role, "plate": n_plate}       # I-4: мутация видна
            svg.write_text(new, encoding="utf-8", newline="\n")
            mutated_files.add(svg.name)
        mutated += n_role + n_plate
    assert mutated > 0
    # в манифесте копии портим sha256 изменённых dark-файлов: проход должен вернуть их к факту
    manifest_path = copy_root / slug / "manifest.json"
    manifest_before = json.loads(manifest_path.read_text(encoding="utf-8"))
    broken = set()
    for path, _s in _dark_entries(manifest_before, copy_root / slug):
        if path.name in mutated_files:
            broken.add(path.relative_to(copy_root / slug).as_posix())

    def _break(node):
        if isinstance(node, dict):
            name = node.get("dark")
            if isinstance(name, str) and name.endswith("-dark.svg") and name in broken:
                if isinstance(node.get("sha256"), dict):
                    node["sha256"]["dark"] = "0" * 64
                if "dark_sha256" in node:
                    node["dark_sha256"] = "0" * 64
            if "files" in node:
                files, sha = node["files"], node.get("sha256")
                if isinstance(files, dict):
                    files, sha = [files], [sha or {}]
                for f, s in zip(files or [], sha or []):
                    if isinstance(f, dict) and isinstance(s, dict) and f.get("dark") in broken:
                        s["dark"] = "0" * 64
            for v in node.values():
                _break(v)
        elif isinstance(node, list):
            for v in node:
                _break(v)

    _break(manifest_before)
    manifest_path.write_text(json.dumps(manifest_before, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    expected_sha = sum(1 for path, _sha in _dark_entries(manifest_before, copy_root / slug)
                       if _sha == "0" * 64)
    rep = fix.process_lesson(slug, rekey=False)
    assert rep["changed_files"] == len(mutated_files) and rep["left"] == {"text": 0, "plate": 0}
    assert rep["manifest_dark_sha"] == expected_sha > 0
    for svg in sorted((copy_root / slug).rglob("*-dark.svg")):
        assert svg.read_bytes() == (origin / svg.relative_to(copy_root / slug)).read_bytes(), svg.name
        assert fix.fix_text(svg.read_text(encoding="utf-8"))[0] == svg.read_text(encoding="utf-8")  # I-7
    for rel, raw in before_light.items():
        assert (copy_root / slug / rel).read_bytes() == raw
    assert manifest_path.read_text(encoding="utf-8") == (origin / "manifest.json").read_text(encoding="utf-8")
    for path, entry_sha in _dark_entries(json.loads(manifest_path.read_text(encoding="utf-8")), copy_root / slug):
        assert entry_sha == _sha(path), path.name


@pytest.mark.parametrize("slug", SLUGS)
def test_env28b_manifest_dark_sha_matches_files(slug):
    """I-6: sha256 каждого dark-файла в манифесте (SVG-фигуры, PNG-фигуры, кадры и ref интерактива) — sha256 файла;
    манифест покрывает ровно dark-файлы на диске — ни пропущенных, ни дублей, ни записей без файла (ENV-62:
    прежде считали только `*-dark.svg` и PNG с их sha выпадали из проверки); светлые sha тоже сходятся."""
    out = ROOT / "figures" / slug
    m = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    entries = list(_dark_entries(m, out))
    for path, sha in entries:
        assert path.is_file() and sha == _sha(path), path.relative_to(ROOT).as_posix()
    listed = [path.relative_to(out).as_posix() for path, _ in entries]
    assert len(listed) == len(set(listed)), "дубли dark-записей в манифесте"
    on_disk = sorted(p.relative_to(out).as_posix() for p in out.rglob("*")
                     if p.is_file() and p.name.endswith(DARK_SUFFIXES))
    assert sorted(listed) == on_disk, (sorted(set(listed) - set(on_disk)), sorted(set(on_disk) - set(listed)))
    for f in m["figures"]:
        assert f["light_sha256"] == _sha(out / f["light"])


@pytest.mark.skipif(not shutil.which("docker"), reason="build.py --verify сверяет id docker-образа")
@pytest.mark.parametrize("slug", SLUGS)
def test_env28b_verify_ok_without_rerun(slug):
    """I-6: `build.py --verify` OK по манифесту каждого занятия — без прогона ноутбуков."""
    r = subprocess.run([sys.executable, str(ROOT / "figures" / "build.py"), "--lesson", slug, "--verify"],
                       cwd=str(ROOT), capture_output=True, timeout=300)
    assert r.returncode == 0, (r.stdout + r.stderr).decode("utf-8", errors="replace")
