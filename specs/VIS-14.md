> **Отменено ADR 0061** (P1-06: презентационный слой удалён).

# VIS-14 · Ре-бейзлайн стражей ENV-46, ENV-13, ENV-31 после VIS-08a (без ослабления)

**Статус:** спека. **Трудоёмкость:** S. **Зависит от:** VIS-08a (закрыта).
**Зарегистрировано:** 2026-12-20. База — `autonomous-merged` (`10ed737` — регистрация VIS-14; на момент разведки HEAD `b615f1d` — VIS-09d, в дереве чужие незакоммиченные правки VIS-09d — не трогать).

## Зачем
VIS-08a по факту изменила корпус 01/02/04: 4 GIF заменены PNG-кадрами с парой тем (`assets/<stem>.png` + `-light.png`/`-dark.png`), сняты 4 статичных дубля, у которых были пары `KNOWN_TWINS`. Четыре стража остались на прежних ожиданиях (Docker-прогон на `b615f1d`, `tests/test_ENV46.py tests/test_ENV13.py tests/test_ENV31.py -m "not slow"`: **4 failed, 15 passed, 5 skipped**):
- `test_ENV46.py::test_env91_no_embedded_gifs_and_files_are_referenced`, `::test_env95_bundle_has_theme_pairs`;
- `test_ENV13.py::test_env83_gif_has_light_dark_pair`;
- `test_ENV31.py::test_env31_bundle_marks_exactly_byte_equal_statics`.

Задача — **ре-бейзлайн без ослабления**: ожидания = факту на диске, проверки сохраняются и там, где факт изменился, становятся точнее (пары для PNG-кадров, точные множества), детекторы обязательны. Реализация (`env/build.py`, `_themed_pair`/`_mark_twin_figures`) уже верна — не меняется.

## Границы
**Разрешённые пути (правки только здесь):**
- `tests/test_ENV46.py` — Т.1 (gif-ссылки = факту, theme-пары бандла);
- `tests/test_ENV13.py` — Т.2 (ENV-83: пары gif **и** PNG-кадров);
- `tests/test_ENV31.py` — Т.3 (`KNOWN_TWINS`/`NEAR_MISSES`/контроль l04/проверки удалённых ячеек);
- `tests/test_VIS14.py` — **новый** (VIS-120…122 + детекторы + границы);
- `tests/test_ENV01.py` — **только** +4 строки в `ALLOWED_RX` (Т.5);
- `tests/README.md` — строка в «Историю правок» (Т.6); `specs/VIS-14.md` (этот файл);
- `reports/coder-VIS-14.md`, `reports/tester-VIS-14.md`, `reports/reviewer-VIS-14.md`, `reports/cycles/VIS-14-*.json`.

**Не входит (не править):** реализация (`env/**`, `figures/**`, `design/**`, `course_viz/**`, `site/**`), ноутбуки, `figures/**` (перевыгонка не запускается), `tests/test_VIS08a.py`, `tests/test_ENV09.py`, `tests/test_ENV21.py`, `tests/test_ENV58.py`, `tests/test_ENV67.py`, `tests/test_ENV68.py`, `tests/test_VIS09b.py`, `tests/test_VIS09c.py`, `tests/test_VIS13.py`, прочие `specs/**` (кроме этого файла), ADR, `IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md`, `reports/viz-figures.json`, `tests/test_AI_core_untouched.py`, `tests/test_V1.py`, `tests/test_VIZ_figures.py`, `tests/test_VIS06.py`.

## Факты разведки (было → стало; числа — из файлов/кода, проверено 2026-12-20)
**`tests/test_ENV46.py`**
- `GIFS` (стр. 42–43) — 7 файлов: `01 l01_bootstrap`, `02 l02_power_n`, `02 l02_peeking`, `04 l04_bh`, `06 l06_rollout`, `14 l14_thompson`, `10 l10_recursion`. Все 7×3 gif-файлов (`<stem>.gif` + пара тем) **остались на диске**; ENV-92/93/94/96 зелёные.
- GIF-ссылок в markdown корпуса — **3**: `06 assets/l06_rollout.gif` (`<img>`), `14 assets/l14_thompson.gif` (`<img>`), `10 assets/l10_recursion.gif` (`![…]`). 4 бывших GIF заменены кадрами: `01 assets/l01_bootstrap.png`, `02 assets/l02_power_n.png`, `02 assets/l02_peeking.png`, `04 assets/l04_bh.png`; у каждого есть `-light.png`/`-dark.png`; факт: `-light.png` байт-в-байт равен исходному `<stem>.png`, `-dark.png` отличен.
- `test_env91…` (стр. 106–125) идёт по `GIFS` и ждёт по одной ссылке на каждый: падает стр. 122 `('01','l01_bootstrap',[])` (и стр. 125 — 7 файлов не сойдутся с 3 ссылками).
- `test_env95…` (стр. 174–192) фильтрует `media` по `.gif`: в бандле 7 theme-пар (3 gif + 4 PNG-кадра), gif-счётчик = 3, а `gifs == len(GIFS)` ждёт 7 (стр. 192). ENV-95 должен проверять **все 7** theme-пар.

**`tests/test_ENV13.py`**
- ENV-83 (стр. 145–165): стр. 152–154 для не-gif требует `pair is None` → падает на `('l01','assets/l01_bootstrap.png')`. `env/build.py::_themed_pair` (стр. 926–930) универсален по расширению, поэтому PNG-кадры получают пару.
- В корпусе **7** темизируемых картинок (3 gif + 4 PNG-кадра); картинок без пары — **6**: `02 assets/l02_evidence_pyramid.png`, `02 assets/l02_pregnancy_test.jpeg`, `05 assets/{l05_stratified.webp,l05_poststrat.webp,l05_cupac.webp,l05_mlrate.png}`. Стр. 163 `gifs >= 1` — слабо; стр. 164–165 — `l10_recursion-light.gif == l10_recursion.gif`.

**`tests/test_ENV31.py`**
- `KNOWN_TWINS` (стр. 45–52): было 6 пар; после VIS-08a помечены ровно **3** (падение стр. 196 `marked == KNOWN_TWINS`): `('l12','gen017'): ('gen015','above')`, `('l15','gen013'): ('gen012','above')`, `('l15','gen031'): ('gen030','above')`. Ушли `('l02','c41')`, `('l04','c35')`, `('l04','TUvTnG90daBO')`.
- Важно: `l04 c35` теперь — **ячейка interact** (`figures/l04/manifest.json` → `interact` запись `c35`, ось `m`, индекс 35), а не статичный двойник; удалённые статичные id — `l02 c41`, `l04` старый `c35` (до сдвига), `TUvTnG90daBO`, `wpgH-4J28ndK`. Не банить строку `c35` глобально.
- `NEAR_MISSES` (стр. 54–55): убрать только `('l04','wpgH-4J28ndK')` (удалён); остальные (`l01 c48` — позиционный id без `metadata.id`, `l02 E2tV7JY0ibGs`, `l12 gen011`, `l12 gen024`, `l13 gen011`) существуют и не помечены.
- Стр. 57 `BELOW_LESSON, BELOW_CELL = "l04", 35` устарело: «ниже»-двойников не осталось; l04 — interact (3), дублей 0. Проверка «ниже» остаётся в синтетическом тесте стр. 211–249 и токенах рендера.
- Стр. 199–208: `l02["c41"]` (202, 204) и `l04 "TUvTnG90daBO"` (205–206) после ре-бейзла `KNOWN_TWINS` дадут `KeyError`/`StopIteration` — переписать; печать `l12 gen017` (207–208) остаётся (из оставшихся близнецов `stream` есть только у неё; `text/html`-таблиц нет).

## Требуемый результат
**Т.1 — `tests/test_ENV46.py` (VIS-120).** Разделить списки: `GIFS` (7 файлов на диске — ENV-92/93/94/96 не менять), `GIF_REFS` (3 ссылки: `06 l06_rollout`, `14 l14_thompson`, `10 l10_recursion`) и `FRAME_REFS` (4 PNG-кадра: `01 l01_bootstrap`, `02 l02_power_n`, `02 l02_peeking`, `04 l04_bh`); docstring ENV-91/95 — под факт. **ENV-91**: нет `data:image/gif`; каждая из 3 `GIF_REFS` — ровно одна markdown-ссылка в своём занятии, файл существует и начинается с `GIF87a`/`GIF89a`; множество всех gif-ссылок корпуса точно равно 3 (возврат gif в 01/02/04 или новая — красная). **ENV-95**: не фильтровать по `.gif` — проверять все theme-пары бандла: ровно 7 (3 gif + 4 PNG-кадра), `cell.media[ref] == {light, dark}` (ровно эти ключи), путь = `asset_base + stem + '-{theme}' + suffix`, файлы бандла байт-в-байт равны файлам пары в занятии, `ref in cell['source']`; точное равенство множества 7. Сбор gif-ссылок/проверку вынести в чистую функцию, чтобы детектор VIS-120 прогнал её на in-memory копии ноутбука с возвращённым `<img src="assets/l01_bootstrap.gif">` и получил красный.

**Т.2 — `tests/test_ENV13.py` (VIS-121).** ENV-83: у каждого **theme-кадра** (gif или PNG-кадр) есть пара light/dark в данных и бандле; у нетематических картинок пары нет (docstring — под это). Точные факты: gif-ссылок 3, PNG-кадров с парой 4, всего 7; для каждой темизируемой ссылки: `pair` == `{light, dark}`, пути `asset_base + stem + '-{theme}' + suffix`, файлы бандла байт-в-байт равны исходникам пары, `-light` байт-в-байт равен исходному `<stem><suffix>` (включая `l10_recursion.gif`), `-dark` отличен от `-light`; для остальных 6 локальных картинок — `pair is None`; `gifs >= 1` заменить на точные 3/4/7. Проверку `l10` (164–165) сохранить (покрывается общим правилом). Правило ENV-83 вынести в чистую функцию-помощник (список проблем), чтобы детектор VIS-121 прогнал её на синтетике/копии: PNG-кадр без `-dark`/без пары в `media`/с чужими байтами → ошибка; полупара не подхватывается (синтетика ENV-85 зелёная). ENV-81/82/84–87 не менять.

**Т.3 — `tests/test_ENV31.py` (VIS-122).** `KNOWN_TWINS` — ровно 3 пары (l12 gen017, l15 gen013, l15 gen031), удалить три ушедшие строки; `NEAR_MISSES` — без `('l04','wpgH-4J28ndK')`; «шесть» → «три». `BELOW_LESSON/BELOW_CELL` заменить на контроль `INTERACT_NO_TWINS = "l04"` (в `parametrize`: interact есть, дублей 0, `.dup-note` нет, метка «эталон» на карточках); ниже-направление не выдумывать (синтетический тест + токены рендера). В `test_env31_bundle_marks_exactly_byte_equal_statics` убрать проверки `l02 c41` и `l04 TUvTnG90daBO` (201–206), скорректировать распаковку; сохранить `l12 gen017` (фигура скрыта, `stream`-печать осталась: `sum(stream) == 1`, `twin_of` только на паре, не на interact `gen015`). `marked == KNOWN_TWINS`, независимый `_expected_twins`, `NEAR_MISSES`, пункт (д) — без ослабления; ссылок на удалённые id в коде не остаётся.

**Т.4 — `tests/test_VIS14.py` (новый; VIS-120…122 + детекторы + границы).**
- **VIS-120**: `test_ENV46.py` зелёный по факту: 3 gif-ссылки ровно в 06/14/10; все 7×3 gif-файлов и 4×3 PNG-файлов существуют; 4 PNG-кадра: light == исходник, dark != light; детектор возврата `<img src="assets/l01_bootstrap.gif">` (in-memory мутация ноутбука 01, через помощник ENV-46) — красный.
- **VIS-121**: `test_ENV13.py` зелёный по факту: 7 темизируемых (3 gif + 4 PNG-кадра), 6 без пары; все пары light/dark на месте и байт-в-байт; детектор — удаление `-dark.png`/пары в `media`/подмена байтов PNG-кадра → красный (через помощник ENV-83); полупара не подхватывается.
- **VIS-122**: `test_ENV31.py` зелёный по факту: `KNOWN_TWINS` == 3 парам; независимый пересчёт по манифестам/ноутбукам == `KNOWN_TWINS`; в `KNOWN_TWINS`/`NEAR_MISSES` нет `l02 c41`, `l04 TUvTnG90daBO`, `wpgH-4J28ndK`, пары `('l04','c35')`; `l04 c35` — interact, не фигура; детектор синтетического байт-равного статика вне `KNOWN_TWINS` (ловится `env/build._mark_twin_figures`/`_expected_twins`, сравнение с `KNOWN_TWINS` красное). **Границы**: дифф `START..<закрывающий VIS-14>` ⊆ «Разрешённые пути», путей из «Не входит» нет; детекторы списков и синтетической истории (по образцу VIS-107); `START` — коммит спеки `specs/VIS-14.md` (после закрытия VIS-09d), закрывающий — коммит с темой `VIS-14:`; без `slides <число>` (ENV-181), без `site/build_site.py` и перевыгонки.

**Т.5 — `tests/test_ENV01.py`: +4 строки `ALLOWED_RX`.** Изменяемые тесты уже покрыты (на `b615f1d`): `^tests/test_ENV46\.py$` (528, 743), `^tests/test_ENV13\.py$` (546), `^tests/test_ENV31\.py$` (601, 642), `^tests/test_ENV01\.py$` (447), `^tests/README\.md$` (572). Новых — ровно четыре (после блока VIS-09d, стр. 1063–1066, перед `]`):
```python
    # VIS-14 (ре-бейзлайн стражей ENV-46/ENV-13/ENV-31 после VIS-08a): спека, тест-контроль, отчёты, циклы.
    r"^specs/VIS-14\.md$",
    r"^tests/test_VIS14\.py$",
    r"^reports/(coder|tester|reviewer)-VIS-14\.md$",
    r"^reports/cycles/VIS-14-.*\.json$",
```

**Т.6 — `tests/README.md`.** Строка в «Историю правок» после записей VIS-13/09d: VIS-14 — ENV-46 (3 gif-ссылки + 4 PNG-кадра, ENV-95 на 7 theme-парах), ENV-13/ENV-83 (3 gif + 4 PNG-кадра, 6 без пары), ENV-31 (`KNOWN_TWINS` 6→3, `NEAR_MISSES` без `wpgH-4J28ndK`, l04 — контроль), новый `test_VIS14.py`, +4 строки `ALLOWED_RX`; «ожидания не ослаблены, детекторы сохранены».

## Критерии приёмки
1. 4 упавших теста зелёные: `test_ENV46.py::test_env91_no_embedded_gifs_and_files_are_referenced`, `test_ENV46.py::test_env95_bundle_has_theme_pairs`, `test_ENV13.py::test_env83_gif_has_light_dark_pair`, `test_ENV31.py::test_env31_bundle_marks_exactly_byte_equal_statics`.
2. Целые `test_ENV46.py`, `test_ENV13.py`, `test_ENV31.py` (быстрый набор) зелёные; ре-бейзлайн не ослабил проверок: точные множества/числа (`==`, не `>=`), байт-равенство пар, независимый пересчёт близнецов; детекторы VIS-120/121/122 красные на мутациях.
3. `tests/test_VIS14.py` (VIS-120…122 + границы) зелёный; без `slides <число>`; дифф `START..<закрывающий VIS-14>` ⊆ разрешённых путей.
4. `tests/test_ENV01.py::test_ENV01E_diff_within_whitelist` зелёный (4 новые строки); чужие строки `ALLOWED_RX` (включая VIS-09d) не изменены.
5. Быстрый регресс: `test_ENV46.py`, `test_ENV13.py`, `test_ENV31.py`, `test_VIS14.py`, `test_ENV01.py`, `test_VIS08a.py`, `test_VIS13.py`, `test_VIS09d.py`; slow не гоняются, `site/build_site.py` вручную не запускается (фикстура `built_site` в tmp — часть прогона), перевыгонка не запускается.

## Инварианты
- **VIS-120** (ENV-46 зелёный, факт + детектор). В markdown корпуса ровно 3 gif-ссылки (06/14/10), `data:image/gif` нет; 3 gif-файла и их пары существуют, 7×3 gif-файлов на диске; ENV-95 проверяет все 7 theme-пар бандла (3 gif + 4 PNG-кадра) байт-в-байт, точное множество; детектор возврата gif-ссылки в 01/02/04 (in-memory мутация) — красный. ENV-92/93/94/96 не ослаблены.
- **VIS-121** (ENV-13/ENV-83 зелёный, факт + детектор). 7 темизируемых картинок: 3 gif + 4 PNG-кадра; у каждой `{light, dark}` в данных и бандле, пути с сохранением расширения, байт-в-байт с файлами занятия, `-light` == исходник, `-dark` != `-light`; 6 нетематических — `pair is None`; счётчики точные (3/4/7); детектор (PNG-кадр без `-dark`/без пары/с подменой байтов) — красный; ENV-81/82/84–87 не изменены.
- **VIS-122** (ENV-31 зелёный, факт + детектор + границы). `KNOWN_TWINS` == 3 фактам (l12 gen017, l15 gen013, l15 gen031), без `l02 c41`, `l04 TUvTnG90daBO`, `wpgH-4J28ndK`, `('l04','c35')`; `NEAR_MISSES` без wpgH; `l04 c35` — interact; независимый пересчёт == `KNOWN_TWINS`; детектор синтетического лишнего байт-равного статика и подмены пары — красный; дифф `START..<закрывающий VIS-14>` ⊆ разрешённых путей, запрещённых путей нет; детекторы списков и синтетической истории.

## Риски
- **Не ослабить**: нельзя уменьшить `GIFS` до 3 (потеряются ENV-92/93/94/96 для 4 файлов на диске) или свести ENV-95 к gif (потеряются PNG-пары); проверять все 7 theme-пар и 7 gif-файлов.
- **`l04 c35`** — теперь interact; не добавлять в удалённые id и не проверять его отсутствие. Удалённые статичные id — `l02 c41`, `l04 TUvTnG90daBO`, `wpgH-4J28ndK`.
- **`NEAR_MISSES`**: убрать только `('l04','wpgH-4J28ndK')`; `l01 c48` — позиционный id, не удалять.
- **Детекторы**: мутации — в памяти/на tmp-копиях, не в репозитории; не заменять проверку на «зелёный тест» без факта.
- **Параллельная VIS-09d**: `tests/test_VIS13.py` и `tests/test_ENV01.py` правит другой кодер; VIS-14 добавляет в ENV01 только 4 строки в конец `ALLOWED_RX`, чужие строки не трогает; `tests/test_VIS13.py` вне разрешённых путей. `START` — коммит спеки после закрытия VIS-09d; если в диапазон попал чужой коммит — согласовать START/закрывающий, не ослаблять список.
- **ENV-181**: в `test_VIS14.py` и докстрингах нет литерала `slides <число>`. **Факты**: `GIF_REFS`/`FRAME_REFS`/`KNOWN_TWINS` — замороженные факты из файлов; при расхождении сверять с ноутбуками/манифестами, не подгонять. **Не трогать** untracked `research/` и `specs/VIS-08b.md`.

## План
1. Кодер: Т.1 `test_ENV46.py`, Т.2 `test_ENV13.py`, Т.3 `test_ENV31.py` (+ помощники для детекторов).
2. Кодер: Т.4 `tests/test_VIS14.py` (VIS-120…122 + детекторы + границы), Т.5 `ALLOWED_RX`, Т.6 README.
3. Тестер: 4 упавших теста + целые файлы + `test_VIS14.py`; детекторы (возврат gif, PNG-пара без dark/с подменой, лишний близнец); регресс `test_ENV01.py`, `test_VIS08a.py`, `test_VIS13.py`, `test_VIS09d.py`; перевыгонка и `site/build_site.py` вручную не запускаются.
4. Ревьюер: PASS по критериям (не «тесты зелёные»); один коммит `VIS-14: …`; PROGRESS/бэклог — форман.

## Что НЕ делается
- Не меняются ноутбуки, `env/**`, `figures/**`, `design/**`, `course_viz/**`, `site/**`, `reports/viz-figures.json`, `tests/test_VIS08a.py`, `tests/test_ENV09/21/58/67/68.py`, `tests/test_VIS09b/c.py`, `tests/test_VIS13.py`.
- Не перевыгоняются фигуры, не удаляются/не добавляются файлы `assets/`/`figures/`, не запускается `site/build_site.py` вручную, не меняются ADR, `IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md`.
- Не ослабляются ENV-81/82/84–87, ENV-92/93/94/96, (д) ENV-31 и независимый пересчёт близнецов.
