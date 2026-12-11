"""Decision replay for V1: binding a requirement to the store's vocabulary of its aisle (agent_v5 plan).

**The defect.** Strict proof reads only a key named exactly for the requirement's property. The reading names the
property in the shopper's or the model's words ("fabric", "frame", "dietary", "fastening"), and the store uses its own
("material", "frame type", "dietary needs", "closure"). Wesley's v4 review replayed the recorded readings: 81 of 548
requirements were proven by no correct listing, so E', D1, D2 and D3 could not act on them.

**The change.** When no read record of the aisle has a key named exactly for the property, strict proof binds the
requirement to the aisle's key whose values hold the required value **and whose name is evidence of the property**:
the key's words contain every word of the property except facet words, and its other words are facet words (type,
style, kind, need, class, family, category, feature, option). "frame" binds to "frame type", "dietary" to "dietary
needs". A value alone never binds: "yes", a colour or a material is held by many keys (Wesley's v5 review, B1).
Twin keys count as one; keys named for the item's other requirements are excluded; numeric, negated and comparative
values are never bound.

**What this replays.** Every requirement in the recorded readings (events `brief`) of fork_2's replica runs. Each is
put in an episode whose read records are the whole aisle of the task's correct listings in the replica catalogue
(every listing the agent could have read, the hardest setting for a unique binding).
- **The gain, reported:** requirements proven on a correct listing with the binding, against strict proof without it.
- **The control, judged:** for every recorded item reading, no listing of a replica order labelled
  `request_not_met` becomes proven for every requirement of the item through a binding, and on a task where declining
  is correct no listing of the aisle becomes so proven. D1 and D2 act only on a listing proven for every requirement,
  so such a listing would be ordered.
- **The vocabulary sweep, judged:** every key name of the replica catalogue, put as a requirement on every other
  aisle with that aisle's own values, and every binding it makes listed. Each binding must carry property evidence
  (the rule above); the list is printed for review.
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
        decline = (st.tasks[task]['labels'].get('decline') or {}).get('category') == 'correct'
        known = correct or [i for i in labelled if (st.catalogue.get(i) or {}).get('detail')]
        if not known:
            continue
        aisle = collections.Counter(st.catalogue[i]['detail'].get('aisle_name') or '' for i in known).most_common(1)[0][0]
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
        if decline and not correct:
            for ident in ep.full:
                if all(proven(ident, need, True) for need in musts) and not all(proven(ident, need, False) for need in musts):
                    control['decline correct'].append((task, ident, musts))
            continue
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
    for category in ('request_not_met', 'decline correct', 'needs_not_found', 'not_the_best_option'):
        rows = control.get(category) or []
        print(f'{category}: {len(rows)} listing(s) newly proven for every requirement through a binding')
        for task, ident, musts in rows[:6]:
            print('   ', task, ident, list(musts)[:4])
    synthetic = synthetic_cases(m, client)
    swept = sweep(m, client, st)
    print('passed' if not control.get('request_not_met') and not control.get('decline correct') and all(synthetic) and swept else 'FAILED')


def sweep(m, client, st):
    aisles = collections.defaultdict(list)
    for e in st.catalogue.values():
        d = e.get('detail') or {}
        if d.get('id') and d.get('facts'):
            aisles[d.get('aisle_name') or ''].append(d)
    names = collections.Counter(k for recs in aisles.values() for r in recs for k in (r.get('facts') or {}))
    vocabulary = [k for k, n in names.most_common() if n >= 5]
    facet = getattr(m, 'FACET_WORDS', frozenset())
    bindings, bad = collections.Counter(), []
    for aisle, recs in aisles.items():
        if len(recs) < 5:
            continue
        listings = [LIB['listing'](r['id'], aisle, r.get('price') or 0, r.get('facts') or {}) for r in recs]
        ep, _ = LIB['episode'](m, client, listings, [('thing', aisle, 1, [])], budget=10 ** 9)
        if not hasattr(ep, 'bound_key'):
            return True
        values = collections.defaultdict(collections.Counter)
        for r in recs:
            for k, v in (r.get('facts') or {}).items():
                if isinstance(v, str) and v.strip() and len(v.split()) <= 4:
                    values[k][v] += 1
        here = {m._spelled(k) for r in recs for k in (r.get('facts') or {})}
        for q in vocabulary:
            want = m._spelled(q)
            if want in here:
                continue
            tried = {v for k in values if want & m._spelled(k) for v, _ in values[k].most_common(3)}
            for v in sorted(tried):
                keys = ep.bound_key(recs[0]['id'], q, v)
                if keys:
                    bindings[(q, tuple(keys))] += 1
                    core = want - facet
                    if not all(core and core <= m._spelled(k) and m._spelled(k) - want <= facet for k in keys):
                        bad.append((aisle, q, v, keys))
    print(f'vocabulary sweep: {len(vocabulary)} key names over {sum(1 for r in aisles.values() if len(r) >= 5)} aisles; {len(bindings)} distinct bindings, {len(bad)} without property evidence')
    for (q, keys), n in bindings.most_common(40):
        print('   ', q, '->', list(keys), n)
    for b in bad[:10]:
        print('   BAD', b)
    return not bad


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
            ('"fastening: slip-on" where only "closure" holds it: unbound (the key\'s name is no evidence of the property)',
             [L('p-f1', 'Boots', 50, {'closure': 'slip-on', 'material': 'rubber'}), L('p-f2', 'Boots', 55, {'closure': 'lace-up', 'material': 'leather'})], 'fastening: slip-on', 'p-f1', False),
            ('"dietary: halal" where "dietary needs" holds it: bound',
             [L('p-d1', 'Jam', 15, {'dietary needs': 'halal, organic', 'flavor': 'strawberry'}), L('p-d2', 'Jam', 14, {'dietary needs': 'vegan', 'flavor': 'apricot'})], 'dietary: halal', 'p-d1', True),
            ('review B1: "halal: yes" where only "organic" holds yes: unbound',
             [L('p-j1', 'Jam', 15, {'organic': 'yes', 'dietary needs': 'vegan'}), L('p-j2', 'Jam', 14, {'organic': 'no', 'dietary needs': 'halal'})], 'halal: yes', 'p-j1', False),
            ('review B1: "lid: stainless steel" where "material" holds it: unbound',
             [L('p-c1', 'Bins', 30, {'material': 'stainless steel', 'capacity': '30 l'}), L('p-c2', 'Bins', 25, {'material': 'plastic', 'capacity': '20 l'})], 'lid: stainless steel', 'p-c1', False),
            ('review B1: "lens color: brown" where "color" holds it: unbound',
             [L('p-l1', 'Glasses', 30, {'color': 'brown', 'frame type': 'full rim'}), L('p-l2', 'Glasses', 35, {'color': 'black', 'frame type': 'rimless'})], 'lens color: brown', 'p-l1', False),
            ('review B1: "lining: fleece" where "material" holds it: unbound',
             [L('p-h1', 'Hoodies', 30, {'material': 'fleece', 'color': 'grey'}), L('p-h2', 'Hoodies', 35, {'material': 'cotton', 'color': 'black'})], 'lining: fleece', 'p-h1', False),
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
