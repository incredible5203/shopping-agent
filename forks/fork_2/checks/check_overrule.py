"""Offline cases for a checkout check that refuses a line on a requirement the code itself proves (package E, H8).

Root cause (build-log-agent-v2.md, "E"): the checkout check's model sometimes refuses a cart line on a requirement the
listing's own record states.
- It reads a variant label as the chosen variant: "options: Black / Small (S)" when the size list includes Large.
- It applies stricter wording than the requirement: "embroidered barbie name" for "embroidery".
- It misquotes a value: "size m".
In the paid runs, 3 of the 7 labelled single-task refusals were wrong (the refused order is labelled correct in real
episodes). The wrong ones cost `t-a9bf915ffc` (run27) and a basket (run30, where the code's own reading and the
check kept swapping the line until the steps ran out). v1 obeyed every refusal.

General change: the check names, for each problem, the requirement it is about. A problem about a requirement that the
code's own reading proves for every cart line of that item is overruled. A problem about the kind of product, stock,
price, the budget, quantity or a better listing, or about a requirement the code does not prove, still holds. The
code's test must separate the labelled cases:
- it proves the wrong refusals' requirements;
- it does not prove the right refusal's requirement (packaging type jar);
- the category refusal is not about a requirement at all.

Each case builds the agent's real episode on the qualifying replica's catalogue records of the item's aisle, carts the
refused listing, and replaces the check's model with the refusal recorded in the paid run. The replacement follows the
contract of the agent's own check prompt: it gives "about" only when the prompt asks for it.

Usage: python3 -I checks/check_overrule.py AGENT_PATH CATALOGUE_JSONL_GZ
"""
import gzip
import json
import runpy
import sys
from pathlib import Path

LIB = runpy.run_path(str(Path(__file__).with_name('finish.py')), run_name='lib')

CASES = [
    ('t-a9bf915ffc (run27): variant label read as the chosen size; real order labelled correct', 'sweatshirt or hoodie',
     ['size: large', 'sleeve length: not short'], 'p-6a8a72d6e843',
     [('The cart line is the Black / Small (S) variant, but the request requires size Large.', 'size: large')], 'pass'),
    ('t-9dd842ad5e (run27): "embroidered barbie name" refused for "embroidery"; real order labelled correct', 'winter boots',
     ['pattern: embroidery', 'material: not leather'], 'p-a104c894276b',
     [("The pattern requirement 'embroidery' is not clearly met; the pattern attribute says 'embroidered barbie name'.", 'pattern: embroidery')], 'pass'),
    ('t-43bc201724 (run21): pack type single is not a jar; real order labelled request not met', 'lollipops',
     ['packaging type: jar'], 'p-049f55d8ee59',
     [("Cart line p-049f55d8ee59 has pack type 'single', not the required jar packaging.", 'packaging type: jar')], 'refuse'),
    ('t-e622afe641 (run25): the listing is in Shirts, not a sweater; real order labelled request not met', "women's sweater or cardigan",
     ['material: polyester'], 'p-0ceb7b672714',
     [("The listing's category is 'Shirts', which does not match the requested item, a women's sweater or cardigan.", '')], 'refuse'),
    ('mixed: one problem the code proves and one about the kind: the second still holds', 'sweatshirt or hoodie',
     ['size: large', 'sleeve length: not short'], 'p-6a8a72d6e843',
     [('The cart line is the Black / Small (S) variant, but the request requires size Large.', 'size: large'),
      ('The listing is not shown in stock.', '')], 'refuse'),
]


def records(catalogue):
    out = {}
    for line in gzip.open(catalogue):
        entry = json.loads(line)
        detail = entry.get('detail')
        if detail and detail.get('id'):
            out[detail['id']] = detail
    return out


def run_case(m, client, catalog, case):
    name, item, musts, line, problems, want = case
    aisle = catalog[line].get('aisle_name')
    shelf = [r for r in catalog.values() if r.get('aisle_name') == aisle]
    store = LIB['Store']({r['id']: {'price': r.get('price') or 0} for r in shelf})
    client.handler = store.respond
    tools = [{'type': 'function', 'function': {'name': n, 'description': n.replace('_', ' '), 'parameters': {'type': 'object', 'properties': p, 'required': r}}}
             for n, p, r in LIB['TOOLS']]
    ep = m.Loom({'environment': {'policy_view': {'query': 'offline case', 'tools': tools, 'max_steps': 38}, 'binding': {}}})
    ep.no_credit = True
    ep.roles = dict(LIB['ROLES'])
    ep.brief = {'roles': dict(LIB['ROLES']), 'buy_args': {}, 'refuse_args': {'reason': 'x'}, 'pick': 'any', 'budget_scope': 'total', 'process': []}
    ep.budget = 100000
    ep.items = [m.Item(item, aisle, 1, list(musts))]
    ep.price_key, ep.stock_key = 'price', 'stock_ok'
    ep.absorb({'results': [{k: r.get(k) for k in ('id', 'name', 'aisle_name', 'price', 'stock_ok')} for r in shelf]})
    for r in shelf:
        ep.absorb(dict(r))
    ep.set_cart({line: 1}, 0)

    def judged(limit, lead, prompt):
        got = {'ok': False, 'problems': [p for p, _ in problems], 'better': []}
        if '"about"' in prompt:
            got['about'] = [a for _, a in problems]
        return got
    ep.judged_check = judged
    ep.judges = lambda *a, **k: ['model']
    error, text = None, None
    try:
        text = ep.check_cart()
    except Exception as exc:
        error = f'{type(exc).__name__}: {exc}'[:200]
    got = 'pass' if text == '' else 'refuse'
    if got == 'refuse' and want == 'refuse' and len(problems) > 1:
        kept_ok = problems[-1][0] in (text or '') and problems[0][0] not in (text or '')
        got = 'refuse' if kept_ok else 'refuse with the wrong problems'
    return {'case': name, 'ok': got == want and error is None, 'want': want, 'got': got, 'text': (text or '')[:160], 'error': error}


def main():
    m, client = LIB['load'](sys.argv[1])
    catalog = records(sys.argv[2])
    results = [run_case(m, client, catalog, case) for case in CASES]
    for r in results:
        print('ok ' if r['ok'] else 'BAD', r['case'], '| want', r['want'], '| got', r['got'], '|', r['text'][:110], r['error'] or '')
    print('passed', sum(r['ok'] for r in results), 'of', len(results))


if __name__ == '__main__':
    main()
