# PF-2-2 — отчёт кодера: каркас p2-checkout /4, тексты кейса, canonical 2038

Спека `specs/P2-01.md` v1.0 с фиксом I12 `273b70f8` (I12: `L1.n1–n5`, `A1.n4`, `K1.n4–n5`,
`K2.n1–n3`, `<ш>.discussion` = §6). Ветка **PF-2-2**, worktree `.course-tools/work/pf22`.
Ветка создана от `72ca823a`, затем `git merge --ff-only main` → `273b70f8` (до коммита). Не push.

## Что сделано

- `practice-kit/skeletons/p2-checkout/**` переписан с `/2` на `/4` дословно по §3–§9.1:
  - `skeleton.toml` (§4.0, 5 case-шагов D1→L1→A1→K1→K2: design, data-prep, validate, estimate, present;
    `tools` = 7 имён, `extra_rubrics = ["rubrics/decide.md"]`, `context_blocks` 26 ключей = I + 20 n + 5 discussion);
  - `text/{I,DATA,TASK,CRIT,D1,L1,A1,K1,K2}.md` (9), `rubrics/{design,data-prep,validate,estimate,present,decide}.md` (6),
    `solution/{D1,L1,A1,K1,K2}.py` (5), `check/{D1,L1,A1,K1,K2}.py` (5), `tickets.toml`, `assessment.md` — 28 файлов.
  - legacy-файлы `/2` (`text/K1.md…`, `K3`, `V1`, `M-roles`, `T-*`, `W`, `S`; старые `solution/`, `check/`, `rubrics/`)
    удалены.
- `practice-kit/cases/p2-checkout-ecom/llm/templates.toml`: блок `I` + 20 нарративов `n<k>` (§4) + 5 `<ш>.discussion`
  = 26 блоков. `discussion` = сводка §6 без строки `## Что получилось — …` (build сам ставит `### Что получилось`);
  §4.x.discussion не используются. Все 11 `{{ref.*}}` на месте (peeking — K1.n5, graphical-recipes — K2.n3 и др.).
  `llm/blocks.json` — только вывод `compose` (26 блоков).
- `practice-kit/cases/p2-checkout-ecom/case.toml`: только `seed = 2038` и комментарий строки сида (`требует каркаса /4`).
- `practice-kit/reviews/p2-checkout-ecom@1.json`: `notebook_sha256` = новый teacher sha, в `reviewer` дописано
  «PF-2-2: каркас p2-checkout /4 — пять шагов, тексты, canonical seed 2038».
- `practice-kit/kit/build.py` — две одобренные lead правки (отклонения, см. ниже):
  1. `check_markdown`: `scan = TABLE_LINK_RX.sub("] ", text)` вместо `LINK_TARGET_RX.sub("]", text)` — в numeric-скане
     маскируется весь markdown-ссылочный текст, как уже делают `validate.py`/`enrich`;
  2. `_canonical_options`: `warnings.simplefilter("ignore")` перед `yield` внутри `catch_warnings` — warning'и не
     попадают в outputs.
- `reports/coder-PF-2-2.md` — этот отчёт.

## Каноническая сборка

`python -m practice_kit build --case p2-checkout-ecom --out .course-tools/work/pf-2-2/w1 --reviewer "…"` → OK,
**60 ячеек, 83 числа, сид 2038** (`seed_search`: 2038 принят с первой попытки).

| артефакт | sha256 |
|---|---|
| teacher `practice.ipynb` | `41cd6a780e8b59a2f84821c4c9a46a9b07393db1e68825013d08d511150fb102` |
| `numbers.json` | `587f8c36d6bab7e431f636fb407e3e90aab0fa80ee5d39c37a7c9493bcbe527e` |
| student `student/practice.ipynb` | `0b44d58695bbf6d8ed44c91644f2221f73e663c2820d429b1815643ea0d074c8` |
| `data/truth.json` | `2b16333f9c401d65e025f19cfeef54a0a4beca33cb1fe9d1c8133fa7c63138f5` (байт-в-байт прежний) |

- `manifest.checks`: D1, L1, A1, K1, K2 — все `ok: true` (имена: plan_table_complete, volume_by_tool,
  split_and_duration / counts_consistent, one_row_per_user, orders_match_log / srm_ok, base_rate_checked,
  normal_conditions, mde_share_consistent / counts_match_key, primary_matches_key, guardrail_matches_key,
  secondary_matches_key, decision_matches_key, daily_table_consistent / table_matches_key,
  figure_metric_distributions, effect_band_drawn).
- HTML-таблиц 9, фигур/PNG 1, warnings/stream в outputs нет, `<details>` 5; student — 8 ячеек.
- Сводки «Что получилось» после подстановок: D1 125 слов, L1 119, A1 116, K1 120, K2 120; в каждой 7 предложений,
  максимум слов в предложении 21/25/28/29/22, чисел в предложении ≤ 4.
- П1 не изменился: сборка 51 ячейка, 79 чисел, сид 5101; teacher sha `0a6bae4c9326cd4ff932b97e46da84f982b3a63b667d174be621caeba0f96f72`,
  numbers sha `c27f788a644734a04d0ef610a41f5a9a74b5f09025b1eaa20e9337fbf1a9f297` — как в baseline.

## Проверки

- `python -m practice_kit validate practice-kit/skeletons/p2-checkout --strict` → OK, ошибок 0, предупреждений 0.
- `python -m practice_kit compose p2-checkout-ecom --provider template` → OK, 26 блоков.
- `python site/build_site.py` → rc 0.
- `python -m nbconvert --to html --stdout …w1/practice.ipynb` → rc 0; `<img>` 1, `<details>` 5.
- `pytest tests/test_P1_05_kit.py::test_i11_p2_p7_build_matches_review_sha tests/test_PF_2_tools.py tests/test_PF_00_kit.py -q`
  → **16 passed, 1 failed**: `test_i11_p2_p7_build_matches_review_sha[p2-checkout-ecom]` проходит sha-проверки
  (review = manifest = собранная тетрадь = `41cd6a78…`), но падает на старой формуле `rubrics.md`:
  ожидает «у П2–П7 extra_rubrics нет», а у `/4`-П2 теперь `rubrics/decide.md`. Это сосед из §10.4
  (его правят PF-2-3/PF-2-4), в PF-2-2 не трогал. P3–P7 I11 — 5 passed.
- `tests/p2_02_baseline.py` по спеке §10.3 — волна PF-2-3 (в main его ещё нет), здесь не создавался; фактические
  константы для него — в таблице выше.

## Отклонения / решения lead

1. **`build.check_markdown` — маскировать markdown-ссылки целиком (lead подтвердил).** Без этого build падал:
   `cell-011: число '40' (строка 3) вне реестра чисел и allowed_constants` — в D1.n3 текст ссылки
   `[Часть 1. MDE и длительность на своих данных (≈40 мин)]` — это дословный заголовок лекции 06
   (`refs.mde-duration`), а проверка чисел видела «40». `validate.py`/`enrich` ссылки уже маскируют.
   Правка только валидационная; тексты не менялись; sha П1 и П2–П7 сверены тестом I11 (p3–p7 passed).
2. **`_canonical_options`: warnings ignore (lead подтвердил).** Дословный `solution/D1.py` (part 3,
   `volume_table.loc[len(volume_table)] = {...строки...}`) в pandas 3.1.1 печатает в stderr 3× `Pandas4Warning`.
   В CLI warning попадал в outputs как stream stderr → teacher sha `3d85da01…`, под pytest warning перехватывался
   → sha `41cd6a78…`. С `warnings.simplefilter("ignore")` CLI и pytest дают один и тот же sha `41cd6a78…`,
   warning'ов в outputs нет; П1 sha не изменился.
3. **Рассинхрон I12 в P2-01 v1.0 (72ca823a)** — остановился и вернул lead: в solution частей `# %%` было больше,
   чем n-блоков (L1 5 vs n1–n4, A1 4 vs n1–n3, K1 5 vs n1–n4, K2 3 vs n1–n2). Lead выпустил `273b70f8`:
   добавлены L1.n1–n5, A1.n4, K1.n4 (переписан)+K1.n5, K2.n1/n2 (переписаны)+K2.n3, `context_blocks` дополнен;
   все solution/check/text/rubrics/skeleton переизвлечены из обновлённой спеки дословно (код не редактировался).
4. **§6 вместо §4.discussion** — по выбору lead B: `<ш>.discussion` = §6-сводка без H2; короткие §4-`discussion`
   удалены как черновики. Refs не потеряны: `peeking` — K1.n5, `graphical-recipes` — K2.n3 (проверено: 11 из 11
   `{{ref.*}}` в templates); §6-тексты не изменялись.
5. Вне волны: `tests/test_P1_05_kit.py` I11-тест по P2 (старая формула `rubrics.md` без `extra_rubrics`), а также
   остальные соседи §10.4 (`test_ENV08/34a/34b/55/65`, `test_P1_07/10_kit`, `test_P1_10_teacher`, `test_PF_00_kit` —
   ожидаемая копия p2 `/2`) не правились — это PF-2-3/PF-2-4 по спеке. Полный `pytest tests -q -x` не гонялся.
