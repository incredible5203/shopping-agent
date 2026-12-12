import json, gzip, glob, collections, sys
RAWS = {49: '/work/_tensor/oro/harvest/race49-2026-12-10/raw', 50: '/work/_tensor/oro/harvest/race50-2026-12-11/raw',
        51: '/work/_tensor/oro/harvest/race51-2026-12-12/raw'}
for race, raw in RAWS.items():
    sel = json.load(open(raw + '/race-selection.json'))['agents']
    shapes = collections.Counter()
    fams = collections.defaultdict(set)
    for a in sel[:2]:
        doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))['body']
        for g in doc.get('generated_results') or []:
            for it in (g.get('items') or {}).get('items') or []:
                eid = it['episode_result_id']
                p = glob.glob(f"{raw}/feedback/{eid[:2]}/{eid}.json.gz")
                if not p: continue
                b = json.load(gzip.open(p[0]))['body']
                fams[b['family']].add(b['task_id'])
                for s in b.get('interaction') or []:
                    for c in s.get('calls') or []:
                        obs = c.get('observation')
                        if isinstance(obs, dict):
                            for k, v in obs.items():
                                if isinstance(v, list) and v and isinstance(v[0], dict):
                                    shapes[(c.get('tool_name'), k, tuple(sorted(v[0].keys())))] += 1
                        args = c.get('args')
                        if isinstance(args, dict):
                            for k, v in args.items():
                                if isinstance(v, list) and v and isinstance(v[0], dict):
                                    shapes[('ARGS', c.get('tool_name'), k, tuple(sorted(v[0].keys())))] += 1
    print(race, {f: len(t) for f, t in fams.items()})
    for k, v in shapes.most_common(40):
        print('  ', v, k)
