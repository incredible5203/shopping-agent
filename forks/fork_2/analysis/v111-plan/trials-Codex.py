"""Generate disposable, single-function hypotheses. Never install a trial."""
from pathlib import Path
import ast,sys,runpy,json
J=Path(__file__).resolve().parent
A=J.parent
I=runpy.run_path(str(A/'v110-build/implement-Codex.py'))
read,sha=I['read'],I['sha']
source=I['F']/'agent_v110.py'
def sub(s,old,new):
    assert s.count(old)==1,old
    return s.replace(old,new)
def compact(s):
    start=s.index('    def note_reply(')
    end=s.index('    def take_heard(',start)
    data=('class Check:\n'+s[start:end]).encode()
    tree=ast.parse(data)
    node=I['method'](tree,'note_reply')
    names=dict(words='txt',turn='tn',topic='tp',brief='req',received='got',actors='who',literal='lit',delivery='ship',question='qry',ordinary='std',cancel_expr='cx',preference='prefers',inscription='ins',
        past='pr',node='nd',fixed='fx',linked='ln',command='cmd',item='it',waive='wv',depth='dp',eta_reply='er',
        yes_cap='yc',order_turn='ot',imprint='ip',next_text='nt',spoken_reply='sp',no_charge='nc',prior_eta='pe',
        trait_query='tq',detail_query='dq',taste_rx='tr',later_pay='lp',past_stop='ps',scoped='sc',
        known='kn',basket='bk',cancel='cn',other='oth',held='hd',auth='au',body='bd',priced='pc',buyer='by',
        bound='bn',revise='rv',change='chg',simple='sm',stack='stk',both='bt',pref='pf',current='cur')
    old={n.id for n in ast.walk(node)if isinstance(n,ast.Name)}
    assert not (set(names.values()) & (old|{n.arg for n in ast.walk(node) if isinstance(n,ast.arg)})),set(names.values())&old
    assert set(names)<={n.id for n in ast.walk(node)if isinstance(n,ast.Name)and isinstance(n.ctx,ast.Store)}
    rows=data.splitlines(True)
    for i,a,z,k in sorted(((v.lineno-1,v.col_offset,v.end_col_offset,v.id)for v in ast.walk(node)if isinstance(v,ast.Name)and v.id in names),reverse=True):
        assert rows[i][a:z]==k.encode()
        rows[i]=rows[i][:a]+names[k].encode()+rows[i][z:]
    raw=b''.join(rows)
    check=ast.parse(raw)
    back={v:k for k,v in names.items()}
    for n in ast.walk(I['method'](check,'note_reply')):
        if isinstance(n,ast.Name)and n.id in back:n.id=back[n.id]
    assert ast.dump(tree)==ast.dump(check)
    return s[:start]+raw.decode().split('\n',1)[1]+s[end:]
def trial(s,*flags):
    if 'ceiling'in flags:
        s=sub(s,"if preference or topic and(veto or grant or yes)","if preference or topic and(veto or grant or yes or msg=='yes, please place the order')")
    if 'intent'in flags:
        a='                self.checkout_permission=auth,affirmative'
        s=sub(s,a,r"""                affirmative=affirmative or src and topic and words==_ga(self,'price_reply',None)and bool(fm(r'(i withdraw my prior condition\. )?please (pay|check out) now',msg))
"""+a)
    if 'unpriced'in flags:
        s=sub(s,"if changed:self.swap_at=turn,self.cart_at",r"""if changed:self.swap_at=turn,self.cart_at
            elif not lim and src and topic and ask and not(ev or self.process)and past and past[-1].strip().lower().rstrip('.!')in('please pay now','go ahead','i approve','you may pay now')and 'i waive my checkout limit'in (x.strip().lower().rstrip('.!')for x in past)and fm(r'please (use|select|choose|pick) the [\w -]+ instead[.,] wait for my (approval|permission)',msg):self.delivery_turn,self.delivery_term=turn,None""")
    if 'compound'in flags:
        s=sub(s,"                if pay:self.swap_at=turn,self.cart_at",r"""                if pay:self.swap_at=turn,self.cart_at
                if fm(r'when (will|would) (it|the order|my order) arrive\? please pay now',msg):self.pay_term=lim""")
    if 'reserve'in flags:
        begin="        if not self.reply_failed:\n            lim=_ga(self,'pay_term',None)"
        actor="""(raw in(words,{'reply':words},{'value':words},{'reply':words,'delivered':True})or any(raw=={'reply':words,k:a}for k in actors for a in('buyer','user','customer')))"""
        if 'loose'in flags:actor='True'
        s=sub(s,begin,f"""        content=_ga(self,'copy_left',0)and not(self.process or ev)
        if content:
            self.delivery_turn,self.delivery_term=turn,self.pay_term
            if not self.reply_failed and words.strip()and {actor}:self.copy_left-=1
        elif not self.reply_failed:
            lim=_ga(self,'pay_term',None)""")
        s=sub(s,"if (prior_eta:=_ga(self,'delivery_turn',-1)==turn-1)or adj:","if not content and ((prior_eta:=_ga(self,'delivery_turn',-1)==turn-1)or adj):")
        a="            if changed:self.swap_at=turn,self.cart_at"
        rx=r"(?:my |the )?(?:next|following) (?:(two|2|three|3) )?(?:repl(?:y|ies)|answers?|messages?) (?:is|are|will be) (?:only |the exact |the )?(?:text|wording|inscriptions?)(?: (?:for printing|to print|(?:for|on) (?:my |the )?(?:tickets?|tags?|labels?|cards?|signs?|plaques?)))?"
        key="priced and _ga(self,'swap_at',None)==(turn-1,self.cart_at)and _ga(self,'delivery_turn',-1)==turn-1"
        if 'loose'in flags:key="src and topic and not(ev or self.process)"
        if 'short'in flags:rx=r"my next reply is only text for the (tag|label)"
        count="1"if 'short'in flags else"3 if m[1]in('3','three')else 2 if m[1]else 1"
        s=sub(s,a,f"""            if {key} and(m:=fm(r'{rx}',msg)):
                self.copy_left={count}
                self.pay_term=lim;self.delivery_turn,self.delivery_term=turn,lim
"""+a)
    return s
def variants(raw):
    assert sha(raw)==I['PIN']
    s=raw.decode()
    f=dict(compact=(),short=('reserve','short'),loose=('reserve','loose'),protected=('reserve',),ceiling=('ceiling',),intent=('intent',),duty=('ceiling','intent'),compound=('compound',),unpriced=('unpriced',),text=('reserve','compound'),guard=('reserve','ceiling','compound'),together=('reserve','ceiling','compound','intent'),allrules=('reserve','ceiling','compound','intent','unpriced'))
    yield 'base110',s
    for name,flags in f.items():yield name,compact(trial(s,*flags))
def generate(q,path):
    (q/'arms').mkdir(parents=True,exist_ok=True)
    records={}
    for name,s in variants(path.read_bytes()):
        b=s.encode()
        compile(b,'trial.py','exec')
        print(name,len(b),flush=True)
        assert len(b)<900000
        dst=q/f'arms/{name}.py'
        if dst.is_file():assert dst.read_bytes()==b
        else:dst.write_bytes(b)
        records[name]=dict(bytes=len(b),room=899999-len(b),sha256=sha(b))
    (q/'meta.json').write_text(json.dumps(records,indent=1,sort_keys=True)+'\n')
if __name__=='__main__':generate(Path(sys.argv[1]),Path(sys.argv[2])if len(sys.argv)>2 else source)
