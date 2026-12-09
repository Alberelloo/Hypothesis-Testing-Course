# Тестер · ENV-10 — две темы «Лектория» (светлая/тёмная)

**Задача:** ENV-10 (инварианты ENV-35…ENV-38) + ENV-58 (ENV-11: описание на главной не
обрывается посреди слова). Роль TESTER: тест на каждый инвариант, прогон серии, мутационная
проверка, сборка. Ветка `autonomous-merged`, HEAD `8d6267a`.

**Вердикт: SOME_FAIL** — все инварианты ENV-10 (ENV-35…38) и ENV-58 зелёные; единственный
красный тест в серии — `test_ENV01E_diff_within_whitelist`, дефект **не из ENV-10**, а из
ENV-12 (см. «Дефекты»).

---

## 1. Сводка

| Инвариант | Тест (`tests/test_ENV10.py`) | Статус |
|---|---|---|
| ENV-35 | `test_ENV35_both_themes_same_variable_set` | ✅ pass |
| ENV-36 | `test_ENV36_theme_switch_no_reload_and_persists` | ✅ pass |
| ENV-37 | `test_ENV37_iframe_outputs_get_theme_palette` | ✅ pass |
| ENV-38 | `test_ENV38_no_literal_colors_outside_palette` | ✅ pass |
| ENV-58 | `test_ENV58_about_not_truncated_mid_word` | ✅ pass |

**Прогон серии (docker `course-tests:latest`):**

- Быстрый набор (`-m "not slow"`, 6 файлов ENV): **57 passed, 1 failed, 10 deselected** (34.27 с).
  Единственный красный — `test_ENV01E_diff_within_whitelist` (дефект ENV-12, см. ниже).
- Медленный набор `tests/test_ENV02.py -m slow`: **10 passed, 3 deselected** (22.86 с).

**Сборка:** `python site/build_site.py` → rc 0; `lessons: 24`; `env: lessons 24, slides 493`.

**Мутационная проверка (в памяти, без правки файлов):** обе целевые проверки краснеют:
вставка обрыва слова → ENV-58 RED; вставка `M1` в разметку главной → ENV-59 RED.

---

## 2. Тесты по инвариантам

### ENV-35 — обе темы определяют одинаковый набор CSS-переменных

Парсится `env/css/app.css`: тело правила `:root, :root[data-theme="light"]` и
`:root[data-theme="dark"]`; извлекаются ключи `--var`; множества сверяются на равенство.

```python
def test_ENV35_both_themes_same_variable_set():
    css = _src("env", "css", "app.css")
    light = _rule_body(css, re.compile(r':root\s*,\s*:root\[data-theme="light"\]'))
    dark = _rule_body(css, re.compile(r':root\[data-theme="dark"\]'))
    light_keys = _var_keys(light)
    dark_keys = _var_keys(dark)
    assert light_keys and dark_keys
    assert light_keys == dark_keys, (
        f"только light={sorted(light_keys - dark_keys)}, "
        f"только dark={sorted(dark_keys - light_keys)}")
```

**Лог:** `test_ENV35_both_themes_same_variable_set PASSED` (входит в 57 passed).
Обе темы определяют по 23 переменные: `--bg, --bg-soft, --panel, --text, --muted, --border,
--accent, --accent-soft, --code-bg, --stderr, --shadow, --radius, --font, --mono, --figure-bg,
--tok-comment, --tok-keyword, --tok-string, --tok-number, --tok-title, --tok-built-in,
--tok-meta, --tok-literal`. Расхождений 0.

### ENV-36 — переключение без перезагрузки, сохранение, обработчик на 4 страницах, `?theme=`

Проверяется `env/js/theme.js` и entry-модули 4 страниц:

```python
def test_ENV36_theme_switch_no_reload_and_persists():
    js = _src("env", "js", "theme.js")
    for banned in ("location.reload", "location.assign", "location.replace", "location.href"):
        assert banned not in js, banned
    assert "window.location" not in js
    assert "lectorium.theme.v1" in js
    assert "localStorage.getItem" in js and "localStorage.setItem" in js
    assert "URLSearchParams(location.search).get('theme')" in js
    for entry in ENTRY_JS:   # index/read/audience/presenter .js
        assert "initTheme()" in _src("env", "js", entry)
        assert "./theme.js" in _src("env", "js", entry)
    for name in FOUR_PAGES:
        assert 'class="theme-toggle"' in _src("env", name)
    assert "querySelectorAll('.theme-toggle')" in js
    assert "addEventListener('click'" in js
```

**Лог:** `test_ENV36_theme_switch_no_reload_and_persists PASSED`.

### ENV-37 — iframe-выводы получают палитру текущей темы

`env/js/render.js`: `HTML_OUT_VARS` перечисляет переменные палитры, `htmlOutStyle` инжектит
их в `:root` srcdoc и `color-scheme` по `data-theme` (а не по `prefers-color-scheme` ОС).

```python
def test_ENV37_iframe_outputs_get_theme_palette():
    r = _src("env", "js", "render.js")
    m = re.search(r"HTML_OUT_VARS\s*=\s*\[(.*?)\]", r, re.S)
    assert m
    for v in ("--bg", "--text", "--muted", "--border", "--accent", "--panel"):
        assert f"'{v}'" in m.group(1), v
    assert "color-scheme" in r
    assert "getAttribute('data-theme')" in r
    assert ":root{" in r
    assert "color-scheme: ' + scheme" in r
```

**Лог:** `test_ENV37_iframe_outputs_get_theme_palette PASSED`.

### ENV-38 — нет литералов цвета вне блоков определения палитры

Блоки палитры (`:root, :root[data-theme="light"]`, `:root[data-theme="dark"]`,
`@media (prefers-color-scheme: dark)`) вырезаются из `app.css`; весь `html-output.css` — «вне
палитры». В оставшемся тексте ищутся `#fff/#ffffff/#000/#000000/white/black` (с защитой от
ложного срабатывания на свойстве `white-space`).

```python
FORBIDDEN = re.compile(
    r"#(?:fff(?:fff)?|000(?:000)?)(?![\da-f])|(?:white|black)(?![-a-z0-9])",
    re.IGNORECASE)

def test_ENV38_no_literal_colors_outside_palette():
    for path in (("env", "css", "app.css"), ("env", "css", "html-output.css")):
        css = _src(*path)
        spans = _palette_spans(css) if path[-1] == "app.css" else []
        outside = _outside_text(css, spans)
        bad = [f"строка {outside[:m.start()].count(chr(10))+1}: {m.group(0)!r}"
               for m in FORBIDDEN.finditer(outside)]
        assert not bad, f"{'/'.join(path)}: литералы цвета вне палитры: {bad}"
```

**Лог:** `test_ENV38_no_literal_colors_outside_palette PASSED`. Единственный белый литерал
вне ограничения — `--figure-bg: #ffffff` **внутри** блоков палитры (разрешён инвариантом).

### ENV-58 — описание на главной не обрывается посреди слова

На данных манифеста: если `about` обрезан (оканчивается `…`), то его префикс — начало полного
первого предложения из README, а следующий символ полного предложения — пробел/конец (не буква).

```python
def test_ENV58_about_not_truncated_mid_word(built_site):
    for l in _manifest(built_site)["lessons"]:
        about = l["about"]
        readme = (ROOT / l["folder"] / "README.md").read_text(encoding="utf-8").replace("\r\n", "\n")
        full = env._first_sentence(_about_source_line(readme), 10 ** 6)
        if about.endswith("…"):
            base = about[:-1]
            assert full.startswith(base), (l["slug"], about, full)
            nxt = full[len(base):len(base) + 1]
            assert not nxt or nxt.isspace(), (l["slug"], about, repr(nxt))
        else:
            assert about == full, (l["slug"], about, full)
```

**Лог:** `test_ENV58_about_not_truncated_mid_word PASSED` (24 занятия).

---

## 3. Мутационная проверка (в памяти, без правки файлов на диске)

Скрипт в `%TEMP%` загружает `env/build.py`, берёт реальное описание занятия и `env/js/index.js`,
мутирует их в памяти и прогоняет предикаты тестов.

```
== ENV-58 mutation: mid-word cut ==
about: 'Занятие знакомит с экосистемой Python для прикладной статистики и последовательно демонстрирует технику бутстрепа на…'
full : 'Занятие знакомит с экосистемой Python для прикладной статистики и последовательно демонстрирует технику бутстрепа на практических примерах.'
en58_ok(original): PASS
mutated about: 'Занятие зна…'
en58_ok(mutation): RED (caught): mid-word cut

== ENV-59 mutation: M1 in main-page markup ==
en59_js (no 'textContent = block.id'): RED (caught)
en59_short (no code M\d in short): RED (caught)
```

ENV-58 (мой тест) и ENV-59 (существующий тест в `tests/test_ENV11.py`) краснеют на целевых
мутациях. Дефектов тестов не выявлено, правок не потребовалось.

---

## 4. Логи прогона

### Быстрый набор (`-m "not slow"`, docker `course-tests:latest`)

```
..................F.......................................               [100%]
=================================== FAILURES ===================================
______________________ test_ENV01E_diff_within_whitelist _______________________
E   AssertionError: файл вне белого списка: reports/coder-ENV-12.md
E       где False = any(<generator ...>)  (tests/test_ENV01.py:487)
=========================== short test summary info ============================
FAILED tests/test_ENV01.py::test_ENV01E_diff_within_whitelist - AssertionErro...
1 failed, 57 passed, 10 deselected in 34.27s
```

### Медленный набор (`tests/test_ENV02.py -m slow`, docker `course-tests:latest`)

```
..........                                                               [100%]
10 passed, 3 deselected in 22.86s
```

### Сборка (`python site/build_site.py`, docker `course-tests:latest`)

```
lessons: 24
playbook pages: 5
bank pages: 9
env: lessons 24, slides 493
EXIT=0
```

---

## 5. Дефекты

| # | Приоритет | Файл / строка | Ожидание | Факт |
|---|---|---|---|---|
| D1 | **P1** (ломает охранный тест ENV-01-E) | `tests/test_ENV01.py` — белый список `ALLOWED_RX` (строки 444–479) | Все файлы с ENV-01 base покрыты белым списком | `reports/coder-ENV-12.md` (коммит `8d6267a`, задача ENV-12) не покрыт: нет правила `^reports/.*ENV-12.*\.md$` |

**Корневая причина D1:** кодер ENV-12 закоммитил отчёт `reports/coder-ENV-12.md`, но не
добавил в `ALLOWED_RX` теста `test_ENV01E_diff_within_whitelist` правило для отчётов ENV-12.
Это дефект задачи **ENV-12**, а не ENV-10: все файлы, которые добавляет ENV-10
(`tests/test_ENV10.py`, `reports/*ENV-10*.md`), белым списком уже покрыты.

**Рекомендация (вне моего объёма, т.к. разрешено править только `tests/test_ENV10.py` и
этот отчёт):** добавить в `ALLOWED_RX` строку `r"^reports/.*ENV-12.*\.md$"`.

---

## 6. Ограничения, соблюдённые при работе

- Изменены только `tests/test_ENV10.py` (новый) и `reports/tester-ENV10.md`.
- `env/**`, `site/build_site.py`, `.ipynb`, `ai-track/` не менялись.
- Браузер и Node не запускались; ноутбуки не исполнялись (тесты ENV-10 — статические).
