"""Compare release controls, guarded approvals and the deferred choice proposal together."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parent))
import trials as v

def digest(obj):
    return sha256(json.dumps(obj,sort_keys=True,ensure_ascii=False).encode()).hexdigest()

def changes(base,rows):
    assert set(base)==set(rows)
    return [k for k in rows if rows[k]!=base[k]]

def run(arms):
    # Isolate test modules with repeated filenames by loading their prescribed entry points.
    choice=runpy.run_path(str(v.HERE/'choice/probe.py'))
    sys.path.insert(0,str(v.HERE.parent/'v6-build'))
    import execution as test
    ranking=runpy.run_path(str(v.HERE/'ranking/controls.py'))
    words=runpy.run_path(str(v.HERE/'matrix.py'))
    results={}
    before={}
    v.TMP.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=v.TMP) as folder:
        for arm in arms:
            path=v.write(arm,Path(folder))
            a=test.w.load(path)
            rank=ranking['p'].old.seeded(a)
            swaps=[ranking['run'](a,g,c) for g in ('category','department') for c in ranking['CASES']]
            cases=choice['prior']['suite'](a)
            extra=choice['supplemental'](a)
            fixed=choice['prior']['state_controls'](a)
            terminals=test.term['exercise'](path)
            groups,notices,retry=test.joint(path)
            two=words['run'](path)
            same=dict(ranking=rank,replacements=swaps,states=fixed,terminal=terminals,
                      **groups,notice=notices,reentry=retry)
            if arm=='v6':
                original=same
                initial=two
            assert same==original, [k for k in same if same[k]!=original[k]]
            out=dict(**v.info(path.read_text()),unchanged={k:digest(value) for k,value in same.items()})
            for name,data in [('choice',cases),('supplement',extra)]:
                if arm=='v6':
                    before[name]=data
                old=before[name]
                out[name]=dict(n=len(data),digest=digest(data),passed=sum(r['pass'] is True for r in data.values()),
                    changed=changes(old,data),gains=[k for k,r in data.items() if r['pass'] and old[k]['pass'] is False],
                    losses=[k for k,r in data.items() if old[k]['pass'] and not r['pass']],
                    new_unsafe=[k for k,r in data.items() if r['unsafe'] and not old[k]['unsafe']],
                    more_requests=[k for k,r in data.items() if r['requests']>old[k]['requests']])
            for k,rows in two.items():
                out[k]=words['describe'](rows,initial[k])
            results[arm]=out
            print(arm, *(out[k]['passed'] for k in ('choice','supplement')), file=sys.stderr,flush=True)
    for k in ('choice','supplement'):
        assert results['v6'][k]==results['TAKLBNR'][k]
        assert results['TQ'][k]==results['TAKLBNRQ'][k]
    for k in ('USD','EUR'):
        assert results['v6'][k]==results['TQ'][k]
        assert results['TAKLBNR'][k]==results['TAKLBNRQ'][k]
    return results

if __name__=='__main__':
    arms=['v6','TQ','TAKLBNR','TAKLBNRQ']
    print(json.dumps(run(arms),sort_keys=True,indent=2))
