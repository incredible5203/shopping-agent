"""fork_2's own runs: how often the P-A paths that DF left in place fired. cart_rebuilt / rebuilt_buy (a refused
last checkout rebuilt from ranked_fits, proven then unproven, and bought again), decline_bought (sound_end turning a
decline call into a purchase), proven_order (the proven basket at the end). With each run's verdict.
Run: python3 -I -B pa_remnants_local.py <forks/fork_2/eval>"""
import collections, glob, json, os, sys
E = sys.argv[1]
KINDS = ('cart_rebuilt', 'rebuilt_buy', 'decline_bought', 'decline_proven_basket', 'proven_order', 'forced_buy')
count = collections.Counter()
for f in sorted(glob.glob(os.path.join(E, 'run*/events/*.json'))):
    try:
        ev = json.load(open(f))
    except Exception:
        continue
    if not isinstance(ev, list):
        continue
    run = f.split('/')[-3]
    slot, task = os.path.basename(f)[:-5].split('-', 1)
    hit = [x for x in ev if isinstance(x, dict) and x.get('kind') in KINDS]
    if not hit:
        continue
    verdict = None
    for l in open(os.path.join(E, run, 'episodes.jsonl')):
        e = json.loads(l)
        if e['task'] == task and e.get('slot', slot) == slot:
            verdict = (e.get('verdict') or {}).get('category')
    for x in hit:
        count[(x['kind'], verdict)] += 1
    if any(x['kind'] in ('cart_rebuilt', 'rebuilt_buy', 'decline_bought') for x in hit):
        print(f'{run:36s} {task[:50]:50s} {verdict!s:22s} {[(x["kind"], x.get("lines") or x.get("dropped") or "") for x in hit][:4]}')
print('counts by (kind, verdict):')
for k, v in sorted(count.items(), key=lambda kv: (kv[0][0], str(kv[0][1]))):
    print('  ', k, v)
