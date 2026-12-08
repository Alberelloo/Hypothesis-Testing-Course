"""AI-19: калибровка P4 — calibrate.py (DL-02, DL-34, PPA-01…PPA-04) и шлюз итогового режима (INV-11).

Спека: specs/AI-19.md. Фикстуры — синтетика ai-track/fixtures/p4-calibration/ (не разметка и не вывод модели).
"""
from __future__ import annotations

import ast
import hashlib
import json
import re
import shutil
import sys
import time
import tomllib
from pathlib import Path

import jsonschema
import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
AI = REPO / "ai-track"
P4 = AI / "p4"
CFX = AI / "fixtures" / "p4-calibration"
AFX = AI / "fixtures" / "p4-analyst"
sys.path.insert(0, str(AI))
sys.path.insert(0, str(REPO / "tests"))

from p4 import batch, calibrate, config as config_mod  # noqa: E402

PRE_PILOT = AI / "config" / "pre_pilot.toml"
RUBRIC = CFX / "rubric.toml"
RECORD_SCHEMA = P4 / "schemas" / "calibration-record.schema.json"
P5_RUBRIC = AI / "cases" / "p5-group" / "rubric.toml"
TEMPLATE = P4 / "prompts" / "analyst.template.md"
SID1 = "group-fixture-01"


def jload(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def pre_copy(tmp_path, **sections):
    """Копия pre_pilot.toml с заменой `<ключ> = …` в указанных секциях: pre_copy(tmp, ppa_01={"value": 0.9})."""
    text = PRE_PILOT.read_text(encoding="utf-8")
    for sec, kv in sections.items():
        for key, val in kv.items():
            text, n = re.subn(rf"(?m)(^\[{sec}\]\n(?:[^\[\n].*\n)*?){key} = [^\n]*", rf"\g<1>{key} = {val}", text)
            assert n == 1, (sec, key)
    p = tmp_path / f"pre_pilot_{len(list(tmp_path.glob('pre_pilot_*')))}.toml"
    p.write_text(text, encoding="utf-8")
    return p


def run(tmp_path, case_dir, *, pre=None, labels=None, summaries=None, sha256=None, out=None, extra=()):
    labels = labels or case_dir / "labels.csv"
    out = out or tmp_path / "rec.json"
    argv = ["run", "--labels", str(labels), "--labels-sha256", sha256 or sha(labels),
            "--summaries", str(summaries or case_dir / "summaries"), "--rubric", str(RUBRIC), "--out", str(out)]
    if pre is not None:
        argv += ["--pre-pilot", str(pre)]
    rc = calibrate.main([*argv, *extra])
    return rc, (jload(out) if rc == 0 else None)


def copy_case(tmp_path, case, name=None):
    dst = tmp_path / (name or case)
    shutil.copytree(CFX / case, dst)
    return dst


def record_errors(rec):
    schema = jload(RECORD_SCHEMA)
    return list(jsonschema.Draft202012Validator(schema).iter_errors(rec))


# --- AI19-INV-1: критерии 1(а), 1(б), 2, 6 -----------------------------------------------------------------
def test_inv1_exact4(tmp_path, capsys):
    rc, rec = run(tmp_path, CFX / "exact4")
    assert rc == 0
    assert rec["n_works"] == 10 and rec["n_pairs"] == 50
    assert rec["agreement"] == pytest.approx(0.8, abs=1e-12)
    assert rec["ci_low"] == pytest.approx(0.8, abs=1e-12) and rec["ci_high"] == pytest.approx(0.8, abs=1e-12)
    assert rec["key_agreement"] == pytest.approx(0.8, abs=1e-12)
    pre = tomllib.loads(PRE_PILOT.read_text(encoding="utf-8"))
    assert rec["bootstrap_b"] == pre["ppa_04"]["value"] and rec["bootstrap_seed"] == pre["ppa_04"]["seed"]
    # все a_w равны → CI вырожден; DL-34: без решения человека итоговый режим не открывается
    assert rec["warnings"] == ["degenerate_ci"] and rec["reasons"] == ["degenerate_ci"]
    assert rec["summative_allowed"] is False and rec["human_decision"] is None
    assert not record_errors(rec)
    print(f"AI19-INV-1(а): A = {rec['agreement']}, CI = [{rec['ci_low']}, {rec['ci_high']}], "
          f"K = {rec['key_agreement']}")


def test_inv1_all_match_degenerate(tmp_path, capsys):
    rc, rec = run(tmp_path, CFX / "all-match")
    out = capsys.readouterr().out
    assert rc == 0
    assert rec["agreement"] == pytest.approx(1, abs=1e-12)
    assert rec["ci_low"] == pytest.approx(1, abs=1e-12) and rec["ci_high"] == pytest.approx(1, abs=1e-12)
    assert rec["warnings"] == ["degenerate_ci"] and "degenerate_ci" in rec["reasons"]
    assert rec["summative_allowed"] is False
    assert "ВНИМАНИЕ: перцентильный CI вырожден — неопределённость не отражена" in out
    assert "а не «ошибка равна 0»" in out
    assert rec["kappa_linear"] == pytest.approx(1, abs=1e-12)
    # DL-34: решение человека с записью в калибровке
    rc, rec2 = run(tmp_path, CFX / "all-match", out=tmp_path / "rec2.json",
                   extra=["--accept-degenerate-ci", "синтетика: проверка пути решения человека"])
    assert rc == 0 and rec2["summative_allowed"] is True and rec2["reasons"] == []
    assert rec2["human_decision"] == {"accepted_degenerate_ci": True,
                                      "rationale": "синтетика: проверка пути решения человека"}
    assert not record_errors(rec2)
    # схема: summative_allowed при degenerate_ci без human_decision — невалидно
    forged = dict(rec, summative_allowed=True, reasons=[])
    assert record_errors(forged)
    # флаг без вырожденного CI — отказ; n < PPA-02 решение человека не отменяет (жёсткое условие)
    assert run(tmp_path, CFX / "pass", out=tmp_path / "r3.json", extra=["--accept-degenerate-ci", "x"])[0] == 2
    pre = pre_copy(tmp_path, ppa_02={"value": 11})
    rc, rec4 = run(tmp_path, CFX / "all-match", pre=pre, out=tmp_path / "r4.json",
                   extra=["--accept-degenerate-ci", "x"])
    assert rc == 0 and rec4["summative_allowed"] is False and rec4["reasons"] == ["n_below_min"]
    print("AI19-INV-1(б): A = 1, degenerate_ci; решение человека пишется в запись; n_below_min не отменяется")


def test_inv1_n_below_min(tmp_path):
    d = copy_case(tmp_path, "pass")
    pre = tomllib.loads(PRE_PILOT.read_text(encoding="utf-8"))
    keep = sorted(p.name for p in (d / "summaries").glob("*.json"))[:pre["ppa_02"]["value"] - 1]
    for p in (d / "summaries").glob("*.json"):
        if p.name not in keep:
            p.unlink()
    works = {n.split(".")[0] for n in keep}
    lines = (d / "labels.csv").read_text(encoding="utf-8").splitlines()
    (d / "labels.csv").write_text("\n".join([lines[0], *[ln for ln in lines[1:] if ln.split(",")[0] in works]])
                                  + "\n", encoding="utf-8")
    rc, rec = run(tmp_path, d)
    assert rc == 0 and rec["n_works"] == pre["ppa_02"]["value"] - 1
    assert rec["summative_allowed"] is False and rec["reasons"][0] == "n_below_min"
    assert not record_errors(rec)
    print(f"AI19-INV-1(2): n = {rec['n_works']} < PPA-02 → reasons = {rec['reasons']}")


def test_inv1_negative_inputs(tmp_path, capsys):
    # работа без сводки
    d = copy_case(tmp_path, "exact4", "no-summary")
    next(iter(sorted((d / "summaries").glob("*.json")))).unlink()
    assert run(tmp_path, d)[0] == 2
    assert "работы без сводки" in capsys.readouterr().err
    # неизвестный критерий в разметке
    d = copy_case(tmp_path, "exact4", "unknown-crit")
    with (d / "labels.csv").open("a", encoding="utf-8") as f:
        f.write("cal-fixture-00,cf-zzz,1\n")
    assert run(tmp_path, d)[0] == 2
    assert "критерии вне рубрики" in capsys.readouterr().err
    # критерий без уровня
    d = copy_case(tmp_path, "exact4", "missing-level")
    lines = (d / "labels.csv").read_text(encoding="utf-8").splitlines()
    (d / "labels.csv").write_text("\n".join(lines[:-1]) + "\n", encoding="utf-8")
    assert run(tmp_path, d)[0] == 2
    assert "нет уровня" in capsys.readouterr().err
    # неверный --labels-sha256 (разметка изменена после freeze)
    assert run(tmp_path, CFX / "exact4", sha256="0" * 64)[0] == 2
    assert "freeze" in capsys.readouterr().err
    # сводки разных моделей
    d = copy_case(tmp_path, "exact4", "mixed-models")
    p = sorted((d / "summaries").glob("*.json"))[0]
    s = jload(p)
    s["model_id"] = "other-model"
    p.write_text(json.dumps(s, ensure_ascii=False), encoding="utf-8")
    assert run(tmp_path, d)[0] == 2
    assert "разных model_id" in capsys.readouterr().err
    # --out внутри репозитория
    bad_out = REPO / "ai-track" / "_no_calibration.json"
    assert run(tmp_path, CFX / "exact4", out=bad_out)[0] == 2 and not bad_out.exists()
    # freeze печатает sha256 файла
    assert calibrate.main(["freeze", "--labels", str(CFX / "exact4" / "labels.csv")]) == 0
    assert capsys.readouterr().out.strip() == sha(CFX / "exact4" / "labels.csv")
    print("AI19-INV-1(6): без сводки, лишний критерий, пропуск уровня, sha256, разные модели, --out в репо → 2")


# --- AI19-INV-2: покрытие бутстреп-CI на синтетике -----------------------------------------------------------
def test_inv2_coverage(tmp_path):
    M, N, NCRIT, B = 300, 30, 5, 2000
    MU = 8 / (8 + 2)
    pre_path = pre_copy(tmp_path, ppa_04={"value": B})
    pre = calibrate.load_pre_pilot(pre_path)
    assert pre["ppa_04"]["value"] == B
    rng = np.random.default_rng(190019)   # зерно данных теста (не PPA-04)
    t0 = time.perf_counter()
    p_w = rng.beta(8, 2, size=(M, N))
    match = rng.random((M, N, NCRIT)) < p_w[..., None]
    a = match.mean(axis=2)
    cis = np.array([calibrate.bootstrap_ci(a[i], pre) for i in range(M)])
    cover = float(np.mean((cis[:, 0] <= MU) & (MU <= cis[:, 1])))
    dt = time.perf_counter() - t0
    print(f"AI19-INV-2: покрытие μ = {MU} при n = {N}, m = {NCRIT}, B = {B}, M = {M}: {cover:.3f}; {dt:.1f} с")
    assert 0.88 <= cover <= 0.99
    assert dt < 30


def test_inv2_resamples_works_not_pairs(tmp_path):
    """Решение формана: при полной корреляции внутри работы CI calibrate.py = бутстреп по k работам, шире, чем по парам."""
    k_match, k_miss = 15, 5
    d = tmp_path / "corr"
    (d / "summaries").mkdir(parents=True)
    crit = [c["id"] for c in tomllib.loads(RUBRIC.read_text(encoding="utf-8"))["criteria"]]
    rows = ["work_id,criterion_id,level"]
    for w in range(k_match + k_miss):
        wid = f"corr-{w:02d}"
        model = [1 if w < k_match else 2 for _ in crit]   # работа совпадает целиком или расходится целиком
        rows += [f"{wid},{c},1" for c in crit]
        s = jload(CFX / "pass" / "summaries" / "cal-fixture-00.summary.draft.json")
        s["criteria"] = [dict(s["criteria"][0], criterion_id=c, proposed_level=lv) for c, lv in zip(crit, model)]
        (d / "summaries" / f"{wid}.summary.draft.json").write_text(json.dumps(s, ensure_ascii=False), encoding="utf-8")
    (d / "labels.csv").write_text("\n".join(rows) + "\n", encoding="utf-8")
    rc, rec = run(tmp_path, d)
    assert rc == 0 and rec["agreement"] == pytest.approx(k_match / (k_match + k_miss), abs=1e-12)
    width = rec["ci_high"] - rec["ci_low"]

    pre = tomllib.loads(PRE_PILOT.read_text(encoding="utf-8"))
    B, seed, lvl = pre["ppa_04"]["value"], pre["ppa_04"]["seed"], rec["ci_level"]
    q = [(1 - lvl) / 2, (1 + lvl) / 2]
    k = k_match + k_miss
    works = np.r_[np.ones(k_match), np.zeros(k_miss)]                     # доля совпадений работы: 1 или 0
    boot_w = works[np.random.default_rng(seed).integers(0, k, size=(B, k))].mean(axis=1)
    lo_w, hi_w = np.quantile(boot_w, q, method="linear")
    pairs = np.repeat(works, len(crit))                                    # n·m пар, контроль «по парам»
    boot_p = pairs[np.random.default_rng(seed).integers(0, pairs.size, size=(B, pairs.size))].mean(axis=1)
    lo_p, hi_p = np.quantile(boot_p, q, method="linear")
    assert (rec["ci_low"], rec["ci_high"]) == (pytest.approx(lo_w, abs=1e-12), pytest.approx(hi_w, abs=1e-12))
    assert hi_p - lo_p < 0.6 * width     # ожидаемо ≈ 1/sqrt(m) ≈ 0.45 ширины по работам
    print(f"AI19-INV-2 (по работам): ширина CI calibrate.py {width:.4f} = по {k} работам {hi_w - lo_w:.4f}; "
          f"по {pairs.size} парам {hi_p - lo_p:.4f}")


# --- AI19-INV-3: порог из конфигурации -----------------------------------------------------------------------
def test_inv3_thresholds_from_config(tmp_path):
    rc, base = run(tmp_path, CFX / "pass", out=tmp_path / "base.json")
    assert rc == 0 and base["summative_allowed"] is True and base["reasons"] == []
    above_ci = round((base["ci_low"] + base["ci_high"]) / 2, 4)
    above_k = round((base["key_agreement"] + 1) / 2, 4)
    cases = {"ppa_01": ({"value": above_ci}, "ci_low_below_threshold"),
             "ppa_02": ({"value": base["n_works"] + 1}, "n_below_min"),
             "ppa_03": ({"value": above_k}, "key_below_threshold")}
    for sec, (kv, reason) in cases.items():
        pre = pre_copy(tmp_path, **{sec: kv})
        rc, rec = run(tmp_path, CFX / "pass", pre=pre, out=tmp_path / f"{sec}.json")
        assert rc == 0 and rec["summative_allowed"] is False and rec["reasons"] == [reason], sec
        assert rec["thresholds"][sec] == kv["value"]
        assert {k: rec[k] for k in ("agreement", "ci_low", "key_agreement")} == \
            {k: base[k] for k in ("agreement", "ci_low", "key_agreement")}
    print("AI19-INV-3: каждый из ppa_01, ppa_02, ppa_03 в копии конфигурации меняет решение")


# --- AI19-INV-4: нет чисел порога в коде --------------------------------------------------------------------
def _numeric_literals(path):
    tree = ast.parse(Path(path).read_text(encoding="utf-8"))
    return [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant)
            and isinstance(n.value, (int, float)) and not isinstance(n.value, bool)]


def test_inv4_no_threshold_literals():
    from test_AI_05 import calib_literals
    lits = _numeric_literals(P4 / "calibrate.py")
    assert set(lits) <= {0, 1, 2, 0.95}, sorted(set(lits))
    assert lits.count(0.95) == 1
    for p in (P4 / "calibrate.py", P4 / "config.py", P4 / "batch.py", CFX / "build.py"):
        assert calib_literals(p) == [], p
    assert "finalized_by" not in (P4 / "calibrate.py").read_text(encoding="utf-8")
    assert "finalized_by" not in (CFX / "build.py").read_text(encoding="utf-8")
    print(f"AI19-INV-4: литералы calibrate.py {sorted(set(lits))}, 0.95 — один раз")


# --- AI19-INV-5: шлюз итогового режима (INV-11) ---------------------------------------------------------------
def matching_record(tmp_path, **patch):
    rc, rec = run(tmp_path, CFX / "pass", out=tmp_path / "pass-rec.json")
    assert rc == 0 and rec["summative_allowed"] is True
    rec.update(model_id="fixture-analyst", prompt_sha256=sha(TEMPLATE),
               rubric_version=tomllib.loads(P5_RUBRIC.read_text(encoding="utf-8"))["version"])
    rec.update(patch)
    p = tmp_path / f"record-{len(list(tmp_path.glob('record-*')))}.json"
    p.write_text(json.dumps(rec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return p, rec


def test_inv5_config_gate(tmp_path):
    cfg = {"p4": "on", "mode": "summative", "finalizer_role": "teacher"}
    with pytest.raises(config_mod.ConfigError, match="AI-19"):
        config_mod.validate_config(cfg)
    _, good = matching_record(tmp_path)
    assert config_mod.validate_config(cfg, calibration_record=good)["mode"] == "summative"
    assert not record_errors(good)
    _, denied = matching_record(tmp_path, summative_allowed=False, reasons=["ci_low_below_threshold"])
    assert not record_errors(denied)
    with pytest.raises(config_mod.ConfigError, match="summative_allowed"):
        config_mod.validate_config(cfg, calibration_record=denied)
    named = dict(good, name="Иванов")
    assert record_errors(named)
    with pytest.raises(config_mod.ConfigError, match="схему"):
        config_mod.validate_config(cfg, calibration_record=named)
    print("AI19-INV-5: config — без записи, с запретом, с лишним полем name → ConfigError; валидная → ok")


def _summative_packages(tmp_path):
    d = tmp_path / "packages-summative"
    d.mkdir(exist_ok=True)
    p = jload(AFX / "packages" / f"{SID1}.package.json")
    p["config"]["mode"] = "summative"
    (d / f"{SID1}.package.json").write_text(json.dumps(p, ensure_ascii=False), encoding="utf-8")
    return d


def run_batch(tmp_path, tag, calibration=None):
    pre = PRE_PILOT
    out, ledger = tmp_path / f"out-{tag}", tmp_path / f"ledger-{tag}.jsonl"
    argv = ["--packages", str(_summative_packages(tmp_path)), "--repos", str(AFX / "repos"),
            "--reports", str(AFX / "reports"), "--rubric", str(P5_RUBRIC),
            "--bank", str(P4 / "question_bank" / "p5-group.toml"), "--template", str(TEMPLATE),
            "--providers", str(AFX / "providers.toml"), "--replay-dir", str(AFX / "replay"),
            "--pre-pilot", str(pre), "--ledger", str(ledger), "--out", str(out)]
    if calibration is not None:
        argv += ["--calibration", str(calibration)]
    return batch.main(argv), out, ledger


def test_inv5_batch_gate(tmp_path, capsys):
    # без записи — отказ (AI-17)
    rc, out, ledger = run_batch(tmp_path, "none")
    assert rc == 2 and not out.exists() and not ledger.exists()
    # запись с summative_allowed = false
    p, _ = matching_record(tmp_path, summative_allowed=False, reasons=["n_below_min"])
    rc, out, ledger = run_batch(tmp_path, "denied", p)
    assert rc == 2 and not ledger.exists()
    # запись другого промпта / рубрики — отказ до вызова провайдера (журнал не создан)
    for tag, patch in (("prompt", {"prompt_sha256": "d" * 64}), ("rubric", {"rubric_version": "other-v1"})):
        p, _ = matching_record(tmp_path, **patch)
        rc, out, ledger = run_batch(tmp_path, tag, p)
        assert rc == 2 and not ledger.exists() and not out.exists(), tag
    # запись другой модели — отказ на первом ответе, сводка не пишется
    p, _ = matching_record(tmp_path, model_id="other-model")
    rc, out, ledger = run_batch(tmp_path, "model", p)
    assert rc == 2 and not (out.exists() and list(out.glob("*.json")))
    assert f"{SID1}: calibration_mismatch" in capsys.readouterr().out
    # подходящая запись — сводка с calibration, валидная по p4-summary
    p, _ = matching_record(tmp_path)
    rc, out, _ = run_batch(tmp_path, "ok", p)
    assert rc == 0
    s = jload(out / f"{SID1}.summary.draft.json")
    assert s["mode"] == "summative"
    assert s["calibration"] == {"record_sha256": sha(p), "passed": True}
    schema = jload(AI / "contracts" / "p4-summary.schema.json")
    assert not list(jsonschema.Draft202012Validator(schema).iter_errors(s))
    print("AI19-INV-5: batch — без записи, запрет, чужие промпт/рубрика/модель → 2; подходящая → calibration")
