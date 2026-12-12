# Width (number of properties) of each agent question, from the message text; source template:
# "What A, B or C would you like for the X?" (agent_v12.py ask_text; control same).
import sys, json, collections, re, pickle
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-LI-4')
import loadr
TPL = re.compile(r"^What (.+?) would you like for the (.+?)\?$", re.S)
def width(msg):
    m = TPL.match((msg or '').strip())
    if not m:
        return None
    body = m.group(1)
    if ' or ' not in body:
        return 1, [body]
    head, last = body.rsplit(' or ', 1)
    parts = [p.strip() for p in head.split(', ')] + [last.strip()]
    return len(parts), parts
out = {}
for race in ('r49', 'r50', 'r51'):
    for who in ('sasu_v8', 'train'):
        vid = dict(loadr.agents(race)).get(who)
        if not vid:
            continue
        c = collections.Counter()
        runs = []
        for val, b in loadr.episodes(race, vid):
            seq = []
            for s in b.get('interaction') or []:
                if s.get('message') is not None or s.get('shopper_message') is not None:
                    w = width(s.get('message'))
                    seq.append((s.get('message'), s.get('shopper_message'), w))
                    c['msgs'] += 1
                    if w:
                        c[f'w{w[0]}'] += 1
                    else:
                        c['non-template'] += 1
            runs.append({'task': b['task_id'], 'val': val[:8], 'seq': seq, 'passed': b.get('passed')})
        out[(race, who)] = runs
        print(race, who, 'runs', len(runs), dict(sorted(c.items())))
pickle.dump(out, open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-LI-4/dialogues.pkl', 'wb'))
