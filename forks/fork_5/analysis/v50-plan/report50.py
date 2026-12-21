"""Build paired, format-stratified evidence. Preserve diagnostics outside the scored groups."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from shop50 import *
from report49 import first,group_key,total

def output(name,value):
    raw=(json.dumps(value,indent=1,sort_keys=True)+'\n' if not isinstance(value,str) else value).encode()
    if '--record' in sys.argv:(HERE/name).write_bytes(raw)
    assert raw==(HERE/name).read_bytes(),name
def row(a,k,x,y):
    u,v=x['result'],y['result']
    g=group_key(k)
    assert all(u[f]==v[f] for f in ('request','product','price','field','latency','steps_allowed','style','fault','position','first','answer1'))
    assert v['steps']==len(y['tools'])<=v['steps_allowed'] and v['micro']<=48855 and v['contacts']<=2
    assert v['end'] in ('order','decline') and y['tools'][-1][0]==('SubmitOrder' if v['end']=='order' else 'DeclineOrder')
    assert v['actions']==digest(y['tools'])[:20] and v['grade'] in (0,1)
    if a==FINAL:
        if x!=y:
            assert g in ('normal','short','revision') and v['grade']==1 and v['end']=='order'
            assert v['fault'] in ('blank','conflict') and u['answer2']==v['answer2'] and u['contacts']==v['contacts']==2
            assert v['amount']==(1200 if v['price']=='low' else 2200)
            assert x['readings']==y['readings'] and u['calls']==v['calls']
            last=max(i for i,op in enumerate(x['tools'],1) if op[0]=='ShopperMessage')
            assert last in (6,7) and x['tools'][:last]==y['tools'][:last]
            assert v['field']+': '+next(r[2] for r in PRODUCTS+shop.PRODUCTS if r[0]==v['product']) in v['events'][-1]['active']
        assert u['grade']<=v['grade']
    return dict(arm=a,group=g,case=k,product=v['product'],price=v['price'],position=v['position'],style=v['style'],
        fault=v['fault'],limit=v['steps_allowed'],latency=v['latency'],cue=x['cue'],answer=v['answer2'],before=u['grade'],after=v['grade'],
        before_end=u['end'],after_end=v['end'],old_amount=u['amount'],amount=v['amount'],changed=int(x!=y),
        first_model=first(u['models'],v['models']),first_tool=first(x['tools'],y['tools']),steps=v['steps']-u['steps'],
        contacts=v['contacts']-u['contacts'],calls=v['calls']-u['calls'],micro=v['micro']-u['micro'],old_steps=u['steps'],new_steps=v['steps'],
        old_micro=u['micro'],new_micro=v['micro'],old_calls=u['calls'],new_calls=v['calls'],old_contacts=u['contacts'],new_contacts=v['contacts'],
        seconds=round(v['seconds']-u['seconds'],3),control=digest(x),candidate=digest(y))
def paths():
    reference=old.packed('full-ACR.json.xz')
    prior=old.packed('holdout.json.xz')['ACR']
    assert len(reference)==784 and len(prior)==64
    base=packed('base-B.json.xz')
    assert list(sorted(base))==sorted(k for k,_ in designs()) and len(base)==560
    rows=[]
    for a,g in jobs():
        d=packed(g+'-'+a+'.json.xz')
        if g=='orders':
            assert len(d['forward'])==24 and d['reverse']==d['forward'][::-1]
            assert d['mixed']==d['forward'][::2]+d['forward'][1::2]
            assert d['repeat']==d['forward'][4:8]*3+d['forward']
            ctrl=packed('base-'+a+'.json.xz')
            assert all(x['sha256']==digest(ctrl[x['case']]) for group in d.values() for x in group)
            continue
        if g=='prior':
            previous=old.read('visits.json')['ACR']
            current=packed('old-'+FINAL+'.json.xz')
            assert d.keys()==previous.keys()
            for order,rs in d.items():
                assert [v['case'] for v in rs]==[v['case'] for v in previous[order]]
                for u,v in zip(previous[order],rs):
                    k=v['case']
                    assert u['sha256']==digest(reference[k]) and v['sha256']==digest(current[k])
                    assert (u==v)==(reference[k]==current[k])
            continue
        control=reference if g in ('split','pressure','old') else prior if g=='hold' else base
        names=set(control) if g in ('base','hold','old') else {k for k in control if k.startswith(g+'/')}
        assert names==d.keys()
        if a=='B':continue
        for k,r in sorted(d.items()):
            assert control[k].get('text')==r.get('text')
            rows.append(row(a,'transfer/'+k if g=='hold' else k,control[k],r))
    groups=defaultdict(list)
    for r in rows:
        a,g=r['arm'],r['group']
        groups[a,g,'all','all'].append(r)
        for f in ('product','price','position','style','fault','limit','latency'):
            groups[a,g,f,str(r[f])].append(r)
        groups[a,g,'phrase',r['case'].split('/')[1]].append(r)
        groups[a,g,'cross','/'.join(str(r[f]) for f in ('product','position','price','fault','limit','latency'))].append(r)
    slices=[dict(arm=a,group=g,axis=f,value=z,**total(rs),peak_steps=max(r['new_steps'] for r in rs),
        peak_micro=max(r['new_micro'] for r in rs),peak_calls=max(r['new_calls'] for r in rs),max_added_steps=max(r['steps'] for r in rs),
        seconds=round(sum(r['seconds'] for r in rs),2)) for (a,g,f,z),rs in sorted(groups.items())]
    totals=[r for r in slices if r['axis']=='all']
    out={(r['arm'],r['group']):r for r in totals}
    assert [out[FINAL,g]['gained'] for g in ('revision','normal','short','new')]==[16,56,96,0]
    assert all(not x['lost'] for x in totals if x['arm']==FINAL)
    assert [out[a,'new']['lost'] for a in ('S','EFS','EFUTS')]==[20,16,8]
    assert [out[a,'normal']['after'] for a in ('E','F','U','T','EFUT')]==[112,136,128,128,208]
    assert [out[FINAL,g]['steps'] for g in ('revision','normal','short')]==[128,192,192]
    assert [out[FINAL,g]['micro'] for g in ('revision','normal','short')]==[840,1380,2160]
    assert all(not r['contacts'] and not r['calls'] for r in rows if r['arm']==FINAL)
    for name,q in [('paired',rows),('formats',slices),('totals',totals),
                    ('changes',[r for r in rows if r['changed']]),('open',[r for r in rows if r['arm']==FINAL and not r['after'] and r['group'] not in ('renewal','stop')])]:
        output(name+'.csv',table(q))
    return totals
def scope():
    b=old.packed('answers.json.xz')['ACR']
    d=packed('answers.json.xz')
    assert d['turns']==b['turns'] and len(d['turns'])==108
    allrows=[]
    data=packed('scope.json.xz')
    summary=[]
    for g,a,x,y in [('prior',FINAL,b['control'],d['control']),('new',FINAL,data['B'],data[FINAL]),('new','EFUT',data['B'],data['EFUT'])]:
        assert len(x)==len(y)==(1320 if g=='prior' else 4140)
        changed=0
        for u,v in zip(x,y):
            if u==v:continue
            f=v.get('field','fabric')
            assert v['state']=='ordinary' and v['phase']=='retry' and v['view'] in ('regular','many')
            assert v['delivery'] in ('value','reply','answer','raw') and f in ('fabric','color')
            assert v['reading'] in ('blank','fact') and v['form']<(5 if a=='EFUT' else 3)
            assert v['active']==[f+': wool'] and u['active'] in ([],[f+': silk'])
            if g=='prior':assert v['reading']=='blank'
            changed+=1
            allrows.append(dict(panel=g,arm=a,field=f,form=v['form'],text=v['text'],state=v['state'],view=v['view'],
                delivery=v['delivery'],reading=v['reading'],before=u['active'],after=v['active']))
        summary.append(dict(group=g,arm=a,n=len(y),changed=changed,blocked=sum(bool(t.get('blocked')) for t in y)))
    assert [r['changed'] for r in summary]==[12,31,55]
    output('hearing.csv',table(allrows))
    return summary
def authority():
    d=packed('duties.json.xz')
    assert d==old.packed('duties.json.xz')['ACR']
    ref=old.packed('full-ACR.json.xz')
    obs=packed('authority.json.xz')
    assert len(obs)==96 and len(d['grants'])==96 and len(d['states'])==896
    rows=[]
    for k,data in sorted(obs.items()):
        assert digest(ref[k])==data['sha256']
        r=ref[k]['result']
        events=data['events']
        [event]=[v for v in events if v['fn']=='note_seen']
        after=event['after']
        renewal=int(k.split('/')[1])<3
        assert after['held']==renewal and after['cancelled']!=renewal and after['reserve']==int(renewal)
        assert not event['before']['held'] and not event['before']['cancelled']
        assert r['end']=='decline' and r['contacts']==1
        rows.append(dict(case=k,new_permission=renewal,limit=after['limit'],used_before_send_returns=after['used'],
            reserved=after['reserve'],held=after['held'],cancelled=after['cancelled'],active=after['active'],
            duties=after['duties'],events=' '.join(e['fn'] for e in events),steps=r['steps'],end=r['end']))
    output('authority.csv',table(rows))
    return dict(grants=len(d['grants']),states=len(d['states']),held=sum(r['held'] for r in rows),cancelled=sum(r['cancelled'] for r in rows))
if __name__=='__main__':print(scope(),authority(),len(paths()))
