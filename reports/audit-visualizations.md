# ENV-58: аудит визуализаций режима чтения («Лекторий»)

Роль: аудитор (тестер/исследователь). Курс, ноутбуки, `env/`, `figures/`, тесты не менялись — только этот отчёт. База: ветка `autonomous-merged`, HEAD на момент аудита `56dc506`. Все числа ниже — вывод скриптов из `reports-local/env58/` (каталог игнорируется git; скрипты перечислены в §2, их тексты доступны у автора).

## 1. Резюме

- Интерактив в чтении — весь на JS, готовых картинок из ноутбука среди него нет: 33 карточки-слайдера над предрасчитанными кадрами (23 с SVG-кадрами, 7 с PNG-кадрами, 3 с кадрами plotly) и 10 plotly-графиков вывода ноутбука (лекция 10); заглушек «интерактив доступен в ноутбуке» — 0.
- Статичные графики — 184 SVG-пар и 6 PNG-пар из `figures/` (сделаны пайплайном ENV-09 из того же кода, что и в ноутбуке; в данных остаются оси, кривые и текст как `<path>`/`<text>`). «Сырых» PNG-выводов ноутбука без артефакта — 0. Ещё 6 фигур — байтовые дубли кадров interact, скрыты ENV-31.
- **Готовые растровые картинки-графики — 17** (это и есть случай заказчика, л02 «Проблема подглядывания», и его аналоги): 7 PNG в base64 внутри markdown (л02 — 2, л16 — 5), 3 PNG из `assets/` в л10, 7 анимированных GIF (по одному в л01, л02×2, л04, л06, л10, л14). Иллюстраций-схем — 13, их не трогаем.
- Дублей, кроме скрытых ENV-31 (6), нет: 35 пар «статичная фигура ↔ кадр по умолчанию interact» в окне ±4 ячейки — 6 байтовых (скрыты), остальные 29 с близостью контуров ≤ 0,064; для 7 PNG-карточек ENV-31 неприменим, проверено попиксельно — 11 пар, корреляция ≤ 0,52 (тот же тип графика при других параметрах).
- Пустых выводов, видимых читателю, — 2 (л10, ячейки `code-heatmap` и `code-powerloss-heatmap`: пустой stderr `'\n'` → пустая плашка 51 px). Таблиц и текстов-дублей — 0.
- Тёмная тема: 23 растровых вставки без тёмной пары (все 20 base64-картинок и 3 PNG л10) остаются светлыми (яркость ≈0,95) на тёмной странице; 7 GIF-пар перекрашиваются (0,94–0,97 → 0,10–0,12).
- Вердикт по вопросу «всё ли, кроме вставок картинок, рендерится JS, а не взято готовым из ноутбука»: **да**, с одной оговоркой — 10 растровых картинок-графиков (base64 и PNG л10) вставлены в markdown как готовые картинки и под определение «вставка картинок» формально попадают, хотя по смыслу это графики. Рекомендуемый объём работ — §10.

## 2. Методика

1. **Зеркало рендера по данным.** Сборка сайта выполнена в изолированный каталог (`SITE_BUILD_DIR`, `python site/build_site.py`, rc = 0, 24 занятия). Скрипт `audit_data.py` читает `env/data/<slug>.json` и `figures/<slug>/manifest.json` и повторяет логику `env/js/render.js` для `readStatic`: порядок MIME (WIDGET_VIEW → PLOTLY → text/html → image/png → text/plain), парные фигуры (`cell.figures`), карточки предрасчитанного интерактива (`interact.status == ok`, кадры svg/png/plotly), скрытые дубли `twin_of` (ENV-31), картинки markdown (`assets/` и `data:image/…;base64`). Итог — `items.json` (по одному элементу на вывод), `empties.json`, `data-summary.md`.
2. **Реальный DOM.** `audit_dom.py`: headless Edge по CDP (хелперы `tests/test_ENV26.py`), 24 страницы `read.html#<slug>`, счётчики узлов по типу рендера, пустые `.outputs`/`pre`/`iframe`, «битые» картинки, переключение темы и замер яркости растровых вставок через canvas. Итог — `dom.json`, `dom-summary.md`. `check_l10_l08.py` отдельно ждёт plotly в л10 до 40 с (в общем проходе он не успевал отрисоваться за время «тишины» запросов).
3. **Дубли.** `dups.py`: байтовое сравнение sha256 из манифестов; близость статичной фигуры к кадру по умолчанию interact — доля общих контуров `<path d>` (порог 0,6, окно ±4 как в ENV-31); формулировки «статичная версия» — построчно. `png_twin_check.py`: для 7 PNG-карточек — корреляция люминанции 48×48 (canvas) кадра и статичной фигуры.
4. **Классификация картинок.** Модель без зрения: тип файла и размеры читались из заголовков (`imginfo.py`), назначение — по alt-тексту и окружающему тексту ячейки (`embedded_context.py`), светлая/тёмная пара GIF — по палитре (`gifdiff.py`) и по яркости в браузере. Расшифровка «график/иллюстрация» в §5 — экспертная, по этим данным.
5. Ограничения: сборка изолированная, тесты не запускались (код не менялся); HEAD мог сместиться во время аудита — числа относятся к `56dc506`.

## 3. Как «Лекторий» показывает выводы (правила рендера, из `render.js`)

| Вывод ячейки | Что рисует | Тип рендера |
|---|---|---|
| plotly mime | `renderPlotly`: vendored plotly (`staticPlot`) | JS |
| image/png + `cell.figures` | пара `<img>` light/dark SVG (PNG для тяжёлых ячеек из `figures/heavy.json`) | картинка из `figures/`, сделана кодом пайплайна |
| image/png без `figures` | base64 `<img>` из данных ноутбука | готовая картинка из ноутбука (в курсе 0 случаев) |
| text/html (DataFrame) | `iframe.srcdoc` | HTML |
| stream / text / error | `<pre>` | текст |
| ячейка с `interact.status == ok` | карточка `precalcBox`: слайдер `<input type=range>` подменяет `src` у пары `<img>` (кадры svg/png) или грузит кадр plotly | JS над предрасчитанными кадрами |
| interact без предрасчёта | заглушка «Интерактив доступен в ноутбуке занятия» | — (в курсе 0) |
| markdown `![](assets/…)` | `<img>`; для `<имя>-light/-dark` — переключение по теме | вставка |
| markdown `![](data:image/…;base64)` | `<img>` из base64 внутри source | вставка, тёмной пары нет |

## 4. Сводка по типам рендера (24 занятия: 17 лекций + 7 практик)

| Тип рендера | Штук | Из них лекции / практики | Источник | Статус |
|---|---|---|---|---|
| plotly-JS — вывод ноутбука | **10** | 10 / 0 | data/<slug>.json + vendor/plotly (4,45 МБ) | JS, не трогаем |
| Слайдер JS — SVG-кадры | **23** | 23 / 0 | figures/<slug>/interact/*.svg | JS, не трогаем |
| Слайдер JS — PNG-кадры | **7** | 7 / 0 | figures/<slug>/interact/*.png (heavy) | JS, не трогаем |
| Слайдер JS — кадры plotly | **3** | 3 / 0 | figures/<slug>/interact/*.plotly.json | JS, не трогаем |
| SVG-пара light/dark | **184** | 161 / 23 | figures/<slug>/<cell>-{light,dark}.svg | готово (SVG) |
| PNG-пара light/dark (тяжёлые) | **6** | 4 / 2 | figures/<slug>/<cell>-{light,dark}.png | растр из пайплайна, опционально |
| Скрытый дубль кадра (ENV-31) | **6** | 6 / 0 | figures/<slug>/ | скрыт, не показывается |
| PNG-вывод ноутбука без артефакта | **0** | 0 / 0 | data/<slug>.json | — |
| Вставка GIF с тёмной парой | **7** | 7 / 0 | notebooks/<slug>/assets/*.gif | растр, анимация |
| Вставка PNG без тёмной пары | **3** | 3 / 0 | notebooks/l10/assets/*.png | растр → SVG (есть код) |
| Картинка base64 в markdown | **20** | 20 / 0 | data/<slug>.json (source) | 7 графиков → SVG; 13 иллюстраций — оставить |
| HTML (DataFrame и пр.) | **119** | 83 / 36 | data/<slug>.json | текст/таблица |
| stream | **292** | 185 / 107 | data/<slug>.json | текст (2 пустых — §7) |
| text/plain | **2** | 2 / 0 | data/<slug>.json | текст |
| Заглушка «интерактив доступен в ноутбуке» | 0 | — | — | — |
| Ошибок исполнения в выводах | 0 | — | — | — |

Base64-картинки: 4,565,689 байт (4.35 МиБ) внутри `data/*.json`. Сверка с DOM: 13 plotly-узлов (л10, все с `svg.main-svg`, до 502 трасс, высота 420–720 px, исключений в странице нет), 220 `figure.figure-svg` = 184 SVG-пар + 6 PNG-пар + 30 карточек с кадровыми `<img>`; 6 скрытых дублей в DOM отсутствуют (только заметки); 33 карточек precalc; 119 iframe; 6 заметок `dup-note`; 0 заглушек; 0 «битых» картинок; 30 картинок в markdown (23 без тёмной пары).

### 4.1 Занятие → число фигур по типу рендера

| Занятие | SVG-пары | PNG-пары | скрыто (ENV-31) | слайдер SVG / PNG / plotly | plotly вывод | GIF-пара | PNG assets | base64 | iframe | stream |
|---|---|---|---|---|---|---|---|---|---|---|
| Л01. Статистика в Python. Бутстреп | 12 | 2 | 0 | 0 / 1 / 0 | 0 | 1 | 0 | 0 | 1 | 24 |
| Л02. Введение в тестирование гипотез и дизайн A/B | 16 | 0 | 1 | 1 / 1 / 0 | 0 | 2 | 0 | 4 | 0 | 18 |
| Л03. Метрики и доверие к тесту | 10 | 0 | 0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 | 0 | 18 |
| Л04. Множественное тестирование гипотез | 7 | 0 | 2 | 3 / 0 / 0 | 0 | 1 | 0 | 0 | 6 | 9 |
| Л05. Методы ускорения A/B тестов | 10 | 0 | 0 | 4 / 0 / 0 | 0 | 0 | 0 | 4 | 0 | 15 |
| Л06. Подбор уровня значимости и размера выборки теста | 7 | 0 | 0 | 1 / 1 / 0 | 0 | 1 | 0 | 1 | 7 | 8 |
| Л07. Опасность малой мощности. Ошибки S и M типов | 5 | 0 | 0 | 1 / 1 / 0 | 0 | 0 | 0 | 0 | 0 | 9 |
| Л08. Графическое тестирование | 17 | 0 | 0 | 2 / 0 / 0 | 0 | 0 | 0 | 0 | 8 | 2 |
| Л09. Последовательное тестирование (Sequential Testing) | 6 | 1 | 0 | 1 / 1 / 0 | 0 | 0 | 0 | 0 | 6 | 7 |
| Л10. Futility-анализ | 0 | 0 | 0 | 0 / 0 / 3 | 10 | 1 | 3 | 0 | 2 | 10 |
| Л11. Switchback тестирование (Switchback Testing) | 4 | 0 | 0 | 1 / 0 / 0 | 0 | 0 | 0 | 2 | 4 | 2 |
| Л12. Кластерные A/B тесты | 12 | 1 | 1 | 4 / 1 / 0 | 0 | 0 | 0 | 0 | 10 | 8 |
| Л13. Байесовские A/B тесты | 17 | 0 | 0 | 0 / 1 / 0 | 0 | 0 | 0 | 0 | 4 | 33 |
| Л14. Многорукие бандиты (MAB) | 2 | 0 | 0 | 1 / 0 / 0 | 0 | 1 | 0 | 0 | 4 | 1 |
| Л15. Interleaving тестирование | 11 | 0 | 2 | 2 / 0 / 0 | 0 | 0 | 0 | 0 | 8 | 5 |
| Л16. Мета-анализ A/B тестов | 6 | 0 | 0 | 2 / 0 / 0 | 0 | 0 | 0 | 9 | 4 | 8 |
| Л17. A/B тесты в компаниях | 19 | 0 | 0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 | 19 | 8 |
| П1. ЦПТ. Дельта метод. Построение оценок и доверительных интервалов | 1 | 1 | 0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 | 5 | 10 |
| П2. Тестирование новой страницы чекаута. A/B тест на z-тесте | 3 | 0 | 0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 | 5 | 11 |
| П3. Тестирование в оффлайн | 9 | 1 | 0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 | 9 | 18 |
| П4. Последовательное тестирование (Sequential Testing) | 8 | 0 | 0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 | 16 | 16 |
| П5. Кластерные AB тесты на практике | 0 | 0 | 0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 | 0 | 10 |
| П6. Байесовские AB тесты | 1 | 0 | 0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 | 0 | 26 |
| П7. Финальный кейс | 1 | 0 | 0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 | 1 | 16 |
| **ВСЕГО** | **184** | **6** | **6** | **23 / 7 / 3** | **10** | **7** | **3** | **20** | **119** | **292** |

### 4.2 Полный перечень визуализаций: занятие → ячейка → тип рендера → источник

По одному элементу на фигуру/карточку/вставку; текстовые выводы (iframe, stream, text) не перечисляются — их число в таблице 4.1.

| Занятие | Ячейка (№ / id) | Что | Тип рендера | Источник / примечание |
|---|---|---|---|---|
| Л01 | 8 / `nXpHz8_18cXK` | фигура | SVG-пара light/dark | figures/l01/nXpHz8_18cXK-light.svg |
| Л01 | 9 / `-9v9yTeR8pvy` | фигура | SVG-пара light/dark | figures/l01/-9v9yTeR8pvy-1-light.svg |
| Л01 | 9 / `-9v9yTeR8pvy` | фигура | SVG-пара light/dark | figures/l01/-9v9yTeR8pvy-2-light.svg |
| Л01 | 13 / `Gf7CoFW24qyR` | фигура | PNG-пара light/dark (тяжёлая ячейка) | figures/l01/Gf7CoFW24qyR-1-light.png |
| Л01 | 13 / `Gf7CoFW24qyR` | фигура | PNG-пара light/dark (тяжёлая ячейка) | figures/l01/Gf7CoFW24qyR-2-light.png |
| Л01 | 40 / `sMhHp7OSHyG4` | фигура | SVG-пара light/dark | figures/l01/sMhHp7OSHyG4-light.svg |
| Л01 | 44 / `c44` | вставка | вставка GIF, тема-пара | assets/l01_bootstrap.gif |
| Л01 | 46 / `c46` | png | слайдер JS, PNG-кадры (тяжёлая ячейка) | figures/<слаг>/interact/<ячейка>__n__k-{light,dark}.png — ось `n`, 20 значений |
| Л01 | 48 / `c48` | фигура | SVG-пара light/dark | figures/l01/c48-light.svg |
| Л01 | 52 / `d2IvLSrQkmOM` | фигура | SVG-пара light/dark | figures/l01/d2IvLSrQkmOM-light.svg |
| Л01 | 60 / `JTHQL7SAxONi` | фигура | SVG-пара light/dark | figures/l01/JTHQL7SAxONi-light.svg |
| Л01 | 64 / `rWVQEMQKDMKY` | фигура | SVG-пара light/dark | figures/l01/rWVQEMQKDMKY-1-light.svg |
| Л01 | 64 / `rWVQEMQKDMKY` | фигура | SVG-пара light/dark | figures/l01/rWVQEMQKDMKY-2-light.svg |
| Л01 | 68 / `1sHUYctqGG6B` | фигура | SVG-пара light/dark | figures/l01/1sHUYctqGG6B-light.svg |
| Л01 | 72 / `weAzxvhS7ymZ` | фигура | SVG-пара light/dark | figures/l01/weAzxvhS7ymZ-light.svg |
| Л01 | 78 / `M39Ha70c7zkY` | фигура | SVG-пара light/dark | figures/l01/M39Ha70c7zkY-light.svg |
| Л02 | 15 / `c15` | фигура | SVG-пара light/dark | figures/l02/c15-light.svg |
| Л02 | 18 / `c18` | фигура | SVG-пара light/dark | figures/l02/c18-light.svg |
| Л02 | 31 / `E2tV7JY0ibGs` | фигура | SVG-пара light/dark | figures/l02/E2tV7JY0ibGs-light.svg |
| Л02 | 33 / `c33` | вставка | вставка GIF, тема-пара | assets/l02_power_n.gif |
| Л02 | 34 / `c34` | png | слайдер JS, PNG-кадры (тяжёлая ячейка) | figures/<слаг>/interact/<ячейка>__delta__k-{light,dark}.png — ось `delta`, 20 значений |
| Л02 | 37 / `2GdBVwDU2DAP` | фигура | SVG-пара light/dark | figures/l02/2GdBVwDU2DAP-light.svg |
| Л02 | 40 / `c40` | svg | слайдер JS, SVG-кадры | figures/<слаг>/interact/<ячейка>__base_rate__k-{light,dark}.svg — ось `base_rate`, 20 значений |
| Л02 | 41 / `c41` | фигура | скрытый дубль кадра interact (ENV-31) | figures/<слаг>/<ячейка>-{light,dark}.svg; в чтении не показан — c41-light.svg → interact c40 (above) |
| Л02 | 51 / `uDE0R3oOeeMP` | фигура | SVG-пара light/dark | figures/l02/uDE0R3oOeeMP-light.svg |
| Л02 | 58 / `iGIwYXzdEJtL` | фигура | SVG-пара light/dark | figures/l02/iGIwYXzdEJtL-1-light.svg |
| Л02 | 58 / `iGIwYXzdEJtL` | фигура | SVG-пара light/dark | figures/l02/iGIwYXzdEJtL-2-light.svg |
| Л02 | 67 / `JNAjYPDtFpqr` | фигура | SVG-пара light/dark | figures/l02/JNAjYPDtFpqr-light.svg |
| Л02 | 74 / `wSztvHafQ2z0` | фигура | SVG-пара light/dark | figures/l02/wSztvHafQ2z0-1-light.svg |
| Л02 | 74 / `wSztvHafQ2z0` | фигура | SVG-пара light/dark | figures/l02/wSztvHafQ2z0-2-light.svg |
| Л02 | 77 / `c77` | фигура | SVG-пара light/dark | figures/l02/c77-light.svg |
| Л02 | 81 / `Cqjv9hNrZXpa` | фигура | SVG-пара light/dark | figures/l02/Cqjv9hNrZXpa-1-light.svg |
| Л02 | 81 / `Cqjv9hNrZXpa` | фигура | SVG-пара light/dark | figures/l02/Cqjv9hNrZXpa-2-light.svg |
| Л02 | 87 / `b14-plot` | фигура | SVG-пара light/dark | figures/l02/b14-plot-light.svg |
| Л02 | 91 / `ccHNAKI-eeR2` | фигура | SVG-пара light/dark | figures/l02/ccHNAKI-eeR2-light.svg |
| Л02 | 99 / `c99` | вставка | вставка GIF, тема-пара | assets/l02_peeking.gif |
| Л02 | 100 / `c100` | фигура | SVG-пара light/dark | figures/l02/c100-light.svg |
| Л02 | 6 / `6` | вставка | картинка base64 в markdown (png, 63 КБ) | пирамида доказательности — иллюстрация; тёмной пары нет |
| Л02 | 29 / `29` | вставка | картинка base64 в markdown (jpeg, 76 КБ) | популярная картинка ошибок I/II рода — иллюстрация; тёмной пары нет |
| Л02 | 96 / `96` | вставка | картинка base64 в markdown (png, 330 КБ) | траектория p-value по дням, часть 1 — ГРАФИК; тёмной пары нет |
| Л02 | 97 / `97` | вставка | картинка base64 в markdown (png, 390 КБ) | траектория p-value, часть 2 — ГРАФИК; тёмной пары нет |
| Л03 | 4 / `gen004` | фигура | SVG-пара light/dark | figures/l03/gen004-light.svg |
| Л03 | 7 / `gen007` | фигура | SVG-пара light/dark | figures/l03/gen007-light.svg |
| Л03 | 12 / `gen012` | фигура | SVG-пара light/dark | figures/l03/gen012-light.svg |
| Л03 | 19 / `gen019` | фигура | SVG-пара light/dark | figures/l03/gen019-light.svg |
| Л03 | 24 / `gen024` | фигура | SVG-пара light/dark | figures/l03/gen024-light.svg |
| Л03 | 29 / `gen029` | фигура | SVG-пара light/dark | figures/l03/gen029-light.svg |
| Л03 | 39 / `gen039` | фигура | SVG-пара light/dark | figures/l03/gen039-light.svg |
| Л03 | 46 / `gen046` | фигура | SVG-пара light/dark | figures/l03/gen046-light.svg |
| Л03 | 54 / `gen054` | фигура | SVG-пара light/dark | figures/l03/gen054-light.svg |
| Л03 | 59 / `gen059` | фигура | SVG-пара light/dark | figures/l03/gen059-light.svg |
| Л04 | 7 / `c7` | фигура | SVG-пара light/dark | figures/l04/c7-light.svg |
| Л04 | 11 / `fY53dN_K1Mh5` | фигура | SVG-пара light/dark | figures/l04/fY53dN_K1Mh5-light.svg |
| Л04 | 14 / `wpgH-4J28ndK` | фигура | SVG-пара light/dark | figures/l04/wpgH-4J28ndK-light.svg |
| Л04 | 16 / `c16` | svg | слайдер JS, SVG-кадры | figures/<слаг>/interact/<ячейка>__alpha__k-{light,dark}.svg — ось `alpha`, 20 значений |
| Л04 | 32 / `k4vNwSIhtva4` | вставка | вставка GIF, тема-пара | assets/l04_bh.gif |
| Л04 | 35 / `c35` | фигура | скрытый дубль кадра interact (ENV-31) | figures/<слаг>/<ячейка>-{light,dark}.svg; в чтении не показан — c35-light.svg → interact c37 (below) |
| Л04 | 37 / `c37` | svg | слайдер JS, SVG-кадры | figures/<слаг>/interact/<ячейка>__m__k-{light,dark}.svg — ось `m`, 20 значений |
| Л04 | 49 / `rZmmydg8YCo3` | фигура | SVG-пара light/dark | figures/l04/rZmmydg8YCo3-light.svg |
| Л04 | 51 / `c51` | фигура | SVG-пара light/dark | figures/l04/c51-light.svg |
| Л04 | 67 / `fkMuB3p9uGz-` | фигура | SVG-пара light/dark | figures/l04/fkMuB3p9uGz--light.svg |
| Л04 | 73 / `TUvTnG90daBO` | фигура | скрытый дубль кадра interact (ENV-31) | figures/<слаг>/<ячейка>-{light,dark}.svg; в чтении не показан — TUvTnG90daBO-light.svg → interact c75 (below) |
| Л04 | 75 / `c75` | svg | слайдер JS, SVG-кадры | figures/<слаг>/interact/<ячейка>__N__k-{light,dark}.svg — ось `N`, 20 значений |
| Л04 | 78 / `c78` | фигура | SVG-пара light/dark | figures/l04/c78-light.svg |
| Л05 | 8 / `7306ba9b0e17` | svg | слайдер JS, SVG-кадры | figures/<слаг>/interact/<ячейка>__mde__k-{light,dark}.svg — ось `mde`, 20 значений |
| Л05 | 12 / `cc9b9c245a5f` | фигура | SVG-пара light/dark | figures/l05/cc9b9c245a5f-light.svg |
| Л05 | 15 / `8809b7f37779` | фигура | SVG-пара light/dark | figures/l05/8809b7f37779-light.svg |
| Л05 | 21 / `7447d2e19c36` | фигура | SVG-пара light/dark | figures/l05/7447d2e19c36-light.svg |
| Л05 | 25 / `894333b71090` | svg | слайдер JS, SVG-кадры | figures/<слаг>/interact/<ячейка>__between_gap__k-{light,dark}.svg — ось `between_gap`, 20 значений |
| Л05 | 28 / `316a0caaa516` | фигура | SVG-пара light/dark | figures/l05/316a0caaa516-light.svg |
| Л05 | 33 / `658a38773c2c` | svg | слайдер JS, SVG-кадры | figures/<слаг>/interact/<ячейка>__n_buckets__k-{light,dark}.svg — ось `n_buckets`, 20 значений |
| Л05 | 37 / `c4411ef6d009` | фигура | SVG-пара light/dark | figures/l05/c4411ef6d009-light.svg |
| Л05 | 42 / `d00a0edb7c2d` | фигура | SVG-пара light/dark | figures/l05/d00a0edb7c2d-light.svg |
| Л05 | 48 / `d9e3bedaffed` | фигура | SVG-пара light/dark | figures/l05/d9e3bedaffed-light.svg |
| Л05 | 50 / `885ff11f31ac` | svg | слайдер JS, SVG-кадры | figures/<слаг>/interact/<ячейка>__rho__k-{light,dark}.svg — ось `rho`, 20 значений |
| Л05 | 52 / `4a3212496143` | фигура | SVG-пара light/dark | figures/l05/4a3212496143-light.svg |
| Л05 | 64 / `b14-plot` | фигура | SVG-пара light/dark | figures/l05/b14-plot-light.svg |
| Л05 | 74 / `9aaf00dc248c` | фигура | SVG-пара light/dark | figures/l05/9aaf00dc248c-light.svg |
| Л05 | 20 / `20` | вставка | картинка base64 в markdown (webp, 31 КБ) | схема стратификации — иллюстрация; тёмной пары нет |
| Л05 | 24 / `24` | вставка | картинка base64 в markdown (webp, 24 КБ) | схема постстратификации — иллюстрация; тёмной пары нет |
| Л05 | 69 / `69` | вставка | картинка base64 в markdown (webp, 10 КБ) | схема CUPAC — иллюстрация; тёмной пары нет |
| Л05 | 71 / `71` | вставка | картинка base64 в markdown (png, 28 КБ) | схема MLRATE — иллюстрация; тёмной пары нет |
| Л06 | 6 / `b11-weekly` | фигура | SVG-пара light/dark | figures/l06/b11-weekly-light.svg |
| Л06 | 29 / `viz_expectation` | фигура | SVG-пара light/dark | figures/l06/viz_expectation-light.svg |
| Л06 | 35 / `QliO3mPOXe0v` | фигура | SVG-пара light/dark | figures/l06/QliO3mPOXe0v-light.svg |
| Л06 | 41 / `RVDWY0RnnLCP` | фигура | SVG-пара light/dark | figures/l06/RVDWY0RnnLCP-light.svg |
| Л06 | 46 / `Mj9q78_oqbe3` | фигура | SVG-пара light/dark | figures/l06/Mj9q78_oqbe3-light.svg |
| Л06 | 54 / `Gc_niXtqCy2M` | фигура | SVG-пара light/dark | figures/l06/Gc_niXtqCy2M-light.svg |
| Л06 | 57 / `gen040` | фигура | SVG-пара light/dark | figures/l06/gen040-light.svg |
| Л06 | 60 / `gen043` | png | слайдер JS, PNG-кадры (тяжёлая ячейка) | figures/<слаг>/interact/<ячейка>__prior_mean__k-{light,dark}.png — ось `prior_mean`, 17 значений |
| Л06 | 74 / `WHFL-ClHJW9a` | вставка | вставка GIF, тема-пара | assets/l06_rollout.gif |
| Л06 | 79 / `gen056` | svg | слайдер JS, SVG-кадры | figures/<слаг>/interact/<ячейка>__alpha__k-{light,dark}.svg — ось `alpha`, 20 значений |
| Л06 | 23 / `23` | вставка | картинка base64 в markdown (png, 33 КБ) | схема этапов теста (matplotlib) — иллюстрация; тёмной пары нет |
| Л07 | 10 / `3b8f08722a79` | фигура | SVG-пара light/dark | figures/l07/3b8f08722a79-light.svg |
| Л07 | 12 / `89a828b83d0e` | png | слайдер JS, PNG-кадры (тяжёлая ячейка) | figures/<слаг>/interact/<ячейка>__uplift_pp__k-{light,dark}.png — ось `uplift_pp`, 20 значений |
| Л07 | 19 / `588eb637ee34` | фигура | SVG-пара light/dark | figures/l07/588eb637ee34-light.svg |
| Л07 | 25 / `17614bc78f00` | фигура | SVG-пара light/dark | figures/l07/17614bc78f00-light.svg |
| Л07 | 29 / `34777e7daf50` | фигура | SVG-пара light/dark | figures/l07/34777e7daf50-light.svg |
| Л07 | 43 / `23fc5d3de598` | фигура | SVG-пара light/dark | figures/l07/23fc5d3de598-light.svg |
| Л07 | 45 / `6c1296ff7351` | svg | слайдер JS, SVG-кадры | figures/<слаг>/interact/<ячейка>__estimate_pp__k-{light,dark}.svg — ось `estimate_pp`, 20 значений |
| Л08 | 16 / `gen017` | фигура | SVG-пара light/dark | figures/l08/gen017-light.svg |
| Л08 | 20 / `Y1zw5LXDk46D` | фигура | SVG-пара light/dark | figures/l08/Y1zw5LXDk46D-light.svg |
| Л08 | 34 / `gen035` | фигура | SVG-пара light/dark | figures/l08/gen035-light.svg |
| Л08 | 41 / `gen042` | фигура | SVG-пара light/dark | figures/l08/gen042-light.svg |
| Л08 | 48 / `gen049` | фигура | SVG-пара light/dark | figures/l08/gen049-light.svg |
| Л08 | 50 / `1LG56Kw_mIZq` | фигура | SVG-пара light/dark | figures/l08/1LG56Kw_mIZq-light.svg |
| Л08 | 54 / `gen054` | фигура | SVG-пара light/dark | figures/l08/gen054-light.svg |
| Л08 | 56 / `f3H3PL65mlmG` | фигура | SVG-пара light/dark | figures/l08/f3H3PL65mlmG-light.svg |
| Л08 | 59 / `gen058` | фигура | SVG-пара light/dark | figures/l08/gen058-light.svg |
| Л08 | 64 / `gen062` | фигура | SVG-пара light/dark | figures/l08/gen062-light.svg |
| Л08 | 67 / `IVjyDivJnJeg` | фигура | SVG-пара light/dark | figures/l08/IVjyDivJnJeg-light.svg |
| Л08 | 70 / `XUiwjxHrsb2c` | фигура | SVG-пара light/dark | figures/l08/XUiwjxHrsb2c-light.svg |
| Л08 | 72 / `gen069` | svg | слайдер JS, SVG-кадры | figures/<слаг>/interact/<ячейка>__scheme__k-{light,dark}.svg — ось `scheme`, 5 значений |
| Л08 | 74 / `gen119` | фигура | SVG-пара light/dark | figures/l08/gen119-light.svg |
| Л08 | 115 / `gen100` | фигура | SVG-пара light/dark | figures/l08/gen100-light.svg |
| Л08 | 117 / `gen102` | фигура | SVG-пара light/dark | figures/l08/gen102-1-light.svg |
| Л08 | 117 / `gen102` | фигура | SVG-пара light/dark | figures/l08/gen102-2-light.svg |
| Л08 | 120 / `gen105` | svg | слайдер JS, SVG-кадры | figures/<слаг>/interact/<ячейка>__k__k-{light,dark}.svg — ось `k`, 6 значений |
| Л08 | 130 / `gen115` | фигура | SVG-пара light/dark | figures/l08/gen115-light.svg |
| Л09 | 5 / `gen005` | фигура | SVG-пара light/dark | figures/l09/gen005-light.svg |
| Л09 | 8 / `gen007` | png | слайдер JS, PNG-кадры (тяжёлая ячейка) | figures/<слаг>/interact/<ячейка>__looks__k-{light,dark}.png — ось `looks`, 20 значений |
| Л09 | 14 / `SY-4Cth72bUE` | фигура | SVG-пара light/dark | figures/l09/SY-4Cth72bUE-light.svg |
| Л09 | 21 / `-wL1R8qQluQs` | фигура | SVG-пара light/dark | figures/l09/-wL1R8qQluQs-light.svg |
| Л09 | 25 / `4xAzz9_sozIG` | фигура | SVG-пара light/dark | figures/l09/4xAzz9_sozIG-light.svg |
| Л09 | 29 / `TwqqpRb125sI` | фигура | PNG-пара light/dark (тяжёлая ячейка) | figures/l09/TwqqpRb125sI-light.png |
| Л09 | 34 / `T2ArvFTq1WZA` | фигура | SVG-пара light/dark | figures/l09/T2ArvFTq1WZA-light.svg |
| Л09 | 38 / `gen036` | svg | слайдер JS, SVG-кадры | figures/<слаг>/interact/<ячейка>__spending__k-{light,dark}.svg — ось `spending`, 5 значений |
| Л09 | 41 / `gen039` | фигура | SVG-пара light/dark | figures/l09/gen039-light.svg |
| Л10 | 13 / `DmA-O1l-PSmw` | вставка | plotly-JS (вывод ноутбука) | data/<слаг>.json: application/vnd.plotly.v1+json, vendor/plotly |
| Л10 | 17 / `code-010` | вставка | plotly-JS (вывод ноутбука) | data/<слаг>.json: application/vnd.plotly.v1+json, vendor/plotly |
| Л10 | 20 / `Av2rA3xrM_tL` | plotly | слайдер JS, кадры plotly-JS | figures/<слаг>/interact/<ячейка>__theta__k.plotly.json — ось `theta`, 20 значений |
| Л10 | 27 / `b14-plot` | вставка | plotly-JS (вывод ноутбука) | data/<слаг>.json: application/vnd.plotly.v1+json, vendor/plotly |
| Л10 | 30 / `8b4ToC1BUr4u` | plotly | слайдер JS, кадры plotly-JS | figures/<слаг>/interact/<ячейка>__z_t__k.plotly.json — ось `z_t`, 20 значений |
| Л10 | 32 / `6_EN73xFVmBi` | вставка | вставка PNG, без тёмной пары | assets/l10_init.png |
| Л10 | 32 / `6_EN73xFVmBi` | вставка | вставка PNG, без тёмной пары | assets/l10_trunc.png |
| Л10 | 32 / `6_EN73xFVmBi` | вставка | вставка PNG, без тёмной пары | assets/l10_conv.png |
| Л10 | 32 / `6_EN73xFVmBi` | вставка | вставка GIF, тема-пара | assets/l10_recursion.gif |
| Л10 | 34 / `code-021` | вставка | plotly-JS (вывод ноутбука) | data/<слаг>.json: application/vnd.plotly.v1+json, vendor/plotly |
| Л10 | 40 / `code-023` | вставка | plotly-JS (вывод ноутбука) | data/<слаг>.json: application/vnd.plotly.v1+json, vendor/plotly |
| Л10 | 44 / `code-025` | вставка | plotly-JS (вывод ноутбука) | data/<слаг>.json: application/vnd.plotly.v1+json, vendor/plotly |
| Л10 | 47 / `code-029` | вставка | plotly-JS (вывод ноутбука) | data/<слаг>.json: application/vnd.plotly.v1+json, vendor/plotly |
| Л10 | 55 / `code-035` | plotly | слайдер JS, кадры plotly-JS | figures/<слаг>/interact/<ячейка>__K__k.plotly.json — ось `K`, 20 значений |
| Л10 | 57 / `code-sweep-plot` | вставка | plotly-JS (вывод ноутбука) | data/<слаг>.json: application/vnd.plotly.v1+json, vendor/plotly |
| Л10 | 60 / `code-heatmap` | вставка | plotly-JS (вывод ноутбука) | data/<слаг>.json: application/vnd.plotly.v1+json, vendor/plotly |
| Л10 | 63 / `code-powerloss-heatmap` | вставка | plotly-JS (вывод ноутбука) | data/<слаг>.json: application/vnd.plotly.v1+json, vendor/plotly |
| Л11 | 8 / `gen008` | фигура | SVG-пара light/dark | figures/l11/gen008-light.svg |
| Л11 | 11 / `gen011` | svg | слайдер JS, SVG-кадры | figures/<слаг>/interact/<ячейка>__supply__k-{light,dark}.svg — ось `supply`, 15 значений |
| Л11 | 26 / `gen026` | фигура | SVG-пара light/dark | figures/l11/gen026-light.svg |
| Л11 | 28 / `gen028` | фигура | SVG-пара light/dark | figures/l11/gen028-light.svg |
| Л11 | 31 / `gen031` | фигура | SVG-пара light/dark | figures/l11/gen031-light.svg |
| Л11 | 14 / `14` | вставка | картинка base64 в markdown (png, 898 КБ) | схема геохроносплитования (из статьи) — иллюстрация; тёмной пары нет |
| Л11 | 15 / `15` | вставка | картинка base64 в markdown (png, 238 КБ) | схема сетевого эффекта — иллюстрация; тёмной пары нет |
| Л12 | 4 / `gen004` | фигура | SVG-пара light/dark | figures/l12/gen004-light.svg |
| Л12 | 9 / `gen009` | png | слайдер JS, PNG-кадры (тяжёлая ячейка) | figures/<слаг>/interact/<ячейка>__icc__k-{light,dark}.png — ось `icc`, 20 значений |
| Л12 | 11 / `gen011` | фигура | SVG-пара light/dark | figures/l12/gen011-light.svg |
| Л12 | 13 / `gen013` | фигура | SVG-пара light/dark | figures/l12/gen013-light.svg |
| Л12 | 15 / `gen015` | svg | слайдер JS, SVG-кадры | figures/<слаг>/interact/<ячейка>__icc__k-{light,dark}.svg — ось `icc`, 20 значений |
| Л12 | 17 / `gen017` | фигура | скрытый дубль кадра interact (ENV-31) | figures/<слаг>/<ячейка>-{light,dark}.svg; в чтении не показан — gen017-light.svg → interact gen015 (above) |
| Л12 | 23 / `gen022` | svg | слайдер JS, SVG-кадры | figures/<слаг>/interact/<ячейка>__r__k-{light,dark}.svg — ось `r`, 20 значений |
| Л12 | 25 / `gen024` | фигура | SVG-пара light/dark | figures/l12/gen024-light.svg |
| Л12 | 29 / `gen028` | фигура | SVG-пара light/dark | figures/l12/gen028-light.svg |
| Л12 | 38 / `b14-plot` | фигура | SVG-пара light/dark | figures/l12/b14-plot-light.svg |
| Л12 | 42 / `gen033` | фигура | SVG-пара light/dark | figures/l12/gen033-light.svg |
| Л12 | 48 / `gen038` | фигура | PNG-пара light/dark (тяжёлая ячейка) | figures/l12/gen038-light.png |
| Л12 | 52 / `gen042` | svg | слайдер JS, SVG-кадры | figures/<слаг>/interact/<ячейка>__gamma__k-{light,dark}.svg — ось `gamma`, 20 значений |
| Л12 | 54 / `gen044` | фигура | SVG-пара light/dark | figures/l12/gen044-light.svg |
| Л12 | 57 / `gen046` | фигура | SVG-пара light/dark | figures/l12/gen046-light.svg |
| Л12 | 61 / `gen050` | фигура | SVG-пара light/dark | figures/l12/gen050-light.svg |
| Л12 | 64 / `gen052` | svg | слайдер JS, SVG-кадры | figures/<слаг>/interact/<ячейка>__effect__k-{light,dark}.svg — ось `effect`, 20 значений |
| Л12 | 66 / `gen054` | фигура | SVG-пара light/dark | figures/l12/gen054-light.svg |
| Л12 | 69 / `gen056` | фигура | SVG-пара light/dark | figures/l12/gen056-light.svg |
| Л13 | 10 / `gen011` | фигура | SVG-пара light/dark | figures/l13/gen011-1-light.svg |
| Л13 | 10 / `gen011` | фигура | SVG-пара light/dark | figures/l13/gen011-2-light.svg |
| Л13 | 12 / `gen013` | фигура | SVG-пара light/dark | figures/l13/gen013-light.svg |
| Л13 | 14 / `gen015` | png | слайдер JS, PNG-кадры (тяжёлая ячейка) | figures/<слаг>/interact/<ячейка>__prior_mean__k-{light,dark}.png — ось `prior_mean`, 19 значений |
| Л13 | 21 / `b10c-wf-prior` | фигура | SVG-пара light/dark | figures/l13/b10c-wf-prior-light.svg |
| Л13 | 27 / `b10c-wf-ppc` | фигура | SVG-пара light/dark | figures/l13/b10c-wf-ppc-light.svg |
| Л13 | 29 / `b10c-wf-overdisp` | фигура | SVG-пара light/dark | figures/l13/b10c-wf-overdisp-light.svg |
| Л13 | 40 / `gen071` | фигура | SVG-пара light/dark | figures/l13/gen071-light.svg |
| Л13 | 43 / `gen073` | фигура | SVG-пара light/dark | figures/l13/gen073-light.svg |
| Л13 | 45 / `gen075` | фигура | SVG-пара light/dark | figures/l13/gen075-light.svg |
| Л13 | 51 / `gen081` | фигура | SVG-пара light/dark | figures/l13/gen081-light.svg |
| Л13 | 59 / `gen088` | фигура | SVG-пара light/dark | figures/l13/gen088-light.svg |
| Л13 | 61 / `gen090` | фигура | SVG-пара light/dark | figures/l13/gen090-light.svg |
| Л13 | 64 / `gen092` | фигура | SVG-пара light/dark | figures/l13/gen092-light.svg |
| Л13 | 66 / `gen094` | фигура | SVG-пара light/dark | figures/l13/gen094-light.svg |
| Л13 | 69 / `gen096` | фигура | SVG-пара light/dark | figures/l13/gen096-light.svg |
| Л13 | 73 / `gen100` | фигура | SVG-пара light/dark | figures/l13/gen100-light.svg |
| Л13 | 75 / `gen102` | фигура | SVG-пара light/dark | figures/l13/gen102-light.svg |
| Л14 | 20 / `UBAROSULhbwY` | вставка | вставка GIF, тема-пара | assets/l14_thompson.gif |
| Л14 | 25 / `gen025` | фигура | SVG-пара light/dark | figures/l14/gen025-light.svg |
| Л14 | 28 / `gen028` | фигура | SVG-пара light/dark | figures/l14/gen028-light.svg |
| Л14 | 31 / `gen031` | svg | слайдер JS, SVG-кадры | figures/<слаг>/interact/<ячейка>__base_percent__k-{light,dark}.svg — ось `base_percent`, 20 значений |
| Л15 | 4 / `gen004` | фигура | SVG-пара light/dark | figures/l15/gen004-light.svg |
| Л15 | 7 / `gen007` | фигура | SVG-пара light/dark | figures/l15/gen007-light.svg |
| Л15 | 12 / `gen012` | svg | слайдер JS, SVG-кадры | figures/<слаг>/interact/<ячейка>__seed__k-{light,dark}.svg — ось `seed`, 20 значений |
| Л15 | 13 / `gen013` | фигура | скрытый дубль кадра interact (ENV-31) | figures/<слаг>/<ячейка>-{light,dark}.svg; в чтении не показан — gen013-light.svg → interact gen012 (above) |
| Л15 | 15 / `gen015` | фигура | SVG-пара light/dark | figures/l15/gen015-light.svg |
| Л15 | 21 / `gen021` | фигура | SVG-пара light/dark | figures/l15/gen021-light.svg |
| Л15 | 24 / `gen024` | фигура | SVG-пара light/dark | figures/l15/gen024-light.svg |
| Л15 | 28 / `gen027` | фигура | SVG-пара light/dark | figures/l15/gen027-light.svg |
| Л15 | 31 / `gen030` | svg | слайдер JS, SVG-кадры | figures/<слаг>/interact/<ячейка>__sigma_b__k-{light,dark}.svg — ось `sigma_b`, 3 значений |
| Л15 | 32 / `gen031` | фигура | скрытый дубль кадра interact (ENV-31) | figures/<слаг>/<ячейка>-{light,dark}.svg; в чтении не показан — gen031-light.svg → interact gen030 (above) |
| Л15 | 36 / `gen034` | фигура | SVG-пара light/dark | figures/l15/gen034-light.svg |
| Л15 | 39 / `gen037` | фигура | SVG-пара light/dark | figures/l15/gen037-light.svg |
| Л15 | 42 / `gen040` | фигура | SVG-пара light/dark | figures/l15/gen040-light.svg |
| Л15 | 45 / `gen043` | фигура | SVG-пара light/dark | figures/l15/gen043-light.svg |
| Л15 | 52 / `gen050` | фигура | SVG-пара light/dark | figures/l15/gen050-light.svg |
| Л16 | 12 / `gen012` | svg | слайдер JS, SVG-кадры | figures/<слаг>/interact/<ячейка>__tau__k-{light,dark}.svg — ось `tau`, 11 значений |
| Л16 | 14 / `gen014` | фигура | SVG-пара light/dark | figures/l16/gen014-light.svg |
| Л16 | 24 / `gen026` | фигура | SVG-пара light/dark | figures/l16/gen026-light.svg |
| Л16 | 40 / `gen042` | фигура | SVG-пара light/dark | figures/l16/gen042-light.svg |
| Л16 | 44 / `gen046` | svg | слайдер JS, SVG-кадры | figures/<слаг>/interact/<ячейка>__publish_rate__k-{light,dark}.svg — ось `publish_rate`, 11 значений |
| Л16 | 46 / `gen048` | фигура | SVG-пара light/dark | figures/l16/gen048-light.svg |
| Л16 | 51 / `b10d-estimate` | фигура | SVG-пара light/dark | figures/l16/b10d-estimate-light.svg |
| Л16 | 58 / `b10d-funnel` | фигура | SVG-пара light/dark | figures/l16/b10d-funnel-light.svg |
| Л16 | 7 / `7` | вставка | картинка base64 в markdown (png, 964 КБ) | схема методов мета-анализа, 6319×3072 — иллюстрация; тёмной пары нет |
| Л16 | 29 / `29` | вставка | картинка base64 в markdown (png, 98 КБ) | пары p-value: шаги 1–5 метода Фишера — ГРАФИКИ; шаг 6 — иллюстрация из Википедии (лицензия не установлена); тёмной пары нет |
| Л16 | 29 / `29` | вставка | картинка base64 в markdown (png, 121 КБ) | пары p-value: шаги 1–5 метода Фишера — ГРАФИКИ; шаг 6 — иллюстрация из Википедии (лицензия не установлена); тёмной пары нет |
| Л16 | 29 / `29` | вставка | картинка base64 в markdown (png, 93 КБ) | пары p-value: шаги 1–5 метода Фишера — ГРАФИКИ; шаг 6 — иллюстрация из Википедии (лицензия не установлена); тёмной пары нет |
| Л16 | 29 / `29` | вставка | картинка base64 в markdown (png, 161 КБ) | пары p-value: шаги 1–5 метода Фишера — ГРАФИКИ; шаг 6 — иллюстрация из Википедии (лицензия не установлена); тёмной пары нет |
| Л16 | 29 / `29` | вставка | картинка base64 в markdown (png, 133 КБ) | пары p-value: шаги 1–5 метода Фишера — ГРАФИКИ; шаг 6 — иллюстрация из Википедии (лицензия не установлена); тёмной пары нет |
| Л16 | 29 / `29` | вставка | картинка base64 в markdown (png, 583 КБ) | пары p-value: шаги 1–5 метода Фишера — ГРАФИКИ; шаг 6 — иллюстрация из Википедии (лицензия не установлена); тёмной пары нет |
| Л16 | 43 / `43` | вставка | картинка base64 в markdown (png, 65 КБ) | примеры funnel plot и forest plot — иллюстрации; тёмной пары нет |
| Л16 | 43 / `43` | вставка | картинка base64 в markdown (png, 121 КБ) | примеры funnel plot и forest plot — иллюстрации; тёмной пары нет |
| Л17 | 4 / `cell-004` | фигура | SVG-пара light/dark | figures/l17/cell-004-light.svg |
| Л17 | 6 / `cell-006` | фигура | SVG-пара light/dark | figures/l17/cell-006-light.svg |
| Л17 | 10 / `cell-010` | фигура | SVG-пара light/dark | figures/l17/cell-010-light.svg |
| Л17 | 12 / `cell-012` | фигура | SVG-пара light/dark | figures/l17/cell-012-light.svg |
| Л17 | 13 / `cell-013` | фигура | SVG-пара light/dark | figures/l17/cell-013-light.svg |
| Л17 | 21 / `cell-021` | фигура | SVG-пара light/dark | figures/l17/cell-021-light.svg |
| Л17 | 23 / `cell-023` | фигура | SVG-пара light/dark | figures/l17/cell-023-light.svg |
| Л17 | 26 / `cell-026` | фигура | SVG-пара light/dark | figures/l17/cell-026-light.svg |
| Л17 | 27 / `cell-027` | фигура | SVG-пара light/dark | figures/l17/cell-027-light.svg |
| Л17 | 29 / `cell-029` | фигура | SVG-пара light/dark | figures/l17/cell-029-light.svg |
| Л17 | 33 / `cell-033` | фигура | SVG-пара light/dark | figures/l17/cell-033-light.svg |
| Л17 | 35 / `cell-035` | фигура | SVG-пара light/dark | figures/l17/cell-035-light.svg |
| Л17 | 40 / `cell-040` | фигура | SVG-пара light/dark | figures/l17/cell-040-light.svg |
| Л17 | 41 / `cell-041` | фигура | SVG-пара light/dark | figures/l17/cell-041-light.svg |
| Л17 | 42 / `cell-042` | фигура | SVG-пара light/dark | figures/l17/cell-042-light.svg |
| Л17 | 46 / `cell-046` | фигура | SVG-пара light/dark | figures/l17/cell-046-light.svg |
| Л17 | 48 / `cell-048` | фигура | SVG-пара light/dark | figures/l17/cell-048-light.svg |
| Л17 | 52 / `cell-052` | фигура | SVG-пара light/dark | figures/l17/cell-052-light.svg |
| Л17 | 57 / `cell-056` | фигура | SVG-пара light/dark | figures/l17/cell-056-light.svg |
| П1 | 10 / `28cdb08c` | фигура | SVG-пара light/dark | figures/p1/28cdb08c-light.svg |
| П1 | 14 / `6138f219` | фигура | PNG-пара light/dark (тяжёлая ячейка) | figures/p1/6138f219-light.png |
| П2 | 16 / `d28182ad` | фигура | SVG-пара light/dark | figures/p2/d28182ad-light.svg |
| П2 | 18 / `573bac1a` | фигура | SVG-пара light/dark | figures/p2/573bac1a-light.svg |
| П2 | 50 / `491c830f` | фигура | SVG-пара light/dark | figures/p2/491c830f-light.svg |
| П3 | 8 / `cell-008` | фигура | PNG-пара light/dark (тяжёлая ячейка) | figures/p3/cell-008-light.png |
| П3 | 21 / `cell-020` | фигура | SVG-пара light/dark | figures/p3/cell-020-light.svg |
| П3 | 29 / `cell-028` | фигура | SVG-пара light/dark | figures/p3/cell-028-light.svg |
| П3 | 39 / `cell-038` | фигура | SVG-пара light/dark | figures/p3/cell-038-light.svg |
| П3 | 49 / `cell-048` | фигура | SVG-пара light/dark | figures/p3/cell-048-light.svg |
| П3 | 59 / `cell-058` | фигура | SVG-пара light/dark | figures/p3/cell-058-light.svg |
| П3 | 74 / `cell-072` | фигура | SVG-пара light/dark | figures/p3/cell-072-light.svg |
| П3 | 82 / `cell-079` | фигура | SVG-пара light/dark | figures/p3/cell-079-light.svg |
| П3 | 91 / `cell-087` | фигура | SVG-пара light/dark | figures/p3/cell-087-light.svg |
| П3 | 97 / `cell-093` | фигура | SVG-пара light/dark | figures/p3/cell-093-light.svg |
| П4 | 9 / `cell-009` | фигура | SVG-пара light/dark | figures/p4/cell-009-light.svg |
| П4 | 24 / `cell-024` | фигура | SVG-пара light/dark | figures/p4/cell-024-light.svg |
| П4 | 32 / `cell-032` | фигура | SVG-пара light/dark | figures/p4/cell-032-light.svg |
| П4 | 40 / `cell-040` | фигура | SVG-пара light/dark | figures/p4/cell-040-light.svg |
| П4 | 59 / `cell-057` | фигура | SVG-пара light/dark | figures/p4/cell-057-light.svg |
| П4 | 65 / `cell-063` | фигура | SVG-пара light/dark | figures/p4/cell-063-light.svg |
| П4 | 75 / `cell-073` | фигура | SVG-пара light/dark | figures/p4/cell-073-light.svg |
| П4 | 86 / `cell-083` | фигура | SVG-пара light/dark | figures/p4/cell-083-light.svg |
| П6 | 18 / `cell-017` | фигура | SVG-пара light/dark | figures/p6/cell-017-light.svg |
| П7 | 36 / `cell-035` | фигура | SVG-пара light/dark | figures/p7/cell-035-light.svg |

## 5. Графики не в SVG — основной объём (случай заказчика и аналоги)

Разделение по смыслу заказчика: **графики** — данные, оси, кривые (должны быть SVG, перерисованными кодом); **иллюстрации** — схемы и сторонние картинки (оставляем); **интерактив** — оставляем.

### 5.1 Графики-картинки, которые нужно перерисовать в SVG

| Группа | Занятие, ячейки | Что | Есть ли код/данные | Что сделать | Оценка работ | Вес (−растр / +SVG) |
|---|---|---|---|---|---|---|
| A | Л02 «Проблема подглядывания»: `BkqrvZre9LbJ` (96), `W_q-Fxdq-JWW` (97) — 2 PNG 2121×1060 | траектория p-value по дням: в середине ниже α, к концу выше | **кода нет** — ячейки только markdown; рядом есть `c100` (FWER от числа взглядов, код) и GIF `c99` из `assets/` | написать seed-ированную симуляцию A/A z-путей → p-value по дням (как в `c100`), две части одной траектории; SVG-пара через `figures/`; alt-тексты ячеек закреплены в V2 (`tests/test_V2.py`) и слое ENV-46 — правку markdown зарегистрировать в этих слоях | 1,5–2 ч | −737 КБ из `data/l02.json` / +≈60 КБ |
| B | Л16 «Метод Фишера»: `Q_KhgE4I1D-Q`, картинки 1–5 (554–620 px) | рассеяние пар p-value, красные точки с произведением ≤ наблюдаемого | частично: `gen032` считает Монте-Карло для 10⁶ пар; в тексте ячейки числа набраны руками («100 500 комбинаций», «P[0.051, 0.051] = 0.018») — по правилу 2 они должны совпасть с выводом кода перерисовки | seed-ированный код в новой code-ячейке или в `figures/`-скрипте; числа в тексте — из вывода; картинку 6 (Википедия, лицензия не установлена) заменить своей иллюстрацией или оставить с решённой атрибуцией | 2–3 ч | −620 КБ из `data/l16.json` / +≈150 КБ |
| C | Л10 `6_EN73xFVmBi`: `l10_init.png`, `l10_trunc.png`, `l10_conv.png` (matplotlib 3.10.7) | плотности B(t): инициализация, усечение, свёртка | **код есть**: `assets/make_figures.py` | сохранить те же фигуры как `<имя>-{light,dark}.svg` (в `make_figures.py` уже есть тёмный холст для GIF), заменить ссылки в markdown (alt-тексты V2 не меняются) | 0,5–1 ч | −270 КБ PNG / +≈100 КБ |
| D | 7 GIF: л01 `c44`, л02 `c33` и `c99`, л04 `k4vNwSIhtva4`, л06 `WHFL-ClHJW9a`, л10 `6_EN73xFVmBi`, л14 `UBAROSULhbwY` | анимации: бутстреп, мощность от n, подглядывание (л02), BH, нарастание выборки, рекурсия, Томпсон | кода в репозитории нет (только `l10_recursion.gif` делается `make_figures.py`); GIF уже с тёмными парами (ENV-46) | **оставить**: анимация не выражается одним SVG; вариант «статичный SVG-постер + карточка precalc» даёт ≈98 кадров × ≈46 КБ ≈ +4,5 МБ при исчерпанном лимите (§9) | 3–4 ч, не рекомендуется | — |
| E | 6 PNG-пар тяжёлых ячеек: л01 `Gf7CoFW24qyR` ×2, л09 `TwqqpRb125sI`, л12 `gen038`, П1 `6138f219`, П3 `cell-008` | графики пайплайна, растрированы из-за веса (27 МБ SVG у П3) | код пайплайна `figures/build.py` | опционально: гибридный SVG (растровая тепловая карта внутри, оси и текст вектором, `set_rasterization`) — формат артефакта, выводы не меняются; затрагивает ядро л12 и П1 только артефактами | 1,5–2 ч | ≈ без изменения |

Итого графиков не в SVG: **17** (A 2 + B 5 + C 3 + D 7); обязательный объём по смыслу заказчика — группы A–C, **10 картинок в 3 занятиях (л02, л10, л16)**, оценочно 4–6 часов; группа E — 6 пар по желанию.

### 5.2 Иллюстрации — оставить как есть

13 штук: Л02 пирамида доказательности (`c6`, 644×437) и популярная картинка ошибок I/II рода (`EKCHvEqVdW_c`, JPEG 960×720); Л05 — четыре схемы (`395534058e95`, `ed472069ee99`, `efdccde945d7` — WebP, `0d753c3908f9` — PNG); Л06 `PLDkBUOUP0_y` — схема этапов (matplotlib); Л11 `1noomfmlV61j` и `B_YHilqHAxoX` — схемы из статьи Ситимобила; Л16 `gZk8szowOJjx` — схема методов (6319×3072, 987 КБ — стоит уменьшить до ~1600 px, −≈880 КБ из `data/l16.json`); Л16 картинка 6 (`Q_KhgE4I1D-Q`, Википедия, лицензия не установлена — риск, решение за форманом: заменить своей или оформить атрибуцию); Л16 `Ru9T-SuGEa-I` — примеры funnel и forest plot.

### 5.3 Интерактив — оставить

33 карточек (30 слайдеров над кадрами + 3 слайдера над plotly-кадрами) и 10 plotly-графиков л10; проверено в браузере: слайдер меняет `src` пары light/dark, plotly строит `svg.main-svg` (до 502 трасс), заглушек 0.

## 6. Дубли

| Проверка | Результат |
|---|---|
| Байтовые пары «статичная фигура = кадр interact» (ENV-31, окно ±4, обе темы) | 6: л02 `c41`→`c40`; л04 `c35`→`c37`, `TUvTnG90daBO`→`c75`; л12 `gen017`→`gen015`; л15 `gen013`→`gen012`, `gen031`→`gen030`. Все скрыты в чтении, в DOM 6 заметок `dup-note` |
| Байтовые пары среди статичных фигур (sha256 манифестов) | 0 |
| Почти равные статичные фигуры (близость контуров ≥ 0,9) | 0 |
| Статичная фигура ↔ кадр по умолчанию interact (23 SVG-карточки, 35 пар в окне ±4) | 6 = скрытые дубли (1,000); остальные 29 — ≤ 0,064 |
| То же для 7 PNG-карточек (ENV-31 неприменим: SVG ≠ PNG) — корреляция люминанции | l01 c46↔c48 0.05; l02 c34↔E2tV7JY0ibGs 0.44; l02 c34↔2GdBVwDU2DAP 0.18; l06 gen043↔gen040 0.09; l07 89a828b83d0e↔3b8f08722a79 0.04; l09 gen007↔gen005 0.11; l12 gen009↔gen011 0.16; l12 gen009↔gen013 0.06; l13 gen015↔gen011#1 0.00; l13 gen015↔gen011#2 0.36; l13 gen015↔gen013 0.52 — дублей нет, максимум 0,52 (тот же тип графика при других параметрах) |
| Повторяющиеся текстовые выводы (≥ 30 симв.) | 0 |
| Формулировки «Статичная версия …» / «Тот же вывод на статичном графике» в markdown | 12 строк (л01, л09×2, л11, л12×4, л13, л14, л16×2): статичные фигуры показывают другие срезы параметров (близость с кадром < 0,065), дублями не являются; в л13 `yTEzGJGDNM1n` и л14 `gen030` слово «выше» корректно (фигуры стоят до интерактива) |

Вывод: ENV-179 («нет дублирующих пар») на HEAD выполнен; скрытые 6 — не дефект, а результат ENV-31.

## 7. Пустые выводы (вход для ENV-57c, инвариант ENV-177)

| Занятие | Ячейка | Что пустое | Видно читателю? |
|---|---|---|---|
| Л10 | 60 / `code-heatmap` | поток stderr с текстом `'\n'` (только пробелы (1 симв.)) — рядом есть stdout с текстом | да: пустая плашка `<pre class="stream stderr">` 51 px |
| Л10 | 63 / `code-powerloss-heatmap` | поток stderr с текстом `'\n'` (только пробелы (1 симв.)) — рядом есть stdout с текстом | да: пустая плашка `<pre class="stream stderr">` 51 px |
| все | 154 блоков `.outputs` без детей (code-ячейки без вывода) | — | нет: высота 0 |
| все | 30 `pre.precalc-text` без текста | атрибут `hidden` | нет |
| л08 | 74 / `gen119` — iframe 152 px без текста на момент замера | srcdoc ещё не загрузился; в данных таблица DataFrame 2,2 КБ и SVG-пара | нет (артефакт замера) |

Для ENV-57c: удалить пустой stderr в двух ячейках л10 (лишний `\n` в поток ошибок) — тогда видимых пустых выводов в чтении 0.

## 8. Тёмная тема и вес

- Без тёмной пары: 23 растровые вставки — все 20 base64-картинок и 3 PNG л10; в тёмной теме их яркость 0.05–0.97, медиана 0.94 (20 из 23 светлее 0,6 — белые прямоугольники на тёмной странице). После групп A–C останутся только иллюстрации; тёмные варианты дёшево сделать для иллюстраций из matplotlib (л06 `PLDkBUOUP0_y`, л10), для сторонних — сложно.
- GIF-пары: 7 из 7 перекрашиваются (яркость 0,94–0,97 → 0,10–0,12 в тёмной теме); у `l10_recursion-dark.gif` 13 кадров против 14 у светлого (расхождение `figures/restyle_gif.py`, незаметно).
- SVG-пары: текст — `<text>`, кривые — `<path>` (`svg.font.type: none`, `svg.hashsalt`), т.е. настоящее перерисовывание, не растр.
- Вес бандла `env/`: 171,23 МиБ, из них `figures/` 59,48 МиБ (статичные 22,43 + кадры 37,04) — лимит курса 60 МБ (`figures/interact.json` `course_mb`) практически исчерпан; `data/*.json` 29,14 МиБ (4,57 МиБ — base64-картинки); `vendor/plotly` 4,45 МБ; `notebooks/` 76 МиБ (assets GIF/PNG 3,75 МиБ). Любые новые кадры или SVG-пары нужно вписывать в лимит; группы A–C его уменьшают.

## 9. Вердикт

1. «Все ли графики и интерактив (кроме вставок картинок) рендерятся с помощью JS, а не взяты готовыми из ноутбука?» — **да**: 33 интерактивные карточки и 10 plotly-графиков — JS; 184 статичных фигур — SVG из `figures/`, сырых PNG-выводов ноутбука — 0. Оговорка: 17 картинок-графиков вставлены как картинки (7 base64 + 3 PNG + 7 GIF) — это единственные «готовые» графики, и именно их имел в виду заказчик.
2. «Все графики — в одном формате SVG, перерисованные из данных/кода»: сейчас SVG — 184 из 207 статичных графиков (89 %); не в SVG: A 2 (л02), B 5 (л16), C 3 (л10), D 7 GIF (анимация, оставить), E 6 PNG-пар пайплайна (опционально).
3. Дублей нет (кроме 6 скрытых ENV-31), пустых видимых выводов — 2 (л10), ошибок в выводах — 0, заглушек — 0.

## 10. Рекомендации и объём работ

Приоритет (по смыслу заказа «все графики — SVG, перерисованные кодом»):

1. **ENV-58a — л02, блок «Проблема подглядывания»** (2 картинки → SVG-пары; seed-ированная симуляция; регистрация правки markdown в слоях V2 и ENV-46). Критично: это единственный пример заказчика, находится в л02 — не ядро.
2. **ENV-58b — л16, метод Фишера** (5 картинок → SVG; числа в тексте — из вывода кода; картинка из Википедии — заменить или оформить).
3. **ENV-58c — л10, 3 PNG → SVG-пары** через `assets/make_figures.py` (самое дешёвое, можно объединить с ENV-58a в один круг).
4. **ENV-57c — пустой stderr в л10** (2 ячейки): видимых пустых выводов станет 0.
5. Не делать: перевод GIF на кадры (лимит веса, анимация); перевод интерактива; трогать иллюстрации (кроме, по решению формана, картинки из Википедии в л16 и уменьшения `gZk8szowOJjx`).
6. Опционально: гибридный SVG для 6 тяжёлых PNG-пар (E) — только формат артефакта, после решения формана о ядре л12/П1.

Риски: правки markdown в л02/л10/л16 затрагивают слои `tests/test_V2.py` (alt-тексты 21 картинки), `PINNED_EDITS_46` (`tests/test_AI_core_untouched.py`) и `tests/test_Q17.py` (целостность ноутбука 02) — регистрировать правки в этих слоях, не ослабляя тесты; в л16 числа «100 500» и «0,018» обязаны совпасть с новым выводом (правило 2); SVG-пары добавляются только через пайплайн `figures/` (лимит 60 МБ).

## 11. Инварианты для спеки (ENV-178, ENV-179)

- **ENV-178** (перечень визуализаций): для каждого занятия каждый code-вывод `image/png` имеет `figures` (SVG- или PNG-пара) или относится к карточке precalc; множество растровых вставок markdown равно перечню из §4.2 (7 GIF-пар, 3 PNG, 20 base64) — после ENV-58a/b/c перечень сокращается до иллюстраций. Детектор: добавить в markdown л02 новую `![](data:image/png;base64,…)` → красный.
- **ENV-179** (нет дублирующих пар): в окне ±4 ячейки ни одна статичная SVG-фигура не совпадает с кадром по умолчанию interact по контурам (порог 0,6), кроме помеченных `twin_of`; для PNG-карточек — корреляция люминанции < 0,8 (slow-тест, headless). Детектор: снять `twin_of` с `c41` в данных л02 → красный.
- **ENV-177** (пустые выводы, ENV-57c): в данных чтения нет stream-вывода из одних пробелов — сейчас красный на 2 ячейках л10.

Whitelist для слоёв целостности: `^reports/audit-visualizations\.md$` (и `^specs/ENV-58\.md$`, если спека будет оформлена).

## 12. Файлы

Изменён только `reports/audit-visualizations.md`. Сборка сайта в изолированном каталоге — rc 0. Скрипты аудита (не в git): `audit_data.py`, `audit_dom.py`, `check_l10_l08.py`, `dups.py`, `png_twin_check.py`, `extract_embedded.py`, `imginfo.py`, `gifdiff.py`, `embedded_context.py`, `make_report.py`; их выводы — `items.json`, `dom.json`, `empties.json`, `dups.md`, `png-twin-check.txt`, `embedded.txt`, `imginfo*.txt`, `dom-summary.md`, `data-summary.md`.
