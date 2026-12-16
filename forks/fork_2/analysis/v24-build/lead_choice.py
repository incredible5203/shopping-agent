"""Run four prior plans and thirteen shopper variants without replacing candidate logic.

From private/oro, pass a trusted candidate and optionally --checkout CHECKOUT --check.
The lead fixture supplies scripted services instead of remote calls.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import runpy
from types import SimpleNamespace


F = Path('forks/fork_2').resolve()
L = runpy.run_path(str(F/'checks/lead_allocation.py'), run_name='lib')
Q = runpy.run_path(str(F/'checks/v23_choice.py'), run_name='lib')
FX = Q['F']
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('source', type=Path)
parser.add_argument('--checkout', type=Path)
parser.add_argument('--pack', type=Path, default=Path('../../harvest/practice-world-2026-12-11/extracted'))
parser.add_argument('--seeds', type=int, default=40)
parser.add_argument('--check',action='store_true')
args = parser.parse_args()
assert args.seeds > 0
material = L['KP'].Material(args.pack)
task = 't-6fd2a792df'
records = [r['recorded'] for p in sorted(F.glob('eval/probe0[34]-planner-*-13/results.jsonl'))
           for r in map(json.loads,p.read_text().splitlines()) if r['task']==task]
assert len(records)==4
pin = hashlib.sha256(args.source.read_bytes()).hexdigest()
print(json.dumps(dict(source=pin, seeds=args.seeds, task=task)))
m,c=FX['load'](str(args.source.resolve()))
probes=[]


def make_episode(*a, **kw):
    ep=m.Loom(*a, **kw)
    probes.append(ep)
    return ep


totals=Counter()
for number,r in enumerate(records,1):
    counts=Counter()
    for seed in range(args.seeds):
        row=L['run_one'](SimpleNamespace(Loom=make_episode), material,r,task,seed,'built',8)
        assert not row['error'] and not row['over'] and len(probes)==1
        counts.update(reveals=row['revealed'],contacts=len(row['sent']),
                      captured=int('pack type: single' in probes.pop().items[0].told))
    print(json.dumps(dict(group='lead', record=number, **counts)))
    totals.update(counts)
if args.checkout:
    print(json.dumps(dict(group='archive', result=Q['archive']((m,c),args.checkout))))


def synthetic(form,stock=True,qty=1,multi=False,answer='Single please.',key='container type',duty='generic',sparse=2):
    rows = []
    for n,value in enumerate(form,1):
        facts = {'flavor':'original',key:value}
        if n>=sparse:
            facts['pack type']='single'
        row = FX['LIB']['listing'](f'p-j{n}','Juices',100*n,facts,stock=stock if n==3 else True)
        row['title']=f'Fruit juice {n}'
        rows.append(row)
    items=[('juice','Juices',qty,[])]
    if multi:
        rows.append(FX['LIB']['listing']('p-sn1','Snacks',99,{'material':'millet','flavor':'salty'}))
        items.append(('snack','Snacks',1,[]))
    store=FX['Store'](rows,replies=[answer])
    ep=FX['episode'](m,c,store,items,budget=3000,steps=15)
    step='Show me what the shelf offers for the juice and wait for my choice.'
    if duty=='explicit':
        step=f'Ask me which {key} I prefer for the juice before choosing.'
    ep.request='Buy juice.'+(step if duty else '')
    ep.brief['process']=[dict(when='choose',step=step,messages=1)] if duty else []
    ep.read_process(ep.brief)
    ep.msg_limit=2
    ep.keep_messages()
    pool=ep.proven_candidates(1)
    ep.finish()
    return dict(pool=pool,question=store.messages,answer=answer,told=ep.items[0].told,order=store.ended,calls=store.calls)

outcomes=[]
forms=('can','bottle','carton')
for title,values,params in [
    ('plural',('can','cans','can'),{}),
    ('glass',('glass','glasses','glass'),{}),
    ('series',('series','serie','series'),{}),
    ('size',('S','M','L'),dict(key='size type')),
    ('explicit size',('S','M','L'),dict(key='size type',duty='explicit',answer='M please.')),
    ('count',('1 can','2 cans','3 cans'),{}),
    ('sold',('can','cans','glass'),dict(stock=False)),
    ('insufficient',('can','cans','glass'),dict(stock=1,qty=2)),
    ('multi',forms,dict(multi=True)),
    ('no obligation',forms,dict(duty='')),
    ('missing values',('none','unknown','bottle'),dict(sparse=3)),
    ('rare count',forms,dict(sparse=3)),
    ('form response',forms,dict(sparse=3,answer='Bottle please.'))]:
    got=synthetic(values,**params)
    expected={'p-j2':params.get('qty',1)}
    if title in ('missing values','rare count'):
        expected={'p-j3':1}
    if title=='multi':
        expected['p-sn1']=1
    if title=='no obligation':
        expected={'p-j1':1}
    ok=got['order']==('bought',expected) and len(got['question'])==int(title!='no obligation')
    outcomes.append(ok)
    print(json.dumps(dict(group='synthetic',case=title,expected=expected,ok=ok,**got)))
print(json.dumps(dict(group='summary',cases=len(outcomes),passed=sum(outcomes), **totals)))
assert pin==hashlib.sha256(args.source.read_bytes()).hexdigest()
if args.check:
    assert totals['reveals']==totals['captured']==4*args.seeds
    assert totals['contacts']<=12*args.seeds and all(outcomes) and len(outcomes)==13
