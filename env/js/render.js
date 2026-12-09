// Рендер ячеек и выводов (specs/ENV-01.md §D + правки ENV-05).
// Среда ничего не вычисляет — только показывает. Глобалы загружены классическими
// <script> (UMD): window.markdownit, window.katex, window.Plotly.

const WIDGET_VIEW = 'application/vnd.jupyter.widget-view+json';
const PLOTLY = 'application/vnd.plotly.v1+json';
// ENV-05 п.1: код длиннее этого числа строк свёрнут по умолчанию, короткий — показан.
const LONG_CODE_LINES = 15;

function escapeHtml(s) {
  return String(s)
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
}

function stripAnsi(s) {
  return String(s).replace(/\u001b\[[0-9;?]*[A-Za-z]/g, '');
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

// ---- markdown-it + KaTeX ----

function mathInline(state, silent) {
  const src = state.src;
  const start = state.pos;
  if (src.charCodeAt(start) !== 0x24 /* $ */) return false;
  if (src.charCodeAt(start + 1) === 0x24) return false; // $$ — блок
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
      return window.katex.renderToString(tokens[idx].content, { throwOnError: false, displayMode: false });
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
// markdown-it с html:true не разбирает inline-разметку внутри HTML-блоков (например,
// <summary>Переход к $B(t)$</summary>), поэтому проходим по текстовым узлам готового DOM
// и дорисовываем оставшиеся долларовые формулы. KaTeX-вывод не содержит `$`, двойного
// разбора нет. Узлы внутри <code>/<pre>/<script>/<style> и внутри .katex не трогаем.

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

export function renderMarkdown(el, text) {
  const node = document.createElement('div');
  node.className = 'markdown';
  node.innerHTML = md().render(text || '');
  renderMathInElement(node);
  el.appendChild(node);
}

// Inline-markdown (без блочных правил): заголовок слайда не должен превращаться
// в список (`06. …` → <ol start="6">) — используем renderInline.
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

let _plotlyLoading = false;
let _plotlyQueue = [];
function loadPlotly(cb) {
  if (window.Plotly) { cb(); return; }
  _plotlyQueue.push(cb);
  if (_plotlyLoading) return;
  _plotlyLoading = true;
  const s = document.createElement('script');
  s.src = 'vendor/plotly/plotly.min.js';
  s.onload = () => { const q = _plotlyQueue; _plotlyQueue = []; q.forEach((f) => f()); };
  document.head.appendChild(s);
}

function renderPlotly(el, value) {
  let spec = value;
  if (typeof value === 'string') {
    try { spec = JSON.parse(value); } catch (e) { spec = null; }
  }
  const div = document.createElement('div');
  div.className = 'plotly';
  el.appendChild(div);
  loadPlotly(() => {
    try {
      window.Plotly.newPlot(div, (spec && spec.data) || [], (spec && spec.layout) || {},
        { staticPlot: true, responsive: true });
    } catch (e) {
      div.textContent = 'График не отобразился: ' + e.message;
    }
  });
}

function renderHtml(el, html) {
  const iframe = document.createElement('iframe');
  iframe.className = 'html-output';
  iframe.setAttribute('sandbox', 'allow-same-origin');
  iframe.setAttribute('title', 'Вывод');
  iframe.srcdoc = html;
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

// Табличный text/plain (строки, выровненные пробелами) рендерим без переносов (ENV-05 п.6).
function looksLikeTable(text) {
  const lines = String(text).split('\n');
  if (lines.length < 2) return false;
  let spaced = 0;
  for (const l of lines) {
    if (/^\s{2,}\S/.test(l) || /\S {2,}\S/.test(l)) spaced += 1;
  }
  return spaced >= 2;
}

function renderRich(el, data, suppressText) {
  const mime = pickMime(data);
  if (!mime) return;
  if (mime === WIDGET_VIEW) {
    const d = document.createElement('div');
    d.className = 'output widget-view';
    d.textContent = 'Виджет доступен при исполнении';
    el.appendChild(d);
  } else if (mime === PLOTLY) {
    renderPlotly(el, data[mime]);
  } else if (mime === 'text/html') {
    renderHtml(el, data[mime]);
  } else if (mime === 'image/png') {
    const img = document.createElement('img');
    img.alt = '';
    img.src = 'data:image/png;base64,' + data[mime];
    el.appendChild(img);
  } else if (mime === 'text/plain') {
    if (suppressText) return; // ENV-05 п.5: рядом с widget-view text/plain не показывать.
    const pre = document.createElement('pre');
    pre.className = 'output' + (looksLikeTable(data[mime]) ? ' table' : '');
    pre.textContent = data[mime];
    el.appendChild(pre);
  } else {
    const note = document.createElement('div');
    note.className = 'output';
    note.textContent = 'Тип ' + mime + ' без исполнения не отображается';
    el.appendChild(note);
    if (data['text/plain'] && !suppressText) {
      const pre = document.createElement('pre');
      pre.className = 'output';
      pre.textContent = data['text/plain'];
      el.appendChild(pre);
    }
  }
}

export function renderOutputs(el, outputs) {
  const list = outputs || [];
  // Если в выводах ячейки есть widget-view, text/plain (repr функции/виджета) не показываем.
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
      const pre = document.createElement('pre');
      pre.className = 'stream' + (name === 'stderr' ? ' stderr' : '');
      pre.textContent = text;
      el.appendChild(pre);
      i = j;
      continue;
    }
    if (type === 'error') {
      const pre = document.createElement('pre');
      pre.className = 'error';
      let head = o.ename || '';
      if (o.evalue) head = head ? (head + ': ' + o.evalue) : o.evalue;
      pre.textContent = head;
      for (const line of (o.traceback || [])) pre.textContent += '\n' + stripAnsi(line);
      el.appendChild(pre);
      i += 1;
      continue;
    }
    if (type === 'execute_result' || type === 'display_data') {
      renderRich(el, o.data || {}, hasWidget);
    }
    i += 1;
  }
}

// ---- ячейки ----

function renderCode(el, cell) {
  const code = document.createElement('pre');
  code.className = 'code';
  code.textContent = cell.source || '';

  const outputs = document.createElement('div');
  outputs.className = 'outputs';
  renderOutputs(outputs, cell.outputs);

  if (cell.solution) {
    const det = document.createElement('details');
    det.className = 'solution';
    const sum = document.createElement('summary');
    sum.textContent = 'Решение';
    det.appendChild(sum);
    det.appendChild(code);
    det.appendChild(outputs);
    el.appendChild(det);
    return;
  }
  if (cell.code === 'hide') {
    el.appendChild(outputs);
    return;
  }
  if (cell.code === 'collapse') {
    const det = document.createElement('details');
    const sum = document.createElement('summary');
    sum.textContent = 'Код';
    det.appendChild(sum);
    det.appendChild(code);
    el.appendChild(det);
    el.appendChild(outputs);
    return;
  }
  // code === 'show': сворачиваемый блок кода (ENV-05 п.1).
  // По умолчанию длинный код свёрнут, короткий показан; кнопка переключает в любом режиме.
  const long = (cell.source || '').split('\n').length > LONG_CODE_LINES;
  const wrap = document.createElement('div');
  wrap.className = 'code-block';
  const btn = document.createElement('button');
  btn.type = 'button';
  btn.className = 'code-toggle';
  let collapsed = long;
  function refresh() {
    wrap.classList.toggle('code-collapsed', collapsed);
    btn.textContent = collapsed ? 'Показать код' : 'Скрыть код';
    btn.setAttribute('aria-expanded', String(!collapsed));
  }
  btn.addEventListener('click', () => { collapsed = !collapsed; refresh(); });
  refresh();
  wrap.appendChild(btn);
  wrap.appendChild(code);
  el.appendChild(wrap);
  el.appendChild(outputs);
}

export function renderCell(el, cell, opts) {
  opts = opts || {};
  let src = cell.source;
  if (cell.type === 'markdown' && opts.stripHeading) {
    src = stripLeadingHeading(cell.source);
    if (!src.trim()) return; // ячейка — только заголовок, уже показанный как slide.title.
  }
  const box = document.createElement('div');
  box.className = 'cell cell-' + (cell.type || 'unknown');
  if (opts.id) box.id = opts.id;
  if (cell.type === 'markdown') {
    renderMarkdown(box, src);
  } else if (cell.type === 'code') {
    renderCode(box, cell);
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

export function renderSlideCells(container, data, slide, fragment) {
  container.textContent = '';
  if (!slide) return;
  const title = document.createElement('div');
  title.className = 'slide-title';
  renderMarkdownInline(title, slide.title || '');
  container.appendChild(title);
  const titleCell = firstTitleCell(data, slide);
  let frag = 0;
  for (const i of slide.cells) {
    const cell = data.cells[i];
    if (!cell) continue;
    if (cell.role === 'fragment') {
      if (frag < fragment) renderCell(container, cell, { stripHeading: i === titleCell });
      frag += 1;
    } else {
      renderCell(container, cell, { stripHeading: i === titleCell });
    }
  }
}
