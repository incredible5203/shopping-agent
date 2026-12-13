"""Search queries carrying shopper-reply wording (qualifiers such as 'nothing short of', 'at most', 'at least',
'only', 'pinned', 'settled') per agent and world, race 52, and the pass rate of runs that sent one.
Usage: python3 -I -B phrase_queries.py RAW"""
import json, gzip, glob, sys, re, collections
raw = sys.argv[1]
Q = re.compile(r"nothing short of|at most|at least|no (?:more|less) than|\bonly\b|pinned|settled|firm|must|matching|lands on|nothing but|exactly", re.I)
sel = json.load(open(raw + '/race-selection.json'))['agents']
tab = collections.defaultdict(lambda: [0, 0, 0, 0])
ex = collections.defaultdict(list)
for a in sel:
    if a['agent_name'] not in ('train', 'sasu_v8', 'Curlew2'):
        continue
    doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))
    for g in doc['body']['generated_results']:
        for it in g['items']['items']:
            b = json.load(gzip.open(glob.glob(f"{raw}/feedback/{it['episode_result_id'][:2]}/{it['episode_result_id']}.json.gz")[0]))['body']
            qs = [json.dumps(c.get('args')) for st in b['interaction'] for c in st['calls'] if c['tool_name'] in ('query_listings', 'ItemsQuery', 'listings_query')]
            hit = [q for q in qs if Q.search(q)]
            k = (a['agent_name'], b['family'][:6])
            tab[k][0] += 1; tab[k][1] += bool(hit); tab[k][2] += bool(hit) and b['passed']; tab[k][3] += len(hit)
            if hit and len(ex[k]) < 6:
                ex[k].append((b['task_id'], hit[0][:100]))
for k in sorted(tab):
    n, h, hp, nq = tab[k]
    print(k, f'runs {n}, runs with a qualifier query {h} (passed {hp}), qualifier queries {nq}')
    for x in ex[k]:
        print('     ', *x)
