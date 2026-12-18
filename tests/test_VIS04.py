"""VIS-04 — скилл visual-design и подключение к ролям пайплайна (specs/VIS-04.md).

Инварианты:
  VIS-12  структурный (fast)       .dsh/skills/visual-design/SKILL.md есть и непуст; YAML-frontmatter
                                    (name: visual-design, непустой description с VIS и фигур/графическ);
                                    тело содержит course_viz; детекторы мутантов.
  VIS-13  структурный (fast)       три ассета ролей содержат путь скилла и в том же абзаце «VIS» и
                                    «графическ»; index.js читает ассеты; assets/skill.md — visual-design.
  VIS-14  структурный (fast)       CLAUDE.md §9 (строка таблицы + абзац для трёх ролей), §4 «визуальн»;
                                    dsh/README.md и README плагина перечисляют visual-design.
  VIS-60  контентный (fast)        6 дословных H2-разделов; токены §1/§2/§4/§6; нет hex-литералов.
  VIS-61  контентный (fast)        каталог 12 мотивов (дословно из narrative.md §3) → 8 архетипов
                                    course_viz с обязательными подписями §Т.2; детекторы мутантов.
  VIS-62  контентный/структурный   backticked-имена API/архетипов ⊆ course_viz.__all__ и все 16;
                                    пути скилла существуют; --lesson в figures/build.py; ID VIS-6/9/10/
                                    16/18/19/20 в скилле и репозитории; «модель картинки не видит» в §5.
  VIS-63  структурный (fast)       границы диффа START..<закрывающий> с унаследованными BASE..START;
                                    детекторы списков и синтетической истории; 10 строк ALLOWED_RX.

Числа/имена — из файлов/кода; course_viz импортируется для сверки __all__.
"""
import re
import subprocess
from pathlib import Path

import pytest

from exec_helpers import ROOT

SKILL = ROOT / ".dsh" / "skills" / "visual-design" / "SKILL.md"
NARRATIVE = ROOT / "reviews" / "visual-style" / "narrative.md"
ASSETS_DIR = ROOT / "dsh" / "plugins" / "course-pipeline" / "assets"
ROLE_ASSETS = (
    ASSETS_DIR / "architect.md",
    ASSETS_DIR / "coder.md",
    ASSETS_DIR / "reviewer.md",
)
PLUGIN_INDEX = ROOT / "dsh" / "plugins" / "course-pipeline" / "index.js"
PLUGIN_SKILL_MD = ASSETS_DIR / "skill.md"
CLAUDE_MD = ROOT / "CLAUDE.md"
DSH_README = ROOT / "dsh" / "README.md"
PLUGIN_README = ROOT / "dsh" / "plugins" / "course-pipeline" / "README.md"
ENV01_PY = ROOT / "tests" / "test_ENV01.py"

ARCHETYPES = (
    "two_bells", "power_curve", "design_plane", "aa_barometer",
    "trajectory_boundary", "forest", "effect_ci", "funnel",
)
CORE_FUNCS = (
    "setup", "fig", "color", "title_takeaway", "stamp_assumption",
    "log_axis", "legend_outside", "save_pair",
)
API16 = CORE_FUNCS + ARCHETYPES

H2_HEADINGS = [
    "1. Когда загружать",
    "2. Принципы",
    "3. Каталог «мотив → архетип → обязательные подписи»",
    "4. Паттерн графической ячейки",
    "5. Чек-лист инвариантами, а не на глаз",
    "6. Чего не делать",
]

HEX_LITERAL_RX = re.compile(r"#[0-9a-fA-F]{6}")
VIS_TOKEN_RX = re.compile(r"(?<![A-Za-z])VIS(?![A-Za-z])", re.I)
# Не API, а роли/значения/параметры/пути/помощники тестов, которые скилл вправе называть в backticks.
NON_API_IDENTIFIERS = frozenset({
    "course_viz", "h0", "h1", "target", "neutral", "light", "dark", "accent",
    "id", "nominal", "vis6_problems",
})

REQUIRED_SIGNS = {
    "two_bells": ("title_takeaway", "stamp_assumption", "legend_outside", "θ", "плотность"),
    "power_curve": ("title_takeaway", "legend_outside", "log_axis", "мощность"),
    "design_plane": ("title_takeaway", "stamp_assumption", "colorbar", "MDE"),
    "aa_barometer": ("title_takeaway", "stamp_assumption", "доля ложных срабатываний"),
    "trajectory_boundary": ("title_takeaway", "stamp_assumption", "доля данных"),
    "funnel": ("title_takeaway", "stamp_assumption", "SE"),
    "effect_ci": ("title_takeaway", "legend_outside", "эффект", "интервал, не p"),
    "forest": ("title_takeaway", "legend_outside", "эффект"),
}

SKILL_PATHS = (
    "course_viz/",
    "design/tokens.json",
    "figures/build.py",
    "figures/viz/demo.ipynb",
    "figures/viz/preview.html",
    "reports/viz-figures.json",
    "tests/test_VIS02b.py",
    "tests/test_VIS03.py",
    "tests/test_VIZ_figures.py",
    "tests/test_VIS06.py",
)
REPO_IDS = ("VIS-6", "VIS-9", "VIS-10", "VIS-16", "VIS-18", "VIS-19", "VIS-20")


def _read(path):
    return Path(path).read_text(encoding="utf-8")


# ---------------------------------------------------------------- VIS-12: скилл и frontmatter

def skill_frontmatter_problems(text):
    """VIS-12: первый блок ---…---, name: visual-design, непустой description с VIS и фигур/графическ,
    в теле — course_viz."""
    problems = []
    if not text.strip():
        return ["SKILL.md пуст"]
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n", text, re.S)
    if not m:
        return ["нет YAML-frontmatter (первый блок ---…---)"]
    fm = m.group(1)
    if not re.search(r"^name:\s*visual-design\s*$", fm, re.M):
        problems.append("frontmatter: нет name: visual-design")
    dm = re.search(r"^description:\s*(.*)$", fm, re.M)
    desc = dm.group(1).strip() if dm else ""
    if not desc:
        problems.append("frontmatter: пустой description")
    else:
        if "VIS" not in desc:
            problems.append("frontmatter: description без «VIS»")
        if not re.search(r"фигур|графическ", desc, re.I):
            problems.append("frontmatter: description без «фигур/графическ»")
    body = text[m.end():]
    if "course_viz" not in body:
        problems.append("тело не содержит course_viz")
    return problems


def test_inv_vis12_skill_structure():
    """VIS-12: SKILL.md существует, непуст, frontmatter и course_viz в теле."""
    assert SKILL.is_file(), "нет .dsh/skills/visual-design/SKILL.md"
    text = _read(SKILL)
    assert text.strip(), "SKILL.md пуст"
    assert skill_frontmatter_problems(text) == [], skill_frontmatter_problems(text)


def test_inv_vis12_detector_mutants():
    """VIS-12, детектор: нет frontmatter / пустой description / нет course_viz → проблема."""
    good = _read(SKILL)
    assert skill_frontmatter_problems(good) == []
    no_fm = re.sub(r"^---.*?---\r?\n", "", good, count=1, flags=re.S)
    assert any("frontmatter" in p for p in skill_frontmatter_problems(no_fm))
    empty_desc = re.sub(r"^description:.*$", "description:", good, count=1, flags=re.M)
    assert any("description" in p for p in skill_frontmatter_problems(empty_desc))
    no_cv = good.replace("course_viz", "course_visual")
    assert any("course_viz" in p for p in skill_frontmatter_problems(no_cv))


# ---------------------------------------------------------------- VIS-13: роли и ассеты

def roles_problems(asset_texts, index_text, plugin_skill_text):
    """VIS-13: у трёх ролей путь скилла и в том же абзаце VIS/графическ; index.js читает ассеты;
    skill.md плагина упоминает visual-design."""
    problems = []
    for name in ("architect.md", "coder.md", "reviewer.md"):
        text = asset_texts.get(name, "")
        path = ".dsh/skills/visual-design/SKILL.md"
        paragraphs = re.split(r"\n\s*\n", text)
        hits = [p for p in paragraphs if path in p]
        if not hits:
            problems.append(f"{name}: нет пути {path}")
            continue
        if not any(VIS_TOKEN_RX.search(p) and ("графическ" in p.lower()) for p in hits):
            problems.append(f"{name}: VIS и «графическ» не в одном абзаце с путём скилла")
    for name in ("architect.md", "coder.md", "reviewer.md"):
        if f"asset('{name}')" not in index_text:
            problems.append(f"index.js: нет asset('{name}')")
    if "visual-design" not in plugin_skill_text:
        problems.append("assets/skill.md: нет visual-design")
    return problems


def test_inv_vis13_roles_connected_to_skill():
    """VIS-13: три ассета ролей, index.js и assets/skill.md подключены к visual-design."""
    for path in ROLE_ASSETS:
        assert path.is_file(), f"нет {path.relative_to(ROOT)}"
    texts = {path.name: _read(path) for path in ROLE_ASSETS}
    problems = roles_problems(texts, _read(PLUGIN_INDEX), _read(PLUGIN_SKILL_MD))
    assert problems == [], problems


def test_inv_vis13_detector_mutants():
    """VIS-13, детектор: убрать упоминание скилла из ассета / VIS или «графическ» / asset(...) / skill.md → проблема."""
    texts = {path.name: _read(path) for path in ROLE_ASSETS}
    index_text = _read(PLUGIN_INDEX)
    skill_text = _read(PLUGIN_SKILL_MD)
    assert roles_problems(texts, index_text, skill_text) == []
    for name in ("architect.md", "coder.md", "reviewer.md"):
        broken = dict(texts)
        broken[name] = "\n".join(
            ln for ln in broken[name].splitlines()
            if "visual-design/SKILL.md" not in ln
        )
        assert any(name in p for p in roles_problems(broken, index_text, skill_text)), name
    name = "coder.md"
    no_vis = dict(texts)
    no_vis[name] = re.sub(r"VIS-\*|VIS(?=\s)", "задач", no_vis[name])
    assert any(name in p for p in roles_problems(no_vis, index_text, skill_text))
    no_graph = dict(texts)
    no_graph[name] = no_graph[name].replace("графической", "задачной")
    assert any(name in p for p in roles_problems(no_graph, index_text, skill_text))
    assert any("index.js" in p for p in roles_problems(
        texts, index_text.replace("asset('coder.md')", "asset('coder2.md')"), skill_text))
    assert any("skill.md" in p for p in roles_problems(
        texts, index_text, skill_text.replace("visual-design", "design")))


# ---------------------------------------------------------------- VIS-14: CLAUDE.md и README

def doc_list_problems(claude_text, dsh_readme_text, plugin_readme_text):
    """VIS-14: §9 — строка .dsh/skills/visual-design/ и абзац для трёх ролей; §4 — «визуальн»;
    dsh/README.md — путь скилла; README плагина — visual-design."""
    problems = []
    m9 = re.search(r"^## 9\..*?(?=^## 10\.)", claude_text, re.S | re.M)
    if not m9:
        problems.append("CLAUDE.md: нет §9")
    else:
        sec9 = m9.group(0)
        if not re.search(r"^\|\s*`\.dsh/skills/visual-design/`\s*\|", sec9, re.M):
            problems.append("CLAUDE.md §9: нет строки таблицы с `.dsh/skills/visual-design/`")
        paras = [p for p in re.split(r"\n\s*\n", sec9)
                 if "visual-design" in p and not p.strip().startswith("|")]
        ok = any(all(k in p.lower() for k in
                     ("архитектор", "кодер", "ревьюер", "visual-design", "графическ"))
                 and VIS_TOKEN_RX.search(p) for p in paras)
        if not ok:
            problems.append("CLAUDE.md §9: нет абзаца об обязательных скиллах (роли, VIS/графические ячейки)")
    m4 = re.search(r"^## 4\..*?(?=^## 5\.)", claude_text, re.S | re.M)
    if not m4:
        problems.append("CLAUDE.md: нет §4")
    elif not re.search(r"^\|\s*`\.dsh/skills/`\s*\|[^\n]*визуальн", m4.group(0), re.M | re.I):
        problems.append("CLAUDE.md §4: строка `.dsh/skills/` без «визуальн»")
    if ".dsh/skills/visual-design/" not in dsh_readme_text:
        problems.append("dsh/README.md: нет `.dsh/skills/visual-design/`")
    if "visual-design" not in plugin_readme_text:
        problems.append("README плагина: нет visual-design")
    return problems


def test_inv_vis14_docs_list_visual_design():
    """VIS-14: CLAUDE.md §9/§4, dsh/README.md и README плагина перечисляют visual-design."""
    problems = doc_list_problems(_read(CLAUDE_MD), _read(DSH_README), _read(PLUGIN_README))
    assert problems == [], problems


def test_inv_vis14_detector_mutants():
    """VIS-14, детектор: убрать строку из §9 / «визуальн» из §4 / visual-design из README → проблема."""
    claude = _read(CLAUDE_MD)
    dsh_readme = _read(DSH_README)
    plugin_readme = _read(PLUGIN_README)
    assert doc_list_problems(claude, dsh_readme, plugin_readme) == []
    row = r"| `.dsh/skills/visual-design/` | Визуальный язык фигур: архетипы, подписи, обе темы, инварианты |"
    assert row in claude
    assert any("§9" in p for p in doc_list_problems(
        claude.replace(row + "\n", ""), dsh_readme, plugin_readme))
    assert any("§4" in p for p in doc_list_problems(
        claude.replace("визуальный дизайн фигур", "дизайн фигур"), dsh_readme, plugin_readme))
    assert any("dsh/README" in p for p in doc_list_problems(
        claude, dsh_readme.replace("visual-design", "design"), plugin_readme))
    assert any("плагина" in p for p in doc_list_problems(
        claude, dsh_readme, plugin_readme.replace("visual-design", "design")))


def _claude_h2_sections(text):
    """CLAUDE.md: преамбула и H2-секции (заголовок → тело)."""
    parts = re.split(r"(?m)^(## .*)$", text)
    sections = {"__preamble__": parts[0]}
    for i in range(1, len(parts), 2):
        sections[parts[i].strip()] = parts[i + 1]
    return sections


def claude_scope_problems(before, after):
    """VIS-14: измениться могут только §4 и §9; прочие секции и преамбула — байт-в-байт."""
    problems = []
    b = _claude_h2_sections(before)
    a = _claude_h2_sections(after)
    for heading in sorted(set(b) | set(a)):
        if heading.startswith("## 4.") or heading.startswith("## 9."):
            continue
        if heading not in b or heading not in a:
            problems.append(f"CLAUDE.md: секция «{heading}» добавлена или удалена")
        elif b[heading] != a[heading]:
            problems.append(f"CLAUDE.md: изменена секция вне §4/§9: «{heading}»")
    return problems


def test_inv_vis14_claude_diff_only_sections_4_and_9():
    """VIS-14: в диффе BASE..<закрывающий> CLAUDE.md изменены только §4/§9 (§8 — тест Q05 — не задет);
    детектор: правка §8 ловится, правка §4/§9 разрешена."""
    start = _start_commit()
    end = _closing_commit(start=start) if start else None
    before = _git("show", f"{BASE}:CLAUDE.md")
    after = _git("show", f"{end}:CLAUDE.md") if end else None
    if before is None or after is None:
        pytest.skip("нет git-объектов BASE/закрывающего коммита: объём правок CLAUDE.md не проверить")
    before = before.decode("utf-8")
    after = after.decode("utf-8")
    assert claude_scope_problems(before, after) == [], claude_scope_problems(before, after)
    assert _claude_h2_sections(before)["## 8. Тесты"] == _claude_h2_sections(after)["## 8. Тесты"]
    broken = after.replace(
        "- Тесты лежат в `tests/`, запускаются `pytest`.",
        "- Тесты лежат в `tests/`, запускаются `pytest` (мутант).")
    assert broken != after
    assert any("## 8. Тесты" in p for p in claude_scope_problems(before, broken))
    allowed = after.replace("визуальный дизайн фигур", "дизайн фигур")
    assert allowed != after
    assert claude_scope_problems(before, allowed) == []


# ---------------------------------------------------------------- VIS-60: разделы и токены

def _sections(text):
    parts = re.split(r"^## ", text, flags=re.M)
    headings = []
    sections = {}
    for part in parts[1:]:
        lines = part.splitlines()
        heading = lines[0].strip()
        headings.append(heading)
        sections[heading] = "\n".join(lines[1:])
    return headings, sections


SEC2_LITERALS = (
    "одна идея", "заголовок-вывод", "подписи осей", "без заглушек", "печать допущения",
    "обе темы", "13 px", "title_takeaway", "stamp_assumption", "log_axis",
    "legend_outside", "save_pair", "color(role)",
)
SEC4_LITERALS = (
    "import course_viz", "устойчив", "figures/build.py", "--lesson",
    "figures/runner.py", "save_pair",
)
SEC6_LITERALS = ("hex", "tool_files", "зависимост", "03/07/12/15", "п1–п2", "course_viz")


def skill_content_problems(text):
    """VIS-60: 6 дословных H2-разделов, обязательные токены §1/§2/§4/§6, нет hex-литералов."""
    problems = []
    headings, sections = _sections(text)
    if headings != H2_HEADINGS:
        problems.append(f"H2-разделы не совпадают со спекой: {headings}")
    sec = {h: sections.get(h, "").lower() for h in H2_HEADINGS}
    s1, s2, s4, s6 = (sec[h] for h in (H2_HEADINGS[0], H2_HEADINGS[1], H2_HEADINGS[3], H2_HEADINGS[5]))
    for token in ("vis", "графическ"):
        if token not in s1:
            problems.append(f"§1: нет «{token}»")
    for token in SEC2_LITERALS:
        if token not in s2:
            problems.append(f"§2: нет «{token}»")
    if not re.search(r"4[.,]5:1", s2):
        problems.append("§2: нет «4,5:1»")
    if not ("не считает" in s2 or "только рисует" in s2):
        problems.append("§2: нет «не считает»/«только рисует»")
    for token in SEC4_LITERALS:
        if token not in s4:
            problems.append(f"§4: нет «{token}»")
    for token in SEC6_LITERALS:
        if token not in s6:
            problems.append(f"§6: нет «{token}»")
    if HEX_LITERAL_RX.search(text):
        problems.append(f"hex-литерал в SKILL.md: {HEX_LITERAL_RX.search(text).group(0)}")
    return problems


def test_inv_vis60_sections_and_tokens():
    """VIS-60: 6 дословных H2-разделов; токены §1/§2/§4/§6; нет #[0-9a-fA-F]{6}."""
    text = _read(SKILL)
    assert skill_content_problems(text) == [], skill_content_problems(text)


def test_inv_vis60_detector_mutants():
    """VIS-60, детектор: убрать обязательный токен/раздел или добавить hex-литерал → проблема."""
    good = _read(SKILL)
    assert skill_content_problems(good) == []
    for needle, part in (
        ("одна идея", "§2"),
        ("title_takeaway", "§2"),
        ("import course_viz", "§4"),
        ("TOOL_FILES", "§6"),
        ("03/07/12/15", "§6"),
    ):
        broken = re.sub(re.escape(needle), "убрано", good, flags=re.I)
        assert any(part in p for p in skill_content_problems(broken)), needle
    no_h2 = good.replace("## 6. Чего не делать", "## 6. Чего не делать (мутант)")
    assert any("H2" in p for p in skill_content_problems(no_h2))
    with_hex = good + "\nцвет `#AABBCC`\n"
    assert any("hex" in p for p in skill_content_problems(with_hex))


# ---------------------------------------------------------------- VIS-61: каталог 12 → 8

def narrative_motives():
    """12 дословных жирных названий мотивов из narrative.md §3 (строки 92–107)."""
    lines = _read(NARRATIVE).splitlines()
    return re.findall(r"\*\*([^*]+)\*\*", "\n".join(lines[91:107]))


def catalog_rows(text):
    """Строки таблицы §3: [№, Мотив, Архетип, Обязательные подписи]."""
    _, sections = _sections(text)
    sec3 = sections.get(H2_HEADINGS[2], "")
    rows = []
    for line in sec3.splitlines():
        s = line.strip()
        if not (s.startswith("|") and s.endswith("|")):
            continue
        cells = [c.strip() for c in s[1:-1].split("|")]
        if len(cells) != 4:
            continue
        if cells[0] == "№" or set(cells[0]) <= set("-: "):
            continue
        rows.append(cells)
    return rows


def catalog_problems(skill_text):
    """VIS-61: 12 строк 1–12; мотивы дословно; архетипы — только 8 имён course_viz (все есть);
    обязательные подписи строк с архетипом — токены §Т.2."""
    problems = []
    expected = narrative_motives()
    if len(expected) != 12:
        problems.append(f"narrative.md §3: ожидалось 12 мотивов, найдено {len(expected)}")
    rows = catalog_rows(skill_text)
    if len(rows) != 12:
        problems.append(f"§3: ожидалось 12 строк каталога, найдено {len(rows)}")
        return problems
    seen = set()
    for i, row in enumerate(rows, start=1):
        number, motive, arch_cell, signs = row
        if number != str(i):
            problems.append(f"§3 строка {i}: номер «{number}»")
        if i <= len(expected) and motive != expected[i - 1]:
            problems.append(f"§3 строка {i}: мотив «{motive}» ≠ «{expected[i - 1]}»")
        archs = re.findall(r"`([^`]+)`", arch_cell)
        for arch in archs:
            if arch not in ARCHETYPES:
                problems.append(f"§3 строка {i}: архетип «{arch}» не из course_viz")
            seen.add(arch)
        if i in (8, 10, 12) and archs:
            problems.append(f"§3 строка {i}: архетипа v1 нет, а колонка содержит {archs}")
        if i in (8, 10) and arch_cell.strip() != "—":
            problems.append(f"§3 строка {i}: архетипа v1 нет, в колонке «Архетип» должно быть «—»")
        if i == 12:
            if "сквозной" not in arch_cell:
                problems.append("§3 строка 12: нет пометки «сквозной»")
            if not arch_cell.strip().startswith("—"):
                problems.append("§3 строка 12: в колонке «Архетип» должно быть «— (сквозной)»")
        low = signs.lower()
        for arch in archs:
            for token in REQUIRED_SIGNS.get(arch, ()):
                if token.lower() not in low:
                    problems.append(f"§3 строка {i} ({arch}): нет подписи «{token}»")
    missing = sorted(set(ARCHETYPES) - seen)
    if missing:
        problems.append(f"§3: не использованы архетипы {missing}")
    return problems


def test_inv_vis61_catalog_12_motives_to_8_archetypes():
    """VIS-61: 12 мотивов дословно из narrative.md §3 → 8 архетипов × обязательные подписи."""
    problems = catalog_problems(_read(SKILL))
    assert problems == [], problems


def test_inv_vis61_detector_mutants():
    """VIS-61, детектор: убрать строку/мотив/архетип/токен подписи/добавить чужой архетип → проблема."""
    good = _read(SKILL)
    assert catalog_problems(good) == []
    lines = good.splitlines()
    no_row = "\n".join(ln for ln in lines if not ln.startswith("| 12 |"))
    assert any("12" in p for p in catalog_problems(no_row))
    bad_motive = good.replace("Два распределения H0/H1 и зона перекрытия", "Другое распределение")
    assert any("мотив" in p for p in catalog_problems(bad_motive))
    no_arch = good.replace("`power_curve`, `design_plane`", "`power_curve`")
    assert any("design_plane" in p for p in catalog_problems(no_arch))
    no_token = good.replace("colorbar", "подпись")
    assert any("colorbar" in p for p in catalog_problems(no_token))
    fake = re.sub(r"^\| 8 \| (.*?) \| — \|", r"| 8 | \1 | `fake_arch` |", good, count=1, flags=re.M)
    assert any("fake_arch" in p for p in catalog_problems(fake))
    no_dash = re.sub(r"^(\| 8 \| [^|]* \|) — \|", r"\1 нет |", good, count=1, flags=re.M)
    assert no_dash != good
    assert any("строка 8" in p for p in catalog_problems(no_dash))


# ---------------------------------------------------------------- VIS-62: API, пути, ID

def api_path_problems(skill_text, all_names, repo_texts):
    """VIS-62: backticked-имена API/архетипов ⊆ course_viz.__all__ и все 16; пути существуют и
    упомянуты; --lesson в figures/build.py; ID VIS-6/9/10/16/18/19/20 в скилле и репозитории;
    «модель картинки не видит» в §5."""
    problems = []
    all_set = set(all_names)
    for name in API16:
        if name not in all_set:
            problems.append(f"`{name}` отсутствует в course_viz.__all__")
        if not re.search(r"`" + re.escape(name) + r"(?:\([^`]*\))?`", skill_text):
            problems.append(f"скилл не называет API `{name}`")
    for m in re.finditer(r"`([^`\n]+)`", skill_text):
        token = m.group(1).strip()
        cm = re.match(r"^([a-z_][a-z0-9_]*)(?:\([^`]*\))?$", token)
        if not cm:
            continue
        base = cm.group(1)
        if base in NON_API_IDENTIFIERS:
            continue
        if base not in all_set:
            problems.append(f"backticked имя `{base}` не из course_viz.__all__")
    for rel in SKILL_PATHS:
        if rel not in skill_text:
            problems.append(f"скилл не упоминает путь {rel}")
        if not (ROOT / rel).exists():
            problems.append(f"путь не существует: {rel}")
    if "--lesson" not in _read(ROOT / "figures" / "build.py"):
        problems.append("figures/build.py не содержит --lesson")
    for vid in REPO_IDS:
        if not re.search(r"\b" + re.escape(vid) + r"\b", skill_text):
            problems.append(f"скилл не упоминает ID {vid}")
        if not any(re.search(r"\b" + re.escape(vid) + r"\b", t) for t in repo_texts):
            problems.append(f"ID {vid} не найден в бэклоге/спеках")
    _, sections = _sections(skill_text)
    if "модель картинки не видит" not in sections.get(H2_HEADINGS[4], "").lower():
        problems.append("§5: нет фразы «модель картинки не видит»")
    return problems


def test_inv_vis62_api_paths_ids():
    """VIS-62: API ⊆ course_viz.__all__, все 16; пути/ID/--lesson/фраза §5 на месте."""
    import course_viz

    repo_texts = [_read(ROOT / "IMPROVEMENT-BACKLOG.md")]
    repo_texts += [_read(p) for p in sorted((ROOT / "specs").glob("*.md"))]
    problems = api_path_problems(_read(SKILL), course_viz.__all__, repo_texts)
    assert problems == [], problems


def test_inv_vis62_detector_mutants():
    """VIS-62, детектор: подменить путь/имя на несуществующее / убрать ID → проблема."""
    import course_viz

    good = _read(SKILL)
    repo_texts = [_read(ROOT / "IMPROVEMENT-BACKLOG.md")]
    repo_texts += [_read(p) for p in sorted((ROOT / "specs").glob("*.md"))]
    assert api_path_problems(good, course_viz.__all__, repo_texts) == []
    bad_path = good.replace("figures/build.py", "figures/buil1d.py")
    assert any("figures/build.py" in p for p in api_path_problems(bad_path, course_viz.__all__, repo_texts))
    bad_name = good.replace("`two_bells`", "`two_bellz`")
    assert any("two_bells" in p or "two_bellz" in p
               for p in api_path_problems(bad_name, course_viz.__all__, repo_texts))
    fake_name = good + "\n`fake_arch`\n"
    assert any("fake_arch" in p for p in api_path_problems(fake_name, course_viz.__all__, repo_texts))
    no_id = good.replace("VIS-19", "VIS-99")
    assert any("VIS-19" in p for p in api_path_problems(no_id, course_viz.__all__, repo_texts))


# ---------------------------------------------------------------- VIS-63: границы диффа

BASE = "15f7c63"          # закрывающий коммит VIS-03 (specs/VIS-04.md, §Статус)
INHERITED_ALLOWED = frozenset({
    "specs/VIS-04.md", "tests/test_ENV01.py", "IMPROVEMENT-BACKLOG.md", "docs/PROGRESS.md",
})
ALLOWED_RX = [
    r"^\.dsh/skills/visual-design/SKILL\.md$",
    r"^specs/VIS-04\.md$",
    r"^tests/test_VIS04\.py$",
    r"^tests/test_ENV01\.py$",
    r"^tests/README\.md$",
    r"^CLAUDE\.md$",
    r"^dsh/README\.md$",
    r"^dsh/plugins/course-pipeline/README\.md$",
    r"^dsh/plugins/course-pipeline/assets/(architect|coder|reviewer)\.md$",
    r"^dsh/plugins/course-pipeline/assets/skill\.md$",
    r"^reports/(coder|tester|reviewer)-VIS-04\.md$",
    r"^reports/cycles/VIS-04-.*\.json$",
]
FORBIDDEN_RX = [
    r"^1\. Дизайн и анализ экспериментов/",
    r"^course_viz/",
    r"^figures/",
    r"^design/",
    r"^env/",
    r"^site/",
    r"^docs/decisions/",
    r"^README\.md$",
    r"^SKILLS\.md$",
    r"^docs/PIPELINE\.md$",
    r"^docs/HANDOFF\.md$",
    r"^IMPROVEMENT-BACKLOG\.md$",
    r"^docs/PROGRESS\.md$",
    r"^tests/test_VIS01\.py$",
    r"^tests/test_VIS02b\.py$",
    r"^tests/test_VIS03\.py$",
    r"^tests/test_VIZ_figures\.py$",
    r"^tests/test_VIS06\.py$",
    r"^tests/viz-figures-config\.json$",
    r"^tests/fixtures/viz-figures-.*\.json$",
    r"^reports/viz-figures\.json$",
    r"^dsh/plugins/course-pipeline/(index\.js|assets/cycle\.js|cordis\.patch\.yml|package\.json)$",
    r"^dsh/plugins/course-pipeline/assets/tester\.md$",
]
ALLOWED_RX_10 = [
    r'    r"^\.dsh/skills/visual-design/SKILL\.md$",',
    r'    r"^specs/VIS-04\.md$",',
    r'    r"^tests/test_VIS04\.py$",',
    r'    r"^CLAUDE\.md$",',
    r'    r"^dsh/README\.md$",',
    r'    r"^dsh/plugins/course-pipeline/README\.md$",',
    r'    r"^dsh/plugins/course-pipeline/assets/(architect|coder|reviewer)\.md$",',
    r'    r"^dsh/plugins/course-pipeline/assets/skill\.md$",',
    r'    r"^reports/(coder|tester|reviewer)-VIS-04\.md$",',
    r'    r"^reports/cycles/VIS-04-.*\.json$",',
]


def _git(*args, cwd=ROOT):
    try:
        r = subprocess.run(["git", *args], cwd=cwd, capture_output=True)
    except OSError:
        return None
    return r.stdout if r.returncode == 0 else None


def _paths(base, end=None, cwd=ROOT):
    if end is not None:
        out = _git("diff", "--name-only", base, end, cwd=cwd)
        if out is None:
            return None
        return [ln for ln in out.decode("utf-8").splitlines() if ln]
    diff = _git("diff", "--name-only", base, cwd=cwd)
    untracked = _git("ls-files", "--others", "--exclude-standard", cwd=cwd)
    if diff is None or untracked is None:
        return None
    return sorted(set(
        [ln for ln in diff.decode("utf-8").splitlines() if ln]
        + [ln for ln in untracked.decode("utf-8").splitlines() if ln]
    ))


def _start_commit(cwd=ROOT, base=BASE):
    """Первый коммит после BASE, добавивший specs/VIS-04.md."""
    out = _git("log", "--format=%H", "--reverse", f"{base}..HEAD", "--", "specs/VIS-04.md", cwd=cwd)
    if out is None:
        return None
    lines = [ln.strip() for ln in out.decode("utf-8").splitlines() if ln.strip()]
    return lines[0] if lines else None


def _closing_commit(cwd=ROOT, start=None):
    """Первый коммит после START, добавивший tests/test_VIS04.py; до коммита — None."""
    if start is None:
        start = _start_commit(cwd=cwd)
    if start is None:
        return None
    out = _git("log", "--format=%H", "--reverse", f"{start}..HEAD", "--", "tests/test_VIS04.py", cwd=cwd)
    if out is None:
        return None
    lines = [ln.strip() for ln in out.decode("utf-8").splitlines() if ln.strip()]
    return lines[0] if lines else None


def _task_paths(cwd=ROOT, base=BASE):
    start = _start_commit(cwd=cwd, base=base)
    if start is None:
        return None
    end = _closing_commit(cwd=cwd, start=start)
    return _paths(start, end, cwd=cwd) if end else _paths(start, cwd=cwd)


def outside_allowed(paths):
    return [p for p in paths if not any(re.match(rx, p) for rx in ALLOWED_RX)]


def in_forbidden(paths):
    return [p for p in paths if any(re.search(rx, p) for rx in FORBIDDEN_RX)]


def test_inv_vis63_boundary_task_diff_within_allowed_and_no_forbidden():
    """VIS-63: дифф START..<закрывающий> ⊆ разрешённых путей, «Не входит» нет; унаследованные
    BASE..START ⊆ 4 файлам; полный BASE..<закрывающий> = inherited ∪ task."""
    start = _start_commit()
    if start is None:
        pytest.skip("нет git-объектов для диффа VIS-04")
    task = _task_paths()
    if task is None:
        pytest.skip("нет git-объектов для диффа VIS-04")
    assert task, "дифф VIS-04 пуст — граничный тест не проверил бы ничего"
    assert outside_allowed(task) == [], f"вне разрешённых путей: {outside_allowed(task)}"
    assert in_forbidden(task) == [], f"пути из «Не входит»: {in_forbidden(task)}"
    end = _closing_commit(start=start)
    inherited = _paths(BASE, start)
    full = _paths(BASE, end) if end else _paths(BASE)
    if inherited is None or full is None:
        pytest.skip("нет git-объектов BASE..START (унаследованные пути)")
    assert set(inherited) <= set(INHERITED_ALLOWED), sorted(set(inherited) - set(INHERITED_ALLOWED))
    assert set(full) == set(inherited) | set(task), sorted(set(full) ^ (set(inherited) | set(task)))
    beyond = [p for p in full if p not in set(inherited)]
    assert outside_allowed(beyond) == [], f"вне разрешённых путей: {outside_allowed(beyond)}"
    assert in_forbidden(beyond) == [], f"пути из «Не входит»: {in_forbidden(beyond)}"


def test_inv_vis63_boundary_detectors_lists():
    """VIS-63, детектор списков: разрешённые пути проходят; корпус, course_viz, figures, design/env/site,
    ADR, README/SKILLS/PIPELINE/HANDOFF, бэклог/PROGRESS, тесты-стражи, код плагина, tester.md — нарушение."""
    allowed = [
        ".dsh/skills/visual-design/SKILL.md", "specs/VIS-04.md", "tests/test_VIS04.py",
        "tests/test_ENV01.py", "tests/README.md", "CLAUDE.md", "dsh/README.md",
        "dsh/plugins/course-pipeline/README.md",
        "dsh/plugins/course-pipeline/assets/architect.md",
        "dsh/plugins/course-pipeline/assets/coder.md",
        "dsh/plugins/course-pipeline/assets/reviewer.md",
        "dsh/plugins/course-pipeline/assets/skill.md",
        "reports/coder-VIS-04.md", "reports/tester-VIS-04.md", "reports/reviewer-VIS-04.md",
        "reports/cycles/VIS-04-round-1.json",
    ]
    assert outside_allowed(allowed) == []
    assert in_forbidden(allowed) == []
    banned = [
        "1. Дизайн и анализ экспериментов/06. X/lecture.ipynb",
        "course_viz/core.py", "course_viz/archetypes.py", "figures/build.py",
        "figures/runner.py", "figures/l06/manifest.json", "figures/viz/preview.html",
        "design/tokens.json", "env/css/app.css", "site/build_site.py",
        "docs/decisions/0047-visual-language.md", "README.md", "SKILLS.md",
        "docs/PIPELINE.md", "docs/HANDOFF.md", "IMPROVEMENT-BACKLOG.md", "docs/PROGRESS.md",
        "tests/test_VIS01.py", "tests/test_VIS02b.py", "tests/test_VIS03.py",
        "tests/test_VIZ_figures.py", "tests/test_VIS06.py",
        "tests/viz-figures-config.json", "tests/fixtures/viz-figures-baseline.json",
        "reports/viz-figures.json",
        "dsh/plugins/course-pipeline/index.js",
        "dsh/plugins/course-pipeline/assets/cycle.js",
        "dsh/plugins/course-pipeline/cordis.patch.yml",
        "dsh/plugins/course-pipeline/package.json",
        "dsh/plugins/course-pipeline/assets/tester.md",
    ]
    for path in banned:
        assert in_forbidden([path]), path
        assert outside_allowed([path]), path


def _synthetic_repo(tmp_path, commits):
    repo = tmp_path / "repo"
    repo.mkdir(parents=True)
    if _git("init", "-q", cwd=repo) is None:
        pytest.skip("в окружении нет git: синтетическая история для детектора невозможна")
    shas = []
    for msg, rels in commits:
        for rel in rels:
            path = repo / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(msg + "\n", encoding="utf-8")
        ok = _git("add", "-A", cwd=repo) is not None
        ok = ok and _git("-c", "user.name=vis04", "-c", "user.email=vis04@example.com",
                         "commit", "-q", "-m", msg, cwd=repo) is not None
        head = _git("rev-parse", "HEAD", cwd=repo) if ok else None
        sha = head.decode("ascii").strip() if head else None
        assert sha and sha not in shas, f"синтетический коммит «{msg}» не создан"
        shas.append(sha)
    return repo, shas


def test_inv_vis63_boundary_detector_synthetic_history(tmp_path):
    """VIS-63, детектор на синтетической истории: правка после закрывающего коммита не входит в дифф
    задачи; запрещённый путь внутри задачи ловится; путь вне списка — outside_allowed."""
    repo, (base, start, task, _) = _synthetic_repo(tmp_path / "later", [
        ("base", ["README.md"]),
        ("spec", ["specs/VIS-04.md", "IMPROVEMENT-BACKLOG.md", "docs/PROGRESS.md", "tests/test_ENV01.py"]),
        ("task", ["tests/test_VIS04.py", "CLAUDE.md"]),
        ("later", ["figures/palette.py"])])
    assert _start_commit(base=base, cwd=repo) == start
    paths = _paths(start, task, cwd=repo)
    assert paths == ["CLAUDE.md", "tests/test_VIS04.py"], paths
    assert outside_allowed(paths) == [] and in_forbidden(paths) == []
    assert "figures/palette.py" in _paths(start, "HEAD", cwd=repo)
    assert in_forbidden(_paths(start, "HEAD", cwd=repo)) == ["figures/palette.py"]
    repo, (base, start, task, _) = _synthetic_repo(tmp_path / "mutant", [
        ("base", ["README.md"]),
        ("spec", ["specs/VIS-04.md"]),
        ("task", ["tests/test_VIS04.py", "dsh/plugins/course-pipeline/assets/tester.md"]),
        ("later", ["tests/test_B05.py"])])
    mutant = _paths(start, task, cwd=repo)
    assert in_forbidden(mutant) == ["dsh/plugins/course-pipeline/assets/tester.md"]
    assert outside_allowed(mutant) == ["dsh/plugins/course-pipeline/assets/tester.md"]


def test_inv_vis63_boundary_closing_commit_freezes_end(tmp_path):
    """VIS-63, детектор заморозки: закрывающий коммит — первый, добавивший tests/test_VIS04.py; правки
    после него не входят в дифф задачи; мутант внутри диапазона ловится."""
    repo, (base, start, task, _) = _synthetic_repo(tmp_path / "frozen", [
        ("base", ["README.md"]),
        ("spec", ["specs/VIS-04.md"]),
        ("task", ["tests/test_VIS04.py", "CLAUDE.md"]),
        ("later", ["tests/test_VIS04.py", "figures/palette.py"])])
    assert _closing_commit(cwd=repo, start=start) == task
    paths = _task_paths(cwd=repo, base=base)
    assert paths == ["CLAUDE.md", "tests/test_VIS04.py"], paths
    assert outside_allowed(paths) == [] and in_forbidden(paths) == []
    repo, (base, start, task, _) = _synthetic_repo(tmp_path / "mutant", [
        ("base", ["README.md"]),
        ("spec", ["specs/VIS-04.md"]),
        ("task", ["tests/test_VIS04.py", "figures/l06/manifest.json"]),
        ("later", ["tests/test_B05.py"])])
    assert _closing_commit(cwd=repo, start=start) == task
    assert in_forbidden(_task_paths(cwd=repo, base=base)) == ["figures/l06/manifest.json"]


def test_inv_vis63_boundary_inherited_spec_commit_accounted(tmp_path):
    """VIS-63, детектор учёта унаследованных путей: BASE..START ⊆ 4 файлам и в дифф задачи не входит;
    полный дифф base..task = inherited ∪ task; мутант — запрещённый путь внутри задачи — ловится."""
    repo, (base, start, task, _) = _synthetic_repo(tmp_path / "inherited", [
        ("base", ["README.md"]),
        ("spec", ["IMPROVEMENT-BACKLOG.md", "docs/PROGRESS.md", "specs/VIS-04.md", "tests/test_ENV01.py"]),
        ("task", ["tests/test_VIS04.py", ".dsh/skills/visual-design/SKILL.md"]),
        ("later", ["figures/palette.py"])])
    inherited = _paths(base, start, cwd=repo)
    assert set(inherited) == set(INHERITED_ALLOWED), inherited
    task_paths = _paths(start, task, cwd=repo)
    assert task_paths == [".dsh/skills/visual-design/SKILL.md", "tests/test_VIS04.py"], task_paths
    full = _paths(base, task, cwd=repo)
    assert set(full) == set(inherited) | set(task_paths)
    assert [p for p in full if p not in set(inherited)] == task_paths
    assert in_forbidden(inherited) == ["IMPROVEMENT-BACKLOG.md", "docs/PROGRESS.md"]
    assert outside_allowed(task_paths) == [] and in_forbidden(task_paths) == []
    mutant = _paths(start, "HEAD", cwd=repo)
    assert in_forbidden(mutant) == ["figures/palette.py"]
    assert "figures/palette.py" not in full


def test_inv_vis63_env01_allowed_rx_has_10_vis04_lines():
    """VIS-63: в tests/test_ENV01.py — все 10 строк ALLOWED_RX для VIS-04 из спеки."""
    text = _read(ENV01_PY)
    missing = [line for line in ALLOWED_RX_10 if line not in text]
    assert missing == [], missing


def test_inv_vis63_env01_allowed_rx_detector():
    """VIS-63, детектор: убрать строку ALLOWED_RX → проблема."""
    text = _read(ENV01_PY)
    broken = text.replace(ALLOWED_RX_10[0] + "\n", "")
    missing = [line for line in ALLOWED_RX_10 if line not in broken]
    assert missing == [ALLOWED_RX_10[0]]
