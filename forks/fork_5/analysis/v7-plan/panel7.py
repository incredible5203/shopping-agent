"""Fresh offline decision runs with live reads and real mutation bookkeeping."""
import json,re,sys
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common7 import o,p,h,d,m,prior
import trial7 as t

def run(a,c,ids,kind,mode='follow',debug=False):
    shop=h.Shop(c)
    q=p.setup(a,c)
    prompts,edits,advice=[],[],[]
    def route(path,body):
        if path=='/environment/call':return d.p.result(shop.respond(body))
        assert path=='/inference/chat/completions' and 'STEPS DUE NOW:' in d.stores.system(body)
        prompts.append(d.dump_request(body))
        if len(prompts)==1:
            text=f'Please approve this cart for a total of {int(q.order_view()[2])} US cents?'
            return d.p.reply(dict(call=dict(tool=p.ROLES['ask'],args={'note_text':text})))
        return d.p.reply(dict(call=None,steps=[dict(done=True,step=p.STEP,lines=[len(q.done_log)])]))
    d.p.Proxy.target=route
    def read(name,args):
        obj=q.act(name,args)['observation']
        q.absorb(obj)
        return obj
    if mode=='limited':
        for ident in ids:read('detail_product',{'chosen_item_id':ident})
    else:
        menu=[]
        args={'free_search_for':''}
        while True:
            result=read('find_goods',args)
            menu.extend(r['id'] for r in result['listings_set'])
            if not result.get('further'):break
            args={'free_search_for':'','token_token':result['further']}
        assert len(set(menu))==len(menu)==len(c['products'])
        for i in range(0,len(menu),4):
            read('contrast_products',{'chosen_listings':menu[i:i+4]})
    ask=re.search(r'Ask me which "([^"]+)"',q.request)
    if ask:q.send([(1,'','Which '+ask[1]+' do you require?')],floor=1)
    def edit(ident,n):
        args=dict(verb_type='plus',article=ident,count_needed=n)
        job=a._Pending(q.roles['cart'],args,{})
        job.mark=q.call_mark(job.name,args)
        before=q.step
        note=q.carry_out(job)
        if q.step>before:
            assert q.step==before+1 and shop.history[-1][0]['args']==args
            edits.append(ident)
            return
        assert note.startswith(('No step used. Named details conflict.','No step used. Named details unverified.'))
        candidate=json.loads(note.split(' Inspect ',1)[1]) if ' Inspect ' in note else ''
        advice.append(candidate)
        return candidate
    for item,ident in zip(q.items,ids,strict=True):
        candidate=edit(ident,item.qty)
        if candidate:
            assert candidate in q.rows and candidate!=ident
            assert edit(ident if mode=='ignore' else candidate,item.qty) is None
    assert dict(shop.cart)==q.cart_lines
    before=q.basket_issue(q.order_view())
    ok,reason=q.gate('order')
    if ok:
        q.act(q.roles['buy'],{})
        reason=q.dispatch_hold
    if not shop.finish:q.act(q.roles['refuse'],{})
    assert shop.finish and q.finished and not q.purchase_pending
    assert q.msg_used==shop.messages<=3 and q.step==len(shop.history)<=55
    assert q.billed<=48855 and not any(v.get('kind') in ('crash','soft_crash') for v in q.trace)
    assert sum(a['name'] in ('submit_purchase','decline') for a,_ in shop.history)==1
    assert all(abs(n)==n>0 for n in shop.cart.values())
    cost=sum(shop.by_id[i]['price']*n for i,n in shop.cart.items())
    if debug:print(q.request,q.field_terms,q.order_view(),advice,shop.history[-1],reason,q.trace[-2:])
    return dict(task=c['task'],wording=c['wording'],mode=c['mode'],proposal=kind,driver=mode,
                original=' '.join(ids),hints=len(advice),suggested=' '.join(advice),edits=' '.join(edits),
                cart=json.dumps(dict(shop.cart),separators=(',',':')),cost=cost,limit=q.budget,
                before=before,result=shop.verdict(),finish=shop.finish,reason=reason if shop.finish!='order' else '',
                asked=int(shop.asked),consent=int(shop.consent),messages=shop.messages,steps=q.step,calls=len(prompts),
                paid=q.billed,reads=sum(k['name']=='trolley_contents' for k,_ in shop.history),
                actions=' '.join(k['name'] for k,_ in shop.history),requests=' '.join(prompts),
                wire=prior.digest(shop.history))

def group(rows):
    return dict(n=len(rows),verdicts=dict(Counter(r['result'] for r in rows)),
                peak=max(r['paid'] for r in rows),max_steps=max(r['steps'] for r in rows),
                **{k:sum(r[k] for r in rows) for k in ('calls','messages','paid','steps','reads','hints','asked','consent')})

def sample(flags):
    agents={name:d.load(t.trial(name)) for name in flags}
    rows=[]
    for c in p.panel.schedule():
        for kind,ids in m.proposed(c):
            for name,a in agents.items():
                for driver in (['follow','limited','ignore'] if name in ('WHJR',t.FINAL) and kind=='conflict' else ['follow']):
                    r=run(a,c,ids,kind,driver)
                    rows.append(dict(arm=name or 'v6',**r))
    return rows

if __name__=='__main__':
    assert __debug__
    for flags in sys.argv[1:]:
        data=sample(['' if flags=='v6' else flags])
        print(flags,group(data),flush=True)
        (o.HERE/('part-'+flags+'.csv')).write_text(p.csv_text(data))
