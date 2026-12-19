"""Paired catalogues with a separate full-inventory and review oracle."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core29 import *
import cases28,cases27,pages23 as p
FAMILIES=(('Bike lights','Pumps'),('Cushion covers','Throws'))
CASES={
    'short29': 'two single earlier later higher low mixed sorted sold outlier silent schema thin priced changed partial stale repeated count approval denied cancel',
    'restart29':'transient late permanent dearer full price denied cost renewal drift duplicate changed reply unmarked head blank',
    'continuation29':'empty empty7 empty8 empty9 end null blank complete none unknown unknown-low unknown-safe label cheap actual partial stale repeated count lower broken unknown-full',
}
CASES={g:s.split() for g,s in CASES.items()}

class Market(cases28.Market):
    def __init__(self,a,g,label):
        k,f,r,shape=label.split('/')
        mode={'approval':'approval','denied':'declined','cancel':'update','priced':'paid','mixed':'mixed'}.get(k,'later')
        p.Store.__init__(self,a,FAMILIES[int(f)],mode,shape=='pair',bool(int(r)))
        self.kind,self.case=g,k
        self.shown=[]
        self.schema=k!='schema'
        self.restrict=k=='silent'
        self.contract=self.view['tools'][-1]['function']
        self.allowed=self.must=False
        self.review28=k in ('approval','denied','cancel')
        self.declined=k in ('denied','cancel')
        self.ordered=k in ('sorted','cheap','label','actual','price')
        offset={'earlier':3,'later':5,'empty7':7,'empty8':8,'empty9':9,'actual':8}.get(k,4 if g=='short29' else 6)
        self.view['max_steps']=len(self.wanted)+offset
        if g=='restart29':
            if k=='late':self.view['max_steps']+=1
            if k=='head':self.view['max_steps']-=1
            if k=='cost':self.contract['description']='Search listings. Additional pages cost 1 GBP.'
            if k=='unmarked':self.contract['description']='Search items.'
        if k.startswith('unknown'):self.contract['description']='Search listings.'
        if k in ('full','single','complete','end','unknown-full'):self.groups=self.groups[:1]
        if k=='thin':
            self.groups=[x[:2] for x in self.groups]
        if k in ('dearer','higher','unknown-safe','label','actual','broken'):
            for j,row in enumerate(sum(self.groups,[])):row['price']=j+2
        if k in ('low','unknown-low','lower'):self.groups[0][1]['price']=5
        if k=='sold':
            for row in self.groups[0]:row['stock']=0
        if k=='outlier':self.groups[-1][1]['stock']=0
        self.ref=self.choose(sum(self.groups,[]),True)
        assert self.ref
        self.expected={} if self.declined else self.ref
        self.input_before=sha(encode(normalize([self.view,self.brief])).encode())

    def env(self,body):
        out=p.Store.env(self,body)
        if body['action']['name']!='find_products':return out
        obs=deepcopy(self.received[-1])
        k=self.case
        if self.ordered:obs['sort_by']='price'
        if k.startswith('empty') or k in ('end','broken'):obs['next_cursor']=''
        if k=='blank' and self.kind!='restart29':obs['next_cursor']='  '
        if k=='null':obs['next_cursor']=None
        if self.kind=='restart29' and self.pages[-1] and k=='cost':self.fees.append(1)
        if k=='none':obs.pop('next_cursor')
        if self.kind=='restart29' and not self.pages[-1]:
            if len(self.pages)==1 or k=='permanent':obs['next_cursor']=' ' if k=='blank' else ''
            elif k=='renewal':obs['results'][0]['price']+=2
            elif k=='drift':obs['total']+=2
            elif k=='reply':obs={'error':'No fresh data.'}
        if self.pages[-1]:
            if k=='stale':obs['results'][0]['stale']=True
            if k in ('duplicate','repeated'):obs['results'][0]=deepcopy(self.groups[0][0])
            if k=='partial':obs['partial']=True
            if k=='count':obs['total']+=1
            if k=='changed':obs['sort_by']='rating'
        self.received[-1]=obs
        self.visible={r['sku']:r for x in self.received if isinstance(x,dict) for r in x.get('results',[]) if 'sku' in r}
        return p.read10.d.p.result(dict(step=body['step'],finished=False,observation=obs))

def one(a,g,label):
    obj=Market(a,g,label)
    with patch.object(cases28,'Market',lambda *_:obj):
        row=cases28.one(a,g,label)
    reads=[v for act,v in zip(row['actions'],row['observations']) if act['name']=='find_products']
    n=next((i for i,c in enumerate(row['actions']) if c['name']=='insert'),len(row['actions']))
    before=[v for c,v in zip(row['actions'][:n],row['observations'][:n]) if c['name']=='find_products']
    exact=bool(before and (len(obj.groups)==1 or row['before_edit']) and
        all(v.get('total')==sum(map(len,obj.groups)) and not v.get('partial') and v.get('sort_by')==before[0].get('sort_by') for v in before)
        and {r['sku'] for v in before for r in v.get('results',[]) if not r.get('stale')}=={r['sku'] for page in obj.groups for r in page})
    row.update(complete=exact,unproven_payment=bool(row['actual'] and not exact),
               seen_before=len(before),read_count=len(reads),margin=row['limit']-len(obj.wanted))
    return row

def run(a,g):
    return {k:one(a,g,k) for k in (f'{case}/{f}/{r}/{sh}' for case in CASES[g]
                                for f in (0,1) for r in (0,1) for sh in ('one','pair'))}
