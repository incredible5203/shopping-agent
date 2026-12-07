import json, sys
from collections import Counter
sys.path.insert(0,'.')
import tr
def strip(x):
    if isinstance(x,dict): return {k:strip(v) for k,v in x.items() if k not in ('step',)}
    if isinstance(x,list):
        v=[strip(y) for y in x]
        if v and all(isinstance(y,dict) for y in v): v=sorted(v,key=lambda y: json.dumps(y,sort_keys=True))
        return v
    return x
def okey(o):
    if o is None: return None
    o={'source':o['source'],'value':strip(o['value'])}
    v=o['value']
    if o['source']=='terminal_calls':
        return 'calls:'+json.dumps(v,sort_keys=True)[:120]
    parts=[]
    for f in ('orders','purchases','bought','order_info'):
        if f in v:
            parts.append(f+'='+json.dumps(v[f],sort_keys=True)[:160]); break
    return ';'.join(parts)
def cand(e):
    c=e.get('candidate') or {}
    f=c.get('file') or '?'; i=c.get('identity') or '?'
    if f.startswith(('miners/02_multi_optimizer/','implementations/multi_optimizer/')):
        return 'M1' if f.endswith(('agent_v1.py','alternate.py')) else 'M0'
    return 'other:'+i.split('.')[-2][:6]+'.'+i.split('.')[-1]
def multiset(inv):
    out={}
    for side in ('control','current'):
        t=tr.load(side,inv)
        c=Counter()
        for e in t['episodes']:
            c[(cand(e), okey(tr.order_view(e)))]+=1
        out[side]=c
    return out
if __name__=='__main__':
    for inv in map(int, sys.argv[1:]):
        m=multiset(inv)
        keys=sorted(set(m['control'])|set(m['current']), key=str)
        print('==', inv)
        for k in keys:
            a,b=m['control'][k],m['current'][k]
            if a!=b: print(f'   {k[0]} {a:4d} -> {b:4d}  {k[1]}')
