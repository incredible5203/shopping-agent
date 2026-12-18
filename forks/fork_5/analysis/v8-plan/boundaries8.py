"""Independent aliases, repeated gates, old decisions and pagination controls."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base8 import *
import trial8 as t

QUOTES='clean same first last malformed subtotal stale-nested positive-nested pending-line'.split()
CONTROLS='empty open followed other-query other-tool unrelated negative repeated opening'.split()
PREVIOUS='provided different no-answer rejected'.split()
def quote(a,c,k):
    q=p.setup(a,c)
    shop=h.Shop(c)
    ident=list(m.proposed(c))[0][1][0]
    def route(url,body):
        assert url=='/environment/call'
        data=shop.respond(body)
        if body['action']['name']=='trolley_contents':
            obs=data['observation']
            line=obs['lines_lines'][0]
            price=line['price']
            if k=='first':obs['lines_lines'][0]=dict(unit_price=price+1,**line)
            if k=='last':line['unit_price']=price+1
            if k=='same':line['unit_price']=price
            if k=='malformed':obs['lines_lines'][0]=dict(unit_price='unknown',**line)
            if k=='subtotal':line['subtotal']=price*line['qty']
            if k=='pending-line':line['status']='out of stock'
            if k.endswith('-nested'):
                data['observation']={'checkout':dict(obs,available=k=='positive-nested')}
        return d.p.result(data)
    d.p.Proxy.target=route
    q.absorb(q.act('detail_product',{'chosen_item_id':ident})['observation'])
    for role,args in [('cart',dict(verb_type='plus',article=ident,count_needed=q.items[0].qty)),('cart_view',{})]:
        job=a._Pending(q.roles[role],args,{})
        job.mark=q.call_mark(job.name,args)
        q.carry_out(job)
    initial=q.order_view()[-1]
    gates=[q.gate('order') for _ in range(2)]
    issue=q.dispatch_issue(q.roles['buy'],{})
    q.act(q.roles['buy'],{})
    if not shop.finish:q.act(q.roles['refuse'],{})
    calls=[act['name'] for act,_ in shop.history]
    assert calls.count('trolley_contents')==1 and shop.messages==q.billed==0 and q.step<=q.max_steps
    assert sum(c in ('submit_purchase','decline') for c in calls)==1 and q.finished and not q.purchase_pending
    return dict(calls=calls,issues=initial,gates=gates,dispatch=issue,paid=q.billed,steps=q.step,messages=shop.messages,
                wire=prior.digest(shop.history),terminal=shop.finish)
def continuation(a,c,k):
    q=p.setup(a,c)
    args={'term':'shelf'}
    if k=='opening':q.view['opening']={'nextPageToken':'n1'}
    if k not in ('opening','empty'):
        q.note_read('browse',args,dict(listings=[{'id':'sample'}],next_cursor='n1' if k!='negative' else None))
    if k in ('followed','other-query','other-tool','unrelated','repeated'):
        tool='different' if k=='other-tool' else 'browse'
        after=dict(args)
        if k=='other-query':after['term']='else'
        after['note' if k=='unrelated' else 'cursor']='n1'
        q.note_read(tool,after,dict(listings=[{'id':'sample'}],next_cursor='n1' if k=='repeated' else None))
    return q.more_listings()
def run():
    case=next(c for c in p.panel.schedule() if c['mode']=='specified')
    rows={}
    for arm in ('','P','S','A','R','Q','F','C',t.FINAL):
        a=d.load(t.trial(arm))
        row={}
        if arm in ('','P','S',t.FINAL):row['quotes']={k:quote(a,case,k) for k in QUOTES}
        if arm in ('','A','R','S',t.FINAL):
            row['refused']={k:d.e.decision.unchanged(a,k) for k in ('same','more','partial','fee','stock','missing')}
        if arm in ('','Q','F',t.FINAL):
            row['previous']={k:x.preserve7.add.entry(a,k) for k in PREVIOUS}
        if 'C' in arm:row['pages']={k:continuation(a,case,k) for k in CONTROLS}
        rows[arm or 'v7']=row
    return d.e.normalized(rows)

if __name__=='__main__':
    assert __debug__
    print(o.encode(run()),end='')
