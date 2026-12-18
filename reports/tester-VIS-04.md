# Тест-отчёт VIS-04

**Задача:** VIS-04 (скилл `visual-design` и подключение к ролям пайплайна; VIS-12, VIS-13, VIS-14,
VIS-60…VIS-63) · **Спека:** `specs/VIS-04.md` · **Роль:** тестер (`tester-vis04`) ·
**Ветка:** `autonomous-merged` · **HEAD кодера:** `e33907c` · **База границ:** `15f7c63`
(закрывающий коммит VIS-03) · **Старт диффа:** `6d6e8fa` (коммит спеки VIS-04) · **Дата:** 2026-12-18.
**Окружение:** Docker `course-tests:latest` — все pytest-прогоны; нативно `.venv-tests\Scripts\python.exe`
(Python 3.13.3) — только вспомогательные проверки без pytest (`site/build_site.py`,
`design/build_tokens.py --check`, прямой вызов проверяющих функций, разбор `SKILL.md`/`narrative.md`/git).
Ничего не устанавливалось, `--basetemp` не задавался, корпус и фигуры не перевыгонялись.

## Сводка

- **Инварианты VIS-12, VIS-13, VIS-14, VIS-60, VIS-61, VIS-62, VIS-63 — все PASS. Итог: ALL_PASS.**
- `tests/test_VIS04.py`: **20 функций-тестов** = **20 тест-кейсов** (без параметризации); у кодера было 19,
  тестер добавил 1 (`test_inv_vis14_claude_diff_only_sections_4_and_9`). В Docker: **20 passed in 4.23s**.
- Тестер усилил **два** места в `tests/test_VIS04.py` (+58 / −3 строки вместе с `tests/README.md`,
  без ослабления инвариантов):
  1. **VIS-14:** новый тест `test_inv_vis14_claude_diff_only_sections_4_and_9` — замороженный дифф
     `BASE..<закрывающий>` `CLAUDE.md` меняет только §4 и §9; §8 («Тесты», тест Q05) байт-в-байт равен
     базе; детектор: правка §8 ловится, правка §4/§9 разрешена. Закрывает критерий 5 «иных правок
     `CLAUDE.md` нет», который не проверял ни один тест (Q05 читает замороженную ревизию `REV`, а не
     коммит VIS-04).
  2. **VIS-61:** `catalog_problems` теперь требует «—» в колонке «Архетип» у мотивов 8 и 10 и «— …»
     у мотива 12 (пометка «сквозной» сохранена); детектор-мутант «строка 8: `—` → `нет`».
- Независимо подтверждено:
  - `SKILL.md` — **122 строки** (ориентир 120–180), 12 388 Б, sha256
    `9b36f518471462aca08e848d3fc76052ebe6ce8a7258c1902afe7deda665e77a`; 6 дословных H2-разделов;
    hex-литералов **0**; frontmatter `name: visual-design`, `description` с «VIS» и «фигур»;
  - каталог §3: **12** строк, мотивы **дословно** равны 12 жирным названиям из `narrative.md:92-107`;
    архетипов ровно **8** (имена = `course_viz`), у мотивов 8/10 «—», у 12 «— (сквозной)»;
  - `course_viz.__all__` — 19 имён; все **16** требуемых API/архетипов в нём и названы в скилле;
    `NON_API_IDENTIFIERS` (11 имён) — только реальные не-API роли/значения/параметры/помощник теста,
    `fake_arch` в нём нет; любой иной backticked-идентификатор вида `имя`/`имя(...)` ловится;
  - границы: унаследованные `15f7c63..6d6e8fa` — **4** пути = `INHERITED_ALLOWED`; дифф задачи
    `6d6e8fa..e33907c` — **12** путей, все ⊆ `ALLOWED_RX`, `FORBIDDEN` — 0; полный
    `15f7c63..e33907c` — **15** путей = inherited ∪ task; закрывающий коммит (первый после `START`,
    добавивший `tests/test_VIS04.py`) — **`e33907c`**; правки тестера после него в замороженный дифф
    не входят;
  - `CLAUDE.md`: дифф `6d6e8fa..e33907c` — ровно 2 хунка (§4 строка `.dsh/skills/` и §9:
    строка таблицы + абзац); §8 не задет; `tests/test_Q05.py::test_a_inv_6_claude_section_8` зелёный
    в прогоне (a);
  - `tests/test_ENV01.py::ALLOWED_RX`: блок VIS-04 — все **10** строк из спеки; `^specs/VIS-04\.md$`
    уже была добавлена коммитом спеки `6d6e8fa` (2 строки: комментарий + `specs`), кодер добавил
    остальные **9** строк и заменил комментарий; `test_ENV01E_diff_within_whitelist` зелёный;
  - замороженные пути не тронуты: `git diff --name-only 15f7c63 e33907c -- figures course_viz design env
    site docs/decisions reports/viz-figures.json README.md SKILLS.md docs/PIPELINE.md docs/HANDOFF.md`
    пуст (0 путей); `reports/viz-figures.json` байт-равен HEAD (blob `a74ee90e…`, sha256
    `24896cb4…4ae3b4a`, 20 126 Б);
  - нативно: `design/tokens.json: OK` (rc 0), `site/build_site.py` — 24 занятия, 510 слайдов, rc 0;
  - утечек `python -m http.server 8010` перед прогонами не обнаружено; процессы на 8765 не трогались.
- Прогон (a), Docker, дерево кодера: **98 passed, 2 deselected in 760.80s (0:12:40)** (`rc=0`).
- Целевой `tests/test_VIS04.py` после правок тестера, Docker: **20 passed in 4.23s**.
- Прогон (b) после коммита тестера на чистом дереве, Docker: **45 passed in 84.14s (0:01:24)**
  (20 тест-кейсов `test_VIS04.py` + 25 `test_ENV01.py`; дословная строка — в разделе «Прогоны»).

## По инвариантам

### VIS-12: `SKILL.md` существует; frontmatter; `course_viz` в теле; детекторы
- Тесты (`tests/test_VIS04.py`):
  - `test_inv_vis12_skill_structure` (стр. 131–136) — файл существует, непуст,
    `skill_frontmatter_problems == []`;
  - `test_inv_vis12_detector_mutants` (стр. 139–148) — без frontmatter / пустой `description` /
    нет `course_viz` → проблемы;
  - проверяющая функция `skill_frontmatter_problems` (стр. 104–128).
- Статус: **PASS**.
- Код (ключевое, стр. 110–127):
  ```python
  m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n", text, re.S)
  if not m:
      return ["нет YAML-frontmatter (первый блок ---…---)"]
  fm = m.group(1)
  if not re.search(r"^name:\s*visual-design\s*$", fm, re.M):
      problems.append("frontmatter: нет name: visual-design")
  dm = re.search(r"^description:\s*(.*)$", fm, re.M)
  ...
  if "VIS" not in desc: ...
  if not re.search(r"фигур|графическ", desc, re.I): ...
  body = text[m.end():]
  if "course_viz" not in body:
      problems.append("тело не содержит course_viz")
  ```
- Факты (независимо):
  - `.dsh/skills/visual-design/SKILL.md` — 122 строки, 12 388 Б, sha256
    `9b36f518471462aca08e848d3fc76052ebe6ce8a7258c1902afe7deda665e77a`;
  - frontmatter (стр. 1–4): `name: visual-design`; `description` — «Визуальный язык объясняющих фигур
    курса — выбор архетипа, обязательные подписи, обе темы, машинные инварианты. Загружать для задач
    VIS-* и любой правки графической ячейки, фигуры или превью.» (есть «VIS» и «фигур/графическ»);
  - тело содержит `course_viz` (много раз).
- Детектор: мутанты дают проблемы `нет YAML-frontmatter…`, `пустой description`, `тело не содержит
  course_viz` — все проверены в прогоне (a) и в целевом прогоне (20 passed).
- Лог: `20 passed in 4.23s` (целевой прогон после правок тестера); в (a) VIS-12 PASSED.

### VIS-13: три ассета ролей, `index.js`, `assets/skill.md`; детекторы
- Тесты (`tests/test_VIS04.py`):
  - `test_inv_vis13_roles_connected_to_skill` (стр. 175–181);
  - `test_inv_vis13_detector_mutants` (стр. 184–207);
  - проверяющая функция `roles_problems` (стр. 153–172).
- Статус: **PASS**.
- Код (ключевое, стр. 158–171):
  ```python
  path = ".dsh/skills/visual-design/SKILL.md"
  paragraphs = re.split(r"\n\s*\n", text)
  hits = [p for p in paragraphs if path in p]
  if not hits:
      problems.append(f"{name}: нет пути {path}")
      continue
  if not any(VIS_TOKEN_RX.search(p) and ("графическ" in p.lower()) for p in hits):
      problems.append(f"{name}: VIS и «графическ» не в одном абзаце с путём скилла")
  ...
  if f"asset('{name}')" not in index_text: ...
  if "visual-design" not in plugin_skill_text: ...
  ```
- Факты (независимо):
  - ассеты существуют; путь скилла в одном абзаце с `VIS-*` и «графической ячейки»:
    `architect.md:18-19`, `coder.md:14-15`, `reviewer.md:14-15` (новый п. 3 после п. 2,
    последующие пункты перенумерованы; содержание ролей не менялось);
  - `dsh/plugins/course-pipeline/index.js:25-29` читает ассеты:
    `asset('skill.md')`, `asset('architect.md')`, `asset('coder.md')`, `asset('tester.md')`,
    `asset('reviewer.md')` — все три ролевых `asset(...)` на месте;
  - `dsh/plugins/course-pipeline/assets/skill.md:70` — пункт `visual-design` («задачи VIS-* и правка
    графических ячеек») в «Доменных навыках»;
  - `assets/tester.md` в диффе задачи отсутствует (0 путей; `FORBIDDEN_RX` его запрещает).
- Детектор: удаление строки с путём из каждого из трёх ассетов; замена `VIS-*`/`VIS` и «графической»
  в `coder.md`; `asset('coder.md')` → `asset('coder2.md')`; `visual-design` → `design` в `skill.md` —
  все дают проблемы с именем файла. Проверено.
- Лог: `20 passed in 4.23s`; в (a) VIS-13 PASSED.

### VIS-14: `CLAUDE.md` §9/§4, README; объём правок `CLAUDE.md`; детекторы
- Тесты (`tests/test_VIS04.py`):
  - `test_inv_vis14_docs_list_visual_design` (стр. 242–245);
  - `test_inv_vis14_detector_mutants` (стр. 248–263);
  - `test_inv_vis14_claude_diff_only_sections_4_and_9` (стр. 290–310, **новый тест тестера**);
  - проверяющие функции `doc_list_problems` (стр. 212–239), `_claude_h2_sections`/`claude_scope_problems`
    (стр. 266–287).
- Статус: **PASS**.
- Код (ключевое, стр. 216–238 и 275–287):
  ```python
  m9 = re.search(r"^## 9\..*?(?=^## 10\.)", claude_text, re.S | re.M)
  if not re.search(r"^\|\s*`\.dsh/skills/visual-design/`\s*\|", sec9, re.M):
      problems.append("CLAUDE.md §9: нет строки таблицы с `.dsh/skills/visual-design/`")
  paras = [p for p in re.split(r"\n\s*\n", sec9)
           if "visual-design" in p and not p.strip().startswith("|")]
  ok = any(all(k in p.lower() for k in
               ("архитектор", "кодер", "ревьюер", "visual-design", "графическ"))
           and VIS_TOKEN_RX.search(p) for p in paras)
  ...
  elif not re.search(r"^\|\s*`\.dsh/skills/`\s*\|[^\n]*визуальн", m4.group(0), re.M | re.I):
      problems.append("CLAUDE.md §4: строка `.dsh/skills/` без «визуальн»")
  ...
  def claude_scope_problems(before, after):
      ...
      for heading in sorted(set(b) | set(a)):
          if heading.startswith("## 4.") or heading.startswith("## 9."):
              continue
          if heading not in b or heading not in a:
              problems.append(f"CLAUDE.md: секция «{heading}» добавлена или удалена")
          elif b[heading] != a[heading]:
              problems.append(f"CLAUDE.md: изменена секция вне §4/§9: «{heading}»")
  ```
- Факты (независимо):
  - `CLAUDE.md` §9 (строки 121–132): строка таблицы
    `| \`.dsh/skills/visual-design/\` | Визуальный язык фигур: архетипы, подписи, обе темы, инварианты |`
    (стр. 128) и абзац после таблицы (стр. 130–132: «архитектор, кодер и ревьюер дополнительно берут
    `visual-design` для задач VIS и любой правки графической ячейки»);
  - §4 (стр. 55): строка `.dsh/skills/` содержит «визуальный дизайн фигур»;
  - `dsh/README.md:13` — строка `.dsh/skills/visual-design/`; `dsh/plugins/course-pipeline/README.md:15` —
    перечень с `visual-design`;
  - `git diff 6d6e8fa e33907c -- CLAUDE.md` — **ровно 2 хунка**: строка §4 (55) и §9
    (строка таблицы + абзац); иных изменений нет; §8 «Тесты» не задет;
  - новый тест: `git show 15f7c63:CLAUDE.md` vs `git show e33907c:CLAUDE.md` — `claude_scope_problems == []`;
    §8 байт-в-байт равен; мутант «правка §8» → проблема `изменена секция вне §4/§9: «## 8. Тесты»»`;
    правка §4 разрешена (`[]`). В Docker тест зелёный (20 passed).
- Детектор: удалить строку §9 / «визуальн» из §4 / `visual-design` из `dsh/README.md` / из README
  плагина → проблемы; мутанты §8/§4 в новом тесте — см. выше.
- Лог: `20 passed in 4.23s`; в (a) VIS-14 PASSED, `test_Q05.py::test_a_inv_6_claude_section_8` PASSED.

### VIS-60: 6 разделов, токены §1/§2/§4/§6, нет hex; оценка качества `SKILL.md`
- Тесты (`tests/test_VIS04.py`):
  - `test_inv_vis60_sections_and_tokens` (стр. 368–371);
  - `test_inv_vis60_detector_mutants` (стр. 374–390);
  - проверяющая функция `skill_content_problems` (стр. 339–365), хелпер `_sections` (стр. 315–324).
- Статус: **PASS**.
- Код (ключевое, стр. 343–364):
  ```python
  headings, sections = _sections(text)
  if headings != H2_HEADINGS:
      problems.append(f"H2-разделы не совпадают со спекой: {headings}")
  ...
  for token in ("vis", "графическ"):
      if token not in s1: ...
  for token in SEC2_LITERALS: ...
  if not re.search(r"4[.,]5:1", s2): ...
  if not ("не считает" in s2 or "только рисует" in s2): ...
  for token in SEC4_LITERALS: ...
  for token in SEC6_LITERALS: ...
  if HEX_LITERAL_RX.search(text): ...
  ```
- Факты (независимо):
  - H2-заголовки (ровно 6, дословно, в порядке спеки): «1. Когда загружать», «2. Принципы»,
    «3. Каталог «мотив → архетип → обязательные подписи»», «4. Паттерн графической ячейки»,
    «5. Чек-лист инвариантами, а не на глаз», «6. Чего не делать»;
  - §1: задачи `VIS-*`, «любой правки графической ячейки», роли (архитектор/кодер/ревьюер),
    «не для текста», отсылка к `stats-review`;
  - §2: «Одна идея на фигуру», «Заголовок-вывод» (`title_takeaway`), «Подписи осей» с единицами и
    «без заглушек», `log_axis` с «(лог. шкала)», «Печать допущения» (`stamp_assumption`,
    «свойство модели, не константа»), «Обе темы» (`save_pair`/раннер, данные не перекрашиваются),
    «13 px» при колонке 900 px (`fig(kind)`/`setup`), «4,5:1» в обеих темах с оговоркой про
    исключения `target`/`accent` (не текст), цвет — не единственный канал, `color(role)`
    (`h0`, `h1`, `target`, `neutral`), `legend_outside`, число из вывода ячейки, «только рисует и
    не считает» (VIS-11);
  - §4: `import course_viz` (и `as cv`), «устойчивый» `id` (top-level/`metadata.id`, пример
    `l06-design-plane`, не `c<индекс>`), `fig`/`plt.show()`, `setup('light')` сам, запрет
    `save_pair(save=...)`/`setup('dark')` в ячейке, `figures/runner.py`, `figures/build.py --lesson`
    (slug 06/6/l06, Docker `course-tests`), `--verify`, манифесты руками не править, JSON-модель,
    VIS-19;
  - §5: «модель картинки не видит»; таблица «требование → машинная проверка» со ссылками
    `tests/test_VIS02b.py` (VIS-6, `vis6_problems`), `tests/test_VIS03.py` (VIS-9, VIS-10, VIS-58),
    `tests/test_VIZ_figures.py` (VIS-16, `reports/viz-figures.json`), `tests/test_VIS06.py` (VIS-18),
    будущие VIS-19/VIS-20, `figures/build.py --lesson --verify`, «не на глаз»/«не автотест»,
    человеческая приёмка `figures/viz/preview.html`/сайт;
  - §6: `hex`, `TOOL_FILES`, «зависимост», `03/07/12/15`, `П1–П2`, `course_viz`, `figures/runner.py`,
    `restyle*` (24 манифеста STALE), ADR 0047/`design/tokens.json`, тесты-стражи VIS-01/02b/03/05/06,
    «не улучшать заодно», `save_pair(save=...)`/`setup('dark')`;
  - hex-литералов `#[0-9a-fA-F]{6}` в файле **0**; длина **122** строки — в ориентире 120–180
    (Т.1 называет объём ориентиром, а не инвариантом; отдельного жёсткого теста на длину нет —
    проверено вручную и зафиксировано здесь).
- **Оценка качества (скилл как «как делать фигуру»).** Полезен и применим: (а) принципы дают
  проверяемые правила (одна идея, заголовок-вывод, оси с единицами, `log_axis`/`stamp_assumption`,
  обе темы, кегль 13 px при 900 px, контраст 4,5:1 только для текста, цвет не единственный канал,
  `color(role)`); (б) каталог 12 мотивов → 8 архетипов с обязательными подписями — рабочая таблица
  выбора, 8/10 честно «—», новый архетип не выдумывается; (в) паттерн ячейки — конкретный рецепт:
  импорт `course_viz`, устойчивый `id` (не `c<индекс>`), расчёт в ноутбуке, `fig`/`plt.show()`,
  запрет `save_pair(save=...)`/`setup('dark')` в ячейке, `figures/build.py --lesson`/`--verify`,
  манифесты руками не править, JSON-модель ноутбука; (г) чек-лист честно разделяет машинные проверки
  (ссылки на тесты/ID/пути) и то, что автотестом не проверяется («одна идея», эстетика — критерий
  спеки/ревью, человеческая приёмка — превью/сайт), и прямо говорит «модель картинки не видит»;
  (д) «чего не делать» закрывает реальные грабли (VIS-11, hex, `TOOL_FILES`/STALE, ядро, ADR,
  тесты-стражи). Противоречий с `specs/VIS-03.md` Т.3, ADR 0047 и `reports/viz-figures.json` нет:
  обязательные подписи каталога совпадают с Т.3 (для `two_bells`/`power_curve` добавлен
  `legend_outside` — он фактически есть в `archetypes.py`: стр. 92, 117, 196; у `forest`/`effect_ci`
  легенда вынесена вручную, `bbox_to_anchor=(1.01, 1.0)`); кегль сформулирован как расчётный 13 px
  при рендере в колонку 900 px, а не «13 px при любом масштабе»; D3-размеры/`TALL_ASPECT` не
  пересказаны неверно (в скилле их нет — он ссылается на ADR/спеку); палитра не меняется, `target`/
  `accent` названы известными исключениями и не текстом; числа «24 манифеста», «16 SVG» соответствуют
  фактам; `reports/viz-figures.json` не изменялся (байт-равен HEAD).
- Детектор: удаление токенов из §2/§4/§6, добавление hex, изменение H2-заголовка → проблемы
  (мутанты `одна идея`, `title_takeaway`, `import course_viz`, `TOOL_FILES`, `03/07/12/15`, H2,
  `#AABBCC`). Проверено.
- Лог: `20 passed in 4.23s`; в (a) VIS-60 PASSED.

### VIS-61: каталог 12 мотивов → 8 архетипов × обязательные подписи; детекторы
- Тесты (`tests/test_VIS04.py`):
  - `test_inv_vis61_catalog_12_motives_to_8_archetypes` (стр. 462–465);
  - `test_inv_vis61_detector_mutants` (стр. 468–485);
  - проверяющие функции `narrative_motives` (стр. 395–398), `catalog_rows` (стр. 401–416),
    `catalog_problems` (стр. 419–459).
- Статус: **PASS**.
- Код (ключевое, стр. 388–406, 455–459 — с усилением тестера):
  ```python
  if i <= len(expected) and motive != expected[i - 1]:
      problems.append(f"§3 строка {i}: мотив «{motive}» ≠ «{expected[i - 1]}»")
  archs = re.findall(r"`([^`]+)`", arch_cell)
  for arch in archs:
      if arch not in ARCHETYPES:
          problems.append(f"§3 строка {i}: архетип «{arch}» не из course_viz")
  ...
  if i in (8, 10, 12) and archs:
      problems.append(f"§3 строка {i}: архетипа v1 нет, а колонка содержит {archs}")
  if i in (8, 10) and arch_cell.strip() != "—":
      problems.append(f"§3 строка {i}: архетипа v1 нет, в колонке «Архетип» должно быть «—»")
  if i == 12:
      if "сквозной" not in arch_cell:
          problems.append("§3 строка 12: нет пометки «сквозной»")
      if not arch_cell.strip().startswith("—"):
          problems.append("§3 строка 12: в колонке «Архетип» должно быть «— (сквозной)»")
  ...
  for arch in archs:
      for token in REQUIRED_SIGNS.get(arch, ()):
          if token.lower() not in low:
              problems.append(f"§3 строка {i} ({arch}): нет подписи «{token}»")
  missing = sorted(set(ARCHETYPES) - seen)
  ```
- Факты (независимо):
  - `narrative.md` §3 (строки 96–107): **12** жирных мотивов; `catalog_rows` — **12** строк 1–12;
    колонка «Мотив» совпадает с narrative **дословно** по всем 12;
  - имена архетипов в обратных кавычках: `two_bells`, `power_curve`, `design_plane`, `aa_barometer`,
    `trajectory_boundary`, `funnel`, `effect_ci`, `forest` — ровно 8, все из `course_viz`
    (`course_viz/archetypes.py`, `__all__`); каждое встречается ≥ 1 раза;
  - строки 8 и 10: «—»; строка 12: «— (сквозной)»;
  - обязательные подписи по строкам: 1 — `title_takeaway`, θ, «плотность», `stamp_assumption`,
    `legend_outside`; 2 — `title_takeaway`, «n», «мощность», `log_axis`, `legend_outside`,
    `design_plane`: «n», MDE, colorbar, `stamp_assumption`; 3 — «метод», «доля ложных срабатываний»,
    линия α (`nominal`), `stamp_assumption`; 4 — «доля данных», «статистика», `stamp_assumption`;
    5 — «эффект», SE, `stamp_assumption`; 6 — «метод/единица», «доля ложных срабатываний»,
    `stamp_assumption`; 7 — «n (кластеры)», «мощность», `log_axis`, `legend_outside`; 9 — «метод»,
    «доля ложных срабатываний», `stamp_assumption`, линия α; 11 — «эффект», `legend_outside`,
    у `effect_ci` «интервал, не p»; 12 — `stamp_assumption` («свойство модели, не константа»);
  - `ARCHETYPES` теста = 8 именам `course_viz.__all__` (VIS-62 требует все 16 имён в `__all__`).
- Детектор: удалить строку 12 / подменить мотив 1 / убрать `design_plane` из строки 2 / заменить
  `colorbar` / вписать `fake_arch` в строку 8 / заменить «—» в строке 8 на «нет» → проблемы
  (каждый мутант даёт сообщение с номером строки/именем/токеном). Проверено.
- Лог: `20 passed in 4.23s`; в (a) VIS-61 PASSED.

### VIS-62: API/архетипы ⊆ `course_viz.__all__`, все 16; пути/ID; фраза §5; детекторы
- Тесты (`tests/test_VIS04.py`):
  - `test_inv_vis62_api_paths_ids` (стр. 529–536);
  - `test_inv_vis62_detector_mutants` (стр. 539–555);
  - проверяющая функция `api_path_problems` (стр. 490–526); константы `NON_API_IDENTIFIERS` (стр. 67–70),
    `SKILL_PATHS` (стр. 83–94), `REPO_IDS` (стр. 95).
- Статус: **PASS**.
- Код (ключевое, стр. 501–519):
  ```python
  for name in API16:
      if name not in all_set:
          problems.append(f"`{name}` отсутствует в course_viz.__all__")
      if not re.search(r"`" + re.escape(name) + r"(?:\([^`]*\))?`", skill_text):
          problems.append(f"скилл не называет API `{name}`")
  for m in re.finditer(r"`([^`\n]+)`", skill_text):
      token = m.group(1).strip()
      cm = re.match(r"^([a-z_][a-z0-9_]*)(?:\([^`]*\))?$", token)
      if not cm:
          continue
      base = cm.group(1)
      if base in NON_API_IDENTIFIERS:
          continue
      if base not in all_set:
          problems.append(f"backticked имя `{base}` не из course_viz.__all__")
  ```
- Факты (независимо):
  - `course_viz.__all__` — 19 имён (`__version__`, `core`, `archetypes` + 8 функций ядра + 8 архетипов);
    API16 теста (8 ядро + 8 архетипов) ⊆ `__all__`; скилл называет все 16 (в backticks, с
    `(...)`-формами для `color(role)`/`fig(kind)`/`setup('light')`/`save_pair(save=...)`);
  - **`NON_API_IDENTIFIERS` — не свалка:** ровно 11 имён, и каждое — реальная не-API сущность:
    `course_viz` (имя пакета), `h0`, `h1`, `target`, `neutral`, `accent`, `light`, `dark` (роли/значения
    палитры и темы), `id` (параметр/ключ ячейки), `nominal` (параметр `aa_barometer`),
    `vis6_problems` (помощник `tests/test_VIS02b.py`, VIS-6). `fake_arch` в списке нет. Число
    вхождений backticked-имён, прошедших через список: `target` (2), `course_viz` (4), остальные по 1;
  - независимая проба детектора (расширение скилла мутантом): `` `fake_arch` ``,
    `` `fake_arch()` ``, `` `fake_name` ``, `` `new_role` `` → проблемы
    «backticked имя … не из course_viz.__all__»; `` `title_takeaway` `` → `[]`;
    `` `cv.fake` ``, `` `FakeArch` ``, `` `np.fake()` `` → `[]` (не соответствуют шаблону простого
    имени; API/архетипы `course_viz` — строчные snake_case без точки, так что ослабления нет);
  - пути `SKILL_PATHS` (10): `course_viz/`, `design/tokens.json`, `figures/build.py`,
    `figures/viz/demo.ipynb`, `figures/viz/preview.html`, `reports/viz-figures.json`,
    `tests/test_VIS02b.py`, `tests/test_VIS03.py`, `tests/test_VIZ_figures.py`, `tests/test_VIS06.py` —
    все упомянуты в скилле и существуют (проверено независимо); `figures/build.py` содержит `--lesson`;
  - ID `VIS-6`, `VIS-9`, `VIS-10`, `VIS-16`, `VIS-18`, `VIS-19`, `VIS-20` — в скилле и в
    `IMPROVEMENT-BACKLOG.md`/`specs/*.md` (независимый поиск по файлам подтвердил каждый);
  - §5 содержит «модель картинки не видит».
- Детектор: `figures/build.py` → `figures/buil1d.py`; `` `two_bells` `` → `` `two_bellz` ``;
  добавлен `` `fake_arch` ``; `VIS-19` → `VIS-99` → проблемы. Проверено.
- Лог: `20 passed in 4.23s`; в (a) VIS-62 PASSED.

### VIS-63: границы диффа, заморозка, детекторы; `ALLOWED_RX` ENV-01E
- Тесты (`tests/test_VIS04.py`):
  - `test_inv_vis63_boundary_task_diff_within_allowed_and_no_forbidden` (стр. 679–700);
  - `test_inv_vis63_boundary_detectors_lists` (стр. 703–738);
  - `test_inv_vis63_boundary_detector_synthetic_history` (стр. 762–783);
  - `test_inv_vis63_boundary_closing_commit_freezes_end` (стр. 786–804);
  - `test_inv_vis63_boundary_inherited_spec_commit_accounted` (стр. 807–826);
  - `test_inv_vis63_env01_allowed_rx_has_10_vis04_lines` (стр. 829–833);
  - `test_inv_vis63_env01_allowed_rx_detector` (стр. 836–841);
  - константы/хелперы: `BASE` (стр. 560), `INHERITED_ALLOWED` (561–563), `ALLOWED_RX` (564–577),
    `FORBIDDEN_RX` (578–604), `ALLOWED_RX_10` (605–616), `_git`/`_paths`/`_start_commit`/
    `_closing_commit`/`_task_paths`/`outside_allowed`/`in_forbidden` (617–677), `_synthetic_repo` (741–759).
- Статус: **PASS**.
- Код (ключевое, стр. 683–699):
  ```python
  start = _start_commit()
  ...
  task = _task_paths()
  ...
  assert task, "дифф VIS-04 пуст — граничный тест не проверил бы ничего"
  assert outside_allowed(task) == [], f"вне разрешённых путей: {outside_allowed(task)}"
  assert in_forbidden(task) == [], f"пути из «Не входит»: {in_forbidden(task)}"
  end = _closing_commit(start=start)
  inherited = _paths(BASE, start)
  full = _paths(BASE, end) if end else _paths(BASE)
  ...
  assert set(inherited) <= set(INHERITED_ALLOWED), sorted(set(inherited) - set(INHERITED_ALLOWED))
  assert set(full) == set(inherited) | set(task), sorted(set(full) ^ (set(inherited) | set(task)))
  beyond = [p for p in full if p not in set(inherited)]
  assert outside_allowed(beyond) == [], ...
  assert in_forbidden(beyond) == [], ...
  ```
- Факты (git, независимо):
  - `BASE=15f7c63` (закрывающий VIS-03); `START` — первый после BASE, добавивший
    `specs/VIS-04.md`: **`6d6e8fa`**; closing — первый после START, добавивший
    `tests/test_VIS04.py`: **`e33907c`**;
  - `git diff --name-only 15f7c63 6d6e8fa` — **4** пути = `INHERITED_ALLOWED`: `IMPROVEMENT-BACKLOG.md`,
    `docs/PROGRESS.md`, `specs/VIS-04.md`, `tests/test_ENV01.py`;
  - `git diff --name-only 6d6e8fa e33907c` — **12** путей задачи:
    `.dsh/skills/visual-design/SKILL.md`, `CLAUDE.md`, `dsh/README.md`,
    `dsh/plugins/course-pipeline/README.md`, `assets/architect.md`, `assets/coder.md`,
    `assets/reviewer.md`, `assets/skill.md`, `reports/coder-VIS-04.md`, `tests/README.md`,
    `tests/test_ENV01.py`, `tests/test_VIS04.py`; `outside_allowed == []`, `in_forbidden == []`;
  - `git diff --name-only 15f7c63 e33907c` — **15** путей = `inherited ∪ task`;
  - «Не входит» не тронуто: ноутбуки корпуса — 0, `course_viz/**` — 0, `figures/**` (включая
    `figures/viz/**`) — 0, `TOOL_FILES` — 0, `design/**` — 0, `env/**` — 0, `site/**` — 0,
    `docs/decisions/**` — 0, `README.md`/`SKILLS.md`/`docs/PIPELINE.md`/`docs/HANDOFF.md` — 0,
    `tests/test_VIS01.py`/`test_VIS02b.py`/`test_VIS03.py`/`test_VIZ_figures.py`/`test_VIS06.py` — 0,
    `tests/viz-figures-config.json`/`tests/fixtures/viz-figures-*.json`/`reports/viz-figures.json` — 0,
    код плагина (`index.js`, `assets/cycle.js`, `cordis.patch.yml`, `package.json`) — 0,
    `assets/tester.md` — 0; `IMPROVEMENT-BACKLOG.md`/`docs/PROGRESS.md` — только унаследованные;
  - закрывающий коммит `e33907c` замораживает конец: правки тестера после него (этот отчёт,
    правки `tests/test_VIS04.py`, `tests/README.md`) в дифф задачи не входят;
  - `tests/test_ENV01.py` — блок VIS-04 в `ALLOWED_RX` (строки 983–994): комментарий + все **10**
    строк спеки (`\.dsh/skills/visual-design/SKILL\.md`, `specs/VIS-04\.md`,
    `tests/test_VIS04\.py`, `CLAUDE\.md`, `dsh/README\.md`,
    `dsh/plugins/course-pipeline/README\.md`,
    `dsh/plugins/course-pipeline/assets/(architect|coder|reviewer)\.md`,
    `dsh/plugins/course-pipeline/assets/skill\.md`,
    `reports/(coder|tester|reviewer)-VIS-04\.md`, `reports/cycles/VIS-04-.*\.json`);
    `^specs/VIS-04\.md$` уже была в коммите спеки `6d6e8fa` (вместе с комментарием), кодер добавил
    остальные 9 строк и переписал комментарий; в `ALLOWED_RX` всего 382 r-строки;
  - `test_ENV01E_diff_within_whitelist` в прогоне (a) PASSED (дерево чистое, HEAD `e33907c`).
- Детекторы: разрешённые пути (включая `reports/tester-VIS-04.md`, `reports/cycles/VIS-04-round-1.json`)
  проходят; 30 запрещённых путей (корпус, `course_viz`, `figures`, `design/env/site`, ADR, README/SKILLS/
  PIPELINE/HANDOFF, бэклог/PROGRESS, тесты-стражи, конфиг/фикстуры, `reports/viz-figures.json`, код
  плагина, `tester.md`) → `in_forbidden` и `outside_allowed`; синтетическая история (правка после
  закрывающего не входит; запрещённый путь внутри задачи ловится); заморозка конца; учёт
  унаследованных путей (BASE..START ⊆ 4 файлам, полный дифф = inherited ∪ task, мутант ловится);
  удаление строки `ALLOWED_RX` → проблема. Проверено в прогоне (20 passed).
- Лог: `20 passed in 4.23s`; в (a) VIS-63 PASSED, `test_ENV01.py` 25/25 PASSED.

## Независимый пересчёт (нативно, без импорта теста)

- **SKILL.md:** 122 строки, 12 388 Б, sha256 `9b36f518471462aca08e848d3fc76052ebe6ce8a7258c1902afe7deda665e77a`;
  H2 — 6 дословных; hex-литералов 0; «модель картинки не видит» в §5; ссылки §5 на
  `tests/test_VIS02b.py`, `tests/test_VIS03.py`, `tests/test_VIZ_figures.py`, `tests/test_VIS06.py`,
  `reports/viz-figures.json`, `figures/build.py` — все на месте.
- **Каталог (§3):** narrative §3 — 12 мотивов; таблица — 12 строк; мотивы равны дословно; архетипов
  ровно 8; строки 8/10/12 — «—» / «—» / «— (сквозной)».
- **API:** `course_viz.__all__` = 19 имён; все 16 требуемых в нём; все 16 названы в скилле;
  `NON_API_IDENTIFIERS` = 11 не-API имён; `fake_arch` и иные простые backticked-имена ловятся.
- **Границы:** `15f7c63..6d6e8fa` = 4 пути; `6d6e8fa..e33907c` = 12 путей; `15f7c63..e33907c` = 15 путей;
  закрывающий коммит `e33907c`; замороженные пути — 0 изменений.
- **`CLAUDE.md`:** дифф `6d6e8fa..e33907c` — только §4 (стр. 55) и §9 (стр. 128, 130–132); §8 не задет.
- **`tests/test_ENV01.py`:** 10 строк VIS-04 в `ALLOWED_RX`; `specs`-строка унаследована из `6d6e8fa`.
- **`reports/viz-figures.json`:** 20 126 Б, sha256 `24896cb4…4ae3b4a`; blob `a74ee90e…` = HEAD;
  24 манифеста/`figures/**`/`course_viz/**` не менялись (дифф пуст).
- **Нативные проверки:** `design/tokens.json: OK`; `site/build_site.py` — `lessons: 24`,
  `env: lessons 24, slides 510`, rc 0.

## Прогоны

Утечки `python -m http.server 8010` перед прогонами проверены (`Get-CimInstance Win32_Process`,
фильтр по CommandLine, исключая свой PID и оболочки): не обнаружено; процессы на 8765 не трогались.

### (a) Целевой набор, Docker, дерево кодера
Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS04.py tests/test_ENV01.py tests/test_Q05.py tests/test_B13h.py -q -m "not slow" -p no:cacheprovider -rfEs
```
Лог `C:\Users\Ivano\AppData\Local\Temp\vis04-a.log`; дословные последние строки:
```
........................................................................ [ 73%]
..........................                                               [100%]
98 passed, 2 deselected in 760.80s (0:12:40)
```
(`rc=0`; в т.ч. `test_VIS04.py` — 19 тестов версии кодера, `test_ENV01.py`, `test_Q05.py`,
`test_B13h.py`; запуск выполнен до правок тестера, модуль `test_VIS04.py` собран в версии кодера.)

### Целевой `tests/test_VIS04.py` после правок тестера, Docker
Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS04.py -q -m "not slow" -p no:cacheprovider -rfEs
```
Лог `C:\Users\Ivano\AppData\Local\Temp\vis04-test.log`; дословные последние строки:
```
....................                                                     [100%]
20 passed in 4.23s
```
(`rc=0`; 20 тест-функций = 20 кейсов, включая новый `test_inv_vis14_claude_diff_only_sections_4_and_9`
и усиленный детектор VIS-61.)

### (b) После коммита тестера, чистое дерево
Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS04.py tests/test_ENV01.py -q -m "not slow" -p no:cacheprovider -rfEs
```
Лог `C:\Users\Ivano\AppData\Local\Temp\vis04-b.log`; дословная последняя строка:
```
45 passed in 84.14s (0:01:24)
```
(`rc=0`; 20 тест-кейсов `test_VIS04.py` + 25 `test_ENV01.py`; дерево чистое, один коммит тестера
`VIS-04: тесты инвариантов VIS-12/13/14, VIS-60…VIS-63 и отчёт тестера`; закрывающий коммит задачи
остаётся `e33907c`, правки тестера после него в замороженный дифф не входят.)

## Расхождения с кодером / спекой

1. **VIS-14: критерий 5 «иных правок `CLAUDE.md` нет» не был закреплён тестом.** У кодера VIS-14
   проверял только наличие строки/абзаца §9, «визуальн» в §4 и упоминания в README; `tests/test_Q05.py`
   проверяет §8 на замороженной ревизии `REV`, а не на коммите VIS-04. То есть правка иной секции
   `CLAUDE.md` (например, §8) в коммите `e33907c` прошла бы все тесты. Тестер добавил
   `test_inv_vis14_claude_diff_only_sections_4_and_9`: замороженный дифф `BASE..<закрывающий>` меняет
   только §4 и §9, §8 байт-в-байт равен базе; мутанты «правка §8» (ловится) и «правка §4» (разрешена).
   Фактически в `e33907c` правки только §4/§9 — нарушение не подтверждено, это усиление теста.
2. **VIS-61: «—» у мотивов 8/10 не проверялось.** Ни один тест не требовал «—» в колонке «Архетип»
   у мотивов без архетипа v1: строка «нет» вместо «—» прошла бы. Тестер добавил проверку (и «— …» у
   мотива 12 с сохранением «сквозной») + мутант строки 8. Фактически в `SKILL.md` строки 8/10 — «—»,
   12 — «— (сквозной)»; нарушение не подтверждено, это усиление теста.
3. **Внутреннее расхождение спеки по мотиву 11 (унаследовано от кодера).** В `narrative.md` §3 жирное
   название — «Что отчитывать: интервал, **а** не p», в канонической таблице спеки Т.2 —
   «интервал, не p». VIS-61 требует дословное название из narrative; тест извлекает его из
   `narrative.md:92-107` и сравнивает с колонкой «Мотив» — в скилле и в тесте дословно narrative.
   Требуемый токен подписи «интервал, не p» остался в колонке «Обязательные подписи» у `effect_ci`.
   Инвариант не нарушен; расхождение — в канонической таблице спеки.
4. **Строка 9 каталога: «оси» в таблице спеки раскрыты.** Т.2 для мотива 9 пишет «оси» без расшифровки,
   а VIS-61 требует для `aa_barometer` токен «доля ложных срабатываний» в строках с архетипом; в
   `SKILL.md` оси названы явно («метод», «доля ложных срабатываний»). Тест VIS-61 это принимает;
   нарушение не подтверждено.
5. **VIS-62: `NON_API_IDENTIFIERS` проверен — не свалка.** 11 имён — только реальные не-API сущности;
   `fake_arch`/любое иное простое backticked-имя ловится (проверено на `fake_arch`, `fake_arch()`,
   `fake_name`, `new_role`). Токены с точкой/верхним регистром (`cv.fake`, `np.fake()`, `FakeArch`) в
   проверку не попадают, т.к. API/архетипы `course_viz` — строчные snake_case без точки; это не
   ослабление инварианта «имена API/архетипов ⊆ `__all__`».
6. **`^specs/VIS-04\.md$` в `tests/test_ENV01.py` унаследована.** Строка добавлена коммитом спеки
   `6d6e8fa` (вместе с комментарием), кодер VIS-04 добавил остальные 9 строк и переписал комментарий;
   итого в `ALLOWED_RX` все 10 строк блока VIS-04. Состав совпадает со спекой.
7. **Ассеты ролей.** Новый п. 3 в трёх ассетах после п. 2 с перенумерацией последующих пунктов;
   `tester.md` не менялся (0 путей в диффе). Смысл ролей не изменён.
8. **Живой хост.** Перезапуск DSH и ручная проверка `course_cycle({task:"VIS-04", dryRun:true})`
   (критерий 9) — состояние хоста, не проверялось; в этой сессии скилл `visual-design` виден в
   каталоге навыков (загружен). Промпты ролей в запущенном хосте подхватятся после рестарта —
   ручной шаг формана.
9. **Объём `SKILL.md`.** 122 строки — в ориентире 120–180 (Т.1), но ориентир не оформлен как
   инвариант; отдельного жёсткого теста на длину нет — проверено вручную. Нарушение не подтверждено.
10. **Усиление тестов тестером.** +1 тест (VIS-14, дифф `CLAUDE.md`), усиление VIS-61 («—» и мутант),
    строка `tests/README.md` дополнена. Ослаблений и удаления инвариантов нет.

## Изменения тестера

| Файл | Изменение |
|---|---|
| `tests/test_VIS04.py` | +58 / −3 строки: новый `test_inv_vis14_claude_diff_only_sections_4_and_9` + `claude_scope_problems`/`_claude_h2_sections` (только §4/§9 в диффе `CLAUDE.md`, §8 не задет, мутанты); VIS-61 — «—» у 8/10, «— …» у 12 и мутант «строка 8: — → нет» |
| `tests/README.md` | строка про `test_VIS04.py` дополнена: дифф `CLAUDE.md` только §4/§9; «—» у мотивов 8/10 и «— (сквозной)» у 12 |
| `reports/tester-VIS-04.md` | этот отчёт |

`tests/test_ENV01.py`, `tests/test_VIS01.py`, `tests/test_VIS02b.py`, `tests/test_VIS03.py`,
`tests/test_VIZ_figures.py`, `tests/test_VIS06.py`, `tests/test_Q05.py`, `tests/test_B13h.py`,
`tests/viz-figures-config.json`, `tests/fixtures/*`, `reports/viz-figures.json`, `.dsh/skills/**`,
`CLAUDE.md`, `dsh/**`, `specs/**`, `course_viz/**`, `figures/**`, `design/**`, `env/**`, `site/**`,
ADR, бэклог, `docs/PROGRESS.md` — не правились.

## Итог

**ALL_PASS.** VIS-12, VIS-13, VIS-14, VIS-60, VIS-61, VIS-62, VIS-63 — PASS (быстрый Docker-набор
98 passed / 2 deselected на дереве кодера, целевой `test_VIS04.py` 20 passed после правок тестера,
прогон (b) после коммита — 45 passed). `SKILL.md` — 122 строки, 6 дословных разделов, каталог
12→8, без hex, без противоречий с VIS-03/ADR 0047; `CLAUDE.md` изменён только в §4/§9, §8 не задет;
`ALLOWED_RX` — 10 строк VIS-04; границы `6d6e8fa..e33907c` ⊆ разрешённых, закрывающий коммит
`e33907c`; замороженные `figures/**`/`course_viz/**`/`reports/viz-figures.json` не тронуты; сборка
сайта и проверка токенов rc 0. Провалов нет.
