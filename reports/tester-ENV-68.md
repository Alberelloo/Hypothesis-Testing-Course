# Тест-отчёт ENV-68

**Задача:** ENV-68 (хвост ENV-67) · **Спека:** `specs/ENV-68.md` (с поправкой формана в Т.2/Т.2.2 (з)) · **Роль:** тестер (`tester-env68`) ·
**Ветка:** `autonomous-merged` · **HEAD реализации:** `80bf8fc` (коммит кодера; на момент прогонов (a)/(b) — единственный коммит
«ENV-68:») · **База границ:** `e225d29` · **Дата:** 2026-12-18.
**Окружение:** только Docker `course-tests:latest` (образ `b42878a2ac65`: Python 3.12.16, pytest 9.2.0, git 2.47.3); нативный pytest
не использовался, `--basetemp` не задавался, ничего не устанавливалось. Утечек `python -m http.server 8010` нет (проверка
`Get-CimInstance Win32_Process` перед каждым прогоном; единственное совпадение по маске — сам процесс DeepSeek Harness, не трогал).
Логи прогонов: `C:\Users\Ivano\AppData\Local\Temp\env68-a-8.log` (a), `env68-a-info.log` (a, `-s -v`), `env68-b.log` (b),
`env68-c-b13h-before-commit.log`, `env68-c-neighborhood-precommit.log`, `env68-c-after-commit.log` (c).

## Сводка
- Инвариантов в спеке: 5 (ENV-180 … ENV-184). ENV-180 — блок из 8 node id карточки, в `tests/test_ENV68.py` **не** вкладывается
  (спека §9) — проверяется отдельным прогоном (b) по логу.
- Покрыто тестами: **4 / 4** инварианта файла (ENV-181, ENV-182, ENV-183, ENV-184; каждый — тест(ы) с ID инварианта в имени) + ENV-180
  блоком. В `tests/test_ENV68.py` — **19 тестов** (13 функций, две параметризованы: ENV-182 × 2, детекторы (б)–(е) × 6).
- Детекторы Т.2.2: **(а)–(з) все красные на мутанте** (8 тестов-детекторов ENV-184 + 2 детектора ENV-181 + 1 ENV-182 + 1 ENV-183).
- Прошло / упало: (a) `tests/test_ENV68.py` — **19 passed / 0 failed / 0 skipped** (на HEAD `80bf8fc` + untracked тест и на чистом
  дереве после коммита); (b) блок ENV-180 — **16 passed / 0 failed** (8 node id, два параметризованы по 5 файлам); (c) на чистом дереве
  после коммита — окрестность `95 passed, 2 deselected`, `test_B13h::test_inv_6` — `1 passed` (до коммита `1 failed` — артефакт
  untracked-файла тестера).
- **Итоговый вердикт тестера: ALL_PASS** — все 5 инвариантов зелёные с приложенными кодом и логами; расхождений реализации со спекой,
  влияющих на вердикт, нет (расхождения — текстовые, раздел «Расхождения»).
- Что изменено тестером: только `tests/test_ENV68.py` (новый) и этот отчёт. Файлы кодера, ноутбуки, `site/`, `env/`, `figures/` не правились;
  тесты не подгонялись — все красное, что было в ходе работы, было дефектами моих же тестов (раздел «История прогонов (a)»).
- `specs/ENV-68.md` закоммичен вместе с тестами и отчётом как есть (в рабочем дереве лежала поправка формана к Т.2/(з), +9/−3).
- **Круг 2** (раздел «Круг 2»): FIX ревьюера — только документация (`tests/README.md:418`, коммит кодера `5d9d26c`, 1 файл +1/−1);
  инварианты ENV-180…ENV-184 не затронуты; контрольный прогон `-k "env18 or ENV01E or inv_3"` на `5d9d26c` — `23 passed, 62 deselected
  in 47.21s`; вердикт **PASS**. Спека строка 174: «детекторы Т.2.2 (а)–(з)» (поправка формана, закоммичена с этим отчётом).

## ENV-180: 8 тестов карточки зелёные в `course-tests` (блок)
- Команда (дословно, Docker, таймаут 1500 с):
  ```
  docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest
    "tests/test_ENV55.py::test_env168_source_practice_figures_intact"
    "tests/test_ENV60.py::test_env60_4_site_build_ok_and_header_without_readme_passport"
    "tests/test_B05.py::test_inv_1_markdown_numbers_found_in_outputs_on_head"
    "tests/test_Q29.py::test_inv_1_q29_keys_complete_precise_and_unconfirmed_match"
    "tests/test_Q32.py::test_inv_2_unconfirmed_removed_and_registry_complete"
    "tests/test_Q32.py::test_inv_4_q29_fast_suite_green"
    "tests/test_B14b.py::test_inv_6_test_b05_numbers_green_without_new_allowed"
    "tests/test_B06a.py::test_inv_6_site_builds_and_b01_b05_suites_green"
    -q -m "not slow" -p no:cacheprovider -rfEs
  ```
  (переносы строк — для читаемости; запуск — одной строкой.)
- Состав (`--collect-only -q` по тем же node id: `16 tests collected in 5.52s`): 8 node id, из них `test_Q29.py::test_inv_1…` и
  `test_Q32.py::test_inv_2…` параметризованы по `[B05, B06b, B07a, B10c, B10d]` → 6 + 2 × 5 = 16.
- Лог (`env68-b.log`, весь): `................                                                         [100%]`
- Последняя строка дословно: **`16 passed in 361.02s (0:06:01)`**
- Статус: **PASS** (0 failed, 0 skipped, 0 error; три обёртки-подпроцесса — `test_inv_4_q29_fast_suite_green`, `test_B14b::test_inv_6`,
  `test_B06a::test_inv_6` — отработали внутри блока).

## По инвариантам

### ENV-181: ожидание числа слайдов в `tests/test_ENV55.py`/`test_ENV60.py` вычислено из манифеста; в `tests/*.py` нет строки `slides \d+` в коде
- Тесты: `tests/test_ENV68.py::test_env181_env55_env60_expect_slides_from_manifest_without_literal` (`:85`),
  `::test_env181_no_slides_literal_in_code_of_any_test_file` (`:95`), `::test_env181_detector_literal_in_code_is_caught_comment_history_is_not`
  (`:104`), `::test_env181_detector_base_revision_with_literal_is_caught` (`:128`).
- Статус: **PASS** (4 теста)
- Оценка качества теста: (1) оба файла проверяются по **всему тексту** (код, комментарии, docstring): regex `slides\s+\d+` (собран
  конкатенацией, чтобы тест не ловил сам себя) и `\b(?:494|510)\b` — 0 совпадений; структурно — в файле есть `manifest.json` и `["slides"]`
  (сверка с манифестом). (2) Сканер `tests/*.py` — по токенам `tokenize`: находка = `slides <число>` в любом токене, кроме `COMMENT`
  (строковый литерал, docstring, f-string — код); комментарий-«история» допускается, как в спеке. (3) Детекторы: литерал в строке кода и в
  docstring ловится с номером строки, комментарий и f-string `slides {slides}` — нет; предусловие — regex находит каждый мутант, т.е.
  отсутствие находки — заслуга разбора кода. (4) **Детектор на исходном дефекте:** в базе `e225d29` сканер находит литерал в обоих файлах
  (ENV55: строки 13 и 239; ENV60: 25 и 227 — в т.ч. строку сверки), в рабочем дереве — ни одной.
- Код теста (`:70-82`, `:85-92`, `:128-136`):
  ```python
  SLIDES_LITERAL_RX = re.compile("slides" + r"\s+" + r"\d+")      # «slides <число>» — литерал, не вычисленное значение
  ENV67_SLIDES_RX = re.compile(r"\b(?:494|510)\b")               # числа слайдов до/после ENV-67 — в ENV55/ENV60 их быть не должно
  SLIDES_TESTS = ("test_ENV55.py", "test_ENV60.py")

  def slides_literal_lines(text):
      hits = []
      for tok in tokenize.generate_tokens(io.StringIO(text).readline):
          if tok.type != tokenize.COMMENT and SLIDES_LITERAL_RX.search(tok.string):
              hits.append((tok.start[0], tok.line.strip()))
      return hits

  def test_env181_env55_env60_expect_slides_from_manifest_without_literal():
      for name in SLIDES_TESTS:
          text = (TESTS / name).read_text(encoding="utf-8")
          assert SLIDES_LITERAL_RX.search(text) is None, (name, SLIDES_LITERAL_RX.search(text).group(0))
          assert ENV67_SLIDES_RX.search(text) is None, (name, ENV67_SLIDES_RX.search(text).group(0))
          assert 'manifest.json' in text and '["slides"]' in text, f"{name}: нет сверки с lessons[*].slides манифеста"

  def test_env181_no_slides_literal_in_code_of_any_test_file():
      files = sorted(TESTS.glob("*.py"))
      assert set(SLIDES_TESTS) <= {p.name for p in files}, [p.name for p in files]
      bad = {p.name: slides_literal_lines(p.read_text(encoding="utf-8")) for p in files}
      bad = {name: hits for name, hits in bad.items() if hits}
      assert bad == {}, f"литерал числа слайдов в коде: {bad}"

  def test_env181_detector_base_revision_with_literal_is_caught():
      for name, line in (("test_ENV55.py", 239), ("test_ENV60.py", 227)):
          hits = slides_literal_lines(_rev_text("e225d29", f"tests/{name}"))
          assert line in {n for n, _ in hits} and len(hits) >= 2, hits
          assert all(SLIDES_LITERAL_RX.search(text) for _, text in hits), hits
          assert slides_literal_lines((TESTS / name).read_text(encoding="utf-8")) == []
  ```
- Лог (`env68-a-info.log`, `-v`):
  ```
  tests/test_ENV68.py::test_env181_env55_env60_expect_slides_from_manifest_without_literal PASSED
  tests/test_ENV68.py::test_env181_no_slides_literal_in_code_of_any_test_file PASSED
  tests/test_ENV68.py::test_env181_detector_literal_in_code_is_caught_comment_history_is_not PASSED
  tests/test_ENV68.py::test_env181_detector_base_revision_with_literal_is_caught PASSED
  ```
  Исходный дефект (нативный `git show e225d29:<файл> | Select-String 'slides \d+|\b(494|510)\b'`): ENV55 → `13: … source-сборка rc 0,
  slides 494.`, `239: assert "env: lessons 24, slides 494" in built_site.proc.stdout`; ENV60 → `25: (`lessons: 24`, `env: lessons 24,
  slides 494`)…`, `227: assert "lessons: 24" in … and "env: lessons 24, slides 494" in …`. В HEAD таких строк нет (grep по `tests/*.py` —
  `No matches found`).

### ENV-182: тесты Т.1 принимают любой манифест, чья сумма `slides` совпадает с печатью, и отвергают расхождение (детектор)
- Тесты: `tests/test_ENV68.py::test_env182_slides_check_follows_manifest_accepts_match_rejects_drift[ENV55_env168]`,
  `…[ENV60_4]` (`:182-213`; хелперы `:140-173`).
- Статус: **PASS** (2 теста)
- Оценка качества теста: код сверки не дублируется — **выполняется сам тест** ENV55/ENV60 (модуль загружается `importlib`, как
  `test_Q32._mod`) с подменённым `built_site`-подобным объектом: `out / "env" / "manifest.json"` → прокси с манифестом **в памяти**
  (без записи в общий артефакт сессии), `out / "docs"…` — реальные (ENV60_4 читает страницы 24 занятий), `proc` — `returncode 0` и
  stdout/stderr реальной сборки. Четыре случая на каждом из двух тестов: (1) реальный манифест в другой сериализации JSON — принят;
  (2) `+1` к одному `slides` → `AssertionError`, и упавшая строка исходника (по `traceback`) — строка сверки со `slides`
  (предусловие: строки `slides {s+1}` в печати нет, значит красное — именно от сверки, а не от `"lessons: 24"`); (3) та же сумма,
  другое разбиение по занятиям (−1 первому, +1 второму) — принят; (4) расхождение с другой стороны — печать с другим числом → та же строка
  красная. Тавтологии нет: ожидание — сумма из подменённого манифеста, сверка — с печатью.
- Код теста (`:151-173`, `:183-213`):
  ```python
  class _OutWithManifest:
      def __init__(self, out, manifest):
          self._out, self._text = out, json.dumps(manifest, indent=1)     # другая сериализация: тест читает значения
      def __truediv__(self, name):
          return _ManifestFile(self._text) if name == "env" else self._out / name

  def _run_slides_check(mod_name, func_name, built_site, manifest, stdout=None):
      proc = types.SimpleNamespace(returncode=0, stdout=built_site.proc.stdout if stdout is None else stdout,
                                   stderr=built_site.proc.stderr)
      site = types.SimpleNamespace(proc=proc, out=_OutWithManifest(built_site.out, manifest))
      try:
          getattr(_tests_module(mod_name), func_name)(site)
      except AssertionError as err:
          return err, traceback.extract_tb(err.__traceback__)[-1].line
      return None, None

  @pytest.mark.parametrize("mod_name, func_name", SLIDES_CHECKS)
  def test_env182_slides_check_follows_manifest_accepts_match_rejects_drift(mod_name, func_name, built_site):
      assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
      real = json.loads((built_site.out / "env" / "manifest.json").read_text(encoding="utf-8"))
      n, s = len(real["lessons"]), sum(l["slides"] for l in real["lessons"])
      assert f"env: lessons {n}, slides {s}" in built_site.proc.stdout          # печать ↔ манифест реальной сборки
      assert f"env: lessons {n}, slides {s + 1}" not in built_site.proc.stdout  # предусловие: мутант отличим
      err, line = _run_slides_check(mod_name, func_name, built_site, real)      # (1) принят
      assert err is None, (line, err)
      drift = copy.deepcopy(real)                                              # (2) +1 к одному slides
      drift["lessons"][0]["slides"] += 1
      err, line = _run_slides_check(mod_name, func_name, built_site, drift)
      assert err is not None and "slides" in line, (err, line)
      same = copy.deepcopy(real)                                               # (3) та же сумма, другое разбиение
      same["lessons"][0]["slides"] -= 1
      same["lessons"][1]["slides"] += 1
      assert sum(l["slides"] for l in same["lessons"]) == s
      err, line = _run_slides_check(mod_name, func_name, built_site, same)
      assert err is None, (line, err)
      fake_stdout = built_site.proc.stdout.replace(f"env: lessons {n}, slides {s}",   # (4) печать с другим числом
                                                  f"env: lessons {n}, slides {s + 1}")
      assert fake_stdout != built_site.proc.stdout
      err, line = _run_slides_check(mod_name, func_name, built_site, real, stdout=fake_stdout)
      assert err is not None and "slides" in line, (err, line)
      print(f"\n[info] ENV-182 {func_name}: занятий {n}, слайдов {s}; строка сверки: {line}")
  ```
  (в файле между случаями — комментарии и `assert len(same["lessons"]) >= 2 and same["lessons"][0]["slides"] >= 1`.)
- Лог (`env68-a-info.log`):
  ```
  [info] ENV-182 test_env168_source_practice_figures_intact: занятий 24, слайдов 510; строка сверки: assert f"env: lessons {len(lessons)}, slides {slides}" in built_site.proc.stdout
  [info] ENV-182 test_env60_4_site_build_ok_and_header_without_readme_passport: занятий 24, слайдов 510; строка сверки: assert f"env: lessons {len(lessons)}, slides {slides}" in built_site.proc.stdout
  ```
  Числа 24/510 — из манифеста реальной сборки (вывод кода, не литерал в тесте).

### ENV-183: дифф `e225d29..ENV68_END` ⊆ разрешённые пути §2; закрывающий коммит — по хешу, не HEAD
- Тесты: `tests/test_ENV68.py::test_env183_diff_within_allowed_paths` (`:267-281`),
  `::test_env183_detector_end_by_hash_mutant_caught_path_after_end_ignored` (`:309-346`).
- Статус: **PASS** (2 теста)
- Оценка качества теста: END — `env68_end()`: env `ENV68_END` (через `git rev-parse --verify --end-of-options <x>^{commit}` → полный
  хеш; объекта нет → **fail**, не skip) или `git log --format=%H --grep=^ENV-68: -1` (коммитов нет → skip с причиной; HEAD не используется —
  урок VIS-01). Списки: `ALLOWED_RX` — дословно §2 (11 путей тестов/спеки/отчётов/циклов + `IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md`),
  `FORBIDDEN_RX` — «Не разрешены» §2 + «Не входит» (ноутбуки и README занятий `1. Дизайн и анализ экспериментов/`, `site/`, `env/`,
  `figures/`); проверяются оба (вне списка И явно запрещённые). Детектор на синтетическом репозитории (`_synthetic_repo`, как в
  `test_VIS01.py`; без git — skip, коммит не создан — fail): END = последний «ENV-68:» по хешу; дифф base..END чист; дифф base..HEAD
  содержит `conftest.py` и `.ipynb` (дефект «до HEAD» воспроизведён → с HEAD тест краснел бы по чужой причине); `ENV68_END` коротким
  хешем → полный; несуществующий `ENV68_END` → fail с именем переменной; мутант `.ipynb` + `site/` внутри диапазона ловится обоими
  списками; путь после END (`conftest.py`) в диапазон не попадает; 5 явно запрещённых путей — каждым списком.
- Код теста (`:217-232`, `:243-264`, `:267-281`):
  ```python
  BOUNDARY = "e225d29"      # база границ ENV-68 (спека §1)
  TOPIC_RX = r"^ENV-68:"    # тема коммитов задачи; закрывающий — последний из них
  ALLOWED_RX = [r"^tests/test_ENV55\.py$", r"^tests/test_ENV60\.py$", r"^tests/test_B05\.py$", r"^tests/test_Q29\.py$",
      r"^tests/test_Q32\.py$", r"^tests/test_ENV68\.py$", r"^tests/test_ENV01\.py$", r"^tests/README\.md$",
      r"^specs/ENV-68\.md$", r"^reports/(coder|tester|reviewer)-ENV-68\.md$", r"^reports/cycles/ENV-68-.*\.json$",
      r"^IMPROVEMENT-BACKLOG\.md$", r"^docs/PROGRESS\.md$"]
  FORBIDDEN_RX = [r"^1\. Дизайн и анализ экспериментов/", r"\.ipynb$", r"^site/", r"^env/", r"^figures/",
      r"^tests/test_B14b\.py$", r"^tests/test_B06a\.py$", r"^tests/test_B13h\.py$", r"^tests/conftest\.py$",
      r"^tests/exec_helpers\.py$", r"^tests/test_V1\.py$", r"^tests/test_Q08\.py$"]

  def env68_end(cwd=ROOT, environ=None):
      environ = os.environ if environ is None else environ
      override = environ.get("ENV68_END")
      if override:
          out = _git("rev-parse", "--verify", "--end-of-options", f"{override}^{{commit}}", cwd=cwd)
          return out.decode("ascii").strip() if out else None
      out = _git("log", "--format=%H", f"--grep={TOPIC_RX}", "-1", cwd=cwd)
      return out.decode("ascii").strip() if out else None

  def test_env183_diff_within_allowed_paths():
      end = env68_end()
      override = bool(os.environ.get("ENV68_END"))
      if end is None:
          if override:
              pytest.fail(f"ENV68_END={os.environ['ENV68_END']!r}: нет такого коммита")
          pytest.skip("нет коммитов «ENV-68:» и не задан ENV68_END — дифф задачи пуст")
      changed = _changed_paths(BOUNDARY, end, required=override)
      outside, forbidden = outside_allowed(changed), in_forbidden(changed)
      assert outside == [], f"вне разрешённых путей (specs/ENV-68.md §2): {outside}"
      assert forbidden == [], f"пути из «Не входит»: {forbidden}"
  ```
- Лог (`env68-a-info.log`, прогон (a) на HEAD `80bf8fc` + untracked `tests/test_ENV68.py`):
  ```
  [info] ENV-183: e225d29..80bf8fc97ad04d826388aa41c4b029dfb6bb069e: путей 9: ['reports/coder-ENV-68.md', 'specs/ENV-68.md', 'tests/README.md', 'tests/test_B05.py', 'tests/test_ENV01.py', 'tests/test_ENV55.py', 'tests/test_ENV60.py', 'tests/test_Q29.py', 'tests/test_Q32.py']; вне списка []; запрещено []
  tests/test_ENV68.py::test_env183_detector_end_by_hash_mutant_caught_path_after_end_ignored PASSED
  ```
  После коммита тестера END = закрывающий коммит (дифф дополняется `tests/test_ENV68.py`, `reports/tester-ENV-68.md`) — прогон на чистом
  дереве в разделе «Окрестность».

### ENV-184: `Q29_SOURCES ∪ Q29_PARAMS ∪ Q29_IDENTIFIERS == T − E` ровно; `q29_check == []`; `q29_identifiers_errors == []`; `ALLOWED == {}`; AST-заморозка; детекторы (а)–(з)
- Тесты: `::test_env184_q29_map_b05_complete_precise_validators_ok_allowed_empty` (`:355`),
  `::test_env184_comparators_and_extractors_ast_equal_base` (`:376`),
  `::test_env184_det_a_removed_or_invalid_entry_is_rejected_by_check` (`:394`),
  `::test_env184_det_b_to_e_validator_rejects_and_collects_all_errors[b_anchor_without_token | c_bare_integer_157 |
  c_controlled_outside_url | g_kind_doi_for_zbmath | d_two_anchors_one_occurrence | e_key_in_params_and_identifiers]` (`:443`),
  `::test_env184_det_g_other_numbers_still_rejected_30_to_31` (`:460`),
  `::test_env184_det_z_params_empty_rejects_exactly_clean_params` (`:481`).
- Статус: **PASS** (10 тестов)
- Оценка качества теста: модуль `tests/test_Q29.py` загружается `importlib` (собственный экземпляр, как `test_Q32._mod`), B05 — через
  `test_Q29._mod("B05")`: те же `_real`/`_T_E`/`_check`/`COMPARATORS`/`_top_dump`/`_rev_text`/`Q29_BASE`, что в INV-1/INV-4 test_Q29;
  поэтому `monkeypatch.setattr(m, "Q29_IDENTIFIERS", …)` действует только на этот экземпляр и не задевает другие тесты сессии. Карта:
  `have == need` с диагностикой в обе стороны (нет/лишние), все ключи идентификаторов ⊂ T − E и не пересекаются с двумя другими реестрами,
  `_check == []` (это и `q29_check == []`, и `q29_params_errors == []`), `q29_identifiers_errors == []`, `ALLOWED == {}`. AST: имена
  `COMPARATORS["B05"]` ровно `["_matches", "_controlled_tokens", "ALLOWED", "PERMITTED_EXC"]`, три множества имён равны, свёртки
  `ast.dump` рабочего файла равны `Q29_BASE`. Детекторы — на `copy.deepcopy` реестра/ноутбука (предусловие: копия ≠ оригинала; исходный
  реестр после мутанта всё ещё `[]`): (а) удаление `10.1007` → `q29_check == [KEY_1007]` **ровно**, плюс — запись с `kind='acm'` (не по
  хосту) сверкой **не** пропускается (`q29_check == [('l10-sources','10.1201')]` — «пропущен только когда запись проходит валидатор»);
  (б) якорь без токена → «по границам числа»; (в) `('l10-sources','157')` с URL ячейки → «не контролируемый», `('md-031','30')` с чужим
  якорем → «не URL-ссылка ячейки»; (г) `kind='doi'` для zbMATH → «kind 'doi' не соответствует якорю»; (д) 2 якоря на 1 вхождение →
  «повтор якоря» **и** «якорей 2 != вхождений 1» (все ошибки списком — Т.2.1 (е)); (е) тот же ключ в `Q29_PARAMS` и `Q29_IDENTIFIERS` →
  «пересечение реестров»; (ж) копия ноутбука, `md-031` «30%» → «31%» → `q29_check == [('md-031','31')]` **ровно**, идентификаторы l10
  по-прежнему приняты; (з) `params={}` → `set(rejected) == clean(Q29_PARAMS)`, ∩ `Q29_IDENTIFIERS` = ∅. Ожидания — подстроки формулировок
  валидатора (не число ошибок, кроме (д) — 2 по смыслу Т.2.1 (е)).
- Код теста (`:355-373`, `:376-386`, `:394-409`, `:460-478`, `:481-493`):
  ```python
  def test_env184_q29_map_b05_complete_precise_validators_ok_allowed_empty():
      q29, m = _tests_module("test_Q29"), _b05()
      data = q29._real("B05")
      T, E = q29._T_E("B05", data)
      need = T - E
      clean = {k for k in m.Q29_PARAMS if k not in m.Q29_SOURCES}
      have = set(m.Q29_SOURCES) | clean | set(m.Q29_IDENTIFIERS)
      assert have == need, (f"нет ключей {sorted(need - have, key=str)}; лишние {sorted(have - need, key=str)}")
      assert set(m.Q29_IDENTIFIERS) <= need, sorted(set(m.Q29_IDENTIFIERS) - need, key=str)
      assert set(m.Q29_IDENTIFIERS).isdisjoint(set(m.Q29_SOURCES) | set(m.Q29_PARAMS)), "у ключа один статус"
      assert q29._check("B05", data, m.Q29_SOURCES) == []
      assert m.q29_identifiers_errors(data, m.Q29_IDENTIFIERS) == []
      assert m.ALLOWED == {}
      assert sorted({cid for cid, _ in m.Q29_IDENTIFIERS}) == ["l10-sources"]

  def test_env184_comparators_and_extractors_ast_equal_base():
      q29 = _tests_module("test_Q29")
      names = q29.COMPARATORS["B05"]
      assert names == ["_matches", "_controlled_tokens", "ALLOWED", "PERMITTED_EXC"]
      base = q29._top_dump(q29._rev_text(q29.Q29_BASE, "B05"), names)
      work = q29._top_dump((TESTS / "test_B05.py").read_text(encoding="utf-8"), names)
      assert set(base) == set(names) == set(work), (sorted(set(names) - set(base)), sorted(set(names) - set(work)))
      changed = [n for n in names if base[n] != work[n]]
      assert changed == [], f"изменены компараторы/экстракторы: {changed}"

  def test_env184_det_a_removed_or_invalid_entry_is_rejected_by_check(monkeypatch):
      m = _b05(); nb = m._nb()
      original = copy.deepcopy(m.Q29_IDENTIFIERS)
      assert KEY_1007 in original and m.q29_check(nb, m.Q29_SOURCES) == []
      registry = copy.deepcopy(original); del registry[KEY_1007]
      monkeypatch.setattr(m, "Q29_IDENTIFIERS", registry)
      assert m.q29_check(nb, m.Q29_SOURCES) == [KEY_1007]
      registry = copy.deepcopy(original)                                       # от исходного реестра, не от первого мутанта
      registry[KEY_1201]["kind"] = "acm"
      monkeypatch.setattr(m, "Q29_IDENTIFIERS", registry)
      assert m.q29_identifiers_errors(nb, registry), "мутант kind должен быть невалиден"
      assert m.q29_check(nb, m.Q29_SOURCES) == [KEY_1201]

  IDENT_CASES = [
      pytest.param(_mut_b_anchor_without_token, KEY_1201, ("по границам числа",), id="b_anchor_without_token"),
      pytest.param(_mut_c_bare_integer, ("l10-sources", "157"), ("не контролируемый",), id="c_bare_integer_157"),
      pytest.param(_mut_c_outside_url, ("md-031", "30"), ("не URL-ссылка ячейки",), id="c_controlled_outside_url"),
      pytest.param(_mut_e_kind_mismatch, ("l10-sources", "0543.62059"), ("kind 'doi' не соответствует якорю",), id="g_kind_doi_for_zbmath"),
      pytest.param(_mut_d_two_anchors, KEY_1201, ("повтор якоря", "якорей 2 != вхождений 1"), id="d_two_anchors_one_occurrence"),
      pytest.param(_mut_c_outside_url, ("md-031", "30"), ("пересечение реестров",), id="e_key_in_params_and_identifiers"),
  ]

  @pytest.mark.parametrize("mutate, key, expected", IDENT_CASES)
  def test_env184_det_b_to_e_validator_rejects_and_collects_all_errors(mutate, key, expected):
      m = _b05(); nb = m._nb()
      assert m.q29_identifiers_errors(nb, m.Q29_IDENTIFIERS) == []
      registry = copy.deepcopy(m.Q29_IDENTIFIERS)
      mutate(registry)
      assert registry != m.Q29_IDENTIFIERS, "мутант не изменил копию реестра"
      errors = m.q29_identifiers_errors(nb, registry)
      assert len(errors) >= len(expected), errors
      for text in expected:
          assert any(text in e and repr(key) in e for e in errors), (text, errors)
      assert all(repr(key) in e for e in errors), errors        # ошибки только о мутированном ключе
      assert m.q29_identifiers_errors(nb, m.Q29_IDENTIFIERS) == []           # исходный реестр не изменён

  def test_env184_det_g_other_numbers_still_rejected_30_to_31():
      m = _b05(); nb = m._nb()
      assert m.q29_check(nb, m.Q29_SOURCES) == []
      assert ("md-031", "30") in m.q29_keys(nb) and ("md-031", "31") not in m.q29_keys(nb)
      mutant = copy.deepcopy(nb)
      cell = [c for c in mutant["cells"] if m._cid(c) == "md-031"]
      assert len(cell) == 1
      src = cell[0]["source"]
      text = "".join(src) if isinstance(src, list) else src
      assert text.count("30%") == 1 and "31%" not in text, text.count("30%")
      cell[0]["source"] = [s.replace("30%", "31%") for s in src] if isinstance(src, list) else text.replace("30%", "31%")
      assert ("md-031", "31") in m.q29_keys(mutant) and ("md-031", "30") not in m.q29_keys(mutant)
      assert m.q29_check(mutant, m.Q29_SOURCES) == [("md-031", "31")]
      assert not [k for k in m._controlled_tokens(dict(m._md_cells(mutant))["l10-sources"]) if k[0] not in
                  ("10.1201", "0543.62059", "10.1007")]
      assert m.q29_check(nb, m.Q29_SOURCES) == []                             # deepcopy: оригинал не затронут

  def test_env184_det_z_params_empty_rejects_exactly_clean_params():
      m = _b05(); nb = m._nb()
      clean = {k for k in m.Q29_PARAMS if k not in m.Q29_SOURCES}
      assert clean and clean.isdisjoint(m.Q29_IDENTIFIERS)
      rejected = set(m.q29_check(nb, m.Q29_SOURCES, params={}))
      assert rejected == clean, (f"без реестра приняты чистые ключи {sorted(clean - rejected, key=str)}; "
                                 f"лишние {sorted(rejected - clean, key=str)}")
      assert not (rejected & set(m.Q29_IDENTIFIERS)), sorted(rejected & set(m.Q29_IDENTIFIERS), key=str)
  ```
  (В файле части строк разнесены по PEP 8 и добавлены `[info]`-принты; мутаторы `_mut_*` — `:412-429`.)
- Лог (`env68-a-info.log`):
  ```
  [info] ENV-184 B05: Q29_SOURCES 88, чистых Q29_PARAMS 5, Q29_IDENTIFIERS 3, T−E = 96; ALLOWED = {}
  [info] ENV-184 (з): params={} отвергнуто 5 = чистых Q29_PARAMS 5; идентификаторов среди отвергнутых: 0
  tests/test_ENV68.py::test_env184_det_a_removed_or_invalid_entry_is_rejected_by_check PASSED
  tests/test_ENV68.py::test_env184_det_b_to_e_validator_rejects_and_collects_all_errors[b_anchor_without_token] PASSED
  tests/test_ENV68.py::test_env184_det_b_to_e_validator_rejects_and_collects_all_errors[c_bare_integer_157] PASSED
  tests/test_ENV68.py::test_env184_det_b_to_e_validator_rejects_and_collects_all_errors[c_controlled_outside_url] PASSED
  tests/test_ENV68.py::test_env184_det_b_to_e_validator_rejects_and_collects_all_errors[g_kind_doi_for_zbmath] PASSED
  tests/test_ENV68.py::test_env184_det_b_to_e_validator_rejects_and_collects_all_errors[d_two_anchors_one_occurrence] PASSED
  tests/test_ENV68.py::test_env184_det_b_to_e_validator_rejects_and_collects_all_errors[e_key_in_params_and_identifiers] PASSED
  tests/test_ENV68.py::test_env184_det_g_other_numbers_still_rejected_30_to_31 PASSED
  ```
  88 + 5 + 3 = 96 — вывод кода (разведка, `env68-probe2.log`: `clean(Q29_PARAMS)` = `[('065a0ed6','1'), ('065a0ed6','5'), ('md-031','20'),
  ('md-031','30'), ('md-031','50')]`; `_controlled_tokens('l10-sources')` = `['10.1201', '0543.62059', '10.1007', '10.1007']`).
  Критерий 3 приёмки «3 записи проходят валидатор» — `Q29_IDENTIFIERS 3` в `[info]`; число 3 в тесте не зафиксировано (реестр расширяем).

### Прогон (a): `tests/test_ENV68.py` целиком
- Команда (дословно): `docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_ENV68.py -q -m "not slow" -p no:cacheprovider -rfEs`
- Последняя строка дословно (`env68-a-8.log`, HEAD `80bf8fc` + untracked тест): **`19 passed in 39.91s`** (0 failed, 0 skipped).
- История прогонов (a) — честно: все красные до финального — дефекты **моих** тестов, реализацию не трогал:
  run 1 — `SyntaxError` (опечатка в скобках, `1 error`); run 2 — 4 failed: «мутанты» ENV-181 не были мутантами (конкатенация внутри
  строкового литерала), в (а) второй мутант скопирован уже после первого `monkeypatch`, ожидание ENV-183 без `conftest.py` (он по спеке
  «не разрешён» — детектор прав); run 3 — `end=None` ушёл в `git diff` (TypeError) — добавлена защита и `fail` вместо `skip` при override;
  run 4 — 1 failed (лишняя кавычка в тексте мутанта ENV-181); run 5 — `18 passed`; run 6 — `18 passed, 1 skipped` (в новом тесте на базу
  путь без `tests/`); run 7 — `19 passed in 36.38s`; run 8 (после переименования в `test_env18N_…`) — `19 passed in 39.91s`. Логи
  `env68-a-1.log` … `env68-a-8.log`.

## Окрестность (c)
- `tests/test_B13h.py::test_inv_6_changed_paths_within_allowed_set` **до коммита** (`env68-c-b13h-before-commit.log`, HEAD `80bf8fc`,
  untracked `tests/test_ENV68.py`): последняя строка дословно **`1 failed in 22.39s`** — `AssertionError: ['tests/test_ENV68.py']`:
  тест добавляет к диффу B13h untracked-файлы (`git status --porcelain`, `?? `), т.е. красный по моему ещё не закоммиченному файлу —
  **артефакт**, как предсказано спекой; после коммита — зелёный (ниже).
- Окрестность до коммита, для информации (`env68-c-neighborhood-precommit.log`): `tests/test_Q29.py tests/test_Q32.py
  tests/test_ENV01.py -m "not slow" --deselect tests/test_Q32.py::test_inv_4_q29_fast_suite_green` — последняя строка дословно
  **`95 passed, 2 deselected in 162.18s (0:02:42)`** (2 deselected = явный `--deselect` + 1 `slow`); официальный прогон — после
  коммита (раздел «После коммита»).
- **После коммита (чистое дерево)** — раздел «После коммита» ниже.

## После коммита (чистое дерево)
Коммит тестера `a79246470f09e96d2213b912b1da6ba4c1a15407` («ENV-68: тесты инвариантов ENV-181…ENV-184 и отчёт тестера»; файлы
`tests/test_ENV68.py`, `reports/tester-ENV-68.md`, `specs/ENV-68.md`), `git status --porcelain` пуст. Утечек `http.server 8010` нет.
Лог — `env68-c-after-commit.log` (три прогона подряд).
- **(c) окрестность** — `tests/test_Q29.py tests/test_Q32.py tests/test_ENV01.py -m "not slow" -q -p no:cacheprovider -rfEs --deselect
  "tests/test_Q32.py::test_inv_4_q29_fast_suite_green"`: последняя строка дословно **`95 passed, 2 deselected in 159.10s (0:02:39)`**
  (0 failed, 0 skipped; 2 deselected — явный `--deselect` и 1 `slow`). В их числе критерий 6 приёмки `test_ENV01E_diff_within_whitelist`
  и `test_Q32.py::test_inv_4_collect_only_node_ids_superset_base_rev`.
- **(c) `tests/test_B13h.py::test_inv_6_changed_paths_within_allowed_set`** — последняя строка дословно **`1 passed in 47.47s`**
  (до коммита было `1 failed` — артефакт untracked, снят).
- **(a) на чистом дереве** (`tests/test_ENV68.py -q -m "not slow" -p no:cacheprovider -rfEs`): **`19 passed in 44.58s`**;
  ENV-183 с END = закрывающий коммит (`-s -k test_env183_diff`):
  `[info] ENV-183: e225d29..a79246470f09e96d2213b912b1da6ba4c1a15407: путей 11: ['reports/coder-ENV-68.md', 'reports/tester-ENV-68.md',
  'specs/ENV-68.md', 'tests/README.md', 'tests/test_B05.py', 'tests/test_ENV01.py', 'tests/test_ENV55.py', 'tests/test_ENV60.py',
  'tests/test_ENV68.py', 'tests/test_Q29.py', 'tests/test_Q32.py']; вне списка []; запрещено []`.
- Эта правка отчёта — отдельный коммит `ENV-68: отчёт тестера — прогон окрестности на чистом дереве после коммита` (только
  `reports/tester-ENV-68.md`, путь разрешён §2); после него ENV68_END по умолчанию — уже этот коммит, дифф тот же + этот файл.

## Расхождения с кодером и спекой
1. (кодер, расхождение 1 — подтверждено) до правки `params={}` отвергал 8 ключей = 5 чистых `Q29_PARAMS` + 3 идентификатора; после —
   ровно `clean(Q29_PARAMS)` (5), идентификаторов 0 (детектор (з), `[info]`).
2. (кодер, 2–3) позиции строк `ALLOWED_RX` ENV-68 в `test_ENV01.py` (`:949-954`); в валидаторе две сверхструктурные проверки (anchors —
   непустой кортеж; повтор якоря запрещён) — мои детекторы (д) проверяют «повтор якоря» как ожидаемую ошибку, т.е. поведение зафиксировано.
3. (кодер, 4) в `test_B05::test_inv_1` нет явного `q29_identifiers_errors == []` — в ENV-184 он есть явно (`:369`), плюс `test_Q29.py::test_inv_1`
   вызывает валидатор (зелёный в (b)).
4. (спека, §5) в колонке команды — локаторы `test_env182_…`/`test_env183_…`; тесты названы по этому шаблону (`test_env181_…` …
   `test_env184_…`), чтобы `-k test_env182` находил тест. В остальном — соглашение файла `tests/test_ENV68.py` с ID инварианта в имени.
5. (спека, Т.3 строка `test_Q32.py::test_inv_2[B05]`, `:133`) «`params={}` по-прежнему отвергает 8» — устаревшая формулировка: поправка
   формана в Т.2 (`:110-113`) даёт 5 чистых ключей; на код не влияет (`test_Q32.py::test_inv_2` зелёный в (b)), текст таблицы не правлю
   (спека — файл формана/архитектора).
6. (спека, критерий 4) упоминает `NUM_TOKEN` в перечне AST-заморозки; `COMPARATORS["B05"]` (`test_Q29.py:441`) — 4 имени без `NUM_TOKEN`;
   мой тест замораживает ровно `COMPARATORS["B05"]` (как `test_Q29.py:445-487`), `NUM_TOKEN` — в ведении `test_Q32.py` (FROZEN, зелёный в (c)).
7. (спека, §2 «Разрешённые пути») `IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md` — «только форман»: включены в `ALLOWED_RX` (иначе после
   закрытия задачи тестером формана ENV-183 краснел бы); в диффе на момент прогона их нет.
8. `tests/test_Q32.py::test_inv_4_collect_only_node_ids_superset_base_rev` сам создаёт и удаляет временный `git worktree` (поведение теста,
   не моя операция; запрещённые мне `git worktree/prune/…` вручную не выполнялись).

## Итог
- ENV-180 — **PASS** (`16 passed in 361.02s (0:06:01)`); ENV-181 — **PASS** (4); ENV-182 — **PASS** (2); ENV-183 — **PASS** (2);
  ENV-184 — **PASS** (10). **ALL_PASS.**
- Изменено тестером: `tests/test_ENV68.py` (новый, 19 тестов), этот отчёт. Коммиты: `a792464` — `ENV-68: тесты инвариантов ENV-181…ENV-184
  и отчёт тестера` (вместе с `specs/ENV-68.md` — поправка формана, лежавшая в дереве); следующий — дополнение отчёта результатами (c) на
  чистом дереве (`87432c6`). Не пушено.

## Круг 2 (правка только `tests/README.md`)
Ревьюер: FIX только по документации — `tests/README.md:418` (литерал «8 чистых ключей `Q29_PARAMS`»; верно — до правки 5 чистых +
3 ещё не классифицированных идентификатора, после — ровно 5, расхождение 1 кодера и детектор (з)). Кодер: `5d9d26c`.
- **Состав правки** (`git show --stat 5d9d26c`, дословно):
  ```
  5d9d26c73978ed72d6611a4a0a023f6a06829089
  ENV-68: круг 2 — tests/README: убран литерал «8 чистых ключей», уточнён список правленных каскадных тестов
   tests/README.md | 2 +-
   1 file changed, 1 insertion(+), 1 deletion(-)
  ```
  Один файл, одна строка (`:418`, «История правок: ENV-68 …»), слово в слово: «8 чистых ключей `Q29_PARAMS`» → «все чистые ключи
  `Q29_PARAMS`, ни одного ключа `Q29_IDENTIFIERS` (инвариант `set(rejected) == clean(Q29_PARAMS)`, ENV-184; числа — в `[info] ENV-184 (з)`
  теста `tests/test_ENV68.py`, здесь литералом не приводятся)»; «Каскадные `test_Q29.py` (INV-1 третьего члена), `test_Q32.py::test_inv_4`,
  `test_B13h.py` без ожиданий» → «По каскаду правлены `test_Q29.py::test_inv_1` и `test_Q32.py::test_inv_2` (третий член объединения +
  вызов валидатора); не правились и ожиданий … остальные INV-2…INV-4 `test_Q29.py`, `test_Q32.py::test_inv_4` и обёртки `test_B13h.py`»;
  «ENV-181…183» → «ENV-181…ENV-184». Соответствует фактам разделов ENV-184 и «Расхождения» 1 этого отчёта.
- **Инварианты ENV-180…ENV-184 не затронуты:** изменён только текст `tests/README.md` — ни тест, ни реализация, ни ноутбук, `site/`,
  `env/`, `figures/` не менялись. ENV-181/182/184 читают `tests/test_ENV55.py`, `test_ENV60.py`, `test_B05.py`, `test_Q29.py`, ноутбуки
  и манифест — не README; ENV-180 — те же файлы (входы прогона (b) не менялись → **повторный блок ENV-180 не требуется**); ENV-183 —
  путь `tests/README.md` разрешён §2 и был в диффе с коммита кодера. README читает `test_Q32.py::test_inv_3_tests_readme_section_describes_registry`
  (раздел «Названные ячейки-источники (Q29)») — включён в прогон ниже.
- **Прогон (Docker, HEAD `5d9d26c`; в дереве — только незакоммиченная поправка формана `specs/ENV-68.md:174` «(а)–(ж)» → «(а)–(з)»;
  утечек `http.server 8010` нет)** — команда дословно:
  `docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest
  tests/test_ENV68.py tests/test_ENV01.py tests/test_Q32.py -q -m "not slow" -p no:cacheprovider -rfEs -k "env18 or ENV01E or inv_3"`
  ```
  .......................                                                  [100%]
  23 passed, 62 deselected in 47.21s
  ```
  Состав 23 (`-v -s`, лог `env68-round2-info.log`): `test_ENV68.py` — все 19 (`test_env181_…` … `test_env184_…`, в т.ч. 10 детекторов);
  `test_ENV01.py` — `test_ENV01E_diff_within_whitelist`, `test_ENV01E_build_site_functions_unchanged`; `test_Q32.py` —
  `test_inv_3_progress_and_review_closed`, `test_inv_3_tests_readme_section_describes_registry` (читает исправленный README).
  ENV-183 с END по умолчанию = последний коммит «ENV-68:» = `5d9d26c`:
  `[info] ENV-183: e225d29..5d9d26c73978ed72d6611a4a0a023f6a06829089: путей 12: ['reports/coder-ENV-68.md', 'reports/reviewer-ENV-68.md',
  'reports/tester-ENV-68.md', 'specs/ENV-68.md', 'tests/README.md', 'tests/test_B05.py', 'tests/test_ENV01.py', 'tests/test_ENV55.py',
  'tests/test_ENV60.py', 'tests/test_ENV68.py', 'tests/test_Q29.py', 'tests/test_Q32.py']; вне списка []; запрещено []`.
- Вердикт круга 2: **PASS** — правка документационная, ENV-181…ENV-184 зелёные на `5d9d26c`, ENV-180 не затронут (последний прогон
  блока — `16 passed in 361.02s (0:06:01)`, раздел ENV-180). Логи: `env68-round2.log`, `env68-round2-info.log`.
- Коммит круга 2: `reports/tester-ENV-68.md` + `specs/ENV-68.md` (поправка формана), сообщение `ENV-68: отчёт тестера — круг 2 (правка
  только tests/README); спека — детекторы (а)–(з) в ENV-184`. Не пушено.
