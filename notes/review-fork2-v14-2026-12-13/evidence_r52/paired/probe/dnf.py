"""Show train runs that ended without a final order (did_not_finish), with their last calls. Read-only."""
import json, gzip, glob, sys
raw = sys.argv[1]; name = sys.argv[2]
sel = json.load(open(raw + '/race-selection.json'))['agents']
a = [x for x in sel if x['agent_name'] == name][0]
doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))
for g in doc['body']['generated_results']:
    for it in g['items']['items']:
        eid = it['episode_result_id']
        b = json.load(gzip.open(glob.glob(f"{raw}/feedback/{eid[:2]}/{eid}.json.gz")[0]))['body']
        if b.get('termination_code') in ('placed_order', 'declined'): continue
        calls = [c for s in b['interaction'] for c in s.get('calls') or []]
        print('==', it['family'], it['item_id'], it['validator_hotkey'][:6], b.get('termination_code'), b.get('end_reason'), b.get('failure_category'),
              'steps', b.get('step_count'), 'tool_calls', b.get('tool_call_count'), 'search', b.get('search_call_count'), 'diag', json.dumps(b.get('diagnostics_state'))[:300])
        from collections import Counter
        print('   tools', Counter(c['tool_name'] for c in calls).most_common())
        for c in calls[-5:]:
            print('   ', c['tool_name'], json.dumps(c.get('args'))[:160], '->', json.dumps(c.get('observation'))[:200])
