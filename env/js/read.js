// Режим чтения (specs/ENV-01.md §F + ENV-05 п.2 + ENV-06 B/F/H + ENV-07 + ENV-20 + ENV-26): ноутбук
// прокруткой, решения свёрнуты, без заметок и skip; иерархическое оглавление по заголовкам.
//
// ENV-26 (решение заказчика, 2026-12-11): чтение полностью статично. Код занятия нельзя ни изменить, ни
// запустить заново, поэтому здесь нет кнопок запуска, полосы ядра, индикации расчёта и подсказок о запуске.
// Страница не подключает клиент ядра и живых виджетов, не читает адрес ядра из бандла и не делает к нему
// запросов: с сервера берутся только манифест, данные занятия и файлы вывода. Интерактив — только
// предрасчитанные кадры (ENV-21): слайдер подставляет готовые кадры, это запросы к статике бандла. У кого
// кадров нет — сохранённый вывод и спокойная пометка, что интерактив доступен в ноутбуке.
//
// ENV-08b (решение заказчика, 2026-12-11): практика читается тем же режимом, но блоки самостоятельной
// работы точки подсвечены, а целевое решение скрыто до явного раскрытия: показывает сохранённые данные
// бандла, до раскрытия в странице нет ни кода, ни графиков, ни объяснений решения.

import { renderCellList, renderMarkdownInline, normalizeTitle, practiceSolutionCell } from './render.js';
import { initTheme, subscribe } from './theme.js';

const TOC_KEY = 'lectorium.toc.v1';
const REVEAL_KEY = 'lectorium.reveal.v1';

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
    // ENV-08b: заголовки скрытого решения практики не попадают в оглавление — по ним нет ни подсказок,
    // ни мёртвых якорей.
    if (practice && practiceSolutionCell(cell)) continue;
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
let practice = null;
let h1Title = '';
let tocBuilt = false;

// ENV-08b: практика читается тем же режимом, что лекция, но блоки самостоятельной работы точки
// подсвечены, а целевое решение скрыто до явного раскрытия (решение заказчика, 2026-12-11). Практика
// узнаётся по манифесту: lesson.practice — план размеченной практики (metadata.practice ноутбука);
// точки — его фазы kind=checkpoint. У лекции practice нет, рендер получает прежний режим.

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

function practiceOpt(item) {
  const plan = (item && item.practice && item.practice.plan) || [];
  const checkpoints = plan.filter((p) => p && p.kind === 'checkpoint').map((p) => p.id);
  return checkpoints.length ? { checkpoints } : null;
}

// Опции рендера чтения. ENV-26: панель запуска не передаётся — рендер не ставит кнопок запуска, а пометки
// интерактива лишь говорят, что живой виджет доступен в ноутбуке (readStatic); слайдер кадров остаётся.
function renderOpts() {
  return {
    reveal: revealMap(),
    onToggle,
    idFor: (i) => 'cell-' + i,
    titleCell: titleCellIndex(data, h1Title),
    readStatic: true,
    practice, // ENV-08b: null у лекции
  };
}

// Полная перерисовка (первая, смена темы): позиция прокрутки сохраняется.
function renderAll() {
  const container = document.getElementById('app');
  if (!container || !data) return;
  const y = window.scrollY;
  container.textContent = '';
  container.className = 'read with-toc' + (practice ? ' practice' : '');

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

  if (!tocBuilt) {
    tocBuilt = true; // оглавление от темы не зависит — строится один раз
    buildToc(data);
  }
  applyToc(tocOpen());
  window.scrollTo(0, y);
}

async function main() {
  initTheme();
  const s = slug();
  const manifest = await (await fetch('manifest.json')).json();
  lesson = (manifest.lessons || []).find((l) => l.slug === s);
  practice = practiceOpt(lesson);
  data = await (await fetch('data/' + s + '.json')).json();
  h1Title = (lesson ? lesson.id + '. ' : '') + (lesson ? lesson.title : slug());

  renderAll();
  document.getElementById('btn-toc').addEventListener('click', toggleToc);
  window.addEventListener('scroll', onScroll, { passive: true });
  // ENV-10: смена темы (в т.ч. «как в системе») → перерисовка без перезагрузки.
  subscribe(() => { const y = window.scrollY; renderAll(); window.scrollTo(0, y); });
}

main();
