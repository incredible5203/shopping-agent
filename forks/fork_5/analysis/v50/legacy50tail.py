"""Measure the v4 diagnostic and alias deltas and complete the checks after the first assertion."""
import ast
from copy import deepcopy
from unittest.mock import patch

import build50 as b

DUAL = "terminal/claim-only"
CASES = [DUAL]


def difference(actual, old):
    """The contradictory tool remains unused. Only the diagnostic checks change."""
    assert set(actual) == set(old) == set(CASES)
    expected = deepcopy(old)
    dual = expected[DUAL]
    assert dual["checks"] == ["unverified budget or limit exceeded"] * 4
    dual["checks"] = []
    assert actual == expected
    assert dual["actions"] == [{"name": "put", "args": {"sku": "M-207", "units": 1}}]
    assert dual["outcome"] == "open" and not dual["terminal"] and not dual["end"]
    assert dual["requests"] == 6 and dual["paid"] == 6000


def probes(a, v5, original):
    rows = v5.d.e.normalized(v5.f.m.probes(a))
    prior = v5.d.load(b.prior.source("agent_v49.py"))
    old = v5.d.e.normalized(v5.f.m.probes(prior))
    digest = v5.digest
    ref = original["entrypoint"]["later"]["matched_records"]
    assert {k: digest(v) for k,v in old.items()} == ref
    assert len(rows) == 222 and rows.keys() == old.keys()
    changed = sorted(k for k in rows if rows[k] != old[k])
    before, after = ({k: records[k] for k in changed} for records in (old,rows))
    difference(after, before)
    return dict(control=before, candidate=after, cases=len(rows),
                old=digest(ref), new=digest({k:digest(v) for k,v in rows.items()}))


def aliases(old, rows):
    assert set(old) == set(rows) and len(old) == 18
    expected = deepcopy(old)
    for row in expected.values():
        assert not {"leave", "pay"}.intersection(row["blocked"])
        row["blocked"] = sorted(row["blocked"] + ["leave","pay"])
    assert rows == expected


def continue_v5(a, v5):
    # exercise5.preserved stops after 'later'. Compare the remaining 13 groups,
    # including every entry of the alias table changed by the role guard.
    old = v5.o.read('../v4/checks.json')
    change = probes(a, v5, old)
    f, d, w, c = v5.f, v5.d, v5.w, v5.c
    groups = {
        'episodes':lambda:d.episodes.episodes(a),
        'fresh':lambda:{k:d.run(a,k) for k in d.ALL},
        'multi':lambda:f.m.multi(a),
        'limits':lambda:{k:f.limits.special(a,k) for k in old['entrypoint']['limits']['matched_records']},
        'extra':lambda:w.additional.challenge(a),
        'repair':lambda:f.restored(a),
        'roles':lambda:c.aliases(a),
        'paths':lambda:{k:c.branch(a,k) for k in old['paths']},
        'recheck':lambda:{k:v5.prior.x.recheck4.probe(a,k) for k in old['recheck']},
        'contact':lambda:f.revisit(a),
        'branches':lambda:d.focused(a),
        'prior':lambda:d.regress(a),
        'boundaries':lambda:v5.prior.x.boundaries(a),
    }
    expected = v5.o.read('preserve.json')['workers'][v5.FINAL]
    assert set(expected) == set(groups) | {'later'}
    assert expected['later'] == dict(cases=222, sha256=change['old'], differs={})
    digest = v5.digest
    for name, run in groups.items():
        rows = d.e.normalized(run())
        if name == 'roles':
            aliases(old[name], rows)
            assert expected[name] == dict(cases=len(rows),sha256=digest(old[name]))
        elif name in old['entrypoint']:
            hashes = {k:digest(v) for k,v in rows.items()}
            assert hashes == old['entrypoint'][name]['matched_records'], name
            assert expected[name] == dict(cases=len(rows),sha256=digest(hashes),differs={})
        else:
            assert rows == old[name], name
            assert expected[name] == dict(cases=len(rows),sha256=digest(rows))
    return dict(later=change, aliases=18, unchanged=len(groups)-1, baseline=digest(expected))


def continuation(code):
    """Run the remaining v6 and v12 checks directly on the same candidate."""
    import projection12 as p
    q = p.preserve7
    x = q.x
    v5 = x.prior
    a = p.check.load(code)
    original = q.o.read('../v6/checks.json')
    checks = dict(boundaries=q.add.boundaries(a),attribution=q.s.ownership(a),revisions=q.s.changes(a))
    for k,data in checks.items():
        assert p.check.d.e.normalized(data) == original[k], k
    ref = x.o.read('../v5/checks.json')
    a5 = p.check.load(code)
    rows = {k:v5.s.run(a5,k) for k in v5.s.CASES}
    rows.update({k:v5.w.run(a5,k,factory=v5.z.Shop) for k in v5.z.CASES})
    hashes = {k:v5.digest(v) for k,v in x.d.e.normalized(rows).items()}
    assert hashes == ref['matched_records']
    other = dict(controls={k:v5.controls5.run(a5,k) for k in v5.controls5.CASES},
                 alternate={k:v5.controls5.alternate(a5,k) for k in v5.controls5.ALT},
                 revisions=v5.m.revisions(a5), rewind=v5.z.rewind(a5))
    delta = continue_v5(a5,v5)
    assert delta['baseline'] == v5.digest(ref['preserved'])
    for k,data in other.items():
        assert x.d.e.normalized(data) == ref[k], k
    path = q.Memory(code)
    with patch.object(v5, 'load', lambda path:p.check.load(path.read_bytes().decode())):
        raw = x.archive.verify(path)
    known = x.o.read('../v5/raw.json')
    known['client']['candidate'] = b.SHA
    assert x.d.e.normalized(raw) == known
    groups = {k:dict(n=len(v),sha256=v5.digest(v)) for k,v in other.items()}
    plan = x.o.read('preserve.json')
    assert set(groups) | {'preserved'} == set(plan['groups'])
    assert all(plan['groups'][k] == v for k,v in groups.items())
    assert plan['groups']['preserved'] == dict(n=14,sha256=delta['baseline'])
    assert plan['records'] == v5.digest(hashes)
    expected = {(r['task'],r['proposal']):r for r in x.records('branches.csv') if r['arm']==x.t.FINAL}
    fixed = {r['task']:r for r in x.records('projection.csv')}
    proposals, changes = {}, {}
    for _,case,t in x.p.trials():
        key = case['task']
        for wording in ('plain','observed'):
            for swap in (False,True):
                assert x.p.terminal(a,case,wording,swap) == 'ready'
        if case['wording']=='plain':
            old = [fixed[key][x.t.FINAL+suffix] for suffix in ('_basket','_receipt')]
            new = list(x.matrix.project(a,case,t))
            if old != new:
                changes[key] = [old,new]
        for kind,ids in x.matrix.proposed(case):
            row = x.matrix.exercise(a,case,ids)
            seen = expected.pop((key,kind))
            assert all(str(val)==seen[k] for k,val in row.items()), (key,kind)
            proposals[key+'/'+kind] = row
    assert not expected and len(proposals) == 1079
    base = q.o.read('preserved.json')
    assert v5.digest(proposals) == base['proposals']['records']
    expected = b.read('../v13/behavior.json')['tail']
    assert expected['changed_predicates'] == changes and len(changes) == 64
    for k,v in dict(checks, proposals=proposals).items():
        assert expected['digests'][k] == v5.digest(v), k
    return dict(**delta, decisions=len(proposals), predicates=len(changes),
                public=v5.digest(raw), unchanged_v6=len(hashes))


def strict_failure(row):
    assert set(row) == {"unmatched", "file", "line", "fn", "reason"}
    assert row['unmatched'] and row['file']=='exercise5.py' and row['line']==62 and row['fn']=='preserved'
    name, keys = ast.literal_eval(row['reason'])
    assert name=='later' and sorted(keys)==CASES
    # exercise5 reports set iteration order, which varies across interpreters.
    return dict(row, reason=str((name,CASES)))


def independent(code):
    """Retain the historical indentation failure and test the original candidate unchanged."""
    import regress13
    test = regress13.independent
    rows = test.run(code)
    marker = 'ambiguous = len(keys) > 1'
    assert code.count(marker) == 1 and (' ' * 16 + marker) not in code
    assert code.splitlines()[11333] == ' ' * 14 + marker
    # Only the rejected global alternative gets the experimental mutation.
    alternate = code.replace(marker, marker + '\n              if ambiguous:\n                  self.field_terms[(owner, key)] = False')
    for label,source in (('global',alternate),('v12',code)):
        a = test.check.load(source)
        obj = test.lab.base.plan.stores.Store(a,'hidden-duty')
        obj.view['query'] = obj.view['query'].replace('It must use recycled paper.','Hemp cord, please.')
        obj.brief['items'][0]['musts'] = ['finish: matte']
        first,second = obj.view['opening']['results']
        first['attributes'] = dict(finish='matte',cord='hemp',Cord='nylon')
        second['attributes'] = dict(finish='matte',cord='hemp')
        row = test.lab.entry(a,obj,'mixed-case',True)
        mixed = test.check.d.e.normalized(dict(row,cart=obj.actual))
        assert mixed == b.read('../v12/independent.json')['mixed'][label]
        if label == 'global':
            assert row['terminal']==['leave'] and not row['contacts']
        else:
            assert row['terminal']==['pay'] and obj.actual=={second['sku']:2}
            assert len(row['contacts'])==1 and row['paid']+row['unknown']<=48855
            rows['mixed-offer'] = mixed
    return rows


def historical(rows, tail, code):
    """Retain the strict failure, compare all unaffected data and verify the continuation."""
    import history19, verify15 as original
    expected = original.tests.saved('history')
    initial = original.read('../v13/behavior.json')['history']
    failures = {k for k in initial if not rows[k]['matched']}
    assert failures == {'earlier','edges','panel'} and len(rows) == 32
    assert rows.keys() == expected.keys()
    for k in set(initial)-failures:
        assert rows[k]['matched'] and rows[k]['digest'] == history19.strict(k,b.SHA)
        expected[k]['digest'] = rows[k]['digest']
    expected['legacy'][original.prev.FINAL]['additional'] = rows['additional']
    rows['tail'] = strict_failure(rows['tail'])
    digest = b.sha(b.encode(rows).encode())
    data = deepcopy(rows)
    for group in (expected,data):
        for row in group['traces'][original.prev.FINAL].values():
            for e in row['trace']:
                del e['line']
    assert {k for k in expected if data[k] != expected[k]} == {'tail','independent'}
    assert data['independent'] == dict(unmatched=True,file='independent.py',line=90,fn='mixed_offer',reason='')
    observed = independent(code)
    assert len(observed) == 34 and observed == expected['independent']
    independent_result = dict(unmatched=data['independent'], matched=len(observed),
                              digest=b.sha(b.encode(observed).encode()))
    assert tail['decisions']==1079 and tail['predicates']==64
    checks = dict(groups=len(data),strict_failures=sorted(failures),matched=len(initial)-len(failures),
                  decisions=tail['decisions'],predicates=tail['predicates'])
    return dict(verified=True,strict=False,checks=checks,digest=digest,records=len(rows),
                unmatched=rows['tail'], continuation=tail, independent=independent_result)
