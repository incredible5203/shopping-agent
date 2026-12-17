"""Observe archived decision points on a shadow agent. Never alter a recorded action."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from copy import copy
from pathlib import Path
import json
import runpy
import sys
import tempfile

HERE=Path(__file__).resolve().parent
H=runpy.run_path(str(HERE.parent/'v28-residual/history-Codex.py'))
R,I=H['R'],H['I']
F=HERE.parents[1]
V=F/'agent_v28.py'
READ={'detail_product':'detail','contrast_products':'compare','find_goods':'search'}
RANK={'open_unfit_rows','open_unstated','rank_open','open_near_pool'}


def shadow(live):
    a=object.__new__(type(live))
    vars(a).update({k:copy(v) if type(v) in (dict,set,list) else v for k,v in vars(live).items()})
    return a


def decision(a,kind,args,chain,rank,fallback):
    keep=a.finish_keep()
    held=a.held_cart()
    owners=a.line_owners(held)
    active=a.needs_now()
    numbers={n for n,_ in active}
    submitted=[x for v in args.values() for x in (v if type(v)==list else [v]) if type(x)==str and x in a.rows]
    selected=[a.item_number(i) for i in submitted]
    notes={}
    for n,item in a.numbered():
        if n not in numbers: continue
        lines=[i for i in held if n in owners[i]]
        if a.proven_candidates(n): continue
        other=[(a.price_of(i),q) for i,q in held.items() if i not in lines]
        if any(p is None for p,q in other): continue
        subtotal=sum(p*q for p,q in other)
        cap=a.price_cap(n)
        preserved={i:q for i,q in held.items() if i not in lines}
        represented={n}|{k for i in preserved for k in owners[i]}
        scoped=shadow(a)
        scoped.spending_limits={key:v for key,v in a.spending_limits.items()
            if not key[0].startswith('item ') or int(key[0].split()[-1]) in represented}
        available=[]
        for i in a.named_ids(n):
            if i in a.full or i in held or i in a.opened or not a.review_available(i,item.qty): continue
            p=a.price_of(i)
            if p is None or p<=0 or (cap is not None and p>cap): continue
            if a.has_budget() and (p if a.per_item_budget() else subtotal+p*item.qty)>a.budget: continue
            if a.line_owners([i])[i]!=[n]: continue
            stock=a.checkout_stock_confirmed.get(i,a.checkout_stock_value(a.rows[i]))
            if not a.checkout_stock_available(stock,item.qty): continue
            if scoped.spending_hold({**preserved,i:item.qty}): continue
            available.append(i)
        if available:
            notes[n]=dict(unread=len(available),held=len(lines),unit_min=min(a.price_of(i) for i in available),
                         active=sum(k==n for k,_ in active),chosen=bool(set(available)&set(submitted)),
                         ranked=next((j+1 for j,i in enumerate(rank) if i in available),None))
    owner=next((name for name in chain if name in RANK),None)
    flags=[]
    if a.left()<=keep: flags.append('reserve')
    if a.pending_write or a.failed_edits: flags.append('edits')
    if a.checkout_pending or a.checkout_quote_pending or a.checkout_quote_start is not None: flags.append('checkout')
    if a.process or a.chosen or a.mandate: flags.append('duties')
    if a.bound or a.pick_mode!='any': flags.append('objective')
    if a.env.kept: flags.append('prefetched')
    if not owner: flags.append('other_origin')
    if kind!='detail': flags.append('not_single')
    if fallback: flags.append('batch_fallback')
    inputs=[dict(owner=a.item_number(i),rank=rank.index(i)+1 if i in rank else None,
                 opened=i in a.opened,full=i in a.full,unit=a.price_of(i),
                 stock=a.checkout_stock_value(a.rows[i]),held=i in held) for i in submitted] if owner else []
    return dict(step=a.step+1,source=owner or next((x for x in chain if x not in ('watch','see','open_ids','_wrap','inner','wrapped','open_each','open_for_facts','fill_facts','compare_batches','wrapper')),chain[0]),
                kind=kind,chosen=selected,room=a.left()-keep,flags=flags,notes=notes,inputs=inputs,
                conditions=len(a.spending_limits),unit_budget=a.per_item_budget(),scalar_budget=a.has_budget())


def episode(job):
    root,cell,index,variants=job
    frozen,ep,disk,rows=list(R['records']('v27',root,cell))[index]
    key=cell,ep['task']
    gold,label=H['prior'][key],H['labels'][key]
    clock=gold['clock']=='provider estimate'
    rows.sort(key=lambda r:r['call'])
    original=R['replay'](frozen,ep,disk,rows,clock)
    assert original['summary']['exact'] and I['sha'](frozen)==H['M']['M']['PIN']
    reads={}
    faults=[]
    batches=[]
    calls=disk['calls']
    canonical=disk['canonical_calls']
    def profile(frame,event,value):
        if event=='return' and frame.f_code.co_name=='compare_batches':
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
        result=I['trace'](V,ep,disk,rows,clock,original['states'])
    finally:
        sys.setprofile(previous)
    result.pop('states',None)
    assert result==gold['native'],(key,str(result)[:200])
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
        replay=I['trace'](path,ep,disk,rows,clock,original['states'])
        variants_result[name]={k:replay[k] for k in ('exact','prefix','matched','reason') if k in replay}
    return dict(cell=cell,task=ep['task'],outcome=label['outcome'],credited=label['items'][1],positions=label['positions'],
                grade_misses=label['misses'],control=dict(requests=result['matched'],actions=result['prefix']),
                expected=expected,observed=observed,origins=Counter(d['source'] for d in reads.values()),
                first=first,rank_actions=ranking,empty_compare=batches,arms=variants_result,
                unblocked=sum(not d['flags'] for d in reads.values()))


def main(root):
    assert I['sha'](V)==I['sha'](F/'agent.py')==H['PIN']
    with tempfile.TemporaryDirectory() as temp:
        variants={k:Path(temp)/(k+'.py') for k in ('narrow','broad')}
        patch=runpy.run_path(str(HERE/'evidence-Codex.py'))['change']
        for k,path in variants.items():path.write_text(patch(V.read_text(),k))
        hashes={k:I['sha'](path) for k,path in variants.items()}
        jobs=[(root,k,i,variants) for k,n in [('K6',4),('KE6',4),('smoke-basket',6)] for i in range(n)]
        with ProcessPoolExecutor(max_workers=4) as pool:
            data=list(pool.map(episode,jobs))
    assert len({(e['cell'],e['task']) for e in data})==14
    totals={k:dict(sum((Counter(e[k]) for e in data),Counter())) for k in ('control','expected','observed','origins')}
    print(json.dumps(totals,indent=2))
    report=dict(control=H['PIN'],arms=hashes,totals=totals,episodes=data)
    (HERE/'evidence-history-Codex.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__': main(Path(sys.argv[1]))
