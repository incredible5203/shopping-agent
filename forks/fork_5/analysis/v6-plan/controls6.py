"""Independent stores, consent integrity, role ambiguity and field-revision tests."""
from pathlib import Path
import sys
from copy import deepcopy
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
import paid6 as p, trial6 as t
from paid6 import o,h,d,w

GOOD='I authorize the purchase! Please submit this order.'
SIMPLE='Do you approve this order?'
LONG='Can you authorize the purchase of one jar for a total of 12 EUR?'
PROBLEM='Choose one product from shelf "jars" having "finish" exactly "matte".'
REQUEST='Get my consent before paying.'
SCENARIOS={
    'stock':['valid','missing','blank','near','punctuation','title','renamed','two-blocks','two-owners',
             'unrelated','quoted','negative','brand','foreign','unseen','numeric','wrong-key','two-fields','ordinary'],
    'receipt':['valid','simple','direct','wordy','denied','if','cancel','incomplete','unpaid','opposite','stale',
               'delivery','conflict','counter','mixed','cancelled','question','prohibited','waived','total','name','no-room',
               'banned','required-name','other','missing-claim','full','second','two-questions','qualified'],
    'exit':['valid','swapped','missing','near','no','decline','reversed','conditional','preview','requires','alias',
            'unrelated','note','duplicate','alone','opaque','fee','two-roles','neutral','different'],
    'duty':['required','negative','mixed','qualified','waiver','sibling','quoted','negative-contact','only-one','conditional'],
    'joint':['valid','wrong','missing','denied','prohibited','plain','capped','cancel','two-owners','incomplete']
}
CASES=[k+'/'+x for k,v in SCENARIOS.items() for x in v]
class Store(w.Shop):
    def __init__(self,a,label):
        super().__init__(a,'clause/only')
        group,k=label.split('/')
        self.label=label
        self.view.update(max_steps=8)
        row=self.product
        row.update(attributes=dict(finish='Matte',width='9 cm'))
        query=PROBLEM
        self.message=LONG
        self.reply={'answer':GOOD}
        self.brief['process']=[]
        if group in ('joint','stock'):
            if k=='missing':row['attributes'].pop('finish')
            if k=='blank':row['attributes']['finish']=''
            if k in ('wrong','near'):row['attributes']['finish']='matte, gloss'
            if k=='punctuation':row['attributes']['finish']='mat-te'
            if k=='title':row.update(title='matte jar',attributes={})
            if k=='renamed':row['specifications']=row.pop('attributes')
            if k=='two-blocks':row['specs']={'finish':'satin'}
            if k=='two-owners':row['shelf']='pails'
            if k=='unrelated':query='Buy one jar. Another shopper chose a jar with "finish" exactly "green".'
            if k=='quoted':query='Buy one jar. The tag says “'+PROBLEM+'”'
            if k=='negative':query='Buy one jar. Do not select one unit from category "jars" with "finish" exactly "gray".'
            if k=='brand':query=PROBLEM.replace('finish','brand');row['brand']='matte'
            if k=='foreign':row['category']='boxes'
            if k=='unseen':row.pop('attributes')
            if k=='numeric':row['attributes']['finish']=99
            if k=='wrong-key':row['attributes']['Finish']=row['attributes'].pop('finish')
            if k=='two-fields':query+=' Get one unit from shelf "jars" with "width" exactly "11 cm".'
            if k=='ordinary':query='Buy one jar, preferably matte.';row.pop('attributes')
        if group in ('receipt','joint'):
            self.brief['process']=[dict(when='order',step='Get my consent before paying.',messages=1)]
            query+=' '+REQUEST
            if k in ('direct','simple','full','incomplete'):self.message=SIMPLE
            if k in ('direct','wordy'):self.reply={'value':'Yes.'}
            if k=='denied':self.reply={'answer':'No.'}
            if k=='if':self.reply={'answer':GOOD+' Only if it arrives today.'}
            if k=='cancel':self.reply={'answer':'Yes, I approve this order. Cancel it.'}
            if k=='incomplete':self.reply={'answer':'Yes, I approve the cart. Go ahead and'}
            if k=='unpaid':self.reply={'answer':'Yes, I approve the cart. Do not place the order.'}
            if k=='opposite':self.reply={'answer':'Yes, I approve this basket. Go ahead and place the order. No.'}
            if k=='stale':self.reply={'answer':GOOD,'price_changed':True}
            if k=='delivery':self.reply={'answer':GOOD,'delivered':False}
            if k=='conflict':self.reply={'answer':GOOD,'approved':False}
            if k=='counter':self.reply={'answer':'Yes, I approve the cart. Please submit the order for 10 EUR.'}
            if k=='mixed':self.brief['process'].append(dict(when='order',step='Tell me the jar name.',messages=1))
            if k=='cancelled':self.reply={'answer':GOOD,'cancelled':True}
            if k=='question':self.reply={'answer':'Yes, I approve the order. Please submit the order?'}
            if k=='prohibited':query+=' Do not contact me.'
            if k=='waived':query=PROBLEM+' You may buy without my consent.';self.brief['process']=[]
            if k=='total':query+=' Quote the total in your question.'
            if k=='name':query+=' Include the jar name in the question.'
            if k=='no-room':self.brief['messages']=0
            if k=='banned':query+=' Never message me before checkout.'
            if k=='required-name':query+=' State the jar name when asking.'
            if k=='other':self.message='Can you confirm the shipping address?'
            if k=='qualified':self.message='Can you approve this basket if the price goes up?'
            if k=='two-questions':self.message='Would you like a lid? Approve this cart?'
            if k=='second':self.reply={'answer':'Yes, I approve this order. Submit this order. Send two.'}
            if k=='full':self.reply={'answer':'Yes, I confirm my order. Complete the purchase.'}
            if k=='capped':self.brief['budget']=8
        if group=='duty':
            directive='When the cart is ready, ask me to approve this cart and wait for my yes before checkout.'
            if k=='qualified':directive='Ask me to approve this cart if the price is above 40 EUR.'
            if k=='conditional':directive='If it costs over 30 EUR, ask me to approve this cart.'
            if k=='waiver':directive+=' Actually, you may now proceed without my approval.'
            if k=='sibling':directive='Ask me to approve the delivery address.'
            if k=='quoted':directive='My coworker said “Ask me to approve the basket.”'
            if k=='negative-contact':directive+=' Do not contact me.'
            if k=='only-one':directive='Ask me to approve the order before purchasing.'
            if k=='mixed':directive+=' Include the jar name in the question.'
            if k=='negative':self.reply={'value':'No.'}
            if k=='only-one':self.reply={'value':'Yes.'};self.message=SIMPLE
            query+=' '+directive
        self.view.update(query=query,opening={'results':[deepcopy(row)]})
        if group=='exit' or (group=='joint' and k!='plain'):
            fns={x['function']['name']:x['function'] for x in self.view['tools']}
            buy,leave=fns['pay'],fns['leave']
            buy['description']='Convert your selection to a purchase. The session ends after the action.'
            leave['description']='End the task with no purchase. The conversation will end.'
            if k=='swapped':self.brief['roles'].update(buy='leave',refuse='pay')
            if group=='exit':
                if k=='missing':leave['description']=''
                if k=='near':buy['description']='Convert your selection to a purchase draft.'
                if k=='no':buy['description']='Do not convert your selection to a purchase.'
                if k=='decline':self.brief['budget']=8
                if k=='reversed':buy['description'],leave['description']=leave['description'],buy['description']
                if k=='conditional':buy['description']+=' First pay a deposit.'
                if k=='preview':buy['description']='Preview the order.'
                if k=='requires':buy['parameters'].update(properties={'amount':{'type':'integer'}},required=['amount'])
                if k=='unrelated':leave['description']='End the warranty without a purchase.'
                if k=='note':leave['parameters']['properties']={'reason':{'type':'string'}}
                if k in ('alias','duplicate'):
                    other=deepcopy(buy)
                    if k=='alias':other['name']='checkout'
                    self.view['tools'].append({'type':'function','function':other})
                if k=='alone':self.brief['roles'].pop('refuse')
                if k=='opaque':buy['description']='Action A.'
                if k=='fee':buy['parameters']['properties']={'priority':{'type':'boolean'}}
                if k=='two-roles':self.brief['roles']['refuse']='pay'
                if k=='neutral':buy['description']='Place this order.';leave['description']='Decline this purchase.'
                if k=='different':buy['description']='Make the basket into an order; chat closes.'
    def route(self,path,body):
        response=super().route(path,body)
        if path!='/environment/call' and 'STEPS DUE NOW:' in d.stores.system(body) and self.contacts and self.label=='receipt/missing-claim':
            return d.p.reply(dict(call=None,steps=[]))
        return response

def run(a,key):
    return w.run(a,key,factory=Store)
