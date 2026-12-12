import pickle, collections
from pace import key
HAND = {49: [10,24,26,29,31,36,44,45,53,55,56,58,60,64,66,70,71,72,76,78],
        50: [42,45,49,50,53,57,59,60,61,69],
        51: [31,32,33,39,41,46,52,53,55,58]}
def pacing_set(race, runs):
    tasks = collections.defaultdict(set); cnt = collections.Counter()
    for r in runs:
        for m, rep in r['steps']:
            tasks[key(rep)].add(r['task']); cnt[key(rep)] += 1
    gen = sorted((k for k, v in tasks.items() if len(v) >= 3), key=lambda k: -cnt[k])
    return {gen[i] for i in HAND[race]}
def shapes(runs):
    by = collections.defaultdict(list)
    for r in runs: by[r['task']].append(r)
    out = {}
    for t, g in by.items():
        sizes = collections.Counter(len(r['order']) for r in g if r['term'] == 'placed_order' and r['order'])
        out[t] = sizes.most_common(1)[0][0] if sizes else 0
    return out
