# L01-07 — отчёт кодера

**Спека:** `specs/L01-07.md` v1.0. **Ветка:** `l01-07`, worktree `.course-tools/work/l01-07`.
Только HTC; синхронизация Teacher/student/Lectoria на этом этапе не выполнялась.

## Что сделано

- **Ноутбук 01 — 70 ячеек, структура не менялась:**
  - [16] `v5-01-se-loglog` — blockquote из трёх абзацев (первый `**Что показывает вывод.** `);
    все три абзаца образуют один синий бокс в чтении (существующий `applyBoxes`, без правок `render.js`);
    описания осей/пунктира/`c/\sqrt{n}` удалены.
  - [20]/[22] — заменены ровно на обычные фразы §2.2 (без box-вводных и лишних фраз).
  - [25] `ds0xVrHNmdZI` — удалено `(как в нормальном ДИ)`, шаг 3 и формула ДИ сохранены.
  - [29] `rWVQEMQKDMKY` — DGP `lognormal(mean=0.0, sigma=0.5, size=n)`, `n=500`, остальной контракт L01-06
    сохранён; 2 PNG. Фактический stdout: `n = 500`, `sigma = 0.50`, `S_hat = 1.00`, `se_hat = 0.03`,
    t-статистик 1000, двойной ДИ `(0.93, 1.09)` шириной `0.16`, перцентильный `(0.94, 1.07)` шириной
    `0.13`, отношение `1.22`, оба накрывают `1.00`.
  - [30] `v3-01-double` — ровно 2 абзаца: box с фактическими числами и «Мы видим разницу, т.к. …»
    (студентизация `se*`/`t*`); блоки «Почему разница есть»/«Зачем это нужно»/«Честная оговорка»,
    цена `B_1·B_2` и старые числа удалены.
  - [55] `l01-04-ab-verdict` — удалены «Почему бутстреп» и «Оговорка»; последний абзац заменён на
    «**Проверка валидности критерия.**» (что и как считаем: ошибка I рода A/A ≈5%, мощность A/B ≥80%).
  - [56] `l01-04-ab-aa` — A/A-блок без изменений; в power-блоке `n_pow = 2000`; фактический stdout:
    A/A 0.057/0.063, мощность 0.900/0.917.
  - [57] `l01-04-when` — ровно два абзаца «**Ошибка I рода (A/A).**» и «**Мощность (A/B с эффектом).**»
    с параметрами/результатами/интерпретацией; таблица заменена точным текстом §5/11.1 (9 методов,
    `• `-пункты через `<br>`), запрещённые добавки отсутствуют.
  - Остальные ячейки, включая мини-демо [59]–[69], не менялись.
- **Реестры/тесты:** `tests/p106_registry.json` (l01: 70 cells, only_removed=25, changed=[16,20,22,25,29,30,55,56,57],
  visible_sha256 пересчитан, total_visible=1751, numcheck_before, ported без изменений);
  `tests/l0104_registry.json` (70 cells, notebook_meta_sha256, новый `ported_outputs["rWVQEMQKDMKY"]`
  i=29/base_i=31); `tests/test_ENV01.py` — whitelist-расширение L01-07.
  Новый `tests/test_L01_07.py` (INV-L0107-01…07); актуализированы `tests/test_L01_06.py` (10 verdict,
  blockquote [16], точные [20]/[22], новые double/power/таблица, headless 10 боксов: у [16] 3 `<p>`,
  у остальных 1, [20]/[22] без бокса) и `tests/test_L01_04.py` (убрано ожидание удалённой «Оговорки»).
  `env/*`, ADR, README, `test_P1_06.py`, `test_ENV40.py`, `test_AI_core_untouched.py`, `test_V1.py`,
  `test_L01_01.py`, `test_ENV26.py` — не менялись.
- **Примечание:** для подтверждения токена `0.5` из [30] по stdout [29] в [29] добавлена строка
  `sigma = 0.50` (переменная `sigma = 0.5`); требуемые метки печати и значения сохранены. Все
  десятичные токены [30] подтверждаются stdout [29]; токены [57] — stdout [56]/[54].

## Команды и фактические результаты

Все прогоны — с `TEMP/TMP/TMPDIR` внутри `site_out/L01-07`; AI-core с `--basetemp` на коротком subst-пути
внутри `site_out`.

| Команда | rc | Результат |
|---|---:|---|
| перевыполнение (`execute_notebook(..., backend=None, lesson='01')`) | 0 | 70 ячеек, 129.0 с, 0 error; сохранены свежие выводы (2 PNG double, 1 PNG ab-calc) |
| `python site/build_site.py` | 0 | 24 занятия, 503 слайда; l01 — 70 ячеек, 21 слайд, `frames`=0 |
| `python env/build.py --check` | 0 | «Итог: 24 из 24 ok» |
| `pytest tests/test_L01_07.py -q -m "not slow"` | 0 | 7 passed, 1 deselected (13.13 с) |
| `pytest tests/test_L01_07.py tests/test_L01_06.py tests/test_L01_04.py -q -m "not slow"` | 0 | 26 passed, 3 deselected (21.57 с; после финальной правки headless-теста) |
| `pytest tests/test_L01_04.py tests/test_L01_06.py tests/test_L01_07.py -q -k "l0104_07 or l0106_07 or l0107_07"` | 0 | **3 passed** (306.75 с; свежий stdout всех code-ячеек = сохранённому) |
| `pytest tests/test_P1_06.py tests/test_ENV40.py tests/test_ENV26.py -q -m "not slow and not aggregator"` | 0 | **30 passed**, 18 deselected (61.93 с) |
| `pytest tests/test_L01_01.py -q -k "block_section or cluster_section"` | 0 | 2 passed |
| `pytest tests/test_AI_core_untouched.py -q --basetemp=R:\b` | 0 | 17 passed |
| `pytest tests/test_V1.py -q -m "not slow and not aggregator" -k "not corpus_total"` | 0 | 27 passed, 4 deselected |

## Давние красные / вне задачи

- F7: 6×`test_L01_01`, `test_ENV01E` (чужой `.github/workflows/publish_versions.yml`), 2 счётчика `test_V1`
  (`189 != 192`, `200 != 203`) — не чинились.
- Синхронизация Teacher/student и проверка Lectoria (§12) не выполнялись — задача in progress.
