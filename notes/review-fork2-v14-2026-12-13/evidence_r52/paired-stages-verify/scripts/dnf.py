"""P4 check: no_final_order runs, step caps, refusal just before, calls after refusal."""
import pickle, collections, sys, json
sys.dont_write_bytecode = True
runs = pickle.load(open('out/r52_all.pkl', 'rb'))
M, attrs, klist = pickle.load(open('out/r52_model.pkl', 'rb'))
term = collections.Counter((m['agent'], m['term']) for m in M if m['agent'] in ('train', 'sasu_v8', 'Curlew2'))
print('termination codes', sorted(term.items()))
maxstep = collections.defaultdict(int)
stepdist = collections.defaultdict(collections.Counter)
for m in M:
    maxstep[m['task']] = max(maxstep[m['task']], m['steps']); stepdist[m['task']][m['steps']] += 1
field_nfo = collections.Counter(m['agent'] for m in M if m['term'] == 'no_final_order')
print('no_final_order across field: total', sum(field_nfo.values()), 'agents with any', len(field_nfo), dict(field_nfo.most_common(12)))
for m in M:
    if m['agent'] in ('train', 'sasu_v8') and m['term'] != 'placed_order' and m['term'] not in ('declined', 'no_order'):
        last_ref = m['refusals'][-1] if m['refusals'] else None
        print(f"{m['agent']} {m['validator']} {m['task']} {m['family']} term={m['term']} end={m['end']} cat={m['cat']} steps={m['steps']} field-max-steps={maxstep[m['task']]} runs-at-this-step={stepdist[m['task']][m['steps']]} last_refusal_step={last_ref[0] if last_ref else None} tool={last_ref[1] if last_ref else None} refusal={str(last_ref[2])[:140] if last_ref else None}")
# sasu & train: runs with any end-time refusal (refusal on an order/decline tool)
END = ('order_item', 'pass_request', 'TaskWrapUp', 'order_end')
for a in ('train', 'sasu_v8'):
    rr = [m for m in M if m['agent'] == a and any(r[1] in END for r in m['refusals'])]
    left = [m['steps'] - [r for r in m['refusals'] if r[1] in END][0][0] for m in rr]
    print(a, 'runs with end-time refusal', len(rr), 'steps after first end refusal: min', min(left), 'count of 0', sum(x == 0 for x in left), 'no_final_order among them', sum(m['term'] == 'no_final_order' for m in rr))
print('all termination codes in field', collections.Counter(m['term'] for m in M))
# step use paired train vs sasu per task (mean over validators)
import math
d = []
for t in {m['task'] for m in M}:
    a = [m['steps'] for m in M if m['task'] == t and m['agent'] == 'train']; b = [m['steps'] for m in M if m['task'] == t and m['agent'] == 'sasu_v8']
    d.append(sum(a) / len(a) - sum(b) / len(b))
w = sum(x > 0 for x in d); l = sum(x < 0 for x in d)
print('steps/task train - sasu mean %.2f; tasks more %d fewer %d p %.4f' % (sum(d) / len(d), w, l, min(1, 2 * sum(math.comb(w + l, i) for i in range(min(w, l) + 1)) / 2 ** (w + l))))
