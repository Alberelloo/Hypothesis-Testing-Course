> **Отменено ADR 0061** (P1-06: презентационный слой удалён).

# VIS-17 · Плотные фигуры при кегле 13,0 (l06-design-plane, l10-recursion-steps ×3, l16 b10d-estimate) и контраст аннотаций на плашках (тёмная тема, l17)

**Статус:** todo (на реализацию; зависит от VIS-16 — закрыт; VIS-18 идёт параллельно).
**Трудоёмкость:** M (правка 8 фигурных ячеек + перевыгонка 4 занятий; без перевыгонки 24).
**База фактов:** коммит `f4a19f6` (HEAD на старте VIS-17; закрытие VIS-20). На момент написания спеки HEAD = `c53950a`
(коммит спеки VIS-18; кода курса не менял). В рабочем дереве VIS-18 уже идёт (`tests/_facts.py`,
`tests/allowlist_registry.py` — untracked; `tests/test_ENV01.py` изменён) — **эти файлы не трогать, не откатывать и не
коммитить в VIS-17**. Все числа ниже проверены на `f4a19f6`/текущем дереве чтением файлов и локальным расчётом
(хост-питон 3.13, matplotlib 3.10.7 — оценки; точные значения — из Docker-перевыгонки).

---

## 1. Зачем

VIS-16 поднял min `font-size` каждого SVG до 13,0, не меняя figsize. Визуальная проверка (скриншоты
`site_out/vis16-shots/`, `reports/coder-VIS-16.md` §6, `reports/tester-VIS-16.md`, VIS-149) показала налезания:

- **l06-design-plane** (SVG 583,9×371,1 pt, aspect 1,5734; `min_font` 13,026): подписи делений оси n сливаются
  (`100000200000…600000`), заголовок вплотную к верхней подписи colorbar;
- **l10-recursion-steps-1/2/3** (aspect 1,9674 / 2,693 / 1,9836; `min_font` 13,026): легенды поверх кривых, блок
  аннотации поверх кривой, suptitle/подзаголовки/подписи e·√t и f·√t перекрываются, обрезка справа;
- **l16 b10d-estimate** (681,9×802,4 pt, aspect 0,8498; `min_font` 13,026): легенда поверх верхних строк T07/T30/T01/T28/T04;
- **l17 cell-035 / cell-046** — в светлой теме читаемо, но **в тёмной** аннотации на светлых ячейках — `#e8eaed`
  (цвет текста тёмной темы) на `#fff5f0`/`#fff4ef`/`#e6eff4` и т.п.: WCAG-контраст **1,00–1,29:1**. Причина
  системная: `figures/restyle.py::_restyle_text` перекрашивает «ролевой» текст (`#262626`, чёрный → `--text`
  `#e8eaed`), а заливки `sns.heatmap` — цвета данных и в тёмной теме не меняются. Проверка всех ячеек l17
  показала: тем же дефектом затронуты ещё **cell-021** (два heatmap), **cell-033** (4 heatmap 2×2),
  **cell-041** (два heatmap, `annot=labels`); в обеих темах до задачи были и пары < 3:1 в светлой теме:
  `#ffffff` на `#fb7151` = 2,77 (cell-021/035) и на `#d86551` = 3,56 (cell-046).

Порог 13,0 не понижается; `figsize`/геометрия плотных фигур — предмет этой задачи (VIS-17).

---

## 2. Решения (фиксировано)

### 2.1. Где правим

**Только ячейки ноутбуков** 06/10/16/17 (source; после правки — перевыполнить эти ячейки и обновить их `outputs`/
`execution_count`) + перевыгонка ровно этих 4 занятий. **`course_viz/**` не менять** (иначе меняются все фигуры
корпуса и перевыгонка многих занятий): `design_plane` вызывается из ячейки l06 с `ax=`, созданным в ячейке;
l10 — чистый matplotlib в ячейке; l16 b10d-estimate — чистый matplotlib в ячейке; l17 — `sns.heatmap` в ячейках.
**`figures/runner.py` и остальные `TOOL_FILES` (`restyle.py`, `palette.py`, `rc/matplotlibrc`,
`style/dark.mplstyle`, `heavy.json`, `interact.json`, `timeouts.json`, `tests/exec_helpers.py`) не менять** →
`tool_sha256` **не меняется** (24 манифеста: `732dc7b66bb122fc4b1f5a2e278c6cd950148d7de8e1833ba1e22684c7791458`),
`requirements_sha256`/`docker_image_id` прежние. Меняются только `notebook_sha256`/`cache_key` 4 занятий
(и sha изменённых фигур).

### 2.2. l06-design-plane — точечно в ячейке

Ячейка `l06-design-plane` (idx 70, `metadata.id` = `l06-design-plane`) вызывает
`cv.archetypes.design_plane(n_plane, mde_plane, power_plane, point=(n_opt, mde_opt), title=…)`; архетип создаёт
`fig(kind="square")` = **5×5 in** (`course_viz/archetypes.py:121–148`, `core.py:22–27`). Архетип не трогаем; в ячейке
до вызова создаём оси шире и передаём `ax=`:

```python
fig, ax = plt.subplots(figsize=(9, 5))
cv.archetypes.design_plane(n_plane, mde_plane, power_plane, point=(n_opt, mde_opt), ax=ax, title=…)
plt.tight_layout()
plt.show()
```

- Архетип при `ax is not None` не создаёт фигуру (`_axes` возвращает `ax.figure`) — `figsize` 5×5 обходится;
  `plt.tight_layout()` после colorbar/подписей (штамп `stamp_assumption` на `y=-0.18` осей) убирает налезания;
  `_mpl_rc` восстанавливается, как и раньше.
- Тики **не прореживаем и ось не переводим в лог** (минимальное изменение): при 9×5 in подписи делений
  разнесены на ~79 pt (ширина подписи ~50–55 pt при кегле 15,325). Оценка локального рендера: viewBox ≈ 664×362 pt
  → **aspect ≈ 1,83** (цель D3 1,8 ± 0,1 — становится D3-совместимой: −1 к `aspect_non_d3`), `min_font` = 13,026,
  `max ratio` 13,6 ≥ 13 (VIS-6).
- Альтернатива (допустима, если по факту 9×5 не проходит приёмку): `cv.log_axis(ax, "x", ticks=[10_000, 30_000,
  100_000, 300_000])` — тогда подпись оси станет «n (лог. шкала)» (правило скилла); локальная проба 12,5×6 дала
  aspect 2,06 и `min900` 12,94. Кодер выбирает один вариант и фиксирует фактический aspect.
- Текст/числа фигуры не меняются: заголовок, подписи «n», «MDE», «мощность», «текущий дизайн», штамп, числа
  0,0325/0,8000/1,0000.

### 2.3. l10-recursion-steps (одна ячейка `l10-recursion-steps`, idx 33, три `plt.show()`)

Чистый matplotlib; три фигуры именуются `l10-recursion-steps-1/2/3`. Правки (проверены локальным прогоном на
хост-питоне; значения — оценки, точные — из Docker):

**Шаг 1** (`figsize=(9, 4.5)` → **(9.0, 5.6)**):
- `ax.set_ylim(0, pe.max() * 1.12)` → `pe.max() * 1.45` (запас сверху под блок из 4 строк аннотации);
- `ax.legend(loc='upper right', fontsize=10)` → `ax.legend(loc='upper left', bbox_to_anchor=(1.01, 1.0),
  frameon=False, borderaxespad=0.0)` (легенда снаружи справа, без явного fontsize — размер из rcParams);
- блок `ax.text(0.02, 0.97, 'ещё ни одна траектория…')` остаётся (с запасом ylim кривые его не задевают).

**Шаг 2** (`figsize=(12, 4.6)` → **(12.0, 4.5)**):
- `ymax = pe.max() * 1.15` → `pe.max() * 2.0` (заголовки/аннотации не пересекают кривые);
- подзаголовки короче (смысл сохранён, «отсекаем» остаётся в suptitle и аннотациях):
  `a1.set_title(r'Efficacy: правый хвост (под $H_0$)')`, `a2.set_title(r'Futility: левый хвост (под $H_1$)')`;
- отдельные подписи `a1.text(...)`/`a2.text(...)` с `e_1√t_1`/`f_1√t_1` **убрать**, а значения дописать третьей
  строкой в те же `annotate`: `a1.annotate('правый хвост\n' + rf'масса $=\Delta\alpha_1={L1["d_alpha"]:.4f}$' + '\n'
  + rf'отсечение $e_1\sqrt{{t_1}}={L1["eb"]:.2f}$', …)`, для a2 —
  `'левый хвост,\n' + rf'масса $=\Delta\beta_1={L1["d_beta"]:.4f}$' + '\n' + rf'отсечение $f_1\sqrt{{t_1}}={L1["fb"]:.2f}$'`;
  все числа/слова сохранены (`1.85`, `−0.66`, `0.0003`, `0.0054`; знак минуса в SVG — U+2212, это проверяет ENV-58c-4);
- позиции блоков: `xytext=(x[0] + 0.12, 0.95 * ymax), ha='left', va='top'` (a1) и
  `xytext=(x[-1] - 0.12, 0.95 * ymax), ha='right', va='top'` (a2); стрелки `arrowprops` и `xy` не меняются;
- `fig.tight_layout(rect=(0, 0, 1, 0.90))` (полоса под suptitle).

**Шаг 3** (`figsize=(10, 7.2)` → **(11.5, 9.0)**):
- `b1.set_title(r'Шаг 3а: выжившая точка $x$ порождает гауссиану $N(x+\theta\Delta,\ \Delta)$')` (слово «каждая»
  убрано, смысл тот же — иначе заголовок b1 упирается в легенду справа);
- `b1.legend(...)`/`b2.legend(...)` → снаружи справа: `loc='upper left', bbox_to_anchor=(1.01, 1.0),
  frameon=False, borderaxespad=0.0` (без явного fontsize);
- `fig.tight_layout(rect=(0, 0, 1, 0.94), h_pad=2.0)` (двухстрочный заголовок b2 не задевает b1).

**Ожидаемые факты (локальная проба; подтвердить Docker-перевыгонкой):**
шаг 1 — viewBox ≈ 876×421 pt, aspect ≈ **2,08** (D3 2,0 ✓); шаг 2 — ≈ 992×337, aspect ≈ **2,945** (D3 3,0 ✓ —
было нарушение 2,693); шаг 3 — ≈ 1146×652, aspect ≈ **1,757** (D3 1,8 ✓); `min_font` всех трёх — 13,026
(у шага 2 min 13,148 из-за округления mathtext — ≥ 13,0). Печатаемый вывод ячейки **не меняется**.

**Что обязано сохраниться (ENV-58c, `tests/test_ENV58.py:410–525`):** порядок/якорь ячейки (`l10-recursion-steps`
сразу после `6_EN73xFVmBi`, перед `code-019`), тег `hide-input`, `execution_count is None`, все needle'ы
источника (`np.arange(-6.0, 6.0 + 0.01, 0.01)`, `2 - 2 * norm.cdf(norm.ppf(1 - alpha / 2) / np.sqrt(t))`,
`beta * t ** 3`, `def _convolve(`, `def _cutoff(`, `assert np.allclose(total, p_next, atol=1e-6)`,
`plt.show()` **ровно 3 раза**), `base64`/`imread`/`.png` в source нет; вывод: 3 PNG-вывода + один stream с 5 строками
`взгляд k…`; числа на light-SVG (ENV-58c-4); ENV-58c-3: в light нет `#e8eaed`, есть white; в dark white=0 и есть
`#e8eaed`; наборы текстов light/dark равны; `#1b9e77`/`#d95f02` в обеих темах. Все эти проверки **не ослаблять**;
ячейку после правки **не перевыполнять** в .ipynb (оставить `execution_count is None` и прежние outputs; ENV-58c-4
сверяет только текст; 3 PNG-вывода остаются как были).

### 2.4. l16 b10d-estimate — точечно в ячейке

Ячейка `b10d-estimate` (idx 72, `metadata.id` = `b10d-estimate`), чистый matplotlib; forest 40 строк.
Правки (локальная проба воспроизвела текущий aspect 0,848):
- `fig, ax = plt.subplots(figsize=(9, 11))` → **`figsize=(13, 11)`**;
- убрать явные мелкие кегли: `ax.set_yticks(..., fontsize=8)` → без `fontsize`; `ax.legend(..., fontsize=9)` →
  `ax.legend(loc='upper left', bbox_to_anchor=(1.01, 1.0), frameon=False, borderaxespad=0.0)` (легенда снаружи
  справа; без явного fontsize). **Почему убирать `fontsize=8/9`:** `_enforce_min_font21` масштабирует все тексты
  по минимальному; при figsize 13 in базовый кегль ≈ 13,5 pt, явный 8 pt заставил бы растянуть всё ×1,6 — налезания
  вернутся. Без явных кеглей все тексты фигуры = 13,52 pt (≈13,2 px при колонке 900), масштабирование не нужно;
- `plt.tight_layout()` оставить.
- **Факт (проба):** viewBox ≈ 919×776 pt, aspect ≈ **1,184**, `min_font` 13,52, `max ratio` 13,24.
  **layout/hero:** `l16[13]` (слайд «Пример: корпус A/B-тестов компании», cells [72,73], tc=196 ≤ 280, одна
  фигура) остаётся `text`: `aspect > 1.2` не выполняется (1,184), а порог героя по кеглю требует
  `aspect ≥ 24·900/13,52 / (0,65·851,6) ≈ 2,89` — далеко. Итоги колод/чтения/героев **не меняются**:
  чтение 513, колода 503, 02 22, 16 17, layouts **194/38/266/4**, герои 4 (`l02[6] c15`, `l02[7] c18`,
  `l16[10] gen048`, `l16[15] b10d-funnel`).
- Числа/подписи/легенда сохраняются дословно (`Оценка теста, 95% ДИ`, `Истинный аплифт`, `Фиксированные: 1.41%`,
  `Случайные (DL): 1.24%`, `Интервал предсказания [-3.5%, 6.3%]`, заголовок «Корпус из 40 A/B-тестов, I² = 57%»,
  метки T01…T40 и три нижние строки). Печатаемый вывод и `assert` не меняются; `statsmodels`-сверка не трогается.
  Литералы, которые ждёт `test_B10d.py::test_inv_3_code_literals_and_no_global_rng` (CORPUS_SEED, combine_effects,
  method_re=…, def paule_mandel, R = 300, .equals( и т.д.) — не удалять.

### 2.5. l17 — цвет чернил аннотаций на ячейках heatmap (все 5 ячеек)

Затронутые ячейки (все — code, `id` = top-level id): **cell-021** (idx 21; 2 heatmap 4×2: `phi_map` Reds,
`srm_map` Blues_r — 16 аннотаций), **cell-033** (idx 33; 4 heatmap 2×2 Blues — 16), **cell-035** (idx 35; 8×8
маскированный Reds — 28), **cell-041** (idx 41; два 2×2 Blues, `annot=labels` — 8), **cell-046** (idx 46; 6×6
маскированный RdBu_r — 15). Итого 83 аннотации (по 83 в light и dark).

**Правило (в ячейке, без `course_viz`/`restyle`):** после каждого `sns.heatmap(...)` вызвать локальный помощник,
который каждой аннотации ставит цвет из двух **авторских** (не «ролевых») чернил — тёмных `#1a1a1a` или белых
`#ffffff` — по **WCAG-контрасту** с фоном её ячейки (фон = `mesh.get_facecolors()` после
`mesh.update_scalarmappable()`, порядок row-major; позиция текста `x=j+0.5, y=i+0.5` — так их ставит seaborn 0.13.2):

```python
from matplotlib.colors import to_rgb      # можно внутри функции

def _wcag_contrast(a, b):
    """Отношение контраста WCAG 2.x для двух цветов (0…1 по каналам sRGB)."""
    def lum(c):
        f = lambda v: v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
        r, g, b_ = (f(v) for v in c)
        return 0.2126 * r + 0.7152 * g + 0.0722 * b_
    la, lb = lum(a), lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)

def _cell_ink(bg, dark='#1a1a1a', light='#ffffff'):
    """Чернила для подписи на плашке: из {dark, light} — с бо́льшим контрастом к фону (WCAG)."""
    return dark if _wcag_contrast(to_rgb(dark), bg) >= _wcag_contrast(to_rgb(light), bg) else light

def _annot_ink(ax, mesh):  # mesh = ax.collections[0]; sns.heatmap возвращает Axes (0.13.2)
    ...
```

`_annot_ink` проходит по не-маскированным ячейкам `mesh.get_array()`, находит текст по (i, j) среди `ax.texts` и
ставит `t.set_color(_cell_ink(faces[i * w + j][:3]))`. Определения `_wcag_contrast`, `_cell_ink`, `_annot_ink`
размещаются **один раз** в cell-021 (первая фигурная ячейка с heatmap; порядок исполнения ноутбука гарантирует
доступность в 033/035/041/046) и используются во всех пяти ячейках. Для cell-021 — `_annot_ink(axes[0],
axes[0].collections[0])` и то же для `axes[1]`; для cell-033/041 — в цикле/после каждого `sns.heatmap`;
cell-035/046 — после `sns.heatmap`.

**Почему именно `#1a1a1a`/`#ffffff`:** `restyle.py::_restyle_text` перекрашивает в `--text` (`#e8eaed`) только
чёрный и цвет, равный `rcParams['text.color']` (`#262626`), с допуском `_TOL=0.005`; `#1a1a1a` отстоит от обоих
(0,102 от чёрного; 0,047 по R от `#262626`) — не трогается (проверено локально: после `restyle_dark` все
аннотации сохранили тёмный авторский цвет, заголовок стал `#e8eaed`); белый не ролевой. Серые цвета —
ахроматические, `foreign_color` (`test_VIZ_figures`: только хроматические) не растёт.

**Контраст до → после (WCAG, посчитано по цветам из SVG/кода):**

| фигура | фон ячейки | было (dark) | после: чернила → контраст | светлая тема: было → после |
|---|---|---|---|---|
| cell-035 | `#fff5f0` (23), `#fff4ef` (3) | `#e8eaed` → **1,12** | `#1a1a1a` → 16,11 / 16,10 | `#262626` 14,8 → `#1a1a1a` ≥16 |
| cell-035 | `#fb7151` (1) | `#ffffff` → **2,77** | `#1a1a1a` → **6,28** | `#ffffff` 2,77 → 6,28 |
| cell-035 | `#67000d` (1) | `#ffffff` → 13,27 | `#ffffff` → 13,27 | 13,27 → 13,27 |
| cell-046 | 11 светлых: `#b1d5e7`…`#f6f7f7` | `#e8eaed` → **1,00–1,29** | `#1a1a1a` → 11,22…15,6 | `#262626` 9,8–14,1 → `#1a1a1a` ≥11,2 |
| cell-046 | `#d86551` (1) | `#ffffff` → 3,56 | `#1a1a1a` → **4,89** | 3,56 → 4,89 |
| cell-046 | `#08366a` (1) | `#ffffff` → 12,03 | `#ffffff` → 12,03 | 12,03 → 12,03 |
| cell-021 | `#fff5f0/#fff4ef/#fff4ee`, `#f7fbff` | `#e8eaed` → ~1,1–1,3 | `#1a1a1a` → ≥14,7 | ≥9,8 → ≥14,7 |
| cell-021 | `#fb7151`; `#67000d` | 2,77; 13,27 | 6,28; 13,27 | 2,77 → 6,28 |
| cell-033 | `#69add5`/`#6aaed6`/`#6caed6`/`#6dafd7`… | `#e8eaed` → 1,2–1,3 | `#1a1a1a` → 7,08–7,7 | ~9,8–10 → ≥7,08 |
| cell-033 | `#2373b6` (белый), `#08306b`, `#08316d` | white → 5,0 / 12+ | `#ffffff` → 5,0 / 12+ | без изменений |
| cell-041 | светлые `#6caed6`…`#e3eef8`; `#1e6db2` | `#e8eaed` → 1,0–1,3; white 5,4 | `#1a1a1a` ≥7,18; white 5,4 | без ухудшения |

**Худший контраст после правки по всем 5 фигурам — 4,89:1** (cell-046, `#d86551`), затем 5,0 (cell-033, белый
на `#2373b6`), 5,4 (cell-041), 6,28 (cell-021/035) → порог ≥ 3:1 выполнен с запасом, цель «лучше 4,5» выполнена
(≥4,5:1 везде). Геометрия/figsize/подписи ячеек не меняются → **aspect не меняется** (cell-035 1,1767,
cell-046 1,2569; min_font 13,026; числа/текст/цвета заливок не меняются). В light-SVG sha тоже меняются
(аннотации были `#262626`/`#ffffff`, станут `#1a1a1a`/`#ffffff`).

**Вне границ — тот же системный дефект (не чинить здесь; реестр долга + задача VIS-21, регистрирует форман):**
- **l01 `Gf7CoFW24qyR-1` и `Gf7CoFW24qyR-2`** — тяжёлые PNG (ячейка `Gf7CoFW24qyR`, `sns.heatmap(... annot=True)` в
  панели «Матрица корреляций признаков»): в dark-карточке `#e8eaed` на светлых ячейках (~1,1:1); растр — машинно
  контраст по SVG не считается;
- **l15 `gen027`** — static SVG (`sns.heatmap(gain_grid, annot=True, fmt='.1f', cmap='Blues')`; ядро 15 — только по
  разрешению заказчика);
- **p3 `cell-038`** — static SVG (`sns.heatmap(mde, annot=True, fmt='.1f', cmap='Blues')`);
- **l08 `gen105`** — interact: IntSlider `k` → 6 кадров + ref, SVG-пары
  `figures/l08/interact/gen105__k__{0..5,ref}-{light,dark}.svg`; `imshow(matrix …)` + `ax.text(..., color='white' if
  matrix[row, column] else 'black')`; в dark-кадре (проверено `gen105__k__2-dark.svg`): `#e8eaed` на `#ECECE8` →
  **1,02:1** (ячейки — растровый `<image>` внутри SVG).

В задействованных 06/10/16/17 других фигур с текстом на цветных плашках нет (проверено: l06 `Gc_niXtqCy2M` —
pcolormesh без текста в ячейках; l10 plotly-heatmap — без `texttemplate`/`textfont`; l16/l10 — подписи на фоне осей).

### 2.6. Как проверяем вычисляемо (без зависимости от ignored-снимков)

1. **Контраст (VIS-152):** тест парсит SVG: «ячейки» — `<path style="fill: #RRGGBB; stroke: #ffffff">` (клетки
   seaborn с `linewidths=1`), аннотации — `<text>` c `x`,`y` (для x-less/повёрнутых — `transform="translate(x y)"`),
   чей anchor лежит внутри bbox ячейки; для каждой пары считается WCAG-контраст. Проверяются light и dark для 5
   фигур l17: 83 пары × 2 темы; все ≥ 3,0 (факт ≥ 4,89); чернила ∈ {`#1a1a1a`, `#ffffff`}; в dark нет `#e8eaed`
   среди аннотаций. **Юнит-тест `_cell_ink`:** определение функции извлекается из source ячейки `cell-021` (AST,
   `FunctionDef _wcag_contrast`/`_cell_ink` — exec в namespace с `to_rgb`) и проверяются пары: `#fff5f0`→`#1a1a1a`,
   `#67000d`→`#ffffff`, `#fb7151`→`#1a1a1a`, `#2373b6`→`#ffffff`, `#d86551`→`#1a1a1a`, `#08366a`→`#ffffff`;
   контраст выбора ≥ 3 (и ≥ 4,5 на этих парах). Детекторы: в копии dark-SVG аннотацию заменить на `#e8eaed` →
   красный; `_cell_ink` с перевёрнутым правилом/всегда тёмным → красный; старые SVG из `f4a19f6` → скан находит
   нарушения < 3:1 в dark (в т.ч. 27 из 28 пар cell-035; 11 светлых ячеек cell-046; пары 2,77 и 3,56 в light
   у cell-035/046) — детектор чувствителен.
2. **Корпусной скан (в том же тесте):** (а) по всем 24 static light/dark SVG — геометрический поиск пар
   «текст в клетке тепловой карты»; ожидаемый результат: в 06/10/16/17 — 0 нарушений; вне 17 — ровно
   `{('l15','gen027'), ('p3','cell-038')}` с записанным минимумом < 3 (реестр долга, значения — из отчёта);
   новых (slug, cell) нет; (б) скан source ноутбуков на `sns.heatmap(… annot=…)`/`imshow`+`ax.text` даёт ровно
   множество фигур с текстом на плашках = 5 ячеек l17 ∪ {l15/gen027, p3/cell-038, l01/Gf7CoFW24qyR (heavy ×2),
   l08/gen105 (interact)}; для незадействованных — реестр долга (baseline, не растёт): тест падает при
   появлении новой такой фигуры/новой пары < 3. l01 (PNG) и l08 (raster `<image>`) машинно по SVG не меряются —
   честно зафиксировать в тесте и отчёте (для l08 в реестре — факт 1,02:1 из кадра, для l01 — вердикт по
   снимку; VIS-21).
3. **Нет налезаний (VIS-151):** машинная часть — приближённые bbox по SVG: (i) у всех легенд l10 (шаги 1, 3:
   `legend_1`, `legend_2`) и l16 (`legend_1`) рамка легенды (`<g id="legend_k">` → `<g id="patch_k">` path bbox)
   **вне** прямоугольника осей (`clipPath … <rect>`); (ii) однострочные `<text>` на одной базовой линии (Δy ≤ 3 pt)
   не пересекаются по x (ширина ≈ 0,6·font-size·len(текста) для цифр/латиницы; проверяем xtick-подписи l06 —
   ≤ 6 и без пересечений; suptitle/подзаголовки l10 — не пересекаются; заголовок l16 не пересекает легенду);
   (iii) ни один не-повёрнутый текст не выходит за viewBox (x_min ≥ 0, x_max ≤ width) — ловит «обрезку справа»;
   (iv) все 6 фигур: `min(font-size)` ≥ 13,0 в light+dark, VIS-6 (`max×900/viewBox ≥ 13`) выполнен, id/имена
   файлов не изменились, `figure_min_fonts` в данных сборки ≥ 13,0, `figure_aspects` присутствуют; (v) пересчёт
   `env.build._deck_layout` по данным сборки: layouts 194/38/266/4, герои 4 = `[('l02',6),('l02',7),('l16',10),
   ('l16',15)]`, слайды 06-26 / l10-13 / l16-13 — `text`/`columns` как прежде; `l16[13]` (`b10d-estimate`) — `text`
   (aspect < 1,2 и кегль-порог не выполнен). **Детекторы:** старые SVG из `f4a19f6` → та же функция находит
   налезания (непустой список); мутант нового SVG (сузить viewBox / подменить bbox легенды) → красный.
   (vi) Человеческая приёмка: скриншоты обеих тем 6 фигур + 5 фигур l17 (было/стало) в `site_out/vis17-shots/`
   (ignored) и **таблица «фигура → было/стало → вердикт/контраст» в `reports/coder-VIS-17.md`** (committed);
   тест проверяет наличие раздела «Визуальная проверка» в отчёте, но **не** наличие ignored-файлов (замечание
   ревьюера VIS-16 снято: VIS-149 перестаёт зависеть от ignored-снимков — см. §T.7 п.2b).

---

## 3. Факты разведки (проверено; путь/строка)

### 3.1. Фигуры и ячейки

| фигура(ы) | slug | ячейка (id, idx) | как строится | файлы |
|---|---|---|---|---|
| `l06-design-plane` | l06 | `l06-design-plane`, idx 70 (code; `metadata.id`) | `cv.archetypes.design_plane(...)` → `make_fig("square")` 5×5 (архетип `course_viz/archetypes.py:121–148`) | `figures/l06/l06-design-plane-{light,dark}.svg`, manifest, preview |
| `l10-recursion-steps-1/2/3` | l10 | `l10-recursion-steps`, idx 33 (code, `hide-input`; 3 `plt.show()`) | чистый matplotlib (`figsize` 9×4.5, 12×4.6, 10×7.2; `C_EFF='#1b9e77'`, `C_FUT='#d95f02'`, `C_LINE='#555555'`) | `figures/l10/l10-recursion-steps-{1,2,3}-{light,dark}.svg` |
| `b10d-estimate` | l16 | `b10d-estimate`, idx 72 (code; `metadata.id`) | чистый matplotlib (`figsize=(9,11)`; `set_yticks(..., fontsize=8)`, `legend(loc='upper left', fontsize=9)`) | `figures/l16/b10d-estimate-{light,dark}.svg` |
| `cell-021`, `cell-033`, `cell-035`, `cell-041`, `cell-046` | l17 | одноимённые top-level `id`, idx 21/33/35/41/46 (code) | `sns.heatmap(...)` (seaborn 0.13.2: `annotate` ставит `ax.text(j+0.5, i+0.5, color='.15' если luminance>0.408 иначе 'w')`) | `figures/l17/<cell>-{light,dark}.svg` |

Текущие факты (из `site_build/env/data/l0N.json`, `reports/viz-figures.json`, манифестов):

| фигура | aspect | min_font | viewBox light |
|---|---|---|---|
| l06-design-plane | 1,5734 | 13,026 | 583,9 × 371,1 pt |
| l10-recursion-steps-1 / -2 / -3 | 1,9674 / 2,693 / 1,9836 | 13,026 ×3 | 665,4×338,2 / 916,2×339,3 / 1045,2×526,5 |
| l16 b10d-estimate | 0,8498 | 13,026 | 681,9 × 802,4 pt |
| l17 cell-035 / cell-046 | 1,1767 / 1,2569 | 13,026 | 426,6×362,6 / — |

`figure_min_fonts` курса после VIS-16: 197 чисел ≥ 13,0 + 6 `None` (тяжёлые PNG: l01 `Gf7CoFW24qyR` ×2, l09
`TwqqpRb125sI`, l12 `gen038`, p1 `6138f219`, p3 `cell-008`).

### 3.2. Сборка, отчёт, базы, превью (на `f4a19f6`)

- `reports/viz-figures.json`: fingerprint `863d7cf4…6df6b`; totals `{lessons_with_figures:23, static_figures:203,
  static_svg:197, static_png_heavy:6, interact_sets:35, interact_frames_svg:400, interact_ref_svg:25,
  svg_files:1244}`; violations `{kegel:{static:0,interact:0}, foreign_color:{static:40,interact:42},
  aspect_non_d3:{static:146,interact:375}, duplicate_static_interact:9, missing_paragraph:0}`.
- `tests/fixtures/viz-figures-baseline.json`: `after:"VIS-16"`, violations те же; храповик
  `ratchet_problems(report, baseline) == []` («отчёт ≤ базы»).
- `tests/fixtures/viz-figures-pilot-baseline.json`: `after:"VIS-16"`, `pilot_slugs [l06,l07,l09]`;
  l06 `{static_figures:8, static_svg:8, interact_sets:2, interact_svg_pairs:21, kegel_violations:0,
  foreign_color_figures:2, foreign_color_interact:0, aspect_non_d3:6, aspect_non_d3_interact:21,
  duplicate_static_interact:0, missing_paragraph:0}`; `foreign_color_exceptions` — 4 записи, не менять.
- `figures/viz/preview.html`: пересобирается `python figures/viz/build_preview.py` (68 пар / 65 SVG;
  подписи `slug · cell · aspect {:.2f}` — aspect l06/l10/l16 изменится, превью пересобрать; `build_preview.py`
  не менять).
- `figures/build.py::TOOL_FILES` (37–47): 9 файлов; `_env_hashes` (120–129). `_verify_lesson`: каждый файл ≤ 3 МБ;
  D4: Σ(light+dark SVG нетяжёлых) ≤ 3×Σ(base64 PNG фигурных выводов ноутбука). Текущий запас D4: l06 0,849
  (1903058 / 2241660), l10 0,423, l16 0,375, l17 0,210 — правка почти не меняет размеры SVG (проба: +0,1–1 %),
  а перевыполнение ячейки обновит inline-PNG (шире фигура → больше base64) — проверить `_verify_lesson`.
- `seaborn` 0.13.2 (`matrix.py:249–263`): `mesh.update_scalarmappable()`, `xpos,ypos = meshgrid(arange(w)+.5,
  arange(h)+.5)`, `zip(xpos.flat, ypos.flat, mesh.get_array().flat, mesh.get_facecolors(), annot_data.flat)`;
  `sns.heatmap` возвращает `Axes` (не mesh) — mesh брать `ax.collections[0]`.
- `figures/restyle.py`: `_TOL=0.005` (49); `_is_theme_text` (72–82) — чёрный или ≈`rcParams['text.color']`
  (`#262626`); `_restyle_text` (85–92) ставит `DARK_TEXT`=`#e8eaed`; подложку `bbox` → `DARK_PLATE`; значения
  `figures/palette.py` (`DARK_TEXT`), `design/tokens.json`: dark text `#e8eaed` (40), light text `#262626` (76).
- `env/build.py`: `_deck_layout` (807–830): hero iff `text_chars ≤ 280`, `aspect > 1.2`, ровно 1 фигура,
  `slot_w = min(canvas_w−2·pad = 1824, 0.65·851.6·aspect)`, `font_ok: min_font·slot_w/900 ≥ 20` (N=20 после
  VIS-19; `SLIDE_HERO_BODY_H=851.6`); `SLIDE_FIG_VB=900`; `_svg_min_font` (656–662).
- `tests/viz-figures-config.json`: `aspect_targets [3.0, 2.0, 1.8, 1.0]`, `aspect_tolerance 0.1`,
  `dup_jaccard_threshold 0.5`, `allowed_extra_colors []`.
- `tests/test_VIS07.py::VIOLATION_LIMITS` (745–755): l06 `{foreign_color_figures:2, aspect_non_d3:6,
  aspect_non_d3_interact:21, …}`; l07 `{…aspect_non_d3:4…}`; l09 `{…aspect_non_d3:6, interact 11…}`.
- `tests/test_ENV58.py`: `L10_NEW_ID, L10_ANCHOR, L10_AFTER` (78), `L10_NEW_FIGURES` (318); ENV-58c-1 требует у
  `l10-recursion-steps` `execution_count is None` (419); проверки источника/манифеста/тем/чисел (410–525).
- `tests/test_VIS16.py`: `VIS16_TOOL_SHA` (33), `DENSE` (36–42), `HEAVY_CELL_IDS` (43–44), `SHOTS_DIR`
  (45; ignored `site_out/vis16-shots`), `REPORT_MD` (46); VIS-143 (226–284): для slug ∉ {l02,l16} требует
  `notebook_sha256 == base` (246–247); VIS-148 (824–960): ноутбуки байт-равны BASE с исключением 02/16 (852),
  `GUARD_ALLOWED` (662–760), `VIS16_ALLOWED_RX` (633); VIS-149 (965–1026) — в конце требует ignored-файлы
  `SHOTS_DIR/<cell>-{light,dark}.png` (1024–1026).
- `tests/test_VIS20.py::VIS-171` (857–974): файлы фигур l02/l16 байт-равны `BASE='7df027d'` (918–928), отчёт и
  превью байт-равны BASE (929–932), «22 чужих ноутбука» байт-равны BASE кроме 02/16 (933–941).
- `tests/test_VIS09f.py`: `VIS09F_NB_SHA['16'] = e8c9d3e4…d68b5` (81–83); `_vis146_manifest_problems` (1737–1753:
  требует `tool_sha256 == 732dc7…1458`, `notebook_sha256 == VIS09F_NB_SHA`, лишние ключи — только
  figures/interact); `_fig_tree_problems` (1756–1795); VIS-146 (1798–1879); VIS-134 (границы vs PRE_F2).
- `tests/test_AI_core_untouched.py`: `CORE_KEYS` (143) = 01…08, П1, П2 (10/16/17 вне; 06 — в ядре);
  `PINNED_EDITS_VIS07` (2609–2628): `("06","l06-design-plane")` sha `b170aac3…9aac` (2613–2614);
  `_pinned_vis07_layer_errors` (3285–3303); слой VIS-20 (2676–2733) и его крючки (2934–2998, 3072–3177) — образец
  «слоя поверх слоя»; `test_vis20_pinned_layer_guards` (8743–8802).
- `tests/test_ENV01.py::ALLOWED_RX` — литеральный список (в `f4a19f6` 439 строк; реестр VIS-18 —
  `tests/allowlist_registry.py::BLOCKS`); строка `test_VIS16.py` в `tests/README.md` (183) — образец.
- ADR: `0047` шапка «ревизия 13» (3), строка VIS-22 (289), история (370–386); `0034` ревизия 8 (3);
  `0048` есть.

---

## 4. Требуемый результат

### T.1 — l06-design-plane (§2.2): расширение осей до 9×5 через `ax=` из ячейки; архетип и `course_viz` не меняются.

### T.2 — l10-recursion-steps (§2.3): три фигуры; легенды/блоки наружу/в запас, короткие подзаголовки, значения
слиты в аннотации; весь контракт ENV-58c сохранён.

### T.3 — l16 b10d-estimate (§2.4): шире (13×11), без явных мелких кеглей, легенда снаружи справа; слайд 13
остаётся `text`; итоги колод/героев не меняются.

### T.4 — l17 (§2.5): помощник `_wcag_contrast`/`_cell_ink`/`_annot_ink` в cell-021; во всех пяти ячейках
(`cell-021, 033, 035, 041, 046`) после `sns.heatmap` — чернила по контрасту; тёмные — `#1a1a1a`, светлые —
`#ffffff`; контраст ≥ 3:1 (факт ≥ 4,89) в обеих темах; aspect/тексты/числа без изменений. `restyle.py` не трогать.
Реестр долга (§2.5) — в `tests/test_VIS17.py` и в отчёте; задача **VIS-21** (todo, после VIS-17) — в бэклоге её
заводит форман (не кодер VIS-17).

### T.5 — Перевыгонка, отчёт, превью, базы

1. Перевыполнить изменённые ячейки в ноутбуках 06/16/17 (source → outputs: PNG-превью ячеек и
   `execution_count`; в остальных ячейках — ничего; способ — `tests/exec_helpers.execute_notebook`-прогон
   или исполнение нужных ячеек в ядре с якорным состоянием; если полный прогон меняет outputs прочих ячеек —
   это допустимо только как ENV-09-перевыполнение (те же числа), зафиксировать в отчёте). **l10 — только
   `source`**: `tests/test_ENV58.py::test_inv_58c_1…` (419) требует `execution_count is None` у
   `l10-recursion-steps`; сохранённые outputs (3 PNG) не трогать (ENV-58c-4 сверяет только текст вывода).
   Проверить, что ни один тест не ждёт прежних outputs ячеек: `tests/test_V1.py` считает число растровых
   выводов — не меняется (3 у l10, по 1–2 у l06/l16/l17).
2. Перевыгонка 4 занятий: `python figures/build.py --lesson 06`, `--lesson 10`, `--lesson 16`, `--lesson 17`
   (Docker `course-tests:latest`; логи — в `%LOCALAPPDATA%\Temp\`; без правок `timeouts.json`/`heavy.json`/
   `interact.json`). Критерий: манифесты свежие (`_env_hashes`, `_manifest_ok`, `_verify_lesson` пуст), `tool_sha256`
   у всех 24 = `732dc7b6…1458` (не изменился), `notebook_sha256` изменились только у 06/10/16/17, `cache_key`
   пересчитан, `requirements_sha256`/`docker_image_id` прежние. **Ожидается:** в 06 меняется sha только
   `l06-design-plane` (SVG), в 10 — только три `l10-recursion-steps-*`, в 16 — только `b10d-estimate`, в 17 —
   ровно 5 фигур (`cell-021/033/035/041/046`); остальные фигуры и все interact-кадры этих занятий **байт-равны**
   (сверить sha с `f4a19f6`-манифестами; если что-то ещё изменилось — разобраться, не «принять как есть»).
   В частности `l16 gen026` не должен измениться: `tests/test_ENV29c.py::GEN026_SHA` и `test_VIS09c`
   `GEN026_LIGHT/DARK` остаются прежними; `l02 c100` не трогается: `C100_SHA256` прежние. `l17` interact нет;
   `l06`/`l10`/`l16` interact-наборы (2/3/2) не меняются.
3. Отчёт: `python -m pytest tests/test_VIZ_figures.py -m slow -q` — пересобрать `reports/viz-figures.json`;
   **ожидается** (подтвердить): totals те же (203/197/6/35/400/25/1244/23), `foreign_color` 40/42, `kegel` 0/0,
   `missing_paragraph` 0, `aspect_non_d3.static` **146 → 144** (l06-design-plane 1,57→~1,83 и l10-2 2,69→~2,95
   становятся в допуске D3; l10-1/3 — ок; l16 b10d-estimate ~1,18 — по-прежнему вне целей, без изменения; l17 —
   aspect не меняется), `aspect_non_d3.interact` 375, `duplicate_static_interact` 9 — **из отчёта** (могло
   измениться из-за сокращённых заголовков l10 — если да, зафиксировать причину и значение из отчёта);
   fingerprint — новый из пересчёта.
4. `figures/viz/preview.html` — `python figures/viz/build_preview.py`; сверка с `render()` в тестах; пары 68/65.
5. Базы: `tests/fixtures/viz-figures-baseline.json` — `violations` = фактические из нового отчёта, `after` →
   `"VIS-17"`; `tests/fixtures/viz-figures-pilot-baseline.json` — `lessons.l06` = фактические значения нового
   отчёта (ожидается `aspect_non_d3: 5`, остальные ключи как были), `after` → `"VIS-17"`,
   `foreign_color_exceptions` не менять. Руками числа не вводить — только из отчёта.

### T.6 — ADR и документация

- **ADR 0047 — ревизия 14** (`docs/decisions/0047-visual-language.md`): шапка «ревизия 13»→«14»; аддендум к **D3**
  (плотные фигуры: при сохранении `min(font-size) ≥ 13,0` и VIS-6 figsize/раскладка могут расширяться — l06
  design-plane 5×5→9×5, l10 recursion-steps 9×4,5→9×5,6 / 12×4,6→12×4,5 / 10×7,2→11,5×9,0, l16 b10d-estimate
  9×11→13×11; легенды — снаружи области данных; aspect пересчитывается правилом hero/layout; факты: aspect
  ≈1,83 / 2,08 / 2,945 / 1,757 / 1,184; layouts 194/38/266/4, героев 4 — без изменений; источник — `specs/VIS-17.md`);
  аддендум к **D4** (текст на цветных плашках/ячейках тепловых карт: чернила — авторские `#1a1a1a` или `#ffffff`
  по WCAG-контрасту с фоном ячейки; порог ≥ 3:1 для крупного текста, целевой ≥ 4,5:1; факт: min 4,89; почему не
  `--text`/чёрный — restyle; остаток корпуса — l01×2 heavy, l15 gen027, p3 cell-038, l08 gen105 interact — долг
  VIS-21; источник — `specs/VIS-17.md`); строка истории ревизий `| 14 | 2026-12-21 | D3/D4: плотные фигуры и
  чернила аннотаций на плашках (VIS-17) | VIS-17 (specs/VIS-17.md) |`; строка «Инварианты» `VIS-22: ADR — принято
  (ревизия 13)` → `ревизия 14`; прочее — не менять. **ADR 0034 — без изменений** (факты колод/героев те же;
  ревизия остаётся 8); **ADR 0048 — без изменений**.
- `tests/README.md`: строка `tests/test_VIS17.py` (VIS-151…154), актуализация описаний затронутых тестов (VIS-16 —
  VIS-149 без ignored-снимков, VIS-143/148; VIS-19/20 — ревизия 14/токены; VIS-09f — VIS09F_NB_SHA['16']; VIS-07 —
  VIOLATION_LIMITS l06; VIS-08a — violations/after; VIS-11/01/09a/09b — ревизия 14), история правок VIS-17
  с полным перечнем ре-бейзлайнов и «ожидания не ослаблены; детекторы сохранены».
- `reports/coder-VIS-17.md` — что/как/факты (aspect/min_font до→после по 6 фигурам, фактические числа отчёта,
  sha изменённых фигур, список изменённых путей, **раздел «Визуальная проверка»**: таблица
  фигура → было/стало → вердикт (читаемо/налезаний нет), скриншоты обеих тем в `site_out/vis17-shots/` (ignored;
  для человека), таблица контраста l17 (83 аннотации: было/после, min), реестр долга и ссылка на VIS-21).
- `reports/tester-VIS-17.md` (код тестов + логи по каждому инварианту и детектору), `reports/reviewer-VIS-17.md`,
  `reports/cycles/VIS-17-*.json`.
- `docs/PROGRESS.md`, `IMPROVEMENT-BACKLOG.md` (статус VIS-17, новая задача VIS-21) — **только форман**, не кодер.

### T.7 — `tests/test_VIS17.py` (новый) и ре-бейзлайны

**`tests/test_VIS17.py`** — инварианты VIS-151…154 + детекторы (без литерала `slides <число>` — ENV-181; не
запускает вложенно `site/build_site.py`/pytest; использует фикстуру `built_site` и прямое чтение SVG/манифестов/
ноутбуков; `ROOT`/git как в VIS-16). Минимум:
1. **VIS-151:** 6 фигур (`l06-design-plane`, `l10-recursion-steps-1/2/3`, `l16 b10d-estimate`): light+dark есть,
   `min font-size ≥ 13,0`, VIS-6 (`max×900/viewBox ≥ 13`), имена/id не изменились; `figure_min_fonts` в данных
   сборки ≥ 13,0; `figure_aspects` есть; пересчёт `_deck_layout` — layouts 194/38/266/4, герои 4, слайды 06-26/
   l10-13/l16-13 остаются text/columns; геометрические машинные проверки и детекторы (§2.6 п.3); в
   `reports/coder-VIS-17.md` есть раздел «Визуальная проверка» с таблицей (файлы снимков — ignored, тест на них
   не опирается).
2. **VIS-152:** пары «аннотация/фон ячейки» в 5 фигурах l17 (83×2 темы): контраст ≥ 3,0 (и ≥ 4,5 фактически),
   чернила ∈ {`#1a1a1a`,`#ffffff`}, в dark нет `#e8eaed`; юнит-тест `_cell_ink` из source cell-021; корпусной скан
   (§2.6 п.2): в 06/10/16/17 нарушений 0; вне — ровно реестр долга `{l15/gen027, p3/cell-038}` (static SVG) +
   `{l01/Gf7CoFW24qyR-1/-2, l08/gen105}` (источник/реестр; машинно не меряются — зафиксировано); новых
   `heatmap(annot=)`/`imshow`+`ax.text` фигур нет; детекторы (подмена цвета, новая фигура/пара → красный).
3. **VIS-153:** 4 манифеста свежие; `tool_sha256` 24 = `732dc7…1458`; изменились sha ровно названных фигур
   (l06 — 1, l10 — 3, l16 — 1, l17 — 5; по 2 файла light/dark), остальные фигуры/кадры byte-equal `f4a19f6`;
   отчёт: fingerprint == пересчёту, totals те же, violations по §T.5.3 (static aspect_non_d3 144; duplicate — из
   отчёта), базы равны отчёту, храповик `отчёт ≤ база` выполнен, `after == "VIS-17"`; preview == `render()`;
   VIS-143 (197≥13, 6 None, VIS-6), VIS-147 (513/503/22/17, 194/38/266/4, герои 4, `l16[13]` text), VIS-148
   (границы/заморозки), VIS-150 (allowlist) — зелёные без ослабления (обновлены только перечисленные факты;
   удалённых проверок нет); детекторы: STALE cache_key, подмена sha фигуры, отчёт сверх базы → красный.
4. **VIS-154:** дифф VIS-17 (коммиты `VIS-17:` + рабочее дерево) ⊆ разрешённых путей §5; в 24 ноутбуках
   изменены только source (и outputs/execution_count по §T.5.1) перечисленных 8 ячеек (06: `l06-design-plane`;
   10: `l10-recursion-steps` — только source; 16: `b10d-estimate`; 17: `cell-021, cell-033, cell-035, cell-041,
   cell-046`), остальные ячейки всех 24 ноутбуков byte-equal базе; `env/**`, `design/**`, `site/**`,
   `course_viz/**`, 9 `TOOL_FILES`, `figures/build.py`, `figures/palette.py`, `figures/restyle*.py`,
   `fix_dark_svg.py`, `figures/viz/build_preview.py`, `numbers.md`, README курса, ADR 0034/0048 — byte-equal;
   ядро 03/07/12/15/П1–П2 byte-equal; `test_AI_core_untouched.py` `core_files_errors`/
   `_pinned_vis07_layer_errors`/`_pinned_vis09f_layer_errors`/`_pinned_vis20_layer_errors`/
   `_pinned_vis17_layer_errors` зелёные; детекторы: путь вне whitelist / изменённый ноутбук ядра / лишняя
   ячейка / подмена sha слоя VIS-17 → красный.

**Ре-бейзлайны (файл → узел → было → стало).** Все значения-факты (sha, fingerprint, aspect, счётчики) берутся
из вывода кода/сборки после перевыгонки; «по факту» = из нового отчёта/манифестов. Если VIS-18 уже в HEAD —
действует его схема (факты из `tests/_facts.py`, allowlist через `tests/allowlist_registry.py`); тогда пункты
про «счётчики ALLOWED_RX» не нужны (только запись блока VIS-17 в реестр). Если VIS-18 ещё не в HEAD — по
счётчикам, как в VIS-16.

| # | файл | узел | было → стало |
|---|---|---|---|
| 1 | `tests/test_ENV01.py` (+ `tests/allowlist_registry.py`, если VIS-18 в HEAD) | `ALLOWED_RX`; `BLOCKS` | +4 строки в конец: `^specs/VIS-17\.md$`, `^tests/test_VIS17\.py$`, `^reports/(coder\|tester\|reviewer)-VIS-17\.md$`, `^reports/cycles/VIS-17-.*\.json$`. С VIS-18: блок `('VIS-17', (…4 строки…))` в `BLOCKS` + те же 4 строки в `ALLOWED_RX`. Без VIS-18 — обновить счётчики в `test_VIS09e::_env01_guard_problems` (with_vis17), `test_VIS16::test_inv_vis150_env01_allowlist_exact`/detectors, `test_VIS15::_env01_allowlist_problems`, `test_VIS19::_env01_problems`, `test_VIS20::_env01_vis20_problems` (+4 к прежним, по факту `_line_diff_counts`) |
| 2 | `tests/test_VIS16.py` | VIS-143 (245–247) | `if slug not in ('l02','l16'): assert notebook_sha == base` → исключить и `l06,l10,l17` (сверка с текущим файлом; для 16 — `VIS09F_NB_SHA` с новым sha) |
| 2a | `tests/test_VIS16.py` | VIS-148 (824–960) | skip-ноутбуки: добавить 06/10/17 (16 уже skip) и проверять изменённые ячейки по списку §3.1; `GUARD_ALLOWED` дополнить узлами, изменёнными в VIS-17 в защищённых файлах: `tests/test_VIS16.py: var:DENSE` (если расширен), `fn:test_inv_vis149_dense_figures_and_artifacts`, `var:SHOTS_DIR` (если убран — убрать из allowed), `tests/test_VIS19.py: fn:_adr47_problems, fn:_pin_problems, var:_CASCADE_MARKERS`, `tests/test_VIS20.py: fn:_adr_problems, fn:test_vis171… (или _not_weakened…)`, `tests/test_VIS09f.py: var:VIS09F_NB_SHA, fn:test_inv_vis134_boundary_task_diff_and_frozen_corpus, fn:test_inv_vis134_guards_not_weakened_and_detectors`, `tests/test_VIS11.py: var:REBASE_REPLACEMENTS, fn:vis85_problems`, `tests/test_VIS01.py: fn:test_inv_4_vis22_adr_is_accepted_with_decisions`, `tests/test_VIS09a.py: fn:vis25_adr_problems`, `tests/test_VIS09b.py: fn:_vis73_static_problems, fn:_vis11_rebase_line`, `tests/test_AI_core_untouched.py` (новый слой VIS-17), `tests/test_VIS07.py` (VIOLATION_LIMITS/after), `tests/test_VIS08a.py` (violations/after), `tests/test_VIS15.py`/`tests/test_VIS09e.py` (только если счётчики без VIS-18) |
| 2b | `tests/test_VIS16.py` | VIS-149 (965–1026) | убрать зависимость от ignored `SHOTS_DIR` (1024–1026): вместо проверки файлов снимков — проверка раздела «Визуальная проверка» в `reports/coder-VIS-17.md` (committed) + отсылка к машинной VIS-152/VIS-151; остальные проверки (min≥13, имена не потеряны, `figure_aspects`) сохранить; `DENSE` можно дополнить `('l17','cell-021'),('l17','cell-033'),('l17','cell-041')`; `HEAVY_CELL_IDS` без изменений |
| 2c | `tests/test_VIS16.py` | VIS-150 (1090–1218, если VIS-18 не в HEAD) | `ревизия 13`→`14` (ADR 0047) в `test_inv_vis150_adr_pins_and_detectors` и докстрингах; блоки VIS-17 в allowlist-детекторах; с VIS-18 — через `_facts` |
| 3 | `tests/test_VIS07.py` | `VIOLATION_LIMITS['l06']['aspect_non_d3']`; VIS-67 | 6 → **5** (факт из отчёта); `baseline['after'] in {'VIS-02b','VIS-16'}` → +`'VIS-17'`; докстринг; (с VIS-18 `VIOLATION_LIMITS` уходит в `_facts.violation_limits`, значение всё равно 5) |
| 4 | `tests/fixtures/viz-figures-baseline.json` | `violations`, `after` | `aspect_non_d3.static 146` → **144** (факт), `duplicate_static_interact` — из отчёта; `after "VIS-16"` → `"VIS-17"`; остальное без изменений |
| 5 | `tests/fixtures/viz-figures-pilot-baseline.json` | `lessons.l06`, `after` | `aspect_non_d3 6` → **5** (факт; остальные 10 ключей l06 — как в отчёте), `after "VIS-16"` → `"VIS-17"`; `foreign_color_exceptions` — не менять |
| 6 | `tests/test_VIS08a.py` | VIS-96 (745–755, 757, 762) | `report['violations']['aspect_non_d3']['static'] 146` → **144** (факт; остальные поля — как в отчёте); `after in {…}` → +`'VIS-17'` (обе базы); докстринг; `TOOL_SHA` не меняется |
| 7 | `tests/test_VIS19.py` | `_adr47_problems` (2024–2025, 2045), `_pin_problems` (2075–2081), `_CASCADE_MARKERS` (2232, 2250, 2252–2253), детекторы (2171–2187) | «ревизия 13» → «14» (шапка ADR 0047, строка VIS-22, пины test_VIS01/09a/09b/11); `('ревизия 13', 'VIS-22 «ревизия 13» не найден')` → 14; мутанты 14→13; `_env01_problems` — по п.1; докстринги |
| 8 | `tests/test_VIS20.py` | `_adr_problems` (1144, 1170–1180), VIS-171 (907–941), `_CASCADE`-токены (1183, 1216), VIS-172-каркас | ревизия 13→14; VIS-171: для l16 файлы фигур больше не byte-equal `7df027d` — допустить ровно `figures/l16/b10d-estimate-{light,dark}.svg` (sha = манифест), остальные байт-равно; отчёт/превью — не byte-equal BASE, а согласованы с манифестами/генератором; «22 чужих ноутбука» — skip ещё 06/10/17 (их держит тест VIS-17), остальные 20 byte-equal `7df027d`; токены/детекторы обновить (14, «VIS-17»); сводные факты 512/502/22-16/53-36/127-85 — без изменений |
| 9 | `tests/test_VIS09f.py` | `VIS09F_NB_SHA['16']` (81–83); VIS-134 (1931–2060, 2164–2255) | `e8c9d3e4…` → новый sha ноутбука 16; VIS-134: `diff_keys`/notebook_sha/`c100`/`TOOL_FILES`/`cur_env01`/whitelist VIS-16 — расширить белым списком VIS-17 (ноутбуки 06/10/16/17, `figures/l06,l10,l16,l17/**`, `reports/viz-figures.json`, `figures/viz/preview.html`, `specs/VIS-17.md`, `tests/test_VIS17.py`, `tests/README.md`, `docs/decisions/0047…`, `reports/*VIS-17*`, фикстуры, тесты из §5), не ослабляя заморозки 02/16; `_guard_problems`/`VIS09C_ALLOWED_FNS` — по факту (без VIS-18 счётчики; с VIS-18 — реестр); `test_inv_vis146_rebuild_only_manifests`: `new_tool` = 732dc7…, l16 — новый notebook sha; `_fig_tree_problems` — имена файлов l02/l16 те же, sha — из манифеста |
| 10 | `tests/test_AI_core_untouched.py` | новый слой `PINNED_EDITS_VIS17` + крючки | `VIS17_TASK="VIS-17"`, `VIS17_KEYS` (`06` — единственное ядро; запись `("06","l06-design-plane")` sha нового source; 10/16/17 вне ядра — держит test_VIS17); `_vis17_cell_sha`, `_pinned_vis17_layer_errors`; `_pinned_vis07_new_cell_errors`/`_pinned_vis07_layer_errors` — принимать VIS-17 sha для `("06","l06-design-plane")` (по образцу VIS-20: `_vis20_cell_sha`, строки 2934–2998); `PINNED_ALL`/`_notebook_errors` — как VIS-20; тест-страж `test_vis17_pinned_layer_guards` + детекторы (подмена sha записи/возврат старого source/лишняя ячейка → красный); счётчики слоёв VIS09C 39/VIS09F 19+2/VIS08A 46+4+18/VIS07 8/VIS20 14+9 — без изменений |
| 11 | `tests/test_VIS11.py` | `REBASE_REPLACEMENTS`, `vis85_problems`, `vis87_problems`, детекторы | +`('ревизия 13','ревизия 14')`; «ревизия 13»→«14» в шапке ADR 0047 и строке VIS-22; строка 14 истории (VIS-17) — требовать; строка 13 сохраняется; ADR 0034 (ревизия 8, `hero в корпусе 4`, `194/38/266/4`) — **без изменений**; детекторы 14→13 |
| 12 | `tests/test_VIS01.py`, `tests/test_VIS09a.py`, `tests/test_VIS09b.py` | пины ревизий VIS-22/25/73/`_vis11_rebase_line` | «ревизия 13» → «ревизия 14» (ADR 0047); цепочка `('ревизия 13','ревизия 14')` в `_vis11_rebase_line`; с VIS-18 — через `_facts.adr_revision(47)` |
| 13 | `tests/test_VIS15.py`, `tests/test_VIS09e.py` | allowlist-счётчики (только если VIS-18 не в HEAD) | +4 строки VIS-17 (`VIS17_ENV01_RX`/`EXTRAS`), счётчики от реперов +4; `with_vis17=True`; с VIS-18 — запись в реестре п.1 покрывает |
| 14 | `tests/test_ENV58.py` | ENV-58c-1/2/3/4 | **ожидается без правок** (needle'ы сохранены; sha — из манифеста; числа на SVG сохранены); проверить `execution_count is None` (l10 — только source) |
| 15 | `tests/test_ENV29c.py`, `tests/test_VIS09c.py`, `tests/test_VIS13.py` | `GEN026_SHA`/`GEN026_*`, `C100_*`, `TOOL_SHA`, `REPORT_TOTALS` | **ожидается без правок** (`GEN026`/`C100` байт-равны; tool sha прежний; totals те же); при фактическом отличии `GEN026` — расследовать (не подменять пин молча); с VIS-18 — из `_facts.figure_sha` |
| 16 | `tests/README.md` | строка `test_VIS17.py`, описания затронутых тестов, история VIS-17 | добавить/актуализировать |
| 17 | `reports/*-VIS-17.md`, `reports/cycles/VIS-17-*.json` | — | новые |
| 18 | `specs/VIS-17.md` | — | этот файл |

**Не менять (ожидается):** `tests/test_VIZ_figures.py`, `tests/test_VIS06.py` (код; превью 68/65 — динамически),
`tests/test_VIS135.py`/`tests/test_VIS136.py` (исторические снимки; их вызовы guard не трогать),
`tests/test_VIS02b.py`, `tests/test_VIS03.py`, `tests/test_ENV09.py`, `tests/test_VIS14.py`,
`tests/test_VIS09c.py` (см. п.15), `tests/fixtures/*` кроме двух баз, `docs/decisions/0034`,
`docs/decisions/0048`.

---

## 5. Разрешённые пути (правки только здесь)

- `specs/VIS-17.md`;
- ноутбуки `1. Дизайн и анализ экспериментов/06.*/lecture.ipynb`, `10.*/lecture.ipynb`, `16.*/lecture.ipynb`,
  `17.*/lecture.ipynb` — **только** перечисленные figure-ячейки (§3.1): `source`; у l06/l16/l17 — также их
  `outputs`/`execution_count` (перевыполнение), у l10 — только `source` (`execution_count is None`); прочие
  ячейки — byte-equal;
- `figures/l06/**`, `figures/l10/**`, `figures/l16/**`, `figures/l17/**` — перевыгонка (manifest.json, SVG/PNG/
  interaction-файлы; `run-outputs.json` ignored);
- `figures/viz/preview.html` — только пересборка `python figures/viz/build_preview.py`;
- `reports/viz-figures.json` — пересборка slow-командой, руками не править;
- `docs/decisions/0047-visual-language.md` — ревизия 14;
- `tests/test_VIS17.py` — новый; `tests/test_ENV01.py` — только `ALLOWED_RX` (+4 строки); `tests/allowlist_registry.py`
  — только если VIS-18 уже в HEAD (блок VIS-17);
- `tests/fixtures/viz-figures-baseline.json`, `tests/fixtures/viz-figures-pilot-baseline.json`;
- ре-бейзлайн-тесты из §T.7 (только названные узлы): `tests/test_VIS16.py`, `tests/test_VIS19.py`,
  `tests/test_VIS20.py`, `tests/test_VIS09a.py`, `tests/test_VIS09b.py`, `tests/test_VIS09e.py`,
  `tests/test_VIS09f.py`, `tests/test_VIS15.py`, `tests/test_VIS11.py`, `tests/test_VIS01.py`,
  `tests/test_VIS07.py`, `tests/test_VIS08a.py`, `tests/test_AI_core_untouched.py`, `tests/test_VIS09c.py`,
  `tests/test_ENV58.py`, `tests/test_ENV29c.py`, `tests/test_VIS13.py` — **только если по факту красный** и только
  фактические значения (без удаления проверок/детекторов);
- `tests/README.md`;
- `reports/coder-VIS-17.md`, `reports/tester-VIS-17.md`, `reports/reviewer-VIS-17.md`,
  `reports/cycles/VIS-17-*.json`;
- `site_out/vis17-shots/**` — ignored, снимки для человеческой приёмки (в коммит не попадают; тесты на них не
  опираются).

**Не входит (не править):** `course_viz/**`; `figures/runner.py`, `figures/restyle.py`, `figures/palette.py`,
`figures/rc/matplotlibrc`, `figures/style/dark.mplstyle`, `figures/heavy.json`, `figures/interact.json`,
`figures/timeouts.json`, `tests/exec_helpers.py` (9 `TOOL_FILES`); `figures/build.py`, `figures/restyle_gif.py`,
`figures/fix_dark_svg.py`, `figures/viz/build_preview.py`, `figures/<slug>/numbers.md`; `env/**`, `design/**`,
`site/**`; ноутбуки 01–05, 07–09, 11–15, П1–П7; ядро 03/07/12/15 и П1–П2; `README.md` курса; `docs/decisions/0034`,
`docs/decisions/0048`; `docs/PROGRESS.md`, `IMPROVEMENT-BACKLOG.md` (только форман); `tests/test_VIZ_figures.py`,
`tests/test_VIS135.py`, `tests/test_VIS136.py`; `tests/_facts.py`/`tests/allowlist_registry.py` (пока их пишет
VIS-18 — не трогать; после слияния VIS-18 — только блок VIS-17 по §T.7 п.1); `research/`,
`docs/design/voice-defense*`.

---

## 6. Критерии приёмки

1. `tests/test_VIS17.py` зелёный (лёгкий контур: `test_VIS17.py` + задетые из §T.7; Docker `course-tests:latest`),
   каждый инвариант VIS-151…154 подтверждён тестом с детектором; в `reports/tester-VIS-17.md` — код и логи.
2. 6 фигур (l06/l10×3/l16) читаемы в обеих темах: `min_font ≥ 13,0`, VIS-6; машинные проверки геометрии
   (§2.6 п.3) зелёные и чувствительны к старым SVG; ревьюер подтверждает просмотр скриншотов обеих тем
   (таблица «Визуальная проверка» в `reports/coder-VIS-17.md`); aspect/hero/layout пересчитаны: layouts
   194/38/266/4, герои 4 (без изменений), `l16[13]` — `text`.
3. 5 фигур l17: все 83 аннотации в обеих темах ≥ 3:1 (факт ≥ 4,89), чернила `#1a1a1a`/`#ffffff`, в dark нет
   `#e8eaed` на плашках; aspect/тексты не изменились; корпусной скан: 0 нарушений в 06/10/16/17, вне — ровно
   реестр долга (l01×2 heavy, l15 gen027, p3 cell-038, l08 gen105 interact); реестр не растёт.
4. Перевыгонка 4 занятий: 24 манифеста свежие (`_env_hashes`, `_manifest_ok`, `_verify_lesson` пуст), `tool_sha256`
   у всех 24 = `732dc7…1458` (не менялся), изменились sha ровно названных фигур, прочие фигуры/кадры byte-equal;
   `reports/viz-figures.json` пересобран (fingerprint == пересчёту, totals те же, violations по факту: static
   `aspect_non_d3` 144, `duplicate` — из отчёта), `figures/viz/preview.html` == `render()` (68/65); базы
   обновлены из отчёта (`after "VIS-17"`), храповик `отчёт ≤ база` выполнен; VIS-143/147/148/150 не ослаблены
   (только названные факты; игнор-снимки из VIS-149 убраны — VIS-149 проверяет committed-отчёт и машинные
   VIS-151/152).
5. Границы: дифф VIS-17 ⊆ §5; ноутбуки — только 8 ячеек; `course_viz`, `TOOL_FILES`, `env`, `design`, `site`,
   ядро 03/07/12/15/П1–П2 byte-equal; `test_AI_core_untouched` слои зелёные (новый слой VIS-17); `test_ENV58`
   зелёный без ослабления.
6. ADR 0047 ревизия 14 (D3/D4-аддендумы, история, строка VIS-22); ADR 0034/0048 без изменений; пины ревизий
   обновлены без ослабления; `tests/README.md` обновлён; отчёты ролей/циклы есть.
7. `python site/build_site.py` (через `built_site`/тесты) rc=0; `IMPROVEMENT-BACKLOG.md`/`docs/PROGRESS.md` —
   форман после PASS (включая VIS-21).

---

## 7. Инварианты

- **VIS-151** (контентный + детекторы; fast/Docker): плотные фигуры `l06-design-plane`, `l10-recursion-steps-1/2/3`,
  `l16 b10d-estimate` — `min(font-size)` ≥ 13,0 в light и dark, VIS-6 (`max×900/viewBox ≥ 13`), имена/id не
  изменились, `figure_min_fonts` ≥ 13,0 и `figure_aspects` есть; налезаний нет — машинные проверки геометрии
  (легенды вне осей, однострочные тексты не пересекаются, тексты не выходят за viewBox, l06 ≤ 6 делений без
  пересечения) + визуальная приёмка обеих тем (скриншоты `site_out/vis17-shots/` ignored; таблица в
  `reports/coder-VIS-17.md`); aspect/hero/layout пересчитаны из данных: layouts 194/38/266/4, герои 4 (прежние),
  слайды 06-26/l10-13/l16-13 — text/columns, `l16[13]` — text; фактический `aspect_non_d3` static ≤ 144;
  детекторы: старые SVG дают налезания, мутант нового SVG (bbox/легенда) → красный.
- **VIS-152** (контентный + детекторы): в 06/10/16/17 текст на цветных плашках (аннотации 5 heatmap l17, 83×2)
  имеет WCAG-контраст ≥ 3:1 с фоном своей ячейки в обеих темах (факт ≥ 4,89; цель ≥ 4,5), чернила — авторские
  `#1a1a1a`/`#ffffff` (не `#262626`/чёрный — их перекрашивает restyle), выбор — функция `_cell_ink` (юнит-тест из
  source `cell-021`); корпусной скан всех 24 static light/dark SVG: нарушений в 06/10/16/17 — 0; вне — ровно
  реестр долга `{l15/gen027, p3/cell-038}` (static SVG) и `{l01/Gf7CoFW24qyR-1/-2 (heavy PNG), l08/gen105
  (interact 7 SVG-пар)}` (по source/реестру; машинно не меряются — зафиксировано); новых фигур с текстом на
  плашках нет, реестр не растёт; детекторы (подмена цвета на `#e8eaed`, новая пара/фигура → красный).
- **VIS-153** (структурный + детекторы): перевыгонка 4 занятий; 24 манифеста свежие; `tool_sha256` = 732dc7…1458
  у всех (не менялся), `requirements_sha256`/`docker_image_id` прежние; изменились sha ровно названных фигур
  (l06 — 1, l10 — 3, l16 — 1, l17 — 5; по 2 файла light/dark), прочие фигуры/кадры этих занятий и остальные 20
  занятий byte-equal `f4a19f6`; отчёт: fingerprint == пересчёту, totals 203/197/6/35/400/25/1244/23, violations
  по факту (static aspect 144, остальное — из отчёта), базы == отчёту, `after=="VIS-17"`, храповик `отчёт ≤ база`;
  preview == `render()` (68/65); VIS-143 (197≥13, 6 None, VIS-6), VIS-147 (513/503/22/17, 194/38/266/4, герои 4),
  VIS-148, VIS-150 зелёные без ослабления; детекторы STALE/подмена sha/отчёт сверх базы → красный.
- **VIS-154** (структурный + детекторы): дифф VIS-17 ⊆ §5; в ноутбуках изменены только 8 перечисленных ячеек
  (source; outputs/execution_count по §T.5.1), остальные ячейки 24 ноутбуков byte-equal; `course_viz`, 9
  `TOOL_FILES`, `env/**`, `design/**`, `site/**`, `figures/build.py`, `palette.py`, `restyle*.py`,
  `fix_dark_svg.py`, `viz/build_preview.py`, `numbers.md`, ядро 03/07/12/15/П1–П2, ADR 0034/0048 — byte-equal;
  `test_AI_core_untouched` слои (VIS07 с принятием VIS-17-sha, новый VIS-17, VIS20, VIS09F, VIS08A, VIS09C) и
  `core_files_errors` зелёные; детекторы: путь вне whitelist / ноутбук ядра / лишняя ячейка / подмена sha
  слоя → красный.

**Нумерация:** VIS-143…150 заняты VIS-16; VIS-155…158 — VIS-18 (спека `specs/VIS-18.md`, `tests/test_VIS18.py`);
VIS-151…154 свободны (использованы только в бэклоге VIS-17 и предложении тестера VIS-16) — закрепляются здесь.
Не путать с инвариантом **VIS-16** в `tests/test_VIZ_figures.py` (храповик VIS-05).

---

## 8. Математическая корректность

- Данные, формулы, числа и выводы не меняются: ни один расчёт ячейки не правится (правки — только рисование,
  подписи/раскладка/цвет текста). `l10`: сетка/рекурсия/массы те же (`grid, looks`; `ENV-58c-4` сверяет с
  `assets/make_figures.py::run_recursion()`); `l16`: `corpus`, `summarize_corpus`, `assert` и печать — те же;
  `l17`: значения `phi_matrix`/`z_matrix`/`means` те же, меняется только цвет чернил.
- Изменения осей — только оформление: l06 — `figsize` и `tight_layout` (тики/шкала те же; альтернатива
  `log_axis` честно подписывает «(лог. шкала)»); l10 — `figsize`, `ylim`-запас сверху (headroom; данные/кривые не
  меняются; y-тики пересчитываются matplotlib), `legend` вне осей, короткие заголовки (смысл тот же), слияние
  подписи отсечения в аннотацию (числа `1.85`, `−0.66`, `0.0003`, `0.0054` сохранены); l16 — `figsize`, легенда
  вне осей, снятие явных мелких кеглей (данные/текст те же).
- WCAG-контраст: относительная яркость `L = 0.2126 R + 0.7152 G + 0.0722 B`, `R/G/B = c/12.92` при `c ≤ 0.03928`,
  иначе `((c+0.055)/1.055)^2.4`; контраст `(L1+0.05)/(L2+0.05)`; порог 3:1 — для крупного текста (наш рендер:
  ≥13 pt в viewBox), целевой 4,5:1. Факт: min 4,89 (cell-046/#d86551, `#1a1a1a`), 5,0 (cell-033/#2373b6,
  белый), 5,4 (cell-041), 6,28 (cell-021/035/#fb7151), белые — 12–13,3.
- Aspect/hero: `slot_w = min(1824, 0,65·851,6·aspect)`, `font_ok: min_font·slot_w/900 ≥ 20` (N=20);
  `l16[13]`: aspect ≈1,18 < 1,2 и `13,52·slot_w/900 ≈ 9,8 < 20` → `text`; layouts 194/38/266/4, герои 4 —
  из пересчёта `env.build._deck_layout` по данным сборки, не из оценок.
- Все числа в отчётах/ADR — из вывода кода/данных (команда + вывод); набранные руками sha/счётчики — дефект.

---

## 9. План (лёгкий контур)

1. **Кодер (flash):** правки ячеек (§2.2–2.5; JSON-моделью; `l10` — только source), перевыполнение l06/l16/l17-
   ячеек (outputs); перевыгонка 06/10/16/17 (Docker; логи в `%LOCALAPPDATA%\Temp\`; проверить `_verify_lesson`,
   D4, байт-равенство прочих фигур); `tests/test_VIZ_figures.py -m slow -q` → отчёт; `build_preview.py` → превью;
   базы и фикстуры из отчёта; ADR 0047 rev 14; тесты/ре-бейзлайны §T.7; `tests/test_VIS17.py`; `tests/README.md`;
   коммит(ы) `VIS-17: …`.
2. **Тестер (flash):** `tests/test_VIS17.py` + детекторы; целевой блок (лёгкий контур): `tests/test_VIS17.py`,
   `tests/test_ENV01.py`, `tests/test_VIS16.py`, `tests/test_VIS09f.py`, `tests/test_AI_core_untouched.py`,
   `tests/test_ENV58.py`, `tests/test_VIS07.py`, `tests/test_VIS08a.py`, `tests/test_VIS09c.py` (по времени —
   блоками; VIS-09e/15/19/20/11/01/09a/09b/13/ENV29c — точечно по задетым `-k`); фиксирует логи в
   `reports/tester-VIS-17.md`.
3. **Ревьюер (pro):** PASS/FAIL по критериям и инвариантам; сверяет скриншоты обеих тем (или описания), таблицу
   контраста, отсутствие ослаблений (только названные узлы; детекторы на месте), границы; `reports/reviewer-VIS-17.md`.
4. После PASS — форман: `docs/PROGRESS.md`, статус VIS-17, задача VIS-21 (todo: «тёмная тема — контраст
   аннотаций: корпусной остаток (l01×2 heavy, l08 gen105 interact, p3 cell-038, l15 gen027 — ядро 15, по
   разрешению заказчика)»), полный быстрый набор — в фоне, по команде.
5. Перед прогонами — проверить отсутствие утечек `python -m http.server 8010` (`Get-CimInstance Win32_Process`;
   8765 не трогать); Docker-тесты точечно; `git worktree/prune/gc/stash/checkout/reset` и установка пакетов
   запрещены; перевыгонку и `site/build_site.py` архитектор не запускает.

---

## 10. Риски и меры

- **`course_viz`/`TOOL_FILES`.** Любая правка `restyle.py`/`runner.py` меняет `tool_sha256` → STALE все 24
  манифеста и перевыгонка 24 (~1 ч+) — запрещено (§2.1). Правка `course_viz` задела бы все фигуры, вызывающие
  архетип (и заморозку VIS-148) — не нужна: l06 обходится `ax=` из ячейки.
- **Аспект → hero/layout.** l06/l10 — слайды с большим текстом (не hero); l16[13] может стать hero только при
  aspect ≥ ~2,89 — выбранная геометрия даёт ~1,18 (запас большой); если факт всё же пересечёт порог —
  пересчитать layout/hero и ре-бейзлайн по факту (ADR 0034 + каскад), но не подгонять.
- **`aspect_non_d3`/храповик/`VIOLATION_LIMITS`.** Ожидается 146→144 (l06, l10-2 в допуске D3); `duplicate`
  может сдвинуться из-за сокращённых заголовков l10 — значение из отчёта, база обновляется по факту; храповик
  остаётся «отчёт ≤ база», не ослаблять.
- **Превью 68/65** — пары те же; меняются только подписи aspect; пересобрать, сверить `render()`.
- **ENV58/29c sha.** `C100` (l02) не трогается; `GEN026` (l16 gen026) не меняется при детерминированной
  перевыгонке — ожидание; расхождение расследовать (не менять пин «чтобы позеленело»). `ENV-58c-1` требует
  `execution_count is None` у `l10-recursion-steps` → l10 только source.
- **D4 (SVG ≤ 3×PNG base64).** Текущий запас l06 0,849 (самый тесный); рост SVG от расширения ~0–1 %; inline-PNG
  ячейки l06 обновится при перевыполнении (шире фигура → больше base64) — проверить `_verify_lesson`; при
  превышении — не ослаблять порог, разбирать причину (l10/l16/l17 запас большой).
- **Тёмная тема/палитра.** Чернила `#1a1a1a`/`#ffffff` — авторские (restyle их не трогает: не чёрный и не
  `#262626`; допуск `_TOL` 0,005); это ахроматические цвета → `foreign_color` не растёт. Нельзя использовать
  `color('text')`, `#262626`, `black` — restyle снова сделает их `#e8eaed`.
- **Каскад ре-бейзлайнов** (VIS-16/19/20/09f/11/01/09a/09b/07/08a/15/09e/09c/ENV29c/VIS13 + AI-слои): список
  полный в §T.7; после перевыгонки прогнать целевой блок и добить красные только по факту, в названных узлах,
  без удаления проверок; внешний вид ре-бейзлайнов держат детекторы.
- **VIS-18 параллельно.** Рабочее дерево уже содержит его файлы — не трогать; если VIS-18 в HEAD к реализации —
  применять схему §T.7 п.1/п.2c (`_facts`, реестр) и не редактировать точные счётчики allowlist; иначе — по
  счётчикам VIS-16. Если VIS-18 не успел до VIS-17 — согласовать порядок с форманом, не смешивать коммиты.
- **Игнор-снимки.** Снимки `site_out/vis17-shots/` — только для человека; тесты на них не опираются (VIS-149
  исправлена; замечание ревьюера VIS-16 снято).
- **ENV-181** (`slides <число>`): в новых/изменённых тестах и докстрингах не писать «slides 513» и т.п.
- **npipe/Docker.** `--verify` из Python-subproc на Windows может падать (как в VIS-09f) — эквивалент
  `_manifest_ok`/`_verify_lesson`/`_env_hashes`.

---

## 11. Что НЕ делается

- Не понижается порог 13,0, не ослабляются VIS-6 и все прежние инварианты VIS-1…158; детекторы не удаляются.
- Не меняются `course_viz/**`, `figures/runner.py`, `figures/restyle.py`, `palette.py`, `rc`, `style`,
  `heavy.json`, `interact.json`, `timeouts.json`, `exec_helpers.py`, `figures/build.py`, `restyle_gif.py`,
  `fix_dark_svg.py`, `build_preview.py`, `numbers.md`; `env/**`, `design/**`, `site/**`.
- Не перевыгоняются 24 занятия (только 06/10/16/17); `tool_sha256` не меняется.
- Не трогаются ядро 03/07/12/15 и П1–П2, ноутбуки 01–05, 07–09, 11–15, П1–П7; не чинятся l01/l15/p3/l08 (реестр
  долга + VIS-21); не меняются их фигуры.
- Не переписывается текст лекций (markdown-ячейки не трогаем), не меняются данные/числа/выводы, не вводятся
  новые зависимости.
- Не меняются ADR 0034/0048, `docs/PROGRESS.md`/`IMPROVEMENT-BACKLOG.md` (форман), `research/`,
  `docs/design/voice-defense*`, файлы VIS-18 (`tests/_facts.py`, `tests/allowlist_registry.py` до его слияния).
- Не делается вывод «контраст ≥ 3:1 по всему корпусу»: честно — в 06/10/16/17 да; остаток — реестр долга.

---

## 12. Документация

- `specs/VIS-17.md` (этот файл); `reports/coder-VIS-17.md` (с разделом «Визуальная проверка» и таблицей
  контраста), `reports/tester-VIS-17.md`, `reports/reviewer-VIS-17.md`, `reports/cycles/VIS-17-*.json`.
- `docs/decisions/0047-visual-language.md` — ревизия 14 (аддендумы D3/D4, история, VIS-22).
- `tests/README.md` — `test_VIS17.py`, актуализация затронутых описаний, история VIS-17.
- `IMPROVEMENT-BACKLOG.md` (статус VIS-17; новая задача **VIS-21**), `docs/PROGRESS.md` — форман после PASS.

---

**Уточнение формана (2026-12-21):** VIS-151 — факт `aspect_non_d3.static = 145` принят (l10-2 2,7005 вне D3;
тесты/базы/ADR фиксируют 145); критерий «≤144» пересмотрен; долг l10-2 → VIS-23.
