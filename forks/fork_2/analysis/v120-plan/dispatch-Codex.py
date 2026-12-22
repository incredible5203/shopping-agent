"""Independent seller contracts plus whole-entry replay and first-transition witnesses."""
from pathlib import Path
from itertools import product
from collections import Counter
import json,sys,runpy,inspect
from copy import deepcopy
J=Path(__file__).resolve().parent
T=runpy.run_path(str(J/'trials-Codex.py'))
R=runpy.run_path(str(T['B']/'resources-Codex.py'))
H=runpy.run_path(str(T['U']/'boundaries-Codex.py'))
E=T['E']
def movement(q):return 'polarity' if (q/'arms/polarity.py').exists()else'direction'
def cart(m):
    i=H['I']
    for options,op,before,key,refused in product((['add','remove'],['remove','add'],['ADD','REMOVE'],['REMOVE','ADD']),('add','remove'),(1,3),('operation','mode'),(False,True)):
        s=H['episode'](m)
        if options[0].isupper():op=op.upper()
        remove=op.lower()=='remove'
        s.roles={'cart':'Change'}
        s.schemas={'Change':{'properties':{'item_id':dict(type='string'),'quantity':dict(type='integer',minimum=1),key:dict(type='string',enum=options)}}}
        schema=deepcopy(s.schemas)
        s.absorb(m._restore(H['card'](attributes={'material':'steel','color':'blue'})))
        s.cart_lines={i:before}
        s.checkout_permission='prior'
        args={'item_id':i,key:op}
        missing=s.whole_removal('Change',args)
        moves=s.cart_moves('Change',dict(args,quantity=1))
        drop=s.cart_calls({},[i])
        s.cart_lines={}
        add=s.cart_calls({i:1},[])
        s.cart_lines={i:before}
        applied=s.note_cart('Change',dict(args,quantity=1),{'refusal':'unavailable'}if refused else {'ok':True})
        expected=before if refused else before+(-1 if remove else 1)
        assert s.schemas==schema
        tests=dict(direction=moves==[(i,remove)],fill=missing==(dict(args,quantity=before)if remove else args),
                   added=bool(add)and add[0].get(key,'').lower()=='add',dropped=bool(drop)and drop[0].get(key,'').lower()=='remove',
                   accepted=applied!=refused,count=s.cart_lines.get(i,0)==expected,permission=(s.checkout_permission=='prior')==refused)
        yield dict(schema=options,operation=op,before=before,key=key,refused=refused,tests=tests,expected=expected,
                   add=add,drop=drop,missing=missing,moves=moves,after=s.cart_lines,permission=s.checkout_permission)
def merchant(q,out):
    summary={};data={}
    for arm in ('base',movement(q),'dialogue','selected'):
        m=R['load'](q,arm)[0]
        rows=list(cart(m))
        contracts=[r for fn in ('price','dimensions','revisions','items','cart')for r in H[fn](m)]
        assert len(contracts)==1288
        stats={}
        for i,row in enumerate(rows):
            old=data.get('base',dict(rows=rows))['rows'][i]
            a,b=all(old['tests'].values()),all(row['tests'].values())
            g=('lower'if row['schema'][0].islower()else'upper')+('/reversed'if row['schema'][0].lower()=='remove'else'/first')
            r=stats.setdefault(g,Counter())
            r.update(n=1,correct=int(b),lost=int(a and not b),gain=int(b and not a))
            r.update('wrong_'+k for k,v in row['tests'].items()if not v)
        for t in contracts:
            r=stats.setdefault(t['group'],Counter())
            r.update(n=1,correct=int(t['baseline']==t['expected']))
        if arm!='base':
            for old,t in zip(data['base']['boundaries'],contracts):
                if old!=t:assert old['group']=='cart-delta' and old['baseline']!=old['expected']==t['baseline']
        data[arm]=dict(rows=rows,boundaries=contracts)
        summary[arm]=stats
        print(arm,stats['lower/reversed'],stats['upper/reversed'],flush=True)
    E['save'](out,'dispatch',data,dict(by=summary))
def entry(q,out):
    r=R['X']
    old=E['raw'](T['B']/'resource-Codex.json.xz')
    rows={};summary={}
    for arm in ('base','dialogue',movement(q),'selected'):
        pair=R['load'](q,arm)
        for title in ('challenge','episodes'):
            key=arm+'/'+title
            data=rows[key]={}
            totals=summary[key]=Counter()
            for k,c in old[title]['inputs'].items():
                a=old[title]['rows']['selected'][k]
                t=json.loads(E['pack'](r['run'](pair,c,arm)))
                if a!=t:data[k]=t
                assert arm!='base'or t==a
                totals.update(n=1,changed=int(t!=a),correct=int(not t['errors']),lost=int(not a['errors']and bool(t['errors'])),
                         new=int(bool(set(t['errors'])-set(a['errors']))),steps=len(t['actions']),contacts=len(t['messages']),
                         extra=int(len(t['prompts'])>len(a['prompts'])),requests=len(t['prompts']),faults=len(t['faults']))
            print(key,totals,flush=True)
    E['save'](out,'entry',rows,dict(by=summary))
def follow(pair,c,arm):
    m=pair[0]
    targets='agent_main __init__ read_tools read_request read_items read_process keep_messages request_scope absorb first_moves ready_to_ask interview plan_lanes next_ask send note_reply record_spending finish_ask run work turns answer_turn run_calls call_reply cart_moves whole_removal carry_out act note_cart observe gate code_gate approval_hold approval_context check_cart purchase_hold spending_hold payable_amount checkout_observed order_proven finish bare_finish end_episode'.split()
    attrs='msg_limit msg_used gate_msgs reserve held step cost calls loop_calls cart_at cart_seen_at rows_rev mandate pay_term copy_left cart_pause cancelled_order checkout_permission checkout_pending pending_write checkout_quote_pending order_events cart_lines finished'.split()
    observations=[];seen=Counter()
    def trace(f,event,val):
        if event not in ('call','return')or f.f_globals is not m.agent_main.__globals__:return
        n=f.f_code.co_name
        if n not in targets:return
        s=f.f_locals.get('self')
        if n=='__init__'and not isinstance(s,m.Loom):return
        fields=vars(s)if hasattr(s,'__dict__')else{}
        seen[n]+=int(event=='call')
        observations.append([event,n,f.f_lineno,{k:repr(fields[k])[:180] for k in attrs if k in fields}])
    sys.setprofile(trace)
    try:out=R['X']['run'](pair,c,arm)
    finally:sys.setprofile(None)
    assert seen['agent_main']==seen['run']==seen['end_episode']==1 and seen['act']
    return dict(flow=observations,seen=seen,obs=out)
def witness(q,out):
    old=E['raw'](T['B']/'resource-Codex.json.xz')
    data={}
    for title in ('challenge','episodes'):
        cases=old[title]['inputs']
        def first(pred):return next(k for k,c in cases.items()if pred(c))
        keys=([first(lambda c:c['positive'] and not c['scheduled']),first(lambda c:c['answer']=='Not yet.' and not c['scheduled'])]if title=='challenge'else
             [first(lambda c:c['fact']=='plastic' and c['count']==1),first(lambda c:c['count']==2 and c['fact']=='steel')])
        for k in keys:
            v=follow(R['load'](q,'base'),cases[k],'base')
            assert json.loads(E['pack'](v['obs']))==old[title]['rows']['selected'][k]
            data[title+'/'+k]=v
    E['save'](out,'entry-flow',data,dict(calls={k:v['seen'] for k,v in data.items()}))
if __name__=='__main__':globals()[sys.argv[3]](*map(Path,sys.argv[1:3]))
