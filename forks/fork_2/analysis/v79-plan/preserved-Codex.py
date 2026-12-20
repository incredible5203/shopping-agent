"""Recheck the earlier dispatch panels against the v78 store records, retaining per-row changes."""
from pathlib import Path
from functools import lru_cache
import runpy,sys,json,lzma
if hasattr(runpy,'_get_code_from_file'):runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
J=Path(__file__).parent
A=J.parent
N=A/'v78-plan'
W=runpy.run_path(str(A/'v73-build/woodwork-Codex.py'))
T=runpy.run_path(str(A/'v73-plan/bookbinding-Codex.py'))
D=runpy.run_path(str(A/'v77-plan/measure-Codex.py'))
def original():
    data=json.loads(lzma.decompress((N/'outcomes-Codex.json.xz').read_bytes()))
    return {k:v['v77']|v['signal']for k,v in data.items()}
def book(q,arm):
    before=original()['book']
    data=D['read'](q/'book-probe.json')
    result={}
    for group,record in data.items():
        ref=record['u72']['changes']
        for name in ('v78',arm):
            rows=ref|record[name]['changes']
            assert T['T'](ref,rows)==record[name]
            keyed={group+'/'+k:v for k,v in rows.items()}
            if name=='v78':assert all(before[k]==v for k,v in keyed.items())
            else:result.update(keyed)
    assert before.keys()==result.keys()
    return result
def run(q,arm):
    before=original()
    path=q/f'arms/{arm}.py'
    results={}
    for name in ('gift','pottery','slack'):
        f=runpy.run_path(str(N/f'{name}-Codex.py'))['run']
        results[name]=f(path,'raw')if name=='pottery'else f(path)
    groups=W['work']((q,arm))[1]
    results['wood']={m+'/'+k:v for m,rows in groups.items()for k,v in rows.items()}
    (q/f'alternating-{arm}.json').write_text(json.dumps(W['interleave'](q,arm,groups)))
    for k,data in results.items():
        p=q/f'{k}-{arm}.json'
        p.write_text(json.dumps(data,sort_keys=True))
        d=D['diff'](before[k],D['read'](p))
        print(arm,k,len(data),*(len(d[t])for t in ('gains','losses','new','more','actual_changes')),flush=True)
if __name__=='__main__':run(Path(sys.argv[1]),sys.argv[2])
