"""Тесты VIS-10: ре-бейзлайн тестов-стражей после VIS-02b/VIS-07/VIS-09b (спека — specs/VIS-10.md).

Новый инвариант VIS-76: темо-независимые токены слайда `--slide-*` (VIS-09b, блок `:root` в env/css/app.css)
не попадают в палитры тем/боксов, которые собирает `test_ENV57a._theme_blocks`, а подмена значения любого
`--slide-*` не меняет контрасты боксов (`test_ENV57a.contrast_problems`) и палитры тем.

Детекторы:
- test_vis76_slide_tokens_do_not_leak_into_theme_palettes — для каждой темы из `_theme_blocks(css)` нет ключа
  с префиксом `--slide-`; база тем — только `--box-*` (len(base) == len(FAMILIES));
- test_vis76_slide_token_mutation_does_not_change_box_contrast — подмена значения любого `--slide-*` (кегль
  и впрыск цвета) не меняет `contrast_problems` (остаётся `[]`) и палитры `_theme_blocks`;
- test_vis76_stray_root_variable_is_not_ignored — фильтр `_theme_blocks` исключает только `--slide-*`:
  посторонняя переменная `:root` по-прежнему нарушает `len(base) == len(FAMILIES)`, а лишний `--slide-*`
  палитры не меняет.
"""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CSS = ROOT / "env" / "css" / "app.css"


def _t57():
    return pytest.importorskip("test_ENV57a")


def _css():
    return CSS.read_text(encoding="utf-8")


def _root_base(css):
    """Корневые объявления `:root { … }` без тематических селекторов (без блоков палитры тем)."""
    body = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    out = {}
    for m in re.finditer(r"(:root[^{]*)\{([^{}]*)\}", body):
        if m.group(1).strip() == ":root":
            out.update(dict(re.findall(r"(--[\w-]+)\s*:\s*([^;]+);", m.group(2))))
    return out


def test_vis76_slide_tokens_do_not_leak_into_theme_palettes():
    """VIS-76: в палитрах всех тем из `_theme_blocks` нет `--slide-*`; база тем — ровно `--box-*` (len == FAMILIES)."""
    t57 = _t57()
    css = _css()
    palettes = t57._theme_blocks(css)
    assert set(palettes) == {"light", "dark", "system"}, sorted(palettes)
    for theme, pal in palettes.items():
        leaked = sorted(k for k in pal if k.startswith("--slide-"))
        assert leaked == [], f"VIS-76: {theme}: --slide-* попали в палитру темы: {leaked}"
    base = {k: v for k, v in _root_base(css).items() if not k.startswith("--slide-")}
    assert len(base) == len(t57.FAMILIES), (len(base), sorted(base))
    assert all(k.startswith("--box-") for k in base), sorted(base)
    assert set(base) == {f"--box-{fam}" for fam in t57.FAMILIES}, sorted(base)
    slide = sorted(k for k in _root_base(css) if k.startswith("--slide-"))
    assert len(slide) == 13 and not (set(slide) & set(base)), slide


def test_vis76_slide_token_mutation_does_not_change_box_contrast():
    """VIS-76: подмена значения любого `--slide-*` не меняет `contrast_problems` ([]) и палитры `_theme_blocks`."""
    t57 = _t57()
    css = _css()
    assert t57.contrast_problems(css) == []
    base_palettes = t57._theme_blocks(css)
    users = re.findall(r"(--slide-[\w-]+)\s*:\s*([^;]+);", css)
    assert len(users) >= 13, users
    seen = set()
    for name, value in users:
        if name in seen:
            continue
        seen.add(name)
        old = f"{name}: {value};"
        assert old in css, old
        for new_value in ("999px", "#3b6fd4"):
            mutated = css.replace(old, f"{name}: {new_value};", 1)
            assert mutated != css
            assert t57.contrast_problems(mutated) == [], (name, new_value)
            assert t57._theme_blocks(mutated) == base_palettes, (name, new_value)
    assert len(seen) >= 13, sorted(seen)


def test_vis76_stray_root_variable_is_not_ignored():
    """VIS-75/VIS-76 (детектор границы фильтра): `_theme_blocks` исключает только `--slide-*` — посторонняя
    переменная `:root` по-прежнему нарушает `len(base) == len(FAMILIES)`, а лишний `--slide-*` палитры не меняет."""
    t57 = _t57()
    css = _css()
    assert ":root {" in css
    stray = css.replace(":root {", ":root {\n  --stray-vis76: 1px;", 1)
    assert stray != css
    with pytest.raises(AssertionError):
        t57._theme_blocks(stray)
    extra_slide = css.replace(":root {", ":root {\n  --slide-stray-vis76: 1px;", 1)
    assert extra_slide != css
    assert t57._theme_blocks(extra_slide) == t57._theme_blocks(css)
