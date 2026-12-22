"""Reconstruct the approved v108 changes directly from the numbered v107 source."""
from pathlib import Path
import runpy,sys,ast,io,tokenize
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
A=J.parent
F=A.parent
I=runpy.run_path(str(A/'v107-build/implement-Codex.py'))
read,git,sha,BASE=[I[n]for n in ('read','git','sha','PIN')]
PIN='7ff16dffb056134e03f58d4de6479f19367af1d9d9cf17dc0a677d41c18006a8'
PLAN='eee41afa635852e247b2411ffc267679e1404966'
META=dict(sha256=PIN,bytes=899892,room=107)
def method(tree,key):
    result,=[n for n in ast.walk(tree)if isinstance(n,ast.FunctionDef)and n.name==key]
    return result
def build():
    assert sys.version_info[:2]==(3,12)and sys.flags.isolated and __debug__
    p=A/'v108-plan'
    for f in (F/'agent_v107.py',F/'agent_v107.json',F/'update-plan-agent-v108-Codex-2026-12-22.md',p/'decision-Codex.json'):
        assert git('show',PLAN+':'+str(f))==f.read_bytes()
    base=(F/'agent_v107.py').read_bytes()
    assert sha(base)==BASE and len(base)==899912
    decision=read(p/'decision-Codex.json')
    assert decision['selected']==META and decision['control']==I['META']
    for name,h in decision['records'].items():assert sha((p/name).read_bytes())==h
    rows=base.splitlines(True)
    tree=ast.parse(base)
    scope=method(tree,'note_reply')
    names=[v for v in ast.walk(scope)if isinstance(v,ast.Name)]
    assert all(v.id!='phrase'for v in names)
    refs=sorted((v.lineno-1,v.col_offset,v.end_col_offset)for v in names if v.id=='instruction')
    assert len(refs)==131
    for i,a,b in reversed(refs):
        assert rows[i][a:b]==b'instruction'
        rows[i]=rows[i][:a]+b'phrase'+rows[i][b:]
    compact=b''.join(rows)
    assert sha(compact)==decision['sources']['phrase']['sha256']
    check=ast.parse(compact)
    for n in ast.walk(method(check,'note_reply')):
        if isinstance(n,ast.Name)and n.id=='phrase':n.id='instruction'
    assert ast.dump(check)==ast.dump(tree)
    rows=compact.decode().splitlines(True)
    def patch(line,old,new):
        assert rows[line-1].count(old)==1,(line,old)
        rows[line-1]=rows[line-1].replace(old,new)
    patch(8080,'?",phrase)','?(?: (?:if|provided that) (?:the )?(?:total|price|amount due) is .+)?",phrase)')
    patch(13156,'(?: now)?[.!]?','(?: now| right away)?(?: (?:if|provided that) .+)?[.!]?')
    assert sha(''.join(rows).encode())==decision['sources']['scope']['sha256']
    rows[10650]+=r'''        if _mt(r"\s*(?:(?:please )?(?:do not|don'?t|never) (?:pay|buy|check out)\b|(?:can|could|will|would) you (?:pay|buy|check out)\b.*\?\s*$)",text,_i):return text'''+'\n'
    assert sha(''.join(rows).encode())==decision['sources']['safe']['sha256']
    rows[8217]=rows[8217].rstrip('\n')+";self.cart_pause=bool(_ga(self,'fixed_at',0))or _ga(self,'cart_pause',0)\n"
    assert sha(''.join(rows).encode())==decision['sources']['guard']['sha256']
    patch(8300,'if full(PAY_VETO,held.strip(),_i)and(',r'''if (full(PAY_VETO,held.strip(),_i)or turn==self.msg_limit==1 and _n(self.process)==1 and not(self.process[0].get('conditional')or self.checkout_pending or self.checkout_quote_pending)and _mt(r"\s*(?:(?:please )?(?:do not|don'?t|never)|(?:can|could|will|would) you) (?:pay|buy|check out)\b.*\b(?:if|provided)\b",held,_i))and(''')
    data=''.join(rows).encode()
    assert len(data)==META['bytes']and sha(data)==PIN,(len(data),sha(data))
    new=ast.parse(data)
    for key in ('note_reply','cap_stop','reply_holds'):method(new,key).body=method(tree,key).body
    assert ast.dump(new)==ast.dump(tree)
    assert not any(t.type==tokenize.COMMENT for t in tokenize.tokenize(io.BytesIO(data).readline))
    compile(data,'agent.py','exec')
    return data
if __name__=='__main__':
    q=Path(sys.argv[1])
    data=build()
    path=q/'arms/close108.py'
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():assert path.read_bytes()==data
    else:path.write_bytes(data)
    if '--install'in sys.argv:
        assert not (F/'agent_v108.py').exists()
        current=(F/'agent.py').read_bytes()
        assert sha(current)==BASE and current==(F/'dist/agent.py').read_bytes()
        (F/'agent.py').write_bytes(data)
    print(PIN,len(data))
