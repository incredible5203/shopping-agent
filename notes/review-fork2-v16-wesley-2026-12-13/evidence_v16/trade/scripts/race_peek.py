"""Print the full step records (tool, args, observation head, shopper_message, message) of one run, steps >= FROM.
Usage: python3 -I -B race_peek.py RACE TASK VAL FROM [AGENT]"""
import sys; sys.dont_write_bytecode = True
import json, pickle
race, task, val, frm = int(sys.argv[1]), sys.argv[2], sys.argv[3], int(sys.argv[4])
agent = sys.argv[5] if len(sys.argv) > 5 else None
d = pickle.load(open(f'/tmp/claude-1001/s/316611170844/scratchpad/v15wf/remaining-verify/cache/r{race}.pkl', 'rb'))
for r in d['runs']:
    if r['task'] == task and (r.get('val') or '').startswith(val) and (agent is None or r['aid'] == agent):
        print('##', r['aid'], r['val'][:6], r['verdict'], r.get('fail'), r.get('term'), r.get('bsteps'))
        for e in r.get('ev') or []:
            if e[0] >= frm:
                print(f'  [{e[0]}]', e[1], json.dumps(e[2])[:160], '->', json.dumps(e[3])[:260], '| shopper:', json.dumps(e[4])[:160], '| msg:', json.dumps(e[5])[:200])
