"""ENV-34d: реестры переноса учебных элементов практик П1–П7 в комплект practice-kit.

Инвариант ENV-134 (спека ENV-34, §G; ADR 0043 D6): у каждого учебного элемента каждой практики на базе
fe30963 и в текущем дереве ровно один статус — carry (в существующий шаг каркаса), tool (существующим
инструментом kit) или drop (с непустой причиной); ни один элемент не теряется молча.

Правило элемента (одно и то же в реестре, тесте и отчёте):
  * code-ячейка: ровно один вид — solution (тег solution / metadata.practice.role), check (тег check / роль),
    stub (`raise NotImplementedError`), иначе assert (`^assert`); плюс флаг infra, если ячейка ходит в сеть
    (raw.githubusercontent.com, kagglehub, kaggle);
  * markdown-ячейка: task («Ваш ответ» или заголовок «Письменный вывод/решение»), rubric (заголовок «Рубрика»),
    extra (заголовок «Дополнительные задания»);
  * генератор data/generate_data.py: по элементу на каждый assert функции check_scenario, метка C<k> из
    сообщения assert или предшествующего комментария (иначе nolabel);
  * на базе fe30963 — те же правила по id ячейки; того, что есть только на базе, — base_only = true, drop.
"""
import ast
import json
import re
import subprocess
import tomllib
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
COURSE = next(p for p in ROOT.iterdir() if p.is_dir() and re.match(r"^1\. ", p.name))
PRACTICES = {d.name[:2]: d for d in sorted(COURSE.iterdir()) if d.is_dir() and re.match(r"^П\d", d.name)}
MIGRATION = ROOT / "practice-kit" / "migration"
KIT = ROOT / "practice-kit"
SKELETONS = KIT / "skeletons"
REPORT = ROOT / "reports" / "migration-ENV-34d.md"
LEGACY = KIT / "examples" / "legacy-contexts.md"
BASE = "fe30963"
STATUSES = {"carry", "tool", "drop"}
NET_RX = re.compile(r"raw\.githubusercontent\.com|kagglehub|kaggle")
TRUTH_COLUMN_RX = re.compile(r"_uplift|stockout_if|^true_|_truth$")
# PLAN-REG поменял номера П5↔П6; на базе fe30963 каталоги ещё в старой нумерации.
BASE_DIR_NAMES = {"П5": "П6. Байесовские AB тесты", "П6": "П5. Кластерные AB тесты на практике"}


def _practice_dir(practice, rev=None):
    if rev == BASE and practice in BASE_DIR_NAMES:
        return COURSE / BASE_DIR_NAMES[practice]
    return PRACTICES[practice]


# ------------------------------------------------------------------ чтение ноутбука и генератора

def _src(c):
    return c["source"] if isinstance(c["source"], str) else "".join(c["source"])


def _tags(c):
    return tuple((c.get("metadata") or {}).get("tags") or [])


def _role(c):
    return ((c.get("metadata") or {}).get("practice") or {}).get("role") or ""


def notebook_elements(nb):
    """Список (id, cell_index, cell_id, kind) по правилу элемента."""
    out = []
    for i, c in enumerate(nb["cells"]):
        s, cid = _src(c), c.get("id")
        if c["cell_type"] == "code":
            if "solution" in _tags(c) or _role(c) == "solution":
                out.append((f"cell:{cid}:solution", i, cid, "solution"))
            elif "check" in _tags(c) or _role(c) == "check":
                out.append((f"cell:{cid}:check", i, cid, "check"))
            elif "raise NotImplementedError" in s:
                out.append((f"cell:{cid}:stub", i, cid, "stub"))
            elif re.search(r"^\s*assert\b", s, re.M):
                out.append((f"cell:{cid}:assert", i, cid, "assert"))
            if NET_RX.search(s):
                out.append((f"cell:{cid}:infra", i, cid, "infra"))
        elif c["cell_type"] == "markdown":
            if re.search(r"Ваш ответ|^#{1,6}\s*[\d.]*\s*Письменн(ый|ое)\s+(вывод|решение)", s, re.M):
                out.append((f"cell:{cid}:task", i, cid, "task"))
            if re.search(r"^#{1,6}\s*Рубрика", s, re.M):
                out.append((f"cell:{cid}:rubric", i, cid, "rubric"))
            if re.search(r"^#{1,6}\s*Дополнительные задания", s, re.M):
                out.append((f"cell:{cid}:extra", i, cid, "extra"))
    return out


def _assert_label(msg, lines, lineno, start):
    m = re.search(r"(C\d)", msg)
    if m:
        return m.group(1)
    for ln in range(lineno - 1, start - 1, -1):
        cm = re.search(r"#\s*(C\d)", lines[ln - 1])
        if cm:
            return cm.group(1)
        if lines[ln - 1].strip() and not lines[ln - 1].strip().startswith("#"):
            break
    return "nolabel"


def generator_conditions(text):
    """[(label, lineno, сообщение)] для каждого assert функции check_scenario генератора."""
    tree = ast.parse(text)
    lines = text.splitlines()
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "check_scenario":
            for sub in ast.walk(node):
                if isinstance(sub, ast.Assert):
                    msg = ""
                    if isinstance(sub.msg, ast.Constant):
                        msg = str(sub.msg.value)
                    elif isinstance(sub.msg, ast.JoinedStr):
                        msg = "".join(str(v.value) for v in sub.msg.values if isinstance(v, ast.Constant))
                    out.append((_assert_label(msg, lines, sub.lineno, node.lineno), sub.lineno, msg))
    return sorted(out, key=lambda t: t[1])


def _git(*args):
    r = subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=str(ROOT), capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode("utf-8", "replace"))
    return r.stdout


def _load_notebook(practice, rev=None):
    rel = (_practice_dir(practice, rev) / "practice.ipynb").relative_to(ROOT).as_posix()
    if rev:
        return json.loads(_git("show", f"{rev}:{rel}").decode("utf-8"))
    return json.loads((PRACTICES[practice] / "practice.ipynb").read_text(encoding="utf-8"))


def _registry(practice):
    return tomllib.loads((MIGRATION / f"{practice}.toml").read_text(encoding="utf-8"))


def _skeleton(skeleton_id):
    path = SKELETONS / skeleton_id / "skeleton.toml"
    if not path.exists():
        return None
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    steps = [b["id"] for b in data.get("block", []) if isinstance(b, dict) and "step" in b]
    tools = [b["tool"] for b in data.get("block", []) if isinstance(b, dict) and b.get("tool")]
    requires = [r["id"] for r in data.get("requires", [])]
    return {"steps": steps, "tools": tools, "requires": requires, "needs": data.get("needs", [])}


def _kit_tools():
    tree = ast.parse((KIT / "kit" / "tools.py").read_text(encoding="utf-8"))
    return {n.name for n in tree.body if isinstance(n, ast.FunctionDef) and not n.name.startswith("_")}


def _generator_path(practice):
    return PRACTICES[practice] / "data" / "generate_data.py"


def _base_generator_text(practice):
    for name in ("generate_pilots.py", "generate_data.py"):
        rel = (_practice_dir(practice, BASE) / "data" / name).relative_to(ROOT).as_posix()
        r = subprocess.run(["git", "-c", "core.quotepath=off", "show", f"{BASE}:{rel}"], cwd=str(ROOT), capture_output=True)
        if r.returncode == 0:
            return r.stdout.decode("utf-8")
    return None


# ------------------------------------------------------------------ ENV-134: статусы и цели

@pytest.mark.parametrize("practice", sorted(PRACTICES))
def test_env134_migration_registry(practice):
    """У каждого элемента ровно один статус; цель статуса существует: шаг — в skeleton.toml каркаса
    (или явный TBD), инструмент — функция kit/tools.py, drop — с непустой причиной."""
    reg = _registry(practice)
    assert reg["schema"] == "practice-migration/1" and reg["practice"] == practice and reg["base"] == BASE
    assert (MIGRATION / f"{practice}.toml").exists()
    skeleton = _skeleton(reg["skeleton"]) if reg["skeleton"] else None
    if not reg["skeleton"]:
        assert reg["blocked_by"], f"{practice}: без каркаса должен быть назван блокер"
    tools = _kit_tools()
    ids = [e["id"] for e in reg["element"]]
    assert len(ids) == len(set(ids)), f"{practice}: повторяющиеся id элементов"
    for e in reg["element"]:
        assert e["status"] in STATUSES, (practice, e["id"], e["status"])
        step, tool, requires = e.get("step", ""), e.get("tool", ""), e.get("requires", "")
        if e["status"] == "carry":
            assert bool(step) != bool(requires), f"{practice} {e['id']}: carry → ровно одно из step / requires"
            assert not tool and not e.get("reason"), (practice, e["id"])
            if step:
                _check_step(practice, e, step, skeleton)
            else:
                _check_requires(practice, e, requires, skeleton)
        elif e["status"] == "tool":
            assert tool in tools, f"{practice} {e['id']}: инструмента {tool!r} нет в kit/tools.py"
            assert not requires and not e.get("reason"), (practice, e["id"])
            if step:
                _check_step(practice, e, step, skeleton)
        else:
            assert e.get("reason", "").strip(), f"{practice} {e['id']}: drop без причины"
            assert not (step or tool or requires), f"{practice} {e['id']}: drop с целью"
        if e.get("base_only"):
            assert e["status"] == "drop", f"{practice} {e['id']}: элемент только на базе должен быть drop"


def _check_step(practice, e, step, skeleton):
    if step == "TBD":
        return
    assert skeleton is not None, f"{practice} {e['id']}: шаг {step} при отсутствии каркаса"
    assert step in skeleton["steps"], f"{practice} {e['id']}: шага {step!r} нет в {e.get('skeleton', '')}skeleton.toml"


def _check_requires(practice, e, requires, skeleton):
    if requires in ("TBD", "schema"):
        return
    assert skeleton is not None, f"{practice} {e['id']}: requires {requires} при отсутствии каркаса"
    assert requires in skeleton["requires"], f"{practice} {e['id']}: requires {requires!r} нет в skeleton.toml"


# ------------------------------------------------------------------ ENV-134: полнота

@pytest.mark.parametrize("practice", sorted(PRACTICES))
def test_env134_every_element_accounted(practice):
    """Множество элементов, вычисленное из practice.ipynb, совпадает с реестром (id в поле id)."""
    reg = _registry(practice)
    computed = {eid for eid, *_ in notebook_elements(_load_notebook(practice))}
    registered = {e["id"] for e in reg["element"] if e["kind"] in ("stub", "solution", "check", "assert", "infra", "task", "rubric", "extra")
                  and not e.get("base_only")}
    assert computed == registered, (practice, sorted(computed - registered), sorted(registered - computed))
    # индекс и id ячейки в реестре — из текущего дерева
    index = {eid: (i, cid) for eid, i, cid, _ in notebook_elements(_load_notebook(practice))}
    for e in reg["element"]:
        if e["id"] in index:
            assert (e["cell"], e["cell_id"]) == index[e["id"]], (practice, e["id"])


@pytest.mark.parametrize("practice", sorted(PRACTICES))
def test_env134_generator_conditions(practice):
    """Каждый assert самопроверки генератора — элемент gen с той же меткой; у П1 и П2 assert нет."""
    reg = _registry(practice)
    gen = _generator_path(practice)
    conds = generator_conditions(gen.read_text(encoding="utf-8")) if gen.exists() else []
    got = Counter(label for label, _, _ in conds)
    reg_gen = [e for e in reg["element"] if e["kind"] == "gen"]
    want = Counter(e["label"] for e in reg_gen)
    assert got == want, (practice, got, want)
    assert len(conds) == len(reg_gen), (practice, len(conds), len(reg_gen))
    assert len({e["id"] for e in reg_gen}) == len(reg_gen)


@pytest.mark.parametrize("practice", sorted(PRACTICES))
def test_env134_base_fe30963_covered(practice):
    """Всё, что было элементом на базе fe30963, либо есть в дереве, либо зарегистрировано как base_only/drop."""
    reg = _registry(practice)
    tree_ids = {eid for eid, *_ in notebook_elements(_load_notebook(practice))}
    base_ids = {eid for eid, *_ in notebook_elements(_load_notebook(practice, BASE))}
    only_base = base_ids - tree_ids
    registered_only = {e["id"] for e in reg["element"] if e.get("base_only")}
    assert only_base <= registered_only, (practice, sorted(only_base - registered_only))
    for e in reg["element"]:
        if e.get("base_only") and e["kind"] in ("infra", "stub", "solution", "check", "assert", "task", "rubric", "extra"):
            assert e["id"] in only_base, (practice, e["id"], "base_only, но элемент есть и в дереве")
    base_gen = _base_generator_text(practice)
    if base_gen:
        labels = {label for label, _, _ in generator_conditions(base_gen)}
        assert labels <= {e["label"] for e in reg["element"] if e["kind"] == "gen"}, (practice, labels)


def test_env134_truth_columns_not_in_data():
    """На базе в pilot_stores.csv лежали истинные эффекты столбцами; в данных П1–П7 их больше нет."""
    rel = (PRACTICES["П3"] / "data" / "pilot_stores.csv").relative_to(ROOT).as_posix()
    header = _git("show", f"{BASE}:{rel}").decode("utf-8").splitlines()[0].split(",")
    truth_cols = [c for c in header if TRUTH_COLUMN_RX.search(c)]
    assert truth_cols, "на базе fe30963 в pilot_stores.csv должны быть столбцы истины — иначе реестр устарел"
    reg = _registry("П3")
    dropped = next(e for e in reg["element"] if e["id"] == "data:pilot_stores.csv:truth-columns")
    assert dropped["status"] == "drop" and dropped["base_only"]
    assert sorted(truth_cols) == sorted(c.strip() for c in dropped["title"].split(","))
    for practice, d in PRACTICES.items():
        for csv in sorted((d / "data").glob("*.csv")):
            if "truth" in csv.name:
                continue
            cols = csv.open(encoding="utf-8").readline().strip().split(",")
            assert not [c for c in cols if TRUTH_COLUMN_RX.search(c)], (practice, csv.name, cols)


def test_env134_no_network_load_in_tree():
    """Загрузка из сети осталась только в ячейках, помеченных drop (перенос не тянет RAW/Kaggle)."""
    for practice in PRACTICES:
        reg = _registry(practice)
        by_id = {e["id"]: e for e in reg["element"]}
        for eid, i, cid, kind in notebook_elements(_load_notebook(practice)):
            if kind == "infra":
                assert by_id[eid]["status"] == "drop" and "raw.githubusercontent.com" in by_id[eid]["reason"], (practice, eid)


def test_env134_tbd_listed_in_report():
    """Для практик с каркасом каждый TBD (шаг или requires) назван в отчёте по id — пробелы не прячутся."""
    text = REPORT.read_text(encoding="utf-8")
    for practice in PRACTICES:
        reg = _registry(practice)
        if not reg["skeleton"]:
            continue
        for e in reg["element"]:
            if e.get("step") == "TBD" or e.get("requires") == "TBD":
                assert e["id"] in text, (practice, e["id"], "TBD не перечислен в отчёте")


def test_env134_spheres_dropped_and_archived():
    """Семь сфер как сферы — drop; архив формулировок лежит в examples/ и сборкой не читается."""
    text = LEGACY.read_text(encoding="utf-8")
    assert "этот файл не читает" in text, "архив должен прямо говорить, что сборка его не читает"
    for practice in PRACTICES:
        elements = [e for e in _registry(practice)["element"] if e["kind"] == "context"]
        assert len(elements) == 1 and elements[0]["status"] == "drop", practice
        assert elements[0]["title"] in text, (practice, elements[0]["title"])
    for py in (KIT / "kit").glob("*.py"):
        assert "legacy-contexts" not in py.read_text(encoding="utf-8"), py.name


def test_env134_needs_fit_single_domain():
    """Объединение needs всех каркасов на диске укладывается в словарь одного домена ecom-marketplace."""
    domain = tomllib.loads((KIT / "domains" / "ecom-marketplace" / "domain.toml").read_text(encoding="utf-8"))
    entities = set(domain["entities"])
    union = set()
    for skel in sorted(SKELETONS.glob("*/skeleton.toml")):
        union |= set(tomllib.loads(skel.read_text(encoding="utf-8")).get("needs", []))
    assert union, "каркасов нет"
    assert union <= entities, sorted(union - entities)
    text = REPORT.read_text(encoding="utf-8")
    for key in sorted(union):
        assert key in text, f"needs {key} не отражён в таблице отчёта"
