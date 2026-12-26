"""Единый реестр белого списка `tests/test_ENV01.py::ALLOWED_RX` (VIS-18, инварианты VIS-155).

`BLOCKS` — упорядоченная неизменяемая структура `tuple[(name, tuple[rx, ...]), ...]`:
историческая часть (дедупликация `ALLOWED_RX` коммита `f4a19f6`, 439 шаблонов, порядок первого
вхождения) разбита на именованные блоки по комментариям-заголовкам; блок `VIS-17` (4 строки) вставлен перед
`VIS-18` (15 строк, последний). `flatten(BLOCKS)` по порядку и составу равен литералу `ALLOWED_RX` в `tests/test_ENV01.py`.

Новая задача добавляет блок `('VIS-XX', (...))` в конец `BLOCKS` и те же строки — в конец литерала
`ALLOWED_RX`; чужие стражи не правятся (они проверяют реестр, а не точные счётчики строк).

Формат литерала (проверяет `registry_problems`): строка присваивания ровно `ALLOWED_RX = [`,
закрывающая `]` без хвоста, строки литерала — `    r"<rx>",`; inline-комментарий допустим только
у исторической строки `^tests/test_V13[.]py$`. Комментарии разрешены только вне тела блока:
в историческом регионе `ENV-base` (до первого шаблона блока `VIS-01`) и как канонические
комментарии-заголовки блоков (`BLOCK_COMMENTS`) непосредственно перед первым шаблоном блока;
внутри блока (между его шаблонами) и произвольные вставленные комментарии — проблема.

Сообщения проблем — на русском, с именем блока/шаблона.
"""
from __future__ import annotations

import ast
import re

BASELINE_COMMIT = 'f4a19f6'

BLOCKS = (
    ('ENV-base', (
        '^site/build_site\\.py$',
        '^env/',
        '^tests/test_ENV01\\.py$',
        '^tests/test_ENV02\\.py$',
        '^tests/test_ENV02c\\.py$',
        '^tests/requirements-tests\\.txt$',
        '^\\.gitignore$',
        '^reports/.*ENV-01.*\\.md$',
        '^reports/.*ENV-02.*\\.md$',
        '^reports/.*ENV-05.*\\.md$',
        '^reports/cycles/ENV-01-.*\\.json$',
        '^reports/cycles/ENV-02-.*\\.json$',
        '^reports/.*ENV-10.*\\.md$',
        '^reports/.*ENV-12.*\\.md$',
        '^reports/.*ENV-?10.*\\.md$',
        '^reports/.*ENV-series.*\\.md$',
        '^reports/tester-media-audit\\.md$',
        '^docs/design/README\\.md$',
        '^docs/GLM-QUEUE\\.md$',
        '^build_presentation/glm/',
        '^reports/glm01-presentation\\.md$',
        '^docs/design/block-transitions\\.md$',
        '^reports/glm02-block-transitions\\.md$',
        '^README\\.md$',
        '^docs/design/.*\\.(docx|pdf|md)$',
        '^docs/HANDOFF\\.md$',
        '^dsh/plugins/course-pipeline/cordis\\.patch\\.yml$',
        '^figures/',
        '^reports/.*ENV-09.*\\.md$',
        '^tests/test_ENV09\\.py$',
        '^tests/test_B01\\.py$',
        '^tests/exec_helpers\\.py$',
        '^1\\. Дизайн и анализ экспериментов/06[^/]*/lecture\\.ipynb$',
        '^1\\. Дизайн и анализ экспериментов/0[1-57-9][^/]*/lecture\\.ipynb$',
        '^1\\. Дизайн и анализ экспериментов/1[0-7][^/]*/lecture\\.ipynb$',
        '^env/scripts/',
        '^env/requirements-kernel\\.txt$',
        '^reports/.*ENV-02c.*\\.md$',
        '^specs/ENV-09\\.md$',
        '^specs/ENV-21\\.md$',
        '^tests/test_ENV21\\.py$',
        '^reports/.*ENV-21.*\\.md$',
        '^specs/ENV-20\\.md$',
        '^docs/decisions/0036-.*\\.md$',
        '^reports/.*ENV-11.*\\.md$',
        '^tests/test_ENV10\\.py$',
        '^tests/test_ENV11\\.py$',
        '^specs/ENV-10\\.md$',
        '^specs/ENV-11\\.md$',
        '^specs/ENV-01\\.md$',
        '^specs/ENV-02\\.md$',
        '^specs/ENV-06\\.md$',
        '^specs/ENV-08\\.md$',
        '^tests/test_ENV06\\.py$',
        '^reports/.*ENV-06.*\\.md$',
        '^reports/cycles/ENV-06-.*\\.json$',
        '^tests/test_ENV07\\.py$',
        '^reports/.*ENV-07.*\\.md$',
        '^reports/cycles/ENV-07-.*\\.json$',
        '^docs/PROGRESS\\.md$',
        '^IMPROVEMENT-BACKLOG\\.md$',
        '^docs/decisions/0034-.*\\.md$',
        '^docs/decisions/0035-.*\\.md$',
        '^docs/decisions/0037-.*\\.md$',
        '^docs/decisions/0041-.*\\.md$',
        '^docs/decisions/0042-.*\\.md$',
        '^docs/decisions/0044-.*\\.md$',
        '^reports/coder-ENV-46\\.md$',
        '^reports/coder-ENV-44\\.md$',
        '^reports/coder-ENV-45\\.md$',
        '^reports/coder-ENV-47\\.md$',
        '^tests/test_ENV44\\.py$',
        '^tests/test_ENV45\\.py$',
        '^tests/test_ENV46\\.py$',
        '^tests/test_ENV47\\.py$',
        '^docs/decisions/0043-.*\\.md$',
        '^specs/ENV-34\\.md$',
        '^docs/decisions/0040-.*\\.md$',
        '^tests/test_ENV23\\.py$',
        '^reports/.*ENV-23.*\\.md$',
        '^tests/test_ENV18\\.py$',
        '^reports/.*ENV-18.*\\.md$',
        '^docs/design/product-architecture\\.md$',
        '^env/practice\\.py$',
        '^tests/test_ENV08\\.py$',
        '^reports/.*ENV-08.*\\.md$',
        '^1\\. Дизайн и анализ экспериментов/П5[^/]*/practice\\.ipynb$',
        '^1\\. Дизайн и анализ экспериментов/П[0-9][^/]*/data/[^/]*\\.(?:csv|json)$',
        '^tests/test_ENV13\\.py$',
        '^reports/.*ENV-13.*\\.md$',
        '^1\\. Дизайн и анализ экспериментов/10[^/]*/assets/make_figures\\.py$',
        '^1\\. Дизайн и анализ экспериментов/10[^/]*/assets/[^/]*\\.gif$',
        '^tests/test_V13\\.py$',
        '^tests/test_V1\\.py$',
        '^reports/coder-ENV-V1-fix\\.md$',
        '^tests/test_ENV14\\.py$',
        '^reports/.*ENV-14.*\\.md$',
        '^tests/test_ENV15\\.py$',
        '^reports/.*ENV-15.*\\.md$',
        '^tests/test_ENV20\\.py$',
        '^reports/.*ENV-20.*\\.md$',
        '^tests/numcheck\\.py$',
        '^tests/test_ENV17\\.py$',
        '^reports/.*ENV-17.*\\.md$',
        '^tests/test_B07c\\.py$',
        '^tests/test_V5\\.py$',
        '^tests/README\\.md$',
        '^1\\. Дизайн и анализ экспериментов/П[1-7][^/]*/practice\\.ipynb$',
        '^tests/test_Q17\\.py$',
        '^tests/test_AI_core_untouched\\.py$',
        '^reports/.*ENV-22.*\\.md$',
        '^tests/test_ENV26\\.py$',
        '^reports/.*ENV-26.*\\.md$',
        '^reports/.*ENV-27.*\\.md$',
        '^reports/.*ENV-45.*\\.md$',
        '^reports/.*ENV-28.*\\.md$',
        '^reports/tester-ENV-25-28\\.md$',
        '^reports/course-review-lectures\\.md$',
        '^reports/audit-practices-data\\.md$',
        '^reports/coder-ENV-31\\.md$',
        '^reports/coder-ENV-32\\.md$',
        '^reports/coder-ENV-33\\.md$',
        '^tests/test_ENV31\\.py$',
        '^tests/test_ENV32\\.py$',
        '^tests/test_ENV33\\.py$',
        '^reports/review-verify-top5\\.md$',
        '^reports/coder-ENV-08b\\.md$',
        '^reports/coder-ENV-08-fix3\\.md$',
        '^reports/reviewer-ENV-08a-fix\\.md$',
        '^tests/test_ENV27\\.py$',
        '^tests/test_ENV28\\.py$',
        '^tests/later_edits\\.py$',
        '^tests/test_B04\\.py$',
        '^tests/test_Q05\\.py$',
        '^tests/test_Q15\\.py$',
        '^tests/test_Q16\\.py$',
        '^tests/test_B13_P5\\.py$',
        '^tests/test_B14a\\.py$',
        '^tests/test_AI_12\\.py$',
        '^tests/test_AI_24_parity\\.py$',
        '^tests/test_AI_28\\.py$',
        '^tests/test_AI_30\\.py$',
        '^tests/test_AI_31\\.py$',
        '^reports/coder-ENV-25b?\\.md$',
        '^tests/test_ENV08b\\.py$',
        '^reports/.*ENV-29.*\\.md$',
        '^tests/test_ENV29c\\.py$',
        '^reports/.*ENV-32.*\\.md$',
        '^reports/.*ENV-33.*\\.md$',
        '^reports/.*ENV-31.*\\.md$',
        '^reports/.*ENV-35.*\\.md$',
        '^tests/test_ENV40\\.py$',
        '^tests/test_B05\\.py$',
        '^tests/test_ENV34a\\.py$',
        '^tests/test_ENV41\\.py$',
        '^reports/.*ENV-40.*\\.md$',
        '^reports/toc-audit\\.md$',
        '^reports/course-walkthrough-verify\\.md$',
        '^practice-kit/',
        '^practice_kit/',
        '^reports/.*ENV-34a.*\\.md$',
        '^tests/test_ENV34b\\.py$',
        '^reports/.*ENV-34b.*\\.md$',
        '^tests/test_ENV34c_p7\\.py$',
        '^reports/.*ENV-34c.*\\.md$',
        '^tests/test_ENV34c_p6\\.py$',
        '^tests/test_ENV34c_p4\\.py$',
        '^tests/test_ENV34c_p3\\.py$',
        '^tests/test_ENV34c_p1\\.py$',
        '^tests/test_ENV34c_p5\\.py$',
        '^tests/test_ENV51\\.py$',
        '^\\.github/workflows/pages\\.yml$',
        '^tests/test_ENV53\\.py$',
        '^reports/coder-ENV-53\\.md$',
        '^reports/review-practices\\.md$',
        '^tests/test_ENV54\\.py$',
        '^reports/coder-ENV-54-fix\\.md$',
        '^reports/coder-ENV-54-fix2\\.md$',
        '^reports/coder-ENV-51\\.md$',
        '^tests/test_ENV34d\\.py$',
        '^reports/migration-ENV-34d\\.md$',
        '^tests/test_ENV34e\\.py$',
        '^tests/test_ENV34e_b\\.py$',
        '^tests/test_ENV34e_c\\.py$',
        '^reports/coder-ENV-34e-c\\.md$',
        '^site/publish_reader\\.py$',
        '^reports/coder-ENV-34e-b\\.md$',
        '^reports/coder-ENV-34e-a\\.md$',
        '^reports/.*ENV-41.*\\.md$',
        '^reports/coder-ENV-42c\\.md$',
        '^reports/.*ENV-42a.*\\.md$',
        '^reports/coder-ENV-42b\\.md$',
        '^reports/coder-ENV-42d\\.md$',
        '^reports/coder-ENV-43\\.md$',
        '^reports/coder-ENV-43-layer\\.md$',
        '^reports/.*ENV-46.*\\.md$',
        '^1\\. Дизайн и анализ экспериментов/(?:0[1246]|14)[^/]*/assets/[^/]*\\.gif$',
        '^tests/test_ENV48\\.py$',
        '^reports/coder-ENV-48\\.md$',
        '^tests/test_ENV50\\.py$',
        '^reports/coder-ENV-50\\.md$',
        '^reports/coder-ENV-47b\\.md$',
        '^reports/coder-ENV-47c\\.md$',
        '^tests/test_ENV36\\.py$',
        '^reports/coder-ENV-36\\.md$',
        '^1\\. Дизайн и анализ экспериментов/П3[^/]*/data/(?:pilot_stores\\.csv|truth_pilot\\.csv|generate_pilots\\.py)$',
        '^reports/coder-ENV-36-layer\\.md$',
        '^specs/ENV-37\\.md$',
        '^specs/ENV-34e\\.md$',
        '^specs/ENV-55\\.md$',
        '^specs/ENV-56\\.md$',
        '^specs/ENV-57\\.md$',
        '^specs/ENV-58\\.md$',
        '^tests/test_ENV56\\.py$',
        '^tests/test_ENV57\\.py$',
        '^tests/test_ENV57c\\.py$',
        '^tests/test_ENV57a\\.py$',
        '^tests/test_ENV59\\.py$',
        '^1\\. Дизайн и анализ экспериментов/[^/]+/README\\.md$',
        '^tests/test_ENV60\\.py$',
        '^tests/test_ENV61\\.py$',
        '^reports/coder-ENV-61\\.md$',
        '^reports/coder-ENV-62\\.md$',
        '^reports/coder-ENV-63a\\.md$',
        '^reports/coder-ENV-63b\\.md$',
        '^reports/coder-ENV-63c\\.md$',
        '^reports/coder-ENV-64\\.md$',
        '^reports/coder-ENV-64b\\.md$',
        '^tests/test_ENV65\\.py$',
        '^reports/coder-ENV-65\\.md$',
        '^tests/test_ENV66\\.py$',
        '^reports/coder-ENV-66\\.md$',
        '^tests/test_ENV67\\.py$',
        '^reports/coder-ENV-67\\.md$',
        '^reviews/visual-style/[^/]*\\.md$',
        '^ai-track/variants/common/nbexec\\.py$',
        '^tests/test_Q08\\.py$',
        '^tests/test_Q32\\.py$',
        '^tests/test_V8\\.py$',
        '^tests/test_AI_08\\.py$',
        '^tests/test_AI_10\\.py$',
        '^tests/test_AI_29\\.py$',
        '^ai-track/fixtures/cases/p4-group/[^/]+/src/solution\\.py$',
        '^ai-track/fixtures/engine-p5/(README\\.md|registry\\.csv|keys/p5-group-clusters/v-[0-9a-f]{12}\\.json)$',
        '^ai-track/fixtures/variants-p4/(README\\.md|registry\\.csv|task\\.json|keys/p4-group-sequential/v-[0-9a-f]{12}\\.json|data/v-[0-9a-f]{12}/manifest\\.json)$',
        '^ai-track/variants/p4/(build\\.py|README\\.md)$',
        '^tests/test_B10c\\.py$',
        '^tests/test_B10d\\.py$',
        '^tests/test_B11\\.py$',
        '^tests/test_B29\\.py$',
        '^tests/test_meta_structure\\.py$',
        '^reports/coder-ENV-60\\.md$',
        '^reports/coder-ENV-60-fix\\.md$',
        '^reports/coder-ENV-60-fix2\\.md$',
        '^reports/coder-ENV-59\\.md$',
        '^reports/coder-ENV-57a\\.md$',
        '^tests/test_ENV57b\\.py$',
        '^reports/coder-ENV-57b\\.md$',
        '^reports/coder-ENV-57c\\.md$',
        '^reports/coder-ENV-57c-fix\\.md$',
        '^reports/coder-ENV-57c-fix2\\.md$',
        '^reports/audit-visualizations\\.md$',
        '^reports/coder-ENV-56a\\.md$',
        '^tests/test_ENV56b\\.py$',
        '^reports/coder-ENV-56b\\.md$',
        '^tests/linkcheck\\.py$',
        '^tests/test_ENV56c\\.py$',
        '^reports/coder-ENV-56c\\.md$',
        '^reports/coder-ENV-56a-layer\\.md$',
        '^reports/coder-ENV-58b\\.md$',
        '^tests/test_ENV58\\.py$',
        '^tests/test_ENV58b\\.py$',
        '^reports/coder-ENV-58a\\.md$',
        '^reports/coder-ENV-58c\\.md$',
        '^docs/decisions/0046-.*\\.md$',
        '^docs/decisions/0045-.*\\.md$',
        '^tests/test_ENV55\\.py$',
        '^reports/coder-ENV-55\\.md$',
        '^tests/test_ENV37\\.py$',
        '^reports/coder-ENV-37a\\.md$',
        '^tests/test_ENV37b\\.py$',
        '^reports/coder-ENV-37b\\.md$',
        '^tests/test_B13_P6\\.py$',
        '^reports/coder-ENV-37b-layer\\.md$',
        '^reports/coder-ENV-37b-fix\\.md$',
        '^tests/test_ENV37c\\.py$',
        '^reports/coder-ENV-37c\\.md$',
        '^reports/coder-ENV-37c-fix\\.md$',
        '^reports/coder-ENV-37c-layer\\.md$',
        '^tests/test_ENV37d\\.py$',
        '^reports/coder-ENV-37d-p3\\.md$',
        '^1\\. Дизайн и анализ экспериментов/П[0-9][^/]*/data/[^/]*\\.py$',
        '^tests/test_ENV37d_p1\\.py$',
        '^reports/coder-ENV-37d-p1\\.md$',
        '^1\\. Дизайн и анализ экспериментов/П1[^/]*/README\\.md$',
        '^1\\. Дизайн и анализ экспериментов/README\\.md$',
        '^tests/hours_canon\\.py$',
        '^tests/ai_bank_helpers\\.py$',
        '^tests/test_B02[^\\.]*\\.py$',
        '^tests/test_B03[^\\.]*\\.py$',
        '^tests/test_B07a[^\\.]*\\.py$',
        '^tests/test_B08[^\\.]*\\.py$',
        '^reports/coder-ENV-37d-fix\\.md$',
        '^reports/coder-ENV-37d-p1-layer\\.md$',
        '^reports/coder-ENV-37d-p3-layer\\.md$',
        '^ai-track/generators\\.toml$',
        '^tests/test_AI_26\\.py$',
        '^tests/test_AI_27a\\.py$',
        '^tests/test_AI_27b\\.py$',
        '^tests/test_AI_24c\\.py$',
        '^reports/coder-ENV-37d-fix2\\.md$',
        '^1\\. Дизайн и анализ экспериментов/П3[^/]*/README\\.md$',
    )),
    ('VIS-01', (
        '^design/',
        '^site/extra\\.css$',
        '^docs/decisions/0047-.*\\.md$',
        '^specs/VIS-01\\.md$',
        '^tests/test_VIS01\\.py$',
        '^tests/fixtures/vis-01-.*\\.json$',
        '^reports/(coder|tester|reviewer)-VIS-01\\.md$',
        '^reports/cycles/VIS-01-.*\\.json$',
    )),
    ('VIS-09a', (
        '^specs/VIS-09\\.md$',
    )),
    ('VIS-09a-close', (
        '^tests/test_VIS09a\\.py$',
        '^reports/(coder|tester|reviewer)-VIS-09a\\.md$',
        '^reports/cycles/VIS-09a-.*\\.json$',
    )),
    ('VIS-02', (
        '^specs/VIS-02\\.md$',
        '^tests/test_VIS02\\.py$',
        '^reports/(coder|tester|reviewer)-VIS-02\\.md$',
        '^reports/cycles/VIS-02-.*\\.json$',
    )),
    ('VIS-02b', (
        '^specs/VIS-02b\\.md$',
        '^tests/test_VIS02b\\.py$',
        '^reports/(coder|tester|reviewer)-VIS-02b\\.md$',
        '^reports/cycles/VIS-02b-.*\\.json$',
    )),
    ('VIS-05', (
        '^specs/VIS-05\\.md$',
        '^tests/test_VIZ_figures\\.py$',
        '^tests/viz-figures-config\\.json$',
        '^tests/fixtures/viz-figures-baseline\\.json$',
        '^reports/viz-figures\\.json$',
        '^reports/(coder|tester|reviewer)-VIS-05\\.md$',
        '^reports/cycles/VIS-05-.*\\.json$',
    )),
    ('VIS-06', (
        '^specs/VIS-06\\.md$',
        '^tests/test_VIS06\\.py$',
        '^tests/fixtures/viz-figures-pilot-baseline\\.json$',
        '^reports/(coder|tester|reviewer)-VIS-06\\.md$',
        '^reports/cycles/VIS-06-.*\\.json$',
    )),
    ('VIS-03', (
        '^specs/VIS-03\\.md$',
        '^course_viz/',
    )),
    ('VIS-04', (
        '^\\.dsh/skills/visual-design/SKILL\\.md$',
        '^specs/VIS-04\\.md$',
        '^tests/test_VIS04\\.py$',
        '^CLAUDE\\.md$',
        '^dsh/README\\.md$',
        '^dsh/plugins/course-pipeline/README\\.md$',
        '^dsh/plugins/course-pipeline/assets/(architect|coder|reviewer)\\.md$',
        '^dsh/plugins/course-pipeline/assets/skill\\.md$',
        '^reports/(coder|tester|reviewer)-VIS-04\\.md$',
        '^reports/cycles/VIS-04-.*\\.json$',
        '^tests/test_VIS03\\.py$',
        '^reports/(coder|tester|reviewer)-VIS-03\\.md$',
        '^reports/cycles/VIS-03-.*\\.json$',
    )),
    ('VIS-07', (
        '^specs/VIS-07\\.md$',
    )),
    ('VIS-07-close', (
        '^tests/test_VIS07\\.py$',
        '^reports/(coder|tester|reviewer)-VIS-07\\.md$',
        '^reports/cycles/VIS-07-.*\\.json$',
    )),
    ('VIS-09b', (
        '^specs/VIS-09b\\.md$',
        '^tests/test_VIS09b\\.py$',
        '^reports/(coder|tester|reviewer)-VIS-09b\\.md$',
        '^reports/cycles/VIS-09b-.*\\.json$',
    )),
    ('VIS-10', (
        '^specs/VIS-10\\.md$',
    )),
    ('ENV-68', (
        '^tests/test_Q29\\.py$',
        '^tests/test_ENV68\\.py$',
        '^specs/ENV-68\\.md$',
        '^reports/(coder|tester|reviewer)-ENV-68\\.md$',
        '^reports/cycles/ENV-68-.*\\.json$',
    )),
    ('VIS-10-close', (
        '^tests/test_VIS10\\.py$',
        '^reports/(coder|tester|reviewer)-VIS-10\\.md$',
        '^reports/cycles/VIS-10-.*\\.json$',
    )),
    ('VIS-09c', (
        '^specs/VIS-09c\\.md$',
        '^tests/test_VIS09c\\.py$',
        '^reports/(coder|tester|reviewer)-VIS-09c\\.md$',
        '^reports/cycles/VIS-09c-.*\\.json$',
    )),
    ('VIS-11', (
        '^specs/VIS-11\\.md$',
        '^tests/test_VIS11\\.py$',
        '^reports/(coder|tester|reviewer)-VIS-11\\.md$',
        '^reports/cycles/VIS-11-.*\\.json$',
    )),
    ('VIS-12', (
        '^specs/VIS-12\\.md$',
        '^reports/(coder|tester|reviewer)-VIS-12\\.md$',
        '^reports/cycles/VIS-12-.*\\.json$',
    )),
    ('VIS-08', (
        '^specs/VIS-08\\.md$',
    )),
    ('VIS-08a', (
        '^tests/test_VIS08a\\.py$',
        '^reports/(coder|tester|reviewer)-VIS-08a\\.md$',
        '^reports/cycles/VIS-08a-.*\\.json$',
        '^1\\. Дизайн и анализ экспериментов/(01|02|04|05)[^/]*/assets/[^/]*\\.(?:png|jpe?g|webp)$',
    )),
    ('VIS-13', (
        '^specs/VIS-13\\.md$',
        '^tests/test_VIS13\\.py$',
        '^reports/(coder|tester|reviewer)-VIS-13\\.md$',
        '^reports/cycles/VIS-13-.*\\.json$',
    )),
    ('VIS-09d', (
        '^specs/VIS-09d\\.md$',
        '^tests/test_VIS09d\\.py$',
        '^reports/(coder|tester|reviewer)-VIS-09d\\.md$',
        '^reports/cycles/VIS-09d-.*\\.json$',
    )),
    ('VIS-14', (
        '^specs/VIS-14\\.md$',
        '^tests/test_VIS14\\.py$',
        '^reports/(coder|tester|reviewer)-VIS-14\\.md$',
        '^reports/cycles/VIS-14-.*\\.json$',
    )),
    ('VIS-08b', (
        '^specs/VIS-08b\\.md$',
    )),
    ('VIS-09e', (
        '^specs/VIS-09e\\.md$',
        '^tests/test_VIS09e\\.py$',
        '^reports/(coder|tester|reviewer)-VIS-09e\\.md$',
        '^reports/cycles/VIS-09e-.*\\.json$',
    )),
    ('VIS-09f', (
        '^specs/VIS-09f\\.md$',
        '^tests/test_VIS09f\\.py$',
        '^reports/(coder|tester|reviewer)-VIS-09f\\.md$',
        '^reports/cycles/VIS-09f-.*\\.json$',
    )),
    ('VIS-135', (
        '^specs/VIS-135\\.md$',
    )),
    ('VIS-135-impl', (
        '^tests/test_VIS135\\.py$',
        '^reports/(coder|tester|reviewer)-VIS-135\\.md$',
        '^reports/cycles/VIS-135-.*\\.json$',
    )),
    ('VIS-136', (
        '^specs/VIS-136\\.md$',
        '^tests/test_VIS136\\.py$',
        '^reports/(coder|tester|reviewer)-VIS-136\\.md$',
        '^reports/cycles/VIS-136-.*\\.json$',
    )),
    ('VIS-15', (
        '^specs/VIS-15\\.md$',
        '^tests/test_VIS15\\.py$',
        '^tests/test_Q11\\.py$',
        '^reports/(coder|tester|reviewer)-VIS-15\\.md$',
        '^reports/cycles/VIS-15-.*\\.json$',
    )),
    ('VIS-16', (
        '^specs/VIS-16\\.md$',
        '^tests/test_VIS16\\.py$',
        '^reports/(coder|tester|reviewer)-VIS-16\\.md$',
        '^reports/cycles/VIS-16-.*\\.json$',
    )),
    ('VIS-19', (
        '^specs/VIS-19\\.md$',
        '^tests/test_VIS19\\.py$',
        '^reports/(coder|tester|reviewer)-VIS-19\\.md$',
        '^reports/cycles/VIS-19-.*\\.json$',
        '^docs/decisions/0048-.*\\.md$',
    )),
    ('VIS-20', (
        '^specs/VIS-20\\.md$',
        '^tests/test_VIS20\\.py$',
        '^reports/(coder|tester|reviewer)-VIS-20\\.md$',
        '^reports/cycles/VIS-20-.*\\.json$',
    )),
    ('VIS-17', (
        '^specs/VIS-17\\.md$',
        '^tests/test_VIS17\\.py$',
        '^reports/(coder|tester|reviewer)-VIS-17\\.md$',
        '^reports/cycles/VIS-17-.*\\.json$',
    )),
    ('VIS-22', (
        '^specs/VIS-22\\.md$',
        '^tests/test_VIS22\\.py$',
        '^reports/(coder|tester|reviewer)-VIS-22\\.md$',
        '^reports/cycles/VIS-22-.*\\.json$',
    )),
    ('VIS-25', (
        '^specs/VIS-25\\.md$',
        '^tests/test_VIS25\\.py$',
        '^reports/(coder|tester|reviewer)-VIS-25\\.md$',
        '^reports/cycles/VIS-25-.*\\.json$',
    )),
    ('VIS-28', (
        '^specs/VIS-28\\.md$',
        '^tests/test_VIS28\\.py$',
        '^reports/(coder|tester|reviewer)-VIS-28\\.md$',
        '^reports/cycles/VIS-28-.*\\.json$',
    )),
    ('VIS-27', (
        '^specs/VIS-27\\.md$',
        '^tests/test_VIS27\\.py$',
        '^reports/(coder|tester|reviewer)-VIS-27\\.md$',
        '^reports/cycles/VIS-27-.*\\.json$',
    )),
    ('VIS-26', (
        '^specs/VIS-26.*\\.md$',
        '^tests/(test_VIS26.*|test_V15)\\.py$',
        '^reports/(coder|tester|reviewer)-VIS-26.*\\.md$',
        '^reports/cycles/VIS-26.*\\.json$',
    )),
    ('VIS-30', (
        '^specs/VIS-30.*\\.md$',
        '^tests/test_VIS30.*\\.py$',
        '^reports/(coder|tester|reviewer)-VIS-30.*\\.md$',
        '^reports/cycles/VIS-30.*\\.json$',
        '^env/build\\.py$',
        '^env/js/deck\\.js$',
        '^1\\. Дизайн и анализ экспериментов/(01|02|03|04|05|06|16)\\.[^/]+/lecture\\.ipynb$',
        '^tests/(test_VIS25|test_VIS26|test_VIS26_01|test_VIS26_16|test_VIS26_03|test_VIS26_04|test_VIS26_05|test_VIS26_06|test_AI_core_untouched|test_VIS09c|test_VIS09f|test_VIS20|test_VIS27|test_VIS11|test_VIS13|test_VIS16|test_VIS17|test_VIS18|test_VIS19|test_VIS22|test_VIS08a|test_ENV01|test_ENV06|test_ENV40|test_ENV67)\\.py$',
        '^tests/(allowlist_registry|_facts)\\.py$',
        '^tests/fixtures/viz-figures-(pilot-)?baseline\\.json$',
        '^figures/l(01|02|03|04|05|06|16)/manifest\\.json$',
        '^figures/viz/preview\\.html$',
        '^docs/decisions/(0034-lecture-environment|0047-visual-language|0048-slide-rules|0049-slides-only-layer)\\.md$',
    )),
    ('VIS-29', (
        '^specs/VIS-29\\.md$',
        '^tests/test_VIS29\\.py$',
        '^reports/coder-VIS-29\\.md$',
    )),
    ('VIS-23', (
        '^specs/VIS-23.*\\.md$',
        '^tests/test_VIS23.*\\.py$',
        '^reports/(coder|tester|reviewer)-VIS-23.*\\.md$',
        '^reports/cycles/VIS-23.*\\.json$',
    )),
    ('VIS-24', (
        '^specs/VIS-24.*\\.md$',
        '^tests/test_VIS24.*\\.py$',
        '^reports/(coder|tester|reviewer)-VIS-24.*\\.md$',
        '^reports/cycles/VIS-24.*\\.json$',
    )),
    ('VIS-21', (
        '^specs/VIS-21.*\\.md$',
        '^tests/test_VIS21.*\\.py$',
        '^reports/(coder|tester|reviewer)-VIS-21.*\\.md$',
        '^reports/cycles/VIS-21.*\\.json$',
    )),
    ('GIF-01', (
        '^specs/GIF-01\\.md$',
        '^reports/(coder|tester|reviewer)-GIF-01\\.md$',
        '^reports/cycles/GIF-01-.*\\.json$',
    )),
    ('VIS-18', (
        '^specs/VIS-18\\.md$',
        '^tests/allowlist_registry\\.py$',
        '^tests/_facts\\.py$',
        '^tests/test_VIS18\\.py$',
        '^reports/(coder|tester|reviewer)-VIS-18\\.md$',
        '^reports/cycles/VIS-18-.*\\.json$',
        '^docs/PIPELINE\\.md$',
        '^tests/conftest\\.py$',
        '^tests/test_B17a\\.py$',
        '^tests/test_B17b\\.py$',
        '^tests/test_B17site\\.py$',
        '^tests/test_B18\\.py$',
        '^tests/test_B30\\.py$',
        '^tests/test_B06a\\.py$',
        '^tests/test_Q07\\.py$',
    )),
    ('P1-01', (
        '^specs/P1-01.*\\.md$',
        '^tests/test_P1_01_tickets\\.py$',
        '^reports/.*P1-01.*\\.md$',
        '^reports/cycles/P1-01-.*\\.json$',
        '^docs/decisions/0056-.*\\.md$',
    )),
)

# Канонические комментарии-заголовки блоков (как в историческом литерале ALLOWED_RX).
BLOCK_COMMENTS = {
    'VIS-01': (
        '# VIS-01 (ADR 0047, черновик): единый источник токенов design/tokens.json + генератор design/build_tokens.py;',
        '# потребители: три блока env/css/app.css и регион env/js/plotly-theme.js (покрыты `^env/`), figures/palette.py,',
        '# figures/style/*.mplstyle, figures/fix_dark_svg.py (покрыты `^figures/`); строка @token в site/extra.css;',
        '# ADR 0047, спека, тест с фикстурой, отчёты и циклы задачи; файлы хеша инструмента (restyle*.py, build.py), манифесты фигур',
        '# и tests/test_ENV46.py задача не трогает — байт-равны cb98712 (перевод restyle* на palette.py и переклей — VIS-02b).',
    ),
    'VIS-09a': (
        '# VIS-09a (спека-черновик презентационного режима «Лектория», форма Б мандата 2026-12-17): спека на обсуждение с заказчиком;',
        '# факты по открытым вопросам ADR 0047 — reviews/visual-style/adr-0047-facts.md (покрыт строкой reviews/visual-style выше).',
    ),
    'VIS-09a-close': (
        '# VIS-09a (закрытие 09a: тесты VIS-25/VIS-26, README, отчёт кодера; спека specs/VIS-09.md покрыта строкой выше).',
    ),
    'VIS-02': (
        '# VIS-02 (типографика A, ADR 0047 D2–D3): вендоринг woff2/ttf, @font-face, --font/--mono, plotly font.*,',
        '# типоразмеры. env/ (vendor.json, vendor/fonts/*, app.css, plotly-theme.js), figures/ (fonts/*), design/',
        '# (tokens.json, build_tokens.py), tests/test_VIS01.py и tests/fixtures/vis-01-*.json покрыты строками выше.',
    ),
    'VIS-02b': (
        '# VIS-02b (перевыгонка фигур под шрифт A + перевод restyle* на palette.py): фигурная часть шрифта и',
        '# палитры, TOOL_FILES += palette.py, переклей 24 манифестов. figures/ покрыт строкой `^figures/` выше;',
        '# tests/test_VIS01.py, tests/test_ENV46.py, tests/README.md — строками выше.',
    ),
    'VIS-05': (
        '# VIS-05 (машинный контроль фигур): тест, конфиг порогов/исключений, базовая линия, отчёт-артефакт, спека.',
        '# figures/** не правится (только читается); tests/README.md покрыт строкой выше.',
    ),
    'VIS-06': (
        '# VIS-06 (пилот 06/07/09: замер + превью + решение; фигуры не перевыгоняются, ноутбуки не правятся):',
        '# figures/viz/* покрыт строкой `^figures/`; reports/viz-figures.json, tests/README.md — строками выше.',
    ),
    'VIS-03': (
        '# VIS-03 (библиотека архетипов course_viz + демо-ноутбук figures/viz/demo.ipynb): пакет верхнего уровня, спека,',
        '# тест; строки теста/отчётов добавляет кодер VIS-03; точечная правка nb_allowed — в спеке (первый некорпусный .ipynb).',
    ),
    'VIS-04': (
        '# VIS-04 (скилл visual-design и подключение к ролям: ассеты трёх ролей и skill.md плагина,',
        '# CLAUDE.md §9, README плагина/dsh/README — перечни навыков; спека/тест/отчёты/циклы):',
    ),
    'VIS-07': (
        '# VIS-07 (пилот объясняющих ячеек 06/07/09: новые ячейки с архетипами course_viz, слой PINNED_EDITS_VIS07,',
        '# перевыгонка трёх занятий, базы/превью) — строки теста/отчётов добавит кодер VIS-07.',
    ),
    'VIS-07-close': (
        '# VIS-07 (пилот: объясняющие ячейки 06/07/09 + перевыгонка трёх занятий; ноутбуки 06/07/09 покрыты',
        '# строками выше, figures/ — ^figures/, reports/viz-figures.json, обе фикстуры, test_VIS06/VIZ_figures/',
        '# AI_core_untouched/README — строками выше):',
    ),
    'VIS-09b': (
        '# VIS-09b (режим «Слайды» в «Лектории»: deck/deck_slides, токены slide.*, deck.js, read.html, env/build.py) —',
        '# тест, отчёты и циклы задачи.',
    ),
    'VIS-10': (
        '# VIS-10 (ре-бейзлайн 11 тестов-стражей после VIS-02b/VIS-07/VIS-09b): спека; остальные строки (тест-контроль, отчёты,',
        '# циклы) и строки изменяемых тест-файлов добавит кодер VIS-10.',
    ),
    'ENV-68': (
        '# ENV-68: хвост ENV-67 — число слайдов из манифеста, реестр идентификаторов источников Q29_IDENTIFIERS; тест, отчёты, циклы.',
    ),
    'VIS-10-close': (
        '# VIS-10 (ре-бейзлайн тестов-стражей после VIS-02b/VIS-07/VIS-09b): тест-контроль, отчёты, циклы (спека — строкой выше).',
    ),
    'VIS-09c': (
        '# VIS-09c (разметка metadata.slideshow лекций 02 и 16 + перевыгонка фигур; слой PINNED_EDITS_VIS09C) — спека',
        '# строкой выше; тест, отчёты ролей и циклы добавляет кодер VIS-09c.',
    ),
    'VIS-11': (
        '# VIS-11 (ADR: D3.1 в ADR 0034, D8 в ADR 0047 — ревизия 9; ре-бейзлайн пинов «ревизия 8») — спека, тест, отчёты, циклы.',
    ),
    'VIS-12': (
        '# VIS-12 (докстринги tests/test_VIS09c.py без литерала «slides 513», ENV-181; VIS-88) — спека, отчёты, циклы.',
    ),
    'VIS-08': (
        '# VIS-08 (раскатка дизайн-системы на остальные занятия; пакет a — 01, 02, 04, 05) — спека; тест, отчёты и циклы',
        '# добавит кодер VIS-08a.',
    ),
    'VIS-08a': (
        '# VIS-08a (раскатка, пакет 01/02/04/05: interact→архетипы, снятие дублей ENV-179, GIF→кадры, base64→assets,',
        '# перекраска D4, перевыгонка; ноутбуки 01–05, figures/, тесты-стражи — строками выше); новые файлы assets/',
        '# пакета (кадры GIF и вынесенные base64 — Т.4/Т.5 specs/VIS-08.md) — отдельной строкой ниже.',
    ),
    'VIS-13': (
        '# VIS-13 (ре-бейзлайн стражей ENV-58 и VIS-09c после VIS-08a: позиционные id c101→c100, перекраска, totals) — спека,',
        '# тест-контроль, отчёты ролей и циклы задачи.',
    ),
    'VIS-09d': (
        '# VIS-09d (пилот 02/16: (а) автокегль текста при переполнении до N, (б) заголовки code-стартовых слайдов; решение',
        '# заказчика 2026-12-20) — спека; тест, отчёты и циклы добавит кодер VIS-09d.',
    ),
    'VIS-14': (
        '# VIS-14 (ре-бейзлайн ENV-46/ENV-13/ENV-31 после VIS-08a): спека, тест-контроль, отчёты, циклы.',
    ),
    'VIS-08b': (
        '# VIS-08b (раскатка, пакет 08/10/11/13 + ядро 12) — спека; тест, отчёты, циклы и новые assets/ — в своём блоке VIS-08b.',
    ),
    'VIS-09e': (
        '# VIS-09e (пилот 02/16, часть 1 — код: дубль заголовка, высота фигуры в text, сетка 2 колонок, text_chars без URL) — спека;',
        '# тест, отчёты и циклы добавит кодер VIS-09e.',
    ),
    'VIS-09f': (
        '# VIS-09f (пилот 02/16, часть 2 — на согласовании: разбивка, кегли фигур, stream, пустые слайды, KaTeX, hero-порог) — спека;',
        '# тест, отчёты и циклы добавит кодер VIS-09f.',
    ),
    'VIS-135': (
        '# VIS-135 (слайды: пересчёт autoShrink после загрузки шрифтов; холодный deep-link 16-14) — спека; тест, отчёты и циклы',
        '# добавит кодер VIS-135.',
    ),
    'VIS-135-impl': (
        '# VIS-135: пути реализации — тест, отчёты ролей и циклы задачи.',
    ),
}

# Исторические блоки (всё, кроме добавляемых задач: VIS-17 и последнего VIS-18) — снимок дедупликации
# ALLOWED_RX @ f4a19f6. Блок VIS-17 вставлен перед VIS-18 (VIS-18 остаётся последним).
FROZEN = tuple((name, rxs) for name, rxs in BLOCKS if name not in ('VIS-17', 'VIS-22', 'VIS-25', 'VIS-28', 'VIS-27', 'VIS-26', 'VIS-30', 'VIS-29', 'VIS-23', 'VIS-24', 'VIS-21', 'GIF-01', 'VIS-18'))

def allowed_rx_of(src):
    """Литеральный список `ALLOWED_RX` из исходника test_ENV01.py (AST верхнего уровня).

    Возвращает `list[str]` или `None`, если присваивания нет, значение не литерал или это не список строк.
    """
    if not isinstance(src, str):
        return None
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return None
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        if not any(isinstance(t, ast.Name) and t.id == 'ALLOWED_RX' for t in node.targets):
            continue
        try:
            value = ast.literal_eval(node.value)
        except (ValueError, TypeError, SyntaxError, MemoryError, RecursionError):
            return None
        if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
            return None
        return list(value)
    return None


def flatten(blocks=BLOCKS):
    """Плоский список шаблонов блоков в порядке объявления (list[str])."""
    out = []
    for _name, rxs in blocks:
        out.extend(rxs)
    return out


def block_names(blocks=BLOCKS):
    """Имена блоков реестра в порядке объявления (tuple[str, ...])."""
    return tuple(name for name, _rxs in blocks)


def block_rx(name, blocks=BLOCKS):
    """Шаблоны блока `name` (tuple[str, ...]); KeyError, если блока нет."""
    for bname, rxs in blocks:
        if bname == name:
            return tuple(rxs)
    raise KeyError(name)


def _registry_validity_problems(blocks):
    problems = []
    names = []
    owner = {}
    for item in blocks:
        if not (isinstance(item, tuple) and len(item) == 2
                and isinstance(item[0], str) and isinstance(item[1], (tuple, list))):
            problems.append(f'реестр: элемент не (имя, кортеж шаблонов): {item!r}')
            continue
        name, rxs = item
        if not name:
            problems.append('реестр: пустое имя блока')
        if name in names:
            problems.append(f'реестр: имя блока {name!r} повторяется')
        names.append(name)
        if not rxs:
            problems.append(f'реестр: блок {name!r} пуст')
        for rx in rxs:
            if not isinstance(rx, str) or not rx:
                problems.append(f'реестр: блок {name!r}: шаблон не непустая строка: {rx!r}')
                continue
            if rx in owner:
                problems.append(f'реестр: шаблон {rx!r} дублируется в блоках {owner[rx]!r} и {name!r}')
            else:
                owner[rx] = name
    return problems


def _literal_tokens(src):
    """Токены литерала ALLOWED_RX: [('rx', строка, шаблон) | ('comment', строка, текст)].

    Возвращает (tokens, problems): проверяет форму строк присваивания/закрытия и regex-строк.
    """
    problems = []
    lines = src.replace('\r\n', '\n').split('\n')
    start = None
    for i, line in enumerate(lines):
        if re.match(r'^\s*ALLOWED_RX\s*=', line):
            if line == 'ALLOWED_RX = [':
                start = i
            else:
                problems.append('test_ENV01: строка присваивания должна быть ровно «ALLOWED_RX = [», '
                                f'а не {line!r}')
                return [], problems
            break
    if start is None:
        return [], ['test_ENV01: нет строки «ALLOWED_RX = [»']
    end = None
    for j in range(start + 1, len(lines)):
        if lines[j] == ']':
            end = j
            break
        if lines[j].lstrip().startswith(']'):
            problems.append(f'test_ENV01: строка {j + 1}: закрывающая «]» с хвостом: {lines[j]!r}')
            end = j
            break
    if end is None:
        return [], problems + ['test_ENV01: нет закрывающей «]» литерала ALLOWED_RX']
    tokens = []
    for k in range(start + 1, end):
        line = lines[k]
        lineno = k + 1
        st = line.strip()
        if not st:
            problems.append(f'test_ENV01: строка {lineno}: пустая строка внутри ALLOWED_RX')
            continue
        if st.startswith('#'):
            tokens.append(('comment', lineno, st))
            continue
        m = re.match(r'^    r"(.*)",$', line)
        if m:
            tokens.append(('rx', lineno, m.group(1)))
            continue
        m = re.match(r'^    r"(.*)",\s+(#.*)$', line)
        if m and m.group(1) == r'^tests/test_V13\.py$':
            tokens.append(('rx', lineno, m.group(1)))
            continue
        problems.append(f'test_ENV01: строка {lineno}: ожидалась «    r"<rx>",» или комментарий, '
                        f'а не {line!r}')
    return tokens, problems


def _format_problems(src, blocks):
    """Формат литерала и границы блоков: комментарии — только вне тела блока."""
    tokens, problems = _literal_tokens(src)
    if not tokens:
        return problems
    expected = flatten(blocks)
    rx_tokens = [t for t in tokens if t[0] == 'rx']
    if [t[2] for t in rx_tokens] != expected:
        return problems  # состав/порядок — отдельные проблемы registry_problems
    rx_index = [i for i, t in enumerate(tokens) if t[0] == 'rx']
    off = 0
    for bi, (name, rxs) in enumerate(blocks):
        first = rx_index[off]
        last = rx_index[off + len(rxs) - 1]
        off += len(rxs)
        if bi == 0:
            continue  # исторический регион ENV-base: комментарии вперемешку разрешены
        inner = [t for t in tokens[first:last + 1] if t[0] == 'comment']
        if inner:
            problems.append(f'блок {name}: комментарий внутри блока (строка {inner[0][1]}): {inner[0][2]!r}')
        before = []
        k = first - 1
        while k >= 0 and tokens[k][0] == 'comment':
            before.append(tokens[k][2])
            k -= 1
        before.reverse()
        canonical = list(BLOCK_COMMENTS.get(name, ()))
        if before != canonical:
            extra = [c for c in before if c not in canonical]
            problems.append(f'блок {name}: недопустимый комментарий перед первым шаблоном блока '
                            f'(строка {tokens[first][1]}): {extra[:1] or before}')
    return problems


def _compare_problems(cur, expected):
    problems = []
    if cur == expected:
        return problems
    cur_set, exp_set = set(cur), set(expected)
    extra = sorted(cur_set - exp_set)
    missing = sorted(exp_set - cur_set)
    if extra:
        problems.append(f'ALLOWED_RX: лишние шаблоны вне реестра: {extra[:5]}')
    if missing:
        owner = {}
        for name, rxs in BLOCKS:
            for rx in rxs:
                owner.setdefault(rx, name)
        problems.append('ALLOWED_RX: недостающие шаблоны из реестра: '
                        + ', '.join(f'{rx!r} (блок {owner.get(rx, "?")})' for rx in missing[:5]))
    counts = {}
    for rx in cur:
        counts[rx] = counts.get(rx, 0) + 1
    dups = sorted(rx for rx, n in counts.items() if n > 1)
    if dups:
        problems.append(f'ALLOWED_RX: дубли шаблонов (каждый должен встречаться 1 раз): {dups[:5]}')
    if not extra and not missing and not dups:
        i = next(k for k, (a, b) in enumerate(zip(cur, expected)) if a != b)
        problems.append(f'ALLOWED_RX: перестановка шаблонов — на позиции {i} стоит {cur[i]!r}, '
                        f'в реестре {expected[i]!r}')
    return problems


def registry_problems(src, blocks=BLOCKS):
    """Проблемы соответствия ALLOWED_RX реестру `blocks` (пустой список — всё сходится).

    (а) литерал найден; (б) реестр валиден (уникальные имена, непустые блоки, нет дублей);
    (в) `allowed_rx_of(src) == flatten(blocks)` по порядку и составу (лишние/недостающие/перестановка);
    (г) формат литерала: `ALLOWED_RX = [`, строки `    r"<rx>",`, `]` без хвоста; комментарии — только
    вне тела блока (регион ENV-base и канонические заголовки блоков).
    """
    problems = []
    if allowed_rx_of(src) is None:
        return ['test_ENV01: ALLOWED_RX не найден или не литеральный список строк']
    problems += _registry_validity_problems(blocks)
    try:
        expected = flatten(blocks)
    except (TypeError, ValueError):
        return problems + ['реестр: не удалось развернуть BLOCKS']
    problems += _compare_problems(allowed_rx_of(src), expected)
    problems += _format_problems(src, blocks)
    return problems


def extension_problems(src, base=None, blocks=BLOCKS):
    """`registry_problems(src, blocks)` + сравнение с базой (снимком исторического ALLOWED_RX).

    База может содержать дубли (сравнение множествами): все её шаблоны обязаны быть в реестре,
    а текущий список — не терять ни одного шаблона базы.
    """
    problems = registry_problems(src, blocks)
    if base is None:
        return problems
    base_list = allowed_rx_of(base)
    if base_list is None:
        return problems + ['база: ALLOWED_RX не найден или не литеральный список строк']
    expected = set(flatten(blocks))
    missing = sorted(set(base_list) - expected)
    if missing:
        problems.append(f'база: шаблоны базы не в реестре: {missing[:5]}')
    cur = allowed_rx_of(src)
    if cur is not None:
        removed = sorted(set(base_list) - set(cur))
        if removed:
            problems.append(f'ALLOWED_RX: удалены исторические шаблоны базы: {removed[:5]}')
    return problems


def block_problems(src, name, blocks=BLOCKS):
    """`registry_problems(src, blocks)` + блок `name` есть в реестре; каждый его шаблон встречается
    в ALLOWED_RX ровно 1 раз и присутствует по множеству."""
    problems = registry_problems(src, blocks)
    names = block_names(blocks)
    if name not in names:
        return problems + [f'блок {name!r} отсутствует в реестре']
    cur = allowed_rx_of(src)
    if cur is None:
        return problems + ['test_ENV01: ALLOWED_RX не найден или не литеральный список строк']
    rxs = block_rx(name, blocks)
    for rx in rxs:
        n = cur.count(rx)
        if n != 1:
            problems.append(f'блок {name}: шаблон {rx!r} встречается {n} раз, ожидался ровно 1')
        if rx not in cur:
            problems.append(f'блок {name}: шаблон {rx!r} отсутствует в ALLOWED_RX')
    return problems
