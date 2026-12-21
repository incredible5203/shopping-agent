"""Tie the three replacement tests to exact v49 rows, including unchanged decisions."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from report50 import *
from market48 import controls,driver,pair
def catalog():
    rows=old.rows('catalog.csv')
    previous=old.packed('exclusions.json.xz')['rows']
    assert len(rows)==3912
    raw=packed('alternatives.json.xz')
    assert raw['control']==rel.SHA and raw['rows'].keys()==set(driver.PANELS)
    data=[]
    for g,cases in sorted(raw['rows'].items()):
        assert cases.keys()==previous[g].keys()
        for k,d in sorted(cases.items()):
            x=controls()[g][k]
            assert d['record']['events'] and set(d)=={'record','one','all','closed'}
            for policy,r in sorted(d.items()):
                y=r.get('record',x)
                if policy=='record':assert x==y
                q=r['comparison']
                assert json.loads(json.dumps(pair(g,k,x,y)))==q
                events=r['events']
                e=events[0]
                assert e['identifier']==previous[g][k]['record']['events'][0]['id'] and e['same']
                options=e['support']
                have=[any(v is False for p,v in opts.values()) for opts in options.values()]
                unknown=[any(v is None for p,v in opts.values()) for opts in options.values()]
                data.append(dict(policy=policy,group=g,case=k,lines=k.split('/')[4],before=x['result'],after=y['result'],
                    first_id=e['identifier'],first_owner=e['owner'],first_step=e['step'],remaining=e['remaining'],
                    supported=sum(have),unknown=sum(unknown),attempts=len(events),retried=sum(bool(e['tried']) for e in events),
                    uses=sum(bool(e['changed']) for e in events),changed=int(q['changed']),actual=y['actual'],target=y['target_cart'],
                    risk=' '.join(q['flags']),unproven=q['unproven'],calls=q['calls'],steps=q['steps'],control=q['control'],candidate=q['candidate']))
    totals=[]
    for mode,lines in itertools.product(('record','one','all','closed'),('any','one','pair')):
        rs=[x for x in data if x['policy']==mode and (lines=='any' or x['lines']==lines)]
        totals.append(dict(policy=mode,lines=lines,n=len(rs),used=sum(bool(x['uses']) for x in rs),changed=sum(x['changed'] for x in rs),
            gained=sum(x['after']=='correct' and x['before']!='correct' for x in rs),lost=sum(x['before']=='correct' and x['after']!='correct' for x in rs),
            wrong=sum(x['after']=='wrong' for x in rs),miss=sum(x['after']=='miss' for x in rs),risks=sum(bool(x['risk']) for x in rs),
            different_wrong=sum(x['after']==x['before']=='wrong' and x['actual']!=controls()[x['group']][x['case']]['actual'] for x in rs),
            retried=sum(bool(x['retried']) for x in rs),calls=sum(x['calls'] for x in rs),steps=sum(x['steps'] for x in rs)))
    assert len(data)==248*4
    assert all(r['supported']==(1 if r['lines']=='one' else 2) and r['unknown']==1 for r in data if r['policy']=='record')
    assert [(r['used'],r['gained'],r['different_wrong'],r['miss'],r['calls']) for r in totals if r['lines']=='any']==[
        (0,0,0,32,0),(248,34,46,156,2006),(248,34,46,156,2006),(0,0,0,32,0)]
    output('alternatives.csv',table(data))
    output('interventions.csv',table(totals))
    # Cross format counts, irrespective of the diagnostic selection.
    grouped=defaultdict(list)
    for r in rows:
        for a,b in [('all','all'),('lines',r['lines']),('mode',r['mode']),('cause',r['mechanism']),
                ('format','/'.join(r[t] for t in ('group','mode','depth','lines','policy')))]:
            grouped[r['suite'],a,b].append(r)
    counts=[]
    for (p,a,b),rs in sorted(grouped.items()):
        c=Counter(x['result'] for x in rs)
        counts.append(dict(panel=p,axis=a,value=b,n=len(rs),correct=c['correct'],wrong=c['wrong'],held=c['held'],miss=c['miss'],
            incomplete=sum(int(x['unproven']) for x in rs),unknown_wrong=sum(bool(x['prior_unknown']) and x['result']=='wrong' for x in rs),
            early_conflict_wrong=sum(bool(x['prior_conflict']) and x['result']=='wrong' for x in rs)))
    output('catalog.csv',table(counts))
    return dict(panels=[r for r in counts if r['axis']=='all'],diagnostics=totals)
if __name__=='__main__':print(catalog())
