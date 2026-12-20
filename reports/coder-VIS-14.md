# Кодер VIS-14 — ре-бейзлайн стражей ENV-46, ENV-13, ENV-31 после VIS-08a

**Задача:** VIS-14 · **спека:** `specs/VIS-14.md` · **база:** `autonomous-merged` (перед коммитом HEAD `96aad72`,
параллельная VIS-09d продолжает писаться — её файлы не тронуты).

## Что сделано (только разрешённые пути)

| Файл | Было → стало |
|---|---|
| `tests/test_ENV46.py` | ENV-91: было — по одной gif-ссылке на каждый из 7 файлов `GIFS`; стало — `GIFS` (7 файлов на диске, ENV-92/93/94/96 не изменены), `GIF_REFS` (3 ссылки: 06/14/10), `FRAME_REFS` (4 PNG-кадра: 01/02×2/04), ровно 3 gif-ссылки корпуса; проверка вынесена в чистую функцию `gif_ref_problems`/`gif_refs_of` (детектор VIS-120). ENV-95: было — фильтр `media` по `.gif` и `gifs == len(GIFS)`; стало — все theme-пары бандла без фильтра по расширению: ровно 7 (3 gif + 4 PNG-кадра), `cell.media[ref] == {light, dark}` (ровно эти ключи), путь с сохранением расширения, байт-в-байт, `ref in cell['source']`, точное множество; помощники `theme_pair_problems`/`bundle_theme_pairs`/`_theme_expected_pairs`. Докстринги ENV-91/95 — под факт. |
| `tests/test_ENV13.py` | ENV-83 обобщён с GIF на theme-кадры (GIF и PNG-кадры): 3 gif + 4 PNG-кадра = 7, `pair == {light, dark}`, пути с сохранением расширения, файлы бандла байт-в-байт равны исходникам занятия, `-light` == исходник, `-dark` != `-light`; 6 нетематических картинок — `pair is None`; `gifs >= 1` заменено точными счётчиками `{'gif': 3, 'frame': 4, 'themed': 7, 'plain': 6}`; правило — в чистой функции `env83_problems(out, lessons, expected=None)`. Проверка `l10` сохранена. ENV-81/82/84–87 не тронуты. |
| `tests/test_ENV31.py` | `KNOWN_TWINS` 6 → 3 (`('l12','gen017'): ('gen015','above')`, `('l15','gen013'): ('gen012','above')`, `('l15','gen031'): ('gen030','above')`); `NEAR_MISSES` 6 → 5 (убрана только `('l04','wpgH-4J28ndK')`); `BELOW_LESSON/BELOW_CELL = "l04", 35` → `INTERACT_NO_TWINS = "l04"` (в `parametrize`: interact есть, дублей 0, `.dup-note` нет, метка «эталон» на карточках); из `test_env31_bundle_marks_exactly_byte_equal_statics` убраны проверки `l02 c41` и `l04 TUvTnG90daBO`, распаковка скорректирована, `l12 gen017` сохранён (`stream == 1`, `_twins_of(l12) == {"17": ("gen015","above")}`, `twin_of` не на interact `gen015`); добавлен контроль l04: `c35` — interact, не фигура в манифесте, дублей 0. `marked == KNOWN_TWINS`, независимый `_expected_twins`, `NEAR_MISSES`, п. (д) — без ослабления; ссылок на удалённые id в файле нет. |
| `tests/test_VIS14.py` (новый) | VIS-120 (ENV-46 по факту: 3 gif-ссылки = 06/14/10, 7×3 gif + 4×3 PNG существуют, у 4 PNG-кадров light == исходник и dark != light, ENV-95 на 7 theme-парах; детектор возврата gif в л01/л02/л04 in-memory через `gif_ref_problems` — красный). VIS-121 (ENV-13/ENV-83: 7 темизируемых 3+4, 6 без пары, счётчики точные; детекторы: пара убрана из `media`, удалён `-dark.png` в копии бандла, подменены байты PNG-кадра — красные через `env83_problems`; полупара через `env._themed_pair` — None). VIS-122 (ENV-31: `KNOWN_TWINS` == 3, `NEAR_MISSES` == 5 фактам, удалённых id и `('l04','c35')` нет, l04 c35 — interact ось m и не фигура в манифесте; независимый пересчёт `_expected_twins` по манифестам/данным == `KNOWN_TWINS`; детектор синтетического лишнего байт-равного статика вне `KNOWN_TWINS` и подмены sha пары; границы диффа START..<закрывающий> ⊆ разрешённых путей, без «Не входит», детекторы списков и синтетической истории; без литерала числа слайдов (ENV-181), без импорта `site/build_site.py` и без перевыгонки). |
| `tests/test_ENV01.py` | В `ALLOWED_RX` блок VIS-14 дополнен до 4 строк: строка `^specs/VIS-14\.md$` уже была (24470b6), добавлены `^tests/test_VIS14\.py$`, `^reports/(coder|tester|reviewer)-VIS-14\.md$`, `^reports/cycles/VIS-14-.*\.json$`; чужие строки (включая VIS-09d) не изменены. |
| `tests/README.md` | Строка в «Историю правок» после VIS-13/VIS-09d: что изменилось в ENV-46/ENV-13/ENV-31, новый `test_VIS14.py`, +4 строки `ALLOWED_RX`; «ожидания не ослаблены, детекторы сохранены». |

## Факты (из файлов/кода, проверено кодом)

- gif-ссылок markdown в корпусе — **3**: `06 assets/l06_rollout.gif` (`<img>`), `14 assets/l14_thompson.gif` (`<img>`),
  `10 assets/l10_recursion.gif` (`![…]`).
- 7 файлов `GIFS`: 01 l01_bootstrap, 02 l02_power_n, 02 l02_peeking, 04 l04_bh, 06 l06_rollout, 14 l14_thompson,
  10 l10_recursion; **7×3 gif-файлов** на диске (`<name>.gif` + `-light.gif` + `-dark.gif`).
- PNG-кадры: **4** (`01 l01_bootstrap.png`, `02 l02_power_n.png`, `02 l02_peeking.png`, `04 l04_bh.png`), у каждого
  `-light.png` == исходник (байт-в-байт), `-dark.png` != `-light.png`; **4×3 PNG-файлов** на диске.
- Theme-пара бандла: **7** = 3 gif + 4 PNG-кадра (ENV-95 — точное множество, не только gif).
- Theme-кадры ENV-83: **7** (3 gif + 4 PNG-кадра); нетематические картинки без пары — **6**:
  `l02_evidence_pyramid.png`, `l02_pregnancy_test.jpeg`, `l05_stratified.webp`, `l05_poststrat.webp`,
  `l05_cupac.webp`, `l05_mlrate.png`.
- `KNOWN_TWINS` — **3** пары (l12 gen017 → gen015 above; l15 gen013 → gen012 above; l15 gen031 → gen030 above);
  `NEAR_MISSES` — **5** (l01 c48, l02 E2tV7JY0ibGs, l12 gen011, l12 gen024, l13 gen011); `l04 c35` —
  interact (ось `m`, `default_index` 4), не запись `figures`; удалённые статичные id — `l02 c41`,
  `l04 TUvTnG90daBO`, `wpgH-4J28ndK` (в `test_ENV31.py` не упоминаются).

## Прогоны

Контур (только Docker; лог `%TEMP%\vis14-fast.log`, до коммита — граничный тест VIS-14 пропущен, т.к. закрывающего
коммита ещё нет):

```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_ENV46.py tests/test_ENV13.py tests/test_ENV31.py tests/test_VIS14.py tests/test_ENV01.py tests/test_VIS08a.py tests/test_VIS13.py tests/test_ENV58.py -q -m "not slow" -p no:cacheprovider -rfEs
...
SKIPPED [1] tests/test_VIS14.py:444: нет коммита реализации VIS-14 (tests/test_VIS14.py ещё не закоммичен)
105 passed, 7 skipped in 200.88s (0:03:20)
```

Проверка утечек `python -m http.server 8010`: процессов с 8010 не найдено (найден только 8765 — не трогался).

Тот же контур **после коммита** (лог `%TEMP%\vis14-fast-post.log`; граничный тест VIS-14 уже выполняется):

```
...s.......................................                                 [100%]
=========================== short test summary info ============================
SKIPPED [5] tests/test_ENV26.py:371: нет headless-браузера (Chrome/Edge/Chromium): ENV-104 проверен структурно
SKIPPED [1] tests/test_VIS08a.py:720: build.py --verify требует docker-образа
106 passed, 6 skipped in 196.11s (0:03:16)
```

Нативные проверки после Docker:

```
$env:PYTHONUTF8='1'; .venv-tests\Scripts\python.exe site\build_site.py
env: lessons 24, slides 513
rc=0

.venv-tests\Scripts\python.exe design\build_tokens.py --check
design/tokens.json: OK
rc=0
```

## Расхождения со спекой

1. **START и чужие коммиты VIS-09d.** Спека (`specs/VIS-14.md`, стр. 54/84) называет START «коммит спеки
   `specs/VIS-14.md` (после закрытия VIS-09d)». Факт: `specs/VIS-14.md` добавлен коммитом `24470b6` (учёт
   VIS-09d), а ПОСЛЕ него историю продолжили чужие коммиты VIS-09d: `6ec86c1` (tests/test_VIS09d.py,
   reports/tester-VIS-09d.md, tests/README.md), `5e71809` (reports/reviewer-VIS-09d.md), `713c5dc` и `96aad72`
   (tests/test_VIS09d.py, reports/coder-VIS-09d.md, specs/VIS-09d.md). Буквальный дифф `START..<закрывающий>`
   включал бы пути из «Не входит» (tests/test_VIS09d.py, отчёты VIS-09d). Решение (по строке 84 спеки
   «согласовать START/закрывающий, не ослаблять список»): списки `ALLOWED_RX`/`FORBIDDEN_RX` не расширены;
   в дифф задачи входят только коммиты с темой `VIS-14:` в окне `START..<закрывающий>` (плюс исключение
   чисто учётных коммитов только `IMPROVEMENT-BACKLOG.md`/`docs/PROGRESS.md`); это закреплено детектором
   синтетической истории (чужой коммит VIS-09d после спеки в дифф не входит). START остаётся коммитом спеки
   `24470b6`.
2. **T.5 «+4 строки» в `ALLOWED_RX`.** Строка `r"^specs/VIS-14\.md$"` уже присутствовала в HEAD (добавлена
   `24470b6`), поэтому фактически добавлены 3 новые строки; блок VIS-14 в `ALLOWED_RX` — ровно 4 строки,
   чужие строки не изменены (это же отмечено в постановке: «`^specs/VIS-14\.md$` уже»).
3. **ENV-181.** В `tests/test_VIS14.py` и докстрингах изменённых тестов нет литерала числа слайдов.

## Границы

Ноутбуки, `figures/**`, `env/**`, `design/**`, `specs/**`, ADR, `IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md`,
`tests/test_VIS09d.py`, `tests/test_VIS13.py`, `tests/test_VIS08a.py`, `tests/test_ENV58.py`, `tests/test_ENV09.py`,
`tests/test_VIS09b.py`, `tests/test_VIS09c.py`, `research/` не трогались; перевыгонка не запускалась; коммит не
пушился.
