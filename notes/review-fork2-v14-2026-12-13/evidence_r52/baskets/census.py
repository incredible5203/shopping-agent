"""Census of tool names and observation key shapes per world in race 52 (all agents)."""
import json, gzip, glob, sys, collections
raw = sys.argv[1]
sel = json.load(open(raw + '/race-selection.json'))['agents']
tools = collections.defaultdict(collections.Counter)
obskeys = collections.defaultdict(collections.Counter)
argkeys = collections.defaultdict(collections.Counter)
n = 0
for a in sel:
    doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))
    for g in doc['body']['generated_results']:
        for it in g['items']['items']:
            p = glob.glob(f"{raw}/feedback/{it['episode_result_id'][:2]}/{it['episode_result_id']}.json.gz")
            if not p: continue
            b = json.load(gzip.open(p[0]))['body']; n += 1
            for st in b.get('interaction') or []:
                for c in st.get('calls') or []:
                    t = c.get('tool_name'); tools[b['family']][t] += 1
                    o = c.get('observation')
                    obskeys[(b['family'], t)][tuple(sorted(o.keys())) if isinstance(o, dict) else type(o).__name__] += 1
                    argkeys[(b['family'], t)][tuple(sorted((c.get('args') or {}).keys()))] += 1
print('bodies', n)
for f, c in tools.items():
    print('==', f, dict(c))
for k, c in sorted(obskeys.items()):
    print(k, 'OBS', dict(c.most_common(6)))
    print(k, 'ARGS', dict(argkeys[k].most_common(4)))
