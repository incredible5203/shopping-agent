"""Rebuild v101 from the pinned v100 source using line edits independent of the trial constructor."""
from pathlib import Path
import runpy,sys,ast,tokenize,io
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
A=J.parent
F=A.parent
I=runpy.run_path(str(A/'v100-build/implement-Codex.py'))
read,git,sha,replace_names,BASE=[I[n] for n in ('read','git','sha','replace_names','PIN')]
PIN='0a00e39505a4e19b4fb206af4ccd3171eb45a0d31d95afbd2f09208a9365e831'
PLAN='e00ae959a4a459e35bc33a124f072e53527c39f8'
META=dict(sha256=PIN,bytes=899564,room=435)
def build():
    assert sys.version_info[:2]==(3,12)and sys.flags.isolated and __debug__
    p=A/'v101-plan'
    for f in (F/'agent_v100.py',F/'agent_v100.json',F/'update-plan-agent-v101-Codex-2026-12-21.md',p/'verified-Codex.json',p/'contrast-Codex.json',p/'trials-Codex.py'):
        assert git('show',PLAN+':'+str(f))==f.read_bytes()
    base=(F/'agent_v100.py').read_bytes()
    assert sha(base)==BASE and len(base)==899658
    choice=read(p/'verified-Codex.json')
    pins=read(p/'contrast-Codex.json')['programs']
    assert choice['selected']=='combined'and choice['program']==pins['combined']==META
    aliases={'_Strs':'_L'}
    back={'_L':'_Strs'}
    short=replace_names(base,aliases)
    assert len(short)==898932 and sha(short)==pins['rename']['sha256']and replace_names(short,back)==base
    rows=short.decode().splitlines(True)
    def insert(n,anchor,line,cost):
        assert rows[n-1].lstrip().startswith(anchor) and len(line.encode())+1==cost
        rows[n-1]=line+'\n'+rows[n-1]
    insert(8215,'fixed=eligible',r"""            if eligible and asking and active and not self.process and full(r'please use the [\w -]+ instead\. wait for my (approval|permission)',instruction):self.pay_term=active;self.delivery_turn,self.delivery_term=turn,active""",230)
    insert(8227,'if p[1]and(m:=full(yes_cap',r"""                if p[1]and past and full(yes_cap,past[-1].lower().rstrip('.!'))and(literal or full(eta_reply,instruction)or full(r'(should|may|can) i (waive|remove|lift) my (price|checkout) (limit|ceiling)\??',instruction)):self.cart_pause=True;self.pay_term=active""",266)
    insert(8250,'if self.reply_failed and(p:=',"""        if self.reply_failed and(p:=_ga(self,'cart_rule',None))and p==(turn-1,True)and not(self.process or events):self.cart_pause=True""",136)
    data=''.join(rows).encode()
    assert len(data)==899564 and sha(data)==PIN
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
    path=q/'arms/renew101.py'
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():assert path.read_bytes()==data
    else:path.write_bytes(data)
    if '--install'in sys.argv:
        assert not (F/'agent_v101.py').exists()
        current=(F/'agent.py').read_bytes()
        assert sha(current)==BASE and current==(F/'dist/agent.py').read_bytes()
        (F/'agent.py').write_bytes(data)
    print(PIN,len(data))
