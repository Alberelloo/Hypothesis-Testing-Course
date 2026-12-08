"""AI-18: сборка синтетических фикстур аналитика P4. Перегенерация (после правки рубрики, банка, шаблона, отчёта,
ppa_23): `python ai-track/fixtures/p4-analyst/build.py` — пересчитывает пакеты и `request_sha256` в replay-ответах.
Ответы моделей здесь написаны руками и не являются выводом модели."""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
AI = HERE.parents[1]
sys.path.insert(0, str(AI))

from p4 import analyst, bank as bank_mod, batch, package  # noqa: E402

P4FIX = AI / "fixtures" / "p4"
RUBRIC = AI / "cases" / "p5-group" / "rubric.toml"
BANK = AI / "p4" / "question_bank" / "p5-group.toml"
TEMPLATE = AI / "p4" / "prompts" / "analyst.template.md"
# (id, sha, токенов на входе по счёту replay, токенов на выходе): вторая работа намеренно «дорогая»
SUBMISSIONS = [("group-fixture-01", "0123456789abcdef0123456789abcdef01234567", 3000, 700),
               ("group-fixture-02", "89abcdef0123456789abcdef0123456789abcdef", 600000, 700)]
CRITERIA = ["p5g-unit", "p5g-icc-de", "p5g-placebo", "p5g-verify", "p5g-conclusion"]
CRIT_EVIDENCE = [("defense", "00:20"), ("code", "src/solution.py:3"), ("decisions", "decisions.md:1"),
                 ("defense", "03:20"), ("decisions", "decisions.md:2")]


def model_answer(**patch) -> dict:
    ans = {
        "criteria": [{"criterion_id": c, "proposed_level": 1, "evidence": [{"kind": k, "ref": r}],
                      "rationale": "Синтетическая фикстура: обоснование для проверки формата."}
                     for c, (k, r) in zip(CRITERIA, CRIT_EVIDENCE)],
        "numeric_claims": [{"quote": "стандартная ошибка по дарксторам", "grader_ref": "fields[3].claimed"}],
        "inconsistencies": [],
    }
    ans.update(patch)
    return ans


def variants() -> dict:
    crit = model_answer()["criteria"]
    digit = json.loads(json.dumps(crit))
    digit[0]["rationale"] = "Группа заявила 5 дарксторов."
    return {
        "replay": model_answer(),
        "replay-bad-reference": model_answer(numeric_claims=[{"quote": "эталон", "grader_ref": "fields[3].reference"}]),
        "replay-bad-digit": model_answer(criteria=digit),
        "replay-bad-extra": {**model_answer(), "final_grade": 2},
    }


def write(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    for d in ("packages", "repos", "reports", "replay", "replay-bad-reference", "replay-bad-digit", "replay-bad-extra"):
        shutil.rmtree(HERE / d, ignore_errors=True)
    from importlib.util import module_from_spec, spec_from_file_location
    spec = spec_from_file_location("_pp", AI / "config" / "pre_pilot.py")
    pp = module_from_spec(spec)
    spec.loader.exec_module(pp)
    max_out = pp.load()["ppa_23"]["value"]
    rubric, bank = bank_mod.load_rubric(RUBRIC), bank_mod.load_bank(BANK)
    template_sha = analyst.prompt_sha256(TEMPLATE)
    report0 = json.loads((P4FIX / "report.student.json").read_text(encoding="utf-8"))
    transcript0 = json.loads((P4FIX / "transcript.replay.json").read_text(encoding="utf-8"))
    cfg = {"p4": "on", "mode": "formative", "finalizer_role": "teacher"}
    consent = {"given": True, "form_version": "fixture-consent-v1"}
    variant_data = variants()
    for sid, sha, tok_in, tok_out in SUBMISSIONS:
        repo = HERE / "repos" / sid
        (repo / "src").mkdir(parents=True)
        (repo / "src" / "solution.py").write_text(
            '"""Синтетическая фикстура: не код студента."""\n\n\ndef cluster_se(values):\n    return sum(values)\n',
            encoding="utf-8")
        (repo / "decisions.md").write_text("Синтетическая фикстура: решения группы.\nАнализ на уровне даркстора.\n",
                                           encoding="utf-8")
        (repo / "agent-dialog.md").write_text("Синтетическая фикстура: диалог группы с агентом.\n",
                                                  encoding="utf-8")
        transcript = {**transcript0, "submission_id": sid, "sha": sha}
        write(repo / "defense" / "transcript.json", transcript)
        report = {**report0, "submission": {**report0["submission"], "repo_id": "r-" + sid, "sha": sha}}
        rpath = HERE / "reports" / f"{sid}.report.student.json"
        write(rpath, report)
        pkg = package.build_package(repo, task_id=report["task_id"], submission_id=sid, sha=sha,
                                    report_student_path=rpath,
                                    defense_transcript_path=repo / "defense" / "transcript.json",
                                    duration_s=300, consent=consent, config=cfg)
        write(HERE / "packages" / f"{sid}.package.json", pkg)
        request = batch.make_request(pkg, repo, report, rubric, bank, TEMPLATE, max_out)
        for name, answer in variant_data.items():
            if name != "replay" and sid != SUBMISSIONS[0][0]:
                continue
            write(HERE / name / f"{sid}.json", {
                "model_id": "fixture-analyst", "text": json.dumps(answer, ensure_ascii=False),
                "input_tokens": tok_in, "output_tokens": tok_out, "request_sha256": analyst.request_sha256(request)})
    print("готово:", ", ".join(s[0] for s in SUBMISSIONS), "template", template_sha[:12])


if __name__ == "__main__":
    main()
