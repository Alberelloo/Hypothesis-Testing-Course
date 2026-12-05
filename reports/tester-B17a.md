# Тест-отчёт B17a

> Отчёт перенесён форманом из финального сообщения тестера.

Вердикт тестера: **SOME_FAIL**. 30 тестов в `tests/test_B17a.py` (28 PASS, 2 FAIL). Оба FAIL — одна и та же причина: в плейбуке и в ячейке лекции 17 ключи записаны как `**Роли совмещаются.**`, а спека требует `**Роли совмещаются**`. Файлы курса, спека и коммиты не менялись. Изменены только новый `tests/test_B17a.py` (untracked) и `tests/README.md` (строка о тесте). Ничего не закоммичено.

## Сводка
- Инвариантов в спеке: 6 (INV-1…INV-6)
- Покрыто тестами: 6 из 6
- Тестов: 30 (быстрые, без `slow`). Прошло / упало: 28 / 2
- Полный прогон `.venv-tests/bin/pytest tests/ -q -m "not slow"`: 2 failed, 1555 passed, 2 skipped, 17 deselected, 391.95 s. Оба падения — тесты B17a.
- Прогон на `B17A_REV=920b25d^`: 17 failed, 13 passed.

## По инвариантам

### INV-1: структура плейбука (R1/R2)
- `test_inv_1_lifecycle_file_structure` — PASS (разделы `##`, шапка и 8 этапов цикла, шапка и 5 ролей, ≥5 пунктов в 5–10)
- `test_inv_1_small_team_keys_exact` — **FAIL**
  - Лог: `AssertionError: нет пункта с ключом **Роли совмещаются**`, `tests/test_B17a.py:277`
  - Факт: в `playbook/lifecycle-and-roles.md` пункты 5–10 записаны как `- **Роли совмещаются.** …`, `- **Ревью всё равно нужно.** …`, `- **Каждый тест дорог.** …`, `- **Без платформы.** …`, `- **Каталог с первого теста.** …`. Точка стоит внутри жирного. Спека: «ключи ровно такие: `**Роли совмещаются**` …».
- `test_inv_1_template_file_structure` — PASS (11 разделов по порядку; в первых 9 «Заполнить» и «Ловушка» со ссылкой; таблица «Исход | Что делаем» с 3 исходами; чек-лист 8 пунктов)

### INV-2: ссылки и темы
- `test_inv_2_d3_links_resolve_in_rev` — PASS (все ссылки ADR 0002 D3 в новых текстах ведут на существующие папки REV)
- `test_inv_2_relative_playbook_links_resolve_in_rev` — PASS (относительные `playbook/…` и имена файлов существуют; отступление кодера учтено)
- `test_inv_2_lifecycle_lesson_sets_match_r1` — PASS (множества занятий по этапам совпадают с таблицей R1)
- `test_inv_2_topics_and_review_checklist` — PASS (чек-лист ⊇ {П1, 04, 05, 07, 09, 17}; «Метрики» — 04 и non-inferiority/«не хуже»; «Анализ» — П1, 05, 09; «Проверки качества данных» — SRM и 02; «Ловушка» в 9 разделах — D3)

### INV-3: лекция 17
- `test_inv_3_cells_0_65_and_metadata_equal_base` — PASS (ячейки 0…65 побайтно равны BASE, метаданные равны)
- `test_inv_3_cells_0_65_equal_parent_per_commit[920b25d]` — PASS
- `test_inv_3_new_cells_structure` — PASS (4 markdown-ячейки; первая начинается с «## Процесс эксперимента: от гипотезы до решения»; по одной ячейке с «### Роли», «### Если тестов 5–10 в квартал», «### Задание после занятия»; таблицы 8 этапов и 5 ролей; ссылки на оба файла плейбука; нет «### Дизайн-документ», «<details», «в разы», «П7»)
- `test_inv_3_small_team_keys_exact` — **FAIL**
  - Лог: `AssertionError: в ячейке 5–10 нет ключа **Роли совмещаются**`, `tests/test_B17a.py:416`
  - Факт: ячейка `b17-small` (индекс 68) содержит те же ключи с точкой внутри жирного.
- `test_inv_3_b07c_green_on_head` — PASS (подпроцесс `pytest tests/test_B07c.py`, код 0)

### INV-4: детекторы и числа
- `test_inv_4_no_guardrail_detectors_in_new_texts` — PASS (R1 и RA+RB по абзацам: 0 срабатываний)
- `test_inv_4_no_old_numbering_in_new_texts` — PASS (детектор B01: 0)
- `test_inv_4_no_forward_refs_without_marker` — PASS (ссылок вперёд на П7 и позже нет)
- `test_inv_4_number_rule_leaves_no_digits` — PASS (после правила чисел цифр не осталось; «5–10» удаляется первой)
- `test_inv_4_forbidden_substrings` — PASS (нет 0.001, 0.0005, «p <», «p<»)
- `test_inv_4_detectors_self_check` — PASS (правило чисел ловит «порог 0.001»; детектор ссылок вперёд ловит «П7» без маркера и молчит с маркером)

### INV-5: README 17 и вариант 5–10
- `test_inv_5_readme_goals_and_overview` — PASS (ровно один пункт «Цели» с «дизайн-документ» и «5–10»; в «Обзор» есть абзац с «плейбук»; на BASE такого пункта не было)
- `test_inv_5_passport_line_unchanged` — PASS (`> **Курс:**` равна BASE)
- `test_inv_5_five_to_ten_in_three_places` — PASS («5–10» в заголовках плейбука, шаблона и ячейки 17)

### INV-6: границы и сборка
- `test_inv_6_task_files_within_allowed_list` — PASS (файлы трёх коммитов в разрешённом списке)
- `test_inv_6_canon_and_course_docs_untouched[hours_canon]` — PASS
- `test_inv_6_canon_and_course_docs_untouched[PLAN]` — PASS
- `test_inv_6_canon_and_course_docs_untouched[README_C1]` — PASS
- `test_inv_6_adr_has_d1_to_d6` — PASS (токены D1…D6 есть; проверка только наличия токенов)
- `test_inv_6_site_builds` — PASS (`site/build_site.py`, код 0)
- `test_inv_6_regression_suites_green[tests/test_B02.py]`, `[tests/test_B04.py]`, `[tests/test_B29.py]` — PASS (подпроцесс, `-m "not slow"`)

## Детектирующая сила (B17A_REV=920b25d^)
- Упали 17 из 30. Большинство падений — `файла … нет на ревизии 920b25d^` (плейбук, ADR 0015), `новых ячеек: 0`, `ячеек 5–10: 0`, `пунктов … в целях: 0`.
- PASS на родителе (13): ячейки 0…65 (равны сами себе), per-commit, B07c, self-check детекторов, паспорт README, разрешённые файлы, канон/PLAN/README курса, сборка сайта, регрессии B02/B04/B29.
- Оговорка: детекторы INV-4 на родителе падают на «файла нет», а не на срабатывании детектора. Реальную детектирующую силу на содержимом доказывают только self-check и прогон на текущем состоянии.

## Непокрытые части
- Смысл содержимого (R1 «Выход — проверяемое условие», «ревьюер не автор», «аналитик не меняет метрики», «досрочная остановка только по правилу»). Спека помечает это как проверяемое ревьюером. Машинно только ключевые слова, которые тесты проверяют.
- Одно предложение в «Обзор» (R4) — тест проверяет только абзац со словом «плейбук».
- Исход «Интервал содержит ноль» в шаблоне записан с заглавной буквы; тест сравнивает без учёта регистра (casefold). Строго по спеке может считаться расхождением.
- «Ссылки на оба файла плейбука» в INV-3 проверены объединением по всем новым ячейкам, а не по каждой. Это соответствует тексту спеки «в новых ячейках».
- ADR 0015 D1–D6: проверяется только наличие токенов.

## Полный лог
- Подробный вывод `pytest tests/test_B17a.py -v -m "not slow"` (отфильтрованный): `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/b17a_v.txt`
- Полный прогон: `.venv-tests/bin/pytest tests/ -q -m "not slow"` → `2 failed, 1555 passed, 2 skipped, 17 deselected in 391.95s`. Оба падения — `test_inv_1_small_team_keys_exact` и `test_inv_3_small_team_keys_exact`.

Файлы: `/root/Hypothesis-Testing-Course/tests/test_B17a.py`, `/root/Hypothesis-Testing-Course/tests/README.md`.