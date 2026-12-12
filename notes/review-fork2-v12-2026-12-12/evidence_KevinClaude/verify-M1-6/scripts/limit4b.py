import pickle, collections, re
C = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-6/cache'
eps = pickle.load(open(f'{C}/eps49.pkl', 'rb'))
fam = 'w-0e005e1ce82b'
ACKS = set()
fourth = collections.Counter()
for e in eps:
    rep = [m for m in e['msgs'] if m[2]]
    if e['family'] == fam and len(rep) >= 4:
        ACKS.add(rep[3][2])
print('ack templates', len(ACKS))
pos = collections.defaultdict(collections.Counter)
q4 = collections.Counter()
ex = []
for e in eps:
    if e['family'] != fam:
        continue
    rep = [m for m in e['msgs'] if m[2]]
    for i, m in enumerate(rep):
        isack = m[2] in ACKS
        isq = '?' in (m[1] or '')
        pos[i + 1][(('ack' if isack else 'other'), ('question' if isq else 'statement'))] += 1
    if len(rep) >= 4 and len(ex) < 12:
        ex.append((e['agent'], e['task'], [ (m[1][:140], m[2][:80]) for m in rep]))
for p in sorted(pos):
    print('position', p, dict(pos[p]))
for a in ex[:8]:
    print('---', a[0], a[1])
    for m in a[2]:
        print('    A:', m[0]); print('    S:', m[1])
# other worlds: any ack-template replies?
for e in eps:
    pass
oth = collections.Counter()
for e in eps:
    if e['family'] == fam: continue
    for m in e['msgs']:
        if m[2] in ACKS:
            oth[e['family']] += 1
print('ack templates seen in other worlds:', dict(oth))
