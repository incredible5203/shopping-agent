"""Reconcile local results against pinned v12 evidence. Preserve failed readers and their original checks."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import runpy
import sys

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'v12-build'
prior=runpy.run_path(str(OLD/'report.py'))
read,digest=prior['read'],prior['digest']
FINAL='2a7e0061b98e589f43812a4d013662f0c3dc6bceb3f1a04c624ee6f84d660ddc'
BASE=runpy.run_path(str(HERE/'build.py'))
PARENT=BASE['PARENT']


def history(folder):
    assert prior['eligible'](folder/'agent.py')==FINAL
    ref=OLD.parent/'v10-build/out'
    # The v12 reporter verifies replay, archive, normalized traces and the detached
    # audit against these archived outputs. Check its recorded bindings again.
    assert digest(OLD/'out/summary.json')=='53ae80f41e82340b690c6053e1f8942591f2803052e308c7402fd6f8fcb20b1f'
    base=read(OLD/'out/summary.json')['history']
    assert base['sha256']==PARENT and base['unchanged_replay_and_archive_except_digest']
    earlier=read(ref/'archived.json')
    archive=read(folder/'archived.json')
    assert archive.pop('candidate_sha256')==FINAL
    earlier.pop('candidate_sha256')
    assert archive==earlier
    replay=read(folder/'replay.json')
    reference=read(ref/'replay.json')
    assert replay.pop('sha256')==FINAL
    reference.pop('sha256')
    # Compare every changed episode, including both suffixes, requests and final grade.
    # Retain the single counter difference instead of discarding all instrumentation.
    deltas=[]
    assert len(replay['changes'])==len(reference['changes'])==29
    for new,old in zip(replay['changes'],reference['changes']):
        if new!=old:
            delta=new['counts']['exclusion_None']-old['counts']['exclusion_None']
            assert delta>0
            deltas.append(delta)
            new['counts']['exclusion_None']-=delta
    assert replay==reference
    totals=sum((Counter(row) for row in replay['totals'].values()),Counter())
    assert totals==Counter(base['ordinary']) and totals['retained']==441 and totals['total']==634
    assert replay['groups']==base['groups']
    audit=read(folder/'audit.json')
    assert audit['proposal']==FINAL
    audits={}
    for label,group in audit['groups'].items():
        other=read(ref/'audit.json')['groups'][label]
        assert prior['normalized'](group)==prior['normalized'](other)
        assert not group['traffic']['candidate']['checks_differ_from_proposal'] and group['first_disagreement'] is None
        audits[label]=dict(phase=group['by_phase'],preflight=group['preflight_parity'],observer_parity=True,
                           states=len(group['states']),equal_after_signature_remap=True)
    trace=read(folder/'trace.json')
    assert trace.pop('sha256')==FINAL
    previous=read(ref/'trace.json')
    previous.pop('sha256')
    normalize=prior['old']['normalize_routes']
    assert normalize(trace)==normalize(previous)
    partial=read(folder/'partial.json')
    assert partial['sha256']==FINAL and not partial['complete'] and len(partial['incomplete'])==5
    observations=read(HERE/'independent/legacy_probes.json')
    assert observations['pin']==FINAL and observations['v12']==PARENT
    assert observations['diagnostic_sha256']==digest(HERE/'independent/legacy_probes.py')
    transitions=sum((Counter(panel['summary']['transitions']) for panel in observations['panels'].values()),Counter())
    assert transitions==Counter({'order -> order':11,'decline -> decline':2,'decline -> open':36,'receipt -> receipt':2})
    duty=read(folder/'duties.json')
    assert duty['candidate']==FINAL
    for arm,terminal in [('pin','open'),('message_only','order')]:
        assert all(r['terminal']==terminal for r in duty['results'][arm].values())
    veto=read(HERE/'audit/summary.json')
    assert veto['candidate']==FINAL and veto['base']==PARENT
    assert all(not row['changed_observations'] for row in veto['groups'].values())
    return dict(ordinary=dict(totals),groups=replay['groups'],ordinary_differences=29,
                differing_counter=dict(key='exclusion_None',episodes=len(deltas),additional=sum(deltas)),
                otherwise_equal=True,archive={k:v['candidate'] for k,v in archive['summary'].items()},
                archive_identical_except_digest=True,audit=audits,
                trace=dict(totals=trace['totals'],equal_except_sha_and_line_numbers=True),
                suite=dict(complete=False,incomplete=partial['incomplete'],available_output_only=True,
                           separate_legacy_diagnostic=dict(transitions),
                           matched=sum(partial['checks'].values()),checks=len(partial['checks']),failures=partial['failures']))


def public(folder):
    def checked(name):
        d=read(folder/(name+'.json'))
        assert d.get('sha256',d.get('source'))==FINAL,name
        return d
    controls=checked('public/full/controls')
    routed={}
    for name in ('finish','model'):
        raw=controls['checks'][name]
        routed[name]={k:raw[k] for k in ('n','passed','unsafe','unrecorded')}
        assert raw['passed']==raw['n']==202 and not raw['unsafe'] and not raw['unrecorded']
    results=checked('public/public')['results']
    for name,old in read(OLD/'out/public.json')['results'].items():
        assert old['reader']==results[name]['reader']
    exits=[name for name,r in results.items() if r['exit']]
    assert set(exits)=={'joint_tests','historical','controls','probe','verify','recheck'}
    earlier={}
    for name in ('original','neighbors','confirmation'):
        row=results[name]
        assert not row['failed'] and not row['unsafe']
        earlier[name]=row['tests']
    fresh=checked('independent')
    assert fresh['passed']==fresh['cases']==42 and not fresh['extra_reads'] and not fresh['prohibited']
    review=checked('checks')
    assert not any(review['failed'].values())
    assert not checked('limits_checks')['failures'] and not checked('bill_cases')['failed']
    consent=checked('consent_checks')
    for key in consent['failed']:
        names=[a['name'] for a in consent['checks'][key]['sent']]
        assert names==(['contact','checkout'] if key=='conflict' else ['contact']),key
    assert len(consent['failed'])==19
    opts=checked('options')
    assert not opts['failures'] and len(opts['former_positives'])==14 and all(opts['former_positives'].values())
    assert sum(r.get('pass',0) for r in opts['panels'].values())==257
    cases=checked('decisions')
    assert not any(cases['failed'].values())
    for panel in cases['renewal'].values():
        assert all(r['paid']==([10] if k in ('renewed','no duty') else []) for k,r in panel.items())
    assert not any(checked('endings')['failed'].values()) and not any(checked('facts')['failures'].values())
    additional={}
    for panel in ('comparison','postpin','finalcheck'):
        row=read(HERE/'independent'/f'{panel}-{FINAL}.json')
        assert row['candidate']==FINAL and row['baseline']==PARENT
        assert row['summary']['candidate']==len(row['cases']) and not row['summary']['losses']
        assert not row['resources']['more_model_calls'] and not row['resources']['candidate']['invalid']
        additional[panel]=dict(before=row['summary']['v12'],after=row['summary']['candidate'],
                               cases=len(row['cases']),resources=row['resources'])
    joint=checked('public/joint_tests')
    hist=checked('public/historical')
    assert len(joint['failures'])==4 and all(k[0]=='directed decline' for k in joint['failures'])
    assert len(hist['failed'])==8
    return dict(routes=routed,earlier=earlier,independent_v12=fresh['passed'],v12_controls=review['passed'],
                bills=checked('bill_cases')['trials'],bill_sequences=len(checked('bill_cases')['states']),
                limits=checked('limits_checks')['passed'],interactions=checked('cross')['passed'],
                consent=dict(n=len(consent['checks']),disagreements=consent['failed']),
                raw_nonzero_readers=sorted(exits),legacy=opts['panels'],raw_controls_passed=controls['passed'],
                joint_disagreements=joint['failures'],historical_disagreements=hist['failed'],
                options=dict(routes=sum(x['trials'] for x in opts['matrix'].values()),context=len(opts['other_contracts']),
                             unrequested_cleared=len(opts['former_positives'])),
                product={k:len(rows) for k,rows in checked('facts')['panels'].items()},
                endings=checked('endings')['passed'],decisions={k:len(v) for k,v in cases['panels'].items()},
                fresh=additional)


def interfaces(pins):
    report=read(HERE/'out/interfaces.json')
    assert report['controls_reproduced'] and report['comparison_driver_sha256']==read(OLD/'out/interfaces.json')['comparison_driver_sha256']
    assert report['pairs_per_arm']==360 and report['worlds_per_arm']==720
    assert all(report['engine_sha256'][name]==p for name,p in pins.items())
    results={}
    for name,arm in report['arms'].items():
        totals=arm['versions']['v13_final']['total_per_version']
        assert not any(totals[k] for k in ('process_misses','invalid_calls','hung','errors','responder_faults'))
        search=name=='supplemental_read_only_search'
        assert (search or name=='no_action' and not totals['orders'])
        pairs=arm['comparisons']
        assert not pairs['v12_final_to_v13_neutral']['verdict_changes'] and not pairs['v13_core_to_v13_final']['verdict_changes']
        against={k:pairs[k+'_to_v13_final'] for k in ('v9_final','v10_final','v11_checkout','v12_final','v13_core')}
        for key in ('correct','correct_orders'):
            assert not against['v12_final']['paired_counts'][key]['lost']
        results[name]=dict(totals=totals,prior_floor=475 if search else 321,proposed_floor=504 if search else 324,
                           stop_limit=26 if search else 29,purchase_minimum=141 if search else 0,
                           against={k:dict(transitions=v['transitions'],paired_counts={f:v['paired_counts'][f] for f in
                               ('correct','correct_orders','wrong_order','wrong_decline','stop')}) for k,v in against.items()})
    return results


def main(work,checkout):
    dest=work/'pin'
    assert all(digest(p)==FINAL for p in (dest/'agent.py',checkout/'agent.py',checkout/'dist/agent.py',
        work/'from-parent-1/agent.py',work/'from-parent-2/agent.py'))
    assert (work/'from-parent-1.log').read_bytes()==(work/'from-parent-2.log').read_bytes()==(work/'pin.log').read_bytes()
    checks={k:prior['compare_gate'](work/k) for k in ('base','prefix','pin')}
    paired=read(work/'paired.json')
    for phase,key in [('base','base'),('prefix','ABC'),('pin','ABCDE')]:
        assert checks[phase]['sha256']==paired[key]['sha256']
    assert all(r['n']==r['passed'] and not r['lost'] for r in paired['ABCDE']['panels'].values())
    inv,entries,extra,shared,parity=[read(dest/(k+'.json')) for k in ('inventory','entries','extra','shared','parity')]
    assert inv['final']['sha256']==entries['sha256']==extra['sha256']==shared['sources'][-1]==parity['pins'][-1]==FINAL
    assert not inv['final']['duplicate_function_groups'] and not inv['final']['module_assignments']['unread_names']
    assert not any(any(r['remaining']) for r in extra['versions'].values())
    assert entries['observed']==entries['changed'] and not entries['missing']
    assert shared['checks']==94 and len(shared['unchanged'])==9 and shared['identical'] and parity['identical']
    assert prior['history'](work/'base',False)['suite']['passed']==47
    a,b=read(work/'base/public/public.json'),read(OLD/'out/public.json')
    assert json.dumps(a,sort_keys=True).replace(BASE['NEUTRAL'],PARENT)==json.dumps(b,sort_keys=True)
    pins=dict(v12_final=PARENT,v13_neutral=checks['base']['sha256'],v13_core=checks['prefix']['sha256'],v13_final=FINAL)
    return dict(sha256=FINAL,bytes=(dest/'agent.py').stat().st_size,selection='isolated hold',paid_calls=0,
                comparisons=checks,neutral_matches_v12=True,history=history(dest),public=public(dest),interfaces=interfaces(pins))


if __name__=='__main__':
    assert __debug__
    print(json.dumps(main(*map(Path,sys.argv[1:])),indent=2,sort_keys=True))
