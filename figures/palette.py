"""figures/palette.py — палитра фигур из design/tokens.json. Сгенерировано design/build_tokens.py, руками не править.

Константы — те же значения, что переменные светлой и тёмной темы env/css/app.css (перенос VIS-01, ADR 0047 D1).
В VIS-01 константы читает только figures/fix_dark_svg.py — импортом по пути
(Path(__file__).with_name("palette.py") через importlib): это надёжно и в прогоне figures/runner.py
(Docker монтирует репозиторий в /work), и в тестах, грузящих модуль по файлу. figures/restyle.py и
figures/restyle_gif.py пока держат собственные литералы, равные токенам (ENV-28/46), и перейдут на эти константы
в VIS-02b (ADR 0047 D1/D7). Изменение: правка design/tokens.json → python design/build_tokens.py → коммит
сгенерированных файлов.
"""

DARK_TEXT = "#e8eaed"      # themes.dark.text
DARK_MUTED = "#9aa3af"     # themes.dark.muted
DARK_BORDER = "#2b313a"    # themes.dark.border
DARK_PLATE = "#181c22"     # themes.dark.bg-soft (подложка подписи)
DARK_BG = "#111418"        # themes.dark.bg
THEME_TEXT = "#262626"     # figure.light.text (цвет текста стиля seaborn whitegrid)
LIGHT_FILLS = ("#ffffff", "#f8f8f8", "#f0f0f0", "#eaeaea")  # figure.light.plate-fills
