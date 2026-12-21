"""Reconstruct the approved v104 behavior by line against the immutable v103 control."""
from pathlib import Path
import runpy,sys,ast,tokenize,io
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
A=J.parent
F=A.parent
I=runpy.run_path(str(A/'v103-build/implement-Codex.py'))
read,git,sha,replace_names,BASE=[I[n]for n in ('read','git','sha','replace_names','PIN')]
PIN='ce55eda10602127b309431f36ff1ae01bd0748ca83d24e48568178d2cde869db'
PLAN='15f13ef35565e4b446c542473723f500b38b1056'
META=dict(sha256=PIN,bytes=899759,room=240)
def build():
    assert sys.version_info[:2]==(3,12)and sys.flags.isolated and __debug__
    p=A/'v104-plan'
    for f in (F/'agent_v103.py',F/'agent_v103.json',F/'update-plan-agent-v104-Codex-2026-12-21.md',
              *(p/(name+'-Codex.'+suffix)for name,suffix in [('verified','json'),('renewed','json'),('trials','py'),('refine','py'),('renew','py')])):
        assert git('show',PLAN+':'+str(f))==f.read_bytes()
    base=(F/'agent_v103.py').read_bytes()
    assert sha(base)==BASE and len(base)==898869
    choice=read(p/'verified-Codex.json')
    assert choice['selected']=='renew'and choice['program']==read(p/'renewed-Codex.json')['programs']['renew']==META
    aliases={'_dump':'_d','_fact_block':'_g'}
    back={v:k for k,v in aliases.items()}
    short=replace_names(base,aliases)
    assert len(short)==898308 and sha(short)==read(p/'contrast-Codex.json')['programs']['rename']['sha256']
    assert replace_names(short,back)==base
    rows=short.decode().splitlines(True)
    rows[8246]+="""            if eligible and asking and active and not self.process and _ga(self,'cart_rule',None)==(turn-1,True)and full(r'if (shipping|delivery) is free,? (please|you may) (edit|change) (my|the) (cart|basket) and pay now',instruction):
                self.pay_term=active;self.free_due=True;self.fee_turn=turn
                if (self.cart_view is not None or self.cart_lines)and not(self.current_view()and self.free_shipping(self.cart_view)):self.cart_pause=True;self.delivery_turn,self.delivery_term=turn,active
"""
    rows[8270]=rows[8270].replace('self.reply_failed or topic','self.reply_failed or prior_eta and not words.strip()or topic',1)
    rows[11000]+="""            if _b(body,dict)and type(body.get('remaining'))is int and body['remaining']>=0 and self.pay_term and not self.process:self.cart_pause=True;self.delivery_turn,self.delivery_term=self.msg_used,self.pay_term
"""
    rows[13582]+="""            if write and _ga(self,'fee_turn',-1)==self.msg_used and not(result and self.free_shipping(body)):self.cart_pause=True
"""
    rows[13592]+="""                    if not(write or self.pending_write or self.cart_touched)and _b(body,dict)and _l(lines:=body.get('lines'))and lines and all(_b(x,dict)and _b(x.get('item_id'),str)and x.get('item_id')in self.rows and type(x.get('qty'))is int and x['qty']>0 for x in lines):
                        actual={x['item_id']:x['qty']for x in lines}
                        if actual!=held and self.quote_lines(tool,body,actual,False):self.cart_lines=actual;self.count_lock=True
"""
    rows[13605]="""            limited=_ga(self,'fee_turn',-1)==self.msg_used
            if not write or limited:
"""
    rows[13607]='            if session or not write or limited:\n'
    data=''.join(rows).encode()
    assert len(data)==899759 and sha(data)==PIN
    old,new=[ast.parse(s)for s in (base,replace_names(data,back))]
    for name in ('note_reply','note_cart','checkout_observed'):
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
    path=q/'arms/buyer104.py'
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():assert path.read_bytes()==data
    else:path.write_bytes(data)
    if '--install'in sys.argv:
        assert not (F/'agent_v104.py').exists()
        current=(F/'agent.py').read_bytes()
        assert sha(current)==BASE and current==(F/'dist/agent.py').read_bytes()
        (F/'agent.py').write_bytes(data)
    print(PIN,len(data))
