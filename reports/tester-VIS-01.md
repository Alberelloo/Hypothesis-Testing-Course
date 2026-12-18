# Тест-отчёт VIS-01

**Задача:** VIS-01 (круги 2–3) · **Спека:** `specs/VIS-01.md` · **Роль:** тестер (`tester-vis01`) · **Ветка:** `autonomous-merged` ·
**HEAD:** этап 1 — `1b4523d` + правки тестов; этап 2 — `3f8be76` (правки тестера и отчёт этапа 1 закоммичены форманом);
**круг 3 — `1a81c3b`** (исправление по ревью: docstring `figures/palette.py` и генератора, ADR 0047 рев. 4; отчёт этапа 2 закоммичен
форманом в `53f67de`) · **Базы:** содержимого `dace30a`, границ `cb98712` · **Дата:** 2026-12-18. **После закрытия — `31027a8`**
(ревью PASS, задача закрыта): фиксация границ диффа VIS-23(г)/VIS-24 (`cb98712..VIS01_END`), +2 детектора — раздел «После закрытия».
**Окружение:** этап 1 — нативный `.venv-tests` (Python 3.13.3, pytest 9.2.0, seaborn 0.13.2, matplotlib 3.10.9); этап 2 и круг 3 — рабочий
контур **Docker `course-tests:latest` (Python 3.12.16, пины `tests/requirements-tests.txt`)** по указанию формана; нативный запуск после
этапа 1 не использовался. Ничего не устанавливалось.

## Сводка
- Инвариантов в спеке: 6 (VIS-1, VIS-2, VIS-3, VIS-22, VIS-23 с подпунктами а–д, VIS-24) — 10 проверяемых пунктов.
- Покрыто тестами: 10 / 10 (каждый пункт — отдельный тест с ID инварианта в имени; 30 тестов в `tests/test_VIS01.py`).
- Прошло / упало по инвариантам: **30 / 0** — этап 1 (нативно), этап 2 и **круг 3 на HEAD `1a81c3b`** (Docker): те же 30 зелёные;
  пропусков нет — seaborn есть в обоих окружениях, проверка `light.mplstyle` выполнена, не скипнута.
- **Итоговый вердикт тестера: ALL_PASS** — все 10 пунктов инвариантов и критерий 6 спеки зелёные (142 passed, 31 skipped — все скипы
  объяснимы контейнером: 24 × docker-id ENV-28, 7 × нет headless-браузера; 0 failed).
- **Круг 3 (по ревью, FIX с одной причиной):** причина закрыта без побочных изменений — в `1a81c3b` изменены только docstring
  `figures/palette.py` (через `PALETTE_HEADER` и docstring `design/build_tokens.py`): 7 констант (`DARK_TEXT/MUTED/BORDER/PLATE/BG`,
  `THEME_TEXT`, `LIGHT_FILLS` × 4) побайтно равны кругу 2, AST генератора без docstring равен, из 6 выводов генератора отличается только
  `palette.py`, `--check` rc=0; `restyle.py`/`restyle_gif.py`/`build.py`/24 манифеста в диффе от `cb98712` по-прежнему пусты (VIS-23 а–д
  зелёные тестами и прямым diff). Раздел «Круг 3».
- Полный быстрый набор (прогон формана, Docker, 4 контейнера, HEAD `1b4523d` + правки тестов): **9 failed / 4981 passed / 89 skipped /
  154 deselected**; все 9 красных вне VIS-01: 8 — регрессия ENV-67 (воспроизведена на базе `cb98712` без VIS-01, 4 failed/4 passed в каждом
  из двух прогонов; 2 из 8 перепроверены мной на HEAD — причина та же: карта Q29 для «Источников» л10), 1 — артефакт untracked-отчёта тестера
  (зелёный после коммита: форман 115 passed/24 skipped, мой прогон — PASSED). Набор не зелёный по причинам вне задачи — ENV-68 в бэклоге.
  На круг 3 полный набор форманом не перегонялся (правка — docstring двух файлов и текст ADR; набор критерия 6 на круг 3 — прогон формана
  `test_VIS01 + test_ENV46 + test_ENV28 + test_ENV01`: 114 passed, 24 skipped).
- Этап: **2 из 2** выполнен (раздел «Этап 2»); **круг 3** — раздел «Круг 3».
- Что изменено тестером: этап 1 — `tests/test_VIS01.py` (+3 теста, усилены 2) и этот отчёт (закоммичены форманом в `3f8be76`); этап 2 и
  круг 3 — только этот отчёт (разделы, «Сводка», сняты устаревшие оговорки). Тестер не коммитил ничего; тесты в круге 3 не менялись.
- **После закрытия (HEAD `31027a8`, 2026-12-18, дефект формана):** VIS-23(г) и VIS-24 считали дифф `cb98712..HEAD` — HEAD двигается
  следующими задачами (ENV-68 правит `tests/test_B05.py`, `test_Q29.py` …), тесты краснели бы по чужим причинам. Правка тестера:
  `VIS01_END = '31027a8'`, `_changed_paths(base, end)` — дифф `BOUNDARY..VIS01_END`; +2 детектора (путь, изменённый после END,
  на вердикт не влияет; мутант внутри диапазона ловится). Теперь **32 теста** (было 30); Docker: `test_VIS01 + test_ENV01` —
  **57 passed, 0 failed, 0 skipped**. Изменены только `tests/test_VIS01.py` и этот отчёт, без коммита. Раздел «После закрытия».

**Усиления тестов, сделанные тестером (этап 1):**
1. **VIS-1** — добавлен параметризованный детектор по каждому из шести файлов (`test_inv_1_vis1_detector_drift_in_each_file_fails_check`):
   мутант одного контролируемого значения в копии → `--check` rc=1, вывод называет файл и строку. Раньше детектор был только для `--bg`
   (как в спеке); теперь видно, что `--check` сверяет каждый файл, а не пропускает часть.
2. **VIS-2** — (а) `vis2_problems` усилена: список исключений, отличный от константы ровно из двух файлов, — нарушение сам по себе
   (раньше «третий файл-исключение **с литералами**» функцией не ловился — `found == exceptions == 3` давало `[]`; ловилось только
   `len(VIS2_FILE_EXCEPTIONS) == 2` в соседнем тесте); (б) добавлен детектор на **копии всего корпуса** (20 файлов скоупа):
   новый `figures/synthetic.py` с `#e8eaed` подхватывается `_scope(root)`, нарушение называет файл/строку/литерал; добавление файла
   в исключения — всё равно нарушение; литерал, дописанный в копию `figures/fix_dark_svg.py`, ловится с номером строки.
3. **VIS-22** — в проверку терминов добавлено «рекомендац» + явная проверка D2 («**A (рекомендац…**» и «**B:**» в разделе D2) —
   критерий 5 приёмки «альтернативы A/B с рекомендацией»; источник для чисел ужесточён: `ADR` только с номером, `ENV-<n>`, `VIS-<n>`
   (голое «ADR»/«ENV-» источником не считается). На текущем тексте ADR проходит без исключений (проверено скриптом, все 7 абзацев
   с числами имеют нумерованный источник).

## По инвариантам

### INV-VIS-1: сгенерированные части файлов байт-равны выводу генератора из `tokens.json`; `--check` rc=0; повторная запись идемпотентна; детектор
- Тесты: `tests/test_VIS01.py::test_inv_1_vis1_generated_parts_equal_generator_output`, `::test_inv_1_vis1_check_subprocess_rc0`,
  `::test_inv_1_vis1_rerun_is_idempotent_in_copy`, `::test_inv_1_vis1_detector_changed_light_bg_fails_check`,
  `::test_inv_1_vis1_detector_drift_in_each_file_fails_check[6 файлов]`
- Статус: **PASS** (10 тестов)
- Оценка качества теста: проверяет инвариант на всём множестве шести файлов: `render_all(tokens, ROOT)` сравнивается с **полным**
  содержимым каждого файла (для `app.css`/`plotly-theme.js`/`extra.css` генератор рендерит поверх текущего текста — это in-place по
  конструкции Т.3, поэтому дополнительно пары трёх блоков сверяются с `tokens.themes` по порядку имён: лишняя/недостающая переменная
  или другой порядок падают; неизменность остального текста — VIS-3). Тавтологии нет: значения берутся из `tokens.json`, а не из файла.
  `--check` идёт через subprocess в реальном репозитории. Детекторы есть и ловят: `--bg` light → rc=1 и имена `env/css/app.css`/`bg`;
  мутант в каждом из 6 файлов → rc=1 с файлом и строкой (вывод ниже). Идемпотентность — двойная запись в копии, дайджесты равны
  (это же неявно доказывает «файлы = выводу генератора»: иначе запись изменила бы байты).
- Код теста:
  ```python
  def test_inv_1_vis1_generated_parts_equal_generator_output():
      gen, tokens = _generator(), json.loads(TOKENS.read_text(encoding='utf-8'))
      rendered = gen.render_all(tokens, ROOT)
      assert set(rendered) == set(GENERATED), sorted(rendered)
      for rel, want in rendered.items():
          assert (ROOT / rel).read_bytes() == want.encode('utf-8'), rel
      blocks = gen.parse_palette_blocks((ROOT / APP_CSS).read_text(encoding='utf-8'))
      for block, pairs in blocks.items():
          theme = tokens['themes'][tokens['system'] if block == 'system' else block]
          assert pairs == [[name, theme[name]] for name in theme], block

  def test_inv_1_vis1_check_subprocess_rc0():
      r = subprocess.run([sys.executable, str(GEN), '--check'], cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
      assert r.returncode == 0, r.stdout + r.stderr
      assert 'OK' in r.stdout, r.stdout

  def test_inv_1_vis1_rerun_is_idempotent_in_copy(tmp_path):
      repo = _copy_repo(tmp_path)
      script = repo / 'design' / 'build_tokens.py'
      digest = lambda: [hashlib.sha256((repo / rel).read_bytes()).hexdigest() for rel in GENERATED]
      before = digest()
      for _ in range(2):
          r = subprocess.run([sys.executable, str(script)], cwd=repo, capture_output=True, text=True, encoding='utf-8')
          assert r.returncode == 0, r.stderr
      assert digest() == before

  def test_inv_1_vis1_detector_changed_light_bg_fails_check(tmp_path):
      repo = _copy_repo(tmp_path)
      css = repo / APP_CSS
      text = css.read_text(encoding='utf-8')
      old, new = '  --bg: #ffffff;', '  --bg: #fffffe;'
      assert text.count(old) == 1
      css.write_text(text.replace(old, new), encoding='utf-8')
      r = _run_check(repo)
      assert r.returncode == 1, r.stdout + r.stderr
      assert 'env/css/app.css' in r.stdout and 'bg' in r.stdout, r.stdout
      assert 'fffffe' in r.stdout and 'ffffff' in r.stdout, r.stdout

  def _controlled_hex(rel, text, gen):
      """(номер строки, hex-литерал) — первое значение-цвет, контролируемое генератором в файле rel: app.css —
      объявление `--имя: …;` внутри трёх блоков палитры (остальное — VIS-3); plotly-theme.js — регион @tokens;
      extra.css — строка @token; dark/light.mplstyle и palette.py — целиком (строка без комментария `#`)."""
      lines = text.splitlines()
      selectors = {s for s, _ in gen.PALETTE_SELECTORS}
      begin = end = None
      if rel == PLOTLY_JS:
          begin, end = lines.index(REGION_BEGIN), lines.index(REGION_END)
      active = False
      for n, line in enumerate(lines, 1):
          s = line.strip()
          if rel == APP_CSS:
              if s in selectors:
                  active = True
                  continue
              if active and s == '}':
                  active = False
              if not (active and CSS_DECL.match(line)):
                  continue
          elif rel == PLOTLY_JS and not begin < n - 1 < end:
              continue
          elif rel == EXTRA_CSS and '@token' not in line:
              continue
          elif rel in GENERIC and s.startswith('#'):
              continue
          m = HEX6.search(line)
          if m:
              return n, m.group(0)
      pytest.fail(f'{rel}: в выводе генератора нет значения-цвета, которое можно мутировать')

  def _mutate_hex(lit):
      return lit[:-1] + ('0' if lit[-1].lower() != '0' else 'f')

  @pytest.mark.parametrize('rel', GENERATED)
  def test_inv_1_vis1_detector_drift_in_each_file_fails_check(tmp_path, rel):
      repo = _copy_repo(tmp_path)
      gen = _generator()
      tokens = json.loads((repo / 'design' / 'tokens.json').read_text(encoding='utf-8'))
      want = gen.render_all(tokens, repo)[rel]
      path = repo / rel
      raw = path.read_bytes().decode('utf-8')
      assert raw == want, rel
      n, lit = _controlled_hex(rel, want, gen)
      mutant = _mutate_hex(lit)
      lines = raw.splitlines(keepends=True)
      assert lit in lines[n - 1], (rel, n, lines[n - 1])
      lines[n - 1] = lines[n - 1].replace(lit, mutant, 1)
      path.write_bytes(''.join(lines).encode('utf-8'))
      r = _run_check(repo)
      assert r.returncode == 1, r.stdout + r.stderr
      assert f'{rel}: строка {n}:' in r.stdout, r.stdout
      assert mutant in r.stdout and lit in r.stdout, r.stdout
  ```
- Лог (pytest, финальный прогон этапа 1):
  ```
  PASSED tests/test_VIS01.py::test_inv_1_vis1_generated_parts_equal_generator_output
  PASSED tests/test_VIS01.py::test_inv_1_vis1_check_subprocess_rc0
  PASSED tests/test_VIS01.py::test_inv_1_vis1_rerun_is_idempotent_in_copy
  PASSED tests/test_VIS01.py::test_inv_1_vis1_detector_changed_light_bg_fails_check
  PASSED tests/test_VIS01.py::test_inv_1_vis1_detector_drift_in_each_file_fails_check[env/css/app.css]
  PASSED tests/test_VIS01.py::test_inv_1_vis1_detector_drift_in_each_file_fails_check[env/js/plotly-theme.js]
  PASSED tests/test_VIS01.py::test_inv_1_vis1_detector_drift_in_each_file_fails_check[figures/style/dark.mplstyle]
  PASSED tests/test_VIS01.py::test_inv_1_vis1_detector_drift_in_each_file_fails_check[figures/style/light.mplstyle]
  PASSED tests/test_VIS01.py::test_inv_1_vis1_detector_drift_in_each_file_fails_check[figures/palette.py]
  PASSED tests/test_VIS01.py::test_inv_1_vis1_detector_drift_in_each_file_fails_check[site/extra.css]
  ```
- Лог детекторов (вывод `--check` на мутантах, скрипт `%TEMP%\vis01_tester\detectors.py`, все мутации — в копиях):
  ```
  === 0. Базовое состояние: python design/build_tokens.py --check в репозитории ===
  design/tokens.json: OK | rc = 0

  === VIS-1: мутант в каждом из шести файлов (копия репозитория) → --check rc=1 ===
  [env/css/app.css] мутант строка 12: #ffffff → #fffff0 | rc=1
      вывод: env/css/app.css: строка 12: в файле '  --bg: #fffff0;', по токенам '  --bg: #ffffff;'
      design/tokens.json: расхождений 1
  [env/js/plotly-theme.js] мутант строка 9: #1a1d21 → #1a1d20 | rc=1
      вывод: env/js/plotly-theme.js: строка 9: в файле "  font: { color: '#1a1d20' },", по токенам "  font: { color: '#1a1d21' },"
      design/tokens.json: расхождений 1
  [figures/style/dark.mplstyle] мутант строка 11: #e8eaed → #e8eae0 | rc=1
      вывод: figures/style/dark.mplstyle: строка 11: в файле 'text.color: "#e8eae0"', по токенам 'text.color: "#e8eaed"'
      design/tokens.json: расхождений 1
  [figures/style/light.mplstyle] мутант строка 12: #262626 → #262620 | rc=1
      вывод: figures/style/light.mplstyle: строка 12: в файле 'text.color: "#262620"', по токенам 'text.color: "#262626"'
      design/tokens.json: расхождений 1
  [figures/palette.py] мутант строка 10: #e8eaed → #e8eae0 | rc=1
      вывод: figures/palette.py: строка 10: в файле 'DARK_TEXT = "#e8eae0"      # themes.dark.text', по токенам 'DARK_TEXT = "#e8eaed"      # themes.dark.text'
      design/tokens.json: расхождений 1
  [site/extra.css] мутант строка 21: #ffffff → #fffff0 | rc=1
      вывод: site/extra.css: строка 21: в файле '  background: #fffff0; /* @token: figure-bg */', по токенам '  background: #ffffff; /* @token: figure-bg */'
      design/tokens.json: расхождений 1
  ```

### INV-VIS-2: вне токенов нет литералов палитры в `env/js/*.js`, `figures/*.py`, `figures/style/*`, `site/extra.css`; множество файлов с литералами равно ровно `{figures/restyle.py, figures/restyle_gif.py}`
- Тесты: `tests/test_VIS01.py::test_inv_2_vis2_files_with_literals_are_exactly_the_two_exceptions`,
  `::test_inv_2_vis2_detector_reports_file_line_literal`, `::test_inv_2_vis2_detector_new_file_in_corpus_copy_is_caught` (добавлен)
- Статус: **PASS** (3 теста)
- Оценка качества теста: проверяет инвариант на всём корпусе скоупа — 20 файлов (11 `env/js/*.js`, 6 `figures/*.py`, 2 `figures/style/*`,
  `site/extra.css`; перед сканированием assert, что в скоупе есть ключевые файлы — пустой glob не пройдёт молча). Python — через `ast`
  без docstring, JS/CSS — regex по тексту без комментариев, регион `@tokens` и строки `@token` исключены, генерируемые целиком файлы
  исключены. Инвариант «равно ровно двум» держится с двух сторон: `hits` вне исключений пуст **и** `vis2_problems(found, константа) == []`
  (находит и «лишний файл с литералом», и «исключение без литералов» — список устарел), **и** `len(VIS2_FILE_EXCEPTIONS) == 2`.
  Усилено тестером: `vis2_problems` теперь считает нарушением любой список исключений ≠ константы (до усиления мутант
  «`found == exceptions == 3 файла`» проходил — вывод детектора 2.3 ниже показывает, что теперь ловится). Детектор 1 — на синтетике
  (py/js: файл, строка, литерал; docstring, `_NAMED`, `#000000` в `is_role_dark` — не литералы; тот же `#000000` в другой функции —
  литерал) и на копии всего корпуса (новый файл подхватывается `_scope(root)`; мутант в реальном `fix_dark_svg.py` ловится с номером
  строки). Детектор 2 — третий файл-исключение (с литералами и без) → нарушение.
- Код теста:
  ```python
  COLOR_RX = re.compile(r'#[0-9a-fA-F]{3,8}\b|rgba?\(|\b(?:white|black)\b')
  REGION_BEGIN, REGION_END = '// @tokens:begin', '// @tokens:end'
  # ... (_py_literals — ast без docstring, исключения _NAMED и "#000000" в is_role_dark только для figures/fix_dark_svg.py;
  #      _text_literals — регион @tokens и строки @token исключены, BLACKS/WHITES/'rgba(0,0,0,0)' — детекторы ахроматики;
  #      scan_color_literals — [(файл, строка, литерал)]; полный код — tests/test_VIS01.py, строки 280–350)

  def vis2_problems(found, exceptions):
      problems = []
      if exceptions != VIS2_FILE_EXCEPTIONS or len(exceptions) != 2:
          problems.append(f'список исключений-файлов — ровно два {sorted(VIS2_FILE_EXCEPTIONS)}, получено {sorted(exceptions)}')
      if found - exceptions:
          problems.append(f'литералы палитры вне токенов и исключений: {sorted(found - exceptions)}')
      if exceptions - found:
          problems.append(f'файлы-исключения без литералов (список исключений устарел): {sorted(exceptions - found)}')
      return problems

  def _scope(root=ROOT):
      files = []
      for pattern in ('env/js/*.js', 'figures/*.py', 'figures/style/*'):
          files += [(p.relative_to(root).as_posix(), p.read_text(encoding='utf-8')) for p in sorted(root.glob(pattern))]
      files.append((EXTRA_CSS, (root / EXTRA_CSS).read_text(encoding='utf-8')))
      return files

  def test_inv_2_vis2_files_with_literals_are_exactly_the_two_exceptions():
      files = _scope()
      assert {rel for rel, _ in files} >= {PLOTLY_JS, 'figures/restyle.py', 'figures/fix_dark_svg.py',
                                           'figures/restyle_gif.py', 'figures/runner.py', 'figures/build.py',
                                           MPL_DARK, MPL_LIGHT, EXTRA_CSS}
      assert len(VIS2_FILE_EXCEPTIONS) == 2, VIS2_FILE_EXCEPTIONS
      hits = scan_color_literals(files)
      assert [h for h in hits if h[0] not in VIS2_FILE_EXCEPTIONS] == []
      assert vis2_problems({rel for rel, _, _ in hits}, VIS2_FILE_EXCEPTIONS) == []

  def test_inv_2_vis2_detector_reports_file_line_literal():
      py = scan_color_literals([('figures/synthetic.py', 'X = 1\nY = "#e8eaed"\n')])
      assert py == [('figures/synthetic.py', 2, '#e8eaed')], py
      js = scan_color_literals([('env/js/synthetic.js', "const c = '#e8eaed'; // #123456\n")])
      assert js == [('env/js/synthetic.js', 1, '#e8eaed')], js
      problems = vis2_problems({h[0] for h in py + js} | VIS2_FILE_EXCEPTIONS, VIS2_FILE_EXCEPTIONS)
      assert len(problems) == 1, problems
      assert 'figures/synthetic.py' in problems[0] and 'env/js/synthetic.js' in problems[0], problems
      three = VIS2_FILE_EXCEPTIONS | {'figures/runner.py'}
      problems = vis2_problems(VIS2_FILE_EXCEPTIONS, three)
      assert len(problems) == 2, problems
      assert any('figures/runner.py' in p for p in problems), problems
      problems = vis2_problems(three, three)
      assert len(problems) == 1 and 'figures/runner.py' in problems[0] and 'ровно два' in problems[0], problems
      ok = scan_color_literals([
          ('figures/synthetic.py', '"""#e8eaed"""\nX = 1\n'),
          ('figures/fix_dark_svg.py', '_NAMED = {"white": "#ffffff", "black": "#000000"}\n'
                                      'def is_role_dark(c):\n    return _near(c, "#000000")\n'),
      ])
      assert ok == [], ok
      bad = scan_color_literals([('figures/fix_dark_svg.py', 'def paint(c):\n    return _near(c, "#000000")\n')])
      assert bad == [('figures/fix_dark_svg.py', 2, '#000000')], bad

  def test_inv_2_vis2_detector_new_file_in_corpus_copy_is_caught(tmp_path):
      repo = tmp_path / 'repo'
      corpus = _scope()
      for rel, _ in corpus:
          dst = repo / rel
          dst.parent.mkdir(parents=True, exist_ok=True)
          shutil.copyfile(ROOT / rel, dst)
      assert _scope(repo) == corpus, 'копия корпуса ≠ корпусу'
      (repo / 'figures' / 'synthetic.py').write_text('X = 1\nY = "#e8eaed"\n', encoding='utf-8')
      hits = scan_color_literals(_scope(repo))
      assert ('figures/synthetic.py', 2, '#e8eaed') in hits, hits
      found = {h[0] for h in hits}
      problems = vis2_problems(found, VIS2_FILE_EXCEPTIONS)
      assert len(problems) == 1 and 'figures/synthetic.py' in problems[0], problems
      problems = vis2_problems(found, VIS2_FILE_EXCEPTIONS | {'figures/synthetic.py'})
      assert problems and any('figures/synthetic.py' in p for p in problems), problems      # даже в исключениях
      fix = repo / 'figures' / 'fix_dark_svg.py'
      text = fix.read_text(encoding='utf-8')
      fix.write_text(text + '\nPAINT = "#e8eaed"\n', encoding='utf-8')
      n = len(text.splitlines()) + 2
      hits = scan_color_literals(_scope(repo))
      assert ('figures/fix_dark_svg.py', n, '#e8eaed') in hits, [h for h in hits if h[0] == 'figures/fix_dark_svg.py']
      problems = vis2_problems({h[0] for h in hits}, VIS2_FILE_EXCEPTIONS)
      assert any('figures/fix_dark_svg.py' in p for p in problems), problems
  ```
- Лог (pytest):
  ```
  PASSED tests/test_VIS01.py::test_inv_2_vis2_files_with_literals_are_exactly_the_two_exceptions
  PASSED tests/test_VIS01.py::test_inv_2_vis2_detector_reports_file_line_literal
  PASSED tests/test_VIS01.py::test_inv_2_vis2_detector_new_file_in_corpus_copy_is_caught
  ```
- Лог детекторов (реальный корпус и мутанты):
  ```
  --- 2.1 реальный корпус: файлы с литералами вне генерируемых регионов ---
  файлов в скоупе: 20 | файлов с литералами: ['figures/restyle.py', 'figures/restyle_gif.py']
  по каждому файлу (строка, литерал):
      figures/restyle.py [(26, '#e8eaed'), (27, '#9aa3af'), (28, '#2b313a'), (29, '#181c22'), (56, 'black'), (116, 'black')]
      figures/restyle_gif.py [(32, '#e8eaed'), (33, '#111418')]
  vis2_problems(found, константа): []
  --- 2.2 мутант: в копии всего корпуса добавлен figures/synthetic.py с #e8eaed ---
  нарушение (файл, строка, литерал): [('figures/synthetic.py', 2, '#e8eaed')]
  vis2_problems(found2, константа): ["литералы палитры вне токенов и исключений: ['figures/synthetic.py']"]
  vis2_problems(found2, константа + synthetic.py): ["список исключений-файлов — ровно два ['figures/restyle.py', 'figures/restyle_gif.py'], получено ['figures/restyle.py', 'figures/restyle_gif.py', 'figures/synthetic.py']"]
  --- 2.3 мутант: третий файл-исключение, у которого литералы есть (found == exceptions == 3) ---
  vis2_problems(three, three): ["список исключений-файлов — ровно два ['figures/restyle.py', 'figures/restyle_gif.py'], получено ['figures/restyle.py', 'figures/restyle_gif.py', 'figures/runner.py']"]
  --- 2.4 мутант: в копии fix_dark_svg.py дописан PAINT = "#e8eaed" ---
  нарушение: [('figures/fix_dark_svg.py', 389, '#e8eaed')]
  ```

### INV-VIS-3: палитра `app.css` (обе темы + дубль) сохранена — 30/30/30 пар, 0 расхождений с фикстурой = разбору `dace30a`; `themes.light/dark` = фикстуре; перенос байт-точный; `palette.data` в ноутбуках 18/18/17/16 из 24
- Тесты: `tests/test_VIS01.py::test_inv_3_vis3_fixture_equals_base_parse`, `::test_inv_3_vis3_app_css_palette_unchanged`,
  `::test_inv_3_vis3_tokens_equal_fixture`, `::test_inv_3_vis3_transfer_is_byte_exact_vs_base`,
  `::test_inv_3_vis3_light_mplstyle_is_seaborn_whitegrid`, `::test_inv_3_vis3_palette_data_in_notebooks`
- Статус: **PASS** (6 тестов; seaborn-проверка выполнена, не скипнута)
- Оценка качества теста: фиксация относительно **независимого объекта** — `git show dace30a:env/css/app.css` (не текущего файла):
  фикстура = разбор базы, текущий `app.css` = фикстура, `tokens.themes` = фикстура, дубль = dark; по 30 пар в каждом блоке
  (проверка длины защищает от «неполного» парсера). Байт-точность переноса: `app.css` с `:root,` == `dace30a`, голова/регион/хвост
  `plotly-theme.js` == `dace30a`, `dark.mplstyle` == `dace30a`. `light.mplstyle` — 7 значений = `sns.axes_style("whitegrid")`
  в закреплённом seaborn 0.13.2. Палитра в ноутбуках — по всем 24 ноутбукам (`json.loads`, source code-ячеек, `source` обрабатывается
  и как список, и как строка). Числа подтверждены **моим собственным скриптом** (раздел «Скрипт VIS-3» ниже) — 18/18/17/16.
- Код теста:
  ```python
  def _code(nb):
      return '\n'.join(''.join(c['source']) if isinstance(c.get('source'), list) else (c.get('source') or '')
                       for c in nb['cells'] if c.get('cell_type') == 'code')

  def test_inv_3_vis3_fixture_equals_base_parse():
      raw = _git('show', f'{BASE}:env/css/app.css')
      if raw is None:
          pytest.skip(f'нет объекта git {BASE}:env/css/app.css (сравнить фикстуру с базей нельзя)')
      blocks = _generator().parse_palette_blocks(raw.decode('utf-8'))
      fx = _fixture()
      assert fx['base'] == BASE and fx['source'] == APP_CSS
      assert {b: [list(p) for p in v] for b, v in blocks.items()} == fx['blocks']
      assert [len(fx['blocks'][b]) for b in ('light', 'dark', 'system')] == [30, 30, 30]

  def test_inv_3_vis3_app_css_palette_unchanged():
      blocks = _generator().parse_palette_blocks((ROOT / APP_CSS).read_text(encoding='utf-8'))
      fx = _fixture()['blocks']
      assert list(blocks) == ['light', 'dark', 'system']
      for block in blocks:
          assert blocks[block] == fx[block], block
          assert len(blocks[block]) == 30, block
      assert blocks['system'] == blocks['dark'], 'дубль «как в системе» ≠ тёмной теме'

  def test_inv_3_vis3_tokens_equal_fixture():
      tokens = json.loads(TOKENS.read_text(encoding='utf-8'))
      fx = _fixture()['blocks']
      assert [list(kv) for kv in tokens['themes']['light'].items()] == fx['light']
      assert [list(kv) for kv in tokens['themes']['dark'].items()] == fx['dark']
      assert [list(kv) for kv in tokens['themes']['dark'].items()] == fx['system']
      assert tokens['system'] == 'dark' and tokens['version'] == 1
      assert list(tokens) == ['version', 'themes', 'color-scheme', 'system', 'figure', 'palette', 'roles']

  def test_inv_3_vis3_transfer_is_byte_exact_vs_base():
      base = {rel: _git('show', f'{BASE}:{rel}') for rel in (APP_CSS, PLOTLY_JS, MPL_DARK)}
      if any(v is None for v in base.values()):
          pytest.skip(f'нет объектов git {BASE} (сравнить с базей нельзя)')
      cur, old = (ROOT / APP_CSS).read_bytes(), base[APP_CSS]
      assert cur[cur.index(b':root,'):] == old[old.index(b':root,'):]
      cur_js = (ROOT / PLOTLY_JS).read_bytes().decode('utf-8')
      old_lines = base[PLOTLY_JS].decode('utf-8').splitlines(keepends=True)
      head, rest = cur_js.split(REGION_BEGIN + '\n', 1)
      region, tail = rest.split(REGION_END + '\n', 1)
      assert head == ''.join(old_lines[:4]) and region == ''.join(old_lines[4:53]), 'регион @tokens ≠ строк 5–53 базы'
      assert tail == ''.join(old_lines[53:]), 'хвост plotly-theme.js ≠ базе'
      assert (ROOT / MPL_DARK).read_bytes() == base[MPL_DARK]
      assert (ROOT / MPL_LIGHT).is_file()

  def test_inv_3_vis3_light_mplstyle_is_seaborn_whitegrid():
      sns = pytest.importorskip('seaborn', reason='в окружении нет seaborn (пины tests/requirements-tests.txt: seaborn 0.13.2)')
      style = dict(line.split(':', 1) for line in (ROOT / MPL_LIGHT).read_text(encoding='utf-8').splitlines()
                   if line and not line.startswith('#'))
      style = {k.strip(): v.strip().strip('"') for k, v in style.items()}
      keys = ('text.color', 'axes.edgecolor', 'xtick.color', 'ytick.color', 'grid.color', 'figure.facecolor', 'axes.facecolor')
      assert tuple(style) == keys, tuple(style)
      want, to_hex = sns.axes_style('whitegrid'), __import__('matplotlib.colors', fromlist=['to_hex']).to_hex
      assert {k: to_hex(style[k]) for k in keys} == {k: to_hex(want[k]) for k in keys}, style

  def test_inv_3_vis3_palette_data_in_notebooks():
      nbs = sorted(COURSE.glob('*/*.ipynb'))
      assert len(nbs) == 24, len(nbs)
      texts = [_code(json.loads(p.read_text(encoding='utf-8'))) for p in nbs]
      data = json.loads(TOKENS.read_text(encoding='utf-8'))['palette']['data']
      assert list(data) == list(PALETTE_DATA_COUNTS)
      for name, color in data.items():
          n = sum(color.lower() in t.lower() for t in texts)
          assert n == PALETTE_DATA_COUNTS[name], (name, color, n)
  ```
- Лог (pytest):
  ```
  PASSED tests/test_VIS01.py::test_inv_3_vis3_fixture_equals_base_parse
  PASSED tests/test_VIS01.py::test_inv_3_vis3_app_css_palette_unchanged
  PASSED tests/test_VIS01.py::test_inv_3_vis3_tokens_equal_fixture
  PASSED tests/test_VIS01.py::test_inv_3_vis3_transfer_is_byte_exact_vs_base
  PASSED tests/test_VIS01.py::test_inv_3_vis3_light_mplstyle_is_seaborn_whitegrid
  PASSED tests/test_VIS01.py::test_inv_3_vis3_palette_data_in_notebooks
  ```

### INV-VIS-22: ADR 0047 — черновик с полным набором решений (статус, D1–D7, термины, альтернативы A/B с рекомендацией, «Открытые вопросы»; числа с единицами — со ссылкой-источником или «оценка»)
- Тесты: `tests/test_VIS01.py::test_inv_4_vis22_adr_is_draft_with_decisions`, `::test_inv_4_vis22_numbers_with_units_have_source`
- Статус: **PASS** (2 теста)
- Оценка качества теста: структурная часть — по всему файлу ADR (257 строк): статус «черновик» + корень «утвержд» в первых 5 строках,
  заголовки D1–D7 по regex, все 25 оговорённых спекой терминов, 8 разделов §Т.2; усилено: D2 обязан называть вариант A с пометкой
  «рекомендация» и вариант B (критерий 5). Контентная часть — все 7 абзацев ADR с числами в единицах (px/МБ/ч/%) имеют нумерованный
  источник (`reviews/`, `ADR №`, `ENV-№`, `VIS-№`) или слово «оценка» (проверено и моим скриптом — вывод в разделе «Скрипт VIS-3»).
  Ограничение: наличие термина — это подстрока; смысловая проверка текста машинно невозможна (см. «Непокрытые инварианты»).
- Код теста:
  ```python
  def test_inv_4_vis22_adr_is_draft_with_decisions():
      text = ADR.read_text(encoding='utf-8')
      head = '\n'.join(text.split('\n')[:5])
      assert 'черновик' in head.lower() and re.search(r'утвержд', head.lower()), head
      for n in range(1, 8):
          assert re.search(rf'^#{{1,6}} .*D{n}\b', text, re.M), f'нет заголовка D{n}'
      for term in ('tokens.json', 'Inter', 'JetBrains Mono', 'OFL', 'системн', 'рекомендац', '1×3', '1×2', 'квадрат',
                   'H0', 'H1', 'порог', 'цель', 'плохо', 'SVG', 'кадры', 'plotly', 'iframe', 'ENV-58', 'ENV-20',
                   '2026-12-17', 'VIS-02b', 'VIS-06', 'VIS-08', 'Открытые вопросы'):
          assert term in text, f'в ADR 0047 нет «{term}»'
      for section in ('Контекст', 'Решение', 'Альтернативы', 'Последствия', 'Инварианты', 'Риски',
                      'Что НЕ решается', 'История ревизий'):
          assert re.search(rf'^#{{1,6}} .*{re.escape(section)}', text, re.M), section
      # D2 — две альтернативы с рекомендацией (критерий 5): вариант A и вариант B названы в разделе D2
      d2 = text.split('### D2', 1)[1].split('\n### D3', 1)[0]
      assert re.search(r'\*\*A \(рекомендац', d2) and re.search(r'\*\*B:\*\*', d2), d2[:400]

  def test_inv_4_vis22_numbers_with_units_have_source():
      text = ADR.read_text(encoding='utf-8')
      number = re.compile(r'\d\s*(?:px|МБ|ч\b|%)')
      source = re.compile(r'reviews/|ADR\s*\d{4}|ENV-\d+|VIS-\d+|оценка', re.I)
      bad = [p.strip()[:120] for p in re.split(r'\n\s*\n', text) if number.search(p) and not source.search(p)]
      assert bad == [], bad
  ```
- Лог (pytest):
  ```
  PASSED tests/test_VIS01.py::test_inv_4_vis22_adr_is_draft_with_decisions
  PASSED tests/test_VIS01.py::test_inv_4_vis22_numbers_with_units_have_source
  ```

### INV-VIS-23(а): 24 манифеста байт-равны `cb98712`; `tool_sha256 == _env_hashes(занятие)[2]` без docker; детектор — изменённый байт `TOOL_FILES` меняет хеш
- Тесты: `tests/test_VIS01.py::test_inv_5_vis23a_manifests_untouched_and_tool_sha`, `::test_inv_5_vis23a_detector_changed_tool_byte_changes_hash`
- Статус: **PASS** (2 теста)
- Оценка качества теста: весь корпус — `MANIFESTS = figures/*/manifest.json`, assert ровно 24; каждый манифест побайтно с
  `git show cb98712:<путь>` и `tool_sha256` с честным расчётом `_env_hashes(_find_lesson(slug))[2]` (чистые sha256 по 8 `TOOL_FILES`,
  docker не участвует: `_cache_key`/`_docker_id` заменены на `pytest.fail` через monkeypatch — скип «нет docker» невозможен).
  Тавтологии нет: база — объект git, хеш — расчёт из файлов, а не чтение манифеста. Детектор: копия `build.py` + дерево `TOOL_FILES` во
  временном каталоге (assert `copy.ROOT != real.ROOT`), хеш копии = хешу реального инструмента, один инвертированный байт → хеш меняется.
  Подтверждено и моим прямым расчётом (лог ниже): 24/24.
- Код теста:
  ```python
  def test_inv_5_vis23a_manifests_untouched_and_tool_sha(monkeypatch):
      build = _load('figures_build_vis01', ROOT / 'figures' / 'build.py')
      monkeypatch.setattr(build, '_cache_key', lambda *a, **k: pytest.fail('VIS-23 не зовёт _cache_key (docker)'))
      monkeypatch.setattr(build, '_docker_id', lambda *a, **k: pytest.fail('VIS-23 не зовёт _docker_id (docker)'))
      changed, stale = [], []
      for p, m in _manifests():
          rel = p.relative_to(ROOT).as_posix()
          base = _git('show', f'{BOUNDARY}:{rel}')
          if base is None:
              pytest.skip(f'нет объекта git {BOUNDARY}:{rel} (сравнить манифест с базей нельзя)')
          if p.read_bytes() != base:
              changed.append(rel)
          if m.get('tool_sha256') != build._env_hashes(build._find_lesson(m['slug']))[2]:
              stale.append(m['slug'])
      assert changed == [], f'манифесты изменены относительно {BOUNDARY}: {changed}'
      assert stale == [], f'tool_sha256 ≠ хешу TOOL_FILES ({BOUNDARY}): {stale}'

  def test_inv_5_vis23a_detector_changed_tool_byte_changes_hash(tmp_path):
      real = _load('figures_build_vis01', ROOT / 'figures' / 'build.py')
      copy, lesson = _copy_tool_tree(tmp_path)
      assert copy.ROOT != real.ROOT and copy._find_lesson('l06') == lesson
      before = copy._env_hashes(lesson)[2]
      assert before == copy._env_hashes(lesson)[2], 'хеш инструмента недетерминирован'
      assert before == real._env_hashes(real._find_lesson('l06'))[2], 'копия дерева TOOL_FILES ≠ реальному инструменту'
      victim = copy.ROOT / copy.TOOL_FILES[0]
      data = victim.read_bytes()
      victim.write_bytes(data[:-1] + bytes([data[-1] ^ 1]))      # изменён ровно один байт
      assert copy._env_hashes(lesson)[2] != before
  ```
- Лог (pytest):
  ```
  PASSED tests/test_VIS01.py::test_inv_5_vis23a_manifests_untouched_and_tool_sha
  PASSED tests/test_VIS01.py::test_inv_5_vis23a_detector_changed_tool_byte_changes_hash
  ```
- Лог детектора и прямой сверки:
  ```
  === VIS-23(а): копия build.py + TOOL_FILES, мутант одного байта → хеш инструмента меняется ===
  копия ROOT ≠ реального: True
  хеш копии   : 534c61491adf86fe064fec10d2b761bd05fcd2b34b12f56f0680fd32267bdede
  хеш реального: 534c61491adf86fe064fec10d2b761bd05fcd2b34b12f56f0680fd32267bdede | равны: True
  мутант: figures/runner.py один байт → хеш: 728e3337cdb245903a9aef423fa9e7463c15c33f8b4f00036f60988c2907817b | изменился: True

  === VIS-23(а) напрямую: 24 манифеста — байт-равенство cb98712 и tool_sha256 == _env_hashes(занятие)[2] ===
  манифестов: 24 | байт-равны cb98712 и tool_sha256 верен: 24 | изменены: [] | stale: []
  TOOL_FILES: ['figures/runner.py', 'figures/restyle.py', 'figures/rc/matplotlibrc', 'figures/style/dark.mplstyle',
               'figures/heavy.json', 'figures/interact.json', 'figures/timeouts.json', 'tests/exec_helpers.py']
  'figures/palette.py' in TOOL_FILES: False
  ```

### INV-VIS-23(б): `figures/build.py` байт-равен `cb98712`; `'figures/palette.py' in build.TOOL_FILES` — `False`; детектор — добавленный `palette.py` / изменённый байт → нарушение
- Тесты: `tests/test_VIS01.py::test_inv_5_vis23b_build_py_untouched`, `::test_inv_5_vis23b_detector_palette_in_tool_files_is_violation`
- Статус: **PASS** (2 теста)
- Оценка качества теста: байт-равенство с объектом git `cb98712:figures/build.py` (не с текущим файлом); `TOOL_FILES` читается из реально
  загруженного модуля. Детектор — на функции `vis23b_problems` с мутантами списка (добавлен `palette.py`) и байтов (`+b'\n'`) — по одному
  нарушению каждое. Подтверждено напрямую: `git diff --quiet cb98712 HEAD -- figures/build.py` → rc=0.
- Код теста:
  ```python
  def vis23b_problems(tool_files, build_bytes, base_bytes):
      problems = []
      if build_bytes != base_bytes:
          problems.append(f'figures/build.py ≠ {BOUNDARY}')
      if 'figures/palette.py' in tool_files:
          problems.append("'figures/palette.py' в TOOL_FILES (TOOL_FILES += palette.py — VIS-02b)")
      return problems

  def test_inv_5_vis23b_build_py_untouched():
      base = _git('show', f'{BOUNDARY}:figures/build.py')
      if base is None:
          pytest.skip(f'нет объекта git {BOUNDARY}:figures/build.py (сравнить с базей нельзя)')
      build = _load('figures_build_vis01', ROOT / 'figures' / 'build.py')
      assert vis23b_problems(build.TOOL_FILES, (ROOT / 'figures' / 'build.py').read_bytes(), base) == []

  def test_inv_5_vis23b_detector_palette_in_tool_files_is_violation():
      build = _load('figures_build_vis01', ROOT / 'figures' / 'build.py')
      cur = (ROOT / 'figures' / 'build.py').read_bytes()
      problems = vis23b_problems([*build.TOOL_FILES, 'figures/palette.py'], cur, cur)
      assert len(problems) == 1 and 'palette.py' in problems[0], problems
      problems = vis23b_problems(build.TOOL_FILES, cur + b'\n', cur)
      assert len(problems) == 1 and 'build.py' in problems[0], problems
  ```
- Лог (pytest):
  ```
  PASSED tests/test_VIS01.py::test_inv_5_vis23b_build_py_untouched
  PASSED tests/test_VIS01.py::test_inv_5_vis23b_detector_palette_in_tool_files_is_violation
  ```
- Лог прямой сверки: `git diff --quiet cb98712 HEAD -- figures/build.py: rc=0`; `'figures/palette.py' in TOOL_FILES: False` (вывод выше).

### INV-VIS-23(в): `fix_dark_svg.DARK_TEXT == themes.dark.text`, `DARK_PLATE == themes.dark['bg-soft']`, `THEME_TEXT == figure.light.text` (атрибуты модуля, импорт по пути)
- Тест: `tests/test_VIS01.py::test_inv_5_vis23c_fix_dark_svg_constants_equal_tokens`
- Статус: **PASS** (1 тест)
- Оценка качества теста: модуль `figures/fix_dark_svg.py` загружается по пути (реальная цепочка: он сам грузит `palette.py` через
  `importlib` по `Path(__file__).with_name`), значения — атрибуты модуля, сравнение с `tokens.json`; сверх спеки проверены `LIGHT_FILLS`.
  Вместе с VIS-2 (в `fix_dark_svg.py` нет литералов) это закрывает критерий 3 приёмки.
- Код теста:
  ```python
  def test_inv_5_vis23c_fix_dark_svg_constants_equal_tokens():
      tokens = json.loads(TOKENS.read_text(encoding='utf-8'))
      fix = _load('fix_dark_svg_vis01', ROOT / 'figures' / 'fix_dark_svg.py')
      assert fix.DARK_TEXT == tokens['themes']['dark']['text']
      assert fix.DARK_PLATE == tokens['themes']['dark']['bg-soft']
      assert fix.THEME_TEXT == tokens['figure']['light']['text']
      assert list(fix.LIGHT_FILLS) == tokens['figure']['light']['plate-fills']
  ```
- Лог (pytest): `PASSED tests/test_VIS01.py::test_inv_5_vis23c_fix_dark_svg_constants_equal_tokens`

### INV-VIS-23(г): `git diff --name-only cb98712 HEAD` не содержит `figures/<slug>/manifest.json`, `figures/restyle*.py`, `figures/build.py`
- Тест: `tests/test_VIS01.py::test_inv_5_vis23g_diff_touches_no_figure_pipeline_files`
- Статус: **PASS** (1 тест)
- **Правка после закрытия:** диапазон заморожен — `cb98712..VIS01_END` (`31027a8`), +1 детектор; код и лог ниже — запись кругов 2–3
  (дифф «до HEAD»), актуальное состояние — раздел «После закрытия: фиксация границ задачи».
- Оценка качества теста: весь дифф от базы границ (16 путей) прогоняется через три regex; подтверждено напрямую — `git diff --quiet` по
  `build.py`, `restyle.py`, `restyle_gif.py` → rc=0, манифестов в списке нет.
- Код теста:
  ```python
  VIS23_FORBIDDEN_RX = [r'^figures/[^/]+/manifest\.json$', r'^figures/restyle[^/]*\.py$', r'^figures/build\.py$']

  def test_inv_5_vis23g_diff_touches_no_figure_pipeline_files():
      changed = _changed_paths(BOUNDARY)
      bad = [n for n in changed if any(re.search(rx, n) for rx in VIS23_FORBIDDEN_RX)]
      assert bad == [], f'файлы пайплайна фигур в диффе от {BOUNDARY}: {bad}'
  ```
- Лог (pytest): `PASSED tests/test_VIS01.py::test_inv_5_vis23g_diff_touches_no_figure_pipeline_files`
- Лог прямой сверки:
  ```
  git diff --quiet cb98712 HEAD -- figures/build.py: rc=0
  git diff --quiet cb98712 HEAD -- figures/restyle.py: rc=0
  git diff --quiet cb98712 HEAD -- figures/restyle_gif.py: rc=0
  ```

### INV-VIS-23(д): `reports/coder-VIS-01.md` — статус «переклей, перевод `restyle*`, `TOOL_FILES` — VIS-02b»; нет утверждений «переклей выполнен» / «манифесты актуальны после переклея» / «доказательство §Р.1»
- Тест: `tests/test_VIS01.py::test_inv_5_vis23d_report_status_is_deferred_to_vis02b`
- Статус: **PASS** (1 тест) — по **рабочему файлу** (изменён вне коммита в двух строках таблицы «Проверки» — заполнены результаты; это
  подтверждено: `git diff -- reports/coder-VIS-01.md` = 2 строки, +2/−2, содержательно статус не меняют).
- Оценка качества теста: контентный, по файлу целиком: статус-абзац обязан содержать `vis-02b` + `перекле` + `restyle` + `tool_files`
  в одном абзаце; четыре запрещённых regex по всему тексту (в т.ч. точная строка-доказательство прогона л06 круга 1). Отсутствие файла —
  `pytest.fail`, не skip. Ограничение: это проверка наличия/отсутствия формулировок, не семантики.
- Код теста:
  ```python
  REPORT_FORBIDDEN_RX = [
      r'переклей выполнен', r'манифесты актуальны после переклея', r'доказательство §Р\.1',
      r'^l06: пар до/после: \d+/\d+; расхождений: 0\s*$',          # строка-доказательство прогона л06 (круг 1)
  ]

  def test_inv_5_vis23d_report_status_is_deferred_to_vis02b():
      if not REPORT.is_file():
          pytest.fail(f'нет отчёта {REPORT.relative_to(ROOT).as_posix()}')
      text = REPORT.read_text(encoding='utf-8')
      paragraphs = [p.replace('\n', ' ').lower() for p in re.split(r'\n\s*\n', text)]
      status = [p for p in paragraphs
                if 'vis-02b' in p and 'перекле' in p and 'restyle' in p and 'tool_files' in p]
      assert status, 'в reports/coder-VIS-01.md нет статуса: переклей, перевод restyle*, TOOL_FILES — VIS-02b'
      for rx in REPORT_FORBIDDEN_RX:
          assert not re.search(rx, text, re.M | re.I), f'в reports/coder-VIS-01.md есть утверждение {rx!r}'
  ```
- Лог (pytest): `PASSED tests/test_VIS01.py::test_inv_5_vis23d_report_status_is_deferred_to_vis02b`
- Лог разбора рабочего файла (`%TEMP%\vis01_tester\vis23d.py`):
  ```
  VIS-23(д): файл reports/coder-VIS-01.md | абзацев-статусов: 2
     статус: **задача:** vis-01 (спека `specs/vis-01.md`, круг 2; …). **статус (круг 2):** реализация в границах спеки выполнена и
             проверена. переклей 24 манифестов, перевод `figures/restyle.py`/`figures/restyle_gif.py` на `figures/palette.py` и
             `tool_files += figures/palette.py` перенесены в vis-02b по решению формана (бэклог vis-01 п. 3 / vis-02 п. 4, коммит `08d3469`) …
     запрещено 'переклей выполнен' -> нет
     запрещено 'манифесты актуальны после переклея' -> нет
     запрещено 'доказательство §Р\\.1' -> нет
     запрещено '^l06: пар до/после: \\d+/\\d+; расхождений: 0\\s*$' -> нет
     файл изменён вне коммита (git status): да
  ```

### INV-VIS-24: `git diff --name-only cb98712 HEAD` ⊆ «Разрешённые пути» спеки; в диффе нет путей из «Не входит»; детектор — путь вне списка → нарушение
- Тесты: `tests/test_VIS01.py::test_inv_6_vis24_diff_within_allowed_paths`, `::test_inv_6_vis24_detector_path_outside_list_is_violation`
- Статус: **PASS** (2 теста)
- **Правка после закрытия:** диапазон заморожен — `cb98712..VIS01_END` (`31027a8`), +1 детектор; код и лог ниже — запись кругов 2–3
  (дифф «до HEAD»), актуальное состояние — раздел «После закрытия: фиксация границ задачи».
- Оценка качества теста: весь дифф (16 путей) — против `ALLOWED_RX` (сверен поимённо с §Границы спеки: 17 путей + `IMPROVEMENT-BACKLOG.md`
  как учётный файл формана — совпадает) и против `FORBIDDEN_RX` (полный «Не входит»: ноутбуки, `build_site.py`, `env/build.py`, `env/*.html`,
  `env/vendor/`, `env/css/*` кроме `app.css`, `env/js/*` кроме `plotly-theme.js`, `runner.py`, `rc/*`, `heavy|interact|timeouts.json`,
  `exec_helpers.py`, `build.py`, `restyle*.py`, манифесты, `numbers.md`/`run-outputs.json`, `svg|png|gif`, `test_ENV46.py`, ADR 0001…0046).
  Детектор: `README.md` → нарушение; 4 разрешённых пути → нет; 15 запрещённых путей — каждый ловится `FORBIDDEN_RX`.
- Код теста:
  ```python
  ALLOWED_RX = [
      r'^design/tokens\.json$', r'^design/build_tokens\.py$', r'^env/css/app\.css$', r'^env/js/plotly-theme\.js$',
      r'^site/extra\.css$', r'^figures/style/dark\.mplstyle$', r'^figures/style/light\.mplstyle$',
      r'^figures/palette\.py$', r'^figures/fix_dark_svg\.py$', r'^docs/decisions/0047-.*\.md$',
      r'^specs/VIS-01\.md$', r'^tests/test_VIS01\.py$', r'^tests/fixtures/vis-01-.*\.json$',
      r'^tests/test_ENV01\.py$', r'^tests/README\.md$', r'^reports/(coder|tester|reviewer)-VIS-01\.md$',
      r'^reports/cycles/VIS-01-.*\.json$', r'^IMPROVEMENT-BACKLOG\.md$',
  ]
  FORBIDDEN_RX = [  # полный «Не входит» specs/VIS-01.md §Границы — см. tests/test_VIS01.py, строки 84–95
      r'\.ipynb$', r'^site/build_site\.py$', r'^env/build\.py$', r'^env/[^/]+\.html$', r'^env/vendor/',
      r'^env/css/(?!app\.css$)', r'^env/js/(?!plotly-theme\.js$)',
      r'^figures/runner\.py$', r'^figures/rc/', r'^figures/(heavy|interact|timeouts)\.json$', r'^tests/exec_helpers\.py$',
      r'^figures/build\.py$', r'^figures/restyle[^/]*\.py$', r'^figures/[^/]+/manifest\.json$',
      r'^figures/[^/]+/(numbers\.md|run-outputs\.json)$', r'^figures/[^/]+/.*\.(svg|png|gif)$', r'^tests/test_ENV46\.py$',
      r'^docs/decisions/(?!0047-)',
  ]

  def outside_allowed(paths):
      return [n for n in paths if not any(re.match(rx, n) for rx in ALLOWED_RX)]

  def test_inv_6_vis24_diff_within_allowed_paths():
      changed = _changed_paths(BOUNDARY)
      outside = outside_allowed(changed)
      assert outside == [], f'вне разрешённых путей: {outside}'
      forbidden = [n for n in changed if any(re.search(rx, n) for rx in FORBIDDEN_RX)]
      assert forbidden == [], forbidden

  def test_inv_6_vis24_detector_path_outside_list_is_violation():
      assert outside_allowed(['README.md']) == ['README.md']
      assert outside_allowed(['design/tokens.json', 'figures/fix_dark_svg.py', 'tests/test_VIS01.py',
                              'IMPROVEMENT-BACKLOG.md']) == []
      banned = ['1. Дизайн и анализ экспериментов/06. X/lecture.ipynb', 'figures/build.py', 'figures/restyle_gif.py',
                'tests/test_ENV46.py', 'figures/l06/manifest.json', 'figures/l06/c1-light.svg', 'figures/runner.py',
                'figures/rc/matplotlibrc', 'env/css/html-output.css', 'env/js/other.js', 'env/vendor/x.js',
                'env/build.py', 'env/presenter.html', 'site/build_site.py', 'docs/decisions/0046-reader-repository.md']
      assert [n for n in banned if not any(re.search(rx, n) for rx in FORBIDDEN_RX)] == []
  ```
- Лог (pytest):
  ```
  PASSED tests/test_VIS01.py::test_inv_6_vis24_diff_within_allowed_paths
  PASSED tests/test_VIS01.py::test_inv_6_vis24_detector_path_outside_list_is_violation
  ```
- Лог прямой сверки (дифф от `cb98712` до `HEAD`, 16 путей):
  ```
  git diff --name-only cb98712 HEAD: 16 путей
      IMPROVEMENT-BACKLOG.md | разрешён
      design/build_tokens.py | разрешён
      design/tokens.json | разрешён
      docs/decisions/0047-visual-language.md | разрешён
      env/css/app.css | разрешён
      env/js/plotly-theme.js | разрешён
      figures/fix_dark_svg.py | разрешён
      figures/palette.py | разрешён
      figures/style/light.mplstyle | разрешён
      reports/coder-VIS-01.md | разрешён
      site/extra.css | разрешён
      specs/VIS-01.md | разрешён
      tests/README.md | разрешён
      tests/fixtures/vis-01-app-css-baseline.json | разрешён
      tests/test_ENV01.py | разрешён
      tests/test_VIS01.py | разрешён
  детектор VIS-24 outside_allowed([README.md]): ['README.md']
  ```
  Рабочие (незакоммиченные) изменения этапа 1 — `tests/test_VIS01.py` и `reports/tester-VIS-01.md` — оба входят в `ALLOWED_RX`;
  после коммита VIS-24 останется зелёным.

## Скрипт VIS-3 (числа по ноутбукам)

Независимый от теста скрипт (`%TEMP%\vis01_tester\vis3_palette.py`, вне репозитория): `json.loads` по всем ноутбукам
`1. Дизайн и анализ экспериментов/*/lecture.ipynb` и `*/practice.ipynb`, объединение `source` code-ячеек, поиск подстроки цвета без учёта регистра.

```python
import glob, json, sys
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve()
COURSE = ROOT / '1. Дизайн и анализ экспериментов'
tokens = json.loads((ROOT / 'design' / 'tokens.json').read_text(encoding='utf-8'))
data = tokens['palette']['data']

nbs = sorted(glob.glob(str(COURSE / '*' / 'lecture.ipynb')) + glob.glob(str(COURSE / '*' / 'practice.ipynb')))
print(f'ноутбуков: {len(nbs)}')

def code_text(nb):
    # nbformat: source — string | list[string] (в корпусе л05 и л07 хранят source строкой, остальные — списком).
    out, str_cells = [], 0
    for c in nb['cells']:
        if c.get('cell_type') != 'code':
            continue
        src = c.get('source') or ''
        if isinstance(src, str):
            str_cells += 1
        else:
            src = ''.join(src)
        out.append(src)
    return '\n'.join(out), str_cells

rows = []
for p in nbs:
    nb = json.loads(Path(p).read_text(encoding='utf-8'))
    text, str_cells = code_text(nb)
    rel = Path(p).parent.name + '/' + Path(p).name
    present = {name: color.lower() in text.lower() for name, color in data.items()}
    rows.append((rel, present))
    if str_cells:
        print(f'  источник-строка (не список): {rel} — code-ячеек со source-string: {str_cells}')

print('\nПо ноутбукам (1 — цвет есть в source code-ячейки):')
for rel, present in rows:
    print(f"  {rel:<48} " + ' '.join(f'{n}={int(v)}' for n, v in present.items()))

print('\nИтог (ноутбуков из 24 с цветом):')
counts = {name: sum(1 for _, present in rows if present[name]) for name in data}
for name, color in data.items():
    print(f"  {name:<8} {color}  {counts[name]}")

expected = {'h0': 18, 'h1': 18, 'target': 17, 'neutral': 16}
print('\nОжидание спеки (VIS-3): 18/18/17/16 →', 'СОВПАДАЕТ' if counts == expected else f'РАСХОЖДЕНИЕ: {counts}')
sys.exit(0 if counts == expected and len(nbs) == 24 else 1)
```

Вывод (`.venv-tests\Scripts\python.exe vis3_palette.py .`, rc=0):
```
ноутбуков: 24
  источник-строка (не список): 05. Методы ускорения AB тестов/lecture.ipynb — code-ячеек со source-string: 20
  источник-строка (не список): 07. Опасность малой мощности. Ошибки S и M типов/lecture.ipynb — code-ячеек со source-string: 15

По ноутбукам (1 — цвет есть в source code-ячейки):
  01. Статистика в Python. Бутстрап/lecture.ipynb  h0=1 h1=1 target=1 neutral=0
  02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb h0=0 h1=0 target=0 neutral=0
  03. Метрики и доверие к тесту/lecture.ipynb      h0=1 h1=1 target=1 neutral=1
  04. Множественное тестирование гипотез/lecture.ipynb h0=0 h1=0 target=0 neutral=0
  05. Методы ускорения AB тестов/lecture.ipynb     h0=1 h1=1 target=1 neutral=1
  06. Подбор уровня значимости и размера выборки теста/lecture.ipynb h0=1 h1=1 target=1 neutral=1
  07. Опасность малой мощности. Ошибки S и M типов/lecture.ipynb h0=1 h1=1 target=1 neutral=1
  08. Графическое Тестирование/lecture.ipynb       h0=1 h1=1 target=1 neutral=1
  09. Последовательное тестирование/lecture.ipynb  h0=1 h1=1 target=1 neutral=1
  10. Futility-анализ/lecture.ipynb                h0=0 h1=0 target=0 neutral=0
  11. Switchback тестирование/lecture.ipynb        h0=1 h1=1 target=1 neutral=1
  12. Кластерные AB тесты/lecture.ipynb            h0=1 h1=1 target=1 neutral=1
  13. Байесовские AB тесты/lecture.ipynb           h0=1 h1=1 target=1 neutral=1
  14. Многорукие бандиты (MAB)/lecture.ipynb       h0=1 h1=1 target=1 neutral=1
  15. Interleaving тестирование/lecture.ipynb      h0=1 h1=1 target=1 neutral=1
  16. Мета-анализ AB тестов/lecture.ipynb          h0=1 h1=1 target=1 neutral=1
  17. AB тесты в компаниях/lecture.ipynb           h0=1 h1=1 target=1 neutral=1
  П1. ЦПТ. Дельта метод. Построение оценок и доверительных интервалов/practice.ipynb h0=1 h1=1 target=0 neutral=0
  П2. Тестирование новой страницы чекаута. AB тест на z тесте/practice.ipynb h0=0 h1=0 target=0 neutral=0
  П3. Тестирование в оффлайне/practice.ipynb        h0=1 h1=1 target=1 neutral=1
  П4. Последовательное тестирование/practice.ipynb h0=1 h1=1 target=1 neutral=1
  П5. Кластерные AB тесты на практике/practice.ipynb h0=0 h1=0 target=0 neutral=0
  П6. Байесовские AB тесты/practice.ipynb          h0=0 h1=0 target=0 neutral=0
  П7. Финальный кейс/practice.ipynb                h0=1 h1=1 target=1 neutral=1

Итог (ноутбуков из 24 с цветом):
  h0       #4C72B0  18
  h1       #C44E52  18
  target   #55A868  17
  neutral  #7F7F7F  16

Ожидание спеки (VIS-3): 18/18/17/16 → СОВПАДАЕТ
```

**Честная оговорка о первом прогоне.** Первый вариант моего скрипта учитывал `source` только как список (`isinstance(src, list)`) и дал
**16/16/15/14** — расхождение со спекой. Причина найдена и подтверждена кодом: в `lecture.ipynb` л05 (20 code-ячеек) и л07 (15 code-ячеек)
`source` хранится **строкой** (валидный nbformat `multiline_string`), а именно в этих двух ноутбуках есть все 4 цвета. После исправления
скрипта (оба представления) — **18/18/17/16**, что совпадает со спекой и с тестом `test_inv_3_vis3_palette_data_in_notebooks`
(его `_code` корректно обрабатывает оба представления). **Вывод: число спеки верно; FAIL не фиксируется.** Замечание для ADR/спеки: число
«18/18/17/16 из 24» корректно только при разборе `source` и как строки, и как списка — скрипт, читающий только список, даст 16/16/15/14.

Побочно (VIS-22): тем же подходом проверены 7 абзацев ADR с числами в единицах — все имеют нумерованный источник (`reviews/`, `ADR 0034`,
`ENV-63`, `VIS-02` …) или «оценка», поэтому ужесточённый regex источника в тесте проходит без исключений.

## Непокрытые инварианты

Машинно непроверяемых инвариантов в спеке нет — все 10 пунктов покрыты тестами. Ограничения качества (не FAIL):

- **VIS-22 (контентная часть)** — проверяется наличие оговорённых терминов/разделов и правило «число → источник»; **смысловая** правильность
  формулировок D1–D7 (например, что D1 не обещает «константы читают `restyle.py`») машинно не проверяется — это задача ревьюера (§Риски спеки:
  «ревьюер сверяет D1/D7/Инварианты с §Т.4»). Для машинной проверки нужен эталонный текст решений — его нет.
- **VIS-23(д)** — проверяется наличие статус-абзаца и отсутствие запрещённых формулировок; семантика отчёта — ревьюер.
- **Критерий 2 (seaborn)** — в этом окружении seaborn 0.13.2 есть, проверка выполнена (не skip). В отчёте кодера указан skip — это верно
  для его окружения (Python 3.13 без seaborn), в `.venv-tests` формана тест выполняется.
- **Критерий 6 и полный быстрый набор (этап 2)** — выполнены, см. раздел «Этап 2»: набор критерия 6 в Docker — 142 passed / 0 failed;
  полный быстрый набор (прогон формана) — 9 красных, все вне VIS-01. Сборку сайта (критерий 7) тестер отдельно не запускал; её подтверждает
  лог куска 2 (фикстура `built_site`): `python -I /work/site/build_site.py` → `returncode=0`, stdout
  `lessons: 24 / playbook pages: 5 / bank pages: 9 / env: lessons 24, slides 510`. Оба «сборочных» красных — ENV-67: `test_env60_4` ожидает
  строку «slides 494» (в ENV-67 слайдов стало 510), `test_B06a` падает на вложенном прогоне B01–B05 (1 failed = B05), а не на сборке.

## Замечания форману (вне границ тестера, ничего не менял)

1. `tests/README.md:170` (строка `tests/test_VIS01.py`) не упоминает два добавленных детектора (VIS-1 — мутант в каждом из шести файлов;
   VIS-2 — копия всего корпуса и строгий список исключений). Противоречий нет, описание можно дополнить в коммите задачи.
2. В корне репозитория во время этапа 1 появлялись и исчезали пустые каталоги `tmp????????` (untracked) — это активность **параллельного**
   быстрого набора (мои прогоны работают в `%TEMP%` и `tmp_path` pytest). На VIS-24 не влияют (untracked не входят в `git diff`), но перед
   коммитом стоит убедиться, что они не останутся в рабочем дереве.
3. `reports/coder-VIS-01.md` на этапе 1 был изменён вне коммита (2 строки таблицы «Проверки») — VIS-23(д) и VIS-24 это допускали; на этапе 2
   файл закоммичен в `3f8be76` (дополнен разделом о полном наборе; статус VIS-02b сохранён — тест VIS-23(д) зелёный в Docker).
4. (Этап 2) Детектор `test_inv_6_vis24_detector_path_outside_list_is_violation` не содержит явного случая «`docs/PROGRESS.md` разрешён» —
   добавление формана (`^docs/PROGRESS\.md$`) проверено мной вручную в Docker (раздел «Этап 2», п. 2): путь разрешён, похожие пути —
   нарушение. По условиям этапа 2 тест не менялся; случай можно добавить в следующем круге.

## Этап 2 (набор критерия 6 спеки, правки формана, полный быстрый набор)

Условия этапа: HEAD `3f8be76` на `autonomous-merged` (правки тестера и отчёт этапа 1 закоммичены форманом; `fc8b10d` — ENV-68 в бэклоге),
рабочее дерево чистое (`git status --short` — пусто). Рабочий контур — Docker `course-tests:latest` (Python 3.12.16), нативный запуск не
использовался. Команда прогонов:

```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest <файлы> -q -m "not slow" -p no:cacheprovider -rfEs
```

### 2.1. Набор критерия 6 спеки — PASS

Критерий 6: «Тесты VIS-1…VIS-3, VIS-22…VIS-24 зелёные; ENV-06/10/13/20/28/32/44/46/51/58 зелёные без правок (`tests/test_ENV46.py` — без
изменений в диффе)».

**«Без правок»:** `git diff --name-only cb98712 HEAD` (17 путей) не содержит ни одного из `tests/test_ENV06.py`, `test_ENV10.py`,
`test_ENV13.py`, `test_ENV20.py`, `test_ENV28.py`, `test_ENV32.py`, `test_ENV44.py`, `test_ENV46.py`, `test_ENV51.py`, `test_ENV58.py`;
`git diff --stat cb98712 HEAD -- tests/test_ENV46.py` → пусто (rc=0). Единственный тест в диффе вне VIS-01 — `tests/test_ENV01.py`
(разрешён спекой; в наборе ниже — зелёный).

Полный вывод прогона (`%TEMP%\vis01_tester\stage2_criterion6.log`, rc=0):

```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS01.py tests/test_ENV06.py tests/test_ENV10.py tests/test_ENV13.py tests/test_ENV20.py tests/test_ENV28.py tests/test_ENV32.py tests/test_ENV44.py tests/test_ENV46.py tests/test_ENV51.py tests/test_ENV58.py -q -m "not slow" -p no:cacheprovider -rfEs
........................................................................ [ 41%]
..........................................ssssssssssssssssssssssss...s.. [ 83%]
s..........sssss.............                                            [100%]
=========================== short test summary info ============================
SKIPPED [24] tests/test_ENV28.py:262: build.py --verify сверяет id docker-образа
SKIPPED [2] tests/test_ENV26.py:371: нет headless-браузера (Chrome/Edge/Chromium): ENV-104 проверен структурно
SKIPPED [4] tests/test_ENV51.py:566: нет headless-браузера (Chrome/Edge/Chromium): ENV-104 проверен структурно
SKIPPED [1] tests/test_ENV51.py:671: нет headless-браузера (Chrome/Edge/Chromium): ENV-104 проверен структурно
142 passed, 31 skipped, 2 deselected in 156.20s (0:02:36)
```

Разбор: **142 passed, 0 failed** — 30 тестов VIS-01 (все 10 пунктов инвариантов, включая VIS-23(д) по дополненному отчёту кодера и VIS-22
по ADR рев. 3) + 112 ENV-тестов; 31 skipped — все по окружению контейнера, не по VIS-01: 24 × `test_ENV28b_verify_ok_without_rerun[*]`
(нужен docker внутри docker), 2 × `test_ENV26` + 5 × `test_ENV51` (нет headless-браузера, ENV-104 проверен структурно); 2 deselected —
`-m "not slow"`. Против набора формана на `1b4523d`+правки (`test_VIS01 + test_ENV01 + test_ENV46 + test_ENV28 + test_B13h`: 115 passed,
24 skipped) — расхождений нет по общим файлам; `test_VIS01.py` в Docker: 30 passed, 0 skipped.

### 2.2. Правки формана в `3f8be76` (`specs/VIS-01.md`, `tests/test_VIS01.py`) — согласовано

`git show 3f8be76 -- specs/VIS-01.md tests/test_VIS01.py` (часть правок — мои усиления этапа 1, они вошли как есть):

| Спека §Границы | Тест `ALLOWED_RX` | Итог |
|---|---|---|
| «`IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md` — только форман (учётные файлы DoD; коммит `08d3469`). Поправка круга 2 (2026-12-18): `docs/PROGRESS.md` добавлен в список — шаг 6 плана без него ломал бы VIS-24» | комментарий обновлён; добавлен `r'^docs/PROGRESS\.md$'` (19 regex) | **Согласовано**: разрешён ровно один точный путь `docs/PROGRESS.md`; «Не входит» (`FORBIDDEN_RX`) не менялся — `^docs/decisions/(?!0047-)` по-прежнему запрещает прочие ADR |

Проверка детектора VIS-24 после правки (в Docker, `python -c` с загрузкой `tests/test_VIS01.py`):

```
python 3.12.16
ALLOWED_RX содержит docs/PROGRESS.md: True | длина 19
docs/PROGRESS.md -> []
README.md -> ['README.md']
docs/PROGRESS_v2.md, docs/progress.md, docs/PROGRESS.md.bak -> ['docs/PROGRESS_v2.md', 'docs/progress.md', 'docs/PROGRESS.md.bak']
дифф cb98712..HEAD: 17 путей | вне разрешённых: [] | forbidden: []
```

17 путей диффа `cb98712..HEAD` = 16 путей этапа 1 + `reports/tester-VIS-01.md`; `IMPROVEMENT-BACKLOG.md` (поправлен `fc8b10d`/ENV-68) —
разрешён; `docs/PROGRESS.md` пока в диффе нет (форман обновит при закрытии — путь уже разрешён). Детектор по-прежнему ловит чужой путь
(`README.md`), а добавление формана не открывает похожие (`docs/progress.md`, `.bak`, `_v2`) и не расширяет `docs/` целиком.
Тесты VIS-24 в наборе 2.1 — `test_inv_6_vis24_diff_within_allowed_paths`, `test_inv_6_vis24_detector_path_outside_list_is_violation` — PASSED.

### 2.3. Полный быстрый набор (прогон формана, Docker, HEAD `1b4523d` + правки тестов тестера)

4 контейнера кусками по файлам `tests/` (`-m "not slow"`). Числа сверены мной с логами формана
(`%TEMP%\vis01-docker-chunk-{0,1,2,3}.log`, итоговые строки):

| Кусок | failed | passed | skipped | deselected | Время |
|---|---|---|---|---|---|
| 0 | 1 | 777 | 8 | 18 | 3735.04s |
| 1 | 2 | 1118 | 50 | 52 | 4557.13s |
| 2 | 4 | 1772 | 22 | 41 | 6415.59s |
| 3 | 2 | 1314 | 9 | 43 | 3982.78s |
| **Итого** | **9** | **4981** | **89** | **154** | |

Все 9 красных и их классификация (по логам кусков + репро формана на базе `cb98712` без VIS-01: `%TEMP%\vis01-base-repro.log` —
`4 failed, 4 passed in 108.11s`, `%TEMP%\vis01-base-repro2.log` — `4 failed, 4 passed in 393.81s`):

**A. 8 — регрессия ENV-67 (вне VIS-01; воспроизведена на `cb98712` теми же тестами):**

| # | Тест | Кусок | Причина (из лога) |
|---|---|---|---|
| 1 | `tests/test_B05.py::test_inv_1_markdown_numbers_found_in_outputs_on_head` | 1 | карта Q29 неполна: нет ключей `('l10-sources','10.1201')`, `('l10-sources','0543.62059')`, `('l10-sources','10.1007')` |
| 2 | `tests/test_Q29.py::test_inv_1_q29_keys_complete_precise_and_unconfirmed_match[B05]` | 1 | то же: `B05: нет ключей [('l10-sources','0543.62059'), ('l10-sources','10.1007'), ('l10-sources','10.1201')]` |
| 3 | `tests/test_Q32.py::test_inv_2_unconfirmed_removed_and_registry_complete[B05]` | 2 | `B05: нет источника и нет записи в Q29_PARAMS: [('l10-sources','0543.62059'), ('l10-sources','10.1007'), ('l10-sources','10.1201')]` |
| 4 | `tests/test_Q32.py::test_inv_4_q29_fast_suite_green` | 2 | вложенный прогон `tests/test_Q29.py`: `1 failed, 30 passed` (тест 2) |
| 5 | `tests/test_B14b.py::test_inv_6_test_b05_numbers_green_without_new_allowed` | 3 | вложенный прогон B05: `1 failed` (тест 1) |
| 6 | `tests/test_B06a.py::test_inv_6_site_builds_and_b01_b05_suites_green` | 2 | сборка rc=0; вложенный прогон B01–B05: `1 failed, 655 passed` (тест 1) |
| 7 | `tests/test_ENV55.py::test_env168_source_practice_figures_intact` | 3 | сборка rc=0, но `assert "env: lessons 24, slides 494" in stdout` — фактически «slides 510» (тот же ENV-67, что и #8) |
| 8 | `tests/test_ENV60.py::test_env60_4_site_build_ok_and_header_without_readme_passport` | 2 | сборка rc=0, но ожидается «env: lessons 24, slides 494», фактически «slides 510» |

Общее у всех восьми: они читают markdown/слайды лекций, изменённые ENV-67 («Источники» → слайдов 494→510, в markdown л10 —
идентификаторы DOI/arXiv `10.1201`, `0543.62059`, `10.1007`), а не файлы VIS-01 (`tokens.json`, `build_tokens.py`, `app.css`,
`plotly-theme.js`, `extra.css`, `*.mplstyle`, `palette.py`, `fix_dark_svg.py`). На базе `cb98712` (без VIS-01) красные те же 8 → причиной
является ENV-67, а не VIS-01; учтены в бэклоге как ENV-68 (`fc8b10d`).

Моя выборочная перепроверка на HEAD `3f8be76` в Docker (`%TEMP%\vis01_tester\stage2_env68_check.log`) — тесты 1, 2 и B13h:

```
.FF                                                                      [100%]
FAILED tests/test_B05.py::test_inv_1_markdown_numbers_found_in_outputs_on_head
  AssertionError: карта Q29_SOURCES ∪ Q29_PARAMS неполна: нет ключей [('l10-sources', '10.1201'), ('l10-sources', '0543.62059'), ('l10-sources', '10.1007')]; лишние []
FAILED tests/test_Q29.py::test_inv_1_q29_keys_complete_precise_and_unconfirmed_match[B05]
  AssertionError: B05: нет ключей [('l10-sources', '0543.62059'), ('l10-sources', '10.1007'), ('l10-sources', '10.1201')]; лишние []
2 failed, 1 passed in 21.30s
```

(1 passed — `tests/test_B13h.py::test_inv_6_changed_paths_within_allowed_set`.)

**B. 1 — артефакт рабочего дерева (снят коммитом):** `tests/test_B13h.py::test_inv_6_changed_paths_within_allowed_set` (кусок 0) брал в
«изменённые пути» untracked `reports/tester-VIS-01.md` рабочего дерева. После коммита `3f8be76`: форман — 115 passed / 24 skipped на
`test_B13h + test_VIS01 + test_ENV01 + test_ENV46 + test_ENV28`; мой прогон (выше) — **PASSED**. Относится к свойству теста B13h (читает
`git status`, а не дифф) — на усмотрение формана, вне VIS-01.

**Вывод по полному набору:** набор не зелёный (9 failed), но ни один красный не связан с VIS-01; после снятия артефакта — 8 красных ENV-67,
зарегистрированных как ENV-68. Для VIS-01 быстрый набор считаю чистым: тестов VIS-01 среди красных нет, тестов с фикстурой `built_site`
среди красных по причине VIS-01 нет (два «сборочных» красных — ENV-67, сборка rc=0).

### 2.4. Итог этапа 2

- Набор критерия 6 спеки: **PASS** (142 passed, 0 failed, 31 skipped по окружению, 2 deselected; `test_ENV46.py` без изменений в диффе).
- Правки формана `3f8be76` (спека ↔ `ALLOWED_RX`): **согласовано**, детектор VIS-24 ловит чужой путь.
- Полный быстрый набор: 9 failed / 4981 passed / 89 skipped / 154 deselected — **все красные вне VIS-01** (8 — ENV-67/ENV-68, репро на
  `cb98712`; 1 — артефакт untracked, зелёный после коммита).
- **Итоговый вердикт тестера по VIS-01: ALL_PASS.**

## Круг 3 (исправление по ревью — коммит `1a81c3b`)

**Причина ревьюера** (`reports/reviewer-VIS-01.md`, вердикт FIX): сгенерированный `figures/palette.py` (docstring из `PALETTE_HEADER`
и docstring модуля `design/build_tokens.py`) называл читателями констант `restyle.py`/`restyle_gif.py`, хотя по решению формана в VIS-01
константы читает только `fix_dark_svg.py` (перевод `restyle*` — VIS-02b). **Правка кодера:** два docstring, перегенерация `palette.py`,
ADR 0047 («Контекст», «Альтернативы», ревизия 4), раздел «Круг 3» в `reports/coder-VIS-01.md`.

Условия проверки: HEAD `1a81c3b` на `autonomous-merged`; контур — Docker `course-tests:latest` (Python 3.12.16); тесты в круге 3 не менялись
(правка — текст, инварианты те же). `git status --short` на момент прогона: только untracked `reports/reviewer-VIS-01.md` (отчёт ревьюера,
не тестера; путь разрешён `ALLOWED_RX`).

### 3.1. `tests/test_VIS01.py` целиком на HEAD `1a81c3b` — PASS

```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS01.py -q -m "not slow" -p no:cacheprovider -rfEs
..............................                                           [100%]
30 passed in 10.81s
```

Лог: `%TEMP%\vis01_tester\round3_vis01.log`, rc=0; 0 failed, 0 skipped, 0 deselected. Все 10 пунктов (VIS-1, VIS-2, VIS-3, VIS-22,
VIS-23 а–д, VIS-24) зелёные на новом HEAD — в том числе VIS-1 (перегенерированный `palette.py` байт-равен выводу нового генератора,
`--check` rc=0), VIS-22 (ADR рев. 4) и VIS-23(д) (дополненный отчёт кодера: статус VIS-02b сохранён, запрещённых формулировок нет).

### 3.2. Что изменилось в `1a81c3b` — только текст docstring

`git show 1a81c3b --stat`: 4 файла — `design/build_tokens.py` (+9/−5), `docs/decisions/0047-visual-language.md` (+10/−7),
`figures/palette.py` (+6/−4), `reports/coder-VIS-01.md` (+25). `git show 1a81c3b -- figures/palette.py design/build_tokens.py`: в
`build_tokens.py` затронуты docstring модуля (строки 9–13: «константы; в VIS-01 читает только figures/fix_dark_svg.py … перейдут в VIS-02b»)
и текст `PALETTE_HEADER` (строки 244–252); в `palette.py` — только docstring модуля (строки 1–10). Ни одного изменённого оператора.

Строгое сравнение ревизий `3f8be76` (круг 2) и `1a81c3b` (круг 3) — обе выгружены `git show` во временные файлы, сравнение в Docker
(`%TEMP%\vis01_tester\round3_ast.py` → `round3_ast.out`):

```
python 3.12.16
=== figures/palette.py: константы (значения модуля) ===
константы (круг 3): 7 ['DARK_BG', 'DARK_BORDER', 'DARK_MUTED', 'DARK_PLATE', 'DARK_TEXT', 'LIGHT_FILLS', 'THEME_TEXT']
  DARK_BG      '#111418'                    -> '#111418'                    равны
  DARK_BORDER  '#2b313a'                    -> '#2b313a'                    равны
  DARK_MUTED   '#9aa3af'                    -> '#9aa3af'                    равны
  DARK_PLATE   '#181c22'                    -> '#181c22'                    равны
  DARK_TEXT    '#e8eaed'                    -> '#e8eaed'                    равны
  LIGHT_FILLS  ('#ffffff', '#f8f8f8', '#f0f0f0', '#eaeaea') -> ('#ffffff', '#f8f8f8', '#f0f0f0', '#eaeaea') равны
  THEME_TEXT   '#262626'                    -> '#262626'                    равны
набор и значения констант совпадают: True
текст после docstring байт-равен (константы, комментарии, LIGHT_FILLS): True
AST без docstring равен: True
=== design/build_tokens.py: логика без docstring модуля и без текста PALETTE_HEADER ===
AST равен: True
PALETTE_HEADER изменился (ожидание — да, только текст): True
PALETTE_SELECTORS равны: True
имена функций генератора равны: True
=== генератор круга 2 на HEAD: вывод должен совпасть с коммитом (в файлах меняется только palette.py) ===
render_all(круг 2) == render_all(круг 3): False
  env/css/app.css                    в HEAD == вывод круга 3: True | == вывод круга 2: True
  env/js/plotly-theme.js             в HEAD == вывод круга 3: True | == вывод круга 2: True
  site/extra.css                     в HEAD == вывод круга 3: True | == вывод круга 2: True
  figures/style/dark.mplstyle        в HEAD == вывод круга 3: True | == вывод круга 2: True
  figures/style/light.mplstyle       в HEAD == вывод круга 3: True | == вывод круга 2: True
  figures/palette.py                 в HEAD == вывод круга 3: True | == вывод круга 2: False
=== design/build_tokens.py --check в контейнере на HEAD ===
rc = 0 | design/tokens.json: OK
```

Вывод: `render_all` кругов 2 и 3 различается **только** `palette.py` (его docstring) — остальные пять файлов генератор выводит
побайтно так же; в HEAD все шесть файлов равны выводу генератора круга 3. Значения констант соответствуют токенам (`themes.dark.*`,
`figure.light.text`, `figure.light.plate-fills`) — это же подтверждает VIS-23(в) (`fix_dark_svg` читает те же значения).

### 3.3. VIS-23 (а, б, в, г, д) на HEAD `1a81c3b` — PASS

Тесты (в прогоне 3.1): `test_inv_5_vis23a_manifests_untouched_and_tool_sha`, `test_inv_5_vis23a_detector_changed_tool_byte_changes_hash`,
`test_inv_5_vis23b_build_py_untouched`, `test_inv_5_vis23b_detector_palette_in_tool_files_is_violation`,
`test_inv_5_vis23c_fix_dark_svg_constants_equal_tokens`, `test_inv_5_vis23g_diff_touches_no_figure_pipeline_files`,
`test_inv_5_vis23d_report_status_is_deferred_to_vis02b` — все PASSED. Прямые git-проверки (вывод команд; текст после `#` — мои пояснения,
не вывод git):

```
$ git diff --stat cb98712 HEAD -- figures/restyle.py figures/restyle_gif.py figures/build.py figures/palette.py
 figures/palette.py | 18 ++++++++++++++++++      # первые три пусты; palette.py — новый файл круга 2 (18 строк)
$ git diff --stat cb98712 HEAD -- 'figures/*/manifest.json'
(пусто)                                rc=0     # манифестов в git: 24 (git ls-files 'figures/*/manifest.json')
$ git diff --name-only 3f8be76 HEAD
design/build_tokens.py
docs/decisions/0047-visual-language.md
figures/palette.py
reports/coder-VIS-01.md
reports/tester-VIS-01.md            # отчёт этапа 2 (53f67de); сам 1a81c3b — первые четыре
$ git diff --name-only cb98712 HEAD | wc -l   → 17 путей (как на этапе 2; docs/PROGRESS.md пока нет)
$ git diff --quiet cb98712 HEAD -- figures/build.py        rc=0
$ git diff --quiet cb98712 HEAD -- figures/restyle.py      rc=0
$ git diff --quiet cb98712 HEAD -- figures/restyle_gif.py  rc=0
$ git status --short -- figures tests/test_ENV46.py        (пусто)
```

| Пункт | Статус | Основание |
|---|---|---|
| (а) 24 манифеста байт-равны `cb98712`, `tool_sha256 == _env_hashes(занятие)[2]` | PASS | дифф манифестов пуст; тест + детектор PASSED (docker не нужен) |
| (б) `build.py` байт-равен `cb98712`, `palette.py` не в `TOOL_FILES` | PASS | `git diff --quiet … build.py` rc=0 (в базе `palette.py` не существовало); тест + детектор PASSED |
| (в) константы `fix_dark_svg` = токенам | PASS | тест PASSED; таблица 3.2 — значения не менялись с круга 2 |
| (г) в диффе нет манифестов, `restyle*.py`, `build.py` | PASS | прямые проверки rc=0; тест PASSED |
| (д) отчёт кодера: статус VIS-02b, нет запрещённых формулировок | PASS | тест PASSED по рабочему файлу с разделом «Круг 3» |

### 3.4. ADR 0047 рев. 4 — согласовано с решением формана

`git show 1a81c3b -- docs/decisions/0047-visual-language.md`: «Контекст» — «шести местах — источник и пять потребителей» (`app.css`,
`plotly-theme.js`, `restyle.py`, `restyle_gif.py`, `dark.mplstyle`, `fix_dark_svg.py`) с оговоркой, что infra-audit §7 п. 1 называет 5 мест
без `restyle_gif.py`, а фактический счёт — по базе `cb98712`; строка таблицы «Альтернативы» («оставить литералы») обновлена с «пяти» на
«шесть»; добавлена ревизия 4 («без изменений решений»). Упоминания `restyle` в ADR на HEAD — 18 строк, 25 вхождений (`Select-String … -Pattern 'restyle'`),
все в контексте «исторически хранили литералы» / «файлы хеша инструмента, VIS-01 не трогает» / «хранят литералы до VIS-02b» / «VIS-02b
переводит»; ни одно не говорит, что `palette.py` читают `restyle*.py`, т.е. противоречие, названное ревьюером, снято и не перенесено в ADR.
Новых чисел с единицами (px/МБ/ч/%) правка не добавила; тесты VIS-22 (`test_inv_4_vis22_adr_is_draft_with_decisions`,
`test_inv_4_vis22_numbers_with_units_have_source`) — PASSED. Число «6» в «Контексте» перечислимо по списку файлов в том же предложении.

### 3.5. Итог круга 3

- Причина ревьюера закрыта: читатель констант в docstring `palette.py`/генератора — только `fix_dark_svg.py`, `restyle*` — VIS-02b.
- Побочных изменений нет: константы, логика генератора и 5 из 6 генерируемых файлов побайтно неизменны; `--check` rc=0.
- `tests/test_VIS01.py` на HEAD `1a81c3b`: **30 passed / 0 failed**. VIS-23 а–д — PASS (тесты + прямой diff). VIS-24: 17 путей диффа
  `cb98712..HEAD`, все разрешены (в т.ч. 4 пути круга 3 и untracked отчёт ревьюера).
- **Вердикт тестера по кругу 3: ALL_PASS.**

## После закрытия: фиксация границ задачи (HEAD `31027a8`, 2026-12-18)

**Причина (дефект найден форманом после закрытия VIS-01 с ревью PASS).** `test_inv_5_vis23g_diff_touches_no_figure_pipeline_files`
(VIS-23(г)) и `test_inv_6_vis24_diff_within_allowed_paths` (VIS-24) считали `git diff --name-only cb98712 HEAD`. HEAD двигается
каждой следующей задачей — например, ENV-68 поправит `tests/test_B05.py`, `tests/test_Q29.py` и т.п. — поэтому оба теста стали бы
красными по причинам, не связанным с VIS-01. Задача закрыта коммитом `31027a8` («VIS-01: ревью PASS (круг 3) — задача закрыта…»):
дифф задачи заморожен, и проверять нужно ровно его — `cb98712..31027a8`.

**Правка — только `tests/test_VIS01.py` и этот отчёт** (остальные 30 тестов файла не менялись: `git diff` затрагивает только
перечисленные ниже фрагменты; ничего не коммитировалось, пакеты не ставились, `worktree/prune/gc/stash/checkout` не использовались):

1. Константа `VIS01_END = '31027a8'` с комментарием: закрывающий коммит задачи; дифф границ — `BOUNDARY..VIS01_END`; HEAD двигается
   следующими задачами — на вердикт VIS-23(г)/VIS-24 не влияет.
2. Хелперы: `_git(*args, cwd=ROOT)` — необязательный `cwd` (по умолчанию как раньше, поведение прочих тестов не меняется);
   `_changed_paths(base, end, cwd=ROOT)` — дифф `<base>..<end>` вместо `<base>..HEAD` (нет объектов — skip с причиной); новый
   `_synthetic_repo(tmp_path, commits)` — синтетическая история во временном каталоге (`git init`/`commit`; без git — skip с
   причиной, неудавшийся коммит — fail: детектор не должен молча проходить).
3. VIS-23(г) и VIS-24: тело вынесено в `vis23g_problems(changed)` / `in_forbidden(paths)`, оба теста берут
   `_changed_paths(BOUNDARY, VIS01_END)`; прежние детекторы сохранены без изменений.
4. Новый детектор на каждый тест — на синтетической истории base → «задача» (= END) → «позже»: путь вне списка, изменённый
   **после** END, в дифф base..END не попадает (вердикт чист), хотя в диффе base..HEAD он есть (дефект с HEAD воспроизведён);
   мутант — тот же путь, изменённый **внутри** диапазона (второй репозиторий), — ловится. Для VIS-24 в мутанте проверяются обе
   половины тела (`outside_allowed` и `in_forbidden`).
5. Docstring файла: строка VIS-24 таблицы инвариантов — «`git diff --name-only cb98712..VIS01_END`»; строка VIS-23(г) —
   «в диффе cb98712..VIS01_END … Детекторы (а), (б), (г)».

- Код (новые и изменённые фрагменты `tests/test_VIS01.py`):
  ```python
  VIS01_END = '31027a8'     # закрывающий коммит задачи «VIS-01: ревью PASS (круг 3)…»: дифф границ — BOUNDARY..VIS01_END.
                            # HEAD двигается следующими задачами (ENV-68 правит tests/test_B05.py, test_Q29.py …) — на вердикт
                            # VIS-23(г)/VIS-24 не влияет: их дифф заморожен закрывающим коммитом.

  def _git(*args, cwd=ROOT):
      """stdout команды git (байты) или None, если git/объект недоступны; cwd — каталог репозитория (по умолчанию ROOT;
      синтетические истории детекторов границ — во временном каталоге)."""
      try:
          r = subprocess.run(['git', *args], cwd=cwd, capture_output=True)
      except OSError:
          return None
      return r.stdout if r.returncode == 0 else None

  def _changed_paths(base, end, cwd=ROOT):
      """Пути `git diff --name-only <base> <end>` — замороженный дифф задачи (BOUNDARY..VIS01_END), а не HEAD: коммиты
      следующих задач в него не входят. Без git-объектов — skip с причиной."""
      names = _git('diff', '--name-only', base, end, cwd=cwd)
      if names is None:
          pytest.skip(f'нет git-объектов {base}..{end} (границы диффа задачи)')
      return [n for n in names.decode('utf-8').splitlines() if n]

  def _synthetic_repo(tmp_path, commits):
      """Синтетическая история для детекторов границ (во временном каталоге): commits — [(сообщение, [пути])], каждый
      коммит пишет в каждый путь строку «сообщение». Возвращает (каталог репозитория, [sha коммитов] в порядке создания);
      без git в окружении — skip с причиной, коммит не удался — fail (детектор не должен молча проходить)."""
      repo = tmp_path / 'repo'
      repo.mkdir(parents=True)
      if _git('init', '-q', cwd=repo) is None:
          pytest.skip('в окружении нет git: синтетическая история для детектора невозможна')
      shas = []
      for msg, rels in commits:
          for rel in rels:
              p = repo / rel
              p.parent.mkdir(parents=True, exist_ok=True)
              p.write_text(msg + '\n', encoding='utf-8')
          added = _git('add', '-A', cwd=repo) is not None
          committed = added and _git('-c', 'user.name=vis01', '-c', 'user.email=vis01@example.com',
                                     'commit', '-q', '-m', msg, cwd=repo) is not None
          head = _git('rev-parse', 'HEAD', cwd=repo) if committed else None
          sha = head.decode('ascii').strip() if head else None
          assert sha and sha not in shas, f'синтетический коммит «{msg}» не создан'
          shas.append(sha)
      return repo, shas

  # ---- VIS-23(г)
  def vis23g_problems(changed):
      """Нарушения VIS-23(г): пути диффа, совпавшие с файлами пайплайна фигур (манифесты, restyle*.py, build.py)."""
      return [n for n in changed if any(re.search(rx, n) for rx in VIS23_FORBIDDEN_RX)]

  def test_inv_5_vis23g_diff_touches_no_figure_pipeline_files():
      bad = vis23g_problems(_changed_paths(BOUNDARY, VIS01_END))
      assert bad == [], f'файлы пайплайна фигур в диффе {BOUNDARY}..{VIS01_END}: {bad}'

  def test_inv_5_vis23g_detector_path_after_end_ignored_mutant_in_range_caught(tmp_path):
      repo, (base, end, _) = _synthetic_repo(tmp_path / 'later', [
          ('base', ['README.md']), ('task', ['design/tokens.json']), ('later', ['figures/build.py'])])
      frozen = _changed_paths(base, end, cwd=repo)
      assert frozen == ['design/tokens.json'], frozen
      assert vis23g_problems(frozen) == []
      assert vis23g_problems(_changed_paths(base, 'HEAD', cwd=repo)) == ['figures/build.py']   # дефект с HEAD воспроизведён
      repo, (base, end, _) = _synthetic_repo(tmp_path / 'mutant', [
          ('base', ['README.md']), ('task', ['design/tokens.json', 'figures/build.py']), ('later', ['tests/test_B05.py'])])
      mutant = _changed_paths(base, end, cwd=repo)
      assert 'figures/build.py' in mutant and 'tests/test_B05.py' not in mutant, mutant
      assert vis23g_problems(mutant) == ['figures/build.py']
      for rel in ('figures/l06/manifest.json', 'figures/restyle_gif.py'):
          assert vis23g_problems([rel]) == [rel]

  # ---- VIS-24
  def in_forbidden(paths):
      """Пути, совпавшие с «Не входит» (FORBIDDEN_RX), — вторая половина тела VIS-24."""
      return [n for n in paths if any(re.search(rx, n) for rx in FORBIDDEN_RX)]

  def test_inv_6_vis24_diff_within_allowed_paths():
      changed = _changed_paths(BOUNDARY, VIS01_END)
      outside = outside_allowed(changed)
      assert outside == [], f'вне разрешённых путей: {outside}'
      forbidden = in_forbidden(changed)
      assert forbidden == [], forbidden

  def test_inv_6_vis24_detector_path_after_end_ignored_mutant_in_range_caught(tmp_path):
      repo, (base, end, _) = _synthetic_repo(tmp_path / 'later', [
          ('base', ['README.md']), ('task', ['design/tokens.json']), ('later', ['tests/test_B05.py'])])
      frozen = _changed_paths(base, end, cwd=repo)
      assert frozen == ['design/tokens.json'], frozen
      assert outside_allowed(frozen) == [] and in_forbidden(frozen) == []
      assert outside_allowed(_changed_paths(base, 'HEAD', cwd=repo)) == ['tests/test_B05.py']   # дефект с HEAD воспроизведён
      repo, (base, end, _) = _synthetic_repo(tmp_path / 'mutant', [
          ('base', ['README.md']), ('task', ['design/tokens.json', 'tests/test_B05.py']), ('later', ['figures/build.py'])])
      mutant = _changed_paths(base, end, cwd=repo)
      assert 'tests/test_B05.py' in mutant and 'figures/build.py' not in mutant, mutant
      assert outside_allowed(mutant) == ['tests/test_B05.py'] and in_forbidden(mutant) == []
      assert in_forbidden([*mutant, 'figures/build.py']) == ['figures/build.py']
  ```
- Детектор детектора — мутант самого хелпера (Docker, `%TEMP%\vis01_pin\mutant_check.py`: модуль теста загружен по пути, тестовые
  функции вызваны напрямую с временным каталогом; `_changed_paths` подменён на старое поведение `<base>..HEAD`). С настоящим
  хелпером оба детектора проходят; с мутантом — падают ровно тем чужим путём, который и есть дефект:
  ```
  python 3.12.16 | VIS01_END = 31027a8 | BOUNDARY = cb98712
  test_inv_5_vis23g_detector_path_after_end_ignored_mutant_in_range_caught
     real helper   : PASS
     HEAD mutant   : FAIL(AssertionError): ['design/tokens.json', 'figures/build.py']
  test_inv_6_vis24_detector_path_after_end_ignored_mutant_in_range_caught
     real helper   : PASS
     HEAD mutant   : FAIL(AssertionError): ['design/tokens.json', 'tests/test_B05.py']
  real repo: diff cb98712..31027a8 paths = 19 | outside_allowed = [] | in_forbidden = [] | vis23g_problems = []
  real repo: diff cb98712..HEAD paths = 19 (HEAD == VIS01_END: True )
  ```
- Прогон — рабочий контур Docker `course-tests:latest` (Python 3.12.16, pytest 9.2.0, git 2.47.3), команда формана
  (`%TEMP%\vis01_pin_pytest.log`, rc=0):
  ```
  docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS01.py tests/test_ENV01.py -q -m "not slow" -p no:cacheprovider -rfEs
  .........................................................                [100%]
  57 passed in 83.99s (0:01:23)
  ```
  **57 passed, 0 failed, 0 skipped** = 32 теста `tests/test_VIS01.py` (было 30; +2 детектора) + 25 `tests/test_ENV01.py` (`ENV01E` —
  `tests/test_VIS01.py` по-прежнему в белом списке). Скипов нет: git и объекты в контуре есть, seaborn-проверка выполнена.
  `tests/test_VIS01.py` отдельно (`-v`, `%TEMP%\vis01_pin_vis01_v.log`): `32 passed in 11.06s`, в том числе:
  ```
  tests/test_VIS01.py::test_inv_5_vis23g_diff_touches_no_figure_pipeline_files PASSED [ 84%]
  tests/test_VIS01.py::test_inv_5_vis23g_detector_path_after_end_ignored_mutant_in_range_caught PASSED [ 87%]
  tests/test_VIS01.py::test_inv_6_vis24_diff_within_allowed_paths PASSED   [ 93%]
  tests/test_VIS01.py::test_inv_6_vis24_detector_path_after_end_ignored_mutant_in_range_caught PASSED [ 96%]
  tests/test_VIS01.py::test_inv_6_vis24_detector_path_outside_list_is_violation PASSED [100%]
  ```
- Прямая сверка границ (на момент прогона): `git diff --name-only cb98712 31027a8` — 19 путей (17 этапа 2 + `docs/PROGRESS.md`,
  `reports/reviewer-VIS-01.md` из закрывающего коммита), каждый в `ALLOWED_RX`; `FORBIDDEN_RX` и `VIS23_FORBIDDEN_RX` — пусто;
  `git log --oneline 31027a8..HEAD` — пусто (коммитов после закрывающего нет, поэтому диффы `..HEAD` и `..31027a8` сегодня
  совпадают; разойдутся с первым коммитом следующей задачи — что детекторы и показывают на синтетике). До правки тот же прогон
  на HEAD `31027a8`: `55 passed` (30 + 25) — расхождение ровно +2 новых теста.
- `git diff --stat` (рабочее дерево против HEAD `31027a8`; `specs/VIS-01.md` — незакоммиченная правка формана, не тестера):
  ```
   reports/tester-VIS-01.md | 183 ++++++++++++++++++++++++++++++++++++++++++++++-
   specs/VIS-01.md          |   9 ++-
   tests/test_VIS01.py      | 118 ++++++++++++++++++++++++------
   3 files changed, 286 insertions(+), 24 deletions(-)
  ```
- Что не изменилось: остальные 30 тестов `tests/test_VIS01.py` — без правок; `test_inv_6_vis24_detector_path_outside_list_is_violation` —
  как был. Спеку `specs/VIS-01.md` (VIS-24: диапазон `cb98712..31027a8`) правит форман. Разделы INV-VIS-23(г) и INV-VIS-24 выше —
  историческая запись кругов 2–3 (дифф «до HEAD»); актуальный диапазон — этот раздел.
- Замечание форману: `tests/README.md` (строка `test_VIS01.py`) ещё не упоминает фиксацию границ и новые детекторы — обновить в
  коммите фиксации (файл вне границ тестера).

## Полный лог прогона (этап 1)

Команда: `$env:PYTHONUTF8='1'; & .venv-tests\Scripts\python.exe -m pytest tests/test_VIS01.py -v -p no:cacheprovider --no-header -rA`
(рабочее дерево: HEAD `1b4523d` + правки `tests/test_VIS01.py` тестера). Первый прогон до усиления тестов: `23 passed in 8.26s`
(в т.ч. seaborn-тест PASSED). Итоговый прогон:

```
============================= test session starts =============================
collecting ... collected 30 items

tests/test_VIS01.py::test_inv_1_vis1_generated_parts_equal_generator_output PASSED [  3%]
tests/test_VIS01.py::test_inv_1_vis1_check_subprocess_rc0 PASSED         [  6%]
tests/test_VIS01.py::test_inv_1_vis1_rerun_is_idempotent_in_copy PASSED  [ 10%]
tests/test_VIS01.py::test_inv_1_vis1_detector_changed_light_bg_fails_check PASSED [ 13%]
tests/test_VIS01.py::test_inv_1_vis1_detector_drift_in_each_file_fails_check[env/css/app.css] PASSED [ 16%]
tests/test_VIS01.py::test_inv_1_vis1_detector_drift_in_each_file_fails_check[env/js/plotly-theme.js] PASSED [ 20%]
tests/test_VIS01.py::test_inv_1_vis1_detector_drift_in_each_file_fails_check[figures/style/dark.mplstyle] PASSED [ 23%]
tests/test_VIS01.py::test_inv_1_vis1_detector_drift_in_each_file_fails_check[figures/style/light.mplstyle] PASSED [ 26%]
tests/test_VIS01.py::test_inv_1_vis1_detector_drift_in_each_file_fails_check[figures/palette.py] PASSED [ 30%]
tests/test_VIS01.py::test_inv_1_vis1_detector_drift_in_each_file_fails_check[site/extra.css] PASSED [ 33%]
tests/test_VIS01.py::test_inv_2_vis2_files_with_literals_are_exactly_the_two_exceptions PASSED [ 36%]
tests/test_VIS01.py::test_inv_2_vis2_detector_reports_file_line_literal PASSED [ 40%]
tests/test_VIS01.py::test_inv_2_vis2_detector_new_file_in_corpus_copy_is_caught PASSED [ 43%]
tests/test_VIS01.py::test_inv_3_vis3_fixture_equals_base_parse PASSED    [ 46%]
tests/test_VIS01.py::test_inv_3_vis3_app_css_palette_unchanged PASSED    [ 50%]
tests/test_VIS01.py::test_inv_3_vis3_tokens_equal_fixture PASSED         [ 53%]
tests/test_VIS01.py::test_inv_3_vis3_transfer_is_byte_exact_vs_base PASSED [ 56%]
tests/test_VIS01.py::test_inv_3_vis3_light_mplstyle_is_seaborn_whitegrid PASSED [ 60%]
tests/test_VIS01.py::test_inv_3_vis3_palette_data_in_notebooks PASSED    [ 63%]
tests/test_VIS01.py::test_inv_4_vis22_adr_is_draft_with_decisions PASSED [ 66%]
tests/test_VIS01.py::test_inv_4_vis22_numbers_with_units_have_source PASSED [ 70%]
tests/test_VIS01.py::test_inv_5_vis23a_manifests_untouched_and_tool_sha PASSED [ 73%]
tests/test_VIS01.py::test_inv_5_vis23a_detector_changed_tool_byte_changes_hash PASSED [ 76%]
tests/test_VIS01.py::test_inv_5_vis23b_build_py_untouched PASSED         [ 80%]
tests/test_VIS01.py::test_inv_5_vis23b_detector_palette_in_tool_files_is_violation PASSED [ 83%]
tests/test_VIS01.py::test_inv_5_vis23c_fix_dark_svg_constants_equal_tokens PASSED [ 86%]
tests/test_VIS01.py::test_inv_5_vis23g_diff_touches_no_figure_pipeline_files PASSED [ 90%]
tests/test_VIS01.py::test_inv_5_vis23d_report_status_is_deferred_to_vis02b PASSED [ 93%]
tests/test_VIS01.py::test_inv_6_vis24_diff_within_allowed_paths PASSED   [ 96%]
tests/test_VIS01.py::test_inv_6_vis24_detector_path_outside_list_is_violation PASSED [100%]

=================================== PASSES ====================================
=========================== short test summary info ===========================
PASSED tests/test_VIS01.py::test_inv_1_vis1_generated_parts_equal_generator_output
PASSED tests/test_VIS01.py::test_inv_1_vis1_check_subprocess_rc0
PASSED tests/test_VIS01.py::test_inv_1_vis1_rerun_is_idempotent_in_copy
PASSED tests/test_VIS01.py::test_inv_1_vis1_detector_changed_light_bg_fails_check
PASSED tests/test_VIS01.py::test_inv_1_vis1_detector_drift_in_each_file_fails_check[env/css/app.css]
PASSED tests/test_VIS01.py::test_inv_1_vis1_detector_drift_in_each_file_fails_check[env/js/plotly-theme.js]
PASSED tests/test_VIS01.py::test_inv_1_vis1_detector_drift_in_each_file_fails_check[figures/style/dark.mplstyle]
PASSED tests/test_VIS01.py::test_inv_1_vis1_detector_drift_in_each_file_fails_check[figures/style/light.mplstyle]
PASSED tests/test_VIS01.py::test_inv_1_vis1_detector_drift_in_each_file_fails_check[figures/palette.py]
PASSED tests/test_VIS01.py::test_inv_1_vis1_detector_drift_in_each_file_fails_check[site/extra.css]
PASSED tests/test_VIS01.py::test_inv_2_vis2_files_with_literals_are_exactly_the_two_exceptions
PASSED tests/test_VIS01.py::test_inv_2_vis2_detector_reports_file_line_literal
PASSED tests/test_VIS01.py::test_inv_2_vis2_detector_new_file_in_corpus_copy_is_caught
PASSED tests/test_VIS01.py::test_inv_3_vis3_fixture_equals_base_parse
PASSED tests/test_VIS01.py::test_inv_3_vis3_app_css_palette_unchanged
PASSED tests/test_VIS01.py::test_inv_3_vis3_tokens_equal_fixture
PASSED tests/test_VIS01.py::test_inv_3_vis3_transfer_is_byte_exact_vs_base
PASSED tests/test_VIS01.py::test_inv_3_vis3_light_mplstyle_is_seaborn_whitegrid
PASSED tests/test_VIS01.py::test_inv_3_vis3_palette_data_in_notebooks
PASSED tests/test_VIS01.py::test_inv_4_vis22_adr_is_draft_with_decisions
PASSED tests/test_VIS01.py::test_inv_4_vis22_numbers_with_units_have_source
PASSED tests/test_VIS01.py::test_inv_5_vis23a_manifests_untouched_and_tool_sha
PASSED tests/test_VIS01.py::test_inv_5_vis23a_detector_changed_tool_byte_changes_hash
PASSED tests/test_VIS01.py::test_inv_5_vis23b_build_py_untouched
PASSED tests/test_VIS01.py::test_inv_5_vis23b_detector_palette_in_tool_files_is_violation
PASSED tests/test_VIS01.py::test_inv_5_vis23c_fix_dark_svg_constants_equal_tokens
PASSED tests/test_VIS01.py::test_inv_5_vis23g_diff_touches_no_figure_pipeline_files
PASSED tests/test_VIS01.py::test_inv_5_vis23d_report_status_is_deferred_to_vis02b
PASSED tests/test_VIS01.py::test_inv_6_vis24_diff_within_allowed_paths
PASSED tests/test_VIS01.py::test_inv_6_vis24_detector_path_outside_list_is_violation
============================= 30 passed in 14.56s =============================
```

Вспомогательные скрипты и логи этапа 1 (вне репозитория): `%TEMP%\vis01_tester\{vis3_palette.py, vis3_palette.out, detectors.py, detectors.out, vis23d.py, stage1_final.log}`.
