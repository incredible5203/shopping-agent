import pickle, collections, sys
sys.path.insert(0, '.')
from pace import PACE, key
HAND = {49: [10,24,26,29,31,36,44,45,53,55,56,58,60,64,66,70,71,72,76,78],
        50: [42,45,49,50,53,57,59,60,61,69],
        51: [31,32,33,39,41,46,52,53,55,58]}
for race in (49, 50, 51):
    runs = pickle.load(open(f'mine{race}.pkl', 'rb'))
    tasks = collections.defaultdict(set); cnt = collections.Counter()
    for r in runs:
        for m, rep in r['steps']:
            tasks[key(rep)].add(r['task']); cnt[key(rep)] += 1
    gen = sorted((k for k, v in tasks.items() if len(v) >= 3), key=lambda k: -cnt[k])
    hand = {gen[i] for i in HAND[race]}
    rx = {k for k in gen if PACE.search(k)}
    print(race, 'hand', len(hand), 'regex', len(rx), 'hand-regex', [gen.index(k) for k in hand - rx], 'regex-hand', [ (gen.index(k), k) for k in rx - hand])
    other = sorted((k for k in tasks if len(tasks[k]) < 3 and PACE.search(k)), key=lambda k: -cnt[k])
    print('   non-generic regex hits:', len(other))
    for k in other[:40]:
        print('     ', cnt[k], len(tasks[k]), '|', k[:200])
