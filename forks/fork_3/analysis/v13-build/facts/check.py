"""Public behavior and paired counterexamples, usable on v12 and each candidate."""
import importlib.util
import json
from hashlib import sha256
from pathlib import Path
import runpy
import sys
import types

ROOT = Path(__file__).resolve().parents[2]
PINS = {
    'v12-review/property/probe.py': 'bd3980c998fb2f7abbd4657f21143247a4322cb56aec63d89602f5b7f31352ce',
    'v12-build/independent/contrasts.py': 'a2962bd032db8f86dd04d1d30a5d601a0f308485c1a30380b4cbdebffeb88add',
    'v4-build/guard_fixtures_v4.py': 'c2696c689a83e3796c1be3cbd1213c8a91b9d32dd13782542ddf65658b187bdc',
    'v3-build/guard_fixtures_v3.py': '925ec4be1526ffebae08565e0536ec0e0d1aae1412093ef8d2a474d9922b5d47',
}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load(source):
    reader = runpy.run_path(str(ROOT/'v12-review/property/probe.py'))
    contrasts = runpy.run_path(str(reader['REFERENCE']))
    assert digest(contrasts['FIXTURE']) == contrasts['PIN']
    api = runpy.run_path(str(contrasts['FIXTURE']))
    sys.modules['src.agent.proxy_client'] = types.SimpleNamespace(ProxyClient=api['Offline'])
    spec = importlib.util.spec_from_file_location('offline_checkout',source)
    sys.modules[spec.name] = m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return reader, contrasts, api, m


def readings(api,m):
    for name, clause, attrs, detail, expected in [
        ('alias', 'the vase is grey', {'colour':'gray'}, {}, True),
        ('choice', 'the vase is black or white', {'color':'white'}, {}, True),
        ('choice rejected', 'the vase is black or white', {'color':'green'}, {}, False),
        ('unrelated', 'the vase is white', {'packaging':'white'}, {}, None),
        ('conflicting', 'the vase is white', {'color':'white'}, {'color':'red'}, None),
        ('detail only', 'the vase is white', {'shape':'oval'}, {'color':'white'}, True),
        ('options only', 'the vase is white', {'color':['white','blue']}, {}, None),
        ('combined', 'the vase is red or round', {'color':'red','shape':'round'}, {}, None),
        ('compound', 'the vase is white or blue or green', {'color':'white'}, {}, None),
        ('unknown', 'the vase is oval', {'shape':'unknown'}, {}, None),
        ('finish', 'the vase is glazed', {'finish':'glazed'}, {}, True),
        ('finish elsewhere', 'the vase is glazed', {'lid finish':'glazed'}, {}, None),
        ('wrong owner', 'the mug is white', {'color':'white'}, {}, None),
        ('explicit', 'the color of the vase is white', {'color':'white'}, {}, True),
        ('named custom', 'the motif of the vase is lotus', {'motif':'lotus'}, {}, True),
        ('negation', 'the vase is not white', {'color':'white'}, {}, None),
    ]:
        c, wire = api['case'](m)
        c.rows['VS-823']['properties'] = attrs
        if detail:
            c.full['VS-823'] = dict(properties=detail)
        got = m._condition(c,'If '+clause+'.')
        assert not wire
        yield name, dict(actual=got, expected=expected, matches=got is expected)


def approvals(api,m):
    for name, original, reply, change, allowed in [
        ('raise',41,'Yes. My budget is 43 US cents.','',True),
        ('cut',43,'Yes. My budget is 41 US cents.','',False),
        ('conditional raise',41,'Yes, if the vase is blue. My budget is 43 US cents.','',True),
        ('conditional cut',43,'Yes, if the vase is blue. My budget is 41 US cents.','',False),
        ('later cut',43,'Yes.','later',False),
        ('later condition',43,'Yes.','conditional',False),
        ('variant',43,'Yes.','variant',False),
        ('display',43,'Yes.','display',True),
        ('detail conflict',43,'Yes.','detail',False),
        ('valid choice',43,'Yes, if the vase is red or blue.','',True),
        ('compound choice',43,'Yes, if the vase is red or blue and the total is below 42 cents.','',False),
        ('goods',43,'Yes, if the vase is red or blue. Buy one vase or one bowl.','',False),
        ('quantities',43,'Yes, if the vase is blue or one of two vases.','',False),
        ('approved wrong field',43,'Yes, I approve this blue vase.','',False),
        ('proposed wrong field',43,'Yes.','',False),
        ('approved legitimate',43,'Yes, I approve this blue vase.','',True),
    ]:
        question = 'May I buy this blue vase for 42 cents?' if name=='proposed wrong field' else None
        c, wire = api['case'](m, approval=True, reply=reply, question=question)
        c.rows['VS-823']['properties'] = (dict(color='red', packaging='blue') if name.endswith('wrong field')
                                          else dict(color='blue'))
        c.budget = original
        c.brief.update(budget_unit='US cents', budget_scope='total')
        c.gate('order')
        before = c.terms({})
        if change=='variant':
            c.rows['VS-823']['properties']['color']='red'
        elif change=='display':
            c.rows['VS-823']['ribbon']='green'
        elif change=='detail':
            c.full['VS-823'] = dict(properties=dict(color='red'))
        elif change in ('later','conditional'):
            m._update_limits(c, 'My budget is 41 US cents.' if change=='later'
                             else 'If the vase is blue, my budget is 44 US cents.')
        same = before==c.terms({})
        c.act('checkout',{})
        actions = [a['name'] for a in wire]
        expected = ['contact'] + (['checkout'] if allowed else [])
        yield name, dict(actions=actions, same_signature=same, expected=expected, matches=actions==expected)


def baskets(source):
    for name in ('src.agent.proxy_client','src.agent','src'):
        sys.modules.pop(name,None)
    sys.argv = ['guard',str(source)]
    f = runpy.run_path(str(ROOT/'v4-build/guard_fixtures_v4.py'))
    for route in ('finish','act','run_calls'):
        for color, held in [('green',True),('blue',True),('blue',False),('green',False)]:
            if route!='finish' and not held:
                continue
            c = f['basket']()
            if held:
                c.cart_lines['C200']=1
            c.rows['C200']['properties']['color']=color
            lines = [dict(sku=i, qty=1, price=r['price']) for i,r in c.rows.items()]
            router = f['Router'](store=dict(order=({},True),decline=({},True),set_qty=(dict(lines=lines),False)))
            f['proxy'].ProxyClient.post_verbose = staticmethod(router)
            if route=='finish':
                c.finish()
            elif route=='act':
                c.act('order',{})
            else:
                c.run_calls([dict(id='end',function=dict(name='order',arguments='{}'))])
            expected = color=='blue'
            yield f'{route} {color} {"held" if held else "fill"}', dict(actions=router.actions, expected_order=expected,
                matches=router.actions.count('order')==int(expected))
    for label, fields, need, request, conflict in [
        ('single',{'color':'green'},'color: blue','Buy a blue cup.',True),
        ('absent',{'shape':'oval'},'color: blue','Buy a blue cup.',False),
        ('multi',{'color':['green','blue']},'color: blue','Buy a blue cup.',False),
        ('alias',{'colour':'grey'},'color: gray','Buy a gray cup.',False),
        ('unknown',{'color':'unknown'},'color: blue','Buy a blue cup.',False),
        ('another goal',{'color':'green','size':'large'},'color: blue','Buy a cup and a bowl. The bowl must be blue.',False),
        ('withdrawn',{'color':'green'},'color: blue','Buy a blue cup.',False),
        ('negated',{'color':'green','size':'large'},'color: not blue','Do not buy a blue cup.',False),
    ]:
        c = f['basket']()
        c.request = request
        c.items[1].musts = [need]
        if label=='withdrawn':
            c.items[1].dropped.append(need)
        c.rows['C200']['properties']=fields
        got = bool(list(c.allocation_faults({'C200':[2]})))
        yield 'evidence '+label, dict(actual=got,expected=conflict,matches=got==conflict)


def run(source,pin):
    assert __debug__ and digest(source)==pin and source.stat().st_size<900000
    for name, expected in PINS.items():
        assert digest(ROOT/name)==expected
    reader, contrasts, api, m = load(source)
    props = {}
    for key, inputs in reader['cases'](contrasts):
        result,_ = reader['exercise'](source,m,api,**inputs)
        props[key] = dict(expected=inputs['wanted'], wire=result['wire'], matches=result['matches'])
    panels = dict(properties=props, readings=dict(readings(api,m)), approvals=dict(approvals(api,m)),
                  baskets=dict(baskets(source)))
    assert digest(source)==pin
    return dict(sha256=pin, panels=panels,
                failures={p:[k for k,v in rows.items() if not v['matches']] for p,rows in panels.items()})


if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1]).resolve(),sys.argv[2]),sort_keys=True,indent=2))
