"""Independent dispatch sentinel and isolated buyer, role, write, receipt and quantity transitions."""
from pathlib import Path
import runpy,sys,json,lzma,hashlib
from collections import Counter
K=Path(__file__).resolve().parent
D=runpy.run_path(str(K.parent/'v112-plan/dispatch-Codex.py'))
M=D['M']
class Sent(Exception):pass
def dispatch(m,mode):
    text='Buy a vial'+(' and a case' if mode=='multi'else '')+'. Do not edit my cart.'
    if mode=='both':text+=' Do not pay.'
    if mode=='quote':text='Buy a vial. Print "Do not edit my cart" on it.'
    if mode=='payment':text='Buy a vial. Do not pay.'
    s=M['shop'](m,text)
    s.roles=dict(cart='change',buy='order',refuse='leave')
    if mode=='shared':s.roles['second']='change'
    s.items=[m.Item('vial','vials',1,[])]
    if mode=='multi':s.items.append(m.Item('case','cases',1,[]))
    if mode=='talk':s.shopper_words=['It is a gift.']
    if mode=='question':s.msg_used=1
    if mode=='later':s.order_events=['prior']
    if mode=='grant':s.held_grant=('prior',)
    if mode=='pending':s.pending_write=True
    if mode=='pause':s.cart_pause=True
    if mode=='cancel':s.cart_cancelled=True
    if mode=='lock':s.count_lock=True
    if mode=='scheduled':s.process=[dict(when='order',messages=1)]
    if mode=='touched':s.cart_touched=True;s.cart_at=3
    if mode=='stop':s.mandate='stop'
    qty={'remove':0,'increment':2,'negative':-1}.get(mode,1)
    args=dict(sku='v1',units=qty)
    if mode=='nested':args={'lines':[args,dict(sku='z1',units=1)]}
    def sink(*a):raise Sent
    s.env.call=sink
    result=dict(args=args,edit=s.opening_block(True),pay=s.opening_block(False))
    try:
        s.act('change',args);sent=False
    except Sent:sent=True
    return dict(result,dispatch=sent,hold=s.edit_hold,step=s.step)
def proof(m,mode):
    s=M['shop'](m,'Buy a vial. Do not edit my cart.')
    s.items=[m.Item('vial','vials',1,[])]
    s.id_key='item_id'
    s.roles=dict(cart='change',cart_view='read',buy='buy',refuse='leave')
    s.rows={'item-x':{'item_id':'item-x','price':123}}
    s.cart_lines={'item-x':1}
    s.cart_at=2;s.cart_seen_at=1 if mode=='stale'else 2
    line=dict(item_id='item-x',quantity=1,price=123)
    s.cart_view=v=dict(lines=[line],total=123)
    if mode=='duplicate':v['lines'].append(dict(line))
    if mode=='extra':v['lines'].append(dict(line,item_id='item-y'))
    if mode=='qty conflict':line['qty']=2
    if mode=='id conflict':line['sku']='other'
    if mode=='unknown qty':line.pop('quantity')
    if mode=='zero':line['quantity']=0
    if mode=='bool':line['quantity']=True
    if mode=='no price':del line['price']
    if mode=='no total':del v['total']
    if mode=='wrong total':v['total']=234
    if mode=='alias':v['contents']=v.pop('lines');line['units']=line.pop('quantity')
    if mode=='ambiguous':v['contents']=list(v['lines'])
    if mode=='error':v['error']='unavailable'
    if mode=='empty':v['lines']=[]
    if mode=='absent':s.cart_view=None
    reached=[]
    def reached_scope(lines):
        reached.append(dict(lines))
        raise Sent
    s.check_payment_scope=reached_scope
    lines=s.held_cart()
    quote=s.quote_lines('read',s.cart_view,lines,False)
    try:reason=s.purchase_hold()
    except Sent:reason=None
    return dict(raw=s.cart_view,current=s.current_view(),held=lines,quote=quote,first_scope=reached,reason=reason)
def main(q,out):
    tests='ordinary multi shared both quote payment talk question later grant pending pause cancel lock scheduled touched stop remove increment negative nested'.split()
    proofs='regular/duplicate/extra/qty conflict/id conflict/unknown qty/zero/bool/no price/no total/wrong total/alias/ambiguous/error/empty/absent/stale'.split('/')
    rows={}
    for arm in ('base','compact','stop','pause','read','bounded','check','selected'):
        m=M['load'](q,arm)
        row=rows[arm]=dict(dispatch={i:dispatch(m,i)for i in tests},proof={i:proof(m,i)for i in proofs},
             retained={i:D['step'](m,i) for i in ('wrong','revoked','no edit','no payment','neither','prior','scheduled','shared','dropped','kit','missing','recover','hidden','revised','zero','negative','two')})
        print(arm,'sent',[i for i,v in row['dispatch'].items()if v['dispatch']],'reached',[i for i,v in row['proof'].items()if v['first_scope']],flush=True)
    assert rows['base']==rows['compact']
    assert rows['selected']['dispatch']==rows['pause']['dispatch']
    assert rows['selected']['proof']==rows['check']['proof']
    (out/'boundary-Codex.json').write_text(json.dumps(rows,sort_keys=True,indent=1)+'\n')
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
