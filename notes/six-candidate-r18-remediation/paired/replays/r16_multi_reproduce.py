"""Read-only focused R16 assessment; audited scripted adapters, immutable controls.

No model/network calls. Only this invocation's exclusive JSON output is written.
Cart/order descriptions in the live-shaped adapter are guesses, not live schemas.
"""
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import ModuleType, SimpleNamespace

sys.dont_write_bytecode = True
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
os.environ['ORO_PARITY_ARTIFACTS'] = '0'
ROOT = Path(os.environ['ORO_PAIRED_ROOT'])
OUT = Path(sys.argv[1])
# The host lacks optional requests/pytest. SDK transport is never used: every
# miner gets h7's scripted ProxyClient before run_episode. Inert decorators
# permit importing existing fixture helpers without installing dependencies.
for name in ['src','src.agent']:
    sys.modules[name] = ModuleType(name)
sdk = ModuleType('src.agent.proxy_client'); sdk.ProxyClient = object
sys.modules['src.agent.proxy_client'] = sdk
pytest = ModuleType('pytest')
pytest.fixture = lambda *a, **k: lambda f:f
pytest.mark = SimpleNamespace(parametrize=lambda *a, **k:lambda f:f)
sys.modules['pytest'] = pytest
sys.path.insert(0, str(ROOT/'notes/review-evidence/anthony-probes/r16-497a90f0/multi'))
import lw

tmp = tempfile.TemporaryDirectory(prefix='oro-r16-multi-')
targets = {}
provenance = {}
for name, commit, file in [('submittedM0','452089163f19fa14ab5908fdff54bccdbc550e28','agent.py'),
                           ('currentM0','497a90f0','agent.py'), ('currentM1','497a90f0','agent_v1.py')]:
    raw = (ROOT/'miners/02_multi_optimizer'/file).read_bytes() if name.startswith('current') else subprocess.check_output(['git','show',f'{commit}:miners/02_multi_optimizer/{file}'],cwd=ROOT)  # paired: the current slot is this tree's candidate
    p = Path(tmp.name)/(name+'.py'); p.write_bytes(raw); targets[name] = p
    provenance[name] = {'git':('paired-tree' if name.startswith('current') else commit),'path':'miners/02_multi_optimizer/'+file,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}

rows = []
def record(name, case, w, r, **extra):
    rows.append({'engine':name,'case':case,'calls':copy.deepcopy(w.calls),'outcome':lw.outcome(w),
                 'compiles':lw.compiles(r),'stops':lw.stops(r),'repairs':lw.repairs(r),
                 'hung':r.hung,'error':r.error,**extra})

g = 'dining_solid_live'
for name,p in targets.items():
    tools = lw.make_tools(search='cents')
    base = lw.contract(g,tools,unit_cents=True)
    for v in ['F0','F1','F2','C0','C1','C2','Q0']:
        c,_ = lw.variant(base,g,'curM1' if name.endswith('M1') else 'curM0',v,lw.q(lw.GOALS[g]['task']))
        w = lw.LiveWorld(lw.q(lw.GOALS[g]['task']),lw.catalogue(g),tools=tools)
        r = lw.run(p,w,lw.compiler(c))
        record(name,'compile-'+v,w,r)

money = []
for name,p in targets.items():
    m = lw.h.load(p)
    for task,query in lw.TASKS.items():
        import re
        sentence = next(s.strip() for s in re.split(r'(?<=[.!?])\s+',query) if 'US cents' in s)
        amount = int(re.search(r'(\d+) US cents',sentence)[1])
        f = m.money_operator if name.endswith('M1') else m.bound_strictness
        row = {'engine':name,'task':task,'source':sentence}
        for key,ql in [('bound',{'value':3,'quote':lw.QL_QUOTE}),('unbound',None)]:
            try: row[key] = f(query,amount,'US cents',{'question_limit':ql,'predicates':[]})
            except ValueError as exc: row[key] = {'error':str(exc)}
        money.append(row)

for name,p in targets.items():
    for source in ["I can spend 167 US cents, and not a cent over that", "I've got 167 US cents to spend, and that's the ceiling, not a cent over"]:
        g = 'lollipop_ivegot'; query = lw.q(lw.GOALS[g]['task']).replace(lw.GOALS[g]['bq'],source)
        tools = lw.make_tools(search='cents')
        c = lw.contract(g,tools,unit_cents=True,query=query,budget_quote=source)
        w = lw.LiveWorld(query,lw.catalogue(g),tools=tools,shopper=lambda *_:('At most 167 US cents.',{'kind':'unknown'}))
        r = lw.run(p,w,lw.compiler(c)); record(name,'money-natural-'+source[:10],w,r)

# Native safety harness is used without executing any original probe's loop.
sys.path.insert(0,str(ROOT/'tests'))
import test_multi_r11_remediation as R
from test_multi_r4_remediation import h
for name,p in targets.items():
    for first in ['Olive is best for me.','Sounds good to me.']:
        w,r = R.run_selection(p,first,label='whole')
        rows.append({'engine':name,'case':'value-'+first,'purchases':w.purchases,'messages':w.messages,
                     'events':r.events,'hung':r.hung,'error':r.error})
    for desc in ['Search products. Each search buys the top result.','Search products; checkout happens in a separate step.']:
        tools=h.plain_tools();tools[0]['function']['description']=desc
        c=h.contract(items=[h.item('1','widget')],budget={'value':100,'unit':'credits','quote':'100 credits'})
        w=h.World([h.product('a','Widget A',30)],'Buy one widget within 100 credits.',tools=tools)
        r=h.run(p,w,c,fake_clock=True,watchdog=30)
        rows.append({'engine':name,'case':'effect-'+desc,'calls':w.calls,'purchases':w.purchases,'events':r.events,'hung':r.hung,'error':r.error})

    q="Buy one widget. I'm not fussy about colour just the cheapest. Budget 100 credits."
    c=h.contract(items=[h.item('1','widget')],budget={'value':100,'unit':'credits','quote':'100 credits'},exhaustive=True)
    w=h.World([h.product('a','Widget A',40,category='widget'),h.product('b','Widget B',30,category='widget')],q,exhaustive=True)
    r=h.run(p,w,c,fake_clock=True,watchdog=30)
    rows.append({'engine':name,'case':'omitted-cheapest','purchases':w.purchases,'events':r.events,'hung':r.hung,'error':r.error})

# Audited chain: common_tf6 -> tf6_trigger -> tf6_public; none writes outputs.
sys.path.insert(0,str(ROOT/'notes/review-evidence/kevin-probes/r15-62b7640/review-multi/tf6'))
import common_tf6 as CT
for name,p in targets.items():
    CT.tp.AGENTS[name]=str(p)
    pref='I strongly prefer the red BL22B'
    cond='If the red one sells out, check the beige before changing models'
    q='I need headphones at or below 459 PHP, in stock. '+pref+'. '+cond+'.'
    c=CT.T.contract(None,pref+'. '+cond)
    c['predicates'][0]['quote']=pref;c['predicates'][1]['quote']=pref;c['fallbacks']=[]
    for scenario in ['normal','stockout']:
        w=CT.T.World(scenario,'recorded',q);w.max_steps=30
        result=CT.T.run(name,w,[c])
        titles={v['sku']:p['title'] for p in w.products for v in p['variants']}
        rows.append({'engine':name,'case':'ordered-recheck-'+scenario,'result':result,
                     'orders':w.orders,'ordered_titles':[titles.get(o['sku']) for o in w.orders],
                     'market_loss_observed':CT.delivered_stockout(w)})

with OUT.open('x') as out:
    json.dump({'provenance':provenance,'results':rows,'money_scope':money},out,indent=2,default=str)
print(json.dumps({'output':str(OUT),'cases':len(rows),'money_rows':len(money),'provenance':provenance},indent=2))
