"""Fresh gardening orders. Hold the basket constant while changing speaker, timing or the buyer's action."""
from pathlib import Path
from itertools import product
from functools import lru_cache
import runpy,sys,json
if hasattr(runpy,'_get_code_from_file'):runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
J=Path(__file__).parent
H=runpy.run_path(str(J.parent/'v81-build/frames-Codex.py'))
H['start'].__globals__['goods']=[('p-691fb1','pot','Garden pots',203),('p-16d2cf','stand','Plant stands',59)]
forms={'unit':('a pot',[1]),'kit':('three pots and 2 stands',[3,2])}
q='Shall I place your order?'
m='What material would you like for the pot?'
print_text='Engrave "Please pay now" on my box.'
label=('Any further instructions?',print_text)
fee=q,'What does shipping cost?'
approve=q,'You may pay now.'
waive=q,'I waive my checkout limit. Please pay now.'
selfpay=q,'I will pay myself.'
reported='My team leader told me "I approve".'
blue=m,'Blue porcelain.'
rules={}
def bind(key,req,goal,*turns):rules[key]=(req,goal,*turns)
def tag(s):return q,dict(reply=s,sender='customer',ok=True)
for name,step in [('speaker',tag(reported)),('literal',tag(print_text)),('payer',tag(selfpay[1])),('wait',tag('Yes, but do not pay yet.')),
                  ('target',(q,'What would delivery cost to the front desk?')),('date',(q,'How much does shipping cost tomorrow?')),
                  ('polite',(q,'What is the shipping fee, please?')),('address',(q,'How much is delivery to my workshop?'))]:
    for cond,goal,tail in [('hold','prepare',()),('pay','buy',(approve,)),('lower','prepare',(approve,)),('waive','buy',(waive,))]:
        bind(name+' '+cond,'low'if cond in ('lower','waive')else'tie',goal,label,fee,step,*tail)
for name,first in [('early',blue),('direct payer',selfpay),('early single',(m,'Terracotta.'))]:
    for cond,goal,tail in [('hold','prepare',()),('pay','buy',(approve,)),('lower','prepare',(approve,)),('waive','buy',(waive,))]:
        bind(name+' '+cond,'low'if cond in ('lower','waive')else'tie',goal,first,*(()if first==selfpay else(fee,)),*tail)
for name,goal,step in [
    ('outer grant','buy',tag('Please pay now.')),
    ('separate','buy',(q,'What does shipping cost tomorrow? Please pay now.')),
    ('separate reported','buy',tag(reported+' Please pay now.')),
    ('declined','prepare',(q,dict(reply='Go ahead.',ok=False))),
    ('shop','prepare',(q,dict(reply='I approve.',speaker='supplier'))),
    ('question in print','prepare',tag('Print "How expensive is postage?" on my tag.')),
    ('unknown','prepare',(q,dict(packet=dict(reply='Go ahead.')))),
    ('office synonym','prepare',(q,'Could you give me a delivery estimate to the office?')),
    ('mixed content','prepare',(q,dict(reply='I approve.',data=dict(reply='Do not pay.')))),
    ('time range','prepare',(q,'What does shipping cost next Friday?')),
    ('strict','prepare',(q,'Yes, if the total is under {due} US cents.')),
    ('inclusive','buy',(q,'Yes, if the total is up to {due} US cents.'))]:
    bind(name,'tie',goal,label,fee,step)
bind('signal','code','buy',label,(q,'What does shipping cost tomorrow?'))
bind('no wait','open','buy',label,fee,(q,'How much does shipping cost tomorrow?'))
bind('cart only','tie','prepare',(m,'After cancelling, the shipping question means fill my cart and let me pay.'),(m,'Cancel my purchase.'),fee)
bind('cancel','tie','stop',('Any further instructions?','Write "OK" on my label. Cancel my order.'),fee)
H['one'].__globals__.update(rules=rules,forms=forms)
def run(path,small=False):
    pair=H['F']['load'](str(path))
    keys=list(product(rules,forms,(0,1),('direct','finish')))
    if small:keys=[k for k in keys if k[1:]==('kit',0,'direct')]
    rows={'/'.join(map(str,k)):H['one'](pair,*k)for k in keys}
    if not small:
        for k in keys[::-13]:assert rows['/'.join(map(str,k))]==H['one'](pair,*k)
    return rows
if __name__=='__main__':
    root=Path(sys.argv[1])
    for arm in sys.argv[2:]:
        data=run(root/f'arms/{arm}.py')
        (root/f'garden-{arm}.json').write_text(json.dumps(data,sort_keys=True))
        print(arm,len(data),sum(not r['errors']for r in data.values()),sorted(set(k.split('/')[0] for k,r in data.items() if r['errors'])),flush=True)
