// Окно аудитории (specs/ENV-01.md §F + ENV-02 §B/C): полноэкранный слайд, без меню; fragment по шагу;
// состояние — из канала. Единый исполнитель — ведущий; аудитория подключается к тому же kernel.id и
// рендерит только iopub-сообщения с parent_header.session == state.kernel.session.

import { renderSlideCells, outputsFromIopub } from './render.js';
import { initTheme, subscribe as subscribeTheme } from './theme.js';
import { state, subscribe, sayHello, restore } from './store.js';
import { Kernel } from './kernel.js';
import { WidgetRuntime } from './widgets.js';

const WIDGET_VIEW = 'application/vnd.jupyter.widget-view+json';

const cache = {};

let server = null;
let kernel = null;
let widgets = null;
let kernelId = null;
let liveOutputs = {}; // { "<i>": [выводы iopub ведущего] } — локальная память аудитории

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

// ENV-02b: аудитория рендерит те же виджеты и пересчёт interact по iopub ведущего.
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
    const outs = liveOutputs[cell] || [];
    liveOutputs[cell] = outs.filter(isWidgetOutput);
    render();
  },
};

async function connectKernel() {
  const k = state.kernel;
  if (!k || !k.id) return;
  if (kernel && kernelId === k.id) return;
  const srv = await serverFor();
  kernel = new Kernel(srv);
  widgets = new WidgetRuntime(kernel, widgetHost);
  try { await widgets.init(); } catch (e) { /* виджеты останутся заглушками */ }
  kernel.onIopub = (msg) => {
    // Пересчёт interact: iopub-вывод с parent = comm_msg ведущего (ENV-17, ENV-47b).
    if (widgets) widgets.handleIopubOutput(msg);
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
  try {
    await kernel.connect(k.id);
    kernelId = k.id;
  } catch (e) { /* ядро ещё не поднялось — подключимся при следующем изменении state */ }
}

let renderSeq = 0;

async function render() {
  const seq = ++renderSeq;
  const s = state.lesson || location.hash.slice(1) || 'l01';
  const data = await dataFor(s);
  if (seq !== renderSeq) return; // устаревший рендер
  const slide = data.slides[state.slide] || data.slides[0] || null;
  const box = document.getElementById('slide');
  box.className = 'slide';
  // ENV-06 H: аудитория применяет state.reveal и сама ничего не переключает.
  renderSlideCells(box, data, slide, state.fragment, state.reveal || {}, null, {
    runStates: state.queue || {},
    liveOutputs,
    displayWidget: widgets ? (id, el, ci) => widgets.displayWidget(id, el, ci) : null,
    live: !!(kernel && state.kernel && state.kernel.id),
  });
}

initTheme();
restore();
subscribe(() => { connectKernel(); render(); });
sayHello();
// ENV-10: смена темы (в т.ч. «как в системе») → перерисовка без перезагрузки.
subscribeTheme(() => { render(); });
render();
