> Отчёт перенесён форманом из текстового ответа тестера (тестеру запрещено писать файлы отчётов). Последний круг сверху, предыдущие ниже `---`.

# Тест-отчёт Q12

## Сводка
- Инвариантов в спеке: 8 (INV-1, INV-2а, INV-2б, INV-3, INV-4, INV-5, Q-INV-B, Q-INV-D). Q-INV-C входит в INV-4. Q-INV-A напрямую не покрыт.
- Покрыто тестами: 7 из 8. Q-INV-A покрыт только косвенно (см. «Непокрытые»).
- Тестов в файле: 24. Прошло 23, упало 0, skip 1 (`test_inv_5_full_not_slow_suite_green`, по решению формана не запускается без `Q12_FULL=1`).
- Вердикт тестера: ALL_PASS по запущенным тестам. INV-5 полностью не подтверждён из-за skip.
- Файлы: `/root/Hypothesis-Testing-Course/tests/test_Q12.py` (новый), `/root/Hypothesis-Testing-Course/tests/README.md` (одна строка в «Что уже есть», по вашему запросу). Коммитов нет, файлы курса не менялись.
- BASE = `d078de7` (6577a51^), REV = `6577a51` (последний коммит «Q12:»). Сборки REV и BASE идут в worktree через `exec_helpers.build_site`. Worktree удалены, `git worktree list` показывает только основное дерево.

## По инвариантам

### INV-1 (крит. 1): ссылка «Исходник на GitHub» в ячейке 0
- Тесты:
  - `test_inv_1_rev_source_link_in_cell0_points_to_lesson_folder`: PASS
  - `test_inv_1_rev_practice_order_colab_then_separator_then_source`: PASS
  - `test_inv_1_rev_no_marker_in_build`: PASS
  - `test_inv_1_detector_base_every_page_points_to_self` (детектор на BASE): PASS
- Ключевые строки лога:
  - `страниц Курса I: 22 (папок занятий Курса I: 22); всего страниц docs/course-*/: 29`
  - `семинаров проверено: 5`
  - `файлов сборки проверено: 50`
  - `цели ячейки 0 на BASE: ['./']`
- Детектор на BASE: цель `./` у 29 из 29 страниц. Тест утверждает именно это, значит он различает BASE и REV.

### INV-2а (крит. 2): локальные картинки разрешаются, файлы побайтно равны
- Тесты:
  - `test_inv_2a_rev_every_local_image_of_site_resolves_to_existing_file`: PASS
  - `test_inv_2a_rev_l10_has_exactly_four_images_and_no_make_figures`: PASS
  - `test_inv_2a_rev_src_not_rewritten_in_built_notebook`: PASS
  - `test_inv_2a_detector_base_four_images_unresolved` (детектор на BASE): PASS
- Ключевые строки лога:
  - `локальных картинок проверено: 4: [('l10.ipynb', 34, 'assets/l10_init.png'), …]`
  - `docs/course-1/l10/assets: ['assets/l10_conv.png', 'assets/l10_init.png', 'assets/l10_recursion.gif', 'assets/l10_trunc.png']`
  - `BASE: локальных картинок 4, не разрешаются 4`
- Детектор на BASE: все 4 картинки не разрешаются. Тест утверждает именно это.

### INV-2б (крит. 2, slow): `<img src>` на собранном сайте разрешаются
- Тест: `test_inv_2b_rev_rendered_img_src_resolve_in_mkdocs_output`: PASS
- Ключевая строка лога: `<img src> проверено: 4: [('course-1/l10/index.html', 'assets/l10_init.png'), …]`, битых 0.
- mkdocs 1.6.1 из `.venv-site`.

### INV-3 (крит. 3): исполняемость сборки и mkdocs
- Тесты:
  - `test_inv_3_rev_build_exit0_29_lessons_no_course1_image_warning`: PASS
  - `test_inv_3_mkdocs_build_exit0_no_contains_a_link_warning` (slow): PASS
- Ключевые строки лога:
  - `stdout: 'lessons: 29\nplaybook pages: 5\nbank pages: 7'`
  - `WARNING image not found для course-2 (информ.): 0`
  - mkdocs: 77 строк лога, «WARNING» + «contains a link»: 0

### INV-4 (крит. 4, Q-INV-C): подпись к gif в ячейке `6_EN73xFVmBi`
- Тесты:
  - `test_inv_4_rev_paragraph_verbatim_in_cell_10`: PASS
  - `test_inv_4_rev_t_in_paragraph_equal_make_figures_T`: PASS
  - `test_inv_4_rev_cell10_source_differs_from_base_only_by_paragraph`: PASS
  - `test_inv_4_rev_other_cells_and_outputs_identical_to_base`: PASS
  - `test_inv_4_rev_lecture10_numstat_only_two_added_lines`: PASS
  - `test_inv_4_detector_base_paragraph_absent` (детектор на BASE): PASS
- Ключевые строки лога:
  - `вхождений абзаца: 1`
  - `T из make_figures.py: [0.3, 0.5, 0.7, 0.85, 1.0]; t из абзаца: [0.3, 0.5, 0.7, 0.85, 1.0]; len(T) = 5`
  - `ячеек: 70; отличаются вне 6_EN73xFVmBi: []`
  - `numstat: '2\t0\t1. Дизайн и анализ экспериментов/10. Futility-анализ/lecture.ipynb'`
- Детектор на BASE: абзаца в ячейке нет.
- Массы «1,00 → … → 0,21» тестом не проверяются, по спеке.

### INV-5 (крит. 5, slow): регрессия
- Тесты:
  - `test_inv_5_b30_not_slow_green`: PASS (`93 passed, 9 deselected`)
  - `test_inv_5_b01_inv9_green`: PASS (`3 passed`)
  - `test_inv_5_b05_not_slow_green`: PASS (`17 passed, 2 deselected`)
  - `test_inv_5_full_not_slow_suite_green`: SKIPPED. Без `Q12_FULL=1` полный набор не запускается. Пункт спеки не подтверждён.

### Q-INV-B (границы коммитов)
- Тест: `test_qinvb_q12_commit_files_within_whitelist`: PASS
- Файлы коммитов «Q12:»: `lecture.ipynb` лекции 10, `IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md`, `docs/decisions/0016-site-link-scheme.md`, `reports/coder-Q12.md`, `site/build_site.py`.
- Список включает `reports/*Q12*` и `specs/Q12.md` по решению формана (спека и отчёты коммитятся с задачей). Закрывающий коммит добавит `specs/Q12.md` и отчёты, для этого список уже подготовлен.

### Q-INV-D (ядро не тронуто)
- Тест: `test_qinvd_q12_only_lecture10_notebook_changed`: PASS
- Ноутбуки, изменённые Q12: только лекция 10.

### ADR 0016, раздел «R4 (Q12)» (доп. проверка по плану п.4)
- Тест: `test_adr_0016_rev_has_r4_q12_section`: PASS, раздел 13 строк, содержит маркер и `copy_images`.

## Прогоны вне test_Q12 (поимённо, по одному)
- `test_B01.py -m "not slow"`: 420 passed, 2 skipped (skip из-за условий файлов, не связан с Q12)
- `test_B03.py`: 20 passed
- `test_B17site.py -m "not slow"`: 37 passed, 2 deselected
- `test_B30.py -m "not slow"`: 93 passed, 9 deselected
- `test_Q10.py -m "not slow"`: 20 passed, 11 deselected (проверка INV-3 Q10 по `tests/*.py` тоже зелёная)

Полный набор `pytest -m "not slow" tests/` не запускался по вашему запросу.

## Ход работы
- Первый прогон: 2 падения (`test_inv_1_rev_source_link…`, `test_inv_1_detector_base…`). Причина в моём тесте: я ожидал 29 страниц только в Курсе I. По спеке «29» относится ко всем `docs/course-*/*.ipynb` (Курс I 22 + Курс II 7). Ожидание исправлено, дефекта курса нет. Детектор переименован в `test_inv_1_detector_base_every_page_points_to_self`.
- Итоговый non-slow прогон после исправления: 18 passed.

## Непокрытые инварианты
- INV-5, полный набор `pytest -m "not slow" tests/`: skip. Нужен прогон `Q12_FULL=1 .venv-tests/bin/pytest tests/test_Q12.py -m slow -k full_not_slow`. Тест сам исключает `test_Q12.py` из набора.
- INV-5, B05: взят `-m "not slow"`, а спека говорит «tests/test_B05.py». Slow-часть B05 (исполнение ноутбука, INV-6) не прогонялась.
- Q-INV-A (часы не меняются): прямого теста нет. Косвенно: `README.md`, `PLAN.md` и `hours_canon.py` не входят в белый список (Q-INV-B). Нужен отдельный тест на часы и паспорта.
- Спека, критерий 3: `python site/build_site.py` в корне репозитория не запускал. Тесты собирают то же дерево в worktree REV через тот же скрипт, в `ROOT/site_build` тесты не пишут.
- Массы «1,00 → 0,97 → 0,76 → 0,43 → 0,21» не сверены, по спеке.
- Картинки Курса II не проверяются, в спеке они вне границ.
- Один раз использовал `pgrep -f` для проверки статуса процесса. Ожидание шло по PID.

## Логи
Каталог: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/q12t/`
- `q12_fast.log` (non-slow, итоговый), `q12_slow.log` (slow)
- `B01_notslow.log`, `B03.log`, `B17site_notslow.log`, `B30_notslow.log`, `Q10_notslow.log`
- `chain_status.txt` (коды возврата: все 0)
