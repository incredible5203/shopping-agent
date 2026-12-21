"""Rebuild v96 from numbered v95 by source locations, independently of the trial chain."""
from pathlib import Path
from subprocess import check_output
from hashlib import sha256
import ast, io, json, runpy, sys, tokenize
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
P=J.parent/'v96-plan'
F=P.parent.parent
PLAN='af539e53b9fcad24e12640dbbedc6dac7d23c014'
BASE='3f5018a22220de1bc99e9d634c0b8095659ba6b6a90798cfd8f26544cff14f82'
PIN='16b4c48a49e1fadce7a26a3dead9fc279f00f7ea3f2fd8d1026baad2103de740'
git=lambda *args:check_output(['git',*map(str,args)])
sha=lambda raw:sha256(raw).hexdigest()
read=lambda f:json.loads(f.read_bytes())
def build():
    assert sys.version_info[:2]==(3,12) and sys.flags.isolated and __debug__
    for f in (P/'decision-Codex.json',F/'agent_v95.py',F/'update-plan-agent-v96-Codex-2026-12-21.md'):
        assert git('show',PLAN+':'+str(f))==f.read_bytes()
    base=(F/'agent_v95.py').read_bytes()
    assert sha(base)==BASE and len(base)==899940
    lines=base.decode().splitlines(True)
    edits=read(J/'edits-Codex.json')
    assert len(edits)==11
    for start,old,new in reversed(edits):
        assert lines[start:start+len(old)]==old
        lines[start:start+len(old)]=new
    expanded=''.join(lines)
    tokens=list(tokenize.generate_tokens(io.StringIO(expanded).readline))
    assert not any(t.string=='_ia' or t.type==tokenize.COMMENT for t in tokens)
    calls=[t for i,t in enumerate(tokens) if t.type==tokenize.NAME and t.string=='isinstance' and tokens[i+1].string=='(']
    assert len(calls)==570
    for t in reversed(calls):
        n,j=t.start
        line=lines[n-1]
        lines[n-1]=line[:j]+'_ia'+line[t.end[1]:]
    lines.insert(lines.index('from src.agent.proxy_client import ProxyClient\n')+1,'_ia=isinstance\n')
    raw=''.join(lines).encode()
    assert raw.decode().replace('_ia=isinstance\n','').replace('_ia(','isinstance(')==expanded
    assert sha(raw)==PIN and len(raw)==899480
    assert read(P/'decision-Codex.json')['program']==dict(bytes=len(raw),sha256=PIN,room=519)
    compile(raw,'agent.py','exec')
    check=runpy.run_path(str(J.parent/'v95-build/implement-Codex.py'))['decorators']
    before,after=check(base),check(raw)
    assert all(after[k]==v for k,v in before.items())
    assert {k[1] for k in after.keys()-before.keys()}=={'free_shipping','condition_hold','block_reason'}
    assert not any(isinstance(n,ast.Expr) and isinstance(n.value,ast.Constant) and isinstance(n.value.value,str) for n in ast.walk(ast.parse(raw)))
    return raw
if __name__=='__main__':
    data=build()
    q=Path(sys.argv[1])
    target=q/'arms/terms96.py'
    if target.exists():assert target.read_bytes()==data
    else:target.write_bytes(data)
    if '--install' in sys.argv:
        p=F/'agent.py'
        assert (F/'dist/agent.py').read_bytes()==p.read_bytes()==(F/'agent_v95.py').read_bytes()
        assert not (F/'agent_v96.py').exists()
        p.write_bytes(data)
    print(PIN,len(data))
