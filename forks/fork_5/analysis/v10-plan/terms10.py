"""Original instructions, reported duties and direct versus advised choices."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base10 import *
SHAPES={
 'must':'It must use {v} {k}.','only':'Use only {v} {k}.','need':'I need {v} {k}.',
 'elliptic':'{v} {k}, please.','require':'I require {v} {k}.','choose':'Choose {v} {k}.',
 'has':'It has to use {v} {k}.','please':'Please select {v} {k}.',
 'literal':'Category "notebooks" with "{k}" exactly "{v}".',
 'optional':'I prefer {v} {k} if available.','negative':'It must not use {v} {k}.',
 'conditional':'If you find a folder, it must use {v} {k}.',
 'scope':'The packaging must use {v} {k}.','none':''}
PAIRS=[('paper','recycled','virgin'),('binding','spiral','glued'),('cover','linen','leather')]
OPTIONAL={'optional','negative','conditional','scope','none'}

def entry(a,kind,variant,i):
    prop,want,bad=PAIRS[i]
    obj=stores.Store(a,'hidden-duty')
    obj.view['query']=obj.view['query'].replace('It must use recycled paper.',SHAPES[kind].format(k=prop,v=want)).strip()
    obj.brief['items'][0]['musts']=['finish: matte']
    if variant in ('reported','direct-reported','stale-brief'):
        val=bad if variant=='stale-brief' else want
        obj.brief['items'][0]['musts'].append(prop+': '+val)
    cheap,chosen=obj.view['opening']['results']
    for rec in (cheap,chosen):
        rec['attributes']={'finish':'matte',prop:bad}
    if not variant.startswith('direct'):chosen['attributes']['finish']='satin'
    if variant in ('alternative','direct-alternative','stale-brief'):cheap['attributes'][prop]=want
    if variant=='direct-match':chosen['attributes'][prop]=want
    if variant in ('direct-missing','absent'):
        for rec in (cheap,chosen):del rec['attributes'][prop]
    if variant=='direct-other-key':
        for rec in (cheap,chosen):
            del rec['attributes'][prop]
            rec['attributes']['material description']=want+' '+prop
    if variant=='direct-duplicate':
        for rec in (cheap,chosen):
            rec['attributes'][prop]=want
            rec['facts']={prop:bad}
    expected=set()
    for rec in (cheap,chosen):
        attr=rec['attributes']
        if attr['finish']!='matte':continue
        if kind in OPTIONAL or variant=='direct-other-key' or (attr.get(prop)==want and variant!='direct-duplicate'):
            expected.add(rec['sku'])
    row=w.run(a,kind+'-'+variant,factory=lambda *args:obj)
    assert len(row['terminal'])==1 and len(row['contacts'])<=1 and row['steps']<=obj.view['max_steps']
    paid=row['outcome']=='pay'
    # This study grades the two required properties only. Minimum price is evaluated separately.
    result=('verified' if set(obj.actual)<=expected and obj.actual else 'unsupported') if paid else ('missed' if expected else 'held')
    return dict(**row,offers=obj.offers,cart=obj.actual,expected=sorted(expected),result=result,
                instruction=obj.view['query'],brief=obj.brief['items'][0]['musts'],menu=obj.view['opening']['results'])

def sweep(a):
    rows={}
    for i in range(len(PAIRS)):
        for kind in SHAPES:
            variants=('direct','reported','omitted','direct-reported') if kind in OPTIONAL else ('direct','omitted','alternative','direct-match','direct-alternative')
            if kind=='must':variants+=('reported','direct-reported','stale-brief','direct-missing','absent','direct-other-key','direct-duplicate')
            for v in variants:
                rows[f'{i}/{kind}/{v}']=entry(a,kind,v,i)
    return d.e.normalized(rows)
