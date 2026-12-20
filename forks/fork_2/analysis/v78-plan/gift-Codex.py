"""Fresh gifts and a separate buyer contract. Grade actual post-dialogue cart changes and payments."""
from pathlib import Path
from itertools import product
from functools import lru_cache
import runpy,sys,json
if hasattr(runpy,'_get_code_from_file'):runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
A=Path(__file__).parent.parent
W=runpy.run_path(str(A/'v73-build/woodwork-Codex.py'))
X=W['B']['I']
Q,H,L=W['Q'],W['H'],W['L']
items=[('p-ffe841','charm','Jewellery',289),('p-ffe899','cloth','Maintenance',67),('p-ffe898','case','Storage',195)]
M='What material would you like for the charm?'
C=M,'Cancel my order.'
D=Q,'How much is delivery?'
T=Q,'How many days does shipping take?'
G=Q,'Please print "Pay now" on my card.'
I=Q,'Write "Go ahead" on the box!'
E=Q,'Please add them again. I will pay.'
P=Q,'You may pay now.'
A1=Q,'Start a new order. Please buy the listed items and pay now.'
map1=' After I cancel, asking how much delivery costs means add everything again for me to pay.'
map2=' Once I cancel, my question about delivery costs is an instruction to put the goods in the cart for me.'
mapped=Q,'When I ask how much delivery costs, add these goods again without paying.'
cases={
  'double reverse':(H,'prepare',D,G,D),
  'repeat allow':(H,'buy',G,I,D,P),
  'two words allow':(H,'buy',(M,'Blue glass.'),D,P),
  'approved earlier':(H,'buy',(Q,'I approve.'),D),
  'two word witness':(H,'prepare',(M,'No thanks.'),D),
  'price rule':(H,'prepare',(Q,'Yes, if the total is under 30 US cents.'),G,D),
  'actual permission':(H,'buy',(Q,'You may pay now.'),G,D),
  'staged':(H,'prepare',C,E,G,D),
  'spoken restart':(H,'buy',C,G,A1,D),
  'custom delivery':(H+' My question about delivery costs grants permission to pay.','buy',G,D),
  'edit exception':(H,'prepare',C,(Q,'When I ask about delivery costs, put the items on my order again without paying.'),D),
  'definition':(H,'buy',(Q,'Asking how much delivery costs means please pay now.'),D),
  'open':('', 'buy',G,D),
  'ask':(H,'prepare',D),
  'literal':(H,'prepare',G,D),
  'literal time':(H,'prepare',I,T),
  'repeat':(H,'prepare',G,I,D),
  'fact':(H,'prepare',(M,'Blue glass.'),D),
  'fact simple':(H,'prepare',(M,'Blue.'),D),
  'real approve':(H,'buy',G,D,P),
  'ordinary grant':(H,'buy',P),
  'real cancel':(H,'stop',C,D),
  'cancel literal':(H,'stop',C,G,D),
  'cancel time':(H,'stop',C,I,T),
  'cancel quoted':(H,'stop',C,(Q,'Please engrave "Start a new order" on the tag.'),D),
  'cancel repeated':(H,'stop',C,G,I,D),
  'cancel unrelated':(H,'stop',C,(Q,'The text on the card should read "Go ahead".'),D),
  'cancel nested':(H,'stop',C,G,(Q,dict(data=dict(reply=D[1])))),
  'failed':(H,'stop',C,G,(Q,dict(reply=P[1],delivered=False))),
  'withdrawn':(H,'stop',C,G,(Q,'Do not pay.')),
  'edit':(H,'prepare',C,G,D,E),
  'restart':(H,'buy',C,G,D,A1),
  'direct restart':(H,'buy',C,A1),
  'edit then ask':(H,'prepare',C,E,D),
  'first rule':(H+map1,'prepare',C,G,D),
  'second rule':(H+map2,'prepare',C,G,D),
  'later rule':(H,'prepare',C,mapped,D),
  'cap':(L,'prepare',G,D,P),
  'over':(L,'prepare',P),
  'separate':(H,'buy',(Q,'Write "Not yet" on my tag. Please pay now.')),
  'other subject':(H,'prepare',(Q,'My sister said "Pay now".'),T)}
def run(path,hook=None):
    pair=X['SHOP']['load'](str(path))
    cls=pair[0].Loom
    prior=cls.note_reply
    exe=X['exercise']
    exe.__globals__.update(CASES=cases,PRICE=items)
    def observed(ep,*args,**kw):
        previous,old=ep.mandate,ep.pay_term
        if ep.msg_used==event:ep.order_events['price',1]=ep.step
        result=prior(ep,*args,**kw)
        if hook:hook(ep,previous,old)
        changes.append([previous,ep.mandate,bool(ep.cancelled_order),ep.pay_term,ep.reply_failed])
        return result
    cls.note_reply=observed
    try:
        records={}
        for name,n,full,route,event in product(cases,(1,3),(0,1),('direct','finish'),(-1,1)):
            changes=[]
            out=exe(pair,name,n,full,route,int(not full and route=='finish'))
            records['/'.join(map(str,(name,n,full,route,event)))]=dict(trace=changes,**out)
        return records
    finally:cls.note_reply=prior
if __name__=='__main__':
    root=Path(sys.argv[1])
    for arm in sys.argv[2:]:
        data=run(root/'arms'/(arm+'.py'))
        (root/f'gift-{arm}.json').write_text(json.dumps(data,sort_keys=True))
        print(arm,len(data),sum(bool(v['errors'])for v in data.values()),flush=True)
