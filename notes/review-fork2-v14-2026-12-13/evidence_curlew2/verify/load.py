"""Independent loader: per-run records for chosen agents from a race harvest dir (read-only)."""
import gzip, json, glob, os, re, pickle, sys
PID = re.compile(r'p-[0-9a-f]{12}')

def load(raw, names=None):
    sel = json.load(open(raw + '/race-selection.json'))['agents']
    runs = []
    for a in sel:
        if names and a['agent_name'] not in names:
            continue
        ps = glob.glob(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz")
        if not ps:
            continue
        doc = json.load(gzip.open(ps[0]))
        for g in doc['body'].get('generated_results') or []:
            for it in (g.get('items') or {}).get('items') or []:
                eid = it['episode_result_id']
                fp = f"{raw}/feedback/{eid[:2]}/{eid}.json.gz"
                body = json.load(gzip.open(fp))['body'] if os.path.exists(fp) else None
                runs.append(dict(agent=a['agent_name'], task=it['item_id'], validator=it['validator_hotkey'][:8],
                                 verdict=it['verdict_status'], passed=(it['verdict_status'] == 'passed'),
                                 family=it.get('family'), eid=eid, body=body))
    return runs

if __name__ == '__main__':
    raw, out = sys.argv[1], sys.argv[2]
    names = sys.argv[3:] or None
    runs = load(raw, names)
    pickle.dump(runs, open(out, 'wb'))
    import collections
    c = collections.Counter((r['agent'], r['body'] is not None) for r in runs)
    p = collections.Counter(r['agent'] for r in runs if r['passed'])
    for k in sorted(c): print(k, c[k])
    for k in sorted(p): print('passed', k, p[k])
