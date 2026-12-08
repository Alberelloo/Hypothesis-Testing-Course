ФИКСТУРА — синтетический текст, не запись студента.

Фикстуры модели-аналитика P4 (AI-18): две сдачи `group-fixture-01/02`, выведенные из `fixtures/p4/`; код, решения и
транскрипты выдуманы. Ответы «модели» написаны руками (`build.py`), вызовов моделей и сети нет.

| Путь | Назначение |
|---|---|
| `packages/`, `repos/`, `reports/` | вход батча: пакеты `p4-package`, каталоги сдач, студенческие отчёты грейдера |
| `replay/` | корректные ответы для обеих сдач; у второй 600000 токенов на входе — она дороже `work_usd` |
| `replay-bad-reference/` | `grader_ref` на `reference` (эталонов в студенческом отчёте нет) → `invalid_output` |
| `replay-bad-digit/` | цифра в `rationale` → `invalid_output` |
| `replay-bad-extra/` | лишнее поле `final_grade` → `invalid_output` |
| `providers.toml` | выдуманные цены (не тариф), `provider = "replay"` |

Прогон: `python ai-track/p4/batch.py --packages ai-track/fixtures/p4-analyst/packages --repos .../repos --reports
.../reports --rubric ai-track/cases/p5-group/rubric.toml --bank ai-track/p4/question_bank/p5-group.toml --template
ai-track/p4/prompts/analyst.template.md --providers .../providers.toml --replay-dir .../replay --ledger <вне репо>
--out <вне репо>`.

**Перегенерация.** `request_sha256` в ответах — хеш запроса; любая правка рубрики, банка, шаблона, отчёта или
`ppa_23.value` делает фикстуру устаревшей (`stale_replay`, намеренно). Команда: `python ai-track/fixtures/p4-analyst/build.py`.
