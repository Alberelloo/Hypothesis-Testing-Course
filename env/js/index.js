// Главная страница «Лекторий» (ENV-07 → ENV-11, ENV-12, ENV-20, ENV-32): семь модулей в порядке прохождения,
// внутри модуля — явные шаги 1, 2, 3…; занятие — строка без «рамки-карточки»:
// шаг, название, тип·номер·часы и одна строка описания. Название занятия — ссылка на режим чтения
// (read.html#<slug>); режим один, отдельных кнопок открытия нет (решение заказчика, ENV-20).
// Источник порядка — manifest.blocks (собирается env/build.py из PLAN.md §«Порядок прохождения»).
//
// ENV-32 (пожелание заказчика, п. 4–5): списка блоков над «Модуль 1» больше нет — навигацию забирает
// боковое оглавление (nav#toc в index.html): в широком окне sticky колонка слева, в узком — свёрнуто
// в иконку. Ссылка занятия в оглавлении — тот же адрес, что у названия занятия (hrefOf); ссылка модуля —
// якорь раздела. При прокрутке подсвечивается пункт, который сейчас в кадре (scroll-spy). Оформление
// оживлено палитрой темы: мягкий градиент шапки, иллюстрация A/B (локальный SVG, кривые считает код),
// разделитель между модулями.

import { renderMarkdownInline } from './render.js';
import { initTheme } from './theme.js';

// Узкое окно — то же условие, что у @media (max-width: 60rem) в app.css.
const NARROW = '(max-width: 60rem)';
// Линия scroll-spy (px от верха окна): пункт активен, когда его верх поднялся не ниже этой линии.
// Меньше высоты строки занятия, меньше scroll-margin + запаса: после перехода по якорю активен
// ровно тот пункт, к которому перешли, а не следующий.
const SPY_LINE = 96;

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

// Подпись номера в оглавлении: лекции — номер («01»), практики — словом («Практика 1»), как в строке занятия.
function navNumber(l) {
  return l.kind === 'theory' ? lessonNumber(l) : kindLabel(l) + ' ' + lessonNumber(l);
}

// ---------------------------------------------------------------- иллюстрация шапки

// Ордината нормальной плотности с центром mu и разбросом sigma: пик высотой amp над осью y0.
function gaussY(x, mu, sigma, y0, amp) {
  return y0 - amp * Math.exp(-((x - mu) * (x - mu)) / (2 * sigma * sigma));
}

// Заполняет каркас SVG (template#index.html): две кривые A и B с заливкой, средние и точки наблюдений.
// Всё считается здесь — фиксированный сид, рисунок детерминирован; внешних ресурсов нет.
function drawArt(svg) {
  const y0 = 168;      // ось
  const x0 = 20;
  const x1 = 340;
  const amp = 112;     // высота пика
  const sigma = 40;    // разброс
  const step = 4;      // шаг по x
  const curves = [
    { mu: 136, line: 'art-line-a', area: 'art-area-a', mean: 'art-mean-a', label: 'art-label-a', dots: 'art-dots-a' },
    { mu: 204, line: 'art-line-b', area: 'art-area-b', mean: 'art-mean-b', label: 'art-label-b', dots: 'art-dots-b' },
  ];
  let seed = 32;       // фиксированный сид: точки наблюдений одни и те же при каждой загрузке
  const rnd = () => {
    seed = (seed * 1664525 + 1013904223) >>> 0;
    return seed / 4294967296;
  };
  const peak = (y0 - amp).toFixed(1);
  for (const c of curves) {
    let line = '';
    let area = 'M' + x0 + ',' + y0;
    for (let x = x0; x <= x1; x += step) {
      const y = gaussY(x, c.mu, sigma, y0, amp).toFixed(1);
      line += (x === x0 ? 'M' : 'L') + x + ',' + y;
      area += 'L' + x + ',' + y;
    }
    area += 'L' + x1 + ',' + y0 + 'Z';
    svg.querySelector('.' + c.line).setAttribute('d', line);
    svg.querySelector('.' + c.area).setAttribute('d', area);
    const mean = svg.querySelector('.' + c.mean);
    mean.setAttribute('x1', c.mu);
    mean.setAttribute('x2', c.mu);
    mean.setAttribute('y2', peak);
    const label = svg.querySelector('.' + c.label);
    label.setAttribute('x', c.mu);
    label.setAttribute('y', (y0 - amp - 10).toFixed(1));
    let dots = '';
    for (let i = 0; i < 9; i += 1) {
      // Сумма трёх равномерных — примерно симметричный разброс вокруг центра.
      const z = (rnd() + rnd() + rnd() - 1.5) * 1.1;
      const x = (c.mu + z * sigma).toFixed(1);
      const y = (y0 - 6 - rnd() * 14).toFixed(1);
      dots += '<circle cx="' + x + '" cy="' + y + '" r="3.2"/>';
    }
    svg.querySelector('.' + c.dots).innerHTML = dots;
  }
}

// ---------------------------------------------------------------- главная

async function main() {
  initTheme();
  const root = document.getElementById('app');
  const navEl = document.getElementById('toc');
  const btnToc = document.getElementById('btn-toc');
  const manifest = await (await fetch('manifest.json')).json();
  const bySlug = {};
  for (const l of manifest.lessons || []) bySlug[l.slug] = l;

  // Шапка: название, подзаголовок и иллюстрация на мягком градиенте палитры темы.
  const hero = document.createElement('header');
  hero.className = 'home-hero';
  const copy = document.createElement('div');
  copy.className = 'hero-copy';
  const h1 = document.createElement('h1');
  h1.textContent = manifest.product || 'Лекторий';
  copy.appendChild(h1);
  const lede = document.createElement('p');
  lede.className = 'lede';
  lede.textContent = 'Дизайн и анализ экспериментов — маршрут из модулей, по порядку прохождения.';
  copy.appendChild(lede);
  hero.appendChild(copy);
  const tpl = document.getElementById('tpl-home-art');
  if (tpl && tpl.content.firstElementChild) {
    const artWrap = document.createElement('div');
    artWrap.className = 'hero-art';
    const art = tpl.content.firstElementChild.cloneNode(true);
    drawArt(art);
    artWrap.appendChild(art);
    hero.appendChild(artWrap);
  }
  root.appendChild(hero);

  const blocks = (manifest.blocks && manifest.blocks.length)
    ? manifest.blocks
    : [{ id: null, title: '', slugs: (manifest.lessons || []).map((l) => l.slug) }];

  // Адрес чтения занятия — ровно тот, что у названия занятия в строке (тот же относительный вид);
  // оглавление его повторяет, а не собирает заново.
  const hrefOf = {};

  blocks.forEach((block, bi) => {
    const section = document.createElement('section');
    section.className = 'module';
    if (block.id) section.id = block.id.toLowerCase();

    if (block.title) {
      const h2 = document.createElement('h2');
      h2.className = 'module-title';
      const kicker = document.createElement('span');
      kicker.className = 'module-kicker';
      kicker.textContent = 'Модуль ' + moduleNumber(block.id);
      const name = document.createElement('span');
      name.className = 'module-name';
      name.textContent = block.title;
      h2.appendChild(kicker);
      h2.appendChild(name);
      section.appendChild(h2);
    }

    const list = document.createElement('ol');
    list.className = 'lesson-list';
    (block.slugs || []).forEach((slug, idx) => {
      const l = bySlug[slug];
      if (!l) return;

      const item = document.createElement('li');
      item.className = 'lesson-row';
      item.id = l.slug;                         // дип-ссылка главной: index.html#<slug>
      item.setAttribute('data-kind', l.kind);   // бейдж шага практики — вторым акцентом палитры

      const step = document.createElement('span');
      step.className = 'lesson-step';
      step.textContent = String(idx + 1);
      step.setAttribute('aria-hidden', 'true');

      const main = document.createElement('div');
      main.className = 'lesson-main';

      const title = document.createElement('a');
      title.className = 'lesson-title';
      title.href = 'read.html#' + l.slug;
      title.textContent = l.title;
      hrefOf[l.slug] = title.getAttribute('href');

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

      item.appendChild(step);
      item.appendChild(main);
      list.appendChild(item);
    });
    section.appendChild(list);
    root.appendChild(section);

    // Разделитель между модулями (после последнего не ставится).
    if (bi < blocks.length - 1) {
      const divider = document.createElement('hr');
      divider.className = 'module-divider';
      root.appendChild(divider);
    }
  });

  // ---------------------------------------------------------------- боковое оглавление

  // Точки привязки подсветки в порядке документа: раздел модуля, затем его занятия.
  const spy = [];

  function buildNav() {
    navEl.textContent = '';
    for (const block of blocks) {
      if (!block.id) continue;
      const head = document.createElement('a');
      head.className = 'toc-l0';
      head.href = '#' + block.id.toLowerCase();
      const num = document.createElement('span');
      num.className = 'nav-mod';
      num.textContent = moduleNumber(block.id);
      head.appendChild(num);
      head.appendChild(document.createTextNode(block.short || block.title || ''));
      navEl.appendChild(head);
      spy.push({ el: document.getElementById(block.id.toLowerCase()), link: head });
      (block.slugs || []).forEach((slug) => {
        const l = bySlug[slug];
        if (!l) return;
        const a = document.createElement('a');
        a.className = 'toc-l1';
        a.href = hrefOf[slug];
        a.setAttribute('data-slug', slug);
        const n = document.createElement('span');
        n.className = 'nav-num';
        n.textContent = navNumber(l);
        a.appendChild(n);
        a.appendChild(document.createTextNode(l.title));
        navEl.appendChild(a);
        spy.push({ el: document.getElementById(slug), link: a });
      });
    }
  }

  function keepVisible(link) {
    const l = link.getBoundingClientRect();
    const b = navEl.getBoundingClientRect();
    if (l.top < b.top) navEl.scrollTop -= b.top - l.top;
    else if (l.bottom > b.bottom) navEl.scrollTop += l.bottom - b.bottom;
  }

  // Scroll-spy: активен последний пункт, чей верх поднялся выше линии; активный ровно один.
  function updateActive() {
    if (!spy.length) return;
    let current = null;
    for (const item of spy) {
      if (item.el.getBoundingClientRect().top <= SPY_LINE) current = item;
    }
    // Внизу страницы последний пункт мог не дойти до линии — там активен он.
    if (window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 2) {
      current = spy[spy.length - 1];
    }
    for (const item of spy) {
      const on = item === current;
      item.link.classList.toggle('current', on);
      if (on) item.link.setAttribute('aria-current', 'true');
      else item.link.removeAttribute('aria-current');
    }
    if (current) keepVisible(current.link);
  }

  let raf = null;
  function onScroll() {
    if (raf) return;
    raf = requestAnimationFrame(() => {
      raf = null;
      updateActive();
    });
  }

  // Узкое окно: оглавление — выезжающая панель за иконкой; закрытую панель исключаем из фокуса (inert).
  const narrow = window.matchMedia ? window.matchMedia(NARROW) : { matches: false };
  const backdrop = document.createElement('div');
  backdrop.className = 'home-backdrop';
  backdrop.hidden = true;
  document.body.appendChild(backdrop);
  let drawerOpen = false;

  function applyLayout() {
    const open = narrow.matches && drawerOpen;
    navEl.classList.toggle('open', open);
    navEl.inert = narrow.matches && !open;
    backdrop.hidden = !open;
    btnToc.setAttribute('aria-expanded', String(open));
  }

  function setDrawer(open) {
    drawerOpen = open;
    applyLayout();
  }

  btnToc.addEventListener('click', () => setDrawer(!drawerOpen));
  backdrop.addEventListener('click', () => setDrawer(false));
  document.addEventListener('keydown', (ev) => {
    if (ev.key === 'Escape' && narrow.matches && drawerOpen) {
      setDrawer(false);
      btnToc.focus();
    }
  });
  // Выбрали пункт в узком окне — панель уходит, открывается раздел (или занятие).
  navEl.addEventListener('click', () => {
    if (narrow.matches && drawerOpen) setDrawer(false);
  });
  if (narrow.addEventListener) narrow.addEventListener('change', () => setDrawer(false));
  else if (narrow.addListener) narrow.addListener(() => setDrawer(false));

  buildNav();
  applyLayout();

  // Дип-ссылка (#m5, #l12): контент строит скрипт, поэтому к якорю переходим после сборки.
  const target = location.hash.length > 1 ? document.getElementById(location.hash.slice(1)) : null;
  if (target) target.scrollIntoView({ behavior: 'instant', block: 'start' });
  updateActive();
  window.addEventListener('scroll', onScroll, { passive: true });
  window.addEventListener('resize', onScroll, { passive: true });
}

main();
