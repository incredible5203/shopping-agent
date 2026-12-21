"""Generate disposable payment-authority alternatives from the exact evaluated bytes."""
from pathlib import Path
import ast,io,tokenize,sys,runpy,json
J=Path(__file__).resolve().parent
B=J.parent/'v97-build'
I=runpy.run_path(str(B/'implement-Codex.py'))
A=J.parent/'v96-review'
G=runpy.run_path(str(A/'combined-Codex.py'))
H,D,pack,sha,read=[G[k]for k in ('H','D','pack','sha','read')]
arms=('base97','rename','words','renew','joint','loose')
def short(s):
    names=[t.string for t in tokenize.generate_tokens(io.StringIO(s).readline) if t.type==tokenize.NAME]
    assert '_s' not in names and names.count('_scan')==s.count('_scan')==242
    out=s.replace('_scan','_s')
    t=ast.parse(out)
    for n in ast.walk(t):
        if isinstance(n,ast.Name) and n.id=='_s':
            assert isinstance(n.ctx,ast.Load)
            n.id='_scan'
        if isinstance(n,ast.alias) and n.asname=='_s':
            assert n.name=='search'
            n.asname='_scan'
    assert ast.dump(t)==ast.dump(ast.parse(s))
    return out
def once(s,old,new):
    assert s.count(old)==1,old
    return s.replace(old,new)
def variants(s):
    assert sha(s.encode())==I['PIN']
    orig=short(s)
    end="i can remove my price limit if (shipping|delivery) is free"
    add=(r'|would (lifting|removing|waiving) (the|my) (price |spending |checkout )?(cap|limit|ceiling) (help|make a difference)\??'
         r'|the (card|tag|label|sign) should (say|read) "[^"]{1,160}"'
         r'|(drop|remove|waive) (the|my) (spending |price |checkout )?(cap|limit|ceiling) only if (postage|delivery|shipping) (is free|costs nothing)')
    def language(t):return once(t,end,end+add)
    anchor="            if eligible and full(r'please tell me the total first"
    clause=("            if eligible and asking and not self.process and (u:=_ga(self,'cart_rule',None))and u[1]and u[0]==turn-2 and full(yes_cap,past[-1].lower().rstrip('.!'))and full(r'(please|you may) (edit|change) (my|the) (cart|basket) only',instruction):self.delivery_turn,self.delivery_term=turn,active\n")
    renewal=once(orig,anchor,clause+anchor)
    return dict(base97=s,rename=orig,words=language(orig),renew=renewal,joint=language(renewal),
        loose=once(orig,end,end+r'|.*(waive|cap|limit|ceiling).*'))
def prepare(q,source):
    (q/'arms').mkdir(exist_ok=True,parents=True)
    programs={}
    for name,s in variants(source.read_text()).items():
        raw=s.encode()
        compile(raw,'trial.py','exec')
        assert len(raw)<900000
        programs[name]=dict(bytes=len(raw),sha256=sha(raw),room=899999-len(raw))
        f=q/'arms'/(name+'.py')
        if f.exists():assert f.read_bytes()==raw
        else:f.write_bytes(raw)
    (q/'meta.json').write_text(json.dumps(programs,indent=1,sort_keys=True)+'\n')
    return programs
if __name__=='__main__':
    q=Path(sys.argv[1])
    path=I['F']/'agent_v97.py'
    if len(sys.argv)>2:path=Path(sys.argv[2])
    print(prepare(q,path),flush=True)
