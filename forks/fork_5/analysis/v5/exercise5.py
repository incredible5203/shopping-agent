"""Run the v5 candidate and compare its full observations with pinned offline records."""
import ast
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/'v5-plan')]
import follow5 as z
from follow5 import m, o, s, w, d, PRE, FINAL
from matrix5 import f, c
import preserve5 as prior
import controls5

def load(path):
    assert path.parent == o.FORK and path.name in ('agent.py','agent_v5.py') and not path.is_symlink()
    raw = path.read_bytes()
    assert len(raw) < 900000 and o.sha(o.SOURCE) == o.SHA
    agent = d.load(raw.decode('utf-8'))
    allowed = set(json.loads((HERE/'allowlist.json').read_bytes())['models'])
    assert {agent.LIGHT,agent.HEAVY,agent.SPARE} == {
        'anthropic/claude-haiku-5.5','anthropic/claude-sonnet-5.5','openai/gpt-6-luna'} <= allowed
    return agent

def changes(data):
    def methods(raw):
        return {cls.name+'.'+fn.name:ast.dump(fn) for cls in ast.parse(raw).body if isinstance(cls,ast.ClassDef)
                for fn in cls.body if isinstance(fn,ast.FunctionDef)}
    old,new = methods(o.SOURCE),methods(data)
    assert old.keys() <= new.keys()
    return {k for k in new if old.get(k) != new[k]}

def digest(value):
    return o.sha(o.encode(value).encode())

def preserved(a):
    old = o.read('../v4/checks.json')
    expected = o.read('preserve.json')['workers'][FINAL]
    groups = {
        'later':lambda:f.m.probes(a),
        'episodes':lambda:d.episodes.episodes(a),
        'fresh':lambda:{k:d.run(a,k) for k in d.ALL},
        'multi':lambda:f.m.multi(a),
        'limits':lambda:{k:f.limits.special(a,k) for k in old['entrypoint']['limits']['matched_records']},
        'extra':lambda:w.additional.challenge(a),
        'repair':lambda:f.restored(a),
        'roles':lambda:c.aliases(a),
        'paths':lambda:{k:c.branch(a,k) for k in old['paths']},
        'recheck':lambda:{k:prior.x.recheck4.probe(a,k) for k in old['recheck']},
        'contact':lambda:f.revisit(a),
        'branches':lambda:d.focused(a),
        'prior':lambda:d.regress(a),
        'boundaries':lambda:prior.x.boundaries(a),
    }
    out = {}
    for name,run in groups.items():
        rows = d.e.normalized(run())
        if name in old['entrypoint']:
            hashes = {k:digest(v) for k,v in rows.items()}
            base = old['entrypoint'][name]['matched_records']
            assert hashes == base, (name, [k for k in set(hashes)|set(base) if hashes.get(k)!=base.get(k)])
            out[name] = dict(cases=len(rows),sha256=digest(hashes),differs={})
        else:
            assert rows == old[name], name
            out[name] = dict(cases=len(rows),sha256=digest(rows))
    assert out == expected
    return out

def assess(path):
    a = load(path)
    changed = changes(path.read_bytes())
    main,follow = o.read('matrix.json'),o.read('follow.json')
    assert follow['matched'][FINAL] == len(s.CASES)
    assert follow['control']['sha256'] == o.SHA
    expected = {**d.one(main['results'],PRE),**d.one(follow['results'],FINAL)}
    assert len(expected) == len(s.CASES) + len(z.CASES) == 184
    actual,visits = {},defaultdict(dict)
    limits = {}
    def profile(frame,event,arg):
        if event == 'return' and frame.f_code.co_qualname == 'Interview.revise_total':
            state = frame.f_locals['self']
            if state.total_bound is not None:
                limits[case] = dict(limit=list(state.total_bound),revision=state.version)
        if event != 'call' or frame.f_code.co_filename != '<plan>':
            return
        name = frame.f_code.co_qualname
        if name in changed:
            methods = visits[name]
            methods[case] = methods.get(case,0)+1
    saved = sys.getprofile()
    try:
        sys.setprofile(profile)
        for case in s.CASES:
            actual[case] = s.run(a,case)
        for case in z.CASES:
            actual[case] = w.run(a,case,factory=z.Shop)
        controls = {}
        for case in controls5.CASES:
            controls[case] = controls5.run(a,case)
        alternate = {}
        for key in controls5.ALT:
            case = 'alternate/'+key
            alternate[key] = controls5.alternate(a,key)
    finally:
        sys.setprofile(saved)
    actual = d.e.normalized(actual)
    assert actual == expected, [k for k in expected if actual.get(k) != expected[k]]
    assert set(visits) == changed, sorted(changed-set(visits))
    assert limits['consent/lowered']['limit'] == [8.5,'EUR']
    assert limits['consent/unconfirmed']['limit'] == [14.0,'EUR']
    assert limits['consent/lowered']['revision'] == limits['consent/unconfirmed']['revision'] + 1
    summary = o.read('summary.json')
    def totals(rows):
        return dict(cases=len(rows),outcomes=dict(Counter(r['outcome'] for r in rows)),
                    repeat=sum(len(r['terminal'])>1 for r in rows),contacts=sum(len(r['contacts']) for r in rows),
                    steps=sum(r['steps'] for r in rows),calls=sum(r['requests'] for r in rows),
                    paid=sum(r['paid'] for r in rows),uncertain=sum(r['unknown'] for r in rows),
                    peak=max(r['paid']+r['unknown'] for r in rows))
    counts = {'all':totals(list(actual.values()))}
    for group in ('first','follow',*s.SETS,'hold','cap'):
        keys = s.CASES if group=='first' else z.CASES if group=='follow' else [k for k in actual if k.split('/')[0]==group]
        counts[group] = totals([actual[k] for k in keys])
    assert counts == {k:v['selected'] for k,v in summary.items()}
    for key in ('calls','contacts','steps','peak'):
        assert counts['all'][key] <= dict(calls=1211,contacts=112,steps=537,peak=48855)[key]
    revisions = d.e.normalized(m.revisions(a))
    rewind = d.e.normalized(z.rewind(a))
    assert revisions == d.one(follow['revisions'],FINAL)
    assert rewind == d.one(follow['rewind'],FINAL)
    assert {k for k,r in revisions.items() if r['finished']} == {'true'}
    assert {k for k,r in rewind.items() if r['finished']} == {'renewed','no-change'}
    return dict(sha256=o.sha(path.read_bytes()),reference=o.SHA,plan=FINAL,changed=sorted(changed),
                entrypoint=visits,after_contact=limits,matched_records={k:digest(v) for k,v in actual.items()},totals=counts,
                revisions=revisions,rewind=rewind,controls=controls,alternate=alternate,preserved=preserved(a))

if __name__ == '__main__':
    assert __debug__
    source = o.FORK/('agent_v5.py' if '--frozen' in sys.argv else 'agent.py')
    print(o.encode(assess(source)),end='')
