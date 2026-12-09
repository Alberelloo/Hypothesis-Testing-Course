// Окно ведущего (specs/ENV-01.md §F + ENV-06 B/H): текущий слайд, следующий, заметки,
// таймер, N/M, иерархическое оглавление, «Аудитория». Раскрытия синхронизируются через state.reveal.

import { renderSlideCells, renderCellList, renderMarkdown, renderMarkdownInline, firstTitleCell, watchScheme } from './render.js';
import { loadNotes } from './notes.js';
import { state, setState, restore } from './store.js';

const DEFAULT_TIMER = 90 * 60; // 90:00 — настройка ведущего, к часам курса отношения не имеет.
const TOC_KEY = 'lectorium.toc.v1';

const cache = {};
const noteCache = {};

async function dataFor(slug) {
  if (!cache[slug]) cache[slug] = (await (await fetch('data/' + slug + '.json')).json());
  return cache[slug];
}

async function notesFor(slug) {
  if (!noteCache[slug]) noteCache[slug] = await loadNotes(slug);
  return noteCache[slug];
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
    const num = document.createElement('span');
    num.className = 'toc-num';
    num.textContent = (n + 1) + '. ';
    a.appendChild(num);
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
    renderSlideCells(stage, data, sl, state.fragment, state.reveal || {}, onReveal);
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
  restore();
  restoreToc();
  await loadLesson(slug());
  document.addEventListener('keydown', onKey);
  document.getElementById('btn-audience').addEventListener('click', openAudience);
  document.getElementById('btn-toc').addEventListener('click', toggleToc);
  document.getElementById('btn-timer').addEventListener('click', toggleTimer);
  document.getElementById('btn-reset').addEventListener('click', resetTimer);
  window.addEventListener('hashchange', () => {
    const s = slug();
    if (state.lesson !== s) { setState({ lesson: s, slide: 0, fragment: 0, reveal: {} }); }
    loadLesson(s);
  });
  watchScheme(() => { render(); });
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
}

boot();
