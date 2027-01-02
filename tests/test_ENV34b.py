"""ENV-34b: детерминированный комплект практики из каркаса, кейса и домена (спека ENV-34, ревизия 2, разделы B–D).

Инварианты:
  ENV-133 — студенческая версия строится `student_notebook` с детекторами C.1/C.2; без прохождения комплекта нет;
  ENV-135 — числа markdown ноутбука (полного и студенческого) только из реестра чисел и allowed_constants;
  ENV-136 — детерминизм: генератор не зависит от состояния процесса, две сборки в одном окружении совпадают побайтно;
  ENV-143 — в текстах стадии text нет собственных чисел модели; подставленное вручную число — BuildError;
  ENV-144 — модель только с явного согласия; сетевых библиотек в kit нет; build модель не вызывает;
  ENV-146 — правдоподобие P1–P10 зелёное, ключ воспроизводится из таблиц комплекта, устойчивость к сидам не ниже порога.

Комплект собирается дважды за модуль (fixture и подпроцесс CLI) — по requirements спеки (в), (г), (д), (е).
"""
import hashlib
import json
import math
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))            # pytest не кладёт корень репозитория в sys.path

from practice_kit import build as B      # noqa: E402
from practice_kit import dgp as DGP      # noqa: E402
from practice_kit import enrich as E     # noqa: E402
from practice_kit import schema as S     # noqa: E402

CASE = "p2-checkout-ecom"
KIT = ROOT / "practice-kit"
BuildError = B.BuildError
P1_P10 = [f"P{i}" for i in range(1, 11)]


def _run(*args, cwd=ROOT):
    return subprocess.run([sys.executable, "-X", "utf8", "-m", *args], cwd=cwd, capture_output=True, text=True,
                          encoding="utf-8")


def _tree(out):
    """{относительный путь: sha256} всех файлов комплекта."""
    return {p.relative_to(out).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(out.rglob("*")) if p.is_file()}


def _md_numbers(nb):
    """Числовые токены (>= 2 значащих цифр) всех markdown-ячеек ноутбука — как их видит детектор ENV-135."""
    out = []
    for cell in nb["cells"]:
        if cell["cell_type"] == "markdown":
            out.extend(tok for tok, _v, sig, _line in B._tokens("".join(cell["source"])) if sig >= 2)
    return out


@pytest.fixture(scope="module")
def kit(tmp_path_factory):
    """Одна сборка пилота на модуль: каталог комплекта, манифест, реестр чисел, оба ноутбука."""
    out = tmp_path_factory.mktemp("env34b") / "kit"
    summary = B.build(CASE, out=out, reviewer="tests/test_ENV34b.py")
    load = lambda name: json.loads((out / name).read_text(encoding="utf-8"))   # noqa: E731
    return {"out": out, "summary": summary, "manifest": load("manifest.json"), "numbers": load("numbers.json"),
            "truth": load("data/truth.json"), "nb": load("practice.ipynb"), "student": load("student/practice.ipynb")}


# ---------------------------------------------------------------- ENV-136 (а): генератор детерминирован

def test_env136_dgp_deterministic():
    """Один сид — одни таблицы, ключ и правдоподобие; и в другом процессе — тоже (состояние процесса не влияет)."""
    inp = B.load_inputs(B.resolve_case(CASE))
    requires = inp["skel"]["requires"]
    first = DGP.generate(2038, inp["case"], inp["domain"], requires)
    second = DGP.generate(2038, inp["case"], inp["domain"], requires)
    assert first["tables"] == second["tables"] and first["truth"] == second["truth"]
    assert first["plausibility"] == second["plausibility"] and first["seed"] == 2038
    code = ("import hashlib, json, sys; sys.path.insert(0, sys.argv[1]); "
            "from practice_kit import build as B, dgp as D; i = B.load_inputs(B.resolve_case(sys.argv[2])); "
            "g = D.generate(2038, i['case'], i['domain'], i['skel']['requires']); "
            "print(hashlib.sha256(json.dumps([{k: hashlib.sha256(v).hexdigest() for k, v in g['tables'].items()}, "
            "g['truth']], sort_keys=True).encode()).hexdigest())")
    digests = {_run_code(code).stdout.strip() for _ in range(2)}     # два независимых процесса
    here = _digest(first)
    assert digests == {here}


def _digest(gen):
    tables = {name: hashlib.sha256(blob).hexdigest() for name, blob in gen["tables"].items()}
    return hashlib.sha256(json.dumps([tables, gen["truth"]], sort_keys=True).encode()).hexdigest()


def _run_code(code):
    proc = subprocess.run([sys.executable, "-X", "utf8", "-c", code, ROOT.as_posix(), CASE], cwd=ROOT,
                          capture_output=True, text=True, encoding="utf-8")
    assert proc.returncode == 0, proc.stderr
    return proc


def test_env136_dgp_rejects_other_seed():
    """Другой сид — другие данные: детерминизм не «всегда один файл»."""
    inp = B.load_inputs(B.resolve_case(CASE))
    a = DGP.generate(2038, inp["case"], inp["domain"], inp["skel"]["requires"])
    b = DGP.generate(2039, inp["case"], inp["domain"], inp["skel"]["requires"])
    assert a["tables"]["sessions.csv"] != b["tables"]["sessions.csv"] and a["truth"] != b["truth"]


# ---------------------------------------------------------------- ENV-146 (б): P1–P10

def test_env146_plausibility_p1_p10_green(kit):
    """P1–P10 проверены и зелёные на пилоте; манифест хранит каждую проверку, а поиск сида отвергал непрошедшие."""
    rows = kit["manifest"]["plausibility"]
    assert sorted({r.get("id", r.get("check")) for r in rows}, key=lambda s: int(s[1:])) == P1_P10
    assert all(r["ok"] for r in rows), [r for r in rows if not r["ok"]]
    tries = kit["manifest"]["seed_search"]["tries"]
    assert tries[-1]["ok"] and tries[-1]["seed"] == kit["manifest"]["seed"] == 2038
    rejected = [t for t in tries if not t["ok"]]
    assert rejected == []                                       # PF-2: поиск /4 стартует с 2038 — первый сид принят
    assert kit["manifest"]["seed_search"]["from"] == 2038
    stab = kit["manifest"]["seed_stability"]
    assert stab["total"] == 20 and stab["accepted"] / stab["total"] >= stab["min_accept"] == 0.8
    assert stab["failed"] and all(f["failed"] for f in stab["failed"])


def test_env146_key_reproduces_from_kit_tables(kit):
    """Ключ считается из таблиц комплекта независимо от генератора: очистка, SRM, эффект и p-value совпадают."""
    import csv

    out = kit["out"]
    with (out / "data" / "sessions.csv").open(encoding="utf-8", newline="") as fh:
        events = [r for r in csv.DictReader(fh)]
    with (out / "data" / "assignments.csv").open(encoding="utf-8", newline="") as fh:
        assign = [r for r in csv.DictReader(fh)]
    plan = json.loads((out / "data" / "plan.json").read_text(encoding="utf-8"))
    counts, obs = kit["truth"]["counts"], kit["truth"]["observed"]

    assert len(events) == counts["rows_raw"]
    seen, dedup = set(), []
    for row in events:
        key = tuple(row.values())
        if key not in seen:
            seen.add(key)
            dedup.append(row)
    assert len(dedup) == counts["rows_after_dups"]
    user_groups = {}
    for row in assign:
        user_groups.setdefault(row["user_id"], set()).add(row["group"])
    bad = {u for u, g in user_groups.items() if len(g) > 1}
    assert len(bad) == counts["users_excluded"]
    clean = [r for r in dedup if r["user_id"] not in bad]
    assert len(clean) == counts["rows_clean"] == counts["rows_after_dups"] - counts["both_rows"]
    users = {}
    for row in clean:                              # единица анализа — пользователь
        u = users.setdefault(row["user_id"], {"group": row["group"], "order": 0})
        u["order"] = max(u["order"], int(row["order"]))
    n_a = sum(u["group"] == "A" for u in users.values())
    n_b = sum(u["group"] == "B" for u in users.values())
    x_a = sum(u["order"] for u in users.values() if u["group"] == "A")
    x_b = sum(u["order"] for u in users.values() if u["group"] == "B")
    assert (n_a, n_b) == (counts["n_a"], counts["n_b"])
    p_a, p_b = x_a / n_a, x_b / n_b
    pooled = (x_a + x_b) / (n_a + n_b)                     # z-тест: SE при H0 — pooled, интервал — unpooled
    se0 = math.sqrt(pooled * (1 - pooled) * (1 / n_a + 1 / n_b))
    se = math.sqrt(p_a * (1 - p_a) / n_a + p_b * (1 - p_b) / n_b)
    z975 = 1.959963984540054                               # квантиль 0.975 стандартного нормального
    assert abs((p_b - p_a) - obs["effect_primary"]) < 1e-9 and abs(p_a - obs["p_a"]) < 1e-9      # ключ округлён до 1e-10
    assert abs((p_b - p_a) / se0 - obs["z_primary"]) < 1e-9
    # ключ хранит числа с 10 знаками после запятой: для p-value порядка 1e-9 допуск — абсолютный
    assert abs(math.erfc(abs(obs["z_primary"]) / math.sqrt(2)) - obs["p_primary"]) <= 1e-9
    assert all(abs((p_b - p_a) + sign * z975 * se - bound) < 1e-9
               for sign, bound in zip((-1, 1), obs["ci_primary"]))
    verdict = kit["truth"]["verdict"]
    assert verdict["primary_significant"] == (obs["p_primary"] < plan["alpha"] and obs["ci_primary"][0] > 0)
    assert verdict["guard_harm_detected"] == (obs["p_guard_one_sided"] < plan["alpha"])
    assert verdict["ni_proven"] == (obs["ni_upper"] <= plan["ni_margin"])
    assert verdict["decision"] == ("rollout" if verdict["primary_significant"] and verdict["ni_proven"] else "hold")
    numbers = {row["key"]: row["value"] for row in kit["numbers"]}
    assert abs(numbers["effect_primary"] - obs["effect_primary"]) < 1e-9     # реестр — без округления
    assert numbers["decision"] == verdict["decision"]
    expected_b = (n_a + n_b) * plan["share_b"]
    chi2 = (n_a - (n_a + n_b - expected_b)) ** 2 / (n_a + n_b - expected_b) + (n_b - expected_b) ** 2 / expected_b
    assert abs(math.erfc(math.sqrt(chi2 / 2)) - obs["srm_pvalue"]) < 1e-9


# ---------------------------------------------------------------- ENV-136 (в): сборка воспроизводима

def test_env136_build_reproducible_and_cli(kit, tmp_path):
    """Вторая сборка через CLI: rc 0 и все байты комплекта совпадают с первой; сломанный вход — rc 1."""
    out = tmp_path / "again"
    proc = _run("practice_kit", "build", "--case", CASE, "--out", out.as_posix(), "--reviewer",
                "tests/test_ENV34b.py")
    assert proc.returncode == 0, proc.stderr
    files = _tree(out)
    assert files and files == _tree(kit["out"])
    assert {"practice.ipynb", "manifest.json", "numbers.json", "data/truth.json", "student/practice.ipynb"} <= set(files)


def test_build_exit_code_1_on_broken_input(tmp_path):
    """Сломанный вход (устаревшие блоки стадии text) — rc 1 и «ОШИБКА СБОРКИ», комплекта нет."""
    case_dir = tmp_path / CASE
    shutil.copytree(KIT / "cases" / CASE, case_dir)
    blocks = case_dir / "llm" / "blocks.json"
    doc = json.loads(blocks.read_text(encoding="utf-8"))
    doc["wrapper_sha256"] = "0" * 64
    blocks.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    out = tmp_path / "never"
    proc = _run("practice_kit", "build", "--case", case_dir.as_posix(), "--out", out.as_posix(), "--reviewer", "pytest")
    assert proc.returncode == 1 and "ОШИБКА СБОРКИ" in proc.stderr and "устарел" in proc.stderr
    assert not (out / "manifest.json").exists()


# ---------------------------------------------------------------- ENV-135 (г): числа только из реестра

def _registry_texts(kit):
    allowed = tomllib.loads((KIT / "skeletons" / "p2-checkout" / "skeleton.toml").read_text(encoding="utf-8"))
    known = {v for row in kit["numbers"] for _t, v, _s, _l in B._tokens(str(row["text"]))}
    known |= {float(c) for c in allowed["allowed_constants"]}
    return known


def test_env135_numbers_only_from_registry(kit):
    """В markdown обоих ноутбуков нет плейсхолдеров; каждое число (>= 2 значащих цифр) — из реестра или констант."""
    known = _registry_texts(kit)
    for name, nb in (("practice.ipynb", kit["nb"]), ("student/practice.ipynb", kit["student"])):
        for cell in nb["cells"]:
            src = cell["source"] if isinstance(cell["source"], str) else "".join(cell["source"])
            assert not S.PLACEHOLDER_RX.search(src), (name, cell.get("id"))   # /4: LaTeX {{…}} — не плейсхолдер
            # служебные ячейки работы/ответа группы вставляет env после сборки — это не текст комплекта
            if cell["cell_type"] == "markdown" and "inserted" not in cell["metadata"].get("practice", {}):
                for tok, value, sig, _line in B._tokens(B.TABLE_LINK_RX.sub("] ", src)):
                    assert sig < 2 or any(B._same(value, k) for k in known), (name, cell.get("id"), tok)
    assert {row["key"] for row in kit["numbers"]} >= {"n_plan", "n_a", "power", "srm_pvalue", "effect_primary",
                                                        "ci_primary", "decision"}
    assert kit["summary"]["numbers"] == len(kit["numbers"])


def test_env135_replaced_number_turns_red(kit):
    """(е) Подставленное в текст число (не из реестра) — BuildError; нетронутый ноутбук проходит ту же проверку."""
    cells = json.loads(json.dumps(kit["nb"]["cells"]))
    rows = {row["key"]: row for row in kit["numbers"]}
    allowed = [float(c) for c in tomllib.loads(
        (KIT / "skeletons" / "p2-checkout" / "skeleton.toml").read_text(encoding="utf-8"))["allowed_constants"]]
    B.check_markdown(cells, rows, allowed)                         # контроль: исходный проходит
    target = [c for c in cells if c["cell_type"] == "markdown" and rows["effect_primary"]["text"] in c["source"]]
    assert target, "в ноутбуке нет текста с эффектом основной метрики"
    cell = target[0]
    old = rows["effect_primary"]["text"]
    assert "2.071" not in cell["source"] and old in cell["source"]
    cell["source"] = cell["source"].replace(old, "2.071 п.п.", 1)
    with pytest.raises(BuildError, match="ENV-135"):
        B.check_markdown(cells, rows, allowed)


def _close(a, b):
    try:
        return abs(float(a) - float(b)) <= 1e-12
    except (TypeError, ValueError):
        return False


# ---------------------------------------------------------------- ENV-143: тексты стадии text

def test_env143_planted_literal_in_templates_is_red(tmp_path):
    """(е) Число, вписанное в текст руками, стадия text не пропускает; исходные блоки проходят ту же проверку."""
    case_dir = tmp_path / CASE
    shutil.copytree(KIT / "cases" / CASE, case_dir)
    templates = case_dir / "llm" / "templates.toml"
    E.compose(case_dir.as_posix())                                  # контроль: исходные тексты проходят
    planted = templates.read_text(encoding="utf-8").replace(
        "Решение — одно слово по правилу плана: {{n.decision}}.", "Решение — одно слово по правилу плана: {{n.decision}} (выручка +12 %).", 1)
    assert planted != templates.read_text(encoding="utf-8")
    templates.write_text(planted, encoding="utf-8")
    with pytest.raises(BuildError, match="собственное число"):
        E.compose(case_dir.as_posix())


# ---------------------------------------------------------------- ENV-144 (д): модель и сеть

def test_env144_model_requires_consent():
    """(д) Модель без явного согласия — BuildError ещё до запуска адаптера; файл блоков не меняется."""
    blocks = KIT / "cases" / CASE / "llm" / "blocks.json"
    before = blocks.read_bytes()
    with pytest.raises(BuildError, match="соглас"):
        E.compose(CASE, provider="llm", model="fake-model", adapter="unused-command")   # адаптер не запускается
    assert blocks.read_bytes() == before


def test_env144_model_hook_records_provenance(tmp_path):
    """С согласием модель вызывается только через внешний адаптер; её имя, попытки и хеши — в блоках и манифесте."""
    case_dir = tmp_path / CASE
    shutil.copytree(KIT / "cases" / CASE, case_dir)
    (case_dir / "llm" / "blocks.json").unlink()
    script = tmp_path / "fake_adapter.py"                          # подставной адаптер: сети нет
    script.write_text(
        "import json, sys\n"
        "sys.path.insert(0, sys.argv[1])\n"
        "from practice_kit import build as B, enrich as E\n"
        "json.load(sys.stdin)\n"
        "print(json.dumps({'blocks': E.template_blocks(B.load_inputs(B.resolve_case(sys.argv[2]))), "
        "'attempts': 2}, ensure_ascii=False))\n", encoding="utf-8")
    command = f'"{sys.executable}" "{script.as_posix()}" "{ROOT.as_posix()}" "{case_dir.as_posix()}"'
    res = E.compose(case_dir.as_posix(), provider="llm", model="fake-model@1", consent=True, adapter=command)
    doc = json.loads(res["path"].read_text(encoding="utf-8"))
    assert doc["provider"] == "llm" and doc["model"] == "fake-model@1" and doc["attempts"] == 2
    assert doc["prompt_sha256"] == hashlib.sha256(E.PROMPT_PATH.read_bytes()).hexdigest()
    assert doc["wrapper_sha256"] == hashlib.sha256(Path(E.__file__).read_bytes()).hexdigest()
    assert {Path(s["path"]).name for s in doc["sources"]} >= {"case.toml", "domain.toml", "skeleton.toml",
                                                               "templates.toml"}
    inp = B.load_inputs(B.resolve_case(case_dir.as_posix()))
    n_keys = {k for keys in B.declared_numbers(inp["skel_dir"]).values() for k in keys} | set(inp["domain"]["fmt"])
    allowed = [float(c) for c in inp["skel"]["allowed_constants"]]
    _blocks, info = E.load_blocks(inp, n_keys, allowed)
    assert info["provider"] == "llm"
    assert info["manifest"] == {"model": "fake-model@1", "prompt_sha256": doc["prompt_sha256"],
                                "sources": doc["sources"], "attempts": 2, "wrapper_sha256": doc["wrapper_sha256"]}


def test_env144_no_network_in_kit():
    """Сетевые имена — только в модуле-обёртке стадии text; build модель не вызывает; в комплекте llm = null."""
    words = re.compile(r"\b(?:socket|urllib|http|requests|httpx|openai|anthropic)\b", re.I)
    for path in sorted((KIT / "kit").glob("*.py")):
        if path.name != "enrich.py":
            assert not words.search(path.read_text(encoding="utf-8")), path.name
    src = (KIT / "kit" / "build.py").read_text(encoding="utf-8")
    assert "run_adapter" not in src and "compose(" not in src
    imports = re.compile(r"^\s*(?:import|from)\s+(?:socket|urllib|requests|httpx|openai|anthropic)\b", re.M)
    for path in sorted((KIT / "kit").glob("*.py")):                     # ни один модуль kit не импортирует сеть
        assert not imports.search(path.read_text(encoding="utf-8")), path.name


# ---------------------------------------------------------------- манифест и комплект (ENV-133, ENV-145, P2)

def test_manifest_and_kit_layout(kit):
    """Манифест: хеши сходятся с файлами, провенанс текста и ревью заполнен, времени и абсолютных путей нет."""
    out, mf = kit["out"], kit["manifest"]
    assert mf["schema"] == "practice-kit-manifest/1" and mf["case"]["id"] == CASE and mf["llm"] is None
    assert mf["text"]["provider"] == "template" and mf["review"]["reviewer"] == "tests/test_ENV34b.py"
    assert mf["seed"] == kit["truth"]["seed"] and mf["dgp"]["id"] == DGP.DGP_ID == kit["truth"]["dgp"]
    assert hashlib.sha256((out / "data" / "truth.json").read_bytes()).hexdigest() == mf["truth_sha256"]
    assert {t["name"] for t in mf["tables"]} == {"assignments.csv", "sessions.csv", "orders.csv"}
    for table in mf["tables"]:
        blob = (out / "data" / table["name"]).read_bytes()
        assert hashlib.sha256(blob).hexdigest() == table["sha256"] and blob.count(b"\n") - 1 == table["rows"]
    text = json.dumps(mf, ensure_ascii=False)
    assert not re.search(r"[A-Za-z]:[\\/]|/Users/|/home/", text)          # ENV-145: абсолютных путей нет
    assert not re.search(r"\d{4}-\d{2}-\d{2}T\d{2}:", text)              # ENV-145: времени сборки нет
    for name in ("numbers.json", "numbers.md", "rubrics.md", "report.md", "practice.ipynb", "student/practice.ipynb"):
        assert (out / name).is_file(), name


def test_env133_student_version_and_key_outside_data(kit):
    """Ключ — вне данных студента (P2 /4); в студенческой версии нет решения, проверки и разбора контрольных точек."""
    student = kit["out"] / "student"
    assert sorted(p.name for p in (student / "data").iterdir()) == ["assignments.csv", "orders.csv", "plan.json",
                                                                    "sessions.csv"]
    cells = kit["student"]["cells"]
    assert len(cells) == 8                                     # /4: 4 открывателя + «Решение» + 3 пустые код-ячейки
    assert [c["metadata"]["practice"].get("kind") for c in cells[:4]] == ["brief", "data", "task", "criteria"]
    assert sum(1 for c in cells if c["metadata"].get("practice", {}).get("field") == "solution") == 4
    roles = [c["metadata"].get("practice", {}).get("role") for c in cells]
    assert "solution" not in roles and "check" not in roles and "discussion" not in roles
    assert not [c for c in cells if c["cell_type"] == "code"
                and "truth" in (c["source"] if isinstance(c["source"], str) else "".join(c["source"]))]


def test_manifest_records_environment(kit):
    """Окружение записано: версии и хеш requirements; сборка не зависит от текущего каталога запуска."""
    env = kit["manifest"]["env"]
    assert {"python", "numpy", "pandas", "requirements_sha256"} == set(env)
    assert env["python"].split(".")[:2] == ".".join(map(str, sys.version_info[:2])).split(".")
