"""Cross the billing location with presence of a repeated unit price. Hold the charges fixed."""
from collections import Counter
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
PROJECT = HERE / 'projection.py'
PIN = '82ba63c80f4dc00672a6358e1288686ff540b8fcc18013cb18009fac2f1a9169'


def run(path):
    assert sha256(PROJECT.read_bytes()).hexdigest() == PIN
    p = runpy.run_path(str(PROJECT))
    lab = p['LAB']
    rows = []
    counts = Counter()
    for nested, priced, cap, route in product([False, True], [False, True], [15, 14.99], p['ROUTES']):
        bill = {'handling_fee': 3, 'grand_total': 15}
        response = lab['response']({'billing': bill} if nested else bill, priced=priced)
        expected = 'place_order' if cap == 15 else 'decline'
        results = {}
        for policy in ('raw', 'typed'):
            effect, wire = p['trial'](lab['agents']['v10'], response, cap, route, policy)
            assert [x for x in wire if x in ('place_order', 'decline')] == [effect]
            counts[policy + (' passed' if expected == effect else ' failed')] += 1
            if policy == 'typed':
                assert effect == expected
            results[policy] = wire
        rows.append(dict(nested=nested, priced=priced, cap=cap, route=route, response=response,
                         expected=expected, calls=results))
    assert len(rows) == 32
    assert all((r['expected'] != r['calls']['raw'][-1]) ==
               (r['nested'] and not r['priced'] and r['cap'] < 15) for r in rows)
    data = dict(projection_sha256=PIN, source=lab['HASHES']['v10'], counts=counts, cases=rows)
    with path.open('x') as out:
        json.dump(data, out, indent=2)
        out.write('\n')
    print(counts)


if __name__ == '__main__':
    if not __debug__:
        sys.exit('Enable assertions')
    run(Path(sys.argv[1]))
