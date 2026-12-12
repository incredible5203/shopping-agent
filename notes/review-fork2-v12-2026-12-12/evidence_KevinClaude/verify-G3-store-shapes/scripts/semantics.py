"""Infer each cart tool's semantics: compare the requested lines with the echo and with the next cart view."""
import collections, pickle, json, re, sys
eps = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-G3-store-shapes/out/eps2.pkl', 'rb'))
PID = re.compile(r'^p-[0-9a-f]{12}$')

def req_lines(tool, args):
    """list of (pid, qty, op)"""
    a = args or {}
    out = []
    for k, v in a.items():
        if isinstance(v, list):
            for x in v:
                if isinstance(x, dict):
                    pid = next((y for y in x.values() if isinstance(y, str) and PID.match(y)), None)
                    q = next((y for kk, y in x.items() if isinstance(y, (int, float)) and not isinstance(y, bool)), None)
                    out.append((pid, q, None))
    if not out:
        pid = next((y for y in a.values() if isinstance(y, str) and PID.match(y)), None)
        q = next((y for kk, y in a.items() if isinstance(y, (int, float)) and not isinstance(y, bool)), None)
        op = next((y for kk, y in a.items() if isinstance(y, str) and not PID.match(y)), None)
        if pid:
            out.append((pid, q, op))
    return out

def lines_of(obs):
    """pid -> qty from an echo or a cart view; None when the observation carries no lines"""
    if not isinstance(obs, dict):
        return None
    for k, v in obs.items():
        if isinstance(v, list) and (not v or isinstance(v[0], dict)):
            d = {}
            for x in v:
                pid = next((y for y in x.values() if isinstance(y, str) and PID.match(y)), None)
                q = next((y for kk, y in x.items() if isinstance(y, int) and not isinstance(y, bool) and re.search(r'amount|count|number|qty|pieces|total', kk) and not re.search(r'price|charge|cost|fee', kk)), None)
                if pid: d[pid] = q
            return d
    pid = next((y for y in obs.values() if isinstance(y, str) and PID.match(y)), None)
    q = next((y for kk, y in obs.items() if isinstance(y, int) and not isinstance(y, bool)), None)
    if pid is not None and q is not None:
        return {'__single__': (pid, q)}
    return None

stats = collections.defaultdict(collections.Counter)
ex = collections.defaultdict(list)
for e in eps:
    if e.get('missing'): continue
    steps = e['steps']
    for k, s in enumerate(steps):
        if s['role'] != 'cart': continue
        if s.get('err') or (isinstance(s['obs'], dict) and any(kk in s['obs'] for kk in ('error', 'call_failure', 'issue_text', 'problem_text', 'trouble', 'oops'))):
            stats[(e['race'], s['tool'])]['error_obs'] += 1
            continue
        req = req_lines(s['tool'], s['args'])
        echo = lines_of(s['obs'])
        st = stats[(e['race'], s['tool'])]
        st['calls'] += 1
        ops = collections.Counter(op for _, _, op in req)
        for op, n in ops.items():
            st['op=' + str(op)] += n
        if echo is not None and '__single__' not in echo:
            reqd = {p: q for p, q, _ in req if p and q}
            if set(reqd) == set(echo) and all(echo[p] == reqd[p] for p in reqd):
                st['echo_equals_request_set'] += 1
            else:
                st['echo_differs'] += 1
                if len(ex[(e['race'], s['tool'])]) < 3:
                    ex[(e['race'], s['tool'])].append((e['group'], e['task'], json.dumps(s['args'])[:200], json.dumps(s['obs'])[:200]))
        elif echo is not None:
            pid, q = echo['__single__']
            st['single_echo'] += 1
        # next cart view with no mutation between
        nxt = None
        for t in steps[k + 1:]:
            if t['role'] == 'cart' or t['role'] == 'buy':
                break
            if t['role'] == 'cartview':
                nxt = t; break
        if nxt is not None:
            view = lines_of(nxt['obs'])
            if view is not None and '__single__' not in view:
                reqd = {p: q for p, q, _ in req if p and q}
                if set(reqd) == set(view) and all(view[p] == reqd[p] for p in reqd):
                    st['view_equals_request_set'] += 1
                elif all(view.get(p) == q for p, q in reqd.items()):
                    st['view_superset_request'] += 1
                else:
                    st['view_other'] += 1
                    if len(ex[('view', e['race'], s['tool'])]) < 4:
                        ex[('view', e['race'], s['tool'])].append((e['group'], e['task'], json.dumps(s['args'])[:200], json.dumps(nxt['obs'])[:260]))
for k, v in sorted(stats.items()):
    print(k, dict(v))
for k, v in ex.items():
    print('==', k)
    for x in v:
        print('    ', x)
