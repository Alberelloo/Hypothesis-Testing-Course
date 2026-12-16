"""ENV-36 — истина пилота П3 вынесена из данных в отдельный файл: инвариант фигур.

История. ENV-36 (cda1293) вынесла истину пилота П3 из `data/pilot_stores.csv` в `data/truth_pilot.csv`
(генератор `generate_pilots.py` на панели Rossmann). ENV-37d (2429754) заменил генератор на синтетический
`data/generate_data.py` (схема practice-data/1: `sales.csv`, `stores.csv`, `truth_pilot.csv`), удалив
`generate_pilots.py` и `pilot_stores.csv`. Инварианты ENV-36 (а)–(д) проверяли состав старых файлов; их
содержание теперь держит `tests/test_ENV37d.py` (по состоянию на ENV-37d-fix2):

  ENV-36 (а)  в данных ученика нет столбцов истины, закрытый список столбцов
              → test_env37d_p3_passport_and_legend (столбцы `stores.csv` — закрытый список паспорта),
                test_env37d_manifest_follows_practice_data_1 (в манифесте нет имён ключа),
                test_env37d_p3_validates_clean (валидатор схемы: 0 ошибок, `truth.leak`/`column.forbidden`)
  ENV-36 (б)  `truth_pilot.csv` содержит истину, согласованную с параметрами генератора
              → test_env37d_truth_long_key_from_generator (глобальные значения = TRUE_PARAMS/SEED, по магазинам —
                средние эффектов по форматам), test_env37d_p3_passport_and_legend (области ключа: global + 855
                магазинов, 26 магазинов без товара ⊆ пул), test_env37d_generator_reproduces_committed_data
                (один прогон = закоммиченные файлы байт-в-байт)
  ENV-36 (в)  student-раздача П3 без `truth*`, данные — байт-в-байт
              → test_env37d_handout_without_truth_and_key_names
  ENV-36 (г)  детектор: столбец истины в копии данных — красный
              → test_env37d_detector_truth_column_in_copy_red, test_env37d_detector_edited_value_breaks_manifest_sha
  ENV-36 (д)  ноутбук читает истину только из `truth_pilot.csv`
              → test_env37d_truth_reaches_notebook_only_via_key_file, test_env37d_notebook_reads_schema_names_only

Здесь остаётся только (е) — единственный инвариант ENV-36, которого нет в test_ENV37d.py с той же силой
(test_ENV47::test_env47_rollout_complete проверяет то же по всем занятиям, но через xfail, а не отказ):

  ENV-36 (е)  структурный  `figures/p3/manifest.json` собран по текущему ноутбуку (sha256 совпадает) и по
                           текущим файлам фигур: числа сценария те же, `build.py --verify` не STALE.
"""
import hashlib
import json
from pathlib import Path

from exec_helpers import ROOT

COURSE = ROOT / '1. Дизайн и анализ экспериментов'
SLUG = 'p3'


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _notebook() -> dict:
    (path,) = COURSE.glob('П3. */practice.ipynb')
    return json.loads(path.read_text(encoding='utf-8')), path


def test_ENV36_figures_rebuilt_for_current_notebook():
    """ENV-36 (е): манифест фигур собран по текущему ноутбуку (иначе `build.py --verify` — STALE)."""
    _, NOTEBOOK = _notebook()
    manifest = json.loads((ROOT / 'figures' / SLUG / 'manifest.json').read_text(encoding='utf-8'))
    assert manifest['notebook_sha256'] == _sha256(NOTEBOOK), 'figures/p3 не перевыгнан под ноутбук'
    assert manifest['figures'], 'в манифесте нет фигур'
    for fig in manifest['figures']:
        for side in ('light', 'dark'):
            p = ROOT / 'figures' / SLUG / fig[side]
            assert p.is_file(), p
            assert _sha256(p) == fig[f'{side}_sha256'], f'{p.name}: sha256 не совпал'
