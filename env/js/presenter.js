// Окно ведущего (specs/ENV-01.md §F + ENV-06 B/H + ENV-02 C): текущий слайд, следующий, заметки,
// таймер, N/M, иерархическое оглавление, «Аудитория», запуск кода (▶/■/↺/⟳). Раскрытия синхронизируются
// через state.reveal; ядро одно на занятие (state.kernel), очередь исполнения — state.queue.

import { renderSlideCells, renderCellList, renderMarkdown, renderMarkdownInline, firstTitleCell, outputsFromIopub } from './render.js';
import { initTheme, subscribe } from './theme.js';
import { loadNotes } from './notes.js';
import { state, setState, restore } from './store.js';
import { Kernel } from './kernel.js';
import { WidgetRuntime } from './widgets.js';

const DEFAULT_TIMER = 90 * 60; // 90:00 — настройка ведущего, к часам курса отношения не имеет.
const TOC_KEY = 'lectorium.toc.v1';
const CELL_LIMITS = [60, 300, 900, 0]; // 0 = ∞ (ENV-02 E: лимит на ячейку)

const cache = {};
const noteCache = {};

let server = null;       // {ip, port, token} из server.json
let kernel = null;       // Kernel
let widgets = null;      // WidgetRuntime (ENV-02b: живые ipywidgets)
let liveOutputs = {};    // { "<i>": [выводы iopub] } — память ведущего, не пишется в .ipynb
let runLock = false;     // очередь последовательная (state.queue)
let cellLimitMs = 300 * 1000;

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

function slug() { return state.lesson || location.hash.slice(1) || 'l01'; }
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

// ENV-02b: хосты виджетов — текущая ячейка, пересчёт interact (ENV-17), синхронизация окон.
const widgetHost = {
  currentCell: runningCell,
  onWidgetOutput: (cell, msg) => {
    const converted = outputsFromIopub([msg]);
    if (!converted.length) return;
    const outs = liveOutputs[cell] || [];
    liveOutputs[cell] = outs.concat(converted);
    render();
  },
  onWidgetClear: (cell) => {
    // Пересчёт interact: сохраняем виджет (слайдер), заменяем пересчитанный вывод.
    const outs = liveOutputs[cell] || [];
    liveOutputs[cell] = outs.filter(isWidgetOutput);
    render();
  },
};

async function ensureKernel(s) {
  if (kernel && state.kernel && state.kernel.lesson === s && state.kernel.id) return;
  const srv = await serverFor();
  kernel = new Kernel(srv);
  kernel.onStatus = () => {};
  widgets = new WidgetRuntime(kernel, widgetHost);
  try { await widgets.init(); } catch (e) { /* AMD-стек не загрузился — виджеты останутся заглушками ENV-13 */ }
  kernel.onIopub = (msg) => { if (widgets) widgets.handleIopubOutput(msg); };
  const info = await kernel.start(s);
  setState({ kernel: { id: info.id, session: info.session, lesson: s } });
}

function setKernelStatus(html) {
  const el = document.getElementById('kernel-status');
  if (el) el.innerHTML = html;
}

async function runCell(i) {
  const cell = data.cells[i];
  if (!cell || cell.type !== 'code') return;
  if (cell.exec_blocked) return; // ENV-02 E: %pip/!pip/%conda не исполняются
  if (runLock) return;
  await ensureKernel(slug());
  runLock = true;
  liveOutputs[i] = [];
  setKernelStatus('● занято');
  setQueue(i, { status: 'running', n: null, at: null });
  render();
  try {
    const code = cellCode(cell);
    let timedOut = false;
    const timer = cellLimitMs > 0 ? setTimeout(() => { timedOut = true; kernel.interrupt(); }, cellLimitMs) : null;
    let res;
    try {
      res = await kernel.execute(code);
    } finally {
      if (timer) clearTimeout(timer);
    }
    let outputs = outputsFromIopub(res.outputs);
    if (timedOut) {
      outputs.push({ output_type: 'error', ename: 'Timeout',
        evalue: 'Превышен лимит ' + Math.round(cellLimitMs / 1000) + ' с — исполнение прервано', traceback: [] });
    }
    liveOutputs[i] = outputs;
    const isError = timedOut || res.outputs.some((m) => m.msg_type === 'error');
    const n = res.reply && res.reply.content ? res.reply.content.execution_count : null;
    setQueue(i, { status: isError ? 'error' : 'done', n, at: nowTime() });
  } catch (e) {
    liveOutputs[i] = [{ output_type: 'error', ename: 'Error',
      evalue: String((e && e.message) || e), traceback: [] }];
    setQueue(i, { status: 'error', n: null, at: nowTime() });
  } finally {
    runLock = false;
    setKernelStatus('○ idle');
    render();
  }
}

async function runIndices(indices) {
  for (const i of indices) await runCell(i);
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
  if (kernel) kernel.interrupt();
}

async function restartKernel() {
  if (!kernel) return;
  try { await kernel.restart(); } catch (e) { /* ядро могло не быть создано */ }
  liveOutputs = {};
  setState({ queue: {} });
  setKernelStatus('○ idle');
  render();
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

function render() {
  const stage = document.getElementById('stage');
  const nextBox = document.getElementById('next');
  const counter = document.getElementById('counter');

  const sl = currentSlide();
  if (sl && stage) {
    stage.textContent = '';
    renderSlideCells(stage, data, sl, state.fragment, state.reveal || {}, onReveal, {
      runControls: true,
      editable: true,
      edits: state.edits || {},
      onEdit,
      runStates: state.queue || {},
      liveOutputs,
      onRun: runCell,
      onRestart: restartKernel,
      displayWidget: widgets ? (id, el, ci) => widgets.displayWidget(id, el, ci) : null,
      live: !!(kernel && state.kernel && state.kernel.id),
    });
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
  restoreToc();
  await loadLesson(slug());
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
      liveOutputs = {};
      if (kernel) { try { kernel.close(); } catch (e) {} kernel = null; }
      setState({ lesson: s, slide: 0, fragment: 0, reveal: {}, queue: {}, edits: {} });
    }
    loadLesson(s);
  });
  // ENV-10: смена темы (в т.ч. «как в системе») → перерисовка без перезагрузки.
  subscribe(() => { render(); });
}

function onKey(ev) {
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
