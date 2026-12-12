# INFERRED: would v12's heavy_plan_fits (agent_v12.py:2124-2130, called at 8110) send the race plans to Haiku?
# cost + guess + left*STEP_ROOM <= spend_hard (SPEND_CEILING 0.0377, agent_v12.py:29, 1690);
# guess = (chars*IN_PRIOR[HEAVY] + OUT_PRIOR[HEAVY]) * GUESS_MARGIN (agent_v12.py:2118-2122, 31-35) when no Sonnet call
# came before (brief and loop are Haiku, agent_v12.py:1791-1792); v0 used chars*HEAVY_CHAR*GUESS_MARGIN (agent_v0.py:1902-1906).
# chars = PLAN (3362) + request (practice-world 556/870/1159) + item lines + key listing replayed through v12's own
# absorb/key_table (replay/reads_at_plan.json) + headers; left = the task's field max step count - step of first message.
import sys, json, collections
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/lane-inputs/tools')
import core
d = json.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/lane-inputs/replay/reads_at_plan.json'))
HARD, STEP_ROOM = 0.0377, 0.00015
for race, tag in (('r50', 'train50'), ('r51', 'train51'), ('r50', 'sasu50'), ('r51', 'sasu51')):
    runs = core.load(race); task, _ = core.prepare(runs)
    tmax = {t: max(r['steps'] or 0 for r in info['runs']) for t, info in task.items()}
    nitems = {}
    for t, info in task.items():
        sizes = collections.Counter(len(r['order']) for r in info['runs'] if r['placed'] and r['order'])
        nitems[t] = sizes.most_common(1)[0][0] if sizes else 1
    for shape in ('one', 'several'):
        rows = [r for r in d[tag] if task[r['task']]['several'] == (shape == 'several')]
        for formula in ('v0', 'v12'):
            res = collections.Counter()
            for r in rows:
                left = max(0, tmax[r['task']] - r['step'])
                for req in (556, 870, 1159):
                    for cost in (0.002, 0.004):
                        chars = 3362 + 40 + req + 90 * nitems[r['task']] + r['listing_chars'] + 30 * max(1, r['labels'])
                        guess = chars * 1.8e-6 * 1.25 if formula == 'v0' else (chars * 1e-6 + 0.012) * 1.25
                        res[(req, cost)] += cost + guess + left * STEP_ROOM > HARD
            n = max(1, len(rows))
            lo, hi = min(res.values()) / n, max(res.values()) / n
            print(f'{tag:8s} {shape:8s} runs {len(rows):3d}  {formula:3s} guess: Haiku plan predicted in {lo:4.0%}-{hi:4.0%} of runs')
