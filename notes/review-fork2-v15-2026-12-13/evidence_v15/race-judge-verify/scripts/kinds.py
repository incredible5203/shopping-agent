"""Independent re-derivation of the RJ-1 kinds and G1-1/G1-2/G1-3 baselines.
property question = a message matching the template regex STD (What/Which ... would you like/prefer ...?) or a
'could you tell me which/what ...' form; non-template messages before the first cart write = gate candidates (A)."""
import sys, collections, re
sys.dont_write_bytecode = True
sys.path.insert(0, "/tmp/claude-1001/s/316611170844/scratchpad/v15wf/race-judge-verify/scripts")
from vload import load
from basic import first_cart, budgets, nmsg

STD = re.compile(r"^(What|Which) .{0,200}(would you like|do you want|do you prefer|would you prefer).{0,120}\?\s*$", re.I)


def is_q(m):
    return bool(STD.match(m.strip()))


def summary(r):
    fc = first_cart(r)
    ms = [(s['i'], str(s['msg'])) for s in r['steps'] if s['msg'] is not None]
    nq = sum(1 for i, m in ms if is_q(m))
    gate = sum(1 for i, m in ms if not is_q(m) and (fc is None or i < fc))
    post = sum(1 for i, m in ms if not is_q(m) and fc is not None and i >= fc)
    return dict(n=len(ms), nq=nq, gate=gate, post=post, fc=fc)


race = int(sys.argv[1])
runs = load(race)
B = budgets(runs)
by = collections.defaultdict(list)
for r in runs:
    if r['agent'] in ('train', 'sasu_v8'):
        r.update(summary(r))
        by[(r['task'], r['agent'])].append(r)
tasks = sorted({t for t, a in by})
tot = collections.Counter()
kinds = collections.Counter()
rows = []
for t in tasks:
    tr = by.get((t, 'train'), []); sa = by.get((t, 'sasu_v8'), [])
    for a, rs in (('train', tr), ('sasu_v8', sa)):
        for r in rs:
            tot[(a, 'nq')] += r['nq']; tot[(a, 'gate_runs')] += r['gate'] > 0; tot[(a, 'unused')] += r['n'] < B[r['world']]
            tot[(a, 'post_runs')] += r['post'] > 0
            if r['val'].startswith('5FRa6j') or r['val'].startswith('5CAQAg') and race == 51:
                pass
    smin = min((r['nq'] for r in sa), default=None)
    smax = max((r['nq'] for r in sa), default=None)
    sfull = all(r['n'] == B[r['world']] and r['post'] == 0 and r['gate'] == 0 for r in sa)
    for r in tr:
        k = None
        if r['gate'] > 0:
            k = 'A gate'
        elif r['n'] < B[r['world']]:
            if r['n'] == 0:
                k = 'Z zero-msg'
            elif sfull:
                k = 'B* unused, sasu full questions'
            else:
                k = 'S unused, source also leaves/reserves'
        elif r['post'] > 0:
            k = 'D post-cart process message'
        if k:
            kinds[k] += 1
            lost = smin is not None and r['nq'] < smin
            kinds[(k, 'fewer_q_than_every_sasu')] += lost
            rows.append(f"{k:40s} {t} {r['world'][:6]} {r['val'][:6]} n={r['n']}/{B[r['world']]} nq={r['nq']} gate={r['gate']} post={r['post']} pass={r['passed']} | sasu nq={[x['nq'] for x in sa]} n={[x['n'] for x in sa]} post={[x['post'] for x in sa]} pass={[x['passed'] for x in sa]}")
# fewer-questions-than-every-sasu (all train runs) and reverse
fewer = 0; rev = 0; fewer_tasks = set(); rev_tasks = set()
for t in tasks:
    tr = by.get((t, 'train'), []); sa = by.get((t, 'sasu_v8'), [])
    if not tr or not sa:
        continue
    for r in tr:
        if r['nq'] < min(x['nq'] for x in sa):
            fewer += 1; fewer_tasks.add(t)
    for r in sa:
        if r['nq'] < min(x['nq'] for x in tr):
            rev += 1; rev_tasks.add(t)
print('race', race, 'budgets', B)
print('totals', dict(tot))
print('train runs with fewer template questions than every sasu run:', fewer, 'tasks', len(fewer_tasks), '; reverse runs', rev, 'tasks', len(rev_tasks))
for k, v in sorted(kinds.items(), key=str):
    print('  ', k, v)
for x in rows:
    print(x)
