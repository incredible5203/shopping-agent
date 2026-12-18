"""Compare the physical v12 files to the frozen v11 and each planned treatment."""
from collections import Counter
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


def run():
    legacy = v.c.read(v.HERE/'out/legacy.json')
    crossed = v.c.read(v.HERE/'out/overlap.json')
    grid = v.c.read(HERE.parent/'v11-build/out/isolation.json')['source']['earlier_edits']
    results = {}
    with tempfile.TemporaryDirectory(dir=v.LAB.parent) as tmp, patch.object(p,'v',v):
        paths = dict(base=CONTROL,**FILES)
        for label in ('base','P','D','H','PD','PH','DH','PDH','UBR','source','distribution'):
            arm = plan.ARM if label in FILES else label
            path = paths[label] if label in paths else v.write(label,Path(tmp))
            if label in FILES:
                builder.actual(path)
            pin = v.c.info(v.variant(arm))['sha256']
            load = p.d.f.load
            def checked(filename):
                assert filename==path
                a = load(filename)
                assert path.samefile(a.__file__) and a.source_digest==pin
                return a
            with patch.object(v,'write',{arm:path}.__getitem__),patch.object(p.d.f,'load',checked):
                rows = overlap['measure'](arm)
                item = dict(sha256=pin,digest=p.d.digest(list(rows.values())))
                assert item['digest']==crossed[arm]['digest']
                if label=='base':
                    baseline=rows
                item['changed'] = sorted('/'.join(k) for k,r in rows.items() if r!=baseline[k])
                assert item['changed']==sorted(x['probe'] for x in crossed[arm]['changes'])
                if arm in legacy:
                    observed=p.measure(arm)
                    if label=='base':
                        before=observed
                    summary=p.summarize(arm,observed,before)
                    assert summary==legacy[arm]
                    totals=Counter()
                    for group in summary['groups'].values():
                        totals.update(group)
                    item.update(legacy=summary['digest'],totals=totals)
                if label in paths:
                    edits=cart(checked(path))
                    assert len(edits)==72 and p.d.digest(list(edits.values()))==grid['digest']
                    item['earlier_edits']=grid
                results[label]=item
                print(label,item['changed'],file=sys.stderr,flush=True)
    assert results['source']==results['distribution']
    return results


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
