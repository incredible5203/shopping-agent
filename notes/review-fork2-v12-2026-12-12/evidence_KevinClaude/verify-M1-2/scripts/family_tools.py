import json, gzip, glob, collections
RAWS = {49: '/work/_tensor/oro/harvest/race49-2026-12-10/raw', 50: '/work/_tensor/oro/harvest/race50-2026-12-11/raw',
        51: '/work/_tensor/oro/harvest/race51-2026-12-12/raw'}
for race, raw in RAWS.items():
    sel = json.load(open(raw + '/race-selection.json'))['agents']
    a = sel[0]
    doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))['body']
    tools = collections.defaultdict(collections.Counter)
    for g in doc.get('generated_results') or []:
        for it in (g.get('items') or {}).get('items') or []:
            eid = it['episode_result_id']
            p = glob.glob(f"{raw}/feedback/{eid[:2]}/{eid}.json.gz")
            if not p: continue
            b = json.load(gzip.open(p[0]))['body']
            for s in b.get('interaction') or []:
                for c in s.get('calls') or []:
                    tools[b['family']][c.get('tool_name')] += 1
    for f, c in tools.items():
        print(race, f, sorted(c))
