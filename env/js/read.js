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

// ENV-40: заголовок ищется по всей ячейке, а не только в её первой строке: ячейка может начинаться
// с пустой строки или абзаца, и такой заголовок раньше терялся из оглавления (л01, «Бутстреп в A/B-тесте»).
// Не считаются заголовками строки внутри блока кода (``` … ``` или ~~~ … ~~~) и внутри блочной формулы
// ($$ … $$): там `#` — не структура занятия. Первый ATX-заголовок → { text, level, line }, иначе null;
// line — номер строки заголовка (0 — ячейка открыта заголовком).
const ATX_LINE = /^ {0,3}(#{1,6})\s+(.+?)\s*$/;
const FENCE_LINE = /^ {0,3}(`{3,}|~{3,})/;
const MATH_LINE = /^ {0,3}\$\$/;

function headingOf(source) {
  const lines = String(source || '').split('\n');
  let fence = null; // маркер открытого блока кода: '`' или '~'
  for (let k = 0; k < lines.length; k += 1) {
    const line = lines[k];
    const f = FENCE_LINE.exec(line);
    if (f) {
      if (fence === null) fence = f[1][0];
      else if (fence === f[1][0]) fence = null;
      continue;
    }
    if (fence !== null) continue;
    if (MATH_LINE.test(line)) {
      // `$$…$$` в одной строке — целый блок; иначе блок закрыт первой следующей строкой с `$$`.
      // Незакрытый `$$` блоком формулы не является (маркдаун показывает его текстом) — не пропускать.
      if ((line.match(/\$\$/g) || []).length % 2 === 1) {
        for (let j = k + 1; j < lines.length; j += 1) {
          if (lines[j].indexOf('$$') >= 0) { k = j; break; }
        }
      }
      continue;
    }
    const m = ATX_LINE.exec(line);
    if (m) return { text: m[2].replace(/#+\s*$/, '').trim(), level: m[1].length, line: k };
  }
  return null;
}

// Заголовок, открывающий ячейку (строка 0). Так ищется только титульная ячейка (ENV-07): рендер убирает
// из тела занятия ведущую строку-заголовок, поэтому титульной может быть лишь ячейка, начатая с заголовка.
function leadingHeadingOf(source) {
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

// ENV-40: оглавление показывает три уровня (0..2); более глубокие пункты стоят на уровне 2 с пометкой.
const TOC_MAX_DEPTH = 2;

// ENV-40: id заголовка занятия (h1 страницы). Титульная ячейка — только заголовок, ENV-07 убирает её из тела, и
// `#cell-N` для неё не существует; пункт оглавления занятия ведёт сюда, а не в никуда.
const PAGE_TITLE_ID = 'lesson-title';

// ENV-40: заголовок не в первой строке ячейки получает собственный id (`head-<индекс ячейки>`), и ссылка
// оглавления ведёт на него: `#cell-N` попадал на абзац выше (найденные сканом заголовки стоят
// не в первой строке ячейки). Элемент — заголовок обёртки с тем же текстом, что пункт оглавления (текст пункта рендерится тем же
// renderMarkdownInline), а если заголовок в ячейке один — он. Не нашли — ссылка остаётся на `cell-N`.
// Вызывается после каждого рендера: id живут в DOM, а оглавление строится один раз.
function anchorHeadings() {
  for (let i = 0; i < data.cells.length; i += 1) {
    const cell = data.cells[i];
    if (cell.role === 'notes' || cell.role === 'skip' || cell.type !== 'markdown') continue;
    if (practice && practiceSolutionCell(cell)) continue;
    const h = headingOf(cell.source);
    if (!h || h.line === 0) continue;
    const box = document.getElementById('cell-' + i);
    const el = box ? headingElement(box, h.text) : null;
    if (el) el.id = 'head-' + i;
  }
}

function headingElement(box, text) {
  const probe = document.createElement('div');
  renderMarkdownInline(probe, text);
  const norm = (s) => s.replace(/\s+/g, ' ').trim();
  const want = norm(probe.textContent);
  const heads = Array.from(box.querySelectorAll('h1, h2, h3, h4, h5, h6'));
  return heads.find((x) => norm(x.textContent) === want) || (heads.length === 1 ? heads[0] : null);
}

// ENV-40: цель ссылки оглавления: заголовок не в начале ячейки → сам заголовок (`head-N`); ячейка не показана
// в теле → заголовок страницы; иначе обёртка ячейки `cell-N`.
function tocTarget(i, line) {
  const head = line > 0 ? document.getElementById('head-' + i) : null;
  if (head) return head.id;
  return document.getElementById('cell-' + i) ? 'cell-' + i : PAGE_TITLE_ID;
}

// ENV-40: глубина пунктов — по фактической вложенности, а не по абсолютному уровню заголовка (прежде
// min(level, 4) - 1: без h1 всё оглавление уходило на уровень вправо, а h4 под h3 — ещё глубже, даже если
// по смыслу это соседние разделы). Корень (0) — заголовок без предка; заголовок глубже родителя идёт ровно
// на один уровень ниже родителя, даже когда уровень разметки пропущен (h2 → h4 — глубина 1, а не 2);
// возврат к уровню закрывает вложенность. Стек хранит уровни открытых предков.
function relativeDepths(levels) {
  const stack = [];
  const out = [];
  for (const level of levels) {
    while (stack.length && stack[stack.length - 1] >= level) stack.pop();
    out.push(stack.length);
    stack.push(level);
  }
  return out;
}

function buildToc(data) {
  const el = document.getElementById('toc');
  if (!el) return;
  el.textContent = '';
  _tocItems = [];
  const entries = [];
  for (let i = 0; i < data.cells.length; i += 1) {
    const cell = data.cells[i];
    if (cell.role === 'notes' || cell.role === 'skip') continue;
    if (cell.type !== 'markdown') continue;
    // L02-02d: metadata.toc=false — ячейка остаётся в теле/якорях, но не даёт пункт оглавления.
    if (cell.toc === false) continue;
    // ENV-08b: заголовки скрытого решения практики не попадают в оглавление — по ним нет ни подсказок,
    // ни мёртвых якорей.
    if (practice && practiceSolutionCell(cell)) continue;
    const h = headingOf(cell.source);
    if (h) entries.push({ i, level: h.level, text: h.text, line: h.line });
  }
  const depths = relativeDepths(entries.map((e) => e.level));
  for (let k = 0; k < entries.length; k += 1) {
    const entry = entries[k];
    const depth = depths[k];
    const i = entry.i;
    const a = document.createElement('a');
    a.href = '#' + tocTarget(i, entry.line);
    a.className = 'toc-l' + Math.min(depth, TOC_MAX_DEPTH);
    if (depth > TOC_MAX_DEPTH) {
      // Глубже третьего уровня: класс и всплывающая подпись отличают такой пункт от обычного уровня 2.
      a.classList.add('toc-deep');
      a.dataset.tocDepth = String(depth);
      a.title = 'Заголовок уровня ' + (depth + 1) + ': в оглавлении показан на третьем уровне';
    }
    renderMarkdownInline(a, entry.text);
    a.addEventListener('click', (ev) => {
      ev.preventDefault();
      const target = document.getElementById(a.getAttribute('href').slice(1));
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

// ENV-51: полоса текущего раздела — декоративная (aria-hidden): текст пункта и номер «k / n» из того же
// scroll-spy, что подсвечивает оглавление. Создаётся в renderAll до ячеек (sticky сверху колонки).
function progressBar() {
  const box = document.createElement('div');
  box.className = 'read-progress';
  box.setAttribute('aria-hidden', 'true');
  const k = document.createElement('span');
  k.className = 'read-progress-k';
  const t = document.createElement('span');
  t.className = 'read-progress-t';
  box.appendChild(k);
  box.appendChild(t);
  return box;
}

function updateProgress(current) {
  const box = document.querySelector('.read-progress');
  if (!box || !current) return;
  const k = box.querySelector('.read-progress-k');
  const t = box.querySelector('.read-progress-t');
  const idx = _tocItems.indexOf(current);
  if (k) k.textContent = (idx + 1) + ' / ' + _tocItems.length + ' · ';
  if (t) t.textContent = current.textContent.replace(/\s+/g, ' ').trim();
}

function updateActive() {
  if (!_tocItems.length) return;
  let current = null;
  for (const a of _tocItems) {
    const id = a.getAttribute('href').slice(1);
    const target = document.getElementById(id);
    if (target && target.getBoundingClientRect().top <= 96) current = a;
  }
  // ENV-51: до первого раздела (и при загрузке наверху) текущий — первый пункт (заголовок занятия),
  // иначе полоса пуста, пока страницу не прокрутят.
  if (!current) current = _tocItems[0];
  // ENV-40: пункт-заголовок занятия (h1 страницы) — не раздел: при загрузке он получает aria-current и
  // текст полосы, но класс current не ставится (точный набор классов оглавления на загрузке проверяет
  // test_ENV40; разделы получают current при прокрутке, как и раньше).
  const titleItem = current.getAttribute('href') === '#' + PAGE_TITLE_ID;
  for (const a of _tocItems) {
    const on = a === current;
    if (titleItem) a.classList.remove('current');
    else a.classList.toggle('current', on);
    if (on) a.setAttribute('aria-current', 'true');
    else a.removeAttribute('aria-current');
  }
  if (!titleItem) current.scrollIntoView({ block: 'nearest' });
  updateProgress(current);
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
    const h = leadingHeadingOf(c.source);
    if (h && normalizeTitle(h.text) === norm) return i;
  }
  for (let i = 0; i < data.cells.length; i += 1) {
    const c = data.cells[i];
    if (c.role === 'notes' || c.role === 'skip') continue;
    if (c.type === 'markdown' && leadingHeadingOf(c.source)) return i;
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
// ENV-57b: код в чтении свёрнут по умолчанию целиком (foldCode; ENV-176) — нативный <details>, код остаётся
// в DOM для Ctrl+F, вывод всегда виден; заготовки практик не сворачиваются (render.js), состояние раскрытий —
// reveal (ENV-06 H).
function renderOpts() {
  return {
    reveal: revealMap(),
    onToggle,
    idFor: (i) => 'cell-' + i,
    titleCell: titleCellIndex(data, h1Title),
    readStatic: true,
    foldCode: true,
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
  container.appendChild(progressBar()); // ENV-51: полоса текущего раздела — до ячеек, sticky сверху колонки

  const h1 = document.createElement('h1');
  h1.textContent = h1Title;
  h1.id = PAGE_TITLE_ID; // ENV-40: сюда ведёт пункт оглавления «заголовок занятия»
  container.appendChild(h1);

  const indices = [];
  for (let i = 0; i < data.cells.length; i += 1) {
    const cell = data.cells[i];
    if (cell.role === 'notes' || cell.role === 'skip') continue;
    indices.push(i);
  }
  renderCellList(container, data, indices, renderOpts());
  anchorHeadings(); // ENV-40: до построения оглавления — его ссылки ведут на заголовки

  if (!tocBuilt) {
    tocBuilt = true; // оглавление от темы не зависит — строится один раз
    buildToc(data);
  }
  applyToc(tocOpen());
  window.scrollTo(0, y);
  updateActive(); // ENV-51: при загрузке и после перерисовки полоса и оглавление уже знают текущий раздел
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
