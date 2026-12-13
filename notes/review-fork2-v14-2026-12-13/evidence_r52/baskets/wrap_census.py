"""Census of wrapped observations (payload + shopper-note keys) per world/tool: payload type and first chars."""
import json, gzip, glob, sys, collections
raw = sys.argv[1]
sel = json.load(open(raw + '/race-selection.json'))['agents']
c = collections.Counter(); ex = {}
for a in sel:
    doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))
    for g in doc['body']['generated_results']:
        for it in g['items']['items']:
            p = glob.glob(f"{raw}/feedback/{it['episode_result_id'][:2]}/{it['episode_result_id']}.json.gz")
            b = json.load(gzip.open(p[0]))['body']
            for st in b['interaction']:
                for cl in st['calls']:
                    o = cl['observation']
                    if isinstance(o, dict) and len(o) == 2 and not ({'observation', 'refusal'} == set(o)) and any(k in o for k in ('busabe', 'fobudu', 'fuba', 'mupi', 'lozo', 'pito')):
                        ks = tuple(sorted(o))
                        types = tuple((k, type(o[k]).__name__, str(o[k])[:40]) for k in ks)
                        key = (b['family'][:6], cl['tool_name'], ks, tuple((k, type(o[k]).__name__) for k in ks))
                        c[key] += 1
                        ex.setdefault(key, types)
for k, v in sorted(c.items()):
    print(v, k, ex[k])
