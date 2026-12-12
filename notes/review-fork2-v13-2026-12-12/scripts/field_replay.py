"""Re-check inferred replacements against orders and exercise both real checkout handlers.

Run from the repo root, with the E2 snapshot directory holding the field_own files
and then the three raw harvest directories.
"""
import json
import hashlib
from collections import Counter, defaultdict
from pathlib import Path
import pickle
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from field_counts import engine as E, episodes, ROOT
from clause import clause_of


class RowsOnly(pickle.Unpickler):
    def find_class(self, module, name):
        raise ValueError(f'Unexpected non-data object in replay snapshot: {module} {name}')


def build(ver, calls, k, cart, items, left):
    keys, _ = E.keys_for(ver, calls, k)
    ep, store = E.build(ver, calls, k, items, keys=keys)
    store.listings = {i: {'price': ep.price_of(i) or 0} for i in ep.rows}
    store.cart = dict(cart)
    E.set_cart(ep, cart, 0)
    ep.max_steps = ep.step + left
    return ep, store


def act(ep, store):
    if not ep.ruled_lines(read=True):
        return 'no hit', {}
    if ep.left() > ep.tail() + 2:
        for attempt in range(3):
            before = {i: q for i, q in store.cart.items() if q}
            response = ep.ruled_hold()
            after = {i: q for i, q in store.cart.items() if q}
            if store.ended:
                return 'declined', {}
            if before != after:
                return 'swap', after
            if not response:
                return 'passes gate', before
        return 'no ending', {}
    if not ep.order_proven('late ruled decline'):
        ep.decline_now(ep.roles['refuse'])
    end = store.ended
    if end and end[0] == 'bought':
        return 'late: proven basket bought', {i: q for i, q in end[1].items() if q}
    return ('late: declined' if end else 'no ending'), {}


def dispatch(ep, store, cart):
    """Offer one checkout, stopping before a changed model response."""
    call = {'id': 'probe', 'function': {'name': 'checkout', 'arguments': json.dumps({})}}
    ep.call_reply([call], 0, call, {})
    if any(entry.get('kind') == 'crash' for entry in ep.trace):
        raise RuntimeError('Unexpected checkout error')
    if store.ended:
        if store.ended[0] == 'declined':
            return 'declined'
        ordered = {i: q for i, q in store.ended[1].items() if q > 0}
        return 'original' if ordered == cart else 'other'
    return 'pending'


def audit(race, raw, snapshots, version='v12'):
    with (snapshots / f'field_own{race}_{version}.pkl').open('rb') as stream:
        hits = RowsOnly(stream).load()
    hit_dict = {tuple(meta[:3]): (passed, inferred, fixed, meta) for passed, inferred, fixed, meta in hits}
    passed_carts = defaultdict(set)
    passed_ids = defaultdict(set)
    failed_carts = defaultdict(set)
    failed_ids = defaultdict(set)
    episodes_to_check = {}
    for agent, run, body in episodes(raw):
        if body['termination_code'] != 'placed_order':
            continue
        task = body['task_id']
        calls = E.calls_of(body)
        i = E.final_buy(calls)
        cart = E.cart_at(calls, i)
        (passed_carts if body['passed'] else failed_carts)[task].add(frozenset(cart.items()))
        (passed_ids if body['passed'] else failed_ids)[task].update(cart)
        key = (task, agent, run)
        if key in hit_dict:
            episodes_to_check[key] = (calls, i, cart)
    assert len(episodes_to_check) == len(hits)
    if version == 'v13V2':
        source = snapshots.parent / 'agent_v13_V2.py'
        assert hashlib.sha256(source.read_bytes()).hexdigest() == 'bb0c704c13ecfea0b93fb04344ad1103050b481fdd09854b7682127e1989e848'
        E.PATHS[version] = str(source)
    E.PATHS.update({f'v{n}': str(ROOT / f'forks/fork_2/agent_v{n}.py') for n in (12, 13)})
    arm = E.Version(version)
    v13 = E.Version('v13')
    print('race', race, version)
    for scenario in ('inferred', '20'):
        counts = defaultdict(Counter)
        for key, (calls, i, cart) in episodes_to_check.items():
            task = key[0]
            passed, inferred, fixed, meta = hit_dict[key]
            left = meta[3] if scenario == 'inferred' else 20
            expected = inferred if scenario == 'inferred' else fixed
            ep, store = build(arm, calls, i, cart, meta[5], left)
            if scenario == 'inferred' and version == 'v12':
                kinds = set()
                for line, owner, reason in ep.ruled_lines(read=True):
                    value, _ = clause_of(ep, line, owner, M=arm.m)
                    counts['pass clause' if passed else 'failure clause'][value] += 1
                    kinds.add(value)
                if passed:
                    counts['order clauses'][tuple(sorted(kinds))] += 1
                    results = []
                    for target in (arm, v13):
                        candidate, shop = build(target, calls, i, cart, meta[5], left)
                        end = dispatch(candidate, shop, cart)
                        results.append(end)
                    counts['paired checkout requests'][tuple(results)] += 1
            # Each reconstruction replaces the per-version harness handler.
            arm.client.handler = store.respond
            kind, basket = act(ep, store)
            label = kind
            if basket:
                label += ' -> ' + ('all accepted' if set(basket) <= passed_ids[task] else 'not all accepted')
            if label != expected:
                raise AssertionError((expected, label))
            if not basket:
                counts[('passed' if passed else 'failed') + ' decline'][kind] += 1
                continue
            goods = frozenset(basket.items())
            mode = ('passed' if passed else 'failed') + (' accepted' if set(basket) <= passed_ids[task] else ' unsupported')
            if goods in passed_carts[task]:
                observed = 'passing basket'
            elif goods in failed_carts[task]:
                observed = 'failed basket only'
            elif set(basket) <= passed_ids[task]:
                observed = 'novel accepted mix'
            elif set(basket) <= passed_ids[task] | failed_ids[task]:
                observed = 'novel mix, seen IDs'
            else:
                observed = 'at least one unobserved ID'
            counts[mode + ' swap'][observed] += 1
        print(scenario, {k:dict(v) for k,v in counts.items()})


if __name__ == '__main__':
    if len(sys.argv) != 5:
        raise SystemExit('Expected E2 snapshot directory followed by three race raw directories.')
    for version in ('v12', 'v13V2'):
        for race, raw in enumerate(sys.argv[2:], 49):
            audit(race, Path(raw), Path(sys.argv[1]), version)
