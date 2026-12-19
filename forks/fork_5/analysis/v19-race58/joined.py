from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial import *
from evaluate import put,transfer,SELECTED
import matrix5
CASES=['ready','stop','hold','withdraw','limit','dearer','amount','fee','partial','stale','unknown','incomplete','none',
       'unpriced','waived','included','charged','discount','missing','odd','no-problem','pending','old-credit','malformed']
REPLY={'stop':'Stop.','hold':'Please wait.','withdraw':'Do not place the order.',
       'limit':'My budget is now 20.','no-problem':'No problem.','missing':''}
ARMS=['v18','A','DM','RK','UHK','DMRCFUH','DMRCFUHKI','DMRCFUHKIJ','DMHKJL','RCFUHKI','RKJL','UHKJL','DMRCFUHKIJL','DMRCFUHKIW','DMRCFUHKIJLW',SELECTED]
def test(loom,lane,k):
    lines=[dict(catalog_pid='wood',qty_total=2,unit_price=7),dict(catalog_pid='brass',qty_total=1,unit_price=8)]
    view=dict(selection_items=deepcopy(lines),cart_amount_due=22)
    reader='basketRead'
    q=transfer.init(loom,lines,reader=reader,unit='USD-CENTS',world='C')
    q.budget=25
    q.tools[:]=[t for t in q.tools if t['function']['name'] not in ('orderSelection','passOrder')]
    if lane=='mode':
        names=['finishTask']*2
        q.tools.append(fresh.tool(names[0],'Choose pay to place the order or skip to leave without buying.',
                        {'intent':dict(type='string',enum=['skip','pay'])}))
        args=[dict(intent='pay'),dict(intent='skip')]
    else:
        names=['buyNow','declineOrder']
        for n,d in zip(names,['Purchase all items in the current basket. Ends the chat.',
                              'End the session without buying anything.']):
            q.tools.append(fresh.tool(n,d))
        args=[{},{}]
    for t in q.tools:
        fn=t['function']
        q.schemas[fn['name']]=fn['parameters']
        if fn['name']==reader:fn['description']='Read the basket.'
    q.roles.update(buy=names[0],refuse=names[1])
    q.brief.update(roles=q.roles.copy(),buy_args=args[0],refuse_args=args[1])
    q.split_ends(q.brief)
    bindings=[q.ending_args(job) for job in ['buy','refuse']]
    if None in bindings:return dict(ready=False,sent=[],pay='unresolved',args=bindings)
    for row in lines:
        ident,n=row['catalog_pid'],row['qty_total']
        q.env.step+=1
        q.note_cart('holdItem',dict(listingId=ident,stepType='place',unitsNeeded=n),dict(catalog_pid=ident,qty_total=n))
    if k=='dearer':view['cart_amount_due']=26
    if k=='amount':view['selection_items'][0]['qty_total']=3
    if k in ('partial','stale'):view[k]=True
    if k=='incomplete':view['selection_items'].pop()
    if k=='none':q.msg_limit=q.msg_used
    if k=='malformed':view['selection_items'][0]['unit_price']=8
    if k in ('unknown','fee','unpriced','waived','included','charged','discount','odd'):
        view.pop('cart_amount_due')
        view['subtotal_total']=22
        if k in ('odd','unpriced'):view['subtotal_total']=21
        if k=='unpriced':
            for row in view['selection_items']:row.pop('unit_price')
        if k=='fee':view.update(mandatory_fee=3)
        if k=='unknown':view.update(shipping_fee='pending')
        if k in ('waived','included'):view.update(shipping_fee=k)
        if k=='charged':view.update(mandatory_fee=3,cart_amount_due=25)
        if k=='discount':view.update(discount=1,cart_amount_due=21)
    calls=[]
    def record(n,a,t):
        assert n==reader and not a and not t
        calls.append(n)
        q.env.step+=1
        return dict(observation=deepcopy(view),finished=False)
    q.env.call=record
    q.view_change()
    q.view_change()
    held=q.order_view()
    def attempt(q):
        if k=='old-credit':q.invalidate_terms(q.gate_key('order'))
        if k=='pending':q.purchase_pending=True
        sent=[]
        def intercept(n,a,t):
            assert n==names[0] and a==args[0] and t
            sent.append([n,a])
        q.env.call=intercept
        q.act(names[0],bindings[0])
        return 'dispatch' if sent else q.dispatch_hold
    with patch.object(transfer,'pay',attempt):notice=transfer.notify(q,REPLY.get(k,'Thank you.'))
    return dict(ready=True,view=held,reads=calls,step=q.env.step,args=bindings,**notice)
def run(arm):
    a=ex.load(variant(arm))
    sols={lane+'/'+k:test(a.Loom,lane,k) for k in CASES for lane in ['mode','pair']}
    return dict(joint=sols,updates=matrix5.revisions(a))
if __name__=='__main__':
    args=sys.argv[1:]
    record=args[:1]==['--record']
    if record:args=args[1:]
    for key in args or ARMS:
        data=run(key)
        put(key+'-joined',data,record)
        print(key,[k for k,v in data['joint'].items() if v['pay']=='dispatch'],flush=True)
