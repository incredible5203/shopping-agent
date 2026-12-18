"""Check the evidence on disk, or reproduce every experiment without changing the saved files."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from close14 import *
import close14,returns14
import blocks14,ledger14,inspect14,project14,twins14
import core14,refine14

def verify_regression(name,arm,ref,projection):
    result=read(name)
    assert len(result)==len(ref)==32 and result.keys()==ref.keys()
    expected=deepcopy(ref)
    old=read('../v13/behavior.json')['history']
    failures={k for k in old if not result[k]['matched']}
    assert failures=={'earlier','edges','panel'}
    assert result['panel']['location'][-1]=='exercise9.py:40' and result['panel']['error'].startswith("('price',")
    expected['panel']=result['panel']
    for k in set(old)-failures:
        assert set(result[k])=={'matched','digest'} and len(result[k]['digest'])==64
        expected[k]['digest']=result[k]['digest']
    expected['legacy'][prev.FINAL]['additional']=result['additional']
    expected['tail']['digests']['previous']=result['tail']['digests']['previous']
    def strip(d):
        for row in d['traces'][prev.FINAL].values():
            for e in row['trace']:del e['line']
    strip(expected)
    strip(result)
    if arm==FINAL:
        lost=set(expected['tail']['changed_predicates'])-set(result['tail']['changed_predicates'])
        assert len(lost)==1
        for key in lost:expected['tail']['changed_predicates'].pop(key)
        for k,r in projection.items():expected['projection'][k]['outcome'][prev.FINAL]=r['outcome'][FINAL]
    assert result==expected,[k for k in result if result[k]!=expected[k]]
    assert result['tail']['matched']==1079 and len(result['exclusions'])==74
    assert len(result['independent'])==34 and sum(len(v) for k,v in result.items() if k.startswith('panel/'))==2786
    assert Counter(r['result'] for r in result['study']['terms'].values())==dict(verified=135,held=69,missed=12)
    return dict(groups=len(result),strict_matches=len(old)-len(failures),strict_failures=sorted(failures),
                panel_failure=result['panel'],tail=result['tail']['matched'],predicates=len(result['tail']['changed_predicates']))

def summary():
    pin()
    dependency=read('dependencies.json.xz')
    assert dependency==normalize(inventory())
    assert len(dependency['functions'])==1126 and len(dependency['fields'])==518
    table,info=ledger14.effects()
    assert table==(HERE/'effects.csv').read_text()
    projections=read('checked.json')
    trial=read('projection.json')
    titles=read('titles.json')
    assert titles.keys()==trial.keys()==projections.keys() and len(titles)==137
    counts={}
    for rows in (trial,projections):
        for arm in next(iter(rows.values()))['outcome']:
            assert all(r['outcome'][arm]['literal']==r['outcome'][arm]['generic'] for r in rows.values())
            counts[arm]=sum(r['outcome'][arm]['literal']=='simplified' for r in rows.values())
    assert [counts[k] for k in ('v13','A','L','AJ',FINAL)]==[14,23,52,20,20]
    held=[r for r in titles.values() if r['status']=='held']
    single=[r for r in held if len(r['menu'])==1]
    assert (len(held),len(single),sum(r['menu'][0]['title'].casefold() in r['message'].casefold() for r in single))==(123,77,14)
    twins=read('twins.json.xz')
    assert twins['v13']==twins[FINAL] and len(twins['v13'])==81
    for v in twins['v13'].values():
        assert v['lost']['observed']==v['masked']['observed']
        for k,n in [('lost',1),('masked',2)]:
            row=v[k]
            assert row['terminal']=='decline' and row['repeated'][row['first']]==n*row['required']
        assert v['present']['verdict']=='correct_order'
    why=read('reasons.json.xz')
    assert len(why['traces'])==20 and why['pages']['line']==73
    assert why['later']['v13']['told']['outcome']=='pay' and why['later']['T']['told']['outcome']=='leave'
    results=read('probes.json.xz')
    chosen=read('closed-probes.json.xz')
    assert chosen['entered'][CHOSEN]==results['entered'][CANDIDATE]
    assert chosen['joint'][CHOSEN]==results['joint'][CANDIDATE]
    assert [k for k,r in chosen['boundaries'][CHOSEN].items() if r['offers']]==['third/lower','third/more','third/sold']
    assert chosen['boundaries'][CHOSEN]['third/lower']['cart']=={'NB-99':2}
    assert read('margins.json.xz')['controls']['v13']==chosen['boundaries']['v13']
    for name,expected in [('margins.json.xz',[41,47,46]),('closed-margins.json.xz',[20,23,25])]:
        group=read(name)
        rows=group['effects']['price'] if 'effects' in group else group['price']
        assert [sum(t['result']=='correct_order' for t in rows[k+('K' if name.startswith('closed') else '')].values())-308
                for k in margins14.ARMS]==expected
    for arm,audit in [(CHOSEN,chosen['inventory']),(CANDIDATE,results['inventory']),(FINAL,why['inventory'])]:
        raw=closed(arm).encode()
        assert audit['sha256']==sha(raw) and audit['bytes']==len(raw)<900000 and audit['control']==pin()
        assert audit['reachable']==1128 and not audit['new_matches'] and audit['peers']==467
    entered=read('entered.json.xz')
    extra=results['entered'][CANDIDATE]
    old=entered['v13']
    assert extra['price']==old['price'] and len(extra['price'])==len(extra['fixed'])==63
    assert [k for k,v in extra['fixed'].items() if v['outcome']!=old['fixed'][k]['outcome']]==['old/disputed-price']
    assert extra['fixed']['old/disputed-price']['outcome']=='leave'
    assert sum(bool(v['offers']) for v in extra['fixed'].values())==12
    assert sum(r['outcome']=='pay' for r in entered['AJ']['aligned'].values())==9
    assert entered[FINAL]['aligned']==entered['AJ']['aligned']
    assert entered[FINAL]['aligned']['after/pending-order']['terminal']==['pay']
    assert entered[FINAL]['aligned']['after/late']['terminal']==[]
    drift=read('stores.json.xz')['v13']['titles']
    changed=entered[FINAL]['changed']
    assert all(r['outcome']==drift[k]['outcome'] and r['terminal']==drift[k]['terminal'] for k,r in changed.items())
    assert [sum(len(r['contacts']) for r in grp.values()) for grp in (drift,changed)]==[8,33]
    for v in extra.values():
        for r in v.values():
            assert len(r['terminal'])==1 and len(r['contacts'])<=1 and r['paid']+r['unknown']<=48855
    joint=read('joint.json.xz')
    for k in ('fresh','with-price','plus','terms','offer','due','indirect','mixed-stock','nested-fee'):
        assert joint[FINAL][k]['outcome']=='pay' and joint[FINAL][k]['cart']=={'NB-52':2}
        if k!='fresh':assert not results['joint'][CANDIDATE][k]['offers']
    assert all(joint[FINAL][k]['outcome']=='leave' for k in ('old-price','old-title','another','wrong-count','denied','conditional','unanswered','conflict'))
    assert results['joint'][CANDIDATE]['fresh']['outcome']=='leave'
    assert len(results['joint'][CANDIDATE])==29
    ref=normalize(control())
    regs={k:verify_regression(name,k,ref,projections) for name,k in [('regress.json.xz',FINAL),('comparison.json.xz',CANDIDATE),('closed-comparison.json.xz',CHOSEN)]}
    arms={arm:dict(bytes=len(closed(arm).encode()),sha256=sha(closed(arm).encode())) for arm in
          ('v13','P','PS','PSW','PSWV','PSQ','PSQI','PSQD','PSQID','PSQIDW','PSQIDWN','PSQIDB',
           'PSQIDE',FINAL,CANDIDATE,CANDIDATE+'AJ','PSWA','T','L','A','AJ',CHOSEN,CHOSEN+'AJ',
           *margins14.ARMS,*(k+'K' for k in margins14.ARMS))}
    evidence={p.name:sha(p.read_bytes()) for p in sorted(HERE.iterdir())
              if p.suffix in ('.py','.xz','.json','.csv') and p.name!='summary.json'}
    return dict(control=pin(),selected=CHOSEN,arms=arms,comparisons=regs,projection=counts,stress=info,evidence=evidence)

def full():
    tests=[('titles.json',inspect14.run),('projection.json',lambda:project14.project(project14.ARMS)),
           ('price.json.xz',lambda:price14.run(price14.PILOT)),('stores.json.xz',lambda:stores14.run(stores14.PILOT)),
           ('refined.json.xz',refine14.run),('entered.json.xz',lambda:entered14.run(entered14.ARMS)),
           ('checked.json',lambda:entered14.projected(['v13','AJ',FINAL])),('paired.json.xz',earlier.paired),
           ('twins.json.xz',twins14.run),('joint.json.xz',lambda:joint14.run(joint14.ARMS)),('reasons.json.xz',reasons14.run),
           ('blocks.json.xz',blocks14.run),('probes.json.xz',probes),('stress.json.xz',stress),
           ('regress.json.xz',earlier.run),('comparison.json.xz',comparisons)]
    tests.extend([('margins.json.xz',margins14.run),('returns.json.xz',returns14.run)])
    for key in ('margins','probes','stress','comparison'):
        tests.append(('closed-'+key+'.json.xz',lambda key=key:close14.execute(key)))
    for name,run in tests:
        assert normalize(run())==read(name),name
        print('Reproduced',name,flush=True)
if __name__=='__main__':
    assert __debug__
    data=summary()
    if '--write' in sys.argv:write('summary.json',data)
    assert data==read('summary.json')
    if '--full' in sys.argv:full()
    print('Verified v13 review and price-only development plan',data['selected'],data['arms'][CHOSEN])
