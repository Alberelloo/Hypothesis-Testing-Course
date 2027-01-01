# L01-06 — отчёт кодера

**Спека:** `specs/L01-06.md` v1.0. **Ветка:** `l01-06`, worktree `.course-tools/work/l01-06`.
Только HTC; синхронизация Teacher/student/Lectoria на этом этапе не выполнялась.

## Что сделано

- **Ноутбук 01** — 70 ячеек: удалена markdown-ячейка `v3-01-tboot` (старая [27]); все индексы после
  неё сдвинуты на −1; мини-демо (новые [59]–[69]) не изменено.
  - [8] добавлена box-вводная «**Что показывает вывод.**»; [10] п. 2 сокращён до формулировки 2.1;
    [12] — текст про Jupyter/Colab без «Лектория» и кадров; [16] — ровно 2 абзаца (box про левый `B`,
    обычный про правый `n`), без «Как читать графики».
  - [20]/[22] — box-вводные + обычные абзацы; [25]/[28] — формула `t^*` через `\dfrac`, подпись
    `se^*` вынесена обычным текстом вне `$$…$$` (в т.ч. про внутренние `X^{**}` для двойного).
  - [29] `rWVQEMQKDMKY` — новый скошенный DGP: `lognormal(0, 1.5)`, `n=30`, медиана, `rng default_rng(42)`,
    `B_se=5000`, `B1=1000`, `B2=200`, `se_hat` и перцентильный ДИ из одних `boot_stats`, 2 PNG,
    новые метки печати. Фактический stdout: `S_hat=1.16`, `se_hat=0.36`, t-статистик 1000, двойной ДИ
    `(0.25, 2.05)` шириной `1.81`, перцентильный `(0.69, 1.88)` шириной `1.19`, отношение `1.52`,
    оба накрывают `1.00`.
  - [30] `v3-01-double` — новый связный вердикт: box с фактическими числами, затем студентизация
    (`se*`, `t*`), цена `B_1·B_2`, честная оговорка про один прогон/покрытие/нестабильность медиан.
  - [40] `l01-04-wild-coverage-verdict` — нормализована вводная и разделено на box + обычный абзац;
    [44] `v3-01-poisson` — связный вывод (оценка 25.44, ДИ 25.38–25.50, истина 25.42, подвыборка 25.59
    только для формы, поток 505 000, оговорка один генератор).
  - [46]/[50]/[53] — алгоритмы кластерного, блочного и A/B в едином вложенном стиле (3 шага с подписями,
    `- `-пункты с отступом), p-value-блок A/B сохранён.
  - [48]/[52] — вердикты кластера/блока разделены на box + обычный абзац; [55] A/B-вердикт — без
    «Как читать графики.», второй абзац начинается «На рисунке слева…».
  - [56] `l01-04-ab-aa` — A/A-блок сохранён (0.057/0.063), после него добавлен power-блок
    (`rng_pow=43`, `R=300`, `n=1000`, `B=400`, медианы 40/36, `bootstrap_effect`); фактический stdout:
    мощность по p-value 0.583, доля ДИ, не накрывших 0, — 0.617.
  - [57] `l01-04-when` — честный A/A-абзац (300, 0.057/0.063, «согласуется…», один генератор),
    power-абзац (определение мощности, условия, фактические доли 0.583/0.617, отличие от FPR, оговорка)
    и минималистичная таблица: 9 строк, `• `-пункты через `<br>`, «Наивный бутстреп» без видов ДИ.
- **Кадры l01 удалены:** `git rm -r env/frames/l01 env/frames_l01.py` (20 PNG + manifest + генератор).
  `env/build.py`, `env/js/render.js`, `env/css/app.css` **не менялись** (побайтно равны `7761de99`);
  общий механизм `_attach_frames`/`framesPanel` сохранён для ENV-21d и покрыт синтетическими тестами.
- **Документы:** `env/README.md` — раздел переписан как механизм для ENV-21d (l01-кадры удалены);
  `docs/decisions/0066-l01-06-no-reading-demo.md`; ADR 0065 помечен «пересмотрено ADR 0066 (L01-06)».
- **Тесты/реестры:** новый `tests/test_L01_06.py` (INV-L0106-01…07); `tests/test_L01_04.py` актуализирован
  (70 ячеек, id без `v3-01-tboot`, кадровые тесты заменены на проверки общего механизма в L01_06,
  A/B и didactic-проверки сохранены); `tests/p106_registry.json` (70 ячеек, only_removed=25, changed,
  reading visible=70, total_visible=1751, numcheck_before, ported l01 по карте v1.0);
  `tests/l0104_registry.json` (70 ячеек, новый `ported_outputs["rWVQEMQKDMKY"]` c i=29/base_i=31);
  `tests/test_P1_06.py` — два числа 1280/345; `tests/test_ENV40.py` — L01_CELL=27, `#cell-27`,
  `#head-53`, entry i=53; `tests/test_ENV01.py` — whitelist-расширение L01-06.
  `tests/test_AI_core_untouched.py` и `tests/test_V1.py` — без изменений.

## Команды и фактические результаты

Все прогоны — с `TEMP/TMP/TMPDIR` внутри `site_out/L01-06`; AI-core с `--basetemp` на коротком subst-пути
внутри `site_out`.

| Команда | rc | Результат |
|---|---:|---|
| `.venv-tests/Scripts/python.exe site_out/L01-06/exec_nb.py` (`backend=None`) | 0 | 70 ячеек, 100.9 с, 0 error; 12 PNG; новый stdout double/power получен исполнением |
| `python site/build_site.py` | 0 | `env: lessons 24, slides 503`; `l01.json`: 70 ячеек, 21 слайд, `frames` = 0 |
| `python env/build.py --check` | 0 | «Итог: 24 из 24 ok» |
| `pytest tests/test_L01_06.py tests/test_L01_04.py -q -m "not slow"` | 0 | **11 passed**, 2 deselected (9.25 с) |
| `pytest tests/test_L01_04.py tests/test_L01_06.py -q -k "l0104_07 or l0106_07"` | 0 | **2 passed** (160.48 с; свежий прогон `backend=None`, stdout всех code-ячеек = сохранённому) |
| `pytest tests/test_P1_06.py tests/test_ENV40.py tests/test_ENV26.py -q -m "not slow and not aggregator"` | 0 | **30 passed**, 18 deselected (47.60 с) |
| `pytest tests/test_L01_01.py -q -k "block_section or cluster_section"` | 0 | 2 passed |
| `pytest tests/test_AI_core_untouched.py -q --basetemp=R:\b` (TEMP на subst → `site_out\t`) | 0 | **17 passed** |
| `pytest tests/test_V1.py -q -m "not slow and not aggregator" -k "not corpus_total"` | 0 | 27 passed, 4 deselected |

## Давние красные / вне задачи

- F7: 6×`test_L01_01`, `test_ENV01E` (чужой `.github/workflows/publish_versions.yml`), 2 счётчика
  `test_V1` (`189 != 192`, `200 != 203`) — не чинились.
- Синхронизация Teacher/student/Lectoria (§12) не выполнялась — отдельный этап; задача in progress.
