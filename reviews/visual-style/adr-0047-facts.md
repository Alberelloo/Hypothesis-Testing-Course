# ADR 0047 — факты по открытым вопросам 4–6

**Дата:** 2026-12-18 · **Ветка:** `autonomous-merged`, HEAD `2546455` · **Автор:** аналитик VIS (`analyst-vis-facts`, по заданию ведущего).
**Назначение:** материалы для раздела «Открытые вопросы» [docs/decisions/0047-visual-language.md](../../docs/decisions/0047-visual-language.md) (вопросы 4–6), чтобы заказчик только принял решение.
**Границы:** в репозитории не изменён ни один файл, кроме этого; коммитов нет; пакеты не ставились; Docker использован только для чтения списка шрифтов в образе `course-tests:latest` (две команды `docker run --rm … python -c`). Зонды лежат вне репозитория — `C:\Users\Ivano\AppData\Local\Temp\vis-facts\` (там же сохранены выводы `*.out.txt`); запускались `.venv-tests\Scripts\python.exe` (stdlib; Pillow — только для замера ширины строк в п. 3.3).

Как читать: «Зонд» — код, «Вывод» — дословный вывод команды (длинные таблицы сокращены, сокращение помечено `…`), «Заключение» — 1–2 фразы, «Расхождения» — с разведкой (ADR 0047, `reviews/visual-style/inventory.md`, `infra-audit.md`, бэклогом). Каждое число взято из показанного вывода; всё, что не подтверждено выводом, помечено «оценка» или «эвристика».

---

## 1. Вопрос 4 (D5 — JS-рендер): укладываются ли кадры ENV-21 в бюджет и есть ли дубль «статика + interact»

Вопрос ADR (стр. 249–250): «есть ли в курсе визуализации, для которых кадры не укладываются в бюджет ENV-21 и нужен JS-рендер из данных (решается отчётом VIS-05 по ENV-178)?». Дополнительно проверяем утверждение о дублях «статика + interact»: в задании и бэклоге (ENV-58, VIS-08) — «у 15 из 33», в инвентаре §4 — «у 18 из 33».

### 1.1 Бюджет — `figures/interact.json`

```
{ "version": 1, "grid": 20, "frame_budget_s": 240,
  "limits": { "file_mb": 3, "call_mb": 18, "lesson_mb": 40, "course_mb": 60, "svg_call_mb": 1.5 },
  "overrides": [] }
```

То есть пороги: файл 3 МиБ · вызов 18 МиБ · занятие 40 МиБ · курс 60 МиБ · SVG-вызов 1,5 МиБ (сверх — пересъёмка парой PNG, ENV-47).

### 1.2 Зонд 1 — все interact-наборы по манифестам (`probe_interact.py`)

```python
# probe_interact.py — зонд по interact-наборам корпуса для ADR 0047, вопрос 4 (D5 / ENV-21 / ENV-58).
# Только stdlib. Аргумент — корень репозитория. Ничего не пишет.
import json
import re
import sys
from pathlib import Path

ROOT = Path(sys.argv[1])
FIG = ROOT / 'figures'
NB_DIR = ROOT / '1. Дизайн и анализ экспериментов'
MiB = 1048576

cfg = json.loads((FIG / 'interact.json').read_text(encoding='utf-8'))
lim = cfg['limits']
call_b = int(lim['call_mb'] * MiB)
lesson_b = int(lim['lesson_mb'] * MiB)
course_b = int(lim['course_mb'] * MiB)
svg_b = int(lim['svg_call_mb'] * MiB)
file_b = int(lim['file_mb'] * MiB)
print('interact.json: grid=%s frame_budget_s=%s limits=%s (call=%d Б, svg_call=%d Б, lesson=%d Б, course=%d Б, file=%d Б)'
      % (cfg['grid'], cfg['frame_budget_s'], lim, call_b, svg_b, lesson_b, course_b, file_b))


def norm_fixed(e):
    f = e.get('fixed')
    if isinstance(f, dict):
        return [f]
    return f or []


rows = []
lesson_tot = {}
statuses, reasons, kinds_cnt = {}, {}, {}
disk_mismatch = []
for mp in sorted(FIG.glob('*/manifest.json')):
    m = json.loads(mp.read_text(encoding='utf-8'))
    slug = mp.parent.name
    ents = m.get('interact')
    if ents is None:
        print('%s: interact=None (манифест до ENV-21)' % slug)
        continue
    for e in ents:
        frames = e.get('frames') or []
        total = sum(f.get('bytes', 0) for f in frames)
        kinds = sorted({f.get('kind') for f in frames})
        params = e.get('params') or []
        fixed = norm_fixed(e)
        ax = e.get('axis') or {}
        # сверка с диском: сумма размеров файлов кадров + ref
        disk = 0
        for f in frames:
            for p in (f.get('files') or {}).values():
                q = mp.parent / p
                disk += q.stat().st_size if q.is_file() else 0
            if f.get('plotly'):
                q = mp.parent / f['plotly']
                disk += q.stat().st_size if q.is_file() else 0
            if f.get('html'):
                q = mp.parent / 'interact' / f['html']
                disk += q.stat().st_size if q.is_file() else 0
            if f.get('txt'):
                q = mp.parent / 'interact' / f['txt']
                disk += q.stat().st_size if q.is_file() else 0
        if e.get('status') == 'ok' and disk != total:
            disk_mismatch.append((slug, e.get('cell'), total, disk))
        rows.append(dict(slug=slug, cell=e.get('cell'), call=e.get('call'), status=e.get('status'),
                         reason=e.get('reason'), kind=','.join(kinds), n=len(frames), total=total,
                         nparams=len(params), nfixed=len(fixed), axis=ax.get('name'), axtype=ax.get('type'),
                         t_first=e.get('t_first') or 0.0, t_frames=e.get('t_frames') or 0.0,
                         trunc=bool(e.get('truncated')), ref=bool(e.get('ref')),
                         maxframe=max((max(f.get('sizes') or [0]) for f in frames), default=0),
                         disk=disk))
        statuses[e.get('status')] = statuses.get(e.get('status'), 0) + 1
        if e.get('status') == 'static':
            reasons[e.get('reason')] = reasons.get(e.get('reason'), 0) + 1
        for k in kinds:
            kinds_cnt[k] = kinds_cnt.get(k, 0) + 1
        lesson_tot[slug] = lesson_tot.get(slug, 0) + total

print('\n=== 1. Записи interact в манифестах ===')
print('записей: %d; статусы: %s; причины static: %s; типы кадров: %s'
      % (len(rows), statuses, reasons, kinds_cnt))
print('расхождение манифест ↔ диск (bytes vs сумма файлов кадров+ref): %d' % len(disk_mismatch))
for x in disk_mismatch:
    print('  ', x)

ok = [r for r in rows if r['status'] == 'ok']
print('\n=== 2. Таблица ok-наборов (по одному вызову; budget call_mb=%d Б) ===' % call_b)
print('slug   cell                 call kind    n  frames_bytes  %call  %svg_thr  maxfile  params/fixed  axis:type            t_first  t_frames  trunc ref')
for r in sorted(ok, key=lambda r: -r['total']):
    pc = 100.0 * r['total'] / call_b
    ps = 100.0 * r['total'] / svg_b if r['kind'] == 'svg' else float('nan')
    print('%-5s %-20s %4s %-7s %2d %12d %6.1f%% %8s %8d  %d/%d  %-18s %6.2f %8.2f  %s %s'
          % (r['slug'], r['cell'], r['call'], r['kind'], r['n'], r['total'], pc,
             ('%6.1f%%' % ps) if r['kind'] == 'svg' else '   —   ', r['maxframe'],
             r['nparams'], r['nfixed'], '%s:%s' % (r['axis'], r['axtype']), r['t_first'], r['t_frames'],
             'T' if r['trunc'] else '-', 'ref' if r['ref'] else '-'))

print('\n=== 3. static-записи (без кадров) ===')
for r in rows:
    if r['status'] != 'ok':
        print('  %-5s %-20s status=%s reason=%s' % (r['slug'], r['cell'], r['status'], r['reason']))

near = [r for r in ok if 0.8 * call_b <= r['total'] <= call_b]
over = [r for r in ok if r['total'] > call_b]
near_svg = [r for r in ok if r['kind'] == 'svg' and r['total'] > svg_b]
print('\n=== 4. Итог по бюджетам ===')
tot_all = sum(r['total'] for r in ok)
print('ok-наборов: %d; кадров всего: %d; сумма кадров: %d Б (%.2f МиБ) из course_mb=%d Б (%.2f МиБ) → %.1f%%'
      % (len(ok), sum(r['n'] for r in ok), tot_all, tot_all / MiB, course_b, course_b / MiB, 100.0 * tot_all / course_b))
print('по типам: ' + ', '.join('%s: %d наборов / %d кадров / %.2f МиБ' % (
    k, sum(1 for r in ok if r['kind'] == k), sum(r['n'] for r in ok if r['kind'] == k),
    sum(r['total'] for r in ok if r['kind'] == k) / MiB) for k in sorted(kinds_cnt)))
print('≥ 80%% бюджета вызова (%d Б): %d' % (call_b, len(near)))
for r in near:
    print('   %-5s %-20s %.2f МиБ = %.1f%%' % (r['slug'], r['cell'], r['total'] / MiB, 100.0 * r['total'] / call_b))
print('> 100%% бюджета вызова: %d' % len(over))
print('максимальная доля бюджета вызова среди ok: %.1f%% (%s %s)'
      % (max(100.0 * r['total'] / call_b for r in ok), max(ok, key=lambda r: r['total'])['slug'],
         max(ok, key=lambda r: r['total'])['cell']))
print('SVG-наборов сверх порога PNG svg_call_mb=%d Б: %d (после перехода на PNG): %s'
      % (svg_b, len(near_svg), [(r['slug'], r['cell']) for r in near_svg]))
print('PNG-наборов: %d; из них ≥ 80%% порога SVG (т.е. SVG не влез бы): %d'
      % (sum(1 for r in ok if r['kind'] == 'png'),
         sum(1 for r in ok if r['kind'] == 'png' and r['total'] > svg_b)))
print('кадров с файлом > file_mb=%d Б: %d' % (file_b, sum(1 for r in ok if r['maxframe'] > file_b)))
print('время: t_frames > frame_budget_s=%s: %d; max t_frames=%.1f с (%s %s); max t_first=%.2f с'
      % (cfg['frame_budget_s'], sum(1 for r in ok if r['t_frames'] > cfg['frame_budget_s']),
         max(r['t_frames'] for r in ok), max(ok, key=lambda r: r['t_frames'])['slug'],
         max(ok, key=lambda r: r['t_frames'])['cell'], max(r['t_first'] for r in ok)))
print('сеток усечено (truncated): %d; n≠grid=%s: %s' % (
    sum(1 for r in ok if r['trunc']), cfg['grid'],
    [(r['slug'], r['cell'], r['n']) for r in ok if r['n'] != cfg['grid']]))
print('число параметров у ok-наборов (всего/зафиксировано): ' +
      ', '.join(sorted({'%d/%d' % (r['nparams'], r['nfixed']) for r in ok})))
print('один параметр (слайдер без «зафиксировано»): %d; 2–4 параметра: %d; ≥5: %d' % (
    sum(1 for r in ok if r['nparams'] == 1), sum(1 for r in ok if 2 <= r['nparams'] <= 4),
    sum(1 for r in ok if r['nparams'] >= 5)))
print('по занятиям (сумма кадров, %d Б = lesson_mb):' % lesson_b)
for s in sorted(lesson_tot):
    print('   %-4s %10d Б  %5.1f%%  (%d наборов)' % (s, lesson_tot[s], 100.0 * lesson_tot[s] / lesson_b,
                                                   sum(1 for r in ok if r['slug'] == s)))

# ---- ноутбуки: счёт interact-ячеек и FigureWidget -------------------------------------------
print('\n=== 5. Ноутбуки: interact( / FigureWidget ===')


def src_of(c):
    s = c.get('source', '')
    return ''.join(s) if isinstance(s, list) else s


def cid(c, i):
    return c.get('id') or (c.get('metadata') or {}).get('id') or 'c%d' % i


nb_cells = []   # (slug, idx, id, kind)
nb_slugs = set()
for nb in sorted(NB_DIR.glob('*/*.ipynb')):
    d = nb.parent.name
    slug = ('p' + re.match(r'П(\d+)', d).group(1)) if d.startswith('П') else ('l' + re.match(r'(\d+)', d).group(1).zfill(2))
    nb_slugs.add(slug)
    nbj = json.loads(nb.read_text(encoding='utf-8'))
    for i, c in enumerate(nbj['cells']):
        if c['cell_type'] != 'code':
            continue
        s = src_of(c)
        kind = []
        if re.search(r'(?<![\w.])interact(_manual)?\s*\(', s) and not re.search(r'^\s*def\s+interact', s, re.M):
            kind.append('interact')
        if 'FigureWidget' in s and not s.lstrip().startswith('#'):
            kind.append('fw')
        if kind:
            nb_cells.append((slug, i, cid(c, i), '+'.join(kind)))
inter = [x for x in nb_cells if 'interact' in x[3]]
print('ноутбуков: %d; code-ячеек с interact(: %d в %d занятиях; ячеек с FigureWidget: %d'
      % (len(nb_slugs), len(inter), len({x[0] for x in inter}), sum(1 for x in nb_cells if 'fw' in x[3])))
print('по занятиям: ' + ', '.join('%s %d' % (s, sum(1 for x in inter if x[0] == s))
                                for s in sorted({x[0] for x in inter})))
man_cells = {(r['slug'], r['cell']) for r in rows}
print('записей в манифестах по interact-ячейкам: %d уникальных (slug, cell); статусов: %s' % (len(man_cells), statuses))
```

Команда: `& .venv-tests\Scripts\python.exe probe_interact.py <корень>` (`PYTHONIOENCODING=utf-8`).

Вывод (таблица §2 сокращена: показаны верхние 15 строк из 33, полный вывод — `probe_interact.out.txt`):

```
interact.json: grid=20 frame_budget_s=240 limits={'file_mb': 3, 'call_mb': 18, 'lesson_mb': 40, 'course_mb': 60, 'svg_call_mb': 1.5} (call=18874368 Б, svg_call=1572864 Б, lesson=41943040 Б, course=62914560 Б, file=3145728 Б)

=== 1. Записи interact в манифестах ===
записей: 33; статусы: {'ok': 33}; причины static: {}; типы кадров: {'png': 7, 'svg': 23, 'plotly': 3}
расхождение манифест ↔ диск (bytes vs сумма файлов кадров+ref): 0

=== 2. Таблица ok-наборов (по одному вызову; budget call_mb=18874368 Б) ===
slug   cell                 call kind    n  frames_bytes  %call  %svg_thr  maxfile  params/fixed  axis:type            t_first  t_frames  trunc ref
l10   Av2rA3xrM_tL            1 plotly  20      8231140   43.6%     —           0  2/1  theta:FloatSlider    0.25     2.71  - ref
l02   c34                     1 png     20      2823828   15.0%     —           0  4/3  delta:FloatSlider    0.71    15.58  - ref
l06   gen043                  1 png     17      2719586   14.4%     —           0  4/3  prior_mean:FloatSlider   2.77    46.25  - ref
l13   gen015                  1 png     19      2190538   11.6%     —           0  4/3  prior_mean:FloatSlider   0.71    12.72  - ref
l09   gen007                  1 png     20      2085088   11.0%     —           0  2/1  looks:IntSlider      0.59    13.72  - ref
l01   c46                     1 png     20      1890361   10.0%     —           0  2/1  n:IntSlider          1.86    45.18  - ref
l07   89a828b83d0e            1 png     20      1397494   7.4%     —           0  3/2  uplift_pp:FloatSlider   0.71    10.02  - ref
l12   gen009                  1 png     20      1235173   6.5%     —           0  2/1  icc:FloatSlider      0.88    18.92  - ref
l12   gen015                  1 svg     20      1156311   6.1%    73.5%        0  1/0  icc:FloatSlider      1.23    11.97  - ref
l16   gen046                  1 svg     11      1105260   5.9%    70.3%        0  1/0  publish_rate:FloatSlider   0.44     2.07  - ref
l05   658a38773c2c            1 svg     20       965316   5.1%    61.4%        0  2/1  n_buckets:IntSlider   1.59     8.78  - ref
l02   c40                     1 svg     20       937542   5.0%    59.6%        0  6/5  base_rate:FloatSlider   1.53    16.65  - ref
l04   c75                     1 svg     20       905666   4.8%    57.6%        0  4/3  N:IntSlider          1.07    10.88  - ref
l04   c16                     1 svg     20       868426   4.6%    55.2%        0  3/2  alpha:FloatSlider    1.54     9.33  - ref
l04   c37                     1 svg     20       830046   4.4%    52.8%        0  5/4  m:IntSlider          1.03     6.60  - ref
…
l15   gen030                  1 svg      3        95782    0.5%     6.1%        0  1/0  sigma_b:SelectionSlider   1.37     1.46  - ref

=== 3. static-записи (без кадров) ===

=== 4. Итог по бюджетам ===
ok-наборов: 33; кадров всего: 572; сумма кадров: 37248528 Б (35.52 МиБ) из course_mb=62914560 Б (60.00 МиБ) → 59.2%
по типам: plotly: 3 наборов / 60 кадров / 8.82 МиБ, png: 7 наборов / 136 кадров / 13.68 МиБ, svg: 23 наборов / 376 кадров / 13.03 МиБ
≥ 80% бюджета вызова (18874368 Б): 0
> 100% бюджета вызова: 0
максимальная доля бюджета вызова среди ok: 43.6% (l10 Av2rA3xrM_tL)
SVG-наборов сверх порога PNG svg_call_mb=1572864 Б: 0 (после перехода на PNG): []
PNG-наборов: 7; из них ≥ 80% порога SVG (т.е. SVG не влез бы): 5
кадров с файлом > file_mb=3145728 Б: 0
время: t_frames > frame_budget_s=240: 0; max t_frames=133.7 с (l10 code-035); max t_first=2.88 с
сеток усечено (truncated): 0; n≠grid=20: [('l06', 'gen043', 17), ('l08', 'gen069', 5), ('l08', 'gen105', 6), ('l09', 'gen036', 5), ('l11', 'gen011', 15), ('l13', 'gen015', 19), ('l15', 'gen030', 3), ('l16', 'gen012', 11), ('l16', 'gen046', 11)]
число параметров у ok-наборов (всего/зафиксировано): 1/0, 2/1, 3/2, 4/3, 5/4, 6/5
один параметр (слайдер без «зафиксировано»): 8; 2–4 параметра: 22; ≥5: 3
по занятиям (сумма кадров, 41943040 Б = lesson_mb):
   l01     1890361 Б    4.5%  (1 наборов)
   l02     3761370 Б    9.0%  (2 наборов)
   l04     2604138 Б    6.2%  (3 наборов)
   l05     2383510 Б    5.7%  (4 наборов)
   l06     3325766 Б    7.9%  (2 наборов)
   l07     1985667 Б    4.7%  (2 наборов)
   l08      247431 Б    0.6%  (2 наборов)
   l09     2208465 Б    5.3%  (2 наборов)
   l10     9248587 Б   22.1%  (3 наборов)
   l11      323569 Б    0.8%  (1 наборов)
   l12     4134359 Б    9.9%  (5 наборов)
   l13     2190538 Б    5.2%  (1 наборов)
   l14      737462 Б    1.8%  (1 наборов)
   l15      737782 Б    1.8%  (2 наборов)
   l16     1469523 Б    3.5%  (2 наборов)

=== 5. Ноутбуки: interact( / FigureWidget ===
ноутбуков: 24; code-ячеек с interact(: 33 в 15 занятиях; ячеек с FigureWidget: 3
по занятиям: l01 1, l02 2, l04 3, l05 4, l06 2, l07 2, l08 2, l09 2, l10 3, l11 1, l12 5, l13 1, l14 1, l15 2, l16 2
записей в манифестах по interact-ячейкам: 33 уникальных (slug, cell); статусов: {'ok': 33}
```

Слайдеры и переключатели (по колонке `axis:type`, посчитано по полному выводу): 33 набора — у каждого ровно одна «живая» ось: FloatSlider 21, IntSlider 9, Dropdown 2 (l09 `gen036` spending, l08 `gen069` scheme), SelectionSlider 1 (l15 `gen030` sigma_b). Остальные параметры зафиксированы: 8 наборов с одним параметром, 22 с 2–4 (все, кроме одного, зафиксированы), 3 с ≥ 5.

Вес на диске (PowerShell, все файлы `figures/*/interact/**` — так считает и `build.py`, стр. 301–315):

```
interact/ on disk: files=1147 bytes=39310253 MiB=37.49
of which __ref files: bytes=2061725 MiB=1.97
--- static SVG/PNG pairs total:
bytes=24824451 MiB=23.67
--- l10 plotly per-frame sizes:
n=20 avg=411557 min=392236 max=439906
```

### 1.3 Зонд 2 — дубль «статика + interact»: по содержимому SVG (`probe_dup.py`)

Метод A (по отрисованному): множество токенов-слов (≥ 3 букв) из `<text>` эталонного кадра `__ref-light.svg` против каждой статичной `*-light.svg` того же занятия; метрика — Жаккард, порог 0,50 (выбор порога — мой; между 0,45 и 0,26 разрыв чистый). Метод B (литералы исходника) — неработающий, оставлен в коде для воспроизводимости.

```python
# probe_dup.py — проверка утверждения «33 interact, у N из 33 дубль "статика + interact"» (ADR 0047, вопрос 4).
# Два независимых метода, только stdlib, ничего не пишет. Аргумент — корень репозитория.
#   A (по отрисованному): множество словосочетаний-токенов <text> эталонного кадра interact (__ref-light.svg)
#     против каждой статичной light-SVG того же занятия; метрика — Жаккард множеств токенов (букв ≥ 3).
#   B (по исходнику): строковые литералы ячейки interact (включая тело def в этой же ячейке) против литералов
#     не-interact code-ячеек в окне ±6 ячеек с сохранённым png-выводом (эвристика инвентаря §4); Жаккард.
# «Заявленная пара» — столбец «статичная пара» инвентаря §4 (для сверки).
import json
import re
import sys
from pathlib import Path

ROOT = Path(sys.argv[1])
FIG = ROOT / 'figures'
NB_DIR = ROOT / '1. Дизайн и анализ экспериментов'


def slug_of(dirname):
    if dirname.startswith('П'):
        return 'p' + re.match(r'П(\d+)', dirname).group(1)
    return 'l' + re.match(r'(\d+)', dirname).group(1).zfill(2)


def src_of(c):
    s = c.get('source', '')
    return ''.join(s) if isinstance(s, list) else s


def cid(c, i):
    return c.get('id') or (c.get('metadata') or {}).get('id') or 'c%d' % i


def is_interact(s):
    return bool(re.search(r'(?<![\w.])interact(_manual)?\s*\(', s)) and not re.search(r'^\s*def\s+interact', s, re.M)


def has_png(c):
    for o in c.get('outputs') or []:
        if 'image/png' in (o.get('data') or {}):
            return True
    return False


def lits(s):
    out = set()
    for m in re.finditer(r"""(?:f|r|rf|fr)?(['"])(.*?)(?<!\\)\1""", s, re.S):
        t = m.group(2)
        if len(t) >= 5 and len(re.findall(r'[A-Za-zА-Яа-яЁё]', t)) >= 4:
            out.add(re.sub(r'\s+', ' ', t.strip()))
    return out


def jac(a, b):
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


TOKEN = re.compile(r'[A-Za-zА-Яа-яЁё]{3,}')


def svg_tokens(p):
    t = p.read_text(encoding='utf-8', errors='replace')
    toks = set()
    for m in re.finditer(r'<text[^>]*>(.*?)</text>', t, re.S):
        inner = re.sub(r'<[^>]+>', ' ', m.group(1))
        toks.update(x.lower() for x in TOKEN.findall(inner))
    return toks


# ноутбуки
nb = {}
for p in sorted(NB_DIR.glob('*/*.ipynb')):
    nb[slug_of(p.parent.name)] = json.loads(p.read_text(encoding='utf-8'))

# манифесты
ents = []
for mp in sorted(FIG.glob('*/manifest.json')):
    m = json.loads(mp.read_text(encoding='utf-8'))
    for e in m.get('interact') or []:
        ents.append((mp.parent.name, mp.parent, e))

# заявленные пары инвентаря §4: (slug, interact idx) -> static idx
claimed = {('l01', 46): 48, ('l02', 40): 41, ('l05', 25): 28, ('l05', 33): 28, ('l07', 45): 43, ('l08', 72): 70,
           ('l09', 8): 5, ('l09', 38): 34, ('l11', 11): 8, ('l12', 9): 11, ('l12', 15): 13, ('l12', 23): 25,
           ('l12', 52): 54, ('l12', 64): 66, ('l14', 31): 28, ('l15', 12): 13, ('l15', 31): 32, ('l16', 54): 56}

# индекс ячеек: (slug, id) -> idx
idx_by_id = {}
for s, j in nb.items():
    for i, c in enumerate(j['cells']):
        idx_by_id[(s, cid(c, i))] = i

print('slug  idx  cell-id            kind   A: claimed  best(stat-idx,J)   | B: claimed  best(±6,J)  | invent')
dupA = dupB = dupAny = 0
for slug, d, e in ents:
    cells = nb[slug]['cells']
    ii = idx_by_id.get((slug, e['cell']))
    src_i = src_of(cells[ii]) if ii is not None else ''
    li = lits(src_i)
    ref = e.get('ref') or {}
    refL = d / ref['light'] if ref.get('light') else None
    tok_ref = svg_tokens(refL) if (refL and refL.suffix == '.svg' and refL.is_file()) else None
    cl = claimed.get((slug, ii))
    # статичные light-SVG занятия (без interact/)
    statics = sorted(p for p in d.glob('*-light.svg'))
    bestA = (None, 0.0)
    claimedA = None
    if tok_ref:
        for p in statics:
            cell_id = p.name[:-len('-light.svg')]
            j = jac(tok_ref, svg_tokens(p))
            if j > bestA[1]:
                bestA = (cell_id, j)
            if cl is not None and cell_id == cid(cells[cl], cl):
                claimedA = j
    # метод B
    bestB = (None, 0.0)
    claimedB = None
    if ii is not None:
        for k in range(max(0, ii - 6), min(len(cells), ii + 7)):
            c = cells[k]
            if k == ii or c['cell_type'] != 'code' or is_interact(src_of(c)) or not has_png(c):
                continue
            j = jac(li, lits(src_of(c)))
            if j > bestB[1]:
                bestB = (k, j)
            if cl is not None and k == cl:
                claimedB = j
    a_hit = bestA[1] >= 0.5
    b_hit = bestB[1] >= 0.3
    dupA += a_hit
    dupB += b_hit
    dupAny += (a_hit or b_hit)
    kind = (e.get('frames') or [{}])[0].get('kind')
    fa = ('%.2f' % claimedA) if claimedA is not None else ' —  '
    fb = ('%.2f' % claimedB) if claimedB is not None else ' —  '
    print('%-4s %3d  %-18s %-6s   %s      %-18s %.2f |   %s      %s%.2f | %s'
          % (slug, ii if ii is not None else -1, e['cell'], kind, fa, bestA[0] or '—', bestA[1],
             fb, ('#%s ' % bestB[0]) if bestB[0] is not None else '— ', bestB[1],
             ('#%d' % cl) if cl is not None else '—'))
print('\nМетод A (эталонный SVG ↔ статичный SVG, Жаккард ≥ 0.50): дублей %d из %d (применимо к %d svg-наборам)'
      % (dupA, len(ents), sum(1 for s, d, e in ents if (e.get('frames') or [{}])[0].get('kind') == 'svg')))
print('Метод B (литералы исходника, окно ±6, Жаккард ≥ 0.30): дублей %d из %d' % (dupB, len(ents)))
print('Объединение A ∪ B: %d; заявлено инвентарём §4: %d; заявлено ENV-58/бэклог и VIS-08: 15' % (dupAny, len(claimed)))
```

Вывод (дословно):

```
slug  idx  cell-id            kind   A: claimed  best(stat-idx,J)   | B: claimed  best(±6,J)  | invent
l01   46  c46                png       —        —                  0.00 |   0.06      #52 0.09 | #48
l02   34  c34                png       —        —                  0.00 |    —        — 0.00 | —
l02   40  c40                svg      1.00      c41                1.00 |   0.00      — 0.00 | #41
l04   16  c16                svg       —        wpgH-4J28ndK       1.00 |    —        — 0.00 | —
l04   37  c37                svg       —        c35                1.00 |    —        — 0.00 | —
l04   75  c75                svg       —        TUvTnG90daBO       1.00 |    —        — 0.00 | —
l05    8  7306ba9b0e17       svg       —        d9e3bedaffed       0.10 |    —        — 0.00 | —
l05   25  894333b71090       svg      0.03      7447d2e19c36       0.14 |   0.00      #21 0.03 | #28
l05   33  658a38773c2c       svg      0.16      316a0caaa516       0.16 |   0.05      #28 0.05 | #28
l05   50  885ff11f31ac       svg       —        316a0caaa516       0.07 |    —        — 0.00 | —
l06   60  gen043             png       —        —                  0.00 |    —        — 0.00 | —
l06   79  gen056             svg       —        RVDWY0RnnLCP       0.26 |    —        — 0.00 | —
l07   12  89a828b83d0e       png       —        —                  0.00 |    —        — 0.00 | —
l07   45  6c1296ff7351       svg      0.15      23fc5d3de598       0.15 |   0.07      #43 0.07 | #43
l08   72  gen069             svg      0.50      XUiwjxHrsb2c       0.50 |   0.00      #74 0.04 | #70
l08  120  gen105             svg       —        —                  0.00 |    —        #117 0.12 | —
l09    8  gen007             png       —        —                  0.00 |   0.19      #5 0.19 | #5
l09   38  gen036             svg      0.19      4xAzz9_sozIG       0.21 |   0.13      #34 0.13 | #34
l10   20  Av2rA3xrM_tL       plotly    —        —                  0.00 |    —        — 0.00 | —
l10   30  8b4ToC1BUr4u       plotly    —        —                  0.00 |    —        #33 0.06 | —
l10   56  code-035           plotly    —        —                  0.00 |    —        — 0.00 | —
l11   11  gen011             svg      0.64      gen008             0.64 |   0.07      #8 0.07 | #8
l12   -1  gen009             png       —        —                  0.00 |    —        — 0.00 | —
l12   -1  gen015             svg       —        gen017             1.00 |    —        — 0.00 | —
l12   -1  gen022             svg       —        gen024             1.00 |    —        — 0.00 | —
l12   -1  gen042             svg       —        gen044             1.00 |    —        — 0.00 | —
l12   -1  gen052             svg       —        gen054             1.00 |    —        — 0.00 | —
l13   14  gen015             png       —        —                  0.00 |    —        — 0.00 | —
l14   31  gen031             svg      0.45      gen028             0.45 |   0.00      — 0.00 | #28
l15   12  gen012             svg      1.00      gen013             1.00 |   0.00      — 0.00 | #13
l15   31  gen030             svg      1.00      gen031             1.00 |   0.00      #36 0.04 | #32
l16   12  gen012             svg       —        b10d-estimate      0.23 |    —        #14 0.06 | —
l16   54  gen046             svg      1.00      gen048             1.00 |   0.00      #50 0.05 | #56

Метод A (эталонный SVG ↔ статичный SVG, Жаккард ≥ 0.50): дублей 13 из 33 (применимо к 23 svg-наборам)
Метод B (литералы исходника, окно ±6, Жаккард ≥ 0.30): дублей 0 из 33
Объединение A ∪ B: 13; заявлено инвентарём §4: 18; заявлено ENV-58/бэклог и VIS-08: 15
```

У l12 `idx = −1`: в ноутбуке id ячеек `cell-009…`, в манифесте — `gen009…`; на метод A это не влияет (сравниваются файлы SVG), метод B для l12 неприменим.

### 1.4 Зонд 2б — PNG- и plotly-наборы: по исходнику (`probe_dup_png.py`, эвристика)

Для 10 наборов без SVG-эталона литералы ячейки ∪ литералы тел вызываемых `def` (1 уровень) против не-interact ячеек с png-выводом в окне ±6. Это слабее метода A: одна функция построения с разными аргументами даёт тот же набор литералов.

```python
# probe_dup_png.py — дубль «статика + interact» для наборов, где нет SVG-эталона (PNG/plotly): метод B2.
# Литералы ячейки ∪ литералы тел функций, которые ячейка вызывает (def-ячейки того же ноутбука, 1 уровень),
# против тех же множеств не-interact code-ячеек с png-выводом в окне ±6. Только stdlib. Аргумент — корень.
import json
import re
import sys
from pathlib import Path

ROOT = Path(sys.argv[1])
FIG = ROOT / 'figures'
NB_DIR = ROOT / '1. Дизайн и анализ экспериментов'


def slug_of(d):
    if d.startswith('П'):
        return 'p' + re.match(r'П(\d+)', d).group(1)
    return 'l' + re.match(r'(\d+)', d).group(1).zfill(2)


def src_of(c):
    s = c.get('source', '')
    return ''.join(s) if isinstance(s, list) else s


def cid(c, i):
    return c.get('id') or (c.get('metadata') or {}).get('id') or 'c%d' % i


def is_interact(s):
    return bool(re.search(r'(?<![\w.])interact(_manual)?\s*\(', s)) and not re.search(r'^\s*def\s+interact', s, re.M)


def has_png(c):
    return any('image/png' in (o.get('data') or {}) for o in c.get('outputs') or [])


def lits(s):
    out = set()
    for m in re.finditer(r"""(?:f|r|rf|fr)?(['"])(.*?)(?<!\\)\1""", s, re.S):
        t = m.group(2)
        if len(t) >= 5 and len(re.findall(r'[A-Za-zА-Яа-яЁё]', t)) >= 4:
            out.add(re.sub(r'\s+', ' ', t.strip()))
    return out


def jac(a, b):
    return len(a & b) / len(a | b) if a and b else 0.0


nb = {slug_of(p.parent.name): json.loads(p.read_text(encoding='utf-8')) for p in sorted(NB_DIR.glob('*/*.ipynb'))}


def resolved(s, defs):
    lit = lits(s)
    for name in set(re.findall(r'(?<![\w.])([A-Za-z_]\w*)\s*\(', s)):
        if name in defs:
            lit |= lits(defs[name])
    return lit


targets = [('l01', 46), ('l02', 34), ('l06', 60), ('l07', 12), ('l09', 8), ('l12', 9), ('l13', 14),   # png (по idx инвентаря)
           ('l10', 20), ('l10', 30), ('l10', 56)]                                                   # plotly
inv_claim = {('l01', 46): 48, ('l09', 8): 5, ('l12', 9): 11, ('l14', 31): 28}
print('slug  idx  kind     J(claimed)  best ±6 (idx, J)  lit_interact lit_best')
for slug, ii in targets:
    cells = nb[slug]['cells']
    defs = {}
    for c in cells:
        if c['cell_type'] != 'code':
            continue
        for name in re.findall(r'^\s*def\s+([A-Za-z_]\w*)\s*\(', src_of(c), re.M):
            defs[name] = src_of(c)
    li = resolved(src_of(cells[ii]), defs)
    best = (None, 0.0, 0)
    cl = inv_claim.get((slug, ii))
    jc = None
    for k in range(max(0, ii - 6), min(len(cells), ii + 7)):
        c = cells[k]
        if k == ii or c['cell_type'] != 'code' or is_interact(src_of(c)) or not has_png(c):
            continue
        lk = resolved(src_of(c), defs)
        j = jac(li, lk)
        if j > best[1]:
            best = (k, j, len(lk))
        if cl is not None and k == cl:
            jc = j
    print('%-4s %3d  %-7s  %s         %s%.2f  (%d lit)   %d' % (
        slug, ii, 'plotly' if slug == 'l10' else 'png', ('%.2f' % jc) if jc is not None else ' —  ',
        ('#%d ' % best[0]) if best[0] is not None else '— ', best[1], best[2], len(li)))
```

Вывод (дословно):

```
slug  idx  kind     J(claimed)  best ±6 (idx, J)  lit_interact lit_best
l01   46  png      0.06         #52 0.09  (26 lit)   10
l02   34  png       —           #31 0.91  (29 lit)   32
l06   60  png       —           #54 0.65  (23 lit)   20
l07   12  png       —           #10 0.88  (39 lit)   42
l09    8  png      0.75         #5 0.75  (12 lit)   16
l12    9  png      0.36         #13 0.47  (14 lit)   14
l13   14  png       —           #10 0.72  (13 lit)   18
l10   20  plotly    —           — 0.00  (0 lit)   11
l10   30  plotly    —           #33 0.05  (48 lit)   29
l10   56  plotly    —           — 0.00  (0 lit)   45
```

### 1.5 Зонд 3 — нужна ли где-то свободная навигация (`probe_semantics.py`)

```python
# probe_semantics.py — есть ли в ноутбуках визуализации, которым по смыслу нужна свободная навигация
# (3D, связные виды, зум данных), а не перебор кадров; и сколько plotly-ячеек (ADR 0047: «13 plotly-ячеек, все в л10»).
# Только stdlib. Аргумент — корень репозитория.
import json
import re
import sys
from pathlib import Path

NB_DIR = Path(sys.argv[1]) / '1. Дизайн и анализ экспериментов'
PATTERNS = {
    'mpl 3d (projection=3d|mplot3d|Axes3D)': r"projection\s*=\s*['\"]3d['\"]|mpl_toolkits\.mplot3d|Axes3D",
    'plotly 3d (Scatter3d|Surface|scene)': r'Scatter3d|go\.Surface|\bscene\b',
    'plotly geo/mapbox (Choropleth|scatter_geo|mapbox)': r'Choropleth|scatter_geo|scattermapbox|Choroplethmapbox',
    'plotly rangeslider/rangebreak (зум данных)': r'rangeslider|rangeselector',
    'связные виды (jslink|jsdlink|selection on selection)': r'jslink|jsdlink|selection_points|brush',
    'другие JS-библиотеки (bokeh|altair|bqplot|ipyvolume|pythreejs|datashader)': r'\b(bokeh|altair|bqplot|ipyvolume|pythreejs|datashader)\b',
    'FigureWidget (plotly-кадры, ADR 0040)': r'FigureWidget',
    'go.Figure / plotly.graph_objects (статический plotly)': r'go\.Figure\(|plotly\.graph_objects|px\.',
}
cnt = {k: {} for k in PATTERNS}
plotly_cells = {}
for nb in sorted(NB_DIR.glob('*/*.ipynb')):
    d = nb.parent.name
    slug = ('p' + re.match(r'П(\d+)', d).group(1)) if d.startswith('П') else ('l' + re.match(r'(\d+)', d).group(1).zfill(2))
    j = json.loads(nb.read_text(encoding='utf-8'))
    for i, c in enumerate(j['cells']):
        if c['cell_type'] != 'code':
            continue
        s = c.get('source', '')
        s = ''.join(s) if isinstance(s, list) else s
        for k, p in PATTERNS.items():
            n = len(re.findall(p, s))
            if n:
                cnt[k][slug] = cnt[k].get(slug, 0) + n
        if re.search(r'import plotly|from plotly|FigureWidget', s):
            plotly_cells.setdefault(slug, []).append(i)
for k in PATTERNS:
    print('%-72s %s' % (k, cnt[k] if cnt[k] else '0 совпадений'))
print('code-ячеек с import plotly/FigureWidget по занятиям: ' + '; '.join('%s %d (idx %s)' % (s, len(v), v) for s, v in plotly_cells.items()))
```

Вывод (дословно):

```
mpl 3d (projection=3d|mplot3d|Axes3D)                                    0 совпадений
plotly 3d (Scatter3d|Surface|scene)                                      0 совпадений
plotly geo/mapbox (Choropleth|scatter_geo|mapbox)                        0 совпадений
plotly rangeslider/rangebreak (зум данных)                               0 совпадений
связные виды (jslink|jsdlink|selection on selection)                     0 совпадений
другие JS-библиотеки (bokeh|altair|bqplot|ipyvolume|pythreejs|datashader) 0 совпадений
FigureWidget (plotly-кадры, ADR 0040)                                    {'l10': 3}
go.Figure / plotly.graph_objects (статический plotly)                    {'l10': 12}
code-ячеек с import plotly/FigureWidget по занятиям: l10 5 (idx [6, 20, 27, 30, 56])
```

### 1.6 Заключение

- **JS-рендер из данных не нужен ни одному набору:** все 33 interact-набора имеют статус `ok`, ни один не достигает 80 % бюджета вызова (максимум 43,6 % — l10 `Av2rA3xrM_tL`, plotly, 8 231 140 Б), ни один не превышает бюджет; занятие — максимум 22,1 % (l10), курс — 35,52 МиБ из 60 (59,2 %) по кадрам и 37,49 МиБ (62,5 %) по всем файлам `interact/`. Визуализаций, которым по смыслу нужна свободная навигация (3D, связные виды, зум данных), в ноутбуках нет (0 совпадений по всем шаблонам).
- Единственное «тесное» место — не бюджет вызова, а порог SVG-вызова 1,5 МиБ: 7 наборов сняты PNG-парами — по логике `_shoot21_call` (`figures/runner.py`, стр. 800–805: сумма SVG-файлов вызова сверх порога → PNG-пары, повторное превышение → `static: too_heavy`); манифест причину не хранит (`reason: None`), так что «как SVG не влезли» — вывод из кода, а не из записи. В PNG эти 7 наборов весят 6,5–15,0 % бюджета вызова. Самый тяжёлый набор курса — plotly-кадры l10 (≈ 412 КБ/кадр, 20 кадров): это уже JSON «данные + спецификация» для plotly.js, уменьшать его JS-рендером было бы можно только пересчётом на клиенте, что запрещено (ENV-2) — оценка по структуре кадра.
- **Дубль «статика + interact»:** по содержимому SVG — 13 из 23 SVG-наборов (11 с Жаккардом 1,00); по исходнику среди 7 PNG-наборов — 4 явных (J ≥ 0,72) и 2 вероятных (0,65; 0,47), 1 нет (0,09); plotly — нет. Итого **13 подтверждённых содержимым + 4–6 вероятных по исходнику = 17–19 из 33**.

### 1.7 Расхождения с разведкой

| Где | Что написано | Что показывает код |
|---|---|---|
| `inventory.md` §4 (стр. 377, 415) | «статичная пара найдена у 18 из 33» | 18 подтверждается по счёту, но **не по составу**: 10 из 18 заявок подтверждены содержимым SVG (для l12 `gen015/023/064`, l15 `gen030` и l16 `gen046` пара есть, но с другой статичной ячейкой, чем названо), 2 — по исходнику PNG (l09 8 — 0,75; l12 9 — 0,47 с другой ячейкой), 1 пограничная (l14 `gen031`, J 0,45), 5 не подтверждаются (l01 46 — 0,09; l05 25 — 0,03; l05 33 — 0,16; l07 45 — 0,15; l09 38 — 0,19). Пропущены 3 точных дубля в l04 (`c16`, `c37`, `c75`, J 1,00) и PNG-дубли l02 `c34` (0,91), l07 `12` (0,88), l13 `14` (0,72), l06 `60` (0,65). |
| Бэклог ENV-58 (стр. 1618–1628), VIS-08 (стр. 1772–1777) | «15 из 33» | Ни методом A (13), ни с PNG-эвристикой (17–19) число 15 не получается; источник 15 не найден. |
| Бэклог ENV-21, критерий 1 (стр. 1130) | сетка «N задаётся конфигом, по умолчанию 9» | `interact.json`: `grid: 20` (ENV-47); в манифестах 24 набора по 20 кадров, 9 с меньшим числом точек (5, 6, 11, 15, 17, 19, 3) — дискретные оси, не усечение (`truncated: 0`). |
| ADR 0040 (стр. 83) | бюджет курса 31 457 280 Б (30 МиБ), корпус 29 446 206 Б — «запас 1,92 МиБ» | `interact.json`: `course_mb: 60` (62 914 560 Б); корпус вырос до 39 310 253 Б (все файлы `interact/`), запас 22,5 МиБ (23 604 307 Б). В коде `build.py` запас 30 МиБ по умолчанию, конфиг его перекрывает. |
| `inventory.md`, стр. 441 | «13 plotly-ячеек, png нет ни у одной» (l10) | plotly используется только в l10 (5 ячеек с импортом, 12 ячеек строят `go.Figure`, 3 `FigureWidget`) — 13 не воспроизведено в точности (±1 по способу счёта), суть верна. |

---

## 2. Вопрос 5 — вес шрифтов варианта A

Вопрос ADR (стр. 251): «подтвердить ≈0,5 МБ по фактическим файлам (VIS-02; до проверки — оценка)». Источник числа в ADR — сама таблица D2, строка «Вес» (стр. 78): «≈0,5 МБ на пару с кириллицей — оценка, перепроверить по файлам в VIS-02»; внешней ссылки нет.

### 2.1 Зонд — woff2-сабсеты Google Fonts (`fonts_woff2.ps1`)

`web_fetch` отдаёт CSS для старого UA (TTF без сабсетов: Inter v21 — 3 файла, JetBrains Mono v24 — 2 файла), поэтому CSS запрашивался современным UA через PowerShell.

```powershell
# fonts_woff2.ps1 - woff2 subset weights from Google Fonts (variant A: Inter 400/500/600 + JetBrains Mono 400/700).
# CSS is requested with a modern UA (web_fetch UA yields TTF without subsets). Files go to a temp dir outside the repo.
$ErrorActionPreference = 'Stop'
$out = Join-Path $env:LOCALAPPDATA 'Temp\vis-facts\fonts'
New-Item -ItemType Directory -Force -Path $out | Out-Null
$ua = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36'
$urls = [ordered]@{
  'Inter'          = 'https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap'
  'JetBrains Mono' = 'https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;700&display=swap'
}
function Subset($ur) {
  if ($ur -match 'U\+0460') { 'cyrillic-ext' } elseif ($ur -match 'U\+0400') { 'cyrillic' }
  elseif ($ur -match 'U\+0370') { 'greek-ext' } elseif ($ur -match 'U\+1F00') { 'greek' }
  elseif ($ur -match 'U\+1E00-1E9F') { 'latin-ext' } elseif ($ur -match 'U\+0102') { 'vietnamese' }
  elseif ($ur -match '^U\+0000') { 'latin' } else { 'unknown' }
}
$rows = @()
foreach ($fam in $urls.Keys) {
  $css = (Invoke-WebRequest -Uri $urls[$fam] -UserAgent $ua -UseBasicParsing).Content
  [IO.File]::WriteAllText((Join-Path $out (($fam -replace ' ','_') + '.css')), $css)
  $blocks = [regex]::Matches($css, '@font-face\s*\{(.*?)\}', 'Singleline')
  foreach ($b in $blocks) {
    $t = $b.Groups[1].Value
    $w = [regex]::Match($t, 'font-weight:\s*(\d+)').Groups[1].Value
    $u = [regex]::Match($t, 'url\(([^)]+)\)').Groups[1].Value
    $ur = [regex]::Match($t, 'unicode-range:\s*([^;]+);').Groups[1].Value
    $fmt = [regex]::Match($t, "format\('([^']+)'\)").Groups[1].Value
    $sub = Subset $ur
    $name = "{0}-{1}-{2}.{3}" -f ($fam -replace ' ',''), $w, $sub, $fmt
    $p = Join-Path $out $name
    Invoke-WebRequest -Uri $u -UserAgent $ua -OutFile $p
    $rows += [pscustomobject]@{ family=$fam; weight=$w; subset=$sub; format=$fmt; bytes=(Get-Item $p).Length; url=$u; range=$ur.Trim() }
  }
}
$rows | Sort-Object family, weight, subset | Format-Table family, weight, subset, format, bytes -AutoSize | Out-String -Width 200
"--- by subset (sum over weights, bytes):"
$rows | Group-Object subset | Sort-Object Name | ForEach-Object { "{0,-14} {1,10}" -f $_.Name, ($_.Group | Measure-Object bytes -Sum).Sum }
"--- by family (bytes):"
$rows | Group-Object family | ForEach-Object { "{0,-15} {1,10}" -f $_.Name, ($_.Group | Measure-Object bytes -Sum).Sum }
$need = 'latin','latin-ext','cyrillic','cyrillic-ext'
$all = ($rows | Measure-Object bytes -Sum).Sum
$needSum = ($rows | Where-Object { $need -contains $_.subset } | Measure-Object bytes -Sum).Sum
$noExt = ($rows | Where-Object { 'latin','cyrillic' -contains $_.subset } | Measure-Object bytes -Sum).Sum
"TOTAL all CSS subsets: $all bytes ({0:N2} MB)" -f ($all/1MB)
"TOTAL latin+latin-ext+cyrillic+cyrillic-ext: $needSum bytes ({0:N2} MB)" -f ($needSum/1MB)
"TOTAL latin+cyrillic only: $noExt bytes ({0:N2} MB)" -f ($noExt/1MB)
"formats: " + (($rows | Select-Object -ExpandProperty format -Unique) -join ',')
"files: $($rows.Count)"
$rows | Export-Csv -NoTypeInformation -Encoding UTF8 (Join-Path $out 'sizes.csv')
```

Вывод (дословно):

```
family         weight subset       format bytes
------         ------ ------ ------ ----- -----
Inter          400    cyrillic     woff2  18780
Inter          400    cyrillic-ext woff2  25988
Inter          400    greek        woff2  11332
Inter          400    greek-ext    woff2  18908
Inter          400    latin        woff2  48368
Inter          400    latin-ext    woff2  85164
Inter          400    vietnamese   woff2  10300
Inter          500    cyrillic     woff2  18780
Inter          500    cyrillic-ext woff2  25988
Inter          500    greek        woff2  11332
Inter          500    greek-ext    woff2  18908
Inter          500    latin        woff2  48368
Inter          500    latin-ext    woff2  85164
Inter          500    vietnamese   woff2  10300
Inter          600    cyrillic     woff2  18780
Inter          600    cyrillic-ext woff2  25988
Inter          600    greek        woff2  11332
Inter          600    greek-ext    woff2  18908
Inter          600    latin        woff2  48368
Inter          600    latin-ext    woff2  85164
Inter          600    vietnamese   woff2  10300
JetBrains Mono 400    cyrillic     woff2   8872
JetBrains Mono 400    cyrillic-ext woff2   1640
JetBrains Mono 400    greek-ext    woff2   6836
JetBrains Mono 400    latin        woff2  31432
JetBrains Mono 400    latin-ext    woff2  11624
JetBrains Mono 400    vietnamese   woff2   5888
JetBrains Mono 700    cyrillic     woff2   8872
JetBrains Mono 700    cyrillic-ext woff2   1640
JetBrains Mono 700    greek-ext    woff2   6836
JetBrains Mono 700    latin        woff2  31432
JetBrains Mono 700    latin-ext    woff2  11624
JetBrains Mono 700    vietnamese   woff2   5888

--- by subset (sum over weights, bytes):
cyrillic            74084
cyrillic-ext        81244
greek               33996
greek-ext           70396
latin              207968
latin-ext          278740
vietnamese          42676
--- by family (bytes):
Inter               656520
JetBrains Mono      132584
TOTAL all CSS subsets: 789104 bytes (0,75 MB)
TOTAL latin+latin-ext+cyrillic+cyrillic-ext: 642036 bytes (0,61 MB)
TOTAL latin+cyrillic only: 282052 bytes (0,27 MB)
formats: woff2
files: 33
```

### 2.2 Дедупликация: один и тот же файл на все веса

```powershell
$r = Import-Csv "$env:LOCALAPPDATA\Temp\vis-facts\fonts\sizes.csv"; $r | Group-Object subset | ForEach-Object { "{0,-14} urls={1} weights={2} bytes={3}" -f $_.Name, ($_.Group.url | Select-Object -Unique).Count, (($_.Group.weight | Sort-Object -Unique) -join '/'), (($_.Group.bytes | Select-Object -Unique) -join '/') }
(Get-FileHash ...\Inter-400-latin.woff2).Hash; (Get-FileHash ...\Inter-600-latin.woff2).Hash
# и сравнение URL для полного диапазона весов против дискретных:
foreach ($q in 'Inter:wght@100..900', 'Inter:wght@700', 'JetBrains+Mono:wght@100..800', 'JetBrains+Mono:wght@500') { Invoke-WebRequest "https://fonts.googleapis.com/css2?family=$q&display=swap" -UserAgent $ua … → font-weight, url блока latin }
```

Вывод (дословно, строки sha256 сокращены до префиксов `…` только здесь):

```
--- unique URLs per family/subset (Inter):
cyrillic-ext   urls=1 weights=400/500/600 bytes=25988
cyrillic       urls=1 weights=400/500/600 bytes=18780
greek          urls=1 weights=400/500/600 bytes=11332
greek-ext      urls=1 weights=400/500/600 bytes=18908
vietnamese     urls=1 weights=400/500/600 bytes=10300
latin-ext      urls=1 weights=400/500/600 bytes=85164
latin          urls=1 weights=400/500/600 bytes=48368
--- JetBrains Mono:
cyrillic-ext   urls=1 weights=400/700 bytes=1640
cyrillic       urls=1 weights=400/700 bytes=8872
greek-ext      urls=1 weights=400/700 bytes=6836
vietnamese     urls=1 weights=400/700 bytes=5888
latin-ext      urls=1 weights=400/700 bytes=11624
latin          urls=1 weights=400/700 bytes=31432
--- sample URLs:
https://fonts.gstatic.com/s/inter/v21/UcC73FwrK3iLTeHuS_nVMrMxCp50SjIa1ZL7.woff2
https://fonts.gstatic.com/s/jetbrainsmono/v24/tDbv2o-flEEny0FZhsfKu5WU4zr3E_BX0PnT8RD8yKwBNntkaToggR7BYRbKPxDcwg.woff2
--- dedup totals:
unique files: 13
Inter unique: 218840
JBM unique: 66292
needed 4 subsets unique: 231868
latin+cyrillic unique: 107452
sha256 of Inter latin:
7607354F1C7C3AFFAA83D5EFBC70B35528D5F4A9D2976F5537C21A5FFC9CAA90
7607354F1C7C3AFFAA83D5EFBC70B35528D5F4A9D2976F5537C21A5FFC9CAA90

Inter:wght@100..900 → latin blocks: 1; font-weight: 100 900; url: https://fonts.gstatic.com/s/inter/v21/UcC73FwrK3iLTeHuS_nVMrMxCp50SjIa1ZL7.woff2
Inter:wght@700 → latin blocks: 1; font-weight: 700; url: https://fonts.gstatic.com/s/inter/v21/UcCO3FwrK3iLTeHuS_nVMrMxCp50SjIw2boKoduKmMEVuFuYAZ9hiA.woff2
JetBrains+Mono:wght@100..800 → latin blocks: 1; font-weight: 100 800; url: https://fonts.gstatic.com/s/jetbrainsmono/v24/tDbV2o-flEEny0FZhsfKu5WU4xD7OwE.woff2
JetBrains+Mono:wght@500 → latin blocks: 1; font-weight: 500; url: https://fonts.gstatic.com/s/jetbrainsmono/v24/tDbY2o-flEEny0FZhsfKu5WU4zr3E_BX0PnT8RD8-qxTOlOV.woff2
```

То есть Google для Inter отдаёт **один вариативный файл на сабсет** (URL и sha256 совпадают для 400/500/600 и для диапазона 100–900); для JetBrains Mono файл тоже общий на 400 и 700, но «обрезанный» под запрошенный диапазон (для 100–800 файл другой и крупнее).

### 2.3 Полный диапазон весов (`fonts_var.ps1`)

Тот же скрипт с URL `Inter:wght@100..900` и `JetBrains+Mono:wght@100..800` (файлы — в `Temp\vis-facts\fonts-var\`). Вывод (дословно):

```
family         weight  subset       bytes
------         ------  ------       -----
Inter          100 900 cyrillic     18780
Inter          100 900 cyrillic-ext 25988
Inter          100 900 greek        11332
Inter          100 900 greek-ext    18908
Inter          100 900 latin        48368
Inter          100 900 latin-ext    85164
Inter          100 900 vietnamese   10300
JetBrains Mono 100 800 cyrillic     12108
JetBrains Mono 100 800 cyrillic-ext 2028
JetBrains Mono 100 800 greek-ext     9004
JetBrains Mono 100 800 latin        40404
JetBrains Mono 100 800 latin-ext    15196
JetBrains Mono 100 800 vietnamese   7504

TOTAL all subsets (variable, full range): 305084 bytes (0,29 MB)
TOTAL latin+latin-ext+cyrillic+cyrillic-ext: 248036 bytes (0,24 MB)
TOTAL latin+cyrillic: 119660 bytes (0,11 MB)
files: 13; by family: Inter=218840; JetBrains Mono=86244
```

### 2.4 Заключение

Вариант A по фактическим файлам Google Fonts (Inter v21, JetBrains Mono v24, woff2, 18.12.2026): **0,24 МБ (248 036 Б) за четыре сабсета latin + latin-ext + cyrillic + cyrillic-ext**, один вариативный файл на сабсет с полным диапазоном весов (у ADR «≈0,5 МБ» — завышение примерно в 2 раза); без latin-ext/cyrillic-ext — **0,11 МБ** (119 660 Б); все сабсеты CSS (включая греческий и вьетнамский, которые курсу не нужны) — 0,29 МБ. Число ≈0,5 МБ получается только если считать по файлу на каждый вес (0,61 МБ за четыре сабсета — строка «TOTAL latin+latin-ext+cyrillic+cyrillic-ext: 642036» выше), чего при вариативных файлах делать не нужно.

### 2.5 Расхождения с разведкой

| Где | Что написано | Что показывает замер |
|---|---|---|
| ADR 0047, D2, стр. 78 | «≈0,5 МБ на пару с кириллицей — оценка» | 0,24 МБ (полный диапазон весов, 4 сабсета) / 0,11 МБ (только latin + cyrillic). Оценка завышена ≈ в 2 раза; происхождение — скорее всего сумма статических файлов по весам (0,61 МБ), оценка. |
| ADR 0047, D2, стр. 79 | «вендоринг … `@font-face` в `app.css`» | Для VIS-02: `@font-face` должны объявлять диапазон (`font-weight: 100 900` для Inter, `100 800` для JetBrains Mono), иначе вес 700 (заголовки, `app.css` стр. 147, 369) и 650/600 потребуют отдельных файлов. |

---

## 3. Вопрос 6 — ENV-63b/V8: какой шрифт реально рисует SVG и что значит «добавить Liberation Sans в образ»

Вопрос ADR (стр. 252–253): «если заказчик выберет B — добавить Liberation Sans в образ `course-tests` или согласиться на расхождение метрик?». Утверждение ADR (стр. 82): «в образе нет Liberation Sans (ENV-63b/V8), поэтому раскладка подписей SVG и страницы расходится»; стр. 26–27: «метрики для раскладки считал образ course-tests, где Liberation Sans отсутствует».

### 3.1 Зонд — шрифты в образе `course-tests:latest`

```
docker run --rm course-tests:latest python -c "<код ниже>"
```

```python
import matplotlib, sys, os
from matplotlib import font_manager as fm, rcParams
print('python', sys.version.split()[0], '| matplotlib', matplotlib.__version__, '| MPLCONFIGDIR=', os.environ.get('MPLCONFIGDIR'))
fams = sorted({f.name for f in fm.fontManager.ttflist})
print('families (%d):' % len(fams), fams)
have = {f.name for f in fm.fontManager.ttflist}
for q in ['Arial', 'Liberation Sans', 'DejaVu Sans', 'Helvetica', 'Nimbus Sans', 'Inter', 'JetBrains Mono', 'Open Sans']:
    print('  findfont %-15s ->' % q, fm.findfont(q, fallback_to_default=False) if q in have else 'NOT FOUND')
stack = ['Arial', 'DejaVu Sans', 'Liberation Sans', 'Bitstream Vera Sans', 'sans-serif']
print('seaborn stack', stack, '->', fm.findfont(fm.FontProperties(family=stack)))
print('rcParams font.family =', rcParams['font.family'], '| font.sans-serif =', rcParams['font.sans-serif'][:4], '...')
print('rcParams svg.fonttype =', rcParams['svg.fonttype'], '| font.size =', rcParams['font.size'])
try:
    import seaborn as sns; print('seaborn', sns.__version__, '| axes_style whitegrid font:', sns.axes_style('whitegrid').get('font.family'))
except Exception as e: print('seaborn: ', e)
print('font files:', sorted({f.fname for f in fm.fontManager.ttflist if f.name in ('DejaVu Sans','Liberation Sans','Arial')})[:8])
print('ttflist entries:', len(fm.fontManager.ttflist), '| DejaVu Sans:', sum(f.name=='DejaVu Sans' for f in fm.fontManager.ttflist), '| Liberation Sans:', sum(f.name=='Liberation Sans' for f in fm.fontManager.ttflist), '| Arial:', sum(f.name=='Arial' for f in fm.fontManager.ttflist))
```

Вывод (дословно):

```
python 3.12.16 | matplotlib 3.10.9 | MPLCONFIGDIR= None
families (19): ['DejaVu Sans', 'DejaVu Sans Display', 'DejaVu Sans Mono', 'DejaVu Serif', 'DejaVu Serif Display', 'STIXGeneral', 'STIXNonUnicode', 'STIXSizeFiveSym', 'STIXSizeFourSym', 'STIXSizeOneSym', 'STIXSizeThreeSym', 'STIXSizeTwoSym', 'cmb10', 'cmex10', 'cmmi10', 'cmr10', 'cmss10', 'cmsy10', 'cmtt10']
  findfont Arial           -> NOT FOUND
  findfont Liberation Sans -> NOT FOUND
  findfont DejaVu Sans     -> /usr/local/lib/python3.12/site-packages/matplotlib/mpl-data/fonts/ttf/DejaVuSans.ttf
  findfont Helvetica       -> NOT FOUND
  findfont Nimbus Sans     -> NOT FOUND
  findfont Inter           -> NOT FOUND
  findfont JetBrains Mono  -> NOT FOUND
  findfont Open Sans       -> NOT FOUND
seaborn stack ['Arial', 'DejaVu Sans', 'Liberation Sans', 'Bitstream Vera Sans', 'sans-serif'] -> /usr/local/lib/python3.12/site-packages/matplotlib/mpl-data/fonts/ttf/DejaVuSans.ttf
rcParams font.family = ['sans-serif'] | font.sans-serif = ['DejaVu Sans', 'Bitstream Vera Sans', 'Computer Modern Sans Serif', 'Lucida Grande'] ...
rcParams svg.fonttype = path | font.size = 10.0
seaborn 0.13.2 | axes_style whitegrid font: ['sans-serif']
font files: ['/usr/local/lib/python3.12/site-packages/matplotlib/mpl-data/fonts/ttf/DejaVuSans-Bold.ttf', '/usr/local/lib/python3.12/site-packages/matplotlib/mpl-data/fonts/ttf/DejaVuSans-BoldOblique.ttf', '/usr/local/lib/python3.12/site-packages/matplotlib/mpl-data/fonts/ttf/DejaVuSans-Oblique.ttf', '/usr/local/lib/python3.12/site-packages/matplotlib/mpl-data/fonts/ttf/DejaVuSans.ttf']
ttflist entries: 38 | DejaVu Sans: 4 | Liberation Sans: 0 | Arial: 0
```

В образе — только шрифты из комплекта matplotlib (DejaVu, STIX, Computer Modern); системных нет. `MPLCONFIGDIR` в этом прогоне не задан (в реальных прогонах `runner.py` ставит `figures/rc`, стр. 1308), поэтому `svg.fonttype = path` — артефакт моего запуска, к шрифтам отношения не имеет.

### 3.2 Конфигурация: кто выбирает шрифт

`figures/rc/matplotlibrc` (весь файл, кроме комментариев) и `figures/runner.py`:

```
figures/rc/matplotlibrc
Line 8: svg.hashsalt: env09-pilot
Line 9: svg.fonttype: none

figures/runner.py
Line 102: matplotlib.rcParams['svg.hashsalt'] = 'env09-pilot'
Line 1308:                  'MPLCONFIGDIR': str(Path(__file__).resolve().parent / 'rc')}
```

Ни в `matplotlibrc`, ни в `SETUP_TEMPLATE` нет `font.family` → действует seaborn-стек `['Arial', 'DejaVu Sans', 'Liberation Sans', 'Bitstream Vera Sans', 'sans-serif']`, и в образе он разрешается в **DejaVu Sans** (вывод §3.1), потому что DejaVu стоит в стеке раньше Liberation. Что записано в SVG (`probe_svg_fonts.py`):

```
статичных light-SVG: 200; кадров interact light-SVG: 399
статичные: с seaborn-стеком 'Arial', 'DejaVu Sans', 'Liberation Sans', 'Bitstream Vera Sans', sans-serif: 196; только DejaVu Sans (mathtext): 3; без объявления шрифта: 0; другое: {"'DejaVu Sans', 'Bitstream Vera Sans', 'Computer Modern Sans Serif', 'Lucida Grande', 'Verdana', 'Geneva', 'Lucid', 'Aria": 1}
кадры: с seaborn-стеком 'Arial', 'DejaVu Sans', 'Liberation Sans', 'Bitstream Vera Sans', sans-serif: 399; только DejaVu Sans (mathtext): 0; без объявления шрифта: 0; другое: {}
пример (первый <text> из l01/-9v9yTeR8pvy-1-light.svg):
  <text style="font-size: 12.1px; font-family: 'Arial', 'DejaVu Sans', 'Liberation Sans', 'Bitstream Vera Sans', sans-serif; text-anchor: middle; fill: #262626" x="103.813325" y="319.124047" transform="rotate(-0 103.813325 319.124047)">
```

Страница (вариант B) — `env/css/app.css`:

```
Line 24:   --font: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
Line 25:   --mono: ui-monospace, SFMono-Regular, "Cascadia Mono", "Segoe UI Mono", Consolas, monospace;
Line 132:   font-family: var(--font);
Line 147:   font-weight: 700;
Line 153: code, pre, kbd { font-family: var(--mono); }
Line 558: .read .markdown p.subhead { margin: 1.2em 0 0.3em; font-weight: 650; }
```

Plotly (3 interact-набора l10): `env/js/plotly-theme.js` задаёт только `color` в `font: {}` (стр. 9, 33), семейство — встроенное в plotly.js: `env/vendor/plotly/plotly.min.js`, стр. 8: `font-family:"Open Sans",verdana,arial,sans-serif`.

### 3.3 Насколько расходятся метрики (`font_metrics.py`)

```python
# font_metrics.py — ширина строк (advance width) в DejaVu Sans (шрифт раскладки SVG в образе course-tests) против
# Arial / Segoe UI (что реально рисует браузер читателя для SVG и страницы при варианте B). Только stdlib + Pillow.
# Замер локальный: DejaVu Sans берётся из пакета matplotlib окружения .venv-tests (тот же файл, что в образе).
import os
import sys
from PIL import ImageFont

mpl_ttf = None
try:
    import matplotlib
    mpl_ttf = os.path.join(os.path.dirname(matplotlib.__file__), 'mpl-data', 'fonts', 'ttf', 'DejaVuSans.ttf')
    print('matplotlib', matplotlib.__version__, '| DejaVu:', mpl_ttf)
except Exception as e:  # pragma: no cover
    print('matplotlib недоступен:', e)

fonts = {}
if mpl_ttf and os.path.isfile(mpl_ttf):
    fonts['DejaVu Sans (раскладка в образе)'] = mpl_ttf
fonts['Arial (SVG в браузере Windows)'] = r'C:\Windows\Fonts\arial.ttf'
fonts['Segoe UI (--font, Windows)'] = r'C:\Windows\Fonts\segoeui.ttf'
SIZE = 100
loaded = {k: ImageFont.truetype(v, SIZE) for k, v in fonts.items() if os.path.isfile(v)}
strings = ['Мощность', 'Относительный MDE, %', 'Доля ложных срабатываний', 'Размер выборки', 'Наблюдений в группе',
           'P(B > A)', 'Общий размер выборки', '0123456789', 'Эффект treatment − control, п.п.', 'Пользователей в кластере']
print('ширина advance (px при кегле %d):' % SIZE)
print('%-36s' % 'строка' + ''.join('%28s' % k for k in loaded))
ratios = []
for s in strings:
    w = {k: f.getlength(s) for k, f in loaded.items()}
    print('%-36s' % s + ''.join('%28.1f' % w[k] for k in loaded))
    if 'Arial (SVG в браузере Windows)' in w and 'DejaVu Sans (раскладка в образе)' in w:
        ratios.append(w['DejaVu Sans (раскладка в образе)'] / w['Arial (SVG в браузере Windows)'])
if ratios:
    print('отношение ширины DejaVu Sans / Arial: min %.3f, max %.3f, среднее %.3f (по %d строкам)'
          % (min(ratios), max(ratios), sum(ratios) / len(ratios), len(ratios)))
```

Вывод (дословно):

```
matplotlib 3.10.9 | DejaVu: C:\Users\Ivano\Desktop\Hypothesis-Testing-Course\.venv-tests\Lib\site-packages\matplotlib\mpl-data\fonts\ttf\DejaVuSans.ttf
ширина advance (px при кегле 100):
строка                              DejaVu Sans (раскладка в образе)Arial (SVG в браузере Windows)  Segoe UI (--font, Windows)
Мощность                                                   539.0                       480.0                       485.0
Относительный MDE, %                                      1252.0                      1130.9                      1089.0
Доля ложных срабатываний                                  1499.0                      1318.9                      1302.0
Размер выборки                                             855.0                       771.9                       768.0
Наблюдений в группе                                       1162.0                      1013.9                      1015.0
P(B > A)                                                   423.0                       380.9                       360.0
Общий размер выборки                                      1255.0                      1118.0                      1129.0
0123456789                                                 640.0                       560.0                       540.0
Эффект treatment − control, п.п.                          1710.9                      1469.0                      1450.0
Пользователей в кластере                                  1412.0                      1251.8                      1208.0
отношение ширины DejaVu Sans / Arial: min 1.107, max 1.165, среднее 1.129 (по 10 строкам)
```

### 3.4 Что значит «добавить Liberation Sans в образ» — по коду

- Образ собирается локальным `reports-local/Dockerfile.tests` (в `.gitignore`, стр. 46): `FROM ai-track-runner:latest` + `pip install -r tests/requirements-tests.txt`; системные пакеты шрифтов не ставятся — поэтому в образе только шрифты matplotlib.
- Тест V8 (`tests/test_V8.py`, стр. 167–199) пропускает INV-1, пока в списке шрифтов matplotlib нет «Liberation Sans»; сам тест использует «протокол V7» — алиас Arial → Liberation Sans (метрически совместим с Arial), чтобы проверять зазоры легенды в метриках читателя с Arial.
- Ключ кэша манифеста включает id образа: `figures/build.py`, стр. 131–132 `_cache_key(nb_sha, req_sha, tool_sha, docker_id)` и стр. 142 `if m.get('cache_key') != key: return False` → после пересборки образа все манифесты станут `STALE` (стр. 499), т.е. потребуют перевыполнения всех фигур курса (или отдельной «переклейки» ключей, как делал `figures/fix_dark_svg.py`).

### 3.5 Заключение

- Раскладку всех SVG курса (196 статичных + 399 кадров) в образе считал **DejaVu Sans**, а не «Arial без Liberation»: DejaVu стоит в seaborn-стеке раньше Liberation, поэтому **добавление Liberation Sans в образ само по себе ничего не изменит** — `findfont` по-прежнему вернёт DejaVu. Причина расхождения не в отсутствии Liberation, а в порядке стека.
- При варианте B страница и фигуры не совпадают ни на одной ОС: страница — Segoe UI (Windows) / SF Pro (macOS) / Roboto или системный sans-serif (Linux) по `--font`; SVG-подписи — Arial (Windows/macOS), Liberation Sans или DejaVu (Linux) по стеку в файле; plotly — Verdana/Arial (Windows) по встроенному стеку plotly.js. Расхождение метрик измеримо: DejaVu шире Arial на 11–17 % (в среднем 12,9 % по 10 строкам), Segoe UI по ширине ближе к Arial (−6…+1 %, оценка по таблице §3.3). Подписи, уложенные в DejaVu, в Arial/Segoe UI будут короче — обрезки не будет, но позиции центрированных и правых подписей сдвинутся (оценка по ширинам, не по рендеру).
- Чтобы B был «выровнен по метрикам», нужны **два** действия вместе: (1) `fonts-liberation` в образ (`apt-get install fonts-liberation` в `reports-local/Dockerfile.tests` и/или `ai-track/testbench/Dockerfile`) — откроет V8 INV-1; (2) явный `font.family: Arial, Liberation Sans, DejaVu Sans, sans-serif` в `figures/rc/matplotlibrc` и `SETUP_TEMPLATE` (и `layout.font.family` из токенов в plotly-теме) — тогда раскладка пойдёт в Arial-метриках, как у читателя в Windows. Оба действия меняют байты SVG и id образа → перевыполнение всех фигур. Идентичности «страница ↔ SVG» B не даёт в любом случае (Segoe UI ≠ Arial) — только сближение метрик.

### 3.6 Расхождения с разведкой

| Где | Что написано | Что показывает код |
|---|---|---|
| ADR 0047, стр. 82 и 26–27 | «в образе нет Liberation Sans, поэтому раскладка SVG и страницы расходится» | Раскладка в DejaVu Sans из-за порядка стека; отсутствие Liberation — не причина, а только причина skip V8 INV-1. Добавление шрифта в образ без правки `font.family` раскладку не меняет (§3.1: стек → DejaVu). |
| `infra-audit.md` §7 п. 4 | в образе нет Liberation Sans | Подтверждено: 0 записей Liberation Sans, 0 Arial в `ttflist`. |
| `infra-audit.md` §1 | `MPLCONFIGDIR=figures/rc` при прогонах | Подтверждено по `runner.py` стр. 1308; в моём docker-прогоне переменная не задавалась (см. примечание §3.1). |
| ADR 0047, D2, стр. 82 (вариант B) | «Matplotlib/plotly выравниваются по метрикам системы» | В образе нет системных шрифтов → выравнивание по системе происходит только у читателя (рендер SVG), а раскладка — по DejaVu; plotly-тема не задаёт семейство (только цвет). |

---

## Рекомендации по вопросам 4–6

- **4 (D5):** закрыть — JS-рендер из данных не нужен: 0 наборов ≥ 80 % бюджета вызова (макс 43,6 %), 0 static, свободной навигации нигде нет; отчёт ENV-178 может зафиксировать состав 23 SVG / 7 PNG / 3 plotly и запас курса 37,49 из 60 МиБ, а «дубли» считать по содержимому: 13 подтверждённых содержимым + 4–6 вероятных по исходнику из 33 (17–19; не 15 и не 18 в том составе, как в инвентаре).
- **5 (вес шрифтов):** в ADR заменить «≈0,5 МБ» на «0,24 МБ (4 сабсета, вариативные woff2) / 0,11 МБ (latin + cyrillic)»; для VIS-02 — объявлять `@font-face` с диапазоном весов (`100 900` / `100 800`), один файл на сабсет, версия Inter v21 / JetBrains Mono v24 с sha256 в `vendor.json`.
- **6 (ENV-63b/V8):** при выборе B — либо принять расхождение (DejaVu-раскладка против Arial/Segoe UI у читателя, 11–17 % по ширине) и оставить skip V8 INV-1, либо делать оба действия сразу: `fonts-liberation` в образ **и** явный `font.family: Arial, Liberation Sans, …` в `matplotlibrc`/`SETUP_TEMPLATE` (+ семейство в plotly-теме), с учётом перевыполнения всех фигур из-за смены id образа и байтов SVG.

## Что не проверено

- Фигуры не перевыполнялись (`figures/build.py` не запускался, ноутбуки в Docker не исполнялись): все числа по кадрам — из манифестов (`bytes`, `t_frames`) и размеров файлов на диске; сверки «манифест ↔ диск» — только по сумме размеров (расхождений 0). Причина PNG-формата 7 наборов в манифесте не записана (`reason: None`) — «превысили SVG-порог» следует из логики `runner.py`, а не из данных.
- Дубли «статика + interact»: порог Жаккарда 0,50 для SVG и 0,47–0,72 для исходника — мои; для PNG/plotly содержание проверить нечем (нет текстового слоя) — это эвристика по литералам исходника. Для 10 SVG-наборов без попадания по методу A дубль «не найден», а не «доказанно отсутствует» (из них l14 `gen031` — пограничные 0,45).
- Замер ширины строк (§3.3) — через Pillow на хосте (Arial, Segoe UI из `C:\Windows\Fonts`, DejaVu из matplotlib `.venv-tests`); Liberation Sans на хосте нет — его совместимость с Arial принята по определению, не измерена. Рендер в браузере не выполнялся; выбор шрифта по `--font` на каждой ОС — по правилам CSS (Segoe UI — Windows, -apple-system/BlinkMacSystemFont — macOS, Roboto — Android/Chrome OS, прочие Linux — системный sans-serif), не замерен.
- Вес шрифтов — сабсеты Google Fonts на 18.12.2026 (Inter v21, JetBrains Mono v24); при обновлении на стороне Google размеры и sha256 изменятся; sha256 посчитан только для Inter latin (`7607354F…`, совпал для 400 и 600). Лицензии (SIL OFL 1.1) по файлам не сверялись.
- Число «13 plotly-ячеек» инвентаря не воспроизведено в точности (5 ячеек с импортом plotly, 12 с `go.Figure`, 3 `FigureWidget` — все в l10).
- Dockerfile образа — локальный файл `reports-local/Dockerfile.tests` (вне репозитория); базовый `ai-track-runner:latest` не инспектировался, наличие в нём системных шрифтов проверено только косвенно (по `ttflist` образа `course-tests`).
