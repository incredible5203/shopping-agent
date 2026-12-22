"""Generate reversible, offline hypotheses from a pinned, numbered train v114. Never install."""
from pathlib import Path
import runpy,sys,json,ast
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
B=J.parent/'v114-build'
I=runpy.run_path(str(B/'implement-Codex.py'))
F,sha=I['F'],I['sha']
one=runpy.run_path(str(J.parent/'v114-plan/trials-Codex.py'))['one']
def trial(s,features):
    assert 'eligible='not in s[s.index('    def note_reply('):s.index('    def take_heard(')]
    a="            changed=(src or any(raw=={'reply':txt,k:a}for k in who for a in('buyer','user','customer')))and tp and ask and not(ev or self.process)and "
    t=one(s,a,a.replace('changed=','eligible=').removesuffix('and ')+'\n            changed=eligible and ')
    if 'chain'in features:
        t=one(t,"_ga(self,'waived_grant',None)==(tn-1,self.cart_at)","waived")
        t=one(t,"            changed=eligible","            waived=_ga(self,'waived_swap',None)==self.cart_at\n            changed=eligible")
        t=one(t,"            if pay and ask and not self.process and _ga(self,'waived_swap',None)==(tn-1,self.cart_at):self.waived_grant=tn,self.cart_at\n","")
        t=one(t,"self.waived_swap=tn,self.cart_at","self.waived_swap=self.cart_at")
        if 'copy'in features:
            t=one(t,"            if pc and (_ga(self,'grant_note'","            marked=pc or waived and src and eligible\n            if marked and (_ga(self,'grant_note'")
            t=one(t,"            if pc and pay:self.grant_note","            if marked and pay:self.grant_note")
    if 'report'in features:
        t=one(t,'''                if waiting(tn) and fm(r'[\\w -]+ (?:said|wrote|asked|suggested) [“"].+[”"]',msg):self.pay_term=lim;self.delivery_turn=tn\n''','')
        anchor='            if changed:self.swap_at=tn,self.cart_at'
        add="""            if eligible and waiting(tn)and _ga(self,'swap_at',(0,None))[1]==self.cart_at and fm(r'''[\\w -]+ (?:said|wrote|asked|suggested)[:,]? (?:"[^"]+"|“[^”]+”|'[^']+'|‘[^’]+’)''',msg):self.pay_term=lim;self.delivery_turn=tn\n"""
        t=one(t,anchor,add+anchor)
    if 'cancel'in features:
        a='            if changed:self.swap_at=tn,self.cart_at'
        t=one(t,a,"            if eligible and self.cancelled_order and fm(cx,msg):self.cart_pause=True\n"+a)
    if 'restart'in features:
        a='            if changed:self.swap_at=tn,self.cart_at'
        t=one(t,a,"""            if pc and self.cancelled_order and fm(cx,msg)and _ga(self,'swap_at',None)==(tn-1,self.cart_at):self.renew_limit=tn,self.cart_at,lim
            if pay and eligible and self.cancelled_order and (u:=_ga(self,'renew_limit',None))and u[:2]==(tn-2,self.cart_at)and pr and pr[-1].lower().rstrip('.!')=='please prepare the basket only':self.pay_term=u[2];self.cancelled_order=''
"""+a)
    if 'block'in features:
        a="        self.shopper_words.append(txt)"
        t=one(t,a+"\n",a+"\n        if self.cancelled_order:self.cart_pause=True\n")
    tree,orig=ast.parse(t),ast.parse(s)
    I['method'](tree,'note_reply').body=I['method'](orig,'note_reply').body
    assert ast.dump(tree)==ast.dump(orig)
    return t
def refine(s,scope):
    if 'quote'in scope:
        s=one(s,"""(?:"[^"]+"|“[^”]+”|'[^']+'|‘[^’]+’)""","""(?:[“"].+[”"]|[‘'].+[’'])""")
    if 'lift'in scope:
        a="                if self.cancelled_order and fm(cx,msg):self.cart_pause=True\n"
        s=one(s,a,'')
    if 'inscription'in scope:
        s=one(s,"|plaques?)))?',msg)):","|plaques?)))?|what follows is (?:the |my )?(?:inscription|wording)',msg)):")
    return s
def refined(s):
    yield 'inscription',refine(s,{'inscription'})
    yield 'lift',refine(trial(s,{'cancel'}),{'lift'})
    yield 'quote',refine(trial(s,{'report'}),{'quote'})
    clean=refine(trial(s,{'chain','copy','report'}),{'quote'})
    yield 'focused',clean
    yield 'letter',refine(clean,{'inscription'})
    yield 'complete',refine(trial(s,{'chain','copy','report','cancel'}),{'quote','lift','inscription'})
def sources():
    s=(F/'agent_v114.py').read_text()
    assert sha(s.encode())==I['PIN']
    yield 'base110',(F/'agent_v110.py').read_text()
    yield 'base',s
    for label in ('eligible','chain','chain-copy','report','cancel','block','restart','chain-copy-report','report-cancel','chain-copy-cancel','chain-copy-report-cancel','chain-copy-report-cancel-restart'):
        yield label,trial(s,label.split('-'))
    yield from refined(s)
def main(q,choice=False):
    (q/'arms').mkdir(parents=True,exist_ok=True)
    records={}
    variants=dict(sources())
    if choice:
        variants={k:variants[k]for k in ('base','base110','eligible','chain-copy','focused','letter')}
    # Historical harnesses require a local alias. Only the second directory is the decision.
    variants['selected']=variants['letter'if choice else 'complete']
    for name,s in variants.items():
        assert not any(line.rstrip()!=line for line in s.splitlines()if 'eligible='in line)
        b=s.encode()
        compile(s,'agent.py','exec')
        (q/f'arms/{name}.py').write_bytes(b)
        records[name]=dict(bytes=len(b),room=899999-len(b),sha256=sha(b))
        print(name,len(b),flush=True)
    (q/'meta.json').write_text(json.dumps(records,indent=1,sort_keys=True)+'\n')
if __name__=='__main__':
    main(Path(sys.argv[1]))
    if len(sys.argv)>2:main(Path(sys.argv[2]),True)
