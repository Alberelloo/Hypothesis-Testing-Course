# PF-6-4 — отчёт кодера C (тесты П6, baseline, сайт, документация; продолжение после b1)

Ветка **PF-6-4**, worktree `.course-tools/work/pf64` от `main` `e362fe31`. Ветка содержит два коммита:
`673409d3` (b1: baseline + P6 в PF_common) и второй, закрывающий (этот отчёт, новые тесты, соседи, docs).
Не push.

## Сделано в этой части

- **`tests/test_P6_case.py`** — новый: case ↔ skeleton (`p6-cluster-ecom`/`p6-cluster`, schema/4,
  checks_mode=build, seed 8296, 20 tools, extra_rubrics decide, lectures 12, ticket_order
  review-then-ticket); 4 requires (srm_ok/base_rate/guard_rate/primary_missed); needs ⊆ domains;
  fmt-условия alpha/power; numbers.json — 164 ключа (145 output + 16 condition + 3 constant), condition
  fmt, константы 0/1/2; канон truth/вердикта (n_a 12530, n_b 12590, x_a 971, x_b 1041, decision hold,
  verdict_user не значим, verdict_naive значим, p_perm ≥ .05, ni_verdict «неухудшение не доказано»);
  case context/params/data/[plan] fields/seed_select; tickets: 11 тем × 30 карточек p6-01…p6-30;
  student data без truth; student 8 ячеек.
- **`tests/test_P6_teacher.py`** — новый, I1–I14 по §8.1: FORMULA_BLOCKS (8 блоков, 9 refs, 35 refs.toml),
  4 сводки «Что получилось» (90–140 слов, токены, backtick/$/√), числа = truth, 4 шага L1→A1→K1→K2,
  53 ячейки (34 md/19 code), артефакты 12 html display_data / 1 PNG / 4 stream / checks ok, хвост
  `rubrics/decide.md` (5 рубрик, 4 аспекта, нет K3 в markdown), preamble cells[4] (role tool, 20
  tools в порядке skeleton: format_number_p6, publish_p6, cluster_summary, perm_pvalue, perm_ci_inversion
  и др., без beta/decide_by_plan), student не содержит truth, 164 ключа kinds 145/16/3 и truth sha,
  student 8 ячеек + sha из manifest, nbconvert (17 `<table>`, 1 `<img>`, 4 `<details>`, без
  solution/-check/truth-контента), manifest sha notebooks/numbers/student = baseline/review,
  rubrics 5 секций, стоп-фразы, платформенная устойчивость (нет `{:.Ne/.Ng}`, нет длинных float в
  html/stream), `test_i14_no_minus_zero` (numbers text, html, stream, markdown; в т.ч. на свободном
  сиде 4257 в `test_seed_free_build_matches`), `test_p6_local_formatter` (в solution нет вызовов
  общего format_number/publish; в preamble есть def format_number_p6/publish_p6), seed-free 4257.
- **`tests/test_P6_stats.py`** — новый, S1–S12 + `test_figure_invariants`: S1 очистка/кластеры; S2
  SRM по плановому share_b (χ²/erfc) для пользователей и сессий; S3 структура кластеров и CV; S4
  ICC/DE (equal/unequal, empirical); S5 план перестановок (R=2000, seed=12, MCSE, p_min, tol=3·MCSE);
  S6–S8 уровни FPR (наивный > alpha+3MCSE, agg/cr1 держат, natural консервативен); S9 оценки,
  SE/CI, DE, план (24416/12208/8853/20353/14759, MDE); S10 перестановочный тест (n_extreme 253,
  p_perm=(n+1)/(R+1), CI/widths); S11 guard/decision (g=368, ni upper, hold, report_rows=4); S12
  фигура (rows=1, cols=panels=points=3, zero_covered=2; в исходнике K2 axvspan/axvline/legend/
  stamp-assumption).
- **`tests/test_PF_common.py`** — P6 уже добавлен в b1 (`Expect` steps/types/tools 20/numbers 164/
  student/truth sha/figure 1/html_tables 17/stream_outputs 4); проверено — 60 passed.

## Прогоны (PYTHONUTF8=1, из worktree)

- `tests/test_P6_case.py tests/test_P6_teacher.py tests/test_P6_stats.py -q` → **40 passed**.
- `tests/test_PF_common.py -q` → **60 passed**.
- `python site/build_site.py` → **OK** (`lessons: 24`, `playbook pages: 5`, `bank pages: 9`,
  `env: lessons 24, slides 501`).
- Полный прогон не запускался (тайм-бокс).

## Документация

- `docs/PROGRESS.md` — запись PF-6-1…PF-6-4 (факты канона 53/164/8296, sha, тесты).
- `specs/PF-PLAN.md` — строка PF-6 → **done** (2027-01-02).
- `docs/HANDOFF.md` — блок PF-6: p6-cluster /4, 4 шага, 53 ячейки/164 числа, тесты и коммиты.
- `docs/NUMBERING.md` — П6 → `p6-cluster` / `p6-cluster-ecom`, /4, 4 шага, 159 публикуемых ключей.
- `IMPROVEMENT-BACKLOG.md` — PF-6 → done и отдельный пункт «Минус-ноль в реестрах П3–П5: общий
  `format_number` с `fixed` + переписывание baseline/review/Expect П3–П5 и
  `test_P5_teacher::test_i7_preamble_typed_tools` — отдельная задача, вне PF-6 (§11, п. 21)».
- `1. Дизайн и анализ экспериментов/bank/index.md` — П6 — новая /4-практика (p6-cluster, 4 шага,
  164 числа, 159 публикуемых ключей).
- `reports/coder-PF-6-4.md` — этот отчёт.

## Не трогал

Исторические ADR, `reports/` (кроме нового отчёта), `ai-track/`, `voice/pipelines/voice-p5-cluster/`,
`tests/test_B13_P6.py` (legacy-семинар), baseline-тесты П2–П5, `tests/test_P1_09_tools.py`
(общий format_number без правок), `tests/test_PF_5_tools.py`/`test_P5_teacher` (правки PF-6-1).
