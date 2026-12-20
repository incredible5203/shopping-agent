"""Interleaved and standalone dispatch tests. No network, model generation or payment."""
import sys,json,runpy
from pathlib import Path
from functools import lru_cache
if hasattr(runpy,'_get_code_from_file'):runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
J=Path(__file__).parent
A=J.parent
V=runpy.run_path(str(J/'gift-Codex.py'))
W=V['W']
P=runpy.run_path(str(A/'v77-plan/edits-Codex.py'))
D=runpy.run_path(str(A/'v77-plan/measure-Codex.py'))
def run(q,arm):
    path=q/f'arms/{arm}.py'
    results={'edits':P['run'](path,'control'),'gift':V['run'](path)}
    groups=W['work']((q,arm))[1]
    results['wood']={m+'/'+k:v for m,rows in groups.items()for k,v in rows.items()}
    for key,rows in results.items():
        p=q/f'{key}-{arm}.json'
        p.write_text(json.dumps(rows,sort_keys=True))
        before=D['read'](q/f'{key}-v77.json')
        d=D['diff'](before,D['read'](p))
        print(arm,key,d['errors'],*(len(d[k])for k in ('gains','losses','new','more','actual_changes')),flush=True)
    if arm in ('v77','stop','hold','pair','union','words','chain','last','signal','final'):
        (q/f'alternating-{arm}.json').write_text(json.dumps(W['interleave'](q,arm,groups)))
if __name__=='__main__':
    q=Path(sys.argv[1])
    for arm in sys.argv[2:]:run(q,arm)
