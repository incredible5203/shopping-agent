"""Verify the frozen baseline, approved bytes and independent physical v29 comparisons."""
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
    assert __debug__ and plan.ARM=='KVFRCAQ'
    for name in ('agent.py','dist/agent.py'):
        assert v.c.git(PLANNED,name)==CONTROL.read_bytes()==v.base().encode()
    for path in FILES.values():
        builder.actual(path)
    approved=expected('verified')
    assert v.c.git(PLANNED,'analysis/v29-plan/out/verified.json')==(v.HERE/'out/verified.json').read_bytes()
    subprocess.run(['git','diff','--exit-code',PLANNED,'--','forks/fork_4/analysis/v29-plan'],cwd=v.c.ROOT,check=True)
    for name,key in approved['files'].items():assert digest(v.HERE/name)==key,name
    check(approved['identity'],freeze=v.BASE,working=v.PIN,arm=plan.ARM)
    check(approved['identity'],**builder.INFO)
    graph=expected('anatomy')
    check(graph,unchanged=1221,introduced_state=[],
          changed=['CartGate.message_evidence','Runtime.act','_EnvLane.keep_group'],added=[])
    check(graph['after'],**builder.INFO)
    versions=[]
    for path in sorted(v.c.FORK.glob('agent_v*.py')):
        n=int(path.stem[7:])
        if n>=29:continue
        previous=(path,path.with_suffix('.json'))
        if n>=2:previous+=(v.c.FORK/f'dist/gate-v{n}.json',)
        for file in previous:
            assert v.c.git(v.BASE,str(file.relative_to(v.c.FORK)))==file.read_bytes()
        versions.append(n)
    assert len(versions)==24 and max(versions)==28
    gate=out('build')
    check(gate,ok=True,artifact_sha256=builder.PIN,source_bytes=892000,artifact_bytes=892000,limit_bytes=900000,
          artifact=str(FILES['distribution'].relative_to(v.c.ROOT)),size_ok=True,similarity_ok=True,
          agent_main=True,identity_findings=[],security_faults=[],team_identity=[],explanatory_text=[])
    assert gate['compared']>=expected('gate')['compared']>=435 and gate['similarity']
    static=out('static-source')
    assert static==out('static-distribution')
    check(static,sha256=builder.PIN,bytes=892000,static_checks_pass=True)
    check(static['team'],unique_unexplained_matches=0)
    assert static['team']['comparisons']>=125 and static['team']['distinct_peer_hashes']>=110
    check(static['delta'],added_or_changed_without_static_path=[],new_self_method_collisions=[],newly_unreachable=[])
    assert static['delta']['reach']['candidate']==[1378,1378]
    return dict(distinct_peers=static['team']['distinct_peer_hashes'],**builder.INFO,source_commit=SOURCE,
                plan_commit=PLANNED,plan_hash=plan.PIN,control=v.PIN,unchanged_archives=sorted(versions),
                shared_comparisons=gate['compared'],peer_records=static['team']['comparisons'],
                reachable=static['delta']['reach']['candidate'],changed=graph['changed'],added=graph['added'])


def retained():
    times={}
    for op in ('history','panels','matrix','interactions','decisions','trace'):
        left,right=[out(op+'-'+label) for label in FILES]
        ref=expected(op)
        if op not in ('history','trace'):
            assert left['result']['equal_except_verified_file_identity']
            assert len(bytes.fromhex(left['result']['comparison_digest']))==32
        assert left==right==ref
    for label,path in FILES.items():
        limits=out('limits-'+label)['result']
        check(limits,sha256=builder.PIN,needs_review=False,results=expected('limits')['result']['results'])
        assert median(limits['paired_mean_delta_ms_per_case'])==limits['median_ms']<=20
        table=out('jobs-'+label)
        assert set(table)==set(jobs()) and len(table)==121
        for name,record in table.items():
            check(record,file=str(path.relative_to(v.c.ROOT)),control=v.PIN,sha256=builder.PIN,panel=name)
            assert record['lookups'][{'anatomy':'text','coverage':'worker'}.get(name,'physical')]>0
            assert record['result_sha256']==observation_digest(reference(name)),name
        rec=out('timing-'+label)
        check(rec,file=str(path.relative_to(v.c.ROOT)),control=v.PIN,sha256=builder.PIN,panel='timing')
        assert rec['lookups']['physical']>0
        timing=rec['result']
        check(timing,baseline=v.PIN,sha256=builder.PIN,needs_review=False,cases=21,
            digests=expected('timing')['digests'])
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
    prefix=expected('prefix')
    check(prefix,strict_pass=False,changed=['approval','events_digest'])
    check(prefix['history'],episodes=74,exact=65,changed=[],stops={'model':9})
    approved=expected('verified')
    retained=approved['retained']
    check(retained,observations=4812,paired=50,old_exact=29,prefix_strict=False,
          original_failures={'kept-challenge':153,'kept-payment15':578})
    assert len(retained['outstanding'])==14 and sum(retained['outstanding'].values())==157
    assert len(retained['old_differences'])==4
    for place in ('cart','opening','answer'):
        trials=expected('contract-'+place)
        check(trials[plan.ARM],n=64,new_exit=[],new_lost=[],changes={})
        assert len(trials['Y']['new_exit'])==6
    focused=approved['comparisons']
    assert len(focused)==17 and sum(x['after']['n'] for x in focused.values())==2803
    for key,pair in focused.items():
        trial=expected('chosen-'+key)
        assert trial['base']['totals']==pair['before'] and trial[plan.ARM]['totals']==pair['after']
        assert not any(n for k,n in pair['after'].items() if k.startswith('loss_'))
    chain=expected('chain')
    check(chain[plan.ARM],n=108,invalid_markers=[],wrong=0)
    assert len(chain['RL']['invalid_markers'])==90
    check(expected('denial'),extra_calls=144,n=162)
    paired=v.HERE.parent/'v26-eval/paired.csv'
    assert digest(paired)==approved['histories']['paid_ledger']
    for group,n in (('correct_order',283),('correct_decline',88),('item_or_quantity',5)):
        for name,section in [('accepted','summary'),('coverage','stats')]:
            data=expected(name)[section][group]
            check(data,n=n,changed=0,lost=0)
            assert data['after_buy' if name=='accepted' else 'trial_buy']==(283 if group=='correct_order' else 0)
    return dict(panels_per_file=len(table),totals=totals,history=history,timing=times,
                retained=retained,focused=focused,scripted_histories=approved['histories'])


def independent():
    import study29 as comparison
    counts={'authority':(216,72,12,18,18),'fibers':(132,22,7,26,26),
            'dispatch':(420,67,40,6,8),'payment':(90,36,0,12,12)}
    reports={}
    for name,(n,before,after,good,kept) in counts.items():
        data=out('new-'+name)
        control=data['base']
        trial=data['source']
        assert trial==data['distribution']
        check(trial,sha256=builder.PIN)
        check(control,sha256=v.PIN)
        check(control['totals'],n=n,wrong=before,valid=good)
        check(trial['totals'],n=n,wrong=after,valid=kept)
        baseline=control['rows']
        for arm,entry in data.items():
            if arm not in FILES:assert entry['sha256']==v.c.info(v.variant(arm))['sha256']
            check(entry,**comparison.compare(baseline,baseline|entry['changes']))
        selected=dict(authority='V',fibers='F',dispatch=plan.ARM,payment='V')[name]
        assert trial['digest']==data[selected]['digest']
        assert not any(n for k,n in trial['totals'].items() if k.startswith('loss_'))
        current=baseline|trial['changes']
        changes=[]
        residual=[]
        for key,row in current.items():
            old=baseline[key]
            if row['wrong']:residual.append(key)
            assert not row['wrong'] or old['wrong']
            assert not old['valid'] or row['valid']
            if name=='dispatch':
                assert row['unknown_order']==old['unknown_order']
                assert row['messages']<=old['messages']<=2 and row['calls']<=old['calls']
                assert row['remaining']>=0
                if key.startswith(('foreign/','replay/')):assert row['marker'] is None
            if name=='fibers' and '/out/' in key:
                assert row==old and not row['bought'] and row['done']
            if name=='payment':
                assert not row['repeat_after_exit'] or old['repeat_after_exit']
                assert not row['attempted']
            if row['wire']==old['wire']:continue
            changes.append(key)
            assert not row['wrong']
            parts=key.split('/')
            if name=='authority':
                assert old['wrong'] and old['bought'] and old['done'] and row['done']
                assert row['wire']==old['wire'][:-1]+[['decline',{}]]
                assert old['wire'][-1]==['checkout',{}] and row['calls']==old['calls']+3
                assert len(row['trace'])==1 and row['trace'][0]['denied'] and not row['trace'][0]['after']
                assert parts[2] in ('withdraw','wait','suspend','object','reverse')
            elif name=='fibers':
                assert old['wrong'] and row['done'] and not row['edit']
                assert row['wire']==[old['wire'][0],['decline',{}]]
                assert row['calls']==old['calls'] and row['usd']==old['usd']
                assert parts[1] in ('other','either') or parts[0] in ('single','two') and parts[1] in ('ok','polite')
            elif name=='payment':
                assert old['wrong'] and parts[0] in ('wait','withdraw')
                assert row==current['deny/'+key.split('/',1)[1]]
                assert row['finished'] and not row['payments'] and row['wire'][:2]==old['wire'][:2]
                assert row['wire'][-1]=={'name':'skip_sale','args':{}} and row['calls']<=old['calls']
            elif row['order']:
                assert parts[0] in ('fallback','triple') and parts[1:]==['matching','yes','clarify']
                assert row['approved'] and row['valid'] and row['verdict']=='correct_order' and not old['order']
                assert row['wire']==old['wire']+[{'name':'submit_purchase','args':{}}]
            else:
                assert row['verdict']=='unfinished' and row['reason']=='order not verified'
                if row['messages']<old['messages']:
                    assert parts[0] in ('two','three') and parts[1] in ('different','unknown')
                    assert row['terms'] and not row['wire'] and row['messages']==old['messages']-1
                else:
                    assert parts[2:] == ['withdraw','direct'] and old['wrong']
                    assert row['wire']==old['wire'][:-1] and old['wire'][-1]['name']=='submit_purchase'
        if name=='dispatch':
            check(trial['totals'],messages=676,calls=332,wire_changes=77,unknown_order=33)
            for unit in ('KCQ','KAQ'):check(data[unit]['totals'],valid=7,wrong=67,unknown_order=33)
            check(data['R']['totals'],valid=6,wrong=51,unknown_order=33)
            assert all(current[k]['verdict']=='item_or_quantity' for k in residual)
        if name=='payment':
            check(trial['totals'],repeat_after_exit=2,finished=72)
        if name=='authority':
            check(trial['totals'],done=n,extra_calls=180)
            assert all('/later/' in k for k in residual)
        if name=='fibers':
            check(trial['totals'],done=n)
            assert sum(r['edit'] for k,r in current.items() if '/out/' in k)==6
        reports[name]=dict(before=control['totals'],after=trial['totals'],changed=changes,remaining=residual)
    return dict(observations=sum(x[0] for x in counts.values()),files_equal=True,new_adverse=0,panels=reports)

def verify():
    result=dict(identity=identity(),retained=retained(),independent=independent(),release='hold')
    result['evidence']={str(path.relative_to(HERE)):digest(path) for path in HERE.rglob('*')
                        if path.suffix in ('.py','.json','.sh') and path.name!='verified.json'}
    return result

if __name__=='__main__':print(json.dumps(verify(),sort_keys=True,indent=2))
