"""Show dialogues/outcomes for one race-50 task across chosen agents. Usage: python3 -I show.py TASK [agents...]
Marks each final-cart product with A if it appears in any passing episode's final cart in the field (field-accepted)."""
import sys, os, pickle, re, collections, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'paired50'))
from dialog import CONFUSED, PACING, NOPREF
E = pickle.load(open(os.path.join(HERE, 'compact50.pkl'), 'rb'))
task = sys.argv[1]
agents = sys.argv[2:] or ['train', 'sasu_v8', 'Star', 'ORO8', 'WinWinWin', 'Tidewater']
G = [e for e in E if e['task'] == task]
acc = collections.Counter(p for e in G if e['passed'] for p in e['cart'])
def kind(r):
    if r is None: return '-'
    if PACING.search(r): return 'PACE'
    if CONFUSED.search(r): return 'CONF'
    if NOPREF.search(r): return 'NOPREF'
    return 'reply'
print('field-accepted products (in passing final carts):', dict(acc))
for ag in agents:
    for e in sorted([e for e in G if e['agent'] == ag], key=lambda e: e['run']):
        cart = {p + ('[A]' if p in acc else ''): q for p, q in e['cart'].items()}
        print(f"== {ag} run{e['run']} {'PASS' if e['passed'] else 'fail'} {e['cat']} {e['term']} steps={e['steps']} cart={cart}")
        for si, m, r in e['msgs']:
            print(f"   {si:3d} >> {m}\n       << [{kind(r)}] {r}")
        if os.environ.get('V'):
            for s in e['searches']: print('     S', s[0], json.dumps(s[1])[:120])
            for c in e['carts']: print('     C', c[0], c[1], c[2][:160])
            for f in e['final']: print('     F', f[0], f[1], f[2][:150], f[3][:150], f[4])
