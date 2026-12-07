"""S0 - overlap scan of the held-out corpus against tests/, notes/ and the 30 public goals.
Usage: python3 s0_overlap.py  (prints the report; saved as s0_overlap_first.txt / s0_overlap_final.txt)
Every held-out sentence (rendered with its numbers) and every 5-word shingle of it is grepped (fixed-string,
case-insensitive) through all text files. Public-template sentences are listed separately (they are the control)."""
import os, re, subprocess, sys, json, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import corpus as C
ROOT = '/work/_tensor/oro/private/oro'
PROBLEMS = ROOT + '/notes/submissions/primary-v19-4520891/zero-score-analysis/raw/win/problems.json'

def held_sentences():
    out = []
    for gid, g in C.GOALS.items():
        si, mi, di, ki = g['hb']
        n, m = g['steps'], g['msgs']
        out.append((gid, 'step', C.HELD['step'][si].format(n=n, w=C.WORDS.get(n, n))))
        out.append((gid, 'msgs', C.HELD['msgs'][mi].format(w=C.WORDS.get(m, m), x=C.TIMES.get(m, m))))
        out.append((gid, 'decline', C.HELD['decline'][di]))
        out.append((gid, 'stock', C.HELD['stock'][ki % len(C.HELD['stock'])]))
        out.append((gid, 'item', g['item']))
        out.append((gid, 'budget', g['held_budget'][0]))
        for k in ('held_obj', 'excl_held', 'pareto', 'hint'):
            if g.get(k):
                out.append((gid, k, g[k]))
        for f in g['filler']:
            out.append((gid, 'filler', f))
    for k, v in C.REPLIES.items():
        for r in v:
            out.append(('reply', k, r))
    for k, v in C.COMPLETE.items():
        out.append(('complete', k, v))
    if hasattr(C, 'EXTRA_STEP'):   # added after p2 for p3/p4 (final scan only)
        for x in C.EXTRA_STEP:
            out.append(('extra', 'step', x))
        for x, _ in C.EXTRA_MSGS:
            out.append(('extra', 'msgs', x))
        for x in C.EXTRA_DECLINE + C.EXTRA_STOCK:
            out.append(('extra', 'decl/stock', x))
        for x in C.EXTRA_BUDGET:
            out.append(('extra', 'budget', x[0]))
        for x in C.EXTRA_MONEY_REPLIES:
            out.append(('extra', 'money-reply', x))
        for x in ['6 mm, my knees complain otherwise.', 'Needs to be the 6 mm one.', 'It needs to be 6 mm.', '6 mm, please.',
                  'The 6 mm one.', 'Six millimetres.', '6 mm thickness.']:
            out.append(('extra', 'r4-reply', x))
    seen, uniq = set(), []
    for row in out:
        if row[2] not in seen:
            seen.add(row[2]); uniq.append(row)
    return uniq

def norm(s):
    return re.sub(r'\s+', ' ', s.casefold()).strip()

def shingles(s, k=5):
    w = re.findall(r"[\w'$,.-]+", s.casefold())
    w = [x.strip('.,') for x in w]
    return [' '.join(w[i:i + k]) for i in range(len(w) - k + 1)] if len(w) >= k else []

rows = held_sentences()
pats = {}
for gid, role, s in rows:
    pats.setdefault(norm(s).rstrip('.'), []).append(('S', gid, role, s))
    for sh in shingles(s):
        pats.setdefault(sh, []).append(('5g', gid, role, s))
tmp = __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), '.s0_patterns.txt')
with open(tmp, 'w') as f:
    f.write('\n'.join(pats) + '\n')
hits = collections.defaultdict(set)
for target in (ROOT + '/tests', ROOT + '/notes'):
    p = subprocess.run(['grep', '-rFIoi', '-f', tmp, target], capture_output=True, text=True)
    for ln in p.stdout.splitlines():
        path, _, m = ln.partition(':')
        hits[norm(m)].add(path.replace(ROOT + '/', ''))
goals = [norm(t['goal_text']) for t in json.load(open(PROBLEMS))['response']['qualifying_tasks']]
for pat in pats:
    for i, gt in enumerate(goals):
        if pat in gt:
            hits[pat].add(f'problems.json#goal{i}')
os.remove(tmp)
print(f'S0 overlap scan | {len(rows)} held-out sentences, {len(pats)} patterns (sentences + 5-word shingles) | targets: tests/, notes/ (all text files), 30 public goals')
nS = sum(1 for p, v in pats.items() if any(x[0] == 'S' for x in v))
bad_s = [p for p, v in pats.items() if any(x[0] == 'S' for x in v) and hits.get(p)]
bad_g = [p for p, v in pats.items() if all(x[0] == '5g' for x in v) and hits.get(p)]
print(f'whole-sentence hits: {len(bad_s)}/{nS}')
for p in bad_s:
    print('  S  ', repr(p), '->', sorted(hits[p])[:6], f'(+{max(0, len(hits[p]) - 6)})')
print(f'5-word shingle hits: {len(bad_g)}/{len(pats) - nS}')
for p in bad_g:
    srcs = sorted(hits[p])
    print('  5g ', repr(p), 'from', [x[1] + '/' + x[2] for x in pats[p]][:2], '->', srcs[:4], f'(+{max(0, len(srcs) - 4)})')
print('\nheld-out sentences scanned:')
for gid, role, s in rows:
    print(f'  {gid:26s} {role:12s} {s}')
