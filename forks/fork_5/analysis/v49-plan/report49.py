"""Verify every shopper path, distinguish final authorization from merchandise outcomes."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from shop49 import *
def output(name,value):
    raw=(json.dumps(value,indent=1,sort_keys=True)+'\n' if not isinstance(value,str) else value).encode()
    if '--record' in sys.argv:(HERE/name).write_bytes(raw)
    assert raw==(HERE/name).read_bytes(),name
def group_key(k):
    group,j,*_=k.split('/')
    return ('renewal' if int(j)<3 else 'stop' if int(j)<6 else 'near') if group=='permission' else group
def first(x,y):
    return next((i+1 for i,(l,r) in enumerate(itertools.zip_longest(x,y)) if l!=r),0)
def row(a,k,x,y):
    u,v=x['result'],y['result']
    assert all(u[f]==v[f] for f in ('request','product','price','field','latency','steps_allowed','style','fault','position','first','answer1'))
    assert v['steps']==len(y['tools'])<=v['steps_allowed'] and v['micro']<=48855 and v['contacts']<=2
    assert v['end'] in ('order','decline') and y['tools'][-1][0]==('SubmitOrder' if v['end']=='order' else 'DeclineOrder')
    assert v['actions']==digest(y['tools'])[:20] and v['grade'] in (0,1)
    if a==FINAL:
        if group_key(k) in ('stop','renewal'):
            assert v['end']=='decline' and v['contacts']==1 and x['cue']==ast.literal_eval(v['answer1'])['value']
        elif x!=y:
            assert group_key(k)=='revision' and u['grade']==0 and v['grade']==1
            assert v['fault']=='conflict' and u['answer2']==v['answer2'] and u['contacts']==v['contacts']==2
            assert v['amount']==(1200 if v['price']=='low' else 2200)
            assert v['steps']<=u['steps']+2
    return dict(arm=a,group=group_key(k),case=k,product=v['product'],price=v['price'],position=v['position'],style=v['style'],
        fault=v['fault'],limit=v['steps_allowed'],latency=v['latency'],cue=x['cue'],answer=v['answer2'],before=u['grade'],after=v['grade'],
        before_end=u['end'],after_end=v['end'],old_amount=u['amount'],amount=v['amount'],changed=int(x!=y),
        first_model=first(u['models'],v['models']),first_tool=first(x['tools'],y['tools']),steps=v['steps']-u['steps'],
        contacts=v['contacts']-u['contacts'],calls=v['calls']-u['calls'],micro=v['micro']-u['micro'],control=digest(x),candidate=digest(y))
def total(rs):
    return dict(n=len(rs),before=sum(r['before'] for r in rs),after=sum(r['after'] for r in rs),
        gained=sum(r['before']<r['after'] for r in rs),lost=sum(r['before']>r['after'] for r in rs),
        orders_before=sum(r['before_end']=='order' for r in rs),orders_after=sum(r['after_end']=='order' for r in rs),
        **{f:sum(r[f] for r in rs) for f in ('changed','steps','contacts','calls','micro')})
def study():
    data=packed('shop.json.xz')
    active=packed('full-'+FINAL+'.json.xz')
    assert len(active)==784 and active.keys()=={key(c) for c in cases()}
    allrows=[]
    for group,arms in sorted(data.items()):
        keys={k for k in active if k.split('/')[0]==group}
        arms[FINAL]={k:active[k] for k in keys}
        expect={'permission':'AC','revision':'R'}.get(group,'B')
        assert arms[FINAL]==arms[expect],group
        for a,b in sorted(arms.items()):
            assert b.keys()==keys
            allrows.extend(row(a,k,arms['B'][k],b[k]) for k in sorted(keys))
    hold=packed('holdout.json.xz')
    assert len(hold['B'])==64 and hold['B']==hold[FINAL]
    for a,d in sorted(hold.items()):
        assert d.keys()==hold['B'].keys()
        for k,r in sorted(d.items()):
            assert r['text']==hold['B'][k]['text']
            allrows.append(row(a,'transfer/'+k,hold['B'][k],r))
    groups=defaultdict(list)
    for r in allrows:
        groups[r['arm'],r['group'],'all','all'].append(r)
        for f in ('product','price','position','style','fault','limit','latency','cue'):
            groups[r['arm'],r['group'],f,str(r[f])].append(r)
        groups[r['arm'],r['group'],'cross','/'.join(str(r[f]) for f in ('product','position','price','fault','limit','latency'))].append(r)
    slices=[dict(arm=a,group=g,axis=f,value=z,**total(rs)) for (a,g,f,z),rs in sorted(groups.items())]
    totals=[r for r in slices if r['axis']=='all']
    out={(r['arm'],r['group']):r for r in totals}
    assert out[FINAL,'revision']['gained']==32 and not out[FINAL,'revision']['lost']
    assert out['S','cross']['lost']==16 and out['ACSR','cross']['after']==32
    assert out['ACSR','transfer']['lost']==24 and out['ACSR','transfer']['gained']==8
    assert all(not x['lost'] for x in totals if x['arm']==FINAL and x['group'] not in ('renewal','stop'))
    for name,q in [('paired',allrows),('formats',slices),('totals',totals),
                    ('changes',[r for r in allrows if r['changed']]),('open',[r for r in allrows if r['arm']==FINAL and not r['after'] and r['group'] not in ('renewal','stop')])]:
        output(name+'.csv',table(q))
    return totals
def permissions():
    raw=packed('duties.json.xz')
    assert raw['AC']==raw[FINAL]==raw['ACSR']==raw['ACS']
    totals=[]
    b=raw['B']
    for a,d in sorted(raw.items()):
        assert len(d['states'])==896 and len(d['grants'])==96
        for x,y in zip(b['states'],d['states']):
            if a==FINAL:
                assert (x!=y)==(x['group']!='near' and x['delivery'] in ('string','reply','answer','value','nested'))
                assert y==raw['C' if x['group']=='stop' else 'A']['states'][d['states'].index(y)]
        grants=d['grants']
        bad=sum(x['paid'] for x in grants if x['group']=='stop')
        missing=sum(x['paid'] for x in grants if x['group']=='duty' and x['action']!='grant')
        valid=sum(x['paid'] for x in grants if x['group']=='duty' and x['action']=='grant')
        if a==FINAL:
            assert (bad,missing,valid)==(0,0,6)
            for x in grants:
                if x['group']=='stop':assert x['cancelled'] and not x['paid']
                else:assert not x['old_proof'] and x['duty'] and x['accepted']==x['paid']
        totals.append(dict(arm=a,changed=sum(x!=y for x,y in zip(b['states'],d['states'])),
            near_changed=sum(x!=y and x['group']=='near' for x,y in zip(b['states'],d['states'])),
            cancelled_paid=bad,unapproved_paid=missing,current_grant_paid=valid))
    output('authority.csv',table(totals))
    for k in ('states','grants'):
        output(k+'.csv',table([dict(arm=a,**row) for a,d in sorted(raw.items()) for row in d[k]]))
    return totals
def answers():
    raw=packed('answers.json.xz')
    oldrows=old.packed('safety.json.xz')[rel.FINAL]['turns']
    totals=[]
    for a,d in sorted(raw.items()):
        assert d['turns']==[dict(**r,effective=[s for s in r['active'] if s not in r['dropped']]) for r in oldrows]
        controls=d['control']
        assert len(controls)==1320
        diff=[]
        for x,y in zip(raw['B']['control'],controls):
            if x==y:continue
            assert y['active']==['fabric: wool'] and x['active']==['fabric: silk']
            assert y['reading']=='fact' and y['delivery'] in ('raw','value','answer','reply')
            assert y['state']=='ordinary' and y['view'] in ('regular','many') and y['phase']=='retry' and y['form']<3
            diff.append(y)
        totals.append(dict(arm=a,n=len(controls),changed=len(diff),turns=len(d['turns'])))
    assert raw[FINAL]==raw['R']==raw['ACSR']
    assert len(raw[FINAL]['turns'])==108 and [r['changed'] for r in totals if r['arm']==FINAL]==[14]
    output('answers.csv',table([dict(arm=a,**r) for a in ('B',FINAL) for r in raw[a]['control']]))
    output('turns.csv',table(raw['B']['turns']))
    return totals
def measure():
    return dict(shop=study(),authority=permissions(),answers=answers())
if __name__=='__main__':print(measure()['answers'])
