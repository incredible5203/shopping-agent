"""Reproduce the revised decision independently from the immutable v105 bytes."""
from pathlib import Path
import runpy,sys,ast,tokenize,io
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
A=J.parent
F=A.parent
I=runpy.run_path(str(A/'v105-build/implement-Codex.py'))
read,git,sha,replace_names,BASE=[I[n]for n in ('read','git','sha','replace_names','PIN')]
PIN='cb5cc75c338683b174f90f2c8bf77f1965cb3178d4690e59071d1851da3ee197'
PLAN='b6c15217601fd4cb16d3a0dc9f5e1a2a9038b120'
META=dict(sha256=PIN,bytes=899907,room=92)
aliases={'_near_holds':'_x','_amounts':'_y','_near_words':'_z'}
def build():
    assert sys.version_info[:2]==(3,12)and sys.flags.isolated and __debug__
    p=A/'v106-plan/recheck'
    for f in (F/'agent_v105.py',F/'agent_v105.json',F/'update-plan-agent-v106-Codex-2026-12-22.md',
              *(p/(name+'-Codex.json')for name in ('verified','full-scoped','screen-scoped','limits','interrupt'))):
        assert git('show',PLAN+':'+str(f))==f.read_bytes()
    base=(F/'agent_v105.py').read_bytes()
    assert sha(base)==BASE and len(base)==899790
    choice=read(p/'verified-Codex.json')
    assert choice['selected']=='scoped'and choice['program']==META and choice['superseded']!=META
    back={v:k for k,v in aliases.items()}
    short=replace_names(base,aliases)
    assert len(short)==899373 and replace_names(short,back)==base
    rows=short.decode().splitlines(True)
    edit=rows[8227]
    assert edit.strip().startswith('edit=full(')
    rows[8227]=''
    rows[8213]+=edit[4:].replace('edit=full','edit=eligible and full')
    rows[8225]=rows[8225].replace('and p[0]==turn-1:',"and(p[0]==turn-1 or edit and asking and not self.process and _ga(self,'fixed_at',None)):")
    rows[8231]+="                    self.fixed_at=_ga(self,'fixed_at',None)or(self.cart_at,self.held_cart())\n"
    rows[8235]+="                    if edit:self.fixed_at=None\n"
    quote=r'|(?:my|the) (?:label|card|tag|sign) (?:says|reads|should (?:say|read)) ["“][^"“”]+["”]|(?:please )?put ["“][^"“”]+["”] on (?:the|my) (?:sign|label|tag|card)'
    rows[8241]=rows[8241].replace("',instruction)",quote+"',instruction)")
    assert rows[12971].strip()=='def purchase_hold(self):'
    rows[12971]+="        if (v:=_ga(self,'fixed_at',None))is not None and self.cart_rule[1]and v!=(self.cart_at,self.held_cart()):return self.condition_hold()\n"
    data=''.join(rows).encode()
    assert len(data)==899907 and sha(data)==PIN,(len(data),sha(data))
    old,new=[ast.parse(s)for s in (base,replace_names(data,back))]
    for name in ('note_reply','purchase_hold'):
        before,after=[next(f for f in ast.walk(tree)if isinstance(f,ast.FunctionDef)and f.name==name)for tree in (old,new)]
        assert ast.dump(before)!=ast.dump(after)
        after.body=before.body
    assert ast.dump(new)==ast.dump(old)
    assert not any(t.type==tokenize.COMMENT for t in tokenize.tokenize(io.BytesIO(data).readline))
    compile(data,'agent.py','exec')
    return data
if __name__=='__main__':
    q=Path(sys.argv[1])
    data=build()
    path=q/'arms/basket106.py'
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():assert path.read_bytes()==data
    else:path.write_bytes(data)
    if '--install'in sys.argv:
        assert not (F/'agent_v106.py').exists()
        current=(F/'agent.py').read_bytes()
        assert sha(current)==BASE and current==(F/'dist/agent.py').read_bytes()
        (F/'agent.py').write_bytes(data)
    print(PIN,len(data))
