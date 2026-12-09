// Главная страница «Лектория» (ENV-07 → ENV-11, ENV-12): семь модулей в порядке прохождения,
// внутри модуля — явные шаги 1, 2, 3…; занятие — строка без «рамки-карточки»:
// шаг, название, тип·номер·часы, одна строка описания и действия «Читать»/«Вести».
// Источник порядка — manifest.blocks (собирается env/build.py из PLAN.md §«Порядок прохождения»).

import { renderMarkdownInline } from './render.js';
import { initTheme } from './theme.js';

function fmtHours(h) {
  if (h === null || h === undefined) return '';
  return String(h).replace(/\.0$/, '') + ' ч';
}

function lessonNumber(l) {
  // Номер практики — обычная цифра («Практика 1»), а не код «П1» (ENV-12).
  return l.kind === 'theory' ? String(l.number).padStart(2, '0') : String(l.number);
}

function kindLabel(l) {
  return l.kind === 'theory' ? 'Лекция' : 'Практика';
}

function moduleNumber(id) {
  // «M1» → «1»: подпись «Модуль 1 · Название» без сырого кода блока.
  return String(id).replace(/^M/i, '');
}

function metaLine(l) {
  return kindLabel(l) + ' ' + lessonNumber(l) + ' · ' + fmtHours(l.hours);
}

async function main() {
  initTheme();
  const root = document.getElementById('app');
  const manifest = await (await fetch('manifest.json')).json();
  const bySlug = {};
  for (const l of manifest.lessons || []) bySlug[l.slug] = l;

  const h1 = document.createElement('h1');
  h1.textContent = manifest.product || 'Лекторий';
  root.appendChild(h1);

  const lede = document.createElement('p');
  lede.className = 'lede';
  lede.textContent = 'Дизайн и анализ экспериментов — маршрут из модулей, по порядку прохождения.';
  root.appendChild(lede);

  const blocks = (manifest.blocks && manifest.blocks.length)
    ? manifest.blocks
    : [{ id: null, title: '', slugs: (manifest.lessons || []).map((l) => l.slug) }];

  // Якорная навигация по модулям.
  const nav = document.createElement('nav');
  nav.className = 'module-nav';
  nav.setAttribute('aria-label', 'Модули');
  for (const block of blocks) {
    if (!block.id) continue;
    const a = document.createElement('a');
    a.href = '#' + block.id.toLowerCase();
    a.textContent = block.short || block.title || '';
    nav.appendChild(a);
  }
  root.appendChild(nav);

  for (const block of blocks) {
    const section = document.createElement('section');
    section.className = 'module';
    if (block.id) section.id = block.id.toLowerCase();

    if (block.title) {
      const h2 = document.createElement('h2');
      h2.className = 'module-title';
      h2.textContent = 'Модуль ' + moduleNumber(block.id) + ' · ' + block.title;
      section.appendChild(h2);
    }

    const list = document.createElement('ol');
    list.className = 'lesson-list';
    (block.slugs || []).forEach((slug, idx) => {
      const l = bySlug[slug];
      if (!l) return;

      const item = document.createElement('li');
      item.className = 'lesson-row';

      const step = document.createElement('span');
      step.className = 'lesson-step';
      step.textContent = String(idx + 1);
      step.setAttribute('aria-hidden', 'true');

      const main = document.createElement('div');
      main.className = 'lesson-main';

      const title = document.createElement('div');
      title.className = 'lesson-title';
      title.textContent = l.title;

      const meta = document.createElement('div');
      meta.className = 'lesson-meta';
      meta.textContent = metaLine(l);

      main.appendChild(title);
      main.appendChild(meta);

      if (l.about) {
        const about = document.createElement('div');
        about.className = 'lesson-about';
        renderMarkdownInline(about, l.about);
        main.appendChild(about);
      }

      const actions = document.createElement('div');
      actions.className = 'lesson-actions';
      const read = document.createElement('a');
      read.className = 'lesson-action lesson-action-read';
      read.href = 'read.html#' + l.slug;
      read.textContent = 'Читать';
      const present = document.createElement('a');
      present.className = 'lesson-action lesson-action-present';
      present.href = 'presenter.html#' + l.slug;
      present.textContent = 'Вести';
      actions.appendChild(read);
      actions.appendChild(present);

      item.appendChild(step);
      item.appendChild(main);
      item.appendChild(actions);
      list.appendChild(item);
    });
    section.appendChild(list);
    root.appendChild(section);
  }
}

main();
