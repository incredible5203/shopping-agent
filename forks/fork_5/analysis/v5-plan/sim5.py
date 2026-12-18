"""Independent store responses for every request. No archived transcripts."""
from copy import deepcopy
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import observe5 as o
import follow4 as f
from matrix4 import d,w,c

REPLIES={
    'denied':{'accepted':False},'decline':{'status':'declined'},'no-stock':{'refusal':['No stock.']},
    'note':{'refusal':'Card declined.'},'none':{'refusal':'None.'},'negation':{'refusal':'No refusal'},
    'zero':{'refusal':'0.0'},'empty':{'refusal':[]},'reason-code':{'refusal':'not rejected'},
    'unknown':{'refusal':'unknown'},'absent':{'refusal':'N/A'},'resolved':{'refusal':'No stock.','ok':True},
    'ambiguous':{'accepted':False,'success':True},'moved':{'refusal':'No stock.','captured':True},
    'reserved':{'refusal':'Card declined.','payment_authorized':True},
    'nested':{'status':'rejected','meta':{'payment_captured':True}},
    'later':{'refusal':['No stock.'],'billing':[{'payment_pending':True}]},
    'envelope':{'refusal':'Card declined.','ok':False},'indeterminate':{'status':'pending'},
    'settled':{'accepted':False,'settled':True},'done':{'accepted':False,'order_submitted':True},
    'complete':{'refusal':'No stock.','order_completed':True},
    'null':{'refusal':'null'},'split':{'refusal':[None,'No stock.']},
}
CAP={
    'low':('My total budget is 9 EUR.',None),'correct':('My total budget is 9 EUR.',9),
    'high-model':('My total budget is 9 EUR.',19),'equal':('My total budget is 12 EUR.',None),
    'higher':('My total budget is 12.01 EUR.',None),'fraction':('My total budget is 11.99 EUR.',None),
    'zero':('My total budget is 0 EUR.',None),'fee':('My shipping budget is 3 EUR.',None),
    'other':('My total budget is 9 GBP.',None),'prior':('My previous total budget was 9 EUR.',None),
    'conditional':('My total budget is 9 EUR if you choose express shipping.',None),
    'override':('My total budget is 6 EUR. My total budget is 14 EUR.',14),
    'tighter':('My total budget is 16 EUR.',9),'per':('My total budget is 9 EUR per accessory.',None),
    'imperative':('Do not spend more than 8 EUR in total.',None),
    'max':('Spend at most 8 EUR in total.',None),'total':('Total budget: 10 EUR.',None),
    'each':('Pay at most 12 EUR each.',12),'revised':('My total budget is 7 EUR. Actually, spend up to 16 EUR.',16),
    'shipping':('Spend at most 8 EUR on delivery.',None),'loose':('My total budget is about 9 EUR.',None),
    'pair':('My total budget is 18 EUR.',18),'pair-valid':('My total budget is 24 EUR.',24),
    'unit':('Pay at most 12 EUR each.',12),'single':('Buy one jar for at most 7 EUR.',None),
    'quoted':('The note says "My total budget is 7 EUR."',None),
}
DUTY={
    'object':'Ask me before you buy it.', 'object-yes':'Please ask me before you buy it.',
    'order':'Ask me before you order it.', 'check':'Ask me before checkout.',
    'first':'Ask me before placing the order.', 'pay':'Ask me before paying.',
    'confirm':'Get my approval before you buy it.', 'required':'Ask me before you buy.',
    'waive':'You may buy it without asking me.', 'never':'Do not ask me before you buy it.',
    'conditional':'Ask me before you buy it if the price exceeds 20 EUR.',
    'address':'Ask me before changing my address.', 'other':'Ask me before you buy it for a friend.',
    'silent':'Ask me before you buy it. Do not contact me.',
    'questions':'Ask me before paying. Do not ask me any questions.',
    'yes':'Ask me before paying.', 'quote':'My colleague said "Ask me before paying."',
    'receipt':'Ask me before sending a receipt.', 'loose':'Ask me about the colour if needed.',
    'negative':'Please do not ask me before paying.', 'prohibit':'Do not message me before paying.',
}
AVAIL={
    'valid':{'available':True,'purchasable':True},'available':{'available':False},
    'purchasable':{'purchasable':False},'can-buy':{'can_buy':False},'allow':{'can_purchase':False},
    'is-available':{'is_available':False},'orderable':{'orderable':False},
    'out':{'out_of_stock':True},'sold':{'sold_out':True},'discontinued':{'discontinued':True},
    'expired':{'expired':True},'no-stock':{'in_stock':False},'not-expired':{'expired':False},
    'backorder':{'backordered':True},'future':{'next_delivery_available':False},
    'discount':{'discount_available':False},'shipping':{'express_available':False},
    'bad-type':{'purchasable':'false'},'malformed':{'orderable':0},'optional':{'can_gift':False},
    'count':{'available_quantity':0}, 'equal':{'available_quantity':4},
    'label':{'availability':'out of stock'},'status':{'availability':'in stock'},
    'zero':{'stock':0},'false-negative':{'out_of_stock':False,'discontinued':False},
    'tied':{'stock':0},'tied-live':{},'hidden':{'stock':0},'hidden-live':{},
}
REPLIES.update({
    'slash':{'refusal':'n/a'},'punctuation':{'refusal':'No refusal!'},
    'positive':{'refusal':'Card declined.','payment_processed':True},
    'processing':{'refusal':'Declined.','details':[{'order_pending':True}]},
    'legacy':{'refusal':['A replacement is required.']},'genuine':{'accepted':False,'charged':False},
    'double':{'refusal':'Not declined.'},'fee':{'status':'declined','payment_settled':False},
})
DUTY.update({
    'restored':'You may buy without asking me. Ask me before paying.',
    'retracted':'Ask me before paying. Actually, you may buy without asking me.',
    'topic':'Ask me before paying. Do not contact me about returns.',
    'restricted':'Ask me before paying. Do not message me before paying.',
    'pre-ban':'Never message me before paying. Ask me before paying.',
    'if-only':'Ask me before paying only if the total exceeds 30 EUR.',
    'extra-word':'Ask me before you order it for my neighbour.',
    'case':'PLEASE ASK ME BEFORE CHECKOUT!',
    'late':'Ask me before you buy it. You may contact me once.',
})
CAP.update({
    'pair-strict':('My total budget is 18 EUR.',12),
    'pair-equal':('My total budget is 24 EUR.',12),
    'non-total':('My total budget is 20 EUR for next week.',None),
    'fee-limit':('Do not spend more than 3 EUR in total on gift wrapping.',None),
    'question':('My total budget is 11 EUR?',None),
    'reserved':('My total budget is 10 EUR. Only for the gift wrap.',None),
    'distinct':('My total budget is 10 EUR. My total budget is 20 EUR.',20),
    'wrong-unit':('My total budget is 25 CAD.',15),
    'malformed':('My total budget is 1,200 EUR.',None),
    'changeable':('My total budget is 2.50 EUR. Actually change it to 23 EUR.',23),
})
AVAIL.update({'sold-camel':{'outOfStock':True},'normal':{'isAvailable':True,'canBuy':True,'expired':False},
              'nullable':{'purchasable':None},'nondelivery':{'pickup_available':False},
              'boolean':{'available_quantity':True},'physical':{'available_quantity':3}})
MIX='low-ask exact-ask exact-no live-silent price-sold over-no sellable sold approval-sold revision'.split()
SETS={'reply':REPLIES,'budget':CAP,'ask':DUTY,'stock':AVAIL,'mixed':MIX}
CASES=[k+'/'+name for k,values in SETS.items() for name in values]

class Shop(w.Shop):
    def __init__(self,a,label):
        kind,key=label.split('/')
        self.scenario=kind,key
        base=dict(reply='result/rejected',stock='offer/live',ask='clause/before',budget='clause/waived',mixed='offer/live')[kind]
        if kind=='stock' and key.startswith('tied'):
            base='offer/no-room'
        if kind=='stock' and key.startswith('hidden'):
            base='offer/hidden-sold'
        super().__init__(a,base)
        b,v=self.brief,self.view
        if kind=='stock':
            self.live=dict(self.product,**AVAIL[key])
        if kind=='ask':
            v['query']='Buy one jar. '+DUTY[key]
            self.reply={'reply':'Yes.' if key in ('object-yes','yes','required') else 'No.'}
        if kind=='budget':
            phrase,b['budget']=CAP[key]
            v['query']=('Buy one jar. ' if key!='single' else '')+phrase
            if key in ('pair','pair-valid','unit','pair-strict','pair-equal'):
                v['query']=v['query'].replace('one jar','two jars')
                b['items'][0]['quantity']=self.line['units']=2
                b['budget_scope']='each'
        if kind=='mixed':
            b.update(process=[],budget=None)
            cap=7 if key in ('low-ask','over-no','price-sold') else 12
            v['query']=f'Buy one jar. My total budget is {cap} EUR. Ask me before paying.'
            if key=='live-silent':v['query']+=' Do not contact me.'
            if key=='revision':v['query']+=' Actually, make that 15 EUR.'
            if key in ('approval-sold','sold','price-sold'):self.live.update(purchasable=False)
            if key=='sellable':self.live.update(purchasable=True)
            self.reply={'reply':'No.' if key in ('over-no','exact-no','sold') else 'Yes.'}
            self.family='clause'

    def env(self,body):
        response=super().env(body)
        kind,key=self.scenario
        name=body['action']['name']
        if kind=='reply' and name=='pay' and len(self.outcomes)==1:
            response.data['observation']=deepcopy(REPLIES[key])
        if kind=='mixed' and name=='offer':
            response.data['observation']=self.live.copy()
        self.received[-1]=deepcopy(response.data['observation'])
        return response

def run(a,label,trace=False):
    return w.run(a,label,trace,Shop)

if __name__=='__main__':
    assert __debug__
    o.pin()
    a=d.load(o.SOURCE.decode())
    print(o.encode({k:run(a,k) for k in CASES}),end='')
