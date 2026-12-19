"""Vary only the catalogue, requested shelves and attempted lines."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core20 import *
import transfer

def change(code,mode):
    if mode=='base':return code
    assert mode in ('wide','axis','strict','separate','multi','scoped')
    anchor="        self.key_memo['category'] = (self.rows_rev, best[1] if best else None)"
    assert code.count(anchor)==1
    head="""        axes = [k for k in counts if _words(k) in ('category','product category','aisle','aisle name','department','shelf')]
"""
    if mode=='wide':
        body="""        if axes:
            best = None,axes[0]
"""
    else:
        body="""        if best and _words(best[1]) in ('currency','currency code','seller','vendor','brand','availability','status','color','colour','country'):
            verified = [k for k in axes if present[k] == total and any(
                item.shelf and item.shelf in counts[k] for item in self.items)]
            if len(verified) == 1 and len(axes) == 1:
                best = None,verified[0]
"""
        if mode=='strict':body+="""            else:
                best = None
"""
    if mode in ('separate','multi','scoped'):
        old="present[k] == total and any(\n                item.shelf and item.shelf in counts[k] for item in self.items)"
        condition="len(counts[k]) > 1 and present[k] == total and self.items and all(\n                item.shelf and item.shelf in counts[k] for item in self.items)"
        if mode!='separate':condition=condition.replace('self.items and all(', 'len({v.shelf for v in self.items}) > 1 and all(')
        assert old in body
        body=body.replace(old,condition)
        if mode=='scoped':
            point="        labels = {i:_words(str(self.rows[i].get(category) or '')) for i in bag}"
            assert code.count(point)==1
            guard="""        if len(self.items) == 1 and _words(category or '') in ('currency','currency code','seller','vendor','brand','availability','status','color','colour','country'):
            keys = {k for row in self.rows.values() for k in row if _words(k) in FIELD_OWNERS}
            shelf = self.items[0].shelf
            if len(keys) == 1 and shelf and shelf.casefold() in self.request.casefold():
                axis = next(iter(keys))
                if any(r.get(axis) == shelf for r in self.rows.values()):
                    if any(self.rows[i].get(axis) and not self.owns(self.items[0],str(self.rows[i][axis])) for i in bag):
                        return 'wrong category'
"""
            code=code.replace(point,guard+point)
    return code.replace(anchor,head+body+anchor)

def sample(a,family,shape,via,side,reverse=False):
    first,second,category,detail = {
        'kitchen':('cups','lids','category',('capacity','diameter')),
        'parts':('sensors','adapters','productCategory',('sensitivity','connector')),
        'craft':('paper','ink','aisle',('texture','viscosity')),
        'wear':('scarves','pins','department',('weave','clasp')),
    }[family]
    q=transfer.init(a.Loom,[dict(ref='Q-1',list_price=7,line_count=1)],unit='EUR')
    q.rows.clear()
    q.items=[]
    shelf=[first] if shape=='single' else [first,second]
    q.items_of_brief({'items':[dict(name=label,shelf=label,quantity=1,musts=[]) for label in shelf]})
    q.request='Buy one from '+(' and one from '.join(shelf))+'.'
    rows=[]
    for j,key in enumerate((first,second,first,second)):
        row=dict(ref='S-'+str(j+10),title='product '+str(j),list_price=8+j,stock=4)
        if via!='bare':row[category]=key
        if via=='sparse' and j==2:del row[category]
        if via=='compete':row['shelf']='accessories' if j%2 else 'bundles'
        if via in ('enum','vendor'):row['vendor']='north'
        if via=='enum':q.schemas['search']={'properties':{'vendor':{'enum':['north']}}}
        if via=='collision':row['brand']=second if key==first else first
        if via in ('money','sparse','compete','bare','enum'):row['currency']='EUR'
        if via=='consensus':q.schemas['search']={'properties':{category:{'enum':[first,second]}}}
        if via=='mixed':row['status']='available'
        if via=='opaque':row['section']=row.pop(category)
        row['attributes']={detail[j%2]:('large' if j<2 else 'small')}
        rows.append(row)
    if reverse:rows=rows[::-1]
    q.absorb({'results':rows})
    key=q.category_key()
    candidates=[q.item_ids(n+1) for n in range(len(shelf))]
    expected=[sorted(['S-10','S-12'])] if shape=='single' else [['S-10','S-12'],['S-11','S-13']]
    chosen=['S-10'] if shape=='single' else ['S-10','S-11']
    if side=='other':chosen=['S-11'] if shape=='single' else ['S-10','S-12']
    lines=[dict(ref=i,line_count=1,list_price=q.rows[i]['list_price']) for i in chosen]
    q.note_cart('addItem',dict(fullPicks=[dict(whichProduct=i,lineQty=1) for i in chosen]),
                dict(selection_items=lines,amount_due=sum(l['list_price'] for l in lines)))
    issue=q.basket_issue(q.order_view())
    dispatch=transfer.pay(q)
    assert not any(e['kind'] in ('crash','soft_crash') for e in q.trace)
    return dict(column=key,candidates=candidates,groups=[sorted(x) for x in candidates]==expected,
                table=sorted({r[0] for r in q.key_table()}),issue=issue,dispatch=dispatch,
                correct=(dispatch=='dispatch')==(side=='right'))

def run(code):
    a=ex.load(code)
    data={}
    for family in ('kitchen','parts','craft','wear'):
        for shape in ('single','multi'):
            for via in ('clean','money','vendor','enum','mixed','collision','consensus','compete','sparse','bare','opaque'):
                for side in ('right','other'):
                    for reverse in (False,True):
                        name='/'.join([family,shape,via,side,str(int(reverse))])
                        data[name]=sample(a,family,shape,via,side,reverse)
    return normalize(data)

def metrics(data):
    groups={}
    for key,v in data.items():
        family,shape,via,side,reverse=key.split('/')
        label=shape+'/'+via
        row=groups.setdefault(label,Counter())
        row['count']+=1
        row['groups']+=v['groups']
        row['right' if side=='right' else 'wrong']+=v['dispatch']=='dispatch'
    return normalize(groups)

if __name__=='__main__':
    assert __debug__
    for key in ('base','wide','axis','strict'):
        code=SOURCE.decode() if key=='base' else change(space()[0],key)
        data=run(code)
        print(key,len(code.encode()),metrics(data),flush=True)
        save('data/profile-'+key+'.json.xz',data)
