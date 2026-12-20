"""Measure public differences from the frozen v80 for each store and every retained dispatch study."""
from pathlib import Path
from functools import lru_cache
import runpy,sys,json,lzma
if hasattr(runpy,'_get_code_from_file'):runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
J=Path(__file__).parent
A=J.parent
N=A/'v80-plan'
H=A/'v80-build'
M=runpy.run_path(str(A/'v79-plan/measure-Codex.py'))
S=runpy.run_path(str(J/'studio-Codex.py'))
files=runpy.run_path(str(N/'screen-Codex.py'))['files']|{'bounds':N/'boundaries-Codex.py','lighting':H/'lighting-Codex.py','packs':H/'packs-Codex.py'}
@lru_cache(None)
def earlier():
    read=lambda p:json.loads(lzma.decompress(p.read_bytes()))
    data={n:d['v79']|d['ftnvp']for n,d in read(N/'outcomes-Codex.json.xz').items()}
    return data|{n:d['ftnvp']for n,d in read(H/'holdouts-Codex.json.xz').items()}
def run(q,scope,arms):
    for arm in arms:
        p=q/f'arms/{arm}.py'
        for name in scope.split(','):
            if name=='language':
                raw=S['parse'](p)
                (q/f'{name}-{arm}.json').write_text(json.dumps(raw,sort_keys=True))
                print(name,arm,len(raw),sum(r[0]!=r[1]for r in raw.values()),sum(r[0]!=r[2]for r in raw.values()),flush=True)
                continue
            if name=='wide':data=S['run'](p,True)
            else:data=runpy.run_path(str(files[name]))['run'](p)
            dest=q/f'{name}-{arm}.json'
            dest.write_text(json.dumps(data,sort_keys=True))
            ref=M['read'](q/f'{name}-v80.json')if name=='wide'else earlier()[name]
            rows=M['read'](dest)
            if arm=='v80':assert ref==rows
            d=M['diff'](ref,rows)
            print(name,arm,len(rows),*(len(d[k])for k in ('gains','losses','new','more','actual_changes')),d['losses'][:1],d['new'][:1],flush=True)
if __name__=='__main__':run(Path(sys.argv[1]),sys.argv[2],sys.argv[3:])
