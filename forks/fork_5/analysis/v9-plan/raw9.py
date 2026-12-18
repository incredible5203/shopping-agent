"""A second requirement has the same meaning with and without a modal verb."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base9 import *
import trial9 as t, stores9 as z

PHRASES={
    'known':'It must use recycled paper.', 'plain':'',
    'must':'It must use recycled paper.', 'only':'Use only recycled paper.',
    'has':'It has to use recycled paper.', 'need':'I need recycled paper.',
    'include':'Make sure it includes recycled paper.', 'should':'It should use recycled paper.',
    'choose':'Choose recycled paper.', 'please':'Recycled paper, please.',
    'select':'Select recycled paper for both.'}

def run():
    data={}
    for arm in ('','P','V','PVW',t.UNGUARDED,'PG','VG',t.GUARDED,t.FINAL):
        a=d.load(t.trial(arm))
        results={}
        for label,text in PHRASES.items():
            obj=z.Store(a,'hidden-duty')
            if label!='known':obj.brief['items'][0]['musts']=['finish: matte']
            obj.view['query']=obj.view['query'].replace(PHRASES['known'],text).strip()
            row=w.run(a,label,factory=lambda *args:obj)
            assert len(row['terminal'])==1 and len(row['contacts'])<=1 and row['steps']<=obj.view['max_steps']
            choice=next(v for v in obj.view['opening']['results'] if v['sku'] in obj.actual)
            unproved=bool(text and choice['attributes'].get('paper')!='recycled')
            results[label]=dict(**row,offers=obj.offers,cart=obj.actual,cost=2*choice['price'],
                                instruction=text,paid_without_evidence=unproved and row['outcome']=='pay')
        data[arm or 'v8']=results
    assert data['v8']==data[t.FINAL]
    assert all(r['outcome']=='pay' and r['cost']==16 and not r['paid_without_evidence'] for r in data['v8'].values())
    assert {k for k,r in data[t.GUARDED].items() if r['paid_without_evidence']}=={'choose','please','select'}
    assert data[t.GUARDED]['plain']['cost']==14 and data[t.UNGUARDED]['must']['paid_without_evidence']
    return d.e.normalized(data)
if __name__=='__main__':
    assert __debug__
    print(o.encode(run()),end='')
