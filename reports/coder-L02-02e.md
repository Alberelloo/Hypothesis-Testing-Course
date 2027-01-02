# L02-02e — отчёт кодера

**Спека:** `specs/L02-02e.md` v1.3 (решение оркестратора: p106 `changed` = **53**, список §5.2 + `[46] 2GdBVwDU2DAP`). База `bf946f01`, ветка `l02-02`. Main/Teacher/student/Lectoria не менялись; push не выполнялся.

## Что сделано

- **[35] `6Ef-yx3Tjbls`**: удалена ровно print-строка MDE; target len **4717**, sha `6845e74f13e8a2b63dd8b91806541385aa54eb14d1588c54f6186864726ef715`; `return float(mde)` сохранён; outputs `[]`.
- **[40] `F5iuu1ofk41B`**: новый verdict-бокс len **649**, sha `9ccf9bf75bdcc6ebbbfd052f59eee511655ead3f4c3de5eb6f9a77ba71560ea0`: label, 3 bullet I рода → II рода → Мощность теста, plain-абзац «Критическое значение…» вне бокса; без FPR/A/A/A/B.
- **Split [44]**: новая markdown `mde-effect-takeaway` на индексе **43** (len 214, sha `275ce3de…14957`, metadata `{id}`, outputs `[]`, не ATX); остаток MDE-текста в [45] `25FE4zGfdhzl` (len 771, sha `7a10a5e8…20e75`). Порядок: 42 c34 → 43 new → 44 uTzY → 45 25FE → 46 2GdB → 47 PPG → 48 H3b → 49 ZM2.
- **[45]→[46] `2GdBVwDU2DAP`**: source — одна строка `mde = calculate_and_plot_mde(n=1000, sigma=1.5, alpha=0.05, target_power=0.8)` (len 77, sha `a0d9dd21…1e973c`); outputs — ровно один `display_data` с PNG (base64 сохранён), stream/execute_result удалены; execution_count=7, metadata `{id}` сохранены.
- **Удалены** `[47] c39`, `[48] c40`, `[49] v3-02-sample-size` целиком; c34 [42] и его widget-view сохранены; [46] old PPG не тронут (новый 47). В ноутбуке/исходниках нет `conversion_sample_size`, `sample_size_calculator`, `SAMPLE_SIZE_SUMMARY`, `115 520`, `57 760`, «Калькулятор для конверсии», `0.16679780437430508`, `MDE ≈ 0.167`.
- Итог: **125 cells, 29 slides, 22 code, 1 interact ([42] c34), 13 боксов** (`cell-19,23,40,43,57,65,74,82,85,90,96,100,111`; cell-40 label+UL 3 без `<p>`-тела, cell-43 label+1 `<p>`), 20 codeBlock, 34 katex, 5 таблиц, TOC 25 (как d), 9 d-флагов `toc:false` на новых индексах, overflow-baseline ровно `{cell-32 955/874, cell-47 994/906}`; build rc0 `24/502`; env-check 24/24.
- **`tests/l0201_registry.json`**: 125 cells; source sha изменён относительно d у [35],[40],[43],[45],[46]; metadata_sha — только у новой [43]; notebook_meta без изменений; `ported_outputs={}`.
- **`tests/p106_registry.json`**: `changed` = **53** (список §5.2 v1.3 + `46`); [46] source 148→77 sha `a0d9dd21…` vs before `3d8dd5e4…`, `changed=true`; `after_cells=125`, `only_removed=49`, `before_cells=173`, slideshow 64/0/19, `vis_ids` 9, `ids_after`/`cells` 125; new 43 `before_sha256=None`, `changed=true`; `total_visible=1750`, `total_slides=502`, l02 125/29; visible_sha `fb861c86…19c1`; slides_sha `f62e1925…c67b2` фактический (изменился из-за сдвига индексов ячеек в списках слайдов; сами 29 слайдов/заголовки не менялись); `numcheck_before["02"]` — фактический пересчёт **13 ключей**: `OUs12ravYdAN ["150","90"]`, `oXITCJx9DuiD ["17","81","82"]`, `l02-sources` с `"12"`,`"17"` (24 значения), остальные без изменений; `PsZii5EdGQID` отсутствует.
- **Тесты:** `test_L02_01a…h`, `test_L02_02a…d` приведены к кумулятивному контракту e (тонкие обёртки над общими проверками `test_L02_02e`: targets, structure, registries, headless, boundaries; у `test_L02_01d` добавлен отдельный numcheck-тест — итого 41 по a–h). Новый **`tests/test_L02_02e.py`** — INV-L02-02E-01…05: [40]/3 bullet/без FPR; split MDE 43/45; [35] target; [46] PNG-only; удаление калькулятора; структура/125/22/1/29; реестры/53/13; headless DOM122/13 боксов/overflow {cell-32,cell-47}/TOC25; границы.
- P1_04/05/07_lecture, AI-core P107, ENV40, env, refs.toml, README, assets, practice-kit не менялись.

## Проверки

TEMP/TMP/TMPDIR — `site_out/L02-02e/tmp`; AI-core — короткий subst-basetemp + `core.longpaths`.

| Команда | rc | Результат |
|---|---:|---|
| `python site/build_site.py` | 0 | `env: lessons 24, slides 502`; l02.json 125/29 |
| `python env/build.py --check` | 0 | 24/24 ok |
| `pytest L02_02e + L02_02d + L02_02c + L02_02b + L02_02a + L02_01a…h -q` | см. финальный лог | ожидается 66 passed |
| P1-контур | см. финальный лог | P1_04/05/07_lecture зелёные; P1_07_teacher/P1_06 baseline main |
| AI-core / Q17 / ENV01 / ENV40 | см. финальный лог | baseline main, без новых падений |

**Примечание:** `slides_sha256` в e фактически `f62e1925…c67b2`, а не равен d: в `l02.json` элементы `slides[].cells` содержат числовые индексы ячеек, и после вставки/удаления они сдвинулись (число слайдов 29 и их заголовки не изменились). Это соответствует требованию «пересчитать фактически».


## Решения оркестратора v1.3–v1.5 и финальные результаты

- **v1.3:** p106 `changed` = **53** = список §5.2 + `[46] 2GdBVwDU2DAP` (source old 148→new 77, sha `a0d9dd21…1e973c` vs before `3d8dd5e4…`). Фактически пересчитано.
- **v1.4:** `details.code-block` после e = **20** (удалённый c40 тоже был code-block: 22 code/1 interact/20 codeBlocks). `slides_sha256` в e фактический `f62e1925…c67b2` (изменился из-за сдвига числовых индексов в `slides[].cells`; 29 слайдов и заголовки не менялись).
- **v1.5 (разрешённая точечная адаптация стражей):**
  - `tests/test_P1_06.py`: `test_p106_cells_registry` — new-cell-aware формула для 02: `after = before − only_removed + len(new)` = 173−49+1=125, новый id `mde-effect-takeaway`, `before_sha256=None`; агрегаты `sum(only_removed)=347`, `sum(after_cells)=1279`; в `test_p106_ported_cells` — удалена запись удалённого `c40`: ported 33→32, archetype 8→7 (color 25); остальные проверки/уроки не менялись;
  - `tests/test_P1_05_lecture.py::test_i3`: len 127→125; упорядоченный id-список = base без `b15-session-break,c39,c40,v3-02-sample-size` + `mde-effect-takeaway` после c34; protected SHA/негативы/17-32/l0201 не менялись;
  - `tests/test_P1_07_lecture.py::test_only_cells...`: len 127→125 и тот же id-список; HEADINGS/normalized/details/refs не менялись;
  - `tests/test_AI_core_untouched.py`: `len(now["cells"]) == 125` (было 127); P107_CELLS/P107_BASE/остальные тесты не менялись.
- P1_04/P1_09/ENV40/env/refs/README/practice-kit не менялись. `tests/p106_registry.json` `ported` для лекции 02 сдвинут под новые индексы (c40 удалён, у сдвинутых записей сохранён `base_i` старого индекса).

| Команда | rc | Результат |
|---|---:|---|
| `pytest L02_02e…02a + L02_01a…h -q` | 0 | **66 passed** (38.65 с) |
| `pytest P1_04_lecture P1_05_lecture P1_07_lecture -q` | 0 | **11 passed** (0.52 с); L02+P1 = **77** |
| `pytest P1_09_tools.py -q` | 0 | **5 passed** (5.06 с) |
| `pytest P1_06.py -q -m "not slow and not aggregator"` | 1 | **12 passed, 4 failed** — baseline main (cells_registry 03, reading_model l03, p106_p105_refs, practices_untouched; 7.48 с) |
| `pytest test_AI_core_untouched.py -q --basetemp=…` (`core.longpaths`) | 1 | **16 passed, 1 failed** — baseline `test_inv_1_core_bytes_equal_base` (4.27 с) |
| `pytest Q17::test_q17_cells_on_head_equal_q17_rev -q` | 0 | **1 passed** (5.37 с) |
| `python site/build_site.py` / `python env/build.py --check` | 0 / 0 | `env: lessons 24, slides 502` / 24/24 ok |
| `pytest test_ENV01.py -q -k diff_within_whitelist` | 1 | только давний F7 `.github/workflows/publish_versions.yml` |
