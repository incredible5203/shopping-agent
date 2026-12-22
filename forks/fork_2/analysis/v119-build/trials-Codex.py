"""Reproduce the audited order stages and compare final consent handling offline."""
from pathlib import Path
from hashlib import sha256
import sys,runpy,json
J=Path(__file__).resolve().parent
A=J.parent
V=A/'v119-plan'
U=A/'v119-architecture'
T=runpy.run_path(str(V/'trials-Codex.py'))
S=runpy.run_path(str(U/'schedule-Codex.py'))
one=T['one']
stop=r"""            messages=self.msg_used
            go,said=self.gate('order'if self.is_buy(name,args)else'end')
            if (messages<self.msg_used==self.msg_limit and _n(calls)==1 and self.is_buy(name,args)
and _n(self.process)==_n(self.order_approval_steps())==1 and not self.process[0].get(COND)
and not(self.finished or self.broke or self.pending_write or self.env.kept or self.checkout_pending or self.checkout_quote_pending or self.order_events or self.queued or self.choice_due())
and self.left()and self.gate_msgs==1 and _n(self.items)==1 and self.approval_hold(self.process)==NO_CONSENT
and not(self.chosen or self.bound or self.checkout_quote_start or self.forbidden or self.env.ahead or self.failed_edits)
and _f(ORDER_HEAD+self.order_pattern()+r'(?: with [a-z]+: [\w-]+)?\. (wait for my approval|i must sign off first)\.?',' '.join(self.request.lower().split()))
and (self.reply_failed or _f(r'(?:not yet|i am still deciding|no preference|cancel my order|do not pay)?',' '.join(self.shopper_words[-1].lower().split()).rstrip('.!')))
and self.is_refuse(self.role(END),self.brief.get(NO_ARGS)or{})and self.can_refuse()):
                self.decline_now(self.role(END))
                return NO_RUN+said"""
def adjust(src,mode):
    if mode=='reference':return src
    if mode=='blind':
        clause="""            if self.msg_used==self.msg_limit and self.is_buy(name,args)and self.can_refuse()and not go:
                self.decline_now(self.role(END))
                return NO_RUN+said"""
        block=stop.splitlines()[1]+'\n'+clause
    else:
        block=stop
    src=one(src,stop.splitlines()[1],block)
    compact=runpy.run_path(str(A/'v116-plan/trials-Codex.py'))['compact']
    compact.__globals__['shared']=dict(ORD='order',STP='steps',OFF='offer',ITM='items',TOT='total',STA='state',BUD='budget',CNT='count',UNK='unknown',PRC='price',MRK='marks',LNS='lines',ABT='about',LES='less than',STK='stock',BID='buy_args',VLS='values',ARG='arguments',VAL='value',MAX='maximum',SRC='source')
    return compact(src)
def all_sources():
    src=dict(T['sources']())
    assert sha256(src['joined'].encode()).hexdigest()=='0b482f28a37aa5acd7f6376bc27bf75a45fdae06440b840b73baf774f37534ef'
    ref=S['source'](src['joined'],['local','explicit','pause'])
    assert sha256(ref.encode()).hexdigest()==json.loads((U/'audit-Codex.json').read_text())['reference']
    for k in ('base','base110','compact','joined'):yield k,src[k]
    yield 'reference',ref
    for mode in ('blind','selected'):yield mode,adjust(ref,mode)
def make(q):
    (q/'arms').mkdir(parents=True,exist_ok=True)
    records={}
    for name,s in all_sources():
        compile(s,'agent.py','exec')
        data=s.encode()
        records[name]=dict(bytes=len(data),sha256=sha256(data).hexdigest(),room=899999-len(data))
        print(name,records[name],flush=True)
        (q/'arms'/f'{name}.py').write_bytes(data)
    (q/'meta.json').write_text(json.dumps(records,indent=1,sort_keys=True)+'\n')
    (q/'choice.json').write_text('"selected"\n')
if __name__=='__main__':make(Path(sys.argv[1]))
