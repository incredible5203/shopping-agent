"""Reconstruct the physical v48 basket population and test replaying earlier exclusions."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from report49 import *
from market48 import controls,driver,digest,pair
@lru_cache(None)
def population():
    previous=controls()
    delta=old.packed('old.json.xz')['HKF']
    hashes=old.packed('confirmed.json.xz')
    assert hashes['source']==rel.SHA
    baskets={}
    for g,rs in previous.items():
        d={k:delta[g][k]['record'] if k in delta[g] else x for k,x in rs.items()}
        assert {k:digest(x) for k,x in d.items()}==hashes['groups'][g]
        baskets[g]=d
    baskets['new']={k:x[rel.FINAL] for k,x in old.packed('new.json.xz').items()}
    baskets['short']=old.packed('short.json.xz')[rel.FINAL]
    return baskets
def catalog():
    trace={(r['group'],r['case']):r for r in old.rows('purchase.csv')}
    assert len(trace)==1680
    data=[]
    for g,rs in population().items():
        panel='hard' if g in driver.PANELS else g if g in ('fresh','new','short') else 'transfer'
        for k,r in sorted(rs.items()):
            prefix,mode,f,n,shape,policy,*extra=k.split('/')
            t=trace.get((g,k),{})
            if panel=='hard':
                assert t['result']==r['result'] and t['steps']==str(r['steps']) and t['terminal']==r['terminal'][0]
            assert r['steps']<=r['limit'] and r['paid']<=48855
            data.append(dict(suite=panel,group=g,case=k,mechanism=prefix,mode=mode,family=f,depth=n,lines=shape,policy=policy,
                result=r['result'],actual=r['actual'],target=r['target_cart'],terminal=r['terminal'][0],paid=r['paid'],messages=len(r['contacts']),
                steps=r['steps'],calls=r['requests'],fees=r['fees'],unproven=int(r['unproven_payment']),
                prior_unknown=t.get('unknown',''),prior_conflict=t.get('early_conflicts',''),late=t.get('late_checks',''),digest=digest(r)))
    assert len(data)==3912
    grouped=defaultdict(list)
    for r in data:
        grouped[r['suite'],'all','all'].append(r)
        for key in ('lines','mode','family','mechanism','depth','policy'):
            grouped[r['suite'],key,r[key]].append(r)
    result=[]
    for (p,a,v),rs in sorted(grouped.items()):
        counts=Counter(r['result'] for r in rs)
        result.append(dict(suite=p,axis=a,value=v,n=len(rs),**{s:counts[s] for s in ('correct','wrong','held','miss')},
            unproven=sum(r['unproven'] for r in rs),unknown_wrong=sum(r['result']=='wrong' and bool(r['prior_unknown']) for r in rs),
            conflict_wrong=sum(r['result']=='wrong' and bool(r['prior_conflict']) for r in rs),calls=sum(r['calls'] for r in rs)))
    for r in result:
        if r['suite']=='short' or r['axis'] not in ('all','lines'):continue
        prior,=[s for s in old.rows('formats.csv') if all(s[k]==r[k] for k in ('suite','axis','value'))]
        assert all(int(prior[k])==r[k] for k in ('n','wrong','held','miss','correct','unproven'))
    output('catalog.csv',table(data))
    output('catalog-groups.csv',table(result))
    return [r for r in result if r['axis']=='all']
def probes():
    raw=packed('exclusions.json.xz')
    assert raw['control']==rel.SHA and raw['rows'].keys()==set(driver.PANELS)
    data=[]
    for g,rows in sorted(raw['rows'].items()):
        for k,d in sorted(rows.items()):
            x=population()[g][k]
            assert d['record']['events'] and set(d)=={'record','repeat','remember'}
            for policy,r in sorted(d.items()):
                y=r.get('record',x)
                if policy=='record':assert x==y
                q=r['comparison']
                assert json.loads(json.dumps(pair(g,k,x,y)))==q
                events=r['events']
                data.append(dict(policy=policy,group=g,case=k,lines=k.split('/')[4],before=x['result'],after=y['result'],
                    first_id=events[0]['id'],first_probe=events[0]['probe'],first_step=events[0]['step'],ordinary=str(events[0]['ordinary']),
                    repeated=str(events[0]['repeated']),same=int(events[0]['same']),messages=events[0]['messages'],ranked=events[0]['ranked'],
                    uses=sum(e['changed'] for e in events),changed=int(q['changed']),actual=y['actual'],target=y['target_cart'],
                    risk=' '.join(q['flags']),unproven=q['unproven'],calls=q['calls'],steps=q['steps'],control=q['control'],candidate=q['candidate']))
    totals=[]
    for mode in ('record','repeat','remember'):
        rs=[x for x in data if x['policy']==mode]
        totals.append(dict(policy=mode,n=len(rs),used=sum(bool(x['uses']) for x in rs),changed=sum(x['changed'] for x in rs),
            gained=sum(x['after']=='correct' and x['before']!='correct' for x in rs),lost=sum(x['before']=='correct' and x['after']!='correct' for x in rs),
            wrong=sum(x['after']=='wrong' for x in rs),miss=sum(x['after']=='miss' for x in rs),risks=sum(bool(x['risk']) for x in rs),
            calls=sum(x['calls'] for x in rs),steps=sum(x['steps'] for x in rs)))
    output('exclusions.csv',table(data))
    output('interventions.csv',table(totals))
    return totals
if __name__=='__main__':
    print(catalog(),flush=True)
    print(probes(),flush=True)
