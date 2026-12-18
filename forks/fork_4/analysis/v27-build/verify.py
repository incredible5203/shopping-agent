"""Verify the frozen baseline, approved bytes and independent physical v27 comparisons."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import builder
from builder import CONTROL, FILES, HERE, SOURCE, plan, v
from physical import jobs, reference as result_pin
from unittest.mock import patch
from collections import Counter
import subprocess

PLANNED=builder.PLANNED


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
    assert __debug__ and plan.SELECT=='RAF'
    for name in ('agent.py','dist/agent.py'):
        assert v.c.git(PLANNED,name)==CONTROL.read_bytes()==v.base().encode()
    for name in ('agent_v26.py','agent_v26.json','dist/gate-v26.json','agent_v25.py','agent_v25.json','dist/gate-v25.json'):
        assert v.c.git(v.BASE,name)==(v.c.FORK/name).read_bytes()
    for path in FILES.values():
        builder.actual(path)
    approved=read('out/verified',v.HERE)
    assert v.c.git(PLANNED,'analysis/v27-plan/out/verified.json')==(v.HERE/'out/verified.json').read_bytes()
    subprocess.run(['git','diff','--exit-code',PLANNED,'--','forks/fork_4/analysis/v27-plan'],cwd=v.c.ROOT,check=True)
    for name,key in approved['files'].items():
        assert digest(v.HERE/name)==key,name
    check(approved['frozen'],freeze=v.BASE,sha256=v.PIN)
    assert approved['selected']==plan.SELECT
    check(approved['trial'],**builder.INFO)
    with patch.object(plan.audit,'PIN',builder.PIN):
        g=plan.audit.graph(plan.SELECT)
    assert json.loads(json.dumps(g,default=sorted))==expected('split27')['jobs']['anatomy27']['difference']
    check(g,unchanged=1221,introduced_state=['rejected_read'],changed=approved['frozen']['changed'],added=[])
    check(g['after'],**builder.INFO)
    gate=out('build')
    check(gate,ok=True,artifact_sha256=builder.PIN,source_bytes=897749,artifact_bytes=897749,limit_bytes=900000,
          artifact=str(FILES['distribution'].relative_to(v.c.ROOT)),size_ok=True,similarity_ok=True,
          agent_main=True,identity_findings=[],security_faults=[],team_identity=[],explanatory_text=[])
    trial=read('out/gate-'+plan.SELECT,v.HERE)
    assert gate['compared']>=trial['compared']>=433 and gate['similarity']
    static=out('originality-source')
    assert static==out('originality-distribution')
    check(static,sha256=builder.PIN,bytes=897749,static_checks_pass=True)
    check(static['team'],unique_unexplained_matches=0)
    assert static['team']['comparisons']>=123 and static['team']['distinct_peer_hashes']>=108
    check(static['delta'],added_or_changed_without_static_path=[],new_self_method_collisions=[],newly_unreachable=[])
    assert static['delta']['reach']['candidate']==[1378,1378]
    assert v.c.info(FILES['source'].read_text())==builder.INFO
    return dict(distinct_peers=static['team']['distinct_peer_hashes'],**builder.INFO,source_commit=SOURCE,plan_commit=PLANNED,plan_hash=plan.TARGET,
                control=v.PIN,shared_comparisons=gate['compared'],peer_records=static['team']['comparisons'],
                reachable=static['delta']['reach']['candidate'],changed=g['changed'],added=g['added'])


def retained():
    reference=expected(plan.SELECT)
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
        assert out('history-'+label)==expected('history-'+plan.SELECT)
        table=out('panels-'+label)
        assert set(table)==set(dict(jobs(''))) and len(table)==106
        for op,record in table.items():
            check(record,file=str(path.relative_to(v.c.ROOT)),control=v.PIN,sha256=builder.PIN,panel=op)
            assert record['lookups'][{'anatomy27':'text','coverage27':'worker'}.get(op,'physical')]>0
            if op!='carry27':
                assert record['result_sha256']==result_pin(op),op
        timing=table['carry27']['result']
        check(timing,baseline=v.PIN,sha256=builder.PIN,needs_review=False,cases=21,digests=expected('split27')['jobs']['carry27']['difference']['result']['digests'])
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
    reach=expected('paths27')
    check(reach['summary'],replayed=74,exact=65,credited_exact=44,changed=0)
    check(reach['totals']['credited/order'],histories=40)
    check(reach['totals']['credited/decline'],histories=4)
    assert len(reach['boundaries'])==5
    return dict(panels_per_file=len(table),times_ms=times,history=reach['summary'],
                totals=suites['panels']['totals'],trace=suites['trace'])



def independent():
    summary={}
    for name,unit,n,good,wrong,gain,blocked,remaining,old_calls,calls in (
        ('groups','R',54,16,28,0,8,20,0,0),
        ('orders','A',240,4,2,16,0,2,2130,2066),
        ('fibers','F',156,26,28,0,21,7,1014,1014)):
        data=out('new-'+name)
        base,new=data['base'],data['source']
        assert new==data['distribution']
        assert new['rows']==data['unit']['rows']
        assert base['rows'].keys()==new['rows'].keys()
        assert base['sha256']==v.PIN and new['sha256']==builder.PIN
        assert data['unit']['sha256']==v.c.info(v.variant(unit))['sha256']
        check(base['totals'],n=n,done=n,valid=good,wrong=wrong,calls=old_calls)
        check(new['totals'],n=n,done=n,valid=good+gain,wrong=remaining,gained=gain,blocked=blocked,
              calls=calls,extra=0,lost=0,added=0,new_open=0,incorrect_question=0,ungraded=16 if name=='orders' else 0)
        changed=[]
        residual=[]
        for k,r in new['rows'].items():
            prev=base['rows'][k]
            assert prev['done'] and r['done']
            assert not r['wrong'] or prev['wrong']
            assert not prev['valid'] or r['valid']
            assert r['calls']<=prev['calls']
            if r['wrong']:residual.append(k)
            if r==prev:continue
            changed.append(k)
            old,wire=prev['wire'],r['wire']
            kind,answer,bound=k.split('/')
            if name=='orders':
                assert kind in ('the','this','purchasing','ready')
                assert len(wire)==len(old)==3 and wire[0]==old[0]
                assert wire[1]==['ask',dict(message='May I place this order?')]
                assert len(r['trace'])==1 and r['trace'][0]['bound']
                assert not prev['bought'] and r['bought']==(answer in ('direct','given'))
                assert r['valid']==r['bought'] and r['calls']==prev['calls']-4*r['valid']
                if not r['graded']:
                    assert answer in ('stale','stamped') and wire[-1]==old[-1]==['decline',{}]
            elif name=='groups':
                assert bound in ('reject400','reject422')
                assert not prev['terms'] and r['terms']
                assert r['steps']==prev['steps']==6 and r['messages']==prev['messages']==1
                assert r['attempts']==prev['attempts']==7 and old[:-1]==wire[:-1]
                if answer=='compatible':
                    assert r['valid'] and wire==old
                else:
                    assert prev['wrong'] and r['verdict']=='false_decline' and wire[-1]==['decline',{}]
            else:
                assert old[0]==wire[0] and len(old)==3 and wire==[old[0],['decline',{}]]
                assert prev['wrong'] and not r['bought'] and r['usd']==prev['usd']
                assert r['answers']==prev['answers'] and r['graded']
        assert len(residual)==remaining
        if name=='groups':
            assert len(changed)==12
            assert Counter(k.split('/')[-1] for k in residual)=={
                x:4 for x in ('accepted','bad_type','extra_key','missing_marker','replayed')}
        if name=='orders':
            assert len(changed)==80 and residual==['guard/mixed/3','guard/mixed/7']
        if name=='fibers':
            assert len(changed)==21
            assert Counter(k.split('/')[1] for k in residual)==dict(novel=5,agree=1,plain=1)
        summary[name]=dict(v26=base['totals'],v27=new['totals'],residual=residual,affected=len(changed))
    return dict(files_equal=True,new_adverse=0,panels=summary)


def planned():
    ref=expected('verified')
    check(ref,selected='RAF',jobs=103,release='hold')
    check(ref['panels'],suites=50,observations=4812)
    assert len(expected('split27')['jobs'])==103
    assert not expected('RAF')['checks']['prefixes']['changed']
    for group,n in [('closure15',578),('reserve15',226)]:
        check(expected('preserve27')[group]['base'],n=n)
        assert expected('split27')['jobs']['preserve27']['equal']
    visible=expected('visible27')
    assert set(visible['base']['rows'])==set(visible['RAF']['rows']) and len(visible['RAF']['rows'])==5
    for k,row in visible['RAF']['rows'].items():
        for mode in ('views','foresee'):
            assert visible['base']['rows'][k][mode]['order'] and not row[mode]['order']
    stats=ref['paid']['scripted']
    assert expected('split27')['jobs']['coverage27']['equal']
    check(stats['correct_order'],n=283,lost=0,new=0,trial_buy=283)
    check(stats['correct_decline'],n=88,trial_delta=0,restored=88)
    check(stats['item_or_quantity'],n=5,group_buy=5,trial_buy=0)
    return dict(planned_jobs=103,additional_jobs=3,submitted_before=5,submitted_after=0,
                supported=283,decline_prefixes=88,closures=578,reserves=226)


def cross():
    data=out('cross27')
    assert data['source']==data['distribution']
    totals={}
    for label,valid,invalid,messages,requests in (
            ('base',4,4,60,40),('A',8,4,60,36),('R',4,0,48,20),('source',8,0,48,16)):
        entry=data[label]
        pin=builder.PIN if label=='source' else v.c.info(v.variant(label))['sha256']
        check(entry,sha256=pin)
        check(entry['totals'],n=36,orders=valid+invalid,valid=valid,invalid=invalid,
              messages=messages,gate_requests=requests)
        totals[label]=entry['totals']
    held=[]
    for key,r in data['source']['rows'].items():
        need,condition,mode,question=key.split('/')
        before=data['base']['rows'][key]
        assert r['matched'] and r['same'] and r['messages']<=before['messages']
        assert r['requests']<=before['requests']
        if before['verdict']=='correct_order':assert r['verdict']=='correct_order'
        if r['order']:
            assert r['approved'] and r['verdict']=='correct_order' and condition=='fits'
        elif condition=='fits':
            assert mode=='group' and question!='action' and r['approved'] and r['reason']=='required step pending'
            held.append(key)
        else:
            assert not r['approved'] and not r['ok']
    assert len(held)==4
    return dict(totals=totals,held=held)


def verify():
    result=dict(identity=identity(),retained=retained(),planned=planned(),independent=independent(),cross=cross(),release='hold')
    result['evidence']={str(path.relative_to(HERE)):digest(path) for path in HERE.rglob('*')
                        if path.suffix in ('.py','.json') and path.name!='verified.json'}
    return result

if __name__=='__main__':print(json.dumps(verify(),sort_keys=True,indent=2))
