#!/usr/bin/env python3
"""Локальный тест-стенд AI-трека Курса I.

Запуск:  python ai-track/testbench/server.py [--port 8787]
Открыть: http://127.0.0.1:8787

Только стандартная библиотека. Сеть не открывается, кроме локального порта.
Все прогоны идут во временном каталоге вне репозитория курса.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PYTHON = sys.executable
IS_WINDOWS = sys.platform.startswith("win")
# Полный цикл (репетиция) исполняет грейдер, а он намеренно Linux-only:
# POSIX-аудит-хук, os.killpg, PATH=/usr/bin:/bin. На Windows — только через сервер.
LINUX_ONLY = "Полный цикл требует Linux: грейдер использует POSIX-аудит и killpg. " \
             "На Windows откройте стенд через SSH-туннель к серверу (см. README, раздел «Windows»)."
RUNS: dict[str, dict] = {}
HISTORY: list[dict] = []
LOCK = threading.Lock()

SCENARIOS = [
    {
        "id": "p5-correct",
        "kind": "rehearsal",
        "group": "P1",
        "title": "Полный цикл P1 — кейс П5, верное решение",
        "who": "студент (группа) → преподаватель",
        "what": "ключ и вариант → раздача → работа группы → снимок → грейдер → P4 → план хранения",
        "expect": "все шаги ok, грейдер: all_passed",
        "seconds": "≈15 с",
    },
    {
        "id": "p5-naive",
        "kind": "rehearsal",
        "group": "P1",
        "title": "Тот же кейс, неверное решение (проверка разбора заблуждения)",
        "who": "студент (группа) → преподаватель",
        "what": "грейдер должен поймать ошибку и назвать поле и заблуждение",
        "expect": "шаг 5: some_failed, field=cluster_p, misconception_id=MC-trust-4a",
        "seconds": "≈15 с",
        "solution": "naive",
    },
    {
        "id": "p3-panel",
        "kind": "rehearsal",
        "group": "P3",
        "title": "Кейс П3 — DiD и панель (синтетическая панель)",
        "who": "студент (группа) → преподаватель",
        "what": "синтетическая панель вместо Rossmann, ключ, раздача, грейдер",
        "expect": "все шаги ok; шаги P4 и хранения пропущены (только для П5)",
        "seconds": "≈15 с",
    },
    {
        "id": "p4-group",
        "kind": "rehearsal",
        "group": "P4",
        "title": "Кейс П4 — последовательное тестирование",
        "who": "студент (группа) → преподаватель",
        "what": "ключ, раздача, работа группы, снимок, грейдер",
        "expect": "все шаги ok",
        "seconds": "≈15 с",
    },
    {
        "id": "bank-p5",
        "kind": "files",
        "group": "P2",
        "title": "Разминка к П5 (P2): набор вопросов",
        "who": "преподаватель",
        "what": "показать набор, проверить формат и время",
        "expect": "3–5 закрытых вопросов, «Время: 10–12 минут», разборы в details",
        "seconds": "мгновенно",
        "paths": [
            "1. Дизайн и анализ экспериментов/bank/05a-p5-clusters.md",
            "1. Дизайн и анализ экспериментов/bank/05b-p6-bayes.md",
        ],
    },
    {
        "id": "grader-contracts",
        "kind": "files",
        "group": "T1",
        "title": "Контракты сдачи и отчёта грейдера",
        "who": "система",
        "what": "показать схемы: сдача, отчёт грейдера, пример невалидного отчёта",
        "expect": "схемы на месте, примеры невалидных отчётов помечены",
        "seconds": "мгновенно",
        "paths": [
            "ai-track/contracts/README.md",
            "ai-track/contracts/grader-report.schema.json",
        ],
    },
    {
        "id": "probe",
        "kind": "probe",
        "group": "стенд",
        "title": "Самопроверка стенда (без курса)",
        "who": "стенд",
        "what": "запускает короткий python-процесс и показывает вывод",
        "expect": "код 0, строка ok",
        "seconds": "мгновенно",
    },
]

SCENARIO_BY_ID = {s["id"]: s for s in SCENARIOS}


def _now() -> str:
    return time.strftime("%H:%M:%S")


def _emit(run_id: str, line: str) -> None:
    with LOCK:
        RUNS[run_id]["lines"].append(line)


def _finish(run_id: str, ok: bool, result: dict | None = None) -> None:
    with LOCK:
        run = RUNS[run_id]
        run["status"] = "done"
        run["ok"] = ok
        run["result"] = result or {}
        run["finished"] = _now()
        HISTORY.append(
            {
                "run_id": run_id,
                "scenario": run["scenario"],
                "title": run["title"],
                "ok": ok,
                "started": run["started"],
                "finished": run["finished"],
                "seconds": round(time.time() - run["t0"], 1),
            }
        )


def _parse_rehearsal(result: dict, wd: Path) -> tuple[bool, dict]:
    steps = []
    summary_path = wd / "rehearsal-summary.json"
    all_ok = False
    if summary_path.exists():
        try:
            summary = json.loads(summary_path.read_text(encoding="utf-8"))
            steps = summary.get("steps", [])
            all_ok = bool(summary.get("all_ok"))
        except Exception as exc:  # noqa: BLE001
            result["summary_error"] = str(exc)
    result["steps"] = steps
    result["all_ok"] = all_ok
    return all_ok, result


def _run_rehearsal(run_id: str, sc: dict) -> None:
    wd = Path(tempfile.mkdtemp(prefix="ai-testbench-", dir=tempfile.gettempdir()))
    case = {"p5-correct": "p5-group", "p5-naive": "p5-group",
            "p3-panel": "p3-group", "p4-group": "p4-group"}[sc["id"]]
    cmd = [PYTHON, "ai-track/rehearsal/run.py", "--case", case,
           "--workdir", str(wd)]
    if sc.get("solution"):
        cmd += ["--solution", sc["solution"]]
    _emit(run_id, f"$ {' '.join(cmd)}")
    proc = subprocess.Popen(
        cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL,
    )
    deadline = time.time() + 600
    result: dict = {}
    while True:
        line = proc.stdout.readline()
        if line:
            line = line.rstrip("\n")
            _emit(run_id, line)
            stripped = line.strip()
            if stripped.startswith("{") and stripped.endswith("}"):
                try:
                    obj = json.loads(stripped)
                except json.JSONDecodeError:
                    obj = None
                if isinstance(obj, dict) and "steps" in obj:
                    result = obj
        elif proc.poll() is not None:
            break
        if time.time() > deadline:
            proc.kill()
            _emit(run_id, "ТАЙМАУТ 600 с — процесс остановлен")
            break
    rc = proc.wait()
    result.setdefault("returncode", rc)
    ok, result = _parse_rehearsal(result, wd)
    _emit(run_id, f"каталог прогона: {wd}")
    shutil.rmtree(wd, ignore_errors=True)
    _finish(run_id, ok and rc == 0, result)


def _run_files(run_id: str, sc: dict) -> None:
    preview = []
    for rel in sc.get("paths", []):
        path = ROOT / rel
        item = {"path": rel, "exists": path.exists(), "lines": []}
        if path.exists() and path.is_file():
            try:
                text = path.read_text(encoding="utf-8")
                item["lines"] = text.splitlines()[:60]
                item["size"] = len(text)
            except Exception as exc:  # noqa: BLE001
                item["error"] = str(exc)
        preview.append(item)
        _emit(run_id, f"{'ЕСТЬ' if path.exists() else 'НЕТ'}  {rel}")
    _finish(run_id, all(p["exists"] for p in preview), {"files": preview})


def _run_probe(run_id: str, sc: dict) -> None:
    _emit(run_id, "запуск короткого процесса…")
    proc = subprocess.run(
        [PYTHON, "-c", "print('ok'); print('stdout работает')"],
        capture_output=True, text=True, encoding="utf-8", timeout=30,
        stdin=subprocess.DEVNULL,
    )
    for line in (proc.stdout or "").splitlines():
        _emit(run_id, line)
    _finish(run_id, proc.returncode == 0, {"returncode": proc.returncode})


def _execute(run_id: str, sc: dict) -> None:
    try:
        kind = sc["kind"]
        if kind == "rehearsal":
            _run_rehearsal(run_id, sc)
        elif kind == "files":
            _run_files(run_id, sc)
        elif kind == "probe":
            _run_probe(run_id, sc)
        else:
            raise ValueError(f"неизвестный тип сценария: {kind}")
    except Exception as exc:  # noqa: BLE001
        _emit(run_id, traceback.format_exc())
        _finish(run_id, False, {"error": str(exc)})


def start_run(scenario_id: str) -> str | None:
    sc = SCENARIO_BY_ID.get(scenario_id)
    if sc is None:
        return None
    if sc["kind"] == "rehearsal" and IS_WINDOWS:
        return None
    run_id = uuid_short()
    with LOCK:
        RUNS[run_id] = {
            "run_id": run_id,
            "scenario": scenario_id,
            "title": sc["title"],
            "status": "running",
            "ok": None,
            "lines": [],
            "result": {},
            "started": _now(),
            "t0": time.time(),
        }
    threading.Thread(target=_execute, args=(run_id, sc), daemon=True).start()
    return run_id


def uuid_short() -> str:
    import uuid

    return uuid.uuid4().hex[:12]


HTML = """<!doctype html>
<html lang="ru"><head><meta charset="utf-8">
<title>Тест-стенд AI-трека Курса I</title>
<style>
:root{--bg:#0f1419;--panel:#182028;--line:#2a3542;--fg:#e6edf3;--mut:#8b98a5;
--ok:#3fb950;--bad:#f85149;--acc:#4f9cf9;}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.55 -apple-system,Segoe UI,Roboto,sans-serif}
header{padding:20px 24px;border-bottom:1px solid var(--line);display:flex;gap:16px;align-items:baseline;flex-wrap:wrap}
h1{font-size:19px;margin:0}
.sub{color:var(--mut);font-size:13px}
main{display:grid;grid-template-columns:380px 1fr;gap:16px;padding:16px;align-items:start}
@media(max-width:900px){main{grid-template-columns:1fr}}
.card{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:12px;margin-bottom:10px}
.sc{border-left:3px solid var(--acc)}
.sc.done-ok{border-left-color:var(--ok)}
.sc.done-bad{border-left-color:var(--bad)}
.sc h3{font-size:14px;margin:0 0 6px}
.sc p{margin:2px 0;font-size:12.5px;color:var(--mut)}
button{background:var(--acc);border:0;color:#fff;padding:8px 14px;border-radius:8px;cursor:pointer;font-size:13px;margin-top:8px}
button:disabled{opacity:.5;cursor:default}
#log{background:#0b1015;border:1px solid var(--line);border-radius:10px;padding:12px;
font:12.5px/1.5 ui-monospace,Consolas,monospace;white-space:pre-wrap;max-height:420px;overflow:auto}
#result{white-space:pre-wrap;font:12.5px/1.5 ui-monospace,Consolas,monospace;color:var(--mut)}
.badge{display:inline-block;padding:1px 8px;border-radius:99px;font-size:11.5px;margin-left:8px}
.b-ok{background:rgba(63,185,80,.15);color:var(--ok)}
.b-bad{background:rgba(248,81,73,.15);color:var(--bad)}
.b-run{background:rgba(79,156,249,.15);color:var(--acc)}
.tabs{display:flex;gap:8px;margin-bottom:10px;flex-wrap:wrap}
.tab{padding:6px 12px;border:1px solid var(--line);border-radius:99px;cursor:pointer;font-size:13px;color:var(--mut)}
.tab.on{background:var(--panel);color:var(--fg);border-color:var(--acc)}
table{border-collapse:collapse;width:100%;font-size:12.5px}
th,td{border:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}
th{background:#111820;color:var(--mut);font-weight:500}
.hist{font-size:12px;color:var(--mut)}
</style></head><body>
<header>
  <h1>Тест-стенд AI-трека Курса I</h1>
  <span class="sub">локально · без сети · всё во временных каталогах</span>
</header>
<!--BANNER-->
<main>
  <section id="left">
    <div class="tabs">
      <div class="tab on" data-tab="sc">Сценарии</div>
      <div class="tab" data-tab="ep">Входные точки</div>
      <div class="tab" data-tab="hist">История</div>
    </div>
    <div id="tab-sc"></div>
    <div id="tab-ep" style="display:none"></div>
    <div id="tab-hist" style="display:none"></div>
  </section>
  <section>
    <div class="card">
      <div style="display:flex;justify-content:space-between;align-items:center">
        <b id="run-title">Выберите сценарий слева</b>
        <span id="run-badge"></span>
      </div>
    </div>
    <div id="log">Здесь появится живой вывод.</div>
    <div class="card" style="margin-top:10px">
      <b>Разобранный результат</b>
      <div id="result" style="margin-top:6px">—</div>
    </div>
  </section>
</main>
<script>
let scenarios=[], entry=[], current=null, timer=null;
const el=id=>document.getElementById(id);

async function load(){
  const r=await fetch('/api/scenarios'); scenarios=await r.json();
  const e=await fetch('/api/entry-points'); entry=await e.json();
  renderScenarios(); renderEntry();
}
function groupColor(s){return s.done===true?'done-ok':(s.done===false?'done-bad':'')}
function renderScenarios(){
  const box=el('tab-sc'); box.innerHTML='';
  const groups={};
  scenarios.forEach(s=>{(groups[s.group]=groups[s.group]||[]).push(s)});
  Object.keys(groups).forEach(g=>{
    const h=document.createElement('div'); h.className='sub'; h.style.margin='10px 0 6px';
    h.textContent='Блок '+g; box.appendChild(h);
    groups[g].forEach(s=>{
      const d=document.createElement('div');
      d.className='card sc '+groupColor(s);
      d.innerHTML='<h3>'+s.title+'</h3><p><b>Кто:</b> '+s.who+'</p><p><b>Что происходит:</b> '+s.what+'</p>'
        +'<p><b>Ожидание:</b> '+s.expect+'</p><p class="sub">'+s.seconds+' · <code>'+s.id+'</code></p>';
      const b=document.createElement('button'); b.textContent='Проверить'; b.dataset.sid=s.id;
      b.onclick=()=>run(s.id); d.appendChild(b); box.appendChild(d);
    });
  });
}
function renderEntry(){
  const box=el('tab-ep');
  let h='<div class="card"><table><tr><th>№</th><th>Вход</th><th>Кто</th><th>Как проверяем</th><th>Что должно быть</th></tr>';
  entry.forEach(e=>{h+='<tr><td>'+e.id+'</td><td><b>'+e.title+'</b><br>'+e.how+'</td><td>'+e.who+
    '</td><td>'+e.check+'</td><td>'+e.expect+'</td></tr>';});
  h+='</table></div>'; box.innerHTML=h;
}
function renderHistory(){
  const box=el('tab-hist');
  if(!history.length){box.innerHTML='<div class="card hist">Пока пусто — запустите сценарий.</div>';return;}
  let h='<div class="card"><table><tr><th>Время</th><th>Сценарий</th><th>Итог</th><th>Сек</th></tr>';
  history.slice().reverse().forEach(x=>{h+='<tr><td>'+x.finished+'</td><td>'+x.title+'</td><td>'+
    (x.ok?'<span class="b-ok badge">ok</span>':'<span class="b-bad badge">fail</span>')+'</td><td>'+x.seconds+'</td></tr>';});
  h+='</table></div>'; box.innerHTML=h;
}
let history=[];
async function run(sid){
  el('run-title').textContent='Запуск: '+sid; el('run-badge').innerHTML='<span class="badge b-run">идёт</span>';
  el('log').textContent=''; el('result').textContent='—';
  const r=await fetch('/api/run',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({id:sid})});
  const j=await r.json();
  if(!j.run_id){el('log').textContent='Ошибка: '+(j.error||'не удалось запустить');return;}
  current=j.run_id; poll();
}
async function poll(){
  if(!current) return;
  const r=await fetch('/api/runs/'+current); const j=await r.json();
  el('log').textContent=(j.lines||[]).join('\\n');
  el('log').scrollTop=el('log').scrollHeight;
  if(j.status==='running'){timer=setTimeout(poll,600);return;}
  el('run-badge').innerHTML=j.ok?'<span class="badge b-ok">ok</span>':'<span class="badge b-bad">fail</span>';
  el('result').textContent=JSON.stringify(j.result,null,2);
  const h=await fetch('/api/history'); history=await h.json(); renderHistory();
}
document.querySelectorAll('.tab').forEach(t=>t.onclick=()=>{
  document.querySelectorAll('.tab').forEach(x=>x.classList.remove('on')); t.classList.add('on');
  ['sc','ep','hist'].forEach(n=>el('tab-'+n).style.display='none');
  el('tab-'+t.dataset.tab).style.display='block';
  if(t.dataset.tab==='hist') renderHistory();
});
load();
</script></body></html>"""

ENTRY_POINTS = [
    {"id": "E1", "title": "Разминка P2", "who": "преподаватель",
     "how": "берёт набор из bank/, проводит 10–12 минут в начале семинара",
     "check": "открыть набор, проверить 3–5 закрытых вопросов и разборы",
     "expect": "набор существует, время 10–12 минут, разборы в details"},
    {"id": "E2", "title": "Раздача вариантов", "who": "преподаватель",
     "how": "publish.py → distribute.py (транспорт manual)",
     "check": "репетиция, шаг 2: в клоне нет ключей и эталонов",
     "expect": "утечек 0, репозитории созданы"},
    {"id": "E3", "title": "Сдача работы через git", "who": "студент",
     "how": "работа в шаблоне, smoke, коммит, bundle в inbox",
     "check": "репетиция, шаг 3: решение запускается, smoke зелёный",
     "expect": "сдача принята, снимок фиксирует SHA main"},
    {"id": "E4", "title": "Проверка грейдером", "who": "система",
     "how": "batch_grade.py по снимку",
     "check": "репетиция, шаг 5 с верной и неверной фикстурой",
     "expect": "верное: all_passed; неверное: fail с полем и misconception_id"},
    {"id": "E5", "title": "Практика P1 в аудитории", "who": "группа студентов",
     "how": "группа решает кейс с агентом, сдаёт, защищает",
     "check": "сценарий P1 + инструкции teacher.md",
     "expect": "укладывается в пару, роли распределены"},
    {"id": "E6", "title": "Защита P4", "who": "студент → преподаватель",
     "how": "запись → транскрипт → вопросы → аналитик → финализация человеком",
     "check": "репетиция, шаг 6 (replay-транскрипт)",
     "expect": "вопросы из банка, финализация человеком, путь manual"},
    {"id": "E7", "title": "Хранение записей", "who": "преподаватель",
     "how": "retention.py plan по дате финализации",
     "check": "репетиция, шаг 7",
     "expect": "план удаления, нет просроченных действий"},
    {"id": "E8", "title": "Калибровка P4", "who": "преподаватель",
     "how": "разметка работ, сравнение с моделью, порог",
     "check": "документ p4/CALIBRATION.md + формы PPA",
     "expect": "порог задан до данных, режим formative до калибровки"},
    {"id": "E9", "title": "Замеры PPA", "who": "преподаватель",
     "how": "формы замеров по каждому допущению",
     "check": "ai-track/approbation/forms/",
     "expect": "форма на каждое проверяемое PPA, без имён студентов"},
    {"id": "E10", "title": "Генератор данных", "who": "система",
     "how": "make_key.py по описанию кейса",
     "check": "репетиция, шаг 1 (ключ и вариант)",
     "expect": "ключ с известной истиной, вариант без ключа"},
]


class Handler(BaseHTTPRequestHandler):
    server_version = "ai-testbench/1.0"

    def log_message(self, *args):  # noqa: D401, ANN002
        pass

    def _send(self, code: int, body: bytes, ctype: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code: int, obj) -> None:
        self._send(code, json.dumps(obj, ensure_ascii=False).encode("utf-8"),
                   "application/json; charset=utf-8")

    def do_GET(self) -> None:  # noqa: N802
        path = self.path.split("?", 1)[0]
        if path in ("/", "/index.html"):
            banner = ""
            if IS_WINDOWS:
                banner = (
                    '<div style="margin:0 0 10px;padding:10px 12px;border-radius:8px;'
                    'background:rgba(248,81,73,.12);border:1px solid rgba(248,81,73,.4);'
                    'color:#f0b8b5;font-size:13px">Windows: полный цикл (репетиция) требует Linux — '
                    'грейдер использует POSIX-аудит. Откройте стенд через SSH-туннель к серверу: '
                    '<code>ssh -L 8787:127.0.0.1:8787 claude "cd /root/Hypothesis-Testing-Course &amp;&amp; '
                    '.venv-tests/bin/python ai-track/testbench/server.py"</code>, затем '
                    '<code>http://127.0.0.1:8787</code>. Сценарии файлов и самопроверка работают локально.'
                    '</div>'
                )
            body = HTML.replace("<!--BANNER-->", banner)
            self._send(200, body.encode("utf-8"), "text/html; charset=utf-8")
            return
        if path == "/api/scenarios":
            with LOCK:
                payload = []
                for sc in SCENARIOS:
                    last = next((h for h in reversed(HISTORY) if h["scenario"] == sc["id"]), None)
                    item = {k: v for k, v in sc.items() if k != "paths"}
                    item["done"] = None if last is None else last["ok"]
                    if sc["kind"] == "rehearsal" and IS_WINDOWS:
                        item["blocked"] = LINUX_ONLY
                    payload.append(item)
            self._json(200, payload)
            return
        if path == "/api/entry-points":
            self._json(200, ENTRY_POINTS)
            return
        if path == "/api/history":
            with LOCK:
                self._json(200, list(HISTORY))
            return
        if path.startswith("/api/runs/"):
            run_id = path.rsplit("/", 1)[-1]
            with LOCK:
                run = RUNS.get(run_id)
            if run is None:
                self._json(404, {"error": "прогон не найден"})
                return
            with LOCK:
                self._json(200, dict(run))
            return
        self._json(404, {"error": "нет такого маршрута"})

    def do_POST(self) -> None:  # noqa: N802
        if self.path.split("?", 1)[0] != "/api/run":
            self._json(404, {"error": "нет такого маршрута"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(length).decode("utf-8") or "{}")
        except (ValueError, json.JSONDecodeError):
            self._json(400, {"error": "некорректный JSON"})
            return
        sid = payload.get("id")
        sc = SCENARIO_BY_ID.get(sid) if isinstance(sid, str) else None
        if sc is None:
            self._json(400, {"error": f"неизвестный сценарий: {sid!r}"})
            return
        if sc["kind"] == "rehearsal" and IS_WINDOWS:
            self._json(409, {"error": LINUX_ONLY})
            return
        run_id = start_run(sid)
        if run_id is None:
            self._json(400, {"error": f"неизвестный сценарий: {sid!r}"})
            return
        self._json(200, {"run_id": run_id})


def main() -> int:
    parser = argparse.ArgumentParser(description="Тест-стенд AI-трека Курса I")
    parser.add_argument("--port", type=int, default=8787)
    args = parser.parse_args()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"Тест-стенд: http://127.0.0.1:{args.port}  (Ctrl+C — остановить)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nостановлено")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

