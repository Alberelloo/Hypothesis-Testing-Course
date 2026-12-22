// VIS-09b: вид «Слайды» в «Лектории» (решение заказчика 2026-12-18, specs/VIS-09.md / VIS-09b.md).
//
// Отдельный ES-модуль: подключается read.html и НЕ импортируется из read.js — импорты/fetch чтения заморожены
// (ENV-98/103/104). Слайды — статика без ядра: рендер слайда берёт только данные занятия и статические файлы
// бандла. Код на слайде не выводится (code-ячейки в колоду входят, но показываются только их статические
// выводы); интерактив и ядро — только в чтении. «Вести» не возвращаются.
//
// Вид «Слайды» — собственный слой поверх страницы: DOM чтения (#app) не разрушается, переключение — классами
// body.slides-view / .deck-layer.deck-open без перезагрузки. Текущий слайд — состояние модуля; scrollY чтения
// запоминается при уходе в «Слайды» и восстанавливается при возврате; возврат из чтения показывает сохранённый
// слайд (первый вход — scroll-spy; переход по URL/popstate — слайд из URL). Холст 16:9 и кегли — из токенов
// (CSS-переменные --slide-*), масштаб k = min(vw / w, vh / h), transform: scale(k), origin 0 0. Раскладка
// (layout), текстовая длина и фигурные ячейки вычислены на сборке (env/build.py); модуль только читает
// slide.layout и отдаёт его в data-layout — своей логики выбора раскладки здесь нет.
//
// Переходы: «слайд → чтение» к ячейке интерактива слайда (data.cells[i].interactive), иначе к первой ячейке
// слайда (#cell-N); «чтение → слайд» — scroll-spy по .cell[data-cell] (хук render.js) и поиск слайда в
// deck.slides[*].cells; если ячейки в колоде нет — ближайший слайд по порядку. URL слайдового вида:
// read.html?view=slides&slide=<n>#<slug>, история — history.pushState/replaceState.

import { renderMarkdown, renderMarkdownInline, renderOutputs, firstTitleCell } from './render.js';
import { subscribe } from './theme.js';

const WIDGET_MIME = 'application/vnd.jupyter.widget-view+json';
const CELL_ATTR = 'data-cell';

function slug() {
  return location.hash.slice(1) || 'l01';
}

// Размеры холста/порог окна — только из CSS-переменных --slide-* (design/tokens.json → app.css).
function cssPx(name) {
  const raw = getComputedStyle(document.documentElement).getPropertyValue(name);
  const value = parseFloat(raw);
  return Number.isFinite(value) ? value : 0;
}

function clampSlide(n) {
  const last = deck && deck.slides ? deck.slides.length - 1 : 0;
  const value = Number.isFinite(n) ? n : 0;
  return Math.max(0, Math.min(value, last));
}

function slidesUrl(n) {
  return location.pathname + '?view=slides&slide=' + n + '#' + slug();
}

function readingUrl() {
  return location.pathname + '#' + slug();
}

// Клавиша P не перехватывается в полях ввода и элементах управления (Т.5 п.4).
function isTypingTarget(target) {
  if (!target || typeof target.closest !== 'function') return false;
  return !!target.closest('textarea, input, select, button, a, summary, [contenteditable], [role="slider"]');
}

function own(object, key) {
  return !!object && Object.prototype.hasOwnProperty.call(object, key);
}

let data = null;
let lesson = null;
let deck = null;
let current = 0;
let opened = false;
let savedSlide = null; // слайд на момент ухода в чтение: возврат показывает его, а не новый scroll-spy (VIS-35)
let readingScroll = 0;
let layer = null;
let stage = null;
let canvas = null;
let narrow = null;
let controls = null;
let errorBox = null;
let fontsWait = false; // VIS-135: ожидание document.fonts.ready уже установлено (подписки не копятся)

function buildLayer() {
  if (layer) return;
  layer = document.createElement('div');
  layer.className = 'deck-layer';
  layer.id = 'deck-layer';
  layer.setAttribute('aria-hidden', 'true');
  stage = document.createElement('div');
  stage.className = 'deck-stage';
  narrow = document.createElement('div');
  narrow.className = 'deck-narrow';
  narrow.textContent = 'Нужен экран шире — минимум ' + cssPx('--slide-canvas-min-width') + ' px';
  layer.appendChild(stage);
  layer.appendChild(narrow);
  if (deck && deck.draft) {
    const draft = document.createElement('div');
    draft.className = 'deck-draft';
    draft.textContent = 'черновая разбивка — не для показа';
    layer.appendChild(draft);
  }
  controls = document.createElement('div');
  controls.className = 'deck-controls';
  const prev = document.createElement('button');
  prev.type = 'button';
  prev.className = 'deck-prev';
  prev.textContent = '←';
  prev.title = 'Предыдущий слайд';
  prev.addEventListener('click', () => showSlide(current - 1));
  const next = document.createElement('button');
  next.type = 'button';
  next.className = 'deck-next';
  next.textContent = '→';
  next.title = 'Следующий слайд';
  next.addEventListener('click', () => showSlide(current + 1));
  const toRead = document.createElement('button');
  toRead.type = 'button';
  toRead.className = 'deck-to-read';
  toRead.id = 'deck-to-read';
  toRead.textContent = 'К ячейке в чтении';
  toRead.addEventListener('click', goToReadingCell);
  controls.appendChild(prev);
  controls.appendChild(next);
  controls.appendChild(toRead);
  // VIS-22: .deck-controls живёт не в layer, а в строке навигации (.deck-footer, колонка 3) — renderSlide()
  // добавляет тот же узел в футер каждого слайда; на deck-too-narrow он скрыт вместе с холстом.
  docBody().appendChild(layer);
}

function docBody() {
  return document.body;
}

// Статические выводы code-ячейки: виджет-заглушка (widget-view) на слайд не попадает — интерактив только в чтении.
// VIS-09f Т.1: сырой stream и execute_result только с text/plain (число/repr) на слайд не попадают — в чтении остаются;
// display_data, error и execute_result с text/html/изображением/plotly показываются как прежде.
function staticOutputs(outputs) {
  return (outputs || []).filter((out) => {
    if (!out) return false;
    const data = out.data || {};
    if (out.data && own(data, WIDGET_MIME)) return false;
    if (out.output_type === 'stream') return false;
    if (out.output_type === 'execute_result') {
      const keys = Object.keys(data);
      if (own(data, 'text/plain') && keys.every((k) => k === 'text/plain')) return false;
    }
    return true;
  });
}

// Фигуры на слайде показываются как статические пары light/dark; пометка «дубль интерактива» (twin_of) —
// только чтению, поэтому копия записи без неё.
function slideFigures(figures) {
  if (!figures) return figures;
  const multi = Array.isArray(figures);
  const list = multi ? figures : [figures];
  const copies = list.map((fig) => {
    if (!fig || typeof fig !== 'object') return fig;
    const copy = Object.assign({}, fig);
    delete copy.twin_of;
    delete copy.twin_dir;
    return copy;
  });
  return multi ? copies : copies[0];
}

// Ведущая строка-заголовок титульной ячейки — в чтении её снимает renderCell (stripHeading); на слайде
// заголовок уже показан в .deck-title.
function stripLeadingHeading(source) {
  const lines = String(source || '').split('\n');
  if (/^ {0,3}#{1,6}\s+\S/.test(lines[0] || '')) lines.shift();
  return lines.join('\n');
}

// VIS-09e Т.1: нормализация текста для сравнения заголовка/bold-лида с титулом слайда — пробелы
// схлопываются, хвостовая пунктуация `.:;!?` снимается, регистр сохраняется.
function normSlideText(text) {
  return String(text).replace(/\s+/g, ' ').trim().replace(/[.:;!?]+$/, '').trim();
}

// VIS-09e Т.1: ведущий ATX-заголовок H1–H6 или bold-лид markdown-ячейки, совпадающий с титулом слайда
// (после пропуска пустых строк и нормализации), в теле не повторяется — титул уже показан в .deck-title.
function stripRepeatedTitle(source, title) {
  const lines = String(source || '').split('\n');
  let first = 0;
  while (first < lines.length && !lines[first].trim()) first += 1;
  if (first >= lines.length) return source;
  const atx = /^ {0,3}#{1,6}\s+(.+?)\s*#*\s*$/.exec(lines[first]);
  if (atx && normSlideText(atx[1]) === normSlideText(title)) {
    lines.splice(first, 1);
    return lines.join('\n');
  }
  const rest = lines.slice(first).join('\n').replace(/^\s+/, '');
  const bold = /^(\*\*|__)([\s\S]+?)\1/.exec(rest);
  if (bold && normSlideText(bold[2]) === normSlideText(title)) {
    return rest.slice(bold[0].length).replace(/^\s+/, '');
  }
  return source;
}

// VIS-09e Т.3: ровно две прямые фигуры в выводе одной code-ячейки — в сетку 2 колонок (сценарий 1 | 2):
// левая колонка — дети до первой фигуры включительно, правая — до второй включительно, хвост остаётся после.
function groupSlideFigures(box) {
  const children = Array.from(box.children);
  const figures = children.filter((child) => child.tagName === 'FIGURE');
  if (figures.length !== 2) return;
  const first = children.indexOf(figures[0]);
  const second = children.indexOf(figures[1]);
  const grid = document.createElement('div');
  grid.className = 'deck-figure-grid';
  const left = document.createElement('div');
  left.className = 'deck-figure-col';
  const right = document.createElement('div');
  right.className = 'deck-figure-col';
  children.slice(0, first + 1).forEach((child) => left.appendChild(child));
  children.slice(first + 1, second + 1).forEach((child) => right.appendChild(child));
  grid.appendChild(left);
  grid.appendChild(right);
  box.insertBefore(grid, box.firstChild);
}

function removeError() {
  if (errorBox && errorBox.parentNode) errorBox.parentNode.removeChild(errorBox);
  errorBox = null;
}

function showLayoutError(slide) {
  removeError();
  if (!slide || !slide.layout_error || !layer) return;
  errorBox = document.createElement('div');
  errorBox.className = 'deck-error';
  errorBox.setAttribute('role', 'status');
  errorBox.textContent = 'Ошибка разметки: фигур ' + slide.figures
    + ' — колонок не больше ' + cssPx('--slide-layout-columns-max');
  layer.appendChild(errorBox);
}

// VIS-135: холодный deep-link меряет autoShrink/contentOverflow до загрузки шрифтов (font-display: swap).
// После document.fonts.ready/loadingdone пересчитываем открытый слайд существующим renderSlide(): сброс
// inline-переменных (removeProperty) и повторный замер; current/URL/тему/scrollY/fit не трогаем.
function refreshSlideAfterFonts() {
  if (!opened || !canvas || !document.fonts || document.fonts.status !== 'loaded') return;
  renderSlide();
}

function awaitSlideFonts() {
  if (!document.fonts || document.fonts.status === 'loaded' || fontsWait) return;
  fontsWait = true;
  document.fonts.ready.then(() => {
    fontsWait = false;
    refreshSlideAfterFonts();
  });
}

function watchSlideFonts() {
  if (!document.fonts || !document.fonts.addEventListener) return;
  document.fonts.addEventListener('loadingdone', refreshSlideAfterFonts);
}

// Переполнение: тело выше холста не обрезается и не масштабируется ниже N — видимый индикатор.
// Меряем в координатах холста (offset* не зависят от transform: scale(k)).
function contentOverflow() {
  const body = canvas && canvas.querySelector('.deck-body');
  if (!canvas || !body) return false;
  let contentBottom = 0;
  for (const child of body.children) contentBottom = Math.max(contentBottom, child.offsetTop + child.offsetHeight);
  return contentBottom > body.clientHeight + 1 || body.scrollHeight > body.clientHeight + 1
    || canvas.scrollHeight > canvas.clientHeight + 1;
}

// VIS-09d/22: авто-уменьшение кегля текста при переполнении. Уменьшаются только текстовые переменные
// (заголовок и тело — VIS-22: lead удалён); caption уже равен N и не трогается, фигуры не масштабируются.
// VIS-22 (ADR 0048): ступени 4 px, полы — title N + 2·4 = 28, body N = 20; лестница 48/32 → 44/28 → 40/24 →
// 36/20 → 32/20 → 28/20; на каждом шаге title > body строго. KaTeX-пола title ≥ 2N нет: .katex = body, скрипты —
// естественные 0.5em.
const SHRINK_STEP = 4;
const SHRINK_VARS = ['--slide-font-title', '--slide-font-body'];

function autoShrink() {
  if (!canvas) return;
  // canvas переиспользуется между рендерами: inline-переменные прошлого слайда сбрасываем к :root.
  for (const name of SHRINK_VARS) canvas.style.removeProperty(name);
  if (!contentOverflow()) return;
  const min = cssPx('--slide-font-min');
  if (!(min > 0)) return;
  const defaults = {};
  let steps = 0;
  for (const name of SHRINK_VARS) {
    defaults[name] = cssPx(name);
    const floor = name === '--slide-font-title' ? min + 2 * SHRINK_STEP : min;
    steps = Math.max(steps, Math.ceil(Math.max(0, defaults[name] - floor) / SHRINK_STEP));
  }
  for (let s = 1; s <= steps; s++) {
    for (const name of SHRINK_VARS) {
      const floor = name === '--slide-font-title' ? min + 2 * SHRINK_STEP : min;
      const value = Math.max(floor, defaults[name] - SHRINK_STEP * s);
      canvas.style.setProperty(name, value + 'px');
    }
    // Чтение offsetHeight/scrollHeight после setProperty форсирует reflow — замер актуален.
    if (!contentOverflow()) return;
  }
}

function renderSlide() {
  if (!deck || !deck.slides || !deck.slides.length) return;
  if (!canvas) {
    canvas = document.createElement('div');
    canvas.className = 'deck-canvas';
  }
  canvas.textContent = '';
  canvas.removeAttribute('data-layout');
  const slide = deck.slides[current];
  showLayoutError(slide);
  if (slide.layout) canvas.dataset.layout = slide.layout;
  const title = document.createElement('div');
  title.className = 'deck-title';
  renderMarkdownInline(title, slide.title || '');
  canvas.appendChild(title);
  const body = document.createElement('div');
  body.className = 'deck-body';
  const titleCell = firstTitleCell(data, slide);
  for (const i of slide.cells || []) {
    const cell = data.cells[i];
    if (!cell || cell.role === 'notes' || (cell.role === 'skip' && cell.slides_only !== true) || cell.solution) continue;
    const box = document.createElement('div');
    box.className = 'deck-cell';
    box.setAttribute(CELL_ATTR, String(i));
    if (cell.type === 'markdown') {
      let source = cell.source || '';
      if (i === titleCell) source = stripLeadingHeading(source);
      source = stripRepeatedTitle(source, slide.title);
      if (source.trim()) {
        renderMarkdown(box, source, {
          base: data.asset_base || '',
          pairs: cell.media || null,
          links: cell.links || null,
        });
      }
    } else if (cell.type === 'code') {
      const outputs = staticOutputs(cell.outputs);
      if (outputs.length || cell.figures) {
        renderOutputs(box, outputs, {
          readStatic: true,
          figures: slideFigures(cell.figures),
          figureAspects: cell.figure_aspects,
          cellIndex: cell.i,
        });
        groupSlideFigures(box);
      }
    }
    if (box.childNodes.length) body.appendChild(box);
  }
  body.classList.toggle('deck-body-with-text', body.children.length > 1);
  canvas.appendChild(body);
  // VIS-19: футер (ADR 0048) — block-label, точки по числу слайдов колоды и номер N / M; вне .deck-body,
  // пересобирается на каждом рендере; savedSlide/переходы/URL не трогает.
  const footer = document.createElement('div');
  footer.className = 'deck-footer';
  const block = document.createElement('div');
  block.className = 'deck-block';
  block.textContent = slide.section || '';
  footer.appendChild(block);
  const progress = document.createElement('div');
  progress.className = 'deck-progress';
  const dots = document.createElement('div');
  dots.className = 'deck-dots';
  const total = deck.slides.length;
  for (let i = 0; i < total; i++) {
    const dot = document.createElement('span');
    dot.className = 'deck-dot' + (i === current ? ' deck-dot-current' : '');
    if (i === current) dot.setAttribute('aria-current', 'step');
    dots.appendChild(dot);
  }
  progress.appendChild(dots);
  const num = document.createElement('div');
  num.className = 'deck-num';
  num.textContent = (current + 1) + ' / ' + total;
  progress.appendChild(num);
  footer.appendChild(progress);
  // VIS-22: строка навигации — стрелки (.deck-controls, тот же узел из buildLayer) в колонке 3 футера.
  if (controls) footer.appendChild(controls);
  canvas.appendChild(footer);
  if (stage) {
    stage.textContent = '';
    stage.appendChild(canvas);
  }
  autoShrink();
  if (contentOverflow() && (!document.fonts || document.fonts.status === 'loaded')) {
    const mark = document.createElement('div');
    mark.className = 'deck-overflow';
    mark.setAttribute('role', 'status');
    mark.textContent = 'Переполнение: содержимое выше холста — не обрезано';
    canvas.appendChild(mark);
  }
  awaitSlideFonts();
}

// Масштаб — подобие: k = min(vw / w, vh / h), transform: scale(k), origin 0 0, холст центрируется.
function fit() {
  if (!layer || !stage) return;
  const width = cssPx('--slide-canvas-w');
  const height = cssPx('--slide-canvas-h');
  const minWidth = cssPx('--slide-canvas-min-width');
  const vw = window.innerWidth;
  const vh = window.innerHeight;
  layer.classList.toggle('deck-too-narrow', vw < minWidth);
  if (!width || !height) return;
  const k = Math.min(vw / width, vh / height);
  stage.style.transform = 'scale(' + k + ')';
  stage.style.transformOrigin = '0 0';
  stage.style.left = Math.max(0, (vw - width * k) / 2) + 'px';
  stage.style.top = Math.max(0, (vh - height * k) / 2) + 'px';
}

function setButton(pressed) {
  const btn = document.getElementById('btn-slides');
  if (!btn) return;
  btn.setAttribute('aria-pressed', String(pressed));
}

function openSlides(n, push) {
  if (!deck || !deck.slides || !deck.slides.length) return;
  buildLayer();
  if (!opened) readingScroll = window.scrollY;
  opened = true;
  current = clampSlide(n);
  document.body.classList.add('slides-view');
  layer.classList.add('deck-open');
  layer.setAttribute('aria-hidden', 'false');
  const app = document.getElementById('app');
  if (app) app.setAttribute('aria-hidden', 'true');
  setButton(true);
  const btn = document.getElementById('btn-slides');
  if (btn) btn.blur();
  fit();
  renderSlide();
  fit();
  const state = { view: 'slides', slide: current };
  if (push) history.pushState(state, '', slidesUrl(current));
  else history.replaceState(state, '', slidesUrl(current));
}

function closeSlides(push) {
  if (!layer) return;
  opened = false;
  savedSlide = current; // VIS-35: состояние (слайд) сохраняется при уходе в чтение кнопкой/клавишей/переходом
  removeError();
  layer.classList.remove('deck-open');
  layer.setAttribute('aria-hidden', 'true');
  document.body.classList.remove('slides-view');
  const app = document.getElementById('app');
  if (app) app.removeAttribute('aria-hidden');
  setButton(false);
  window.scrollTo(0, readingScroll);
  if (push) history.pushState({ view: 'read' }, '', readingUrl());
}

function showSlide(n) {
  if (!deck || !deck.slides || !deck.slides.length) return;
  current = clampSlide(n);
  renderSlide();
  fit();
  if (opened) history.replaceState({ view: 'slides', slide: current }, '', slidesUrl(current));
}

// «Чтение → слайд»: scroll-spy по .cell[data-cell] (номер ячейки в render.js) → слайд из deck.slides[*].cells;
// если ячейки в колоде нет — ближайший слайд по порядку.
function readingSlideIndex() {
  if (!deck || !deck.slides || !deck.slides.length) return 0;
  const nodes = Array.from(document.querySelectorAll('#app .cell[' + CELL_ATTR + ']'));
  let cellIndex = null;
  let readingSlide = null;
  const vh = window.innerHeight || document.documentElement.clientHeight;
  for (const node of nodes) {
    const rect = node.getBoundingClientRect();
    if (rect.bottom > 0 && rect.top < vh) {
      const value = Number(node.getAttribute(CELL_ATTR));
      const hint = Number(node.getAttribute('data-slide'));
      if (Number.isFinite(value)) {
        cellIndex = value;
        if (Number.isFinite(hint)) readingSlide = hint;
        break;
      }
    }
  }
  if (cellIndex === null) return 0;
  // data-slide — хук границы слайда в чтении (render.js); быстрый путь, если номер совпал с колодой и ячейкой.
  for (const slide of deck.slides) {
    if (slide.n === readingSlide && (slide.cells || []).indexOf(cellIndex) >= 0) return slide.n;
  }
  for (const slide of deck.slides) {
    if ((slide.cells || []).indexOf(cellIndex) >= 0) return slide.n;
  }
  let best = 0;
  let bestDistance = Infinity;
  for (const slide of deck.slides) {
    for (const i of slide.cells || []) {
      const distance = Math.abs(i - cellIndex);
      if (distance < bestDistance) {
        bestDistance = distance;
        best = slide.n;
      }
    }
  }
  return best;
}

// Цель перехода «слайд → чтение»: ячейка интерактива этого слайда (data.cells[i].interactive), иначе первая.
function targetCellIndex(slide) {
  const cells = (slide && slide.cells) || [];
  for (const i of cells) {
    const cell = data && data.cells[i];
    if (cell && cell.interactive) return i;
  }
  return cells.length ? cells[0] : null;
}

function goToReadingCell() {
  if (!deck || !deck.slides || !deck.slides.length) return;
  const target = targetCellIndex(deck.slides[current]);
  closeSlides(false);
  history.pushState({ view: 'read' }, '', readingUrl());
  if (target !== null) {
    const el = document.getElementById('cell-' + target);
    if (el) {
      el.scrollIntoView({ block: 'start' });
      return;
    }
  }
  window.scrollTo(0, readingScroll);
}

function toggleSlides() {
  if (!deck || !deck.slides || !deck.slides.length) return;
  if (opened) {
    closeSlides(true);
    return;
  }
  // VIS-35: первый вход (сохранённого слайда ещё нет или он невалиден) — scroll-spy по чтению;
  // возврат из чтения — сохранённый слайд, без пересчёта scroll-spy.
  const hasSaved = Number.isFinite(savedSlide) && savedSlide >= 0 && savedSlide < deck.slides.length;
  openSlides(hasSaved ? savedSlide : readingSlideIndex(), true);
}

function onKeyDown(ev) {
  if (ev.defaultPrevented || ev.ctrlKey || ev.metaKey || ev.altKey) return;
  if (isTypingTarget(ev.target)) return;
  if (ev.key === 'p' || ev.key === 'P' || ev.code === 'KeyP') {
    ev.preventDefault();
    toggleSlides();
    return;
  }
  if (!opened) return;
  if (ev.key === 'ArrowRight' || ev.key === 'PageDown') {
    ev.preventDefault();
    showSlide(current + 1);
  } else if (ev.key === 'ArrowLeft' || ev.key === 'PageUp') {
    ev.preventDefault();
    showSlide(current - 1);
  } else if (ev.key === 'Home') {
    ev.preventDefault();
    showSlide(0);
  } else if (ev.key === 'End') {
    ev.preventDefault();
    showSlide(deck.slides.length - 1);
  }
}

async function main() {
  const btn = document.getElementById('btn-slides');
  const s = slug();
  let manifest;
  let payload;
  try {
    [manifest, payload] = await Promise.all([
      fetch('manifest.json').then((r) => r.json()),
      fetch('data/' + s + '.json').then((r) => r.json()),
    ]);
  } catch (e) {
    if (btn) btn.disabled = true;
    return;
  }
  data = payload;
  lesson = (manifest.lessons || []).find((item) => item.slug === s) || null;
  deck = data && data.deck && Array.isArray(data.deck.slides) && data.deck.slides.length ? data.deck : null;
  if (!deck) {
    if (btn) {
      btn.disabled = true;
      btn.title = 'у занятия нет колоды';
    }
    return;
  }
  if (btn) {
    btn.disabled = false;
    btn.title = deck.draft ? 'черновая разбивка — не для показа' : 'Слайды ↔ Чтение (клавиша P)';
    btn.addEventListener('click', toggleSlides);
  }
  buildLayer();
  watchSlideFonts();
  window.addEventListener('resize', () => {
    if (opened) {
      fit();
      renderSlide();
      fit();
    }
  });
  // Та же тема, что у чтения (theme.js): смена темы перерисовывает текущий слайд, номер слайда сохраняется.
  subscribe(() => {
    if (opened) {
      renderSlide();
      fit();
    }
  });
  document.addEventListener('keydown', onKeyDown);
  window.addEventListener('popstate', () => {
    const params = new URLSearchParams(location.search);
    if (params.get('view') === 'slides') {
      const n = parseInt(params.get('slide') || '0', 10);
      openSlides(Number.isFinite(n) ? n : 0, false);
    } else if (opened) {
      closeSlides(false);
    }
  });
  const params = new URLSearchParams(location.search);
  if (params.get('view') === 'slides') {
    const n = parseInt(params.get('slide') || '0', 10);
    openSlides(Number.isFinite(n) ? n : 0, false);
  }
}

main();
