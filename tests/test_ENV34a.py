"""ENV-34a: формат каркаса практики, валидатор и пилотный каркас.

Инварианты:
  ENV-127 — схема каркаса: закрытые множества, обязательные поля, уникальные id, файлы на месте, порядок фаз и минуты;
  ENV-128 — в каркасе нет контекста старых практик и чисел вне allowed_constants; плейсхолдеры разрешаются из реестра;
  ENV-129 — контракт крупного шага; в checkpoint нет заготовки «реализуй функцию»;
  ENV-140 — под practice-kit/ в git нет .ipynb;
  ENV-34c-fix — `NUMBERS` эталонов читается одним `ast`-разбором в валидаторе и сборщике: любая корректная
  раскладка (кортеж в одну строку включительно) проходит обе стороны, негодное объявление красит обе с одной причиной.
"""
import ast
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))            # pytest не кладёт корень репозитория в sys.path

from practice_kit import build as B      # noqa: E402
from practice_kit import schema as S      # noqa: E402
from practice_kit import validate as V    # noqa: E402

KIT = ROOT / "practice-kit"
LEGACY = KIT / "skeletons" / "p7-final"
PILOT = KIT / "skeletons" / "p6-cluster"
P7 = KIT / "skeletons" / "p7-final"
BuildError = B.BuildError


def _reasons(report):
    return [i.reason for i in report.errors]


def _broken(tmp_path, mutate):
    """Копия пилота с одной мутацией: `mutate(root, text) -> новый текст skeleton.toml` (или правит файлы)."""
    root = tmp_path / LEGACY.name
    shutil.copytree(LEGACY, root)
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
    """Пилот проходит валидатор: схему, файлы, порядок фаз и минуты; каждый контракт шага реализован."""
    report = V.validate(LEGACY)
    assert report.errors == [], _reasons(report)
    # ENV-34b: раньше здесь было «ровно 5 предупреждений — эталоны-контракты без реализации» (переходное
    # состояние 34a). Реализация написана, ожидание усилено: предупреждений 0, и у каждого шага эталон
    # и проверка — не пустые и без заглушек (было: 5 предупреждений допускали отсутствие реализации).
    assert report.ok and len(report.warnings) == 0, [i.reason for i in report.warnings]
    assert [b for b in _steps(LEGACY)] == ["L1", "D1", "A1", "K1", "K2", "K3"]
    for step in _steps(LEGACY):
        for kind in ("solution", "check"):
            path = LEGACY / kind / f"{step}.py"
            source = path.read_text(encoding="utf-8")
            body = source.split('"""', 2)[2].strip()            # код после docstring-контракта
            assert body and "NotImplementedError" not in source and not re.search(r"^\s*pass\s*$", source, re.M), path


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
    # P1-01 (ADR 0056): /3 — паритет констант с env/practice.py; /2 остаётся замороженным
    assert S.SCHEMA_V3 == "practice-skeleton/3"
    assert S.KINDS_V3 == tuple(env.KINDS_V3)
    assert S.ROLES_V3 == ("method", "tool")
    assert (S.TICKETS_SCHEMA, S.TICKET_COUNT, S.TICKET_ANCHORS) == ("practice-tickets/2", 30, (0, 5, 10))
    # P1-03 (ADR 0058): /4 — паритет констант с env/practice.py; /2 и /3 заморожены
    assert S.SCHEMA_V4 == "practice-skeleton/4"
    assert S.KINDS_V4 == tuple(env.KINDS_V4) == ("brief", "data", "task", "criteria", "case")
    assert S.STUDENT_KINDS_V4 == tuple(env.STUDENT_KINDS_V4) == ("brief", "data", "task", "criteria")
    assert S.ROLES_V4 == S.ROLES_V3 == ("method", "tool")
    # P1-07: /4 добавляет checks_mode (по умолчанию "cells" — прежнее поведение ячеек check)
    assert S.TOP_KEYS_V4 == S.TOP_KEYS_V3 | {"checks_mode", "extra_rubrics", "tools"} and S.PHASE_KEYS_V4 == S.PHASE_KEYS_V3
    assert S.SOLUTION_FIELD_TITLE == "# Решение" and S.SOLUTION_FIELD_CELLS == 3


def test_p1_01_v3_org_texts_numbers_only_closed_set():
    """P1-03: в /4-каркасах организационные тексты не содержат чисел вне allowed ∪ ORG_CONSTANTS.

    /3 заморожен без носителя: его оргтексты остаются в синтетических тестах env, а единственный
    реальный каркас П1 теперь /4.
    """
    import tomllib
    found_v3 = found_v4 = 0
    for path in S.skeleton_paths():
        doc = tomllib.loads(path.read_text(encoding="utf-8"))
        if doc.get("schema") == S.SCHEMA_V3:
            found_v3 += 1
            org_kinds = ("brief", "ticket", "submission")
        elif doc.get("schema") == S.SCHEMA_V4:
            found_v4 += 1
            org_kinds = tuple(S.STUDENT_KINDS_V4)
        else:
            continue
        root = path.parent
        allowed = {float(x) for x in doc["allowed_constants"]}
        org = set(S.ORG_CONSTANTS)
        for bid, block in ((b["id"], b) for b in doc["block"] if b.get("kind") in org_kinds):
            text = (root / block["text"]).read_text(encoding="utf-8")
            for tok, value, _line in S.number_tokens(text):
                assert value in allowed or tok in org, (path, bid, tok)
            assert "{{n." not in text, (path, bid)
        assess = root / "assessment.md"
        if assess.is_file():
            for tok, value, _line in S.number_tokens(assess.read_text(encoding="utf-8")):
                assert value in allowed or tok in org, (path, "assessment", tok)
    assert found_v3 == 0, "/3 заморожен без носителя: реальных /3-каркасов нет"
    assert found_v4 == 6, "PF-6: /4 — П1–П6"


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
    ("no_machine_check", _sub('machine_checks = ["counts_consistent", "orders_match_events", "srm_ok", "diagnosis_complete"]', 'machine_checks = []'),
     "machine_checks"),
    ("unknown_field", lambda r, t: "seed = 42\n" + t, "неизвестное поле 'seed'"),
    ("bad_kind", _sub('kind = "wrapup"', 'kind = "summary"'), "kind = 'summary'"),
    ("bad_role", _sub('role = "method"', 'role = "theory"'), "role = 'theory'"),
    ("bad_step_type", _sub('type = "decide"', 'type = "conclude"'), "type = 'conclude'"),
    ("both_kind_and_role", _sub('id = "M-srm"\nrole = "method"', 'id = "M-srm"\nkind = "intro"\nrole = "method"'),
     "ровно одно из kind"),
    ("duplicate_id", _sub('id = "K2"', 'id = "K1"'), "повторяющийся id"),
    ("id_not_dir", _sub('id = "p7-final"', 'id = "another"'), "не совпадает с каталогом"),
    ("step_in_intro", _sub('kind = "checkpoint"\nminutes = 12\ntitle = "Графики и таблица к решению"',
                           'kind = "intro"\nminutes = 5\ntitle = "Сколько кластеров нужно"'),
     "только в checkpoint или self"),
    ("checkpoint_without_step", lambda r, t: re.sub(r"\n\[block\.step\]\ntype = \"decide\"\n[\s\S]*?\n\n", "\n", t, count=1),
     "block 'K3': в checkpoint нет [block.step]"),
    ("phase_order", _sub('kind = "intro"\nminutes = 5\ntitle = "Постановка"',
                         'kind = "wrapup"\nminutes = 5\ntitle = "Постановка"'), "порядок фаз"),
    ("self_between_phases", _sub('kind = "wrapup"\nminutes = 3\ntitle = "Итоги"',
                                 'kind = "self"\nminutes = 25\ntitle = "Итоги"'), "порядок фаз"),
    ("timing_total", _sub('id = "S"\nkind = "wrapup"\nminutes = 3', 'id = "S"\nkind = "wrapup"\nminutes = 4'),
     "нужно 90"),
    ("checkpoint_minutes", _sub('id = "K2"\nkind = "checkpoint"\nminutes = 12', 'id = "K2"\nkind = "checkpoint"\nminutes = 9'),
     "точка — 10–15 минут"),
    ("warmup_minutes", _sub('kind = "warmup"\nminutes = 10', 'kind = "warmup"\nminutes = 9'), "у warmup ровно 10"),
    ("bad_requires", _sub("lo = 0.05\nhi = 0.5", "lo = 0.6\nhi = 0.5"), "lo > hi"),
    ("bad_hours", _sub("hours = 3.0", "hours = 2.0"), "hours — 1.5 или 3.0"),
    ("context_whole_tool_block", _sub('    "I",\n', '    "I",\n    "T-size",\n    "M-srm",\n    "W",\n'),
     "context_blocks: 'T-size'"),
    ("context_rubric_part", _sub('    "I",\n', '    "I",\n    "K2.rubric",\n    "rubrics/design.md",\n'),
     "context_blocks: 'K2.rubric' — часть шага называется task или discussion"),
    ("context_missing_block", _sub('    "I",\n', '    "I",\n    "nope",\n'), "такого блока нет"),
    ("bank_outside_warmup", _sub('title = "Постановка"\ntext = "text/I.md"', 'title = "Постановка"\ntext = "text/I.md"\nbank = "06-p7-decision.md"'),
     "только в warmup"),
    ("bank_file_missing", _sub('bank = "06-p7-decision.md"', 'bank = "no-such-file.md"'), "нет в bank/"),
    ("missing_text", _sub('text = "text/W.md"', 'text = "text/absent.md"'), "файла нет — text/absent.md"),
    ("text_outside_dir", _sub('text = "text/W.md"', 'text = "text/../skeleton.toml"'), "внутри каркаса"),
    ("missing_solution", lambda r, t: (r / "solution" / "K1.py").unlink(), "файла нет — solution/K1.py"),
    ("missing_check", lambda r, t: (r / "check" / "K3.py").unlink(), "файла нет — check/K3.py"),
    ("check_not_described", _sub('machine_checks = ["counts_consistent", "orders_match_events", "srm_ok", "diagnosis_complete"]',
                                 'machine_checks = ["counts_consistent", "orders_match_events", "srm_ok", "totally_new_check"]'), "не описана в check/"),
    ("machine_check_duplicated", _sub('machine_checks = ["counts_consistent", "orders_match_events", "srm_ok", "diagnosis_complete"]',
                                      'machine_checks = ["counts_consistent", "orders_match_events", "srm_ok", "diagnosis_complete", "decision_follows_rule"]'), "уже объявлена"),
    ("shared_file", _sub('solution = "solution/A1.py"', 'solution = "solution/L1.py"'), "уже используется"),
    ("unreferenced_file", lambda r, t: (r / "rubrics" / "orphan.md").write_text("# забыли\n", encoding="utf-8"),
     "не указан в skeleton.toml"),
    ("stray_file", lambda r, t: (r / "notes.md").write_text("заметки\n", encoding="utf-8"), "посторонний файл 'notes.md'"),
    ("tool_duplicated", _sub('tool = "sample_size"', 'tool = "z_test_props"'), "уже выдан"),
    ("exercise_in_checkpoint", _sub('role = "method"\ntitle = "Снижение дисперсии: стратификация и CUPED"\ntext = "text/M-variance.md"',
                                    'role = "exercise"\ntitle = "Снижение дисперсии: стратификация и CUPED"\ntext = "text/M-variance.md"\nsolution = "solution/K1.py"'),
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
    assert run("practice_kit.validate", LEGACY.as_posix()).returncode == 0
    assert run("practice_kit", "validate", LEGACY.as_posix()).returncode == 0
    broken = _broken(tmp_path, _drop(r'^visualize = ".*"\n'))
    proc = run("practice_kit.validate", broken.as_posix())
    assert proc.returncode == 1 and "visualize" in proc.stdout
    # ENV-34b: раньше ожидали «--strict на пилоте — rc 1 из-за предупреждений о контрактах без реализации»
    # (переходное состояние 34a). Реализация написана, ожидание усилено: --strict на полном каркасе — rc 0;
    # rc 1 под --strict сохранён и проверен на двух сломанных копиях — с ошибкой и только с предупреждением.
    strict = run("practice_kit", "validate", LEGACY.as_posix(), "--strict")
    assert strict.returncode == 0 and "предупреждений — 0" in strict.stdout, strict.stdout
    broken_strict = run("practice_kit", "validate", broken.as_posix(), "--strict")
    assert broken_strict.returncode == 1 and "visualize" in broken_strict.stdout
    # self-фаза вне бюджета 20–30 мин (30 → 35), сумма self остаётся 90 (35 + 25 + 30) — только предупреждение
    warn_only = _broken(tmp_path / "warn", lambda r, t: t.replace("minutes = 30", "minutes = 35", 1)
                        .replace("minutes = 30", "minutes = 25", 1))
    assert run("practice_kit.validate", warn_only.as_posix()).returncode == 0
    warned = run("practice_kit", "validate", warn_only.as_posix(), "--strict")
    assert warned.returncode == 1 and "ПРЕДУПРЕЖД." in warned.stdout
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
    assert V.validate(LEGACY, registry={"case": {"brief", "units"}, "n": _declared_numbers()}).ok
    report = V.validate(LEGACY, registry={"case": set()})
    assert any("{{case.brief}} не разрешается из реестра" in r for r in _reasons(report)), _reasons(report)


def _declared_numbers():
    keys = set()
    for path in sorted(LEGACY.glob("solution/*.py")) + sorted(LEGACY.glob("check/*.py")):
        keys.update(re.findall(r'^\s{4}"([a-z_]+)",', path.read_text(encoding="utf-8"), flags=re.M))
    return keys


# ---------------------------------------------------------------- ENV-129: контракт шага

def test_env129_step_contract():
    """В каждом шаге пилота: подходы, решения студента, проверки, файлы; в self лежат шаги до запуска."""
    import tomllib
    doc = tomllib.loads((LEGACY / "skeleton.toml").read_text(encoding="utf-8"))
    steps = {b["id"]: b["step"] for b in doc["block"] if "step" in b}
    assert len(steps) == 6
    assert {b["id"]: b["step"]["type"] for b in doc["block"] if "step" in b} == {
        "L1": "data-prep", "D1": "design", "A1": "validate", "K1": "estimate", "K2": "present", "K3": "decide"}
    for sid, st in steps.items():
        assert len(st["allowed_approaches"]) >= 2 and st["student_decides"] and st["machine_checks"], sid
        for f in ("compute", "visualize", "arrive", "question", "artefact"):
            assert st[f].strip(), (sid, f)
        assert not re.search(r"\d\d", st["arrive"] + st["question"]), f"{sid}: в вопросе и итоге шага — номер кейса, а не метод"
    self_ids = {b["id"] for b in doc["block"] if b.get("kind") == "self"}
    assert self_ids == {"L1", "D1", "A1"}                # p7-final legacy /2: self-фазы до пары


def test_env129_rubric_template_and_rubrics():
    """Рубрика: 4–6 критериев × 3 уровня, четыре обязательных аспекта — в шаблоне и в каждом шаге пилота."""
    template = V._rubric_table((KIT / "templates" / "rubric.md").read_text(encoding="utf-8"))
    assert len(template[0]) == S.RUBRIC_COLUMNS and S.RUBRIC_MIN <= len(template[1]) <= S.RUBRIC_MAX
    for path in sorted(LEGACY.glob("rubrics/*.md")):
        header, rows = V._rubric_table(path.read_text(encoding="utf-8"))
        assert len(header) == 4 and 4 <= len(rows) <= 6, path
        assert all(all(cell for cell in row) for row in rows), path
    assert len(list(LEGACY.glob("rubrics/*.md"))) == len(_steps(LEGACY))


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
    report = V.validate(_broken(tmp_path, _append("text/L1.md", "\n```python\ndef trial():\n    pass\n```\n")))
    assert not [r for r in _reasons(report) if "заготовк" in r], _reasons(report)


@pytest.mark.parametrize("mutate,expected", [
    (_drop(r"^\| \*\*Решение и следующий шаг\*\*.*\n"), "критериев, а нужно от 4 до 6"),
    (_sub("| **Артефакт** |", "| **Прочее** |"), "нет аспекта «качество артефакта»"),
    (_sub("| Не достигнут | Частично | Достигнут |", "| Не достигнут | Достигнут |"), "4: критерий и три уровня"),
    (_sub("| Подход к расчёту размера выборки не выбран |", "| |"), "пустая ячейка рубрики"),
], ids=["three_criteria", "missing_aspect", "two_levels", "empty_cell"])
def test_env129_negative_rubric(mutate, expected, tmp_path):
    root = _broken(tmp_path, lambda r, t: t)
    path = root / "rubrics" / "design.md"
    path.write_text(mutate(root, path.read_text(encoding="utf-8")), encoding="utf-8")
    report = V.validate(root)
    assert any(expected in r for r in _reasons(report)), _reasons(report)


def test_env129_negative_no_numbers_key_declared(tmp_path):
    """Ключ {{n.*}} без объявления в NUMBERS эталона не разрешается; объявление — кортеж строк."""
    # ENV-34b: мутация дописывает в копию text/K1.md ссылку на {{n.srm_pvalue}} и только затем переименовывает
    # ключ — иначе проверка тривиальна. После 34b числа-результаты живут в блоках стадии text, и в text/*.md
    # каркаса ссылок на {{n.*}} нет (в S.md число-эталон оставался бы в студенческой версии — утечка по C.1).
    # Инвариант валидатора тот же; добавлен контроль: та же дописанная ссылка при объявленном ключе проходит.
    link = "\nЭталон: эффект — {{n.effect_primary}}.\n"

    def mutate(root, text):
        task = root / "text" / "K1.md"
        task.write_text(task.read_text(encoding="utf-8") + link, encoding="utf-8")
        solution = root / "solution" / "K1.py"
        solution.write_text(solution.read_text(encoding="utf-8").replace('"effect_primary"', '"renamed_key"'),
                            encoding="utf-8")

    assert V.validate(_broken(tmp_path / "control", _append("text/K1.md", link))).errors == []   # контроль: ключ объявлен
    report = V.validate(_broken(tmp_path / "broken", mutate))
    assert any("{{n.effect_primary}} не разрешается из реестра" in r for r in _reasons(report)), _reasons(report)


# ---------------------------------------------------------------- ENV-140: ноутбуков нет

def test_env140_no_notebooks_in_kit():
    """Ни в git, ни на диске под practice-kit/ нет .ipynb; валидатор ловит ноутбук в каркасе."""
    tracked = subprocess.run(["git", "ls-files", "practice-kit"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    assert tracked.returncode == 0, tracked.stderr
    assert not [p for p in tracked.stdout.split() if p.lower().endswith(".ipynb")]
    # ENV-34b: раньше искали .ipynb по всему practice-kit/ на диске (переходное состояние: до сборщика
    # единственное место ноутбуков — исходники). Сборщик 34b кладёт собранные ноутбуки в practice-kit/out/
    # (игнорируется git), поэтому на диске ищем во всех источниках, кроме out/, и добавили проверку,
    # что out/ действительно исключён из git: это сильнее прежнего (раньше сам факт исключения не проверялся).
    on_disk = [p.as_posix() for p in KIT.rglob("*.ipynb") if p.relative_to(KIT).parts[0] != "out"]
    assert not on_disk, on_disk
    assert (KIT / ".gitignore").read_text(encoding="utf-8").split() == ["out/"]
    ignored = subprocess.run(["git", "check-ignore", "-q", "practice-kit/out/x.ipynb"], cwd=ROOT)
    assert ignored.returncode == 0, "practice-kit/out/ должен игнорироваться git"
    for path in S.skeleton_paths():
        assert V.validate(path).ok                                        # каркасы валидны и без мутаций


def test_env140_negative_notebook_in_skeleton(tmp_path):
    def mutate(root, text):
        (root / "text" / "out.ipynb").write_text("{}", encoding="utf-8")
    report = V.validate(_broken(tmp_path, mutate))
    assert any("ENV-140" in r for r in _reasons(report)), _reasons(report)


# ---------------------------------------------------------------- ENV-34c-fix: единый разбор NUMBERS
# До правки валидатор читал NUMBERS через ast (любая раскладка), сборщик — построчной регэксплой; кортеж в одну
# строку проходил валидатор и падал на сборке. Теперь обе стороны читают объявление функцией `V.numbers_keys`
# и отвергают его по правилу `V.numbers_problem`. Оракул «ключи NUMBERS = ключи publish() в коде эталона»
# независим от разбора.

NUMBERS_FORMS = [
    ("multi_line", 'NUMBERS = (\n    "rows_raw",\n    "dup_rows",\n)\n', [(2, "rows_raw"), (3, "dup_rows")]),
    ("multi_line_no_trailing_comma", 'NUMBERS = (\n    "rows_raw",\n    "dup_rows"\n)\n', [(2, "rows_raw"), (3, "dup_rows")]),
    ("one_line", 'NUMBERS = ("rows_raw", "dup_rows")\n', [(1, "rows_raw"), (1, "dup_rows")]),
    ("one_line_trailing_comma", 'NUMBERS = ("rows_raw", "dup_rows",)\n', [(1, "rows_raw"), (1, "dup_rows")]),
    ("one_line_list", 'NUMBERS = ["rows_raw", "dup_rows"]\n', [(1, "rows_raw"), (1, "dup_rows")]),
    ("one_line_annotated", 'NUMBERS: tuple = ("rows_raw", "dup_rows")\n', [(1, "rows_raw"), (1, "dup_rows")]),
    ("close_paren_on_last_item", 'NUMBERS = (\n    "rows_raw",\n    "dup_rows")\n', [(2, "rows_raw"), (3, "dup_rows")]),
    ("wrapped_pair", 'NUMBERS = ("rows_raw",\n             "dup_rows")\n', [(1, "rows_raw"), (2, "dup_rows")]),
]


@pytest.mark.parametrize("source,expected", [f[1:] for f in NUMBERS_FORMS], ids=[f[0] for f in NUMBERS_FORMS])
def test_env34c_fix_numbers_forms_parse_the_same(source, expected):
    """ENV-34c-fix: кортеж или список строк в любой раскладке читается одинаково — с номерами строк ключей; проблем нет."""
    decl = V.numbers_keys(ast.parse(source))
    assert decl.line == 1 and decl.keys == expected
    assert V.numbers_problem(decl) is None
    assert V.numbers_keys(ast.parse("x = 1\n")) is None                   # объявления нет — None, а не []


def _publish_mismatch(root):
    """Эталоны копии каркаса, у которых ключи NUMBERS разошлись с ключами, которые код публикует `publish("…")`:
    `[(файл, публикуется, но не объявлено, объявлено, но не публикуется)]`."""
    out = []
    for path in sorted(root.glob("solution/*.py")):
        source = path.read_text(encoding="utf-8")
        declared = [key for _line, key in V.numbers_keys(ast.parse(source)).keys]
        published = re.findall(r'publish(?:_p6)?\(\s*"([a-z_][a-z0-9_]*)"', source)
        assert len(set(published)) == len(published), (path, "ключ публикуется дважды")
        if sorted(declared) != sorted(published):
            out.append((path.name, sorted(set(published) - set(declared)), sorted(set(declared) - set(published))))
    return out


@pytest.mark.parametrize("skel", [PILOT, P7], ids=["p6-cluster", "p7-final"])
def test_env34c_fix_numbers_equal_published_keys(skel):
    """ENV-34c-fix: ключи NUMBERS каждого эталона — ровно те, что код публикует (оракул независим от разбора);
    L1 каркаса П7 — пятнадцать ключей дословно по файлу."""
    assert _publish_mismatch(skel) == []
    l1 = V.numbers_keys(ast.parse((P7 / "solution" / "L1.py").read_text(encoding="utf-8")))
    assert [key for _line, key in l1.keys] == [
        "rows_raw", "dup_rows", "rows_after_dups", "users_excluded", "rows_clean", "both_rows", "mismatch_rows",
        "n_orders", "n_users", "n_a", "n_b", "share_b_hat", "srm_pvalue", "srm_segments", "srm_min_pvalue"]


def _numbers_node(tree):
    return next(n for n in tree.body if isinstance(n, ast.Assign)
                and any(isinstance(t, ast.Name) and t.id == "NUMBERS" for t in n.targets))


def _replace_numbers(path, text):
    """Заменить оператор `NUMBERS = (...)` файла на одну строку `text` (пусто — убрать оператор)."""
    lines = path.read_text(encoding="utf-8").split("\n")
    node = _numbers_node(ast.parse("\n".join(lines)))
    lines[node.lineno - 1:node.end_lineno] = [text] if text else []
    path.write_text("\n".join(lines), encoding="utf-8")


def _one_line_numbers(root):
    """В копии каркаса `NUMBERS` каждого эталона переписан кортежем в одну строку — ключи и остальной файл те же."""
    for path in sorted(root.glob("solution/*.py")):
        keys = [key for _line, key in V.numbers_keys(ast.parse(path.read_text(encoding="utf-8"))).keys]
        _replace_numbers(path, "NUMBERS = (" + ", ".join(f'"{k}"' for k in keys) + ")")


@pytest.mark.parametrize("skel", [PILOT, P7], ids=["p6-cluster", "p7-final"])
def test_env34c_fix_one_line_form_passes_validator_and_builder(skel, tmp_path):
    """ENV-34c-fix: кортеж в одну строку валидатор пропускает, и сборщик читает из него те же ключи, что из
    многострочного; `--strict`-эквивалент — ошибок и предупреждений нет."""
    one_line = tmp_path / skel.name
    shutil.copytree(skel, one_line)
    _one_line_numbers(one_line)
    assert all(len([l for l in p.read_text(encoding="utf-8").split("\n") if l.startswith("NUMBERS = (")]) == 1
               for p in one_line.glob("solution/*.py"))
    registry = {"n": {key for keys in B.declared_numbers(skel).values() for key in keys}}
    report = V.validate(one_line, registry=registry)
    assert report.errors == [] and report.warnings == [], _reasons(report) + [i.reason for i in report.warnings]
    assert B.declared_numbers(one_line) == B.declared_numbers(skel)
    assert B.declared_numbers(one_line)                                 # контроль: словарь не пуст


NUMBERS_NEGATIVE = [
    ("removed", "", V.NUMBERS_MISSING),
    ("empty_tuple", "NUMBERS = ()", V.NUMBERS_EMPTY),
    ("empty_list", "NUMBERS = []", V.NUMBERS_EMPTY),
    ("duplicate", 'NUMBERS = ("n_plan", "n_plan")', "объявлен дважды"),
    ("bad_name", 'NUMBERS = ("N_plan",)', "имя [a-z][a-z0-9_]*"),
    ("not_strings", "NUMBERS = (1, 2)", V.NUMBERS_FORM),
    ("not_literal", "NUMBERS = KEYS", V.NUMBERS_FORM),
    ("starred", 'NUMBERS = (*OTHER, "n_plan")', V.NUMBERS_FORM),
]


@pytest.mark.parametrize("text,expected", [c[1:] for c in NUMBERS_NEGATIVE], ids=[c[0] for c in NUMBERS_NEGATIVE])
def test_env34c_fix_negative_numbers_validator_and_builder_agree(text, expected, tmp_path, monkeypatch):
    """ENV-34c-fix: негодное объявление NUMBERS в эталоне шага красит валидатор и сборщик с одной причиной —
    в том числе убранное объявление и пустой кортеж (детектор «убрать числа → красный»). Сборка падает на
    чтении объявления, до генерации данных."""
    root = _broken(tmp_path, lambda r, t: _replace_numbers(r / "solution" / "K1.py", text))
    assert any(expected in r for r in _reasons(V.validate(root))), _reasons(V.validate(root))
    with pytest.raises(BuildError, match=re.escape(expected)):
        B.declared_numbers(root)
    load = B.load_inputs
    monkeypatch.setattr(B, "load_inputs", lambda case_path: {**load(case_path), "skel_dir": root})
    with pytest.raises(BuildError, match=re.escape(expected)):
        B.build("p7-final-ecom", out=tmp_path / "out", reviewer="tests/test_ENV34a.py")


def test_env34c_fix_detector_removed_key_is_red(tmp_path):
    """ENV-34c-fix, детектор: из NUMBERS убран один ключ, а код его публикует — оракул «NUMBERS = publish» красный
    ровно по этому ключу; контроль без мутации — пусто."""
    def mutate(root, text):
        path = root / "solution" / "K1.py"
        keys = [key for _line, key in V.numbers_keys(ast.parse(path.read_text(encoding="utf-8"))).keys]
        assert len(keys) >= 2
        _replace_numbers(path, "NUMBERS = (" + ", ".join(f'"{k}"' for k in keys[1:]) + ")")
    assert _publish_mismatch(_broken(tmp_path / "control", lambda r, t: t)) == []
    missing = _publish_mismatch(_broken(tmp_path / "broken", mutate))
    assert len(missing) == 1 and len(missing[0][1]) == 1 and missing[0][2] == [], missing


@pytest.mark.slow
def test_env34c_fix_one_line_form_builds_same_numbers(tmp_path, monkeypatch):
    """ENV-34c-fix (slow): сборка пилота с однострочным NUMBERS проходит и даёт тот же numbers.json (sha256
    в манифесте) и те же таблицы, что сборка исходного каркаса, — раскладка объявления на числа не влияет."""
    one_line = KIT / "out" / f"env34c-fix-{tmp_path.name}" / LEGACY.name     # под practice-kit/: манифест пишет
    shutil.copytree(LEGACY, one_line)                                        # пути исходников относительно корня
    try:
        _one_line_numbers(one_line)
        load, load_blocks = B.load_inputs, B.enrich.load_blocks
        # Сторож «блоки устарели» (enrich._sources) сверяет пути источников относительно корня репозитория;
        # копия лежит в out/, поэтому provenance стадии text считаем по исходному каркасу (его skeleton.toml
        # идентичен копии), а n_keys — по копии: тест изолирует раскладку NUMBERS.
        monkeypatch.setattr(B, "load_inputs", lambda case_path: {**load(case_path), "skel_dir": one_line})
        monkeypatch.setattr(B.enrich, "load_blocks",
                            lambda inp, n_keys, allowed: load_blocks({**inp, "skel_dir": LEGACY}, n_keys, allowed))
        a = B.build("p7-final-ecom", out=tmp_path / "a", reviewer="tests/test_ENV34a.py")["manifest"]
        monkeypatch.setattr(B, "load_inputs", load)
        monkeypatch.setattr(B.enrich, "load_blocks", load_blocks)
        b = B.build("p7-final-ecom", out=tmp_path / "b", reviewer="tests/test_ENV34a.py")["manifest"]
    finally:
        shutil.rmtree(one_line.parent)
    assert a["numbers_sha256"] == b["numbers_sha256"] and a["truth_sha256"] == b["truth_sha256"]
    assert [t["sha256"] for t in a["tables"]] == [t["sha256"] for t in b["tables"]]
