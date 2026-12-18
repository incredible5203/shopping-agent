"""Fresh offline decision runs with live reads and real mutation bookkeeping."""
import json,re,sys
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base8 import o,p,h,d,m,prior,records
import trial8 as t

def run(a,c,ids,kind,mode='follow',debug=False):
    shop=h.Shop(c)
    q=p.setup(a,c)
    prompts,edits,advice,offers,hearing=[],[],[],[],[]
    if mode in ('typed','interview','aligned','prefix','resume'):
        for item,entry in zip(q.items,q.brief['items'],strict=True):
            terms=[k+': '+v for (s,k),v in q.field_terms.items() if s==item.shelf and v]
            item.musts=terms.copy()
            entry['musts']=terms.copy()
    def route(path,body):
        if path=='/environment/call':return d.p.result(shop.respond(body))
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
    if ask and mode in ('interview','aligned'):
        own=next(i for i,item in enumerate(q.items,1) if (item.shelf,ask[1]) in q.field_questions)
        q.set_lanes({own:[ask[1]]} if mode=='aligned' else {1:['packaging']})
        q.ask_next([],floor=1)
    elif ask:q.send([(1,'','Which '+ask[1]+' do you require?')],floor=1)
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
        assert note.startswith(('No step used. Named details conflict.','No step used. Named details unverified.'))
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
    assert dict(shop.cart)==q.cart_lines
    for offer in offers:
        item=shop.by_id[offer]
        line=next(l for l in c['lines'] if l['category']==item['aisle_name'])
        assert h.matches(item,line)
        if mode not in ('prefix','resume') or notices:assert item['price']==min(v['price'] for v in c['products'] if h.matches(v,line))
    if len(offers)>1:assert len({shop.by_id[i]['price'] for i in offers})==1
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
                notices=len(notices),wire=prior.digest(shop.history))

def group(rows):
    return dict(n=len(rows),verdicts=dict(Counter(r['result'] for r in rows)),
                peak=max(r['paid'] for r in rows),max_steps=max(r['steps'] for r in rows),
                **{k:sum(r[k] for r in rows) for k in ('calls','messages','paid','steps','reads','hints','asked','consent')})

def configs():
    return dict(follow=['v7','E','T','ET',t.FINAL],
                typed=['v7','M','MET',t.FINAL],
                interview=['v7','S','A','P','SAP','B','SAPB','C','CN','M','E','T','Q','ME','MT','ET','MET','MQ','METQ',t.FINAL],
                aligned=['v7',t.FINAL],ignore=['v7',t.FINAL],limited=['v7',t.FINAL],last=[t.FINAL],prefix=['v7','C','CN',t.WIDE,t.WIDE+'D',t.LATE,t.FINAL],resume=['v7','C','CN',t.LATE,t.FINAL])

def sample(driver,arm):
    a=d.load(t.trial('' if arm=='v7' else arm))
    data=[]
    for c in p.panel.schedule():
        for kind,ids in m.proposed(c):
            if driver in ('ignore','limited','last') and kind!='conflict':continue
            r=run(a,c,ids,kind,driver)
            assert driver in ('prefix','resume') or r['result'] in ('correct_order','correct_decline','false_decline'),r
            data.append(dict(arm=arm,**r))
    return data

if __name__=='__main__':
    assert __debug__
    for tag in sys.argv[1:]:
        driver,arm=tag.split('-')
        data=sample(driver,arm)
        print(tag,group(data),flush=True)
        (o.HERE/('part-'+tag+'.csv')).write_text(p.csv_text(data))
