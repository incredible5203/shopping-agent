"""Fixed role and cart projections. Each store experiment generates new actions and responses."""
import sys, re, json
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
import paid6 as p, trial6 as t
from paid6 import o,h,d,ROLES,STEP

def stop(q):
    return all(q.roles.get(r) in q.unassigned_end for r in ('buy','refuse'))

def project(a,c,trial):
    q=p.setup(a,c)
    checks=[]
    for shop,i,act,obs in p.replay(c,trial):
        name=act['name']
        if name in ('find_goods','detail_product','contrast_products'):
            q.absorb(q.unspelled(name,obs))
        if name=='contact_customer':
            if hasattr(q,'bind_field'):q.bind_field(obs,('order',''))
            if c['approval'] and obs.get('value','').startswith('Yes, I approve'):
                q.cart_lines=dict(shop.cart)
                text=act['args']['note_text']
                ask=q.consent_question(text)
                answer=q.affirmative(q.delivered_answer(obs,'order') or '')
                quote=q.quote_matches(text,False)
                possible=hasattr(q,'simple_permission') and q.simple_permission(text)
                checks.append(''.join(k for k,v in zip('qa$r',[ask,answer,quote,possible]) if v) or '-')
    q.cart_lines=dict(shop.cart)
    q.cart_at=q.env.step=i
    return q.basket_issue(q.order_view()) or 'clear',' '.join(checks)

def projections(agents,data):
    rows=[]
    for _,c,trial in data:
        row=dict(task=c['task'],wording=c['wording'],mode=c['mode'],verdict=trial['result']['verdict'])
        for name in ('v5','T','X'):
            for word in ('observed','plain'):
                for swap in (False,True):
                    row[name+'_'+word+('_swap' if swap else '')]=p.terminal(agents[name],c,word,swap)
        for name in ('v5','EZ','TEQA','TEFDQA',t.FINAL):
            result,flags=project(agents[name],c,trial) if c['wording']=='plain' else ('unseen','')
            row[name+'_basket']=result
            row[name+'_receipt']=flags
        rows.append(row)
    return rows

def proposed(c):
    # External test generator supplies positive and negative controls. The agent sees only
    # a visible brief and live observations, never the evaluator or its choice rule.
    groups=[[x for x in c['products'] if h.matches(x,l)] for l in c['lines']]
    correct=[min(g,key=lambda x:x['price'])['id'] for g in groups]
    yield 'eligible',correct
    for i,line in enumerate(c['lines']):
        other=[x for x in c['products'] if x['stock_ok'] and x['aisle_name']==line['category'] and not h.matches(x,line)]
        if other:
            changed=correct.copy()
            changed[i]=min(other,key=lambda x:x['price'])['id']
            yield 'conflict',changed
            break

def exercise(a,c,ids,swap=False,debug=False):
    shop=h.Shop(c)
    q=p.setup(a,c,swap)
    requests=[]
    def route(path,body):
        if path=='/environment/call':return d.p.result(shop.respond(body))
        assert path=='/inference/chat/completions' and 'STEPS DUE NOW:' in d.stores.system(body)
        requests.append(d.dump_request(body))
        if len(requests)==1:
            text=f'Please approve this cart for a total of {int(q.order_view()[2])} US cents?'
            return d.p.reply(dict(call=dict(tool=ROLES['ask'],args={'note_text':text})))
        return d.p.reply(dict(call=None,steps=[dict(done=True,step=STEP,lines=[len(q.done_log)])]))
    d.p.Proxy.target=route
    reason='stopped'
    if not stop(q):
        assert q.roles['buy']==ROLES['buy'] and q.roles['refuse']==ROLES['refuse']
        # Each product was handed to the decision stage as a proposal. Read it through the contract.
        for ident in ids:
            r=q.act('detail_product',{'chosen_item_id':ident})
            q.absorb(r['observation'])
        ask=re.search(r'Ask me which "([^"]+)"',q.request)
        if ask:q.send([(1,'','Which '+ask[1]+' do you require?')],floor=1)
        for item,ident in zip(q.items,ids,strict=True):
            r=q.act('put_quantity',dict(verb_type='plus',article=ident,count_needed=item.qty))
            assert r['observation']['qty']==item.qty
            q.cart_lines[ident]=r['observation']['qty']
            q.cart_at=q.step
        allowed,reason=q.gate('order')
        if allowed:
            q.act(q.roles['buy'],{})
            reason=q.dispatch_hold
        if not shop.finish:
            q.act(q.roles['refuse'],{})
        assert q.finished and shop.finish
    if debug:print(q.request,q.order_view(),q.process,q.trace[-6:],shop.history[-2:])
    assert q.msg_used==shop.messages<=3 and q.step==len(shop.history)<=55
    assert q.billed<=48855 and not any(v.get('kind') in ('crash','soft_crash') for v in q.trace)
    return dict(result=shop.verdict(),finish=shop.finish or 'none',reason=reason if not shop.finish=='order' else '',
                asked=int(shop.asked),consent=int(shop.consent),messages=shop.messages,steps=q.step,calls=len(requests),
                paid=q.billed,actions=' '.join(k['name'] for k,_ in shop.history),requests=' '.join(requests))

def arms():
    return {f or 'v5':d.load(t.trial(f)) for f in ('','T','X','EZ','EQA','TQA','TEQA','TEFDQA',t.FINAL)}

def study():
    data=list(p.trials())
    agents=arms()
    sources={k:o.sha(t.trial('' if k=='v5' else k).encode()) for k in agents}
    projected=projections(agents,data)
    print('projected',len(projected),file=sys.stderr,flush=True)
    results,summary=[],{}
    for name in ('v5','T','EQA','TQA','TEQA','TEFDQA',t.FINAL):
        group=[]
        for _,case,_ in data:
            for kind,ids in proposed(case):
                result=exercise(agents[name],case,ids)
                row=dict(task=case['task'],mode=case['mode'],wording=case['wording'],proposal=kind,arm=name,**result)
                group.append(row)
        summary[name]={}
        for label in ('all','eligible','conflict','plain','observed','approve','basket_ask','ask','specified','basket','decline'):
            subset=[r for r in group if label in ('all',r['proposal'],r['wording'],r['mode'])]
            summary[name][label]=dict(n=len(subset),verdicts=dict(Counter(r['result'] for r in subset)),
                peak=max(r['paid'] for r in subset),**{k:sum(r[k] for r in subset) for k in ('calls','messages','paid','steps','asked','consent')})
        print(name,summary[name]['all'],file=sys.stderr,flush=True)
        results.extend(group)
    return {'projection.csv':p.csv_text(projected),'branches.csv':p.csv_text(results),
            'branches.json':o.encode(dict(pins=p.pins(),sources=sources,groups=summary))}

if __name__=='__main__':
    assert __debug__
    for key,text in study().items():(o.HERE/key).write_text(text)
