"""Independent recount: a refused checkout (observation carries 'refusal') immediately followed by another checkout call.

Reports per race and group (train/sasu/field) and validator; lists train and sasu cases with the outcome.
"""
import collections, json, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-outage-endpath/scripts')
from load import *

BUY = {'49': {'BuySelection', 'CheckoutNow', 'orderNow'},
       '50': {'finalize_order', 'finalizeNow', 'finalizeOrder'},
       '51': {'buy', 'buyItem', 'OrderItem'}}


def notes_of(o):
    """Strings attached to a checkout observation: the 'refusal' list, or a 2-key {list-of-str, dict} wrapper."""
    out = []
    if not isinstance(o, dict):
        return out
    if isinstance(o.get('refusal'), list):
        out += [x for x in o['refusal'] if isinstance(x, str)]
    inner = o.get('observation', o) if 'refusal' in o else o
    if isinstance(inner, dict) and len(inner) == 2:
        vals = list(inner.values())
        ls = [v for v in vals if isinstance(v, list) and v and all(isinstance(x, str) for x in v)]
        ds = [v for v in vals if isinstance(v, dict)]
        if len(ls) == 1 and len(ds) == 1:
            out += ls[0]
    return out


def group(race, ver, name):
    if ver == SASU:
        return 'sasu_v8'
    if ver == TRAIN2:
        return 'train_v2'
    if ver == TRAIN1:
        return 'train_v1'
    return 'field'


def main():
    tot = collections.Counter()
    cases = []
    for race in sys.argv[1:]:
        for name, ver, val, it, b in runs(race):
            g = group(race, ver, name)
            calls = [(s['step_index'], c) for s in b.get('interaction') or [] for c in s.get('calls') or []]
            tot[(race, g, 'runs')] += 1
            for k, (i, c) in enumerate(calls):
                if c['tool_name'] not in BUY[race]:
                    continue
                o = c.get('observation')
                refused = isinstance(o, dict) and 'refusal' in o
                if not refused:
                    continue
                tot[(race, g, 'refused_checkouts')] += 1
                if k + 1 >= len(calls):
                    tot[(race, g, 'refused_last_call')] += 1
                    continue
                i2, c2 = calls[k + 1]
                if c2['tool_name'] not in BUY[race]:
                    continue
                o2 = c2.get('observation')
                refused2 = isinstance(o2, dict) and 'refusal' in o2
                final2 = (k + 1 == len(calls) - 1)
                placed_here = final2 and b.get('termination_code') == 'placed_order' and not refused2
                n2 = notes_of(o2)
                tot[(race, g, 'note_then_checkout')] += 1
                if placed_here:
                    tot[(race, g, 'placed_by_next')] += 1
                    tot[(race, g, 'placed_by_next_passed')] += bool(b.get('passed'))
                    if not n2:
                        tot[(race, g, 'placed_by_next_notefree')] += 1
                        tot[(race, g, 'placed_by_next_notefree_passed')] += bool(b.get('passed'))
                cases.append((race, g, name, (val or '')[:8], b['task_id'], i, i2, b.get('step_count'), refused2, bool(n2), placed_here,
                              b.get('passed'), b.get('failure_category'), b.get('termination_code'), notes_of(o)[:3]))
    for k in sorted(tot):
        print(k, tot[k])
    print()
    for row in cases:
        if row[1] != 'field':
            print(*row[:14], '|', [n[:70] for n in row[14]])
    json.dump([list(r) for r in cases], open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-outage-endpath/out_cases.json', 'w'))


if __name__ == '__main__':
    main()
