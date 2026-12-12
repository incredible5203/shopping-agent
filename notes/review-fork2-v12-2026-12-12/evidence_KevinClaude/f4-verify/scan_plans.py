import json, os, sys, glob, re
ROOT = sys.argv[1]
runs = sys.argv[2:]
for run in runs:
    d = os.path.join(ROOT, run)
    if not os.path.isdir(d):
        print(run, 'MISSING'); continue
    # map episode -> plan call prompt chars from calls.jsonl
    plan_calls = {}
    cj = os.path.join(d, 'calls.jsonl')
    if os.path.exists(cj):
        for line in open(cj):
            try:
                c = json.loads(line)
            except Exception:
                continue
            req = c.get('request') or {}
            msgs = req.get('messages') or []
            txt = ''.join(m.get('content') if isinstance(m.get('content'), str) else json.dumps(m.get('content')) for m in msgs)
            if txt.startswith('You choose the questions a shopping agent sends'):
                plan_calls.setdefault(c.get('episode'), []).append((c.get('model'), len(txt)))
    rows = []
    for f in sorted(glob.glob(os.path.join(d, 'events', '*.json'))):
        ev = json.load(open(f))
        slot_task = os.path.basename(f)[:-5]
        nitems = slot_task.count('+') + 1
        light = [e for e in ev if isinstance(e, dict) and e.get('kind') == 'plan_light']
        plans = [e for e in ev if isinstance(e, dict) and e.get('kind') == 'plan']
        calls = [e for e in ev if isinstance(e, dict) and e.get('kind') == 'calls']
        plan_models = []
        for c in calls:
            for r in c.get('model') or []:
                if r.get('call') == 'plan':
                    plan_models.append((r.get('model', '').split('/')[-1], r.get('usd'), r.get('in')))
        end = [e for e in ev if isinstance(e, dict) and e.get('kind') == 'end']
        steps = end[-1].get('steps') if end else None
        ep = slot_task.replace('-', ':', 1)
        rows.append((slot_task[:40], nitems, steps, light, plan_models, plan_calls.get(ep)))
    nb = sum(1 for r in rows if r[1] > 1)
    nl = sum(1 for r in rows if r[3])
    print(f'== {run}: episodes={len(rows)} multi-item={nb} plan_light_eps={nl}')
    for r in rows:
        print('  ', r[0], 'items', r[1], 'steps', r[2], 'light', [(x['cost'], x['guess'], x['loop_room']) for x in r[3]], 'plan_models', r[4], 'prompt_chars', r[5])
