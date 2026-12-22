"""Generate isolated trials against the frozen bytes. Never edit a deployed agent."""
from pathlib import Path
import ast,sys,runpy,json
J=Path(__file__).resolve().parent
A=J.parent
I=runpy.run_path(str(A/'v108-build/implement-Codex.py'))
read,sha=I['read'],I['sha']
def sub(s,old,new):
    assert s.count(old)==1,old
    return s.replace(old,new)
def compact(raw):
    tree=ast.parse(raw)
    node=I['method'](tree,'note_reply')
    rename={'phrase':'msg','active':'lim','direct':'src','answer':'raw','events':'ev'}
    names=[v for v in ast.walk(node)if isinstance(v,ast.Name)]
    assert not {v.id for v in names}&set(rename.values())
    rows=raw.splitlines(True)
    for i,a,b,n in sorted(((v.lineno-1,v.col_offset,v.end_col_offset,v.id)for v in names if v.id in rename),reverse=True):
        assert rows[i][a:b]==n.encode()
        rows[i]=rows[i][:a]+rename[n].encode()+rows[i][b:]
    result=b''.join(rows)
    check=ast.parse(result)
    back={v:k for k,v in rename.items()}
    for n in ast.walk(I['method'](check,'note_reply')):
        if isinstance(n,ast.Name)and n.id in back:n.id=back[n.id]
    assert ast.dump(tree)==ast.dump(check)
    return result.decode()
def variants(raw):
    assert sha(raw)==I['PIN']
    s=compact(raw)
    def wait(t):
        k="if priced_reply and full(r'(please )?wait for my (approval|permission)',msg):self.pay_term=lim;self.delivery_turn,self.delivery_term=turn,lim"
        return sub(t,k,k+";self.cart_pause=bool(_ga(self,'fixed_at',0))or _ga(self,'cart_pause',0)")
    def prefer(t):
        return sub(t,'please (?:use|select) the [','please (?:use|select|choose|pick) the [')
    def limit(t):
        k="        if _f(PAY_VETO,text.strip(),_i)"
        return sub(t,k,r'''        if _n(self.process)==1 and self.order_approval_steps()and not self.cancelled_order:text=_u(r"^\s*i withdraw my (?:price limit|prior condition)\. (?=please pay (?:now|if it is (?:under|at most) [0-9]+ us cents)[.!]?\s*$)","",text,flags=_i)
'''+k)
    def final(t):
        t=sub(t,'(?:total|price|amount due) is .+)?",msg)','(?:(?:final )?total|price|amount due) is .+)?",msg)')
        return sub(t,'(?:total|amount due|order total|price|it)(?: is|','(?:total|final total|amount due|order total|price|it)(?: is|')
    def fee(t):
        return sub(t,'if (self.cart_view is not None or self.cart_lines)and not(self.current_view()and self.free_shipping(self.cart_view)):','if not(self.current_view()and self.free_shipping(self.cart_view)):')
    def restart(t):
        k="            edit=eligible and full("
        return sub(t,k,r'''            if priced_reply and pay and turn==_ga(self,'resumed_at',-1)+1 and not self.mandate and full(r'(?:please )?cancel (?:my|the) order[.!]?',self.cancelled_order,_i)and full(r'(?:please|you may) (?:prepare|change|edit) (?:the|my) (?:cart|basket) only[.!]?',past[-1],_i):self.cancelled_order=''
'''+k)
    def defer(t,release):
        k="        cart=self.role('cart')or''\n        calls=self.cart_calls(lines,drop)if cart else None"
        t=sub(t,k,"""        if not drop and self.msg_used<self.msg_limit and _ga(self,'fixed_at',0)==(self.cart_at,self.held_cart())and self.cart_rule[1]and self.pay_term and not(self.pending_write or self.order_events or self.process):
            self.held_plan=self.fixed_at,lines.copy()
            return False
"""+k)
        if not release:return t
        return sub(t,'                    if edit:self.fixed_at=None',"""                    if edit:
                        saved=_ga(self,'held_plan',None)
                        self.held_plan=None
                        if saved and saved[0]==self.fixed_at==(self.cart_at,self.held_cart())and self.current_view()and not(self.pending_write or self.mandate or self.cancelled_order or self.order_events or self.process)and self.assignments_fit(saved[1]):self.run_cart(saved[1],[],2)
                        self.fixed_at=None""")
    def waive(t):
        k="msg=='i waive my checkout limit'and _ga(self,'cart_rule',None)==(turn-1,True)"
        return sub(t,k,k.replace('and _ga','and(_ga')+"or _ga(self,'fixed_at',0))")
    def pause(t):
        return sub(t,'if turn==self.msg_limit:self.cart_pause=True\n                    self.pay_term=min(lim,','self.cart_pause=True\n                    self.pay_term=min(lim,')
    out=dict(base108=raw.decode(),compact=s,wait=wait(s),prefer=prefer(s),limit=limit(s),final=final(s),restart=restart(s),
        fee=fee(s),defer=defer(s,False),resume=defer(s,True),pause=pause(s),waive=waive(s))
    out['basket']=wait(prefer(s))
    out['money']=limit(final(s))
    out['paired']=wait(prefer(waive(s)))
    out['joint']=wait(prefer(limit(final(s))))
    out['linked']=restart(out['joint'])
    def bound(t):
        k="if _n(self.process)==1 and self.order_approval_steps()and not self.cancelled_order:text="
        return sub(t,k,"if self.msg_used==self.msg_limit==1 and not(self.reply_failed or self.cancelled_order)and _ga(self,'scheduled_cap',0)and _n(self.process)==1 and not self.process[0].get('conditional')and self.order_approval_steps():text=")
    out['direct']=bound(out['limit'])
    out['both']=bound(out['money'])
    out['together']=bound(out['joint'])
    out['suite']=out['together']
    def buyer(t,identity=True,one=True,withdraw=True,amount=True):
        k='            held=self.reply_holds(words)'
        test="turn==self.msg_limit==1 and topic and not(ev or self.cancelled_order)and _ga(self,'scheduled_cap',0)and _n(self.process)==1 and not self.process[0].get('conditional')"
        if identity:test+="and(src or any(raw=={'reply':words,k:a}for k in actors for a in('buyer','user','customer')))"
        if one:test+="and brief.count('do not ')==1"
        t=sub(t,k,'            if '+test+':self.price_reply=words\n'+k)
        k="        if _f(PAY_VETO,text.strip(),_i)"
        change="""        if reply and reply==_ga(self,'price_reply',None)and self.msg_used==1 and not(self.reply_failed or self.cancelled_order):
"""
        if withdraw:change+=r'''            text=_u(r"^\s*i withdraw my (?:price limit|prior condition)\. (?=please pay (?:now|if it is (?:under|at most) [0-9]{1,9} us cents)[.!]?\s*$)","",text,flags=_i)
'''
        if amount:
            t=sub(t,'(?:total|price|amount due) is .+)?",msg)','(?:(?:final )?total|price|amount due) is .+)?",msg)')
            change+=r'''            text=_u(r"^(\s*please pay(?: now)? if the )final (?=total is (?:under|at most) [0-9]{1,9} us cents[.!]?\s*$)",r"\1",text,flags=_i)
'''
        return sub(t,k,change+k)
    out.update(speaker=buyer(s,one=False),single=buyer(s,identity=False),release=buyer(s,amount=False),
        subject=buyer(s,withdraw=False),buyer=buyer(s),ready=buyer(out['basket']))
    for old,name in [('base108','numbers'),('ready','complete')]:
        out[name]=sub(out[old],"4:'four',5:'five'}","4:'four',5:'five',6:'six',7:'seven',8:'eight',9:'nine',10:'ten'}")
    for old,name in [('base108','words'),('ready','scale')]:
        out[name]=sub(out[old],"counts={1:'one|an?',2:'two',3:'three',4:'four',5:'five'}","counts={v:k for k,v in GROUND_NUMBERS.items()if k!='dozen'};counts[1]='one|an?'")
    return out
def generate(q,path):
    raw=path.read_bytes()
    (q/'arms').mkdir(parents=True,exist_ok=True)
    metadata={}
    for name,s in variants(raw).items():
        data=s.encode()
        compile(s,'agent.py','exec')
        assert len(data)<900000,(name,len(data))
        meta=dict(bytes=len(data),sha256=sha(data),room=899999-len(data))
        dst=q/f'arms/{name}.py'
        if dst.exists():assert dst.read_bytes()==data
        else:dst.write_bytes(data)
        metadata[name]=meta
        print(name,len(data),flush=True)
    (q/'meta.json').write_text(json.dumps(metadata,sort_keys=True,indent=1)+'\n')
if __name__=='__main__':generate(Path(sys.argv[1]),Path(sys.argv[2])if len(sys.argv)>2 else I['F']/'agent_v108.py')
