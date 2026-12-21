"""Reproduce the rejected arm's failure on the unchanged minimal request fixture."""
from pathlib import Path
from tempfile import TemporaryDirectory
from functools import lru_cache
import runpy,sys,json
if hasattr(runpy,'_get_code_from_file'):runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
J=Path(__file__).parent
A=J.parent
T=runpy.run_path(str(J/'trials-Codex.py'))
L=runpy.run_path(str(A/'v81-build/frames-Codex.py'))['F']['load']
B=runpy.run_path(str(A/'v48-plan/boundary-Codex.py'))
def check():
    out={}
    with TemporaryDirectory()as d:
        for a in ('v84','sbpr','priced'):
            p=Path(d)/f'{a}.py'
            p.write_text(T['build'](a))
            agent=L(str(p))
            try:out[a]=B['scopes'](agent)
            except AttributeError as ex:
                assert a=='sbpr'and ex.name=='recipient'and type(ex.obj).__name__=='SimpleNamespace'
                out[a]=dict(failure=type(ex).__name__,object=type(ex.obj).__name__,field=ex.name)
    assert 'failure'in out['sbpr']and out['v84']==out['priced']
    assert len(out['v84'])==len(B['E']['CASES'])>0
    return out
if __name__=='__main__':print(json.dumps(check(),sort_keys=True,indent=1))
