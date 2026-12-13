"""Independent loader (verifier). Read-only on harvest."""
import json, gzip, glob, os, sys, collections, pickle
sys.dont_write_bytecode = True
TRAIN='06b1d546-b2a6-7e6d-8000-5092ead76fef'; SASU='06b18422-cab0-7988-8000-c61201e76116'; CURLEW='06b0998b-85f8-7f0a-8000-20bc63d2e41d'

def load(raw, agents=None):
    sel = json.load(open(raw + '/race-selection.json'))['agents']
    out = []
    for a in sel:
        if agents and a['agent_name'] not in agents:
            continue
        p = f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"
        if not os.path.exists(p):
            continue
        doc = json.load(gzip.open(p))
        for g in (doc.get('body') or {}).get('generated_results') or []:
            for it in (g.get('items') or {}).get('items') or []:
                eid = it['episode_result_id']
                fp = f"{raw}/feedback/{eid[:2]}/{eid}.json.gz"
                body = json.load(gzip.open(fp))['body'] if os.path.exists(fp) else None
                out.append({'agent': a['agent_name'], 'avid': a['agent_version_id'], 'task': it['item_id'],
                            'family': it.get('family'), 'validator': it['validator_hotkey'][:6],
                            'verdict': it.get('verdict_status'), 'eid': eid, 'body': body})
    return out

if __name__ == '__main__':
    raw = sys.argv[1]; dst = sys.argv[2]
    names = sys.argv[3].split(',') if len(sys.argv) > 3 else None
    runs = load(raw, names)
    pickle.dump(runs, open(dst, 'wb'))
    print(len(runs), collections.Counter((r['agent'], r['validator']) for r in runs))
    print('missing bodies', sum(r['body'] is None for r in runs))
