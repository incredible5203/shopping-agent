import json, gzip, glob, collections, random, statistics, sys
RAW = sys.argv[1]; ROWS = sys.argv[2]; TRAIN = sys.argv[3]
sel = json.load(open(RAW + '/race-selection.json'))['agents']
a = next(x for x in sel if x['agent_version_id'] == TRAIN)
doc = json.load(gzip.open(f"{RAW}/race/{a['race_id']}/{TRAIN}/problems.json.gz"))
tasks = set(); runs = collections.Counter()
for group in (doc.get('body') or {}).get('generated_results') or []:
    for item in (group.get('items') or {}).get('items') or []:
        p = glob.glob(f"{RAW}/feedback/{item['episode_result_id'][:2]}/{item['episode_result_id']}.json.gz")
        if not p: continue
        b = json.load(gzip.open(p[0]))['body']
        tasks.add(b['task_id']); runs[item['validator_hotkey'][:8]] += 1
print('train tasks', len(tasks), 'runs by validator', dict(runs))
rows = [json.loads(l) for l in open(ROWS)]
def cnt(agent, pred, val=None):
    c = collections.Counter()
    for r in rows:
        if r['agent'] == agent and pred(r) and (val is None or r['validator'] == val): c[r['task']] += 1
    return c
ending = lambda r: r['stage'] == 'ending'
for label, val in (('all validators', None), ('shared 5CAQAgXx', '5CAQAgXx')):
    A = cnt('train', ending, val); B = cnt('sasu_v8', ending, val)
    d = [A[t] - B[t] for t in sorted(tasks)]
    random.seed(7); boots = [sum(random.choice(d) for _ in d) for _ in range(20000)]
    print(label, 'train', sum(A.values()), 'sasu', sum(B.values()), 'paired task-bootstrap SD', round(statistics.pstdev(boots), 2), 'Poisson', round((sum(A.values()) + sum(B.values())) ** .5, 2))
