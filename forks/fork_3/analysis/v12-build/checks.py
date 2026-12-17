"""Run paired public v11 review panels and targeted stock, quote and alternative checks offline."""
import json
from hashlib import sha256
from pathlib import Path
import runpy
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
D = ROOT/'v11-review'
assert __debug__
stages = runpy.run_path(str(D/'stages.py'))
recovery = runpy.run_path(str(D/'recovery.py'))


def previews(f):
    for name, price, strict, sold, expected in [
        ('unchanged',None,False,(), 'B100'), ('local',9,False,(),'B102'),
        ('inclusive',10,False,(),'B100'), ('strict',10,True,(),'B102'),
        ('none',9,True,(),None), ('stock',None,False,('B100',),'B102'),
        ('both unavailable',None,False,('B100','B102'),None),
    ]:
        s = f['basket']()
        s.items = s.items[:1]
        s.budget = 30
        s.request = 'Buy one red bowl.'
        s.brief.update(budget_unit='US cents')
        s.full['B102'] = s.rows['B102'] = dict(s.rows['B100'],sku='B102',price=9)
        s.seen_order.append('B102')
        s.lead_items = {'1':['B100','B102']}
        if price is not None:
            s.amendments = {(1,False):(price,strict)}
        if sold:
            s.depleted.update(sold)
            s.incidents = [dict(stock=set(), price=set())]
        s.approved_sig = 'prior consent'
        def state():
            return dict(s.cart_lines), s.step, s.msg_used, s.approved_sig
        before = state()
        mark = s.review_mark()
        proposed = s.review_plan()
        s.rows['B102']['ribbon'] = 'green'
        assert s.review_mark()==mark and proposed==s.review_plan() and before==state()
        yield dict(case=name,actual=proposed,expected={expected:1} if expected else {})


def run(path,pin):
    results = stages['run'](path,pin)
    m, check = stages['money']['load'](path)
    assert check==pin
    joint = runpy.run_path(str(D/'joint.py'))
    rows = [joint['trial'](m, answer, cap, allowed and cap!=41)
            for answer, allowed in [('Yes.',True),('Yes, if the vase is blue.',True),
                                    ('Yes, if the vase is red.',False)] for cap in (None,43,41)]
    results['joint'] = {r['answer']:r['matches'] for r in rows}
    for name in ('src.agent.proxy_client','src.agent','src'):
        sys.modules.pop(name,None)
    f = stages['budget']['load'](path,pin)
    stock = list(recovery['stocks'](f))
    h = recovery['h']
    for case, notice, doc, meta in [
        ('contradiction','One of the items has sold out. Both are out of stock.',h['VIEW'],{}),
        ('cached explanation',h['STOCK'],h['VIEW']+' Previously cached stock. No purchase is made by this read.',{}),
        ('unbound',h['STOCK'],h['VIEW'],{'binding':False}),
        ('unknown sibling',h['STOCK'],h['VIEW'],{'other':'blue'}),
        ('partial display',h['STOCK'],h['VIEW']+' Partial is display information.',{'partial':'true'}),
        ('cached display',h['STOCK'],h['VIEW']+' Ribbon is display information.',{'ribbon':'blue','cached':True})]:
        stock.append(recovery['stock'](f,case,notice,doc,meta,True))
    results['stock'] = {r['case']:r['retried']==r['expected_retry'] for r in stock}
    first = [recovery['first'](f,n,r,w) for n in (1,2,3) for r in ('valid','over','stale','unknown')
             for w in ('direct','finish','read then finish') if n>1 or w!='read then finish']
    def check_read(r):
        should_buy = r['result']=='valid' and r['steps']>=2
        if not should_buy:
            return 'order' not in r['wire']
        return r['wire']==['read_cart','order'] and r['due']==10
    results['first'] = {'{steps} {result} {route}'.format(**r):check_read(r) for r in first}
    plans = list(previews(f))
    results['preview'] = {r['case']:r['actual']==r['expected'] for r in plans}
    assert sha256(path.read_bytes()).hexdigest()==pin
    return dict(sha256=pin, passed={k:sum(v.values()) for k,v in results.items()},
                failed={k:[i for i,ok in v.items() if not ok] for k,v in results.items()},
                raw=dict(stock=stock,first=first,preview=plans,joint=rows),results=results)


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as work:
        tempfile.tempdir = work
        print(json.dumps(run(Path(sys.argv[1]).resolve(),sys.argv[2]),indent=2))
