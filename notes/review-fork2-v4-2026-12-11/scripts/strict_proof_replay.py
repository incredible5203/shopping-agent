"""Exact replay of v4's strict proof on the request readings fork_2 actually produced.

For every requirement in the recorded readings (events 'brief', items' 'musts') of fork_2's replica runs, the
listings the replica labels correct for that task are loaded from the catalogue into an episode of the agent under
test, with the item as the reading wrote it, and the agent's own `need_holds(ident, need, strict=True)` is asked
whether any correct listing proves the requirement. This is the proof that v3's E' and v4's D1 (pick swap), D2
(order a proven basket instead of declining) and D3 (swap in a proven listing after a search) rely on.
Usage: python3 -I strict_proof_replay.py AGENT_PATH FORK2_DIR"""
import collections, glob, json, os, runpy, sys
sys.path.insert(0, os.path.join(sys.argv[2], '..', '..', 'tests'))
import r20_replica_world as RW
st = RW.Store.get()
lib = runpy.run_path(os.path.join(sys.argv[2], 'checks', 'finish.py'), run_name='lib')
m, client = lib['load'](sys.argv[1])
cache = {}
def proves(task, item_name, shelf, must):
    key = (task, item_name, shelf, must)
    if key in cache: return cache[key]
    correct = [json.loads(k)[0][0] for k, v in st.tasks[task]['labels']['orders'].items() if v.get('category') == 'correct']
    records = [(st.catalogue.get(i) or {}).get('detail') for i in correct]
    records = [r for r in records if r and r.get('id')]
    if not records:
        cache[key] = None; return None
    listings = [lib['listing'](r['id'], r.get('aisle_name') or shelf, r.get('price') or 0, r.get('facts') or {}) for r in records]
    for l, r in zip(listings, records):
        l['title'] = r.get('name') or l.get('title')
    ep, store = lib['episode'](m, client, listings, [(item_name, shelf or (records[0].get('aisle_name') or ''), 1, [must])], budget=10 ** 9)
    try:
        cache[key] = any(ep.need_holds(r['id'], must, strict=True) for r in records)
    except Exception as exc:
        cache[key] = f'error {type(exc).__name__}'
    return cache[key]
out = collections.Counter(); unproven = collections.defaultdict(collections.Counter)
for d in sorted(glob.glob(os.path.join(sys.argv[2], 'eval', 'run*-replica'))):
    plan = json.load(open(os.path.join(d, 'plan.json')))
    slots = {s for s, (p, _) in plan['artifacts'].items() if 'fork_2' in p and 'control' not in p}
    for f in glob.glob(os.path.join(d, 'events', '*.json')):
        slot, task = os.path.basename(f)[:-5].split('-', 1)
        if slot not in slots or task not in st.tasks: continue
        brief = next((e for e in json.load(open(f)) if e.get('kind') == 'brief'), {}).get('brief') or {}
        for item in brief.get('items') or []:
            for must in item.get('musts') or []:
                got = proves(task, item.get('name') or '', item.get('shelf') or '', must)
                if got is None: continue
                out[str(got)] += 1
                if got is not True: unproven[task][must] += 1
print('requirements read (all runs):', dict(out))
for task, c in sorted(unproven.items(), key=lambda kv: -sum(kv[1].values())):
    print(' ', task, dict(c.most_common(5)))
