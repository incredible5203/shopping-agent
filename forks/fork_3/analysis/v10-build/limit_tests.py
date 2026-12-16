"""Verify direct and interpreted shopper limits on both message engines."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tempfile

FIXTURE = Path(__file__).resolve().parents[1] / 'v4-build/guard_fixtures_v4.py'


def main(path, expected, output):
    assert sha256(path.read_bytes()).hexdigest() == expected
    sys.argv = ['limits', str(path)]
    f = runpy.run_path(str(FIXTURE))
    m = f['m']
    rows = []

    def fixture():
        s = f['basket']()
        s.budget = 30
        s.cart_lines['C200'] = 1
        s.brief.update(budget_unit='US cents', budget_scope='total')
        return s

    def observe(case, expected, actual):
        rows.append(dict(case=case, expected=expected, observed=actual, passed=expected == actual))

    for route in ['take_heard','take_note']:
        for cls in [m.Cairn,m.KmAsk]:
            for cap in [0,1,25,False,True,-1,None,float('inf'),float('nan')]:
                s = fixture()
                engine = cls({'environment': {'binding': {}, 'policy_view':
                               dict(query=s.request, tools=s.tools, max_steps=40)}})
                engine.items, engine.budget = s.items, 30
                engine.brief = s.brief
                if route == 'take_heard':
                    engine.take_heard(dict(budget=cap), [])
                else:
                    engine.ask_json = lambda *a: dict(kind='change', budget=cap)
                    engine.take_note(['Please change the budget as discussed.'])
                name = f'{cls.__name__} {route} {cap!r}'
                observe(name, cap if type(cap) is int and cap >= 0 else 30, engine.budget)

    for label, request, allowed in [
        ('strict', 'Keep the total under 21 US cents.', False),
        ('inclusive', 'The total must not exceed 21 cents.', True),
        ('leading item', 'Cup, please. I can spend 10 cents on it. Also, a bowl for at most 10 cents.', False),
        ('trailing item', 'I can spend 11 cents. I want a cup. Also, I can spend 10 cents. A bowl, please.', True),
        ('joined', 'At most 11 cents for the cup and 9 cents for the bowl.', False),
        ('joined exact', 'At most 11 cents for the cup and 10 cents for the bowl.', True),
        ('names tie', 'For the cup or bowl my limit is 12 cents.', False),
        ('dollar amount', 'My limit is $0.20.', False),
        ('dollars and cents', 'My cap is 0.21 USD.', True),
        ('percent', 'A discount of at most 10 percent.', True),
        ('messages', 'Message limit is 1. Wrap up in under 2 days.', True),
        ('unsupported currency', 'Spend at most 100 EUR.', False),
        ('zero amount', 'My budget is zero. Keep the total under 1 cent.', False),
    ]:
        for reverse in [False, True]:
            s = fixture()
            s.request = request
            if reverse:
                s.items.reverse()
            observe(f'{label} reverse={reverse}', allowed, not s.price_limit())

    for cap in [0,1,25]:
        s = fixture()
        s.request = 'My budget is 30 cents.'
        m._update_limits(s, f'My new limit is {cap} cents.')
        observe(f'revision {cap}', cap>=21, not s.price_limit())
        m._update_limits(s, 'My new budget is 25 cents.')
        observe(f'replace {cap}', True, not s.price_limit())
    s = fixture()
    s.request = 'For the bowl spend at most 10 US cents. Also, for the cup spend at most 15 cents.'
    m._update_limits(s, 'The total must not exceed 30 cents. For the cup spend at most 9 cents.')
    s.rows['C201'] = s.full['C201'] = dict(s.rows['C200'], sku='C201')
    s.cart_lines = {'B100':1, 'C201':1}
    observe('goal after swap', False, not s.price_limit())
    m._update_limits(s, 'For the cup spend at most 11 cents each.')
    observe('goal and each', False, not s.price_limit())
    m._update_limits(s, 'For the cup spend at most 22 cents.')
    s.cart_lines['C201'] = 2
    observe('total retained', False, not s.price_limit())
    m._update_limits(s, 'My budget is 32 cents.')
    observe('all exact', True, not s.price_limit())
    failures = [r['case'] for r in rows if not r['passed']]
    print(len(rows)-len(failures), '/', len(rows), failures)
    with output.open('x') as out:
        json.dump(dict(sha256=expected, rows=rows),out,indent=2,allow_nan=False)
        out.write('\n')
    return bool(failures)


if __name__ == '__main__':
    if not __debug__:
        sys.exit('Enable assertions')
    with tempfile.TemporaryDirectory() as work:
        tempfile.tempdir = work
        sys.exit(main(Path(sys.argv[1]).resolve(),sys.argv[2],Path(sys.argv[3])))
