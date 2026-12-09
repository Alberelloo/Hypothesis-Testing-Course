// Режим чтения (specs/ENV-01.md §F): ноутбук прокруткой, паспорт, решения свёрнуты, без заметок и skip.

import { renderCell, renderMarkdown } from './render.js';

function slug() {
  return location.hash.slice(1) || 'l01';
}

async function main() {
  const s = slug();
  const container = document.getElementById('app');
  container.className = 'read';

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

  for (const cell of data.cells) {
    if (cell.role === 'notes' || cell.role === 'skip') continue;
    renderCell(container, cell);
  }
}

main();
