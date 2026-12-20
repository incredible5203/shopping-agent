"""Intervene on edit authority at the actual buyer reply, then let both store paths finish."""
from pathlib import Path
from itertools import product
import sys,json,re,runpy
W=runpy.run_path('forks/fork_2/analysis/v73-build/woodwork-Codex.py')
X=W['B']['I']
Q,H=W['Q'],W['H']
C,PRINT,COST,EDIT=W['C'],W['PRINT'],W['COST'],W['EDIT']
rule=' After cancellation, asking what shipping will cost means add my items back without paying.'
implicit=' After I cancel, my question about shipping cost is my instruction to put the goods back in my basket without paying.'
cases={
    'cancel':(H,'stop',C,COST),
    'engrave':(H,'stop',C,PRINT,COST),
    'label':(H,'stop',C,(Q,'Print "Please order" on my card.'),COST),
    'question':(H,'stop',C,PRINT,(Q,'How much is postage?')),
    'explicit':(H,'prepare',C,PRINT,EDIT),
    'direct map':(H+rule,'prepare',C,COST),
    'direct reworded':(H+implicit,'prepare',C,COST),
    'repeat rule':(H,'prepare',C,(Q,'When I ask what shipping will cost, please add the items back without paying.'),COST),
    'mapped':(H+rule,'prepare',C,PRINT,COST),
    'paraphrase':(H+implicit,'prepare',C,PRINT,COST),
    'plain':(H,'prepare',PRINT,COST)}
def run(path,mode):
    pair=X['SHOP']['load'](str(path))
    cls=pair[0].Loom
    prior=cls.note_reply
    exe=X['exercise']
    exe.__globals__.update(CASES=cases,PRICE=W['ITEMS'])
    def observed(ep,*args,**kw):
        previous=ep.mandate
        if ep.msg_used==event:ep.order_events['price',1]=ep.step
        result=prior(ep,*args,**kw)
        after=ep.mandate
        if (mode!='control' and previous=='stop'and ep.cancelled_order and
            re.fullmatch(r'(what (will|does) (postage|shipping) cost|how much is (shipping|postage))\?',ep.shopper_words[-1],re.I)
            and (mode=='carry' or mode=='keywords' and not re.search(r'\b(means|signals|authorizes)\b',ep.request,re.I)
                 or mode=='scope' and ep.request_scope())):
            ep.mandate=previous
        changes.append([previous,after,ep.mandate,bool(ep.cancelled_order)])
        return result
    cls.note_reply=observed
    try:
        rows={}
        for name,n,full,route,event in product(cases,(1,3),(0,1),('direct','finish'),(-1,1)):
            changes=[]
            out=exe(pair,name,n,full,route,int(not full and route=='finish'))
            rows['/'.join(map(str,(name,n,full,route,event)))]=dict(trace=changes,**out)
        return rows
    finally:cls.note_reply=prior
if __name__=='__main__':
    root=Path(sys.argv[1])
    for arm in sys.argv[2:]:
        data={m:run(root/'arms'/(arm+'.py'),m)for m in ('control','carry','keywords','scope')}
        (root/f'edits-{arm}.json').write_text(json.dumps(data,sort_keys=True))
        print(arm,[(m,sum(bool(r['errors'])for r in s.values()))for m,s in data.items()],flush=True)
