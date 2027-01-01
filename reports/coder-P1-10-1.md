# P1-10-1 — отчёт кодера B1 (волна 1, kit + структура): преамбула без комментариев, без T-code, extra_rubrics, без K3

Роль: кодер B1. Задача `P1-10-1` по `specs/P1-10.md` (v1.1; §3 В-1…В-8 = A, §4.1–4.3, §4.5, §4.6,
I1–I6, I10, I12) и `reports-local/p1-10-briefs.md` «Волна 1 — P1-10-1». Ветка **`P1-10-1`**,
worktree `.course-tools/work/p110-b1` от `main` `beb596c8` (спека v1.1 = `a53cbe37` отличается от неё
только §4.7/§9 — docs-волна; для волны 1 текст тот же). Не push (сливаешь lead).

## Что сделано

1. **`practice-kit/kit/build.py`**
   - `import tokenize` (между `import sys` и `import tomllib`); удалены `P1_TOOLS_MODE` и `P1_TOOLS_DOC`
     с комментариями (`P1_DF_RESULT = "error"` не тронут).
   - Новая `_drop_comment_lines(source)` — **дословно** по §4.1.2: строки, целиком занятые комментарием
     (токен `tokenize.COMMENT`, слева только пробелы), удаляются; инлайн-комментарии и `#` внутри
     докстрингов/литералов остаются; ≥ 3 пустых строки подряд → 2.
   - `_preamble_tools(ctx)` — **дословно** по §4.1.2: у ecom-prepay/1 преамбула = `src[:i_func]` (до
     `def sample_size`) + `_drop_comment_lines` шапки + `"\n"` + `_drop_comment_lines(src[cut:])`
     (блок P1-09 от маркера); нет `def sample_size` → `BuildError`; прочим кейсам — прежний
     `src[:cut].rstrip("\n") + "\n"` (или `src`, если маркера нет) — байт-в-байт.
   - Удалена `_tools_doc_cell`; в `emit_preamble` убраны `if P1_TOOLS_DOC:` и вставка T-code-ячейки
     (докстринг обновлён); в `check_markdown` удалено исключение `kind == "tools-doc"`
     (`practice = …` и `FENCED_BLOCK_RX.sub`), `FENCED_BLOCK_RX` удалён (больше не используется),
     предложение докстроки про F-1 убрано. Fenced-блок с числом теперь → `BuildError` у любой
     markdown-ячейки.
   - `rubrics.md` (§4.3.4): `step_of` → `rubric_parts` (4 рубрики шагов) + цикл по
     `skel.get("extra_rubrics", [])` (заголовок = H1 файла без `# `), `_write`. Для П2–П7 вывод
     байт-в-байт прежний.

2. **`practice-kit/kit/schema.py`** — `TOP_KEYS_V4 = TOP_KEYS_V3 | {"checks_mode", "extra_rubrics"}` +
   строка комментария «extra_rubrics — рубрики без шага (P1-10 §4.3.4)… только /4».

3. **`practice-kit/kit/validate.py`** — в `_top` рядом с `context_blocks`:
   `extra = d.get("extra_rubrics"); if extra is not None and not _str_list(extra, at_least=1, unique=True):
   rep.error(t, "extra_rubrics — непустой список уникальных ссылок на рубрики")`; в `_blocks` после
   цикла — цикл по `self.doc["extra_rubrics"]`: `_file(ref, "extra_rubrics", "rubrics", "extra_rubrics",
   required=False)` → `_rubric(path, "extra_rubrics")` (в спеке `d.get` — в методе нет локального `d`,
   поэтому `self.doc`). Больше ничего не менялось.

4. **`env/practice.py`** — `_analyze_practice_v4`: удалена ветка `if p.get('kind') == 'tools-doc': …
   continue` (вид ячейки больше не существует); следующая проверка «только case» осталась.

5. **Каркас `practice-kit/skeletons/p1-clt-delta/`**
   - `skeleton.toml`: строка 3 → «# таблица и график → вывод по правилу плана (записка для
     бизнес-заказчика — задание студента, эталона в тетради нет: P1-10). Каркас тот же p1-clt-delta
     (имя id не меняется).»; из `context_blocks` убраны `K3.n1, K3.n2, K3.discussion`; после списка —
     комментарий + `extra_rubrics = ["rubrics/decide.md"]` дословно по §4.3.1; блок `[[block]] id = "K3"`
     (со всем `[block.step]`) удалён до конца файла — теперь 229 строк, `K3` в файле нет.
   - `git rm` `text/K3.md`, `solution/K3.py`, `check/K3.py`.
   - `rubrics/decide.md` — дословно §4.3.5: «# Рубрика записки для бизнес-заказчика», одна таблица
     4×4, разделитель `|---|---|---|---|`.
   - `text/K2.md` — последние два абзаца (от «Затем покажите всё…» до конца) дословно §4.5.1;
     «записки следующего шага» в файле нет.
   - `rubrics/present.md` — 7 ячеек по таблице §4.5.3 (остальное байт-в-байт).
     Отступление (согласовано lead): дословная замена только 2-й строки `<br>`-списка давала 5 пунктов
     и валидатор `_rubric_table` («2–4 пункта») падал; заменены старые пункты 2–3 («масштаб не обрезан…»
     и «на графике эффекта отмечены ноль и граница плана для регистраций») двумя новыми пунктами из
     спеки; «оси подписаны…» и «легенда вынесена наружу…» оставлены → 4 пункта.
   - `K2` `arrive` (skeleton.toml, единственное оставшееся упоминание `K3` вне удалённого блока):
     «…эффект на день назван словами и оставлен для записки K3» → «…вывод для заказчика сформулирован
     словами: что менять и почему — таблица и фигура его подтверждают» (иначе I4 «в skeleton.toml нет
     K3» не выполнялся; других указаний спеки на эту строку нет).

6. **Кейс** `templates.toml` — удалены 3 блока `K3.n1`, `K3.n2`, `K3.discussion`; `blocks.json` —
   только `compose p1-clt-delta-ecom --provider template` → 22 блока. `case.toml` не менялся.

7. **Тесты**
   - `git mv tests/test_P1_09_kit.py tests/test_P1_10_kit.py`; докстрока под P1-10;
     `test_preamble_block_mode_composition` переписан (без `P1_TOOLS_MODE`/monkeypatch: П1 = шапка + блок,
     `compile()`, ни одной строки-комментария, есть `effect_estimate/sample_size/format_number/
     var_ratio_delta/ratio_delta_stats/DECISION_TEXT`, нет `apply_decision_rule`, `_format_number_v1`,
     `ratio_effect`; для П2 — байт-в-байт `src[:cut].rstrip("\n") + "\n"`); `test_check_markdown_formulas`
     — fenced-блок с числом → `BuildError` в любой markdown-ячейке (в т.ч. с `kind="tools-doc"`);
     `test_tools_doc_cell` → `test_no_tools_doc_preamble_hidden` (в П1 нет ячейки `kind=="tools-doc"`,
     `cells[4]` — code-преамбула `role="tool"`, `jupyter.source_hidden`, `cells[5]` — L1, 51 ячейка;
     `not hasattr(B, "P1_TOOLS_DOC"/"_tools_doc_cell"/"P1_TOOLS_MODE")`; whole-line комментарии
     преамбулы ⊆ белого списка из `PREAMBLE_HEAD` + `PREAMBLE_TAIL_V4`, нет `P1-0/I11/build.py/tests/…`,
     `compile()`); новые `test_drop_comment_lines` (инлайн и `#` в докстринге остаются, 4 пустых → 2,
     `compile()`), `test_extra_rubrics_validation` (нет файла → «файла нет»; строка вместо списка →
     «непустой список»; без ключа → «файл не указан в skeleton.toml»; валидный → без ошибок),
     `test_rubrics_md_extra` (в П1 `rubrics.md` = 5 секций `## `, последняя «## Рубрика записки для
     бизнес-заказчика», таблица 4 строки; для П2 вывод равен прежней формуле байт-в-байт).
   - `tests/test_P1_05_kit.py`: убран `assert B.P1_TOOLS_MODE == "block"`/monkeypatch-legacy, докстринг
     дополнен «P1-10: строки-комментарии из преамбулы удалены», проверяется отсутствие строк-комментариев
     в П1-преамбуле; в `test_i11_p2_p7_build_matches_review_sha` добавлена сверка `rubrics.md` каждого
     П2–П7 с прежней формулой (байт-в-байт, I6).
   - `tests/test_P1_05_case.py`: `NUMBERS_COUNT = 79`; из `required` удалены 18 K3-ключей; добавлен
     `assert not ({"cum_first_orders_a", "forecast_delta_30d", "horizon_days"} & keys)`; тест
     `test_k3_report_facts_asserted` удалён; из `pairs`/`test_i10` убраны K3-ключи; `max_conversion_delay_days`
     не проверяется.
   - `tests/test_ENV34c_p1.py`: `seq` = 8 (`…case×4`), ids `L1,A1,K1,K2`, типы без `decide`;
     `expected` checks без K3; layout: `cells[4]` — code-преамбула (`role=tool`, `source_hidden`,
     tags `["tool"]`), `cells[5]` — L1, `tools-doc` нет, порядок `L1→K2`; денежные тождества →
     `"cum_first_orders_a" not in values`, `rev_per_visitor_a`/`forecast_delta_30d`/`horizon_days` в
     `truth["observed"]`; `numbers == 79`.
   - `tests/test_P1_07_teacher.py`: `STEPS` 4, `FIG_STEPS` 3, «K3.n2»-комментарий убран.
   - `tests/test_P1_09_teacher.py` — минимум для прохождения: `STEPS` 4; `_markdown(nb)` без
     `include_tools_doc`; убраны tools-doc-ветки; удалены K3-тесты (`test_i7_k3_cumulative`,
     `test_i7_report_…`, `test_i8_no_decision_…`, `test_i9_registry_keys_added_and_removed`,
     `test_i12_daily_exposure_…`) и K3-блок в `test_i6_figures_contract`; пороги: `<details` 4, `<img` 3,
     критериальных details 4, `<table` ≥ 14, «Что получилось» 4, записей 0; `test_i12_numbers_count`
     79; `test_i9_old_keys_unchanged` сверяет 79 общих ключей (снимок 88 без 9 ушедших старых K3-ключей);
     `STOP_PHRASES` заменён списком §6 P1-10 (прежний «панел» конфликтовал с новой рубрикой present.md,
     где по спеке «панели»). Полная переписка — тестер (`tests/test_P1_10_teacher.py`).
   - `tests/test_P1_02_kit_seed.py` — докстринг и число ключей 79 (P1-10-1, 51 ячейка).

8. **Canonical / baseline / review.** `build --out .course-tools/work/p110/w1 --reviewer
   "<прежний>; P1-10-1: kit — преамбула без комментариев, без T-code, extra_rubrics, без K3"`.

   | | было (P1-09-3) | стало (P1-10-1) |
   |---|---|---|
   | teacher sha | `c6eecf8c27133769f05e06419ca471a9e47612876c82ed21d251f78ed1399d25` | **`25fa2201b5dff158c035f38ed172beeb57cd8133fc16e4b628d1d97ac7b46586`** |
   | numbers sha | `c0a6aa6289813cf6902fa3ffa7860e452bf74d909b387058478a9d0dd7f5dc8a` | **`c27f788a644734a04d0ef610a41f5a9a74b5f09025b1eaa20e9337fbf1a9f297`** |
   | student sha | `a8a39744…f2c667c` | **не изменился** |
   | ячеек / ключей | 59 / 97 | **51 / 79** |

   - `data/truth.json` — sha256 `CEC099525DFC5778F6CC649BCA550CD60EB06476D71711E9578C0BC79C26563F`,
     побайтно равен сборке P1-09 (тестеровская `.course-tools/work/p109/tester/build/data/truth.json`).
   - `tests/p1_02_baseline.py`: teacher/number sha новые, student/start/seed без изменений, докстрока
     P1-10-1 (51 ячейка, 4 шага, без T-code, 79 ключей).
   - `reviews/p1-clt-delta-ecom@1.json`: `notebook_sha256` новый, `reviewer` += `; P1-10-1: kit —
     преамбула без комментариев, без T-code, extra_rubrics, без K3` (CRLF).

## Отклонения/вопросы (согласовано lead)

1. **Ячеек 51, а не 52.** §1.3 спеки: K3 занимал 7 ячеек (постановка, критерии, 2 нарратива,
   2 эталона, «Что получилось»), а не 6: 59 − 1 (T-code) − 7 = 51. Lead: «52 — арифметическая описка
   спеки, фактически 51 … зафиксируй в отчёте».
2. **present.md → 5 пунктов**: заменены старые пункты 2–3 двумя новыми из спеки (см. п. 5) —
   lead подтвердил.
3. **K2 arrive**: убрано «для записки K3» → формулировка §4.5.3 (см. п. 5); иначе I4 «нет K3 в
   skeleton.toml» не выполнялся.
4. В `validate.py` вместо `d.get("extra_rubrics")` — `self.doc.get(...)` (в `_blocks` нет `d`).

## Прогоны

- `pytest tests/test_P1_10_kit.py -q` → 10 passed.
- `pytest tests/test_P1_09_teacher.py tests/test_P1_07_teacher.py tests/test_ENV34c_p1.py
  tests/test_P1_05_case.py -q` → 48 passed (после правок STOP_PHRASES/счётчиков, см. выше).
- **Полный целевой набор §11 (после коммита):**
  `pytest tests/test_P1_10_kit.py tests/test_P1_09_tools.py tests/test_P1_05_kit.py tests/test_P1_05_case.py
  tests/test_P1_09_teacher.py tests/test_P1_07_teacher.py tests/test_P1_05_teacher.py tests/test_ENV34c_p1.py
  tests/test_P1_02_kit_seed.py tests/test_P1_02_voice.py tests/test_P1_02_publish.py
  tests/test_AI_core_untouched.py -q --basetemp=.tmp` → **157 passed, 7 failed**.
  Все 7 — две причины в моих же правках: (а) 6 параметризованных `test_i11_p2_p7_build_matches_review_sha`
  — в новой проверке `rubrics.md` я взял `KIT/"skeletons"/case_id` (`p2-checkout-ecom`), а каталоги
  скелетов называются `p2-checkout` → исправлено на `B.load_inputs(...)["skel_dir"]`;
  (б) `test_P1_05_teacher.py::test_rubrics_four_aspects_and_numbers` ждал `len(steps) == 5` → 4 (K3 удалён,
  decide.md — extra_rubrics). После исправления: `pytest ... -k i11_p2_p7_build_matches_review_sha` →
  6 passed; `test_P1_05_teacher.py::test_rubrics_four_aspects_and_numbers` → 1 passed.
  `tests/test_P1_05_teacher.py` добавлен в файлы коммита (правка по смыслу §4 — спека §4.6 разрешает).
- `practice_kit validate practice-kit/skeletons/p1-clt-delta --strict` → OK; `validate --all --strict`
  → 7/7 OK.
- nbconvert `--to html --output-dir .course-tools/work/p110/nbc --output w1 .course-tools/work/p110/w1/practice.ipynb`
  → rc 0; `<details` 4, `<img` 3.
- `python site/build_site.py` → rc 0.

## Файлы коммита

`env/practice.py`; `practice-kit/kit/{build.py, schema.py, validate.py}`;
`practice-kit/skeletons/p1-clt-delta/skeleton.toml`, `…/rubrics/{decide.md, present.md}`,
`…/text/K2.md`; удалены `…/text/K3.md`, `…/solution/K3.py`, `…/check/K3.py`;
`practice-kit/cases/p1-clt-delta-ecom/llm/{templates.toml, blocks.json}`;
`tests/test_P1_10_kit.py` (rename из `test_P1_09_kit.py`), `tests/test_P1_05_kit.py`,
`tests/test_P1_05_case.py`, `tests/test_P1_05_teacher.py`, `tests/test_ENV34c_p1.py`,
`tests/test_P1_07_teacher.py`, `tests/test_P1_09_teacher.py`, `tests/test_P1_02_kit_seed.py`,
`tests/p1_02_baseline.py`; `practice-kit/reviews/p1-clt-delta-ecom@1.json`;
`reports/coder-P1-10-1.md`.

Не входят (волна 2): `solution/K2.py`, `check/K2.py`, `rubrics/present.md`-правки §4.5.3 сделаны,
`K2.n2`, `docs/*`, `README`. `tools.py`, `dgp_prepay.py`, `case.toml`, `assessment.md`, `tickets.toml`,
student-тексты (`text/{I,DATA,TASK,CRIT}.md`), `refs.toml` — не трогались; `P1_DF_RESULT` не менялся.
