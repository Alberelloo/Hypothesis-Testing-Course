"""ENV-14 — живой интерактив в «Лектории»: автозапуск слайда, ядро при открытии, индикация, пустые виджеты.

Постановка — бриф ведущего (спеки нет, как у ENV-13). Инварианты (нумерация продолжает ENV-серию, 88+):

  ENV-88  структурный  в данных каждого занятия у code-ячейки есть `run ∈ {auto, manual}`; множество
                         автозапуска (code, роль content/fragment, не manual, не exec_blocked) на каждом
                         слайде совпадает с составом «↺ слайд» и лежит в ячейках слайдов.
  ENV-89  структурный  интерактив распознаётся и по сохранённому widget-view, и по вызову interact() в коде
                         (регулярка берётся из исходника рендера, а не копируется): ячейки с interact() без
                         сохранённых выводов («пустые виджеты») перечислены и входят в автозапуск.
  ENV-90  структурный  ведущий: ядро подключается при открытии занятия, auto-ячейки показанного слайда
                         исполняются сами и один раз, сцена следует за state, расчёт и ядро — честной
                         индикацией; аудитория: `?autorun=1` и `?kernel=off`; кнопка запуска — только
                         в окне ведущего; CSP не тронут.
  ENV-91  структурный  канал ядра: execute() ждёт ответ по msg_id отправленного запроса (дефект: ключ
                         генерировался отдельно от header — execute_reply никогда не завершал execute);
                         разрыв соединения завершает ожидающие ячейки; очередь останавливает автозапуск
                         по ошибке видимой ячейки показанного слайда.
  ENV-92  исполняемый  авто-ячейки первого интерактивного слайда (лекция 5: импорты и interact с matplotlib; лекция 10 в закреплённом окружении
                          даёт ImportError — нет anywidget, см. reports/coder-ENV-14.md) исполняются по порядку ноутбука
                         без ошибок; второй клиент (аудитория), подключённый к тому же ядру, получает их
                         вывод по iopub (в т.ч. widget-view и comm_open), а служебные сообщения чужой
                         сессии отличимы фильтром по session ведущего; `.ipynb` занятия исполнением не меняется.
"""
import hashlib
import json
import re
from pathlib import Path

import pytest

from exec_helpers import ROOT

JS = ROOT / 'env' / 'js'
WIDGET_VIEW = 'application/vnd.jupyter.widget-view+json'
# Интерактив, который автор пометил `run: manual` намеренно (тяжёлый): автозапуск его не трогает.
# Сейчас пусто: все распознанные interact()-ячейки остаются auto (проверяет ENV-89).
MANUAL_INTERACTIVE = set()

try:  # session-фикстура jupyter_server и WS-клиент — те же, что в ENV-43…52
    from test_ENV02 import KernelClient, _http, server  # noqa: F401
    HAS_SERVER_DEPS = True
except ImportError:  # хост без websocket/jupyter_server: структурные тесты работают, исполняемый — skip
    HAS_SERVER_DEPS = False

    @pytest.fixture(scope='session')
    def server(built_site):  # noqa: F811
        pytest.skip('нет зависимостей jupyter_server/websocket — исполняемый тест пропускается')


def _read(path):
    return path.read_text(encoding='utf-8')


def _load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def _lessons(site):
    """(запись манифеста, данные занятия) по каждому занятию бандла."""
    env_dir = site.out / 'env'
    for entry in _load(env_dir / 'manifest.json')['lessons']:
        yield entry, _load(env_dir / 'data' / f'{entry["slug"]}.json')


def _fn_body(src, signature):
    """Текст функции от строки-заголовка до парной закрывающей скобки (скобки в строках не считаются)."""
    at = src.find(signature)
    assert at >= 0, signature
    i = src.index('{', at)
    depth, quote = 0, None
    while i < len(src):
        ch = src[i]
        if quote:
            if ch == '\\':
                i += 2
                continue
            if ch == quote:
                quote = None
        elif ch in '\'"`':
            quote = ch
        elif ch == '{':
            depth += 1
        elif ch == '}':
            depth -= 1
            if depth == 0:
                return src[at:i + 1]
        i += 1
    raise AssertionError(f'нет парной скобки: {signature}')


def _is_auto(cell):
    """Множество автозапуска — то же, что у «↺ слайд»/«↺ всё» (состав проверяет test_env91 по исходнику)."""
    return (cell['type'] == 'code' and cell['role'] in ('content', 'fragment')
            and cell['run'] != 'manual' and not cell['exec_blocked'])


def _strip_comment(line):
    """`#` вне кавычек — комментарий (те же правила, что stripComment в env/js/render.js)."""
    quote, k = None, 0
    while k < len(line):
        ch = line[k]
        if ch == '\\':
            k += 2
            continue
        if quote:
            if line.startswith(quote, k):
                k += len(quote) - 1
                quote = None
        elif ch == '#':
            return line[:k]
        elif ch in '\'"':
            quote = ch * 3 if line.startswith(ch * 3, k) else ch
        k += 1
    return line


def _js_interact_rx(js):
    """Регулярка распознавания interact() — из исходника рендера (один источник, без копии)."""
    m = re.search(r'const INTERACT_CALL = /(.+?)/;', js)
    assert m, 'в render.js нет INTERACT_CALL'
    return re.compile(m.group(1))


# ---------------------------------------------------------------- ENV-88: run в данных и множество автозапуска

def test_env88_run_flag_and_autorun_set(built_site):
    """ENV-88: `run` есть у каждой code-ячейки; на каждом слайде автозапуск = состав «↺ слайд»."""
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    total, auto_total, manual = 0, 0, []
    for entry, data in _lessons(built_site):
        cells = data['cells']
        for slide in data['slides']:
            on_slide = {i for i in slide['cells'] if cells[i]['type'] == 'code'}
            auto = {c['i'] for c in cells if c['slide'] == slide['n'] and _is_auto(c)}
            # «↺ слайд» ведущего — code-ячейки слайда с run !== 'manual' (заблокированные исполнитель пропускает)
            rerun = {i for i in on_slide if cells[i]['run'] != 'manual' and not cells[i]['exec_blocked']}
            assert auto == rerun, (entry['slug'], slide['n'], sorted(auto ^ rerun))
            assert auto <= on_slide
        for cell in cells:
            if cell['type'] != 'code':
                continue
            total += 1
            assert cell['run'] in ('auto', 'manual'), (entry['slug'], cell['i'], cell['run'])
            if cell['run'] == 'manual':
                manual.append((entry['slug'], cell['i']))
            auto_total += _is_auto(cell)
    assert total >= 100, total
    assert auto_total >= total - len(manual) - sum(           # всё, что не manual и не заблокировано, — auto
        1 for e, d in _lessons(built_site) for c in d['cells'] if c['type'] == 'code' and c['exec_blocked'])
    assert len(manual) <= total // 10, manual   # «по умолчанию auto» (бриф, п. 1): manual — редкая пометка


# ---------------------------------------------------------------- ENV-89: пустые виджеты

def test_env89_interactive_recognized_by_output_or_call(built_site):
    """ENV-89: interact()-ячейки без сохранённых выводов распознаны по коду и входят в автозапуск."""
    js = _read(JS / 'render.js')
    rx = _js_interact_rx(js)
    empty, saved_total, call_total = [], 0, 0
    for entry, data in _lessons(built_site):
        for cell in data['cells']:
            if cell['type'] != 'code':
                continue
            has_view = any(o.get('output_type') in ('execute_result', 'display_data')
                           and WIDGET_VIEW in (o.get('data') or {}) for o in cell.get('outputs', []))
            by_call = any(rx.search(_strip_comment(line)) for line in cell['source'].splitlines())
            if has_view:
                saved_total += 1
                assert by_call, (entry['slug'], cell['i'], 'widget-view без interact() в коде')
            if by_call:
                call_total += 1
                if not has_view:
                    empty.append((entry['slug'], cell['i'], cell['slide']))
                    assert _is_auto(cell) or (entry['slug'], cell['i']) in MANUAL_INTERACTIVE, (entry['slug'], cell['i'])
    assert saved_total >= 10, saved_total
    assert call_total == saved_total + len(empty), (saved_total, call_total, len(empty))
    assert 1 <= len(empty) <= 5, empty   # карточка запуска стоит ровно на них, пока автор не сохранит выводы
    # рендер: маркер ставится и по флагу, и по вызову; карточка — на месте отсутствующих выводов
    assert 'function looksInteractive(cell)' in js
    assert 'cell.interactive || looksInteractive(cell)' in js
    assert 'function interactiveCard(cell, opts)' in js
    outputs_for = _fn_body(js, 'function outputsFor(cell, opts)')
    assert ('if (isInteractive(cell) && !(cell.outputs && cell.outputs.length)) return cellOut(interactiveCard(cell, opts), cell.i);'
            in outputs_for)


# ---------------------------------------------------------------- ENV-90: окна ведущего и аудитории

# ---------------------------------------------------------------- ENV-91: канал ядра и очередь

def test_env91_execute_keyed_by_request_msg_id_and_close_rejects():
    """ENV-91: execute() ждёт ответ по msg_id отправленного запроса; разрыв соединения завершает ожидание."""
    k = _read(JS / 'kernel.js')
    execute = _fn_body(k, 'execute(code)')
    assert "const hdr = header('execute_request', this.session);" in execute
    assert 'this._pending.set(hdr.msg_id, pending);' in execute
    assert 'header: hdr,' in execute
    assert "header: header('execute_request', this.session)," not in execute   # дефект: второй msg_id
    assert "return Promise.reject(new Error('Ядро не подключено'));" in execute
    connect = _fn_body(k, 'async _connect()')
    # бинарный кадр (буферы сообщения) не роняет обработчик: JSON такого сообщения приходит текстовым кадром
    assert "ws.onmessage = (ev) => { if (typeof ev.data !== 'string') return; this._handle(JSON.parse(ev.data)); };" in connect
    assert "p.reject(new Error('Соединение с ядром закрыто'))" in connect
    assert 'this._pending.clear();' in connect and 'if (opened && this.onClose) this.onClose();' in connect
    auto = _fn_body(k, 'export function isAutoCell(cell)')
    for token in ("cell.type === 'code'", "cell.role === 'content' || cell.role === 'fragment'",
                  "cell.run !== 'manual'", '!cell.exec_blocked'):
        assert token in auto, token
    pending = _fn_body(k, 'export function pendingAutoCells(')
    assert 'for (const cell of data.cells)' in pending                 # порядок ноутбука
    assert 'if (!isAutoCell(cell) || hasResult(cell.i)) continue;' in pending
    pump = _fn_body(k, 'async pump()')
    assert 'if (this.auto && res && res.stopQueue) this.cancelAuto();' in pump
    request = _fn_body(k, 'request(indices, auto)')
    assert 'if (this.pumping && !this.auto) return;' in request and 'this.cancelAuto();' in request
    assert 'cancelAuto() { this.items = this.items.filter((it) => !it.auto); }' in k
    assert 'async shutdown()' in k


# ---------------------------------------------------------------- ENV-92: исполнение и iopub второму клиенту

@pytest.mark.slow
def test_env92_slide_cells_in_order_reach_second_client(server, built_site):
    """ENV-92: авто-ячейки первого интерактивного слайда — по порядку ноутбука, без ошибок; второй клиент
    (аудитория) получает их вывод по iopub, фильтр по session ведущего отличает чужое; .ipynb не меняется."""
    import websocket

    lesson = 'l05'
    data = _load(built_site.out / 'env' / 'data' / f'{lesson}.json')
    slide_n = min(s['n'] for s in data['slides'] if s['interactive'])
    auto = [c for c in data['cells'] if c['slide'] is not None and c['slide'] <= slide_n and _is_auto(c)]
    interactive = [c for c in auto if c['interactive']]
    assert len(interactive) == 1 and interactive[0]['slide'] == slide_n, (slide_n, [c['i'] for c in interactive])
    assert len(auto) >= 2, [c['i'] for c in auto]
    notebook = next((ROOT / '1. Дизайн и анализ экспериментов').glob('05.*/lecture.ipynb'))
    before = hashlib.sha256(notebook.read_bytes()).hexdigest()
    # Ядро — как у клиента: notebooks/<slug> внутри бандла (ENV-02 §A).
    status, body = _http(server['url'], 'api/kernels', server['token'], method='POST',
                         body={'name': 'python3', 'path': 'notebooks/' + lesson})
    assert status in (200, 201), (status, body)
    kernel_id = json.loads(body)['id']
    presenter = KernelClient(server, kernel_id)
    audience = KernelClient(server, kernel_id)
    audience.connect()   # как окно аудитории: подключено до исполнения и слушает iopub
    order, raws = [], []
    try:
        for cell in auto:
            presenter.send_execute(cell['source'])
            msg_id = f'{presenter.session}-{presenter._seq}'
            outputs, reply = presenter.recv_reply(timeout=300)
            assert reply is not None and reply['content']['status'] == 'ok', (cell['i'], reply)
            errors = [m for m in outputs if m['msg_type'] == 'error']
            assert not errors, (cell['i'], errors and errors[0]['content'])
            order.append((msg_id, cell['i']))
        audience.ws.settimeout(15)
        while True:       # вычитаем всё, что аудитория получила за время исполнения
            try:
                raw = audience.ws.recv()
            except websocket.WebSocketTimeoutException:
                break
            if not raw:
                break
            raws.append(raw)
    finally:
        presenter.close()
        audience.close()
        _http(server['url'], f'api/kernels/{kernel_id}', server['token'], method='DELETE')
    msgs = [json.loads(raw) for raw in raws]
    mine = [m for m in msgs if (m.get('parent_header') or {}).get('session') == presenter.session]
    # у второго клиента есть служебные сообщения своей сессии (status при подключении) — фильтр по
    # session ведущего обязателен; shell-ответы уходят только исполняющему, аудитория видит iopub
    assert len(msgs) - len(mine) >= 1, len(msgs)
    assert all(m['channel'] == 'iopub' for m in msgs)
    seen = [m['parent_header']['msg_id'] for m in mine if m['msg_type'] == 'execute_input']
    assert seen == [mid for mid, _ in order], (seen, order)
    by_parent = {}
    for m in mine:
        by_parent.setdefault(m['parent_header']['msg_id'], []).append(m)
    kinds = ('stream', 'display_data', 'execute_result', 'error', 'comm_open', 'comm_msg', 'clear_output')
    produced = 0
    for mid, i in order:
        seq = by_parent[mid]
        idles = [k for k, m in enumerate(seq)
                 if m['msg_type'] == 'status' and m['content']['execution_state'] == 'idle']
        assert idles, (i, 'нет status:idle')
        last_out = max((k for k, m in enumerate(seq) if m['msg_type'] in kinds), default=-1)
        assert idles[-1] > last_out, (i, 'вывод после status:idle')
        assert not any(m['msg_type'] == 'error' for m in seq), i
        produced += sum(1 for m in seq if m['msg_type'] in kinds)
    assert produced >= 1, produced
    widget_mid = next(mid for mid, i in order if i == interactive[0]['i'])
    widget_msgs = by_parent[widget_mid]
    views = [m for m in widget_msgs
             if m['msg_type'] == 'display_data' and WIDGET_VIEW in (m['content'].get('data') or {})]
    comms = [m for m in widget_msgs if m['msg_type'] == 'comm_open']
    assert views and comms, [m['msg_type'] for m in widget_msgs]
    assert views[0]['content']['data'][WIDGET_VIEW]['model_id']
    # ipywidgets 8 открывает comm с target_name «jupyter.widget» (имя модуля — jupyter-widgets)
    assert comms[0]['content']['target_name'] == 'jupyter.widget'
    assert hashlib.sha256(notebook.read_bytes()).hexdigest() == before   # среда не пишет в .ipynb
