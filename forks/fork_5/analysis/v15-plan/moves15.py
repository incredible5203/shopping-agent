"""Vary only continuation identity and shelf state in fresh stores using the real search dispatcher."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from boundaries15 import *
def one(a,k,inspect=False):
    good=k not in ('equal-tail','label-only','known','no-space')
    rows=[dict(id=f'v-{i:06x}',name=f'Paper card number {i}',aisle_name='Writing Cards',brand='X',
               stock_ok=True,price=8,about_text='',facts=dict(finish='sand' if good and i==9 else 'red',weight='medium'))
          for i in range(1,17)]
    c=dict(query='Buy 1 unit from the exact store category "Writing Cards" with "finish" exactly "sand". Spend at most 20 US cents.',
           products=rows,budget=20,approval=False,hidden=None)
    shop=h.Shop(c)
    q=p.setup(a,c)
    q.items[0].musts=['finish: sand']
    tool='find_goods'
    q.shapes[tool]=dict(rows='listings_set',next='further',count='count_count',next_arg='token_token',price='price',stock='stock_ok')
    first='paper'
    second='card' if k.startswith('pair') or k in ('equal-tail','no-space') else ('PAPER' if k in ('term','label-only') else 'paper')
    old='Aa'
    new='aA' if k=='token' else old
    def search(args):
        word=args['free_search_for']
        cur=args.get('token_token')
        start=0 if not cur else 8 if good and word==second and cur==new else 4
        tail=new if k=='token' and start==4 else 'end'
        return dict(count_count=16,listings_set=rows[start:start+4],further=old if start==0 else tail)
    shop.search=search
    def route(path,body):
        assert path=='/environment/call',path
        return d.p.result(shop.respond(body))
    d.p.Proxy.target=route
    def visit(word,token=None):
        args={'free_search_for':word}
        if token:args['token_token']=token
        job=a._Pending(tool,args,{})
        replay=q.answer_known(job)
        if replay:return replay[:150]
        obs=q.act(tool,args)['observation']
        q.absorb(obs)
        q.tally_order(tool,obs)
        return ''
    visit(first)
    if second!=first:visit(second)
    visit(first,old)
    assert q.lists_by_id()
    if k=='no-space':q.max_steps=q.step+q.tail()+1
    before=q.step
    message=visit(second,new)
    used=q.step-before
    proposed=q.stated_basket()
    if inspect and proposed:
        for i in proposed:
            obs=q.act('detail_product',{'chosen_item_id':i})['observation']
            q.absorb(obs)
    if q.fill_empty_cart():
        q.view_change()
        ok,why=q.gate('order')
        if ok:q.act(q.roles['buy'],{})
    if not shop.finish:q.act(q.roles['refuse'],{})
    assert shop.finish and q.finished and q.step<=q.max_steps and q.billed==q.msg_used==0
    assert sum(act['name'] in ('submit_purchase','decline') for act,rep in shop.history)==1
    target={'v-000009':1} if good else {}
    bought=dict(shop.cart) if shop.finish=='order' else {}
    assert not bought or bought==target
    return dict(correct=bought==target,expected=target,paid=bought,reused=message,proposal=proposed,extra=used,
                steps=q.step,limit=q.max_steps,end=shop.finish,actions=[act for act,rep in shop.history])
def run(inspect=False):
    data={}
    for arm in ('v14','D','T','DT','BI',FINAL):
        a=ex.load(variant(arm))
        rows={k:one(a,k,inspect) for k in ('token','term','pair-new','equal-tail','label-only','known','no-space')}
        print(arm,[(k,r['correct'],r['extra']) for k,r in rows.items()],flush=True)
        data[arm]=rows
    return normalize(data)
if __name__=='__main__':
    assert __debug__
    write('moves.json.xz',run())
    write('inspected.json.xz',run(True))
