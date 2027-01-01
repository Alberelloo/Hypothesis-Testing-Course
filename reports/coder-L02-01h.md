# L02-01h — отчёт кодера

**Спека:** `specs/L02-01h.md` v1.1 · **Стандарт:** `specs/STYLE-01.md` v1.0 · **Родитель:** `specs/L02-01.md`.
**Ветка:** `l02-01`, worktree `.course-tools/work/l02-01`; база слоя `1fb285da` (принятый L02-01g).
Только HTC; синхронизация Teacher/student/Lectoria и merge в main не выполнялись (только `L02-01z`).

## Что сделано

- **Ноутбук 02 — 128 ячеек, source изменён ровно у 6 markdown-ячеек** [105], [110], [114], [116], [121], [122]:
  - [105] `0TbNDT6sd4LV` — 4 пункта проблем тестов (peeking, нарушения RCT с подпунктами, SRM с χ²-тестом
    согласия/ежедневной кумулятивной проверкой, A/A/B); «занятие 09 (позже в курсе)» удалено;
  - [110] `KC1nQpDn6tui` — 2 абзаца про Peeking и FWER/рост ошибки I рода;
  - [114] `c102` — **новый verdict-бокс** `cell-114`: 21.4% при ежедневных взглядах за две недели, в 4.3 раза
    выше 5%, последовательное тестирование; один абзац;
  - [116] `iLnluVA0693_` — сокращённое объяснение RCT: гомогенность/независимость/рандомизация, remedies,
    SRM и A/A/B; длинные URL/«занятие 11/12»/«Курс II» удалены;
  - [121] `MGErWemOD2kU` — сокращённый A/A/B-тест: две контрольные, 3 пункта (размер выборки, подгруппы,
    объединение контролей), без medium-ссылки;
  - [122] `c110` — «### Итоги» с сохранённой ведущей пустой строкой, 6 пунктов, без «занятие 09»/ссылок на практики;
  - [104]/[106]/[107]/[108]/[109]/[111]/[112]/[113]/[115]/[117]/[118]/[119]/[120]/[123]/[124]/[125]/[126]/[127],
    [42]/[48], [17]/[31]/[32], [18]/[22], [0]–[103], 6 ATX-якорей, GIF/alt/width [111], B22-пин [118], V5-пин [113],
    details/Разбор [123]/[126], код/stdout/PNG [108]/[112]/[119]/[125] не менялись.
- **`tests/l0201_registry.json`:** пересчитаны 128 записей; source_sha изменились ровно у [105,110,114,116,121,122];
  metadata/id/type и notebook_meta те же; `ported_outputs={}`.
- **`tests/p106_registry.json` (l02):** `changed` = `[2,4,5,6,7,8,9,10,12,13,16,17,18,19,21,22,23,25,28,30,32,35,37,38,40,42,44,46,47,48,49,51,54,55,56,57,58,59,62,63,64,65,66,67,73,74,75,76,77,81,82,83,84,85,87,88,91,92,93,94,98,99,101,102,103,105,108,110,112,114,116,121,122]`;
  sha h-ячеек новые, `changed=true`, `before_sha256`/id/type как в `06d750a3`; counts 128/45/173, totals 1753/503,
  l02 128/30 прежние; visible_sha `965b4fce…` пересчитан; slides_sha `bfdcd26e…` пересчитан.
- **`numcheck_before["02"]`:** фактический пересчёт — **12 ключей** (было 16): удалены `0TbNDT6sd4LV`, `c102`,
  `iLnluVA0693_`, `c110`; значения остальных 12 не изменились; новые 21.4/4.3 подтверждены stdout [112].
- **`tests/test_L02_01a–g`** адаптированы: ожидания numcheck → 12 ключей (old без `NUMCHECK_D_REMOVED|NUMCHECK_H_REMOVED`,
  удалённые 9 ключей отсутствуют); в g — `changed`/source_sha → подмножество/условие, sha всех 128 с ноутбуком,
  headless wait boxes `>= 13`, список 13 → подмножество + `len(boxes) >= 13`; TARGETS/негативы/protected/якоря сохранены.
  В a–f боксы уже были кумулятивными (contains/`>=`), cell-114 им не мешает.
- **Новый `tests/test_L02_01h.py`:** INV-L02-01H-01…05.
- `test_AI_core_untouched.py`, `test_P1_04/05/07_lecture.py`, `test_P1_06.py`, `test_ENV01.py` не менялись.
- `env/*`, `practice-kit/*`, `figures/l02`, `assets/*`, `tests/test_L01_*`, `l0104_registry.json`,
  Teacher/student/Lectoria, README/ADR не менялись.

## Команды и фактические результаты

Все прогоны — с `TEMP/TMP/TMPDIR` внутри `site_out/L02-01h`; AI-core — с `--basetemp` на коротком subst-пути.

| Команда | rc | Результат |
|---|---:|---|
| `python site/build_site.py` | 0 | 24 занятия, 503 слайда; l02 — 128 ячеек, 30 слайдов |
| `python env/build.py --check` | 0 | «Итог: 24 из 24 ok» |
| `pytest tests/test_L02_01h.py tests/test_L02_01g.py tests/test_L02_01f.py tests/test_L02_01e.py tests/test_L02_01d.py tests/test_L02_01c.py tests/test_L02_01b.py tests/test_L02_01a.py -q -k "not 05"` | 0 | **33 passed**, 8 deselected (33.41 с) |
| `pytest tests/test_L02_01a.py … tests/test_L02_01h.py -q` (финально, после отчёта) | 0 | **41 passed** (32.92 с; лог `site_out/L02-01h/pytest_final.log`) |
| `pytest tests/test_P1_04_lecture.py tests/test_P1_05_lecture.py tests/test_P1_07_lecture.py -q` | 0 | **11 passed** (0.74 с) |
| `pytest tests/test_AI_core_untouched.py -q --basetemp=R:\b` | 0 | **17 passed** (6.40 с) |
| `pytest tests/test_P1_06.py -q -m "not slow and not aggregator"` | 1 | **15 passed** + baseline `test_p106_practices_untouched` (p2..p7 blocks.json, не регрессия) |
| `pytest tests/test_ENV01.py -q -k diff_within_whitelist` | 1 | только давний F7 `.github/workflows/publish_versions.yml` (после коммита) |

Headless (в составе `test_l02_01h_04_build_and_headless`): **14 walkthrough-боксов** в порядке `cell-19`,
`cell-23`, `cell-40`, `cell-44`, `cell-49`, `cell-59`, `cell-67`, `cell-77`, `cell-85`, `cell-88`, `cell-93`,
`cell-99`, `cell-103`, `cell-114`; label «Что показывает вывод», у каждого label + 1 `<p>` (у 114 тоже);
21 `details.code-block`, 35 `.katex-display`, **overflow ровно `cell-32`**, 5 таблиц, 2 `.cell-interactive`,
frames/ranges=0, 0 kernel-URL, ошибок загрузки нет; в [111] `<img>` с `assets/l02_peeking.gif`, точным alt и
`width="100%"`; в [123]/[126] есть `<details>`, summary [126] — «Разбор»; [108]/[112] содержат изображения;
[125] с кодом/выводом на месте; новые фразы [105]/[110]/[114]/[116]/[121]/[122] видны, старые «занятие 09»/
«позже в курсе»/длинные URL в соответствующих ячейках отсутствуют.

## Замечания / baseline

- `test_p106_practices_untouched` — baseline-долг P1-09/P1-10.
- ENV58/ENV57c/V3 historical B03 — те же baseline-падения, что в a–g, не связаны с правками h; в целевом
  контуре h не запускались, ENV01 проверен после коммита.
- Синхронизация и merge — только в `L02-01z`; слой не влит в main.
