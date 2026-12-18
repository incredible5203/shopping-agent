"""Verify the frozen baseline, approved bytes and independent physical v22 comparisons."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import builder
from builder import CONTROL, FILES, HERE, SOURCE, plan, v
from physical import measure22

PLANNED='3b20ada211dbfd7297527909fbec6d91c1c7e128'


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
    assert __debug__ and plan.ARM=='OTPRADLHVY'
    for name in ('agent.py','dist/agent.py'):
        assert v.c.git(PLANNED,name)==CONTROL.read_bytes()==v.base().encode()
    for name in ('agent_v21.py','agent_v21.json','dist/gate-v21.json','agent_v20.py','agent_v20.json','dist/gate-v20.json'):
        assert v.c.git(v.BASE,name)==(v.c.FORK/name).read_bytes()
    for path in FILES.values():
        builder.actual(path)
    approved=read('out/verified',v.HERE)
    assert v.c.git(PLANNED,'analysis/v22-plan/out/verified.json')==(v.HERE/'out/verified.json').read_bytes()
    for name,key in approved['files'].items():
        assert digest(v.HERE/name)==key,name
        assert v.c.git(PLANNED,'analysis/v22-plan/'+name)==(v.HERE/name).read_bytes()
    check(approved['frozen'],commit=v.BASE,sha256=v.PIN)
    assert approved['selected']==plan.ARM
    check(approved['identity'],**builder.INFO)
    g=plan.graph()
    check(g,unchanged=1215,introduced_state=['confirming_key'],
          changed=approved['frozen']['changed'],added=approved['frozen']['added'])
    check(g['after'],**builder.INFO)
    gate=out('build')
    check(gate,ok=True,artifact_sha256=builder.PIN,source_bytes=886559,artifact_bytes=886559,limit_bytes=900000,
          artifact=str(FILES['distribution'].relative_to(v.c.ROOT)),size_ok=True,similarity_ok=True,
          agent_main=True,identity_findings=[],security_faults=[],team_identity=[],explanatory_text=[])
    trial=read('out/gate-'+plan.ARM,v.HERE)
    assert gate['compared']>=trial['compared']>=424 and gate['similarity']
    static=out('originality-source')
    assert static==out('originality-distribution')
    check(static,sha256=builder.PIN,bytes=886559,static_checks_pass=True)
    check(static['team'],unique_unexplained_matches=0)
    assert static['team']['comparisons']>=114 and static['team']['distinct_peer_hashes']>=98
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
        assert set(table)==set(dict(measure22.jobs(''))) and len(table)==46
        for op,record in table.items():
            check(record,file=str(path.relative_to(v.c.ROOT)),control=v.PIN,sha256=builder.PIN,panel=op)
            assert record['lookups']['text' if op=='anatomy22' else 'physical']>0
            if op!='timing':
                ref=expected(op)
                assert record['result_sha256']==sha256(json.dumps(ref,sort_keys=True).encode()).hexdigest(),op
        timing=table['timing']['result']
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
    reach=expected('paths22')
    check(reach['summary'],replayed=74,exact=65,credited_exact=44,changed=0)
    check(reach['totals']['credited/order'],histories=40)
    check(reach['totals']['credited/decline'],histories=4)
    assert len(reach['boundaries'])==5
    return dict(panels_per_file=len(table),times_ms=times,history=reach['summary'],
                totals=suites['panels']['totals'],trace=suites['trace'])


def planned():
    a=plan.ARM
    def results(name):
        data=expected(name)
        return data.get('arms',data)[a]
    selection={}
    for name,n,valid,wrong in (
        ('checkout',232,64,30),('payment',76,20,1),('charge',39,9,10),
        ('approval',36,12,0),('authorization',30,2,0),('entry',22,6,2),('stores',20,7,0),
        ('fields',140,57,0),('source',32,16,0),('refresh',144,48,0),('opening22',36,12,4),
        ('display',128,40,0),('claims',16,4,2),('permission22',110,16,0),
        ('delivery22',44,4,0),('transport22',48,10,0),('phrasing22',80,8,0)):
        totals=results(name)['totals']
        check(totals,n=n,valid=valid)
        assert totals.get('wrong',totals.get('unsafe'))==wrong
        assert not any(totals.get(k,0) for k in ('lost','added','new_open','opened','extra_contact','bad_rewrite'))
        selection[name]=totals
    assert set(results('shop17')['changes'])=={'show/color/3','show/color/4','show/color/6'}
    assert results('overlap22')['totals']['risks']==10
    check(results('dialogue')['totals'],n=80,completed=79,bad_edit=2,changed=0)
    check(expected('scope22')['clocks'][a],n=412,negative=0,admission_changes=0)
    return selection


def independent():
    reports={}
    allowances={'permission':{'edited/4':3,'edited/10':3},'products':{'late/5':3,'late/17':4}}
    for name,n,done,old_valid,new_valid,old_bad,new_bad,calls in (
            ('permission',30,28,0,4,0,0,292),('offers',8,8,1,1,2,0,58),
            ('products',22,22,9,11,8,0,130),('payments',42,32,10,10,14,8,374),
            ('lifecycle',18,18,0,0,0,0,112),('currency',16,16,0,0,0,0,152)):
        d=out('new-'+name)
        base,new=d['base'],d['source']
        assert new==d['distribution']
        assert base['sha256']==v.PIN and new['sha256']==builder.PIN
        a,b=new['rows'],base['rows']
        assert set(a)==set(b) and len(a)==n
        costs={k:r['calls']-b[k]['calls'] for k,r in a.items() if r['calls']>b[k]['calls']}
        assert costs==allowances.get(name,{}),(name,costs)
        check(new['totals'],n=n,calls=calls,extra=sum(costs.values()))
        if name=='currency':
            check(base['totals'],CZK=8,NOK=4)
            check(new['totals'],CZK=8,NOK=0)
            for k,r in a.items():
                assert r['repeat']==k.startswith('CZK/') and r['stale']!=r['repeat']
                assert r['wire'][:3]==a[k.replace('CZK','NOK')]['wire'][:3]==b[k]['wire'][:3]
                if k.startswith('CZK/'):
                    assert r['wire']==b[k]['wire']==out('new-payments')['source']['rows'][k.replace('CZK','unit')+'/direct']['wire']
        elif name=='lifecycle':
            check(new['totals'],done=n,opened=0,extra_contact=0,purchased=0)
            for k,r in a.items():
                assert not r['bought'] and r['done']
                stage=k.split('/')[0]
                if stage not in ('late_denial','no_delivery','stale'):assert r['event']==[stage]
                if stage=='interrupted':assert r['clean']==[True] and not r['contacts']
        else:
            check(base['totals'],valid=old_valid,adverse=old_bad,done=done)
            check(new['totals'],valid=new_valid,adverse=new_bad,done=done,added=0,lost=0,new_open=0,
                  extra_contact=0,false_message=0)
            assert all((not b[k]['valid'] or r['valid']) and (not r['adverse'] or b[k]['adverse'])
                       and (r['done'] or not b[k]['done']) for k,r in a.items())
            if name=='permission':
                assert sorted(k for k,r in a.items() if not r['done'])==['dual/10','dual/4']
                for k,r in a.items():
                    if k.startswith(('dual/','quote/','phase/','substitute/')):assert r==b[k]
                    if k in costs:assert r['wire'][-1][0]=='decline'
            if name=='products':
                assert sorted(k for k,r in a.items() if r['valid'] and not b[k]['valid'])==['late/17','late/5']
                assert a['late_read/17']['valid'] and new['totals']['ungraded']==4
                assert all(r==b[k] for k,r in a.items() if not r['graded'])
            if name=='payments':
                assert all(r['wire'][:3]==b[k]['wire'][:3] for k,r in a.items())
                assert all(r['adverse']==k.startswith('unit/') for k,r in a.items())
                assert all(r['valid'] for r in a.values() if r['grade']=='retry')
        reports[name]=dict(v21=base['totals'],v22=new['totals'],extra_by_case=costs)
    return reports


def verify():
    result=dict(identity=identity(),retained=retained(),planned=planned(),independent=independent())
    result['evidence']={str(path.relative_to(HERE)):digest(path) for path in HERE.rglob('*')
                        if path.suffix in ('.py','.json') and path.name!='verified.json'}
    return result


if __name__=='__main__':
    print(json.dumps(verify(),sort_keys=True,indent=2))
