import sys, json
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/e2-3-adv')
import ld
R, T, PIDS = int(sys.argv[1]), sys.argv[2], sys.argv[3].split(',')
seen = {}
for e in ld.index(R):
    if e['task'] != T: continue
    b = ld.body(R, e['eid'])
    if not b: continue
    for s in b['interaction']:
        for c in s['calls']:
            o = json.dumps(c.get('observation'), ensure_ascii=False)
            for p in PIDS:
                if p in o and (p not in seen or len(seen[p][2]) < 200):
                    # extract a window around the pid occurrence that has the most text
                    i = o.find(p)
                    seg = o[max(0, i - 50): i + 1500]
                    if p not in seen or ('attributes' in seg or 'facts' in seg) and 'attributes' not in seen[p][2] and 'facts' not in seen[p][2]:
                        seen[p] = (e['agent'], c['tool_name'], seg)
for p, v in seen.items(): print(p, v[0], v[1], '\n   ', v[2][:1500], '\n')
