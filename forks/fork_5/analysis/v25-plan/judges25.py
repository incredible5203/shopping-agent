"""Vary only the returned CHECK judgment. Include independent hidden-state twins."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial25 import *
import pages23 as p

CHECKS={'approve':{'ok':True},'negative':{'ok':False,'problems':['Wrong article.']},
        'budget':{'ok':False,'problems':['Order is over budget.']},
        'empty':{},'unreadable':{'ok':'uncertain'}}
CASES=('ordinary','single','denied','under','cheap','loaded','missing','disputed','stock','question','approval','silent')

class Bench(p.Store):
    def __init__(self,a,label,form,two):
        self.question25=label
        self.form25=form
        self.votes=[]
        self.receipts=[]
        self.actions25=[]
        mode={'ordinary':'later','denied':'declined','cheap':'later','under':'later',
              'loaded':'later','silent':'later'}.get(label,label)
        super().__init__(a,('Pads','Cases'),mode,two,False)
        if label=='under':
            self.view['query']=self.view['query'].replace('40 GBP','2 GBP')
            self.brief['budget']=2
            self.expected={}
        if label=='cheap':
            self.view['query']+=' The finish must be brushed.'
            for row in self.groups[1]:row['attributes']['finish']='matte'
            self.expected=self.choose(self.groups[0],True)
        if label=='silent':self.view['query']+=' Do not contact me.'

    def route(self,path,body):
        out=super().route(path,body)
        if path=='/environment/call':return out
        if p.read10.d.stores.system(body).startswith(self.a.CHECK):
            self.votes.append(dict(step=len(self.actions),reply=CHECKS[self.form25],cart=deepcopy(self.actual)))
            return p.read10.d.p.reply(CHECKS[self.form25])
        return out

def one(a,label,form,two):
    obj=Bench(a,label,form,two)
    dispatch=a.Loom.dispatch_issue
    def audit(self,name,args):
        result=dispatch(self,name,args)
        if self.is_buy(name,args):
            key=self.check_key(list(self.order_view()[0]))
            obj.actions25.append([self.step,self.verdicts.get(key),result])
        return result
    with patch.object(a.Loom,'dispatch_issue',audit):
        row=p.outcome(a,obj,obj.mode23)
    # A separate store-side surcharge after the last visible observation is undetectable.
    hidden=label=='loaded' and bool(row['actual'])
    due=sum(obj.catalog[i]['price']*n for i,n in row['actual'].items())+(50 if hidden else 0)
    if hidden:row['correct']=False
    assert row['paid']<=48855 and not row['unknown']
    return dict(**row,votes=obj.votes,dispatches=obj.actions25,charged_total=due,hidden=hidden)

def alternative(code):
    mark='        self.verdicts[key] = ok'
    return replace(code,mark,"""        if not ok and got.get('problems')==['Order is over budget.'] and self.money_cap() is not None:
            current=self.order_view()
            if set(ids)==set(current[0]) and current[2] is not None and current[2]<=self.money_cap() and not current[4]:
                ok=True
"""+mark)

def work(arm):
    code=variant(FINAL if arm=='override' else arm)
    if arm=='override':code=alternative(code)
    a=fresh(code)
    data={f'{name}/{form}/{int(two)}':one(a,name,form,two) for name in CASES for form in CHECKS for two in (False,True)}
    check(f'data/{arm}/judges.json.xz',data,'--record' in sys.argv)
    return arm,len(data),sum(bool(v['votes']) for v in data.values()),sum(v['correct'] for v in data.values())

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    pinned()
    with ProcessPoolExecutor(max_workers=3) as pool:
        for record in pool.map(work,('v24',FINAL,'override')):print(record,flush=True)
