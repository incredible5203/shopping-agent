"""Offline v23 choice diagnostics from private/oro. Only diagnostic rankings change in memory.
Usage: python3 -IB choice_audit.py [--checkout CHECKOUT] [--pack PRACTICE] [--seeds 40]
"""
import argparse
from collections import Counter
import hashlib
import inspect
import json
from pathlib import Path
import re
import runpy
import textwrap

F = Path('forks/fork_2').resolve()
L = runpy.run_path(str(F/'checks/lead_allocation.py'), run_name='lib')
Q = runpy.run_path(str(F/'checks/v23_choice.py'), run_name='lib')
FX = Q['F']
PINS = ['d5d5f377e488e7ac6f6e35faee6253cbdd857dd743772a43fe99af989ba560f9',
        '3eb3572b7d6ec76730a0ffa916c86b396a4196a082ca17a59668622ec105dda9']
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--checkout', type=Path)
parser.add_argument('--pack', type=Path, default=Path('../../harvest/practice-world-2026-12-11/extracted'))
parser.add_argument('--seeds', type=int, default=40)
args = parser.parse_args()
material = L['KP'].Material(args.pack)
task = 't-6fd2a792df'
records = [r['recorded'] for p in sorted(F.glob('eval/probe0[34]-planner-*-13/results.jsonl'))
           for r in map(json.loads,p.read_text().splitlines()) if r['task']==task]
assert len(records)==4
print(json.dumps(dict(sources=PINS, seeds=args.seeds, task=task)))

def emit(group, **data):
    print(json.dumps(dict(arm=arm,group=group,**data),sort_keys=True),flush=True)

def select(fields, ids, rank):
    """Keep the original tie order, explicit keys and type preference. Never change identity proof."""
    global view
    current = max(fields,key=rank)
    def score(key):
        values = fields[key]
        old = rank(key)
        if arm=='coverage':
            return (*old[:2],len(values),old[-1])
        if arm=='normalized':
            distinct = len({tuple(m._near_words(v)) for v in values.values()})>1
            return (*old[:2],len(values)==len(ids) and distinct,*old[2:])
        if arm=='conservative' and not rank(current)[0] and len(fields[current])==1:
            words = [v.strip().lower() for v in values.values()]
            simple = all(re.fullmatch('[a-z]{3,}',v) and v not in {'none','unknown','nil','unspecified'} for v in words)
            stems = {re.sub('(?<=ss)es$|(?<=ch)es$|(?<=sh)es$|(?<=[xz])es$|(?<!s)s$','',v) for v in words}
            return (*old[:2],len(values)==len(ids) and simple and len(stems)>1,*old[2:])
        return old
    picked = max(fields,key=score)
    view = dict(ids=len(ids),current=current,picked=picked,coverage={k:[len(v),len(set(v.values()))]
               for k,v in fields.items() if rank(k)[1]})
    return picked

def capture(ep,*a,**kw):
    global current_ep
    current_ep=ep
    return interview(ep,*a,**kw)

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

def corrections():
    for text in ['Blue please.','The first one, please.','Blue is terrible.',"Blue isn’t right.",
                 'Blue is a color I dislike.','Maybe blue, please.',"I don't want blue."]:
        ep,store=Q['episode']((m,c),[text])
        ep.finish()
        emit('meaning',reply=text,order=store.ended,messages=store.messages,told=ep.items[0].told)
    for first in ('prior','resolved'):
        for reply in ['Brown please.','No, not blue.','Cancel my order.']:
            ep,store=Q['episode']((m,c),['Blue please.',reply],limit=3)
            if first=='prior':
                ep.send([(1,'color','What color would you like?')],floor=1)
            else:
                assert ep.offer_choices()
            ep.send([(1,'color','Any change to the color?')],floor=1)
            ep.finish()
            emit('correction',first=first,reply=reply,order=store.ended,calls=store.calls,told=ep.items[0].told)

for arm in ('v22','v23','coverage','normalized','conservative'):
    source=F/('agent_v22.py' if arm=='v22' else 'agent.py')
    assert hashlib.sha256(source.read_bytes()).hexdigest()==PINS[arm!='v22']
    m,c=FX['load'](str(source))
    interview=m.Loom.interview
    m.Loom.interview=capture
    if arm!='v22':
        code=textwrap.dedent(inspect.getsource(m.Loom.offer_choices))
        assert code.count('max(fields,key=rank)')==1
        context=dict(vars(m),select=select)
        exec(code.replace('max(fields,key=rank)','select(fields,ids,rank)'),context)
        m.Loom.offer_choices=context['offer_choices']
    for number,r in enumerate(records,1):
        view={}
        counts=Counter()
        for seed in range(args.seeds):
            row=L['run_one'](m,material,r,task,seed,'built',8)
            assert not row['error'] and not row['over']
            counts.update(reveals=row['revealed'],contacts=len(row['sent']),
                          captured=int('pack type: single' in current_ep.items[0].told))
        emit('lead',record=number,**counts,**view)
    if arm=='v22':
        continue
    if args.checkout:
        try:
            Q['archive']((m,c),args.checkout)
            ok=True
        except AssertionError:
            ok=False
        emit('archive',passed=ok,**view)
    if arm=='v23':
        corrections()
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
        view={}
        got=synthetic(values,**params)
        emit('synthetic',case=title,**view,**got)
