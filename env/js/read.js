// Режим чтения (specs/ENV-01.md §F + ENV-05 п.2 + ENV-06 B/F/H + ENV-07 + ENV-20): ноутбук прокруткой,
// решения свёрнуты, без заметок и skip; иерархическое оглавление по заголовкам.
//
// ENV-20: чтение — единственный режим «Лектория», интерактив доступен прямо в нём: на каждой code-ячейке
// есть ▶ (одиночной, в группе кода и в решении). Ядро поднимается при первом нажатии (python env/serve.py):
// чтение, в котором ничего не запускали, к ядру не обращается. Перед нажатой ячейкой по порядку ноутбука
// исполняются auto-ячейки от начала занятия до её слайда без живого результата (догон; ошибка — не
// результат, упавшая исполняется заново) — иначе виджет, зависящий от прежних ячеек, упадёт с NameError.
// Выводы обновляются на месте. `?kernel=off` — статическое
// чтение без обращений к ядру; `?autorun=1` — auto-ячейки занятия исполняются сверху вниз при открытии.
// Полоса ядра над текстом — честная индикация (запуск, расчёт и размер очереди, готово, плашка) и
// управление: ■ прервать, ⟳ перезапустить ядро. До первого ▶ её нет.

import { renderCellList, renderMarkdownInline, normalizeTitle, outputsFromIopub, patchCellOutputs } from './render.js';
import { initTheme, subscribe } from './theme.js';
import { Kernel, RunQueue, executeWithLimit, isAutoCell, pendingAutoCells } from './kernel.js';
import { WidgetRuntime } from './widgets.js';

const PARAMS = new URLSearchParams(location.search);
const TOC_KEY = 'lectorium.toc.v1';
const REVEAL_KEY = 'lectorium.reveal.v1';
const WIDGET_VIEW = 'application/vnd.jupyter.widget-view+json';
const CELL_LIMIT_MS = 300 * 1000; // лимит на ячейку — как умолчание «300 с» у ведущего (ENV-02 §E)

function slug() {
  return location.hash.slice(1) || 'l01';
}

// Первый ATX-заголовок markdown-ячейки → { text, level }, иначе null.
function headingOf(source) {
  const first = (source || '').split('\n', 1)[0] || '';
  const m = /^\s{0,3}(#{1,6})\s+(.+?)\s*$/.exec(first);
  if (!m) return null;
  return { text: m[2].replace(/#+\s*$/, '').trim(), level: m[1].length };
}

function tocOpen() {
  try {
    const v = localStorage.getItem(TOC_KEY);
    if (v === null) return window.matchMedia('(min-width: 60rem)').matches;
    return v !== '0';
  } catch (e) { return true; }
}

function applyToc(open) {
  document.body.classList.toggle('toc-hidden', !open);
  const btn = document.getElementById('btn-toc');
  if (btn) {
    btn.textContent = open ? '▾ Оглавление' : '▸ Оглавление';
    btn.setAttribute('aria-expanded', String(open));
  }
}

function toggleToc() {
  const open = document.body.classList.contains('toc-hidden');
  applyToc(open);
  try { localStorage.setItem(TOC_KEY, open ? '1' : '0'); } catch (e) { /* ignore */ }
}

// ENV-06 H: чтение хранит раскрытия в localStorage (по ключу слага и индексу ячейки).
function revealMap() {
  try {
    const all = JSON.parse(localStorage.getItem(REVEAL_KEY) || '{}');
    return (all && all[slug()]) || {};
  } catch (e) { return {}; }
}

function onToggle(key, val) {
  try {
    const all = JSON.parse(localStorage.getItem(REVEAL_KEY) || '{}');
    if (!all || typeof all !== 'object') return;
    if (!all[slug()]) all[slug()] = {};
    all[slug()][key] = val;
    localStorage.setItem(REVEAL_KEY, JSON.stringify(all));
  } catch (e) { /* ignore */ }
}

let _tocItems = [];

function buildToc(data) {
  const el = document.getElementById('toc');
  if (!el) return;
  el.textContent = '';
  _tocItems = [];
  for (let i = 0; i < data.cells.length; i += 1) {
    const cell = data.cells[i];
    if (cell.role === 'notes' || cell.role === 'skip') continue;
    if (cell.type !== 'markdown') continue;
    const h = headingOf(cell.source);
    if (!h) continue;
    const depth = Math.min(h.level, 4) - 1;
    const a = document.createElement('a');
    a.href = '#cell-' + i;
    a.className = 'toc-l' + depth;
    renderMarkdownInline(a, h.text);
    a.addEventListener('click', (ev) => {
      ev.preventDefault();
      const target = document.getElementById('cell-' + i);
      if (target) target.scrollIntoView({ behavior: 'smooth', block: 'start' });
    });
    el.appendChild(a);
    _tocItems.push(a);
  }
}

let _raf = null;
function onScroll() {
  if (_raf) return;
  _raf = requestAnimationFrame(() => {
    _raf = null;
    updateActive();
  });
}

function updateActive() {
  if (!_tocItems.length) return;
  let current = null;
  for (const a of _tocItems) {
    const id = a.getAttribute('href').slice(1);
    const target = document.getElementById(id);
    if (target && target.getBoundingClientRect().top <= 96) current = a;
  }
  if (!current) return;
  for (const a of _tocItems) {
    const on = a === current;
    a.classList.toggle('current', on);
    if (on) a.setAttribute('aria-current', 'true');
    else a.removeAttribute('aria-current');
  }
  current.scrollIntoView({ block: 'nearest' });
}

let data = null;
let lesson = null;
let h1Title = '';
let tocBuilt = false;

// ENV-07: заголовок занятия в чтении не дублируется. Титульная ячейка — первая markdown-ячейка,
// чей ATX-заголовок после нормализации совпадает с заголовком страницы (h1). Сравнение по
// нормализованному тексту снимает расхождение «1.01.» / «01.», скобок и дефисов.
function titleCellIndex(data, h1) {
  const norm = normalizeTitle(h1);
  for (let i = 0; i < data.cells.length; i += 1) {
    const c = data.cells[i];
    if (c.role === 'notes' || c.role === 'skip') continue;
    if (c.type !== 'markdown') continue;
    const h = headingOf(c.source);
    if (h && normalizeTitle(h.text) === norm) return i;
  }
  for (let i = 0; i < data.cells.length; i += 1) {
    const c = data.cells[i];
    if (c.role === 'notes' || c.role === 'skip') continue;
    if (c.type === 'markdown' && headingOf(c.source)) return i;
  }
  return -1;
}

// ---- ядро и очередь исполнения (ENV-20) ----
let server = null;          // {ip, port, token} из server.json
let kernel = null;          // одно ядро на занятие; поднимается при первом ▶
let widgets = null;         // WidgetRuntime: живые ipywidgets (ENV-02b)
let kernelStarting = null;  // параллельные нажатия ждут одного и того же запуска
let kernelConnected = false;
let kernelGen = 0;          // поколение ядра: исполнение прежнего поколения после ⟳ состояние не меняет
let liveOutputs = {};       // { <i>: [выводы iopub] } — память чтения; в .ipynb не пишется
let runStates = {};         // { <i>: {status, n, at} }
let noticeText = null;      // плашка о ядре: нет serve.py, потеря соединения, ?kernel=off
let pageHidden = false;     // страница ушла (pagehide): поднявшееся ядро сразу останавливается

// ENV-14: ?kernel=off — чтение работает статически и к ядру не обращается (проверки, съёмка).
function kernelOff() { return PARAMS.get('kernel') === 'off'; }

const runQueue = new RunQueue(execRead); // последовательная очередь: догон + нажатая ячейка, ?autorun=1

// Опции рендера — одни для полной перерисовки и для точечного обновления выводов ячейки.
function renderOpts() {
  return {
    reveal: revealMap(),
    onToggle,
    idFor: (i) => 'cell-' + i,
    titleCell: titleCellIndex(data, h1Title),
    runControls: true,
    runStates,
    liveOutputs,
    onRun: runCell,
    onRestart: restartKernel,
    displayWidget: widgets ? (id, el, ci) => widgets.displayWidget(id, el, ci) : null,
    hasWidgetModel: widgets ? (id) => widgets.hasModel(id) : null,
    live: kernelConnected,
  };
}

// Пока очередь идёт (догон до нажатой ячейки), ▶ остальных ячеек приглушены — очередь одна.
function setBusy(on) {
  const app = document.getElementById('app');
  if (app) app.classList.toggle('kernel-busy', on);
  updateStrip();
}

function requestRun(indices, auto) {
  runQueue.request(indices, auto);
  setBusy(runQueue.items.length > 0);
}

// Полоса ядра над текстом — честная индикация и управление (ENV-20): чтение, где ничего не запускали,
// её не показывает. Ядро запускается / идёт расчёт (с числом ячеек в очереди — догон бывает долгим) /
// ядро готово; плашка (нет serve.py, потеря соединения, ?kernel=off) встаёт туда же.
function updateStrip() {
  const strip = document.getElementById('kernel-strip');
  const text = document.getElementById('kernel-notice');
  if (!strip || !text) return;
  const running = runningCell();
  let msg = noticeText;
  let runningNow = false;
  if (!msg && (kernelStarting || kernel)) {
    if (kernelStarting || !kernelConnected) msg = '◌ ядро запускается…';
    else if (running !== null || runQueue.items.length > 0) {
      runningNow = true;
      const rest = runQueue.items.length;
      msg = '● расчёт идёт…' + (rest > 0 ? ' В очереди ещё ячеек: ' + rest + '.' : '');
    } else msg = '○ ядро готово — нажмите ▶ на code-ячейке';
  }
  strip.hidden = !msg;
  if (msg) text.textContent = msg;
  const bi = document.getElementById('btn-interrupt');
  if (bi) bi.hidden = !runningNow;
  const br = document.getElementById('btn-restart');
  if (br) br.hidden = kernelOff();
}

// ■: расчёт останавливается — очередь сбрасывается, текущая ячейка получает KeyboardInterrupt.
function interruptKernel() {
  runQueue.cancel();
  if (kernel && kernelConnected) kernel.interrupt();
}

// Полная перерисовка: позиция прокрутки и фокус на ▶ той же ячейки сохраняются.
function renderAll() {
  const container = document.getElementById('app');
  if (!container || !data) return;
  const y = window.scrollY;
  const focusIndex = focusedRunCell(container);
  container.textContent = '';
  container.className = 'read with-toc';
  container.classList.toggle('kernel-busy', runQueue.items.length > 0);

  const h1 = document.createElement('h1');
  h1.textContent = h1Title;
  container.appendChild(h1);

  const indices = [];
  for (let i = 0; i < data.cells.length; i += 1) {
    const cell = data.cells[i];
    if (cell.role === 'notes' || cell.role === 'skip') continue;
    indices.push(i);
  }
  renderCellList(container, data, indices, renderOpts());
  addRunBars(container);

  if (!tocBuilt) {
    tocBuilt = true; // оглавление от темы и очереди не зависит — строится один раз
    buildToc(data);
  }
  applyToc(tocOpen());
  window.scrollTo(0, y);
  if (focusIndex !== null) focusRunButton(container, focusIndex);
  updateStrip();
}

// ▶ в группах кода и решениях. Рендер ставит панель запуска только одиночной code-ячейке (иначе было
// достаточно ведущему: группы и решения исполнялись автозапуском слайда), а в чтении запустить нужно
// любую ячейку — «Интерактив · нажмите ▶» не должно висеть без кнопки. Ячейкам без панели ставим такую же
// перед выводами; кнопки ведут на те же runCell/restartKernel.
function makeRunBar(i) {
  const st = runStates[i] || null;
  const bar = document.createElement('div');
  bar.className = 'run-bar';
  bar.setAttribute('data-run-cell', String(i));
  const btn = document.createElement('button');
  btn.type = 'button';
  btn.className = 'run-button';
  btn.textContent = '▶';
  btn.title = 'Выполнить ячейку';
  if (st && st.status === 'running') btn.disabled = true;
  btn.addEventListener('click', () => runCell(i));
  bar.appendChild(btn);
  if (st && st.n !== null && st.n !== undefined) {
    const n = document.createElement('span');
    n.className = 'run-count';
    n.textContent = '[' + st.n + ']';
    bar.appendChild(n);
  }
  if (st && st.status === 'running') {
    const sp = document.createElement('span');
    sp.className = 'run-spinner';
    sp.textContent = 'исполняется…';
    bar.appendChild(sp);
  }
  if (st && st.status === 'error') {
    const rb = document.createElement('button');
    rb.type = 'button';
    rb.className = 'run-restart';
    rb.textContent = '⟳ перезапустить ядро';
    rb.addEventListener('click', () => { restartKernel(); });
    bar.appendChild(rb);
  }
  return bar;
}

function addRunBars(container) {
  for (const out of Array.from(container.querySelectorAll('[data-cell-out]'))) {
    const i = parseInt(out.getAttribute('data-cell-out'), 10);
    const cell = data.cells[i];
    if (!cell || cell.type !== 'code' || cell.exec_blocked) continue;
    if (container.querySelector('.cell[data-cell="' + i + '"] .run-bar')) continue; // одиночная ячейка: панель уже есть
    if (out.classList.contains('widget-card')) continue; // у карточки интерактива уже есть «▶ запустить»
    out.parentNode.insertBefore(makeRunBar(i), out);
  }
}

// Фокус после перерисовки возвращается на ▶ той же ячейки (клавиатура не теряет место в занятии).
function focusedRunCell(container) {
  const active = document.activeElement;
  if (!active || !container.contains(active)) return null;
  const box = active.closest('.cell[data-cell]');
  if (box) return box.getAttribute('data-cell');
  const bar = active.closest('.run-bar[data-run-cell]');
  return bar ? bar.getAttribute('data-run-cell') : null;
}

function focusRunButton(container, index) {
  const btn = container.querySelector('.cell[data-cell="' + index + '"] .run-bar .run-button')
    || container.querySelector('.run-bar[data-run-cell="' + index + '"] .run-button');
  if (btn) btn.focus({ preventScroll: true });
}

// ENV-14: обновить на месте только выводы ячейки — живой виджет остаётся тем же узлом DOM.
function patchOutputs(i) {
  const cell = data ? data.cells[i] : null;
  const app = document.getElementById('app');
  if (!cell || !app) return;
  patchCellOutputs(app, cell, renderOpts());
}

function runningCell() {
  for (const key of Object.keys(runStates)) {
    if (runStates[key].status === 'running') return parseInt(key, 10);
  }
  return null;
}

function nowTime() {
  const d = new Date();
  return String(d.getHours()).padStart(2, '0') + ':' + String(d.getMinutes()).padStart(2, '0');
}

function isWidgetOutput(o) {
  return o && (o.output_type === 'display_data' || o.output_type === 'execute_result')
    && o.data && Object.prototype.hasOwnProperty.call(o.data, WIDGET_VIEW);
}

// ENV-02b: хосты виджетов — текущая ячейка и пересчёт interact (ENV-17).
const widgetHost = {
  currentCell: runningCell,
  onWidgetOutput: (cell, msg) => {
    const converted = outputsFromIopub([msg]);
    if (!converted.length) return;
    // Пересчитанный вывод помечаем: clear_output пересчёта снимает только его, а вывод первого вызова
    // (стоит выше виджета, как в Jupyter) остаётся на месте.
    for (const o of converted) o.recalc = true;
    const outs = liveOutputs[cell] || [];
    liveOutputs[cell] = outs.concat(converted);
    patchOutputs(cell);
  },
  onWidgetClear: (cell) => {
    // Пересчёт interact: виджет и вывод первого вызова остаются, пересчитанный вывод заменяется новым.
    const outs = liveOutputs[cell] || [];
    liveOutputs[cell] = outs.filter((o) => isWidgetOutput(o) || !o.recalc);
    patchOutputs(cell);
  },
  // ENV-14: выводы виджетов — только от исполнения этого окна, не от чужой сессии на том же ядре.
  acceptSession: (sid) => !!kernel && !!sid && kernel.session === sid,
};

async function serverFor() {
  if (server) return server;
  const res = await fetch('server.json');
  if (!res.ok) throw new Error('server.json не найден — запустите python env/serve.py');
  server = await res.json();
  return server;
}

// ENV-20: спокойная плашка вместо аварийного вида; без ядра занятие остаётся читаемым.
function noKernelNoticeText(e) {
  if (kernelOff()) return 'Ядро отключено параметром ?kernel=off — занятие показывается по сохранённым выводам.';
  const why = e && e.message && !/server\.json/.test(e.message) ? e.message + '. ' : '';
  return 'Ядро не запущено — запустите python env/serve.py и нажмите ▶ ещё раз. ' + why
    + 'Занятие показывается по сохранённым выводам.';
}

// Ядро поднимается только отсюда — при первом ▶ (⟳ без ядра); при открытии чтения ядро не трогается.
// Параллельные вызовы ждут одного и того же запуска.
function ensureKernel() {
  if (kernel && kernelConnected) return Promise.resolve();
  if (kernelOff()) return Promise.reject(new Error('Ядро отключено параметром ?kernel=off'));
  if (kernelStarting) return kernelStarting;
  kernelStarting = startKernel().finally(() => { kernelStarting = null; });
  updateStrip();
  return kernelStarting;
}

async function startKernel() {
  const srv = await serverFor();
  kernelGen += 1;
  if (kernel) { kernel.onClose = null; try { kernel.close(); } catch (e) { /* уже закрыт */ } }
  const k = new Kernel(srv);
  kernel = k;
  widgets = null;
  kernelConnected = false;
  k.onClose = () => { onKernelLost(k); };
  const w = new WidgetRuntime(k, widgetHost);
  try { await w.init(); } catch (e) { /* AMD-стек не загрузился — виджеты останутся заглушками ENV-13 */ }
  widgets = w;
  k.onIopub = (msg) => { if (widgets && widgets.kernel === k) widgets.handleIopubOutput(msg); };
  try {
    await k.start(slug()); // cwd ядра — notebooks/<slug>/ внутри бандла (ENV-02 §A)
  } catch (e) {
    if (kernel === k) { kernel = null; widgets = null; }
    // Ядро могло подняться на сервере, хотя канал не открылся, — не оставляем сироту.
    if (k.kernelId) k.shutdown().catch(() => { /* ядро могло быть остановлено раньше */ });
    throw e;
  }
  kernelConnected = true;
  noticeText = null;
  // Страницу закрыли, пока ядро поднималось (pagehide пришёлся на ожидание ответа): ядро на сервере
  // не должно оставаться сиротой — удаляем сразу после подъёма.
  if (pageHidden) await k.shutdown().catch(() => { /* ядро могло быть остановлено раньше */ });
}

// ENV-14: соединение с ядром потеряно (остановлен serve.py, ядро умерло) — честная плашка вместо
// молчаливого ожидания; ячейки возвращаются к сохранённым выводам, ▶ или ⟳ поднимает новое ядро.
function onKernelLost(k) {
  if (kernel !== k) return;
  kernelConnected = false;
  kernel = null;
  widgets = null;
  liveOutputs = {};
  runStates = {};
  runQueue.cancel();
  noticeText = 'Соединение с ядром потеряно — запустите python env/serve.py и нажмите ▶ или ⟳.';
  renderAll();
}

// Единый исполнитель ячейки (ENV-02 §C, ENV-14, ENV-20). Возвращает {error, stopQueue}: ошибка в догоне
// не мешает дойти до нажатой ячейки (она покажет свою ошибку); ошибка в ?autorun=1 останавливает
// оставшийся автозапуск (как Run All в Jupyter).
async function execRead(i, auto) {
  const cell = data ? data.cells[i] : null;
  if (!cell || cell.type !== 'code') return { error: false, stopQueue: false };
  if (cell.exec_blocked) return { error: false, stopQueue: false }; // ENV-02 E: %pip/!pip/%conda не исполняются
  if (kernelOff()) { // статический режим: ячейка остаётся с сохранёнными выводами, подсказка — в плашке
    noticeText = noKernelNoticeText(null);
    runQueue.cancel();
    renderAll();
    return { error: true, stopQueue: true };
  }
  const gen = kernelGen;
  liveOutputs[i] = [];
  runStates[i] = { i, status: 'running', n: null, at: null };
  patchOutputs(i);
  updateStrip();
  let isError = false;
  try {
    await ensureKernel();
    if (!kernel || !kernelConnected) throw new Error('Ядро не подключено');
    const { res, timedOut } = await executeWithLimit(kernel, cell.source, CELL_LIMIT_MS);
    const outputs = outputsFromIopub(res.outputs);
    if (timedOut) {
      outputs.push({ output_type: 'error', ename: 'Timeout',
        evalue: 'Превышен лимит ' + Math.round(CELL_LIMIT_MS / 1000) + ' с — исполнение прервано', traceback: [] });
    }
    liveOutputs[i] = outputs;
    isError = timedOut || res.outputs.some((m) => m.msg_type === 'error');
    const n = res.reply && res.reply.content ? res.reply.content.execution_count : null;
    runStates[i] = { i, status: isError ? 'error' : 'done', n, at: nowTime() };
  } catch (e) {
    if (gen !== kernelGen) return { error: true, stopQueue: false }; // ⟳ во время исполнения: состояние уже сброшено
    liveOutputs[i] = [{ output_type: 'error', ename: 'Error',
      evalue: String((e && e.message) || e), traceback: [] }];
    isError = true;
    runStates[i] = { i, status: 'error', n: null, at: nowTime() };
    if (!kernelConnected) {
      if (!noticeText) noticeText = noKernelNoticeText(e);
      runQueue.cancel(); // без ядра остаток очереди упал бы с той же ошибкой в каждой ячейке
    }
  }
  // Промежуточные ячейки догона обновляются на месте; когда очередь опустела — полная перерисовка,
  // чтобы панели запуска (номер исполнения, ▶) пришли в актуальное состояние.
  if (runQueue.items.length > 0) patchOutputs(i);
  else renderAll();
  updateStrip();
  return { error: isError, stopQueue: isError && !!auto };
}

// ▶: перед нажатой ячейкой исполняются auto-ячейки от начала занятия до её слайда без живого результата
// (догон по порядку ноутбука), затем — сама ячейка. Ошибка — не результат: auto-ячейка, упавшая с ошибкой
// (в т.ч. KeyboardInterrupt после ■), перед нажатой исполняется заново — иначе читатель получил бы
// NameError из-за прерванного догона. manual-ячейки читатель запускает сам. Пока идёт ручная
// последовательность, новое ▶ не ставится в очередь (RunQueue); во время ?autorun=1 нажатие отменяет
// ещё не начатый автозапуск и исполняет свою последовательность.
function runCell(i) {
  const cell = data ? data.cells[i] : null;
  if (!cell || cell.type !== 'code' || cell.exec_blocked) return;
  const to = cell.slide === null || cell.slide === undefined ? -1 : cell.slide;
  const hasResult = (k) => liveOutputs[k] !== undefined && !(runStates[k] && runStates[k].status === 'error');
  const pending = pendingAutoCells(data, hasResult, 0, to).filter((k) => k !== i);
  pending.push(i);
  pending.sort((a, b) => a - b);
  requestRun(pending, false);
}

// ⟳: старое ядро останавливается на сервере (даже если оно не отвечает на interrupt), ожидающие
// исполнения завершаются отказом закрытия канала, поднимается новое. In-place restart REST для этого
// не годится: ответ на execute прерванного исполнения не приходит и очередь висела бы до перезагрузки.
// Выводы прежнего ядра недействительны — показываются сохранённые.
async function restartKernel() {
  const k = kernel;
  kernel = null;
  widgets = null;
  kernelConnected = false;
  kernelGen += 1;
  runQueue.cancel();
  if (k) {
    k.onClose = null;
    k.close();
    try { await k.shutdown(); } catch (e) { /* ядро могло быть остановлено раньше */ }
  }
  // Старая очередь завершается (её ожидающие execute получили отказ закрытием канала).
  for (let t = 0; runQueue.pumping && t < 200; t += 1) await new Promise((r) => setTimeout(r, 5));
  liveOutputs = {};
  runStates = {};
  noticeText = null;
  renderAll();
  try {
    await ensureKernel();
  } catch (e) {
    noticeText = noKernelNoticeText(e);
  }
  renderAll();
}

// ENV-20: ?autorun=1 — auto-ячейки занятия в порядке ноутбука (то же множество, что «↺ всё» у ведущего).
function autoIndices() {
  const out = [];
  for (const cell of data.cells) {
    if (isAutoCell(cell)) out.push(cell.i);
  }
  return out;
}

async function main() {
  initTheme();
  const s = slug();
  const manifest = await (await fetch('manifest.json')).json();
  lesson = (manifest.lessons || []).find((l) => l.slug === s);
  data = await (await fetch('data/' + s + '.json')).json();
  h1Title = (lesson ? lesson.id + '. ' : '') + (lesson ? lesson.title : slug());

  renderAll();
  document.getElementById('btn-toc').addEventListener('click', toggleToc);
  document.getElementById('btn-interrupt').addEventListener('click', interruptKernel);
  document.getElementById('btn-restart').addEventListener('click', restartKernel);
  window.addEventListener('scroll', onScroll, { passive: true });
  // ENV-10: смена темы (в т.ч. «как в системе») → перерисовка без перезагрузки.
  subscribe(() => { const y = window.scrollY; renderAll(); window.scrollTo(0, y); });
  // ENV-20: уход со страницы останавливает ядро читателя (перезагрузка поднимет новое по ▶) — в том
  // числе ещё не подключённое (сирота на сервере оставался, если страницу закрывали во время подъёма);
  // возврат из кэша страниц приходит с уже закрытым каналом — честно показываем потерю соединения.
  window.addEventListener('pagehide', () => {
    pageHidden = true;
    if (kernel) kernel.shutdown().catch(() => { /* ядро могло быть остановлено раньше */ });
  });
  window.addEventListener('pageshow', (ev) => {
    pageHidden = false;
    if (ev.persisted && kernel) kernel.close();
  });
  // ENV-20: ?autorun=1 — auto-ячейки исполняются при открытии, ядро поднимается само. По умолчанию
  // чтение к ядру не обращается — только при первом ▶.
  if (PARAMS.get('autorun') === '1' && !kernelOff()) requestRun(autoIndices(), true);
}

main();
