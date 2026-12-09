# ENV-02c — офлайн-пакет и запуск одной командой (кодер)

**Задача:** ENV-02c · **Спека:** `specs/ENV-02.md` (раздел F, инварианты ENV-48/ENV-10) · **Дата:** 2026-12-10
**Ветка:** autonomous-merged · **Базовый коммит:** 8d6267a (ENV-02a/02b уже на месте)

Реализован офлайн-пакет «Лектория»: пины окружения ядра, сборщик `build_offline.py` (stdlib),
wheelhouse колёс под целевую ОС/Python, манифест с sha256, README установки/запуска и процедура
«пара без сети». Тесты ENV-48 (структурный) и ENV-10 (офлайн-запуск) — `tests/test_ENV02c.py`.

## 1. Что сделано

### 1.1 `env/requirements-kernel.txt`
Пины окружения ядра = `tests/requirements-tests.txt` (полное замыкание: научный стек +
`jupyter_server==2.21.2` + `ipykernel==7.4.0` + `ipywidgets==8.1.9`, 141 пакет). Файл
**сгенерирован** копированием `tests/requirements-tests.txt` (не набран руками); синхронизация
держится тестом `test_ENV48_requirements_kernel_matches_tests` (одинаковый набор пакетов и версии).

### 1.2 `env/scripts/build_offline.py` (только stdlib)
Одна команда собирает `dist/lectorium-offline-<версия>/`:

- `wheelhouse/` — все колёса `requirements-kernel.txt` через
  `pip download --only-binary=:all: --platform <ОС> --python-version 3.12 --implementation cp --abi cp312`
  (кросс-сборка под целевую ОС/Python; по умолчанию — ОС машины сборки и Python 3.12);
- `bundle/env/` — копия готового бандла `site_build/env`;
- `env/serve.py` + `env/jupyter_config.py` — лаунчер ядра (то, что нужно `python env/serve.py`);
- `requirements-kernel.txt` — копия пинов;
- `README.md` — установка/запуск и процедура «пара без сети»;
- `manifest.json` — версия, платформа, список колёс с `name`/`version`/`file`/`sha256`
  (имя и версия читаются из `*.dist-info/METADATA` колеса, sha256 — `hashlib`).

Флаги: `--version` (по умолчанию `YYYYMMDD`), `--bundle`, `--out` (по умолчанию `dist/`),
`--python-version` (3.12), `--platform`, `--skip-download` (переиспользовать wheelhouse).

### 1.3 `env/README.md` — раздел «Офлайн-пакет и „пара без сети“ (ENV-02c)»
Точная последовательность для чистой машины: сборка пакета → `python -m venv` →
`pip install --no-index --find-links wheelhouse -r requirements-kernel.txt` →
`python env/serve.py --root bundle/env`. `--no-index` гарантирует установку только из wheelhouse.

### 1.4 Тесты — `tests/test_ENV02c.py`
- `test_ENV48_requirements_kernel_matches_tests` — набор и версии пакетов равны `tests/requirements-tests.txt`;
  ключевые пины `jupyter_server 2.21.2` / `ipykernel 7.4.0` / `ipywidgets 8.1.9`.
- `test_ENV48_requirements_kernel_no_index_directives` — в пинах нет `--index-url`/внешних URL.
- `test_ENV48_manifest_wheelhouse_sha256_and_version` — манифест офлайн-пакета содержит версию и все
  колёса с `sha256` (синтетические колёса, stdlib `zipfile`; настоящая загрузка — не тест).
- `test_ENV48_wheelhouse_no_external_index` — wheelhouse только `.whl`, в манифесте нет внешних URL.
- `test_ENV10_bundle_no_external_domains` — повтор ENV-01-A: в бандле 0 `http(s)://` в ассетах.
- `test_ENV10_offline_readme_no_index_install` — README пакета содержит `--no-index --find-links`,
  `--root bundle/env`, без внешних URL.
- `test_ENV10_serve_starts_without_static` (slow) — `serve.py --no-browser --no-static` поднимает ядро
  (`LECTORIUM_READY`, `/api/status` 200, только 127.0.0.1, без статического сервера).

Правки в `tests/test_ENV01.py` — только `ALLOWED_RX += tests/test_ENV02c.py, .gitignore` (белый список
diff-инварианта ENV-01-E).

## 2. Сборка офлайн-пакета (фактический замер)

```
python env/scripts/build_offline.py --platform win_amd64 --python-version 3.12
```

Результат — `dist/lectorium-offline-20261210/`:

| Метрика | Значение |
|---|---|
| Размер пакета | **280,91 МБ** (280 913 599 Б) |
| wheelhouse/ | 195,13 МБ, **143 колеса** |
| bundle/env/ | 85,74 МБ |
| Колёс из `requirements-kernel.txt` | 141 |
| Дополнительные транзитивные (Windows) | `colorama 0.4.6`, `pywinpty 3.1.2` |
| Ключевые версии | `jupyter_server 2.21.2`, `ipykernel 7.4.0`, `ipywidgets 8.1.9` |
| sha256 `manifest.json` | `90FCC8DAA05C15BE3D6D8676A79B42C8B5FE1336683F3BC54FF22BD8DECE53E6` |

Колёса — только бинарные (`--only-binary=:all:`), под `win_amd64`/cp312. Два лишних колеса —
честное замыкание Windows-маркеров (`jupyter_server` тянет `pywinpty`, `ipython` на Windows — `colorama`);
на Linux их не будет (маркеры `sys_platform == "win32"`), поэтому wheelhouse чуть шире пинов. Манифест
содержит все 143 колеса с sha256; sha256 проверен (спот-чек `jupyter_server` совпадает с файлом).

## 3. Запуск одной командой и «пара без сети»

Установка (один раз, без сети), из каталога пакета:

```bash
python -m venv .venv-kernel && .venv-kernel\Scripts\activate    # Windows
pip install --no-index --find-links wheelhouse -r requirements-kernel.txt
```

Запуск (одна команда):

```bash
python env/serve.py --root bundle/env
```

**Процедура «пара без сети» (ENV-10):** отключить сетевой адаптер → установка и запуск выше →
занятие открывается, ядро поднимается (`LECTORIUM_READY`), ячейка исполняется; сервер слушает только
`127.0.0.1`. Сетевая изоляция (отключение адаптера) в pytest не выполняется — её нельзя честно
изолировать в контейнере; офлайн-свойство обеспечивается loopback-привязкой (ENV-46), отсутствием
внешних доменов в бандле (ENV-10/ENV-01-A) и установкой `--no-index`. Ручная процедура — в
`env/README.md` и `README.md` пакета.

## 4. Прогоны

- `python site/build_site.py` → **rc 0**, `lessons: 24`, `env: lessons 24, slides 493`.
- `pytest tests/test_ENV02c.py` (Docker `course-tests:latest`, fast+slow) → **7 passed in 12.27s**
  (ENV-48 ×4, ENV-10 static ×2, ENV-10 serve slow).
- Fast (`-m "not slow"`) на серии `test_ENV01/02/02c/06/07/11` → **58 passed, 11 deselected, 1 failed**.
  Единственный падающий тест — `test_ENV01E_diff_within_whitelist`, и это **предсуществующий дефект
  других задач, не ENV-02c**: в белом списке нет `reports/coder-ENV-12.md` (задача ENV-12, коммит 8d6267a)
  и `reports/tester-ENV10.md` (отчёт тестера ENV-10, коммит ca0d616; имя файла без дефиса не покрывается
  `reports/.*ENV-10.*\.md`). Тесты ENV-02c (и все прочие) зелёные; файлы ENV-02c добавлены в `ALLOWED_RX`
  корректно (`tests/test_ENV02c.py`, `.gitignore`).

## 5. Что осталось (вне 02c)

- Ручная приёмка «пара при отключённой сети» на чистой машине заказчика (процедура в README).
- Демо M1 заказчику (гейт M1) — за пределами кодерской задачи.
- Не трогались: `.ipynb`, `site/build_site.py`, `ai-track/`, часы, паспорта, ядро занятий
  03/07/12/15/П1–П2; `tests/test_ENV01.py` — только `ALLOWED_RX` (+2 строки).

## 6. Границы соблюдены

Менялись: `env/scripts/**` (новый), `env/requirements-kernel.txt` (новый), `env/README.md` (раздел),
`tests/test_ENV02c.py` (новый), `tests/test_ENV01.py` (ALLOWED_RX), `.gitignore` (`dist/`),
`reports/coder-ENV-02c.md`. `env/serve.py` не менялся (запуск `--root <bundle>` уже был).
`dist/` и `wheelhouse/` — в `.gitignore`, не коммитятся.
