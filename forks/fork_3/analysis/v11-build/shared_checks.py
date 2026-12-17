"""Compare both controllers on unchanged public operations and check model admission bytecode."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
facts = runpy.run_path(str(HERE/'space.py'))['code_facts']


load = runpy.run_path(str(HERE/'independent/probe.py'))['load']


def operations(m):
    def offline(*args,**kwargs):
        raise AssertionError('No inference or store calls allowed')
    for engine in ('Cairn','KmAsk'):
        cls = getattr(m,engine)
        ask = engine=='KmAsk'
        item = m.KM_Item if ask else m.Item
        obj = cls(dict(environment=dict(binding={},policy_view=dict(query='Buy two bowls.',tools=[],max_steps=40))))
        obj.ask_json = obj.act = offline
        obj.items = [item('bowl','bowl',2,[])]
        obj.seen_order=['B100','B101']
        obj.rows = {i:dict(sku=i,category='bowl',properties=dict(color=c,size='large')) for i,c in zip(obj.seen_order,['red','blue'])}
        obj.full = obj.rows.copy()
        obj.id_key, obj.price_key = 'sku','price'
        for val in (0,-1,12,12.5,True,None,'invalid','3,225.05 USD','$12.75',{'value':10},{'value':False}):
            obj.rows['B100']['price'] = val
            yield engine,'listed_price',obj.price_of('B100')
        obj.category_key=lambda:'category'
        yield engine,'properties',obj.key_table()
        yield engine,'spread',sorted(vars(obj).get('key_spread',{}).items())
        assert bool(vars(obj).get('key_spread'))==ask
        obj.ident = lambda record,*args:record.get('sku')
        words = 'The delivery charge depends on your basket.'
        for entry in ({'sku':'B100','note':words},{'notice':words},{'message':{'notes':words}},
                      {'notice':[words,'Hello']},['Hello'],{}):
            yield engine,'notes',obj.loose_lines(entry)
        obj.heard.add(words)
        yield engine,'notes',obj.loose_lines(dict(note=words))
        obj.schemas = {'find':{'type':'object','properties':{'category':{'type':'string'},'max_price':{'type':'number'}}}}
        obj.shelf_args = lambda _:['category']
        obj.cap_modes = lambda _:{}
        obj.unnamed_cap = lambda _:['max_price']
        for caps in ([],['max_price'],['max_price','max_fee']):
            obj.cap_keys = lambda _:caps
            result = obj.cap_template()
            if not caps:
                assert bool(result)==ask
            yield engine,'search_cap',result
        obj.read_shape = lambda name,obs:dict(rows='items',count='total',next='more',next_arg='cursor')
        for total,more in ((4,'two'),(4,2),(4,None),(False,1),(3,True),(3,[])):
            page = dict(items=[obj.rows['B100']],total=total,more=more)
            for record in (page,dict(result=page),None):
                yield engine,'paging',obj.paging('find',record)
        spelling = m._km_FIRST_SPELLING if ask else m._FIRST_SPELLING
        other = m._FIRST_SPELLING if ask else m._km_FIRST_SPELLING
        spelling.clear()
        other.clear()
        fold = m._km_fold_twins if ask else m._fold_twins
        for data in ({'Color':'Red','color':'Blue','sku':'B100'},
                     [{'product_id':'A1','Product ID':'A2','color':'blue'}],
                     {'details':[{'Size':'large','size':'large','height':2}]}):
            yield engine,'spelling',(fold(data),dict(spelling))
            assert not other
        if not ask:
            for phrase in ('bowls','red bowl','cup','two bowls',''):
                yield engine,'goals',obj.item_for(phrase)
            obj.cart_lines={'B100':1}
            obj.brief.update(budget_unit='USD')
            obj.read_bill(dict(lines=[dict(sku='B100',quantity=1,price=11)],total=11),True)
            assert obj.price_of('B100')==11
            yield engine,'current_price',obj.price_of('B100')


def main(sources):
    assert __debug__ and len(sources)==3
    assert hashlib.sha256(sources[0].read_bytes()).hexdigest()==runpy.run_path(str(HERE/'build.py'))['PARENT']
    models = [load(p)[0] for p in sources]
    names = sorted(k for k in vars(models[0]) if k.startswith('_spend_') and callable(getattr(models[0],k)))
    assert '_spend_fits' in names and '_spend_note' in names
    for name in names:
        assert all(facts(getattr(m,name).__code__)==facts(getattr(models[0],name).__code__) for m in models[1:])
    for cls in ('Cairn','KmAsk'):
        for method in ('think','model_room'):
            base = getattr(getattr(models[0],cls),method)
            assert all(facts(getattr(getattr(m,cls),method).__code__)==facts(base.__code__) for m in models[1:])
    trials = [list(operations(m)) for m in models]
    assert trials[1:]==[trials[0]]*2
    print(json.dumps(dict(sources=[hashlib.sha256(p.read_bytes()).hexdigest() for p in sources],
                          checks=len(trials[0]),by_operation=Counter(k+'.'+n for k,n,_ in trials[0]),
                          unchanged=names+['Cairn.think','Cairn.model_room','KmAsk.think','KmAsk.model_room'],
                          identical=True),indent=2))


if __name__=='__main__':
    main(list(map(Path,sys.argv[1:])))
