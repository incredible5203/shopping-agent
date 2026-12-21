"""Rebuild v100 from the pinned v99 source using line edits independent of the trial constructor."""
from pathlib import Path
import runpy,sys,ast,tokenize,io
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
A=J.parent
F=A.parent
I=runpy.run_path(str(A/'v99-build/implement-Codex.py'))
read,git,sha,replace_names,BASE=[I[n] for n in ('read','git','sha','replace_names','PIN')]
PIN='ba07566ddf0710dd1c822b2cbefe08a9c43f93628ab566804267935ea372442e'
PLAN='ee3ccb0ff9c5562e598f96f3d3912c8fb4087c3f'
META=dict(sha256=PIN,bytes=899658,room=341)
def build():
    assert sys.version_info[:2]==(3,12)and sys.flags.isolated and __debug__
    p=A/'v100-plan'
    for f in (F/'agent_v99.py',F/'agent_v99.json',F/'update-plan-agent-v100-Codex-2026-12-21.md',p/'verified-Codex.json',p/'contrast-Codex.json',p/'trials-Codex.py'):
        assert git('show',PLAN+':'+str(f))==f.read_bytes()
    base=(F/'agent_v99.py').read_bytes()
    assert sha(base)==BASE and len(base)==899924
    choice=read(p/'verified-Codex.json')
    pins=read(p/'contrast-Codex.json')['programs']
    assert choice['selected']=='reply'and choice['program']==pins['reply']==META
    aliases={'_ia':'_b','_fm':'_f'}
    back={v:k for k,v in aliases.items()}
    short=replace_names(base,aliases)
    assert len(short)==899257 and sha(short)==pins['rename']['sha256']and replace_names(short,back)==base
    rows=short.decode().splitlines(True)
    assert rows[8227].strip()=='self.cart_rule=turn,True'
    assert rows[8234].lstrip().startswith('if eligible and asking and not self.process and (u:=')
    rows[8234]=r"""            if turn==1 and eligible and asking and not self.process and full(r'(please|you may) (edit|change) (my|the) (cart|basket) only',instruction)and _s(r'\. (wait for my (approval|permission)|i must sign off first)(\. |$)',brief):self.delivery_turn,self.delivery_term=turn,active
"""+rows[8234]
    rows[8232]=rows[8232].replace('self.same_instruction(instruction)',"(self.same_instruction(instruction)or fixed and instruction.startswith('use only '))")
    rows[8227]+='                    if turn==self.msg_limit:self.cart_pause=True\n'
    data=''.join(rows).encode()
    assert len(data)==899658 and sha(data)==PIN
    old,new=[ast.parse(s)for s in (base,replace_names(data,back))]
    def reply(tree):
        fn,=[f for f in ast.walk(tree)if isinstance(f,ast.FunctionDef)and f.name=='note_reply']
        return fn
    assert ast.dump(reply(new))!=ast.dump(reply(old))
    reply(new).body=reply(old).body
    assert ast.dump(new)==ast.dump(old)
    assert not any(t.type==tokenize.COMMENT for t in tokenize.tokenize(io.BytesIO(data).readline))
    compile(data,'agent.py','exec')
    return data
if __name__=='__main__':
    q=Path(sys.argv[1])
    data=build()
    path=q/'arms/reply100.py'
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():assert path.read_bytes()==data
    else:path.write_bytes(data)
    if '--install'in sys.argv:
        assert not (F/'agent_v100.py').exists()
        current=(F/'agent.py').read_bytes()
        assert sha(current)==BASE and current==(F/'dist/agent.py').read_bytes()
        (F/'agent.py').write_bytes(data)
    print(PIN,len(data))
