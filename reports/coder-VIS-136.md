# VIS-136 — кодер: отчёт

**Задача:** не показывать индикатор `.deck-overflow` до `document.fonts.status === 'loaded'`.
**Спека:** `specs/VIS-136.md`. **База:** `autonomous-merged`, HEAD `0d84954` (коммит спеки; база байт-равенства — `c8ed12f`).

## Что сделано

- **Т.1 `env/js/deck.js:353`:** условие пометки заменено на
  `if (contentOverflow() && (!document.fonts || document.fonts.status === 'loaded')) {`.
  Строки `:354-359` (создание `mark`), `autoShrink()` (`:352`) и `awaitSlideFonts();` (`:360`) не
  изменены; `autoShrink`/`contentOverflow`/`fit` и три функции VIS-135 байт-равны `c8ed12f`.
  До `loaded` пометка не создаётся; после `fonts.ready`/`loadingdone` `refreshSlideAfterFonts()` →
  `renderSlide()` создаёт её по факту. CSS/`.deck-error` не тронуты, таймаут-фолбэк не вводился.
- **Т.2 `tests/test_VIS136.py` (новый):** свои helper'ы (CDP/замер/`_js_function_body`), фикстура
  `built_site` из `conftest.py`, инфраструктура `test_ENV26`, без браузера — `skip`; факты —
  `site_out/vis136/` (ignored). Тесты: структурный страж + мутанты (показ до `ready`, `&& false`,
  удаление `contentOverflow()`, подмена `status`, правка `autoShrink`/функций VIS-135); холодный 16-14
  (шрифты придержаны: до `ready` `fonts == 'loading'`, индикатора нет, `contentBottom 862 > 832`;
  после `ready` 48/24, `contentBottom 803 <= 832`, индикатор `false`, URL сохранён); холодный 02-19
  (60/32, без переполнения/индикатора); холодный 02-1 (до `ready` индикатора нет, после — переполнение
  и индикатор `true`); тёплый путь 02-1 и l11[5] (индикатор `true`); поведенческие детекторы (а) и (б);
  границы диффа `VIS-136:` и стражи (`tests/test_VIS09d.py` байт-равен `c8ed12f`, `tests/test_VIS09b.py`
  изменён только в `_open_slide`, `tests/test_VIS09e/09f.py` — только разрешённые Т.3 места,
  `test_ENV01.py` — +8/-0 от `7edd436` и +14/-0 от `8ebcf37`, блоки VIS-09e/09f/135/136 по одному разу).
  Ожидаемые кегли — из `design/tokens.json`; литерала числа слайдов нет (ENV-181); импорта сборщика
  сайта нет.
- **Т.3 ре-бейзлайн и регресс (точечно, без ослабления):**
  - `tests/test_VIS135.py`: детектор нейтрализованного пересчёта переведён с холодного 16-14 на
    холодный 02-19 (fallback 56/28 вместо 60/32); `_env01_problems` ждёт `VIS135_NEW_RX ∪ VIS136_NEW_RX`
    и `+8/-0` от `7edd436`, точные строки блока VIS-136 (4 шаблона без комментариев); `FROZEN_TEST_FILES`
    — только `tests/test_VIS09d.py`, для `tests/test_VIS09b.py` — ограниченная проверка «изменена только
    `_open_slide`» (`_FONT_FACTS_JS` и VIS-28/29 байт-равны `7edd436`); мета-стражи
    `_vis09e_rebaseline_problems`/`_vis09f_rebaseline_problems` расширены на точные дельты Т.3
    (`VIS136_ENV01_RX/EXTRAS`, `_VIS09B_ALLOWED_FNS`/`VIS09B_ALLOWED_FNS` + `fn:_open_slide`,
    счётчик VIS-134 `(10,0)→(14,0)`); литералы мутантов обновлены; докстринг `:21-26` исправлен
    (09b/09d байт-равны только до VIS-136; 09e/09f — ограниченный ре-бейзлайн); добавлены мутанты:
    удаление/дублирование строки VIS-136, комментарий в блоке VIS-136, снятие ожидания шрифтов в
    `_open_slide`, правка VIS-28/29, снятие `fn:_open_slide` из allowlist 09e/09f.
  - `tests/test_VIS09b.py::_open_slide`: добавлено ожидание
    `env26._wait(cdp, "document.fonts.status === 'loaded'", timeout=20)`; assertions,
    `_FONT_FACTS_JS`, `test_vis28_29…` не менялись.
  - `tests/test_VIS09e.py`: `_VIS09B_ALLOWED_FNS` += `'fn:_open_slide'`; добавлены
    `VIS136_ENV01_RX` (4 шаблона) и `VIS136_ENV01_EXTRAS` (4 строки); `_env01_guard_problems`: ветка
    `7edd436` — `+8/-0`, ветка `8ebcf37` — `+14/-0`, блок VIS-136 проверяется ровно по одному разу.
  - `tests/test_VIS09f.py`: `VIS09B_ALLOWED_FNS` += `'fn:_open_slide'`; VIS-134 — комментарий и
    `_line_diff_counts(base_env01, cur_env01) == (14, 0)`.
  - `tests/test_ENV01.py`: +3 строки (`tests/test_VIS136.py`, отчёты ролей, циклы VIS-136; строка
    `^specs/VIS-136\.md$` уже в коммите спеки) — без комментариев; итого от `7edd436` +8/-0, от
    `8ebcf37` +14/-0.
- **Т.4 `tests/README.md`:** запись после `:479` (VIS-136). `env/README.md` и ADR не менялись.

## Проверки (логи)

- **Chrome нативно, `tests/test_VIS136.py -k browser`:**
  `6 passed, 3 deselected in 28.19s` (лог — `%TEMP%\vis136-chrome-136.log`).
  Факты (`site_out/vis136/`):
  - холодный 16-14: до `ready` — `48px/24px`, `contentBottom 862 > bodyClientHeight 832`,
    `indicator false`, `fonts loading`; после `ready` — `48px/24px`, `contentBottom 803`,
    `bodyScrollHeight 832`, `indicator false`, `?view=slides&slide=14#l16`.
  - холодный 02-19: до `ready` — `56px/28px`, `indicator false`; после — `60px/32px`,
    `contentBottom 795 <= 821`, `indicator false`, URL сохранён.
  - холодный 02-1: до `ready` — `indicator false`, `contentBottom 954 > 832`; после — `contentBottom 921 > 832`,
    `indicator true`, URL сохранён.
  - тёплый путь: 02-1 — `indicator true` (`?view=slides&slide=1#l02`); l11[5] — `indicator true`
    (`?view=slides&slide=5#l11`).
  - поведенческие детекторы: «показ до ready» — до `ready` `indicator true`; «никогда не показывать» —
    после `ready` `indicator false` при переполнении.
- **Chrome нативно, регресс `tests/test_VIS135.py tests/test_VIS09b.py -k browser`:**
  `10 passed, 33 deselected in 36.98s` (лог — `%TEMP%\vis136-chrome-135-09b.log`).
- **Сборка сайта:** `site/build_site.py` → rc 0, `env: lessons 24, slides 513`;
  `design/build_tokens.py --check` → rc 0 (`design/tokens.json: OK`).
- **Docker:** целевой прогон
  `tests/test_VIS136.py tests/test_VIS135.py tests/test_VIS09b.py tests/test_VIS09d.py tests/test_VIS09e.py tests/test_VIS09f.py tests/test_ENV01.py -q -m "not slow" -p no:cacheprovider -rfEs`
  после коммита (граничный тест VIS-136 требует коммит задачи в окне `0d84954..HEAD`):
  `89 passed, 28 skipped in 242.88s (0:04:02)` (лог — `%TEMP%\vis136-docker.log`; браузерные skip —
  в контейнере нет headless-браузера, они покрыты прогонами Chrome нативно).
