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
TOPIC_COUNTS = [4, 4, 3, 4, 4, 4, 4, 3]


def _doc():
    return tomllib.loads(TICKETS.read_text(encoding="utf-8"))


def _t_md_topics():
    text = (SKEL / "text" / "T.md").read_text(encoding="utf-8")
    lines = text.splitlines()
    start = next(i for i, l in enumerate(lines) if l.startswith("**Темы"))
    topics = []
    for line in lines[start + 1:]:
        m = re.match(r"^\d+\.\s+(.+?)\s*$", line)
        if not m:
            if topics:
                break
            continue
        topics.append(m.group(1).rstrip("."))
    return topics


def test_i4_tickets_header_topics_and_ids():
    """I4: 30 записей, id p1-01…p1-30 без повторов, 8 тем ровно из text/T.md, распределение 4/4/3/4/4/4/4/3."""
    doc = _doc()
    assert doc["schema"] == S.TICKETS_SCHEMA == "practice-tickets/2"
    assert doc["lecture"] == "01" and doc["practice"] == "p1-clt-delta"
    assert len(doc["ticket"]) == S.TICKET_COUNT == 30
    ids = [c["id"] for c in doc["ticket"]]
    assert ids == [f"p1-{i:02d}" for i in range(1, 31)]
    assert len(set(ids)) == 30
    assert doc["topics"] == _t_md_topics()
    assert len(doc["topics"]) == 8
    counts = [sum(1 for c in doc["ticket"] if c["topic"] == t) for t in doc["topics"]]
    assert counts == TOPIC_COUNTS, counts
    assert all(n >= 3 for n in counts)
    # сквозная нумерация по порядку тем: 01–04, 05–08, 09–11, 12–15, 16–19, 20–23, 24–27, 28–30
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
        assert isinstance(hints, list) and len(hints) >= 1, card["id"]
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
    """Три образцовые карточки §5 — дословно: тема, вопрос, три дескриптора; hints[0] = префикс + бывший follow-up."""
    cards = {c["id"]: c for c in _doc()["ticket"]}
    expected = {
        "p1-01": (
            "Эмпирическая функция распределения и наивный бутстреп",
            "Что такое эмпирическая функция распределения и почему бутстреп-выборка — это выборка из неё с возвращением?",
            "Как изменится бутстреп-выборка, если одно наблюдение в исходной выборке заменить на сильно отличающееся?",
            "Не определяет ЭФР или путает её с теоретической функцией распределения; бутстреп описывает как «взять данные ещё раз».",
            "Определяет ЭФР как долю наблюдений не больше x, но не связывает её с бутстрепом.",
            "ЭФР ставит массу 1/n в каждое наблюдение; бутстреп-выборка — n наблюдений из ЭФР с возвращением, то есть ресемплинг исходной выборки; понимает, почему оценка по бутстрепу сходится к оценке по истинному распределению.",
        ),
        "p1-24": (
            "Кластерный бутстреп",
            "Когда нужен кластерный бутстреп и что именно в нём ресемплируется?",
            "Что изменится в интервале, если ресемплировать не кластеры, а отдельные наблюдения внутри кластеров?",
            "Ресемплирует отдельные наблюдения при зависимых данных; не называет кластеры.",
            "Называет ресемплирование кластеров целиком, но не объясняет, зачем это нужно и что происходит с размером кластера.",
            "Наблюдения внутри кластера зависимы (сессии одного пользователя); ресемплируются кластеры целиком, с возвращением, с сохранением внутренней структуры и размеров; в A/B — кластеры стратифицированы по группам.",
        ),
        "p1-09": (
            "Бутстреп в бутстрепе (двойной)",
            "Зачем нужен двойной бутстреп и что он исправляет по сравнению с перцентильным интервалом?",
            "Каким будет интервал двойного бутстрепа, если перцентильный уже корректен?",
            "Не отличает двойной бутстреп от обычного; не может сказать, что он оценивает.",
            "Говорит, что двойной «точнее», но не объясняет, что внутренний бутстреп оценивает стандартную ошибку статистики.",
            "Внутренний бутстреп оценивает стандартную ошибку статистики в каждом внешнем сэмпле; по t-подобной статистике строится интервал, корректирующий смещение и несимметрию перцентильного интервала; понимает цену по числу вычислений.",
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
    assert "равномерную сходимость эмпирической функции распределения к истинной" in \
        reached_02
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
    """R2-7: нет «выходят на …»/«держит уровень»; p1-15 reached — про рост дисперсии с величиной X."""
    for path in sorted((SKEL).rglob("*")):
        if path.is_file():
            text = path.read_text(encoding="utf-8", errors="ignore")
            assert "выходят на" not in text and "держит уровень" not in text, path
    by_id = {c["id"]: c for c in _doc()["ticket"]}
    reached_15 = next(a["text"] for a in by_id["p1-15"]["criteria"] if a["level"] == 10)
    assert "при росте дисперсии с абсолютной величиной X" in reached_15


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
