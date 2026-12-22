"""Disposable v119 trials. Verify each generated file against the immutable v118 source."""
from pathlib import Path
import runpy,sys,json
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
B=J.parent/'v118-build'
I=runpy.run_path(str(B/'implement-Codex.py'))
F,sha=I['F'],I['sha']
one=runpy.run_path(str(J.parent/'v114-plan/trials-Codex.py'))['one']
freeze='26bc744e8b97c12b398f1889ee0cb3593e6b9816'
shared={'CMP':'compare','REQ':'required','VIEW':'cart_view','COND':'conditional','MIN':'minimum',
        'MAXLEN':'maxLength','OBSV':'observation','DESC':'description','PERMIT':'checkout_permission',
        'REASON':'reasoning','DENY':'checkout_blocked','BUYER':'customer','UNCLEAR':'unresolved'}
def compact(s):
    f=runpy.run_path(str(J.parent/'v116-plan/trials-Codex.py'))['compact']
    f.__globals__['shared']=shared
    return f(s)
def trial(s,features):
    if 'cap'in features:
        a="and _f(ORDER_HEAD+goods,order):"
        s=one(s,a,r"and (_f(ORDER_HEAD+goods,order)or _n(self.items)==1 and _f(ORDER_HEAD+goods+r' with [a-z]+: [\w-]+',order)):")
    if 'attr'in features:
        a=r"do not pay)\.?$','',self.request.strip(),flags=_i)"
        s=one(s,a,r"do not pay)(?:\. do not (?:check out|pay) if the (?:total|cost) exceeds [0-9]{1,9} us cents)?\.?$','',self.request.strip(),flags=_i)")
    if 'keep'in features or 'all'in features or 'plain'in features:
        a="            if marked and pay:self.grant_note=tn,self.cart_at"
        waiting=r"fm(reported,msg)or fm(r'(?:please )?(?:wait(?: for my (?:approval|permission|consent))?|ask me again|do not charge me)|i (?:have not approved|am (?:still )?deciding|decline|object|disagree|need (?:a moment|time) to think)|hold on|not yet',msg)"
        if 'all'in features:waiting='not pay'
        if 'plain'in features:waiting="fm(reported,msg)"
        s=one(s,a,a+"\n            if ban=='hold'and eligible and not self.mandate and ("+waiting+"):self.mandate=ban")
    if 'cancel'in features:
        a="and (recent or _ga(self,'grant_note',(0,None))[1]==self.cart_at)"
        s=one(s,a,"and (ban=='hold'or recent or _ga(self,'grant_note',(0,None))[1]==self.cart_at)")
    if 'veto'in features or 'proof'in features:
        a="        if name==self.role('cart')and(self.chosen or self.choice_due()):"
        state='==CONFIRMED'if 'veto'in features else 'in(CONFIRMED,PROOF)'
        test=r"""        if name and name==self.role('cart')and list(self.roles.values()).count(name)==1 and _n(self.items)==1 and type(args.get('quantity'))is int and args['quantity']>0 and _b(i:=args.get('item_id'),str)and i in self.rows:
            for owner,requirement in self.needs_now():
                if owner==1 and _f(r'[a-z]+: [\w-]+',requirement,_i)and self.review_requirement(i,1,requirement,{i:args['quantity']},False)['state']"""
        s=one(s,a,test+state+":self.edit_hold='Check product details';return\n"+a)
    return s
variants={'attr':'attr','cap':'cap','terms':'cap attr','keep':'keep','plain':'plain','all':'all',
          'cancel':'cancel','veto':'veto','proof':'proof','limited':'cap attr keep','joined':'cap attr keep cancel',
          'mixed':'cap attr keep cancel veto','strict':'cap attr keep cancel proof'}
def sources():
    path=F/'agent_v118.py'
    s=path.read_text()
    assert sha(s.encode())==I['PIN']and path.read_bytes()==I['git']('show',freeze+':'+str(path))
    yield 'base',s
    yield 'base110',(F/'agent_v110.py').read_text()
    c=compact(s)
    yield 'compact',c
    for name,features in variants.items():yield name,trial(c,features.split())
def main(q,choice=None):
    records={}
    (q/'arms').mkdir(exist_ok=True,parents=True)
    programs=dict(sources())
    if choice:programs['selected']=programs[choice]
    for name,s in programs.items():
        b=s.encode()
        compile(s,'agent.py','exec')
        (q/f'arms/{name}.py').write_bytes(b)
        records[name]=dict(bytes=len(b),room=899999-len(b),sha256=sha(b))
        print(name,len(b),flush=True)
    (q/'meta.json').write_text(json.dumps(records,indent=1,sort_keys=True)+'\n')
if __name__=='__main__':main(Path(sys.argv[1]),*sys.argv[2:])
