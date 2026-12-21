"""Rebuild v98 independently of the planning constructor, starting from the accepted v97 bytes."""
from pathlib import Path
from hashlib import sha256
from subprocess import check_output
import ast,io,json,sys,tokenize
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
A=J.parent
F=A.parent
PLAN='f8922ac1cac355c1715827e4ca3dafe7c685a544'
BASE='3564abb71e5964875887035e4e04e236b4f1ca60675567e527b0ef6266700288'
PIN='f96155de47f93d79647521846282b5f08667304ac503afa325f0743f35e1e4fa'
META=dict(sha256=PIN,bytes=899765,room=234)
sha=lambda raw:sha256(raw).hexdigest()
read=lambda f:json.loads(f.read_bytes())
git=lambda *args:check_output(['git',*map(str,args)])
def build():
    assert sys.version_info[:2]==(3,12) and sys.flags.isolated and __debug__
    for f in (F/'agent_v97.py',F/'agent_v97.json',F/'update-plan-agent-v98-Codex-2026-12-21.md',A/'v98-plan/verified-Codex.json',A/'v98-plan/trials-Codex.py'):
        assert git('show',PLAN+':'+str(f))==f.read_bytes()
    base=(F/'agent_v97.py').read_bytes()
    assert sha(base)==BASE and len(base)==899879
    programs=read(A/'v98-plan/verified-Codex.json')['programs']
    tokens=list(tokenize.tokenize(io.BytesIO(base).readline))
    assert not any(t.string=='_s'for t in tokens)
    names=[t for t in tokens if t.type==tokenize.NAME and t.string=='_scan']
    assert len(names)==242 and names[0].line=='from re import search as _scan\n'
    alias=tokenize.untokenize(t._replace(string='_s') if t.type==tokenize.NAME and t.string=='_scan'else t for t in tokens)
    assert sha(alias)==programs['rename']['sha256']
    lines=alias.decode().splitlines(True)
    pos=next(i for i,s in enumerate(lines)if 'prior_eta and direct and asking' in s)
    assert pos==8250
    ext=(r'|would (lifting|removing|waiving) (the|my) (price |spending |checkout )?(cap|limit|ceiling) (help|make a difference)\??'
         r'|the (card|tag|label|sign) should (say|read) "[^"]{1,160}"'
         r'|(drop|remove|waive) (the|my) (spending |price |checkout )?(cap|limit|ceiling) only if (postage|delivery|shipping) (is free|costs nothing)')
    marker="',instruction)or full(eta_reply,instruction)"
    assert lines[pos].count(marker)==1
    lines[pos]=lines[pos].replace(marker,ext+marker)
    assert sha(''.join(lines).encode())==programs['words']['sha256']
    anchor=next(i for i,s in enumerate(lines)if s.startswith('            if eligible and full(')and 'self.total_due=True'in s)
    lines.insert(anchor,"            if eligible and asking and not self.process and (u:=_ga(self,'cart_rule',None))and u[1]and u[0]==turn-2 and full(yes_cap,past[-1].lower().rstrip('.!'))and full(r'(please|you may) (edit|change) (my|the) (cart|basket) only',instruction):self.delivery_turn,self.delivery_term=turn,active\n")
    raw=''.join(lines).encode()
    assert sha(raw.replace(ext.encode(),b''))==programs['renew']['sha256']
    assert sha(raw)==PIN and len(raw)==899765 and META==programs['joint']
    expanded=tokenize.untokenize(t._replace(string='_scan') if t.type==tokenize.NAME and t.string=='_s'else t for t in tokenize.tokenize(io.BytesIO(raw).readline))
    def parse(data):
        t=ast.parse(data)
        fn,=[v for v in ast.walk(t) if isinstance(v,ast.FunctionDef)and v.name=='note_reply']
        return t,fn
    before,old=parse(base)
    tree,new=parse(expanded)
    assert ast.dump(ast.Module(body=new.body,type_ignores=[]))!=ast.dump(ast.Module(body=old.body,type_ignores=[]))
    new.body=old.body
    assert ast.dump(tree)==ast.dump(before)
    assert not any(t.type==tokenize.COMMENT for t in tokenize.tokenize(io.BytesIO(raw).readline))
    compile(raw,'agent.py','exec')
    return raw
if __name__=='__main__':
    raw=build()
    q=Path(sys.argv[1])
    path=q/'arms/wait98.py'
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():assert path.read_bytes()==raw
    else:path.write_bytes(raw)
    if '--install'in sys.argv:
        assert not (F/'agent_v98.py').exists()
        assert sha((F/'agent.py').read_bytes())==BASE and (F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()
        (F/'agent.py').write_bytes(raw)
    print(PIN,len(raw))
