"""Q6: how often does a listing's title state another observed value of a required key, without the required value?

For every replica task with a validated or unvalidated constraint (field, value), and every single-line labelled
order, the listing's title is read against the values the aisle's records observe under that field. A listing is
flagged when its title states another observed value of the field as a whole word and does not state the required
value. The flags are counted against the order's label. Read-only. Usage: python3 -I title_conflict_replay.py REPO_ROOT
"""
import collections, json, re, sys
sys.path.insert(0, sys.argv[1] + '/tests')
import r20_replica_world as RW
st = RW.Store.get()
by_aisle = collections.defaultdict(lambda: collections.defaultdict(set))
for e in st.catalogue.values():
    d = e.get('detail') or {}
    for k, v in (d.get('facts') or {}).items():
        if isinstance(v, str) and v.strip() and len(v.split()) <= 3:
            by_aisle[d.get('aisle_name')][re.sub('[^a-z]', '', k.lower())].add(v.strip().lower())
words = lambda s: set(re.findall('[a-z]+', s.lower()))
tally = collections.Counter(); rows = []
for tid, task in st.tasks.items():
    cons = (task['labels'].get('rules') or {}).get('constraints') or []
    for k, v in task['labels']['orders'].items():
        lines = json.loads(k)
        if len(lines) != 1:
            continue
        det = (st.catalogue.get(lines[0][0]) or {}).get('detail') or {}
        title = words(det.get('name') or '')
        for c in cons:
            if not isinstance(c.get('value'), str):
                continue
            want = c['value'].lower()
            observed = by_aisle[det.get('aisle_name')].get(re.sub('[^a-z]', '', c['field'].lower()), set())
            others = [o for o in observed if o != want and words(o) and words(o) <= title and not words(o) <= words(want)]
            flagged = bool(others) and not words(want) <= title
            tally[(v.get('category'), flagged)] += 1
            if flagged:
                rows.append((tid, lines[0][0], v.get('category'), c['field'], want, others[:3], (det.get('name') or '')[:70]))
for key, n in sorted(tally.items(), key=str):
    print(key, n)
for r in rows[:30]:
    print('  ', r)
