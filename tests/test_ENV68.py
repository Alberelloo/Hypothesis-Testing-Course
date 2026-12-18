"""ENV-68 — хвост ENV-67: число слайдов в тестах из манифеста сборки; карта Q29 для «Источников» л10.

Постановка — specs/ENV-68.md (инварианты ENV-181…ENV-184, §5; детекторы Т.2.2 (а)–(з)). Ноутбуки, README занятий,
site/, env/, figures/ не правятся: решение целиком в тестах и их картах. ENV-180 (8 тестов карточки зелёные
в course-tests) в файл не вкладывается (§9: вложенные полные прогоны — Q30) — проверяется блоком, отчёт тестера.

Инварианты:

  ENV-181  структурный   ожидание числа слайдов в tests/test_ENV55.py, tests/test_ENV60.py вычислено из манифеста:
                          в тексте обоих файлов нет литерала «slides <число>» и нет чисел 494/510 (было/стало
                          ENV-67); в tests/*.py — ни одной строки с «slides <число>» в коде (комментарий-история —
                          не нарушение). Детектор: литерал в строке кода и в docstring ловится, комментарий и
                          вычисленное значение (f-string) — нет.
  ENV-182  контентный    тесты Т.1 принимают любой манифест, чья сумма slides совпадает с печатью сборки, и
                          отвергают расхождение: сверка вызывается на подменённом built_site (манифест в памяти,
                          pages/печать — реальной сборки): согласованный манифест и та же сумма при другом
                          разбиении по занятиям — приняты; +1 к одному slides и печать с другим числом — AssertionError
                          на строке сверки со slides.
  ENV-183  структурный   `git diff --name-only e225d29..ENV68_END` ⊆ «Разрешённые пути» §2; ENV68_END — полный хеш
                          закрывающего коммита (env-переменная ENV68_END; по умолчанию — последний коммит «ENV-68:»),
                          не HEAD. Детектор на синтетической истории: мутант .ipynb внутри диапазона ловится, путь,
                          изменённый после END, игнорируется (а с HEAD — красный: дефект VIS-01 воспроизведён).
  ENV-184  контентный    Q29_SOURCES ∪ Q29_PARAMS ∪ Q29_IDENTIFIERS == T − E ровно (B05); q29_check == [];
                          q29_identifiers_errors == []; ALLOWED == {}; AST компараторов B05 равен Q29_BASE;
                          детекторы Т.2.2 (а)–(з) красные на копиях реестра/ноутбука (monkeypatch, deepcopy).
"""
import copy
import importlib.util
import io
import json
import os
import re
import subprocess
import sys
import tokenize
import traceback
import types
from functools import lru_cache
from pathlib import Path

import pytest

TESTS = Path(__file__).resolve().parent
ROOT = TESTS.parent
if str(TESTS) not in sys.path:
    sys.path.insert(0, str(TESTS))


@lru_cache(maxsize=None)
def _tests_module(name):
    """tests/<name>.py через importlib (как test_Q29._mod / test_Q32._mod): модули тестов друг друга не импортируют,
    у этого файла — собственный экземпляр модуля (monkeypatch Q29_IDENTIFIERS не задевает другие тесты сессии)."""
    spec = importlib.util.spec_from_file_location(f"env68_under_{name}", TESTS / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _git(*args, cwd=ROOT):
    """stdout команды git (байты) или None, если git/объект недоступны."""
    try:
        r = subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=cwd, capture_output=True,
                           stdin=subprocess.DEVNULL)
    except OSError:
        return None
    return r.stdout if r.returncode == 0 else None


# ---------------------------------------------------------------- ENV-181: литерал числа слайдов
SLIDES_LITERAL_RX = re.compile("slides" + r"\s+" + r"\d+")      # «slides <число>» — литерал, не вычисленное значение
ENV67_SLIDES_RX = re.compile(r"\b(?:494|510)\b")               # числа слайдов до/после ENV-67 — в ENV55/ENV60 их быть не должно
SLIDES_TESTS = ("test_ENV55.py", "test_ENV60.py")


def slides_literal_lines(text):
    """[(номер строки, строка)] — строки текста, где «slides <число>» стоит в коде: любой токен tokenize, кроме
    комментария (строковый литерал, docstring, f-string — код). Комментарий-«история» — не нарушение (ENV-181)."""
    hits = []
    for tok in tokenize.generate_tokens(io.StringIO(text).readline):
        if tok.type != tokenize.COMMENT and SLIDES_LITERAL_RX.search(tok.string):
            hits.append((tok.start[0], tok.line.strip()))
    return hits


def test_env181_env55_env60_expect_slides_from_manifest_without_literal():
    """ENV-181: в tests/test_ENV55.py и tests/test_ENV60.py нет литерала «slides <число>» (ни в коде, ни в комментариях,
    ни в docstring) и нет чисел 494/510; сверка — с env/manifest.json (само поведение сверки — ENV-182)."""
    for name in SLIDES_TESTS:
        text = (TESTS / name).read_text(encoding="utf-8")
        assert SLIDES_LITERAL_RX.search(text) is None, (name, SLIDES_LITERAL_RX.search(text).group(0))
        assert ENV67_SLIDES_RX.search(text) is None, (name, ENV67_SLIDES_RX.search(text).group(0))
        assert 'manifest.json' in text and '["slides"]' in text, f"{name}: нет сверки с lessons[*].slides манифеста"


def test_env181_no_slides_literal_in_code_of_any_test_file():
    """ENV-181: ни в одном tests/*.py нет строки с «slides <число>» в коде (комментарий-история допускается)."""
    files = sorted(TESTS.glob("*.py"))
    assert set(SLIDES_TESTS) <= {p.name for p in files}, [p.name for p in files]
    bad = {p.name: slides_literal_lines(p.read_text(encoding="utf-8")) for p in files}
    bad = {name: hits for name, hits in bad.items() if hits}
    assert bad == {}, f"литерал числа слайдов в коде: {bad}"


def test_env181_detector_literal_in_code_is_caught_comment_history_is_not():
    """ENV-181, детектор сканера: строковый литерал и docstring с «slides <число>» — находка с номером строки;
    комментарий-история и вычисленное значение (f-string) — не находка. Тексты мутантов собраны конкатенацией
    литералов (во время выполнения в них есть литерал числа слайдов, в исходнике этого файла его нет); предусловие:
    regex сканера находит каждый мутант, т.е. отсутствие находки — заслуга разбора кода, а не текста."""
    literal = 'assert "env: lessons 2, slides' + ' 7' + '" in out\n'
    doc = '"""ENV-55: сборка rc 0, slides' + ' 7."""\nX = 1\n'
    history = '# было: env: lessons 2, slides' + ' 7 → число из манифеста (ENV-68)\nX = 1\n'
    computed = 'assert f"env: lessons {len(lessons)}, slides {slides}" in proc.stdout\n'
    assert [SLIDES_LITERAL_RX.search(t).group(0) for t in (literal, doc, history)] == ["slides" + " " + "7"] * 3
    assert SLIDES_LITERAL_RX.search(computed) is None
    assert slides_literal_lines(literal) == [(1, literal.strip())]
    assert slides_literal_lines(doc) == [(1, doc.splitlines()[0])]
    assert slides_literal_lines(history) == [] and slides_literal_lines(computed) == []


def _rev_text(rev, rel):
    """Содержимое файла rel (от корня репозитория) в ревизии rev; объекта нет — skip с причиной."""
    out = _git("show", f"{rev}:{rel}")
    if out is None:
        pytest.skip(f"нет git-объекта {rev}:{rel}")
    return out.decode("utf-8")


def test_env181_detector_base_revision_with_literal_is_caught():
    """ENV-181, детектор на исходном дефекте: в базе e225d29 оба файла содержали литерал числа слайдов — в строке
    сверки (test_ENV55.py:239, test_ENV60.py:227) и в docstring; сканер находит обе находки в каждом файле, а в
    рабочем дереве — ни одной (тот же сканер, что в test_env181_no_slides_literal_in_code_of_any_test_file)."""
    for name, line in (("test_ENV55.py", 239), ("test_ENV60.py", 227)):
        hits = slides_literal_lines(_rev_text("e225d29", f"tests/{name}"))
        assert line in {n for n, _ in hits} and len(hits) >= 2, hits
        assert all(SLIDES_LITERAL_RX.search(text) for _, text in hits), hits
        assert slides_literal_lines((TESTS / name).read_text(encoding="utf-8")) == []


# ---------------------------------------------------------------- ENV-182: сверка следует манифесту
class _ManifestFile:
    """env/manifest.json в памяти: `… / "manifest.json").read_text(encoding=…)` возвращает подменённый текст."""

    def __init__(self, text):
        self._text = text

    def __truediv__(self, name):
        assert name == "manifest.json", name
        return types.SimpleNamespace(read_text=lambda encoding: self._text)


class _OutWithManifest:
    """Каталог сборки с подменённым (в памяти, без записи на диск) env/manifest.json; остальные пути (`out / "docs"`)
    — реальные, общей сессионной сборки."""

    def __init__(self, out, manifest):
        self._out, self._text = out, json.dumps(manifest, indent=1)     # другая сериализация: тест читает значения

    def __truediv__(self, name):
        return _ManifestFile(self._text) if name == "env" else self._out / name


def _run_slides_check(mod_name, func_name, built_site, manifest, stdout=None):
    """Вызов тестовой функции Т.1 с built_site-подобным объектом (env/manifest.json — manifest из памяти; proc —
    returncode 0 и stdout/stderr реальной сборки). Возвращает (AssertionError или None, строка исходника упавшего
    assert): код сверки не дублируется — исполняется сам тест ENV55/ENV60."""
    proc = types.SimpleNamespace(returncode=0, stdout=built_site.proc.stdout if stdout is None else stdout,
                                 stderr=built_site.proc.stderr)
    site = types.SimpleNamespace(proc=proc, out=_OutWithManifest(built_site.out, manifest))
    try:
        getattr(_tests_module(mod_name), func_name)(site)
    except AssertionError as err:
        return err, traceback.extract_tb(err.__traceback__)[-1].line
    return None, None


SLIDES_CHECKS = [
    pytest.param("test_ENV55", "test_env168_source_practice_figures_intact", id="ENV55_env168"),
    pytest.param("test_ENV60", "test_env60_4_site_build_ok_and_header_without_readme_passport", id="ENV60_4"),
]


@pytest.mark.parametrize("mod_name, func_name", SLIDES_CHECKS)
def test_env182_slides_check_follows_manifest_accepts_match_rejects_drift(mod_name, func_name, built_site):
    """ENV-182 (детектор): сверка Т.1 принимает манифест, чья сумма slides совпадает с печатью сборки (реальный
    манифест; та же сумма при другом разбиении по занятиям), и отвергает расхождение: +1 к одному slides в памяти
    и печать с другим числом → AssertionError на строке сверки со slides."""
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    real = json.loads((built_site.out / "env" / "manifest.json").read_text(encoding="utf-8"))
    n, s = len(real["lessons"]), sum(l["slides"] for l in real["lessons"])
    assert f"env: lessons {n}, slides {s}" in built_site.proc.stdout          # печать ↔ манифест реальной сборки
    assert f"env: lessons {n}, slides {s + 1}" not in built_site.proc.stdout  # предусловие: мутант отличим
    # (1) согласованный манифест (перечитанный, другая сериализация JSON) — принят
    err, line = _run_slides_check(mod_name, func_name, built_site, real)
    assert err is None, (line, err)
    # (2) +1 к одному slides → красный на строке сверки; строка печати с s+1 в выводе отсутствует
    drift = copy.deepcopy(real)
    drift["lessons"][0]["slides"] += 1
    err, line = _run_slides_check(mod_name, func_name, built_site, drift)
    assert err is not None and "slides" in line, (err, line)
    # (3) та же сумма, другое разбиение по занятиям — принят («любой манифест, чья сумма совпадает с печатью»)
    same = copy.deepcopy(real)
    assert len(same["lessons"]) >= 2 and same["lessons"][0]["slides"] >= 1, same["lessons"][:2]
    same["lessons"][0]["slides"] -= 1
    same["lessons"][1]["slides"] += 1
    assert sum(l["slides"] for l in same["lessons"]) == s
    err, line = _run_slides_check(mod_name, func_name, built_site, same)
    assert err is None, (line, err)
    # (4) расхождение с другой стороны: печать называет другое число слайдов — красный на той же строке
    fake_stdout = built_site.proc.stdout.replace(f"env: lessons {n}, slides {s}", f"env: lessons {n}, slides {s + 1}")
    assert fake_stdout != built_site.proc.stdout
    err, line = _run_slides_check(mod_name, func_name, built_site, real, stdout=fake_stdout)
    assert err is not None and "slides" in line, (err, line)
    print(f"\n[info] ENV-182 {func_name}: занятий {n}, слайдов {s}; строка сверки: {line}")


# ---------------------------------------------------------------- ENV-183: границы задачи
BOUNDARY = "e225d29"      # база границ ENV-68 (спека §1)
TOPIC_RX = r"^ENV-68:"    # тема коммитов задачи; закрывающий — последний из них
# «Разрешённые пути изменений» specs/ENV-68.md §2 (IMPROVEMENT-BACKLOG.md и docs/PROGRESS.md — учётные файлы формана).
ALLOWED_RX = [
    r"^tests/test_ENV55\.py$", r"^tests/test_ENV60\.py$", r"^tests/test_B05\.py$", r"^tests/test_Q29\.py$",
    r"^tests/test_Q32\.py$", r"^tests/test_ENV68\.py$", r"^tests/test_ENV01\.py$", r"^tests/README\.md$",
    r"^specs/ENV-68\.md$", r"^reports/(coder|tester|reviewer)-ENV-68\.md$", r"^reports/cycles/ENV-68-.*\.json$",
    r"^IMPROVEMENT-BACKLOG\.md$", r"^docs/PROGRESS\.md$",
]
# Явно «не разрешены» (§2) и «не входит» (ноутбуки, README занятий, site/, env/, figures/) — вторая половина тела.
FORBIDDEN_RX = [
    r"^1\. Дизайн и анализ экспериментов/",                        # ноутбуки и README занятий
    r"\.ipynb$", r"^site/", r"^env/", r"^figures/",
    r"^tests/test_B14b\.py$", r"^tests/test_B06a\.py$", r"^tests/test_B13h\.py$", r"^tests/conftest\.py$",
    r"^tests/exec_helpers\.py$", r"^tests/test_V1\.py$", r"^tests/test_Q08\.py$",
]


def outside_allowed(paths):
    return [p for p in paths if not any(re.match(rx, p) for rx in ALLOWED_RX)]


def in_forbidden(paths):
    return [p for p in paths if any(re.search(rx, p) for rx in FORBIDDEN_RX)]


def env68_end(cwd=ROOT, environ=None):
    """Полный хеш закрывающего коммита: env-переменная ENV68_END (через rev-parse — полный хеш; объект недоступен —
    None) или последний коммит с темой «ENV-68:» (git log --grep, не HEAD: HEAD двигается следующими задачами).
    Коммитов задачи нет — None (диапазон пуст, тест пропускается с причиной)."""
    environ = os.environ if environ is None else environ
    override = environ.get("ENV68_END")
    if override:
        out = _git("rev-parse", "--verify", "--end-of-options", f"{override}^{{commit}}", cwd=cwd)
        return out.decode("ascii").strip() if out else None
    out = _git("log", "--format=%H", f"--grep={TOPIC_RX}", "-1", cwd=cwd)
    return out.decode("ascii").strip() if out else None


def _changed_paths(base, end, cwd=ROOT, required=False):
    """Пути `git diff --name-only <base> <end>`. Без git-объектов (или end=None) — skip с причиной; required=True
    (END задан вручную) — fail: молча пропустить несуществующий END нельзя."""
    names = _git("diff", "--name-only", base, end, cwd=cwd) if end else None
    if names is None:
        if required:
            pytest.fail(f"git diff --name-only {base} {end!r} недоступен: ENV68_END — нет такого коммита")
        pytest.skip(f"нет git-объектов {base}..{end} (границы диффа задачи)")
    return [n for n in names.decode("utf-8").splitlines() if n]


def test_env183_diff_within_allowed_paths():
    """ENV-183: `git diff --name-only e225d29..ENV68_END` ⊆ «Разрешённые пути» §2; в диффе нет путей из «Не входит»
    (ноутбуки, README занятий, site/, env/, figures/, test_B14b/B06a/B13h, conftest.py, exec_helpers.py, test_V1,
    test_Q08). END — по хешу (env ENV68_END или последний коммит «ENV-68:»), не HEAD."""
    end = env68_end()
    override = bool(os.environ.get("ENV68_END"))
    if end is None:
        if override:
            pytest.fail(f"ENV68_END={os.environ['ENV68_END']!r}: нет такого коммита")
        pytest.skip("нет коммитов «ENV-68:» и не задан ENV68_END — дифф задачи пуст")
    changed = _changed_paths(BOUNDARY, end, required=override)
    outside, forbidden = outside_allowed(changed), in_forbidden(changed)
    print(f"\n[info] ENV-183: {BOUNDARY}..{end}: путей {len(changed)}: {changed}; вне списка {outside}; запрещено {forbidden}")
    assert outside == [], f"вне разрешённых путей (specs/ENV-68.md §2): {outside}"
    assert forbidden == [], f"пути из «Не входит»: {forbidden}"


def _synthetic_repo(tmp_path, commits):
    """Синтетическая история для детектора границ (во временном каталоге): commits — [(сообщение, [пути])], каждый
    коммит пишет в каждый путь строку «сообщение». Возвращает (каталог, [sha] в порядке создания); без git — skip,
    коммит не создан — fail (детектор не должен молча проходить)."""
    repo = tmp_path / "repo"
    repo.mkdir(parents=True)
    if _git("init", "-q", cwd=repo) is None:
        pytest.skip("в окружении нет git: синтетическая история для детектора невозможна")
    shas = []
    for msg, rels in commits:
        for rel in rels:
            p = repo / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(msg + "\n", encoding="utf-8")
        assert _git("add", "-A", cwd=repo) is not None, msg
        assert _git("-c", "user.name=env68", "-c", "user.email=env68@example.com", "commit", "-q", "-m", msg,
                    cwd=repo) is not None, f"коммит «{msg}» не создан"
        shas.append(_git("rev-parse", "HEAD", cwd=repo).decode("ascii").strip())
    assert len(set(shas)) == len(shas)
    return repo, shas


NB_MUTANT = "1. Дизайн и анализ экспериментов/10. Futility-анализ/lecture.ipynb"


def test_env183_detector_end_by_hash_mutant_caught_path_after_end_ignored(tmp_path):
    """ENV-183, детектор на синтетической истории: END — последний коммит «ENV-68:» по хешу (не HEAD); мутант .ipynb
    внутри диапазона ловится (вне списка и запрещён); путь, изменённый после END, в дифф base..END не попадает, хотя
    с HEAD он есть — тест с HEAD краснел бы по чужой причине; ENV68_END переопределяет END и несуществующий хеш
    не пропускается молча."""
    repo, (base, coder, tester, later) = _synthetic_repo(tmp_path / "history", [
        ("base", ["README.md"]),
        ("ENV-68: кодер", ["tests/test_B05.py", "reports/coder-ENV-68.md"]),
        ("ENV-68: тестер", ["tests/test_ENV68.py", "reports/tester-ENV-68.md"]),
        ("VIS-99: другая задача", ["tests/conftest.py", NB_MUTANT]),
    ])
    assert env68_end(cwd=repo, environ={}) == tester, "END — не последний коммит «ENV-68:»"
    assert env68_end(cwd=repo, environ={"ENV68_END": coder[:7]}) == coder, "ENV68_END: короткий хеш → полный"
    frozen = _changed_paths(base, tester, cwd=repo)
    assert frozen == ["reports/coder-ENV-68.md", "reports/tester-ENV-68.md", "tests/test_B05.py", "tests/test_ENV68.py"]
    assert outside_allowed(frozen) == [] and in_forbidden(frozen) == []
    head = _changed_paths(base, "HEAD", cwd=repo)                     # дефект «до HEAD» воспроизведён
    assert NB_MUTANT in head and "tests/conftest.py" in head
    assert outside_allowed(head) == [NB_MUTANT, "tests/conftest.py"]
    assert in_forbidden(head) == [NB_MUTANT, "tests/conftest.py"]
    # ENV68_END задан, но объекта нет: не skip и не зелёный
    bogus = env68_end(cwd=repo, environ={"ENV68_END": "0" * 40})
    assert bogus is None
    with pytest.raises(pytest.fail.Exception, match="ENV68_END"):
        _changed_paths(base, bogus, cwd=repo, required=True)
    # мутант: ноутбук изменён внутри диапазона
    repo, (base, mutant, _) = _synthetic_repo(tmp_path / "mutant", [
        ("base", ["README.md"]),
        ("ENV-68: мутант", ["tests/test_ENV68.py", NB_MUTANT, "site/build_site.py"]),
        ("VIS-99: позже", ["tests/conftest.py"]),
    ])
    caught = _changed_paths(base, mutant, cwd=repo)
    assert "site/build_site.py" in caught and "tests/conftest.py" not in caught, caught   # после END — игнорируется
    assert outside_allowed(caught) == [NB_MUTANT, "site/build_site.py"]
    assert in_forbidden(caught) == [NB_MUTANT, "site/build_site.py"]
    for rel in ("env/build.py", "figures/l10/manifest.json", "tests/exec_helpers.py", "tests/test_B14b.py",
                "1. Дизайн и анализ экспериментов/10. Futility-анализ/README.md"):
        assert outside_allowed([rel]) == [rel] and in_forbidden([rel]) == [rel], rel


# ---------------------------------------------------------------- ENV-184: карта Q29 л10 полна
def _b05():
    """Модуль tests/test_B05.py — через test_Q29._mod (те же данные и хелперы, что в test_Q29.py/test_Q32.py)."""
    return _tests_module("test_Q29")._mod("B05")


def test_env184_q29_map_b05_complete_precise_validators_ok_allowed_empty():
    """ENV-184 (карта): Q29_SOURCES ∪ Q29_PARAMS ∪ Q29_IDENTIFIERS == T − E ровно (T, E — независимый от карты
    подсчёт test_Q29._T_E); q29_check == []; q29_identifiers_errors == []; ALLOWED пуст; все ключи реестра
    идентификаторов — контролируемые токены ноутбука (⊂ T − E)."""
    q29, m = _tests_module("test_Q29"), _b05()
    data = q29._real("B05")
    T, E = q29._T_E("B05", data)
    need = T - E
    clean = {k for k in m.Q29_PARAMS if k not in m.Q29_SOURCES}
    have = set(m.Q29_SOURCES) | clean | set(m.Q29_IDENTIFIERS)
    assert have == need, (f"нет ключей {sorted(need - have, key=str)}; лишние {sorted(have - need, key=str)}")
    assert set(m.Q29_IDENTIFIERS) <= need, sorted(set(m.Q29_IDENTIFIERS) - need, key=str)
    assert set(m.Q29_IDENTIFIERS).isdisjoint(set(m.Q29_SOURCES) | set(m.Q29_PARAMS)), "у ключа один статус"
    assert q29._check("B05", data, m.Q29_SOURCES) == []
    assert m.q29_identifiers_errors(data, m.Q29_IDENTIFIERS) == []
    assert m.ALLOWED == {}
    assert sorted({cid for cid, _ in m.Q29_IDENTIFIERS}) == ["l10-sources"]
    print(f"\n[info] ENV-184 B05: Q29_SOURCES {len(m.Q29_SOURCES)}, чистых Q29_PARAMS {len(clean)}, "
          f"Q29_IDENTIFIERS {len(m.Q29_IDENTIFIERS)}, T−E = {len(need)}; ALLOWED = {m.ALLOWED}")


def test_env184_comparators_and_extractors_ast_equal_base():
    """ENV-184 (заморозка): AST `_matches`, `_controlled_tokens`, `ALLOWED`, `PERMITTED_EXC` (COMPARATORS["B05"]
    tests/test_Q29.py) в рабочем дереве равен Q29_BASE — той же свёрткой ast.dump, что в test_Q29.py INV-4."""
    q29 = _tests_module("test_Q29")
    names = q29.COMPARATORS["B05"]
    assert names == ["_matches", "_controlled_tokens", "ALLOWED", "PERMITTED_EXC"]
    base = q29._top_dump(q29._rev_text(q29.Q29_BASE, "B05"), names)
    work = q29._top_dump((TESTS / "test_B05.py").read_text(encoding="utf-8"), names)
    assert set(base) == set(names) == set(work), (sorted(set(names) - set(base)), sorted(set(names) - set(work)))
    changed = [n for n in names if base[n] != work[n]]
    assert changed == [], f"изменены компараторы/экстракторы: {changed}"


KEY_1201, KEY_1007 = ("l10-sources", "10.1201"), ("l10-sources", "10.1007")
DOI_1201_URL, DOI_32562_URL = "https://doi.org/10.1201/9780367805326", "https://doi.org/10.1007/978-3-319-32562-0"
OUP_157_URL = "https://academic.oup.com/jrsssa/article/157/3/357/7106848"


def test_env184_det_a_removed_or_invalid_entry_is_rejected_by_check(monkeypatch):
    """ENV-184, детектор (а): в копии реестра удалена запись 10.1007 → q29_check отвергает ровно
    ('l10-sources', '10.1007'); запись, не проходящая валидатор (kind не по хосту), сверкой не пропускается."""
    m = _b05()
    nb = m._nb()
    original = copy.deepcopy(m.Q29_IDENTIFIERS)
    assert KEY_1007 in original and m.q29_check(nb, m.Q29_SOURCES) == []
    registry = copy.deepcopy(original)
    del registry[KEY_1007]
    monkeypatch.setattr(m, "Q29_IDENTIFIERS", registry)
    assert m.q29_check(nb, m.Q29_SOURCES) == [KEY_1007]
    registry = copy.deepcopy(original)                                       # от исходного реестра, не от первого мутанта
    registry[KEY_1201]["kind"] = "acm"
    monkeypatch.setattr(m, "Q29_IDENTIFIERS", registry)
    assert m.q29_identifiers_errors(nb, registry), "мутант kind должен быть невалиден"
    assert m.q29_check(nb, m.Q29_SOURCES) == [KEY_1201]


def _mut_b_anchor_without_token(reg):        # (б) якорь — URL ячейки, но без токена 10.1201
    reg[KEY_1201]["anchors"] = (DOI_32562_URL,)


def _mut_c_bare_integer(reg):                # (в) обычное число: 157 в URL ячейки, экстрактор его не контролирует
    reg[("l10-sources", "157")] = {"kind": "doi", "anchors": (OUP_157_URL,)}


def _mut_c_outside_url(reg):                 # (в) контролируемое число текста вне URL: якорь — URL чужой ячейки
    reg[("md-031", "30")] = {"kind": "doi", "anchors": (DOI_1201_URL,)}


def _mut_d_two_anchors(reg):                 # (д) 2 якоря на 1 вхождение (повтор якоря)
    reg[KEY_1201]["anchors"] = reg[KEY_1201]["anchors"] * 2


def _mut_e_kind_mismatch(reg):               # (г) kind='doi' для zbMATH-якоря
    reg[("l10-sources", "0543.62059")]["kind"] = "doi"


IDENT_CASES = [
    pytest.param(_mut_b_anchor_without_token, KEY_1201, ("по границам числа",), id="b_anchor_without_token"),
    pytest.param(_mut_c_bare_integer, ("l10-sources", "157"), ("не контролируемый",), id="c_bare_integer_157"),
    pytest.param(_mut_c_outside_url, ("md-031", "30"), ("не URL-ссылка ячейки",), id="c_controlled_outside_url"),
    pytest.param(_mut_e_kind_mismatch, ("l10-sources", "0543.62059"), ("kind 'doi' не соответствует якорю",), id="g_kind_doi_for_zbmath"),
    pytest.param(_mut_d_two_anchors, KEY_1201, ("повтор якоря", "якорей 2 != вхождений 1"), id="d_two_anchors_one_occurrence"),
    pytest.param(_mut_c_outside_url, ("md-031", "30"), ("пересечение реестров",), id="e_key_in_params_and_identifiers"),
]


@pytest.mark.parametrize("mutate, key, expected", IDENT_CASES)
def test_env184_det_b_to_e_validator_rejects_and_collects_all_errors(mutate, key, expected):
    """ENV-184, детекторы (б)–(е) Т.2.2 на копии реестра: мутант → ошибки валидатора, называющие ключ и причину;
    все ошибки собираются списком ((д): повтор якоря и «якорей ≠ вхождений» вместе), исходный реестр не затронут."""
    m = _b05()
    nb = m._nb()
    assert m.q29_identifiers_errors(nb, m.Q29_IDENTIFIERS) == []
    registry = copy.deepcopy(m.Q29_IDENTIFIERS)
    mutate(registry)
    assert registry != m.Q29_IDENTIFIERS, "мутант не изменил копию реестра"
    errors = m.q29_identifiers_errors(nb, registry)
    assert len(errors) >= len(expected), errors
    for text in expected:
        assert any(text in e and repr(key) in e for e in errors), (text, errors)
    assert all(repr(k) in e for e in errors for k in [key]), errors        # ошибки только о мутированном ключе
    assert m.q29_identifiers_errors(nb, m.Q29_IDENTIFIERS) == []           # исходный реестр не изменён


def test_env184_det_g_other_numbers_still_rejected_30_to_31():
    """ENV-184, детектор (ж): проверка остальных чисел не смягчена — в копии ноутбука «30%» → «31%» в md-031:
    q29_check отвергает ровно ('md-031', '31'); идентификаторы l10-sources по-прежнему приняты; исходный ноутбук — []."""
    m = _b05()
    nb = m._nb()
    assert m.q29_check(nb, m.Q29_SOURCES) == []
    assert ("md-031", "30") in m.q29_keys(nb) and ("md-031", "31") not in m.q29_keys(nb)
    mutant = copy.deepcopy(nb)
    cell = [c for c in mutant["cells"] if m._cid(c) == "md-031"]
    assert len(cell) == 1
    src = cell[0]["source"]
    text = "".join(src) if isinstance(src, list) else src
    assert text.count("30%") == 1 and "31%" not in text, text.count("30%")
    cell[0]["source"] = [s.replace("30%", "31%") for s in src] if isinstance(src, list) else text.replace("30%", "31%")
    assert ("md-031", "31") in m.q29_keys(mutant) and ("md-031", "30") not in m.q29_keys(mutant)
    assert m.q29_check(mutant, m.Q29_SOURCES) == [("md-031", "31")]
    assert not [k for k in m._controlled_tokens(dict(m._md_cells(mutant))["l10-sources"]) if k[0] not in
                ("10.1201", "0543.62059", "10.1007")]
    assert m.q29_check(nb, m.Q29_SOURCES) == []                             # deepcopy: оригинал не затронут


def test_env184_det_z_params_empty_rejects_exactly_clean_params():
    """ENV-184, детектор (з) (поправка формана): q29_check(…, params={}) отвергает ровно чистые ключи Q29_PARAMS
    (`set(rejected) == clean`), ни одного ключа Q29_IDENTIFIERS (у них свой реестр, он проходит валидатор)."""
    m = _b05()
    nb = m._nb()
    clean = {k for k in m.Q29_PARAMS if k not in m.Q29_SOURCES}
    assert clean and clean.isdisjoint(m.Q29_IDENTIFIERS)
    rejected = set(m.q29_check(nb, m.Q29_SOURCES, params={}))
    assert rejected == clean, (f"без реестра приняты чистые ключи {sorted(clean - rejected, key=str)}; "
                               f"лишние {sorted(rejected - clean, key=str)}")
    assert not (rejected & set(m.Q29_IDENTIFIERS)), sorted(rejected & set(m.Q29_IDENTIFIERS), key=str)
    print(f"\n[info] ENV-184 (з): params={{}} отвергнуто {len(rejected)} = чистых Q29_PARAMS {len(clean)}; "
          f"идентификаторов среди отвергнутых: 0")
