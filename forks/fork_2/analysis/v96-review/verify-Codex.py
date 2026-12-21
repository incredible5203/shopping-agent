"""Reconstruct the programs, check each v96 baseline and independently rescore the primary changes."""
from collections import Counter
from pathlib import Path
import json, runpy, sys, tempfile

A = Path(__file__).resolve().parent
P = runpy.run_path(str(A / 'proposals-Codex.py'))
J, H, sha, pack, read = [P[k] for k in ('J','H','sha','pack','read')]
Q = runpy.run_path(str(J/'quantity-Codex.py'))
X, D = H['X'],H['D']
base_dir = A.parent/'v96-plan'
physical = read(A.parent/'v96-build/physical-Codex.json')

def unpack(name,path=A):
    f = path/(name+'-Codex.json.xz')
    d = read(f.with_suffix(''))
    assert sha(f.read_bytes())==d['archive']
    return d,D['unpack'](f)

def check():
    with tempfile.TemporaryDirectory() as folder:
        meta = P['prepare'](Path(folder))
    assert meta == read(A/'programs-Codex.json')
    programs = meta['programs']
    part = runpy.run_path(str(A/'split-Codex.py'))['parts']
    sources = P['build']()[0]
    programs['pair'] = P['meta'](part(sources['compact'],sources['combined'])['pair'])
    assert programs['pair']==read(A/'split-Codex.json')['programs']['pair']
    plans = {a:unpack(a) for a in ('edit','compact','combined','pair')}
    plans['window'] = unpack('joint',J)
    assert plans['compact'][1]==plans['window'][1]
    assert plans['compact'][0]['results']==plans['window'][0]['results']
    for a,(report,diff) in plans.items():
        assert report['program']==programs[a]
        assert report['results'].keys()==physical['panels'].keys()
        assert sum(d['n'] for d in report['results'].values())==39554
        for n,d in report['results'].items():
            baseline = physical['panels'][n]
            assert d['baseline']==baseline['observed'] and d['n']==baseline['visits']
            assert (n in diff)==('changes' in d)==(d['observed']!=d['baseline'])
    X['control'].__globals__.update(before=D['unpack'](A.parent/'v95-plan/decision-Codex.json.xz'),
                                   modified=D['unpack'](A.parent/'v95-build/changes-Codex.json.xz'))
    main = D['unpack'](base_dir/'full-Codex.json.xz')
    fees = D['unpack'](base_dir/'limits-Codex.json.xz')
    extra = Q['R']['B']['decks']()
    groups = set(plans['combined'][1])
    assert groups==set(plans['edit'][1])|set(plans['window'][1])
    results = {a:dict(primary=Counter(),changed={}) for a in plans}
    for n in sorted(groups | set(D['panels'])):
        if n in D['panels']:
            m,cs,b = X['control'](n)
            b = b | main.get(n,{})
        else:
            m,cs = extra[n]
            b = fees[n]['base95'] | fees[n]['guard96']
        assert sha(pack(cs))==physical['panels'][n]['inputs']
        digest = sha(pack(b))
        for arm,(doc,diff) in plans.items():
            primary = results[arm]['primary']
            changes = results[arm]['changed']
            delta = diff.get(n,{})
            w = plans['window'][1].get(n,{})
            e = plans['edit'][1].get(n,{})
            assert not (w.keys() & e.keys()) and plans['combined'][1].get(n,{})==w|e
            d = doc['results'][n]
            assert b.keys()==cs.keys() and delta.keys()<=b.keys()
            assert digest==d['baseline'] and (sha(pack(b|delta)) if delta else digest)==d['observed']
            if arm=='pair':
                assert all(delta[k]==r for k,r in w.items())
                assert all(plans['combined'][1][n][k]==r for k,r in delta.items())
            summary = Counter()
            for k,c in cs.items():
                old,t = b[k],delta.get(k,b[k])
                if k in delta:
                    summary.update(Q['summarize'](c,old,t))
                    assert old!=t and not t['effort']['models'] and not t['effort']['cost']
                    assert len(t['actions'])<=c['limit']
                    if t['result']['writes']!=old['result']['writes']:
                        assert not c['expected']['writes'] and not t['result']['writes']
                if n in D['panels']:
                    primary.update(H['counts'](c,old,t))
            if delta:
                assert summary==d['changes']
                assert not any(summary[k] for k in ('lost','new','contacts','extra','local','unfinished'))
                changes[n]=dict(summary)
    for arm,result in results.items():
        print(arm,result['primary'],flush=True)
    assert results['window']==results['compact']
    joint = results['combined']['primary']
    assert (joint['n'],joint['correct'],joint['valid'],joint['charges'],joint['edit'])==(34640,33796,10528,660,0)
    assert joint['gains']==720 and not joint['lost']
    return results

if __name__ == '__main__':
    result = check()
    if '--record' in sys.argv:
        (A/'verified-Codex.json').write_text(json.dumps(result,indent=1,sort_keys=True)+'\n')
    assert result==read(A/'verified-Codex.json')
