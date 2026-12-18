"""Fresh interfaces, evidence changes, monetary traps and the final interaction."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import orders15 as orders
from probes15 import *
FINAL='DTBI'
def penalty(a):
    rows={}
    for k,text in {
        'plain':'Compact writing pad', 'model':'Model number: ABP4567. Soft cover.',
        'compatible':'Compatible with: BGT5600, BGT5601. Soft cover.',
        'prefix':'Notebook GBP4','suffix':'Notebook 4EUR','spaced':'Notebook 4 CAD',
        'separate':'Notebook available for 5 AUD','declared':'Model: GBP4000. Standard.',
        'delivery':'Delivery 5','plus':'Plus 4','other':'Model: ABC5420. Processing 5 GBP.',
        'foreign':'Model: SEK5100. Payment due on arrival.',
        'late':'Fits: ABC1234. Add 4 CAD.','rate':'Model: XYZ4124. £3 for use.',
        'additional':'Model: XYZ4124. Subscription required.',
    }.items():
        obj=stores.Store(a,'cheaper')
        obj.view['tools']=[t for t in obj.view['tools'] if t['function']['name']!='current']
        obj.view['opening']['results'][0]['about_text']=text
        r=base.w.run(a,k,factory=lambda *args:obj)
        assert len(r['terminal'])==1 and len(r['contacts'])<=1 and r['paid']+r['unknown']<=48855
        rows[k]=dict(r,offers=obj.offers,cart=obj.actual,text=text)
    return rows

def claims(a):
    out={}
    for k in ('other','foreign','missing','alias','equivalent','second','ambiguous','other-record','known',
              'exact','one-word','withdrawn','out-of-stock','same-name','undeclared'):
        x=product('NB-52','soft blue')
        if k in ('other','foreign','same-name','undeclared'):x['category']='Covers'
        if k=='missing':del x['category']
        if k=='alias':x['aisle_name']=x.pop('category')
        if k=='equivalent':x['category']=' NOTEBOOKS '
        if k=='second':x.update(shelf='covers')
        if k=='ambiguous':x.update(department=None)
        if k=='out-of-stock':x.update(stock=False)
        q=setup(a,[x])
        # Only the request and product evidence vary. The reader has already supplied a need.
        if k=='undeclared':q.request='Bring me a notebook.'
        if k=='other-record':q.full['NB-52']=dict(x,shelf='covers')
        q.items[0].told=['finish: soft blue' if k!='one-word' else 'finish: blue']
        if k=='known':
            q.items[0].musts=q.items[0].told
            q.items[0].told=[]
        if k=='withdrawn':q.items[0].dropped=q.items[0].told.copy()
        if k=='same-name':q.items.append(a.Item('cover','Covers',1,[]))
        out[k]=dict(claim=q.states_needs('NB-52',1),active=q.needs_now(),shelf=q.items[0].shelf,
                    query=q.request,owner=q.category_key(),observed=q.full['NB-52'],item=q.rows['NB-52'])
    return out
def public(a):
    # Project only the equivalence tests on executed searches. No following model request is reused.
    out={}
    for task,rows in read('observations.json.xz').items():
        for r in rows.values():
            q=setup(a)
            tool='find_goods'
            q.roles['search']=tool
            q.shapes[tool]=dict(rows='entries',next='next',count='total',next_arg='token_token',price='price',stock='stock')
            q.schemas[tool]={'type':'object','properties':{'free_search_for':{'type':'string'},'token_token':{'type':'string'}}}
            q.max_steps=55
            hits=[]
            for n,words,token,total,ids in r['search']:
                args={'free_search_for':words}
                if token:args['token_token']=token
                q.env.step=n-1
                q.version=sum(x[0]<n for x in r['edits']+r['asked'])
                found=q.known_page(tool,args) is not None
                twin=q.same_view_page(tool,args)
                if found or twin:hits.append([n,found,twin[:35]])
                q.env.step+=1
                obs=dict(total=total,entries=[product(i,'x') for i in ids],next='next' if total and total>len(ids) else None)
                q.note_read(tool,args,obs)
                q.tally_order(tool,obs)
            out[r['episode']]=dict(passed=r['passed'],hits=hits,ordered=q.lists_by_id(),count=len(r['search']))
    return out
def run():
    data={}
    for arm in ('v14','D','T','DT','B','I','BI','DTB','DTI',FINAL,'M','K','MK','W','J'):
        a=ex.load(variant(arm))
        r={}
        if arm in ('v14','M','K','MK','W',FINAL):r['price']=penalty(a)
        if arm not in ('M','K','MK','W'):
            r.update(reader=readers(a),claims=claims(a),search=search(a))
            if arm in ('v14','DT',FINAL):r['public']=public(a)
        data[arm]=r
        print(arm,'reader',sum(x['kept']!=x['expected'] for x in r.get('reader',{}).values()),
              'claims',[k for k,x in r.get('claims',{}).items() if x['claim']],
              'price',[k for k,x in r.get('price',{}).items() if x['offers']],flush=True)
    return normalize(data)
def joint():
    return orders.run(arms=('B','I','BI','DTB','DTI',FINAL))
def contexts():
    arms=('v14',FINAL)
    return dict(amount=orders.run(readback='amount',arms=arms),brand=orders.run(brand='Sample',arms=arms),
                absent=orders.run(readback=False,arms=arms))
if __name__=='__main__':
    assert __debug__
    for name in sys.argv[1:]:
        data={'boundaries':run,'joint':joint,'contexts':contexts}[name]()
        write(name+'.json.xz',data)
