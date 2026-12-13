"""Pass by world (family) and by price-note presence, Curlew2 vs sasu_v8 vs train. Usage: python3 -I -B world_pass.py PKL"""
import pickle, sys, collections
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/cw/verify')
import event_probe as E
from price_notes import is_price
runs = pickle.load(open(sys.argv[1], 'rb'))
def has_price(r):
    for s in (r['body'] or {}).get('interaction') or []:
        for c in s.get('calls') or []:
            if any(is_price(n) for n in E.notes_of(c.get('observation'))): return True
    return False
def anynote(r):
    for s in (r['body'] or {}).get('interaction') or []:
        for c in s.get('calls') or []:
            if E.notes_of(c.get('observation')): return True
    return False
t = collections.defaultdict(lambda: [0, 0])
for r in runs:
    w = (r['body'] or {}).get('family') or r['family']
    hp = has_price(r)
    for key in [(w, r['agent']), (w, r['agent'], 'price' if hp else ('othernote' if anynote(r) else 'nonote'))]:
        t[key][0] += 1; t[key][1] += r['passed']
print('==', sys.argv[1])
for w in sorted({k[0] for k in t}):
    print(' ', w, ' | '.join(f"{a} {t[(w,a)][1]}/{t[(w,a)][0]}" for a in ('Curlew2', 'sasu_v8', 'train')))
    for sub in ('price', 'othernote', 'nonote'):
        row = [f"{a} {t[(w,a,sub)][1]}/{t[(w,a,sub)][0]}" for a in ('Curlew2', 'sasu_v8', 'train') if t[(w,a,sub)][0]]
        if row: print('     ', sub, ' | '.join(row))
