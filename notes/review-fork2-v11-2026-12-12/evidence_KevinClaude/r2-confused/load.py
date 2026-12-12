"""Compact loader for race 49/50 harvests (read-only). Reuses round-1 paired50/feat.py for call kinds and carts.
Output: r2-confused/e{race}.pkl, list of episode dicts with per-step call kinds and messages."""
import sys, json, gzip, os, pickle, collections
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/paired50')
import feat
RAWS = {50: '/work/_tensor/oro/harvest/race50-2026-12-11/raw', 49: '/work/_tensor/oro/harvest/race49-2026-12-10/raw'}
HERE = os.path.dirname(os.path.abspath(__file__))
def short(v):
    s = json.dumps(v, ensure_ascii=False)
    return s if len(s) < 300 else s[:300]
def load(race):
    raw = RAWS[race]
    sel = json.load(open(raw + '/race-selection.json'))['agents']
    out = []
    for a in sel:
        doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))['body']
        res = doc.get('generated_results') or doc.get('validator_results') or []
        for run_i, g in enumerate(res):
            ident = g['identity']
            for it in g['items']['items']:
                eid = it.get('episode_result_id')
                p = f"{raw}/feedback/{eid[:2]}/{eid}.json.gz" if eid else None
                if not p or not os.path.exists(p):
                    out.append(dict(agent=a['agent_name'], aid=a['agent_version_id'], run=run_i, val=ident.get('validator_hotkey'), task=it['item_id'], missing=True)); continue
                body = json.load(gzip.open(p))['body']
                f = feat.features(body)
                steps = []
                for s in body['interaction']:
                    calls = []
                    for c in s['calls']:
                        calls.append((feat.kind(c), c.get('tool_name'), short(c.get('args')), short(c.get('observation'))[:200]))
                    steps.append((s['step_index'], s.get('message'), s.get('shopper_message'), calls))
                out.append(dict(agent=a['agent_name'], aid=a['agent_version_id'], run=run_i, val=ident.get('validator_hotkey'),
                                task=body['task_id'], item=it['item_id'], family=it.get('family'), eid=eid,
                                passed=bool(body['passed']), cat=f['cat'], term=f['term'], nsteps=f['steps'],
                                msgs=f['msgs'], cart=f['cart'], seq=f['seq'], steps=steps, end=f['end']))
    return out
if __name__ == '__main__':
    race = int(sys.argv[1])
    E = load(race)
    pickle.dump(E, open(os.path.join(HERE, f'e{race}.pkl'), 'wb'))
    print(race, len(E), sum(bool(e.get('missing')) for e in E), collections.Counter(e['agent'] for e in E))
    print(sum(e['task'] != e.get('item', e['task']) for e in E if not e.get('missing')), 'task!=item')
