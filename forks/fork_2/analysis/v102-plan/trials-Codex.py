"""Generate disposable changes on v101. Preserve all fixtures and the working agent."""
from pathlib import Path
import ast,sys,runpy,json
J=Path(__file__).resolve().parent
A=J.parent
I=runpy.run_path(str(A/'v101-build/implement-Codex.py'))
read,sha,pin=[I[k]for k in ('read','sha','PIN')]
def variants(raw):
    assert sha(raw)==pin and len(raw)==899564
    replace=I['replace_names']
    small=replace(raw,{'_Record':'_D'})
    assert replace(small,{'_D':'_Record'})==raw
    tree=ast.parse(small)
    for n in ast.walk(tree):
        if isinstance(n,ast.Name)and n.id=='_D':n.id='_Record'
    assert ast.dump(tree)==ast.dump(ast.parse(raw))
    s=small.decode()
    def change(s,old,new):
        assert s.count(old)==1,old
        return s.replace(old,new)
    def before(s,key,line):return change(s,key,line+'\n'+key)
    def strict(s):
        return change(s,"or single and banned and _f(r'do not","or (single or not plan)and banned and _f(r'do not")
    def approach(s):
        return change(s,r"([a-z]+(?: [a-z]+)?)(?:\. '+self.recipient+r')?',brief)):self.delivery_turn",r"([a-z]+(?: [a-z]+)?)(?:\. use the [\w-]+ entrance)?(?:\. '+self.recipient+r')?',brief)):self.delivery_turn")
    def revise(s):
        return change(s,r"please use the [\w -]+ instead\. wait for my",r"please (?:use|select) the [\w -]+ instead[.,] wait for my")
    def hold(s):
        return before(s,'            fixed=eligible and full(',r"""            if eligible and asking and active and not self.process and full(r'(please )?wait for my (approval|permission)',instruction):self.pay_term=active;self.delivery_turn,self.delivery_term=turn,active""")
    def facts(s):
        return change(s,"'i will pay myself|yes,? but do not pay yet|".lstrip("'"),"i will pay myself|the price changed|yes,? but do not pay yet|")
    def waive(s):
        return before(s,'            if eligible and full(r\'please tell me the total first',"""            if eligible and asking and active and not self.process and instruction=='i waive my checkout limit'and _ga(self,'cart_rule',None)==(turn-1,True):self.cart_pause=True;self.pay_term=None;self.delivery_turn,self.delivery_term=turn,None""")
    def absent(s):
        return before(s,"        if self.reply_failed and(p:=_ga(self,'cart_rule',None))and p==",r"""        if turn==1 and asking and not(self.process or events)and self.reply_failed and _s(r'\. (wait for my (approval|permission)|i must sign off first)\. do not (pay|check out) if the (cost|total) ',self.request.lower()):self.delivery_turn,self.delivery_term=turn,self.pay_term""")
    def sticky(s):
        return change(s,'if turn==self.msg_limit:self.cart_pause=True','self.cart_pause=True')
    def replan(s):
        s=before(sticky(s),"            self.edit_hold='Shopping cancelled'\n            return None\n        if name==self.role('cart')", """            if _ga(self,'cart_rule',None)==(self.msg_used,True)and self.cart_pause:self.deferred_turn=self.msg_used""")
        return before(s,"            if(self.chosen or self.choice_due())", """            if _ga(self,'deferred_turn',-2)==self.msg_used-1 and _ga(self,'cart_rule',None)==(self.msg_used,False)and self.current_view()and not(self.reply_failed or self.cart_pause or self.pending_write or self.order_events or self.checkout_pending or self.checkout_quote_pending or self.process)and (lines:=self.proven_basket())and all(lines.get(i,0)>=n for i,n in self.held_cart().items()):self.run_cart(lines,[],1)""")
    words=hold(revise(s))
    core=approach(words)
    return dict(base101=raw.decode(),rename=s,strict=strict(s),address=approach(s),revision=revise(s),wait=hold(s),waive=waive(s),failed=absent(s),pause=sticky(s),replan=replan(s),
        words=words,core=core,fact=facts(s),without=absent(facts(core)),renew=facts(core),scope=absent(core),bound=strict(core),release=waive(core),combined=waive(absent(facts(core))),wide=strict(waive(absent(facts(core)))))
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
if __name__=='__main__':build(Path(sys.argv[1]),Path(sys.argv[2])if len(sys.argv)>2 else A.parent/'agent_v101.py')
