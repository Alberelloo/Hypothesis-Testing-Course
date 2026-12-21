# Tester · VIS-22 — слайды, круг 2 (VIS-177…VIS-182)

**Задача:** VIS-22 (`IMPROVEMENT-BACKLOG.md`), спека `specs/VIS-22.md`, ADR 0048 (дополнение VIS-22),
ADR 0047 рев. 15, ADR 0034 рев. 9. **Ветка** `autonomous-merged`, база `c57cdd0`, код и отчёт кодера —
`d9433fe…d9cda81` (10 коммитов, 89 файлов). **Роль:** тестер (лёгкий контур §7: только то, что делаем; не полный
набор и не агрегаторы). Язык — русский.

**Итог: VIS-177 PASS · VIS-178 PASS · VIS-179 PASS · VIS-180 PASS · VIS-181 PASS · VIS-182 PASS.**
Нарушенных инвариантов нет. Все 6 замечаний заказчика (футер-строка, единый кегль 32, заголовок 48, полная
ширина, план слева/без хвостов, легенды наружу) подтверждены статикой, браузерным замером (38 слайдов,
1280×900 + 1280×720/1920×1080 для строки) и геометрией SVG light+dark; ре-бейзлайн §6 проверен выборочно по
коду — проверки и детекторы не удалены и не ослаблены. Расхождения с прогнозом спеки — в §6 (все объяснены
фактом, ни одно не является подгонкой). Тестером усилены два формальных мутанта в `tests/test_VIS22.py` и
исправлены устаревшие факты в строке VIS-22 `tests/README.md` (§5).

## 1. Что проверено и вердикт по инвариантам

| Инвариант | Вердикт | Ключевые факты (независимый пересчёт тестера + тест) |
|---|---|---|
| **VIS-177** единый кегль тела, заголовок 48 > 32 | **PASS** | Токены `slide.font = {title 48, body 32, caption 20, min 20}` (lead удалён), `layout.columns_max 2`, `fill.min_ratio 0.5`; в `@tokens:slide` ровно **15** `--slide-*` (нет `font-lead`, `layout-measure-chars`), `SLIDE_VARS` в `build_tokens.py` — 15 записей; `--slide-font-title 48px`, `--slide-font-body 32px`, `--slide-font-caption 20px`; CSS тела (`p/li/td/th/strong/em/h1–h6/pre/code/.stream/.output/.error/.markdown/.katex`) = `var(--slide-font-body)`, `.deck-title …` (и `.deck-title .katex`) = `var(--slide-font-title)` (line-height 1.15), scoped-правила KaTeX удалены, хром (`.deck-footer`, `.deck-controls button`, `.deck-overflow/.deck-draft/.deck-error`) = caption, `.deck-narrow` = body; `SHRINK_VARS=['--slide-font-title','--slide-font-body']`, `SHRINK_STEP=4`, полы `min+2·4=28 / min=20` в обеих точках, лестница 48/32→44/28→40/24→36/20→32/20→28/20, caption не сжимается. **Браузер (38 слайдов):** `--slide-font-body` = 32px, `--slide-font-title` = 48px на всех; `bodySizes == [32]`, `bodyUniform = true` на всех 38 (в т.ч. inline `code` 16-5/16-14, h1–h6 тела, `.katex` в теле и в title-раскладке); `titleTextSize = 48` на всех, `title > body` строго; `.mtight ∈ [0.5·base; base)`; `minNonScript = 20` на всех. Детекторы (static+browser): title=body, body 40, возврат lead, `.katex` h3=48, литерал 18px, возврат lead-scoped правила, caption в `SHRINK_VARS`, пол title ниже N+8, `bodySizes≠body`, title=body, `.katex`≠body — красные. |
| **VIS-178** футер = строка навигации | **PASS** | `footer.appendChild(controls)` после `footer.appendChild(progress)`, `buildLayer` не кладёт controls в `layer`; `.deck-controls` — `grid-column: 3; justify-self: end; display:flex; align-items:center; gap:.5em; height:100%`, не `position: fixed`, без `z-index`; кнопки `font: inherit; font-size: var(--slide-font-caption); height:100%; box-sizing:border-box; line-height:1; white-space:nowrap; padding:0 .7em`; `.deck-footer` grid `1fr auto 1fr`, height 44, margin-top 12, border-top, caption. `body_h` по токенам = `1080−2·48−48·1.15−12−44−12 = 860.8 == SLIDE_HERO_BODY_H`; `_slide_limits()` — `title_font 48.0`, без `measure_chars`; `SLIDE_LIMIT_DEFAULTS` — `title_font 48`, без `measure_chars`. **Браузер (38 слайдов, 1280×900):** controls внутри `.deck-footer` на всех, `controlsFixed=false`, вертикальные центры block/progress/num/controls — `max|Δ| = 0` CSS px; пересечений block/progress/controls и num×controls нет; индикатора переполнения нет; футер ниже тела на всех, `footerBottom ≤ 1032` (max 1031.999); кнопка min-height 28.67 CSS px (≥24); block=section, M точек, «N / M», текущая точка/`aria-current` — по `_footer_page_problems` VIS-19 (0 проблем). **1280×720 и 1920×1080** (слайды 0/6/13/последний в 02 и 16): Δ=0, controls в футере, пересечений нет, кнопка ≥24 (28.67 / 43 CSS px), футер ниже тела и в полях; клик `#deck-to-read` переводит в чтение (`.deck-layer.deck-open` снят). Детекторы: controls вне футера/в layer, position: fixed, нет grid-column 3, `SLIDE_HERO_BODY_H=851.6`, Δ=2px, num×controls, controlsInFooter=false — красные. |
| **VIS-179** полная ширина строк | **PASS** | В токенах/`_slide_limits`/`SLIDE_LIMIT_DEFAULTS` нет `measure_chars`; нет `--slide-layout-measure-chars`; в блоке `@slide` нет `max-width` у `.markdown`/тела и нет единиц `ch`; правило `[data-layout="text"] .deck-body .markdown` отсутствует. **Браузер (38):** computed `max-width` всех `.markdown` == `none`; `.markdown` width == `.deck-cell` width (±1) на всех; на 30 text-слайдах `body.clientWidth = 1824` на всех, `md.width == body.clientWidth`, правый край markdown == правому краю тела (±1); в columns — ширина колонки; горизонтального скролла холста нет. 02-16 (χ²) — text, ширина до полей; тексты 32 без обрезки на 70%. Детекторы: возврат `measure_chars` в токены, возврат `max-width: 70ch`, `max-width` с `ch`, суженный markdown, max-width 70ch (факт), правый край не у тела — красные. |
| **VIS-180** план 02-0/16-0, title слева | **PASS** | `l02[0]` и `l16[0]` — layout `title` (title/section = H1, не изменены); source ячейки 0 совпадает с эталоном §3.5 построчно (включая H1/`**План занятия**`/пустые строки); ровно **6** пунктов (02) и **7** (16), нумерация 1..n, без `(`/`)` и двоеточий (кроме «Пример: корпус A/B-тестов компании.»), длина пункта ≤60, каждый оканчивается точкой; `text_chars` = **282 / 300** (= `build._text_chars(source)`); `metadata.slideshow` ячеек 0 не изменён; 22/16 слайдов. Слой `PINNED_EDITS_VIS22` содержит `('02','#0')` и `('16','gen000')` с sha256 нового source; счётчики VIS09C 39 / VIS09F 19+2 / VIS08A 46+4+18 / VIS20 14+9 целы. CSS: в `@slide` нет `text-align: center/right`; `.deck-canvas[data-layout="title"] { text-align: left; }`, `align-items:center` убран, title p/li → lead удалён. **Браузер:** у 02-0, 16-0, 16-12 `alignCanvas/Body/Md/Title/P/Li = left`; левый край `.markdown` title-слайдов = 47.99998 (48±1, координаты холста); на всех 38 слайдах `textAligns == ['left']` — center нигде нет. Детекторы: пункт с хвостом после двоеточия, пропавший пункт, изменённый slideshow, title снова center (CSS и факт), title не у левого поля, center в тексте, чужой sha слоя — красные. |
| **VIS-181** легенды фигур 02/16 наружу | **PASS** | 14 фигурных ячеек 02/16, SVG light+dark (28 файлов): у каждой `<g id="legend_*">` bbox не пересекает ни один `<clipPath><rect>` осей, внутри viewBox, не-легендный текст не накрыт легендой, однострочные тексты не налезают, тексты внутри viewBox — `_vis181_svg_problems == []` (0 замечаний). У `c15`, `c18`, `l16-fisher-region` легенд нет. Число групп и подписи (html.unescape) == эталону `WANT_LEGENDS`: E2t 1; 2GdB 1; uDE0 2; iGIw-1/2 по 2; JNAj 3 (χ²: `Ожидание (контроль)`, `Ожидание (тест)`, `Контроль (набл.)`, `Тест (набл.)`, `Контроль`, `Тест`, `A/A эксперимент`, `A/B эксперимент`, `Порог α`, `Эмпирическое α = 0.050`, `Мощность = 0.997`); wSzt-1/2 по 2; Cqjv-1/2 по 2; c100 1; gen048 3 (с числами −0.001/−0.007, 0.013/0.041, 0.019/0.126); b10d-estimate 1; b10d-funnel 1 (`p < 1%`, `1% < p < 5%`, `5% < p < 10%`, `p > 10%`). sha256 всех SVG light+dark == манифестам; interact-кадры `gen046__publish_rate__*` == манифесту; `min_font ≥ 13.0` (13.026; 2GdB 14.56; b10d-estimate 13.52 — по regex `font-size`). Аспекты (viewBox light): c15 2.9834, c18 3.7744, E2t 2.0615, 2GdB 2.4081, uDE0 3.0910, iGIw-1 3.0935, iGIw-2 3.0931, JNAj 1.7437, wSzt-1 3.1142, wSzt-2 3.1054, Cqjv-1 2.7504, Cqjv-2 2.7430, c100 **2.7015**, gen048 **3.3367**, b10d-estimate 1.1809, b10d-funnel **2.5841**, l16-fisher-region 1.0026. Сборка: layouts **{title 194, columns 38, text 265, hero 5}**, герои 5: `l02[6] c15`, `l02[7] c18`, `l02[20] c100`, `l16[10] gen048`, `l16[15] b10d-funnel`; `l16[13]` text; `l08[18]` text; `_recompute_layouts` по 24 колодам == данные. Отчёт `reports/viz-figures.json`: fingerprint `7b164b18…a1d0` == пересчёту, totals 203/197/6/35/400/25/1244/23, `aspect_non_d3` static **141** / interact 375, foreign_color 40/42, duplicate 9, kegel 0/0, missing_paragraph 0; `figures/viz/preview.html == render()`. **Браузер:** `_page_contract_problems/_fill_problems/_shrink_fact_problems/_figure_page_problems` — 0 проблем; `FILL_BASELINE = ∅` (min fill 0.5285 у 02-12, 0.6237 у 16-11 ≥ 0.5), `SHRUNK_OK = ∅` (кегли 48/32 без сжатия), over = ∅, `TITLE_ONLY/IMAGE_ONLY/FIGURE_TEXT_DEBT = ∅`. Детекторы: старый SVG χ² `c57cdd0:figures/l02/JNAjYPDtFpqr-light.svg` → «legend_1/2 пересекает оси» (красный); суженный viewBox (×0.6) → красный; удаление легенды (`legend_1`→`notlegend_1`) и смена подписи (`Ожидание (контроль)`→`Ожидание (контр.)`) → красные через `_vis181_legend_problems`; `_deck_layout`-мутант funnel (aspect 2.4) → hero теряется (text), факт — hero. |
| **VIS-182** каскад, границы, неослабление, ADR | **PASS** | ADR 0047 рев. **15** (D8: 15 переменных, 48/32/20, 0,5, 860,8, `slot_w = min(1824, 0,65·body_h·aspect)`, полы 28/20, нет lead/measure, `.katex`=body, футер-строка, VIS-177…182, c100/5 героев; строки 15 истории; «VIS-22: ADR — принято (ревизия 15), D1–D8»), ADR 0034 рев. **9** (D3.1: 860,8, 194/38/265/5, герои 5, `l02[20] c100`, футер = строка навигации), ADR 0048 — дополнение `### VIS-22` (48/32/20/20, 15 переменных, 860,8, 0,5, VIS-177…182, `tests/test_VIS22.py`, 194/38/265/5, 282/300). Реестр: блок `VIS-22` из 4 строк между VIS-17 и VIS-18, всего **462**, `VIS-22` не в `FROZEN`; `test_ENV01` — те же 4 строки; `test_VIS18.py` — 462. Границы: 89 файлов коммитов `VIS-22:` ⊆ `ALLOWED_RX` теста; запрещённые пути (course_viz, runner/build/restyle/palette, render.js/read.js, site/**, specs VIS-19/20, data/, research/, voice-defense, чужие ноутбуки) байт-равны базе/не в диффе; `tool_sha()` = `732dc7b6…1458`; в 02/16 изменены только source ячеек слоя VIS-22 + outputs/execution_count фигурных, `metadata.slideshow` не изменён; ядро 03/07/12/15/П1–П2 не тронуто. `test_VIS22.py` — **7 тестов**, литерала «slides N» нет (ENV-181). Детекторы: предыдущие ревизии ADR 0047/0034, удаление/лишняя строка блока VIS-22 — красные. |

## 2. Проверка расхождений с прогнозом спеки (оценка тестера)

> Сводка расхождений: c100 — 5-й hero (вариант A заказчика); Cqjv/gen048 — легенды после `tight_layout`;
> `aspect_non_d3.static` 138→141 (факт); слой VIS-22 — 12 ячеек (`gen048`); `test_VIS07`/`test_VIS08a`/
> `GUARD_ALLOWED` — сверх §4; фикстура baseline; мелкие: маркер ревизии в VIS01/09a, `adr_revision(48)=12`,
> нет `after` в отчёте, устаревшие факты в `tests/README.md` (исправлены).

1. **c100 стал 5-м hero (вариант A заказчика).** Перенос легенды под оси поднял aspect 2.2863 → 2.7015 (выше
   hero-порога 2.4697 при min_font 13.026), `text_chars = 277 ≤ 280` → `_deck_layout` даёт `hero` (слот 1512.6,
   кегль 21.9 ≥ 20). Следствие: героев **5**, layouts 194/38/265/5 (было 194/38/266/4), `l02[20]` — hero.
   **Оценка: законно** — это выбор заказчика (вариант A), факт зафиксирован в тестах/ADR/отчёте; подгонки нет
   (тест VIS-181 проверяет именно 5 героев и c100 hero, VIS-17/16/19/20/09b–09f пересчитаны). Не дефект; ревьюеру
   подтвердить, что вариант A согласован.
2. **Cqjv и gen048 — легенды создаются ПОСЛЕ `tight_layout()`.** У Cqjv (яч. 91) при `tight_layout()` после
   легенд Matplotlib 3.10 сжимал оси (aspect 4.07, налезание legend на подписи x); у gen048 (яч. 65) при
   легендах до tight_layout aspect 4.3543 → hero-фигура 1824/4.3543 = 419 px = 48.7 % тела < 55 % → нарушение
   VIS-162. Решение: снять легенды (`get_legend()` → handles/labels → `legend.remove()`), затем `tight_layout()`,
   пересоздать с теми же handles/labels: Cqjv-1/2 aspect 2.7504/2.7430, gen048 3.3367 (фигура 546.6 px =
   63.5 % тела), метки/числа совпадают с эталоном `WANT_LEGENDS` (проверено). **Оценка: законно** — это
   «при необходимости `tight_layout`/`figsize`/порядок» из §3.6 и единственный способ одновременно убрать
   легенды из осей и не ослабить VIS-162; данные/сиды/подписи не менялись. Отступление от буквального рецепта
   §3.6 (там просто «под оси» + `tight_layout`) — зафиксировано в отчёте кодера и ADR; ревьюеру учесть.
3. **`aspect_non_d3.static` 138 → 141** (+3; interact 375 без изменений). Причина — геометрия перевыгнанных
   SVG (`bbox_inches='tight'`): wSzt-1/2 3.1142/3.1054 чуть выше 3.1, Cqjv 2.7504/2.7430, gen048 3.3367;
   uDE0/iGIw перешли в D3. Фикстура `tests/fixtures/viz-figures-baseline.json`: `after=VIS-22`,
   `aspect_non_d3 141/375`; `test_VIS07`/`test_VIS08a`/`test_VIS17` читают новый baseline. **Оценка: факт
   спеки §3.7 («по факту»), не подгонка**; но это рост «сырого» счётчика на +3 против прежней базы (138) —
   ревьюеру отметить как известное следствие переноса легенд (порог D3 не менялся, храповик — от новой базы).
4. **Слой VIS-22 — 12 ячеек, не 11.** Добавлена `('16','gen048')` (яч. 65) — без переноса её легенд после
   `tight_layout` падала VIS-162 (см. п. 2). Новых ячеек нет (`new: 0`), счётчики старших слоёв не изменились
   (VIS09C 39, VIS09F 19+2, VIS08A 46+4+18, VIS20 14+9). **Оценка: законно** — необходимое расширение слоя
   ради сохранения VIS-162; отражено в `test_AI_core_untouched.py`, ADR, отчёте и `tests/README.md` (тестером
   поправлено 11→12).
5. **`test_VIS07`, `test_VIS08a`, `test_VIS16.GUARD_ALLOWED` — сверх перечня §4/§6.**
   - `test_VIS07.py` (1 строка): в множество допустимых `after` добавлен `'VIS-22'` — иначе литерал не сходится
     с фикстурой `after=VIS-22`. Не ослабление.
   - `test_VIS08a.py`: **VIS-93** — проверка «вес JSON упал после извлечения base64» перенесена на закрывающий
     коммит VIS-08a (`VIS08A_CLOSING`), т.к. на текущем дереве outputs фигурных ячеек 02 перевыполнены
     (ноутбук 02: 2 395 669 → 3 086 467 байт, PNG выше/тяжелее) и прежнее неравенство физически не может
     выполняться; на текущем дереве остались отсутствие inline-base64 (`vis93_base64_problems`), наличие
     `assets/` и ссылок. **VIS-96** — `after` + VIS-22; **VIS-97** — допуск sha слоя VIS-22 и изменений только
     `outputs/execution_count` фигурных ячеек; `test_VIS16.GUARD_ALLOWED` + `fn:test_inv_vis93_base64_moved_to_assets`
     (иначе страж VIS-16 считает правку VIS-93 ослаблением). **Оценка: оправдано фактом перевыгонки, но это
     сознательное сужение проверки на текущем дереве** (исторический вес проверяется на закрывающем коммите
     VIS-08a); ревьюеру — отдельное решение (флажок №5). Удалённых без замены проверок в диффе не найдено (по
     файлам: VIS19 +48/−25 asserts, VIS20 +5/−1, VIS09b/c/e +2/−2…+7/−7, VIS09d +10/−6, VIS09f +5/−5,
     VIS135 0/0, VIS136 +2/−2, VIS16 +9/−8, VIS11 +8/−6, VIS17 +17/−13, AI_core +23/−1 — все с заменой).
   - `tests/fixtures/viz-figures-baseline.json` — не назван в §4 (там только pilot-baseline): обновлён
     `after=VIS-22`, violations 141/375 — вынужденно, иначе падают VIS-07/08a/17; спека §3.7 требует отчёт
     по факту. Ревьюеру — подтвердить как разрешённую фикстуру (в `ALLOWED_RX` теста она есть).
6. **Прочие расхождения (мелкие, не дефекты):**
   - `tests/test_VIS01.py`/`test_VIS09a.py` — только маркер ревизии 14→15 в строках/докстрингах (§4 разрешает
     «только если маркер ревизии»).
   - Спека VIS-182 упоминает `_facts.adr_revision(48) == 1` («шапка 0048 не нумерована»): фактически
     `adr_revision(48)` возвращает **12** и до, и после VIS-22 — helper берёт первое «ревизия N» в первых 5
     строках, а это ссылка «ADR 0047 … ревизия 12» в шапке 0048. Ни один тест этого не требует; неточность
     спеки, не кода.
   - В `reports/viz-figures.json` нет поля `after` (schema 1: command/diagnostics/fingerprint/lessons/schema/
     totals/violations); `after=VIS-22` живёт в `tests/fixtures/viz-figures-baseline.json`, свежесть отчёта —
     fingerprint == пересчёту (проверено), `command` — прежняя slow-команда. Формулировка спеки «after/command
     VIS-22» выполнена по существу, не буквально.
   - В `tests/README.md` (строка истории VIS-22, написанная кодером) остались устаревшие факты: fingerprint
     `3c773ce2…`, `aspect_non_d3 static 138`, «11 ячеек», в списке ре-бейзлайнов не было `test_VIS07`/08a/
     GUARD_ALLOWED. **Исправлено тестером** в `tests/README.md` (см. §5).

## 3. Визуальная проверка (глазами)

Скриншоты пересняты тестером с финальной сборки (`site_build/env`, пересобрана `site/build_site.py` в этом прогоне;
`site_out/vis22/tmp/tester_shots.py`, `tester_shots_title16.py`, 1280×900, headless Chrome; `site_out/` ignored).
16 базовых PNG (`site_out/vis22-shots/`: `l02-01`, `l02-14`, `l02-16`, `l02-21`, `l16-01`, `l16-10`, `l16-13`,
`l16-15` × light/dark) пересняты заново с финальной сборки (сверены глазами; `l02-16-light` — побайтово тот же
sha256 `bf73d61a…`, что у файла кодера), плюс сняты title-слайды
(`l02-00-title`, `l16-00-title`, `l16-12-title` × light/dark — 6 файлов; при съёмке l16-0 сделан полный
переход через `about:blank`, т.к. навигация только по hash не перезагружает колоду; проверено `.deck-title`
и `.deck-num` «1 / 16»).

| Слайд | Что видно (light/dark) | Сверка с замечаниями |
|---|---|---|
| **02-16 (χ²)** | Заголовок «χ²-тест» 48 слева; легенды: `Ожидание (контроль)/Ожидание (тест)/Контроль (набл.)/Тест (набл.)` **под первыми двумя панелями**, `Контроль/Тест` под второй, `A/A…/Мощность = 0.997` под третьей — ни одна не накрывает столбцы, линии ожиданий, подписи категорий/осей; текст 32, строки до правого поля; футер — одна строка (block слева, точки+«17 / 22» по центру, стрелки+«К ячейке в чтении» справа). | Замечание 3 закрыто; сравнение с «было» `site_out/vis21-look/l02-16-chi2.png` (легенды поверх столбцов, строки ~70 % ширины, стрелки отдельной fixed-строкой ниже) — разница видна. |
| **16-15 (funnel)** | Легенда `p < 1% / 1% < p < 5% / 5% < p < 10% / p > 10%` **справа от осей** (вне правого субплота), funnel/точки не накрыты; заголовок слева, body 32, футер-строка; hero-фигура крупная (аспект 2.5841, hero сохранён). | Замечание 3; в dark — те же позиции (светлые заливки областей значимости — прежний стиль VIS-17, не менялся). |
| **16-10 (gen048)** | **Три легенды** — по одной под каждой из трёх панелей (`Не опубликовано/Опубликовано/Мета-оценка …/Простое среднее …` с числами −0.001/−0.007, 0.013/0.041, 0.019/0.126), вне осей, не накрывают точки/подписи; hero, фигура ~63.5 % тела. | Замечание 3 закрыто; VIS-162 не ослаблен. |
| **02-14 (t-test-2)** | Четыре панели, легенды под своими панелями (Контроль/Тест; A/A…Мощность = 0.941/0.780 и т.п.), без наложений; текст 32; заголовок слева. | Замечание 3; сетка columns не сломана. |
| **02-00 / 16-00 (план)** | Заголовок слева (48), «**План занятия**» и **6** пунктов (02) / **7** пунктов (16) — слева, короткие, без скобок/хвостов после двоеточий; левый край по полю; футер-строка. | Замечание 6 закрыто; списки дословно §3.5. |
| **16-12 (разделитель)** | Title-слайд «Пример: корпус A/B-тестов компании» слева, абзацы body 32, формула `θ = ln(p_B/p_A)`, `e^θ − 1` — body-кегль; футер-строка. | Замечание 6/2: `.katex` в title-раскладке = 32 (не lead/48). |
| **02-01, 16-01, 16-13, 02-21** | Title 48 слева, body 32 единый (включая `strong`, inline-код, `h2/h3` в теле, `.katex`), футер — одна строка; 16-13 — forest-plot с легендой справа от осей (без изменений VIS-17), 02-21 — полные строки. | Замечания 1, 2, 4, 5 закрыты. |

Честно: «одна идея на фигуру» и эстетика — не машинный критерий, оценка выше визуальная; машинные инварианты
(§1) — отдельно. Тёмная тема: контраст легенд проверен по SVG — текст легенд `#e8eaed` (тема), заливки
маркеров — цвета данных; видимых наложений/обрезок на скриншотах нет.

## 4. Прогоны (лёгкий контур)

Окружение: Windows, `.venv-tests` (Python 3.13.3, pytest 9.2.0), Chrome headless; `TEMP=TMP=TMPDIR=site_out/vis22/tmp`.
Перед браузерными прогонами проверено: чужих `python -m http.server 8010` нет (работают только два чужих
`http.server 8765` — не трогались). После прогонов в корне `tmp*` нет.

### 4.1. Нативные прогоны

```
> .venv-tests\Scripts\python.exe design\build_tokens.py --check
design/tokens.json: OK
TOKENS_RC=0
```

```
> .venv-tests\Scripts\python.exe site\build_site.py
lessons: 24
playbook pages: 5
bank pages: 9
env: lessons 24, slides 512
BUILD_RC=0
```

```
> .venv-tests\Scripts\python.exe -m pytest tests/test_VIS22.py -q -m "not slow and not aggregator" -p no:cacheprovider
.......                                                                  [100%]
7 passed in 84.77s (0:01:24)
EXIT_CODE=0
```
(лог `site_out/vis22/tmp/tester-vis22-native-final.log`; до усиления мутантов было `7 passed in 124.49s (0:02:04)`
— тот же результат, отличалось только время.)

```
> .venv-tests\Scripts\python.exe -m pytest tests/test_VIS19.py -q -k "vis159 or vis162 or vis163 or vis164 or vis165" -p no:cacheprovider
..........                                                               [100%]
10 passed, 6 deselected in 66.05s (0:01:06)
VIS19_RC=0
```
(выбраны и static, и браузерные из vis159/162/163/164/165: `_PAGE_JS`/`page_facts` — тот же замер, что
использует `test_VIS22.py`.)

```
> .venv-tests\Scripts\python.exe -m pytest tests/test_VIS18.py -q -p no:cacheprovider
........................                                                 [100%]
24 passed in 29.44s
VIS18_RC=0
```

### 4.2. Docker (`course-tests:latest`, без Chrome — 5 браузерных тестов `test_VIS22.py` skip)

Команда (одинаковая для всех прогонов ниже):
`docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS22.py tests/test_ENV01.py tests/test_VIS18.py -q -m "not slow and not aggregator" -p no:cacheprovider -rfEs`

До усиления мутантов (тест-файл кодера, дерево без правок тестера):
```
ssss.s..................................................                 [100%]
51 passed, 5 skipped in 238.98s (0:03:58)
EXIT_CODE=0
```
(5 skipped — `test_VIS22.py` браузерные: VIS-177/178/179/180/181-browser; покрыты нативным прогоном.)

Прогон с **незакоммиченными** правками тестера (`tests/test_VIS22.py` + `tests/README.md` в рабочем дереве):
```
FAILED tests/test_VIS18.py::test_vis158_diff_within_spec_and_required_paths
E       AssertionError: дифф VIS-18 вне §2.1: ['tests/test_VIS22.py']
1 failed, 50 passed, 5 skipped in 174.35s (0:02:54)
```
Причина — та же гонка, что у кодера: `_vis18_changed_paths()` добавляет к диффу VIS-18 модификации рабочего
дерева (`git diff --name-only`), а `tests/test_VIS22.py` в `VIS18_ALLOWED_DIFF` не входит. После коммита
VIS-22 рабочее дерево чистое → путь исчезает; проверено контрольным прогоном (§4.3).

### 4.3. Контрольный прогон на чистом дереве после коммита тестера («VIS-22: тесты VIS-177…VIS-182 и отчёт тестера»)

Нативный:
```
> .venv-tests\Scripts\python.exe -m pytest tests/test_VIS22.py -q -m "not slow and not aggregator" -p no:cacheprovider
.......                                                                  [100%]
7 passed in 90.17s (0:01:30)
VIS22_RC=0
> .venv-tests\Scripts\python.exe -m pytest tests/test_VIS18.py -q -p no:cacheprovider
........................                                                 [100%]
24 passed in 27.31s
VIS18_RC=0
```

Docker, дерево чистое (после коммита тестера):
```
ssss.s..................................................                 [100%]
=========================== short test summary info ============================
SKIPPED [1] tests/test_VIS22.py:398: нет headless-браузера (Chrome/Edge/Chromium): браузерная проверка пропущена
SKIPPED [1] tests/test_VIS22.py:526: нет headless-браузера (Chrome/Edge/Chromium): браузерная проверка пропущена
SKIPPED [1] tests/test_VIS22.py:643: нет headless-браузера (Chrome/Edge/Chromium): браузерная проверка пропущена
SKIPPED [1] tests/test_VIS22.py:796: нет headless-браузера (Chrome/Edge/Chromium): браузерная проверка пропущена
SKIPPED [1] tests/test_VIS22.py:1016: нет headless-браузера (Chrome/Edge/Chromium): браузерная проверка пропущена
51 passed, 5 skipped in 232.55s (0:03:52)
DOCKER_EXIT_CODE=0
```
(лог `site_out/vis22/tmp/tester-vis22-docker-commit.log`; 5 skipped — браузерные тесты `test_VIS22.py`, покрыты
нативным прогоном выше.) Итог Docker на финальном чистом дереве: **51 passed, 5 skipped, 0 failed** (test_VIS22 +
test_ENV01 + test_VIS18).

## 5. Что сделал тестер (файлы и зачем)

Разрешённая зона правок тестера: `tests/test_VIS22.py`, `tests/README.md`, `reports/tester-VIS-22.md`.
Реализация, ноутбуки, фигуры, спеки, ADR, бэклог, PROGRESS — не трогались. Ре-бейзлайн-тесты не менялись.

1. **`tests/test_VIS22.py` — усилены два формальных мутанта (ожидания не ослаблены, тестов по-прежнему 7):**
   - VIS-177: мутант «возврат lead-scoped правила» раньше был условным (`if 'var(--slide-font-lead)' in css` —
     выражения в текущем CSS нет, ветка не исполнялась). Теперь безусловно вставляется
     `font-size: var(--slide-font-lead);` в `.deck-canvas[data-layout="title"] .deck-body` и проверяется, что
     `_vis177_static_problems` краснеет (детектор `--slide-font-lead` в блоке `@slide`).
   - VIS-181: добавлен помощник `_vis181_legend_problems(svg_text, want)` (число групп `legend_*` и наборы
     подписей через html.unescape == эталону `WANT_LEGENDS`); все 14 фигур проверяются им (то же, что раньше
     делал inline-цикл). Мутанты «удалить легенду» (`legend_1`→`notlegend_1`) и «сменить подпись»
     (`Ожидание (контроль)`→`Ожидание (контр.)`) теперь реально прогоняются через детектор и обязаны быть
     красными (раньше проверялось лишь `labels != прежним` — тавтология).
   После правок: нативный `7 passed in 84.77s`, Docker-прогон на чистом дереве — §4.3.
2. **`tests/README.md` — исправлены устаревшие факты в строке истории VIS-22** (кодер писал её до финальной
   перевыгонки): fingerprint `3c773ce2…` → `7b164b18…`; `aspect_non_d3 static 138` → `141`; «слой VIS-22,
   11 ячеек» → «12 ячеек — включая `gen048`»; в список ре-бейзлайнов добавлены `test_VIS07`, `test_VIS08a`
   (VIS-93/96/97), `test_VIS16.GUARD_ALLOWED`; добавлена фраза о тестере VIS-22 (усиление мутантов).
3. **`reports/tester-VIS-22.md`** — этот отчёт.

## 6. Что не проверялось (и почему)

- Полный Docker-блок из 21 файла (54 мин) и полный нативный набор — не повторялись (лёгкий контур §7; код
  и логи кодера: 364 passed / 51 skipped / 0 failed на финальном дереве, контрольный прогон 5 упавших по
  гонке — `5 passed in 436.60s`; нативные падения AI core — Windows-артефакты среды). Принято по логам
  кодера с оговоркой о гонке его Docker-прогона.
- `test_VIS16 -k vis147/vis150`, `test_AI_core_untouched -k vis22/env43` точечно не перезапускались (были
  зелёные у кодера; слой VIS-22 проверяется в `test_VIS22.py` VIS-180/182: записи, sha, счётчики старших
  слоёв, `PINNED_EDITS_VIS22` 12 ячеек; `test_VIS18.py` — 24 passed).
- `figures/build.py --lesson 02|16 --verify` в Docker не перезапускался (манифесты/свежесть проверяются
  тестами VIS-181: sha SVG/interact == манифесту, `_manifest_ok`/verify — по логам кодера: 0 проблем; в
  `test_VIS17` VIS-153 freshness — нативный прогон не входил в лёгкий контур).
- Агрегаторы/`-m slow` (пересборка отчёта) — не запускались; отчёт проверен по fingerprint == пересчёту,
  totals/violations, preview == render() (в VIS-181).
- Визуальная приёмка обеих тем — по скриншотам (не автоматизируется); «одна идея на фигуру» — суждение
  ревьюера.

## 7. Вывод

VIS-177…VIS-182 подтверждены; сборка (`env: lessons 24, slides 512`), токены, тест `test_VIS22.py` (7 тестов),
VIS-19 (выборка) и VIS-18 зелёные; Docker-прогон `test_VIS22 + test_ENV01 + test_VIS18` на чистом дереве — §4.3.
Расхождения §6 спеки приняты как объяснённые фактом; отдельного решения ревьюера заслуживают: (а)
`test_VIS08a` VIS-93 (перенос проверки веса на закрывающий коммит) + `GUARD_ALLOWED`; (б) фикстура
`viz-figures-baseline.json` и рост `aspect_non_d3.static` 138→141; (в) 12-я ячейка слоя `gen048` и перенос
легенд Cqjv/gen048 после `tight_layout`; (г) c100 hero (вариант A). Нарушенных инвариантов и ослабленных
проверок тестер не выявил.
