"""How much do agents differ in pass rate within several-item tasks (beyond the task)? Partial R2 of agent given task
for pass, and the range of agent pass rates in several-item tasks."""
import collections, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-F5')
import common as C  # noqa: E402
for race in (49, 50, 51):
    runs, by, several, held = C.prepare(race)
    rows = [{'agent': r['agent'], 'task': r['task'], 'pass': int(r['passed'])} for r in runs if several[r['task']]]
    rt = C.r2(rows, 'pass', C.FK['task']); rat = C.r2(rows, 'pass', C.FK['agent+task']); ra = C.r2(rows, 'pass', C.FK['agent'])
    per = collections.defaultdict(list)
    for x in rows:
        per[x['agent']].append(x['pass'])
    rates = sorted(sum(v) / len(v) for v in per.values())
    print(f'race {race}: several-item runs {len(rows)}; pass R2 agent {ra:.1%}, task {rt:.1%}, agent+task {rat:.1%}; '
          f'partial R2 of agent given task {(rat - rt) / (1 - rt):.1%}; agent pass rates {rates[0]:.1%}-{rates[-1]:.1%}')
