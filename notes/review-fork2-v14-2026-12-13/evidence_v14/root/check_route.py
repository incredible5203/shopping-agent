"""Per smoke run: episodes whose heavy (Sonnet) call before the cart check was skipped by the spend guard, whose cart
check problems were overruled by code (check_overruled), and whose question plan went to the light model (plan_light)."""
import json, glob, collections, sys
base = '/work/_tensor/oro/private/oro/forks/fork_2/eval/'
for r in sys.argv[1:]:
    c = collections.Counter()
    for f in sorted(glob.glob(base + r + '/events/*.json')):
        ev = json.load(open(f)); kinds = [e.get('kind') for e in ev]
        c['episodes'] += 1; c['with check'] += 'check' in kinds
        c['heavy check skipped'] += any(e.get('kind') == 'spend_skip' and 'sonnet' in str(e.get('model')) and i + 1 < len(ev) and ev[i + 1].get('kind') == 'check' for i, e in enumerate(ev))
        c['check_overruled'] += 'check_overruled' in kinds; c['plan_light'] += 'plan_light' in kinds
    print(r, dict(c))
