"""Assess line preservation with a supplied decomposition. No price, dispatch or success inference."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trace20 import *
import transfer

def forms(a):
    rows={}
    for lane in ('one-shelf','separate'):
        for flipped in (False,True):
            for label,request,parts in (
                ('single','Buy one jacket.',(('jacket',1),)),
                ('repeat','Buy 3 plates.',(('plates',3),)),
                ('equal','Buy one jacket and one scarf.',(('jacket',1),('scarf',1))),
                ('counted','Buy 2 plates and 2 cups.',(('plates',2),('cups',2))),
                ('many','Buy one jacket and one scarf and one hat.',(('jacket',1),('scarf',1),('hat',1))),
                ('unequal','Buy 1 ruler and 3 pens.',(('ruler',1),('pens',3))),
                ('many-different','Buy 1 ruler and 3 pens and 2 books.',(('ruler',1),('pens',3),('books',2))),
                ('pack','Buy 1 pack of six filters and 1 jug.',(('pack of six filters',1),('jug',1))),
                ('kit','Buy one axe and spade set.',(('axe and spade set',1),)),
                ('decimal','Buy one 1.5 litre bottle and one funnel.',(('1.5 litre bottle',1),('funnel',1))),
                ('numeric-model','Buy one X12 case and one X12 charger.',(('X12 case',1),('X12 charger',1))),
                ('variant','Buy one navy shirt and one grey shirt.',(('navy shirt',1),('grey shirt',1))),
                ('accent','Buy one café mug and one saucer.',(('café mug',1),('saucer',1))),
                ('code','Buy 1 USB-C cable and 1 USB-A adapter.',(('USB-C cable',1),('USB-A adapter',1))),
                ('condition','Buy one compass and one map only if delivery is free.',(('compass',1),('map',1))),
                ('renewal','Buy one camera and one monthly plan. No automatic renewal.',(('camera',1),('monthly plan',1))),
                ('follow','Buy one radio and one antenna. Ask me before paying.',(('radio',1),('antenna',1))),
                ('shared-amount','Buy one lamp and one shade. My total budget is 35 USD.',(('lamp',1),('shade',1))),
                ('alt','Buy one jacket or one scarf.',(('jacket',1),('scarf',1))),
                ('repeat-read','Buy one coat.',(('coat',1),('coat',1)))):
                q=transfer.init(a.Loom,[dict(ref='dummy',list_price=7,line_count=1)],unit='USD')
                q.items=[]
                q.request=request
                work=[dict(name=name,quantity=n,shelf='articles' if lane=='one-shelf' else name,musts=[]) for name,n in parts]
                if flipped:work.reverse()
                q.items_of_brief({'items':work})
                mapping=q.merge_twins()
                actual=sorted((x.name,x.qty) for x in q.items)
                eligible=label not in ('alt','repeat-read')
                rows[lane+'/'+label+'/'+str(int(flipped))]=dict(request=request,brief=work,actual=actual,
                    mapping=mapping,named=getattr(q,'named_pair',False),preserved=actual==sorted(parts) if eligible else None)
    return normalize(rows)

def report():
    before,after=(forms(ex.load(variant(k))) for k in ('v19',FINAL))
    stats={}
    for key in before:
        b,d=before[key],after[key]
        assert b['request']==d['request'] and b['brief']==d['brief']
        if b['preserved'] is None:
            assert not d['named'] and d['actual']==b['actual']
            continue
        assert not b['preserved'] or d['preserved']
        g=stats.setdefault(key.split('/')[0],Counter())
        g.update(cases=1,control=int(b['preserved']),trial=int(d['preserved']))
    return normalize(dict(before=before,after=after,summary=stats))

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    data=report()
    if '--record' in sys.argv:save('spectrum.json',data)
    assert data==read('spectrum.json')
    print(data['summary'])
