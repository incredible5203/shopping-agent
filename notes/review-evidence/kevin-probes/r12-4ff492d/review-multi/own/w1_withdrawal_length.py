"""Length/content of the new exact-withdrawal question on a realistic multi-requirement request (M0 and M1)."""
import sys, os, re, copy, json
T='/work/_tensor/oro/private/oro/tests'
sys.path.insert(0,T)
os.environ['ORO_PARITY_ARTIFACTS']='0'
from test_multi_r4_remediation import h, interpreted
from pathlib import Path
QUERY=('I need a red widget and a black cable, total at most 1000 credits. The widget must be large and made of steel. '
       'Ask for my approval before buying. Total of 4 messages from your side.')
def compiled():
    items=[h.item('1','widget',quote='red widget'),h.item('2','cable',quote='black cable')]
    preds=[{'key':'colour','item':'1','field':'colour','op':'eq','value':'red','unit':'','hard':True,'quote':'red widget'},
           {'key':'size','item':'1','field':'size','op':'eq','value':'large','unit':'','hard':True,'quote':'must be large'},
           {'key':'material','item':'1','field':'material','op':'eq','value':'steel','unit':'','hard':True,'quote':'made of steel'},
           {'key':'ccolour','item':'2','field':'colour','op':'eq','value':'black','unit':'','hard':True,'quote':'black cable'}]
    return h.contract(items=items,predicates=preds,budget={'value':1000,'unit':'credits','quote':'at most 1000 credits'},
        duties=[h.approval_duty('Ask for my approval before buying')],question_limit={'value':4,'quote':'Total of 4 messages'},
        searches=[('1','widget'),('2','cable')])
FIRST='Okay, the green model, buy it.'
for name in ('agent.py','agent_v1.py'):
    target=Path('/work/_tensor/oro/private/oro/miners/02_multi_optimizer')/name
    prods=[h.product('a','Widget A',300,colour='red',size='large',material='steel'),h.product('c','Cable C',50,category='cables',colour='black')]
    w=h.World(prods,QUERY,shopper=lambda q,w:FIRST if len(w.messages)==1 else 'Yes.')
    r=h.run(target,w,compiled(),fake_clock=True,watchdog=30,interpret=lambda q,k,v:interpreted(target,q,v,'yes'))
    print('==',name,'buys',w.purchases,'msgs',len(w.messages),'steps',len(w.calls))
    for m,rep in zip(w.messages,w.replies):
        print(f'   Q({len(m)} chars): {m}'); print('   A:',rep)
