import os, sys, runpy, types
from pathlib import Path
repo,scratch=map(Path,sys.argv[1:3]); label, version=sys.argv[3:5]
files=scratch/version
os.environ['ORO_PRIVATE_ROOT']=str(repo)
for name in ('src','src.agent'):
    sys.modules[name]=types.ModuleType(name)
mod=types.ModuleType('src.agent.proxy_client')
class Forbidden:
    def __init__(self,**kw): raise AssertionError('offline only')
mod.ProxyClient=Forbidden
sys.modules[mod.__name__]=mod
base=repo/'notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-mixed'
if label.startswith('p12'):
    p=repo/'notes/review-evidence/anthony-probes/r17-e8bb2e5b/mixed'; sys.path.insert(0,str(p))
    import common
    common.CUR_X0=str(files/'agent.py'); common.CUR_X1=str(files/'agent_v1.py')
    os.environ['MIXED_TARGET_DIR']=str(files)
    script=p/'p12_safety.py'
    if label=='p12':runpy.run_path(str(script),run_name='__main__')
    else:
        source=script.read_text()
        head=source.split("print('\n## A.",1)[0]
        block=source[source.index('# ------------------------------------------------------------------ C.'):source.index('# ------------------------------------------------------------------ D.')]
        old="ev = {'id': 'dl-1', 'new_price': self.new, 'currency': 'US cents'}"
        new="ev = {'event_id': 'change-1', 'target': {'product_id': 'dl-1', 'sku': ''}, 'kind': 'price_change', 'new_price': self.new, 'currency': 'US cents'}"
        assert block.count(old)==1
        exec(compile(head+block.replace(old,new),str(script),'exec'),{'__file__':str(script),'__name__':'__main__'})
elif label=='indifference':
    sys.path.insert(0,str(repo/'notes/review-evidence/anthony-probes/r15-62b7640/mixed'))
    import x0h
    x0h.AGENT=str(files/'agent.py')
    script=base/'fresh17/f_nopref17.py'
    sys.argv=[str(script),'x0','2']
    runpy.run_path(str(script),run_name='__main__')
elif label=='approval':
    script=base/'appr/p_appr17.py'
    data=script.read_text().replace("('X1', 'new'): R + 'alternate.py'", "('X1', 'new'): "+repr(str(files/'agent_v1.py')))
    sys.argv=[str(script),'X1','new']
    exec(compile(data,str(script),'exec'),{'__file__':str(script),'__name__':'__main__'})
else:
    engine='x0' if label in {'compare','x0-followup'} else 'x1'
    filename={'compare':'f_compare_sweep17.py','search':'f_search_sweep17b.py','x0-followup':'f_followup17.py','x1-followup':'f_followup17.py'}[label]
    sys.path.insert(0,str(repo/'notes/review-evidence/kevin-probes/r15-62b7640/review-mixed'))
    if engine=='x0':
        import common0, hx0
        hx0.VERSIONS['new']=str(files/'agent.py')
    else:
        import common1, hx1
        hx1.VERSIONS['new']=files/'agent_v1.py'
    script=base/'fresh17'/filename
    sys.argv=[str(script),engine+':new']+(['--noevent'] if label=='search' else [])
    runpy.run_path(str(script),run_name='__main__')
