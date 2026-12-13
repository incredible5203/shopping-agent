# Dump the last steps of race runs for given tasks and agents (read-only on the harvest).
# Usage: python3 -I -B race_dump.py RAW AGENT TASK[,TASK...] [FROM_STEP]
import sys
sys.dont_write_bytecode = True
import json, gzip, glob, os
raw, agent, tasks = sys.argv[1], sys.argv[2], set(sys.argv[3].split(','))
start = int(sys.argv[4]) if len(sys.argv) > 4 else 0
sel = json.load(open(os.path.join(raw, 'race-selection.json')))['agents']
for a in sel:
    if a['agent_name'] != agent: continue
    p = f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"
    if not os.path.exists(p): continue
    doc = json.load(gzip.open(p))
    for g in (doc.get('body') or {}).get('generated_results') or []:
        for it in (g.get('items') or {}).get('items') or []:
            eid = it.get('episode_result_id'); fs = glob.glob(f"{raw}/feedback/{eid[:2]}/{eid}.json.gz") if eid else []
            if not fs: continue
            b = json.load(gzip.open(fs[0]))['body']
            if b.get('task_id') not in tasks: continue
            print('=' * 100); print(agent, b['task_id'], (it.get('validator_hotkey') or '')[:6], 'passed', b.get('passed'), b.get('failure_category'), b.get('termination_code'), 'steps', b.get('step_count'), 'family', b.get('family'))
            for si, st in enumerate(b.get('interaction') or []):
                if si + 1 < start: continue
                for c in st.get('calls') or []:
                    obs = json.dumps(c.get('observation'))
                    print(f"  [{si+1}] {c.get('tool_name')} {json.dumps(c.get('args'))[:150]} -> {obs[:230]}")
                if st.get('shopper_message'): print(f"  [{si+1}] SHOPPER: {str(st['shopper_message'])[:200]}")
