# Отчёт кодера: V1 (по спеке с «Ревизией 1»)

Статус в бэклоге: code. Первый заход закончился FAIL: спека считала, что alt нет, а на деле стояла заглушка nbconvert. Ревизия 1 это исправила.

## Подтверждение на реальной сборке
- До правки (HEAD 79f756b): 195 выводов, у 195 alt-заглушка «No description has been provided for this image».
- После правки: 195 выводов, заглушек 0, пустых alt 0. Сборка `mkdocs build` rc=0, `PluginError` нет.
  Alt из заголовка («Рисунок: …») у 53, из абзаца у 142.

## Изменения
- `site/img_alt.py` (новый): `STUB`, `clean_text`, `figure_alts`, `add_alts`, `on_post_page`; верхний уровень только stdlib.
  Регэксп поиска и правило замены по R1-1, R1-2.
- `site/build_site.py`: копия модуля в `OUT/hooks/img_alt.py`, секция `hooks:` после `plugins:` и перед `nav:`.
- `docs/decisions/0030-site-output-alt.md`: ADR.
- `docs/VISUAL-AUDIT.md`: только две строки §4.1 (R1-4).
- `docs/PROGRESS.md`, `IMPROVEMENT-BACKLOG.md` (статус V1 = code).

## Проверки
`pytest tests/test_B17site.py tests/test_Q12.py tests/test_B30.py tests/test_B14a.py tests/test_B14b.py tests/test_B17b.py tests/test_Q10.py -m "not slow"`: 312 passed, 32 deselected. Старые тесты не менялись.

## Не сделано
`tests/test_V1.py` и строка в `tests/README.md` — работа тестера. Полный быстрый набор не гонялся (только перечисленные тесты).

## Круг 2 (Ревизия 2, п. 1–4)
Правки только в `site/img_alt.py`:
- п. 1: абзац-разделитель (`---`, `___`, `***`) непригоден, откат на заголовок.
- п. 2: `\` + небуква снимается (в `_math` и в `clean_text` все оставшиеся `\` удаляются).
- п. 3: после удаления тегов `>` заменяется на «больше», `<` на «меньше».
- п. 4: в первом предложении абзаца меньше 3 букв — откат на заголовок.

Пересборка (build_site + mkdocs build, rc=0): 195 выводов, 0 заглушек, 0 alt с `\`, `<`, `>`, 0 alt с core короче 3 букв.
`pytest tests/test_V1.py -m "not slow"`: 16 passed, 1 failed. Падает INV-3 на l13, ячейка 62 (и ещё одна): проверка «кириллица alt — подстрока абзаца»
не знает о замене `>` на «больше» (п. 3). Это работа тестера (Ревизия 2, п. 5), код не подгонялся.
