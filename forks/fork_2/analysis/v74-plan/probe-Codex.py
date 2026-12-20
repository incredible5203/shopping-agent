"""Exercise the existing quote reader, dialogue and veto functions on independent labels and signed contrasts."""
import sys,json,runpy,copy
from pathlib import Path
C=runpy.run_path(str(Path(__file__).with_name('pack-Codex.py')))
h=C['h']
family=[('rug','weave','flat'),('film','finish','matte'),('notebook','cover material','cork'),('skirt','colour','dark blue'),('lamp','mount','wall'),('clamp','jaw type','parallel')]
def cases(e):
    sku='p-034a3dcbe971'
    e.id_key='id'
    e.price_key='amount'
    for i,(name,prop,value) in enumerate(family):
        for count in (1,3):
            px=37+19*i
            for style in ('must be','needs to be','should be','is'):
                question=f'What {prop} would you like for the {name}?'
                reply=f'My {prop} {style} {value}.'
                for kind in ('valid','renamed','wrong count','wrong line','wrong bill','reprice','missing price','duplicate',
                             'conflicting count','unknown count','wrong payer','decline','event','pending','duty','stale',
                             'negation','correction','seller echo','example','other property','missing fact','sparse','second attribute',
                             'write','incomplete','unpaid fee','strings','failed','no units','mixed unit','ordinary'):
                    row={'id':sku,'item_count':count,'amount':px}
                    body={'cart':[row],'cart_total':px*count}
                    held={sku:count}
                    spoken=reply
                    e.rows[sku]={'id':sku,'amount':px}
                    e.full[sku]=dict(e.rows[sku],attributes={prop:value,'condition':'new'})
                    e.items[0].name=name
                    e.items[0].told=[f'{prop}: {value}']
                    e.pending_write=kind=='pending'
                    e.order_events=[1] if kind=='event' else []
                    e.process=[{'step':'Ask me first','when':'order','messages':1}] if kind=='duty' else []
                    if kind=='renamed':row['line_count']=row.pop('item_count')
                    if kind=='wrong count':row['item_count']+=1
                    if kind=='wrong line':row['id']='p-111111111111'
                    if kind=='wrong bill':body['cart_total']+=2
                    if kind=='reprice':row['amount']+=2;body['cart_total']+=2*count
                    if kind=='missing price':del row['amount']
                    if kind=='duplicate':body['cart'].append(dict(row))
                    if kind=='conflicting count':row['qty']=count+1
                    if kind=='unknown count':row['discount_count']=row.pop('item_count')
                    if kind=='wrong payer':spoken='I will pay myself.'
                    if kind=='decline':spoken='I would rather not.'
                    if kind=='stale':e.rows[sku]['amount']+=1
                    if kind=='negation':spoken=f'My {prop} must not be {value}.'
                    if kind=='correction':spoken+=f' Actually, no {value}.'
                    if kind=='seller echo':spoken='The seller wrote '+reply
                    if kind=='example':spoken=f'Example: {reply}'
                    if kind=='other property':spoken=f'The pattern must be {value}.'
                    if kind=='missing fact':e.full[sku]['attributes']={}
                    if kind=='sparse':e.full[sku]['attributes']={prop:value}
                    if kind=='second attribute':e.items[0].told.append('size: large')
                    if kind=='incomplete':del body['cart_total']
                    if kind=='unpaid fee':body['shipping_fee']=2
                    if kind=='strings':row['item_count']=str(count)
                    if kind=='failed':body['success']=False
                    if kind=='no units':del row['item_count']
                    if kind=='mixed unit':row['currency']='EUR';body['currency']='USD'
                    if kind=='ordinary':row['unit_price']=row.pop('amount')
                    e.shopper_words=[spoken]
                    result=e.quote_lines(e.role('cart_view'),body,held,kind=='write')
                    yield '/'.join(map(str,(name,count,style,kind))),result and list(result[1])
def check(arm):
    C['use'](arm)
    m=h.load()
    ep=h.run('R59-03-tight-messages',mod=m)['_ep']
    data=dict(cases(ep))
    assert len(data)==6*2*4*32
    alt=h.run('R58-10-approval-control',mod=m)['_ep']
    veto={reply:bool(alt.reply_holds(reply))for reply in ("I would rather not.","I'd prefer not.","I will pay myself.","Yes.","I approve.","Not now.","Don't pay.","No, thanks.","That's clear, thank you.","Sorry, please ask one thing at a time.")}
    asked={q:bool(alt.order_question(q))for q in ('May I go ahead?','The basket total is 4290 US cents. May I go ahead?','May I go ahead with the order?','Should I proceed with this order?','May I go ahead with the search?')}
    heard=[]
    for a,b in [('color: grey','colour: grey'),('width: at most 1 m','width: at most 100 cm'),('length: under 1 m','length: at most 1 m'),('color: red','color: red')]:
        alt.items[0].told=[]
        for fact in (a,b):alt.take_heard({'needs':[{'item':1,'need':fact}]},[])
        heard.append(alt.items[0].told)
    return dict(results=data,asked=asked,veto=veto,heard=heard,
                reversed_connector=m._near_holds('usb c to usb c','usb a to usb c'))
if __name__=='__main__':
    report={a:check(a)for a in sys.argv[2:]}
    print(json.dumps(report,sort_keys=True))
