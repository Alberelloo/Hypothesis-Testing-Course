// Состояние {lesson, slide, fragment, reveal, kernel, queue, edits} и синхронизация двух окон
// без сервера (specs/ENV-01.md §F + ENV-02 §B/C). Ведущий — единственный, кто меняет состояние.
// Канал: BroadcastChannel('lectorium.v1'), резерв — событие storage ключа
// localStorage['lectorium.state.v1'].
//
// ENV-51: ключи ядра описаны здесь —
//   kernel: {id, session, lesson} — идентификатор ядра Jupyter и сессия ведущего (исполнителя);
//           аудитория подключается к тому же kernel.id и фильтрует iopub по session.
//   queue:  [{i, status, n}] — очередь исполнения: i — индекс ячейки, status ∈
//           idle|running|done|error|blocked, n — execution_count.
//   edits:  {"<i>": "<source>"} — правки параметров видимых ячеек ведущего; живут в памяти
//           (и в канале), в `.ipynb` не пишутся.

const CHANNEL_NAME = 'lectorium.v1';
const KEY = 'lectorium.state.v1';

export const state = { lesson: null, slide: 0, fragment: 0, reveal: {}, kernel: null, queue: [], edits: {} };

let channel = null;
try { channel = new BroadcastChannel(CHANNEL_NAME); } catch (e) { channel = null; }

const listeners = [];

export function subscribe(fn) {
  listeners.push(fn);
  return () => { const i = listeners.indexOf(fn); if (i >= 0) listeners.splice(i, 1); };
}

function notify() {
  for (const fn of listeners) fn(state);
}

function persist() {
  try { localStorage.setItem(KEY, JSON.stringify(state)); } catch (e) { /* приватный режим */ }
}

export function setState(next) {
  Object.assign(state, next);
  persist();
  if (channel) { try { channel.postMessage(state); } catch (e) {} }
  notify();
}

export function sayHello() {
  if (channel) { try { channel.postMessage({ hello: true }); } catch (e) {} }
}

export function restore() {
  try {
    const raw = localStorage.getItem(KEY);
    if (raw) Object.assign(state, JSON.parse(raw));
  } catch (e) { /* ignore */ }
}

if (channel) {
  channel.onmessage = (ev) => {
    const msg = ev.data || {};
    if (msg.hello) {
      // Кто-то открылся — отвечаем текущим состоянием.
      try { channel.postMessage(state); } catch (e) {}
      return;
    }
    if (typeof msg.lesson === 'string') {
      Object.assign(state, msg);
      notify();
    }
  };
}

window.addEventListener('storage', (ev) => {
  if (ev.key === KEY && ev.newValue) {
    try {
      Object.assign(state, JSON.parse(ev.newValue));
      notify();
    } catch (e) { /* ignore */ }
  }
});
