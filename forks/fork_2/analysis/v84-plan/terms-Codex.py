"""Hold the request, price and receipt fixed while introducing a trailing sentence and one cent of headroom."""
from pathlib import Path
from itertools import product
from functools import lru_cache
import runpy,inspect,json,sys
if hasattr(runpy,'_get_code_from_file'):runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
J=Path(__file__).parent
C=runpy.run_path(str(J/'contracts-Codex.py'))
R,H,T=map(C.get,('R','H','T'))
scope=H['one'].__globals__
s=inspect.getsource(H['start'])
assert s.count('    ep.chat=')==s.count('int(kind=="low")')==1
s=s.replace('int(kind=="low")','int(kind.endswith(" low"))')
s=s.replace('    ep.chat=',"""    ep.request+=clauses[kind.split()[0]]
    ep.chat=""")
exec(compile(s,'<price contrast>','exec'),ctx:=dict(scope,clauses=C['clauses']))
scope['start']=ctx['start']
tag,fee,thanks,yes,waive=(R[k]for k in ('tag','fee','thanks','yes','waive'))
rules={}
for kind in ('ordinary','incidental','contrast'):
    for price in ('low','tie'):
        for name,turns in [('immediate',[yes]),('later',[tag,fee,yes]),('waiver',[tag,fee,waive]),('wait',[tag,fee,thanks])]:
            allowed=name=='waiver'or price=='tie'and name!='wait'
            rules[kind+'/'+price+'/'+name]=(kind+' '+price,'buy'if allowed else 'prepare',*turns)
scope.update(rules=rules,forms=R['forms'])
arms=C['arms']
if __name__=='__main__':
    for a in arms:
        root=Path(sys.argv[1])
        path=root/f'arms/{a}.py'
        assert path.read_text()==T['build'](a)
        pair=H['F']['load'](str(path))
        data={'/'.join(map(str,k)):H['one'](pair,*k)for k in product(rules,R['forms'],(0,1),('direct','finish'))}
        (root/f'terms-{a}.json').write_text(json.dumps(data,sort_keys=True))
        print(a,len(data),sum(not r['errors']for r in data.values()),flush=True)
