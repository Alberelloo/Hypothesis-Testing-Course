// Окно ведущего (specs/ENV-01.md §F): текущий слайд, следующий, заметки, таймер, N/M, оглавление, «Аудитория».

import { renderSlideCells, renderCell, renderMarkdown } from './render.js';
import { loadNotes } from './notes.js';
import { state, setState, restore } from './store.js';

const DEFAULT_TIMER = 90 * 60; // 90:00 — настройка ведущего, к часам курса отношения не имеет.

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

// ---- навигация ----

function goNext() {
  const sl = currentSlide();
  if (!sl) return;
  if (state.fragment < sl.fragments) {
    setState({ fragment: state.fragment + 1 });
  } else if (state.slide + 1 < slideCount()) {
    setState({ slide: state.slide + 1, fragment: 0 });
  }
}

function goPrev() {
  const sl = currentSlide();
  if (!sl) return;
  if (state.fragment > 0) {
    setState({ fragment: state.fragment - 1 });
  } else if (state.slide > 0) {
    const prev = data.slides[state.slide - 1];
    setState({ slide: state.slide - 1, fragment: prev ? prev.fragments : 0 });
  }
}

function goTo(slide, fragment) {
  setState({ lesson: slug(), slide, fragment: fragment || 0 });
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

function toggleToc() {
  tocOpen = !tocOpen;
  const el = document.getElementById('toc');
  if (el) el.classList.toggle('hidden', !tocOpen);
}

function toggleNotes() {
  notesVisible = !notesVisible;
  const el = document.getElementById('notes');
  if (el) el.classList.toggle('hidden', !notesVisible);
}

// ---- рендер ----

function renderToc() {
  const el = document.getElementById('toc');
  if (!el || !data) return;
  el.textContent = '';
  data.slides.forEach((s, n) => {
    const a = document.createElement('a');
    a.href = '#';
    a.textContent = (n + 1) + '. ' + (s.title || '');
    if (n === state.slide) a.className = 'current';
    a.addEventListener('click', (ev) => { ev.preventDefault(); goTo(n, 0); toggleToc(); });
    el.appendChild(a);
  });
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
    renderSlideCells(stage, data, sl, state.fragment);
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
      for (const i of nx.cells) {
        const cell = data.cells[i];
        if (cell && cell.role !== 'fragment') renderCell(nextBox, cell);
      }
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
  await loadLesson(slug());
  document.addEventListener('keydown', onKey);
  document.getElementById('btn-audience').addEventListener('click', openAudience);
  document.getElementById('btn-toc').addEventListener('click', toggleToc);
  document.getElementById('btn-timer').addEventListener('click', toggleTimer);
  document.getElementById('btn-reset').addEventListener('click', resetTimer);
  window.addEventListener('hashchange', () => {
    const s = slug();
    if (state.lesson !== s) { setState({ lesson: s, slide: 0, fragment: 0 }); }
    loadLesson(s);
  });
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
