"""Reconstruct the approved v110 changes directly from the numbered v109 source."""
from pathlib import Path
import runpy,sys,ast,io,tokenize
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
A=J.parent
F=A.parent
I=runpy.run_path(str(A/'v109-build/implement-Codex.py'))
read,git,sha,BASE=[I[n]for n in ('read','git','sha','PIN')]
PIN='9be35dde69725042b2e8a665a91749a4b5bed3452a63072fb5c96023d3505b7f'
PLAN='edacf37cd5a00d5119077b6affc44e117f2b1c7e'
META=dict(sha256=PIN,bytes=899689,room=310)
def method(tree,key):
    result,=[n for n in ast.walk(tree)if isinstance(n,ast.FunctionDef)and n.name==key]
    return result
def build():
    assert sys.version_info[:2]==(3,12)and sys.flags.isolated and __debug__
    p=A/'v110-plan'
    for f in (F/'agent_v109.py',F/'agent_v109.json',F/'update-plan-agent-v110-Codex-2026-12-22.md',p/'decision-Codex.json'):
        assert git('show',PLAN+':'+str(f))==f.read_bytes()
    base=(F/'agent_v109.py').read_bytes()
    assert sha(base)==BASE and len(base)==899719
    decision=read(p/'decision-Codex.json')
    assert decision['selected']=='bundle' and decision['candidate']==META and decision['control']==I['META']
    for name,h in decision['files'].items():assert sha((p/name).read_bytes())==h
    rows=base.splitlines(True)
    tree=ast.parse(base)
    scope=method(tree,'note_reply')
    names=[v for v in ast.walk(scope)if isinstance(v,ast.Name)]
    names_map=dict(full='fm',limit='ban',asking='ask',approval='auth',eligible='ok',priced_reply='priced')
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
    assert b'swap_at'not in base
    assert b'if priced and fm' in rows[8217] and b'if priced and fm' in rows[8218]
    rows[8217:8219]=[r'''            changed=(src or any(raw=={'reply':words,k:a}for k in actors for a in('buyer','user','customer')))and topic and ask and not(ev or self.process)and lim and fm(r'(?:please )?(?:use|select|choose|pick|switch to) the [\w -]+ instead(?:[.,]| and) (?:wait for my (?:approval|permission|consent)|get my (?:approval|permission) first|check with me before you pay|ask me before checkout)',msg)
            if changed or priced and fm(r'(please )?wait for my (approval|permission)',msg):self.pay_term=lim;self.delivery_turn,self.delivery_term=turn,lim;self.cart_pause=bool(_ga(self,'fixed_at',0))or _ga(self,'cart_pause',0)
            if changed:self.swap_at=turn,self.cart_at
            elif priced and _ga(self,'swap_at',None)==(turn-1,self.cart_at):
                if pay:self.swap_at=turn,self.cart_at
                if fm(r'when (will|would) (it|the order|my order) arrive\??',msg):self.pay_term=lim;self.swap_at=turn,self.cart_at
                if self.cancelled_order and fm(cancel_expr,msg):self.cart_pause=True
            if priced and fm(r'(?:please )?(?:use|select|choose|pick|switch to) the [\w -]+ instead\. i approve this change\. please pay now',msg):self.pay_term=lim
'''.encode()]
    data=confirm('bundle')
    assert len(data)==META['bytes']and sha(data)==PIN,(len(data),sha(data))
    new=ast.parse(data)
    for key in ('note_reply',):method(new,key).body=method(tree,key).body
    assert ast.dump(new)==ast.dump(tree)
    assert not any(t.type==tokenize.COMMENT for t in tokenize.tokenize(io.BytesIO(data).readline))
    compile(data,'agent.py','exec')
    return data
if __name__=='__main__':
    q=Path(sys.argv[1])
    data=build()
    path=q/'arms/bundle110.py'
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():assert path.read_bytes()==data
    else:path.write_bytes(data)
    if '--install'in sys.argv:
        assert not (F/'agent_v110.py').exists()
        current=(F/'agent.py').read_bytes()
        assert sha(current)==BASE and current==(F/'dist/agent.py').read_bytes()
        (F/'agent.py').write_bytes(data)
    print(PIN,len(data))
