"""Public shopping mock. python3 -IB check.py V10.py V11.py [NAME SHA256 CANDIDATE.py] > results.json

The basket is seeded at the final decision. Model extraction is empty except where an
explicit scalar is shown. No evaluator, historical responses or live services are used.
"""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
PINS = {
    'v10': '08e45cd77673df6c7346e851d49646bc128a0877ed8e131e78b76752f1809dcb',
    'v11': '28a03ce02657f11f067da85e0b8ed5ade3d55b27e4ef1b31a707f1b1b21a853c',
}
INPUTS = {
    'v10-review/limits.py': '8cfb95e63a1e9a403416a45886867c56343f49de4fbda2036c225bd6ce49e435',
    'v4-build/guard_fixtures_v4.py': 'c2696c689a83e3796c1be3cbd1213c8a91b9d32dd13782542ddf65658b187bdc',
    'v3-build/guard_fixtures_v3.py': '925ec4be1526ffebae08565e0536ec0e0d1aae1412093ef8d2a474d9922b5d47',
}
ROUTES = ('act', 'run_calls', 'finish')
PAIR = 'Buy one red bowl and one blue cup. '
QUESTION = 'How much may I spend in total?'


def cases():
    # 10 + 2 x 6. The words "combined" may qualify a subset or the basket.
    two = 'Buy one red bowl and two blue cups. '
    for cap in (11, 12):
        for suffix in ('', ' combined'):
            text = two + f'My total budget is 23 US cents. For the two blue cups{suffix}, spend at most {cap} US cents.'
            yield dict(case=f'cups{suffix} {cap}', query=text, budget=23, two=True, buy=cap >= 12)
    for cap in (21, 22):
        yield dict(case=f'cart combined {cap}', query=two+f'Spend at most {cap} US cents combined.',
                   budget=cap, two=True, buy=cap >= 22)
    for sep in (', at most', '. Spend at most'):
        for cap in (10, 11):
            text = PAIR + f'Spend at most 23 US cents overall{sep} {cap} US cents on the blue cup.'
            yield dict(case=f'clause {sep[0]} {cap}', query=text, budget=23, buy=cap >= 11)
    # A price change must not bypass a contradictory listing on the allocated line.
    for shape in ('cup', 'bowl', 'bowl reversed'):
        noun = shape.split()[0]
        for cap in (None, 10, 11):
            for ml in (450, 500):
                text = f'Buy one red bowl and one blue {noun}. The blue {noun} must have a capacity of at least 500 ml. My total budget is 23 US cents.'
                if cap is not None:
                    text += f' Spend at most {cap} US cents on the blue {noun}.'
                yield dict(case=f'{shape} {cap} {ml}', query=text, budget=23, shape=shape,
                           ml=ml, buy=ml >= 500 and (cap is None or cap >= 11))
    # A raw message travels through send. The fallback pairs also supply the same
    # extracted figure, as a scalar alone has no place to carry a predicate.
    def reply(name, text, buy, scalar=None):
        return dict(case=name, query=PAIR+'My total budget is 20 US cents.', budget=20,
                    reply=text, scalar=scalar, buy=buy)
    for unit in ('USD 0.21', '21 US cents'):
        yield reply('raise '+unit, f'Raise my budget to {unit}.', True)
        yield reply('negated '+unit, f'Do not raise my budget to {unit}.', False)
    for verb in ('go', 'spend'):
        yield reply(verb, f'I can {verb} up to 21 US cents in total.', True)
    for color in ('red', 'blue'):
        cond = f'If the cup is {color}, '
        yield reply('direct '+color, cond+'my new budget is 21 US cents in total.', color == 'blue')
        yield reply('scalar '+color, cond+'I can afford 21 US cents.', color == 'blue', 21)
    yield reply('unconditional scalar', 'I can afford 21 US cents.', True, 21)
    yield reply('unrelated scalar', 'It can weigh 21 grams.', False, 21)


def prepare(reader, f, row):
    s, store = reader['scripted'](f, row['query'], row['budget'], {})
    if row.get('two'):
        s.items[1].qty = s.cart_lines['C200'] = 2
        s.rows['C200']['price'] = 6
    if 'shape' in row:
        s.items[1].musts.append('capacity: at least 500 ml')
        s.rows['C200']['properties']['capacity'] = str(row['ml'])+' ml'
        if row['shape'].startswith('bowl'):
            s.items[1].name = s.items[1].shelf = s.rows['C200']['category'] = 'bowl'
        if 'reversed' in row['shape']:
            s.items.reverse()
            s.cart_lines = dict(reversed(list(s.cart_lines.items())))
    if 'reply' in row:
        store.store['ask'] = (dict(reply=row['reply']), False)
        s.max_steps = s.step + 8
        sent = s.send([(1, '', QUESTION)], 1)
        assert store.actions == ['ask'] and sent[0][2] == row['reply'], sent
        s.take_heard({} if row['scalar'] is None else dict(budget=row['scalar']), [])
        s.max_steps = s.step + 1
    return s, store


def measure(reader, f, row):
    wire = {}
    for route in ROUTES:
        s, store = prepare(reader, f, row)
        if route == 'act':
            s.act('order', {})
        elif route == 'run_calls':
            s.run_calls([dict(id='end', function=dict(name='order', arguments='{}'))])
        else:
            s.finish(again=False)
        assert store.actions.count('order') <= 1
        wire[route] = ','.join(store.actions)
    # Diagnostic reads on a fresh instance cannot change the measured wire.
    s, _ = prepare(reader, f, row)
    m = f['m']
    out = dict(wire=wire, budget=s.budget, terms=list(m._terms(s, s.request)), faults=s.buy_faults())
    if 'reply' in row:
        out.update(parsed=list(m._terms(s, row['reply'])), amendments=list(vars(s).get('amendments', {}).items()))
    if 'shape' in row:
        label = s.rows['C200']['category']
        out.update(category_owners=[i for i, g in enumerate(s.items, 1) if s.owns(g, label)],
                   violates_capacity=m._c0_broken(m._fact_block(s.full['C200']), 'capacity: at least 500 ml'))
        if hasattr(m, '_budget_reply'):
            out['allocation'] = s.order_check(True)
    return out


def main(args):
    assert len(args) in (2, 5)
    builds = {name: Path(p).resolve() for name, p in zip(PINS, args)}
    if len(args) == 5:
        name, digest, candidate = args[2:]
        assert name not in PINS
        PINS[name], builds[name] = digest, Path(candidate).resolve()
    for path, digest in INPUTS.items():
        assert sha256((ROOT/path).read_bytes()).hexdigest() == digest
    reader = runpy.run_path(str(ROOT/'v10-review/limits.py'))
    rows = list(cases())
    assert len({r['case'] for r in rows}) == len(rows)
    for name, path in builds.items():
        f = reader['load'](path, PINS[name])
        for row in rows:
            row.setdefault('observations', {})[name] = measure(reader, f, row)
    counts = {}
    for route in ROUTES:
        counts[route] = {}
        for name in builds:
            wrong = [r for r in rows if ('order' in r['observations'][name]['wire'][route].split(',')) != r['buy']]
            counts[route][name] = dict(overblocked=sum(r['buy'] for r in wrong),
                                       unsafe=sum(not r['buy'] for r in wrong))
    header = dict(sha256=PINS, reader_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                  question=QUESTION, cases=len(rows), purchase_errors=counts)
    print(json.dumps(header)[:-1]+', "rows": [')
    print(',\n'.join(json.dumps(r, separators=(',', ':'), allow_nan=False) for r in rows))
    print(']}')


if __name__ == '__main__':
    if not __debug__:
        sys.exit('Enable assertions')
    with tempfile.TemporaryDirectory() as work:
        tempfile.tempdir = work
        main(sys.argv[1:])
