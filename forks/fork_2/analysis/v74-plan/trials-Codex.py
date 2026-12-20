"""Generate scratch-only alternatives. No writes to any miner."""
import sys,runpy,tokenize,json
from functools import lru_cache
from pathlib import Path
F=Path('forks/fork_2')
A=F/'analysis'
T=runpy.run_path(str(A/'v71-plan/trials-Codex.py'))
pin='c3150ebca8588443457e72722fc274bad439e63d55eca21d4dbae17870157954'
base=(F/'agent_v73.py').read_text()
assert T['H'](base)==pin
one=T['one']
@lru_cache(None)
def pack(src,extra=False):
    lines=src.splitlines(True)
    prev=None
    depth=0
    for t in T['tokens'](src):
        i,j=t.start
        if depth and prev.type==tokenize.NL and j>=(1 if extra else 2) and not 8000<=i<=9160 and t.type in (tokenize.OP,tokenize.NAME,tokenize.STRING,tokenize.NUMBER) and t.line[:j]==' '*j:
            lines[i-1]=lines[i-1][(j if extra else min(3,j-1)):]
        if t.type==tokenize.OP:
            if t.string in "({[":depth+=1
            if t.string in ")}]":depth-=1
        prev=t
    assert not depth
    return ''.join(lines)
T['layout'].__globals__['pack']=pack
def build(arm):
    if arm=='v73':return base
    s=pack(base,'z'in arm)
    if arm in ('layout','zlayout'):return s
    if 'd' in arm:
        tag="        order=self.order_steps()\n        if not order:return''"
        s=one(s,tag,r"""        order=self.order_steps()
        if not order:
            if not self.process and re.search(r"(?:^|[.!?]\s+)(?:before you (?:order|pay|check out|place the order), (?:[^\n.!?;:\"“”]{1,90} and )?wait for my (?:go-ahead|approval|consent|permission|confirmation)|ask me to approve the (?:exact |final )?(?:basket )?total first)(?:[.!]|$)",self.request,re.I):
                return'the current checkout has no required shopper consent'
            return''""")
    if 'k' in arm:
        tag="        order=self.order_steps()\n        if not order:return''"
        s=one(s,tag,r"""        order=self.order_steps()
        if not order:
            if not self.process and not re.search(r'["“”]|\b(?:instead|example|ignore|waive|withdraw|cancel|quotation|inscription|actually|disregard|no longer|changed my mind)\b',self.request,re.I)and re.search(r"(?:^|[.!?]\s+)(?:before you (?:order|pay|check out|place the order), (?:(?:send me a message with|show me|tell me|give me) the (?:exact |final )?(?:basket |cart )?total(?: in (?:us )?cents)? and )?wait for my (?:go-ahead|approval|consent|permission|confirmation)|ask me to approve the (?:exact |final )?(?:basket )?total first)(?:[.!]|$)",self.request,re.I):
                return'the current checkout has no required shopper consent'
            return''""")
    if 'p' in arm:
        tag='        if re.match(NEAR_NEGATED,value,re.I):'
        a,b=s.split('    def need_stated(',1)
        s=a+'    def need_stated('+one(b,tag,"""        if value.lower()=='lower'and _words(prop)in('position','mount position','placement'):
            return any(_words(k)==_words(prop)and str(v).strip().lower()=='lower'for k,v in pairs)
"""+tag)
    if 'q' in arm:
        tag='            return number,live[number][:self.list_now()if self.listing else 1]'
        s=one(s,tag,"""            if self.msg_limit==1 and not self.process and len(self.brief.get('ask_first')or[])==1 and self.plan_order==[number]and _words(live[number][0])in _words(str(self.brief['ask_first'][0])).split('which ')[-1]:
                return number,live[number][:1]
"""+tag)
    if 'm' in arm:
        s=one(s,"quantity=[k for k in line if _words(k)in(","""quantity=[k for k in line if not(k==self.price_key=='amount'and self.unit_counts(line)==[held[ident]]and line[k]==self.price_of(ident))and _words(k)in(""")
    if 'r' in arm:
        tag='        if re.fullmatch(PAY_VETO,text.strip(),re.I)and'
        s=one(s,tag,r"""        if re.fullmatch(r"\s*(?:i(?:'d| would) (?:rather|prefer) not|not for me)(?: (?:to )?(?:pay|buy|order|proceed))?[.! ]*",text,re.I)and self.order_approval_steps():return text
"""+tag)
    if 'u' in arm:
        tag='            return number,live[number][:self.list_now()if self.listing else 1]'
        s=one(s,tag,"""            if self.msg_limit==1 and not self.process and self.plan_order==[number]and isinstance(h:=self.brief.get('ask_first'),list)and len(h)==1 and _words(h[0])in(_words(live[number][0]),'which '+_words(live[number][0])+' i want'):
                return number,live[number][:1]
"""+tag)
    if 'h' in arm:
        s=one(s,"quantity=[k for k in line if _words(k)in(","""quantity=[k for k in line if not(k==self.price_key=='amount'and not write and len(self.items)==len(held)==1 and self.unit_counts(line)==[held[ident]]and type(line[k])is int and line[k]==self.price_of(ident)and self.items[0].told and all(self.need_holds(ident,n,True)for n in self.items[0].told))and _words(k)in(""")
    if 'g' in arm:
        tag='        if re.fullmatch(PAY_VETO,text.strip(),re.I)and'
        s=one(s,tag,r"""        if re.fullmatch(r"\s*i(?:'d| would) (?:rather|prefer) not[.! ]*",text,re.I)and self.order_approval_steps()and text.strip(" .!").lower()not in self.request.lower().replace("’","'"):return text
"""+tag)
    if 'x' in arm:
        tag='            quantity=[k for k in line if _words(k)in('
        s=one(s,tag,"""            money=not write and self.price_key=='amount'and type(line.get('amount'))is int and line['amount']==self.price_of(ident)and not self.pending_write and not self.process and not self.order_events and len(self.items)==len(held)==1 and self.unit_counts(line)==[held[ident]]and any(_words(t)in('count','qty','quantity','units','item count','line count')and type(v)is int and v==held[ident]for t,v in line.items())and self.items[0].told and all(self.need_holds(ident,n,True)for n in self.items[0].told)
            quantity=[k for k in line if not(money and k=='amount')and _words(k)in(""")
    if 'z' in arm:
        tag='            quantity=[k for k in line if _words(k)in('
        s=one(s,tag,r"""            money=False
            if not write and self.price_key=='amount'and type(line.get('amount'))is int and line['amount']==self.price_of(ident)and not self.pending_write and not self.process and not self.order_events and len(self.items)==len(held)==len(self.shopper_words)==len(d:=self.items[0].told)==1 and self.unit_counts(line)==[held[ident]]and any(_words(t)in('count','qty','quantity','units','item count','line count')and type(v)is int and v==held[ident]for t,v in line.items()):
                p,_,v=d[0].lower().partition(':')
                p,v=p.strip(),v.strip()
                money=p and v and [a.strip().lower()for _,a in self.prop_pairs(ident,p,True)]==[v]and re.fullmatch(r"(?:my |the )?"+re.escape(p)+r" (?:must be|needs? to be|has to (?:be|come out as)|should be|is) "+re.escape(v)+r"(?:, (?:please|that['’]s final))?[.!]?",' '.join(self.shopper_words[0].lower().split()))
            quantity=[k for k in line if not(money and k=='amount')and _words(k)in(""")
    if 'a' in arm:
        tag="        return(re.search(r'\\b(?:(?:shall|should|can|may) i|would you like me to)"
        s=one(s,tag,r"""        if re.fullmatch(r'(?:the )?(?:basket|cart|order) total is [0-9]+ (?:us )?cents[.] (?:may|shall|should|can) i (?:go ahead|proceed)\?',low):return True
"""+tag)
    if 't' in arm:
        tag="        total,unit=self.agreed_amount(totals,context)"
        s=one(s,tag,"""        if not totals and not fees and write and all(p is not None for p,u in amounts)and set(body)-{'subtotal_total'}=={k for k,v in body.items()if _is_list(v)}and 'subtotal_total'in body:
            totals.append(body['subtotal_total'])
"""+tag)
    return s
if __name__=='__main__':
    root=Path(sys.argv[1])
    folder=root/'arms'
    folder.mkdir(exist_ok=True,parents=True)
    if 'uz' in sys.argv[2:]:T['layout'].__globals__['pack']=lambda s:pack(s,True)
    layout=T['layout'](base)
    print(layout['saved'],layout['lines'],layout['blocks'],file=sys.stderr)
    (root/'layout.json').write_text(json.dumps(layout,sort_keys=True))
    trials={}
    for arm in sys.argv[2:]:
        src=build(arm)
        compile(src,'agent.py','exec')
        (folder/(arm+'.py')).write_text(src)
        n=len(src.encode())
        trials[arm]=dict(sha256=T['H'](src),bytes=n,room=899999-n)
        print(arm,n,file=sys.stderr,flush=True)
    (root/'sources.json').write_text(json.dumps(dict(control=pin,trials=trials),sort_keys=True))
