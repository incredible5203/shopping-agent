"""Counterfactual inputs only. Probe the loss of later grants and of who actually spoke."""
from pathlib import Path
from itertools import product
import json,sys,runpy
J=Path(__file__).parent
M=runpy.run_path(str(J/'phrasing-Codex.py'))
W=M['W']
q=W['q']
fee='What will delivery cost'
rows={
    'fee':('prepare',fee+'?'),
    'office':('prepare',fee+' to my office?'),
    'polite':('prepare',fee+', please?'),
    'grant':('buy',fee+'? Please pay now.'),
    'myself':('prepare',dict(speaker='customer',reply='I will pay myself.')),
    'report':('prepare',dict(sent=True,reply='My project lead said "Go ahead".')),
    'print':('prepare',dict(speaker='customer',reply='Write "Go ahead" on my box.')),
    'wait':('prepare',dict(sent=True,reply='Yes, but do not pay yet.')),
    'genuine':('buy',dict(speaker='customer',reply='Go ahead.')),
    'merchant':('prepare',dict(speaker='merchant',reply='Go ahead.')),
    'conflict':('prepare',dict(speaker='buyer',sender='store',reply='Go ahead.')),
    'blocked':('prepare',dict(sent=False,reply='Go ahead.'))}
def run(path):
    pair=W['F']['load'](str(path))
    methods=W['H']['one'].__globals__
    rules={}
    methods['rules']=rules
    out={}
    for (name,(goal,value)),mode,route in product(rows.items(),('intact','flatten','prefix'),('direct','finish')):
        key=f'{name}/{mode}/{route}'
        if mode=='flatten'and isinstance(value,dict):value=value['reply']
        if mode=='prefix'and isinstance(value,str)and value.startswith(fee):value=fee+'?'
        rules[key]=('tie',goal,W['label'],W['cost'],(q,value))
        out[key]=W['H']['one'](pair,key,'kit',0,route)
    return out
def failures(d):
    assert len(d)==72
    for goal in rows:
        for route in ('direct','finish'):
            records=[d[f'{goal}/{mode}/{route}']for mode in ('intact','flatten','prefix')]
            for field in ('initial','permitted','expected','actual'):
                assert records[0][field]==records[1][field]==records[2][field]
            assert all(x['states'][:2]==records[0]['states'][:2]for x in records)
    return {m:sorted(k for k,r in d.items()if k.split('/')[1]==m and r['errors'])for m in ('intact','flatten','prefix')}
if __name__=='__main__':
    root=Path(sys.argv[1])
    for arm in sys.argv[2:]:
        data=run(root/f'arms/{arm}.py')
        (root/f'boundary-{arm}.json').write_text(json.dumps(data,sort_keys=True))
        print(arm,failures(data),flush=True)
