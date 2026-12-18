"""Verify the frozen baseline, approved bytes and independent physical v18 comparisons."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import builder
from builder import CONTROL, FILES, HERE, PLANNED, SOURCE, plan, v
import physical


def read(name,root=HERE):
    return json.loads((root/(name+'.json')).read_bytes())


def out(name):
    return read('out/'+name)


def expected(name):
    return read('out/'+name,v.HERE)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def check(row,**expected):
    for k,item in expected.items():
        assert row[k]==item,(k,row[k],item)


def identity():
    assert __debug__ and plan.ARM=='RFSTUZ'
    for name in ('agent.py','dist/agent.py'):
        assert v.c.git(PLANNED,name)==CONTROL.read_bytes()==v.base().encode()
    for name in ('agent_v13.py','agent_v13.json','dist/gate-v13.json','agent_v17.py','agent_v17.json','dist/gate-v17.json'):
        assert v.c.git(v.BASE,name)==(v.c.FORK/name).read_bytes()
    for path in FILES.values():
        builder.actual(path)
    approved=expected('verified')
    assert v.c.git(PLANNED,'analysis/v18-plan/out/verified.json')==(v.HERE/'out/verified.json').read_bytes()
    for name,key in approved['evidence'].items():
        assert digest(v.HERE/name)==key,name
        assert v.c.git(PLANNED,'analysis/v18-plan/'+name)==(v.HERE/name).read_bytes()
    check(approved['baseline'],commit=v.BASE,sha256=v.PIN)
    assert approved['selected']==plan.ARM
    check(approved['retained'],**v.c.info(v.variant(plan.ARM)))
    assert json.loads(json.dumps(plan.graph(),default=sorted))==expected('anatomy18')
    gate=out('build')
    check(gate,ok=True,artifact_sha256=plan.PIN,source_bytes=871136,artifact_bytes=871136,
          artifact=str(FILES['distribution'].relative_to(v.c.ROOT)),size_ok=True,similarity_ok=True,
          agent_main=True,identity_findings=[],security_faults=[],team_identity=[],explanatory_text=[])
    trial=expected('gate-'+plan.ARM)
    assert trial.pop('disposable') and trial.pop('arm')==plan.ARM
    assert gate['compared']>=trial['compared']>=417
    assert gate==dict(trial,artifact=gate['artifact'],compared=gate['compared'])
    static=out('originality-source')
    assert static==out('originality-distribution')
    prior=expected('originality-'+plan.ARM)
    assert static==dict(prior,team=static['team']) and static['static_checks_pass']
    assert all(static['team'][k]==value for k,value in prior['team'].items()
               if k not in ('comparisons','distinct_peer_hashes','peer_table_sha256'))
    check(static['team'],comparisons=107,distinct_peer_hashes=93,unique_unexplained_matches=0)
    assert static['delta']['reach']['candidate']==[1372,1372]
    assert v.c.info(FILES['source'].read_text())==dict(sha256=plan.PIN,bytes=871136,usable=28863)
    return dict(**v.c.info(FILES['source'].read_text()),source_commit=SOURCE,plan_commit=PLANNED,
                control=v.PIN,shared_comparisons=gate['compared'],peer_records=static['team']['comparisons'],
                reachable=static['delta']['reach']['candidate'])


def retained():
    reference=expected(plan.ARM)
    times={}
    for label,path in FILES.items():
        row=out(label)
        limits=row['checks']['limits']
        assert not limits['needs_review'] and limits['median_ms']<=20
        assert median(limits['paired_mean_delta_ms_per_case'])==limits['median_ms']
        assert limits['results']==reference['checks']['limits']['results']
        row['checks']['limits']=reference['checks']['limits']
        assert row==dict(reference,label=label)
        assert out('history-'+label)==expected('history-'+plan.ARM)
        for op in physical.CHECKS:
            record=out(op+'-'+label)
            check(record,file=str(path.relative_to(v.c.ROOT)),control=v.PIN,sha256=plan.PIN,panel=op)
            assert record['selected_lookups']>0
            if op!='timing':
                ref=expected(op)
                assert record['result_sha256']==sha256(json.dumps(ref,sort_keys=True).encode()).hexdigest(),op
        timing=out('timing-'+label)['result']
        check(timing,baseline=v.PIN,sha256=plan.PIN,needs_review=False,cases=21,digests=expected('timing')['digests'])
        for key in ('cpu','elapsed'):
            sample=timing['paired_ms_per_case'][key]
            assert len(sample)==8 and round(median(sample),4)==timing['medians'][key]<=20
        times[label]=dict(**timing['medians'],limits=limits['median_ms'])
    suites=reference['checks']
    check(suites['panels']['totals'],observations=523,graded=511,correct=504,valid_orders=211,
          prohibited_orders=0,requests=2367)
    assert len(suites['panels']['unchanged_suites'])==9
    check(suites['matrix'],variants=37)
    check(suites['interactions'],variants=4)
    check(suites['trace'],cases=27,post_attempt=16,equivalent=True)
    reach=expected('paths18')
    check(reach['summary'],replayed=74,exact=65,credited_exact=44,changed=0)
    check(reach['totals']['credited/order'],histories=40)
    check(reach['totals']['credited/decline'],histories=4)
    assert len(reach['boundaries'])==5
    assert len(physical.CHECKS)==len(set(physical.CHECKS))==33
    for op in physical.CHECKS:
        left,right=[out(op+'-'+label) for label in FILES]
        assert left['selected_lookups']==right['selected_lookups']
        if op!='timing':
            assert left['result_sha256']==right['result_sha256']
    check(expected('dialogue')['arms'][plan.ARM]['totals'],unsupported=0,supported=20,completed=79,notified=7)
    check(expected('terms18')['arms'][plan.ARM]['totals'],unsupported=2,supported=46,lost=0,extra=58)
    check(expected('notice18')['arms'][plan.ARM]['totals'],notified=36,complete=9,outside=0,unproven=0)
    check(expected('endings')['arms'][plan.ARM]['totals'],prohibited=0,supported=14,complete=44)
    check(expected('follow17')[plan.ARM]['totals'],unsupported=0,corrected=36,lost=0)
    return dict(times_ms=times,history=reach['summary'],totals=suites['panels']['totals'],
                checks=list(physical.CHECKS),traces=suites['trace']['cases'])


def pair(panel):
    arms=out(panel)['arms']
    check(arms['base'],sha256=v.PIN)
    check(arms['source'],sha256=plan.PIN)
    assert arms['source']==arms['distribution']
    before,after=arms['base'],arms['source']
    assert set(before['rows'])==set(after['rows'])
    for arm in (before,after):
        assert len(arm['rows'])==arm['totals']['n']
        tallies=Counter()
        for row in arm['groups'].values():
            tallies.update(row)
        assert tallies==arm['totals']
    return before,after


def shopper():
    from shopper import FAN
    b,a=pair('shopper')
    check(b['totals'],n=65,supported=29,unsupported=29,rejected_edits=31,complete=65,calls=468)
    check(a['totals'],n=65,supported=29,unsupported=0,lost=0,added=0,rejected_edits=16,changed=29,
          complete=65,calls=508,extra=40,saved=0,new_open=0)
    for k,x in a['rows'].items():
        y=b['rows'][k]
        assert x['valid']==y['valid'] and x['valid']==x['bought']
        assert x['complete'] and x['cost']==150*x['calls']
        assert 0<=x['calls']-y['calls']<=2
        actions=[name for name,_ in x['wire']]
        assert actions[-1]==('checkout' if x['valid'] else 'decline')
        assert [args for name,args in x['wire'] if name=='ask']==[args for name,args in y['wire'] if name=='ask']
        if x['wire']!=y['wire']:
            assert y['bought'] and not y['valid'] and not x['bought']
        else:
            assert x['calls']==y['calls']
        attempts=[t for t in x['steps'] if t['tool']=='checkout']
        assert len(attempts)<=4
        assert sum(t['transmitted'] for t in attempts)==actions.count('checkout')==int(x['valid'])
        for t in attempts:
            if t['cap']:
                sku,unit,limit,inclusive=t['cap']
                assert sku==FAN['sku'] and t['cost'] is not None
                assert t['transmitted']==(unit=='NZD' and (t['cost']<limit or inclusive and t['cost']==limit))
    for k in ('delay','other_size','other_color','resize','follow_color','follow_delay'):
        assert a['groups'][k]['rejected_edits']==0
        assert all(r['steps'][-1]['hold'] for name,r in a['rows'].items() if name.split('/')[0]==k)
    for k,cost in [('inclusive',43),('exclusive',43),('penny_below',42.99),('penny_above',43.01),
                   ('new_fees',39),('real_rebate',38)]:
        row=a['rows'][k+'/7/one']
        assert abs(row['steps'][-1]['cost']-cost)<1e-8
    for cite in ('1','2','12'):
        lifted=a['rows']['direct_release/6/'+cite]['steps']
        assert lifted[0]['cap'] and lifted[1]['cap'] is None and lifted[-1]['transmitted']
        assert a['rows']['ordinary_yes/6/'+cite]['steps'][-1]['cap']==[FAN['sku'],'NZD',39,False]
    probe=a['boundaries']
    assert probe['match']==dict(same=True,price=False,sku=False,title=False,unit=False,color=False,gap=False)
    assert not any(b['boundaries']['match'].values())
    assert probe['consecutive_short']==[False,False]
    low,high=([FAN['sku'],'NZD',n,False] for n in (39,43))
    assert probe['caps']==[low,None,high,high]
    return dict(before=b['totals'],after=a['totals'],boundary=probe)


def closing():
    from closing import ATTEMPT, CONFIRMED, NOTICE
    b,a=pair('closing')
    check(b['totals'],n=68,notified=0,complete=0,calls=272)
    check(a['totals'],n=68,notified=24,changed=24,complete=6,ordered=0,edited=0,unproven=0,
          duplicate=0,outside=0,calls=272,extra=0,lost=0)
    for key,x in a['rows'].items():
        name,cap=key.split('/')
        y=b['rows'][key]
        assert x['cost']==y['cost']==150*x['calls']
        assert x['complete']==(name in CONFIRMED and int(cap)>=3)
        assert x['notices']==int(name in ATTEMPT and int(cap)>=3)
        assert not any(t['approval'] for t in x['steps'])
        assert not any(t['proof'] for t in x['steps']) or x['complete']
        assert len(x['wire'])<=int(cap)
        if not x['notices']:
            assert x['wire']==y['wire'] and not x['checks']
            continue
        assert x['questions']==y['questions']+[NOTICE]
        assert [k for k,_ in x['wire']]==['ask','ask']+['decline']*x['complete']
        assert len(x['checks'])==1
        check(x['checks'][0],left=int(cap)-1,stage='end',phase='sending',contacts=1,cancelled=True,
              other_denied=True,denied=False)
        assert all(t['cancel'] for t in x['steps'])
        sent=[t for t in x['steps'] if t['sent']]
        check(sent[0],phase='due',stage='choose',proof=False)
        check(sent[1],phase='received' if x['complete'] else 'sending',proof=False,stage='end')
        if x['complete']:
            check(sent[-1],tool='decline',proof=True,phase='spent',step=3)
    return dict(before=b['totals'],after=a['totals'])


def verify():
    result=dict(identity=identity(),retained=retained(),shopper=shopper(),closing=closing())
    result['evidence']={str(path.relative_to(HERE)):digest(path) for path in HERE.rglob('*')
                        if path.suffix in ('.py','.json') and path.name!='verified.json'}
    return result


if __name__=='__main__':
    print(json.dumps(verify(),sort_keys=True,indent=2))
