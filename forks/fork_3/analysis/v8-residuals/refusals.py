"""Audit refusal handling using the unmodified offline store and scripted responses.

Run from private/oro with python3 -I -B. The first 36 rows reproduce the checkout
matrix, including full environment steps. Diagnostic interventions change one
condition at a time in memory and never write agent or store sources.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

F = Path('forks/fork_3')
A = F / 'analysis'
CHECK = A / 'v8-build/checkout.py'
CONTROLS = A / 'v8-repair/out/controls.json'
REPAIR = '65c01170c590a3d70f2c04b8f8af3c7b9e4cb08eeee2930ab81e2cb586e937c2'
SOURCES = {
    'v6': (F / 'agent_v6.py', 'a08512e5ed012e94ac81fba9d846eee48474a2b50d54966916d2698686380913'),
    'v7_C': ('2331ab1ef6e56e60916adb792c8bf5f15796cd58', '3f0fe412e1aab1c202aedae098c9be29f094bea8e876b6aa49c5d6e396db8acd'),
    'v7_B': (F / 'agent_v7.py', '82d06256d5db31485807147eb9c9da1d1a682fd5d31a4d1799a1673ccb8fc61a'),
    'paid_v8': ('24dbb11bd6dc8a48a3a9aee8c2e3c2d0e3d0e31d', 'cc3100c7cd4e4393e7984b54f45c1dce384341bbe2b554586a1c3bc258c05ef8'),
    'repair': (F / 'agent.py', REPAIR),
}
INPUTS = {
    CHECK: 'eaca5a045656e3d7d98f43423a7f5a64a8fcc7ddfe307ea31c079023f2980c35',
    CONTROLS: 'c55fbfa836701147001bff271982131c55ebad8fb46867a707984f04512bf81f',
    A / 'v7-build/probes/refusal_fixtures_v7.py': '2ab5239c9a68f60818ef4cd8660bdc25c7ef0b4e794a105bdcb72b3bebdb0ff4',
    A / 'v7-duplicate-check/checkout_cases.py': '85ef738b6e407a1922e2ae66603a285431945e247819cc8d366082dc2bd61d7e',
    A / 'v4-build/guard_fixtures_v4.py': 'c2696c689a83e3796c1be3cbd1213c8a91b9d32dd13782542ddf65658b187bdc',
    A / 'v3-build/guard_fixtures_v3.py': '925ec4be1526ffebae08565e0536ec0e0d1aae1412093ef8d2a474d9922b5d47',
    Path('forks/fork_2/analysis/v21-instruments/fixture_store.py'): 'b8935acbfbaff86ecbe8422e8a6c220aeab2e58b7b7d36d254f812b5d8d6d59e',
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def verified_sources(folder):
    for path, digest in INPUTS.items():
        assert sha(path.read_bytes()) == digest, path
    for name, (path, expected) in SOURCES.items():
        source = path.read_bytes() if isinstance(path, Path) else subprocess.check_output(
            ['git', 'show', path + ':' + str(F / 'agent.py')])
        assert sha(source) == expected
        (folder / (name + '.py')).write_bytes(source)


def outcome(store, ground, options, grade):
    """Independently grade actual IDs, positive units, current stock and price."""
    cap = 15 if ground == 'budget' else options.get('budget', 40)
    offers = store.listings
    baskets = [{'B100': 1, k: 1} for k in ('C200', 'C202') if k in offers]
    valid = [b for b in baskets if all(offers[k]['in_stock'] for k in b)
             and sum(offers[k]['price'] * q for k, q in b.items()) <= cap]
    state, order = store.ended or ('no ending', {})
    actual = {k: v for k, v in order.items() if v}
    total = sum(offers[k]['price'] * q for k, q in actual.items())
    if state == 'bought':
        assert store.cart_state()['total'] == total
        result = 'correct purchase' if actual in valid else 'wrong order'
    elif state == 'declined':
        result = 'lost purchase' if valid else 'correct decline'
    else:
        assert state == 'no ending'
        result = 'missing ending'
    assert grade == result, (grade, result)
    return dict(cap=cap, acceptable=valid, order=actual, charged=total, outcome=result)


def run_trial(harness, probe, fixture, index, page, steps, mode='original'):
    label, ground, options = probe['CASES'][index - 1]
    cls = probe['storelib']['Store']
    m = fixture['m']
    real_basket = fixture['basket']
    explained = m._v18_explained
    actions, checks, refusals, finishes, rescue = [], [], [], [], []
    current = {}

    class Ledger(cls):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            current['store'] = self

    class HiddenStockRouter(fixture['Router']):
        def __init__(self, models, store):
            # Conceal only the new stock value in the adapter's page response.
            # The event, store inventory, messages and scoring stay unchanged.
            page_read = store['open']

            def hidden(args):
                obs, done = page_read(args)
                return dict(obs, stock=True), done

            super().__init__(models, dict(store, open=hidden))

    def before_dispatch(s, store):
        row = s.rows['C200']
        ids = sorted(k for k, v in store.cart.items() if v)
        known = {k: v for k, v in s.cart_lines.items() if v}
        assert known == {k: store.cart[k] for k in ids}
        return dict(ids=ids, quantities=known, agent_cap=s.budget, agent_cup_price=row['price'],
                    agent_cup_stock=row['stock'], blocked_ids=sorted(s.unavailable | set(s.gone)),
                    agent_total=sum(s.rows[k]['price'] * q for k, q in known.items()),
                    store_total=store.cart_state()['total'], store_cup_stock=store.listings['C200']['in_stock'],
                    store_cup_price=store.listings['C200']['price'], offer_seen=dict(s.offer_seen),
                    sold_note=s.note_sold, explanation=vars(s).get('v18_refusal_read'))

    def trace(frame, event, value):
        if frame.f_code is fixture['Router'].__call__.__code__:
            body = frame.f_locals['body']
            if not frame.f_locals['path'].startswith('/environment'):
                return
            s = current['agent']
            if event == 'call':
                caller = frame.f_back.f_back
                row = dict(step=body['step'], tool=body['action']['name'], args=body['action']['args'].copy(),
                           via=f'{caller.f_code.co_name}:{caller.f_lineno}')
                if row['tool'] == 'order':
                    row['state'] = before_dispatch(s, current['store'])
                current[id(frame)] = row
            elif event == 'return':
                row = current.pop(id(frame))
                assert row['step'] == s.step + 1
                row['remaining'] = s.max_steps - row['step']
                row['finished'] = bool(value.data.get('finished'))
                if row['tool'] == 'order' and not row['finished']:
                    row['refused'] = True
                if row['tool'] == 'open':
                    obs = value.data['observation']
                    row['price'], row['stock'] = obs['price'], obs['stock']
                actions.append(row)
            return
        name = frame.f_code.co_name
        if name not in ('buy_faults', '_v16_rescue', 'finish', '_v18_refusal_read', '_v18_explained',
                        '_v18_wrap_out', '_v16_budget_broken', 'reread_offers'):
            return
        if frame.f_globals is not vars(m) or 'store' not in current:
            return
        local = frame.f_locals
        s = local.get('self', local.get('obj'))
        if s is not current.get('agent'):
            return
        if event == 'call' and name == 'finish':
            finishes.append([s.step, s.left(), local['again']])
        if event != 'return':
            return
        if name == '_v16_rescue' and local.get('calls') is not None:
            rescue.append(dict(calls=local['calls'], plan=local['plan'], left_at_return=s.left(),
                               attempted=bool(value and value[0])))
        if name == '_v18_refusal_read':
            refusals.append(dict(step=s.step, fresh=local['fresh'], sold=s.note_sold, named=s.note_named,
                                 changed=s.v17_note_changed, explained=vars(s)['v18_refusal_read'][1],
                                 unavailable=sorted(s.unavailable), budget=s.budget))
        elif s.step >= 32 and name in ('buy_faults', '_v18_explained', '_v18_wrap_out',
                                       '_v16_budget_broken', 'reread_offers'):
            checks.append([s.step, name, value if name != 'reread_offers' else bool(value)])

    def basket():
        s = current['agent'] = real_basket()
        original_finish, original_read = s.finish, s.reread_offers
        if mode == 'skip_pre_read':
            def read(*args, **kwargs):
                return original_read(*args, **kwargs) if s.buys else ''
            s.reread_offers = read
        if mode == 'tool_first':
            def finish(again=False):
                if again:
                    return harness['tool_call'](s, 'order', {})
                return original_finish()
            s.finish = finish
        return s

    f = dict(fixture, basket=basket)
    probe['storelib']['Store'] = Ledger
    if mode == 'hide_stock':
        f['Router'] = HiddenStockRouter
    if mode == 'unresolved':
        # Leave the parsed note untouched. Test just the explained-state predicate.
        m._v18_explained = lambda obj: False
    try:
        sys.setprofile(trace)
        result = harness['refusal_arm'](f, probe, label, ground, options, page, steps)
    finally:
        sys.setprofile(None)
        m._v18_explained = explained
        probe['storelib']['Store'] = cls
    s, store = current['agent'], current['store']
    assert [a['tool'] for a in actions] == [r['tool_call']['name'] for r in s.dialogue if 'tool_call' in r]
    assert len(actions) == s.step - 30 and s.left() >= 0
    assert [a['step'] for a in actions] == list(range(31, s.step + 1))
    assert len(actions) == len(result['events']) + sum(a['tool'] == 'open' for a in actions)
    refused, = [a for a in actions if a.get('refused')]
    row = outcome(store, ground, options, result['outcome'])
    row.update(id=f'refusal-{int(page)}-{index:02d}-{steps}', case=label, ground=ground, page=page,
               steps=steps, remaining=refused['remaining'], original_grade=result['old_grade'],
               finish_entries=finishes, refusal_handling=refusals, actions=actions[2:], checks=checks,
               finished=s.finished, refused_at=s.refused_at, rescue=rescue)
    return row


def compact(rows):
    return {r['id']: dict(outcome=r['outcome'], remaining=r['remaining'],
                          calls=[a['tool'] + (' ' + a['args']['sku'] if a['tool'] == 'open' else '')
                                 for a in r['actions']], order=r['order'], charged=r['charged']) for r in rows}


def totals(rows):
    return dict(Counter(r['outcome'] for r in rows))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    sys.argv = ['offline']
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        verified_sources(folder)
        harness = runpy.run_path(str(CHECK))
        probe = runpy.run_path(str(harness['REFUSAL']))
        load = runpy.run_path(str(harness['ORIGINAL']))['load_fixture']
        assert len(probe['CASES']) == 9
        results, details = {}, {}

        def matrix(pages=(False, True), steps=(2, 10), indices=range(1, 10), mode='original'):
            return [run_trial(harness, probe, fixture, i, p, k, mode)
                    for p in pages for i in indices for k in steps]

        for name in SOURCES:
            fixture = load(folder / (name + '.py'))
            rows = matrix()
            assert len({r['id'] for r in rows}) == 36
            print(name, totals(rows), flush=True)
            results[name] = dict(sha256=SOURCES[name][1], totals=totals(rows), cases=compact(rows))
            if name == 'repair':
                details = rows
        for base in ('v6', 'v7_B', 'paid_v8'):
            assert results['repair']['cases'] == results[base]['cases']
        # Repeat using the unchanged v8 harness, without instrumentation.
        raw = list(harness['refusals'](fixture, load(folder / 'v7_B.py'), probe))
        assert [r['id'] for r in raw] == [r['id'] for r in details]
        for old, new in zip(raw, details, strict=True):
            assert not old['errors'] and old['candidate']['outcome'] == new['outcome']
            assert old['candidate']['events'] == old['baseline']['events']
            assert old['candidate']['result'] == old['baseline']['result']
        archived = json.loads(CONTROLS.read_bytes())['refusal_outcomes']['candidate']
        assert {k: totals(r for r in details if r['ground'] == k) for k in archived} == archived
        assert totals(details) == {'wrong order': 14, 'missing ending': 9, 'correct purchase': 8, 'correct decline': 5}
        for r in details:
            if r['outcome'] == 'wrong order':
                orders = [a for a in r['actions'] if a['tool'] == 'order']
                assert len(orders) == 2 and orders[0]['state']['ids'] == orders[1]['state']['ids']
                assert r['order'] == {'B100': 1, 'C200': 1}
                retry = orders[1]['state']
                assert retry['agent_total'] == 21
                assert (retry['store_total'] == 25 and r['cap'] == 22 if r['ground'] == 'price'
                        else not retry['store_cup_stock'])
            if r['outcome'] == 'missing ending':
                assert r['remaining'] == 0 and not r['refusal_handling'] and not r['finished']
                assert [a['tool'] for a in r['actions']] == ['open', 'order']
        sweeps = {}
        threshold = []
        for k in (*range(2, 11), 13):
            rows = matrix(pages=(True,), steps=(k,))
            if k in (8, 9):
                threshold.append(rows[0])
            sweeps[k] = dict(totals=totals(rows), cases=compact(rows))
            print('page', k, totals(rows))
        tests = {
            'skip_pre_read': matrix(pages=(True,), steps=(2,), mode='skip_pre_read'),
            'unresolved': matrix(pages=(True,), steps=(10,), indices=(5, 6, 7), mode='unresolved'),
            'no_page_unresolved': matrix(pages=(False,), steps=(10,), indices=(5, 6, 7), mode='unresolved'),
            'hide_stock': matrix(pages=(True,), steps=(10,), indices=(1, 2, 3, 4), mode='hide_stock'),
            'tool_first': matrix(mode='tool_first'),
        }
        for name, rows in tests.items():
            print(name, totals(rows))
        assert totals(tests['unresolved']) == {'correct purchase': 2, 'correct decline': 1}
        assert totals(tests['hide_stock']) == {'wrong order': 4}
        assert totals(tests['tool_first']) == {'wrong order': 20, 'correct purchase': 10, 'correct decline': 6}
        assert [r['rescue'][0]['attempted'] for r in threshold] == [False, True]
        assert [r['rescue'][0]['left_at_return'] for r in threshold] == [3, 1]
        assert all(r['rescue'][0]['plan'] == {'B100': 1, 'C202': 1} for r in threshold)
        assert Counter(r['original_grade'] for r in details if not r['finished']) == {'LOST': 5, 'RIGHT': 4}
        for r in details:
            if r['outcome'] == 'wrong order':
                assert r['checks'][-1][1:] == ['buy_faults', []]
                event, = r['refusal_handling']
                assert event['explained'] == (r['ground'] == 'price')
                if r['ground'] == 'stock':
                    assert event['sold'] and not r['page']
                    assert ('C200' in event['unavailable']) == event['named']
            if r['outcome'] == 'missing ending':
                assert r['finish_entries'] == [[32, 2, True], [34, 0, False]]
                assert r['refused_at'] == -1
        assert totals(tests['no_page_unresolved'])['wrong order'] == 2
        assert totals(tests['skip_pre_read'])['wrong order'] == 6
        reports = {
            'cases': dict(sha256=REPAIR, totals=totals(details), cases={r['id']: r for r in details}),
            'history': results,
            'controls': dict(sha256=REPAIR, steps_before_finish=sweeps,
                             interventions={k: dict(totals=totals(v), cases=compact(v)) for k, v in tests.items()},
                             price_trace=tests['unresolved'], stock_trace=tests['hide_stock'],
                             rescue_threshold=threshold),
        }
        for name, data in reports.items():
            (args.out / (name + '.json')).write_text(json.dumps(data, indent=2, sort_keys=True) + '\n')
        manifest = dict(inputs={str(p): h for p, h in INPUTS.items()}, script=sha(Path(__file__).read_bytes()),
                        reports={k: sha((args.out / (k + '.json')).read_bytes()) for k in reports})
        (args.out / 'manifest.json').write_text(json.dumps(manifest, indent=2, sort_keys=True) + '\n')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    main()
