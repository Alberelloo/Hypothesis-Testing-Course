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
