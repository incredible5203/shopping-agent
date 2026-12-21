"""Rebuild v103 from the pinned v102 source using line edits independent of the trial constructor."""
from pathlib import Path
import runpy,sys,ast,tokenize,io
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
A=J.parent
F=A.parent
I=runpy.run_path(str(A/'v102-build/implement-Codex.py'))
read,git,sha,replace_names,BASE=[I[n] for n in ('read','git','sha','replace_names','PIN')]
PIN='84ec3c63fffe21fa7c0d53134e0b56d2d48e41fb2948c246c3425b963f5c4b47'
PLAN='ae18eddb18fa125c98c9c9e22363509bffbe1da5'
META=dict(sha256=PIN,bytes=898869,room=1130)
def build():
    assert sys.version_info[:2]==(3,12)and sys.flags.isolated and __debug__
    p=A/'v103-plan'
    for f in (F/'agent_v102.py',F/'agent_v102.json',F/'update-plan-agent-v103-Codex-2026-12-21.md',p/'verified-Codex.json',p/'contrast-Codex.json',p/'trials-Codex.py'):
        assert git('show',PLAN+':'+str(f))==f.read_bytes()
    base=(F/'agent_v102.py').read_bytes()
    assert sha(base)==BASE and len(base)==899627
    choice=read(p/'verified-Codex.json')
    pins=read(p/'contrast-Codex.json')['programs']
    assert choice['selected']=='scoped'and choice['program']==pins['scoped']==META
    aliases=dict(_words='_w',_spelled='_p',_is_list='_l',_note_words='_m')
    back={v:k for k,v in aliases.items()}
    short=replace_names(base,aliases)
    assert len(short)==897529 and sha(short)==pins['rename']['sha256']and replace_names(short,back)==base
    rows=short.decode().splitlines(True)
    def amend(n,old,new):
        assert rows[n-1].count(old)==1
        rows[n-1]=rows[n-1].replace(old,new)
    amend(8213,'and buyer and topic',"and(buyer or any(answer=={'reply':words,k:a}for k in actors for a in ('buyer','user','customer')))and topic")
    amend(8221,'and fixed and(m:=','and(fixed or eligible and asking and full(r"(please|you may) (change|edit) (my|the) (cart|basket) and pay now",instruction))and(m:=')
    rows[8220]="            if fixed and past and asking and not self.process and _s(next_text,past[-1],_i):self.delivery_turn,self.delivery_term=turn,active\n"+rows[8220]
    amend(8222,'=True','=bool(fixed)')
    amend(8224,'turn,True','turn,bool(fixed)')
    amend(8241,':self.cart_pause=True;',':self.withdraw_at=turn;self.cart_pause=True;')
    rows[8240]+=r"""            if fixed and turn==1 and not self.process and not self.pay_term and any(self.convert_money(1,self.money_unit(u),'US CENTS')is None for u in _a(r'\. do not (?:check out|pay) if the (?:cost|total) (?:exceeds|is at least) [0-9]+ ([a-z]+ cents)\b',brief)):self.delivery_turn,self.delivery_term=turn,False
            if _ga(self,'withdraw_at',-1)==turn-1 and eligible and asking and not self.process:
                if full(r'what is the total\??|(may|can) i (change|edit) (my|the) (cart|basket)\??|(please|you may) pay( now)?',instruction):self.cart_pause=True
                if full(r'(please|you may) (edit|change) (my|the) (cart|basket) only',instruction):self.delivery_turn,self.delivery_term=turn,None
                if (m:=full(yes_cap,instruction)):self.cart_pause=True;self.cart_rule=turn,True;self.pay_term=int(m[2]),m[1]in('under','less than')
"""
    amend(8254,'and self.reply_failed and','and(self.reply_failed or not words.strip())and')
    amend(8265,'|does my price ceiling','|if the price falls,? i waive my checkout limit|does my price ceiling')
    amend(8265,'please pay now)"|maybe','please pay now|i waive my checkout limit)"|maybe')
    data=''.join(rows).encode()
    assert len(data)==898869 and sha(data)==PIN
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
    path=q/'arms/rights103.py'
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():assert path.read_bytes()==data
    else:path.write_bytes(data)
    if '--install'in sys.argv:
        assert not (F/'agent_v103.py').exists()
        current=(F/'agent.py').read_bytes()
        assert sha(current)==BASE and current==(F/'dist/agent.py').read_bytes()
        (F/'agent.py').write_bytes(data)
    print(PIN,len(data))
