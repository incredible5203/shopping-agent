"""Reconstruct the two approved v97 stages from frozen v96 and explicit expanded line edits."""
from pathlib import Path
from subprocess import check_output
from hashlib import sha256
import ast,json,symtable,sys,runpy,io,tokenize
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
P=J.parent/'v96-review'
F=P.parent.parent
PLAN='809348241f48eec5ba3620a78d02d2857bb19b05'
BASE='16b4c48a49e1fadce7a26a3dead9fc279f00f7ea3f2fd8d1026baad2103de740'
WINDOW='9fc21967d96d7fe0d6b565ff7da0ddb56af241638da3f1c4c2536059e380a871'
PIN='3564abb71e5964875887035e4e04e236b4f1ca60675567e527b0ef6266700288'
EXPIRY='a0759c854418551d3615f7e226a7abc44e23399c9edc3872881e8b47f221d9a0'
UNPAIRED='c03e21cb97ff412cae1705e05215374141f0f444bc9e1e34bf7d5d570a00106f'
PROPOSAL='e3f071ab7cdbbb0af4e6fb1973a7ef1342c7aa3171a9dbad68db4f4a07d1dde5'
git=lambda *args:check_output(['git',*map(str,args)])
sha=lambda raw:sha256(raw).hexdigest()
read=lambda f:json.loads(f.read_bytes())

def patch(s,changes):
    lines=s.splitlines(True)
    for start,old,new in reversed(changes):
        assert lines[start:start+len(old)]==old
        lines[start:start+len(old)]=new
    return ''.join(lines)

def aliases(s,table):
    scopes=[symtable.symtable(s,'expanded.py','exec')]
    for scope in scopes:
        scopes.extend(scope.get_children())
        for original,(short,count) in table.items():
            assert short not in scope.get_identifiers()
            if original in scope.get_identifiers():
                ref=scope.lookup(original)
                assert ref.is_global() and not (ref.is_assigned() or ref.is_imported())
    tree=ast.parse(s)
    lines=s.splitlines(True)
    calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id in table]
    for name,(alias,count) in table.items():
        assert sum(c.func.id==name for c in calls)==count
    for node in sorted((c.func for c in calls),key=lambda n:(n.lineno,n.col_offset),reverse=True):
        i=node.lineno-1
        raw=lines[i].encode()
        assert raw[node.col_offset:node.end_col_offset].decode()==node.id
        lines[i]=(raw[:node.col_offset]+table[node.id][0].encode()+raw[node.end_col_offset:]).decode()
    start=lines.index('_ia=isinstance\n')+1
    lines[start:start]=[f'{alias}={name}\n' for name,(alias,_) in table.items()]
    out=''.join(lines)
    expanded=out
    for name,(alias,_) in table.items():
        expanded=expanded.replace(f'{alias}={name}\n','').replace(alias+'(',name+'(')
    assert expanded==s
    return out.encode()

def build(intermediate=False):
    assert sys.version_info[:2]==(3,12) and sys.flags.isolated and __debug__
    for f in (P/'pair-Codex.json',P/'verified-Codex.json',F/'agent_v96.py',F/'update-plan-agent-v97-Codex-2026-12-21.md'):
        assert git('show',PLAN+':'+str(f))==f.read_bytes()
    base=(F/'agent_v96.py').read_bytes()
    assert len(base)==899480 and sha(base)==BASE
    edits=read(J/'edits-Codex.json')
    assert len(edits['receipt'])==13 and len(edits['permission'])==2
    stage=patch(base.decode(),edits['receipt'])
    window=aliases(stage,{'getattr':('_ga',100)})
    assert len(window)==899988 and sha(window)==WINDOW
    result=patch(stage,edits['permission'])
    raw=aliases(result,{'getattr':('_ga',100),'len':('_n',993)})
    assert sha(raw)==PROPOSAL and len(raw)==899490
    assert read(P/'pair-Codex.json')['program']==dict(bytes=len(raw),sha256=PROPOSAL,room=509)
    old=b"0<_ga(self,'resumed_at',-1)<turn and not(past and _scan(next_text,past[-1],_i))"
    new=b"0<_ga(self,'resumed_at',-1)<turn and not(past and _scan(next_text,past[-1],_i) or any(full(r'(the |my )?(next|following) (two|2) (replies|answers|messages) (are|will be) (the )?(text|wording|inscriptions?)( (for|on) (the |my )?(tag|label|card|sign|plaque))?[.!]?',h.strip(),_i)for h in past[-2:]))"
    assert raw.count(old)==1
    raw=raw.replace(old,new)
    assert sha(raw)==UNPAIRED and len(raw)==899708
    pause=next(v for v in raw.splitlines()if b'and(fixed or eligible and turn==1'in v)
    assert raw.count(pause)==1 and pause.endswith(b':self.cart_pause=True')
    raw=raw.replace(pause,pause[:-len(b'self.cart_pause=True')]+b'\n                self.cart_pause=True\n                if not fixed:self.delivery_turn,self.delivery_term=turn,active')
    assert sha(raw)==EXPIRY and len(raw)==899804
    if intermediate:return raw
    expanded=patch(raw.decode(),read(J/'literal-Codex.json'))
    names=[t.string for t in tokenize.generate_tokens(io.StringIO(expanded).readline)if t.type==tokenize.NAME]
    assert '_fm' not in expanded and names.count('_full')==expanded.count('_full')==96
    raw=expanded.replace('_full','_fm').encode()
    assert raw.decode().replace('_fm','_full')==expanded
    assert sha(raw)==PIN and len(raw)==899879
    compile(raw,'agent.py','exec')
    check=runpy.run_path(str(J.parent/'v95-build/implement-Codex.py'))['decorators']
    assert check(base)==check(raw)
    def signatures(data):
        return {(c.name,m.name):ast.dump(m.args) for c in ast.parse(data).body if isinstance(c,ast.ClassDef)
                for m in c.body if isinstance(m,ast.FunctionDef)}
    old,new=map(signatures,(base,raw))
    assert old.keys()==new.keys() and [key for key,v in old.items() if new[key]!=v]==[('Ending','quote_lines')]
    assert not any(isinstance(n,ast.Expr) and isinstance(n.value,ast.Constant) and isinstance(n.value.value,str) for n in ast.walk(ast.parse(raw)))
    assert not any(t.type==tokenize.COMMENT for t in tokenize.tokenize(io.BytesIO(raw).readline))
    return raw

if __name__=='__main__':
    data=build()
    q=Path(sys.argv[1])
    target=q/'arms/pair97.py'
    if target.exists():assert target.read_bytes()==data
    else:target.write_bytes(data)
    if '--install' in sys.argv:
        p=F/'agent.py'
        assert (F/'dist/agent.py').read_bytes()==p.read_bytes() and sha(p.read_bytes())in (BASE,EXPIRY)
        assert not (F/'agent_v97.py').exists()
        p.write_bytes(data)
    print(PIN,len(data))
