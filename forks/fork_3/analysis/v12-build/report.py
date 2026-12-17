"""Reconcile raw historical and public outputs with no reclassification of older expectations."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent/'v10-build/out'
PREV = HERE.parent/'v11-build/out'
old = runpy.run_path(str(PREV.parent/'report.py'))
read, digest = old['read'], old['digest']
eligible = runpy.run_path(str(HERE/'history.py'))['eligible']


def compare_gate(folder):
    pin = eligible(folder/'agent.py')
    gate = read(folder/'gate/gate.json')
    team = read(folder/'gate/team.json')
    assert gate['artifact_sha256']==pin and gate['source_bytes']==gate['artifact_bytes']
    assert gate['compared']>=390 and all('error' not in row for row in team['rows'])
    return dict(sha256=pin,bytes=gate['artifact_bytes'],compared=gate['compared'],
                team_rows=len(team['rows']),raw_team_ok=team['ok'],remaining_private_overlap=[0,0])


def public(folder):
    pin = digest(folder/'agent.py')
    public = folder/'public'
    p = read(public/'public.json')
    assert p['sha256']==pin
    for name,row in p['results'].items():
        assert row['exit']==int(name=='recheck'),name
        if name not in ('verify','recheck','final_probe'):
            assert row.get('unchanged',True),name
    result = {}
    controls = read(public/'full/controls.json')
    assert controls['passed'] and controls['sha256']==pin
    for k in ('finish','model'):
        raw=controls['checks'][k]
        result[k]={name:raw[name] for name in ('n','passed','unsafe','unrecorded')}
        assert raw['passed']==raw['n']==202 and not raw['unsafe'] and not raw['unrecorded']
    result['legacy_losses']=controls['checks']['legacy_losses']
    for name,fields in [('bills',['tests','states']),('limits',['checks']),('intent',['tests']),
                        ('repairs',['tests']),('price_tests',['tests']),('limit_tests',['rows']),
                        ('joint_tests',['tests']),('evidence_tests',['tests']),('historical',['tests']),
                        ('terminal/terminal',['public','controls','subsequent'])]:
        raw=read(public/(name+'.json'))
        assert raw['sha256']==pin and not raw.get('failed') and not raw.get('failures')
        result[name]={k:len(raw[k]) for k in fields}
    result['d30']=p['results']['d30']['valid']
    result['earlier']={}
    for name in ('original','neighbors','confirmation'):
        row=p['results'][name]
        assert not row['failed'] and not row['unsafe']
        result['earlier'][name]=row['tests']
    legacy={}
    for name in ('verify','recheck','probe','final_probe','sanity'):
        raw=[json.loads(line) for line in (public/(name+'.log')).read_text().splitlines()]
        summary=raw.pop()
        assert summary['sha256']==pin
        before=[json.loads(line) for line in (BASE.parent/'independent'/('checkout-'+name+'.jsonl')).read_text().splitlines()[:-1]]
        assert len(raw)==len(before)
        gained, lost, changes, remaining = [],[],[],[]
        for i,(a,b) in enumerate(zip(before,raw)):
            case=b.get('case',i)
            assert a.get('case',i)==case
            if a!=b:
                changes.append(case)
                assert a['result']!='pass' or b['result']=='pass',case
                assert not b.get('observed'),case
            if a['result']!=b['result']:
                (gained if b['result']=='pass' else lost).append(case)
            if b['result']!='pass':
                remaining.append(case)
        legacy[name]=dict(counts=summary['counts'],gained=gained,lost=lost,remaining=remaining,changed=changes)
    result['historical_independent']=legacy
    assert sum(r['counts'].get('pass',0) for r in legacy.values())==278
    panel=read(folder/'checks.json')
    assert panel['sha256']==pin and not any(panel['failed'].values())
    result['review']=panel['passed']
    independent=read(folder/'independent.json')
    assert independent['sha256']==pin and independent['passed']==42 and not independent['prohibited'] and not independent['extra_reads']
    result['fresh']={k:v for k,v in independent.items() if k!='traces'}
    checks=read(folder/'consent_checks.json')
    limits=read(folder/'limits_checks.json')
    bills=read(folder/'bill_cases.json')
    assert checks['sha256']==limits['sha256']==bills['source']==pin
    assert not checks['failed'] and not limits['failures'] and not bills['failed']
    result['added']=dict(bills=bills['trials'],states=len(bills['states']),limits=limits['passed'],consent=len(checks['checks']))
    return result


def normalized(group):
    # Proposal signatures include the variant details starting at C. Compare every
    # other state field and reconstruct its references in the original event sequence.
    def key(state):
        return sha256(json.dumps(state,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
    states = group['states']
    reduced = {k:{name:v for name,v in row.items() if name!='proposal'} for k,row in states.items()}
    refs = {k:key(row) for k,row in reduced.items()}
    def walk(v):
        if isinstance(v,dict):
            return {k:walk(x) for k,x in v.items()}
        if isinstance(v,list):
            return list(map(walk,v))
        if isinstance(v,str):
            return refs.get(v,v)
        return v
    out = walk({k:v for k,v in group.items() if k!='states'})
    out['states'] = sorted(reduced.values(),key=key)
    return out


def history(folder,full):
    pin = eligible(folder/'agent.py')
    for name,field in [('replay','sha256'),('archived','candidate_sha256')]:
        newer,earlier = [read(p/(name+'.json')) for p in (folder,BASE)]
        assert newer.pop(field)==pin and earlier.pop(field)==read(BASE/'summary.json')['sha256']
        assert newer==earlier,(name,[k for k in newer if newer[k]!=earlier[k]])
    archive = read(folder/'archived.json')
    replay = read(folder/'replay.json')
    suite = read(folder/'suite.json')
    assert suite['sha256']==pin and suite['checks']==read(BASE/'suite.json')['checks']
    assert all(v['status']==0 for v in suite['programs'].values())
    counts=sum((Counter(r) for r in replay['totals'].values()),Counter())
    result=dict(sha256=pin,ordinary=dict(counts),groups=replay['groups'],ordinary_differences=len(replay['changes']),
                archive={k:v['candidate'] for k,v in archive['summary'].items()},unchanged_replay_and_archive_except_digest=True,
                suite=dict(passed=sum(suite['checks'].values()),checks=len(suite['checks']),
                           review=[k for k,v in suite['checks'].items() if not v]))
    if not full:
        return result
    raw,expected=[read(p/'audit.json') for p in (folder,BASE)]
    assert raw['proposal']==pin
    audits={}
    for label,group in raw['groups'].items():
        other=expected['groups'][label]
        x,y=normalized(group),normalized(other)
        assert x==y,(label,[k for k in x if x[k]!=y[k]])
        assert not group['traffic']['candidate']['checks_differ_from_proposal'] and group['first_disagreement'] is None
        audits[label]=dict(phase=group['by_phase'],preflight=group['preflight_parity'],observer_parity=True,
                           states=len(group['states']),exposures=group['exposures'],equal_except_proposal_and_state_hashes=True)
    result['audit']=audits
    trace,previous=[read(p/'trace.json') for p in (folder,BASE)]
    assert trace.pop('sha256')==pin
    previous.pop('sha256')
    assert old['normalize_routes'](trace)==old['normalize_routes'](previous)
    result['trace']=dict(totals=trace['totals'],signals=trace['vetoes']['any'],equal_except_sha_and_line_numbers=True)
    return result


def interface(report,pin):
    assert report['controls_reproduced'] and report['engine_sha256']['v12_final']==pin
    assert report['worlds_per_arm']==720 and report['pairs_per_arm']==360
    results={}
    for name,arm in report['arms'].items():
        counts=arm['versions']['v12_final']['total_per_version']
        search=name=='supplemental_read_only_search'
        assert search or name=='no_action'
        paired={k:arm['comparisons'][k+'_to_v12_final'] for k in ('v9_final','v10_final','v11_checkout','v12_core')}
        assert sum(counts[k] for k in ('correct','wrong_order','wrong_decline','stop'))==720
        results[name]=dict(totals=counts,paired=paired,prior_floor=475 if search else 321,
                           proposed_floor=504 if search else 324,stop_limit=26 if search else 29,
                           purchase_minimum=141 if search else 0)
    return results


def main(work,interfaces):
    folder=work/'reviewed'
    pin=digest(folder/'agent.py')
    assert (folder/'agent.py').read_bytes()==(work/'current/agent.py').read_bytes()==(work/'current2/agent.py').read_bytes()
    inv,entries,shared,extra=[read(folder/(n+'.json')) for n in ('inventory','entries','shared','extra')]
    assert inv['final']['sha256']==entries['sha256']==extra['sha256']==shared['sources'][-1]==pin
    assert shared['checks']==94 and shared['identical'] and not entries['missing']
    assert inv['final']['module_assignments']['unread_names']==0 and not inv['final']['duplicate_function_groups']
    assert not any(any(r['remaining']) for r in extra['versions'].values())
    assert read(work/'paired.json')['versions']['ABCTRFE']['sha256']==pin
    report=dict(sha256=pin,bytes=(folder/'agent.py').stat().st_size,selection='hold',paid_calls=0,
                comparisons={k:compare_gate(work/k) for k in ('neutral','reviewed')},
                neutral=history(work/'neutral',False),public=public(folder),history=history(folder,True),
                interfaces=interface(read(interfaces),pin))
    print(json.dumps(report,indent=2,sort_keys=True))


if __name__=='__main__':
    assert __debug__
    main(*map(Path,sys.argv[1:]))
