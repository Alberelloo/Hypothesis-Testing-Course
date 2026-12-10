// Окно ведущего (specs/ENV-01.md §F + ENV-06 B/H + ENV-02 C + ENV-14): текущий слайд, следующий, заметки,
// таймер, N/M, иерархическое оглавление, «Аудитория», запуск кода (▶/■/↺/⟳). Раскрытия синхронизируются
// через state.reveal; ядро одно на занятие (state.kernel), очередь исполнения — state.queue.
// ENV-14: ядро подключается при открытии занятия, auto-ячейки показанного слайда исполняются сами;
// сцена перерисовывается по state (навигация), ошибки ядра — честной плашкой.

import { renderSlideCells, renderCellList, renderMarkdown, renderMarkdownInline, firstTitleCell, outputsFromIopub, patchCellOutputs } from './render.js';
import { initTheme, subscribe } from './theme.js';
import { loadNotes } from './notes.js';
import { state, setState, restore, subscribe as subscribeState } from './store.js';
import { Kernel, RunQueue, executeWithLimit, pendingAutoCells } from './kernel.js';
import { WidgetRuntime } from './widgets.js';

const DEFAULT_TIMER = 90 * 60; // 90:00 — настройка ведущего, к часам курса отношения не имеет.
const TOC_KEY = 'lectorium.toc.v1';
const CELL_LIMITS = [60, 300, 900, 0]; // 0 = ∞ (ENV-02 E: лимит на ячейку)
const PARAMS = new URLSearchParams(location.search);

const cache = {};
const noteCache = {};

let server = null;       // {ip, port, token} из server.json
let kernel = null;       // Kernel
let widgets = null;      // WidgetRuntime (ENV-02b: живые ipywidgets)
let liveOutputs = {};    // { "<i>": [выводы iopub] } — память ведущего, не пишется в .ipynb
let cellLimitMs = 300 * 1000;
let kernelConnected = false; // ENV-14: канал ядра открыт; иначе окно работает статически
let kernelStarting = null;   // ENV-14: параллельные запросы ждут один и тот же запуск ядра

const WIDGET_VIEW = 'application/vnd.jupyter.widget-view+json';

async function dataFor(slug) {
  if (!cache[slug]) cache[slug] = (await (await fetch('data/' + slug + '.json')).json());
  return cache[slug];
}

async function notesFor(slug) {
  if (!noteCache[slug]) noteCache[slug] = await loadNotes(slug);
  return noteCache[slug];
}

async function serverFor() {
  if (server) return server;
  const res = await fetch('server.json');
  if (!res.ok) throw new Error('server.json не найден — запустите python env/serve.py');
  server = await res.json();
  return server;
}

let data = null;
let notes = {};
let audienceWin = null;
let tocOpen = false;
let notesVisible = true;
let timerSeconds = DEFAULT_TIMER;
let timerRunning = false;
let timerHandle = null;

// ENV-14: занятие в адресе (#l10 — ссылка «Ведущий» на индексе) важнее восстановленного состояния
// другого занятия; без # продолжается занятие прошлого показа.
function slug() { return location.hash.slice(1) || state.lesson || 'l01'; }
function slideCount() { return data ? data.slides.length : 0; }
function currentSlide() { return data ? data.slides[state.slide] : null; }
function nextSlide() { return data ? data.slides[state.slide + 1] : null; }

function headingOf(source) {
  const first = (source || '').split('\n', 1)[0] || '';
  const m = /^\s{0,3}(#{1,6})\s+(.+?)\s*$/.exec(first);
  if (!m) return null;
  return { text: m[2].replace(/#+\s*$/, '').trim(), level: m[1].length };
}

// ---- ядро и очередь исполнения ----

function nowTime() {
  const d = new Date();
  return String(d.getHours()).padStart(2, '0') + ':' + String(d.getMinutes()).padStart(2, '0');
}

function setQueue(i, patch) {
  const q = Object.assign({}, state.queue || {});
  q[i] = Object.assign({ i, status: 'idle', n: null, at: null }, q[i] || {}, patch);
  setState({ queue: q });
}

function cellCode(cell) {
  return (state.edits && state.edits[cell.i] !== undefined) ? state.edits[cell.i] : cell.source;
}

function runningCell() {
  const q = state.queue || {};
  for (const key of Object.keys(q)) {
    if (q[key].status === 'running') return parseInt(key, 10);
  }
  return null;
}

function isWidgetOutput(o) {
  return o && (o.output_type === 'display_data' || o.output_type === 'execute_result')
    && o.data && Object.prototype.hasOwnProperty.call(o.data, WIDGET_VIEW);
}

// Опции рендера сцены — одни для полной перерисовки и для точечного обновления выводов ячейки.
function slideRenderOpts() {
  return {
    runControls: true,
    editable: true,
    edits: state.edits || {},
    onEdit,
    runStates: state.queue || {},
    liveOutputs,
    onRun: runCell,
    onRestart: restartKernel,
    displayWidget: widgets ? (id, el, ci) => widgets.displayWidget(id, el, ci) : null,
    hasWidgetModel: widgets ? (id) => widgets.hasModel(id) : null,
    live: kernelConnected,
  };
}

// ENV-14: пересчёт interact — обновляются только выводы его ячейки. Полная перерисовка сцены снимала
// живой виджет вместе с фокусом на ползунке, и следующая стрелка листала слайд вместо параметра.
function patchOutputs(cell) {
  const cellData = data ? data.cells[cell] : null;
  const stage = document.getElementById('stage');
  if (!cellData || !stage) return;
  patchCellOutputs(stage, cellData, slideRenderOpts());
}

// ENV-02b: хосты виджетов — текущая ячейка, пересчёт interact (ENV-17), синхронизация окон.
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

// ENV-14: ?kernel=off — окно ведущего работает статически и к ядру не обращается (проверки, съёмка слайдов).
function kernelOff() { return PARAMS.get('kernel') === 'off'; }

function setKernelStatus(html) {
  const el = document.getElementById('kernel-status');
  if (el) el.innerHTML = html;
}

// ENV-14: плашка о ядре — спокойный текст вместо аварийного вида; без ядра среда остаётся рабочей.
function showKernelNotice(text) {
  const el = document.getElementById('kernel-notice');
  if (!el) return;
  el.textContent = text;
  el.classList.remove('hidden');
}

function hideKernelNotice() {
  const el = document.getElementById('kernel-notice');
  if (el) el.classList.add('hidden');
}

function noKernelNotice(e) {
  if (kernelOff()) {
    setKernelStatus('ядро выключено (?kernel=off)');
    showKernelNotice('Ядро отключено параметром ?kernel=off. Слайды показываются по сохранённым выводам.');
    return;
  }
  const why = e && e.message && !/server\.json/.test(e.message) ? e.message + '. ' : '';
  showKernelNotice('Ядро не запущено — python env/serve.py. ' + why
    + 'Слайды показываются по сохранённым выводам; ▶ попробует подключиться ещё раз.');
}

// Одно ядро на занятие. ENV-14: подключение — при открытии занятия и повторно при ▶/⟳, если ядра не было;
// параллельные вызовы ждут одного и того же запуска.
function ensureKernel(s) {
  if (kernel && kernelConnected && state.kernel && state.kernel.lesson === s && state.kernel.id) return Promise.resolve();
  if (kernelStarting) return kernelStarting;
  kernelStarting = startKernel(s).finally(() => { kernelStarting = null; });
  return kernelStarting;
}

async function startKernel(s) {
  if (kernelOff()) throw new Error('Ядро отключено параметром ?kernel=off');
  const srv = await serverFor();
  if (kernel) { try { kernel.close(); } catch (e) { /* уже закрыт */ } }
  setKernelStatus('◌ подключение…');
  const k = new Kernel(srv);
  kernel = k;
  widgets = null;
  kernelConnected = false;
  k.onStatus = (st) => { if (kernel === k && kernelConnected) setKernelStatus(st === 'busy' ? '● занято' : '○ idle'); };
  k.onClose = () => { onKernelLost(k); };
  const w = new WidgetRuntime(k, widgetHost);
  try { await w.init(); } catch (e) { /* AMD-стек не загрузился — виджеты останутся заглушками ENV-13 */ }
  widgets = w;
  k.onIopub = (msg) => { if (widgets && widgets.kernel === k) widgets.handleIopubOutput(msg); };
  let info;
  try {
    info = await k.start(s);
  } catch (e) {
    if (kernel === k) { kernel = null; widgets = null; }
    throw e;
  }
  kernelConnected = true;
  liveOutputs = {};      // выводы прежнего ядра недействительны
  runQueue.cancel();
  autoSeen.clear();
  catchUp = true;        // новое ядро ещё ничего не считало
  hideKernelNotice();
  setKernelStatus('○ idle');
  setState({ kernel: { id: info.id, session: info.session, lesson: s }, queue: {} });
}

// ENV-14: соединение с ядром потеряно (остановлен serve.py, ядро умерло) — честная плашка вместо
// молчаливого ожидания; ячейки возвращаются к сохранённым выводам, ▶ или ⟳ поднимает новое ядро.
function onKernelLost(k) {
  if (kernel !== k) return;
  kernelConnected = false;
  liveOutputs = {};
  runQueue.cancel();
  setKernelStatus('◌ без ядра');
  showKernelNotice('Соединение с ядром потеряно — запустите python env/serve.py и нажмите ▶ или ⟳.');
  if (state.kernel && state.kernel.id === k.kernelId) setState({ kernel: null, queue: {} });
  else render();
}

// ENV-14: ядро подключается при открытии занятия, чтобы «○ idle» появился без действий ведущего
// и auto-ячейки показанного слайда исполнились сами. Без ядра — спокойная плашка, статический показ.
async function bootKernel() {
  if (kernelOff()) { setKernelStatus('ядро выключено (?kernel=off)'); return; }
  try {
    await ensureKernel(slug());
    scheduleAutorun();
  } catch (e) {
    setKernelStatus('◌ без ядра');
    noKernelNotice(e);
  }
}

const runQueue = new RunQueue(execCell); // последовательная очередь: ▶/↺ и автозапуск (ENV-14)

// Единый исполнитель ячейки (ENV-02 §C, ENV-14). Возвращает {error, stopQueue}: ошибка автозапуска в
// видимой ячейке показанного слайда останавливает оставшийся автозапуск (как Run All в Jupyter); ошибка
// в скрытом решении или на перескоченных слайдах (догон) не мешает дойти до видимых ячеек слайда.
async function execCell(i, auto) {
  const cell = data ? data.cells[i] : null;
  if (!cell || cell.type !== 'code') return { error: false, stopQueue: false };
  if (cell.exec_blocked) return { error: false, stopQueue: false }; // ENV-02 E: %pip/!pip/%conda не исполняются
  if (!auto) catchUp = false; // ведущий запустил ячейку сам — автозапуск дальше не догоняет с начала
  liveOutputs[i] = [];
  setKernelStatus('● занято');
  setQueue(i, { status: 'running', n: null, at: null });
  let isError = false;
  try {
    await ensureKernel(slug());
    if (!kernel || !kernelConnected) throw new Error('Ядро не подключено');
    const { res, timedOut } = await executeWithLimit(kernel, cellCode(cell), cellLimitMs);
    const outputs = outputsFromIopub(res.outputs);
    if (timedOut) {
      outputs.push({ output_type: 'error', ename: 'Timeout',
        evalue: 'Превышен лимит ' + Math.round(cellLimitMs / 1000) + ' с — исполнение прервано', traceback: [] });
    }
    liveOutputs[i] = outputs;
    isError = timedOut || res.outputs.some((m) => m.msg_type === 'error');
    const n = res.reply && res.reply.content ? res.reply.content.execution_count : null;
    setQueue(i, { status: isError ? 'error' : 'done', n, at: nowTime() });
  } catch (e) {
    liveOutputs[i] = [{ output_type: 'error', ename: 'Error',
      evalue: String((e && e.message) || e), traceback: [] }];
    isError = true;
    setQueue(i, { status: 'error', n: null, at: nowTime() });
    if (!kernelConnected) { setKernelStatus('◌ без ядра'); noKernelNotice(e); }
  } finally {
    if (kernelConnected) setKernelStatus('○ idle');
    render();
  }
  return { error: isError, stopQueue: isError && !!auto && cell.slide === state.slide && !cell.solution };
}

function runCell(i) {
  const cell = data ? data.cells[i] : null;
  if (!cell || cell.type !== 'code') return;
  if (cell.exec_blocked) return;
  runQueue.request([i], false); // ручной запуск важнее автозапуска: тот ещё не начат — отменяется
}

function runIndices(indices) {
  runQueue.request(indices, false);
}

function runSlide() {
  const sl = currentSlide();
  if (!sl) return;
  const idx = [];
  for (const i of sl.cells) {
    const c = data.cells[i];
    if (c && c.type === 'code' && c.run !== 'manual') idx.push(i);
  }
  runIndices(idx);
}

function runAll() {
  const idx = [];
  for (let i = 0; i < data.cells.length; i += 1) {
    const c = data.cells[i];
    if (c && c.type === 'code' && (c.role === 'content' || c.role === 'fragment') && c.run !== 'manual') idx.push(i);
  }
  runIndices(idx);
}

function interruptKernel() {
  // ENV-14: ■ снимает ещё не начатый автозапуск; ручная последовательность (↺) продолжается, как раньше.
  runQueue.cancelAuto();
  if (kernel) kernel.interrupt();
}

async function restartKernel() {
  // ENV-14: ⟳ без ядра (не было или потеряно) — пробует поднять ядро заново.
  if (!kernel || !kernelConnected) { await bootKernel(); return; }
  runQueue.cancel();
  try { await kernel.restart(); } catch (e) { /* ядро могло не быть создано */ }
  liveOutputs = {};
  catchUp = false;
  if (widgets) widgets.reset();
  setState({ queue: {} });
  setKernelStatus('○ idle');
  render();
}

// ---- автозапуск (ENV-14) ----
// При показе слайда исполняются его auto-ячейки без живого результата — по порядку ноутбука; аудитория
// получает выводы по iopub. Один раз на слайд: повторный вход не пересчитывает, «↺ слайд» пересчитывает.
// Если ядро ещё ничего не считало, при первом показе догоняем — auto-ячейки от начала занятия до
// текущего слайда: иначе после перезагрузки окна виджет, зависящий от прежних слайдов, упадёт с NameError.
const autoSeen = new Set(); // «<занятие>:<слайд>» — автозапуск на слайде уже запускался при этом ядре
let catchUp = true;

function scheduleAutorun() {
  if (!data || !kernelConnected) return;
  const key = slug() + ':' + state.slide;
  if (autoSeen.has(key)) return;
  autoSeen.add(key);
  const to = Math.max(0, Math.min(state.slide, data.slides.length - 1));
  const from = catchUp ? 0 : to;
  catchUp = false;
  const pending = pendingAutoCells(data, (i) => liveOutputs[i] !== undefined, from, to)
    .filter((i) => !runQueue.has(i));
  runQueue.request(pending, true);
}

function onEdit(i, value) {
  const edits = Object.assign({}, state.edits || {});
  edits[i] = value;
  setState({ edits });
}

// ---- навигация ----

function goNext() {
  const sl = currentSlide();
  if (!sl) return;
  if (state.fragment < sl.fragments) {
    setState({ fragment: state.fragment + 1 });
  } else if (state.slide + 1 < slideCount()) {
    setState({ slide: state.slide + 1, fragment: 0, reveal: {} });
  }
}

function goPrev() {
  const sl = currentSlide();
  if (!sl) return;
  if (state.fragment > 0) {
    setState({ fragment: state.fragment - 1 });
  } else if (state.slide > 0) {
    const prev = data.slides[state.slide - 1];
    setState({ slide: state.slide - 1, fragment: prev ? prev.fragments : 0, reveal: {} });
  }
}

function goTo(slide, fragment) {
  setState({ lesson: slug(), slide, fragment: fragment || 0, reveal: {} });
}

// ---- таймер ----

function fmt(s) {
  const m = Math.floor(s / 60);
  const sec = s % 60;
  return String(m).padStart(2, '0') + ':' + String(sec).padStart(2, '0');
}

function updateTimer() {
  const el = document.getElementById('timer');
  if (el) el.textContent = fmt(timerSeconds);
}

function startTimer() {
  if (timerRunning) return;
  timerRunning = true;
  timerHandle = setInterval(() => {
    if (timerSeconds > 0) timerSeconds -= 1;
    updateTimer();
  }, 1000);
}

function pauseTimer() {
  timerRunning = false;
  if (timerHandle) clearInterval(timerHandle);
  timerHandle = null;
}

function toggleTimer() { if (timerRunning) pauseTimer(); else startTimer(); }
function resetTimer() { timerSeconds = DEFAULT_TIMER; updateTimer(); }

// ---- аудитория / оглавление / заметки ----

function openAudience() {
  const url = 'audience.html#' + slug();
  if (audienceWin && !audienceWin.closed) {
    audienceWin.location.href = url;
    audienceWin.focus();
  } else {
    audienceWin = window.open(url, '_blank');
  }
  if (audienceWin) {
    audienceWin.addEventListener('load', () => {
      try { audienceWin.document.documentElement.requestFullscreen(); } catch (e) { /* опционально */ }
    });
  }
}

function applyToc(open) {
  tocOpen = open;
  document.body.classList.toggle('toc-hidden', !open);
  const btn = document.getElementById('btn-toc');
  if (btn) {
    btn.textContent = open ? '▾ Оглавление' : '▸ Оглавление';
    btn.setAttribute('aria-expanded', String(open));
  }
}

function toggleToc() {
  applyToc(!tocOpen);
  try { localStorage.setItem(TOC_KEY, tocOpen ? '1' : '0'); } catch (e) { /* ignore */ }
}

function restoreToc() {
  let open = true;
  try {
    const v = localStorage.getItem(TOC_KEY);
    open = v === null ? window.matchMedia('(min-width: 60rem)').matches : v !== '0';
  } catch (e) { open = true; }
  applyToc(open);
}

function toggleNotes() {
  notesVisible = !notesVisible;
  const el = document.getElementById('notes');
  if (el) el.classList.toggle('hidden', !notesVisible);
}

// ENV-06 H: ведущий переключает раскрытия → state.reveal.
function onReveal(key, val) {
  const reveal = Object.assign({}, state.reveal, { [key]: val });
  setState({ reveal });
}

// ---- рендер ----

function renderToc() {
  const el = document.getElementById('toc');
  if (!el || !data) return;
  el.textContent = '';
  let slideDepth = 0;
  data.slides.forEach((s, n) => {
    let depth;
    if (s.kind === 'subslide') {
      depth = Math.min(slideDepth + 1, 3);
    } else {
      const tc = firstTitleCell(data, s);
      if (tc >= 0) {
        const h = headingOf(data.cells[tc].source);
        depth = h ? Math.min(h.level, 4) - 1 : slideDepth;
      } else {
        depth = slideDepth;
      }
      slideDepth = depth;
    }
    const a = document.createElement('a');
    a.href = '#';
    a.className = 'toc-l' + depth;
    // ENV-11: без префикса-номера слайда — заголовок уже несёт собственную нумерацию
    // («1.1. …»); слайд без заголовка называется «Слайд N» ещё на этапе сборки (env/build.py).
    renderMarkdownInline(a, s.title || '');
    if (n === state.slide) {
      a.classList.add('current');
      a.setAttribute('aria-current', 'step');
    }
    a.addEventListener('click', (ev) => { ev.preventDefault(); goTo(n, 0); });
    el.appendChild(a);
  });
  const cur = el.querySelector('a.current');
  if (cur) cur.scrollIntoView({ block: 'nearest' });
}

function renderNotes() {
  const el = document.getElementById('notes');
  if (!el) return;
  el.textContent = '';
  const sl = currentSlide();
  if (!sl) return;
  const title = document.createElement('h3');
  title.textContent = 'Заметки';
  el.appendChild(title);
  for (const i of sl.notes) {
    const text = notes[String(i)];
    if (text !== undefined && text !== null) {
      const box = document.createElement('div');
      renderMarkdown(box, text);
      el.appendChild(box);
    }
  }
}

// ENV-14: сцена ведущего следует за state — навигация, очередь, ядро. Раньше render() вызывался только
// из запуска/таймера/темы, и после стрелок или оглавления слайд в окне ведущего не менялся. Правки кода
// (edits) в ключ не входят: набор текста в <textarea> не должен перерисовывать сцену.
function viewKey() {
  const k = state.kernel;
  return JSON.stringify([state.slide, state.fragment, state.reveal, state.queue, k ? k.id : null, kernelConnected]);
}

let renderedKey = null;

function render() {
  renderedKey = viewKey();
  const stage = document.getElementById('stage');
  const nextBox = document.getElementById('next');
  const counter = document.getElementById('counter');

  const sl = currentSlide();
  if (sl && stage) {
    // ENV-14: сцена перерисовывается и во время правки кода — фокус и курсор возвращаются в ту же ячейку.
    const active = document.activeElement;
    const editing = active && active.classList && active.classList.contains('code-edit')
      ? active.getAttribute('data-cell') : null;
    const selStart = editing ? active.selectionStart : 0;
    const selEnd = editing ? active.selectionEnd : 0;
    // Фокус внутри живого виджета (ползунок): запоминаем сам узел в фокусе — вид переиспользуется, тот же узел
    // возвращается на сцену, и фокус возвращается ему: иначе после перерисовки стрелка листала слайд.
    const inWidget = !!(active && active.closest && active.closest('.jupyter-widgets'));
    const widgetFocus = inWidget ? active : null;
    stage.textContent = '';
    renderSlideCells(stage, data, sl, state.fragment, state.reveal || {}, onReveal, slideRenderOpts());
    if (editing !== null) {
      const ta = stage.querySelector('textarea.code-edit[data-cell="' + editing + '"]');
      if (ta) {
        ta.focus();
        try { ta.setSelectionRange(selStart, selEnd); } catch (e) { /* ignore */ }
      }
    } else if (widgetFocus && widgetFocus.isConnected && (document.activeElement === document.body)) {
      try { widgetFocus.focus({ preventScroll: true }); } catch (e) { /* ignore */ }
    }
  }
  const nx = nextSlide();
  if (nextBox) {
    nextBox.textContent = '';
    const h = document.createElement('h3');
    h.textContent = 'Следующий слайд';
    nextBox.appendChild(h);
    if (nx) {
      const t = document.createElement('div');
      t.className = 'slide-title';
      renderMarkdown(t, nx.title || '');
      nextBox.appendChild(t);
      const titleCell = firstTitleCell(data, nx);
      const indices = [];
      for (const i of nx.cells) {
        const cell = data.cells[i];
        if (cell && cell.role !== 'fragment') indices.push(i);
      }
      renderCellList(nextBox, data, indices, { titleCell });
    }
  }
  if (counter) counter.textContent = (state.slide + 1) + ' / ' + slideCount();
  renderNotes();
  renderToc();
  updateTimer();
}

async function loadLesson(s) {
  data = await dataFor(s);
  notes = await notesFor(s);
  render();
}

async function boot() {
  initTheme();
  restore();
  // ENV-14: занятие из адреса открывает выбранное занятие с первого слайда, а не последнее показанное;
  // ядро и очередь прошлой сессии не переживают перезагрузку — не показывать «исполнено сейчас»
  // без выводов и не ссылаться на умершее ядро; правки (edits) сохраняются.
  if (location.hash && state.lesson !== location.hash.slice(1)) {
    Object.assign(state, { lesson: location.hash.slice(1), slide: 0, fragment: 0, reveal: {} });
  }
  if (!state.lesson) state.lesson = slug(); // в канале состояние всегда называет занятие
  if (state.kernel || (state.queue && Object.keys(state.queue).length)) {
    Object.assign(state, { kernel: null, queue: {} });
  }
  restoreToc();
  await loadLesson(slug());
  if (data && !currentSlide()) {
    // восстановленный номер слайда не входит в открытое по адресу занятие — начинаем с первого
    setState({ slide: 0, fragment: 0, reveal: {} });
  }
  document.addEventListener('keydown', onKey);
  document.getElementById('btn-audience').addEventListener('click', openAudience);
  document.getElementById('btn-toc').addEventListener('click', toggleToc);
  document.getElementById('btn-timer').addEventListener('click', toggleTimer);
  document.getElementById('btn-reset').addEventListener('click', resetTimer);
  const runSlideBtn = document.getElementById('btn-run-slide');
  const runAllBtn = document.getElementById('btn-run-all');
  const interruptBtn = document.getElementById('btn-interrupt');
  const restartBtn = document.getElementById('btn-restart');
  const limitSel = document.getElementById('sel-limit');
  if (runSlideBtn) runSlideBtn.addEventListener('click', runSlide);
  if (runAllBtn) runAllBtn.addEventListener('click', runAll);
  if (interruptBtn) interruptBtn.addEventListener('click', interruptKernel);
  if (restartBtn) restartBtn.addEventListener('click', restartKernel);
  if (limitSel) {
    limitSel.addEventListener('change', () => {
      cellLimitMs = parseInt(limitSel.value, 10) * 1000;
    });
  }
  window.addEventListener('hashchange', () => {
    const s = slug();
    if (state.lesson !== s) {
      // Ядро — одно на занятие: прежнее закрываем, новое поднимется при открытии занятия.
      runQueue.cancel();
      if (kernel) { try { kernel.close(); } catch (e) { /* ignore */ } }
      kernel = null;
      widgets = null;
      kernelConnected = false;
      liveOutputs = {};
      autoSeen.clear();
      hideKernelNotice();
      setState({ lesson: s, slide: 0, fragment: 0, reveal: {}, queue: {}, edits: {}, kernel: null });
    }
    loadLesson(s).then(() => { render(); bootKernel(); }).catch(() => { /* данные занятия не загрузились */ });
  });
  // ENV-14: сцена следует за state (слайд, шаг, раскрытия, очередь, ядро) + автозапуск показанного слайда.
  subscribeState(() => {
    const key = viewKey();
    if (key !== renderedKey) render();
    scheduleAutorun();
  });
  // ENV-10: смена темы (в.т.ч. «как в системе») → перерисовка без перезагрузки.
  subscribe(() => { render(); });
  bootKernel();
}

function onKey(ev) {
  // ENV-14: команды ведущего не срабатывают там, где клавиша уже занята: правка кода (<textarea>), кнопки,
  // ссылки и живые виджеты (←/→ на ползунке меняют параметр, а не слайд; Space на «▶ запустить» не листает).
  const t = ev.target;
  const inControl = !!t && !!t.closest
    && t.closest('textarea, input, select, button, a, summary, [contenteditable], [role="slider"], .jupyter-widgets');
  if (ev.defaultPrevented || inControl || (t && t.isContentEditable)) return;
  const k = ev.key;
  if (k === 'ArrowRight' || k === ' ' || k === 'PageDown') { ev.preventDefault(); goNext(); }
  else if (k === 'ArrowLeft' || k === 'PageUp') { ev.preventDefault(); goPrev(); }
  else if (k === 'Home') { ev.preventDefault(); goTo(0, 0); }
  else if (k === 'End') { ev.preventDefault(); goTo(slideCount() - 1, 0); }
  else if (k === 'f' || k === 'F') { ev.preventDefault(); openAudience(); }
  else if (k === 'o' || k === 'O') { ev.preventDefault(); toggleToc(); }
  else if (k === 'Escape') { if (tocOpen) toggleToc(); }
  else if (k === 't' || k === 'T') {
    if (ev.shiftKey) resetTimer(); else toggleTimer();
  }
  else if (k === 'n' || k === 'N') { ev.preventDefault(); toggleNotes(); }
  else if (k === 'r' || k === 'R') { ev.preventDefault(); runSlide(); }
}

boot();
