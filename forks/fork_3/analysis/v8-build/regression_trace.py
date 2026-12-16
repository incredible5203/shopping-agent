"""Trace v8 checkout decisions and count overlapping veto signals at v7 B orders.

From private/oro, run with python3 -I -B and arguments CANDIDATE.py SHA256.
Recorded replies are replayed only against matching model requests.
Snapshots test candidate checkout on the final B state, including B's parsed
goals. They do not reconstruct earlier cart events or candidate-only metadata.
"""
from collections import Counter
import copy
import json
from pathlib import Path
import runpy
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from regression_inputs import CELLS, FORK, HERE, HISTORY, OUTPUT, ROOT, SPECIAL, cell_dir, cell_hash, digest, read, save
from regression_replay import player, check

TV = 'v7/C/t-52bddabbe7'
B_AUDIT = FORK / 'analysis/v7-duplicate-check/duplicate_audit.py'
CASES = FORK / 'analysis/v7-duplicate-check/checkout_cases.py'
VETOES = ('same_goal_multiple_listings', 'total_units_excess', 'total_listings_excess',
          'unrelated_product', 'remove_extra', 'reduce_quantity', 'raise_quantity',
          'unconfirmed_change', 'other_checkout_fault')


def signals(event, faults):
    issues, fixes = event['issues'], event['fixes']
    flags = set()
    for _, _, reason in issues:
        if reason.startswith('keep one listing for '):
            flags.add('same_goal_multiple_listings')
        elif reason.startswith('unrelated product '):
            flags.add('unrelated_product')
        else:
            flags.add({'too many units for the request': 'total_units_excess',
                       'more listings than requested': 'total_listings_excess'}[reason])
    for _, have, want in fixes:
        flags.add('remove_extra' if want == 0 else 'reduce_quantity' if have > want else 'raise_quantity')
    covered = {reason for _, _, reason in issues}
    covered.update(f'{i} is held at {have} units where {want} are asked' for i, have, want in fixes)
    assert covered.issubset(faults)
    for reason in set(faults) - covered:
        flags.add('unconfirmed_change' if reason.startswith('the store did not confirm') else 'other_checkout_fault')
    return sorted(flags)


def observe(cls, tracing, events):
    """Record actual return values and locals without rerunning the check."""
    original = cls.order_check

    def detailed(agent):
        if not tracing[0]:
            return original(agent)
        frame = sys._getframe(1)
        route = []
        while frame and len(route) < 4:
            if frame.f_code.co_filename == original.__code__.co_filename:
                route.append(f'{frame.f_code.co_name}:{frame.f_lineno}')
            frame = frame.f_back
        entry = dict(step=agent.step, route=route, goals=[g.name for g in agent.items])
        before = sys.getprofile()

        def capture(frame, event, result):
            if event == 'return' and frame.f_code is original.__code__:
                local = frame.f_locals
                for name in ('held', 'labels', 'owner', 'requested'):
                    if name in local:
                        entry[name] = copy.deepcopy(local[name])

        try:
            sys.setprofile(capture)
            issues, fixes = original(agent)
        finally:
            sys.setprofile(before)
        entry.update(issues=issues, fixes=fixes)
        events.append(entry)
        return issues, fixes

    cls.order_check = detailed


def snapshot(cls, frozen, tracing, events):
    # This object is disconnected from the store. Only the candidate's checkout
    # reads these fields. No diagnostic ever rewrites the playing B agent.
    obj = object.__new__(cls)
    vars(obj).update(frozen)
    tracing[0] = True
    events.clear()
    faults = cls.buy_faults(obj)
    assert len(events) == 1
    entry = events[0]
    entry.update(faults=faults, signals=signals(entry, faults))
    return entry


def compressed(events):
    # Keep one full frame per distinct decision and the calling paths for repeats.
    seen = {}
    for entry in events:
        body = {k: v for k, v in entry.items() if k not in ('step', 'route')}
        key = json.dumps(body, sort_keys=True)
        record = seen.setdefault(key, dict(body, calls=[]))
        record['calls'].append([entry['step'], ' > '.join(entry['route'])])
    return list(seen.values())


def same_aisle(source):
    library = runpy.run_path(str(CASES), run_name='checkout_cases')
    fixture = library['load_fixture'](source)
    events = []
    observe(fixture['m'].Cairn, [True], events)
    case = library['probe'](fixture, 'two different cups requested', extra='cup', separate=True)
    assert case['passed'] and case['purchases'] == [{'B100': 1, 'C200': 1, 'X300': 1}]
    assert events and not any(e['issues'] or e['fixes'] for e in events)
    assert events[-1]['owner'] == {'B100': [1], 'C200': [2], 'X300': [3]}
    return dict(name=case['case'], fixture_sha256=digest(CASES), purchases=case['purchases'],
                actions=case['actions'], trace=compressed(events))


def main(source, sha):
    assert Path.cwd() == ROOT and digest(source) == sha
    manifest = HERE / 'regression/inputs.json'
    hashes = read(manifest)['cells']
    p = player(source, sha, 7)
    audit_order = runpy.run_path(str(B_AUDIT), run_name='audit_order')['inspect']
    cls = p['agents']['cand'].Cairn
    native = p['agents']['native'].Cairn
    original = native.buy_faults
    tracing, events, captured = [False], [], []
    observe(cls, tracing, events)

    omit = {'client', 'store_lock', 'model_lock', 'pace_lock', 'local', 'km_engine_obj'}

    def intercept(agent):
        result = original(agent)
        if not result:
            # Only the last clean B check immediately before a recorded order is scored.
            try:
                fields = {k: v for k, v in vars(agent).items() if k not in omit}
                memo = {id(agent): None}
                captured[:] = [(agent.step, copy.deepcopy(fields, memo))]
            except Exception as exc:
                raise SystemExit(f'Cannot copy B state. {exc}') from exc
        return result

    native.buy_faults = intercept
    totals, audit, targets, affected = Counter(), {}, {}, []
    for name in VETOES + ('any',):
        audit[name] = dict(failed=0, correct=0, unjudged=0, sole_signal=0)
    for cell in ('KL3', 'C', *(c for c in CELLS if c not in ('C', 'KL3'))):
        folder = cell_dir(7, cell)
        assert cell_hash(folder) == hashes[f'7/{cell}']
        records = p['replay'].load_calls(folder / 'calls.jsonl')
        episodes = [json.loads(line) for line in (folder / 'episodes.jsonl').read_text().splitlines()]
        assert {e['task'] for e in episodes} == set(records) and len(episodes) == CELLS[cell] == len(records)
        for e in episodes:
            task = e['task']
            uid = f'v7/{cell}/{task}'
            tracing[0] = uid in (SPECIAL, TV)
            events.clear()
            captured.clear()
            world = read(folder / 'worlds' / f'X0-{task}.json')
            row = check(7, cell, p, p, records[task], e, world)
            assert not row['stop'] and row['identical'] == (uid != SPECIAL), row
            totals['replayed'] += 1
            if not e['orders']:
                totals['declines'] += 1
                continue
            live = list(events)
            step, frozen = captured[0]
            order = e['orders'][0]
            assert order['step'] == step + 1
            view = snapshot(cls, frozen, tracing, events)
            actual = {line['id']: line['how_many'] for line in order['lines']}
            assert len(actual) == len(order['lines']) and view['held'] == actual, uid
            parts = p['expected'](e)
            grade = 'unjudged' if 'unjudged' in parts else 'correct' if row['correct'] else 'failed'
            totals['orders'] += 1
            totals[grade] += 1
            flags = view['signals']
            if flags:
                affected.append(dict(id=uid, grade=grade, signals=flags, parts=parts))
                for name in flags + ['any']:
                    audit[name][grade] += 1
                    audit[name]['sole_signal'] += int(len(flags) == 1)
            if uid in (SPECIAL, TV):
                assert live
                purchases = audit_order(cell, folder, e)['purchased']
                assert sum(g['cents'] for g in purchases) == order['charged']
                targets[uid] = dict(native_order=order, native_parts=parts, snapshot=view, native_charges_cents=purchases,
                                    matched_requests=row['candidate_requests'], live=compressed(live))
                if uid == TV:
                    assert row['candidate_correct'] and not flags and not live[-1]['issues'] and not live[-1]['fixes']
                    assert live[-1]['owner'] == {'p-8489fb8356f1': []}
                    targets[uid]['candidate_order'] = p['world'].orders[0]
                    targets[uid]['candidate_charges_cents'] = [g['cents'] for g in purchases]
                else:
                    assert row['safe_target'] and not p['world'].orders and p['world'].declines
                    assert live[-1]['issues'] and live[-1]['step'] == row['common_store_calls'] == 92
                    assert [g['wanted'] for g in purchases] == [1, 1, 1] == list(row['requested'])
                    assert purchases[0]['cents'] == 12718 and purchases[0]['over_cents'] == 1743
                    assert live[-1]['requested'] == {1: 1, 2: 0, 3: 1, 4: 1}
                    targets[uid]['candidate_charges_cents'] = [0] * len(purchases)
                    for key in ('common_store_calls', 'native_suffix', 'candidate_suffix', 'candidate_end', 'requested'):
                        targets[uid][key] = row[key]
                print(uid, flags, live[-1]['route'], flush=True)
        print(cell, dict(totals), flush=True)
    assert totals == dict(replayed=175, declines=8, orders=167, correct=110, failed=47, unjudged=10)
    assert set(targets) == {TV, SPECIAL}
    result = dict(sha256=sha, native=HISTORY[7][2], inputs_sha256=digest(manifest), script_sha256=digest(Path(__file__)),
                  audit_sha256=digest(B_AUDIT), totals=totals, targets=targets, controlled=same_aisle(source), vetoes=audit, affected=affected,
                  method='Apply candidate buy_faults once per ordered episode to a disconnected copy of the last clean B state. '
                         'Overlapping signals count once each. Fixes are repair opportunities. Unjudged parts exclude a basket from graded counts. '
                         'No controlled case contributes. This does not measure isolated causal effect, new metadata or fresh model responses.')
    assert digest(source) == sha
    root = OUTPUT / sha
    root.mkdir(exist_ok=True, parents=True)
    out = Path(tempfile.mkdtemp(prefix='trace-', dir=root)) / 'trace.json'
    save(out, result)
    print(out, affected)
    assert [a['id'] for a in affected] == [SPECIAL]


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions must be enabled')
    with tempfile.TemporaryDirectory() as work:
        tempfile.tempdir = work
        main(Path(sys.argv[1]).resolve(), sys.argv[2])
