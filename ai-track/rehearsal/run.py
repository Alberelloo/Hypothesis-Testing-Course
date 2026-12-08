"""AI-15: офлайн-репетиция полного цикла P1 (транспорт `manual`, локальные bare-репозитории, без сети).

    python ai-track/rehearsal/run.py --case {p5-group,p3-group,p4-group} --workdir DIR
                                     [--solution correct|naive|<каталог фикстуры>] [--date YYYY-MM-DD]

На фикстурах (DL-23): шаг 1 ключ и вариант → шаг 2 раздача (`manual`) → шаг 3 работа группы → шаг 4 снимок →
шаг 5 грейдер → шаг 6 P4 (replay + ручная финализация; только `p5-group`) → шаг 7 план удаления → шаг 8 итог.
Печатает по JSON-строке на шаг: {"step", "ok", "seconds", "detail"}; итог — `DIR/rehearsal-summary.json`.
Коды: 0 — все шаги ok; 1 — есть шаг не ok; 2 — ошибка входа (в т. ч. `--workdir` внутри репозитория курса).

Время шагов — машинное время (грейдер, раздача, запуск решений), а не время студентов: оно не оценивает PPA-13
и не попадает в историю реестра. Ключи, данные вариантов и итоги лежат только под `DIR/private/`;
в раздачу они не попадают. Тегов сдачи нет (DL-29): сдача — последнее состояние `main` в момент снимка.
Дефекты чужих модулей не обходятся: шаг падает с описанием, дефект уходит в PROGRESS.
"""
import argparse
import contextlib
import csv
import datetime
import hashlib
import io
import json
import os
import re
import runpy
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

AI = Path(__file__).resolve().parents[1]
if str(AI) not in sys.path:
    sys.path.insert(0, str(AI))

from cases import common  # noqa: E402
from distribute import batch_grade, distribute as dist, publish, snapshot  # noqa: E402
from distribute import transport as tr  # noqa: E402
from grader import contracts  # noqa: E402
from p4 import bank as p4bank  # noqa: E402
from p4 import config as p4config  # noqa: E402
from p4 import interfaces as p4if  # noqa: E402

FIX = AI / "fixtures"
CASES = AI / "cases"
FORBIDDEN_JSON_KEYS = ("seed", "reference", "dgp_truth", "known_errors")
FORBIDDEN_PREFIXES = ("key", "truth", "answers")
PROXY_VARS = ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "NO_PROXY", "http_proxy", "https_proxy", "all_proxy",
              "no_proxy", "GIT_PROXY_COMMAND", "GIT_SSH", "GIT_SSH_COMMAND", "HYP_GITHUB_TOKEN")
PANEL_SEED = 7                      # синтетическая панель П3, как фикстура AI-27 и тест AI-28
FINAL_LEVEL = 1                     # условный уровень репетиции: это не оценка (шаг 6)
STEPS = ("1_key_variant", "2_distribute", "3_group_work", "4_snapshot", "5_grader", "6_p4", "7_retention",
         "8_summary")

# кейс → (каталог фикстуры вариантов, подкаталог ключей, число вариантов, короткое имя для repo_id)
CASE_FIXTURES = {
    "p5-group": {"root": FIX / "engine-p5", "keys": "p5-group-clusters", "n_variants": 2, "short": "p5"},
    "p3-group": {"root": FIX / "variants-p3", "keys": "p3-group-offline", "n_variants": 1, "short": "p3"},
    "p4-group": {"root": FIX / "variants-p4", "keys": "p4-group-sequential", "n_variants": 1, "short": "p4"},
}
N_GROUPS = 2


class StepFailed(Exception):
    """Шаг не прошёл: сообщение — в detail."""


class InputError(ValueError):
    """Ошибка входа (код 2)."""


# ---------------------------------------------------------------- вспомогательное

def _sha256(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


@contextlib.contextmanager
def offline_env():
    """Окружение подпроцессов без прокси и токенов; git разрешает только протокол file."""
    saved = {k: os.environ.get(k) for k in (*PROXY_VARS, "GIT_ALLOW_PROTOCOL")}
    for k in PROXY_VARS:
        os.environ.pop(k, None)
    os.environ["GIT_ALLOW_PROTOCOL"] = "file"
    try:
        yield
    finally:
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


def _run(cmd, cwd, what, timeout=1800):
    p = subprocess.run([str(c) for c in cmd], cwd=cwd, capture_output=True, text=True, stdin=subprocess.DEVNULL,
                       timeout=timeout)
    if p.returncode != 0:
        tail = (p.stderr.strip().splitlines() or p.stdout.strip().splitlines() or [""])[-1]
        raise StepFailed(f"{what}: код {p.returncode}: {tail}")
    return p.stdout


def _numbers(obj):
    if isinstance(obj, bool):
        return
    if isinstance(obj, float):
        yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from _numbers(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _numbers(v)


def _json_keys(obj, path="$"):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield k, f"{path}.{k}"
            yield from _json_keys(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _json_keys(v, f"{path}[{i}]")


def leaks_in_clone(clone, key) -> list[str]:
    """INV-2: имена файлов, ключи JSON и числа эталона в клоне раздачи (без каталога `.git`)."""
    needles = sorted({repr(x) for x in _numbers(key["reference"]) if len(repr(x)) >= 8})
    found = []
    for p in sorted(Path(clone).rglob("*")):
        rel = p.relative_to(clone)
        if ".git" in rel.parts or not p.is_file():
            continue
        if p.name.lower().startswith(FORBIDDEN_PREFIXES):
            found.append(f"файл {rel}")
        try:
            text = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        if p.suffix == ".json" and not p.name.endswith(".schema.json"):   # схема results описывает свойство seed
            try:
                found += [f"{rel}: ключ {path}" for k, path in _json_keys(json.loads(text)) if k in FORBIDDEN_JSON_KEYS]
            except ValueError:
                pass
        found += [f"{rel}: число эталона {n}" for n in needles if n in text]
    return found


# ---------------------------------------------------------------- контекст репетиции

class Rehearsal:
    def __init__(self, case, workdir, solution="correct", date=None):
        if case not in CASE_FIXTURES:
            raise InputError(f"неизвестный кейс {case!r}; доступны {sorted(CASE_FIXTURES)}")
        self.case, self.fx = case, CASE_FIXTURES[case]
        self.case_dir = CASES / case
        self.workdir = Path(workdir)
        try:
            tr.check_outside(self.workdir)
        except tr.InsideRepoError as exc:
            raise InputError(str(exc)) from None
        if self.workdir.exists() and any(self.workdir.iterdir()):
            raise InputError(f"{self.workdir}: каталог не пуст")
        self.solution_dir, self.solution = self._pick_solution(solution)
        self.date = date or datetime.date.today().isoformat()
        try:
            datetime.date.fromisoformat(self.date)
        except ValueError:
            raise InputError("--date: формат YYYY-MM-DD") from None
        self.task_id = common.load_case(self.case_dir)["template"]["task_id"]
        self.private = self.workdir / "private"
        self.remotes = self.workdir / "remotes"
        self.inbox = self.workdir / "inbox"
        self.work = self.workdir / "work"
        self.snap_out = self.workdir / "snapshot"
        self.grades = self.private / "grades"
        self.local = self.private / "local"
        self.variants: list[str] = []         # variant_id по порядку
        self.keys: dict = {}                  # variant_id → ключ
        self.groups: list[dict] = []          # {repo_id, variant_id}
        self.snapshot_rows: dict = {}
        self.reports: dict = {}               # repo_id → (full, student)
        self.expected = None

    def _pick_solution(self, solution):
        root = FIX / "cases" / self.case
        names = sorted(p.name for p in root.iterdir() if p.is_dir())
        if solution in ("naive", "wrong"):
            wrong = [n for n in names if n != "correct"]
            if len(wrong) != 1:
                raise InputError(f"неверных фикстур у кейса {self.case}: {wrong}; укажите имя")
            solution = wrong[0]
        if solution not in names:
            raise InputError(f"нет решения {solution!r} у кейса {self.case}; доступны {names}")
        return root / solution, solution

    # ------------------------------------------------------------ шаг 1
    def step_key_variant(self):
        fx = self.fx
        keys = sorted((fx["root"] / "keys" / fx["keys"]).glob("*.json"))
        if len(keys) < fx["n_variants"]:
            raise StepFailed(f"в фикстуре {len(keys)} ключей, нужно {fx['n_variants']}")
        self.variants = [k.stem for k in keys[:fx["n_variants"]]]
        (self.private / "keys").mkdir(parents=True)
        for vid, src in zip(self.variants, keys):
            shutil.copyfile(src, self.private / "keys" / f"{vid}.json")
            self.keys[vid] = _json(src)
        for vid in self.variants:
            vdir = self.private / "variants" / vid
            vdir.mkdir(parents=True)
            self._build_variant(vid, vdir)
        self.groups = [{"repo_id": f"r-reh{fx['short']}{i + 1}", "variant_id": self.variants[i % len(self.variants)]}
                       for i in range(N_GROUPS)]
        return {"variants": self.variants, "groups": [g["repo_id"] for g in self.groups], "key_copy": "private/keys"}

    def _build_variant(self, vid, vdir):
        """Папка варианта для `distribute.py`: `manifest.json` + файлы без префикса `data/`."""
        root = self.fx["root"]
        if self.case == "p5-group":
            src = root / "data" / vid
            for p in src.iterdir():
                shutil.copyfile(p, vdir / p.name)
        elif self.case == "p3-group":
            src = root / "data" / vid
            manifest = _json(src / "manifest.json")
            for e in manifest:
                shutil.copyfile(src / Path(e["path"]).name, vdir / Path(e["path"]).name)
            from variants.p3 import synthetic_rossmann as S   # тестовая синтетика, не Rossmann (DL-23)
            S.write(vdir, PANEL_SEED)
            for name in ("train", "store"):
                f = vdir / f"{name}.csv"
                with open(f, "rb") as fh:
                    rows = sum(1 for _ in fh) - 1
                manifest.append({"path": f"data/{name}.csv", "sha256": _sha256(f), "rows": rows})
            (vdir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        else:
            from variants.p4 import build as B
            manifest = _json(root / "data" / vid / "manifest.json")
            gen = runpy.run_path(str(B.course_dir() / "data" / "generate_data.py"))
            with contextlib.redirect_stdout(io.StringIO()):
                df = gen["generate"](self.keys[vid]["generator"]["seed"])
            (entry,) = manifest
            csv_path = vdir / Path(entry["path"]).name
            df.to_csv(csv_path, index=False)
            if _sha256(csv_path) != entry["sha256"]:
                raise StepFailed(f"CSV варианта {vid}: sha256 не совпал с manifest (дрейф генератора П4)")
            shutil.copyfile(root / "data" / vid / "manifest.json", vdir / "manifest.json")

    # ------------------------------------------------------------ шаг 2
    def step_distribute(self):
        roster = self.workdir / "roster.csv"
        tr.write_csv(roster, ("repo_id", "variant_id", "group_id", "transport"),
                     [{**g, "group_id": f"g-{i + 1}", "transport": "manual"} for i, g in enumerate(self.groups)])
        self.roster = roster
        template = self.workdir / "template.git"
        publish.publish(template)
        transport = tr.get_transport("manual", store=self.remotes)
        done = dist.distribute(roster, self.case_dir, self.private / "variants", template, transport, self.remotes)
        if len(done) != N_GROUPS:
            raise StepFailed(f"раздано {len(done)} из {N_GROUPS}")
        self.work.mkdir(parents=True)
        for g in self.groups:
            rid = g["repo_id"]
            bare = self.remotes / f"{rid}.git"
            if not bare.is_dir():
                raise StepFailed(f"нет bare-репозитория {bare.name}")
            tr.git("clone", "-q", self.remotes / "outgoing" / f"{rid}.bundle", self.work / rid)
            leaks = leaks_in_clone(self.work / rid, self.keys[g["variant_id"]])
            if leaks:
                raise StepFailed(f"INV-2: в раздаче {rid} найдено: " + "; ".join(leaks[:5]))
            task = _json(self.work / rid / "task.json")
            g["task_fields"] = len(task["fields"])
        return {"remotes": [f"remotes/{g['repo_id']}.git" for g in self.groups], "leaks": 0,
                "template": "ai-track/template + task.template.json кейса"}

    # ------------------------------------------------------------ шаг 3
    def step_group_work(self):
        self.inbox.mkdir(parents=True)
        shas = {}
        for g in self.groups:
            rid, clone = g["repo_id"], self.work / g["repo_id"]
            remotes = tr.git("remote", "-v", cwd=clone)
            bad = [ln for ln in remotes.splitlines() if re.match(r"^\S+\s+\w+://", ln) or "@" in ln.split()[1]]
            if bad:
                raise StepFailed(f"{rid}: удалённый репозиторий не локальный: {bad[0]}")
            shutil.copytree(self.solution_dir / "src", clone / "src", dirs_exist_ok=True,
                            ignore=shutil.ignore_patterns("__pycache__"))
            _run([sys.executable, "src/solution.py"], clone, f"{rid}: запуск решения")
            if not (clone / "results.json").is_file():
                raise StepFailed(f"{rid}: решение не записало results.json")
            tr.git("add", "-A", cwd=clone)
            tr.git("commit", "-q", "-m", "solution", cwd=clone, env=tr.identity_env("group", "group@invalid"))
            smoke = _run([sys.executable, "tools/smoke.py"], clone, f"{rid}: smoke")
            if ": fail" in smoke:
                raise StepFailed(f"{rid}: smoke не зелёный: " + next(x for x in smoke.splitlines() if ": fail" in x))
            tr.git("bundle", "create", self.inbox / f"{rid}.bundle", "main", cwd=clone)
            shas[rid] = tr.git("rev-parse", "main", cwd=clone)
        self.expected_shas = shas
        return {"solution": self.solution, "smoke": "green", "submitted": "bundle в inbox (manual); тегов нет (DL-29)"}

    # ------------------------------------------------------------ шаг 4
    def step_snapshot(self):
        csv_path = snapshot.snapshot(self.roster, self.task_id, self.date, self.remotes, self.snap_out, self.inbox)
        self.snapshot_csv = csv_path
        self.archives = self.snap_out / "archives" / self.task_id / self.date
        rows = {r["repo_id"]: r for r in tr.read_csv(csv_path)}
        for g in self.groups:
            rid = g["repo_id"]
            r = rows.get(rid)
            if r is None or r["status"] != "ok":
                raise StepFailed(f"{rid}: статус снимка {r and r['status']}")
            if r["transport"] != "manual":
                raise StepFailed(f"{rid}: transport {r['transport']!r} != manual")
            if r["sha"] != self.expected_shas[rid]:
                raise StepFailed(f"{rid}: sha снимка не совпал с main группы")
            arch = self.archives / f"{rid}.bundle"
            if r["archive_sha256"] != _sha256(arch):
                raise StepFailed(f"{rid}: archive_sha256 не совпал с пересчётом")
            self.snapshot_rows[rid] = r
        return {"csv": str(csv_path.relative_to(self.workdir)), "rows": len(rows), "statuses": "ok"}

    # ------------------------------------------------------------ шаг 5
    def step_grader(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = batch_grade.batch(self.snapshot_csv, self.remotes, self.archives, self.private / "keys", self.grades)
        if code != 0:
            log = (self.grades / "batch.log").read_text(encoding="utf-8").strip()
            raise StepFailed(f"batch_grade: код {code}: {log}")
        validator = contracts.validator("grader-report")
        outcome = {}
        for g in self.groups:
            rid = g["repo_id"]
            full = _json(self.grades / rid / "report.full.json")
            student = _json(self.grades / rid / "report.student.json")
            for name, rep in (("full", full), ("student", student)):
                errs = [e.json_path for e in validator.iter_errors(rep)]
                if errs:
                    raise StepFailed(f"{rid}: report.{name}.json не проходит grader-report: {errs[:3]}")
            if any(k == "reference" for k, _ in _json_keys(student)):
                raise StepFailed(f"{rid}: в report.student.json есть эталон (DL-14)")
            self.reports[rid] = (full, student)
            outcome[rid] = self._check_outcome(rid, g["variant_id"], full)
        return {"solution": self.solution, **outcome[self.groups[0]["repo_id"]], "groups": len(self.groups)}

    def _check_outcome(self, rid, vid, full) -> dict:
        bad = {f["field"]: f for f in full["fields"] if f["consistency"] != "ok" or f["correctness"] != "ok"}
        status = full["summary"]["status"]
        if self.solution == "correct":
            if bad or status != "all_passed":
                raise StepFailed(f"{rid}: эталонное решение: не ok {sorted(bad)}, status = {status}")
            return {"status": status, "expected_fail": None}
        known = self.keys[vid]["known_errors"]
        if len(known) != 1:
            raise StepFailed(f"{rid}: ожидалась одна запись known_errors, найдено {len(known)}")
        exp = known[0]
        self.expected = exp
        got = bad.get(exp["field"])
        if sorted(bad) != [exp["field"]] or got["correctness"] != "fail" or got.get("misconception_id") != exp["misconception_id"]:
            raise StepFailed(f"{rid}: ожидался fail только у {exp['field']} с {exp['misconception_id']}; "
                             f"получено {sorted(bad)}")
        if status == "all_passed":
            raise StepFailed(f"{rid}: неверное решение дало all_passed")
        return {"status": status, "expected_fail": {"field": exp["field"], "misconception_id": exp["misconception_id"]}}

    # ------------------------------------------------------------ шаг 6
    def step_p4(self):
        if self.case != "p5-group":
            return {"skipped": "P4 в репетиции только для p5-group"}
        g = self.groups[0]
        rid, sha = g["repo_id"], self.snapshot_rows[g["repo_id"]]["sha"]
        _, student = self.reports[rid]
        tdir = self.local / rid / "transcript"
        tdir.mkdir(parents=True)
        replay = _json(FIX / "p4" / "transcript.replay.json")
        replay["submission_id"], replay["sha"] = rid, sha            # привязка к сдаче из снимка (копия фикстуры)
        tpath = tdir / "transcript.json"
        tpath.write_text(json.dumps(replay, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        got = p4if.get_transcript("replay", path=tpath).transcript(rid, sha)
        if got["source"] != "replay":
            raise StepFailed("транскрипт: source != replay")
        bank = p4bank.load_bank(AI / "p4" / "question_bank" / "p5-group.toml")
        rubric = p4bank.load_rubric(self.case_dir / "rubric.toml")
        bank_ids = {q["id"] for q in bank["questions"]}
        dialog = p4if.get_dialog("replay", path=tpath)
        asked, state = [], {"asked": []}
        while (q := dialog.next_question(state)) is not None:
            if q["question_id"] not in bank_ids:
                raise StepFailed(f"вопрос replay {q['question_id']!r} не из банка")
            asked.append(q["question_id"])
            state["asked"].append(q["question_id"])
        manual = p4if.ManualDialog(bank, rubric, student)
        state, order = {"asked": []}, []
        while (q := manual.next_question(state)) is not None:
            if p4bank.PLACEHOLDER_RE.search(q["text"]):
                raise StepFailed(f"вопрос {q['question_id']}: плейсхолдер не подставлен")
            order.append(q["question_id"])
            state["asked"].append(q["question_id"])
        if order != p4if.protocol_order(bank, rubric):
            raise StepFailed("порядок ManualDialog != protocol_order")
        cfg = p4config.load_config(AI / "p4" / "config.example.json")
        role = cfg["finalizer_role"]
        levels = ",".join(f"{c['id']}={FINAL_LEVEL}" for c in rubric["criteria"])
        final_path = self.local / rid / "final.json"
        _run([sys.executable, AI / "p4" / "finalize.py", "--rubric", self.case_dir / "rubric.toml", "--levels", levels,
              "--finalized-by", role, "--date", self.date, "--out", final_path], AI, "finalize.py")
        final = _json(final_path)
        errs = [e.message for e in contracts.validator("p4-final").iter_errors(final)]
        if errs or final["path"] != "manual" or final["finalized_by"] != role:
            raise StepFailed(f"p4-final: {errs or (final['path'], final['finalized_by'])}")
        self.p4 = {"repo_id": rid, "final": final_path, "role": role}
        return {"repo_id": rid, "replay_questions": len(asked), "protocol_questions": len(order),
                "path": final["path"], "finalized_by": role, "final": str(final_path.relative_to(self.workdir))}

    # ------------------------------------------------------------ шаг 7
    def step_retention(self):
        if self.case != "p5-group":
            return {"skipped": "реестр хранения нужен только записям P4 (p5-group)"}
        rid = self.p4["repo_id"]
        registry = self.local / "retention.csv"
        row = {"repo_id": rid, "defense_date": self.date, "finalized_at": self.date, "appeal_opened_at": "",
               "appeal_closed_at": "", "consent_recording": "yes", "consent_research": "no",
               "consent_form_version": "F1-rehearsal", "withdrawn_recording_at": "", "withdrawn_research_at": ""}
        header = ["repo_id", "defense_date", "finalized_at", "appeal_opened_at", "appeal_closed_at",
                  "consent_recording", "consent_research", "consent_form_version", "withdrawn_recording_at",
                  "withdrawn_research_at"]
        with open(registry, "w", encoding="utf-8", newline="") as f:
            f.write("# РЕПЕТИЦИЯ: выдуманная строка, не данные студентов\n")
            w = csv.DictWriter(f, header, lineterminator="\n")
            w.writeheader()
            w.writerow(row)
        out = _run([sys.executable, AI / "p4" / "retention.py", "plan", "--registry", registry, "--local-root",
                    self.local, "--as-of", self.date], AI, "retention.py plan")
        lines = [ln.split("\t") for ln in out.strip().splitlines()[1:]]
        states = [ln[3] for ln in lines]
        if not lines or set(states) != {"future"}:
            raise StepFailed(f"retention plan: ожидались только future, получено {states}")
        return {"actions": [f"{ln[1]}:{ln[3]}" for ln in lines], "due": 0}


def rehearse(case, workdir, solution="correct", date=None, log=None) -> dict:
    """Весь цикл; возвращает итог (записывается в `rehearsal-summary.json`). `log(record)` — на каждый шаг."""
    log = log or (lambda rec: print(json.dumps(rec, ensure_ascii=False), flush=True))
    r = Rehearsal(case, workdir, solution, date)
    r.workdir.mkdir(parents=True, exist_ok=True)
    funcs = (r.step_key_variant, r.step_distribute, r.step_group_work, r.step_snapshot, r.step_grader, r.step_p4,
             r.step_retention)
    records = []
    ok_so_far = True
    with offline_env():
        for name, fn in zip(STEPS, funcs):
            if not ok_so_far:
                break
            t0 = time.monotonic()
            try:
                detail, ok = fn(), True
            except (StepFailed, tr.GitError, tr.SubmissionInvalid, tr.SubmissionMissing, ValueError, OSError,
                    KeyError, subprocess.TimeoutExpired) as exc:
                detail, ok = f"{type(exc).__name__}: {exc}", False
            rec = {"step": name, "ok": ok, "seconds": round(time.monotonic() - t0, 2), "detail": detail}
            records.append(rec)
            log(rec)
            ok_so_far = ok
    summary = {"case": case, "solution": r.solution, "date": r.date,
               "steps": [{"step": x["step"], "ok": x["ok"], "seconds": x["seconds"]} for x in records],
               "note": "машинное время репетиции агента (грейдер, раздача, запуск решений); не оценка PPA-13",
               "all_ok": len(records) == len(funcs) and ok_so_far}
    rec = {"step": STEPS[-1], "ok": summary["all_ok"], "seconds": 0.0, "detail": {"all_ok": summary["all_ok"]}}
    summary["steps"].append({"step": rec["step"], "ok": rec["ok"], "seconds": rec["seconds"]})
    (r.workdir / "rehearsal-summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
                                                      encoding="utf-8")
    log(rec)
    return summary


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Офлайн-репетиция полного цикла P1 (AI-15)")
    ap.add_argument("--case", required=True, choices=sorted(CASE_FIXTURES))
    ap.add_argument("--workdir", required=True, metavar="DIR", help="пустой каталог вне репозитория курса")
    ap.add_argument("--solution", default="correct", help="correct | naive | имя каталога фикстуры кейса")
    ap.add_argument("--date", default=None, metavar="YYYY-MM-DD", help="дата снимка и финализации (по умолчанию сегодня)")
    args = ap.parse_args(argv)
    try:
        summary = rehearse(args.case, args.workdir, args.solution, args.date)
    except InputError as exc:
        print(f"ошибка: {exc}", file=sys.stderr)
        return 2
    return 0 if summary["all_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
