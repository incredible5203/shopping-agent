# How fork_2's brief read the pick rule for the sneakers item of t-56b3551396 in every recorded run (events 'brief').
import sys
sys.dont_write_bytecode = True
import json, glob, os, collections
E = '/work/_tensor/oro/private/oro/forks/fork_2/eval'
c = collections.Counter()
for d in sorted(glob.glob(E + '/run*')):
    for f in glob.glob(d + '/events/*t-56b3551396*.json'):
        ev = json.load(open(f)); b = next((e for e in ev if isinstance(e, dict) and e.get('kind') == 'brief'), {}).get('brief') or {}
        items = b.get('items') or []
        sneak = [i for i in items if 'sneak' in str(i.get('name', '')).lower() or 'walking' in str(i.get('shelf', '')).lower()]
        multi = '+' in os.path.basename(f)
        pick = (sneak[0].get('pick') if sneak else None) or b.get('pick')
        c[('basket' if multi else 'single', pick)] += 1
print('t-56b3551396 sneakers item pick as read (basket vs single):', dict(c))
