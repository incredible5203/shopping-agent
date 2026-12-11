"""Decision replay for V1: binding a requirement to the store's vocabulary of its aisle (agent_v5 plan).

**The defect.** Strict proof reads only a key named exactly for the requirement's property. The reading names the
property in the shopper's or the model's words ("fabric", "frame", "dietary", "fastening"), and the store uses its own
("material", "frame type", "dietary needs", "closure"). Wesley's v4 review replayed the recorded readings: 81 of 548
requirements were proven by no correct listing, so E', D1, D2 and D3 could not act on them.

**The change.** When no read record of the aisle has a key named exactly for the property, strict proof binds the
requirement to the aisle's key whose values hold the required value: a unique key sharing a word with the property
first, otherwise a unique key; twin keys count as one; keys named for the item's other requirements are excluded;
numeric, negated and comparative values are never bound.

**What this replays.** Every requirement in the recorded readings (events `brief`) of fork_2's replica runs. Each is
put in an episode whose read records are the whole aisle of the task's correct listings in the replica catalogue
(every listing the agent could have read, the hardest setting for a unique binding).
- **The gain, reported:** requirements proven on a correct listing with the binding, against strict proof without it.
- **The control, judged:** for every recorded item reading, no listing of a replica order labelled
  `request_not_met` becomes proven for every requirement of the item through a binding. D1 and D2 act only on a
  listing proven for every requirement, so such a listing would be ordered.
- **Reported:** the same count for `needs_not_found` (such a listing may meet every read requirement and fail only a
  requirement the agent never learned) and for `not_the_best_option` (it meets the requirements; only its price is
  above the cheapest).

Usage: python3 -I checks/vocab_binding.py AGENT_PATH
"""
import collections
import glob
import json
import os
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LIB = runpy.run_path(str(HERE / 'finish.py'), run_name='lib')
sys.path.insert(0, str(ROOT / 'tests'))
import r20_replica_world as RW  # noqa: E402


def readings():
    seen = set()
    for d in sorted(glob.glob(str(HERE.parent / 'eval' / 'run*-replica'))):
        plan = json.load(open(os.path.join(d, 'plan.json')))
        slots = {s for s, (p, _) in plan['artifacts'].items() if 'fork_2' in p and 'control' not in p}
        for f in glob.glob(os.path.join(d, 'events', '*.json')):
            slot, task = os.path.basename(f)[:-5].split('-', 1)
            if slot not in slots:
                continue
            brief = next((e for e in json.load(open(f)) if isinstance(e, dict) and e.get('kind') == 'brief'), {}).get('brief') or {}
            for item in brief.get('items') or []:
                musts = tuple(str(x) for x in item.get('musts') or [])
                key = (task, str(item.get('name') or ''), musts)
                if musts and key not in seen:
                    seen.add(key)
                    yield key


def main():
    m, client = LIB['load'](sys.argv[1])
    st = RW.Store.get()
    if not hasattr(m.Loom, 'bound_pairs'):
        print('this agent has no store-vocabulary binding (V1 not built)')
    gain = collections.Counter()
    newly = collections.Counter()
    control = collections.defaultdict(list)
    for task, name, musts in readings():
        if task not in st.tasks:
            continue
        orders = st.tasks[task]['labels']['orders']
        labelled = {}
        for k, v in orders.items():
            lines = json.loads(k)
            if len(lines) == 1:
                labelled[lines[0][0]] = v.get('category')
        correct = [i for i, c in labelled.items() if c == 'correct' and (st.catalogue.get(i) or {}).get('detail')]
        if not correct:
            continue
        aisle = st.catalogue[correct[0]]['detail'].get('aisle_name') or ''
        records = [e['detail'] for e in st.catalogue.values() if (e.get('detail') or {}).get('aisle_name') == aisle and e['detail'].get('id')]
        listings = []
        for r in records:
            listing = LIB['listing'](r['id'], aisle, r.get('price') or 0, r.get('facts') or {})
            listing['title'] = r.get('name') or listing['title']
            listings.append(listing)
        ep, _ = LIB['episode'](m, client, listings, [(name, aisle, 1, list(musts))], budget=10 ** 9)
        bind = getattr(ep, 'bound_pairs', None)

        def proven(ident, need, binding):
            if bind is not None and not binding:
                ep.bound_pairs = lambda *a: []
            try:
                return ep.need_holds(ident, need, True)
            finally:
                if bind is not None:
                    ep.__dict__.pop('bound_pairs', None)
        for need in musts:
            plain = any(proven(i, need, False) for i in correct)
            bound = any(proven(i, need, True) for i in correct)
            gain['proven without binding' if plain else 'proven only with binding' if bound else 'unproven']  += 1
            if bound and not plain:
                newly[need] += 1
        for ident, category in labelled.items():
            if category == 'correct' or ident not in ep.full:
                continue
            before = all(proven(ident, need, False) for need in musts)
            after = all(proven(ident, need, True) for need in musts)
            if after and not before:
                control[category].append((task, ident, musts))
    print('requirements read (unique readings):', dict(gain))
    for need, n in newly.most_common(12):
        print('   newly proven:', need, n)
    for category in ('request_not_met', 'needs_not_found', 'not_the_best_option'):
        rows = control.get(category) or []
        print(f'{category}: {len(rows)} listing(s) newly proven for every requirement through a binding')
        for task, ident, musts in rows[:6]:
            print('   ', task, ident, list(musts)[:4])
    synthetic = synthetic_cases(m, client)
    print('passed' if not control.get('request_not_met') and all(synthetic) else 'FAILED')


def synthetic_cases(m, client):
    L = LIB['listing']
    out = []
    for name, listings, need, line, want in (
            ('"trim: blue" where "colour" and "trim colour" both hold blue: unbound',
             [L('p-t1', 'Shirts', 10, {'colour': 'blue', 'trim colour': 'white'}), L('p-t2', 'Shirts', 12, {'colour': 'red', 'trim colour': 'blue'})], 'trim: blue', 'p-t1', False),
            ('"color: black" where only "strap color" holds black: unbound',
             [L('p-b1', 'Backpacks', 40, {'strap color': 'black', 'material': 'leather'})], 'color: black', 'p-b1', False),
            ('"frame: rimless" where "frame type" holds it: bound',
             [L('p-g1', 'Eyeglasses', 30, {'frame type': 'rimless', 'lens': 'clear'}), L('p-g2', 'Eyeglasses', 35, {'frame type': 'full rim', 'lens': 'tinted'})], 'frame: rimless', 'p-g1', True),
            ('"fastening: slip-on" where only "closure" holds it: bound',
             [L('p-f1', 'Boots', 50, {'closure': 'slip-on', 'material': 'rubber'}), L('p-f2', 'Boots', 55, {'closure': 'lace-up', 'material': 'leather'})], 'fastening: slip-on', 'p-f1', True),
            ('"fabric: polyester" where the aisle also has a "fabric" key: unbound for a listing without it',
             [L('p-s1', 'Shirts', 20, {'material': 'polyester'}), L('p-s2', 'Shirts', 22, {'fabric': 'cotton', 'material': 'cotton'})], 'fabric: polyester', 'p-s1', False)):
        ep, _ = LIB['episode'](m, client, listings, [('thing', listings[0]['category'], 1, [need])], budget=10 ** 9)
        got = ep.need_holds(line, need, True)
        ok = got == want
        out.append(ok)
        print('ok ' if ok else 'BAD', name, '| proven' if got else '| not proven')
    return out


if __name__ == '__main__':
    main()
