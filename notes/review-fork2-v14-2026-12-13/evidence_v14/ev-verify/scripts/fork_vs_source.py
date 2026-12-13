"""Per race 50-52: train (fork_2) vs sasu_v8 passes per task from problems.json; paired sign-flip test, pooled too."""
import json, gzip, collections, random
H = '/work/_tensor/oro/harvest/'
def verdicts(raw, name):
    sel = json.load(open(raw + '/race-selection.json'))['agents']
    a = next(x for x in sel if x['agent_name'] == name)
    doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))['body']
    d = collections.defaultdict(int); n = collections.Counter()
    runs = doc.get('generated_results') or doc.get('validator_results') or []
    for g in runs:
        for it in g['items']['items']:
            d[it['item_id']] += it['verdict_status'] == 'passed'; n[it['item_id']] += 1
    return d, n, len(runs)
pool = []
for r, raw in [(50, 'race50-2026-12-11/raw'), (51, 'race51-2026-12-12/raw'), (52, 'race52-2026-12-13/raw2')]:
    t, tn, tr = verdicts(H + raw, 'train'); s, sn, sr = verdicts(H + raw, 'sasu_v8')
    tasks = sorted(set(tn) | set(sn))
    dd = [t[x] / max(tn[x], 1) - s[x] / max(sn[x], 1) for x in tasks]
    pool += dd
    random.seed(r); obs = sum(dd)
    p = sum(abs(sum(d if random.random() < .5 else -d for d in dd)) >= abs(obs) - 1e-9 for _ in range(20000)) / 20000
    print(f'race {r}: runs train {tr} sasu {sr}; tasks {len(tasks)}; train-sasu (task-equivalents) {obs:+.1f}; train better {sum(d>0 for d in dd)}, sasu better {sum(d<0 for d in dd)}; sign-flip p {p:.3f}')
random.seed(0); obs = sum(pool)
p = sum(abs(sum(d if random.random() < .5 else -d for d in pool)) >= abs(obs) - 1e-9 for _ in range(20000)) / 20000
print(f'pooled 50-52: {obs:+.1f} task-equivalents over {len(pool)} tasks; train better {sum(d>0 for d in pool)}, sasu better {sum(d<0 for d in pool)}; sign-flip p {p:.3f}')
