"""Reproduce the v19 decision, including counterexamples to the three failed approaches."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from measure19 import *
import proof19
FINAL=proof19.SELECTED
FULL=('QPNSLOEG','QPSLOEG','QPSLVEG',FINAL)
PROBES={
 'probe':('v18','B','L','LE','N','NE','NSLODE','O','OE','P','Q','QP','QPNSLOE','QPSLODE','QPSLOE',
          'QPSLVDE','S','SE','V','VE',*FULL),
 'seller':('v18','G','GR','R','T',*FULL),
 'fresh19':('v18','O','OE','V','VE',*FULL),
 'edge':('v18','NE',*FULL),
 'newcases':('v18','G','GR','QPNSLOE','R','T',*FULL),
 'last':('v18',FULL[2],FINAL),'proof':('v18',FULL[2],FINAL),'history':('G',*FULL),
 'blind':('v18',*FULL),'more':('G','T',*FULL)}
for group in (*lab.RETAINED,'compare'):
    PROBES.setdefault(group,FULL)
EXPECTED={a+'-'+name for name,arms in PROBES.items() for a in arms}

def compare_history(arm):
    before=lab.saved('history')
    after=saved(arm+'-history')
    detail={}
    if arm!=FINAL:
        for group in ('panel/told','panel/both'):
            a,b=before[group],after[group]
            assert a.keys()==b.keys()
            changed={k:[a[k]['result'],b[k]['result']] for k in a if a[k]!=b[k]}
            assert len(changed)==188
            assert sum(x==['correct_order','false_decline'] for x in changed.values())==(94 if group=='panel/told' else 0)
            detail[group]=changed
            after[group]=a
        a,b=(d['crossed']['advice'] for d in (before,after))
        assert [k for k in a if a[k]!=b[k]]==['empty-told']
        assert a['empty-told']['outcome']=='pay' and b['empty-told']['outcome']=='leave'
        detail['empty-told']=['pay','leave']
        b['empty-told']=a['empty-told']
    history=verify15.earlier(after)
    assert history==read('../v18/behavior.json')['history']
    return dict(other_checks=history,changes=detail)

def retained(arm):
    after=lambda k:saved(arm+'-'+k)
    for k in ('stress','holdout','edges','fresh','more'):
        assert lab.saved(k)==after(k),(arm,k)
    old,new=lab.saved('controls'),after('controls')
    for records in (old,new):
        for v in records.values():
            for e in v['events']:e.pop('line',None)
    assert len(new)==27 and old==new
    old,new=lab.saved('paths'),after('paths')
    affected=sorted(k for k in old if old[k]!=new[k])
    assert old.keys()==new.keys() and affected==(['absent','amount','brand','orders'] if arm==FULL[0] else ['brand'])
    assert new['brand']==after('contexts')['brand']
    paths={k:stats(old[k],new[k],k) for k in affected}
    old,new=lab.saved('stores'),after('stores')
    detail={}
    for lane in (() if arm==FINAL else ('price','fixed')):
        for name in ('told','reply'):
            a,b=(r['entered'][lane].pop(name) for r in (old,new))
            assert a['outcome']=='pay' and b['outcome']=='leave' and a['cart']==b['cart']
            assert a['products']==b['products'] and all('seller' not in row for row in a['products'])
            assert len(a['contacts'])==1 and not b['contacts']
            detail[lane+'/'+name]=[a['outcome'],b['outcome']]
    assert old==new
    history=compare_history(arm)
    checks=after('compare')
    assert checks['sha256']==sha(variant(arm).encode()) and checks['control']==pin()
    assert checks['trial']==arm and checks['reachable']==1130 and not checks['new_matches']
    peers=read('../v18/audit.json')
    hashes=sorted({r['sha256'] for r in peers['comparisons']})
    assert checks['peers']==len(hashes)==peers['peers'] and checks['inventory']==sha(encode(hashes).encode())
    changed=['CartFit.answer_fit','CartFit.stated_fit','CartFit.states_needs','Interview.send']
    if arm!=FINAL:changed.append('CartGate.late_match')
    assert checks['changed']==sorted(changed)
    return dict(history=history,controls=27,stress=2612,checks=checks,paths=paths,older_stores=detail)

def check_pairs():
    results={}
    for arm in ('v18',*FULL):
        results[arm],table=ledger(arm)
    counts={a:totals(v) for a,v in results.items()}
    for a,c,w,m in (('v18',1017,42,211),(FULL[0],1120,17,133),(FULL[1],1097,1,172),(FULL[2],1101,1,168),(FINAL,1097,5,168)):
        r=counts[a]
        assert (r['cases'],r['correct'],r['wrong'],r['missed'])==(1270,c,w,m)
        assert r['correct']==r['purchases']+r['necessary']
    assert counts[FULL[0]]['new_wrong']==16 and counts[FULL[0]]['loss']==17
    assert results[FULL[1]]['confirmation19']['loss']==['Y/or-first']
    assert counts[FINAL]['new_wrong']==counts[FINAL]['loss']==0
    assert results[FINAL]['provenance']['wrong']==['Z/nested']
    for name in ('owner_advice','owner_direct'):
        assert results[FINAL][name]['wrong']==['origin/absent','seller/absent']
    assert counts[FINAL]['extra_cart']==18 and counts[FINAL]['cleanup']==counts['v18']['cleanup']==4
    assert max(r['max_paid'] for r in results[FINAL].values())==9000
    changes=Counter()
    for group,old,rows in pairs(FINAL):
        for key,before in old.items():
            after=rows[key]
            def state(x):return 'correct' if x['correct'] else 'wrong' if x['actual'] else 'missed'
            changes[state(before)+'-'+state(after)]+=1
            if before['cart']!=after['cart'] and not after['actual']:changes['different-unpaid-cart']+=1
    assert (changes['wrong-correct'],changes['wrong-missed'],changes['missed-correct'])==(33,4,47)
    assert not changes['correct-missed'] and not changes['correct-wrong']
    original={a:totals(ledger(a,PAIRED[6:])[0]) for a in ('v18',FINAL)}
    assert [original[a]['cases'] for a in original]==[935,935] and original[FINAL]['correct']==800
    return dict(results=results,totals=counts,original=original,transitions=dict(changes)),table

def summary():
    deps=saved('dependencies')
    assert deps==normalize(inventory()) and deps['control']==pin()
    assert len(deps['functions'])==1129 and len(deps['fields'])==520
    assert [len(deps['functions'][k]['callers']) for k in ('CartGate.basket_issue','Loom.reconsider_edit',
         'Interview.send','CartFit.stated_fit','CartFit.states_needs','CartGate.late_match')]==[4,1,2,8,10,2]
    files={p.name[:-8] for p in HERE.glob('*.json.xz')}
    assert files==EXPECTED|{'dependencies'},files^EXPECTED^{'dependencies'}
    stages={}
    for arm in sorted(set().union(*PROBES.values())):
        code=variant(arm).encode()
        assert len(code)<900000
        compile(code,'<trial>','exec')
        stages[arm]=dict(bytes=len(code),sha256=sha(code))
    assert stages['v18']['sha256']==SHA and variant('v18').encode()==SOURCE
    assert stages[FINAL]==dict(bytes=896586,sha256='b168f7e298e0bf5c05a6ae11513f3ed637260e05533d68a9b083312a10b7d3d5')
    assert saved('v18-blind')==lab.saved('blind')
    extra=lab.saved('additional')
    assert saved('v18-newcases')==dict(additional=extra['results']['v18'],transitions=extra['transitions']['v18'])
    tests={n:{a:ledger(a,[n])[0] for a in PROBES[n]} for n in ('probe','seller','newcases','edge','fresh19','last')}
    assert len(tests['probe']['B']['new_choices']['loss'])==7
    assert tests['seller']['R']['owner_direct']['max_paid']==40000
    assert tests['seller']['G']['owner_direct']['correct']==32
    assert tests['last']['v18']['final_confirmation']['correct']==13
    last=tests['last'][FINAL]['final_confirmation']
    assert last['correct']==26 and not last['loss'] and not last['wrong']
    assert saved('G-more')==lab.saved('more')
    before,after=lab.saved('more')['seller'],saved('T-more')['seller']
    assert [k for k in before if before[k]!=after[k]]==['unrelated']
    for a in FULL:
        before,after=(saved(k+'-newcases')['transitions'] for k in ('v18',a))
        for key in ('quotes','revisions'):assert before[key]==after[key]
        for key in ('withdrawn','cleanup'):assert before['stores'][key]==after['stores'][key]
        assert after['stores']['unsupported']['outcome']==('pay' if a==FINAL else 'leave')
    data,table=check_pairs()
    assert all(saved(a+'-proof')==proof19.execute(a) for a in PROBES['proof'])
    regressions={a:retained(a) for a in FULL}
    regressions['G']={'history':compare_history('G')}
    assert all(regressions[a]['history']==regressions['G']['history'] for a in FULL[:-1])
    digests={k:sha((HERE/(k+'.json.xz')).read_bytes()) for k in sorted(files)}
    return dict(control=pin(),selected=FINAL,source=stages,tests=tests,paired=data,regressions=regressions,digests=digests),table

def replay(names):
    for group,arms in PROBES.items():
        for arm in arms:
            key=arm+'-'+group
            if names and key not in names:continue
            data=proof19.execute(arm) if group=='proof' else collect(group,arm)
            assert normalize(data)==saved(key),key
            print('Replayed',key,flush=True)

if __name__=='__main__':
    assert __debug__
    pin()
    if sys.argv[1:2]==['--only']:
        assert sys.argv[2:] and set(sys.argv[2:])<=EXPECTED
        replay(sys.argv[2:])
        raise SystemExit
    assert sys.argv[1:] in ([],['--record'],['--full'])
    if '--full' in sys.argv:replay([])
    data,table=summary()
    if '--record' in sys.argv:
        write('summary.json',data)
        write('effects.csv',table)
    assert read('summary.json')==data and (HERE/'effects.csv').read_text()==table
    print('Verified',len(EXPECTED),'groups,',len(table.splitlines())-1,'paired records,',FINAL,data['source'][FINAL])
