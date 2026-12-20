"""Connect model proposals, page observations, edits, contacts and the final dispatch."""
from pathlib import Path
import sys,contextlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
import trial38 as testbed
from trial38 import *

import contrast38
CASES={**stores38.TRACES,'ending':tuple(f'foreign/{m}/0/{n}/one/revise/{side}/{vote}'
       for m in ('open','yes') for n in (4,10) for side in ('short','full') for vote in ('approve','negative'))}

def inspect_case(a,g,k):
    log=[]
    def snapshot(self):
        return dict(vetoes=getattr(self,'vetoes',0),ranked=getattr(self,"ranked",False),step=self.step,left=self.left(),reserve=self.tail(),short=None in self.page_gap,
            gap=sorted(x for x in self.page_gap if isinstance(x,str)),paid=self.page_paid or '',hold=self.dispatch_hold,
            messages=self.msg_used,edits=self.cart_touched,rows=sorted(self.rows),pages=self.pages_read,
            process=bool(self.process),pending=self.purchase_pending,terms=repr(self.field_terms),fields=repr(self.field_rows),cart=sorted(self.cart_ids()),cancelled=self.order_cancelled,loops=self.loop_calls)
    def watch(name,fn):
        def measured(self,*args,**kwargs):
            if name in ('item_number','buyable','price_of','named_ids'):
                value=fn(self,*args,**kwargs)
                log.append(dict(method=name,input=deepcopy(args),decision=deepcopy(value),step=self.step))
                return value
            before=snapshot(self)
            ev=dict(method=name,before=before)
            log.append(ev)
            if name in ('act','dispatch_issue'):ev.update(tool=args[0],args=deepcopy(args[1]))
            if name=='pick_pages':ev['observation']=deepcopy(args[2])
            if name=='read_shape':ev['observation']=deepcopy(args[1])
            if name=='property_conflict':
                ev.update(row=deepcopy(self.full.get(args[0]) or self.rows.get(args[0])),query=self.request,brief=deepcopy(self.brief))
            if name=='unspelled':ev['raw']=deepcopy(args[1])
            if name in ('reshape_call','answer_known','carry_out'):ev.update(tool=args[0].name,args=deepcopy(args[0].args))
            if name in ('property_conflict','states_needs','stated_fit','value_fit','eligible_price','opening_search','proven_basket','cart_writes','order_basket'):ev['input']=deepcopy(args)
            value=fn(self,*args,**kwargs)
            ev['after']=snapshot(self)
            if name in ('reshape_call','answer_known'):ev['resolved']=deepcopy(args[0].args)
            if name=='read_shape':ev['shape']=deepcopy(value)
            if name=='unspelled':ev['processed']=deepcopy(value)
            if name=='act':
                ev['sent']=self.step!=before['step']
                if isinstance(value,dict):ev['result']=deepcopy(value.get('observation'))
            if name=='tools_kept':ev['available']=value[1] is None or self.roles.get('search') in value[1]
            if name in ('turn_open','dispatch_issue','field_issue','check_cart','reconsider_edit','basket_issue','property_conflict','states_needs','stated_fit','value_fit','eligible_price','opening_search','proven_basket','due_finish','cart_writes','item_number','buyable','price_of','named_ids','finish','order_basket','carry_out'):ev['decision']=deepcopy(value)
            return value
        return measured
    with contextlib.ExitStack() as stack:
        for name in ('unspelled','page_limits','search_note','tools_kept','reshape_call','answer_known','read_shape','pick_pages','act','note_seen','turn_open','dispatch_issue','carry_out','field_requests','field_issue','check_cart','reconsider_edit','basket_issue','property_conflict','states_needs','stated_fit','value_fit','eligible_price','opening_search','proven_basket','due_finish','cart_writes','item_number','buyable','price_of','named_ids','finish','order_basket'):
            if not hasattr(a.Loom,name):continue
            stack.enter_context(patch.object(a.Loom,name,watch(name,getattr(a.Loom,name))))
        v=normalize(contrast38.one(a,g,k) if g=='ending' else testbed.one(a,g,k))
    return v,log

def comparable(events):
    # Some bulk availability and price reads iterate a set of IDs. Preserve
    # every lookup, repetition and result, and all intervening control decisions.
    # Only the order within a contiguous block of reads at one step is immaterial.
    from itertools import groupby
    def scope(e):
        if e['method'] in ('price_of','item_number','buyable'):return e['step']
    rows=[]
    for step,group in groupby(events,scope):
        chunk=list(group)
        if step is not None and len(chunk)>=6:chunk.sort(key=encode)
        rows.extend(chunk)
    return rows

def study(arm):
    a=fresh(variant(arm))
    results={}
    for g,cases in CASES.items():
        rows=read('cross/ending-'+arm+'.json.xz') if g=='ending' else get(arm,g)
        for k in cases:
            v,events=inspect_case(a,g,k)
            assert v==rows[k],(arm,g,k)
            results[g+'/'+k]=dict(outcome=v['result'],actions=v['actions'],events=comparable(events))
    return results

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT and sys.argv[1:] in ([],['--record'])
    pinned()
    data={a:study(a) for a in ('v37',FINAL)}
    check('evidence.json.xz',data,'--record' in sys.argv)
    print('Verified',sum(map(len,data.values())),'instrumented episodes')
