"""Generate disposable interpretations and fail if any transformation drifts."""
from pathlib import Path
import sys,runpy,ast,json
J=Path(__file__).resolve().parent
A=J.parent
I=runpy.run_path(str(A/'v103-build/implement-Codex.py'))
read,sha,pin=[I[k]for k in ('read','sha','PIN')]
def variants(raw):
    assert sha(raw)==pin and len(raw)==898869
    names={'_dump':'_d','_fact_block':'_g'}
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
    def quiet(v,wide=False):
        key='elif self.reply_failed or topic and(not known or full(inscription,instruction)'
        return sub(v,key,key.replace('or topic','or '+(''if wide else'prior_eta and ')+'not words.strip()or topic'))
    def supply(v,mode):
        key="            self.log({'kind':'cart_refused'"
        check="if _b(body,dict)and type(body.get('remaining'))is int and body['remaining']>=0"
        if mode!='all':check+=" and self.pay_term and not self.process"
        if mode=='duplicate':
            v=before(v,"        if name==self.role('cart')and(self.pending_write", """        if name==self.role('cart')and _ga(self,'declined',None)==(self.msg_used,self.cart_at,args):
            self.edit_hold='Insufficient stock'
            return None""")
            action='self.declined=self.msg_used,self.cart_at,args.copy()'
        else:
            action='self.cart_pause=True'
            if mode!='edit':action+=';self.delivery_turn,self.delivery_term=self.msg_used,self.pay_term'
        return before(v,key,'            '+check+':'+action)
    def shipping(v,mode):
        key="            if eligible and full(r'please tell me the total first"
        test=r"""            if eligible and asking and active and not self.process and _ga(self,'cart_rule',None)==(turn-1,True)and full(r'if (shipping|delivery) is free,? (please|you may) (edit|change) (my|the) (cart|basket) and pay now',instruction)"""
        if mode in ('held','evidence'):test+='and(self.cart_view is not None or self.cart_lines)'
        test+=':\n                self.pay_term=active'
        if mode in ('due','evidence','refresh'):test+=';self.free_due=True'
        if mode=='refresh':
            test+="""
                if not self.current_view()and self.left()>3 and(t:=self.role('cart_view'))and(r:=self.act(t,{}))and _b(d:=_obs(r),dict)and not _cart_refused(d):self.cart_view,self.cart_seen_at=d,self.step"""
        test+="""
                if not(self.current_view()and self.free_shipping(self.cart_view)):self.cart_pause=True;self.delivery_turn,self.delivery_term=turn,active"""
        return before(v,key,test)
    def track(v):
        return before(v,'                    self.checkout_quote_start=self.cart_at,held',"""                    if not(write or self.pending_write or self.cart_touched)and _b(body,dict)and _l(lines:=body.get('lines'))and lines and all(_b(x,dict)and x.get('item_id')in self.rows and type(x.get('qty'))is int and x['qty']>0 for x in lines):
                        actual={x['item_id']:x['qty']for x in lines}
                        if actual!=held and self.quote_lines(tool,body,actual,False):self.cart_lines=actual;self.count_lock=True""")
    def pause(v):return sub(v,'if turn==self.msg_limit:self.cart_pause=True','self.cart_pause=True')
    def resume(v,source):
        v=pause(v)
        if source=='plan':
            v=before(v,'        calls=self.cart_calls(lines,drop)if cart else None\n        if calls is None or _n(calls)+keep>self.left():return False\n        for args in calls:',"""        if _ga(self,'cart_rule',None)==(self.msg_used,True)and self.cart_pause and not drop:self.requested_lines=self.msg_used,lines.copy()""")
        else:
            v=before(v,"            self.edit_hold='Shopping cancelled'\n            return None\n        if name==self.role('cart')and(self.pending_write", """            if _ga(self,'cart_rule',None)==(self.msg_used,True)and self.cart_pause and not self.pending_write and (plan:=self.proven_basket())and(calls:=self.cart_calls(plan,[]))and args==calls[0]:self.requested_lines=self.msg_used,plan""")
        return before(v,"            if(self.chosen or self.choice_due())","""            if (r:=_ga(self,'requested_lines',None))and r[0]==self.msg_used-1 and _ga(self,'cart_rule',None)==(self.msg_used,False)and self.current_view()and not(self.reply_failed or self.cart_pause or self.pending_write or self.order_events or self.checkout_pending or self.checkout_quote_pending or self.process or self.choice_due()or self.chosen)and self.proven_basket()==r[1]and all(r[1].get(i,0)>=n for i,n in self.held_cart().items()):
                self.requested_lines=None
                self.run_cart(r[1],[],self.end_keep())""")
    core=supply(quiet(s),'bounded')
    joined=shipping(core,'evidence')
    return dict(base103=raw.decode(),rename=s,quiet=quiet(s),wide=quiet(s,True),duplicate=supply(s,'duplicate'),
       edit=supply(s,'edit'),stock=supply(s,'bounded'),allstock=supply(s,'all'),core=core,
       stop=shipping(s,'all'),held=shipping(s,'held'),evidence=shipping(s,'evidence'),refresh=shipping(s,'refresh'),
       track=track(s),pause=pause(s),plan=resume(s,'plan'),dispatch=resume(s,'dispatch'),
       joined=joined,strict=shipping(core,'all'),target=track(joined),observe=track(core))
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
if __name__=='__main__':build(Path(sys.argv[1]),Path(sys.argv[2])if len(sys.argv)>2 else A.parent/'agent_v103.py')
