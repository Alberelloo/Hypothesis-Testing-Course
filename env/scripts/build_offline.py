"""Сборка офлайн-пакета «Лектория» (specs/ENV-02.md §F, задача ENV-02c). Только stdlib.

Собирает `dist/lectorium-offline-<версия>/`:

    wheelhouse/                 все колёса `env/requirements-kernel.txt` под целевую ОС/Python
                                (`pip download --only-binary :all: --platform/--python-version`)
    bundle/env/                 готовый бандл (копия `site_build/env`)
    env/serve.py                лаунчер ядра (копия репозитория) + env/jupyter_config.py
    requirements-kernel.txt     пины окружения ядра (= tests/requirements-tests.txt)
    README.md                   установка и запуск одной командой, процедура «пара без сети»
    manifest.json               версия, список колёс с name/version/sha256, платформа

Запуск без сети (из каталога пакета):

    pip install --no-index --find-links wheelhouse -r requirements-kernel.txt
    python env/serve.py --root bundle/env

Целевая платформа по умолчанию — ОС, на которой выполняется сборка; версия Python — 3.12
(пины ADR 0028/0037). Для кросс-сборки (например win_amd64/py3.12 с другой машины) —
флаги `--platform`/`--python-version`.
"""
import argparse
import hashlib
import json
import platform as _platform
import shutil
import subprocess
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path

PRODUCT = "Лекторий — офлайн-пакет"
SCHEMA_VERSION = 1
DEFAULT_PYTHON = "3.12"


# --------------------------------------------------------------------- helpers

def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_requirements(path):
    """`{name: version}` из файла пинов (`name==version`); комментарии/пустые строки пропущены."""
    pins = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        if line.startswith(("-", "--")):  # `-r …` / `--index-url …` в офлайн-файле недопустимы
            raise ValueError(f"requirements: недопустимая строка {raw!r}")
        if "==" not in line:
            raise ValueError(f"requirements: строка без пина {raw!r}")
        name, version = line.split("==", 1)
        pins[name.strip()] = version.strip()
    return pins


def default_platform():
    """Платформенный тег pip для ОС, на которой выполняется сборка."""
    sysname = _platform.system()
    machine = _platform.machine().lower()
    if sysname == "Windows":
        return "win_arm64" if machine in ("arm64", "aarch64") else "win_amd64"
    if sysname == "Darwin":
        return "macosx_11_0_arm64" if machine in ("arm64", "aarch64") else "macosx_10_9_x86_64"
    if machine in ("arm64", "aarch64"):
        return "manylinux_2_17_aarch64"
    return "manylinux_2_17_x86_64"


def wheel_meta(path):
    """`(name, version)` колеса из `*.dist-info/METADATA` (не парсим имя файла — надёжнее)."""
    with zipfile.ZipFile(path) as z:
        metas = [n for n in z.namelist() if n.endswith(".dist-info/METADATA")]
        if not metas:
            raise ValueError(f"колесо без METADATA: {path.name}")
        text = z.read(metas[0]).decode("utf-8", "replace")
    name = version = None
    for line in text.splitlines():
        if line.startswith("Name: "):
            name = line[len("Name: "):].strip()
        elif line.startswith("Version: "):
            version = line[len("Version: "):].strip()
    if not name or not version:
        raise ValueError(f"METADATA колеса без Name/Version: {path.name}")
    return name, version


def build_manifest(wheelhouse, *, version, python, platform, created=None):
    """Манифест офлайн-пакета: версия, список колёс с name/version/file/sha256."""
    created = created or datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
    wheels = []
    for p in sorted(Path(wheelhouse).glob("*.whl")):
        name, ver = wheel_meta(p)
        wheels.append({"name": name, "version": ver, "file": p.name, "sha256": _sha256(p)})
    wheels.sort(key=lambda w: w["name"].casefold())
    return {
        "schema_version": SCHEMA_VERSION,
        "product": PRODUCT,
        "version": version,
        "created": created,
        "python": python,
        "platform": platform,
        "wheel_count": len(wheels),
        "wheels": wheels,
    }


# --------------------------------------------------------------------- шаги

def download_wheels(req_path, dest, *, python_version, platform):
    """Все колёса `req_path` под `platform`/`python_version`, только бинарные (offline-ready)."""
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    abi = "cp" + python_version.replace(".", "")
    cmd = [
        sys.executable, "-m", "pip", "download",
        "--only-binary=:all:",
        "--platform", platform,
        "--python-version", python_version,
        "--implementation", "cp",
        "--abi", abi,
        "--dest", str(dest),
        "-r", str(req_path),
    ]
    print("+ " + " ".join(cmd), flush=True)
    r = subprocess.run(cmd)
    if r.returncode != 0:
        raise SystemExit(f"pip download завершился с кодом {r.returncode} (platform={platform}, "
                         f"python={python_version})")
    return sorted(p.name for p in dest.glob("*.whl"))


def copy_bundle(src, dst):
    """Копия готового бандла `site_build/env` → `bundle/env`."""
    src = Path(src)
    dst = Path(dst)
    if not (src / "manifest.json").is_file():
        raise SystemExit(f"бандл не найден в {src} — сначала соберите сайт (python site/build_site.py)")
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)


def copy_launcher(dst_env):
    """Лаунчер ядра: `env/serve.py` + `env/jupyter_config.py` (то, что нужно `python env/serve.py`)."""
    src = Path(__file__).resolve().parent.parent  # env/
    dst_env = Path(dst_env)
    dst_env.mkdir(parents=True, exist_ok=True)
    for name in ("serve.py", "jupyter_config.py"):
        shutil.copyfile(src / name, dst_env / name)


def _write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")


def write_readme(dest, *, version, python_version, platform):
    """README пакета: установка, запуск одной командой, процедура «пара без сети». """
    text = f"""# Лекторий — офлайн-пакет ({version})

Среда ведения занятий, работающая **без сети**. Пакет самодостаточен: колёса окружения ядра
в `wheelhouse/`, готовый бандл занятий в `bundle/env/`, лаунчер в `env/`.

Целевое окружение: Python {python_version}, платформа {platform} (пины — `requirements-kernel.txt`,
ADR 0028/0037). На машине должен быть установлен Python {python_version} той же архитектуры.

## Установка (один раз, без сети)

Из каталога пакета:

```bash
python -m venv .venv-kernel

# Windows
.venv-kernel\\Scripts\\activate
# macOS / Linux
# source .venv-kernel/bin/activate

pip install --no-index --find-links wheelhouse -r requirements-kernel.txt
```

`--no-index` гарантирует, что установка идёт только из `wheelhouse/` — сети не требуется.

## Запуск (одна команда)

```bash
python env/serve.py --root bundle/env
```

Поднимает `jupyter_server` на `127.0.0.1` (токен — `secrets.token_urlsafe(32)`), раздаёт бандл
и открывает главную «Лектория» — режим один, чтение: код в нём не запускается (ENV-26), выводы сохранённые. `Ctrl+C` останавливает сервер и ядро.

## Процедура «пара без сети» (приёмка ENV-10)

1. Отключите сетевой адаптер (или включите авиарежим).
2. Выполните установку и запуск выше — обе команды отрабатывают без сети.
3. На главной откройте занятие по названию (например `read.html#l06`): сохранённые выводы на месте, кнопок
   запуска в чтении нет. Затем в окне ведущего (`presenter.html`) нажмите **▶** на code-ячейке: ядро
   поднимается, ячейка исполняется, вывод совпадает с сохранённым, пометка «исполнено сейчас».
4. В занятии с виджетом (л05/л10) подвигайте слайдер `interact` — фигура меняется (кадры предрасчитаны при сборке).
5. Проверьте, что сервер слушает только loopback: `netstat -an | findstr <порт>` показывает
   `127.0.0.1:<порт>`, наружу порт не публикуется (ENV-46).
6. `Ctrl+C` — сервер и ядро останавливаются; файлы курса не изменялись.

## Состав

- `wheelhouse/` — все колёса окружения ядра (только бинарные, `--only-binary`), перечень и
  sha256 — в `manifest.json`;
- `bundle/env/` — бандл занятий (HTML/JS/CSS/vendor + `.ipynb` байт-в-байт);
- `env/serve.py` + `env/jupyter_config.py` — лаунчер ядра и закрытый конфиг (ADR 0037);
- `requirements-kernel.txt` — пины окружения ядра (= `tests/requirements-tests.txt`).
"""
    Path(dest).write_text(text, encoding="utf-8", newline="\n")


# --------------------------------------------------------------------- main

def main(argv=None):
    p = argparse.ArgumentParser(description="Сборка офлайн-пакета «Лектория» (ENV-02c)")
    p.add_argument("--version", default=datetime.now().strftime("%Y%m%d"),
                   help="версия пакета (по умолчанию YYYYMMDD)")
    p.add_argument("--bundle", default=None,
                   help="исходный бандл (по умолчанию SITE_BUILD_DIR/env или site_build/env)")
    p.add_argument("--out", default="dist", help="каталог вывода (по умолчанию dist/)")
    p.add_argument("--python-version", default=DEFAULT_PYTHON, help="целевая версия Python (3.12)")
    p.add_argument("--platform", default=None, help="целевой платформенный тег pip")
    p.add_argument("--skip-download", action="store_true",
                   help="не скачивать колёса — переиспользовать существующий wheelhouse/")
    args = p.parse_args(argv)

    platform_tag = args.platform or default_platform()
    req = Path(__file__).resolve().parent.parent / "requirements-kernel.txt"
    if not req.is_file():
        raise SystemExit(f"не найден {req}")

    bundle_src = Path(args.bundle) if args.bundle else default_bundle()
    out = Path(args.out) / f"lectorium-offline-{args.version}"
    wheelhouse = out / "wheelhouse"

    print(f"офлайн-пакет: {out}", flush=True)
    copy_bundle(bundle_src, out / "bundle" / "env")
    copy_launcher(out / "env")
    shutil.copyfile(req, out / "requirements-kernel.txt")

    if args.skip_download:
        if not wheelhouse.is_dir() or not any(wheelhouse.glob("*.whl")):
            raise SystemExit(f"--skip-download, но колеса не найдены в {wheelhouse}")
        print(f"wheelhouse переиспользован: {wheelhouse}", flush=True)
    else:
        download_wheels(req, wheelhouse, python_version=args.python_version, platform=platform_tag)

    manifest = build_manifest(wheelhouse, version=args.version, python=args.python_version,
                              platform=platform_tag)
    _write_json(out / "manifest.json", manifest)
    write_readme(out / "README.md", version=args.version, python_version=args.python_version,
                 platform=platform_tag)

    size = sum(f.stat().st_size for f in out.rglob("*") if f.is_file())
    print(f"готово: {manifest['wheel_count']} колёс, размер пакета {size / 1e6:.2f} МБ",
          flush=True)
    print(f"запуск: python env/serve.py --root {out / 'bundle' / 'env'}", flush=True)
    return 0


def default_bundle():
    """Исходный бандл: `SITE_BUILD_DIR/env`, иначе `site_build/env`."""
    import os
    base = os.environ.get("SITE_BUILD_DIR") or str(Path(__file__).resolve().parent.parent.parent / "site_build")
    return str(Path(base) / "env")


if __name__ == "__main__":
    sys.exit(main())
