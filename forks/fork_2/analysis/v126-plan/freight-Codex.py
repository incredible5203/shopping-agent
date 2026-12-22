"""Expose the price of blocking the first action when shipping is only visible after the write."""
from pathlib import Path
import runpy,sys,json
from collections import Counter
K=Path(__file__).resolve().parent
R=runpy.run_path(str(K/'fees-Codex.py'))
M,E=R['M'],R['E']
def main(t):
    q=t/'fees'
    meta=json.loads((q/'meta.json').read_text())
    m,cases,_=M['cases']('boundary')
    actual=m['visit']
    original=actual.__globals__['Tidelog']
    class Freight(original):
        def __init__(s,c):
            super().__init__(c)
            s.fee=c['freight']
        def view(s):
            v=super().view()
            v['shipping_fee']=v.pop('fee')
            return v
    actual.__globals__['Tidelog']=Freight
    inputs={}
    for k,c in cases.items():
        if c['script']!='conditional'or c['initial']:continue
        for fee in (0,23):
            d=dict(c,fee=0,freight=fee)
            if fee==0:
                target=cases[k.replace('conditional/','both/',1)]['expected']
                d.update(goal='buy',expected=dict(target,paid=c['due']-23))
            inputs[str(fee)+'/'+k]=d
    rows={};by={}
    for arm in meta:
        path=q/f'arms/{arm}.py'
        assert E['sha'](path.read_bytes())==meta[arm]['sha256']
        pair=(m if 'FIX'in m else m['H'])['FIX']['load'](str(path))
        data=rows[arm]={}
        summary=by[arm]={}
        for k,c in inputs.items():
            w=json.loads(E['pack'](actual(pair,c)))
            w['errors']=sorted(M['faults'](c,w))
            old=rows['base'].get(k,w)
            if arm=='base'or w!=old:data[k]=w
            for key in ('all',str(c['freight'])):
                summary.setdefault(key,Counter()).update(n=1,correct=int(not w['errors']),gain=int(bool(old['errors'])and not w['errors']),
                     lost=int(not old['errors']and bool(w['errors'])),new=int(bool(set(w['errors'])-set(old['errors']))),
                     charged=int(bool(w['result']['paid'])),writes=int(bool(w['result']['writes'])))
        print(arm,summary,flush=True)
    E['save'](q,'freight',dict(inputs=inputs,rows=rows),dict(programs=meta,by=by))
if __name__=='__main__':main(Path(sys.argv[1]))
