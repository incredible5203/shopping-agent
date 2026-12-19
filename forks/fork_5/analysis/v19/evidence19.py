"""Summarize only records reproduced on the selected release bytes."""
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import exercise19 as tests
from exercise19 import b, trial, retained, lab, HERE, ARM, GROUPS, sha, encode, Counter
import itertools

def money(rows):
    return dict(outcomes=dict(Counter(v['outcome'] for v in rows.values())),
                attempts_over_explicit_limit=sorted(k for k,v in rows.items() if v.get('over_budget_attempt')),
                peak_debit=max(v['paid'] for v in rows.values()),
                peak_steps=max(v['steps'] for v in rows.values()),
                messages=sum(len(v['contacts']) for v in rows.values()))

def ledger(rows):
    old = lab.read('v18-shops')
    assert set(rows)==set(old) and len(rows)==96
    changed = {}
    for k,r in rows.items():
        prev = old[k]
        assert prev['input']==r['input'] and not r['unknown'] and r['paid']<=48855
        assert len(r['terminal'])<=1
        if prev['end'] or k.startswith('standard/'):assert prev==r,k
        if k.endswith('/pending'):assert r['terminal']==['pay'] and not r['end']
        diff = next((i for i,(l,h) in enumerate(itertools.zip_longest(prev['models'],r['models']),1) if l!=h),0)
        if diff:changed[k] = diff
    data = dict(outcomes=dict(Counter(r['outcome'] for r in rows.values())),
                done=sum(r['end'] for r in rows.values()),changed_requests=len(changed),
                changed_actions=sum(r['actions']!=old[k]['actions'] for k,r in rows.items()),
                messages=sum(len(r['contacts']) for r in rows.values()),
                requests=sum(r['requests'] for r in rows.values()),debit=sum(r['paid'] for r in rows.values()),
                steps=sum(r['steps'] for r in rows.values()),peak_debit=max(r['paid'] for r in rows.values()),
                peak_steps=max(r['steps'] for r in rows.values()))
    stats = json.loads((trial.HERE/'summary.json').read_bytes())['arms']
    assert data==stats[ARM]['stores']
    return dict(v18=stats['v18']['stores'],release=data,first_changed_request=changed)

def report():
    rows = {k:tests.saved(k) for k in GROUPS}
    for k,data in rows.items():tests.check(k,data)
    histories = rows['history']['checks']
    assert histories==trial.prior.read('../v18/behavior.json')['history']
    assert all(not rows[k]['changes'] and rows[k]['trial']==rows[k]['control']
               for k in set(retained.GROUPS)-{'compare','history'})
    earlier = rows['earlier']
    assert earlier==lab.read('v18-earlier') and sum(map(len,earlier['existing'].values()))==115
    assert len(earlier['schedule'])==4 and all(len(v)==540 and set(v.values())=={'ready'}
                                              for v in earlier['schedule'].values())
    probes = rows['probes']
    assert len(probes['fresh'])==20 and all(v['passed'] and not v['unsafe'] for v in probes['fresh'].values())
    transfer = probes['transfer']
    train = transfer['train']['counts']
    readers = {k:[v['read'],v['dispatch']] for k,v in transfer['fork4']['readers'].items()}
    assert train=={'dispatch':155,'empty basket or request':5}
    assert readers=={'listBag':[29,29],'bagList':[29,29]}
    joined = rows['joined']
    assert joined['updates']==lab.read('v18-joined')['updates'] and len(joined['updates'])==15
    joint = joined['joint']
    assert len(joint)==48 and all(len(v['reads'])==1 for v in joint.values())
    sent = sorted(k for k,v in joint.items() if v['pay']=='dispatch')
    assert set(sent)=={s+'/'+k for s in ['mode','pair'] for k in
                       ('ready','waived','included','charged','discount','no-problem')}
    prices = rows['prices']
    changes = {k:[r['outcome'],prices['release'][k]['outcome']] for k,r in prices['proposal'].items()
               if r['outcome']!=prices['release'][k]['outcome']}
    assert changes=={lane+'/'+case:['pay','leave'] for lane in tests.hold19.LANES for case in ('hard','dear')}
    for k,old in prices['proposal'].items():
        new = prices['release'][k]
        if k in changes:
            assert not new['contacts'] and not new['checks']
        elif k in rows['reasons']:
            assert {field for field in old if old[field]!=new[field]}=={'models'}
            assert rows['reasons'][k]['actions']==new['actions']
        else:
            assert old==new,k
    traces = rows['traces']
    entries = [r for r in traces.values() if r['entry']=='agent_main']
    reached = sorted(set().union(*(set(r['events']) for r in entries)))
    assert reached==rows['compare']['changed']
    return dict(plan=b.PLAN,selection=ARM,proposal=retained.DIGEST,reference=b.PREVIOUS,
                sha256=b.SHA,bytes=b.SIZE,stores=ledger(rows['shops']),history=histories,
                stress=2612,independent=len(probes['fresh']),contracts=115,schedules=[4,540],
                old_stores=len(rows['oldstores']),train=train,readers=readers,
                joined=dict(dispatch=sent,held=len(joint)-len(sent),revisions=len(joined['updates'])),
                prices={k:money(v) for k,v in prices.items()},proposal_to_release=changes,
                trace=dict(total=len(traces),entrypoints=len(entries),reached=reached),
                digests={k:sha(encode(v).encode()) for k,v in rows.items()})

if __name__=='__main__':
    assert __debug__ and sys.argv[1:]==['--record'] and Path.cwd()==b.ROOT
    b.source('dist/agent.py')
    (HERE/'behavior.json').write_text(encode(report()))
