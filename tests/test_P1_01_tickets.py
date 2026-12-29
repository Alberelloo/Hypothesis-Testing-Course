"""P1-01: банк устных билетов П1 — `practice-tickets/2` (шкала 0–10, hints), 30 карточек по лекции 01 (I4, N3)."""
import re
import shutil
import sys
import tomllib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from practice_kit import build as B      # noqa: E402
from practice_kit import schema as S     # noqa: E402
from practice_kit import validate as V   # noqa: E402

SKEL = ROOT / "practice-kit" / "skeletons" / "p1-clt-delta"
TICKETS = SKEL / "tickets.toml"
TOPICS = [
    "Эмпирическая функция распределения",
    "Наивный бутстреп",
    "Доверительные интервалы бутстрепа",
    "Бутстреп t-статистики",
    "Бутстреп в бутстрепе (двойной)",
    "Парный бутстреп",
    "Дикий бутстреп",
    "Пуассоновский бутстреп",
    "Кластерный бутстреп",
    "Блочный бутстреп",
    "Применение бутстрепа",
]
TOPIC_COUNTS = [2, 4, 3, 2, 3, 2, 2, 3, 2, 3, 4]


def _doc():
    return tomllib.loads(TICKETS.read_text(encoding="utf-8"))


def test_i4_tickets_header_topics_and_ids():
    """I4: 30 записей, id p1-01…p1-30 без повторов, 11 тем заказчика в его порядке, счётчики 2/4/3/2/3/2/2/3/2/3/4."""
    doc = _doc()
    assert doc["schema"] == S.TICKETS_SCHEMA == "practice-tickets/2"
    assert doc["lecture"] == "01" and doc["practice"] == "p1-clt-delta"
    assert len(doc["ticket"]) == S.TICKET_COUNT == 30
    ids = [c["id"] for c in doc["ticket"]]
    assert ids == [f"p1-{i:02d}" for i in range(1, 31)]
    assert len(set(ids)) == 30
    assert doc["topics"] == TOPICS
    assert len(doc["topics"]) == S.TICKET_TOPICS_COUNT == 11
    counts = [sum(1 for c in doc["ticket"] if c["topic"] == t) for t in doc["topics"]]
    assert counts == TOPIC_COUNTS, counts
    assert all(n >= 1 for n in counts)
    # сквозная нумерация по порядку тем: 01–02, 03–06, 07–09, 10–11, 12–14, 15–16,
    # 17–18, 19–21, 22–23, 24–26, 27–30
    for card in doc["ticket"]:
        assert card["topic"] in doc["topics"]
    seen_topics = []
    for card in doc["ticket"]:
        if not seen_topics or seen_topics[-1] != card["topic"]:
            seen_topics.append(card["topic"])
    assert seen_topics == doc["topics"]


def test_i4_tickets_fields_nonempty_and_criteria_levels():
    """I4 (/2): у записи непустые вопрос, hints и три якоря критериев 0/5/10; числа — только ORG_CONSTANTS."""
    doc = _doc()
    org = set(S.ORG_CONSTANTS)
    allowed = [0.001, 0.05, 0.95, 1.0, 2.0]
    for card in doc["ticket"]:
        assert "followup" not in card, card["id"]
        assert isinstance(card["question"], str) and card["question"].strip(), card["id"]
        hints = card["hints"]
        assert isinstance(hints, list) and len(hints) == 1, card["id"]
        assert all(isinstance(h, str) and h.strip() for h in hints), card["id"]
        crit = card["criteria"]
        assert isinstance(crit, list) and len(crit) == 3, card["id"]
        assert all(set(a) == {"level", "text"} for a in crit), card["id"]
        assert [a["level"] for a in crit] == list(S.TICKET_ANCHORS) == [0, 5, 10], card["id"]
        for anchor in crit:
            assert isinstance(anchor["text"], str) and anchor["text"].strip(), (card["id"], anchor["level"])
            for tok, value, _line in S.number_tokens(anchor["text"]):
                assert value in allowed or tok in org, (card["id"], anchor["level"], tok)
        for field in ("question", "hints"):
            values = card[field] if isinstance(card[field], list) else [card[field]]
            for value in values:
                for tok, num, _line in S.number_tokens(value):
                    assert num in allowed or tok in org, (card["id"], field, tok)


def test_i4_three_sample_cards_are_verbatim():
    """Три карточки новой редакции — дословно: тема, вопрос, один hint и три дескриптора 0/5/10."""
    cards = {c["id"]: c for c in _doc()["ticket"]}
    expected = {
        "p1-01": (
            "Эмпирическая функция распределения",
            "Что такое эмпирическая функция распределения и зачем она нужна для бутстрепа?",
            "Как по одной выборке оценить, какая доля наблюдений меньше заданного порога, и что это даёт для генерации новых выборок?",
            "Не может пояснить, что описывает эмпирическая функция распределения, или путает её с распределением из учебника; не видит, зачем она бутстрепу.",
            "Описывает её как распределение, построенное по имеющимся наблюдениям (какая доля значений не больше порога), но не связывает это с тем, откуда бутстреп берёт новые выборки.",
            "Объясняет своими словами: это ступенчатая функция, которая по выборке отвечает, какая доля наблюдений не превышает данного значения. Понимает, что она служит рабочим приближением неизвестного истинного распределения — из неё бутстреп и тянет новые выборки.",
        ),
        "p1-12": (
            "Бутстреп в бутстрепе (двойной)",
            "Опишите алгоритм двойного бутстрепа",
            "Что оценивает внутренний бутстреп для каждой внешней выборки и почему одной внешней выборки недостаточно?",
            "Не может отличить двойной бутстреп от обычного и описать вложенность.",
            "Описывает, что бутстреп делают дважды, но путает, что происходит внутри внешней выборки и откуда берётся внутренняя оценка разброса.",
            "По шагам: из исходных данных берут внешнюю бутстреп-выборку, внутри неё ещё раз пересэмплируют (внутренний бутстреп), чтобы оценить стандартную ошибку статистики для этой внешней выборки; далее считают нормированную статистику и повторяют внешний цикл много раз. Понимает, что внутренний бутстреп нужен, потому что готовой формулы ошибки нет.",
        ),
        "p1-22": (
            "Кластерный бутстреп",
            "Опишите алгоритм кластерного бутстрепа",
            "Что здесь единица пересэмплирования и почему внутри неё ничего не перемешивается?",
            "Пересэмплирует отдельные строки или не может сказать, что в этом методе является единицей.",
            "Называет, что тянут кластеры целиком, но не оговаривает, что их тянет с возвращением столько же, сколько было, и что все строки кластера идут вместе.",
            "По шагам: данные разбиты на кластеры (например, по пользователям); из кластеров тянут с возвращением столько же кластеров, сколько было, забирая каждый раз все строки выбранного кластера; по собранной выборке считают статистику; повторяют. Понимает, что пересэмплируется именно кластер, а не отдельная строка.",
        ),
    }
    for cid, (topic, q, f, n0, n1, n2) in expected.items():
        c = cards[cid]
        assert c["topic"] == topic
        assert c["question"] == q
        assert "followup" not in c
        assert c["hints"] == ["Если ответ неполный, выясните: " + f]
        assert [a["level"] for a in c["criteria"]] == [0, 5, 10]
        by_level = {a["level"]: a["text"] for a in c["criteria"]}
        assert by_level[0] == n0
        assert by_level[5] == n1
        assert by_level[10] == n2


def test_render_tickets_md_and_validate():
    """`tickets.md` рендерится из банка: 30 заголовков, вопрос, таблица «Балл | Критерий» 0/5/10, подсказки."""
    doc = _doc()
    md = B.render_tickets_md(doc)
    heads = [l for l in md.splitlines() if l.startswith("## p1-")]
    assert len(heads) == 30
    for i, card in enumerate(doc["ticket"]):
        assert heads[i] == f"## {card['id']} · {card['topic']}"
        assert card["question"] in md
        for anchor in card["criteria"]:
            assert anchor["text"] in md
        for hint in card["hints"]:
            assert hint in md
    assert md.count("| Балл | Критерий |") == 30
    assert md.count("| 10 |") == 30
    assert md.count("Подсказки экзаменатору") == 30
    report = V.validate(SKEL)
    assert report.errors == [] and report.warnings == []


def _table_columns(line):
    """Число колонок markdown-строки таблицы: считаются только неэкранированные `|`."""
    parts = re.split(r"(?<!\\)\|", line.strip())
    return len(parts) - 2


def test_r2_3_tickets_md_tables_have_two_columns():
    """R2-3/N9: все таблицы tickets.md — ровно две колонки; p1-02 без сырого `|`; рендер экранирует."""
    doc = _doc()
    by_id = {c["id"]: c for c in doc["ticket"]}
    reached_02 = next(a["text"] for a in by_id["p1-02"]["criteria"] if a["level"] == 10)
    assert "|" not in reached_02
    assert "одновременно по всему диапазону значений" in reached_02
    md = B.render_tickets_md(doc)
    tlines = [l for l in md.splitlines() if l.lstrip().startswith("|")]
    assert len(tlines) == 30 * 5                       # шапка, разделитель и 3 строки уровней на карточку
    assert all(_table_columns(l) == 2 for l in tlines), [l for l in tlines if _table_columns(l) != 2]
    # рендер экранирует `|`, если он всё же пришёл (валидатор такие данные не пропустит)
    bad = json.loads(json.dumps(doc))
    bad["ticket"][0]["question"] += " a | b"
    escaped = B.render_tickets_md(bad)
    assert "a \\| b" in escaped
    assert all(_table_columns(l) == 2 for l in escaped.splitlines() if l.lstrip().startswith("|"))


def test_r2_3_tickets_validator_forbids_pipe_and_newline(tmp_path):
    """R2-3/N9: сырой `|` и перевод строки в question/hints/criteria — ошибка валидатора."""
    for name, mutate, needle in (
        ("pipe", lambda t: re.sub(r"(?m)^question = '([^']*)'$",
                                   lambda m: m.group(0)[:-1] + " |'", t, count=1), "символ |"),
        ("newline", lambda t: re.sub(
            r"(?m)^question = '([^']*)'$",
            lambda m: "question = '''" + m.group(1) + "\nвторая строка'''", t, count=1), "перевод строки"),
    ):
        copy = tmp_path / name / "p1-clt-delta"
        shutil.copytree(SKEL, copy)
        p = copy / "tickets.toml"
        new = mutate(p.read_text(encoding="utf-8"))
        assert new != p.read_text(encoding="utf-8")
        p.write_text(new, encoding="utf-8")
        r = V.validate(copy)
        assert any(needle in i.reason for i in r.errors), (name, [i.reason for i in r.errors])


def test_r2_7_wording_is_uniform():
    """R2-7: нет «выходят на …»/«держит уровень»; три якоря карточки — три разных текста."""
    for path in sorted((SKEL).rglob("*")):
        if path.is_file():
            text = path.read_text(encoding="utf-8", errors="ignore")
            assert "выходят на" not in text and "держит уровень" not in text, path
    for card in _doc()["ticket"]:
        texts = [a["text"] for a in card["criteria"]]
        assert len(set(texts)) == 3, card["id"]


def test_n3_tickets_negative(tmp_path):
    """N3: 29 записей / topic вне topics / lecture ≠ ticket_lecture — красный валидатор."""
    for name, mutate, needle in (
        ("count", lambda t: "[[ticket]]".join(t.split("[[ticket]]")[:-1]).rstrip() + "\n", "записей 29"),
        ("topic", lambda t: t.replace("topic = 'Кластерный бутстреп'", "topic = 'Нет такой темы'", 1),
         "не входит в topics"),
        ("lecture", lambda t: t.replace("lecture = '01'", "lecture = '02'", 1), "lecture = '02'"),
    ):
        copy = tmp_path / name / "p1-clt-delta"
        shutil.copytree(SKEL, copy)
        p = copy / "tickets.toml"
        p.write_text(mutate(p.read_text(encoding="utf-8")), encoding="utf-8")
        r = V.validate(copy)
        assert any(needle in i.reason for i in r.errors), (name, [i.reason for i in r.errors])
