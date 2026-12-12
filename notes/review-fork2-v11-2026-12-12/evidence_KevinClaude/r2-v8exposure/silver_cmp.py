"""MEASURED: race-49 tasks where an agent executed a choose-stage procedure message before the first cart (silver,
a partial sasu derivative, does this; sasu_v8 does not). Pass table by agent on those tasks."""
import pickle, collections
eps = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-v8exposure/c49.pkl', 'rb'))
T = ['t-005607be6e', 't-187b6ca423', 't-3927233f70', 't-9916b91430', 't-9f6dc8dd4f', 't-db59b4543a', 't-e237822c3b']
p = collections.defaultdict(lambda: collections.defaultdict(int)); tot = collections.Counter()
for e in eps:
    tot[e['agent']] += e['passed']
    if e['task'] in T: p[e['agent']]['on7'] += e['passed']
for a in sorted(tot, key=lambda a: -tot[a]):
    print(f"{a:10s} race49 {tot[a]:3d}/180   on the 7 choose-step tasks {p[a]['on7']}/14   elsewhere {tot[a]-p[a]['on7']}/166")
