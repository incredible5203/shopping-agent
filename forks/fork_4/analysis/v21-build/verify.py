"""Verify the frozen baseline, approved bytes and independent physical v21 comparisons."""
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
    return builder.expected(name)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def check(row,**expected):
    for k,item in expected.items():
        assert row[k]==item,(k,row[k],item)


def identity():
    assert __debug__ and plan.ARM=='ERNSJWC'
    for name in ('agent.py','dist/agent.py'):
        assert v.c.git(PLANNED,name)==CONTROL.read_bytes()==v.base().encode()
    for name in ('agent_v19.py','agent_v19.json','dist/gate-v19.json','agent_v20.py','agent_v20.json','dist/gate-v20.json'):
        assert v.c.git(v.BASE,name)==(v.c.FORK/name).read_bytes()
    for path in FILES.values():
        builder.actual(path)
    approved=read('out/verified',v.HERE)
    assert v.c.git(PLANNED,'analysis/v21-plan/out/verified.json')==(v.HERE/'out/verified.json').read_bytes()
    for name,key in approved['files'].items():
        assert digest(v.HERE/name)==key,name
        assert v.c.git(PLANNED,'analysis/v21-plan/'+name)==(v.HERE/name).read_bytes()
    check(approved['control'],commit=v.BASE,sha256=v.PIN)
    assert approved['selected']==plan.ARM
    check(approved['identity'],**builder.APPROVED)
    with builder.implementation():
        g=plan.graph()
    check(g,unchanged=1212,introduced_state=['named_rows','named_terms'],
          changed=approved['control']['changed'],added=approved['control']['added'])
    check(g['after'],**builder.INFO)
    gate=out('build')
    check(gate,ok=True,artifact_sha256=builder.PIN,source_bytes=882395,artifact_bytes=882395,limit_bytes=900000,
          artifact=str(FILES['distribution'].relative_to(v.c.ROOT)),size_ok=True,similarity_ok=True,
          agent_main=True,identity_findings=[],security_faults=[],team_identity=[],explanatory_text=[])
    trial=read('out/gate-'+plan.ARM,v.HERE)
    assert gate['compared']>=trial['compared']>=422 and gate['similarity']
    static=out('originality-source')
    assert static==out('originality-distribution')
    check(static,sha256=builder.PIN,bytes=882395,static_checks_pass=True)
    check(static['team'],unique_unexplained_matches=0)
    assert static['team']['comparisons']>=112 and static['team']['distinct_peer_hashes']>=96
    check(static['delta'],added_or_changed_without_static_path=[],new_self_method_collisions=[],newly_unreachable=[])
    assert static['delta']['reach']['candidate']==[1376,1376]
    assert v.c.info(FILES['source'].read_text())==builder.INFO
    return dict(**builder.INFO,source_commit=SOURCE,plan_commit=PLANNED,plan_hash=plan.PIN,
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
        for op in physical.CHECKS:
            record=out(op+'-'+label)
            check(record,file=str(path.relative_to(v.c.ROOT)),control=v.PIN,sha256=builder.PIN,panel=op)
            assert record['selected_lookups']>0
            if op!='timing':
                ref=expected(op)
                assert record['result_sha256']==sha256(json.dumps(ref,sort_keys=True).encode()).hexdigest(),op
        timing=out('timing-'+label)['result']
        check(timing,baseline=v.PIN,sha256=builder.PIN,needs_review=False,cases=21,digests=expected('timing')['digests'])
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
    reach=expected('paths21')
    check(reach['summary'],replayed=74,exact=65,credited_exact=44,changed=0)
    check(reach['totals']['credited/order'],histories=40)
    check(reach['totals']['credited/decline'],histories=4)
    assert len(reach['boundaries'])==5
    isolated=out('interactions21')
    assert set(isolated)=={'v6','v20','source','distribution'}
    for label,record in isolated.items():
        pin={'v6':'4e791a119249fb4639e288301a94d08210e7aecd0a89ca0511669b97400a3906','v20':v.PIN}.get(label,builder.PIN)
        assert record['sha256']==pin
        for group,n,passed in [('choice',29,20),('supplement',71,51)]:
            check(record['groups'][group],n=n,passed=passed,digest=suites['interactions']['selected'][group]['digest'])
    assert len(physical.CHECKS)==len(set(physical.CHECKS))==33
    for op in physical.CHECKS:
        left,right=[out(op+'-'+label) for label in FILES]
        assert left['selected_lookups']==right['selected_lookups']
        if op!='timing':
            assert left['result_sha256']==right['result_sha256']
    check(expected('dialogue')['arms'][plan.ARM]['totals'],unsupported=0,supported=20,completed=79,notified=7)
    check(expected('endings')['arms'][plan.ARM]['totals'],prohibited=0,supported=14,complete=44)
    a=plan.ARM
    fields=expected('fields21')[a]['groups']
    check(fields['choose'],valid=42,recovered=25,blocked=4)
    check(fields['bypass'],valid=15,recovered=0,blocked=29)
    for r in fields.values():
        check(r,ungraded=14,done=70,lost=0,wrong=0,unsafe=0,ungraded_wire_change=0)
    check(expected('source21')[a]['totals'],n=32,valid=16,wrong=0,lost=0,added=0)
    check(expected('entry21')[a]['totals'],done=22,valid=6,wrong=4,lost=0,added=0,extra=20)
    check(expected('checkout')['arms'][a]['totals'],n=232,adverse=54,valid=64,lost=0,added=0,extra=0)
    check(expected('extended')['arms'][a]['totals'],n=120,adverse=0,valid=20,lost=0,added=0,extra=0)
    return dict(times_ms=times,history=reach['summary'],totals=suites['panels']['totals'],
                checks=list(physical.CHECKS),traces=suites['trace']['cases'],fields=fields)


def new_cases():
    early,trial,live=map(out,('trial','trial-final','refresh'))
    for data in (early,trial,live):
        assert data['v20']==live['v20'] and data['selected']==live['selected']
        assert data['v20']['sha256']==v.PIN and data['selected']['sha256']==plan.PIN
    assert live['source']==live['distribution']==trial['both']
    assert trial['clean']['rows']==trial['selected']['rows']
    assert trial['refresh']['rows']==trial['both']['rows']
    assert live['source']['sha256']==builder.PIN
    check(live['v20']['totals'],valid=48,wrong=60)
    check(live['selected']['totals'],valid=30,wrong=24,lost=18)
    check(live['source']['totals'],n=144,graded=108,valid=48,wrong=0,lost=0,added=0)
    changed=Counter()
    for key,r in live['source']['rows'].items():
        b=live['v20']['rows'][key]
        s=live['selected']['rows'][key]
        assert r['expected']==s['expected']==b['expected']
        assert r['wire'][:2]==s['wire'][:2]==b['wire'][:2]
        if r['graded']:
            assert r['expected']==r['bought'] and (not b['valid'] or r['valid'])
        else:
            assert r['wire']==s['wire']
            changed['early']+=early['both']['rows'][key]['wire']!=s['wire']
            changed['ambiguous']+=1
    assert changed==dict(early=12,ambiguous=36)
    arms=out('independent')['arms']
    assert arms['source']==arms['distribution']
    base,new=arms['v20'],arms['source']
    assert base['sha256']==v.PIN and new['sha256']==builder.PIN
    check(base['payment']['totals'],valid=20,wrong=32)
    check(base['stores']['totals'],valid=7,wrong=5)
    check(new['payment']['totals'],n=76,done=60,valid=20,wrong=4,changed=28,extra=0,calls=772)
    check(new['stores']['totals'],n=20,done=20,valid=7,wrong=2,changed=3,extra=15,calls=131)
    for name in ('payment','stores'):
        check(new[name]['totals'],added=0,lost=0,opened=0)
        assert base[name]['rows'].keys()==new[name]['rows'].keys()
    left=[]
    for k,r in new['payment']['rows'].items():
        b=base['payment']['rows'][k]
        assert r['wire'][:3]==b['wire'][:3] and r['grade']==b['grade']
        assert r['calls']==b['calls'] and r['complete']==b['complete']==k.endswith('/direct')
        if r['grade']=='retry':
            assert r['repeat'] and b['repeat']
        if r['wire']!=b['wire']:
            assert b['wrong'] and not r['repeat'] and r['seen'][0]['stale']
            if r['complete']:
                assert [z['name'] for z in r['wire'][3:]]==['skip_sale']
            else:
                assert k.endswith(('/identical','/twice')) and r['wire']==b['wire'][:-1]
        if r['wrong']:left.append(k)
    assert sorted(left)==['pending/cached_pay/9/direct','pending/first11/9/cached_edit',
                          'pending/first7/9/cached_edit','pending/old_ask/9/direct']
    costs=[]
    for k,r in new['stores']['rows'].items():
        b=base['stores']['rows'][k]
        assert b['finished'] and r['finished'] and r['answers']==b['answers']
        assert b['valid']==r['valid'] and r['wrong']==k.startswith('opening_long')
        if r['wire']!=b['wire']:
            assert b['wrong'] and not r['bought'] and r['wire'][:-1]==b['wire'][:-1]
            assert r['wire'][-1][0]=='decline' and r['requests']==b['requests']+5
            assert r['phases']==b['phases']+['loop']*5
            assert round((r['usd']-b['usd'])*1e6)==750
            costs.append(k)
        else:
            assert r['requests']==b['requests'] and r['usd']==b['usd']
    assert sorted(costs)==['insist_long/13','partial_long/13','reply_long/13']
    authority=out('authority21')
    assert authority['source']==authority['distribution']
    assert authority['source']['sha256']==builder.PIN and authority['v20']['sha256']==v.PIN
    check(authority['v20']['totals'],valid=12,wrong=8,done=36)
    check(authority['source']['totals'],n=36,done=36,valid=12,wrong=0,lost=0,added=0,changed=8,extra=0)
    for k,r in authority['source']['rows'].items():
        b=authority['v20']['rows'][k]
        assert r['valid']==r['eligible']==b['valid']
        assert r['seen'] and r['messages']<=b['messages']
        if r['valid']:assert r['granted']
        if r['wire']!=b['wire']:
            assert b['wrong'] and k.startswith(('revise/','truncated/','stale/'))
            assert r['wire'][-1][0]=='decline' and r['wire'][:-1]==b['wire'][:len(r['wire'])-1]
    return dict(refresh=live['source']['totals'],ambiguous=changed,stores=new['stores']['totals'],
                approval=authority['source']['totals'],
                extra_requests_in=costs,payment=new['payment']['totals'],remaining_repeats=left)


def verify():
    result=dict(identity=identity(),retained=retained(),independent=new_cases())
    result['evidence']={str(path.relative_to(HERE)):digest(path) for path in HERE.rglob('*')
                        if path.suffix in ('.py','.json') and path.name!='verified.json'}
    return result


if __name__=='__main__':
    print(json.dumps(verify(),sort_keys=True,indent=2))
