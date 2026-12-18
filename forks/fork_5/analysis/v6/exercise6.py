"""Run the built bytes on the planned stores and independent checkout controls."""
import argparse
import csv
from collections import Counter, defaultdict
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/'v6-plan')]
import matrix6 as matrix
import stress6 as stress
from matrix6 import d, o, p, t
from paid6 import prior
import public_checks5 as archive

def load(path):
    assert path in {o.FORK/name for name in ('agent_v6.py','agent.py','dist/agent.py')}
    src = path.read_bytes()
    assert not path.is_symlink() and len(src) < 900000
    assert o.sha(src) == o.read('../v6/audit.json')['sha256']
    a = d.load(src.decode())
    models = set(o.read('../v6/allowlist.json')['models'])
    assert {a.LIGHT,a.HEAVY,a.SPARE} == {
        'anthropic/claude-haiku-5.5','anthropic/claude-sonnet-5.5','openai/gpt-6-luna'} <= models
    return a

def records(name):
    with (o.HERE/name).open() as stream:
        return list(csv.DictReader(stream))

def proposals(path):
    a = load(path)
    expected = {(r['task'],r['proposal']):r for r in records('branches.csv') if r['arm']==t.FINAL}
    projected = {r['task']:r for r in records('projection.csv')}
    assert len(expected)==1079 and len(projected)==540
    results, predicates = {}, {}
    for _,case,trial in p.trials():
        task = case['task']
        ref = projected.pop(task)
        assert ref['wording']==case['wording'] and ref['verdict']==trial['result']['verdict']
        for wording in ('plain','observed'):
            for swap in (False,True):
                assert p.terminal(a,case,wording,swap)=='ready', (task,wording,swap)
        if case['wording']=='plain':
            pair = matrix.project(a,case,trial)
            assert pair==(ref[t.FINAL+'_basket'],ref[t.FINAL+'_receipt']), (task,pair)
            predicates[task] = pair
        for kind,ids in matrix.proposed(case):
            row = matrix.exercise(a,case,ids)
            expected_row = expected.pop((task,kind))
            assert all(str(val)==expected_row[k] for k,val in row.items()), (task,kind,row,expected_row)
            assert row['finish'] in ('order','decline')
            if kind=='eligible':
                assert row['result'] in ('correct_order','correct_decline')
            else:
                assert row['finish']=='decline'
            results[task+'/'+kind] = row
    assert not projected and not expected and len(predicates)==270
    counts = {}
    for kind in ('eligible','conflict'):
        rows = [v for k,v in results.items() if k.endswith('/'+kind)]
        counts[kind] = dict(verdicts=dict(Counter(r['result'] for r in rows)),
                            peak=max(r['paid'] for r in rows), n=len(rows),
                            **{k:sum(r[k] for r in rows) for k in ('steps','calls','paid','asked','consent','messages')})
        assert counts[kind]==o.read('branches.json')['groups'][t.FINAL][kind]
    return dict(sha256=o.sha(path.read_bytes()), proposals=counts, matched=len(results),
                records=prior.digest(results), predicate_records=prior.digest(predicates),
                projections=len(predicates), assignments=540*4, panel=p.REV)

def preserved(path):
    a = load(path)
    ref = o.read('../v5/checks.json')
    rows = {k:prior.s.run(a,k) for k in prior.s.CASES}
    rows.update({k:prior.w.run(a,k,factory=prior.z.Shop) for k in prior.z.CASES})
    hashes = {k:prior.digest(v) for k,v in d.e.normalized(rows).items()}
    assert hashes==ref['matched_records'], [k for k in hashes if hashes[k]!=ref['matched_records'].get(k)]
    other = dict(controls={k:prior.controls5.run(a,k) for k in prior.controls5.CASES},
                 alternate={k:prior.controls5.alternate(a,k) for k in prior.controls5.ALT},
                 revisions=prior.m.revisions(a), rewind=prior.z.rewind(a), preserved=prior.preserved(a))
    for k,data in other.items():
        assert d.e.normalized(data)==ref[k], k
    with patch.object(prior,'load',load):
        raw = archive.verify(path)
    known = o.read('../v5/raw.json')
    known['client']['candidate'] = o.sha(path.read_bytes())
    assert d.e.normalized(raw)==known
    groups = {k:dict(n=len(v),sha256=prior.digest(v)) for k,v in other.items()}
    plan = o.read('preserve.json')
    assert plan['groups']==groups and plan['records']==prior.digest(hashes)
    return dict(sha256=o.sha(path.read_bytes()),groups=groups,matched=len(hashes),records=prior.digest(hashes),
                earlier=other['preserved'],public_digest=prior.digest(raw),messages=raw['messages']['all'],
                repeated=len(raw['repeated']), recoverable=sum(r['recoverable']['v5'] for r in raw['repeated'].values()))

def assess(path):
    import additions6
    a = load(path)
    plan = o.read('stress.json')
    expected = d.one(plan['entry'],t.FINAL)
    changed = set(o.read('../v6/audit.json')['since_v5']['changed'])
    visits = defaultdict(dict)
    def profile(frame,event,arg):
        if event=='call' and frame.f_code.co_filename=='<plan>':
            name = frame.f_code.co_qualname
            if name in changed:
                visits[name][key] = visits[name].get(key,0)+1
    stores, extra = {}, {}
    saved = sys.getprofile()
    try:
        sys.setprofile(profile)
        for key in stress.b.CASES:
            row = stress.b.run(a,key)
            assert stress.score(key,row) and d.e.normalized(row)==expected[key], (key,row,expected[key])
            stores[key] = row
        for key in additions6.CASES:
            extra[key] = additions6.entry(a,key)
    finally:
        sys.setprofile(saved)
    assert changed==set(visits), sorted(changed-set(visits))
    assert len(stores)==len(expected)==89
    branches = dict(attribution=stress.ownership(a), revisions=stress.changes(a))
    for name,rows in branches.items():
        assert d.e.normalized(rows)==d.one(plan[name],t.FINAL), name
    passed = {k for k,v in branches['revisions'].items() if v['finished']}
    assert passed=={'verified','last','renewed','repeated','repeat-question','same'}
    assert {k for k,v in branches['attribution'].items() if v['finished']}=={'category','aisle','stated','department'}
    summary = plan['summary'][t.FINAL]
    assert not summary['losses'] and sum(r['requests'] for r in stores.values())==summary['calls']
    assert sum(r['steps'] for r in stores.values())==summary['steps']
    assert sum(len(r['contacts']) for r in stores.values())==summary['contacts']
    assert sum(r['paid'] for r in stores.values())==summary['paid']
    return dict(sha256=o.sha(path.read_bytes()),reference=o.SHA,plan=t.FINAL,entrypoint=visits,summary=summary,
                matched_records={k:prior.digest(v) for k,v in stores.items()},extra=extra,**branches,
                boundaries=additions6.boundaries(a))

if __name__=='__main__':
    assert __debug__
    parser = argparse.ArgumentParser()
    parser.add_argument('suite',choices=('checks','panel','preserved'))
    parser.add_argument('--source',choices=('agent_v6.py','agent.py','dist/agent.py'),default='agent.py')
    args = parser.parse_args()
    fn = {'checks':assess,'panel':proposals,'preserved':preserved}[args.suite]
    print(o.encode(fn(o.FORK/args.source)),end='')
