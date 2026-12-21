"""Trace selected physical visits and perturb one prerequisite at a time at the refusal decision."""
from pathlib import Path
from collections import Counter
import sys,json,runpy,re
J=Path(__file__).resolve().parent
D=runpy.run_path(str(J/'decision-Codex.py'))
K,G,T,pack,sha=[D[k]for k in ('K','G','T','pack','sha')]
def guards(q):
    pair=D['pair'](q,'bound95')
    cls=pair[0].Loom
    old=cls.cap_stop
    counters=Counter()
    def probe(self,why):
        result=old(self,why)
        if result:
            counters['opportunities']+=1
            assert not old(self,'Payment withheld')
            counters['other_reason']+=1
            grant=self.checkout_permission
            for key,alt in [
                ('msg_limit',2),('pending_write',True),('checkout_quote_pending',True),('checkout_pending',{'unknown':{'price'}}),
                ('scheduled_cap',None),('pay_term',None),('process',[]),('process',[dict(self.process[0],conditional=True)]),
                ('checkout_permission',None),('checkout_permission',(None,True)),('mandate','hold'),
                ('approval_hold',lambda *_:'approval missing'),('payable_amount',lambda *_:(None,'US CENTS')),
                ('payable_amount',lambda *_:(self.scheduled_cap[0]+87,'US CENTS')),('is_refuse',lambda *_:False)]:
                existed=key in self.__dict__
                prior=getattr(self,key)
                setattr(self,key,alt)
                try:assert not old(self,why),key
                finally:
                    if existed:setattr(self,key,prior)
                    else:delattr(self,key)
                counters[key]+=1
            assert self.checkout_permission==grant and old(self,why)
        return result
    cls.cap_stop=probe
    data={}
    for n in ('interaction','loop-ties'):
        m,cs=D['E']['panel'](n)
        for k in sorted(cs)[::17]:
            c=cs[k]
            row=D['M']['visit'](m,pair,c)
            assert not G['M']['faults'](c,row),k
            data[n+'/'+k]=sha(pack(row))
    assert counters['opportunities']>0
    return dict(counters=counters,rows=data)
def trace(q,arm):
    pair=D['pair'](q,arm)
    cls=pair[0].Loom
    source=cls.read_request.__code__.co_filename
    names={'read_request','request_scope','read_budget','record_spending','note_reply','purchase_hold','cap_stop','tell_total','decline_now'}
    fields='pay_term price_hold mandate scheduled_cap cart_rule cart_pause delivery_turn delivery_term reply_failed msg_used total_told cart_seen_at cart_at'.split()
    out={}
    def watch(f,evt,arg):
        if evt!='return'or f.f_code.co_filename!=source or (fn:=f.f_code.co_name)not in names:return
        g=f.f_locals
        state=vars(g['self'])
        row={k:state[k]for k in fields if k in state}
        loc={k:g[k]for k in ('active','turn','instruction','channel','before_filter','entries','opening','priced','direct','topic','why')if k in g}
        loc.update({k:bool(g[k])for k in ('single','banned','eligible','pause','edit')if k in g})
        log.append([fn,loc,arg if isinstance(arg,(bool,str))else None,row])
    for n in ('interaction','replies','scheduled','nursery'):
        m,cs=D['E']['panel'](n)
        scripts={'interaction':['tie-left/I need','equal/I need','exact/Wait'],'scheduled':['pay/explicit/yes/-1','check out/explicit/yes/-1'],
            'replies':['approval-same/','wait-restart/','status-reworded/','quote/','lost/'],'nursery':['no-fee/','paid-fee/','decreased/']}[n]
        for tag in scripts:
            k=next(k for k,c in cs.items()if k.startswith(tag)and c['route']=='direct'and c['sparse'] and c['mode']=='movement'and c['shape']==('ready'if tag=='decreased/'else'kit'))
            log=[]
            sys.setprofile(watch)
            try:row=D['M']['visit'](m,pair,cs[k])
            finally:sys.setprofile(None)
            assert row==D['M']['visit'](m,pair,cs[k])
            out[n+'/'+k]=dict(request=cs[k]['request'],answers=cs[k]['answers'],steps=log,actions=[v['role']for v in row['actions']],
                 faults=sorted(G['M']['faults'](cs[k],row)),result=row['result'],digest=sha(pack(row)))
    return out
if __name__=='__main__':
    q=Path(sys.argv[1])
    record=dict(guards=guards(q),examples={a:trace(q,a)for a in ('base94','bound95')})
    def convert(v):
        assert isinstance(v,re.Match),type(v)
        return {'match':v.group(0)}
    record=json.loads(json.dumps(record,default=convert))
    print(record['guards']['counters'])
    f=J/'probes-Codex.json'
    if '--check'not in sys.argv:f.write_text(json.dumps(record,indent=1,sort_keys=True)+'\n')
    assert T['read'](f)==record
