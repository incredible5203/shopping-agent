"""One more interaction trial separates a fresh hold from an adjacent prior guard."""
from pathlib import Path
import runpy,sys
J=Path(__file__).parent
T=runpy.run_path(str(J/'arrival-trial-Codex.py'))
def adjacent(s):
    anchor=T['ANCHOR']
    assert s.count(anchor)==1
    expr=("            if topic and asking and not(self.process or events)and((prior_guard:=getattr(self,'delivery_turn',-1)==turn-1)or limit=='hold')and(full(r'"+T['ETA']+"|please wait',instruction)or prior_guard and(instruction=='wait'or full(no_charge,instruction)))and (direct or any(answer=={'reply':words,k:v}for k in actors for v in('user','customer','buyer')))and self.request_scope()=='hold':self.delivery_turn,self.delivery_term=turn,active or(self.delivery_term if prior_guard else None)\n")
    assert 'prior_guard'not in s
    return s.replace(anchor,expr+anchor)
def job(v):return C['run'](v)
def main(root,source):
    from hashlib import sha256
    assert sha256(source.read_bytes()).hexdigest()==C['PIN']
    s=source.read_text()
    variants=dict(base=s,joint=T['patch'](s),adjacent=adjacent(s))
    root.mkdir(exist_ok=True,parents=True)
    for k,specs in [('dialogue',C['H']['fixture']()),('weaving',C['A']['make_specs']()),
                    ('fresh',runpy.run_path(str(J/'delivery-shop-Codex.py'))['make'](C['A']))]:
        if k!='fresh':
            C['W']['STOCK'][:]=saved
            C['W']['FORMS'].update(forms)
        else:
            specs=runpy.run_path(str(J/'delivery-shop-Codex.py'))['make'](C['A'])
        C['evaluate'](root,specs,'bridge-'+k,variants)
if __name__=='__main__':
    C=runpy.run_path(str(J/'customers-Codex.py'))
    C['evaluate'].__globals__['run']=job
    saved=C['W']['STOCK'][:]
    forms=C['W']['FORMS'].copy()
    main(*map(Path,sys.argv[1:]))
