# P1-04-4 — голосовые тексты и критерии П1 под новый кейс (В-1)

**Роль:** кодер C (DeepSeek Flash). **Спека:** `specs/P1-04.md` — D8, §9 В-1 (решение lead: полный объём).
**Бриф:** `reports-local/p1-04-briefs-step3.md`. **Вход:** `dca38d16` (P1-04-3), main. **Скиллы:** `lecture-authoring`, `stats-review`.
**Коммит:** `P1-04-4: голосовые тексты под новый кейс П1` (формулировка lead). Не push.

## Что сделано

Каталог `docs/design/voice-defense/pipelines/voice-p1-cpt-delta/`:

| Файл | Строки | Что |
|---|---|---|
| `texts-assignment.md` | 8 | «Контекст» — новый кейс (маркетплейс, две метрики плана, `plan.json`) |
| | 12–16 | «Что нужно сделать» — 5 пунктов **дословно** из `practice-kit/skeletons/p1-clt-delta/text/TASK.md` (строки 5–9) |
| | 19 | «Что загрузить»: добавлено «, записка приложена» |
| | 31 | «Что будет на голосовой защите» — новые темы |
| `criteria-verifier.md` | 9–12 | 4 строки таблицы (0/1/2) под новый кейс: подход/условия/артефакт/решение; имена строк прежние, таблица 4 колонки × 4 строки |
| `role-voice.md` | 10, 14 | фокус и список тем |
| | 18–24 | план вопросов — 7 вопросов по новому кейсу |
| `criteria-voice.md` | 10–12 | темы «План и MDE», «Эффекты и интервалы», «Записка и решение» (строка 9 «Единица анализа и очистка» — без изменений, по брифу) |
| `role-verifier.md` | 10 | фраза «…понимает условия применимости интервалов и может связать эффект с бизнес-решением по правилу плана.» |
| `README.md` | 19 | список тем голосовой защиты |
| `pipeline.json` | — | синхронизация: `case.dialog_model.role_prompt` = `role-voice.md`; `case.verifier_model.role_prompt` = `role-verifier.md`; `case.verifier_model.criteria[0..3].descriptions["0"/"1"/"2"]` = ячейки `criteria-verifier.md`; `case.pipeline.assignment_text` = `texts-assignment.md` (все — побайтно, md без завершающего `\n`) |

Не менялись: id практике/пайплайна, легаси-название «П1 «ЦПТ. Дельта метод. Построение оценок и доверительных интервалов»», билетная стадия (`ticket.*`, `role-voice-ticket.md`, `texts-assignment-ticket.md`), `consent_text`, `processing_text`, `allowed_file_types`, `max_turns`, `max_duration_s`, `id`/`label`/`levels` критериев.

## Проверки

- **Round-trip json.** До правок: `json.loads(raw)` → `json.dumps(doc, ensure_ascii=False, indent=2) + "\n"` == `raw` побайтно (True). После правок — те же параметры сериализации; изменились ровно 15 путей-значений:
  `case.dialog_model.role_prompt`, `case.verifier_model.role_prompt`,
  `case.verifier_model.criteria[0..3].descriptions.0/1/2` (12), `case.pipeline.assignment_text`.
  `ticket.*` целиком равен прежнему; `consent_text`/`processing_text` равны прежним; `id`, `label`, `levels` критериев — прежние. Скрипт: `reports-local/p1-04-sync-pipeline.py` (вне коммита).
- **md ↔ json (F1-I7).** `role_prompt` dialog/verifier, `assignment_text`, все 4×3 ячеек критериев, labels — True.
- **TASK дословно.** 5 пунктов «Что нужно сделать» == строки 5–9 `TASK.md` посимвольно (5/5 True).
- **CJK.** Регекс `[\u4e00-\u9fff]` по 6 md и `pipeline.json` → 0 в каждом.
- **Старые термины.** В 6 md нет «тяжёл…», «кластерн…», «бутстреп», «библиотек», «линеаризац…», «MCSE», «перцентил…», чисел 1200/14/30/0.02. «покрыти» осталось только в неизменённых «Минимальное покрытие»/«покрыты обязательные темы» `criteria-voice.md`; «бутстреп» в `pipeline.json` — только в `ticket.dialog_model.role_prompt` (билетная стадия, не трогал).
- **pytest** `tests/test_P1_02_voice.py tests/test_P1_02_contracts.py -m "not slow" -q` → **51 passed in 7.57s**.
- Дополнительно: `tests/test_P1_04_case.py tests/test_P1_04_lecture.py tests/test_P1_04_plan.py -m "not slow" -q` → 25 passed in 11.85s (регрессия не задела).

## Расхождения с брифом / спекой

1. **Пять пунктов задания.** Бриф §2.1 пересказывает их сжато; финальный `TASK.md` формулирует иначе (например, «удалите точные дубли строк», «сделайте вывод, хватает ли объёма», «(лекция `02`, блок «Дельта-метод»)», «по обеим метрикам — так, чтобы понял заказчик»). По указанию lead взяты дословно из `TASK.md` (строки 5–9), не из брифа и не из Приложения B спеки.
2. **Бэктики у лекции.** Приложение B спеки: «(лекция 02, блок „Дельта-метод“)»; финальный `TASK.md`: «(лекция `02`, блок «Дельта-метод»)». Взято из `TASK.md` (с бэктиками).
3. **`criteria-voice.md` в `pipeline.json` не встроен.** Бриф §2.7 называет «темы голосового агента ← criteria-voice.md», но в `pipeline.json` нет поля для тем голосового агента (ни одной фразы из `criteria-voice.md` в json нет; в `case` только `dialog_model.role_prompt`, `verifier_model.role_prompt`, `verifier_model.criteria`, `pipeline.assignment_text`). `criteria-voice.md` обновлён только как md; синхронизировать для него нечего. Остальные встроенные тексты синхронизированы.
4. **Сообщение коммита.** Использована формулировка lead: `P1-04-4: голосовые тексты под новый кейс П1` (в спеке §10 вариант длиннее — с «критерии и синхронизация pipeline.json П1 … (В-1)»).
5. **Формулировки шагов `skeleton.toml`** (`[block.step] question`) сверены с новыми критериями/темами — согласованы; в md пайплайна они не вставлялись (в брифе §2 лежат точные тексты).
