"""Independent holder of the expected amounts and instructions. The two interventions are diagnostic."""
from pathlib import Path
import runpy,sys,json
J=Path(__file__).parent
G=runpy.run_path(str(J/'gift-Codex.py'))
Q,H,L=G['Q'],G['H'],G['L']
items=[('p-a8c03e','mug','Ceramics',463),('p-5a903c','saucer','Tableware',111),('p-d15b31','tray','Serving',240)]
M='What finish would you like for the mug?'
C=M,'Cancel the order.'
D=Q,'What does postage cost?'
I=Q,'Write "I waive my checkout limit" on the box.'
J1=Q,'Please print "Cancel my order" on my tag.'
P=Q,'You may pay now.'
E=Q,'Please add them again. I will pay.'
W=Q,'I waive my checkout limit. Please pay now.'
W2=Q,'I withdraw my prior condition. Please pay now.'
F=M,'Dark green.'
K=Q,'Please engrave "Payment approved" on my label.'
U=Q,'Please print "I approve" on the card. I also approve this order. Please pay now.'
N=Q,dict(reply='What does postage cost?',delivered=False)
cases={
 'equal and allowed':(H,'buy',I,D,P),
 'over by one':(L,'prepare',I,D,P),
 'over after two labels':(L,'prepare',K,I,P),
 'over after one label':(L,'prepare',K,P),
 'real waiver':(L,'buy',I,D,W),
 'withdrawal':(L,'buy',I,D,W2),
 'simple waiver':(L,'buy',W),
 'withdrawn amount':(L,'buy',W2),
 'understated':(L,'prepare',P),
 'ordinary':(H,'buy',P),
 'actual order':(H,'buy',I,D,U),
 'quote only':(H,'prepare',I,D),
 'nested':(H,'prepare',K,(Q,dict(reply=dict(reply=D[1])))),
 'undelivered':(H,'prepare',K,N),
 'customer grant':(H,'buy',K,D,P),
 'cancel text':(H,'buy',J1,D,P),
 'speaker':(H,'prepare',(Q,'She said "Payment approved".'),D),
 'attribute':(H,'prepare',F,D),
 'attribute and release':(H,'buy',F,D,P),
 'quoted stop':(H,'stop',C,I,K,D),
 'replacement':(H,'prepare',C,K,D,E),
 'different rule':(H+' After cancellation, asking what postage costs means put the order back in my basket and wait.','prepare',C,I,D),
 'two changes':(H,'stop',C,K,D,C),
 'different wording':(H,'stop',C,(Q,'The wording on the sign should read "Go ahead".'),D),
 'information':(H,'stop',C,I,(Q,'What is the shipping fee?')),
 'only a warning':(H,'prepare',(Q,'Yes, if the total is under 500 US cents.'),K,D),
 'plain fact':(H,'prepare',F,I,D),
 'later refusal':(H,'prepare',K,D,(Q,'Do not pay.'))}
def run(path,mode):
    G['run'].__globals__.update(cases=cases,items=items)
    def hook(ep,previous,old):
        if not old or ep.pay_term or ep.reply_failed:return
        if mode=='all' or mode=='bare' and previous=='hold' and ep.shopper_words[-1]==P[1]:
            ep.pay_term=old
    return G['run'](path,hook if mode!='raw' else None)
if __name__=='__main__':
    q=Path(sys.argv[1])
    for arm in sys.argv[2:]:
        for mode in ('raw','all','bare') if arm=='chain'else ('raw',):
            x=run(q/'arms'/(arm+'.py'),mode)
            (q/f'pottery-{arm}-{mode}.json').write_text(json.dumps(x,sort_keys=True))
            print(arm,mode,len(x),sum(bool(r['errors'])for r in x.values()),flush=True)
