"""The last observed reply need not exhaust the customer contact budget."""
from pathlib import Path
import runpy,sys,json
J=Path(__file__).parent
G=runpy.run_path(str(J/'gift-Codex.py'))
H,Q,C,I,D,T,P,E=map(G.get,('H','Q','C','I','D','T','P','E'))
X=G['X']
F=Q,dict(reply='Yes.',delivered=False)
U=Q,'Print "I approve" on my card. I also approve this order. Please pay now.'
A=Q,'I approve.'
cases={
 'ask':(H,'prepare',I,D),
 'again':(H,'prepare',I,D,T),
 'failed':(H,'prepare',I,D,F),
 'prefer':(H,'prepare',I,D,('What finish would you like for the charm?','Blue.')),
 'quote again':(H,'prepare',I,D,I),
 'cancel':(H,'stop',C,I,D),
 'edit':(H,'prepare',C,I,D,E),
 'granted':(H,'buy',I,D,P),
 'also':(H,'buy',I,D,U),
 'acknowledged':(H,'buy',I,D,A),
 'unrestricted':('','buy',I,D),
 'unrelated cap':(G['L'],'prepare',I,D,A)}
def run(path):
    old=X['L']['start']
    def room(*a,**kw):
        ep,store=old(*a,**kw)
        assert ep.msg_limit==len(store.replies)
        ep.msg_limit+=2
        return ep,store
    G['run'].__globals__['cases']=cases
    X['L']['start']=room
    try:return G['run'](path)
    finally:X['L']['start']=old
if __name__=='__main__':
    q=Path(sys.argv[1])
    for arm in sys.argv[2:]:
        data=run(q/f'arms/{arm}.py')
        (q/f'slack-{arm}.json').write_text(json.dumps(data,sort_keys=True))
        print(arm,len(data),sum(bool(v['errors'])for v in data.values()),flush=True)
