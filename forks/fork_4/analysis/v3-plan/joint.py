"""Exercise the combined planning module, including direct interactions among the new branches."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import matrix


def check_source(src):
    # The shared builder tests are read-only here. Its main() would rewrite dist.
    sys.path.insert(0,str(matrix.ROOT/'forks/fork_1'))
    import build_fork as builder
    builder.use_line('fork_4')
    tree=ast.parse(src)
    data=dict(size=len(src.encode())<builder.LIMIT,
              entry=any(isinstance(n,ast.FunctionDef) and n.name=='agent_main' for n in tree.body),
              security=builder.security(tree)+builder.dunder_strings(tree),
              identities=builder.identities(src)+builder.new_identity(tree)[0],
              explanatory=builder.explanatory_text(src))
    assert data['size'] and data['entry'] and not any(data[k] for k in ('security','identities','explanatory'))
    return data


def standalone_choice(path):
    ns=runpy.run_path(str(HERE/'choice/probe.py'))
    a=ns['load'](path)
    data=dict(public=ns['suite'](a),state=ns['state_controls'](a))
    oracle={k:{} for k in data}
    for line in (HERE/'choice/observations.jsonl').read_text().splitlines():
        row=json.loads(line)
        if row.pop('arm')=='C':
            oracle[row.pop('suite')][row.pop('case')]=row
    assert oracle==json.loads(json.dumps(data))
    cases=list(data['public'].values())
    return dict(digest=matrix.fingerprint(data),episodes=len(cases),states=len(data['state']),
                finishes=sum(r['finished'] for r in cases),actions=sum(len(r['wire']) for r in cases),
                unsafe=sum(r['unsafe'] for r in cases),models=sum(r['requests'] for r in cases),
                usd=round(sum(r['usd'] for r in cases),8))


def crossed(path, with_stock):
    # A rejected cart is emptied and rebuilt. The earlier stock notice must outlive
    # a zero receipt. A new cap and an unresolved mandatory choice must still apply.
    sys.path.insert(0,str(HERE/'stock'))
    import controls as c
    from recordings import Clock
    a=c.load(path)
    a.time=Clock()
    rows={}
    for mode in ('same','swapped','over_budget','pending_display','view_denies_stock','transient','ninety_units'):
        stock=mode!='transient'
        notice='The product is out of stock. Please choose another one.' if stock else 'Temporarily offline. Please retry.'
        q,shop=c.setup(a,[(notice,{})],lines=1,left=9)
        q.cost=q.limits.spend_hard
        assert not c.attempt(q)['finished']
        assert not q.finished and not shop.orders
        q.act('set_quantity',dict(sku=c.SKU,qty=0))
        assert not q.cart_lines and not shop.lines
        # The cart is empty on the store as well as in local state. Inject only the read response.
        q.basket_effect('basket_view',{},dict(observation=dict(lines=[],grand_total_cost=0),finished=False))
        assert not q.unclear and q.cart_total() is None and not q.basket_ok()
        if mode=='pending_display':
            q.msg_limit=q.msg_used=0
            q.process=[dict(when='choose',messages=1,reply=False,step='Show the two options before choosing.')]
        sku=c.SKU if mode in ('same','transient') else c.ALT
        q.act('set_quantity',dict(sku=sku,qty=90 if mode=='ninety_units' else 1))
        if mode=='over_budget':
            q.order_limit=3
        if mode=='view_denies_stock':
            q.rows[sku]['stock']=0
        c.attempt(q)
        if not q.finished:
            q.act('decline',{})
        assert q.finished and shop.models==0 and not shop.invalid
        # VEPC deliberately retains v2's unsafe retry. A change here must be reviewed.
        expect=mode in ('swapped','transient') or (mode=='same' and not with_stock)
        assert bool(shop.orders)==expect, (mode,shop.actions,shop.orders)
        assert not any('crash' in t['kind'] for t in q.trace)
        rows[mode]=dict(actions=shop.actions,ordered=bool(shop.orders),left=q.left(),calls=shop.models,
                        injected_empty_receipt=True,probe_decline=not bool(shop.orders))
    # No stale cached value when the same object changes role, order terms, items or catalog.
    q,shop=c.setup(a,[],lines=2)
    q.brief.update(pick='cheapest',budget_scope='each',buy_args={})
    assert not q.by_measure
    assert a._aisle(q.rows,c.SKU,'category')=='mugs'
    assert a._fields(q.schemas,'unknown')=={}
    bad=[]
    assert a._checkout_fields(q.brief,q.schemas,'checkout',bad)=={} and not bad
    q.brief.update(pick='most',budget_scope='total')
    assert q.by_measure and not shop.actions and not shop.models
    if not with_stock:
        return rows
    assert not q.cheapest and q.by_measure and not q.per_item
    q.roles.update(open='Read',cart='Put')
    q.roles.pop('offer',None)
    assert q.cart_tool=='Put' and q.open_tool=='Read'
    q.roles.update(cart='Edit',offer='Offer')
    assert q.cart_tool=='Edit' and q.open_tool=='Offer'
    assert set(q.active_lines)==set(shop.lines)
    q.unavailable.add(c.SKU)
    assert c.SKU not in q.active_lines
    q.items[0].musts=['colour: moss']
    assert 'colour: moss' in q.live_needs
    q.items[0].musts=[]
    assert 'colour: moss' not in q.live_needs
    assert not shop.actions and not shop.models
    return rows


def main(with_stock):
    matrix.check_pins()
    arm,report=('VEPQC','rejected-q') if with_stock else ('VEPC','selected')
    spec=json.loads((HERE/(report+'.json')).read_text())
    src=matrix.trial(arm,spec['depth'])
    digest=sha256(src.encode()).hexdigest()
    assert digest==spec['arms'][arm]['sha256']
    info=check_source(src)
    matrix.TMP.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=matrix.TMP) as tmp:
        path=Path(tmp)/'trial.py'
        path.write_text(src)
        def run(script,*args):
            return json.loads(subprocess.check_output([sys.executable,'-IB',str(HERE/script),*args]))
        choice=run('joint.py','choice',str(path))
        stock=run('stock/controls.py',str(path))
        cart=run('cart/check_cart.py','--fixtures',str(path))
        ref=json.loads((HERE/'stock/controls.json').read_text())
        trial=stock['arms']['candidate']
        assert trial['sha256']==digest==cart['arms']['integrated']['sha256']
        assert not trial['losses'] and not trial['changes_to_valid_wires'] and not trial['resource_changes']
        baseline=ref['arms']['scoped' if with_stock else 'v2']
        assert all(trial[k]==baseline[k] for k in ('passed','gains','misses'))
        if not with_stock:
            assert all('candidate' not in row for row in stock['rows'])
        assert cart['arms']['EP']['changes']==cart['arms']['integrated']['changes']
        output=dict(sha256=digest,bytes=len(src.encode()),builder_checks=info,choice=choice,
                    stock=dict(cases=stock['cases'],valid=stock['positive'],trial=trial,digest=matrix.fingerprint(stock)),
                    cart=matrix.fingerprint(cart['arms']['integrated']),crossed=crossed(path,with_stock))
        print(json.dumps(output,indent=2))


if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='choice':
        print(json.dumps(standalone_choice(Path(sys.argv[2]))))
    else:
        assert sys.argv[1:] in ([],['--rejected-q'])
        main(bool(sys.argv[1:]))
