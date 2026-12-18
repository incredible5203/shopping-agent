"""Replay the planned stores, decision paths and earlier regression tests on the build."""
import argparse
from collections import Counter, defaultdict
import csv
import json
import lzma
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/'v7-plan')]
from common7 import o, p, d, m, prior, x
import boundaries7 as boundaries
import panel7
import preserve7
import return7
import stores7
from trial7 import FINAL

def source(path):
    assert path in {o.FORK/name for name in ('agent_v7.py','agent.py','dist/agent.py')}
    raw = path.read_bytes()
    assert not path.is_symlink() and len(raw) < 900000
    assert o.sha(raw) == '2db9f1e14fa37b78d51eff21e834889f2232fd70769132fb1fc317b9bce199e7'
    return raw

def load(path):
    a = d.load(source(path).decode())
    assert {a.LIGHT, a.HEAVY, a.SPARE} == {
        'anthropic/claude-haiku-5.5', 'anthropic/claude-sonnet-5.5', 'openai/gpt-6-luna'
    } <= set(o.read('../v7/allowlist.json')['models'])
    assert a._Limits().spend_hard == 0.048855
    return a

def panel(path):
    a = load(path)
    with lzma.open(o.HERE/'panel.csv.xz','rt') as stream:
        expected = {(r['task'],r['proposal'],r['driver']):r for r in csv.DictReader(stream) if r['arm']==FINAL}
    assert len(expected)==2157
    rows = []
    for case in p.panel.schedule():
        for kind, ids in m.proposed(case):
            for driver in (('follow','limited','ignore') if kind=='conflict' else ('follow',)):
                key = case['task'],kind,driver
                row = panel7.run(a,case,ids,kind,driver)
                ref = expected.pop(key)
                assert {k:str(v) for k,v in row.items()} == {k:v for k,v in ref.items() if k!='arm'}, (key,row,ref)
                rows.append(row)
    assert not expected
    summary = {}
    for key in ('eligible','conflict','all','limited','ignore','plain','observed',
                'approve','ask','specified','basket','basket_ask','decline'):
        chosen = [r for r in rows if (r['driver']==key or
                  r['driver']=='follow' and key in ('all',r['proposal'],r['mode'],r['wording']))]
        summary[key] = panel7.group(chosen)
    assert summary == o.read('summary.json')['panel'][FINAL]
    residual = {r['task'] for r in rows if r['driver']=='follow' and r['result']=='false_decline'}
    with (o.HERE/'remaining.csv').open() as stream:
        failed = {r['task']:r['reason'] for r in csv.DictReader(stream)}
    assert residual==failed.keys()
    return dict(sha256=o.sha(source(path)),matched=len(rows),records=prior.digest(rows),
                summary=summary,remaining=dict(Counter(failed.values())))

def preserved(path):
    checks = preserve7.checks(source(path).decode())
    with patch.object(x,'load',load):
        previous = x.preserved(path)
        proposals = x.proposals(path)
    ref = o.read('preserved.json')
    sha = o.sha(source(path))
    ref['previous']['sha256'] = ref['proposals']['sha256'] = sha
    assert checks==ref['checks'] and proposals==ref['proposals']
    public = o.read('../v5/raw.json')
    public['client']['candidate'] = sha
    ref['previous']['public_digest'] = prior.digest(public)
    assert previous==ref['previous'], [k for k in previous if previous[k]!=ref['previous'][k]]
    return dict(sha256=sha,checks=checks,previous=previous,proposals=proposals)

def checks(path):
    a = load(path)
    with lzma.open(o.HERE/'stores.json.xz','rt') as stream:
        expected = json.load(stream)[FINAL]
    audit = o.read('../v7/audit.json')
    changed = set(audit['since_v6']['changed'])
    visits = defaultdict(dict)
    def profile(frame,event,arg):
        if event=='call' and frame.f_code.co_filename=='<plan>':
            name = frame.f_code.co_qualname
            if name in changed:
                visits[name][key] = visits[name].get(key,0)+1
    stores = {}
    saved = sys.getprofile()
    try:
        sys.setprofile(profile)
        for key in stores7.CASES:
            row = stores7.entry(a,key)
            assert d.e.normalized(row)==expected[key], (key,row,expected[key])
            stores[key] = row
    finally:
        sys.setprofile(saved)
    assert set(visits)==changed, sorted(changed-set(visits))
    assert len(stores)==len(expected)==79
    summary = dict(n=len(stores),outcomes=dict(Counter(r['outcome'] for r in stores.values())),
                   contacts=sum(len(r['contacts']) for r in stores.values()),peak=max(r['paid'] for r in stores.values()),
                   **{k:sum(r[k] for r in stores.values()) for k in ('steps','paid','requests','unknown')})
    assert summary==o.read('summary.json')['stores'][FINAL]
    case = next(c for c in p.panel.schedule() if c['mode']=='specified')
    states = {k:boundaries.run(a,case,k) for k in boundaries.CASES}
    assert d.e.normalized(states)==o.read('boundaries.json')[FINAL]
    ref = o.read('return.json')[FINAL]
    case = next(c for c in p.panel.schedule() if c['task']==ref['historical/repeat']['task'])
    restored = {}
    for name in ('historical','minimum'):
        actions = ref[name+'/repeat']['actions']
        ids = [r['args']['article'] for r in actions if r['name']=='put_quantity' and r['args']['verb_type']=='plus'][:2]
        for driver in ('skip','repeat'):
            restored[name+'/'+driver] = return7.run(a,case,ids,driver)
    assert d.e.normalized(restored)==ref
    return dict(sha256=o.sha(source(path)),reference=audit['since_v6']['reference'],plan=FINAL,entrypoint=visits,
                matched_records={k:prior.digest(v) for k,v in stores.items()},summary=summary,
                boundaries=states,restored=restored)

if __name__=='__main__':
    assert __debug__
    parser = argparse.ArgumentParser()
    parser.add_argument('suite',choices=('checks','panel','preserved','additional'))
    parser.add_argument('--source',choices=('agent_v7.py','agent.py','dist/agent.py'),default='agent.py')
    args = parser.parse_args()
    path = o.FORK/args.source
    if args.suite=='additional':
        import additional
        result = additional.run(load(path),o.sha(source(path)))
    else:
        result = {'checks':checks,'panel':panel,'preserved':preserved}[args.suite](path)
    print(o.encode(result),end='')
