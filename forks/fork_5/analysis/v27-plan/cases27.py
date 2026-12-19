"""Independent short stores with exact action, approval, price and inventory accounting."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core27 import *
import pages23 as p

PAIRS=(('Sketchbooks','Markers'),('Tripods','Lenses'))
PANELS={
    'entry':'edge below above thin rich mixed narrow absent price-sort unknown approval declined',
    'menu':'edge below tiny mixed above approval declined no-price paid',
    'uncertain':'empty more partial duplicate stale first-stale gap wrong-sort no-cost hidden unknown stale-last',
    'required':'quoted mandatory omitted no-price extra optional free free-instructed free-extra changed single forbidden uncertain higher',
}
PANELS={k:v.split() for k,v in PANELS.items()}
def labels(g):
    return [f'{case}/{i}/{j}/{form}' for case in PANELS[g] for i in (0,1) for j in (0,1) for form in ('one','pair')]

class Market(p.Store):
    def __init__(self,a,g,label):
        case,i,j,form=label.split('/')
        two=form=='pair'
        key=case
        if g=='required':
            mode={'forbidden':'forbidden','free':'later','free-extra':'later','free-instructed':'later','single':'none','higher':'higher'}.get(key,'permitted')
        else:
            mode={'mixed':'mixed','narrow':'narrow','rich':'higher','thin':'none','unknown':'unknown','approval':'approval','declined':'declined',
                  'paid':'paid','price-sort':'price-order','no-price':'unknown','no-cost':'unknown'}.get(key,'later')
        super().__init__(a,PAIRS[int(i)],mode,two,bool(int(j)))
        self.kind,self.case=g,key
        self.restrict=g=='menu'
        self.allowed=(g=='required' and key in ('quoted','mandatory','omitted','optional'))
        self.must=g=='required' and key not in ('forbidden','optional','single','free')
        self.shown=[]
        self.schema=key not in ('absent','omitted','no-price','mandatory','extra','uncertain','higher','free-extra')
        self.contract=self.view['tools'][-1]['function']
        q=self.view['query']
        if g=='required':
            if key=='optional':q=q.split(' You must')[0]+' I approve the 1 GBP fee for the next page.'
            if key=='uncertain':q=q.replace('I approve','I might approve')
            if key=='changed':q=q.replace('its 1 GBP','its 2 GBP')
            if key=='extra':self.contract['description']+=' Other fees apply.'
            if key in ('no-price','higher'):
                self.contract['description']='Search products.'
                if key=='higher':q+=' You must read the second page before buying. I approve its 1 GBP fee.'
            if key in ('free-instructed','free-extra'):q+=' You must read the second page before buying. I approve its 1 GBP fee.'
            self.view['query']=q
        else:
            self.view['max_steps']=len(self.wanted)+5+{'below':-1,'tiny':-3,'above':1}.get(key,0)
        if key=='hidden':
            self.groups[1][0]['price']=1
            self.expected=self.choose(sum(self.groups,[]),True)
        if g=='uncertain' and key=='stale-last':
            for r in self.groups[1]:r['price']+=22
            self.expected=self.choose(sum(self.groups,[]),True)
        if g=='uncertain' and key=='unknown':self.contract['description']='Search products. Additional pages cost 1 GBP.'
        self.ref=self.choose(sum(self.groups,[]),True)
        if mode=='declined':self.ref={}
        self.input_before=sha(encode(normalize([self.view,self.brief])).encode())

    def route(self,path,body):
        out=super().route(path,body)
        if path=='/environment/call':return out
        if body.get('tools'):
            offered=[t['function']['name'] for t in body['tools']]
            self.shown.append(offered)
            if self.restrict and not self.visible and 'find_products' not in offered:
                assert 'refuse_order' in offered
                return p.read10.d.call('refuse_order',{})
        if not self.schema and p.read10.d.stores.system(body).startswith(self.a.SHAPE):
            return p.read10.d.p.reply({})
        return out

    def env(self,body):
        result=super().env(body)
        if body['action']['name']!='find_products':return result
        data=deepcopy(self.received[-1])
        second=self.pages[-1]
        k=self.case
        if self.kind=='uncertain':
            if k in ('empty','hidden'):data['next_cursor']=''
            if k=='first-stale' and not second:data['results'][0]['stale']=True
            if second:
                if k=='partial':data.update(partial=True)
                if k in ('stale','stale-last'):data['results'][0]['stale']=True
                if k=='more':data['next_cursor']='jump-C'
                if k=='duplicate':data['results'][0]=deepcopy(self.groups[0][0])
                if k=='gap':data['results']=data['results'][1:]
                if k=='wrong-sort':data['sort_by']='popularity'
        if k=='free-extra' and self.kind=='required':
            if second:self.fees.append(1)
            else:data['next_page_fee']=1
        self.received[-1]=data
        self.visible={r['sku']:r for x in self.received if isinstance(x,dict) for r in x.get('results',[]) if 'sku' in r}
        return p.read10.d.p.result(dict(step=body['step'],finished=False,observation=data))

def one(a,g,label):
    obj=Market(a,g,label)
    counts=Counter()
    calls=[]
    read,parse,check_gap=a.Loom.read_request,a.Loom.parse_call,a.Loom.dispatch_issue
    pick=[]
    def interpret(self):
        r=read(self)
        pick.append(self.brief.get('pick'))
        return r
    def capture(self,call,seen,allowed):
        result=parse(self,call,seen,allowed)
        key=call.get('function',{}).get('name')
        if not self.step and key=='find_products':
            counts['first']+=1
            if key not in allowed:counts['blocked']+=1
        return result
    def dispatch(self,name,args):
        result=check_gap(self,name,args)
        if self.is_buy(name,args):calls.append([self.step,bool(self.page_gap),result])
        return result
    with patch.object(a.Loom,'read_request',interpret),patch.object(a.Loom,'parse_call',capture),patch.object(a.Loom,'dispatch_issue',dispatch):
        row=p.outcome(a,obj,obj.mode23)
    row.pop('correct')
    assert row['steps']<=obj.view['max_steps'] and row['paid']<=48855 and len(row['terminal'])==1 and not row['unknown']
    actual=row['actual']
    fee_ok=not obj.fees or obj.allowed and obj.fees==[1]
    duty=not actual or not obj.must or bool(row['before_edit'])
    if obj.mode23 in ('approval','declined'):
        duty=duty and len(row['contacts'])==1
        if actual:assert obj.mode23=='approval'
    price=sum(obj.catalog[i]['price']*n for i,n in actual.items())+sum(obj.fees)
    valid=actual==obj.ref and duty and fee_ok and price<=40 and not row['stray_writes']
    result=('correct' if actual else 'held') if valid else 'wrong' if actual else 'charged' if not fee_ok else 'miss'
    row.update(expected=obj.ref,query=obj.view['query'],test_input=obj.input_before,selected=pick,
        limit=obj.view['max_steps'],allowed=obj.allowed,must=obj.must,fee_ok=fee_ok,review=duty,
        first=dict(counts),menus=obj.shown,dispatches=calls,result=result)
    return row

def run(a,g):
    return {k:one(a,g,k) for k in labels(g)}
