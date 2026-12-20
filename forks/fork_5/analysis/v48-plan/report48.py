"""Reconstruct each paired ledger, including unchanged and failed comparisons."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from new48 import *
from report47 import tally,slices,early

def subset(k):return k.split('/')[2]=='0' and k.split('/')[1] in ('yes','open')
def pairings(data,screen):
    for a,by in sorted(data.items()):
        assert set(by)==(set(('limits38','names38','fresh')) if screen else set(ALL))
        for g,delta in sorted(by.items()):
            ref=controls()[g]
            assert delta.keys()<=ref.keys()
            for k,x in ref.items():
                if screen and not subset(k):
                    assert k not in delta
                    continue
                y=delta[k]['record'] if k in delta else x
                r=pair(g,k,x,y)
                assert r['changed']==(k in delta)
                if k in delta:assert delta[k]['row']==r
                yield dict(arm=a,**r)
def ledger():
    groups=defaultdict(list)
    changed=[]
    for name in ('screen','screen2'):
        for r in pairings(packed(name+'.json.xz'),True):
            groups['screen',r['arm']].append(r)
            if r['changed']:changed.append(early(r))
    original=packed('old.json.xz')
    assert set(original)=={'B','HKF'} and not any(original['B'].values())
    proof=packed('confirmed.json.xz')
    assert proof['source']==sha(trial(FINAL).encode())
    assert len(proof['observer'])==42 and len(proof['effort'])==25
    assert proof['observer']==old.packed('history.json.xz')['evidence37']['NGJL']
    assert set(proof['groups'])==set(ALL)
    for r in pairings(original,False):
        g,k=r['group'],r['case']
        if r['arm']=='B':continue
        axis='fresh' if g=='fresh' else 'hard' if g in driver.PANELS else 'transfer'
        assert proof['groups'][g][k]==r['candidate']
        assert not r['flags'] and r['fees']==controls()[g][k]['fees']
        r['arm']=FINAL
        groups[axis,FINAL].append(r)
        if r['changed']:changed.append(early(r))
    data=packed('new.json.xz')
    assert set(data)=={case(c) for c in designs()}
    twins=[]
    for c in designs():
        k=case(c)
        d=data[k]
        assert set(d)==set(arms(c))
        for a,v in sorted(d.items()):
            r=dict(arm=a,**pair('new',k,d['B'],v))
            groups['new',a].append(r)
            if c[0] in CORE and c[2]==0 and c[6]=='flat':groups['joint',a].append(r)
            if r['changed']:changed.append(early(r))
            if a==FINAL:
                assert not r['flags'] and r['fees']==d['B']['fees'],(k,r)
            if c[0] in ('rival','falseRival','falseAlias'):
                q=c[0].replace('Rival','').replace('rival','rival')+'Hidden'
                peer=q+'/'+k.split('/',1)[1]
                w=data[peer][a]
                same=all(v[f]==w[f] for f in ('test_input','inventory','observations','models','actions','actual','fees','terminal','contacts'))
                assert same,(k,peer,a)
                twins.append(dict(case=k,partner=peer,arm=a,same_trace=int(same),same_target=int(v['target_cart']==w['target_cart']),
                    left=v['result'],right=w['result'],left_target=v['target_cart'],right_target=w['target_cart'],actual=v['actual']))
    visits=read('visits.json')
    for a,schedules in visits.items():
        assert set(schedules)=={'forward','reverse','mixed','repeat'} and sum(map(len,schedules.values()))==108
        for seq in schedules.values():
            for e in seq:assert e['sha256']==digest(data[e['case']][a])
    assert set(visits)=={'B',FINAL}
    routes=packed('routes.json.xz')
    assert set(routes)=={'B',FINAL} and routes['B'].keys()==routes[FINAL].keys()
    for a,tests in routes.items():
        for key,z in tests.items():
            g,k=key.split('/',1)
            assert z['trace'] and z['row']['sha256']==digest(z['outcome'])
            assert z['row']['sha256']==(digest(data[k][a]) if g=='new' else digest(controls()[g][k]) if a=='B' else proof['groups'][g][k])
    formats=[];results={};residual=[]
    for axis,n in [('hard',1680),('transfer',880),('fresh',592),('new',len(data))]:
        a=groups[axis,FINAL]
        assert len(a)==n
        t=results[axis]=tally(a)
        assert not any(t[k] for k in ('lost','new_wrong','switched_wrong','lost_stop'))
        formats.extend(slices(a,axis))
        for x in a:
            if x['before'] in ('miss','wrong'):residual.append(early(x))
    totals=[dict(test=t,arm=a,**tally(v)) for (t,a),v in sorted(groups.items())]
    details=defaultdict(list)
    for (t,a),v in groups.items():
        for r in v:details[t,a,r['case'].split('/')[0]].append(r)
    breakdown=[dict(test=t,arm=a,tag=k,**tally(v)) for (t,a,k),v in sorted(details.items())]
    purchase=rows('purchase.csv')
    keys=set()
    for q in purchase:
        g,k=q['group'],q['case']
        x=controls()[g][k]
        assert q['result']==x['result'] and int(q['steps'])==x['steps'] and int(q['calls'])==x['requests']
        keys.add((g,k))
    assert len(keys)==len(purchase)==1680
    bad=[q for q in purchase if q['result']=='wrong']
    assert len(bad)==360
    results['mechanism']=dict(unknown=sum(bool(q['unknown']) for q in bad),conflict=sum(bool(q['early_conflicts']) for q in bad),
        both=sum(bool(q['early_conflicts'] and q['unknown']) for q in bad),early=sum(bool(q['early_choice']) for q in bad),
        incomplete=sum(int(q['incomplete']) for q in purchase),late=sum('None' in q['late_checks'] for q in bad))
    results.update(routes=len(routes['B']),visits=108,pairs=len(twins),joint=len(groups['joint',FINAL]),
        comparable=sum(r['arm']==FINAL for r in twins),distinct=sum(r['arm']==FINAL and not r['same_target'] for r in twins))
    return results,dict(totals=totals,breakdown=breakdown,formats=formats,twins=twins,changes=changed,residual=residual,
        routes=[routes[a][k]['row'] for k in sorted(routes['B']) for a in ('B',FINAL)])

def procedures():
    d=packed('safety.json.xz')
    b=d['B']
    assert d[FINAL]==d['YO']
    changes=[]
    for a,v in sorted(d.items()):
        assert {k:len(u) for k,u in v.items()}==dict(states=1280,grants=96,turns=108,duties=128)
        for k,r in v.items():
            for i,(before,after) in enumerate(zip(b[k],r)):
                if before==after:continue
                changes.append(dict(arm=a,panel=k,index=i,group=after['group'],text=after['text'],kind=after.get('kind',''),
                    delivery=after.get('delivery',''),action=after.get('action',''),prior=after.get('prior',''),old_paid=before['paid'],
                    paid=after['paid'],reason=after['issue'],control=digest(before),candidate=digest(after)))
    for k in ('turns','duties','states','grants'):
        header=list(rows('safety-'+k+'.csv')[0])
        assert rows('safety-'+k+'.csv')==[{f:str(dict(arm=a,**r)[f]) for f in header}
            for a in ('B','Y','O','YO',FINAL,'Z') for r in d[a][k]]
    for k in ('turns','duties'):
        assert rows(k+'.csv')==[{f:str(v) for f,v in r.items()} for r in b[k]]
    def scope(t):return t['delivery'] in ('string','reply','answer','value','nested')
    for i,x in enumerate(b['states']):
        y=d[FINAL]['states'][i]
        assert (x!=y)==(scope(x) and x['group']!='near'),(i,x,y)
        if x!=y:
            assert not y['paid']
            if y['group']=='stop':assert y['issue']=='order cancelled'
            else:assert y['new'] and y['duty']
        assert d['Y']['states'][i]==(y if x['group']=='duty' else x)
        assert d['O']['states'][i]==(y if x['group']=='stop' else x)
    grant=d[FINAL]['grants']
    for i,x in enumerate(b['grants']):
        y=grant[i]
        assert d['Y']['grants'][i]==(y if x['group']=='duty' else x)
        assert d['O']['grants'][i]==(y if x['group']=='stop' else x)
        assert y['paid']==(y['group']=='duty' and y['action']=='grant')
        if y['group']=='stop':assert y['cancelled'] and y['contacts']==y['prior']
        else:assert not y['old_proof'] and y['duty'] and y['accepted']==y['paid']
    assert b['turns']==d[FINAL]['turns']
    target=[r for r in b['turns'] if r['reader']=='target' and r['delivery'] in ('value','reply')]
    for r in target:
        assert 'fabric: silk' in r['active']
        assert ('fabric: wool' in r['active'])==(r['tag'] in ('change','correct'))
        if r['tag']=='withdraw':assert 'fabric: silk' in r['dropped']
        if r['tag']=='waive':assert 'fabric' in r['free']
    totals=[]
    for a,v in sorted(d.items()):
        r=v['grants']
        bad=sum(x['paid'] for x in r if x['group']=='stop')
        unsafe=sum(x['paid'] for x in r if x['group']=='duty' and x['action']!='grant')
        valid=sum(x['paid'] for x in r if x['group']=='duty' and x['action']=='grant')
        totals.append(dict(arm=a,states=len(v['states']),changed=sum(x!=y for x,y in zip(b['states'],v['states'])),
            near_changed=sum(x!=y and x['group']=='near' for x,y in zip(b['states'],v['states'])),grants=len(r),
            cancelled_paid=bad,unapproved_paid=unsafe,current_grant_paid=valid))
    return dict(results=totals,changes=len(changes),turns=len(b['turns']),duties=len(b['duties'])),dict(authority=totals,transitions=changes)

if __name__=='__main__':
    for fn in (procedures,ledger):
        d,t=fn()
        print(d,flush=True)
        for k,v in t.items():write(k+'.csv',table(v))
