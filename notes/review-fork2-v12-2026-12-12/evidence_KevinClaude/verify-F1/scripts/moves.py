"""Independent move classification for R1-R3. Item named by a question: my own extractor."""
import collections, math, re, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-F1/scripts')
import prep as PR  # noqa

STOPW = {'the', 'a', 'an', 'and', 'or', 'of', 'for', 'your', 'my', 'item', 'items', 'each', 'these', 'those', 'set', 'sets',
         'pair', 'pairs', 'one', 'new', 'some', 'this', 'that', 'you', 'would', 'like', 'have'}

def norm_words(text):
    out = set()
    for w in re.findall(r"[a-z][a-z0-9']+", str(text).lower()):
        w = w.replace("'s", '')
        if w in STOPW or len(w) < 3:
            continue
        if w.endswith('ies') and len(w) > 4:
            w = w[:-3] + 'y'
        elif w.endswith(('ches', 'shes', 'sses', 'xes', 'zes')) and len(w) > 4:
            w = w[:-2]
        elif w.endswith('s') and len(w) > 3 and not w.endswith('ss'):
            w = w[:-1]
        out.add(w)
    return frozenset(out)

ITEM_END = re.compile(r"\b(?:for|on|with|about|regarding) (?:the|your|each|these|those) ([^?;:]{2,80}?)\s*(?:\?|$)", re.I)
ITEM_START = re.compile(r"^\s*(?:for|regarding|about|on|as for) (?:the|your|each) ([^,?]{2,80}?),", re.I)
ITEM_SHOULD = re.compile(r"\bshould (?:the|your) ([^?]{2,80}?) (?:have|be|come)\b", re.I)

def item_of(message):
    q = str(message).strip()
    first = q.split('?')[0] + '?'
    for rx in (ITEM_START, ITEM_SHOULD):
        m = rx.search(first)
        if m:
            return norm_words(m.group(1))
    m = ITEM_END.search(first)
    if m:
        return norm_words(m.group(1))
    return frozenset()

import os
EXACT = os.environ.get('ITEM_MATCH', 'exact') == 'exact'

def same_item(a, b):
    if not a or not b:
        return None
    return (a == b) if EXACT else bool(a & b)

def twoway_fe(rows, dkey='d', ykey='y', iters=300):
    y = [float(x[ykey]) for x in rows]
    d = [float(x[dkey]) for x in rows]
    def demean(v):
        v = list(v)
        for _ in range(iters):
            for key in ('agent', 'task'):
                s = collections.defaultdict(float); n = collections.Counter()
                for x, val in zip(rows, v):
                    s[x[key]] += val; n[x[key]] += 1
                v = [val - s[x[key]] / n[x[key]] for x, val in zip(rows, v)]
        return v
    yt, dt = demean(y), demean(d)
    sxx = sum(a * a for a in dt)
    if sxx < 1e-12:
        return float('nan'), float('nan'), 0
    b = sum(a * c for a, c in zip(dt, yt)) / sxx
    res = [a - b * c for a, c in zip(yt, dt)]
    g = collections.defaultdict(float)
    for x, a, e in zip(rows, dt, res):
        g[x['task']] += a * e
    var = sum(v * v for v in g.values()) / (sxx * sxx)
    # number of tasks with within-task variation in d
    tv = collections.defaultdict(set)
    for x in rows:
        tv[x['task']].add(x[dkey])
    return b, math.sqrt(var), sum(1 for v in tv.values() if len(v) > 1)

def within_task(rows, dkey='d', ykey='y'):
    """Task-stratified (inverse-variance-free) mean difference: weight n1*n0/(n1+n0)."""
    st = collections.defaultdict(lambda: [[0, 0.0], [0, 0.0]])
    for x in rows:
        c = st[x['task']][int(x[dkey])]
        c[0] += 1; c[1] += x[ykey]
    num = den = 0.0; k = 0; pos = neg = 0
    for (n0, s0), (n1, s1) in st.values():
        if n0 and n1:
            w = n0 * n1 / (n0 + n1); dd = s1 / n1 - s0 / n0
            num += w * dd; den += w; k += 1; pos += dd > 0; neg += dd < 0
    return (num / den if den else float('nan')), k, pos, neg
