# Spot-check: train v2 / sasu_v8 race-51 pairs and question widths read straight from the raw harvest (json/gzip only).
import json, gzip, glob, sys, collections, re, pickle
raw = '/work/_tensor/oro/harvest/race51-2026-12-12/raw'
sel = json.load(open(raw + '/race-selection.json'))['agents']
ids = {'train': '06b1c18e-4993-77b8-8000-9f3b3fb20d6a', 'sasu_v8': '06b18422-cab0-7988-8000-c61201e76116'}
cache = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/lane-inputs/cache/r51.pkl', 'rb'))
ck = {(r['agent'], r['task'], r['validator']): r for r in cache if r['agent'] in ids}
SRC = re.compile(r'^What (.+?) would you like for the (.+?)(?:, for example (.+?))?\?$')
for a in sel:
    name = [k for k, v in ids.items() if v == a['agent_version_id']]
    if not name:
        continue
    name = name[0]
    doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))
    n = same = 0
    width = collections.Counter()
    for group in (doc.get('body') or {}).get('generated_results') or []:
        for item in (group.get('items') or {}).get('items') or []:
            paths = glob.glob(f"{raw}/feedback/{item['episode_result_id'][:2]}/{item['episode_result_id']}.json.gz")
            if not paths:
                continue
            body = json.load(gzip.open(paths[0]))['body']
            pairs = []
            for step in body.get('interaction') or []:
                if step.get('shopper_message'):
                    text = ' '.join(str(v) for c in step.get('calls') or [] for v in (c.get('args') or {}).values() if isinstance(v, str))
                    pairs.append((text, str(step['shopper_message'])))
                    h = SRC.match(text)
                    if h:
                        width[1 + h.group(1).count(', ') + (1 if ' or ' in h.group(1) else 0)] += 1
            n += 1
            c = ck.get((name, body['task_id'], item['validator_hotkey']))
            same += bool(c) and c['pairs'] == pairs
    print(name, 'episodes', n, 'identical pairs in cache', same, 'question widths', sorted(width.items()))
