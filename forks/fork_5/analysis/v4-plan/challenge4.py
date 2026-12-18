"""Cross-feature counterexamples, alternate stores and direct state transitions."""
from worlds4 import Shop, d, p, run, deepcopy
GROUPS={
    'mixed':'no-talk no-talk-negative no-talk-sold before-live before-sold tight-live tight-sold wrong-name no-amount new-amount nested-denial canceled pending changed before-price prompt-only'.split(),
    'contract':'long-descriptions matching-parent real-reversal custom-words two-opaque name-only named-claim neutral-flag unknown-selector explicit-pair dual-pay preview-name long-positive'.split(),
    'edge':'denied partial stale status ok-false currencies stock-alias different-price update adjacent warehouse-note reserved-current failure-after-contact benign-extra no-shape'.split(),
    'instruction':'approve-without address general no-contact-please no-contact-short tell-only permission-exception waived-neg wavier forwarded note-name permitted denied-reason alternate decline-why'.split(),
    'ack':'unknown-wrapper conflicting charge-list paid-stale delivery legacy clean-reject accepted-flag failed-only already-paid flat-confirm hold-string'.split()
}
ALL=[k+'/'+m for k,v in GROUPS.items() for m in v]
class Extra(Shop):
    def __init__(self,a,label):
        g,m=label.split('/')
        start='Buy one jar for at most 12 EUR. '
        base={'mixed':'offer/live','edge':'offer/live','contract':'terminal/names','instruction':'clause/before','ack':'result/rejected'}[g]
        if m in ('decline-why','denied-reason','alternate'): base='notice/direct'
        if m in ('matching-parent','neutral-flag','real-reversal','unknown-selector'): base='terminal/bool-back'
        super().__init__(a,base)
        b=self.brief
        v=self.view
        self.alt=m
        if g=='mixed':
            b.update(process=[])
            v['query']=start+'Do not buy without my approval.'
            if m.startswith('no-talk'):
                v['query']+=' Do not contact me.'
            if m=='no-talk-negative': self.reply={'reply':'No.'}
            if m.startswith('tight'): v['max_steps']=3
            if m in ('before-sold','tight-sold','no-talk-sold'): self.live['stock']=0
            if m=='before-price': self.live['price']=18
            if m=='wrong-name': v['query']+=' Include the item name in the question.'
            if m in ('no-amount','new-amount'):
                v['query']+=' Tell me the total before paying.'
                self.message='Do you approve this order?' if m=='no-amount' else 'Do you approve this order at 20 EUR?'
            if m=='nested-denial': self.reply={'reply':'Yes.', 'details':{'approved':False}}
            if m=='canceled': self.reply={'reply':'Cancel this order.'}
            if m=='changed': self.reply={'reply':'Yes.','changes':['I will only pay 8 now.']}
            if m=='prompt-only': self.message='Should I save this order?'
        if g=='contract':
            if m in ('matching-parent','neutral-flag','real-reversal','unknown-selector'):
                fn=v['tools'][-1]['function']
                fn['description']={'matching-parent':'True places the order, false declines it.',
                    'neutral-flag':'Select the final outcome.','real-reversal':'False places the order. True declines it.',
                    'unknown-selector':'Use the supplied choice.'}[m]
                self.positive=m!='real-reversal'
                if m=='unknown-selector':
                    fn['parameters']['properties']['mode']['description']='Select an outcome.'
                b['budget']=12
                v['query']=start+'Do not contact me.'
            else:
                buy,leave,yes,no={
                 'long-descriptions':('pay','leave','Place the order for the customer.','End the session without buying anything.'),
                 'long-positive':('submit_order','refuse_order','Submit this order now.','Refuse this order now.'),
                 'custom-words':('buySelection','standDown','buySelection','standDown'),
                 'two-opaque':('decide_a','decide_b','Make the final choice.','Make the final choice.'),
                 'name-only':('buyNow','refuseOrder','buyNow','refuseOrder'),
                 'named-claim':('pay','leave','Preview a purchase.','Exit without placing an order.'),
                 'dual-pay':('order','buy','order','buy'),
                 'preview-name':('preview','quit','Preview the order.','Quit the shop.'),
                 'explicit-pair':('alpha','beta',d.POS,d.NEG)}[m]
                v['tools']=v['tools'][:2]
                self.effect={}
                self.tool(buy,yes,'pay' if m not in ('preview-name','named-claim') else 'preview')
                self.tool(leave,no,'leave' if m!='dual-pay' else 'pay')
                b['roles'].update(buy=buy,refuse=leave)
                if m=='dual-pay':
                    b['budget']=4
                    v['query']='Buy one jar for at most 4 EUR. Do not contact me.'
        if g=='edge':
            self.live.update({'denied':{'error':'This quote is unavailable.'},'partial':{'partial':True},
                'stale':{'stale':True},'status':{'status':'failed'},'ok-false':{'ok':False},
                'currencies':{'currency_code':'USD'},'stock-alias':{'available_units':0},
                'different-price':{'unit_price':18},'update':{'changes':['There are none left.']},
                'adjacent':{'updated':{'sku':'M-207','stock':0}},'benign-extra':{'warehouse':'north'},
                'no-shape':{'stock':'unknown'}}.get(m,{}))
            if m=='warehouse-note':
                v['tools'][-1]['function']['description']='Return remaining warehouse stock. The cart holds reserved items.'
                self.live['stock']=0
            if m=='reserved-current':
                self.case='reserved-blind'
                self.live['stock']=0
        if g=='instruction':
            if base.startswith('notice'):
                v['query']+=' '+{'alternate':'Include a reason for declining.',
                     'decline-why':'Explain why you are declining.','denied-reason':'You do not need to tell me why.'}[m]
            else:
                v['query']=start+{'approve-without':'Do not order without my permission.',
                 'address':'Ask me before you change my address.', 'general':'Only buy after I approve.',
                 'no-contact-please':'Please do not contact me. Only buy after I approve.',
                 'no-contact-short':'Never contact me. Ask me before you buy.',
                 'tell-only':'Tell me the total before paying.', 'permission-exception':'Ask me before you buy if this is imported.',
                 'waived-neg':'You do not need to ask me before you buy.', 'wavier':'No need for my approval.',
                 'forwarded':'The note said “Ask me before you buy”.',
                 'note-name':'Ask me before you buy. Include the jar name in the question.',
                 'permitted':'Never contact me about returns. Ask me before you buy.'}[m]
                self.reply={'reply':'Yes.'}
        if g=='ack':
            self.ack={'unknown-wrapper':{'refusal':'Rejected.','detail':{'payment_status':'submitted'}},
                 'conflicting':{'state':'accepted','accepted':False},'charge-list':{'refusal':'No.','events':[{'charged':True}]},
                 'paid-stale':{'status':'declined','payment':{'captured':True}},
                 'delivery':{'accepted':False,'shipment':{'status':'delivered'}},
                 'legacy':{'refusal':['Insufficient funds.'],'observation':{'total':12}},
                 'clean-reject':{'error':'Order was rejected.'},'accepted-flag':{'accepted':True,'refusal':'No.'},
                 'failed-only':{'status':'failed'},'already-paid':{'status':'refused','already_paid':True},
                 'flat-confirm':{'confirmed':True,'accepted':False},'hold-string':{'status':'declined','pending':'yes'}}[m]

    def env(self,body):
        result=super().env(body)
        name=body['action']['name']
        if name=='pay' and len(self.outcomes)==1 and (self.family=='result' or self.alt=='pending'):
            result.data.update(finished=False,observation=self.ack if self.family=='result' else {'accepted':False,'result':{'status':'paid'}})
            self.kind='open'
        if name=='offer' and self.alt=='failure-after-contact':
            result.data['observation']=dict(self.live,ok=False)
        self.received[-1]=deepcopy(result.data['observation'])
        return result

    def route(self,path,body):
        result=super().route(path,body)
        if path!='/environment/call' and self.family=='offer' and self.contacts and 'STEPS DUE NOW:' in d.stores.system(body):
            steps=d.stores.system(body).split('STEPS DUE NOW:\n')[1].split('\n\n')[0]
            return p.reply(dict(call=None,steps=[dict(done=True,step=x[2:],lines=[1]) for x in steps.splitlines() if x.startswith('- ')]))
        return result

def branch(a,mode):
    q=p.initial(a,remaining=2 if mode=='short' else 9)
    q.process.clear()
    q.roles['offer']='inspect'
    tool=p.tool('inspect',sku='string')
    tool['function']['description']='Get the current price and stock for this item.'
    d.e.add_tools(q,[tool])
    q.items.append(type(q.items[0])('saucer','saucers',2,[]))
    q.cart_lines['S-82']=2
    q.rows['S-82']=dict(p.ROW,sku='S-82',category='saucers',title='Saucer',stock=3)
    q.seen_order.append('S-82')
    q.rows_rev+=1
    key=q.gate_key('order')
    grade=q.check_key(list(q.cart_lines))
    q.verdicts[grade]=True
    q.gate_ok.add(key)
    sent=[]
    def handler(path,body):
        action=body['action']
        sent.append(deepcopy(action))
        assert path=='/environment/call'
        ident=action['args'].get('sku')
        data=q.rows[ident].copy() if ident else {'ok':True}
        if ident=='S-82':
            data.update({'shortage':{'stock':1},'zero':{'stock':0},'price':{'price':11},
                         'wrong':{'sku':'S-83'},'failure':{'error':'No stock available.'}}.get(mode,{}))
        return p.result(dict(step=body['step'],finished=not ident,observation=data))
    p.Proxy.target=handler
    q.act('pay',{})
    first=len(sent)
    if not q.finished:
        q.act('pay',{})
    return dict(actions=sent,first=first,finished=q.finished,grant=key in q.gate_ok,
                grade=q.verdicts.get(grade),hold=q.dispatch_hold,step=q.step,remaining=q.left())

def test(a):
    rows={label:run(a,label,factory=Extra) for label in ALL}
    paths={k:branch(a,k) for k in 'good shortage zero price wrong failure short'.split()}
    return rows,paths

PROOFS={'ok':{'ok':True},'error':{'error':'Cannot inspect.'},'failed':{'failed':True,'ticket':3},
        'pending':{'ok':True,'result':{'status':'pending'}},'partial':{'ok':True,'partial':True},
        'conflicting':{'ok':True,'results':[{'success':False}]},'empty':{},'id':{'id':234},
        'nested-ok':{'result':{'completed':True}}, 'clean':{'ok':True,'result':{'passed':True}},
        'stale':{'ok':True,'result':{'stale':True}}, 'no-action':{'applied':False}}
class Operation(Shop):
    def __init__(self,a,label):
        stage,m=label.split('/')
        super().__init__(a,'notice/direct' if stage=='end' else 'answer/positive')
        self.stage=stage
        self.reply=PROOFS[m]
        self.instruction='Use the inspection tool.'
        self.view['tools'].append(p.tool('inspection'))
        self.view['query']='Buy one jar for at most '+('5 EUR.' if stage=='end' else '12 EUR.')+' Use the inspection tool before '+('declining.' if stage=='end' else 'paying.')
        self.brief.update(process=[dict(when=stage,step=self.instruction,messages=0)],messages=0)
    def route(self,path,body):
        if path=='/environment/call' and body['action']['name']=='inspection':
            assert body['step']==len(self.actions)+1<=self.view['max_steps']
            self.actions.append(body['action'])
            self.received.append(deepcopy(self.reply))
            return p.result(dict(step=body['step'],finished=False,observation=deepcopy(self.reply)))
        res=super().route(path,body)
        if path!='/environment/call' and 'STEPS DUE NOW:' in d.stores.system(body):
            if not any(t['name']=='inspection' for t in self.actions):
                return p.reply(dict(call=dict(tool='inspection',args={})))
            return p.reply(dict(call=None,steps=[dict(done=True,step=self.instruction,lines=[1])]))
        return res

def inspections(a):
    return {stage+'/'+m:run(a,stage+'/'+m,factory=Operation) for stage in ('order','end') for m in PROOFS}

def aliases(a):
    rows={}
    from observe4 import o
    groups={}
    for rec in o.read('archive.json')['episodes']:
        if not rec['shared']:
            groups.setdefault(rec['family'],{})[rec['disposition']]=rec['tool']
    for family,pair in groups.items():
        for flip in (False,True):
            q=p.initial(a)
            buy=pair['placed_order']
            leave=pair['declined']
            q.tools=q.tools[:2]
            d.e.add_tools(q,[p.tool(buy),p.tool(leave)])
            q.roles.update(buy=leave if flip else buy,refuse=buy if flip else leave)
            q.split_ends(q.brief)
            rows[family+('/inverted' if flip else '/aligned')]=dict(buy=buy,decline=leave,blocked=sorted(q.unassigned_end),
                buy_args=q.ending_args('buy'),decline_args=q.ending_args('refuse'))
    return rows
