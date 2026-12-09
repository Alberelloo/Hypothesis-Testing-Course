// Режим чтения (specs/ENV-01.md §F + ENV-05 п.2): ноутбук прокруткой, паспорт, решения
// свёрнуты, без заметок и skip; боковое оглавление по заголовкам документа (sticky).

import { renderCell, renderMarkdown, renderMarkdownInline } from './render.js';

const TOC_KEY = 'lectorium.toc.v1';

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
  try { return localStorage.getItem(TOC_KEY) !== '0'; } catch (e) { return true; }
}

function applyToc(open) {
  document.body.classList.toggle('toc-hidden', !open);
}

function toggleToc() {
  const open = document.body.classList.contains('toc-hidden');
  applyToc(open);
  try { localStorage.setItem(TOC_KEY, open ? '1' : '0'); } catch (e) { /* ignore */ }
}

function buildToc(data) {
  const el = document.getElementById('toc');
  if (!el) return;
  el.textContent = '';
  const h3 = document.createElement('h3');
  h3.textContent = 'Оглавление';
  el.appendChild(h3);
  for (let i = 0; i < data.cells.length; i += 1) {
    const cell = data.cells[i];
    if (cell.role === 'notes' || cell.role === 'skip') continue;
    if (cell.type !== 'markdown') continue;
    const h = headingOf(cell.source);
    if (!h) continue;
    const a = document.createElement('a');
    a.href = '#cell-' + i;
    if (h.level >= 2) a.className = 'toc-sub';
    renderMarkdownInline(a, h.text);
    a.addEventListener('click', (ev) => {
      ev.preventDefault();
      const target = document.getElementById('cell-' + i);
      if (target) target.scrollIntoView({ behavior: 'smooth', block: 'start' });
    });
    el.appendChild(a);
  }
}

async function main() {
  const s = slug();
  const container = document.getElementById('app');
  container.className = 'read with-toc';

  const manifest = await (await fetch('manifest.json')).json();
  const lesson = (manifest.lessons || []).find((l) => l.slug === s);
  const data = await (await fetch('data/' + s + '.json')).json();

  const h1 = document.createElement('h1');
  h1.textContent = (lesson ? lesson.id + '. ' : '') + (lesson ? lesson.title : s);
  container.appendChild(h1);

  if (lesson && lesson.readme && lesson.readme.passport) {
    const p = document.createElement('div');
    p.className = 'passport';
    renderMarkdown(p, lesson.readme.passport);
    container.appendChild(p);
  }

  for (let i = 0; i < data.cells.length; i += 1) {
    const cell = data.cells[i];
    if (cell.role === 'notes' || cell.role === 'skip') continue;
    renderCell(container, cell, { id: 'cell-' + i });
  }

  buildToc(data);
  applyToc(tocOpen());
  document.getElementById('btn-toc').addEventListener('click', toggleToc);
}

main();
