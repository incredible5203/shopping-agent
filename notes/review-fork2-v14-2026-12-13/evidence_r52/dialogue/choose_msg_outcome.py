"""Train runs that sent a non-property message before the first cart write (the choose-stage gate), and the
sasu_v8 runs of the same tasks: passes and held points heard. Usage: python3 -I -B choose_msg_outcome.py RAW ANN_PKL"""
import sys, collections, pickle
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/r52wf/dialogue')
import load52
from extract import cart_lines, whole_rows, QRE
raw = load52.load(sys.argv[1])
ann = pickle.load(open(sys.argv[2], 'rb'))
assert len(raw) == len(ann)
flag = {}
for r, a in zip(raw, ann):
    assert r['eid'] == a['eid']
    first_cart = None
    hit = False
    for i, s in enumerate(r['steps']):
        for cl in s['calls']:
            lines = cart_lines(cl['obs']); rows = whole_rows(cl['args'])
            if first_cart is None and ((lines is not None and any(q > 0 for _, q in lines)) or (rows and isinstance(cl['obs'], dict) and any(v is True for v in cl['obs'].values()))):
                first_cart = i
        if s['shopper'] and (first_cart is None or i < first_cart):
            t = ' '.join(str(v) for cl in s['calls'] for v in (cl['args'] or {}).values() if isinstance(v, str))
            if not QRE.search(t.split('?')[0].lower()):
                hit = True
    flag[a['eid']] = hit
by = collections.defaultdict(list)
for a in ann: by[a['task']].append(a)
c = collections.Counter()
for t, g in by.items():
    T = [x for x in g if x['agent'] == 'train' and flag[x['eid']]]
    S = [x for x in g if x['agent'] == 'sasu_v8']
    if not T or not S: continue
    c['tasks'] += 1; c['train runs with a choose-stage message'] += len(T)
    c['their passes'] += sum(x['passed'] for x in T)
    c['sasu passes (per-run mean x same count)'] += len(T) * sum(x['passed'] for x in S) / len(S)
    c['their held heard'] += sum(len(x['held2'] & x['heard2']) for x in T)
    c['sasu held heard (scaled)'] += len(T) * sum(len(x['held2'] & x['heard2']) for x in S) / len(S)
    c['sasu runs with a choose-stage message'] += sum(flag[x['eid']] for x in S)
print({k: round(v, 2) for k, v in c.items()})
