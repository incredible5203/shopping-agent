"""Hand labels (by reading every reply text with spread >= 3 tasks), stored by normalized text."""
import pickle, json
D = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-m1-bracket/data'
P, C, N, A, R = 'pacing', 'confused', 'no preference', 'ack', 'requirement'
L = {
 49: {**{i: C for i in [0,1,2,3,4,5,6,7,8,9,14,17,19,20,28,32,35,37,42,43,46,47,49,51,57,58,62,63,70,75]},
      **{i: P for i in [10,24,25,30,31,38,44,45,52,55,56,59,60,64,66,69,71,72,76,78]},
      **{i: A for i in [11,39,54,61,67,68,73,74,77,79]},
      **{i: N for i in [12,13,15,16,18,21,22,23,26,27,29,33,34,36,40,41,48,50,53,65,80,81,82,83,84,85,86,87,88,89]}},
 50: {**{i: N for i in [0,1,2,3,4,5,6,7,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,28,29,31,33,38,63]},
      **{i: C for i in [8,9,26,27,30,32,34,35,36,37,39,40,41,43,44,46,47,48,51,52,54,55,56,60,62,64,65,66,67,68]},
      **{i: P for i in [42,45,49,50,53,57,58,59,61,69]}},
 51: {**{i: C for i in [0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,17,18,20,21,34,36,37,38,46,48,49,50,51,56]},
      **{i: N for i in [16,19,22,23,24,25,26,27,28,29,30,35,40,42,43,44,47,54,57,59,60,61,62,63,64,65,66,67,68,70]},
      **{i: P for i in [31,32,33,39,41,45,52,53,55,58]},
      **{i: R for i in [69,71,72,73]}},
}
out = {}
for race in (49, 50, 51):
    s = pickle.load(open(f'{D}/spread{race}.pkl', 'rb'))
    g = sorted([k for k in s['tasks'] if s['tasks'][k] >= 3], key=lambda k: -s['cnt'][k])
    assert len(g) == len(L[race]) and set(L[race]) == set(range(len(g))), (race, len(g), len(L[race]))
    out[race] = {k: L[race][i] for i, k in enumerate(g)}
    from collections import Counter
    print(race, Counter(out[race].values()))
pickle.dump(out, open(f'{D}/labels.pkl', 'wb'))
