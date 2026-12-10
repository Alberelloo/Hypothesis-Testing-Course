// Окно аудитории (specs/ENV-01.md §F + ENV-02 §B/C + ENV-14): полноэкранный слайд, без меню; fragment по шагу;
// состояние — из канала. Единый исполнитель — ведущий; аудитория подключается к тому же kernel.id и
// рендерит только iopub-сообщения с parent_header.session == state.kernel.session.
// ENV-14: режим проверки ?autorun=1 — если ведущего нет, аудитория сама поднимает ядро и исполняет
// auto-ячейки текущего слайда (с догоном от начала занятия); ?kernel=off — к ядру не подключается.

import { renderSlideCells, outputsFromIopub, patchCellOutputs } from './render.js';
import { initTheme, subscribe as subscribeTheme } from './theme.js';
import { state, subscribe, sayHello, restore } from './store.js';
import { Kernel, RunQueue, executeWithLimit, pendingAutoCells } from './kernel.js';
import { WidgetRuntime } from './widgets.js';

const WIDGET_VIEW = 'application/vnd.jupyter.widget-view+json';
const PARAMS = new URLSearchParams(location.search);
const AUTORUN = PARAMS.get('autorun') === '1';     // ENV-14: режим проверки — исполнить слайд без ведущего
const KERNEL_OFF = PARAMS.get('kernel') === 'off'; // ENV-14: к ядру не подключаться
const OWN_LIMIT_MS = 300 * 1000;                   // лимит ячейки в режиме проверки — как «300 с» у ведущего
const PRESENTER_WAIT_MS = 700;                     // ожидание ответа ведущего на hello, прежде чем исполнять самой

const cache = {};

let server = null;
let kernel = null;      // Kernel — подключение к ядру ведущего
let widgets = null;
let kernelId = null;    // id ядра, к которому подключались
let connectingId = null; // ENV-14: подключение к этому id уже устанавливается
let kernelConnected = false; // ENV-14: канал ядра открыт; иначе показ статический
let liveOutputs = {}; // { "<i>": [выводы iopub ведущего] } — локальная память аудитории
let currentData = null; // данные показанного занятия — для точечного обновления выводов ячейки

let own = null;             // {kernel, widgets, outputs, queue} — исполнитель режима проверки ?autorun=1
let presenterSeen = false;  // в канале ответил ведущий (или другое окно с состоянием)

function slug() { return state.lesson || location.hash.slice(1) || 'l01'; }

async function dataFor(slug) {
  if (!cache[slug]) cache[slug] = (await (await fetch('data/' + slug + '.json')).json());
  return cache[slug];
}

async function serverFor() {
  if (server) return server;
  const res = await fetch('server.json');
  if (!res.ok) throw new Error('server.json не найден — запустите python env/serve.py');
  server = await res.json();
  return server;
}

function nowTime() {
  const d = new Date();
  return String(d.getHours()).padStart(2, '0') + ':' + String(d.getMinutes()).padStart(2, '0');
}

// Память исполнения: за ведущим — liveOutputs, в режиме проверки — своя (в канал не пишется).
function outputsOf(cell) { return own ? own.outputs[cell] : liveOutputs[cell]; }
function setOutputsOf(cell, list) {
  if (own) own.outputs[cell] = list;
  else liveOutputs[cell] = list;
}

function runningCell() {
  const q = own ? own.queue : (state.queue || {});
  for (const key of Object.keys(q)) {
    if (q[key].status === 'running') return parseInt(key, 10);
  }
  return null;
}

function isWidgetOutput(o) {
  return o && (o.output_type === 'display_data' || o.output_type === 'execute_result')
    && o.data && Object.prototype.hasOwnProperty.call(o.data, WIDGET_VIEW);
}

// Опции рендера — одни для полной перерисовки и для точечного обновления выводов ячейки.
function renderOpts() {
  const wt = own ? own.widgets : widgets;
  return {
    runStates: own ? own.queue : (state.queue || {}),
    liveOutputs: own ? own.outputs : liveOutputs,
    displayWidget: wt ? (id, el, ci) => wt.displayWidget(id, el, ci) : null,
    hasWidgetModel: wt ? (id) => wt.hasModel(id) : null,
    live: kernelConnected,
  };
}

// ENV-14: пересчёт interact — обновляются только выводы его ячейки, без перерисовки сцены (как у ведущего).
function patchOutputs(cell) {
  const box = document.getElementById('slide');
  if (!box || !currentData || !currentData.cells[cell]) return;
  patchCellOutputs(box, currentData.cells[cell], renderOpts());
}

// ENV-02b: аудитория рендерит те же виджеты и пересчёт interact по iopub ведущего.
const widgetHost = {
  currentCell: runningCell,
  onWidgetOutput: (cell, msg) => {
    const converted = outputsFromIopub([msg]);
    if (!converted.length) return;
    for (const o of converted) o.recalc = true; // снимается следующим clear_output пересчёта
    const outs = outputsOf(cell) || [];
    setOutputsOf(cell, outs.concat(converted));
    patchOutputs(cell);
  },
  onWidgetClear: (cell) => {
    // виджет и вывод первого вызова остаются, пересчитанный вывод заменяется новым
    const outs = outputsOf(cell) || [];
    setOutputsOf(cell, outs.filter((o) => isWidgetOutput(o) || !o.recalc));
    patchOutputs(cell);
  },
  // ENV-14: выводы виджетов принимаются только от исполнителя (ведущий или режим проверки) и от
  // собственных comm_msg окна (аудитория подвигала ползунок) — не от чужой сессии на том же ядре.
  acceptSession: (sid) => {
    if (!sid) return false;
    if (own) return own.kernel.session === sid;
    const k = state.kernel;
    return (!!kernel && kernel.session === sid) || (!!k && k.session === sid);
  },
};

// ENV-14: ядро ведущего пропало (остановлен serve.py, ядро умерло) — выводы этого ядра недействительны,
// ячейки возвращаются к сохранённым выводам.
function onKernelLost() {
  kernelConnected = false;
  kernel = null;
  widgets = null;
  liveOutputs = {};
  render();
}

let connectSeq = 0;

// ENV-14: подключение к ядру ведущего различает успех и отказ (connected) — иначе окно считало себя
// «живым» с несуществующим ядром и оставляло на месте виджетов пустоту.
async function connectKernel() {
  const k = state.kernel;
  if (KERNEL_OFF || !k || !k.id) return;
  if (kernel && kernelId === k.id && kernelConnected) return;
  if (connectingId === k.id) return;
  connectingId = k.id;
  const seq = ++connectSeq;
  let srv;
  try {
    srv = await serverFor();
  } catch (e) {
    connectingId = null;
    return; // нет serve.py — статический показ
  }
  const kNew = new Kernel(srv);
  const w = new WidgetRuntime(kNew, widgetHost);
  try { await w.init(); } catch (e) { /* виджеты останутся заглушками */ }
  kNew.onIopub = (msg) => {
    if (seq !== connectSeq) return;
    // ENV-14: вывод пересчёта interact (parent — comm_msg ведущего или этого окна) идёт виджету ячейки
    // и не добавляется в выводы ячейки вторично (раньше вывод interact-ячейки показывался дважды).
    // Вывод исполнения ячейки (parent — её execute_request; Output-виджет помечен её msg_id) идёт одним
    // путём — в выводы исполняемой ячейки.
    const wCell = w.widgetCellFor(msg);
    const ci0 = runningCell();
    if (wCell !== null && wCell !== ci0) { w.handleIopubOutput(msg); return; }
    // Рендерим только вывод исполнения ведущего (его сессия).
    if (msg.parent_header && k.session && msg.parent_header.session !== k.session) return;
    if (msg.msg_type === 'status' || msg.msg_type === 'execute_input') return;
    const ci = runningCell();
    if (ci === null) return;
    if (msg.msg_type === 'clear_output') { liveOutputs[ci] = []; render(); return; }
    if (msg.msg_type === 'stream' || msg.msg_type === 'display_data'
        || msg.msg_type === 'execute_result' || msg.msg_type === 'error') {
      if (!liveOutputs[ci]) liveOutputs[ci] = [];
      liveOutputs[ci].push(...outputsFromIopub([msg]));
      render();
    }
  };
  kNew.onClose = () => { if (kernel === kNew) onKernelLost(); };
  try {
    await kNew.connect(k.id);
  } catch (e) {
    // ENV-14: ядро ещё не поднялось или уже умерло — подключимся при следующем изменении state.
    if (connectingId === k.id) connectingId = null;
    return;
  }
  if (seq !== connectSeq || own) { kNew.close(); return; } // состояние ушло вперёд или окно стало исполнителем
  if (kernel && kernel !== kNew) { try { kernel.close(); } catch (e) { /* ignore */ } }
  kernel = kNew;
  widgets = w;
  kernelId = k.id;
  kernelConnected = true;
  liveOutputs = {};
  render();
}

// ---- режим проверки ?autorun=1 (ENV-14): аудитория без ведущего сама исполняет слайд ----
// Выводы и состояния ячеек — локальные (own), в канал не пишутся: окно не притворяется ведущим.

function stopOwn() {
  if (!own) return;
  const o = own;
  own = null;
  ownRun.cancel();
  kernelConnected = false;
  o.kernel.shutdown().catch(() => { /* ядро могло быть остановлено раньше */ });
  render();
}

async function execOwn(i, auto) {
  const o = own;
  const cell = o ? (await dataFor(slug())).cells[i] : null;
  if (!o || !cell || cell.type !== 'code' || cell.exec_blocked) return { error: false, stopQueue: false };
  o.outputs[i] = [];
  o.queue[i] = { i, status: 'running', n: null, at: null };
  render();
  let isError = false;
  try {
    const { res, timedOut } = await executeWithLimit(o.kernel, cell.source, OWN_LIMIT_MS);
    const outputs = outputsFromIopub(res.outputs);
    if (timedOut) {
      outputs.push({ output_type: 'error', ename: 'Timeout',
        evalue: 'Превышен лимит ' + Math.round(OWN_LIMIT_MS / 1000) + ' с — исполнение прервано', traceback: [] });
    }
    o.outputs[i] = outputs;
    isError = timedOut || res.outputs.some((m) => m.msg_type === 'error');
    const n = res.reply && res.reply.content ? res.reply.content.execution_count : null;
    o.queue[i] = { i, status: isError ? 'error' : 'done', n, at: nowTime() };
  } catch (e) {
    o.outputs[i] = [{ output_type: 'error', ename: 'Error',
      evalue: String((e && e.message) || e), traceback: [] }];
    isError = true;
    o.queue[i] = { i, status: 'error', n: null, at: nowTime() };
  }
  render();
  // Как у ведущего: ошибка автозапуска в видимой ячейке показанного слайда останавливает остаток очереди.
  return { error: isError, stopQueue: isError && !!auto && cell.slide === state.slide && !cell.solution };
}

const ownRun = new RunQueue(execOwn);

async function startOwn() {
  try {
    const data = await dataFor(slug());
    const srv = await serverFor();
    const k = new Kernel(srv);
    const w = new WidgetRuntime(k, widgetHost);
    try { await w.init(); } catch (e) { /* виджеты останутся заглушками */ }
    k.onIopub = (msg) => { if (own && own.kernel === k) w.handleIopubOutput(msg); };
    k.onClose = () => { if (own && own.kernel === k) stopOwn(); };
    await k.start(slug()); // cwd ядра — notebooks/<slug>/ внутри бандла (ENV-02 §A)
    if (presenterSeen) { k.shutdown().catch(() => { /* ignore */ }); return; } // ведущий появился — уступаем
    own = { kernel: k, widgets: w, outputs: {}, queue: {} };
    kernelConnected = true;
    render();
    // Догон: auto-ячейки от начала занятия до текущего слайда — виджеты зависят от прежних слайдов.
    const to = Math.max(0, Math.min(state.slide, data.slides.length - 1));
    ownRun.request(pendingAutoCells(data, (i) => own.outputs[i] !== undefined, 0, to), true);
  } catch (e) {
    // Ядра нет (serve.py не запущен) — аудитория остаётся статической; карточки интерактива
    // объясняют, как получить виджет. Ошибку пишем в консоль для проверки.
    console.warn('autorun: ядро недоступно —', (e && e.message) || e);
  }
}

let renderSeq = 0;

async function render() {
  const seq = ++renderSeq;
  const s = slug();
  const data = await dataFor(s);
  if (seq !== renderSeq) return; // устаревший рендер
  const slide = data.slides[state.slide] || data.slides[0] || null;
  const box = document.getElementById('slide');
  box.className = 'slide';
  currentData = data;
  // ENV-06 H: аудитория применяет state.reveal и сама ничего не переключает.
  // ENV-14: виджеты берутся у того подключения, которое сейчас исполняет (ведущий или режим проверки).
  renderSlideCells(box, data, slide, state.fragment, state.reveal || {}, null, renderOpts());
}

initTheme();
restore();
// ENV-14: занятие из адреса (#l10 — окно открывает ведущий, ссылка на индексе) важнее восстановленного
// состояния другого занятия; позиция начнётся с первого слайда, пока ведущий не ответит на hello.
if (location.hash && state.lesson !== location.hash.slice(1)) {
  Object.assign(state, { lesson: location.hash.slice(1), slide: 0, fragment: 0, reveal: {}, kernel: null, queue: [], edits: {} });
}
if (!state.lesson) state.lesson = slug();
subscribe(() => {
  presenterSeen = true;        // в канале ответил ведущий (или другое окно с состоянием)
  // ENV-14: аудитория следует за занятием ведущего, и адрес окна называет это занятие — перезагрузка окна
  // и режим ?autorun=1 открываются на нём, а не на занятии из старой ссылки.
  if (state.lesson && location.hash.slice(1) !== state.lesson) {
    try { history.replaceState(null, '', '#' + state.lesson); } catch (e) { /* адрес менять нельзя — показываем по state */ }
  }
  if (own) stopOwn();          // режим проверки уступает живому ведущему
  connectKernel();
  render();
});
sayHello();
// ENV-10: смена темы (в.т.ч. «как в системе») → перерисовка без перезагрузки.
subscribeTheme(() => { render(); });
render();
if (AUTORUN && !KERNEL_OFF) {
  // Ведущий не ответил за PRESENTER_WAIT_MS — исполняем слайд сами.
  setTimeout(() => { if (!presenterSeen) startOwn(); }, PRESENTER_WAIT_MS);
}
