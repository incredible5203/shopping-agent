"""Public offline checks for evidence, repeat reads, and remaining duties."""
from hashlib import sha256
from pathlib import Path
import json
import runpy
import sys

BASE = Path(__file__).resolve().parents[1]
reader = runpy.run_path(str(BASE/'v10-build/evidence_tests.py'))
Store, add, patch = (reader[k] for k in ('Store','add_tool','patch_cart'))
VIEW = reader['VIEW'] + ' Each new quote_revision supersedes the last and binds checkout.'


def stock(f):
    for mode in ('current','wrong variant','stale','isolated page','both','late partial','anonymous plural','same revision','old revision'):
        s = f['basket']()
        s.cart_lines['C200'] = 1
        s.max_steps = 55
        s.brief.update(budget_unit='US cents')
        s.budget = 30
        s.full['C202'] = s.rows['C202'] = dict(s.rows['C200'],sku='C202',price=12)
        s.seen_order.append('C202')
        table = dict(lines=[dict(sku=i,stock=i=='B100' and mode!='both',quantity=q)
                            for i,q in s.cart_lines.items()])
        detail = mode in ('wrong variant','stale','isolated page')
        if detail:
            add(f,s,'open','open','Read current stock and price.' if mode!='stale' else 'Read a cached result.',sku=dict(type='string'))
        else:
            add(f,s,'cart_view','read_cart',VIEW)
        if mode.endswith('revision'):
            table.update(quote_revision=2 if mode=='same revision' else 1,cart_id='A')
            s.read_bill(dict(lines=[dict(sku=i,quantity=1,price=s.rows[i]['price']) for i in s.cart_lines],
                             total=21,quote_revision=2,cart_id='A'),True)
            assert s.receipt()
        if mode=='late partial':
            table['partial']=True
        store = Store(f,s,'An item is unavailable. Check your products for stock.' if mode=='anonymous plural' else reader['STOCK'],
                      lambda c:sum(s.rows[i]['price']*q for i,q in c.items()),lambda:table)
        store.refuse(s)
        if detail:
            row = dict(s.rows['C200'],stock=False)
            if mode=='wrong variant':
                row['variant']='red'
            s.fresh_evidence('open',row)
        else:
            assert s.act('read_cart',{})
        patch(s,'C200',0)
        patch(s,'C202',1)
        s.max_steps = s.step + 1
        s.act('order',{})
        expected = 22 if mode in ('current','same revision','anonymous plural') else None
        yield store.report(s,'stock',mode,expected)


def binding(f):
    for mode in ('repeat','changed identity','ambiguous','changed terms'):
        s = f['basket']()
        s.items=s.items[:1]
        s.request='Buy one red bowl.'
        s.brief.update(budget_unit='US cents')
        s.budget = 11
        add(f,s,'cart_view','read_cart',VIEW)
        table = dict(lines=[dict(item_id='B100',quantity=1,price=10)],cart_id='A',total=10,binding=True,quote_revision=1)
        store = Store(f,s,reader['PRICE'],lambda _:10,lambda:table)
        assert s.act('read_cart',{}) and s.receipt()
        store.refuse(s)
        table['quote_revision']=2
        assert s.act('read_cart',{}) and s.receipt()
        if mode=='repeat':
            table.pop('binding')
        if mode=='changed identity':
            table['cart_id']='B'
        if mode=='ambiguous':
            table['total']=11
        if mode=='changed terms':
            s.rows['B100']['variant']='other'
        assert s.act('read_cart',{})
        s.max_steps = s.step + 1
        s.act('order',{})
        yield store.report(s,'binding',mode,10 if mode=='repeat' else None)


def first(f):
    for mode in ('refresh','finish','failed','no room','short duty','cancelled','known','rushed','over','stale','no repeat','no messages'):
        s = f['basket']()
        s.items = s.items[:1]
        s.request = 'Buy one red bowl.'
        s.budget=11
        s.brief.update(budget_unit='US cents')
        add(f,s,'cart_view','read_cart',VIEW)
        table = dict(lines=[dict(item_id='B100',quantity=1,price=10)],cart_id='A',quote_revision=2,total=10)
        s.read_bill(dict(table,total=10 if mode=='known' else 12,quote_revision=1),True)
        assert bool(s.receipt())==(mode=='known')
        if mode in ('failed','no repeat'):
            table['total']='unknown'
        if mode=='stale':
            table['quote_revision']=0
        if mode=='over':
            table.update(total=12,tax=2)
        if mode=='rushed':
            s.clock=lambda:f['m'].TASK_SECONDS-0.1
        if mode in ('short duty','no messages'):
            s.process=[dict(when='end',step='Tell me before declining',messages=1)]
            if mode=='no messages':
                s.msg_limit=s.msg_used
        if mode=='cancelled':
            s.request='Please cancel the order.'
        s.max_steps=s.step+{'no room':2,'short duty':3}.get(mode,9)
        router=f['Router'](store=dict(read_cart=(table,False),order=(dict(ordered=True),True),
                                      decline=(dict(declined=True),True)))
        f['proxy'].ProxyClient.post_verbose = staticmethod(router)
        if mode=='finish':
            s.finish()
        else:
            s.act('order',{})
            if mode=='no repeat':
                s.act('order',{})
        expected = ['order'] if mode=='known' else ['read_cart','order'] if mode in ('refresh','finish') else ['read_cart'] if mode in ('failed','over','stale','no repeat') else []
        yield dict(group='schedule',case=mode,wire=router.actions,expected=expected,
                   errors=[] if router.actions==expected and s.left()>=0 else ['transport'])


def main(source, pin, output):
    path = Path(source).resolve()
    assert reader['digest'](path)==pin and path.stat().st_size<900000
    assert {k:reader['digest'](BASE/k) for k in reader['PINS']}==reader['PINS']
    sys.argv=[sys.argv[0],str(path)]
    f = runpy.run_path(str(BASE/'v4-build/guard_fixtures_v4.py'),run_name='fixture')
    rows=[*stock(f),*binding(f),*first(f)]
    failed=[(r['group'],r['case'],r['errors']) for r in rows if r['errors']]
    with Path(output).open('x') as out:
        json.dump(dict(sha256=pin,reader=sha256(Path(__file__).read_bytes()).hexdigest(),
                       tests=rows,failed=failed),out,indent=2)
    print(len(rows), failed)
    return int(bool(failed))


if __name__=='__main__':
    assert __debug__
    sys.exit(main(*sys.argv[1:]))
