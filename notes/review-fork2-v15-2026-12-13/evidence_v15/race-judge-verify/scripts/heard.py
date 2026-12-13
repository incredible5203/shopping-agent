"""Crude, independent held-back-heard measure (my own classifier, not the analyst's).
A reply hears property P when P is one of the properties the question listed and P's words appear in the reply,
and the reply is not a pacing / confusion / no-preference reply naming no value.
Held-back properties of a task: properties heard in >= 2 runs of any field agent on that task.
G1-4-like statistic: sum over tasks of (mean heard per run of X - mean heard per run of Y)."""
import sys, re, collections, random, math
sys.dont_write_bytecode = True
sys.path.insert(0, "/tmp/claude-1001/s/316611170844/scratchpad/v15wf/race-judge-verify/scripts")
from vload import load

QRE = re.compile(r"^(?:What|Which)\s+(.*?)\s+(?:would you like|do you want|do you prefer|would you prefer)\s+(?:for|in|on)\s+(?:the\s+|your\s+)?(.*?)\?\s*$", re.I)


def props_of(q):
    m = QRE.match(q.strip())
    if not m:
        return None
    s = m.group(1)
    parts = re.split(r",\s*|\s+or\s+|\s+and\s+", s)
    return [p.strip().lower() for p in parts if p.strip()]


def heard_in(reply, props):
    low = ' ' + re.sub(r'[^a-z0-9 ]', ' ', reply.lower()) + ' '
    got = []
    for p in sorted(props, key=len, reverse=True):
        pw = ' ' + re.sub(r'[^a-z0-9 ]', ' ', p) + ' '
        if pw.strip() and pw in low:
            got.append(p)
            low = low.replace(pw, ' ')
    return got


def run_heard(r):
    out = set()
    for s in r['steps']:
        if s['msg'] is None or not s['reply']:
            continue
        ps = props_of(str(s['msg']))
        if not ps:
            continue
        for p in heard_in(str(s['reply']), ps):
            out.add(p)
    return out


def stats(race):
    runs = load(race)
    by_task = collections.defaultdict(list)
    for r in runs:
        r['heard'] = run_heard(r)
        by_task[r['task']].append(r)
    held = {}
    for t, rs in by_task.items():
        c = collections.Counter(p for r in rs for p in r['heard'])
        held[t] = {p for p, n in c.items() if n >= 2}
    for r in runs:
        r['hb'] = len(r['heard'] & held[r['task']])
    return runs, held


def paired(runs, a, b, va=None, vb=None):
    A = collections.defaultdict(list); Bm = collections.defaultdict(list)
    for r in runs:
        if r['agent'] == a and (va is None or r['val'].startswith(va)):
            A[r['task']].append(r['hb'])
        if r['agent'] == b and (vb is None or r['val'].startswith(vb)):
            Bm[r['task']].append(r['hb'])
    ts = sorted(set(A) & set(Bm))
    d = [sum(A[t]) / len(A[t]) - sum(Bm[t]) / len(Bm[t]) for t in ts]
    return sum(d), d, ts


if __name__ == '__main__':
    race = int(sys.argv[1])
    runs, held = stats(race)
    agents = sorted({r['agent'] for r in runs})
    vals = collections.defaultdict(set)
    for r in runs:
        vals[r['agent']].add(r['val'][:6])
    print('race', race, 'tasks', len(held), 'tasks with held-back', sum(1 for t in held if held[t]), 'held-back total', sum(len(v) for v in held.values()))
    sv = sorted(vals['sasu_v8'])
    tot, d, ts = paired(runs, 'sasu_v8', 'sasu_v8', sv[0], sv[1])
    # null SD: per-task variance of a 1v1 difference estimated from sasu's two validators
    var1 = sum(x * x for x in d)  # E[(a-b)^2] summed over tasks = var of the sum under null mean 0
    print(f'sasu {sv[0]} vs {sv[1]} (1v1): {tot:+.1f}; null SD 1v1 {math.sqrt(var1):.2f}; 2v2 (all runs) {math.sqrt(var1/2):.2f}')
    tot, d, ts = paired(runs, 'train', 'sasu_v8')
    print(f'train vs sasu all runs: {tot:+.1f} (tasks {len(ts)}, lower on {sum(1 for x in d if x < 0)}, higher on {sum(1 for x in d if x > 0)})')
    shared = sorted(vals['train'] & vals['sasu_v8'])
    for v in shared:
        tot, d, ts = paired(runs, 'train', 'sasu_v8', v, v)
        print(f'train vs sasu shared {v}: {tot:+.1f}')
    tr = [r for r in runs if r['agent'] == 'train']; sa = [r for r in runs if r['agent'] == 'sasu_v8']
    print('heard totals train', sum(r['hb'] for r in tr), 'sasu', sum(r['hb'] for r in sa))
    # field agents vs sasu, all runs
    fails = 0; n = 0; rows = []
    for a in agents:
        if a in ('sasu_v8',):
            continue
        tot, d, ts = paired(runs, a, 'sasu_v8')
        if len(ts) < 80:
            continue
        n += 1; fails += abs(tot) > 3
        rows.append((a, tot))
    print('field agents vs sasu (all runs) |diff|>3:', fails, 'of', n)
    for a, tot in sorted(rows, key=lambda x: x[1]):
        print(f'   {a:22s} {tot:+.1f}')
