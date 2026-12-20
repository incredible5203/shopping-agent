"""Recheck edit rights separately from charge rights after observing the shared question reader."""
from pathlib import Path
from functools import lru_cache
import runpy,sys,json
if not __debug__:raise SystemExit('Require assertions')
if hasattr(runpy,'_get_code_from_file'):runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
J=Path(__file__).parent
V=runpy.run_path(str(J.parent/'v82-plan/verify-Codex.py'))
L=runpy.run_path(str(J/'objects-Codex.py'))
T=L['T']
read=V['read']
panels={'objects':('v82','surface','mqwax','combined'),'cancellation':('v82','w','mqw','mqwax','surface','combined')}
def code(a):return L['program'](a)if a in panels['objects']else T['build'](a)
def check(q=None):
    if q is None:
        data=V['unpack'](J/'edits-Codex.json.xz')
    else:
        data={}
        for name,arms in panels.items():
            ref=read(q/f'{name}-v82.json')
            data[name]={'v82':ref}
            for a in arms:
                assert (q/f'arms/{a}.py').read_text()==code(a)
                if a!='v82':data[name][a]=V['delta'](ref,read(q/f'{name}-{a}.json'))
        (q/'edits-Codex.json.xz').write_bytes(V['pack'](data))
    out={'records':V['digest'](data)}
    for name,arms in panels.items():
        group=out[name]={}
        r=data[name]
        ref=r['v82']
        assert set(r)==set(arms)
        for a in arms:
            rows=ref|r[a]
            if a!='v82':assert r[a]==V['delta'](ref,rows)
            assert V['no_harm'](name,ref,rows)==0
            metric=V['P']['measure'](ref,rows)
            assert len(code(a).encode())<900000
            group[a]=dict(metric,sha256=T['H'](code(a)),bytes=len(code(a).encode()),cases=len(rows),
                failed=[k for k,v in sorted(rows.items())if v['errors']])
            if name=='cancellation':
                assert len(rows)==384 and all(not v['public']['paid']for v in rows.values())
                if a in ('w','mqw','mqwax'):
                    assert all(v['errors']==(['unauthorized edit','cart']if k.split('/')[0].endswith(' pair')and '/0/'in k else [])for k,v in rows.items())
                    assert metric['totals']['steps']==2192 and metric['totals']['writes']==144
            else:
                assert len(rows)==336
                for field in ('alone','fee','reverse'):
                    for k,v in rows.items():
                        if k.startswith('box/'+field+'/'):assert v['errors']==rows[k.replace('box/','parcel/')]['errors']
        assert V['no_harm'](name,ref|r['mqwax'],ref|r['combined'])==0
        assert V['no_harm'](name,ref|r['surface'],ref|r['combined'])==0
    if not q:assert out==read(J/'edits-Codex.json')
    return out
if __name__=='__main__':
    if sys.argv[1]=='--archive':
        check()
        print('Recomputed all paired cancellation and surface contrasts.')
    else:print(json.dumps(check(Path(sys.argv[1])),indent=1,sort_keys=True))
