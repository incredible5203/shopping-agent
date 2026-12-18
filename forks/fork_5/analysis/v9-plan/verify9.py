"""Audit frozen evidence and, with --full, replay every offline experiment."""
import argparse,sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base9 import *
import trial9 as t, panel9 as g, stores9 as z, chains9, raw9, diagnose9
import compare9, preserve9, restore9, combine9
DIFF=x.v.diff
NUM=x.v.NUMBERS+['uncertain','bad']
KEPT=t.FINAL
PRICE=t.GUARDED
BLOCK=set('ancestor two-level negative pending-wrapper blocked sold boolean-units text-units'.split())

def stats(rows):
    return dict(x.v.group(rows),bad=sum(r['bad'] for r in rows),
                offers=sum(len(r['offered'].split()) for r in rows),
                unresolved_before_gate=sum(r['uncertain'] for r in rows))
def verdicts(c,r):
    cart=json.loads(r['cart'])
    assert h.evaluate(c,r['finish'],cart,bool(r['asked']),bool(r['consent']),False)==r['result']
    actions=r['actions'].split()
    assert len(actions)==r['steps']<=55 and len(r['requests'].split())==r['calls']
    assert actions[-1]==('submit_purchase' if r['finish']=='order' else 'decline')
    assert actions.count('submit_purchase')+actions.count('decline')==1
    assert r['reads']==actions.count('trolley_contents')<=1
    assert r['messages']==len(json.loads(r['contacts']))==actions.count('contact_customer')<=3
    assert 0<=r['paid']<=48855 and r['notices']<=1
    assert r['cost']==sum(catalog[r['task']][i]['price']*qty for i,qty in cart.items())
    bad=0
    for offer in r['offered'].split():
        row=catalog[r['task']][offer]
        line=next(l for l in c['lines'] if l['category']==row['aisle_name'])
        bad+=int(not h.matches(row,line) or row['price']!=cheapest[c['task'],line['category']])
    assert bad==r['bad'] and (not bad or r['arm']=='Z')
def effects(data):
    groups={(dr,arm):[] for dr,arms in g.groups().items() for arm in arms}
    archived={(r['task'],r['proposal']):r for r in csv.DictReader(io.StringIO(packed('../v8-plan/panel.csv.xz')))
              if r['arm']==x.ARM and r['driver']=='typed'}
    assert len(archived)==1079
    for r in csv.DictReader(io.StringIO(data)):
        if r['arm']=='v8' and r['driver']=='history':
            old=archived.pop((r['task'],r['proposal']))
            assert all(r[k]==v for k,v in old.items() if k not in ('arm','driver'))
        groups[r['driver'],r['arm']].append({k:int(v) if k in NUM else v for k,v in r.items()})
    assert not archived
    changes=[]
    remaining=[]
    info={}
    for dr,arms in g.groups().items():
        schedule=[(c['task'],kind,' '.join(ids)) for c in cases.values() for kind,ids in g.propose(c,dr)]
        control=groups[dr,'v8']
        assert len(control)==len(schedule)==len(set(schedule))==dict(price=540,history=1079,gap=163,lost=163,good=163).get(dr,168)
        info[dr]={}
        for arm in arms:
            batch=groups[dr,arm]
            transitions=Counter()
            for r,old,key in zip(batch,control,schedule,strict=True):
                task=r['task']
                assert (task,r['proposal'],r['original'])==key
                assert all(r[k]==old[k] for k in ('mode','wording','limit'))
                verdicts(cases[task],r)
                if old['result']!=r['result']:transitions[old['result']+' to '+r['result']]+=1
                if arm==KEPT:
                    if dr not in ('gap','lost'):assert dict(r,arm='v8')==old
                    else:
                        assert old['reads']==0 and r['reads']==1 and r['cart']==old['cart']
                        assert old['finish']=='order' and r['finish']==('order' if dr=='gap' else 'decline')
                        assert (r['result'],old['result'])==(('correct_order','correct_order') if dr=='gap' else ('false_decline','line_count'))
                if arm not in (KEPT,PRICE):continue
                changes.append(dict(driver=dr,arm=arm,task=task,proposal=r['proposal'],mode=r['mode'],wording=r['wording'],
                    v8=old['result'],outcome=r['result'],original=r['original'],offered=r['offered'],applied=r['edits'],
                    cost=r['cost'],budget=r['limit'],notices=r['notices'],wire_changed=int(old['wire']!=r['wire']),
                    first_changed_request=DIFF(old['requests'].split(),r['requests'].split()),
                    first_changed_action=DIFF(old['actions'].split(),r['actions'].split()),
                    **{k:r[k]-old[k] for k in ('steps','messages','reads','calls','paid')}))
                if arm==PRICE and dr in ('price','prefix','resume') and not r['result'].startswith('correct_'):
                    remaining.append(cause(cases[task],r,old))
            info[dr][arm]=dict(all=stats(batch),changes=dict(transitions))
            if arm in ('v8',KEPT,PRICE):
                for name in ('minimum','dearer','eligible','conflict','plain','observed','ask','basket_ask','basket','approve','specified','decline'):
                    sub=[r for r in batch if name in (r['proposal'],r['wording'],r['mode'])]
                    if sub:info[dr][arm][name]=stats(sub)
    assert info['price'][KEPT]['all']['verdicts']==dict(correct_order=308,correct_decline=90,false_decline=81,not_cheapest=61)
    assert info['price'][PRICE]['all']['verdicts']==dict(correct_order=443,correct_decline=90,false_decline=4,not_cheapest=3)
    assert info['history'][KEPT]['all']['verdicts']==dict(correct_order=899,correct_decline=180)
    assert info['price']['PVWU']['all']['verdicts']==dict(correct_order=450,correct_decline=90)
    assert sum(r['driver']=='price' for r in remaining)==7
    return info,changes,remaining

def cause(c,r,old):
    task=c['task']
    menu=catalog[task]
    ids=r['original'].split()
    [(idx,line,i)]=[(n,l,i) for n,(l,i) in enumerate(zip(c['lines'],ids,strict=True),1)
                    if menu[i]['price']>cheapest[task,l['category']]]
    first={p['id'] for p in c['products'][:8]}|set(ids)
    lower=[p['id'] for p in c['products'] if h.matches(p,line) and p['price']<menu[i]['price']]
    visible=sorted(set(lower)&first)
    if not line['criterion']:reason='category only'
    elif r['driver']=='prefix' and r['notices']:reason='page notice without follow-up'
    else:
        assert r['driver']!='price' and not r['notices'] and not visible
        reason='no lower match on first page or among proposed products'
    return dict(driver=r['driver'],task=task,v8=old['result'],outcome=r['result'],owner=idx,category=line['category'],
                field=(line['criterion'] or {}).get('field',''),original=i,unit_price=menu[i]['price'],
                minimum=cheapest[task,line['category']],lower=' '.join(lower),first_lower=' '.join(visible),
                notices=r['notices'],cause=reason)

def stores(data):
    rows=[]
    result={}
    for flags in t.ARMS:
        arm=flags or 'v8'
        batch=data[arm]
        assert set(batch)==set(z.CASES)
        changed={k for k in batch if batch[k]!=data['v8'][k]}
        if arm==KEPT:assert changed==BLOCK
        if arm=='X':assert {'sibling','ignored-advert'}<=changed
        for k,r in sorted(batch.items()):
            old=data['v8'][k]
            assert r['input']==old['input'] and r['steps']==len(r['actions']) and len(r['terminal'])==1
            assert len(r['contacts'])<=1 and r['paid']<=48855
            if arm==KEPT and k in BLOCK:assert (old['outcome'],r['outcome'])==('pay','leave')
            rows.append(dict(arm=arm,case=k,v8=old['outcome'],result=r['outcome'],cost=r['cost'],
                             cart=json.dumps(r['cart'],sort_keys=True),offered=' '.join(r['offers']),notice=r['notice'],
                             steps=r['steps'],messages=len(r['contacts']),calls=r['requests'],paid=r['paid'],
                             first_changed_request=DIFF(old['models'],r['models']),
                             first_changed_action=DIFF(old['actions'],r['actions'])))
        result[arm]=dict(n=len(batch),outcomes=dict(Counter(r['outcome'] for r in batch.values())),
                         steps=sum(r['steps'] for r in batch.values()),messages=sum(len(r['contacts']) for r in batch.values()),
                         calls=sum(r['requests'] for r in batch.values()),paid=sum(r['paid'] for r in batch.values()),
                         changed=sorted(changed))
    return result,rows

def probes():
    chains=o.read('chains.json')
    states=chains[KEPT]['chains']
    assert len(states)==25 and states==chains['KR']['chains']
    assert all(r['reads']<=1 and r['calls'].count('put_quantity')==2 for r in states.values())
    assert {k for k,r in states.items() if r['finish']=='order'}==set('good short pending stale missing grouped fee recovered read-first final-group applied'.split())
    assert {k for k,r in states.items() if r['finish']=='held'}==set('held stopped pending-order late'.split())
    for k in ('lost','wrong-read','failed-read'):
        assert states[k]['reads']==1 and states[k]['finish']=='decline'
    assert chains['v8']['chains']['lost']['result']=='line_count'
    assert chains['Y']['chains']['final-group']['finish']=='decline'
    assert chains['J']['preserved']==chains['v8']['preserved']!=chains['D']['preserved']
    assert chains['PVWU']['category']['omitted']['note'] and not chains[KEPT]['category']['omitted']['note']
    raw=o.read('raw.json')
    detail=o.read('diagnosis.json')
    assert raw['v8']==raw[KEPT] and detail['v8']==detail[KEPT]
    assert {k for k,r in detail[KEPT].items() if r['violated']}=={'direct-known','direct-omitted','omitted'}
    assert detail[KEPT]['same-count']['outcome']=='pay' and detail[KEPT]['higher-count']['outcome']=='leave'
    return dict(chains={arm:dict(Counter(r['finish'] for r in q['chains'].values())) for arm,q in chains.items() if 'chains' in q},
        extra_requirements={arm:[k for k,r in batch.items() if r['paid_without_evidence']] for arm,batch in raw.items()},
        contradicted={arm:[k for k,r in batch.items() if r['violated']] for arm,batch in detail.items()})

def emit():
    global cases,catalog,cheapest
    control=o.pin()
    cases={c['task']:c for c in p.panel.schedule()}
    catalog={task:{r['id']:r for r in c['products']} for task,c in cases.items()}
    cheapest={(task,l['category']):min(r['price'] for r in c['products'] if h.matches(r,l)) for task,c in cases.items() for l in c['lines']}
    assert len(cases)==540
    docs={name:o.sha((o.HERE/name).read_bytes()) for name in (
       'panel.csv.xz','stores.json.xz','chains.json','combined.json','diagnosis.json','raw.json','preserved.json','comparison.json',
       'restored-panel.json','guarded-comparison.json','guarded-preserved.json','dependencies.json')}
    signatures={arm or 'v8':o.sha(t.trial(arm).encode()) for arm in t.ARMS}
    for arm,prefix in ((KEPT,''),(PRICE,'guarded-')):
        comparison=o.read(prefix+'comparison.json')
        assert comparison['control']==control and comparison['sha256']==signatures[arm]==o.read(prefix+'preserved.json')['trial']
        assert comparison['peers']==458 and not comparison['new_matches']
    assert o.read('restored-panel.json')==dict(o.read('../v8/panel.json'),sha256=signatures[KEPT])
    analysis,changes,remaining=effects(packed('panel.csv.xz'))
    store_stats,store_rows=stores(json.loads(packed('stores.json.xz')))
    residual={dr:dict(Counter(r['cause'] for r in remaining if r['driver']==dr)) for dr in ('price','prefix','resume')}
    summary=dict(control=control,selected=KEPT,rejected_price=PRICE,hashes=signatures,inputs=docs,
        panel=analysis,stores=store_stats,residual=residual,**probes(),
        decisions=sum(q['all']['n'] for batch in analysis.values() for q in batch.values()),
        simulations=len(store_rows),configurations=sum(map(len,g.groups().values())))
    return {'summary.json':o.encode(summary),'stores.csv':p.csv_text(store_rows),'effects.csv':p.csv_text(changes),
            'remaining.csv':p.csv_text(remaining)}

def rerun(job):
    kind,arm=job
    if kind=='audit':
        with patch.object(compare9,'FINAL',arm):return compare9.compare()
    if kind=='earlier':return preserve9.run(t.trial(arm))
    if kind=='restored':return restore9.run()
    if kind=='stores':return z.sample(arm)
    return p.csv_text(g.sample(kind,arm))

def replay(complete,workers):
    assert o.read('dependencies.json')==o.dependencies()
    for module,file in ((chains9,'chains.json'),(combine9,'combined.json'),(raw9,'raw.json'),(diagnose9,'diagnosis.json')):
        assert (module.study() if module is chains9 else module.run())==o.read(file),file
        print('Reproduced',file,flush=True)
    if not complete:return
    jobs={('restored',KEPT):o.read('restored-panel.json')}
    for arm,prefix in ((KEPT,''),(PRICE,'guarded-')):
        jobs['audit',arm]=o.read(prefix+'comparison.json')
        jobs['earlier',arm]=o.read(prefix+'preserved.json')
    src=json.loads(packed('stores.json.xz'))
    for arm in t.ARMS:jobs['stores',arm]=src[arm or 'v8']
    buckets={(dr,arm):[] for dr,arms in g.groups().items() for arm in arms}
    for r in csv.DictReader(io.StringIO(packed('panel.csv.xz'))):buckets[r['driver'],r['arm']].append(r)
    for key,rows in buckets.items():jobs[key]=p.csv_text(rows)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for i,(job,observed) in enumerate(zip(jobs,pool.map(rerun,jobs),strict=True),1):
            assert jobs[job]==observed,job
            if i%10==0 or i==len(jobs):print('Reproduced',i,'of',len(jobs),'batches',flush=True)

if __name__=='__main__':
    assert __debug__
    arg=argparse.ArgumentParser()
    arg.add_argument('--full',action='store_true')
    arg.add_argument('--workers',type=int,default=2)
    args=arg.parse_args()
    for name,value in emit().items():
        assert value==(o.HERE/name).read_text(),name
    replay(args.full,args.workers)
    print('Verified',o.SHA,KEPT)
