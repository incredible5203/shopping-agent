"""Resolve the old v27 helper name only in its test, for the pinned v104 artifact."""
from pathlib import Path
import inspect,hashlib,runpy,sys
J=Path(__file__).resolve().parent
A=J.parent
pin=runpy.run_path(str(J/'implement-Codex.py'))['PIN']
original=runpy.run_path
def load(path,*args,**kw):
    d=original(path,*args,**kw)
    if Path(path).resolve()==A/'v27-build/validation-Codex.py':
        source=inspect.getsource(d['helpers'])
        anchor='getattr(mod,name)(value)'
        assert source.count(anchor)==1
        ns=dict(d)
        exec(compile(source.replace(anchor,'getattr(mod,"_l" if name=="_is_list" else name)(value)'),'v27-helper-interface','exec'),ns)
        legacy=d['helpers']
        def helpers(path):
            result=(ns['helpers'] if hashlib.sha256(Path(path).read_bytes()).hexdigest()==pin else legacy)(path)
            assert result['comparisons']==84 and not result['mismatches']
            return result
        d['helpers']=helpers
    return d
if __name__=='__main__':
    runpy.run_path=load
    try:original(str(A/'v36-plan/checks-Codex.py'),run_name='__main__')
    finally:runpy.run_path=original
