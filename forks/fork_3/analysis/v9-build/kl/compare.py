"""Audit the recorded seed-0 KL baskets without running an agent or a model."""
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import zip_longest
import json
from pathlib import Path
import re
import sys


HERE = Path(__file__).resolve().parent
REPORT = HERE.parents[1] / 'v8-build/out/paid/kl.json'
PIN = 'faacb76c0ac47b42fbe2c9e8cd55e814fad3e0922ffcfda59bac85ca5d837c18'


def first(left, right):
    missing = object()
    return next((i for i, pair in enumerate(zip_longest(left, right, fillvalue=missing), 1)
                 if pair[0] != pair[1]), None)


def reply(record):
    if record.get('capped'):
        return 'local refusal'
    assert record['status'] == 200
    messages = [c['message'] for c in record['response']['choices']]
    return [(m.get('content'), [t['function'] for t in m.get('tool_calls') or []])
            for m in messages]


def cell(root, label, version, report):
    prior = version == 7
    path = root / ('f3v7b/f3v7-j5' if prior else 'f3v8/paid') / f'{label}-f3v{version}-s0'
    pins = report['cells'][label]
    rows = {}
    records = defaultdict(list)
    for name in ['episodes', 'calls']:
        raw = (path / (name + '.jsonl')).read_bytes()
        assert sha256(raw).hexdigest() == pins[('baseline_' if prior else '') + name + '_sha256']
        for d in map(json.loads, raw.splitlines()):
            if name == 'episodes':
                rows[d['task']] = d
            else:
                records[d['episode']].append(d)
    assert len(rows) == len(records) == pins['total']
    worlds = {}
    world_hashes = []
    for task in sorted(rows):
        e = rows[task]
        raw = (path / 'worlds' / f'X0-{task}.json').read_bytes()
        world_hashes.append(sha256(raw).hexdigest())
        world = json.loads(raw)
        assert world['task'] == task and not world['harness_errors']
        assert world['orders'] == e['orders'] and world['declines'] == e['declines'] == []
        assert world['basket_verdict'] == e['verdict']['details'][0]
        assert len(world['orders']) == 1 and world['orders'][0]['step'] == len(world['calls'])
        rec = records[e['episode']]
        assert sum(not d.get('capped') for d in rec) == e['inference_calls']
        worlds[f'{label}/{task}'] = world, rec
    return worlds, sha256(''.join(world_hashes).encode()).hexdigest()


def request(rec):
    return rec[0]['request']['messages'][0]['content'][1]['text']


def plan(rec):
    return json.loads(reply(rec[0])[0][0])['items']


def by_id(node, items):
    if isinstance(node, dict):
        if {'id', 'price', 'aisle_name', 'name'} <= node.keys():
            items[node['id']] = node
        for value in node.values():
            by_id(value, items)
    elif isinstance(node, list):
        for value in node:
            by_id(value, items)


def lines(world):
    items = {}
    by_id(world['canonical_observations'], items)
    grouped = defaultdict(dict)
    for line in world['orders'][0]['lines']:
        key = line['id']
        aisle = items[key]['aisle_name']
        assert key not in grouped[aisle]
        grouped[aisle][key] = line['how_many']
    return grouped, items


def compare(row, previous, current):
    b, prior = previous
    v, rec = current
    assert b['variants'] == v['variants'] and request(rec) == request(prior)
    assert [int(x) for x in re.findall(r'(\d+) US cents', request(rec))] == [
        g['budget'] for g in row['goals']]
    assert row['candidate'] == v['basket_verdict']['complete']
    assert row['baseline'] == b['basket_verdict']['complete']
    for world in [b, v]:
        assert len(world['messages']) == len(world['replies']) == len(world['shopper_log']) == 3
        assert world['messages'] == [c['args']['note_text'] for c in world['canonical_calls']
                                     if c['name'] == 'contact_customer']
    old, old_goods = lines(b)
    new, goods = lines(v)
    assert old.keys() == new.keys() == {g['aisle'] for g in row['goals']}
    before = {p['task']: p['category'] for p in b['basket_verdict']['parts']}
    changes = []
    for goal, part in zip(row['goals'], v['basket_verdict']['parts'], strict=True):
        aisle = goal['aisle']
        assert goal['task'] == part['task'] and goal['verdict'] == part['category']
        assert part['basis'] == 'empirical'
        assert new[aisle] == goal['lines'] and len(new[aisle]) == 1
        key, units = next(iter(new[aisle].items()))
        assert units == goal['wanted'] == part['units'] == part['units_asked']
        assert goods[key]['price'] * units == goal['cents'] <= goal['budget']
        assert goods[key]['stock_ok']
        v8 = goal['verdict']
        baseline = before[goal['task']]
        if v8 != 'correct' or baseline != 'correct' or old[aisle] != new[aisle]:
            changes.append(dict(aisle=aisle, B=baseline, v8=v8, same_lines=old[aisle] == new[aisle],
                                B_cents=sum(old_goods[p]['price'] * q for p, q in old[aisle].items()),
                                v8_cents=goal['cents'], units=units, limit=goal['budget']))
    assert sum(g['cents'] for g in row['goals']) == v['orders'][0]['charged'] == row['charged']
    pacing = [i for i, q in enumerate(v['shopper_log'], 1) if q['kind'] == 'pacing']
    if row['baseline'] and row['candidate']:
        return dict(v8_pacing=pacing)
    first_diffs = dict(model_request=first([d['request'] for d in prior], [d['request'] for d in rec]),
                       model_reply=first(map(reply, prior), map(reply, rec)),
                       store_step=first(b['calls'], v['calls']),
                       shopper_question=first(b['messages'], v['messages']),
                       shopper_reply=first(b['replies'], v['replies']),
                       cart_edit=first(*([c for c in world['canonical_calls'] if c['name'] == 'put_quantity']
                                         for world in (b, v))))
    return dict(B_passed=row['baseline'], v8_passed=row['candidate'], first_difference=first_diffs,
                B_plan_items=len(plan(prior)), v8_plan_items=len(plan(rec)),
                v8_pacing=pacing,
                failed_or_changed=changes)


def main(root):
    assert sha256(REPORT.read_bytes()).hexdigest() == PIN
    report = json.loads(REPORT.read_bytes())
    worlds = {7: {}, 8: {}}
    hashes = {}
    for version in worlds:
        for label in ('KL2', 'KL3'):
            records, checksum = cell(root, label, version, report)
            worlds[version].update(records)
            hashes[f'{label}_v{version}'] = checksum
    assert report['episodes'].keys() == worlds[7].keys() == worlds[8].keys()
    rows = {}
    counts = Counter()
    failures = Counter()
    cases = set()
    for name, row in sorted(report['episodes'].items()):
        entry = compare(row, worlds[7][name], worlds[8][name])
        counts['B_passes'] += row['baseline']
        counts['v8_passes'] += row['candidate']
        counts['baskets'] += 1
        counts['goals'] += len(row['goals'])
        counts['units'] += sum(g['wanted'] for g in row['goals'])
        counts['v8_pacing_on_' + ('passes' if row['candidate'] else 'failures')] += len(entry['v8_pacing'])
        refused = [i for i, d in enumerate(worlds[8][name][1], 1) if d.get('capped')]
        if refused:
            assert row['candidate'] and row['baseline'] and refused == [13, 14]
        counts['v8_local_refusals'] += len(refused)
        if row['candidate'] and row['baseline']:
            continue
        rows[f'C{len(rows) + 1:02d}'] = dict(cell=name[:3], **entry)
        for g in row['goals']:
            if g['verdict'] != 'correct':
                failures[g['verdict']] += 1
                cases.add(g['task'])
    assert counts['baskets'] == 22 and (counts['B_passes'], counts['v8_passes']) == (12, 11)
    assert counts['goals'] == 53 and counts['units'] == 64 and counts['v8_local_refusals'] == 2
    failed = [a for case in rows.values() for a in case['failed_or_changed'] if a['v8'] != 'correct']
    counts['v8_failures_same_line_and_units'] = sum(a['same_lines'] for a in failed)
    counts['v8_failures_previously_correct'] = sum(a['B'] == 'correct' for a in failed)
    assert len(rows) == 12 and len(cases) == 9 and len(failed) == 14
    assert failures == {'request_not_met': 8, 'needs_not_found': 6}
    assert report['decisions']['counts']['refused_checkouts'] == 0
    data = dict(historical_report_sha256=PIN, world_group_sha256=hashes, counts=counts,
                v8_failed_goals=failures, distinct_failed_tasks=len(cases), cases=rows)
    print(json.dumps(data, indent=2))


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    main(Path(sys.argv[1]))
