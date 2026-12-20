"""Measure full dispatches and all interaction arms against an unchanged buyer contract."""
from pathlib import Path
from functools import lru_cache
import runpy,sys,json,lzma
if hasattr(runpy,'_get_code_from_file'):runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
J=Path(__file__).parent
A=J.parent
N=A/'v81-plan'
H=A/'v81-build'
T=runpy.run_path(str(J/'trials-Codex.py'))
S=runpy.run_path(str(N/'screen-Codex.py'))
P=runpy.run_path(str(N/'pairs-Codex.py'))
load=lambda p:json.loads(lzma.decompress(p.read_bytes()))
@lru_cache(None)
def earlier():
    data={n:d['v80']|d['bsqwch']for n,d in load(N/'outcomes-Codex.json.xz').items()if n!='studio'}
    return data|{n:r['bsqwch']for n,r in load(H/'holdouts-Codex.json.xz').items()}
def run(q,scope,arms):
    w=runpy.run_path(str(J/'workshop-Codex.py'))
    for arm in arms:
        p=q/f'arms/{arm}.py'
        for name in scope.split(','):
            if name=='small':data=w['run'](p,True)
            elif name=='workshop':data=w['run'](p)
            elif name=='wide':data=S['S']['run'](p,True)
            elif name=='language':data=S['S']['parse'](p)
            elif name=='syntax':data=runpy.run_path(str(H/'frames-Codex.py'))['syntax'](p)
            elif name in ('frames','repairs','frames2','repairs2'):
                m=runpy.run_path(str(H/(name.rstrip('2')+'-Codex.py')))
                if name.endswith('2'):m.get('S',m)['detail']['material']='steel'
                data=m['run'](p)
            else:data=runpy.run_path(str(S['files'][name]))['run'](p)
            dest=q/f'{name}-{arm}.json'
            dest.write_text(json.dumps(data,sort_keys=True))
            rows=json.loads(dest.read_bytes())
            if name=='small' or name=='workshop'and arm=='v81':
                print(name,arm,len(data),sum(not r['errors']for r in rows.values()),flush=True)
                continue
            ref=earlier()[name]if name!='workshop'else json.loads((q/'workshop-v81.json').read_bytes())
            if name in ('syntax','language')or arm in ('local','v81'):
                assert ref==rows,name
                continue
            d=P['M']['diff'](ref,rows)
            print(name,arm,len(rows),*(len(d[k])for k in ('gains','losses','new','more','actual_changes')),d['losses'][:1],d['new'][:1],flush=True)
if __name__=='__main__':run(Path(sys.argv[1]),sys.argv[2],sys.argv[3:])
