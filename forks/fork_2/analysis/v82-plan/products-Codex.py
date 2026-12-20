"""Rebase the count and product checks on v81. These alternatives are separate from the dialogue proposal."""
from pathlib import Path
from functools import lru_cache
import runpy,sys,json
if hasattr(runpy,'_get_code_from_file'):runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
J=Path(__file__).parent
T=runpy.run_path(str(J/'trials-Codex.py'))
D=runpy.run_path(str(J.parent/'v81-plan/products-Codex.py'))
E=runpy.run_path(str(J.parent/'v81-plan/evidence-Codex.py'))
D['source'].__wrapped__.__globals__['T']=T
arms=['v81','counts','spoken','supported','singles','multiple']
def source(arm):return T['base']if arm=='v81'else D['source'](arm)
def run(q,arm):
    c=runpy.run_path(str(J.parent/'v74-plan/pack-Codex.py'))
    path=q/f'arms/{arm}.py'
    if arm=='v81':assert path.read_text()==source(arm)
    else:path.write_text(source(arm))
    rows=D['A']['index'](c['run'](arm))
    assert len(rows)==138
    (q/f'products-{arm}.json').write_text(json.dumps(dict(rows=rows,roles=E['run'](path)),sort_keys=True))
    print(arm,sum(r['grade']for r in rows.values()),sum(r['final']['decision']=='order'and not r['grade']for r in rows.values()),flush=True)
if __name__=='__main__':
    q=Path(sys.argv[1]).parent
    for arm in sys.argv[2:]:run(q,arm)
