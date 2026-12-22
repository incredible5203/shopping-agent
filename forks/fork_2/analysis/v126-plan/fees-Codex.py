"""Replay actual conditional-edit duties and counterexamples to immediate no-view holds."""
from pathlib import Path
import runpy,json,sys
from collections import Counter
K=Path(__file__).resolve().parent
A=K.parent
T=runpy.run_path(str(K/'trials-Codex.py'))
E=runpy.run_path(str(A/'v119-plan/conditions-Codex.py'))
M=runpy.run_path(str(A/'v94-plan/matrix-Codex.py'))
def build(q,h):
    old="if (self.cart_view is not None or self.cart_lines)and not(self.current_view()and self.free_shipping(self.cart_view))"
    new="if not(self.current_view()and self.free_shipping(self.cart_view))"
    base=(q/'arms/base.py').read_bytes()
    assert T['V']['sha'](base)==T['PIN']
    combined=(q/'arms/combined.py').read_text()
    hold=lambda s:T['once'](s,old,new)
    return T['T']['write'](h,dict(base=base.decode(),combined=combined,conditional=hold(base.decode()),joint=hold(combined)))
def main(t):
    q=t/'fees'
    meta=build(t/'proposed',q)
    m,cases,_=M['cases']('boundary')
    inputs={k:c for k,c in cases.items()if c['script'] in ('conditional','both','pause','edit-and-go','fee-equal','grant-fee','approval','new-current')}
    rows={};by={}
    for arm in meta:
        path=q/f'arms/{arm}.py'
        pair=(m if 'FIX'in m else m['H'])['FIX']['load'](str(path))
        data=rows[arm]={}
        summary=by[arm]={}
        for k,c in inputs.items():
            w=json.loads(E['pack'](m['visit'](pair,c)))
            w['errors']=sorted(M['faults'](c,w))
            old=rows['base'].get(k,w)
            if arm=='base'or w!=old:data[k]=w
            for key in ('all',c['script'],c['mode'],c['ending']):
                summary.setdefault(key,Counter()).update(n=1,correct=int(not w['errors']),gain=int(bool(old['errors'])and not w['errors']),
                     lost=int(not old['errors']and bool(w['errors'])),new=int(bool(set(w['errors'])-set(old['errors']))),
                     changed=int(w!=old),more=int(len(w['actions'])>len(old['actions'])),extra=int(len(w['contacts'])>len(old['contacts'])))
        print(arm,summary['all'],summary['conditional'],flush=True)
    E['save'](q,'fees',dict(inputs=inputs,rows=rows),dict(programs=meta,by=by))
if __name__=='__main__':main(Path(sys.argv[1]))
