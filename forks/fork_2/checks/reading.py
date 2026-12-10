"""Offline cases for reading a capability range against a listing (H6).

Root cause (fork_2 plan, H6; qualifying t-fc0b16b797, both runs): "power lenses go up to +/- 6.00" describes how far
the product's range reaches, so a listing's stated range must reach 6.00. The code had no rule for it: a listing
stating "0.1-0.4" was neither ruled out nor proven, the model carted it, and the checkout gate let it through.

General change: a requirement that states a capability range ("up to +/- X", "go/reach/support/handle up to X") is
met only when a value the listing states under that property reaches X; a symmetric range ("+/-", "\u00b1") must be
reached on both sides (a "\u00b1" value, or a negative and a positive value). A stated range that falls short, or covers
one side only, contradicts the requirement; one that reaches it proves it; unsigned values leave it to the older rules.
A plain limit ("up to 30 mm", a price) keeps its old reading.

The last case rebuilds the glasses task's shelf from the replica's catalogue, puts the model's line ("0.1-0.4") in the
cart, and runs the agent's own finish: a correct agent does not buy it.

Usage: python3 -I checks/reading.py AGENT_PATH CATALOGUE_JSONL_GZ
"""
import gzip
import json
import runpy
import sys
from pathlib import Path

LIB = runpy.run_path(str(Path(__file__).with_name('finish.py')), run_name='lib')
L = LIB['listing']
GLASS = 'power lenses: up to +/- 6.00'


def judge(m, client, listing, need, shelf):
    prop = need.partition(':')[0]
    listing = dict(listing, attributes=dict(listing['attributes'], brand='Acme'))
    filler = L('p-r09999', shelf, 99999, {prop: 'n/a', 'brand': 'Other'})
    ep, _ = LIB['episode'](m, client, listings=[listing, filler], items=[('thing', shelf, 1, [need])], budget=1000000)
    return bool(ep.ruled_out(listing['item_id'], 1)), bool(ep.states_needs(listing['item_id'], 1))


def cases():
    return [
        ('capability: a range "0.1-0.4" falls short of +/- 6.00: ruled out', L('p-r00001', 'Glasses', 52, {'power lenses': '0.1-0.4'}), GLASS, 'Glasses', (True, False)),
        ('capability: "-6.00 to +6.00" reaches +/- 6.00: proven', L('p-r00002', 'Glasses', 60, {'power lenses': '-6.00 to +6.00'}), GLASS, 'Glasses', (False, True)),
        ('capability: "+/- 8.00" reaches +/- 6.00: proven', L('p-r00003', 'Glasses', 70, {'power lenses': '+/- 8.00'}), GLASS, 'Glasses', (False, True)),
        ('capability: minus only ("-50~-600") cannot reach +/- 6.00 on both sides: ruled out', L('p-r00007', 'Glasses', 52, {'power lenses': '-50~-600'}), GLASS, 'Glasses', (True, False)),
        ('capability: unsigned values ("150, 250, 400") are not proof of +/- 6.00', L('p-r00008', 'Glasses', 52, {'power lenses': '150, 250, 400'}), GLASS, 'Glasses', (None, False)),
        ('capability verb: "80 kg" falls short of "supports up to 100 kg": ruled out', L('p-r00004', 'Shelves', 900, {'load capacity': '80 kg'}), 'load capacity: supports up to 100 kg', 'Shelves', (True, False)),
        ('capability verb: "120 kg" reaches "supports up to 100 kg": proven', L('p-r00005', 'Shelves', 950, {'load capacity': '120 kg'}), 'load capacity: supports up to 100 kg', 'Shelves', (False, True)),
        ('plain limit: "25 mm" for "up to 30 mm" is not ruled out (unchanged reading)', L('p-r00006', 'Screws', 10, {'length': '25 mm'}), 'length: up to 30 mm', 'Screws', (False, None)),
    ]


def glasses_checkout(m, client, catalogue):
    entries = [json.loads(line) for line in gzip.open(catalogue)]
    records = [e['detail'] for e in entries if e.get('detail') and e['detail'].get('aisle_name') == 'Prescription glasses' and e['detail'].get('id')]
    store = LIB['Store']({r['id']: {'price': r.get('price') or 0} for r in records})
    client.handler = store.respond
    tools = [{'type': 'function', 'function': {'name': n, 'description': n.replace('_', ' '),
                                               'parameters': {'type': 'object', 'properties': p, 'required': r}}} for n, p, r in LIB['TOOLS']]
    ep = m.Loom({'environment': {'policy_view': {'query': 'offline case', 'tools': tools, 'max_steps': 38}, 'binding': {}}})
    ep.no_credit = True
    ep.roles = dict(LIB['ROLES'])
    ep.brief = {'roles': dict(LIB['ROLES']), 'buy_args': {}, 'refuse_args': {'reason': 'Nothing fits.'}, 'pick': 'cheapest',
                'budget_scope': 'total', 'process': []}
    ep.budget = 2150
    ep.items = [m.Item('prescription glasses', 'Prescription glasses', 1, [GLASS, 'lens color: clear or multicolor'])]
    ep.price_key, ep.stock_key = 'price', 'stock_ok'
    ep.absorb({'results': [{k: r.get(k) for k in ('id', 'name', 'aisle_name', 'price', 'stock_ok')} for r in records]})
    for r in records:
        ep.absorb(dict(r))
    ep.set_cart({'p-749e25fece7c': 1}, 0)
    ep.finish(again=True)
    if not ep.finished:
        ep.finish()
    bought = (store.ended or (None, {}))[1]
    return {'case': 'glasses task, the model carted "0.1-0.4": no listing is bought at the finish (the correct ending is a decline)', 'ok': not any(n > 0 for n in bought.values()),
            'got': store.ended[0] if store.ended else 'not ended', 'cart': bought}


def main():
    m, client = LIB['load'](sys.argv[1])
    results = []
    for name, listing, need, shelf, want in cases():
        got = judge(m, client, listing, need, shelf)
        ok = (want[0] is None or got[0] == want[0]) and (want[1] is None or got[1] == want[1])
        results.append({'case': name, 'ok': ok, 'got': {'ruled_out': got[0], 'proven': got[1]}})
    if len(sys.argv) > 2:
        results.append(glasses_checkout(m, client, sys.argv[2]))
    for r in results:
        print(('ok ' if r['ok'] else 'BAD'), r['case'], '|', json.dumps({k: v for k, v in r.items() if k not in ('case', 'ok')}))
    print('passed', sum(r['ok'] for r in results), 'of', len(results))


if __name__ == '__main__':
    main()
