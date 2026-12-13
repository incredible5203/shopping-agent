"""Termination codes, end reasons, failure categories and step/message counts per agent and world. Read-only."""
import json, gzip, glob, sys, collections
raw = sys.argv[1]; agents = sys.argv[2].split(',')
sel = json.load(open(raw + '/race-selection.json'))['agents']
rows = []
for a in sel:
    if a['agent_name'] not in agents: continue
    doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))
    for g in doc['body']['generated_results']:
        for it in g['items']['items']:
            eid = it['episode_result_id']
            ps = glob.glob(f"{raw}/feedback/{eid[:2]}/{eid}.json.gz")
            if not ps: continue
            b = json.load(gzip.open(ps[0]))['body']
            msgs = sum(1 for s in b['interaction'] if s.get('shopper_message'))
            rows.append((a['agent_name'], it['family'], it['validator_hotkey'][:6], b.get('termination_code'), str(b.get('end_reason'))[:60], b.get('failure_category'), b.get('step_count'), msgs, b.get('passed'), b.get('observable_issues')))
for name in agents:
    mine = [r for r in rows if r[0] == name]
    print('==', name, len(mine), 'validators', collections.Counter(r[2] for r in mine))
    print('  termination', collections.Counter(r[3] for r in mine).most_common())
    print('  end_reason', collections.Counter(r[4] for r in mine).most_common(12))
    print('  failure_category', collections.Counter(r[5] for r in mine).most_common())
    print('  steps max', max(r[6] for r in mine), 'hist top', collections.Counter(r[6] for r in mine).most_common(5))
    print('  msgs hist', sorted(collections.Counter(r[7] for r in mine).items()))
    print('  issues', collections.Counter(str(x)[:80] for r in mine for x in (r[9] or [])).most_common(8))
