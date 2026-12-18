"""Fresh offline decision runs with live reads and real mutation bookkeeping."""
import json,re,sys
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base9 import o,p,h,d,m,prior,records
import trial9 as t

def run(a,c,ids,kind,mode='price',debug=False):
    shop=h.Shop(c)
    q=p.setup(a,c)
    prompts,edits,advice,offers,hearing=[],[],[],[],[]
    if mode in ('price','ignore','prefix','resume','gap','lost','good','history'):
        for item,entry in zip(q.items,q.brief['items'],strict=True):
            terms=[k+': '+v for (s,k),v in q.field_terms.items() if s==item.shelf and v]
            item.musts=terms.copy()
            entry['musts']=terms.copy()
    def route(path,body):
        if path=='/environment/call':
            result=shop.respond(body)
            action=body['action']
            if mode in ('gap','lost','good') and action['name']=='put_quantity':
                obs=result['observation']
                obs['ok']=True
                if len(ids)>1 and action['args']['article']==ids[0] and mode!='good':
                    obs['stale']=True
                    if mode=='lost':
                        shop.cart.pop(ids[0])
            return d.p.result(result)
        assert path=='/inference/chat/completions'
        if 'STEPS DUE NOW:' not in d.stores.system(body):
            hearing.append(d.dump_request(body))
            return d.p.reply(dict(needs=[],free=[],crowded=[]))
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
            if mode in ('prefix','resume') or not result.get('further'):break
            args={'free_search_for':'','token_token':result['further']}
        if mode in ('prefix','resume'):menu=list(dict.fromkeys(menu+list(ids)))
        else:assert len(set(menu))==len(menu)==len(c['products'])
        for i in range(0,len(menu),4):
            read('contrast_products',{'chosen_listings':menu[i:i+4]})
    ask=re.search(r'Ask me which "([^"]+)"',q.request)
    if ask:q.send([(1,'','Which '+ask[1]+' do you require?')],floor=1)
    notices=[]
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
        assert note.startswith(('No step used. Lower observed price','No step used. Named details conflict.','No step used. Named details unverified.'))
        if 'More results remain.' in note:
            assert not notices and mode in ('prefix','resume') and result.get('further')
            notices.append(ident)
            if mode=='resume':
                page=result
                while page.get('further'):
                    page=read('find_goods',{'free_search_for':'','token_token':page['further']})
                    extra=[r['id'] for r in page['listings_set'] if r['id'] not in menu]
                    for j in range(0,len(extra),4):read('contrast_products',{'chosen_listings':extra[j:j+4]})
                assert len(q.rows)==len(c['products'])
            return edit(ident,n)
        candidate=json.loads(note.split(' Inspect ',1)[1]) if ' Inspect ' in note else ''
        if isinstance(candidate,list):
            assert len(candidate)==len(set(candidate))>=2
            assert len({shop.by_id[i]['price'] for i in candidate})==1
            offers.extend(candidate)
            candidate=candidate[-1 if mode=='last' else 0]
        else:
            offers.append(candidate)
        advice.append(candidate)
        return candidate
    for item,ident in zip(q.items,ids,strict=True):
        candidate=edit(ident,item.qty)
        if candidate:
            assert candidate in q.rows and candidate!=ident
            assert edit(ident if mode=='ignore' else candidate,item.qty) is None
    assert mode=='lost' or dict(shop.cart)==q.cart_lines
    bad=0
    for offer in offers:
        item=shop.by_id[offer]
        line=next(l for l in c['lines'] if l['category']==item['aisle_name'])
        bad+=int(not h.matches(item,line) or item['price']!=min(v['price'] for v in c['products'] if h.matches(v,line)))
    uncertain=q.cart_uncertain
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
                asked=int(shop.asked),consent=int(shop.consent),messages=shop.messages,steps=q.step,calls=len(prompts)+len(hearing),
                paid=q.billed,reads=sum(k['name']=='trolley_contents' for k,_ in shop.history),
                actions=' '.join(k['name'] for k,_ in shop.history),requests=' '.join(hearing+prompts),hearing=len(hearing),
                offered=' '.join(offers),contacts=json.dumps([act['args']['note_text'] for act,_ in shop.history if act['name']=='contact_customer'],ensure_ascii=False),
                notices=len(notices),wire=prior.digest(shop.history),bad=bad,uncertain=int(uncertain))

def groups():
    return dict(price=['v8','H','D','HD','K','R','KR','HDKR','P','V','PV',t.BEFORE,t.WIDE,t.UNGUARDED,t.GUARDED,t.FINAL,'J','HJ','PG','VG','PVWG','PVWU','Z'],
                ignore=['v8','P',t.BEFORE,t.WIDE,t.UNGUARDED,t.GUARDED,t.FINAL],prefix=['v8',t.BEFORE,'PW','VW','PVW',t.WIDE,t.UNGUARDED,t.GUARDED,t.FINAL],resume=['v8',t.BEFORE,'PW','VW','PVW',t.WIDE,t.UNGUARDED,t.GUARDED,t.FINAL],
                gap=['v8','K','R','KR',t.BEFORE,t.WIDE,t.UNGUARDED,t.GUARDED,t.FINAL],lost=['v8','K','R','KR',t.BEFORE,t.WIDE,t.UNGUARDED,t.GUARDED,t.FINAL],good=['v8',t.BEFORE,t.WIDE,t.UNGUARDED,t.GUARDED,t.FINAL],
                history=['v8',t.BEFORE,t.WIDE,t.UNGUARDED,t.GUARDED,t.FINAL])

def propose(c,driver):
    baseline=list(m.proposed(c))
    ids=baseline[0][1].copy()
    if driver=='history':yield from baseline;return
    if driver in ('gap','lost','good'):
        if len(ids)>1:yield 'multiple',ids
        return
    for i,line in enumerate(c['lines']):
        by_price=sorted((r['price'],r['id']) for r in c['products'] if h.matches(r,line))
        higher=[ident for price,ident in by_price if price>by_price[0][0]]
        if higher:
            ids[i]=higher[0]
            yield 'dearer',ids
            return
    if driver=='price':yield 'minimum',ids

def sample(driver,arm):
    a=d.load(t.trial('' if arm=='v8' else arm))
    data=[]
    for c in p.panel.schedule():
        for kind,ids in propose(c,driver):
            row=run(a,c,ids,kind,driver)
            data.append(dict(arm=arm,**row))
    return data

if __name__=='__main__':
    assert __debug__
    for tag in sys.argv[1:]:
        driver,arm=tag.split('-')
        data=sample(driver,arm)
        print(tag,len(data),dict(Counter(r['result'] for r in data)),sum(r['bad'] for r in data),flush=True)
        Path('/tmp/f5-v9-table-'+tag+'.csv').write_text(p.csv_text(data))
