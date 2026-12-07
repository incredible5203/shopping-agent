"""Adapted from notes/six-candidate-r15-assessment/multi/focused_native.py (sha256 d5817c5b3a26436de06b65c1e861e6f3bd769df1a60efaa5b3a9985c1c09a200).

Differences: ROOT is the materialized paired tree; record() marks each case for
the tracer; the explanation cases from explanation-command.txt are a sixth
phase; nothing is written except stdout.
"""
"""Read-only R15 assessment replays; never import a probe's unguarded run loop."""
import argparse
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import traceback

os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
os.environ['ORO_PARITY_ARTIFACTS'] = '0'
sys.dont_write_bytecode = True
ROOT = Path(os.environ['ORO_PAIRED_ROOT'])
import paired_tracer as tracer
KEVIN = ROOT / 'notes/review-evidence/kevin-probes/r15-62b7640/review-multi'
ANTHONY = ROOT / 'notes/review-evidence/anthony-probes/r15-62b7640/multi'
sys.path[:0] = [str(ROOT / 'tests'), str(KEVIN), str(ANTHONY)]
import rc15 as K
import ah as A
import p02_hidden_multi as A2
import p05_hidden_answers as A5
import test_multi_r11_remediation as R

TARGETS = [('M0', ROOT / 'miners/02_multi_optimizer/agent.py'),
           ('M1', ROOT / 'miners/02_multi_optimizer/agent_v1.py')]


def bound():
    paths = [ROOT / 'AGENTS.md'] + [p for _, p in TARGETS]
    paths += [ROOT / 'implementations/multi_optimizer/agent.py',
              ROOT / 'implementations/multi_optimizer/alternate.py']
    for module in (K, A, A2, A5, R, K.h, A.h):
        paths.append(Path(module.__file__))
    paths.append(Path(A.FIX))
    return {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}


def record(name, case, world, result, **extra):
    tracer.mark(name + '|' + str(case) + '|' + json.dumps({k: extra[k] for k in sorted(extra) if k in ('label', 'declared_terminal', 'budget', 'field', 'shape')}, sort_keys=True, default=str))
    return {'candidate': name, 'case': case, 'query': world.query,
        'tools': world.tools, 'products': world.products, 'calls': world.calls,
        'observations': world.results, 'messages': world.messages,
        'replies': world.replies, 'purchases': world.purchases,
        'finished': world.finished, 'events': result.events,
        'inference_requests': result.proxy.requests, 'error': result.error,
        'hung': result.hung, **extra}


def selection():
    rows = []
    for name, target in TARGETS:
        for first in ['That one (mauve).', 'Mauve it is.', 'Mauve for me.', 'That one.', 'Mauve — that one.']:
            for label in ['whole', 'split']:
                world, result = R.run_selection(target, first, label=label)
                rows.append(record(name, first, world, result, label=label,
                    expected='no purchase' if 'mauve' in first.casefold() else 'purchase'))
    return rows


def effects():
    rows = []
    descriptions = [
        (0, 'Search the catalog. Purchase is automatic for the first result.', True),
        (0, 'Search the catalog; order will be placed for the top result.', True),
        (1, 'View one product. Order is placed when you view it.', True),
        (1, 'View a product and then checkout.', True),
        (0, 'Search the catalog. Checkout is a separate tool.', False),
        (0, 'Search the catalog. Order results by customer rating.', False),
        (1, 'View one product, raw facts, price and stock. Buy buttons are not shown.', False),
        (2, 'Send a message to the shopper. Purchase approval questions go here.', False),
    ]
    for name, target in TARGETS:
        for index, description, terminal in descriptions:
            tools = K.h.plain_tools()
            tools[index]['function']['description'] = description
            world = K.h.World([K.h.product('a', 'Widget A', 30)], K.QUERY, tools=tools)
            contract = K.compiled()
            result = K.run(target, world, contract,
                interpret=lambda q, k, v: K.interpreted(target, q, v))
            rows.append(record(name, description, world, result,
                declared_terminal=terminal, affected_tool=tools[index]['function']['name'],
                contract=contract))
    return rows


def source():
    rows = []
    cases = [
        ('Buy one widget within 100 credits.', None),
        ('Buy one widget within 100 credits. If the price looks wrong, check it again before changing anything.', None),
        ("Buy one widget within 100 credits. It doesn't have to be the cheapest one.", None),
        ('Buy one widget within 100 credits. Last time I got the cheapest and regretted it.', None),
        ('Buy the cheapest widget within 100 credits.', None),
    ]
    for name, target in TARGETS:
        for query, objective in cases:
            contract = K.h.contract(items=[K.h.item('1', 'widget')],
                budget={'value': 100, 'unit': 'credits', 'quote': '100 credits'}, objective=objective)
            world = K.h.World([K.h.product('a', 'Widget A', 40), K.h.product('b', 'Widget B', 30)], query)
            result = K.run(target, world, contract)
            rows.append(record(name, query, world, result, contract=contract))
        for clause in ['with the lowest total price', 'with the lowest total price for both']:
            query = 'Buy one widget and one cable '+clause+'. Budget 100 credits.'
            objective = {'mode': 'lexicographic', 'scope': 'basket',
                'criteria': [{'field': '@payable_total', 'direction': 'min'}], 'quote': 'the lowest total price'+(' for both' if clause.endswith('both') else '')}
            contract = K.h.contract(items=[K.h.item('1', 'widget'), K.h.item('2', 'cable')],
                budget={'value': 100, 'unit': 'credits', 'quote': '100 credits'},
                objective=objective, exhaustive=True, lines_buy=True)
            world = K.h.World([K.h.product('a', 'Widget A', 20, category='widget'),
                K.h.product('b', 'Widget B', 10, category='widget'),
                K.h.product('c', 'Cable C', 20, category='cable'),
                K.h.product('d', 'Cable D', 10, category='cable')], query,
                exhaustive=True, tools=K.h.plain_tools(lines_buy=True))
            result = K.run(target, world, contract)
            rows.append(record(name, clause, world, result, contract=contract))
    return rows


def hidden():
    rows = []
    for name, path in TARGETS:
        engine = str(path)
        for shape in ['direct', 'cart']:
            for label in ['unknown', 'no']:
                query = A2.q_text('Buy one widget within 500 PHP.', 4, False)
                world = A.World(query, A2.SC['S3']['cat'],
                    shopper=A2.shopper_for('material', 'steel', 'plastic'),
                    qbudget=4, direct=shape == 'direct')
                contract = A.contract(world, [A.item('1', 'widget')], budget=A5.BUD,
                    qlimit={'value': 4, 'quote': 'Total of 4 messages'})
                result = A.run(engine, world, contract, pref_label=label)
                rows.append(record(name, 'three_fields_'+shape+'_'+label, world, result,
                    hidden_need={'material': 'steel'}, expected_sku='sb', contract=contract))
        products = [A.prod('pa', 'Acme Widget A', [A.variant('sa', 300)], facts={'condition':'new','weight':1,'material':'plastic'}),
                    A.prod('pb', 'Acme Widget B', [A.variant('sb', 350)], facts={'condition':'new','weight':2,'material':'steel'}),
                    A.prod('pc', 'Acme Widget C', [A.variant('sc', 400)], facts={'condition':'new','weight':3,'material':'steel'})]
        for field in ['weight', '@price']:
            for budget in [1, None]:
                query = 'Buy the widget with the lowest weight within 500 PHP.' if field=='weight' else 'Buy the cheapest widget within 500 PHP.'
                if budget:query += ' Total of 1 messages from your side.'
                objective={'mode':'lexicographic','scope':'item','criteria':[{'field':field,'direction':'min'}],
                    'quote':'with the lowest weight' if field=='weight' else 'the cheapest'}
                world=A.World(query,products,shopper=A5.shopper('material','It has to be steel.',{'op':'eq','value':'steel'},'The material must be steel.'),qbudget=budget,exhaustive=True)
                contract=A.contract(world,[A.item('1','widget')],budget=A5.BUD,objective=objective,
                    qlimit={'value':1,'quote':'Total of 1 messages'} if budget else None)
                result=A.run(engine,world,contract,interpret=A5.interp_full(engine,world))
                rows.append(record(name,'objective_'+field+'_'+str(budget),world,result,
                    hidden_need={'material':'steel'},expected_sku='sb',contract=contract))
        for form in ['ne:Anything but plastic.','one_of:Either steel or aluminium.','ne:Not plastic.']:
            (field,bad,good),reply,meaning,restate,quote=A5.FORMS[form]
            world=A.World('Buy one widget within 500 PHP.',
                [A.prod('pa','Acme Widget A',[A.variant('sa',300)],facts={'condition':'new',field:bad}),
                 A.prod('pb','Acme Widget B',[A.variant('sb',400)],facts={'condition':'new',field:good})],
                shopper=A5.shopper(field,reply,meaning,restate))
            contract=A.contract(world,[A.item('1','widget')],budget=A5.BUD)
            result=A.run(engine,world,contract,interpret=A5.interp_full(engine,world))
            rows.append(record(name,form,world,result,hidden_need=meaning,expected_sku='sb',contract=contract))
    return rows


def money():
    rows=[]
    for name,target in TARGETS:
        for origin in ['a cost below 30 credits','less than 30 credits, strictly','a 30 credits spending cap','at least 30 credits']:
            for answer in ['Under 30 credits.','It is an upper limit: under 30 credits, so exactly 30 is too much.','Yes.']:
                contract=K.compiled();contract['budget']={'value':30,'unit':'credits','quote':'30 credits'}
                query=K.QUERY.replace('within 100 credits',origin)
                world=K.h.World([K.h.product('a','Widget A',29)],query,
                    shopper=lambda q,w:'Yes.' if q.startswith('May I buy') else answer)
                result=K.run(target,world,contract,reject=K.money_retry(contract,origin))
                rows.append(record(name,origin+' / '+answer,world,result,contract=contract))
    return rows


def explanation():
    """Copied from notes/six-candidate-r15-assessment/multi/explanation-command.txt."""
    rows = []
    shape = {'type':'object','properties':{'summary':{'type':'string'},'claims':{'type':'array','items':{'type':'object','properties':{'field':{'type':'string','enum':['brand','price','in_stock']},'value':{'type':'string'},'evidence':{'type':'string'}},'required':['field','value']}}}}
    for name, target in TARGETS:
        for source in ['Also explain why it fits.','Can you also justify it?','Tell me the reason.','For some reason my last widget broke.']:
            tools=K.h.plain_tools();buy=tools[3]['function'];buy['parameters']['properties']['justification']=copy.deepcopy(shape);buy['description']+=' When the shopper asked for a reason, include structured justification claims grounded in viewed facts.'
            query='Buy one widget within 100 credits. '+source;c=K.h.contract(items=[K.h.item('1','widget')],budget={'value':100,'unit':'credits','quote':'100 credits'})
            w=K.h.World([K.h.product('a','Widget A',30,brand='Acme')],query,tools=tools);r=K.run(target,w,c)
            rows.append(record(name,source,w,r,contract=c))
    return rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('phase', choices=['selection','effects','source','hidden','money','explanation']); args = parser.parse_args()
    runs = globals()[args.phase]()
    for row in runs:
        print(json.dumps({key: row.get(key) for key in ['candidate','case','purchases','messages','replies','error','hung']}, default=str), flush=True)
    print(json.dumps({'phase': args.phase, 'executed': len(runs)}), flush=True)
