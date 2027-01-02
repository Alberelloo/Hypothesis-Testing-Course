# -*- coding: utf-8 -*-
"""L02-02d — TOC-флаги 9 ячеек, [32] без «Где ошибаются» (specs/L02-02d.md v1.2)."""
from __future__ import annotations
import hashlib, json, re, subprocess, sys, tomllib
from pathlib import Path
from exec_helpers import ROOT
TESTS=Path(__file__).resolve().parent
REL='1. Дизайн и анализ экспериментов/02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb'
NB=ROOT/REL; BASE_D='a2a05c66'
IDS=['l02-delta-method','pfZpt4kjjeJj','rfatG62ejbxw','OzbHpIzQUOvs','A-r6XjYfUTiB','JzbqcXGjUnYb','ctYfLI8rUO9H','qyv9t7hDUztC','b14-func-md']
TARGET32='ea2d66d39af9bd3e2c1189b9459975ed4cdc973e33f7c27955b3ca960c9fbdf7'
TOC25=['02. Введение в тестирование гипотез и дизайн A/B','Идеальное тестирование','Ключевая идея РКИ','Почему РКИ — золотой стандарт','Пайплайн тестирования гипотез','Виды тестов','Цель тестирования','Superiority Tests (тест на превосходство)','Направленность альтернативной гипотезы','Стратегия проведения','Формализация A/B тестирования','Типы метрик','Матрица ошибок (Confusion matrix), ошибки 1 и 2 рода','MDE & sample size calculation','Статистические критерии','Параметрические тесты','Непараметрические тесты','Проверка корректности критерия','Основные проблемы тестов','Проблема подглядывания (peeking problem)','Несоблюдение требований RCT','Итоги','Проверьте себя','Задание','Источники']
def _nb(): return json.loads(NB.read_text(encoding='utf-8'))
def _git_nb(rev): return json.loads(subprocess.check_output(['git','show',f'{rev}:{REL}'],cwd=ROOT).decode('utf-8'))
def _src(c):
 s=c.get('source',''); return ''.join(s) if isinstance(s,list) else s
def _cid(c): return c.get('id') or (c.get('metadata') or {}).get('id')
def _sha(t): return hashlib.sha256(t.encode('utf-8')).hexdigest()
def _canon(o): return json.dumps(o,sort_keys=True,ensure_ascii=False,separators=(',',':'))
def _atx(t): return [m.group(1) for m in re.finditer(r'^#{1,6} (.+?)\s*$',t,re.M)]

def test_l02_02d_01_toc_flags_9():
 nb=_nb(); base=_git_nb(BASE_D)
 assert len(nb['cells'])==127
 flagged=[c for c in nb['cells'] if (c.get('metadata') or {}).get('toc') is False]
 assert [_cid(c) for c in flagged]==IDS and len(flagged)==9
 for c in flagged:
  md=dict(c.get('metadata') or {}); assert md=={'id':_cid(c),'toc':False}, md
 for c,b in zip(nb['cells'],base['cells']):
  ident=_cid(c)
  if ident not in IDS:
   assert 'toc' not in (c.get('metadata') or {}) and (c.get('metadata') or {})==(b.get('metadata') or {}),ident
  assert c['cell_type']==b['cell_type'] and c.get('outputs')==b.get('outputs') and c.get('execution_count')==b.get('execution_count'),ident

def test_l02_02d_02_cell32_target():
 nb=_nb(); base=_git_nb(BASE_D); cur={_cid(c):c for c in nb['cells']}; old={_cid(c):c for c in base['cells']}
 s=_src(cur['l02-delta-method']); was=_src(old['l02-delta-method'])
 a=was.index('#### Где ошибаются'); b=was.index('**Когда дельта-метод работает плохо:**',a)
 assert s==was[:a]+was[b:]
 assert len(s)==9757 and _sha(s)==TARGET32
 assert 'Где ошибаются' not in s and 'Считать события (сессии, заказы, показы)' not in s
 for good in ('Когда дельта-метод работает плохо:','#### Условия применимости и проверка','**Рецепт.**','**Главные выводы**'): assert good in s,good
 assert _atx(s)[:4]==['Сквозной пример: отношение двух средних — шаги 1–4','Эффект между группами','Таблица «Когда какой метод»','Условия применимости и проверка']
 assert len([m for m in re.findall(r'^#### ',s,re.M)])==4 and len(re.findall(r'\$\$',s))//2==8
 assert s.startswith('<details open><summary>') and s.rstrip().endswith('</details>') and s.count('<details open>')==1 and s.count('<details>')==1
 changed=[i for i,(c,b) in enumerate(zip(nb['cells'],base['cells'])) if _src(c)!=_src(b)]
 assert changed==[32]
 refs=tomllib.loads((ROOT/'practice-kit/kit/refs.toml').read_text(encoding='utf-8'))['refs']
 for r in refs.values():
  if r['lecture']=='02': assert sum(1 for c in nb['cells'] for ln in _atx(_src(c)) if ln==r['heading'])==1,r['heading']

def test_l02_02d_03_build_and_read_js():
 src=(ROOT/'env/build.py').read_text(encoding='utf-8'); js=(ROOT/'env/js/read.js').read_text(encoding='utf-8')
 assert "if (cell.toc === false) continue;" in js and "if (cell.toc === false) continue;" in js[js.index('function buildToc'):js.index('function buildToc')+2500]
 assert "d['toc'] = False" in src and "get('toc', True)" in src
 d=json.loads((ROOT/'site_build/env/data/l02.json').read_text(encoding='utf-8'))
 assert len(d['cells'])==127 and len(d['slides'])==29
 flagged=[c['id'] for c in d['cells'] if 'toc' in c]
 assert flagged==IDS and all(c['toc'] is False for c in d['cells'] if 'toc' in c)
 assert sum(1 for c in d['cells'] if c.get('toc') is False)==9

def test_l02_02d_04_registries():
 nb=_nb(); old_reg=json.loads(subprocess.check_output(['git','show',f'{BASE_D}:tests/l0201_registry.json'],cwd=ROOT).decode('utf-8'))
 reg=json.loads((TESTS/'l0201_registry.json').read_text(encoding='utf-8'))
 assert len(reg['cells'])==127 and reg['notebook_meta_sha256']==old_reg['notebook_meta_sha256']
 ch_s=[b['id'] for a,b in zip(old_reg['cells'],reg['cells']) if a['source_sha256']!=b['source_sha256']]
 ch_m=[i for i,(a,b) in enumerate(zip(old_reg['cells'],reg['cells'])) if a['metadata_sha256']!=b['metadata_sha256']]
 assert ch_s==['l02-delta-method'] and len(ch_m)==9
 for i,(c,rec) in enumerate(zip(nb['cells'],reg['cells'])):
  assert rec['id']==_cid(c) and rec['source_sha256']==_sha(_src(c)) and rec['metadata_sha256']==_sha(_canon(c.get('metadata') or {})),i
 sys.path.insert(0,str(TESTS)); import test_AI_core_untouched as ai, numcheck, copy
 assert ai.l0201_problems(nb)==[] and ai.P107_CELLS[('02','l02-delta-method')]==TARGET32
 for idx in (32,17,31):
  mut=copy.deepcopy(nb); c=mut['cells'][idx]; c['source']=_src(c)+('x' if c['cell_type']=='markdown' else '\n# x\n'); assert ai.l0201_problems(mut),idx
 pr=json.loads((TESTS/'p106_registry.json').read_text(encoding='utf-8')); old_pr=json.loads(subprocess.check_output(['git','show',f'{BASE_D}:tests/p106_registry.json'],cwd=ROOT).decode('utf-8'))
 l02=pr['lectures']['02']; assert l02['changed']==old_pr['lectures']['02']['changed'] and len(l02['changed'])==54
 assert l02['cells'][32]['sha256']==TARGET32 and l02['after_cells']==127 and l02['only_removed']==46 and l02['before_cells']==173
 assert pr['reading']['total_visible']==1752 and pr['reading']['total_slides']==502 and pr['reading']['lectures']['l02']['visible']==127 and pr['reading']['lectures']['l02']['slides']==29
 d=json.loads((ROOT/'site_build/env/data/l02.json').read_text(encoding='utf-8')); h=hashlib.sha256()
 for c in d['cells']: h.update(c['source'].encode()+b'\x00')
 assert pr['reading']['lectures']['l02']['visible_sha256']==h.hexdigest() and pr['reading']['lectures']['l02']['slides_sha256']==_sha(_canon(d['slides']))
 code=[c for c in nb['cells'] if c['cell_type']=='code']; actual={}
 for c in nb['cells']:
  if c['cell_type']!='markdown': continue
  toks=[m.group(0) for m in numcheck.NUM_RE.finditer(_src(c))]; u=numcheck.unconfirmed(toks,code,('id','pct'))
  if u: actual[_cid(c) or '#']=sorted(set(u))
 assert len(actual)==13 and actual==pr['numcheck_before']['02']==old_pr['numcheck_before']['02'] and 'PsZii5EdGQID' not in actual

def test_l02_02d_05_headless_toc_and_boundaries(built_site):
 assert built_site.proc.returncode==0 and 'slides 502' in built_site.proc.stdout
 d=json.loads((built_site.out/'env/data/l02.json').read_text(encoding='utf-8'))
 import importlib.util
 spec=importlib.util.spec_from_file_location('t_env40',TESTS/'test_ENV40.py'); e40=importlib.util.module_from_spec(spec); spec.loader.exec_module(e40)
 toc=e40.toc_entries(d,None); assert [x['text'] for x in toc]==TOC25 and len(toc)==25
 idx=[x['text'] for x in toc].index('Типы метрик'); assert toc[idx+1]['text']=='Матрица ошибок (Confusion matrix), ошибки 1 и 2 рода'
 from test_ENV26 import _headless,_evaluate,_wait,_static_server
 with _headless() as cdp,_static_server(built_site.out/'env') as base:
  cdp.call('Page.navigate',{'url':base+'/read.html#l02'})
  assert _wait(cdp,"document.querySelectorAll('.cell').length > 100",90)
  assert _wait(cdp,"document.querySelectorAll('.box[data-box=\"walkthrough\"]').length === 14",60)
  got=_evaluate(cdp,r"""(() => {
   document.querySelectorAll('details.code-block').forEach(d => d.open = true);
   const boxEls=Array.from(document.querySelectorAll('.box[data-box=\"walkthrough\"]'));
   const cellText=id=>{const c=document.getElementById(id); return c?c.innerText:'';};
   return {cells:document.querySelectorAll('.cell').length,boxes:boxEls.map(b=>({id:b.closest('.cell').id,label:(b.querySelector('.box-label')||{}).textContent,paras:b.querySelectorAll('p:not(.box-label)').length})),
    codeBlocks:document.querySelectorAll('details.code-block').length,katex:document.querySelectorAll('.katex-display').length,
    overflow:Array.from(document.querySelectorAll('.katex-display')).map(e=>({id:e.closest('.cell')?e.closest('.cell').id:'',sw:e.scrollWidth,cw:e.clientWidth,over:e.scrollWidth>e.clientWidth+1})).filter(x=>x.over),
    tables:document.querySelectorAll('.cell table').length,interactive:document.querySelectorAll('.cell-interactive').length,pan:document.querySelectorAll('.frames-panel').length,ranges:document.querySelectorAll('input[type=range]').length,
    text:document.body.innerText,toc:(document.querySelector('#toc')||document.body).innerText,tocLinks:Array.from(document.querySelectorAll('#toc a')).map(a=>a.innerText.trim()),t32:cellText('cell-32'),t34:cellText('cell-34'),t53:cellText('cell-53'),t93:cellText('cell-93')};
  })()""")
  urls=cdp.urls(); bad=[u for u in urls if '/api/' in u or u.startswith('ws://') or u.startswith('wss://') or 'server.json' in u]
  assert not [f for f in cdp.http_failures() if not f[1].endswith('/favicon.ico')],cdp.http_failures()
 assert got['cells']==124 and got['codeBlocks']==21 and got['katex']==34 and got['tables']==5 and got['interactive']==2 and got['pan']==0 and got['ranges']==0
 assert [b['id'] for b in got['boxes']]==['cell-19','cell-23','cell-40','cell-44','cell-49','cell-59','cell-67','cell-76','cell-84','cell-87','cell-92','cell-98','cell-102','cell-113']
 assert all(b['label']=='Что показывает вывод' and b['paras']==1 for b in got['boxes'])
 assert [(x['id'],x['sw'],x['cw']) for x in got['overflow']]==[('cell-32',955,874),('cell-46',994,906)],got['overflow']
 assert 'Где ошибаются' not in got['t32'] and 'Считать события' not in got['t32'] and 'Когда дельта-метод работает плохо' in got['t32'] and 'Условия применимости и проверка' in got['t32'] and 'Рецепт' in got['t32'] and 'Главные выводы' in got['t32']
 assert 'Код для демонстрации' in got['t34'] and 'z-тест' in got['t53'] and 'Функция' in got['t93']
 # DOM TOC: ровно 25 пунктов §5; 9 скрытых заголовков отсутствуют в оглавлении (оставаясь в теле/ячейках).
 assert got['tocLinks']==TOC25, got['tocLinks']
 hidden_titles=['Сквозной пример: отношение двух средних — шаги 1–4','Код для демонстрации','Объяснение','$z$-тест','$t$-тест','$\\chi^2$-тест','Mann–Whitney $U$ test','Бутстреп','Функция: сравнение двух групп по своему логу']
 assert not any(x in got['toc'] for x in hidden_titles), got['toc']
 idx=got['tocLinks'].index('Типы метрик'); assert got['tocLinks'][idx+1]=='Матрица ошибок (Confusion matrix), ошибки 1 и 2 рода'
 assert not any('Конец первой пары' in x for x in [t['text'] for t in toc])
 assert bad==[]
 out=subprocess.check_output(['git','diff','--name-only',BASE_D,'--','env','practice-kit','figures','assets','README.md','docs','practice-kit/kit/refs.toml'],cwd=ROOT).decode().splitlines()
 assert set(out)<={'env/build.py','env/js/read.js'},out
 names=subprocess.check_output(['git','diff','--name-only',BASE_D],cwd=ROOT).decode().splitlines()
 allowed={REL,'IMPROVEMENT-BACKLOG.md','env/build.py','env/js/read.js','tests/test_ENV40.py','tests/test_P1_05_lecture.py','tests/test_P1_07_lecture.py','tests/test_AI_core_untouched.py','tests/test_P1_04_lecture.py','tests/test_L02_02a.py','tests/test_L02_02b.py','tests/test_L02_02c.py','tests/test_L02_02d.py','tests/l0201_registry.json','tests/p106_registry.json','reports/coder-L02-02d.md','reports/tester-L02-02d.md'}|{f'tests/test_L02_01{s}.py' for s in 'abcdefgh'}
 assert [f for f in names if f not in allowed and not f.startswith('specs/L02-02')]==[]
 assert (ROOT/'reports/coder-L02-02d.md').exists()
