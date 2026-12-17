"""Observe v29 basket evidence acquisition on exact archive prefixes, including fully credited orders."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
import json,runpy,sys,tempfile

HERE=Path(__file__).resolve().parent
F=HERE.parents[1]
J=HERE.parent/'v29-paid'
V=F/'agent_v29.py'
C=runpy.run_path(str(HERE/'basket-Codex.py'))
L=runpy.run_path(str(J/'impact-Codex.py'))
E=runpy.run_path(str(HERE.parent/'v29-review/evidence-history-Codex.py'))
decision,shadow,READ,RANK=(E[k] for k in ('decision','shadow','READ','RANK'))
R,I=L['R'],L['I']
load=lambda p: json.loads(p.read_bytes())
R['PLAN']['HISTORY']=load(J/'results-Codex.json')['cells']
GOLD={(r['cell'],r['task']):r for r in load(J/'impact-Codex.json')['episodes']}
LABELS={(r['cell'],r['task']):r for r in map(json.loads,(J/'episodes-Codex.jsonl').read_text().splitlines())}


def episode(job):
    root,cell,index,variants=job
    frozen,ep,disk,rows=list(R['records']('v29',root,cell))[index]
    key=cell,ep['task']
    gold,label=GOLD[key],LABELS[key]
    clock=gold['clock']=='provider estimate'
    rows.sort(key=lambda r:r['call'])
    assert [r['call'] for r in rows]==list(range(1,ep['inference_calls']+1))
    original=I['trace'](frozen,ep,disk,rows,clock)
    states=original.pop('states')
    reference={k:v for k,v in gold['v29'].items() if k!='observed'}
    assert original==reference and original['exact'] and I['sha'](frozen)==C['PIN']
    reads={}
    coverage=[]
    faults=[]
    batches=[]
    calls=disk['calls']
    canonical=disk['canonical_calls']
    def profile(frame,event,value):
        kind=frame.f_code.co_name
        if kind=='rank_unstated' and event in ('call','return'):
            a=frame.f_locals['self']
            if event=='call':
                coverage.append(dict(step=a.step,before=len(a.full)))
            else:
                coverage[-1].update(after=len(a.full),end=a.step,rendered=len(value or []))
        if event=='return' and kind=='compare_batches':
            f=frame.f_locals
            if 'rows' in f and not f['rows'] and f.get('batch'):
                a=f['self']
                def shape(v):
                    if type(v)==dict: return ['object',len(v),shape(next(iter(v.values()))) if len(v)==1 else None]
                    if type(v)==list: return ['array',len(v),shape(v[0]) if v else None]
                    return type(v).__name__
                batches.append(dict(step=a.step,batch_size=len(f['batch']),full_after=sum(i in a.full for i in f['batch']),
                                    returned=len(f['wanted']),unread=len(f['unread']),shape=shape(f['seen'])))
        if event!='call' or frame.f_code.co_name!='act':return
        f=frame.f_locals
        a=f.get('self')
        if a is None or f.get('preview') or a.step>=len(calls):return
        step=a.step
        if calls[step]!={'name':f['name'],'args':f['args']}:return
        kind=READ.get(canonical[step]['name'])
        if not kind or step in reads:return
        chain=[]
        rank=[]
        fallback=False
        while frame.f_back and len(chain)<18:
            frame=frame.f_back
            method=frame.f_code.co_name
            chain.append(method)
            if method in RANK:rank=frame.f_locals.get('ids',[])
            if method=='open_for_facts' and any(v in frame.f_locals['unread'] for v in f['args'].values() if type(v)==str):
                fallback=True
        try:
            reads[step]=decision(shadow(a),kind,f['args'],chain,rank,fallback)
        except Exception as exc:
            faults.append((step,type(exc).__name__,str(exc)[:160]))
    previous=sys.getprofile()
    try:
        sys.setprofile(profile)
        result=I['trace'](V,ep,disk,rows,clock,states)
    finally:
        sys.setprofile(previous)
    result.pop('states',None)
    assert result==reference,(key,str(result)[:200])
    assert not faults,(key,faults[:2])
    expected=Counter(READ[c['name']] for c in canonical if c['name'] in READ)
    observed=Counter(d['kind'] for d in reads.values())
    assert expected==observed
    first={}
    for d in reads.values():
        for n,v in d['notes'].items():
            record=first.setdefault(n,{})
            def earliest(key):
                record.setdefault(key,dict(step=d['step'],kind=d['kind'],source=d['source'],room=d['room'],**v))
            if d['room']>0:
                earliest('observed')
                if d['kind']!='search': earliest('read')
                if v['chosen']:earliest('used')
                if d['kind']=='detail':earliest('single')
                if not d['flags']:earliest('unblocked')
                if d['kind']!='search':record['last_read']=dict(step=d['step'],kind=d['kind'],source=d['source'],room=d['room'],flags=d['flags'])
                if v['chosen']:record['last_use']=d['step']
    ranking=[d for d in reads.values() if d['source'] in RANK]
    for d in ranking:
        j=d['step']-1
        if d['kind']!='detail':continue
        k=j-1
        while k>=0 and canonical[k]['name']=='detail_product':k-=1
        if k>=0 and canonical[k]['name']=='contrast_products':
            obs=disk['canonical_observations']
            d['same_as_compare']=obs[j] in obs[k].get('listings_set',[])
    variants_result={}
    for name,path in variants.items():
        replay=I['trace'](path,ep,disk,rows,clock,states)
        replay.pop('states',None)
        if replay['exact']:assert all(replay[k]==reference[k] for k in ('matched','prefix','holds','vetoes'))
        variants_result[name]={k:replay[k] for k in ('exact','prefix','matched','reason') if k in replay}
    return dict(cell=cell,task=ep['task'],correct=label['correct'],ending=label['ending'],
                grade=label['result'],positions=len(label['goals']),credited=list(label['goals'].values()).count('correct'),
                grades=list(label['goals'].values()),charge=label['charged_cents'],contacts=gold['contacts'],
                choices=sum(result['holds'].values()),vetoes=sum(result['vetoes'].values()),
                control=dict(requests=result['matched'],actions=result['prefix']),
                expected=expected,observed=observed,origins=Counter(d['source'] for d in reads.values()),
                first=first,rank_actions=ranking,empty_compare=batches,rank_unstated=coverage,arms=variants_result,
                unblocked=sum(not d['flags'] for d in reads.values()))


def summary(data):
    return dict(episodes=len(data),wins=sum(e['correct'] for e in data),
                **{k:sum(e[k] for e in data) for k in ('positions','credited','contacts','choices','vetoes','unblocked')},
                **{k:dict(sum((Counter(e[k]) for e in data),Counter())) for k in ('control','expected','observed','origins')},
                owner_first=sum('observed' in v for e in data for v in e['first'].values()),
                owner_used=sum('used' in v for e in data for v in e['first'].values()),
                rank_calls=sum(len(e['rank_actions']) for e in data),
                dropped=sum(v['after']>v['before'] and not v['rendered'] for e in data for v in e['rank_unstated']))


def main(root):
    assert all(I['sha'](f)==C['PIN'] for f in (V,F/'agent.py',F/'dist/agent.py'))
    arms=C['arms'](V.read_text())
    with tempfile.TemporaryDirectory() as temp:
        variants={k:Path(temp)/(k+'.py') for k in arms if k!='base'}
        for k,path in variants.items():path.write_text(arms[k])
        jobs=[(root,k,i,variants) for k,n in [('K6',4),('KE6',4),('smoke-basket',6)] for i in range(n)]
        with ProcessPoolExecutor(max_workers=4) as pool:
            data=list(pool.map(episode,jobs))
    assert len({(e['cell'],e['task']) for e in data})==14
    totals=summary(data)
    assert (totals['positions'],totals['credited'],totals['wins'])==(72,37,5)
    return dict(pins={k:sha256(t.encode()).hexdigest() for k,t in arms.items()},totals=totals,
                split={name:summary([e for e in data if e['grade']==k]) for name,k in
                       [('complete','correct'),('partial','incomplete'),('declined','declined')]},
                matched={k:sum(e['arms'][k]['exact'] for e in data) for k in variants},episodes=data)


if __name__=='__main__':print(json.dumps(main(Path(sys.argv[1])),indent=1))
