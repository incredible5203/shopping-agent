"""Compare single safeguards and their combinations using the frozen control and both actual files."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import runpy
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import builder
from builder import CONTROL, FILES, HERE, plan, v
overlap = runpy.run_path(str(v.HERE/'overlap.py'))
p = overlap['p']
cart = runpy.run_path(str(HERE.parent/'v10-build/isolation.py'))['crossed']
ARMS = 'base P V A E D AED PAED AECD PAECDR PAECDV source distribution'.split()


def measure(label,path):
    arm = plan.ARM if label in FILES else label
    pin = v.c.info(v.variant(arm))['sha256']
    load = p.d.f.load
    def track(filename):
        assert filename==path
        agent = load(filename)
        assert path.samefile(agent.__file__) and agent.source_digest==pin
        return agent
    with patch.object(v,'write',{arm:path}.__getitem__), patch.object(p,'v',v), patch.object(p.d.f,'load',track):
        prior = p.measure(arm)
        rows = overlap['measure'](arm)
        grid = cart(track(path))
    return prior, rows, grid


def grade(rows,base):
    assert len(rows)==len(base)==153
    changes = []
    counts = Counter()
    for (name,mode),r in rows.items():
        key = name,mode
        old = base[key]
        assert old['wire'][:3]==r['wire'][:3] and old['calls']==r['calls']
        after = [item['name'] for item in r['wire']]+r['attempted']
        before = [item['name'] for item in old['wire']]+old['attempted']
        counts.update(observations=1,requests=r['calls'],changed_sequence=int(after!=before),
                      newly_open=int(old['finished'] and not r['finished']))
        if mode=='renew' or name in ('permit','poll','invited'):
            assert after==before and after.count('pay_now')==2
            counts['prescribed_attempts']+=1
        if name not in overlap['positive']|{'pending'}:
            assert r==old
        if mode in ('opaque','renew'):
            assert r==dict(old,state=r['state']) and r['state'][1:]==old['state'][1:]
        if before!=after:
            assert before[-1]=='pay_now' and after.count('pay_now')==1
            changes.append('/'.join(key))
    return dict(digest=p.d.digest(list(rows.values())),changes=changes,**counts)


def run():
    for path in FILES.values():
        builder.actual(path)
    legacy = v.c.read(v.HERE/'out/legacy.json')
    crossed = v.c.read(v.HERE/'out/overlap.json')
    grid = v.c.read(HERE.parent/'v10-build/out/isolation.json')['source']['crossed']
    with tempfile.TemporaryDirectory(dir=v.LAB.parent) as tmp, ProcessPoolExecutor(max_workers=4) as pool:
        paths = dict(base=CONTROL,**FILES)
        jobs = {k:pool.submit(measure,k,paths[k] if k in paths else v.write(k,Path(tmp))) for k in ARMS}
        before,baseline,ref = jobs['base'].result()
        assert grid['digest']==p.d.digest(list(ref.values()))
        results = {}
        for label in ARMS:
            arm = plan.ARM if label in FILES else label
            prior,rows,edits = jobs[label].result()
            # The imported v10 harness consults its candidate module again when
            # attaching identity to the measured actions in the parent process.
            with patch.object(p,'v',v):
                observed = p.summarize(arm,prior,before)
            expected = legacy.get(arm,dict(legacy['base'],**v.c.info(v.variant(arm))))
            assert observed==expected,(label,[k for k in observed if observed[k]!=expected[k]])
            assert edits==ref
            totals = Counter()
            for group in observed['groups'].values():
                totals.update(group)
            item = grade(rows,baseline)
            if arm in crossed:
                assert item['digest']==crossed[arm]['digest']
            results[label] = dict(sha256=observed['sha256'],digest=observed['digest'],
                                  totals=totals,overlap=item,earlier_edits=grid)
            print(label,item['changed_sequence'],file=sys.stderr,flush=True)
    for name in ('source','distribution'):
        for probe,row in jobs[name].result()[1].items():
            owner = {'capture':'P','accepted':'P','identifier':'P','exit':'A','except':'E',
                     'gone':'D','pending':'V'}.get(probe[0],'base')
            assert row==jobs[owner].result()[1][probe],(name,probe)
    assert results['source']==results['distribution']
    return results


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
