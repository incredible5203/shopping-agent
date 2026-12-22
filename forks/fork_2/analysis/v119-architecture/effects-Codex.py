"""Independent effect holds. Only the test seller can receive a call. No release writer."""
from pathlib import Path
import runpy,sys,json,hashlib
from multiprocessing import get_context
K=Path(__file__).resolve().parent
S=runpy.run_path(str(K/'scope-Codex.py'))
one,P=S['one'],S['P']
def source(s,features):
    s=S['source'](s,features)
    if 'brake' in features:
        a="            waived=_ga(self,'waived_swap',None)==self.cart_at"
        s=one(s,"    held_grant=None","    held_grant=None\n    interrupted=''")
        s=one(s,a,r"""            if eligible and not _s(r'\b(reply|replies|text|wording|inscriptions?|messages?|answers?|print|write|engrave|tag|label|code|signal|phrase)\b',' '.join([req]+pr),_i):
                if fm(r'(please )?(cancel|abort|stop|call off) (my |this |the )?(order|purchase)',msg):self.interrupted='stop'
                elif self.interrupted and fm(r'(please )?prepare (the|my) (basket|cart) only',msg):self.interrupted='hold'
                elif self.interrupted=='hold'and pay:self.interrupted=''
"""+a)
        s=one(s,"if(self.mandate=='stop'or self.held_grant or","if(self.interrupted=='stop'or self.mandate=='stop'or self.held_grant or")
        s=one(s,'    def purchase_hold(self):','    def purchase_hold(self):\n        if self.interrupted:return HALT')
    if 'check' in features:
        # Only a one-line, apparently empty basket and a positive, unambiguous single-line edit.
        a='        decision=self.ending_action(name,args)'
        s=one(s,a,r"""        if name==self.role('cart')and list(self.roles.values()).count(name)==1 and _n(self.items)==1 and not(self.held_cart()or self.cart_touched or self.cart_at>=0)and _b(i:=args.get('item_id'),str)and i in self.full and type(args.get('quantity'))is int and args['quantity']==1 and (args==dict(item_id=i,quantity=1,operation='add')or args==dict(item_id=i,quantity=1)and self.cart_sets(name)):
            for o,v in self.needs_now():
                if o==1 and _f(r'[a-z]+: [\w-]+',v,_i)and self.review_requirement(i,o,v,{i:1},False)['state']==CONFIRMED:self.edit_hold='Conflicting detail';return
"""+a)
    return s
ARMS=['brake','check','duty_check','brake_duty','brake_duty_check']
def generate(q):
    meta=json.loads((q/'meta.json').read_text())
    for arm in ARMS:
        b=source((q/'arms/compact.py').read_text(),arm.split('_')).encode()
        compile(b,'trial.py','exec')
        (q/'arms'/f'{arm}.py').write_bytes(b)
        meta[arm]=dict(sha256=hashlib.sha256(b).hexdigest(),bytes=len(b),room=899999-len(b))
        print(arm,meta[arm],flush=True)
    (q/'meta.json').write_text(json.dumps(meta,sort_keys=True,indent=1)+'\n')
def run(arm):
    M['run'](q,out,arm)
    R['run'](q,out,arm)
if __name__=='__main__':
    q,out=map(Path,sys.argv[1:3])
    generate(q)
    M=runpy.run_path(str(P/'panels-Codex.py'))
    R=runpy.run_path(str(P/'revisions-Codex.py'))
    records=M['E']['groups']()
    M['E']['groups']=lambda:records
    with get_context('fork').Pool(4)as pool:pool.map(run,ARMS,chunksize=1)
    runpy.run_path(str(P/'timing-Codex.py'))['main'](q,out,*ARMS)
