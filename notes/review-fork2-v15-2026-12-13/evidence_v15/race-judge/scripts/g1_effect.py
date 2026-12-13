"""Expected effect of G1 on race 51 / 52 if it had run in train's place, from the public dialogues.

For every train run, the slot G1 frees:
  certain  (A) a choose-gate message before the first cart write: the slot becomes an interview question;
  possible (B*) the run left a message unused, sent >= 1 message, sent no post-cart process message, and both sasu_v8
           runs of the task used every slot for interview questions (no sign of an order-stage reserve in the source).
           The reserve was then fork-only: choose/end-stage (G1 frees it) or an order-stage step only the fork read
           (G1 keeps it). Reported with weight 1 (upper) and 0 (lower), and 0.5 (middle).
  none     order-stage message in the last slot (D) where the source also sends one, or the source too leaves the slot
           unused on the task; zero-message runs (the interview never ran: step budget); fork-only order-stage message
           (t-fa91401549-type, D with sasu using every slot for questions) -> listed separately, G1 keeps it.
Yield of a freed slot: q = share of the task's sasu_v8 runs whose messages from slot k on heard a held-back property
the train run missed (task-specific), and as a check the world-level marginal rate r_w: among sasu_v8 and train runs
that used slot k for a property question while missing a held-back property after slot k-1, the share whose slot-k
reply heard one.
Pass gain per freed run: if the run misses exactly one held-back property, q * P(pass | all held heard, field runs of
the task, this run excluded) - (pass already, 0 if failed); if it misses >= 2, 0; if it misses none, 0.
Risk: a passing run whose choose-gate message itself heard the held-back property (t-ab4b7d1c62-type) is counted as
-(1 - q') with q' the task's sasu slot-k yield on that property (it may still be heard by the question).
Interval: bootstrap over tasks (2,000 resamples) of the summed expectations, and the min/max weights for B*.
Usage: python3 -I -B g1_effect.py PKL TAG"""
import sys, pickle, collections, os, random
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ann

runs, by, budget = ann.annotate(pickle.load(open(sys.argv[1], 'rb')))
TAG = sys.argv[2]


def heard_from(r, k):
    out = set()
    for i in range(k, r['n']):
        m = r['m'][i]
        if m['cls_c'] == 'req' and m['subj_c'] in r['held_c']:
            out.add(m['subj_c'])
    return out


def heard_before(r, k):
    out = set()
    for i in range(0, min(k, r['n'])):
        m = r['m'][i]
        if m['cls_c'] == 'req' and m['subj_c'] in r['held_c']:
            out.add(m['subj_c'])
    return out


# world-level marginal rate r_w (slot k used for a strict interview question while a held property is still missing)
rw = collections.defaultdict(lambda: [0, 0])
for r in runs:
    if r['agent'] not in ('train', 'sasu_v8'):
        continue
    for k in range(1, r['n']):
        miss = r['held_c'] - heard_before(r, k)
        if miss and ann.STRICT.match(r['m'][k]['text']):
            rw[(r['world'], k)][1] += 1
            m = r['m'][k]
            rw[(r['world'], k)][0] += bool(m['cls_c'] == 'req' and m['subj_c'] in miss)

rows = []
for t, g in sorted(by.items()):
    tr = [r for r in g if r['agent'] == 'train']
    sa = [r for r in g if r['agent'] == 'sasu_v8']
    if not tr or not sa:
        continue
    sasu_full_q = all(s['n'] == s['budget'] and all(ann.STRICT.match(m['text']) for m in s['m']) for s in sa)
    for r in tr:
        kind, k = None, None
        if r['pre_np']:
            kind, k = 'A', r['pre_np'][0]
        elif r['n'] == 0:
            kind = 'none: zero messages'
        elif r['n'] < r['budget'] and not r['post_np']:
            kind, k = ('B*', r['n']) if sasu_full_q else ('none: source also reserves', None)
        elif r['post_np'] and r['post_np'][-1] == r['budget'] - 1:
            kind = 'none: order-stage, fork-only reading' if sasu_full_q else 'none: order-stage, source too'
        elif r['n'] < r['budget']:
            kind = 'none: source also reserves' if not sasu_full_q else 'none: order-stage, fork-only reading'
        if kind is None:
            continue
        missing = r['held_c'] - r['heard_c']
        others = [x for x in g if x is not r]
        allh = [x for x in others if not (x['held_c'] - x['heard_c'])]
        p_all = sum(x['passed'] for x in allh) / len(allh) if allh else 0.0
        q = sum(bool(heard_from(s, k) & missing) for s in sa) / len(sa) if k is not None else 0.0
        r_w = (lambda a: a[0] / a[1] if a[1] else 0.0)(rw[(r['world'], k)]) if k is not None else 0.0
        gain = 0.0
        risk = 0.0
        if k is not None:
            if len(missing) == 1 and not r['passed']:
                gain = q * p_all
            if kind == 'A' and r['passed']:
                m = r['m'][k]
                if m['cls_c'] == 'req' and m['subj_c'] in r['held_c']:
                    qq = sum(bool(heard_from(s, k) & {m['subj_c']}) or (m['subj_c'] in s['heard_c']) for s in sa) / len(sa)
                    risk = -(1 - qq)
        # model of train's own freed question: re-ask the first label after a pool reply (85% hear, reask_rate.out),
        # else the world's marginal rate r_w for a slot-k question while a held property is missing
        qm = 0.0
        if k is not None and missing:
            prev = r['m'][k - 1] if k >= 1 and k - 1 < r['n'] else None
            if prev is not None and ann.STRICT.match(prev['text']) and prev['cls_c'] == 'pool' and len(prev['q_frozen']) >= 2:
                qm = 0.85 if prev['q_frozen'][0] in missing else 0.05
            else:
                qm = r_w
        gm = qm * p_all if (k is not None and len(missing) == 1 and not r['passed']) else 0.0
        if kind == 'A' and r['passed'] and k is not None:
            m = r['m'][k]
            if m['cls_c'] == 'req' and m['subj_c'] in r['held_c']:
                gm -= 0.5 * p_all
        hear_gain = (q if missing else 0.0) if k is not None else 0.0
        rows.append(dict(task=t, world=r['world'][:6], val=r['validator'], kind=kind, k=k, passed=r['passed'], missing=sorted(missing),
                         q=q, r_w=r_w, p_all=p_all, gain=gain, risk=risk, hear=hear_gain, qm=qm, gm=gm,
                         sasu_pass=sum(s['passed'] for s in sa) / len(sa)))

print(f'== {TAG}: train runs G1 could change, and the expected change')
for x in rows:
    print(f"  {x['world']} {x['task']} {x['val']} {x['kind']:38s} k={x['k']} {'PASS' if x['passed'] else 'fail'} missing={x['missing']} "
          f"q={x['q']:.2f} r_w={x['r_w']:.2f} P(pass|all heard)={x['p_all']:.2f} -> [sasu-yield] hear +{x['hear']:.2f} pass {x['gain'] + x['risk']:+.2f} [own-question model] hear +{x['qm']:.2f} pass {x['gm']:+.2f} | sasu pass {x['sasu_pass']:.2f}")
c = collections.Counter(x['kind'] for x in rows)
print('  kinds:', dict(c))
print('  world marginal slot rates r_w:', {f'{w[:6]} k={k}': f'{a}/{b}' for (w, k), (a, b) in sorted(rw.items())})


MODEL = 'sasu'


def total(rows, wB):
    if MODEL == 'sasu':
        h = sum(x['hear'] * (wB if x['kind'] == 'B*' else 1) for x in rows if x['kind'] in ('A', 'B*'))
        p = sum((x['gain'] + x['risk']) * (wB if x['kind'] == 'B*' else 1) for x in rows if x['kind'] in ('A', 'B*'))
    else:
        h = sum(x['qm'] * (wB if x['kind'] == 'B*' else 1) for x in rows if x['kind'] in ('A', 'B*'))
        p = sum(x['gm'] * (wB if x['kind'] == 'B*' else 1) for x in rows if x['kind'] in ('A', 'B*'))
    return h, p


for MODEL, wB in [(mm, ww) for mm in ('sasu', 'own') for ww in (0.0, 0.5, 1.0)]:
    h, p = total(rows, wB)
    tasks = sorted({x['task'] for x in rows})
    bt = collections.defaultdict(list)
    for x in rows:
        bt[x['task']].append(x)
    alltasks = sorted(by)
    random.seed(7)
    hs, ps = [], []
    for _ in range(2000):
        samp = [random.choice(alltasks) for _ in alltasks]
        rr = [x for tt in samp for x in bt.get(tt, [])]
        a, b = total(rr, wB)
        hs.append(a); ps.append(b)
    hs.sort(); ps.sort()
    print(f"  [{MODEL}] weight on B* = {wB}: held-back heard {h:+.2f} (bootstrap 90% {hs[100]:+.2f}..{hs[1899]:+.2f}); passes {p:+.2f} (90% {ps[100]:+.2f}..{ps[1899]:+.2f})")

# realized-outcome interval (own-question model): each freed run hears with prob qm; a run missing exactly one held-back
# property then passes with prob P(pass | all heard); the passing gate-heard run (risk) loses with prob 0.5 * P(...).
# B* runs are freed with prob wB. 20,000 draws.
random.seed(5)
for wB in (0.0, 0.5, 1.0):
    hs, ps = [], []
    for _ in range(20000):
        h = p = 0
        for x in rows:
            if x['kind'] not in ('A', 'B*'):
                continue
            if x['kind'] == 'B*' and random.random() >= wB:
                continue
            if x['missing'] and random.random() < x['qm']:
                h += 1
                if len(x['missing']) == 1 and not x['passed'] and random.random() < x['p_all']:
                    p += 1
            if x['gm'] < 0 and random.random() < 0.5 * x['p_all']:
                p -= 1
        hs.append(h); ps.append(p)
    hs.sort(); ps.sort()
    n = len(hs)
    print(f"  [realized, own model] weight on B* = {wB}: held-back heard mean {sum(hs) / n:+.2f} (90% {hs[n // 20]:+d}..{hs[-n // 20]:+d}); "
          f"passes mean {sum(ps) / n:+.2f} (90% {ps[n // 20]:+d}..{ps[-n // 20]:+d}); P(passes <= 0) {sum(1 for v in ps if v <= 0) / n:.2f}")
