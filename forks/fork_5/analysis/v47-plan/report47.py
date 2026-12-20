"""Regenerate the per-format and paired outcome ledger without altering any archived expectations."""
from pathlib import Path
import json,csv,lzma,sys,io,hashlib
from collections import Counter,defaultdict
HERE=Path(__file__).resolve().parent
def read(name):return json.loads((HERE/name).read_bytes())
def packed(name):return json.loads(lzma.decompress((HERE/(name+'.json.xz')).read_bytes()))
def sha(v):return hashlib.sha256(v).hexdigest()
def digest(r):return sha(json.dumps(r,sort_keys=True).encode())
def table(rs):
    f=io.StringIO()
    out=csv.DictWriter(f,fieldnames=rs[0].keys(),lineterminator='\n')
    out.writeheader()
    out.writerows(rs)
    return f.getvalue()
def tally(rows):
    x=Counter(r['before'] for r in rows)
    y=Counter(r['after'] for r in rows)
    return dict(n=len(rows),changed=sum(r['changed'] for r in rows),
        **{v+k:d[k] for k in ('correct','wrong','held','miss') for v,d in (('old_',x),('',y))},
        gains=sum(r['before']!='correct' and r['after']=='correct' for r in rows),
        lost=sum(r['before']=='correct' and r['after']!='correct' for r in rows),
        lost_stop=sum(r['before']=='held' and r['after']!='held' for r in rows),
        new_wrong=sum(r['before']!='wrong' and r['after']=='wrong' for r in rows),
        switched_wrong=sum(r['after']=='wrong' and r['before']=='wrong' and r['old']!=r['new'] for r in rows),
        **{k:sum(r[k] for r in rows) for k in ('steps','calls','cost','messages','bad_contact','bad_edit','unproven')})
def slices(rows,axis):
    by=defaultdict(list)
    for r in rows:
        k=r['case'].split('/')
        for i,j in dict(all='all',group=r['group'],situation=k[0],mode=k[1],family=k[2],reserve=k[3],lines=k[4],
                        policy=k[5],pages=k[6] if axis=='new' else 'see group',cross='/'.join([r['group'],k[0],k[1],k[3],k[4]])).items():
            by[i,str(j)].append(r)
    return [dict(suite=axis,axis=i,value=j,**tally(chunk)) for (i,j),chunk in sorted(by.items())]
def early(r):
    return dict(suite=r['group'],case=r['case'],arm=r['arm'],before=r['before'],after=r['after'],first=r['first'],
        before_cart=r['old'],after_cart=r['new'],changed=r['changed'],flags=' '.join(r['flags']),steps=r['steps'],
        calls=r['calls'],cost=r['cost'],contacts=r['messages'],bad_edit=int(r['bad_edit']),bad_contact=int(r['bad_contact']),
        unproven=int(r['unproven']),control=r['control'],candidate=r['candidate'])
def package():
    base=packed('market')
    chosen=packed('chosen')['NGJ']
    arms=packed('matrix')
    assert set(base)=={'B','NZH'} and base['B'].keys()==chosen.keys()
    assert len(chosen)==8 and sum(map(len,chosen.values()))==2560
    hard=[];transfer=[];before=[]
    for g,d in chosen.items():
        assert d.keys()==base['B'][g].keys()
        for k,r in d.items():
            b=base['B'][g][k]
            assert not b['changed'] and b['control']==b['candidate']==r['control']
            assert not r['flags'] and not (r['after']=='wrong' and r['changed'])
            assert r['fees']==b['fees']
            if g.endswith('38'):
                before.append(b)
                hard.append(r)
            else:transfer.append(r)
            if r['changed']:
                assert g in ('names38','limits38') and k.split('/')[0] in ('tie','tied','decimal','only')
                assert r==arms['NGJ'][g+'/'+k]
    assert len(hard)==1680 and len(transfer)==880 and not any(r['changed'] for r in transfer)
    assert Counter((r['before'],r['after']) for r in hard if r['changed'])=={('wrong','correct'):56,('miss','correct'):8,('miss','held'):16}
    summary=[dict(test='hard',arm='B',**tally(before)),dict(test='hard',arm='NGJ',**tally(hard)),
             dict(test='transfer',arm='NGJ',**tally(transfer))]
    for a,d in arms.items():
        summary.append(dict(test='matrix',arm=a,**tally(list(d.values()))))
    assert all(arms['B'].keys()==arms[a].keys() for a in ('X','N','G','J','NG','NJ','GJ','NGJ'))
    assert tally(list(arms['U'].values()))['lost']==24
    changes=[early(dict(r,arm='NGJ')) for r in hard if r['changed']]
    rows=packed('fresh')
    from market47 import pair
    from fresh47 import case,designs,which
    design={case(c):c for c in designs()}
    assert set(rows)==set(design)
    paired=defaultdict(list)
    twins=[]
    for k,d in rows.items():
        assert set(d)==set(which(design[k]))
        b=d['B']
        for a,v in d.items():
            r=pair('new',k,b,v)
            assert not (v['declined'] and v['actual'])
            paired[a].append(r)
            if r['changed']:changes.append(early(dict(r,arm=a)))
        tag=k.split('/')[0]
        if tag in ('firstBad','alias','zeroUnknown','equal'):
            other={'firstBad':'firstHidden','alias':'aliasHidden','zeroUnknown':'zeroHidden','equal':'equalHidden'}[tag]
            twin=rows[other+'/'+k.split('/',1)[1]]
            for a in d.keys() & twin.keys():
                v,w=d[a],twin[a]
                same=all(v[f]==w[f] for f in ('test_input','inventory','observations','models','actions','actual','fees','terminal','contacts'))
                assert same,(k,a)
                twins.append(dict(case=k,partner=other,arm=a,same_trace=int(same),same_target=int(v['target_cart']==w['target_cart']),
                    left=v['result'],right=w['result'],left_target=v['target_cart'],right_target=w['target_cart'],actual=v['actual']))
    for a,items in sorted(paired.items()):
        summary.append(dict(test='new',arm=a,**tally(items)))
    new=paired['NGJ']
    delta=slices(hard,'hard')+slices(transfer,'transfer')+slices(new,'new')
    groups=defaultdict(list)
    for a,d in paired.items():
        for r in d:groups[a,r['case'].split('/')[0]].append(r)
    breakdown=[dict(arm=a,tag=t,**tally(v)) for (a,t),v in sorted(groups.items())]
    visits=read('visits.json')
    for a,schedules in visits.items():
        assert set(schedules)=={'forward','reverse','mixed','repeat'}
        assert sum(map(len,schedules.values()))==100
        for seq in schedules.values():
            for e in seq:assert e['sha256']==digest(rows[e['case']][a])
    routes=packed('routes')
    for a in routes:
        for i,v in routes[a].items():
            g,k=i.split('/',1)
            assert v['row']['sha256']==digest(v['outcome'])==chosen[g][k]['control' if a=='B' else 'candidate']
    assert len(routes['B'])==len(routes['NGJ'])
    diff=Counter(r['case'].split('/')[0] for r in hard if r['after']=='wrong')
    status=dict(hard=tally(hard),transfer=tally(transfer),new=tally(new),residuals=diff,
                flags=Counter(flag for r in new for flag in r['flags']),routes=len(routes['B']),twins=len(twins),
                visits=100,full_runs=sum(map(len,rows.values())),matrix=sum(map(len,arms.values())))
    return status,dict(totals=summary,formats=delta,changes=changes,breakdown=breakdown,twins=sorted(twins,key=lambda r:(r['case'],r['arm'])))
if __name__=='__main__':
    sys.path.insert(0,str(HERE))
    status,tables=package()
    for name,d in tables.items():
        p=HERE/(name+'.csv')
        if '--record' in sys.argv:p.write_text(table(d))
        assert p.read_text()==table(d)
    print(json.dumps(status,sort_keys=True,indent=1))
