# P1-10-2 — отчёт кодера B2 (волна 2: фигура K2, тексты)

Ветка **`P1-10-2`**, worktree `.course-tools/work/p110-b2`, от `main` `9834af04` (merge `P1-10-1`).
Коммит — `P1-10-2: контент — строка 1 фигуры K2 столбцами с усами, ось не от нуля; K2.n2, present.md, K2.md; baseline, ревью`
(HEAD ветки; отчёт и PNG входят в тот же коммит). Не push.

## Правки

1. `practice-kit/skeletons/p1-clt-delta/solution/K2.py` — блок «Строка 1» заменён на bar chart из §4.4.2:
   столбцы A (`tab:blue`) и B (`tab:orange`, `hatch="//"`, белая кромка) с `bottom=ylim_lo`;
   `errorbar(fmt="none", ecolor="0.2", elinewidth=1.5, capsize=7)`; подписи над верхом уса
   (`%.2f %` / `%.1f ₽`); `panel["hw_max"]`, `panel["ylim"]`, `panel["axis_from_zero"]`, `panel["headline"]`;
   при `axis_from_zero == False` — две линии разрыва `gid="axis-break"` и суффикс
   «(ось не от нуля)» в заголовке панели; `set_xlim(-0.7, 1.7)`. `handles` — первые два теперь
   `Patch(...)` (A; B со штриховкой). Строка 2, `suptitle`, `fig.legend` (ncol=6), `tight_layout`, импорты
   (включая `Line2D`) — без изменений.
2. `practice-kit/skeletons/p1-clt-delta/check/K2.py` — после проверок интервалов строки 1 добавлен
   блок §4.4.4: `hw_max` = наибольшая верхняя полуширина; `ylim_lo = max(0, min lo − k·hw)`,
   `ylim_hi = max hi + k·hw` (k — см. «Отклонение»); `axis_from_zero == (ylo == 0.0)`; при не-нулевой оси —
   `yhi − ylo ≤ 8·hw`, «ось не от нуля» в headline; headline начинается с
   «<метрика>: итог за окно с интервалом».
3. `practice-kit/cases/p1-clt-delta-ecom/llm/templates.toml` — `K2.n2` дословно по §4.5.2 (два столбца,
   усы и подпись, ось не от нуля/разрыв). `K2.n1`, `K2.n3`, `K2.discussion` — не менялись.
   `blocks.json` пересобран `compose p1-clt-delta-ecom --provider template` (22 блока).
4. `text/K2.md`, `rubrics/present.md` — волна 1 уже привела к §4.5.1 / §4.5.3 (сверено с текстом спеки,
   правок не потребовалось).
5. `tests/p1_02_baseline.py` — `CANONICAL_TEACHER_NB_SHA256` новый; докстрока (P1-10-2).
   `practice-kit/reviews/p1-clt-delta-ecom@1.json` — `notebook_sha256` новый; reviewer +=
   «; P1-10-2: контент — столбцы с усами, ось не от нуля, тексты K2».

## Отклонение от §4.4.1 (решение lead)

Спека §4.4.1 предписывала `ylim_lo = lo_all − 2.5·hw`, `ylim_hi = hi_all + 2.0·hw` и одновременно
`check/K2.py` §4.4.4 — `yhi − ylo ≤ 8·hw`. На канонической сборке 5101 у панели конверсии это дало
**8.790·hw** (hw/height = 0.1138 < 1/8) → `BuildError` на `check/K2.py`. По брифу остановился и вернул
числа lead. **Решение lead:** оставить критерий 8·hw, заменить оба отступа на `1.5·hw`.
Применено: `ylim_lo = max(0, lo_all − 1.5·hw_max)`, `ylim_hi = hi_all + 1.5·hw_max`; в `check/K2.py`
формулы и тексты сообщений — `1,5·hw`. Более ничего не менял.

Числа после правки (z_alpha=1.9599639845400536, n_a=19578, n_b=19587):

| сборка | панель | hw_max | ylim | height | height/hw | hw/height | from_zero | ≤8·hw |
|---|---|---|---|---|---|---|---|---|
| 5101 (`w2`) | conv | 0.594233 | (20.704668, 25.036918) | 4.332250 | 7.2905 | 0.1372 | False | ok |
| 5101 (`w2`) | reg | 0.696665 | (53.401867, 57.094232) | 3.692365 | 5.3001 | 0.1887 | False | ok |
| 5101 (`w2`) | aov | 53.552627 | (1618.753162, 1904.279695) | 285.526533 | 5.3317 | 0.1876 | False | ok |
| 5103→5105 (`s5103`) | conv | 0.590840 | (20.893945, 24.692843) | 3.798898 | 6.4297 | 0.1555 | False | ok |
| 5103→5105 (`s5103`) | reg | 0.696948 | (53.514667, 57.044431) | 3.529764 | 5.0646 | 0.1974 | False | ok |
| 5103→5105 (`s5103`) | aov | 55.013516 | (1631.352178, 1918.551632) | 287.199454 | 5.2205 | 0.1916 | False | ok |
| 5104→5105 (`s5104`) | все три | те же, что 5103 (старты 5103 и 5104 сошлись к сиду 5105) | | | | | False | ok |

Сборки `s5103`/`s5104` прошли `check/K2.py` целиком (`manifest.checks.K2 == true`); на всех трёх
панелях `axis_from_zero == False`.

## Результаты

- canonical `w2`: **51 ячейка, 79 чисел, сид 5101**.
- teacher sha: `25fa2201…` → **`0a6bae4c9326cd4ff932b97e46da84f982b3a63b667d174be621caeba0f96f72`**.
- numbers sha: **`c27f788a644734a04d0ef610a41f5a9a74b5f09025b1eaa20e9337fbf1a9f297`** — не изменился.
- student sha: `a8a39744…` — не изменился; `truth.json` sha `cec09952…` — прежний.
- `validate --strict` — 0 ошибок, 0 предупреждений.
- nbconvert (`nbc/w2.html`): `<img` 3 (L1, K1, K2), `<details` 4 (у каждого `<table>` 4 строки тела),
  `<table` 17, `<pre>` без `<span>` — 0 (все 18 — исходники кода), `$` 54, `\(` 1.
- `site/build_site.py` — rc 0.
- pytest §11, строка 1: `test_P1_10_kit.py test_P1_09_tools.py test_P1_05_kit.py test_P1_05_case.py` →
  **43 passed in 197.18s**.
- pytest §11, строка 2: 8 файлов → **120 passed, 1 failed in 685.91s**; failed — только
  `test_P1_02_kit_seed.py::test_seed_override_free_start_cli` на грязном дереве (требует пустой
  `git status -- practice-kit/cases`). После коммита тот же тест отдельно — 1 passed in 25.39s.
  Подробный лог прогонов — `reports/coder-P1-10-2.log`.
- Временные `pt_a`/`pt_b` (basetemp через subst `X:` на worktree) удалены; `subst X:` снят.

## Доп. правка по ревью PNG (lead) и визуальная картинка

После первого PNG lead отметил: длинные заголовки панелей налезали друг на друга (строка 1 с суффиксом
«(ось не от нуля)»), в строке 2 даты «19.09»/«20.09» сливались. Исправлено в той же ветке (amend):
- строка 1: `headline = title + ": итог за окно с интервалом\n(ось не от нуля)"` (при `axis_from_zero`
  — прежний однострочный `title + ": итог за окно с интервалом"`), `panel["headline"]` хранит `\n`;
  `check/K2.py` (`"ось не от нуля" in p["headline"]`, `startswith(title + ": итог за окно с интервалом")`)
  остаётся зелёным без правки;
- строка 2: `row["title"] + ": к концу окна\n" + verdict`;
- тики дат строки 2 — каждый 2-й день: `shown_labels = [lab if i % 2 == 0 else "" for i, lab in enumerate(tick_labels)]`
  (07.09, 09.09, … 19.09; без принудительного 20.09);
- `reports/coder-P1-10-2-k2.png` переснят (175036 байт), заголовки в 2 строки не пересекаются,
  тики читаются. Столбцы/усы/подписи/штриховка/разрыв — как раньше.
- teacher sha после этой правки: **`0a6bae4c9326cd4ff932b97e46da84f982b3a63b667d174be621caeba0f96f72`**
  (numbers sha не изменился — `c27f788a…`); baseline/review обновлены.
