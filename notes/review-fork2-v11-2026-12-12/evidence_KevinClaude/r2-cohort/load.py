"""Round-2 loader (read-only). For races 49 and 50, every harvested agent, every run and task:
passed, validator, first agent->shopper message, first shopper reply, message count, termination, failure category.
Message source: interaction[*].message (agent text sent to the shopper; tool names are obfuscated per world),
reply: interaction[*].shopper_message.
Usage: python3 -I load.py  -> writes eps.pkl next to this script."""
import json, gzip, glob, os, pickle, collections
HERE = os.path.dirname(os.path.abspath(__file__))
RACES = {49: '/work/_tensor/oro/harvest/race49-2026-12-10/raw', 50: '/work/_tensor/oro/harvest/race50-2026-12-11/raw'}
out = []
for rn, raw in RACES.items():
    sel = json.load(open(raw + '/race-selection.json'))['agents']
    for a in sel:
        doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))['body']
        groups = doc.get('generated_results') or []
        assert len(groups) == 2, (rn, a['agent_name'], len(groups))
        for run_i, g in enumerate(groups):
            for it in g['items']['items']:
                eid = it.get('episode_result_id')
                r = dict(race=rn, agent=a['agent_name'], avid=a['agent_version_id'], run=run_i,
                         val=it['validator_hotkey'][:8], task=it['item_id'],
                         passed=it.get('verdict_status') == 'passed', eid=eid, fb=False)
                paths = glob.glob(f"{raw}/feedback/{eid[:2]}/{eid}.json.gz") if eid else []
                if paths:
                    b = json.load(gzip.open(paths[0]))['body']
                    assert b['task_id'] == r['task'] and bool(b['passed']) == r['passed']
                    msgs = [(s.get('message'), s.get('shopper_message')) for s in b.get('interaction') or [] if s.get('message')]
                    r.update(fb=True, term=b.get('termination_code'), cat=b.get('failure_category'),
                             steps=b.get('step_count'), nmsg=len(msgs),
                             m1=(msgs[0][0].strip() if msgs else None), r1=(msgs[0][1] or '').strip() if msgs else None,
                             msgs=[m.strip() for m, _ in msgs])
                out.append(r)
pickle.dump(out, open(os.path.join(HERE, 'eps.pkl'), 'wb'))
c = collections.Counter((r['race'], r['agent']) for r in out)
fbc = collections.Counter((r['race'], r['agent']) for r in out if r['fb'])
for k in sorted(c):
    print(k, c[k], 'with feedback', fbc[k])
