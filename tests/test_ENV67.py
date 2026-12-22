"""ENV-67 — раздел «## Источники» в конце каждой лекции Курса I (спека specs/ENV-67.md; решение — ADR 0042, «Слой ENV-67»).

Инварианты:
ENV67-1 (наличие): в каждом из 17 lecture.ipynb последняя ячейка — markdown с заголовком `## Источники` в первой строке,
    в разделе ≥ 2 внешних ссылок; второй секции `## Источники` в ноутбуке нет.
ENV67-2 (один источник правды): строки раздела — раздел «## Источники» README занятия дословно: подразделы в порядке README,
    пункты списков — те же; URL ячейки = URL раздела README (множество и порядок). Подраздел «Дополнительные материалы»
    есть только если в README он непустой («Дополнительных материалов нет.» — подраздела нет).
ENV67-3 (формат): первый подраздел — «### Основные источники»; относительных ссылок в разделе нет (линкчек экспорта
    ENV-173 проверяет только относительные ссылки — раздел его не меняет).
ENV67-4 (ядро — только дополнение): коммит задачи ENV-67 меняет каждый ноутбук ровно одной последней markdown-ячейкой
    `lNN-sources` (в л03 — подзаголовком в существовавшей ячейке gen067): прочие ячейки и ключи ноутбука равны родителю.
ENV67-5 (детекторы): убрать раздел, изменить ссылку, переставить раздел не последним, убрать ссылку из README — красные.
"""
import json
import re
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
COURSE = "1. Дизайн и анализ экспериментов"
TASK = "ENV-67"
NO_EXTRA = "Дополнительных материалов нет."
HEAD_RX = re.compile(r"(?m)^## Источники[ \t]*$")
LINK = re.compile(r"\]\((https?://[^)\s]+)\)")
ANY_LINK = re.compile(r"\]\(([^)\s]+)\)")


def lessons() -> dict:
    """{номер: папка} лекций 01–17 (есть lecture.ipynb и README.md)."""
    return {p.name[:2]: p for p in sorted((REPO / COURSE).iterdir())
            if p.is_dir() and re.match(r"^(0[1-9]|1[0-7])\. ", p.name) and (p / "lecture.ipynb").is_file()}


def src(cell: dict) -> str:
    s = cell.get("source", "")
    return "".join(s) if isinstance(s, list) else s


def cell_id(cell: dict):
    return cell.get("id") or (cell.get("metadata") or {}).get("id")


def nb(rel: Path) -> dict:
    return json.loads(rel.read_text(encoding="utf-8"))


def readme_sources(text: str) -> list:
    """[(заголовок подраздела, текст)] раздела `## Источники` README — до следующего `## `."""
    m = HEAD_RX.search(text)
    assert m, "в README нет `## Источники`"
    body = text[m.end():]
    n = re.search(r"(?m)^## ", body)
    body = (body[:n.start()] if n else body).strip("\n")
    subs = []
    for part in re.split(r"(?m)^(?=### )", body):
        part = part.strip("\n")
        if part:
            head, _, rest = part.partition("\n")
            subs.append((head, rest.strip("\n")))
    return subs


_VIS26_NEW_IDS = None


def _vis26_new_ids() -> set:
    """id новых ячеек зарегистрированного слоя VIS-26 (PINNED_EDITS_VIS26['new']) — хвост после «Источники» (03)."""
    global _VIS26_NEW_IDS
    if _VIS26_NEW_IDS is None:
        import importlib.util
        sp = importlib.util.spec_from_file_location(
            'ai_env67_for_vis26', str(Path(__file__).resolve().parent / 'test_AI_core_untouched.py'))
        mod = importlib.util.module_from_spec(sp)
        sp.loader.exec_module(mod)
        _VIS26_NEW_IDS = {cid for _, cid in mod.PINNED_EDITS_VIS26['new']}
    return _VIS26_NEW_IDS


def sources_cell(notebook: dict) -> dict | None:
    """Ячейка раздела «## Источники» — последняя ячейка ноутбука с этим заголовком в первой строке (иначе None).
    VIS-26 (пакет 3, лекция 03): после «## Источники» (gen067) стоит зарегистрированная новая md-ячейка слоя
    VIS-26 `vis26-03-takeaways`; хвост из зарегистрированных new-id слоя VIS-26 не отменяет «последнюю»
    для раздела базового состава (решение Р1/§5 спеки specs/VIS-26-03.md; test_B12a требует takeaways после gen067)."""
    cells = notebook["cells"]
    tail = 0
    ids = _vis26_new_ids()
    while tail < len(cells) and cell_id(cells[-1 - tail]) in ids:
        tail += 1
    if tail >= len(cells):
        return None
    last = cells[-1 - tail]
    if last["cell_type"] == "markdown" and src(last).lstrip().startswith("## Источники"):
        return last
    return None


def sources_errors(folder: Path, notebook: dict, readme_text: str) -> list:
    """ENV67-1…3 по одному занятию (пустой список = норма)."""
    errs = []
    cells = notebook["cells"]
    heads = [i for i, c in enumerate(cells) if c["cell_type"] == "markdown" and HEAD_RX.search(src(c))]
    if len(heads) != 1:
        errs.append(f"заголовков `## Источники` в ноутбуке {len(heads)} (ожидался 1)")
    cell = sources_cell(notebook)
    if cell is None:
        return errs + ["последняя ячейка — не раздел `## Источники`"]
    s = src(cell)
    links = LINK.findall(s)
    if len(links) < 2:
        errs.append(f"в разделе {len(links)} внешних ссылок (ожидалось ≥ 2)")
    rel = [t for t in ANY_LINK.findall(s) if not t.startswith(("http://", "https://"))]
    if rel:
        errs.append(f"относительные ссылки в разделе (линкчек экспорта их проверяет): {rel[:3]}")
    subs = readme_sources(readme_text)
    want = ["## Источники", ""] + [ln for h, rest in subs if not (not h or rest == NO_EXTRA)
                                   for ln in [h, "", *rest.split("\n"), ""]]
    want = "\n".join(want).rstrip("\n") + "\n"
    got = s
    if cell_id(cell) != f"l{folder.name[:2]}-sources":   # л03: раздел существовал — допускается только подзаголовок
        if not got.startswith("## Источники\n\n### Основные источники\n\n"):
            errs.append("раздел без подзаголовка `### Основные источники`")
        rd_links = [u for _, rest in subs for u in LINK.findall(rest)]
        if LINK.findall(got) != rd_links:
            errs.append("URL ячейки ≠ URL раздела README")
    elif got != want:
        errs.append("строки раздела ≠ разделу `## Источники` README (дословно, с пропусками пустого «Дополнительных материалов»)")
    if subs and subs[0][0] != "### Основные источники":
        errs.append(f"первый подраздел README {subs[0][0]!r} ≠ «### Основные источники»")
    return errs


LECTURES = sorted(lessons())
assert len(LECTURES) == 17, LECTURES


@pytest.mark.parametrize("num", LECTURES)
def test_env67_sources_section_present_and_from_readme(num):
    """ENV67-1…3: последняя ячейка каждой лекции — `## Источники`, ≥ 2 внешних ссылок, строки из README дословно,
    относительных ссылок нет, первый подраздел — «### Основные источники»."""
    folder = lessons()[num]
    errs = sources_errors(folder, nb(folder / "lecture.ipynb"), (folder / "README.md").read_text(encoding="utf-8"))
    assert not errs, "\n".join(errs)


def test_env67_link_counts_match_readme():
    """ENV67-2 (сводка): {лекция: число ссылок в разделе} = числу ссылок раздела README (печать — для отчёта)."""
    counts = {}
    for num in LECTURES:
        folder = lessons()[num]
        s = src(sources_cell(nb(folder / "lecture.ipynb")))
        subs = readme_sources((folder / "README.md").read_text(encoding="utf-8"))
        counts[num] = (len(LINK.findall(s)), len([u for _, rest in subs for u in LINK.findall(rest)]))
    assert all(a == b for a, b in counts.values()), counts
    assert min(a for a, _ in counts.values()) >= 2
    print("\nENV-67: лекция → (ссылок в ноутбуке, ссылок в README):", counts)


def _task_commit(path: Path):
    """Последний коммит задачи ENV-67, меняющий path (как `_later_commit` сторожа), или None."""
    out = subprocess.run(["git", "-c", "core.quotepath=false", "log", "--format=%H%x09%s", "--", path.relative_to(REPO).as_posix()],
                         cwd=REPO, capture_output=True, check=True).stdout.decode("utf-8")
    for ln in out.splitlines():
        h, subj = ln.split("\t", 1)
        if subj == TASK or subj.startswith((TASK + ":", TASK + "-")):
            return h
    return None


def _git_nb(rev: str, rel: Path) -> dict:
    """Ноутбук из git-объекта `rev:rel` (историческое состояние, не с диска)."""
    out = subprocess.run(["git", "show", f"{rev}:{rel.relative_to(REPO).as_posix()}"], cwd=REPO,
                         capture_output=True, check=True).stdout.decode("utf-8")
    return json.loads(out)


@pytest.mark.parametrize("num", LECTURES)
def test_env67_commit_adds_only_sources_cell(num):
    """ENV67-4: коммит задачи меняет ноутбук ровно дополнением раздела источников: новая последняя markdown-ячейка
    `lNN-sources` (л03 — только подзаголовок в gen067), прочие ячейки, их ключи и ключи ноутбука равны родителю коммита.
    Событие ENV-67 проверяется по истории: и `before`, и `after` читаются из git (`{sha}^:rel`, `{sha}:rel`),
    а не с диска — последующие задачи (VIS-07) дописывают ячейки в 06/07/09 и не ломают проверку события ENV-67."""
    path = lessons()[num] / "lecture.ipynb"
    sha = _task_commit(path)
    assert sha is not None, f"нет коммита задачи {TASK}, меняющего {path.name}"
    assert subprocess.run(["git", "merge-base", "--is-ancestor", sha, "HEAD"], cwd=REPO,
                          capture_output=True).returncode == 0, f"коммит ENV-67 {sha} не в истории HEAD"
    before = _git_nb(f"{sha}^", path)
    after = _git_nb(sha, path)
    assert {k: v for k, v in before.items() if k != "cells"} == {k: v for k, v in after.items() if k != "cells"}
    if num == "03":
        assert len(after["cells"]) == len(before["cells"]) == 71 and cell_id(after["cells"][-1]) == "gen067"
        assert after["cells"][:-1] == before["cells"][:-1]
        a, b = after["cells"][-1], before["cells"][-1]
        assert {k: v for k, v in a.items() if k != "source"} == {k: v for k, v in b.items() if k != "source"}
        assert src(a) == src(b).replace("## Источники\n\n", "## Источники\n\n### Основные источники\n\n", 1)
        assert "### " not in src(b)
        return
    assert len(after["cells"]) == len(before["cells"]) + 1 and after["cells"][:-1] == before["cells"]
    new = after["cells"][-1]
    assert cell_id(new) == f"l{num}-sources" and new["cell_type"] == "markdown"
    assert new.get("id") == new["metadata"].get("id") == f"l{num}-sources"
    assert "outputs" not in new and "execution_count" not in new
    assert sources_cell(before) is None, "раздел «Источники» уже был до задачи"


def test_env67_detectors(tmp_path):
    """ENV67-5: детекторы на копии л06 (2 ссылки — минимум корпуса): убрать раздел / переставить не последним /
    изменить ссылку / убрать подзаголовок / relative-ссылка — красные по одной причине; копия README без ссылки — красная;
    нетронутая копия — зелёная; л03 без подзаголовка (состояние до задачи) — красная."""
    num = "06"
    folder = tmp_path / "06. Копия"
    folder.mkdir()
    (folder / "README.md").write_bytes((lessons()[num] / "README.md").read_bytes())
    orig = (lessons()[num] / "lecture.ipynb").read_bytes()
    readme = (folder / "README.md").read_text(encoding="utf-8")

    def check(fn=None, readme_text=readme):
        """Ошибки ENV67-1…3 по копии; fn(nb) — мутация на свежей копии оригинала (файл перезаписывается)."""
        p = folder / "lecture.ipynb"
        p.write_bytes(orig)
        data = nb(p)
        if fn is not None:
            fn(data)
            p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        return sources_errors(folder, data, readme_text)

    assert check() == []

    def drop(data):
        data["cells"].pop()

    def swap(data):
        data["cells"][-1], data["cells"][-2] = data["cells"][-2], data["cells"][-1]

    def link(data):
        c = data["cells"][-1]
        c["source"] = [ln.replace("blog.analytics-toolkit.com", "example.invalid") for ln in c["source"]]

    def no_sub(data):
        c = data["cells"][-1]
        c["source"] = [ln for ln in c["source"] if ln != "### Основные источники\n"]

    def relative(data):
        c = data["cells"][-1]
        c["source"] = c["source"][:4] + ["3. [x](../README.md)\n"] + c["source"][4:]

    for fn, needle in ((drop, "не раздел"), (swap, "не раздел"), (link, "≠ разделу"), (no_sub, "≠ разделу"),
                       (relative, "относительные ссылки")):
        errs = check(fn)
        assert errs and any(needle in e for e in errs), (fn.__name__, errs)
    assert check() == []   # после мутаций нетронутая копия снова зелёная
    first = next(i for i, ln in enumerate(readme.split("\n")) if ln.startswith("1. [Georgiev"))
    cut = readme.split("\n")
    cut.pop(first)
    errs = check(readme_text="\n".join(cut))
    assert errs and any("≠ разделу" in e for e in errs), errs
    # л03 до задачи: раздел без подзаголовка — красный
    three = lessons()["03"]
    old = json.loads(subprocess.run(["git", "show", f"{_task_commit(three / 'lecture.ipynb')}^:{(three / 'lecture.ipynb').relative_to(REPO).as_posix()}"],
                                    cwd=REPO, capture_output=True, check=True).stdout.decode("utf-8"))
    assert any("подзаголовка" in e for e in sources_errors(three, old, (three / "README.md").read_text(encoding="utf-8")))
