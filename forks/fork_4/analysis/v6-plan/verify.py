"""Reconstruct the proposed arm and check the recorded outcomes without remote requests."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import dependencies
import experiments as exp

A=exp.HERE
F=exp.layout.FORK
FREEZE='6f59d3ada1fa65214882063718fafd5d7230d484'
SOURCE='a137b575d638f86e2f3afd4dbabe9a57ae05f619'
ARM='FmDR'
PIN='6ee4754a0e7d24e7e7cf72a34e194d4c3b3ebf6660937120ce94591f05e0d468'


def read(name):
    return exp.read(A/(name+'.json'))


def git(commit,path):
    return subprocess.check_output(['git','show',commit+':forks/fork_4/'+path],cwd=exp.layout.ROOT)


def frozen():
    ref=exp.layout.control().encode()
    assert ref==git(SOURCE,'agent.py')==git(FREEZE,'agent_v5.py')==(F/'agent_v5.py').read_bytes()
    for path in ('agent_v5.json','dist/gate-v5.json'):
        assert git(FREEZE,path)==(F/path).read_bytes()
    meta=exp.read(F/'agent_v5.json')
    gate=exp.read(F/'dist/gate-v5.json')
    assert gate==read('../v5-build/out/build') and gate['ok'] and gate['compared']==403
    assert gate['artifact_sha256']==sha256(ref).hexdigest()==exp.layout.PIN
    assert meta['build_commit']==exp.layout.BUILD and meta['version']==5
    assert meta['source']['same_bytes_as_artifact'] and meta['source']['sha256']==exp.layout.PIN
    assert meta['artifact']==dict(bytes=899995,sha256=exp.layout.PIN)
    assert meta['gates']['ok'] and meta['status']=='not submitted'
    assert not meta['paid_evaluations'] and not meta['submissions']


def stock():
    diag=read('approval/diagnosis')
    cap=read('approval/capture')
    assert cap['sha256']==diag['sha256']==exp.layout.PIN
    assert len(cap['record_hashes'])==8
    for k,h in cap['record_hashes'].items():
        assert diag['record_fingerprints'][k]==dict(baseline=h,instrumented=h)
    assert diag['transmission_ordinal']=={'1':58,'2':230,'3':16}
    g=cap['groups']
    assert g['unsafe']['overall']['first_exclusion']==dict(not_unfinished=0,envelope=109,grammar=123,
                                                          captured_then_cleared=14,held_at_retry=0)
    assert g['permitted']['overall']['dispatch_exposure']['no_grammar_check']==52
    for key in ('DK','RADK'):
        assert len(read('stock/contracts')[key]['losses'])==2
    checks=read('stock/final')
    assert checks['arms'][ARM]==exp.describe(ARM)
    assert not checks['interim_agent_main'][ARM]['changed']
    assert len(checks['groups'][ARM])==7
    for v in checks['groups'][ARM].values():
        assert not v['changed'] and v['digest']==v['baseline_digest']
    bad=checks['groups']['FcmDR']['renamed']
    assert bad['passed']==bad['baseline_passed']==20 and len(bad['gains'])==len(bad['losses'])==2
    saved=read('stock/recorded')
    assert saved[ARM]==dict(saved['v5'],sha256=PIN)


def endings():
    x=read('cross')
    arms=x['arms']
    assert x['build']==exp.layout.BUILD and len(arms)==37
    for key,v in arms.items():
        assert all(v[k]==n for k,n in exp.describe(key).items()),key
    for k in ('approvals','order_steps','coupled','notices'):
        assert arms['v5'][k]['digest']==arms['F'][k]['digest']
    for k in ('approvals','order_steps'):
        assert arms['v5'][k]['digest']==arms[ARM][k]['digest']
    assert arms['FCTDR']['coupled']['false_close']==12 and len(arms['FCTDR']['coupled']['losses'])==2
    assert arms['FCtDR']['coupled']['duplicate']==4
    e=arms[ARM]['coupled']
    assert (e['cases'],e['passed'],e['valid'],e['paid'],e['false_close'],e['duplicate'])==(72,32,16,36,3,2)
    assert all(not e[k] for k in ('losses','additional_requests','new_false_close','new_paid','new_forbidden','new_duplicate'))
    assert e['changed_success']==['split/answer/new/numeric','shared/answer/new/numeric']
    for case in e['changed_success']:
        r=x['traces'][ARM][case]
        old=x['traces']['v5'][case]
        assert r['wire'][:-1]==old['wire'] and r['attempts']==1 and r['requests']==old['requests']
        assert all(s['due'] and not s['finished'] for s in r['states'])
    n=arms[ARM]['notices']
    assert (n['ok'],n['valid_end'],n['invalid'])==(98,46,6)
    assert all(not n[k] for k in ('prior_losses','new_invalid','limits','changed_correct_wire','unplanned_request_increases'))
    term=read('terminal/without-correction')
    assert term['sha256']==PIN
    assert len(read('terminal/results')['skip_all']['branches']['unsafe'])==10
    for name,passes in [('entries',56),('branches',81)]:
        row=term[name]
        assert row['passed']==passes and len(row['gains'])==16
        assert all(not row[k] for k in ('losses','unsafe','more_requests','successful_wire_changes','ungraded_changes'))
    trials=read('notice/reentry')['arms']
    assert trials['FctDR']['false_exit']==4
    t=trials[ARM]
    assert t['sha256']==PIN and (t['ok'],t['cases'],t['false_exit'],t['unsafe_selector'])==(22,24,0,0)
    review=read('notice/scoped')['arms'][ARM]
    assert review['sha256']==PIN
    z=review['supplement']['all']
    assert (z['ok'],z['contacts'],z['successful_terminal'],z['paid'])==(160,70,45,5)
    assert not any(z[k] for k in ('losses','invalid','unauthorized','duplicate','previous_success_wire_changes'))
    hist=review['historical']
    assert hist['core']['unchanged'] and hist['core']['preservation']=='pass'
    assert hist['closing']['notice']['successful_terminals']==24
    reserve=hist['resource_supplement']['concurrent_reserve']
    assert reserve['passed']==10 and reserve['peak_committed_usd_micros']<=48855 and not reserve['timing_review']


def preserve():
    duties=read('approval/integrated')['arms'][ARM]
    assert duties['sha256']==PIN
    for k,graded,ok,bad,pending in (('prior',1850,1342,304,12),('fresh',108,88,18,2)):
        r=duties[k]
        assert (r['graded'],r['passed'],r['unsafe'])==(graded,ok,bad)
        assert not any(r[n] for n in ('losses','new_unsafe','prior_pass_changes','new_protocol_failures',
                                      'new_excess_contacts','new_missed_contacts'))
        review=duties['contact_policy'][k]
        assert review['verified_required_contacts']==review['remaining_pending']==r['changed_ungraded']==pending
    old=read('../v5-build/out/source')
    data=read('without-correction-preserve')
    assert data['sha256']==PIN and data['equivalent'] and not data['changed']
    assert data['panels']==old['panels'] and data['panels']['rows']==523
    assert data['integrated_digest']==read('preserve')['integrated_digest']
    assert list(data['selector_delta'])==['buy_tool']
    coverage=read('coverage')
    assert coverage[ARM]['sha256']==PIN
    for row in coverage.values():
        assert row['exposure']==coverage['v5']['exposure']
    assert data['history']['digest']==coverage[ARM]['exposure']['digest']
    assert data['history']['exact']==65 and data['history']['stops']=={'model':9}
    st=read('without-correction-static')
    assert st['sha256']==PIN and st['static_checks_pass'] and not st['team']['unique_unexplained_matches']
    assert st['delta']['reach']['candidate']==[1348,1348]


if __name__=='__main__':
    assert __debug__
    for path in A.rglob('*.json'):
        exp.read(path)
    frozen()
    assert dependencies.report()==read('dependencies')
    assert exp.layout.measure()==read('space')
    assert exp.stages()==read('stages')
    assert exp.describe(ARM)==dict(bytes=899436,sha256=PIN,usable=563)
    stock()
    endings()
    preserve()
    print('Verified v5 freeze, trial reconstruction, preserved controls and adverse findings.',ARM,PIN)
