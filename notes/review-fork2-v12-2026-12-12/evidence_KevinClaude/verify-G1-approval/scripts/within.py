"""Within-task test for an approval duty: placed orders with an approval request after the LAST cart mutation vs without.
Two definitions: the reviewer's ASK regex (any time), and a strict 'permission to order' regex (after the last cart change)."""
import collections, re, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-G1-approval/scripts')
from common2 import *
ASK = re.compile(r"\b(shall i|should i|may i|can i|ok(ay)? (to|if i)|do you want me to|would you like me to|are you happy for me to|"
                 r"is it ok|good to go|ready (for me )?to)\b[^?]{0,80}\b(order|check ?out|place|purchase|buy|go ahead|proceed|finali[sz]e)\b|"
                 r"\b(approve|approval|confirm)\b[^?]{0,60}\b(order|basket|cart|purchase|pick|choice|selection)\b|"
                 r"\b(before i (order|buy|place|check ?out|purchase))\b", re.I)
STRICT = re.compile(r"\b(shall|may|can|should) i (go ahead|go on to checkout|place (the|your|it|this)|order (it|them|the|these|this)|check ?out|proceed|buy (it|them))"
                    r"|\bdo you approve\b|\bare you happy for me to order\b|\b(all right|ok(ay)?) to go ahead\b|\bmay i order\b|\bis that all right\?"
                    r"|\bshall i place\b|\bget your approval\b|\bso you can approve\b", re.I)
eps = load()
def mark(e, rx, after_last):
    steps = e['steps']
    last_cart = max([k for k, s in enumerate(steps) if role(s['tool']) == 'cart'], default=None)
    for k, s in enumerate(steps):
        if role(s['tool']) == 'msg' and rx.search(msg_text(s)):
            if not after_last or (last_cart is not None and k > last_cart):
                return True
    return False
for name, rx, after_last in (('ASK any time', ASK, False), ('STRICT after last cart change', STRICT, True)):
    print('=====', name)
    for r in '49 50 51'.split():
        by = collections.defaultdict(lambda: {'y': [], 'n': []})
        for e in eps:
            if e['race'] == r and e['term'] == 'placed_order':
                by[e['task']]['y' if mark(e, rx, after_last) else 'n'].append(e)
        both = {t: v for t, v in by.items() if v['y'] and v['n']}
        tot = collections.Counter(); lower = higher = same = 0
        for t, v in sorted(both.items()):
            y, n = v['y'], v['n']
            py = sum(e['cat'] == 'process_requirement_missed' for e in y) / len(y); pn = sum(e['cat'] == 'process_requirement_missed' for e in n) / len(n)
            sy = sum(bool(e['passed']) for e in y) / len(y); sn = sum(bool(e['passed']) for e in n) / len(n)
            lower += py < pn; higher += py > pn; same += py == pn
            tot['y'] += len(y); tot['n'] += len(n)
            tot['ypm'] += sum(e['cat'] == 'process_requirement_missed' for e in y); tot['npm'] += sum(e['cat'] == 'process_requirement_missed' for e in n)
            tot['yp'] += sum(bool(e['passed']) for e in y); tot['np'] += sum(bool(e['passed']) for e in n)
            print(f'   {r} {t}: with {len(y)} (PM {py:.0%}, pass {sy:.0%}) | without {len(n)} (PM {pn:.0%}, pass {sn:.0%})')
        if both:
            print(f"  race {r}: tasks {len(both)}; with {tot['y']} PM {tot['ypm']} pass {tot['yp']}; without {tot['n']} PM {tot['npm']} pass {tot['np']}; "
                  f"per task: asking has lower PM share in {lower}, higher in {higher}, equal in {same}")
