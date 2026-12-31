"""Кириллические id заголовков ноутбуков на сайте (P1-07-0, specs/P1-07.md §4.1).

`toc.slugify` в mkdocs.yml действует на markdown-страницы, но заголовки ноутбуков
рендерит mkdocs-jupyter и назначает id своей функцией `mkdocs_jupyter.convert.slugify`
(NFKD + ASCII-only): кириллица из id исчезает — получаются пустые/числовые якоря.
Хук подменяет её на `pymdownx.slugs.slugify(case='lower', unicode=True)` — ту же,
что настроена у toc, — чтобы ссылки `{{ref.*}}` из практики вели на раздел.
"""
from pymdownx.slugs import slugify as _pymdownx_slugify

_SLUG = _pymdownx_slugify(case="lower", unicode=True)


def unicode_slugify(value: str) -> str:
    """`mkdocs_jupyter.convert.slugify(value)`: то же, что toc с `unicode: true`."""
    return _SLUG(value, "-")


def raw_header_id(value: str) -> str:
    """`_convert_header_id` nbconvert без percent-кодирования: id — как у toc (сырой Unicode).

    nbconvert кодирует кириллицу в `%D1%82…`; тогда id не совпадает с якорем toc
    (`case: lower, unicode: true`) и со slug из `{{ref.*}}`. В HTML5 кириллица в id валидна.
    """
    return value.replace(" ", "-")


def on_config(config, **kwargs):
    """Подменить slugify mkdocs-jupyter до рендера страниц (хук грузится mkdocs)."""
    try:
        import mkdocs_jupyter.convert as convert
        from nbconvert.filters import strings as nb_strings
    except ImportError:                      # сайт без mkdocs-jupyter — нечего подменять
        return config
    convert.slugify = unicode_slugify
    # `add_anchor_lower_id` импортирует `_convert_header_id` внутри функции из этого модуля.
    nb_strings._convert_header_id = raw_header_id
    return config
