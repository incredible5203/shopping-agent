"""Procedural message duties visible in public records: non-question messages (statements/offers) by passing runs vs
failed runs that placed a passing run's exact order. A task is flagged when >= 60% of its passing runs sent a
non-question message and the same-order failures mostly did not."""
import collections, re, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/v13plan-review/scripts')
import common as C  # noqa: E402


def nonq(m):
    return '?' not in m and len(m.strip()) > 0


for race in (49, 50, 51):
    runs, by, vocab, size, held, spread = C.prepare(race)
    passorders = {t: {r['order'] for r in g if r['passed'] and r['placed']} for t, g in by.items()}
    tot_nq = sum(any(nonq(m) for m, _ in r['pairs']) for r in runs)
    flagged = []
    for t, g in by.items():
        p = [r for r in g if r['passed']]
        f = [r for r in g if (not r['passed']) and r['placed'] and r['order'] in passorders[t]]
        if len(p) < 3:
            continue
        sp = sum(any(nonq(m) for m, _ in r['pairs']) for r in p) / len(p)
        sf = (sum(any(nonq(m) for m, _ in r['pairs']) for r in f) / len(f)) if f else None
        if sp >= 0.6 and (sf is None or sf <= 0.3):
            flagged.append((t, size[t], len(p), round(sp, 2), len(f), sf))
    print(f'race {race}: runs with any non-question message {tot_nq}/{len(runs)}; tasks flagged {len(flagged)}: {flagged[:8]}')
    pas = [r for r in runs if r['passed']]
    print(f'   passing runs with a non-question message: {sum(any(nonq(m) for m, _ in r["pairs"]) for r in pas)}/{len(pas)}')
