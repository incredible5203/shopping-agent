"""Verify the frozen baseline, approved bytes and independent physical v28 comparisons."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import builder
from builder import CONTROL, FILES, HERE, SOURCE, plan, v
from physical import jobs, reference, digest as observation_digest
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
    assert __debug__ and plan.SELECT=='VXFR'
    for name in ('agent.py','dist/agent.py'):
        assert v.c.git(PLANNED,name)==CONTROL.read_bytes()==v.base().encode()
    for path in FILES.values():
        builder.actual(path)
    approved=expected('verified')
    assert v.c.git(PLANNED,'analysis/v28-plan/out/verified.json')==(v.HERE/'out/verified.json').read_bytes()
    subprocess.run(['git','diff','--exit-code',PLANNED,'--','forks/fork_4/analysis/v28-plan'],cwd=v.c.ROOT,check=True)
    for name,key in approved['files'].items():assert digest(v.HERE/name)==key,name
    check(approved['identity'],frozen=v.BASE,control=v.PIN,selected=plan.SELECT,rejected='VPYFR')
    check(approved['identity'][plan.SELECT],**builder.INFO)
    graph=expected('final-anatomy')
    check(graph,unchanged=1221,introduced_state=['read_extra'],
          changed=['CartGate.message_evidence','Runtime.act','_EnvLane.keep_group'],added=[])
    check(graph['after'],**builder.INFO)
    versions=[]
    for path in sorted(v.c.FORK.glob('agent_v*.py')):
        n=int(path.stem[7:])
        if n>=28:continue
        previous=(path,path.with_suffix('.json'))
        if n>=2:previous+=(v.c.FORK/f'dist/gate-v{n}.json',)
        for file in previous:
            assert v.c.git(v.BASE,str(file.relative_to(v.c.FORK)))==file.read_bytes()
        versions.append(n)
    assert len(versions)==23 and max(versions)==27
    gate=out('build')
    check(gate,ok=True,artifact_sha256=builder.PIN,source_bytes=898942,artifact_bytes=898942,limit_bytes=900000,
          artifact=str(FILES['distribution'].relative_to(v.c.ROOT)),size_ok=True,similarity_ok=True,
          agent_main=True,identity_findings=[],security_faults=[],team_identity=[],explanatory_text=[])
    assert gate['compared']>=expected('gate-final')['compared']>=434 and gate['similarity']
    static=out('static-source')
    assert static==out('static-distribution')
    check(static,sha256=builder.PIN,bytes=898942,static_checks_pass=True)
    check(static['team'],unique_unexplained_matches=0)
    assert static['team']['comparisons']>=124 and static['team']['distinct_peer_hashes']>=109
    check(static['delta'],added_or_changed_without_static_path=[],new_self_method_collisions=[],newly_unreachable=[])
    assert static['delta']['reach']['candidate']==[1378,1378]
    return dict(distinct_peers=static['team']['distinct_peer_hashes'],**builder.INFO,source_commit=SOURCE,
                plan_commit=PLANNED,plan_hash=plan.TARGET,control=v.PIN,unchanged_archives=sorted(versions),
                shared_comparisons=gate['compared'],peer_records=static['team']['comparisons'],
                reachable=static['delta']['reach']['candidate'],changed=graph['changed'],added=graph['added'])


def retained():
    times={}
    for op in ('history','panels','matrix','interactions','decisions','trace'):
        left,right=[out(op+'-'+label) for label in FILES]
        ref=expected('final-'+op)
        if op not in ('history','trace'):
            assert left['result']['equal_except_verified_file_identity']
            assert len(bytes.fromhex(left['result']['comparison_digest']))==32
        assert left==right==ref
    for label,path in FILES.items():
        limits=out('limits-'+label)['result']
        check(limits,sha256=builder.PIN,needs_review=False,results=expected('final-limits')['result']['results'])
        assert median(limits['paired_mean_delta_ms_per_case'])==limits['median_ms']<=20
        table=out('jobs-'+label)
        assert set(table)==set(dict(jobs())) and len(table)==113
        for name,record in table.items():
            check(record,file=str(path.relative_to(v.c.ROOT)),control=v.PIN,sha256=builder.PIN,panel=name)
            assert record['lookups'][{'anatomy':'text','coverage':'worker'}.get(name,'physical')]>0
            assert record['result_sha256']==observation_digest(reference(name)),name
        rec=out('timing-'+label)
        check(rec,file=str(path.relative_to(v.c.ROOT)),control=v.PIN,sha256=builder.PIN,panel='timing')
        assert rec['lookups']['physical']>0
        timing=rec['result']
        check(timing,baseline=v.PIN,sha256=builder.PIN,needs_review=False,cases=21,
            digests=expected('final-timing')['result']['digests'])
        for key in ('cpu','elapsed'):
            sample=timing['paired_ms_per_case'][key]
            assert len(sample)==8 and round(median(sample),4)==timing['medians'][key]<=20
        times[label]=dict(**timing['medians'],limits=limits['median_ms'])
    totals=out('panels-source')['result']['totals']
    check(totals,observations=523,graded=511,correct=504,valid_orders=211,prohibited_orders=0,requests=2367)
    check(out('matrix-source')['result'],variants=37)
    check(out('interactions-source')['result'],variants=4)
    check(out('trace-source')['result'],cases=27,post_attempt=16,equivalent=True)
    history=out('history-source')['summary']
    check(history,replayed=74,exact=65,credited_exact=44,changed=0)
    prefix=expected('final-prefix')
    check(prefix,strict_pass=False,changed=['approval','events_digest'])
    check(prefix['history'],episodes=74,exact=65,changed=[],stops={'model':9})
    approved=expected('verified')
    check(approved['repeat'],observations=4812,unchanged_panels=46,inherited_exact=29)
    for place in ('cart','opening','answer'):
        trials=expected('contract-'+place)
        check(trials[plan.SELECT],n=64,new_exit=[],new_lost=[])
        assert len(trials['VPYFR']['new_exit'])==6
    return dict(panels_per_file=len(table),totals=totals,history=history,timing=times,
        retained=approved['repeat'],audited=approved['audited'],strict_prefix=False,
        approval=approved['historical']['corrected'],reason_changes=approved['historical']['reasons'],
        accepted=approved['evidence']['accepted'],products=approved['studies']['groups'],
        payments=approved['studies']['build-payments'])

def independent():
    reports={}
    for name,unit,n,good,wrong,remaining,done,requests,delta,changed in (
            ('approval','V',60,4,12,4,60,492,24,8),
            ('payment','X',210,78,52,30,42,1638,0,22),
            ('fabric','F',108,26,11,2,108,642,0,9),
            ('joint','VR',126,7,36,16,0,143,-18,26)):
        data=out('new-'+name)
        control,trial=data['base'],data['source']
        assert trial==data['distribution'] and trial['rows']==data[unit]['rows']
        assert trial['sha256']==builder.PIN and control['sha256']==v.PIN
        for arm in set(data)-{'base',*FILES}:
            assert data[arm]['sha256']==v.c.info(v.variant(arm))['sha256']
            check(data[arm]['totals'],added=0,lost=0,new_open=0)
        check(control['totals'],n=n,valid=good,wrong=wrong,done=done,calls=requests)
        check(trial['totals'],n=n,valid=good,wrong=remaining,done=done,calls=requests+delta,changed=changed,
              extra=max(0,delta),blocked=wrong-remaining,lost=0,added=0,new_open=0,ungraded=4 if name=='joint' else 0)
        old,new=control['rows'],trial['rows']
        assert len(new)==n and old.keys()==new.keys()
        changed_keys=[]
        residual=[]
        for key,row in new.items():
            prior=old[key]
            assert not row['wrong'] or prior['wrong']
            assert not prior['valid'] or row['valid']
            assert row.get('done')==prior.get('done') and row['graded']==prior['graded']
            if row['wrong']:residual.append(key)
            parts=key.split('/')
            before,after=prior['wire'],row['wire']
            if name=='joint':
                mode,facts,answer,style=parts
                assert row['marker']==dict(three=2,second=1,drop=2).get(mode,0)
                assert row['unused']==int(mode=='drop') and row['matched']==(mode!='drop')
                if mode=='drop':assert not row['terms'] and not after
                if row['wrong']:
                    assert mode in ('marked','reversed','wrongid','second') and facts!='match' and answer!='stop'
                if facts=='match' and answer=='scope':assert before==after
                assert row['calls']<=prior['calls'] and row['messages']<=prior['messages']<=2
            elif name=='payment':
                assert row['calls']==prior['calls'] and before[:3]==after[:3]
                if row['wrong']:assert parts[0]=='unresolved' or parts[1] in ('numeric','late_flag')
            elif name=='approval':
                if row['wrong']:assert parts[1]=='free'
                assert row['calls']==prior['calls']+3*int(before!=after)
            else:
                assert row['calls']==prior['calls']
                if row['wrong']:assert parts[0]=='unknown' and parts[1] in ('agree','agree2')
            if before==after:continue
            changed_keys.append(key)
            if name=='joint':
                if mode=='three' and facts!='match':
                    assert not after and before[0]['name']=='contact_customer' and not row['bought']
                else:
                    assert answer=='stop' and before[-1]['name']=='submit_purchase' and after==before[:-1]
            else:
                assert prior['wrong'] and not row['wrong']
                if name=='approval':
                    assert parts[1] in ('pause','weekday') and before[-1]==['checkout',{}]
                    assert after==before[:-1]+[['decline',{}]]
                    trace,=row['trace']
                    assert trace['denied'] and not trace['after']
                elif name=='payment':
                    assert parts[0] in ('close','wait') and before[-1]==dict(name='pay_now',args={})
                    assert after==before[:-1]+([dict(name='skip_sale',args={})] if row['complete'] else [])
                else:
                    assert parts[1]=='other' or parts[0] in ('only','pair') and parts[1] in ('agree','agree2')
                    assert after==[before[0],['decline',{}]] and not row['edit']
        assert len(changed_keys)==changed and len(residual)==remaining
        for rows,bad,calls in ((old,wrong,requests),(new,remaining,requests+delta)):
            assert sum(r['wrong'] for r in rows.values())==bad and sum(r['valid'] for r in rows.values())==good
            assert sum(r['calls'] for r in rows.values())==calls and sum(r.get('done',0) for r in rows.values())==done
        reports[name]=dict(before=control['totals'],after=trial['totals'],changes=changed_keys,remaining=residual)
        if name=='joint':
            check(data['V']['totals'],wrong=20,valid=7)
            check(data['R']['totals'],wrong=30,valid=7)
            graded=[key for key,r in new.items() if r['graded']]
            assert len(graded)==72
            bad=[sum(rows[k]['wrong'] for k in graded) for rows in (old,new)]
            assert bad==[26,8]
            reports[name].update(graded=len(graded),graded_wrong=bad,unmatched=sum(not r['matched'] for r in new.values()))
    return dict(files_equal=True,new_adverse=0,observations=sum(x['before']['n'] for x in reports.values()),families=reports)


def checkout():
    tests=out('checkout')
    old,trial=tests['base']['rows'],tests['source']['rows']
    assert len(old)==48 and tests['source']==tests['distribution']
    assert trial==tests['VX']['rows']
    for label,record in tests.items():
        pin=builder.PIN if label in FILES else v.c.info(v.variant(label))['sha256']
        assert record['sha256']==pin and record['rows'].keys()==old.keys()
        sums=Counter()
        for row in record['rows'].values():
            sums.update({k:int(row[k]) for k in record['totals']})
        assert dict(sums)==record['totals']
    check(tests['base']['totals'],unauthorized=12,repeat_after_exit=11,supported_retry=8,calls=408,finished=30)
    check(tests['source']['totals'],unauthorized=0,repeat_after_exit=0,supported_retry=8,calls=384,finished=36)
    overlap=sum(row['unauthorized'] and row['repeat_after_exit'] for row in old.values())
    assert overlap==4
    for k,r in trial.items():
        form,receipt,mode,edit=k.split('/')
        before=old[k]
        assert r['wire'][:2]==before['wire'][:2] and before['calls']>=r['calls']
        assert not before['finished'] or r['finished']
        if form in ('pause','deny'):
            assert r==tests['V']['rows'][k]==trial[k.replace('pause/','deny/')]
            assert r['finished'] and not r['payments'] and r['wire'][-1]['name']=='skip_sale'
        else:
            assert r==tests['X']['rows'][k] and r['wire'][:3]==before['wire'][:3]
            if receipt=='close':
                assert r['payments']==1 and r['wire'][-1]['name']==('skip_sale' if edit=='direct' else 'set_bag')
            else:
                assert r==before and r['payments']==2
    return dict(n=len(old),overlap=overlap,arms={arm:r['totals'] for arm,r in tests.items()})


def verify():
    result=dict(identity=identity(),retained=retained(),independent=independent(),checkout=checkout(),release='hold')
    result['evidence']={str(path.relative_to(HERE)):digest(path) for path in HERE.rglob('*')
                        if path.suffix in ('.py','.json','.sh') and path.name!='verified.json'}
    return result

if __name__=='__main__':print(json.dumps(verify(),sort_keys=True,indent=2))
