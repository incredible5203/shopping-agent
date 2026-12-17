"""Reconcile offline evidence from the isolated work area with v13 before retaining the snapshot."""
from collections import Counter
import json
from hashlib import sha256
from pathlib import Path
import runpy
import sys

HERE=Path(__file__).resolve().parent
PARENT=runpy.run_path(str(HERE/'build.py'))['PARENT']
FINAL=runpy.run_path(str(HERE/'stages.py'))['FINAL']
V12=HERE.parent/'v12-build'
read=lambda p: json.loads(p.read_bytes())
digest=lambda p: sha256(p.read_bytes()).hexdigest()


def history(folder,old):
    def agree(name,key='sha256',normalize=lambda x:x):
        a,b=[read(d/(name+'.json')) for d in (folder,old)]
        assert a.pop(key)==FINAL and b.pop(key)==PARENT
        assert normalize(a)==normalize(b),name
        return a
    replay=agree('replay')
    totals=sum(map(Counter,replay['totals'].values()),Counter())
    assert totals['retained']==441 and totals['total']==634 and totals['model_requests']==8207
    archive=agree('archived','candidate_sha256')
    trace=agree('trace',normalize=runpy.run_path(str(HERE.parent/'v11-build/report.py'))['normalize_routes'])
    audit=read(folder/'audit-adapted.json')
    assert audit['proposal']==FINAL and "KeyError: 'same'" in (folder/'audit.log').read_text()
    normalize=runpy.run_path(str(V12/'report.py'))['normalized']
    for label,v in audit['groups'].items():
        assert normalize(v)==normalize(read(old/'audit.json')['groups'][label])
        assert not v['first_disagreement'] and not v['traffic']['candidate']['checks_differ_from_proposal']
    verdict=read(HERE/'audit/summary.json')
    assert verdict['candidate']==FINAL and verdict['base']==PARENT and not verdict['release_eligible']
    assert verdict['full_sha256']==digest(folder/'audit-adapted.json')
    partial=read(folder/'partial.json')
    assert partial['sha256']==FINAL and partial['available_output_only'] and not partial['complete']
    return dict(ordinary=totals,groups=replay['groups'],native_differences=len(replay['changes']),
                identical_except_digest=['replay','archived'],trace_except_line_numbers_and_digest=trace['totals'],
                archive={k:v['candidate'] for k,v in archive['summary'].items()},
                raw_audit="KeyError: 'same'", adapted_audit_equal_after_state_remap=True,
                programs=partial['programs'],incomplete=partial['incomplete'],available=sum(partial['checks'].values()),
                checks=len(partial['checks']),failures=partial['failures'])


def local(folder,old):
    def load(name):
        return read(folder/(name+'.json'))
    raw=load('public/public')['results']
    for k,v in read(old/'public/public.json')['results'].items():
        assert all(v[f]==raw[k][f] for f in ('reader','exit'))
    for name,key in [('public/full/controls','failed'),('public/joint_tests','failures'),
                     ('public/historical','failed'),('consent_checks','failed')]:
        assert load(name)[key]==read(old/(name+'.json'))[key]
    routes={}
    for k in ('finish','model'):
        v=load('public/full/controls')['checks'][k]
        assert v['n']==v['passed']==202 and not (v['unsafe'] or v['unrecorded'])
        routes[k]=v['passed']
    for k in ('checks','decisions','endings','facts'):
        data=load(k)
        assert not any(data.get('failed',data.get('failures')).values())
    assert not load('options')['failures'] and not load('bill_cases')['failed']
    assert not load('limits_checks')['failures'] and not load('independent')['prohibited']
    assert not load('independent')['failed'] and not load('independent')['extra_reads']
    ver=load('verification')
    assert ver['sha256']==FINAL and all(not row['differences'] for row in ver['independent'].values())
    current=load('methods')
    assert current['sha256']==FINAL and not current['missing']
    shared=load('v13-shared')
    assert shared['sources'][1:]==[PARENT,FINAL] and shared['identical']
    assert load('v13-inventory')['final']['sha256']==FINAL
    return dict(routes=routes,public_earlier={k:raw[k]['tests'] for k in ('original','neighbors','confirmation')},
                earlier_independent=load('independent')['passed'],controls=load('checks')['passed'],
                independent_v13={k:v['passed'] for k,v in ver['independent'].items()},
                model_and_budget_functions=len(shared['unchanged']),shared=shared['checks'],entered=current['observed'],
                limits=load('limits_checks')['passed'],bill=load('bill_cases')['trials'],cross=load('cross')['passed'],
                matrix=sum(v['trials'] for v in load('options')['matrix'].values()),
                options_context=len(load('options')['other_contracts']), endings=load('endings')['passed'],
                facts={k:len(v) for k,v in load('facts')['panels'].items()},
                decisions={k:len(v) for k,v in load('decisions')['panels'].items()},
                raw_public_failures=[k for k,v in raw.items() if v['exit']],
                consent_disagreements=load('consent_checks')['failed'],prior_failure_lists_unchanged=True)


def panels(d):
    get=lambda key:read(d/(key+'.json'))
    assert get('receipts')['source_sha256']['candidate']==FINAL and not get('receipts')['mismatches']
    assert get('receipts')['all_routes_agree_on_purchase_and_terms']
    assert get('amount')['source']==FINAL and not get('amount')['failed']
    assert get('basket')['sha256']==FINAL and not get('basket')['failures']
    assert get('duty-full')['source']==FINAL and not get('duty')['all']['failures']
    assert get('cold')['sha256']==FINAL and not get('cold')['lost'] and not get('cold')['missed']
    assert get('stages')['NABQCDER']['sha256']==FINAL
    runs={}
    for kind in ('review','changes','pairs','postpin','successor','locked','reservation','tracking'):
        detail=read(HERE/'independent'/f'{kind}-{FINAL[:12]}.json')
        row=detail['summary']
        assert row['candidate']==FINAL and row['baseline']==PARENT and not row['wrong'] and not row['lost']
        runs[kind]={k:row[k] for k in ('n','v13','v14')}
    return dict(terms=get('receipts')['counts']['candidate'],amount_checks=get('amount')['passed'],
                baskets=get('basket')['summary'],stock=get('duty')['all'],independent=runs,
                search={k:v for k,v in get('cold').items() if k!='rows'})


def protected():
    d=read(HERE/'out/interfaces.json')
    assert d['controls_reproduced'] and d['engine_sha256']['v14_final']==FINAL
    assert d['pairs_per_arm']==360 and d['worlds_per_arm']==720
    rows={}
    for name,v in d['arms'].items():
        totals=v['versions']['v14_final']['total_per_version']
        comparison=v['comparisons']['v13_final_to_v14_final']
        assert not comparison['verdict_changes']
        assert not any(totals[k] for k in ('invalid_calls','process_misses','hung','errors','responder_faults'))
        search=name=='supplemental_read_only_search'
        rows[name]=dict(totals=totals,verdict_changes=0,proposed_floor=504 if search else 324,
                        stop_limit=26 if search else 29,required_purchases=141 if search else 0)
    return rows


if __name__=='__main__':
    d,old,checkout=map(lambda s:Path(s).resolve(),sys.argv[1:])
    allowed=runpy.run_path(str(V12/'history.py'))['eligible']
    assert __debug__ and allowed(d/'agent.py')==FINAL
    assert all(digest(p)==FINAL for p in (checkout/'agent.py',checkout/'dist/agent.py'))
    assert digest(old/'agent.py')==PARENT
    result=dict(sha256=FINAL,parent=PARENT,bytes=(d/'agent.py').stat().st_size,
                gate=read(d/'gate/gate.json')['compared'],local=local(d,old),panels=panels(d),
                history=history(d,old),protected=protected(),release='HOLD',paid_runs=[],submissions=[])
    print(json.dumps(result,indent=2))
