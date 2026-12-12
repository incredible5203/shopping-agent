import json, os, sys, glob
ROOT = sys.argv[1]
for run in sys.argv[2:]:
    d = os.path.join(ROOT, run)
    print('==', run)
    plan_prompts = {}
    cj = os.path.join(d, 'calls.jsonl')
    if os.path.exists(cj):
        for line in open(cj):
            try: c = json.loads(line)
            except Exception: continue
            req = c.get('request') or {}
            msgs = req.get('messages') or []
            txt = ''.join(m.get('content') if isinstance(m.get('content'), str) else json.dumps(m.get('content')) for m in msgs)
            if txt.startswith('You choose the questions a shopping agent sends'):
                plan_prompts.setdefault(c.get('episode'), []).append((c.get('model','').split('/')[-1], len(txt)))
    for f in sorted(glob.glob(os.path.join(d, 'events', '*.json'))):
        ev = json.load(open(f))
        name = os.path.basename(f)[:-5]
        slot = name.split('-', 1)[0]
        light = [e for e in ev if isinstance(e, dict) and e.get('kind') == 'plan_light']
        pm = []
        for c in ev:
            if isinstance(c, dict) and c.get('kind') == 'calls':
                for r in c.get('model') or []:
                    if r.get('call') == 'plan':
                        pm.append((r.get('model','').split('/')[-1], r.get('usd'), r.get('status')))
        end = [e for e in ev if isinstance(e, dict) and e.get('kind') == 'end']
        ep = name.replace('-', ':', 1)
        print('  ', slot, name[3:20], 'nitems', name.count('+')+1, 'steps', end[-1].get('steps') if end else None, 'cost', end[-1].get('cost') if end else None, 'light', len(light), 'plan', pm, 'prompt', plan_prompts.get(ep))
