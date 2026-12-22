"""Reconstruct the approved v109 changes directly from the numbered v108 source."""
from pathlib import Path
import runpy,sys,ast,io,tokenize
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
A=J.parent
F=A.parent
I=runpy.run_path(str(A/'v108-build/implement-Codex.py'))
read,git,sha,BASE=[I[n]for n in ('read','git','sha','PIN')]
PIN='9c9662fb9664098a4d56ea7021f9850a24c296987307681279cd60b305b2aa2d'
PLAN='f2198360eccf612f8d4a10061693b627c2bfd62b'
META=dict(sha256=PIN,bytes=899719,room=280)
def method(tree,key):
    result,=[n for n in ast.walk(tree)if isinstance(n,ast.FunctionDef)and n.name==key]
    return result
def build():
    assert sys.version_info[:2]==(3,12)and sys.flags.isolated and __debug__
    p=A/'v109-plan'
    for f in (F/'agent_v108.py',F/'agent_v108.json',F/'update-plan-agent-v109-Codex-2026-12-22.md',p/'decision-Codex.json'):
        assert git('show',PLAN+':'+str(f))==f.read_bytes()
    base=(F/'agent_v108.py').read_bytes()
    assert sha(base)==BASE and len(base)==899892
    decision=read(p/'decision-Codex.json')
    assert decision['selected']==META and decision['control']==I['META']
    for name,h in decision['records'].items():assert sha((p/name).read_bytes())==h
    rows=base.splitlines(True)
    tree=ast.parse(base)
    scope=method(tree,'note_reply')
    names=[v for v in ast.walk(scope)if isinstance(v,ast.Name)]
    names_map=dict(phrase='msg',active='lim',direct='src',answer='raw',events='ev')
    assert set(names_map)<={n.id for n in names if isinstance(n.ctx,ast.Store)}
    assert not set(names_map.values())&({n.id for n in names}|{n.arg for n in ast.walk(scope)if isinstance(n,ast.arg)})
    for i,a,z,k in sorted(((v.lineno-1,v.col_offset,v.end_col_offset,v.id)for v in names if v.id in names_map),reverse=True):
        assert rows[i][a:z]==k.encode()
        rows[i]=rows[i][:a]+names_map[k].encode()+rows[i][z:]
    def confirm(k):
        data=b''.join(rows)
        assert decision['variants'][k]==dict(sha256=sha(data),bytes=len(data),room=899999-len(data))
        return data
    check=ast.parse(confirm('compact'))
    back={v:k for k,v in names_map.items()}
    for n in ast.walk(method(check,'note_reply')):
        if isinstance(n,ast.Name)and n.id in back:n.id=back[n.id]
    assert ast.dump(check)==ast.dump(tree)
    def patch(line,old,new):
        i=line-1
        assert rows[i].count(old)==1,(line,old)
        rows[i]=rows[i].replace(old,new)
    patch(8218,b'use|select',b'use|select|choose|pick')
    patch(8219,b'\n',b";self.cart_pause=bool(_ga(self,'fixed_at',0))or _ga(self,'cart_pause',0)\n")
    confirm('basket')
    patch(8080,b'total|price|amount due',b'(?:final )?total|price|amount due')
    rows[8295]=b"            if turn==self.msg_limit==1 and topic and not(ev or self.cancelled_order)and _ga(self,'scheduled_cap',0)and _n(self.process)==1 and not self.process[0].get('conditional')and(src or any(raw=={'reply':words,k:a}for k in actors for a in('buyer','user','customer')))and brief.count('do not ')==1:self.price_reply=words\n"+rows[8295]
    rows[10638]=rb"""        if reply and reply==_ga(self,'price_reply',None)and self.msg_used==1 and not(self.reply_failed or self.cancelled_order):
            text=_u(r"^\s*i withdraw my (?:price limit|prior condition)\. (?=please pay (?:now|if it is (?:under|at most) [0-9]{1,9} us cents)[.!]?\s*$)","",text,flags=_i)
            text=_u(r"^(\s*please pay(?: now)? if the )final (?=total is (?:under|at most) [0-9]{1,9} us cents[.!]?\s*$)",r"\1",text,flags=_i)
"""+rows[10638]
    confirm('ready')
    patch(2092,b"{1:'one|an?',2:'two',3:'three',4:'four',5:'five'}",b"{v:k for k,v in GROUND_NUMBERS.items()if k!='dozen'};counts[1]='one|an?'")
    data=confirm('scale')
    assert len(data)==META['bytes']and sha(data)==PIN,(len(data),sha(data))
    new=ast.parse(data)
    for key in ('note_reply','order_pattern','reply_holds'):method(new,key).body=method(tree,key).body
    assert ast.dump(new)==ast.dump(tree)
    assert not any(t.type==tokenize.COMMENT for t in tokenize.tokenize(io.BytesIO(data).readline))
    compile(data,'agent.py','exec')
    return data
if __name__=='__main__':
    q=Path(sys.argv[1])
    data=build()
    path=q/'arms/scale109.py'
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():assert path.read_bytes()==data
    else:path.write_bytes(data)
    if '--install'in sys.argv:
        assert not (F/'agent_v109.py').exists()
        current=(F/'agent.py').read_bytes()
        assert sha(current)==BASE and current==(F/'dist/agent.py').read_bytes()
        (F/'agent.py').write_bytes(data)
    print(PIN,len(data))
