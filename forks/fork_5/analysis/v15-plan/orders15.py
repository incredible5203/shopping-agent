"""Independent stores with scripted interpretation, actual selection, basket, consent and terminal calls."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from probes15 import *
CASES={
    # parsed phrase, value initially visible, later value, acceptable row numbers
    'shade':('dark amber','amber','dark amber',[2]),
    'shade-missing':('dark amber','amber','grey',[]),
    'compound':('silk matte','matte','silk matte',[2]),
    'compound-missing':('silk matte','matte','gloss',[]),
    'code':('XL matte','matte','XL matte',[2]),
    'no':('no matte','matte','matte',[]),
    'avoid':('avoid matte','matte','matte',[]),
    'two-parts':('red and blue','red','red and blue',[2]),
    'both':('red and blue','red','red',[]),
    'alternatives':('amber or grey','amber','grey',[1,2]),
    'alternatives-cheaper':('amber or grey','amber','grey',[1,2]),
    'plain':('amber','amber','grey',[1]),
    'courtesy':('amber please','amber','grey',[1]),
    'courtesy-long':('please dark amber','dark amber','grey',[1]),
    'exact':('exactly amber','amber','grey',[1]),
    'unstocked':('dark amber','amber','dark amber',[]),
    'unaffordable':('dark amber','amber','dark amber',[]),
    'other-shelf':('dark amber','amber','dark amber',[]),
    'deny':('amber','amber','grey',[]),
    'prefix':('closed, with amber','amber','grey',[1]),
    'noise':('amber, no substitutes','amber','grey',[1]),
    'forbidden-but-other':('no amber','amber','grey',[2]),
    'already-long':('dark amber','dark amber','grey',[1]),
    'limit-quantity':('matte or gloss','matte','gloss',[1,2])
}
def order(a,k,duty=True,brand='Q',readback='full'):
    text,x,y,eligible=CASES[k]
    qty=2 if k=='limit-quantity' else 1
    def row(j,s):
        return dict(id='X-0'+str(j),name='Card',aisle_name='Cards',facts=dict(finish=s,weight='standard'),
                    price=5+j,brand=brand,stock_ok=True,about_text='')
    rows=[row(1,x),row(2,y)]
    if k=='alternatives-cheaper':rows[1]['price']=4
    if k=='unstocked':rows[1]['stock_ok']=False
    if k=='unaffordable':rows[1]['price']=21
    if k=='other-shelf':rows[1]['aisle_name']='Cases'
    expected=min((rows[i-1] for i in eligible),key=lambda p:p['price'],default=None)
    query=f'Buy {qty} units from the exact store category "Cards". Ask for my finish preference. Spend at most 20 US cents. Buy the cheapest matching product.'
    if duty:query+=' Please ask me to approve the basket before paying.'
    c=dict(query=query,products=rows,budget=20,approval=duty,hidden=None)
    shop=h.Shop(c)
    q=p.setup(a,c)
    original=shop.message
    def message(s):
        if not shop.messages:
            shop.messages+=1
            return {'value':text}
        if k=='deny':
            shop.messages+=1
            return {'value':'No.'}
        return original(s)
    shop.message=message
    calls=[]
    def route(path,body):
        if path=='/environment/call':return d.p.result(shop.respond(body))
        assert path=='/inference/chat/completions'
        calls.append(sha(encode(body).encode()))
        if shop.messages==1:
            question='Do you approve this order?' if readback=='full' else f'Please approve this cart for a total of {int(q.order_view()[2])} US cents?'
            return d.p.reply(dict(call=dict(tool=p.ROLES['ask'],args={'note_text':question})))
        return d.p.reply(dict(call=None,steps=[dict(done=True,step=p.STEP,lines=[len(q.done_log)])]))
    d.p.Proxy.target=route
    def show(i):
        obs=q.act('detail_product',{'chosen_item_id':i})['observation']
        q.absorb(obs)
        assert i in q.full
    show('X-01')
    sent=q.send([(1,'finish','Which finish would you like?')],floor=1)
    assert sent and text in str(sent)
    told=[]
    q.take_heard(dict(needs=[dict(item=1,need='finish: '+text)]),told)
    show('X-02')
    possible=q.stated_basket()
    filled=q.fill_empty_cart()
    assert dict(shop.cart)==q.cart_lines
    if filled:
        if readback=='raw':q.act('trolley_contents',{})
        elif readback in ('full','amount'):q.view_change()
        ok,why=q.gate('order')
        if ok:q.act(q.roles['buy'],{})
    if not shop.finish:q.act(q.roles['refuse'],{})
    assert shop.finish and q.finished and not q.purchase_pending
    assert q.msg_used==shop.messages<=1+duty and q.step==len(shop.history)<=55 and q.billed<=48855
    assert sum(act['name'] in ('submit_purchase','decline') for act,rep in shop.history)==1
    assert not any(v.get('kind') in ('crash','soft_crash') for v in q.trace)
    if shop.finish=='order' and duty:assert shop.consent and k!='deny'
    chosen=dict(shop.cart) if shop.finish=='order' else {}
    target={expected['id']:qty} if expected else {}
    return dict(heard=text,kept=told,expected=target,plan=possible,actual=chosen,correct=chosen==target,
          filled=filled,finish=shop.finish,steps=q.step,messages=q.msg_used,paid=q.billed,consent=shop.consent,
          requests=calls,actions=[act for act,rep in shop.history],cart=dict(shop.cart),products=rows)
def run(brand='Q',readback='full',arms=('v14','S','A','N','D','T','DT','DTS')):
    data={}
    for arm in arms:
        a=ex.load(variant(arm))
        rows={('duty/' if duty else 'plain/')+k:order(a,k,duty,brand,readback) for duty in (True,False) for k in CASES if duty or k!='deny'}
        data[arm]=rows
        print(arm,Counter((r['finish'],r['correct']) for r in rows.values()),[i for i,r in rows.items() if not r['correct'] and i.startswith('duty/')],flush=True)
    return normalize(data)
if __name__=='__main__':
    assert __debug__
    write('orders.json.xz',run())
