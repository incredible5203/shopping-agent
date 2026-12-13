"""Print the tool-call sequence (names, short args/obs) of given agents' runs on a task, from the raw feedback.
Usage: python3 -I -B steps_around.py RAW AGENTS(comma) TASK"""
import sys, json, gzip, glob, os
sys.dont_write_bytecode = True
raw, agents, task = sys.argv[1], sys.argv[2].split(','), sys.argv[3]
sel = json.load(open(raw + '/race-selection.json'))['agents']
for a in sel:
    if a['agent_name'] not in agents: continue
    doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))
    for g in (doc.get('body') or {}).get('generated_results') or []:
        for it in (g.get('items') or {}).get('items') or []:
            if it.get('item_id') != task: continue
            eid = it['episode_result_id']
            b = json.load(gzip.open(f"{raw}/feedback/{eid[:2]}/{eid}.json.gz"))['body']
            print(f"=== {a['agent_name']} {it.get('validator_hotkey','')[:6]} passed={b.get('passed')} fc={b.get('failure_category')} term={b.get('termination_code')} steps={b.get('step_count')}")
            for si, s in enumerate(b.get('interaction') or []):
                for c in s.get('calls') or []:
                    args = json.dumps(c.get('args'))[:150]
                    obs = json.dumps(c.get('observation'))[:150]
                    print(f"  s{si} {c.get('tool_name')} {args} -> {obs}")
                if s.get('shopper_message'):
                    print(f"      SHOPPER: {s['shopper_message'][:200]}")
