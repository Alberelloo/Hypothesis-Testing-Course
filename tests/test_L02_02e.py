# -*- coding: utf-8 -*-
"""L02-02e — [40] 3 bullet, split MDE [43]/[45], [46] PNG-only, удаление калькулятора (specs/L02-02e.md v1.3)."""
from __future__ import annotations
import copy, hashlib, json, re, subprocess, sys, tomllib, importlib.util
from pathlib import Path
from exec_helpers import ROOT
TESTS=Path(__file__).resolve().parent
REL='1. Дизайн и анализ экспериментов/02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb'
NB=ROOT/REL; BASE_E='bf946f01'
T35='6845e74f13e8a2b63dd8b91806541385aa54eb14d1588c54f6186864726ef715'
T40='9ccf9bf75bdcc6ebbbfd052f59eee511655ead3f4c3de5eb6f9a77ba71560ea0'
TNEW='275ce3dec727d5542ea7e0700dd1ac69f70c7995f88e1b2dfa39aaf4bea14957'
T45='7a10a5e82a1155b67c08ba231f8793fe12c173b3153b1998f023d2301b420e75'
T46='a0d9dd2134472113d8a730cabc807b90e5a593db27d32d7613016cc8c61e973c'
T32='ea2d66d39af9bd3e2c1189b9459975ed4cdc973e33f7c27955b3ca960c9fbdf7'
T17='e1b8f21fbbd566886eec74eff9edc35dd0c06f32943a7bd67ac0af41371a1de3'
FLAGS={32:'l02-delta-method',34:'pfZpt4kjjeJj',36:'rfatG62ejbxw',51:'OzbHpIzQUOvs',58:'A-r6XjYfUTiB',68:'JzbqcXGjUnYb',75:'ctYfLI8rUO9H',86:'qyv9t7hDUztC',91:'b14-func-md'}
DEL={'c39','c40','v3-02-sample-size'}
CHANGED_SRC={'6Ef-yx3Tjbls','F5iuu1ofk41B','25FE4zGfdhzl','2GdBVwDU2DAP'}
BOX=['cell-19','cell-23','cell-40','cell-43','cell-57','cell-65','cell-74','cell-82','cell-85','cell-90','cell-96','cell-100','cell-111']
TOC_SKIP=['Сквозной пример','Код для демонстрации','Объяснение','z-тест','t-тест','χ²-тест','Mann–Whitney','Бутреп']
TOC25=['02. Введение в тестирование гипотез и дизайн A/B','Идеальное тестирование','Ключевая идея РКИ','Почему РКИ — золотой стандарт','Пайплайн тестирования гипотез','Виды тестов','Цель тестирования','Superiority Tests (тест на превосходство)','Направленность альтернативной гипотезы','Стратегия проведения','Формализация A/B тестирования','Типы метрик','Матрица ошибок (Confusion matrix), ошибки 1 и 2 рода','MDE & sample size calculation','Статистические критерии','Параметрические тесты','Непараметрические тесты','Проверка корректности критерия','Основные проблемы тестов','Проблема подглядывания (peeking problem)','Несоблюдение требований RCT','Итоги','Проверьте себя','Задание','Источники']
HIDDEN_TOC=['Сквозной пример: отношение двух средних — шаги 1–4','Код для демонстрации','Объяснение','$z$-тест','$t$-тест','$\\chi^2$-тест','Mann–Whitney $U$ test','Бутстреп','Функция: сравнение двух групп по своему логу']
def _nb(): return json.loads(NB.read_text(encoding='utf-8'))
def _base(): return json.loads(subprocess.check_output(['git','show',f'{BASE_E}:{REL}'],cwd=ROOT).decode('utf-8'))
def _src(c):
 s=c.get('source',''); return ''.join(s) if isinstance(s,list) else s
def _cid(c): return c.get('id') or (c.get('metadata') or {}).get('id')
def _sha(t): return hashlib.sha256(t.encode('utf-8')).hexdigest()
def _canon(o): return json.dumps(o,sort_keys=True,ensure_ascii=False,separators=(',',':'))
def _atx(t): return [m.group(1) for m in re.finditer(r'^#{1,6} (.+?)\s*$',t,re.M)]

def check_01():
 nb=_nb(); base=_base(); cells=nb['cells']; bc={_cid(c):c for c in base['cells'] if _cid(c) is not None}
 assert len(cells)==125
 for i,h in ((35,T35),(40,T40),(43,TNEW),(45,T45),(46,T46),(32,T32),(17,T17)):
  assert _sha(_src(cells[i]))==h,(i,_sha(_src(cells[i])))
 assert [_cid(cells[i]) for i in range(42,50)]==['c34','mde-effect-takeaway','uTzY45NLdXCm','25FE4zGfdhzl','2GdBVwDU2DAP','PPGmHecq2ujp','H3bKpU2gdh2H','ZM2mdk8vdkwn']
 t40=_src(cells[40]); assert 'FPR' not in t40 and 'A/A' not in t40 and 'A/B' not in t40
 bl=[l for l in t40.split('\n') if l.startswith('- ')]; assert len(bl)==3 and 'Ошибка I рода' in bl[0] and 'Ошибка II рода' in bl[1] and 'Мощность теста' in bl[2]
 assert t40.startswith('**Что показывает вывод.**\n\n') and '\n\nКритическое значение — квантиль' in t40
 new=cells[43]; assert new['cell_type']=='markdown' and (new.get('metadata') or {})=={'id':'mde-effect-takeaway'} and new.get('outputs',[])==[] and not _src(new).startswith('#')
 assert 'Чем больше эффект' in _src(new) and '$\\beta$' in _src(new)
 t45=_src(cells[45]); assert t45.startswith('**MDE (Minimum Detectable Effect)**') and 'Что показывает вывод' not in t45 and 'MDE = ' in t45 or '\\text{MDE}' in t45
 t46=_src(cells[46]); assert t46=='mde = calculate_and_plot_mde(n=1000, sigma=1.5, alpha=0.05, target_power=0.8)' and len(t46)==77
 o=cells[46]['outputs']; assert len(o)==1 and o[0]['output_type']=='display_data' and 'image/png' in o[0]['data'] and 'text/plain' in o[0]['data']
 assert not any(x.get('output_type') in ('stream','execute_result') for x in o)
 assert cells[46]['execution_count']==7 and (cells[46].get('metadata') or {})=={'id':'2GdBVwDU2DAP'}
 t35=_src(cells[35]); assert 'return float(mde)' in t35 and t35.count('return float(mde)')==1 and "print(f'При n=" not in t35
 assert '0.16679780437430508' not in t46 and 'MDE ≈ 0.167' not in '\n'.join(_src(c) for c in cells)
 assert not any(_cid(c) in DEL for c in cells)

def check_02():
 nb=_nb(); base=_base(); cur={_cid(c):c for c in nb['cells']}; old={_cid(c):c for c in base['cells']}
 assert set(cur)-set(old)=={'mde-effect-takeaway'} and set(old)-set(cur)==DEL
 expected=[]; inserted=False
 for c in base['cells']:
  ident=_cid(c)
  if ident=='uTzY45NLdXCm' and not inserted:
   expected.append('mde-effect-takeaway'); inserted=True
  if ident in DEL:
   continue
  expected.append(ident)
 assert [ _cid(c) for c in nb['cells']]==expected
 old_none=[c for c in base['cells'] if _cid(c) is None]; none_pos=[0]
 for c in nb['cells']:
  ident=_cid(c)
  if ident=='mde-effect-takeaway': continue
  if ident is None:
   b=old_none[none_pos[0]]; none_pos[0]+=1
  else:
   b=old[ident]
  assert c['cell_type']==b['cell_type'] and (c.get('metadata') or {})==(b.get('metadata') or {}),ident
  assert c.get('execution_count')==b.get('execution_count'),ident
  if ident!='2GdBVwDU2DAP': assert c.get('outputs')==b.get('outputs'),ident
  if ident not in CHANGED_SRC: assert _src(c)==_src(b),ident
 assert len([c for c in nb['cells'] if c.get('cell_type')=='code'])==22
 assert [i for i,c in enumerate(nb['cells']) if c.get('cell_type')=='code' and 'interact(' in _src(c)]==[42]
 for i,ident in FLAGS.items(): assert _cid(nb['cells'][i])==ident and (nb['cells'][i].get('metadata') or {})=={'id':ident,'toc':False},i
 for i in (17,31,32,33,42,44,47,49,96): assert _src(nb['cells'][i])==_src(old[_cid(nb['cells'][i])]),i
 assert (nb['cells'][95].get('metadata') or {}).get('tags')==['hide-input']
 refs=tomllib.loads((ROOT/'practice-kit/kit/refs.toml').read_text(encoding='utf-8'))['refs']
 for r in refs.values():
  if r['lecture']=='02': assert sum(1 for c in nb['cells'] for ln in _atx(_src(c)) if ln==r['heading'])==1,r['heading']
 assert not any(s in json.dumps(nb,ensure_ascii=False) for s in ('conversion_sample_size','sample_size_calculator','SAMPLE_SIZE_SUMMARY','115 520','57 760','Калькулятор для конверсии'))

def check_03():
 nb=_nb(); reg=json.loads((TESTS/'l0201_registry.json').read_text(encoding='utf-8')); old_reg=json.loads(subprocess.check_output(['git','show',f'{BASE_E}:tests/l0201_registry.json'],cwd=ROOT).decode())
 assert reg['lesson']=='02' and len(reg['cells'])==125 and reg['ported_outputs']=={} and reg['notebook_meta_sha256']==old_reg['notebook_meta_sha256']
 for c,rec in zip(nb['cells'],reg['cells']):
  assert rec['id']==_cid(c) and rec['type']==c['cell_type'] and rec['source_sha256']==_sha(_src(c)) and rec['metadata_sha256']==_sha(_canon(c.get('metadata') or {}))
 sys.path.insert(0,str(TESTS)); import test_AI_core_untouched as ai, numcheck
 assert ai.l0201_problems(nb)==[]
 for idx in (35,40,43,45,46,17,32):
  mut=copy.deepcopy(nb); c=mut['cells'][idx]; c['source']=_src(c)+('x' if c['cell_type']=='markdown' else '\n# x\n'); assert ai.l0201_problems(mut),idx
 mut=copy.deepcopy(nb); mut['cells'][5].setdefault('metadata',{})['x']=1; assert ai.l0201_problems(mut)
 mut=copy.deepcopy(nb); mut['metadata']['x']=1; assert ai.l0201_problems(mut)
 mut=copy.deepcopy(nb); mut['cells'].pop(); assert ai.l0201_problems(mut)
 pr=json.loads((TESTS/'p106_registry.json').read_text(encoding='utf-8')); l02=pr['lectures']['02']
 exp=[1,10,12,13,16,17,18,19,21,22,23,30,32,35,37,38,40,42,43,45,46,47,56,57,64,65,70,73,74,78,79,81,82,84,85,88,89,90,91,95,96,98,99,100,102,105,107,109,111,113,118,119,122]
 assert l02['changed']==exp and len(exp)==53 and l02['after_cells']==125 and l02['only_removed']==49 and l02['before_cells']==173
 assert len(l02['cells'])==len(l02['ids_after'])==125 and l02['ids_after']==[_cid(c) for c in nb['cells']]
 assert l02['cells'][43]['before_sha256'] is None and l02['cells'][43]['changed'] is True and l02['cells'][43]['sha256']==TNEW
 assert l02['cells'][46]['changed'] is True and l02['cells'][46]['sha256']==T46
 assert pr['reading']['total_visible']==1750 and pr['reading']['total_slides']==502 and pr['reading']['lectures']['l02']['visible']==125 and pr['reading']['lectures']['l02']['slides']==29 and pr['reading']['all']['l02']==pr['reading']['lectures']['l02']
 d=json.loads((ROOT/'site_build/env/data/l02.json').read_text(encoding='utf-8')); h=hashlib.sha256()
 for c in d['cells']: h.update(c['source'].encode()+b'\x00')
 assert pr['reading']['lectures']['l02']['visible_sha256']==h.hexdigest() and pr['reading']['lectures']['l02']['slides_sha256']==_sha(_canon(d['slides']))
 code=[c for c in nb['cells'] if c['cell_type']=='code']; actual={}
 for c in nb['cells']:
  if c['cell_type']!='markdown': continue
  toks=[m.group(0) for m in numcheck.NUM_RE.finditer(_src(c))]; u=numcheck.unconfirmed(toks,code,('id','pct'))
  if u: actual[_cid(c) or '#']=sorted(set(u))
 exp_nc=json.loads(subprocess.check_output(['git','show',f'{BASE_E}:tests/p106_registry.json'],cwd=ROOT).decode())['numcheck_before']['02']
 exp_nc['OUs12ravYdAN']=['150','90']; exp_nc['oXITCJx9DuiD']=['17','81','82']; exp_nc['l02-sources']=['11','12','15','17','18','2017','23','2305.16459','2402.11609','25','26','557424','559062','677074','679842','706388','707816','709596','740476','807001','81','82','896182','9']
 assert len(actual)==13 and 'PsZii5EdGQID' not in actual and actual==pr['numcheck_before']['02']==exp_nc

def check_04(built_site):
 assert built_site.proc.returncode==0 and 'slides 502' in built_site.proc.stdout
 d=json.loads((built_site.out/'env/data/l02.json').read_text(encoding='utf-8')); assert len(d['cells'])==125 and len(d['slides'])==29 and not any('frames' in c for c in d['cells'])
 spec=importlib.util.spec_from_file_location('t_env40',TESTS/'test_ENV40.py'); e40=importlib.util.module_from_spec(spec); spec.loader.exec_module(e40)
 toc=e40.toc_entries(d,None); assert len(toc)==25 and toc[12]['text']=='Матрица ошибок (Confusion matrix), ошибки 1 и 2 рода' and toc[11]['text']=='Типы метрик'
 from test_ENV26 import _headless,_evaluate,_wait,_static_server
 with _headless() as cdp,_static_server(built_site.out/'env') as base:
  cdp.call('Page.navigate',{'url':base+'/read.html#l02'})
  assert _wait(cdp,"document.querySelectorAll('.cell').length > 100",90)
  assert _wait(cdp,"document.querySelectorAll('.box[data-box=\"walkthrough\"]').length === 13",60)
  got=_evaluate(cdp,r"""(() => {
   document.querySelectorAll('details.code-block').forEach(d => d.open = true);
   const be=Array.from(document.querySelectorAll('.box[data-box="walkthrough"]'));
   const ct=id=>{const c=document.getElementById(id); return c?c.innerText:'';};
   return {cells:document.querySelectorAll('.cell').length,boxes:be.map(b=>({id:b.closest('.cell').id,label:(b.querySelector('.box-label')||{}).textContent,paras:b.querySelectorAll('p:not(.box-label)').length,li:b.querySelectorAll('li').length})),
    codeBlocks:document.querySelectorAll('details.code-block').length,katex:document.querySelectorAll('.katex-display').length,
    overflow:Array.from(document.querySelectorAll('.katex-display')).map(e=>({id:e.closest('.cell')?e.closest('.cell').id:'',sw:e.scrollWidth,cw:e.clientWidth,over:e.scrollWidth>e.clientWidth+1})).filter(x=>x.over),
    tables:document.querySelectorAll('.cell table').length,interactive:document.querySelectorAll('.cell-interactive').length,pan:document.querySelectorAll('.frames-panel').length,ranges:document.querySelectorAll('input[type=range]').length,
    tocLinks:Array.from(document.querySelectorAll('#toc a')).map(a=>a.innerText.trim()),toc:(document.querySelector('#toc')||{innerText:''}).innerText,
    text:document.body.innerText,cell40:document.getElementById('cell-40').innerText,box40p:document.querySelectorAll('#cell-40 .box p:not(.box-label)').length,box40li:document.querySelectorAll('#cell-40 .box li').length,outsideP:Array.from(document.querySelectorAll('#cell-40 > p')).length,
    t43:ct('cell-43'),t45:ct('cell-45'),t46:ct('cell-46'),img46:document.querySelectorAll('#cell-46 img').length,widget42:document.querySelectorAll('#cell-42 .widget-view').length,t47:ct('cell-47')};
  })()""")
  urls=cdp.urls(); bad=[u for u in urls if '/api/' in u or u.startswith('ws://') or u.startswith('wss://') or 'server.json' in u]
  assert not [f for f in cdp.http_failures() if not f[1].endswith('/favicon.ico')],cdp.http_failures()
 assert got['cells']==122 and got['codeBlocks']==20 and got['katex']==34 and got['tables']==5 and got['interactive']==1 and got['pan']==0 and got['ranges']==0
 assert [b['id'] for b in got['boxes']]==BOX
 for b in got['boxes']:
  assert b['label']=='Что показывает вывод',b
  if b['id']=='cell-40': assert b['li']==3 and b['paras']==0,b
  else: assert b['paras']==1,(b)
 # DOM TOC: ровно 25 пунктов §5 d/e; скрытые d-пункты отсутствуют в оглавлении, оставаясь в теле.
 assert got['tocLinks']==TOC25,got['tocLinks']
 assert not any(x in got['toc'] for x in HIDDEN_TOC),got['toc']
 idx=got['tocLinks'].index('Типы метрик'); assert got['tocLinks'][idx+1]=='Матрица ошибок (Confusion matrix), ошибки 1 и 2 рода'
 assert not any('Конец первой пары' in x for x in got['tocLinks'])
 assert [(x['id'],x['sw'],x['cw']) for x in got['overflow']]==[('cell-32',955,874),('cell-47',994,906)],got['overflow']
 assert got['widget42']>=1 and got['img46']>=1 and 'Чем больше эффект' in got['t43'] and 'MDE (Minimum Detectable Effect)' in got['t45'] and 'Для дизайна теста MDE' in got['t47']
 for badw in ('Калькулятор для конверсии','115 520','57 760','sample_size_calculator','conversion_sample_size','0.16679780437430508','MDE ≈ 0.167','Конец первой пары'): assert badw not in got['text'],badw
 for w in ('Ошибка I рода','Ошибка II рода','Мощность теста','Критическое значение — квантиль'): assert w in got['cell40'],w
 assert got['box40li']==3 and got['box40p']==0
 assert bad==[]

def check_05():
 out=subprocess.check_output(['git','diff','--name-only',BASE_E,'--','env','practice-kit','figures','assets','README.md','docs','practice-kit/kit/refs.toml','STYLE-01.md'],cwd=ROOT).decode().splitlines(); assert out==[],out
 names=subprocess.check_output(['git','diff','--name-only',BASE_E],cwd=ROOT).decode().splitlines()
 allowed={REL,'IMPROVEMENT-BACKLOG.md','tests/l0201_registry.json','tests/p106_registry.json','tests/test_L02_02a.py','tests/test_L02_02b.py','tests/test_L02_02c.py','tests/test_L02_02d.py','tests/test_L02_02e.py','reports/coder-L02-02e.md','reports/tester-L02-02e.md','tests/test_P1_06.py','tests/test_P1_05_lecture.py','tests/test_P1_07_lecture.py','tests/test_AI_core_untouched.py'}|{f'tests/test_L02_01{s}.py' for s in 'abcdefgh'}|{f'tests/test_L02_02{s}.py' for s in 'abcde'}
 assert [f for f in names if f not in allowed and not f.startswith('specs/L02-02')]==[],names
 assert (ROOT/'reports/coder-L02-02e.md').exists()

def test_l02_02e_01_targets(): check_01()
def test_l02_02e_02_structure(): check_02()
def test_l02_02e_03_registries(): check_03()
def test_l02_02e_04_headless(built_site): check_04(built_site)
def test_l02_02e_05_boundaries(): check_05()
