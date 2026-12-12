"""ENV-34a: формат каркаса практики, валидатор и пилотный каркас.

Инварианты:
  ENV-127 — схема каркаса: закрытые множества, обязательные поля, уникальные id, файлы на месте, порядок фаз и минуты;
  ENV-128 — в каркасе нет контекста старых практик и чисел вне allowed_constants; плейсхолдеры разрешаются из реестра;
  ENV-129 — контракт крупного шага; в checkpoint нет заготовки «реализуй функцию»;
  ENV-140 — под practice-kit/ в git нет .ipynb.
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))            # pytest не кладёт корень репозитория в sys.path

from practice_kit import schema as S      # noqa: E402
from practice_kit import validate as V    # noqa: E402

KIT = ROOT / "practice-kit"
PILOT = KIT / "skeletons" / "p2-checkout"


def _reasons(report):
    return [i.reason for i in report.errors]


def _broken(tmp_path, mutate):
    """Копия пилота с одной мутацией: `mutate(root, text) -> новый текст skeleton.toml` (или правит файлы)."""
    root = tmp_path / PILOT.name
    shutil.copytree(PILOT, root)
    toml = root / "skeleton.toml"
    new = mutate(root, toml.read_text(encoding="utf-8"))
    if isinstance(new, str):              # мутация вернула новый текст; иначе она правит файлы сама
        toml.write_text(new, encoding="utf-8")
    return root


def _sub(old, new):
    return lambda root, text: text.replace(old, new, 1)


def _drop(pattern):
    return lambda root, text: re.sub(pattern, "", text, count=1, flags=re.M)


def _append(rel, extra):
    def mutate(root, text):
        path = root / rel
        path.write_text(path.read_text(encoding="utf-8") + extra, encoding="utf-8")
    return mutate


# ---------------------------------------------------------------- ENV-127: схема

def test_env127_skeleton_schema():
    """Пилот проходит валидатор: схему, файлы, порядок фаз и минуты."""
    report = V.validate(PILOT)
    assert report.errors == [], _reasons(report)
    assert report.ok and len(report.warnings) == 5      # пять эталонов — контракты без реализации (34a)
    assert [b for b in _steps(PILOT)] == ["D1", "V1", "K1", "K2", "K3"]


def _steps(root):
    import tomllib
    doc = tomllib.loads((root / "skeleton.toml").read_text(encoding="utf-8"))
    return [b["id"] for b in doc["block"] if "step" in b]


def test_env127_schema_matches_env08():
    """Константы формата — те же, что в env/practice.py: один источник правды по фазам и минутам."""
    env = S.env_practice()
    assert S.KINDS == tuple(env.KINDS)
    assert S.ID_RX == env.ID_RX.pattern
    assert (S.WARMUP_MINUTES, S.INTRO_MINUTES, S.TOTAL_MINUTES) == (env.WARMUP_MINUTES, env.INTRO_MINUTES, env.TOTAL_MINUTES)
    assert (S.CHECKPOINT_COUNT, S.CHECKPOINT_MIN, S.CHECKPOINT_MAX) == (
        env.CHECKPOINT_COUNT, env.CHECKPOINT_MIN, env.CHECKPOINT_MAX)
    assert S.SUB_MINUTES == sum(env.SUB_MINUTES.values())
    assert S.SCHEMA == "practice-skeleton/2" and S.STEP_TYPES == (
        "data-prep", "design", "validate", "estimate", "present", "decide")      # ADR 0043 D2


def test_env127_tokenizer_is_env08():
    """Числа ищет токенизатор env/practice.py: те же слепые зоны, что в ENV-08 C.1."""
    tokens = S.number_tokens("p = 0.4836 · cell-007 · {{n.effect}} · цена 1 234 руб. · x=12%")
    assert [t[0] for t in tokens] == ["0.4836", "1234", "12"]
    assert tokens[2][2] == 1


NEGATIVE = [
    ("no_visualize", _drop(r'^visualize = ".*"\n'), "visualize"),
    ("no_arrive", _drop(r'^arrive = ".*"\n'), "arrive"),
    ("single_approach", lambda r, t: re.sub(r'allowed_approaches = \[\n(?:    ".*",\n)+\]',
                                            'allowed_approaches = [\n    "единственный подход",\n]', t, count=1),
     "allowed_approaches"),
    ("no_machine_check", _sub('machine_checks = ["n_matches_tool", "duration_weeks"]', 'machine_checks = []'),
     "machine_checks"),
    ("unknown_field", lambda r, t: "seed = 42\n" + t, "неизвестное поле 'seed'"),
    ("bad_kind", _sub('kind = "wrapup"', 'kind = "summary"'), "kind = 'summary'"),
    ("bad_role", _sub('role = "method"', 'role = "theory"'), "role = 'theory'"),
    ("bad_step_type", _sub('type = "decide"', 'type = "conclude"'), "type = 'conclude'"),
    ("both_kind_and_role", _sub('id = "M-roles"\nrole = "method"', 'id = "M-roles"\nkind = "intro"\nrole = "method"'),
     "ровно одно из kind"),
    ("duplicate_id", _sub('id = "V1"', 'id = "D1"'), "повторяющийся id"),
    ("id_not_dir", _sub('id = "p2-checkout"', 'id = "another"'), "не совпадает с каталогом"),
    ("step_in_intro", _sub('kind = "checkpoint"\nminutes = 12\ntitle = "Отчёт владельцу"',
                           'kind = "intro"\nminutes = 5\ntitle = "Отчёт владельцу"'),
     "только в checkpoint или self"),
    ("checkpoint_without_step", lambda r, t: re.sub(r"\n\[block\.step\]\ntype = \"decide\"\n[\s\S]*?\n\n", "\n", t, count=1),
     "block 'K3': в checkpoint нет [block.step]"),
    ("phase_order", _sub('kind = "intro"\nminutes = 5\ntitle = "Постановка"',
                         'kind = "wrapup"\nminutes = 5\ntitle = "Постановка"'), "порядок фаз"),
    ("self_between_phases", _sub('kind = "wrapup"\nminutes = 9\ntitle = "Итоги"',
                                 'kind = "self"\nminutes = 25\ntitle = "Итоги"'), "порядок фаз"),
    ("timing_total", _sub('id = "S"\nkind = "wrapup"\nminutes = 9', 'id = "S"\nkind = "wrapup"\nminutes = 10'),
     "нужно 90"),
    ("checkpoint_minutes", _sub('id = "K1"\nkind = "checkpoint"\nminutes = 12', 'id = "K1"\nkind = "checkpoint"\nminutes = 9'),
     "точка — 10–15 минут"),
    ("warmup_minutes", _sub('kind = "warmup"\nminutes = 10', 'kind = "warmup"\nminutes = 9'), "у warmup ровно 10"),
    ("hours_three_needs_pair", _sub("hours = 1.5", "hours = 3.0"), "первая пара"),
    ("bad_requires", _sub("lo = 0.05\nhi = 0.5", "lo = 0.6\nhi = 0.5"), "lo > hi"),
    ("bad_hours", _sub("hours = 1.5", "hours = 2.0"), "hours — 1.5 или 3.0"),
    ("context_whole_tool_block", _sub('    "I",\n', '    "I",\n    "T-size",\n    "M-roles",\n    "W",\n'),
     "context_blocks: 'T-size'"),
    ("context_rubric_part", _sub('    "I",\n', '    "I",\n    "K2.rubric",\n    "rubrics/design.md",\n'),
     "context_blocks: 'K2.rubric' — часть шага называется task или discussion"),
    ("context_missing_block", _sub('    "I",\n', '    "I",\n    "nope",\n'), "такого блока нет"),
    ("bank_outside_warmup", _sub('title = "Постановка"\ntext = "text/I.md"', 'title = "Постановка"\ntext = "text/I.md"\nbank = "02-p2-multiplicity-guardrail.md"'),
     "только в warmup"),
    ("bank_file_missing", _sub('bank = "02-p2-multiplicity-guardrail.md"', 'bank = "no-such-file.md"'), "нет в bank/"),
    ("missing_text", _sub('text = "text/W.md"', 'text = "text/absent.md"'), "файла нет — text/absent.md"),
    ("text_outside_dir", _sub('text = "text/W.md"', 'text = "text/../skeleton.toml"'), "внутри каркаса"),
    ("missing_solution", lambda r, t: (r / "solution" / "K1.py").unlink(), "файла нет — solution/K1.py"),
    ("missing_check", lambda r, t: (r / "check" / "K3.py").unlink(), "файла нет — check/K3.py"),
    ("check_not_described", _sub('machine_checks = ["n_matches_tool", "duration_weeks"]',
                                 'machine_checks = ["n_matches_tool", "totally_new_check"]'), "не описана в check/"),
    ("machine_check_duplicated", _sub('machine_checks = ["counts_match_key", "srm_ok"]',
                                      'machine_checks = ["counts_match_key", "srm_ok", "n_matches_tool"]'), "уже объявлена"),
    ("shared_file", _sub('solution = "solution/V1.py"', 'solution = "solution/D1.py"'), "уже используется"),
    ("unreferenced_file", lambda r, t: (r / "rubrics" / "orphan.md").write_text("# забыли\n", encoding="utf-8"),
     "не указан в skeleton.toml"),
    ("stray_file", lambda r, t: (r / "notes.md").write_text("заметки\n", encoding="utf-8"), "посторонний файл 'notes.md'"),
    ("tool_duplicated", _sub('tool = "ni_test"', 'tool = "z_test_props"'), "уже выдан"),
    ("exercise_in_checkpoint", _sub('role = "tool"\ntitle = "Инструмент: проверка неухудшения"\ntext = "text/T-ni.md"\ntool = "ni_test"',
                                    'role = "exercise"\ntitle = "Проверка неухудшения"\ntext = "text/T-ni.md"\nsolution = "solution/K1.py"'),
     "только в self / warmup"),
    ("empty_text_file", lambda r, t: (r / "text" / "W.md").write_text("", encoding="utf-8"), "файл пуст"),
    ("broken_python", lambda r, t: (r / "check" / "K1.py").write_text("def (:\n", encoding="utf-8"), "не разбирается"),
]


@pytest.mark.parametrize("mutate,expected", [c[1:] for c in NEGATIVE], ids=[c[0] for c in NEGATIVE])
def test_env127_negative(mutate, expected, tmp_path):
    """Каждое типовое нарушение схемы — красная проверка с путём и причиной."""
    report = V.validate(_broken(tmp_path, mutate))
    assert any(expected in r for r in _reasons(report)), _reasons(report)


def test_env127_cli_exit_codes(tmp_path):
    """Обе команды запускаются из корня: 0 на пилоте, 1 на сломанной копии."""
    run = lambda *a, cwd=ROOT: subprocess.run([sys.executable, "-X", "utf8", "-m", *a], cwd=cwd, capture_output=True, text=True, encoding="utf-8")
    assert run("practice_kit.validate", PILOT.as_posix()).returncode == 0
    assert run("practice_kit", "validate", PILOT.as_posix()).returncode == 0
    broken = _broken(tmp_path, _drop(r'^visualize = ".*"\n'))
    proc = run("practice_kit.validate", broken.as_posix())
    assert proc.returncode == 1 and "visualize" in proc.stdout
    strict = run("practice_kit", "validate", PILOT.as_posix(), "--strict")
    assert strict.returncode == 1 and "ПРЕДУПРЕЖД." in strict.stdout
    assert run("practice_kit").returncode == 2


# ---------------------------------------------------------------- ENV-128: контекст

def test_env128_skeleton_has_no_context():
    """Во всех каркасах: нет чисел вне allowed_constants, нет старых сфер и компаний, плейсхолдеры разрешаются."""
    paths = S.skeleton_paths()
    assert paths, "в practice-kit/skeletons нет ни одного каркаса"
    for path in paths:
        report = V.validate(path)
        assert not [r for r in _reasons(report) if "контекст старой практики" in r], path
        assert not [r for r in _reasons(report) if "вне allowed_constants" in r], path
        assert not [r for r in _reasons(report) if "плейсхолдер" in r], path


def test_env128_legacy_list_is_closed_and_real():
    """Список старого контекста закрыт, у каждой строки есть источник; термины самого домена в него не входят."""
    assert len(S.LEGACY_CONTEXT) >= 8
    assert all(re.compile(rx, re.I) and "П" in src for rx, src in S.LEGACY_CONTEXT)
    hits = lambda text: [src for rx, src in S.LEGACY_CONTEXT if re.search(rx, text, re.I)]
    assert hits("сеть дрогери Rossmann") and hits("бронирование отелей") and hits("датасет Online Retail II")
    assert hits("хотели сделать") == []
    domain = "маркетплейс, доставка, самовывоз, даркстор, подписка, чекаут, сборка заказа, промо"
    assert hits(domain) == [], domain


@pytest.mark.parametrize("extra,expected", [
    ("\nНа это уходит 12 минут.\n", "число «12» вне allowed_constants"),
    ("\nЭффект +1.4 п.п. при n = 105 000.\n", "число «+1.4» вне allowed_constants"),
    ("\nСмотри https://example.org/2024/report — там всё есть.\n", None),      # URL токенизатор убирает
    ("\nУровень значимости 0.05 и мощность 0.8.\n", None),                   # константы из allowed_constants
], ids=["integer", "result_number", "url_is_not_number", "allowed_constant"])
def test_env128_number_in_text(extra, expected, tmp_path):
    """Число в тексте каркаса допустимо только из allowed_constants; номер строки — в ошибке."""
    report = V.validate(_broken(tmp_path, _append("text/K1.md", extra)))
    found = [i for i in report.errors if "вне allowed_constants" in i.reason]
    if expected is None:
        assert found == [], _reasons(report)
    else:
        assert found and expected in found[0].reason, _reasons(report)
        assert re.search(r"K1\.md:\d+$", found[0].path), found[0].path      # путь и номер строки


@pytest.mark.parametrize("extra,expected", [
    ("\nСеть дрогери Rossmann запускает тест.\n", "контекст старой практики: «Rossmann»"),
    ("\nЭто как в тревел-сфере: бронирование отелей.\n", "контекст старой практики"),
], ids=["dataset_and_sphere", "travel"])
def test_env128_negative_legacy_context(extra, expected, tmp_path):
    report = V.validate(_broken(tmp_path, _append("text/I.md", extra)))
    assert any(expected in r for r in _reasons(report)), _reasons(report)


@pytest.mark.parametrize("extra,expected", [
    ("{{entities.nope}}", "не разрешается из реестра: имени нет в needs"),
    ("{{n.nope}}", "не разрешается из реестра: ключ не объявлен в NUMBERS"),
    ("{{company.name}}", "неизвестный плейсхолдер"),
    ("{{entities}}", "неизвестный плейсхолдер"),
], ids=["entity", "number", "namespace", "no_namespace"])
def test_env128_negative_unknown_placeholder(extra, expected, tmp_path):
    report = V.validate(_broken(tmp_path, _append("text/I.md", "\n" + extra + "\n")))
    assert any(expected in r for r in _reasons(report)), _reasons(report)


def test_env128_external_registry(tmp_path):
    """С внешним реестром плейсхолдер пространства имён разрешается только из него (сборка, R2)."""
    assert V.validate(PILOT, registry={"case": {"brief"}, "n": _declared_numbers()}).ok
    report = V.validate(PILOT, registry={"case": set()})
    assert any("{{case.brief}} не разрешается из реестра" in r for r in _reasons(report)), _reasons(report)


def _declared_numbers():
    keys = set()
    for path in sorted(PILOT.glob("solution/*.py")) + sorted(PILOT.glob("check/*.py")):
        keys.update(re.findall(r'^\s{4}"([a-z_]+)",', path.read_text(encoding="utf-8"), flags=re.M))
    return keys


# ---------------------------------------------------------------- ENV-129: контракт шага

def test_env129_step_contract():
    """В каждом шаге пилота: подходы, решения студента, проверки, файлы; в self лежат шаги до запуска."""
    import tomllib
    doc = tomllib.loads((PILOT / "skeleton.toml").read_text(encoding="utf-8"))
    steps = {b["id"]: b["step"] for b in doc["block"] if "step" in b}
    assert len(steps) == 5
    assert {b["id"]: b["step"]["type"] for b in doc["block"] if "step" in b} == {
        "D1": "design", "V1": "validate", "K1": "data-prep", "K2": "estimate", "K3": "decide"}
    for sid, st in steps.items():
        assert len(st["allowed_approaches"]) >= 2 and st["student_decides"] and st["machine_checks"], sid
        for f in ("compute", "visualize", "arrive", "question", "artefact"):
            assert st[f].strip(), (sid, f)
        assert not re.search(r"\d", st["arrive"] + st["question"]), f"{sid}: в вопросе и итоге шага — номер кейса, а не метод"
    self_ids = {b["id"] for b in doc["block"] if b.get("kind") == "self"}
    assert self_ids == {"D1", "V1"}                      # до запуска — дома; после запуска — в классе


def test_env129_rubric_template_and_rubrics():
    """Рубрика: 4–6 критериев × 3 уровня, четыре обязательных аспекта — в шаблоне и в каждом шаге пилота."""
    template = V._rubric_table((KIT / "templates" / "rubric.md").read_text(encoding="utf-8"))
    assert len(template[0]) == S.RUBRIC_COLUMNS and S.RUBRIC_MIN <= len(template[1]) <= S.RUBRIC_MAX
    for path in sorted(PILOT.glob("rubrics/*.md")):
        header, rows = V._rubric_table(path.read_text(encoding="utf-8"))
        assert len(header) == 4 and 4 <= len(rows) <= 6, path
        assert all(all(cell for cell in row) for row in rows), path
    assert len(list(PILOT.glob("rubrics/*.md"))) == len(_steps(PILOT))


@pytest.mark.parametrize("extra,expected", [
    ("\nРеализуйте функцию clean_data и верните очищенную таблицу.\n", "заготовка «Реализуйте функцию»"),
    ("\n```python\ndef clean_data(events):\n    raise NotImplementedError()\n```\n", "функция с пустым телом"),
    ("\n```python\ndef report():\n    pass\n```\n", "функция с пустым телом"),
], ids=["phrase", "not_implemented", "pass_body"])
def test_env129_negative_stub_in_checkpoint(extra, expected, tmp_path):
    report = V.validate(_broken(tmp_path, _append("text/K1.md", extra)))
    assert any(expected in r for r in _reasons(report)), _reasons(report)


def test_env129_stub_in_self_is_allowed(tmp_path):
    """В self / warmup упражнение с заготовкой допустимо — правило ENV-129 относится к checkpoint."""
    report = V.validate(_broken(tmp_path, _append("text/D1.md", "\n```python\ndef trial():\n    pass\n```\n")))
    assert not [r for r in _reasons(report) if "заготовк" in r], _reasons(report)


@pytest.mark.parametrize("mutate,expected", [
    (_drop(r"^\| \*\*Решение и следующий шаг\*\*.*\n"), "критериев, а нужно от 4 до 6"),
    (_sub("| **Артефакт** |", "| **Прочее** |"), "нет аспекта «качество артефакта»"),
    (_sub("| Не достигнут | Частично | Достигнут |", "| Не достигнут | Достигнут |"), "4: критерий и три уровня"),
    (_sub("| Таблица полная;", "| |"), "пустая ячейка рубрики"),
], ids=["three_criteria", "missing_aspect", "two_levels", "empty_cell"])
def test_env129_negative_rubric(mutate, expected, tmp_path):
    root = _broken(tmp_path, lambda r, t: t)
    path = root / "rubrics" / "design.md"
    path.write_text(mutate(root, path.read_text(encoding="utf-8")), encoding="utf-8")
    report = V.validate(root)
    assert any(expected in r for r in _reasons(report)), _reasons(report)


def test_env129_negative_no_numbers_key_declared(tmp_path):
    """Ключ {{n.*}} без объявления в NUMBERS эталона не разрешается; объявление — кортеж строк."""
    report = V.validate(_broken(tmp_path, lambda r, t: (
        (r / "solution" / "K1.py").write_text(
            (r / "solution" / "K1.py").read_text(encoding="utf-8").replace('"srm_pvalue"', '"renamed_key"'),
            encoding="utf-8"))))
    assert any("{{n.srm_pvalue}} не разрешается из реестра" in r for r in _reasons(report)), _reasons(report)


# ---------------------------------------------------------------- ENV-140: ноутбуков нет

def test_env140_no_notebooks_in_kit():
    """Ни в git, ни на диске под practice-kit/ нет .ipynb; валидатор ловит ноутбук в каркасе."""
    tracked = subprocess.run(["git", "ls-files", "practice-kit"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    assert tracked.returncode == 0, tracked.stderr
    assert not [p for p in tracked.stdout.split() if p.lower().endswith(".ipynb")]
    assert not [p.as_posix() for p in KIT.rglob("*.ipynb")]
    for path in S.skeleton_paths():
        assert V.validate(path).ok                                        # каркасы валидны и без мутаций


def test_env140_negative_notebook_in_skeleton(tmp_path):
    def mutate(root, text):
        (root / "text" / "out.ipynb").write_text("{}", encoding="utf-8")
    report = V.validate(_broken(tmp_path, mutate))
    assert any("ENV-140" in r for r in _reasons(report)), _reasons(report)
