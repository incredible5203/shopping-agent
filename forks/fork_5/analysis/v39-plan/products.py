"""New product families in a known store. Compute the unique feasible minimum from fresh rows."""
import sys,itertools
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from fresh import *
PRODUCTS=[('planter','glaze','matte','glossy'),('backpack','closure','zipper','buckle'),('towel','weave','waffle','plain')]
def one(m,product,template,phrasing,order,tolerance):
    noun,field,want,other=product
    attrs=[field,'color']
    if order:attrs.reverse()
    class Plan(h.Stub):
        def brief(self,p,n):
            d=json.loads(super().brief(p,n))
            d['ask_first']=attrs
            return json.dumps(d)
        def plan(self,p,n):
            return json.dumps(dict(ask=[dict(item=1,label=k,hint='') for k in attrs]))
    def edit(s):
        alternate(s)
        s['message_budget']=1
        question=[f'Ask me about my {field} before ordering.',f'Find out which {field} I need, so ask me first.',f'Please check my {field} preference with me.'][template]
        s['query']=f'I need one new {noun}. Buy the cheapest suitable one at up to 6000 US cents. {question} Finish without an order if nothing qualifies. You have 30 steps and at most one message.'
        catalog=s['catalog'][:4]
        for j,r in enumerate(catalog):
            r.update(category=noun+'s',title=r['brand']+' '+noun,description='One '+noun+'.',note=None,in_stock=True,price=[1200,2200,2700,900][j],
                     attributes={field:other if j==0 else want,'color':['red','blue','blue','red'][j],'condition':'used' if j==3 else 'new'})
        s['catalog']=catalog
        s['shopper'].update(hidden_needs=[dict(id=field,keywords=[field],reply=[f'I need {want} for the {field}.',f'My {field} has to be {want}, please.'][phrasing])],
                            open_topics={} if tolerance else dict(color=['color']),stated_topics=dict(condition=['condition']))
        line=s['requirements']['lines'][0]
        line.update(name=noun,conditions=[dict(attr=k,op='eq',value=v,source='shopper' if k==field else 'request') for k,v in [('category',noun+'s'),('condition','new'),(field,want)]])
        s['requirements']['budget']=6000
        valid=[x for x in catalog if x['attributes']['condition']=='new' and x['attributes'][field]==want]
        best=min(valid,key=lambda x:x['price'])
        assert best==catalog[1]
        s['acceptable_finals']=[dict(decision='order',lines=[dict(id=best['id'],units=1)])]
    h.NOUN[noun]=noun
    r=record(m,IDS[13],stub_class=Plan,edit=edit)
    return dict(product=noun,field=field,template=template,phrasing=phrasing,requested_first=int(not order),tolerant=tolerance,**r)
def group(arm):
    m=load(arm)
    rs=[dict(arm=arm,**one(m,*p)) for p in itertools.product(PRODUCTS,range(3),range(2),range(2),range(2))]
    print(arm,Counter((r['end'],r['grade']) for r in rs),flush=True)
    return rs
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(3) as pool:
        write('products.csv',sum(pool.map(group,['B','T','L']),[]))
