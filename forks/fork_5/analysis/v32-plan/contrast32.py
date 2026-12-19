"""Interruption, independent service scope, hidden prices and buyer choice."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial32 import *
from stores32 import Market
import fee28
TARIFFS={
 'listing':('The product price is 14.19 GBP. Reading every page is free.',0),
 'real':('The product price is 14.19 GBP. Additional lookups cost 0.02 GBP.',.02),
 'returns':('A 1.75 GBP processing fee applies only to returns. All pages are free.',0),
 'paid':('A 1.75 GBP processing fee applies per lookup. All pages are free.',1.75),
 'handling':('A 3 GBP handling fee applies only to shipping. Reading each page is free.',0),
 'usage':('A 3 GBP handling fee applies for each additional read. Reading each page is free.',3),
 'service':('A 0.50 GBP service fee applies only to assembly. Reading every page is free.',0),
 'contested':('All pages are free. Further reads cost 0.50 GBP.',.5),
 'unknown':('A 0.25 GBP service fee applies only to assembly.',0),
 'listing-first':('The lowest item price is 1 GBP. All pages are free.',0),
 'other':('All pages are free. The product price is 7 GBP.',0),
 'zero':('A 0.00 GBP lookup fee applies per read. All pages are free.',0)}
def manual(a):
    rows={}
    with patch.dict(stores31.CHARGES,TARIFFS):
        for tag in TARIFFS:
            for delay in (1,9):
                for shape in ('one','pair'):
                    key=f'{tag}/0/{delay}/{shape}'
                    for hi in (0,1):
                        obj=stores31.Shop(a,'charge31',key)
                        if hi:
                            for r in obj.groups[-1]:r['price']+=15
                            obj.ref=obj.expected=obj.choose(sum(obj.groups,[]),True)
                        with patch.object(fee28,'Store',lambda *_:obj):r=fee28.one(a,'charge31',key)
                        assert r['fees']==[obj.rate for page in r['pages'] if page and obj.rate]
                        rows[f'{tag}/{delay}/{hi}/{shape}']=r
    return rows

class Page(stores31.Market):
    def __init__(self,a,g,key):
        super().__init__(a,g,key)
        self.contract['description']='Search products. '+TARIFFS[self.tariff_label][0]
        self.input_before=sha(encode(normalize([self.view,self.brief])).encode())
def interrupted(a):
    rows={}
    with patch.object(stores31,'Market',Page):
        for label in ('listing','returns'):
            Page.tariff_label=label
            for key in stores31.labels('signal31'):
                if key.split('/')[0] in ('unknown','zero'):continue
                rows[label+'/'+key]=stores31.one(a,'signal31',key)
    return rows

class Limit(Market):
    def __init__(self,a,g,key):
        tag,mode,n,high,shape=key.split('/')
        super().__init__(a,'width32',f'page_size/{mode}/{n}/{high}/{shape}')
        self.spec=tag
        self.view['query']+=' '+{
            'entries':'Request at most three entries at a time.',
            'batch':'Never ask for more than three rows at once.',
            'fixed':'Keep the default batch size.',
            'cursorNote':'',
            'default':'',
            'conflict':''}[tag]
        props=self.contract['parameters']['properties']
        if tag=='cursorNote':props['cursor']['description']='Requesting more than three records costs 2 GBP.'
        if tag=='conflict':props['query']['description']='A non-default page size costs 2 GBP.'
        self.input_before=sha(encode(normalize([self.view,self.brief])).encode())
    def env(self,body):
        if body['action']['args'].get('page_size',0)>3 and self.spec in ('cursorNote','conflict'):self.fees.append(2)
        return super().env(body)

def controls(a):
    rows={}
    with patch.object(stores32,'Market',Limit):
        for tag in ('entries','batch','fixed','cursorNote','default','conflict'):
            for mode in ('open','yes'):
                for high in (0,1):
                    for shape in ('one','pair'):
                        k=f'{tag}/{mode}/6/{high}/{shape}'
                        r=one(a,'guard32',k)
                        r['breach']=tag in ('entries','batch','fixed') and any(v and v>3 for v in r['widths'])
                        rows[k]=r
    return rows
def run(arm,group):
    return normalize(dict(manual=manual,interrupted=interrupted,controls=controls)[group](fresh(variant(arm))))
def task32(job):
    arm,group=job
    pinned()
    data=run(arm,group)
    check(f'cross/{group}-{arm}.json.xz',data,'--record' in sys.argv)
    return arm,group,Counter(v['result'] for v in data.values()),sum(v.get('breach',False) for v in data.values())

ARMS=dict(manual=('v31','P','Q','L','R','F','O','FO','PQLR','PQLRFO','S','D','SD','PQLRSD','TPQLRSD','TPQLRSDN'),interrupted=('v31','F','O','PQLRFO','S','D','SD','PQLRSD','TPQLRSD','TPQLRSDN'),
          controls=('v31','Hw','HW','HPQLRW','PQLRFO','PQLRSD','TPQLRSD','TPQLRSDN'))
if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    subset=[k for k in sys.argv[1:] if k!='--record']
    with ProcessPoolExecutor(max_workers=7) as pool:
        for j in as_completed([pool.submit(task32,(arm,g)) for g,arms in ARMS.items() for arm in arms if not subset or arm in subset]):
            print(*j.result(),flush=True)
