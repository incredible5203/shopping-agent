"""Cross the two-line driver with independent catalogue metadata and a new pair of domains."""
from core20 import *
import products20 as p

OTHER={'workshop':('awl','vise','equipment','clamps'),'travel':('pouch','flask','travel goods','drinkware')}
def run(code):
    a=ex.load(code)
    data={}
    class Cross(p.Shop):
        def __init__(self,a,family,group,case):
            super().__init__(a,family,group,case)
            rows=self.view['opening']['results']
            if lane=='constant':
                for r in rows:r.update(currency='GBP',vendor='Town Market')
            if lane=='brand':
                right,left=rows[1]['category'],rows[0]['category']
                rows[0]['brand'],rows[1]['brand']=right,left
            if lane=='sparse':
                rows[1].pop('category')
                rows[0]['status']=rows[1]['status']='available'
            if lane=='two-axes':
                for r in rows:r.update(shelf='gift selection',currency='GBP')
            if lane=='reversed':
                rows.reverse()
                for r in rows:r['currency']='GBP'
    with patch.dict(p.FAMILIES,OTHER),patch.object(p,'Shop',Cross):
        for lane in ('constant','brand','sparse','two-axes','reversed'):
            for family in OTHER:
                for group in ('shared','mixed'):
                    for case in ('both','one','double','swap','unequal','dear','over','opposite','pending'):
                        data['/'.join((family,group,lane,case))]=p.one(a,family,group,case)
    return normalize(data)
