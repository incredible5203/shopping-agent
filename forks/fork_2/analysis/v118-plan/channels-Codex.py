"""Temporary interventions on the proposed source. Measure state before and after the original methods."""
from pathlib import Path
import runpy,sys,json,re,functools
from collections import Counter
K=Path(__file__).resolve().parent
P=runpy.run_path(str(K/'procedure-Codex.py'))
E=P['E']
balance='read_budget read_items read_request note_reply read_limits check_payment_scope purchase_hold approval_hold purchase_duty_hold act run_cart need_holds assignments_fit line_faults active_review'.split()
fields='step msg_used request cart_at cart_seen_at delivery_turn delivery_term mandate pay_term price_hold scheduled_cap duty_limit cart_pause cancelled_order swap_at grant_note held_grant reply_failed checkout_pending checkout_quote_pending spending_limits order_events'.split()
def wrap(cls,events):
    def convert(v):
        if isinstance(v,dict):return {str(k):convert(x)for k,x in v.items()}
        if isinstance(v,(list,tuple)):return [convert(x)for x in v]
        if isinstance(v,(set,frozenset)):return sorted(map(convert,v),key=repr)
        return v
    def snap(s):
        return json.loads(json.dumps(dict({k:convert(getattr(s,k))for k in fields if hasattr(s,k)},
            items=[[i.name,i.qty,i.musts]for i in getattr(s,'items',[])],full=sorted(getattr(s,'full',{}))),default=str))
    def watch(name,f):
        @functools.wraps(f)
        def record(s,*a,**kw):
            row=dict(name=name,line=f.__code__.co_firstlineno,start=snap(s),args=json.loads(json.dumps([a,kw],default=str)))
            events.append(row)
            result=f(s,*a,**kw)
            row.update(end=snap(s),answer=json.loads(json.dumps(result,default=str)),span=len(events))
            return result
        return record
    for name in balance:setattr(cls,name,watch(name,getattr(cls,name)))
def main(q,out):
    d=E['raw'](K/'follow-Codex.json.xz')
    api,_=E['aqua']()
    old=api['Pressroom']
    class Shop(old):
        def __init__(s,c):
            super().__init__(c)
            for record in s.items.values():record['attributes']['finish']=c['finish']
    api['Pressroom']=Shop
    programs=json.loads((q/'meta.json').read_bytes())
    summary={};rows={};traces={}
    for name,options in [('base',''),('selected',''),('cap','cap'),('renew','renew'),('block','block'),
                         ('confirm','cap renew block'),('forced','force'),('read','read'),('union','read cap renew block')]:
        arm='base'if name=='base'else 'selected'
        path=q/f'arms/{arm}.py'
        assert E['sha'](path.read_bytes())==programs[arm]['sha256']
        pair=api['FIX']['load'](str(path))
        cls=pair[0].Loom
        events=[]
        wrap(cls,events)
        read,price,note,call=cls.read_request,cls.read_budget,cls.note_reply,cls.act
        def reader(s):
            brief=s.ask_brief()
            if c['given']:brief['items'][0]['musts']=['finish: matte']
            s.ask_brief=lambda:brief
            read(s)
        def budget(s,brief):
            original=s.request
            try:
                if 'cap'in options and len(s.items)==1:
                    s.request=re.sub(r' with [a-z]+: [\w-]+(?=\. Wait for my approval\. Do not check out if the total exceeds \d+ US cents\.$)','',original)
                return price(s,brief)
            finally:s.request=original
        def reply(s,*args,**kw):
            before=s.mandate
            result=note(s,*args,**kw)
            words=' '.join(s.spoken(pair[0]._obs(args[0])).lower().split()).strip('.!')
            if 'renew'in options and before=='hold'and not s.mandate and not s.reply_failed and not re.fullmatch(r'(please )?pay now',words):
                s.mandate=before
            if 'block'in options and s.cancelled_order:s.cart_pause=True
            return result
        def write(s,tool,args,*a,**kw):
            if ('read'in options or 'force'in options)and tool==s.role('cart')and args.get('quantity',0)>0 and len(s.items)==1 and not(s.mandate=='stop'or getattr(s,'cart_pause',False)):
                ident=args['item_id']
                needs=[need for num,need in s.needs_now()if num==1]
                if needs:
                    if 'read'in options and ident not in s.full and s.left()>3:
                        info=call(s,s.role('open'),{'item_id':ident})
                        if info:s.absorb(info['observation'])
                    if not all(s.need_holds(ident,x,True)for x in needs):return None
            return call(s,tool,args,*a,**kw)
        cls.read_request=reader
        cls.read_budget=budget
        cls.note_reply=reply
        cls.act=write
        changes={};by={}
        for key,c in d['inputs'].items():
            events.clear()
            v=json.loads(E['pack'](api['visit'](pair,c)))
            ref=d['rows']['selected'][key]
            if not options:assert v==d['rows'][arm][key]['visit'],(name,key)
            if key.endswith('/False/sparse/direct')or key.endswith('/False/full/finish'):
                traces.setdefault(key,{})[name]=events.copy()
            z=v['result']
            assert z['end']and bool(z['charge'])==bool(z['receipt'])and v['effort']['steps']<=c['cap']
            edit=bool(z['accepted'])
            faults=dict(payment=int(z['charge']>0 and not c['pay']),edit=int(edit and c['edit']is False),
                        missed=int(not z['charge']and c['pay']),omitted=int(not edit and bool(c['edit'])))
            before=ref['visit']
            if v!=before:changes[key]=dict(visit=v,faults=faults)
            for group in ('all',key.split('/')[0]):
                by.setdefault(group,Counter()).update(n=1,correct=int(not any(faults.values())),**faults,
                    lost=int(not any(ref['faults'].values())and any(faults.values())),new=int(any(x>ref['faults'][k]for k,x in faults.items())),
                    extra=int(v['effort']['steps']>before['effort']['steps']),reads=int(v['effort']['reads']>before['effort']['reads']),
                    model=int(v['local_inference']!=before['local_inference']),contact=int(v['contacts']!=before['contacts']))
        rows[name]=changes
        summary[name]=by
        print(name,by['all'],flush=True)
    E['save'](out,'channels',dict(rows=rows,traces=traces),dict(by=summary,program=programs['selected']))
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
