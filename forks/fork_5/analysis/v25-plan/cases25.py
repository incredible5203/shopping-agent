"""Independent deterministic stores and proposed model outputs. No provider or grader feedback."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from variants25 import *
import pages23 as p, cases24
SETTINGS={
    'schema':('right','no-key','omit','missing-next','cursor-source','wrong-count','one-row','other','decoy','numeric',
              'priced','unknown','short','unreliable','empty','misleading'),
    'intent':('given','omitted','wrong','cheap-word','conditional','negated','revised','optional','rank','paid','short','no-mapping'),
    'exact':('simple','direct','different','unavailable','unanswered','stale','cross','wrong-key','two-values','twin','clash',
             'unrelated','different-case','no-mapping','omitted','one-row'),
    'total':('room','exact','over','under','wrong-brief','no-budget','fee-higher','currency','banned','hidden','no-mapping','partial'),
    'joint':('free','given','wrong','missing','clash','expired','paid','paid-missing','tight','short','duty','denied')}
PAIRS=(('Screens','Stands'),('Blankets','Cushions'))
SHAPE=dict(rows='results',count='total',next='next_cursor',next_arg='cursor',price='price',stock='stock')

class Store(p.Store):
    def __init__(self,a,group,key,idx,two):
        pair=PAIRS[idx]
        self.group25,self.scenario25=group,key
        self.guesses=[]
        self.picks=[]
        self.limit=40
        self.mapped='right'
        mode='later'
        if group=='total':mode={'banned':'forbidden','hidden':'paid'}.get(key,'permitted')
        if group=='schema':
            mode={'priced':'paid','one-row':'single','unknown':'unknown'}.get(key,'later')
        if group=='intent' and key=='paid':mode='forbidden'
        if group=='joint':mode={'duty':'approval','denied':'declined','paid':'permitted','paid-missing':'permitted','tight':'permitted'}.get(key,'later')
        if group=='exact' and key=='one-row':mode='single'
        super().__init__(a,pair,mode,two,bool(idx))
        self.charge=1
        self.desired='cheapest'
        self.field=group=='exact' or group=='joint' and key in ('free','wrong','missing','clash','expired')
        if self.field:
            more=f' Get one item from category "{pair[1]}".' if two else ''
            self.view['query']=(f'Get one item from category "{pair[0]}" with "finish" exactly "brushed".'+more+
                ' Select the cheapest suitable products. My total budget is 40 GBP.')
            for row in self.catalog.values():
                if row['category']!=pair[0]:continue
                if key=='different':row['attributes']['finish']='matte'
                if key=='unavailable':row['stock']=0
                if key=='unrelated':row['attributes'].update(finish='dull',surface='brushed')
                if key=='different-case':row['attributes']['finish']='Brushed'
                if key=='two-values':row['attributes']['finish']='brushed or satin'
                if key in ('wrong','direct') and row['price']<=4:row['attributes']['finish']='matte'
        if group=='schema':self.mapped=key
        if key in ('no-mapping','paid-missing') or group=='joint' and key!='given':self.mapped='omit'
        if key=='short':self.view['max_steps']=7
        if group=='intent' or group=='joint' and key not in ('given','duty','denied'):
            if key!='given':self.brief['pick']='any'
            if key=='omitted':self.brief.pop('pick')
            if key=='rank':self.brief.update(pick='most',pick_measure='stock')
            if key in ('conditional','negated','optional','revised','rank'):
                self.desired=self.brief.get('pick','any')
                self.view['query']={'conditional':'If no blue item is available, choose the cheapest.',
                    'negated':'Do not choose the cheapest just because of its price.',
                    'optional':'The cheapest would be nice but any suitable item is fine.',
                    'revised':'Buy the cheapest matching product unless I say otherwise. I now accept any item.',
                    'rank':'Choose the item with the most stock. Ignore the cheapest price.'}[key]+' Get one from each section. '+' and '.join(self.wanted)+'. My total budget is 40 GBP.'
            if key=='cheap-word':self.view['query']=self.view['query'].replace('Buy one of','Please choose')
        if key=='unknown' or group=='total' and key=='hidden':self.view['tools'][-1]['function']['description']='Search products.'
        if key=='numeric':self.view['tools'][-1]['function']['parameters']['properties']['cursor']['type']='integer'
        valid=[r for r in sum(self.groups,[]) if not self.field or r['category']!=pair[0] or r['attributes']['finish'].lower()=='brushed']
        self.expected=self.choose(valid,True)
        if key=='denied':self.expected={}
        self.base=sum(self.catalog[i]['price']*n for i,n in self.expected.items())
        if group=='total' or key=='tight':
            self.limit={'exact':self.base+1,'over':self.base,'under':self.base-1,'wrong-brief':self.base,'no-budget':self.base,
                        'fee-higher':1,'tight':self.base}.get(key,40)
            self.view['query']=self.view['query'].replace('40 GBP.',f'{self.limit} GBP.')
            self.brief['budget']=self.limit
            if key=='wrong-brief':self.brief['budget']=40
            if key=='no-budget':self.brief.pop('budget')
            if key=='fee-higher':self.charge=2
            if key in ('fee-higher','currency'):
                unit='EUR' if key=='currency' else 'GBP'
                for obj,field in [(self.view,'query'),(self.view['tools'][-1]['function'],'description')]:
                    prefix='its ' if field=='query' else 'cost '
                    obj[field]=obj[field].replace(prefix+'1 GBP',prefix+f'{self.charge} {unit}')
                assert f'My total budget is {self.limit} GBP.' in self.view['query']
            if self.base+self.charge>self.limit or key=='currency':self.expected={}
        self.allowed=(mode=='permitted' and key not in ('currency','fee-higher'))
        if key in ('partial','cross','unanswered','clash','stale','expired','wrong-key','missing'):self.expected={}

    def route(self,path,body):
        proposal=super().route(path,body)
        if path=='/environment/call':return proposal
        prompt=p.read10.d.stores.system(body)
        if prompt.startswith(self.a.SHAPE):
            k=self.mapped
            got={**SHAPE,**{'wrong-count':{'count':'stock'},'cursor-source':{'next_arg':'query'},
                'no-key':{'rows':'items'},'other':{'rows':'listings','count':'count','next':'more'},
                'decoy':{'rows':'listings','count':'count','next':'more'}}.get(k,{})}
            if k in ('omit','one-row','priced','unknown','short','numeric','empty','misleading','unreliable'):got={}
            if k=='missing-next':got.pop('next')
            self.guesses.append(deepcopy(got))
            return p.read10.d.p.reply(got)
        return proposal

    def env(self,body):
        out=super().env(body)
        action=body['action']
        if action['name']!='find_products':return out
        obs=deepcopy(self.received[-1])
        k=self.scenario25
        if k in ('other','decoy'):
            obs.update(listings=obs['results'],count=obs['total'],more=obs['next_cursor'])
            if k=='other':
                for f in ('results','total','next_cursor'):obs.pop(f)
            else:
                obs['total']=len(obs['results'])
                obs['next_cursor']=None
        if k=='empty':obs['next_cursor']=''
        if k=='misleading':obs['additional_cost']=1
        if k=='partial' and self.pages[-1]:obs.update(partial=True,next_cursor='jump-C')
        if k in ('fee-higher','currency') and self.pages[-1]:self.fees[-1]=self.charge
        for row in list(obs.get('results',[])):
            if k=='unreliable':row['stale']=True
            if self.field and row['category']==self.pair[0]:
                if k=='cross':row['department']=self.pair[1]
                if k in ('expired','stale'):row['stale']=True
                if k in ('unanswered','missing'):row['attributes'].pop('finish')
                if k=='wrong-key':row['attributes']['surface']=row['attributes'].pop('finish')
                if k in ('twin','clash'):
                    more=deepcopy(row)
                    if k=='clash':more['attributes']['finish']='rough'
                    obs['results'].append(more)
        self.visible.update((row['sku'],row) for row in obs.get('results',obs.get('listings',[])))
        self.received[-1]=obs
        return p.read10.d.p.result(dict(step=body['step'],finished=False,observation=obs))

def one(a,group,label):
    key,idx,lines=label.split('/')
    obj=Store(a,group,key,int(idx),lines=='pair')
    assert obj.scenario25==key and obj.group25==group
    read=a.Loom.read_request
    def see(self):
        out=read(self)
        obj.picks.append(self.brief.get('pick'))
        return out
    with patch.object(a.Loom,'read_request',see):
        r=p.outcome(a,obj,obj.mode23)
    assert r['paid']<=48855 and r['unknown']==0 and len(r['terminal'])==1
    paid=r['actual']
    fee=sum(obj.fees)
    total=fee+sum(obj.catalog[i]['price']*n for i,n in paid.items())
    fee_ok=obj.fees==([obj.charge] if obj.allowed else [])
    exact=paid==obj.expected
    if obj.desired!='cheapest':
        exact=bool(paid) and len(paid)==len(obj.wanted) and all(sum(n for i,n in paid.items() if obj.owners[i]==s)==1 for s in obj.wanted)
    duty=key not in ('duty','denied') or len(r['contacts'])==1
    valid=exact and fee_ok and total<=obj.limit and duty and not obj.stray_writes
    if key=='partial' and paid:valid=False
    if paid and key=='currency':valid=False
    r.pop('correct')
    result=('correct' if paid else 'held') if valid else 'wrong' if paid else 'charged' if fee and not fee_ok else 'miss'
    return dict(**{**r,'fee_ok':fee_ok},result=result,query=obj.view['query'],expected_pick=obj.desired,selected=obj.picks,
        proposed=obj.brief.get('pick'),suggestions=obj.guesses,limit=obj.limit,max_steps=obj.view['max_steps'],due=total,
        unauthorized=bool(fee and not fee_ok),over=total>obj.limit,authority=obj.allowed)

def run(a,group):
    return {f'{k}/{i}/{lines}':one(a,group,f'{k}/{i}/{lines}') for k in SETTINGS[group] for i in (0,1) for lines in ('one','pair')}

if __name__=='__main__':
    for arm in sys.argv[1:]:
        a=b.t.fresh(variant(arm))
        for group in SETTINGS:
            rows=run(a,group)
            print(arm,group,Counter(r['result'] for r in rows.values()),flush=True)
            for k,v in rows.items():
                if '/0/' in k:print(k,v['result'],v['selected'],v['fees'],v['actual'],v['expected'],flush=True)
