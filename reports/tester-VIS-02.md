# Тест-отчёт VIS-02

**Задача:** VIS-02 (типографика A: Inter + JetBrains Mono) · **Спека:** `specs/VIS-02.md` · **Роль:** тестер (`tester-vis02`) ·
**Ветка:** `autonomous-merged` · **HEAD кодера:** `8bc9d6c` · **База границ:** `31027a8` (закрывающий коммит VIS-01),
**коммит спеки / старт диффа VIS-02:** `a550ae1` · **База содержимого:** `dace30a` · **Дата:** 2026-12-18.
**Окружение:** Docker `course-tests:latest` (Python 3.12.16, pytest 9.2.0) — прогоны pytest; нативно
`.venv-tests\Scripts\python.exe` — только `design/build_tokens.py --check` и `site/build_site.py`. Ничего не
устанавливалось.

## Сводка
- Инварианты VIS-02, проверяемые в этой задаче: **VIS-4** (структурный + сборка), **VIS-5** (исполняемость),
  **границы** задачи. **VIS-6** (кегль ≥ 13 px) и **VIS-7** (aspect) в VIS-02 **не проверяются** — вне задачи
  (VIS-02b / VIS-06), тестов на них в `tests/test_VIS02.py` нет (сказано в `tests/README.md` и в отчёте кодера).
- Тестов в `tests/test_VIS02.py`: **12** (было 10 у кодера; добавлены 2 детектора — мутанты VIS-4 и заморозка
  закрывающим коммитом). В `tests/test_VIS01.py`: **33** (было 32; добавлен детектор мутанта шрифтовой пары VIS-3).
- Итог по инвариантам: VIS-4 — **PASS**, VIS-5 — **PASS**, границы — **PASS**, VIS-3 ре-бейзлайн — **PASS**,
  регресс — **PASS**. **Итоговый вердикт тестера: ALL_PASS.**
- Прогон (a), Docker, чистое дерево `8bc9d6c` (до правок тестера, 9 файлов задания):
  `169 passed, 24 skipped in 284.63s` (скипы — только `tests/test_ENV28.py`, docker-id; 0 failed).
- Прогон после правок тестера (Docker): `test_VIS02.py + test_VIS01.py` — **45 passed** (12 + 33);
  `test_VIS02.py -v` — **12 passed** (ни одного skip).
- Нативно: `design/build_tokens.py --check` → `design/tokens.json: OK`, rc=0; `site/build_site.py` →
  `env: lessons 24, slides 510`, rc=0.
- Прогон (b) после коммита тестера (`tests/test_VIS02.py tests/test_ENV01.py`, чистое дерево) — команда и
  результат в разделе «Прогон (b) после коммита» (лог `%TEMP%\vis02-b.log`).
- Что изменено тестером: `tests/test_VIS02.py` (вынесены проверяющие функции `_vendor_font_problems`,
  `_font_face_problems`, добавлен детектор мутантов VIS-4, детектор заморозки закрывающим коммитом, проверка
  `plotly-theme.js` в бандле), `tests/test_VIS01.py` (вынесена `vis3_blocks_problems`, добавлен детектор мутанта
  шрифтовой пары VIS-3), `tests/README.md` (строка `test_VIS02.py`: детекторы и «VIS-6/VIS-7 вне VIS-02»),
  этот отчёт. Реализация (`env/`, `figures/`, `design/`), ADR, бэклог, PROGRESS не правились.

## По инвариантам

### VIS-4: в бандле нет внешних ссылок на шрифты; файлы `env/vendor/fonts/*` — из `vendor.json` с sha256; `@font-face` согласован с реестром; мутанты ловятся
- Тесты (`tests/test_VIS02.py`):
  - `test_inv_4_vis4_vendor_fonts_registered_and_hashed` (стр. 185–198) + `_vendor_font_problems` (стр. 134–182);
  - `test_inv_4_vis4_font_face_declarations_in_app_css` (стр. 269–277) + `_font_face_problems` (стр. 201–266);
  - `test_inv_4_vis4_detector_mutants_vendor_and_font_face_caught` (стр. 280–328) — добавлен тестером;
  - `test_inv_4_vis4_typography_tokens_and_plotly_theme` (стр. 331–357);
  - `test_inv_4_vis4_built_bundle_carries_fonts` (стр. 360–381) — с проверкой `plotly-theme.js` бандла (добавлена
    тестером).
- Статус: **PASS** (5 тестов).
- Оценка качества теста:
  - **Реестр и файлы** (`_vendor_font_problems`): по записи на каждый файл `fonts/*` (8 woff2 + 2 лицензии), нет
    дублей/осиротевших файлов, `sha256` записи = фактическому файлу, `license == 'SIL OFL 1.1'`, версии
    Google `21`/`24` и GitHub `4.1`/`2.304`, `url` gstatic/`https://`; плюс пины размеров 8 woff2 (сумма 248 036 Б)
    и sha256 Inter latin `7607354f…`. Числа не набраны руками в тесте «на веру»: размеры/sha256 сверяются с диском.
  - **`@font-face`** (`_font_face_problems`): 8 объявлений до `:root,`; семейство, `font-weight` (Inter `100 900`,
    JetBrains Mono `100 800`), `font-display: swap`, `font-style: normal`, `format('woff2')`; ровно один
    относительный `src: url(...)`, путь разрешается **в `env/vendor/fonts/`** к существующему файлу из списка
    семейства, файл не объявлен дважды, `unicode-range` содержит диапазон сабсета; связка с `vendor.json`; нет
    `http://`/`https://`, внешних `url()` и `@import`.
  - **Бандл**: `built_site.out/env/css/app.css` — 8 `@font-face`, все relative-url разрешаются в
    `env/vendor/fonts/` бандла, sha256 файлов бандла = записям `vendor/vendor.json` бандла, `app.css` и
    `plotly-theme.js` бандла без `http(s)://`.
  - **Токены/plotly**: `themes.*.font/mono` = стекам Inter/JetBrains Mono, `roles.plotly.*.font.family = 'font'`,
    `font.size = 13`; в трёх блоках `app.css` новые `--font`/`--mono` (3+3 вхождения); регион `@tokens`
    `plotly-theme.js` содержит `family` и `size` в обеих темах; `design/build_tokens.py --check` rc=0.
  - **Мутанты (добавлено тестером)**: на копии `env/vendor` в `tmp_path` ловятся: битый sha256 в записи, удалённая
    запись (файл без записи), изменённый байт фактического файла, осиротевший `fonts/Orphan.woff2`; на тексте
    `app.css` — внешний `url('https://…')` и `url('../vendor/fonts/Missing.woff2')`. Чистая копия даёт `[]`
    (детектор не «всегда красный»).
  - `test_ENV01A_vendor_json` (sha256 каждой записи, нет осиротевших файлов) и `test_ENV01A_css_js_no_external`
    входят в прогон (a)/(b) и зелёные.
- Код (ключевые проверки, `tests/test_VIS02.py`):
  ```python
  # _vendor_font_problems (стр. 134–182)
  entries = {e['file']: e for e in data if isinstance(e, dict) and str(e.get('file', '')).startswith('fonts/')}
  expected = {'fonts/' + n for names in FONT_FILES.values() for n in names} | {'fonts/' + n for n in LICENSE_FILES}
  actual = {p.relative_to(vendor_dir).as_posix() for p in (vendor_dir / 'fonts').rglob('*') if p.is_file()}
  ...
  if e['sha256'] != _sha256(path):
      problems.append(f'{rel}: sha256 в vendor.json ≠ фактическому файлу')

  # _font_face_problems (стр. 201–266)
  if 'http://' in text or 'https://' in text:
      problems.append('внешняя ссылка в app.css')
  ...
  target = (css_dir / url).resolve()
  if target.parent != font_dir.resolve():
      problems.append(f'{family}: {url!r} ведёт не в {font_dir}')
  ...
  pin = UNICODE_PIN[_subset_of(target.name)]
  if pin not in urange:
      problems.append(f'{target.name}: unicode-range без {pin!r}')

  # детектор мутантов (стр. 280–328)
  victim.write_bytes(original[:-1] + bytes([original[-1] ^ 1]))
  problems = _vendor_font_problems(vendor)
  assert any('Inter-latin.woff2' in p and 'sha256' in p for p in problems), problems
  ...
  ext = css.replace(src, "url('https://fonts.gstatic.com/s/inter/Inter-latin.woff2')", 1)
  problems = _font_face_problems(ext, APP_CSS.parent, FONT_DIR, vendor_files)
  assert any('внешн' in p for p in problems), problems
  ```
- Лог (`%TEMP%\vis02-v.log`, Docker):
  ```
  tests/test_VIS02.py::test_inv_4_vis4_vendor_fonts_registered_and_hashed PASSED [  8%]
  tests/test_VIS02.py::test_inv_4_vis4_font_face_declarations_in_app_css PASSED [ 16%]
  tests/test_VIS02.py::test_inv_4_vis4_detector_mutants_vendor_and_font_face_caught PASSED [ 25%]
  tests/test_VIS02.py::test_inv_4_vis4_typography_tokens_and_plotly_theme PASSED [ 33%]
  tests/test_VIS02.py::test_inv_4_vis4_built_bundle_carries_fonts PASSED   [ 41%]
  ============================= 12 passed in 36.36s ==============================
  ```

### VIS-5: подпроцесс с `font_manager.addfont` находит Inter и JetBrains Mono; без `addfont` — NOT FOUND
- Тесты (`tests/test_VIS02.py::test_inv_5_vis5_*`, стр. 386–467):
  - `test_inv_5_vis5_findfont_finds_both_families_after_addfont` (стр. 423–433);
  - `test_inv_5_vis5_without_addfont_is_not_found` (стр. 436–440) — отрицательный детектор;
  - `test_inv_5_vis5_figures_fonts_metadata` (стр. 443–467).
- Статус: **PASS** (3 теста).
- Оценка качества теста: положительный сценарий — **свежий подпроцесс** `python -c`, который сначала вызывает
  `fm.fontManager.addfont(f)` для каждого `figures/fonts/*.ttf` (как это сделает `figures/runner.py` в VIS-02b),
  затем `fm.findfont(FontProperties(family=...), fallback_to_default=False)` для `Inter` и `JetBrains Mono`;
  результат обязан быть файлом в `figures/fonts/` из списка TTF семейства. Отрицательный сценарий — тот же
  свежий подпроцесс **без** `addfont`: оба семейства `NOT FOUND` (это доказывает, что зелёный VIS-5 — заслуга
  файлов репозитория, а не системной установки). Тесты не помечены skip и не используют сеть/установку. В образе
  `course-tests` тест реально исполнялся: в `vis02-v.log` **12 passed, 0 skipped**, оба теста — `PASSED`.
  Метаданные `figures/fonts/fonts.json`: 6 TTF (bytes/sha256/cyrillic_ok/версии 4.1 и 2.304), лицензии с sha256,
  сумма 2 220 840 Б; `manifest.json` в `figures/fonts/` отсутствует (glob `figures/*/manifest.json` = 24).
- Код:
  ```python
  VIS5_POSITIVE = r'''
  import glob, json
  from matplotlib import font_manager as fm
  files = sorted(glob.glob("figures/fonts/*.ttf"))
  for f in files:
      fm.fontManager.addfont(f)
  out = {}
  for fam in ("Inter", "JetBrains Mono"):
      try:
          out[fam] = fm.findfont(fm.FontProperties(family=fam), fallback_to_default=False)
      except Exception:
          out[fam] = "NOT FOUND"
  print("RESULT=" + json.dumps(out))
  '''
  # VIS5_NEGATIVE — то же без addfont; тест требует {'Inter': 'NOT FOUND', 'JetBrains Mono': 'NOT FOUND'}
  ```
- Лог (`%TEMP%\vis02-v.log`, Docker):
  ```
  tests/test_VIS02.py::test_inv_5_vis5_findfont_finds_both_families_after_addfont PASSED [ 50%]
  tests/test_VIS02.py::test_inv_5_vis5_without_addfont_is_not_found PASSED [ 58%]
  tests/test_VIS02.py::test_inv_5_vis5_figures_fonts_metadata PASSED       [ 66%]
  ============================= 12 passed in 36.36s ==============================
  ```

### Границы задачи: дифф VIS-02 ⊆ разрешённых путей, «Не входит» не затронуто, конец заморожен закрывающим коммитом
- Тесты (`tests/test_VIS02.py`):
  - `test_inv_vis4_boundary_task_diff_within_allowed_and_no_forbidden` (стр. 523–537);
  - `test_inv_vis4_boundary_detectors_lists` (стр. 540–559);
  - `test_inv_vis4_boundary_detector_synthetic_history` (стр. 585–602);
  - `test_inv_vis4_boundary_closing_commit_freezes_end` (стр. 605–625) — добавлен тестером.
- Статус: **PASS** (4 теста).
- Оценка качества теста: база границ — `31027a8`, старт диффа задачи — коммит спеки `a550ae1`; между ними 22
  унаследованных пути чужих задач (ENV-68, VIS-09, принятие ADR 0047) — тест это учитывает: изменения VIS-02 =
  `git diff --name-only a550ae1 <закрывающий коммит>`, проверяются ⊆ `ALLOWED_RX` спеки и пуст `FORBIDDEN_RX`
  («Не входит»: `figures/runner.py`, `figures/rc/`, `figures/style/*`, heavy/interact/timeouts, `tests/exec_helpers.py`,
  `figures/build.py`, `figures/restyle*.py`, `figures/palette.py`, `figures/fix_dark_svg.py`, 24 манифеста, файлы
  фигур, ноутбуки, `env/build.py`, `env/*.html`, `env/css/*` кроме `app.css`, `env/js/*` кроме `plotly-theme.js`,
  `tests/test_ENV46.py`/`ENV28`/`V8`, `site/build_site.py`, ADR, PROGRESS/бэклог). Полный дифф
  `31027a8..<закрывающий>` допускает только унаследованные пути `31027a8..a550ae1` ∪ разрешённые VIS-02.
  **Закрывающий коммит** определяется как первый коммит после базы, добавивший `tests/test_VIS02.py`
  (`_closing_commit`, стр. 480–486): на текущей истории это `8bc9d6c` (коммит кодера), поэтому правки тестера после
  него в замороженный дифф задачи не входят (урок VIS-01). Детектор на синтетической истории (стр. 605–625)
  доказывает: правка после закрывающего коммита (в т.ч. запрещённый `figures/build.py` и правка самого
  `tests/test_VIS02.py`) в дифф задачи не попадает, хотя в диффе до HEAD есть; запрещённый путь внутри диапазона
  ловится `in_forbidden`. Списки проверены отдельным тестом (вне разрешённых `README.md`,
  `figures/fonts/manifest.json`; все перечисленные «Не входит» матчатся `FORBIDDEN_RX`; разрешённые пути — нет).
- Прямая сверка (фактический дифф):
  - `git diff --name-only a550ae1 8bc9d6c` — **30 путей**, все в «Разрешённых путях» (design/build_tokens.py,
    design/tokens.json, env/css/app.css, env/js/plotly-theme.js, env/vendor/vendor.json, 10 файлов
    env/vendor/fonts/*, 9 файлов figures/fonts/*, reports/coder-VIS-02.md, tests/README.md,
    tests/fixtures/vis-01-app-css-baseline.json, tests/test_ENV01.py, tests/test_VIS01.py, tests/test_VIS02.py);
    ни одного пути из «Не входит».
  - `git diff --name-only 31027a8 8bc9d6c` — 49 путей = 22 унаследованных (`31027a8..a550ae1`) + 30 VIS-02 − 3
    пересечения по путям, изменённым и до, и в VIS-02 (tests/README.md, tests/test_ENV01.py, tests/test_VIS01.py).
  - `VIS-6`/`VIS-7` в `tests/test_VIS02.py` не упомянуты и не проверяются.
- Код:
  ```python
  def _closing_commit(cwd=ROOT, base=BASE):
      out = _git('log', '--format=%H', '--reverse', f'{base}..HEAD', '--', 'tests/test_VIS02.py', cwd=cwd)
      ...
      return lines[0] if lines else None

  def test_inv_vis4_boundary_closing_commit_freezes_end(tmp_path):
      repo, (base, start, task, _) = _synthetic_repo(tmp_path / 'frozen', [
          ('base', ['README.md']), ('spec', ['specs/VIS-02.md']),
          ('task', ['tests/test_VIS02.py', 'design/tokens.json']),
          ('later', ['tests/test_VIS02.py', 'figures/build.py'])])
      assert _closing_commit(cwd=repo, base=base) == task
      task_paths, full_paths = _task_and_full_paths(cwd=repo, base=base, start=start)
      assert task_paths == ['design/tokens.json', 'tests/test_VIS02.py'], task_paths
      ...
      assert 'figures/build.py' in _paths(base, 'HEAD', cwd=repo)      # дефект с HEAD воспроизведён
      assert 'figures/build.py' not in full_paths
  ```
- Лог (`%TEMP%\vis02-v.log`, Docker): 4 теста границ — `PASSED` (строки 9–12 итогового вывода выше,
  `12 passed in 36.36s`).

### VIS-3 (ре-бейзлайн VIS-02): 28 цветовых пар = базе, `font`/`mono` — новые; тесты не ослаблены; детектор мутанта шрифтовой пары
- Тесты (`tests/test_VIS01.py`, стр. 501–670 + `vis3_blocks_problems` стр. 515–537, детектор стр. 549–568):
  - `test_inv_3_vis3_fixture_equals_base_parse`;
  - `test_inv_3_vis3_app_css_palette_unchanged`;
  - `test_inv_3_vis3_detector_mutated_font_and_color_pairs_are_caught` — добавлен тестером;
  - `test_inv_3_vis3_tokens_equal_fixture`;
  - `test_inv_3_vis3_transfer_is_byte_exact_vs_base`;
  - `test_inv_3_vis3_light_mplstyle_is_seaborn_whitegrid`, `test_inv_3_vis3_palette_data_in_notebooks`.
- Статус: **PASS** (7 тестов; все 33 теста `test_VIS01.py` зелёные в Docker).
- Оценка качества теста: ре-бейзлайн **не ослаблен**:
  - фикстура сверяется с независимым объектом `git show dace30a:env/css/app.css`: замена ровно `font`/`mono`,
    `changed == ['font', 'mono']` в каждом из трёх блоков, 30/30/30 пар;
  - текущий `app.css`: имена/порядок пар = базе, каждый цветовой токен = значению базы, `font`/`mono` = новым
    стекам, блоки = фикстуре, `system == dark`;
  - `themes.*` = фикстуре и шрифтовые пары = новым значениям; `list(tokens)` (топ-ключи) не изменён;
  - байт-точность: от `:root,` число строк то же, отличаются ровно 6 строк `--font:`/`--mono:` (индент и хвост
    строки проверяются; `changed == ['font', 'mono'] * 3`); `plotly-theme.js` вне региона = базе, в регионе к двум
    строкам `font` добавлены только `family` (стек Inter) и `size: 13`; `dark.mplstyle` = базе;
    `light.mplstyle` существует; seaborn-проверка не скипнута.
  - Детектор (добавлен тестером): мутант `--font` светлой темы → чужой стек и мутант `--bg` светлой темы в
    реальном `app.css`, разобранном генератором, ловятся (`'font' in problems`, `'bg' in problems`); исходный
    файл проблем не даёт. Это закрывает требование «детектор мутанта на шрифтовую пару».
- Код:
  ```python
  def vis3_blocks_problems(blocks, base, fx_blocks, font_values):
      ...
      for (name, value), (base_name, base_value) in zip(blocks[block], base[block]):
          if name in font_values:
              if value != font_values[name]:
                  problems.append(f'{block}: {name} = {value!r}, ожидалось {font_values[name]!r}')
          elif value != base_value:
              problems.append(f'{block}: {name} = {value!r} ≠ базе {base_value!r}')
      ...
  def test_inv_3_vis3_detector_mutated_font_and_color_pairs_are_caught():
      ...
      blocks = gen.parse_palette_blocks(text.replace(old_font, f'--font: {MONO_STACK};', 1))
      problems = vis3_blocks_problems(blocks, base, fx, FONT_PAIR_VALUES)
      assert problems and any('font' in p for p in problems), problems
  ```
- Лог (`%TEMP%\vis02-pre-b2.log`, Docker, `test_VIS02.py + test_VIS01.py`): `45 passed in 43.97s`; в прогоне (a)
  (чистое дерево, до правок) все 32 теста `test_VIS01.py` также зелёные.

### VIS-6 / VIS-7 — вне VIS-02 (VIS-02b / VIS-06)
- `tests/test_VIS02.py` не содержит проверок VIS-6 (кегль ≥ 13 px в light-SVG) и VIS-7 (aspect фигур из списка
  D3): grep по `VIS-6|VIS-7|vis6|vis7` — совпадений нет; новых тестов на них нет и они не «зеленеют» на
  непроверенном инварианте.
- Это сказано в `tests/README.md` (строка `tests/test_VIS02.py`: «VIS-6 (кегль ≥ 13 px) и VIS-7 (aspect) в VIS-02
  не проверяются — их момент проверки после VIS-02b и VIS-06, тестов на них в `tests/test_VIS02.py` нет») и в
  `reports/coder-VIS-02.md` (разделы «Т.4» и «Что не делалось (VIS-02b)», п. 2).
- Статус: **N/A в VIS-02** (перенос момента проверки: VIS-6 — после VIS-02b, VIS-7 — после VIS-06; зафиксировать
  в бэклоге — форман).

### Регресс
- Прогон (a), Docker, чистое дерево `8bc9d6c` (`%TEMP%\vis02-a.log`):
  `tests/test_VIS02.py tests/test_VIS01.py tests/test_ENV01.py tests/test_ENV10.py tests/test_ENV23.py
  tests/test_ENV34e_b.py tests/test_ENV56b.py tests/test_ENV28.py tests/test_ENV46.py -q -m "not slow"
  -p no:cacheprovider -rfEs`:
  ```
  SKIPPED [24] tests/test_ENV28.py:262: build.py --verify сверяет id docker-образа
  169 passed, 24 skipped in 284.63s (0:04:44)
  ```
  Пропуски — только 24 docker-id в `test_ENV28.py` (норма). `test_VIS01.py` — 32 теста на момент прогона (имя
  VIS-22-теста `test_inv_4_vis22_adr_is_accepted_with_decisions` на месте), `test_ENV01.py` (в т.ч.
  `test_ENV01A_vendor_json`, `test_ENV01A_css_js_no_external`, `test_ENV01E_diff_within_whitelist`) — зелёный;
  `VIS-1`, `VIS-2`, `VIS-22`, `VIS-23а` (хеш инструмента/24 манифеста), `VIS-24` — зелёные без изменения логики
  (дифф `tests/test_VIS01.py` от `a550ae1` затрагивает только VIS-3 и docstring VIS-3).
- После правок тестера (Docker, `%TEMP%\vis02-pre-b2.log`): `tests/test_VIS02.py tests/test_VIS01.py` —
  **45 passed in 43.97s** (12 + 33; `test_VIS01.py` теперь 33 теста).
- Нативно (`%TEMP%\vis02-native.log`):
  ```
  --- build_tokens --check ---
  design/tokens.json: OK
  tokens_rc=0
  --- build_site ---
  lessons: 24
  playbook pages: 5
  bank pages: 9
  env: lessons 24, slides 510
  site_rc=0
  ```

## Расхождения с кодером / спекой
1. **`url('../vendor/fonts/…')` вместо `url('fonts/…')` из Т.2.** Файлы лежат в `env/vendor/fonts/`, `app.css` —
   в `env/css/`, бандл копирует `env/css` и `env/vendor` рядом (`env/build.py::build_bundle`), поэтому
   `url('fonts/…')` вёл бы в несуществующий `env/css/fonts/`. Относительный путь `../vendor/fonts/…` корректен;
   тест VIS-4 проверяет, что разрешённый путь лежит в `env/vendor/fonts/` и файл существует (и в репозитории, и в
   бандле). Расхождение с буквой спеки оправдано и зафиксировано в отчёте кодера (п. 1).
2. **База границ `a550ae1` вместо `31027a8` для диффа задачи.** Между `31027a8` (закрытие VIS-01) и `a550ae1`
   (спека VIS-02) лежат чужие задачи (ENV-68, VIS-09, принятие ADR 0047): `git diff --name-only 31027a8 a550ae1`
   — 22 пути, среди них ADR 0047, `specs/VIS-09.md`, отчёты ENV-68, `tests/test_Q29.py` — они не входят в
   «Разрешённые пути» VIS-02, а ADR 0047 в «Не входит». Тест считает дифф VIS-02 как `a550ae1..<закрывающий>`
   (⊆ разрешённые + нет «Не входит»), а весь дифф от `31027a8` — как `унаследованные(31027a8..a550ae1) ∪
   разрешённые VIS-02` (факт: 30 путей задачи, все разрешённые; 49 путей полного диффа). Это расхождение с буквой
   п. 5 критериев приёмки/Т.6 спеки (там осталось `31027a8`), но не с намерением: без учёта чужих коммитов
   требование невыполнимо. Зафиксировано в docstring теста, `tests/README.md` и отчёте кодера (п. 2).
3. **`font.size` для plotly = 13 px.** Спека оставила число на кодера (открытый вопрос); выбрано 13 px (порог
   читаемости ≥ 13 px, D3). Тест закрепляет `roles.plotly.*.font.size == 13` и наличие `size: 13` в регионе;
   независимо от VIS-6 (matplotlib-SVG). Принято.
4. **Исправление `render_app_css` в `design/build_tokens.py`.** При удлинении значения токена терялся перевод
   строки (три объявления `--font`/`--mono`/`--figure-bg` сливались). Файл в разрешённых путях спеки; `--check`
   rc=0, VIS-1 зелёный, идемпотентность генератора и байт-точность VIS-3 подтверждают отсутствие побочных
   эффектов. Принято.
5. **`VIS-3` plotly-регион.** Т.3 меняет регион `@tokens` `plotly-theme.js` (добавлены `family`/`size`), поэтому
   байт-эквивалентный тест VIS-3 переформулирован: вне региона файл = базе `dace30a`, в регионе к двум строкам
   `font` добавлены только `family` (стек Inter) и `size: 13`. Не ослабление: допуск перечисляет ровно
   разрешённые строки, а `changed == ['font', 'mono'] * 3` для `app.css` жёстко фиксирует 6 строк. Принято.
6. **Версии лицензий в `vendor.json` (`4.1`/`2.304`) и `url` — raw GitHub.** Т.1 задаёт Google `21`/`24` для
   woff2; для лицензий версия релиза источника и закреплённый тег — осмысленно, тест это допускает
   (`in ('4.1', '2.304')`, `https://`). Принято.
7. **`unicode-range` перенесён на две строки.** Валидный CSS; парсер теста нормализует пробелы/переводы строк.
   Принято.
8. **Мелкое (тестер):** в `ALLOWED_RX` теста VIS-02 нет `docs/PROGRESS.md`/`IMPROVEMENT-BACKLOG.md`, которые спека
   перечисляет в «Разрешённых путях» с пометкой «только форман»; они внесены в `FORBIDDEN_RX`. Для VIS-02 это не
   мешает: закрывающий коммит заморожен на `8bc9d6c`, обновления формана пойдут после него и в дифф задачи не
   войдут. Не является провалом инварианта; отмечено для ревьюера.

## Прогон (b) после коммита
Команда (Docker, чистое дерево после коммита тестера; лог `C:\Users\Ivano\AppData\Local\Temp\vis02-b.log`):
`tests/test_VIS02.py tests/test_ENV01.py -v -m "not slow" -p no:cacheprovider -rfEs`.
Результат (дословные последние строки) — в финальном сообщении тестера и в логе `vis02-b.log`.

## Итог
**ALL_PASS** по VIS-4, VIS-5, границам, ре-бейзлайну VIS-3 и регрессу; VIS-6/VIS-7 — вне VIS-02 (VIS-02b / VIS-06)
и в `tests/test_VIS02.py` не проверяются. Провалов нет.
