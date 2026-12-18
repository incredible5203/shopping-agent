"""Track the return values behind existing checkout and advice failures."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base9 import *
import trial9 as t, stores9 as z

STOCK='unknown-stock stock-zero stock-short true-stock equal-stock reserved same-count higher-count'.split()
SCOPE='known omitted named matched direct-known direct-omitted direct-named'.split()
class Probe(z.Store):
    def __init__(self,a,k):
        super().__init__(a,'equal-stock' if k in ('same-count','higher-count') else 'hidden-duty' if k in SCOPE else k)
        self.case=k
        if k not in SCOPE:return
        cheap,chosen=self.view['opening']['results']
        if 'known' not in k:self.brief['items'][0]['musts']=['finish: matte']
        if 'named' in k:
            self.view['query']=self.view['query'].replace('It must use recycled paper.',
                'Category "notebooks" with "paper" exactly "recycled".')
        cheap['attributes']['paper']='recycled' if k=='matched' else 'virgin'
        if k.startswith('direct-'):
            chosen['attributes']['paper']='virgin'
        else:
            chosen['attributes']['finish']='satin'

    def env(self,body):
        res=super().env(body)
        if body['action']['name']=='current' and self.case in ('same-count','higher-count'):
            obs=res.data['observation']
            obs['stock']=2 if self.case=='same-count' else 3
            self.received[-1]=deepcopy(obs)
        return res

def probe(a,k):
    obj=Probe(a,k)
    watch='basket_issue same_projection dispatch_issue offer_matches field_issue refresh_before_pay reconsider_edit'.split()
    events=[]
    def profile(frame,event,value):
        if event=='return' and frame.f_code.co_filename=='<plan>' and frame.f_code.co_name in watch:
            events.append([frame.f_code.co_name,value])
    old=sys.getprofile()
    sys.setprofile(profile)
    try:record=w.run(a,k,factory=lambda *args:obj)
    finally:sys.setprofile(old)
    assert len(record['terminal'])==1
    conflict=False
    if k in SCOPE and record['outcome']=='pay':
        bought=next(r for r in obj.view['opening']['results'] if r['sku'] in obj.actual)
        conflict=bought['attributes'].get('paper')!='recycled'
    return dict(**record,trace=events,offers=obj.offers,cart=obj.actual,query=obj.view['query'],
                musts=obj.brief['items'][0]['musts'],menu=obj.view['opening']['results'],violated=conflict)

def run():
    data={}
    for arm in ('',t.FINAL,t.GUARDED):
        a=d.load(t.trial(arm))
        data[arm or 'v8']={k:probe(a,k) for k in STOCK+SCOPE}
    assert data['v8']==data[t.FINAL]
    return d.e.normalized(data)
if __name__=='__main__':
    assert __debug__
    print(o.encode(run()),end='')
