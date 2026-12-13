import gzip, json, os, glob, sys
sys.dont_write_bytecode = True
def runs(raw, agents=None):
    sel = json.load(open(os.path.join(raw, 'race-selection.json')))['agents']
    for a in sel:
        if agents and a['agent_name'] not in agents: continue
        p = f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"
        if not os.path.exists(p): continue
        doc = json.load(gzip.open(p))
        for g in (doc.get('body') or {}).get('generated_results') or []:
            for it in (g.get('items') or {}).get('items') or []:
                eid = it.get('episode_result_id')
                f = glob.glob(f"{raw}/feedback/{eid[:2]}/{eid}.json.gz") if eid else []
                if not f: continue
                body = json.load(gzip.open(f[0]))['body']
                yield a['agent_name'], it, body, eid
