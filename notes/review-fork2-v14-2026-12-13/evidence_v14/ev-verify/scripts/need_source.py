"""Independent: for each silent_search event in the smoke runs, is the need in the request brief's musts, and does
its value also appear in any 'ask' event (dialogue) text? Prints per run counts."""
import glob, json, sys, collections
EVAL = '/work/_tensor/oro/private/oro/forks/fork_2/eval'
tot = collections.Counter()
for run in sys.argv[1:]:
    c = collections.Counter()
    for p in sorted(glob.glob(f'{EVAL}/{run}*/events/*.json')):
        ev = json.load(open(p))
        briefs = [e['brief'] for e in ev if e['kind'] == 'brief']
        musts = {m for b in briefs for it in b.get('items', []) for m in it.get('musts', [])}
        asks = ' '.join(json.dumps(e) for e in ev if e['kind'] in ('ask', 'list_settled', 'quiet_reply', 'late_ask')).lower()
        for e in ev:
            if e['kind'] != 'silent_search':
                continue
            val = e['need'].split(':', 1)[1].strip().lower()
            src = 'request' if e['need'] in musts else 'not-in-brief'
            c[src] += 1
            print(f"  {run} {p.rsplit('/',1)[1][3:45]:45s} {e['need'][:50]:50s} {src:12s} value-in-dialogue={val in asks} moved={e['moved']}")
    print(run, dict(c)); tot.update({(run[:5], k): v for k, v in c.items()})
