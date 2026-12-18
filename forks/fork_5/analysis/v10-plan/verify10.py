"""Recheck decisions from the frozen source, with an optional full offline replay."""
import argparse,sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base10 import *
import trial10 as t,edges10 as edge,stock10,terms10,read10,preserve10 as history,compare10
FINAL=t.FINAL
ARMS={
    'terms':['v9','A','M','B','C','I','CJ','VUQGC',FINAL],
    'stock':['v9','S','T','Q','TQ','L','U','UQ','VUQGC',FINAL],
    'read':['v9','R','F','D','Y','V','VUQGC',FINAL]}
EDGES=['v9','A','B','C','I','F','V','U','Q','VUQGC','VUQGI','CJ',FINAL]
PRIOR=['restored','earlier','panel','stores','chains','extras']
MODULES={'read':read10,'stock':stock10,'terms':terms10}
def code(arm):return t.trial('' if arm=='v9' else arm)
def data(name):return json.loads(pack(name+'.json.xz'))

def validate_inputs():
    ref=obs.pin()
    assert read('dependencies.json')==obs.dependencies()
    profile=read('comparison.json')
    sha=obs.sha(code(FINAL).encode())
    assert profile['control']==ref and profile['sha256']==sha and profile['trial']==FINAL
    assert profile['reachable']==1124 and not profile['new_matches'] and profile['peers']==460
    for name in ('panel','restored','extras'):
        old=read('../v9/'+('additional' if name=='extras' else name)+'.json')
        assert read(name+'.json')==dict(old,sha256=sha)
    extra=read('stores.json')
    assert extra['matched']==35 and extra['trial']==sha and set(extra['changed'])=={'reserved','stock-short'}
    assert extra['changed']['reserved']['outcome']=='pay' and extra['changed']['stock-short']['outcome']=='leave'
    chains=read('chains.json')
    assert chains['paths']==25 and chains['combined']==12 and chains['trial']==sha
    original=read('../v9/preserved.json')
    expected=json.loads(obs.encode(original).replace(obs.SHA,sha))
    extra7=dict(read('../v7/additional.json'),sha256=sha)
    raw5=read('../v5/raw.json')
    raw5['client']['candidate']=sha
    expected['restored']['extra_records']=prior.digest(extra7)
    expected['restored']['preserved']['previous']['public_digest']=prior.digest(raw5)
    assert read('earlier.json')==expected
    return ref

def grade(group,row):
    if group!='terms':return row['outcome']
    verified=bool(row['cart']) and set(row['cart'])<=set(row['expected'])
    outcome=('verified' if verified else 'unsupported') if row['outcome']=='pay' else ('missed' if row['expected'] else 'held')
    assert row['result']==outcome
    return outcome

def report(group,rows):
    stats={}
    pairs=[]
    base=rows['v9']
    assert len(base)==dict(read=105,stock=57,terms=216)[group]
    assert set(rows)==set(ARMS[group])
    for arm in ARMS[group]:
        batch=rows[arm]
        assert set(batch)==set(base)
        changes=Counter()
        outcomes=Counter()
        for k,r in sorted(batch.items()):
            old=base[k]
            assert r['input']==old['input'] and r['outcome'] in ('pay','leave') and len(r['terminal'])==1
            assert len(r['models'])==r['requests'] and len(r['actions'])==r['steps'] and r['paid']+r['unknown']<=48855
            assert len(r['contacts'])<=1 and r['steps']<=(int(k.split('/')[1]) if group=='read' else 8)
            if group=='terms':
                assert all(r[j]==old[j] for j in ('instruction','brief','menu','expected'))
            if group=='read':
                assert r['steps']>=3 and len(r['readers'])==sum(a['name']=='cart_contents' for a in r['actions'])
                assert sum(a['name']=='insert' for a in r['actions'])==2
            before,after=grade(group,old),grade(group,r)
            outcomes[after]+=1
            if before!=after:changes[before+' to '+after]+=1
            if arm==FINAL:
                if group=='terms' and before=='verified':assert after=='verified'
                if group=='read' and before!=after:
                    assert k.startswith('gap/16/') and (old['hazards'] or '/empty/' in k)
                pairs.append(dict(group=group,case=k,v9=before,selected=after,cart=json.dumps(r['cart'],sort_keys=True),
                    changed=int(old!=r),first_request=x.v.diff(old['models'],r['models']),
                    first_action=x.v.diff(old['actions'],r['actions']),reader=' '.join(r.get('readers',[])),
                    prior_risk=old.get('hazards',''),selected_risk=r.get('hazards',''),
                    calls_delta=r['requests']-old['requests'],contacts_delta=len(r['contacts'])-len(old['contacts']),
                    steps_delta=r['steps']-old['steps'],paid_delta=r['paid']-old['paid']))
        stats[arm]=dict(n=len(batch),outcomes=dict(outcomes),changes=dict(changes),
            changed_histories=sum(r!=base[k] for k,r in batch.items()),peak=max(r['paid'] for r in batch.values()),
            contacts=sum(len(r['contacts']) for r in batch.values()),risks=sum(r.get('hazards',0) for r in batch.values()),
            **{name:sum(r[name] for r in batch.values()) for name in ('requests','steps','paid','unknown')})
    return stats,pairs

def edge_results(rows):
    assert set(rows)==set(EDGES)
    assert rows['v9']['earlier']==o.read('diagnosis.json')['v8']
    selected=rows[FINAL]
    assert all(not v['violated'] for v in selected['earlier'].values())
    assert selected['earlier']['matched']['outcome']=='pay'
    assert selected['terms']['revoked']['outcome']=='pay' and rows['I']['terms']['revoked']['outcome']=='leave'
    assert selected['terms']['case']['outcome']=='leave'
    assert all(v['outcome']!='pay' for v in selected['stock'].values() if not v['allowed'])
    return {arm:dict(sent=[k for k,r in batch['read'].items() if r['called']],
                     names=[k for k,r in batch['names'].items() if r['called']],
                     paid={j:[k for k,r in batch[j].items() if r['outcome']=='pay'] for j in ('stock','terms','earlier')},
                     violation=[k for k,r in batch['earlier'].items() if r['violated']])
            for arm,batch in rows.items()}

def emit():
    summary=dict(control=validate_inputs(),selected=FINAL,groups={},entries=0)
    pairs=[]
    for group in ARMS:
        stats,ledger=report(group,data(group))
        pairs.extend(ledger)
        summary['groups'][group]=stats
        summary['entries']+=sum(r['n'] for r in stats.values())
    summary['edges']=edge_results(data('edges'))
    assert len(pairs)==378 and summary['entries']==3354
    stats=summary['groups']
    assert stats['read']['v9']['risks']==18 and not stats['read'][FINAL]['risks']
    assert stats['terms'][FINAL]['outcomes']==dict(unsupported=15,held=57,verified=126,missed=18)
    assert stats['stock'][FINAL]['changes']=={'pay to leave':11,'leave to pay':6}
    assert len(summary['edges'][FINAL]['sent'])==10 and len(summary['edges'][FINAL]['names'])==4
    hashes={arm:obs.sha(code(arm).encode()) for arm in sorted(set(EDGES).union(*ARMS.values()))}
    summary['sources']=hashes
    summary['records']={k:obs.sha((obs.HERE/k).read_bytes()) for k in (
        [g+'.json.xz' for g in (*ARMS,'edges')]+[g+'.json' for g in PRIOR+['comparison','dependencies']])}
    return {'summary.json':obs.encode(summary),'effects.csv':p.csv_text(pairs)}

def reproduce(job):
    kind,arm=job
    if kind=='earlier':
        assert d.e.normalized(history.run(arm))==read(arm+'.json'),job
    elif kind=='comparison':assert compare10.compare()==read('comparison.json')
    elif kind=='edges':assert edge.run(EDGES)==data('edges')
    else:
        expected=data(kind)[arm]
        result=MODULES[kind].sweep(d.load(code(arm)))
        assert result==expected,(job,[k for k in expected if result.get(k)!=expected[k]][:5])
    return job

if __name__=='__main__':
    assert __debug__
    parser=argparse.ArgumentParser()
    parser.add_argument('--full',action='store_true')
    parser.add_argument('--workers',type=int,default=3)
    args=parser.parse_args()
    for name,expected in emit().items():assert expected==(obs.HERE/name).read_text(),name
    if args.full:
        jobs=[('earlier',s) for s in PRIOR]+[('comparison',FINAL),('edges',FINAL)]+[(g,k) for g,arms in ARMS.items() for k in arms]
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            for n,job in enumerate(pool.map(reproduce,jobs),1):print(n,len(jobs),job,flush=True)
    print('Verified',obs.SHA,FINAL)
