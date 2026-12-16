# GLM-02 — Лекторий: переходы между блоками (аудит и дизайн-решение)

ТЗ: [docs/GLM-QUEUE.md](../docs/GLM-QUEUE.md), раздел GLM-02. База: `autonomous-merged` @ `63a1b26`.
Роль: ARCHITECT-дизайнер, модель `glm-5.4`. Результат: [docs/design/block-transitions.md](../docs/design/block-transitions.md).

Границы соблюдены: созданы `docs/design/block-transitions.md` и этот отчёт; в `docs/GLM-QUEUE.md` — только
строка статуса GLM-02. Не тронуты: `env/**`, `site_build/**`, `tests/**`, `IMPROVEMENT-BACKLOG.md`, лекции
(`git status` до и после — только `build_presentation/` (GLM-01, чужая) и эти три файла).

## 1. Что сделано

1. Прочитаны `CLAUDE.md`, ТЗ, `env/README.md`, `env/css/app.css`, `env/js/read.js`, `env/js/render.js`,
   `env/read.html`, `env/index.html`, `env/js/theme.js`, трек «Лекторий» в `docs/PROGRESS.md`,
   `docs/VISUAL-AUDIT.md`.
2. Аудит по коду: найдены селекторы и строки, которые отвечают за ритм, шкалу заголовков, оглавление.
3. Аудит по данным бандла (`site_build/env/data/*.json`, 24 занятия): соотношение слайдов и заголовков.
4. Аудит по фактической вёрстке: headless Chrome через CDP, замеры `getBoundingClientRect` и
   `getComputedStyle` в 4 конфигурациях. Скрипт — приложение А.
5. Контрасты палитры посчитаны по WCAG (relative luminance) — приложение Б.

## 2. Главные факты аудита

| Факт | Значение | Источник |
|---|---|---|
| Отступ **до** заголовка h2/h3 | 23,5 px — во всех 4 конфигурациях | замер, l06, 12 переходов |
| Отступ между шагами **без** заголовка | 23,5 px | замер, 12 пар |
| Отступ **после** заголовка | 16,8 px (margin `<p>` 1em) | замер |
| Кегли в чтении | база 16,8 px; h1 33,6; h2 25,2; h3 19,7; **h4 16,8 = текст** | `getComputedStyle` |
| Причина A | `.read .cell { margin: 1.4em 0 }` (`app.css:396`) + схлопывание с `h1…h6 { margin: 0.4em 0 0.35em }` (`app.css:139–144`) | код |
| Причина B | в `app.css` нет правил для `h2…h6` в `.read` — стили браузера | grep по `app.css` |
| Слайдов / слайдов с заголовком в начале | 494 / 494 | данные |
| Первый заголовок слайда | h2 202, h3 183, **h4 70, h5 7, h6 2** | данные |
| Слайдов с 2+ заголовками внутри | 67 | данные |
| `data.slides` используется чтением | нет (`read.js:303–309` — одна лента `indices`) | код |
| Scroll-spy при загрузке | `a.current` = 0 на 1400 px и 390 px (`updateActive` только по `scroll`, `read.js:214–220, 331`) | замер + код |
| Оглавление на 390 px | `body.toc-hidden` = true → индикатора «где я» нет | замер |
| `scroll-margin-top` в `.read` | отсутствует (есть только у `.module`/`.lesson-row` главной, `app.css:700, 743`) | grep |
| Контраст `--border`/`--bg` | 1,25:1 light, 1,41:1 dark — разделителем служить не может | расчёт |
| Контраст `--accent`/`--bg` | 4,76:1 light, 6,69:1 dark — черта проходит 3:1 | расчёт |

## 3. Решение (кратко)

- **A «Ритм и типографика заголовков»** — только CSS: воздух перед заголовком по уровню (h2 ≈ 50 px,
  h3 ≈ 35 px), шкала кеглей (h4…h6 не мельче текста), черта `--accent` над h2, `scroll-margin-top`,
  исключения для `.self-block` и `details`. **Рекомендовано как обязательный шаг.**
- **B «Секции-слайды в DOM»** — по `cell.slide`, с надзаголовком «Блок N из M». Не сейчас: меняет DOM,
  спорит с авторской нумерацией, требует согласования с блоками практик, для читателя даёт мало сверх A.
- **C «Полоса текущего раздела»** — sticky сверху на десктопе / fixed снизу на мобильном, из готового
  scroll-spy, `aria-hidden`. Рекомендовано как шаг 2 после решения владельца.
- Отвергнуты: фоновые карточки блоков, сворачиваемые блоки, метки «конец блока», автонумерация.

Открытые вопросы владельцу — Q1…Q6 в документе (§7): границы по заголовкам или по слайдам, полоса, черта,
h5/h6, главная, сворачивание.

## 4. Ограничения и честные оговорки

- **Скриншоты не просмотрены моделью**: у `glm-5.4` нет ввода изображений (`read_image` вернул отказ).
  Все выводы — по замерам DOM и коду. PNG сохранены в `%TEMP%\glm02\` (`l06-{light,dark}-{desk,mob}-{top,mid}.png`,
  8 файлов) для просмотра владельцем/форманом.
- Замеры сделаны на одном занятии (l06) — как представитель блоков h2/h3/h4; распределение уровней по
  корпусу посчитано по данным, а не по вёрстке. Числа в px зависят от кегля 16,8 px (1.05rem от 16 px).
- Вариант A в документе — **скетч CSS**, не проверенная правка: ожидаемые числа (50,4 / 35,3 / 18,5 px)
  рассчитаны из proposed-значений в rem и подлежат замеру при реализации.
- h5/h6 в px не замерялись; в документе указаны UA-дефолты (0.83em / 0.67em) как справочные.
- Визуальный осмотр главной не проводился: по коду блоки M1–M7 уже разделены (`module-kicker`,
  `module-divider`, ENV-32) — в рекомендации главная не трогается.
- Поле `cell.slide` проверено наличием у первых ячеек каждого занятия; полнота по всем ячейкам — на
  этапе реализации, если понадобится `data-slide`.

## Приложение А. Скрипт замеров (вне репозитория, `%TEMP%\glm02\measure.mjs`)

Запуск: `node measure.mjs <chrome.exe> 'http://127.0.0.1:8000/read.html#l06' light 1400 900 <prefix>`
(статический сервер по `env/README.md`; Node ≥ 22 — глобальный `WebSocket`).

```js
import { spawn } from 'node:child_process';
import { writeFileSync } from 'node:fs';
const [chrome, urlBase, theme, W, H, outPrefix] = process.argv.slice(2);
const PORT = 9333; const u = new URL(urlBase); u.searchParams.set('theme', theme);
const proc = spawn(chrome, ['--headless=new', '--disable-gpu', '--no-first-run', '--no-default-browser-check',
  `--remote-debugging-port=${PORT}`, `--window-size=${W},${H}`, '--user-data-dir=' + outPrefix + '.profile', 'about:blank'], { stdio: 'ignore' });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let targets = null;
for (let i = 0; i < 50; i += 1) { try { targets = await (await fetch(`http://127.0.0.1:${PORT}/json`)).json(); break; } catch (e) { await sleep(200); } }
const page = targets.find((t) => t.type === 'page'); const ws = new WebSocket(page.webSocketDebuggerUrl);
await new Promise((r) => { ws.onopen = r; });
let id = 0; const pending = new Map();
ws.onmessage = (ev) => { const m = JSON.parse(ev.data); if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); } };
const send = (method, params = {}) => new Promise((r) => { const i = ++id; pending.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
const evalJs = async (expression) => { const r = await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true }); return r.result.result.value; };
await send('Emulation.setDeviceMetricsOverride', { width: +W, height: +H, deviceScaleFactor: 1, mobile: +W < 700 });
await send('Page.navigate', { url: u.href }); await sleep(2500); await evalJs('document.fonts.ready.then(() => true)');
const metrics = await evalJs(`(() => {
  const app = document.getElementById('app'); const px = (v) => Math.round(v * 10) / 10; const cs = (el) => getComputedStyle(el);
  const cells = Array.from(app.children).filter((c) => c.classList.contains('cell') || c.classList.contains('code-group') || c.tagName === 'DETAILS' || c.classList.contains('self-block'));
  const items = cells.map((c) => { const r = c.getBoundingClientRect(); const head = c.querySelector(':scope > .markdown > h2, :scope > .markdown > h3, :scope > .markdown > h4, :scope > .markdown > h5, :scope > .markdown > h6');
    return { cls: c.className || c.tagName.toLowerCase(), top: px(r.top + scrollY), bottom: px(r.bottom + scrollY), head: head ? head.tagName + ' · ' + px(parseFloat(cs(head).fontSize)) + 'px' : null }; });
  const gaps = []; for (let i = 1; i < items.length; i += 1) gaps.push({ gap: px(items[i].top - items[i - 1].bottom), nextHasHead: !!items[i].head });
  const headGaps = []; for (const c of cells) { const head = c.querySelector(':scope > .markdown > h2, :scope > .markdown > h3, :scope > .markdown > h4'); if (!head || !head.nextElementSibling) continue; headGaps.push(px(head.nextElementSibling.getBoundingClientRect().top - head.getBoundingClientRect().bottom)); }
  const h1 = app.querySelector('h1'); const p = app.querySelector('.cell .markdown p');
  return { viewport: { w: innerWidth, h: innerHeight }, readFont: cs(app).fontSize, h1: h1 ? px(parseFloat(cs(h1).fontSize)) + 'px' : null, pMargin: p ? cs(p).marginTop + ' / ' + cs(p).marginBottom : null,
    cellMargin: cs(app.querySelector('.cell')).margin, beforeHeading: gaps.filter((g) => g.nextHasHead).map((g) => g.gap), noHeading: gaps.filter((g) => !g.nextHasHead).map((g) => g.gap),
    afterHeading: headGaps, headSizes: Array.from(new Set(items.filter((x) => x.head).map((x) => x.head))), tocItems: document.querySelectorAll('#toc a').length,
    tocCurrent: document.querySelectorAll('#toc a.current').length, tocHidden: document.body.classList.contains('toc-hidden'), appWidth: px(app.getBoundingClientRect().width) };
})()`);
const shot = await send('Page.captureScreenshot', { format: 'png' }); writeFileSync(outPrefix + '-top.png', Buffer.from(shot.result.data, 'base64'));
await evalJs(`(() => { const hs = document.querySelectorAll('#app .cell > .markdown > h2, #app .cell > .markdown > h3'); if (hs[2]) hs[2].scrollIntoView({ block: 'center' }); })()`); await sleep(400);
const shot2 = await send('Page.captureScreenshot', { format: 'png' }); writeFileSync(outPrefix + '-mid.png', Buffer.from(shot2.result.data, 'base64'));
writeFileSync(outPrefix + '.json', JSON.stringify(metrics, null, 1)); console.log(JSON.stringify(metrics, null, 1)); ws.close(); proc.kill();
```

## Приложение Б. Контрасты (WCAG 2.x, relative luminance)

| Пара | Light | Dark |
|---|---|---|
| `--accent` на `--bg` | 4,76:1 | 6,69:1 |
| `--accent-2` на `--bg` | 5,02:1 | 10,02:1 |
| `--muted` на `--bg` | 5,98:1 | 7,24:1 |
| `--border` на `--bg` | 1,25:1 | 1,41:1 |

## Приложение В. Сырые замеры

| Конфигурация | до h2/h3 | без заголовка | после заголовка | h2 / h3 / h4 | toc-hidden | a.current |
|---|---|---|---|---|---|---|
| l06 light 1400×900 (колонка 1096 px) | 23,5 | 23,5 | 16,8 | 25,2 / 19,7 / 16,8 | false | 0 |
| l06 dark 1400×900 | 23,5 | 23,5 | 16,8 | 25,2 / 19,7 / 16,8 | false | 0 |
| l06 light 390×844 (колонка 390 px) | 23,5 | 23,5 | 16,8 | 25,2 / 19,7 / 16,8 | true | 0 |
| l06 dark 390×844 | 23,5 | 23,5 | 16,8 | 25,2 / 19,7 / 16,8 | true | 0 |

JSON с полными списками — `%TEMP%\glm02\l06-{light,dark}-{desk,mob}.json`.
