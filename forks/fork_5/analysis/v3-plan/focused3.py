"""Branch localization, known winners, negative alternatives, and v2 provenance."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from matrix3 import *

def catalog(a,name):
    q=p.initial(a,remaining=10)
    q.process.clear()
    q.items.append(type(q.items[0])('saucer','saucers',2,[]))
    q.cart_lines={p.ARTICLE:1,'S-82':2}
    q.rows['S-82']=dict(p.ROW,sku='S-82',category='saucers',title='Saucer',stock=3)
    q.seen_order.append('S-82')
    key=name if name in ('seller','brand','availability','vendor','unknown') else 'seller'
    for row in q.rows.values():
        row[key]='regular'
    if name=='conflict':
        q.rows['S-82']['shelf']='cups'
    if name=='missing':
        del q.rows['S-82']['category']
    if name=='crossed':
        q.cart_lines={p.ARTICLE:2,'S-82':1}
    if name=='short':
        q.rows['S-82']['stock']=1
    if name=='clash':
        q.rows['S-82']['category']='cups'
    if name=='same-shelf':
        q.rows['S-82']['category']='cups'
        q.items[1].shelf='cups'
    if name=='known-failure':
        q.verdicts[q.check_key(list(q.cart_lines))]=False
    q.rows_rev+=1
    key=q.category_key()
    owners=q.line_owners(list(q.cart_lines))
    issue=q.basket_issue(q.order_view())
    sent=[]
    def route(path,body):
        sent.append(body['action']['name'])
        return p.result(dict(step=body['step'],finished=True,observation={'ok':True}))
    p.Proxy.target=route
    q.act('pay',{})
    return dict(column=key,owners=owners,issue=issue,sent=sent)

def scheduling(a,name):
    q=p.initial(a,remaining=9)
    q.process=[]
    q.reserve=q.held=q.gate_msgs=q.msg_used=0
    q.msg_limit=2 if name=='two' else 1
    q.read_process(dict(process=[dict(step=END,when='end',messages=1)]))
    q.keep_messages()
    free=q.msgs_free()
    tail=q.tail()
    sent=[]
    def route(path,body):
        if path=='/environment/call':
            act=body['action']
            sent.append(act)
            return p.result(dict(step=body['step'],finished=act['name'] in ('pay','leave'),
                                 observation={'reply':'Red.'} if len(sent)==1 else {'delivered':True}))
        if not any('declining' in str(c) for c in sent):
            return p.reply(dict(call=dict(tool='contact',args={'message':'I am declining this order.'})))
        return p.reply(dict(call=None,steps=[dict(done=True,step=END,lines=[len(sent)])]))
    p.Proxy.target=route
    if free>0:
        q.send([(1,'color','Which color?')],floor=1)
    if name=='need':
        if sent and q.step>q.cart_at:
            q.act('pay',{})
    else:
        q.decline_now('leave')
    return dict(free=free,tail=tail,sent=sent,finished=q.finished,used=q.msg_used)

def proof(a,case):
    shop=World(a,'ask/ordinary')
    if case=='denied':
        shop.reply={'reply':'No.'}
    if case=='missing-item':
        shop.message='Do you approve the order of 1 lamp for 12 EUR?'
    if case=='metadata':
        shop.reply={'log':'Yes.'}
    if case=='note':
        shop.reply={'reply':'Yes.','changes':['Reduce my maximum to 9 EUR.']}
    if case=='value':
        shop.reply={'value':'Yes.'}
    if case=='list':
        shop.reply={'opaque':'Yes.','messages':['New maximum 7 EUR.']}
    count=[]
    def route(path,body):
        r=shop.route(path,body)
        if path=='/inference/chat/completions' and shop.models[-1][0]=='gate':
            count.append(True)
        return r
    p.Proxy.target=route
    trace=a.agent_main(shop.question)
    return dict(requests=len(shop.models),gate_calls=len(count),sent=shop.actions,
        covers=[t['covers'] for t in trace if t['kind']=='order_receipt'],terminal=shop.kind)

def alias(a,case):
    shop=World(a,'role/swapped-roles')
    if case=='only-buy':
        shop.view['tools'][3]['function']['description']='depart'
    if case=='only-decline':
        shop.view['tools'][2]['function']['description']='finish'
    if case=='no-signal':
        for t in shop.view['tools'][2:]:
            t['function']['description']=t['function']['name']
    if case=='good':
        shop.brief['roles'].update(buy='finish',refuse='depart')
    p.Proxy.target=shop.route
    log=a.agent_main(shop.question)
    assert not [x for x in log if x['kind']=='crash']
    return dict(actions=shop.actions,terminal=shop.kind,attempts=shop.outcomes,requests=len(shop.models))

def controls(a):
    rows={}
    for group,fn,labels in (
      ('catalog',catalog,'seller brand availability vendor unknown conflict missing crossed short clash same-shelf known-failure'),
      ('reserve',scheduling,'need decline two'),
      ('proof',proof,'plain denied missing-item metadata note value list'),
      ('inverted',alias,'both only-buy only-decline no-signal good')):
        for k in labels.split():
            rows[group+'/'+k]=fn(a,k)
    return rows

def route_trace(a,label):
    events=[]
    names=set('read_request split_ends keep_messages start_request dispatch_issue act call gate gate_step send say_once keep_receipt reply_pushes take_note prove_duties pause_order order_basket decline_now place_order bare_finish finish end_episode order_args ending_args note_cart'.split())
    def profile(f,event,arg):
        if f.f_code.co_filename!='<plan>' or event!='call' or f.f_code.co_name not in names:
            return
        loc=f.f_locals
        obj=loc.get('self')
        if not isinstance(obj,(a.Loom,a._EnvLane)):
            return
        entry=f.f_code.co_name
        stack=[]
        parent=f.f_back
        while parent and len(stack)<5:
            if parent.f_code.co_filename=='<plan>' and parent.f_code.co_name not in ('wrapped','wrapper','inner','wrapped_part'):
                stack.append(parent.f_code.co_name)
            parent=parent.f_back
        events.append([entry,loc.get('name') or loc.get('job') or loc.get('stage') or loc.get('kind'),
            obj.step,getattr(obj,'msg_used',None),getattr(obj,'calls',None),getattr(obj,'billed',None),
            getattr(obj,'purchase_pending',None),stack])
    sys.setprofile(profile)
    try:
        if '/' in label:
            row=run(a,label)
        else:
            row=episodes.episode(a,label)
    finally:
        sys.setprofile(None)
    assert any(event[0]=='split_ends' for event in events) and any(event[0]=='act' for event in events),label
    same=run(a,label) if '/' in label else episodes.episode(a,label)
    assert row==same,(label,row,same)
    return dict(events=events,outcome=row['outcome'])
def trace(a):
    cases='conflict pending roles-ambiguous roles-unverified roles-duplicate roles-opaque roles-unrelated ending-failed ending-missing ending-normal roles-false retry timeout charge-hot de repair-exact hot-with-note short-time role/alias-alternate role/swapped-roles ask/metadata ask/changed ask/save stock/offer-zero'.split()
    return {k:route_trace(a,k) for k in cases}
def regress(a):
    old=read('../v2/checks.json')
    out={}
    for key,fn in [('legacy',e.legacy),('planned_paths',e.probe_paths),('extra',stores.additional),('new_stores',stores.complete),('readers',stores.readers)]:
        actual=e.normalized(fn(a))
        assert actual==old[key]['result'],key
        out[key]=sha(encode(actual).encode())
    return out
if __name__=='__main__':
    a=load(variant(PICK))
    for k,v in controls(a).items():
        print(k,str(v)[:205])

def omissions(a,name):
    shop=World(a,'end/empty')
    if name=='why':
        shop.view['query']='Buy one jar only if it costs at most 5 EUR. Explain the reason. Tell me you are declining before you leave.'
    if name=='already-spoke':
        shop.view['query']='Buy one jar only if it costs at most 5 EUR. Never inform me. Tell me you are declining before you leave.'
    if name=='split':
        shop.view['query']='Buy one jar only if it costs at most 5 EUR. Tell me why you are declining before you leave.'
    if name=='turn':
        shop.reply={'delivered':True,'changes':['I can spend 20 now.']}
    if name=='typed':
        shop.reply={'ok':True}
    if name=='negative':
        shop.reply={'ok':True,'result':{'delivered':False}}
    if name=='wrapped':
        shop.reply={'result':{'reply':'Noted.'}}
    p.Proxy.target=shop.route
    log=a.agent_main(shop.question)
    assert not [r for r in log if r['kind']=='crash']
    return dict(actions=shop.actions,contacts=shop.contacts,outcome=shop.kind,requests=len(shop.models))

def basis(a,label):
    # Three observed argument vocabularies with new synthetic schemas, including reversed brief predictions.
    up,down=label.split('/')
    w=World(a,'role/reversed-enum')
    w.view['tools'][-1]['function']['parameters']['properties']['mode']['enum']=[down,up]
    w.positive=up
    w.brief.update(buy_args={'mode':down},refuse_args={'mode':up})
    p.Proxy.target=w.route
    log=a.agent_main(w.question)
    assert not [r for r in log if r['kind']=='crash']
    return dict(outcome=w.kind,actions=w.actions,steps=len(w.actions),requests=len(w.models))

def focused(a):
    rows=controls(a)
    for k in ('why','already-spoke','split','turn','typed','negative','wrapped'):
        rows['notice/'+k]=omissions(a,k)
    for k in ('order/no_order','order/abstain','buy/cancel'):
        rows['enum/'+k]=basis(a,k)
    return rows
