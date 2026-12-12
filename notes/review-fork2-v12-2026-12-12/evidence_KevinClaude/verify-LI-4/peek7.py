import sys, json, collections, re
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-LI-4')
import loadr
race, who, tasks = sys.argv[1], sys.argv[2], set(sys.argv[3].split(','))
vid = dict(loadr.agents(race))[who]
for val, b in loadr.episodes(race, vid):
    if b['task_id'] not in tasks: continue
    print('==', b['task_id'], val[:8], 'passed', b.get('passed'), b.get('failure_category'))
    for s in b.get('interaction') or []:
        if s.get('message') or s.get('shopper_message'):
            print('   Q:', s.get('message')); print('   A:', s.get('shopper_message'))
    # final cart lines
    last = None
    for s in b.get('interaction') or []:
        for c in s.get('calls') or []:
            o = c.get('observation')
            if isinstance(o, dict):
                for k, v in o.items():
                    if isinstance(v, list) and v and isinstance(v[0], dict) and any('qty' in kk or 'amount' in kk or 'count' in kk or 'pieces' in kk for kk in v[0]):
                        last = (c.get('tool_name'), len(v))
    print('   last cart-like', last)
