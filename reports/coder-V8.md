# Отчёт кодера V8

- Лекция 15, `gen030`: одна строка `ax.legend(loc='upper left')` -> `ax.legend(loc='lower right')`; `outputs` остались `[]`.
- `gen031`: перенесён только `image/png` из перевыполнения (indent 1, round-trip выполнен; `text/plain` `<Figure size 950x420 with 1 Axes>` как в BASE).
- Протокол V7: алиас Arial -> `/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf`, backend=None, копия в scratch.
- Расхождения текстовых выводов: ровно `gen012` (виджет interact, `[]` на BASE) и `gen018` (дрейф numpy: CI нижн. 0.0141 -> 0.0140). Приняты решением формана (specs/V8.md), в репозитории не менялись.
- Новая картинка: легенда внизу справа, пересечения с 0.8 (обе кривые) не закрыты.
- Не-slow тесты с «15. Interleaving» (test_B01, test_B14b): зелёные. LATER_EDITS не потребовался.
- Не проверено: крайние σ_B слайдера, slow-набор; PROGRESS не правился (по указанию формана); `tests/test_V8.py` не создавался.
