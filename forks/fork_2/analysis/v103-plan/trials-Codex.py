"""Disposable v102 interventions. Never install an experimental arm."""
from pathlib import Path
import runpy,sys,ast,json
J=Path(__file__).resolve().parent
A=J.parent
I=runpy.run_path(str(A/'v102-build/implement-Codex.py'))
read,sha,pin=[I[k]for k in ('read','sha','PIN')]
def variants(raw):
    assert sha(raw)==pin and len(raw)==899627
    names={'_words':'_w','_spelled':'_p','_is_list':'_l','_note_words':'_m'}
    back={v:k for k,v in names.items()}
    smaller=I['replace_names'](raw,names)
    assert I['replace_names'](smaller,back)==raw
    tree=ast.parse(smaller)
    for n in ast.walk(tree):
        if isinstance(n,ast.Name):n.id=back.get(n.id,n.id)
        elif isinstance(n,ast.FunctionDef):n.name=back.get(n.name,n.name)
    assert ast.dump(tree)==ast.dump(ast.parse(raw))
    s=smaller.decode()
    def sub(v,key,line):
        assert v.count(key)==1,key
        return v.replace(key,line)
    def before(v,key,line):return sub(v,key,line+'\n'+key)
    def blank(v):
        return sub(v,"and self.reply_failed and _s(r'\\. (wait for my","and(self.reply_failed or not words.strip())and _s(r'\\. (wait for my")
    def speaker(v):
        return sub(v,"if turn==1 and buyer and topic and not(limit or active", "if turn==1 and(buyer or any(answer=={'reply':words,k:a}for k in actors for a in ('buyer','user','customer')))and topic and not(limit or active")
    def reports(v):
        return sub(v,'i approve|go ahead|please pay now)"|maybe', 'i approve|go ahead|please pay now|i waive my checkout limit)"|maybe')
    def condition(v):
        return sub(v,'does my price ceiling still apply', 'if the price falls,? i waive my checkout limit|does my price ceiling still apply')
    def pair(v):
        v=sub(v,'if turn==1 and not self.process and fixed and(m:=','if turn==1 and not self.process and(fixed or eligible and asking and full(r"(please|you may) (change|edit) (my|the) (cart|basket) and pay now",instruction))and(m:=')
        return sub(v,'                self.cart_pause=True\n                self.pay_term=min(((int(n)','                self.cart_pause=bool(fixed)\n                self.pay_term=min(((int(n)').replace('                self.cart_rule=turn,True\n            elif eligible and active','                self.cart_rule=turn,bool(fixed)\n            elif eligible and active')
    def literal(v):
        return before(v,'            if turn==1 and not self.process and fixed and(m:=',"""            if fixed and past and asking and not self.process and _s(next_text,past[-1],_i):self.delivery_turn,self.delivery_term=turn,active""")
    def units(v):
        return before(v,'            if eligible and full(r\'please tell me the total first',r"""            if fixed and turn==1 and not self.process and not self.pay_term and _s(r'\. do not (check out|pay) if the (cost|total) (exceeds|is at least) [0-9]+ [a-z]+ cents',brief):self.delivery_turn,self.delivery_term=turn,False""")
    def currency(v):
        return before(v,"            if eligible and full(r'please tell me the total first",r"""            if fixed and turn==1 and not self.process and not self.pay_term and any(self.convert_money(1,self.money_unit(u),'US CENTS')is None for u in _a(r'\. do not (?:check out|pay) if the (?:cost|total) (?:exceeds|is at least) [0-9]+ ([a-z]+ cents)\b',brief)):self.delivery_turn,self.delivery_term=turn,False""")
    def price(v):
        return sub(v,"if turn==self.msg_limit:self.cart_pause=True","self.cart_pause=True")
    def defer(v):
        v=before(price(v),'        calls=self.cart_calls(lines,drop)if cart else None\n        if calls is None or _n(calls)+keep>self.left():return False\n        for args in calls:',"""        if _ga(self,'cart_rule',None)==(self.msg_used,True)and self.cart_pause and not drop:self.requested_lines=self.msg_used,lines.copy()""")
        return before(v,"            if(self.chosen or self.choice_due())","""            if (r:=_ga(self,'requested_lines',None))and r[0]==self.msg_used-1 and _ga(self,'cart_rule',None)==(self.msg_used,False)and self.current_view()and not(self.reply_failed or self.cart_pause or self.pending_write or self.order_events or self.checkout_pending or self.checkout_quote_pending or self.process or self.choice_due()or self.chosen)and self.proven_basket()==r[1]and all(r[1].get(i,0)>=n for i,n in self.held_cart().items()):
                self.requested_lines=None
                self.run_cart(r[1],[],self.end_keep())""")
    def withdraw(v,lock,wait,amount):
        v=sub(v,"and _ga(self,'cart_rule',None)==(turn-1,True):self.cart_pause=True;self.pay_term=None;","and _ga(self,'cart_rule',None)==(turn-1,True):self.withdraw_at=turn;self.cart_pause=True;self.pay_term=None;")
        lines=["            if _ga(self,'withdraw_at',-1)==turn-1 and eligible and asking and not self.process:"]
        if lock:lines.append("""                if full(r'what is the total\\??|(may|can) i (change|edit) (my|the) (cart|basket)\\??|(please|you may) pay( now)?',instruction):self.cart_pause=True""")
        if wait:lines.append("""                if full(r'(please|you may) (edit|change) (my|the) (cart|basket) only',instruction):self.delivery_turn,self.delivery_term=turn,None""")
        if amount:lines.append("""                if (m:=full(yes_cap,instruction)):self.cart_pause=True;self.cart_rule=turn,True;self.pay_term=int(m[2]),m[1]in('under','less than')""")
        return before(v,"            if eligible and full(r'please tell me the total first",'\n'.join(lines))
    def shipping(v):
        return before(v,"            if eligible and full(r'please tell me the total first",r"""            if eligible and asking and active and not self.process and _ga(self,'cart_rule',None)==(turn-1,True)and full(r'if (shipping|delivery) is free,? (please|you may) (edit|change) (my|the) (cart|basket) and pay now',instruction):
                self.pay_term=active
                if not(self.current_view()and self.free_shipping(self.cart_view)):self.cart_pause=True;self.delivery_turn,self.delivery_term=turn,active""")
    core=condition(reports(speaker(blank(s))))
    multi=pair(literal(units(core)))
    both=withdraw(multi,True,True,True)
    priced=currency(pair(literal(core)))
    scoped=withdraw(priced,True,True,True)
    return dict(currency=currency(s),priced=priced,scoped=scoped,base102=raw.decode(),rename=s,blank=blank(s),speaker=speaker(s),reports=reports(s),condition=condition(s),
        pair=pair(s),literal=literal(s),units=units(s),pause=price(s),defer=defer(s),shipping=shipping(s),
        lock=withdraw(s,True,False,False),wait=withdraw(s,False,True,False),amount=withdraw(s,False,False,True),
        later=withdraw(s,True,True,True),core=core,linked=pair(literal(core)),multi=multi,combined=both,
        release=withdraw(pair(literal(core)),True,True,True),wide=shipping(both))
def build(root,source):
    meta={}
    (root/'arms').mkdir(parents=True,exist_ok=True)
    for k,s in variants(source.read_bytes()).items():
        raw=s.encode()
        compile(raw,'trial.py','exec')
        assert len(raw)<900000
        meta[k]=dict(bytes=len(raw),sha256=sha(raw),room=899999-len(raw))
        f=root/f'arms/{k}.py'
        if f.exists():assert f.read_bytes()==raw
        else:f.write_bytes(raw)
        print(k,len(raw),flush=True)
    (root/'meta.json').write_text(json.dumps(meta,sort_keys=True,indent=1)+'\n')
if __name__=='__main__':build(Path(sys.argv[1]),Path(sys.argv[2])if len(sys.argv)>2 else A.parent/'agent_v102.py')
