import sys, collections
sys.dont_write_bytecode = True
sys.path.insert(0, "/tmp/claude-1001/s/316611170844/scratchpad/v15wf/race-judge-verify/scripts")
from vload import load
from basic import CART
import re
STD = re.compile(r"^(What|Which) .{0,200}(would you like|do you want|do you prefer|would you prefer).{0,120}\?\s*$", re.I)
def is_q(m):
    return bool(STD.match(m.strip()))
runs = load(52)
for label, cart in (('full table', CART), ('hold_item unread', CART - {'hold_item'})):
    for a in ('train', 'sasu_v8'):
        n = 0; msgs = 0
        for r in runs:
            if r['agent'] != a: continue
            fc = next((s['i'] for s in r['steps'] if any(c[0] in cart for c in s['calls'])), None)
            k = sum(1 for s in r['steps'] if s['msg'] is not None and not is_q(str(s['msg'])) and (fc is None or s['i'] < fc))
            n += k > 0; msgs += k
        print(label, a, 'runs with non-template msgs before first cart write', n, 'msgs', msgs)
