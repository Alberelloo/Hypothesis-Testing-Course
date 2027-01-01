# -*- coding: utf-8 -*-
"""L02-01h — слой STYLE-01 для лекции 02: peeking, RCT/SRM, итоги, задание, источники (specs/L02-01h.md v1.1)."""
from __future__ import annotations

import copy
import hashlib
import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path

from exec_helpers import ROOT

TESTS = Path(__file__).resolve().parent
REL = '1. Дизайн и анализ экспериментов/02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb'
NB = ROOT / REL
MAIN_HTC = 'a67de6f4'  # main HTC до интеграции L02-01z: baseline для проверки границ
BASE_H = '1fb285da'
CHANGED = [105, 110, 114, 116, 121, 122]
PROTECTED = (17, 31, 32)
NUMCHECK_D_REMOVED = {'PPGmHecq2ujp', 'OUs12ravYdAN', 'vis30-02-t-0TbNDT6sd4LV', 'vis30-02-t-c102', 'vis30-02-t-c110'}
NUMCHECK_H_REMOVED = {'0TbNDT6sd4LV', 'c102', 'iLnluVA0693_', 'c110'}
TARGETS = {105: '- **Подглядывание (peeking):** многократные проверки p-value повышают ошибку I рода; для анализа на промежуточных данных нужны специальные последовательные методы.\n- **Нарушения RCT:**\n  - рандомизация: ошибки сплиттера и интеграции с продуктом;\n  - гомогенность групп;\n  - независимость: сетевые эффекты — switchback или кластерные A/B-тесты.\n- **SRM (Sample Ratio Mismatch):** проверка распределения пользователей по группам, обычно $\\chi^2$-тестом согласия; порог строже обычного; результату нельзя доверять, пока причина не найдена. Проверяют кумулятивно каждый день, причину ищут в сплиттере и разрезах продукта.\n- **A/A/B:** две контрольные группы; это увеличивает нужный размер выборки; контроли объединяют и сравнивают с тестовой группой. Если контрольную нельзя увеличить, её делят на подгруппы — когда их размеры адекватны.', 110: '**Peeking (подглядывание)** — многократная проверка результатов A/B-теста до достижения запланированного размера выборки или окончания фиксированного горизонта. Каждая проверка — ещё один шанс увидеть случайное отклонение, поэтому ошибка I рода растёт.\n\nЕсли допустимый уровень ошибки I рода равен 5%, то при каждом взгляде на данные мы получаем новую возможность превысить порог значимости. При многократных проверках вероятность хотя бы одной ошибки I рода за всю серию (FWER, семейная ошибка I рода) становится заметно выше заданного $\\alpha$ для одного теста.', 114: '**Что показывает вывод.** При ежедневных взглядах за две недели ошибка I рода составляет 21.4% — в 4.3 раза выше заявленных 5%. Если смотреть на результаты всё-таки нужно, используют методы, рассчитанные на промежуточные анализы: последовательное тестирование.', 116: 'A/B-тест — реализация методологии рандомизированного контролируемого испытания (RCT). Его вывод опирается на независимые гомогенные группы, полученные полной рандомизацией. Даже при верном плане результаты нельзя гарантировать, если нарушены рандомизация, независимость или гомогенность.\n\n- **Гомогенность групп.** Если данных достаточно, группы можно выровнять по ключевым показателям исключением части пользователей или методами мэтчинга. Альтернатива — методы причинно-следственного вывода; если выровнять не удалось, тест признают нерепрезентативным и перезапускают с продуманной гомогенностью.\n- **Независимость.** В любом тесте пользователи групп могут влиять друг на друга; в одних продуктах этим пренебрегают, в других (маркетплейсы, социальные сети) эффект существенен. Тогда применяют switchback-тесты или кластерные A/B-тесты.\n- **Рандомизация.** Технические проблемы две: сплиттер назначает группы неверно или продукт не направляет пользователей в группу. Первая встречается редко и обычно чинится раз и навсегда; вторая может повторяться после изменений продукта, поэтому назначение групп проверяют регулярно.\n\nДля проверки рандомизации используют SRM и A/A/B-тест.', 121: 'A/A/B-тест проводят, когда не хотят ограничиваться отдельной проверкой SRM: кроме обычных A/B-групп держат ещё одну контрольную группу без воздействия. Сначала сравнивают две контрольные группы A между собой — эффекта быть не должно; затем тестовую группу B сравнивают с контрольной, чтобы оценить наличие и размер эффекта.\n\nВажно:\n- дополнительная контрольная группа требует большего размера выборки;\n- если контрольную группу увеличить нельзя, её делят на две подгруппы адекватного размера и сравнивают B с изначально запланированной контрольной; такой подход требует дополнительной проверки и подходит не всегда — например, если рандомизация наделяет всех участников теста уникальным атрибутом, проблема разбиения может не проявиться в A/A-сравнении;\n- две контрольные группы объединяют в одну и сравнивают с B; сравнение с каждой отдельно или с «лучшей» контрольной группой хуже (если вообще корректно).', 122: '\n### Итоги\n\n- **A/B-тест — рандомизированный эксперимент:** рандомизация позволяет трактовать разницу между группами как эффект изменения.\n- **Дизайн фиксируется до запуска:** гипотеза, метрики и их роли, критерий, $\\alpha$, $\\beta$, MDE, размер выборки и длительность.\n- **Ошибки I и II рода неизбежны, но контролируемы.** MDE убывает как $1/\\sqrt{n}$.\n- **p-value — не вероятность верности $H_0$, а незначимый результат — не доказательство отсутствия эффекта.** Отчитываться лучше эффектом с доверительным интервалом.\n- **Критерий выбирается под метрику и проверяется на A/A- и A/B-симуляциях.** Дисперсия считается на уровне единицы рандомизации.\n- **Перед анализом проверяют SRM, а на промежуточные результаты не смотрят без специальных методов** (последовательного тестирования или других методов, рассчитанных на многократные проверки).'}


def _nb():
    return json.loads(NB.read_text(encoding='utf-8'))


def _base_nb():
    return json.loads(subprocess.check_output(['git', 'show', f'{BASE_H}:{REL}'], cwd=ROOT).decode('utf-8'))


def _src(c):
    s = c.get('source', '')
    return ''.join(s) if isinstance(s, list) else s


def _cid(c):
    return c.get('id') or (c.get('metadata') or {}).get('id')


def _sha(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def _canon(o):
    return json.dumps(o, sort_keys=True, ensure_ascii=False, separators=(',', ':'))


def _paras(text):
    return [p.strip() for p in re.split(r'\n\s*\n', text.strip()) if p.strip()]


def _atx(text):
    return [m.group(1) for m in re.finditer(r'^#{1,6} (.+?)\s*$', text, re.M)]


def _stdout(cell):
    parts = []
    for o in cell.get('outputs') or []:
        if o.get('output_type') == 'stream' and o.get('name', 'stdout') == 'stdout':
            t = o.get('text', '')
            parts.append(''.join(t) if isinstance(t, list) else t)
    return ''.join(parts)


# ---------------------------------------------------------------- INV-01

def test_l02_01h_01_structure_and_protected():
    nb, base = _nb(), _base_nb()
    cells, bcells = nb['cells'], base['cells']
    assert len(cells) == len(bcells) == 128
    assert {k: v for k, v in nb.items() if k != 'cells'} == {k: v for k, v in base.items() if k != 'cells'}
    changed = [i for i, (a, b) in enumerate(zip(bcells, cells)) if _src(a) != _src(b)]
    assert changed == CHANGED, changed
    for i, (a, b) in enumerate(zip(bcells, cells)):
        assert _cid(a) == _cid(b), i
        assert a['cell_type'] == b['cell_type'], i
        assert (a.get('metadata') or {}) == (b.get('metadata') or {}), i
        assert a.get('outputs') == b.get('outputs'), ('outputs changed', i)
        assert a.get('execution_count') == b.get('execution_count'), ('execution_count changed', i)
    assert all(cells[i]['cell_type'] == 'markdown' for i in CHANGED)
    assert len([c for c in cells if c['cell_type'] == 'code']) == 23
    assert [i for i, c in enumerate(cells) if c['cell_type'] == 'code' and 'interact(' in _src(c)] == [42, 48]
    unchanged = (104, 106, 107, 108, 109, 111, 112, 113, 115, 117, 118, 119, 120, 123, 124, 125, 126, 127, 17, 31, 32, 18, 22)
    for i in unchanged:
        assert _src(cells[i]) == _src(bcells[i]), i
        assert (cells[i].get('metadata') or {}) == (bcells[i].get('metadata') or {}), i
        assert cells[i].get('outputs') == bcells[i].get('outputs'), i
    assert '<img src="assets/l02_peeking.gif" alt="Анимация: в A/A-тестах доля ложных прокрасов растёт с каждым днём подглядывания" width="100%">' in _src(cells[111])
    assert '0.001' in _src(cells[118]) and 'playbook/srm-runbook.md' in _src(cells[118])
    assert '<details>' in _src(cells[123]) and '<details>' in _src(cells[126]) and '<summary>Разбор</summary>' in _src(cells[126])
    assert '21.4' in _stdout(cells[112]) and '4.3' in _stdout(cells[112])
    assert _src(cells[125]).strip() and cells[125].get('outputs')
    sys.path.insert(0, str(TESTS))
    import test_AI_core_untouched as ai
    for i in (17, 32):
        assert ai.P107_CELLS[('02', _cid(cells[i]))] == _sha(_src(cells[i])), i
    assert _sha(_src(cells[31])) == '3ef0b6bfd76b93280b421e89c537431b5375fc48b592a05e69530a77423c0ba7'
    assert _sha(_src(cells[32])) == '9553a1f731b135db85469ff9e729da68ca163b2d1b9454a51e0b95488dd284ae'
    refs = tomllib.loads((ROOT / 'practice-kit/kit/refs.toml').read_text(encoding='utf-8'))['refs']
    texts = [_src(c) for c in cells]
    for ref in refs.values():
        if ref['lecture'] == '02':
            assert sum(1 for t in texts for ln in _atx(t) if ln == ref['heading']) == 1, ref['heading']


# ---------------------------------------------------------------- INV-02

def test_l02_01h_02_texts_box_terms_numbers():
    cells = _nb()['cells']
    for i, target in TARGETS.items():
        assert _src(cells[i]) == target, i
    s105 = _src(cells[105])
    for w in ('Подглядывание (peeking)', 'Нарушения RCT', 'SRM (Sample Ratio Mismatch)', 'A/A/B'):
        assert w in s105, w
    for bad in ('занятие 09', 'позже в курсе'):
        assert bad not in s105, bad
    assert len([ln for ln in s105.split('\n') if ln.startswith('- **')]) == 4
    s110 = _src(cells[110])
    assert len(_paras(s110)) == 2
    for w in ('**Peeking (подглядывание)**', 'FWER', '5%', '$\\alpha$'):
        assert w in s110, w
    s114 = _src(cells[114])
    assert s114.startswith('**Что показывает вывод.** ') and len(_paras(s114)) == 1 and '\n' not in s114
    for w in ('21.4%', '4.3', '5%', 'последовательное тестирование'):
        assert w in s114, w
    for bad in ('занятие 09', 'позже в курсе'):
        assert bad not in s114, bad
    s116 = _src(cells[116])
    for w in ('Гомогенность групп', 'Независимость', 'Рандомизация', 'SRM', 'A/A/B'):
        assert w in s116, w
    for bad in ('http://', 'https://', 'занятие 11', 'занятие 12', 'позже в курсе', 'Курс II'):
        assert bad not in s116, bad
    s121 = _src(cells[121])
    for w in ('A/A/B', 'две контрольные', 'подгруппы', 'объединяют'):
        assert w in s121, w
    assert 'medium.com' not in s121 and 'http://' not in s121 and 'https://' not in s121
    s122 = _src(cells[122])
    assert s122.startswith('\n### Итоги\n\n')
    assert len([ln for ln in s122.split('\n') if ln.startswith('- **')]) == 6
    for w in ('$1/\\sqrt{n}$', 'SRM', 'последовательн', 'p-value — не вероятность верности $H_0$'):
        assert w in s122, w
    for bad in ('занятие 09', 'позже в курсе', 'П1', 'П2', 'http://', 'https://'):
        assert bad not in s122, bad
    for i, lim in ((105, 900), (110, 1100), (114, 400), (116, 1800), (121, 1600), (122, 1500)):
        assert len(_src(cells[i])) <= lim, (i, len(_src(cells[i])))
        assert 'http://' not in _src(cells[i]) or i == 121, i
        assert 'https://' not in _src(cells[i]) or i == 121, i
    for i in (105, 110, 114, 116, 121):
        assert _atx(_src(cells[i])) == [], (i, _atx(_src(cells[i])))
    assert _atx(s122) == ['Итоги']


# ---------------------------------------------------------------- INV-03

def test_l02_01h_03_registries_and_numcheck():
    nb = _nb()
    reg = json.loads((TESTS / 'l0201_registry.json').read_text(encoding='utf-8'))
    old_reg = json.loads(subprocess.check_output(['git', 'show', f'{BASE_H}:tests/l0201_registry.json'], cwd=ROOT).decode('utf-8'))
    assert reg['lesson'] == '02' and len(reg['cells']) == 128 and reg['ported_outputs'] == {}
    assert reg['notebook_meta_sha256'] == old_reg['notebook_meta_sha256'] == _sha(_canon({k: v for k, v in nb.items() if k != 'cells'}))
    for i, (c, rec, old) in enumerate(zip(nb['cells'], reg['cells'], old_reg['cells'])):
        assert rec['id'] == old['id'] == _cid(c), i
        assert rec['type'] == old['type'] == c['cell_type'], i
        assert rec['metadata_sha256'] == old['metadata_sha256'] == _sha(_canon(c.get('metadata') or {})), i
        assert rec['source_sha256'] == _sha(_src(c)), i
        assert (rec['source_sha256'] != old['source_sha256']) == (i in CHANGED), i

    sys.path.insert(0, str(TESTS))
    import test_AI_core_untouched as ai
    import numcheck
    assert ai.l0201_problems(nb) == []
    for idx in CHANGED + [17, 31, 32]:
        mut = copy.deepcopy(nb)
        c = mut['cells'][idx]
        c['source'].append('\n# x\n' if c['cell_type'] == 'code' else 'x')
        assert ai.l0201_problems(mut), ('source mutation not detected', idx)
    mut = copy.deepcopy(nb)
    mut['cells'][105].setdefault('metadata', {})['x'] = 1
    assert ai.l0201_problems(mut)
    mut = copy.deepcopy(nb)
    mut['metadata']['x'] = 1
    assert ai.l0201_problems(mut)
    mut = copy.deepcopy(nb)
    mut['cells'].pop()
    assert ai.l0201_problems(mut)

    # фактический пересчёт numcheck
    code = [c for c in nb['cells'] if c['cell_type'] == 'code']
    actual = {}
    for c in nb['cells']:
        if c['cell_type'] != 'markdown':
            continue
        toks = [m.group(0) for m in numcheck.NUM_RE.finditer(_src(c))]
        u = numcheck.unconfirmed(toks, code, ('id', 'pct'))
        if u:
            actual[_cid(c) or '#'] = sorted(set(u))

    pr = json.loads((TESTS / 'p106_registry.json').read_text(encoding='utf-8'))
    old_pr = json.loads(subprocess.check_output(['git', 'show', f'{BASE_H}:tests/p106_registry.json'], cwd=ROOT).decode('utf-8'))
    base06 = json.loads(subprocess.check_output(['git', 'show', '06d750a3:tests/p106_registry.json'], cwd=ROOT).decode('utf-8'))
    l02, old_l02, base_l02 = pr['lectures']['02'], old_pr['lectures']['02'], base06['lectures']['02']
    expected_changed = [2, 4, 5, 6, 7, 8, 9, 10, 12, 13, 16, 17, 18, 19, 21, 22, 23, 25, 28, 30, 32, 35, 37, 38, 40, 42, 44, 46, 47, 48, 49, 51, 54, 55, 56, 57, 58, 59, 62, 63, 64, 65, 66, 67, 73, 74, 75, 76, 77, 81, 82, 83, 84, 85, 87, 88, 91, 92, 93, 94, 98, 99, 101, 102, 103, 105, 108, 110, 112, 114, 116, 121, 122]
    assert l02['changed'] == expected_changed
    assert l02['after_cells'] == 128 and l02['only_removed'] == 45 and l02['before_cells'] == 173
    for i in range(128):
        assert l02['cells'][i]['sha256'] == _sha(_src(nb['cells'][i])), i
    for i in CHANGED:
        assert l02['cells'][i]['changed'] is True, i
        assert l02['cells'][i]['before_sha256'] == base_l02['cells'][i]['before_sha256'], i
        assert l02['cells'][i]['before_sha256'] == old_l02['cells'][i]['before_sha256'], i
        assert l02['cells'][i]['id'] == base_l02['cells'][i]['id'], i
        assert l02['cells'][i]['type'] == base_l02['cells'][i]['type'] == 'markdown', i
    for i in range(128):
        if i not in CHANGED:
            assert l02['cells'][i]['changed'] == old_l02['cells'][i]['changed'], i
            assert l02['cells'][i]['sha256'] == old_l02['cells'][i]['sha256'], i
    assert pr['reading']['total_visible'] == old_pr['reading']['total_visible'] == 1753
    assert pr['reading']['total_slides'] == old_pr['reading']['total_slides'] == 503
    assert pr['reading']['lectures']['l02']['visible'] == 128 and pr['reading']['lectures']['l02']['slides'] == 30
    h = hashlib.sha256()
    for c in nb['cells']:
        h.update(_src(c).encode('utf-8') + b'\x00')
    vis = h.hexdigest()
    assert pr['reading']['lectures']['l02']['visible_sha256'] == vis
    assert pr['reading']['all']['l02']['visible_sha256'] == vis
    assert vis != old_pr['reading']['lectures']['l02']['visible_sha256']
    assert pr['reading']['all']['l02']['slides_sha256'] == pr['reading']['lectures']['l02']['slides_sha256']
    expected_nc = {k: v for k, v in old_pr['numcheck_before']['02'].items()
                   if k not in NUMCHECK_D_REMOVED | NUMCHECK_H_REMOVED}
    assert len(expected_nc) == 12
    assert actual == expected_nc == pr['numcheck_before']['02']
    for k in NUMCHECK_D_REMOVED | NUMCHECK_H_REMOVED:
        assert k not in pr['numcheck_before']['02'], k


# ---------------------------------------------------------------- INV-04

def test_l02_01h_04_build_and_headless(built_site):
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    assert 'slides 503' in built_site.proc.stdout
    d = json.loads((built_site.out / 'env' / 'data' / 'l02.json').read_text(encoding='utf-8'))
    assert len(d['cells']) == 128 and len(d['slides']) == 30
    assert not any('frames' in c for c in d['cells'])
    pr = json.loads((TESTS / 'p106_registry.json').read_text(encoding='utf-8'))
    slides_sha = _sha(_canon(d['slides']))
    assert pr['reading']['lectures']['l02']['slides_sha256'] == slides_sha
    assert pr['reading']['all']['l02']['slides_sha256'] == slides_sha
    chk = subprocess.run([sys.executable, str(ROOT / 'env' / 'build.py'), '--check', '--root', str(ROOT),
                          '--out', str(built_site.out)], capture_output=True, text=True, encoding='utf-8')
    assert chk.returncode == 0, chk.stdout + chk.stderr
    assert '24 из 24 ok' in chk.stdout

    from test_ENV26 import _headless, _evaluate, _wait, _static_server
    with _headless() as cdp, _static_server(built_site.out / 'env') as base:
        cdp.call('Page.navigate', {'url': base + '/read.html#l02'})
        assert _wait(cdp, "document.querySelectorAll('.cell').length > 100", 90)
        assert _wait(cdp, "document.querySelectorAll('.box[data-box=\"walkthrough\"]').length === 14", 60)
        got = _evaluate(cdp, r"""(() => {
          const boxEls = Array.from(document.querySelectorAll('.box[data-box="walkthrough"]'));
          const boxes = boxEls.map(b => ({id: b.closest('.cell').id,
            label: b.querySelector('.box-label') ? b.querySelector('.box-label').textContent.trim() : null,
            paras: b.querySelectorAll('p:not(.box-label)').length}));
          const cellText = id => { const c = document.getElementById(id); return c ? c.innerText : ''; };
          const img111 = document.querySelector('#cell-111 img');
          const c123 = document.getElementById('cell-123'), c126 = document.getElementById('cell-126');
          return {boxes, codeBlocks: document.querySelectorAll('details.code-block').length,
            katex: document.querySelectorAll('.katex-display').length,
            overflow: Array.from(document.querySelectorAll('.katex-display')).map(e => ({id: e.closest('.cell') ? e.closest('.cell').id : '', over: e.scrollWidth > e.clientWidth + 1})).filter(x => x.over),
            tables: document.querySelectorAll('.cell table').length,
            pan: document.querySelectorAll('.frames-panel').length,
            ranges: document.querySelectorAll('input[type=range]').length,
            interactive: document.querySelectorAll('.cell-interactive').length,
            img111: img111 ? {src: img111.getAttribute('src'), alt: img111.getAttribute('alt'), width: img111.getAttribute('width')} : null,
            d123: c123 ? c123.querySelectorAll('details').length : -1,
            d126: c126 ? c126.querySelectorAll('details').length : -1,
            sum126: c126 && c126.querySelector('details summary') ? c126.querySelector('details summary').textContent.trim() : null,
            img108: document.querySelectorAll('#cell-108 img').length,
            img112: document.querySelectorAll('#cell-112 img').length,
            text: document.body.innerText,
            t105: cellText('cell-105'), t110: cellText('cell-110'), t114: cellText('cell-114'),
            t116: cellText('cell-116'), t121: cellText('cell-121'), t122: cellText('cell-122'), t125: cellText('cell-125')};
        })()""")
        urls = cdp.urls()
        bad_urls = [u for u in urls if '/api/' in u or u.startswith('ws://') or u.startswith('wss://') or 'server.json' in u]
        assert not [f for f in cdp.http_failures() if not f[1].endswith('/favicon.ico')], cdp.http_failures()
    assert [b['id'] for b in got['boxes']] == ['cell-19', 'cell-23', 'cell-40', 'cell-44', 'cell-49', 'cell-59', 'cell-67', 'cell-77', 'cell-85', 'cell-88', 'cell-93', 'cell-99', 'cell-103', 'cell-114'], got['boxes']
    assert all(b['label'] == 'Что показывает вывод' for b in got['boxes'])
    for b in got['boxes']:
        assert b['paras'] == 1, b
    assert got['codeBlocks'] == 21 and got['katex'] == 35
    assert {x['id'] for x in got['overflow']} == {'cell-32'}, got['overflow']
    assert got['tables'] == 5 and got['pan'] == 0 and got['ranges'] == 0 and got['interactive'] == 2
    assert got['img111'] and got['img111']['src'] and got['img111']['src'].endswith('assets/l02_peeking.gif')
    assert got['img111']['alt'] == 'Анимация: в A/A-тестах доля ложных прокрасов растёт с каждым днём подглядывания'
    assert got['img111']['width'] == '100%'
    assert got['d123'] >= 1 and got['d126'] >= 1 and got['sum126'] == 'Разбор'
    assert got['img108'] >= 1 and got['img112'] >= 1
    assert got['t125'].strip()
    for w in ('Подглядывание (peeking)', 'Peeking (подглядывание)',
              '21.4%', 'A/B-тест — реализация методологии рандомизированного контролируемого испытания (RCT)',
              'A/A/B-тест проводят', 'Итоги'):
        assert w in got['text'], w
    for key, bad in (('t105', 'занятие 09'), ('t105', 'позже в курсе'), ('t110', 'занятие 09'),
                     ('t114', 'занятие 09'), ('t114', 'позже в курсе'), ('t116', 'занятие 11'),
                     ('t116', 'занятие 12'), ('t116', 'Курс II'), ('t121', 'medium.com'), ('t122', 'занятие 09'),
                     ('t122', 'позже в курсе')):
        assert bad not in got[key], (key, bad)
    assert bad_urls == [], bad_urls


# ---------------------------------------------------------------- INV-05

def test_l02_01h_05_boundaries_and_reports():
    out = subprocess.check_output(['git', 'diff', '--name-only', MAIN_HTC, '--', 'env', 'practice-kit', 'figures',
                                   'assets', 'tests/test_L01_04.py', 'tests/test_L01_09.py', 'tests/l0104_registry.json',
                                   'tests/test_P1_06.py', 'tests/test_P1_04_lecture.py',
                                                                      'README.md'], cwd=ROOT).decode().splitlines()
    # PLAN-REG-2/3 в main после интеграции L02-01z законно изменил эти два не-L02 файла;
    # иных изменений в защищаемых зонах быть не должно (L02-01z, приёмка 2027-01-02).
    assert set(out) <= {'env/schema_convert.py', 'practice-kit/kit/export.py'}, out
    touched = subprocess.check_output(['git', 'diff', '--name-only', MAIN_HTC, '--',
                                       '1. Дизайн и анализ экспериментов'], cwd=ROOT).decode().splitlines()
    # PLAN-REG-2/3 в main также законно изменил bank-документы; лекция 02 — единственная
    # изменённая лекция, иных файлов в доменной папке нет (L02-01z, приёмка 2027-01-02).
    assert set(touched) == {REL, '1. Дизайн и анализ экспериментов/bank/05a-p5-clusters.md',
                            '1. Дизайн и анализ экспериментов/bank/05b-p6-bayes.md',
                            '1. Дизайн и анализ экспериментов/bank/index.md'}, touched
    assert (ROOT / 'reports' / 'coder-L02-01h.md').exists()
