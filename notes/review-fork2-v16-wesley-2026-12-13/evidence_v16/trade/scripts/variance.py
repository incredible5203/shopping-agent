"""Part 4: run-to-run variance of the local smokes, v10..v16 (subject-shopper replica and four-goal baskets).
Per run: episodes, correct (replica) or correct goals (baskets). Per pair of runs: tasks that flip between correct and
not correct; the same-code pairs (same artifact hash) measure model sampling alone.
Usage: python3 -I -B variance.py"""
import sys; sys.dont_write_bytecode = True
import glob, json, os, itertools, math
EV = '/work/_tensor/oro/private/oro/forks/fork_2/eval'
VERS = json.load(open('/tmp/claude-1001/s/316611170844/scratchpad/v16wf/trade/out/run_versions.json'))
rep, bas = {}, {}
for d in sorted(glob.glob(EV + '/run*')):
    run = os.path.basename(d); n = int(run[3:5])
    if n < 57 or not os.path.exists(d + '/episodes.jsonl'):
        continue
    eps = [json.loads(l) for l in open(d + '/episodes.jsonl')]
    v = VERS.get(run, {}).get('X0')
    if 'basket' in run:
        goals = {}
        for e in eps:
            for dd in (e.get('verdict') or {}).get('details') or []:
                if isinstance(dd, dict):
                    for p in dd.get('parts') or []:
                        goals[p['task']] = p['category']
            if not any(isinstance(dd, dict) and dd.get('parts') for dd in (e.get('verdict') or {}).get('details') or []):
                for t in e['task'].split('+'):
                    goals[t] = 'declined' if e.get('declines') else (e.get('verdict') or {}).get('category')
        bas[run] = (v, goals)
        c = sum(1 for x in goals.values() if x == 'correct')
        print(f'{run:36s} {v:34s} baskets {len(eps)} goals {len(goals)} correct {c} unjudged {sum(1 for x in goals.values() if x == "unjudged")}')
    else:
        res = {e['task']: (e.get('verdict') or {}).get('category') for e in eps}
        rep[run] = (v, res)
        c = sum(1 for x in res.values() if x == 'correct')
        print(f'{run:36s} {v:34s} episodes {len(res)} correct {c}')
def flips(a, b):
    common = set(a) & set(b)
    g = sorted(t for t in common if a[t] != 'correct' and b[t] == 'correct')
    l = sorted(t for t in common if a[t] == 'correct' and b[t] != 'correct')
    return len(common), g, l
print('\nreplica pairs (full 30-task runs):')
full = [r for r in rep if len(rep[r][1]) == 30]
for a, b in itertools.combinations(full, 2):
    n, g, l = flips(rep[a][1], rep[b][1])
    same = rep[a][0] == rep[b][0]
    if same or (int(b[3:5]) - int(a[3:5]) <= 6):
        print(f'  {a[:5]} -> {b[:5]} {"SAME CODE " if same else ""}common {n} gained {len(g)} lost {len(l)} | lost {l} | gained {g}')
cs = [sum(1 for x in rep[r][1].values() if x == 'correct') for r in full]
m = sum(cs) / len(cs); sd = math.sqrt(sum((x - m) ** 2 for x in cs) / (len(cs) - 1))
print(f'replica correct over {len(cs)} full runs v10-v16: {cs}; mean {m:.2f} sd {sd:.2f}')
fl = []
for a, b in zip(full, full[1:]):
    n, g, l = flips(rep[a][1], rep[b][1]); fl.append(len(g) + len(l))
print('flips between consecutive full runs:', fl)
print('\nbasket goals pairs:')
bl = list(bas)
for a, b in zip(bl, bl[1:]):
    n, g, l = flips(bas[a][1], bas[b][1])
    print(f'  {a[:5]} -> {b[:5]} {"SAME CODE " if bas[a][0] == bas[b][0] else ""}common {n} gained {len(g)} lost {len(l)} | lost {l} | gained {g}')
