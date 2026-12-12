"""T4. Task personas per race (pacing pool present: >= 3 pacing-class replies in the task, regex class + the two
race-51/49 pool texts the regex misses), by shape; their held-back counts; stacked questions (2+ asked properties in
the first question, or 2+ '?') in pacing vs non-pacing tasks, by held-back properties named (0 / 1 / 2+)."""
import collections, re, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-m1-1/scripts')
import base as B
EXTRA_PACING = re.compile(r"first matter on its own|single file|single matter|one at a time|only a single matter|"
                          r"only the first question|just the one enquiry|give me just one|first matter only|first thing you want to ask", re.I)
EXTRA_CONF = re.compile(r"haven't a clue what you meant|slipped through my fingers|tangled as a bag|left me squinting|"
                        r"words a man between meetings|wanted a translator|what exactly are you asking", re.I)

def cls(kind, rep):
    if kind in ('generic other', 'unclassed', 'no preference', 'confused', 'pacing'):
        if EXTRA_PACING.search(rep):
            return 'pacing'
        if EXTRA_CONF.search(rep):
            return 'confused'
    return kind

for race in (49, 50, 51):
    runs, by, spread, vocab, held, shape, size = B.prepare(race)
    pac = collections.Counter()
    for r in runs:
        r['k2'] = [cls(k, rep) for (k, _), (_, rep) in zip(r['cls'], r['pairs'])]
        pac[r['task']] += sum(k == 'pacing' for k in r['k2'])
    persona = {t: pac[t] >= 3 for t in by}
    nt = collections.Counter((shape[t], persona[t]) for t in by)
    print(f'== race {race}: tasks by (shape, pacing persona): ' + ', '.join(f'{k[0]}/{"pacing" if k[1] else "no pacing"} {v}' for k, v in sorted(nt.items())))
    heldn = collections.defaultdict(collections.Counter)
    for t in by:
        heldn[(shape[t], persona[t])][min(len(held[t]), 3)] += 1
    for k in sorted(heldn):
        print(f'   held-back properties per task, {k[0]:7s} {"pacing" if k[1] else "no pacing":9s}: ' + ', '.join(f'{a if a < 3 else "3+"}: {b}' for a, b in sorted(heldn[k].items())))
    D = collections.defaultdict(collections.Counter)
    for r in runs:
        t = r['task']
        for (msg, rep), (kind, props), k2 in zip(r['pairs'], r['cls'], r['k2']):
            asked = B.P.asked_properties(msg)
            stacked = len(asked) >= 2 or msg.count('?') >= 2
            if not stacked:
                continue
            named = [p for p in asked if p in held[t]]
            k = ('revealed one' if kind == 'requirement' and props & set(named) else
                 'requirement (other)' if kind == 'requirement' else k2)
            D[(shape[t], persona[t], min(len(named), 2))][k] += 1
    for key in sorted(D):
        print(f'   stacked, {key[0]:7s} {"pacing" if key[1] else "no pacing":9s} held-back named {key[2] if key[2] < 2 else "2+"}: {B.dist(D[key])}')
    # race-level pacing share of stacked questions, by shape
    for sh in ('several', 'one'):
        tot = collections.Counter()
        for key, c in D.items():
            if key[0] == sh:
                tot.update(c)
        n = sum(tot.values())
        print(f'   race-level: stacked questions in {sh}-item tasks n={n}, pacing {tot["pacing"] / n:.1%}')
