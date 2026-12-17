"""ENV-53 — CI и Pages собирают сайт из репозитория читки; README кита описывает export/verify/публикацию.

Постановка — задача ведущего ENV-53 (переключение CI/Pages по specs/ENV-34e.md §D «CI/Pages переводится на клон
публичного репозитория», ADR 0044 п. 5); спеки-файла нет, инварианты закреплены здесь.

Инварианты:
  ENV-53-WF1  pages.yml клонирует публичный репозиторий читки (URL AITH-2027, --depth 1, main) без секретов
             (в файле нет `secrets.`), и каталог клона — это аргумент --reader сборки. Чекаут приватного
             источника — разреженный, только код стенда (site, env, practice-kit/kit: то, что читает
             build_site.py в режиме repo — ENV-163), и не содержит URL приватного источника в шаге клона.
  ENV-53-WF2  Сборка — ровно один вызов `python site/build_site.py --source repo --reader <dir>`; вызовов
             build_site.py без `--source repo` (сборка из исходников) и `--source source` в workflow нет;
             verify клона выполняется внутри build_site (режим repo).
  ENV-53-WF3  Публикация сохранена: configure-pages → upload-pages-artifact(site_out) → deploy-pages
             (needs: build), mkdocs build из site_build/mkdocs.yml; permissions contents: read,
             pages: write, id-token: write.
  ENV-53-WF4  Триггеры: push в autonomous-merged и main с paths (site/**, env/**, practice-kit/kit/**,
             сам workflow) и workflow_dispatch — ручной запуск после публикации в AITH-2027.
  ENV-53-RD1  practice-kit/README.md описывает `python -m practice_kit export --out`, `verify`,
             `site/publish_reader.py --export … --remote`, коды 0/1/2, состав экспорта, что проверяет
             verify, и запуск Pages (Run workflow) после публикации.

Детекторы (mutations): убрать `--source repo`, добавить сборку из исходников, подменить URL клона на приватный
источник, развести каталог клона и --reader, добавить secrets., убрать workflow_dispatch, убрать ветку или paths,
убрать/сузить sparse-checkout, убрать шаг публикации или permission — `problems()` не пуст ровно по коду.
"""
import re

import yaml

from exec_helpers import ROOT

WF = ROOT / ".github" / "workflows" / "pages.yml"
README = ROOT / "practice-kit" / "README.md"

READER_URL = "https://github.com/Alberelloo/Design_and_Analysis_of_Experiments-AITH-2027.git"
PRIVATE_SOURCE_RX = re.compile(r"github\.com/Alberelloo/Hypothesis-Testing-Course")
# Код стенда, который build_site.py читает из источника в режиме repo (site/build_site.py: code_root):
# site/build_site.py, site/extra.css, site/img_alt.py, env/build.py (+ env/**), practice-kit/kit/export.py.
STAND_CODE = {"site", "env", "practice-kit/kit"}
TRIGGER_PATHS = {"site/**", "env/**", "practice-kit/kit/**", ".github/workflows/pages.yml"}
BRANCHES = {"main", "autonomous-merged"}
PERMISSIONS = {"contents": "read", "pages": "write", "id-token": "write"}
PUBLISH_CHAIN = ["actions/configure-pages", "actions/upload-pages-artifact", "actions/deploy-pages"]
BUILD_RX = re.compile(r"^python site/build_site\.py\s+--source repo --reader (?P<dir>\S+)\s*$")


def _code_lines(script):
    """Непустые строки run-скрипта без комментариев и без продолжений `|`/`>`."""
    return [ln.strip() for ln in script.splitlines() if ln.strip() and not ln.strip().startswith("#")]


def _steps(doc):
    """[(индекс, имя job, step)] — все шаги всех job в порядке файла."""
    pairs = [(name, step) for name, job in doc["jobs"].items() for step in job.get("steps", [])]
    return [(i, name, step) for i, (name, step) in enumerate(pairs)]


def _steps_with_run(doc, needle):
    return [(i, job, step) for i, job, step in _steps(doc) if needle in step.get("run", "")]


def _on(doc):
    return doc.get("on", doc.get(True)) or {}  # PyYAML читает ключ `on` как True (YAML 1.1)


def _sparse_paths(checkout_step):
    return {ln.strip() for ln in str(checkout_step.get("with", {}).get("sparse-checkout", "")).splitlines()
            if ln.strip()}


def problems(text=None):
    """Нарушения ENV-53-WF1…WF4 по тексту pages.yml (пусто — всё выполнено)."""
    text = WF.read_text(encoding="utf-8") if text is None else text
    try:
        doc = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        return [f"ENV-53-WF0: pages.yml не разбирается как YAML: {exc}"]
    out = []
    steps = _steps(doc)

    # --- ENV-53-WF1: клон читки без секретов; каталог клона = --reader; разреженный чекаут кода стенда.
    checkouts = [(i, j, s) for i, j, s in steps if str(s.get("uses", "")).startswith("actions/checkout")]
    clones = [(i, j, s) for i, j, s in steps if "clone" in s.get("run", "")]
    builds = _steps_with_run(doc, "build_site.py")
    if len(checkouts) != 1:
        out.append(f"ENV-53-WF1: шагов actions/checkout {len(checkouts)}, ожидается один")
    if len(clones) != 1:
        out.append(f"ENV-53-WF1: шагов с git clone {len(clones)}, ожидается один")
    clone_dir = None
    if len(clones) == 1:
        ci, _, cstep = clones[0]
        lines = [ln for ln in _code_lines(cstep["run"]) if " clone " in f" {ln} "]
        if len(lines) != 1:
            out.append(f"ENV-53-WF1: команд git clone в шаге {len(lines)}, ожидается одна")
        else:
            line = lines[0]
            if READER_URL not in line:
                out.append("ENV-53-WF1: клон идёт не из публичного репозитория читки "
                           f"{READER_URL}: {line}")
            if PRIVATE_SOURCE_RX.search(line):
                out.append("ENV-53-WF1: шаг клона ссылается на приватный источник вместо репозитория читки")
            if "--depth 1" not in line:
                out.append("ENV-53-WF1: у git clone нет --depth 1 (снимок — один коммит Publish, история не нужна)")
            if "--branch main" not in line:
                out.append("ENV-53-WF1: у git clone нет --branch main")
            if "core.autocrlf=false" not in line:
                out.append("ENV-53-WF1: git clone без core.autocrlf=false: байты клона обязаны равняться "
                           "blob'ам публикации (sha256 в export.json, ENV-34e-c-fix)")
            clone_dir = line.split()[-1].strip("'\"")
        if checkouts and ci < checkouts[0][0]:
            out.append("ENV-53-WF1: клон репозитория читки стоит раньше checkout кода стенда")
    if "secrets." in text:
        out.append("ENV-53-WF1: workflow ссылается на secrets.* — клон публичный, секреты не нужны")
    if len(checkouts) == 1:
        sparse = _sparse_paths(checkouts[0][2])
        if not STAND_CODE <= sparse:
            out.append(f"ENV-53-WF1: sparse-checkout {sorted(sparse)} не покрывает код стенда {sorted(STAND_CODE)}")
        if checkouts[0][2].get("with", {}).get("sparse-checkout-cone-mode") is not True:
            out.append("ENV-53-WF1: sparse-checkout-cone-mode не включён (нужен для набора каталогов)")

    # --- ENV-53-WF2: единственная сборка — из репозитория читки, каталог --reader = каталог клона.
    if len(builds) != 1:
        out.append(f"ENV-53-WF2: шагов с build_site.py {len(builds)}, ожидается один")
    else:
        bi, _, bstep = builds[0]
        lines = _code_lines(bstep["run"])
        if len(lines) != 1 or not BUILD_RX.match(lines[0]):
            out.append(f"ENV-53-WF2: сборка не `python site/build_site.py --source repo --reader <dir>`: {lines}")
        else:
            reader_dir = BUILD_RX.match(lines[0]).group("dir").strip("'\"")
            if clone_dir is not None and reader_dir != clone_dir:
                out.append(f"ENV-53-WF2: --reader {reader_dir!r} != каталог клона {clone_dir!r}")
            if clones and bi < clones[0][0]:
                out.append("ENV-53-WF2: сборка стоит раньше клона репозитория читки")
            if checkouts and bi < checkouts[0][0]:
                out.append("ENV-53-WF2: сборка стоит раньше checkout кода стенда")
    for i, _, step in steps:
        for ln in _code_lines(step.get("run", "")):
            if "build_site.py" in ln and "--source repo" not in ln:
                out.append(f"ENV-53-WF2: вызов build_site.py без --source repo (сборка из исходников): {ln}")
    if "--source source" in text:
        out.append("ENV-53-WF2: в workflow есть --source source — отладочный режим, не для CI")

    # --- ENV-53-WF3: шаги публикации и permissions сохранены.
    uses = [str(s.get("uses", "")) for _, _, s in steps if s.get("uses")]
    for name in PUBLISH_CHAIN:
        if not any(u == name or u.startswith(name + "@") for u in uses):
            out.append(f"ENV-53-WF3: нет шага {name}")
    positions = [next((k for k, u in enumerate(uses) if u == n or u.startswith(n + "@")), None) for n in PUBLISH_CHAIN]
    if None not in positions and positions != sorted(positions):
        out.append(f"ENV-53-WF3: порядок шагов публикации нарушен: {positions}")
    uploads = [s for _, _, s in steps if str(s.get("uses", "")).startswith("actions/upload-pages-artifact")]
    if len(uploads) != 1 or str(uploads[0].get("with", {}).get("path", "")) != "site_out":
        out.append("ENV-53-WF3: upload-pages-artifact должен публиковать site_out")
    mkdocs = [i for i, _, s in steps if re.search(r"mkdocs build .*site_build/mkdocs\.yml", s.get("run", ""))]
    if len(mkdocs) != 1:
        out.append(f"ENV-53-WF3: шагов mkdocs build из site_build/mkdocs.yml {len(mkdocs)}, ожидается один")
    elif builds and mkdocs[0] < builds[0][0]:
        out.append("ENV-53-WF3: mkdocs build стоит раньше build_site.py")
    if doc["jobs"].get("deploy", {}).get("needs") != "build":
        out.append("ENV-53-WF3: job deploy не зависит от build")
    if any(str(s.get("uses", "")).startswith("actions/deploy-pages") for _, name, s in steps if name != "deploy"):
        out.append("ENV-53-WF3: deploy-pages должен лежать в job deploy")
    perms = doc.get("permissions") or {}
    if perms != PERMISSIONS:
        out.append(f"ENV-53-WF3: permissions {perms} != {PERMISSIONS}")

    # --- ENV-53-WF4: триггеры.
    on = _on(doc)
    push = on.get("push") or {}
    if not BRANCHES <= set(push.get("branches") or []):
        out.append(f"ENV-53-WF4: push.branches {push.get('branches')} не содержит {sorted(BRANCHES)}")
    if not TRIGGER_PATHS <= set(push.get("paths") or []):
        out.append(f"ENV-53-WF4: push.paths {push.get('paths')} не содержит {sorted(TRIGGER_PATHS)}")
    if "workflow_dispatch" not in on:
        out.append("ENV-53-WF4: нет workflow_dispatch — некому запустить сборку после публикации в AITH-2027")
    return out


README_REQUIRED = [
    "## Репозиторий читки",
    "python -m practice_kit export --out <dir>",
    "python -m practice_kit verify <dir>",
    "python site/publish_reader.py --export <dir> --remote <url>",
    "--no-push", "--branch", "--keep-temp",
    "export.json", "export.toml",
    # состав экспорта по схеме course-export/2 (ENV-56b; прежняя /1 с путями practices/<ПN>/ устарела):
    "course-export/2", "items[].hours", "`hours` — только у лекций и практик",
    "`practices/<17+N. название>/`", "каталожный номер — идентификатор, не порядок прохождения",
    "`(<../practices/18. X/>)`", "**без строки паспорта**",
    # что проверяет verify: правила каталожных путей
    "`practices/<NN. …>`",
    "sha256", "Publish <source.commit>",
    "--source repo", "Run workflow",
]
README_FORBIDDEN = ["Экспорт по манифесту (34e) не входит", "course-export/1"]


def _paragraph(text, start):
    """Абзац от строки-начала `start` до первой пустой строки."""
    i = text.index(start)
    return text[i:text.index("\n\n", i)]


def readme_problems(text=None):
    """Нарушения ENV-53-RD1 по тексту practice-kit/README.md (пусто — всё описано)."""
    text = README.read_text(encoding="utf-8") if text is None else text
    out = [f"ENV-53-RD1: в README нет «{needle}»" for needle in README_REQUIRED if needle not in text]
    if not re.search(r"\*\*0\*\* — успех; \*\*1\*\* — ошибка экспорта/проверки/публикации; \*\*2\*\*", text):
        out.append("ENV-53-RD1: коды выхода 0/1/2 не описаны одной строкой")
    if "## Репозиторий читки" in text and "лишних" not in _paragraph(text, "**`verify <dir>`**"):
        out.append("ENV-53-RD1: у verify не описана проверка лишних файлов вне манифеста")
    out += [f"ENV-53-RD1: устаревшее утверждение «{needle}»" for needle in README_FORBIDDEN if needle in text]
    return out


# ---------------------------------------------------------------- pages.yml

def test_env53_pages_builds_from_reader_repo():
    """ENV-53-WF1…WF4 на текущем pages.yml: детектор пуст, ключевые строки — явно."""
    text = WF.read_text(encoding="utf-8")
    assert problems(text) == [], "\n".join(problems(text))
    doc = yaml.safe_load(text)
    clone = next(s["run"] for _, _, s in _steps(doc) if "clone" in s.get("run", ""))
    assert f"git -c core.autocrlf=false clone --depth 1 --branch main {READER_URL} reader" in clone
    build = next(s["run"] for _, _, s in _steps(doc) if "build_site.py" in s.get("run", ""))
    assert build.strip() == "python site/build_site.py --source repo --reader reader"
    assert "secrets." not in text and "--source source" not in text
    assert _sparse_paths(next(s for _, _, s in _steps(doc) if str(s.get("uses", "")).startswith("actions/checkout"))) == STAND_CODE
    on = _on(doc)
    assert "workflow_dispatch" in on and set(on["push"]["branches"]) == BRANCHES


def test_env53_pages_detectors_are_red():
    """ENV-53-WF1…WF4: каждая мутация pages.yml даёт непустой problems() ровно с кодом инварианта."""
    text = WF.read_text(encoding="utf-8")
    build_cmd = "python site/build_site.py --source repo --reader reader"  # в комментариях шапки — без `python site/`
    mutations = [
        ("ENV-53-WF2", build_cmd, "python site/build_site.py --reader reader"),
        ("ENV-53-WF2", build_cmd, build_cmd + "\n          python site/build_site.py"),
        ("ENV-53-WF2", build_cmd, "python site/build_site.py --source source --reader reader"),
        ("ENV-53-WF2", build_cmd, "python site/build_site.py --source repo --reader ../reader"),
        ("ENV-53-WF1", READER_URL, "https://github.com/Alberelloo/Hypothesis-Testing-Course.git"),
        ("ENV-53-WF1", "clone --depth 1 --branch main", "clone --branch main"),
        ("ENV-53-WF1", "git -c core.autocrlf=false clone", "git clone"),
        ("ENV-53-WF1", "git -c core.autocrlf=false clone", "git -c http.extraheader=\"${{ secrets.READER_TOKEN }}\" clone"),
        ("ENV-53-WF1", "            practice-kit/kit\n", ""),
        ("ENV-53-WF1", "          sparse-checkout-cone-mode: true\n", "          sparse-checkout-cone-mode: false\n"),
        ("ENV-53-WF4", "    branches: [main, autonomous-merged]", "    branches: [main]"),
        ("ENV-53-WF4", "      - \"env/**\"\n", ""),
        ("ENV-53-WF4", "  workflow_dispatch:\n", ""),
        ("ENV-53-WF3", "      - uses: actions/configure-pages@v5\n", ""),
        ("ENV-53-WF3", "          path: site_out", "          path: site_build"),
        ("ENV-53-WF3", "  id-token: write", "  id-token: read"),
        ("ENV-53-WF3", "    needs: build\n", ""),
    ]
    for code, old, new in mutations:
        assert text.count(old) == 1, (old, text.count(old))
        found = "\n".join(problems(text.replace(old, new, 1)))
        assert code in found, (code, old, found)
    assert problems(text) == []  # на текущем workflow детектор зелёный


# ---------------------------------------------------------------- README кита

def test_env53_readme_describes_kit_commands():
    """ENV-53-RD1: README кита описывает export/verify/публикацию и запуск Pages после публикации;
    состав экспорта — по схеме course-export/2 (ENV-56b): каталожные пути практик, часы, README без паспорта."""
    text = README.read_text(encoding="utf-8")
    assert readme_problems(text) == [], "\n".join(readme_problems(text))
    section = text[text.index("## Репозиторий читки"):text.index("## Сборка комплекта")]
    for needle in ("export --out", "verify <dir>", "publish_reader.py", "Run workflow", "--source repo",
                   "course-export/2", "practices/<17+N. название>/", "каталожный номер — идентификатор"):
        assert needle in section, needle
    assert "course-export/1" not in text and "practices/<ПN>/" not in text   # старая схема и старые пути


def test_env53_readme_detectors_are_red():
    """ENV-53-RD1: без раздела, без кодов выхода, без проверки лишних файлов, со старым «экспорт не входит»,
    со старой схемой course-export/1 или без правила каталожных номеров (ENV-56b)."""
    text = README.read_text(encoding="utf-8")
    no_section = text[:text.index("## Репозиторий читки")] + text[text.index("## Сборка комплекта"):]
    found = "\n".join(readme_problems(no_section))
    assert "## Репозиторий читки" in found and "--no-push" in found, found
    codes = re.search(r"\*\*0\*\* — успех; \*\*1\*\* — ошибка экспорта/проверки/публикации; \*\*2\*\*[^\n]*", text)
    assert codes, "строка кодов выхода не найдена"
    found = "\n".join(readme_problems(text.replace(codes.group(0), "Коды выхода: как у остальных команд.", 1)))
    assert "коды выхода 0/1/2" in found, found
    found = "\n".join(readme_problems(text.replace("**лишних** файлов вне манифеста нет", "файлы сверены", 1)))
    assert "лишних файлов" in found, found
    found = "\n".join(readme_problems(text + "\nЭкспорт по манифесту (34e) не входит.\n"))
    assert "устаревшее утверждение" in found, found
    found = "\n".join(readme_problems(text.replace("course-export/2", "course-export/1", 1)))
    assert "в README нет «course-export/2»" in found and "устаревшее утверждение «course-export/1»" in found, found
    rule = "(каталожный номер — идентификатор, не порядок прохождения; ENV-56)"
    assert text.count(rule) == 1
    found = "\n".join(readme_problems(text.replace(rule, "", 1)))
    assert "в README нет «каталожный номер — идентификатор, не порядок прохождения»" in found, found
