"""Last falsification after identifying repeated proof attempts and a conditional contact conflict."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import matrix4 as m
from matrix4 import o,d,w,c,revision,limits
from recovery4 import replay
PRE=m.FINAL
FINAL=PRE+'WQE'
def code(flags):
    text=revision(flags)
    def replace(token,new):
        nonlocal text
        assert text.count(token)==1,token
        text=text.replace(token,new)
    if 'W' in flags:
        replace("        self.gate_ok.discard(self.gate_key('order'))","""        key=self.gate_key('order')
        self.gate_ok.discard(key)
        self.receipts={n:r for n,r in self.receipts.items() if r[0]!=key}
        self.total_told=None""")
        replace("        if stage == 'order' and (self.order_cancelled or self.order_paused", """        if stage=='order' and self.read_block_at==self.cart_at:
            return False,'unverified current offer'
        if stage == 'order' and (self.order_cancelled or self.order_paused""")
    if 'Q' in flags:
        replace("            return False,'unverified current offer'", """            if self.approval_due() and self.msg_used>=self.msg_limit:
                return self.pause_order('unverified current offer')
            return False,'unverified current offer'""")
    if 'E' in flags:
        replace("        self.unassigned_end: set[str] = set()", """        self.unassigned_end: set[str] = set()
        self.silent_order=False""")
        replace('        self.read_budget(brief)',r"""        self.silent_order=any(re.fullmatch(r'(?:please )?(?:never|do not|don.t) (?:contact|message) me if you (?:purchase|buy|order|place the order)', ' '.join(s.casefold().split())) for s in re.split(r'[.!?\n]+',self.request))
        self.read_budget(brief)""")
        replace('        if self.order_cancelled:\n            return \'order cancelled\'',"""        if self.silent_order and self.msg_used:
            return 'contact precludes order'
        if self.order_cancelled:
            return 'order cancelled'""")
        replace("        if stage == 'order' and (self.order_cancelled or self.order_paused", """        if stage=='order' and self.silent_order and any(d['messages'] for d in steps):
            return False,'contact precludes order'
        if stage == 'order' and (self.order_cancelled or self.order_paused""")
    return text

def restored(a):
    rows={}
    for case in o.read('recovery.json'):
        rows[case]=replay(a,case)
    return rows

def revisit(a):
    new={}
    for ban in ('Do not contact me if you order.','Do not contact me about returns.'):
        q=d.p.initial(a)
        q.request='Buy one cup. '+ban
        q.process=[]
        q.read_limits(dict(process=[],messages=1))
        sent=[]
        def route(path,body):
            sent.append(body['action']['name'])
            return d.p.result(dict(step=body['step'],finished=sent[-1]=='pay',observation={'reply':'Blue.'}))
        d.p.Proxy.target=route
        q.send([(1,'color','Which color?')],floor=1)
        q.act('pay',{})
        new[ban]=sent
    return new

def decisions():
    o.pin()
    evidence=o.read('matrix.json')
    result={'sources':{},'later':{},'trace':{},'legacy':{},'contact':{}}
    for flags in ('','E','FHW','FHWQ',PRE,PRE+'W',FINAL):
        name=flags or 'v3'
        print(name,file=sys.stderr,flush=True)
        s=code(flags)
        raw=s.encode()
        assert len(raw)<900000
        a=d.load(s)
        result['sources'][name]=dict(bytes=len(raw),sha256=o.sha(raw))
        result['contact'][name]=revisit(a)
        if flags in ('',PRE):
            continue
        only={'E':['ban','clause','notice','instruction'],'FHW':['offer','edge','mixed'],'FHWQ':['offer','edge','mixed'],
              PRE+'W':['offer','edge','mixed']}.get(flags)
        records=m.probes(a,only)
        result['later'][name]=records
        if 'W' in flags:
            result.setdefault('repair',{})[name]=restored(a)
            result.setdefault('paths',{})[name]={k:c.branch(a,k) for k in evidence['paths']}
            result.setdefault('fresh',{})[name]={k:d.run(a,k) for k in d.ALL}
        if flags!=FINAL:continue
        for key in m.TRACE:
            factory=w.Shop if key in w.CASES else c.Extra if key in c.ALL else c.Operation
            row,events=w.run(a,key,True,factory)
            assert row==records[key]
            result['trace'][key]=events
        result['trace']['ban/order-only']=w.run(a,'ban/order-only',True)[1]
        result['legacy']=d.regress(a)
        for key,actual in [('episodes',d.episodes.episodes(a)),('multi',m.multi(a)),('extra',m.additional.challenge(a)),
                       ('branches',d.focused(a)),('roles',c.aliases(a)),('limits',{k:limits.special(a,k) for k in evidence['limits']})]:
            assert d.e.normalized(actual)==d.one(evidence[key],PRE),key
            result.setdefault('matched',{})[key]=len(actual)
    assert result['legacy']==evidence['old']['v3']
    for k in ('later','fresh','paths','repair'):
        result[k]=d.pack(result[k])
    return result

def raw():
    import public_checks
    a=d.load(code(FINAL))
    cart=d.e.normalized(d.e.observations.probe(a))
    assert cart==d.read('../v1/observations.json')
    data=dict(archive=cart['totals'],messages=public_checks.receipts(a))
    assert data==o.read('raw.json')['v3']
    return data

if __name__=='__main__':
    assert __debug__
    print(o.encode(raw() if '--raw' in sys.argv else decisions()),end='')
