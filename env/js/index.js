// Главная страница «Лектория» (ENV-07): занятия по блокам и в порядке прохождения.
// Блоки и их состав берутся из manifest.json (blocks — модули M1–M7 из PLAN.md);
// у занятия — номер, название, тип, часы, подпись «о чём» и ссылки «Читать»/«Вести».

import { renderMarkdownInline } from './render.js';

function fmtHours(h) {
  if (h === null || h === undefined) return '';
  return String(h).replace(/\.0$/, '') + ' ч';
}

function lessonNumber(l) {
  return l.kind === 'theory' ? String(l.number).padStart(2, '0') : 'П' + l.number;
}

function kindLabel(l) {
  return l.kind === 'theory' ? 'лекция' : 'практика';
}

async function main() {
  const root = document.getElementById('app');
  const manifest = await (await fetch('manifest.json')).json();
  const bySlug = {};
  for (const l of manifest.lessons || []) bySlug[l.slug] = l;

  const h1 = document.createElement('h1');
  h1.textContent = manifest.product || 'Лекторий';
  root.appendChild(h1);

  const blocks = (manifest.blocks && manifest.blocks.length)
    ? manifest.blocks
    : [{ id: null, title: '', slugs: (manifest.lessons || []).map((l) => l.slug) }];

  for (const block of blocks) {
    if (block.title) {
      const h2 = document.createElement('h2');
      h2.className = 'block-title';
      h2.textContent = block.title;
      root.appendChild(h2);
    }

    const list = document.createElement('ol');
    list.className = 'lesson-list';
    for (const slug of block.slugs || []) {
      const l = bySlug[slug];
      if (!l) continue;

      const item = document.createElement('li');
      item.className = 'lesson-card';

      const head = document.createElement('div');
      head.className = 'lesson-head';

      const num = document.createElement('span');
      num.className = 'num';
      num.textContent = lessonNumber(l);

      const title = document.createElement('span');
      title.className = 'title';
      title.textContent = l.title;

      const meta = document.createElement('span');
      meta.className = 'meta';
      meta.textContent = kindLabel(l) + ' · ' + fmtHours(l.hours);

      head.appendChild(num);
      head.appendChild(title);
      head.appendChild(meta);
      item.appendChild(head);

      if (l.about) {
        const about = document.createElement('div');
        about.className = 'about';
        renderMarkdownInline(about, l.about);
        item.appendChild(about);
      }

      const links = document.createElement('div');
      links.className = 'links';
      const read = document.createElement('a');
      read.href = 'read.html#' + l.slug;
      read.textContent = 'Читать';
      const present = document.createElement('a');
      present.href = 'presenter.html#' + l.slug;
      present.textContent = 'Вести';
      links.appendChild(read);
      links.appendChild(present);
      item.appendChild(links);

      list.appendChild(item);
    }
    root.appendChild(list);
  }
}

main();
