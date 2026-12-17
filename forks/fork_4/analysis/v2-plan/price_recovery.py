"""Price-change recovery sensitivity. Run alongside spend_probe.py with its same arguments."""
from pathlib import Path
import sys
import json
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
import spend_probe as sp


class Reprice(sp.Rescue):
    def __init__(self, renewed):
        super().__init__('gate_after_change')
        self.renewed = renewed
        self.messages = []

    def respond(self,path,body):
        if path=='/environment/call' and body['action']['name']=='ask':
            self.messages.append(body['action']['args']['message'])
        r = super().respond(path,body)
        if path=='/environment/call' and body['action']['name']=='set_quantity':
            r.data['observation'] = dict(ok=True,cart=[dict(sku=sp.check.SKU,qty=1,price=8)],total=8,currency='USD')
        if path=='/inference/chat/completions' and self.renewed:
            m = r.data['choices'][0]['message']
            if m.get('content'):
                m['content']=m['content'].replace(sp.ASK,sp.ASK.replace('9 USD','8 USD'))
        return r


def run(a,renewed):
    shop = Reprice(renewed)
    q = sp.check.setup(a,shop,3,1,True)
    q.chat = [dict(role='user',content='Buy one mug. Get my explicit approval before ordering.')]
    q.asked = True
    q.keep_messages()
    assert q.cart_total()==9
    q.end_episode()
    assert q.finished and not any('crash' in t['kind'] for t in q.trace)
    return dict(actions=shop.actions, final_price=q.cart_total(), messages=shop.messages)


if __name__ == '__main__':
    data={}
    for arm in ('v1','blanket','narrow'):
        a = sp.orders.load(sp.F/'dist/agent.py')
        assert a.source_digest==sp.PIN
        a.time = sp.review.Clock()
        sp.install(a,arm,Counter())
        data[arm] = {k:run(a,k=='renewed') for k in ('stale','renewed')}
    assert data['v1']==data['narrow']
    assert data['v1']['renewed']['actions']==['set_quantity','ask','checkout']
    assert data['v1']['stale']['actions']==['set_quantity','decline']
    assert data['blanket']['renewed']['actions']==['decline']
    print(json.dumps(data,indent=2))
