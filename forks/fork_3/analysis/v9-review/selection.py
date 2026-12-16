"""Measure whether unsuccessful order lines were present at first checkout."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import runpy
import sys
from types import FunctionType

HERE = Path(__file__).resolve().parent
READER = runpy.run_path(str(HERE / 'checkout.py'))
A, PIN = READER['A'], READER['CANDIDATE']


def track(p):
    cls = p['agents']['cand'].Cairn
    original = cls.__init__

    def init(s, *args, **kwargs):
        original(s, *args, **kwargs)
        world = p['world']
        draw = world.draw_checkout_event
        p['agent'] = s
        p['first'] = {}

        def snapshot(lines):
            p['first'] = {r['id']: (r['qty'], r['price']) for r in lines}
            return draw(lines)

        world.draw_checkout_event = snapshot

    cls.__init__ = init


def known_goods(goal, w):
    """Describe historical coverage only. No new grades or data go into the player."""
    correct = {}
    for key, label in ((goal.get('labels') or {}).get('orders') or {}).items():
        if label.get('category') != 'correct':
            continue
        lines = json.loads(key)
        if len(lines) != 1 or lines[0][1] != 1:
            continue
        i = lines[0][0]
        record = w.store.catalogue.get(i) or {}
        entry = record.get('row') or record.get('row_from_detail') or record.get('detail') or {}
        correct[i] = entry.get('price')
    return correct


def measure(p, group, task, calls, episode, recording, native):
    row = A['observe'](p, group, task, calls, episode, recording, native)
    assert not row.get('error')
    if row['stop'] or row['correct']:
        return row, None
    w, s, first = p['world'], p['agent'], p['first']
    e = w.checkout_event or {}
    after = Counter(c['name'] for c in w.canonical_calls[e.get('step', 0):])
    stats = dict(ground=e.get('ground'), first_lines=len(first), after_event=after if e else None)
    if w.declines:
        if e.get('ground') == 'budget down':
            goals = [part.task for part in w.parts] if '+' in task else [w.task]
            minima = [min((p for p in known_goods(goal, w).values() if type(p) in (int, float)),
                          default=None) for goal in goals]
            stats.update(historical_minima=minima,previous_total=sum(n * price for n, price in first.values()),
                         new_limit=e['limit'], final_agent_limit=s.budget)
        return row, stats
    assert len(w.orders) == 1 and e
    final = {r['id']: r['how_many'] for r in w.orders[0]['lines']}
    stats['identical_goods'] = final == {i: q for i, (q, _) in first.items()}
    parts = []
    if '+' in task:
        get_row = w.basket_verdict.__func__.__globals__['_row']
        for k, part in enumerate(w.basket_verdict()['parts']):
            if part['category'] == 'correct':
                continue
            def owned(lines):
                return [i for i in lines if get_row(w.store, i).get('aisle_name') == w.aisles[k]]
            lines = owned(final)
            assert len(lines) == 1
            parts.append((part['category'], lines[0], owned(first), w.parts[k].task))
    else:
        assert len(final) == 1
        parts.append((p['rw'].judge(w).category, next(iter(final)), list(first), w.task))
    assert parts
    stats['nonpassing_goals'] = []
    for cat, i, previous, goal in parts:
        key = p['rw'].order_key([dict(id=x, how_many=first[x][0]) for x in previous])
        labels = (goal.get('labels') or {}).get('orders') or {}
        known = known_goods(goal, w)
        stats['nonpassing_goals'].append(dict(
            other_known_correct_singletons=len(known.keys() - set(previous)),
            category=cat, same_line_and_count=i in first and first[i][0] == final[i],
            history_for_first_lines=(labels.get(key) or {}).get('category'),
            prior_line_sold=e['ground'] == 'stock' and e['line'] in previous,
            new_id=i not in previous))
    return row, stats


def cell(job):
    key, src = job
    ce = runpy.run_path(str(A['CE']))

    def load(path, sha, version):
        p = ce['player'](path, sha, version)
        p['_ce'] = ce
        track(p)
        return p

    fn = ce['play_cell']
    local = dict(fn.__globals__, player=load, outcome=measure, V8=PIN)
    observed = FunctionType(fn.__code__, local)((key, src))
    assert [r for r, _ in observed] == A['ce_cell']((key, src, PIN))
    return observed


def run(src):
    assert READER['DIGEST'](src) == PIN
    assert all(READER['DIGEST'](p) == h for p, h in A['INPUTS'].items())
    cells = runpy.run_path(str(A['CE']))['HASHES']
    with ProcessPoolExecutor(max_workers=5) as pool:
        paired = [r for batch in pool.map(cell, [(k, src) for k in cells]) for r in batch]
    assert len(paired) == 104
    report = A['summary']([r for r, _ in paired])
    assert report == READER['READ'](READER['REPORT'])['summary']['CE']['candidate']
    cases = {r['id']: s for r, s in paired if s}
    assert len(cases) == report['scored'] - report['correct']
    counts = Counter()
    for c in cases.values():
        for q in c.get('nonpassing_goals', []):
            counts[q['category'], q['same_line_and_count']] += 1
    summary = [dict(category=k, present_at_first_checkout=same, count=n)
               for (k, same), n in sorted(counts.items())]
    print(json.dumps(dict(candidate=PIN, episodes=report, goals=summary, cases=cases),
                     sort_keys=True, indent=2))


if __name__ == '__main__':
    if not __debug__:
        sys.exit('Enable assertions')
    run(Path(sys.argv[1]).resolve())
