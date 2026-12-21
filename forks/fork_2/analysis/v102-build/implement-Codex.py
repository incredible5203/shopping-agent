"""Rebuild v102 from the pinned v101 source using line edits independent of the trial constructor."""
from pathlib import Path
import runpy,sys,ast,tokenize,io
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
A=J.parent
F=A.parent
I=runpy.run_path(str(A/'v101-build/implement-Codex.py'))
read,git,sha,replace_names,BASE=[I[n] for n in ('read','git','sha','replace_names','PIN')]
PIN='a6246344b8aedcb7f624c141ff92a60800e83f096b4997afb1e61fdeef18e1ba'
PLAN='aca7063e696208517e579ef7447f13bcd3f52dfe'
META=dict(sha256=PIN,bytes=899627,room=372)
def build():
    assert sys.version_info[:2]==(3,12)and sys.flags.isolated and __debug__
    p=A/'v102-plan'
    for f in (F/'agent_v101.py',F/'agent_v101.json',F/'update-plan-agent-v102-Codex-2026-12-21.md',p/'verified-Codex.json',p/'contrast-Codex.json',p/'trials-Codex.py'):
        assert git('show',PLAN+':'+str(f))==f.read_bytes()
    base=(F/'agent_v101.py').read_bytes()
    assert sha(base)==BASE and len(base)==899564
    choice=read(p/'verified-Codex.json')
    pins=read(p/'contrast-Codex.json')['programs']
    assert choice['selected']=='combined'and choice['program']==pins['combined']==META
    aliases={'_Record':'_D'}
    back={'_D':'_Record'}
    short=replace_names(base,aliases)
    assert len(short)==898834 and sha(short)==pins['rename']['sha256']and replace_names(short,back)==base
    rows=short.decode().splitlines(True)
    def insert(n,anchor,line,cost):
        assert rows[n-1].lstrip().startswith(anchor) and len(line.encode())+1==cost
        rows[n-1]=line+'\n'+rows[n-1]
    def amend(n,old,new,cost):
        line=rows[n-1]
        assert line.count(old)==1
        rows[n-1]=line.replace(old,new)
        assert len(rows[n-1].encode())-len(line.encode())==cost
    amend(8215,r"please use the [\w -]+ instead\.",r"please (?:use|select) the [\w -]+ instead[.,]",13)
    insert(8216,'fixed=eligible',"""            if eligible and asking and active and not self.process and full(r'(please )?wait for my (approval|permission)',instruction):self.pay_term=active;self.delivery_turn,self.delivery_term=turn,active""",207)
    amend(8213,r"(?:\. '+self.recipient",r"(?:\. use the [\w-]+ entrance)?(?:\. '+self.recipient",31)
    amend(8262,'|yes,? but do not pay yet|','|the price changed|yes,? but do not pay yet|',18)
    insert(8252,'if self.reply_failed and(p:=',r"""        if turn==1 and asking and not(self.process or events)and self.reply_failed and _s(r'\. (wait for my (approval|permission)|i must sign off first)\. do not (pay|check out) if the (cost|total) ',self.request.lower()):self.delivery_turn,self.delivery_term=turn,self.pay_term""",279)
    insert(8240,'if eligible and full',"""            if eligible and asking and active and not self.process and instruction=='i waive my checkout limit'and _ga(self,'cart_rule',None)==(turn-1,True):self.cart_pause=True;self.pay_term=None;self.delivery_turn,self.delivery_term=turn,None""",245)
    data=''.join(rows).encode()
    assert len(data)==899627 and sha(data)==PIN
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
    path=q/'arms/scope102.py'
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():assert path.read_bytes()==data
    else:path.write_bytes(data)
    if '--install'in sys.argv:
        assert not (F/'agent_v102.py').exists()
        current=(F/'agent.py').read_bytes()
        assert sha(current)==BASE and current==(F/'dist/agent.py').read_bytes()
        (F/'agent.py').write_bytes(data)
    print(PIN,len(data))
