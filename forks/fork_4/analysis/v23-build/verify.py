"""Verify the frozen baseline, approved bytes and independent physical v23 comparisons."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import builder
from builder import CONTROL, FILES, HERE, SOURCE, plan, v
from physical import jobs

PLANNED='b5056c22ba44095b02dbb7743e482352c75704a1'


def read(name,root=HERE):
    return json.loads((root/(name+'.json')).read_bytes())


def out(name):
    return read('out/'+name)


def expected(name):
    return builder.expected(name)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def check(row,**expected):
    for k,item in expected.items():
        assert row[k]==item,(k,row[k],item)


def identity():
    assert __debug__ and plan.ARM=='CNSELYTFHIK'
    for name in ('agent.py','dist/agent.py'):
        assert v.c.git(PLANNED,name)==CONTROL.read_bytes()==v.base().encode()
    for name in ('agent_v22.py','agent_v22.json','dist/gate-v22.json','agent_v21.py','agent_v21.json','dist/gate-v21.json'):
        assert v.c.git(v.BASE,name)==(v.c.FORK/name).read_bytes()
    for path in FILES.values():
        builder.actual(path)
    approved=read('out/verified',v.HERE)
    assert v.c.git(PLANNED,'analysis/v23-plan/out/verified.json')==(v.HERE/'out/verified.json').read_bytes()
    for name,key in approved['files'].items():
        assert digest(v.HERE/name)==key,name
        assert v.c.git(PLANNED,'analysis/v23-plan/'+name)==(v.HERE/name).read_bytes()
    check(approved['frozen'],freeze=v.BASE,sha256=v.PIN)
    assert approved['selected']==plan.ARM
    check(approved['identity'],**builder.INFO)
    g=plan.graph()
    check(g,unchanged=1218,introduced_state=['pending_key','waiting_field'],
          changed=approved['frozen']['changed'],added=[])
    check(g['after'],**builder.INFO)
    gate=out('build')
    check(gate,ok=True,artifact_sha256=builder.PIN,source_bytes=889890,artifact_bytes=889890,limit_bytes=900000,
          artifact=str(FILES['distribution'].relative_to(v.c.ROOT)),size_ok=True,similarity_ok=True,
          agent_main=True,identity_findings=[],security_faults=[],team_identity=[],explanatory_text=[])
    trial=read('out/gate-'+plan.ARM,v.HERE)
    assert gate['compared']>=trial['compared']>=426 and gate['similarity']
    static=out('originality-source')
    assert static==out('originality-distribution')
    check(static,sha256=builder.PIN,bytes=889890,static_checks_pass=True)
    check(static['team'],unique_unexplained_matches=0)
    assert static['team']['comparisons']>=116 and static['team']['distinct_peer_hashes']>=100
    check(static['delta'],added_or_changed_without_static_path=[],new_self_method_collisions=[],newly_unreachable=[])
    assert static['delta']['reach']['candidate']==[1377,1377]
    assert v.c.info(FILES['source'].read_text())==builder.INFO
    return dict(distinct_peers=static['team']['distinct_peer_hashes'],**builder.INFO,source_commit=SOURCE,plan_commit=PLANNED,plan_hash=plan.PIN,
                control=v.PIN,shared_comparisons=gate['compared'],peer_records=static['team']['comparisons'],
                reachable=static['delta']['reach']['candidate'],changed=g['changed'],added=g['added'])


def retained():
    reference=expected(plan.ARM)
    times={}
    for key in ('panels','prefixes','matrix','interactions','decisions'):
        left,right=[out(label)['checks'][key] for label in FILES]
        assert left==right and left['equal_except_verified_file_identity']
        assert len(bytes.fromhex(left['comparison_digest']))==32
        reference['checks'][key]['comparison_digest']=left['comparison_digest']
    for label,path in FILES.items():
        row=out(label)
        limits=row['checks']['limits']
        assert not limits['needs_review'] and limits['median_ms']<=20
        assert median(limits['paired_mean_delta_ms_per_case'])==limits['median_ms']
        assert limits['results']==reference['checks']['limits']['results']
        row['checks']['limits']=reference['checks']['limits']
        assert row==dict(reference,label=label)
        assert out('history-'+label)==expected('history-'+plan.ARM)
        table=out('panels-'+label)
        assert set(table)==set(dict(jobs(''))) and len(table)==57
        for op,record in table.items():
            check(record,file=str(path.relative_to(v.c.ROOT)),control=v.PIN,sha256=builder.PIN,panel=op)
            assert record['lookups']['text' if op=='anatomy23' else 'physical']>0
            if op!='kept-timing':
                ref=expected(op)
                assert record['result_sha256']==sha256(json.dumps(ref,sort_keys=True).encode()).hexdigest(),op
        timing=table['kept-timing']['result']
        check(timing,baseline=v.PIN,sha256=builder.PIN,needs_review=False,cases=21,digests=expected('kept-timing')['result']['digests'])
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
    reach=expected('paths23')
    check(reach['summary'],replayed=74,exact=65,credited_exact=44,changed=0)
    check(reach['totals']['credited/order'],histories=40)
    check(reach['totals']['credited/decline'],histories=4)
    assert len(reach['boundaries'])==5
    return dict(panels_per_file=len(table),times_ms=times,history=reach['summary'],
                totals=suites['panels']['totals'],trace=suites['trace'])


def planned():
    ref=expected('verified')
    results={}
    for name,pair in ref['panels'].items():
        panel=expected(name)
        assert panel[plan.ARM]['totals']==pair['after'] and panel['base']['totals']==pair['before']
        t=pair['after']
        check(t,added=0,lost=0,new_open=0,ungraded=0,bad_rewrite=0,false_message=0)
        results[name]=t
    assert len(results)==14
    check(expected('overlap23')[plan.ARM]['totals'],allowed=41,lost=0,risks=10)
    return results


def independent():
    reports={}
    cases={'items':(90,90,10,41,14,8,566,23),'prices':(105,30,30,27,30,10,855,0),
           'offers':(20,20,8,12,8,4,126,0),'consent':(36,36,2,0,6,0,342,12)}
    for name,(n,done,valid,wrong,retained,remaining,calls,extra) in cases.items():
        data=out('new-'+name)
        control,trial=data['base'],data['source']
        assert trial==data['distribution'] and trial['sha256']==plan.PIN and control['sha256']==v.PIN
        check(control['totals'],n=n,done=done,valid=valid,wrong=wrong)
        check(trial['totals'],n=n,done=done,valid=retained,wrong=remaining,calls=calls,extra=extra,
              lost=0,added=0,new_open=0,ungraded=6 if name=='items' else 0)
        base,rows=control['rows'],trial['rows']
        assert base.keys()==rows.keys() and len(rows)==n
        costs={}
        for k,r in rows.items():
            prev=base[k]
            assert not (prev['valid'] and not r['valid'] or not prev['wrong'] and r['wrong'])
            assert r['done']==prev['done']
            delta=r['calls']-prev['calls']
            if delta>0:costs[k]=delta
            if name=='items':
                assert round(r['usd']*1e6)==r['calls']*150 and len(r['answers'])<=1
                if delta>0 or not r['graded'] and r['wire']!=prev['wire']:
                    assert prev['bought'] and not prev['answers'] and not r['edit'] and r['wire'][-1][0]=='decline'
                if r['wrong']:assert k.split('/')[0] in ('contradiction','different','error','stale') and int(k.split('/')[1])>8
            if name=='consent' and delta>0:assert r['wire'][-1][0]=='decline'
            if name=='prices':
                if r['grade']=='retry':assert r['valid']
                if r['grade']=='preserve':assert prev['wire']==r['wire']
                if r['wrong']:assert k.startswith('foreign/') and k.endswith(('/same','/twice'))
            if name=='offers':
                assert not r['false_message'] or prev['false_message']
                if r['wrong']:assert k.startswith(('blue/burgundy/','green/magenta/'))
        if name=='items':
            assert len(costs)==23 and all(vv==1 and k.endswith(('/2','/3')) for k,vv in costs.items())
            assert {k for k,r in rows.items() if not r['graded'] and r['wire']!=base[k]['wire']}=={
                f'{tag}/{limit}' for tag in ('missing','suffix') for limit in (2,3,8)}
        elif name=='consent':
            assert costs=={f'{k}/yes/{limit}':3 for k in ('price','quantity') for limit in (5,11)}
        else:assert not costs
        if costs:
            observed=out('costs-'+name)
            assert observed['source']==observed['distribution'] and set(observed['source'])==set(costs)
            for k,extra_calls in costs.items():
                before=observed['base'][k]
                after=observed['source'][k]
                assert after['wire']==rows[k]['wire'] and before['wire']==base[k]['wire']
                assert after['phases']==before['phases']+['loop']*extra_calls
                assert round((after['usd']-before['usd'])*1e6)==150*extra_calls
        stages=out('stages-'+name)
        assert set(stages)=={'NSEL','CNSEL','CNSELY','CNSELYFHIK',plan.ARM}
        for code,record in stages.items():
            check(record,**v.c.info(v.variant(code)))
            def admitted(k):
                if name=='prices':return 'C' in code or not k.startswith('foreign/')
                return dict(items='K',consent='Y',offers='T')[name] in code
            match={k:rows[k] if admitted(k) else base[k] for k in base}
            assert record['digest']==sha256(json.dumps(match,sort_keys=True).encode()).hexdigest()
        assert stages[plan.ARM]['totals']==trial['totals']
        reports[name]=dict(v22=control['totals'],v23=trial['totals'],extra_by_case=costs)
    return reports


def verify():
    result=dict(identity=identity(),retained=retained(),planned=planned(),independent=independent())
    result['evidence']={str(path.relative_to(HERE)):digest(path) for path in HERE.rglob('*')
                        if path.suffix in ('.py','.json') and path.name!='verified.json'}
    return result


if __name__=='__main__':
    print(json.dumps(verify(),sort_keys=True,indent=2))
