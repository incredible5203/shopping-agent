"""Shared preparation and estimators for the F5 verification (independent of the reviewer's scripts).

Definitions taken from the plan's evidence base (fork_2/analysis/tools):
- reply class: shopper_replies.reply_class (dialect-free reader), spread over the race;
- asked properties: race_process_probe.asked_properties;
- held-back property of a task: heard (requirement class) in >= 2 runs of the task;
- several-item task: modal size of placed non-empty orders > 1.
Own code: item extraction, event classification, all estimators.
"""
import collections, math, pickle, re, sys
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/qualifying-replica')
import race_process_probe as P  # noqa: E402
import shopper_replies as S  # noqa: E402

HERE = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-F5'
STOP = {'the', 'and', 'for', 'your', 'each', 'these', 'those', 'with', 'set', 'sets', 'pair', 'pairs', 'item', 'items',
        'one', 'new', 'some', 'you', 'would', 'like', 'have', 'need', 'want', 'what', 'which', 'should', 'prefer'}
TAIL = re.compile(r"\b(?:for|on|with) (?:the |your |each |these |those |a |an )?([^?]{2,80}?)\s*\?")
LEADF = re.compile(r"^\s*(?:for|regarding|about|on) (?:the |your |each |these |those )?([^,?]{2,60}),", re.I)
SHOULD = re.compile(r"should (?:the |your |each |these |those )([^?]{2,60}?) (?:have|be|come)", re.I)


def cwords(s):
    out = set()
    for w in re.findall(r"[a-z]+", s.lower()):
        if len(w) < 3 or w in STOP:
            continue
        if w.endswith('es') and len(w) > 5:
            w = w[:-2]
        elif w.endswith('s') and len(w) > 4:
            w = w[:-1]
        out.add(w)
    return frozenset(out)


def item_of(msg):
    q = msg.split('?')[0] + '?'
    m = LEADF.match(msg)
    if m:
        return cwords(m.group(1))
    hits = list(TAIL.finditer(q))
    if hits:
        return cwords(hits[-1].group(1))
    m = SHOULD.search(q)
    if m:
        return cwords(m.group(1))
    return frozenset()


def prepare(race):
    runs = pickle.load(open(f'{HERE}/race{race}.pkl', 'rb'))
    spread = S.reply_spread(runs)
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    vocab = {t: sorted({p for r in g for m, _ in r['pairs'] for p in P.asked_properties(m) if 2 < len(p) < 40},
                       key=len, reverse=True) for t, g in by.items()}
    several = {}
    for t, g in by.items():
        c = collections.Counter(r['nord'] for r in g if r['placed'] and r['nord'])
        several[t] = bool(c) and c.most_common(1)[0][0] > 1
    for r in runs:
        r['cls'] = []
        r['heard'] = set()
        r['asked'] = []
        for m, rep in r['pairs']:
            k, props = S.reply_class(rep, spread, vocab[r['task']])
            r['cls'].append(k)
            r['asked'].append(P.asked_properties(m))
            if k == 'requirement':
                r['heard'] |= props
    cnt = collections.defaultdict(collections.Counter)
    for r in runs:
        cnt[r['task']].update(r['heard'])
    held = {t: {p for p, n in c.items() if n >= 2} for t, c in cnt.items()}
    for t in by:
        held.setdefault(t, set())
    return runs, by, several, held


# ---------------- estimators (pure python) ----------------

def demean(rows, v, keys, tol=1e-12, maxit=2000):
    v = list(v)
    if len(keys) == 1:
        k = keys[0]
        s, n = collections.defaultdict(float), collections.Counter()
        for x, a in zip(rows, v):
            s[k(x)] += a
            n[k(x)] += 1
        return [a - s[k(x)] / n[k(x)] for x, a in zip(rows, v)]
    for it in range(maxit):
        old = v
        for k in keys:
            s, n = collections.defaultdict(float), collections.Counter()
            for x, a in zip(rows, v):
                s[k(x)] += a
                n[k(x)] += 1
            v = [a - s[k(x)] / n[k(x)] for x, a in zip(rows, v)]
        if max(abs(a - b) for a, b in zip(v, old)) < tol:
            break
    return v


def fe(rows, dkey, ykey, keys, clusters=None):
    """LPM coefficient of d on y with fixed effects `keys` (list of key functions; [] = pooled). Cluster-robust SEs for
    each clustering in `clusters` {name: key fn}, plus two-way (agent, task) CGM if both given."""
    y = [float(x[ykey]) for x in rows]
    d = [float(x[dkey]) for x in rows]
    if keys:
        yt, dt = demean(rows, y, keys), demean(rows, d, keys)
    else:
        my, md = sum(y) / len(y), sum(d) / len(d)
        yt, dt = [a - my for a in y], [a - md for a in d]
    sxx = sum(a * a for a in dt)
    if sxx < 1e-9:
        return float('nan'), {}, 0
    b = sum(a * c for a, c in zip(dt, yt)) / sxx
    e = [c - b * a for a, c in zip(dt, yt)]
    out = {}
    clusters = clusters or {}
    for name, ck in clusters.items():
        g = collections.defaultdict(float)
        for x, a, r in zip(rows, dt, e):
            g[ck(x)] += a * r
        out[name] = sum(v * v for v in g.values()) / sxx ** 2
    if 'task' in out and 'agent' in out and 'agent_task' in out:
        out['twoway'] = max(0.0, out['task'] + out['agent'] - out['agent_task'])
    # identifying variation: number of rows with nonzero demeaned d
    nid = sum(1 for a in dt if abs(a) > 1e-9)
    return b, {k: math.sqrt(v) for k, v in out.items()}, nid


def r2(rows, dkey, keys):
    d = [float(x[dkey]) for x in rows]
    m = sum(d) / len(d)
    sst = sum((a - m) ** 2 for a in d)
    res = demean(rows, d, keys)
    return 1 - sum(a * a for a in res) / sst if sst else float('nan')


def mh(rows, dkey, ykey, key):
    st = collections.defaultdict(lambda: [[0, 0], [0, 0]])
    for x in rows:
        c = st[key(x)][int(x[dkey])]
        c[0] += 1
        c[1] += x[ykey]
    num = den = 0.0
    pos = neg = zero = used = 0
    for (n0, y0), (n1, y1) in st.values():
        if not n0 or not n1:
            continue
        used += 1
        w = n0 * n1 / (n0 + n1)
        dd = y1 / n1 - y0 / n0
        num += w * dd
        den += w
        pos += dd > 0
        neg += dd < 0
        zero += dd == 0
    return (num / den if den else float('nan')), used, pos, neg, zero


CL = {'task': lambda x: x['task'], 'agent': lambda x: x['agent'], 'agent_task': lambda x: (x['agent'], x['task']),
      'run': lambda x: x['run']}
FK = {'pooled': [], 'task': [lambda x: x['task']], 'agent': [lambda x: x['agent']],
      'agent+task': [lambda x: x['agent'], lambda x: x['task']], 'agent x task': [lambda x: (x['agent'], x['task'])]}


def report(rows, dkey, ykey, label):
    lines = [f'  {label}: n={len(rows)}, treated={sum(x[dkey] for x in rows)}']
    for name, keys in FK.items():
        b, se, nid = fe(rows, dkey, ykey, keys, CL)
        ses = ', '.join(f'{k} {v:.1%}' for k, v in se.items() if k in ('task', 'agent', 'twoway', 'agent_task'))
        lines.append(f'    LPM FE={name:13s} b={b:+.1%}  SE[{ses}]  rows with variation {nid}')
    for name, key in (('task', CL['task']), ('agent', CL['agent']), ('agent x task', CL['agent_task'])):
        d, used, pos, neg, zero = mh(rows, dkey, ykey, key)
        lines.append(f'    MH within {name:12s}: {d:+.1%} over {used} strata (+{pos} -{neg} ={zero})')
    return '\n'.join(lines)
