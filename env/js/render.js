// Рендер ячеек и выводов (specs/ENV-01.md §D + ENV-05 + ENV-06a).
// Среда ничего не вычисляет — только показывает. Глобалы загружены классическими
// <script> (UMD): window.markdownit, window.katex, window.Plotly, window.hljs.

import { applyPlotlyTheme } from './plotly-theme.js';
import { resolvedTheme } from './theme.js';

const WIDGET_VIEW = 'application/vnd.jupyter.widget-view+json';
const PLOTLY = 'application/vnd.plotly.v1+json';
// ENV-05 п.1 / ENV-06 A.5: код длиннее этого числа строк свёрнут по умолчанию (вне чтения — ENV-57b).
const LONG_CODE_LINES = 15;
// ENV-57b: заготовка самостоятельной работы в практиках — код с такой пометкой виден, как заготовки
// .self-block (спека ENV-57 §2.3, вопрос 6): в чтении свёрнут весь код, кроме заготовок.
const TEMPLATE_MARK = 'ВАШ КОД';

// ENV-06 E.2: переменные палитры, вычисляемые в родителе и внедряемые в srcdoc.
const HTML_OUT_VARS = ['--bg', '--bg-soft', '--panel', '--text', '--muted', '--border',
  '--accent', '--accent-soft', '--font', '--mono'];

function escapeHtml(s) {
  return String(s)
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
}

function stripAnsi(s) {
  return String(s).replace(/\u001b\[[0-9;?]*[A-Za-z]/g, '');
}

// ENV-57c: текст вывода (строка или список строк nbformat) и признак «пустой» — только пробельные символы.
// Пустой stream/text/error не рисуется вообще: у pre и iframe вывода есть рамка, пустая рамка — дефект.
function textOf(value) {
  if (Array.isArray(value)) return value.map(textOf).join('');
  return value === undefined || value === null ? '' : String(value);
}

function isBlank(value) {
  return textOf(value).trim() === '';
}

// ENV-06 C.1 (зеркало env/build.py PROGRESS_LINE): чистка живого stream (ENV-19/ENV-02 C.4).
const PROGRESS_LINE = /^\s*(?:\d+%\|[^|\r\n]*\|\s*\d+\/\d+\s*\[[^\]\r\n]*\][^\r\n]*|\d+it\s+\[[^\]\r\n]*\]|\d+\/\d+\s+\[[^\]\r\n]*\])\s*$/;

function cleanStream(text) {
  const segments = String(text).split(/[\r\n]/);
  return segments.filter((s) => !PROGRESS_LINE.test(s)).join('\n');
}

// iopub-сообщения ядра → список выводов Jupyter (для renderOutputs), без status/execute_input/clear_output.
export function outputsFromIopub(msgs) {
  const out = [];
  for (const m of msgs) {
    if (m.msg_type === 'stream') {
      out.push({ output_type: 'stream', name: m.content.name, text: cleanStream(m.content.text || '') });
    } else if (m.msg_type === 'display_data' || m.msg_type === 'execute_result') {
      out.push({ output_type: m.msg_type, data: m.content.data || {}, metadata: m.content.metadata || {} });
    } else if (m.msg_type === 'error') {
      out.push({ output_type: 'error', ename: m.content.ename, evalue: m.content.evalue, traceback: m.content.traceback || [] });
    }
  }
  return out;
}

// Текущий исходник ячейки: правка ведущего (state.edits) или сохранённый source.
function currentSource(cell, edits) {
  if (edits && edits[cell.i] !== undefined && edits[cell.i] !== null) return edits[cell.i];
  return cell.source || '';
}

// ENV-14: код строит интерактив (ipywidgets.interact / interact_manual / interactive), а сохранённых
// выводов нет — в .ipynb нет widget-view, и сборка ячейку не помечает (cell.interactive = false).
// Комментарии не считаются: хвост строки за # (вне кавычек).
function stripComment(line) {
  let q = null; // открытая кавычка: ', " или тройная
  for (let k = 0; k < line.length; k += 1) {
    const ch = line[k];
    if (ch === '\\') { k += 1; continue; }
    if (q) {
      if (line.startsWith(q, k)) { k += q.length - 1; q = null; }
      continue;
    }
    if (ch === '#') return line.slice(0, k);
    if (ch === "'" || ch === '"') q = line.startsWith(ch + ch + ch, k) ? ch + ch + ch : ch;
  }
  return line;
}

// Вызов в начале строки, после не-буквы либо с префиксом модуля (`widgets.interact(`, `ipywidgets.interact(`);
// имя метода чужого объекта (`self.interact(`) не считается.
const INTERACT_CALL = /(?<![\w.])(?:(?:widgets|ipywidgets)\.)?(?:interact|interact_manual|interactive)\s*\(/;

export function looksInteractive(cell) {
  if (!cell || cell.type !== 'code') return false;
  const lines = (cell.source || '').split('\n');
  return lines.some((line) => INTERACT_CALL.test(stripComment(line)));
}

// ENV-13/ENV-14: интерактив — ячейка с виджетом в сохранённых выводах (widget-view) либо ячейка,
// чей код строит виджет, но выводов не сохранилось.
function isInteractive(cell) {
  return !!cell.interactive || looksInteractive(cell);
}

// Первый ATX-заголовок источника (зеркало env/build.py:_atx_title), без `#` и пробелов.
function atxHeading(text) {
  const first = String(text).split('\n', 1)[0] || '';
  const m = /^\s{0,3}#{1,6}\s+(.+?)\s*$/.exec(first);
  if (!m) return null;
  return m[1].replace(/#+\s*$/, '').trim();
}

// Убирает ведущую строку-заголовок (ENV-11: не дублировать slide.title).
function stripLeadingHeading(text) {
  const s = String(text);
  const first = s.split('\n', 1)[0] || '';
  if (/^\s{0,3}#{1,6}\s+\S/.test(first)) {
    const idx = s.indexOf('\n');
    return idx === -1 ? '' : s.slice(idx + 1);
  }
  return s;
}

// ENV-07: нормализация заголовка для дедупликации. Ведущий номер занятия
// («1.01.», «01.», «1.П1.», «П1.»), скобки и разделители убираются; регистр не важен.
// Зеркало env/build.py не требуется — сравнение идёт только здесь, в рендере.
export function normalizeTitle(t) {
  let s = String(t).toLowerCase();
  s = s.replace(/^\s*\d+\s*\.\s*/, '');                 // «1.»
  s = s.replace(/^\s*(?:п\s*\d+|\d+)\s*\.?\s*/, '');     // «01.» / «П1.»
  s = s.replace(/\([^)]*\)/g, '');                        // «(Sequential testing)»
  s = s.replace(/[^0-9a-zа-яё]+/g, '');                   // точки, пробелы, дефисы
  return s;
}

// ---- markdown-it + KaTeX ----

function mathInline(state, silent) {
  const src = state.src;
  const start = state.pos;
  if (src.charCodeAt(start) !== 0x24 /* $ */) return false;
  if (src.charCodeAt(start + 1) === 0x24) {
    // MATH-01: `$$…$$` внутри строки абзаца («…: $$формула$$где …» или «$$…$$</summary>»).
    // Блочное правило mathBlock срабатывает только когда строка начинается с `$$`; здесь —
    // формула-выключка внутри строкового потока (displayMode), текст до/после неё сохраняется.
    const close = src.indexOf('$$', start + 2);
    if (close === -1) return false;
    const content = src.slice(start + 2, close);
    if (!content.trim()) return false;
    if (!silent) {
      const token = state.push('math_inline', 'math', 0);
      token.content = content;
      token.markup = '$$';
      token.display = true;
    }
    state.pos = close + 2;
    return true;
  }
  let end = start + 1;
  while (end < src.length && src.charCodeAt(end) !== 0x24) end += 1;
  if (end >= src.length || end === start + 1) return false;
  const content = src.slice(start + 1, end);
  if (!silent) {
    const token = state.push('math_inline', 'math', 0);
    token.content = content;
    token.markup = '$';
  }
  state.pos = end + 1;
  return true;
}

function mathBlock(state, startLine, endLine, silent) {
  let pos = state.bMarks[startLine] + state.tShift[startLine];
  const max = state.eMarks[startLine];
  if (state.src.slice(pos, pos + 2) !== '$$') return false;
  pos += 2;

  let content = '';
  let nextLine = startLine;
  const close = state.src.indexOf('$$', pos);
  if (close >= 0 && close < max) {
    // MATH-01: «$$…$$хвост» в одной строке — не блок: отдаём mathInline, чтобы хвост не потерялся.
    if (state.src.slice(close + 2, max).trim()) return false;
    content = state.src.slice(pos, close).trim();
  } else {
    content = state.src.slice(pos, max).trim() + '\n';
    nextLine += 1;
    let found = false;
    for (; nextLine < endLine; nextLine += 1) {
      const ls = state.bMarks[nextLine] + state.tShift[nextLine];
      const le = state.eMarks[nextLine];
      const line = state.src.slice(ls, le);
      const ci = line.indexOf('$$');
      if (ci >= 0) {
        // MATH-01: текст после закрывающего $$ в строке закрытия — не блок, разберёт mathInline.
        if (line.slice(ci + 2).trim()) return false;
        content += line.slice(0, ci).trim();
        found = true;
        break;
      }
      content += line + '\n';
    }
    if (!found) return false;
  }

  if (silent) return true;
  const token = state.push('math_block', 'math', 0);
  token.block = true;
  token.content = content;
  token.map = [startLine, nextLine];
  token.markup = '$$';
  state.line = nextLine + 1;
  return true;
}

function makeMarkdown() {
  const md = window.markdownit({ html: true, linkify: false, typographer: false });
  md.inline.ruler.after('escape', 'math_inline', mathInline);
  md.block.ruler.after('blockquote', 'math_block', mathBlock, { alt: ['paragraph'] });
  md.renderer.rules.math_inline = (tokens, idx) => {
    try {
      return window.katex.renderToString(tokens[idx].content,
        { throwOnError: false, displayMode: tokens[idx].display === true });
    } catch (e) {
      return '<code>' + escapeHtml(tokens[idx].content) + '</code>';
    }
  };
  md.renderer.rules.math_block = (tokens, idx) => {
    try {
      return window.katex.renderToString(tokens[idx].content, { throwOnError: false, displayMode: true });
    } catch (e) {
      return '<pre>' + escapeHtml(tokens[idx].content) + '</pre>';
    }
  };
  return md;
}

let _md = null;
function md() {
  if (!_md) _md = makeMarkdown();
  return _md;
}

// ---- Пост-обработка отрендеренного DOM: $...$ / $$...$$ → KaTeX (ENV-05 п.4). ----

function katexHtml(content, display) {
  try {
    return window.katex.renderToString(content, { throwOnError: false, displayMode: display });
  } catch (e) {
    return '<span class="katex-error">' + escapeHtml(content) + '</span>';
  }
}

function mathToHtml(text) {
  let out = '';
  let i = 0;
  const n = text.length;
  let segStart = 0;
  let found = false;
  while (i < n) {
    if (text.charCodeAt(i) === 0x24 /* $ */) {
      let content = null;
      let display = false;
      let end = -1;
      if (text.charCodeAt(i + 1) === 0x24) {
        const close = text.indexOf('$$', i + 2);
        if (close !== -1) { content = text.slice(i + 2, close); display = true; end = close + 2; }
      } else {
        const close = text.indexOf('$', i + 1);
        if (close !== -1 && close !== i + 1 && !text.slice(i + 1, close).includes('\n')) {
          content = text.slice(i + 1, close); display = false; end = close + 1;
        }
      }
      if (content !== null) {
        out += escapeHtml(text.slice(segStart, i));
        out += katexHtml(content, display);
        i = end;
        segStart = end;
        found = true;
        continue;
      }
    }
    i += 1;
  }
  if (!found) return null;
  out += escapeHtml(text.slice(segStart));
  return out;
}

const MATH_SKIP_TAGS = new Set(['CODE', 'PRE', 'SCRIPT', 'STYLE', 'TEXTAREA', 'IFRAME', 'MATH', 'SVG']);

function renderMathInElement(root) {
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
    acceptNode(node) {
      const v = node.nodeValue;
      if (!v || v.indexOf('$') === -1) return NodeFilter.FILTER_REJECT;
      let p = node.parentElement;
      while (p && p !== root) {
        if (MATH_SKIP_TAGS.has(p.tagName) || p.classList.contains('katex')) return NodeFilter.FILTER_REJECT;
        p = p.parentElement;
      }
      return NodeFilter.FILTER_ACCEPT;
    },
  });
  const nodes = [];
  let cur;
  while ((cur = walker.nextNode())) nodes.push(cur);
  for (const node of nodes) {
    const html = mathToHtml(node.nodeValue);
    if (html === null) continue;
    const span = document.createElement('span');
    span.className = 'math-inline-wrap';
    span.innerHTML = html;
    node.parentNode.replaceChild(span, node);
  }
}

// ENV-06 D.2: подсветка fences `python`/`py` в markdown.
function highlightFences(root) {
  if (!window.hljs) return;
  for (const code of root.querySelectorAll('pre code.language-python, pre code.language-py')) {
    try {
      if (code.classList.contains('language-py') && !code.classList.contains('language-python')) {
        code.classList.add('language-python');
      }
      window.hljs.highlightElement(code);
    } catch (e) { /* подсветка не обязана ломать рендер */ }
  }
}

// ENV-13: медиа и ссылки markdown-ячеек. Страницы лежат в корне бандла, а файлы занятия — в копии
// `notebooks/<slug>/` (ENV-01 §A), поэтому относительный путь получал базу `asset_base` и был битым.
// `media.base` — база (data.asset_base) для `src`/`poster`; `media.links` — {ссылка: путь в бандле}
// для `href` на файлы копии занятия. Пути в `links` сборка уже записала от корня бандла — базу к ним
// не добавляем.
function isRelativeRef(ref) {
  return !!ref && !/^[A-Za-z][A-Za-z0-9+.-]*:/.test(ref) && ref.charAt(0) !== '/' && ref.charAt(0) !== '#';
}

function decodeRef(ref) {
  try { return decodeURIComponent(ref); } catch (e) { return ref; }
}

// ENV-45: предел высоты без искажения пропорций. Фигура «квадратная или высокая», если отношение ширины
// к высоте её файла меньше TALL_ASPECT: во всю колонку (ENV-27) она выходит выше 62vh — «огромный
// квадрат». Такой карточке — data-aspect="tall" и --figure-aspect (CSS вписывает её в колонку И в 62vh);
// широкая — data-aspect="wide", во всю колонку, как в ENV-27. Пропорция берётся из натуральных размеров
// загруженной картинки.
// Порог 1,65 — решение заказчика 2026-12-18 (круг 2 VIS-02b): после перехода фигур на шрифт Inter
// пример заказчика l01:Gf7CoFW24qyR-1 стал 1,634 по tight-bbox, и порог 1,6 (8:5) перестал считать его tall.
const TALL_ASPECT = 1.65;

function markFigureAspect(fig, aspect) {
  if (!(aspect > 0)) { // пропорция неизвестна — карточка ведёт себя как прежде (ENV-27)
    fig.removeAttribute('data-aspect');
    fig.style.removeProperty('--figure-aspect');
    return;
  }
  fig.setAttribute('data-aspect', aspect < TALL_ASPECT ? 'tall' : 'wide');
  fig.style.setProperty('--figure-aspect', String(aspect));
}

function markFigureByLoad(fig, img) {
  const mark = () => markFigureAspect(fig, img.naturalWidth / img.naturalHeight);
  if (img.complete && img.naturalWidth > 0) mark();
  else img.addEventListener('load', mark, { once: true });
}

export function resolveMedia(root, media) {
  media = media || {};
  const base = media.base || '';
  const links = media.links || {};
  for (const img of Array.from(root.querySelectorAll('img[src]'))) {
    const src = img.getAttribute('src');
    if (!isRelativeRef(src)) continue;
    img.setAttribute('src', base + src);
    // Растровая картинка — карточка как у PNG-выводов (ENV-06 G.3).
    const parent = img.parentNode;
    if (parent && parent.tagName === 'P' && parent.childNodes.length === 1) {
      const fig = document.createElement('figure');
      fig.className = 'figure';
      parent.replaceChild(fig, img);
      fig.appendChild(img);
      markFigureByLoad(fig, img); // ENV-45
    }
  }
  for (const el of Array.from(root.querySelectorAll('[poster]'))) {
    const poster = el.getAttribute('poster');
    if (isRelativeRef(poster)) el.setAttribute('poster', base + poster);
  }
  for (const el of Array.from(root.querySelectorAll('a[href]'))) {
    const href = el.getAttribute('href') || '';
    const to = links[decodeRef(href.split('#')[0])];   // якорь после `#` сохраняется
    if (to) el.setAttribute('href', to + (href.indexOf('#') >= 0 ? href.slice(href.indexOf('#')) : ''));
  }
}

// ---- ENV-57a: типы блоков материалов (specs/ENV-57.md §2.1; ENV-175…175.2): разметка появляется на рендере,
// ноутбуки не меняются. Словарь [тип, слова-якоря…], порядок = приоритет. Якорь — начало абзаца или подписи
// <details> без учёта регистра, до «.», «:», «(» или конца; «N» — необязательный номер («Ловушка 2»).
// Семьи цвета (--box-key/example/practice/warn/muted по типам) — в app.css.
export const BOX_TYPES = [
  ['definition', 'определение'],
  ['theorem', 'теорема', 'лемма', 'утверждение', 'следствие'],
  ['takeaway', 'итог', 'итог шага', 'главный тезис', 'большая идея', 'вывод', 'резюме'],
  ['example', 'пример', 'примеры', 'ситуация N', 'кейс', 'анти-пример'],
  ['exercise', 'попробуйте сами', 'упражнение', 'задание N'],
  ['question', 'вопрос', 'вопрос N', 'ключевой вопрос'],
  ['walkthrough', 'разбор', 'что показывает вывод', 'что получилось', 'как читать'],
  ['warning', 'важно', 'внимание', 'осторожно', 'ловушка N', 'типичная ошибка', 'частая ошибка'],
  ['remark', 'замечание', 'справка', 'пояснение', 'нюанс', 'подробнее'],
  ['solution', 'ответ', 'решение', 'эталон'],
];
// Тип по вводной: текст до «.», «:», «(» (или целиком), без хвоста-номера, в нижнем регистре.
export function boxType(text) {
  const key = String(text).split(/[.:(]/)[0].trim().toLowerCase().replace(/\s+\d+$/, '');
  const hit = BOX_TYPES.find(([, ...words]) => words.some((w) => w.replace(/ N$/, '') === key));
  return hit ? hit[0] : null;
}

// Область неявного бокса — абзац-вводная плюс подряд идущие «продолжители»; обычный абзац, заголовок, hr,
// details, figure закрывают. Если вводная была всем абзацем («**Замечание**» + текст следом), тело бокса —
// следующий абзац, иначе это подзаголовок (только верхнего уровня; в оглавление не попадает, ENV-40).
// Заголовки и .practice-solution боксами не становятся.
const BOX_CONTINUERS = new Set(['UL', 'OL', 'BLOCKQUOTE', 'PRE', 'TABLE']);
const LEAD_TAIL = /^[\s.:;!?…—–-]+/;  // «.»/«:»/пробел после вводной
// ENV-66: продолжитель — продолжение бокса? Список, цитата, код, таблица, формула — да; нумерованный список —
// только если он не начинает новую нумерацию: <ol start="N"> без нумерованного списка в боксе (л02: «2. **Non-inferiority
// Tests…**» после «Примеры» — пункт внешней структуры, а не продолжение примеров) или с разрывом нумерации — новый
// блок, бокс закрывается. Шаги одного вывода (л04: «Вывод»: 1 → 2 → 3 → 4 через формулы) продолжают бокс.
function continuesBox(box, el) {
  if (el.tagName !== 'OL') return BOX_CONTINUERS.has(el.tagName) || el.classList.contains('katex-display');
  const start = parseInt(el.getAttribute('start') || '1', 10);
  const lists = box ? box.querySelectorAll(':scope > ol') : [];
  if (!lists.length) return start === 1;
  const prev = lists[lists.length - 1];
  return start === parseInt(prev.getAttribute('start') || '1', 10) + prev.children.length;
}
function boxLead(p) {  // { type, label, cut } | null — абзац начинается с <strong>Слово</strong> из словаря
  const s = p.firstElementChild;
  if (!s || s.tagName !== 'STRONG' || s.childNodes.length !== 1 || s.firstChild.nodeType !== 3) return null;
  const first = p.firstChild;
  if (first !== s && (first.nodeType !== 3 || first.nodeValue.trim())) return null;
  const cut = s.textContent.search(/[.:(]/);
  const label = (cut < 0 ? s.textContent : s.textContent.slice(0, cut)).trim();
  const type = boxType(label);
  return type ? { type, label, cut } : null;
}
function boxBody(p, cut) {  // копия абзаца без вводной; null — вводная была всем абзацем
  const body = p.cloneNode(true);
  const s = body.firstElementChild;
  if (cut < 0) body.removeChild(s);  // вводная целиком — весь <strong>
  else { s.firstChild.deleteData(0, cut); s.firstChild.nodeValue = s.firstChild.nodeValue.replace(LEAD_TAIL, ''); }
  if (s.parentNode === body && !s.textContent) body.removeChild(s);
  const first = body.firstChild;
  if (first && first.nodeType === 3) {
    first.nodeValue = first.nodeValue.replace(LEAD_TAIL, '');
    if (!first.nodeValue && body.childNodes.length > 1) body.removeChild(first);
    else if (s.parentNode === body && first.nodeValue) first.nodeValue = ' ' + first.nodeValue;  // «…**: текст» → пробел
  }
  return body.textContent.trim() ? body : null;
}
function boxElement(lead) {  // <aside class="box" data-box="тип"><p class="box-label">Слово</p></aside>
  const aside = document.createElement('aside');
  aside.className = 'box';
  aside.dataset.box = lead.type;
  const label = document.createElement('p');
  label.className = 'box-label';
  label.textContent = lead.label;
  aside.appendChild(label);
  return aside;
}
function isSubhead(p) {  // весь абзац — один <strong> (плюс замыкающие «.»/«:»), без словарной вводной
  const s = p.firstElementChild;
  if (!s || s.tagName !== 'STRONG' || s.nextElementSibling) return false;
  return !Array.from(p.childNodes).filter((n) => n !== s).map((n) => n.nodeValue || '').join('').replace(/[\s.:;!?]/g, '');
}
// VIS-28: пункт-заголовок — <li> состоит только из абзаца-подзаголовка (один <strong> без словарной вводной):
// «2. **Последовательные Тесты…**» после примеров — заголовок следующего раздела, а не пункт примеров.
function boxHeadingItem(li) {
  return li.tagName === 'LI' && li.children.length === 1 && li.firstElementChild.tagName === 'P'
    && isSubhead(li.firstElementChild) && !boxLead(li.firstElementChild);
}
// VIS-28: разрез <ol> бокса на первом пункте-заголовке, если он не первый в списке (k ≥ 1): li[k…] переносятся
// в новый <ol> сразу после бокса; start — продолжение внешней нумерации (ближайший предшествующий сиблинг-ol) или
// позиция в этом списке. Список, начинающийся с пункта-заголовка (k = 0), не режется (бокс не остаётся пустым).
function cutBoxHeadings(aside, list) {
  const items = Array.from(list.children);
  let k = 0;
  while (k < items.length && !boxHeadingItem(items[k])) k += 1;
  if (k === 0 || k >= items.length) return null;
  const moved = document.createElement('ol');
  let start = null;
  for (let prev = aside.previousElementSibling; prev; prev = prev.previousElementSibling) {
    if (prev.tagName === 'OL') { start = parseInt(prev.getAttribute('start') || '1', 10) + prev.children.length; break; }
  }
  moved.start = start === null ? parseInt(list.getAttribute('start') || '1', 10) + k : start;
  for (const li of items.slice(k)) moved.appendChild(li);
  return moved;
}

export function applyBoxes(root) {  // вызывается из renderMarkdown после формул и подсветки
  for (const det of root.querySelectorAll('details')) {  // типовая подпись → data-box; подпись остаётся как есть
    const type = boxType((det.querySelector(':scope > summary') || {}).textContent || '');
    if (type) det.dataset.box = type;
  }
  // Блочные контейнеры: сам .markdown и details/blockquote/li внутри — «каждый абзац» (ENV-175).
  for (const container of [root, ...root.querySelectorAll('details, blockquote, li')]) {
    if (container.closest('.box')) continue;
    let el = container.firstElementChild;
    while (el) {
      const next = el.nextElementSibling;
      if (el.tagName === 'BLOCKQUOTE') {  // явная форма: цитата, начинающаяся с вводной, — бокс целиком
        const first = el.firstElementChild, lead = first && first.tagName === 'P' ? boxLead(first) : null;
        if (lead) {
          const aside = boxElement(lead);
          const body = boxBody(first, lead.cut);
          el.removeChild(first);
          if (body) aside.appendChild(body);
          while (el.firstElementChild) aside.appendChild(el.firstElementChild);
          el.replaceWith(aside);
        }
        el = next;
        continue;
      }
      if (el.tagName !== 'P') { el = next; continue; }
      let lead = boxLead(el);
      let body = lead ? boxBody(el, lead.cut) : null;
      let tail = el.nextElementSibling;
      if (lead && !body) {  // вводная была всем абзацем: тело — следующий обычный абзац или продолжители
        if (tail && tail.tagName === 'P' && !boxLead(tail)) { body = tail; tail = tail.nextElementSibling; }
        else if (!(tail && continuesBox(null, tail))) lead = null; // иначе подзаголовок
      }
      if (!lead) {
        if (container === root && isSubhead(el)) el.classList.add('subhead');  // псевдозаголовок
        el = next;
        continue;
      }
      const aside = boxElement(lead);
      el.replaceWith(aside);
      if (body) aside.appendChild(body);
      while (tail && continuesBox(aside, tail)) {
        const n = tail.nextElementSibling;
        const cut = tail.tagName === 'OL' ? cutBoxHeadings(aside, tail) : null;  // VIS-28: пункт-заголовок — за пределы бокса
        aside.appendChild(tail);
        if (cut) {  // VIS-28: бокс закрыт; продолжатели после заголовка в него не забираются
          aside.after(cut);
          tail = n;
          break;
        }
        tail = n;
      }
      el = tail;
    }
  }
}

// L01-03: длинную inline-формулу в tight-списке скроллит обёртка .li-scroll, а не сам <li>:
// scroll-контейнер на <li> не рисует наружный ::marker. Блочные потомки остаются прямыми детьми <li>.
// Вызывается из renderCellList только для контейнеров внутри `.read`.
export function wrapListScroll(root) {
  const BLOCKS = new Set(['P', 'UL', 'OL', 'PRE', 'TABLE', 'BLOCKQUOTE', 'DETAILS', 'SUMMARY',
    'DIV', 'HR', 'FIGURE', 'ASIDE', 'SECTION', 'DL']);
  for (const li of root.querySelectorAll('li')) {
    if (Array.from(li.children).some((child) => child.tagName === 'P')) continue;
    const run = [];
    let hasKatex = false;
    for (const node of Array.from(li.childNodes)) {
      const block = node.nodeType === 1 && (BLOCKS.has(node.tagName) || node.classList.contains('katex-display'));
      if (block) break;
      run.push(node);
      if (node.nodeType === 1 && (node.classList.contains('katex') || node.querySelector('.katex'))) {
        hasKatex = true;
      }
    }
    if (!run.length || !hasKatex) continue;
    const wrap = document.createElement('span');
    wrap.className = 'li-scroll';
    li.insertBefore(wrap, run[0]);
    for (const node of run) wrap.appendChild(node);
  }
}

export function renderMarkdown(el, text, media) {
  // HTML разбираем в <template>: его содержимое инертно, и браузер не начинает качать картинки
  // по старым относительным `src` до того, как resolveMedia их подменит (ENV-13).
  const tpl = document.createElement('template');
  tpl.innerHTML = md().render(text || '');
  resolveMedia(tpl.content, media);
  const node = document.createElement('div');
  node.className = 'markdown';
  node.appendChild(tpl.content);
  renderMathInElement(node);
  highlightFences(node);
  applyBoxes(node);
  el.appendChild(node);
}

// Inline-markdown (без блочных правил).
export function renderMarkdownInline(el, text) {
  const node = document.createElement('div');
  node.className = 'markdown';
  node.innerHTML = md().renderInline(text || '');
  renderMathInElement(node);
  el.appendChild(node);
}

// ---- выводы ----

function pickMime(data) {
  for (const m of [WIDGET_VIEW, PLOTLY, 'text/html', 'image/png', 'text/plain']) {
    if (data && Object.prototype.hasOwnProperty.call(data, m)) return m;
  }
  if (data) {
    const keys = Object.keys(data);
    if (keys.length) return keys[0];
  }
  return null;
}

// ENV-23: путь к vendored plotly один для обоих способов загрузки — обычного <script> и AMD-модуля
// (для require.js имя модуля — тот же путь без суффикса .js).
const PLOTLY_SRC = 'vendor/plotly/plotly.min.js';
const PLOTLY_AMD = PLOTLY_SRC.slice(0, -'.js'.length);
const PLOTLY_MISSING = 'библиотека графиков не загрузилась (' + PLOTLY_SRC + ')';

let _plotlyLoading = false;
let _plotlyQueue = [];

// Очередь разбирается один раз по завершении загрузки — успешной или нет; каждый слушатель сам
// проверяет window.Plotly и на месте графика показывает ошибку, если глобали нет.
function flushPlotly() {
  _plotlyLoading = false;
  const q = _plotlyQueue;
  _plotlyQueue = [];
  q.forEach((f) => f());
}

function loadPlotly(cb) {
  if (window.Plotly) { cb(); return; }
  _plotlyQueue.push(cb);
  if (_plotlyLoading) return;
  _plotlyLoading = true;
  // ENV-23: в странице есть require.js (AMD, подключён для виджетов — ENV-02b). UMD-обёртка plotly при
  // define.amd регистрирует анонимный модуль и НЕ создаёт window.Plotly — обычный <script> давал пустые
  // графики. Грузим через сам загрузчик: он связывает анонимный define с именем модуля и отдаёт его
  // нам, а глобаль кладём сами. define.amd не прячем: в окно загрузки может попасть AMD-бандл виджетов.
  if (typeof window.requirejs === 'function' && typeof window.define === 'function' && window.define.amd) {
    window.requirejs([PLOTLY_AMD], (mod) => {
      if (!window.Plotly && mod) window.Plotly = mod;
      flushPlotly();
    }, () => flushPlotly()); // не загрузился — слушатели покажут ошибку, очередь не висит
    return;
  }
  const s = document.createElement('script');
  s.src = PLOTLY_SRC;
  s.onload = flushPlotly;
  // ENV-23: при сбое (404) onload не приходит — очередь висела навсегда и графики молча не рисовались.
  s.onerror = flushPlotly;
  document.head.appendChild(s);
}

// ENV-23: понятная ошибка на месте графика вместо пустого div (библиотека не загрузилась или упала).
function plotlyError(div, why) {
  div.classList.add('plotly-error');
  div.setAttribute('role', 'alert');
  div.textContent = 'График не отобразился: ' + why;
}

function renderPlotly(el, value, live) {
  let spec = value;
  if (typeof value === 'string') {
    try { spec = JSON.parse(value); } catch (e) { spec = null; }
  }
  const div = document.createElement('div');
  div.className = 'plotly';
  el.appendChild(div);
  loadPlotly(() => {
    const plotly = window.Plotly;
    if (!plotly) { plotlyError(div, PLOTLY_MISSING); return; }
    try {
      // ENV-10: тема — из переключателя (data-theme), а не напрямую из prefers-color-scheme.
      const dark = resolvedTheme() === 'dark';
      const themed = applyPlotlyTheme(spec, dark);
      // ENV-02b: с ядром — живой (наведение/зум); без ядра — статичный, как в ENV-06a.
      const plotlyOpts = live
        ? { staticPlot: false, responsive: true }
        : { staticPlot: true, responsive: true };
      plotly.newPlot(div, (themed && themed.data) || [], (themed && themed.layout) || {}, plotlyOpts);
    } catch (e) {
      plotlyError(div, e.message);
    }
  });
}

function htmlOutStyle(containerEl) {
  const cs = getComputedStyle(document.documentElement);
  const parts = [];
  for (const v of HTML_OUT_VARS) {
    parts.push(v + ': ' + cs.getPropertyValue(v).trim());
  }
  parts.push('--html-out-font-size: ' + getComputedStyle(containerEl).fontSize);
  // ENV-10: color-scheme по текущей теме, чтобы скроллбары/формы iframe не следовали ОС.
  const scheme = document.documentElement.getAttribute('data-theme') === 'dark' ? 'dark' : 'light';
  return ':root{' + parts.join('; ') + '; color-scheme: ' + scheme + ';}';
}

function renderHtml(el, html) {
  const iframe = document.createElement('iframe');
  iframe.className = 'html-output';
  iframe.setAttribute('sandbox', 'allow-same-origin');
  iframe.setAttribute('title', 'Вывод');
  const style = '<meta charset="utf-8">'
    + '<style>' + htmlOutStyle(el) + '</style>'
    + '<link rel="stylesheet" href="css/html-output.css">';
  iframe.srcdoc = style + (html || '');
  iframe.addEventListener('load', () => {
    try {
      const doc = iframe.contentDocument || iframe.contentWindow.document;
      if (doc && doc.body) {
        const h = Math.max(doc.body.scrollHeight, doc.documentElement.scrollHeight);
        iframe.style.height = (h + 4) + 'px';
      }
    } catch (e) { /* доступ закрыт — оставляем высоту по умолчанию */ }
  });
  el.appendChild(iframe);
}

function renderRich(el, data, suppressText, opts) {
  opts = opts || {};
  const mime = pickMime(data);
  if (!mime) return;
  if (mime === WIDGET_VIEW) {
    // ENV-02b: при живом ядре — реальный виджет (displayWidget); иначе заглушка ENV-13.
    // ENV-14: сохранённый widget-view без живой модели (ядро только подключилось, ячейка ещё не
    // исполнялась) — тоже заглушка, а не «Виджет не отобразился».
    const view = data[mime] || {};
    const modelKnown = !opts.hasWidgetModel || !!opts.hasWidgetModel(view.model_id);
    if (opts.displayWidget && view.model_id && modelKnown) {
      const d = document.createElement('div');
      d.className = 'output widget-view';
      el.appendChild(d);
      opts.displayWidget(view.model_id, d, opts.cellIndex);
    } else {
      const d = document.createElement('div');
      d.className = 'output widget-view widget-stub';
      // ENV-26: чтение статично — вместо подсказки об исполнении спокойная пометка, где интерактив живой.
      d.textContent = opts.readStatic ? 'Интерактив доступен в ноутбуке занятия' : 'Виджет доступен при исполнении';
      el.appendChild(d);
    }
  } else if (mime === PLOTLY) {
    renderPlotly(el, data[mime], opts.live);
  } else if (mime === 'text/html') {
    if (isBlank(data[mime])) return; // ENV-57c: пустой HTML — без пустого iframe
    renderHtml(el, data[mime]);
  } else if (mime === 'image/png') {
    // PNG-карточка (ENV-06 G.3).
    const fig = document.createElement('figure');
    fig.className = 'figure';
    const img = document.createElement('img');
    img.alt = '';
    img.src = 'data:image/png;base64,' + data[mime];
    fig.appendChild(img);
    markFigureByLoad(fig, img); // ENV-45: пропорция — по натуральным размерам PNG
    el.appendChild(fig);
  } else if (mime === 'text/plain') {
    if (suppressText) return; // ENV-05 п.5: рядом с widget-view text/plain не показывать.
    if (isBlank(data[mime])) return; // ENV-57c: пустой текст — без пустой рамки
    const pre = document.createElement('pre');
    pre.className = 'output';
    pre.textContent = data[mime];
    el.appendChild(pre);
  } else {
    const note = document.createElement('div');
    note.className = 'output';
    note.textContent = opts.readStatic
      ? 'Тип ' + mime + ' в чтении не отображается'
      : 'Тип ' + mime + ' без исполнения не отображается';
    el.appendChild(note);
    if (data['text/plain'] && !suppressText) {
      const pre = document.createElement('pre');
      pre.className = 'output';
      pre.textContent = data['text/plain'];
      el.appendChild(pre);
    }
  }
}

export function renderOutputs(el, outputs, opts) {
  opts = opts || {};
  const list = outputs || [];
  const hasWidget = list.some((o) => o
    && (o.output_type === 'execute_result' || o.output_type === 'display_data')
    && o.data && Object.prototype.hasOwnProperty.call(o.data, WIDGET_VIEW));
  let i = 0;
  while (i < list.length) {
    const o = list[i];
    const type = o && o.output_type;
    if (type === 'stream') {
      let text = o.text || '';
      const name = o.name;
      let j = i + 1;
      while (j < list.length && list[j] && list[j].output_type === 'stream' && list[j].name === name) {
        text += list[j].text || '';
        j += 1;
      }
      if (isBlank(text)) { i = j; continue; } // ENV-57c: пустой (пробельный) поток — без пустой рамки
      const pre = document.createElement('pre');
      pre.className = 'stream' + (name === 'stderr' ? ' stderr' : '');
      pre.textContent = text;
      el.appendChild(pre);
      i = j;
      continue;
    }
    if (type === 'error') {
      let head = o.ename || '';
      if (o.evalue) head = head ? (head + ': ' + o.evalue) : o.evalue;
      let body = head;
      for (const line of (o.traceback || [])) body += '\n' + stripAnsi(line);
      if (isBlank(body)) { i += 1; continue; } // ENV-57c: пустая ошибка — без пустой рамки
      const pre = document.createElement('pre');
      pre.className = 'error';
      pre.textContent = body;
      el.appendChild(pre);
      i += 1;
      continue;
    }
    if (type === 'execute_result' || type === 'display_data') {
      const data = o.data || {};
      renderRich(el, data, hasWidget, opts);
    }
    i += 1;
  }
}


// ENV-14: адрес блока выводов ячейки в DOM — patchCellOutputs обновляет его на месте.
function cellOut(box, i) {
  box.setAttribute('data-cell-out', String(i));
  return box;
}

function outputsDiv(cell, opts) {
  const outputs = document.createElement('div');
  outputs.className = 'outputs';
  renderOutputs(outputs, cell.outputs, opts);
  return cellOut(outputs, cell.i);
}

// ENV-06 D.2: <pre class="code hljs"> с <code class="language-python">, запасной путь — текст.
// ENV-02 C.3: в окне ведущего код — <textarea> (подсветка выключена), правка живёт в state.edits.
function codePre(cell, opts) {
  opts = opts || {};
  const src = currentSource(cell, opts.edits);
  if (opts.editable) {
    const ta = document.createElement('textarea');
    ta.className = 'code-edit';
    ta.setAttribute('data-cell', String(cell.i)); // ENV-14: вернуть фокус в ту же ячейку после перерисовки
    ta.value = src;
    ta.spellcheck = false;
    ta.addEventListener('input', () => { if (opts.onEdit) opts.onEdit(cell.i, ta.value); });
    return ta;
  }
  const pre = document.createElement('pre');
  if (window.hljs) {
    pre.className = 'code hljs';
    const code = document.createElement('code');
    code.className = 'language-python';
    try {
      code.innerHTML = window.hljs.highlight(src, { language: 'python', ignoreIllegals: true }).value;
    } catch (e) {
      code.textContent = src;
    }
    pre.appendChild(code);
  } else {
    pre.className = 'code';
    pre.textContent = src;
  }
  return pre;
}

// ENV-06 F.1 (зеркало build.py): слово раздела решения.
function solutionWord(text) {
  let s = (text || '').trim();
  s = s.replace(/^\*+|\*+$/g, '').trim();
  s = s.replace(/^[:.]+|[:.]+$/g, '').trim();
  return /^(решение|эталон|ответ)$/i.test(s);
}

function solutionHeading(text) {
  const first = String(text).split('\n', 1)[0] || '';
  const m = /^\s{0,3}#{1,6}\s+(.+?)\s*$/.exec(first);
  if (!m) return null;
  return solutionWord(m[1]) ? m[1] : null;
}

// ---- группы и решения ----

function groupKind(data, groupId) {
  const gs = data.groups || [];
  for (const g of gs) if (g.id === groupId) return g.kind;
  return 'code';
}

function groupTitle(kind, n, m) {
  const names = { imports: 'Библиотеки', functions: 'Функции', plotting: 'Функции визуализации', code: 'Код' };
  // ENV-57b: сводка — единственная видимая подпись группы, числа согласуются («3 ячейки · 48 строк»).
  return (names[kind] || 'Код') + ' · ' + n + ' ' + pluralRu(n, ['ячейка', 'ячейки', 'ячеек'])
    + ' · ' + m + ' ' + pluralRu(m, ['строка', 'строки', 'строк']);
}

// ENV-57b: подпись сводки одиночной ячейки — «Код · N строк(и/а)» (для ≤ 3 строк без вывода — та же сводка).
function codeTitle(lines) {
  return 'Код · ' + lines + ' ' + pluralRu(lines, ['строка', 'строки', 'строк']);
}

// Число строк показанного исходника (правка ведущего — state.edits — или сохранённый source).
function codeLines(cell, opts) {
  return currentSource(cell, (opts || {}).edits).split('\n').length;
}

function isTemplate(cell) {
  return String((cell && cell.source) || '').indexOf(TEMPLATE_MARK) >= 0;
}

// ENV-57b: свёрнут ли код по умолчанию. В чтении (opts.foldCode — передаёт read.js) закрыт весь код, кроме
// заготовок самостоятельной работы: явное `template` («ВАШ КОД» в практике без разметки ENV-08b — хотя бы в одной
// ячейке группы) видно всегда; .self-block (renderPracticeList передаёт foldCode: false) и код ведущего/аудитории —
// по прежнему правилу: длинный (> LONG_CODE_LINES) и явный `collapse`.
function codeFoldedDefault(cell, lines, opts, template) {
  if (template) return false;
  if (cell.code === 'collapse') return true;
  if (opts.foldCode) return true;
  return lines > LONG_CODE_LINES;
}

// ENV-57b: нативный <details> свёрнутого кода (ENV-176): код остаётся в DOM (Ctrl+F находит и раскрывает
// его — Chromium ≥ 97, Firefox ≥ 139), скрыт закрытым details, а не display: none. Раскрытие — клик по
// сводке; клавиатура нативная: Tab до summary, Enter/Space. Состояние — как раньше (ENV-06 H, reveal[key]):
// `open = reveal[key] ?? !folded`, событие toggle после клика/клавиши по сводке → onToggle.
function codeDetails(title, key, folded, opts) {
  const det = document.createElement('details');
  det.className = 'code-block';
  const sum = document.createElement('summary');
  sum.className = 'code-toggle';
  sum.textContent = title;
  det.appendChild(sum);
  const reveal = opts.reveal || {};
  det.open = reveal[key] !== undefined ? !!reveal[key] : !folded;
  if (opts.onToggle) {
    // Первичная установка open (блок раскрыт по умолчанию) приходит тем же событием toggle — дефолт в reveal
    // не пишем. Маркер пользователя — click по сводке (клавиатурные Enter/Space дают тот же синтетический click):
    // Chrome сливает быстрые повторные toggle в одно событие с конечным состоянием, поэтому различать
    // «первичное» и «пользовательское» по значению open нельзя — потерялось бы, например, Enter+Space подряд.
    let userToggle = false;
    det.addEventListener('click', (ev) => {
      const t = ev.target;
      if (t && t.closest && t.closest('summary')) userToggle = true;
    });
    det.addEventListener('toggle', () => {
      if (!userToggle) return;
      userToggle = false;
      opts.onToggle(key, det.open);
    });
  }
  return det;
}

function renderGroupBlock(el, data, cells, opts) {
  const first = cells[0];
  const groupId = data.cells[first].group;
  const kind = groupKind(data, groupId);
  const m = cells.reduce((s, idx) => s + codeLines(data.cells[idx], opts), 0);
  const groupDiv = document.createElement('div');
  groupDiv.className = 'code-group';
  groupDiv.setAttribute('data-group', groupId);
  if (opts.id) groupDiv.id = opts.id;
  // ENV-57b: группа — один <details> на все ячейки (ENV-176), состояние — reveal по первой ячейке;
  // заготовка в группе («ВАШ КОД» хотя бы в одной ячейке) не сворачивается.
  const template = cells.some((idx) => isTemplate(data.cells[idx]));
  const det = codeDetails(groupTitle(kind, cells.length, m), String(first),
    codeFoldedDefault(data.cells[first], m, opts, template), opts);
  for (const idx of cells) det.appendChild(codePre(data.cells[idx], opts));
  groupDiv.appendChild(det);
  // Вывод всегда виден: пометки интерактива (ENV-13) и выводы ячеек — за <details>, вне его, по порядку.
  for (const idx of cells) {
    const c = data.cells[idx];
    const mark = interactiveMark(c, opts);  // ENV-13: виджет внутри группы помечаем так же.
    if (mark) groupDiv.appendChild(mark);
    groupDiv.appendChild(outputsFor(c, opts));
  }
  el.appendChild(groupDiv);
}

// ENV-13: маркер интерактива — в выводах ячейки есть виджет (widget-view) или код строит interact().
// ENV-26: чтение статично (readStatic) — только пометка, что интерактив доступен в ноутбуке.
function interactiveMark(cell, opts) {
  if (!isInteractive(cell)) return null;
  const mark = document.createElement('div');
  mark.className = 'interactive-mark';
  mark.textContent = (opts || {}).readStatic
    ? 'Интерактив · доступен в ноутбуке занятия'
    : ((opts || {}).runControls
      ? 'Интерактив · нажмите ▶, чтобы получить виджет'
      : 'Интерактив · виджет появится, когда ведущий запустит код (▶)');
  // L01-04: у ячейки с предрасчитанными кадрами пометка говорит про ползунок, а не про живой виджет.
  if ((opts || {}).readStatic && cell.frames) mark.textContent = 'Интерактив · ползунок переключает кадры';
  return mark;
}

// ENV-14: интерактив без сохранённых выводов (в .ipynb нет widget-view и вообще нет выводов) — до
// запуска карточка с кнопкой запуска вместо пустоты. Кнопка ▶ — только в окне ведущего (ENV-02 §C);
// аудитории достаточно подсказки, что виджет появится после запуска у ведущего. ENV-26: чтение (readStatic)
// без кнопок и подсказок о запуске — только пометка, что интерактив доступен в ноутбуке.
function interactiveCard(cell, opts) {
  const card = document.createElement('div');
  card.className = 'output widget-view widget-stub widget-card';
  card.setAttribute('data-cell', String(cell.i));
  const text = document.createElement('span');
  text.textContent = (opts || {}).readStatic
    ? 'Интерактив: доступен в ноутбуке занятия'
    : ((opts || {}).runControls
      ? 'Интерактив: запустить — виджет появится после исполнения ячейки'
      : 'Интерактив: виджет появится, когда ведущий запустит код (▶)');
  card.appendChild(text);
  if ((opts || {}).runControls) {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'run-button widget-run';
    btn.textContent = '▶ запустить';
    btn.title = 'Запустить интерактив';
    const st = runStateFor(opts, cell.i);
    if (st && st.status === 'running') btn.disabled = true;
    btn.addEventListener('click', () => { if (opts.onRun) opts.onRun(cell.i); });
    card.appendChild(btn);
  }
  return card;
}

function pluralRu(n, forms) {
  const m10 = n % 10;
  const m100 = n % 100;
  if (m10 === 1 && m100 !== 11) return forms[0];
  if (m10 >= 2 && m10 <= 4 && (m100 < 12 || m100 > 14)) return forms[1];
  return forms[2];
}

function solutionDetails(cellIndex, reveal, onToggle) {
  const det = document.createElement('details');
  det.className = 'solution';
  const sum = document.createElement('summary');
  sum.textContent = 'Решение';
  det.appendChild(sum);
  const key = String(cellIndex);
  if (reveal && reveal[key] !== undefined) det.open = !!reveal[key];
  if (onToggle) det.addEventListener('toggle', () => onToggle(key, det.open));
  return det;
}

function appendSolutionCell(det, cell, opts) {
  if (cell.type === 'code') {
    det.appendChild(codePre(cell, opts));
    det.appendChild(outputsFor(cell, opts));
  } else if (cell.type === 'markdown') {
    let src = cell.source;
    if (solutionHeading(src)) {
      src = stripLeadingHeading(src);
      if (!src.trim()) return; // ячейка — только заголовок раздела, её заменяет summary.
    }
    const box = document.createElement('div');
    box.className = 'markdown';
    renderMarkdown(box, src, mediaContext(cell, opts));
    det.appendChild(box);
  }
}

function renderSolutionBlock(el, data, cells, opts) {
  const det = solutionDetails(cells[0], opts.reveal, opts.onToggle);
  if (opts.id) det.id = opts.id;
  for (const idx of cells) appendSolutionCell(det, data.cells[idx], opts);
  el.appendChild(det);
}

// ---- ENV-08b: практики — тот же режим чтения, но самостоятельная работа подсвечена, решение скрыто ----
// Решение заказчика (2026-12-11): у практики визуально подсветить блоки, требующие самостоятельного
// решения, и скрыть предлагаемое решение целиком — не только код, но и графики и объяснения, чтобы не
// было подсказок. Логика включается только передачей opts.practice (его передаёт чтение практики по
// lesson.practice манифеста); лекция и окна ведущего/аудитории его не передают и рисуются как раньше.
// Роли ячеек — из metadata.practice ноутбука (specs/ENV-08.md §B).

// Целевое решение точки — то, что вырезано из student-версии (ENV-27): роли solution/check/discussion.
// Тег `solution` — та же роль решения. Решение скрыто целиком, вместе с кодом, выводами и текстом.
const PRACTICE_SOLUTION_ROLES = ['solution', 'check', 'discussion'];

export function practiceSolutionCell(cell) {
  return !!cell && (PRACTICE_SOLUTION_ROLES.indexOf(cell.prole) >= 0 || !!cell.solution);
}

// Самостоятельная работа — ячейки фазы-точки (checkpoints — id фаз kind=checkpoint из манифеста),
// кроме решения: условие задачи, заготовка с «ВАШ КОД» и открыватель точки.
function practiceSelfCell(cell, practice) {
  return !!cell && !practiceSolutionCell(cell) && practice.checkpoints.indexOf(cell.phase) >= 0;
}

// Скрытый блок решения: подряд идущие ячейки решения — один <details> с контролом «Показать решение»
// и подписью-предупреждением. Содержимое строится при первом раскрытии: до него в DOM нет ни кода,
// ни текста решения, ни адресов его картинок — подсказок нет даже в вёрстке. Раскрытие сохраняется
// через общий reveal (ключ — индекс первой ячейки), поэтому переживает смену темы.
function renderPracticeSolution(el, data, cells, opts) {
  const key = String(cells[0]);
  const det = document.createElement('details');
  det.className = 'solution practice-solution';
  det.setAttribute('data-cells', cells.join(','));
  const sum = document.createElement('summary');
  const toggle = document.createElement('span');
  toggle.className = 'solution-toggle';
  const note = document.createElement('span');
  note.className = 'solution-note';
  note.textContent = 'решение скрыто — откройте, когда закончите';
  sum.appendChild(toggle);
  sum.appendChild(note);
  const body = document.createElement('div');
  body.className = 'solution-body';
  let built = false;
  const build = () => {
    if (built) return;
    built = true;
    for (const idx of cells) appendSolutionCell(body, data.cells[idx], opts);
  };
  const refresh = () => { toggle.textContent = det.open ? 'Скрыть решение' : 'Показать решение'; };
  // Клик по summary приходит до переключения details: раскрытие не показывает пустоту.
  sum.addEventListener('click', build);
  det.addEventListener('toggle', () => {
    if (det.open) build(); // открыли не кликом (скрипт, toggle()) — строим здесь
    refresh();
    if (opts.onToggle) opts.onToggle(key, det.open);
  });
  if (opts.reveal && opts.reveal[key] !== undefined) det.open = !!opts.reveal[key];
  if (det.open) build(); // было раскрыто раньше (reveal) — строим сразу
  refresh();
  if (opts.id) det.id = opts.id;
  det.appendChild(sum);
  det.appendChild(body);
  el.appendChild(det);
}

// Ячейки без решений подряд: соседние code-ячейки одной группы — блок группы, как в лекции; прочие —
// по одной. Группа не пересекает границы блока: группа сборки может соединить ячейку задания с ячейкой
// решения (П5: g2 = заготовка + проверка), тогда в практике она делится по виду ячеек.
function renderPlainRun(el, data, cells, opts) {
  let pos = 0;
  while (pos < cells.length) {
    const i = cells[pos];
    const cell = data.cells[i];
    if (cell.group) {
      let j = pos;
      const block = [];
      while (j < cells.length && data.cells[cells[j]].group === cell.group) { block.push(cells[j]); j += 1; }
      if (block.length > 1) {
        renderGroupBlock(el, data, block, Object.assign({}, opts, { id: opts.idFor ? opts.idFor(i) : undefined }));
        pos = j;
        continue;
      }
    }
    renderCell(el, cell, Object.assign({}, opts, {
      stripHeading: i === opts.titleCell,
      id: opts.idFor ? opts.idFor(i) : undefined,
    }));
    pos += 1;
  }
}

// Практика: порядок ячеек делится на блоки по виду — решение (скрыто), самостоятельная работа
// (подсвечена полосой и меткой «Решите сами») и прочее (как в лекции).
function renderPracticeList(container, data, indices, opts) {
  const practice = opts.practice;
  const kindOf = (cell) => (practiceSolutionCell(cell) ? 'solution'
    : (practiceSelfCell(cell, practice) ? 'self' : 'plain'));
  let pos = 0;
  while (pos < indices.length) {
    const kind = kindOf(data.cells[indices[pos]]);
    const block = [];
    let j = pos;
    while (j < indices.length && kindOf(data.cells[indices[j]]) === kind) { block.push(indices[j]); j += 1; }
    if (kind === 'solution') {
      renderPracticeSolution(container, data, block,
        Object.assign({}, opts, { id: opts.idFor ? opts.idFor(block[0]) : undefined }));
    } else if (kind === 'self') {
      const box = document.createElement('section');
      box.className = 'self-block';
      box.setAttribute('data-phase', data.cells[block[0]].phase || '');
      const label = document.createElement('div');
      label.className = 'self-label';
      label.textContent = 'Решите сами';
      box.appendChild(label);
      // ENV-57b: заготовки «Решите сами» — код виден (foldCode: false; длинные — по прежнему правилу).
      renderPlainRun(box, data, block, Object.assign({}, opts, { foldCode: false }));
      container.appendChild(box);
    } else {
      renderPlainRun(container, data, block, opts);
    }
    pos = j;
  }
}

// ENV-06 H: явные <details> из markdown — k-й в ячейке i → ключ «i.k».
function attachDetailsReveal(root, cellIndex, reveal, onToggle) {
  const details = root.querySelectorAll('details');
  details.forEach((det, k) => {
    const key = cellIndex + '.' + k;
    if (reveal && reveal[key] !== undefined) det.open = !!reveal[key];
    if (onToggle) det.addEventListener('toggle', () => onToggle(key, det.open));
  });
}

// ---- ячейки ----

function runStateFor(opts, i) {
  const m = opts.runStates || {};
  return m[i] || null;
}

function liveFor(opts, i) {
  const m = opts.liveOutputs || {};
  return m[i] || [];
}

// ENV-02 C: панель запуска одной code-ячейки (только ведущий). exec_blocked — плашка вместо ▶.
function runToolbar(cell, opts) {
  const bar = document.createElement('div');
  bar.className = 'run-bar';
  const st = runStateFor(opts, cell.i);
  if (cell.exec_blocked) {
    const badge = document.createElement('span');
    badge.className = 'run-blocked';
    badge.textContent = 'сеть отключена: установка пакетов заблокирована';
    bar.appendChild(badge);
    return bar;
  }
  const btn = document.createElement('button');
  btn.type = 'button';
  btn.className = 'run-button';
  btn.textContent = '▶';
  btn.title = 'Выполнить ячейку';
  if (st && st.status === 'running') btn.disabled = true;
  btn.addEventListener('click', () => { if (opts.onRun) opts.onRun(cell.i); });
  bar.appendChild(btn);
  if (st && st.n !== null && st.n !== undefined) {
    const n = document.createElement('span');
    n.className = 'run-count';
    n.textContent = '[' + st.n + ']';
    bar.appendChild(n);
  }
  if (st && st.status === 'running') {
    const sp = document.createElement('span');
    sp.className = 'run-spinner';
    sp.textContent = 'исполняется…';
    bar.appendChild(sp);
  }
  if (st && st.status === 'error') {
    const rb = document.createElement('button');
    rb.type = 'button';
    rb.className = 'run-restart';
    rb.textContent = '⟳ перезапустить ядро';
    rb.addEventListener('click', () => { if (opts.onRestart) opts.onRestart(); });
    bar.appendChild(rb);
  }
  return bar;
}

// L01-04: предрасчитанные кадры демо (cell.frames из env/frames/<slug>/manifest.json). Только чтение:
// ползунок переключает картинку и подпись значения мгновенно, без ядра и без сети (data:image/png).
function framesPanel(cell) {
  const f = cell.frames;
  const box = document.createElement('div');
  box.className = 'frames-panel output';
  const head = document.createElement('div');
  head.className = 'frames-head';
  const caption = document.createElement('label');
  caption.className = 'frames-caption';
  caption.appendChild(document.createTextNode(f.label + ': '));
  const valueEl = document.createElement('span');
  valueEl.className = 'frames-value';
  caption.appendChild(valueEl);
  const input = document.createElement('input');
  input.type = 'range';
  input.min = '0';
  input.max = String(f.values.length - 1);
  input.step = '1';
  input.setAttribute('aria-label', f.label);
  let idx = Math.max(0, f.values.indexOf(f.default));
  input.value = String(idx);
  head.appendChild(caption);
  head.appendChild(input);
  box.appendChild(head);
  const fig = document.createElement('figure');
  fig.className = 'figure frames-figure';
  const img = document.createElement('img');
  img.alt = f.label + ': ' + f.values[idx];
  img.src = f.images[idx];
  markFigureByLoad(fig, img);
  fig.appendChild(img);
  box.appendChild(fig);
  const meta = document.createElement('div');
  meta.className = 'frames-fixed';
  meta.textContent = (f.fixed || []).map((x) => x.name + ' = ' + x.value).join(', ')
    + ' — зафиксировано при сборке';
  box.appendChild(meta);
  const show = (i) => {
    const k = Math.min(f.values.length - 1, Math.max(0, i));
    img.src = f.images[k];
    img.alt = f.label + ': ' + f.values[k];
    valueEl.textContent = String(f.values[k]);
  };
  valueEl.textContent = String(f.values[idx]);
  const onInput = () => { idx = Number(input.value) || 0; show(idx); };
  input.addEventListener('input', onInput);
  input.addEventListener('change', onInput);
  return box;
}

// Вывод ячейки: до запуска — сохранённый; после — только новый с пометкой «исполнено сейчас · ЧЧ:ММ».
function outputsFor(cell, opts) {
  if (cell.frames && opts && opts.readStatic) return cellOut(framesPanel(cell), cell.i);
  const st = runStateFor(opts, cell.i);
  if (st && (st.status === 'done' || st.status === 'error')) {
    const box = document.createElement('div');
    box.className = 'outputs live';
    const mark = document.createElement('div');
    mark.className = 'run-mark';
    mark.textContent = 'исполнено сейчас · ' + (st.at || '');
    box.appendChild(mark);
    renderOutputs(box, liveFor(opts, cell.i), Object.assign({}, opts, { cellIndex: cell.i }));
    return cellOut(box, cell.i);
  }
  if (st && st.status === 'running') {
    const box = document.createElement('div');
    box.className = 'outputs live';
    const mark = document.createElement('div');
    mark.className = 'run-mark';
    mark.textContent = 'исполняется…';
    box.appendChild(mark);
    return cellOut(box, cell.i);
  }
  if (isInteractive(cell) && !(cell.outputs && cell.outputs.length)) return cellOut(interactiveCard(cell, opts), cell.i);
  return outputsDiv(cell, Object.assign({}, opts, { cellIndex: cell.i }));
}

// ENV-14: пересчёт interact (движение ползунка) — на место обновляются только выводы ячейки, сцена не
// перерисовывается: живой виджет остаётся тем же узлом DOM, фокус на ползунке и начатое перетаскивание
// сохраняются (после полной перерисовки фокус терялся, и следующая стрелка листала слайд вместо ползунка).
// Всё, кроме живых виджетов, заменяется так же, как при полной перерисовке. Возвращает true, когда выводы
// ячейки показаны на экране.
export function patchCellOutputs(root, cell, opts) {
  if (!root || !cell) return false;
  const old = root.querySelector('[data-cell-out="' + cell.i + '"]');
  if (!old) return false;
  const keep = Array.from(old.children).filter((ch) => ch.classList.contains('widget-view')
    && !ch.classList.contains('widget-stub'));
  const fresh = outputsFor(cell, Object.assign({}, opts, {
    // живой виджет не создаётся и не переносится: на его месте метка с номером модели
    displayWidget: (id, el) => { el.setAttribute('data-widget-model', id); },
  }));
  old.className = fresh.className;
  for (const node of Array.from(old.childNodes)) {
    if (keep.indexOf(node) === -1) old.removeChild(node);
  }
  let k = 0;
  const pending = [];
  for (const node of Array.from(fresh.childNodes)) {
    if (node.nodeType === 1 && node.hasAttribute('data-widget-model')) {
      if (k < keep.length) { k += 1; continue; } // живой виджет уже стоит на этом месте
      pending.push(node); // вида ещё нет — контейнер для него
    }
    old.insertBefore(node, keep[k] || null);
  }
  for (const extra of keep.slice(k)) extra.remove(); // живых узлов больше, чем виджетов в выводах
  for (const node of pending) {
    if (opts && opts.displayWidget) opts.displayWidget(node.getAttribute('data-widget-model'), node, cell.i);
  }
  return true;
}

function renderCode(el, cell, opts) {
  opts = opts || {};
  if (isInteractive(cell)) {
    // ENV-13: виджет в выводах или вызов interact() в коде — помечаем ячейку.
    el.classList.add('cell-interactive');
    el.appendChild(interactiveMark(cell, opts));
  }
  const code = codePre(cell, opts);
  const outputs = outputsFor(cell, opts);
  if (opts.runControls) el.appendChild(runToolbar(cell, opts));
  if (cell.code === 'hide') {
    el.appendChild(outputs);
    return;
  }
  // ENV-57b: show/collapse — один нативный <details class="code-block"> со сводкой «Код · N строк» (ENV-176);
  // код в DOM, в чтении закрыт по умолчанию (foldCode), вывод всегда виден — стоит за <details>.
  const lines = codeLines(cell, opts);
  const det = codeDetails(codeTitle(lines), String(cell.i), codeFoldedDefault(cell, lines, opts, isTemplate(cell)), opts);
  det.appendChild(code);
  el.appendChild(det);
  el.appendChild(outputs);
}

// Контекст медиа markdown-ячейки (ENV-13): база путей + ссылки этой ячейки.
function mediaContext(cell, opts) {
  opts = opts || {};
  return { base: opts.mediaBase || '', links: cell.links || null };
}

export function renderCell(el, cell, opts) {
  opts = opts || {};
  if (cell.solution) {
    // ENV-06 F/ENV-22: ветка решения — раньше разбора по типу.
    const det = solutionDetails(cell.i, opts.reveal, opts.onToggle);
    appendSolutionCell(det, cell, opts);
    el.appendChild(det);
    return;
  }
  let src = cell.source;
  const box = document.createElement('div');
  box.className = 'cell cell-' + (cell.type || 'unknown');
  box.setAttribute('data-cell', String(cell.i)); // ENV-14: номер ячейки в DOM — адресация вида «ячейка 60»
  if (cell.slide !== undefined && cell.slide !== null) box.dataset.slide = String(cell.slide); // ENV-51: хук границы слайда
  if (opts.id) box.id = opts.id;
  if (cell.type === 'markdown') {
    if (opts.stripHeading) {
      src = stripLeadingHeading(cell.source);
      if (!src.trim()) return; // ячейка — только заголовок, уже показанный как slide.title.
    }
    renderMarkdown(box, src, mediaContext(cell, opts));
    attachDetailsReveal(box, cell.i, opts.reveal, opts.onToggle);
  } else if (cell.type === 'code') {
    renderCode(box, cell, opts);
  }
  el.appendChild(box);
}

// Индекс первой markdown-ячейки слайда с ATX-заголовком — источник slide.title.
export function firstTitleCell(data, slide) {
  for (const i of slide.cells) {
    const cell = data.cells[i];
    if (cell && cell.type === 'markdown' && atxHeading(cell.source) !== null) return i;
  }
  return -1;
}

// Порядок ячеек (список индексов) → контент: группы, решения, одиночные ячейки.
export function renderCellList(container, data, indices, opts) {
  opts = opts || {};
  const reveal = opts.reveal || {};
  const onToggle = opts.onToggle || null;
  const titleCell = opts.titleCell;
  const idFor = opts.idFor || null;
  const run = {
    runStates: opts.runStates, liveOutputs: opts.liveOutputs,
    onRun: opts.onRun, onRestart: opts.onRestart,
    runControls: opts.runControls, editable: opts.editable,
    readStatic: opts.readStatic,
    foldCode: opts.foldCode, // ENV-57b: чтение сворачивает весь код; у ведущего/аудитории не задано
    edits: opts.edits, onEdit: opts.onEdit,
    displayWidget: opts.displayWidget, hasWidgetModel: opts.hasWidgetModel, live: opts.live,
    mediaBase: data.asset_base,
  };
  // ENV-08b: практика — свои блоки (скрытое решение, подсвеченная самостоятельная работа).
  if (opts.practice) {
    renderPracticeList(container, data, indices,
      Object.assign({}, run, { reveal, onToggle, idFor, titleCell, practice: opts.practice }));
    // L01-03: обёртка .li-scroll нужна только там, где действует правило
    // `.read .markdown li > .li-scroll`; в презентере/аудитории/слайдах (`renderSlideCells`,
    // `nextBox`) DOM остаётся как до L01-03 — инертная inline-обёртка сдвигала строку в `#stage` на 1 px.
    if (container.closest('.read')) {
      wrapListScroll(container);
    }
    return;
  }
  let pos = 0;
  while (pos < indices.length) {
    const i = indices[pos];
    const cell = data.cells[i];
    if (!cell) { pos += 1; continue; }
    if (cell.solution) {
      let j = pos;
      const block = [];
      while (j < indices.length) {
        const c = data.cells[indices[j]];
        if (!c || !c.solution) break;
        block.push(indices[j]);
        j += 1;
      }
      renderSolutionBlock(container, data, block, Object.assign({}, run, { reveal, onToggle, id: idFor ? idFor(i) : undefined }));
      pos = j;
      continue;
    }
    if (cell.group) {
      let j = pos;
      const block = [];
      while (j < indices.length) {
        const c = data.cells[indices[j]];
        if (!c || c.group !== cell.group) break;
        block.push(indices[j]);
        j += 1;
      }
      renderGroupBlock(container, data, block, Object.assign({}, run, { reveal, onToggle, id: idFor ? idFor(i) : undefined }));
      pos = j;
      continue;
    }
    renderCell(container, cell, Object.assign({}, run, {
      reveal, onToggle,
      stripHeading: i === titleCell,
      id: idFor ? idFor(i) : undefined,
    }));
    pos += 1;
  }
  // L01-03: li-scroll только в контейнере чтения (то же условие для обычной ветки).
  if (container.closest('.read')) {
    wrapListScroll(container);
  }
}

export function renderSlideCells(container, data, slide, fragment, reveal, onToggle, extra) {
  container.textContent = '';
  if (!slide) return;
  // ENV-13: на слайде есть ячейка с виджетом — класс для пометки в оглавлении/стилях.
  container.classList.toggle('slide-interactive', !!slide.interactive);
  const title = document.createElement('div');
  title.className = 'slide-title';
  renderMarkdownInline(title, slide.title || '');
  container.appendChild(title);
  if (slide.subtitle) {
    // ENV-07: титульный слайд из одного заголовка получает подзаголовок, чтобы не быть пустым.
    const sub = document.createElement('div');
    sub.className = 'slide-subtitle';
    sub.textContent = slide.subtitle;
    container.appendChild(sub);
  }
  // ENV-14: на слайде идёт расчёт (автозапуск или ▶ ведущего) — индикация над контентом, чтобы слайд
  // не выглядел зависшим, пока выводов ещё нет.
  const runStates = (extra && extra.runStates) || {};
  const running = Object.keys(runStates).some((k) => runStates[k] && runStates[k].status === 'running');
  container.classList.toggle('slide-running', running);
  if (running) {
    const chip = document.createElement('div');
    chip.className = 'slide-run-state';
    chip.setAttribute('role', 'status');
    const spin = document.createElement('span');
    spin.className = 'spin';
    spin.setAttribute('aria-hidden', 'true');
    spin.textContent = '◌';
    chip.appendChild(spin);
    chip.appendChild(document.createTextNode('расчёт идёт…'));
    container.appendChild(chip);
  }
  const titleCell = firstTitleCell(data, slide);
  const indices = [];
  let frag = 0;
  for (const i of slide.cells) {
    const cell = data.cells[i];
    if (!cell) continue;
    if (cell.role === 'fragment') {
      if (frag < fragment) indices.push(i);
      frag += 1;
    } else {
      indices.push(i);
    }
  }
  renderCellList(container, data, indices, Object.assign({}, extra || {}, { reveal, onToggle, titleCell }));
}

// Смена prefers-color-scheme → повторный рендер (ENV-06 E.2/G.1).
export function watchScheme(fn) {
  const mq = window.matchMedia('(prefers-color-scheme: dark)');
  if (mq.addEventListener) mq.addEventListener('change', fn);
  else if (mq.addListener) mq.addListener(fn);
}
